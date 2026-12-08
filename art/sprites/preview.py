"""Preview helper: python3 preview.py unit [zoom] -> /tmp/art/prev_<unit>.png"""
import sys, time
from PIL import Image
import units
from rig import FRAMES

name = sys.argv[1]
zoom = int(sys.argv[2]) if len(sys.argv) > 2 else 3
fn = getattr(units, name)
t = time.time()
frames = [fn(i).render() for i in range(FRAMES)]
w, h = frames[0].size
sheet = Image.new('RGBA', (w * FRAMES, h), (0, 0, 0, 0))
for i, fr in enumerate(frames):
    sheet.paste(fr, (i * w, 0))
bg = Image.new('RGBA', (w * 2 * zoom + 60 + (w * FRAMES), max(h * zoom, h * 2)), (74, 104, 66, 255))
big = frames[0].resize((w * zoom, h * zoom), Image.NEAREST)
bg.alpha_composite(big, (0, 0))
act = frames[-1].resize((w * zoom, h * zoom), Image.NEAREST)
bg.alpha_composite(act, (w * zoom + 20, 0))
bg.alpha_composite(sheet, (w * 2 * zoom + 40, 0))
# compare with painted goblin at native size
for i, n in enumerate(['goblin', 'ogre']):
    try:
        im = Image.open('/home/claude/primal-knight/assets/%s.png' % n).convert('RGBA')
        bg.alpha_composite(im, (w * 2 * zoom + 40 + i * 130, h + 10))
    except Exception:
        pass
bg.save('/tmp/art/prev_%s.png' % name)
print('rendered %d frames in %.1fs' % (FRAMES, time.time() - t))
