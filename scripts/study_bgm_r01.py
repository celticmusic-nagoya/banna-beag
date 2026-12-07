"""Review-only BGM prototype; exact R26 source, no publish."""
from pathlib import Path
import hashlib,json,sys,shutil
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=Path(sys.argv[1]); src=Path(sys.argv[2]); audio=Path(sys.argv[3])
sums=r/'SHA256SUMS.txt'
assert sha(sums)=='57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c'
old={n:d for d,n in (l.split('  ',1) for l in sums.read_text().splitlines())}
assert len(old)==106 and all(sha(r/n)==d for n,d in old.items())
assert {str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()}==set(old)|{'SHA256SUMS.txt'}
hp=r/'index.html';h=hp.read_text()
def replace(a,b):
    global h
    assert h.count(a)==1,a
    h=h.replace(a,b,1)
css='''<style id="bgm-r01-css">
.village-listen-row{display:flex;align-items:center;justify-content:space-between;gap:.35rem .75rem;flex-wrap:wrap}
.village-listen-row .village-hint{flex:1 1 200px}
.village-bgm{display:inline-flex;align-items:center;justify-content:center;gap:.4rem;min-height:44px;padding:.3rem .7rem;border:1px solid #8c9d76;border-radius:9px;background:#f4ede0;color:#263e30;font:700 .8rem/1.35 system-ui,sans-serif;cursor:pointer;white-space:nowrap}
.village-bgm[aria-pressed=true]{background:#466a50;color:#fff;border-color:#466a50}
.village-bgm:focus-visible{outline:3px solid #b68a50;outline-offset:3px}
.bgm-credit{font-size:.78rem}.bgm-credit a{overflow-wrap:anywhere}
</style>'''
hint='<p class="village-hint">人物や楽器にカーソルを合わせたり、指でなぞったりしてみてください。</p>'
replace(hint,'<div class="village-listen-row">'+hint+'<button class="village-bgm" type="button" aria-label="BGM" aria-pressed="false"><span aria-hidden="true">♪</span> BGM <span data-bgm-label>再生</span></button><span id="bgm-status" role="status" class="bgm-status" style="position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)"></span><audio id="village-bgm" preload="none" loop data-src="assets/bgm-fiddle-de-dee-r01.mp3"></audio></div>')
replace('</head>',css+'</head>')
credit='<p class="bgm-credit">BGM（Banna Beagの演奏ではありません）：<a href="https://www.silvermansound.com/free-music/fiddle-de-dee">Fiddle De Dee</a> © 2017 Shane Ivers · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>（Web用MP3圧縮）</p>'
replace('</footer>',credit+'</footer>')
js='''<script id="bgm-r01-controller">(()=>{
const b=document.querySelector('.village-bgm'),a=document.querySelector('#village-bgm'),label=b.querySelector('[data-bgm-label]'),status=document.querySelector('#bgm-status');
let wanted=false,epoch=0;
function show(on,message){b.setAttribute('aria-pressed',String(on));label.textContent=on?'停止':'再生';status.textContent=message||''}
function stop(message){wanted=false;epoch++;a.pause();show(false,message||'BGMを停止しました')}
b.addEventListener('click',async()=>{
 if(wanted||!a.paused){stop();return}
 wanted=true;const id=++epoch;
 try{if(!a.getAttribute('src'))a.src=a.dataset.src;a.volume=.35;show(true,'BGMを読み込み中');await a.play();if(id!==epoch||!wanted){a.pause();return}show(true,'BGMを再生中')}
 catch(e){if(id===epoch){stop('BGMを再生できません。再度お試しください');a.removeAttribute('src');a.load()}}
});
a.addEventListener('error',()=>{if(wanted)stop('BGMの読み込みに失敗しました')});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&wanted)stop()});
addEventListener('pagehide',()=>{if(wanted)stop()});
document.addEventListener('toggle',e=>{if(e.target.matches?.('details.reel-player,details.market-post')&&e.target.open&&wanted)stop()},true);
})();</script>'''
replace('</body>',js+'</body>')
hp.write_text(h)
dest=r/'assets/bgm-fiddle-de-dee-r01.mp3';assert not dest.exists();shutil.copyfile(audio,dest)
record={'status':'review-only-not-approved','base_main':'607cda4cd32750750c46f313dabe07647a77089f','base_sums_sha256':'57ab69d17297d54038bb75ccd2616c682f4d08849a1c5855c8a914fe0948e82c','title':'Fiddle De Dee','creator':'Shane Ivers','copyright':'2017 Shane Ivers','source_page':'https://www.silvermansound.com/free-music/fiddle-de-dee','source_download':'https://www.silvermansound.com/wp-content/uploads/fiddle-de-dee.mp3','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','source_sha256':sha(src),'source_bytes':src.stat().st_size,'derivative_sha256':sha(dest),'derivative_bytes':dest.stat().st_size,'changes':'MP3 web compression 96 kbps stereo; original recording not edited; loop playback; user initiated only'}
mp=r/'layered-release-manifest.json';m=json.loads(mp.read_text());m['bgm_r01_review']=record;mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
assert {n for n,d in old.items() if sha(r/n)!=d}=={'index.html','layered-release-manifest.json'}
new={str(p.relative_to(r)):sha(p) for p in r.rglob('*') if p.is_file() and p!=sums}
assert len(new)==107
sums.write_text(''.join(f'{d}  {n}\n' for n,d in sorted(new.items())))
print(json.dumps(record,indent=2));print('BGM_R01_REVIEW',sha(sums),sha(hp),sha(mp))
