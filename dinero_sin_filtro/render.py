# Dinero Sin Filtro - "Interés compuesto" (2D, Pillow + numpy + ffmpeg)
import json, math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
DUR = 57.5478
N = round(DUR * FPS)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUTDIR", "/tmp/claude-0/s/412239458648/scratchpad/w")

BLACK = (17, 17, 17); GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48)
DARK = (14, 15, 14); BONE = (247, 245, 240); WHITE = (255, 255, 255)

FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FXB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FBD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
_fc = {}
def F(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a))
def money(v): return "$" + f"{int(round(v)):,}"

# ---------------- timeline ----------------
SCENES = [  # start, id, light?
    (0.00, "personas", False), (6.80, "pregunta", False), (9.80, "diferencia", False),
    (14.62, "titulo", True), (17.35, "bola", True), (23.62, "grafico", False),
    (38.05, "barras", False), (42.42, "secreto", True), (47.36, "ayer", False),
    (52.00, "cierre", False)]
CUTS = [s[0] for s in SCENES[1:]]
CUTS_SOFT = []  # grafico continues; no soft cut
FREEZES = [(13.22, "green"), (22.92, "green"), (31.86, "green"), (40.60, "green"), (51.42, "green")]

def scene_at(t):
    k = 0
    for i, s in enumerate(SCENES):
        if t >= s[0]: k = i
    return k

# ---------------- words / subtitles ----------------
words = json.load(open(os.path.join(HERE, "words.json")))
fix = {0: "Dos", 7: "Una"}
ws = []
i = 0
while i < len(words):
    s, e, w = words[i]
    if i in fix: w = fix[i] + ("" if not w.endswith(".") else "")
    if w == "tendría": w = "tendrías"
    if w == "dólares." and i < 30: w = "dólares..."
    if w == "7" and i + 1 < len(words) and words[i + 1][2] == "%":
        w = "7%"; e = words[i + 1][1]; i += 1
    if w == "entiendes,": w = "entiendes..."
    ws.append([s, e, w]); i += 1

GREEN_W = {"100", "20", "20,", "35.", "35,", "65?", "65", "250", "interés", "compuesto.", "bola", "nieve.",
           "380", "120", "15", "triple", "tiempo", "crecer.", "hoy.", "Dinero", "Sin", "Filtro.", "7%"}
RED_W = {"controlándote"}
def wcolor(idx, light):
    w = ws[idx][2]
    base = BLACK if light else WHITE
    prev = ws[idx - 1][2] if idx > 0 else ""
    if w in RED_W: return RED
    if w in GREEN_W: return GREEN
    if w.startswith("mil") and prev in ("250", "380", "120"): return GREEN
    if w.startswith("años") and prev == "15": return GREEN
    if w in ("veces",): return GREEN
    return base

chunks = []
cur = []
for idx, (s, e, w) in enumerate(ws):
    cur.append(idx)
    txt = " ".join(ws[j][2] for j in cur)
    if w[-1] in ".,?" or len(cur) >= 3 or len(txt) > 17:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
CH = []
for ci, c in enumerate(chunks):
    st = ws[c[0]][0] - 0.05
    en = ws[c[-1]][1] + 0.5
    if ci + 1 < len(chunks): en = min(en, ws[chunks[ci + 1][0]][0] - 0.05)
    CH.append((st, en, c))

