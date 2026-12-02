"""v16 review: reconstruct grass from original terrain and isolate original flock poses."""
import hashlib, io, json, os, re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def record(p):
    return {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}

def repair(original):
    a = np.asarray(original.convert('RGB')).astype('float32')
    assert a.shape == (941,1672,3)
    xs = np.array([879,900,940,980,1020,1060,1100,1140,1180,1209,1214])
    top = np.array([253,253,255,259,265,275,284,289,296,296,298])
    bottom = np.array([281,281,287,291,298,305,309,311,314,314,313])
    y,x = np.indices(a.shape[:2],dtype=np.float32)
    t = np.interp(x[0],xs,top)
    b = np.interp(x[0],xs,bottom)
    f = np.clip((y-t)/(b-t),0,1)
    # Reuse the brushwork of the empty downslope meadow, following its
    # irregular upper/lower contours rather than repeating a narrow texture strip.
    sx = np.clip(880+(x-879)*.60,880,1080)
    source_x = [880,900,930,960,980,1000,1020,1040,1060,1080]
    st = np.interp(sx[0],source_x,[282,285,289,291,294,297,303,307,310,311])
    sb = np.interp(sx[0],source_x,[308,321,324,327,328,327,327,325,323,321])
    sy = st+(sb-st)*f
    sample = cv2.remap(a,sx.astype('float32'),sy.astype('float32'),cv2.INTER_LINEAR)
    row = np.stack([np.interp(x[0],xs,c) for c in [
        [164,171,190,199,210,215,218,223,223,222,220],
        [181,183,190,193,198,203,206,211,211,209,208],
        [88,87,91,96,100,105,107,110,111,110,109]]],axis=1)
    low = cv2.GaussianBlur(sample,(0,0),12)
    patch = row[None,:,:]+(sample-low)*.85+(f[:,:,None]-.5)*np.array([8,5,0])
    alpha = np.clip(np.minimum(y-t+4,b+4-y)/9,0,1)*np.clip(np.minimum(x-872,1220-x)/9,0,1)
    alpha = alpha[:,:,None]
    pixels = np.rint(a*(1-alpha)+np.clip(patch,0,255)*alpha).astype('uint8')
    assert np.array_equal(pixels[alpha[:,:,0]==0],a[alpha[:,:,0]==0])
    return Image.fromarray(pixels)

# Three different poses traced from the original illustration, not enlarged
# copies of the two animated v14 sheep. Coordinates refer to the 1672px original.
POSES = {
    'look': [(889,260),(892,257),(897,258),(902,261),(903,266),(901,269),(902,274),(898,275),(896,270),(892,271),(891,275),(888,272),(889,267)],
    'graze': [(959,264),(964,261),(971,262),(977,265),(980,271),(979,277),(977,283),(974,282),(975,276),(969,275),(966,278),(966,282),(963,282),(962,276),(958,275),(957,271)],
    'stand': [(1069,282),(1074,278),(1080,279),(1088,283),(1092,288),(1091,294),(1088,300),(1085,300),(1087,294),(1081,293),(1078,299),(1075,299),(1076,292),(1070,291),(1068,286)],
}

def isolate(original, polygon):
    xs,ys=zip(*polygon)
    box=(min(xs)-3,min(ys)-2,max(xs)+4,max(ys)+4)
    crop=original.crop(box).convert('RGBA')
    mask=Image.new('L',(crop.width*4,crop.height*4))
    ImageDraw.Draw(mask).polygon([((x-box[0])*4,(y-box[1])*4) for x,y in polygon],fill=255)
    mask=mask.resize(crop.size,Image.Resampling.LANCZOS)
    crop.putalpha(mask)
    shadow=Image.new('RGBA',crop.size)
    ImageDraw.Draw(shadow).ellipse((2,crop.height-5,crop.width-2,crop.height-2),fill=(78,92,47,100))
    shadow=shadow.filter(ImageFilter.GaussianBlur(.7))
    shadow.alpha_composite(crop)
    assert shadow.getchannel('A').getextrema()==(0,255)
    return shadow

ROUTES = r"""const routes=matchMedia('(max-width:760px)').matches
    ?[{id:'wall',points:[[43,30],[46,32],[49,33],[52,33.5],[55,32]]},
      {id:'table',points:[[34,94],[39,93],[44,92],[49,93],[54,94]]},
      {id:'courtyard',points:[[53,82],[56,83],[59,84],[62,83],[65,82]]}]
    :[{id:'wall',points:[[3,35],[5,38],[7,40],[9,41],[11,39]]},
      {id:'table',points:[[43,93],[46,92],[49,91],[52,92],[55,93]]},
      {id:'courtyard',points:[[69,34],[71,35],[73,36],[75,35],[77,34]]}];
const choices=routes.filter(r=>r.id!==lastEncounter);
const route=choices[Math.floor(Math.random()*choices.length)];
lastEncounter=route.id;fairy.dataset.encounter=route.id;
const points=route.points.map(p=>p.slice());
if(Math.random()<.5)points.reverse();"""

