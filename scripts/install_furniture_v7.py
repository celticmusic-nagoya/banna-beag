"""Restore verified independent furniture layers, preserving source characters."""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageOps
import hashlib,json,zipfile,re
ARCHIVE_SHA='714983674e09ff11c27bb69e53d0a1ad7501510ac482b239d8881433dd797724'
MANIFEST_SHA='91abd482f607116e163570c8d154bc4269d9de776554bb877734c4d64549c0f2'
FURNITURE=('shadows','rear','mid','front','props')
ORDER=('shadows','rear','whistle','flute','mid','harp','fiddle','bodhran','dancer','accordion','concertina','bouzouki','front','props','clap','stout')
def sha(b):return hashlib.sha256(b).hexdigest()
def install_furniture(root,m,scene):
    root=Path(root);raw=(root/'banna-furniture-v7-assets.zip').read_bytes();assert sha(raw)==ARCHIVE_SHA
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==12 and z.testzip() is None
        mb=z.read('manifest.json');assert sha(mb)==MANIFEST_SHA;rev=json.loads(mb)
        assert rev['scene_size']==m['scene_size']==[1672,941] and rev['layout']['lantern_rect']==m['lantern_rect']
        assert sha((root/'village-background.webp').read_bytes())==rev['prior_background_sha256']
        assert set(z.namelist())==set(rev['assets'])|{'manifest.json'}
        for name,info in rev['assets'].items():
            assert re.fullmatch(r'village-furniture-[a-z-]+\.webp',name)
            data=z.read(name);assert len(data)==info['bytes']<=1000000 and sha(data)==info['sha256']
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP' and list(im.size)==info['size'] and im.n_frames==1 and im.mode==info['mode'];im.load()
            if name.startswith('village-furniture-clean-background'):
                dest=name.replace('village-furniture-clean-background','village-background')
            else:dest=name
            (root/dest).write_bytes(data);m['assets'][dest]={'sha256':info['sha256'],'bytes':info['bytes']}
    m['furniture_revision']=rev;m['render_order']=list(ORDER)
    assert set(ORDER)==set(m['characters'])|set(FURNITURE)
    tags={key:re.search(r'<img class="village-layer village-character" data-character="'+key+r'"[^>]*>',scene).group(0) for key in m['characters']}
    for key in FURNITURE:
        tags[key]=f'<img class="village-layer village-furniture" data-furniture="{key}" src="assets/village-furniture-{key}.webp" alt="" aria-hidden="true">'
    before,sep,tail=scene.partition('</picture>');assert sep
    _,sep,after=tail.partition('<img class="village-layer village-flame"');assert sep
    scene=before+'</picture>'+''.join(tags[k] for k in ORDER)+sep+after
    print('FURNITURE_V7_PASS',len(rev['assets']),list(ORDER))
    return scene

def compose_village(root,m):
    root=Path(root)
    with Image.open(root/'village-background.webp') as im:base=im.convert('RGBA')
    for key in m['render_order']:
        if key in FURNITURE:
            with Image.open(root/f'village-furniture-{key}.webp') as im:
                assert im.size==base.size;base.alpha_composite(im.convert('RGBA'))
        else:
            info=m['characters'][key];x,y,w,h=info['rect']
            with Image.open(root/info['still']) as im:cel=ImageOps.contain(im.convert('RGBA'),(w,h),Image.Resampling.LANCZOS)
            base.alpha_composite(cel,(x+(w-cel.width)//2,y+(h-cel.height)//2))
    return base
