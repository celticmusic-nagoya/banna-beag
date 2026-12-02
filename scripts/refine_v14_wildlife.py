"""Derive the v14 wildlife review from the pinned v13 artwork."""
import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


def prepare_wildlife(assets):
    background = assets / 'village-background.webp'
    with Image.open(background) as image:
        pixels = np.asarray(image.convert('RGB'))
        width, height = image.size
    assert (width, height) == (1672, 941)

    # Trace the baked flock and its immediate shadows on an 850 × 478 reference.
    # The surrounding grass, wall, trees and hills remain outside the retouch.
    boxes = [
        (450, 130, 461, 142), (460, 132, 479, 144),
        (485, 132, 499, 146), (501, 132, 506, 140),
        (509, 135, 524, 148), (522, 139, 534, 148),
        (534, 139, 562, 154), (559, 145, 572, 155),
        (569, 146, 581, 156), (582, 147, 592, 155),
        (589, 150, 602, 157),
    ]
    mask = Image.new('L', (width, height))
    draw = ImageDraw.Draw(mask)
    for x1, y1, x2, y2 in boxes:
        draw.ellipse((round(x1 * width / 850), round(y1 * height / 478),
                      round(x2 * width / 850), round(y2 * height / 478)), fill=255)
    active = np.asarray(mask)
    y, x = np.nonzero(active)
    area = np.s_[y.min()-12:y.max()+13, x.min()-12:x.max()+13]
    repaired = pixels.copy()
    repaired[area] = cv2.inpaint(pixels[area], active[area], 5, cv2.INPAINT_TELEA)
    assert np.array_equal(repaired[active == 0], pixels[active == 0])
    clean = assets / 'village-background-v14.webp'
    Image.fromarray(repaired).save(clean, quality=88, method=6)

    source = assets / 'village-sheep.webp'
    with Image.open(source) as image:
        image.seek(0)
        original = image.convert('RGBA')
    # Premultiply before interpolation so the sampling does not leave pale edges.
    sheep = np.asarray(original.convert('RGBa'))
    yy, xx = np.indices(sheep.shape[:2], dtype=np.float32)
    head = np.clip((18 - xx) / 10, 0, 1) * np.clip((23 - yy) / 8, 0, 1)
    frames = []
    for pose in (0, .45, .9, 1, .85, 1, .85, .45):
        frame = cv2.remap(sheep, xx + 3 * pose * head, yy - 7 * pose * head,
                          cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        frames.append(Image.frombytes('RGBa', original.size, frame.tobytes()).convert('RGBA'))
    grazing = assets / 'village-sheep-grazing-v14.webp'
    frames[0].save(grazing, save_all=True, append_images=frames[1:], loop=0,
                   duration=[1200, 180, 180, 800, 220, 220, 180, 240], lossless=True)
    with Image.open(grazing) as animation:
        assert animation.n_frames == len(frames) and animation.mode == 'RGBA'
        for i in range(animation.n_frames):
            animation.seek(i)
            assert animation.getchannel('A').getextrema() == (0, 255)
            assert animation.getchannel('A').getbbox()[3] == frames[0].getchannel('A').getbbox()[3]

    def record(path):
        data = path.read_bytes()
        return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}

    return {
        'landscape_background': {'original': record(background), 'derivative': record(clean)},
        'grazing_sheep': {'original': record(source), 'derivative': record(grazing)},
    }
