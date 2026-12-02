"""Pinned v10 replacement dancer and registration-only seating revision."""
from pathlib import Path
from io import BytesIO
from PIL import Image
import hashlib,json,re,zipfile
ARCHIVE_SHA='f5e39d342c9e12ba3632b4fef16f5cc0349be422159dbf303e362a941336b508'
MANIFEST_SHA='953ca35727e0dcad1fec81dbfbade0dc051d82a2732883ee83ff64f93dd1f750'
NAMES={'village-character-dancer.webp','village-still-dancer.webp','village-furniture-mid.webp','village-furniture-rear.webp','village-furniture-shadows.webp','village-portrait-shadows.webp'}
def sha(data):return hashlib.sha256(data).hexdigest()
def install_v10(root,m,scene):
    root=Path(root);raw=(root/'banna-v10-assets.zip').read_bytes()
    assert sha(raw)==ARCHIVE_SHA
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==7 and z.testzip() is None and set(z.namelist())==NAMES|{'manifest.json'}
        mb=z.read('manifest.json');assert sha(mb)==MANIFEST_SHA;rev=json.loads(mb)
        assert set(rev['assets'])==NAMES and set(rev['desktop_rects'])==set(m['characters']) and set(rev['portrait_rects'])==set(m['characters'])
        for name,info in rev['assets'].items():
            assert sha((root/name).read_bytes())==info['prior_sha256'],name
            data=z.read(name);assert len(data)==info['bytes']<=1000000 and sha(data)==info['sha256'],name
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP' and list(im.size)==info['size'] and im.n_frames==info['frames'] and im.mode=='RGBA'
                for k in range(im.n_frames):
                    im.seek(k);im.load()
                    if 'dancer' in name:
                        a=im.getchannel('A');assert a.getextrema()==(0,255)
                        b=a.getbbox();assert b[0]>0 and b[1]>0 and b[2]<im.width and b[3]<im.height
                        if im.n_frames==6:assert im.info['duration']==rev['durations'][k]
                if im.n_frames==6:assert im.info['loop']==0
            (root/name).write_bytes(data);m['assets'][name]={'sha256':info['sha256'],'bytes':info['bytes']}
    for key,r in rev['desktop_rects'].items():
        if r==m['characters'][key]['rect']:continue
        x,y,w,h=r
        scene,n=re.subn(r'(data-character="'+key+r'"[^>]*?style=")[^"]+"',lambda a:a[1]+f'left:{x/1672*100:.4f}%;top:{y/941*100:.4f}%;width:{w/1672*100:.4f}%;height:{h/941*100:.4f}%"',scene,count=1);assert n==1
        m['characters'][key]['rect']=r
        dx,dy=rev['desktop_deltas'][key]
        def marker(a):
            px,py=rev['dancer_desktop_marker'] if key=='dancer' else (float(a[2])+dx/1672*100,float(a[3])+dy/941*100)
            return a[1]+f'{px:.3f}%;--y:{py:.3f}%'
        scene,n=re.subn(r'(data-village="'+key+r'" style="--x:)([\d.]+)%;--y:([\d.]+)%',marker,scene,count=1);assert n==1
    m['responsive_revision']['rects']=rev['portrait_rects'];m['responsive_revision']['markers']=rev['portrait_markers'];m['v10_revision']=rev
    print('VILLAGE_V10_PASS',rev['assets'])
    return scene

