"""R04 feet release. Rebuild pinned artwork on exact v25.
Original assets stay untouched; approval pins exact tested output.
"""
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image,ImageFilter
import hashlib,io,json,os,re,zipfile
import numpy as np
BASE='6aa092814a87c2aaf4dd1b3f6760b815ce59155f'
DIGEST='5584c4e3bcc0ba010b593b2f24a6deee50bf2fba72a8b46ff15028fd869f61ab'
INPUT='946a09e8d5c2be08133049b8323ebfac37abf004668e2ad177861cbbc24cc81d'
EXPECTED={
 'portrait-foot-contact-shadow.png':'5ed64f271169e78735ab861960666a8b1045d423424361fe18be9665a4216c5f',
 'village-character-bodhran-r04.webp':'f5c46a452dc8dd1123a9c2e46901a885c382a172b929b337e3a3e9fe61add683',
 'village-character-fiddle-r04.webp':'f6f9667cef5e855ec3c93c94caf946e9c885a842ff969112437c71313b272bf8',
 'village-still-bodhran-r04.webp':'ff2eb6e7dda020a731ef817023950ff269a87cfc7651979348923cae3f02b9af',
 'village-still-fiddle-r04.webp':'9d686e68643268c7d69b77ab6464a4374d6bac7c9ecfcdf7f3c0225a4675c521'}
HEIGHT={'fiddle':416,'bodhran':414}
WIDTH={'fiddle':256,'bodhran':199}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def img(p):
    with Image.open(p) as i:return i.convert('RGBA')
class Layers(HTMLParser):
    def __init__(self):super().__init__();self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='img' and 'data-load' in a and ('data-furniture' in a or 'data-character' in a):self.items.append(a)
