"""Primal Knight sprite painter.

Builds the enemy sprite strips in assets/units/ from code, so every unit shares
one art direction: soft painted pixel art, a warm key light from the upper left,
a cool rim from the back right, dark contour lines and a 1px silhouette outline.

Units are rigs of shaded parts. Each part is painted at SS x resolution with a
dome-shaded normal map, material ramp, texture and contact shadow, then the
whole frame is downsampled to the game size. Run build.py to regenerate.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

SS = 4  # supersampling factor
KEY = np.array([-0.55, -0.72, 0.62]); KEY = KEY / np.linalg.norm(KEY)
RIM = np.array([0.75, -0.25, 0.25]); RIM = RIM / np.linalg.norm(RIM)
OUTLINE = (20, 15, 16)


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t):
    return a + (b - a) * t


class Mat:
    """A material: a four-stop colour ramp plus surface behaviour."""

    def __init__(self, dark, mid, light, hi, spec=0.0, shine=18, rim=0.35,
                 tex=0.0, texscale=2.0, line=None, bulge=1.0, emissive=False,
                 glow=0.0, flat=0.0, streak=0.0):
        self.stops = [hexrgb(c) for c in (dark, mid, light, hi)]
        self.spec, self.shine, self.rim = spec, shine, rim
        self.tex, self.texscale, self.streak = tex, texscale, streak
        self.line = hexrgb(line) if line else self.stops[0] * 0.45
        self.bulge, self.emissive, self.glow, self.flat = bulge, emissive, glow, flat

    def ramp(self, v):
        v = np.clip(v, 0, 1)
        s = self.stops
        out = np.empty(v.shape + (3,), np.float32)
        seg = np.minimum((v * 3).astype(int), 2)
        t = (v * 3 - seg)[..., None]
        for i in range(3):
            m = seg == i
            out[m] = mix(s[i], s[i + 1], t[m])
        return out


def _noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
    g = rng.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, np.float32) / 255.0 - 0.5


class Frame:
    def __init__(self, w, h, seed=7, res=1.0):
        # design coordinates stay w x h; res scales the output (bosses paint at 1.5x)
        self.w, self.h, self.res = w, h, res
        self.ow, self.oh = int(round(w * res)), int(round(h * res))
        self.k = SS * res
        self.W, self.H = self.ow * SS, self.oh * SS
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.glow = np.zeros((self.H, self.W, 3), np.float32)
        self.seed = seed
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        self.yy, self.xx = yy.astype(np.float32) / self.k, xx.astype(np.float32) / self.k
        self.noise = {}

    def tex(self, scale, salt=0):
        key = (round(scale, 2), salt)
        if key not in self.noise:
            n = _noise(self.H, self.W, scale * self.k, self.seed * 131 + salt)
            n += 0.5 * _noise(self.H, self.W, scale * self.k * 0.45, self.seed * 17 + salt + 5)
            self.noise[key] = n
        return self.noise[key]

    # ---- masks -------------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, rot=0.0):
        x, y = self.xx - cx, self.yy - cy
        c, s = math.cos(rot), math.sin(rot)
        u, v = x * c + y * s, -x * s + y * c
        return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0

    def blob(self, pts, tension=0.5, steps=8):
        """Closed Catmull-Rom curve through pts: organic silhouettes instead of hard polygons."""
        n = len(pts)
        out = []
        for i in range(n):
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            for k in range(steps):
                t = k / steps
                t2, t3 = t * t, t * t * t
                out.append(tuple(
                    0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                           (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
        return self.poly(out)

    def fold(self, pts, width=1.0, clip=None, dark=0.38, light=0.22, off=(0.7, -0.4)):
        """A cloth fold: a shadow crease with a lit ridge beside it."""
        m = np.zeros((self.H, self.W), bool)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            m |= self.capsule(x0, y0, x1, y1, width / 2)
        if clip is not None:
            m &= clip
        ridge = np.zeros_like(m)
        sh = [(x - off[0], y - off[1]) for x, y in pts]
        for (x0, y0), (x1, y1) in zip(sh, sh[1:]):
            ridge |= self.capsule(x0, y0, x1, y1, width * 0.45)
        if clip is not None:
            ridge &= clip
        ridge &= ~m
        self.rgb[ridge] = self.rgb[ridge] + (255 - self.rgb[ridge]) * light
        self.rgb[m] *= (1 - dark)

    def poly(self, pts):
        from matplotlib.path import Path
        k = self.k
        p = Path([(x * k, y * k) for x, y in pts])
        y0 = int(max(0, min(q[1] for q in pts) * k - 2)); y1 = int(min(self.H, max(q[1] for q in pts) * k + 2))
        x0 = int(max(0, min(q[0] for q in pts) * k - 2)); x1 = int(min(self.W, max(q[0] for q in pts) * k + 2))
        m = np.zeros((self.H, self.W), bool)
        if y1 <= y0 or x1 <= x0:
            return m
        yy, xx = np.mgrid[y0:y1, x0:x1]
        inside = p.contains_points(np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]).reshape(yy.shape)
        m[y0:y1, x0:x1] = inside
        return m

    def capsule(self, x0, y0, x1, y1, r0, r1=None):
        r1 = r0 if r1 is None else r1
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-6
        t = np.clip(((self.xx - x0) * dx + (self.yy - y0) * dy) / L2, 0, 1)
        px, py = x0 + t * dx, y0 + t * dy
        r = r0 + (r1 - r0) * t
        return (self.xx - px) ** 2 + (self.yy - py) ** 2 <= r * r

    def rect(self, x0, y0, x1, y1):
        return (self.xx >= x0) & (self.xx <= x1) & (self.yy >= y0) & (self.yy <= y1)

    # ---- painting ----------------------------------------------------
    def paint(self, mask, mat, shadow=True, line=True, lw=1.05, light=0.0, clip=None,
              normal_bias=(0.0, 0.0), tex_salt=0, shade_mul=1.0):
        if clip is not None:
            mask = mask & clip
        if not mask.any():
            return mask
        ys, xs = np.nonzero(mask)
        y0, y1 = max(0, ys.min() - 3), min(self.H, ys.max() + 4)
        x0, x1 = max(0, xs.min() - 3), min(self.W, xs.max() + 4)
        m = mask[y0:y1, x0:x1]
        # contact shadow cast down-right onto what is already painted
        if shadow:
            sh = np.zeros((self.H, self.W), np.float32)
            sh[y0:y1, x0:x1] = m
            sh = ndi.shift(sh, (1.4 * self.k, 0.9 * self.k), order=0)
            sh = ndi.gaussian_filter(sh, 1.1 * self.k)
            sh = sh * (self.a > 0) * (~mask)
            self.rgb *= (1 - 0.42 * np.clip(sh, 0, 1))[..., None]
        # dome height field -> normals
        d = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1].astype(np.float32)
        r = max(1.0, d.max())
        t = np.clip(d / r, 0, 1)
        hgt = np.sqrt(1 - (1 - t) ** 2) * r * mat.bulge
        hgt = ndi.gaussian_filter(hgt, 0.6 * self.k)
        gy, gx = np.gradient(hgt)
        nx, ny = -gx + normal_bias[0], -gy + normal_bias[1]
        nz = np.ones_like(nx) * (1.0 + mat.flat * 4)
        nl = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nl, ny / nl, nz / nl
        lam = np.clip(nx * KEY[0] + ny * KEY[1] + nz * KEY[2], 0, 1)
        v = 0.18 + 0.78 * lam * shade_mul + light
        # vertical gradient: things are a little darker toward the feet
        v -= (self.yy[y0:y1, x0:x1] / self.h) * 0.10
        v += self.tex(0.6, 99)[y0:y1, x0:x1] * 0.07  # fine brush grit everywhere
        if mat.tex:
            n = self.tex(mat.texscale, tex_salt)[y0:y1, x0:x1]
            if mat.streak:
                n = ndi.gaussian_filter1d(n, mat.streak * self.k, axis=0)
            v += n * mat.tex
        col = mat.ramp(v)
        rimv = np.clip(nx * RIM[0] + ny * RIM[1] + nz * RIM[2], 0, 1) ** 2 * (1 - nz) ** 0.5
        col += np.array([150, 185, 215], np.float32)[None, None, :] * (rimv * mat.rim)[..., None]
        if mat.spec:
            hx, hy, hz = KEY + np.array([0, 0, 1.0])
            hn = math.sqrt(hx * hx + hy * hy + hz * hz)
            sp = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1) ** mat.shine
            col += (mat.stops[3] * 0.9 + 40)[None, None, :] * (sp * mat.spec)[..., None]
        if mat.emissive:
            col = mat.ramp(0.55 + 0.45 * t + (light or 0))
        if line:
            er = ndi.binary_erosion(np.pad(m, 2), iterations=max(1, int(lw * SS)))[2:-2, 2:-2]
            edge = m & ~er
            col[edge] = mix(col[edge], mat.line, 0.82)
        region_rgb = self.rgb[y0:y1, x0:x1]
        region_rgb[m] = col[m]
        self.a[y0:y1, x0:x1][m] = 1.0
        if mat.glow:
            g = np.zeros((self.H, self.W), np.float32)
            g[y0:y1, x0:x1] = m
            g = ndi.gaussian_filter(g, mat.glow * self.k)
            self.glow += g[..., None] * mat.stops[2][None, None, :] * 1.6
        return mask

    def stroke(self, pts, width, color, alpha=1.0, clip=None):
        """A painted detail line (seams, cracks, hair strands)."""
        m = np.zeros((self.H, self.W), bool)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            m |= self.capsule(x0, y0, x1, y1, width / 2)
        if clip is not None:
            m &= clip
        c = hexrgb(color) if isinstance(color, str) else color
        self.rgb[m] = mix(self.rgb[m], c, alpha)
        return m

    def dots(self, pts, r, color, alpha=1.0, clip=None):
        c = hexrgb(color)
        for x, y in pts:
            m = self.ellipse(x, y, r, r)
            if clip is not None:
                m &= clip
            self.rgb[m] = mix(self.rgb[m], c, alpha)
            hl = self.ellipse(x - r * 0.35, y - r * 0.35, r * 0.45, r * 0.45) & m
            self.rgb[hl] = mix(self.rgb[hl], np.array([255, 245, 220.]), 0.7 * alpha)

    def tint(self, mask, color, alpha):
        c = hexrgb(color)
        m = mask & (self.a > 0)
        self.rgb[m] = mix(self.rgb[m], c, alpha)

    def shade(self, mask, amount):
        m = mask & (self.a > 0)
        self.rgb[m] *= (1 - amount)

    # ---- output ------------------------------------------------------
    def grade(self):
        """Silhouette ambient occlusion plus warm-light / cool-shadow grading."""
        a = self.a
        cov = ndi.gaussian_filter(a, 2.2 * self.k)
        ao = np.clip((cov - 0.35) / 0.65, 0, 1)
        self.rgb *= (0.72 + 0.28 * ao)[..., None]
        lum = (self.rgb @ np.array([0.299, 0.587, 0.114], np.float32)) / 255.0
        cool = np.array([38, 34, 70], np.float32)
        warm = np.array([255, 226, 170], np.float32)
        tc = np.clip((0.38 - lum) / 0.38, 0, 1)[..., None] * 0.28
        tw = np.clip((lum - 0.62) / 0.38, 0, 1)[..., None] * 0.22
        self.rgb = self.rgb * (1 - tc) + cool * tc
        self.rgb = self.rgb * (1 - tw) + warm * tw
        # a touch more saturation, the painted sprites run rich
        g = lum[..., None] * 255
        self.rgb = np.clip(g + (self.rgb - g) * 1.12, 0, 255)

    def render(self, outline=True, glow_alpha=True):
        self.grade()
        rgb, a = self.rgb.copy(), self.a.copy()
        if outline:
            sil = a > 0
            ring = ndi.binary_dilation(sil, iterations=int(1.0 * SS)) & ~sil
            o = np.array(OUTLINE, np.float32)
            rgb[ring] = o
            a[ring] = 1.0
        # premultiplied downsample
        pre = np.dstack([rgb * a[..., None], a])
        g = self.glow
        if g.any():
            gl = np.clip(g.max(axis=2) / 255.0, 0, 1)
            add = g * 0.55
            pre[..., :3] += add
            if glow_alpha:
                pre[..., 3] = np.maximum(pre[..., 3], gl * 0.55)
        out = np.zeros((self.oh, self.ow, 4), np.float32)
        for i in range(4):
            ch = pre[..., i] if i < 3 else pre[..., 3] * 255
            im = Image.fromarray(ch.astype(np.float32), mode='F').resize((self.ow, self.oh), Image.BOX)
            out[..., i] = np.asarray(im)
        alpha = out[..., 3] / 255.0
        rgbf = np.where(alpha[..., None] > 1e-4, out[..., :3] / np.maximum(alpha[..., None], 1e-4), 0)
        # firm up the edge so the sprite reads as pixel art, not a blur
        alpha = np.clip((alpha - 0.12) / 0.70, 0, 1)
        alpha = np.where(alpha > 0.92, 1.0, alpha)
        res = np.dstack([np.clip(rgbf, 0, 255), alpha * 255]).astype(np.uint8)
        return Image.fromarray(res, 'RGBA')
