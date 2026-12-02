"""Install verified v12 source assets for the explicitly approved v13 release."""
import hashlib, json, os, re
from pathlib import Path
from zipfile import ZipFile
from PIL import Image, ImageSequence
from refine_v15_layers import AMBIENT_CONTROLLER

approval=json.loads(Path("scripts/v13_adoption.json").read_text())
assert approval["version"]=="v13" and approval["status"]=="approved"
assert approval["source_archive_sha256"]=="9112584a0f0a3f2737b7a646a087a786ac579c1b8762ee27e74d5233c7ad33c1"
event=os.environ.get("GITHUB_EVENT_NAME")
assert event=="pull_request" or (event in ("push","workflow_dispatch") and os.environ.get("GITHUB_REF")=="refs/heads/main"), "Only PR QA or main QA may build approved release"
p=Path("banna-v12-distance-patch.zip")
assert p.is_file(), "Upload exact candidate ZIP to this draft branch first"
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="9112584a0f0a3f2737b7a646a087a786ac579c1b8762ee27e74d5233c7ad33c1"
changed={"assets/village-bird-still.webp","assets/village-bird.webp","assets/village-character-flute.webp","assets/village-character-harp.webp","assets/village-character-whistle.webp","assets/village-portrait-poster.webp","assets/village-poster-small.webp","assets/village-poster.webp","assets/village-sheep-still.webp","assets/village-sheep.webp","assets/village-still-flute.webp","assets/village-still-harp.webp","assets/village-still-whistle.webp","index.html","layered-release-manifest.json","style.css"}
with ZipFile(p) as z:
    assert z.testzip() is None
    assert len(z.namelist())==18 and set(z.namelist())==changed|{"SHA256SUMS.txt","candidate-report.json"}
    checks=dict((n,d) for d,n in (l.split("  ",1) for l in z.read("SHA256SUMS.txt").decode().splitlines()))
    assert len(checks)==77 and changed<=checks.keys()
    for name,digest in checks.items():
        target=Path(name)
        assert target.resolve().is_relative_to(Path.cwd())
        # The immutable archive binds all changed entries; unrelated website content
        # remains editable and must not be overwritten by an old release snapshot.
        if name in changed:
            assert sha(z.read(name))==digest, f"Candidate mismatch: {name}"
        elif name.startswith("assets/village-"):
            assert sha(target.read_bytes())==digest, f"Base village art mismatch: {name}"
    for name in changed-{"index.html","style.css"}:
        Path(name).write_bytes(z.read(name))
    # Apply only the approved village-specific changes to the freshly built HTML/CSS.
    # Do not replace the entire site or reset event/news changes made after v12.
    h=Path("index.html"); c=Path("style.css")
    html=h.read_text(); css=c.read_text()
    archived_html=z.read("index.html").decode(); archived_css=z.read("style.css").decode()
    def unique(pattern,source):
        matches=re.findall(pattern,source,flags=re.S)
        assert len(matches)==1, pattern
        return matches[0]
    for tag,attr,keys in [("img","data-character",("whistle","flute","harp")),("button","data-village",("whistle","flute"))]:
        for key in keys:
            pattern=rf'<{tag}\b[^>]*\b{attr}="{key}"[^>]*>'
            old=unique(pattern,html); new=unique(pattern,archived_html)
            style=unique(r'\bstyle="([^"]+)"',new)
            updated,n=re.subn(r'\bstyle="[^"]+"',lambda _:f'style="{style}"',old)
            assert n==1
            html=html.replace(old,updated,1)
    wildlife=unique(r'<div class="village-wildlife" aria-hidden="true">.*?</div>',archived_html)
    anchor='<div class="village-fairy-lane">'
    assert html.count(anchor)==1 and 'class="village-wildlife"' not in html
    html=html.replace(anchor,wildlife+anchor,1)
    scripts=[s for s in re.findall(r'<script(?:\s[^>]*)?>.*?</script>',archived_html,flags=re.S) if "[data-ambient]" in s]
    assert len(scripts)==1 and html.count("</body>")==1 and "[data-ambient]" not in html
    html=html.replace("</body>",AMBIENT_CONTROLLER+"</body>",1)
    old='.layered-village [data-character="harp"]{left:-1.3333%!important;top:39.8519%!important;width:27.2222%!important;height:26.0000%!important}'
    new='.layered-village [data-character="harp"]{left:0.0000%!important;top:39.9259%!important;width:30.0000%!important;height:29.4815%!important}'
    assert css.count(old)==1 and new in archived_css
    css=css.replace(old,new,1)
    marker="/* v12 distance and ambient wildlife candidate */"
    assert archived_css.count(marker)==1 and marker not in css
    # Retain the pinned character registration, but use the maintained wildlife CSS.
    registration, separator, _ = archived_css[archived_css.index(marker):].partition(" .village-wildlife{")
    assert separator
    css += "\n" + registration
    html,n=re.subn(r'(<style data-release-css>).*?(</style>)',lambda mt:mt[1]+css+mt[2],html,flags=re.S)
    assert n==1
    h.write_text(html); c.write_text(css)
    print("V12_VILLAGE_OVERLAY: preserved unrelated current site HTML and CSS")
    manifest=json.loads(Path("layered-release-manifest.json").read_text())
    assert manifest["v12_distance_candidate"]["status"]=="not_adopted"
    timings=[180,150,180,180,150,180]
    for name, count, unique, expected in [
        ("character-whistle",6,6,timings),
        ("character-flute",6,6,timings),
        ("character-harp",6,6,timings),
        ("bird",4,2,[180,140,180,140]),
        ("sheep",6,6,[300,280,300,280,300,280])
    ]:
        with Image.open("assets/village-"+name+".webp") as im:
            assert im.n_frames==count and im.info.get("loop")==0, name
            hashes=set()
            durations=[]
            bottoms=set()
            for frame in ImageSequence.Iterator(im):
                rgba=frame.convert("RGBA")
                bbox=rgba.getbbox()
                assert bbox and bbox[0]>0 and bbox[1]>0 and bbox[2]<rgba.width and bbox[3]<rgba.height, (name,bbox)
                hashes.add(sha(rgba.tobytes()))
                durations.append(frame.info.get("duration"))
                bottoms.add(bbox[3])
            assert len(hashes)==unique and durations==expected, name
            if name.startswith("character-"):
                assert len(bottoms)==1, (name,bottoms)
            print("V12_FRAME_PASS",name,count,durations)
    print("V12_SOURCE_EXACT: verified archive entries, base village art, frames/alpha/timing/ground checks")