def apply_v10(scene,js,css):
    scene+='<div class="village-session-controls" hidden><p role="status">みんなでセッション！</p><button class="village-session-toggle" type="button" aria-pressed="true">演奏を止める</button></div>'
    # Concise natural Japanese and protected instrument names.
    old='伝統音楽に合わせて踊るダンス。ステップダンスでは、上体を安定させながら足さばきを見せます。'
    assert old in js
    js=js.replace(old,'伝統音楽に合わせて踊るアイルランドのダンス。細かな足さばきと軽快なリズムが特徴です。')
    old="panel.querySelector('.village-tooltip-desc').textContent=d[5];"
    assert old in js
    js=js.replace(old,"const desc=panel.querySelector('.village-tooltip-desc');desc.replaceChildren();for(const chunk of d[5].split(/(アイリッシュ音楽|アイリッシュダンス|アイルランド|ステップダンス|ティンホイッスル|ボタンアコーディオン|コンサーティーナ|アングロ式|ティッパー|クリーミーな泡|靴職人)/g)){if(!chunk)continue;if(/^(アイリッシュ音楽|アイリッシュダンス|アイルランド|ステップダンス|ティンホイッスル|ボタンアコーディオン|コンサーティーナ|アングロ式|ティッパー|クリーミーな泡|靴職人)$/.test(chunk)){const term=document.createElement('span');term.className='village-term';term.textContent=chunk;desc.append(term)}else desc.append(document.createTextNode(chunk))}")
    js,n=re.subn(r"<script>\(\(\)=>\{const scene=document.querySelector\('\.village-scene'\),fairy=.*?</script>",lambda _:FAIRY,js,count=1,flags=re.S);assert n==1
    # Preserve existing atomic hydration and orientation switching. Replace only the motion state machine.
    old='let serial=0,epoch=0,ready=false,pending=null;';assert js.count(old)==1
    js=js.replace(old,old+"""const visited=new Set(),control=document.querySelector('.village-session-controls'),toggle=control.querySelector('button');let completed=false,playing=false;function updateControl(){control.hidden=!completed;toggle.disabled=motion.matches;toggle.setAttribute('aria-pressed',String(playing&&!motion.matches));toggle.textContent=motion.matches?'動きを減らす設定が有効です':playing?'演奏を止める':'みんなで演奏する'}toggle.addEventListener('click',()=>{playing=!playing;updateControl();update()});""")
    js,n=re.subn(r'async function update\(\)\{.*?(?=\nfunction switchLayout)',lambda _:SESSION_UPDATE,js,count=1,flags=re.S);assert n==1
    css+=STYLE
    return scene,js,css

