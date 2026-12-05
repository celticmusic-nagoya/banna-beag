"""Reproduce rejected local lower-leg extraction trial. Never installs or publishes.
Usage: python scripts/feet_completion_trial.py approved-v25.zip approved-reference.png trial-output
Pillow required. Exact baseline and reference are mandatory; reference not committed.
"""
import hashlib,io,sys,zipfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    baseline,reference,out=map(Path,sys.argv[1:4])
    assert sha(baseline.read_bytes())=='8b9108158804fd644040eeef107f0475df34cccdeb86c213eac4b2854f496ee7'
    assert sha(reference.read_bytes())=='ba28856e5448a5a8494f971f1465f25f605284a169676de04faa4737e5df1b3a'
    assert not out.exists(),'use a fresh output directory'
    out.mkdir()
    z=zipfile.ZipFile(baseline);assert z.testzip() is None
    checks=z.read('SHA256SUMS.txt').decode().splitlines();assert len(checks)==94
    for line in checks:
        digest,name=line.split('  ',1);assert sha(z.read(name))==digest
    src=Image.open(reference).convert('RGBA');assert src.size==(841,1870)
    def extract(poly):
        box=(min(x for x,y in poly),min(y for x,y in poly),max(x for x,y in poly)+1,max(y for x,y in poly)+1)
        im=src.crop(box);m=Image.new('L',im.size)
        ImageDraw.Draw(m).polygon([(x-box[0],y-box[1]) for x,y in poly],fill=255)
        im.putalpha(m.filter(ImageFilter.GaussianBlur(.55)));return im
    f=extract([(32,1653),(93,1653),(93,1695),(87,1725),(81,1757),(77,1774),(82,1788),(99,1801),(113,1814),(119,1826),(116,1835),(97,1840),(72,1838),(55,1830),(48,1823),(47,1792),(44,1767),(37,1758),(34,1720),(29,1680)])
    b=extract([(490,1757),(520,1755),(524,1772),(542,1788),(549,1801),(550,1821),(541,1829),(521,1829),(499,1824),(483,1813),(480,1803),(486,1783)])
    b2=extract([(552,1741),(582,1741),(583,1767),(586,1786),(603,1802),(619,1815),(619,1826),(608,1831),(588,1831),(570,1826),(548,1817),(548,1805),(552,1786)])
    for k in ['fiddle','bodhran']:
        im=Image.open(io.BytesIO(z.read('assets/village-still-'+k+'.webp'))).convert('RGBA')
        result=Image.new('RGBA',(im.width,400 if k=='fiddle' else 390))
        if k=='fiddle':
            leg=f.resize((65,110),Image.Resampling.LANCZOS)
            leg2=ImageEnhance.Brightness(f).enhance(.88).resize((59,100),Image.Resampling.LANCZOS)
            result.alpha_composite(leg2,(153,285));result.alpha_composite(leg,(84,289))
        else:
            result.alpha_composite(b.resize((46,71),Image.Resampling.LANCZOS),(108,311))
            result.alpha_composite(b2.resize((47,77),Image.Resampling.LANCZOS),(148,305))
        result.alpha_composite(im,(0,0));result.save(out/('bb-feet-'+k+'-trial.png'))
        print('REJECTED_TRIAL',k,sha((out/('bb-feet-'+k+'-trial.png')).read_bytes()))
    print('NON_DEPLOYABLE: manual visual QA failed; preserve only as failure evidence')
if __name__=='__main__':main()
