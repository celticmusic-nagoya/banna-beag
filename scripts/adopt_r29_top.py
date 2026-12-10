"""R29: exact approved top recurring Curragh notice."""
import json, os, sys
from pathlib import Path
from adopt_r27_seo import checks, sha, sums, manifest
from adopt_r28_monthly import adoption as adoption_r28, verify as verify_r28, INDEX_SHA as BASE_INDEX, MANIFEST_SHA as BASE_MANIFEST, SUMS_SHA as BASE_SUMS

RECORD_SHA='2d99d44c8847b6b474b48ce7c76d3b821db5fd0993532c237c7779629ee0f719'
INDEX_SHA='746df3bc4dc3ec74fd565525ac33656b142cccef2c7c1f9488b5103f06ccf614'
REVIEW_SUMS='42ee896840f2bad99a11a5dc2e73926c17e8024a447af69dcc0d5c87d1015728'
MANIFEST_SHA='321ffb96c17cc0a5b6effaba1ecb99b5e034e19fda6e3c6675c268bc949c0ef8'
SUMS_SHA='e6cf6eefba3509588b37c3daef65dea1a83210c867830743f3740f8c6739025b'
ANCHOR='</aside><div class="village-explore">'
NOTICE='<aside class="monthly-top" aria-label="カーラ定例セッション"><span class="eyebrow">定例セッション</span><span class="monthly-top-info"><strong>カーラ</strong><span class="monthly-top-schedule"><span id="curragh-top-date" hidden>12.09（水）・</span>毎月第2水曜日 19:00〜21:00</span></span><a href="#curragh-monthly" aria-label="カーラ定例セッションの詳細を見る">詳細を見る <span aria-hidden="true">→</span></a></aside>'
CSS='<style id="curragh-top-style">.village-intro .monthly-top{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:.35rem 1rem;margin:0 0 .85rem;padding:.4rem clamp(.8rem,2vw,1.35rem);border-radius:9px;background:#263e30;color:#f5f3e9}.monthly-top .eyebrow{color:#dce3c5}.monthly-top-info{display:flex;align-items:baseline;flex-wrap:wrap;gap:0 .7rem;min-width:0}.monthly-top-info strong{font-size:1rem;white-space:nowrap}.monthly-top-schedule{font-size:.88rem;line-height:1.45}.monthly-top [hidden]{display:none!important}.monthly-top a{display:inline-flex;align-items:center;gap:.35em;min-height:44px;font-size:.9rem;font-weight:600;white-space:nowrap;text-underline-offset:.22em}@media(max-width:700px){.village-intro .monthly-top{grid-template-columns:minmax(0,1fr) auto;gap:0 .8rem;padding-bottom:.65rem}.monthly-top-info{grid-column:1/-1;grid-row:2}.monthly-top a{grid-column:2;grid-row:1}}</style>'
OLD="function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00')}"
NEW="function update(){date.hidden=Date.now()>=Date.parse('2026-12-09T21:00:00+09:00');document.getElementById('curragh-top-date').hidden=date.hidden}"
def adoption():
    b=Path('scripts/r29_top_adoption.json').read_bytes()
    assert sha(b)==RECORD_SHA
    return json.loads(b)

def verify(r,record):
    d=checks(r)
    assert sha((r/'SHA256SUMS.txt').read_bytes())==SUMS_SHA
    assert d['index.html']==INDEX_SHA and d['layered-release-manifest.json']==MANIFEST_SHA
    m=json.loads((r/'layered-release-manifest.json').read_text())
    assert m.pop('r29_top_adoption')==record
    assert m['r28_monthly_adoption']==adoption_r28()
    assert sha(manifest(m))==BASE_MANIFEST
    d['layered-release-manifest.json']=BASE_MANIFEST
    assert sha(sums(d))==REVIEW_SUMS
    d['index.html']=BASE_INDEX
    assert sha(sums(d))==BASE_SUMS
    print('R29_EXACT_RELEASE: reviewed top notice; 104 other files and R28 lineage preserved')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF') in ('review/adopt-curragh-r29','review/gsc-verification-r30') and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main,'R29 unauthorized build context'
    record=adoption()
    r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:
        verify(r,record);return
    verify_r28(r,adoption_r28())
    old=checks(r);hp=r/'index.html';h=hp.read_text()
    assert h.count(ANCHOR)==h.count('</head>')==h.count(OLD)==1 and 'id="curragh-top-date"' not in h
    new=h.replace(ANCHOR,'</aside>'+NOTICE+'<div class="village-explore">').replace('</head>',CSS+'</head>').replace(OLD,NEW)
    assert new.replace(NOTICE,'',1).replace(CSS,'',1).replace(NEW,OLD,1)==h
    hb=new.encode();assert sha(hb)==INDEX_SHA
    mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text())
    assert 'r29_top_adoption' not in m
    d=dict(old);d['index.html']=INDEX_SHA
    assert sha(sums(d))==REVIEW_SUMS
    m['r29_top_adoption']=record;mb=manifest(m);assert sha(mb)==MANIFEST_SHA
    d['layered-release-manifest.json']=MANIFEST_SHA;sb=sums(d);assert sha(sb)==SUMS_SHA
    hp.write_bytes(hb);mp.write_bytes(mb);(r/'SHA256SUMS.txt').write_bytes(sb)
    assert {k for k,v in old.items() if sha((r/k).read_bytes())!=v}=={'index.html','layered-release-manifest.json'}
    verify(r,record)

if __name__=='__main__':main()
