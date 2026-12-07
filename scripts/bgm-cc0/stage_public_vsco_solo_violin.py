"""Acquire exact public CC0 solo violin recordings; no TWO inputs or secrets."""
import hashlib, json, pathlib, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from stage_public_vsco_cello import REV, ROOT, META, CREDIT, verify, blob
PINS={"C4_p":"9f876cafa572a8719e2e93fc994c5303992b8e62","C4_f":"8a700075b7ae2f19c1c56108738324dfba6959e8","E4_p":"99279ebc21258ab48aae6eb63d1eb7538f28d306","E4_f":"6b1bcdf57513dd089a2172adc0ddbac4a335b3a0","G4_p":"7324564c663bf239802020287c217b27c76b8142","G4_f":"f9c1a5547a7e062eb34ee6bef09e559d3839f46e","A4_p":"e8667671328e1cfcd769a7624c26fac133ad7b0f","A4_f":"3155c72c1f9ea1518ddb6c1a20eb5c0a094bd537","C5_p":"71f0671d77cf8b79ce1a18ba20d9661e24f086fc","C5_f":"93e9a2cf8106acc5e49ba18dab112c947473917f","E5_p":"670865e19772aceab538850ea7a0d1a86024d955","E5_f":"269658d510e82345227ac10d22f928cfae428c99"}
MAX_FILE=5_000_000
def get(item):
    name,h=item
    filename='LLVln_ArcoVib_'+name+'.wav'
    path='Strings/Solo Violin/Arco Vib/'+filename
    with urllib.request.urlopen(ROOT+urllib.parse.quote(path), timeout=40) as f:
        b=f.read(MAX_FILE+1)
    if not 44<=len(b)<=MAX_FILE or blob(b)!=h: raise ValueError('size or identity mismatch')
    if b[:4]!=b'RIFF' or b[8:12]!=b'WAVE': raise ValueError('not WAV')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i','pipe:0','-f','null','-'],input=b,check=True)
    return 'arco/'+filename,b
def stage(out):
    if out.exists(): raise FileExistsError(out)
    files={}
    for name,(h,n) in META.items():
        with urllib.request.urlopen(ROOT+urllib.parse.quote(name),timeout=40) as f:
            files[name]=verify(f.read(n+1),h,n)
    if b'CC0 1.0 Universal' not in files['LICENSE'] or b'ANY purpose' not in files['Readme.txt']: raise ValueError('license mismatch')
    with ThreadPoolExecutor(max_workers=4) as pool: files.update(pool.map(get,PINS.items()))
    files['ATTRIBUTION.txt']=(CREDIT+'\n').encode()
    files['pins.json']=(json.dumps(PINS,indent=2)+'\n').encode()
    receipt=dict(revision=REV,license='CC0-1.0',source=ROOT,files={n:dict(size=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob_sha=blob(b)) for n,b in files.items()})
    out.mkdir(parents=True,exist_ok=False)
    for n,b in files.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (out/'transport.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__': stage(pathlib.Path(sys.argv[1]))