_subcache = {}
def sub_image(ci, light):
    key = (ci, light)
    if key in _subcache: return _subcache[key]
    c = CH[ci][2]
    f = F(FB, 84)
    toks = [(ws[j][2].upper(), wcolor(j, light)) for j in c]
    sp = 22
    widths = [f.getbbox(t)[2] for t, _ in toks]
    lines = [[]]; lw = 0
    for (t, col), wd in zip(toks, widths):
        if lines[-1] and lw + sp + wd > 960: lines.append([]); lw = 0
        lines[-1].append((t, col, wd)); lw += wd + (sp if lw else 0)
    lh = 100
    img = Image.new("RGBA", (1080, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    stroke = (0, 0, 0) if not light else BONE
    for li, ln in enumerate(lines):
        tw = sum(x[2] for x in ln) + sp * (len(ln) - 1)
        x = (1080 - tw) / 2; y = 20 + li * lh
        for t, col, wd in ln:
            d.text((x, y), t, font=f, fill=col, stroke_width=9, stroke_fill=stroke)
            x += wd + sp
    if not light:
        sh = img.copy().filter(ImageFilter.GaussianBlur(10))
        a = np.array(sh); a[..., :3] = 0; a[..., 3] = (a[..., 3] * 0.6).astype(np.uint8)
        base = Image.fromarray(a); base.alpha_composite(img); img = base
    _subcache[key] = img
    return img

# ---------------- precomputed layers ----------------
def radial(w, h, cx, cy, r, col, amax):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * amax
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr)

def make_bg(light):
    bw, bh = 1240, 2120
    base = Image.new("RGBA", (bw, bh), BONE if light else DARK)
    if not light:
        base.alpha_composite(radial(bw, bh, bw * 0.5, bh * 0.42, 1100, GREEN, 0.15))
    else:
        base.alpha_composite(radial(bw, bh, bw * 0.5, bh * 0.4, 1200, (255, 255, 255), 0.7))
    d = ImageDraw.Draw(base)
    gc = (255, 255, 255, 10) if not light else (0, 0, 0, 7)
    for x in range(0, bw, 90): d.line([(x, 0), (x, bh)], fill=gc, width=1)
    for y in range(0, bh, 90): d.line([(0, y), (bw, y)], fill=gc, width=1)
    rng = np.random.default_rng(3 if light else 4)
    for _ in range(140):
        x, y, r = rng.uniform(0, bw), rng.uniform(0, bh), rng.uniform(1, 3)
        a = int(rng.uniform(20, 70))
        c = (GREEN + (a,)) if not light else ((0, 0, 0, a // 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return base

BG = {False: make_bg(False), True: make_bg(True)}

def make_beam():
    b = Image.new("L", (1500, 1920), 0); d = ImageDraw.Draw(b)
    d.polygon([(380, -50), (620, -50), (1300, 1920), (500, 1920)], fill=70)
    b = b.filter(ImageFilter.GaussianBlur(70))
    arr = np.zeros((1920, 1500, 4), np.uint8); arr[..., 0] = 190; arr[..., 1] = 255; arr[..., 2] = 210
    arr[..., 3] = np.array(b)
    return Image.fromarray(arr)
BEAM = make_beam()
LEAK = radial(1300, 1300, 650, 650, 650, (60, 230, 120), 0.16)

def make_bokeh():
    out = []
    rng = np.random.default_rng(7)
    for i in range(14):
        r = int(rng.uniform(18, 60))
        s = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
        col = GREEN if i % 3 else (220, 255, 230)
        d.ellipse([r, r, 3 * r, 3 * r], fill=col + (int(rng.uniform(30, 70)),))
        s = s.filter(ImageFilter.GaussianBlur(r * 0.35))
        out.append((s, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(-25, 25), rng.uniform(-60, -20)))
    return out
BOKEH = make_bokeh()

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2
VIG_D = np.clip(1 - 0.62 * rr, 0.25, 1)[..., None].astype(np.float32)
VIG_L = np.clip(1 - 0.2 * rr, 0.6, 1)[..., None].astype(np.float32)
del yy, xx, rr
_rng = np.random.default_rng(11)
GRAIN = [(_rng.normal(0, 4.5, (H // 2, W // 2, 1))).astype(np.float32) for _ in range(6)]

LOGO = Image.open(os.path.join(HERE, "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_S = LOGO.resize((120, 120), Image.LANCZOS)

# ---------------- drawing helpers ----------------
def text_c(d, xy, s, font, fill, anchor="mm", **kw):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, **kw)

def glow_text(img, xy, s, font, fill, glow=None, rad=18, anchor="mm", alpha=1.0, strength=1.0):
    bb = font.getbbox(s, anchor=anchor)
    pad = rad * 3
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    lay = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((pad - bb[0], pad - bb[1]), s, font=font, fill=fill + (255,), anchor=anchor)
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    if glow is not None:
        g = Image.new("RGBA", lay.size, glow + (0,)); g.putalpha(lay.getchannel("A"))
        g = g.filter(ImageFilter.GaussianBlur(rad))
        ga = np.array(g); ga[..., 3] = np.clip(ga[..., 3].astype(np.float32) * 0.85 * strength, 0, 255).astype(np.uint8)
        out.alpha_composite(Image.fromarray(ga))
    out.alpha_composite(lay)
    if alpha < 1:
        a = np.array(out); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); out = Image.fromarray(a)
    img.alpha_composite(out, (int(xy[0] + bb[0] - pad), int(xy[1] + bb[1] - pad)))

def paste_scaled(img, lay, cx, cy, sc=1.0, alpha=1.0, rot=0.0):
    if sc <= 0.01 or alpha <= 0.01: return
    if sc != 1.0: lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BICUBIC)
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = np.array(lay); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); lay = Image.fromarray(a)
    x, y = int(cx - lay.width / 2), int(cy - lay.height / 2)
    sx, sy = max(0, -x), max(0, -y)
    if sx >= lay.width or sy >= lay.height: return
    img.alpha_composite(lay, (max(0, x), max(0, y)), (sx, sy))

_stampc = {}
def stamp_img(s, col, size=92):
    k = (s, col, size)
    if k in _stampc: return _stampc[k]
    f = F(FB, size)
    bb = f.getbbox(s)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + 90, th + 70
    lay = Image.new("RGBA", (pw + 120, ph + 120), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([60, 60, 60 + pw, 60 + ph], radius=18, outline=col + (255,), width=12)
    d.text((60 + pw / 2, 60 + ph / 2), s, font=f, fill=col + (255,), anchor="mm")
    # worn texture
    rng = np.random.default_rng(len(s))
    a = np.array(lay); m = rng.random(a.shape[:2]) < 0.10; a[..., 3][m] = (a[..., 3][m] * 0.3).astype(np.uint8)
    lay = Image.fromarray(a)
    g = Image.new("RGBA", lay.size, col + (0,)); g.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(10)))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(lay)
    _stampc[k] = out
    return out

def draw_stamp(img, t, t0, s, col, cx, cy, size=92, rot=-8):
    if t < t0: return
    p = prog(t, t0, t0 + 0.18)
    sc = 1.9 - 0.9 * ease(p)
    paste_scaled(img, stamp_img(s, col, size), cx, cy, sc, alpha=clamp(p * 1.5), rot=rot)

def chip(img, cx, cy, s, t, t0, fg=WHITE, bg=GREEN, size=46, font=FB):
    if t < t0: return
    p = ease(prog(t, t0, t0 + 0.3))
    f = F(font, size); bb = f.getbbox(s)
    w, h = bb[2] - bb[0] + 60, size + 34
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg + (255,))
    d.text((w / 2, h / 2), s, font=f, fill=fg, anchor="mm")
    paste_scaled(img, lay, cx, cy + (1 - p) * 40, 0.8 + 0.2 * back(prog(t, t0, t0 + 0.3)), alpha=p)

def person(img, cx, cy, col, sc, alpha=1.0, glow=True):
    lay = Image.new("RGBA", (460, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([150, 40, 310, 200], fill=col + (255,))
    d.rounded_rectangle([70, 240, 390, 640], radius=150, fill=col + (255,))
    if glow:
        g = Image.new("RGBA", lay.size, GREEN + (0,)); g.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(22)))
        o = Image.new("RGBA", lay.size, (0, 0, 0, 0)); o.alpha_composite(g); o.alpha_composite(lay); lay = o
    paste_scaled(img, lay, cx, cy, sc, alpha)

def fv(age, start):
    if age <= start: return 0.0
    r = 0.07 / 12; m = (age - start) * 12
    return 100 * ((1 + r) ** m - 1) / r
FVA65, FVB65 = fv(65, 20), fv(65, 35)
def val_a(age): return 380000 * fv(age, 20) / FVA65
def val_b(age): return 120000 * fv(age, 35) / FVB65

# ---------------- scenes (mid layer) ----------------
def sc_personas(img, t):
    d = ImageDraw.Draw(img)
    pa = ease(prog(t, 0.0, 0.6)); pb = ease(prog(t, 0.25, 0.85))
    person(img, 300, 1080 + (1 - pa) * 80, (235, 240, 236), 0.95, pa)
    person(img, 780, 1080 + (1 - pb) * 80, (150, 152, 150), 0.95, pb, glow=False)
    if t > 0.3:
        a = int(255 * ease(prog(t, 0.3, 0.8)))
        text_c(d, (300, 700), "PERSONA A", F(FB, 52), (255, 255, 255, a))
        text_c(d, (780, 700), "PERSONA B", F(FB, 52), (180, 180, 180, a))
    if t > 1.34:
        p = prog(t, 1.34, 2.3)
        v = int(100 * ease(p))
        for x in (300, 780):
            glow_text(img, (x, 1460), f"${v}/MES", F(FM, 64), WHITE, GREEN, 14, alpha=ease(prog(t, 1.34, 1.6)))
    chip(img, 300, 1580, "EMPIEZA A LOS 20", t, 3.92, WHITE, GREEN, 40)
    chip(img, 780, 1580, "EMPIEZA A LOS 35", t, 5.80, WHITE, (70, 72, 70), 40)

def sc_pregunta(img, t):
    d = ImageDraw.Draw(img)
    y = 1200; x0, x1 = 140, 940
    p = easeio(prog(t, 6.8, 7.8))
    d.line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=GRAY + (255,), width=8)
    for age, col, lab, tt in ((20, GREEN, "A", 6.9), (35, (160, 160, 160), "B", 7.2), (65, WHITE, "", 8.4)):
        x = x0 + (age - 20) / 45 * (x1 - x0)
        if t > tt:
            q = back(prog(t, tt, tt + 0.3))
            r = 22 * q
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
            text_c(d, (x, y + 80), str(age), F(FM, 56), col)
            if lab: text_c(d, (x, y - 80), lab, F(FB, 50), col)
    if t > 8.4:
        s = 1 + 0.04 * math.sin((t - 8.4) * 8)
        glow_text(img, (540, 860), "65?", F(FM, int(230 * s * back(prog(t, 8.4, 8.75)) + 1)), WHITE, GREEN, 26)
    glow_text(img, (540, 1480), "¿CUÁNTA DIFERENCIA?", F(FB, 70), WHITE, GREEN, 12, alpha=ease(prog(t, 6.9, 7.4)))

def sc_diferencia(img, t):
    d = ImageDraw.Draw(img)
    if t < 11.85:
        a = ease(prog(t, 9.86, 10.3))
        glow_text(img, (540, 900), "NO SON", F(FB, 110), WHITE, None, alpha=a)
        glow_text(img, (540, 1030), "UNOS CUANTOS", F(FB, 110), WHITE, None, alpha=ease(prog(t, 10.4, 10.7)))
        glow_text(img, (540, 1160), "DÓLARES...", F(FB, 110), GRAY, None, alpha=ease(prog(t, 10.95, 11.3)))
    else:
        p = prog(t, 11.9, 13.2)
        v = 250000 * (1 - (1 - p) ** 2.4)
        if t >= 13.2: v = 250000
        glow_text(img, (540, 820), "SON MÁS DE", F(FB, 80), WHITE, None, alpha=ease(prog(t, 11.88, 12.2)))
        glow_text(img, (540, 1030), money(v), F(FM, 150), (70, 222, 135), GREEN, 26, strength=1.2)
        draw_stamp(img, t, 13.22, "DE DIFERENCIA", GREEN, 540, 1300, 78, -6)

def sc_titulo(img, t):
    d = ImageDraw.Draw(img)
    p1 = ease(prog(t, 15.4, 15.8)); p2 = ease(prog(t, 16.3, 16.7))
    text_c(d, (540, 800), "ESTO SE LLAMA", F(FBD, 54), GRAY + (int(255 * ease(prog(t, 14.75, 15.1))),))
    if p1 > 0: paste_txt(img, "INTERÉS", F(FB, 150), BLACK, 540, 980 + (1 - p1) * 60, p1)
    if p2 > 0: paste_txt(img, "COMPUESTO", F(FB, 150), GREEN, 540, 1140 + (1 - p2) * 60, p2)
    u = easeio(prog(t, 16.6, 17.2))
    if u > 0: d.rectangle([140, 1250, 140 + 800 * u, 1266], fill=BLACK + (255,))

def paste_txt(img, s, f, col, cx, cy, a):
    glow_text(img, (cx, cy), s, f, col, None, alpha=a)

def sc_bola(img, t):
    d = ImageDraw.Draw(img)
    if t < 22.0:
        # compound bars
        base_y = 1560; x0 = 130; n = 12; bw = 56; gap = 12
        text_c(d, (540, 640), "TU DINERO GANA INTERESES", F(FB, 50), BLACK)
        for i in range(n):
            ti = 17.5 + i * 0.32
            if t < ti: break
            p = ease(prog(t, ti, ti + 0.35))
            tot = 1.0 * (1.25 ** i)
            principal = 1.0
            first_int = 0.25 * i if i else 0
            hpx = 50
            x = x0 + i * (bw + gap)
            hp = principal * hpx * p; hi = first_int * hpx * p; hc = max(0, (tot - principal - first_int)) * hpx * p
            if hp > 1: d.rectangle([x, base_y - hp, x + bw, base_y], fill=BLACK + (255,))
            if hi > 3: d.rectangle([x, base_y - hp - hi, x + bw, base_y - hp - 2], fill=GREEN + (255,))
            if hc > 5: d.rectangle([x, base_y - hp - hi - hc, x + bw, base_y - hp - hi - 4], fill=(120, 215, 160, 255))
        lx = 160; ly = 740
        items = [(17.5, BLACK, "TU DINERO"), (18.06, GREEN, "INTERESES"), (19.8, (120, 215, 160), "INTERESES DE TUS INTERESES")]
        for i, (tt, col, s) in enumerate(items):
            if t < tt: continue
            a = int(255 * ease(prog(t, tt, tt + 0.3)))
            y = ly + i * 70
            d.rectangle([lx, y - 18, lx + 36, y + 18], fill=col + (a,))
            d.text((lx + 60, y), s, font=F(FB, 40), fill=BLACK + (a,), anchor="lm")
        d.line([(x0 - 10, base_y + 2), (x0 + n * (bw + gap), base_y + 2)], fill=BLACK + (255,), width=4)
        if t > 21.0:
            glow_text(img, (540, 1650), "Y SIGUE CRECIENDO", F(FB, 48), GREEN, None, alpha=ease(prog(t, 21.0, 21.4)))
    else:
        # snowball rolling down a slope and growing
        p = easeio(prog(t, 22.0, 23.3))
        y0, y1 = 900, 1500
        d.line([(60, y0 + 80), (1020, y1 + 80)], fill=BLACK + (255,), width=10)
        x = 140 + 680 * p
        y = y0 + (y1 - y0) * (x - 60) / 960
        r = 70 + 190 * p
        cy = y + 80 - r * 1.32
        ball = LOGO.resize((int(r * 2.25), int(r * 2.25)), Image.LANCZOS).rotate(-p * 540, resample=Image.BICUBIC)
        paste_scaled(img, ball, x, cy)
        draw_stamp(img, t, 22.92, "BOLA DE NIEVE", GREEN, 540, 680, 84, -7)

CH_X0, CH_X1, CH_Y0, CH_Y1 = 170, 960, 760, 1480
def cx_age(a): return CH_X0 + (a - 20) / 45 * (CH_X1 - CH_X0)
def cy_val(v): return CH_Y1 - v / 400000 * (CH_Y1 - CH_Y0)

def sc_grafico(img, t):
    d = ImageDraw.Draw(img)
    ap = ease(prog(t, 23.62, 24.2))
    ga = int(255 * ap)
    for v in (100000, 200000, 300000, 400000):
        y = cy_val(v)
        d.line([(CH_X0, y), (CH_X1, y)], fill=(255, 255, 255, int(22 * ap)), width=2)
        d.text((CH_X0 - 16, y), f"${v // 1000}K", font=F(FM, 30), fill=GRAY + (ga,), anchor="rm")
    d.line([(CH_X0, CH_Y1), (CH_X1, CH_Y1)], fill=GRAY + (ga,), width=4)
    for a in (20, 35, 50, 65):
        d.text((cx_age(a), CH_Y1 + 40), str(a), font=F(FM, 36), fill=GRAY + (ga,), anchor="mm")
    d.text((CH_X1, CH_Y1 + 90), "EDAD", font=F(FBD, 28), fill=GRAY + (ga,), anchor="rm")
    chip(img, 330, 560, "$100/MES", t, 24.32, WHITE, GREEN, 40, FM)
    chip(img, 730, 560, "7% ANUAL PROMEDIO", t, 27.9, BLACK, (230, 230, 225), 36)
    if t > 28.2:
        d.text((540, 1640), "*Rendimiento hipotético, no garantizado.", font=F(FBD, 26),
               fill=GRAY + (int(200 * ease(prog(t, 28.2, 28.6))),), anchor="mm")
    def curve(start, val, t0, t1, col, w, label_y_off):
        p = easeio(prog(t, t0, t1))
        if p <= 0: return
        age_end = start + (65 - start) * p
        pts = []
        steps = 90
        for k in range(steps + 1):
            a = start + (age_end - start) * k / steps
            pts.append((cx_age(a), cy_val(val(a))))
        for ww, al in ((w + 26, 30), (w + 12, 60)):
            d.line(pts, fill=col + (al,), width=ww, joint="curve")
        d.line(pts, fill=col + (255,), width=w, joint="curve")
        ex, ey = pts[-1]
        rr = 14
        d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=WHITE + (255,), outline=col + (255,), width=6)
        v = val(age_end)
        return ex, ey, v, p
    ra = curve(20, val_a, 24.0, 31.18, GREEN, 10, 0)
    if ra:
        ex, ey, v, p = ra
        txt = ("≈ " if p >= 1 else "") + money(380000 if p >= 1 else v)
        glow_text(img, (min(ex, 760), ey - 70), txt, F(FM, 64 if p < 1 else 78), WHITE, GREEN, 18)
        if p >= 1: d.text((min(ex, 760), ey - 128), "EMPEZANDO A LOS 20", font=F(FB, 32), fill=GREEN + (255,), anchor="mm")
    rb = curve(35, val_b, 34.1, 37.3, (175, 175, 175), 8, 0)
    if rb:
        ex, ey, v, p = rb
        txt = ("≈ " if p >= 1 else "") + money(120000 if p >= 1 else v)
        glow_text(img, (min(ex, 820), ey + 70), txt, F(FM, 56 if p < 1 else 66), (210, 210, 210), None)
        if p >= 1: d.text((min(ex, 820), ey + 128), "EMPEZANDO A LOS 35", font=F(FB, 30), fill=(190, 190, 190, 255), anchor="mm")

def sc_barras(img, t):
    d = ImageDraw.Draw(img)
    base = 1520; top = 820
    pa = ease(prog(t, 38.1, 38.8)); pb = ease(prog(t, 38.3, 39.0))
    ha = (base - top) * pa; hb = (base - top) * 120 / 380 * pb
    for ww, al in ((40, 35), (18, 60)):
        d.rounded_rectangle([200 - ww, base - ha - ww, 460 + ww, base + 2], radius=24, fill=GREEN + (al // 3,))
    d.rounded_rectangle([200, base - ha, 460, base], radius=18, fill=GREEN + (255,))
    d.rounded_rectangle([620, base - hb, 880, base], radius=18, fill=(95, 97, 95, 255))
    d.line([(140, base + 3), (940, base + 3)], fill=GRAY + (255,), width=4)
    if pa > 0.1:
        glow_text(img, (330, base - ha - 60), "$380K", F(FM, 66), WHITE, GREEN, 14)
        d.text((330, base + 50), "DESDE LOS 20", font=F(FB, 34), fill=GREEN + (255,), anchor="mm")
    if pb > 0.1:
        glow_text(img, (750, base - hb - 60), "$120K", F(FM, 66), (200, 200, 200), None)
        d.text((750, base + 50), "DESDE LOS 35", font=F(FB, 34), fill=(170, 170, 170, 255), anchor="mm")
    if t > 38.42:
        glow_text(img, (540, 640), "SOLO 15 AÑOS", F(FB, 96), WHITE, GREEN, 14, alpha=ease(prog(t, 38.42, 38.7)))
    if t > 39.6:
        glow_text(img, (750, 1430), "ESPERAR: −$260K", F(FM, 36), RED, RED, 8, alpha=ease(prog(t, 39.6, 40.0)), strength=1.3)
    draw_stamp(img, t, 40.6, "CASI EL TRIPLE", GREEN, 600, 1700, 66, -6)

def sc_secreto(img, t):
    d = ImageDraw.Draw(img)
    text_c(d, (540, 640), "EL SECRETO", F(FB, 56), GREEN + (int(255 * ease(prog(t, 42.45, 42.8))),))
    a1 = ease(prog(t, 43.0, 43.3))
    if a1 > 0:
        paste_txt(img, "NO ES CUÁNTO", F(FB, 92), (120, 120, 118), 540, 790, a1)
        paste_txt(img, "TIENES", F(FB, 92), (120, 120, 118), 540, 900, a1)
        s = easeio(prog(t, 43.9, 44.3))
        if s > 0:
            d.line([(170, 850), (170 + 740 * s, 850 - 40 * s)], fill=BLACK + (255,), width=12)
    a2 = ease(prog(t, 44.6, 45.0))
    if a2 > 0:
        paste_txt(img, "ES CUÁNTO", F(FB, 110), BLACK, 540, 1060, a2)
        paste_txt(img, "TIEMPO", F(FB, 170), GREEN, 540, 1220, ease(prog(t, 45.18, 45.5)))
    if t > 45.4:
        # clock with growing coin
        cxx, cyy, R = 540, 1500, 120
        a = int(255 * ease(prog(t, 45.4, 45.8)))
        d.ellipse([cxx - R, cyy - R, cxx + R, cyy + R], outline=BLACK + (a,), width=12)
        for k in range(12):
            an = k * math.pi / 6
            d.line([(cxx + math.cos(an) * (R - 26), cyy + math.sin(an) * (R - 26)),
                    (cxx + math.cos(an) * (R - 12), cyy + math.sin(an) * (R - 12))], fill=BLACK + (a,), width=6)
        an = (t - 45.4) * 6 - math.pi / 2
        d.line([(cxx, cyy), (cxx + math.cos(an) * (R - 34), cyy + math.sin(an) * (R - 34))], fill=GREEN + (a,), width=10)
        g = ease(prog(t, 46.6, 47.2))
        if g > 0:
            paste_scaled(img, LOGO.resize((180, 180), Image.LANCZOS), cxx + 230, cyy, 0.4 + 0.8 * back(g), alpha=g)

def sc_ayer(img, t):
    d = ImageDraw.Draw(img)
    text_c(d, (540, 650), "EL MEJOR MOMENTO", F(FB, 66), (255, 255, 255, int(255 * ease(prog(t, 47.4, 47.8)))))
    # calendar page AYER
    if t < 50.6:
        p = ease(prog(t, 48.3, 48.8))
        fall = ease(prog(t, 49.9, 50.6))
        lay = Image.new("RGBA", (520, 560), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle([0, 0, 519, 559], radius=34, fill=(235, 235, 230, 255))
        dl.rounded_rectangle([0, 0, 519, 150], radius=34, fill=(70, 72, 70, 255))
        dl.rectangle([0, 110, 519, 150], fill=(70, 72, 70, 255))
        dl.text((260, 78), "FUE", font=F(FB, 60), fill=WHITE, anchor="mm")
        dl.text((260, 355), "AYER", font=F(FB, 128), fill=BLACK, anchor="mm")
        paste_scaled(img, lay, 540, 1150 + fall * 900, 0.7 + 0.3 * p, alpha=p * (1 - fall), rot=-fall * 25)
    if t > 50.0:
        text_c(d, (540, 820), "EL SEGUNDO MEJOR", F(FB, 56), GRAY + (int(255 * ease(prog(t, 50.0, 50.4))),))
    if t > 51.3:
        q = back(prog(t, 51.42, 51.75))
        glow_text(img, (540, 1150), "HOY", F(FB, max(2, int(330 * q))), (70, 222, 135), GREEN, 30, strength=1.0)
        draw_stamp(img, t, 51.42, "EMPIEZA YA", GREEN, 540, 1460, 76, -7)

def sc_cierre(img, t):
    d = ImageDraw.Draw(img)
    p = back(prog(t, 52.05, 52.6))
    g = Image.new("RGBA", (700, 700), (0, 0, 0, 0))
    g.alpha_composite(radial(700, 700, 350, 350, 340, GREEN, 0.55))
    paste_scaled(img, g, 540, 1020, 1.0, alpha=ease(prog(t, 52.0, 52.6)))
    paste_scaled(img, LOGO.resize((380, 380), Image.LANCZOS), 540, 1020, max(0.02, p))
    a = ease(prog(t, 52.7, 53.3))
    glow_text(img, (540, 1330), "DINERO SIN FILTRO", F(FB, 80), WHITE, GREEN, 14, alpha=a)
    a2 = ease(prog(t, 54.0, 54.5))
    text_c(d, (540, 1430), "Finanzas claras. Sin rodeos.", F(FBD, 40), GRAY + (int(255 * a2),))
    if t > 55.7:
        glow_text(img, (540, 1560), "NO DEJES QUE TE CONTROLE", F(FB, 46), RED, RED, 12, alpha=ease(prog(t, 55.7, 56.1)), strength=1.2)

SCF = {"personas": sc_personas, "pregunta": sc_pregunta, "diferencia": sc_diferencia, "titulo": sc_titulo,
       "bola": sc_bola, "grafico": sc_grafico, "barras": sc_barras, "secreto": sc_secreto, "ayer": sc_ayer,
       "cierre": sc_cierre}

# ---------------- frame ----------------
def freeze_amt(t):
    m = 0.0
    for ft, _ in FREEZES:
        if ft <= t < ft + 0.55: m = max(m, 1 - (t - ft) / 0.55)
    return m

def camera(t):
    # frozen camera during freezes: use time held at freeze start
    tt = t
    for ft, _ in FREEZES:
        if ft <= t < ft + 0.5: tt = ft
    k = scene_at(t); s0 = SCENES[k][0]; s1 = SCENES[k + 1][0] if k + 1 < len(SCENES) else DUR
    lp = (tt - s0) / max(0.1, s1 - s0)
    sc = 1.0 + 0.045 * lp + 0.008 * math.sin(tt * 0.9)
    tx = 18 * math.sin(tt * 0.55 + k) ; ty = 14 * math.cos(tt * 0.43 + k * 2)
    fz = freeze_amt(t)
    sc += 0.07 * fz ** 2
    return sc, tx, ty, tt

def render(fi):
    t = fi / FPS
    k = scene_at(t); sid, light = SCENES[k][1], SCENES[k][2]
    sc, tx, ty, tt = camera(t)
    # background (layer 1, slow parallax)
    bg = BG[light]
    ox = int(80 + tx * 0.35 + (tt * 6) % 60); oy = int(100 + ty * 0.35)
    frame = bg.crop((ox, oy, ox + W, oy + H))
    # beam
    bx = int(200 + 140 * math.sin(tt * 0.3))
    if not light:
        frame.alpha_composite(BEAM, (0, 0), (bx, 0, bx + W, H))
    # mid layer (content) with camera
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCF[sid](mid, t)
    cx, cy = W / 2, H / 2
    a = 1 / sc
    mid = mid.transform((W, H), Image.AFFINE, (a, 0, cx - (cx + tx) * a, 0, a, cy - (cy + ty) * a), Image.BICUBIC)
    frame.alpha_composite(mid)
    # foreground bokeh (fast parallax, defocused)
    if not light:
        for spr, x0, y0, vx, vy in BOKEH:
            x = (x0 + vx * tt + tx * 1.8) % (W + 200) - 100
            y = (y0 + vy * tt + ty * 1.8) % (H + 200) - 100
            paste_scaled(frame, spr, x, y)
    # light leak
    lk = 0.5 + 0.5 * math.sin(tt * 0.7 + 1.3)
    lx = int(-650 + 300 * math.sin(tt * 0.33)); ly = int(-300 + 500 * math.cos(tt * 0.21))
    if not light or lk > 0.6:
        leak = LEAK if not light else None
        if leak is not None:
            a2 = np.array(LEAK); a2[..., 3] = (a2[..., 3] * (0.35 + 0.65 * lk)).astype(np.uint8)
            paste_scaled(frame, Image.fromarray(a2), lx + 650 if (int(tt / 9) % 2 == 0) else W - lx - 650, ly + 650)
    arr = np.asarray(frame.convert("RGB")).astype(np.float32)
    arr *= (VIG_L if light else VIG_D)
    # transitions: flash / wipe
    fz = freeze_amt(t)
    flash = 0.0
    if fz > 0.82: flash = max(flash, (fz - 0.82) / 0.18 * 0.55)
    for c in CUTS:
        if c <= t < c + 0.12: flash = max(flash, 0.6 * (1 - (t - c) / 0.12))
    if flash > 0: arr = arr * (1 - flash) + 255 * flash
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(frame)
    for c in CUTS:
        if c - 0.2 <= t < c + 0.2:
            p = (t - (c - 0.2)) / 0.4
            lead = -300 + p * (W + 300 + 2200 + 300)
            sk = 300
            d.polygon([(lead - 2200, 0), (lead, 0), (lead - sk, H), (lead - 2200 - sk, H)], fill=BLACK + (255,))
            d.polygon([(lead - 40, 0), (lead, 0), (lead - sk, H), (lead - 40 - sk, H)], fill=GREEN + (255,))
            d.polygon([(lead - 2200, 0), (lead - 2170, 0), (lead - 2170 - sk, H), (lead - 2200 - sk, H)], fill=GREEN + (255,))
    # UI: progress bar
    d.rectangle([0, 0, W, 12], fill=(40, 40, 40, 255) if not light else (215, 213, 208, 255))
    d.rectangle([0, 0, int(W * t / DUR), 12], fill=GREEN + (255,))
    # subtitles
    for ci, (st, en, c) in enumerate(CH):
        if st <= t < en:
            im = sub_image(ci, light)
            p = prog(t, st, st + 0.12)
            paste_scaled(frame, im, W / 2, 330 + im.height / 2 - 60, 0.86 + 0.14 * back(p), alpha=clamp(p * 2))
    # logo bottom-left
    frame.alpha_composite(LOGO_S, (56, H - 56 - 120))
    arr = np.asarray(frame.convert("RGB")).astype(np.float32)
    g = GRAIN[(fi // 2) % 6]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    if (fi // 2) % 2: g = g[::-1, ::-1]
    arr += g * (0.7 if light else 1.0)
    return np.clip(arr, 0, 255).astype(np.uint8)

def worker(a, b, path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render(fi).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    if sys.argv[1] == "frame":
        for tt in sys.argv[2:]:
            fi = int(float(tt) * FPS)
            Image.fromarray(render(fi)).save(f"{OUT}/f_{tt}.png")
    elif sys.argv[1] == "seg":
        a, b, path = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        worker(a, b, path)
    elif sys.argv[1] == "info":
        print(N)
        for st, en, c in CH: print(round(st, 2), round(en, 2), " ".join(ws[j][2] for j in c))
