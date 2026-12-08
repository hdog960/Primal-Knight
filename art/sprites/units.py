"""Unit designs. Each unit function paints one frame into a Frame."""
import math
import numpy as np
from painter import Frame, Mat, hexrgb
from rig import walk, leg_joints, bob, arm_swing, ACTION

# ---------------------------------------------------------------- materials
STEEL = Mat('#1f2833', '#55657a', '#9db0c4', '#eef6ff', spec=0.75, shine=22, rim=0.45, tex=0.05, texscale=3)
DARKSTEEL = Mat('#15191f', '#3a4250', '#6f7d90', '#c9d6e6', spec=0.6, shine=20, rim=0.4, tex=0.05)
GOLD = Mat('#4a2c0c', '#9c6a1c', '#dcae4a', '#fff1b8', spec=0.7, shine=16, rim=0.2)
BRONZE = Mat('#3a220f', '#7d4f24', '#b98244', '#f2c888', spec=0.5, shine=14, rim=0.25)
LEATHER = Mat('#25160e', '#553521', '#86573a', '#c08c62', tex=0.12, texscale=2.5, rim=0.25)
DARKLEATHER = Mat('#170f0b', '#36241a', '#5c3f2d', '#8f6b50', tex=0.12, rim=0.25)
WOOD = Mat('#2e1b0f', '#5e3c22', '#8f6238', '#c4935c', tex=0.22, texscale=1.6, streak=2.5, rim=0.2)
BONE = Mat('#4a3d2c', '#a89676', '#e0d3b4', '#fff8e8', tex=0.1, texscale=2, rim=0.3)
SKIN = Mat('#4a2418', '#9a5638', '#d68e62', '#f6c49a', rim=0.3, tex=0.05)
SHADOWCLOTH = Mat('#0c0c14', '#1d1d2c', '#34344a', '#5a5a78', tex=0.1, rim=0.35)


def cloth(dark, mid, light, hi, **k):
    k.setdefault('tex', 0.14); k.setdefault('texscale', 2.2); k.setdefault('rim', 0.3); k.setdefault('bulge', 0.7)
    return Mat(dark, mid, light, hi, **k)


def glowmat(dark, mid, light, hi, glow=2.2):
    return Mat(dark, mid, light, hi, emissive=True, glow=glow, rim=0)


# ---------------------------------------------------------------- helpers
def limb(f, a, b, r0, r1, mat, **k):
    return f.paint(f.capsule(a[0], a[1], b[0], b[1], r0, r1), mat, **k)


def boot(f, ankle, side, mat, w=5.2, h=4.2, toe=2.2):
    x, y = ankle
    m = f.ellipse(x + side * 0.4, y + 1.6, w, h) & (f.yy <= y + 3.6)
    m |= f.ellipse(x + side * 0.8, y + 2.6, w + 0.4, 2.0)
    return f.paint(m, mat)


def legs(f, cx, hip_y, foot_y, spread, th, thigh, shin, mats, boot_mat, lift=4.0, knee=None, order=(1, -1)):
    out = {}
    for side in order:  # far leg first
        hip, kn, an, lf, fw = leg_joints(cx, hip_y, foot_y, spread, side, th, lift_px=lift)
        out[side] = (hip, kn, an, lf, fw)
        limb(f, hip, kn, thigh, thigh * 0.85, mats[0])
        limb(f, kn, an, shin, shin * 0.8, mats[1])
        if knee:
            f.paint(f.ellipse(kn[0], kn[1], thigh * 0.85, thigh * 0.7), knee)
        boot(f, an, side, boot_mat, w=shin * 1.25, h=shin * 1.0)
    return out


def glow_eye(f, x, y, r, color):
    c = hexrgb(color)
    m = f.ellipse(x, y, r * 1.3, r)
    f.rgb[m] = c
    f.a[m] = 1
    from scipy import ndimage as ndi
    g = np.zeros_like(f.a); g[m] = 1
    g = ndi.gaussian_filter(g, 1.6 * f.k)
    f.glow += g[..., None] * c[None, None, :] * 1.3


# ---------------------------------------------------------------- guardian
def guardian(frame, pal=None):
    """Ironbound shield-bearer: tower shield, halberd, steel plate, blue tabard."""
    f = Frame(120, 140, seed=11)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 1.6 if p.action else bob(th, 1.2)
    cx = 58
    tabard = cloth('#10162c', '#22356a', '#3d5fa6', '#86aae6')
    red = cloth('#3c0a0e', '#84181f', '#c4343a', '#f07a6c')
    sw = 0 if p.action else arm_swing(th, 1)
    # ---- halberd (behind, screen right)
    hx, hy = cx + 30, 86 + by + sw * 1.6
    top = (hx + 2, hy - 74)
    if p.action:
        hx, hy = cx + 28, 70 + by
        top = (hx - 16, hy - 62)
    limb(f, (hx + (hx - top[0]) * 0.28, hy + 26), top, 2.2, 1.9, WOOD)
    tx, ty = top
    f.paint(f.poly([(tx - 1, ty + 5), (tx + 13, ty + 1), (tx + 15, ty + 11), (tx + 8, ty + 19), (tx - 1, ty + 17)]), STEEL)
    f.paint(f.poly([(tx - 1, ty + 7), (tx - 10, ty + 11), (tx - 1, ty + 15)]), STEEL)
    f.paint(f.poly([(tx - 2.6, ty + 3), (tx + 0.5, ty - 12), (tx + 3.4, ty + 3)]), STEEL)
    f.paint(f.rect(tx - 3.2, ty + 17, tx + 2.6, ty + 21), GOLD)
    # ---- legs: short, armoured, wide stance
    hip_y, foot_y = 98 + by, 131
    legs(f, cx, hip_y, foot_y, 12, th, 6.6, 5.8, (DARKSTEEL, STEEL), DARKSTEEL, lift=3.6, knee=STEEL)
    # ---- skirt / tassets
    sk = f.poly([(cx - 20, hip_y - 9), (cx + 20, hip_y - 9), (cx + 19, hip_y + 12), (cx + 4, hip_y + 15),
                 (cx - 4, hip_y + 15), (cx - 19, hip_y + 12)])
    f.paint(sk, tabard)
    f.stroke([(cx - 1, hip_y - 6), (cx - 1, hip_y + 14)], 0.9, '#0a0f20', 0.7)
    f.stroke([(cx - 11, hip_y - 6), (cx - 12, hip_y + 12)], 0.6, '#0a0f20', 0.45)
    f.stroke([(cx + 10, hip_y - 6), (cx + 11, hip_y + 12)], 0.6, '#0a0f20', 0.45)
    hem = sk & (f.yy > hip_y + 9.5)
    f.paint(hem, GOLD, shadow=False, lw=0.6)
    # ---- breastplate
    ty0 = 58 + by
    chest = f.poly([(cx - 22, ty0), (cx + 22, ty0), (cx + 20, ty0 + 20), (cx + 14, ty0 + 33),
                    (cx - 14, ty0 + 33), (cx - 20, ty0 + 20)])
    f.paint(chest, STEEL)
    panel = f.poly([(cx - 12, ty0 + 2), (cx + 10, ty0 + 2), (cx + 8, ty0 + 30), (cx - 10, ty0 + 30)])
    f.paint(panel, tabard, shadow=False)
    # tower sigil
    f.paint(f.poly([(cx - 5.5, ty0 + 12), (cx + 3.5, ty0 + 12), (cx + 3, ty0 + 25), (cx - 5, ty0 + 25)]), GOLD, shadow=False, lw=0.6)
    for k in range(3):
        f.paint(f.rect(cx - 6.4 + k * 3.6, ty0 + 8.5, cx - 4.4 + k * 3.6, ty0 + 12.5), GOLD, shadow=False, lw=0.5)
    f.paint(f.ellipse(cx - 1, ty0 + 21, 1.3, 2.4), Mat('#06080f', '#0d1222', '#1a2240', '#24305a'), shadow=False, line=False)
    # belt
    f.paint(f.rect(cx - 20, ty0 + 31, cx + 20, ty0 + 37), LEATHER)
    f.paint(f.rect(cx - 4.5, ty0 + 30.5, cx + 3, ty0 + 37.5), GOLD, shadow=False, lw=0.6)
    # ---- right arm (screen right) gripping the halberd
    sh = (cx + 21, ty0 + 7)
    el = (cx + 26, ty0 + 20 + sw)
    limb(f, sh, el, 6.4, 5.6, DARKSTEEL)
    limb(f, el, (hx, hy), 5.6, 5.0, STEEL)
    f.paint(f.ellipse(hx, hy + 1, 5.6, 5.0), DARKLEATHER)
    f.stroke([(hx - 4, hy - 1), (hx + 4, hy - 1)], 0.6, '#0d0806', 0.5)
    # ---- pauldrons
    for side, rx in ((1, 12.5), (-1, 13.5)):
        px_ = cx + side * 21
        f.paint(f.ellipse(px_, ty0 + 3, rx, 10), STEEL)
        f.paint(f.ellipse(px_ + side * 1, ty0 + 9, rx - 1.5, 5), STEEL, shadow=False)
        f.paint(f.ellipse(px_ + side * 1, ty0 + 9.6, rx - 1.6, 1.2) , GOLD, shadow=False, line=False)
        f.dots([(px_ - 5, ty0 + 1), (px_ + 5, ty0 + 1)], 1.0, '#d7e3f2', 0.85)
    # ---- great helm (big, chunky)
    hy0 = 40 + by
    f.paint(f.ellipse(cx, ty0 + 1, 9, 4), DARKSTEEL)
    helm = f.poly([(cx - 15, hy0 - 6), (cx - 11, hy0 - 16), (cx - 2, hy0 - 19), (cx + 3, hy0 - 19), (cx + 11, hy0 - 16),
                   (cx + 15, hy0 - 6), (cx + 15, hy0 + 10), (cx + 8, hy0 + 16), (cx - 8, hy0 + 16), (cx - 15, hy0 + 10)])
    f.paint(helm, STEEL)
    slit = f.rect(cx - 12.5, hy0 - 2, cx + 12.5, hy0 + 1.6)
    f.paint(slit, Mat('#030406', '#080a0e', '#10141a', '#181c22'), shadow=False, line=False)
    glow_eye(f, cx - 5, hy0 - 0.2, 1.4, '#a7ecff')
    glow_eye(f, cx + 4, hy0 - 0.2, 1.4, '#a7ecff')
    f.stroke([(cx - 0.5, hy0 + 3), (cx - 0.5, hy0 + 14)], 1.4, '#232c38', 0.75)
    for k in range(3):
        f.dots([(cx - 9 + k * 2.4, hy0 + 6 + k * 2.2), (cx + 8 - k * 2.4, hy0 + 6 + k * 2.2)], 0.55, '#05070a', 0.8)
    f.paint(f.poly([(cx - 2.2, hy0 - 19), (cx + 2.2, hy0 - 19), (cx + 1.6, hy0 - 25), (cx - 1.6, hy0 - 25)]), GOLD)
    plume = f.poly([(cx - 1, hy0 - 24), (cx + 4, hy0 - 31), (cx + 15, hy0 - 29), (cx + 21, hy0 - 20), (cx + 12, hy0 - 22),
                    (cx + 5, hy0 - 18)])
    f.paint(plume, red)
    f.stroke([(cx + 3, hy0 - 25), (cx + 12, hy0 - 26), (cx + 19, hy0 - 21)], 0.6, '#ffb3a0', 0.5)
    # ---- left arm + tower shield in front (screen left)
    swl = -1.0 if p.action else arm_swing(th, -1)
    sx, sy = cx - 25, 88 + by + swl * 1.4
    if p.action:
        sx, sy = cx - 20, 84 + by  # braced shield wall
    limb(f, (cx - 22, ty0 + 7), (cx - 28, ty0 + 20), 6.4, 5.6, DARKSTEEL)
    face = cloth('#10162c', '#1f3268', '#3b5ca4', '#82a6e4', bulge=0.32, tex=0.1)
    outer = [(sx - 17, sy - 30), (sx + 15, sy - 30), (sx + 16, sy + 10), (sx - 1, sy + 29), (sx - 18, sy + 10)]
    shield = f.poly(outer)
    f.paint(shield, face)
    inner = f.poly([(sx - 13.5, sy - 26.5), (sx + 11.5, sy - 26.5), (sx + 12.5, sy + 8.5), (sx - 1, sy + 24.5),
                    (sx - 14.5, sy + 8.5)])
    f.paint(shield & ~inner, GOLD, shadow=False, lw=0.6)
    # emblem: gold tower
    f.paint(f.poly([(sx - 7, sy - 10), (sx + 4, sy - 10), (sx + 3.4, sy + 9), (sx - 6.4, sy + 9)]), GOLD, shadow=False, lw=0.6)
    for k in range(3):
        f.paint(f.rect(sx - 8 + k * 4.4, sy - 15, sx - 5.6 + k * 4.4, sy - 10), GOLD, shadow=False, lw=0.5)
    f.paint(f.poly([(sx - 3.6, sy + 9), (sx + 1.2, sy + 9), (sx + 1.2, sy + 1), (sx - 1.2, sy - 1.5), (sx - 3.6, sy + 1)]),
            Mat('#06080f', '#0d1222', '#1a2240', '#24305a'), shadow=False, line=False)
    f.dots([(sx - 13.5, sy - 26), (sx + 11.5, sy - 26), (sx - 14.5, sy + 7), (sx + 12.5, sy + 7), (sx - 1, sy + 24)], 1.1, '#f3d98a')
    # battle wear
    f.stroke([(sx + 5, sy - 22), (sx + 9, sy - 15)], 0.5, '#0b1020', 0.6, clip=shield)
    f.stroke([(sx - 10, sy + 1), (sx - 7, sy + 6)], 0.5, '#0b1020', 0.5, clip=shield)
    return f


# ---------------------------------------------------------------- shared pieces
def robe(f, cx, top_y, hem_y, w_top, w_hem, mat, th=0.0, sway=1.0, folds=4, fold_col='#000000'):
    """A long robe from the waist down; the hem swings with the walk."""
    sw = math.sin(th) * sway
    pts = [(cx - w_top, top_y), (cx + w_top, top_y), (cx + w_hem + sw, hem_y - 2), (cx + w_hem * 0.55 + sw, hem_y + 1),
           (cx + sw * 0.5, hem_y - 1), (cx - w_hem * 0.55 + sw, hem_y + 1), (cx - w_hem + sw, hem_y - 2)]
    m = f.poly(pts)
    f.paint(m, mat)
    for k in range(folds):
        t = (k + 1) / (folds + 1)
        x0 = cx - w_top + 2 * w_top * t
        x1 = cx - w_hem + 2 * w_hem * t + sw
        f.stroke([(x0, top_y + 3), (x1, hem_y - 2)], 0.9, fold_col, 0.35, clip=m)
    return m


def hood(f, cx, cy, rx, ry, mat, tip=6.0, lean=0.0):
    pts = [(cx - rx, cy + ry * 0.7), (cx - rx * 1.05, cy - ry * 0.2), (cx - rx * 0.55, cy - ry * 0.9),
           (cx + lean, cy - ry - tip), (cx + rx * 0.55, cy - ry * 0.9), (cx + rx * 1.05, cy - ry * 0.2),
           (cx + rx, cy + ry * 0.7)]
    return f.paint(f.poly(pts), mat)


def staff(f, base, top, mat=None, r=1.7):
    return limb(f, base, top, r, r * 0.85, mat or WOOD)


def fist(f, x, y, r, mat):
    return f.paint(f.ellipse(x, y, r, r * 0.9), mat)


def face_shadow(f, cx, cy, rx, ry):
    m = f.ellipse(cx, cy, rx, ry)
    f.paint(m, Mat('#050407', '#0b0910', '#15111c', '#1e1828', rim=0), shadow=False, line=False)
    return m


