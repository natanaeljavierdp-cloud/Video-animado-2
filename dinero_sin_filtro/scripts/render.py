import json, math, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
FPS = 24
MAIN = 56.0
DIR = os.path.dirname(os.path.abspath(__file__))

DARK = (14, 15, 14); BONE = (247, 245, 240)
BLACK = (17, 17, 17); GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48)
WHITE = (255, 255, 255)

FI = "/usr/share/fonts/opentype/inter/"
FJ = "/usr/share/fonts/truetype/jetbrains-mono/"
_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc:
        p = {"black": FI + "Inter-Black.otf", "xb": FI + "Inter-ExtraBold.otf", "bold": FI + "Inter-Bold.otf",
             "semi": FI + "Inter-SemiBold.otf", "mono": FJ + "JetBrainsMono-ExtraBold.ttf",
             "monob": FJ + "JetBrainsMono-Bold.ttf", "monom": FJ + "JetBrainsMono-Medium.ttf"}[name]
        _fc[k] = ImageFont.truetype(p, size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def col(c, a=255): return (int(c[0]), int(c[1]), int(c[2]), int(clamp(a / 255) * 255))

# ---------------------------------------------------------------- timing
SC = [  # (start, end, kind)
    (0.00, 2.20, "dark"), (2.20, 6.44, "bone"), (6.44, 11.02, "bone"), (11.02, 15.96, "dark"),
    (15.96, 21.62, "bone"), (21.62, 29.84, "dark"), (29.84, 36.88, "dark"), (36.88, 43.12, "dark"),
    (43.12, 50.72, "bone"), (50.72, MAIN, "dark")]
WIPES = [2.20, 6.44, 11.02, 15.96, 21.62, 36.88, 43.12, 50.72]  # sweep + flash
def scene_at(t):
    for i, (a, b, k) in enumerate(SC):
        if t < b: return i
    return len(SC) - 1

# ---------------------------------------------------------------- words / subtitles
WORDS = json.load(open(os.path.join(DIR, "words.json")))
FIX = {"mando": "manda", "banco.": "banco:", "responde": "responde:", "mensajero": "mensajero,",
       "segundo": "segundo,", "ojo,": "ojo:", "Claude": "Claude...", "¡Felicidades!": "¡Felicidades:",
       "¡Tú": "tú", "trabajo": "trabajo,", "diferencia.": "diferencia:", "pedir": "pedir...",
       "Filtro": "Filtro.", "porque": "Porque", "entiendes": "entiendes...", "tú.": "tú:"}
for w in WORDS:
    if w[0] in FIX: w[0] = FIX[w[0]]
for w in WORDS:  # context-dependent fixes
    if w[0] == "respuesta" and abs(w[1] - 27.22) < 0.05: w[0] = "respuesta,"
    if w[0] == "mensaje" and abs(w[1] - 40.46) < 0.05: w[0] = "mensaje..."
    if w[0] == "y" and abs(w[1] - 46.46) < 0.05: w[1], w[2] = 46.5, 46.7
    if w[0] == "pega," and abs(w[1] - 46.94) < 0.05: w[1], w[2] = 46.7, 47.0

def strip(s): return "".join(ch for ch in s.upper() if ch.isalnum())
GREEN_K = {"API", "TARJETA", "BANCO", "FONDOS", "APROBADO", "MENSAJERO", "COMISIÓN", "CHATGPT", "CLAUDE",
           "TRABAJO", "PEDIR", "HACER", "DINERO", "SIN", "FILTRO", "INTELIGENCIAS", "ARTIFICIALES",
           "SEGUNDO", "MENSAJERO", "COBRA", "COBRAN", "SABE"}
RED_K = {"GRATIS", "COPIA", "PEGA", "CONTROLÁNDOTE", "COPIAS", "PEGAS"}

def build_chunks():
    ch, cur = [], []
    for i, w in enumerate(WORDS):
        if w[1] >= 50.6: break
        cur.append(w)
        txt = " ".join(x[0] for x in cur)
        nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
        brk = w[0][-1] in ".,:?!" or len(cur) >= 3 or len(txt) >= 15 or (nxt and nxt[1] - w[2] > 0.35)
        if nxt and brk and len(nxt[0]) <= 2 and nxt[0][-1] not in ".,:?!" and len(cur) < 3 and w[0][-1] not in ".,:?!":
            brk = False
        if brk: ch.append(cur); cur = []
    if cur: ch.append(cur)
    out = []
    for j, c in enumerate(ch):
        s = c[0][1]
        e = ch[j + 1][0][1] if j + 1 < len(ch) else 50.6
        e = min(e, c[-1][2] + 0.6)
        out.append((s, e, c))
    return out
CHUNKS = build_chunks()

def wcolor(word, base):
    k = strip(word)
    if k in RED_K: return RED
    if k in GREEN_K: return GREEN
    return base

def draw_words_line(d, cx, y, words, font, base, stroke, sc, now, reveal=False):
    sp = font.getlength(" ") + stroke * 1.3
    ws = [w[0].upper() for w in words]
    widths = [font.getlength(s) for s in ws]
    tot = sum(widths) + sp * (len(ws) - 1)
    x = cx - tot / 2
    for w, s, wd in zip(words, ws, widths):
        a = 255
        if reveal:
            a = int(255 * prog(now, w[1] - 0.05, w[1] + 0.12))
            if a <= 0: x += wd + sp; continue
        c = wcolor(w[0], base)
        d.text((x, y), s, font=font, fill=col(c, a), stroke_width=stroke, stroke_fill=(0, 0, 0, a), anchor="ls")
        x += wd + sp

def draw_subs(img, t):
    if t >= 50.6: return
    for s, e, c in CHUNKS:
        if s - 0.04 <= t < e:
            p = eout(prog(t, s - 0.04, s + 0.12))
            size = int(84 * (0.86 + 0.14 * p))
            f = F("black", size)
            while sum(f.getlength(w[0].upper()) for w in c) + (f.getlength(" ") + 14) * (len(c) - 1) > 960:
                size -= 3; f = F("black", size)
            d = ImageDraw.Draw(img)
            # shadow plate
            draw_words_line(d, W / 2, 300, c, f, WHITE, 11, 1, t)
            return

# ---------------------------------------------------------------- precomputed textures
def radial(w, h, cx, cy, rx, ry):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))

