"""Read-only v26 diagnostic: exact v25+R04 vs isolated static-script control.
The control is NOT a functional site or a release candidate.
"""
import hashlib,json,re,shutil,statistics,sys
from pathlib import Path
ROOT=Path('v26-diagnostics')
BASE='213d5dd31b4677c5d4cb16110a9933c5878b2ec2'
DIGEST='235a96c066354e62c75135e80ceec69ce71352d1788586cebc489a6aac9654f3'
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
    r=Path('release');s=(r/'SHA256SUMS.txt').read_bytes()
    assert len(s.splitlines())==101
    assert sha(b''.join(x for x in s.splitlines(keepends=True) if not x.endswith(b'  layered-release-manifest.json\n')))==DIGEST
    for l in s.decode().splitlines():
        digest,name=l.split('  ',1);assert sha((r/name).read_bytes())==digest
    m=json.loads((r/'layered-release-manifest.json').read_text())
    assert m['v25_review']['status']=='approved'
    a=json.loads(Path('scripts/r04_feet_adoption.json').read_text())
    assert m['r04_feet_review']['status']=='approved' and m['r04_feet_review']['adoption']==a
    assert a['release_without_manifest_sha256']==DIGEST
    assert len(a['new_files'])==7
    for name,digest in a['new_files'].items():assert sha((r/name).read_bytes())==digest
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
        tasks=sorted((e for e in events if e.get('ph')=='X' and e.get('name')=='RunTask' and (e.get('pid'),e.get('tid')) in threads),key=lambda e:e.get('dur',0),reverse=True)[:5]
        task_details=[]
        for t in tasks:
            end=t['ts']+t.get('dur',0)
            children=sorted((e for e in events if e is not t and e.get('ph')=='X' and (e.get('pid'),e.get('tid'))==(t['pid'],t['tid']) and e.get('ts',-1)>=t['ts'] and e.get('ts',-1)+e.get('dur',0)<=end and e.get('dur',0)>=3000),key=lambda e:e['dur'],reverse=True)[:12]
            task_details.append({'pid':t['pid'],'tid':t['tid'],'raw_ms':t['dur']/1000,'children':[{'event':e['name'],'raw_inclusive_ms':e['dur']/1000,'source':e.get('args',{}).get('data',{}) .get('url'),'line':e.get('args',{}).get('data',{}).get('lineNumber')} for e in children]})
        traces.append({'file':str(p),'sha256':sha(p.read_bytes()),'event_count':len(events),'renderer_main_threads':len(threads),'top_inclusive_events':top,'longest_renderer_tasks':task_details})
    result={'official':official,'paired':rows,'medians':med,'traces':traces,'limitations':'Two diagnostic pairs after official audits, not a release comparison. Static control removes functionality; renderer events may nest, and runner load is not randomized independently. No causal claim from benchmark index alone.'}
    (ROOT/'summary.json').write_text(json.dumps(result,indent=2));print('V26_DIAGNOSTIC',json.dumps({'official':official,'paired':rows,'medians':med,'trace_count':len(traces)}))
    assert verify()==json.loads((ROOT/'provenance.json').read_text())['checksum_list_sha256']
if __name__=='__main__':{'prepare':prepare,'summarize':summarize}[sys.argv[1]]()
