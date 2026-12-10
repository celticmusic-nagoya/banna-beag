"""R25 release builder. Exact R02 baseline and reviewed R25 bytes required; approved provenance only on authorized branch/main."""
from pathlib import Path
import hashlib,json,os,re,shutil,sys
from PIL import Image
import numpy as np
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BASE_SUMS='1be32090bf873a774b25b28b80e82169118229af22495a7599d4bdcd4b77e225'
FINAL_SUMS='a8a4a40db9e16670c42aa7d925390a45ce4e40cf0b831b87ce20bcd69bb591d2'
FINAL_INDEX='d43c616d88501c15b938c2a9bb0db7151bbfb33f806ef3fa191ba47891d5a10e'
FINAL_MANIFEST='cef16e2e3ff16d7b355c6b39c36c4b14fbc54ad0331bcb4eb471a3b9ebe7370e'
ASSETS={'village-character-dancer-r25.webp': {'sha256': 'd60582c6291bc4650c377d700a6d64f66c75354682be8a6adc7898a9615b1d6d', 'bytes': 677230}, 'village-still-dancer-r25.webp': {'sha256': '8b12bb23d31b68f0c233d3f63edccf258e011740583c026fa4ab468c10defd55', 'bytes': 54640}, 'village-dancer-poster-patch-r25.webp': {'sha256': 'c37ca6e4f90b304fc7693fe85d41550a6c9119d594acb061b1bea36df20cb085', 'bytes': 30254}, 'village-portrait-dancer-poster-patch-r25.webp': {'sha256': 'df6fdc066c2404a6ff7dc47f7c3a65806c0561df6e6ee3879399080b53a74917', 'bytes': 24106}}
REVIEW={'status': 'local-review-not-approved', 'base': 'abef1ff96acd2cda2373d47625b873feab1c6fa6', 'previous_character': {'rect': [849, 275, 342, 438], 'motion': 'village-character-dancer-r02.webp', 'still': 'village-still-dancer.webp', 'source_sha256': '0cedbed04f01c2637710efcd9896b3d0eec1fd45afc445c12fc9a49a0ef8906f', 'frames': 46}, 'dimensions': [384, 416], 'frames': 34, 'duration_ms': 3060, 'placement_css': '.layered-village [data-character="dancer"]{left:46.0047833%!important;top:29.2242000%!important;width:26.1817600%!important;height:50.4250500%!important;}\n@media(max-width:760px){.layered-village [data-character="dancer"]{left:26.0926267%!important;top:44.8148000%!important;width:51.9111680%!important;height:37.4753167%!important;}}\n', 'effective_rects_rounded_native': {'pc': [769, 275, 438, 474], 'phone': [235, 605, 467, 506]}, 'historical_rects_note': 'pre-R25 responsive revision fields are historical; effective CSS above is authoritative for candidate', 'poster_patches': {'pc': {'layout': 'pc', 'bbox': [862, 278, 1079, 721], 'poster_size': [1672, 941], 'changed_pixels': 51628, 'unchanged_outside_mask': True, 'patch_bytes': 30254, 'patch_sha': 'c37ca6e4f90b304fc7693fe85d41550a6c9119d594acb061b1bea36df20cb085', 'old_roi_mae_to_live': 44.60949877639808, 'new_roi_mae_to_live': 0.37535877216834346}, 'phone': {'layout': 'phone', 'bbox': [235, 430, 405, 771], 'poster_size': [640, 960], 'changed_pixels': 31927, 'unchanged_outside_mask': True, 'patch_bytes': 24106, 'patch_sha': 'df6fdc066c2404a6ff7dc47f7c3a65806c0561df6e6ee3879399080b53a74917', 'old_roi_mae_to_live': 42.59675580885577, 'new_roi_mae_to_live': 0.7780797895659798}}, 'shadow': 'original shared layers retained; physical contact and dynamic shadow unresolved'}
CSS='<style>.layered-village [data-character="dancer"]{left:46.0047833%!important;top:29.2242000%!important;width:26.1817600%!important;height:50.4250500%!important;}\n@media(max-width:760px){.layered-village [data-character="dancer"]{left:26.0926267%!important;top:44.8148000%!important;width:51.9111680%!important;height:37.4753167%!important;}}\n.layered-village .r23-poster-patch{position:absolute;display:block;pointer-events:none;left:51.55502392%;top:29.54303932%;width:12.97846890%;height:47.07757705%;}.layered-village .r23-poster-patch img{width:100%;height:100%;display:block}.layered-village .village-poster[hidden]+.r23-poster-patch{display:none!important}@media(max-width:760px){.layered-village .r23-poster-patch{left:36.71875000%;top:44.79166667%;width:26.56250000%;height:35.52083333%;}}</style>'
TAG='<picture aria-hidden="true" class="r23-poster-patch"><source media="(max-width:760px)" srcset="assets/village-portrait-dancer-poster-patch-r25.webp"><img alt="" src="assets/village-dancer-poster-patch-r25.webp"></picture>'

