"""R05: traditional Irish session unison, with instrument-specific articulations; review only."""
import hashlib,json,math,re,subprocess,sys,wave
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from probe_button_accordion import SAMPLES
from stage_public_cc0 import stage as accordion
from stage_public_vsco_solo_violin import stage as violin
R=48000;out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
accordion(out/'accordion');violin(out/'violin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bars=['G2G GAB','A2A ABd','edd gdd','edB dBA','G2G GAB','A2A ABd','edd gdB','AGF G3','B2B dBd','ege dBA','B2B dBG','ABA A3','B2B dBd','ege dBd','gfg aga','bgg g3']
notes=dict(zip('DEFGABcdefgab',[62,64,66,67,69,71,72,74,76,78,79,81,83]))
score=[[(notes[x],int(d or '1')) for x,d in re.findall(r'([A-Ga-g])([23]?)',b)] for b in bars]
assert all(sum(d for _,d in b)==6 for b in score)
def decode(p):
 a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-ac','1','-ar',str(R),'-f','f32le','pipe:1']),dtype='<f4').astype(float)
 assert np.isfinite(a).all() and len(a)>R//4
 a=sosfilt(butter(2,65,fs=R,btype='highpass',output='sos'),a)
 threshold=np.max(abs(a))*.022;onset=int(np.flatnonzero(abs(a)>threshold)[0])
 a=a[max(0,onset-240):]
 return a
def fundamental(a,k):
 f=440*2**((k-69)/12);q=a[min(3000,len(a)//8):min(15000,len(a))];q=q-q.mean()
 n=1<<int(math.ceil(math.log2(2*len(q))));c=np.fft.irfft(abs(np.fft.rfft(q,n=n))**2)[:len(q)]
 lo=int(R/(f*1.05));hi=int(R/(f*.95))+1;j=lo+int(np.argmax(c[lo:hi]))
 assert c[j]/c[0]>.25,(k,c[j]/c[0])
 d=.5*(c[j-1]-c[j+1])/(c[j-1]-2*c[j]+c[j+1]);hz=R/(j+d)
 assert abs(1200*math.log2(hz/f))<85
 return hz
banks={'fiddle':{},'accordion':{}}
for label,k,cents,_ in SAMPLES:
 p=out/'accordion'/('Button Accordion HN '+label+'.flac');a=decode(p);banks['accordion'][k,'natural']=(a,fundamental(a,k),p.name)
for p in sorted((out/'violin'/'arco').glob('*.wav')):
 m=re.search(r'_([CEGA])([45])_([pf])',p.name);assert m
 k=12*(int(m[2])+1)+{'C':0,'E':4,'G':7,'A':9}[m[1]];a=decode(p)
 banks['fiddle'][k,m[3]]=(a,fundamental(a,k),p.name)
assert len(banks['fiddle'])==12 and len(banks['accordion'])==8
# One fixed gain calibration per instrument, not peak-normalization per note.
cal={}
for name,bank in banks.items():
 rms=[np.sqrt(np.mean(a[4000:15000]**2)) for a,_,_ in bank.values()]
 cal[name]=.10/np.median(rms)
order=list(range(8))*2+list(range(8,16))*2
unit=60/112/3;N=round(len(order)*6*unit*R)
rng=np.random.default_rng(20261207)
stems={k:np.zeros((N,2),float) for k in banks}
events=[]
# Jig beat = 3 eighth notes, first slightly lengthened, second shortened; time sums conserved.
times=np.array([0,1.085,2.015,3,4.075,5.02,6])*unit
# Fixed phrase contour and bowing, not independent random velocity on each note.
phr=np.array([.88,.97,1.08,.94,.92,1.04,1.10,.76])
scale=[62,64,66,67,69,71,72,74,76,78,79,81,83,84,86]
def neighbor(k,delta):
 i=scale.index(k);return scale[max(0,min(len(scale)-1,i+delta))]
def smooth(x):return .5-.5*np.cos(np.pi*np.clip(x,0,1))
def add(voice,k,start,dur,accent,art,orn,layer,bar,step,lead,join_in,join_out):
 bank=banks[voice];candidates=[z for z in bank if z[1]==layer];root=min(candidates,key=lambda z:abs(z[0]-k));a,hz,label=bank[root]
 n=max(100,round(dur*R));t=np.arange(n)/R;u=t/dur
 # Offset into continuous recorded sound for slurred finger changes; preserve real attacks for bow/air starts.
 offset=round(R*(float(rng.uniform(.065,.115)) if join_in else 0))
 freq=440*2**((k-69)/12);pitch=np.full(n,freq)
 # Short finger interruptions, not separate fully re-attacked notes; placement on selected long/repeated notes.
 for pos,d,other in orn:
  shape=smooth((t-pos)/.0025)*smooth((pos+d-t)/.0025)
  pitch*=2**((other-k)*shape/12)
 # Subtle pitch approach only on bowed starts, no artificial continuous vibrato.
 if voice=='fiddle' and art=='bow':pitch*=2**((-7*np.exp(-t/.020))/1200)
 ix=offset+np.cumsum(pitch/hz)-pitch[0]/hz
 assert ix[-1]<len(a),(label,n,len(a),ix[-1])
 v=np.interp(ix,np.arange(len(a)),a)
 att=.012 if join_in else (.012 if voice=='fiddle' else .010)
 rel=.012 if join_out else .022
 env=smooth(t/att)*smooth((dur-t)/rel)
 if voice=='fiddle':env*=.96+.04*np.sin(np.pi*u)
 else:env*=.97+.03*np.sin(np.pi*u)
 v*=env*cal[voice]*accent
 i=round(start*R);j=min(N,i+n);pan=-.23 if voice=='fiddle' else .24
 if j>i:stems[voice][i:j]+=v[:j-i,None]*np.sqrt([(1-pan)/2,(1+pan)/2])
 events.append(dict(voice=voice,midi=k,bar=bar+1,eighth=step,articulation=art,layer=layer,sample=label,start_frame=i,duration_frames=n,accent=float(accent),lead=lead,join_in=join_in,join_out=join_out,source_offset=offset,ornaments=[{'offset_ms':round(p*1000,2),'duration_ms':round(d*1000,2),'pitch':q} for p,d,q in orn]))
# Plan the entire phrase before rendering; shared boundaries, not random independent note gaps.
plan=[]
for j,b in enumerate(order):
 step=0
 for i,(k,d) in enumerate(score[b]):
  end=step+d
  plan.append(dict(bar=j,step=step,end=end,k=k,d=d,start=j*6*unit+times[step],stop=j*6*unit+times[end],i=i))
  step=end
for voice in ('fiddle','accordion'):
 # Both melody instruments play every phrase. Stable ensemble balance, not alternating leads.
 def gain_for(j):return 1.0 if voice=='fiddle' else .82
 def joins(a,b):
  if a is None or b is None:return False
  if a['bar']//8!=b['bar']//8:return False
  if a['bar']!=b['bar']:return False
  if a['k']==b['k']:return False
  return voice=='accordion' or (b['step']%3!=0 and (b['i']+b['bar'])%3!=0)
 for q,p in enumerate(plan):
  j,step,k,d=p['bar'],p['step'],p['k'],p['d'];end=p['end'];g=gain_for(j)
  assert g>0
  lead=True
  prev=plan[q-1] if q else None;nxt=plan[q+1] if q+1<len(plan) else None
  jin=joins(prev,p);jout=joins(p,nxt)
  # Equal 12 ms complementary raised-cosine fades overlap around the same boundary.
  # Shared pulse, small continuous timing variation from each player's phrasing.
  offset=(.003+.003*np.sin(2*np.pi*p['start']/(8*6*unit))) if voice=='accordion' else 0
  stop_offset=(.003+.003*np.sin(2*np.pi*p['stop']/(8*6*unit))) if voice=='accordion' else 0
  a=p['start']+offset-(.006 if jin else 0)
  b=p['stop']+stop_offset+(.006 if jout else -(.018 if end==6 and j%4==3 else .004))
  dur=b-a
  phrase=phr[j%8]
  beat=step%3
  accent=phrase*[1.08,.84,.96][beat]*g
  if voice=='accordion':
   accent*=.82+.19*np.sin(np.pi*((j%4)*6+step)/24)
  layer=('f' if phrase*[1.08,.84,.96][beat]>.98 else 'p') if voice=='fiddle' else 'natural'
  art=('slur' if jin else 'bow') if voice=='fiddle' else ('connected' if jin else 'bellows-start')
  orn=[]
  if d>=2 and (j%4 in (0,2) if voice=='fiddle' else j%4 in (1,3)) and k in scale[1:-1]:
   if d==3:orn=[(dur*.32,.024,neighbor(k,1)),(dur*.66,.022,neighbor(k,-1))]
   else:orn=[(dur*.52,.022,neighbor(k,1))]
  elif prev and prev['k']==k and d==1 and (voice=='fiddle' or (j+step)%2==0):
   orn=[(.014,.019,neighbor(k,1))]
  add(voice,k,a,dur,accent,art,orn,layer,j,step,lead,jin,jout)
# Mandatory session unison: each melodic instrument independently covers every score note.
expected=[(p['bar']+1,p['step'],p['k']) for p in plan]
for voice in banks:
 actual=[(e['bar'],e['eighth'],e['midi']) for e in events if e['voice']==voice]
 assert actual==expected,(voice,len(actual),len(expected))
 assert all(e['lead'] and e['accent']>.25 for e in events if e['voice']==voice)
assert len(events)==2*len(expected)
fiddle_events=[e for e in events if e['voice']=='fiddle'];accordion_events=[e for e in events if e['voice']=='accordion']
assert max(abs(x['start_frame']-y['start_frame']) for x,y in zip(fiddle_events,accordion_events))<=round(.015*R)
print('UNISON_FULL_SCORE_PASS',len(expected),len(events))
assert sum(e['join_in'] for e in events)==sum(e['join_out'] for e in events)
# Use the already verified R02 actual drum stem, not synthetic plucked accompaniment.
drump=Path(sys.argv[2])
assert sha(drump)=='3eed390d1fcaab67447a392c851c83ceed69aa1bc247d614da700c78e19195c4'
with wave.open(str(drump),'rb') as w:
 assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(2,2,R,N)
 drum=np.frombuffer(w.readframes(N),dtype='<i2').reshape(-1,2)/32768
stems['frame_drum']=drum*.82
mix=sum(stems.values())
# Small shared room with low-level irregular early reflections; no chorus or heavy reverb.
dry=mix.copy()
for ms,g in [(17,.075),(31,.047),(53,.032),(79,.018)]:
 n=round(ms*R/1000);mix[n:]+=dry[:-n,::-1]*g
mix*=.69/np.max(abs(mix));fade=round(.018*R);mix[:fade]*=smooth(np.arange(fade)/fade)[:,None];mix[-fade:]*=smooth(np.arange(fade)[::-1]/fade)[:,None]
def wav(p,x):
 with wave.open(str(p),'wb') as w:w.setparams((2,2,R,0,'NONE','not compressed'));w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
wav(out/'kesh-jig-r05.wav',mix)
for name,a in stems.items():wav(out/(name+'.wav'),a)
for name,args in [('kesh-jig-r05.ogg',['-c:a','libopus','-b:a','112k']),('kesh-jig-r05.mp3',['-c:a','libmp3lame','-b:a','128k'])]:
 p=out/name;subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'kesh-jig-r05.wav'),*args,str(p)],check=True);subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(out/'kesh-jig-r05.ogg'),'-ac','2','-ar',str(R),'-f','s16le','pipe:1']);assert len(pcm)==N*4
