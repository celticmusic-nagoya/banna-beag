"""Exact v9 portrait assets and shared PC/mobile character animations."""
from pathlib import Path
from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image, ImageOps
import hashlib,json,re,zipfile
from restore_lantern_motion import restore_lantern
ARCHIVE_SHA='d929440c7f02963f5c3f6645735f98e5b8aa433d01da548edf0af59b65db504a'
MANIFEST_SHA='23ec882d8e1762a3e5c3397297a04c69f49f01f047db23c3326a4fc1eed57c2a'
W,H=900,1350
FURNITURE=('shadows','rear','mid','front','props')
def sha(b):return hashlib.sha256(b).hexdigest()
def install_responsive(root,m):
    root=Path(root);raw=(root/'banna-v9-responsive-assets.zip').read_bytes();assert sha(raw)==ARCHIVE_SHA
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==9 and z.testzip() is None
        mb=z.read('manifest.json');assert sha(mb)==MANIFEST_SHA
        v=json.loads(mb);assert v['scene_size']==[W,H] and v['order']==m['render_order']
        assert set(v['rects'])==set(m['characters']) and set(v['markers'])==set(m['characters'])|{'castle'}
        assert set(v['shared_characters'])==set(m['characters'])-{'dancer'}
        for key,d in v['shared_characters'].items():
            c=m['characters'][key]
            assert sha((root/c['motion']).read_bytes())==d['motion_sha256']
            assert sha((root/c['still']).read_bytes())==d['still_sha256']
        assert sha((root/'village-character-dancer.webp').read_bytes())==v['dancer']['source_motion_sha256']
        assert sha((root/'village-still-dancer.webp').read_bytes())==v['dancer']['source_still_sha256']
        names={'village-character-dancer.webp','village-still-dancer.webp','village-portrait-background.webp'}|{f'village-portrait-{k}.webp' for k in FURNITURE}
        assert set(z.namelist())==names|{'manifest.json'} and set(v['assets'])==names
        for name,info in v['assets'].items():
            data=z.read(name);assert len(data)==info['bytes']<=1000000 and sha(data)==info['sha256']
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP' and list(im.size)==info['size'] and im.n_frames==info['frames']
                for k in range(im.n_frames):
                    im.seek(k);im.load()
                    if name=='village-character-dancer.webp':
                        assert im.info['duration']==v['dancer']['durations'][k]
                        assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
                if name=='village-character-dancer.webp':assert im.n_frames==6 and im.info['loop']==0
            (root/name).write_bytes(data);m['assets'][name]={'sha256':info['sha256'],'bytes':info['bytes']}
        m['responsive_revision']=v

