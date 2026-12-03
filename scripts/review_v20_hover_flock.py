"""v20 candidate: desktop silhouette hover and portrait-only pasture registration."""
import hashlib,json,os,re,sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

BASE='2b57d1d5006860d7bfce279081bc1b6cf06beece'
BASE_DIGEST='e13b69d7d0460faba781c0ee9136d836f589c8ac3aed296a4658d1b52fbe82ab'
# Coordinates in the approved 900 x 1350 portrait background. The five
# animals occupy the open sunny field, not the foreground foliage.
FLOCK={'.flock-look':(610,461,15,19),'.village-sheep':(633,467,20,20),'.flock-graze':(657,470,20,20),'.village-sheep.second':(682,475,16,16),'.flock-stand':(704,478,16,19)}

STYLE='''
/* v20: preserve desktop artwork, replace visible pins with silhouette hover. */
.v20-hover-zones{display:none}
@media(min-width:761px){
 .layered-village .v20-hover-zones{display:block;position:absolute;inset:0;width:100%;height:100%;z-index:1;pointer-events:none;overflow:hidden}
 .layered-village .v20-hover-zone{fill:transparent;fill-rule:evenodd;pointer-events:fill;cursor:pointer}
 .layered-village .village-spot{pointer-events:none}
 .layered-village .village-spot span,.layered-village .village-spot:hover span,.layered-village .village-spot[aria-pressed=true] span,.layered-village .village-spot:focus-visible span{opacity:0;transform:none;pointer-events:auto}
 .village-tooltip:not([hidden]){pointer-events:none}
 .village-tooltip .village-close{pointer-events:auto}
}
@media(max-width:760px){
'''+''.join(f' .layered-village .village-wildlife {selector}{{left:{x/9:.6f}%;top:{y/13.5:.6f}%;--sprite-width:{w/9:.6f}%;--sprite-height:{h/13.5:.6f}%}}\n' for selector,(x,y,w,h) in FLOCK.items())+'}\n'

DESKTOP_JS='''
// v20: actual silhouette hover is independent of the mobile gesture controller.
const hoverZones=[...scene.querySelectorAll('[data-hover-zone]')];
for(const zone of hoverZones){
 zone.addEventListener('pointerenter',e=>{
  if(mobile.matches||!['mouse','pen'].includes(e.pointerType))return;
  const b=buttons.find(b=>b.dataset.village===zone.dataset.hoverZone);
  if(b){cancel();if(current!==b.dataset.village||panel.hidden||pinned)show(b,false);}
 });
 zone.addEventListener('pointerleave',e=>{if(!mobile.matches&&['mouse','pen'].includes(e.pointerType))leave()});
}
'''

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    # Candidate may be evaluated on PR or explicit offline QA only; merging it
    # without a new exact director approval cannot publish.
    event=os.environ.get('GITHUB_EVENT_NAME')
    local=sys.argv[1:]==['--local-review']
    assert local or event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v20_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request' and not local:assert approval is not None
    if approval is not None:
        assert approval['version']=='v20' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='e7b082d3502a38451e73d47ee5c959119f9ecbb3'
        assert approval['review_run_id']==47019249847 and approval['review_artifact_id']==15679215046
        assert approval['authorization']=="ok：v20を正式採用し、main統合・公開・公開後QAを実行してください。"
    root=Path('assets');hpath=Path('index.html');cpath=Path('style.css');mpath=Path('layered-release-manifest.json')
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(root.glob('*.webp'))
    before={str(p):digest(p) for p in files}
    assert len(before)==91
    sums=''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()
    assert hashlib.sha256(sums).hexdigest()==BASE_DIGEST,'v19 baseline bytes differ'
    m=json.loads(mpath.read_text());assert m['v19_mobile_review']['status'] in ('review','approved')
    h=hpath.read_text();css=cpath.read_text();rects=m['v13_depth_candidate']['landscape']
    order=re.findall(r'<img\b[^>]*\bdata-character="([^"]+)"',h)
    assert len(order)==len(set(order))==len(rects)==11
    paths=[];coords=0
    for key in order:
        x,y,w,hh=rects[key]
        with Image.open(root/Path(m['characters'][key]['still']).name) as im:
            a=np.asarray(im.convert('RGBA'))[:,:,3];sh,sw=a.shape
        scale=min(w/sw,hh/sh);ox=x+(w-sw*scale)/2;oy=y+(hh-sh*scale)/2
        affine=np.array([[scale,0,ox],[0,scale,oy]],dtype=np.float64)
        mask=cv2.warpAffine((a>=48).astype(np.uint8),affine,(1672,941),flags=cv2.INTER_NEAREST)
        rings,_=cv2.findContours(mask,cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
        segments=[]
        for ring in rings:
            pts=cv2.approxPolyDP(ring,1.3,True).reshape(-1,2)
            if len(pts)<3 or cv2.contourArea(pts)<=0:continue
            coords+=len(pts)
            segments.append('M'+'L'.join(f'{px},{py}' for px,py in pts)+'Z')
        assert segments,key
        paths.append(f'<path class="v20-hover-zone" data-hover-zone="{key}" d="{"".join(segments)}"/>')
    overlay='<svg class="v20-hover-zones" viewBox="0 0 1672 941" preserveAspectRatio="none" aria-hidden="true" focusable="false">'+''.join(paths)+'</svg>'
    anchor='<div class="v19-touch-zones"'
    assert h.count(anchor)==1;h=h.replace(anchor,overlay+anchor,1)
    def one(old,new):
        nonlocal h
        assert h.count(old)==1,old
        h=h.replace(old,new,1)
    one('人物や楽器に触れたり、なぞったりしてみてください。','人物や楽器にカーソルを合わせたり、指でなぞったりしてみてください。')
    one("!buttons.some(b=>b.matches(':hover'))","!buttons.some(b=>b.matches(':hover'))&&!(!mobile.matches&&hoverZones.some(z=>z.matches(':hover')))")
    one("if(!pinned)show(b)","if(!pinned||!mobile.matches)show(b)")
    one("b.addEventListener('click',()=>{if(pinned&&current===b.dataset.village)close();else show(b,true)})","b.addEventListener('click',e=>{if(!mobile.matches&&b.dataset.village!=='fairy'&&e.detail>0&&(!e.pointerType||e.pointerType==='mouse'||e.pointerType==='pen')){show(b,false);return}if(pinned&&current===b.dataset.village)close();else show(b,true)})")
    one('// v19: native one-finger exploration',DESKTOP_JS+'\n// v19: native one-finger exploration')
    css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hpath.write_text(h);cpath.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v20_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'desktop':'11 static alpha contours in draw order; invisible markers; hover without mouse click pin; keyboard activation retained','portrait_flock_pixels':FLOCK,'unchanged_webp_count':sum(p.endswith('.webp') for p in before),'desktop_contour_points':coords,'new_html_bytes':len(overlay.encode())}
    if approval is not None:
        assert digest(hpath)==approval['review_index_sha256']
        assert digest(cpath)==approval['review_css_sha256']
        review_bytes=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
        assert hashlib.sha256(review_bytes).hexdigest()==approval['review_manifest_sha256']
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in files).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v20_review']['status']='approved'
        m['v20_review']['adoption']=approval
        print('V20_APPROVED_RELEASE_MATCH: exact 91 reviewed files; manifest approval metadata only')
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V20_REVIEW',json.dumps(m['v20_review']))

if __name__=='__main__':main()
