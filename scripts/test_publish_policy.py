"""Exercise actual deploy workflow shell policy without using credentials or deploying."""
import json, os, re, subprocess, tempfile
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
w=yaml.load((ROOT/'.github/workflows/publish-pages.yml').read_text(),Loader=yaml.BaseLoader)
assert w['on']['workflow_run']=={'workflows':['Browser QA'],'branches':['main'],'types':['completed']}
assert w['permissions']=={'contents':'read','actions':'read','pages':'write','id-token':'write'}
job=w['jobs']['deploy'];steps=job['steps']
assert 'github.event.workflow_run.event == \'push\'' in job['if']
assert 'github.event.workflow_run.conclusion == \'success\'' in job['if']
assert "inputs.confirm == 'PUBLISH'" in job['if']
for step in steps:
    if 'run' in step:
        subprocess.run(['bash','-n'],input=step['run'],text=True,check=True)
gate=next(s['run'] for s in steps if s.get('name')=='Validate QA provenance')
stale=next(s['run'] for s in steps if s.get('name')=='Reject stale release immediately before deployment')
quality=next(s['run'] for s in steps if s.get('name')=='Enforce quality thresholds')
assert next(i for i,s in enumerate(steps) if s.get('name')=='Reject stale release immediately before deployment')+1==next(i for i,s in enumerate(steps) if s.get('uses')=='actions/deploy-pages@v4')
assert all(s['with']['run-id']=='${{ env.QA_RUN_ID }}' for s in steps if s.get('uses')=='actions/download-artifact@v4')
assert not any(s.get('uses','').startswith('actions/checkout') for s in steps)
sha='a'*40;repo='celticmusic-nagoya/banna-beag'
good={'head_sha':sha,'head_branch':'main','head_repository':{'full_name':repo},'name':'Browser QA','workflow_id':428541566,'event':'push','status':'completed','conclusion':'success'}
with tempfile.TemporaryDirectory() as d:
    p=Path(d);bin_dir=p/'bin';bin_dir.mkdir()
    gh=bin_dir/'gh';gh.write_text('#!/bin/bash\ncase "$2" in */git/ref/heads/main) printf "%s\\n" "$MOCK_MAIN";; */actions/runs/*) printf "%s\\n" "$MOCK_RUN";; *) exit 2;; esac\n');gh.chmod(0o755)
    env=dict(os.environ,PATH=str(bin_dir)+':'+os.environ['PATH'],QA_RUN_ID='123',QA_SHA=sha,GITHUB_SHA=sha,GITHUB_REPOSITORY=repo,MOCK_MAIN=sha,MOCK_RUN=json.dumps(good))
    def run(script,expected,**changes):
        r=subprocess.run(['bash','-c',script],env=dict(env,**changes),cwd=p,capture_output=True,text=True)
        assert (r.returncode==0)==expected,(changes,r.returncode,r.stdout,r.stderr)
    run(gate,True)
    run(gate,True,MOCK_RUN=json.dumps(dict(good,event='workflow_dispatch')))
    for bad in [dict(head_sha='b'*40),dict(head_branch='feature'),dict(head_repository={'full_name':'other/repo'}),dict(workflow_id=1),dict(event='pull_request'),dict(status='in_progress'),dict(conclusion='failure')]:
        run(gate,False,MOCK_RUN=json.dumps(dict(good,**bad)))
    run(gate,False,MOCK_MAIN='b'*40)
    run(gate,False,GITHUB_SHA='b'*40)
    run(gate,False,QA_RUN_ID='not-a-number')
    run(stale,True);run(stale,False,MOCK_MAIN='b'*40)
    import hashlib
    (p/'release').mkdir();(p/'lighthouse').mkdir()
    sums=p/'release/SHA256SUMS.txt';sums.write_text('fixture')
    def fixture(scores=(75,96,96),bad_access=False,wrong_digest=False):
        samples=[{'sample':i,'scores':{'performance':v,'accessibility':94 if bad_access and i==1 else 100,'best-practices':100,'seo':100}} for i,v in enumerate(scores,1)]
        med=sorted(samples,key=lambda x:(x['scores']['performance'],x['sample']))[1]
        (p/'lighthouse/samples.json').write_text(json.dumps({'release_manifest_sha256':'wrong' if wrong_digest else hashlib.sha256(sums.read_bytes()).hexdigest(),'samples':samples,'representative_sample':med['sample']}))
        (p/'lighthouse/mobile.json').write_text(json.dumps({'categories':{k:{'score':v/100} for k,v in med['scores'].items()}}))
    fixture();run(quality,True)
    fixture(scores=(80,85,96));run(quality,False)
    fixture(bad_access=True);run(quality,False)
    fixture(wrong_digest=True);run(quality,False)
print('PUBLISH_POLICY_PASS: trusted QA, stale/rejected runs, median thresholds, artifact binding; no deployment')