# ---------------------------------------------------------------- raider
def axe(f, grip, angle, side, length=20, mat=None):
    """Hand axe held at grip; angle in radians from straight up."""
    gx, gy = grip
    ux, uy = math.sin(angle), -math.cos(angle)
    head = (gx + ux * length * 0.72, gy + uy * length * 0.72)
    butt = (gx - ux * length * 0.28, gy - uy * length * 0.28)
    limb(f, butt, head, 1.6, 1.4, WOOD)
    px, py = -uy * side, ux * side  # outward perpendicular
    hx, hy = head
    blade = f.blob([(hx - ux * 2, hy - uy * 2), (hx + px * 5 - ux * 5, hy + py * 5 - uy * 5),
                    (hx + px * 12 - ux * 6, hy + py * 12 - uy * 6), (hx + px * 13 + ux * 2, hy + py * 13 + uy * 2),
                    (hx + px * 11 + ux * 7, hy + py * 11 + uy * 7), (hx + px * 4 + ux * 4, hy + py * 4 + uy * 4)], steps=5)
    f.paint(blade, mat or STEEL)
    edge = f.capsule(hx + px * 12.2 - ux * 5, hy + py * 12.2 - uy * 5, hx + px * 11.5 + ux * 6, hy + py * 11.5 + uy * 6, 0.7)
    f.rgb[edge & blade] = f.rgb[edge & blade] * 0.3 + np.array([240, 248, 255.]) * 0.7
    f.paint(f.capsule(hx - ux * 1, hy - uy * 1, hx + ux * 2, hy + uy * 2, 2.0), DARKLEATHER, shadow=False)


def raider(frame, pal=None):
    """Nightpack raider: crouched hooded skirmisher with a fur mantle and twin hand-axes."""
    f = Frame(120, 140, seed=23)
    p = walk(frame)
    th = 1.2 if p.action else p.theta
    by = 3.0 if p.action else bob(th, 1.8)
    cx = 60
    red = cloth('#3a0a0c', '#7e1a1c', '#c03a34', '#f0806a')
    fur = Mat('#231a14', '#56432f', '#8d7152', '#c9ab84', tex=0.45, texscale=0.9, rim=0.4, bulge=0.9)
    trousers = cloth('#1d1712', '#3e3127', '#62503f', '#93806a')
    hip_y, foot_y = 98 + by, 131
    # flowing sash tails behind
    st = math.sin(th) * 2.5
    f.paint(f.blob([(cx + 6, hip_y - 2), (cx + 13, hip_y), (cx + 22 + st, hip_y + 14), (cx + 26 + st, hip_y + 24),
                    (cx + 19 + st, hip_y + 20), (cx + 10, hip_y + 8)], steps=6), red)
    L = legs(f, cx, hip_y, foot_y, 13, th, 6.0, 5.2, (trousers, trousers), DARKLEATHER, lift=5.5)
    for side, (hip, kn, an, lf, fw) in L.items():
        for k in range(3):  # leg wraps
            t = 0.35 + k * 0.2
            x = kn[0] + (an[0] - kn[0]) * t; y = kn[1] + (an[1] - kn[1]) * t
            f.stroke([(x - 4.6, y - 0.8), (x + 4.6, y + 0.8)], 0.9, '#c7b08c', 0.55)
        f.paint(f.blob([(an[0] - 6, an[1] - 4), (an[0] + 6, an[1] - 4), (an[0] + 5, an[1] - 0.5), (an[0] - 5, an[1] - 0.5)], steps=4), fur, shadow=False)
    ty0 = 62 + by
    # torso: V-shaped leather jerkin
    body = f.blob([(cx - 21, ty0 + 2), (cx, ty0 - 2), (cx + 21, ty0 + 2), (cx + 15, ty0 + 20), (cx + 12, hip_y + 3),
                   (cx, hip_y + 5), (cx - 12, hip_y + 3), (cx - 15, ty0 + 20)], steps=6)
    f.paint(body, LEATHER)
    f.fold([(cx - 9, ty0 + 10), (cx - 6, hip_y)], 0.9, clip=body)
    f.fold([(cx + 8, ty0 + 12), (cx + 6, hip_y)], 0.9, clip=body)
    # cross strap with studs
    strap = f.capsule(cx - 15, ty0 + 6, cx + 11, hip_y - 4, 2.2) & body
    f.paint(strap, DARKLEATHER, shadow=False)
    f.dots([(cx - 11 + k * 6, ty0 + 9 + k * 6.2) for k in range(4)], 0.9, '#d9c08a')
    f.paint(f.blob([(cx - 15, hip_y - 6), (cx + 15, hip_y - 6), (cx + 15, hip_y - 1), (cx - 15, hip_y - 1)], steps=3), DARKLEATHER)
    f.paint(f.blob([(cx - 3, hip_y - 7), (cx + 3, hip_y - 7), (cx + 3, hip_y), (cx - 3, hip_y)], steps=3), BRONZE, shadow=False, lw=0.6)
    f.paint(f.blob([(cx + 7, hip_y - 4), (cx + 13, hip_y - 4), (cx + 13, hip_y + 4), (cx + 7, hip_y + 4)], steps=3), LEATHER)  # pouch
    # sash knot
    f.paint(f.ellipse(cx + 5, hip_y - 3, 3.2, 2.6), red, shadow=False)
    # arms: muscular, bracers, axes in a low guard (or swung back in the dash)
    for side in (1, -1):
        swl = arm_swing(th, side) if not p.action else 0
        sh = (cx + side * 19, ty0 + 6)
        if p.action:
            hand = (cx + side * 34, ty0 + 10 - (6 if side < 0 else -2))
            ang = side * 2.3
        else:
            hand = (cx + side * 27, ty0 + 30 + swl * 3)
            ang = side * (0.35 + 0.12 * swl)
        el = (cx + side * 28, ty0 + 17 + (swl * 1.5 if not p.action else -2))
        limb(f, sh, el, 6.0, 5.0, SKIN)
        limb(f, el, hand, 5.0, 4.4, SKIN)
        br = f.capsule(el[0] + (hand[0] - el[0]) * 0.25, el[1] + (hand[1] - el[1]) * 0.25, hand[0], hand[1], 4.9)
        f.paint(br, DARKLEATHER, shadow=False)
        f.dots([((el[0] + hand[0]) / 2, (el[1] + hand[1]) / 2 + 1)], 0.8, '#cbb27c')
        axe(f, hand, ang, side, length=22)
        fist(f, hand[0], hand[1], 4.2, SKIN)
    # fur mantle over the shoulders
    mx = [(cx - 26, ty0 + 6), (cx - 22, ty0 - 4), (cx - 10, ty0 - 7), (cx + 10, ty0 - 7), (cx + 22, ty0 - 4), (cx + 26, ty0 + 6),
          (cx + 18, ty0 + 9), (cx + 12, ty0 + 13), (cx + 4, ty0 + 10), (cx - 4, ty0 + 13), (cx - 12, ty0 + 10), (cx - 18, ty0 + 13)]
    mant = f.blob(mx, steps=5)
    f.paint(mant, fur)
    for k in range(9):
        x = cx - 22 + k * 5.5
        f.stroke([(x, ty0 + 2), (x + 1.2, ty0 + 9 + (k % 3))], 0.6, '#1a130e', 0.4, clip=mant)
    # head: big hood with a drooping peak, dark face, red mask, amber eyes
    hy0 = 44 + by + (3 if p.action else 0)
    hd = f.blob([(cx - 15, hy0 + 11), (cx - 17, hy0 - 2), (cx - 12, hy0 - 13), (cx - 2, hy0 - 18), (cx + 9, hy0 - 17),
                 (cx + 18, hy0 - 12), (cx + 24, hy0 - 14), (cx + 20, hy0 - 6), (cx + 17, hy0 + 2), (cx + 15, hy0 + 11)], steps=6)
    f.paint(hd, DARKLEATHER)
    f.fold([(cx - 9, hy0 - 12), (cx - 13, hy0 + 6)], 0.8, clip=hd)
    face = f.blob([(cx - 10, hy0 + 8), (cx - 11, hy0 - 2), (cx - 6, hy0 - 9), (cx + 6, hy0 - 9), (cx + 11, hy0 - 2), (cx + 10, hy0 + 8)], steps=5)
    f.paint(face, Mat('#040305', '#0a080c', '#131017', '#1c1820', rim=0), shadow=False, line=False)
    f.paint(f.blob([(cx - 10, hy0 + 2), (cx + 10, hy0 + 2), (cx + 9, hy0 + 10), (cx, hy0 + 14), (cx - 9, hy0 + 10)], steps=5), red, shadow=False)
    f.fold([(cx - 5, hy0 + 4), (cx - 2, hy0 + 11)], 0.6, dark=0.3)
    glow_eye(f, cx - 4.4, hy0 - 1.5, 1.3, '#ffcf6a')
    glow_eye(f, cx + 4.4, hy0 - 1.5, 1.3, '#ffcf6a')
    return f


# ---------------------------------------------------------------- casters
def sleeve_and_hand(f, el, h, r0, r1, mat, trim, hand_m):
    """A bell sleeve that opens toward the hand, with the hand emerging from it."""
    dx, dy = h[0] - el[0], h[1] - el[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    end = (h[0] - ux * 2.5, h[1] - uy * 2.5)
    pts = [(el[0] + px * r0, el[1] + py * r0), (end[0] + px * r1, end[1] + py * r1),
           (end[0] + ux * 1.5, end[1] + uy * 1.5), (end[0] - px * r1, end[1] - py * r1), (el[0] - px * r0, el[1] - py * r0),
           (el[0] - ux * r0 * 0.8, el[1] - uy * r0 * 0.8)]
    sl = f.blob(pts, steps=4)
    f.paint(sl, mat)
    if trim is not None:
        band = sl & f.capsule(end[0] - px * r1, end[1] - py * r1, end[0] + px * r1, end[1] + py * r1, 2.0)
        f.paint(band, trim, shadow=False, lw=0.5)
    opening = f.ellipse(end[0] + ux * 1.2, end[1] + uy * 1.2, r1 * 0.62, 2.0, rot=math.atan2(py, px))
    f.paint(opening & sl, Mat('#050407', '#0c0a10', '#16121c', '#201a28', rim=0), shadow=False, line=False)
    fist(f, h[0] + ux * 1.5, h[1] + uy * 1.5, 3.3, hand_m)


def caster(frame, seed, robe_m, under_m, mantle_m, head_fn, top_fn, trim_m=None, staff_m=None, hand_m=None,
           mantle_spikes=0, belt_fn=None, hem_tatters=True):
    """Shared caster body: flared robe, mantle, staff in the right hand, off-hand that casts."""
    f = Frame(120, 140, seed=seed)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 0.5 if p.action else bob(th, 1.0)
    cx = 58
    hand_m = hand_m or robe_m
    sw = arm_swing(th, 1)
    if p.action:
        top = (cx + 18, 8 + by); base = (cx + 36, 112 + by); hand = (cx + 28, 58 + by)
    else:
        top = (cx + 31, 18 + by + sw); base = (cx + 31, 131); hand = (cx + 31, 74 + by + sw * 2)
    staff(f, base, top, staff_m or WOOD, r=2.1)
    top_fn(f, top, p.action)
    # feet peek out under the hem
    for side in (-1, 1):
        s_ = 1 if side < 0 else -1
        lift = 0 if p.action else max(0, s_ * math.sin(th)) * 2.0
        fwd = 0 if p.action else s_ * math.cos(th)
        boot(f, (cx + side * 9, 127 + fwd - lift), side, DARKLEATHER, w=5.6, h=4.0)
    # robe: flared, swaying, tattered hem
    swy = math.sin(th) * 2.4
    ty0 = 58 + by
    pts = [(cx - 15, ty0 + 6), (cx, ty0 + 3), (cx + 15, ty0 + 6), (cx + 18, ty0 + 30), (cx + 24 + swy, 126), (cx + 17 + swy, 129),
           (cx + 10 + swy, 126), (cx + 3 + swy, 130), (cx - 4 + swy, 126), (cx - 11 + swy, 130), (cx - 18 + swy, 126),
           (cx - 25 + swy, 128), (cx - 18, ty0 + 30)]
    rm = f.blob(pts, steps=5)
    f.paint(rm, robe_m)
    panel = f.blob([(cx - 6, ty0 + 12), (cx + 6, ty0 + 12), (cx + 9 + swy * 0.6, 125), (cx + swy * 0.6, 128), (cx - 9 + swy * 0.6, 125)], steps=4)
    f.paint(panel & rm, under_m, shadow=False)
    for x0, x1 in ((-12, -19), (-4, -9), (12, 18), (5, 11)):
        f.fold([(cx + x0, ty0 + 30), (cx + x1 + swy, 124)], 1.0, clip=rm)
    if trim_m:
        hem = rm & (f.yy > 121)
        f.paint(hem, trim_m, shadow=False, lw=0.5)
    # belt / sash
    bm = f.blob([(cx - 17, ty0 + 26), (cx + 17, ty0 + 26), (cx + 17, ty0 + 31), (cx - 17, ty0 + 31)], steps=3)
    f.paint(bm, DARKLEATHER)
    if belt_fn:
        belt_fn(f, cx, ty0 + 29)
    # chest
    chest = f.blob([(cx - 17, ty0 + 6), (cx, ty0 + 2), (cx + 17, ty0 + 6), (cx + 16, ty0 + 27), (cx - 16, ty0 + 27)], steps=5)
    f.paint(chest, robe_m)
    f.paint(f.blob([(cx - 5, ty0 + 6), (cx + 5, ty0 + 6), (cx + 4, ty0 + 26), (cx - 4, ty0 + 26)], steps=3) & chest, under_m, shadow=False)
    # arms: wide sleeves
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 17, ty0 + 9)
        h = hand if side == 1 else ((cx - 30, ty0 - 12) if p.action else (cx - 24, ty0 + 30 + swl * 2.5))
        el = (cx + side * 26, (sh[1] + h[1]) / 2 + (0 if p.action and side < 0 else 4))
        limb(f, sh, el, 5.8, 5.6, robe_m)
        sleeve_and_hand(f, el, h, 5.6, 8.0, robe_m, trim_m, hand_m)
    if p.action:
        top_fn(f, (cx - 30, ty0 - 15), True, small=True)
    # mantle
    mx = [(cx - 25, ty0 + 10), (cx - 20, ty0 + 1), (cx - 8, ty0 - 3), (cx + 8, ty0 - 3), (cx + 20, ty0 + 1), (cx + 25, ty0 + 10),
          (cx + 15, ty0 + 15), (cx, ty0 + 18), (cx - 15, ty0 + 15)]
    if mantle_spikes:
        mx = [(cx - 25, ty0 + 10), (cx - 20, ty0 + 1), (cx - 8, ty0 - 3), (cx + 8, ty0 - 3), (cx + 20, ty0 + 1), (cx + 25, ty0 + 10),
              (cx + 19, ty0 + 20), (cx + 13, ty0 + 14), (cx + 7, ty0 + 22), (cx, ty0 + 15), (cx - 7, ty0 + 22), (cx - 13, ty0 + 14),
              (cx - 19, ty0 + 20)]
    mant = f.blob(mx, steps=5)
    f.paint(mant, mantle_m)
    head_fn(f, cx, 43 + by, p.action)
    return f


