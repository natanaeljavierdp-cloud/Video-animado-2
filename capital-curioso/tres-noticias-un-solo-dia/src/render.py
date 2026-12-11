import json, math, pickle, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, SS = 1080, 1920, 30, 2
NAVY = (11, 31, 58); RED = (214, 40, 40); WHITE = (255, 255, 255)
BGRAY = (143, 163, 190); DARK = (5, 12, 24)
WORK = os.environ.get('CC_WORK', f'{ROOT}/work')
T = json.load(open(f'{WORK}/tokens.json'))
VOICE_DUR = float(os.environ.get('CC_VOICE_DUR', '69.90'))
DUR = VOICE_DUR + 0.25
NFRAMES = int(math.ceil(DUR * FPS))

def S(i): return T[i]['s']
def E(i): return T[i]['e']

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, u): return a + (b - a) * u
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def eio(u): u = clamp(u); return 4*u**3 if u < .5 else 1 - (-2*u + 2)**3 / 2
def eout(u): u = clamp(u); return 1 - (1 - u)**3
def ein(u): u = clamp(u); return u**3
def back(u, s=1.7):
    u = clamp(u); u -= 1; return u*u*((s+1)*u + s) + 1
def elastic(u):
    u = clamp(u)
    if u in (0, 1): return u
    return 2**(-10*u) * math.sin((u*10 - 0.75) * (2*math.pi/3)) + 1
def pop(t, t0, d=0.35): return back(prog(t, t0, t0 + d))

FONTS = {}
def font(size, w='Black'):
    k = (size, w)
    if k not in FONTS:
        p = {'Black': '/usr/share/fonts/opentype/inter/Inter-Black.otf',
             'XB': '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',
             'B': '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
             'DB': '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'}[w]
        FONTS[k] = ImageFont.truetype(p, max(4, int(size)))
    return FONTS[k]

