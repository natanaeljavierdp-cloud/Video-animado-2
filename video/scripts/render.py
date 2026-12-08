"""Versiculo y Contexto - ¿Podriamos convertir el agua en vino? (Juan 2:1-11)
Animacion 2D programada (Pillow + numpy). Todo dibujado con vectores a 2x y reducido (antialias)."""
import json, math, sys, os
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, SS, FPS = 1080, 1920, 2, 30
D = os.environ.get('VC_DIR', '.')
MAIN = 89.3
NF = int(round(MAIN * FPS))

CREAM = (247, 244, 236); NIGHT = (14, 26, 43); GOLD = (154, 116, 50); GOLDL = (214, 172, 92)
WINE = (122, 30, 44); WINEL = (168, 52, 70); WATER = (70, 120, 170); WATERL = (196, 222, 240)
STONE = (229, 217, 193); STONED = (200, 184, 154); RED = (204, 92, 84); PAPER2 = (238, 230, 212)
F_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
F_XB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
F_SERIF = '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf'

def A(c, a): return (c[0], c[1], c[2], int(max(0, min(1, a)) * 255))
def mix(c1, c2, k): k = max(0, min(1, k)); return tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))
def cl(x, a=0., b=1.): return max(a, min(b, x))
def pr(t, a, b): return cl((t - a) / (b - a))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def eob(x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def eo(x): x = cl(x); return 1 - (1 - x) ** 3

@lru_cache(None)
def font(path, size): return ImageFont.truetype(path, size)

@lru_cache(None)
def glow_img(r, col, a10):
    n = 2 * r + 1; y, x = np.mgrid[-r:r + 1, -r:r + 1] / r
    d2 = x * x + y * y
    al = np.exp(-d2 * 3.2) * (d2 < 1) * (a10 / 20)
    arr = np.zeros((n, n, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = (np.clip(al, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')

def ok(c): return c is not None and (len(c) < 4 or c[3] > 0)
def nz(c): return c if ok(c) else None

class V:
    def __init__(s, img):
        s.img = img; s.d = ImageDraw.Draw(img, 'RGBA'); s.set()
    def set(s, dx=0, dy=0, sc=1, cx=540, cy=960):
        s.tf = (dx, dy, sc, cx, cy)
    def P(s, x, y):
        dx, dy, sc, cx, cy = s.tf
        return (((x - cx) * sc + cx + dx) * SS, ((y - cy) * sc + cy + dy) * SS)
    def S(s, v): return v * s.tf[2] * SS
    def wd(s, w): return max(1, int(round(s.S(w))))
    def line(s, pts, col, w=3):
        if not ok(col): return
        s.d.line([s.P(*p) for p in pts], fill=col, width=s.wd(w), joint='curve')
        if len(pts) and w >= 2:
            for p in (pts[0], pts[-1]):
                X, Y = s.P(*p); r = s.S(w) / 2
                s.d.ellipse([X - r, Y - r, X + r, Y + r], fill=col)
    def poly(s, pts, fill=None, outline=None, w=3):
        fill, outline = nz(fill), nz(outline)
        P = [s.P(*p) for p in pts]
        if fill is not None: s.d.polygon(P, fill=fill)
        if outline is not None: s.d.line(P + [P[0], P[1]], fill=outline, width=s.wd(w), joint='curve')
    def circle(s, x, y, r, fill=None, outline=None, w=3):
        fill, outline = nz(fill), nz(outline)
        if fill is None and outline is None: return
        X, Y = s.P(x, y); R = s.S(r)
        if R < 0.5: return
        s.d.ellipse([X - R, Y - R, X + R, Y + R], fill=fill, outline=outline, width=s.wd(w) if outline else 0)
    def ell(s, x, y, rx, ry, fill=None, outline=None, w=3):
        fill, outline = nz(fill), nz(outline)
        if fill is None and outline is None: return
        X, Y = s.P(x, y); RX, RY = s.S(rx), s.S(ry)
        if RX < 0.5 or RY < 0.5: return
        s.d.ellipse([X - RX, Y - RY, X + RX, Y + RY], fill=fill, outline=outline, width=s.wd(w) if outline else 0)
    def arc(s, x, y, r, a0, a1, col, w=3):
        if not ok(col): return
        X, Y = s.P(x, y); R = s.S(r)
        s.d.arc([X - R, Y - R, X + R, Y + R], a0, a1, fill=col, width=s.wd(w))
    def rrect(s, x0, y0, x1, y1, r, fill=None, outline=None, w=3):
        fill, outline = nz(fill), nz(outline)
        if fill is None and outline is None: return
        a = s.P(x0, y0); b = s.P(x1, y1)
        s.d.rounded_rectangle([a[0], a[1], b[0], b[1]], radius=s.S(r), fill=fill, outline=outline, width=s.wd(w) if outline else 0)
    def rect(s, x0, y0, x1, y1, fill):
        if not ok(fill): return
        a = s.P(x0, y0); b = s.P(x1, y1); s.d.rectangle([a[0], a[1], b[0], b[1]], fill=fill)
    def text(s, x, y, txt, size, col, path=F_BLACK, anchor='mm', stroke=0, scol=None):
        if not ok(col): return
        X, Y = s.P(x, y); sz = max(4, int(round(s.S(size))))
        s.d.text((X, Y), txt, font=font(path, sz), fill=col, anchor=anchor,
                 stroke_width=int(round(s.S(stroke))) if stroke else 0, stroke_fill=scol)
    def tw(s, txt, size, path=F_BLACK):
        return font(path, int(size * 4)).getlength(txt) / 4
    def glow(s, x, y, r, col, a=1.0):
        if a <= 0.01: return
        R = int(s.S(r) / 4) * 4
        if R < 4: return
        g = glow_img(R, col, int(round(cl(a, 0, 2) * 20)))
        X, Y = s.P(x, y)
        s.img.alpha_composite(g, (int(X - R), int(Y - R))) if (X - R >= 0 and Y - R >= 0 and X + R < s.img.width and Y + R < s.img.height) else s._gsafe(g, X - R, Y - R)
    def _gsafe(s, g, x0, y0):
        x0, y0 = int(x0), int(y0)
        cx0, cy0 = max(0, -x0), max(0, -y0)
        cx1, cy1 = min(g.width, s.img.width - x0), min(g.height, s.img.height - y0)
        if cx1 <= cx0 or cy1 <= cy0: return
        s.img.alpha_composite(g.crop((cx0, cy0, cx1, cy1)), (x0 + cx0, y0 + cy0))

def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out

# ------------------------------------------------------------------ fondos
def make_paper(base, seed=1):
    rng = np.random.default_rng(seed)
    h, w = H * SS, W * SS
    small = rng.standard_normal((h // 32, w // 32)).astype(np.float32)
    big = np.array(Image.fromarray(((small - small.min()) / (np.ptp(small)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    arr = np.zeros((h, w, 4), np.uint8)
    for c in range(3): arr[..., c] = np.clip(base[c] + (big - 0.5) * 7, 0, 255)
    arr[..., 3] = 255
    return Image.fromarray(arr, 'RGBA')
PAPER = make_paper(CREAM)
NIGHTBG = make_paper((16, 29, 48), 3)

# ------------------------------------------------------------------ objetos
def jar_profile(u, w):
    if u < 0.07: return w * 0.42
    if u < 0.12: return w * 0.33
    k = (u - 0.12) / 0.88
    return w * (0.33 + 0.19 * math.sin(math.pi * min(1, k * 1.1) ** 0.85))

def draw_jar(v, x, yb, w, h, mode='stone', liq=None, liq_level=0.0, top_col=None, top_glow=0, alpha=1.0):
    """Tinaja de piedra. yb = base. mode stone|sil. liq: color del liquido (corte), liq_level 0..1."""
    top = yb - h
    us = [i / 40 for i in range(41)]
    L = [(x - jar_profile(u, w), top + u * h) for u in us]
    R = [(x + jar_profile(u, w), top + u * h) for u in reversed(us)]
    body = L + R
    if mode == 'sil':
        fill = A(NIGHT, alpha); line = A(NIGHT, alpha)
    else:
        fill = A(STONE, alpha); line = A(NIGHT, alpha)
    if top_glow > 0 and top_col:
        v.glow(x, top - h * 0.02, w * 0.75, mix(top_col, GOLDL, 0.55), top_glow * alpha * 0.8)
    v.poly(body, fill=fill)
    if mode == 'stone':
        # sombra lateral
        sh = [(x + jar_profile(u, w) * 0.45, top + u * h) for u in us[3:]] + [(x + jar_profile(u, w), top + u * h) for u in reversed(us[3:])]
        v.poly(sh, fill=A(STONED, 0.55 * alpha))
    if liq is not None and liq_level > 0:
        u0 = 1 - liq_level * 0.85
        uu = [u0 + (1 - u0) * i / 30 for i in range(31)]
        lp = [(x - jar_profile(u, w) * 0.86, top + u * h - 2) for u in uu] + [(x + jar_profile(u, w) * 0.86, top + u * h - 2) for u in reversed(uu)]
        v.poly(lp, fill=A(liq, 0.92 * alpha))
        v.line([(x - jar_profile(u0, w) * 0.86, top + u0 * h), (x + jar_profile(u0, w) * 0.86, top + u0 * h)], A(CREAM, 0.6 * alpha), 2)
    v.poly(body, outline=line, w=2.6 if mode == 'stone' else 1)
    # bandas doradas
    for u in (0.3, 0.74):
        hw = jar_profile(u, w)
        pts = [(x - hw * math.cos(a), top + u * h + hw * 0.18 * math.sin(a)) for a in np.linspace(0, math.pi, 16)]
        v.line(pts, A(GOLD if mode == 'stone' else GOLDL, alpha * (1 if mode == 'stone' else 0.55)), 2.2)
    # boca
    tc = top_col if top_col else (STONED if mode == 'stone' else NIGHT)
    v.ell(x, top, w * 0.42, w * 0.11, fill=A(NIGHT if mode == 'sil' else STONED, alpha), outline=line, w=2)
    v.ell(x, top + 2, w * 0.33, w * 0.075, fill=A(tc, alpha))
    if top_glow > 0 and top_col:
        v.ell(x, top + 2, w * 0.25, w * 0.045, fill=A(mix(top_col, (255, 255, 255), 0.45), alpha * min(1, top_glow)))
    # asas
    for sgn in (-1, 1):
        hx = x + sgn * jar_profile(0.2, w)
        v.arc(hx + sgn * w * 0.04, top + 0.22 * h, w * 0.08, 90 + 90 * sgn if False else (-90 if sgn > 0 else 90), 90 if sgn > 0 else 270, line, 2.4)

def drop_pts(x, y, s):
    pts = bez((x, y - 1.25 * s), (x + 0.25 * s, y - 0.8 * s), (x + 0.95 * s, y - 0.35 * s), (x + 0.95 * s, y + 0.2 * s))
    pts += [(x + 0.95 * s * math.cos(a), y + 0.2 * s + 0.95 * s * math.sin(a)) for a in np.linspace(0, math.pi, 30)]
    pts += bez((x - 0.95 * s, y + 0.2 * s), (x - 0.95 * s, y - 0.35 * s), (x - 0.25 * s, y - 0.8 * s), (x, y - 1.25 * s))
    return pts

def draw_glass(v, x, y, s, level=0.62, liq=WINE, alpha=1.0, wave=0.0, glowa=0.0):
    """Copa. (x,y)=centro del borde. s=radio de la copa."""
    Hb = s * 1.25
    if glowa > 0: v.glow(x, y + Hb * 0.55, s * 2.6, GOLDL, glowa * alpha)
    bowl = [(x + s * math.cos(a), y + Hb * math.sin(a)) for a in np.linspace(0, math.pi, 48)]
    v.poly(bowl, fill=A((255, 253, 248), 0.55 * alpha))
    k = 1 - level
    a0 = math.asin(cl(k, 0, 0.999))
    lp = [(x + s * math.cos(a), y + Hb * math.sin(a)) for a in np.linspace(a0, math.pi - a0, 40)]
    yl = y + Hb * k
    hwl = s * math.cos(a0)
    top = [(x - hwl + 2 * hwl * i / 20, yl + math.sin(i / 20 * 6.28 + wave) * s * 0.025) for i in range(21)]
    v.poly(lp + top, fill=A(liq, 0.95 * alpha))
    v.ell(x, yl, hwl, s * 0.07, fill=A(mix(liq, (255, 255, 255), 0.25), 0.9 * alpha))
    # brillo
    hl = [(x - s * 0.72 * math.cos(a) , y + Hb * 0.9 * math.sin(a)) for a in np.linspace(0.25, 1.1, 12)]
    v.line(hl, A((255, 255, 255), 0.75 * alpha), 4)
    v.line(bowl, A(NIGHT, alpha), 3)
    v.ell(x, y, s, s * 0.1, outline=A(NIGHT, alpha), w=3)
    stem_y = y + Hb
    v.line([(x, stem_y), (x, stem_y + s * 1.05)], A(NIGHT, alpha), 4)
    v.ell(x, stem_y + s * 1.08, s * 0.62, s * 0.11, fill=A((255, 253, 248), 0.7 * alpha), outline=A(NIGHT, alpha), w=3)

# moleculas -------------------------------------------------------------
ATOMC = {'C': (NIGHT, CREAM), 'O': (RED, CREAM), 'H': ((252, 250, 245), NIGHT)}
ATOMR = {'C': 0.44, 'O': 0.4, 'H': 0.28}
def ring(n, r, a0=90, off=(0, 0)):
    return [(off[0] + r * math.cos(math.radians(a0 + 360 * i / n)), off[1] - r * math.sin(math.radians(a0 + 360 * i / n))) for i in range(n)]
def build_mols():
    M = {}
    M['agua'] = ([('O', 0, 0), ('H', -0.85, 0.62), ('H', 0.85, 0.62)], [(0, 1), (0, 2)])
    M['alcohol'] = ([('C', -0.7, 0), ('C', 0.7, 0), ('O', 1.55, -0.62), ('H', 2.35, -0.3),
                     ('H', -1.55, 0.05), ('H', -0.75, -0.95), ('H', -0.75, 0.95), ('H', 0.75, 0.95), ('H', 0.4, -0.92)],
                    [(0, 1), (1, 2), (2, 3), (0, 4), (0, 5), (0, 6), (1, 7), (1, 8)])
    rp = ring(6, 1.0, 90)
    at = [('O', *rp[0])] + [('C', *p) for p in rp[1:]]
    bd = [(i, (i + 1) % 6) for i in range(6)]
    for i in (2, 3, 4, 5):
        px, py = rp[i]; at.append(('O', px * 1.85, py * 1.85)); bd.append((i, len(at) - 1))
    px, py = rp[1]; at.append(('C', px * 1.9, py * 1.9)); bd.append((1, len(at) - 1))
    at.append(('O', px * 2.75, py * 2.4)); bd.append((len(at) - 2, len(at) - 1))
    M['azucar'] = (at, bd)
    M['acido'] = ([('C', -0.6, 0.1), ('C', 0.7, 0.1), ('O', 1.3, -0.75), ('O', 1.45, 0.9), ('H', 2.3, 0.85),
                   ('H', -1.45, 0.25), ('H', -0.6, -0.85), ('H', -0.7, 1.05)],
                  [(0, 1), (1, 2), (1, 3), (3, 4), (0, 5), (0, 6), (0, 7)])
    rp = ring(6, 1.0, 90)
    at = [('C', *p) for p in rp]; bd = [(i, (i + 1) % 6) for i in range(6)]
    at.append(('C', 0, -1.9)); bd.append((0, 6)); at.append(('O', 0.75, -2.55)); bd.append((6, 7))
    at.append(('O', -1.75, 1.0)); bd.append((2, 8))
    M['aroma'] = (at, bd)
    M['mini1'] = ([('C', 0, 0), ('O', 1.0, 0), ('H', -0.8, -0.5), ('H', -0.8, 0.5)], [(0, 1), (0, 2), (0, 3)])
    M['mini2'] = ([('C', -0.6, 0), ('C', 0.6, 0), ('O', 1.3, 0.6), ('H', -1.3, -0.5)], [(0, 1), (1, 2), (0, 3)])
    return M
MOLS = build_mols()

def draw_mol(v, name, x, y, u, rot=0.0, shown=None, alpha=1.0, cgold=0.0, pos_override=None, ghost=False, flash=None):
    atoms, bonds = MOLS[name]
    cr, sr = math.cos(rot), math.sin(rot)
    P = []
    for i, (e, ax, ay) in enumerate(atoms):
        X = x + (ax * cr - ay * sr) * u; Y = y + (ax * sr + ay * cr) * u
        if pos_override and i in pos_override: X, Y = pos_override[i]
        P.append((X, Y))
    vis = shown if shown is not None else [1.0] * len(atoms)
    if ghost:
        for (i, j) in bonds:
            v.line([P[i], P[j]], A(GOLD, 0.35 * alpha), 2)
        for i, (e, ax, ay) in enumerate(atoms):
            v.circle(*P[i], ATOMR[e] * u, outline=A(GOLD, 0.45 * alpha), w=2)
        return P
    for (i, j) in bonds:
        a = min(vis[i], vis[j])
        if a >= 0.9995:
            v.line([P[i], P[j]], A(NIGHT, alpha), max(2.5, u * 0.11))
    for i, (e, ax, ay) in enumerate(atoms):
        a = vis[i]
        if a <= 0: continue
        fc, tc = ATOMC[e]
        r = ATOMR[e] * u
        if e == 'C' and cgold > 0:
            fc = mix(fc, GOLD, cgold); v.glow(*P[i], r * 3.2, GOLDL, cgold * alpha)
        v.circle(*P[i], r, fill=A(fc, alpha * a), outline=A(NIGHT, alpha * a), w=2.2)
        v.circle(P[i][0] - r * 0.52, P[i][1] - r * 0.5, r * 0.14, fill=A((255, 255, 255), 0.35 * alpha * a))
        if u >= 34:
            v.text(P[i][0], P[i][1] + r * 0.04, e, r * 1.05, A(tc, alpha * a))
        if flash and flash[i] > 0:
            v.circle(*P[i], r * (1 + 1.2 * (1 - flash[i])), outline=A(GOLDL, flash[i] * alpha), w=3)
    return P

def nucleus(v, x, y, r, n=12, alpha=1.0, seed=0, jiggle=0.0, t=0.0):
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(n):
        a = i * 2.399; rr = r * 0.62 * math.sqrt((i + 0.5) / n)
        pts.append((x + rr * math.cos(a) + jiggle * math.sin(t * 40 + i), y + rr * math.sin(a) + jiggle * math.cos(t * 37 + i)))
    for i, p in enumerate(sorted(pts, key=lambda p: p[1])):
        c = GOLD if i % 2 == 0 else NIGHT
        v.circle(*p, r * 0.3, fill=A(c, alpha), outline=A(NIGHT, alpha), w=1.6)
        v.circle(p[0] - r * 0.09, p[1] - r * 0.09, r * 0.08, fill=A((255, 255, 255), 0.4 * alpha))

def figure(v, x, yb, h, col=NIGHT, alpha=1.0, arm=0.0, cup=False, jar=False):
    """Figura simple sin rostro: cabeza + tunica."""
    hr = h * 0.11
    v.circle(x, yb - h + hr, hr, fill=A(col, alpha))
    body = [(x - h * 0.08, yb - h + 2.1 * hr), (x + h * 0.08, yb - h + 2.1 * hr), (x + h * 0.2, yb), (x - h * 0.2, yb)]
    v.poly(body, fill=A(col, alpha))
    sx, sy = x + h * 0.07, yb - h + 2.5 * hr
    ang = math.radians(-20 - 110 * arm)
    ex, ey = sx + h * 0.3 * math.cos(ang), sy - h * 0.3 * math.sin(ang)
    v.line([(sx, sy), (ex, ey)], A(col, alpha), h * 0.055)
    if cup:
        v.poly([(ex - 9, ey - 26), (ex + 9, ey - 26), (ex + 5, ey - 8), (ex - 5, ey - 8)], fill=A(GOLD, alpha))
        v.line([(ex, ey - 8), (ex, ey)], A(GOLD, alpha), 3)
        v.glow(ex, ey - 20, 60, GOLDL, 0.8 * arm * alpha)

def star(v, x, y, r, t, alpha=1.0):
    v.glow(x, y, r * 2.6, GOLDL, 1.4 * alpha)
    v.glow(x, y, r * 1.7, (255, 214, 140), 1.2 * alpha)
    n = 18
    for i in range(n):
        a = i * 2 * math.pi / n + t * 0.15
        l = r * (1.28 + 0.12 * math.sin(t * 2 + i * 1.7))
        b = 2 * math.pi / n * 0.28
        v.poly([(x + r * 0.95 * math.cos(a - b), y + r * 0.95 * math.sin(a - b)), (x + l * math.cos(a), y + l * math.sin(a)),
                (x + r * 0.95 * math.cos(a + b), y + r * 0.95 * math.sin(a + b))], fill=A(GOLDL, 0.85 * alpha))
    v.circle(x, y, r, fill=A((236, 186, 96), alpha))
    v.circle(x, y, r * 0.82, fill=A((246, 206, 122), alpha))
    v.circle(x, y, r * 0.55, fill=A((252, 228, 170), alpha))
    for k in range(5):
        rr = r * (0.3 + 0.13 * k)
        v.arc(x, y, rr, (t * 30 * (1 if k % 2 else -1) + k * 50) % 360, (t * 30 * (1 if k % 2 else -1) + k * 50 + 120) % 360, A(GOLD, 0.35 * alpha), 2)

def counter_fmt(n):
    return f"{int(n):,}".replace(',', '.')

# ------------------------------------------------------------------ escenas
def cam(g, s0, ax=14, ay=10, zoom=0.05, dur=8.0, ph=0.0):
    k = pr(g, s0, s0 + dur)
    return (ax * math.sin(g * 0.45 + ph), ay * math.sin(g * 0.33 + ph * 1.7), 1 + zoom * sm(k))

def layer(v, c, depth):
    dx, dy, z = c
    v.set(dx * depth, dy * depth, 1 + (z - 1) * depth)

FREEZES = [(6.06, 9.0), (26.34, 27.1), (78.42, 79.3)]
def freeze_info(g):
    for a, b in FREEZES:
        if a <= g < b:
            return a, (g - a), 1 - sm(pr(g, b - 0.35, b))
    return None, 0, 0

# Escena 1 - gancho: tinajas en silueta, agua -> vino
JARS1 = [(330, 1175, 0.78), (540, 1165, 0.82), (750, 1175, 0.78), (240, 1345, 1.0), (540, 1360, 1.05), (840, 1345, 1.0)]
def sc1(v, g, ge):
    c = cam(g, 0, 16, 10, 0.07, 9.6)
    # cielo calido
    layer(v, c, 0.2)
    v.glow(540, 1020, 760, GOLDL, 0.9)
    v.glow(540, 1050, 420, (255, 226, 160), 0.9)
    # arcos lejanos (casa de la boda)
    layer(v, c, 0.45)
    for i, ax in enumerate((180, 540, 900)):
        pts = [(ax - 150, 1280), (ax - 150, 760)] + [(ax + 150 * math.cos(a), 760 - 150 * math.sin(a)) for a in np.linspace(math.pi, 0, 30)] + [(ax + 150, 760), (ax + 150, 1280)]
        v.line(pts, A(GOLD, 0.45), 2.4)
        v.line([(ax - 120, 1280), (ax - 120, 770)] + [(ax + 120 * math.cos(a), 770 - 120 * math.sin(a)) for a in np.linspace(math.pi, 0, 30)] + [(ax + 120, 770), (ax + 120, 1280)], A(GOLD, 0.22), 1.6)
    # guirnalda de luces
    gl = [(x, 560 + 50 * math.sin((x / 1080) * math.pi)) for x in range(-40, 1121, 20)]
    v.line(gl, A(GOLD, 0.5), 1.8)
    for i, x in enumerate(range(0, 1081, 90)):
        y = 560 + 50 * math.sin((x / 1080) * math.pi) + 10
        tw = 0.6 + 0.4 * math.sin(g * 3 + i)
        v.glow(x, y, 26, GOLDL, 0.9 * tw); v.circle(x, y, 5, fill=A((255, 236, 190), 1))
    # suelo
    layer(v, c, 0.8)
    v.line([(-40, 1430), (1120, 1430)], A(GOLD, 0.6), 2)
    # gran interrogacion en el freeze
    fa = sm(pr(g, 6.06, 6.6)) * (1 - sm(pr(g, 9.0, 9.5)))
    if fa > 0:
        layer(v, c, 0.3)
        v.text(540, 1000, '?', 620, A(GOLD, 0.16 * fa), F_SERIF)
    # tinajas
    layer(v, c, 1.0)
    for i, (x, yb, s) in enumerate(JARS1):
        tc0 = 1.15 + 0.17 * i
        k = sm(pr(ge, tc0, tc0 + 0.55))
        col = mix(WATER, WINEL, k)
        gl_a = 0.55 + 0.9 * math.exp(-((ge - tc0 - 0.3) / 0.35) ** 2) + 0.35 * k
        draw_jar(v, x, yb, 150 * s, 270 * s, 'sil', top_col=col, top_glow=gl_a)
        # destello dorado
        fl = math.exp(-((ge - tc0 - 0.3) / 0.25) ** 2)
        if fl > 0.02:
            topy = yb - 270 * s
            for j in range(8):
                a = j * math.pi / 4 + ge
                v.line([(x + 30 * math.cos(a) * s, topy + 30 * math.sin(a) * s), (x + (40 + 70 * fl) * math.cos(a) * s, topy + (40 + 70 * fl) * math.sin(a) * s)], A(GOLDL, fl), 3)
    # cita
    layer(v, c, 0.6)
    k = eo(pr(ge, 3.75, 4.4))
    if k > 0:
        y = 700 - 20 * (1 - k)
        v.text(540, y, 'Juan 2:1-11', 104, A(GOLD, k), F_SERIF)
        wl = 200 * k
        v.line([(540 - 250 - wl, y + 8), (540 - 250, y + 8)], A(GOLD, k), 2.5)
        v.line([(540 + 250, y + 8), (540 + 250 + wl, y + 8)], A(GOLD, k), 2.5)
        v.text(540, y + 78, 'LAS BODAS DE CANÁ', 34, A(NIGHT, k * 0.85), F_XB)

# Escena 2 - laboratorio
def flask(v, x, yb, s, liq=None, lv=0.4, t=0.0):
    pts = [(x - 0.18 * s, yb - s), (x - 0.18 * s, yb - 0.62 * s), (x - 0.55 * s, yb), (x + 0.55 * s, yb), (x + 0.18 * s, yb - 0.62 * s), (x + 0.18 * s, yb - s)]
    if liq:
        yl = yb - lv * 0.62 * s
        hw = 0.55 * s - (0.55 - 0.18) * s * (lv)
        v.poly([(x - hw, yl), (x + hw, yl), (x + 0.55 * s, yb), (x - 0.55 * s, yb)], fill=A(liq, 0.8))
        for i in range(4):
            ph = (t * 0.8 + i * 0.27) % 1
            v.circle(x + math.sin(i * 2.3 + t) * hw * 0.5, yb - ph * (yb - yl) - 4, 4 + i % 2 * 2, outline=A(CREAM, 0.8 * (1 - ph)), w=1.5)
    v.line(pts, A(NIGHT, 1), 3)
    v.line([(x - 0.24 * s, yb - s), (x + 0.24 * s, yb - s)], A(NIGHT, 1), 3)

def beaker(v, x, yb, w, h, liq=None, lv=0.5):
    if liq: v.rect(x - w / 2 + 3, yb - h * lv, x + w / 2 - 3, yb - 2, A(liq, 0.75))
    v.line([(x - w / 2 - 6, yb - h), (x - w / 2, yb - h + 8), (x - w / 2, yb), (x + w / 2, yb), (x + w / 2, yb - h)], A(NIGHT, 1), 3)
    for i in range(1, 5): v.line([(x - w / 2, yb - h * i / 5), (x - w / 2 + 14, yb - h * i / 5)], A(GOLD, 1), 2)

def sc2(v, g, ge):
    c = cam(g, 9.6, 18, 10, 0.06, 5)
    layer(v, c, 0.35)
    v.glow(760, 700, 500, GOLDL, 0.45)
    # estanteria trasera
    for yy in (720, 1020):
        v.line([(40, yy), (1040, yy)], A(GOLD, 0.7), 3)
        for x in range(80, 1040, 120):
            v.line([(x, yy), (x + 15, yy + 30)], A(GOLD, 0.4), 2)
    for i, x in enumerate(range(110, 1000, 95)):
        h = 70 + (i * 37) % 60
        v.rrect(x - 22, 720 - h, x + 22, 720, 8, outline=A(NIGHT, 0.45), w=2)
        if i % 2: v.rect(x - 18, 720 - h * 0.45, x + 18, 716, A(GOLD, 0.35))
    for i, x in enumerate(range(140, 1000, 140)):
        flask(v, x, 1020, 110 + 20 * (i % 2), liq=GOLDL if i % 3 == 0 else None, lv=0.35, t=g + i)
    # microscopio + matraz en primer plano
    layer(v, c, 1.0)
    v.line([(-20, 1440), (1100, 1440)], A(NIGHT, 0.8), 3)
    mx, my = 800, 1440
    v.poly([(mx - 90, my), (mx + 90, my), (mx + 90, my - 22), (mx - 90, my - 22)], outline=A(NIGHT, 1), w=3)
    v.line([(mx + 40, my - 22), (mx + 40, my - 230), (mx - 20, my - 300)], A(NIGHT, 1), 5)
    v.poly([(mx - 50, my - 330), (mx - 10, my - 360), (mx + 40, my - 270), (mx, my - 240)], outline=A(NIGHT, 1), w=3)
    v.line([(mx - 60, my - 130), (mx + 40, my - 130)], A(GOLD, 1), 4)
    v.circle(mx + 40, my - 180, 18, outline=A(GOLD, 1), w=3)
    flask(v, 560, 1440, 230, liq=WATERL, lv=0.45, t=g * 1.3)
    beaker(v, 380, 1440, 90, 140, liq=GOLDL, lv=0.4)
    # cientifico (silueta simple)
    figure(v, 200, 1440, 330, NIGHT, 1.0, arm=0.25 + 0.08 * math.sin(g * 2))
    # tarjeta de texto
    k = eob(pr(ge, 12.45, 12.9))
    if k > 0:
        layer(v, (c[0] * 0.3, c[1] * 0.3, 1), 1)
        y = 560 + 30 * (1 - k)
        v.rrect(120, y - 70, 960, y + 150, 26, fill=A(CREAM, 0.94 * cl(k)), outline=A(GOLD, cl(k)), w=3)
        v.text(540, y - 10, 'DESDE EL PUNTO DE VISTA', 52, A(NIGHT, cl(k)))
        k2 = eob(pr(ge, 13.55, 13.95))
        if k2 > 0:
            v.text(540, y + 80, 'HUMANO', 96 * (0.7 + 0.3 * k2), A(GOLD, cl(k2)))

# Escena 3 - agua y vino en moleculas
MOL3 = [  # nombre, destino x,y, u, palabra (t), etiqueta
    ('alcohol', 330, 820, 52, 19.1, 'ALCOHOL'),
    ('azucar', 760, 830, 40, 20.06, 'AZÚCARES'),
    ('acido', 300, 1180, 50, 20.88, 'ÁCIDOS'),
    ('aroma', 770, 1210, 42, 21.52, 'AROMAS'),
    ('mini1', 560, 640, 34, 22.0, ''),
    ('mini2', 560, 1400, 34, 22.3, ''),
    ('mini1', 160, 1000, 30, 22.6, ''),
    ('mini2', 900, 1020, 28, 22.8, ''),
]
def sc3(v, g, ge):
    c = cam(g, 14.3, 14, 12, 0.06, 12.8)
    layer(v, c, 0.3)
    v.glow(540, 960, 600, WATERL, 0.6 * (1 - pr(ge, 16.8, 18)))
    v.glow(540, 960, 600, GOLDL, 0.5 * pr(ge, 17, 19))
    # rejilla tenue
    for x in range(60, 1080, 120): v.line([(x, 520), (x, 1460)], A(GOLD, 0.12), 1.5)
    for y in range(520, 1461, 120): v.line([(40, y), (1040, y)], A(GOLD, 0.12), 1.5)
    layer(v, c, 1.0)
    # gota
    dk = pr(ge, 14.4, 14.75); op = pr(ge, 14.85, 15.35)
    if op < 1:
        s = 150 * eob(dk) * (1 + 0.4 * op)
        bob = 8 * math.sin(g * 3)
        a = 1 - op
        pts = drop_pts(540, 980 + bob, s)
        v.glow(540, 980, s * 1.6, WATERL, 0.8 * a)
        v.poly(pts, fill=A(WATERL, a), outline=A(WATER, a), w=4)
        v.line([(540 - s * 0.55 * math.cos(x), 1000 + bob - s * 0.55 * math.sin(x) + s * 0.2) for x in np.linspace(2.3, 2.9, 8)], A((255, 255, 255), 0.9 * a), 6)
    # H2O
    mk = eob(pr(ge, 14.95, 15.5))
    if mk > 0:
        mv = sm(pr(ge, 16.9, 17.6))
        x = 540 + (300 - 540) * mv; y = 960 + (1200 - 960) * mv  # se va abajo-izq? no: arriba
        y = 960 + (650 - 960) * mv
        u = 120 * mk * (1 - 0.55 * mv)
        dim = pr(ge, 24.84, 25.4)
        al = 1 - 0.45 * dim
        hk = [1.0, eob(pr(ge, 15.3, 15.7)) if ge < 16 else 1.0, eob(pr(ge, 15.45, 15.85)) if ge < 16 else 1.0]
        hk[0] = mk
        P = draw_mol(v, 'agua', x, y + 6 * math.sin(g * 2.2), u, rot=0.1 * math.sin(g), shown=hk, alpha=al)
        pulse = math.exp(-((ge - 16.35) / 0.25) ** 2)
        if pulse > 0.02: v.circle(*P[0], ATOMR['O'] * u * (1.2 + 0.5 * pulse), outline=A(GOLDL, pulse), w=4)
        lab = 1 - mv
        if lab > 0:
            k1 = pr(ge, 15.35, 15.7); k2 = pr(ge, 16.1, 16.45)
            if k1 > 0: v.text(540, 760, 'HIDRÓGENO', 44, A(WATER, k1 * lab), F_XB)
            if k2 > 0: v.text(540, 1180, 'OXÍGENO', 44, A(RED, k2 * lab), F_XB)
        tl = pr(ge, 15.0, 15.4)
        tx, ty = (540, 1300) if mv < 0.5 else (x, y + 95)
        sz = 110 if mv < 0.5 else 52
        ta = tl * (1 - abs(mv - 0.5) * 0 if True else 1) * (1 - 4 * mv * (1 - mv))
        if ta > 0.02:
            v.text(tx - sz * 0.5, ty, 'H', sz, A(GOLD, ta * al)); v.text(tx - sz * 0.02, ty + sz * 0.25, '2', sz * 0.5, A(GOLD, ta * al)); v.text(tx + sz * 0.46, ty, 'O', sz, A(GOLD, ta * al))
        if dim > 0:
            v.rrect(x + 70, y - 110, x + 190, y - 60, 20, fill=A(CREAM, dim), outline=A(RED, dim), w=3)
            v.text(x + 130, y - 85, 'SIN C', 26, A(RED, dim), F_XB)
    # copa
    gk = eob(pr(ge, 16.95, 17.5))
    if gk > 0:
        open_k = sm(pr(ge, 18.4, 19.2))
        ga = 1 - 0.7 * open_k
        draw_glass(v, 600, 950, 150 * gk, level=0.6, alpha=ga, wave=g * 3, glowa=0.6)
        if ge < 18.8: v.text(600, 1340, 'VINO', 52 * gk, A(WINE, ga * cl(gk)), F_XB)
        cg = sm(pr(ge, 23.8, 25.2))
        for i, (nm, tx, ty, u, tw_, lab) in enumerate(MOL3):
            k = eob(pr(ge, 18.6 + 0.12 * i, 19.3 + 0.12 * i))
            if k <= 0: continue
            px = 600 + (tx - 600) * k; py = 1050 + (ty - 1050) * k
            px += 10 * math.sin(g * 1.3 + i); py += 10 * math.cos(g * 1.1 + i * 2)
            draw_mol(v, nm, px, py, u * (0.4 + 0.6 * cl(k)), rot=0.25 * math.sin(g * 0.6 + i), cgold=cg)
            if lab:
                la = eob(pr(ge, tw_, tw_ + 0.35))
                if la > 0:
                    v.text(px, py + u * 2.3 + 10, lab, 36 * (0.8 + 0.2 * la), A(GOLD, cl(la)), F_BLACK, stroke=4, scol=A(CREAM, cl(la)))
    # CARBONO
    ck = pr(ge, 26.3, 26.6)
    if ck > 0:
        v.set()
        v.rect(-10, -10, 1090, 1930, A(CREAM, 0.55 * ck))
        e = eob(pr(ge, 26.3, 26.65))
        v.glow(540, 940, 380, GOLDL, 1.0 * ck)
        v.circle(540, 820, 70 * e, fill=A(GOLD, 1), outline=A(NIGHT, 1), w=3)
        v.text(540, 824, 'C', 84 * e, A(CREAM, 1))
        v.text(540, 1010, 'CARBONO', 150 * (0.6 + 0.4 * e), A(GOLD, 1), F_BLACK, stroke=6, scol=A(CREAM, 1))

# Escena 4a - atomo de carbono
def carbon_atom(v, x, y, s, g, alpha=1.0):
    v.glow(x, y, s * 1.2, GOLDL, 0.6 * alpha)
    for k, tilt in enumerate((0, 60, 120)):
        rx, ry = s, s * 0.36
        th = math.radians(tilt)
        pts = []
        for a in np.linspace(0, 2 * math.pi, 60):
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((x + ex * math.cos(th) - ey * math.sin(th), y + ex * math.sin(th) + ey * math.cos(th)))
        v.line(pts, A(NIGHT, 0.7 * alpha), 2.2)
        for j in range(2):
            a = g * (2.2 + k * 0.4) + j * math.pi + k
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            px, py = x + ex * math.cos(th) - ey * math.sin(th), y + ex * math.sin(th) + ey * math.cos(th)
            v.glow(px, py, 30, WATERL, 0.8 * alpha); v.circle(px, py, 11, fill=A(WATER, alpha), outline=A(NIGHT, alpha), w=2)
    nucleus(v, x, y, s * 0.28, 12, alpha, t=g)

def sc4a(v, g, ge):
    c = cam(g, 27.0, 14, 10, 0.08, 2.6)
    layer(v, c, 0.3)
    for i in range(14):
        a = i * 0.45 + g * 0.05
        v.circle(540 + 420 * math.cos(a), 960 + 520 * math.sin(a * 1.3), 4, fill=A(GOLD, 0.4))
    layer(v, c, 1.0)
    k = eob(pr(ge, 27.05, 27.6))
    carbon_atom(v, 540, 960, 300 * (0.6 + 0.4 * k), g, cl(k))
    v.text(540, 1380, 'CARBONO', 64, A(GOLD, cl(k)), F_BLACK)
    k2 = eob(pr(ge, 28.75, 29.1))
    if k2 > 0:
        v.rrect(310, 560, 770, 660, 50, fill=A(NIGHT, cl(k2)))
        v.text(540, 610, '¿FABRICARLO?', 52 * (0.8 + 0.2 * k2), A(CREAM, cl(k2)))

# Escena 4b - reactor
def sc4b(v, g, ge):
    c = cam(g, 29.5, 14, 10, 0.06, 5.4)
    layer(v, c, 0.4)
    v.glow(540, 760, 420, GOLDL, 0.4)
    layer(v, c, 0.7)
    v.line([(-30, 1440), (1110, 1440)], A(NIGHT, 0.7), 3)
    # torre de enfriamiento
    tx, tb, th = 770, 1440, 360
    L = [(tx - 170 + 55 * math.sin(math.pi * u * 0.85) ** 1.2 * 1.0 - 0 * u, tb - th * u) for u in np.linspace(0, 1, 30)]
    L = [(tx - (170 - 70 * math.sin(math.pi * min(u, 0.78) / 1.56 * 2) * (1 if u < 0.78 else 1)) , tb - th * u) for u in np.linspace(0, 1, 30)]
    def tw(u): return 170 - 75 * math.sin(math.pi * u * 0.75) if u < 0.67 else 170 - 75 * math.sin(math.pi * 0.5) + (u - 0.67) * 60
    L = [(tx - tw(u), tb - th * u) for u in np.linspace(0, 1, 30)]
    R = [(tx + tw(u), tb - th * u) for u in np.linspace(1, 0, 30)]
    v.poly(L + R, fill=A(STONE, 1), outline=A(NIGHT, 1), w=3)
    for u in (0.2, 0.45):
        v.line([(tx - tw(u), tb - th * u), (tx + tw(u), tb - th * u)], A(GOLD, 0.8), 2)
    v.ell(tx, tb - th, tw(1), 16, fill=A(STONED, 1), outline=A(NIGHT, 1), w=3)
    for i in range(6):
        ph = (g * 0.25 + i / 6) % 1
        v.circle(tx - 20 + 40 * math.sin(i * 2.1) + 50 * ph, tb - th - 20 - 150 * ph, 30 + 35 * ph, fill=A(CREAM, 0.9 * (1 - ph)), outline=A(NIGHT, 0.35 * (1 - ph)), w=2)
    # edificio con cupula
    bx = 320
    v.rect(bx - 140, 1200, bx + 140, 1440, A(CREAM, 1))
    v.poly([(bx - 140, 1440), (bx - 140, 1200), (bx + 140, 1200), (bx + 140, 1440)], outline=A(NIGHT, 1), w=3)
    dome = [(bx + 140 * math.cos(a), 1200 - 150 * math.sin(a)) for a in np.linspace(0, math.pi, 40)]
    v.poly(dome, fill=A(STONE, 1), outline=A(NIGHT, 1), w=3)
    v.circle(bx, 1110, 34, outline=A(GOLD, 1), w=3)
    for a in range(3):
        aa = math.radians(a * 120 + g * 40)
        v.ell(bx + 0, 1110, 34, 12, outline=A(GOLD, 0.0), w=1)
    v.text(bx, 1112, '☢', 40, A(GOLD, 1), '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    for i in range(3): v.rect(bx - 100 + i * 80, 1290, bx - 60 + i * 80, 1340, A(NIGHT, 0.75))
    # atomo que se parte
    layer(v, c, 1.0)
    ax, ay = 520, 740
    split = pr(ge, 32.84, 33.6)
    if ge < 32.84:
        nk = eob(pr(ge, 29.7, 30.2))
        jig = 3 * pr(ge, 32.5, 32.84)
        nucleus(v, ax, ay, 125 * nk, 18, cl(nk), seed=3, jiggle=jig, t=g)
        nx = -60 + (ax - 120 + 60) * pr(ge, 32.2, 32.84)
        if ge > 32.2:
            v.glow(nx, ay, 40, WATERL, 1); v.circle(nx, ay, 14, fill=A(NIGHT, 1))
            v.line([(nx - 60, ay), (nx - 20, ay)], A(GOLD, 0.6), 3)
    else:
        e = eo(split)
        fl = math.exp(-((ge - 32.9) / 0.15) ** 2)
        v.glow(ax, ay, 260, (255, 230, 170), 1.6 * fl + 0.2)
        nucleus(v, ax - 170 * e, ay - 40 * e, 95, 9, 1, seed=4, t=g)
        nucleus(v, ax + 170 * e, ay + 40 * e, 95, 9, 1, seed=5, t=g)
        for j, (dx, dy) in enumerate(((-1, 0.9), (1, -0.8), (0.2, -1))):
            v.circle(ax + dx * 360 * e, ay + dy * 150 * e, 12, fill=A(NIGHT, 1 - e * 0.5))
    # X suave + texto
    xk = pr(ge, 33.3, 33.7)
    if xk > 0:
        v.set()
        v.rect(-10, 900, 1090, 1460, A(CREAM, 0.55 * xk))
        k1 = pr(ge, 33.3, 33.6); k2 = pr(ge, 33.55, 33.85)
        x0, y0, s = 540, 1180, 230
        v.line([(x0 - s, y0 - s), (x0 - s + 2 * s * k1, y0 - s + 2 * s * k1)], A(RED, 0.55), 34)
        if k2 > 0: v.line([(x0 + s, y0 - s), (x0 + s - 2 * s * k2, y0 - s + 2 * s * k2)], A(RED, 0.55), 34)
        ta = eob(pr(ge, 33.3, 33.65))
        v.rrect(110, 1060, 970, 1300, 30, fill=A(CREAM, 0.92 * cl(ta)), outline=A(RED, cl(ta)), w=3)
        v.text(540, 1130, 'PARTE ÁTOMOS,', 78 * (0.85 + 0.15 * ta), A(NIGHT, cl(ta)))
        tb_ = eob(pr(ge, 33.85, 34.2))
        if tb_ > 0: v.text(540, 1230, 'NO LOS CREA', 78 * (0.85 + 0.15 * tb_), A(RED, cl(tb_)))
    layer(v, c, 0.2)
    v.text(320, 1000, 'REACTOR NUCLEAR', 34, A(GOLD, pr(ge, 29.9, 30.4)), F_XB)

# Escena 4c - estrella
def sc4c(v, g, ge):
    c = cam(g, 34.7, 16, 12, 0.09, 6.5)
    v.set(); v.img.paste(NIGHTBG, (0, 0))
    layer(v, c, 0.2)
    rng = np.random.default_rng(11)
    for i in range(70):
        x, y = rng.random() * 1080, rng.random() * 1920
        tw_ = 0.4 + 0.6 * abs(math.sin(g * (0.6 + rng.random()) + i))
        v.circle(x, y, 1.5 + 2 * rng.random(), fill=A(CREAM, 0.7 * tw_))
    layer(v, c, 0.6)
    sk = eo(pr(ge, 34.75, 35.6))
    star(v, 540, 930, 270 * (0.4 + 0.6 * sk), g, cl(sk))
    layer(v, c, 1.0)
    # fusion
    m = pr(ge, 35.4, 36.55)
    if ge < 36.55:
        if ge > 35.3:
            e = sm(m)
            for sg in (-1, 1):
                x = 540 + sg * (430 - 430 * e); y = 930 + sg * 40 * (1 - e)
                v.glow(x, y, 90, (255, 240, 200), 1)
                nucleus(v, x, y, 70, 4, 1, seed=7 + sg, t=g)
                v.line([(x + sg * 60, y), (x + sg * 150, y)], A(CREAM, 0.6), 3)
    else:
        fl = math.exp(-((ge - 36.6) / 0.18) ** 2)
        v.glow(540, 930, 420, (255, 245, 220), 2.0 * fl)
        e = eob(pr(ge, 36.55, 37.0))
        v.circle(540, 930, 86 * e, fill=A(GOLD, 1), outline=A(CREAM, 1), w=4)
        v.text(540, 934, 'C', 100 * e, A(CREAM, 1))
        lk = pr(ge, 36.7, 37.1) * (1 - pr(ge, 38.8, 39.3))
        if lk > 0: v.text(540, 1080, 'FUSIÓN', 50, A(CREAM, lk), F_BLACK)
    # contador
    k = pr(ge, 39.1, 40.7)
    if k > 0:
        layer(v, c, 0.5)
        n = 100_000_000 * (k ** 3)
        a = pr(ge, 39.1, 39.4)
        v.text(540, 1270, 'MÁS DE', 40, A(CREAM, a), F_XB)
        sz = 92 * (1 + 0.08 * math.exp(-((ge - 40.75) / 0.2) ** 2))
        v.text(540, 1365, counter_fmt(n) + ' °C', sz, A(GOLDL, a), F_BLACK, stroke=3, scol=A(NIGHT, a))

# Escena 5a - seis tinajas, litros, carbono
JX = [220 + 128 * i for i in range(6)]
def sc5a(v, g, ge):
    c = cam(g, 41.1, 14, 10, 0.06, 7.2)
    layer(v, c, 0.3)
    v.glow(540, 1050, 560, GOLDL, 0.6)
    v.line([(-20, 1220), (1100, 1220)], A(GOLD, 0.6), 2)
    layer(v, c, 1.0)
    for i, x in enumerate(JX):
        k = eob(pr(ge, 41.7 + 0.16 * i, 42.2 + 0.16 * i))
        if k <= 0: continue
        lv = sm(pr(ge, 43.6 + 0.1 * i, 45.4 + 0.1 * i))
        draw_jar(v, x, 1215 + 40 * (1 - cl(k)), 112 * k, 230 * k, 'stone', liq=WINEL, liq_level=lv, alpha=cl(k))
        v.text(x, 1262, str(i + 1), 30, A(GOLD, cl(k)), F_XB)
    # litros
    k = pr(ge, 43.75, 45.3)
    if k > 0 and ge < 46.2:
        a = pr(ge, 43.75, 44.0) * (1 - pr(ge, 45.9, 46.2))
        n1 = 500 * eo(pr(ge, 43.8, 44.4)); n2 = 500 + 200 * eo(pr(ge, 44.5, 45.1))
        txt = f"{int(n1)}" + ('–700' if ge > 44.55 else '')
        v.text(540, 650, txt, 150, A(NIGHT, a), F_BLACK)
        la = pr(ge, 45.1, 45.4) * a
        v.text(540, 770, 'LITROS', 64, A(GOLD, la), F_BLACK)
    # carbono
    k = eob(pr(ge, 45.98, 46.5))
    if k > 0:
        v.glow(540, 700, 330, GOLDL, 0.7 * cl(k))
        # atomos que suben de las tinajas
        for j in range(18):
            ph = pr(ge, 46.0 + j * 0.08, 47.0 + j * 0.08)
            if 0 < ph < 1:
                sx = JX[j % 6]; sy = 990
                x = sx + (540 - sx) * eo(ph) + 30 * math.sin(j); y = sy + (700 - sy) * eo(ph)
                v.circle(x, y, 14, fill=A(GOLD, 1 - ph * 0.6), outline=A(NIGHT, 1 - ph * 0.6), w=2)
        v.text(540, 650, '≈ 30 KG', 150 * (0.8 + 0.2 * k), A(GOLD, cl(k)), F_BLACK, stroke=5, scol=A(CREAM, cl(k)))
        v.text(540, 775, 'DE CARBONO', 64, A(NIGHT, pr(ge, 47.2, 47.5)), F_BLACK, stroke=4, scol=A(CREAM, pr(ge, 47.2, 47.5)))

# Escena 5b - balanza
def sc5b(v, g, ge):
    c = cam(g, 48.2, 12, 8, 0.06, 4.5)
    layer(v, c, 0.3)
    v.glow(520, 900, 520, GOLDL, 0.5)
    layer(v, c, 1.0)
    px, py, L = 520, 830, 265
    settle = pr(ge, 48.4, 50.2)
    th = math.radians(14 * sm(pr(ge, 48.3, 49.0))) + math.radians(4) * math.sin(ge * 7) * math.exp(-settle * 4) * (ge > 48.6)
    v.poly([(px - 110, 1440), (px + 110, 1440), (px + 60, 1405), (px - 60, 1405)], fill=A(GOLD, 1), outline=A(NIGHT, 1), w=3)
    v.line([(px, 1405), (px, py)], A(NIGHT, 1), 9)
    v.poly([(px, py - 40), (px - 26, py + 6), (px + 26, py + 6)], fill=A(GOLD, 1), outline=A(NIGHT, 1), w=3)
    le = (px - L * math.cos(th), py + L * math.sin(th)); re = (px + L * math.cos(th), py - L * math.sin(th))
    v.line([le, re], A(NIGHT, 1), 10)
    for (ex, ey), side in ((le, -1), (re, 1)):
        v.circle(ex, ey, 9, fill=A(GOLD, 1))
        pan_y = ey + 250
        for dx in (-95, 0, 95):
            v.line([(ex, ey), (ex + dx, pan_y)], A(NIGHT, 0.8), 2)
        bowl = [(ex + 110 * math.cos(a), pan_y + 40 * math.sin(a)) for a in np.linspace(0, math.pi, 30)]
        v.poly(bowl, fill=A(STONE, 1), outline=A(NIGHT, 1), w=3)
        v.line([(ex - 110, pan_y), (ex + 110, pan_y)], A(NIGHT, 1), 3)
        if side < 0:
            for j in range(10):
                row = [0, 0, 0, 0, 1, 1, 1, 2, 2, 3][j]; col = [0, 1, 2, 3, 0.5, 1.5, 2.5, 1, 2, 1.5][j]
                ax = ex - 60 + col * 40; ay = pan_y - 16 - row * 32
                v.circle(ax, ay, 18, fill=A(GOLD, 1), outline=A(NIGHT, 1), w=2)
                v.text(ax, ay + 1, 'C', 18, A(CREAM, 1))
            v.text(ex, pan_y + 90, '≈ 30 KG', 54, A(GOLD, 1), F_BLACK)
        else:
            k = eob(pr(ge, 51.45, 51.9))
            pulse = 1 + 0.06 * math.sin(ge * 8) * pr(ge, 51.9, 52.2)
            if k > 0: v.text(ex, pan_y + 90, '0 GRAMOS', 54 * (0.7 + 0.3 * k) * pulse, A(RED, cl(k)), F_BLACK)
    la = pr(ge, 48.5, 49.0)
    layer(v, c, 0.6)
    v.text(260, 545, 'LO QUE', 32, A(NIGHT, la), F_XB); v.text(260, 590, 'HARÍA FALTA', 32, A(NIGHT, la), F_XB)
    lb = pr(ge, 50.6, 51.1)
    v.text(770, 545, 'LO QUE PODEMOS', 32, A(NIGHT, lb), F_XB); v.text(770, 590, 'FABRICAR', 32, A(GOLD, lb), F_BLACK)

# Escena 6 - rompecabezas molecular + reloj
P6 = [('alcohol', 300, 860, 50, 55.56, 56.9, 'ALCOHOL'),
      ('azucar', 760, 870, 42, 57.1, 58.2, 'AZÚCAR'),
      ('aroma', 520, 1230, 42, 58.24, 59.7, 'AROMAS')]
def piece_times():
    out = []
    for nm, x, y, u, t0, t1, lab in P6:
        n = len(MOLS[nm][0])
        out.append([t0 + (t1 - t0) * i / max(1, n - 1) for i in range(n)])
    return out
PT = piece_times()
def sc6(v, g, ge):
    c = cam(g, 52.6, 12, 10, 0.06, 8)
    layer(v, c, 0.3)
    v.glow(540, 1000, 560, GOLDL, 0.45)
    layer(v, c, 1.0)
    for mi, (nm, x, y, u, t0, t1, lab) in enumerate(P6):
        ga = pr(ge, 52.8 + 0.3 * mi, 53.4 + 0.3 * mi)
        if ga <= 0: continue
        draw_mol(v, nm, x, y, u, ghost=True, alpha=ga)
        atoms = MOLS[nm][0]
        shown = []; over = {}; flash = []
        rng = np.random.default_rng(mi + 5)
        for i, (e, ax, ay) in enumerate(atoms):
            ta = PT[mi][i]
            k = pr(ge, ta - 0.45, ta)
            shown.append(1.0 if k > 0 else 0.0)
            ang = rng.random() * 6.28
            if 0 < k < 1:
                ox, oy = x + ax * u, y + ay * u
                d = 520 * (1 - eo(k))
                over[i] = (ox + d * math.cos(ang), oy + d * math.sin(ang))
            flash.append(cl(1 - (ge - ta) / 0.35) if ge >= ta else 0)
        # bonds solo cuando los dos atomos llegaron
        shown2 = [1.0 if (s and (i not in over)) else (0.98 if s else 0) for i, s in enumerate(shown)]
        draw_mol(v, nm, x, y, u, shown=shown2, pos_override=over, flash=flash)
        done = pr(ge, t1, t1 + 0.3)
        if done > 0:
            v.text(x, y + u * 3.0 + 6, lab, 42, A(GOLD, done), F_BLACK, stroke=4, scol=A(CREAM, done))
    # reloj
    ck = eob(pr(ge, 52.8, 53.3))
    if ck > 0:
        cx, cy, r = 540, 590, 78 * ck
        v.glow(cx, cy, r * 1.8, GOLDL, 0.5)
        v.circle(cx, cy, r, fill=A(CREAM, 1), outline=A(NIGHT, 1), w=5)
        for i in range(12):
            a = i * math.pi / 6
            v.line([(cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a)), (cx + r * 0.9 * math.cos(a), cy + r * 0.9 * math.sin(a))], A(GOLD, 1), 3)
        spin = 2 * math.pi * (0.8 * (ge - 52.8) + 0.35 * (ge - 52.8) ** 2)
        v.line([(cx, cy), (cx + r * 0.7 * math.sin(spin), cy - r * 0.7 * math.cos(spin))], A(NIGHT, 1), 4)
        v.line([(cx, cy), (cx + r * 0.45 * math.sin(spin / 12), cy - r * 0.45 * math.cos(spin / 12))], A(GOLD, 1), 6)
        v.circle(cx, cy, 6, fill=A(NIGHT, 1))
        v.arc(cx, cy, r + 14, -90, -90 + (spin * 57.3) % 360, A(GOLD, 0.6), 4)
    mk = eob(pr(ge, 59.0, 59.4))
    if mk > 0:
        v.set(c[0] * 0.3, c[1] * 0.3)
        v.text(540, 1440, 'MOLÉCULA POR MOLÉCULA', 50 * (0.85 + 0.15 * mk), A(NIGHT, cl(mk)), F_BLACK)

# Escena 7 - contraste
def factory(v, x0, x1, yb, g, a):
    for i, (x, w, h) in enumerate(((x0 + 60, 70, 380), (x0 + 170, 90, 300), (x0 + 300, 80, 430), (x0 + 400, 70, 260))):
        v.rect(x - w / 2, yb - h, x + w / 2, yb, A((30, 44, 66), a))
        v.poly([(x - w / 2, yb - h), (x + w / 2, yb - h), (x + w / 2, yb), (x - w / 2, yb)], outline=A(GOLDL, 0.8 * a), w=2)
        for j in range(int(h / 50)):
            v.rect(x - w / 4, yb - h + 20 + j * 50, x + w / 4, yb - h + 34 + j * 50, A(GOLDL, (0.4 + 0.4 * math.sin(g * 3 + i + j)) * a))
    v.line([(x0 + 60, yb - 200), (x0 + 170, yb - 200), (x0 + 170, yb - 120), (x0 + 300, yb - 120)], A(GOLDL, 0.8 * a), 5)
    v.line([(x0 + 300, yb - 330), (x0 + 400, yb - 330), (x0 + 400, yb - 200)], A(GOLDL, 0.8 * a), 5)
    for k in range(2):
        cx, cy = x0 + 120 + 200 * k, yb - 470 - 30 * k
        ang = g * (1.5 if k else -1.2)
        for j in range(8):
            aa = ang + j * math.pi / 4
            v.line([(cx + 30 * math.cos(aa), cy + 30 * math.sin(aa)), (cx + 46 * math.cos(aa), cy + 46 * math.sin(aa))], A(GOLDL, a), 10)
        v.circle(cx, cy, 32, outline=A(GOLDL, a), w=6)

def sc7(v, g, ge):
    c = cam(g, 60.4, 8, 8, 0.05, 12)
    focus = sm(pr(ge, 63.9, 64.6))
    la = 1 - 0.45 * focus; ra = 0.55 + 0.45 * focus
    # panel izquierdo oscuro
    v.set(); v.rect(-10, 470, 540, 1500, A(NIGHT, 1))
    layer(v, c, 0.5)
    star(v, 270, 700, 95, g, la)
    layer(v, c, 0.8)
    factory(v, 40, 520, 1460, g, la)
    v.set()
    # panel derecho calido
    v.rect(540, 470, 1090, 1500, A((243, 230, 200), 1))
    layer(v, c, 0.4)
    v.glow(800, 760, 420, GOLDL, 1.1 * ra)
    layer(v, c, 1.0)
    for i, (x, yb, s) in enumerate(((640, 1330, 0.75), (760, 1345, 0.8), (880, 1330, 0.75))):
        flv = sm(pr(ge, 66.3 + 0.2 * i, 67.4 + 0.2 * i))
        wine_k = sm(pr(ge, 68.4, 69.3))
        draw_jar(v, x, yb, 115 * s, 220 * s, 'stone', liq=mix(WATER, WINEL, wine_k), liq_level=0.25 + 0.65 * flv, alpha=ra,
                 top_col=mix(WATER, WINEL, wine_k), top_glow=0.6 * wine_k)
    figure(v, 600, 1450, 250, NIGHT, ra, arm=0.2 + 0.1 * math.sin(g * 2))
    arm = sm(pr(ge, 69.4, 70.3))
    figure(v, 900, 1450, 270, NIGHT, ra, arm=arm, cup=True)
    v.set()
    v.line([(540, 470), (540, 1500)], A(GOLD, 1), 5)
    v.rect(-10, 1460, 1090, 1500, A(CREAM, 1))
    # textos
    tl = eob(pr(ge, 60.7, 61.2))
    v.text(270, 560, 'NOSOTROS', 52 * (0.8 + 0.2 * tl), A(CREAM, cl(tl) * la))
    pk = pr(ge, 62.4, 62.9)
    v.text(270, 860, 'EL PODER DE', 34, A(GOLDL, pk * la), F_XB)
    v.text(270, 902, 'UNA ESTRELLA', 34, A(GOLDL, pk * la), F_XB)
    tr = eob(pr(ge, 65.3, 65.8))
    v.text(760, 560, 'CANÁ', 56 * (0.8 + 0.2 * tr), A(NIGHT, cl(tr)), F_SERIF)
    for word, t0, y in (('AGUA', 66.26, 640), ('UNAS TINAJAS', 67.08, 686), ('UNA ORDEN', 67.88, 732)):
        k = eob(pr(ge, t0, t0 + 0.3))
        if k > 0: v.text(760, y, word, 34 * (0.8 + 0.2 * k), A(GOLD, cl(k)), F_BLACK)
    k = eob(pr(ge, 71.4, 71.8))
    if k > 0:
        v.rrect(600, 1000, 920, 1080, 40, fill=A(GOLD, cl(k)))
        v.text(760, 1040, 'EL MEJOR VINO', 38 * (0.8 + 0.2 * k), A(CREAM, cl(k)), F_BLACK)

# Escena 8 - frase
def sc8(v, g, ge):
    c = cam(g, 72.3, 10, 8, 0.07, 4.2)
    bk = 0.35 + 0.65 * sm(pr(ge, 74.7, 75.4))
    layer(v, c, 0.3)
    v.glow(540, 300, 700, GOLDL, 0.8 * bk)
    v.glow(540, 1200, 520, GOLDL, 0.9 * sm(pr(ge, 74.7, 75.4)))
    layer(v, c, 1.0)
    lines = [('LO QUE PARA', 72.56, 640), ('LA CIENCIA ES', 73.06, 750), ('IMPOSIBLE…', 73.82, 870)]
    for txt, t0, y in lines:
        k = eob(pr(ge, t0, t0 + 0.35))
        if k > 0: v.text(540, y + 20 * (1 - k), txt, 96 * (0.9 + 0.1 * k), A(NIGHT, cl(k)), F_BLACK)
    lines = [('…PARA ÉL', 74.8, 1080), ('TOMÓ UNOS', 75.12, 1195), ('MINUTOS', 75.7, 1320)]
    for txt, t0, y in lines:
        k = eob(pr(ge, t0, t0 + 0.35))
        if k > 0: v.text(540, y + 20 * (1 - k), txt, 108 * (0.9 + 0.1 * k), A(GOLD, cl(k)), F_BLACK, stroke=3, scol=A(CREAM, cl(k)))
    for i in range(16):
        ph = (g * 0.3 + i / 16) % 1
        x = 540 + 260 * math.sin(i * 2.7)
        v.circle(x, 1450 - 900 * ph, 4, fill=A(GOLDL, (1 - ph) * bk))

# Escena 9 - copa iluminada + pregunta
def sc9(v, g, ge):
    c = cam(g, 76.3, 10, 8, 0.12, 12.9)
    layer(v, c, 0.3)
    v.glow(540, 1150, 620, GOLDL, 1.1)
    layer(v, c, 1.0)
    gk = eob(pr(ge, 76.35, 76.9))
    draw_glass(v, 540, 1010, 195 * (0.8 + 0.2 * gk), level=0.62, alpha=cl(gk), wave=g * 2.5, glowa=1.0)
    for i in range(20):
        ph = (g * 0.18 + i / 20) % 1
        x = 540 + 230 * math.sin(i * 1.9 + g * 0.3)
        v.circle(x, 1300 - 700 * ph, 3 + (i % 3), fill=A(GOLDL, (1 - ph) * 0.9))
    q = eob(pr(ge, 78.42, 78.8)) * (1 - sm(pr(ge, 83.4, 83.8)))
    if q > 0:
        layer(v, (c[0], c[1], 1), 0.5)
        v.text(540, 600, '¿REALMENTE', 112 * (0.85 + 0.15 * q), A(NIGHT, cl(q)), F_BLACK, stroke=4, scol=A(CREAM, cl(q)))
        v.text(540, 730, 'CREES?', 150 * (0.85 + 0.15 * q), A(GOLD, cl(q)), F_BLACK, stroke=4, scol=A(CREAM, cl(q)))
    b = eob(pr(ge, 81.44, 81.8)) * (1 - sm(pr(ge, 83.5, 83.9)))
    if b > 0:
        layer(v, c, 1.0)
        bx, by = 250, 1380
        v.rrect(bx - 110 * b, by - 55 * b, bx + 110 * b, by + 55 * b, 30, fill=A(CREAM, cl(b)), outline=A(GOLD, cl(b)), w=4)
        v.poly([(bx - 40, by + 52 * b), (bx - 70, by + 95 * b), (bx - 5, by + 52 * b)], fill=A(GOLD, cl(b)))
        for j in range(3):
            v.circle(bx - 45 + 45 * j, by - 6 * math.sin(g * 8 + j), 10 * b, fill=A(NIGHT, cl(b)))

SCENES = [  # (inicio, fin, funcion, transicion de entrada, duracion trans)
    (0.0, 9.6, sc1, None, 0),
    (9.6, 14.4, sc2, 'page', 0.8),
    (14.3, 27.1, sc3, 'whip', 0.4),
    (27.0, 29.6, sc4a, 'fade', 0.35),
    (29.5, 34.86, sc4b, 'whip', 0.4),
    (34.7, 41.2, sc4c, 'fade', 0.4),
    (41.1, 48.3, sc5a, 'page', 0.75),
    (48.2, 52.7, sc5b, 'vwhip', 0.45),
    (52.6, 60.6, sc6, 'fade', 0.4),
    (60.4, 72.4, sc7, 'page', 0.75),
    (72.3, 76.5, sc8, 'fade', 0.45),
    (76.3, MAIN + 1, sc9, 'fade', 0.45),
]
DARK = [(34.9, 41.15)]

# ------------------------------------------------------------------ post
def render_scene(fn, g):
    img = (NIGHTBG if fn is sc4c else PAPER).copy()
    v = V(img)
    fa, fdt, famt = freeze_info(g)
    ge = fa + min(fdt, 0.45) if fa is not None else g
    fn(v, g, ge)
    # polvo dorado
    v.set()
    rng = np.random.default_rng(99)
    for i in range(46):
        bx, by = rng.random() * 1080, rng.random() * 1920
        sp = 0.4 + rng.random()
        x = (bx + 25 * math.sin(g * 0.4 * sp + i)) % 1080
        y = (by - g * 22 * sp) % 1920
        r = 2 + 3 * rng.random()
        tw_ = 0.5 + 0.5 * math.sin(g * 1.7 * sp + i * 3)
        v.glow(x, y, r * 4, GOLDL, 0.5 * tw_)
        v.circle(x, y, r * 0.6, fill=A((255, 236, 190), 0.8 * tw_))
    return img.reduce(SS).convert('RGB')

def page_turn(a, b, k):
    """a: escena saliente, b: entrante. k 0..1. Hoja que se pasa de derecha a izquierda."""
    k = sm(k)
    xf = int(W * (1 - k))
    out = b.copy()
    out.paste(a.crop((0, 0, xf, H)), (0, 0))
    fw = int(min(W - xf, xf) * 0.5 + 40 * math.sin(k * math.pi))
    if fw > 2 and xf > 0:
        flap = Image.new('RGB', (fw, H), PAPER2)
        arr = np.array(flap, np.float32)
        grad = np.linspace(0.82, 1.0, fw)[None, :, None]
        arr *= grad
        flap = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        x0 = max(0, xf - fw)
        out.paste(flap.crop((fw - (xf - x0), 0, fw, H)), (x0, 0))
        # sombra
        sh = np.array(out, np.float32)
        s0 = xf; s1 = min(W, xf + 60)
        if s1 > s0:
            sh[:, s0:s1] *= np.linspace(0.65, 1, s1 - s0)[None, :, None]
        sh[:, x0:xf] *= 1  # flap
        ln = max(0, x0 - 1)
        out = Image.fromarray(sh.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(out); d.line([(x0, 0), (x0, H)], fill=(200, 188, 160), width=2)
    return out

def whip(a, b, k, vertical=False):
    k = sm(k)
    arrs = []
    off = int((W if not vertical else H) * k)
    def shifted(img, o):
        out = Image.new('RGB', (W, H), CREAM)
        out.paste(img, (-o, 0) if not vertical else (0, -o))
        return out
    canv = Image.new('RGB', (W, H), CREAM)
    canv.paste(a, (-off, 0) if not vertical else (0, -off))
    canv.paste(b, ((W if not vertical else 0) - off if not vertical else 0, 0 if not vertical else H - off))
    # desenfoque de movimiento
    arr = np.array(canv, np.float32); acc = arr.copy(); n = 1
    blur = int(70 * math.sin(k * math.pi))
    for s in range(-blur, blur + 1, max(1, blur // 4) if blur else 1):
        if s == 0: continue
        acc += np.roll(arr, s, axis=1 if not vertical else 0); n += 1
    return Image.fromarray((acc / n).clip(0, 255).astype(np.uint8))

def make_rays():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2(y + 300, x - 200)
    r = (0.5 + 0.5 * np.sin(ang * 22)) ** 6 + 0.6 * (0.5 + 0.5 * np.sin(ang * 9 + 1)) ** 8
    fall = np.exp(-((y) / 1500) ** 2)
    m = (r * fall).astype(np.float32)
    return m[..., None] * np.array([1.0, 0.82, 0.5], np.float32)[None, None, :]
RAYS = make_rays()
def make_beam():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    hw = 120 + y * 0.16
    m = np.exp(-((x - 540) / hw) ** 2 * 2.2) * (0.35 + 0.65 * np.exp(-(y / 1400) ** 2))
    for k, off in enumerate((-90, 0, 100)):
        m += 0.35 * np.exp(-((x - 540 - off - (y * 0.05 * (k - 1))) / (25 + y * 0.03)) ** 2) * np.exp(-(y / 1200) ** 2)
    return (m[..., None] * np.array([1.0, 0.85, 0.55], np.float32)[None, None, :]).astype(np.float32)
BEAM = make_beam()
WARM = np.array([0.93, 0.80, 0.52], np.float32)
def beam_amt(g):
    if 72.3 <= g < 76.45: return 0.25 + 0.25 * sm(pr(g, 74.7, 75.4))
    if g >= 76.3: return 0.32
    if 64.0 <= g < 72.4: return 0.0
    return 0.0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.16 * ((((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2 * 0.7) / 1.5) ** 1.6).clip(0.8, 1)[..., None].astype(np.float32)
del yy, xx
GRAIN = [np.random.default_rng(i).normal(0, 5.0, (H // 2, W // 2)).astype(np.float32) for i in range(6)]

SUBS = json.load(open(f'{D}/subs.json'))
GOLDW = {'jesús', 'agua', 'vino', 'juan', 'humanos', 'milagro', 'humano', 'hidrógeno', 'oxígeno', 'alcohol', 'azúcares', 'ácidos',
         'sabor', 'carbono', 'reactor', 'nuclear', 'átomos', 'estrellas', 'cien', 'millones', 'grados', 'caná', 'seis', 'tinajas',
         'quinientos', 'setecientos', 'litros', 'treinta', 'kilos', 'gramo', 'difícil', 'aroma', 'molécula', 'estrella', 'mejor',
         'imposible', 'él', 'minutos', 'dios', 'crees', 'comentarios', 'versículo', 'contexto', 'historia', 'fe', 'biblia', 'fundir', 'crea'}
HIDE_SUBS = [(72.45, 76.45)]

def draw_subs(img, g, dark):
    if any(a <= g < b for a, b in HIDE_SUBS): return
    ch = None
    for c in SUBS:
        if c['start'] <= g < c['end']: ch = c
    if ch is None: return
    d = ImageDraw.Draw(img, 'RGBA')
    size = 70
    f = font(F_BLACK, size)
    words = ch['words']
    sp = f.getlength(' ') + 12
    widths = [f.getlength(w['w']) for w in words]
    # cortar en lineas de max 880
    lines = [[]]; lw = 0
    for i, wv in enumerate(widths):
        if lines[-1] and lw + sp + wv > 880:
            lines.append([]); lw = 0
        lw += (sp if lines[-1] else 0) + wv; lines[-1].append(i)
    appear = sm(pr(g, ch['start'], ch['start'] + 0.12))
    y0 = 300 - (len(lines) - 1) * 42 + 14 * (1 - appear)
    for li, ln in enumerate(lines):
        tot = sum(widths[i] for i in ln) + sp * (len(ln) - 1)
        x = 540 - tot / 2
        for i in ln:
            wd = words[i]
            key = wd['w'].lower().strip('¿?¡!.,:;…')
            isg = key in GOLDW
            act = wd['s'] - 0.05 <= g < wd['e'] + 0.05
            col = (GOLD if not dark else GOLDL) if isg else (NIGHT if not dark else CREAM)
            scol = CREAM if not dark else NIGHT
            s = int(size * (1.07 if act else 1.0))
            ff = font(F_BLACK, s)
            cx = x + widths[i] / 2
            d.text((cx, y0 + li * 84), wd['w'], font=ff, fill=col + (int(255 * appear),), anchor='mm',
                   stroke_width=7, stroke_fill=scol + (int(255 * appear),))
            x += widths[i] + sp

def frame(fi):
    g = fi / FPS
    act = [s for i, s in enumerate(SCENES) if s[0] <= g < max(s[1], (SCENES[i + 1][0] + SCENES[i + 1][4]) if i + 1 < len(SCENES) else 0)]
    if len(act) == 1:
        img = render_scene(act[0][2], g)
    else:
        a, b = act[0], act[1]
        A_ = render_scene(a[2], g); B_ = render_scene(b[2], g)
        k = pr(g, b[0], b[0] + b[4])
        tr = b[3]
        if tr == 'page': img = page_turn(A_, B_, k)
        elif tr == 'whip': img = whip(A_, B_, k)
        elif tr == 'vwhip': img = whip(A_, B_, k, True)
        else: img = Image.blend(A_, B_, sm(k))
    fa, fdt, famt = freeze_info(g)
    arr = np.asarray(img, np.float32) / 255
    dark = any(a <= g < b for a, b in DARK)
    # haces de luz
    ri = 0.10 + (0.10 if g > 60.4 else 0) + (0.12 if 72.3 < g else 0)
    sh = int(30 * math.sin(g * 0.2))
    rays = np.roll(RAYS, sh, axis=1) * ri * (0.85 + 0.15 * math.sin(g * 0.9))
    arr = 1 - (1 - arr) * (1 - rays)
    rm = rays[..., :1] * 0.6
    arr = arr * (1 - rm) + WARM * rm
    bm = beam_amt(g) * (0.9 + 0.1 * math.sin(g * 1.3))
    if bm > 0:
        bb = np.clip(np.roll(BEAM[..., :1], int(20 * math.sin(g * 0.5)), axis=1) * bm, 0, 0.6)
        arr = arr * (1 - bb) + WARM * bb
    if famt > 0:
        # freeze: tono sepia + golpe de zoom
        lum = arr @ np.array([0.3, 0.59, 0.11], np.float32)
        sep = np.stack([lum * 1.05, lum * 0.95, lum * 0.78], -1)
        arr = arr * (1 - 0.3 * famt) + sep * 0.3 * famt
        fl = math.exp(-(fdt / 0.12) ** 2) * famt
        arr = arr * (1 - 0.55 * fl) + np.array([1, 0.93, 0.78], np.float32) * 0.55 * fl
    arr = arr * VIG
    img = Image.fromarray((arr * 255).clip(0, 255).astype(np.uint8))
    if famt > 0:
        z = 1 + (0.06 * eo(fdt / 0.25) + 0.012 * fdt) * famt
        w2, h2 = W / z, H / z
        img = img.resize((W, H), Image.BICUBIC, box=((W - w2) / 2, (H - h2) / 2 + 40 * (1 - 1 / z), (W + w2) / 2, (H + h2) / 2 + 40 * (1 - 1 / z)))
    draw_subs(img, g, dark)
    # fundido final a crema (empalma con el cierre)
    fo = pr(g, MAIN - 0.45, MAIN - 0.05)
    arr = np.asarray(img, np.float32)
    if fo > 0: arr = arr * (1 - fo) + np.array((246, 244, 235), np.float32) * fo
    gr = GRAIN[fi % 6]
    gr = np.repeat(np.repeat(gr, 2, 0), 2, 1)[..., None] * (1 - fo)
    arr = arr + gr
    return arr.clip(0, 255).astype(np.uint8)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for t in sys.argv[2:]:
            fi = int(float(t) * FPS)
            Image.fromarray(frame(fi)).save(f'{D}/still_{float(t):06.2f}.png')
    elif mode == 'ticks':
        json.dump([t for row in PT for t in row], open(f'{D}/ticks.json', 'w'))
    elif mode == 'chunk':
        a, b = int(sys.argv[2]), int(sys.argv[3])
        out = sys.stdout.buffer
        for fi in range(a, b):
            out.write(frame(fi).tobytes())