def _bone_mask_head(f, cx, hy0, act):
    robe_m = cloth('#1a1024', '#3b2650', '#62437e', '#9c7ab8')
    for side in (1, -1):  # curled ram horns behind the hood
        horn = f.blob([(cx + side * 8, hy0 - 5), (cx + side * 15, hy0 - 15), (cx + side * 24, hy0 - 19), (cx + side * 27, hy0 - 12),
                       (cx + side * 22, hy0 - 13), (cx + side * 16, hy0 - 7), (cx + side * 13, hy0 + 1)], steps=5)
        f.paint(horn, BONE)
        for k in range(3):
            f.stroke([(cx + side * (13 + k * 4), hy0 - 13 - k * 1.8), (cx + side * (15 + k * 4), hy0 - 9 - k * 1.8)], 0.6, '#5a4a32', 0.6, clip=horn)
    hd = f.blob([(cx - 15, hy0 + 12), (cx - 16, hy0 - 2), (cx - 9, hy0 - 14), (cx + 1, hy0 - 19), (cx + 10, hy0 - 14),
                 (cx + 16, hy0 - 2), (cx + 15, hy0 + 12)], steps=6)
    f.paint(hd, robe_m)
    f.paint(f.ellipse(cx, hy0 + 2, 10.5, 11), Mat('#040305', '#0a080c', '#131017', '#1c1820', rim=0), shadow=False, line=False)
    mask = f.blob([(cx - 8.5, hy0 - 5), (cx, hy0 - 8), (cx + 8.5, hy0 - 5), (cx + 8, hy0 + 5), (cx + 4, hy0 + 12),
                   (cx - 4, hy0 + 12), (cx - 8, hy0 + 5)], steps=5)
    f.paint(mask, BONE, shadow=False)
    for side in (1, -1):
        f.paint(f.ellipse(cx + side * 3.8, hy0, 2.7, 2.4), Mat('#050307', '#0a060e', '#140c1a', '#1e1428', rim=0), shadow=False, line=False)
        glow_eye(f, cx + side * 3.8, hy0, 1.0, '#e6aaff')
    f.paint(f.ellipse(cx, hy0 + 4.5, 1.2, 1.5), Mat('#050307', '#0a060e', '#140c1a', '#1e1428', rim=0), shadow=False, line=False)
    f.stroke([(cx - 4, hy0 + 8.5), (cx + 4, hy0 + 8.5)], 0.6, '#3a2e20', 0.8)
    for k in range(5):
        f.stroke([(cx - 3.2 + k * 1.6, hy0 + 7.4), (cx - 3.2 + k * 1.6, hy0 + 10)], 0.35, '#3a2e20', 0.7)
    f.stroke([(cx - 7, hy0 - 6), (cx - 2, hy0 + 3)], 0.9, '#9a2424', 0.85)  # war paint
    f.stroke([(cx + 2, hy0 - 6), (cx + 6, hy0 - 1)], 0.9, '#9a2424', 0.85)


def _violet_orb(f, top, act, small=False):
    tx, ty = top
    orb = glowmat('#3a0a6a', '#8a3ad8', '#d49aff', '#ffffff', glow=3.4 if act else 2.4)
    if small:
        f.paint(f.ellipse(tx, ty, 3.6, 3.6), orb)
        return
    for a in (-1.0, -0.35, 0.35, 1.0):
        limb(f, (tx, ty + 7), (tx + math.sin(a) * 8.5, ty - 2 - math.cos(a) * 4), 1.2, 0.7, BONE)
    for k, (dx, c) in enumerate(((-4, ('#3a1010', '#7a2a2a', '#b85a4a', '#e8a088')), (4, ('#141a2a', '#2a3a5a', '#4a6a8a', '#8aaccc')))):
        f.paint(f.blob([(tx + dx * 0.5, ty + 9), (tx + dx * 2.2, ty + 16), (tx + dx * 2.8, ty + 24), (tx + dx * 1.2, ty + 17)], steps=4), cloth(*c))
    f.paint(f.ellipse(tx, ty, 5.6, 5.6), orb)


def _ash_charms(f, cx, y):
    for k, x in enumerate((-10, -4, 5)):
        limb(f, (cx + x, y), (cx + x + 0.5, y + 7 + k), 0.8, 0.8, LEATHER)
        f.paint(f.ellipse(cx + x + 0.5, y + 8.5 + k, 2.0, 2.3), BONE)


def shaman(frame, pal=None):
    """Ashen Covenant shaman: ram-horned bone mask, violet robes, ritual orb."""
    return caster(frame, 31,
                  robe_m=cloth('#170d21', '#36224a', '#5c3e78', '#9878b6'),
                  under_m=cloth('#24201c', '#48423c', '#756d64', '#aca294'),
                  mantle_m=Mat('#1e1a17', '#4a433c', '#7c7266', '#b8ac98', tex=0.45, texscale=0.9, rim=0.4),
                  head_fn=_bone_mask_head, top_fn=_violet_orb,
                  trim_m=cloth('#2a1a0c', '#5a3a1a', '#8a6030', '#c09050', tex=0.05),
                  hand_m=Mat('#2a1a2a', '#6a4a5a', '#9a7480', '#cfa8b0', rim=0.3),
                  mantle_spikes=1, belt_fn=_ash_charms)


# ---------------------------------------------------------------- frostbinder
ICE = Mat('#1c3a5a', '#4f8fc0', '#a6dcf6', '#ffffff', spec=0.9, shine=30, rim=0.6, bulge=0.5)


def _ice_crown_head(f, cx, hy0, act):
    hood_m = cloth('#0f2238', '#1f4a74', '#3d79ae', '#86c0ea')
    furm = Mat('#5a6e86', '#a4b8cc', '#e0ecf6', '#ffffff', tex=0.45, texscale=0.9, rim=0.4)
    hd = f.blob([(cx - 15, hy0 + 12), (cx - 16, hy0 - 2), (cx - 10, hy0 - 13), (cx, hy0 - 17), (cx + 10, hy0 - 13),
                 (cx + 16, hy0 - 2), (cx + 15, hy0 + 12)], steps=6)
    f.paint(hd, hood_m)
    f.fold([(cx - 8, hy0 - 12), (cx - 13, hy0 + 8)], 0.8, clip=hd, dark=0.3)
    ring = f.ellipse(cx, hy0 + 2, 12, 12.5) & ~f.ellipse(cx, hy0 + 2.5, 9, 10)
    f.paint(ring & hd, furm, shadow=False)
    f.paint(f.ellipse(cx, hy0 + 2.5, 9, 10), Mat('#060a12', '#0c1420', '#16223a', '#203050', rim=0), shadow=False, line=False)
    for side in (1, -1):
        glow_eye(f, cx + side * 3.4, hy0 - 0.5, 1.2, '#bff4ff')
    # long frost beard of icicles
    beard = f.blob([(cx - 7, hy0 + 4), (cx + 7, hy0 + 4), (cx + 6, hy0 + 11), (cx + 3, hy0 + 18), (cx, hy0 + 23), (cx - 3, hy0 + 18),
                    (cx - 6, hy0 + 11)], steps=4)
    f.paint(beard, Mat('#6a86a6', '#b4cce2', '#eaf4fc', '#ffffff', tex=0.25, texscale=0.8, streak=1.5, rim=0.4))
    for x in (-3, 0, 3):
        f.stroke([(cx + x, hy0 + 6), (cx + x * 0.6, hy0 + 18)], 0.5, '#7a96b6', 0.6, clip=beard)
    for k, (dx, hgt) in enumerate(((-9, 7), (-4.5, 11), (0, 15), (4.5, 11), (9, 7))):
        sh = f.poly([(cx + dx - 2.2, hy0 - 12), (cx + dx, hy0 - 12 - hgt), (cx + dx + 2.2, hy0 - 12)])
        f.paint(sh, Mat('#1c3a5a', '#4f8fc0', '#bff0ff', '#ffffff', spec=0.9, shine=30, rim=0.6, bulge=0.5, glow=1.0))
    f.paint(f.blob([(cx - 11, hy0 - 13), (cx + 11, hy0 - 13), (cx + 11, hy0 - 10), (cx - 11, hy0 - 10)], steps=3), ICE, shadow=False)


def _ice_crystal(f, top, act, small=False):
    tx, ty = top
    cg = Mat('#1c3a5a', '#4f8fc0', '#bff0ff', '#ffffff', spec=0.9, shine=30, rim=0.6, bulge=0.5, glow=2.6 if act else 1.6)
    if small:
        f.paint(f.poly([(tx - 3, ty + 2), (tx, ty - 6), (tx + 3, ty + 2), (tx, ty + 5)]), cg)
        return
    for a, L in ((-0.7, 9), (0.7, 9), (-0.25, 6), (0.3, 7)):
        f.paint(f.poly([(tx - 1.6, ty + 5), (tx + math.sin(a) * L, ty - math.cos(a) * L), (tx + 1.6, ty + 5)]), ICE)
    f.paint(f.poly([(tx - 4.5, ty + 3), (tx, ty - 13), (tx + 4.5, ty + 3), (tx, ty + 9)]), cg)


def _frost_belt(f, cx, y):
    f.paint(f.poly([(cx - 3, y - 3), (cx, y - 7), (cx + 3, y - 3), (cx, y + 3)]), ICE, shadow=False)


def frostbinder(frame, pal=None):
    """Frostvein frostbinder: pale hooded ice mage with a shard crown and crystal staff."""
    return caster(frame, 41,
                  robe_m=cloth('#0f2238', '#1f4a74', '#3d79ae', '#86c0ea'),
                  under_m=cloth('#5a6e86', '#9fb4cc', '#d6e4f2', '#ffffff', tex=0.08),
                  mantle_m=Mat('#5a6e86', '#a4b8cc', '#e0ecf6', '#ffffff', tex=0.45, texscale=0.9, rim=0.4),
                  head_fn=_ice_crown_head, top_fn=_ice_crystal,
                  trim_m=Mat('#5a6e86', '#9fb4cc', '#e8f2fa', '#ffffff', spec=0.4, rim=0.3),
                  staff_m=Mat('#2a3644', '#56687c', '#8ea2b8', '#d0dcea', spec=0.5, rim=0.3),
                  hand_m=Mat('#3a5a7a', '#8aa6c2', '#c8dcee', '#ffffff', rim=0.2),
                  belt_fn=_frost_belt)


# ---------------------------------------------------------------- thornweaver
LEAF = Mat('#14280e', '#2f5a1c', '#5c9a34', '#a8dc6a', tex=0.3, texscale=1.0, rim=0.35, bulge=0.8)
BARK = Mat('#1e140c', '#46301c', '#715234', '#a37f56', tex=0.35, texscale=1.2, streak=2.0, rim=0.25)


def _antler_head(f, cx, hy0, act):
    for side in (1, -1):  # branching antlers of living wood
        limb(f, (cx + side * 7, hy0 - 8), (cx + side * 17, hy0 - 24), 1.8, 1.2, BARK)
        limb(f, (cx + side * 12, hy0 - 16), (cx + side * 22, hy0 - 18), 1.3, 0.9, BARK)
        limb(f, (cx + side * 15, hy0 - 21), (cx + side * 13, hy0 - 30), 1.2, 0.8, BARK)
        f.paint(f.ellipse(cx + side * 22, hy0 - 19, 2.6, 1.8, rot=0.5 * side), LEAF)
        f.paint(f.ellipse(cx + side * 13, hy0 - 30, 2.2, 1.6, rot=-0.4 * side), LEAF)
    hood_m = cloth('#16240e', '#2c4a1c', '#4a7430', '#86b05a', tex=0.2)
    hd = f.blob([(cx - 15, hy0 + 12), (cx - 16, hy0 - 2), (cx - 10, hy0 - 13), (cx, hy0 - 17), (cx + 10, hy0 - 13),
                 (cx + 16, hy0 - 2), (cx + 15, hy0 + 12)], steps=6)
    f.paint(hd, hood_m)
    for k in range(5):  # leaf trim on the hood
        x = cx - 13 + k * 6.5
        f.paint(f.ellipse(x, hy0 - 10 + abs(k - 2) * 3, 3.2, 2.0, rot=0.6 * (k - 2) / 2), LEAF, shadow=False)
    f.paint(f.ellipse(cx, hy0 + 2, 9.5, 10.5), Mat('#040604', '#080d07', '#10180e', '#182216', rim=0), shadow=False, line=False)
    for side in (1, -1):
        glow_eye(f, cx + side * 3.6, hy0 + 0.5, 1.2, '#b6ff6a')
    f.stroke([(cx - 4, hy0 + 6), (cx - 1, hy0 + 9), (cx + 3, hy0 + 7)], 0.6, '#2a4a1a', 0.7)  # bark-mouth


def _thorn_top(f, top, act, small=False):
    tx, ty = top
    bloom = glowmat('#3a5a0a', '#7ac02a', '#d6ff7a', '#ffffff', glow=3.0 if act else 1.8)
    if small:
        f.paint(f.ellipse(tx, ty, 3.4, 3.4), bloom)
        return
    for a in (-1.1, -0.4, 0.4, 1.1):  # curling thorn branches
        limb(f, (tx, ty + 6), (tx + math.sin(a) * 10, ty - math.cos(a) * 6), 1.4, 0.6, BARK)
    for k in range(5):
        a = -1.2 + k * 0.6
        f.paint(f.poly([(tx + math.sin(a) * 6 - 1, ty + 4 - math.cos(a) * 3), (tx + math.sin(a) * 9, ty + 1 - math.cos(a) * 7),
                        (tx + math.sin(a) * 6 + 1, ty + 4 - math.cos(a) * 3)]), BONE, shadow=False, lw=0.4)
    f.paint(f.ellipse(tx, ty, 4.6, 4.6), bloom)


def _vine_belt(f, cx, y):
    f.stroke([(cx - 16, y - 1), (cx - 8, y + 1), (cx, y - 1), (cx + 8, y + 1), (cx + 16, y - 1)], 1.4, '#3a6a20', 0.9)
    for x in (-12, -2, 9):
        f.paint(f.ellipse(cx + x, y + 1, 2.6, 1.6, rot=0.4), LEAF, shadow=False)


def thornweaver(frame, pal=None):
    """Thornwake weaver: antlered druid in leaf-trimmed robes with a blooming thorn staff."""
    return caster(frame, 53,
                  robe_m=cloth('#1a2410', '#33471e', '#567234', '#93ad6a', tex=0.2),
                  under_m=cloth('#2a1c10', '#56402a', '#866a4a', '#bca07a', tex=0.2),
                  mantle_m=LEAF, head_fn=_antler_head, top_fn=_thorn_top,
                  trim_m=Mat('#1e140c', '#46301c', '#715234', '#a37f56', tex=0.2, rim=0.25),
                  staff_m=BARK, hand_m=Mat('#2a2014', '#5a4a30', '#8a7650', '#c0aa80', rim=0.25),
                  mantle_spikes=1, belt_fn=_vine_belt)



# ---------------------------------------------------------------- riftstalker
VOIDLEATHER = Mat('#0c0814', '#221a34', '#3e305a', '#6c5a94', tex=0.14, texscale=2.2, rim=0.55)


def dagger(f, grip, angle, length=15):
    gx, gy = grip
    ux, uy = math.sin(angle), -math.cos(angle)
    px, py = -uy, ux
    tip = (gx + ux * length, gy + uy * length)
    blade = f.blob([(gx + px * 2.2, gy + py * 2.2), (tip[0] + px * 3.0 - ux * 4, tip[1] + py * 3.0 - uy * 4), tip,
                    (gx - px * 1.2 + ux * length * 0.55, gy - py * 1.2 + uy * length * 0.55), (gx - px * 1.6, gy - py * 1.6)], steps=4)
    f.paint(blade, Mat('#1c1430', '#5a4a8a', '#b4a6ec', '#ffffff', spec=0.9, shine=26, rim=0.5, glow=0.9))
    f.paint(f.capsule(gx - px * 3.5, gy - py * 3.5, gx + px * 3.5, gy + py * 3.5, 1.1), GOLD, shadow=False)
    limb(f, (gx - ux * 5, gy - uy * 5), (gx, gy), 1.3, 1.3, DARKLEATHER)


