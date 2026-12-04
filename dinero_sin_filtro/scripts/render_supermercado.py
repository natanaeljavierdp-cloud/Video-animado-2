# Dinero Sin Filtro — "El supermercado está diseñado así"
# Render 2D (Pillow + numpy) -> ffmpeg. Uso: python3 render_supermercado.py WORKDIR WORKER NWORKERS
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

WD = sys.argv[1]; WK = int(sys.argv[2]); NW = int(sys.argv[3])
HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
W, H, FPS = 1080, 1920, 24
DUR = 51.80
NF = int(round(DUR * FPS))

BLACK = (0x11, 0x11, 0x11); GREEN = (0x1F, 0xA3, 0x5B); GRAY = (0x8A, 0x8A, 0x8A)
RED = (0xD9, 0x3B, 0x30); DARK = (0x0E, 0x0F, 0x0E); BONE = (0xF7, 0xF5, 0xF0); WHITE = (255, 255, 255)

FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
if not os.path.exists(FM):
    FM = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, t0, d=0.35): return ease((t - t0) / d)

# ---------------- escenas (inicio, fin, modo) ----------------
SCENES = [
    (0.00, 5.55, "dark"),
    (5.55, 8.30, "dark"),
    (8.30, 13.90, "light"),
    (13.90, 22.10, "dark"),
    (22.10, 28.20, "light"),
    (28.20, 33.55, "dark"),
    (33.55, 40.10, "dark"),
    (40.10, 46.20, "light"),
    (46.20, DUR + 1, "dark"),
]
TRANS = {5.55: "sweep", 8.30: "flash", 13.90: "sweep", 22.10: "sweep", 28.20: "flash",
         33.55: "sweep", 40.10: "flash", 46.20: "sweep"}
FREEZES = [7.32, 13.18, 30.34, 39.16]   # frases fuertes: freeze + golpe + sello