SESSION_UPDATE="""async function update(){const id=++serial,active=scene.querySelector('.village-spot[aria-pressed="true"]')?.dataset.village,known=sprites.some(s=>s.dataset.character===active);
if(known){visited.add(active);scene.dataset.discovered=String(visited.size)}
if(!completed&&visited.size===sprites.length&&!active&&!scene.querySelector('.village-fairy[aria-pressed="true"]')){completed=true;playing=true;scene.dataset.sessionComplete='true'}
updateControl();const all=completed&&playing&&!motion.matches&&!document.hidden;if(!all)scene.dataset.sessionPlaying='false';
const desired=new Set(!motion.matches&&!document.hidden?(all?sprites.map(s=>s.dataset.character):known?[active]:[]):[]);
for(const s of sprites)if(!desired.has(s.dataset.character)&&s.getAttribute('src')===s.dataset.motion)s.src=s.dataset.still;
if(!desired.size)return;try{await hydrate()}catch{return}if(id!==serial||motion.matches||document.hidden)return;
const targets=sprites.filter(s=>desired.has(s.dataset.character)&&s.getAttribute('src')!==s.dataset.motion);
try{await Promise.all(targets.map(s=>{const i=new Image();i.src=s.dataset.motion;return i.decode()}))}catch{return}
if(id!==serial||motion.matches||document.hidden)return;for(const s of targets)s.src=s.dataset.motion;
scene.dataset.sessionPlaying=String(all)}"""
FAIRY="""<script>(()=>{const scene=document.querySelector('.village-scene'),fairy=scene.querySelector('.village-fairy'),sprite=fairy.querySelector('img'),motion=matchMedia('(prefers-reduced-motion: reduce)');let visible=false,timer;
const pressed=()=>fairy.getAttribute('aria-pressed')==='true';function clear(){clearTimeout(timer)}
function hide(){clear();fairy.hidden=true;fairy.classList.remove('is-crossing');sprite.src='assets/village-fairy-still.webp'}
function syncSprite(){if(fairy.hidden)return;sprite.src=visible&&!document.hidden&&!motion.matches&&!pressed()?'assets/village-fairy-dance.webp':'assets/village-fairy-still.webp'}
function schedule(first=false){clear();if(!visible||document.hidden||pressed())return;if(motion.matches){sprite.src='assets/village-fairy-still.webp';fairy.style.removeProperty('left');fairy.style.removeProperty('top');fairy.hidden=false;return}timer=setTimeout(spawn,first?6500+Math.random()*4500:15000+Math.random()*22000)}
function spawn(){if(!visible||document.hidden||motion.matches||pressed())return;// Keep the v10 timed encounter, using a clear route for each composition.
const points=matchMedia('(max-width:760px)').matches
    ?[[43,30],[46,32],[49,33],[52,33.5],[55,32]]
    :[[3,35],[5,38],[7,40],[9,41],[11,39]];
if(Math.random()<.5)points.reverse();
points.forEach((p,i)=>{fairy.style.setProperty('--fx'+i,p[0]+'%');fairy.style.setProperty('--fy'+i,p[1]+'%')});fairy.style.setProperty('--fairy-duration',(9+Math.random()*5)+'s');fairy.style.removeProperty('left');fairy.style.removeProperty('top');sprite.style.transform=points[1][0]<points[0][0]?'scaleX(-1)':'';sprite.src='assets/village-fairy-dance.webp';fairy.hidden=false;fairy.classList.remove('is-crossing');void fairy.offsetWidth;fairy.classList.add('is-crossing')}
fairy.addEventListener('animationend',e=>{if(e.target!==fairy||e.animationName!=='village-fairy-cross'||pressed())return;hide();schedule()});
const observer=new IntersectionObserver(entries=>{const was=visible;visible=entries[0].isIntersecting;if(visible&&!was)schedule(true);else if(!visible){if(!pressed())hide();else syncSprite()}},{threshold:.05});observer.observe(scene);
new MutationObserver(records=>{
if(!fairy.hidden)syncSprite();
if(pressed()||motion.matches||!records.some(record=>record.oldValue==='true'))return;
if(!visible||document.hidden)hide();
else if(!fairy.classList.contains('is-crossing'))schedule();
}).observe(fairy,{attributeFilter:['aria-pressed'],attributeOldValue:true});
motion.addEventListener('change',()=>{hide();schedule(true)});
matchMedia('(max-width:760px)').addEventListener('change',()=>{if(!pressed()){hide();schedule(true)}});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&!pressed())hide();else if(fairy.hidden)schedule(true);else syncSprite()});addEventListener('pagehide',()=>{clear();observer.disconnect()})})();</script>"""
STYLE="""
.village-tooltip{box-sizing:border-box;width:min(340px,calc(100% - 16px));padding:.72rem 2.3rem .78rem .9rem;background:rgba(255,249,233,.78);backdrop-filter:blur(2px);-webkit-backdrop-filter:blur(2px);border-color:#86957980;box-shadow:0 3px 12px #263e3026}
.village-tooltip h2{line-height:1.45;text-wrap:balance}
.village-tooltip-desc{font-size:.86rem;line-height:1.7;line-break:strict;word-break:normal;overflow-wrap:break-word;text-wrap:pretty}
.village-term{display:inline-block;white-space:nowrap;max-width:100%}
.layered-village .village-fairy{width:clamp(44px,4vw,60px);height:clamp(44px,4vw,60px);display:grid;place-items:center;transform:translate(-50%,-50%);filter:none}
.layered-village .village-fairy[hidden]{display:none}
.layered-village .village-fairy img{width:min(68%,38px);height:min(68%,38px);opacity:.76;transition:opacity .15s}
.layered-village .village-fairy[aria-pressed=true] img,.layered-village .village-fairy:focus-visible img{opacity:1}
.layered-village .village-fairy.is-crossing{animation:village-fairy-cross var(--fairy-duration,12s) linear both;animation-play-state:running!important}
.layered-village .village-fairy.is-crossing[aria-pressed=true]{animation-play-state:paused!important}
@keyframes village-fairy-cross{0%{left:var(--fx0);top:var(--fy0)}25%{left:var(--fx1);top:var(--fy1)}50%{left:var(--fx2);top:var(--fy2)}75%{left:var(--fx3);top:var(--fy3)}100%{left:var(--fx4);top:var(--fy4)}}
.village-session-controls{display:flex;align-items:center;justify-content:center;gap:.8rem;margin-top:.6rem;color:#365540;font-size:.86rem;flex-wrap:wrap}
.village-session-controls[hidden]{display:none}
.village-session-controls p{margin:0}
.village-session-toggle{font:inherit;padding:.5rem .8rem;min-height:44px;border:1px solid #829474;background:#f7f0df;color:#2c4938;border-radius:8px;cursor:pointer}
@media(max-width:760px){.village-tooltip:not([hidden]){background:rgba(255,249,233,.88);padding:.65rem 2.2rem .7rem .8rem;max-width:calc(100vw - 24px);width:auto}.layered-village .village-fairy{width:44px;height:44px}}
@media(prefers-reduced-motion:reduce){.layered-village .village-fairy.is-crossing{animation:none!important}.layered-village .village-fairy img{transition:none}}
"""
