"""Dancer R03: scoped knee correction review only, exact R02 baseline."""
import hashlib,json,os,re,shutil
from pathlib import Path
from PIL import Image
import numpy as np
BASE='abef1ff96acd2cda2373d47625b873feab1c6fa6'
DIGEST='1fac7cdae233418b9d31ff9a27f690acb24dc55048341d21b69fadbe17b50941'
OLD='f65d83df05220689f6b3f48b0ad91910e0048a12d59f06698d000fe2d9f96fd0'
NEW='d95830c541f3d03edbdb5b872c372e69cb198a4f52ba5a71b335670429dc49e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(p):
    frames=[];times=[]
    with Image.open(p) as im:
        assert im.size==(300,384)
        for i in range(im.n_frames):
            im.seek(i);im.load();frames.append(np.asarray(im.convert('RGBA')).copy());times.append(im.info['duration'])
    return frames,times
def main():
    assert os.environ.get('GITHUB_EVENT_NAME')=='pull_request','R03 requires explicit adoption'
    A=Path('assets');hp=Path('index.html');mp=Path('layered-release-manifest.json')
    paths=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(A.glob('*.webp'))+[A/'og-banna-beag-v22.jpg']
    before={str(p):sha(p) for p in paths};assert len(before)==101
    assert hashlib.sha256(''.join(f'{v}  {k}\n' for k,v in before.items()).encode()).hexdigest()==DIGEST
    m=json.loads(mp.read_text());a=json.loads(Path('scripts/dancer_r02_adoption.json').read_text())
    assert m['dancer_r02_review']['status']=='approved' and m['dancer_r02_review']['adoption']==a
    old=A/'village-character-dancer-r02.webp';new=Path('review-inputs/dancer-r03.webp');dest=A/'village-character-dancer-r03.webp'
    assert sha(old)==OLD and sha(new)==NEW and new.stat().st_size==776554 and not dest.exists()
    orig,ot=decode(old);frames,nt=decode(new)
    assert len(orig)==len(frames)==46 and ot==nt and sum(nt)==2700
    yy,xx=np.indices((384,300));support=(orig[0][:,:,3]==255)&(yy>=335)&(xx<99)&(xx>=74)
    for i,f in enumerate(frames):
        al=f[:,:,3];ys,xs=np.where(al>32)
        assert al.min()==0 and al.max()==255 and xs.min()>0 and ys.min()>0 and xs.max()<299 and ys.max()<383,i
        if not 30<=i<38:assert np.array_equal(al,orig[i][:,:,3]),i
        else:
            assert np.array_equal(al[:221],orig[0][:221,:,3]),i
            assert np.all(al[support]==255),i
    shutil.copyfile(new,dest)
    def swap(tag):
        assert tag[0].count('assets/'+old.name)==1
        return tag[0].replace('assets/'+old.name,'assets/'+dest.name)
    h,n=re.subn(r'<img\b[^>]*data-character="dancer"[^>]*>',swap,hp.read_text());assert n==1
    hp.write_text(h)
    assert all(sha(Path(k))==v for k,v in before.items() if k!='index.html')
    assert m['characters']['dancer']['motion']==old.name
    m['characters']['dancer']['motion']=dest.name
    m['assets'][dest.name]={'sha256':NEW,'bytes':dest.stat().st_size}
    m['dancer_r03_review']={'status':'review','base':BASE,'base_nonmanifest_sha256':DIGEST,'source_sha256':OLD,'candidate_sha256':NEW,'candidate_bytes':dest.stat().st_size,'frames':46,'duration_ms':2700,'corrected_frames_1based':list(range(31,39)),'scope':'rounded knee and reduced bend in eight cels; other 38 input poses, original art, CSS and controller retained'}
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('DANCER_R03_REVIEW',json.dumps(m['dancer_r03_review']))
if __name__=='__main__':main()