def riftstalker(frame, pal=None):
    """Riftborne stalker: horned void-hooded assassin with reverse-grip daggers and rift-torn tatters."""
    f = Frame(120, 140, seed=61)
    p = walk(frame)
    th = 1.0 if p.action else p.theta
    by = 5.0 if p.action else bob(th, 1.6)
    cx = 60
    rift = glowmat('#3a0a6a', '#9a4af0', '#e0b0ff', '#ffffff', glow=2.4 if p.action else 1.4)
    if p.action:  # the blink: a violet afterimage behind the body
        ghost = f.blob([(cx - 26, 60), (cx - 8, 38), (cx + 10, 40), (cx + 30, 62), (cx + 22, 118), (cx - 22, 118)], steps=6)
        f.paint(ghost, Mat('#1a0a30', '#3a1a6a', '#6a3aaa', '#a87ae0', glow=3.0, rim=0, emissive=True), shadow=False, line=False)
        f.a[ghost] *= 0.55
    # tattered cloak behind
    sw = math.sin(th) * 2.5
    cloak = f.blob([(cx - 20, 58 + by), (cx + 20, 58 + by), (cx + 26 + sw, 100), (cx + 30 + sw, 124), (cx + 22 + sw, 119),
                    (cx + 17 + sw, 128), (cx + 10 + sw, 118), (cx + 2 + sw, 126), (cx - 6 + sw, 117), (cx - 14 + sw, 127),
                    (cx - 20 + sw, 118), (cx - 29 + sw, 123), (cx - 25 + sw, 100)], steps=5)
    f.paint(cloak, Mat('#06040c', '#140e22', '#2a2042', '#4e4070', tex=0.15, rim=0.5))
    for x0 in (-16, -4, 9, 20):  # glowing rift tears in the cloak
        f.stroke([(cx + x0 + sw * 0.5, 104), (cx + x0 + 3 + sw, 112), (cx + x0 + 1 + sw, 120)], 1.0, '#c88aff', 0.85, clip=cloak)
    hip_y, foot_y = 97 + by, 131
    legs(f, cx, hip_y, foot_y, 12, th, 5.4, 4.6, (VOIDLEATHER, VOIDLEATHER), DARKLEATHER, lift=5.0)
    ty0 = 62 + by
    body = f.blob([(cx - 17, ty0 + 2), (cx, ty0 - 1), (cx + 17, ty0 + 2), (cx + 13, ty0 + 20), (cx + 11, hip_y + 3),
                   (cx - 11, hip_y + 3), (cx - 13, ty0 + 20)], steps=6)
    f.paint(body, VOIDLEATHER)
    for k in range(4):  # wrapped bindings
        y = ty0 + 8 + k * 7
        f.stroke([(cx - 12, y + 2), (cx + 12, y - 2)], 1.0, '#08060e', 0.6, clip=body)
    f.paint(f.ellipse(cx, ty0 + 14, 3.6, 3.6), rift, shadow=False)  # rift sigil
    f.paint(f.blob([(cx - 13, hip_y - 5), (cx + 13, hip_y - 5), (cx + 13, hip_y), (cx - 13, hip_y)], steps=3), DARKLEATHER)
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 16, ty0 + 5)
        if p.action:
            hand = (cx + side * 12, ty0 + 20)
            ang = side * 2.6
        else:
            hand = (cx + side * 25, ty0 + 27 + swl * 3)
            ang = side * 2.7 + swl * 0.15
        el = (cx + side * 25, ty0 + 14)
        limb(f, sh, el, 5.0, 4.4, VOIDLEATHER)
        limb(f, el, hand, 4.4, 4.0, VOIDLEATHER)
        dagger(f, hand, ang)
        fist(f, hand[0], hand[1], 3.6, DARKLEATHER)
    # shoulder guards of dark plate
    for side in (1, -1):
        f.paint(f.blob([(cx + side * 9, ty0 - 2), (cx + side * 22, ty0 - 1), (cx + side * 25, ty0 + 7), (cx + side * 13, ty0 + 8)], steps=4),
                DARKSTEEL)
    # horned hood
    hy0 = 45 + by
    for side in (1, -1):
        horn = f.blob([(cx + side * 8, hy0 - 9), (cx + side * 13, hy0 - 18), (cx + side * 15, hy0 - 29), (cx + side * 18, hy0 - 17),
                       (cx + side * 14, hy0 - 6)], steps=5)
        f.paint(horn, Mat('#0a0810', '#2a2238', '#4c4064', '#8a7aac', spec=0.5, rim=0.5))
    hd = f.blob([(cx - 14, hy0 + 11), (cx - 16, hy0 - 2), (cx - 9, hy0 - 13), (cx, hy0 - 16), (cx + 9, hy0 - 13),
                 (cx + 16, hy0 - 2), (cx + 14, hy0 + 11), (cx, hy0 + 14)], steps=6)
    f.paint(hd, VOIDLEATHER)
    f.paint(f.ellipse(cx, hy0 + 2, 9.5, 10), Mat('#030206', '#07050c', '#0e0a16', '#161020', rim=0), shadow=False, line=False)
    for side in (1, -1):
        eye = f.blob([(cx + side * 1.5, hy0), (cx + side * 6.5, hy0 - 2.2), (cx + side * 5.5, hy0 + 0.6)], steps=3)
        f.paint(eye, rift, shadow=False, line=False)
    return f


# ---------------------------------------------------------------- sapper
def sapper(frame, pal=None):
    """Cinder sapper: soot-stained demolitionist with goggles, a powder keg and a lit bomb."""
    f = Frame(120, 140, seed=71)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 0.0 if p.action else bob(th, 1.6)
    cx = 58
    apron = Mat('#1e140c', '#4a3220', '#765236', '#ac8460', tex=0.25, texscale=1.6, rim=0.25, bulge=0.6)
    shirt = cloth('#3a1c0c', '#7a3a16', '#b45e28', '#e89a5a')
    bombm = Mat('#08080a', '#1e2026', '#3c4048', '#9aa4b4', spec=0.8, shine=24, rim=0.4)
    spark = glowmat('#6a2000', '#ff8a1a', '#ffe08a', '#ffffff', glow=2.6 if p.action else 1.8)
    # powder keg on the back (peeks above the right shoulder)
    keg = f.blob([(cx + 6, 40 + by), (cx + 22, 38 + by), (cx + 26, 52 + by), (cx + 24, 70 + by), (cx + 6, 72 + by), (cx + 3, 56 + by)], steps=5)
    f.paint(keg, WOOD)
    for y in (45, 62):
        f.paint(f.capsule(cx + 4, y + by, cx + 26, y - 1 + by, 1.4) & keg, DARKSTEEL, shadow=False)
    f.stroke([(cx + 12, 42 + by), (cx + 13, 34 + by), (cx + 17, 31 + by)], 0.9, '#2a1c10', 0.9)
    hip_y, foot_y = 100 + by, 131
    legs(f, cx, hip_y, foot_y, 12, th, 6.4, 5.6, (shirt, cloth('#2a1e14', '#4e3a28', '#76604a', '#a8927a')), DARKLEATHER, lift=4.0)
    ty0 = 64 + by
    body = f.blob([(cx - 20, ty0 + 2), (cx, ty0 - 2), (cx + 20, ty0 + 2), (cx + 21, ty0 + 22), (cx + 16, hip_y + 4),
                   (cx - 16, hip_y + 4), (cx - 21, ty0 + 22)], steps=6)  # barrel-chested
    f.paint(body, shirt)
    ap = f.blob([(cx - 13, ty0 + 4), (cx + 13, ty0 + 4), (cx + 15, hip_y + 12), (cx, hip_y + 14), (cx - 15, hip_y + 12)], steps=5)
    f.paint(ap, apron)
    f.fold([(cx - 6, ty0 + 14), (cx - 7, hip_y + 10)], 0.9, clip=ap)
    f.fold([(cx + 6, ty0 + 16), (cx + 7, hip_y + 10)], 0.9, clip=ap)
    for k in range(3):  # bandolier of small charges
        x, y = cx - 9 + k * 7, ty0 + 10 + k * 5
        f.paint(f.ellipse(x, y, 3.0, 3.4), bombm, shadow=True)
    f.stroke([(cx - 18, ty0 + 2), (cx + 14, ty0 + 24)], 1.6, '#2a1c10', 0.85, clip=body)
    f.tint(f.ellipse(cx - 8, ty0 + 28, 7, 5) & ap, '#140c08', 0.45)  # soot
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 19, ty0 + 6)
        if side < 0 and p.action:
            hand = (cx - 22, ty0 - 22)
        elif side < 0:
            hand = (cx - 27, ty0 + 24 + swl * 3)
        else:
            hand = (cx + 26, ty0 + 28 + swl * 3)
        el = (cx + side * 27, (sh[1] + hand[1]) / 2 + (0 if hand[1] < sh[1] else 2))
        limb(f, sh, el, 6.0, 5.4, shirt)
        limb(f, el, hand, 5.4, 5.0, SKIN)
        f.paint(f.capsule(el[0], el[1], (el[0] + hand[0]) / 2, (el[1] + hand[1]) / 2, 5.6), DARKLEATHER, shadow=False)
        if side < 0:  # the lit bomb
            bx, byy = hand[0], hand[1] - 7
            f.paint(f.ellipse(bx, byy, 7.2, 7.2), bombm)
            f.paint(f.rect(bx - 2, byy - 9.5, bx + 2, byy - 6), BRONZE)
            f.stroke([(bx, byy - 9), (bx + 2, byy - 13), (bx + 5, byy - 14)], 0.9, '#3a2a1a', 1.0)
            f.paint(f.ellipse(bx + 5.5, byy - 14.5, 2.6 if p.action else 1.9, 2.6 if p.action else 1.9), spark)
            for a in range(5):
                ang = a * 1.26 + frame
                f.stroke([(bx + 5.5, byy - 14.5), (bx + 5.5 + math.cos(ang) * 4.5, byy - 14.5 + math.sin(ang) * 4.5)], 0.5, '#ffd27a', 0.9)
        else:  # a mallet
            limb(f, (hand[0], hand[1] + 9), (hand[0] + 2, hand[1] - 14), 1.5, 1.4, WOOD)
            f.paint(f.blob([(hand[0] - 4, hand[1] - 20), (hand[0] + 8, hand[1] - 20), (hand[0] + 8, hand[1] - 12), (hand[0] - 4, hand[1] - 12)], steps=3), DARKSTEEL)
        fist(f, hand[0], hand[1], 4.2, SKIN)
    # head: leather cap, brass goggles pushed up, soot-smeared face, ginger beard
    hy0 = 47 + by
    f.paint(f.ellipse(cx, hy0 + 1, 12.5, 12.5), SKIN)
    ginger = Mat('#3a1606', '#8a3c12', '#c8662a', '#f0a060', tex=0.35, texscale=0.8, streak=1.2, rim=0.3)
    beard = f.blob([(cx - 12, hy0 + 3), (cx - 7, hy0 + 6), (cx + 7, hy0 + 6), (cx + 12, hy0 + 3), (cx + 11, hy0 + 11), (cx + 5, hy0 + 18),
                    (cx - 5, hy0 + 18), (cx - 11, hy0 + 11)], steps=5)
    f.paint(beard, ginger)
    f.paint(f.blob([(cx - 8, hy0 + 4.5), (cx - 1, hy0 + 3.5), (cx + 1, hy0 + 3.5), (cx + 8, hy0 + 4.5), (cx + 5, hy0 + 7), (cx - 5, hy0 + 7)], steps=3),
            ginger, shadow=False)  # moustache
    f.paint(f.ellipse(cx, hy0 + 2, 2.4, 2.2), SKIN, shadow=False)  # nose
    for side in (1, -1):
        f.paint(f.ellipse(cx + side * 4.6, hy0 - 1.5, 1.7, 1.6), Mat('#050305', '#0c0808', '#1a1010', '#2a1a1a', rim=0), shadow=False, line=False)
        f.dots([(cx + side * 4.6 - 0.4, hy0 - 2.0)], 0.5, '#fff0d0', 0.95)
        f.stroke([(cx + side * 2.6, hy0 - 4.2), (cx + side * 6.8, hy0 - 4.6)], 0.9, '#5a2a10', 0.9)  # brows
    f.tint(f.ellipse(cx + 7, hy0 + 1, 3.6, 2.8), '#2a1a14', 0.3)  # soot smudge
    cap = f.blob([(cx - 13, hy0 - 3), (cx - 10, hy0 - 12), (cx, hy0 - 15), (cx + 10, hy0 - 12), (cx + 13, hy0 - 3)], steps=5)
    f.paint(cap, LEATHER)
    for side in (1, -1):
        g = f.ellipse(cx + side * 5, hy0 - 9.5, 4.4, 4.0)
        f.paint(g, BRONZE)
        f.paint(f.ellipse(cx + side * 5, hy0 - 9.5, 2.6, 2.4), Mat('#3a1a04', '#b8601a', '#ffb44a', '#fff0c0', spec=1.0, shine=30, rim=0.3), shadow=False)
    f.stroke([(cx - 12, hy0 - 9.5), (cx + 12, hy0 - 9.5)], 1.1, '#1a120a', 0.6, clip=cap)
    return f


# ---------------------------------------------------------------- banneret
GILT = Mat('#3a240a', '#8a6020', '#d2a446', '#fff2bc', spec=0.75, shine=18, rim=0.35, tex=0.08)
IVORY = cloth('#5a4a34', '#a8946e', '#e2d2aa', '#fffaea', tex=0.1)


