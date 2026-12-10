"""R31 metadata-only review; never publish this candidate."""
import hashlib,json,re,sys,zipfile
from pathlib import Path
BASE_SUMS='cb463bedf7ee166961d0a80fb3e4cfab8ce7c1c275dea446214b30b62f075e4c'
BASE_INDEX='746df3bc4dc3ec74fd565525ac33656b142cccef2c7c1f9488b5103f06ccf614'
INDEX_SHA='5d4ec0f9865486c68ee61294eabd9eda7e970b4b81509d87db36938d968440c1'
SUMS_SHA='868c131d322249e2c75f4638b449cefc1d68f0c264e3255326032797598ce190'
TOKEN='google11aaecb3243f66ec.html'
TOKEN_SHA='48060fdbbf80cc8805c67284be490842d7fa17e86829ff02d689aeaf48d84c2b'
DESC='Banna Beagは名古屋のアイリッシュ音楽サークルです。毎月第2水曜日19:00〜21:00に栄のアイリッシュパブ「カーラ」で定例セッションを開催。楽器や経験を問わず、初心者も聴くだけの方も歓迎です。'
SOCIAL='名古屋・栄でアイリッシュ音楽を楽しむBanna Beag。毎月第2水曜日にカーラで定例セッションを開催。初めての方や聴くだけの方も歓迎です。'
OLD_DESC='Banna Beagは名古屋のアイリッシュ音楽コミュニティ。楽器を持ち寄るセッションやイベント出演を通じてアイルランドの伝統音楽を楽しんでいます。初心者も聴くだけの参加も歓迎です。'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    source,target=map(Path,sys.argv[1:3]);assert not target.exists()
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        raw=z.read('SHA256SUMS.txt');assert sha(raw)==BASE_SUMS
        checks={n:d for d,n in (l.split('  ',1) for l in raw.decode().splitlines())}
        assert len(checks)==107 and set(z.namelist())==set(checks)|{'SHA256SUMS.txt'}
        data={n:z.read(n) for n in checks};assert all(sha(data[n])==d for n,d in checks.items())
    assert sha(data['index.html'])==BASE_INDEX and sha(data[TOKEN])==TOKEN_SHA
    h=data['index.html'].decode()
    orgs=re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S)
    org=[x for x in orgs if json.loads(x).get('@type')=='Organization'];assert len(org)==1
    org=org[0];x=json.loads(org)
    assert x['name']=='Banna Beag' and x['url']=='https://celticmusic-nagoya.github.io/banna-beag/'
    x['@id']=x['url']+'#organization';x['description']=DESC
    x['areaServed']={'@type':'City','name':'名古屋市','containedInPlace':{'@type':'AdministrativeArea','name':'愛知県','containedInPlace':{'@type':'Country','name':'日本'}}}
    changes=[
        (f'<meta name="description" content="{OLD_DESC}">',f'<meta name="description" content="{DESC}">'),
        ('<meta property="og:description" content="アイリッシュ音楽を、名古屋で。">',f'<meta property="og:description" content="{SOCIAL}">'),
        ('<meta name="twitter:card" content="summary_large_image">',f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:description" content="{SOCIAL}">'),
        (org,json.dumps(x,ensure_ascii=False,separators=(',',':')))]
    n=h
    for a,b in changes:
        assert n.count(a)==1
        n=n.replace(a,b)
    assert n.split('</head>',1)[1]==h.split('</head>',1)[1]
    assert sha(n.encode())==INDEX_SHA
    data['index.html']=n.encode();target.mkdir(parents=True)
    for k,b in data.items():
        p=target/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    sums=''.join(f'{sha(data[k])}  {k}\n' for k in sorted(checks)).encode()
    assert sha(sums)==SUMS_SHA
    (target/'SHA256SUMS.txt').write_bytes(sums)
    print(json.dumps({'status':'review-only','base':BASE_SUMS,'index':INDEX_SHA,'sums':SUMS_SHA,'unchanged':106,'body_identical':True,'token_preserved':True},ensure_ascii=False))
if __name__=='__main__':main()
