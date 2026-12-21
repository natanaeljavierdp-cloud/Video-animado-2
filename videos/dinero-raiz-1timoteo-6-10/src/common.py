import numpy as np, math, os, json, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = "/home/user/vyc"
W, H = 1080, 1920
FPS = 24
NAVY = (14, 26, 43)
GOLD = (154, 116, 50)
GOLD_L = (214, 172, 92)
CREAM = (247, 244, 236)
INK = (38, 26, 16)

FONT = {
    "black": (f"{ROOT}/fonts/Montserrat[wght].ttf", 900),
    "bold": (f"{ROOT}/fonts/Montserrat[wght].ttf", 800),
    "garamond": (f"{ROOT}/fonts/EBGaramond[wght].ttf", 500),
    "garamond_b": (f"{ROOT}/fonts/EBGaramond[wght].ttf", 700),
    "garamond_i": (f"{ROOT}/fonts/EBGaramond-Italic[wght].ttf", 500),
    "cinzel": (f"{ROOT}/fonts/Cinzel[wght].ttf", 700),
    "cinzel_b": (f"{ROOT}/fonts/Cinzel[wght].ttf", 900),
    "hand": (f"{ROOT}/fonts/HomemadeApple.ttf", None),
    "script": (f"{ROOT}/fonts/DancingScript[wght].ttf", 700),
    "fell": (f"{ROOT}/fonts/IMFeENrm28P.ttf", None),
}
_fcache = {}


def font(name, size):
    k = (name, size)
    if k not in _fcache:
        p, wg = FONT[name]
        f = ImageFont.truetype(p, size)
        if wg is not None:
            try:
                f.set_variation_by_axes([wg])
            except Exception:
                pass
        _fcache[k] = f
    return _fcache[k]


def clamp01(a):
    return np.clip(a, 0.0, 1.0)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def sm(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def lerp(a, b, t):
    return a + (b - a) * t


def seg(t, a, b):
    return sm((t - a) / (b - a)) if b > a else float(t >= a)


def fnoise(w, h, scale, octaves=4, seed=0, persistence=0.5):
    rng = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    tot = 0
    s = scale
    for o in range(octaves):
        gw = max(2, int(w / s) + 2)
        gh = max(2, int(h / s) + 2)
        g = rng.rand(gh, gw).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * (np.asarray(im, np.float32) / 255.0)
        tot += amp
        amp *= persistence
        s /= 2
        if s < 1.5:
            break
    out /= tot
    out = (out - out.min()) / (out.max() - out.min() + 1e-9)
    return out


_tex = {}


def tex(name, kind="Color", size=None):
    k = (name, kind, size)
    if k in _tex:
        return _tex[k]
    p = f"{ROOT}/tex/{name}/{name}_1K-JPG_{kind}.jpg"
    im = Image.open(p).convert("RGB" if kind == "Color" else "L")
    if size:
        # tile to cover then crop
        tw, th = size
        reps_x = max(1, math.ceil(tw / im.width))
        reps_y = max(1, math.ceil(th / im.height))
        if reps_x > 1 or reps_y > 1:
            big = Image.new(im.mode, (im.width * reps_x, im.height * reps_y))
            for i in range(reps_x):
                for j in range(reps_y):
                    t2 = im.transpose(Image.FLIP_LEFT_RIGHT) if i % 2 else im
                    t2 = t2.transpose(Image.FLIP_TOP_BOTTOM) if j % 2 else t2
                    big.paste(t2, (i * im.width, j * im.height))
            im = big
        im = im.crop((0, 0, tw, th))
    a = np.asarray(im, np.float32) / 255.0
    _tex[k] = a
    return a


def tex_scaled(name, kind, size, scale=1.0):
    """texture resized by scale then tiled to size"""
    p = f"{ROOT}/tex/{name}/{name}_1K-JPG_{kind}.jpg"
    im = Image.open(p).convert("RGB" if kind == "Color" else "L")
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    tw, th = size
    big = Image.new(im.mode, (tw, th))
    for i in range(math.ceil(tw / im.width)):
        for j in range(math.ceil(th / im.height)):
            t2 = im.transpose(Image.FLIP_LEFT_RIGHT) if i % 2 else im
            t2 = t2.transpose(Image.FLIP_TOP_BOTTOM) if j % 2 else t2
            big.paste(t2, (i * im.width, j * im.height))
    return np.asarray(big, np.float32) / 255.0


def gradient_map(t, stops):
    """t: HxW in 0..1 ; stops list of (pos,(r,g,b))"""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), np.float32)
    ps = [s[0] for s in stops]
    cs = [np.array(s[1], np.float32) / 255.0 for s in stops]
    for c in range(3):
        out[..., c] = np.interp(t, ps, [cc[c] for cc in cs])
    return out


