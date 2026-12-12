# Frames raw 1320x2868 game captures into captioned App Store screenshots (6.9" slot, 1320x2868, RGB, no alpha).
# Usage: python3 tools/art/store_frame.py <raw_dir> <out_dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
raw, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
W, H = 1320, 2868
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
SHOTS = [
 ('siege1+siege2', 'Hold the wall',     'One knight, endless waves, thirty territories.'),
 ('training', 'Build your champion',   'Hundreds of upgrade ranks to earn.'),
 ('equipment','Forge your gear',       'Armor, rings and runes for every build.'),
 ('hero',     'Choose your doctrine',  'Marksman, Arcanist or Guardian.'),
 ('atlas',    'Explore the realm',     'An illustrated atlas of every territory.'),
]
def fit(draw, text, path, size, maxw):
    while size > 20:
        f = ImageFont.truetype(path, size)
        if draw.textlength(text, font=f) <= maxw: return f
        size -= 4
    return ImageFont.truetype(path, size)
for i, (name, title, sub) in enumerate(SHOTS, 1):
    bg = Image.new('RGB', (W, H), (16, 24, 36)); d = ImageDraw.Draw(bg)
    for y in range(520):  # warm glow behind the caption
        t = 1 - y / 520; c = (int(16 + 34 * t), int(24 + 18 * t), int(36 + 4 * t)); d.line([(0, y), (W, y)], fill=c)
    gold = (243, 193, 78)
    d.line([(160, 104), (W - 160, 104)], fill=(122, 92, 44), width=3)
    ft = fit(d, title.upper(), SERIF, 104, W - 160)
    d.text((W / 2, 200), title.upper(), font=ft, fill=gold, anchor='mm')
    fs = fit(d, sub, SANS, 54, W - 180)
    d.text((W / 2, 318), sub, font=fs, fill=(233, 226, 208), anchor='mm')
    d.line([(160, 404), (W - 160, 404)], fill=(122, 92, 44), width=3)
    if '+' in name:  # two battle captures, cropped to the playing area (HUD to skill tags) and stacked
        top = 470
        for k, part in enumerate(name.split('+')):
            crop = Image.open(f'{raw}/{part}.png').convert('RGB').crop((0, 560, 1320, 1990))
            chh = (H - top - 70 - 46) // 2; cw = round(crop.width * chh / crop.height); crop = crop.resize((cw, chh), Image.LANCZOS)
            x = (W - cw) // 2; y = top + k * (chh + 46)
            m = Image.new('L', (cw, chh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, chh - 1), radius=48, fill=255)
            d.rounded_rectangle((x - 9, y - 9, x + cw + 8, y + chh + 8), radius=56, fill=(122, 92, 44))
            bg.paste(crop, (x, y), m)
        name = 'battle'; bg.save(f'{out}/{i}-{name}.png'); print(f'{out}/{i}-{name}.png', bg.size, bg.mode); continue
    shot = Image.open(f'{raw}/{name}.png').convert('RGB')
    top = 460; sh = H - top - 70; sw = round(sh * shot.width / shot.height)
    shot = shot.resize((sw, sh), Image.LANCZOS)
    x = (W - sw) // 2
    m = Image.new('L', (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh - 1), radius=64, fill=255)
    d.rounded_rectangle((x - 10, top - 10, x + sw + 9, top + sh + 9), radius=72, fill=(122, 92, 44))
    bg.paste(shot, (x, top), m)
    bg.save(f'{out}/{i}-{name}.png')
    print(f'{out}/{i}-{name}.png', bg.size, bg.mode)