def prepare_portrait(root,m):
    root=Path(root);v=m['responsive_revision']
    # Build portrait poster from the very same assets used by live DOM.
    base=Image.open(root/'village-portrait-background.webp').convert('RGBA')
    for k in v['order']:
        if k in FURNITURE:base.alpha_composite(Image.open(root/f'village-portrait-{k}.webp').convert('RGBA'))
        else:
            x,y,w,h=v['rects'][k]
            cel=ImageOps.contain(Image.open(root/m['characters'][k]['still']).convert('RGBA'),(w,h),Image.Resampling.LANCZOS)
            base.alpha_composite(cel,(x+(w-cel.width)//2,y+(h-cel.height)//2))
    poster=root/'village-portrait-poster.webp'
    for quality in [83,80,76,72,68]:
        base.convert('RGB').resize((640,960),Image.Resampling.LANCZOS).save(poster,'WEBP',quality=quality,method=6)
        if poster.stat().st_size<=190000:break
    assert poster.stat().st_size<=190000
    # Preserve the original 12-frame flame and sample a new clean plate at its portrait registration.
    with TemporaryDirectory() as tmp:
        t=Path(tmp);name='village-lantern-flame.webp';(t/name).write_bytes((root/name).read_bytes())
        fm={'scene_size':[W,H],'lantern_rect':v['flame_rect'],'assets':{name:dict(m['assets'][name])}}
        restore_lantern(t,fm,plate_background=base)
        (root/'village-portrait-flame.webp').write_bytes((t/name).read_bytes())
    for name in ('village-portrait-poster.webp','village-portrait-flame.webp'):
        q=root/name;m['assets'][name]={'sha256':sha(q.read_bytes()),'bytes':q.stat().st_size}
    print('RESPONSIVE_V9_PASS',len(v['shared_characters']),m['assets']['village-portrait-poster.webp'],m['assets']['village-character-dancer.webp'])

def apply_responsive(m,scene,js,css):
    v=m['responsive_revision']
    # Keep one set of semantic buttons and characters; art-direction selects the layout.
    scene=scene.replace('media="(max-width:700px)" srcset="assets/village-poster-small.webp"','media="(max-width:760px)" srcset="assets/village-portrait-poster.webp" width="640" height="960"')
    scene=scene.replace('media="(max-width:700px)" data-srcset="assets/village-background-small.webp"','media="(max-width:760px)" data-srcset="assets/village-portrait-background.webp" width="900" height="1350"')
    assert scene.count('village-portrait-poster.webp')==1 and scene.count('village-portrait-background.webp')==1
    for key in FURNITURE:
        old=f'data-load="assets/village-furniture-{key}.webp"'
        assert scene.count(old)==1
        scene=scene.replace(old,old+f' data-mobile-load="assets/village-portrait-{key}.webp"')
    # Responsive flame source and independent box; image keeps the old QA selector.
    old=re.search(r'<img class="village-layer village-flame"[^>]*>',scene).group(0)
    img=re.sub(r'style="[^"]+"','style="inset:0;width:100%;height:100%"',old)
    coords=m['lantern_rect'];x,y,w,h=coords
    pic=f'<picture class="village-flame-picture" style="left:{x/1672*100:.4f}%;top:{y/941*100:.4f}%;width:{w/1672*100:.4f}%;height:{h/941*100:.4f}%"><source media="(max-width:760px)" srcset="assets/village-portrait-flame.webp">{img}</picture>'
    scene=scene.replace(old,pic)
    css+="""
.layered-village{overflow:hidden;border-radius:16px}
.layered-village .village-spot span{width:10px;height:10px;opacity:.58;background:#e9d2a2;border:1px solid #fff6dd;box-shadow:0 0 0 1px #344e3980;transition:opacity .15s,transform .15s}
.layered-village .village-spot span::before{width:3px;height:3px}
.layered-village .village-spot:hover span,.layered-village .village-spot[aria-pressed=true] span,.layered-village .village-spot:focus-visible span{opacity:1;transform:scale(1.18);box-shadow:0 0 0 1px #344e3999}
.layered-village .village-fairy.is-crossing{animation-play-state:running}
.layered-village .village-fairy.is-crossing[aria-pressed=true]{animation-play-state:paused}
.layered-village picture.village-flame-picture{position:absolute;z-index:1;pointer-events:none;overflow:visible;border-radius:0}
@media(max-width:760px){
.layered-village{aspect-ratio:900/1350;border-radius:10px}
.layered-village .village-spot{width:clamp(30px,7vw,44px);height:clamp(30px,7vw,44px)}
.layered-village .village-spot span{width:9px;height:9px;opacity:.55}
.layered-village .village-fairy{width:42px;height:48px}
.village-tooltip:not([hidden]){position:fixed;z-index:20;left:12px!important;right:12px;top:auto!important;bottom:12px;width:auto;margin:0;background:rgba(255,249,233,.94);box-shadow:0 3px 18px #263e3038}
.village-tooltip[data-mobile-side=top]:not([hidden]){top:12px!important;bottom:auto}
"""
    for k,(x,y,w,h) in v['rects'].items():
        css+=f'.layered-village [data-character="{k}"]{{left:{x/W*100:.4f}%!important;top:{y/H*100:.4f}%!important;width:{w/W*100:.4f}%!important;height:{h/H*100:.4f}%!important}}\n'
    for k,(x,y) in v['markers'].items():
        css+=f'.layered-village [data-village="{k}"]{{--x:{x/W*100:.4f}%!important;--y:{y/H*100:.4f}%!important}}\n'
    x,y,w,h=v['flame_rect']
    css+=f'.layered-village .village-flame-picture{{left:{x/W*100:.4f}%!important;top:{y/H*100:.4f}%!important;width:{w/W*100:.4f}%!important;height:{h/H*100:.4f}%!important}}\n}}\n'
    # Keep the tooltip visible near the tapped player rather than scrolling to the bottom.
    old='if(!current||mobile.matches)return;const anchor='
    assert js.count(old)==1
    js=js.replace(old,'if(!current)return;if(mobile.matches){const a=scene.querySelector(\'[data-village="\'+current+\'"]\').getBoundingClientRect();panel.dataset.mobileSide=a.top>innerHeight*.55?"top":"bottom";return}const anchor=')
    # Remove focus-only end/visibility conditions; aria-pressed is the only pause state.
    assert "||fairy.matches(':focus')" in js
    js=js.replace("||fairy.matches(':focus')","").replace("&&!fairy.matches(':focus')","")
    # Replace hydration controller with breakpoint-aware atomic switch.
    before,tag,tail=js.rstrip().rpartition('<script>');assert tag and 'function hydrate()' in tail
    js=before+CONTROLLER
    return scene,js,css

CONTROLLER="""<script>(()=>{const scene=document.querySelector('.layered-village'),motion=matchMedia('(prefers-reduced-motion: reduce)'),portrait=matchMedia('(max-width:760px)'),sprites=[...scene.querySelectorAll('[data-character]')],spots=[...scene.querySelectorAll('.village-spot')],poster=scene.querySelector('.village-poster'),background=scene.querySelector('.village-live-background'),layers=[...scene.querySelectorAll('[data-load]')];let serial=0,epoch=0,ready=false,pending=null;
function hydrate(){if(ready)return Promise.resolve();if(pending)return pending;const e=epoch;pending=(async()=>{const source=background.querySelector('source');source.srcset=source.dataset.srcset;for(const i of layers)i.src=portrait.matches&&i.dataset.mobileLoad?i.dataset.mobileLoad:i.dataset.load;await Promise.all(layers.map(i=>i.decode()));if(e!==epoch)throw Error('Layout changed');background.hidden=false;for(const i of layers)i.hidden=false;poster.hidden=true;ready=true;scene.dataset.hydrated='true';scene.dataset.layout=portrait.matches?'portrait':'landscape'})().catch(err=>{if(e===epoch){pending=null;console.warn('Village poster retained',err)}throw err});return pending}
async function update(){const id=++serial,key=!motion.matches&&!document.hidden?scene.querySelector('.village-spot[aria-pressed="true"]')?.dataset.village:null;for(const s of sprites)if(s.dataset.character!==key&&s.getAttribute('src')===s.dataset.motion)s.src=s.dataset.still;if(!sprites.some(s=>s.dataset.character===key))return;try{await hydrate()}catch{return}if(id!==serial||motion.matches||document.hidden)return;const s=sprites.find(s=>s.dataset.character===key);if(s.getAttribute('src')===s.dataset.motion)return;const load=new Image();load.onload=()=>{if(serial===id&&!motion.matches&&!document.hidden)s.src=s.dataset.motion};load.src=s.dataset.motion}
function switchLayout(){++epoch;++serial;ready=false;pending=null;poster.hidden=false;background.hidden=true;for(const i of layers){i.hidden=true;i.removeAttribute('src')}delete scene.dataset.hydrated;delete scene.dataset.layout;background.querySelector('source').removeAttribute('srcset');update()}
const observer=new MutationObserver(update);spots.forEach(s=>observer.observe(s,{attributes:true,attributeFilter:['aria-pressed']}));portrait.addEventListener('change',switchLayout);motion.addEventListener?.('change',update);document.addEventListener('visibilitychange',update);addEventListener('pagehide',()=>observer.disconnect());})();</script>"""
