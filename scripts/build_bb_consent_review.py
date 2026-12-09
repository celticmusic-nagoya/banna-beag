"""Build a separate consent prototype from the pinned SEO candidate; not releasable."""
import hashlib
import shutil
from pathlib import Path

src=Path('seo-work/candidate')
dst=Path('seo-work/consent-prototype')
assert not dst.exists()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src/'index.html')=='7081b576e5eef1fcb528fc8570437762fd1f1432333385c6055ca70894d0a4aa'
assert sha(src/'SHA256SUMS.txt')=='ae87fa2fa011c33da940987a261dc01c9894a54467c09ab50aa78fd4c9347818'
shutil.copytree(src,dst)
h=(dst/'index.html').read_text()
panel='''<section id="bb-review-consent" aria-labelledby="bb-consent-heading" style="max-width:720px;margin:1.5rem auto;padding:1rem;background:#f6f0e3;color:#263e30;border:1px solid #a5ad9a;border-radius:8px;text-align:left;box-sizing:border-box;line-height:1.6">
<p style="font-size:.8rem">開発中の検証画面・実際の計測は行いません</p>
<h2 id="bb-consent-heading" style="font-size:1.2rem;margin:.5rem 0">アクセス解析の設定</h2>
<p>サイト改善のためのアクセス解析は任意です。参加や閲覧に同意は必要ありません。</p>
<p role="status" aria-live="polite"></p>
<div style="display:flex;flex-wrap:wrap;gap:.6rem">
<button type="button" data-choice="denied" style="font:inherit;padding:.65rem 1rem;min-height:44px;background:#fff;color:#263e30;border:1px solid #263e30;border-radius:4px">同意しない・撤回</button>
<button type="button" data-choice="granted" style="font:inherit;padding:.65rem 1rem;min-height:44px;background:#fff;color:#263e30;border:1px solid #263e30;border-radius:4px">同意する</button>
</div>
<details style="margin-top:.75rem"><summary>プライバシーについて（検証用）</summary><p>この試作品はブラウザ内に選択を保存するだけです。Googleへの情報送信はありません。正式導入時には実際の処理内容を明示します。</p></details>
<p><button type="button" data-test-event style="font:inherit;min-height:44px">模擬イベントを試す</button> 模擬件数：<output data-count>0</output></p>
</section>'''
core=Path('scripts/bb_analytics_core.cjs').read_text()
assert core.count('module.exports={createReviewCore};')==1
core=core.replace('module.exports={createReviewCore};','')
ui=Path('scripts/bb_consent_review.js').read_text()
assert '</script' not in (core+ui).lower()
assert h.count('</footer>')==1 and h.count('</body>')==1
h=h.replace('</footer>','</footer>'+panel)
h=h.replace('</body>','<script>'+core+'\n'+ui+'</script></body>')
(dst/'index.html').write_text(h)
# Deliberate invalidation: a prototype must never masquerade as a release.
(dst/'SHA256SUMS.txt').write_text('REVIEW PROTOTYPE ONLY - NOT A RELEASE\n')
assert sha(src/'index.html')=='7081b576e5eef1fcb528fc8570437762fd1f1432333385c6055ca70894d0a4aa'
print('prototype created; original SEO candidate unchanged')