EMOJI = {}
def emoji_img(ch, px):
    k = (ch, px)
    if k not in EMOJI:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (220, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((110, 80), ch, font=f, embedded_color=True, anchor='mm')
        im = im.crop(im.getbbox())
        r = px / im.height
        EMOJI[k] = im.resize((max(1, int(im.width * r)), px), Image.LANCZOS)
    return EMOJI[k]

def rgba(c, a=1.0): return (int(c[0]), int(c[1]), int(c[2]), int(255 * clamp(a)))

class Canvas:
    """Overlay drawn at 2x then downsampled: every coordinate in 1x units.
    Semi-transparent primitives are drawn on a temp layer and alpha-composited."""
    def __init__(self, im=None):
        self.im = im if im is not None else Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
    def _go(self, col, bbox, fn):
        if col is None: return
        if len(col) == 4 and col[3] < 255:
            if col[3] <= 1: return
            x0, y0, x1, y1 = [int(v) for v in bbox]
            x0 = max(0, x0 - 4); y0 = max(0, y0 - 4); x1 = min(self.im.width, x1 + 4); y1 = min(self.im.height, y1 + 4)
            if x1 <= x0 or y1 <= y0: return
            tmp = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
            fn(ImageDraw.Draw(tmp), -x0, -y0)
            self.im.alpha_composite(tmp, (x0, y0))
        else:
            fn(self.d, 0, 0)
    @staticmethod
    def _bb(pts, m=0):
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        return (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
    def p(self, pts): return [(x * SS, y * SS) for x, y in pts]
    def poly(self, pts, fill=None, outline=None, width=0):
        P = self.p(pts)
        if len(P) < 3: return
        if fill is not None:
            self._go(fill, self._bb(P), lambda d, ox, oy: d.polygon([(x + ox, y + oy) for x, y in P], fill=fill))
        if outline is not None and width:
            self.line(pts + [pts[0]], outline, width)
    def line(self, pts, fill, width, curve=True):
        P = self.p(pts)
        if len(P) < 2: return
        wd = max(1, int(width * SS))
        self._go(fill, self._bb(P, wd), lambda d, ox, oy: d.line([(x + ox, y + oy) for x, y in P], fill=fill, width=wd, joint='curve' if curve else None))
    def circle(self, c, r, fill=None, outline=None, width=0):
        x, y = c[0] * SS, c[1] * SS; R = r * SS
        if R <= 0.5: return
        bb = (x - R, y - R, x + R, y + R)
        if fill is not None: self._go(fill, bb, lambda d, ox, oy: d.ellipse([x - R + ox, y - R + oy, x + R + ox, y + R + oy], fill=fill))
        if outline is not None and width: self._go(outline, bb, lambda d, ox, oy: d.ellipse([x - R + ox, y - R + oy, x + R + ox, y + R + oy], outline=outline, width=max(1, int(width * SS))))
    def rect(self, box, fill=None, outline=None, width=0, r=0):
        x0, y0, x1, y1 = [v * SS for v in box]
        if x1 <= x0 or y1 <= y0: return
        R = r * SS
        def mk(kind, col):
            def f(d, ox, oy):
                b = [x0 + ox, y0 + oy, x1 + ox, y1 + oy]
                kw = dict(fill=col) if kind == 'f' else dict(outline=col, width=max(1, int(width * SS)))
                if R > 0: d.rounded_rectangle(b, radius=min(R, (x1 - x0) / 2, (y1 - y0) / 2), **kw)
                else: d.rectangle(b, **kw)
            return f
        if fill is not None: self._go(fill, (x0, y0, x1, y1), mk('f', fill))
        if outline is not None and width: self._go(outline, (x0, y0, x1, y1), mk('o', outline))
    def arc(self, c, r, a0, a1, fill, width):
        x, y = c[0] * SS, c[1] * SS; R = r * SS
        self._go(fill, (x - R, y - R, x + R, y + R), lambda d, ox, oy: d.arc([x - R + ox, y - R + oy, x + R + ox, y + R + oy], a0, a1, fill=fill, width=max(1, int(width * SS))))
    def text(self, xy, s, size, fill, w='Black', anchor='mm', stroke=0, stroke_fill=None):
        if size < 2: return
        f = font(size * SS, w); x, y = xy[0] * SS, xy[1] * SS; sw = int(stroke * SS)
        bb = self.d.textbbox((x, y), s, font=f, anchor=anchor, stroke_width=sw)
        col = fill
        if stroke_fill is not None and len(stroke_fill) == 4 and stroke_fill[3] < 255: col = stroke_fill
        self._go(col, bb, lambda d, ox, oy: d.text((x + ox, y + oy), s, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke_fill))
    def tlen(self, s, size, w='Black'): return self.d.textlength(s, font=font(size * SS, w)) / SS
    def paste(self, im, c, scale=1.0, alpha=1.0, rot=0):
        if alpha <= 0.01 or scale <= 0.01: return
        im2 = im
        if rot: im2 = im2.rotate(rot, Image.BICUBIC, expand=True)
        w, h = int(im2.width * scale), int(im2.height * scale)
        if w < 2 or h < 2: return
        if abs(scale - 1) > 1e-3: im2 = im2.resize((w, h), Image.LANCZOS)
        if alpha < 1:
            im2 = im2.copy(); im2.putalpha(im2.getchannel('A').point(lambda v: int(v * alpha)))
        x0, y0 = int(c[0] * SS - w / 2), int(c[1] * SS - h / 2)
        # clip
        cx0, cy0 = max(0, -x0), max(0, -y0)
        cx1, cy1 = min(w, self.im.width - x0), min(h, self.im.height - y0)
        if cx1 <= cx0 or cy1 <= cy0: return
        if (cx0, cy0, cx1, cy1) != (0, 0, w, h): im2 = im2.crop((cx0, cy0, cx1, cy1))
        self.im.alpha_composite(im2, (x0 + cx0, y0 + cy0))
    def final(self):
        return self.im.resize((W, H), Image.LANCZOS)

# ---------------------------------------------------------------- map
BASE = np.load(f'{ROOT}/data/base.npy', mmap_mode='r')
BPPD = 48; LON0, LAT1 = -140, 80
BH, BW = BASE.shape[:2]
COUNTRIES = pickle.load(open(f'{ROOT}/data/countries.pkl', 'rb'))
CBOX = {n: [(r[:, 0].min(), r[:, 0].max(), r[:, 1].min(), r[:, 1].max()) for r in rings] for n, rings in COUNTRIES.items()}

def map_image(lon, lat, ppd):
    s = BPPD / ppd
    cx = (lon - LON0) * BPPD; cy = (LAT1 - lat) * BPPD
    x0, x1 = cx - W / 2 * s, cx + W / 2 * s
    y0, y1 = cy - H / 2 * s, cy + H / 2 * s
    ix0, iy0 = max(0, int(x0) - 2), max(0, int(y0) - 2)
    ix1, iy1 = min(BW, int(x1) + 3), min(BH, int(y1) + 3)
    sub = np.ascontiguousarray(BASE[iy0:iy1, ix0:ix1])
    pad = Image.new('RGB', (int(x1 - x0) + 8, int(y1 - y0) + 8), (6, 16, 30))
    ox, oy = ix0 - (int(x0) - 2), iy0 - (int(y0) - 2)
    pad.paste(Image.fromarray(sub), (ox, oy))
    fx, fy = x0 - (int(x0) - 2), y0 - (int(y0) - 2)
    return pad.resize((W, H), Image.BILINEAR, box=(fx, fy, fx + (x1 - x0), fy + (y1 - y0)), reducing_gap=None if s < 2 else 2.0)

class Cam:
    def __init__(self, lon, lat, ppd): self.lon, self.lat, self.ppd = lon, lat, ppd
    def xy(self, lon, lat): return (W / 2 + (lon - self.lon) * self.ppd, H / 2 - (lat - self.lat) * self.ppd)
    def visible(self, box, m=50):
        lo0, lo1, la0, la1 = box
        x0, y0 = self.xy(lo0, la1); x1, y1 = self.xy(lo1, la0)
        return x1 > -m and x0 < W + m and y1 > -m and y0 < H + m

def ring_px(cam, r):
    x = W / 2 + (r[:, 0] - cam.lon) * cam.ppd; y = H / 2 - (r[:, 1] - cam.lat) * cam.ppd
    pts = np.stack([x, y], 1)
    if len(pts) > 60:
        # decimate points closer than 1.2 px
        keep = [0]; last = pts[0]
        d = 0
        for i in range(1, len(pts)):
            if abs(pts[i, 0] - last[0]) + abs(pts[i, 1] - last[1]) > 1.2: keep.append(i); last = pts[i]
        pts = pts[keep]
    return [tuple(p) for p in pts]

def draw_borders(cv, cam, alpha=0.22):
    col = rgba(WHITE, alpha)
    for n, rings in COUNTRIES.items():
        for r, b in zip(rings, CBOX[n]):
            if (b[1] - b[0]) * cam.ppd < 3: continue
            if not cam.visible(b): continue
            pts = ring_px(cam, r)
            if len(pts) > 2: cv.line(pts + [pts[0]], col, 1.3)

def draw_graticule(cv, cam, alpha=0.07):
    col = rgba((170, 200, 255), alpha)
    lon0 = cam.lon - W / 2 / cam.ppd; lon1 = cam.lon + W / 2 / cam.ppd
    lat0 = cam.lat - H / 2 / cam.ppd; lat1 = cam.lat + H / 2 / cam.ppd
    step = 10 if cam.ppd < 40 else 5
    for lo in range(int(lon0 // step * step), int(lon1) + step, step):
        x, _ = cam.xy(lo, 0); cv.line([(x, 0), (x, H)], col, 1)
    for la in range(int(lat0 // step * step), int(lat1) + step, step):
        _, y = cam.xy(0, la); cv.line([(0, y), (W, y)], col, 1)

def country_fill(cv, cam, name, color, a_fill, a_line=None, width=3):
    for r, b in zip(COUNTRIES[name], CBOX[name]):
        if not cam.visible(b): continue
        pts = ring_px(cam, r)
        if len(pts) < 3: continue
        cv.poly(pts, fill=rgba(color, a_fill))
        if a_line: cv.line(pts + [pts[0]], rgba(color, a_line), width)

def glow_layer(cam, items):
    """items: [(name, color, alpha)] -> blurred RGBA glow at 1x"""
    if not items: return None
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    any_ = False
    for name, color, a in items:
        if a <= 0.01: continue
        for r, b in zip(COUNTRIES[name], CBOX[name]):
            if not cam.visible(b): continue
            pts = ring_px(cam, r)
            if len(pts) < 3: continue
            d.polygon(pts, fill=rgba(color, 0.55 * a)); d.line(pts + [pts[0]], fill=rgba(color, a), width=8)
            any_ = True
    if not any_: return None
    return g.filter(ImageFilter.GaussianBlur(14))

CENT = {'Colombia': (-73.5, 4.5), 'Cuba': (-79.0, 21.8), 'Ecuador': (-78.4, -1.5), 'El Salvador': (-88.9, 13.75),
        'Guatemala': (-90.3, 15.6), 'Haiti': (-72.6, 19.0), 'Honduras': (-86.6, 14.8), 'Mexico': (-102.5, 23.5),
        'Iran': (54.0, 32.5), 'United States of America': (-98, 39)}

# ---------------------------------------------------------------- generic graphics
def tag(cv, xy, txt, size=34, a=1.0, bg=WHITE, fg=NAVY, anchor='mm', pad=(18, 10), sc=1.0):
    if a <= 0.01: return
    size *= sc
    w = cv.tlen(txt, size, 'XB') + pad[0] * 2 * sc; h = size + pad[1] * 2 * sc
    x, y = xy
    if anchor == 'lm': x += w / 2
    if anchor == 'rm': x -= w / 2
    cv.rect((x - w / 2 + 4, y - h / 2 + 6, x + w / 2 + 4, y + h / 2 + 6), fill=rgba(DARK, 0.45 * a), r=10 * sc)
    cv.rect((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=rgba(bg, a), r=10 * sc)
    cv.text((x, y + 1), txt, size, rgba(fg, a), 'XB')

def panel(cv, box, a=1.0, r=28, col=NAVY, border=True):
    x0, y0, x1, y1 = box
    cv.rect((x0 + 8, y0 + 14, x1 + 8, y1 + 14), fill=rgba(DARK, 0.5 * a), r=r)
    cv.rect(box, fill=rgba(col, 0.92 * a), r=r)
    if border: cv.rect(box, outline=rgba(BGRAY, 0.55 * a), width=2, r=r)

def pulse_ring(cv, c, t, r0, col=RED, a=1.0, period=0.9):
    for k in range(2):
        u = ((t / period) + k * 0.5) % 1.0
        cv.circle(c, r0 * (1 + 0.9 * u), outline=rgba(col, a * (1 - u) * 0.9), width=5 * (1 - u) + 1)

# --- icons (vector, drawn per frame at size s around center c)
def icon_family(cv, c, s, col=WHITE, a=1.0):
    x, y = c
    def person(px, py, k):
        cv.circle((px, py - 0.42 * s * k), 0.17 * s * k, fill=rgba(col, a))
        cv.rect((px - 0.22 * s * k, py - 0.2 * s * k, px + 0.22 * s * k, py + 0.45 * s * k), fill=rgba(col, a), r=0.16 * s * k)
    person(x - 0.36 * s, y - 0.02 * s, 1.0)
    person(x + 0.36 * s, y - 0.02 * s, 0.95)
    person(x, y + 0.16 * s, 0.68)

def icon_bill(cv, c, s, a=1.0, label='$', bg=(232, 240, 228), fg=(30, 90, 60), rot=0):
    x, y = c; w, h = 1.0 * s, 0.5 * s
    im = Image.new('RGBA', (int(w * SS) + 8, int(h * SS) + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w * SS + 4, h * SS + 4], radius=int(0.06 * s * SS), fill=rgba(bg, 1), outline=rgba(fg, 1), width=int(0.025 * s * SS) + 1)
    d.rounded_rectangle([0.07 * s * SS + 4, 0.07 * s * SS + 4, (w - 0.07 * s) * SS + 4, (h - 0.07 * s) * SS + 4], radius=int(0.04 * s * SS), outline=rgba(fg, 0.7), width=max(1, int(0.012 * s * SS)))
    d.ellipse([(w / 2 - 0.15 * s) * SS + 4, (h / 2 - 0.15 * s) * SS + 4, (w / 2 + 0.15 * s) * SS + 4, (h / 2 + 0.15 * s) * SS + 4], outline=rgba(fg, 1), width=max(1, int(0.02 * s * SS)))
    d.text(((w / 2) * SS + 4, (h / 2) * SS + 4), label, font=font(0.2 * s * SS, 'Black'), fill=rgba(fg, 1), anchor='mm')
    for cx in (0.14, 0.86):
        d.text((cx * w * SS + 4, 0.25 * h * SS + 4), '100' if label == '$' else '', font=font(0.1 * s * SS, 'Black'), fill=rgba(fg, 1), anchor='mm')
    cv.paste(im, (x, y), 1.0, a, rot)

def icon_pump(cv, c, s, col=WHITE, a=1.0, screen=NAVY):
    x, y = c
    cv.rect((x - 0.32 * s, y - 0.5 * s, x + 0.18 * s, y + 0.5 * s), fill=rgba(col, a), r=0.08 * s)
    cv.rect((x - 0.24 * s, y - 0.4 * s, x + 0.1 * s, y - 0.12 * s), fill=rgba(screen, a), r=0.03 * s)
    cv.rect((x - 0.4 * s, y + 0.44 * s, x + 0.26 * s, y + 0.56 * s), fill=rgba(col, a), r=0.03 * s)
    cv.line([(x + 0.18 * s, y - 0.25 * s), (x + 0.34 * s, y - 0.1 * s), (x + 0.34 * s, y + 0.25 * s), (x + 0.42 * s, y + 0.28 * s), (x + 0.42 * s, y - 0.18 * s)], rgba(col, a), 0.06 * s)

def icon_clock(cv, c, s, t, col=RED, a=1.0, face=WHITE):
    x, y = c
    cv.circle((x, y), 0.5 * s, fill=rgba(col, a))
    cv.circle((x, y), 0.4 * s, fill=rgba(face, a))
    for k in range(12):
        an = k / 12 * 2 * math.pi
        r0 = 0.33 * s if k % 3 else 0.29 * s
        cv.line([(x + r0 * math.sin(an), y - r0 * math.cos(an)), (x + 0.37 * s * math.sin(an), y - 0.37 * s * math.cos(an))], rgba(NAVY, a), 0.025 * s)
    am = t * 2.2; ah = t * 0.25
    cv.line([(x, y), (x + 0.3 * s * math.sin(am), y - 0.3 * s * math.cos(am))], rgba(RED, a), 0.04 * s)
    cv.line([(x, y), (x + 0.2 * s * math.sin(ah), y - 0.2 * s * math.cos(ah))], rgba(NAVY, a), 0.055 * s)
    cv.circle((x, y), 0.045 * s, fill=rgba(NAVY, a))
    # bells
    for sg in (-1, 1):
        cv.circle((x + sg * 0.33 * s, y - 0.47 * s), 0.12 * s, fill=rgba(col, a))

def icon_barrel(cv, c, s, a=1.0, col=(40, 52, 70)):
    x, y = c
    cv.rect((x - 0.36 * s, y - 0.5 * s, x + 0.36 * s, y + 0.5 * s), fill=rgba(col, a), r=0.1 * s)
    for yy in (-0.3, 0.0, 0.3):
        cv.rect((x - 0.38 * s, y + (yy - 0.035) * s, x + 0.38 * s, y + (yy + 0.035) * s), fill=rgba(BGRAY, a), r=0.02 * s)
    cv.circle((x, y - 0.15 * s), 0.09 * s, fill=rgba(WHITE, a))  # drop
    cv.poly([(x - 0.09 * s, y - 0.15 * s), (x + 0.09 * s, y - 0.15 * s), (x, y - 0.33 * s)], fill=rgba(WHITE, a))

def icon_door(cv, c, s, close_u, a=1.0, col=RED):
    x, y = c
    cv.rect((x - 0.36 * s, y - 0.55 * s, x + 0.36 * s, y + 0.55 * s), outline=rgba(col, a), width=0.07 * s)
    cv.rect((x - 0.3 * s, y - 0.49 * s, x + 0.3 * s, y + 0.49 * s), fill=rgba((255, 220, 150), a * 0.9 * (1 - close_u)))
    # door panel hinged left, width shrinks when open
    ww = 0.6 * s * (0.18 + 0.82 * close_u)
    skew = 0.08 * s * (1 - close_u)
    cv.poly([(x - 0.3 * s, y - 0.49 * s), (x - 0.3 * s + ww, y - 0.49 * s - skew), (x - 0.3 * s + ww, y + 0.49 * s + skew), (x - 0.3 * s, y + 0.49 * s)], fill=rgba(col, a))
    cv.circle((x - 0.3 * s + ww * 0.85, y), 0.035 * s, fill=rgba(WHITE, a * close_u))

def icon_tank(cv, c, s, a=1.0, col=BGRAY):
    x, y = c
    cv.rect((x - 0.38 * s, y - 0.38 * s, x + 0.38 * s, y + 0.52 * s), fill=rgba(col, a), r=0.1 * s)
    cv.poly([(x - 0.1 * s, y - 0.38 * s), (x + 0.18 * s, y - 0.38 * s), (x + 0.3 * s, y - 0.56 * s), (x + 0.02 * s, y - 0.56 * s)], fill=rgba(col, a))
    cv.rect((x - 0.32 * s, y - 0.55 * s, x - 0.06 * s, y - 0.44 * s), fill=rgba(col, a), r=0.04 * s)
    cv.circle((x, y + 0.16 * s), 0.15 * s, fill=rgba(NAVY, a))
    cv.poly([(x - 0.145 * s, y + 0.12 * s), (x + 0.145 * s, y + 0.12 * s), (x, y - 0.17 * s)], fill=rgba(NAVY, a))

def icon_gavel(cv, piv, s, ang, a=1.0):
    """piv = handle end (pivot). ang = screen angle (deg) from pivot towards head."""
    r = math.radians(ang)
    ux, uy = math.cos(r), math.sin(r)       # along handle
    nx, ny = -uy, ux                        # perpendicular
    L = 0.95 * s
    hx, hy = piv[0] + ux * L, piv[1] + uy * L
    def Q(c0, c1, w0, w1):
        return [(c0[0] + nx * w0, c0[1] + ny * w0), (c1[0] + nx * w0, c1[1] + ny * w0), (c1[0] + nx * w1, c1[1] + ny * w1), (c0[0] + nx * w1, c0[1] + ny * w1)]
    cv.line([piv, (hx, hy)], rgba((176, 116, 62), a), 0.08 * s)
    # head: rectangle centred on (hx,hy) oriented along n
    hw, hl = 0.17 * s, 0.34 * s
    c0 = (hx - ux * hw, hy - uy * hw); c1 = (hx + ux * hw, hy + uy * hw)
    cv.poly(Q(c0, c1, -hl, hl), fill=rgba((122, 72, 36), a))
    for b in (-hl, hl - 0.08 * s):
        cv.poly(Q((c0[0] - ux * 0.02 * s, c0[1] - uy * 0.02 * s), (c1[0] + ux * 0.02 * s, c1[1] + uy * 0.02 * s), b, b + 0.08 * s), fill=rgba((220, 175, 95), a))
    return (hx + nx * hl, hy + ny * hl)

def strike(cv, box, u, col=RED, w=12):
    if u <= 0: return
    x0, y0, x1, y1 = box
    xe = lerp(x0, x1, eout(u)); ye = lerp(y1, y0, eout(u))
    cv.line([(x0, y1), (xe, ye)], rgba(col, 1), w)

# ---------------------------------------------------------------- subtitles
KEY = {25, 26, 54, 55, 69, 77, 78, 87, 90, 130, 131, 132, 159, 160, 166, 172, 188, 226, 210, 211, 212}
def build_chunks():
    ch = []; cur = []
    for i, tk in enumerate(T):
        cur.append(i)
        w = tk['w']
        brk = w[-1] in '.,:?…' or len(cur) >= 3 or sum(len(T[j]['w']) + 1 for j in cur) > 15
        # keep key phrases together
        if i + 1 < len(T) and i in KEY and (i + 1) in KEY and w[-1] not in '.,:?…': brk = False
        if i in (130,): brk = False
        if brk: ch.append(cur); cur = []
    if cur: ch.append(cur)
    return ch
CHUNKS = build_chunks()

def draw_subs(cv, t):
    big = t >= S(213) - 0.1
    for k, c in enumerate(CHUNKS):
        t0 = S(c[0]) - 0.06
        t1 = S(CHUNKS[k + 1][0]) - 0.06 if k + 1 < len(CHUNKS) else E(c[-1]) + 0.6
        t1 = min(t1, E(c[-1]) + 0.9)
        if not (t0 <= t < t1): continue
        size = 92 if big else 80
        words = [(T[i]['w'], i) for i in c]
        widths = [cv.tlen(w, size) for w, _ in words]
        sp = size * 0.28
        total = sum(widths) + sp * (len(words) - 1)
        lines = [[0, len(words)]]
        if total > 880 and len(words) > 1:
            m = len(words) // 2; lines = [[0, m], [m, len(words)]]
        yc = 300
        for li, (a, b) in enumerate(lines):
            tw = sum(widths[a:b]) + sp * (b - a - 1)
            x = 530 - tw / 2
            y = yc + (li - (len(lines) - 1) / 2) * size * 1.12
            for j in range(a, b):
                w, i = words[j]
                ts = S(i) - 0.04
                if t >= ts:
                    u = prog(t, ts, ts + 0.16)
                    sc = 1 + 0.18 * (1 - eout(u))
                    col = RED if i in KEY else WHITE
                    fs = size * sc
                    cv.text((x + widths[j] / 2, y + 4), w, fs, rgba(DARK, 0.6), anchor='mm', stroke=13, stroke_fill=rgba(DARK, 0.6))
                    cv.text((x + widths[j] / 2, y), w, fs, rgba(col), anchor='mm', stroke=10, stroke_fill=rgba((8, 16, 30)))
                x += widths[j] + sp

# ---------------------------------------------------------------- post FX
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.6)) ** 2)
VIG = np.clip(1.08 - 0.55 * _r ** 2.2, 0.28, 1.0)[..., None].astype(np.float32)
del _yy, _xx, _r
_rng = np.random.default_rng(7)
GRAIN = [(_rng.normal(0, 5.0, (H // 2, W // 2)).astype(np.float32)) for _ in range(6)]

def finish(img, t, flash=0.0):
    a = np.asarray(img).astype(np.float32)
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    a = a + g
    if flash > 0: a = a * (1 - flash) + 255 * flash
    return np.clip(a, 0, 255).astype(np.uint8)

def map_base(cam, dim=1.0):
    m = map_image(cam.lon, cam.lat, cam.ppd)
    a = np.asarray(m).astype(np.float32) * VIG * dim
    return a

def hblur(a, sp):
    if sp <= 0.1: return a
    acc = a.copy(); n = 6
    for k in range(1, n): acc += np.roll(a, -int(k * 22 * sp), axis=1)
    return acc / n

def compose(map_arr, glow, cv):
    img = Image.fromarray(np.clip(map_arr, 0, 255).astype(np.uint8)).convert('RGBA')
    if glow is not None: img.alpha_composite(glow)
    img.alpha_composite(cv.final())
    return img.convert('RGB')

# ---------------------------------------------------------------- camera paths
def cam_lerp(a, b, u):
    # zoom in log space
    return Cam(lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.exp(lerp(math.log(a[2]), math.log(b[2]), u)))

def flyto(a, b, u, out_ppd):
    """arc fly: zoom out to out_ppd mid-way"""
    u = eio(u)
    c = cam_lerp(a, b, u)
    z = math.sin(math.pi * u)
    base = math.log(c.ppd)
    c.ppd = math.exp(lerp(base, math.log(out_ppd), z * 0.9)) if out_ppd < c.ppd else c.ppd
    return c

# ---------------------------------------------------------------- SCENES
FREEZES = []  # (time) filled below

def scene_hook(t):
    tf = E(26) + 0.02          # freeze on "límite"
    tt = min(t, tf)
    u = eout(prog(tt, 0.0, 6.6))
    cam = cam_lerp((-97, 38.5, 75), (-88, 23, 17.5), u)
    cam.lon += 0.6 * math.sin(tt * 0.5)
    if t >= tf: cam.ppd *= 1.04
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.18)
    us_a = 0.35 * (1 - prog(tt, 2.0, 4.0)) + 0.12
    country_fill(cv, cam, 'United States of America', BGRAY, 0.16 * us_a / 0.47, 0.9 * us_a, 3)
    ua = eout(prog(tt, S(3), S(3) + 0.3)) * (1 - prog(tt, 2.6, 3.0))
    if ua > 0:
        x, y = cam.xy(-98, 39)
        tag(cv, (x, y), 'ESTADOS UNIDOS', 40, ua, bg=NAVY, fg=WHITE)
    ha = eout(prog(tt, S(18) - 0.1, S(18) + 0.2)) * (1 - prog(tt, S(23) - 0.3, S(23)))
    if ha > 0:
        x, y = cam.xy(-99, 40)
        tag(cv, (x, y + 140), 'TU CASA', 32, ha, bg=WHITE, fg=NAVY)
    icons = [('fam', (-99, 40), S(11)), ('bill', (-102, 23.5), S(11) + 0.35), ('pump', (-74, 7.5), S(11) + 0.7)]
    for kind, ll, t0 in icons:
        if tt < t0: continue
        x, y = cam.xy(*ll)
        p = pop(tt, t0, 0.45)
        beat = 1 + 0.06 * math.sin((tt - t0) * 7.5)
        s = 120 * p * beat
        cv.circle((x, y), 92 * p, fill=rgba(RED, 0.88))
        pulse_ring(cv, (x, y), tt - t0, 92 * p, RED, 0.9)
        if kind == 'fam': icon_family(cv, (x, y + 6), s * 0.95)
        elif kind == 'bill': icon_bill(cv, (x, y), max(8, s * 1.05), rot=8)
        else: icon_pump(cv, (x, y), s * 0.92)
    # clock lands on family
    tc = S(23) - 0.25
    if tt > tc:
        fx, fy = cam.xy(-99, 40)
        u2 = prog(tt, tc, S(25))
        y = lerp(fy - 520, fy - 75, eout(u2))
        sq = 1 + 0.12 * math.sin(clamp((tt - S(25)) / 0.25) * math.pi) if tt > S(25) else 1
        icon_clock(cv, (fx + 105, y), 140 * sq, tt * 3, RED)
    draw_subs(cv, t)
    gl = glow_layer(cam, [])
    img = compose(map_base(cam, 0.95), gl, cv)
    return img, (0.28 * (1 - prog(t, tf, tf + 0.25)) if t >= tf else 0)

def card_bg(t, a, b, dim=0.55):
    u = ease(prog(t, 0, 1))
    return Cam(a[0] + b[0] * t, a[1] + b[1] * t, a[2] * (1 + b[2] * t))

def scene_permiso(t):
    t0 = S(27) - 0.15
    tf = E(42) + 0.02
    tt = min(t, tf)
    lt = tt - t0
    cam = Cam(-82 - 0.5 * lt, 33 - 0.25 * lt, 30 * (1 + 0.03 * lt))
    if t >= tf: cam.ppd *= 1.03
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.12)
    # document
    p = eout(prog(tt, t0, t0 + 0.5))
    cx, cy = 505, 1010 + (1 - p) * 500
    rot = (1 - p) * 8 + 1.5 * math.sin(lt * 0.9)
    doc = Image.new('RGBA', (720 * SS, 960 * SS), (0, 0, 0, 0)); dc = Canvas(doc)
    dc.rect((10, 10, 710, 950), fill=rgba((244, 246, 250)), r=26)
    dc.rect((10, 10, 710, 140), fill=rgba(NAVY), r=26); dc.rect((10, 100, 710, 140), fill=rgba(NAVY))
    dc.text((360, 75), 'PERMISO', 58, rgba(WHITE), 'Black')
    dc.text((360, 192), 'REUNIFICACIÓN FAMILIAR', 34, rgba(NAVY), 'XB')
    dc.rect((60, 250, 260, 490), fill=rgba((200, 210, 225)), r=14)
    icon_family(dc, (160, 380), 150, col=(110, 130, 160))
    for k, wd in enumerate([360, 300, 330, 250, 340]):
        dc.rect((300, 270 + k * 46, 300 + wd, 292 + k * 46), fill=rgba((195, 204, 218)), r=8)
    for k, wd in enumerate([600, 560, 590, 420]):
        dc.rect((60, 560 + k * 52, 60 + wd, 584 + k * 52), fill=rgba((210, 217, 228)), r=8)
    dc.text((60, 820), 'ESTATUS:', 30, rgba(NAVY), 'XB', anchor='lm')
    ok = tt < S(40)
    dc.text((215, 820), 'VIGENTE' if ok else 'SIN PROTECCIÓN', 30, rgba((30, 130, 80) if ok else RED), 'XB', anchor='lm')
    dc.circle((610, 830), 60, outline=rgba(NAVY, 0.6), width=5)
    dc.text((610, 830), 'EE.UU.', 22, rgba(NAVY, 0.7), 'XB')
    # stamp
    ts = S(40) - 0.05
    if tt > ts - 0.15:
        u = prog(tt, ts - 0.15, ts)
        sc = lerp(2.6, 1.0, ein(u))
        sa = clamp(u * 1.5)
        st = Image.new('RGBA', (600 * SS, 170 * SS), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([12, 12, 600 * SS - 12, 170 * SS - 12], radius=24, outline=rgba(RED), width=12 * SS)
        sd.text((300 * SS, 88 * SS), 'CANCELADO', font=font(92 * SS, 'Black'), fill=rgba(RED), anchor='mm')
        noise = Image.fromarray((np.random.default_rng(3).random((170 * SS // 4, 600 * SS // 4)) > 0.18).astype(np.uint8) * 255).resize(st.size)
        st.putalpha(ImageChops.multiply(st.getchannel('A'), noise))
        dc.paste(st, (360, 560), scale=sc, alpha=sa * 0.95, rot=-12)
    cv.paste(doc, (cx, cy), scale=1.0, alpha=1, rot=rot)
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.5), None, cv)
    sh = 0
    if t > ts and t < ts + 0.25: sh = (1 - prog(t, ts, ts + 0.25)) * 0.25
    fl = (0.28 * (1 - prog(t, tf, tf + 0.25)) if t >= tf else 0) + sh
    return img, fl

SEVEN = [('Colombia', 56, (40, 40)), ('Cuba', 57, (40, -40)), ('Ecuador', 58, (-40, 30)), ('El Salvador', 59, (-60, 60)),
         ('Guatemala', 61, (-90, -50)), ('Haiti', 62, (60, 30)), ('Honduras', 64, (60, 70))]
US_PT = (-88.5, 31.0)

def bez(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])

def scene_paises(t):
    t0 = S(43) - 0.1
    lt = t - t0
    cam = cam_lerp((-84, 17.5, 24), (-82.5, 15.5, 30.5), eio(prog(t, t0, S(67))))
    cam.lon += 0.4 * math.sin(lt * 0.6)
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.2)
    country_fill(cv, cam, 'United States of America', BGRAY, 0.1, 0.5, 2)
    tcut = E(64) + 0.02
    glows = []
    for name, idx, off in SEVEN:
        ts = S(idx) - 0.05
        if t < ts: continue
        a = eout(prog(t, ts, ts + 0.3))
        flash = 1 - prog(t, ts, ts + 0.6)
        country_fill(cv, cam, name, RED, 0.55 * a + 0.25 * flash, 1.0 * a, 3)
        glows.append((name, RED, a * (0.6 + 0.4 * flash)))
    # routes
    usx, usy = cam.xy(*US_PT)
    for k, (name, idx, off) in enumerate(SEVEN):
        ts = S(idx) + 0.05
        if t < ts: continue
        p0 = cam.xy(*CENT[name]); p2 = (usx + (k - 3) * 14, usy + 20)
        mid = ((p0[0] + p2[0]) / 2 + (90 if p0[0] > p2[0] else -90), (p0[1] + p2[1]) / 2 - 60)
        ud = eout(prog(t, ts, ts + 0.8))
        cut = prog(t, tcut + k * 0.04, tcut + k * 0.04 + 0.25)
        n = 40
        pts = [bez(p0, mid, p2, ud * j / n) for j in range(n + 1)]
        if cut > 0:
            # split at 70%: remove tail beyond and fade
            m = int(n * 0.62)
            seg = pts[:min(len(pts), m)]
            fa = 1 - cut
            cv.line(seg, rgba(WHITE, 0.85), 4)
            tail = pts[m + 3:]
            if len(tail) > 1: cv.line(tail, rgba(WHITE, 0.85 * fa), 4)
            bx, by = pts[min(m + 1, len(pts) - 1)]
            sz = 18 * eout(cut * 2)
            cv.line([(bx - sz, by - sz), (bx + sz, by + sz)], rgba(RED), 7); cv.line([(bx - sz, by + sz), (bx + sz, by - sz)], rgba(RED), 7)
        else:
            cv.line(pts, rgba(WHITE, 0.85), 4)
            # moving dots
            for d in range(3):
                uu = ((lt * 0.7 + d / 3) % 1.0) * ud
                cv.circle(bez(p0, mid, p2, uu), 5, fill=rgba(RED))
        if ud < 1: cv.circle(pts[-1], 7, fill=rgba(WHITE))
    # US pin
    if t > S(56):
        a = eout(prog(t, S(56), S(56) + 0.4))
        cv.circle((usx, usy), 14, fill=rgba(WHITE, a)); cv.circle((usx, usy), 7, fill=rgba(NAVY, a))
        tag(cv, (usx + 30, usy), 'EE.UU.', 30, a, bg=NAVY, fg=WHITE, anchor='lm')
    # labels
    for name, idx, off in SEVEN:
        ts = S(idx) - 0.05
        if t < ts: continue
        x, y = cam.xy(*CENT[name])
        lx, ly = x + off[0], y + off[1]
        a = eout(prog(t, ts, ts + 0.25))
        cv.line([(x, y), (lx, ly)], rgba(WHITE, 0.8 * a), 2)
        cv.circle((x, y), 6, fill=rgba(WHITE, a))
        disp = {'Haiti': 'HAITÍ'}.get(name, name.upper())
        tag(cv, (lx, ly), disp, 30, a, anchor='lm' if off[0] > 0 else 'rm', sc=0.85 + 0.15 * pop(t, ts, 0.3))
    # title card before names
    if t < S(56) + 0.4:
        a = eout(prog(t, S(49), S(49) + 0.35)) * (1 - prog(t, S(56), S(56) + 0.4))
        if a > 0:
            panel(cv, (130, 1380, 880, 1580), a)
            cv.text((505, 1440), 'REUNIFICACIÓN FAMILIAR', 40, rgba(WHITE, a), 'Black')
            cv.text((505, 1515), 'CANCELADA', 52, rgba(RED, a), 'Black')
    # counter badge
    n_on = sum(1 for _, idx, _ in SEVEN if t >= S(idx) - 0.05)
    if t > S(54) - 0.1:
        a = eout(prog(t, S(54) - 0.1, S(54) + 0.3))
        panel(cv, (90, 1640, 420, 1760), a, r=22)
        cv.text((150, 1700), str(max(n_on, 0) if n_on else 7), 70, rgba(RED, a), 'DB')
        cv.text((205, 1700), 'PAÍSES' if n_on == 0 else f'DE 7 PAÍSES', 30, rgba(WHITE, a), 'XB', anchor='lm')
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.95), glow_layer(cam, glows), cv)
    return img, 0

def scene_carta(t):
    t0 = S(67) - 0.12
    tf = E(87) + 0.02
    tt = min(t, tf)
    lt = tt - t0
    cam = Cam(-80 + 0.6 * lt, 30 - 0.3 * lt, 22 * (1 + 0.025 * lt))
    if t >= tf: cam.ppd *= 1.03
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.12)
    # envelope
    tout = S(77) - 0.35
    if tt < tout + 0.4:
        fall = prog(tt, t0, t0 + 0.55)
        y = lerp(-300, 980, ein(fall) if fall < 1 else 1)
        if fall >= 1: y = 980 - 40 * math.sin(clamp((tt - t0 - 0.55) / 0.3) * math.pi) * (1 - clamp((tt - t0 - 0.55) / 0.3))
        x = 505
        ex = prog(tt, tout, tout + 0.4)
        a = 1 - ex; y -= 300 * eio(ex); sc = 1 - 0.4 * ex
        W2, H2 = 600 * sc, 380 * sc
        op = eout(prog(tt, t0 + 0.75, t0 + 1.15))
        lift = eout(prog(tt, t0 + 1.05, t0 + 1.6))
        # back
        cv.rect((x - W2 / 2, y - H2 / 2, x + W2 / 2, y + H2 / 2), fill=rgba((214, 222, 234), a), r=12)
        # open flap (pointing up)
        if op > 0:
            cv.poly([(x - W2 / 2, y - H2 / 2), (x + W2 / 2, y - H2 / 2), (x, y - H2 / 2 - H2 * 0.55 * op)], fill=rgba((190, 200, 216), a))
        # letter
        ly = y - H2 * 0.05 - 230 * sc * lift
        cv.rect((x - W2 * 0.42, ly - H2 * 0.45, x + W2 * 0.42, ly + H2 * 0.4), fill=rgba(WHITE, a), r=8)
        cv.text((x, ly - H2 * 0.3), 'AVISO', 40 * sc, rgba(RED, a), 'Black')
        for k in range(3): cv.rect((x - W2 * 0.33, ly - H2 * 0.12 + k * 28 * sc, x + W2 * (0.33 - 0.1 * k), ly - H2 * 0.12 + k * 28 * sc + 12 * sc), fill=rgba((200, 208, 220), a), r=5)
        # front pocket
        cv.poly([(x - W2 / 2, y - H2 / 2 + 2), (x, y + H2 * 0.08), (x + W2 / 2, y - H2 / 2 + 2), (x + W2 / 2, y + H2 / 2), (x - W2 / 2, y + H2 / 2)], fill=rgba((236, 240, 246), a))
        cv.line([(x - W2 / 2, y + H2 / 2), (x, y + H2 * 0.02), (x + W2 / 2, y + H2 / 2)], rgba((190, 200, 216), a), 3)
        if op <= 0:
            cv.poly([(x - W2 / 2, y - H2 / 2), (x + W2 / 2, y - H2 / 2), (x, y + H2 * 0.1)], fill=rgba((200, 210, 226), a))
        cv.circle((x, y - H2 * 0.1 if op <= 0 else y + 1e9), 26 * sc, fill=rgba(RED, a))
    # countdown
    tcs = S(77) - 0.1
    if tt > tcs:
        a = eout(prog(tt, tcs, tcs + 0.3))
        p = pop(tt, tcs, 0.4)
        u = prog(tt, S(78) + 0.25, E(87) - 0.05)
        val = int(round(60 * (1 - eio(u) if u < 1 else 0)))
        cx, cy = 505, 860
        R = 230 * p
        cv.circle((cx, cy), R + 20, fill=rgba(NAVY, 0.88 * a))
        cv.arc((cx, cy), R, 0, 360, rgba(BGRAY, 0.35 * a), 16)
        frac = val / 60
        if frac > 0: cv.arc((cx, cy), R, -90, -90 + 360 * frac, rgba(RED, a), 16)
        cv.text((cx, cy - 18), str(val), 190 * p, rgba(WHITE, a), 'DB')
        cv.text((cx, cy + 120 * p), 'DÍAS', 50 * p, rgba(RED, a), 'Black')
    # cards
    for k, (lab, idx) in enumerate([('PERMISO', 82), ('TRABAJO', 87)]):
        ts = S(idx - 3) - 0.05 if k == 0 else S(83) + 0.05
        if tt < ts: continue
        a = eout(prog(tt, ts, ts + 0.3))
        x = 300 + k * 410; y = 1330 + 30 * (1 - a)
        box = (x - 185, y - 85, x + 185, y + 85)
        cv.rect((box[0] + 6, box[1] + 10, box[2] + 6, box[3] + 10), fill=rgba(DARK, 0.5 * a), r=20)
        cv.rect(box, fill=rgba(WHITE, a), r=20)
        cv.text((x, y), lab, 54, rgba(NAVY, a), 'Black')
        su = prog(tt, S(idx) + 0.05, S(idx) + 0.35)
        if su > 0:
            cv.rect(box, fill=rgba((40, 0, 0), 0.25 * su), r=20)
            strike(cv, (box[0] + 20, box[1] + 25, box[2] - 20, box[3] - 25), su, RED, 14)
            strike(cv, (box[0] + 20, box[3] - 25, box[2] - 20, box[1] + 25), su, RED, 14) if False else None
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.5), None, cv)
    return img, (0.28 * (1 - prog(t, tf, tf + 0.25)) if t >= tf else 0)

def scene_cifras(t):
    t0 = E(87) + 0.32
    lt = t - t0
    cam = Cam(-88 + 0.5 * lt, 20 + 0.15 * lt, 17 * (1 + 0.02 * lt))
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.15)
    country_fill(cv, cam, 'United States of America', BGRAY, 0.08, 0.35, 2)
    tg = S(102) - 0.3   # gavel phase start
    part1 = 1 - prog(t, tg, tg + 0.35)
    # counter
    if part1 > 0:
        a = eout(prog(t, t0, t0 + 0.3)) * part1
        u = eout(prog(t, S(88), S(91)))
        val = int(round(25000 * u))
        s = f'{val:,}'.replace(',', '.') + ('+' if u >= 1 else '')
        panel(cv, (110, 560, 900, 900), a)
        cv.text((505, 690), s, 150, rgba(WHITE, a), 'DB')
        cv.text((505, 820), 'PERSONAS', 46, rgba(RED, a), 'Black')
        # timeline
        ta = S(96) - 0.1
        if t > ta:
            a2 = eout(prog(t, ta, ta + 0.35)) * part1
            y = 1260; xs = {2007: 160, 2023: 610, 2026: 840}
            cv.line([(160, y), (840, y)], rgba(WHITE, 0.8 * a2), 10)
            fu = eio(prog(t, S(100), E(101) + 0.1))
            if fu > 0: cv.line([(610, y), (lerp(610, 840, fu), y)], rgba(RED, a2), 18)
            for yr, x in xs.items():
                hot = yr != 2007 and fu > 0.01
                cv.circle((x, y), 22, fill=rgba(RED if hot else WHITE, a2))
                cv.text((x, y + 70), str(yr), 46, rgba(RED if (yr == 2023 and fu > 0) else WHITE, a2), 'Black')
            if fu > 0.3:
                a3 = a2 * prog(fu, 0.3, 0.8)
                tag(cv, (725, y - 80), 'MÁS DE LA MITAD', 30, a3, bg=RED, fg=WHITE)
            cv.text((160, y - 70), 'INICIO', 26, rgba(BGRAY, a2), 'XB')
    # gavel
    if t > tg:
        a = eout(prog(t, tg, tg + 0.3))
        boxes = [('ENERO', 103, (300, 1080), 'FRENADO'), ('HOY', 110, (705, 1080), 'OTRA VEZ')]
        for lab, idx, (x, y), sub in boxes:
            ts = S(idx) + 0.1
            hit = t >= ts
            sc = 1 + (0.12 * (1 - prog(t, ts, ts + 0.25)) if hit else 0)
            panel(cv, (x - 170 * sc, y - 95 * sc, x + 170 * sc, y + 95 * sc), a, col=RED if hit else NAVY)
            cv.text((x, y - 12), lab, 70 * sc, rgba(WHITE, a), 'Black')
            if hit: cv.text((x, y + 55), sub, 28, rgba(WHITE, a * prog(t, ts, ts + 0.2)), 'XB')
        # which target
        cur = 0 if t < S(110) - 0.6 else 1
        (lab, idx, (x, y), _) = boxes[cur]
        ts = S(idx) + 0.1
        hit_ang, up_ang = 140.0, 200.0
        if t < ts - 0.4: ang = up_ang - 8 * math.sin(t * 3)
        elif t < ts - 0.12: ang = lerp(up_ang, up_ang + 15, ease(prog(t, ts - 0.4, ts - 0.12)))
        elif t < ts: ang = lerp(up_ang + 15, hit_ang, ein(prog(t, ts - 0.12, ts)))
        else: ang = lerp(hit_ang, up_ang, eout(prog(t, ts + 0.08, ts + 0.6)))
        L = 0.95 * 260
        r = math.radians(hit_ang)
        # pivot chosen so that at hit the head's lower face sits on box top
        hx, hy = x - 10, y - 95 - 0.34 * 260
        pivx, pivy = hx - math.cos(r) * L, hy - math.sin(r) * L
        if cur == 1 and t < S(110) - 0.25:
            mv = eio(prog(t, S(110) - 0.6, S(110) - 0.25))
            x0b = boxes[0][2][0]
            pivx = lerp(x0b - 10 - math.cos(r) * L, pivx, mv)
        icon_gavel(cv, (pivx, pivy), 260, ang, a)
        if t >= ts and t < ts + 0.3:
            u = prog(t, ts, ts + 0.3)
            for k in range(8):
                an = k / 8 * 2 * math.pi
                r0, r1 = 120 + 80 * u, 150 + 110 * u
                cv.line([(x + r0 * math.cos(an), y - 95 + r0 * 0.5 * math.sin(an)), (x + r1 * math.cos(an), y - 95 + r1 * 0.5 * math.sin(an))], rgba(WHITE, 1 - u), 6)
        cv.text((505, 1330), 'UN JUEZ FRENÓ EL PRIMER INTENTO', 32, rgba(BGRAY, a * (1 - prog(t, S(110) - 0.5, S(110) - 0.25))), 'XB')
        cv.text((505, 1330), 'NUEVO INTENTO', 36, rgba(RED, a * prog(t, S(110) + 0.1, S(110) + 0.4)), 'Black')
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.6), None, cv)
    fl = 0
    for idx in (103, 110):
        ts = S(idx) + 0.1
        if ts <= t < ts + 0.15: fl = 0.18 * (1 - prog(t, ts, ts + 0.15))
    return img, fl

