"""v17 delivery-only candidate. Preserve every approved WebP byte."""
import hashlib
import re
from pathlib import Path

def replace_once(text,old,new):
    assert text.count(old)==1, old
    return text.replace(old,new,1)

def optimize(html):
    # Announce only the matching high-priority LCP resource before inline CSS.
    preload=(
        '<link rel="preload" as="image" href="assets/village-portrait-poster.webp" media="(max-width:760px)" fetchpriority="high">'
        '<link rel="preload" as="image" href="assets/village-poster-v16.webp" media="not all and (max-width:760px)" fetchpriority="high">'
    )
    html=replace_once(html,'<style data-release-css>',preload+'<style data-release-css>')
    # Keep source selection, dimensions and all art exactly as before.
    def low_priority(match):
        tag=match[0]
        if 'fetchpriority=' in tag:return tag
        return tag[:-1]+' fetchpriority="low">'
    html=re.sub(r'<img\b[^>]*\bloading="lazy"[^>]*>',low_priority,html)
    html=re.sub(r'<img\b[^>]*\bclass="village-flock [^"]+"[^>]*>',low_priority,html)
    html=replace_once(html,'<img src="assets/village-fairy-still.webp" alt="" aria-hidden="true">','<img src="assets/village-fairy-still.webp" alt="" aria-hidden="true" fetchpriority="low">')
    html=replace_once(html,"  let loaded = document.readyState === 'complete';","""  let loaded = false;
  let preparing = false;
  const poster = scene.querySelector('.village-poster img');
  function prepareAmbient() {
    if (preparing) return;
    preparing = true;
    // The poster remains the first paint; decorative motion is not on its
    // critical path. A failed decode must not permanently disable the scene.
    Promise.resolve().then(() => poster.decode()).catch(() => {}).then(() => {
      requestAnimationFrame(() => requestAnimationFrame(() => {
        setTimeout(() => {
          loaded = true;
          scene.dataset.ambientReady = 'true';
          update();
        }, 400);
      }));
    });
  }""")
    html=replace_once(html,"  addEventListener('load', () => { loaded = true; update(); }, {once:true});","""  if (document.readyState === 'complete') prepareAmbient();
  else addEventListener('load', prepareAmbient, {once:true});""")
    return html

if __name__=='__main__':
    p=Path('index.html')
    assets=sorted(Path('assets').glob('*.webp'))
    def hashes():
        return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets}
    before=hashes()
    original=p.read_text()
    updated=optimize(original)
    assert original!=updated
    p.write_text(updated)
    assert hashes()==before
    print(f'V17_DELIVERY: {len(before)} WebP files unchanged; media-gated poster preload; low-priority decorative/lazy images; post-decode motion startup.')