# ---------------- recursos precomputados ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.62 * np.clip((((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2) - 0.25, 0, 1) ** 1.2
VIG = vig[..., None]
rng = np.random.default_rng(3)
GRAIN = [(rng.standard_normal((H // 2, W // 2)).astype(np.float32)) for _ in range(8)]
GRAIN = [np.kron(g, np.ones((2, 2), np.float32))[..., None] for g in GRAIN]

def make_bg(mode):
    BW, BH = W + 240, H + 300
    if mode == "dark":
        base = np.zeros((BH, BW, 3), np.float32) + np.array(DARK, np.float32)
        Y, X = np.mgrid[0:BH, 0:BW].astype(np.float32)
        glow = np.exp(-(((X - BW * 0.62) / 520) ** 2 + ((Y - BH * 0.33) / 700) ** 2))
        base += glow[..., None] * np.array([6, 48, 24], np.float32)
        glow2 = np.exp(-(((X - BW * 0.2) / 420) ** 2 + ((Y - BH * 0.85) / 500) ** 2))
        base += glow2[..., None] * np.array([3, 22, 12], np.float32)
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for x in range(0, BW, 90): d.line([(x, 0), (x, BH)], fill=(24, 34, 27), width=2)
        for y in range(0, BH, 90): d.line([(0, y), (BW, y)], fill=(24, 34, 27), width=2)
    else:
        base = np.zeros((BH, BW, 3), np.float32) + np.array(BONE, np.float32)
        Y, X = np.mgrid[0:BH, 0:BW].astype(np.float32)
        glow = np.exp(-(((X - BW * 0.65) / 600) ** 2 + ((Y - BH * 0.3) / 800) ** 2))
        base -= glow[..., None] * np.array([18, 4, 12], np.float32) * -0.4
        base -= (1 - np.exp(-(((X - BW / 2) / 900) ** 2 + ((Y - BH / 2) / 1300) ** 2)))[..., None] * 20
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for x in range(0, BW, 90): d.line([(x, 0), (x, BH)], fill=(232, 229, 221), width=2)
        for y in range(0, BH, 90): d.line([(0, y), (BW, y)], fill=(232, 229, 221), width=2)
    return img.filter(ImageFilter.GaussianBlur(2.5))  # profundidad de campo en el fondo
BG = {"dark": make_bg("dark"), "light": make_bg("light")}

# haz de luz diagonal
beam = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(beam)
bd.polygon([(W * 0.55, -50), (W * 0.85, -50), (W * 0.35, H + 50), (-W * 0.25, H + 50)], fill=70)
BEAM = np.asarray(beam.filter(ImageFilter.GaussianBlur(90)), np.float32)[..., None] / 255.0

# bokeh de primer plano (desenfocado)
def bokeh_sprite(r, col, a):
    s = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.ellipse([r, r, r * 3, r * 3], fill=col + (a,))
    return s.filter(ImageFilter.GaussianBlur(r * 0.45))
BOKEH = []
for i in range(14):
    r = int(rng.uniform(18, 60))
    col = GREEN if i % 3 else (200, 230, 210)
    BOKEH.append(dict(spr=bokeh_sprite(r, col, int(rng.uniform(40, 95))), x=rng.uniform(0, W), y=rng.uniform(0, H),
                      vx=rng.uniform(-14, 14), vy=rng.uniform(-30, -8), ph=rng.uniform(0, 6.28)))

LOGO = Image.open(os.path.join(HERE, "..", "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_S = LOGO.resize((118, 118), Image.LANCZOS)

# ---------------- utilidades de dibujo ----------------
def text_c(d, xy, s, f, fill, anchor="mm", stroke=0, sfill=None):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def glow_layer(size, draw_fn, radius=18, strength=1.6):
    """Dibuja algo en una capa y devuelve capa con glow neón (blur a baja resolución)."""
    lay = Image.new("RGBA", size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    sm = lay.resize((size[0] // 4, size[1] // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 4))
    g = sm.resize(size, Image.BILINEAR)
    a = np.asarray(g, np.float32); a[..., 3] = np.clip(a[..., 3] * strength, 0, 255)
    g = Image.fromarray(a.astype(np.uint8))
    out = Image.new("RGBA", size, (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay)
    return out

def paste_glow(canvas, box_xy, size, draw_fn, radius=18, strength=1.6, alpha=1.0):
    g = glow_layer(size, draw_fn, radius, strength)
    if alpha < 1:
        a = np.asarray(g).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); g = Image.fromarray(a)
    canvas.alpha_composite(g, (int(box_xy[0]), int(box_xy[1])))

def scaled_paste(canvas, sprite, cx, cy, sc, alpha=1.0):
    if sc <= 0.01 or alpha <= 0.01: return
    w, h = sprite.size; nw, nh = max(1, int(w * sc)), max(1, int(h * sc))
    sp = sprite.resize((nw, nh), Image.BILINEAR) if sc != 1 else sprite
    if alpha < 1:
        a = np.asarray(sp).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); sp = Image.fromarray(a)
    canvas.alpha_composite(sp, (int(cx - nw / 2), int(cy - nh / 2)))

_txc = {}
def text_sprite(s, f, fill, stroke=0, sfill=None, glow=None):
    k = (s, id(f), fill, stroke, sfill, glow)
    if k in _txc: return _txc[k]
    bb = f.getbbox(s, stroke_width=stroke); pad = 60
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    def fn(d): d.text((pad - bb[0], pad - bb[1]), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    if glow:
        sp = glow_layer((w, h), fn, radius=glow[0], strength=glow[1])
    else:
        sp = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fn(ImageDraw.Draw(sp))
    _txc[k] = sp; return sp

def stamp(canvas, s, cx, cy, t, t0, size=118, rot=-8, col=RED):
    """Sello rojo que cae con golpe."""
    if t < t0: return
    k = ("stamp", s, size, rot, col)
    if k not in _txc:
        f = font(FB, size); bb = f.getbbox(s); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pw, ph = tw + 120, th + 90; pad = 70
        def fn(d):
            d.rounded_rectangle([pad, pad, pad + pw, pad + ph], radius=22, outline=col + (255,), width=14)
            d.text((pad + pw / 2, pad + ph / 2), s, font=f, fill=col + (255,), anchor="mm")
        sp = glow_layer((pw + pad * 2, ph + pad * 2), fn, radius=26, strength=1.8)
        # textura desgastada de sello
        a = np.asarray(sp).copy(); nz = np.random.default_rng(len(s)).random(a.shape[:2])
        a[..., 3] = (a[..., 3] * np.where(nz < 0.12, 0.55, 1.0)).astype(np.uint8)
        _txc[k] = Image.fromarray(a).rotate(rot, resample=Image.BICUBIC, expand=True)
    sp = _txc[k]; x = (t - t0) / 0.16
    sc = 1.0 + 0.9 * (1 - ease(x)); al = clamp(x * 2.5)
    scaled_paste(canvas, sp, cx, cy, sc, al)

def counter_text(v): return f"${int(round(v))}"

# ---------------- iconos ----------------
def milk(d, cx, cy, s, col=WHITE, acc=GREEN):
    w, h = 90 * s, 150 * s
    d.polygon([(cx - w / 2, cy - h / 2 + 30 * s), (cx, cy - h / 2), (cx + w / 2, cy - h / 2 + 30 * s),
               (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], fill=col)
    d.rectangle([cx - 14 * s, cy - h / 2 - 22 * s, cx + 14 * s, cy - h / 2 + 4 * s], fill=col)
    d.rectangle([cx - w / 2, cy + 0 * s, cx + w / 2, cy + 40 * s], fill=acc)
def egg(d, cx, cy, s, col=WHITE):
    for dx in (-38, 0, 38):
        d.ellipse([cx + dx * s - 22 * s, cy - 32 * s, cx + dx * s + 22 * s, cy + 26 * s], fill=col)
    d.rounded_rectangle([cx - 70 * s, cy, cx + 70 * s, cy + 42 * s], radius=10 * s, fill=GRAY)
def bread(d, cx, cy, s, col=WHITE, line=BLACK):
    d.rounded_rectangle([cx - 80 * s, cy - 45 * s, cx + 80 * s, cy + 45 * s], radius=40 * s, fill=col)
    for dx in (-40, 0, 40):
        d.line([(cx + dx * s - 12 * s, cy - 25 * s), (cx + dx * s + 12 * s, cy + 25 * s)], fill=line, width=int(8 * s))
def cart(d, cx, cy, s, col=WHITE, wdt=12):
    w = int(wdt * s)
    d.line([(cx - 150 * s, cy - 110 * s), (cx - 110 * s, cy - 110 * s), (cx - 70 * s, cy + 50 * s),
            (cx + 110 * s, cy + 50 * s)], fill=col, width=w, joint="curve")
    d.polygon([(cx - 100 * s, cy - 70 * s), (cx + 150 * s, cy - 70 * s), (cx + 120 * s, cy + 20 * s),
               (cx - 78 * s, cy + 20 * s)], outline=col, width=w)
    for x in (cx - 50 * s, cx + 90 * s):
        d.ellipse([x - 20 * s, cy + 70 * s, x + 20 * s, cy + 110 * s], outline=col, width=w)
def eye(d, cx, cy, s, col=BLACK, iris=GREEN):
    d.ellipse([cx - 80 * s, cy - 45 * s, cx + 80 * s, cy + 45 * s], outline=col, width=int(10 * s))
    d.ellipse([cx - 30 * s, cy - 30 * s, cx + 30 * s, cy + 30 * s], fill=iris)
    d.ellipse([cx - 12 * s, cy - 12 * s, cx + 12 * s, cy + 12 * s], fill=col)
def person(d, cx, cy, s, col):
    d.ellipse([cx - 30 * s, cy - 120 * s, cx + 30 * s, cy - 60 * s], fill=col)
    d.rounded_rectangle([cx - 48 * s, cy - 52 * s, cx + 48 * s, cy + 90 * s], radius=40 * s, fill=col)
def candy(d, cx, cy, s, col):
    d.ellipse([cx - 32 * s, cy - 22 * s, cx + 32 * s, cy + 22 * s], fill=col)
    d.polygon([(cx - 30 * s, cy), (cx - 60 * s, cy - 22 * s), (cx - 60 * s, cy + 22 * s)], fill=col)
    d.polygon([(cx + 30 * s, cy), (cx + 60 * s, cy - 22 * s), (cx + 60 * s, cy + 22 * s)], fill=col)
def note_icon(d, cx, cy, s, col):
    d.ellipse([cx - 70 * s, cy + 40 * s, cx - 10 * s, cy + 90 * s], fill=col)
    d.ellipse([cx + 50 * s, cy + 20 * s, cx + 110 * s, cy + 70 * s], fill=col)
    d.rectangle([cx - 22 * s, cy - 110 * s, cx - 8 * s, cy + 65 * s], fill=col)
    d.rectangle([cx + 98 * s, cy - 130 * s, cx + 112 * s, cy + 45 * s], fill=col)
    d.polygon([(cx - 22 * s, cy - 110 * s), (cx + 112 * s, cy - 130 * s), (cx + 112 * s, cy - 95 * s),
               (cx - 22 * s, cy - 75 * s)], fill=col)
def check(d, cx, cy, s, col, p=1.0):
    pts = [(cx - 30 * s, cy), (cx - 8 * s, cy + 24 * s), (cx + 34 * s, cy - 26 * s)]
    if p <= 0: return
    if p < 0.4:
        q = p / 0.4; d.line([pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * q, pts[0][1] + (pts[1][1] - pts[0][1]) * q)], fill=col, width=int(12 * s))
    else:
        q = (p - 0.4) / 0.6
        d.line([pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * q, pts[1][1] + (pts[2][1] - pts[1][1]) * q)],
               fill=col, width=int(12 * s), joint="curve")

# ---------------- escenas ----------------
def kicker(c, d, s, y, t, t0, col):
    p = prog(t, t0, 0.5)
    if p <= 0: return
    f = font(FX, 34); tw = d.textlength(s, font=f)
    d.rectangle([W / 2 - tw / 2 - 30, y + 30, W / 2 - tw / 2 - 30 + (tw + 60) * p, y + 34], fill=GREEN)
    a = int(255 * p); text_c(d, (W / 2, y), s, f, col + (a,))

def sc1(c, t):  # leche -> 40 dólares
    d = ImageDraw.Draw(c)
    kicker(c, d, "UNA VISITA RÁPIDA", 600, t, 0.15, GRAY)
    p = back((t - 0.2) / 0.6)
    lay = Image.new("RGBA", (520, 400), (0, 0, 0, 0)); cart(ImageDraw.Draw(lay), 260, 190, 1.4)
    scaled_paste(c, lay, 330 + 10 * math.sin(t * 2), 980, p)
    if t > 2.0:
        q = back((t - 2.0) / 0.4)
        ml = Image.new("RGBA", (220, 260), (0, 0, 0, 0)); milk(ImageDraw.Draw(ml), 110, 140, 1.2)
        scaled_paste(c, ml, 330, 840 - 40 * (1 - q), q)
        text_c(d, (330, 1190), "LECHE", font(FB, 52), GREEN + (int(255 * clamp((t - 2.1) * 3)),))
    # ticket que se imprime
    if t > 2.7:
        tp = ease((t - 2.7) / 1.6); rx, ry, rw = 620, 720, 380; rh = 80 + 620 * tp
        d.rectangle([rx, ry, rx + rw, ry + rh], fill=(240, 238, 232))
        for i in range(0, rw, 20): d.polygon([(rx + i, ry + rh), (rx + i + 10, ry + rh + 14), (rx + i + 20, ry + rh)], fill=(240, 238, 232))
        fm = font(FM, 30); items = ["LECHE", "GALLETAS", "QUESO", "SNACKS", "OFERTA 2x1", "CHOCOLATE", "JUGO"]
        for i, it in enumerate(items):
            yl = ry + 50 + i * 62
            if yl < ry + rh - 140:
                colr = BLACK if i == 0 else RED
                d.text((rx + 28, yl), it, font=fm, fill=colr)
                d.text((rx + rw - 28, yl), "···", font=fm, fill=GRAY, anchor="ra")
        if rh > 300:
            d.line([(rx + 24, ry + rh - 120), (rx + rw - 24, ry + rh - 120)], fill=BLACK, width=3)
            d.text((rx + 28, ry + rh - 95), "TOTAL", font=font(FM, 34), fill=BLACK)
    # contador $40 con glow rojo (pérdida)
    if t > 3.45:
        v = 40 * ease_io((t - 3.45) / 0.75)
        sp = text_sprite(counter_text(v), font(FM, 210), RED, glow=(30, 1.7))
        pop = 1 + 0.12 * math.exp(-max(0, t - 4.2) * 8) * (t > 4.2)
        scaled_paste(c, sp, 810, 1560, pop)
        text_c(d, (810, 1700), "EN COSAS", font(FB, 48), WHITE)

def sc2(c, t):
    d = ImageDraw.Draw(c)
    p = back((t - 5.68) / 0.35)
    if p > 0:
        sp = text_sprite("NO ES", font(FB, 120), WHITE); scaled_paste(c, sp, W / 2, 820, p)
        sp = text_sprite("TU CULPA", font(FB, 160), WHITE); scaled_paste(c, sp, W / 2, 980, back((t - 6.2) / 0.35))
    if t > 7.0:
        kicker(c, d, "ESTÁ", 1160, t, 7.05, GRAY)
    stamp(c, "DISEÑADO ASÍ", W / 2, 1330, t, 7.32, size=104, rot=-7)

# plano de la tienda (compartido por sc3 y sc4)
PX0, PY0, PX1, PY1 = 140, 640, 940, 1640
AISLES = [(260 + i * 150, 900, 330 + i * 150, 1430) for i in range(5)]
def floorplan(d, mode, t, t0):
    p = ease((t - t0) / 0.6)
    line = BLACK if mode == "light" else (200, 210, 204)
    shelf = (215, 211, 202) if mode == "light" else (40, 52, 44)
    d.rounded_rectangle([PX0, PY0, PX1, PY1], radius=24, outline=line + (int(255 * p),), width=8)
    for i, a in enumerate(AISLES):
        q = ease((t - t0 - 0.1 - i * 0.07) / 0.4)
        if q > 0: d.rounded_rectangle([a[0], a[3] - (a[3] - a[1]) * q, a[2], a[3]], radius=10, fill=shelf + (255,))
    # entrada
    d.rectangle([W / 2 - 90, PY1 - 8, W / 2 + 90, PY1 + 8], fill=GREEN if mode == "light" else (14, 15, 14))
    text_c(d, (W / 2, PY1 + 50), "ENTRADA", font(FX, 36), (GRAY if mode == "light" else (180, 190, 184)) + (int(255 * p),))
    # pared del fondo
    d.rounded_rectangle([PX0 + 30, PY0 + 30, PX1 - 30, PY0 + 190], radius=16,
                        fill=((232, 245, 237) if mode == "light" else (20, 48, 32)) + (int(255 * p),))
BACK = [(300, "LECHE", 9.36), (540, "HUEVOS", 10.08), (780, "PAN", 10.68)]
def back_items(c, d, t, mode, always=False):
    ic = BLACK if mode == "light" else WHITE
    for x, name, t0 in BACK:
        q = 1 if always else back((t - t0) / 0.35)
        if q <= 0: continue
        lay = Image.new("RGBA", (220, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        if name == "LECHE": milk(ld, 110, 90, 0.7, ic)
        elif name == "HUEVOS": egg(ld, 110, 90, 0.9, ic)
        else: bread(ld, 110, 90, 0.75, ic, line=(GREEN))
        scaled_paste(c, lay, x, PY0 + 95, q)
        text_c(d, (x, PY0 + 165), name, font(FB, 30), GREEN + (int(255 * min(1, q)),))

def sc3(c, t):
    d = ImageDraw.Draw(c)
    kicker(c, d, "PLANO DEL SUPERMERCADO", 560, t, 8.45, BLACK)
    floorplan(d, "light", t, 8.4)
    back_items(c, d, t, "light")
    if t > 12.15:
        q = ease((t - 12.15) / 0.4)
        y0, y1 = PY1 - 60, PY0 + 230
        yc = y0 + (y1 - y0) * q
        d.line([(W / 2, y0), (W / 2, yc)], fill=GREEN, width=12)
        d.polygon([(W / 2 - 30, yc + 10), (W / 2 + 30, yc + 10), (W / 2, yc - 35)], fill=GREEN)
        sp = text_sprite("AL FONDO", font(FB, 64), WHITE, stroke=10, sfill=GREEN)
        scaled_paste(c, sp, W / 2, 1180, back((t - 12.2) / 0.3))
    stamp(c, "NO ES CASUALIDAD", W / 2, 1480, t, 13.18, size=78, rot=-6)

ROUTE = [(W / 2, PY1 - 30), (W / 2, 1490), (215, 1490), (215, 860), (395, 860), (395, 1470),
         (545, 1470), (545, 860), (695, 860), (695, 1470), (845, 1470), (845, 860), (880, 860), (880, 830)]
def route_pts(p):
    segs = [math.dist(ROUTE[i], ROUTE[i + 1]) for i in range(len(ROUTE) - 1)]; tot = sum(segs); L = tot * p
    out = [ROUTE[0]]
    for i, sl in enumerate(segs):
        if L >= sl: out.append(ROUTE[i + 1]); L -= sl
        else:
            a, b = ROUTE[i], ROUTE[i + 1]; out.append((a[0] + (b[0] - a[0]) * L / sl, a[1] + (b[1] - a[1]) * L / sl)); break
    return out
IMPULSE = [("+ SNACKS", 215, 1150, 19.0), ("+ OFERTA", 545, 1180, 19.86), ("+ DULCES", 695, 1000, 20.44),
           ("+ CAPRICHO", 845, 1250, 21.12)]
def sc4(c, t):
    d = ImageDraw.Draw(c)
    if t < 19.8: kicker(c, d, "TU RECORRIDO OBLIGADO", 560, t, 14.0, (190, 200, 194))
    floorplan(d, "dark", t, 13.9)
    back_items(c, d, t, "dark", always=True)
    p = ease_io((t - 14.1) / 4.2)
    if p > 0:
        pts = route_pts(p)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.line(pts, fill=GREEN + (255,), width=10, joint="curve")
        sm = lay.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
        c.alpha_composite(sm); c.alpha_composite(lay)
        x, y = pts[-1]; d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=WHITE, outline=GREEN, width=6)
    for name, x, y, t0 in IMPULSE:
        q = back((t - t0) / 0.3)
        if q <= 0: continue
        sp = text_sprite(name, font(FB, 40), WHITE, glow=None)
        k = ("tag", name)
        if k not in _txc:
            f = font(FB, 40); tw = f.getlength(name)
            def fn(dd, tw=tw, name=name, f=f):
                dd.rounded_rectangle([40, 40, 40 + tw + 44, 112], radius=14, fill=RED + (255,))
                dd.text((40 + 22 + tw / 2, 76), name, font=f, fill=WHITE + (255,), anchor="mm")
            _txc[k] = glow_layer((int(tw) + 124, 152), fn, radius=22, strength=1.5)
        scaled_paste(c, _txc[k], x, y, q)
    if t > 19.86:
        sp = text_sprite("COMPRAS NO PLANEADAS", font(FB, 48), RED, glow=(22, 1.5))
        scaled_paste(c, sp, W / 2, 575, back((t - 19.86) / 0.35))

SHELF_Y = [760, 980, 1200, 1420]
def sc5(c, t):
    d = ImageDraw.Draw(c)
    p = ease((t - 22.15) / 0.5)
    x0, x1 = 300, 1000
    d.rectangle([x0 - 16, 640, x0, 1560], fill=BLACK + (int(255 * p),)); d.rectangle([x1, 640, x1 + 16, 1560], fill=BLACK + (int(255 * p),))
    for i, y in enumerate(SHELF_Y):
        q = ease((t - 22.2 - i * 0.08) / 0.4)
        d.rectangle([x0, y + 120, x0 + (x1 - x0) * q, y + 134], fill=BLACK)
    pal = [(70, 70, 70), (120, 120, 120), (60, 90, 75), (150, 140, 120)]
    for i, y in enumerate(SHELF_Y):
        for j in range(5):
            q = back((t - 22.4 - i * 0.1 - j * 0.04) / 0.3)
            if q <= 0: continue
            bx = x0 + 30 + j * 136; h = 90 + (j * 37 % 30)
            col = pal[(i + j) % 4]
            if i == 1 and t > 23.2: col = (min(255, col[0] + 40), 70, 64)
            if i == 3 and t > 25.6: col = (120, 175, 140)
            d.rounded_rectangle([bx, y + 118 - h * q, bx + 104, y + 118], radius=8, fill=col)
    # ojo + mirada
    eye(d, 160, SHELF_Y[1] + 60, 0.9)
    text_c(d, (160, SHELF_Y[1] + 140), "TUS OJOS", font(FX, 28), BLACK)
    if t > 24.1:
        q = ease((t - 24.1) / 0.4); d.line([(240, SHELF_Y[1] + 60), (240 + 50 * q, SHELF_Y[1] + 60)], fill=GREEN, width=6)
    # caros a la altura de los ojos: glow rojo
    if t > 23.28:
        def fn(dd):
            dd.rounded_rectangle([40, 40, 40 + 720, 40 + 190], radius=18, outline=RED + (255,), width=10)
        paste_glow(c, (x0 - 30 - 40, SHELF_Y[1] - 50 - 40), (800, 270), fn, radius=26, strength=1.8,
                   alpha=clamp((t - 23.28) * 4))
        sp = text_sprite("$$$ MÁS CAROS", font(FB, 58), RED, glow=(20, 1.5))
        scaled_paste(c, sp, 650, 585, back((t - 23.28) / 0.3))
    if t > 25.68:
        def fn(dd):
            dd.rounded_rectangle([40, 40, 40 + 720, 40 + 190], radius=18, outline=GREEN + (255,), width=10)
        paste_glow(c, (x0 - 30 - 40, SHELF_Y[3] - 50 - 40), (800, 270), fn, radius=20, strength=1.4,
                   alpha=clamp((t - 25.68) * 4))
        sp = text_sprite("MÁS BARATOS", font(FB, 58), GREEN)
        scaled_paste(c, sp, 650, SHELF_Y[3] + 200, back((t - 25.68) / 0.3))
    if t > 26.36:
        q = ease((t - 26.36) / 0.4)
        d.line([(160, SHELF_Y[1] + 200), (160, SHELF_Y[1] + 200 + 300 * q)], fill=GRAY, width=8)
        d.polygon([(135, SHELF_Y[1] + 190 + 300 * q), (185, SHELF_Y[1] + 190 + 300 * q), (160, SHELF_Y[1] + 230 + 300 * q)], fill=GRAY)
    if t > 27.14:
        sp = text_sprite("DONDE CASI NADIE MIRA", font(FB, 50), BLACK)
        scaled_paste(c, sp, W / 2, 1760, back((t - 27.14) / 0.3))

def sc6(c, t):
    d = ImageDraw.Draw(c)
    kicker(c, d, "LA FILA DE LA CAJA", 560, t, 28.3, (190, 200, 194))
    p = ease((t - 28.2) / 0.5)
    # mostrador
    d.rounded_rectangle([120, 1280, 960, 1380], radius=16, fill=(32, 40, 35))
    for i in range(12):
        xo = 140 + ((i * 70 + t * 60) % 800)
        d.line([(xo, 1300), (xo, 1360)], fill=(55, 66, 59), width=4)
    text_c(d, (540, 1430), "CAJA", font(FB, 40), GRAY)
    # personas en la fila
    for i, x in enumerate([420, 620, 820]):
        q = ease((t - 28.4 - i * 0.12) / 0.4)
        bob = 4 * math.sin(t * 1.5 + i)
        person(d, x, 1150 + bob + 60 * (1 - q), 1.0, (60, 72, 64))
    # exhibidor de dulces con glow rojo
    if t > 28.82:
        q = back((t - 28.82) / 0.35)
        k = "rack"
        if k not in _txc:
            def fn(dd):
                dd.rounded_rectangle([40, 40, 260, 520], radius=18, outline=RED + (255,), width=8)
                for r in range(4):
                    for cc in range(2):
                        candy(dd, 100 + cc * 100, 110 + r * 115, 0.75, RED + (255,))
            _txc[k] = glow_layer((300, 560), fn, radius=26, strength=1.8)
        scaled_paste(c, _txc[k], 235, 1060, q)
        sp = text_sprite("DULCES", font(FB, 56), RED, glow=(20, 1.5))
        scaled_paste(c, sp, 235, 740, q)
    stamp(c, "TRAMPA", 690, 840, t, 30.34, size=110, rot=-9)
    # energía que baja: cansado
    if t > 31.5:
        q = ease((t - 31.5) / 1.2); lvl = 1 - 0.8 * q
        bx, by = 300, 1550
        d.rounded_rectangle([bx, by, bx + 480, by + 70], radius=14, outline=WHITE, width=6)
        d.rectangle([bx + 480, by + 20, bx + 496, by + 50], fill=WHITE)
        col = GREEN if lvl > 0.5 else RED
        d.rounded_rectangle([bx + 12, by + 12, bx + 12 + 456 * lvl, by + 58], radius=8, fill=col)
        text_c(d, (540, by + 130), "CANSADO Y ESPERANDO", font(FB, 48), WHITE)

def sc7(c, t):
    d = ImageDraw.Draw(c)
    kicker(c, d, "HASTA LA MÚSICA", 560, t, 33.65, (190, 200, 194))
    q = back((t - 33.7) / 0.4)
    lay = Image.new("RGBA", (360, 340), (0, 0, 0, 0)); note_icon(ImageDraw.Draw(lay), 160, 170, 1.0, GREEN + (255,))
    scaled_paste(c, lay, 300, 820 + 8 * math.sin(t * 2), q)
    # ondas: el tempo baja desde 35.6
    slow = ease((t - 35.6) / 2.5)
    freq = 6.0 - 4.2 * slow
    # fase integrada aproximada
    ph = t * freq
    for i in range(16):
        x = 480 + i * 30
        a = 0.5 + 0.5 * math.sin(ph + i * 0.7)
        h = 30 + 130 * a * q
        d.rounded_rectangle([x, 820 - h / 2, x + 16, 820 + h / 2], radius=8, fill=GREEN if i % 3 else (120, 200, 150))
    if t > 35.6:
        sp = text_sprite("MÁS LENTA", font(FB, 80), WHITE); scaled_paste(c, sp, W / 2, 1060, back((t - 35.6) / 0.3))
    # pasos que se acortan
    if t > 37.0:
        sp_gap = 150 - 80 * ease((t - 37.1) / 1.4)
        n = int(clamp((t - 37.1) / 1.5) * 6) + 1
        for i in range(n):
            x = 180 + i * sp_gap; y = 1290 + (22 if i % 2 else -22)
            d.ellipse([x - 22, y - 34, x + 22, y + 34], fill=(200, 210, 204))
            d.ellipse([x - 14, y - 58, x + 14, y - 38], fill=(200, 210, 204))
        sp = text_sprite("CAMINAS MÁS DESPACIO", font(FB, 52), (200, 210, 204))
        scaled_paste(c, sp, W / 2, 1420, back((t - 37.12) / 0.3))
    stamp(c, "COMPRAS MÁS", W / 2, 1620, t, 39.16, size=104, rot=-6)

TIPS = [("VE CON UNA LISTA", 41.5, 42.12), ("MIRA LOS ESTANTES DE ABAJO", 42.72, 43.64), ("NUNCA VAYAS CON HAMBRE", 44.12, 45.74)]
def sc8(c, t):
    d = ImageDraw.Draw(c)
    sp = text_sprite("EL TRUCO", font(FB, 120), GREEN)
    scaled_paste(c, sp, W / 2, 700, back((t - 40.3) / 0.35))
    kicker(c, d, "PARA GANARLES", 800, t, 40.6, BLACK)
    for i, (s, t0, tc) in enumerate(TIPS):
        q = ease((t - t0) / 0.4)
        if q <= 0: continue
        y = 1000 + i * 210; xo = 80 + 60 * (1 - q)
        d.rounded_rectangle([xo, y, xo + 920, y + 160], radius=24, fill=WHITE + (int(255 * q),), outline=(225, 222, 214), width=3)
        bx = xo + 40
        done = t >= tc
        d.rounded_rectangle([bx, y + 40, bx + 80, y + 120], radius=16, fill=(GREEN if done else (236, 234, 228)), outline=GREEN, width=5)
        check(d, bx + 40, y + 80, 1.1, WHITE, clamp((t - tc) / 0.25))
        f = font(FB, 44 if len(s) < 22 else 38)
        d.text((bx + 120, y + 80), s, font=f, fill=BLACK + (int(255 * q),), anchor="lm")

def sc9(c, t):
    d = ImageDraw.Draw(c)
    p = ease((t - 46.25) / 0.8)
    def fn(dd): dd.ellipse([60, 60, 540, 540], fill=GREEN + (90,))
    k = "lg"
    if k not in _txc:
        g = glow_layer((600, 600), fn, radius=80, strength=1.0)
        g.alpha_composite(LOGO.resize((420, 420), Image.LANCZOS), (90, 90)); _txc[k] = g
    scaled_paste(c, _txc[k], W / 2, 930, 0.85 + 0.15 * p + 0.03 * (t - 46.2) / 5.6, p)
    sp = text_sprite("DINERO SIN FILTRO", font(FB, 86), WHITE)
    scaled_paste(c, sp, W / 2, 1300, 1.0, clamp((t - 46.9) * 3))
    if t > 47.6:
        q = ease((t - 47.6) / 0.5); d.rectangle([W / 2 - 220 * q, 1370, W / 2 + 220 * q, 1376], fill=GREEN)
    if t > 50.3:
        sp = text_sprite("TERMINA CONTROLÁNDOTE", font(FB, 56), RED, glow=(22, 1.6))
        scaled_paste(c, sp, W / 2, 1480, back((t - 50.6) / 0.35))

SCF = [sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8, sc9]

# ---------------- subtítulos ----------------
WORDS = json.load(open(os.path.join(WD, "words.json")))
def norm(w):
    s = w.upper()
    for ch in "¿?¡!.,…:;\"": s = s.replace(ch, "")
    return s
GREENW = {"SUPERMERCADO", "LECHE", "HUEVOS", "PAN", "FONDO", "NECESITAS", "OJOS", "BARATOS", "ABAJO", "MÚSICA",
          "TRUCO", "LISTA", "ESTANTES", "HAMBRE", "DINERO", "SIN", "FILTRO", "VERDAD", "LENTA", "DESPACIO"}
REDW = {"40", "DÓLARES", "DISEÑADO", "CASUALIDAD", "COMPRAS", "CAROS", "DULCES", "CAJA", "CANSADO", "COMPRES",
        "CONTROLÁNDOTE", "PENSADA"}
# trozos de subtítulo (tamaños fijados a mano para leer natural)
SIZES = [3,2,2,3,2,2,4,3,3,3,2,3,2,3,3,4,3,1,3,3,1,4,2,3,1,2,2,4,3,3,1,3,1,3,4,3,2,2,3,3,2,2,2,3,3,2,2,4,3,2,2,3,2,3,3,3,1,3]
assert sum(SIZES) == len(WORDS), (sum(SIZES), len(WORDS))
CHUNKS = []; k = 0
for n in SIZES:
    CHUNKS.append([(norm(w), s, e) for w, s, e in WORDS[k:k + n]]); k += n
# "40 DÓLARES" juntos; arreglos de lectura
SUBF = font(FB, 86)
def draw_subs(c, t):
    act = None
    for i, ch in enumerate(CHUNKS):
        s0 = ch[0][1] - 0.05; s1 = (CHUNKS[i + 1][0][1] - 0.05) if i + 1 < len(CHUNKS) else ch[-1][2] + 0.6
        s1 = min(s1, ch[-1][2] + 0.7)
        if s0 <= t < s1: act = (ch, s0); break
    if not act: return
    ch, s0 = act
    words = [w for w, _, _ in ch]
    SF = SUBF
    tot0 = sum(SUBF.getlength(w) for w in words) + (SUBF.getlength(' ') + 22) * (len(words) - 1)
    if tot0 > 980: SF = font(FB, max(60, int(86 * 980 / tot0)))
    widths = [SF.getlength(w) for w in words]; sp = SF.getlength(" ") + 22
    total = sum(widths) + sp * (len(words) - 1)
    lines = [list(range(len(words)))]
    if total > 1000:
        lines = [list(range(len(words) - 1)), [len(words) - 1]]
    pop = back((t - s0) / 0.18)
    lay = Image.new("RGBA", (W, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for li, idx in enumerate(lines):
        lw = sum(widths[i] for i in idx) + sp * (len(idx) - 1); x = W / 2 - lw / 2; y = 180 + li * 100 - (len(lines) - 1) * 50
        for i in idx:
            w = words[i]; spoken = t >= ch[i][1] - 0.03
            col = RED if w in REDW else GREEN if w in GREENW else WHITE
            alpha = 255 if spoken else 150
            d.text((x, y), w, font=SF, fill=col + (alpha,), anchor="lm", stroke_width=9, stroke_fill=(10, 10, 10, alpha))
            x += widths[i] + sp
    sh = lay.filter(ImageFilter.GaussianBlur(10))
    a = np.asarray(sh).copy(); a[..., :3] = 0; a[..., 3] = (a[..., 3] * 0.6).astype(np.uint8)
    sc = 0.9 + 0.1 * pop
    big = Image.new("RGBA", (W, 360), (0, 0, 0, 0)); big.alpha_composite(Image.fromarray(a), (0, 8)); big.alpha_composite(lay)
    if sc != 1:
        big = big.resize((int(W * sc), int(360 * sc)), Image.BILINEAR)
    c.alpha_composite(big, (int(W / 2 - big.size[0] / 2), int(330 - big.size[1] / 2)))

# ---------------- cámara ----------------
def scene_at(t):
    for i, (a, b, m) in enumerate(SCENES):
        if a <= t < b: return i, a, b, m
    return len(SCENES) - 1, *SCENES[-1]

def camera(t, i, a, b):
    # freeze: cámara congelada 0.45 s y punch de zoom
    tf = t; punch = 0; shake = (0, 0)
    for fz in FREEZES:
        if fz <= t < fz + 0.45:
            tf = fz; punch = 0.05 * math.exp(-(t - fz) * 9)
            k = math.exp(-(t - fz) * 14); shake = (18 * k * math.sin(t * 90), 14 * k * math.cos(t * 77))
    u = (tf - a) / max(0.1, (b - a))
    z = 1.0 + 0.07 * ease_io(u) + punch
    dirs = [(1, -1), (-1, 1), (1, 1), (-1, -1)][i % 4]
    ox = dirs[0] * (-36 + 72 * ease_io(u)) + 10 * math.sin(tf * 0.9) + shake[0]
    oy = dirs[1] * (-28 + 56 * ease_io(u)) + 8 * math.cos(tf * 0.7) + shake[1]
    return z, ox, oy

def transform(img, z, ox, oy):
    # zoom alrededor del centro + desplazamiento
    a = 1 / z; cx, cy = W / 2, H / 2
    return img.transform((W, H), Image.AFFINE, (a, 0, cx - a * (cx + ox), 0, a, cy - a * (cy + oy)),
                         resample=Image.BILINEAR)

# ---------------- frame ----------------
def frame(fi):
    t = fi / FPS
    i, a, b, mode = scene_at(t)
    z, ox, oy = camera(t, i, a, b)
    # capa 1: fondo (paralaje 0.4)
    bg = BG[mode]; bx = 120 - ox * 0.4 - (t - a) * 6; by = 150 - oy * 0.4 - (t - a) * 10
    frame_img = bg.crop((int(bx), int(by), int(bx) + W, int(by) + H)).convert("RGBA")
    # capa 2: contenido (paralaje 1.0 + zoom)
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCF[i](mid, t)
    frame_img.alpha_composite(transform(mid, z, ox, oy))
    # capa 3: bokeh primer plano (paralaje 1.8, desenfocado)
    nb = 9 if mode == "dark" else 5
    for k, bk in enumerate(BOKEH[:nb]):
        x = (bk["x"] + bk["vx"] * t - ox * 1.8) % (W + 200) - 100
        y = (bk["y"] + bk["vy"] * t - oy * 1.8) % (H + 200) - 100
        al = (0.55 + 0.45 * math.sin(t * 0.8 + bk["ph"])) * (1.0 if mode == "dark" else 0.35)
        scaled_paste(frame_img, bk["spr"], x, y, 1.0, al)
    arr = np.asarray(frame_img.convert("RGB"), np.float32)
    # haz de luz + light leak verde
    if mode == "dark":
        arr += BEAM * np.array([30, 90, 55], np.float32) * (0.75 + 0.25 * math.sin(t * 0.6))
    lx = W * (0.5 + 0.6 * math.sin(t * 0.35)); ly = H * (0.15 + 0.1 * math.cos(t * 0.5))
    leak_k = 0.35 + 0.25 * math.sin(t * 0.9)
    for tt in TRANS:
        leak_k += 1.4 * math.exp(-((t - tt) / 0.25) ** 2)
    small = np.exp(-(((xx[::8, ::8] - lx) / 520) ** 2 + ((yy[::8, ::8] - ly) / 640) ** 2))
    leak = np.kron(small, np.ones((8, 8), np.float32))[:H, :W, None]
    arr += leak * np.array([30, 120, 60], np.float32) * leak_k * (1.0 if mode == "dark" else 0.45)
    # freeze: destello y desaturación breve
    for fz in FREEZES:
        if fz <= t < fz + 0.45:
            k = math.exp(-(t - fz) * 10)
            g = arr.mean(2, keepdims=True); arr = arr * (1 - 0.6 * k) + g * 0.6 * k
            arr += np.array([90, 20, 15], np.float32) * k * 0.6
    # viñeta + grano
    arr *= (VIG if mode == "dark" else (0.55 + 0.45 * VIG))
    arr += GRAIN[fi % 8] * (9.0 if mode == "dark" else 6.0)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # transiciones: barrido / flash
    for tt, kind in TRANS.items():
        if kind == "sweep" and tt - 0.22 <= t < tt + 0.22:
            u = (t - (tt - 0.22)) / 0.44
            band = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bdd = ImageDraw.Draw(band)
            xc = -700 + (W + 1400) * ease_io(u)
            bdd.polygon([(xc - 520, 0), (xc + 260, 0), (xc - 40, H), (xc - 820, H)], fill=(14, 15, 14, 255))
            bdd.polygon([(xc + 260, 0), (xc + 300, 0), (xc, H), (xc - 40, H)], fill=GREEN + (255,))
            out.alpha_composite(band)
        if kind == "flash" and tt - 0.05 <= t < tt + 0.3:
            k = math.exp(-max(0, t - tt) * 12)
            out.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(235 * k))))
    for fz in FREEZES:
        if fz <= t < fz + 0.12:
            out.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * (1 - (t - fz) / 0.12)))))
    # capa fija: barra de progreso, subtítulos, logo
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, W, 12], fill=(40, 40, 40, 160))
    d.rectangle([0, 0, int(W * clamp(t / DUR)), 12], fill=GREEN + (255,))
    draw_subs(out, t)
    out.alpha_composite(LOGO_S, (54, H - 54 - 118 - 40))
    if t > DUR - 0.25:
        k = (t - (DUR - 0.25)) / 0.25
        out.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * clamp(k)))))
    return out.convert("RGB")

if __name__ == "__main__":
    if WK == -1:   # previsualización de frames sueltos
        for s in sys.argv[4:]:
            frame(int(float(s) * FPS)).save(os.path.join(WD, f"prev_{s}.png"))
        sys.exit()
    n0 = NF * WK // NW; n1 = NF * (WK + 1) // NW
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                          "-pix_fmt", "yuv420p", os.path.join(WD, f"part{WK}.mp4")], stdin=subprocess.PIPE)
    for fi in range(n0, n1):
        p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()