CAM_MEX = (-101.5, 23.0, 33)
def scene_mexico(t):
    t0 = S(115) - 0.05
    tw = S(120) - 0.1  # end whip
    if t < tw:
        u = prog(t, t0, tw)
        cam = flyto((-70, 19, 17), CAM_MEX, u, 13)
    else:
        lt = t - tw
        cam = Cam(CAM_MEX[0] + 0.25 * lt, CAM_MEX[1] - 0.1 * lt, CAM_MEX[2] * (1 + 0.018 * lt))
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.2)
    glows = []
    tm = S(123) - 0.1
    if t > tm:
        a = eout(prog(t, tm, tm + 0.4))
        country_fill(cv, cam, 'Mexico', RED, 0.42 * a, 1.0 * a, 3)
        glows.append(('Mexico', RED, a))
        x, y = cam.xy(-102, 24.5)
        tag(cv, (x, y), 'MÉXICO', 36, a, sc=0.8 + 0.2 * pop(t, tm, 0.35))
    # line chart card
    tc0, tc1 = S(124) - 0.15, S(142) - 0.1
    if tc0 < t < tc1 + 0.4:
        a = eout(prog(t, tc0, tc0 + 0.35)) * (1 - prog(t, tc1, tc1 + 0.35))
        box = (80, 1000, 900, 1560)
        panel(cv, box, a)
        cv.text((120, 1045), 'PESOS POR DÓLAR', 30, rgba(BGRAY, a), 'XB', anchor='lm')
        gx0, gx1, gy0, gy1 = 130, 860, 1110, 1500
        def Y(v): return lerp(gy1, gy0, (v - 17.0) / (20.8 - 17.0))
        # 20 line
        y20 = Y(20.0)
        for xx in range(gx0, gx1, 34): cv.line([(xx, y20), (xx + 18, y20)], rgba(WHITE, 0.7 * a), 3)
        cv.text((gx0, y20 - 28), '20', 34, rgba(WHITE, a), 'Black', anchor='lm')
        # data shape (illustrative trend crossing 20 at the end)
        xs = np.linspace(0, 1, 60)
        vs = 17.6 + 1.1 * xs + 0.35 * np.sin(xs * 9) + 0.22 * np.sin(xs * 23 + 1) + 1.0 * xs ** 6
        vs[-1] = 20.25
        du = eio(prog(t, S(125), S(130) + 0.15))
        n = max(2, int(len(xs) * du))
        pts = [(lerp(gx0, gx1, xs[i]), Y(vs[i])) for i in range(n)]
        # area
        cv.poly(pts + [(pts[-1][0], gy1), (pts[0][0], gy1)], fill=rgba(RED, 0.18 * a))
        cv.line(pts, rgba(RED, a), 7)
        cv.circle(pts[-1], 12, fill=rgba(WHITE, a))
        if t > S(130) - 0.05:
            p = pop(t, S(130) - 0.05, 0.4)
            cv.rect((540 - 10, 1120, 870, 1250), fill=rgba(RED, a), r=18) if p > 0.05 else None
            cv.text((700, 1170), '20', 92 * p, rgba(WHITE, a), 'DB')
            cv.text((700, 1228), 'POR DÓLAR', 28 * p, rgba(WHITE, a), 'Black')
        if t > S(133):
            cv.text((505, 1530), 'NIVEL QUE NO SE VEÍA EN MÁS DE UN AÑO', 26, rgba(BGRAY, a * prog(t, S(133), S(133) + 0.3)), 'XB')
    # bill flight
    tb = S(150) - 0.1; ta = S(153) + 0.25
    if t > tb:
        p0 = cam.xy(-97, 37.5); p2 = cam.xy(-99.1, 19.4)
        mid = ((p0[0] + p2[0]) / 2 + 260, (p0[1] + p2[1]) / 2 - 80)
        u = prog(t, tb, ta)
        a = eout(prog(t, tb, tb + 0.2))
        if u < 1:
            # trail
            tr = [bez(p0, mid, p2, eio(u) * j / 20) for j in range(21)]
            cv.line(tr, rgba(WHITE, 0.5 * a), 4)
            pos = bez(p0, mid, p2, eio(u))
            icon_bill(cv, pos, 230 * (1 - 0.25 * u) * pop(t, tb, 0.3), a=a, rot=15 * math.sin(u * 6))
            if u < 0.15: tag(cv, (p0[0], p0[1] - 110), '100 USD', 32, a, bg=NAVY, fg=WHITE)
        else:
            # pile of pesos grows
            g = prog(t, ta, S(160) + 0.1)
            nb = int(1 + 11 * eout(g))
            for k in range(nb):
                bob = pop(t, ta + k * 0.07, 0.25)
                icon_bill(cv, (p2[0] + ((k * 37) % 50) - 25, p2[1] + 70 - k * 20 * bob), 210, a=1, label='MXN', bg=(240, 214, 224), fg=(150, 40, 80), rot=(k * 17) % 11 - 5)
            val = int(round(2000 * eout(g)))
            box = (p2[0] - 230, p2[1] + 150, p2[0] + 230, p2[1] + 300)
            panel(cv, box, 1, col=NAVY)
            cv.text((p2[0], p2[1] + 205), f'${val:,}'.replace(',', '.'), 72, rgba(WHITE), 'DB')
            cv.text((p2[0], p2[1] + 265), 'PESOS', 30, rgba(RED), 'Black')
            tag(cv, (p2[0], p2[1] - 200), '100 USD = 2.000 MXN', 30, prog(t, S(159), S(159) + 0.3), bg=RED, fg=WHITE)
    draw_subs(cv, t)
    mb = map_base(cam, 0.95)
    if t0 < t < tw: mb = hblur(mb, math.sin(math.pi * prog(t, t0, tw)))
    img = compose(mb, glow_layer(cam, glows), cv)
    return img, 0