def banneret(frame, pal=None):
    """Gilded Remnant banneret: gilt-plated knight bearing a tall war standard that ripples as he marches."""
    f = Frame(120, 140, seed=83)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 1.0 if p.action else bob(th, 1.1)
    cx = 54
    crimson = cloth('#3c0a10', '#801a24', '#be3440', '#f07a7a')
    sw = arm_swing(th, 1)
    # standard: pole in the right hand, cloth rippling to the right
    hx, hy = (cx + 25, 72 + by + sw * 1.4) if not p.action else (cx + 24, 46 + by)
    pole_top = (hx + 1, 4 + by) if not p.action else (hx + 1, -2 + by)
    limb(f, (hx, hy + 30 if not p.action else hy + 40), pole_top, 1.8, 1.6, WOOD)
    f.paint(f.ellipse(pole_top[0], pole_top[1] + 1, 2.6, 2.6), GILT)
    ph = frame * 1.05
    top_y = pole_top[1] + 8
    pts_top = [(hx + 2 + k * 6, top_y + math.sin(ph + k * 0.9) * 1.6) for k in range(6)]
    pts_bot = [(hx + 2 + k * 6, top_y + 34 + math.sin(ph + k * 0.9 + 0.6) * 2.2 - (k == 5) * 6) for k in range(6)]
    tail = [(hx + 33, top_y + 24 + math.sin(ph + 4.6) * 2), (hx + 37, top_y + 37 + math.sin(ph + 5) * 2), (hx + 28, top_y + 30)]
    flag = f.poly(pts_top + [pts_top[-1]] + tail + pts_bot[::-1][1:])
    f.paint(flag, crimson)
    for k in range(1, 5):
        f.fold([(hx + 2 + k * 6, top_y + 2), (hx + 2 + k * 6 + 1, top_y + 30)], 0.9, clip=flag, dark=0.25, light=0.12)
    f.paint(f.capsule(hx + 2, top_y + 1, hx + 31, top_y + 1 + math.sin(ph + 4.5) * 1.6, 1.6), GILT, shadow=False)
    # gilded sun emblem on the standard
    ex, ey = hx + 16, top_y + 16 + math.sin(ph + 2.2) * 1.5
    for k in range(8):
        a = k * math.pi / 4
        f.paint(f.poly([(ex + math.cos(a + 0.25) * 3, ey + math.sin(a + 0.25) * 3), (ex + math.cos(a) * 8, ey + math.sin(a) * 8),
                        (ex + math.cos(a - 0.25) * 3, ey + math.sin(a - 0.25) * 3)]), GILT, shadow=False, lw=0.4)
    f.paint(f.ellipse(ex, ey, 4.2, 4.2), GILT, shadow=False, lw=0.5)
    if p.action:
        f.glow += 0  # banner glow comes from the rally aura below
        aura = f.ellipse(ex, ey, 13, 13)
        from scipy import ndimage as ndi
        g = ndi.gaussian_filter(aura.astype(np.float32), 4 * f.k)
        f.glow += g[..., None] * np.array([255, 210, 120.])[None, None, :] * 1.2
    hip_y, foot_y = 98 + by, 131
    legs(f, cx, hip_y, foot_y, 11, th, 6.2, 5.4, (DARKSTEEL, GILT), DARKSTEEL, lift=3.2, knee=GILT)
    ty0 = 60 + by
    # gilt tassets with an ivory front panel
    for side in (1, -1):
        t = f.blob([(cx + side * 3, hip_y - 8), (cx + side * 18, hip_y - 8), (cx + side * 19, hip_y + 4), (cx + side * 15, hip_y + 8),
                    (cx + side * 5, hip_y + 6)], steps=4)
        f.paint(t, GILT)
        f.stroke([(cx + side * 4, hip_y - 1.5), (cx + side * 18.5, hip_y - 1.5)], 0.8, '#3a240a', 0.6, clip=t)
    sk = f.blob([(cx - 7, hip_y - 8), (cx + 7, hip_y - 8), (cx + 7, hip_y + 13), (cx, hip_y + 16), (cx - 7, hip_y + 13)], steps=4)
    f.paint(sk, IVORY)
    f.fold([(cx - 1, hip_y - 4), (cx - 1.5, hip_y + 13)], 0.8, clip=sk)
    f.paint(sk & (f.yy > hip_y + 11), crimson, shadow=False, lw=0.5)
    chest = f.blob([(cx - 20, ty0 + 2), (cx, ty0 - 2), (cx + 20, ty0 + 2), (cx + 18, ty0 + 22), (cx + 13, ty0 + 32),
                    (cx - 13, ty0 + 32), (cx - 18, ty0 + 22)], steps=6)
    f.paint(chest, GILT)
    f.paint(f.blob([(cx - 8, ty0 + 4), (cx + 8, ty0 + 4), (cx + 7, ty0 + 31), (cx - 7, ty0 + 31)], steps=3) & chest, IVORY, shadow=False)
    f.paint(f.ellipse(cx, ty0 + 15, 3.4, 3.4), crimson, shadow=False, lw=0.5)
    f.tint(f.ellipse(cx - 13, ty0 + 22, 5, 7) & chest, '#3a3a2a', 0.35)  # tarnish
    f.tint(f.ellipse(cx + 14, ty0 + 8, 4, 4) & chest, '#3a3a2a', 0.3)
    f.paint(f.blob([(cx - 18, ty0 + 30), (cx + 18, ty0 + 30), (cx + 18, ty0 + 35), (cx - 18, ty0 + 35)], steps=3), DARKLEATHER)
    # arms
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 19, ty0 + 6)
        hand = (hx, hy) if side > 0 else ((cx - 26, ty0 + 30 + swl * 3) if not p.action else (cx - 28, ty0 + 14))
        el = (cx + side * 25, (sh[1] + hand[1]) / 2 + 2)
        limb(f, sh, el, 6.0, 5.4, DARKSTEEL)
        limb(f, el, hand, 5.4, 5.0, GILT)
        fist(f, hand[0], hand[1], 4.6, DARKSTEEL)
        f.paint(f.blob([(cx + side * 10, ty0 - 2), (cx + side * 23, ty0 - 3), (cx + side * 28, ty0 + 6), (cx + side * 24, ty0 + 12),
                        (cx + side * 12, ty0 + 9)], steps=5), GILT)
        f.dots([(cx + side * 20, ty0 + 2)], 1.0, '#fff0c0', 0.8)
    # sallet helm with a crimson crest and an open face
    hy0 = 44 + by
    f.paint(f.ellipse(cx, hy0 + 2, 11, 11), SKIN)
    f.paint(f.blob([(cx - 8, hy0 + 4), (cx + 8, hy0 + 4), (cx + 7, hy0 + 10), (cx, hy0 + 14), (cx - 7, hy0 + 10)], steps=4),
            Mat('#2a2a2a', '#6a6a6a', '#a6a6a2', '#e0e0d8', tex=0.3, texscale=0.8, rim=0.3), shadow=False)  # grey beard
    for side in (1, -1):
        f.paint(f.ellipse(cx + side * 4, hy0 + 0.5, 1.4, 1.3), Mat('#050305', '#0c0808', '#1a1010', '#2a1a1a', rim=0), shadow=False, line=False)
    helm = f.blob([(cx - 14, hy0 + 2), (cx - 13, hy0 - 9), (cx - 6, hy0 - 15), (cx + 6, hy0 - 15), (cx + 13, hy0 - 9), (cx + 14, hy0 + 2),
                   (cx + 10, hy0 - 3), (cx - 10, hy0 - 3)], steps=5)
    f.paint(helm, GILT)
    f.paint(f.blob([(cx - 12, hy0 + 6), (cx - 14, hy0), (cx - 10, hy0 + 1), (cx - 9, hy0 + 9)], steps=3), GILT, shadow=False)
    f.paint(f.blob([(cx + 12, hy0 + 6), (cx + 14, hy0), (cx + 10, hy0 + 1), (cx + 9, hy0 + 9)], steps=3), GILT, shadow=False)
    crest = f.blob([(cx - 3, hy0 - 14), (cx + 1, hy0 - 22), (cx + 8, hy0 - 25), (cx + 16, hy0 - 22), (cx + 10, hy0 - 18), (cx + 3, hy0 - 13)], steps=5)
    f.paint(crest, crimson)
    return f



# ---------------------------------------------------------------- warlord (chapter boss)
WARLORD_STYLES = {
    None: dict(armor=Mat('#0e0c10', '#2c2830', '#56505c', '#a8a0b4', spec=0.65, shine=20, rim=0.5, tex=0.06),
               trim=GOLD, cape=cloth('#2a0608', '#6a1016', '#a82028', '#e0605a'), eye='#ff5a3a',
               glow=('#5a0a04', '#e0401a', '#ffb07a', '#ffffff'), crack=None),
    'iron': dict(armor=Mat('#1a2230', '#4a5a70', '#90a6c0', '#f2f8ff', spec=0.9, shine=26, rim=0.55, tex=0.05),
                 trim=Mat('#2a3644', '#6a7c90', '#b8c8da', '#ffffff', spec=0.8, shine=24, rim=0.4),
                 cape=cloth('#0c1a2c', '#1c3a5e', '#3a6694', '#8ab8e2'), eye='#a6ecff',
                 glow=('#0a2a4a', '#3a9ae0', '#bff0ff', '#ffffff'), crack=None),
    'ember': dict(armor=Mat('#0a0606', '#241614', '#4a2c22', '#8a5a40', spec=0.45, shine=14, rim=0.45, tex=0.1),
                  trim=BRONZE, cape=cloth('#2a0c02', '#6a2406', '#b44a10', '#f09040'), eye='#ffcf4a',
                  glow=('#6a1a00', '#ff6a10', '#ffd27a', '#ffffff'), crack='#ff7a1a'),
    'rift': dict(armor=Mat('#0c0814', '#261c3a', '#4a3a6a', '#9a86c8', spec=0.7, shine=22, rim=0.6, tex=0.06),
                 trim=Mat('#2a1a3a', '#6a4a8a', '#b48ae0', '#f4e4ff', spec=0.7, shine=20, rim=0.4),
                 cape=cloth('#12061e', '#30104e', '#5a2a8a', '#a876d8'), eye='#e0a6ff',
                 glow=('#3a0a6a', '#9a4af0', '#e0b0ff', '#ffffff'), crack='#c88aff'),
}


def warlord(frame, pal=None):
    """Chapter warlord: horned plate, flowing cape and a two-handed greatsword raised for the fury strike."""
    st = WARLORD_STYLES[pal]
    A, T, C = st['armor'], st['trim'], st['cape']
    f = Frame(120, 140, seed=97, res=1.5)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 2.0 if p.action else bob(th, 0.9)
    cx = 60
    blade_m = Mat('#2a2a34', '#6a6e80', '#c0c6d8', '#ffffff', spec=0.95, shine=30, rim=0.5)
    sw = math.sin(th) * 2.6
    # cape behind, wide and heavy
    cape = f.blob([(cx - 24, 54 + by), (cx + 24, 54 + by), (cx + 34 + sw, 96), (cx + 38 + sw, 128), (cx + 26 + sw, 125),
                   (cx + 15 + sw, 131), (cx + 3 + sw, 125), (cx - 9 + sw, 131), (cx - 21 + sw, 125), (cx - 34 + sw, 129),
                   (cx - 32 + sw, 96)], steps=5)
    f.paint(cape, C)
    for x0, x1 in ((-20, -28), (-7, -10), (8, 10), (20, 28)):
        f.fold([(cx + x0, 66 + by), (cx + x1 + sw, 124)], 1.3, clip=cape)
    # greatsword: carried on the right shoulder, or raised overhead in the fury pose
    if p.action:
        grip = (cx + 2, 30 + by); tip = (cx - 22, -6)
    else:
        grip = (cx + 25, 88 + by + math.cos(th) * 1.5); tip = (cx + 44, 6 + by)
    gx, gy = grip
    ux, uy = tip[0] - gx, tip[1] - gy
    L = math.hypot(ux, uy); ux /= L; uy /= L
    px, py = -uy, ux
    guard = (gx + ux * 7, gy + uy * 7)
    blade = f.poly([(guard[0] + px * 3.6, guard[1] + py * 3.6), (tip[0] + px * 1.2 - ux * 6, tip[1] + py * 1.2 - uy * 6), tip,
                    (tip[0] - px * 1.2 - ux * 6, tip[1] - py * 1.2 - uy * 6), (guard[0] - px * 3.6, guard[1] - py * 3.6)])
    f.paint(blade, blade_m)
    f.stroke([(guard[0] + ux * 3, guard[1] + uy * 3), (tip[0] - ux * 8, tip[1] - uy * 8)], 0.8, '#3a3e4a', 0.6, clip=blade)
    if p.action or st['crack']:
        gl = Mat(*st['glow'], emissive=True, glow=3.2 if p.action else 1.2, rim=0)
        runes = f.capsule(guard[0] + ux * 6, guard[1] + uy * 6, tip[0] - ux * 14, tip[1] - uy * 14, 0.9) & blade
        f.paint(runes, gl, shadow=False, line=False)
    f.paint(f.capsule(guard[0] + px * 10, guard[1] + py * 10, guard[0] - px * 10, guard[1] - py * 10, 2.2), T)
    limb(f, (gx - ux * 8, gy - uy * 8), guard, 2.0, 2.0, DARKLEATHER)
    f.paint(f.ellipse(gx - ux * 9.5, gy - uy * 9.5, 3.0, 3.0), T)
    hip_y, foot_y = 94 + by, 132
    knee_m = Mat(*['#%02x%02x%02x' % tuple(int(v) for v in c) for c in T.stops], spec=T.spec, shine=T.shine, rim=T.rim)
    Lg = legs(f, cx, hip_y, foot_y, 13, th, 7.0, 6.4, (A, A), A, lift=3.0)
    for side, (hip, kn, an, lf, fw) in Lg.items():
        f.paint(f.ellipse(kn[0], kn[1], 4.6, 3.8), knee_m)
        f.paint(f.blob([(an[0] - 7.5, an[1] - 1), (an[0] - 6, an[1] - 8), (an[0] + 6, an[1] - 8), (an[0] + 7.5, an[1] - 1)], steps=3), A, shadow=False)
    ty0 = 58 + by
    # fauld / tassets
    for side in (1, -1):
        t = f.blob([(cx + side * 2, hip_y - 8), (cx + side * 20, hip_y - 8), (cx + side * 21, hip_y + 3), (cx + side * 15, hip_y + 7),
                    (cx + side * 4, hip_y + 5)], steps=4)
        f.paint(t, A)
        f.stroke([(cx + side * 3, hip_y - 2), (cx + side * 21.5, hip_y - 2)], 0.9, '#050405', 0.5, clip=t)
        f.paint(t & (f.yy > hip_y + 2), T, shadow=False, lw=0.5)
    tab = f.blob([(cx - 7, hip_y - 10), (cx + 7, hip_y - 10), (cx + 7, hip_y + 16), (cx, hip_y + 20), (cx - 7, hip_y + 16)], steps=4)
    f.paint(tab, C)
    # breastplate
    chest = f.blob([(cx - 23, ty0 + 2), (cx, ty0 - 2), (cx + 23, ty0 + 2), (cx + 21, ty0 + 22), (cx + 15, ty0 + 33), (cx, ty0 + 36),
                    (cx - 15, ty0 + 33), (cx - 21, ty0 + 22)], steps=6)
    f.paint(chest, A)
    f.stroke([(cx, ty0 + 2), (cx, ty0 + 34)], 1.0, '#050405', 0.45, clip=chest)
    # trim and a sigil: a skull-crown
    rimband = chest & ~f.blob([(cx - 20, ty0 + 4), (cx, ty0 + 1), (cx + 20, ty0 + 4), (cx + 18.5, ty0 + 21), (cx + 13, ty0 + 31), (cx, ty0 + 33.5),
                                (cx - 13, ty0 + 31), (cx - 18.5, ty0 + 21)], steps=6)
    f.paint(rimband, T, shadow=False, lw=0.5)
    f.paint(f.blob([(cx - 6, ty0 + 12), (cx + 6, ty0 + 12), (cx + 5, ty0 + 20), (cx, ty0 + 24), (cx - 5, ty0 + 20)], steps=4), T, shadow=False, lw=0.5)
    for k in (-4, 0, 4):
        f.paint(f.poly([(cx + k - 1.5, ty0 + 12.5), (cx + k, ty0 + 8), (cx + k + 1.5, ty0 + 12.5)]), T, shadow=False, lw=0.4)
    if st['crack']:
        for pts in (((cx - 16, ty0 + 8), (cx - 11, ty0 + 14), (cx - 13, ty0 + 22)), ((cx + 15, ty0 + 10), (cx + 12, ty0 + 18), (cx + 14, ty0 + 26))):
            f.stroke(list(pts), 0.9, st['crack'], 0.95, clip=chest)
    f.paint(f.blob([(cx - 21, ty0 + 33), (cx + 21, ty0 + 33), (cx + 21, ty0 + 39), (cx - 21, ty0 + 39)], steps=3), DARKLEATHER)
    f.paint(f.blob([(cx - 5, ty0 + 32), (cx + 5, ty0 + 32), (cx + 5, ty0 + 40), (cx - 5, ty0 + 40)], steps=3), T, shadow=False, lw=0.5)
    # arms: both on the sword in the fury pose; otherwise right on the hilt, left swinging
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 22, ty0 + 7)
        if p.action:
            hand = (gx + side * 1.5, gy + (2 if side < 0 else -2))
            el = (cx + side * 22, ty0 - 4)
        elif side > 0:
            hand = (gx, gy); el = (cx + 30, ty0 + 20)
        else:
            hand = (cx - 30, ty0 + 32 + swl * 2.5); el = (cx - 31, ty0 + 19)
        limb(f, sh, el, 7.2, 6.4, A)
        limb(f, el, hand, 6.4, 5.8, A)
        f.paint(f.ellipse(hand[0], hand[1], 5.4, 5.0), A)
    # spiked pauldrons
    for side in (1, -1):
        pa = f.blob([(cx + side * 9, ty0 - 3), (cx + side * 22, ty0 - 7), (cx + side * 33, ty0 + 2), (cx + side * 31, ty0 + 13),
                     (cx + side * 18, ty0 + 12)], steps=5)
        f.paint(pa, A)
        f.paint(pa & ~f.blob([(cx + side * 11, ty0 - 1), (cx + side * 22, ty0 - 4.5), (cx + side * 30.5, ty0 + 3), (cx + side * 29, ty0 + 10.5),
                              (cx + side * 18, ty0 + 9.5)], steps=5), T, shadow=False, lw=0.4)
        for k, (dx, dy) in enumerate(((16, -6), (24, -5), (30, 0))):
            f.paint(f.poly([(cx + side * (dx - 2.4), ty0 + dy + 1), (cx + side * (dx + 1), ty0 + dy - 9 + k), (cx + side * (dx + 2.4), ty0 + dy + 1.5)]), T)
    # horned great helm with a T-visor
    hy0 = 40 + by
    for side in (1, -1):
        horn = f.blob([(cx + side * 9, hy0 - 6), (cx + side * 17, hy0 - 12), (cx + side * 24, hy0 - 24), (cx + side * 22, hy0 - 37),
                       (cx + side * 28, hy0 - 25), (cx + side * 24, hy0 - 9), (cx + side * 13, hy0 + 1)], steps=5)
        f.paint(horn, BONE if pal is None else T)
        for k in range(3):
            f.stroke([(cx + side * (15 + k * 3), hy0 - 9 - k * 4.5), (cx + side * (19 + k * 3), hy0 - 6 - k * 4.5)], 0.6, '#2a2018', 0.5, clip=horn)
    helm = f.blob([(cx - 14, hy0 + 9), (cx - 14.5, hy0 - 4), (cx - 10, hy0 - 14), (cx, hy0 - 17), (cx + 10, hy0 - 14), (cx + 14.5, hy0 - 4),
                   (cx + 14, hy0 + 9), (cx + 4, hy0 + 18), (cx, hy0 + 20), (cx - 4, hy0 + 18)], steps=6)
    f.paint(helm, A)
    f.paint(helm & (f.yy < hy0 - 9), T, shadow=False, lw=0.4)
    for k in (-6, 0, 6):  # crown points
        f.paint(f.poly([(cx + k - 2, hy0 - 15), (cx + k, hy0 - 23 + abs(k) * 0.5), (cx + k + 2, hy0 - 15)]), T)
    visor = f.blob([(cx - 11, hy0 - 3), (cx + 11, hy0 - 3), (cx + 11, hy0 + 1), (cx + 2.4, hy0 + 1), (cx + 2.4, hy0 + 12), (cx - 2.4, hy0 + 12),
                    (cx - 2.4, hy0 + 1), (cx - 11, hy0 + 1)], steps=2)
    f.paint(visor, Mat('#020102', '#060406', '#0c080c', '#140e14', rim=0), shadow=False, line=False)
    for side in (1, -1):
        glow_eye(f, cx + side * 5.5, hy0 - 1, 1.6, st['eye'])
    if p.action:
        from scipy import ndimage as ndi
        aura = ndi.gaussian_filter(f.a.copy(), 5 * f.k) * 0.14
        f.glow += aura[..., None] * hexrgb(st['glow'][2])[None, None, :]
    return f


