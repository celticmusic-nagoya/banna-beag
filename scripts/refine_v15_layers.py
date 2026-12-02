"""Build review-only derivatives from the approved v14 render inputs."""
import hashlib
import re
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# Isolate the right foreground chair already painted in each rear composite.
# The polygons follow the seams where its silhouette touches a second chair.
CHAIRS = {
    'village-furniture': [(1275, 650), (1476, 650), (1502, 665), (1503, 686),
                          (1480, 807), (1484, 877), (1510, 941), (1275, 941)],
    'village-portrait': [(695, 1350), (695, 1312), (758, 1322), (765, 1241),
                         (774, 1221), (782, 1205), (812, 1194), (871, 1190),
                         (900, 1190), (900, 1350)],
}


def record(path):
    data = path.read_bytes()
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def split_chairs(assets):
    files = {}
    for prefix, outline in CHAIRS.items():
        source = assets / f'{prefix}-rear.webp'
        with Image.open(source) as image:
            rear = image.convert('RGBA')
        mask = Image.new('1', rear.size)
        ImageDraw.Draw(mask).polygon(outline, fill=1)
        _, labels = cv2.connectedComponents((np.asarray(rear.getchannel('A')) > 0).astype('uint8'), ltype=cv2.CV_32S)
        x, y = (1400, 680) if prefix == 'village-furniture' else (820, 1215)
        chair_label = labels[y, x]
        assert chair_label > 0
        mask = Image.fromarray(np.asarray(mask) & (labels == chair_label))
        clear = Image.new('RGBA', rear.size)
        front = Image.composite(rear, clear, mask)
        remaining = Image.composite(clear, rear, mask)
        assert front.getbbox() and remaining.getbbox()
        assert np.array_equal(np.asarray(remaining.getchannel('A'), dtype=int)
                              + np.asarray(front.getchannel('A'), dtype=int),
                              np.asarray(rear.getchannel('A')))
        assert np.array_equal(np.asarray(Image.composite(front, remaining, mask)), np.asarray(rear))
        quality = 92 if prefix == 'village-furniture' else 87
        encoded_bytes = 0
        for tag, image in [('rear-v15', remaining), ('chair-front-v15', front)]:
            dest = assets / f'{prefix}-{tag}.webp'
            image.save(dest, quality=quality, alpha_quality=100, method=6)
            with Image.open(dest) as decoded:
                rgba = np.asarray(decoded.convert('RGBA'))
            original = np.asarray(image)
            assert np.array_equal(rgba[:, :, 3], original[:, :, 3]), dest
            visible = original[:, :, 3] > 15
            error = np.abs(rgba[:, :, :3][visible].astype(int) - original[:, :, :3][visible])
            assert error.mean() < 3, (dest, error.mean())
            files[dest.name] = {**record(dest), 'source': source.name,
                                'source_sha256': record(source)['sha256'], 'quality': quality}
            encoded_bytes += files[dest.name]['bytes']
        assert encoded_bytes <= source.stat().st_size + 1024, (prefix, encoded_bytes)
    return files


def redraw_birds(assets):
    source = assets / 'village-bird.webp'
    assert record(source)['sha256'] == 'f8e4f875db570611f9942da3196f2b22c42f9ba06352c5b55c25a86d68d9495f'
    # The v14 archive alternates two nearly perpendicular silhouettes. Retain its
    # blue-grey/brown watercolor palette while articulating wings around one body.
    scale = 2
    size = (34 * scale, 30 * scale)
    body = Image.new('RGBA', size)
    def polygon(draw, points, color):
        draw.polygon([(round(x * scale), round(y * scale)) for x, y in points], fill=color)

    polygon(ImageDraw.Draw(body), [(5,14),(11,14),(14,13),(19,13),(22,12),(24,12),
                                  (27,13),(30,13),(28,14),(25,14),(22,16),(17,17),
                                  (11,16),(7,17)], (65,77,77,247))
    polygon(ImageDraw.Draw(body), [(11,15),(17,15),(22,14),(24,14),(21,16),(17,17),
                                  (12,16)], (119,103,82,225))
    body = body.filter(ImageFilter.GaussianBlur(.65))
    frames = []
    for lift in (8, 5, 0, -4, -7, -4, 0, 3, 5):
        canvas = Image.new('RGBA', size)
        draw = ImageDraw.Draw(canvas)
        polygon(draw, [(15,14),(17,11-lift*.42),(21,10.5-lift*.58),
                       (26,10-lift*.68),(25,11-lift*.61),(23,12.5-lift*.48),
                       (21,15),(18,16)], (90,107,111,181))
        polygon(draw, [(15,14),(12,13-lift*.64),(9,13-lift*.88),(6,13-lift),
                       (7,14.2-lift*.89),(6.8,14.8-lift*.79),(9,15.7-lift*.67),
                       (11,17-lift*.43),(15,17),(18,15)], (69,82,86,235))
        polygon(draw, [(15,14),(12,14-lift*.57),(8,14-lift*.75),(11,16-lift*.4),
                       (15,16)], (130,128,109,159))
        canvas = canvas.filter(ImageFilter.GaussianBlur(.75))
        canvas.alpha_composite(body)
        frames.append(canvas.resize((44, 39), Image.Resampling.LANCZOS))
    durations = [95, 90, 115, 95, 100, 95, 115, 100, 1350]
    files = {}
    for name, phase in [('village-bird-flight-v15.webp', 0), ('village-bird-flight-offset-v15.webp', 4)]:
        dest = assets / name
        sequence = frames[phase:] + frames[:phase]
        timing = durations[phase:] + durations[:phase]
        sequence[0].save(dest, save_all=True, append_images=sequence[1:], loop=0,
                         duration=timing, lossless=True, method=6)
        with Image.open(dest) as animation:
            assert animation.n_frames == len(frames) and animation.info['loop'] == 0
            for index, duration in enumerate(timing):
                animation.seek(index)
                animation.load()
                assert animation.info['duration'] == duration
                assert animation.getchannel('A').getextrema()[0] == 0
                assert animation.getpixel((37, 17)) == frames[0].getpixel((37, 17))
        files[name] = {**record(dest), 'source': source.name, 'source_sha256': record(source)['sha256'],
                       'frame_ms': timing}
    return files


