"""Review only: motion-compensated dancer inbetweens and stout source diagnosis."""
import base64, hashlib, io, json, os, re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

A=Path('assets')
OUT=Path('v18-review')
OUT.mkdir(exist_ok=True)
def record(p):
    return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def frames(p):
    result=[]; timing=[]
    with Image.open(p) as im:
        for i in range(im.n_frames):
            im.seek(i);im.load()
            result.append(np.asarray(im.convert('RGBA')).copy())
            timing.append(im.info.get('duration',0))
    return result,timing
def premul(a):
    f=a.astype(np.float32)/255
    f[:,:,:3]*=f[:,:,3:4]
    return f
def gray(f):
    rgb=f[:,:,:3]+(1-f[:,:,3:4])*.45
    return cv2.cvtColor(np.round(rgb*255).astype(np.uint8),cv2.COLOR_RGB2GRAY)
def flow(a,b):
    return cv2.calcOpticalFlowFarneback(gray(a),gray(b),None,.5,5,21,5,7,1.5,0)
def remap(a,x,y):
    return cv2.remap(a,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
def intermediate(a,b,t):
    # Inverse-map each endpoint into the intermediate pose, select the nearest
    # warped endpoint at occlusions rather than cross-fading two silhouettes.
    a,b=premul(a),premul(b)
    h,w=a.shape[:2]; y,x=np.indices((h,w),dtype=np.float32)
    ab,ba=flow(a,b),flow(b,a)
    def inverse(f,s):
        u,v=x.copy(),y.copy()
        for _ in range(4):
            d=remap(f,u,v)
            # A warp cannot sample the interior from a transparent canvas edge.
            # Taper the displacement inside the original frame, not by cropping
            # the resulting silhouette. Every edge retains its endpoint alpha.
            dx=np.minimum(x,w-1-x)*.85
            dy=np.minimum(y,h-1-y)*.85
            u=x-np.clip(s*d[:,:,0],-dx,dx)
            v=y-np.clip(s*d[:,:,1],-dy,dy)
        return u,v
    ax,ay=inverse(ab,t);bx,by=inverse(ba,1-t)
    aw,bw=remap(a,ax,ay),remap(b,bx,by)
    fa,fb=remap(ab,ax,ay),remap(ba,bx,by)
    consistent=(np.linalg.norm(fa+fb,axis=2)<2.5)&(np.abs(aw[:,:,3]-bw[:,:,3])<.12)
    z=aw.copy() if t<.5 else bw.copy()
    z[consistent]=(aw*(1-t)+bw*t)[consistent]
    alpha=z[:,:,3:4]
    rgb=np.divide(z[:,:,:3],alpha,out=np.zeros_like(z[:,:,:3]),where=alpha>1/255)
    rgba=np.round(np.clip(np.concatenate([rgb,alpha],axis=2),0,1)*255).astype(np.uint8)
    rgba[rgba[:,:,3]==0,:3]=0
    return rgba
def sheet(items,path,cell=(170,230),cols=6):
    w,h=cell
    canvas=Image.new('RGB',(w*cols,h*((len(items)+cols-1)//cols)),'#345340')
    d=ImageDraw.Draw(canvas)
    for i,(label,im) in enumerate(items):
        x,y=(i%cols)*w,(i//cols)*h
        im=ImageOps.contain(im,(w-8,h-24),Image.Resampling.LANCZOS)
        canvas.paste(im,(x+(w-im.width)//2,y+20+(h-20-im.height)//2),im if im.mode=='RGBA' else None)
        d.text((x+4,y+4),label,fill='white')
    canvas.save(path)
    return canvas
def log_preview(label,im):
    p=io.BytesIO();im.thumbnail((640,480));im.save(p,format='JPEG',quality=72)
    print(label+':'+base64.b64encode(p.getvalue()).decode('ascii'))
def main():
    cv2.setNumThreads(1)
    assert os.environ.get('GITHUB_EVENT_NAME')=='pull_request', 'v18 not approved; candidate cannot publish'
    old={p.name:record(p) for p in A.glob('*.webp')}
    mp=Path('layered-release-manifest.json');m=json.loads(mp.read_text())
    # Include exact original still and every stout motion frame, then inspect
    # underlying compositing layers at the actual stout registration.
    stout=m['characters']['stout'];source=A/Path(stout['motion']).name
    still=A/Path(stout['still']).name
    sf,sm=frames(source);ss,_=frames(still)
    stout_sheet=sheet([('still',Image.fromarray(ss[0]))]+[(str(i+1)+' / '+str(sm[i])+'ms',Image.fromarray(a)) for i,a in enumerate(sf)],OUT/'stout-original-frames.png',cols=4)
    log_preview('V18_STOUT_FRAMES_JPEG',stout_sheet)
    geometry=m['v13_depth_candidate']
    for layout,sz,prefix,bg,poster in [
        ('landscape',(1672,941),'village-furniture-','village-background-v16','village-poster-v16'),
        ('portrait',(900,1350),'village-portrait-','village-portrait-background','village-portrait-poster')]:
        x,y,w,h=geometry[layout]['stout']
        box=(max(0,x-50),max(0,y-50),min(sz[0],x+w+50),min(sz[1],y+h+50))
        items=[]
        for name in [bg,prefix+'rear-v15',prefix+'mid',prefix+'front',prefix+'props',poster]:
            with Image.open(A/(name+'.webp')) as im:
                crop=im.convert('RGBA').resize(sz,Image.Resampling.LANCZOS).crop(box)
            items.append((name.replace(prefix,'').replace('village-',''),crop))
        s=sheet(items,OUT/(layout+'-stout-layers.png'),cell=(200,230),cols=3)
        log_preview('V18_STOUT_'+layout.upper()+'_JPEG',s)
    (OUT/'stout-source-report.json').write_text(json.dumps({'source':old[source.name],'still':old[still.name],'frames':len(sf),'timing_ms':sm,'geometry':{k:geometry[k]['stout'] for k in ('landscape','portrait')}},indent=2)+'\n')
    print('V18_STOUT_DIAGNOSTIC_READY',source.name,len(sf),sm)
    dancer=A/Path(m['characters']['dancer']['motion']).name
    original,ms=frames(dancer);assert len(original)==6 and min(ms)>=60
    result=[];durations=[]
    for i,a in enumerate(original):
        b=original[(i+1)%len(original)]
        segment=[ms[i]//3]*3
        segment[-1]+=ms[i]-sum(segment)
        result.extend([a,intermediate(a,b,1/3),intermediate(a,b,2/3)])
        durations.extend(segment)
    dest=A/'village-character-dancer-v18.webp'
    imgs=[Image.fromarray(a) for a in result]
    # Preserve exact alpha and original key-pose geometry, but encode RGB
    # with the same quality range used by the approved watercolor assets.
    attempts=[]
    for quality in (92,90,88,86,84,82):
        imgs[0].save(dest,save_all=True,append_images=imgs[1:],duration=durations,loop=0,quality=quality,alpha_quality=100,method=6)
        attempts.append({'quality':quality,'bytes':dest.stat().st_size})
        if dest.stat().st_size<=900000:break
    print('V18_WEBP_ENCODING',json.dumps(attempts))
    actual,timing=frames(dest)
    assert len(actual)==18 and timing==durations and sum(timing)==sum(ms)
    assert all(np.array_equal(a[:,:,3],b[:,:,3]) for a,b in zip(actual,result)), 'WebP alpha changed'
    assert all(np.array_equal(actual[i*3][:,:,3],original[i][:,:,3]) for i in range(6))
    errors=[]
    for a,b in zip(actual,result):
        visible=b[:,:,3]>96
        error=np.abs(a[:,:,:3][visible].astype(np.int16)-b[:,:,:3][visible].astype(np.int16))
        errors.append({'mean':round(float(error.mean()),3),'p95':float(np.percentile(error,95))})
    print('V18_RGB_ENCODING_ERROR',json.dumps(errors))
    assert max(e['mean'] for e in errors)<=5 and max(e['p95'] for e in errors)<=18, errors
    dancer_sheet=sheet([(str(i+1)+' / '+str(timing[i])+'ms',Image.fromarray(a)) for i,a in enumerate(actual)],OUT/'dancer-18-frames.png')
    log_preview('V18_DANCER_FRAMES_JPEG',dancer_sheet)
    stats=[]
    for i,fr in enumerate(actual):
        al=fr[:,:,3];bbox=Image.fromarray(al).getbbox()
        stats.append({'frame':i+1,'min':int(al.min()),'max':int(al.max()),'bbox':bbox,'visible_pixels':int(np.count_nonzero(al>32))})
    (OUT/'dancer-alpha-stats.json').write_text(json.dumps(stats,indent=2)+'\n')
    print('V18_DANCER_ALPHA_STATS',json.dumps(stats))
    for i,fr in enumerate(actual):
        al=fr[:,:,3];bbox=Image.fromarray(al).getbbox()
        assert al.min()==0 and al.max()==255 and bbox and bbox[0]>0 and bbox[1]>0 and bbox[2]<al.shape[1] and bbox[3]<al.shape[0],i
        assert .65<=np.count_nonzero(al>32)/np.count_nonzero(original[i//3][:,:,3]>32)<=1.35,i
    assert dest.stat().st_size<=900000
    assert all(record(A/name)==r for name,r in old.items()),'Original asset bytes changed'
    html=Path('index.html');h=html.read_text()
    oldref='assets/'+dancer.name
    tag=r'<img\b[^>]*data-character="dancer"[^>]*>'
    def swap(match):
        assert match[0].count(oldref)==1
        return match[0].replace(oldref,'assets/'+dest.name)
    h,n=re.subn(tag,swap,h);assert n==1
    html.write_text(h)
    m['characters']['dancer']['motion']=m['characters']['dancer']['motion'].replace(dancer.name,dest.name)
    m['assets'][dest.name]=record(dest)
    m['v18_review']={'status':'review','dancer':{'source':old[dancer.name],'candidate':record(dest),'source_frames':6,'output_frames':18,'timing_ms':timing,'method':'bidirectional optical flow, original key pose geometry and exact alpha retained','encoding_attempts':attempts,'rgb_error':errors},'stout':{'source':old[source.name],'still':old[still.name],'status':'diagnosis only, visual review required'}}
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    (OUT/'report.json').write_text(json.dumps(m['v18_review'],indent=2)+'\n')
    print('V18_DANCER_CANDIDATE',json.dumps(m['v18_review']['dancer']))
if __name__=='__main__':main()