BW, BH = 1300, 2300
def make_bgs():
    g = radial(BW, BH, BW * 0.5, BH * 0.38, 700, 900)
    g2 = radial(BW, BH, BW * 0.2, BH * 0.85, 500, 500)
    dark = np.zeros((BH, BW, 3), np.float32)
    dark[:] = DARK
    dark += g[..., None] * np.array([10, 52, 28], np.float32) + g2[..., None] * np.array([4, 22, 12], np.float32)
    bone = np.zeros((BH, BW, 3), np.float32); bone[:] = BONE
    gb = radial(BW, BH, BW * 0.5, BH * 0.45, 900, 1300)
    bone = bone * (0.93 + 0.07 * gb[..., None])
    # subtle infographic grid on bone
    for x in range(0, BW, 90): bone[:, x:x + 2] -= 7
    for y in range(0, BH, 90): bone[y:y + 2, :] -= 7
    # faint grid on dark too
    for x in range(0, BW, 90): dark[:, x:x + 1] += 5 * g[:, x:x + 1, None][..., 0][..., None] if False else 3
    for y in range(0, BH, 90): dark[y:y + 1, :] += 3
    return np.clip(dark, 0, 255), np.clip(bone, 0, 255)
BG_DARK, BG_BONE = make_bgs()

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.62 * np.clip(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.66)) ** 2, 0, 1) ** 1.3)[..., None]
VIG_B = (1 - 0.28 * np.clip(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.66)) ** 2, 0, 1) ** 1.3)[..., None]

rng = np.random.default_rng(3)
GRAINS = []
for i in range(8):
    n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    n = np.array(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
    GRAINS.append(n[..., None] / 40.0)

# light beam (diagonal) texture
def make_beam():
    ang = math.radians(-24)
    d = (xx - W * 0.62) * math.cos(ang) + (yy) * math.sin(ang)
    b = np.exp(-(d / 170) ** 2) * np.clip(1 - yy / (H * 1.1), 0, 1)
    return b[..., None].astype(np.float32)
BEAM = make_beam()

# bokeh particles (foreground, out of focus)
PART = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 22), rng.uniform(0.2, 1)) for _ in range(26)]

# logo
LOGO_SRC = Image.open(os.path.join(DIR, "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_S = LOGO_SRC.resize((118, 118), Image.LANCZOS)

# ---------------------------------------------------------------- drawing helpers
def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

def tcenter(d, xy, s, font, fill, stroke=0, sfill=None, anchor="mm"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def check(d, cx, cy, s, fill, width):
    d.line([(cx - s * 0.5, cy), (cx - s * 0.15, cy + s * 0.38), (cx + s * 0.55, cy - s * 0.42)], fill=fill, width=width, joint="curve")

def check_partial(d, cx, cy, s, fill, width, u):
    pts = [(cx - s * 0.5, cy), (cx - s * 0.15, cy + s * 0.38), (cx + s * 0.55, cy - s * 0.42)]
    polyline_partial(d, pts, fill, width, u)

def polyline_partial(d, pts, fill, width, u):
    if u <= 0: return []
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(L) * clamp(u); out = [pts[0]]
    for i, l in enumerate(L):
        if tot >= l: out.append(pts[i + 1]); tot -= l
        else:
            f = tot / l; out.append((lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f))); break
    if len(out) > 1: d.line(out, fill=fill, width=width, joint="curve")
    return out

def xmark(d, cx, cy, s, fill, width, u):
    u1, u2 = clamp(u * 2), clamp(u * 2 - 1)
    if u1 > 0: d.line([(cx - s, cy - s), (cx - s + 2 * s * u1, cy - s + 2 * s * u1)], fill=fill, width=width)
    if u2 > 0: d.line([(cx + s, cy - s), (cx + s - 2 * s * u2, cy - s + 2 * s * u2)], fill=fill, width=width)

def terminal(d, cx, cy, s, screen="", scol=GREEN, blink=True, glow=None):
    w, h = 300 * s, 500 * s
    x0, y0 = cx - w / 2, cy - h / 2
    rrect(d, (x0 + 10 * s, y0 + 16 * s, x0 + w + 10 * s, y0 + h + 16 * s), 46 * s, fill=(0, 0, 0, 50))
    rrect(d, (x0, y0, x0 + w, y0 + h), 46 * s, fill=(38, 41, 40, 255))
    rrect(d, (x0 + 8 * s, y0 + 8 * s, x0 + w - 8 * s, y0 + 60 * s), 40 * s, fill=(52, 56, 54, 255))
    sx0, sy0, sx1, sy1 = x0 + 34 * s, y0 + 50 * s, x0 + w - 34 * s, y0 + 220 * s
    rrect(d, (sx0, sy0, sx1, sy1), 16 * s, fill=(12, 22, 16, 255), outline=(70, 80, 75, 255), width=max(1, int(3 * s)))
    if screen:
        f = F("mono", int((92 if len(screen) <= 3 else 30) * s))
        tcenter(d, ((sx0 + sx1) / 2, (sy0 + sy1) / 2), screen, f, col(scol))
        if glow is not None:
            tcenter(glow, ((sx0 + sx1) / 2, (sy0 + sy1) / 2), screen, f, col(scol))
    for r in range(4):
        for c in range(3):
            kx = x0 + 58 * s + c * 70 * s; ky = y0 + 258 * s + r * 52 * s
            fill = (60, 64, 62, 255)
            if r == 3 and c == 2: fill = col(GREEN)
            if r == 3 and c == 0: fill = col(RED)
            rrect(d, (kx, ky, kx + 50 * s, ky + 36 * s), 9 * s, fill=fill)
    rrect(d, (cx - 70 * s, y0 + h - 30 * s, cx + 70 * s, y0 + h - 22 * s), 4 * s, fill=(20, 20, 20, 255))

def card_img(s=1.0):
    w, h = int(420 * s), int(265 * s)
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rrect(d, (20, 20, 20 + w, 20 + h), int(26 * s), fill=(17, 17, 17, 255))
    d.polygon([(20 + w * 0.62, 20), (20 + w * 0.72, 20), (20 + w * 0.44, 20 + h), (20 + w * 0.34, 20 + h)], fill=(31, 163, 91, 70))
    rrect(d, (20, 20 + h * 0.72, 20 + w, 20 + h * 0.78), 0, fill=col(GREEN))
    rrect(d, (20 + 40 * s, 20 + 70 * s, 20 + 100 * s, 20 + 115 * s), 8 * s, fill=(196, 196, 180, 255))
    for i in range(3):
        d.arc((20 + w - 110 * s - i * 16 * s, 20 + 60 * s - i * 8 * s, 20 + w - 60 * s + i * 16 * s, 20 + 120 * s + i * 8 * s), -50, 50, fill=col(GREEN), width=int(5 * s))
    d.text((20 + 40 * s, 20 + 175 * s), "•••• •••• •••• 4821", font=F("monob", int(26 * s)), fill=(200, 200, 200, 255), anchor="ls")
    rrect(d, (20, 20, 20 + w, 20 + h), int(26 * s), outline=(60, 60, 60, 255), width=2)
    return im
CARD = card_img(1.0)

def bank(d, cx, cy, s, light=False, glow_amt=0):
    c = (17, 17, 17, 255)
    w = 360 * s
    d.polygon([(cx - w / 2 - 20 * s, cy - 120 * s), (cx, cy - 230 * s), (cx + w / 2 + 20 * s, cy - 120 * s)], fill=c)
    d.rectangle((cx - w / 2 - 10 * s, cy - 120 * s, cx + w / 2 + 10 * s, cy - 90 * s), fill=c)
    for i in range(5):
        x = cx - w / 2 + 20 * s + i * (w - 40 * s) / 4
        d.rectangle((x - 17 * s, cy - 80 * s, x + 17 * s, cy + 110 * s), fill=c)
    d.rectangle((cx - w / 2 - 20 * s, cy + 115 * s, cx + w / 2 + 20 * s, cy + 140 * s), fill=c)
    d.rectangle((cx - w / 2 - 40 * s, cy + 145 * s, cx + w / 2 + 40 * s, cy + 165 * s), fill=c)
    d.ellipse((cx - 18 * s, cy - 190 * s, cx + 18 * s, cy - 154 * s), fill=col(GREEN))
    tcenter(d, (cx, cy - 275 * s), "TU BANCO", F("mono", int(46 * s)), col(BLACK if not light else WHITE))

def packet(d, cx, cy, s, label, glow=None, check_mark=False, fill=GREEN, alpha=255, tcol=WHITE):
    f = F("mono", int(34 * s))
    tw = f.getlength(label) + (52 * s if check_mark else 0)
    w = max(tw + 150 * s, 200 * s); h = 92 * s
    x0, y0 = cx - w / 2, cy - h / 2
    if glow is not None:
        rrect(glow, (x0 - 6, y0 - 6, x0 + w + 6, y0 + h + 6), 26 * s, fill=col(fill, alpha))
    rrect(d, (x0, y0, x0 + w, y0 + h), 22 * s, fill=col(fill, alpha))
    # envelope icon
    ex, ey = x0 + 26 * s, cy - 22 * s
    d.rectangle((ex, ey, ex + 60 * s, ey + 44 * s), outline=col(tcol, alpha), width=max(2, int(4 * s)))
    d.line([(ex, ey), (ex + 30 * s, ey + 24 * s), (ex + 60 * s, ey)], fill=col(tcol, alpha), width=max(2, int(4 * s)))
    tx = x0 + 104 * s
    d.text((tx, cy + 2 * s), label, font=f, fill=col(tcol, alpha), anchor="lm")
    if check_mark:
        check(d, tx + f.getlength(label) + 32 * s, cy, 34 * s, col(tcol, alpha), max(3, int(7 * s)))
    return w

def coin_face(d, cx, cy, r, glow=None, alpha=255):
    if glow is not None: glow.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill=col(GREEN, alpha))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col((21, 122, 67), alpha))
    d.ellipse((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), fill=col(GREEN, alpha))
    tcenter(d, (cx, cy + r * 0.04), "$", F("black", int(r * 1.15)), col(WHITE, alpha))

