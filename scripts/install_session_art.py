"""Install exact reviewed V8 illustration derivatives, never substitute other bytes."""
from pathlib import Path
import hashlib, zipfile, re
from PIL import Image
from io import BytesIO

EXPECTED = {
    'session-art-480.webp': ('c1e486e29eb6a21a53d27d7152d6a89a5f3bf0d4be218f5757f8e129fabc6a5f', (480,360)),
    'session-art-720.webp': ('818ce411acf2a3c11bd11db6c98b422e1bea1cfe1e26d6fddab6df583b650912', (720,540)),
    'session-art-1080.webp': ('9059c8c7adc6c821c29d997f0571bac80f61e3763617af76c073923ee46dc090', (1080,810)),
}
def install(root=Path('.')):
    archive=root/'session-art.zip'
    if not archive.is_file():
        print('SESSION_ART_NOT_REGISTERED: existing photo-derived candidate retained')
        return False
    images={}
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == sorted(EXPECTED), 'Unexpected illustration archive entries'
        for name,(expected,size) in EXPECTED.items():
            assert z.getinfo(name).file_size < 300000
            data=z.read(name)
            assert hashlib.sha256(data).hexdigest()==expected, name
            with Image.open(BytesIO(data)) as im:
                assert im.format=='WEBP' and im.size==size, name
                im.load()
            images[name]=data
    html_path=root/'index.html'
    html=html_path.read_text(encoding='utf-8')
    figure='<figure class="session-visual"><img src="assets/session-art-1080.webp" srcset="assets/session-art-480.webp 480w, assets/session-art-720.webp 720w, assets/session-art-1080.webp 1080w" sizes="(max-width:700px) 88vw, 520px" width="1080" height="810" loading="lazy" decoding="async" alt="ハープやフィドルを囲むアイリッシュセッションの水彩イラスト"><figcaption>IRISH MUSIC IN NAGOYA <span>イメージイラスト（AI生成・実際の活動写真ではありません）</span></figcaption></figure>'
    html,n=re.subn(r'<figure class="session-visual">.*?</figure>',lambda _:figure,html,flags=re.S)
    assert n==1,'Session figure missing or ambiguous'
    assets=root/'assets'
    assets.mkdir(exist_ok=True)
    for name,data in images.items(): (assets/name).write_bytes(data)
    html_path.write_text(html,encoding='utf-8')
    css=root/'style.css'
    css.write_text(css.read_text(encoding='utf-8')+'\n#session .session-visual img{width:100%;height:auto;aspect-ratio:4/3;object-fit:contain;background:#eee5d5}\n',encoding='utf-8')
    print('SESSION_ART_SHA_VERIFIED: 3/3; AI illustration label installed')
    return True

if __name__=='__main__': install()
