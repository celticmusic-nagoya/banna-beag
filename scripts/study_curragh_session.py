"""Review-only recurring Curragh session card on approved R26."""
from pathlib import Path
import hashlib,json,sys
r=Path(sys.argv[1]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s=r/'SHA256SUMS.txt';assert sha(s)=='57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c'
old={n:d for d,n in (l.split('  ',1) for l in s.read_text().splitlines())}
assert len(old)==106 and all(sha(r/n)==d for n,d in old.items())
assert {str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()}==set(old)|{'SHA256SUMS.txt'}
p=r/'index.html';html=p.read_text()
def insert(anchor,value):
 global html
 assert html.count(anchor)==1,anchor
 html=html.replace(anchor,value+anchor,1)
css='''<style id="curragh-session-r01-css">
.curragh-session{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.65rem 1.5rem;align-items:center;margin:1rem 0;padding:clamp(1rem,3vw,1.6rem);border:1px solid #b8bc9e;border-radius:12px;background:#f6f1e5;color:#263e30}
.curragh-session h3{margin:.2rem 0}.curragh-session p{margin:.35rem 0;overflow-wrap:anywhere}.curragh-session .eyebrow{font-size:.75rem}.curragh-session time{font-weight:700;color:#263e30;font-size:clamp(1.1rem,3vw,1.5rem)}
.curragh-session .curragh-next{margin:.3rem 0}.curragh-session a{display:inline-flex;align-items:center;min-height:44px;color:#34553b;text-decoration:underline;text-underline-offset:3px}
.curragh-session .curragh-note{font-size:.82rem;color:#4f624c}.curragh-session .curragh-details{min-width:0}
@media(max-width:760px){.curragh-session{grid-template-columns:1fr;gap:.4rem}}
</style>'''
card='''<article id="curragh-session" class="curragh-session" aria-labelledby="curragh-session-title"><div class="curragh-details"><p class="eyebrow" lang="en">MONTHLY IRISH SESSION</p><h3 id="curragh-session-title">カーラ定例セッション</h3><p class="curragh-next"><span data-curragh-state>次回</span> <time id="curragh-next-date" datetime="2026-12-09T19:00:00+09:00">12月9日（水）19:00〜21:00</time></p><p>毎月第2水曜日 19:00〜21:00<br>THE CURRAGH IRISHPUB（名古屋・栄）</p><p>楽器を持っての参加も、聴くだけの参加も歓迎です。</p><p class="curragh-note">開催日程の変更は公式SNSでお知らせします。</p></div><div><a href="https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac" target="_blank" rel="noopener noreferrer">Googleマップで場所を確認 ↗</a><br><a href="https://www.instagram.com/the_curragh_irishpub/" target="_blank" rel="noopener noreferrer">カーラ公式Instagram ↗</a><br><a href="https://www.instagram.com/nagoya_irish/" target="_blank" rel="noopener noreferrer">Banna Beagの開催案内 ↗</a></div></article>'''
insert('</head>',css)
insert('<figure class="session-visual">',card)
# Keep existing event count and lifecycle independent. Compute second Wednesday using JST calendar, no host-timezone assumptions.
js='''<script id="curragh-session-r01-controller">(()=>{
const t=document.getElementById('curragh-next-date'),s=document.querySelector('[data-curragh-state]');
const H=3600000;
function occurrence(y,m){
 const first=new Date(Date.UTC(y,m,1));
 const d=8+(3-first.getUTCDay()+7)%7;
 return {y:first.getUTCFullYear(),m:first.getUTCMonth()+1,d,start:Date.UTC(y,m,d,10),end:Date.UTC(y,m,d,12)};
}
function refresh(){
 const now=Date.now(),j=new Date(now+9*H);
 let x=occurrence(j.getUTCFullYear(),j.getUTCMonth());
 if(now>=x.end)x=occurrence(j.getUTCFullYear(),j.getUTCMonth()+1);
 const initial=x.y===2026&&x.m===12&&x.d===9;
 const active=now>=x.start&&now<x.end;
 s.textContent=active?'開催中':initial?'次回':'次回予定';
 const year=x.y!==j.getUTCFullYear()?x.y+'年':'';
 t.textContent=year+x.m+'月'+x.d+'日（水）19:00〜21:00';
 t.dateTime=x.y+'-'+String(x.m).padStart(2,'0')+'-'+String(x.d).padStart(2,'0')+'T19:00:00+09:00';
}
refresh();setInterval(refresh,30000);
addEventListener('pageshow',refresh);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
})();</script>'''
insert('</body>',js);p.write_text(html)
mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text());m['curragh_session_r01_review']={'status':'review-only-not-approved','base_main':'607cda4cd32750750c46f313dabe07647a77089f','confirmed_start':'2026-12-09T19:00:00+09:00','confirmed_end':'2026-12-09T21:00:00+09:00','recurrence':'second Wednesday 19:00–21:00 Asia/Tokyo; later occurrences are planned, not individually confirmed','venue':'THE CURRAGH IRISHPUB（名古屋・栄）','source':'director instruction 2026-12-07 JST','venue_instagram':'https://www.instagram.com/the_curragh_irishpub/','venue_map':'https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac','venue_links_source':'director supplied URLs; legacy website excluded because its address is outdated'};mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
assert {n for n,d in old.items() if sha(r/n)!=d}=={'index.html','layered-release-manifest.json'}
s.write_text(''.join(f'{sha(r/n)}  {n}\n' for n in sorted(old)))
print('SESSION_R01',sha(p),sha(mp),sha(s))
