"""New traditional Kesh Jig arrangement; only pinned public CC0 sample inputs."""
from pathlib import Path
import hashlib, json, math, re, subprocess, sys, wave
import numpy as np
from scipy.signal import resample_poly
from probe_button_accordion import SAMPLES
from stage_public_cc0 import stage as accordion
from stage_public_vsco_solo_violin import stage as violin
R=48000
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
accordion(out/'accordion');violin(out/'violin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Traditional melody, not a modern recording or arrangement. 16 bars, AABB, 6/8.
bars=['G2G GAB','A2A ABd','edd gdd','edB dBA','G2G GAB','A2A ABd','edd gdB','AGF G3','B2B dBd','ege dBA','B2B dBG','ABA A3','B2B dBd','ege dBd','gfg aga','bgg g3']
notes={'D':62,'E':64,'F':66,'G':67,'A':69,'B':71,'c':72,'d':74,'e':76,'f':78,'g':79,'a':81,'b':83}
score=[]
for b in bars:
 n=[(notes[x],int(d or '1')) for x,d in re.findall(r'([A-Ga-g])([23]?)',b)]
 assert sum(k for _,k in n)==6;score.append(n)
# Real source samples, actual FFmpeg PCM decode, attack trimming and pitch correction.
def decode(p):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-ac','1','-ar',str(R),'-f','f32le','pipe:1'])
 x=np.frombuffer(raw,dtype='<f4').astype(np.float64)
 assert len(x)>R//4 and np.isfinite(x).all()
 threshold=np.max(np.abs(x))*.025;idx=np.flatnonzero(np.abs(x)>threshold)[0]
 x=x[max(0,idx-240):];assert len(x)>R//5
 return x
banks={'accordion':{},'fiddle':{}}
for label,key,cents,_ in SAMPLES:banks['accordion'][key]=decode(out/'accordion'/('Button Accordion HN '+label+'.flac'))
for p in (out/'violin'/'arco').glob('*_f.wav'):
 n=re.search(r'_([CEGA])([45])_f',p.name);assert n
 key=12*(int(n[2])+1)+{'C':0,'E':4,'G':7,'A':9}[n[1]]
 banks['fiddle'][key]=decode(p)
assert len(banks['accordion'])==8 and len(banks['fiddle'])==6
# Estimate actual fundamental near expected key using normalized autocorrelation.
pitches={}
for name,bank in banks.items():
 pitches[name]={}
 for key,x in bank.items():
  f=440*2**((key-69)/12);q=x[min(3000,len(x)//8):min(15000,len(x))];q=q-q.mean()
  cor=np.correlate(q,q,'full')[len(q)-1:] if len(q)<2048 else np.fft.irfft(abs(np.fft.rfft(q,n=2**int(math.ceil(math.log2(len(q)*2)))))**2)[:len(q)]
  lo=int(R/(f*1.045));hi=int(R/(f*.955))+1
  lag=lo+int(np.argmax(cor[lo:hi]))
  assert cor[lag]/cor[0]>.25,(name,key,cor[lag]/cor[0])
  delta=.5*(cor[lag-1]-cor[lag+1])/(cor[lag-1]-2*cor[lag]+cor[lag+1]) if lag>0 else 0
  hz=R/(lag+delta);cents=1200*math.log2(hz/f)
  assert abs(cents)<85,(name,key,cents)
  pitches[name][key]=hz
rng=np.random.default_rng(20261207)
unit=60/112/3;order=list(range(8))*2+list(range(8,16))*2
N=round(len(order)*6*unit*R)
stems={k:np.zeros((N,2),dtype=np.float64) for k in ['fiddle','accordion','plucked_support']}
events=[]
def place(name,start,dur,key,gain,pan):
 n=round(dur*R);t=np.arange(n)/R
 if name=='plucked_support':
  f=440*2**((key-69)/12);v=(np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)*np.exp(-4*t)+.18*np.sin(6*np.pi*f*t)*np.exp(-8*t))*np.exp(-5*t)
  attack=.005;release=.035
 else:
  bank=banks[name];root=min(bank,key=lambda k:abs(k-key));x=bank[root]
  target=440*2**((key-69)/12);ratio=target/pitches[name][root]
  # Use actual recorded onset, no sustained-loop extrapolation. Short notes may use natural early release.
  ix=np.arange(n)*ratio;v=np.interp(ix,np.arange(len(x)),x,left=0,right=0)
  attack=.012 if name=='accordion' else .018;release=.025
 env=np.minimum(1,t/attack)*np.minimum(1,(n-1-np.arange(n))/(R*release))
 v=v*env;peak=np.max(np.abs(v));assert peak>1e-5,(name,key)
 v=v/peak*gain
 i=round(start*R);end=min(N,i+n);v=v[:end-i]
 if i<end:stems[name][i:end]+=v[:,None]*np.sqrt([(1-pan)/2,(1+pan)/2])
 events.append({'instrument':name,'midi':key,'start_frame':i,'frames':n,'gain':round(gain,5)})
roots=[43,50,43,50,43,50,43,43,43,50,43,50,43,48,50,43]
for j,b in enumerate(order):
 start=j*6*unit;step=0
 for k,d in score[b]:
  accent=(1.12 if step in (0,3) else .90)*rng.uniform(.90,1.10)
  lag=float(rng.uniform(0,.009))
  place('fiddle',start+step*unit+lag,d*unit*.91,k,.20*accent,-.24)
  # Second repeats add accordion in unison; natural reed articulation and subtle phase offset.
  if j//8%2==1 or j>=16:
   place('accordion',start+step*unit+.014,d*unit*.91,k,.15*accent,.27)
  step+=d
 root=roots[b]
 for beat in (0,3):
  place('plucked_support',start+beat*unit,.36,root,.065,-.12)
  place('plucked_support',start+beat*unit+.035,.30,root+7,.038,.18)
mix=sum(stems.values())
for delay,gain in [(int(.043*R),.055),(int(.089*R),.035)]:
 mix[delay:]+=mix[:-delay,::-1]*gain
mix*=.70/np.max(abs(mix))
fade=round(.022*R);mix[:fade]*=np.linspace(0,1,fade)[:,None];mix[-fade:]*=np.linspace(1,0,fade)[:,None]
def wav(p,x):
 with wave.open(str(p),'wb') as w:w.setparams((2,2,R,0,'NONE','not compressed'));w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
wav(out/'kesh-jig.wav',mix)
for k,v in stems.items():wav(out/(k+'.wav'),v)
for name,args in [('kesh-jig.ogg',['-c:a','libopus','-b:a','112k']),('kesh-jig.mp3',['-c:a','libmp3lame','-b:a','128k'])]:
 p=out/name;subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'kesh-jig.wav'),*args,str(p)],check=True)
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
# Inspect decoded Opus duration, loudness and true peak.
pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(out/'kesh-jig.ogg'),'-ac','2','-ar',str(R),'-f','s16le','pipe:1'])
assert len(pcm)==N*4
s=subprocess.run(['ffmpeg','-hide_banner','-i',str(out/'kesh-jig.ogg'),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
loud=json.loads(s[s.rfind('{'):s.rfind('}')+1]);assert float(loud['input_tp'])<=-1
report={'candidate':'Kesh Jig CC0-input arrangement','status':'technical PASS only','tune':'traditional G major 6/8, documented Petrie 1850s as Tear the Callies','references':['https://ttadev.org/wiki/Annotation:Kesh_Jig_(1)_(The)','https://thecelticroom.org/tunes/tune-pages/kesh-jig.html'],'license_sources':['CC0 FreePats Button Accordion HN','CC0 VSCO 2 CE Solo Violin'],'original_plucked_support':'synthesis, not an actual harp recording','no_Two_music_reused':True,'TWO_technical_source':'6ae52ac473e0c0acb43f7a311b4ee36299a79072','bpm_dotted_quarter':112,'frames':N,'seconds':N/R,'bars':len(order),'events':events,'pitches_hz':pitches,'loudness':loud,'files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in out.iterdir() if p.is_file()},'listening':'pending','adoption':'not approved'}
(out/'report.json').write_text(json.dumps(report,indent=2))
print('KESH_TECHNICAL_PASS',N/R,len(events),loud,report['files'])
