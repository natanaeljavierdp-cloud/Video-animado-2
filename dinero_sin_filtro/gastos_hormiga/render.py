# -*- coding: utf-8 -*-
"""Dinero Sin Filtro - "Los gastos hormiga"
Render 2D cinematográfico (Pillow + numpy), 1080x1920 @24fps.
Uso: python3 render.py <assets_dir> <out_dir> [workers] [frames...]
"""
import math, os, sys, json, random, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
FPS = 24
ASSETS = sys.argv[1] if len(sys.argv) > 1 else '.'
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'
AUDIO_DUR = 49.554286
NF = int(math.ceil(AUDIO_DUR * FPS))          # 1190
DUR = NF / FPS

OFF = (247, 245, 240); DARKBG = (14, 15, 14); INK = (17, 17, 17)
GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48)
WHITE = (255, 255, 255); CIERRE_BG = (244, 243, 237)

FD = '/usr/share/fonts/opentype/inter/'
JB = '/usr/share/fonts/truetype/jetbrains-mono/'
FONTS = {'black': FD + 'Inter-Black.otf', 'disp': FD + 'InterDisplay-Black.otf',
         'xb': FD + 'Inter-ExtraBold.otf', 'bold': FD + 'Inter-Bold.otf',
         'semi': FD + 'Inter-SemiBold.otf',
         'mono': JB + 'JetBrainsMono-ExtraBold.ttf', 'monob': JB + 'JetBrainsMono-Bold.ttf',
         'monom': JB + 'JetBrainsMono-Medium.ttf'}

