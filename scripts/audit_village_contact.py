"""Read-only visual evidence for the composed village; numerical flags are not anatomy verdicts."""
from pathlib import Path
import argparse, hashlib, io, json
from urllib.request import urlopen
from PIL import Image, ImageDraw, ImageOps

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def contained_bbox(box, source_size, rect):
    x,y,w,h=rect
    sw,sh=source_size
    scale=min(w/sw,h/sh)
    dw,dh=sw*scale,sh*scale
    ox,oy=x+(w-dw)/2,y+(h-dh)/2
    return [round(ox+box[0]*scale,2),round(oy+box[1]*scale,2),
            round(ox+box[2]*scale,2),round(oy+box[3]*scale,2)]

def frame_stats(path):
    frames=[]
    with Image.open(path) as im:
        assert im.format=='WEBP'
        size=im.size
        for i in range(im.n_frames):
            im.seek(i)
            im.load()
            a=im.convert('RGBA').getchannel('A')
            mask=a.point(lambda v: 255 if v>=32 else 0)
            b=mask.getbbox()
            assert b, (path,i)
            # A canvas-edge flag is only evidence of possible cropping.
            edges=[b[0]==0,b[1]==0,b[2]==size[0],b[3]==size[1]]
            frames.append({'frame':i,'bbox_alpha32':list(b),'edges_LTRB':edges,
                           'duration_ms':im.info.get('duration',0)})
    return list(size),frames

