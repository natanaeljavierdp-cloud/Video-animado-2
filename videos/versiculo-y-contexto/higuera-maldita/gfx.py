"""Primitivas 2D: pinceles supersampleados, sprites con transformación afín, texto."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FW, FH, FPS = 1080, 1920, 30
LW, LH = 1296, 2304          # capas 1.2x para mover la cámara
OX, OY = 108, 192            # origen de coordenadas del mundo dentro de una capa
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50)
GOLD_L = (196, 158, 86); GOLD_P = (232, 214, 170); PARCH = (238, 230, 212)
GREEN_D = (58, 88, 56); GREEN = (86, 122, 70); GREEN_L = (128, 160, 92); GREEN_XL = (160, 186, 112)
TRUNK = (96, 80, 66); TRUNK_D = (66, 54, 46)
GRAY = (156, 150, 140); GRAY_D = (112, 106, 98); GRAY_L = (190, 184, 172)

FD = "/usr/share/fonts/opentype/inter/"
FL = "/usr/share/fonts/truetype/liberation/"
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        path = {"black": FD + "Inter-Black.otf", "xbold": FD + "Inter-ExtraBold.otf", "bold": FD + "Inter-Bold.otf",
                "semi": FD + "Inter-SemiBold.otf", "serifb": FL + "LiberationSerif-Bold.ttf",
                "serifi": FL + "LiberationSerif-Italic.ttf", "serifbi": FL + "LiberationSerif-BoldItalic.ttf",
                "serif": FL + "LiberationSerif-Regular.ttf"}[name]
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

class Pen:
    """Dibujo supersampleado (k=2). Coordenadas de mundo; ox/oy desplazan dentro del lienzo."""
    def __init__(s, w, h, k=2, ox=0, oy=0):
        s.w, s.h, s.k, s.ox, s.oy = w, h, k, ox, oy
        s.im = Image.new("RGBA", (int(w * k), int(h * k)), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def P(s, x, y): return ((x + s.ox) * s.k, (y + s.oy) * s.k)
    def W(s, w): return max(1, int(round(w * s.k)))
    def poly(s, pts, fill=None, outline=None, width=0):
        s.d.polygon([s.P(*p) for p in pts], fill=fill)
        if outline and width:
            q = [s.P(*p) for p in pts]; s.d.line(q + [q[0]], fill=outline, width=s.W(width), joint="curve")
    def line(s, pts, fill, width, curve=True):
        s.d.line([s.P(*p) for p in pts], fill=fill, width=s.W(width), joint="curve" if curve else None)
        if curve and len(pts) >= 2:
            r = width * s.k / 2
            for p in (pts[0], pts[-1]):
                x, y = s.P(*p); s.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    def ell(s, cx, cy, rx, ry=None, fill=None, outline=None, width=0):
        ry = rx if ry is None else ry
        a, b = s.P(cx - rx, cy - ry); c, d = s.P(cx + rx, cy + ry)
        s.d.ellipse([a, b, c, d], fill=fill, outline=outline, width=s.W(width) if outline else 0)
    def rect(s, x0, y0, x1, y1, fill=None, outline=None, width=0, r=0):
        a, b = s.P(x0, y0); c, d = s.P(x1, y1)
        if r: s.d.rounded_rectangle([a, b, c, d], radius=r * s.k, fill=fill, outline=outline, width=s.W(width) if outline else 0)
        else: s.d.rectangle([a, b, c, d], fill=fill, outline=outline, width=s.W(width) if outline else 0)
    def arc(s, cx, cy, rx, ry, a0, a1, fill, width):
        a, b = s.P(cx - rx, cy - ry); c, d = s.P(cx + rx, cy + ry)
        s.d.arc([a, b, c, d], a0, a1, fill=fill, width=s.W(width))
    def text(s, x, y, txt, f, fill, anchor="mm"):
        ff = ImageFont.truetype(f.path, int(f.size * s.k))
        s.d.text(s.P(x, y), txt, font=ff, fill=fill, anchor=anchor)
    def dashed_circle(s, cx, cy, r, fill, width, n=16):
        for i in range(n):
            a0 = 360 / n * i; s.arc(cx, cy, r, r, a0, a0 + 360 / n * 0.55, fill, width)
    def done(s):
        return s.im.convert("RGBa").resize((int(s.w), int(s.h)), Image.LANCZOS)

def layer_pen(): return Pen(LW, LH, 2, OX, OY)

def to_rgba_a(img):  # cualquier RGBA -> RGBa (premultiplicado)
    return img.convert("RGBa")

_scache = {}
def draw_sprite(dst, spr, ax, ay, X, Y, sc=1.0, rot=0.0, alpha=1.0, key=None):
    """Pega spr (RGBa) con su ancla (ax,ay) en (X,Y) del cuadro, escala sc, rotación rot (grados)."""
    if alpha <= 0.004 or sc <= 0.002: return
    if sc < 0.7 and key is not None:   # pre-reducción con Lanczos para evitar aliasing
        q = max(0.05, round(sc / 0.05) * 0.05); ck = (key, q)
        if ck not in _scache:
            _scache[ck] = spr.resize((max(1, int(spr.width * q)), max(1, int(spr.height * q))), Image.LANCZOS)
        spr2 = _scache[ck]; fx = spr2.width / spr.width; fy = spr2.height / spr.height
        spr, ax, ay, sc = spr2, ax * fx, ay * fy, sc / fx
    w, h = spr.size
    c = math.cos(math.radians(rot)); s = math.sin(math.radians(rot))
    xs, ys = [], []
    for u, v in ((0, 0), (w, 0), (0, h), (w, h)):
        dx, dy = (u - ax) * sc, (v - ay) * sc
        xs.append(X + c * dx - s * dy); ys.append(Y + s * dx + c * dy)
    x0 = max(0, int(math.floor(min(xs)))); y0 = max(0, int(math.floor(min(ys))))
    x1 = min(dst.width, int(math.ceil(max(xs))) + 1); y1 = min(dst.height, int(math.ceil(max(ys))) + 1)
    if x1 <= x0 or y1 <= y0: return
    a = c / sc; b = s / sc; d = -s / sc; e = c / sc
    cc = ax + a * (x0 - X) + b * (y0 - Y); ff = ay + d * (x0 - X) + e * (y0 - Y)
    rs = Image.BILINEAR if w * h > 1500000 else Image.BICUBIC
    im = spr.transform((x1 - x0, y1 - y0), Image.AFFINE, (a, b, cc, d, e, ff), resample=rs).convert("RGBA")
    if alpha < 0.999:
        r, g, bb, al = im.split(); al = al.point(lambda v: int(v * alpha)); im = Image.merge("RGBA", (r, g, bb, al))
    dst.alpha_composite(im, (x0, y0))

class Cam:
    def __init__(s, z=1.0, fx=540, fy=960, shake=(0, 0)): s.z, s.fx, s.fy, s.sh = z, fx, fy, shake
    def map(s, x, y, p=1.0):
        ze = s.z ** p; fxp = 540 + (s.fx - 540) * p; fyp = 960 + (s.fy - 960) * p
        return 540 + (x - fxp) * ze + s.sh[0], 960 + (y - fyp) * ze + s.sh[1], ze

def put_layer(dst, L, cam, p, alpha=1.0, key=None):
    X, Y, ze = cam.map(540, 960, p)
    draw_sprite(dst, L, LW / 2, LH / 2, X, Y, ze, 0, alpha, key)

def put(dst, spr, ax, ay, wx, wy, cam, p=1.0, sc=1.0, rot=0.0, alpha=1.0, key=None):
    X, Y, ze = cam.map(wx, wy, p)
    draw_sprite(dst, spr, ax, ay, X, Y, ze * sc, rot, alpha, key)

def text_sprite(txt, f, fill, stroke=0, stroke_fill=None, pad=12):
    bb = f.getbbox(txt, stroke_width=stroke)
    w = bb[2] - bb[0] + 2 * pad; h = bb[3] - bb[1] + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im.convert("RGBa")

def rich_sprite(segs, f, pad=12, space=None):
    """segs: [(texto, color)] en una línea."""
    parts = [text_sprite(t, f, c, pad=0) for t, c in segs]
    asc, desc = f.getmetrics()
    w = sum(f.getlength(t) for t, _ in segs) + 2 * pad; h = asc + desc + 2 * pad
    im = Image.new("RGBA", (int(w) + 2, int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = pad
    for t, c in segs:
        d.text((x, pad), t, font=f, fill=c); x += f.getlength(t)
    return im.convert("RGBa")

def glow_of(spr, radius, color, strength=1.0):
    a = np.asarray(spr.convert("RGBA"))[..., 3].astype(np.float32)
    pad = radius * 3
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.float32); big[pad:-pad, pad:-pad] = a
    g = Image.fromarray(big.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    ga = (np.asarray(g).astype(np.float32) * strength).clip(0, 255).astype(np.uint8)
    out = np.zeros(ga.shape + (4,), np.uint8); out[..., :3] = color; out[..., 3] = ga
    return Image.fromarray(out, "RGBA").convert("RGBa"), pad

def vgrad(stops, w=LW, h=LH, oy=OY):
    """degradado vertical: stops = [(y_mundo, (r,g,b)), ...]"""
    ys = np.arange(h) - oy
    cols = np.zeros((h, 3), np.float32)
    yv = [s[0] for s in stops]
    for ch in range(3):
        cols[:, ch] = np.interp(ys, yv, [s[1][ch] for s in stops])
    img = np.repeat(cols[:, None, :], w, 1)
    a = np.full((h, w, 1), 255, np.float32)
    return Image.fromarray(np.concatenate([img, a], 2).astype(np.uint8), "RGBA").convert("RGBa")

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def back(x):
    x = min(1, max(0, x)); c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x
def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