def grade(im,f):
    a=np.asarray(im).copy();rgb=a[:,:,:3].astype(np.float32)/255
    sat,con,bright=f;l=(rgb*np.array([.213,.715,.072],dtype=np.float32)).sum(2,keepdims=True)
    rgb=np.clip(l+(rgb-l)*sat,0,1);rgb=np.clip((rgb-.5)*con+.5,0,1);rgb=np.clip(rgb*bright,0,1)
    a[:,:,:3]=np.rint(rgb*255).astype('uint8');return Image.fromarray(a)
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/r04_feet_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='R04' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='54729336333150d608209819172f3496e59089b7'
        assert approval['review_run_id']==47584817118 and approval['review_artifact_id']==15959869356
        assert approval['authorization']=="2026-12-05 director approved feet correction and requested main merge; subsequently requested one-foot rhythmic tapping; continuation under existing scoped approval"
    hp,cp,mp=map(Path,('index.html','style.css','layered-release-manifest.json'));A=Path('assets')
    paths=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(A.glob('*.webp'))+[A/'og-banna-beag-v22.jpg']
    before={str(p):sha(p) for p in paths};assert len(before)==93
    assert hashlib.sha256(''.join(f'{v}  {k}\n' for k,v in before.items()).encode()).hexdigest()==DIGEST
    m=json.loads(mp.read_text());assert m['v25_review']['status']=='approved'
    h,c=hp.read_text(),cp.read_text();p=Layers();p.feed(h);assert len(p.items)==17
    zpath=Path('assets/banna-feet-r04-inputs.zip');assert sha(zpath)==INPUT
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None and set(z.namelist())==set(EXPECTED)
        for name,digest in EXPECTED.items():
            data=z.read(name);assert hashlib.sha256(data).hexdigest()==digest
            if name.endswith('.webp'):
                dest=A/name;assert not dest.exists();dest.write_bytes(data)
            else:shadow=Image.open(io.BytesIO(data)).convert('RGBA')
    # Preserve source frame durations, full transparent canvas and fixed region.
    motion={}
    for k in HEIGHT:
        still=A/f'village-still-{k}-r04.webp';anim=A/f'village-character-{k}-r04.webp'
        assert img(still).size==(WIDTH[k],HEIGHT[k])
        with Image.open(anim) as im:
            assert im.size==(WIDTH[k],HEIGHT[k]) and im.n_frames==6
            frames=[];times=[]
            for j in range(6):im.seek(j);frames.append(np.asarray(im.convert('RGBA')).copy());times.append(im.info['duration'])
            assert times==[180,150,180,180,150,180]
            x=156 if k=='fiddle' else 141
            for f in frames:
                v=f[320:,:x];b=frames[0][320:,:x];mask=(v[:,:,3]>0)|(b[:,:,3]>0);assert not np.any((v!=b).any(axis=2)&mask)
            assert any(np.any(f[320:,x:,3]!=frames[0][320:,x:,3]) for f in frames[1:])
            motion[k]={'size':list(im.size),'frames':6,'durations':times,'fixed_region_exact':True}
    sh=img(A/'village-portrait-shadows.webp');assert sh.size==shadow.size==(900,1350);sh.alpha_composite(shadow)
    sh.save(A/'village-portrait-shadows-r04.webp',lossless=True,method=6)
    # Geometry follows actual authored CSS, not approximate hand-entered bounds.
    filters=m['v13_depth_candidate']['filters'];rects={};poster_records={}
    for layout,size,bg,oldposter,newposter,budget in [('landscape',(1672,941),'village-background-v16.webp','village-poster-v16.webp','village-poster-r04.webp',508916),('portrait',(900,1350),'village-portrait-background.webp','village-portrait-poster.webp','village-portrait-poster-r04.webp',170384)]:
        def render(revised):
            canvas=img(A/bg)
            for el in p.items:
                k=el.get('data-character')
                if k:
                    coords=el['style'] if layout=='landscape' else re.findall(r'\.layered-village \[data-character="'+k+r'"\]\{(left:[^}]+)\}',c)[-1]
                    x,y,w,ht=[round(float(re.search(n+r':([\d.-]+)%',coords)[1])*size[i%2]/100) for i,n in enumerate(('left','top','width','height'))]
                    name=el['data-load'];im=img(Path(name));scale=min(w/im.width,ht/im.height);nw,nh=round(im.width*scale),round(im.height*scale);xx=x+(w-nw)//2;yy=y+(ht-nh)//2
                    if revised and k in HEIGHT:
                        # Keep the old contained top-left and scale exactly; expand height only.
                        im=img(A/f'village-still-{k}-r04.webp');nh=round(im.height*scale)
                        rects.setdefault(layout,{})[k]=[xx,yy,nw,nh]
                    layer=grade(im.resize((nw,nh),Image.Resampling.LANCZOS),filters[k]);canvas.alpha_composite(layer,(xx,yy))
                else:
                    path=el.get('data-mobile-load') if layout=='portrait' else el['data-load']
                    if revised and layout=='portrait' and el['data-furniture']=='shadows':path='assets/village-portrait-shadows-r04.webp'
                    canvas.alpha_composite(img(Path(path)).resize(size))
            return canvas.convert('RGB')
        baseline=render(False);revised=render(True);old=Image.open(A/oldposter).convert('RGB');sz=old.size
        baseline=baseline.resize(sz,Image.Resampling.LANCZOS);revised=revised.resize(sz,Image.Resampling.LANCZOS)
        # Local patch only. Do not repaint other approved poster characters.
        b=np.asarray(baseline);v=np.asarray(revised);mask=Image.fromarray(((np.abs(b.astype(int)-v.astype(int)).max(axis=2)>1)*255).astype('uint8')).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1))
        result=Image.composite(revised,old,mask);dst=A/newposter
        for q in range(90,55,-1):
            buf=io.BytesIO();result.save(buf,format='WEBP',quality=q,method=5);data=buf.getvalue()
            if len(data)<=budget:break
        assert len(data)<=budget;dst.write_bytes(data)
        poster_records[newposter]={'sha256':sha(dst),'bytes':len(data),'quality':q,'patch_bbox':list(mask.getbbox())}
    # New asset URLs in exactly the existing markup and preload, preserving all JS.
    replacements={f'assets/village-{prefix}-{k}.webp':f'assets/village-{prefix}-{k}-r04.webp' for k in HEIGHT for prefix in ('still','character')}
    replacements.update({'assets/village-poster-v16.webp':'assets/village-poster-r04.webp','assets/village-portrait-poster.webp':'assets/village-portrait-poster-r04.webp','assets/village-portrait-shadows.webp':'assets/village-portrait-shadows-r04.webp'})
    for old,new in replacements.items():assert old in h;h=h.replace(old,new)
    # Override only the two sprite rectangles, keeping top and original scale.
    addition='\n/* R04 completed feet; old upper-body scale and anchor preserved. */\n'
    for layout,size in [('landscape',(1672,941)),('portrait',(900,1350))]:
        if layout=='portrait':addition+='@media(max-width:760px){\n'
        for k,(x,y,w,ht) in rects[layout].items():
            addition+=f'.layered-village [data-character="{k}"]{{left:{x/size[0]*100:.6f}%!important;top:{y/size[1]*100:.6f}%!important;width:{w/size[0]*100:.6f}%!important;height:{ht/size[1]*100:.6f}%!important}}\n'
        if layout=='portrait':addition+='}\n'
    c+=addition;h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+c+a[2],h,count=1,flags=re.S);assert n==1
    hp.write_text(h);cp.write_text(c)
    assert all(sha(Path(k))==v for k,v in before.items() if k not in ('index.html','style.css'))
    new_files={str(p):sha(p) for p in sorted(A.glob('*-r04.webp'))};assert len(new_files)==7
    m['r04_feet_review']={'status':'review','base':BASE,'source_zip_sha256':INPUT,'original_nonmanifest_sha256':DIGEST,'new_files':new_files,'rects':rects,'posters':poster_records,'motion':motion,'scope':'two musicians, two posters, portrait contact shadow; no other assets or controller edits'}
    if approval is not None:
        assert sha(hp)==approval['review_index_sha256'] and sha(cp)==approval['review_css_sha256']
        assert new_files==approval['new_files']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        final_files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(A.glob('*.webp'))+[A/'og-banna-beag-v22.jpg']
        assert len(final_files)==100
        assert hashlib.sha256(''.join(f'{sha(p)}  {p}\n' for p in final_files).encode()).hexdigest()==approval['release_without_manifest_sha256']
        m['r04_feet_review']['status']='approved'
        m['r04_feet_review']['adoption']=approval
        print('R04_APPROVED_RELEASE_MATCH: exact 100 reviewed non-manifest files')
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');print('R04_REVIEW',json.dumps(m['r04_feet_review']))
if __name__=='__main__':main()
