# -*- coding: utf-8 -*-
"""Dinero Sin Filtro - "¿Por qué el banco te da tarjeta de crédito tan fácil?"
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
AUDIO_DUR = 79.804082
NF = int(math.ceil(AUDIO_DUR * FPS))          # 1916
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
    im = np.asarray(Image.open(os.path.join(ASSETS, 'logo.png')).convert('RGB')).astype(np.float32)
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

CARD_W, CARD_H = 1000, 630
@functools.lru_cache(None)
def card_sprite(back=False):
    w, h = CARD_W, CARD_H
    g = grad_img(w, h, (34, 37, 35), (8, 9, 8), 30)
    rng = np.random.default_rng(3); g += rng.normal(0, 2.0, (h, w, 1))
    img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(img)
    if not back:
        # arco verde tipo logo
        arc = Image.new('L', (w * 2, h * 2), 0); ad = ImageDraw.Draw(arc)
        ad.ellipse((w * 2 - 900, -500, w * 2 + 700, 1100), outline=255, width=14)
        arc = arc.resize((w, h), Image.LANCZOS).point(lambda v: int(v * .55))
        img.alpha_composite(colorize(arc, GREEN))
        img.alpha_composite(tspr('BANCO', 'black', 54, (236, 234, 228), 6), (78, 62))
        dot = shape(40, 40, lambda dd, s: dd.ellipse((0, 0, 40 * s - 1, 40 * s - 1), fill=255), GREEN); img.alpha_composite(dot, (300, 66))
        img.alpha_composite(tspr('CRÉDITO', 'monob', 30, (150, 152, 148), 6), (w - 250, 74))
        # chip
        chip = Image.fromarray(grad_img(132, 100, (196, 196, 190), (110, 112, 108), 40).astype(np.uint8), 'RGB').convert('RGBA')
        chip.putalpha(rr_mask(132, 100, 18)); cd = ImageDraw.Draw(chip)
        for yy in (33, 66): cd.line((0, yy, 132, yy), fill=(90, 92, 88, 255), width=3)
        cd.line((66, 0, 66, 100), fill=(90, 92, 88, 255), width=3)
        img.alpha_composite(chip, (84, 220))
        cl_ = shape(70, 90, lambda dd, s: [dd.arc((-60 * s + i * 14 * s, 10 * s - i * 4 * s, 20 * s + i * 22 * s, 80 * s + i * 4 * s), -50, 50, fill=255, width=6 * s) for i in range(3)], (160, 162, 158))
        img.alpha_composite(cl_, (240, 225))
        img.alpha_composite(tspr('••••  ••••  ••••  2026', 'monob', 54, (226, 224, 218)), (80, 390))
        img.alpha_composite(tspr('TITULAR', 'monom', 22, (120, 122, 118), 4), (84, 500))
        img.alpha_composite(tspr('TU NOMBRE', 'monob', 34, (220, 218, 212), 3), (84, 530))
        img.alpha_composite(tspr('VENCE', 'monom', 22, (120, 122, 118), 4), (620, 500))
        img.alpha_composite(tspr('12/29', 'monob', 34, (220, 218, 212), 3), (620, 530))
    else:
        d.rectangle((0, 70, w, 190), fill=(4, 4, 4, 255))
        d.rectangle((70, 250, 640, 330), fill=(214, 212, 206, 255))
        img.alpha_composite(tspr('FIRMA AUTORIZADA', 'monom', 22, (110, 110, 106), 4), (84, 262))
        img.alpha_composite(tspr('CVV', 'monom', 22, (140, 140, 136), 4), (680, 262))
        img.alpha_composite(tspr('•••', 'monob', 40, (220, 218, 212)), (680, 292))
        img.alpha_composite(tspr('BANCO', 'black', 44, (90, 92, 90), 6), (78, 520))
    # borde
    bd = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(bd).rounded_rectangle((2, 2, w * 2 - 3, h * 2 - 3), radius=92, outline=255, width=5)
    img.alpha_composite(colorize(bd.resize((w, h), Image.LANCZOS).point(lambda v: int(v * .35)), (200, 200, 195)))
    img.putalpha(ImageChops.multiply(img.getchannel('A'), rr_mask(w, h, 46)))
    return img

_card_np = {}
def card_with_reflection(back, p):
    key = back
    if key not in _card_np:
        s = card_sprite(back); a = np.asarray(s).astype(np.float32)
        yy, xx = np.mgrid[0:CARD_H, 0:CARD_W].astype(np.float32)
        _card_np[key] = (a, (xx / CARD_W) * 0.8 + (yy / CARD_H) * 0.45)
    a, u = _card_np[key]
    band = np.exp(-((u - p) / 0.10) ** 2) * 0.38 + np.exp(-((u - p - 0.16) / 0.035) ** 2) * 0.22
    out = a.copy(); out[..., :3] = a[..., :3] + (255 - a[..., :3]) * band[..., None]
    return Image.fromarray(out.astype(np.uint8), 'RGBA')

@functools.lru_cache(None)
def soft_ellipse(w, h, r, color=(0, 0, 0), op=1.0):
    p = int(r * 2.2); m = Image.new('L', (w + 2 * p, h + 2 * p), 0)
    ImageDraw.Draw(m).ellipse((p, p, p + w, p + h), fill=int(255 * op))
    return colorize(blur_L(m, r), color)

@functools.lru_cache(None)
def soft_disc(rad, blur, color, op):
    return soft_ellipse(rad * 2, rad * 2, blur, color, op)

def draw_card(cv, x, y, scale, theta, d=1.0, tilt=0.0, refl=None, a=1.0, shadow=0.5, light=False):
    th = math.radians(theta); c = math.cos(th)
    back = c < 0
    sxf = max(abs(c), 0.015)
    if shadow > 0:
        sh = soft_ellipse(900, 110, 40, (0, 0, 0), 1.0)
        place(cv, sh, x, y + scale * 400, s=scale * (0.4 + 0.6 * sxf), sy=scale * 0.8, a=a * shadow, d=d)
    spr = card_with_reflection(back, refl) if refl is not None else card_sprite(back)
    place(cv, spr, x, y, s=scale * sxf, sy=scale, rot=tilt, shear=0.12 * math.sin(th) * (1 if not back else -1), a=a, d=d)

# ---- notificaciones / sobres / sellos
@functools.lru_cache(None)
def notif_sprite(title, msg, icon='$', w=700):
    h = 170; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    base = Image.new('RGBA', (w, h), (30, 33, 31, 255)); base.putalpha(rr_mask(w, h, 36)); img.alpha_composite(base)
    bd = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(bd).rounded_rectangle((1, 1, w * 2 - 2, h * 2 - 2), radius=72, outline=255, width=3)
    img.alpha_composite(colorize(bd.resize((w, h), Image.LANCZOS).point(lambda v: int(v * .5)), (90, 96, 92)))
    ic = shape(86, 86, lambda dd, s: dd.rounded_rectangle((0, 0, 86 * s - 1, 86 * s - 1), radius=22 * s, fill=255), GREEN); img.alpha_composite(ic, (30, 42))
    if icon == '$':
        g = tspr('$', 'mono', 56, WHITE); img.alpha_composite(g, (30 + 43 - g.width // 2, 42 + 43 - g.height // 2))
    else:  # teléfono
        ph = shape(86, 86, lambda dd, s: (dd.rounded_rectangle((30 * s, 18 * s, 56 * s, 68 * s), radius=6 * s, outline=255, width=5 * s), dd.line((38 * s, 60 * s, 48 * s, 60 * s), fill=255, width=4 * s)), WHITE)
        img.alpha_composite(ph, (30, 42))
    img.alpha_composite(tspr(title, 'bold', 32, (240, 238, 232)), (140, 40))
    img.alpha_composite(tspr(msg, 'semi', 30, (176, 178, 172)), (140, 96))
    return img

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
def envelope_sprite():
    w, h = 460, 300; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    b = Image.fromarray(grad_img(w, h, (240, 237, 229), (214, 210, 200), 70).astype(np.uint8), 'RGB').convert('RGBA'); b.putalpha(rr_mask(w, h, 14)); img.alpha_composite(b)
    fl = shape(w, h, lambda dd, s: dd.line([(6 * s, 6 * s), (w / 2 * s, h * .55 * s), ((w - 6) * s, 6 * s)], fill=255, width=4 * s), (170, 166, 156)); img.alpha_composite(fl)
    for i, ww in enumerate((180, 140, 160)):
        ImageDraw.Draw(img).rectangle((40, 196 + i * 24, 40 + ww, 206 + i * 24), fill=(190, 186, 176, 255))
    st = stamp_sprite('PRE-APROBADO', GREEN, 28, 10); img.alpha_composite(st, (w - st.width - 20, h - st.height - 22))
    return img

@functools.lru_cache(None)
def receipt_sprite():
    w, h = 360, 520; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    m = Image.new('L', (w, h), 255); md = ImageDraw.Draw(m)
    for i in range(0, w, 24): md.polygon([(i, h), (i + 12, h - 14), (i + 24, h)], fill=0)
    b = Image.new('RGBA', (w, h), (250, 249, 245, 255)); b.putalpha(m); img.alpha_composite(b)
    y = 30
    def ln(t, col=(60, 60, 58), k='monob', sz=26, x=None):
        nonlocal y
        s = tspr(t, k, sz, col); img.alpha_composite(s, (((w - s.width) // 2) if x is None else x, y)); y += s.height + 14
    ln('SUPERMERCADO', INK, 'mono', 30); ln('CAJA 03', GRAY, 'monom', 22); ln('- - - - - - - - - -', GRAY, 'monom', 22)
    ln('LECHE ........ 2.50', x=30); ln('PAN .......... 1.80', x=30); ln('CAFÉ ......... 6.20', x=30)
    ln('- - - - - - - - - -', GRAY, 'monom', 22); ln('TOTAL ....... 10.50', INK, 'mono', 26, x=30)
    y += 10
    box = shape(300, 104, lambda dd, s: dd.rounded_rectangle((0, 0, 300 * s - 1, 104 * s - 1), radius=14 * s, fill=255), GREEN); img.alpha_composite(box, (30, y))
    s1 = tspr('¿DESEA UNA TARJETA', 'mono', 22, WHITE); s2 = tspr('DE CRÉDITO?', 'mono', 22, WHITE)
    img.alpha_composite(s1, ((w - s1.width) // 2, y + 22)); img.alpha_composite(s2, ((w - s2.width) // 2, y + 58))
    return img

# ---- tarjetas de datos
@functools.lru_cache(None)
def data_card(num, title, sub, accent, dark=False):
    w, h = 860, 300; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    b = Image.new('RGBA', (w, h), (253, 252, 249, 255)); b.putalpha(rr_mask(w, h, 36)); img.alpha_composite(b)
    bd = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(bd).rounded_rectangle((1, 1, w * 2 - 2, h * 2 - 2), radius=72, outline=255, width=3)
    img.alpha_composite(colorize(bd.resize((w, h), Image.LANCZOS).point(lambda v: int(v * .6)), (220, 217, 210)))
    bx = shape(190, 190, lambda dd, s: dd.rounded_rectangle((0, 0, 190 * s - 1, 190 * s - 1), radius=30 * s, fill=255), accent); img.alpha_composite(bx, (55, 55))
    n = tspr(num, 'mono', 120, WHITE); img.alpha_composite(n, (55 + 95 - n.width // 2, 55 + 95 - n.height // 2))
    t = tspr(title, 'black', 74, INK, 1); img.alpha_composite(t, (290, 96))
    s = tspr(sub, 'monom', 26, GRAY, 3); img.alpha_composite(s, (294, 196))
    return shadowed(img, 34, 28, 0.22)

# ---- moneda / pie / banco
COIN = 600
@functools.lru_cache(None)
def coin_face(text=True, cut=0.0):
    s = 3; w = COIN * s; img = Image.new('RGBA', (COIN, COIN), (0, 0, 0, 0))
    disc = Image.new('L', (w, w), 0); ImageDraw.Draw(disc).ellipse((0, 0, w - 1, w - 1), fill=255); disc = disc.resize((COIN, COIN), Image.LANCZOS)
    g = Image.fromarray(grad_img(COIN, COIN, (40, 42, 40), (10, 10, 10), 45).astype(np.uint8), 'RGB').convert('RGBA'); g.putalpha(disc); img.alpha_composite(g)
    ring = shape(COIN, COIN, lambda dd, ss: dd.ellipse((40 * ss, 40 * ss, (COIN - 40) * ss, (COIN - 40) * ss), outline=255, width=6 * ss), (78, 80, 78)); img.alpha_composite(ring)
    rim = shape(COIN, COIN, lambda dd, ss: dd.ellipse((3 * ss, 3 * ss, (COIN - 3) * ss, (COIN - 3) * ss), outline=255, width=5 * ss), (110, 112, 108)); img.alpha_composite(alpha_mul(rim, .6))
    if text:
        t = tspr('$1.00', 'mono', 130, (240, 238, 232)); img.alpha_composite(t, (COIN // 2 - t.width // 2, COIN // 2 - t.height // 2 - 14))
        u = tspr('UN DÓLAR', 'bold', 30, (150, 150, 146), 8); img.alpha_composite(u, (COIN // 2 - u.width // 2, COIN // 2 + 70))
        dt = shape(44, 44, lambda dd, ss: dd.ellipse((0, 0, 44 * ss - 1, 44 * ss - 1), fill=255), GREEN); img.alpha_composite(dt, (448, 96))
    return img

WEDGE_DEG = 10.8  # 3 %
@functools.lru_cache(None)
def pie_parts():
    face = coin_face(False)
    s = 3; w = COIN * s
    a0, a1 = -90 - WEDGE_DEG / 2, -90 + WEDGE_DEG / 2
    wm = Image.new('L', (w, w), 0); ImageDraw.Draw(wm).pieslice((0, 0, w - 1, w - 1), a0, a1, fill=255); wm = wm.resize((COIN, COIN), Image.LANCZOS)
    rest = face.copy(); rest.putalpha(ImageChops.subtract(face.getchannel('A'), wm))
    lines = shape(COIN, COIN, lambda dd, ss: [dd.line((COIN / 2 * ss, COIN / 2 * ss, (COIN / 2 + 300 * math.cos(math.radians(a))) * ss, (COIN / 2 + 300 * math.sin(math.radians(a))) * ss), fill=255, width=4 * ss) for a in (a0, a1)], (240, 238, 232))
    wedge = colorize(wm, GREEN)
    bb = wedge.getbbox(); wedge_c = wedge.crop(bb)
    return rest, lines, wedge_c, ((bb[0] + bb[2]) / 2 - COIN / 2, (bb[1] + bb[3]) / 2 - COIN / 2)

@functools.lru_cache(None)
def mini_coin():
    face = coin_face(False); rest, lines, wedge, off = pie_parts()
    img = rest.copy(); img.alpha_composite(alpha_mul(lines, .6))
    wm = Image.new('RGBA', (COIN, COIN), (0, 0, 0, 0)); wm.paste(wedge, (int(COIN / 2 + off[0] - wedge.width / 2), int(COIN / 2 + off[1] - wedge.height / 2)))
    img.alpha_composite(wm)
    return img

@functools.lru_cache(None)
def bank_sprite(color=INK, w=420):
    h = int(w * 0.9); s = 3
    def fn(dd, ss):
        W_, H_ = w * ss, h * ss
        dd.polygon([(W_ * .5, 0), (W_ * .98, H_ * .26), (W_ * .02, H_ * .26)], fill=255)
        dd.rectangle((W_ * .06, H_ * .29, W_ * .94, H_ * .35), fill=255)
        for i in range(4):
            cx = W_ * (.17 + i * .22); dd.rectangle((cx - W_ * .045, H_ * .39, cx + W_ * .045, H_ * .80), fill=255)
        dd.rectangle((W_ * .06, H_ * .84, W_ * .94, H_ * .90), fill=255)
        dd.rectangle((0, H_ * .93, W_, H_ - 1), fill=255)
    img = shape(w, h, fn, color)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).ellipse((w * .5 - 24, h * .09 - 10, w * .5 + 24, h * .09 + 38), fill=255)
    img.alpha_composite(colorize(m.filter(ImageFilter.GaussianBlur(0.6)), GREEN))
    return img

# ---- otros sprites
@functools.lru_cache(None)
def statement_sprite():
    w, h = 800, 660; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    b = Image.new('RGBA', (w, h), (251, 250, 246, 255)); b.putalpha(rr_mask(w, h, 30)); img.alpha_composite(b)
    img.alpha_composite(tspr('ESTADO DE CUENTA', 'black', 50, INK, 1), (60, 56))
    img.alpha_composite(tspr('TARJETA •••• 2026', 'monom', 24, GRAY, 2), (62, 128))
    d = ImageDraw.Draw(img); d.line((60, 182, w - 60, 182), fill=(220, 217, 210, 255), width=3)
    rows = [('SALDO', '$1,000.00', INK), ('PAGO TOTAL', '$1,000.00', INK), ('PAGO MÍNIMO', '$30.00', RED)]
    for i, (k, v, c) in enumerate(rows):
        y = 220 + i * 105
        img.alpha_composite(tspr(k, 'monob', 36, (70, 70, 68), 1), (62, y + 12))
        vv = tspr(v, 'mono', 44, c); img.alpha_composite(vv, (w - 62 - vv.width, y + 6))
        if i < 2: d.line((60, y + 86, w - 60, y + 86), fill=(232, 229, 222, 255), width=2)
    img.alpha_composite(tspr('Ejemplo ilustrativo', 'semi', 26, GRAY), (62, h - 70))
    return shadowed(img, 40, 30, 0.45)

@functools.lru_cache(None)
def client_card():
    w, h = 840, 560; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    b = Image.new('RGBA', (w, h), (251, 250, 246, 255)); b.putalpha(rr_mask(w, h, 30)); img.alpha_composite(b)
    hd = Image.new('RGBA', (w, 90), (17, 17, 17, 255)); m = Image.new('L', (w, 90), 0); m.paste(rr_mask(w, 140, 30).crop((0, 0, w, 90)))
    hd.putalpha(m); img.alpha_composite(hd)
    img.alpha_composite(tspr('FICHA DE CLIENTE', 'monob', 30, (236, 234, 228), 4), (50, 28))
    img.alpha_composite(tspr('#0001', 'monob', 30, GREEN, 2), (w - 160, 28))
    av = shape(190, 190, lambda dd, s: (dd.ellipse((0, 0, 190 * s - 1, 190 * s - 1), fill=255)), (226, 223, 216)); img.alpha_composite(av, (50, 140))
    pr = shape(190, 190, lambda dd, s: (dd.ellipse((62 * s, 34 * s, 128 * s, 100 * s), fill=255), dd.pieslice((30 * s, 108 * s, 160 * s, 240 * s), 180, 360, fill=255)), (160, 158, 152))
    pm = pr.getchannel('A'); pm = ImageChops.multiply(pm, rr_mask(190, 190, 95)); pr.putalpha(pm); img.alpha_composite(pr, (50, 140))
    img.alpha_composite(tspr('CLIENTE', 'black', 78, INK, 1), (285, 150))
    img.alpha_composite(tspr('FAVORITO', 'black', 78, GREEN, 1), (285, 236))
    img.alpha_composite(tspr('DEL BANCO', 'monob', 28, GRAY, 4), (290, 330))
    d = ImageDraw.Draw(img); d.line((50, 390, w - 50, 390), fill=(225, 222, 215, 255), width=2)
    img.alpha_composite(tspr('ANTIGÜEDAD: 36 MESES', 'monom', 24, GRAY, 2), (52, 410))
    return shadowed(img, 50, 34, 0.6)

@functools.lru_cache(None)
def tag_sprite(txt, color, txtcol=WHITE, size=30, kind='mono'):
    t = tspr(txt, kind, size, txtcol, 1); w, h = t.width + 60, t.height + 36
    b = shape(w, h, lambda dd, s: dd.rounded_rectangle((0, 0, w * s - 1, h * s - 1), radius=h * s // 2, fill=255), color)
    b.alpha_composite(t, (30, 18)); return b

@functools.lru_cache(None)
def calendar_sprite():
    w, h = 780, 760; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    b = Image.new('RGBA', (w, h), (253, 252, 249, 255)); b.putalpha(rr_mask(w, h, 36)); img.alpha_composite(b)
    hd = Image.new('RGBA', (w, 120), INK + (255,)); m = Image.new('L', (w, 120), 0); m.paste(rr_mask(w, 200, 36).crop((0, 0, w, 120))); hd.putalpha(m); img.alpha_composite(hd)
    img.alpha_composite(tspr('ESTE MES', 'black', 52, OFF, 2), (50, 34))
    for k in range(2):
        rg = shape(26, 46, lambda dd, s: dd.rounded_rectangle((0, 0, 26 * s - 1, 46 * s - 1), radius=12 * s, fill=255), (90, 92, 90)); img.alpha_composite(rg, (w - 170 + k * 70, 36))
    days = 'LMXJVSD'
    cw = (w - 80) / 7
    for i, dch in enumerate(days):
        t = tspr(dch, 'monob', 28, GRAY); img.alpha_composite(t, (int(40 + cw * i + cw / 2 - t.width / 2), 150))
    off = 2
    for dnum in range(1, 31):
        k = dnum - 1 + off; r, c = divmod(k, 7)
        col = INK if dnum != 15 else INK
        t = tspr(str(dnum), 'monob', 34, (60, 60, 58) if dnum > 15 else INK)
        img.alpha_composite(t, (int(40 + cw * c + cw / 2 - t.width / 2), int(222 + r * 96)))
    return shadowed(img, 40, 30, 0.22)

def cal_cell(dnum, off=2):
    w = 780; cw = (w - 80) / 7; k = dnum - 1 + off; r, c = divmod(k, 7)
    return (40 + cw * c + cw / 2 - w / 2, 222 + r * 96 + 18 - 760 / 2)

@functools.lru_cache(None)
def clock_sprite(size=240, color=(120, 122, 118)):
    return shape(size, size, lambda dd, s: [dd.ellipse((6 * s, 6 * s, (size - 6) * s, (size - 6) * s), outline=255, width=8 * s)] +
                 [dd.line(((size / 2 + (size / 2 - 26) * math.cos(a)) * s, (size / 2 + (size / 2 - 26) * math.sin(a)) * s,
                           (size / 2 + (size / 2 - 42) * math.cos(a)) * s, (size / 2 + (size / 2 - 42) * math.sin(a)) * s), fill=255, width=6 * s)
                  for a in [i * math.pi / 6 for i in range(12)]], color)

# ------------------------------------------------------------------ fondos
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

def s1_time(t):
    a, b = 9.95, 10.68
    if t < a: return t
    if t < b: u = t - a; return a + u - u * u / (2 * (b - a))
    return a + (b - a) / 2

def scene1(cv, t, frozen=False):
    tau = s1_time(t)
    setcam(tau, x=0, y=lerp(30, 70, sst(0, 10.5, tau)), z=lerp(1.0, 1.10, sst(0, 9.0, tau)) * lerp(1, 1.16, eio(seg(tau, 9.15, 10.4))), hh=1.0)
    if frozen: CAM.sx -= whip_off(T_GLOBAL[0])[0]
    draw_bg(cv, 'dark')
    draw_particles(cv, tau, True, False)
    # objetos de fondo (desenfocados)
    BACK = [(notif_sprite('BANCO', 'Oferta exclusiva solo para ti'), -330, -560, 0.62, 9, -6),
            (stamp_sprite('PRE-APROBADO', GREEN, 54, -14), 330, -380, 0.6, 7, 0),
            (envelope_sprite(), -400, 700, 0.7, 8, 12),
            (notif_sprite('BANCO', 'Aumentamos tu límite de crédito'), 380, 820, 0.55, 9, 5),
            (stamp_sprite('PRE-APROBADO', GREEN, 54, 12), -360, 260, 0.58, 8, 0)]
    for i, (spr, x, y, d, bl, rt) in enumerate(BACK):
        ap = sst(0.2 + i * 0.25, 1.2 + i * 0.25, tau)
        yy = y - 18 * tau + 10 * math.sin(tau * 0.6 + i)
        place(cv, blurred(spr, bl), x, yy, s=0.75, rot=rt + 2 * math.sin(tau * .5 + i), d=d, a=0.42 * ap * (1 - 0.6 * sst(9.2, 10.3, tau)))
    # haz de luz sobre la tarjeta (en post)
    theta = -28 + 388 * eio(seg(tau, 0.15, 9.6))
    refl = lerp(-0.4, 1.6, (tau * 0.22) % 1.0)
    cin = eo(seg(tau, 0.0, 0.9))
    draw_card(cv, 0, 80 - 40 * (1 - cin), 0.80, theta, d=1.0, tilt=-6 + 3 * math.sin(tau * .5), refl=refl, a=cin, shadow=0.0)
    # héroes: llamada, carta, caja
    HER = [(notif_sprite('Llamada entrante', 'BANCO · Departamento de tarjetas', icon='tel', w=720), 0, -330, 4.95, -3),
           (envelope_sprite(), 250, 560, 5.80, 9), (receipt_sprite(), -270, 560, 7.30, -8)]
    for i, (spr, x, y, t0, rt) in enumerate(HER):
        if tau < t0: continue
        u = seg(tau, t0, t0 + 0.35); a = eo(u) * (1 - sst(9.1, 9.9, tau))
        sc = lerp(1.25, 1.0, eob(u)) * (0.92 if i else 1.0)
        place(cv, shadowed(spr, 24, 20, .55) if i == 0 else shadowed(spr, 24, 20, .55), x + 8 * math.sin(tau * .7 + i), y - 10 * (tau - t0), s=sc * (1.0 if i == 0 else 0.85),
              rot=rt + 1.5 * math.sin(tau * .6 + i), d=1.05, a=a)
    # frente: grandes y desenfocados
    FR = [(stamp_sprite('PRE-APROBADO', GREEN, 54, 8), 440, -150, 1.6, 16), (notif_sprite('BANCO', '¡Tu tarjeta está PRE-APROBADA!'), -420, 300, 1.55, 18)]
    for i, (spr, x, y, d, bl) in enumerate(FR):
        place(cv, blurred(spr, bl), x, y - 30 * tau, s=1.0, d=d, a=0.55 * sst(1 + i, 2.5 + i, tau) * (1 - sst(8.8, 9.8, tau)))
    draw_particles(cv, tau, True, True)
    return dict(dark=True, beam=0.55, beamang=-62, beampos=0.45, vig=0.55, sat=1.0)

_frozen = {}
def frozen_s1():
    if 'img' not in _frozen:
        cv = Image.new('RGBA', (W, H), DARKBG + (255,))
        tg = T_GLOBAL[0]; T_GLOBAL[0] = 10.6
        scene1(cv, 10.68, frozen=True); T_GLOBAL[0] = tg
        rgb = np.asarray(cv.convert('RGB')).astype(np.float32)
        lum = rgb.mean(-1, keepdims=True)
        _frozen['img'] = rgb; _frozen['gray'] = lum * 0.6 + rgb * 0.4
        sm = Image.fromarray(np.clip(_frozen['gray'] * 0.45, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BOX).filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR)
        _frozen['blur'] = np.asarray(sm).astype(np.float32)
    return _frozen

@functools.lru_cache(None)
def no_stamp():
    w, h = 820, 470; img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    bd = shape(w, h, lambda dd, s: dd.rounded_rectangle((10 * s, 10 * s, (w - 10) * s, (h - 10) * s), radius=60 * s, outline=255, width=34 * s), RED); img.alpha_composite(bd)
    t = tspr('NO', 'black', 360, RED, 10); img.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2 + 4))
    rng = np.random.default_rng(5); a = np.asarray(img.getchannel('A')).astype(np.float32)
    n = rng.random((h // 3, w // 3)); n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255
    a = a * np.clip(0.45 + n * 0.9, 0.35, 1.0); img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return glowify(img, 30, RED, 0.9)

def scene2(cv, t):
    f = frozen_s1(); T0 = 11.30
    k = sst(10.68, 11.2, t)
    base = f['img'] * (1 - k) + f['gray'] * 0.8 * k
    if t >= T0:
        base = f['blur'] * 1.0
    setcam(t, 0, 0, 1.0 + 0.05 * sst(T0, 13.5, t), hh=0.6 if t >= T0 else 0.0)
    zz = 1.0 + 0.02 * sst(10.68, 11.3, t)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    sx, sy, _ = shake(t)
    place(cv, img, W / 2 + sx * 0.5, H / 2 + sy * 0.5, s=zz * (1.0 if t < T0 else 1.04), screen=True, resample=Image.BILINEAR)
    if t >= T0:
        u = seg(t, T0, T0 + 0.13)
        sc = lerp(2.8, 1.0, ei(u)) if u < 1 else 1.0 + 0.05 * math.exp(-(t - T0 - 0.13) / 0.08) * math.sin((t - T0) * 40)
        place(cv, soft_disc(420, 160, RED, 1.0), 0, -60, s=1.2, a=0.22 * eo(u), d=0.8)
        place(cv, no_stamp(), 0, -60, s=sc, rot=lerp(-16, -7, eo(u)), a=cl(u * 3))
        if t >= 12.50:
            v = seg(t, 12.50, 12.95)
            tr = int(lerp(60, 22, eo(v)))
            sp = tspr('SIN FILTRO', 'black', 104, OFF, tr)
            place(cv, glowify(sp, 16, GREEN, 0.5) if v >= 1 else sp, 0, 300, s=lerp(1.08, 1.0, eo(v)), a=eo(v))
            ln = eo(seg(t, 12.75, 13.2))
            if ln > 0:
                X, Y = scr(0, 392)
                rect_screen(cv, X - 280 * ln, Y - 5, X + 280 * ln, Y + 5, GREEN, glow=10, gs=1.2)
                place(cv, soft_disc(16, 1, GREEN, 1.0), 300 * ln + 26, 392, a=ln)
    return dict(dark=True, beam=0.2 if t < T0 else 0.1, beamang=-62, beampos=0.45, vig=0.65, sat=lerp(1.0, 0.55, k) if t < T0 else 1.0)

def scene3(cv, t):
    zb = lerp(1.9, 1.0, eo(seg(t, 13.5, 14.7)))
    foc = eio(seg(t, 15.15, 16.2))
    setcam(t, x=lerp(0, 40, foc), y=lerp(30, 250, foc), z=zb * lerp(1.0, 1.32, foc), hh=1.0)
    draw_bg(cv, 'light')
    draw_particles(cv, t, False, False)
    lab = tspr('EL BANCO GANA DE 2 MANERAS', 'mono', 38, (90, 90, 88), 4)
    place(cv, lab, 0, -440, a=sst(13.8, 14.3, t) * (1 - foc))
    c1 = data_card('1', 'COMISIONES', 'FUENTE DE INGRESO · 01', GREEN)
    c2 = data_card('2', 'INTERESES', 'FUENTE DE INGRESO · 02', RED)
    a1 = sst(13.6, 14.0, t); a2 = sst(13.85, 14.25, t)
    y1 = -130 + 20 * math.sin(t * 0.9); y2 = 250 + 18 * math.sin(t * 0.8 + 1)
    # card1 se desenfoca al pasar (profundidad)
    if foc > 0.05:
        place(cv, blurred(c1, 10), -40, y1, s=0.95, rot=-2.5, d=1.18, a=a1 * foc)
    place(cv, c1, -40, y1, s=0.95, rot=-2.5, d=1.18, a=a1 * (1 - foc))
    g = 0.25 + 0.75 * foc + 0.15 * math.sin(t * 6) * foc
    place(cv, soft_ellipse(880, 300, 60, RED, 1.0), 50, y2, s=1.0, rot=2, a=0.20 * g * a2)
    place(cv, c2, 50, y2, s=0.95, rot=2, d=1.0, a=a2)
    draw_particles(cv, t, False, True)
    return dict(dark=False, beam=0.35, beamang=-55, beampos=0.35, vig=0.32, sat=1.0)

def counter_text(t):
    if t < 24.84: return '1'
    if t < 25.94:
        u = seg(t, 24.84, 25.85); v = 10 ** (3 * eio(u)); return f'{int(round(v)):,}'
    return None

def scene4(cv, t):
    # cámara: primer plano moneda -> vuelo de la tajada -> gran alejamiento
    fly = eio(seg(t, 20.15, 21.25))
    pull = seg(t, 24.35, 25.7)
    zpull = math.exp(lerp(math.log(1.0), math.log(0.075), eio(pull)))
    zz = lerp(1.0, 1.12, sst(16.4, 20.0, t)) * lerp(1, 0.92, fly)
    zz = zz if t < 24.1 else lerp(1.12 * 0.92, 1, 0) * zpull
    cx = lerp(0, 90, fly) * (1 - eio(pull)); cy = lerp(40, -20, fly) * (1 - eio(pull)) + 100 * eio(pull)
    setcam(t, cx, cy, zz, hh=1.0)
    draw_bg(cv, 'light')
    draw_particles(cv, t, False, False)
    # banco al fondo
    bx, by, bd = 300, -260, 0.78
    bank_a = sst(18.9, 19.6, t) * (1 - sst(24.2, 24.9, t))
    pulse = math.exp(-max(0, t - 21.25) / 0.35) if t >= 21.25 else 0
    if bank_a > 0:
        place(cv, soft_disc(220, 90, GREEN, 1.0), bx, by + 20, d=bd, a=bank_a * (0.15 + 0.6 * pulse))
        place(cv, blurred(bank_sprite(), 2), bx, by, s=0.5 * (1 + 0.06 * pulse), d=bd, a=bank_a)
        place(cv, tspr('BANCO', 'mono', 34, GRAY, 6), bx, by + 150, d=bd, a=bank_a)
    # campo de monedas
    fa = sst(24.5, 25.1, t) * 0.36
    if fa > 0:
        P = 720; X0, Y0, Z, R = CAM.proj(0, 140)
        cs = max(4, int(COIN * Z * 0.92)); ps = P * Z
        if cs < 700:
            mc = mini_coin().resize((cs, cs), Image.LANCZOS)
            mc = alpha_mul(mc, fa)
            rows = int(H / (ps * 0.866)) + 4; cols = int(W / ps) + 4
            j0 = int(-(Y0) / (ps * .866)) - 2; i0 = int(-(X0) / ps) - 2
            for j in range(j0, j0 + rows):
                for i in range(i0, i0 + cols):
                    if i == 0 and j == 0: continue
                    px = X0 + (i + (0.5 if j % 2 else 0)) * ps; py = Y0 + j * ps * 0.866
                    if -cs < px < W + cs and -cs < py < H + cs:
                        cv.alpha_composite(mc, (int(px - cs / 2), int(py - cs / 2)))
    # moneda principal
    if t < 18.84:
        spin = 360 * 1.5 * (1 - eo(seg(t, 16.36, 18.84)))
        th = math.radians(spin); c = math.cos(th)
        place(cv, soft_ellipse(560, 80, 36, (0, 0, 0), 1.0), 0, 500, s=0.4 + 0.6 * abs(c), a=0.35)
        edge = shape(COIN, COIN, lambda dd, s: dd.ellipse((0, 0, COIN * s - 1, COIN * s - 1), fill=255), (60, 60, 58)) if False else None
        place(cv, coin_face(True), 14 * math.sin(th) * (1 if c > 0 else -1), 140, s=0.9 * max(abs(c), 0.03), sy=0.9, a=1)
        lab = tspr('CADA $1 QUE PAGAS', 'mono', 40, (80, 80, 78), 3)
        place(cv, lab, 0, 570, a=sst(16.6, 17.1, t))
    else:
        rest, lines, wedge, off = pie_parts()
        ksplit = eo(seg(t, 18.84, 19.35))
        if t < 24.1 or True:
            place(cv, soft_ellipse(560, 80, 36, (0, 0, 0), 1.0), 0, 500, a=0.35 * (1 - sst(24.5, 25.0, t)))
        place(cv, coin_face(True), 0, 140, s=0.9, a=1 - ksplit)
        place(cv, rest, 0, 140, s=0.9, a=ksplit)
        place(cv, lines, 0, 140, s=0.9, a=ksplit * 0.8)
        # tajada
        out = eo(seg(t, 19.2, 19.7)) * 50
        wx0 = off[0] * 0.9 + 0; wy0 = 140 + off[1] * 0.9 - out
        if t < 21.25:
            # trayectoria curva hacia el banco
            tx, ty = bx, by
            px = lerp(wx0, tx, fly) + math.sin(fly * math.pi) * 160
            py = lerp(wy0, ty, fly) - math.sin(fly * math.pi) * 120
            sc = 0.9 * lerp(1.0, 0.18, fly); dd = lerp(1.0, bd, fly)
            for gk in range(1, 6 if 0 < fly < 1 else 1):
                f2 = max(0, fly - gk * 0.035)
                gx = lerp(wx0, tx, f2) + math.sin(f2 * math.pi) * 160; gy = lerp(wy0, ty, f2) - math.sin(f2 * math.pi) * 120
                place(cv, glowify(wedge, 10, GREEN, 0.8), gx, gy, s=0.9 * lerp(1, .18, f2), rot=-f2 * 540, d=lerp(1.0, bd, f2), a=0.18 * (1 - gk / 6) * ksplit)
            place(cv, glowify(wedge, 14, GREEN, 0.9), px, py, s=sc, rot=-fly * 540, d=dd, a=ksplit * (1 - seg(fly, 0.92, 1.0)))
            # etiqueta 2-3 ¢
            la = sst(19.4, 19.8, t) * (1 - sst(20.0, 20.4, t))
            place(cv, glowify(tspr('2–3 ¢', 'mono', 60, GREEN), 12, GREEN, 0.5), -170, -210, a=la)
        # lectura
        ra = sst(21.44, 21.9, t) * (1 - sst(24.2, 24.6, t))
        if ra > 0:
            v = glowify(tspr('$0.02 – $0.03', 'mono', 92, GREEN), 18, GREEN, 0.55)
            place(cv, v, 0, 560, s=lerp(1.1, 1.0, eo(seg(t, 21.94, 22.4))), a=ra * sst(21.9, 22.3, t))
            place(cv, tspr('DE COMISIÓN POR CADA $1', 'mono', 38, (80, 80, 78), 3), 0, 670, a=ra * sst(23.2, 23.6, t))
            
    ua = sst(24.1, 24.35, t) * (1 - sst(24.95, 25.2, t))
    if ua > 0:
        place(cv, tspr('1 COMPRA', 'mono', 64, INK, 2), 0, -250, a=ua)
    # HUD contador + barras
    ha = sst(25.0, 25.4, t)
    if ha > 0:
        rect_screen(cv, 90, 560, 990, 1600, (252, 251, 248), a=0.95 * ha, radius=40)
        rect_screen(cv, 90, 560, 990, 1600, (0, 0, 0), a=0.0)
        ct = counter_text(t)
        place(cv, tspr('COMPRAS CON TARJETA', 'mono', 32, GRAY, 4), W / 2, 640, screen=True, a=ha)
        if ct is not None:
            place(cv, tspr(ct, 'mono', 170, INK), W / 2, 790, screen=True, a=ha * (t >= 25.2))
        else:
            u = seg(t, 25.94, 26.2)
            sp = glowify(tspr('MILLONES', 'mono', 150, GREEN), 22, GREEN, 0.6)
            place(cv, sp, W / 2, 790, s=lerp(1.25, 1.0, eob(u)), screen=True, a=ha * eo(u))
        place(cv, tspr('DE COMPRAS AL DÍA', 'black', 62, INK, 1), W / 2, 920, screen=True, a=ha * sst(26.3, 26.7, t))
        # barras
        base = 1480; n = 7; bw = 86; gap = 30; x0 = W / 2 - (n * bw + (n - 1) * gap) / 2
        ImageDraw.Draw(cv).line((130, base + 2, 950, base + 2), fill=(200, 197, 190, int(255 * ha)), width=3)
        for i in range(n):
            u = eo(seg(t, 24.9 + i * 0.22, 25.9 + i * 0.22))
            hh = (30 + 430 * (1.62 ** i) / (1.62 ** (n - 1))) * u
            x = x0 + i * (bw + gap)
            rect_screen(cv, x, base - hh, x + bw, base, GREEN, a=ha, glow=14 if i == n - 1 else 8, gs=0.9 if i == n - 1 else 0.5, radius=10)
        place(cv, tspr('COMISIONES ACUMULADAS', 'mono', 28, GRAY, 4), W / 2, 1540, screen=True, a=ha * sst(25.2, 25.6, t))
    draw_particles(cv, t, False, True)
    return dict(dark=False, beam=0.32, beamang=-58, beampos=0.4, vig=0.32, sat=1.0)

# --- escena 5 (intereses)
BASE5 = 520; HD = 520
def scene5(cv, t):
    zt = 31.55
    if t < zt:
        u = seg(t, 27.4, zt)
        zz = lerp(1.0, 1.22, eio(u)) * (1 + 3.2 * ei(seg(t, zt - 0.28, zt)))
        setcam(t, 0, 0, zz, hh=1.0)
        draw_bg(cv, 'dark')
        draw_particles(cv, t, True, False)
        place(cv, tspr('EL VERDADERO NEGOCIO', 'mono', 40, (150, 152, 148), 6), 0, -330, a=sst(27.6, 28.2, t) * (1 - sst(31.2, 31.5, t)))
        hit = sst(30.45, 30.6, t)
        place(cv, soft_ellipse(880, 300, 80, RED, 1.0), 0, 30, s=1.1, a=0.15 + 0.45 * hit + 0.1 * math.sin(t * 5) * hit)
        c2 = data_card('2', 'INTERESES', 'FUENTE DE INGRESO · 02', RED)
        place(cv, c2, 0, 30 + 14 * math.sin(t), s=1.0, rot=-2 + 1.5 * math.sin(t * .6), a=sst(27.45, 27.9, t))
        if hit > 0:
            place(cv, glowify(tspr('LA SEGUNDA', 'mono', 40, RED, 6), 14, RED, 0.8), 0, 270, a=hit)
        draw_particles(cv, t, True, True)
        return dict(dark=True, beam=0.45, beamang=-60, beampos=0.5, vig=0.6, sat=1.0)
    # gráfico de barras
    up = eio(seg(t, 33.6, 38.4)); wide = eio(seg(t, 39.2, 41.0))
    zin = lerp(1.6, 1.0, eo(seg(t, zt, zt + 0.5)))
    cy = lerp(240, 60 - 104 * up, eio(seg(t, 32.0, 38.4)))
    zz = zin * lerp(1.0, 1.32, eio(seg(t, 32.6, 37.0)))
    zz = lerp(zz, 0.84, wide); cy = lerp(cy, 10, wide); cx = lerp(-180, 0, wide) if t > 32.6 else lerp(-60, -180, eio(seg(t, zt, 32.6)))
    setcam(t, cx, cy, zz, hh=1.0)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    # rejilla
    gcol = (40, 48, 44)
    for k in range(0, 9):
        y = BASE5 - k * 130
        X0, Y0 = scr(-520, y); X1, Y1 = scr(520, y)
        ImageDraw.Draw(cv).line((X0, Y0, X1, Y1), fill=gcol + (255,), width=2)
    X0, Y0 = scr(-520, BASE5); X1, Y1 = scr(520, BASE5)
    poly_aa(cv, [(X0, Y0), (X1, Y1)], 4, (120, 124, 120))
    BW = 250
    def bar(xc, h0, h1, col, glow=0, gs=1.0, a=1.0):
        # columna de y=BASE5-h1 .. BASE5-h0
        Xa, Ya = scr(xc - BW / 2, BASE5 - h1); Xb, Yb = scr(xc + BW / 2, BASE5 - h0)
        rect_screen(cv, Xa, Ya, Xb, Yb, col, a=a, glow=glow, gs=gs)
    # barra 1
    lit = eo(seg(t, 31.75, 32.5))
    dcol = lerpc((52, 55, 53), (226, 224, 218), lit)
    bar(-180, 0, HD, dcol, glow=int(18 * lit), gs=0.35 * lit)
    place(cv, tspr('DEUDA', 'black', 50, INK, 2), -180, BASE5 - 70, a=lit)
    place(cv, tspr('MUCHAS TARJETAS', 'mono', 26, GRAY, 3), -180, BASE5 + 50, a=sst(36.0, 36.5, t))
    rh = 0.20 * HD * up
    if rh > 1:
        bar(-180, HD, HD + rh, RED, glow=22, gs=1.1)
        Xa, Ya = scr(-180 - BW / 2, BASE5 - HD); Xb, _ = scr(-180 + BW / 2, BASE5 - HD)
    la = sst(36.8, 37.3, t)
    if la > 0:
        place(cv, glowify(tspr('INTERÉS', 'mono', 40, RED, 4), 12, RED, 0.8), -180, BASE5 - HD - rh - 140, a=la)
        place(cv, glowify(tspr('+20% AL AÑO', 'mono', 64, RED), 18, RED, 0.9), -180, BASE5 - HD - rh - 72, s=lerp(1.15, 1, eo(seg(t, 37.6, 38.0))), a=sst(37.55, 37.9, t))
    # barra 2
    b2 = sst(39.2, 39.6, t)
    if b2 > 0:
        bar(180, 0, HD, (226, 224, 218), glow=12, gs=0.25, a=b2)
        place(cv, tspr('DEUDA', 'black', 50, INK, 2), 180, BASE5 - 70, a=b2)
        place(cv, tspr('ALGUNOS PAÍSES', 'mono', 26, GRAY, 3), 180, BASE5 + 50, a=b2)
        rh2 = HD * 0.78 * eio(seg(t, 39.6, 41.9))
        if rh2 > 1: bar(180, HD, HD + rh2, RED, glow=26, gs=1.2)
        l2 = sst(40.0, 40.5, t)
        place(cv, tspr('EN ALGUNOS PAÍSES DE', 'mono', 34, (200, 200, 196), 2), 180, BASE5 - HD - rh2 - 205, a=l2)
        place(cv, tspr('LATINOAMÉRICA:', 'mono', 34, (200, 200, 196), 2), 180, BASE5 - HD - rh2 - 155, a=l2)
        place(cv, glowify(tspr('MUCHO MÁS', 'black', 76, RED, 2), 20, RED, 0.9), 180, BASE5 - HD - rh2 - 75, s=lerp(1.2, 1, eo(seg(t, 41.3, 41.7))), a=sst(41.3, 41.6, t))
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.3, beamang=-70, beampos=0.55, vig=0.62, sat=1.0)

# --- escena 6 (la trampa)
def sim_debt():
    B = 1000.0; r = 0.24 / 12; pts = [(0, B, 0.0)]; I = 0.0; m = 0
    while B > 0.01:
        i = B * r; p = min(max(B * 0.01 + i, 25), B + i); B = B + i - p; I += i; m += 1; pts.append((m, max(B, 0), I))
    return pts
DEBT = sim_debt(); MONTHS = DEBT[-1][0]
CH_X0, CH_X1, CH_Y0, CH_Y1 = -400, 440, 470, -230   # mundo: x meses, y $
def ch(m, b): return (CH_X0 + (CH_X1 - CH_X0) * m / 78.0, CH_Y0 + (CH_Y1 - CH_Y0) * b / 1000.0)

def scene6(cv, t):
    zt = 47.70
    if t < zt:
        slow = 1.0
        setcam(t, 0, lerp(0, 40, sst(45.0, 47.6, t)), lerp(1.0, 1.08, sst(42.2, 45.0, t)) * (1 + 2.6 * ei(seg(t, zt - 0.3, zt))), hh=0.9)
        draw_bg(cv, 'red')
        draw_particles(cv, t, True, False)
        ph = 1 - sst(44.8, 45.2, t)
        if ph > 0:
            # reloj
            sec = math.floor((t - 42.2) * 2) / 2
            place(cv, clock_sprite(), 0, 360, s=1.0, a=ph * sst(42.3, 42.7, t))
            X, Y = scr(0, 360)
            ang = -math.pi / 2 + sec * math.pi / 3
            poly_aa(cv, [(X, Y), (X + 88 * CAM.z * math.cos(ang), Y + 88 * CAM.z * math.sin(ang))], 6, RED, a=ph)
            poly_aa(cv, [(X, Y), (X + 60 * CAM.z * math.cos(-math.pi / 2 + 0.6), Y + 60 * CAM.z * math.sin(-math.pi / 2 + 0.6))], 8, (150, 152, 148), a=ph)
            if t >= 42.98:
                u = seg(t, 42.98, 43.10)
                sp = glowify(tspr('LA TRAMPA', 'black', 140, RED, 2), 24, RED, 1.0)
                place(cv, sp, 0, -80, s=lerp(2.2, 1.0, ei(u)) + 0.02 * math.sin(t * 9) * (1 - u), a=cl(u * 3) * ph)
            if t >= 43.78:
                v = seg(t, 43.78, 44.1)
                place(cv, tspr('DEL PAGO MÍNIMO', 'black', 74, OFF, 2), 0, 80, s=lerp(1.1, 1, eo(v)), a=eo(v) * ph)
        sa = sst(45.0, 45.4, t)
        if sa > 0:
            u = eo(seg(t, 45.0, 45.6))
            place(cv, statement_sprite(), 0, lerp(260, 20, u), s=0.98, rot=lerp(6, -2, u) + 0.6 * math.sin(t), a=sa)
            pul = sst(46.2, 46.5, t)
            if pul > 0:
                # resaltar fila del pago mínimo
                yrow = lerp(260, 20, u) - 330 + 220 + 2 * 105 + 43
                X0, Y0 = scr(-370, yrow - 46); X1, Y1 = scr(370, yrow + 46)
                g = 0.5 + 0.5 * math.sin((t - 46.2) * 8)
                rect_screen(cv, X0, Y0, X1, Y1, RED, a=0.10 * pul, glow=0)
                pts = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
                poly_aa(cv, pts, 5, RED, glow=10, glow_strength=0.6 + 0.6 * g, closed=True, a=pul)
        draw_particles(cv, t, True, True)
        return dict(dark=True, beam=0.3, beamang=-90, beampos=0.5, vig=0.68, sat=1.0)
    # --- gráfico
    pr = eio(seg(t, 48.84, 55.6))            # progreso línea roja
    mtip = pr * MONTHS
    idx = min(len(DEBT) - 1, int(mtip)); fr = mtip - idx
    b0 = DEBT[idx][1]; b1 = DEBT[min(idx + 1, len(DEBT) - 1)][1]; btip = lerp(b0, b1, fr)
    i0 = DEBT[idx][2]; i1 = DEBT[min(idx + 1, len(DEBT) - 1)][2]; itip = lerp(i0, i1, fr)
    tx, ty = ch(mtip, btip)
    follow = eio(seg(t, 48.6, 49.3)) * (1 - eio(seg(t, 55.3, 56.2)))
    zin = lerp(1.9, 1.0, eo(seg(t, zt, zt + 0.5)))
    zz = lerp(zin * lerp(1, 1.1, sst(55.3, 56.2, t)), 1.75, follow)
    setcam(t, lerp(20, tx + 110, follow), lerp(30, ty - 110, follow), zz, hh=1.0)
    draw_bg(cv, 'red')
    draw_particles(cv, t, True, False)
    ax = sst(zt, zt + 0.4, t)
    d = ImageDraw.Draw(cv)
    for k in range(0, 5):
        y = CH_Y0 + (CH_Y1 - CH_Y0) * k / 4
        X0, Y0 = scr(CH_X0, y); X1, Y1 = scr(CH_X1, y)
        d.line((X0, Y0, X1, Y1), fill=(40, 46, 43, int(255 * ax)), width=2)
        place(cv, tspr(f'${k * 250:,}', 'monob', 26, (120, 122, 118)), CH_X0 - 70, y, a=ax)
    for yr in range(0, 7):
        X, Y = scr(*ch(yr * 12, 0))
        d.line((X, Y, X, Y + 12 * CAM.z), fill=(90, 92, 90, int(255 * ax)), width=2)
        hl = sst(51.6, 52.0, t) if yr > 0 else 0
        place(cv, tspr(f'AÑO {yr}' if yr else '0', 'monob', 24, lerpc((120, 122, 118), RED, hl * (yr <= mtip / 12))), ch(yr * 12, 0)[0], CH_Y0 + 40, a=ax)
    X0, Y0 = scr(CH_X0, CH_Y0); X1, Y1 = scr(CH_X1, CH_Y0); poly_aa(cv, [(X0, Y0), (X1, Y1)], 3, (130, 132, 128), a=ax)
    X0, Y0 = scr(CH_X0, CH_Y1 - 30); poly_aa(cv, [(X0, Y0), scr(CH_X0, CH_Y0)], 3, (130, 132, 128), a=ax)
    # línea verde: pagando el total
    g = eio(seg(t, 47.95, 48.55))
    if g > 0:
        pts = [scr(*ch(0, 1000))]
        steps = 12
        for s_ in range(1, steps + 1):
            u = s_ / steps * g; pts.append(scr(*ch(u * 1.0, 1000 * (1 - u))))
        poly_aa(cv, pts, 9, GREEN, glow=12, glow_strength=1.0)
        if g > 0.95:
            place(cv, glowify(tspr('PAGANDO EL TOTAL', 'mono', 30, GREEN, 2), 10, GREEN, 0.6), ch(0, 0)[0] + 150, ch(0, 0)[1] - 50, a=sst(48.5, 48.9, t) * (1 - 0.5 * follow))
    # línea roja: solo el mínimo
    if pr > 0:
        pts = [scr(*ch(m, b)) for (m, b, _) in DEBT[:idx + 1]] + [scr(tx, ty) if False else scr(*ch(mtip, btip))]
        poly_aa(cv, pts, 10, RED, glow=16, glow_strength=1.2)
        X, Y = scr(*ch(mtip, btip))
        place(cv, soft_disc(16, 10, RED, 1.0), *ch(mtip, btip), a=1.0)
        place(cv, soft_disc(8, 1, (255, 220, 215), 1.0), *ch(mtip, btip), a=1.0)
        place(cv, glowify(tspr('SOLO EL MÍNIMO', 'mono', 30, RED, 2), 10, RED, 0.7), ch(mtip, btip)[0] + lerp(10, -170, sst(50, 70, mtip)), ch(mtip, btip)[1] - 60, a=sst(49.0, 49.4, t))
    place(cv, tspr('Ejemplo ilustrativo: deuda de $1,000, 24 % anual', 'semi', 26, GRAY), W / 2, 1600, screen=True, a=ax)
    # contador HUD
    ca = sst(49.6, 50.0, t)
    if ca > 0:
        rect_screen(cv, 160, 540, 920, 760, (20, 12, 12), a=0.78 * ca, radius=28)
        place(cv, tspr('INTERESES PAGADOS', 'mono', 30, (190, 150, 146), 4), W / 2, 590, screen=True, a=ca)
        val = glowify(tspr(f'${itip:,.0f}', 'mono', 96, RED), 18, RED, 0.9)
        cd = sst(53.9, 54.3, t)
        place(cv, val, W / 2, 685, screen=True, a=ca * (1 - cd))
        if cd > 0:
            place(cv, glowify(tspr('CIENTOS DE DÓLARES', 'black', 62, RED, 1), 18, RED, 1.0), W / 2, 712, s=lerp(1.2, 1, eo(cd)) * 0.95, screen=True, a=ca * cd)
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.22, beamang=-80, beampos=0.5, vig=0.7, sat=1.0)

# --- escena 7 (cliente favorito)
def scene7(cv, t):
    slow = lerp(1.0, 0.35, sst(57.6, 57.9, t))
    tt = 56.5 + (t - 56.5) * 0.5
    setcam(tt, 0, lerp(80, 0, eio(seg(t, 56.5, 61.7))), lerp(0.98, 1.10, eio(seg(t, 56.5, 61.9))), hh=0.6)
    draw_bg(cv, 'dark')
    draw_particles(cv, tt, True, False)
    on = sst(56.6, 57.0, t); hit = sst(57.70, 57.8, t)
    # banco al fondo
    place(cv, soft_disc(300, 120, GREEN, 1.0), 0, -620, d=0.6, a=0.10 + 0.12 * hit)
    place(cv, blurred(bank_sprite((60, 64, 61)), 3), 0, -640, s=1.0, d=0.6, a=0.9 * on)
    # foco de luz
    sp = spot_sprite()
    place(cv, sp, 0, -350, s=1.0, a=0.45 * on + 0.35 * hit, d=0.95)
    place(cv, soft_ellipse(900, 220, 60, (255, 250, 235), 1.0), 0, 330, a=0.10 * on + 0.10 * hit)
    # símbolos $ subiendo
    if t > 58.6:
        for k in range(14):
            st = 58.6 + k * 0.22
            if t < st: continue
            u = (t - st) / 1.9
            if u > 1: continue
            x = (k * 97 % 520) - 260; x = lerp(x, 0, eio(u)); y = lerp(-80, -600, eio(u))
            place(cv, glowify(tspr('$', 'mono', 90, GREEN), 12, GREEN, 0.8), x, y, s=lerp(1.0, 0.35, u), a=math.sin(u * math.pi) * 0.95, d=lerp(1.0, 0.65, u))
    c = client_card()
    place(cv, c, 0, 80 + 12 * math.sin(tt * 1.2), s=lerp(1.08, 1.0, eo(seg(t, 56.6, 57.9))), rot=-1.5 + 1.0 * math.sin(tt * 0.7), a=on)
    tg = sst(59.36, 59.5, t)
    if tg > 0:
        tspr_ = glowify(tag_sprite('PAGA EL MÍNIMO TODOS LOS MESES', RED, WHITE, 32), 16, RED, 0.8)
        place(cv, tspr_, 0, 80 + 240, s=lerp(1.6, 1.0, ei(seg(t, 59.36, 59.5))), rot=-3, a=tg)
    draw_particles(cv, tt, True, True)
    return dict(dark=True, beam=0.0, beamang=-90, beampos=0.5, vig=0.78, sat=1.0)

@functools.lru_cache(None)
def spot_sprite():
    w, h = 1100, 1400
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    half = 60 + (yy / h) * 420
    a = np.clip(1 - np.abs(xx - w / 2) / half, 0, 1) ** 1.6 * (0.35 + 0.65 * (yy / h)) * np.clip(yy / 120, 0, 1)
    img = np.dstack([np.full((h, w), 255), np.full((h, w), 250), np.full((h, w), 232), a * 160]).astype(np.uint8)
    return Image.fromarray(img, 'RGBA').filter(ImageFilter.GaussianBlur(8))

# --- escena 8 (buena noticia)
def scene8(cv, t):
    pB = sst(65.2, 65.7, t); pC = sst(67.95, 68.35, t)
    setcam(t, 0, lerp(0, 40, pC), lerp(1.0, 1.08, sst(61.7, 65.3, t)) * lerp(1, 0.96, pB), hh=1.0)
    draw_bg(cv, 'dawn')
    draw_particles(cv, t, False, False, col=(150, 190, 160))
    # calendario
    ca = sst(61.95, 62.5, t) * (1 - pC)
    if ca > 0:
        cy = lerp(60, -330, eio(pB)); cs = lerp(0.98, 0.55, eio(pB)); cd = lerp(1.0, 0.8, pB)
        spr = calendar_sprite() if pB < 0.5 else blurred(calendar_sprite(), 4)
        place(cv, spr, 0, cy + lerp(80, 0, eo(seg(t, 61.95, 62.6))), s=cs, rot=lerp(-3, -1, eo(seg(t, 61.95, 62.6))), a=ca * (1 - pB), d=cd)
        # días pagables
        hx, hy = cal_cell(15)
        circ = eo(seg(t, 64.45, 64.95))
        if circ > 0:
            Xc, Yc = scr(hx * cs, cy + hy * cs, cd); R_ = 46 * cs * CAM.z ** cd
            pts = [(Xc + R_ * math.cos(-math.pi / 2 + 2 * math.pi * k / 48 * circ), Yc + R_ * math.sin(-math.pi / 2 + 2 * math.pi * k / 48 * circ)) for k in range(49)]
            poly_aa(cv, pts, 7 * cs + 1, GREEN, glow=10, glow_strength=0.7, a=ca * (1 - pB))
        fl = sst(64.6, 64.95, t) * (1 - pB)
        if fl > 0:
            place(cv, glowify(tag_sprite('FECHA LÍMITE', GREEN, WHITE, 40), 16, GREEN, 0.6), 0, cy + 430, s=lerp(1.2, 1, eo(fl)), a=fl * ca)
        if 63.0 < t < 65.4:
            place(cv, tag_sprite('PAGA EL TOTAL ANTES DE:', INK, OFF, 30), 0, cy - 450, a=sst(63.1, 63.5, t) * (1 - pB))
    # check + $0
    if pB > 0 and pC < 1:
        a = pB * (1 - pC)
        u = seg(t, 65.35, 65.75)
        place(cv, soft_disc(220, 100, GREEN, 1.0), 0, -60, a=0.25 * a)
        place(cv, shape(240, 240, lambda dd, s: dd.ellipse((0, 0, 240 * s - 1, 240 * s - 1), fill=255), GREEN), 0, -60, s=eob(u) * 0.9 + 0.0001, a=a)
        ck = eo(seg(t, 65.55, 65.95))
        if ck > 0:
            P = [(-52, -60 + 2), (-14, -60 + 40), (58, -60 - 40)]
            L1 = math.dist(P[0], P[1]); L2 = math.dist(P[1], P[2]); Lt = (L1 + L2) * ck
            pts = [P[0]]
            if Lt <= L1: pts.append((lerp(P[0][0], P[1][0], Lt / L1), lerp(P[0][1], P[1][1], Lt / L1)))
            else: pts += [P[1], (lerp(P[1][0], P[2][0], (Lt - L1) / L2), lerp(P[1][1], P[2][1], (Lt - L1) / L2))]
            poly_aa(cv, [scr(px * 0.9, -60 + (py + 60) * 0.9) for px, py in pts], 22 * CAM.z, WHITE, a=a)
        z0 = seg(t, 65.75, 66.1)
        pulse = 1 + 0.06 * math.exp(-max(0, t - 66.44) / 0.25) * (t > 66.44)
        place(cv, glowify(tspr('$0', 'mono', 300, GREEN), 34, GREEN, 0.75), 0, 250, s=lerp(1.25, 1.0, eob(z0)) * pulse, a=a * eo(z0))
        place(cv, tspr('INTERESES', 'black', 84, INK, 3), 0, 450, a=a * sst(66.0, 66.4, t))
    # tarjeta que trabaja para ti
    if pC > 0:
        th = lerp(-200, 0, eo(seg(t, 68.0, 69.4))) + 6 * math.sin(t * 1.5)
        draw_card(cv, 0, -40, 0.72, th, refl=lerp(-0.4, 1.6, seg(t, 69.0, 70.6)), a=pC, shadow=0.25, tilt=-4)
        ar = eo(seg(t, 68.5, 69.3))
        if ar > 0:
            n = 40; pts = []
            for k in range(int(n * ar) + 1):
                u = k / n
                pts.append(scr(lerp(-380, 380, u), lerp(330, -330, u) + 150 * math.sin(u * math.pi) * 0 + 120 * (u - u * u) * 2))
            poly_aa(cv, pts, 18 * CAM.z, GREEN, glow=14, glow_strength=0.7)
            if ar > 0.9:
                (x1, y1), (x0, y0) = pts[-1], pts[-3]
                ang = math.atan2(y1 - y0, x1 - x0); L = 56 * CAM.z
                head = [(x1 + L * math.cos(ang), y1 + L * math.sin(ang)), (x1 + L * 0.8 * math.cos(ang + 2.3), y1 + L * 0.8 * math.sin(ang + 2.3)),
                        (x1 + L * 0.8 * math.cos(ang - 2.3), y1 + L * 0.8 * math.sin(ang - 2.3))]
                poly_aa(cv, head, 1, GREEN, fill=True)
        place(cv, tspr('LA TARJETA', 'black', 90, INK, 2), 0, 400, a=sst(68.2, 68.6, t))
        sp = tspr('TRABAJA PARA TI', 'black', 90, GREEN, 2)
        place(cv, glowify(sp, 14, GREEN, 0.35), 0, 510, s=lerp(1.12, 1, eo(seg(t, 68.84, 69.2))), a=sst(68.84, 69.1, t))
    draw_particles(cv, t, False, True, col=(170, 210, 180))
    return dict(dark=False, beam=0.55, beamang=-75, beampos=0.5, beamcol=(255, 236, 190), vig=0.28, sat=1.0)

# --- escena 9 (pregunta)
def scene9(cv, t):
    setcam(t, 0, 0, lerp(1.06, 1.0, eo(seg(t, 71.08, 72.0))) * lerp(1, 1.05, sst(72, 74.6, t)), hh=1.0)
    draw_bg(cv, 'light')
    draw_particles(cv, t, False, False)
    base = 360; bw = 300
    for side, col, lab in ((-1, GREEN, 'PAGO EL TOTAL'), (1, RED, 'PAGO EL MÍNIMO')):
        x = side * 230
        a = sst(71.2 + (0.25 if side > 0 else 0), 71.6 + (0.25 if side > 0 else 0), t)
        hgt = (420 + 70 * math.sin(t * 2.3 + (0 if side < 0 else 2.2)) * sst(72.0, 72.6, t)) * eo(seg(t, 71.3 + (0.3 if side > 0 else 0), 72.2 + (0.3 if side > 0 else 0)))
        X0, Y0 = scr(x - bw / 2, base - hgt); X1, Y1 = scr(x + bw / 2, base)
        rect_screen(cv, X0 + 8, Y0 + 26, X1 + 8, Y1 + 26, (0, 0, 0), a=0.10 * a, glow=0, radius=26)
        rect_screen(cv, X0, Y0, X1, Y1, col, a=a, glow=16, gs=0.45, radius=26)
        place(cv, tspr('?', 'mono', 120, WHITE), x, base - hgt + 90, a=a * sst(72.0, 72.4, t))
        place(cv, tspr(lab, 'black', 40, col, 1), x, base + 70, a=a)
    place(cv, shape(130, 130, lambda dd, s: dd.ellipse((0, 0, 130 * s - 1, 130 * s - 1), fill=255), INK), 0, 80, a=sst(71.5, 71.8, t))
    place(cv, tspr('VS', 'mono', 50, OFF), 0, 80, a=sst(71.5, 71.8, t))
    u = seg(t, 73.32, 73.6)
    if u > 0:
        tg = tag_sprite('DÍMELO EN LOS COMENTARIOS', INK, OFF, 40, 'black')
        place(cv, shadowed(tg, 20, 14, 0.25), 0, 590, s=lerp(1.3, 1.0, eob(u)), a=eo(u))
        place(cv, comment_icon(), -tg.width / 2 - 20, 520, s=eob(seg(t, 73.45, 73.75)), rot=-10)
    draw_particles(cv, t, False, True)
    return dict(dark=False, beam=0.3, beamang=-60, beampos=0.45, vig=0.3, sat=1.0)

@functools.lru_cache(None)
def comment_icon():
    return shape(110, 100, lambda dd, s: (dd.rounded_rectangle((0, 0, 110 * s - 1, 76 * s), radius=24 * s, fill=255), dd.polygon([(24 * s, 70 * s), (24 * s, 100 * s - 1), (54 * s, 70 * s)], fill=255)), GREEN)

# --- escena 10 (frase final)
FINAL_LINES = [[('PORQUE', 76.50), ('EL', 76.68), ('DINERO', 76.80)], [('QUE', 77.04), ('NO', 77.22), ('ENTIENDES', 77.32)],
               [('TERMINA', 77.92)], [('CONTROLÁNDOTE', 78.48)], [('A', 79.28), ('TI.', 79.36)]]
def scene10(cv, t):
    setcam(t, 0, 0, lerp(1.0, 1.08, eio(seg(t, 74.6, 79.8))), hh=0.8)
    draw_bg(cv, 'dark')
    draw_particles(cv, t, True, False)
    mv = eio(seg(t, 76.3, 76.9))
    la = sst(74.65, 75.1, t)
    # bloque de marca
    ly = lerp(-150, -640, mv); ls = lerp(1.0, 0.5, mv)
    place(cv, tspr('SÍGUEME EN', 'mono', 40, (170, 172, 168), 8), 0, ly - 330 * ls, s=ls, a=la * (1 - mv))
    place(cv, glowify(logo_icon(True, 320), 20, GREEN, 0.25), 0, ly - 90 * ls, s=ls * lerp(0.9, 1.0, eo(seg(t, 74.65, 75.3))), a=la)
    dn = tspr('DINERO', 'black', 150, OFF, 4); sf = tspr('SIN FILTRO', 'bold', 52, OFF, 26)
    place(cv, dn, 0, ly + 170 * ls, s=ls, a=sst(75.2, 75.6, t))
    place(cv, sf, 0, ly + 280 * ls, s=ls, a=sst(75.4, 75.8, t))
    # frase palabra por palabra
    y0 = -230; lh = 112
    for li, line in enumerate(FINAL_LINES):
        kind = 'black'; size = 84
        col = OFF if li < 3 else GREEN
        words = [w for w, _ in line]
        full = ' '.join(words); f = font(kind, size); tot = f.getlength(full)
        x = -tot / 2
        for w_, ts in line:
            wl = f.getlength(w_)
            u = seg(t, ts, ts + 0.28)
            if u > 0:
                sp = tspr(w_, kind, size, col)
                fl = math.exp(-max(0, t - ts) / 0.45)
                g = glowify(sp, 18, GREEN, 0.35 + 0.65 * fl) if (li >= 3 or fl > 0.05) else sp
                if u < 1:
                    place(cv, blurred(sp, 8 * (1 - u)), x + wl / 2, y0 + li * lh + 30 * (1 - eo(u)), a=eo(u) * 0.8)
                place(cv, g, x + wl / 2, y0 + li * lh + 30 * (1 - eo(u)), a=eo(u))
            x += wl + f.getlength(' ')
    draw_particles(cv, t, True, True)
    return dict(dark=True, beam=0.3, beamang=-70, beampos=0.5, vig=0.6, sat=1.0)

SCENES = [(0.0, scene1), (10.68, scene2), (13.50, scene3), (16.36, scene4), (27.40, scene5), (42.22, scene6),
          (56.50, scene7), (61.70, scene8), (71.08, scene9), (74.60, scene10)]
XFADES = {61.70: 0.55, 74.60: 0.40}
def scene_at(t):
    idx = 0
    for i, (st, fn) in enumerate(SCENES):
        if t >= st: idx = i
    return idx

# ------------------------------------------------------------------ subtítulos
SUBS = [(0.00, '¿Te has preguntado'), (0.82, 'por qué el *banco*'), (1.92, 'te da una *tarjeta*'), (2.72, '*de crédito* tan fácil?'),
        (4.88, '¿Te llaman,'), (5.72, 'te mandan cartas,'), (6.90, 'te la ofrecen'), (7.54, 'en la caja del supermercado?'),
        (9.18, '¿Será que son'), (9.88, 'muy *generosos?*'), (11.30, None), (11.92, 'te lo explico *sin filtro.*'),
        (13.62, 'El banco gana dinero'), (14.52, 'con tu tarjeta'), (15.34, 'de *dos maneras.*'),
        (16.44, 'La primera,'), (17.20, 'cada vez que pagas'), (18.12, 'en una tienda,'), (18.84, 'la tienda le deja al banco'),
        (20.20, 'una pequeña *comisión,*'), (21.44, 'más o menos'), (21.94, '*2 o 3 centavos*'), (23.20, 'de cada dólar.'),
        (24.10, 'Poquito,'), (24.84, 'pero multiplicado'), (25.94, 'por *millones* de compras al día.'),
        (27.44, 'Pero el verdadero negocio'), (29.00, 'es la segunda:'), (30.50, '^los intereses.^'),
        (31.72, 'Si no pagas el total'), (32.60, 'a fin de mes,'), (33.52, 'el banco te cobra ^intereses^'), (34.74, 'sobre lo que ^debes.^'),
        (35.82, 'Y en muchas tarjetas'), (36.82, 'eso pasa del ^20 %^'), (38.32, '^al año.^'),
        (39.28, 'En algunos países'), (40.04, 'de Latinoamérica,'), (41.30, '^mucho más.^'),
        (42.28, 'Y aquí viene'), (42.98, '^la trampa:^'), (43.78, '^el pago mínimo.^'),
        (45.02, 'Parece cómodo,'), (45.82, '¿verdad?'), (46.24, 'Pagas poquito y listo.'),
        (47.82, 'Pero si solo pagas'), (48.84, '^el mínimo,^'), (49.58, 'una ^deuda^ de mil dólares'), (50.76, 'puede tardar años'), (52.02, 'en desaparecer'),
        (52.84, 'y terminas pagando'), (53.90, '^cientos de dólares extra^'), (55.32, 'solo en ^intereses.^'),
        (56.54, '¿Sabes quién es'), (57.62, 'el *cliente favorito*'), (58.56, 'del banco?'), (59.36, 'El que paga ^el mínimo^'), (60.44, 'todos los meses.'),
        (61.98, '*La buena noticia:*'), (63.04, 'si pagas *el total*'), (63.84, 'antes de la *fecha límite,*'),
        (65.38, 'normalmente no pagas'), (66.44, '*ni un centavo* de intereses.'),
        (68.10, 'Ahí la tarjeta'), (68.84, '*trabaja para ti,*'), (69.86, 'y no tú para ella.'),
        (71.16, '¿Y tú?'), (71.66, '¿Pagas *el total*'), (72.34, 'o ^el mínimo?^'), (73.32, '*Dímelo* en los comentarios.'), (74.60, None)]

WORDS = json.load(open(os.path.join(ASSETS, 'words.json')))
def sub_end(i):
    st = SUBS[i][0]; nx = SUBS[i + 1][0] if i + 1 < len(SUBS) else DUR
    ends = [b for a, b, _ in WORDS if st - 0.01 <= a < nx - 0.01]
    e = (max(ends) + 0.35) if ends else nx
    return min(e, nx)

def parse_markup(txt):
    out = []; mode = None; buf = ''
    for ch_ in txt:
        if ch_ in '*^':
            if buf: out.append((buf, mode)); buf = ''
            mode = None if mode == ch_ else ch_
        else: buf += ch_
    if buf: out.append((buf, mode))
    return out

@functools.lru_cache(None)
def sub_sprite(i, dark):
    txt = SUBS[i][1].upper()
    base = OFF if dark else INK
    cmap = {None: base, '*': GREEN, '^': RED}
    parts = parse_markup(txt)
    words = []
    for s, m in parts:
        for k, wd in enumerate(s.split(' ')):
            if wd == '' :
                continue
            words.append((wd, m))
    f = font('black', 76); maxw = 940
    lines = [[]]; cur = 0
    for wd, m in words:
        wl = f.getlength(wd + ' ')
        if lines[-1] and cur + wl > maxw: lines.append([]); cur = 0
        lines[-1].append((wd, m)); cur += wl
    imgs = []
    for ln in lines:
        segs = []
        for k, (wd, m) in enumerate(ln):
            segs.append((wd + (' ' if k < len(ln) - 1 else ''), cmap[m]))
        imgs.append(rich_line(segs, 'black', 76))
    lh = 88; wmax = max(im.width for im in imgs); hh = lh * (len(imgs) - 1) + imgs[0].height
    out = Image.new('RGBA', (wmax, hh), (0, 0, 0, 0))
    for k, im in enumerate(imgs): out.alpha_composite(im, ((wmax - im.width) // 2, k * lh))
    bb = out.getbbox(); out = out.crop((bb[0] - 4, bb[1] - 4, bb[2] + 4, bb[3] + 4))
    p = 40; o = padimg(out, p); a = o.getchannel('A')
    if dark:
        sh = blur_L(a, 14).point([int(v * 0.85) for v in range(256)]); sh2 = Image.new('L', o.size, 0); sh2.paste(sh, (0, 6))
        res = Image.alpha_composite(colorize(sh2, (0, 0, 0)), o)
    else:
        halo = blur_L(a, 18).point([min(255, int(v * 1.6)) for v in range(256)])
        res = Image.alpha_composite(colorize(halo, (250, 249, 245)), Image.alpha_composite(colorize(blur_L(a, 10).point([int(v * .28) for v in range(256)]), (0, 0, 0)), o))
    return res

def draw_subs(cv, t, dark):
    for i, (st, txt) in enumerate(SUBS):
        if txt is None: continue
        en = sub_end(i)
        if st <= t < en:
            u = seg(t, st, st + 0.14)
            sp = sub_sprite(i, dark)
            a = eo(u) * (1 - seg(t, en - 0.08, en))
            place(cv, sp, W / 2, 330 + 10 * (1 - eo(u)), s=lerp(0.92, 1.0, eob(u)), screen=True, a=a)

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

LEAKS = [13.50, 27.40, 31.55, 47.70, 61.90, 65.40, 74.60]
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

FLASHES = [(11.30, 0.55), (42.98, 0.55), (57.72, 0.35), (30.50, 0.18), (65.40, 0.15)]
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

ZOOMS = [(31.55, 1.0), (47.70, 1.0)]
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
    if scene_idx != 9:
        draw_subs(img, t, dark)
    d = ImageDraw.Draw(img)
    p = t / DUR
    d.rectangle((0, 0, W, 9), fill=(255, 255, 255, 40) if dark else (0, 0, 0, 22))
    rect_screen(img, 0, 0, W * p, 9, GREEN, glow=6, gs=0.8)
    if scene_idx != 9 or t < 74.8:
        la = 1.0 if scene_idx != 9 else 1 - seg(t, 74.6, 74.8)
        lg = logo_badge(dark)
        place(img, lg, 44 + lg.width / 2, 1800, screen=True, a=0.92 * la)
    arr = np.asarray(img.convert('RGB')).astype(np.float32)
    fl = flash_amt(t)
    if fl > 0: arr = arr * (1 - fl) + 255 * fl
    # fundido final a blanco hueso
    fo = sst(79.45, DUR - 1 / FPS, t)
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
