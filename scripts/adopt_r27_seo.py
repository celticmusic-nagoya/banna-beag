"""R27 SEO-only adoption. Exact reviewed copy, no analytics or new assets."""
import hashlib
import json
import os
import sys
from pathlib import Path
from adopt_r26_performance import adoption as adoption_r26, verify as verify_r26, INDEX_SHA as BASE_INDEX, MANIFEST_SHA as BASE_MANIFEST, SUMS_SHA as BASE_SUMS

RECORD_SHA = 'ed482ee1c8d8a5d6038f3ba9b015858107bb367229ca2b2f5b2bd08e78a46880'
INDEX_SHA = '80b4205232497b4998b9a5869c11a2ddb4859aa9852a83ea5ec08583b626bf1d'
REVIEW_SUMS = 'ff7cfd25450f39159f7e88d0e957740c075dff41dd43dbbba06a9a37d1a0f0db'
MANIFEST_SHA = '3c9256cc22bbf287cf55eaf70d2addc0c415fe6b64c5190f4d16295c7c3369ba'
SUMS_SHA = '5d593036b2eaaeab6d2926f573df0eecc28f6f7d612dbf3b22ec199be301022e'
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

def checks(r):
    lines=(r/'SHA256SUMS.txt').read_text().splitlines()
    d={k:v for v,k in (l.split('  ',1) for l in lines)}
    assert len(d)==len(lines)==106
    assert {str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()}==set(d)|{'SHA256SUMS.txt'}
    assert all(sha((r/k).read_bytes())==v for k,v in d.items())
    return d

def sums(d):
    return ''.join(f'{d[k]}  {k}\n' for k in sorted(d)).encode()

def manifest(m):
    return (json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode()

def adoption():
    b=Path('scripts/r27_seo_adoption.json').read_bytes()
    assert sha(b)==RECORD_SHA
    return json.loads(b)

def verify(r,record):
    d=checks(r)
    assert sha((r/'SHA256SUMS.txt').read_bytes())==SUMS_SHA
    assert d['index.html']==INDEX_SHA and d['layered-release-manifest.json']==MANIFEST_SHA
    m=json.loads((r/'layered-release-manifest.json').read_text())
    assert m.pop('r27_seo_adoption')==record
    assert m['r26_performance_adoption']==adoption_r26()
    assert sha(manifest(m))==BASE_MANIFEST
    d['layered-release-manifest.json']=BASE_MANIFEST
    assert sha(sums(d))==REVIEW_SUMS
    d['index.html']=BASE_INDEX
    assert sha(sums(d))==BASE_SUMS
    print('R27_SEO_EXACT_RELEASE: approved index, original R26 lineage and all 104 other files preserved')

def main():
    event=os.environ.get('GITHUB_EVENT_NAME')
    review=event=='pull_request' and os.environ.get('GITHUB_HEAD_REF') in ('review/bb-seo-r27','review/adopt-curragh-r28','review/adopt-curragh-r29','review/gsc-verification-r30') and os.environ.get('GITHUB_BASE_REF')=='main'
    main=event in ('push','workflow_dispatch') and os.environ.get('GITHUB_REF')=='refs/heads/main'
    assert review or main,'R27 unauthorized build context'
    record=adoption()
    r=Path(sys.argv[1]) if len(sys.argv)>1 else Path('release')
    if '--verify' in sys.argv:
        verify(r,record);return
    verify_r26(r,adoption_r26())
    old=checks(r)
    hp=r/'index.html';h=hp.read_text()
    for before,after,count in CHANGES:
        assert h.count(before)==count,before
        h=h.replace(before,after)
    hb=h.encode();assert sha(hb)==INDEX_SHA
    mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text())
    assert 'r27_seo_adoption' not in m
    d=dict(old)
    d['index.html']=INDEX_SHA
    assert sha(sums(d))==REVIEW_SUMS
    m['r27_seo_adoption']=record;mb=manifest(m);assert sha(mb)==MANIFEST_SHA
    d['layered-release-manifest.json']=MANIFEST_SHA
    sb=sums(d);assert sha(sb)==SUMS_SHA
    hp.write_bytes(hb);mp.write_bytes(mb);(r/'SHA256SUMS.txt').write_bytes(sb)
    assert {k for k,v in old.items() if sha((r/k).read_bytes())!=v}=={'index.html','layered-release-manifest.json'}
    verify(r,record)

if __name__=='__main__':main()
