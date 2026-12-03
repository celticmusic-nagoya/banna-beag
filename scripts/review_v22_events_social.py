"""v22: explicit JST event lifecycle and social share art from approved v21."""
import hashlib,json,os,re
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
BASE='004a622484f72211c87f95277169bfacb42d6242'
BASE_DIGEST='0c9111c0c8d6d4eee32aea37dec8e7e4ba6acc424dc57ff724d9c9516333453e'
SITE='https://celticmusic-nagoya.github.io/banna-beag/'
ART='assets/og-banna-beag-v22.jpg'
EVENTS=[
 {'id':'market-1206','group':'tsukurite-circus','date':'12.06','title':'つくりてのサーカス クリスマスマーケット','start':'2026-12-06T10:30:00+09:00','end':'2026-12-06T15:30:00+09:00','venue':'はるひ夢の森公園','city':'清須市','link':'https://www.instagram.com/p/DgRKsG5k-6G/','description':'開場から開催時間中に随時アイリッシュ音楽を生演奏。固定のステージ時刻はありません。'},
 {'id':'meieki-1224','group':'meieki-christmas','date':'12.24','title':'MEIEKI CHRISTMAS RELAXIN’ NIGHT & LIGHT','start':'2026-12-24T18:00:00+09:00','end':'2026-12-24T18:40:00+09:00','venue':'タワーズガーデン','city':'名古屋市','link':'https://prtimes.jp/main/html/rd/p/000000105.000160429.html'},
 {'id':'meieki-1225','group':'meieki-christmas','date':'12.25','title':'MEIEKI CHRISTMAS RELAXIN’ NIGHT & LIGHT','start':'2026-12-25T18:20:00+09:00','end':'2026-12-25T19:00:00+09:00','venue':'meieki parklet','city':'名古屋市','link':'https://prtimes.jp/main/html/rd/p/000000105.000160429.html'}
]
STYLE='''
/* v22: historical events remain readable without duplicating posters. */
#events [hidden]{display:none!important}
#events .event-archive{margin-top:clamp(1.8rem,4vw,3.5rem);padding-top:1.25rem;border-top:1px solid #a4b18c}
#events .event-archive>h3{font-size:clamp(1.4rem,2.4vw,2rem);font-family:"Yu Mincho","Hiragino Mincho ProN","Noto Serif CJK JP",serif;font-weight:400;margin:0 0 1.25rem}
#events .event-archive .event-feature{margin-bottom:1.5rem}
#events .event-ended{display:inline-block;margin:.35rem 0 0;padding:.08rem .55rem;border:1px solid #89977b;border-radius:4px;font-size:.75rem;font-weight:500;line-height:1.5}
#events .event-empty{margin:0 0 1.5rem;line-height:1.8}
'''
JS='''
<script id="event-lifecycle-controller">(()=>{
 const records=JSON.parse(document.getElementById('event-calendar-data').textContent);
 const root=document.getElementById('events'),archive=document.getElementById('past-events'),empty=document.getElementById('event-empty');
 const banner=document.querySelector('.next-event'),label=banner.querySelector('.eyebrow'),date=banner.querySelector('strong'),name=banner.querySelector('.next-event-name'),link=banner.querySelector('a');
 const groups=[...new Set(records.map(e=>e.group))].map(id=>({id,node:document.getElementById(id),items:records.filter(e=>e.group===id)}));
 let lastSignature='';
 function refresh(){
  const now=Date.now(),remaining=records.filter(e=>now<Date.parse(e.end)).sort((a,b)=>Date.parse(a.start)-Date.parse(b.start));
  const next=remaining[0],signature=records.map(e=>now>=Date.parse(e.end)?'past':now>=Date.parse(e.start)?'today':'future').join('|');
  if(signature===lastSignature)return;
  lastSignature=signature;
  for(const e of records){const row=document.querySelector('[data-event-id="'+e.id+'"]');row.querySelector('.event-ended').hidden=now<Date.parse(e.end);}
  const past=groups.filter(g=>g.items.every(e=>now>=Date.parse(e.end))).sort((a,b)=>Math.max(...b.items.map(e=>Date.parse(e.end)))-Math.max(...a.items.map(e=>Date.parse(e.end))));
  for(const g of groups.filter(g=>!past.includes(g))){if(g.node.parentElement!==root)root.insertBefore(g.node,archive)}
  for(const g of past){if(g.node.parentElement!==archive||g.node!==archive.lastElementChild)archive.append(g.node)}
  archive.hidden=!past.length;empty.hidden=!!next;
  label.textContent=next?(now>=Date.parse(next.start)?'本日の出演':'次回出演'):'出演情報';
  date.textContent=next?next.date:'';date.hidden=!next;
  name.textContent=next?next.title+(next.group==='meieki-christmas'?' ／ '+next.venue:''):'次回出演は決まり次第お知らせします。';
  link.setAttribute('href',next?'#'+next.group:'#events');
  banner.dataset.eventState=next?next.id:'none';
 }
 refresh();setInterval(refresh,60000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
 addEventListener('pageshow',refresh);
})();</script>
'''
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def social_art():
    src=Path('assets/village-poster-v16.webp')
    with Image.open(src) as im:
        canvas=ImageOps.fit(im.convert('RGB'),(1200,630),Image.Resampling.LANCZOS,centering=(.5,.5)).convert('RGBA')
    shade=Image.new('RGBA',canvas.size);d=ImageDraw.Draw(shade)
    for y in range(155):
        d.line((0,y,1199,y),fill=(25,48,35,round(231*(1-y/155)**1.25)))
    canvas=Image.alpha_composite(canvas,shade)
    draw=ImageDraw.Draw(canvas)
    serif=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',55)
    sans=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23)
    draw.text((36,19),'Banna Beag',font=serif,fill='#fff5e2',stroke_width=1,stroke_fill='#263e30')
    draw.text((1164,43),'IRISH MUSIC  /  NAGOYA',font=sans,fill='#fff5e2',anchor='ra',stroke_width=1,stroke_fill='#263e30')
    draw.line((36,91,1164,91),fill='#e8c995',width=2)
    dest=Path(ART);canvas.convert('RGB').save(dest,format='JPEG',quality=90,subsampling=0,optimize=True)
    assert dest.stat().st_size<600000
    with Image.open(dest) as im:assert im.size==(1200,630) and im.format=='JPEG'
    return {'source':str(src),'source_sha256':digest(src),'file':ART,'sha256':digest(dest),'width':1200,'height':630,'bytes':dest.stat().st_size}
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/v22_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='v22' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='df751a9982317bb8e6863505bc2a49b1c6ac10fb'
        assert approval['review_run_id']==47043631403 and approval['review_artifact_id']==15689137838
        assert approval['authorization']=="ok：v22を正式採用し、main統合・公開・公開後QAを実行してください。"
    hpath=Path('index.html');cpath=Path('style.css');mpath=Path('layered-release-manifest.json')
    files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(Path('assets').glob('*.webp'))
    before={str(p):digest(p) for p in files}
    assert len(before)==91
    assert hashlib.sha256(''.join(f'{sha}  {name}\n' for name,sha in before.items()).encode()).hexdigest()==BASE_DIGEST
    m=json.loads(mpath.read_text());assert m['v21_review']['status']=='approved'
    h=hpath.read_text();css=cpath.read_text()
    old_scene=re.search(r'<div class="village-explore">.*?</section>',h,re.S)[0]
    def one(old,repl):
        nonlocal h
        assert h.count(old)==1,old
        h=h.replace(old,repl,1)
    art=social_art()
    metadata=''.join(f'<meta property="og:{key}" content="{value}">' for key,value in [('image',SITE+ART),('image:type','image/jpeg'),('image:width','1200'),('image:height','630'),('image:alt','アイルランドの音楽村を描いたBanna Beagのイラスト'),('locale','ja_JP'),('site_name','Banna Beag')])
    metadata+='<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="'+SITE+ART+'"><meta name="twitter:image:alt" content="Banna Beagの音楽村">'
    graph=[]
    for e in EVENTS:
        address={'@type':'PostalAddress','addressLocality':e['city'],'addressRegion':'愛知県','addressCountry':'JP'}
        event={'@type':'Event','@id':SITE+'#'+e['id'],'name':e['title'],'startDate':e['start'],'endDate':e['end'],'eventAttendanceMode':'https://schema.org/OfflineEventAttendanceMode','location':{'@type':'Place','name':e['venue'],'address':address},'url':e['link'],'performer':{'@type':'MusicGroup','name':'Banna Beag','url':SITE}}
        if 'description' in e:event['description']=e['description']
        graph.append(event)
    metadata+='<script id="event-structured-data" type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False,separators=(',',':'))+'</script>'
    one('<meta name="theme-color"',metadata+'<meta name="theme-color"')
    one('<aside class="next-event" aria-label="次回出演情報">','<aside class="next-event" aria-label="出演情報" aria-live="polite">')
    one('<p class="market-info"><time datetime="2026-12-06">','<p class="market-info" data-event-id="market-1206"><time datetime="2026-12-06">')
    one('イベント開催時間 10:30〜15:30</span></p>','イベント開催時間 10:30〜15:30</span><span class="event-ended" hidden>終了</span></p>')
    one('<div class="event-feature"><figure class="event-poster">','<div class="event-feature" id="meieki-christmas"><figure class="event-poster">')
    for e in EVENTS[1:]:
        one('<p><time datetime="'+e['start']+'">','<p data-event-id="'+e['id']+'"><time datetime="'+e['start']+'">')
        one('<span class="event-venue">'+e['venue']+'</span></p>','<span class="event-venue">'+e['venue']+'</span><span class="event-ended" hidden>終了</span></p>')
    one('<h2 lang="en">Upcoming Events</h2>','<h2 lang="en">Upcoming Events</h2><p id="event-empty" class="event-empty" hidden>次回出演は決まり次第お知らせします。</p>')
    calendar='<script id="event-calendar-data" type="application/json">'+json.dumps(EVENTS,ensure_ascii=False,separators=(',',':'))+'</script>'
    one('</article></div></section><section id="gallery"','</article></div><section id="past-events" class="event-archive" aria-labelledby="past-events-heading" hidden><h3 id="past-events-heading">過去の出演</h3></section>'+calendar+JS+'</section><section id="gallery"')
    assert re.search(r'<div class="village-explore">.*?</section>',h,re.S)[0]==old_scene
    css+=STYLE
    h,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda a:a[1]+css+a[2],h,count=1,flags=re.S);assert n==1
    hpath.write_text(h);cpath.write_text(css)
    assert all(digest(Path(p))==sha for p,sha in before.items() if p not in ('index.html','style.css'))
    m['v22_review']={'status':'review','base':BASE,'base_release_sha256':BASE_DIGEST,'unchanged_webp_count':86,'village_explore_unchanged':True,'event_count':len(EVENTS),'calendar_timezone':'Asia/Tokyo (explicit +09:00 offsets)','social_image':art,'event_source':'approved v21 event cards; no new dates or locations'}
    if approval is not None:
        assert digest(hpath)==approval['review_index_sha256']
        assert digest(cpath)==approval['review_css_sha256']
        assert digest(Path(ART))==approval['review_ogp_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        release_sums=''.join(f'{digest(p)}  {p}\n' for p in files+[Path(ART)]).encode()
        assert hashlib.sha256(release_sums).hexdigest()==approval['release_without_manifest_sha256']
        m['v22_review']['status']='approved'
        m['v22_review']['adoption']=approval
        print('V22_APPROVED_RELEASE_MATCH: exact 92 reviewed files; manifest approval metadata only')
    mpath.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('V22_REVIEW',json.dumps(m['v22_review']))
if __name__=='__main__':main()