def coin_side(d, cx, cy, r, alpha=255):
    d.ellipse((cx - r, cy - r * 0.32 + 9, cx + r, cy + r * 0.32 + 9), fill=col((16, 100, 54), alpha))
    d.rectangle((cx - r, cy, cx + r, cy + 9), fill=col((16, 100, 54), alpha))
    d.ellipse((cx - r, cy - r * 0.32, cx + r, cy + r * 0.32), fill=col(GREEN, alpha), outline=col((21, 122, 67), alpha), width=2)

def coin_pile(d, cx, base_y, n, r=46, glow=None):
    # columns of coins
    cols = [0, -1, 1, -2, 2]
    for i in range(n):
        c = cols[i % 5]; lvl = i // 5
        if abs(c) == 2: lvl = lvl  # same
        x = cx + c * (r * 2 + 6) + (lvl % 2) * 3
        y = base_y - lvl * 11 - (0 if abs(c) < 2 else 0)
    # draw bottom to top, back to front
    items = []
    for i in range(n):
        c = cols[i % 5]; lvl = i // 5
        items.append((lvl, c))
    for lvl, c in sorted(items, key=lambda q: (q[0], abs(q[1]))):
        x = cx + c * (r * 2 + 8) + ((lvl * 7) % 5 - 2)
        coin_side(d, x, base_y - lvl * 12, r)

def silhouette(d, cx, cy, s, alpha=255, fill=(4, 6, 5)):
    c = col(fill, alpha)
    # chair back
    d.rounded_rectangle((cx - 120 * s, cy - 40 * s, cx + 120 * s, cy + 220 * s), 30 * s, fill=col((10, 12, 11), alpha))
    # torso
    d.polygon([(cx - 105 * s, cy + 200 * s), (cx - 90 * s, cy - 70 * s), (cx - 40 * s, cy - 110 * s), (cx + 40 * s, cy - 110 * s),
               (cx + 90 * s, cy - 70 * s), (cx + 105 * s, cy + 200 * s)], fill=c)
    # neck/head
    d.rectangle((cx - 24 * s, cy - 150 * s, cx + 24 * s, cy - 100 * s), fill=c)
    d.ellipse((cx - 68 * s, cy - 285 * s, cx + 68 * s, cy - 130 * s), fill=c)
    # arms reaching to both sides (to keyboards)
    d.line([(cx - 80 * s, cy - 60 * s), (cx - 190 * s, cy + 60 * s), (cx - 300 * s, cy + 70 * s)], fill=c, width=int(52 * s), joint="curve")
    d.line([(cx + 80 * s, cy - 60 * s), (cx + 190 * s, cy + 60 * s), (cx + 300 * s, cy + 70 * s)], fill=c, width=int(52 * s), joint="curve")
    # desk
    d.rectangle((cx - 520 * s, cy + 90 * s, cx + 520 * s, cy + 120 * s), fill=col((24, 27, 25), alpha))
    d.rectangle((cx - 500 * s, cy + 120 * s, cx - 470 * s, cy + 380 * s), fill=col((20, 22, 21), alpha))
    d.rectangle((cx + 470 * s, cy + 120 * s, cx + 500 * s, cy + 380 * s), fill=col((20, 22, 21), alpha))

def screen(d, glow, cx, cy, label, glow_k=1.0, sub="", sub_col=GREEN):
    w, h = 420, 300
    x0, y0 = cx - w / 2, cy - h / 2
    rrect(glow, (x0 - 8, y0 - 8, x0 + w + 8, y0 + h + 8), 22, fill=col(GREEN, 160 * glow_k))
    rrect(d, (x0, y0, x0 + w, y0 + h), 18, fill=(10, 20, 15, 255), outline=col(GREEN), width=5)
    d.rectangle((cx - 16, y0 + h, cx + 16, y0 + h + 60), fill=(30, 33, 31, 255))
    d.rectangle((cx - 80, y0 + h + 56, cx + 80, y0 + h + 70), fill=(30, 33, 31, 255))
    tcenter(d, (cx, cy - (28 if sub else 0)), label, F("black", 70), col(WHITE))
    if sub:
        tcenter(d, (cx, cy + 62), sub, F("mono", 34), col(sub_col))
        tcenter(glow, (cx, cy + 62), sub, F("mono", 34), col(sub_col))