def warlord_iron(frame):
    return warlord(frame, 'iron')


def warlord_ember(frame):
    return warlord(frame, 'ember')


def warlord_rift(frame):
    return warlord(frame, 'rift')


# ---------------------------------------------------------------- siegebeast (commander)
HIDE = Mat('#1a1e14', '#4a5238', '#7c8a5c', '#b8c48e', tex=0.22, texscale=1.6, rim=0.4)
IRON = Mat('#0e0e10', '#2e2e34', '#5a5a64', '#a4a4b0', spec=0.55, shine=16, rim=0.45, tex=0.12, texscale=1.4)


def siegebeast(frame, pal=None):
    """Siege beast: a hulking iron-shackled brute swinging a ram-headed log maul."""
    f = Frame(120, 140, seed=109, res=1.5)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 3.0 if p.action else bob(th, 1.4)
    cx = 58
    # ram maul: over the right shoulder, or raised high with both fists for the crush
    if p.action:
        grip = (cx + 4, 34 + by); head = (cx - 14, 4)
    else:
        grip = (cx + 31, 92 + by + math.cos(th) * 2); head = (cx + 46, 30 + by)
    gx, gy = grip
    ux, uy = head[0] - gx, head[1] - gy
    L = math.hypot(ux, uy); ux /= L; uy /= L
    limb(f, (gx - ux * 10, gy - uy * 10), head, 3.6, 4.2, WOOD)
    for t in (0.3, 0.55):
        x, y = gx + (head[0] - gx) * t, gy + (head[1] - gy) * t
        f.paint(f.ellipse(x, y, 5.0, 5.0), IRON)
    ram = f.ellipse(head[0], head[1], 12, 10, rot=math.atan2(uy, ux))
    f.paint(ram, IRON)
    for side in (1, -1):  # ram horns curling off the iron cap
        hx, hy = head[0] - uy * 7 * side, head[1] + ux * 7 * side
        f.paint(f.blob([(hx, hy), (hx - uy * 7 * side + ux * 3, hy + ux * 7 * side + uy * 3), (hx - uy * 4 * side + ux * 9, hy + ux * 4 * side + uy * 9),
                        (hx + ux * 5, hy + uy * 5)], steps=4), BONE)
    f.dots([(head[0] + ux * 6, head[1] + uy * 6)], 1.4, '#c8c8d0', 0.8)
    hip_y, foot_y = 100 + by, 132
    # stumpy legs with wrapped shins
    L2 = legs(f, cx, hip_y, foot_y, 17, th, 9.6, 8.4, (HIDE, HIDE), IRON, lift=3.0)
    for side, (hip, kn, an, lf, fw) in L2.items():
        f.paint(f.capsule(kn[0], kn[1] + 4, an[0], an[1] - 3, 8.8), LEATHER, shadow=False)
        for k in range(3):
            y = kn[1] + 6 + k * 5
            f.stroke([(an[0] - 8, y), (an[0] + 8, y + 1)], 0.8, '#1a100a', 0.55)
    # loincloth
    f.paint(f.blob([(cx - 14, hip_y - 2), (cx + 14, hip_y - 2), (cx + 11 + math.sin(th) * 2, hip_y + 20), (cx - 11 + math.sin(th) * 2, hip_y + 20)], steps=4),
            cloth('#1e140c', '#4a3420', '#7a5a38', '#ac8a60', tex=0.3))
    ty0 = 54 + by
    # huge hunched torso with a pot belly
    torso = f.blob([(cx - 30, ty0 + 6), (cx - 18, ty0 - 4), (cx, ty0 - 6), (cx + 18, ty0 - 4), (cx + 30, ty0 + 6), (cx + 28, ty0 + 28),
                    (cx + 22, hip_y + 2), (cx, hip_y + 6), (cx - 22, hip_y + 2), (cx - 28, ty0 + 28)], steps=6)
    f.paint(torso, HIDE)
    belly = f.ellipse(cx, ty0 + 33, 17, 13)
    f.paint(belly & torso, Mat('#2a2a1a', '#6a6a48', '#9c9a6c', '#cccaa0', tex=0.2, rim=0.3), shadow=False)
    for k in range(4):
        f.stroke([(cx - 10 + k * 1.5, ty0 + 25 + k * 4.5), (cx + 10 - k * 1.5, ty0 + 25 + k * 4.5)], 0.6, '#3a3a24', 0.35, clip=belly)
    for pts in (((cx - 20, ty0 + 6), (cx - 14, ty0 + 16)), ((cx + 9, ty0 + 2), (cx + 16, ty0 + 14), (cx + 12, ty0 + 20))):  # scars
        f.stroke(list(pts), 0.8, '#d07a6a', 0.7, clip=torso)
    # iron harness: chest strap, chains, belt
    f.paint(f.capsule(cx - 26, ty0 + 2, cx + 18, hip_y - 6, 3.0) & torso, IRON, shadow=False)
    f.dots([(cx - 20 + k * 8.5, ty0 + 6 + k * 8.8) for k in range(5)], 1.1, '#c8c8d0', 0.8)
    f.paint(f.blob([(cx - 25, hip_y - 6), (cx + 25, hip_y - 6), (cx + 25, hip_y + 1), (cx - 25, hip_y + 1)], steps=3), DARKLEATHER)
    f.paint(f.ellipse(cx, hip_y - 2.5, 6, 5), IRON, shadow=False)
    f.paint(f.ellipse(cx, hip_y - 2.5, 2.4, 2.2), BONE, shadow=False)
    # arms: thick, iron bracers, chain links dangling from the left
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 27, ty0 + 6)
        if p.action:
            hand = (gx + side * 4, gy + (5 if side < 0 else -2)); el = (cx + side * 32, ty0 - 4)
        elif side > 0:
            hand = (gx, gy); el = (cx + 38, ty0 + 24)
        else:
            hand = (cx - 38, ty0 + 44 + swl * 3); el = (cx - 40, ty0 + 24)
        limb(f, sh, el, 11, 9.6, HIDE)
        limb(f, el, hand, 9.6, 8.6, HIDE)
        f.paint(f.capsule(el[0] + (hand[0] - el[0]) * 0.3, el[1] + (hand[1] - el[1]) * 0.3, el[0] + (hand[0] - el[0]) * 0.75,
                          el[1] + (hand[1] - el[1]) * 0.75, 9.4), IRON, shadow=False)
        f.paint(f.ellipse(hand[0], hand[1] + 1, 8.6, 7.8), HIDE)
        for k in range(3):
            f.stroke([(hand[0] - 6 + k * 4, hand[1] - 2), (hand[0] - 6 + k * 4, hand[1] + 4)], 0.6, '#1a1e14', 0.5)
        if side < 0 and not p.action:
            for k in range(4):
                f.paint(f.ellipse(hand[0] + 1, hand[1] + 9 + k * 4.2, 2.0, 2.6) & ~f.ellipse(hand[0] + 1, hand[1] + 9 + k * 4.2, 0.9, 1.4), IRON)
    # spiked iron pauldron on the left shoulder
    pa = f.blob([(cx - 14, ty0 - 6), (cx - 30, ty0 - 7), (cx - 42, ty0 + 4), (cx - 38, ty0 + 16), (cx - 22, ty0 + 12)], steps=5)
    f.paint(pa, IRON)
    for dx, dy in ((-24, -6), (-33, -4), (-39, 4)):
        f.paint(f.poly([(cx + dx - 2.6, ty0 + dy + 2), (cx + dx - 1, ty0 + dy - 9), (cx + dx + 2.6, ty0 + dy + 2.5)]), BONE)
    # small head sunk between the shoulders, iron jaw-cage and tusks
    hy0 = 46 + by
    f.paint(f.ellipse(cx, hy0 + 3, 14, 12.5), HIDE)
    brow = f.blob([(cx - 13, hy0 - 2), (cx, hy0 - 6), (cx + 13, hy0 - 2), (cx + 11, hy0 + 1), (cx - 11, hy0 + 1)], steps=4)
    f.paint(brow, HIDE, shadow=False)
    for side in (1, -1):
        f.paint(f.ellipse(cx + side * 5.5, hy0 + 2, 2.8, 2.2), Mat('#0a0402', '#140804', '#201008', '#2a160a', rim=0), shadow=False, line=False)
        glow_eye(f, cx + side * 5.5, hy0 + 2, 1.3, '#ffb03a')
    jaw = f.blob([(cx - 11, hy0 + 6), (cx + 11, hy0 + 6), (cx + 9, hy0 + 15), (cx - 9, hy0 + 15)], steps=4)
    f.paint(jaw, IRON)
    for k in range(-2, 3):
        f.stroke([(cx + k * 3.6, hy0 + 7), (cx + k * 3.6, hy0 + 14.5)], 0.7, '#050506', 0.7, clip=jaw)
    for side in (1, -1):
        f.paint(f.poly([(cx + side * 7, hy0 + 8), (cx + side * 11, hy0 - 1), (cx + side * 9.5, hy0 + 9)]), BONE)
    # iron skull cap with horns
    cap = f.blob([(cx - 13, hy0 - 1), (cx - 11, hy0 - 9), (cx, hy0 - 12), (cx + 11, hy0 - 9), (cx + 13, hy0 - 1)], steps=4)
    f.paint(cap, IRON)
    for side in (1, -1):
        f.paint(f.blob([(cx + side * 10, hy0 - 6), (cx + side * 19, hy0 - 12), (cx + side * 22, hy0 - 22), (cx + side * 24, hy0 - 10),
                        (cx + side * 14, hy0 - 1)], steps=4), BONE)
    return f



# ---------------------------------------------------------------- goblin
GOBSKIN = Mat('#1a2a0c', '#4a7420', '#86b03a', '#d0ec7a', tex=0.12, texscale=1.6, rim=0.35)


