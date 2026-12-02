"""Restore the director-adopted layered scene from an exact, locally produced archive."""
from pathlib import Path
from io import BytesIO
import hashlib,json,re,zipfile
from PIL import Image
from prepare_layered_poster import prepare_poster
from correct_dancer_alpha import correct_dancer
from restore_lantern_motion import restore_lantern
from install_background_v6 import install_background
from install_furniture_v7 import install_furniture, compose_village
from refine_village_seating import refine
from install_responsive_v9 import install_responsive, apply_responsive, prepare_portrait
from install_village_v10 import install_v10, apply_v10

ARCHIVE_SHA='e743f8d429b18c719ff09613b3c8b25005fb03eb8e5d68bb02f909022e0df262'
MANIFEST_SHA='5770a9c78dae97334148e592636610bd22e80df3255d35e0ce06c849bc728bdf'
ARCHIVE=Path('assets/banna-layered-v5-assets.zip')
TEXTS={'manifest.json','scene.html','scene.js.html','scene.css','session.html'}
def sha(b): return hashlib.sha256(b).hexdigest()
def install():
    assert ARCHIVE.is_file(), 'Upload the exact approved layered-v5 archive to assets/'
    raw=ARCHIVE.read_bytes()
    assert sha(raw)==ARCHIVE_SHA, 'Layered artwork archive does not match approved package'
    with zipfile.ZipFile(BytesIO(raw)) as z:
        assert len(z.infolist())==36 and z.testzip() is None
        manifest=z.read('manifest.json')
        assert sha(manifest)==MANIFEST_SHA
        m=json.loads(manifest)
        assert m['scene_size']==[1672,941] and len(m['characters'])==11 and 'clap' in m['characters']
        assert set(z.namelist())==set(m['assets'])|TEXTS
        assert all(re.fullmatch(r'(?:village-[a-z-]+|curragh-session-(?:480|720|1080))\.webp',name) for name in m['assets'])
        assert m['session']['video_sha256']=='8d14a9b1c8fdd22d55b56be43a7a79da63f6ac967c38d0a09668493b77b72946'
        for name,info in m['assets'].items():
            assert z.getinfo(name).file_size==info['bytes']<=1000000
            data=z.read(name);assert sha(data)==info['sha256'],name
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP',name
                if name.startswith('village-character-') or name=='village-fairy-dance.webp':
                    assert im.n_frames==6,name
                if name=='village-lantern-flame.webp':assert im.n_frames==12
                for i in range(im.n_frames):im.seek(i);im.load()
            Path('assets',name).write_bytes(data)
        texts={n:z.read(n).decode('utf-8') for n in TEXTS-{'manifest.json'}}
    correct_dancer(Path('assets'),m)
    texts['scene.html']=install_background(Path('assets'),m,texts['scene.html'])
    texts['scene.html']=install_furniture(Path('assets'),m,texts['scene.html'])
    texts['scene.html']=refine(Path('assets'),m,texts['scene.html'])
    install_responsive(Path('assets'),m)
    texts['scene.html']=install_v10(Path('assets'),m,texts['scene.html'])
    prepare_portrait(Path('assets'),m)
    restore_lantern(Path('assets'),m,plate_background=compose_village(Path('assets'),m))
    texts['scene.css']+='\n.layered-village .village-furniture{inset:0;width:100%;height:100%}\n'
    texts['scene.css']+='\n.layered-village .village-flame{z-index:1;mix-blend-mode:normal;pointer-events:none}\n'
    texts['scene.html'],texts['scene.js.html'],texts['scene.css']=prepare_poster(m,texts['scene.html'],texts['scene.js.html'],texts['scene.css'])
    texts['scene.html'],texts['scene.js.html'],texts['scene.css']=apply_responsive(m,texts['scene.html'],texts['scene.js.html'],texts['scene.css'])
    texts['scene.html'],texts['scene.js.html'],texts['scene.css']=apply_v10(texts['scene.html'],texts['scene.js.html'],texts['scene.css'])
    htmlp=Path('index.html');html=htmlp.read_text()
    html,n=re.subn(r'<div class="village-view".*?(?=<div id="village-tooltip")',lambda _:texts['scene.html'],html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<script>\(\(\)=>\{const data=\[\["bouzouki".*?</body></html>',lambda _:texts['scene.js.html']+'</body></html>',html,count=1,flags=re.S);assert n==1
    html,n=re.subn(r'<figure class="session-visual">.*?</figure>',lambda _:texts['session.html'],html,count=1,flags=re.S);assert n==1
    html=re.sub(r'<p><strong>ランタン</strong>：.*?</p>','',html)
    assert html.count('data-character="clap"')==1 and 'data-village="lantern"' not in html
    htmlp.write_text(html)
    css=Path('style.css');css.write_text(css.read_text()+'\n'+texts['scene.css']+'\n#session .session-visual img{width:100%;height:auto;aspect-ratio:16/9;object-fit:contain}\n')
    Path('layered-release-manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
    print('LAYERED_ASSETS_VERIFIED: 31 files, 11 independent character animations, fairy, lantern and real session photograph.')
if __name__=='__main__':install()
