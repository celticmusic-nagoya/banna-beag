"""v21 editorial refinement after exact v20 reproduction; no asset or scene changes."""
import hashlib,json,os,re
from pathlib import Path
BASE='2ee40bbcebfd22998825f45e3f600a7b2b104fca'
BASE_DIGEST='7fe903a96da164ddf9dd6ed8e06cf0aca23c31f248c896ef912141b8b77fb8d5'
STYLE='''
/* v21: Japanese headings use Japanese Mincho first, not Georgia old-style digits. */
#events .market-event h3,#join h2,#join .community-invite h3,#session .columns h3{
 font-family:"Yu Mincho","Hiragino Mincho ProN","Noto Serif CJK JP","Noto Serif JP","MS PMincho",serif;
 font-variant-numeric:lining-nums;letter-spacing:.015em;line-break:strict;word-break:normal;
}
#join .community-name-en{font-family:Georgia,serif;letter-spacing:normal}
#events .market-event h3{font-size:clamp(1.35rem,3.15vw,2.8rem);line-height:1.45;letter-spacing:.035em;overflow-wrap:normal}
#events .market-title-edition{white-space:nowrap}
#events .market-title-name{display:inline-block;max-width:100%;overflow-wrap:normal;word-break:normal}
#events .market-title-sub{font-size:.73em;margin-top:.3em;line-height:1.5}
#events .market-event .market-info{padding:1rem 0 0}
#events .market-event .market-copy{max-width:42em;margin:1rem 0 0;line-height:1.85;line-break:strict;overflow-wrap:break-word;text-wrap:pretty}
#events .market-event .market-post{margin:.65rem 0 0}
#events .market-event>a{margin-top:.35rem}
#events .event-feature h3{font-size:clamp(1.35rem,2.65vw,2.4rem);max-width:none;line-height:1.28;text-wrap:balance;overflow-wrap:normal;letter-spacing:0}
#events .event-feature h3 .event-title-part{display:block}
#events .event-venue{line-break:strict;overflow-wrap:break-word}
#events .market-city{display:inline-block;white-space:nowrap}
@media(max-width:360px){
 #events .market-city{display:block}
 #events .market-event .market-post summary{font-size:.9rem}
 #events .market-event>a{font-size:.9rem}
}
@media(min-width:1001px){
 .village-adopted #events .market-event{display:grid;grid-template-columns:minmax(0,.83fr) minmax(0,1.17fr);column-gap:clamp(1.6rem,4vw,3.5rem);align-items:start}
 #events .market-event .eyebrow,#events .market-event h3{grid-column:1/-1;grid-row:auto}
 #events .market-event h3{margin-bottom:0;padding-bottom:1.1rem;border-bottom:1px dashed #71866a}
 #events .market-event .market-info{grid-column:1;grid-row:3/6;border-top:0;padding:1.35rem 0 0}
 #events .market-event .market-copy{grid-column:2;grid-row:3;margin:1.15rem 0 0}
 #events .market-event .market-post{grid-column:2;grid-row:4}
 #events .market-event>a{grid-column:2;grid-row:5;justify-self:start}
}
@media(max-width:480px){
 #events .market-event h3{font-size:clamp(1.25rem,5.35vw,1.55rem);letter-spacing:0}
 #events .market-title-sub{font-size:.76em;letter-spacing:0}
 #events .event-feature h3{font-size:clamp(1.3rem,5vw,1.55rem)}
}
'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v21_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='v21' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='0465707dea1adcee8a978ba0e2a62b33d243e19a'
        assert approval['review_run_id']==47034672228 and approval['review_artifact_id']==15685962788
        assert approval['authorization']=="ok：v21を正式採用し、main統合・公開・公開後QAを実行してください。"
    hpath=Path('index.html');cpath=Path('style.css');mpath=Path('layered-release-manifest.json')
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))
    before={str(p):digest(p) for p in files}
    assert len(before)==91
    assert hashlib.sha256(''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()).hexdigest()==BASE_DIGEST
    m=json.loads(mpath.read_text());assert m['v20_review']['status']=='approved'
    h=hpath.read_text();css=cpath.read_text()
    old_scene=re.search(r'<section class="village-intro".*?</section>',h,re.S)[0]
    def one(old,repl):
        nonlocal h
        assert h.count(old)==1,old
        h=h.replace(old,repl,1)
    one('<h3>第5回 つくりてのサーカス<span class="market-title-sub">クリスマスマーケット</span></h3>','<h3><span class="market-title-edition">第５回</span> <span class="market-title-name">つくりてのサーカス</span><span class="market-title-sub">クリスマスマーケット</span></h3>')
    one('<p><time datetime="2026-12-06">','<p class="market-info"><time datetime="2026-12-06">')
    one('はるひ夢の森公園（愛知県清須市）</span>','はるひ夢の森公園<span class="market-city">（愛知県清須市）</span></span>')
    one('<summary>主催者のInstagram投稿を表示</summary>','<summary>Instagram投稿を見る</summary>')
    one('イベント詳細（主催者Instagram） ↗','イベント詳細（Instagram） ↗')
    one('<p>クリスマスマーケットの開場から、会場のBGMとしてアイリッシュ音楽を生演奏します。決まったステージ時刻はなく、開催中に随時演奏する予定です。お買い物やお食事とともに、音楽をお楽しみください。</p>','<p class="market-copy">クリスマスマーケットの開場から、会場でアイリッシュ音楽を生演奏します。決まったステージ時刻はなく、開催時間中に随時演奏予定です。お買い物やお食事の合間に、音楽もお楽しみください。</p>')
    one('<h3>MEIEKI CHRISTMAS RELAXIN’ NIGHT &amp; LIGHT</h3>','<h3 lang="en"><span class="event-title-part">MEIEKI CHRISTMAS</span> <span class="event-title-part">RELAXIN’ NIGHT &amp; LIGHT</span></h3>')
    assert re.search(r'<section class="village-intro".*?</section>',h,re.S)[0]==old_scene
    # Explicit dismissal must not be undone by hit-test changes beneath the
    # stationary mouse when the close button disappears. Resume on real motion.
    one('let current=null,last=null,pinned=false,timer;','let current=null,last=null,pinned=false,timer,desktopDismissPoint=null;')
    one("if(b.dataset.village!=='fairy'&&(e.pointerType==='mouse'||e.pointerType==='pen')","if(!desktopDismissPoint&&b.dataset.village!=='fairy'&&(e.pointerType==='mouse'||e.pointerType==='pen')")
    one("if(mobile.matches||!['mouse','pen'].includes(e.pointerType))return;","if(mobile.matches||desktopDismissPoint||!['mouse','pen'].includes(e.pointerType))return;")
    one("closeButton.addEventListener('click',()=>close(true));","closeButton.addEventListener('click',e=>{if(!mobile.matches&&e.detail>0)desktopDismissPoint={x:e.clientX,y:e.clientY};close(true)});")
    one('// v19: native one-finger exploration',"""document.addEventListener('pointermove',e=>{
 if(mobile.matches||!desktopDismissPoint||!['mouse','pen'].includes(e.pointerType))return;
 if(Math.hypot(e.clientX-desktopDismissPoint.x,e.clientY-desktopDismissPoint.y)<2)return;
 desktopDismissPoint=null;
 const hit=document.elementFromPoint(e.clientX,e.clientY);
 const zone=hit?.closest('[data-hover-zone]'),marker=hit?.closest('.village-spot');
 const b=zone?buttons.find(b=>b.dataset.village===zone.dataset.hoverZone):marker;
 if(b&&scene.contains(b)&&b.dataset.village!=='fairy'&&(current!==b.dataset.village||panel.hidden))show(b,false);
},true);
mobile.addEventListener('change',()=>{desktopDismissPoint=null});
 // v19: native one-finger exploration""")
    css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hpath.write_text(h);cpath.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v21_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'scope':'editorial typography and event layout; suppress stationary desktop hover after explicit tooltip dismissal','unchanged_webp_count':86,'village_html_unchanged':True,'desktop_dismissal_guard':True,'event_facts_unchanged':True}
    if approval is not None:
        assert digest(hpath)==approval['review_index_sha256']
        assert digest(cpath)==approval['review_css_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in files).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v21_review']['status']='approved'
        m['v21_review']['adoption']=approval
        print('V21_APPROVED_RELEASE_MATCH: exact 91 reviewed files; manifest approval metadata only')
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V21_EDITORIAL_REVIEW',json.dumps(m['v21_review']))
if __name__=='__main__':main()
