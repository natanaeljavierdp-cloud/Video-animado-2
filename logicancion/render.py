# -*- coding: utf-8 -*-
"""Logicanción · "Poeta Maldecido" — 5 contradicciones.
Video vertical 1080x1920 @24fps, 100% motion graphics 2D (Pillow + numpy) + ffmpeg.
Uso:
  python3 render.py still 22.5 out.png      # un fotograma
  python3 render.py video out.mp4           # render completo
"""
import sys, os, json, math, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("LOGI_WORK", HERE)
AUDIO = os.path.join(WORK, "voz.mp3")
WORDS = os.path.join(HERE, "words.json")

W, H, FPS = 1080, 1920, 24
DUR = 81.2408
NF = int(math.ceil(DUR * FPS))

BG = (18, 10, 28)
WHITE = (255, 255, 255, 255)
GRAY = (138, 138, 138, 255)
LGRAY = (190, 186, 198, 255)
YEL = (255, 214, 10, 255)
PINK = (255, 77, 141, 255)
DARK = (18, 10, 28, 255)
PANEL = (28, 18, 42, 235)

FONTS = {
    "anton": os.path.join(HERE, "fonts", "Anton-Regular.ttf"),
    "inter-k": "/usr/share/fonts/opentype/inter/Inter-Black.otf",
    "inter-b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "inter-sb": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "inter-m": "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
    "mono-m": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
    "mono-b": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
    "mono-xb": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf",
}

# ----------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def eout(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def einout(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2

def prog(t, t0, d):
    return clamp((t - t0) / d)

def lerp(a, b, k):
    return a + (b - a) * k

def lerpc(c1, c2, k):
    return tuple(int(round(lerp(a, b, k))) for a, b in zip(c1, c2))

def wa(c, a):
    return (c[0], c[1], c[2], int(c[3] * clamp(a)) if len(c) > 3 else int(255 * clamp(a)))

@lru_cache(None)
def FONT(k, size):
    return ImageFont.truetype(FONTS[k], size)

def tw(text, fk, size):
    return FONT(fk, size).getlength(text)

@lru_cache(4096)
def timg(text, fk, size, color, stroke=0, sc=(10, 6, 16, 255)):
    f = FONT(fk, size)
    asc, desc = f.getmetrics()
    pad = 6 + stroke
    top = int(size * 0.18)
    w = int(math.ceil(f.getlength(text))) + 2 * pad
    h = asc + desc + 2 * pad + top
    im = Image.new("RGBA", (max(w, 1), h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad, pad + top), text, font=f, fill=color, stroke_width=stroke, stroke_fill=sc)
    bb = f.getbbox("H")
    cy = pad + top + (bb[1] + bb[3]) / 2.0
    ctop = pad + top + bb[1]
    return im, cy, pad, ctop

def comp(L, im, x, y):
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    ex, ey = min(im.width, L.width - x), min(im.height, L.height - y)
    if ex <= sx0 or ey <= sy0:
        return
    if (sx0, sy0, ex, ey) != (0, 0, im.width, im.height):
        im = im.crop((sx0, sy0, ex, ey))
    L.alpha_composite(im, (x + sx0, y + sy0))

def fade(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    al = np.asarray(im.getchannel("A"), dtype=np.float32) * clamp(a)
    im.putalpha(Image.fromarray(al.astype(np.uint8)))
    return im

def put(L, text, fk, size, color, x, y, anchor="mm", alpha=1.0, stroke=0, clip=1.0, scale=1.0):
    """anchor: h in l/m/r ; v in t (cap top) / m (cap middle) / b (baseline-ish)."""
    if alpha <= 0.003 or not text:
        return tw(text, fk, size)
    im, cy, pad, ctop = timg(text, fk, size, color, stroke)
    w = im.width - 2 * pad
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
        cy *= scale; pad *= scale; ctop *= scale; w *= scale
    x0 = {"l": x - pad, "m": x - pad - w / 2, "r": x - pad - w}[anchor[0]]
    v = anchor[1]
    y0 = y - cy if v == "m" else y - ctop if v == "t" else y - cy * 2 + ctop
    if clip < 1.0:
        cw = int(pad + w * clamp(clip))
        if cw <= 1:
            return w
        im = im.crop((0, 0, cw, im.height))
    comp(L, fade(im, alpha), x0, y0)
    return w

def aa(w, h, fn, s=3):
    im = Image.new("RGBA", (int(w * s), int(h * s)), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), s)
    return im.reduce(s)

def wrap(text, fk, size, maxw):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        tst = (cur + " " + wd).strip()
        if tw(tst, fk, size) <= maxw or not cur:
            cur = tst
        else:
            lines.append(cur); cur = wd
    if cur:
        lines.append(cur)
    return lines

def glow(im, r=18, k=1.0):
    g = im.filter(ImageFilter.GaussianBlur(r))
    if k != 1.0:
        g = fade(g, k)
    return g

def star_pts(cx, cy, R, r, n=5, rot=-90):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180 / n)
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts

def rrect_img(w, h, rad, fill, outline=None, width=0, accent=None):
    def fn(d, s):
        d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), rad * s, fill=fill, outline=outline, width=int(width * s))
        if accent:
            d.rounded_rectangle((0, 0, 9 * s, h * s - 1), rad * s, fill=accent)
            d.rectangle((5 * s, width * s, 9 * s, h * s - 1 - width * s), fill=accent)
    return aa(w, h, fn)

RRCACHE = {}
def rrect(key, *a, **k):
    if key not in RRCACHE:
        RRCACHE[key] = rrect_img(*a, **k)
    return RRCACHE[key]

# ------------------------------------------------------------- datos / tiempos
def load_words():
    raw = json.load(open(WORDS))
    fix = {
        ("tiempo,", 14.48): "tiempo…", ("uno.", 19.1): "uno:", ("dos.", 28.68): "dos:",
        ("tres.", 35.68): "tres:", ("cuatro.", 41.84): "cuatro:", ("cinco.", 48.18): "cinco:",
        ("maldito,", 21.3): "maldito…", ("noche", 24.82): "noches", ("críticas,", 30.64): "críticas…",
        ("cobardía,", 37.82): "cobardía…", ("competencia,", 43.44): "competencia…",
        ("demás,", 50.48): "demás…", ("¿Ahora", 53.76): "Ahora…", ("se", 54.5): "¿se",
        ("o", 55.7): "¿O", ("talento", 64.16): "talento…", ("Robert", 67.88): "Roberts",
        ("errores,", 71.32): "errores…", ("decides,", 73.82): "decides:",
        ("¿contradicción", 74.64): "¿contradicción…", ("bailan,", 79.36): "bailan…",
        ("canción?", 7.74): "canción…", ("¿Pero", 8.74): "¿pero",
    }
    out = []
    i = 0
    while i < len(raw):
        w, a, b = raw[i]
        if w == "Logi" and i + 1 < len(raw) and raw[i + 1][0].startswith("Canción"):
            out.append(["Logicanción.", a, raw[i + 1][2]]); i += 2; continue
        w = fix.get((w, a), w)
        out.append([w, a, b]); i += 1
    return out

KEYW = set("""poeta maldecido wilmer roberts realmente contradicciones contradicción minutos cinco uno dos
tres cuatro feliz maldito depresión críticas respondiéndoles cobardía éxito competencia critican encima
merece propósito francesa xix orgulloso destruido mensaje poesía logicanción piensan""".split())

def norm(w):
    return w.strip("¿?¡!.,:;…'\"").lower()

def build_groups(words):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        txt = " ".join(x[0] for x in cur)
        end = w[0][-1] in ".?:…!" or w[0].endswith("…")
        if end or len(cur) >= 4 or len(txt) >= 17:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    res = []
    for i, g in enumerate(groups):
        t0 = g[0][1]
        nxt = groups[i + 1][0][1] if i + 1 < len(groups) else DUR
        t1 = min(nxt, g[-1][2] + 0.9)
        res.append((t0, t1, g))
    return res

WORDLIST = load_words()
GROUPS = build_groups(WORDLIST)

# tiempos de escena
SC = [0.0, 6.3, 12.2, 17.75, 27.55, 34.5, 40.7, 47.05, 53.5, 57.7, 73.35, 76.75, DUR + 1]
NEQ = [22.08, 31.52, 38.68, 44.38, 51.12]

# envolvente de voz para la onda (escena 2)
def load_env():
    p = os.path.join(WORK, "voz.f32")
    a = np.fromfile(p, dtype=np.float32)
    hop = 160  # 100 Hz
    n = len(a) // hop
    e = np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(1))
    e = e / (np.percentile(e, 98) + 1e-6)
    return np.clip(e, 0, 1.2)

