"""R28: exact approved recurring Curragh session notice."""
import json, os, sys
from pathlib import Path
from adopt_r27_seo import checks, sha, sums, manifest, adoption as adoption_r27, verify as verify_r27, INDEX_SHA as BASE_INDEX, MANIFEST_SHA as BASE_MANIFEST, SUMS_SHA as BASE_SUMS

RECORD_SHA='4740825bb81145411a734a392b9b512b3f3813075d064c00b62b318a940386de'
INDEX_SHA='c212cd893a4340b6c718ae25cee4d3838ee8a772eebe296249378c938fb4b200'
REVIEW_SUMS='59c9e27bfaf2ca3c57308155c1a803881e264c9db187f22edb92cd05884fd179'
MANIFEST_SHA='4d298988ec92ae1c11c36b1d67054dea9a51d69c53bde3705b57c17a88960196'
SUMS_SHA='baf48e946a8825455aaa37ae0700052d23eb30e7111e0547b832027285ad02ff'
ANCHOR='<p id="event-empty" class="event-empty" hidden>'
CARD='''<article class="event monthly-session" id="curragh-monthly" aria-labelledby="curragh-monthly-title"><p class="eyebrow" lang="en">MONTHLY IRISH SESSION</p><h3 id="curragh-monthly-title">カーラ定例セッション</h3><p><strong>毎月第2水曜日 19:00〜21:00</strong></p><p id="curragh-confirmed-date" hidden>12月の開催日：<time datetime="2026-12-09T19:00:00+09:00">12月9日（水）</time></p><p><strong lang="en">THE CURRAGH IRISH PUB</strong>（名古屋・栄）<br>名古屋市中区錦3-15-4 ライオンビル錦館2F</p><p>楽器や経験を問わず、どなたでも歓迎です。お酒やお食事を楽しみながら、音楽を聴くだけの参加もどうぞ。</p><p>開催日程の変更は公式SNSでお知らせします。</p><div class="curragh-links"><a href="https://maps.app.goo.gl/1pcu7BqHrbAmijGT6?g_st=ac" target="_blank" rel="noopener noreferrer">Googleマップ ↗</a><a href="https://www.instagram.com/the_curragh_irishpub?knvt=Ym9pZWMyZ2p3ajEz" target="_blank" rel="noopener noreferrer">カーラ公式Instagram ↗</a></div></article><script>(function(){const date=document.getElementById('curragh-confirmed-date');function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00')}update();setInterval(update,15000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)update()});addEventListener('pageshow',update)})();</script>'''
CSS='''<style id="curragh-monthly-style">#events #curragh-monthly{margin-bottom:clamp(1.5rem,4vw,3rem)}#curragh-monthly [hidden]{display:none!important}#events #curragh-monthly h3{margin:.35rem 0 .8rem}#events #curragh-monthly p{margin:.6rem 0}#events #curragh-monthly time{display:inline}#curragh-monthly .curragh-links{display:flex;flex-wrap:wrap;gap:.65rem 1.2rem}#events #curragh-monthly .curragh-links a{display:inline-flex;align-items:center;min-height:44px;margin:0;text-underline-offset:4px;max-width:100%;overflow-wrap:anywhere}</style>'''
def adoption():
    b=Path('scripts/r28_monthly_adoption.json').read_bytes()
    assert sha(b)==RECORD_SHA
    return json.loads(b)

def verify(r,record):
    d=checks(r)
    assert sha((r/'SHA256SUMS.txt').read_bytes())==SUMS_SHA
    assert d['index.html']==INDEX_SHA and d['layered-release-manifest.json']==MANIFEST_SHA
    m=json.loads((r/'layered-release-manifest.json').read_text())
    assert m.pop('r28_monthly_adoption')==record
    assert m['r27_seo_adoption']==adoption_r27()
    assert sha(manifest(m))==BASE_MANIFEST
    d['layered-release-manifest.json']=BASE_MANIFEST
    assert sha(sums(d))==REVIEW_SUMS
    d['index.html']=BASE_INDEX
    assert sha(sums(d))==BASE_SUMS
    print('R28_EXACT_RELEASE: reviewed monthly notice; 104 other files and R27 lineage preserved')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF') in ('review/adopt-curragh-r28','review/adopt-curragh-r29','review/gsc-verification-r30') and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main,'R28 unauthorized build context'
    record=adoption()
    r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:
        verify(r,record);return
    verify_r27(r,adoption_r27())
    old=checks(r);hp=r/'index.html';h=hp.read_text()
    assert h.count(ANCHOR)==h.count('</head>')==1 and 'id="curragh-monthly"' not in h
    new=h.replace(ANCHOR,CARD+ANCHOR).replace('</head>',CSS+'</head>')
    assert new.replace(CARD,'',1).replace(CSS,'',1)==h
    hb=new.encode();assert sha(hb)==INDEX_SHA
    mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text())
    assert 'r28_monthly_adoption' not in m
    d=dict(old);d['index.html']=INDEX_SHA
    assert sha(sums(d))==REVIEW_SUMS
    m['r28_monthly_adoption']=record;mb=manifest(m);assert sha(mb)==MANIFEST_SHA
    d['layered-release-manifest.json']=MANIFEST_SHA;sb=sums(d);assert sha(sb)==SUMS_SHA
    hp.write_bytes(hb);mp.write_bytes(mb);(r/'SHA256SUMS.txt').write_bytes(sb)
    assert {k for k,v in old.items() if sha((r/k).read_bytes())!=v}=={'index.html','layered-release-manifest.json'}
    verify(r,record)

if __name__=='__main__':main()
