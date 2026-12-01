"""Install the revised backdrop without moving the original character layers."""
from pathlib import Path
from io import BytesIO
import hashlib,json,zipfile
from PIL import Image

ARCHIVE_SHA='121abf5be638e1ab17563b7afd37398f8cec7f54e6231a1d1a7c1563277d09b0'
MANIFEST_SHA='07b846d2f9bb9ff883c4aa2e83838e0519b4b5b82d714948c1b2751bc344d034'
def digest(b):return hashlib.sha256(b).hexdigest()
def install_background(root,m,scene):
    root=Path(root)
    raw=(root/'banna-v6-compatible-background.zip').read_bytes()
    assert digest(raw)==ARCHIVE_SHA
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==3 and z.testzip() is None
        mb=z.read('manifest.json');assert digest(mb)==MANIFEST_SHA
        rev=json.loads(mb)
        assert set(z.namelist())=={'manifest.json','village-background.webp','village-background-small.webp'}
        assert digest((root/'village-background.webp').read_bytes())==rev['prior_background_sha256']
        assert rev['scene_size']==m['scene_size']==[1672,941] and rev['lantern_rect']==m['lantern_rect']
        for name,dimensions in [('village-background.webp',(1672,941)),('village-background-small.webp',(800,450))]:
            data=z.read(name);info=rev['assets'][name]
            assert len(data)==info['bytes'] and digest(data)==info['sha256']
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP' and im.size==dimensions and im.n_frames==1
                im.load()
            (root/name).write_bytes(data);m['assets'][name]=info
        m['background_revision']=rev
    anchor='data-village="castle" style="--x:86.124%;--y:11.902%;'
    assert scene.count(anchor)==1
    scene=scene.replace(anchor,'data-village="castle" style="--x:86.7%;--y:11.6%;')
    print('BACKGROUND_V6_COMPATIBLE_PASS',rev['assets'])
    return scene