CAM_IRAN = (53.5, 30.5, 30)
def scene_petroleo(t):
    t0 = S(161) - 0.1
    tf0 = S(173) + 0.05; tf1 = S(183) - 0.35
    if t < tf0:
        lt = t - t0
        cam = Cam(-92 + 0.35 * lt, 25 + 0.1 * lt, 26 * (1 + 0.02 * lt))
        a0 = cam
    elif t < tf1:
        st = Cam(-92 + 0.35 * (tf0 - t0), 25 + 0.1 * (tf0 - t0), 26 * (1 + 0.02 * (tf0 - t0)))
        cam = flyto((st.lon, st.lat, st.ppd), CAM_IRAN, prog(t, tf0, tf1), 11)
    else:
        lt = t - tf1
        cam = Cam(CAM_IRAN[0] - 0.2 * lt, CAM_IRAN[1] + 0.05 * lt, CAM_IRAN[2] * (1 + 0.02 * lt))
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.2)
    glows = []
    # barrel phase
    tbo = S(173) - 0.1
    if t < tbo + 0.35:
        a = eout(prog(t, t0, t0 + 0.35)) * (1 - prog(t, tbo, tbo + 0.3))
        panel(cv, (130, 640, 880, 1500), a)
        cv.text((505, 720), 'PETRÓLEO', 54, rgba(WHITE, a), 'Black')
        icon_barrel(cv, (360, 1060), 330 * pop(t, t0, 0.4), a)
        # red arrow falling
        fu = eout(prog(t, S(168) - 0.1, S(169) + 0.3))
        ax = 690; ay0 = 860; ay1 = lerp(ay0 + 40, 1240, fu)
        cv.line([(ax, ay0), (ax, ay1)], rgba(RED, a), 34)
        cv.poly([(ax - 60, ay1 - 10), (ax + 60, ay1 - 10), (ax, ay1 + 70)], fill=rgba(RED, a))
        if t > S(169) - 0.05:
            p = pop(t, S(172) - 0.1, 0.4)
            cv.text((505, 1330), 'MÁS DE', 34, rgba(BGRAY, a * prog(t, S(169), S(169) + 0.3)), 'XB')
            cv.text((505, 1420), '-5%', 140 * max(p, 0.01), rgba(RED, a), 'DB')
    # Iran
    ti = S(183) - 0.3
    if t > ti:
        a = eout(prog(t, ti, ti + 0.4))
        country_fill(cv, cam, 'Iran', RED, 0.45 * a, a, 3)
        glows.append(('Iran', RED, a))
        x, y = cam.xy(*CENT['Iran'])
        tag(cv, (x, y - 10), 'IRÁN', 40, a, sc=0.8 + 0.2 * pop(t, ti, 0.35))
        pulse_ring(cv, (x, y), t - ti, 60, RED, a * (1 - prog(t, S(186), S(186) + 0.4)))
    # gas pump
    tp = S(186) - 0.2
    if t > tp:
        a = eout(prog(t, tp, tp + 0.35))
        panel(cv, (130, 1060, 880, 1560), a)
        icon_pump(cv, (330, 1300), 340 * pop(t, tp, 0.4), WHITE, a)
        # price gauge going down softly
        gu = ease(prog(t, S(188), S(190) + 0.5))
        gx, gy = 650, 1330
        cv.arc((gx, gy), 130, 180, 360, rgba(BGRAY, 0.5 * a), 18)
        ang = math.radians(lerp(-30, -120, gu))
        cv.arc((gx, gy), 130, 180, 360 + math.degrees(ang), rgba(RED, a), 18)
        cv.line([(gx, gy), (gx + 110 * math.cos(ang), gy + 110 * math.sin(ang))], rgba(WHITE, a), 10)
        cv.circle((gx, gy), 16, fill=rgba(WHITE, a))
        cv.text((gx, gy + 60), 'PRECIO', 32, rgba(WHITE, a), 'Black')
        cv.text((gx - 150, gy + 20), '▼', 40, rgba(RED, a * (0.6 + 0.4 * math.sin(t * 8))), 'Black')
        if t > S(189) - 0.05:
            p = pop(t, S(189) - 0.05, 0.45)
            cv.circle((790, 1130), 70 * p, fill=rgba(RED, a))
            cv.text((790, 1132), '?', 100 * p, rgba(WHITE, a), 'Black')
    draw_subs(cv, t)
    mb = map_base(cam, 0.85 if t > tf0 else 0.65)
    if tf0 < t < tf1: mb = hblur(mb, 0.8 * math.sin(math.pi * prog(t, tf0, tf1)))
    img = compose(mb, glow_layer(cam, glows), cv)
    return img, 0