def goblin(frame, pal=None):
    """Mire goblin: big-eared, grinning skirmisher with a notched cleaver and a scrap buckler."""
    f = Frame(100, 112, seed=131)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 2 if p.action else bob(th, 1.8)
    cx = 50
    rag = cloth('#3a120c', '#7a2a1a', '#b04a2a', '#e08a5a', tex=0.25)
    hip_y, foot_y = 80 + by, 105
    legs(f, cx, hip_y, foot_y, 10, th, 4.6, 4.0, (GOBSKIN, GOBSKIN), DARKLEATHER, lift=4.5)
    ty0 = 54 + by
    body = f.blob([(cx - 14, ty0 + 2), (cx, ty0 - 1), (cx + 14, ty0 + 2), (cx + 15, ty0 + 16), (cx + 11, hip_y + 3), (cx - 11, hip_y + 3),
                   (cx - 15, ty0 + 16)], steps=5)
    f.paint(body, GOBSKIN)
    f.paint(f.blob([(cx - 13, ty0 + 12), (cx + 13, ty0 + 12), (cx + 12, hip_y + 4), (cx - 12, hip_y + 4)], steps=4) & body, LEATHER, shadow=False)
    f.paint(f.blob([(cx - 12, hip_y - 2), (cx + 12, hip_y - 2), (cx + 10 + math.sin(th) * 1.5, hip_y + 10), (cx + 2, hip_y + 7),
                    (cx - 4 + math.sin(th) * 1.5, hip_y + 11), (cx - 11, hip_y + 7)], steps=4), rag)
    f.paint(f.blob([(cx - 13, hip_y - 4), (cx + 13, hip_y - 4), (cx + 13, hip_y), (cx - 13, hip_y)], steps=3), DARKLEATHER)
    f.paint(f.ellipse(cx, hip_y - 2, 2.4, 2.2), BRONZE, shadow=False)
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 13, ty0 + 4)
        if p.action and side > 0:
            hand = (cx + 22, ty0 - 12)
        else:
            hand = (cx + side * 21, ty0 + 20 + swl * 2.5)
        el = (cx + side * 21, (sh[1] + hand[1]) / 2 + 1)
        limb(f, sh, el, 4.2, 3.6, GOBSKIN)
        limb(f, el, hand, 3.6, 3.4, GOBSKIN)
        if side > 0:  # notched cleaver
            ang = -0.4 if p.action else 0.25
            ux, uy = math.sin(ang), -math.cos(ang)
            limb(f, (hand[0] - ux * 4, hand[1] - uy * 4), (hand[0] + ux * 5, hand[1] + uy * 5), 1.3, 1.3, WOOD)
            bx, byy = hand[0] + ux * 5, hand[1] + uy * 5
            px_, py_ = -uy, ux
            cl = f.poly([(bx - px_ * 1.5, byy - py_ * 1.5), (bx + ux * 21 - px_ * 1.5, byy + uy * 21 - py_ * 1.5),
                         (bx + ux * 22 + px_ * 9, byy + uy * 22 + py_ * 9), (bx + ux * 12 + px_ * 10, byy + uy * 12 + py_ * 10),
                         (bx + ux * 9.5 + px_ * 7.5, byy + uy * 9.5 + py_ * 7.5), (bx + ux * 7 + px_ * 10, byy + uy * 7 + py_ * 10),
                         (bx + ux * 1 + px_ * 9.5, byy + uy * 1 + py_ * 9.5)])
            f.paint(cl, Mat('#2a2a2a', '#5e6064', '#a0a4aa', '#e8ecf0', spec=0.6, rim=0.4, tex=0.25, texscale=0.8))
            f.tint(f.ellipse(bx + ux * 12 + px_ * 3, byy + uy * 12 + py_ * 3, 2.6, 2) & cl, '#6a3412', 0.55)
        else:  # scrap buckler
            f.paint(f.ellipse(hand[0] - 2, hand[1] - 2, 8.5, 9), WOOD)
            f.paint(f.ellipse(hand[0] - 2, hand[1] - 2, 3, 3), IRON, shadow=False)
            for k in (-4, 0, 4):
                f.stroke([(hand[0] - 2 + k, hand[1] - 10), (hand[0] - 2 + k, hand[1] + 6)], 0.5, '#2a1a0c', 0.5,
                         clip=f.ellipse(hand[0] - 2, hand[1] - 2, 8.5, 9))
        fist(f, hand[0], hand[1], 3.4, GOBSKIN)
    # big head, long ears, wide grin
    hy0 = 38 + by
    for side in (1, -1):
        ear = f.blob([(cx + side * 9, hy0 - 4), (cx + side * 22, hy0 - 10), (cx + side * 27, hy0 - 12), (cx + side * 21, hy0 - 3),
                      (cx + side * 10, hy0 + 4)], steps=4)
        f.paint(ear, GOBSKIN)
        f.paint(f.blob([(cx + side * 12, hy0 - 3), (cx + side * 21, hy0 - 8), (cx + side * 18, hy0 - 3), (cx + side * 12, hy0 + 1)], steps=3),
                Mat('#4a1a14', '#8a3a2a', '#c06a4a', '#e8a080', rim=0.2), shadow=False, line=False)
    head = f.blob([(cx - 11, hy0 + 8), (cx - 13, hy0 - 3), (cx - 7, hy0 - 12), (cx + 6, hy0 - 12), (cx + 13, hy0 - 3), (cx + 11, hy0 + 8),
                   (cx, hy0 + 12)], steps=5)
    f.paint(head, GOBSKIN)
    f.paint(f.blob([(cx - 10, hy0 - 5), (cx - 6, hy0 - 12), (cx + 6, hy0 - 12), (cx + 10, hy0 - 5), (cx, hy0 - 7)], steps=4),
            Mat('#1a1a1c', '#3a3a40', '#6a6a74', '#b0b0bc', spec=0.5, rim=0.4, tex=0.25, texscale=0.8), shadow=False)  # dented cap
    for side in (1, -1):
        f.paint(f.ellipse(cx + side * 4.4, hy0 - 1, 2.6, 2.2), Mat('#4a2a00', '#c87a00', '#ffcc3a', '#fff4b0', rim=0), shadow=False)
        f.dots([(cx + side * 4.4, hy0 - 1)], 0.8, '#120804', 1.0)
        f.stroke([(cx + side * 1.6, hy0 - 4.6), (cx + side * 7.4, hy0 - 3.4)], 0.9, '#1a2a0c', 0.9)
    f.paint(f.ellipse(cx, hy0 + 2, 2.0, 1.8), GOBSKIN, shadow=False)
    mouth = f.blob([(cx - 7, hy0 + 5), (cx + 7, hy0 + 5), (cx + 4, hy0 + 9), (cx - 4, hy0 + 9)], steps=3)
    f.paint(mouth, Mat('#1a0404', '#3a0a0a', '#5a1a14', '#7a2a1a', rim=0), shadow=False, line=False)
    for x in (-4.5, -1.5, 1.5, 4.5):
        f.paint(f.poly([(cx + x - 1, hy0 + 5), (cx + x, hy0 + 7.5 - abs(x) * 0.2), (cx + x + 1, hy0 + 5)]), BONE, shadow=False, line=False)
    return f


# ---------------------------------------------------------------- skeleton
def skeleton(frame, pal=None):
    """Risen skeleton: rattling bones in a rusted helm, notched sword and a battered round shield."""
    f = Frame(110, 122, seed=149)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 1 if p.action else bob(th, 1.5)
    cx = 54
    rust = Mat('#1a1410', '#3e342c', '#6e6054', '#b0a090', spec=0.45, rim=0.35, tex=0.35, texscale=0.9)
    shieldm = Mat('#2a0a06', '#6a1a10', '#a83a22', '#e07a52', tex=0.2, rim=0.3, bulge=0.4)
    hip_y, foot_y = 84 + by, 116
    for side in (1, -1):  # bony legs
        hip, kn, an, lf, fw = leg_joints(cx, hip_y, foot_y, 10, side, th, lift_px=4.5)
        limb(f, hip, kn, 2.2, 2.0, BONE)
        f.paint(f.ellipse(kn[0], kn[1], 3.2, 3.0), BONE)
        limb(f, kn, an, 2.0, 1.8, BONE)
        f.paint(f.blob([(an[0] - 4, an[1]), (an[0] + side * 1 - 1, an[1] - 2), (an[0] + 5, an[1] + 0.5), (an[0] + 5, an[1] + 3), (an[0] - 4, an[1] + 3)], steps=3), BONE)
    # pelvis + tattered loincloth
    f.paint(f.blob([(cx - 9, hip_y - 4), (cx + 9, hip_y - 4), (cx + 6, hip_y + 4), (cx - 6, hip_y + 4)], steps=4), BONE)
    f.paint(f.blob([(cx - 7, hip_y - 1), (cx + 7, hip_y - 1), (cx + 6 + math.sin(th) * 2, hip_y + 12), (cx + 1, hip_y + 9),
                    (cx - 4 + math.sin(th) * 2, hip_y + 13), (cx - 6, hip_y + 8)], steps=4), cloth('#1a1410', '#3a2e24', '#5e4e3e', '#8a7a64', tex=0.3))
    ty0 = 50 + by
    limb(f, (cx, ty0 + 6), (cx, hip_y - 2), 1.9, 1.9, BONE)  # spine
    for k in range(4):  # ribcage
        y = ty0 + 8 + k * 5.5
        rib = f.blob([(cx - 12 + k, y), (cx, y - 2), (cx + 12 - k, y), (cx + 11 - k, y + 2.4), (cx, y + 0.6), (cx - 11 + k, y + 2.4)], steps=3)
        f.paint(rib, BONE)
    f.paint(f.capsule(cx - 14, ty0 + 4, cx + 14, ty0 + 4, 2.2), BONE)  # collarbones
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 14, ty0 + 4)
        if p.action and side > 0:
            hand = (cx + 18, ty0 - 14)
        else:
            hand = (cx + side * 21, ty0 + 22 + swl * 3)
        el = (cx + side * 20, (sh[1] + hand[1]) / 2 + 1)
        limb(f, sh, el, 2.0, 1.8, BONE)
        f.paint(f.ellipse(el[0], el[1], 2.6, 2.4), BONE)
        limb(f, el, hand, 1.8, 1.6, BONE)
        if side > 0:  # notched, rusted sword
            ang = -0.2 if p.action else 0.12
            ux, uy = math.sin(ang), -math.cos(ang)
            tip = (hand[0] + ux * 30, hand[1] + uy * 30)
            bl = f.blob([(hand[0] + ux * 4 - uy * 2.2, hand[1] + uy * 4 + ux * 2.2), (tip[0] - uy * 1.6, tip[1] + ux * 1.6), tip,
                         (tip[0] + uy * 1.6, tip[1] - ux * 1.6), (hand[0] + ux * 4 + uy * 2.2, hand[1] + uy * 4 - ux * 2.2)], steps=2)
            f.paint(bl, Mat('#2a2622', '#5e5852', '#a29a90', '#e8e2d8', spec=0.5, rim=0.4, tex=0.3, texscale=0.8))
            f.tint(f.ellipse(hand[0] + ux * 16, hand[1] + uy * 16, 2.5, 4) & bl, '#7a3a14', 0.6)
            f.tint(f.ellipse(hand[0] + ux * 24, hand[1] + uy * 24, 1.8, 2.5) & bl, '#7a3a14', 0.5)
            f.paint(f.capsule(hand[0] + ux * 3 - uy * 6, hand[1] + uy * 3 + ux * 6, hand[0] + ux * 3 + uy * 6, hand[1] + uy * 3 - ux * 6, 1.3), rust)
        else:  # round shield held in front
            sx_, sy_ = hand[0] + 1, hand[1] - 4
            sh_m = f.ellipse(sx_, sy_, 11, 11.5)
            f.paint(sh_m, shieldm)
            f.paint(sh_m & ~f.ellipse(sx_, sy_, 9, 9.5), rust, shadow=False, lw=0.5)
            f.paint(f.ellipse(sx_, sy_, 3.2, 3.2), rust, shadow=False)
            f.stroke([(sx_ - 4, sy_ - 8), (sx_ - 1, sy_ - 3), (sx_ - 3, sy_ + 2)], 0.7, '#1a0604', 0.8, clip=sh_m)
        f.paint(f.ellipse(hand[0], hand[1], 2.8, 2.6), BONE)
    # skull in a rusted helm
    hy0 = 37 + by
    skull = f.blob([(cx - 10, hy0 + 2), (cx - 10, hy0 - 6), (cx, hy0 - 11), (cx + 10, hy0 - 6), (cx + 10, hy0 + 2), (cx + 6, hy0 + 7),
                    (cx - 6, hy0 + 7)], steps=5)
    f.paint(skull, BONE)
    jaw = f.blob([(cx - 7, hy0 + 6), (cx + 7, hy0 + 6), (cx + 5, hy0 + 12), (cx - 5, hy0 + 12)], steps=3)
    f.paint(jaw, BONE)
    for k in range(-2, 3):
        f.stroke([(cx + k * 2.2, hy0 + 6), (cx + k * 2.2, hy0 + 9)], 0.5, '#3a3024', 0.8)
    for side in (1, -1):
        sock = f.ellipse(cx + side * 4.2, hy0 + 0.5, 3.0, 3.2)
        f.paint(sock, Mat('#060404', '#0e0a0a', '#181212', '#221a1a', rim=0), shadow=False, line=False)
        glow_eye(f, cx + side * 4.2, hy0 + 1, 0.9, '#7affd8')
    f.paint(f.poly([(cx - 1.4, hy0 + 6), (cx, hy0 + 3), (cx + 1.4, hy0 + 6)]), Mat('#060404', '#0e0a0a', '#181212', '#221a1a', rim=0), shadow=False, line=False)
    helm = f.blob([(cx - 12, hy0 - 2), (cx - 11, hy0 - 9), (cx - 4, hy0 - 14), (cx + 4, hy0 - 14), (cx + 11, hy0 - 9), (cx + 12, hy0 - 2),
                   (cx + 9, hy0 - 4), (cx - 9, hy0 - 4)], steps=4)
    f.paint(helm, rust)
    f.paint(f.capsule(cx, hy0 - 14, cx, hy0 - 2, 1.4), rust, shadow=False)
    f.tint(f.ellipse(cx - 6, hy0 - 8, 3, 2.4) & helm, '#7a3a14', 0.55)
    f.tint(f.ellipse(cx + 7, hy0 - 4, 2.4, 1.6) & helm, '#7a3a14', 0.5)
    return f


# ---------------------------------------------------------------- imp
IMPSKIN = Mat('#2a0814', '#6a1a30', '#b03a4a', '#ee8a80', tex=0.1, texscale=1.4, rim=0.45)
WING = Mat('#14040e', '#3a0e24', '#6a2040', '#a8506a', tex=0.15, rim=0.5, bulge=0.3)


def imp(frame, pal=None):
    """Ember imp: a small horned flier with leathery wings beating through the frames."""
    f = Frame(66, 66, seed=163)
    p = walk(frame)
    flap = math.sin(p.theta) if not p.action else 1.0
    cx, cy = 33, 36 + (-1.5 * flap)
    spark = glowmat('#6a1000', '#ff6a1a', '#ffd27a', '#ffffff', glow=1.6)
    # wings
    for side in (1, -1):
        tipy = cy - 10 - flap * 10
        wing = f.blob([(cx + side * 4, cy - 4), (cx + side * 14, tipy - 4), (cx + side * 28, tipy + 2), (cx + side * 22, cy + 2 - flap * 4),
                       (cx + side * 25, cy + 9 - flap * 3), (cx + side * 16, cy + 5 - flap * 2), (cx + side * 8, cy + 6)], steps=4)
        f.paint(wing, WING)
        for t in (0.35, 0.65):
            f.stroke([(cx + side * 6, cy - 3), (cx + side * (8 + 20 * t), tipy + 2 + 8 * t)], 0.6, '#0a0206', 0.7, clip=wing)
    # tail
    tw = math.sin(p.theta + 1) * 3
    limb(f, (cx + 2, cy + 8), (cx + 8 + tw, cy + 15), 1.1, 0.9, IMPSKIN, shadow=False)
    limb(f, (cx + 8 + tw, cy + 15), (cx + 13 + tw, cy + 13), 0.9, 0.8, IMPSKIN, shadow=False)
    f.paint(f.poly([(cx + 12 + tw, cy + 10.5), (cx + 17 + tw, cy + 12.5), (cx + 12.5 + tw, cy + 15.5)]), IMPSKIN)
    # body
    f.paint(f.blob([(cx - 6, cy - 3), (cx + 6, cy - 3), (cx + 7, cy + 6), (cx + 3, cy + 11), (cx - 3, cy + 11), (cx - 7, cy + 6)], steps=4), IMPSKIN)
    for side in (1, -1):  # dangling clawed legs and little arms
        limb(f, (cx + side * 3, cy + 9), (cx + side * 5, cy + 16 + flap * 0.8), 1.6, 1.3, IMPSKIN)
        limb(f, (cx + side * 6, cy - 1), (cx + side * 10, cy + 5 - (6 if p.action and side < 0 else 0)), 1.5, 1.3, IMPSKIN)
    if p.action:
        f.paint(f.ellipse(cx - 10, cy - 3, 3.2, 3.2), spark)
    # head with horns and a toothy grin
    hy = cy - 9
    for side in (1, -1):
        f.paint(f.blob([(cx + side * 4, hy - 4), (cx + side * 9, hy - 10), (cx + side * 8, hy - 4.5), (cx + side * 6, hy - 2)], steps=3), BONE)
    f.paint(f.ellipse(cx, hy, 8, 7), IMPSKIN)
    for side in (1, -1):
        f.paint(f.blob([(cx + side * 1.5, hy - 1.5), (cx + side * 5.5, hy - 2.8), (cx + side * 5, hy + 0.5), (cx + side * 1.8, hy + 0.5)], steps=3),
                glowmat('#6a3a00', '#ffb02a', '#fff08a', '#ffffff', glow=0.8), shadow=False, line=False)
    f.paint(f.blob([(cx - 4, hy + 2.5), (cx + 4, hy + 2.5), (cx + 2.4, hy + 5), (cx - 2.4, hy + 5)], steps=3),
            Mat('#1a0204', '#3a0608', '#5a0e10', '#7a1a1a', rim=0), shadow=False, line=False)
    for x in (-2.2, 0, 2.2):
        f.paint(f.poly([(cx + x - 0.7, hy + 2.6), (cx + x, hy + 4.2), (cx + x + 0.7, hy + 2.6)]), BONE, shadow=False, line=False)
    return f