def copy_icon(d, cx, cy, s, label, kind, alpha=255, c=WHITE):
    a = alpha
    if kind == "copy":
        rrect(d, (cx - 40 * s, cy - 50 * s, cx + 20 * s, cy + 20 * s), 10 * s, outline=col(c, a), width=int(8 * s))
        rrect(d, (cx - 15 * s, cy - 25 * s, cx + 45 * s, cy + 45 * s), 10 * s, fill=col(DARK if c != GRAY else (235, 233, 228), a), outline=col(c, a), width=int(8 * s))
    else:
        rrect(d, (cx - 40 * s, cy - 45 * s, cx + 40 * s, cy + 50 * s), 10 * s, outline=col(c, a), width=int(8 * s))
        rrect(d, (cx - 20 * s, cy - 58 * s, cx + 20 * s, cy - 34 * s), 6 * s, fill=col(c, a))
        for i in range(3):
            d.line([(cx - 22 * s, cy - 5 * s + i * 20 * s), (cx + 22 * s, cy - 5 * s + i * 20 * s)], fill=col(c, a), width=int(6 * s))
    tcenter(d, (cx, cy + 92 * s), label, F("mono", int(34 * s)), col(c, a))

def stopwatch(d, glow, cx, cy, val, a=255):
    d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), outline=col(GREEN, a), width=10)
    d.rectangle((cx - 16, cy - 98, cx + 16, cy - 78), fill=col(GREEN, a))
    ang = -math.pi / 2 + 2 * math.pi * (val / 1.0)
    d.line([(cx, cy), (cx + 48 * math.cos(ang), cy + 48 * math.sin(ang))], fill=col(WHITE, a), width=8)
    s = f"{val:.1f} s"
    tcenter(d, (cx + 260, cy), s, F("mono", 120), col(GREEN, a))
    tcenter(glow, (cx + 260, cy), s, F("mono", 120), col(GREEN, a))

# ---------------------------------------------------------------- scenes
# each returns (content RGBA, glow RGBA, cam)
def new_layers():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))

