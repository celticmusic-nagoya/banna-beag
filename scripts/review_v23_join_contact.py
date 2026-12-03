"""v23: separate participant and event-organizer paths; exact v22 baseline."""
import hashlib,json,os,re
from pathlib import Path

BASE='b7a487dca776e02440aba0874cd281f25c903a33'
BASE_DIGEST='0a42b839af5fe1327e9e5ae0039bd4a16c853ecc97e602948122ee997c760b44'
IG='https://www.instagram.com/nagoya_irish/'
STYLE='''
/* v23: approachable, editorial participation and organizer guide. */
#join .join-guide{max-width:760px;margin:1.8rem auto 0;text-align:left}
#join .join-guide h3,#join .organizer-guide h3{font-family:"Yu Mincho","Hiragino Mincho ProN","Noto Serif CJK JP",serif;font-size:clamp(1.3rem,2.3vw,1.85rem);font-weight:400;letter-spacing:.02em;line-height:1.5;margin:.25rem 0 .65rem;line-break:strict}
#join .join-steps{list-style:none;padding:0;margin:.9rem 0 0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem;counter-reset:join}
#join .join-steps li{counter-increment:join;position:relative;padding:.9rem 0 0;border-top:1px solid #89997c;min-width:0;line-height:1.65}
#join .join-steps li::before{content:"0" counter(join);font:italic 1rem Georgia,serif;color:#52684c;display:block;margin-bottom:.3rem}
#join .join-steps strong{display:block;line-height:1.5;font-size:1rem;margin-bottom:.35rem}
#join .join-steps p{font-size:.9rem;margin:0;line-break:strict;overflow-wrap:break-word}
#join .organizer-guide{max-width:760px;margin:2.1rem auto 0;padding:clamp(1.2rem,3vw,2rem);text-align:left;background:#faf2e5;border:1px solid #aa8b60;border-radius:12px}
#join .organizer-guide .eyebrow{color:#52684c;margin:0}
#join .organizer-guide p:not(.eyebrow){line-height:1.75;margin:.65rem 0;line-break:strict;overflow-wrap:break-word}
#join .organizer-guide .request-details{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.35rem 1.2rem;margin:.8rem 0 1.2rem;padding-left:1.25rem;font-size:.9rem;line-height:1.6}
#join .organizer-contact{display:inline-flex;align-items:center;gap:.7rem;min-height:44px;max-width:100%;padding:.65rem 1rem;border:1px solid #344e39;border-radius:6px;font-weight:700;text-decoration:none;line-height:1.5;overflow-wrap:break-word}
#join .organizer-contact:hover{background:#344e39;color:#faf2e5}
#join .organizer-contact:focus-visible{outline:3px solid #936629;outline-offset:4px}
#join .organizer-note{font-size:.8rem;color:#52684c}
#join .organizer-guide:target{scroll-margin-top:1rem}
footer .organizer-footer{display:inline-flex;min-height:44px;align-items:center}
@media(max-width:600px){
 #join .join-steps{grid-template-columns:1fr;gap:.75rem}
 #join .join-steps li{padding:.7rem 0 .15rem 2.35rem}
 #join .join-steps li::before{position:absolute;left:0;top:.75rem}
 #join .organizer-guide .request-details{grid-template-columns:1fr}
}
'''
GUIDE='''<section class="join-guide" aria-labelledby="join-guide-heading"><h3 id="join-guide-heading">セッションに参加するには</h3><ol class="join-steps"><li><strong>日程を確認</strong><p>LINEオープンチャットで、次回のセッションをご確認ください。</p></li><li><strong>演奏する・聴く</strong><p>楽器を持って演奏に加わる方も、聴いてみたい方も歓迎です。</p></li><li><strong>初めての方も</strong><p>参加方法や気になることは、オープンチャットでご確認ください。</p></li></ol></section>'''
ORGANIZER='''<section class="organizer-guide" id="contact" aria-labelledby="organizer-heading"><p class="eyebrow" lang="en">PERFORMANCE INQUIRIES</p><h3 id="organizer-heading">イベント出演のご相談</h3><p>地域のイベントやマルシェなどでのアイリッシュ音楽の生演奏について、ご相談いただけます。</p><p>ご相談の際は、以下の情報をお知らせいただくとスムーズです。</p><ul class="request-details"><li>開催日・時間</li><li>会場・所在地</li><li>イベントの内容・演奏のご希望</li><li>ご予算・音響設備など</li></ul><a class="organizer-contact" href="'''+IG+'''" target="_blank" rel="noopener noreferrer">公式Instagramへ <span aria-hidden="true">↗</span></a><p class="organizer-note">出演のご相談は公式Instagramから。日程や演奏内容、出演条件は個別にご相談ください。</p></section>'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert os.environ.get('GITHUB_EVENT_NAME')=='pull_request','v23 requires explicit adoption'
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
    # Keep approved existing LINE URL and CTA, social links and event sections.
    one('<div class="community-invite">',GUIDE+'<div class="community-invite">')
    one('<div class="social-links">',ORGANIZER+'<div class="social-links">')
    one('<p>Irish Music &amp; Community · Nagoya, Japan</p>','<p>Irish Music &amp; Community · Nagoya, Japan</p><p><a class="organizer-footer" href="#contact">イベント出演のご相談</a></p>')
    assert re.search(r'<section class="village-intro".*?</section>',h,re.S)[0]==scene
    assert re.search(r'<section id="events".*?</section><section id="gallery"',h,re.S)[0]==events
    css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hpath.write_text(h);cpath.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v23_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'unchanged_webp_count':86,'social_image_unchanged':True,'village_html_unchanged':True,'event_html_unchanged':True,'contact_profile':IG,'scope':'participant guide and organizer contact navigation; no new contact endpoint, performance or membership conditions'}
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V23_REVIEW',json.dumps(m['v23_review']))
if __name__=='__main__':main()
