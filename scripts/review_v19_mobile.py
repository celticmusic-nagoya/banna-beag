"""v19 mobile interaction-only candidate; preserve every approved WebP byte."""
import hashlib,json,re,os
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

STYLE = """
/* v19: stable mobile information card and invisible, accessible touch targets. */
.v19-touch-zones{display:none}
@media(max-width:760px){
 .layered-village{touch-action:pan-y pinch-zoom}
 .layered-village .v19-touch-zones{display:block;position:absolute;inset:0;z-index:1;pointer-events:none;touch-action:pan-y pinch-zoom}
 .layered-village .v19-touch-zone{position:absolute;display:block;pointer-events:auto;touch-action:pinch-zoom}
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
 .village-tooltip > [aria-live]{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 8px}
 .village-tooltip .village-tooltip-en{order:1;font-size:11px;line-height:1.25;letter-spacing:.02em;margin:0;flex:0 1 auto;min-width:0}
 .village-tooltip h2{order:0;font-size:16px;line-height:1.3;margin:0;flex:0 1 auto;min-width:0}
 .village-tooltip .village-tooltip-desc{order:2;flex:1 0 100%;font-size:13px;line-height:1.5;overflow-wrap:anywhere;text-wrap:pretty;margin:0}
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
 const hits=document.elementsFromPoint(x,y);
 const top=hits[0];
 if(top?.closest('.village-close'))return null;
 const fairy=top?.closest('.village-fairy');
 if(fairy&&scene.contains(fairy)&&!fairy.hidden)return fairy;
 // Visible art takes priority over overlapping legacy marker hit areas.
 const zone=hits.map(e=>e.closest('[data-explore-zone]')).find(e=>e&&scene.contains(e));
 if(zone)return buttons.find(b=>b.dataset.village===zone.dataset.exploreZone&&!b.hidden)||null;
 // Preserve the original accessible target as a fallback only on empty art.
 const marker=top?.closest('.village-spot');
 return marker&&scene.contains(marker)&&!marker.hidden?marker:null;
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
 if(!mobile.matches||e.pointerType!=='touch')return;
 if(!e.isPrimary){const previous=exploreTouch;exploreTouch=null;swallowTouch=null;if(previous&&scene.hasPointerCapture(previous.id))scene.releasePointerCapture(previous.id);if(current)close(false);return;}
 endHint();
 const direct=targetAt(e.clientX,e.clientY);
 // No gesture ownership from blank scenery: leave native scrolling untouched.
 if(!direct)return;
 exploreTouch={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false,handled:true};
 // Keep a single gesture routed to the scene when hydration or the card
 // changes what lies beneath the finger. Hit-test screen coordinates afresh.
 try{scene.setPointerCapture(e.pointerId)}catch{}
 exploreShow(direct)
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
 if(scene.hasPointerCapture(e.pointerId))scene.releasePointerCapture(e.pointerId);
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

def build_touch_zones(root,m,draw_order):
    """Derive actual portrait hit shapes from approved still alpha; no image output."""
    nodes=[];counts={};reference={};polygons={};precise={};point_count=0;polygon_bytes=0
    rects=m['v13_depth_candidate']['portrait']
    assert len(draw_order)==len(set(draw_order))==len(rects) and set(draw_order)==set(rects)
    for key in draw_order:
        x,y,w,h=rects[key]
        name=Path(m['characters'][key]['still']).name
        with Image.open(root/name) as im:
            sw,sh=im.size
            alpha=np.asarray(im.convert('RGBA'))[:,:,3]
        mask=(alpha>=48).astype(np.uint8)
        # Approximate the silhouette and allow a small edge tolerance.
        mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
        contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        scale=min(w/sw,h/sh);ox=x+(w-sw*scale)/2;oy=y+(h-sh*scale)/2
        # Evaluate static portrait alpha and polygon coverage in common 900x1350 coordinates.
        affine=np.array([[scale,0,ox],[0,scale,oy]],dtype=np.float64)
        reference[key]=cv2.warpAffine((alpha>=48).astype(np.uint8),affine,(900,1350),flags=cv2.INTER_NEAREST)>0
        polygons[key]=np.zeros((1350,900),dtype=np.uint8)
        for contour in sorted(contours,key=cv2.contourArea,reverse=True):
            if cv2.contourArea(contour)<max(18,sw*sh*.0008):continue
            points=cv2.approxPolyDP(contour,1.6,True).reshape(-1,2)
            if len(points)<3:continue
            bx,by,bw,bh=cv2.boundingRect(points)
            if bw<3 or bh<3:continue
            cv2.fillPoly(polygons[key],[np.rint(points*scale+np.array([ox,oy])).astype(np.int32)],1)
        # Trace at the final portrait resolution, retaining internal holes and
        # detached visible details instead of dilating and filling every void.
        rings,_=cv2.findContours(reference[key].astype(np.uint8),cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
        # Bound the initial document cost: 1.3 portrait-pixel simplification,
        # keeping holes and disconnected details. Audit the emitted walk below.
        parts=[cv2.approxPolyDP(r,1.3,True).reshape(-1,2) for r in rings]
        parts=[p for p in parts if len(p)>=3 and cv2.contourArea(p)>0]
        assert parts,key
        parts.sort(key=cv2.contourArea,reverse=True)
        # A single even-odd CSS polygon with zero-width bridges supports
        # disjoint regions and holes without changing the accessible buttons.
        origin=parts[0][0].tolist()
        walk=parts[0].tolist()+[origin]
        for p in parts[1:]:
            ring=p.tolist()
            walk.extend(ring+[ring[0],origin])
        bx,by,bw,bh=cv2.boundingRect(np.concatenate(parts))
        assert bw>2 and bh>2,key
        norm=[(round((px-bx)/bw*100,2),round((py-by)/bh*100,2)) for px,py in walk]
        polygon=','.join(f'{px:g}% {py:g}%' for px,py in norm)
        point_count+=len(walk)
        polygon_bytes+=len(polygon.encode('ascii'))
        # Rasterize the exact serialized, bridged coordinates; more conservative
        # than measuring individual rings before CSS serialization.
        raster=np.zeros((1350,900),dtype=np.uint8)
        emitted=np.rint(np.array(norm)*np.array([bw,bh])/100+np.array([bx,by])).astype(np.int32)
        cv2.fillPoly(raster,[emitted],1)
        precise[key]=raster
        style=f'left:{bx/900*100:.6f}%;top:{by/1350*100:.6f}%;width:{bw/900*100:.6f}%;height:{bh/1350*100:.6f}%;clip-path:polygon(evenodd,{polygon})'
        nodes.append(f'<span class="v19-touch-zone" data-explore-zone="{key}" style="{style}"></span>')
        counts[key]=len(parts)
    ids={key:i+1 for i,key in enumerate(draw_order)}
    def composite(layers,order):
        canvas=np.zeros((1350,900),dtype=np.uint8)
        for key in order:canvas[layers[key]>0]=ids[key]
        return canvas
    truth=composite(reference,draw_order)
    before=composite(polygons,sorted(draw_order))
    ordered=composite(polygons,draw_order)
    after=composite(precise,draw_order)
    foreground=truth>0
    total=int(foreground.sum())
    wrong_before=int(np.count_nonzero(foreground & (truth!=before)))
    wrong_after=int(np.count_nonzero(foreground & (truth!=after)))
    confusion_before=int(np.count_nonzero(foreground & (before>0) & (truth!=before)))
    confusion_after=int(np.count_nonzero(foreground & (after>0) & (truth!=after)))
    ordered_wrong=int(np.count_nonzero(foreground & (truth!=ordered)))
    blank=~foreground
    report={'reference_pixels':total,'previous_mismatch_pixels':wrong_before,'ordered_mismatch_pixels':ordered_wrong,'precise_mismatch_pixels':wrong_after,'precise_wrong_player_pixels':confusion_after,'precise_mismatch_percent':round(100*wrong_after/total,5),'polygon_bytes':polygon_bytes,'polygon_points':point_count,'ordered_background_pixels':int(np.count_nonzero(blank & (ordered>0))),'precise_background_pixels':int(np.count_nonzero(blank & (after>0))),'previous_order':sorted(draw_order),'draw_order':draw_order,'scope':'static alpha>=48 vs rasterized serialized bridged polygons; excludes furniture, marker fallback and motion poses'}
    assert ordered_wrong<wrong_before and wrong_after<ordered_wrong and wrong_after/total<.01,report
    assert report['precise_background_pixels']<report['ordered_background_pixels'],report
    assert polygon_bytes<=32000,report
    print('V19_DEPTH_QA',json.dumps(report))
    return '<div class="v19-touch-zones" aria-hidden="true">'+''.join(nodes)+'</div>',counts,report

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'), 'Only PR or main QA may assemble v19'
    approval_path=Path('scripts/v19_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None, 'v19 adoption record required'
    if approval is not None:
        assert approval['version']=='v19' and approval['status']=='approved'
        assert approval['review_head']=='9542e4980c8d1a9943fc6ddbbdc80eadc42dc5ab'
        assert approval['review_run_id']==47001753094 and approval['review_artifact_id']==15669378198
        assert approval['base']=='cfde6fec5cf14ce3d3e9964f4b077d1b6a495026'
        assert approval['authorization']=='ok：v19を正式採用し、main統合・公開・公開後QAを実行してください。'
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
    draw_order=re.findall(r'<img\b[^>]*\bdata-character="([^"]+)"',h)
    zones,zone_counts,depth_report=build_touch_zones(root,m,draw_order)
    # Keep the original focusable markers; touch resolution prefers visible art.
    anchor=re.search(r'<button\b[^>]*class="village-spot"[^>]*>',h)
    assert anchor, 'player button anchor missing'
    h=h[:anchor.start()]+zones+h[anchor.start():]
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
    m['v19_mobile_review']={'status':'review','base':'cfde6fec5cf14ce3d3e9964f4b077d1b6a495026','unchanged_webp_count':len(before),'card':'compact fixed bottom, pointer-transparent except close','touch':'silhouette-based player drag; blank native vertical scroll; pinch zoom; no permanent mobile markers','silhouette_rings':zone_counts,'depth_qa':depth_report,'artwork':'unchanged'}
    if approval is not None:
        # Reproduce the tested review content before adding approval metadata.
        assert hashlib.sha256(hpath.read_bytes()).hexdigest()==approval['review_index_sha256'], 'Reviewed HTML changed'
        assert hashlib.sha256(cpath.read_bytes()).hexdigest()==approval['review_css_sha256'], 'Reviewed CSS changed'
        review_bytes=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
        assert hashlib.sha256(review_bytes).hexdigest()==approval['review_manifest_sha256'], 'Reviewed manifest changed'
        m['v19_mobile_review']['status']='approved'
        m['v19_mobile_review']['adoption']={k:approval[k] for k in ('review_head','review_run_id','review_artifact_id','review_manifest_sha256','review_index_sha256','review_css_sha256','release_without_manifest_sha256')}
        print('V19_APPROVED_HTML_CSS_MATCH',approval['review_index_sha256'],approval['review_css_sha256'])
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V19_MOBILE_REVIEW',json.dumps(m['v19_mobile_review']))
if __name__=='__main__':main()