def to_img(rgb, alpha=None):
    rgb = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(rgb, "RGB")
    a = (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def arr(img):
    return np.asarray(img, np.float32) / 255.0


def blur_arr(a, r):
    if r <= 0:
        return a
    from scipy.ndimage import gaussian_filter
    if a.ndim == 2:
        return gaussian_filter(a.astype(np.float32), r)
    return gaussian_filter(a.astype(np.float32), (r, r, 0))


def premult_blur(img, r):
    if r <= 0.05:
        return img
    p = img.convert("RGBa").filter(ImageFilter.GaussianBlur(r))
    return p.convert("RGBA")


def shade_from_height(h, strength, light=(-0.6, -0.8), amb=0.0):
    gy, gx = np.gradient(h)
    lx, ly = light
    s = 1.0 + strength * (-(gx * lx + gy * ly))
    return s


# ---------------------------------------------------------------- PARCHMENT

def parchment(w, h, seed=1, tone="parch", margin=26, rough=1.0, creases=3, relief=None):
    rng = np.random.RandomState(seed)
    paper = tex_scaled("Paper001", "Color", (w, h), 1.0).mean(2)
    disp = tex_scaled("Paper001", "Displacement", (w, h), 1.0)
    L = (paper - paper.mean()) / (paper.std() + 1e-6)
    n1 = fnoise(w, h, 260, 5, seed)
    n2 = fnoise(w, h, 60, 4, seed + 7)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    en = fnoise(w, h, 90, 3, seed + 3) - 0.5
    en2 = fnoise(w, h, 18, 2, seed + 5) - 0.5
    dn = d + rough * (46 * en + 14 * en2) - margin
    alpha = smooth(0, 2.2, dn)
    # small holes
    hole = fnoise(w, h, 40, 2, seed + 11)
    alpha *= 1 - smooth(0.9, 0.93, hole) * smooth(40, 8, dn)
    edge = np.exp(-np.clip(dn, 0, None) / 38.0)
    age = 0.30 + 0.38 * (n1 - 0.5) + 0.07 * L + 0.55 * edge + 0.12 * (n2 - 0.5)
    # coffee-ring stains
    for i in range(rng.randint(2, 4)):
        cx, cy = rng.uniform(0.15, 0.85) * w, rng.uniform(0.15, 0.85) * h
        r = rng.uniform(0.06, 0.16) * min(w, h)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) * (1 + 0.15 * (n2 - 0.5))
        ring = np.exp(-((dist - r) / (r * 0.05)) ** 2) * 0.25 + np.exp(-(dist / r) ** 2) * 0.10
        age += ring
    if tone == "parch":
        stops = [(0.0, (250, 242, 222)), (0.35, (236, 220, 184)), (0.6, (214, 186, 136)),
                 (0.85, (160, 118, 66)), (1.0, (92, 60, 30))]
    else:  # bible paper, cleaner
        age = 0.18 + 0.18 * (n1 - 0.5) + 0.03 * L + 0.3 * edge
        stops = [(0.0, (250, 247, 238)), (0.3, (244, 238, 222)), (0.6, (226, 212, 180)), (1.0, (150, 120, 80))]
    rgb = gradient_map(age, stops)
    # relief
    hgt = 0.5 * blur_arr(disp, 1.0) + 0.25 * n2
    for i in range(creases):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        ang = rng.uniform(0, math.pi)
        nx, ny = -math.sin(ang), math.cos(ang)
        dist = (xx - x0) * nx + (yy - y0) * ny
        hgt += rng.choice([-1, 1]) * 0.25 * np.exp(-(dist / rng.uniform(5, 10)) ** 2)
        hgt += 0.3 * np.tanh(dist / 140.0)
    if relief is None:
        relief = 3.2 if tone == "parch" else 1.4
    s = shade_from_height(hgt * relief, 1.0)
    s = np.clip(s, 0.72, 1.25)
    rgb = rgb * s[..., None]
    # fibers
    fib = Image.new("L", (w, h), 0)
    fd = ImageDraw.Draw(fib)
    for i in range(int(w * h / 900)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, math.pi)
        ln = rng.uniform(4, 18)
        fd.line([(x, y), (x + ln * math.cos(a), y + ln * math.sin(a))], fill=int(rng.uniform(40, 120)), width=1)
    fib = np.asarray(fib.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
    rgb = rgb * (1 - 0.18 * fib[..., None])
    rgb *= (0.94 + 0.12 * (paper[..., None] - paper.mean()))
    return rgb.astype(np.float32), alpha.astype(np.float32), hgt


def parch_img(w, h, seed=1, **kw):
    rgb, a, _ = parchment(w, h, seed, **kw)
    return to_img(rgb, a)


def shadow_of(img, blur=18, opacity=0.75, grow=0):
    a = img.split()[3]
    if grow:
        a = a.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    pad = int(blur * 3)
    s = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
    s.paste(a, (pad, pad))
    s = s.filter(ImageFilter.GaussianBlur(blur))
    s = s.point(lambda v: int(v * opacity))
    out = Image.new("RGBA", s.size, (4, 6, 10, 0))
    out.putalpha(s)
    return out


# ---------------------------------------------------------------- INK / TEXT

def text_mask(lines, fnt, line_h, align="left", width=None, pad=20):
    """returns L mask image + list of per-line (x0,x1,ybaseline) + word boxes"""
    dummy = ImageDraw.Draw(Image.new("L", (10, 10)))
    widths = [dummy.textlength(l, font=fnt) for l in lines]
    Wd = int(width or max(widths)) + 2 * pad
    Hd = int(line_h * len(lines) + fnt.size * 0.9) + 2 * pad
    im = Image.new("L", (Wd, Hd), 0)
    d = ImageDraw.Draw(im)
    info = []
    for i, l in enumerate(lines):
        x = pad if align == "left" else pad + ((Wd - 2 * pad) - widths[i]) / 2
        y = pad + i * line_h
        d.text((x, y), l, font=fnt, fill=255)
        info.append((x, x + widths[i], y, y + line_h))
    return im, info


def ink_order(info, size, extra_lines=None):
    """per-pixel write order 0..1 (cumulative length)"""
    Wd, Hd = size
    order = np.ones((Hd, Wd), np.float32) * 2
    tot = sum(i[1] - i[0] for i in info)
    acc = 0
    xx = np.arange(Wd, dtype=np.float32)
    for (x0, x1, y0, y1) in info:
        L = x1 - x0
        o = (acc + np.clip(xx - x0, 0, L)) / tot
        ya, yb = int(max(0, y0 - 30)), int(min(Hd, y1 + 25))
        order[ya:yb, :] = np.minimum(order[ya:yb, :], o[None, :]) if False else o[None, :]
        acc += L
    return order


def ink_pos(info, prog):
    tot = sum(i[1] - i[0] for i in info)
    target = prog * tot
    acc = 0
    for (x0, x1, y0, y1) in info:
        L = x1 - x0
        if acc + L >= target:
            return x0 + (target - acc), (y0 + y1) / 2
        acc += L
    x0, x1, y0, y1 = info[-1]
    return x1, (y0 + y1) / 2


# ---------------------------------------------------------------- COINS

def coin_face(r, seed=0, worn=0.3):
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    cx = cy = r - 0.5
    dx, dy = xx - cx, yy - cy
    rr = np.sqrt(dx * dx + dy * dy) / r
    met = tex_scaled("Metal032", "Color", (s, s), 0.6).mean(2)
    rough = tex_scaled("Metal032", "Roughness", (s, s), 0.6)
    n = fnoise(s, s, max(4, r / 3), 3, seed)
    h = np.zeros((s, s), np.float32)
    h += np.exp(-((rr - 0.9) / 0.06) ** 2) * 1.0  # rim
    h += smooth(0.98, 0.93, rr) * 0.3
    # beaded ring
    ang = np.arctan2(dy, dx)
    beads = (np.cos(ang * 48) * 0.5 + 0.5) ** 4 * np.exp(-((rr - 0.78) / 0.03) ** 2)
    h += beads * 0.6
    # central emblem: eight-point rosette + wreath of leaves
    em = Image.new("L", (s * 2, s * 2), 0)
    d = ImageDraw.Draw(em)
    C = s
    for k in range(8):
        a = k * math.pi / 4
        pts = [(C + math.cos(a) * r * 0.9, C + math.sin(a) * r * 0.9),
               (C + math.cos(a + 0.35) * r * 0.25, C + math.sin(a + 0.35) * r * 0.25),
               (C, C),
               (C + math.cos(a - 0.35) * r * 0.25, C + math.sin(a - 0.35) * r * 0.25)]
        d.polygon(pts, fill=200)
    for k in range(22):
        a = k * 2 * math.pi / 22
        px, py = C + math.cos(a) * r * 1.22, C + math.sin(a) * r * 1.22
        d.ellipse([px - r * 0.09, py - r * 0.05, px + r * 0.09, py + r * 0.05], fill=255)
    d.ellipse([C - r * 0.2, C - r * 0.2, C + r * 0.2, C + r * 0.2], fill=255)
    em = em.filter(ImageFilter.GaussianBlur(r * 0.04)).resize((s, s), Image.LANCZOS)
    h += np.asarray(em, np.float32) / 255.0 * 0.7 * (rr < 0.72)
    h += (n - 0.5) * 0.25 + (met - 0.5) * 0.15
    sh = shade_from_height(h * r * 0.08, 1.0, light=(-0.55, -0.83))
    t = clamp01(0.45 + 0.35 * (sh - 1) + 0.12 * (met - 0.5) - 0.12 * rr ** 2 - worn * 0.2 * (rough - 0.5))
    spec = clamp01((sh - 1.15) * 3) ** 2
    rgb = gradient_map(t, [(0, (40, 26, 8)), (0.3, (110, 76, 28)), (0.55, (170, 128, 52)),
                           (0.75, (220, 178, 92)), (1, (255, 236, 170))])
    rgb += spec[..., None] * np.array([1.0, 0.9, 0.6]) * 0.6
    alpha = smooth(1.0, 0.985, rr)
    return to_img(rgb, alpha)


def coin_stack(r, n, seed=0, tilt=0.38, thick=None):
    rng = np.random.RandomState(seed)
    thick = thick or max(3, int(r * 0.16))
    face = coin_face(r, seed)
    ry = int(r * tilt)
    face_s = face.resize((2 * r, 2 * ry), Image.LANCZOS)
    # side sprite
    sw, shh = 2 * r, 2 * ry + thick
    xx = np.arange(sw, dtype=np.float32)
    cyl = np.sqrt(np.clip(1 - ((xx - r) / r) ** 2, 0, 1))
    reed = 0.85 + 0.15 * np.cos(xx * 1.6)
    t = clamp01(0.15 + 0.55 * cyl * reed - 0.15 * (xx / sw))
    band = gradient_map(np.tile(t, (shh, 1)), [(0, (30, 18, 6)), (0.4, (110, 76, 28)), (0.8, (200, 158, 74)), (1, (250, 220, 150))])
    m = Image.new("L", (sw, shh), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([0, thick, sw - 1, thick + 2 * ry - 1], fill=255)
    d.rectangle([0, ry, sw - 1, ry + thick], fill=255)
    side = to_img(band, np.asarray(m, np.float32) / 255.0)
    Hs = shh + (n - 1) * thick + 10
    Ws = sw + 30
    out = Image.new("RGBA", (Ws, Hs), (0, 0, 0, 0))
    for i in range(n):
        ox = 15 + int(rng.uniform(-6, 6))
        oy = Hs - shh - i * thick
        out.alpha_composite(side, (ox, oy))
        if i == n - 1:
            out.alpha_composite(face_s, (ox, oy))
        else:
            # darker hint of top face between coins
            pass
    return out


def coin_flat(r, seed=0, tilt=0.38):
    st = coin_stack(r, 1, seed, tilt)
    return st


# ---------------------------------------------------------------- CANDLE

def candle_body(w=90, h=360, seed=3):
    S = 2
    ww, hh = w * S, h * S + 40 * S
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    u = (xx - ww / 2) / (ww / 2)
    cyl = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    n = fnoise(ww, hh, 30, 3, seed)
    topglow = np.exp(-(yy - 20 * S) / (70.0 * S)).clip(0, 1)
    t = clamp01(0.25 + 0.55 * cyl + 0.25 * topglow + 0.06 * (n - 0.5) - 0.2 * u)
    rgb = gradient_map(t, [(0, (60, 40, 26)), (0.35, (150, 118, 84)), (0.7, (232, 214, 180)), (1, (255, 246, 222))])
    m = Image.new("L", (ww, hh), 0)
    d = ImageDraw.Draw(m)
    d.rectangle([0, 18 * S, ww - 1, hh - 1], fill=255)
    d.ellipse([0, 6 * S, ww - 1, 30 * S], fill=255)
    # drips
    rng = np.random.RandomState(seed)
    for i in range(5):
        x = rng.uniform(0.05, 0.95) * ww
        L = rng.uniform(20, 90) * S
        wd = rng.uniform(6, 12) * S
        d.rounded_rectangle([x - wd / 2, 14 * S, x + wd / 2, 14 * S + L], radius=wd / 2, fill=255)
    a = np.asarray(m, np.float32) / 255.0
    # top recess
    top = np.exp(-(((xx - ww / 2) / (ww * 0.45)) ** 2 + ((yy - 18 * S) / (7 * S)) ** 2))
    rgb = rgb * (1 - 0.35 * top[..., None])
    img = to_img(rgb, a).resize((w, h + 40), Image.LANCZOS)
    # wick
    d2 = ImageDraw.Draw(img)
    d2.line([(w / 2, 10), (w / 2 + 2, -0 + 2)], fill=(20, 14, 10, 255), width=3)
    return img


def holder(w=200, seed=4):
    S = 2
    ww, hh = w * S, int(w * 0.36) * S
    met = tex_scaled("Metal032", "Color", (ww, hh), 0.5).mean(2)
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    u = (xx - ww / 2) / (ww / 2)
    v = (yy - hh * 0.35) / (hh * 0.35)
    t = clamp01(0.4 + 0.4 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) - 0.25 * u + 0.15 * (met - 0.5))
    rgb = gradient_map(t, [(0, (30, 20, 8)), (0.4, (100, 70, 26)), (0.75, (190, 148, 66)), (1, (250, 220, 150))])
    m = Image.new("L", (ww, hh), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([0, 0, ww - 1, hh * 0.7], fill=255)
    d.rectangle([ww * 0.0, hh * 0.35, ww - 1, hh * 0.55], fill=255)
    d.ellipse([0, hh * 0.2, ww - 1, hh - 1], fill=255)
    a = np.asarray(m, np.float32) / 255.0
    rim = np.exp(-((v + 0.0) ** 2) * 6) * (yy < hh * 0.36)
    rgb = rgb * (1 - 0.3 * np.exp(-((xx - ww / 2) ** 2 / (ww * 0.3) ** 2 + (yy - hh * 0.32) ** 2 / (hh * 0.15) ** 2)))[..., None]
    return to_img(rgb, a).resize((w, int(w * 0.36)), Image.LANCZOS)


def flame_img(t, seed=0, scale=1.0, wind=0.0):
    """procedural flame sprite with glow; returns RGBA, and anchor (x,y) of wick in image"""
    w, h = int(120 * scale), int(260 * scale)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fl = 1.0 + 0.08 * math.sin(t * 13.1 + seed) + 0.05 * math.sin(t * 23.7 + 1.3 * seed) + 0.04 * math.sin(t * 7.3)
    sway = (0.10 * math.sin(t * 3.1 + seed) + 0.06 * math.sin(t * 7.9) + wind)
    base_y = h * 0.82
    fh = h * 0.46 * fl
    v = (base_y - yy) / fh  # 0 at base, 1 at tip
    off = sway * (np.clip(v, 0, 1) ** 2) * w * 0.35
    u = (xx - w / 2 - off) / (w * 0.16)
    prof = np.where(v < 0.25, np.sqrt(np.clip(v / 0.25, 0, 1)) * 1.0, np.clip(1 - (v - 0.25) / 0.75, 0, 1) ** 1.2)
    prof = np.where(v < 0, np.clip(1 + v / 0.06, 0, 1) * 0.3, prof)
    dist = np.abs(u) / (prof + 1e-3)
    core = clamp01(1 - dist) * (v > -0.06) * (v < 1)
    core = core ** 0.6
    inner = clamp01(1 - np.abs(u) / (prof * 0.55 + 1e-3)) * clamp01((v - 0.05) / 0.2) * clamp01(1 - (v - 0.1) / 0.55)
    col = np.zeros((h, w, 3), np.float32)
    col += core[..., None] * np.array([1.0, 0.62, 0.22])
    col += inner[..., None] * np.array([0.0, 0.36, 0.55])
    blue = clamp01(1 - np.abs(u) / 1.0) * np.exp(-((v - 0.03) / 0.06) ** 2) * 0.6
    col += blue[..., None] * np.array([0.2, 0.35, 1.0])
    a = clamp01(core * 1.1 + blue * 0.5)
    img = to_img(col / np.maximum(a[..., None], 1e-3), a)
    return img, (w / 2, base_y)


def glow_sprite(r, color=(255, 190, 110), power=1.6):
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = clamp01(1 - d) ** power
    rgb = np.ones((s, s, 3), np.float32) * (np.array(color, np.float32) / 255)
    return to_img(rgb, a)


# ---------------------------------------------------------------- SILHOUETTE

def silhouette(mask_L, fill=(9, 15, 26), rim=(214, 170, 96), rim_dir=(-1, -0.6), rim_w=5, rim_strength=0.9,
               grad=True, inner_tex=None):
    """mask_L: PIL L image. returns RGBA with rim light"""
    m = np.asarray(mask_L, np.float32) / 255.0
    h, w = m.shape
    dx, dy = rim_dir
    nrm = math.hypot(dx, dy)
    dx, dy = dx / nrm, dy / nrm
    sh = np.asarray(mask_L.transform(mask_L.size, Image.AFFINE, (1, 0, rim_w * dx, 0, 1, rim_w * dy), Image.BILINEAR), np.float32) / 255.0
    rimm = clamp01(m - sh)
    rimm = blur_arr(rimm, rim_w * 0.35)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    base = np.array(fill, np.float32) / 255.0
    rgb = np.ones((h, w, 3), np.float32) * base
    if grad:
        rgb = rgb * (1.15 - 0.3 * yy)[..., None]
    if inner_tex is not None:
        rgb = rgb * (0.85 + 0.3 * inner_tex[..., None])
    rc = np.array(rim, np.float32) / 255.0
    rgb = rgb * (1 - rimm[..., None] * rim_strength) + rc * rimm[..., None] * rim_strength
    return to_img(rgb, m)


def figure(d, x, y, h, kind="robe", facing=1, arm=None, lean=0.0, sit=False):
    """draw a simple faceless human figure; (x,y)=feet center"""
    hr = h * 0.065
    top = y - h
    hx = x + lean * h * 0.1 * facing
    d.ellipse([hx - hr, top, hx + hr, top + 2.1 * hr], fill=255)
    neck = top + 2.0 * hr
    sw = h * 0.13
    if kind == "robe":
        d.polygon([(hx - hr * 0.5, neck - 2), (hx + hr * 0.5, neck - 2), (x + sw * 1.05, neck + h * 0.06),
                   (x + sw * 1.15, neck + h * 0.25), (x + h * 0.2, y), (x - h * 0.2, y), (x - sw * 1.15, neck + h * 0.25),
                   (x - sw * 1.05, neck + h * 0.06)], fill=255)
        # hood/head covering
        d.ellipse([hx - hr * 1.3 - facing * hr * 0.15, top - hr * 0.2, hx + hr * 1.3 - facing * hr * 0.15, top + 2.3 * hr], fill=255)
        d.polygon([(hx - hr * 1.3, top + hr * 1.2), (hx + hr * 1.3, top + hr * 1.2), (x + sw * 1.1, neck + h * 0.1),
                   (x - sw * 1.1, neck + h * 0.1)], fill=255)
    else:
        # modern: torso + legs
        hip = neck + h * 0.38
        d.polygon([(hx - hr * 0.5, neck - 2), (hx + hr * 0.5, neck - 2), (x + sw, neck + h * 0.04), (x + sw * 0.95, hip),
                   (x - sw * 0.95, hip), (x - sw, neck + h * 0.04)], fill=255)
        d.polygon([(x - sw * 0.95, hip - 2), (x - sw * 0.05, hip - 2), (x - sw * 0.15, y), (x - sw * 0.75, y)], fill=255)
        d.polygon([(x + sw * 0.05, hip - 2), (x + sw * 0.95, hip - 2), (x + sw * 0.75, y), (x + sw * 0.15, y)], fill=255)
        d.ellipse([x - sw * 0.95, y - h * 0.03, x - sw * 0.05, y + h * 0.015], fill=255)
        d.ellipse([x + sw * 0.05, y - h * 0.03, x + sw * 0.95, y + h * 0.015], fill=255)
        # arms
        aw = sw * 0.32
        d.polygon([(x - sw, neck + h * 0.04), (x - sw - aw, neck + h * 0.1), (x - sw - aw * 0.8, neck + h * 0.42),
                   (x - sw + aw * 0.2, neck + h * 0.42), (x - sw + aw * 0.3, neck + h * 0.1)], fill=255)
        d.polygon([(x + sw, neck + h * 0.04), (x + sw + aw, neck + h * 0.1), (x + sw + aw * 0.8, neck + h * 0.42),
                   (x + sw - aw * 0.2, neck + h * 0.42), (x + sw - aw * 0.3, neck + h * 0.1)], fill=255)


def sil_canvas(w, h, S=2):
    im = Image.new("L", (w * S, h * S), 0)
    return im, ImageDraw.Draw(im), S


def sil_finish(im, w, h, **kw):
    m = im.resize((w, h), Image.LANCZOS)
    return silhouette(m, **kw)


# ---------------------------------------------------------------- BIBLE

LEFT_TEXT = [
    (1, "Todos los que están bajo el yugo de esclavitud, tengan a sus amos por dignos de todo honor, para que no sea blasfemado el nombre de Dios y la doctrina."),
    (2, "Y los que tienen amos creyentes, no los tengan en menos por ser hermanos, sino sírvanles mejor, por cuanto son creyentes y amados los que se benefician de su buen servicio. Esto enseña y exhorta."),
    (3, "Si alguno enseña otra cosa, y no se conforma a las sanas palabras de nuestro Señor Jesucristo, y a la doctrina que es conforme a la piedad,"),
    (4, "está envanecido, nada sabe, y delira acerca de cuestiones y contiendas de palabras, de las cuales nacen envidias, pleitos, blasfemias, malas sospechas,"),
    (5, "disputas necias de hombres corruptos de entendimiento y privados de la verdad, que toman la piedad como fuente de ganancia; apártate de los tales."),
    (6, "Pero gran ganancia es la piedad acompañada de contentamiento;"),
    (7, "porque nada hemos traído a este mundo, y sin duda nada podremos sacar."),
    (8, "Así que, teniendo sustento y abrigo, estemos contentos con esto."),
    (9, "Porque los que quieren enriquecerse caen en tentación y lazo, y en muchas codicias necias y dañosas, que hunden a los hombres en destrucción y perdición;"),
]
RIGHT_TEXT = [
    (10, "porque raíz de todos los males es el amor al dinero, el cual codiciando algunos, se extraviaron de la fe, y fueron traspasados de muchos dolores."),
    (11, "Mas tú, oh hombre de Dios, huye de estas cosas, y sigue la justicia, la piedad, la fe, el amor, la paciencia, la mansedumbre."),
    (12, "Pelea la buena batalla de la fe, echa mano de la vida eterna, a la cual asimismo fuiste llamado, habiendo hecho la buena profesión delante de muchos testigos."),
    (13, "Te mando delante de Dios, que da vida a todas las cosas, y de Jesucristo, que dio testimonio de la buena profesión delante de Poncio Pilato,"),
    (14, "que guardes el mandamiento sin mácula ni reprensión, hasta la aparición de nuestro Señor Jesucristo,"),
    (15, "la cual a su tiempo mostrará el bienaventurado y solo Soberano, Rey de reyes, y Señor de señores,"),
    (16, "el único que tiene inmortalidad, que habita en luz inaccesible; a quien ninguno de los hombres ha visto ni puede ver, al cual sea la honra y el imperio sempiterno. Amén."),
    (17, "A los ricos de este siglo manda que no sean altivos, ni pongan la esperanza en las riquezas, las cuales son inciertas, sino en el Dios vivo, que nos da todas las cosas en abundancia para que las disfrutemos."),
]


def layout_columns(verses, cols, fnt, fnum, line_h, d=None, start_chapter=None):
    """cols: list of (x0,y0,width,ymax). returns list of words (text,x,y,w,verse,idx) and draw ops"""
    if d is None:
        d = ImageDraw.Draw(Image.new("L", (10, 10)))
    words = []
    ci = 0
    x0, y0, cw, ymax = cols[0]
    x, y = x0, y0
    sp = d.textlength(" ", font=fnt)
    for vn, txt in verses:
        # verse number
        tok = [("#", str(vn))] + [("w", t) for t in txt.split(" ")]
        for i, (k, t) in enumerate(tok):
            f = fnum if k == "#" else fnt
            tw = d.textlength(t, font=f)
            if x + tw > x0 + cw and x > x0:
                x = x0
                y += line_h
                if y + line_h > ymax:
                    ci += 1
                    if ci >= len(cols):
                        return words
                    x0, y0, cw, ymax = cols[ci]
                    x, y = x0, y0
            words.append(dict(t=t, x=x, y=y, w=tw, v=vn, k=k))
            x += tw + (sp * 0.6 if k == "#" else sp)
    return words


def bible_image(Wb=3000, Hb=2000, seed=21):
    """open bible top view. returns RGBA, dict(meta) with word boxes in image coords"""
    rng = np.random.RandomState(seed)
    img = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    # leather cover
    lc = tex_scaled("Leather026", "Color", (Wb, Hb), 1.2)
    lh = tex_scaled("Leather026", "Displacement", (Wb, Hb), 1.2)
    lum = lc.mean(2)
    n = fnoise(Wb, Hb, 300, 3, seed)
    t = clamp01(0.32 + 0.5 * (lum - lum.mean()) + 0.2 * (n - 0.5))
    rgb = gradient_map(t, [(0, (10, 8, 8)), (0.4, (34, 22, 16)), (0.7, (64, 42, 28)), (1, (110, 80, 56))])
    sh = shade_from_height(lh * 8, 1.0)
    rgb *= np.clip(sh, 0.7, 1.3)[..., None]
    # wear: lighter at edges
    yy, xx = np.mgrid[0:Hb, 0:Wb].astype(np.float32)
    cover_m = Image.new("L", (Wb, Hb), 0)
    cd = ImageDraw.Draw(cover_m)
    cm = 30
    cd.rounded_rectangle([cm, cm + 40, Wb - cm, Hb - cm], radius=60, fill=255)
    cover_m = cover_m.filter(ImageFilter.GaussianBlur(2))
    ca = np.asarray(cover_m, np.float32) / 255
    edgew = blur_arr(ca, 18)
    wear = clamp01((1 - edgew) * 2.2) * ca
    rgb = rgb + wear[..., None] * np.array([0.16, 0.11, 0.07]) * (0.5 + n[..., None])
    cover = to_img(rgb, ca)
    img.alpha_composite(cover)
    # page block
    gut = Wb / 2
    pm_x, pm_top, pm_bot = 110, 110, 120
    pages = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    # stacked page edges (gilt) below pages
    edge = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    ed = ImageDraw.Draw(edge)
    for k in range(14, 0, -1):
        off = k * 2.2
        g = 0.55 + 0.45 * ((k % 3) / 2)
        col = (int(190 * g), int(146 * g), int(62 * g), 255)
        ed.rounded_rectangle([pm_x - off * 0.8, pm_top + off * 0.3, Wb - pm_x + off * 0.8, Hb - pm_bot + off], radius=14, fill=col)
    img.alpha_composite(edge.filter(ImageFilter.GaussianBlur(0.8)))
    # page sheets
    pw = Wb / 2 - pm_x
    ph = Hb - pm_top - pm_bot
    meta = {"words": [], "gutter": gut}
    for side in (0, 1):
        prgb, pa, ph_h = parchment(int(pw), int(ph), seed + side, tone="bible", margin=2, rough=0.05, creases=0)
        pa = np.ones_like(pa)
        yyp, xxp = np.mgrid[0:int(ph), 0:int(pw)].astype(np.float32)
        u = xxp / pw if side == 1 else (pw - xxp) / pw  # 0 at gutter
        shade = 0.55 + 0.45 * smooth(0.0, 0.16, u) - 0.06 * smooth(0.85, 1.0, u)
        shade += 0.05 * np.exp(-((u - 0.12) / 0.05) ** 2)
        prgb = prgb * shade[..., None]
        # page curvature mask: top & bottom edges bow near gutter
        m = Image.new("L", (int(pw), int(ph)), 0)
        md = ImageDraw.Draw(m)
        pts = []
        N = 60
        for i in range(N + 1):
            uu = i / N
            xp = uu * pw if side == 1 else pw - uu * pw
            bow = 18 * (1 - smooth(0, 0.3, np.array(uu))).item()
            pts.append((xp, bow + 4))
        for i in range(N, -1, -1):
            uu = i / N
            xp = uu * pw if side == 1 else pw - uu * pw
            bow = 12 * (1 - smooth(0, 0.3, np.array(uu))).item()
            pts.append((xp, ph - 4 - bow))
        md.polygon(pts, fill=255)
        ma = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
        pimg = to_img(prgb, ma)
        # text
        td = ImageDraw.Draw(pimg)
        fnt = font("garamond", 46)
        fnum = font("garamond_b", 30)
        lh = 60
        margin_in, margin_out = 120, 90
        colw = (pw - margin_in - margin_out - 60) / 2
        if side == 0:
            cx0 = margin_out
        else:
            cx0 = margin_in
        top = 190
        cols = [(cx0, top, colw, ph - 110), (cx0 + colw + 60, top, colw, ph - 110)]
        # header
        hdr = "1 TIMOTEO 6"
        hf = font("cinzel", 40)
        hw = td.textlength(hdr, font=hf)
        td.text(((pw - hw) / 2, 80), hdr, font=hf, fill=(70, 50, 30, 255))
        td.line([(cx0, 150), (pw - (margin_in if side == 0 else margin_out), 150)], fill=(150, 120, 80, 200), width=2)
        # column rule
        rx = cx0 + colw + 30
        td.line([(rx, top), (rx, ph - 130)], fill=(160, 130, 90, 160), width=2)
        verses = LEFT_TEXT if side == 0 else RIGHT_TEXT
        if side == 0:
            # chapter number drop
            words = layout_columns([(0, "")] + verses[:0], cols, fnt, fnum, lh)
            words = []
            # large chapter 6 drop-cap: place at verse 1
            cap = font("cinzel_b", 150)
            td.text((cx0, top - 22), "6", font=cap, fill=(120, 84, 34, 255))
            cols0 = [(cx0 + 110, top, colw - 110, top + lh * 2.2)] + [(cx0, top + lh * 2, colw, ph - 110)] + cols[1:]
            words = layout_columns(verses, cols0, fnt, fnum, lh)
        else:
            words = layout_columns(verses, cols, fnt, fnum, lh)
        for wd in words:
            f = fnum if wd["k"] == "#" else fnt
            col = (150, 100, 40, 255) if wd["k"] == "#" else (34, 26, 20, 255)
            dy = -6 if wd["k"] == "#" else 0
            td.text((wd["x"], wd["y"] + dy), wd["t"], font=f, fill=col)
        # subtle ink absorption: blur a touch
        ox = pm_x if side == 0 else gut
        for wd in words:
            meta["words"].append(dict(t=wd["t"], x=wd["x"] + ox, y=wd["y"] + pm_top, w=wd["w"], h=lh, v=wd["v"], k=wd["k"], side=side))
        pages.alpha_composite(pimg, (int(ox), int(pm_top)))
    img.alpha_composite(pages)
    # gutter shadow line
    g = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.rectangle([gut - 6, pm_top, gut + 6, Hb - pm_bot], fill=(30, 20, 12, 160))
    g = g.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(g)
    # ribbon bookmark (gold satin) from gutter top down across right page and out bottom
    rib = Image.new("RGBA", (Wb, Hb + 300), (0, 0, 0, 0))
    rw = 46
    pts = []
    x_top = gut + 30
    path = [(gut + 4, 60), (gut + 10, 600), (gut + 22, 1200), (gut + 60, 1750), (gut + 150, Hb + 250)]
    from PIL import ImageDraw as ID
    # build ribbon as dense polyline with stripes
    P = []
    for i in range(len(path) - 1):
        for s in np.linspace(0, 1, 40, endpoint=False):
            P.append((lerp(path[i][0], path[i + 1][0], s), lerp(path[i][1], path[i + 1][1], s)))
    P.append(path[-1])
    rd = ID.Draw(rib)
    for i in range(len(P) - 1):
        (x1, y1), (x2, y2) = P[i], P[i + 1]
        tw = 0.75 + 0.25 * math.sin(i * 0.09)
        for k in range(-rw // 2, rw // 2):
            v = k / (rw / 2)
            b = (0.55 + 0.45 * math.cos(v * 1.4)) * tw + 0.15 * math.sin(k * 0.9)
            c = (int(min(255, 196 * b)), int(min(255, 150 * b)), int(min(255, 60 * b)), 255)
            rd.line([(x1 + k, y1), (x2 + k, y2)], fill=c, width=2)
    # notch at end
    ex, ey = P[-1]
    rd.polygon([(ex - rw / 2, ey), (ex, ey - 40), (ex + rw / 2, ey), (ex + rw / 2, ey + 40), (ex - rw / 2, ey + 40)], fill=(0, 0, 0, 0))
    rib = rib.filter(ImageFilter.GaussianBlur(0.7))
    ribsh = shadow_of(rib, 8, 0.55)
    big = Image.new("RGBA", (Wb, Hb + 300), (0, 0, 0, 0))
    big.alpha_composite(img)
    big.alpha_composite(ribsh, (14 - 24, 18 - 24))
    big.alpha_composite(rib)
    meta["size"] = big.size
    return big, meta
