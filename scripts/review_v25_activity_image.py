"""v25: exact tested responsive activity image; keep all approved v24 assets."""
import hashlib,json,os
from pathlib import Path
from PIL import Image
BASE='613fcf2ff9b7c8b886f3c23e420c92e189d948a0'
BASE_DIGEST='17e146c660f699731d795cf7c2d4cdc7c5c7c93e3ff702717335f7f1426fe895'
ORIGINAL='aa1645bc34454fa04b48b2c56331e40e8364864b1b3c6e1420068f99aebff90a'
DERIVATIVE='ecfb37e0c22f1e40a61cf1478ed179696df31a370b940f05883709d9fac1b491'
TESTED_HTML='842f2aa8480ef3676ea0cd91eb335d198f709681bbb7b9fcdceea65588a016fc'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v25_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='v25' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='d82828f960005156f27324f0929d0ec83c78f61c'
        assert approval['review_run_id']==47343347757 and approval['review_artifact_id']==15846288644
        assert approval['authorization']=="ok：v25を正式採用し、main統合・公開・公開後QAを実行してください。"
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))+[Path('assets/og-banna-beag-v22.jpg')]
    before={str(p):digest(p) for p in files}
    assert len(before)==92
    assert hashlib.sha256(''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()).hexdigest()==BASE_DIGEST
    hp=Path('index.html');mp=Path('layered-release-manifest.json')
    m=json.loads(mp.read_text());assert m['v24_review']['status']=='approved'
    source=Path('assets/hero-session-mobile.webp')
    small=Path('assets/hero-session-mobile-v25-720.webp')
    assert digest(source)==ORIGINAL and not small.exists()
    with Image.open(source) as im:
        assert im.size==(1080,913)
        im.thumbnail((720,720),Image.Resampling.LANCZOS)
        assert im.size==(720,609)
        im.save(small,format='WEBP',quality=82,method=6)
    assert small.stat().st_size==101496 and digest(small)==DERIVATIVE
    h=hp.read_text()
    old='<source media="(max-width:700px)" srcset="assets/hero-session-mobile.webp">'
    new='<source media="(max-width:700px)" srcset="assets/hero-session-mobile-v25-720.webp 720w, assets/hero-session-mobile.webp 1080w" sizes="calc(100vw - 36px)">'
    assert h.count(old)==1
    hp.write_text(h.replace(old,new,1))
    assert digest(hp)==TESTED_HTML
    assert all(digest(Path(p))==sha for p,sha in before.items() if p!='index.html')
    m['v25_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'experiment_head':'b6d81ab4a72650bdad266ba47daad521f4bc107a','experiment_run':47336546738,'experiment_artifact':15840439317,'unchanged_webp_count':86,'new_webp_count':1,'source_sha256':ORIGINAL,'derivative_sha256':DERIVATIVE,'derivative_bytes':101496,'derivative_dimensions':[720,609],'scope':'one responsive activity image derivative only; CSS, originals, animation and all other content unchanged'}
    if approval is not None:
        assert digest(hp)==approval['review_index_sha256']
        assert digest(Path('style.css'))==approval['review_css_sha256']
        assert digest(Path('assets/og-banna-beag-v22.jpg'))==approval['review_ogp_sha256']
        assert digest(small)==approval['review_derivative_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        final_files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))+[Path('assets/og-banna-beag-v22.jpg')]
        assert len(final_files)==93
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in final_files).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v25_review']['status']='approved'
        m['v25_review']['adoption']=approval
        print('V25_APPROVED_RELEASE_MATCH: exact 93 reviewed files; manifest approval metadata only')
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V25_EXACT_EXPERIMENT_MATCH',json.dumps(m['v25_review']))
if __name__=='__main__':main()
