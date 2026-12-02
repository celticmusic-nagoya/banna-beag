"""Generate v13 review from the exact verified v12 assets, with no new binary upload."""
import hashlib,io,json,os,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from refine_v14_wildlife import prepare_wildlife
from refine_v15_layers import prepare_layers
approval=json.loads(Path("scripts/v13_adoption.json").read_text())
assert approval["version"]=="v13" and approval["status"]=="approved"
assert approval["source_archive_sha256"]=="9112584a0f0a3f2737b7a646a087a786ac579c1b8762ee27e74d5233c7ad33c1"
event=os.environ.get("GITHUB_EVENT_NAME")
assert event=="pull_request" or (event in ("push","workflow_dispatch") and os.environ.get("GITHUB_REF")=="refs/heads/main"), "Only PR QA or main QA may build approved release"
A=Path('assets')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
m_path=Path('layered-release-manifest.json')
m=json.loads(m_path.read_text())
assert m['v12_distance_candidate']['status']=='not_adopted'
keys=['whistle','flute','harp','fiddle','bodhran','dancer','accordion','concertina','bouzouki','clap','stout']
original={p:sha(p) for p in A.glob('village-*.webp')}
D={k:list(v) for k,v in m['v10_revision']['desktop_rects'].items()}
D.update(m['v12_distance_candidate']['landscape'])
D['harp']=m['v11_harp_candidate']['layout']['landscape']
D.update(whistle=[800,222,120,365],flute=[1325,232,162,374])
oldP=m['responsive_revision']['rects']
P={k:list(v) for k,v in oldP.items()}
P.update(dancer=[320,605,365,467],concertina=[621,810,267,440],bouzouki=[-12,824,322,415],clap=[-15,1054,331,376],stout=[575,1055,337,438])
filters={k:(1.025,1.025,1.0) for k in keys}
filters.update(whistle=(1.23,1.15,.98),flute=(1.25,1.15,.98),dancer=(1.035,1.025,1.0),concertina=(1.035,1.025,1.0),bouzouki=(1.05,1.035,1.0),clap=(1.05,1.035,1.0),stout=(1.05,1.035,1.0))
def img(n):
    with Image.open(A/(n+'.webp')) as im:return im.convert('RGBA')
mid=img('village-furniture-mid');moved=Image.new('RGBA',mid.size)
for box,dx in [((0,0,1100,941),-120),((1100,0,1672,941),90)]:
    moved.alpha_composite(mid.crop(box),(box[0]+dx,0))
moved.save(A/'village-furniture-mid.webp',lossless=True,method=6)
def grade(im,f):
    a=np.asarray(im).copy();rgb=a[:,:,:3].astype(np.float32)/255
    sat,con,bright=f
    l=(rgb*np.array([.213,.715,.072],dtype=np.float32)).sum(2,keepdims=True)
    rgb=np.clip(l+(rgb-l)*sat,0,1);rgb=np.clip((rgb-.5)*con+.5,0,1);rgb=np.clip(rgb*bright,0,1)
    a[:,:,:3]=np.rint(rgb*255).astype('uint8')
    return Image.fromarray(a)