s=subprocess.run(['ffmpeg','-hide_banner','-i',str(out/'kesh-jig-r05.ogg'),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
loud=json.loads(s[s.rfind('{'):s.rfind('}')+1]);assert float(loud['input_tp'])<=-1
report={'status':'technical candidate only','seconds':N/R,'frames':N,'events':events,'ornament_count':sum(len(e['ornaments']) for e in events),'crossfade_pairs':sum(e['join_in'] for e in events),'unison_note_counts':{v:sum(e['voice']==v for e in events) for v in banks},'unison_verified':True,'max_onset_difference_ms':1000*max(abs(x['start_frame']-y['start_frame']) for x,y in zip(fiddle_events,accordion_events))/R,'calibration':cal,'sources':'pinned public CC0 recordings; R02 frame drum reused unchanged at .82 gain; no synthetic pluck','score_reference':'https://thecelticroom.org/tunes/tune-pages/kesh-jig.html','technique_reference':['https://oaim.ie/irish-fiddle/fiddle-basics/','https://oaim.ie/irish-fiddle/irish-fiddle-for-violinists/','https://siamsa.ie/ornamentation/'],'loudness':loud,'files':{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in out.iterdir() if p.is_file()},'limitations':'crossfaded single-note recordings, not true sampled legato; classical vibrato and one reed take per key; listening pending'}
(out/'report.json').write_text(json.dumps(report,indent=2));print('R05_UNISON_RENDER_PASS',len(events),report['ornament_count'],loud,report['files'])
