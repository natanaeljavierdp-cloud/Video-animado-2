import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from common import *

Z0 = 1000.0
CACHE = f"{ROOT}/cache"
os.makedirs(CACHE, exist_ok=True)

_assets = {}


def asset(name, builder):
    """disk-cached RGBA asset"""
    if name in _assets:
        return _assets[name]
    p = f"{CACHE}/{name}.png"
    if os.path.exists(p):
        im = Image.open(p)
        im.load()
        im = im.convert("RGBA")
    else:
        im = builder().convert("RGBA")
        tmp = p + ".%d.tmp.png" % os.getpid()
        im.save(tmp, compress_level=1)
        os.replace(tmp, p)
    _assets[name] = im
    return im


class Cam:
    def __init__(self, x=0.0, y=0.0, z=0.0, roll=0.0):
        self.x, self.y, self.z, self.roll = x, y, z, roll


def handheld(t, amp=1.0, seed=0):
    """subtle hand-held drift"""
    s = seed * 1.7
    dx = (math.sin(t * 0.9 + s) * 4 + math.sin(t * 2.3 + 2 * s) * 1.6 + math.sin(t * 5.1 + s) * 0.5) * amp
    dy = (math.sin(t * 0.7 + 1.3 + s) * 3.5 + math.sin(t * 1.9 + s) * 1.4 + math.sin(t * 4.3) * 0.5) * amp
    rr = (math.sin(t * 0.6 + s) * 0.25 + math.sin(t * 1.7 + s) * 0.08) * amp
    return dx, dy, rr


_blur_cache = {}
_mip_cache = {}
BLUR_LV = [0, 1.5, 3, 5, 8, 12, 18, 26, 36]