def checks(r):
    lines=(r/'SHA256SUMS.txt').read_text().splitlines()
    d={k:v for v,k in (l.split('  ',1) for l in lines)}
    assert len(d)==len(lines) and all(sha(r/k)==v for k,v in d.items())
    assert {str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()}==set(d)|{'SHA256SUMS.txt'}
    return d

ADOPTION_SHA='c3b3cd3c6c5508b7fd3dc92f9109c9f90e7cffdb0f2ac07e23e8e0f30a3d7d36'
APPROVED_MANIFEST='81dfdcc2bba92c085e81d731931150839cbd2d161efa446bad89c5c332978bc4'
APPROVED_SUMS='9b1c9276da48e2febdc9bc752b387ab005665bc8652951c14f8dcaf65535f644'
def adoption():
    path=Path('scripts/dancer_r25_adoption.json')
    assert sha(path)==ADOPTION_SHA, 'R25 adoption record mismatch'
    return json.loads(path.read_text())

def validate(r,approved=False):
    assert sha(r/'SHA256SUMS.txt')==(APPROVED_SUMS if approved else FINAL_SUMS)
    d=checks(r);assert len(d)==106
    assert d['index.html']==FINAL_INDEX and d['layered-release-manifest.json']==(APPROVED_MANIFEST if approved else FINAL_MANIFEST)
    for n,meta in ASSETS.items():
        assert d['assets/'+n]==meta['sha256'] and (r/'assets'/n).stat().st_size==meta['bytes']
    with Image.open(r/'assets/village-character-dancer-r25.webp') as im:
        assert im.format=='WEBP' and im.n_frames==34 and im.size==(384,416) and im.info['loop']==0
        ts=[]
        for i in range(im.n_frames):
            im.seek(i);im.load();ar=np.asarray(im.convert('RGBA'));a=ar[:,:,3];y,x=np.where(a>32)
            assert a.min()==0 and x.min()>0 and y.min()>0 and x.max()<383 and y.max()<415
            ts.append(im.info['duration'])
            if i==0:
                with Image.open(r/'assets/village-still-dancer-r25.webp') as still:s=np.asarray(still.convert('RGBA'))
                assert np.array_equal(a,s[:,:,3]) and np.array_equal(ar[a>0],s[a>0])
        assert sum(ts)==3060
    if approved:
        m=json.loads((r/'layered-release-manifest.json').read_text())
        assert m['dancer_r25_review']['status']=='approved' and m['dancer_r25_review']['adoption']==adoption()
    print('R25_EXACT_'+('APPROVED' if approved else 'REVIEW')+'_RELEASE: 106 checksums; 34 frames; 3060ms; still matches first frame')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF') in ('review/dancer-r25','review/bb-seo-r27','review/adopt-curragh-r28','review/adopt-curragh-r29','review/gsc-verification-r30') and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main, 'R25 unauthorized build context'
    record=adoption()
    r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:validate(r,approved=True);return
    assert sha(r/'SHA256SUMS.txt')==BASE_SUMS, 'Approved baseline SHA256SUMS differs'
    old=checks(r);assert len(old)==102
    for n,meta in ASSETS.items():
        p=Path('review-inputs')/n;q=r/'assets'/n
        assert not q.exists() and sha(p)==meta['sha256'] and p.stat().st_size==meta['bytes']
        shutil.copyfile(p,q)
    hp=r/'index.html';h=hp.read_text()
    def swap(m):
        t=m[0];assert t.count('assets/village-still-dancer.webp')==2 and t.count('assets/village-character-dancer-r02.webp')==1
        return t.replace('assets/village-still-dancer.webp','assets/village-still-dancer-r25.webp').replace('assets/village-character-dancer-r02.webp','assets/village-character-dancer-r25.webp')
    h,n=re.subn(r'<img\b[^>]*data-character="dancer"[^>]*>',swap,h);assert n==1
    h,n=re.subn(r'(<picture class="village-poster">.*?</picture>)',lambda m:m[0]+TAG,h,count=1,flags=re.S);assert n==1
    hp.write_text(h.replace('</head>',CSS+'</head>',1))
    mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text());assert m['characters']['dancer']==REVIEW['previous_character'] and m['dancer_r02_review']['status']=='approved'
    m['characters']['dancer'].update(motion='village-character-dancer-r25.webp',still='village-still-dancer-r25.webp',frames=34,rect=[769,275,438,474])
    for n,meta in ASSETS.items():m['assets'][n]=meta
    m['dancer_r25_review']=REVIEW
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    assert {k for k,v in old.items() if sha(r/k)!=v}=={'index.html','layered-release-manifest.json'}
    d={str(p.relative_to(r)):sha(p) for p in r.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
    (r/'SHA256SUMS.txt').write_text(''.join(f'{d[k]}  {k}\n' for k in sorted(d)))
    validate(r)
    m['dancer_r25_review']=dict(REVIEW,status='approved',adoption=record)
    mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    d['layered-release-manifest.json']=sha(mp)
    (r/'SHA256SUMS.txt').write_text(''.join(f'{d[k]}  {k}\n' for k in sorted(d)))
    validate(r,approved=True)
if __name__=='__main__':main()
