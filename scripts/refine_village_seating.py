"""Reposition existing approved sprites and furniture; no changes to character pixels."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import hashlib, re, copy
W,H=1672,941

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def refine(root,m,scene):
    root=Path(root)
    for key in ('rear','shadows','chair-left','chair-right','stool'):
        n=f'village-furniture-{key}.webp';assert sha(root/n)==m['assets'][n]['sha256'],n
    layout=copy.deepcopy(m['furniture_revision']['layout']);seats=layout['seats'];assert seats[0]['rect']==[189,556,223,351]
    assert m['characters']['bouzouki']['rect']==[38,415,349,450]
    # Move front-left player to the picture edge so the cropped lower body exits the composition naturally.
    m['characters']['bouzouki']['rect']=[38,500,349,450]
    seats[0]['rect']=[90,635,223,351]
    # Separate shadow layer: no shadow baked into rear furniture.
    rear=Image.new('RGBA',(W,H));shadow=Image.new('RGBA',(W,H));d=ImageDraw.Draw(shadow)
    for entry in seats+[layout['table']]+layout['midtables']:
        x,y,w,h=entry['rect'];cy=y+h-8
        if cy<H+12:
            d.ellipse((int(x+w*.12),cy-13,int(x+w*.91),cy+9),fill=(63,46,27,66))
    # A soft, compact contact shadow under the dancer, separate from her animation.
    d.ellipse((944,690,1039,709),fill=(64,49,39,86))
    shadow=shadow.filter(ImageFilter.GaussianBlur(6))
    for entry in seats:
        x,y,w,h=entry['rect']
        with Image.open(root/f'village-furniture-{entry["asset"]}.webp') as im:cel=im.convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
        rear.alpha_composite(cel,(x,y))
    for k,im in [('rear',rear),('shadows',shadow)]:
        name=f'village-furniture-{k}.webp';p=root/name
        if k=='rear':im.save(p,quality=90,alpha_quality=100,method=6)
        else:im.save(p,lossless=True,method=4)
        assert p.stat().st_size<300000
        with Image.open(p) as check:
            assert check.size==(W,H) and check.mode=='RGBA' and check.n_frames==1
            check.load()
        m['assets'][name]={'sha256':sha(p),'bytes':p.stat().st_size}
    # Reuse exact registration and move the corresponding hit target with the player.
    scene,n=re.subn(r'(data-character="bouzouki"[^>]*?style=")[^"]+"',lambda a:a[1]+f'left:{38/W*100:.4f}%;top:{500/H*100:.4f}%;width:{349/W*100:.4f}%;height:{450/H*100:.4f}%"',scene,count=1);assert n==1
    scene,n=re.subn(r'(data-village="bouzouki" style="--x:[^;]+;--y:)([\d.]+)%',lambda a:a[1]+f'{float(a[2])+85/H*100:.3f}%',scene,count=1);assert n==1
    m['seating_revision']={'source':'v7 furniture and character originals','bouzouki_offset_px':[0,85],'layout':layout,'dancer_contact_shadow':[944,690,1039,709],'single_shadow_layer':True}
    print('SEATING_V8_PASS',m['characters']['bouzouki']['rect'],m['assets']['village-furniture-rear.webp'])
    return scene
