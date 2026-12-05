"""Read-only v26 diagnostic: exact v25 vs isolated static-script control.
The control is NOT a functional site or a release candidate.
"""
import hashlib,json,re,shutil,statistics,sys
from pathlib import Path
ROOT=Path('v26-diagnostics')
BASE='6aa092814a87c2aaf4dd1b3f6760b815ce59155f'
DIGEST='5584c4e3bcc0ba010b593b2f24a6deee50bf2fba72a8b46ff15028fd869f61ab'
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
    r=Path('release');s=(r/'SHA256SUMS.txt').read_bytes()
    assert len(s.splitlines())==94
    assert sha(b''.join(x for x in s.splitlines(keepends=True) if not x.endswith(b'  layered-release-manifest.json\n')))==DIGEST
    for l in s.decode().splitlines():
        digest,name=l.split('  ',1);assert sha((r/name).read_bytes())==digest
    assert json.loads((r/'layered-release-manifest.json').read_text())['v25_review']['status']=='approved'
    return sha(s)
def prepare():
    sums=verify();ROOT.mkdir(exist_ok=True)
    target=ROOT/'control';shutil.copytree('release',target)
    p=target/'index.html';h=p.read_text()
    # Only executable script tags; keep JSON-LD and event JSON as inert data.
    pattern=r'<script\b(?![^>]*\btype\s*=)[^>]*>.*?</script\s*>'
    matches=re.findall(pattern,h,flags=re.S|re.I)
    assert len(matches)==7,len(matches)
    static=re.sub(pattern,'',h,flags=re.S|re.I)
    p.write_text(static)
    # Do not include release manifests in the experimental control.
    (target/'SHA256SUMS.txt').unlink();(target/'layered-release-manifest.json').unlink()
    (ROOT/'provenance.json').write_text(json.dumps({'main':BASE,'checksum_list_sha256':sums,'release_nonmanifest_sha256':DIGEST,'removed_executable_scripts':len(matches),'control_html_sha256':sha(p.read_bytes()),'purpose':'diagnostic only; interaction and dynamic content not equivalent','control_assets_unchanged':True},indent=2))
def report(path):
    j=json.loads(path.read_text());a=j['audits']
    phases={}
    for table in a.get('largest-contentful-paint-element',{}).get('details',{}).get('items',[]):
        for x in table.get('items',[]):
            if 'phase' in x:phases[x['phase']]=x['timing']
    return {'file':path.name,'benchmark_index':j.get('environment',{}).get('benchmarkIndex'),'performance':j['categories']['performance']['score']*100,'lcp_ms':a['largest-contentful-paint']['numericValue'],'tbt_ms':a['total-blocking-time']['numericValue'],'fcp_ms':a['first-contentful-paint']['numericValue'],'bytes':a['total-byte-weight']['numericValue'],'mainthread_ms':a['mainthread-work-breakdown']['numericValue'],'work':{x['group']:x['duration'] for x in a['mainthread-work-breakdown']['details']['items']},'long_tasks':a.get('long-tasks',{}).get('details',{}).get('items',[]),'lcp_phases':phases}
def summarize():
    official=[report(Path('lighthouse')/f'sample-{i}.json') for i in range(1,4)]
    rows=[]
    for i in (1,2):
        for kind in ('baseline','control'):
            rows.append({'pair':i,'variant':kind,**report(ROOT/f'{kind}-{i}.json')})
    keys=['benchmark_index','performance','lcp_ms','tbt_ms','mainthread_ms']
    med={k:{m:statistics.median([x[m] for x in rows if x['variant']==k]) for m in keys} for k in ('baseline','control')}
    trace_files=sorted(Path('lighthouse').glob('*.trace.json'))+sorted(ROOT.glob('*.trace.json'))
    # Require actual trace files for all seven invocations.
    assert len(trace_files)>=7,[str(x) for x in trace_files]
    traces=[]
    for p in trace_files:
        j=json.loads(p.read_text());events=j.get('traceEvents',[]) if isinstance(j,dict) else j
        assert events
        threads={(e.get('pid'),e.get('tid')) for e in events if e.get('name')=='thread_name' and e.get('args',{}).get('name')=='CrRendererMain'}
        # Report complete-event durations by type/thread; durations can nest
        # and are NOT summed into total main-thread time.
        by={}
        for e in events:
            if e.get('ph')!='X' or (e.get('pid'),e.get('tid')) not in threads or e.get('dur',0)<5000:continue
            key=(e['pid'],e['tid'],e.get('name',''))
            z=by.setdefault(key,[0,0,0]);z[0]+=1;z[1]+=e['dur'];z[2]=max(z[2],e['dur'])
        top=[{'pid':k[0],'tid':k[1],'event':k[2],'count':v[0],'inclusive_ms':v[1]/1000,'max_ms':v[2]/1000} for k,v in sorted(by.items(),key=lambda kv:kv[1][1],reverse=True)[:20]]
        traces.append({'file':str(p),'sha256':sha(p.read_bytes()),'event_count':len(events),'renderer_main_threads':len(threads),'top_inclusive_events':top})
    result={'official':official,'paired':rows,'medians':med,'traces':traces,'limitations':'Two diagnostic pairs after official audits, not a release comparison. Static control removes functionality; renderer events may nest, and runner load is not randomized independently. No causal claim from benchmark index alone.'}
    (ROOT/'summary.json').write_text(json.dumps(result,indent=2));print('V26_DIAGNOSTIC',json.dumps({'official':official,'paired':rows,'medians':med,'trace_count':len(traces)}))
    assert verify()==json.loads((ROOT/'provenance.json').read_text())['checksum_list_sha256']
if __name__=='__main__':{'prepare':prepare,'summarize':summarize}[sys.argv[1]]()
