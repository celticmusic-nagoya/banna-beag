#!/usr/bin/env python3
"""Source-locked local illustration motion prototype. No generative repaint or source changes."""
from pathlib import Path
import hashlib, json, math, sys
import cv2
import numpy as np
from PIL import Image
SRC_SHA='972530d9d9392b207f2c301ad9aaf317ea31737cad5086ebe3f6c9c38f2962a6'
SPECS={
    'accordion': ((888,310,1050,425), 'bellows'),
    'fiddle': ((335,260,473,410), 'bow'),
    'lantern': ((535,503,618,629), 'flame'),
    'stout': ((792,476,854,566), 'foam'),
    'dancer': ((653,315,855,445), 'skirt'),
}
def generate(source, output):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==SRC_SHA, 'Unapproved source'
    im=Image.open(source).convert('RGB'); W,H=im.size
    assert (W,H)==(1672,941)
    output.mkdir(parents=True,exist_ok=True)
    scale=W/1254; sy=H/706
    results={}
    for name,(b,mode) in SPECS.items():
        x0,y0,x1,y1=tuple(round(v*(scale if i%2==0 else sy)) for i,v in enumerate(b))
        a=np.array(im.crop((x0,y0,x1,y1))); hh,ww=a.shape[:2]
        Y,X=np.indices((hh,ww),dtype=np.float32)
        U=(X+x0)/scale; V=(Y+y0)/sy
        def g(cx,cy,rx,ry):return np.exp(-2*((U-cx)/rx)**2-2*((V-cy)/ry)**2)
        edge=np.minimum.reduce([X,Y,ww-1-X,hh-1-Y]); alpha=np.clip(edge/10,0,1); alpha=(alpha*alpha*(3-2*alpha)*255).astype(np.uint8)
        frames=[]
        for k in range(16):
            t=math.sin(2*math.pi*k/16); dx=np.zeros_like(X);dy=np.zeros_like(Y)
            if mode=='bellows':
                weight=g(994,372,59,51)*np.clip((U-945)/44,0,1)
                dx=5.8*scale*t*weight; dy=1.15*sy*t*weight
            elif mode=='bow':
                line=415-(V-270)*.30
                weight=np.exp(-((U-line)/17)**2)*np.exp(-((V-337)/65)**4)
                weight=np.maximum(weight,g(380,370,29,18)*.8)
                dx=-1.8*scale*t*weight;dy=5.8*sy*t*weight
            elif mode=='foam':
                weight=g(821,493,17,9);dy=.8*sy*t*weight
            elif mode=='skirt':
                weight=g(738,398,72,23)
                dx=2.8*scale*t*weight;dy=2.2*sy*t*weight*np.cos((U-720)/30)
            frame=cv2.remap(a,(X-dx).astype('float32'),(Y-dy).astype('float32'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            if mode=='flame':
                weight=g(580,565,19,34)*np.clip((frame[:,:,0].astype('float32')-125)/100,0,1)
                flicker=.65*t+.35*math.sin(2*math.pi*k*3/16)
                frame=np.clip(frame.astype('float32')+weight[:,:,None]*flicker*np.array([26,19,8],dtype=np.float32),0,255).astype('uint8')
            if mode=='foam':
                weight=g(821,489,18,6)
                frame=np.clip(frame.astype('float32')+weight[:,:,None]*t*np.array([10,10,8],dtype=np.float32),0,255).astype('uint8')
            frames.append(Image.fromarray(np.dstack((frame,alpha)),'RGBA'))
        dest=output/f'village-motion-{name}.webp'
        frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,lossless=False,quality=89,alpha_quality=100,method=6,minimize_size=True)
        with Image.open(dest) as check:
            assert check.size==(ww,hh)
            fallback=check.n_frames<4
        if fallback:
            frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,lossless=True,method=6,minimize_size=True)
        with Image.open(dest) as check:
            assert check.n_frames>=4 and check.size==(ww,hh)
            for i in range(check.n_frames):
                check.seek(i)
                check.load()
            n_frames=check.n_frames
        results[name]={'file':dest.name,'rect':[x0,y0,x1-x0,y1-y0],'source':[W,H],'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'mode':mode,'frames':n_frames}
        assert dest.stat().st_size<250000, (name,'Animation too large')
    assert sum(s['bytes'] for s in results.values())<600000
    assert hashlib.sha256(source.read_bytes()).hexdigest()==SRC_SHA
    (output/'village-motion.json').write_text(json.dumps(results,indent=2)+'\n')
    return results
if __name__=='__main__':
    print(json.dumps(generate(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
