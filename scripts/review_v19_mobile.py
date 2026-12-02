"""v19 mobile interaction-only candidate; preserve every approved WebP byte."""
import hashlib,json,re,os
from pathlib import Path

STYLE = """
/* v19: stable mobile information card and invisible, accessible touch targets. */
@media(max-width:760px){
 .layered-village{touch-action:pan-y pinch-zoom}
 .layered-village .village-spot{width:clamp(44px,11vw,56px);height:clamp(44px,11vw,56px);touch-action:pinch-zoom}
 .layered-village .village-fairy{touch-action:pinch-zoom}
 .layered-village .village-spot span,.layered-village .village-spot:hover span,.layered-village .village-spot[aria-pressed=true] span,.layered-village .village-spot:focus-visible span{opacity:0;transform:none}
 .layered-village .village-spot::after{content:"";position:absolute;inset:-6px;border-radius:50%;pointer-events:none;opacity:0;background:radial-gradient(ellipse,rgba(255,244,200,.34),rgba(255,244,200,0) 70%);transition:opacity .16s}
 .layered-village .village-spot[aria-pressed=true]::after,.layered-village .village-spot:focus-visible::after{opacity:1}
 .layered-village[data-explore-hint=true] :is([data-village=harp],[data-village=dancer],[data-village=whistle])::after{animation:v19-discover 1.4s ease-in-out 2}
 .village-tooltip:not([hidden]),.village-tooltip[data-mobile-side]:not([hidden]){
  position:fixed;z-index:20;box-sizing:border-box;top:auto!important;left:50%!important;right:auto!important;
  bottom:max(8px,env(safe-area-inset-bottom,0px))!important;transform:translateX(-50%)!important;
  width:min(360px,calc(100% - 24px))!important;max-width:none;margin:0;
  padding:8px 40px 9px 12px;background:rgba(255,249,233,.86);
  border:1px solid rgba(83,109,77,.38);border-radius:12px;box-shadow:0 3px 12px rgba(38,62,48,.16);
  backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);
  pointer-events:none;
 }
 .village-tooltip .village-tooltip-en{font-size:11px;line-height:1.2;letter-spacing:.035em}
 .village-tooltip h2{font-size:16px;line-height:1.3;margin:3px 0 4px}
 .village-tooltip .village-tooltip-desc{font-size:13px;line-height:1.5;overflow-wrap:anywhere;text-wrap:pretty}
 .village-tooltip .village-close{pointer-events:auto;touch-action:manipulation;right:0;top:0;min-width:44px;width:44px;height:44px;font-size:19px}
 .village-hint{font-size:.85rem;line-height:1.65;text-wrap:pretty}
}
@keyframes v19-discover{0%,100%{opacity:0}50%{opacity:.85}}
@media(prefers-reduced-motion:reduce){
 .layered-village .village-spot::after{transition:none}
 .layered-village[data-explore-hint=true] .village-spot::after{animation:none}
}
"""
GESTURE = """
// v19: native one-finger exploration from a player; blank-scene scroll and pinch zoom remain native.
let exploreTouch=null,swallowTouch=null,exploreHintShown=false,exploreHintTimer,lastTouchAt=-Infinity;
document.addEventListener('pointerdown',e=>{
 if(!mobile.matches||e.pointerType!=='touch'||!e.isPrimary)return;
 lastTouchAt=performance.now();swallowTouch=null;
},true);
// Explicit touch dismissal is independent of compatibility mouse events.
// Keyboard and mouse still use the original click / focus-restoration route.
closeButton.addEventListener('pointerup',e=>{
 if(!mobile.matches||e.pointerType!=='touch'||!e.isPrimary)return;
 lastTouchAt=performance.now();swallowTouch=null;exploreTouch=null;
 e.preventDefault();close(false);
});
function endHint(){clearTimeout(exploreHintTimer);delete scene.dataset.exploreHint}
function targetAt(x,y){
 const r=scene.getBoundingClientRect();
 if(x<r.left||x>r.right||y<r.top||y>r.bottom)return null;
 const hit=document.elementFromPoint(x,y)?.closest('.village-spot,.village-fairy');
 if(hit&&scene.contains(hit)&&!hit.hidden)return hit;
 // The marker is only a registration point: also accept touches on the actual
 // character's portrait bounds. Resolve overlap by nearest registered marker.
 let best=null,score=Infinity;
 for(const b of buttons){
  if(b.hidden||!b.dataset.touchRect)continue;
  const [bx,by,bw,bh]=b.dataset.touchRect.split(',').map(Number);
  const px=(x-r.left)/r.width*900,py=(y-r.top)/r.height*1350;
  if(px<bx||px>bx+bw||py<by||py>by+bh)continue;
  const q=b.getBoundingClientRect(),d=Math.hypot(x-q.left-q.width/2,y-q.top-q.height/2);
  if(d<score){score=d;best=b}
 }
 return best;
}
function exploreShow(b){
 if(!b)return;
 if(current!==b.dataset.village||panel.hidden||b.getAttribute('aria-pressed')!=='true')show(b,true);
}
function maybeComplete(){
 requestAnimationFrame(()=>{
  if(!mobile.matches||exploreTouch||scene.dataset.sessionComplete==='true'||scene.dataset.discovered!==String(scene.querySelectorAll('[data-character]').length)||current==='fairy')return;
  // Discovery completion no longer requires closing the information card.
  buttons.forEach(b=>b.setAttribute('aria-pressed','false'));
 });
}
scene.addEventListener('pointerdown',e=>{
 if(!mobile.matches||e.pointerType!=='touch'||!e.isPrimary)return;
 endHint();
 const direct=e.target.closest('.village-spot,.village-fairy');
 exploreTouch={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false,handled:false};
 if(direct&&scene.contains(direct)&&!direct.hidden){exploreShow(direct);exploreTouch.handled=true}
});
scene.addEventListener('pointermove',e=>{
 const t=exploreTouch;
 if(!t||t.id!==e.pointerId||!mobile.matches)return;
 if(!t.moved&&Math.hypot(e.clientX-t.x,e.clientY-t.y)<6)return;
 t.moved=true;
 const b=targetAt(e.clientX,e.clientY);
 if(b){exploreShow(b);t.handled=true}
});
function finishExplore(e,cancelled=false){
 const t=exploreTouch;if(!t||t.id!==e.pointerId)return;
 exploreTouch=null;lastTouchAt=performance.now();
 if(!cancelled&&!t.moved&&!t.handled){
  const b=targetAt(e.clientX,e.clientY);if(b){exploreShow(b);t.handled=true}
 }
 if(t.handled||t.moved)swallowTouch={x:e.clientX,y:e.clientY,time:performance.now()};
 if(!cancelled)maybeComplete();
}
scene.addEventListener('pointerup',e=>finishExplore(e));
scene.addEventListener('pointercancel',e=>finishExplore(e,true));
scene.addEventListener('click',e=>{
 const t=swallowTouch;
 if(!mobile.matches||!t||performance.now()-t.time>700||e.detail===0)return;
 if(Math.hypot(e.clientX-t.x,e.clientY-t.y)<24&&(e.pointerType==='touch'||e.sourceCapabilities?.firesTouchEvents||!e.pointerType||e.pointerType==='mouse')){
  swallowTouch=null;e.preventDefault();e.stopImmediatePropagation();
 }
},true);
const exploreObserver=new IntersectionObserver(([entry])=>{
 if(entry.isIntersecting&&entry.intersectionRatio>=.08){
  if(mobile.matches&&!exploreHintShown&&!motion.matches){exploreHintShown=true;scene.dataset.exploreHint='true';exploreHintTimer=setTimeout(endHint,2900)}
 }else if(mobile.matches){
  endHint();exploreTouch=null;if(current)close();
 }
},{threshold:[0,.08]});
exploreObserver.observe(scene);
mobile.addEventListener('change',()=>{exploreTouch=null;swallowTouch=null;endHint();if(current)place()});
motion.addEventListener('change',endHint);
addEventListener('pagehide',()=>{endHint();exploreObserver.disconnect()},{once:true});
"""

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request', 'v19 requires review before main integration'
    root=Path('assets')
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('*.webp')}
    hpath=Path('index.html');cpath=Path('style.css')
    mpath=Path('layered-release-manifest.json');m=json.loads(mpath.read_text())
    assert m['v18_review']['status']=='approved'
    h=hpath.read_text()
    def one(old,new):
        nonlocal h
        assert h.count(old)==1,old
        h=h.replace(old,new,1)
    one('イラストの印を選ぶと、楽器や小物の解説が開きます。','人物や楽器に触れたり、なぞったりしてみてください。')
    # Touch bounds use the approved portrait composition, not regenerated art.
    for key,rect in m['v13_depth_candidate']['portrait'].items():
        pattern=r'(<button\b[^>]*\bdata-village="'+re.escape(key)+r'")'
        h,n=re.subn(pattern,lambda x:x[0]+' data-touch-rect="'+','.join(map(str,rect))+'"',h,count=1)
        assert n==1,key
    pattern=r'<script>\(\(\)=>\{const data=\[\[.*?</script>'
    def controller(match):
        s=match[0]
        old=r'if\(mobile\.matches\)\{[^{}]*panel\.dataset\.mobileSide=[^{}]*;return\}'
        s,n=re.subn(old,"if(mobile.matches){panel.dataset.mobileSide='bottom';panel.style.removeProperty('left');panel.style.removeProperty('top');return}",s,count=1)
        assert n==1,'mobile positioning controller not found'
        # Never jump the page to reveal the compact fixed card.
        s=re.sub(r"if\(activate&&mobile\.matches&&panel\.getBoundingClientRect\(\)\.bottom>innerHeight\)panel\.scrollIntoView\(\{[^{}]*\}\)",'',s)
        # Touch compatibility hover must not reopen a just-dismissed card.
        old="(e.pointerType==='mouse'||e.pointerType==='pen')"
        assert s.count(old)==1
        s=s.replace(old,"(e.pointerType==='mouse'||e.pointerType==='pen')&&(!mobile.matches||performance.now()-lastTouchAt>800)")
        assert s.endswith('})();</script>') and 'let current=' in s
        return s[:-len('})();</script>')]+GESTURE+'})();</script>'
    h,n=re.subn(pattern,controller,h,count=1,flags=re.S);assert n==1
    css=cpath.read_text()+STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S)
    assert n==1
    assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest for name,digest in before.items())
    assert len(before)==len(list(root.glob('*.webp')))
    hpath.write_text(h);cpath.write_text(css)
    m['v19_mobile_review']={'status':'review','base':'cfde6fec5cf14ce3d3e9964f4b077d1b6a495026','unchanged_webp_count':len(before),'card':'compact fixed bottom, pointer-transparent except close','touch':'registered player drag; blank native vertical scroll; pinch zoom; no permanent mobile markers','artwork':'unchanged'}
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V19_MOBILE_REVIEW',json.dumps(m['v19_mobile_review']))
if __name__=='__main__':main()