def scene_resumen(t):
    t0 = S(191) - 0.12
    tf = E(212) + 0.02
    tt = min(t, tf)
    lt = tt - t0
    cam = Cam(-90 + 0.8 * lt, 22 + 0.2 * lt, 15 * (1 + 0.03 * lt))
    if t >= tf: cam.ppd *= 1.04
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.15)
    items = [(225, 192, 'door', 'FAMILIA', RED), (505, 197, 'dollar', 'REMESA', WHITE), (785, 202, 'tank', 'GASOLINA', BGRAY)]
    for x, idx, kind, lab, col in items:
        ts = S(idx) - 0.1
        if tt < ts: continue
        p = pop(tt, ts, 0.4)
        a = clamp(p)
        y = 1000
        cv.circle((x, y), 125 * p, fill=rgba(NAVY, 0.92))
        cv.circle((x, y), 125 * p, outline=rgba(col, a), width=6)
        if kind == 'door':
            icon_door(cv, (x, y), 165 * p, ease(prog(tt, ts + 0.2, ts + 0.7)), a, RED)
        elif kind == 'dollar':
            g = eout(prog(tt, ts + 0.1, ts + 0.9))
            cv.text((x, y + 5), '$', (110 + 60 * g) * p, rgba(WHITE, a), 'DB')
            cv.poly([(x + 70, y - 40 - 30 * g), (x + 100, y - 40 - 30 * g), (x + 85, y - 75 - 30 * g)], fill=rgba(WHITE, a))
        else:
            icon_tank(cv, (x, y), 170 * p, a, BGRAY)
        cv.text((x, y + 175), lab, 34, rgba(col, a), 'Black')
    # un solo día
    td = S(210) - 0.1
    if tt > td:
        p = pop(tt, td, 0.4)
        panel(cv, (230, 1300, 780, 1480), clamp(p), col=RED, border=False)
        cv.text((505, 1390), '1 SOLO DÍA', 76 * p, rgba(WHITE), 'Black')
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.6), None, cv)
    return img, (0.3 * (1 - prog(t, tf, tf + 0.25)) if t >= tf else 0)