def apply_v16(A,htmlpath,csspath,m_path,m,img,contained,D,keys):
    original=img('village-background')
    records={}
    clean=A/'village-background-v16.webp'
    repair(original).save(clean,quality=88,method=6)
    records[clean.name]=record(clean)
    for pose,poly in POSES.items():
        dest=A/('village-flock-'+pose+'-v16.webp')
        isolate(original,poly).save(dest,lossless=True,method=6)
        records[dest.name]=record(dest)
    # Rebuild only the desktop poster with the verified v15 character geometry.
    # Preserve v15 poster bytes, portrait artwork, and all approved person assets.
    canvas=img('village-background-v16')
    for k in m['render_order']:
        if k in keys:
            layer,xy=contained(k,D[k]);canvas.alpha_composite(layer,xy)
            if k=='concertina':
                canvas.alpha_composite(img('village-furniture-chair-front-v15'))
        else:
            canvas.alpha_composite(img('village-furniture-'+('rear-v15' if k=='rear' else k)))
    for name,size,budget in [('village-poster-v16',(1672,941),508916),('village-poster-small-v16',(836,471),134910)]:
        poster=canvas.convert('RGB').resize(size,Image.Resampling.LANCZOS)
        for q in range(90,55,-1):
            buf=io.BytesIO();poster.save(buf,format='WEBP',quality=q,method=5);data=buf.getvalue()
            if len(data)<=budget:break
        assert len(data)<=budget,name
        dest=A/(name+'.webp');dest.write_bytes(data);records[dest.name]=record(dest)
    html=htmlpath.read_text()
    assert 'data-load="assets/village-background-v14.webp"' in html
    html=html.replace('data-load="assets/village-background-v14.webp"','data-load="assets/village-background-v16.webp"')
    html=html.replace('assets/village-poster.webp','assets/village-poster-v16.webp').replace('assets/village-poster-small.webp','assets/village-poster-small-v16.webp')
    tags=''.join('<img class="village-flock flock-'+pose+'" src="assets/village-flock-'+pose+'-v16.webp" alt="" decoding="async">' for pose in POSES)
    html,n=re.subn(r'(<div class="village-wildlife"[^>]*>.*?)(</div>)',lambda a:a[1]+tags+a[2],html,count=1,flags=re.S)
    assert n==1
    # Moving scenery must not trigger hover when it passes a stationary pointer.
    hover="if(e.pointerType==='mouse'||e.pointerType==='pen'){cancel();if(!pinned)show(b)}"
    assert html.count(hover)==1
    html=html.replace(hover,"if(b.dataset.village!=='fairy'&&(e.pointerType==='mouse'||e.pointerType==='pen')){cancel();if(!pinned)show(b)}")
    old='let visible=false,timer;'
    assert html.count(old)==1
    html=html.replace(old,"let visible=false,timer,lastEncounter='';")
    html,n=re.subn(r"const points=matchMedia\('\(max-width:760px\)'\)\.matches\s*\?\[\[43,30\].*?if\(Math\.random\(\)<\.5\)points\.reverse\(\);",lambda _:ROUTES,html,count=1,flags=re.S)
    assert n==1
    css=csspath.read_text()+"""
/* v16 individually layered flock; always still, including reduced motion. */
.village-flock{--sprite-width:1.4%;--sprite-height:2.35%}
.flock-look{left:55.8%;top:27.2%}
.flock-graze{left:59.0%;top:28.3%;--sprite-width:1.7%;--sprite-height:2.7%}
.flock-stand{left:69.0%;top:30.0%;--sprite-width:1.4%;--sprite-height:2.35%}
@media(max-width:760px){
 .village-flock{--sprite-width:2.2%;--sprite-height:1.5%}
 .flock-look{left:59.5%;top:34.7%}
 .flock-graze{left:65.2%;top:35.2%;--sprite-width:2.6%;--sprite-height:1.7%}
 .flock-stand{left:71.2%;top:35.6%;--sprite-width:2.2%;--sprite-height:1.5%}
}
@media(prefers-reduced-motion:reduce){
 .layered-village .village-wildlife{display:block}
 .layered-village .village-wildlife [data-ambient]{display:none}
}
"""
    csspath.write_text(css)
    html,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],html,flags=re.S)
    assert n==1
    htmlpath.write_text(html)
    approval=Path('scripts/v16_adoption.json')
    status='review'
    if approval.exists() or os.environ.get('GITHUB_EVENT_NAME')!='pull_request':
        data=json.loads(approval.read_text())
        assert data['status']=='approved' and data['files']==records
        status='approved'
    m['v16_revision']={'status':status,'base_main':'bc405950ee28d7bb120f4adaf22c70d8f9c9dcc5','source':record(A/'village-background.webp'),'files':records,'flock_poses':list(POSES),'fairy_routes':['wall','table','courtyard']}
    m_path.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V16_FLOCK_REVIEW',json.dumps(m['v16_revision'],ensure_ascii=False))
