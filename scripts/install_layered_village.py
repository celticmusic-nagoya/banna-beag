"""Restore the director-adopted layered scene from an exact, locally produced archive."""
from pathlib import Path
from io import BytesIO
import hashlib,json,re,zipfile
from PIL import Image, ImageOps

ARCHIVE_SHA='e743f8d429b18c719ff09613b3c8b25005fb03eb8e5d68bb02f909022e0df262'
MANIFEST_SHA='5770a9c78dae97334148e592636610bd22e80df3255d35e0ce06c849bc728bdf'
ARCHIVE=Path('assets/banna-layered-v5-assets.zip')
TEXTS={'manifest.json','scene.html','scene.js.html','scene.css','session.html'}
def sha(b): return hashlib.sha256(b).hexdigest()

def prepare_poster(m,scene,js,css):
    # Compose the exact approved layer stack for initial rendering.
    # No repaint, deformation, or change to any adopted asset.
    root=Path('assets')
    with Image.open(root/'village-background.webp') as im:
        base=im.convert('RGBA')
    order=[k for k in m['order'] if k not in ('clap','stout')]+['table','clap','stout']
    for key in order:
        if key=='table':
            with Image.open(root/'village-table-overlay.webp') as im:
                base.alpha_composite(im.convert('RGBA').resize(base.size))
            continue
        info=m['characters'][key];x,y,w,h=info['rect']
        with Image.open(root/info['still']) as im:
            cel=ImageOps.contain(im.convert('RGBA'),(w,h),Image.Resampling.LANCZOS)
        base.alpha_composite(cel,(x+(w-cel.width)//2,y+(h-cel.height)//2))
    for name,width,quality,limit in [('village-poster.webp',1672,83,750000),('village-poster-small.webp',800,80,160000)]:
        dst=root/name
        base.convert('RGB').resize((width,round(width*941/1672)),Image.Resampling.LANCZOS).save(dst,'WEBP',quality=quality,method=6)
        assert dst.stat().st_size<=limit,(name,dst.stat().st_size)
        print('POSTER',name,dst.stat().st_size,sha(dst.read_bytes()))
    # Only the poster and tiny decorative flame load initially. Hydration is
    # triggered by an intentional hotspot interaction, then swaps atomically.
    scene,n=re.subn(r'<picture>.*?</picture>',lambda _:'<picture class="village-poster"><source media="(max-width:700px)" srcset="assets/village-poster-small.webp"><img src="assets/village-poster.webp" width="1672" height="941" fetchpriority="high" alt="石造りのパブの庭で奏者やダンサーが音楽を楽しむイラスト"></picture><picture class="village-live-background" hidden><source media="(max-width:700px)" data-srcset="assets/village-background-small.webp"><img data-load="assets/village-background.webp" width="1672" height="941" alt="" aria-hidden="true"></picture>',scene,count=1,flags=re.S)
    assert n==1
    scene,n=re.subn(r'<img class="village-layer village-(?:character|table)"[^>]*>',lambda a:re.sub(r'\bsrc="([^"]+)"',r'data-load="\1"',a.group(0)).replace('<img ','<img hidden ',1),scene)
    assert n==12
    # Replace only final character controller; the tooltip and fairy controllers stay.
    js,n=re.subn(r'<script>\(\(\)=>\{const scene=document.querySelector\(\x27\.layered-village\x27\).*?</script>
    assert ARCHIVE.is_file(), 'Upload the exact approved layered-v5 archive to assets/'
    raw=ARCHIVE.read_bytes()
    assert sha(raw)==ARCHIVE_SHA, 'Layered artwork archive does not match approved package'
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==36 and z.testzip() is None
        manifest=z.read('manifest.json')
        assert sha(manifest)==MANIFEST_SHA
        m=json.loads(manifest)
        assert m['scene_size']==[1672,941] and len(m['characters'])==11 and 'clap' in m['characters']
        assert set(z.namelist())==set(m['assets'])|TEXTS
        assert all(re.fullmatch(r'(?:village-[a-z-]+|curragh-session-(?:480|720|1080))\.webp',name) for name in m['assets'])
        assert m['session']['video_sha256']=='8d14a9b1c8fdd22d55b56be43a7a79da63f6ac967c38d0a09668493b77b72946'
        for name,info in m['assets'].items():
            assert z.getinfo(name).file_size==info['bytes']<=1000000
            data=z.read(name);assert sha(data)==info['sha256'],name
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP',name
                if name.startswith('village-character-') or name=='village-fairy-dance.webp':
                    assert im.n_frames==6,name
                if name=='village-lantern-flame.webp':assert im.n_frames==12
                for i in range(im.n_frames):im.seek(i);im.load()
            Path('assets',name).write_bytes(data)
        texts={n:z.read(n).decode('utf-8') for n in TEXTS-{'manifest.json'}}
    texts['scene.html'],texts['scene.js.html'],texts['scene.css']=prepare_poster(m,texts['scene.html'],texts['scene.js.html'],texts['scene.css'])
    htmlp=Path('index.html');html=htmlp.read_text()
    html,n=re.subn(r'<div class="village-view".*?(?=<div id="village-tooltip")',lambda _:texts['scene.html'],html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<script>\(\(\)=>\{const data=\[\["bouzouki".*?</body></html>',lambda _:texts['scene.js.html']+'</body></html>',html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<figure class="session-visual">.*?</figure>',lambda _:texts['session.html'],html,count=1,flags=re.S);assert n==1
    html=re.sub(r'<p><strong>ランタン</strong>：.*?</p>','',html)
    assert html.count('data-character="clap"')==1 and 'data-village="lantern"' not in html
    htmlp.write_text(html)
    css=Path('style.css');css.write_text(css.read_text()+'\n'+texts['scene.css']+'\n#session .session-visual img{width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}\n')
    Path('layered-release-manifest.json').write_bytes(manifest)
    print('LAYERED_ASSETS_VERIFIED: 31 files, 11 independent character animations, fairy, lantern and real session photograph.')
if __name__=='__main__':install()
,lambda _:LIVE_CONTROLLER,js,flags=re.S)
    assert n==1
    css += '\n.layered-village .village-layer[hidden],.layered-village picture[hidden]{display:none!important}.layered-village .village-live-background{position:absolute;inset:0;width:100%;height:100%}\n'
    return scene,js,css

LIVE_CONTROLLER="""<script>(()=>{const scene=document.querySelector('.layered-village'),motion=matchMedia('(prefers-reduced-motion: reduce)'),sprites=[...scene.querySelectorAll('[data-character]')],spots=[...scene.querySelectorAll('.village-spot')],poster=scene.querySelector('.village-poster'),background=scene.querySelector('.village-live-background'),layers=[...scene.querySelectorAll('[data-load]')];let serial=0,ready=false,pending=null;function hydrate(){if(ready)return Promise.resolve();if(pending)return pending;pending=(async()=>{const source=background.querySelector('source');source.srcset=source.dataset.srcset;for(const i of layers)i.src=i.dataset.load;await Promise.all(layers.map(i=>i.decode()));background.hidden=false;for(const i of layers)i.hidden=false;poster.hidden=true;ready=true;scene.dataset.hydrated='true'})().catch(e=>{pending=null;console.warn('Village static poster retained',e);throw e});return pending}async function update(){const id=++serial,key=!motion.matches&&!document.hidden?scene.querySelector('.village-spot[aria-pressed="true"]')?.dataset.village:null;for(const s of sprites)if(s.dataset.character!==key&&s.getAttribute('src')===s.dataset.motion)s.src=s.dataset.still;if(!sprites.some(s=>s.dataset.character===key))return;try{await hydrate()}catch{return}if(id!==serial||motion.matches||document.hidden)return;const s=sprites.find(s=>s.dataset.character===key);if(s.getAttribute('src')===s.dataset.motion)return;const load=new Image();load.onload=()=>{if(serial===id&&!motion.matches&&!document.hidden)s.src=s.dataset.motion};load.src=s.dataset.motion}const observer=new MutationObserver(update);spots.forEach(s=>observer.observe(s,{attributes:true,attributeFilter:['aria-pressed']}));motion.addEventListener?.('change',update);document.addEventListener('visibilitychange',update);addEventListener('pagehide',()=>observer.disconnect());})();</script>"""

def install():
    assert ARCHIVE.is_file(), 'Upload the exact approved layered-v5 archive to assets/'
    raw=ARCHIVE.read_bytes()
    assert sha(raw)==ARCHIVE_SHA, 'Layered artwork archive does not match approved package'
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==36 and z.testzip() is None
        manifest=z.read('manifest.json')
        assert sha(manifest)==MANIFEST_SHA
        m=json.loads(manifest)
        assert m['scene_size']==[1672,941] and len(m['characters'])==11 and 'clap' in m['characters']
        assert set(z.namelist())==set(m['assets'])|TEXTS
        assert all(re.fullmatch(r'(?:village-[a-z-]+|curragh-session-(?:480|720|1080))\.webp',name) for name in m['assets'])
        assert m['session']['video_sha256']=='8d14a9b1c8fdd22d55b56be43a7a79da63f6ac967c38d0a09668493b77b72946'
        for name,info in m['assets'].items():
            assert z.getinfo(name).file_size==info['bytes']<=1000000
            data=z.read(name);assert sha(data)==info['sha256'],name
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP',name
                if name.startswith('village-character-') or name=='village-fairy-dance.webp':
                    assert im.n_frames==6,name
                if name=='village-lantern-flame.webp':assert im.n_frames==12
                for i in range(im.n_frames):im.seek(i);im.load()
            Path('assets',name).write_bytes(data)
        texts={n:z.read(n).decode('utf-8') for n in TEXTS-{'manifest.json'}}
    htmlp=Path('index.html');html=htmlp.read_text()
    html,n=re.subn(r'<div class="village-view".*?(?=<div id="village-tooltip")',lambda _:texts['scene.html'],html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<script>\(\(\)=>\{const data=\[\["bouzouki".*?</body></html>',lambda _:texts['scene.js.html']+'</body></html>',html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<figure class="session-visual">.*?</figure>',lambda _:texts['session.html'],html,count=1,flags=re.S);assert n==1
    html=re.sub(r'<p><strong>ランタン</strong>：.*?</p>','',html)
    assert html.count('data-character="clap"')==1 and 'data-village="lantern"' not in html
    htmlp.write_text(html)
    css=Path('style.css');css.write_text(css.read_text()+'\n'+texts['scene.css']+'\n#session .session-visual img{width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}\n')
    Path('layered-release-manifest.json').write_bytes(manifest)
    print('LAYERED_ASSETS_VERIFIED: 31 files, 11 independent character animations, fairy, lantern and real session photograph.')
if __name__=='__main__':install()
