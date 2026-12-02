"""Install exact unapproved v11 candidate only for PR QA. Fail closed."""
import hashlib, json, os
from pathlib import Path
from zipfile import ZipFile

assert os.environ.get("GITHUB_EVENT_NAME")=="pull_request", "Unapproved candidate must never enter main build"
p=Path("banna-v11-harp-budget-patch.zip")
assert p.is_file(), "Upload exact candidate ZIP to this draft branch first"
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="bb4d4f9f4a7cc243ad20b4bf360c85f4326343b36ecee69d7cfc1e64ce1259c7"
changed={"assets/village-character-harp.webp","assets/village-still-harp.webp","assets/village-poster.webp","assets/village-poster-small.webp","assets/village-portrait-poster.webp","index.html","style.css","layered-release-manifest.json"}
with ZipFile(p) as z:
    assert z.testzip() is None
    assert len(z.namelist())==10 and set(z.namelist())==changed|{"SHA256SUMS.txt","candidate-report.json"}
    checks=dict((n,d) for d,n in (l.split("  ",1) for l in z.read("SHA256SUMS.txt").decode().splitlines()))
    assert len(checks)==73 and changed<=checks.keys()
    for name,digest in checks.items():
        target=Path(name)
        assert target.resolve().is_relative_to(Path.cwd())
        data=z.read(name) if name in changed else target.read_bytes()
        assert sha(data)==digest, f"Candidate/base mismatch: {name}"
    for name in changed: Path(name).write_bytes(z.read(name))
    manifest=json.loads(Path("layered-release-manifest.json").read_text())
    assert manifest["v11_harp_candidate"]["status"]=="not_adopted"
    print("V11_CANDIDATE_EXACT: 73 checks, draft PR QA only")
