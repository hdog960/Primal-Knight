"""Regenerate the enemy sprite strips: python3 art/sprites/build.py [unit ...]

Writes assets/units/<unit>.png: FRAMES frames side by side (0-5 walk, 6 action).
"""
import os
import sys
from multiprocessing import Pool
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402
from rig import FRAMES  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'units')
ALL = list(units.REGISTRY)


def frame(args):
    name, i = args
    im = units.REGISTRY[name](i).render()
    return name, i, im


def main(names):
    os.makedirs(OUT, exist_ok=True)
    jobs = [(n, i) for n in names for i in range(FRAMES)]
    with Pool() as pool:
        done = pool.map(frame, jobs)
    by = {}
    for n, i, im in done:
        by.setdefault(n, {})[i] = im
    for n, frames in by.items():
        w, h = frames[0].size
        strip = Image.new('RGBA', (w * FRAMES, h), (0, 0, 0, 0))
        for i in range(FRAMES):
            strip.paste(frames[i], (i * w, 0))
        path = os.path.join(OUT, n + '.png')
        # 256 colours per strip: visually identical, about a quarter of the size
        strip.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)
        print('%-14s %dx%d  %5.1f KB' % (n, w, h, os.path.getsize(path) / 1024))


if __name__ == '__main__':
    main(sys.argv[1:] or ALL)
