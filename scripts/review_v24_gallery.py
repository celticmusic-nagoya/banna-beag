"""v24: preserve approved images, render original aspect ratios in the gallery."""
import hashlib,json,os,re
from pathlib import Path
BASE='15f794c1a6874d02ae51a73123e7e52db0c015ec'
BASE_DIGEST='254df38813975e9d0d2fe38089495d2dfcf2171fdc3bf7b4f4e9210e127592b3'
STYLE='''
/* v24: native image framing; no cropping, stretching or empty image bands. */
#gallery .gallery figure img{aspect-ratio:auto;height:auto;object-fit:contain;background:transparent}
#gallery .gallery figcaption{letter-spacing:.025em}
#gallery .gallery-intro-phrase{display:inline-block;white-space:nowrap}
@media(min-width:701px){
 #gallery .gallery{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.33fr);align-items:stretch}
 #gallery .gallery figure{display:flex;flex-direction:column}
 #gallery .gallery figcaption{margin-top:auto}
}
@media(max-width:700px){
 #gallery .gallery{align-items:start}
}
'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v24_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='v24' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='8fac18676d379156438c26af9c75c3f3ad48894c'
        assert approval['review_run_id']==47306451109 and approval['review_artifact_id']==15825993645
        assert approval['authorization']=="ok：v24を正式採用し、main統合・公開・公開後QAを実行してください。"
    hp,cp,mp=map(Path,('index.html','style.css','layered-release-manifest.json'))
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))+[Path('assets/og-banna-beag-v22.jpg')]
    before={str(p):digest(p) for p in files}
    assert len(before)==92
    assert hashlib.sha256(''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()).hexdigest()==BASE_DIGEST
    h=hp.read_text();css=cp.read_text();m=json.loads(mp.read_text());assert m['v23_review']['status']=='approved'
    old=re.search(r'<section id="gallery".*?</section>',h,re.S)[0]
    intro='<p>セッションやイベントでのひとこま。</p>'
    assert old.count(intro)==1
    new=old.replace(intro,'<p>セッションやイベントでの<span class="gallery-intro-phrase">ひとこま。</span></p>',1)
    # Keep the actual approved photos, captions, source dimensions and order.
    for asset,desktop in [('community','min(26vw, 330px)'),('festival','min(26vw, 330px)'),('outdoor-community','min(35vw, 455px)')]:
        pattern=r'(<img src="assets/'+asset+r'\.webp"[^>]*? sizes=")[^"]+("[^>]*>)'
        new,n=re.subn(pattern,lambda a:a[1]+'(max-width:700px) min(calc(90vw - 22px), 518px), '+desktop+a[2],new,count=1);assert n==1,asset
    assert new!=old
    h=h.replace(old,new,1);css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hp.write_text(h);cp.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v24_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'unchanged_webp_count':86,'social_image_unchanged':True,'scope':'gallery native aspect ratios, responsive image sizing and narrow-width intro phrase wrapping; no asset, text, caption, order, event or interaction changes'}
    if approval is not None:
        assert digest(hp)==approval['review_index_sha256']
        assert digest(cp)==approval['review_css_sha256']
        assert digest(Path('assets/og-banna-beag-v22.jpg'))==approval['review_ogp_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in files).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v24_review']['status']='approved'
        m['v24_review']['adoption']=approval
        print('V24_APPROVED_RELEASE_MATCH: exact 92 reviewed files; manifest approval metadata only')
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V24_REVIEW',json.dumps(m['v24_review']))
if __name__=='__main__':main()