ENV = load_env()

def env_at(t):
    i = int(t * 100)
    return float(ENV[i]) if 0 <= i < len(ENV) else 0.0

# ------------------------------------------------------------------- fondo
_yy, _xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
_yy *= 4; _xx *= 4

def make_static():
    base = np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32)
    # rejilla sutil tipo papel milimetrado
    gl = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(gl)
    for x in range(0, W, 90):
        d.line((x, 0, x, H), fill=10)
    for y in range(0, H, 90):
        d.line((0, y, W, y), fill=10)
    base += np.asarray(gl, np.float32)[..., None] * np.array([0.9, 0.8, 1.2], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    vig = np.clip(1.0 - 0.55 * np.clip(r - 0.35, 0, 1.2) ** 1.6, 0.35, 1.0)
    rng = np.random.default_rng(7)
    grains = [rng.normal(0, 5.0, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    return base, vig[..., None].astype(np.float32), grains

STATIC = None

def background(t):
    base = STATIC[0]
    cx1 = W * (0.5 + 0.18 * math.sin(t * 0.11)); cy1 = H * (0.38 + 0.08 * math.sin(t * 0.07 + 1))
    cx2 = W * (0.5 + 0.25 * math.cos(t * 0.09 + 2)); cy2 = H * (0.78 + 0.06 * math.cos(t * 0.13))
    g = (np.exp(-(((_xx - cx1) ** 2 + (_yy - cy1) ** 2) / (2 * 420.0 ** 2))) * 1.0
         + np.exp(-(((_xx - cx2) ** 2 + (_yy - cy2) ** 2) / (2 * 380.0 ** 2))) * 0.6)
    gi = Image.fromarray(np.clip(g * 255 / 1.3, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    g = np.asarray(gi, np.float32)[..., None] / 255.0
    return base + g * np.array([34, 14, 52], np.float32)

# ------------------------------------------------------------------- logo
@lru_cache(4)
def ball_img(S):
    s = 3
    N = S * s
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    cx = cy = 0.42 * N
    r = 0.27 * N
    X = (xx - cx) / r; Y = (yy - cy) / r
    R2 = X * X + Y * Y
    inside = R2 <= 1.0
    Z = np.sqrt(np.clip(1 - R2, 0, 1))
    lat = np.arcsin(np.clip(Y, -1, 1))
    cl = np.cos(lat)
    lon = np.arcsin(np.clip(X / np.maximum(cl, 1e-3), -1, 1))
    st = math.pi / 11
    fi = np.floor(lat / st); fj = np.floor(lon / st)
    h = np.sin(fi * 12.9898 + fj * 78.233) * 43758.5453
    rnd = h - np.floor(h)
    L = np.clip(-0.55 * X - 0.6 * Y + 0.58 * Z, 0, 1)
    b = 0.18 + 0.55 * L + 0.28 * (rnd - 0.5)
    fl = np.minimum(np.abs(lat / st - np.round(lat / st)), np.abs(lon / st - np.round(lon / st)))
    b = np.where(fl < 0.07, b * 0.35, b)
    sp = (rnd > 0.93) & (L > 0.35)
    c1 = np.array([34, 16, 58], np.float32); c2 = np.array([150, 104, 230], np.float32); c3 = np.array([245, 236, 255], np.float32)
    bb = np.clip(b, 0, 1)[..., None]
    col = np.where(bb < 0.6, c1 + (c2 - c1) * (bb / 0.6), c2 + (c3 - c2) * ((bb - 0.6) / 0.4))
    col = np.where(sp[..., None], c3, col)
    d = np.sqrt(R2)
    a = np.clip((1.0 - d) * r * 0.9, 0, 1) * 255
    rgba = np.dstack([np.clip(col, 0, 255), a]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA").reduce(s)
    return im

@lru_cache(4)
def note_img(S):
    def fn(d, s):
        k = S * s
        hx, hy, rx, ry = 0.37 * k, 0.53 * k, 0.062 * k, 0.045 * k
        ang = math.radians(-22)
        def ell(ox, oy, e):
            return [(hx + (rx + e) * math.cos(u) * math.cos(ang) - (ry + e) * math.sin(u) * math.sin(ang),
                     hy + (rx + e) * math.cos(u) * math.sin(ang) + (ry + e) * math.sin(u) * math.cos(ang))
                    for u in np.linspace(0, 2 * math.pi, 60)]
        sx = hx + rx * 0.92
        top = 0.25 * k
        o = 0.016 * k
        # contorno oscuro
        d.polygon(ell(0, 0, o), fill=DARK)
        d.rectangle((sx - 0.016 * k - o, top - o, sx + o, hy), fill=DARK)
        flag = [(sx, top), (sx + 0.03 * k, top + 0.03 * k), (sx + 0.09 * k, top + 0.07 * k), (sx + 0.1 * k, top + 0.14 * k),
                (sx + 0.08 * k, top + 0.2 * k), (sx + 0.06 * k, top + 0.15 * k), (sx + 0.03 * k, top + 0.11 * k), (sx, top + 0.09 * k)]
        d.polygon(flag, fill=DARK, outline=DARK, width=int(o * 2))
        d.polygon(ell(0, 0, 0), fill=YEL)
        d.rectangle((sx - 0.016 * k, top, sx, hy), fill=YEL)
        d.polygon(flag, fill=YEL)
    return aa(S, S, fn)

def ring_img(S, p_ring=1.0, p_handle=1.0):
    def fn(d, s):
        k = S * s
        c = 0.42 * k; r = 0.335 * k; w = 0.05 * k
        if p_ring > 0:
            a0 = 45
            d.arc((c - r, c - r, c + r, c + r), a0, a0 + 360 * p_ring, fill=WHITE, width=int(w))
        if p_handle > 0:
            u = math.radians(45)
            x0 = c + (r + w * 0.3) * math.cos(u); y0 = c + (r + w * 0.3) * math.sin(u)
            x1 = lerp(x0, 0.93 * k, p_handle); y1 = lerp(y0, 0.93 * k, p_handle)
            hw = 0.085 * k
            d.line((x0, y0, x1, y1), fill=YEL, width=int(hw))
            d.ellipse((x1 - hw / 2, y1 - hw / 2, x1 + hw / 2, y1 + hw / 2), fill=YEL)
    return aa(S, S, fn)

@lru_cache(4)
def logo_full(S):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    im.alpha_composite(ball_img(S)); im.alpha_composite(note_img(S)); im.alpha_composite(ring_img(S))
    return im

# ------------------------------------------------------------------- piezas comunes
def header_contra(L, t, t0, n):
    p = eout(prog(t, t0, 0.5))
    if p <= 0:
        return
    x = 60 + (1 - p) * -40
    put(L, f"ANÁLISIS {n:02d} / 05", "mono-m", 26, GRAY, x, 438, "lm", alpha=p)
    wdt = put(L, "CONTRADICCIÓN", "anton", 84, WHITE, x, 505, "lm", alpha=p)
    put(L, f"{n:02d}", "mono-xb", 80, PINK, x + wdt + 26, 505, "lm", alpha=p)
    # línea
    lw = int(880 * eout(prog(t, t0 + 0.1, 0.6)))
    if lw > 2:
        L.alpha_composite(Image.new("RGBA", (lw, 2), wa(GRAY, 0.6)), (60, 565))

CARD_X, CARD_W = 60, 880
CARD_FS = 46

def card_layout(text):
    lines = wrap(text, "inter-sb", CARD_FS, CARD_W - 90)
    return lines, 96 + 62 * len(lines) + 26

def draw_card(L, t, t0, y, label, text, color, ref):
    p = prog(t, t0, 0.5)
    if p <= 0:
        return
    e = eout(p)
    lines, h = card_layout(text)
    yy = y + (1 - e) * 46
    key = ("card", h, color)
    panel = rrect(key, CARD_W, h, 14, PANEL, outline=color, width=3, accent=color)
    comp(L, fade(panel, e), CARD_X, yy)
    # etiqueta tipo pestaña
    lab_w = int(tw(label, "inter-b", 26)) + 36
    tab = rrect(("tab", lab_w, color), lab_w, 44, 8, color)
    comp(L, fade(tab, e), CARD_X + 30, yy - 22)
    put(L, label, "inter-b", 26, DARK, CARD_X + 30 + lab_w / 2, yy, "mm", alpha=e)
    put(L, ref, "mono-m", 22, GRAY, CARD_X + CARD_W - 28, yy + 42, "rm", alpha=e)
    for i, ln in enumerate(lines):
        q = prog(t, t0 + 0.18 + i * 0.18, 0.55)
        put(L, ln, "inter-sb", CARD_FS, WHITE, CARD_X + 44, yy + 92 + i * 62, "lm", alpha=e, clip=ease(q) * 1.02)

def draw_neq(L, t, t0, cx, cy):
    p1 = prog(t, t0, 0.28); p2 = prog(t, t0 + 0.22, 0.22)
    if p1 <= 0:
        return
    R = 130
    def fn(d, s):
        c = R * s
        bw, th, gap = 64 * s, 11 * s, 17 * s
        l = bw * 2 * eout(p1)
        for yo in (-gap, gap):
            d.rounded_rectangle((c - bw, c + yo - th / 2, c - bw + max(l, th), c + yo + th / 2), th / 2, fill=PINK)
        if p2 > 0:
            x0, y0 = c - 34 * s, c + 58 * s
            x1, y1 = c + 34 * s, c - 58 * s
            xe, ye = lerp(x0, x1, eout(p2)), lerp(y0, y1, eout(p2))
            d.line((x0, y0, xe, ye), fill=PINK, width=int(th))
            for (px, py) in ((x0, y0), (xe, ye)):
                d.ellipse((px - th / 2, py - th / 2, px + th / 2, py + th / 2), fill=PINK)
    im = aa(2 * R, 2 * R, fn, s=3)
    g = glow(im, 16, 0.55 * (1 - 0.5 * prog(t, t0 + 0.4, 1.0)))
    comp(L, g, cx - R, cy - R)
    comp(L, im, cx - R, cy - R)
    # pequeñas marcas laterales
    lp = eout(prog(t, t0 + 0.1, 0.5))
    if lp > 0:
        ln = int(230 * lp)
        L.alpha_composite(Image.new("RGBA", (ln, 2), wa(PINK, 0.5)), (cx - 95 - ln, cy))
        L.alpha_composite(Image.new("RGBA", (ln, 2), wa(PINK, 0.5)), (cx + 95, cy))

# ------------------------------------------------------------------- gráficos extra
def extra_mood(L, t, tshow, tanim, box):
    x0, y0, x1, y1 = box
    a = eout(prog(t, tshow, 0.6))
    if a <= 0:
        return
    put(L, "ESTADO DE ÁNIMO", "mono-b", 26, LGRAY, x0, y0 + 10, "lm", alpha=a)
    put(L, "LECTURA DE LA LETRA", "mono-m", 20, GRAY, x1, y0 + 10, "rm", alpha=a)
    cl, cr, ct, cb = x0 + 140, x1 - 20, y0 + 70, y1 - 50
    put(L, "FELIZ", "mono-b", 24, YEL, x0, ct, "lm", alpha=a)
    put(L, "BAJO", "mono-b", 24, GRAY, x0, cb, "lm", alpha=a)
    put(L, "INICIO", "mono-m", 20, GRAY, cl, cb + 32, "lm", alpha=a)
    put(L, "FINAL", "mono-m", 20, GRAY, cr, cb + 32, "rm", alpha=a)
    vals = [0.94, 0.92, 0.86, 0.76, 0.6, 0.44, 0.3, 0.16, 0.06]
    pts = [(cl + (cr - cl) * i / (len(vals) - 1), cb - (cb - ct) * v) for i, v in enumerate(vals)]
    p = einout(prog(t, tanim, 3.4))
    nseg = len(pts) - 1
    pos = 0.6 + p * (nseg - 0.6)
    pad = 30
    def fn(d, s):
        # rejilla
        for k in range(4):
            yy = (ct + (cb - ct) * k / 3 - (y0)) * s
            for xx in range(int((cl - x0) * s), int((cr - x0) * s), 22 * s):
                d.line((xx, yy + pad * s, xx + 10 * s, yy + pad * s), fill=(138, 138, 138, int(90 * a)), width=s * 2)
        d.line(((cl - x0) * s, (cb - y0 + pad) * s, (cr - x0) * s, (cb - y0 + pad) * s), fill=(138, 138, 138, int(200 * a)), width=2 * s)
        full = int(pos)
        P = [((px - x0) * s, (py - y0 + pad) * s) for px, py in pts]
        segs = []
        for i in range(min(full, nseg)):
            segs.append((P[i], P[i + 1], vals[i + 1]))
        if full < nseg:
            fr = pos - full
            pa, pb = P[full], P[full + 1]
            segs.append((pa, (lerp(pa[0], pb[0], fr), lerp(pa[1], pb[1], fr)), lerp(vals[full], vals[full + 1], fr)))
        for pa, pb, v in segs:
            c = lerpc(YEL, PINK, clamp((0.85 - v) / 0.6))
            c = c[:3] + (int(255 * a),)
            d.line((pa, pb), fill=c, width=7 * s)
            d.ellipse((pb[0] - 3.5 * s, pb[1] - 3.5 * s, pb[0] + 3.5 * s, pb[1] + 3.5 * s), fill=c)
        if segs:
            e = segs[-1][1]; v = segs[-1][2]
            c = lerpc(YEL, PINK, clamp((0.85 - v) / 0.6))[:3] + (int(255 * a),)
            rr = (11 + 2 * math.sin(t * 6)) * s
            d.ellipse((e[0] - rr, e[1] - rr, e[0] + rr, e[1] + rr), fill=c)
            d.ellipse((e[0] - rr * 0.45, e[1] - rr * 0.45, e[0] + rr * 0.45, e[1] + rr * 0.45), fill=(18, 10, 28, int(255 * a)))
    im = aa(x1 - x0, y1 - y0 + 2 * pad, fn, s=2)
    comp(L, im, x0, y0 - pad)

def extra_bar(L, t, tshow, tanim, box):
    x0, y0, x1, y1 = box
    a = eout(prog(t, tshow, 0.6))
    if a <= 0:
        return
    cy = (y0 + y1) / 2 - 30
    put(L, "TIEMPO DE LA CANCIÓN", "mono-b", 28, LGRAY, x0, cy - 80, "lm", alpha=a)
    bw, bh = x1 - x0, 64
    track = rrect(("track", bw), bw, bh, 10, (44, 34, 58, 255))
    comp(L, fade(track, a), x0, cy - bh / 2)
    p = einout(prog(t, tanim, 1.9))
    fw = int(bw * 0.68 * p)
    if fw > 12:
        def fn(d, s):
            d.rounded_rectangle((0, 0, fw * s - 1, bh * s - 1), 10 * s, fill=PINK)
            sh = ((t * 260) % (fw + 200)) - 100
            d.polygon([((sh) * s, 0), ((sh + 40) * s, 0), ((sh + 10) * s, bh * s), ((sh - 30) * s, bh * s)], fill=(255, 255, 255, 40))
        im = aa(fw, bh, fn, s=2)
        mask = rrect(("trackmask", fw), fw, bh, 10, (255, 255, 255, 255)).getchannel("A")
        im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(mask))))
        comp(L, fade(im, a), x0, cy - bh / 2)
    # marcas
    for i in range(11):
        xx = x0 + bw * i / 10
        L.alpha_composite(Image.new("RGBA", (2, 12), wa(GRAY, 0.6 * a)), (int(xx), int(cy + bh / 2 + 8)))
    put(L, "00:00", "mono-m", 22, GRAY, x0, cy + bh / 2 + 42, "lm", alpha=a)
    put(L, "03:39", "mono-m", 22, GRAY, x1, cy + bh / 2 + 42, "rm", alpha=a)
    q = eout(prog(t, tanim + 0.9, 0.6))
    if q > 0:
        bx = x0 + bw * 0.68
        L.alpha_composite(Image.new("RGBA", (2, 40), wa(PINK, q)), (int(bx), int(cy - bh / 2 - 46)))
        put(L, "RESPONDIENDO A CRÍTICOS", "inter-b", 38, PINK, x0, cy + bh / 2 + 104, "lm", alpha=q)
        put(L, "GRAN PARTE DEL TEMA", "mono-m", 22, GRAY, x0, cy + bh / 2 + 150, "lm", alpha=q)

def extra_door(L, t, tshow, tanim, box):
    x0, y0, x1, y1 = box
    a = eout(prog(t, tshow, 0.6))
    if a <= 0:
        return
    cx, cy = (x0 + x1) / 2 - 40, (y0 + y1) / 2 + 10
    fw, fh = 200, 300
    op = einout(prog(t, tanim, 0.6)) * (1 - einout(prog(t, tanim + 1.35, 0.55)))
    ang = op * math.radians(72)
    BW, BH = 620, 420
    def fn(d, s):
        ox, oy = BW / 2 - fw / 2, BH / 2 - fh / 2 + 10
        S = lambda x, y: ((ox + x) * s, (oy + y) * s)
        # luz exterior (interior del marco)
        if op > 0.01:
            d.rectangle((S(0, 0), S(fw, fh)), fill=(255, 214, 10, int(70 * op * a)))
            d.polygon(star_pts(*S(fw * 0.56, fh * 0.38), 44 * s, 18 * s), fill=(255, 214, 10, int(255 * op * a)))
        else:
            d.rectangle((S(0, 0), S(fw, fh)), fill=(12, 7, 20, int(255 * a)))
        # hoja de la puerta (bisagra izquierda, perspectiva)
        vw = fw * math.cos(ang)
        dz = 26 * math.sin(ang)
        panel = [S(0, 0), S(vw, -dz), S(vw, fh + dz), S(0, fh)]
        d.polygon(panel, fill=(30, 20, 44, int(255 * a)), outline=(255, 255, 255, int(255 * a)), width=4 * s)
        kx = vw * 0.82
        d.ellipse((S(kx - 7, fh / 2 - 7), S(kx + 7, fh / 2 + 7)), outline=(255, 255, 255, int(255 * a)), width=3 * s)
        # marco
        d.rectangle((S(-10, -10), S(fw + 10, fh)), outline=(255, 255, 255, int(255 * a)), width=5 * s)
        d.line((S(-140, fh), S(fw + 140, fh)), fill=(138, 138, 138, int(200 * a)), width=3 * s)
    im = aa(BW, BH, fn, s=2)
    if op > 0.02:
        comp(L, glow(im, 22, 0.7 * op), cx - BW / 2, cy - BH / 2)
    comp(L, im, cx - BW / 2, cy - BH / 2)
    put(L, "ADENTRO", "mono-m", 22, GRAY, cx - fw / 2 - 30, cy + fh / 2 + 44, "rm", alpha=a)
    put(L, "AFUERA: ÉXITO", "mono-b", 24, YEL, cx + fw / 2 + 30, cy - fh / 2 + 40, "lm", alpha=a * (0.35 + 0.65 * op))
    st = "PUERTA ABIERTA" if op > 0.5 else "PUERTA CERRADA"
    put(L, st, "mono-m", 22, GRAY, cx + fw / 2 + 30, cy + fh / 2 + 44, "lm", alpha=a)

def extra_score(L, t, tshow, tanim, box):
    x0, y0, x1, y1 = box
    a = eout(prog(t, tshow, 0.6))
    if a <= 0:
        return
    bw, bh = x1 - x0, 300
    by = (y0 + y1) / 2 - bh / 2
    panel = rrect(("score", bw), bw, bh, 12, (24, 16, 36, 230), outline=(80, 70, 96, 255), width=2)
    comp(L, fade(panel, a), x0, by)
    put(L, "MARCADOR", "mono-b", 24, LGRAY, x0 + 30, by + 38, "lm", alpha=a)
    put(L, "LIVE", "mono-m", 20, GRAY, x1 - 30, by + 38, "rm", alpha=a * (0.6 + 0.4 * math.sin(t * 4)))
    L.alpha_composite(Image.new("RGBA", (bw - 60, 2), wa(GRAY, 0.4 * a)), (x0 + 30, int(by + 66)))
    r1 = by + 130
    ps = eout(prog(t, tanim, 0.45))
    r1a = a * (1 - 0.55 * eout(prog(t, tanim + 0.5, 0.5)))
    put(L, "COMPETENCIA", "inter-b", 50, WHITE, x0 + 40, r1, "lm", alpha=r1a)
    put(L, "0", "mono-xb", 70, YEL, x1 - 50, r1, "rm", alpha=r1a)
    if ps > 0:
        L.alpha_composite(Image.new("RGBA", (int((bw - 50) * ps), 8), PINK), (x0 + 25, int(r1 - 4)))
    q = eout(prog(t, tanim + 0.9, 0.5))
    if q > 0:
        r2 = by + 230 + (1 - q) * 20
        put(L, "CRÍTICOS", "inter-b", 50, WHITE, x0 + 40, r2, "lm", alpha=q * a)
        put(L, "VARIOS", "mono-xb", 56, YEL, x1 - 50, r2, "rm", alpha=q * a)

def extra_stairs(L, t, tshow, tanim, box):
    x0, y0, x1, y1 = box
    a = eout(prog(t, tshow, 0.6))
    if a <= 0:
        return
    n, sw, sh = 6, 104, 46
    BW, BH = n * sw + 60, n * sh + 200
    bx = x0 + (x1 - x0 - BW) / 2 - 20
    by = y1 - BH - 10
    base = (30, BH - 30)
    path = [base]
    for i in range(n):
        x, y = path[-1]
        path.append((x, y - sh)); path.append((x + sw, y - sh))
    p = einout(prog(t, tanim, 1.4))
    total = len(path) - 1
    pos = p * total
    i = min(int(pos), total - 1); fr = pos - i
    dot = (lerp(path[i][0], path[i + 1][0], fr), lerp(path[i][1], path[i + 1][1], fr) - 16)
    def fn(d, s):
        P = [(x * s, y * s) for x, y in path]
        d.line(P + [(P[-1][0] + 20 * s, P[-1][1])], fill=(255, 214, 10, int(255 * a)), width=4 * s, joint="curve")
        d.line((P[0], (P[0][0] - 20 * s, P[0][1])), fill=(255, 214, 10, int(255 * a)), width=4 * s)
        r = 13 * s
        d.ellipse((dot[0] * s - r, dot[1] * s - r, dot[0] * s + r, dot[1] * s + r), fill=(255, 255, 255, int(255 * a)))
    im = aa(BW, BH, fn, s=2)
    comp(L, glow(im, 10, 0.5), bx, by)
    comp(L, im, bx, by)
    put(L, "LOS DEMÁS", "mono-m", 22, GRAY, bx + 30, by + BH + 2, "lm", alpha=a)
    put(L, "ARRIBA", "mono-m", 22, GRAY, bx + path[-1][0] + 26, by + path[-1][1] + 34, "rm", alpha=a)
    q = eout(prog(t, tanim + 1.85, 0.5))
    if q > 0:
        tx, ty = bx + path[-1][0] - sw / 2, by + path[-1][1] - 100 - (1 - q) * 20
        im2, cy, pad, ctop = timg("?", "anton", 130, PINK)
        comp(L, glow(fade(im2, q), 14, 0.6), tx - im2.width / 2, ty - cy)
        put(L, "?", "anton", 130, PINK, tx, ty, "mm", alpha=q)

# ------------------------------------------------------------------- escenas
def s1(L, t):
    a = eout(prog(t, 0.05, 0.5))
    put(L, "EXPEDIENTE · LOGICANCIÓN", "mono-m", 26, GRAY, 60, 440, "lm", alpha=a)
    put(L, "ANÁLISIS DE LETRA", "anton", 104, WHITE, 60, 520, "lm", alpha=a, clip=eout(prog(t, 0.1, 0.8)))
    # panel
    pp = eout(prog(t, 0.3, 0.6))
    if pp > 0:
        ph = int(820 * pp)
        panel = rrect(("s1panel",), 880, 820, 14, (24, 16, 36, 220), outline=(80, 70, 96, 255), width=2)
        comp(L, panel.crop((0, 0, 880, max(ph, 2))), 60, 620)
    rows = [("CANCIÓN", "Poeta Maldecido", YEL, 1.95), ("ARTISTA", "Wilmer Roberts", WHITE, 3.9),
            ("PAÍS", "República Dominicana", WHITE, 4.4), ("GÉNERO", "Rap", WHITE, 4.9),
            ("ESTADO", "EN ANÁLISIS", YEL, 5.45)]
    for i, (lab, val, col, t0) in enumerate(rows):
        y = 690 + i * 152
        q = eout(prog(t, t0, 0.35))
        if q <= 0:
            continue
        put(L, lab, "mono-b", 26, GRAY, 100 + (1 - q) * -20, y, "lm", alpha=q)
        put(L, f"{i + 1:02d}", "mono-m", 22, (80, 70, 96, 255), 900, y, "rm", alpha=q)
        n = len(val)
        k = int(round(n * clamp((t - t0 - 0.1) / 0.45)))
        al = 1.0
        if lab == "ESTADO":
            al = 0.45 + 0.55 * (0.5 + 0.5 * math.cos((t - t0) * 2 * math.pi / 0.9))
            if k > 0:
                L.alpha_composite(rrect(("dot",), 18, 18, 9, YEL), (100, int(y + 52 - 9)))
            put(L, val[:k], "inter-b", 54, col, 134, y + 52, "lm", alpha=q * al)
        else:
            put(L, val[:k], "inter-b", 54, col, 100, y + 52, "lm", alpha=q)
        if 0 < k < n and lab != "ESTADO":
            cw = tw(val[:k], "inter-b", 54)
            L.alpha_composite(Image.new("RGBA", (4, 50), YEL), (int(104 + cw), int(y + 27)))
        if lab == "PAÍS":
            fx, fy, fw_, fh_ = 760, y + 20, 120, 78
            fp = eout(prog(t, t0 + 0.3, 0.5))
            def fn(d, s):
                c = (255, 255, 255, int(220 * fp))
                d.rectangle((2 * s, 2 * s, (fw_ - 2) * s, (fh_ - 2) * s), outline=c, width=2 * s)
                cxx, cyy = fw_ / 2 * s, fh_ / 2 * s
                d.rectangle((cxx - 7 * s, 2 * s, cxx + 7 * s, (fh_ - 2) * s), outline=c, width=2 * s)
                d.rectangle((2 * s, cyy - 7 * s, (fw_ - 2) * s, cyy + 7 * s), outline=c, width=2 * s)
                d.rectangle((cxx - 7 * s, cyy - 7 * s, cxx + 7 * s, cyy + 7 * s), fill=(18, 10, 28, 255))
                d.ellipse((cxx - 5 * s, cyy - 5 * s, cxx + 5 * s, cyy + 5 * s), outline=c, width=2 * s)
            if fp > 0:
                comp(L, aa(fw_, fh_, fn), fx, fy)
        if i < 4:
            lw = int(800 * eout(prog(t, t0 + 0.2, 0.5)))
            if lw > 2:
                L.alpha_composite(Image.new("RGBA", (lw, 1), wa(GRAY, 0.35)), (100, int(y + 112)))
    # línea de escaneo
    if pp >= 1:
        sy = 620 + ((t * 260) % 820)
        L.alpha_composite(Image.new("RGBA", (880, 2), (255, 214, 10, 40)), (60, int(sy)))

def s2(L, t):
    a = eout(prog(t, 6.3, 0.5))
    tf = 10.35
    put(L, "SEÑAL DE VOZ · EN VIVO" if t < tf else "SEÑAL CONGELADA", "mono-b", 26, GRAY, 60, 600, "lm", alpha=a)
    tc = min(t, tf)
    put(L, f"{int(tc // 60):02d}:{tc % 60:05.2f}", "mono-b", 26, YEL if t < tf else GRAY, 900, 600, "rm", alpha=a)
    cy = 840
    nb = 44
    flat = eout(prog(t, tf, 0.5))
    def fn(d, s):
        bw = 860 / nb
        for i in range(nb):
            tt = tc - (nb - 1 - i) * 0.045
            e = env_at(tt) if tt > 6.25 else 0.0
            e = e * (0.75 + 0.25 * math.sin(i * 1.7 + tc * 9))
            hh = max(3, 190 * e * (1 - flat)) if flat < 1 else 3
            x = (i * bw + bw * 0.22)
            c = (255, 214, 10, int(255 * a))
            d.rounded_rectangle((x * s, (200 - hh) * s, (x + bw * 0.56) * s, (200 + hh) * s), 4 * s, fill=c)
        if flat > 0:
            d.line((0, 200 * s, 860 * s, 200 * s), fill=(255, 214, 10, int(255 * a * flat)), width=4 * s)
    im = aa(860, 400, fn, s=2)
    comp(L, glow(im, 14, 0.4), 70, cy - 200)
    comp(L, im, 70, cy - 200)
    q = eout(prog(t, 10.55, 0.6))
    if q > 0:
        put(L, "¿QUÉ DICE", "anton", 140, WHITE, 540, 1200 - (1 - q) * 30, "mm", alpha=q)
        q2 = eout(prog(t, 10.75, 0.6))
        put(L, "REALMENTE?", "anton", 140, YEL, 540, 1370 - (1 - q2) * 30, "mm", alpha=q2)

def s3(L, t):
    a = eout(prog(t, 12.2, 0.5))
    cx, cy, R = 540, 820, 230
    p = einout(prog(t, 12.45, 3.2))
    secs = 219 * p
    put(L, "DURACIÓN DE LA CANCIÓN", "mono-b", 28, GRAY, 540, 530, "mm", alpha=a)
    def fn(d, s):
        c = (R + 30) * s
        for k in range(60):
            ang = math.radians(k * 6 - 90)
            r0 = (R + 14) * s; r1 = (R + (26 if k % 5 == 0 else 20)) * s
            col = (255, 214, 10, int(220 * a)) if k / 60 <= p and p > 0 else (138, 138, 138, int(140 * a))
            d.line((c + r0 * math.cos(ang), c + r0 * math.sin(ang), c + r1 * math.cos(ang), c + r1 * math.sin(ang)), fill=col, width=3 * s)
        d.ellipse((c - R * s, c - R * s, c + R * s, c + R * s), outline=(60, 48, 78, int(255 * a)), width=10 * s)
        if p > 0:
            d.arc((c - R * s, c - R * s, c + R * s, c + R * s), -90, -90 + 360 * p, fill=(255, 214, 10, int(255 * a)), width=10 * s)
    im = aa(2 * (R + 30), 2 * (R + 30), fn, s=2)
    comp(L, im, cx - R - 30, cy - R - 30)
    done = p >= 1
    put(L, f"{int(secs // 60):02d}:{int(secs % 60):02d}", "mono-xb", 120, YEL if done else WHITE, cx, cy - 10, "mm", alpha=a)
    put(L, "MIN : SEG", "mono-m", 24, GRAY, cx, cy + 80, "mm", alpha=a)
    q = eout(prog(t, 16.05, 0.5))
    if q > 0:
        n = int(round(5 * eout(prog(t, 16.05, 0.45))))
        im2, _, _, _ = timg(str(n), "mono-xb", 300, PINK)
        put(L, str(n), "mono-xb", 300, PINK, 540, 1270 - (1 - q) * 30, "mm", alpha=q)
        put(L, "CONTRADICCIONES", "anton", 92, WHITE, 540, 1470, "mm", alpha=eout(prog(t, 16.4, 0.5)))
        put(L, "ENCONTRADAS EN LA LETRA", "mono-m", 24, GRAY, 540, 1545, "mm", alpha=eout(prog(t, 16.6, 0.5)))

CONTRAS = [
    dict(n=1, th=18.12, tc1=19.84, tq=22.08, ta=23.3, fn=extra_mood,
         a="Es feliz siendo un poeta maldito.",
         b="Habla de tristeza profunda, noches sin dormir y de haberlo perdido todo."),
    dict(n=2, th=27.82, tc1=29.38, tq=31.52, ta=31.75, fn=extra_bar,
         a="No le importan las críticas.",
         b="Dedica buena parte de la canción a contestarlas."),
    dict(n=3, th=34.76, tc1=36.4, tq=38.68, ta=38.95, fn=extra_door,
         a="No se escondió por cobardía.",
         b="Admite que se escondió del éxito."),
    dict(n=4, th=40.94, tc1=42.62, tq=44.38, ta=44.6, fn=extra_score,
         a="No tiene competencia.",
         b="Otros raperos lo critican por no ser constante."),
    dict(n=5, th=47.28, tc1=48.98, tq=51.12, ta=49.45, fn=extra_stairs,
         a="Está por encima de los demás.",
         b="Duda si de verdad merece su éxito."),
]

def make_contra(c):
    _, h1 = card_layout(c["a"])
    _, h2 = card_layout(c["b"])
    y1 = 620
    ny = y1 + h1 + 62
    y2 = ny + 62
    ey = y2 + h2 + 50
    box = (70, ey, 900, 1600)
    def f(L, t):
        header_contra(L, t, c["th"], c["n"])
        draw_card(L, t, c["tc1"], y1, "LO QUE DICE", c["a"], YEL, f"REF. C{c['n']}-A")
        draw_neq(L, t, c["tq"], 500, ny)
        draw_card(L, t, c["tq"] + 0.22, y2, "PERO DESPUÉS DICE", c["b"], PINK, f"REF. C{c['n']}-B")
        c["fn"](L, t, c["tc1"] + 0.3, c["ta"], box)
    return f

def s9(L, t):
    dk = eout(prog(t, 53.55, 0.5))
    L.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(95 * dk))))
    a = eout(prog(t, 53.6, 0.45))
    cx, cy = 540, 640
    # marco de congelado
    bw, bh = 520, 290
    def fn(d, s):
        c = (255, 77, 141, int(255 * a)); L_ = 44 * s; th = 4 * s
        for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x = sx * (bw - 1) * s; y = sy * (bh - 1) * s
            dx = -1 if sx else 1; dy = -1 if sy else 1
            d.line((x, y, x + dx * L_, y), fill=c, width=th)
            d.line((x, y, x, y + dy * L_), fill=c, width=th)
    comp(L, aa(bw, bh, fn), cx - bw / 2, cy - bh / 2 - 20)
    put(L, "5/5", "mono-xb", 170, PINK, cx, cy - 40, "mm", alpha=a)
    put(L, "CONTRADICCIONES", "mono-b", 28, LGRAY, cx, cy + 70, "mm", alpha=a)
    blink = 0.5 + 0.5 * math.cos((t - 53.6) * 2 * math.pi / 1.0)
    L.alpha_composite(rrect(("pz",), 16, 16, 2, GRAY), (cx - bw // 2, int(cy - bh / 2 - 60)))
    put(L, "PAUSA · CONTADOR CONGELADO", "mono-m", 22, GRAY, cx - bw / 2 + 28, cy - bh / 2 - 52, "lm", alpha=a * (0.5 + 0.5 * blink))
    q1 = eout(prog(t, 54.5, 0.6))
    if q1 > 0:
        put(L, "¿ERROR?", "anton", 150, GRAY, 540 - (1 - q1) * 160, 1010, "mm", alpha=q1)
    qv = eout(prog(t, 55.6, 0.5))
    if qv > 0:
        lw = int(300 * qv)
        L.alpha_composite(Image.new("RGBA", (lw, 2), wa(GRAY, 0.6)), (540 - 60 - lw, 1140))
        L.alpha_composite(Image.new("RGBA", (lw, 2), wa(GRAY, 0.6)), (540 + 60, 1140))
        put(L, "VS", "mono-b", 34, LGRAY, 540, 1140, "mm", alpha=qv)
    q2 = eout(prog(t, 56.3, 0.6))
    if q2 > 0:
        im, cyy, _, _ = timg("¿A PROPÓSITO?", "anton", 150, YEL)
        x = 540 + (1 - q2) * 160
        comp(L, glow(fade(im, q2), 18, 0.35), x - im.width / 2, 1275 - cyy)
        put(L, "¿A PROPÓSITO?", "anton", 150, YEL, x, 1275, "mm", alpha=q2)

def balance(L, t, a):
    t1, t2 = 63.24, 65.22
    th = 0.0
    if t >= t1:
        th = 9 * einout(prog(t, t1, 0.7))
    if t >= t2:
        tau = t - t2
        th = 9 * math.exp(-2.0 * tau) * math.cos(3.4 * tau)
    BW, BH = 860, 470
    px, py = BW / 2, 90
    half = 290
    rad = math.radians(th)
    lx, ly = px - half * math.cos(rad), py + half * math.sin(rad)
    rx, ry = px + half * math.cos(rad), py - half * math.sin(rad)
    hang = 150
    ql = eout(prog(t, t1, 0.45)); qr = eout(prog(t, t2, 0.45))
    def fn(d, s):
        A = int(255 * a)
        wcol = (255, 255, 255, A)
        S = lambda x, y: (x * s, y * s)
        d.polygon([S(px, py + 10), S(px - 70, py + 300), S(px + 70, py + 300)], outline=wcol, width=3 * s)
        d.line((S(px - 130, py + 300), S(px + 130, py + 300)), fill=wcol, width=3 * s)
        d.line((S(lx, ly), S(rx, ry)), fill=wcol, width=5 * s)
        d.ellipse((S(px - 10, py - 10), S(px + 10, py + 10)), fill=wcol)
        for (ex, ey, q, col) in ((lx, ly, ql, (255, 214, 10)), (rx, ry, qr, (255, 77, 141))):
            by = ey + hang
            d.line((S(ex, ey), S(ex - 70, by)), fill=(190, 186, 198, A), width=2 * s)
            d.line((S(ex, ey), S(ex + 70, by)), fill=(190, 186, 198, A), width=2 * s)
            d.arc((S(ex - 95, by - 40), S(ex + 95, by + 40)), 0, 180, fill=wcol, width=4 * s)
            d.line((S(ex - 95, by), S(ex + 95, by)), fill=wcol, width=3 * s)
            if q > 0:
                hh = 46 * q
                d.rounded_rectangle((S(ex - 46, by - hh), S(ex + 46, by)), 4 * s, fill=col + (int(A * q),))
    im = aa(BW, BH, fn, s=2)
    ox, oy = 500 - BW / 2, 870
    comp(L, im, ox, oy)
    if ql > 0:
        put(L, "ORGULLO", "inter-b", 42, YEL, ox + lx, oy + ly + hang + 78, "mm", alpha=ql * a)
    if qr > 0:
        put(L, "DOLOR", "inter-b", 42, PINK, ox + rx, oy + ry + hang + 78, "mm", alpha=qr * a)
    qe = eout(prog(t, 66.2, 0.5))
    if qe > 0:
        put(L, "EQUILIBRIO", "mono-b", 26, LGRAY, ox + px, oy + py + 340, "mm", alpha=qe * a)

def s10(L, t):
    out = eout(prog(t, 67.2, 0.5))
    a = eout(prog(t, 57.8, 0.5)) * (1 - out)
    if a > 0:
        yo = -out * 60
        panel = rrect(("enc",), 880, 330, 14, (24, 16, 36, 230), outline=(80, 70, 96, 255), width=2)
        comp(L, fade(panel, a), 60, 430 + yo)
        put(L, "ENCICLOPEDIA · TÉRMINO LITERARIO", "mono-m", 24, GRAY, 100, 480 + yo, "lm", alpha=a)
        put(L, "POETA MALDITO", "anton", 120, WHITE, 100, 580 + yo, "lm", alpha=a, clip=eout(prog(t, 57.9, 0.7)))
        hf = eout(prog(t, 60.7, 0.4)); hs = eout(prog(t, 61.4, 0.4))
        q = eout(prog(t, 58.5, 0.5))
        w1 = put(L, "Francia", "inter-sb", 48, lerpc(LGRAY, YEL, hf), 100, 690 + yo, "lm", alpha=a * q)
        w2 = put(L, "  ·  ", "inter-sb", 48, GRAY, 100 + w1, 690 + yo, "lm", alpha=a * q)
        put(L, "Siglo XIX", "inter-sb", 48, lerpc(LGRAY, YEL, hs), 100 + w1 + w2, 690 + yo, "lm", alpha=a * q)
        ba = eout(prog(t, 62.5, 0.6)) * (1 - out)
        if ba > 0:
            balance(L, t, ba)
    # segunda parte: el nombre y la hipótesis
    b = eout(prog(t, 67.45, 0.5))
    if b > 0:
        put(L, "NOMBRE QUE ELIGIÓ", "mono-m", 26, GRAY, 540, 470, "mm", alpha=b)
        put(L, "WILMER ROBERTS", "inter-b", 62, WHITE, 540, 545, "mm", alpha=b)
        ap = eout(prog(t, 68.1, 0.45))
        if ap > 0:
            L.alpha_composite(Image.new("RGBA", (3, int(80 * ap)), wa(YEL, 1)), (539, 600))
            if ap > 0.95:
                def fn(d, s):
                    d.polygon([(0, 0), (24 * s, 0), (12 * s, 16 * s)], fill=YEL)
                comp(L, aa(24, 16, fn), 528, 680)
        q = eout(prog(t, 68.45, 0.5))
        put(L, "“POETA MALDECIDO”", "anton", 104, YEL, 540, 770, "mm", alpha=q, clip=q)
        put(L, "≈ EL «POETA MALDITO» FRANCÉS", "mono-m", 26, GRAY, 540, 860, "mm", alpha=eout(prog(t, 68.9, 0.5)))
        h1 = eout(prog(t, 69.5, 0.5))
        put(L, "ESTAS CONTRADICCIONES", "inter-sb", 46, LGRAY, 540, 1010, "mm", alpha=h1)
        put(L, "PUEDE QUE NO SEAN…", "inter-sb", 46, LGRAY, 540, 1075, "mm", alpha=eout(prog(t, 70.6, 0.5)))
        e1 = eout(prog(t, 71.25, 0.4))
        dim = 1 - 0.55 * eout(prog(t, 72.4, 0.5))
        if e1 > 0:
            put(L, "ERRORES", "anton", 160, WHITE, 540, 1395, "mm", alpha=e1 * dim)
            sp = eout(prog(t, 72.1, 0.3))
            if sp > 0:
                ww = int(tw("ERRORES", "anton", 160) + 40)
                L.alpha_composite(Image.new("RGBA", (int(ww * sp), 12), PINK), (540 - ww // 2, 1395 - 6))
        m = eout(prog(t, 72.4, 0.55))
        if m > 0:
            im, cyy, _, _ = timg("EL MENSAJE", "anton", 160, YEL)
            comp(L, glow(fade(im, m), 18, 0.35), 540 - im.width / 2, 1185 - cyy)
            put(L, "EL MENSAJE", "anton", 160, YEL, 540, 1185, "mm", alpha=1.0, clip=m)

def s11(L, t):
    a = eout(prog(t, 73.4, 0.5))
    put(L, "TÚ DECIDES", "mono-b", 30, GRAY, 540, 470, "mm", alpha=a)
    put(L, "¿CONTRADICCIÓN", "anton", 112, WHITE, 540, 580, "mm", alpha=a)
    put(L, "O POESÍA?", "anton", 112, WHITE, 540, 715, "mm", alpha=eout(prog(t, 73.6, 0.5)))
    for i, (txt, col, t0) in enumerate((("CONTRADICCIÓN", PINK, 74.6), ("POESÍA", YEL, 75.55))):
        q = eout(prog(t, t0, 0.5))
        if q <= 0:
            continue
        y = 860 + i * 175
        x = 90 + (1 - q) * (-40 if i == 0 else 40)
        bw, bh = 800, 140
        btn = rrect(("btn", i), bw, bh, 70, col[:3] + (36,), outline=col, width=4)
        comp(L, fade(btn, q), x, y)
        def fn(d, s, col=col):
            d.ellipse((4 * s, 4 * s, 48 * s, 48 * s), outline=col, width=4 * s)
            d.ellipse((14 * s, 14 * s, 38 * s, 38 * s), fill=col)
        comp(L, fade(aa(52, 52, fn), q), x + 44, y + bh / 2 - 26)
        put(L, txt, "anton", 70, col, x + 130, y + bh / 2, "lm", alpha=q)
        sh = ((t - t0) * 0.45) % 1.6
        if sh < 1:
            sx = int(x + bw * sh)
            L.alpha_composite(Image.new("RGBA", (6, bh - 30), (255, 255, 255, int(40 * q))), (sx, y + 15))
    q = eout(prog(t, 75.0, 0.5))
    if q > 0:
        bob = 8 * math.sin((t - 75.0) * 2.4)
        def fn(d, s):
            c = (255, 255, 255, 255)
            d.rounded_rectangle((4 * s, 4 * s, 156 * s, 106 * s), 22 * s, outline=c, width=5 * s)
            d.polygon([(40 * s, 104 * s), (40 * s, 140 * s), (80 * s, 104 * s)], fill=(18, 10, 28, 255))
            d.line((40 * s, 106 * s, 40 * s, 138 * s), fill=c, width=5 * s)
            d.line((40 * s, 138 * s, 74 * s, 106 * s), fill=c, width=5 * s)
            for k in range(3):
                cx = (52 + k * 28) * s
                d.ellipse((cx - 7 * s, 48 * s, cx + 7 * s, 62 * s), fill=YEL)
        comp(L, fade(aa(160, 145, fn), q), 380, 1260)
        put(L, "COMENTA", "mono-b", 30, LGRAY, 580, 1300, "lm", alpha=q)
        put(L, "TU RESPUESTA", "mono-m", 24, GRAY, 580, 1345, "lm", alpha=q)
        def fa(d, s):
            d.line((30 * s, 0, 30 * s, 70 * s), fill=YEL, width=6 * s)
            d.polygon([(8 * s, 58 * s), (52 * s, 58 * s), (30 * s, 88 * s)], fill=YEL)
        comp(L, fade(aa(60, 90, fa), q), 430, 1440 + bob)

def s12(L, t):
    S = 460
    cx, cy = 540, 760
    pb = eout(prog(t, 76.85, 0.6))
    if pb > 0:
        sc = 0.86 + 0.14 * pb
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gl = rrect(("glow",), 300, 300, 150, (150, 104, 230, 255))
        g.alpha_composite(gl, (int(0.42 * S - 150), int(0.42 * S - 150)))
        g = g.filter(ImageFilter.GaussianBlur(60))
        comp(L, fade(g, 0.55 * pb * (0.85 + 0.15 * math.sin(t * 2))), cx - S / 2, cy - S / 2)
        b = ball_img(S)
        bs = b.resize((int(S * sc), int(S * sc)), Image.LANCZOS)
        ox = cx - S / 2 + 0.42 * S * (1 - sc); oy = cy - S / 2 + 0.42 * S * (1 - sc)
        comp(L, fade(bs, pb), ox, oy)
        # destello
        gp = prog(t, 77.5, 0.6)
        if 0 < gp < 1:
            def fn(d, s):
                x = lerp(-0.2, 1.1, gp) * S * s
                d.polygon([(x, 0), (x + 40 * s, 0), (x - 140 * s, S * s), (x - 180 * s, S * s)], fill=(255, 255, 255, 110))
            band = aa(S, S, fn, s=1)
            mask = bs.getchannel("A")
            bm = Image.new("L", (S, S), 0); bm.paste(mask, (int(0.42 * S * (1 - sc)), int(0.42 * S * (1 - sc))))
            band.putalpha(Image.fromarray(np.minimum(np.asarray(band.getchannel("A")), np.asarray(bm))))
            comp(L, band, cx - S / 2, cy - S / 2)
    pn = eout(prog(t, 77.2, 0.4))
    if pn > 0:
        comp(L, fade(note_img(S), pn), cx - S / 2, cy - S / 2)
    pr = einout(prog(t, 77.45, 0.5)); ph = eout(prog(t, 77.85, 0.3))
    if pr > 0:
        comp(L, ring_img(S, pr, ph), cx - S / 2, cy - S / 2)
    pt = prog(t, 78.0, 0.5)
    if pt > 0:
        put(L, "LOGICANCIÓN", "anton", 150, WHITE, 540, 1100, "mm", alpha=eout(pt), clip=eout(pt))
    l1 = "Hay canciones que se bailan…"; l2 = "pero no se piensan."
    k1 = int(round(len(l1) * prog(t, 78.35, 1.1))); k2 = int(round(len(l2) * prog(t, 79.95, 0.8)))
    if k1:
        put(L, l1[:k1], "inter-m", 44, LGRAY, 540 - tw(l1, "inter-m", 44) / 2, 1210, "lm")
    if k2:
        put(L, l2[:k2], "inter-m", 44, YEL, 540 - tw(l2, "inter-m", 44) / 2, 1272, "lm")
    q = eout(prog(t, 79.3, 0.6))
    if q > 0:
        put(L, "@logicancion", "inter-b", 78, WHITE, 540, 1400 - (1 - q) * 24, "mm", alpha=q)
    qb = eout(prog(t, 79.75, 0.6))
    if qb > 0:
        sc = 0.94 + 0.06 * qb + 0.012 * math.sin((t - 79.75) * 3.0) * qb
        bw, bh = 420, 110
        btn = rrect(("sig",), bw, bh, 55, YEL)
        g = glow(btn, 22, 0.35 * qb)
        bwi, bhi = int(bw * sc), int(bh * sc)
        comp(L, g.resize((bwi, bhi), Image.LANCZOS), 540 - bwi / 2, 1540 - bhi / 2)
        comp(L, fade(btn.resize((bwi, bhi), Image.LANCZOS), qb), 540 - bwi / 2, 1540 - bhi / 2)
        put(L, "SÍGUEME", "inter-k", 50, DARK, 540, 1540, "mm", alpha=qb, scale=sc)

SCENES = [s1, s2, s3] + [make_contra(c) for c in CONTRAS] + [s9, s10, s11, s12]

# ------------------------------------------------------------------- UI
def counter_ui(L, t):
    a = eout(prog(t, 11.4, 0.5)) * (1 - eout(prog(t, 53.5, 0.35)))
    if a <= 0:
        return
    n = sum(1 for x in NEQ if t >= x)
    last = max([x for x in NEQ if t >= x], default=-10)
    rx, y = 1040, 86
    dw = tw("0/5", "mono-xb", 54)
    lbl_x = rx - dw - 16
    put(L, "CONTRADICCIONES:", "inter-b", 30, LGRAY, lbl_x, y, "rm", alpha=a)
    r = prog(t, last, 0.4)
    flash = 1 - prog(t, last + 0.2, 0.8)
    col = PINK if n == 5 else lerpc(WHITE, PINK, flash if n > 0 else 0)
    put(L, "/5", "mono-xb", 54, WHITE if n < 5 else PINK, rx, y, "rm", alpha=a)
    sw = tw("/5", "mono-xb", 54)
    dx = rx - sw
    if r < 1 and n > 0:
        e = einout(r)
        put(L, str(n - 1), "mono-xb", 54, WHITE, dx, y - 44 * e, "rm", alpha=a * (1 - e))
        put(L, str(n), "mono-xb", 54, col, dx, y + 44 * (1 - e), "rm", alpha=a * e)
    else:
        put(L, str(n), "mono-xb", 54, col, dx, y, "rm", alpha=a)

SUB_FS = 84
@lru_cache(512)
def group_layout(gi):
    t0, t1, g = GROUPS[gi]
    words = [w[0].upper() for w in g]
    sp = tw(" ", "anton", SUB_FS)
    lines, cur, curw = [], [], 0
    for i, w in enumerate(words):
        ww = tw(w, "anton", SUB_FS)
        if cur and curw + sp + ww > 940:
            lines.append((cur, curw)); cur, curw = [], 0
        cur.append((i, w, ww)); curw += (sp if len(cur) > 1 else 0) + ww
    lines.append((cur, curw))
    pos = {}
    for li, (ln, lw) in enumerate(lines):
        x = 540 - lw / 2
        for (i, w, ww) in ln:
            pos[i] = (x, li)
            x += ww + sp
    return words, pos, len(lines)

def subtitles(L, t):
    for gi, (t0, t1, g) in enumerate(GROUPS):
        if not (t0 - 0.05 <= t < t1):
            continue
        words, pos, nl = group_layout(gi)
        ga = 1 - prog(t, t1 - 0.12, 0.12)
        ys = [250] if nl == 1 else [205, 300]
        for i, (w, a, b) in enumerate(g):
            q = prog(t, a - 0.04, 0.12)
            if q <= 0:
                continue
            x, li = pos[i]
            col = YEL if norm(w) in KEYW else WHITE
            put(L, words[i], "anton", SUB_FS, col, x, ys[li] + (1 - eout(q)) * 12, "lm", alpha=eout(q) * ga, stroke=6)

def ui(t):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # barra de progreso
    L.alpha_composite(Image.new("RGBA", (W, 10), (255, 255, 255, 28)), (0, 0))
    pw = int(W * clamp(t / DUR))
    if pw > 0:
        L.alpha_composite(Image.new("RGBA", (pw, 10), YEL), (0, 0))
    counter_ui(L, t)
    subtitles(L, t)
    lg = logo_full(84)
    comp(L, lg, 34, 1776)
    put(L, "@logicancion", "inter-sb", 32, WHITE, 128, 1818, "lm")
    return L

# ------------------------------------------------------------------- frame
def scene_at(t):
    for i in range(len(SC) - 1):
        if SC[i] <= t < SC[i + 1]:
            return i
    return len(SC) - 2

TR_PRE, TR_POST = 0.22, 0.3

def to_arr(L):
    return np.asarray(L, np.float32)

def over(bg, L):
    a = to_arr(L)
    al = a[..., 3:4] / 255.0
    return bg * (1 - al) + a[..., :3] * al

COLX = np.arange(W, dtype=np.float32)

def frame(t):
    bg = background(t)
    i = scene_at(t)
    Lc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENES[i](Lc, t)
    img = over(bg, Lc)
    # transición de barrido
    for k in (i, i + 1):
        if 1 <= k < len(SCENES):
            T = SC[k]
            if T - TR_PRE <= t < T + TR_POST:
                p = einout((t - (T - TR_PRE)) / (TR_PRE + TR_POST))
                Lo = Image.new("RGBA", (W, H), (0, 0, 0, 0)); SCENES[k - 1](Lo, min(t, T - 0.001))
                Ln = Image.new("RGBA", (W, H), (0, 0, 0, 0)); SCENES[k](Ln, max(t, T))
                A = over(bg, Lo); B = over(bg, Ln)
                edge = -260 + p * (W + 520)
                m = np.clip((edge - COLX) / 260 + 0.5, 0, 1)[None, :, None]
                img = A * (1 - m) + B * m
                band = np.exp(-((COLX - edge) / 70.0) ** 2)[None, :, None]
                img = img + band * np.array([60, 40, 90], np.float32) * math.sin(math.pi * p)
                break
    # cámara: zoom y paneo lentos
    s = 1.03 + 0.012 * math.sin(t * 0.21)
    dx = 7 * math.sin(t * 0.13); dy = 9 * math.sin(t * 0.17 + 0.5)
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    cx, cy = W / 2, H / 2
    pil = pil.transform((W, H), Image.AFFINE, (1 / s, 0, cx - (cx + dx) / s, 0, 1 / s, cy - (cy + dy) / s), Image.BICUBIC)
    arr = np.asarray(pil, np.float32) * STATIC[1]
    gi = STATIC[2][int(t * FPS) % len(STATIC[2])]
    gr = np.asarray(Image.fromarray(gi + 128).resize((W, H), Image.BILINEAR) if False else gi.repeat(2, 0).repeat(2, 1), np.float32)
    arr = arr + gr[..., None]
    out = over(arr, ui(t))
    return np.clip(out, 0, 255).astype(np.uint8)

def init():
    global STATIC
    if STATIC is None:
        STATIC = make_static()

def render_idx(i):
    init()
    return frame(i / FPS).tobytes()

# ------------------------------------------------------------------- audio
def build_audio(out_wav):
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", AUDIO, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n = max(len(v), int(NF / FPS * sr))
    mix = np.zeros((n, 2), np.float32); mix[: len(v)] = v
    rng = np.random.default_rng(3)
    def whoosh(t0):
        d = 0.6; m = int(d * sr)
        x = rng.normal(0, 1, m).astype(np.float32)
        # filtro paso-bajo móvil + paso-alto suave -> soplo aireado
        k = 24; x = np.convolve(x, np.ones(k) / k, mode="same")
        x = x - np.convolve(x, np.ones(200) / 200, mode="same")
        tt = np.linspace(0, 1, m)
        env = np.sin(np.pi * tt) ** 2.2
        x = x * env / (np.abs(x).max() + 1e-6) * 0.045
        pan = np.stack([x * (1 - 0.4 * tt), x * (0.6 + 0.4 * tt)], 1)
        s0 = int((t0 - 0.25) * sr)
        mix[max(0, s0): s0 + m] += pan[: len(mix[max(0, s0): s0 + m])]
    def thump(t0):
        d = 0.7; m = int(d * sr)
        tt = np.arange(m) / sr
        f = 62 * np.exp(-tt * 3) + 38
        ph = 2 * np.pi * np.cumsum(f) / sr
        x = np.sin(ph) * np.exp(-tt * 6.5) * np.minimum(tt / 0.006, 1) * 0.16
        s0 = int(t0 * sr)
        mix[s0: s0 + m] += np.stack([x, x], 1)[: len(mix[s0: s0 + m])]
    for T in SC[1:-1]:
        whoosh(T)
    for T in NEQ:
        thump(T)
    peak = np.abs(mix).max()
    if peak > 0.98:
        mix *= 0.98 / peak
    mix.astype(np.float32).tofile(out_wav + ".f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", out_wav + ".f32", out_wav], check=True)
    os.remove(out_wav + ".f32")

def render_video(out):
    from multiprocessing import Pool
    wav = os.path.join(WORK, "mix.wav")
    build_audio(wav)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-tune", "film", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart",
           "-t", f"{NF / FPS:.3f}", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for k, b in enumerate(pool.imap(render_idx, range(NF), chunksize=4)):
            p.stdin.write(b)
            if k % 120 == 0:
                print(f"frame {k}/{NF}", flush=True)
    p.stdin.close(); p.wait()
    print("ok", out)

if __name__ == "__main__":
    if sys.argv[1] == "still":
        init()
        for tt in sys.argv[2].split(","):
            Image.fromarray(frame(float(tt))).save(sys.argv[3].replace("#", tt))
    elif sys.argv[1] == "video":
        render_video(sys.argv[2])
