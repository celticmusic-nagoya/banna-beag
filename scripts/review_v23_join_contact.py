"""v23: optional LINE, public participation information, discreet contact; exact v22 baseline."""
import hashlib,json,os,re
from pathlib import Path

BASE='b7a487dca776e02440aba0874cd281f25c903a33'
BASE_DIGEST='0a42b839af5fe1327e9e5ae0039bd4a16c853ecc97e602948122ee997c760b44'
IG='https://www.instagram.com/nagoya_irish/'
STYLE='''
/* v23: an open community; public information first, optional LINE exchange second. */
.festival-edition #join .join-intro{max-width:680px;line-height:1.8;line-break:strict;text-wrap:pretty}
.festival-edition #join .join-intro p+p{margin-top:.55rem}
.festival-edition #join .social-links{margin-top:1.15rem}
#join .social-contact-note{font-size:.84rem;color:#465a48;line-height:1.75;margin:.8rem auto 0;max-width:460px;line-break:strict;text-wrap:pretty}
.festival-edition #join .community-invite{
 max-width:620px;margin:2rem auto 0;padding:clamp(1.1rem,3vw,1.8rem);
 background:#faf2e5;color:#344e39;border:1px solid #a4b18c;outline:none;box-shadow:none;border-radius:10px;text-align:left;
}
.festival-edition #join .community-invite .eyebrow{color:#52684c;margin:0 0 .4rem}
.festival-edition #join .community-invite h3{margin:.25rem 0 .65rem;line-height:1.6}
.festival-edition #join .community-invite p:not(.eyebrow){margin:.45rem 0;line-height:1.75;line-break:strict}
.festival-edition #join .community-cta{display:inline-flex;align-items:center;min-height:44px;margin-top:.65rem;padding:.65rem .9rem;background:transparent;color:#344e39;border:1px solid #71866a;border-radius:6px;font-size:.92rem;line-height:1.5}
.festival-edition #join .community-cta:hover{background:#e3eccf}
.festival-edition #join .community-cta:focus-visible{outline:3px solid #936629;outline-offset:4px}
@media(max-width:360px){
 .festival-edition #join .community-cta{font-size:.85rem;padding:.65rem .6rem}
}
'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v23_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='v23' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='1fb8d583746457128fc661889cc08c210ca94004'
        assert approval['review_run_id']==47134321085 and approval['review_artifact_id']==15738377100
        assert approval['authorization']=='ok'
    hpath=Path('index.html');cpath=Path('style.css');mpath=Path('layered-release-manifest.json')
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))+[Path('assets/og-banna-beag-v22.jpg')]
    before={str(p):digest(p) for p in files}
    assert len(before)==92
    assert hashlib.sha256(''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()).hexdigest()==BASE_DIGEST
    m=json.loads(mpath.read_text());assert m['v22_review']['status']=='approved'
    h=hpath.read_text();css=cpath.read_text()
    scene=re.search(r'<section class="village-intro".*?</section>',h,re.S)[0]
    events=re.search(r'<section id="events".*?</section><section id="gallery"',h,re.S)[0]
    def one(old,new):
        nonlocal h
        assert h.count(old)==1,old
        h=h.replace(old,new,1)
    # Update the existing join section only. Preserve all verified URLs.
    join=re.search(r'<section id="join".*?</section>',h,re.S)[0]
    new=join
    new,n=re.subn(r'<div class="join-intro">.*?</div>','<div class="join-intro"><p>セッションの日程や活動の情報は、このサイトや公式SNSでご確認いただけます。</p><p>楽器を持っての参加も、聴くだけの参加も歓迎です。</p></div>',new,count=1,flags=re.S);assert n==1
    invite=re.search(r'<div class="community-invite">.*?</div>',new,re.S)[0]
    socials=re.search(r'<div class="social-links">.*?</div>',new,re.S)[0]
    updated=invite.replace('<p>初めての方も、お気軽にどうぞ。</p>','<p>セッションの情報やメンバー同士の交流にご利用いただけます。</p><p class="line-optional">参加にあたって、オープンチャットへの加入は必須ではありません。</p>')
    assert updated!=invite
    updated=updated.replace('LINEオープンチャットに参加 ↗','LINEオープンチャットを見る ↗')
    assert updated!=invite and 'LINEオープンチャットを見る' in updated
    assert new.count(invite+socials)==1
    new=new.replace(invite+socials,socials+'<p class="social-contact-note">活動や出演に関するお問い合わせは、公式SNSへ。</p>'+updated,1)
    one(join,new)
    assert re.search(r'<section class="village-intro".*?</section>',h,re.S)[0]==scene
    assert re.search(r'<section id="events".*?</section><section id="gallery"',h,re.S)[0]==events
    css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hpath.write_text(h);cpath.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v23_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'unchanged_webp_count':86,'social_image_unchanged':True,'village_html_unchanged':True,'event_html_unchanged':True,'contact_profile':IG,'line_optional':True,'public_information_first':True,'organizer_card_removed':True,'scope':'website and official SNS first; LINE optional; one discreet inquiry note, no new contact endpoint or conditions'}
    if approval is not None:
        assert digest(hpath)==approval['review_index_sha256']
        assert digest(cpath)==approval['review_css_sha256']
        assert digest(Path('assets/og-banna-beag-v22.jpg'))==approval['review_ogp_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in files).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v23_review']['status']='approved'
        m['v23_review']['adoption']=approval
        print('V23_APPROVED_RELEASE_MATCH: exact 92 reviewed files; manifest approval metadata only')
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V23_REVIEW',json.dumps(m['v23_review']))
if __name__=='__main__':main()
