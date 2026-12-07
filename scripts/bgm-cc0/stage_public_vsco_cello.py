"""Acquire only pinned public CC0 VSCO 2 CE cello recordings, not TWO assets."""
import hashlib, json, pathlib, subprocess, sys, urllib.parse, urllib.request
REV='440300901dfe9275fd84e0b7763af1f8443ae62e'
ROOT='https://raw.githubusercontent.com/sgossner/VSCO-2-CE/'+REV+'/'
BASE='Strings/Cello Section/susvib/'
META={'LICENSE':('670154e3538863b2d9891fd5483160fbdfc89164',6555),'Readme.txt':('72e2bfeac69f91a77497254c4991a3c5fbb87bfb',1838)}
SAMPLES={
 'susvib_C1_v1_1.wav':('ff87d1ae488d87189f33a0d18550d3bcde012f3d',2347376),
 'susvib_E1_v1_1.wav':('fcd27d29a8c0d520539cef6aad659bf9006ae730',2468348),
 'susvib_G1_v1_1.wav':('42a2731d11a4749c3026f0618e21a8c9370c2024',2161700),
 'susvib_B1_v1_1.wav':('d6a4a2d1a688c6ccb4e1e1a56b878c9c93df468b',2372492),
 'susvib_D2_v1_1.wav':('8076f809d4f6a8057f3835e12d22751a25e39252',2550956),
 'susvib_F2_v1_1.wav':('78f52c49ddc8a357657d92b05cd89f15beb6c717',2186012),
}
CREDIT='VSCO 2 CE by Versilian Studios / Sam Gossner and Ivy Audio / Simon Dalzell; sample cutting Elan Hickler / Soundemote. CC0 1.0. https://github.com/sgossner/VSCO-2-CE . Unmodified source copies; pitch labels require independent measurement.'
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
def verify(b,expected,size):
    if len(b)!=size or size>3_000_000 or blob(b)!=expected: raise ValueError('exact upstream identity mismatch')
    return b
def fetch(path,expected,size):
    with urllib.request.urlopen(ROOT+urllib.parse.quote(path),timeout=30) as f: b=f.read(size+1)
    return verify(b,expected,size)
def stage(out):
    if out.exists(): raise FileExistsError(out)
    files={n:fetch(n,*v) for n,v in META.items()}
    if b'CC0 1.0 Universal' not in files['LICENSE'] or b'ANY purpose' not in files['Readme.txt']: raise ValueError('licence mismatch')
    for n,v in SAMPLES.items():
        b=fetch(BASE+n,*v)
        if b[:4]!=b'RIFF' or b[8:12]!=b'WAVE': raise ValueError('not WAV')
        # Decode fully, rather than trusting filename or header.
        subprocess.run(['ffmpeg','-v','error','-xerror','-i','pipe:0','-f','null','-'],input=b,check=True)
        files[n]=b
    if sum(map(len,files.values()))>15_000_000: raise ValueError('size cap')
    files['ATTRIBUTION.txt']=(CREDIT+'\n').encode()
    receipt=dict(revision=REV,license='CC0-1.0',source=ROOT,files={n:{'size':len(b),'sha256':sha(b),'git_blob_sha':blob(b)} for n,b in files.items()})
    out.mkdir(parents=True,exist_ok=False)
    for n,b in files.items(): (out/n).write_bytes(b)
    (out/'transport.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__': stage(pathlib.Path(sys.argv[1]))
