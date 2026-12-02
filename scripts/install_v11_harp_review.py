"""Install exact unapproved v11 candidate only for PR QA. Fail closed."""
import hashlib, json, os
from pathlib import Path
from zipfile import ZipFile

assert os.environ.get("GITHUB_EVENT_NAME")=="pull_request", "Unapproved candidate must never enter main build"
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
        data=z.read(name) if name in changed else target.read_bytes()
        assert sha(data)==digest, f"Candidate/base mismatch: {name}"
    for name in changed: Path(name).write_bytes(z.read(name))
    manifest=json.loads(Path("layered-release-manifest.json").read_text())
    assert manifest["v12_distance_candidate"]["status"]=="not_adopted"
    print("V12_CANDIDATE_EXACT: 77 checks, draft PR QA only")