def scene_pregunta(t):
    t0 = E(212) + 0.3
    lt = t - t0
    cam = Cam(-95 + 0.6 * lt, 25, 18 * (1 + 0.03 * lt))
    cv = Canvas()
    draw_graticule(cv, cam); draw_borders(cv, cam, 0.12)
    a = eout(prog(t, t0, t0 + 0.35))
    cy = 1040 + 60 * (1 - a)
    panel(cv, (100, cy - 360, 900, cy + 400), a, r=36)
    cv.text((500, cy - 290), 'ENCUESTA', 30, rgba(BGRAY, a), 'XB')
    cv.text((500, cy - 220), '¿Cuál te pega más?', 54, rgba(WHITE, a), 'Black')
    opts = [('👨‍👩‍👧', 'La familia', 221), ('💵', 'La remesa', 223), ('⛽', 'La gasolina', 226)]
    emo = []
    for k, (e, lab, idx) in enumerate(opts):
        ts = S(idx) - 0.15
        y = cy - 90 + k * 160
        if t < ts:
            continue
        p = pop(t, ts, 0.4)
        hl = 1 - prog(t, ts + 0.1, ts + 0.6)
        x0, x1 = 150, 850
        cv.rect((x0, y - 62, x1, y + 62), fill=rgba(WHITE, 0.96 * clamp(p)), r=31)
        cv.rect((x0, y - 62, x1, y + 62), outline=rgba(RED, hl), width=6, r=31)
        cv.circle((x1 - 70, y), 26, outline=rgba(NAVY, clamp(p)), width=6)
        if hl > 0: cv.circle((x1 - 70, y), 14 * hl, fill=rgba(RED, hl))
        cv.text((x0 + 150, y + 2), lab, 50 * (0.9 + 0.1 * p), rgba(NAVY, clamp(p)), 'Black', anchor='lm')
        emo.append((e, (x0 + 75, y), clamp(p)))
    # comments bubble
    tc = S(227) - 0.1
    if t > tc:
        p = pop(t, tc, 0.4)
        bx, by = 500, cy + 470
        cv.rect((bx - 300 * p, by - 55 * p, bx + 300 * p, by + 55 * p), fill=rgba(RED), r=55 * p)
        cv.poly([(bx - 200 * p, by + 40 * p), (bx - 150 * p, by + 40 * p), (bx - 210 * p, by + 90 * p)], fill=rgba(RED))
        cv.text((bx, by + 2), 'COMENTA 👇' if False else 'TE LEO EN COMENTARIOS', 32 * p, rgba(WHITE), 'Black')
    draw_subs(cv, t)
    img = compose(map_base(cam, 0.5), None, cv)
    for e, (x, y), p in emo:
        im = emoji_img(e, 84)
        sc = 0.6 + 0.4 * p
        im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
        img.paste(im2, (int(x - im2.width / 2), int(y - im2.height / 2)), im2)
    return img, 0