def s1(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    z = 1.0 + 0.12 * (t / 2.2)
    f = F("mono", int(380 * z))
    a = int(255 * eout(prog(t, 0.0, 0.35)))
    tcenter(d, (W / 2, 960), "API", f, col(GREEN, a))
    tcenter(gd, (W / 2, 960), "API", f, col(GREEN, a))
    if int(t * 3) % 2 == 0:
        x = W / 2 + f.getlength("API") / 2 + 30 * z
        d.rectangle((x, 960 + 110 * z, x + 90 * z, 960 + 140 * z), fill=col(GREEN, a))
    f2 = F("monom", 30)
    s = "APPLICATION PROGRAMMING INTERFACE"
    n = int(len(s) * prog(t, 0.4, 1.6))
    d.text((W / 2 - f2.getlength(s) / 2, 1230), s[:n], font=f2, fill=col(GRAY), anchor="ls")
    return c, g, (0, -10 * t, 1.0)

def s2(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 2.2
    terminal(d, 540, 1210, 1.35, screen=("" if t < 3.55 else ("¿?" if int((t - 3.55) * 3) % 2 == 0 else "")),
             scol=GREEN)
    if t < 3.55:
        tcenter(d, (540, 1210 - 1.35 * 115), "ACERQUE", F("mono", 34), col(GREEN))
        tcenter(d, (540, 1210 - 1.35 * 115 + 44), "TARJETA", F("mono", 34), col(GREEN))
    # card path
    u = ease(prog(t, 2.25, 3.5))
    x = lerp(1250, 600, u); y = lerp(380, 700, u)
    rot = lerp(-38, -8, u)
    hover = 8 * math.sin(T * 5) if t > 3.5 else 0
    cim = CARD.rotate(rot, resample=Image.BICUBIC, expand=True)
    c.alpha_composite(cim, (int(x - cim.width / 2), int(y + hover - cim.height / 2)))
    if t > 3.5:
        for i in range(3):
            ph = ((t - 3.5) * 1.2 + i / 3) % 1
            r = 60 + ph * 220
            gd.arc((560 - r, 880 - r * 0.6, 560 + r, 880 + r * 0.6), 200, 340, fill=col(GREEN, 200 * (1 - ph)), width=6)
            d.arc((560 - r, 880 - r * 0.6, 560 + r, 880 + r * 0.6), 200, 340, fill=col(GREEN, 200 * (1 - ph)), width=5)
    if t > 4.6:
        a = int(255 * eout(prog(t, 4.6, 4.9)))
        tcenter(d, (540, 1640), "¿TIENE DINERO?", F("mono", 58), col(BLACK, a))
        tcenter(d, (540, 1712), "LA MÁQUINA NO LO SABE", F("monom", 34), col(GRAY, a))
    return c, g, (8 * math.sin(T * 0.8), -12 * T, 1.0 + 0.012 * T)

TERM3 = (270, 1360); BANK3 = (770, 760)
def s3(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 6.44
    approved = t >= 10.7
    terminal(d, TERM3[0], TERM3[1], 0.85, screen=("APROBADO" if approved else "¿?"), scol=GREEN)
    if approved:
        check(d, TERM3[0], TERM3[1] - 0.85 * 85 + 40, 40, col(GREEN), 8)
    bank(d, BANK3[0], BANK3[1], 1.0)
    p0 = (TERM3[0] + 60, TERM3[1] - 230); p1 = (TERM3[0] + 60, 1000); p2 = (BANK3[0], 1000); p3 = (BANK3[0], BANK3[1] + 270)
    pts = [p0, p1, p2, p3]
    u = ease(prog(t, 6.5, 7.7))
    polyline_partial(d, pts, col(GREEN), 10, u)
    polyline_partial(gd, pts, col(GREEN), 14, u)
    # data dots flowing
    if u >= 1:
        for k in range(6):
            q = ((t * 0.6 + k / 6) % 1)
            pt = point_on(pts, q)
            d.ellipse((pt[0] - 6, pt[1] - 6, pt[0] + 6, pt[1] + 6), fill=col(WHITE, 200))
    # packet trips
    if 7.95 <= t < 10.02:
        q = eout(prog(t, 7.95, 8.8))
        pt = point_on(pts, q)
        packet(d, pt[0], pt[1], 0.95, "¿TIENE FONDOS?", glow=gd)
    elif t >= 10.02:
        q = 1 - eout(prog(t, 10.02, 10.7))
        pt = point_on(pts, q)
        packet(d, pt[0], pt[1], 0.95, "APROBADO", glow=gd, check_mark=True)
    # bank pulse on arrival
    pa = prog(t, 8.8, 9.4)
    if 0 < pa < 1:
        r = 200 + 220 * pa
        d.ellipse((BANK3[0] - r, BANK3[1] - r, BANK3[0] + r, BANK3[1] + r), outline=col(GREEN, 255 * (1 - pa)), width=8)
    return c, g, (6 * math.sin(T * 0.7), -10 * T, 1.0 + 0.01 * T)

def point_on(pts, u):
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(L) * clamp(u)
    for i, l in enumerate(L):
        if tot <= l or i == len(L) - 1:
            f = clamp(tot / l)
            return (lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f))
        tot -= l
    return pts[-1]

def s4(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 11.02
    y = 1060
    # faded endpoints
    mini = Image.new("RGBA", (W, H), (0, 0, 0, 0)); md = ImageDraw.Draw(mini)
    terminal(md, 120, y, 0.45, screen="¿?")
    bank(md, 960, y + 20, 0.45, light=True)
    mini.putalpha(ImageChops.multiply(mini.getchannel("A"), Image.new("L", (W, H), 150)))
    c.alpha_composite(mini)
    d.line([(200, y), (880, y)], fill=col(GREEN, 120), width=6)
    gd.line([(200, y), (880, y)], fill=col(GREEN, 120), width=8)
    x = lerp(200, 540, eout(prog(t, 11.02, 11.7)))
    sc = 1.0 + 0.45 * ease(prog(t, 11.5, 12.3)) + 0.04 * math.sin(T * 6) * prog(t, 12.3, 12.6)
    lab = "¿TIENE FONDOS?" if t < 13.5 else "APROBADO"
    # halo
    hp = 0.6 + 0.4 * math.sin(T * 4)
    for k in range(3):
        r = 260 + k * 70 + 30 * hp
        gd.ellipse((x - r, y - r * 0.55, x + r, y + r * 0.55), outline=col(GREEN, 90 - k * 25), width=10)
    packet(d, x, y, sc, lab, glow=gd, check_mark=(t >= 13.5))
    # label
    a = int(255 * eout(prog(t, 11.3, 11.6)))
    fL = F("black", 78)
    api_on = t >= 15.3
    left = "API" if api_on else "___"
    s_full = left + " = EL MENSAJERO"
    tw = fL.getlength(s_full)
    x0 = W / 2 - tw / 2
    if api_on:
        pp = back(prog(t, 15.3, 15.55))
        fA = F("black", int(78 * (0.6 + 0.4 * pp) * (1 + 0.25 * (1 - prog(t, 15.3, 15.7)))))
        d.text((x0 + fL.getlength("API") / 2, 760), "API", font=fA, fill=col(GREEN), anchor="ms")
        gd.text((x0 + fL.getlength("API") / 2, 760), "API", font=fA, fill=col(GREEN), anchor="ms")
    else:
        d.text((x0, 760), left, font=fL, fill=col(GRAY, a if int(t * 3) % 2 == 0 else a * 0.4), anchor="ls")
    d.text((x0 + fL.getlength(left), 760), " = EL MENSAJERO", font=fL, fill=col(WHITE, a), anchor="ls")
    # stopwatch
    sa = int(255 * eout(prog(t, 13.6, 13.8)))
    if sa > 0:
        v = 0.8 * prog(t, 13.72, 14.46)
        stopwatch(d, gd, 300, 1400, v, sa)
    return c, g, (5 * math.sin(T * 0.9), -8 * T, 1.0 + 0.014 * T)

def s5_phase(t):
    # passes: rate accelerates from 1.4 to 9 per second
    a = 16.2
    if t < a: return 0.0
    x = t - a
    # integral of r(x)=1.4+0.75*x^2  (x up to ~5.4)
    return 1.4 * x + 0.25 * x ** 3

def s5_count(t):
    if t < 16.5: return 0
    if t < 17.75:
        return int(s5_phase(t) + 0.5)  # 1,2,3 with passes
    u = prog(t, 17.75, 20.8)
    v = int(round(3 + (1_000_000 - 3) * (u ** 3.2)))
    return min(v, 1_000_000)

def s5(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 15.96
    y = 900
    terminal(d, 110, y, 0.42, screen="¿?")
    bank(d, 975, y + 30, 0.42)
    d.line([(190, y), (890, y)], fill=col(GREEN), width=6)
    ph = s5_phase(t)
    # packet moving L->R
    if t >= 16.2:
        fr = ph % 1
        x = lerp(210, 870, fr)
        packet(d, x, y, 0.62 if ph < 6 else 0.5, "COMPRA")
    # coins dropped: one per pass at the middle (frac 0.5)
    drops = int(ph - 0.5) + 1 if ph >= 0.5 else 0
    pile_n = min(drops, 45)
    base = 1520
    coin_pile(d, 540, base, max(0, pile_n - 1) if drops > 0 else 0)
    # falling coin(s)
    for k in range(max(0, drops - 3), drops):
        tk = drop_time(k + 0.5)
        if tk is None: continue
        fall = prog(t, tk, tk + 0.35)
        if fall < 1:
            yy_ = lerp(y + 40, base - min(k, 44) // 5 * 12, fall ** 2)
            coin_face(d, 540, yy_, 40)
    tcenter(d, (540, 1650), "COMISIÓN", F("black", 76), col(GREEN))
    # counter
    n = s5_count(t)
    tcenter(d, (540, 520), "COMPRAS", F("mono", 40), col(GRAY))
    s = f"{n:,}"
    big = 1.0 + 0.12 * (1 - prog(t, 20.8, 21.1)) * (t >= 20.8)
    tcenter(d, (540, 640), s, F("mono", int(124 * big)), col(BLACK if n < 1_000_000 else GREEN))
    return c, g, (4 * math.sin(T * 0.8), -9 * T, 1.0 + 0.012 * T)

_dt = {}
def drop_time(target):
    # invert s5_phase for target
    if target in _dt: return _dt[target]
    lo, hi = 16.2, 22.0
    if s5_phase(hi) < target: _dt[target] = None; return None
    for _ in range(40):
        m = (lo + hi) / 2
        if s5_phase(m) < target: lo = m
        else: hi = m
    _dt[target] = hi; return hi

# --- scene 6 + 7 (shared layout)
SL = (250, 860); SR_ = (830, 860); PERSON = (540, 1290)
ARC = None
def arc_pts(direction=1, n=40):
    pts = []
    for i in range(n + 1):
        u = i / n
        x = lerp(SL[0] + 150, SR_[0] - 150, u)
        y = 1040 - 260 * math.sin(math.pi * u) + 120
        pts.append((x, y))
    return pts if direction > 0 else pts[::-1]
ARC_R = arc_pts(1); ARC_L = arc_pts(-1)

def trip_events():
    ev = []  # (start, dur, direction)  +1: L->R
    ev.append((25.1, 1.0, +1))       # copia de ChatGPT -> Claude
    tt, dur, dr = 27.0, 0.7, -1
    while tt < 29.84:
        ev.append((tt, dur, dr)); tt += dur * 1.02; dur = max(0.16, dur * 0.72); dr = -dr
    return ev
TRIPS = trip_events()

def s67(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 21.62
    tf = min(t, 29.84)  # freeze moment for S7
    in7 = t >= 29.84
    work = t >= 31.9
    dots = "." * (1 + int((t - 31.9) * 3) % 3) if work else ""
    gk = 1.0 + (0.6 + 0.4 * math.sin(t * 8)) * (1 if work else 0)
    screen(d, gd, SL[0], SL[1], "ChatGPT", gk, sub=("TRABAJANDO" + dots) if work else "")
    screen(d, gd, SR_[0], SR_[1], "Claude", gk, sub=("TRABAJANDO" + dots) if work else "")
    # person / morph
    m = ease(prog(t, 30.1, 30.9)) if in7 else 0.0
    if m < 1:
        pl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
        silhouette(pd, PERSON[0], PERSON[1], 1.0, alpha=255)
        # rim light
        rim = pl.getchannel("A").filter(ImageFilter.MaxFilter(9))
        rimimg = Image.new("RGBA", (W, H), col(GREEN, 0)); rimimg.putalpha(ImageChops.subtract(rim, pl.getchannel("A")))
        if m > 0:
            pl = pl.resize((W, H))
            sc = 1 - 0.7 * m
            pl = pl.transform((W, H), Image.AFFINE, (1 / sc, 0, PERSON[0] - PERSON[0] / sc, 0, 1 / sc, PERSON[1] - PERSON[1] / sc), Image.BILINEAR)
            rimimg = rimimg.transform((W, H), Image.AFFINE, (1 / sc, 0, PERSON[0] - PERSON[0] / sc, 0, 1 / sc, PERSON[1] - PERSON[1] / sc), Image.BILINEAR)
            a = int(255 * (1 - m))
            pl.putalpha(ImageChops.multiply(pl.getchannel("A"), Image.new("L", (W, H), a)))
            rimimg.putalpha(ImageChops.multiply(rimimg.getchannel("A"), Image.new("L", (W, H), a)))
        g.alpha_composite(rimimg); c.alpha_composite(rimimg); c.alpha_composite(pl)
    if m > 0:
        sc = 0.4 + 1.1 * back(prog(t, 30.3, 31.0))
        packet(d, PERSON[0], PERSON[1] - 60, sc, "TÚ", glow=gd)
    # action phase S6
    if t < 29.84 or in7:
        # request arrow: person -> ChatGPT  (23.16-24.72)
        ua = ease(prog(tf, 23.2, 24.0))
        if ua > 0 and tf < 25.3:
            pts = [(PERSON[0] - 60, PERSON[1] - 200), (SL[0] + 60, SL[1] + 200)]
            polyline_partial(d, pts, col(GREEN), 10, ua); polyline_partial(gd, pts, col(GREEN), 14, ua)
            if ua >= 1: arrow_head(d, pts[0], pts[1], GREEN)
        # arcs (static guides)
        if tf >= 25.0:
            d.line(ARC_R, fill=col(GREEN, 90), width=4)
        for (s, du, dr) in TRIPS:
            if s <= tf < s + du:
                q = ease((tf - s) / du)
                pts = ARC_R if dr > 0 else ARC_L
                pt = point_on(pts, q)
                sc = 0.8 if du > 0.4 else 0.62
                packet(d, pt[0], pt[1], sc, "COPIA" if dr > 0 else "RESPUESTA", glow=gd)
                # trail
                for k in range(1, 6):
                    p2 = point_on(pts, max(0, q - k * 0.03))
                    d.ellipse((p2[0] - 9, p2[1] - 9, p2[0] + 9, p2[1] + 9), fill=col(GREEN, 180 - k * 30))
        # copy / paste icons with jumps
        def jump(times, tnow):
            j = 0
            for s in times:
                if 0 <= tnow - s < 0.35: j = max(j, math.sin(math.pi * (tnow - s) / 0.35))
            return j
        copy_t = [25.16] + [s for (s, du, dr) in TRIPS[1:] if dr > 0] + [s for (s, du, dr) in TRIPS[1:] if dr < 0]
        paste_t = [25.88] + [s + du for (s, du, dr) in TRIPS[1:]]
        ca = eout(prog(tf, 25.1, 25.35)); pa_ = eout(prog(tf, 25.85, 26.1))
        if ca > 0:
            copy_icon(d, 300, 1180 - 60 * jump(copy_t, tf), 0.9 * back(prog(tf, 25.1, 25.4)), "COPIAR", "copy", int(255 * ca))
        if pa_ > 0:
            copy_icon(d, 780, 1180 - 60 * jump(paste_t, tf), 0.9 * back(prog(tf, 25.85, 26.15)), "PEGAR", "paste", int(255 * pa_))
    if in7:
        # big text
        if t >= 30.54:
            p = back(prog(t, 30.54, 30.8))
            f = F("black", int(150 * (0.5 + 0.5 * p) * (1 + 0.3 * (1 - prog(t, 30.54, 30.9)))))
            s1_, s2_ = "TÚ = ", "LA API"
            tw = f.getlength(s1_ + s2_); x0 = W / 2 - tw / 2
            d.text((x0, 1700), s1_, font=f, fill=col(WHITE), anchor="ls", stroke_width=4, stroke_fill=(0, 0, 0, 255))
            d.text((x0 + f.getlength(s1_), 1700), s2_, font=f, fill=col(GREEN), anchor="ls", stroke_width=4, stroke_fill=(0, 0, 0, 255))
            gd.text((x0 + f.getlength(s1_), 1700), s2_, font=f, fill=col(GREEN), anchor="ls")
    # camera: moving in S6, frozen at 29.84 with shake decay
    if not in7:
        cam = (6 * math.sin(T * 0.9), -10 * T, 1.0 + 0.012 * T)
    else:
        T0 = 29.84 - 21.62
        k = math.exp(-(t - 29.84) * 6)
        sh = 22 * k * math.sin((t - 29.84) * 70)
        k2 = math.exp(-max(0, t - 30.54) * 6) * (t >= 30.54)
        sh += 16 * k2 * math.sin((t - 30.54) * 80)
        T2 = t - 30.9
        drift = max(0, T2) * 6
        cam = (6 * math.sin(T0 * 0.9) + sh, -10 * T0 + sh * 0.5 - drift, 1.0 + 0.012 * T0 + 0.004 * max(0, T2))
    return c, g, cam

def arrow_head(d, a, b, colr, s=34):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    p1 = (b[0] - s * math.cos(ang - 0.5), b[1] - s * math.sin(ang - 0.5))
    p2 = (b[0] - s * math.cos(ang + 0.5), b[1] - s * math.sin(ang + 0.5))
    d.polygon([b, p1, p2], fill=col(colr))

def s8(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 36.88
    # right half red tint
    d.rectangle((540, 0, W, H), fill=(40, 8, 8, 120))
    d.rectangle((0, 0, 540, H), fill=(4, 30, 16, 90))
    d.line([(540, 380), (540, 1800)], fill=col(WHITE, 90), width=4)
    tcenter(d, (270, 560), "API REAL", F("black", 74), col(GREEN)); tcenter(gd, (270, 560), "API REAL", F("black", 74), col(GREEN))
    tcenter(d, (810, 560), "TÚ", F("black", 90), col(WHITE))
    # left: pile grows
    n = int(2 + 26 * ease(prog(t, 37.0, 42.8)))
    coin_pile_narrow(d, 270, 1500, n)
    # coin falling repeatedly
    ph = (t * 2.2) % 1
    coin_face(d, 270, lerp(700, 1450 - (n // 2) * 12, ph ** 2), 38, glow=gd)
    tcenter(d, (270, 1640), "COBRA POR", F("mono", 36), col(GRAY)); tcenter(d, (270, 1688), "CADA MENSAJE", F("mono", 36), col(GRAY))
    # right: $0.00 neon red
    fl = 0.85 + 0.15 * math.sin(t * 23) * math.sin(t * 7)
    tcenter(d, (810, 1060), "$0.00", F("mono", 118), col(RED, 255 * fl))
    tcenter(gd, (810, 1060), "$0.00", F("mono", 118), col(RED, 255))
    tcenter(d, (810, 1160), "POR MENSAJE", F("mono", 34), col(GRAY))
    # stamp
    if t >= 42.3:
        p = prog(t, 42.3, 42.45)
        sc = lerp(2.6, 1.0, eout(p))
        st = stamp_img("GRATIS", sc)
        c.alpha_composite(st, (int(800 - st.width / 2), int(1400 - st.height / 2)))
        g.alpha_composite(st, (int(800 - st.width / 2), int(1400 - st.height / 2)))
    cam = (4 * math.sin(T * 0.8), -8 * T, 1.0 + 0.01 * T)
    if t >= 42.3:
        k = math.exp(-(t - 42.3) * 7); cam = (cam[0] + 18 * k * math.sin((t - 42.3) * 75), cam[1], cam[2])
    return c, g, cam

def coin_pile_narrow(d, cx, base_y, n, r=50):
    for i in range(n):
        side = i % 2; lvl = i // 2
        x = cx + (-1 if side == 0 else 1) * (r + 4) + ((lvl * 5) % 7 - 3)
        coin_side(d, x, base_y - lvl * 13, r)

_st = {}
def stamp_img(txt, sc):
    key = (txt, round(sc, 2))
    if key in _st: return _st[key]
    f = F("black", 96)
    w = int(f.getlength(txt) + 70); h = 160
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 10 + w, 10 + h), 22, outline=col(RED), width=14)
    d.text((10 + w / 2, 10 + h / 2 + 4), txt, font=f, fill=col(RED), anchor="mm")
    # rough texture
    a = np.array(im); m = np.random.default_rng(5).random(a.shape[:2]) < 0.12
    a[..., 3][m] = (a[..., 3][m] * 0.3).astype(np.uint8)
    im = Image.fromarray(a).rotate(-12, resample=Image.BICUBIC, expand=True)
    im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    _st[key] = im
    return im

def s9(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 43.12
    a = int(255 * eout(prog(t, 43.15, 43.5)))
    tcenter(d, (540, 520), "¿QUIÉN GANA DINERO", F("black", 70), col(BLACK, a))
    tcenter(d, (540, 600), "CON LA IA?", F("black", 70), col(GREEN, a))
    # left card
    la = eout(prog(t, 45.9, 46.3))
    if la > 0:
        oy = 60 * (1 - la)
        rrect(d, (50, 700 + oy, 520, 1640 + oy), 30, fill=col((235, 233, 228), 255 * la), outline=col(GRAY, 255 * la), width=4)
        copy_icon(d, 285, 900 + oy, 1.3, "", "copy", int(255 * la), c=GRAY)
        f = F("black", 62)
        tcenter(d, (285, 1130 + oy), "COPIA", f, col(GRAY, 255 * la)); tcenter(d, (285, 1205 + oy), "Y PEGA", f, col(GRAY, 255 * la))
        # flat line
        d.line([(110, 1450 + oy), (200, 1440 + oy), (300, 1455 + oy), (460, 1450 + oy)], fill=col(GRAY, 200 * la), width=8)
        xu = prog(t, 46.9, 47.25)
        if xu > 0:
            xmark(d, 285, 1170, 150, col(RED, 235), 22, xu); xmark(gd, 285, 1170, 150, col(RED), 26, xu)
    ra = eout(prog(t, 47.6, 48.0))
    if ra > 0:
        oy = 60 * (1 - ra)
        rrect(d, (560, 700 + oy, 1030, 1640 + oy), 30, fill=col((232, 245, 237), 255 * ra), outline=col(GREEN, 255 * ra), width=6)
        f = F("black", 56); fs = F("black", 44)
        tcenter(d, (795, 800 + oy), "SABE", f, col(GREEN, 255 * ra))
        tcenter(d, (795, 865 + oy), "QUÉ PEDIR", f, col(GREEN, 255 * ra))
        pa = eout(prog(t, 48.5, 48.8))
        tcenter(d, (795, 945 + oy), "+", F("black", 70), col(BLACK, 255 * pa))
        tcenter(d, (795, 1020 + oy), "QUÉ HACER", fs, col(GREEN, 255 * pa))
        tcenter(d, (795, 1072 + oy), "CON LA", fs, col(GREEN, 255 * pa))
        tcenter(d, (795, 1124 + oy), "RESPUESTA", fs, col(GREEN, 255 * pa))
        # growth arrow
        gu = ease(prog(t, 48.3, 50.4))
        pts = [(600, 1560), (680, 1500), (740, 1525), (820, 1410), (880, 1430), (990, 1240)]
        out = polyline_partial(d, pts, col(GREEN), 14, gu)
        polyline_partial(gd, pts, col(GREEN), 16, gu * 0.999)
        if gu >= 0.999: arrow_head(d, pts[-2], pts[-1], GREEN, 48)
        cu = prog(t, 49.9, 50.25)
        if cu > 0:
            d.ellipse((960 - 52, 720 - 52 + oy, 960 + 52, 720 + 52 + oy), fill=col(GREEN))
            check_partial(d, 960, 722 + oy, 58, col(WHITE), 14, cu)
    return c, g, (4 * math.sin(T * 0.7), -8 * T, 1.0 + 0.01 * T)

CLOSE_WORDS = [w for w in WORDS if w[1] >= 50.6]
def s10(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 50.72
    la = eout(prog(t, 50.75, 51.2))
    lg = LOGO_SRC.resize((300, 300), Image.LANCZOS)
    if la > 0:
        # soft green halo behind logo
        gd.ellipse((540 - 170, 700 - 170, 540 + 170, 700 + 170), fill=col(GREEN, 120 * la))
        l2 = lg.copy(); l2.putalpha(ImageChops.multiply(l2.getchannel("A"), Image.new("L", l2.size, int(255 * la))))
        c.alpha_composite(l2, (540 - 150, 700 - 150))
    cw = CLOSE_WORDS
    rows = [(cw[0:2], 66, 1000), (cw[2:5], 84, 1090), (cw[5:8], 66, 1230), (cw[8:11], 66, 1310),
            (cw[11:12], 80, 1440), (cw[12:15], 80, 1530)]
    for ws_, sz, yy_ in rows:
        f = F("black", sz)
        while sum(f.getlength(w[0].upper()) for w in ws_) + (f.getlength(" ") + 8) * (len(ws_) - 1) > 980:
            sz -= 3; f = F("black", sz)
        draw_words_line(d, W / 2, yy_, ws_, f, WHITE, 6, 1, t, reveal=True)
    return c, g, (3 * math.sin(T * 0.7), -6 * T, 1.0 + 0.008 * T)

SCENES = [s1, s2, s3, s4, s5, s67, s67, s8, s9, s10]

# ---------------------------------------------------------------- compositing
def cam_tf(img, cam):
    dx, dy, z = cam
    z = z * 1.02  # overscan
    # map output (x,y) -> input
    a = 1 / z; cx, cy = W / 2, H / 2
    return img.transform((W, H), Image.AFFINE, (a, 0, cx - a * (cx + dx), 0, a, cy - a * (cy + dy)), Image.BICUBIC)

def render_scene(i, t):
    a, b, kind = SC[i]
    cl, gl, cam = SCENES[i](t)
    bg = BG_DARK if kind == "dark" else BG_BONE
    dx, dy, z = cam
    ox = int((BW - W) / 2 - dx * 0.35 + 30 * math.sin(t * 0.21)); oy = int((BH - H) / 2 - dy * 0.35)
    base = bg[oy:oy + H, ox:ox + W].copy()
    cl = cam_tf(cl, cam); gl = cam_tf(gl, cam)
    ca = np.asarray(cl, np.float32)
    al = ca[..., 3:4] / 255.0
    out = base * (1 - al) + ca[..., :3] * al
    # glow
    gs = gl.resize((W // 6, H // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR)
    ga = np.asarray(gs, np.float32)
    gstr = 0.95 if kind == "dark" else 0.35
    out += ga[..., :3] * (ga[..., 3:4] / 255.0) * gstr
    if kind == "dark":
        beam = BEAM * (0.6 + 0.4 * math.sin(t * 0.9))
        out += beam * np.array([18, 60, 34], np.float32)
    # light leaks (moving green blobs)
    lx = W * (0.5 + 0.55 * math.sin(t * 0.37 + i)); ly = H * (0.3 + 0.35 * math.cos(t * 0.29 + i * 2))
    leak = LEAK_CACHE(lx, ly)
    out += leak * (np.array([20, 90, 45], np.float32) if kind == "dark" else np.array([-6, 10, -4], np.float32))
    # foreground bokeh (parallax x1.6)
    out = out * (VIG if kind == "dark" else VIG_B)
    return out, kind, dx, dy

_leak_small = None
def LEAK_CACHE(lx, ly):
    sw, sh = W // 8, H // 8
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    s = np.exp(-(((x - lx / 8) / 55) ** 2 + ((y - ly / 8) / 75) ** 2))
    im = Image.fromarray((s * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32)[..., None] / 255.0

BOKEH = None
def bokeh_layer(t, dx, dy, kind):
    im = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for (x, y, r, k) in PART:
        px = ((x + dx * 1.6 * k + t * 12 * k) % W) / 2; py = ((y + dy * 1.6 * k - t * 20 * k) % H) / 2
        a = int(70 * k) if kind == "dark" else int(30 * k)
        cc = GREEN if kind == "dark" else (255, 255, 255)
        d.ellipse((px - r, py - r, px + r, py + r), fill=col(cc, a))
    im = im.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32)

def frame(fi):
    t = fi / FPS
    i = scene_at(t)
    out, kind, dx, dy = render_scene(i, t)
    # wipe transitions
    for wt in WIPES:
        if wt <= t < wt + 0.28 and i > 0:
            u = ease((t - wt) / 0.28)
            pout, pkind, _, _ = render_scene(i - 1, min(t, SC[i - 1][1] - 0.001))
            # diagonal edge: reveal new scene from left
            edge = (xx + (H - yy) * 0.35) / (W + H * 0.35)
            m = (edge < u * 1.15 - 0.05)[..., None]
            out = np.where(m, out, pout)
            band = np.exp(-(((edge - (u * 1.15 - 0.05)) / 0.012) ** 2))[..., None]
            out += band * np.array([80, 255, 150], np.float32)
    bk = bokeh_layer(t, dx, dy, kind)
    out += bk[..., :3] * (bk[..., 3:4] / 255.0)
    # flashes
    fl = 0.0
    for wt in WIPES:
        if 0 <= t - wt < 0.25: fl = max(fl, 0.55 * (1 - (t - wt) / 0.25))
    for ft, k in ((29.84, 0.9), (30.54, 0.5), (42.3, 0.45), (15.3, 0.35), (20.8, 0.3)):
        if 0 <= t - ft < 0.22: fl = max(fl, k * (1 - (t - ft) / 0.22))
    if fl > 0: out = out * (1 - fl) + 255 * fl
    # freeze look (S7 start): desaturate briefly
    if 29.84 <= t < 30.5:
        k = 1 - prog(t, 29.84, 30.5)
        lum = out.mean(axis=2, keepdims=True)
        out = out * (1 - 0.7 * k) + lum * 0.7 * k
    # grain
    gr = GRAINS[fi % len(GRAINS)]
    out += gr * (11 if kind == "dark" else 7)
    out = np.clip(out, 0, 255).astype(np.uint8)
    img = Image.fromarray(out).convert("RGBA")
    # HUD
    d = ImageDraw.Draw(img)
    pw = W * clamp(t / MAIN)
    d.rectangle((0, 0, W, 12), fill=(0, 0, 0, 90))
    d.rectangle((0, 0, pw, 12), fill=col(GREEN))
    draw_subs(img, t)
    # logo bottom-left (soft halo on dark)
    if kind == "dark":
        d.ellipse((40, H - 200, 40 + 138, H - 62), fill=(60, 70, 64, 255))
    img.alpha_composite(LOGO_S, (50, H - 190))
    return np.asarray(img.convert("RGB"))

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for tt in sys.argv[2:]:
            Image.fromarray(frame(int(round(float(tt) * FPS)))).save(os.path.join(DIR, "stills", f"s_{float(tt):05.2f}.png"))
    else:
        a, b, outp = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
