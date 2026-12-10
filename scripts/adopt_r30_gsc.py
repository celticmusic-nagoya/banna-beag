"""R30 GSC: add one exact owner-supplied file; keep all R29 content unchanged."""
import os, sys
from pathlib import Path
from adopt_r27_seo import sha, sums
from adopt_r29_top import adoption as adoption_r29, verify as verify_r29, INDEX_SHA, MANIFEST_SHA, SUMS_SHA as BASE_SUMS

NAME = 'google11aaecb3243f66ec.html'
FILE_SHA = '48060fdbbf80cc8805c67284be490842d7fa17e86829ff02d689aeaf48d84c2b'
SUMS_SHA = 'cb463bedf7ee166961d0a80fb3e4cfab8ce7c1c275dea446214b30b62f075e4c'
EXPECTED = b'google-site-verification: google11aaecb3243f66ec.html'

def verify(r):
    raw = (r/'SHA256SUMS.txt').read_bytes()
    assert sha(raw)==SUMS_SHA
    lines=raw.decode().splitlines()
    d={n:h for h,n in (line.split('  ',1) for line in lines)}
    assert len(d)==len(lines)==107
    assert {str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()}==set(d)|{'SHA256SUMS.txt'}
    assert all(sha((r/n).read_bytes())==h for n,h in d.items())
    assert d.pop(NAME)==FILE_SHA and (r/NAME).read_bytes()==EXPECTED
    assert d['index.html']==INDEX_SHA and d['layered-release-manifest.json']==MANIFEST_SHA
    assert sha(sums(d))==BASE_SUMS
    print('R30_GSC_EXACT_RELEASE: 107 hashes PASS; all 106 R29 files preserved; exact verification bytes')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF')=='review/gsc-verification-r30' and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main,'R30 unauthorized build context'
    r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:
        verify(r);return
    verify_r29(r,adoption_r29())
    source=Path('review-inputs')/NAME
    data=source.read_bytes()
    assert data==EXPECTED and sha(data)==FILE_SHA and not (r/NAME).exists()
    d={n:h for h,n in (l.split('  ',1) for l in (r/'SHA256SUMS.txt').read_text().splitlines())}
    assert len(d)==106 and NAME not in d
    d[NAME]=FILE_SHA
    updated=sums(d)
    assert sha(updated)==SUMS_SHA
    (r/NAME).write_bytes(data)
    (r/'SHA256SUMS.txt').write_bytes(updated)
    verify(r)

if __name__=='__main__':main()
