import hashlib,json,sys,zipfile
from pathlib import Path
BASE_SUMS='baf48e946a8825455aaa37ae0700052d23eb30e7111e0547b832027285ad02ff'
BASE_INDEX='c212cd893a4340b6c718ae25cee4d3838ee8a772eebe296249378c938fb4b200'
ANCHOR='</aside><div class="village-explore">'
NOTICE='<aside class="monthly-top" aria-label="カーラ定例セッション"><span class="eyebrow">定例セッション</span><span class="monthly-top-info"><strong>カーラ</strong><span class="monthly-top-schedule"><span id="curragh-top-date" hidden>12.09（水）・</span>毎月第2水曜日 19:00〜21:00</span></span><a href="#curragh-monthly" aria-label="カーラ定例セッションの詳細を見る">詳細を見る <span aria-hidden="true">→</span></a></aside>'
CSS='<style id="curragh-top-style">.village-intro .monthly-top{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:.35rem 1rem;margin:0 0 .85rem;padding:.4rem clamp(.8rem,2vw,1.35rem);border-radius:9px;background:#263e30;color:#f5f3e9}.monthly-top .eyebrow{color:#dce3c5}.monthly-top-info{display:flex;align-items:baseline;flex-wrap:wrap;gap:0 .7rem;min-width:0}.monthly-top-info strong{font-size:1rem;white-space:nowrap}.monthly-top-schedule{font-size:.88rem;line-height:1.45}.monthly-top [hidden]{display:none!important}.monthly-top a{display:inline-flex;align-items:center;gap:.35em;min-height:44px;font-size:.9rem;font-weight:600;white-space:nowrap;text-underline-offset:.22em}@media(max-width:700px){.village-intro .monthly-top{grid-template-columns:minmax(0,1fr) auto;gap:0 .8rem;padding-bottom:.65rem}.monthly-top-info{grid-column:1/-1;grid-row:2}.monthly-top a{grid-column:2;grid-row:1}}</style>'
OLD="function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00')}"
NEW="function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00');document.getElementById('curragh-top-date').hidden=date.hidden}"
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    source,target=map(Path,sys.argv[1:3]);assert not target.exists()
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        raw=z.read('SHA256SUMS.txt');assert sha(raw)==BASE_SUMS
        checks=dict((n,d) for d,n in (l.split('  ',1) for l in raw.decode().splitlines()))
        assert len(checks)==106 and set(z.namelist())==set(checks)|{'SHA256SUMS.txt'}
        data={n:z.read(n) for n in checks};assert all(sha(data[n])==d for n,d in checks.items());assert sha(data['index.html'])==BASE_INDEX
    h=data['index.html'].decode();assert h.count(ANCHOR)==h.count('</head>')==h.count(OLD)==1 and 'id="curragh-top-date"' not in h
    new=h.replace(ANCHOR,'</aside>'+NOTICE+'<div class="village-explore">').replace('</head>',CSS+'</head>').replace(OLD,NEW)
    assert new.replace(NOTICE,'',1).replace(CSS,'',1).replace(NEW,OLD,1)==h
    data['index.html']=new.encode();target.mkdir(parents=True)
    for n,b in data.items():
        p=target/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    updated=''.join(f'{sha(data[n])}  {n}\n' for n in checks).encode();(target/'SHA256SUMS.txt').write_bytes(updated)
    print(json.dumps({'status':'review-only','baseline':BASE_SUMS,'index':sha(data['index.html']),'sums':sha(updated),'unchanged':105,'publish':False}))
if __name__=='__main__':main()
