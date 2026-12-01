"""Remove residual paper matte from six existing approved dancer cels.
The original archive remains immutable. No pose redraw or geometric warp.
"""
from pathlib import Path
import hashlib
import cv2
import numpy as np
from PIL import Image

GAPS=[
 [[(54,120),(66,113),(79,113),(87,99),(92,106),(84,123),(64,139),(43,151)],[(123,119),(139,121),(150,141),(147,147),(134,136)]],
 [[(27,145),(45,125),(62,120),(74,103),(89,97),(87,115),(72,130),(47,147)],[(123,109),(143,125),(160,144),(166,155),(151,146),(137,132)]],
 [[(22,125),(38,111),(56,106),(73,91),(84,85),(86,100),(69,109),(43,124)],[(118,119),(135,119),(151,140),(141,140),(130,130)]],
 [[(37,123),(51,113),(71,105),(84,87),(91,100),(75,115),(56,132),(39,139)],[(124,112),(139,124),(151,142),(138,140)]],
 [[(48,121),(61,110),(76,103),(90,90),(94,109),(78,122),(60,140),(46,148)],[(125,119),(142,130),(155,146),(140,143)]],
 [[(47,121),(62,113),(75,101),(87,91),(92,109),(78,125),(58,144),(40,155)],[(126,118),(142,131),(154,147),(140,142)]]]
MOTION='village-character-dancer.webp'
STILL='village-still-dancer.webp'
EXPECTED={MOTION:'cc31142effb1413c0c34af081773fd64b5d66091f3170762aae70917e50ba84c',STILL:'f9639d88f0ec64c257d015bfbcb599e80c347a6468f93aec5f4a0330dae3eac2'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def clean_frame(a,k):
    rgb=a[:,:,:3];al=a[:,:,3];b=al>20
    R,G,B=rgb.astype(float).transpose(2,0,1);c=R-B
    pale=(R>212)&(G>203)&(B>193)&(c<33)
    chroma=(c>38)|(G<180)|(B<165)
    dist=cv2.distanceTransform(b.astype('uint8'),cv2.DIST_L2,5)
    mask=np.full(b.shape,cv2.GC_PR_FGD,dtype='uint8');mask[~b]=cv2.GC_BGD
    mask[pale&b]=cv2.GC_PR_BGD;mask[b&chroma&(dist>1)]=cv2.GC_FGD
    mask[pale&(dist<2.5)]=cv2.GC_BGD
    cv2.setRNGSeed(42)
    cv2.grabCut(rgb.copy(),mask,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),4,cv2.GC_INIT_WITH_MASK)
    fg=np.isin(mask,[1,3]);out=a.copy();out[:,:,3][~fg]=0
    Y,X=np.indices(b.shape);region=np.zeros(b.shape,np.uint8)
    for poly in GAPS[k]:cv2.fillPoly(region,[np.array(poly,np.int32)],1)
    hair=(Y<75)&((X>112)|((Y<25)&(X>60)))
    hairmatte=(R>211)&(G>193)&(B>183)&(c<36)
    out[:,:,3][(hair&hairmatte)|((region>0)&pale)]=0
    if k==1:
        wedges=np.zeros(b.shape,np.uint8)
        for poly in [[(20,145),(28,146),(44,145),(38,150),(30,156)],[(133,128),(158,146),(160,161),(148,148),(139,140)]]:
            cv2.fillPoly(wedges,[np.array(poly,np.int32)],1)
        out[:,:,3][(wedges>0)&(R>195)&(G>185)&(B>177)&(c<42)]=0
    n,l,stats,_=cv2.connectedComponentsWithStats((out[:,:,3]<=16).astype('uint8'),8)
    for i in range(1,n):
        if stats[i,4]<=8 and stats[i,0]>0 and stats[i,1]>0:
            q=(l==i)&b;out[:,:,3][q]=al[q]
    n,l,stats,_=cv2.connectedComponentsWithStats((out[:,:,3]>16).astype('uint8'),8)
    keep=[i for i in range(1,n) if stats[i,4]>=7];out[:,:,3][~np.isin(l,keep)]=0
    return out

def correct_dancer(root,manifest):
    root=Path(root)
    for name,digest in EXPECTED.items():assert sha(root/name)==digest,name
    frames=[];durations=[];records=[]
    review=Image.new('RGB',(203*6,320*2),'#365b42')
    with Image.open(root/MOTION) as im:
        assert im.size==(203,320) and im.n_frames==6 and im.info['loop']==0
        for k in range(6):
            im.seek(k);im.load();durations.append(im.info['duration'])
            a=np.array(im.convert('RGBA'));out=clean_frame(a,k)
            assert np.array_equal(out[:,:,:3],a[:,:,:3]),'RGB changed'
            assert np.all(out[:,:,3]<=a[:,:,3]),'Unexpected added opacity'
            removed=int(np.count_nonzero((a[:,:,3]>20)&(out[:,:,3]<=20)))
            kept=int(np.count_nonzero(out[:,:,3]>20));before=int(np.count_nonzero(a[:,:,3]>20))
            assert 0<removed and kept>=before*.70,(k,removed,kept,before)
            records.append({'frame':k,'removed_matte_pixels':removed,'retained_visible_pixels':kept})
            frames.append(Image.fromarray(out))
            for row,fr in enumerate([Image.fromarray(a),frames[-1]]):
                bg=Image.new('RGBA',im.size,'#365b42');bg.alpha_composite(fr)
                review.paste(bg.convert('RGB'),(203*k,320*row))
    assert durations==[180,150,180,180,150,180],durations
    frames[0].save(root/MOTION,save_all=True,append_images=frames[1:],duration=durations,loop=0,quality=91,alpha_quality=100,method=6,lossless=False)
    frames[0].save(root/STILL,quality=92,alpha_quality=100,method=6)
    with Image.open(root/MOTION) as im:
        assert im.n_frames==6 and im.size==(203,320) and im.info['loop']==0
        for k in range(6):
            im.seek(k);im.load()
            assert im.info['duration']==durations[k]
            assert np.array_equal(np.asarray(im.convert('RGBA'))[:,:,3],np.asarray(frames[k])[:,:,3]),k
    with Image.open(root/STILL) as im:
        assert np.array_equal(np.asarray(im.convert('RGBA'))[:,:,3],np.asarray(frames[0])[:,:,3])
    assert (root/MOTION).stat().st_size<120000 and (root/STILL).stat().st_size<30000
    manifest['dancer_alpha_revision']={'method':'matte-only correction of original six poses','source_assets_sha256':EXPECTED,'frames':records,'durations_ms':durations}
    for name in EXPECTED:
        manifest['assets'][name]={'sha256':sha(root/name),'bytes':(root/name).stat().st_size}
    review.save('dancer-alpha-review.jpg',quality=96)
    print('DANCER_ALPHA_PASS',records,manifest['assets'][MOTION],manifest['assets'][STILL])
