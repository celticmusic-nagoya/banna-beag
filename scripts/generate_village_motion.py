#!/usr/bin/env python3
"""Independent hand-authored cels, no per-frame warping of the source painting."""
from pathlib import Path
import hashlib,json,math,sys
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
SOURCE='972530d9d9392b207f2c301ad9aaf317ea31737cad5086ebe3f6c9c38f2962a6'
RECTS={'lantern':(744,730,797,777),'stout':(1079,650,1122,717)}
N=12; MS=100

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def render(source,out):
    assert sha(source)==SOURCE
    im=Image.open(source).convert('RGB');assert im.size==(1672,941)
    out.mkdir(parents=True,exist_ok=True); result={}
    for key,(x,y,x1,y1) in RECTS.items():
        w,h=x1-x,y1-y; original=np.asarray(im.crop((x,y,x1,y1))).copy(); frames=[]
        if key=='lantern':
            # Fixed, narrowly masked clean plate. The rest of the picture is untouched.
            Y,X=np.indices((h,w)); region=((X-21)/19)**2+((Y-31)/20)**2<1
            mask=(region&(Y<43)&(original[:,:,0]>230)&(original[:,:,1]>207)&(original[:,:,2]>147)).astype('uint8')*255
            mask=cv2.dilate(mask,np.ones((3,3),np.uint8));mask[43:]=0
            plate=cv2.inpaint(original,mask,3,cv2.INPAINT_TELEA)
            alpha=cv2.GaussianBlur(mask,(5,5),.8)
            base=Image.fromarray(np.dstack((plate,alpha)),'RGBA')
        else:base=Image.new('RGBA',(w,h))
        folder=out/'cels'/key;folder.mkdir(parents=True,exist_ok=True)
        for k in range(N):
            t=2*math.pi*k/N;S=4; canvas=Image.new('RGBA',(w*S,h*S));d=ImageDraw.Draw(canvas)
            def poly(coords,color):d.polygon([(round(a*S),round(b*S)) for a,b in coords],fill=color)
            def dot(a,b,r,color,outline=None):d.ellipse(((a-r)*S,(b-r)*S,(a+r)*S,(b+r)*S),fill=color,outline=outline,width=max(1,round(S*.3)))
            if key=='lantern':
                # New flame silhouettes, each frame independently drawn; fixed original lantern frame and glass.
                for cx,offset,scale,opacity in [(20,0,1,238),(31,1.5,.78,200)]:
                    phase=t+offset; tip=cx+2.8*math.sin(phase); height=23+3.5*math.cos(phase)
                    yb=41;yt=yb-height
                    poly([(cx-5,yb),(cx-8,yb-7),(cx-6,yb-13),(tip-2,yt+8),(tip,yt),(tip+3,yt+9),(cx+6,yb-12),(cx+7,yb-6),(cx+3,yb)],(255,231,149,opacity))
                    poly([(cx-3,yb-1),(cx-4,yb-8),(tip,yt+6),(tip+2,yt+13),(cx+4,yb-7),(cx+2,yb-1)],(255,255,227,opacity))
                canvas=canvas.resize((w,h),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.55))
            else:
                # Independent bubbles ascend through the drink; no pixel displacement.
                for i,(px,start,rad) in enumerate([(11,0,.55),(19,4,.65),(26,8,.5),(33,6,.65),(14,9,.45)]):
                    age=((k+start)%N)/N; py=57-age*35; px=px+.6*math.sin(age*math.pi*2+i)
                    op=round(150*math.sin(math.pi*age));dot(px,py,rad,(244,208,155,op), (255,239,204,min(185,op+20)))
                for i in range(4):
                    phase=(k+i*3)%N/N;dot(11+i*6,12+math.sin(t+i)*.6,.5,(255,250,232,round(110*math.sin(math.pi*phase))))
                canvas=canvas.resize((w,h),Image.Resampling.LANCZOS)
            frame=Image.alpha_composite(base,canvas);frame.save(folder/f'{k:02d}.png',optimize=True);frames.append(frame)
        dest=out/f'village-cel-{key}.webp';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=MS,loop=0,lossless=True,method=6)
        with Image.open(dest) as chk:
            assert chk.n_frames==N, (key,chk.n_frames)
            for n in range(N):chk.seek(n);chk.load()
        result[key]={'file':dest.name,'rect':[x,y,w,h],'frames':N,'frame_ms':MS,'bytes':dest.stat().st_size,'sha256':sha(dest),'source_sha256':SOURCE,'method':'independent_rgba_cels'}
        assert dest.stat().st_size<100000
    assert sha(source)==SOURCE
    (out/'village-cels.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':print(json.dumps(render(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