# ------------------------------------------------------------------ easing
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def seg(t, a, b): return cl((t - a) / (b - a))
def sst(a, b, x): u = seg(x, a, b); return u * u * (3 - 2 * u)
def eo(u): u = cl(u); return 1 - (1 - u) ** 3
def ei(u): u = cl(u); return u ** 3
def eio(u): u = cl(u); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def eob(u, s=1.70158):
    u = cl(u); c3 = s + 1; return 1 + c3 * (u - 1) ** 3 + s * (u - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def lerpc(c1, c2, u): return tuple(int(round(lerp(a, b, u))) for a, b in zip(c1, c2))

# ------------------------------------------------------------------ fonts / text
@functools.lru_cache(None)
def font(kind, size): return ImageFont.truetype(FONTS[kind], size)

def text_mask(txt, kind, size, track=0):
    f = font(kind, size); asc, desc = f.getmetrics(); pad = 6 + abs(track)
    if track == 0:
        wdt = f.getlength(txt)
    else:
        wdt = sum(f.getlength(c) for c in txt) + track * max(0, len(txt) - 1)
    m = Image.new('L', (int(math.ceil(wdt)) + 2 * pad, asc + desc + 2 * pad), 0)
    d = ImageDraw.Draw(m)
    if track == 0:
        d.text((pad, pad), txt, font=f, fill=255)
    else:
        x = pad
        for c in txt:
            d.text((x, pad), c, font=f, fill=255); x += f.getlength(c) + track
    return m

def colorize(mask, color):
    s = Image.new('RGBA', mask.size, tuple(color) + (0,)); s.putalpha(mask); return s

@functools.lru_cache(None)
def tspr(txt, kind, size, color, track=0, crop=True):
    m = text_mask(txt, kind, size, track)
    if crop:
        bb = m.getbbox()
        if bb:
            m = m.crop((bb[0] - 3, bb[1] - 3, bb[2] + 3, bb[3] + 3))
    return colorize(m, color)

def rich_line(segs, kind, size, track=0):
    """segs: list of (text,color). Una línea con varios colores (alineada a la línea base)."""
    f = font(kind, size); asc, desc = f.getmetrics(); pad = 8
    full = ''.join(s for s, _ in segs)
    wdt = int(math.ceil(f.getlength(full) + track * max(0, len(full) - 1))) + 2 * pad
    img = Image.new('RGBA', (wdt, asc + desc + 2 * pad), (0, 0, 0, 0))
    x = pad
    for s, col in segs:
        m = Image.new('L', img.size, 0); d = ImageDraw.Draw(m)
        if track == 0:
            d.text((x, pad), s, font=f, fill=255); x += f.getlength(s)
        else:
            for c in s:
                d.text((x, pad), c, font=f, fill=255); x += f.getlength(c) + track
        img = Image.alpha_composite(img, colorize(m, col))
    return img

def blur_L(m, r):
    if r <= 0: return m
    if r < 6: return m.filter(ImageFilter.GaussianBlur(r))
    k = max(1, int(r / 4)); w, h = m.size
    sm = m.resize((max(1, w // k), max(1, h // k)), Image.BOX).filter(ImageFilter.GaussianBlur(r / k))
    return sm.resize((w, h), Image.BILINEAR)

def padimg(spr, p):
    o = Image.new('RGBA', (spr.width + 2 * p, spr.height + 2 * p), (0, 0, 0, 0)); o.paste(spr, (p, p)); return o

def glowify(spr, r, color, strength=1.0, core=True):
    p = int(r * 2.2); s = padimg(spr, p); a = s.getchannel('A')
    g = blur_L(a, r)
    if strength != 1: g = g.point([min(255, int(v * strength)) for v in range(256)])
    gl = colorize(g, color)
    if core: gl = Image.alpha_composite(gl, colorize(blur_L(a, max(2, r / 4)).point([min(255, int(v * strength * .8)) for v in range(256)]), color))
    return Image.alpha_composite(gl, s)

def shadowed(spr, r=30, dy=24, op=0.25, color=(0, 0, 0)):
    p = int(r * 2.2 + abs(dy)); s = padimg(spr, p); a = s.getchannel('A')
    g = blur_L(a, r).point([int(v * op) for v in range(256)])
    sh = Image.new('L', s.size, 0); sh.paste(g, (0, dy))
    return Image.alpha_composite(colorize(sh, color), s)

def blurred(spr, r):
    if r <= 0.5: return spr
    p = int(r * 2.5); s = padimg(spr, p)
    pm = s.convert('RGBa')
    k = max(1, int(r / 4)); w, h = pm.size
    if k > 1:
        sm = pm.resize((max(1, w // k), max(1, h // k)), Image.BOX).filter(ImageFilter.GaussianBlur(r / k)).resize((w, h), Image.BILINEAR)
    else:
        sm = pm.filter(ImageFilter.GaussianBlur(r))
    return sm.convert('RGBA')

def shape(w, h, fn, color, ss=3):
    m = Image.new('L', (w * ss, h * ss), 0); fn(ImageDraw.Draw(m), ss)
    return colorize(m.resize((w, h), Image.LANCZOS), color)

def alpha_mul(img, a):
    if a >= 0.999: return img
    out = img.copy(); out.putalpha(img.getchannel('A').point([int(v * a) for v in range(256)])); return out

# ------------------------------------------------------------------ camera / placement
class Cam:
    def __init__(s): s.x = s.y = 0.0; s.z = 1.0; s.r = 0.0; s.sx = s.sy = 0.0
    def proj(s, x, y, d=1.0):
        z = s.z ** d; dx = (x - s.x * d) * z; dy = (y - s.y * d) * z
        th = math.radians(s.r * d); c, sn = math.cos(th), math.sin(th)
        return W / 2 + dx * c - dy * sn + s.sx * d, H / 2 + dx * sn + dy * c + s.sy * d, z, s.r * d
CAM = Cam()

def _pm(spr):
    pm = getattr(spr, '_pmc', None)
    if pm is None:
        pm = spr.convert('RGBa')
        try: spr._pmc = pm
        except Exception: pass
    return pm

def _mip(spr, k):
    if k == 0: return spr
    c = getattr(spr, '_mips', None)
    if c is None:
        c = {}
        try: spr._mips = c
        except Exception: pass
    if k not in c:
        f = 2 ** k
        c[k] = spr.resize((max(1, spr.width // f), max(1, spr.height // f)), Image.LANCZOS)
    return c[k]

def place(cv, spr, x, y, s=1.0, sy=None, rot=0.0, a=1.0, d=1.0, shear=0.0, screen=False, res=1.0, resample=Image.BICUBIC):
    if spr is None or a <= 0.003: return
    sx_ = s / res; sy_ = (s if sy is None else sy) / res
    if screen: X, Y, Z, R = x, y, 1.0, 0.0
    else: X, Y, Z, R = CAM.proj(x, y, d)
    th = math.radians(rot + R); c, sn = math.cos(th), math.sin(th)
    a00, a01 = sx_ * Z, 0.0; a10, a11 = shear * sx_ * Z, sy_ * Z
    A = np.array([[c * a00 - sn * a10, c * a01 - sn * a11], [sn * a00 + c * a10, sn * a01 + c * a11]])
    det = abs(np.linalg.det(A))
    if det < 1e-6: return
    sc = math.sqrt(det); k = 0
    while sc * (2 ** k) < 0.5 and k < 5: k += 1
    src = _mip(spr, k)
    if k: A = A * (2 ** k)
    w, h = src.size
    cs = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ A.T + [X, Y]
    x0 = max(0, int(math.floor(cs[:, 0].min())) - 1); x1 = min(W, int(math.ceil(cs[:, 0].max())) + 1)
    y0 = max(0, int(math.floor(cs[:, 1].min())) - 1); y1 = min(H, int(math.ceil(cs[:, 1].max())) + 1)
    if x1 <= x0 or y1 <= y0: return
    Ai = np.linalg.inv(A)
    ox, oy = x0 - X + 0.5, y0 - Y + 0.5
    data = (Ai[0, 0], Ai[0, 1], Ai[0, 0] * ox + Ai[0, 1] * oy + w / 2 - 0.5,
            Ai[1, 0], Ai[1, 1], Ai[1, 0] * ox + Ai[1, 1] * oy + h / 2 - 0.5)
    pm = _pm(src) if k == 0 else src.convert('RGBa')
    out = pm.transform((x1 - x0, y1 - y0), Image.AFFINE, data, resample=resample)
    if a < 0.999: out = out.point([int(v * a) for v in range(256)] * 4)
    cv.alpha_composite(out.convert('RGBA'), (x0, y0))

def scr(x, y, d=1.0):
    X, Y, Z, R = CAM.proj(x, y, d); return X, Y

# ------------------------------------------------------------------ AA polyline / shapes in screen space
def poly_aa(cv, pts, width, color, glow=0, glow_strength=1.0, closed=False, fill=False, a=1.0):
    if len(pts) < 2: return
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; m = width + glow * 2.5 + 4
    x0 = max(0, int(min(xs) - m)); x1 = min(W, int(max(xs) + m)); y0 = max(0, int(min(ys) - m)); y1 = min(H, int(max(ys) + m))
    if x1 <= x0 or y1 <= y0: return
    ss = 2; L = Image.new('L', ((x1 - x0) * ss, (y1 - y0) * ss), 0); d = ImageDraw.Draw(L)
    P = [((px - x0) * ss, (py - y0) * ss) for px, py in pts]
    if fill:
        d.polygon(P, fill=255)
    else:
        d.line(P + ([P[0]] if closed else []), fill=255, width=max(1, int(width * ss)), joint='curve')
        r = width * ss / 2
        for px, py in (P[0], P[-1]): d.ellipse((px - r, py - r, px + r, py + r), fill=255)
    L = L.resize((x1 - x0, y1 - y0), Image.BOX)
    if a < 1: L = L.point([int(v * a) for v in range(256)])
    if glow > 0:
        g = blur_L(L, glow).point([min(255, int(v * glow_strength)) for v in range(256)])
        cv.alpha_composite(colorize(g, color), (x0, y0))
    cv.alpha_composite(colorize(L, color), (x0, y0))

def rect_screen(cv, x0, y0, x1, y1, color, a=1.0, glow=0, gs=1.0, radius=0):
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    if x1 - x0 < 1 or y1 - y0 < 1: return
    m = int(glow * 2.5) + 2
    bx0, by0 = max(0, x0 - m), max(0, y0 - m); bx1, by1 = min(W, x1 + m), min(H, y1 + m)
    if bx1 <= bx0 or by1 <= by0: return
    L = Image.new('L', (bx1 - bx0, by1 - by0), 0); d = ImageDraw.Draw(L)
    if radius: d.rounded_rectangle((x0 - bx0, y0 - by0, x1 - bx0 - 1, y1 - by0 - 1), radius=radius, fill=int(255 * a))
    else: d.rectangle((x0 - bx0, y0 - by0, x1 - bx0 - 1, y1 - by0 - 1), fill=int(255 * a))
    if glow:
        g = blur_L(L, glow).point([min(255, int(v * gs)) for v in range(256)]); cv.alpha_composite(colorize(g, color), (bx0, by0))
    cv.alpha_composite(colorize(L, color), (bx0, by0))

# ------------------------------------------------------------------ assets
@functools.lru_cache(None)
def logo_icon(light=False, size=300):
    im = np.asarray(Image.open(os.path.join(ASSETS, 'logo_dinero_sin_filtro.png')).convert('RGB')).astype(np.float32)
    im = im[450:1090, 675:1335]
    bg = np.array([248, 246, 241], np.float32)
    dist = np.sqrt(((im - bg) ** 2).sum(-1))
    gmask = (im[..., 1] - (im[..., 0] + im[..., 2]) / 2) > 30
    alpha = np.clip(dist / 330.0, 0, 1)
    alpha = np.where(gmask, np.clip(dist / 250.0, 0, 1), alpha)
    ink = np.array(OFF if light else INK, np.float32); grn = np.array(GREEN, np.float32)
    gm = np.clip((im[..., 1] - (im[..., 0] + im[..., 2]) / 2 - 10) / 40.0, 0, 1)[..., None]
    rgb = ink * (1 - gm) + grn * gm
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(out, 'RGBA')
    sc = size / img.width
    return img.resize((size, int(img.height * sc)), Image.LANCZOS)

def rr_mask(w, h, r, ss=3):
    m = Image.new('L', (w * ss, h * ss), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)

def grad_img(w, h, c1, c2, angle=35):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    th = math.radians(angle); u = (xx * math.cos(th) + yy * math.sin(th)); u = (u - u.min()) / (u.max() - u.min())
    c1 = np.array(c1, np.float32); c2 = np.array(c2, np.float32)
    return (c1 * (1 - u[..., None]) + c2 * u[..., None])


@functools.lru_cache(None)
def soft_ellipse(w, h, r, color=(0, 0, 0), op=1.0):
    p = int(r * 2.2); m = Image.new('L', (w + 2 * p, h + 2 * p), 0)
    ImageDraw.Draw(m).ellipse((p, p, p + w, p + h), fill=int(255 * op))
    return colorize(blur_L(m, r), color)

@functools.lru_cache(None)
def soft_disc(rad, blur, color, op):
    return soft_ellipse(rad * 2, rad * 2, blur, color, op)


@functools.lru_cache(None)
def stamp_sprite(txt, color, size=60, angle=-12, w=None):
    t = tspr(txt, 'black', size, color, 3)
    bw = (w or t.width + size) ; bh = t.height + int(size * 0.9)
    img = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    bd = Image.new('L', (bw * 2, bh * 2), 0); ImageDraw.Draw(bd).rounded_rectangle((6, 6, bw * 2 - 7, bh * 2 - 7), radius=int(size * .5), outline=255, width=int(size * .22))
    img.alpha_composite(colorize(bd.resize((bw, bh), Image.LANCZOS), color))
    img.alpha_composite(t, ((bw - t.width) // 2, (bh - t.height) // 2))
    rng = np.random.default_rng(len(txt) * 7 + size)
    a = np.asarray(img.getchannel('A')).astype(np.float32)
    n = rng.random(a.shape); n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255
    a = a * np.clip(0.55 + (n - 0.5) * 3.0 + 0.45, 0.25, 1.0)
    img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return img.rotate(angle, resample=Image.BICUBIC, expand=True)

@functools.lru_cache(None)
def tag_sprite(txt, color, txtcol=WHITE, size=30, kind='mono'):
    t = tspr(txt, kind, size, txtcol, 1); w, h = t.width + 60, t.height + 36
    b = shape(w, h, lambda dd, s: dd.rounded_rectangle((0, 0, w * s - 1, h * s - 1), radius=h * s // 2, fill=255), color)
    b.alpha_composite(t, (30, 18)); return b

@functools.lru_cache(None)
def bg_sprite(kind):
    w, h = 1700, 2800
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    r = np.sqrt(((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2)
    if kind == 'light':
        base = np.array(OFF, np.float32)
        img = base[None, None, :] * (1.0 + 0.015 - 0.05 * r[..., None] ** 1.5)
        grid = ((xx % 64) < 2) | ((yy % 64) < 2)
        img[grid] *= 0.975
        # manchas suaves (profundidad)
        for (px, py, rad, col, op) in [(0.25, 0.3, 380, (200, 225, 208), .35), (0.8, 0.62, 460, (225, 222, 214), .5), (0.4, 0.8, 300, (210, 230, 216), .3)]:
            dd = np.sqrt((xx - px * w) ** 2 + (yy - py * h) ** 2); a = np.clip(1 - dd / rad, 0, 1) ** 2 * op
            img = img * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None]
    elif kind == 'dawn':
        base = np.array(OFF, np.float32)
        img = base[None, None, :] * (1.0 - 0.04 * r[..., None] ** 1.5)
        grid = ((xx % 64) < 2) | ((yy % 64) < 2); img[grid] *= 0.978
        dd = np.sqrt(((xx - cx) / 1.0) ** 2 + ((yy - h * 0.95) / 1.15) ** 2); a = np.clip(1 - dd / 1500, 0, 1) ** 1.6
        img = img * (1 - 0.55 * a[..., None]) + np.array((205, 236, 196), np.float32) * 0.55 * a[..., None]
        dd = np.sqrt(((xx - cx)) ** 2 + ((yy - h * 0.98)) ** 2); a = np.clip(1 - dd / 700, 0, 1) ** 2
        img = img * (1 - 0.5 * a[..., None]) + np.array((255, 240, 200), np.float32) * 0.5 * a[..., None]
    else:  # dark / red
        base = np.array(DARKBG, np.float32)
        img = np.broadcast_to(base, (h, w, 3)).copy()
        gcol = np.array((31, 163, 91) if kind == 'dark' else (217, 59, 48), np.float32)
        dd = np.sqrt(((xx - cx * 1.1) / 1.0) ** 2 + ((yy - cy * 0.8) / 1.25) ** 2); a = np.clip(1 - dd / 1250, 0, 1) ** 2.2 * 0.20
        img = img * (1 - a[..., None]) + gcol * a[..., None]
        dd = np.sqrt((xx - cx * 0.6) ** 2 + (yy - cy * 1.5) ** 2); a = np.clip(1 - dd / 900, 0, 1) ** 2 * 0.08
        img = img * (1 - a[..., None]) + np.array((31, 163, 91), np.float32) * a[..., None]
        grid = ((xx % 64) < 2) | ((yy % 64) < 2); img[grid] += 5
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img, 'RGB').convert('RGBA')

def draw_bg(cv, kind, par=0.3, a=1.0):
    spr = bg_sprite(kind)
    z = max(0.82, CAM.z ** par)
    X = W / 2 + (-CAM.x * par) * z + CAM.sx * par; Y = H / 2 + (-CAM.y * par) * z + CAM.sy * par
    mx = (spr.width * z - W) / 2; my = (spr.height * z - H) / 2
    X = cl(X, W / 2 - mx, W / 2 + mx); Y = cl(Y, H / 2 - my, H / 2 + my)
    place(cv, spr, X, Y, s=z, rot=CAM.r * par, screen=True, resample=Image.BILINEAR, a=a)

# partículas
_rng = random.Random(11)
PARTS = []
for i in range(46):
    front = i < 16
    PARTS.append(dict(x=_rng.uniform(-750, 750), y=_rng.uniform(-1300, 1300), d=_rng.uniform(1.35, 2.0) if front else _rng.uniform(0.45, 0.95),
                      r=_rng.uniform(18, 46) if front else _rng.uniform(3, 8), sp=_rng.uniform(10, 34), ph=_rng.uniform(0, 6.28), front=front))

def draw_particles(cv, t, dark=True, front=False, amt=1.0, col=None):
    for p in PARTS:
        if p['front'] != front: continue
        y = (p['y'] - p['sp'] * t * (1.6 if front else 1) + 1300) % 2600 - 1300
        x = p['x'] + 22 * math.sin(t * 0.4 + p['ph'])
        if front:
            c = col or ((220, 240, 228) if dark else (160, 175, 165)); op = 0.10 if dark else 0.10
            spr = soft_disc(int(p['r']), int(p['r'] * .5 + 6), c, 1.0)
        else:
            c = col or ((200, 230, 210) if dark else (120, 130, 124)); op = 0.55 if dark else 0.35
            spr = soft_disc(int(p['r']), 2, c, 1.0)
        tw = 0.6 + 0.4 * math.sin(t * 1.7 + p['ph'] * 3)
        place(cv, spr, x, y, d=p['d'], a=op * amt * tw)

# ------------------------------------------------------------------ transiciones globales
WHIPS = [(13.50, (-1, 0)), (16.36, (1, 0)), (27.40, (0, -1)), (56.50, (-1, 0)), (71.08, (1, 0))]
WDIST = 1500
def whip_off(t):
    ox = oy = 0.0
    for tc, (dx, dy) in WHIPS:
        if tc - 0.17 <= t < tc:
            k = ei((t - (tc - 0.17)) / 0.17); ox += -dx * k * WDIST; oy += -dy * k * WDIST
        elif tc <= t < tc + 0.22:
            k = 1 - eo((t - tc) / 0.22); ox += dx * k * WDIST; oy += dy * k * WDIST
    return ox, oy

IMPACTS = [(11.30, 1.0), (30.50, 0.45), (42.98, 1.0), (57.72, 0.8)]
def shake(t):
    sx = sy = 0.0; r = 0.0
    for t0, amp in IMPACTS:
        if t >= t0:
            e = amp * math.exp(-(t - t0) / 0.22)
            sx += e * 26 * math.sin((t - t0) * 61); sy += e * 22 * math.sin((t - t0) * 47 + 1); r += e * 0.9 * math.sin((t - t0) * 37)
    return sx, sy, r

def setcam(t, x=0.0, y=0.0, z=1.0, r=0.0, hh=1.0):
    CAM.x, CAM.y, CAM.z = x, y, z
    CAM.sx = hh * (3.2 * math.sin(t * 1.13) + 1.9 * math.sin(t * 2.31 + 1.3))
    CAM.sy = hh * (2.8 * math.sin(t * 0.93 + 0.5) + 1.6 * math.sin(t * 2.71 + 2.1))
    CAM.r = r + hh * (0.16 * math.sin(t * 0.71 + 0.3) + 0.07 * math.sin(t * 1.93))
    ox, oy = whip_off(T_GLOBAL[0]); CAM.sx += ox; CAM.sy += oy
    sx, sy, sr = shake(T_GLOBAL[0]); CAM.sx += sx; CAM.sy += sy; CAM.r += sr

T_GLOBAL = [0.0]

# ------------------------------------------------------------------ ESCENAS
# Cada escena: fn(cv, t) -> dict(dark=bool, beam=float, beamcol=..., vig=float)

# ================================================================== GASTOS HORMIGA - ESCENAS
NEON = (70, 235, 140)
GLASS_BASE = (34, 42, 38)

def kf(t, pts):
    if t <= pts[0][0]: return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if t <= b: return lerp(va, vb, eio(seg(t, a, b)))
    return pts[-1][1]

@functools.lru_cache(None)
def glass_panel(w, h, r=40, accent=GREEN, bop=0.9, glow=12, base=GLASS_BASE, op=0.62):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    hl = 0.16 * (1 - yy / h) ** 2
    u = xx / w * 0.8 + yy / h * 0.45
    hl += np.exp(-((u - 0.30) / 0.07) ** 2) * 0.10 + np.exp(-((u - 0.45) / 0.02) ** 2) * 0.06
    rgb = np.array(base, np.float32)[None, None, :] * (1 - hl[..., None]) + 255 * hl[..., None]
    m = np.asarray(rr_mask(w, h, r)).astype(np.float32) / 255
    al = np.clip(op + hl * 0.6, 0, 1) * m
    img = Image.fromarray(np.dstack([rgb, al * 255]).clip(0, 255).astype(np.uint8), 'RGBA')
    bd = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(bd).rounded_rectangle((2, 2, w * 2 - 3, h * 2 - 3), radius=r * 2, outline=255, width=6)
    bd = bd.resize((w, h), Image.LANCZOS).point([int(v * bop) for v in range(256)])
    p = int(glow * 2.2); out = padimg(img, p)
    bdp = Image.new('L', out.size, 0); bdp.paste(bd, (p, p))
    if glow:
        out = Image.alpha_composite(colorize(blur_L(bdp, glow).point([min(255, int(v * 1.3)) for v in range(256)]), accent), out)
    out = Image.alpha_composite(out, colorize(bdp, lerpc(accent, (255, 255, 255), 0.25)))
    return out

def compose(base, items):
    """items: (sprite, cx, cy) en coords relativas al centro del panel."""
    img = base.copy()
    for spr, cx, cy in items:
        img.alpha_composite(spr, (int(img.width / 2 + cx - spr.width / 2), int(img.height / 2 + cy - spr.height / 2)))
    return img

# ---------------- iconos lineales
def _icon(size, fn, color, ss=4):
    m = Image.new('L', (size * ss, size * ss), 0); fn(ImageDraw.Draw(m), size * ss)
    return colorize(m.resize((size, size), Image.LANCZOS), color)

@functools.lru_cache(None)
def icon_coffee(size=160, color=OFF):
    def f(d, S):
        k = S / 100; lw = int(6 * k)
        d.rounded_rectangle((18 * k, 40 * k, 70 * k, 88 * k), radius=10 * k, outline=255, width=lw)
        d.arc((60 * k, 48 * k, 86 * k, 74 * k), -90, 90, fill=255, width=lw)
        d.line((10 * k, 93 * k, 80 * k, 93 * k), fill=255, width=lw)
        for x in (32, 46, 58):
            d.arc((x * k - 6 * k, 10 * k, x * k + 6 * k, 22 * k), 90, 270, fill=255, width=int(4 * k))
            d.arc((x * k - 6 * k, 21 * k, x * k + 6 * k, 33 * k), -90, 90, fill=255, width=int(4 * k))
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_soda(size=160, color=OFF):
    def f(d, S):
        k = S / 100; lw = int(6 * k)
        d.polygon([(26 * k, 34 * k), (74 * k, 34 * k), (66 * k, 94 * k), (34 * k, 94 * k)], outline=255, width=lw)
        d.rounded_rectangle((20 * k, 26 * k, 80 * k, 38 * k), radius=5 * k, fill=255)
        d.line((54 * k, 30 * k, 64 * k, 4 * k), fill=255, width=lw); d.line((64 * k, 4 * k, 78 * k, 4 * k), fill=255, width=lw)
        d.line((30 * k, 58 * k, 70 * k, 58 * k), fill=255, width=int(4 * k))
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_app(size=160, color=OFF):
    def f(d, S):
        k = S / 100; lw = int(6 * k)
        d.rounded_rectangle((28 * k, 6 * k, 72 * k, 94 * k), radius=10 * k, outline=255, width=lw)
        for gx in (40, 60):
            for gy in (28, 48, 68):
                d.rounded_rectangle((gx * k - 6 * k, gy * k - 6 * k, gx * k + 6 * k, gy * k + 6 * k), radius=3 * k, fill=255)
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_play(size=120, color=OFF):
    def f(d, S):
        k = S / 100
        d.rounded_rectangle((6 * k, 16 * k, 94 * k, 84 * k), radius=14 * k, outline=255, width=int(6 * k))
        d.polygon([(40 * k, 34 * k), (40 * k, 66 * k), (68 * k, 50 * k)], fill=255)
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_note(size=120, color=OFF):
    def f(d, S):
        k = S / 100; lw = int(7 * k)
        d.ellipse((14 * k, 66 * k, 40 * k, 88 * k), fill=255); d.ellipse((58 * k, 56 * k, 84 * k, 78 * k), fill=255)
        d.line((37 * k, 78 * k, 37 * k, 18 * k), fill=255, width=lw); d.line((81 * k, 68 * k, 81 * k, 8 * k), fill=255, width=lw)
        d.polygon([(34 * k, 14 * k), (84 * k, 4 * k), (84 * k, 20 * k), (34 * k, 30 * k)], fill=255)
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_cloud(size=120, color=OFF):
    def f(d, S):
        k = S / 100; m = Image.new('L', (S, S), 0); dd = ImageDraw.Draw(m)
        for e in ((10, 44, 46, 80), (28, 24, 72, 68), (54, 38, 92, 80), (24, 56, 80, 80)):
            dd.ellipse(tuple(v * k for v in e), fill=255)
        inner = m.filter(ImageFilter.MinFilter(int(7 * k) | 1))
        d.bitmap((0, 0), ImageChops.subtract(m, inner), fill=255)
    return _icon(size, f, color)

@functools.lru_cache(None)
def icon_check(size=56, color=GREEN):
    def f(d, S):
        k = S / 100
        d.ellipse((2 * k, 2 * k, 98 * k, 98 * k), fill=255)
    disc = _icon(size, f, color)
    ck = _icon(size, lambda d, S: d.line([(28 * S / 100, 52 * S / 100), (44 * S / 100, 68 * S / 100), (74 * S / 100, 34 * S / 100)], fill=255, width=int(11 * S / 100), joint='curve'), (12, 30, 20))
    disc.alpha_composite(ck); return disc

# ---------------- ladrón (silueta)
@functools.lru_cache(None)
def thief_sprite():
    w, h, ss = 440, 660, 3
    m = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(m)
    S = lambda pts: [(x * ss, y * ss) for x, y in pts]
    d.ellipse(S([(150, 30), (300, 200)])[0] + S([(150, 30), (300, 200)])[1], fill=255)  # capucha
    d.polygon(S([(150, 150), (310, 150), (350, 250), (345, 420), (310, 470), (330, 640), (275, 640), (250, 480), (215, 640), (160, 640), (175, 470), (140, 420), (128, 260)]), fill=255)
    d.line(S([(300, 230), (375, 295), (415, 268)]), fill=255, width=38 * ss, joint='curve')
    d.ellipse(S([(398, 250), (434, 286)])[0] + S([(398, 250), (434, 286)])[1], fill=255)
    d.line(S([(170, 240), (120, 340), (150, 420)]), fill=255, width=36 * ss, joint='curve')
    m = m.resize((w, h), Image.LANCZOS)
    body = colorize(m, (5, 6, 5))
    rim = colorize(blur_L(m, 16).point([min(255, int(v * 0.8)) for v in range(256)]), RED)
    p = 40; out = Image.alpha_composite(padimg(rim, 0), body)
    return padimg(out, p)

@functools.lru_cache(None)
def thief_eyes():
    e = Image.new('L', (440 * 3, 660 * 3), 0); d = ImageDraw.Draw(e)
    for cx in (238, 278):
        d.ellipse(((cx - 13) * 3, 104 * 3, (cx + 13) * 3, 116 * 3), fill=255)
    e = e.resize((440, 660), Image.LANCZOS)
    return padimg(glowify(colorize(e, (255, 120, 110)), 8, RED, 1.4), 40 - int(8 * 2.2))

# ---------------- tarjeta bancaria de cristal
@functools.lru_cache(None)
def bank_card():
    base = glass_panel(820, 520, 44)
    chip = shape(120, 92, lambda dd, s: dd.rounded_rectangle((0, 0, 120 * s - 1, 92 * s - 1), radius=16 * s, outline=255, width=5 * s), (190, 196, 190))
    items = [(tspr('MI CUENTA', 'xb', 40, OFF, 4), -230, -180),
             (chip, -280, -40),
             (tspr('**** **** **** 4821', 'monob', 46, (210, 214, 208)), 0, 90),
             (tspr('SALDO', 'monom', 26, GRAY, 6), -300, 175),
             (tspr('$ • • • •', 'mono', 34, OFF), -110, 175)]
    dot = shape(40, 40, lambda dd, s: dd.ellipse((0, 0, 40 * s - 1, 40 * s - 1), fill=255), GREEN)
    items.append((glowify(dot, 8, GREEN, 1.0), 330, -190))
    return compose(base, items)

# ---------------- hormigas / monedas / billetera
@functools.lru_cache(None)
def ant_sprite(frame):
    w, h, ss = 150, 100, 3
    m = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(m)
    E = lambda x0, y0, x1, y1: d.ellipse((x0 * ss, y0 * ss, x1 * ss, y1 * ss), fill=255)
    E(14, 36, 62, 66); E(62, 40, 88, 60); E(88, 36, 116, 62)
    lw = 5 * ss
    sw = 1 if frame == 0 else -1
    for lx, ang in ((68, -1), (75, 0), (82, 1)):
        k = (ang * 9 + sw * (8 if ang != 0 else -8))
        d.line([(lx * ss, 50 * ss), ((lx + k * 0.6) * ss, 24 * ss), ((lx + k) * ss, 10 * ss)], fill=255, width=lw, joint='curve')
        d.line([(lx * ss, 50 * ss), ((lx - k * 0.6) * ss, 76 * ss), ((lx - k) * ss, 90 * ss)], fill=255, width=lw, joint='curve')
    d.line([(110 * ss, 40 * ss), (126 * ss, 22 * ss), (140 * ss, 18 * ss)], fill=255, width=4 * ss, joint='curve')
    d.line([(110 * ss, 58 * ss), (126 * ss, 76 * ss), (140 * ss, 80 * ss)], fill=255, width=4 * ss, joint='curve')
    m = m.resize((w, h), Image.LANCZOS)
    return glowify(colorize(m, NEON), 9, GREEN, 1.1)

@functools.lru_cache(None)
def coin_small(size=44):
    def f(d, S):
        d.ellipse((0, 0, S - 1, S - 1), fill=255)
    c = _icon(size, f, (226, 222, 208))
    r = _icon(size, lambda d, S: d.ellipse((S * .12, S * .12, S * .88, S * .88), outline=255, width=int(S * .06)), (170, 166, 150))
    c.alpha_composite(r)
    t = tspr('$', 'mono', int(size * 0.62), GREEN); c.alpha_composite(t, ((size - t.width) // 2, (size - t.height) // 2))
    return shadowed(c, 6, 4, 0.5)

@functools.lru_cache(None)
def wallet_sprite():
    base = glass_panel(360, 250, 34)
    flap = shape(380, 280, lambda dd, s: dd.rounded_rectangle((200 * s, 70 * s, 370 * s, 170 * s), radius=24 * s, outline=255, width=5 * s), lerpc(GREEN, WHITE, .3))
    img = base.copy(); img.alpha_composite(flap, ((img.width - 380) // 2 + 6, (img.height - 280) // 2 + 6))
    dot = shape(30, 30, lambda dd, s: dd.ellipse((0, 0, 30 * s - 1, 30 * s - 1), fill=255), GREEN)
    img.alpha_composite(glowify(dot, 6, GREEN), (img.width // 2 + 90, img.height // 2 - 20))
    return img

def ant_path(s):
    x = -230 + 1150 * s
    y = 440 - 300 * s + 70 * math.sin(s * 2 * math.pi * 1.2)
    return x, y

def draw_ants(cv, t, t0, n=14, speed=0.12, spacing=0.07, path=ant_path, scale=0.8, coin=True):
    for i in range(n):
        s = (t - t0) * speed - i * spacing
        if s < 0 or s > 1: continue
        x, y = path(s); x2, y2 = path(min(1.0, s + 0.004))
        X, Y = scr(x, y); X2, Y2 = scr(x2, y2)
        ang = math.degrees(math.atan2(Y2 - Y, X2 - X))
        fr = int((t * 9 + i * 0.5)) % 2
        a = sst(0.0, 0.03, s)
        place(cv, ant_sprite(fr), x, y + 2.5 * math.sin(t * 18 + i), s=scale, rot=ang, a=a)
        if coin:
            th = math.radians(ang); nx, ny = math.sin(th), -math.cos(th)
            cx, cy = x + math.cos(th) * 18 * scale + nx * 36 * scale, y + math.sin(th) * 18 * scale + ny * 36 * scale
            place(cv, coin_small(), cx, cy, s=scale * 1.05, a=a)

# ---------------- títulos grandes palabra por palabra
def big_words(cv, t, lines, size, y0, lh, colfn, glow_all=False, kind='black'):
    for li, line in enumerate(lines):
        f = font(kind, size)
        full = ' '.join(w for w, _ in line); tot = f.getlength(full); x = -tot / 2
        for w_, ts in line:
            wl = f.getlength(w_)
            u = seg(t, ts, ts + 0.22)
            if u > 0:
                col = colfn(w_)
                sp = tspr(w_, kind, size, col)
                fl = math.exp(-max(0, t - ts) / 0.4)
                gcol = RED if col == RED else GREEN
                g = glowify(sp, 18, gcol, (0.55 if (col != OFF or glow_all) else 0) + 0.6 * fl) if (col != OFF or glow_all or fl > 0.05) else sp
                yy = y0 + li * lh
                place(cv, shadowed(g, 18, 10, 0.6) if col == OFF else g, x + wl / 2, yy + 26 * (1 - eo(u)), s=lerp(1.25, 1.0, eob(u)), a=eo(u))
            x += wl + f.getlength(' ')

# ================================================================== ESCENA 1: gancho (0 - 4.55)
F0, F1 = 1.02, 1.45
def s1_time(t):
    if t < F0: return t
    if t < F1: return F0 + 0.06 * (t - F0)
    return F0 + 0.06 * (F1 - F0) + (t - F1)

HOOK = [[('HAY', 0.0), ('UN', 0.20), ('LADRÓN', 0.34)], [('EN', 0.76), ('TU', 0.90), ('CUENTA', 1.02)]]
def scene1(cv, t):
    tt = s1_time(t)
    setcam(t, 0, kf(t, [(0, 60), (4.5, -20)]), kf(t, [(0, 1.0), (1.0, 1.06), (1.6, 1.0), (4.5, 1.1)]), hh=1.0 if not (F0 <= t < F1) else 0.2)
    draw_bg(cv, 'dark')
    draw_particles(cv, tt, True, False)
    # tarjeta de cristal
    cy = 300
    ca = sst(0.0, 0.5, t)
    place(cv, soft_ellipse(760, 90, 40, (0, 0, 0), 1.0), 0, cy + 330, a=0.5 * ca)
    place(cv, bank_card(), 0, cy, s=lerp(0.9, 1.0, eo(seg(t, 0, 0.8))), a=ca)
    # puerta en la tarjeta
    op = sst(2.40, 2.80, t) * (1 - sst(3.75, 4.05, t))
    if op > 0.01:
        dw = 170 * op; X0, Y0 = scr(-dw / 2, cy - 150); X1, Y1 = scr(dw / 2, cy + 150)
        rect_screen(cv, X0, Y0, X1, Y1, (210, 255, 225), a=0.85, glow=30, gs=1.2, radius=10)
    # ladrón
    tx = kf(tt, [(0.0, -820), (1.0, -380), (2.0, -240), (2.85, 0)])
    sc = kf(tt, [(0.0, 1.05), (2.4, 1.0), (3.55, 0.12)])
    ta = 1 - sst(3.2, 3.6, tt)
    bob = 10 * abs(math.sin(tt * 5.5)) if tt < 2.8 else 0
    if ta > 0.01:
        place(cv, soft_ellipse(300, 50, 20, (0, 0, 0), 1.0), tx + 20, cy + 300 * sc + 120 * (1 - sc), s=sc, a=0.6 * ta)
        place(cv, thief_sprite(), tx, cy + 10 - bob - 30 * (1 - sc), s=sc * 0.95, a=ta)
        place(cv, thief_eyes(), tx, cy + 10 - bob - 30 * (1 - sc), s=sc * 0.95, a=ta * (0.7 + 0.3 * math.sin(tt * 9)))
    # alerta roja en la tarjeta
    al = sst(3.7, 3.9, t)
    if al > 0:
        pulse = 0.6 + 0.4 * math.sin(t * 10)
        bd = shape(64, 64, lambda dd, s: dd.ellipse((0, 0, 64 * s - 1, 64 * s - 1), fill=255), RED)
        bd.alpha_composite(tspr('!', 'black', 44, WHITE), (24, 6))
        place(cv, glowify(bd, 14, RED, 1.0), 380, cy - 240, s=eob(seg(t, 3.7, 3.95)), a=al * pulse + 0.3 * al)
    # título palabra por palabra
    ta2 = 1 - sst(1.55, 1.85, t)
    if ta2 > 0:
        tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        big_words(tmp, t, HOOK, 104, -470, 130, lambda w_: RED if w_ == 'LADRÓN' else OFF)
        if ta2 < 0.999: tmp = alpha_mul(tmp, ta2)
        cv.alpha_composite(tmp)
    draw_particles(cv, tt, True, True)
    fr = F0 <= t < F1 + 0.15
    return dict(dark=True, beam=0.45, beamang=-62, beampos=0.4, vig=0.6, sat=0.55 if fr else 1.0)

# ================================================================== ESCENA 2: hormigas (4.55 - 13.85)
FLOAT_LOSS = [(11.50, '-$1', 0.30), (11.95, '-$4', 0.45), (12.35, '-$2', 0.55), (12.75, '-$9.99', 0.40), (13.15, '-$4', 0.62), (13.45, '-$1.50', 0.50)]
def scene2(cv, t):
    setcam(t, kf(t, [(4.55, 0), (6.3, 0), (8.1, 120), (8.55, 0)]),
           kf(t, [(4.55, -60), (6.3, -60), (8.1, 260), (8.55, -40), (11.4, -40), (13.85, 200)]),
           kf(t, [(4.55, 1.12), (5.6, 1.0), (6.3, 1.0), (8.1, 1.28), (8.55, 1.0), (11.4, 1.03), (13.85, 1.2)]), hh=1.0)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    # billetera
    wa = sst(4.6, 5.0, t)
    place(cv, soft_ellipse(380, 60, 26, (0, 0, 0), 1.0), -300, 640, a=0.6 * wa)
    place(cv, wallet_sprite(), -300, 520, s=lerp(0.85, 1.0, eo(seg(t, 4.6, 5.1))), rot=-6, a=wa)
    draw_ants(cv, t, 5.35)
    # íconos de cristal
    for k, (ts, ic, lab) in enumerate(((8.60, icon_coffee, 'CAFÉ'), (9.32, icon_soda, 'REFRESCO'), (10.22, icon_app, 'APP'))):
        u = seg(t, ts, ts + 0.3)
        if u <= 0: continue
        x = (k - 1) * 315; y = -120 + 14 * math.sin(t * 1.6 + k)
        sp = compose(glass_panel(250, 250, 125), [(icon_coffee(150) if ic is icon_coffee else ic(150), 0, 0)])
        place(cv, sp, x, y, s=lerp(0.4, 1.0, eob(u)), a=eo(u))
        place(cv, tspr(lab, 'black', 44, OFF, 2), x, y + 190, a=eo(seg(t, ts + 0.1, ts + 0.35)))
    # pérdidas que no duelen
    for ts, txt, s in FLOAT_LOSS:
        u = seg(t, ts, ts + 1.4)
        if 0 < u < 1:
            x, y = ant_path(s)
            place(cv, glowify(tspr(txt, 'mono', 56, RED), 12, RED, 0.9), x, y - 40 - 120 * eo(u), a=sst(0, 0.15, u) * (1 - sst(0.65, 1.0, u)))
    # título GASTOS HORMIGA
    ta = 1 - sst(6.15, 6.45, t)
    if ta > 0:
        tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        place(tmp, tspr('SE LLAMAN', 'mono', 46, (180, 184, 178), 10), 0, -640, a=sst(4.66, 4.9, t))
        big_words(tmp, t, [[('GASTOS', 5.12)], [('HORMIGA', 5.64)]], 150, -490, 165, lambda w_: GREEN, glow_all=True)
        cv.alpha_composite(alpha_mul(tmp, ta) if ta < 0.999 else tmp)
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.35, beamang=-58, beampos=0.6, vig=0.55)

# ================================================================== ESCENA 3: café y suscripciones (13.85 - 21.85)
@functools.lru_cache(None)
def coffee_card():
    return compose(glass_panel(900, 520, 44), [(icon_coffee(120, NEON), -330, -160), (tspr('CAFÉ DIARIO', 'xb', 44, OFF, 4), -60, -160)])

SUBS_CARDS = [(icon_play, 'SUSCRIPCIÓN · VIDEO'), (icon_note, 'SUSCRIPCIÓN · MÚSICA'), (icon_cloud, 'SUSCRIPCIÓN · NUBE')]
@functools.lru_cache(None)
def sub_card(k):
    ic, lab = SUBS_CARDS[k]
    return compose(glass_panel(860, 210, 36), [(ic(96), -340, 0), (tspr(lab, 'bold', 34, (200, 204, 198), 2), -60, -40)])

def scene3(cv, t):
    setcam(t, 0, kf(t, [(13.85, 0), (17.9, 0), (18.4, 40)]), kf(t, [(13.85, 1.08), (14.6, 1.0), (17.9, 1.06), (18.4, 1.0), (21.85, 1.06)]), hh=1.0)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    mv = eio(seg(t, 17.94, 18.5))
    cy = lerp(0, -330, mv); cs = lerp(1.0, 0.5, mv)
    ca = sst(13.9, 14.4, t)
    place(cv, soft_ellipse(820, 90, 40, (0, 0, 0), 1.0), 0, cy + 320 * cs, s=cs, a=0.5 * ca)
    place(cv, coffee_card(), 0, cy, s=cs * lerp(0.9, 1.0, eo(seg(t, 13.9, 14.5))), a=ca)
    # "$4 × 365 DÍAS"
    parts = [('$4', 15.08, NEON), ('× 365', 15.76, OFF), ('DÍAS', 16.12, OFF)]
    sizes = [124, 124, 64]; gap = 34
    wds = [font('mono', sz).getlength(tx) for (tx, _, _), sz in zip(parts, sizes)]
    xx = -(sum(wds) + gap * 2) / 2; cxs = []
    for wd in wds: cxs.append(xx + wd / 2); xx += wd + gap
    for (txt, ts, col), dx in zip(parts, cxs):
        u = seg(t, ts, ts + 0.22)
        if u > 0:
            sz = 124 if txt != 'DÍAS' else 64
            sp = tspr(txt, 'mono', sz, col)
            if col == NEON: sp = glowify(sp, 16, GREEN, 0.8)
            place(cv, sp, dx * cs, cy + (40 if txt != 'DÍAS' else 64) * cs, s=cs * lerp(1.3, 1.0, eob(u)), a=eo(u))
    if t < 17.94:
        place(cv, tspr('UN CAFÉ CADA MAÑANA', 'monom', 30, GRAY, 6), 0, cy + 190, a=sst(15.76, 16.1, t))
    # tarjetas de suscripción
    for k, ts in enumerate((18.48, 18.82, 19.20)):
        u = seg(t, ts, ts + 0.35)
        if u <= 0: continue
        y = -50 + k * 245
        x = lerp(900, 0, eo(u))
        place(cv, soft_ellipse(760, 60, 30, (0, 0, 0), 1.0), x, y + 125, a=0.45 * eo(u))
        place(cv, sub_card(k), x, y, a=eo(u))
        pu = seg(t, 19.62 + k * 0.08, 19.9 + k * 0.08)
        if pu > 0:
            place(cv, glowify(tspr('$12/MES', 'mono', 58, NEON), 12, GREEN, 0.7), x - 20, y + 40, s=lerp(1.3, 1.0, eob(pu)), a=eo(pu))
        su = seg(t, 20.82 + k * 0.2, 20.98 + k * 0.2)
        if su > 0:
            st = glowify(stamp_sprite('OLVIDADA', RED, 40, -10), 12, RED, 0.7)
            place(cv, st, x + 270, y + 42, s=lerp(2.2, 1.0, eo(su)), a=eo(su))
    if t > 18.4:
        place(cv, tspr('EJEMPLO ILUSTRATIVO', 'monom', 24, GRAY, 6), 0, 700, a=0.8 * sst(18.4, 18.8, t))
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.35, beamang=-64, beampos=0.45, vig=0.55)

# ================================================================== ESCENA 4: contadores (21.85 - 32.25)
@functools.lru_cache(None)
def row_card(k):
    ic, lab = ((icon_coffee, 'CAFÉ'), (icon_play, 'SUSCRIPCIONES'))[k]
    return compose(glass_panel(900, 210, 36), [(ic(96, NEON), -350, 0), (tspr(lab, 'black', 44, OFF, 1), -130 if k == 0 else -60, -45),
                                                (tspr('$4 × 365' if k == 0 else '3 × $12 × 12', 'monom', 28, GRAY, 2), -130 if k == 0 else -60, 30)])

@functools.lru_cache(None)
def total_card():
    return compose(glass_panel(900, 330, 40, accent=RED, glow=22), [(tspr('TOTAL EN UN AÑO', 'black', 40, (255, 210, 205), 3), 0, -110)])

def counter(t, a, b, v):
    return int(round(v * eo(seg(t, a, b))))

def scene4(cv, t):
    setcam(t, 0, kf(t, [(21.85, -40), (28.2, 20), (29.9, 140)]), kf(t, [(21.85, 1.08), (22.5, 1.0), (28.2, 1.03), (29.2, 1.08), (32.25, 1.14)]), hh=1.0)
    draw_bg(cv, 'dark')
    ra = sst(28.2, 28.9, t)
    if ra > 0: draw_bg(cv, 'red', a=ra)
    draw_particles(cv, t, True, False, col=lerpc((200, 230, 210), (255, 170, 160), ra))
    place(cv, tspr('EN UN AÑO', 'mono', 50, (180, 184, 178), 12), 0, -400, a=sst(22.0, 22.4, t) * (1 - sst(27.7, 28.1, t)))
    for k, (ts, a, b, v, y) in enumerate(((22.98, 23.72, 24.96, 1460, -220), (26.0, 26.12, 26.95, 432, 30))):
        u = seg(t, ts, ts + 0.35)
        if u <= 0: continue
        x = lerp(-900, 0, eo(u))
        place(cv, row_card(k), x, y, a=eo(u))
        val = counter(t, a, b, v)
        done = t >= b
        sp = tspr(f'${val:,}', 'mono', 80, OFF)
        if done: sp = glowify(sp, 10, (200, 255, 220), 0.4 * math.exp(-(t - b) / 0.5))
        place(cv, sp, x + 440 - sp.width / 2 - 40, y, a=eo(u))
    # línea divisoria
    du = eo(seg(t, 27.9, 28.3))
    if du > 0:
        X0, Y0 = scr(-420, 180); X1, Y1 = scr(-420 + 840 * du, 180)
        rect_screen(cv, X0, Y0 - 2, X1, Y1 + 2, (120, 124, 120), a=0.9)
    # total rojo
    tu = seg(t, 28.2, 28.5)
    if tu > 0:
        place(cv, total_card(), 0, 390, s=lerp(0.85, 1.0, eob(tu)), a=eo(tu))
        val = counter(t, 28.28, 29.18, 1892)
        sp = tspr(f'${val:,}', 'mono', 150, RED)
        fl = math.exp(-max(0, t - 29.18) / 0.5) if t >= 29.18 else 0
        sp = glowify(sp, 22, RED, 0.75 + 0.6 * fl)
        place(cv, sp, 0, 430, s=1 + 0.08 * fl, a=eo(tu))
    # flecha roja bajando
    au = eo(seg(t, 29.9, 30.9))
    if au > 0:
        x0, y0 = 0, 590; y1 = lerp(590, 800, au)
        P0 = scr(x0, y0); P1 = scr(x0, y1)
        poly_aa(cv, [P0, P1], 22, RED, glow=16, glow_strength=1.2)
        if au > 0.05:
            X, Y = P1; hs = 60 * CAM.z
            poly_aa(cv, [(X - hs, Y - hs * 0.9), (X, Y + 6), (X + hs, Y - hs * 0.9)], 22, RED, glow=16, glow_strength=1.2)
    # monedas que se van
    for k in range(9):
        ts = 30.0 + k * 0.22
        u = seg(t, ts, ts + 1.1)
        if 0 < u < 1:
            x = (-1) ** k * (110 + 40 * (k % 3))
            place(cv, coin_small(56), x, 600 + 380 * ei(u), rot=200 * u * (-1) ** k, a=sst(0, 0.1, u) * (1 - sst(0.7, 1, u)))
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.3, beamang=-60, beampos=0.5, vig=0.6, beamcol=lerpc((200, 255, 220), (255, 190, 180), ra))

# ================================================================== ESCENA 5: el consejo (32.25 - 42.0)
ROWS = [('CAFÉ', 4.00), ('APP DE FOTOS', 2.99), ('SUPERMERCADO', 86.40), ('REFRESCO', 1.50),
        ('APP DE JUEGOS', 4.99), ('GASOLINA', 45.00), ('SNACK', 3.25), ('APP DE EDICIÓN', 7.99)]
MARK_T = {0: 34.40, 1: 34.66, 3: 35.00, 4: 35.30, 6: 35.62, 7: 35.96}
CANCEL_T = {1: 37.10, 4: 37.36, 7: 37.62}
RH = 98; RY0 = -250
@functools.lru_cache(None)
def statement_base():
    pn = glass_panel(880, 1060, 44)
    items = [(tspr('ESTADO DE CUENTA', 'black', 50, OFF, 2), -130, -450), (tspr('MES ACTUAL', 'monom', 26, GRAY, 6), 280, -446)]
    for k, (name, amt) in enumerate(ROWS):
        y = RY0 + k * RH
        n = tspr(name, 'monob', 34, (225, 228, 222)); a = tspr(f'${amt:,.2f}', 'mono', 36, OFF)
        items.append((n, -300 + n.width / 2, y)); items.append((a, 370 - a.width / 2, y))
    img = compose(pn, items)
    d = ImageDraw.Draw(img)
    for k in range(len(ROWS) + 1):
        y = img.height / 2 + RY0 + k * RH - RH / 2
        d.line((img.width / 2 - 400, y, img.width / 2 + 400, y), fill=(90, 96, 92, 120), width=2)
    return img

def scene5(cv, t):
    mv = eio(seg(t, 38.48, 39.1))
    setcam(t, 0, kf(t, [(32.25, 120), (33.2, 60), (36.3, 40), (38.48, 0)]),
           kf(t, [(32.25, 1.1), (33.2, 1.0), (36.4, 1.06), (38.48, 1.0), (42.0, 1.05)]), hh=1.0)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    px = lerp(0, -120, mv); ps = lerp(1.0, 0.72, mv); py = lerp(120, 140, mv)
    u = seg(t, 32.3, 33.0)
    oy = 600 * (1 - eo(u))
    place(cv, soft_ellipse(820, 90, 40, (0, 0, 0), 1.0), px, py + oy + 560 * ps, s=ps, a=0.5 * eo(u))
    place(cv, statement_base(), px, py + oy, s=ps, a=eo(u))
    for k in range(len(ROWS)):
        ry = py + oy + (RY0 + k * RH) * ps
        if k in MARK_T:
            mu = seg(t, MARK_T[k], MARK_T[k] + 0.18)
            if mu > 0:
                X0, Y0 = scr(px - 425 * ps, ry - 44 * ps); X1, Y1 = scr(px - (425 - 850 * eo(mu)) * ps, ry + 44 * ps)
                rect_screen(cv, X0, Y0, X1, Y1, GREEN, a=0.22, glow=8, gs=0.5, radius=10)
                place(cv, icon_check(52), px - 360 * ps, ry, s=ps * lerp(1.6, 1.0, eob(mu)), a=eo(mu))
        if k in CANCEL_T:
            cu = eo(seg(t, CANCEL_T[k], CANCEL_T[k] + 0.25))
            if cu > 0:
                P0 = scr(px - 310 * ps, ry); P1 = scr(px + (-310 + 700 * cu) * ps, ry)
                poly_aa(cv, [P0, P1], 7 * ps * CAM.z, RED, glow=8, glow_strength=1.0)
                if cu > 0.9:
                    place(cv, tag_sprite('CANCELADA', RED, WHITE, 22, 'mono'), px + 90 * ps, ry - 30 * ps, s=ps, rot=-4, a=sst(0.9, 1.0, cu))
    # etiqueta "menor de $10"
    tu = seg(t, 35.96, 36.2)
    if tu > 0:
        tg = glowify(tag_sprite('MENOR DE $10', GREEN, (10, 25, 16), 40, 'mono'), 12, GREEN, 0.6)
        place(cv, tg, lerp(0, 0, mv) + px * 0, -440 + 0 * mv, s=lerp(1.3, 1.0, eob(tu)), a=eo(tu) * (1 - sst(38.3, 38.6, t)))
    # flecha verde subiendo
    au = eo(seg(t, 38.6, 39.5))
    if au > 0:
        x0 = 340; ya = 520; yb = lerp(520, -200, au)
        P0 = scr(x0, ya); P1 = scr(x0, yb)
        poly_aa(cv, [P0, P1], 24, NEON, glow=18, glow_strength=1.3)
        X, Y = P1; hs = 62 * CAM.z
        poly_aa(cv, [(X - hs, Y + hs * 0.9), (X, Y - 6), (X + hs, Y + hs * 0.9)], 24, NEON, glow=18, glow_strength=1.3)
    du = seg(t, 39.46, 39.7)
    if du > 0:
        place(cv, glowify(tspr('TÚ', 'black', 92, NEON), 16, GREEN, 0.8), 340, -400, s=lerp(1.3, 1.0, eob(du)), a=eo(du))
        place(cv, tspr('DECIDES', 'black', 58, OFF, 2), 340, -315, a=eo(seg(t, 39.6, 39.85)))
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.35 + 0.2 * mv, beamang=-66, beampos=0.6, vig=0.55)

# ================================================================== ESCENA 6: pregunta (42.0 - 44.55)
QUESTION = [[('¿CUÁL', 42.16), ('ES', 42.32)], [('TU', 42.44), ('GASTO', 42.52)], [('HORMIGA?', 42.80)]]
def q_path(s):
    return -700 + 1400 * s, 560 + 20 * math.sin(s * 9)

def scene6(cv, t):
    setcam(t, 0, -40, kf(t, [(42.0, 1.15), (42.6, 1.0), (44.55, 1.07)]), hh=1.0)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    big_words(cv, t, QUESTION, 140, -330, 160, lambda w_: GREEN if w_.startswith('HORMIGA') else OFF)
    u = seg(t, 43.36, 43.6)
    if u > 0:
        tg = tag_sprite('TE LEO EN LOS COMENTARIOS', GREEN, (8, 22, 14), 40, 'black')
        place(cv, shadowed(tg, 20, 14, 0.5), 0, 210, s=lerp(1.3, 1.0, eob(u)), a=eo(u))
        ci = shape(110, 100, lambda dd, s: (dd.rounded_rectangle((0, 0, 110 * s - 1, 76 * s), radius=24 * s, fill=255), dd.polygon([(24 * s, 70 * s), (24 * s, 100 * s - 1), (54 * s, 70 * s)], fill=255)), OFF)
        place(cv, ci, -tg.width / 2 + 10, 130, s=eob(seg(t, 43.5, 43.8)), rot=-10)
    draw_ants(cv, t, 41.9, n=9, speed=0.16, spacing=0.09, path=q_path, scale=0.7)
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.4, beamang=-60, beampos=0.5, vig=0.55)

# ================================================================== ESCENA 7: cierre (44.55 - fin)
FINAL_LINES = [[('PORQUE', 46.34), ('EL', 46.48), ('DINERO', 46.64)], [('QUE', 46.86), ('NO', 47.06), ('ENTIENDES...', 47.16)],
               [('TERMINA', 47.76)], [('CONTROLÁNDOTE', 48.32)], [('A', 49.06), ('TI.', 49.16)]]
def scene7(cv, t):
    setcam(t, 0, 0, lerp(1.0, 1.08, eio(seg(t, 44.55, DUR))), hh=0.8)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    mv = eio(seg(t, 46.0, 46.5))
    la = sst(44.6, 45.0, t)
    ly = lerp(-150, -640, mv); ls = lerp(1.0, 0.5, mv)
    place(cv, tspr('SÍGUEME EN', 'mono', 40, (170, 172, 168), 8), 0, ly - 330 * ls, s=ls, a=sst(44.68, 44.9, t) * (1 - mv))
    place(cv, glowify(logo_icon(True, 320), 20, GREEN, 0.25), 0, ly - 90 * ls, s=ls * lerp(0.9, 1.0, eo(seg(t, 44.6, 45.2))), a=la)
    dn = tspr('DINERO', 'black', 150, OFF, 4); sf = tspr('SIN FILTRO', 'bold', 52, OFF, 26)
    place(cv, dn, 0, ly + 170 * ls, s=ls, a=sst(45.26, 45.5, t))
    place(cv, sf, 0, ly + 280 * ls, s=ls, a=sst(45.6, 45.85, t))
    y0 = -230; lh = 112
    for li, line in enumerate(FINAL_LINES):
        kind = 'black'; size = 84
        col = OFF if li < 3 else GREEN
        f = font(kind, size); tot = f.getlength(' '.join(w for w, _ in line)); x = -tot / 2
        for w_, ts in line:
            wl = f.getlength(w_)
            u = seg(t, ts, ts + 0.2)
            if u > 0:
                sp = tspr(w_, kind, size, col)
                fl = math.exp(-max(0, t - ts) / 0.45)
                g = glowify(sp, 18, GREEN, 0.35 + 0.65 * fl) if (li >= 3 or fl > 0.05) else sp
                if u < 1:
                    place(cv, blurred(sp, 8 * (1 - u)), x + wl / 2, y0 + li * lh + 30 * (1 - eo(u)), a=eo(u) * 0.8)
                place(cv, g, x + wl / 2, y0 + li * lh + 30 * (1 - eo(u)), a=eo(u))
            x += wl + f.getlength(' ')
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.3, beamang=-70, beampos=0.5, vig=0.6)

SCENES = [(0.0, scene1), (4.55, scene2), (13.85, scene3), (21.85, scene4), (32.25, scene5), (42.0, scene6), (44.55, scene7)]
LAST_SCENE = len(SCENES) - 1
XFADES = {44.55: 0.40}
def scene_at(t):
    idx = 0
    for i, (st, fn) in enumerate(SCENES):
        if t >= st: idx = i
    return idx

# transiciones / golpes
WHIPS = [(4.55, (-1, 0)), (13.85, (1, 0)), (21.85, (0, -1)), (32.25, (-1, 0))]
IMPACTS = [(1.02, 1.0), (20.82, 0.35), (21.02, 0.3), (21.22, 0.3), (29.18, 1.0), (42.80, 0.35)]
LEAKS_T = [4.55, 13.85, 32.25, 38.6, 44.55]
FLASHES_T = [(1.02, 0.55), (29.18, 0.5), (42.0, 0.25)]
ZOOMS_T = [(42.0, 1.0)]
FADE0 = 49.36

# ------------------------------------------------------------------ subtítulos palabra por palabra
# (índice de la primera palabra en words.json, texto). None = oculto (el texto grande ya lo muestra)
SUBS = [(0, None), (6, 'y tú lo *dejas entrar*'), (11, 'todos los días.'),
        (14, None), (18, 'compras tan pequeñas'), (21, 'que ni las sientes.'),
        (25, 'Un *café,* un *refresco,*'), (29, 'una *app* que ya ni usas.'),
        (35, 'Por eso no duelen...'), (39, 'y por eso ^funcionan.^'),
        (43, 'Mira.'), (44, 'Un café de *4 dólares*'), (49, 'cada mañana.'), (51, 'Parece nada, ¿verdad?'),
        (54, 'Ahora súmale *3 suscripciones*'), (58, 'de *12 dólares* al mes'), (63, 'que ^olvidaste cancelar.^'),
        (66, 'En un año, ese café'), (71, 'te cuesta ^1,460 dólares,^'), (75, 'las suscripciones, ^432.^'),
        (78, 'Casi ^1,900 dólares...^'), (81, 'que se fueron'), (84, 'sin que te dieras cuenta.'),
        (89, 'Hoy mismo,'), (91, 'abre tu *estado de cuenta*'), (96, 'y *marca* todo'), (99, 'lo que sea'), (102, 'menor de *10 dólares.*'),
        (106, 'Lo que no uses,'), (110, '*cancélalo.*'), (111, 'Lo demás, *decídelo tú,*'), (115, 'pero sabiendo'),
        (117, '*cuánto te cuesta* de verdad.'), (122, None)]
WORDS = json.load(open(os.path.join(ASSETS, 'words.json')))

def _sub_words(i):
    txt = SUBS[i][1]
    out = []
    for s, m in parse_markup(txt.upper()):
        for wd in s.split(' '):
            if wd: out.append((wd, m))
    return out

def parse_markup(txt):
    out = []; mode = None; buf = ''
    for ch_ in txt:
        if ch_ in '*^':
            if buf: out.append((buf, mode)); buf = ''
            mode = None if mode == ch_ else ch_
        else: buf += ch_
    if buf: out.append((buf, mode))
    return out

SUB_INFO = []
for _i, (_si, _txt) in enumerate(SUBS):
    if _txt is None: SUB_INFO.append(None); continue
    _nx = SUBS[_i + 1][0] if _i + 1 < len(SUBS) else len(WORDS)
    _ws = _sub_words(_i)
    assert len(_ws) == _nx - _si, (_txt, [w[2] for w in WORDS[_si:_nx]])
    _times = [WORDS[k][0] for k in range(_si, _nx)]
    _end = WORDS[_nx - 1][1] + 0.35
    if _nx < len(WORDS): _end = min(_end, WORDS[_nx][0])
    SUB_INFO.append((_ws, _times, _times[0], _end))

SUB_SIZE = 80
@functools.lru_cache(None)
def word_sprite(wd, m, dark):
    base = OFF if dark else INK
    col = {None: base, '*': GREEN, '^': RED}[m]
    o = padimg(rich_line([(wd, col)], 'black', SUB_SIZE), 30); a = o.getchannel('A')
    sh = blur_L(a, 12).point([int(v * 0.9) for v in range(256)]); sh2 = Image.new('L', o.size, 0); sh2.paste(sh, (0, 6))
    res = Image.alpha_composite(colorize(sh2, (0, 0, 0)), o)
    if m == '^': res = Image.alpha_composite(colorize(blur_L(a, 10).point([int(v * .45) for v in range(256)]), RED), res)
    if m == '*': res = Image.alpha_composite(colorize(blur_L(a, 10).point([int(v * .35) for v in range(256)]), GREEN), res)
    return res

@functools.lru_cache(None)
def sub_layout(i):
    ws = SUB_INFO[i][0]; f = font('black', SUB_SIZE); maxw = 960; sp = f.getlength(' ')
    lines = [[]]; cur = 0
    for k, (wd, m) in enumerate(ws):
        wl = f.getlength(wd)
        if lines[-1] and cur + sp + wl > maxw: lines.append([]); cur = 0
        lines[-1].append((k, wd, m, wl)); cur += (sp if cur else 0) + wl
    pos = []; lh = 96; n = len(lines)
    for li, ln in enumerate(lines):
        tot = sum(e[3] for e in ln) + sp * (len(ln) - 1); x = W / 2 - tot / 2
        for k, wd, m, wl in ln:
            pos.append((k, x + wl / 2, 330 + (li - (n - 1) / 2) * lh)); x += wl + sp
    return sorted(pos)

def draw_subs(cv, t, dark):
    for i, inf in enumerate(SUB_INFO):
        if inf is None: continue
        ws, times, st, en = inf
        if not (st - 0.02 <= t < en): continue
        fade = 1 - seg(t, en - 0.08, en)
        for k, x, y in sub_layout(i):
            u = seg(t, times[k] - 0.03, times[k] + 0.12)
            if u <= 0: continue
            wd, m = ws[k]
            place(cv, word_sprite(wd, m, dark), x, y + 12 * (1 - eo(u)), s=lerp(0.8, 1.0, eob(u)), screen=True, a=eo(u) * fade)


# ------------------------------------------------------------------ post-producción
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_rr = np.sqrt(((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.62)) ** 2)
VIG = np.clip(_rr, 0, 1.6) ** 2.4
VIG = VIG[..., None].astype(np.float32)
del _xx, _yy, _rr
_qy, _qx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); _qx *= 4; _qy *= 4

def beam_layer(t, ang, pos, strength, col):
    th = math.radians(ang + 6 * math.sin(t * 0.25))
    nx, ny = math.cos(th), math.sin(th)
    px = W * (pos + 0.08 * math.sin(t * 0.21)); py = -200
    dist = (_qx - px) * ny - (_qy - py) * nx
    along = (_qx - px) * nx + (_qy - py) * ny
    I = np.exp(-(dist / 170.0) ** 2) * 0.6 + np.exp(-(dist / 420.0) ** 2) * 0.4
    I *= np.clip(1 - along / 2600, 0, 1) * (0.85 + 0.15 * math.sin(t * 1.3))
    img = Image.fromarray(np.clip(I * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return (np.asarray(img).astype(np.float32) / 255.0)[..., None] * strength * np.array(col, np.float32)[None, None, :] / 255.0

LEAKS = LEAKS_T
def leak_layer(t):
    best = None
    for t0 in LEAKS:
        if t0 - 0.25 <= t < t0 + 0.9: best = t0
    if best is None: return None
    u = (t - (best - 0.25)) / 1.15
    k = math.sin(cl(u) * math.pi) ** 1.5
    cx = W * (0.15 + 0.7 * u); cy = H * (0.3 + 0.2 * math.sin(best))
    d1 = np.sqrt((_qx - cx) ** 2 + (_qy - cy) ** 2 * 0.5)
    d2 = np.sqrt((_qx - (W - cx)) ** 2 + (_qy - (H - cy)) ** 2 * 0.4)
    I1 = np.exp(-(d1 / 520) ** 2); I2 = np.exp(-(d2 / 380) ** 2) * 0.6
    rgb = np.dstack([I1 * 80 + I2 * 140, I1 * 230 + I2 * 200, I1 * 130 + I2 * 90]) * k * 0.85
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(img).astype(np.float32)

FLASHES = FLASHES_T
def flash_amt(t):
    v = 0.0
    for t0, p in FLASHES:
        if t0 <= t < t0 + 0.4: v = max(v, p * math.exp(-(t - t0) / 0.06))
    return v

def contrast_amt(t):
    v = 0.0
    for t0, p in IMPACTS:
        if t >= t0: v = max(v, 0.28 * p * math.exp(-(t - t0) / 0.6))
    return v

ZOOMS = ZOOMS_T
def zoomblur_amt(t):
    v = 0.0
    for t0, p in ZOOMS:
        if t0 - 0.25 <= t < t0 + 0.25: v = max(v, p * (1 - abs(t - t0) / 0.25))
    return v

def whip_blur(t):
    dt = 1 / FPS * 0.5
    a = whip_off(t - dt / 2); b = whip_off(t + dt / 2)
    return b[0] - a[0], b[1] - a[1]

GRAIN = None
def grain(i):
    global GRAIN
    if GRAIN is None:
        rng = np.random.default_rng(1234); GRAIN = []
        for k in range(8):
            n = rng.normal(0, 1, (H, W)).astype(np.float32)
            img = Image.fromarray(np.clip(n * 40 + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
            GRAIN.append(((np.asarray(img).astype(np.float32) - 128) / 40.0 * 1.6)[..., None])
    return GRAIN[i % 8]

def postfx(cv, t, info, i):
    arr = np.asarray(cv.convert('RGB')).astype(np.float32)
    if info.get('sat', 1.0) < 0.999:
        l = arr.mean(-1, keepdims=True); arr = l + (arr - l) * info['sat']
    if info.get('beam', 0) > 0:
        arr += beam_layer(t, info.get('beamang', -60), info.get('beampos', 0.5), info['beam'] * (60 if info['dark'] else 26), info.get('beamcol', (200, 255, 220) if info['dark'] else (255, 250, 235)))
    c = contrast_amt(t)
    if c > 0.005: arr = (arr - 118) * (1 + c) + 118
    lk = leak_layer(t)
    if lk is not None: arr = 255 - (255 - arr) * (255 - lk) / 255.0
    arr *= (1 - info.get('vig', 0.4) * VIG)
    # desenfoque de movimiento (barridos)
    dx, dy = whip_blur(t)
    mag = math.hypot(dx, dy)
    if mag > 6:
        n = 9; acc = np.zeros_like(arr)
        for k in range(n):
            f = (k / (n - 1) - 0.5)
            acc += np.roll(arr, (int(f * dy * 1.2), int(f * dx * 1.2)), axis=(0, 1))
        arr = acc / n
    zb = zoomblur_amt(t)
    if zb > 0.02:
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); acc = arr.copy(); n = 6
        for k in range(1, n):
            s = 1 + 0.035 * zb * k
            cw, chh = int(W / s), int(H / s)
            acc += np.asarray(im.crop(((W - cw) // 2, (H - chh) // 2, (W - cw) // 2 + cw, (H - chh) // 2 + chh)).resize((W, H), Image.BILINEAR)).astype(np.float32)
        arr = acc / n
    return arr

def finish(arr, t, i, dark, scene_idx):
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
    # UI: subtítulos, progreso, logo
    if scene_idx != LAST_SCENE:
        draw_subs(img, t, dark)
    d = ImageDraw.Draw(img)
    p = t / DUR
    d.rectangle((0, 0, W, 9), fill=(255, 255, 255, 40) if dark else (0, 0, 0, 22))
    rect_screen(img, 0, 0, W * p, 9, GREEN, glow=6, gs=0.8)
    if scene_idx != LAST_SCENE or t < 44.80:
        la = 1.0 if scene_idx != LAST_SCENE else 1 - seg(t, 44.55, 44.80)
        lg = logo_badge(dark)
        place(img, lg, 44 + lg.width / 2, 1800, screen=True, a=0.92 * la)
    arr = np.asarray(img.convert('RGB')).astype(np.float32)
    fl = flash_amt(t)
    if fl > 0: arr = arr * (1 - fl) + 255 * fl
    # fundido final a blanco hueso
    fo = sst(FADE0, DUR - 1 / FPS, t)
    if fo > 0: arr = arr * (1 - fo) + np.array(CIERRE_BG, np.float32) * fo
    arr += grain(i) * (5.0 if dark else 3.6) * (1 - fo)
    return np.clip(arr, 0, 255).astype(np.uint8)

@functools.lru_cache(None)
def logo_badge(dark):
    ic = logo_icon(dark, 84)
    t1 = tspr('DINERO', 'black', 30, OFF if dark else INK, 2); t2 = tspr('SIN FILTRO', 'bold', 17, OFF if dark else INK, 5)
    w = ic.width + 16 + max(t1.width, t2.width); h = max(ic.height, 80)
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); img.alpha_composite(ic, (0, (h - ic.height) // 2))
    img.alpha_composite(t1, (ic.width + 14, h // 2 - t1.height - 1)); img.alpha_composite(t2, (ic.width + 16, h // 2 + 6))
    return img

# ------------------------------------------------------------------ render
def render_scene(idx, t):
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    info = SCENES[idx][1](cv, t)
    return cv, info

def render_frame(i):
    t = i / FPS; T_GLOBAL[0] = t
    idx = scene_at(t)
    cv, info = render_scene(idx, t)
    arr = postfx(cv, t, info, i)
    st = SCENES[idx][0]
    if st in XFADES and t < st + XFADES[st] and idx > 0:
        u = eio((t - st) / XFADES[st])
        cv2, info2 = render_scene(idx - 1, t)
        arr2 = postfx(cv2, t, info2, i)
        arr = arr2 * (1 - u) + arr * u
        dark = info['dark'] if u > 0.5 else info2['dark']
    else:
        dark = info['dark']
    return finish(arr, t, i, dark, idx)

def worker(args):
    wid, a, b = args
    out = os.path.join(OUT, f'seg_{wid:02d}.mp4')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '10',
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(render_frame(i).tobytes())
        if (i - a) % 48 == 0: print(f'[w{wid}] {i - a}/{b - a}', flush=True)
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    nw = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    if len(sys.argv) > 4:
        for fr in sys.argv[4:]:
            fi = int(round(float(fr) * FPS)) if '.' in fr else int(fr)
            Image.fromarray(render_frame(fi)).save(os.path.join(OUT, f'test_{fi:05d}.png'))
            print('ok', fi)
        sys.exit(0)
    from multiprocessing import Pool
    nseg = nw * 3
    bounds = [(k, NF * k // nseg, NF * (k + 1) // nseg) for k in range(nseg)]
    with Pool(nw) as pool:
        outs = pool.map(worker, bounds, chunksize=1)
    with open(os.path.join(OUT, 'segs.txt'), 'w') as f:
        for o in outs: f.write(f"file '{o}'\n")
    print('DONE', NF)
