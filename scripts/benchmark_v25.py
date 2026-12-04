"""Isolated v25 experiment. Never alter the verified v24 release."""
import hashlib,json,re,shutil,statistics,sys
from pathlib import Path
BASE='613fcf2ff9b7c8b886f3c23e420c92e189d948a0'
DIGEST='17e146c660f699731d795cf7c2d4cdc7c5c7c93e3ff702717335f7f1426fe895'
ROOT=Path('v25-benchmark')
from PIL import Image
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare():
    src=Path('release');checks=(src/'SHA256SUMS.txt').read_bytes()
    assert len(checks.splitlines())==93
    assert sha(b''.join(x for x in checks.splitlines(keepends=True) if not x.endswith(b'  layered-release-manifest.json\n')))==DIGEST
    for line in checks.decode().splitlines():
        digest,name=line.split('  ',1);assert sha((src/name).read_bytes())==digest
    assert json.loads((src/'layered-release-manifest.json').read_text())['v24_review']['status']=='approved'
    ROOT.mkdir(exist_ok=True)
    # An isolated copy for measurement; never mutate release/ nor its manifest.
    exp=ROOT/'experiment';shutil.copytree(src,exp)
    p=exp/'index.html';h=p.read_text()
    # Keep original assets byte-identical. Use a responsive derivative only
    # when the browser selects a lower pixel-density image.
    source=exp/'assets/hero-session-mobile.webp'
    small=exp/'assets/hero-session-mobile-v25-720.webp'
    with Image.open(source) as im:
        im.thumbnail((720,720),Image.Resampling.LANCZOS)
        im.save(small,format='WEBP',quality=82,method=6)
    assert small.stat().st_size<source.stat().st_size*.75
    old='<source media="(max-width:700px)" srcset="assets/hero-session-mobile.webp">'
    new='<source media="(max-width:700px)" srcset="assets/hero-session-mobile-v25-720.webp 720w, assets/hero-session-mobile.webp 1080w" sizes="calc(100vw - 36px)">'
    assert h.count(old)==1
    p.write_text(h.replace(old,new,1))
    assert sha((exp/'style.css').read_bytes())==sha((src/'style.css').read_bytes())
    assert sha(source.read_bytes())==sha((src/'assets/hero-session-mobile.webp').read_bytes())
    # The copy is intentionally not a releasable artifact: remove the copied
    # checksum and manifest so they cannot be mistaken for candidate evidence.
    (exp/'SHA256SUMS.txt').unlink();(exp/'layered-release-manifest.json').unlink()
    (ROOT/'provenance.json').write_text(json.dumps({'base':BASE,'approved_baseline_nonmanifest_sha256':DIGEST,'baseline_checksum_list_sha256':sha(checks),'baseline_index_sha256':sha((src/'index.html').read_bytes()),'experimental_index_sha256':sha((exp/'index.html').read_bytes()),'experiment':'responsive 720px derivative of the approved below-fold activity image; CSS and existing assets unchanged','derivative':{'path':str(small.relative_to(exp)),'bytes':small.stat().st_size,'sha256':sha(small.read_bytes()),'source_bytes':source.stat().st_size,'source_sha256':sha(source.read_bytes())},'release_unchanged':True},indent=2))
def summarize():
    keys=['performance','accessibility','best-practices','seo']
    rows=[]
    for i in range(1,4):
        for kind in ('baseline','experiment'):
            r=json.loads((ROOT/f'{kind}-{i}.json').read_text());a=r['audits']
            row={'pair':i,'variant':kind,**{k:r['categories'][k]['score']*100 for k in keys},'lcp_ms':a['largest-contentful-paint']['numericValue'],'tbt_ms':a['total-blocking-time']['numericValue'],'cls':a['cumulative-layout-shift']['numericValue'],'fcp_ms':a['first-contentful-paint']['numericValue'],'bytes':a['total-byte-weight']['numericValue']}
            work=a['mainthread-work-breakdown'].get('details',{}).get('items',[])
            row['style_layout_ms']=next((x['duration'] for x in work if x['group']=='styleLayout'),None)
            rows.append(row)
    metrics=['performance','lcp_ms','tbt_ms','cls','fcp_ms','bytes','style_layout_ms']
    medians={k:{m:statistics.median([r[m] for r in rows if r['variant']==k]) for m in metrics} for k in ('baseline','experiment')}
    delta={m:medians['experiment'][m]-medians['baseline'][m] for m in metrics}
    # This is a decision aid, not publication approval. Require meaningful LCP
    # improvement without sacrificing scores, CLS, or accessibility.
    smoke=json.loads((ROOT/'visual-smoke.json').read_text())
    baseline=medians['baseline'];exp=medians['experiment']
    eligible=(smoke['pass'] and (exp['lcp_ms']<=baseline['lcp_ms']*.95 or (exp['bytes']<=baseline['bytes']*.95 and exp['lcp_ms']<=baseline['lcp_ms']*1.02)) and exp['performance']>=baseline['performance'] and exp['tbt_ms']<=baseline['tbt_ms']+30 and all(r['cls']<=.02 and all(r[k]==100 for k in keys[1:]) for r in rows if r['variant']=='experiment'))
    out={'method':'3 alternating paired cold Lighthouse runs on the same runner; not field data','samples':rows,'medians':medians,'delta_experiment_minus_baseline':delta,'visual_smoke_pass':smoke['pass'],'eligible_for_full_candidate_qa':eligible,'note':'No publication; full browser regression and explicit adoption required even if eligible.'}
    (ROOT/'comparison.json').write_text(json.dumps(out,indent=2));print('V25_COMPARISON',json.dumps(out))
    # Confirm actual release bytes are still identical.
    src=Path('release');checks=(src/'SHA256SUMS.txt').read_bytes()
    for line in checks.decode().splitlines():
        digest,name=line.split('  ',1);assert sha((src/name).read_bytes())==digest
    assert sha(checks)==json.loads((ROOT/'provenance.json').read_text())['baseline_checksum_list_sha256']
if __name__=='__main__':
    {'prepare':prepare,'summarize':summarize}[sys.argv[1]]()
