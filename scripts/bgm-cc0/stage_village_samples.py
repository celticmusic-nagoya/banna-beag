"""Acquire exact CC0 recordings, validate identity and decode; no production binding."""
from pathlib import Path
import hashlib,json,sys,urllib.request,urllib.parse,subprocess,concurrent.futures
import numpy as np
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
rev='c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'
root='https://raw.githubusercontent.com/sgossner/VCSL/'+rev+'/'
pins=json.loads(Path(__file__).with_name('village_sample_pins.json').read_text())
def fetch(p,h,n):
 with urllib.request.urlopen(root+urllib.parse.quote(p),timeout=60) as f:b=f.read(n+1)
 assert len(b)==n and hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==h,p
 return b
lic=fetch('LICENSE','0e259d42c996742e9e3cba14c677129b2c1b6311',7048)
readme=fetch('README.md','655eaa2be2a415dfa526bf6e7729aa40590ac0e8',4365)
assert b'CC0' in lic and b'CC0' in readme
(out/'LICENSE').write_bytes(lic);(out/'README.md').write_bytes(readme)
def stage(p):
 b=fetch(p['path'],p['blob'],p['bytes'])
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i','pipe:0','-ac','1','-ar','48000','-f','f32le','pipe:1'],input=b)
 x=np.frombuffer(raw,dtype='<f4')
 assert np.isfinite(x).all() and len(x)>2400 and np.max(np.abs(x))>.0001
 dest=out/Path(p['path']).name;dest.write_bytes(b)
 return dict(**p,sha256=hashlib.sha256(b).hexdigest(),frames=len(x),peak=float(np.max(abs(x))),rms=float(np.sqrt(np.mean(x*x))))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e:result=list(e.map(stage,pins))
report={'source':root,'license':'CC0-1.0','license_sha256':hashlib.sha256(lic).hexdigest(),'scope':'VCSL Folk Harp and individual claps only; original sample bytes','sources':result,'limits':'pitch mapping, exact instrument attribution, listening and arrangement integration pending'}
(out/'qualification.json').write_text(json.dumps(report,indent=2))
print('CC0_SOURCE_DECODE_PASS',len(result),sum(x['bytes'] for x in result))
