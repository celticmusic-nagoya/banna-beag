"""R02 dancer release. Preserve exact R04 and pin approved motion bytes."""
from pathlib import Path
import hashlib,json,os,re,shutil
from PIL import Image
import numpy as np
BASE='213d5dd31b4677c5d4cb16110a9933c5878b2ec2'
DIGEST='235a96c066354e62c75135e80ceec69ce71352d1788586cebc489a6aac9654f3'
MOTION='f65d83df05220689f6b3f48b0ad91910e0048a12d59f06698d000fe2d9f96fd0'
SOURCE='369f3a49cccbacede5be80ce35953773967619a6078a0798de007935b99ed484'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def frames(p):
    data=[];times=[]
    with Image.open(p) as im:
        assert im.size==(300,384) and im.format=='WEBP'
        for i in range(im.n_frames):
            im.seek(i);im.load();data.append(np.asarray(im.convert('RGBA')).copy());times.append(im.info['duration'])
    return data,times
def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    assert event=='pull_request' or (event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main')
    approval_path=Path('scripts/dancer_r02_adoption.json')
    approval=json.loads(approval_path.read_text()) if approval_path.is_file() else None
    if event!='pull_request':assert approval is not None
    if approval is not None:
        assert approval['version']=='dancer-R02' and approval['status']=='approved'
        assert approval['base']==BASE and approval['review_head']=='29c06d764424a866c59a94ebabe9ea0c1b5a1f4e'
        assert approval['review_run_id']==47651790686 and approval['review_artifact_id']==15988299655
        assert approval['authorization']=="ok：ダンサーR02を正式採用し、main統合・公開・公開後QAを実行してください。"
    A=Path('assets');hp=Path('index.html');mp=Path('layered-release-manifest.json')
    paths=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(A.glob('*.webp'))+[A/'og-banna-beag-v22.jpg']
    before={str(p):sha(p) for p in paths}
    assert len(before)==100
    assert hashlib.sha256(''.join(f'{v}  {k}\n' for k,v in before.items()).encode()).hexdigest()==DIGEST
    m=json.loads(mp.read_text())
    a=json.loads(Path('scripts/r04_feet_adoption.json').read_text())
    assert m['r04_feet_review']['status']=='approved' and m['r04_feet_review']['adoption']==a
    old=A/'village-character-dancer-v18.webp'
    inp=Path('review-inputs/dancer-r02.webp');dest=A/'village-character-dancer-r02.webp'
    assert sha(old)==SOURCE and sha(inp)==MOTION and inp.stat().st_size==767106
    assert not dest.exists()
    orig,ot=frames(old);new,nt=frames(inp)
    assert len(orig)==18 and len(new)==46 and nt==ot+[60]*28 and sum(nt)==2700
    for i,f in enumerate(new):
        al=f[:,:,3];ys,xs=np.where(al>32)
        assert al.min()==0 and al.max()==255 and xs.min()>0 and ys.min()>0 and xs.max()<299 and ys.max()<383,i
    for i in range(18):assert np.array_equal(orig[i][:,:,3],new[i][:,:,3]),i
    # New planted-foot phrases have unchanged upper-body alpha and support
    # foot alpha, using the original standing frame as exact reference.
    for i in range(30,46):
        assert np.array_equal(new[i][:221,:,3],orig[0][:221,:,3]),i
        # opaque support region below ankle; restrict to unchanged foot
        x=np.arange(300)[None,:];y=np.arange(384)[:,None]
        foot=(orig[0][:,:,3]==255)&(y>=335)&((x<99) if i<38 else (x>=100))
        assert np.all(new[i][:,:,3][foot]==255),i
    shutil.copyfile(inp,dest)
    h=hp.read_text()
    def swap(tag):
        assert tag[0].count('assets/'+old.name)==1
        return tag[0].replace('assets/'+old.name,'assets/'+dest.name)
    h,n=re.subn(r'<img\b[^>]*data-character="dancer"[^>]*>',swap,h);assert n==1
    hp.write_text(h)
    assert all(sha(Path(k))==v for k,v in before.items() if k!='index.html')
    assert m['characters']['dancer']['motion']==old.name
    m['characters']['dancer']['motion']=dest.name
    m['characters']['dancer']['frames']=46
    m['assets'][dest.name]={'sha256':MOTION,'bytes':dest.stat().st_size}
    m['dancer_r02_review']={'status':'review','base':BASE,'base_nonmanifest_sha256':DIGEST,'source_sha256':SOURCE,'candidate_sha256':MOTION,'candidate_bytes':dest.stat().st_size,'frames':46,'duration_ms':2700,'dimensions':[300,384],'scope':'motion URL only, no still/poster/controller/CSS change; originals protected'}
    if approval is not None:
        assert sha(hp)==approval['review_index_sha256'] and sha(dest)==approval['review_motion_sha256']
        assert hashlib.sha256((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8')).hexdigest()==approval['review_manifest_sha256']
        final_files=[Path(x) for x in ('index.html','style.css','robots.txt','sitemap.xml','favicon.svg')]+sorted(Path('.').glob('christmas-2026*.webp'))+sorted(A.glob('*.webp'))+[A/'og-banna-beag-v22.jpg']
        assert len(final_files)==101
        assert hashlib.sha256(''.join(f'{sha(p)}  {p}\n' for p in final_files).encode()).hexdigest()==approval['release_without_manifest_sha256']
        m['dancer_r02_review']['status']='approved'
        m['dancer_r02_review']['adoption']=approval
        print('DANCER_R02_APPROVED_RELEASE_MATCH: exact 101 reviewed non-manifest files')
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('DANCER_R02_REVIEW',json.dumps(m['dancer_r02_review']))
if __name__=='__main__':main()