SCENES = [
    (0.0, scene_hook),
    (S(27) - 0.15, scene_permiso),
    (E(42) + 0.4, scene_paises),
    (S(67) - 0.12, scene_carta),
    (E(87) + 0.32, scene_cifras),
    (S(115) - 0.05, scene_mexico),
    (S(161) - 0.1, scene_petroleo),
    (S(191) - 0.12, scene_resumen),
    (E(212) + 0.3, scene_pregunta),
]
XF = 0.16  # crossfade

def frame(t):
    idx = max(i for i, (s, _) in enumerate(SCENES) if t >= s)
    img, fl = SCENES[idx][1](t)
    # crossfade from previous for first XF seconds (skip after freezes: cut hard)
    s0 = SCENES[idx][0]
    if idx > 0 and t < s0 + XF and idx not in (1, 2, 4, 8):
        prev, _ = SCENES[idx - 1][1](t)
        u = prog(t, s0, s0 + XF)
        img = Image.blend(prev, img, ease(u))
    return finish(img, t, fl)

def render_range(a, b, out):
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '9', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(frame(f / FPS).tobytes())
        if f % 60 == 0: print(out, f, flush=True)
    ff.stdin.close(); ff.wait()

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            Image.fromarray(frame(float(ts))).save(f'{WORK}/still_{float(ts):05.2f}.jpg', quality=90)
    elif sys.argv[1] == 'range':
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == 'info':
        print(NFRAMES, [round(s, 2) for s, _ in SCENES])