def contained(k,r,graded=True):
    im=img('village-still-'+k);x,y,w,h=r;scale=min(w/im.width,h/im.height)
    nw,nh=round(im.width*scale),round(im.height*scale)
    im=im.resize((nw,nh),Image.Resampling.LANCZOS)
    return (grade(im,filters[k]) if graded else im),(x+(w-nw)//2,y+(h-nh)//2)
def contact(k,r):
    im,(x,y)=contained(k,r,False)
    ys,xs=np.where(np.asarray(im)[:,:,3]>96);b=int(ys.max())
    foot=xs[ys>=b-max(4,round(im.height*.035))]
    return x+float(np.median(foot)),y+b,float(foot.max()-foot.min()+1),im.height
shadows={}
for layout,rects,sz,name in [('landscape',D,(1672,941),'village-furniture-shadows'),('portrait',P,(900,1350),'village-portrait-shadows')]:
    existing=img(name);extra=Image.new('RGBA',sz);data=[]
    for k in ['whistle','flute','dancer','harp','concertina']:
        x,y,fw,h=contact(k,rects[k])
        if y>=sz[1] or y<0:continue
        radius=max(12,min(54,fw*.72+8));depth=max(4,round(h*.018))
        for ox,oy,rx,ry,alpha,blur in [(radius*.28,depth*.9,radius*1.35,depth*1.6,58,depth*.9),(0,0,radius*.68,depth*.55,92,max(2,depth*.45))]:
            layer=Image.new('RGBA',sz);draw=ImageDraw.Draw(layer)
            draw.ellipse((x+ox-rx,y+oy-ry,x+ox+rx,y+oy+ry),fill=(65,48,45,alpha))
            extra.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
        data.append({'character':k,'contact':[round(x,2),round(y,2)],'radius':round(radius,2),'depth':depth})
    existing.alpha_composite(extra);existing.save(A/(name+'.webp'),lossless=True,method=6);shadows[layout]=data
markers={k:list(v) for k,v in m['responsive_revision']['markers'].items()}
changed_mobile=['dancer','concertina','bouzouki','clap','stout']
for k in changed_mobile:
    old,new=oldP[k],P[k];x,y=markers[k]
    markers[k]=[round(new[0]+(x-old[0])*new[2]/old[2],2),round(new[1]+(y-old[1])*new[3]/old[3],2)]
markers['dancer']=[round(P['dancer'][0]+P['dancer'][2]*.39,2),round(P['dancer'][1]+P['dancer'][3]*.4,2)]
csspath=Path('style.css');htmlpath=Path('index.html')
css=csspath.read_text();html=htmlpath.read_text()
v14_approval=json.loads(Path("scripts/v14_adoption.json").read_text())
assert v14_approval["version"]=="v14" and v14_approval["status"]=="approved"
wildlife=prepare_wildlife(A)
assert wildlife==v14_approval["wildlife"], "Generated wildlife differs from director-approved review artifact"
m['v14_wildlife_revision'] = {**wildlife, 'status':'approved','approval_record':'scripts/v14_adoption.json','review_artifact':v14_approval['review_artifact_id']}
print("V14_APPROVED_EXACT: both derivatives match approved SHA-256 and size")
old_bg = 'data-load="assets/village-background.webp"'
old_sheep = 'data-ambient="assets/village-sheep.webp"'
assert html.count(old_bg) == 1 and html.count(old_sheep) == 2
html = html.replace(old_bg, 'data-load="assets/village-background-v14.webp"')
html = html.replace(old_sheep, 'data-ambient="assets/village-sheep-grazing-v14.webp"')
html = prepare_layers(A, html, m)
addition='\n/* v13 original-character depth and contact-shadow review */\n'
for k,(sat,con,bright) in filters.items():
    addition+=f'.layered-village [data-character="{k}"]{{filter:saturate({sat}) contrast({con}) brightness({bright})}}\n'
for k in ['whistle','flute']:
    x,y,w,h=D[k];old=m['v12_distance_candidate']['landscape'][k]
    def replace_rect(mt):
        return mt[1]+f'left:{x/1672*100:.4f}%;top:{y/941*100:.4f}%;width:{w/1672*100:.4f}%;height:{h/941*100:.4f}%'+mt[2]
    html,n=re.subn(r'(<img[^>]*data-character="'+k+r'"[^>]*style=")[^"]+("[^>]*>)',replace_rect,html);assert n==1
    def replace_marker(mt):
        mx,my=float(mt[2])/100*1672,float(mt[3])/100*941
        mx=x+(mx-old[0])*w/old[2];my=y+(my-old[1])*h/old[3]
        return mt[1]+f'--x:{mx/1672*100:.4f}%;--y:{my/941*100:.4f}%'+mt[4]
    html,n=re.subn(r'(<button[^>]*data-village="'+k+r'"[^>]*style=")--x:([0-9.]+)%;--y:([0-9.]+)%(;[^>]+>)',replace_marker,html);assert n==1
addition+='@media(max-width:760px){\n'
for k in changed_mobile:
    x,y,w,h=P[k];mx,my=markers[k]
    addition+=f'.layered-village [data-character="{k}"]{{left:{x/900*100:.4f}%!important;top:{y/1350*100:.4f}%!important;width:{w/900*100:.4f}%!important;height:{h/1350*100:.4f}%!important}}\n.layered-village [data-village="{k}"]{{--x:{mx/900*100:.4f}%!important;--y:{my/1350*100:.4f}%!important}}\n'
addition+='}\n';css+=addition
csspath.write_text(css)
html,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda mt:mt[1]+css+mt[2],html,flags=re.S)
assert n==1;htmlpath.write_text(html)
budgets={}
for layout,rects,sz in [('landscape',D,(1672,941)),('portrait',P,(900,1350))]:
    canvas=img('village-background-v14' if layout=='landscape' else 'village-portrait-background')
    assert canvas.size==sz
    prefix = 'village-furniture-' if layout == 'landscape' else 'village-portrait-'
    for k in m['render_order']:
        if k in keys:
            layer,xy=contained(k,rects[k]);canvas.alpha_composite(layer,xy)
            if k == 'concertina':
                canvas.alpha_composite(img(prefix + 'chair-front-v15'))
        else:
            canvas.alpha_composite(img(prefix + ('rear-v15' if k == 'rear' else k)))
    settings=[('village-poster',sz,508916),('village-poster-small',(836,471),134910)] if layout=='landscape' else [('village-portrait-poster',(640,960),170384)]
    for name,size,budget in settings:
        poster=canvas.convert('RGB').resize(size,Image.Resampling.LANCZOS)
        for q in range(90,55,-1):
            b=io.BytesIO();poster.save(b,format='WEBP',quality=q,method=5);data=b.getvalue()
            if len(data)<=budget:break
        assert len(data)<=budget,name
        (A/(name+'.webp')).write_bytes(data)
        budgets[name]={'quality':q,'bytes':len(data),'budget':budget}
        print('V13_POSTER_BUDGET',name,budgets[name])