def panel(canvas, pos, im, label, size):
    x,y=pos
    w,h=size
    d=ImageDraw.Draw(canvas)
    d.rectangle((x,y,x+w-1,y+h-1),fill='#f2eee3',outline='#b0a994')
    d.text((x+8,y+8),label,fill='#263e30')
    im=ImageOps.contain(im,(w-16,h-30),Image.Resampling.LANCZOS)
    if im.mode=='RGBA':
        canvas.paste(im,(x+(w-im.width)//2,y+24+(h-30-im.height)//2),im)
    else:
        canvas.paste(im,(x+(w-im.width)//2,y+24+(h-30-im.height)//2))


def compare_v14(root, out):
    base_url = 'https://celticmusic-nagoya.github.io/banna-beag/assets/'
    sources = {
        'landscape': ('village-poster.webp', (1672, 941), (1300, 465, 1672, 941),
                      'cb0e4ab264af655208583523ad90687d3de3340deac97e4c5d82897c732abd09'),
        'portrait': ('village-portrait-poster.webp', (900, 1350), (595, 790, 900, 1350),
                     '1196310f79082c1a4b35277bba6c41935b5a36da034e0f0bd640219dc4bf4562'),
    }
    for layout, (name, size, box, expected) in sources.items():
        with urlopen(base_url + name, timeout=30) as response:
            content = response.read(1_000_000)
        assert hashlib.sha256(content).hexdigest() == expected, f'Published v14 {name} changed'
        dimensions = (box[2]-box[0]+22, box[3]-box[1]+35)
        sheet = Image.new('RGB', (dimensions[0]*2, dimensions[1]), '#f2eee3')
        for i, (label, source) in enumerate([('Published v14', io.BytesIO(content)),
                                              ('Review v15', root / name)]):
            with Image.open(source) as image:
                crop = image.convert('RGB').resize(size, Image.Resampling.LANCZOS).crop(box)
                panel(sheet, (i*dimensions[0], 0), crop, label, dimensions)
        sheet.save(out / f'{layout}-chair-comparison.png')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--release',type=Path,default=Path('release'))
    parser.add_argument('--out',type=Path,default=Path('village-visual-review'))
    parser.add_argument('--compare-v14', action='store_true')
    args=parser.parse_args()
    root=args.release/'assets'; out=args.out;out.mkdir(parents=True,exist_ok=True)
    if args.compare_v14:
        compare_v14(root, out)
    manifest=args.release/'layered-release-manifest.json'
    m=json.loads(manifest.read_text())
    chars=m['characters'];assert len(chars)==11
    geometry=m['v13_depth_candidate']
    layouts={'landscape':((1672,941),'village-poster-v16.webp',geometry['landscape']),
             'portrait':((900,1350),'village-portrait-poster.webp',geometry['portrait'])}
    if 'r04_feet_review' in m:
        revised=m['r04_feet_review'];chars={k:dict(v) for k,v in chars.items()}
        for key in ('fiddle','bodhran'):
            chars[key]['motion']='assets/village-character-'+key+'-r04.webp'
            chars[key]['still']='assets/village-still-'+key+'-r04.webp'
        layouts={name:(size,'village-portrait-poster-r04.webp' if name=='portrait' else 'village-poster-r04.webp',dict(rects,**revised['rects'][name])) for name,(size,poster,rects) in layouts.items()}
    r25=m.get('dancer_r25_review')
    if r25:
        for name,(_,_,rects) in layouts.items():
            rects['dancer']=r25['effective_rects_rounded_native']['pc' if name=='landscape' else 'phone']
    report={'manifest_sha256':digest(manifest),'source':'exact assembled release',
            'interpretation':'Edge flags and bottom motion are diagnostics only; human visual review required.',
            'characters':{}}
    for key,c in chars.items():
        motion=root/Path(c['motion']).name;still=root/Path(c['still']).name
        size,frames=frame_stats(motion)
        ss,sf=frame_stats(still)
        assert len(sf)==1 and ss==size
        r={'motion_sha256':digest(motion),'still_sha256':digest(still),'source_size':size,
           'frames':frames,'still':sf[0],
           'bottom_edge_frames':sum(f['edges_LTRB'][3] for f in frames),
           'bottom_range_px':max(f['bbox_alpha32'][3] for f in frames)-min(f['bbox_alpha32'][3] for f in frames),
           'layouts':{}}
        for name,(scene_size,poster_name,rects) in layouts.items():
            rect=rects[key]
            b=contained_bbox(sf[0]['bbox_alpha32'],size,rect)
            r['layouts'][name]={'rect':rect,'still_alpha_bbox_scene':b,'scene_size':list(scene_size)}
        report['characters'][key]=r
        # All animation frames on a neutral background, with alpha boundaries retained.
        cell=(200,230); cols=min(6,len(frames));rows=(len(frames)+cols-1)//cols
        sheet=Image.new('RGB',(cols*cell[0],rows*cell[1]),'#e5e0d5')
        with Image.open(motion) as im:
            for i,f in enumerate(frames):
                im.seek(i)
                panel(sheet,((i%cols)*cell[0],(i//cols)*cell[1]),im.convert('RGBA'),
                      f"{key} {i+1} / {f['duration_ms']}ms",cell)
        sheet.save(out/f'{key}-frames.png')
    for name,(scene_size,poster_name,rects) in layouts.items():
        with Image.open(root/poster_name) as im:
            poster=im.convert('RGBA')
        if r25:
            key='pc' if name=='landscape' else 'phone'
            patch=r25['poster_patches'][key]
            patch_name='village-dancer-poster-patch-r25.webp' if key=='pc' else 'village-portrait-dancer-poster-patch-r25.webp'
            assert poster.size==tuple(patch['poster_size'])
            assert digest(root/patch_name)==patch['patch_sha']
            with Image.open(root/patch_name) as overlay:
                poster.alpha_composite(overlay.convert('RGBA'),dest=tuple(patch['bbox'][:2]))
        poster=poster.convert('RGB').resize(scene_size,Image.Resampling.LANCZOS)
        poster.save(out/f'{name}-overview.png')
        sheet=Image.new('RGB',(3*340,4*300),'#e5e0d5')
        for i,(key,rect) in enumerate(rects.items()):
            x,y,w,h=rect
            box=(max(0,x-int(w*.28)),max(0,y+int(h*.35)),min(scene_size[0],x+w+int(w*.28)),min(scene_size[1],y+h+int(h*.2)))
            assert box[2]>box[0] and box[3]>box[1],(key,box)
            panel(sheet,((i%3)*340,(i//3)*300),poster.crop(box),key,(340,300))
        sheet.save(out/f'{name}-seating-context.png')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    for key,r in report['characters'].items():
        print('VILLAGE_CONTACT',key,'frames',len(r['frames']),'bottom_edge_frames',r['bottom_edge_frames'],'bottom_range_px',r['bottom_range_px'])
    print('VILLAGE_CONTACT_AUDIT_COMPLETE',len(chars),'characters; manual review required')

if __name__=='__main__':
    main()
