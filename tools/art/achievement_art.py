# Builds the 73 Game Center achievement images (1024x1024 RGB) listed in store/game-center-achievements.csv.
# Territory badges use each territory's own scene: export them first with the page's terrainSceneSvg(tier)
# rendered at 2880x1038 into <terrain_dir>/t<tier>.png (see the store notes in README).
# Usage: python3 tools/art/achievement_art.py <terrain_dir> <out_dir>
# Game Center shows achievement art inside a circle, so everything important sits in the central medallion.
import sys, os, csv
from PIL import Image, ImageDraw, ImageFont, ImageFilter
terrain_dir, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = 2048; F = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
GOLD = (243, 193, 78); GOLD_D = (122, 86, 32); NAVY = (16, 24, 36)
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX',
         'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX']
def font(size): return ImageFont.truetype(F, size)
def fit(d, text, size, maxw):
    while d.textlength(text, font=font(size)) > maxw and size > 40: size -= 8
    return font(size)
def medallion(inner, ring=GOLD, rim=GOLD_D):
    img = Image.new('RGB', (S, S), NAVY)
    r0 = int(S * .47)
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse((S/2-r0, S/2-r0, S/2+r0, S/2+r0), fill=255)
    img.paste(inner.resize((S, S), Image.LANCZOS), (0, 0), m)
    d = ImageDraw.Draw(img)
    d.ellipse((S/2-r0, S/2-r0, S/2+r0, S/2+r0), outline=rim, width=70)
    d.ellipse((S/2-r0+18, S/2-r0+18, S/2+r0-18, S/2+r0-18), outline=ring, width=34)
    return img, d
def shade(img, top=.0, bottom=.55):
    g = Image.new('L', (1, 256)); [g.putpixel((0, y), int(255 * (top + (bottom - top) * y / 255))) for y in range(256)]
    dark = Image.new('RGB', img.size, (8, 10, 18)); return Image.composite(dark, img, g.resize(img.size))
def text(d, xy, s, f, fill, stroke=(10, 12, 20), sw=18):
    d.text(xy, s, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=stroke)
def terrain(t):
    im = Image.open(f'{terrain_dir}/t{t}.png').convert('RGB')
    h = im.height; x = (im.width - h) // 2
    return im.crop((x, 0, x + h, h))
rows = list(csv.DictReader(open(os.path.join(root, 'store', 'game-center-achievements.csv'))))
hero = Image.open(os.path.join(root, 'assets', 'hero.png')).convert('RGBA')
for row in rows:
    i = row['id']
    if i.startswith('pk.tier') or i.endswith('.w10000') or i.startswith('pk.t1.w'):
        t = int(i[7:]) if i.startswith('pk.tier') else int(i.split('.')[1][1:])
        deep = i.endswith('.w10000'); early = i in ('pk.t1.w10', 'pk.t1.w50')
        inner = shade(terrain(t), .05 if not deep else .35, .62 if not deep else .82)
        img, d = medallion(inner, ring=GOLD if not deep else (255, 222, 140), rim=GOLD_D if not deep else (150, 104, 30))
        if early:
            text(d, (S/2, S*.36), 'WAVE', font(170), (233, 226, 208), sw=12)
            text(d, (S/2, S*.58), i.split('.w')[1], font(560), GOLD)
        else:
            text(d, (S/2, S*.30), 'TIER', font(170), (233, 226, 208), sw=12)
            text(d, (S/2, S*.52), ROMAN[t], fit(d, ROMAN[t], 520, S*.72), GOLD if not deep else (255, 226, 150))
            if deep:
                d.rounded_rectangle((S*.22, S*.68, S*.78, S*.80), radius=60, fill=(122, 30, 30), outline=(255, 222, 140), width=18)
                text(d, (S/2, S*.74), '10,000', font(190), (255, 236, 190), sw=8)
    else:  # hero level
        lvl = int(i[8:])
        inner = Image.new('RGB', (S, S), (60, 18, 22)); dd = ImageDraw.Draw(inner)
        for k in range(40, 0, -1):
            c = int(60 + (150 - 60) * (1 - k / 40)); dd.ellipse((S/2 - k*30, S*.40 - k*30, S/2 + k*30, S*.40 + k*30), fill=(c, int(c*.35), int(c*.28)))
        hh = int(S * .5); hw = round(hero.width * hh / hero.height)
        h2 = hero.resize((hw, hh), Image.NEAREST); inner.paste(h2, ((S - hw)//2, int(S*.12)), h2)
        img, d = medallion(inner, ring=GOLD if lvl < 1000 else (255, 222, 140))
        d.rounded_rectangle((S*.18, S*.62, S*.82, S*.84), radius=80, fill=(16, 24, 36), outline=GOLD, width=18)
        text(d, (S/2, S*.67), 'LEVEL', font(120), (233, 226, 208), sw=0)
        text(d, (S/2, S*.765), str(lvl), font(260), GOLD, sw=8)
    img.resize((1024, 1024), Image.LANCZOS).save(f'{out}/{i}.png')
print(len(rows), 'images')
