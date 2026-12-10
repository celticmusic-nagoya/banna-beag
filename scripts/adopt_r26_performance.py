"""Apply only the director-approved R26 CSS delta to the verified R25 release."""
from pathlib import Path
import json, os, sys
from review_dancer_r25 import checks, sha, validate as validate_r25, adoption as adoption_r25

RECORD_SHA = 'fe2323991e0e8c886a775fe8e9f312bd0c8e6b1338167ce86c10ee3e69cee863'
INDEX_SHA = '4e4d4e473526d1066c7515d9c3a2088935417ffb20cf8488471ffea43863592c'
MANIFEST_SHA = '977ee49ecddd0391e36df2732286b6f1b3ea6d4ad2ad01b0151d00c3b64d9ef3'
SUMS_SHA = '57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c'
CSS = '\n<style id="r26-deferred-layout">@media(max-width:760px){#about{content-visibility:auto;contain-intrinsic-size:auto 490px}#session{content-visibility:auto;contain-intrinsic-size:auto 620px}#events{content-visibility:auto;contain-intrinsic-size:auto 1250px}#join{content-visibility:auto;contain-intrinsic-size:auto 630px}}</style>\n'

def adoption():
    p=Path('scripts/r26_performance_adoption.json')
    assert sha(p)==RECORD_SHA, 'R26 adoption record mismatch'
    return json.loads(p.read_text())

def verify(r, record):
    assert sha(r/'SHA256SUMS.txt')==SUMS_SHA
    d=checks(r);assert len(d)==106
    assert d['index.html']==INDEX_SHA and d['layered-release-manifest.json']==MANIFEST_SHA
    m=json.loads((r/'layered-release-manifest.json').read_text())
    assert m['r26_performance_adoption']==record
    assert m['dancer_r25_review']['status']=='approved' and m['dancer_r25_review']['adoption']==adoption_r25()
    print('R26_EXACT_APPROVED_RELEASE: 106 checksums; original R25 assets and approval preserved')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF') in ('review/dancer-r25','review/bb-seo-r27','review/adopt-curragh-r28','review/adopt-curragh-r29','review/gsc-verification-r30') and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main, 'R26 unauthorized build context'
    record=adoption();r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:
        verify(r,record);return
    validate_r25(r,approved=True)
    old=checks(r);hp=r/'index.html';h=hp.read_text()
    assert len(CSS.encode())==record['css_bytes']==330 and h.count('</head>')==1 and 'id="r26-deferred-layout"' not in h
    hp.write_text(h.replace('</head>',CSS+'</head>',1));assert sha(hp)==INDEX_SHA
    mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text());assert 'r26_performance_adoption' not in m
    m['r26_performance_adoption']=record;mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    assert {n for n,d in old.items() if sha(r/n)!=d}=={'index.html','layered-release-manifest.json'}
    old['index.html']=sha(hp);old['layered-release-manifest.json']=sha(mp)
    (r/'SHA256SUMS.txt').write_text(''.join(f'{old[n]}  {n}\n' for n in sorted(old)))
    verify(r,record)
if __name__=='__main__':main()
