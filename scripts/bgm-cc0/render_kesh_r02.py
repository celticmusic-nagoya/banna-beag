"""Add CC0 frame drum to exact Kesh R01; preserve original melody and recordings."""
import hashlib,json,sys,wave,urllib.request,urllib.parse,subprocess
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
R=48000
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((root/'report.json').read_text())
for n,a in rec['files'].items():assert sha(root/n)==a['sha256']
assert sha(root/'kesh-jig.wav')=='734a3b88b61885cd75bf3d7f9264fa15e0876c0cef3764e0f741d210b2212b36'
def read(p):
 with wave.open(str(p),'rb') as w:
  assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(2,2,R)
  return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float).reshape(-1,2)/32768
x=read(root/'kesh-jig.wav');N=len(x)
REV='c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'
URL='https://raw.githubusercontent.com/sgossner/VCSL/'+REV+'/'
BASE='Membranophones/Struck Membranophones/Frame Drum/'
PINS={'open':('HDrumL_Hit_v2_rr1_Sum.wav','d1178f9bc9be4abd7d3e3b02916b232dafc8d470',659856),'muted':('HDrumL_HitMuted_v2_rr1_Sum.wav','401c1638c3e7bf730a275575c64cc1e0658a3e17',305388),'hand':('HDrumL_Hand_rr1_Sum.wav','74752d50a1f86b25cc9a7f5c06c7d2420b27cfe7',205484)}
def get(path,h,n):
 with urllib.request.urlopen(URL+urllib.parse.quote(path),timeout=40) as f:b=f.read(n+1)
 assert len(b)==n and hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==h,path
 return b
license=get('LICENSE','0e259d42c996742e9e3cba14c677129b2c1b6311',7048)
readme=get('README.md','655eaa2be2a415dfa526bf6e7729aa40590ac0e8',4365)
assert b'CC0' in license and b'CC0' in readme
(out/'VCSL-LICENSE.txt').write_bytes(license)
source={};samples={}
for role,(n,h,size) in PINS.items():
 b=get(BASE+n,h,size)
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i','pipe:0','-ac','2','-ar',str(R),'-f','f32le','pipe:1'],input=b)
 a=np.frombuffer(raw,dtype='<f4').reshape(-1,2).astype(float)
 assert np.isfinite(a).all()
 peak=np.max(abs(a));assert peak>.0001
 onset=int(np.flatnonzero(np.max(abs(a),axis=1)>.03*peak)[0])
 a=a[max(0,onset-80):min(len(a),onset+round(.38*R))].copy()
 fade=min(round(.025*R),len(a));a[-fade:]*=np.linspace(1,0,fade)[:,None]
 a/=np.max(abs(a));samples[role]=a
 source[role]={'path':BASE+n,'blob':h,'sha256':hashlib.sha256(b).hexdigest(),'bytes':size,'onset':onset}
drum=np.zeros_like(x);rng=np.random.default_rng(20261207);events=[]
unit=60/112/3
for bar in range(32):
 # Relaxed pulse on the two dotted-quarter beats; sparse muted offbeats, variation every four bars.
 pattern=[(0,'open',.065),(2,'muted',.025),(3,'hand',.045)]
 if bar%4 in (1,3):pattern.append((5,'muted',.021))
 if bar%8==7:pattern=[(0,'open',.060),(3,'hand',.040)]
 for step,role,gain in pattern:
  i=round((bar*6*unit+step*unit+float(rng.uniform(.001,.007)))*R)
  a=samples[role]*gain*float(rng.uniform(.90,1.08))
  k=min(N-i,len(a));drum[i:i+k]+=a[:k]
  events.append({'bar':bar+1,'eighth':step,'role':role,'start_frame':i})
y=x+drum
scale=min(1,.70/np.max(abs(y)));y*=scale
fade=round(.022*R);y[:fade]*=np.linspace(0,1,fade)[:,None];y[-fade:]*=np.linspace(1,0,fade)[:,None]
def save(p,a):
 with wave.open(str(p),'wb') as w:w.setparams((2,2,R,0,'NONE','not compressed'));w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
save(out/'frame-drum.wav',drum);save(out/'kesh-jig-r02.wav',y)
for n,args in [('kesh-jig-r02.ogg',['-c:a','libopus','-b:a','112k']),('kesh-jig-r02.mp3',['-c:a','libmp3lame','-b:a','128k'])]:
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'kesh-jig-r02.wav'),*args,str(out/n)],check=True)
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/n),'-f','null','-'],check=True)
pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(out/'kesh-jig-r02.ogg'),'-ac','2','-ar',str(R),'-f','s16le','pipe:1'])
assert len(pcm)==N*4
s=subprocess.run(['ffmpeg','-hide_banner','-i',str(out/'kesh-jig-r02.ogg'),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
loud=json.loads(s[s.rfind('{'):s.rfind('}')+1])
assert float(loud['input_tp'])<=-1 and abs(float(loud['input_i'])-float(rec['loudness']['input_i']))<=1
assert np.max(abs(y[0]-y[-1]))<.001
report={'status':'technical PASS only','base_sha256':sha(root/'kesh-jig.wav'),'base_artifact':16057382770,'base_melody_unchanged':True,'license':'CC0-1.0 VCSL frame drum, not a bodhran','source_revision':REV,'source':source,'events':events,'frames':N,'seconds':N/R,'mix_scale':scale,'loudness':loud,'files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in out.iterdir() if p.is_file()},'listening':'not run','adoption':'not approved'}
(out/'report.json').write_text(json.dumps(report,indent=2));print('R02_FRAME_DRUM_PASS',len(events),loud,report['files'])