assert all(sha(p)==digest for p,digest in original.items() if re.match(r'village-(character|still)-',p.name))
m['v13_depth_candidate']={'status':'approved','approval_record':'scripts/v13_adoption.json','base_artifact':15569626892,'landscape':D,'portrait':P,'portrait_markers':markers,'filters':filters,'contact_shadows':shadows,'poster_budgets':budgets,'notes':'Existing 22 character asset bytes retained; approved v13 layout, grading and contact shadows. Publication requires exact-main QA.'}
m['v15_revision']['render_order'] = m['render_order'].copy()
m['v15_revision']['render_order'].insert(m['render_order'].index('concertina')+1, 'chair-front-v15')
for poster in budgets:
    path = A / (poster + '.webp')
    m['v15_revision'].setdefault('posters', {})[path.name] = {'sha256': sha(path), 'bytes': path.stat().st_size}
v15_approval = Path('scripts/v15_adoption.json')
if v15_approval.is_file() or event != 'pull_request':
    review = json.loads(v15_approval.read_text())
    revision = m['v15_revision']
    assert review['status'] == 'approved'
    assert review['files'] == revision['files'] and review['posters'] == revision['posters']
    revision['status'] = 'approved'
m['v12_distance_candidate']['status']='adopted_as_v13_source'
m_path.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
print('V13_DEPTH_PASS: exact source sprites, depth, contact shadows, poster budgets; no publication')

from refine_v16_flock import apply_v16
apply_v16(A,htmlpath,csspath,m_path,m,img,contained,D,keys)
