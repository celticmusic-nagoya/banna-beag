"""Isolated v25 experiment. Never alter the verified v24 release."""
import hashlib,json,re,shutil,statistics,sys
from pathlib import Path
BASE='613fcf2ff9b7c8b886f3c23e420c92e189d948a0'
DIGEST='17e146c660f699731d795cf7c2d4cdc7c5c7c93e3ff702717335f7f1426fe895'
ROOT=Path('v25-benchmark')
CSS='''
/* v25 EXPERIMENT ONLY: defer below-fold layout with remembered intrinsic size. */
#about,#session,#events,#join{content-visibility:auto}
#about{contain-intrinsic-block-size:auto 720px}
#session{contain-intrinsic-block-size:auto 720px}
#events{contain-intrinsic-block-size:auto 1000px}
#join{contain-intrinsic-block-size:auto 700px}
@media(max-width:700px){
 #about{contain-intrinsic-block-size:auto 650px}
 #session{contain-intrinsic-block-size:auto 920px}
 #events{contain-intrinsic-block-size:auto 1100px}
 #join{contain-intrinsic-block-size:auto 610px}
}
'''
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
    h,n=re.subn(r'(<style data-release-css>)(.*?)(</style>)',lambda a:a[1]+a[2]+CSS+a[3],h,count=1,flags=re.S);assert n==1
    p.write_text(h)
    p=exp/'style.css';p.write_text(p.read_text()+CSS)
    # The copy is intentionally not a releasable artifact: remove the copied
    # checksum and manifest so they cannot be mistaken for candidate evidence.
    (exp/'SHA256SUMS.txt').unlink();(exp/'layered-release-manifest.json').unlink()
    (ROOT/'provenance.json').write_text(json.dumps({'base':BASE,'approved_baseline_nonmanifest_sha256':DIGEST,'baseline_checksum_list_sha256':sha(checks),'baseline_index_sha256':sha((src/'index.html').read_bytes()),'experimental_index_sha256':sha((exp/'index.html').read_bytes()),'experiment':'below-fold CSS containment only; no script, asset, or content changes','intrinsic_block_sizes':'initial estimates, not measured or approved layout','release_unchanged':True},indent=2))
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
    eligible=(smoke['pass'] and exp['lcp_ms']<=baseline['lcp_ms']*.95 and exp['performance']>=baseline['performance'] and exp['tbt_ms']<=baseline['tbt_ms']+30 and all(r['cls']<=.02 and all(r[k]>=95 for k in keys[1:]) for r in rows if r['variant']=='experiment'))
    out={'method':'3 alternating paired cold Lighthouse runs on the same runner; not field data','samples':rows,'medians':medians,'delta_experiment_minus_baseline':delta,'visual_smoke_pass':smoke['pass'],'eligible_for_full_candidate_qa':eligible,'note':'No publication; full browser regression and explicit adoption required even if eligible.'}
    (ROOT/'comparison.json').write_text(json.dumps(out,indent=2));print('V25_COMPARISON',json.dumps(out))
    # Confirm actual release bytes are still identical.
    src=Path('release');checks=(src/'SHA256SUMS.txt').read_bytes()
    for line in checks.decode().splitlines():
        digest,name=line.split('  ',1);assert sha((src/name).read_bytes())==digest
    assert sha(checks)==json.loads((ROOT/'provenance.json').read_text())['baseline_checksum_list_sha256']
if __name__=='__main__':
    {'prepare':prepare,'summarize':summarize}[sys.argv[1]]()
