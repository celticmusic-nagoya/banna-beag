from pathlib import Path
import hashlib,re
from PIL import Image, ImageOps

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
        print('POSTER',name,dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest())
    # Only the poster and tiny decorative flame load initially. Hydration is
    # triggered by an intentional hotspot interaction, then swaps atomically.
    scene,n=re.subn(r'<picture>.*?</picture>',lambda _:'<picture class="village-poster"><source media="(max-width:700px)" srcset="assets/village-poster-small.webp"><img src="assets/village-poster.webp" width="1672" height="941" fetchpriority="high" alt="石造りのパブの庭で奏者やダンサーが音楽を楽しむイラスト"></picture><picture class="village-live-background" hidden><source media="(max-width:700px)" data-srcset="assets/village-background-small.webp"><img data-load="assets/village-background.webp" width="1672" height="941" alt="" aria-hidden="true"></picture>',scene,count=1,flags=re.S)
    assert n==1
    scene,n=re.subn(r'<img class="village-layer village-(?:character|table)"[^>]*>',lambda a:re.sub(r'\bsrc="([^"]+)"',r'data-load="\1"',a.group(0)).replace('<img ','<img hidden ',1),scene)
    assert n==12
    # Replace only final character controller; the tooltip and fairy controllers stay.
    before,tag,tail=js.rstrip().rpartition('<script>')
    assert tag and tail.startswith("(()=>{const scene=document.querySelector('.layered-village')") and tail.endswith('</script>')
    js=before+LIVE_CONTROLLER
    css += '\n.layered-village .village-layer[hidden],.layered-village picture[hidden]{display:none!important}.layered-village .village-live-background{position:absolute;inset:0;width:100%;height:100%}\n'
    return scene,js,css

LIVE_CONTROLLER="""<script>(()=>{const scene=document.querySelector('.layered-village'),motion=matchMedia('(prefers-reduced-motion: reduce)'),sprites=[...scene.querySelectorAll('[data-character]')],spots=[...scene.querySelectorAll('.village-spot')],poster=scene.querySelector('.village-poster'),background=scene.querySelector('.village-live-background'),layers=[...scene.querySelectorAll('[data-load]')];let serial=0,ready=false,pending=null;function hydrate(){if(ready)return Promise.resolve();if(pending)return pending;pending=(async()=>{const source=background.querySelector('source');source.srcset=source.dataset.srcset;for(const i of layers)i.src=i.dataset.load;await Promise.all(layers.map(i=>i.decode()));background.hidden=false;for(const i of layers)i.hidden=false;poster.hidden=true;ready=true;scene.dataset.hydrated='true'})().catch(e=>{pending=null;console.warn('Village static poster retained',e);throw e});return pending}async function update(){const id=++serial,key=!motion.matches&&!document.hidden?scene.querySelector('.village-spot[aria-pressed="true"]')?.dataset.village:null;for(const s of sprites)if(s.dataset.character!==key&&s.getAttribute('src')===s.dataset.motion)s.src=s.dataset.still;if(!sprites.some(s=>s.dataset.character===key))return;try{await hydrate()}catch{return}if(id!==serial||motion.matches||document.hidden)return;const s=sprites.find(s=>s.dataset.character===key);if(s.getAttribute('src')===s.dataset.motion)return;const load=new Image();load.onload=()=>{if(serial===id&&!motion.matches&&!document.hidden)s.src=s.dataset.motion};load.src=s.dataset.motion}const observer=new MutationObserver(update);spots.forEach(s=>observer.observe(s,{attributes:true,attributeFilter:['aria-pressed']}));motion.addEventListener?.('change',update);document.addEventListener('visibilitychange',update);addEventListener('pagehide',()=>observer.disconnect());})();</script>"""