def prepare_layers(assets, html, manifest):
    files = split_chairs(assets) | redraw_birds(assets)
    manifest['v15_revision'] = {'status': 'review',
                                'base_main': 'a9be1bd398f4860e859b62c66d7dd9a0db12b9d2', 'files': files}
    for prefix in CHAIRS:
        html = html.replace(f'{prefix}-rear.webp"', f'{prefix}-rear-v15.webp"', 1)
    anchor = r'(<img[^>]*data-character="concertina"[^>]*>)'
    chair = ('<img hidden class="village-layer village-furniture" data-furniture="chair-front-v15" '
             'data-load="assets/village-furniture-chair-front-v15.webp" '
             'data-mobile-load="assets/village-portrait-chair-front-v15.webp" alt="" aria-hidden="true">')
    html, count = re.subn(anchor, lambda match: match[0]+chair, html)
    assert count == 1
    old = 'data-ambient="assets/village-bird.webp"'
    assert html.count(old) == 2
    for name in ['village-bird-flight-v15.webp', 'village-bird-flight-offset-v15.webp']:
        start = html.index(old)
        html = html[:start] + html[start:].replace(old, f'data-ambient="assets/{name}"', 1)

    picture = r'<picture class="village-flame-picture"[^>]*>.*?</picture>'
    def lazy_flame(match):
        return match[0].replace('<picture ', '<picture hidden ', 1).replace(
            ' srcset=', ' data-srcset=', 1).replace(' src=', ' data-flame-motion=', 1)
    html, count = re.subn(picture, lazy_flame, html, flags=re.S)
    assert count == 1
    return html


AMBIENT_CONTROLLER = """<script>(() => {
  const scene = document.querySelector('.layered-village');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const wildlife = [...scene.querySelectorAll('[data-ambient]')];
  const flame = scene.querySelector('.village-flame-picture');
  const flameMobile = flame.querySelector('source');
  const flameImage = flame.querySelector('img');
  let inView = false;
  let playing = false;
  let loaded = document.readyState === 'complete';

  function update() {
    const play = loaded && inView && !motion.matches && !document.hidden;
    if (play === playing) return;
    playing = play;
    for (const sprite of wildlife) {
      if (play) sprite.src = sprite.dataset.ambient;
      else sprite.removeAttribute('src');
      sprite.style.animationPlayState = play ? 'running' : 'paused';
    }
    flame.hidden = !play;
    if (play) {
      flameMobile.srcset = flameMobile.dataset.srcset;
      flameImage.src = flameImage.dataset.flameMotion;
    } else {
      flameMobile.removeAttribute('srcset');
      flameImage.removeAttribute('src');
    }
  }

  const observer = new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting && entry.intersectionRatio >= .01;
    update();
  }, {threshold: .01});
  observer.observe(scene);
  addEventListener('load', () => { loaded = true; update(); }, {once:true});
  motion.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
  addEventListener('pagehide', () => { inView = false; update(); });
  addEventListener('pageshow', () => {
    observer.unobserve(scene);
    observer.observe(scene);
  });
})();</script>"""
