"""BB-SEO-01: offline review only; never modifies the approved release."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

BASE_SUMS = '57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c'
BASE_INDEX = '4e4d4e473526d1066c7515d9c3a2088935417ffb20cf8488471ffea43863592c'
TITLE = 'Banna Beag | 名古屋のアイリッシュ音楽サークル・セッション'
DESCRIPTION = 'Banna Beagは名古屋のアイリッシュ音楽コミュニティ。楽器を持ち寄るセッションやイベント出演を通じてアイルランドの伝統音楽を楽しんでいます。初心者も聴くだけの参加も歓迎です。'
CHANGES = (
    ('Banna Beag | 名古屋のアイリッシュ音楽コミュニティ', TITLE, 2),
    ('名古屋のアイリッシュ音楽コミュニティ Banna Beag。セッションやイベント出演を通じて、アイルランドの伝統音楽を楽しんでいます。', DESCRIPTION, 1),
    ('楽器を持ち寄り、みんなで曲を演奏する。それがアイリッシュセッションです。', 'アイリッシュセッションは、楽器を持ち寄り、アイルランドの伝統曲を一緒に奏でる場です。曲の進め方や演奏のスタイルには、セッションごとの慣習があります。', 1),
    ('<h3>楽器を持ち寄って</h3><p>フィドルやフルートなど、さまざまな楽器で<span class="phrase">アイルランドの伝統曲</span>を演奏します。</p>', '<h3>セッションごとの慣習</h3><p>ギターやバウロンなどの伴奏楽器は、一人ずつの演奏が好まれる場もあります。初めて訪れるセッションでは、その場の慣習を知ることも大切です。</p>', 1),
    ('<h3>初めての方も歓迎</h3><p>楽器を始めたばかりの方も、聴くだけの参加も歓迎です。</p>', '<h3>楽器も、経験も、自由に。</h3><p>Banna Beagでは、楽器の種類や、同じ楽器を演奏する人数に制限を設けていません。ギターが何本集まっても、アイリッシュ音楽では馴染みのない楽器でも歓迎します。</p><p>お互いの音を聴き合いながら、誰もが気軽に音楽を楽しめる場所を。そんな思いからBanna Beagは生まれました。</p>', 1),
    ('<p>Banna Beagは、名古屋の<span class="phrase">アイリッシュ音楽</span>コミュニティです。</p>', '<p>Banna Beagは、名古屋の<span class="phrase">アイリッシュ音楽</span>コミュニティです。楽器や経験を問わず、誰もがアイリッシュ音楽を楽しめる場をつくっています。</p>', 1),
    ('<p lang="en">An Irish traditional music community in Nagoya, Japan.</p>', '<p lang="en">An Irish traditional music community in Nagoya, Japan, welcoming all instruments and experience levels.</p>', 1),
    ('<p>楽器を持っての参加も、聴くだけの参加も歓迎です。</p>', '<p>どんな楽器でも、初めての方でも歓迎です。演奏せず、音楽を聴くだけの参加もどうぞ。</p>', 1),
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    source, target = map(Path, sys.argv[1:3])
    if target.exists():
        raise SystemExit('Review output must not already exist')
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        sums = z.read('SHA256SUMS.txt')
        assert sha(sums) == BASE_SUMS
        checks = dict((n, d) for d, n in (l.split('  ', 1) for l in sums.decode().splitlines()))
        assert len(checks) == 106 and checks['index.html'] == BASE_INDEX
        assert set(z.namelist()) == set(checks) | {'SHA256SUMS.txt'}
        data = {n: z.read(n) for n in checks}
        assert all(sha(data[n]) == d for n, d in checks.items())
    h = data['index.html'].decode()
    for old, new, count in CHANGES:
        assert h.count(old) == count, old
        h = h.replace(old, new)
    data['index.html'] = h.encode()
    assert all(sha(data[n]) == d for n, d in checks.items() if n != 'index.html')
    target.mkdir(parents=True)
    for name, content in data.items():
        p = target / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    # Candidate only. Approved manifest remains untouched; never eligible for release.
    new_sums = ''.join(f'{sha(data[n])}  {n}\n' for n in checks).encode()
    (target / 'SHA256SUMS.txt').write_bytes(new_sums)
    print(json.dumps({'status':'review-only','base_sums_sha256':BASE_SUMS,'candidate_sums_sha256':sha(new_sums),'candidate_index_sha256':sha(data['index.html']),'unchanged_files':105,'changed_files':['index.html','SHA256SUMS.txt'],'analytics':'not configured','publication':'prohibited'}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
