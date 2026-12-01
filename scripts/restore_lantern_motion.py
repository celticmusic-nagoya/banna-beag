from pathlib import Path
from PIL import Image, ImageEnhance, ImageDraw, ImageFilter
import hashlib
NAME='village-lantern-flame.webp'

def restore_lantern(root,m,plate_background=None):
    root=Path(root);path=root/NAME;source=path.read_bytes()
    assert hashlib.sha256(source).hexdigest()==m['assets'][NAME]['sha256']
    x,y,w,h=m['lantern_rect'];W,H=m.get('scene_size',[1672,941]);assert 0<=x<x+w<=W and 0<=y<y+h<=H
    if plate_background is None:
        with Image.open(root/'village-background.webp') as bg:original=bg.convert('RGB').crop((x,y,x+w,y+h))
    else:
        assert plate_background.size==(W,H)
        original=plate_background.convert('RGB').crop((x,y,x+w,y+h))
    mask=Image.new('L',(w,h));ImageDraw.Draw(mask).ellipse((2,2,w-3,h-3),fill=245);mask=mask.filter(ImageFilter.GaussianBlur(max(1,w*.08)))
    # Local feathered clean plate removes the baked bright core under the independently drawn cels.
    plate=Image.blend(original,ImageEnhance.Brightness(original).enhance(.54),.84).convert('RGBA');plate.putalpha(mask)
    frames=[];durations=[]
    with Image.open(path) as im:
        assert im.n_frames==12
        for i in range(im.n_frames):
            im.seek(i);im.load();durations.append(im.info['duration'])
            fr=im.convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
            a=fr.getchannel('A').point(lambda n:min(255,round(n*1.25)));fr.putalpha(a)
            frames.append(Image.alpha_composite(plate,fr))
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,lossless=True,method=6)
    with Image.open(path) as im:
        assert im.n_frames==12 and im.size==(w,h) and im.info['loop']==0
        hashes=[]
        for i in range(12):
            im.seek(i);im.load();assert im.info['duration']==durations[i]
            hashes.append(hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest())
        assert len(set(hashes))>=8
    assert path.stat().st_size<100000
    m['lantern_motion_revision']={'source_sha256':hashlib.sha256(source).hexdigest(),'rect':[x,y,w,h],'frames':12,'durations_ms':durations,'method':'feathered local clean plate plus existing independent flame cels'}
    m['assets'][NAME]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    print('LANTERN_MOTION_PASS',m['assets'][NAME],m['lantern_motion_revision'])
