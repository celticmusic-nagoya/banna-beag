"""R28 monthly session review: preserve exact R27, no release adoption."""
import hashlib, json, sys, zipfile
from pathlib import Path

BASE_SUMS='5d593036b2eaaeab6d2926f573df0eecc28f6f7d612dbf3b22ec199be301022e'
BASE_INDEX='80b4205232497b4998b9a5869c11a2ddb4859aa9852a83ea5ec08583b626bf1d'
ANCHOR='<p id="event-empty" class="event-empty" hidden>'
CARD='''<article class="event monthly-session" id="curragh-monthly" aria-labelledby="curragh-monthly-title"><p class="eyebrow" lang="en">MONTHLY IRISH SESSION</p><h3 id="curragh-monthly-title">カーラ定例セッション</h3><p><strong>毎月第2水曜日 19:00〜21:00</strong></p><p id="curragh-confirmed-date" hidden>12月の開催日：<time datetime="2026-12-09T19:00:00+09:00">12月9日（水）</time></p><p><strong lang="en">THE CURRAGH IRISH PUB</strong>（名古屋・栄）<br>名古屋市中区錦3-15-4 ライオンビル錦館2F</p><p>楽器や経験を問わず、どなたでも歓迎です。お酒やお食事を楽しみながら、音楽を聴くだけの参加もどうぞ。</p><p>開催日程の変更は公式SNSでお知らせします。</p><div class="curragh-links"><a href="https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac" target="_blank" rel="noopener noreferrer">Googleマップ ↗</a><a href="https://www.instagram.com/the_curragh_irishpub?knvt=Ym9pZWMyZ2p3ajEz" target="_blank" rel="noopener noreferrer">カーラ公式Instagram ↗</a></div></article><script>(function(){const date=document.getElementById('curragh-confirmed-date');function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00')}update();setInterval(update,15000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)update()});addEventListener('pageshow',update)})();</script>'''
CSS='''<style id="curragh-monthly-style">#events #curragh-monthly{margin-bottom:clamp(1.5rem,4vw,3rem)}#curragh-monthly [hidden]{display:none!important}#events #curragh-monthly h3{margin:.35rem 0 .8rem}#events #curragh-monthly p{margin:.6rem 0}#events #curragh-monthly time{display:inline}#curragh-monthly .curragh-links{display:flex;flex-wrap:wrap;gap:.65rem 1.2rem}#events #curragh-monthly .curragh-links a{display:inline-flex;align-items:center;min-height:44px;margin:0;text-underline-offset:4px;max-width:100%;overflow-wrap:anywhere}</style>'''
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    source,target=map(Path,sys.argv[1:3]);assert not target.exists()
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        sums=z.read('SHA256SUMS.txt');assert sha(sums)==BASE_SUMS
        checks=dict((n,d) for d,n in (l.split('  ',1) for l in sums.decode().splitlines()))
        assert len(checks)==106 and set(z.namelist())==set(checks)|{'SHA256SUMS.txt'}
        data={n:z.read(n) for n in checks};assert all(sha(data[n])==d for n,d in checks.items());assert sha(data['index.html'])==BASE_INDEX
    h=data['index.html'].decode();assert h.count(ANCHOR)==h.count('</head>')==1 and 'id="curragh-monthly"' not in h
    new=h.replace(ANCHOR,CARD+ANCHOR).replace('</head>',CSS+'</head>')
    assert new.replace(CARD,'',1).replace(CSS,'',1)==h
    data['index.html']=new.encode();target.mkdir(parents=True)
    for n,b in data.items():
        p=target/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    updated=''.join(f'{sha(data[n])}  {n}\n' for n in checks).encode();(target/'SHA256SUMS.txt').write_bytes(updated)
    print(json.dumps({'status':'review-only','baseline':BASE_SUMS,'index':sha(data['index.html']),'sums':sha(updated),'unchanged':105,'publish':False},ensure_ascii=False))
if __name__=='__main__':main()