def _mip(img, level):
    if level == 0:
        return img
    k = (id(img), level)
    e = _mip_cache.get(k)
    if e is None or e[0] is not img:
        src = _mip(img, level - 1)
        e = (img, src.resize((max(1, src.width // 2), max(1, src.height // 2)), Image.LANCZOS))
        if len(_mip_cache) > 220:
            _mip_cache.clear()
        _mip_cache[k] = e
    return e[1]


def _blurred(img, r):
    if r <= 0:
        return img
    k = (id(img), r)
    e = _blur_cache.get(k)
    if e is None or e[0] is not img:
        e = (img, premult_blur(img, r))
        if len(_blur_cache) > 220:
            _blur_cache.clear()
        _blur_cache[k] = e
    return e[1]


class Frame:
    def __init__(self, bg=(6, 9, 15)):
        self.canvas = Image.new("RGBA", (W, H), bg + (255,))
        self.adds = []  # additive glows: (sprite RGBA, cx, cy, intensity)
        self.lights = []  # (sx, sy, radius, intensity, color)
        self.flare = []  # (sx,sy,intensity)
        self.amb = 1.0
        self.rays = 0.0
        self.ray_angle = 0.0
        self.ray_origin = (W * 0.2, -200)
        self.dust = 0.0
        self.smoke = 0.0
        self.grade_warm = 0.0
        self.flash = 0.0
        self.desat = 0.0
        self.extra = []  # callbacks on numpy array

    def project(self, X, Y, Z, cam):
        s = Z0 / max(1e-3, (Z - cam.z))
        sx = (X - cam.x) * s
        sy = (Y - cam.y) * s
        c, si = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
        rx = sx * c - sy * si
        ry = sx * si + sy * c
        return W / 2 + rx, H / 2 + ry, s

    def place(self, img, X, Y, Z, cam, scale=1.0, alpha=1.0, blur=0.0, rot=0.0, anchor=(0.5, 0.5), add=False,
              tint=None):
        if alpha <= 0.003 or img is None:
            return None
        sx, sy, s = self.project(X, Y, Z, cam)
        S = s * scale
        if S <= 0.01:
            return None
        # mip selection
        lvl = 0
        while S * (2 ** lvl) < 0.55 and lvl < 4:
            lvl += 1
        src = _mip(img, lvl)
        S2 = S * (2 ** lvl)
        # blur in source px
        rb = blur / S2 if blur > 0 else 0
        if rb > 0.4:
            # interpolate between levels
            i = 0
            while i < len(BLUR_LV) - 1 and BLUR_LV[i + 1] < rb:
                i += 1
            r0, r1 = BLUR_LV[i], BLUR_LV[min(i + 1, len(BLUR_LV) - 1)]
            if rb >= BLUR_LV[-1]:
                r0 = r1 = BLUR_LV[-1]
            f = 0 if r1 == r0 else (rb - r0) / (r1 - r0)
            if f < 0.5:
                src = _blurred(src, r0) if f < 0.25 or r1 == r0 else Image.blend(_blurred(src, r0), _blurred(src, r1), f)
            else:
                src = _blurred(src, r1) if f > 0.75 else Image.blend(_blurred(src, r0), _blurred(src, r1), f)
        iw, ih = src.size
        ax, ay = anchor[0] * iw, anchor[1] * ih
        ang = math.radians(rot + cam.roll)
        c, si = math.cos(ang), math.sin(ang)
        # forward: screen = (sx,sy) + R*S2*(p - a)
        corners = []
        for px, py in ((0, 0), (iw, 0), (0, ih), (iw, ih)):
            qx, qy = (px - ax) * S2, (py - ay) * S2
            corners.append((sx + qx * c - qy * si, sy + qx * si + qy * c))
        xs = [p[0] for p in corners]
        ys = [p[1] for p in corners]
        x0, x1 = max(0, int(math.floor(min(xs)))), min(W, int(math.ceil(max(xs))))
        y0, y1 = max(0, int(math.floor(min(ys)))), min(H, int(math.ceil(max(ys))))
        if x1 <= x0 or y1 <= y0:
            return (sx, sy, S)
        # inverse: p = a + R^-1 (screen - s)/S2
        ic = c / S2
        isn = si / S2
        # src_x = ax + ( (u - sx)*c + (v - sy)*si )/S2
        # src_y = ay + ( -(u - sx)*si + (v - sy)*c )/S2
        a_ = ic
        b_ = isn
        c_ = ax + (-(sx) * c - (sy) * si) / S2 + (x0 * ic + y0 * isn)
        d_ = -isn
        e_ = ic
        f_ = ay + ((sx) * si - (sy) * c) / S2 + (-x0 * isn + y0 * ic)
        res = Image.BICUBIC if S2 > 1.05 else Image.BILINEAR
        crop = src.transform((x1 - x0, y1 - y0), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=res)
        if tint is not None:
            crop = ImageChops.multiply(crop, Image.new("RGBA", crop.size, tint + (255,)))
        if alpha < 0.999:
            a = crop.getchannel("A").point(lambda v: int(v * alpha))
            crop.putalpha(a)
        if add:
            self.adds.append((crop, x0, y0, 1.0))
        else:
            self.canvas.alpha_composite(crop, (x0, y0))
        return (sx, sy, S)

    def add_glow(self, sx, sy, radius, intensity, color=(255, 180, 100)):
        self.adds.append(("glow", sx, sy, radius, intensity, color))


# ------------------------------------------------------------------ FX
class FX:
    def __init__(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
        self.vig = (1 - 0.62 * smooth(0.45, 1.25, d)).astype(np.float32)[..., None]
        rng = np.random.RandomState(5)
        self.grain = [(rng.randn(H // 2, W // 2).astype(np.float32)) for _ in range(6)]
        self.grain = [np.asarray(Image.fromarray(g).resize((W, H), Image.BILINEAR), np.float32) for g in self.grain]
        # smoke texture (tileable-ish, larger than screen)
        self.smoke = fnoise(W + 600, H + 600, 380, 5, 9).astype(np.float32)
        self.smoke2 = fnoise(W + 600, H + 600, 160, 4, 19).astype(np.float32)
        # dust particles
        self.np = 160
        self.p = rng.rand(self.np, 6).astype(np.float32)
        self.dust_spr = {}
        for r in (2, 3, 4, 6, 10, 16):
            s = 2 * r * 3
            yy2, xx2 = np.mgrid[0:s, 0:s].astype(np.float32)
            dd = np.sqrt((xx2 - s / 2) ** 2 + (yy2 - s / 2) ** 2) / (r)
            g = np.exp(-dd ** 2 * 1.2) + 0.25 * np.exp(-dd ** 2 * 0.25) * (r > 6)
            self.dust_spr[r] = g.astype(np.float32)
        self.glow_cache = {}
        self.ray_cache = {}

    def glow(self, r):
        r = int(max(4, r))
        r = int(round(r / 4) * 4)
        if r not in self.glow_cache:
            s = 2 * r
            yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
            d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
            g = np.exp(-d ** 2 * 4.5) * 0.8 + np.exp(-d ** 2 * 18) * 0.6
            g *= clamp01(1 - d) ** 0.5
            self.glow_cache[r] = g.astype(np.float32)
        return self.glow_cache[r]

    def rays_img(self, origin, angle):
        """light shafts from origin pointing at angle (deg from vertical); quarter-res"""
        key = (int(origin[0] / 8), int(origin[1] / 8), int(angle * 4))
        if key in self.ray_cache:
            return self.ray_cache[key]
        w, h = W // 4, H // 4
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ox, oy = origin[0] / 4, origin[1] / 4
        dx, dy = xx - ox, yy - oy
        ang = np.degrees(np.arctan2(dx, dy)) - angle
        dist = np.sqrt(dx * dx + dy * dy)
        rays = np.zeros((h, w), np.float32)
        rng = np.random.RandomState(int(abs(angle) * 10) + 3)
        for k in range(7):
            c = rng.uniform(-22, 22)
            wd = rng.uniform(1.5, 5)
            rays += rng.uniform(0.3, 1.0) * np.exp(-((ang - c) / wd) ** 2)
        rays *= np.exp(-dist / (h * 0.9)) * smooth(0, h * 0.15, dist)
        if len(self.ray_cache) > 40:
            self.ray_cache.clear()
        self.ray_cache[key] = rays
        return rays

    def post(self, fr, t, fidx, sub_img=None):
        img = np.asarray(fr.canvas.convert("RGB"), np.float32) / 255.0
        # dynamic candle lighting (quarter res light map)
        if fr.lights:
            w4, h4 = W // 4, H // 4
            yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
            L = np.ones((h4, w4, 3), np.float32) * fr.amb
            for (sx, sy, rad, inten, col) in fr.lights:
                d2 = ((xx - sx / 4) ** 2 + (yy - sy / 4) ** 2) / ((rad / 4) ** 2)
                f = inten / (1 + d2 * 2.2)
                L += f[..., None] * (np.array(col, np.float32) / 255.0)
            Limg = Image.fromarray(np.clip(L / 3.0 * 255, 0, 255).astype(np.uint8), "RGB").resize((W, H), Image.BILINEAR)
            img *= np.asarray(Limg, np.float32) / 255.0 * 3.0
        elif fr.amb != 1.0:
            img *= fr.amb
        # smoke + rays
        if fr.rays > 0 or fr.smoke > 0:
            ox = int((t * 14) % 600)
            oy = int((300 + 120 * math.sin(t * 0.13)) % 600)
            sm1 = self.smoke[oy:oy + H, ox:ox + W]
            ox2 = int((600 - t * 22) % 600)
            sm2 = self.smoke2[int((t * 9) % 600):int((t * 9) % 600) + H, ox2:ox2 + W]
            smk = (sm1 * 0.65 + sm2 * 0.35)
            if fr.rays > 0:
                r4 = self.rays_img(fr.ray_origin, fr.ray_angle)
                rI = Image.fromarray(np.clip(r4 * 120, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
                r = np.asarray(rI, np.float32) / 120.0
                r = r * (0.35 + 1.0 * smk)
                img += (r * fr.rays * 0.32)[..., None] * np.array([1.0, 0.78, 0.45], np.float32)
            if fr.smoke > 0:
                img += (smooth(0.45, 0.9, smk) * fr.smoke * 0.08)[..., None] * np.array([0.75, 0.7, 0.62], np.float32)
        # additive sprites / glows
        for a in fr.adds:
            if a[0] == "glow":
                _, sx, sy, rad, inten, col = a
                g = self.glow(rad)
                s = g.shape[0]
                x0, y0 = int(sx - s / 2), int(sy - s / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
                if xb > xa and yb > ya:
                    img[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0, None] * inten * (np.array(col, np.float32) / 255)
            else:
                crop, x0, y0, inten = a
                ca = np.asarray(crop, np.float32) / 255.0
                h_, w_ = ca.shape[:2]
                img[y0:y0 + h_, x0:x0 + w_] += ca[..., :3] * ca[..., 3:4] * inten
        # dust motes
        if fr.dust > 0:
            P = self.p
            for i in range(self.np):
                px, py, sp, ph, sz, br = P[i]
                depth = 0.3 + sz
                x = (px * (W + 200) + math.sin(t * 0.3 * (1 + sp) + ph * 6) * 60 + t * 8 * (sp - 0.5)) % (W + 200) - 100
                y = (py * (H + 200) - t * (10 + 25 * sp) * depth) % (H + 200) - 100
                if sz > 0.92:
                    r = 16
                elif sz > 0.8:
                    r = 10
                elif sz > 0.6:
                    r = 4
                elif sz > 0.3:
                    r = 3
                else:
                    r = 2
                g = self.dust_spr[r]
                s = g.shape[0]
                tw = 0.5 + 0.5 * math.sin(t * (1.5 + 2 * sp) + ph * 9)
                inten = fr.dust * (0.25 + 0.75 * br) * tw * (0.35 if r >= 10 else 0.9)
                x0, y0 = int(x - s / 2), int(y - s / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + s), min(H, y0 + s)
                if xb > xa and yb > ya:
                    img[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0, None] * inten * np.array([1.0, 0.8, 0.45], np.float32)
        # lens flare
        for (sx, sy, inten) in fr.flare:
            # anamorphic streak
            y0 = int(sy)
            if 0 <= y0 < H:
                xs = np.arange(W, dtype=np.float32)
                streak = np.exp(-np.abs(xs - sx) / 260.0) * inten * 0.22
                for dy in range(-3, 4):
                    yy_ = y0 + dy
                    if 0 <= yy_ < H:
                        img[yy_] += (streak * math.exp(-(dy / 2.0) ** 2))[:, None] * np.array([1.0, 0.75, 0.45], np.float32)
            # ghosts
            cx, cy = W / 2, H / 2
            for k, (f, rr, a) in enumerate(((-0.5, 60, 0.05), (-0.9, 110, 0.035), (0.35, 30, 0.06), (-1.3, 180, 0.025))):
                gx, gy = cx + (sx - cx) * f, cy + (sy - cy) * f
                g = self.glow(rr)
                s = g.shape[0]
                x0, y0g = int(gx - s / 2), int(gy - s / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0g), min(W, x0 + s), min(H, y0g + s)
                if xb > xa and yb > ya:
                    img[ya:yb, xa:xb] += g[ya - y0g:yb - y0g, xa - x0:xb - x0, None] * a * inten * np.array([0.9, 0.7, 0.4], np.float32)
        for cb in fr.extra:
            img = cb(img)
        # grading: navy shadows, gold highlights, soft contrast
        lum = img.mean(2, keepdims=True)
        navy = np.array(NAVY, np.float32) / 255.0
        img = img + navy * (1 - clamp01(lum * 3)) * 0.55
        if fr.grade_warm:
            img = img * (1 + fr.grade_warm * np.array([0.10, 0.04, -0.06], np.float32))
        if fr.desat > 0:
            img = img * (1 - fr.desat) + lum * fr.desat
        # filmic tone curve
        img = np.clip(img, 0, None)
        img = img * (1.0 + img / 9.0) / (1.0 + img * 0.85) * 1.36
        img *= self.vig
        if fr.flash > 0:
            img = img + fr.flash * np.array([1.0, 0.85, 0.6], np.float32)
        # grain
        g = self.grain[fidx % 6]
        sh = (fidx * 37) % 200
        img += np.roll(g, sh, axis=1)[..., None] * 0.022
        out = np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)
        im = Image.fromarray(out, "RGB")
        if sub_img is not None:
            im.paste(sub_img, (0, 0), sub_img)
        return im