# ---------------------------------------------------------------- warg
FUR = Mat('#0e1428', '#2a3a66', '#5068a4', '#9ab0e0', tex=0.42, texscale=0.8, streak=0.0, rim=0.5, bulge=0.9)
FURDARK = Mat('#080a16', '#1a2240', '#323e6a', '#6a78a8', tex=0.42, texscale=0.8, rim=0.5, bulge=0.9)


def warg(frame, pal=None):
    """Dire warg: a blue-black wolf in a low gallop, hackles up and jaws open."""
    f = Frame(132, 92, seed=181)
    p = walk(frame)
    th = 0.6 if p.action else p.theta
    lunge = 1 if p.action else 0
    by = -abs(math.sin(th)) * 2.0 - lunge * 2
    gy = 86

    def leg(shoulder, phase, length, mat, thick):
        a = math.sin(th + phase) * 0.55 - lunge * 0.3
        sx, sy = shoulder
        knee = (sx + math.sin(a) * length * 0.5 + 2, sy + math.cos(a) * length * 0.5)
        lift = max(0.0, -math.sin(th + phase)) * 5
        paw = (knee[0] + math.sin(a * 1.4) * length * 0.5 - 1, min(gy - 2, knee[1] + length * 0.5 - lift))
        limb(f, shoulder, knee, thick, thick * 0.75, mat)
        limb(f, knee, paw, thick * 0.72, thick * 0.6, mat)
        f.paint(f.ellipse(paw[0] - 1.5, paw[1] + 1, thick * 1.1, thick * 0.7), mat)
        for k in (-1, 0, 1):
            f.dots([(paw[0] - 3 + k * 1.8, paw[1] + 2.2)], 0.45, '#e8e0d0', 0.9)

    # far legs first, darker
    leg((96, 50 + by), 0.0, 29, FURDARK, 6.0)
    leg((52, 58 + by), math.pi * 0.9, 25, FURDARK, 5.6)
    # tail
    tw = math.sin(th * 2) * 3
    tail = f.blob([(104, 40 + by), (116, 30 + by + tw), (126, 22 + tw), (124, 30 + tw), (114, 42 + by + tw * 0.5), (106, 48 + by)], steps=5)
    f.paint(tail, FUR)
    # body: haunch, barrel, chest
    f.paint(f.ellipse(96, 44 + by, 16, 15), FUR)
    body = f.ellipse(72, 50 + by, 28, 15, rot=-0.12)
    f.paint(body, FUR)
    f.paint(f.ellipse(72, 58 + by, 22, 7, rot=-0.1) & body, Mat('#1a2034', '#3a4a6a', '#6a7a9a', '#a8b4cc', tex=0.35, texscale=0.8, rim=0.3), shadow=False)
    f.paint(f.ellipse(50, 54 + by, 17, 17), FUR)
    # near legs
    leg((100, 54 + by), math.pi * 0.35, 27, FUR, 6.6)
    leg((48, 62 + by), math.pi * 1.25, 23, FUR, 6.2)
    # bristling mane along the back and neck
    mane = [(30, 44), (36, 32), (42, 36), (46, 24), (52, 32), (58, 22), (63, 32), (70, 26), (74, 35), (82, 30), (86, 38), (92, 33), (96, 42),
            (80, 46), (60, 46), (44, 52)]
    mane = [(x, y + by) for x, y in mane]
    f.paint(f.poly(mane), FURDARK)
    for k in range(7):
        x = 40 + k * 8
        f.stroke([(x, 40 + by), (x + 2, 30 + by)], 0.5, '#7a8ac0', 0.35)
    # head: low and forward, snout toward the viewer's left
    hx, hy = 30, 54 + by + lunge * 3
    S_ = 1.3
    def P(x, y):
        return (hx + (x - hx) * S_, hy + (y - hy) * S_)
    for dx, dy in ((4, -14), (14, -12)):  # ears
        f.paint(f.poly([P(hx + dx - 4, hy - 6), P(hx + dx + 1, hy + dy - 4), P(hx + dx + 4, hy - 5)]), FURDARK)
        f.paint(f.poly([P(hx + dx - 1.6, hy - 6.5), P(hx + dx + 0.8, hy + dy), P(hx + dx + 2, hy - 6)]),
                Mat('#3a1010', '#7a2a2a', '#b05a4a', '#d89080', rim=0), shadow=False, line=False)
    skull = f.blob([P(hx - 6, hy - 9), P(hx + 8, hy - 11), P(hx + 17, hy - 4), P(hx + 15, hy + 6), P(hx + 4, hy + 9), P(hx - 6, hy + 5)], steps=5)
    f.paint(skull, FUR)
    jaw_open = 4 + (4 if p.action else 1.5 * abs(math.sin(th)))
    snout = f.blob([P(hx - 3, hy - 3), P(hx - 17, hy + 1), P(hx - 20, hy + 5), P(hx - 16, hy + 7), P(hx - 2, hy + 7)], steps=4)
    mouth = f.blob([P(hx - 2, hy + 6), P(hx - 17, hy + 6), P(hx - 14, hy + 6 + jaw_open), P(hx - 2, hy + 9 + jaw_open * 0.5)], steps=3)
    f.paint(mouth, Mat('#1a0204', '#4a0a0e', '#7a1a1a', '#a83a2a', rim=0), shadow=False)
    lower = f.blob([P(hx - 2, hy + 9 + jaw_open * 0.5), P(hx - 14, hy + 6 + jaw_open), P(hx - 13, hy + 8.5 + jaw_open), P(hx - 1, hy + 12 + jaw_open * 0.5)], steps=3)
    f.paint(lower, FUR)
    f.paint(snout, FUR)
    f.paint(f.ellipse(*P(hx - 19, hy + 2.5), 3.1, 2.6), Mat('#020204', '#0a0a10', '#181820', '#3a3a48', spec=0.8, rim=0), shadow=False)
    for x in (-15, -10, -5):  # fangs
        f.paint(f.poly([P(x + hx - 1.1, hy + 6.4), P(x + hx, hy + 9.4), P(x + hx + 1.1, hy + 6.4)]), BONE, shadow=False, line=False)
        f.paint(f.poly([P(x + hx, hy + 6 + jaw_open), P(x + hx + 1, hy + 3.5 + jaw_open), P(x + hx + 2, hy + 6 + jaw_open)]), BONE, shadow=False, line=False)
    eye = f.blob([P(hx - 2, hy - 3.5), P(hx + 4, hy - 5.5), P(hx + 3.5, hy - 2.5)], steps=3)
    f.paint(eye, glowmat('#6a0a00', '#ff3a1a', '#ffb07a', '#ffffff', glow=1.2), shadow=False, line=False)
    f.stroke([P(hx - 4, hy - 6), P(hx + 5, hy - 8)], 0.9, '#060812', 0.9)
    return f


# ---------------------------------------------------------------- ogre (elite)
OGRESKIN = Mat('#241a1e', '#5e4a4e', '#927a7a', '#cfb4a8', tex=0.2, texscale=1.4, rim=0.4)


def ogre(frame, pal=None):
    """Crownless ogre: a hunched war-painted brute with a spiked morning-star club."""
    f = Frame(120, 120, seed=199, res=1.5)
    p = walk(frame)
    th = 0.0 if p.action else p.theta
    by = 2.0 if p.action else bob(th, 1.4)
    cx = 62
    war = '#b8241e'
    # club: right hand (screen left), spiked iron head
    if p.action:
        grip = (cx - 22, 30 + by); head = (cx - 6, 4)
    else:
        grip = (cx - 40, 74 + by + math.cos(th) * 2); head = (cx - 50, 40 + by)
    gx, gy = grip
    limb(f, (gx + (gx - head[0]) * 0.15, gy + (gy - head[1]) * 0.15), head, 3.0, 3.4, WOOD)
    hx, hy = head
    for k in range(10):
        a = k * math.pi / 5
        f.paint(f.poly([(hx + math.cos(a + 0.26) * 9, hy + math.sin(a + 0.26) * 9), (hx + math.cos(a) * 17, hy + math.sin(a) * 17),
                        (hx + math.cos(a - 0.26) * 9, hy + math.sin(a - 0.26) * 9)]), BONE, shadow=False, lw=0.5)
    f.paint(f.ellipse(hx, hy, 11.5, 11.5), IRON)
    for k in range(6):
        a = k * math.pi / 3 + 0.5
        f.dots([(hx + math.cos(a) * 6, hy + math.sin(a) * 6)], 1.2, '#c8c8d0', 0.7)
    hip_y, foot_y = 92 + by, 114
    Lg = legs(f, cx, hip_y, foot_y, 16, th, 9.0, 8.0, (OGRESKIN, OGRESKIN), DARKLEATHER, lift=3.0)
    f.paint(f.blob([(cx - 16, hip_y - 4), (cx + 16, hip_y - 4), (cx + 14 + math.sin(th) * 2, hip_y + 12), (cx - 14 + math.sin(th) * 2, hip_y + 12)], steps=4),
            cloth('#1e140c', '#4a3420', '#7a5a38', '#ac8a60', tex=0.3))
    ty0 = 46 + by
    torso = f.blob([(cx - 30, ty0 + 8), (cx - 16, ty0 - 2), (cx, ty0 - 4), (cx + 16, ty0 - 2), (cx + 30, ty0 + 8), (cx + 26, ty0 + 30),
                    (cx + 20, hip_y), (cx, hip_y + 3), (cx - 20, hip_y), (cx - 26, ty0 + 30)], steps=6)
    f.paint(torso, OGRESKIN)
    f.paint(f.ellipse(cx, ty0 + 30, 16, 12) & torso, Mat('#2a2024', '#6a5658', '#9e8682', '#d2bcae', tex=0.2, rim=0.3), shadow=False)
    for side in (1, -1):  # pecs
        f.fold([(cx + side * 4, ty0 + 16), (cx + side * 18, ty0 + 19)], 1.0, clip=torso, dark=0.3)
    f.stroke([(cx + 8, ty0 + 6), (cx + 14, ty0 + 12), (cx + 12, ty0 + 20)], 1.2, war, 0.85, clip=torso)  # war paint
    f.stroke([(cx + 18, ty0 + 8), (cx + 20, ty0 + 18)], 1.2, war, 0.85, clip=torso)
    f.paint(f.blob([(cx - 24, hip_y - 6), (cx + 24, hip_y - 6), (cx + 24, hip_y + 1), (cx - 24, hip_y + 1)], steps=3), DARKLEATHER)
    f.paint(f.blob([(cx - 6, hip_y - 8), (cx + 6, hip_y - 8), (cx + 6, hip_y + 3), (cx - 6, hip_y + 3)], steps=3), BRONZE, shadow=False, lw=0.6)
    for side in (1, -1):
        swl = arm_swing(th, side)
        sh = (cx + side * 26, ty0 + 8)
        if side < 0:
            hand = (gx, gy); el = ((cx - 38, ty0 + 22) if not p.action else (cx - 34, ty0 - 2))
        else:
            hand = (cx + 36, ty0 + 52 + swl * 3) if not p.action else (cx + 40, ty0 + 30); el = (cx + 38, ty0 + 26)
        limb(f, sh, el, 10, 8.6, OGRESKIN)
        limb(f, el, hand, 8.6, 7.8, OGRESKIN)
        if side > 0:  # studded leather bracer
            br = f.capsule(el[0] + (hand[0] - el[0]) * 0.3, el[1] + (hand[1] - el[1]) * 0.3, el[0] + (hand[0] - el[0]) * 0.8,
                           el[1] + (hand[1] - el[1]) * 0.8, 8.6)
            f.paint(br, cloth('#2a0c08', '#6a1e14', '#a43a24', '#d8784a', tex=0.2, bulge=0.8))
            f.dots([(el[0] + (hand[0] - el[0]) * 0.55 + k * 4, el[1] + (hand[1] - el[1]) * 0.55) for k in (-1, 0, 1)], 1.1, '#e8c070')
        f.paint(f.ellipse(hand[0], hand[1] + 1, 7.8, 7.2), OGRESKIN)
    # spiked leather pauldron over the right (screen left) shoulder with chain strap
    pa = f.blob([(cx - 14, ty0 - 4), (cx - 30, ty0 - 6), (cx - 42, ty0 + 6), (cx - 38, ty0 + 18), (cx - 20, ty0 + 14)], steps=5)
    f.paint(pa, LEATHER)
    for dx, dy in ((-24, -5), (-33, -3), (-39, 5), (-38, 14)):
        f.paint(f.poly([(cx + dx - 2.4, ty0 + dy + 2), (cx + dx - 1, ty0 + dy - 8), (cx + dx + 2.4, ty0 + dy + 2.5)]), BONE)
    # head: bald, heavy brow, war-painted, roaring with tusks
    hy0 = 36 + by
    S_ = 1.28
    def P(x, y):
        return (cx + (x - cx) * S_, hy0 + (y - hy0) * S_)
    for side in (1, -1):
        f.paint(f.ellipse(*P(cx + side * 13, hy0 + 1), 4.6, 5.9), OGRESKIN)
    head = f.blob([P(cx - 13, hy0 + 6), P(cx - 13, hy0 - 6), P(cx - 6, hy0 - 13), P(cx + 6, hy0 - 13), P(cx + 13, hy0 - 6), P(cx + 13, hy0 + 6),
                   P(cx + 9, hy0 + 15), P(cx - 9, hy0 + 15)], steps=5)
    f.paint(head, OGRESKIN)
    f.stroke([P(cx - 7, hy0 - 10), P(cx - 2, hy0 - 4), P(cx + 4, hy0 - 11)], 1.4, war, 0.85, clip=head)
    f.stroke([P(cx + 3, hy0 - 6), P(cx + 8, hy0 - 8)], 1.2, war, 0.8, clip=head)
    f.paint(f.blob([P(cx - 11, hy0 - 3), P(cx, hy0 - 5), P(cx + 11, hy0 - 3), P(cx + 10, hy0), P(cx - 10, hy0)], steps=4), OGRESKIN, shadow=False)  # brow
    for side in (1, -1):
        f.paint(f.ellipse(*P(cx + side * 5, hy0 + 1.5), 3.3, 2.6), Mat('#4a2a00', '#d0a020', '#ffe06a', '#fffbd0', rim=0), shadow=False)
        f.dots([P(cx + side * 5, hy0 + 1.7)], 0.9, '#120604', 1.0)
    f.paint(f.ellipse(*P(cx, hy0 + 5), 3.8, 3.1), OGRESKIN, shadow=False)  # nose
    mouth = f.blob([P(cx - 7, hy0 + 8), P(cx + 7, hy0 + 8), P(cx + 5, hy0 + 14 + (2 if p.action else 0)), P(cx - 5, hy0 + 14 + (2 if p.action else 0))], steps=4)
    f.paint(mouth, Mat('#1a0404', '#3a0a0a', '#6a1a14', '#8a2a1a', rim=0), shadow=False, line=False)
    for x in (-4, -1.3, 1.3, 4):
        f.paint(f.poly([P(cx + x - 1.1, hy0 + 8.2), P(cx + x, hy0 + 10.2), P(cx + x + 1.1, hy0 + 8.2)]), BONE, shadow=False, line=False)
    for side in (1, -1):
        f.paint(f.poly([P(cx + side * 4.5, hy0 + 14), P(cx + side * 6.5, hy0 + 6.5), P(cx + side * 7.5, hy0 + 13.5)]), BONE)
    return f


REGISTRY = {
    'guardian': guardian,
    'raider': raider,
    'shaman': shaman,
    'frostbinder': frostbinder,
    'thornweaver': thornweaver,
    'riftstalker': riftstalker,
    'sapper': sapper,
    'banneret': banneret,
    'warlord': warlord,
    'warlord_iron': warlord_iron,
    'warlord_ember': warlord_ember,
    'warlord_rift': warlord_rift,
    'siegebeast': siegebeast,
    'goblin': goblin,
    'skeleton': skeleton,
    'imp': imp,
    'warg': warg,
    'ogre': ogre,
}
