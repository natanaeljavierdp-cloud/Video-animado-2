# Dinero Sin Filtro — "Depreciación del carro nuevo"
# Render 2D (Pillow + numpy) -> ffmpeg. Uso:
#   python3 render_depreciacion.py preview 1.5 7.8 ...   (PNG de control)
#   python3 render_depreciacion.py render                 (video sin audio, en paralelo)
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build"); os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 24
AUDIO_DUR = 47.229
NFR = math.ceil(AUDIO_DUR * FPS)
TOTAL = NFR / FPS

BG_DARK = (14, 15, 14); BG_LIGHT = (247, 245, 240)
BLACK = (17, 17, 17); GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48); WHITE = (255, 255, 255)

FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
_fc = {}
def F(path, size):
    k = (path, int(size))
    if k not in _fc: _fc[k] = ImageFont.truetype(path, int(size))
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def eback(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k

# ---------------------------------------------------------------- escenas
SCENES = [  # (inicio, fin, tema)
    (0.00, 3.05, "dark"), (3.05, 8.85, "dark"), (8.85, 11.25, "light"), (11.25, 19.15, "dark"),
    (19.15, 28.75, "dark"), (28.75, 36.90, "light"), (36.90, 41.90, "dark"), (41.90, TOTAL + 1, "dark")]
FREEZES = [7.62, 17.76, 26.30, 35.42, 41.24]
FREEZE_LEN = 0.40

def scene_at(t):
    for i, (a, b, th) in enumerate(SCENES):
        if a <= t < b: return i, a, b, th
    a, b, th = SCENES[-1]; return len(SCENES) - 1, a, b, th

def content_time(t):
    for f in FREEZES:
        if f <= t < f + FREEZE_LEN: return f
    return t

# ---------------------------------------------------------------- subtítulos
WORDS = json.load(open(os.path.join(HERE, "palabras.json")))
def clean_words():
    out = []; i = 0
    rep = {"2": "DOS", "3": "TRES"}
    while i < len(WORDS):
        w, s, e = WORDS[i]
        nxt = WORDS[i + 1][0] if i + 1 < len(WORDS) else ""
        brk = w[-1] in ",.?!" if w else False
        if w in ("40", "8") and nxt == ".000":
            out.append([w + " MIL", s, WORDS[i + 1][2], False]); i += 2; continue
        if w == "20" and nxt == "%":
            out.append(["20%", s, WORDS[i + 1][2], False]); i += 2; continue
        txt = w.strip(",.?!").upper()
        txt = rep.get(txt, txt)
        out.append([txt, s, e, brk]); i += 1
    # cortes de frase según el guion
    for o in out:
        if o[0] in ("DÓLARES", "MOMENTO", "AÑO", "ESTRENARLO", "FINANCIADO", "PEOR", "VALE", "VENDER", "TIENES",
                    "USO", "DEPRECIACIÓN", "MALO", "VERDAD", "FILTRO", "CONCESIONARIO", "MENOS", "ENTIENDES"):
            o[3] = True
    return out
CW = clean_words()
GREEN_W = {"40 MIL", "DEPRECIACIÓN", "20%", "8 MIL", "DINERO", "DOS", "TRES", "USO", "SABER", "VERDAD",
           "FILTRO", "SIN", "VALOR", "NUEVO"}
RED_W = {"MENOS", "PEOR", "DEBAS", "CHOCAS", "SIGUES", "PAGANDO", "CARA", "CONTROLÁNDOTE", "PERDER",
         "ESTRENARLO", "FINANCIADO"}

def build_chunks():
    chunks = []; cur = []
    for w in CW:
        cur.append(w)
        n = sum(len(x[0]) + 1 for x in cur)
        if w[0] == "TERMINA": chunks.append(cur); cur = []; continue
        if w[0] == "EN" and cur[0][0] == "SÍGUEME": chunks.append(cur); cur = []; continue
        if w[0] in ("DINERO", "SIN") and chunks and chunks[-1][0][0] == "SÍGUEME": continue
        if w[3] or len(cur) >= 3 or n > 15:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    if len(chunks[-1]) <= 2:
        last = chunks.pop(); chunks[-1] = chunks[-1] + last
    res = []
    for k, c in enumerate(chunks):
        s = c[0][1]
        e = chunks[k + 1][0][1] if k + 1 < len(chunks) else TOTAL
        e = min(e, c[-1][2] + 0.9)
        res.append((s, e, c))
    return res
CHUNKS = build_chunks()

def word_color(w, idx_in_text):
    if w in RED_W: return RED
    if w in GREEN_W:
        if w == "NUEVO": return WHITE
        return GREEN
    return WHITE

def draw_subs(img, t):
    for s, e, c in CHUNKS:
        if s - 0.03 <= t < e: break
    else: return
    f = F(FB, 92); d = ImageDraw.Draw(img)
    sp = 26; maxw = 960
    lines = [[]]; lw = 0
    for w in c:
        ww = d.textlength(w[0], font=f)
        if lines[-1] and lw + sp + ww > maxw: lines.append([]); lw = 0
        lines[-1].append((w, ww)); lw += (sp if lw else 0) + ww
    k = eo((t - s) / 0.12); dy = (1 - k) * 18
    y = 250 + dy - (len(lines) - 1) * 52
    for ln in lines:
        tot = sum(ww for _, ww in ln) + sp * (len(ln) - 1)
        x = (W - tot) / 2
        for w, ww in ln:
            col = word_color(w[0], 0)
            spoken = t >= w[1] - 0.05
            if not spoken: col = tuple(int(c * 0.55 + 20) for c in (WHITE if col == WHITE else col))
            if col == RED and spoken: glow_text(img, (x, y), w[0], f, RED, 14, anchor="lm", stroke=10)
            d.text((x, y), w[0], font=f, fill=col, anchor="lm", stroke_width=11, stroke_fill=(5, 5, 5))
            x += ww + sp
        y += 104

# ---------------------------------------------------------------- utilidades de dibujo
def glow_text(img, xy, text, font, color, radius=18, anchor="mm", stroke=0, strength=2):
    d = ImageDraw.Draw(img)
    l, t_, r, b = d.textbbox(xy, text, font=font, anchor=anchor, stroke_width=stroke)
    pad = radius * 3
    pw, ph = int(r - l + 2 * pad), int(b - t_ + 2 * pad)
    p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(p).text((xy[0] - l + pad, xy[1] - t_ + pad), text, font=font, fill=color + (255,), anchor=anchor,
                           stroke_width=stroke + (4 if font.size >= 100 else 1), stroke_fill=color + (255,))
    if font.size < 100: strength = 1
    p = p.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength): img.alpha_composite(p, (int(l - pad), int(t_ - pad)))

def text(img, xy, s, font, fill, anchor="mm", glow=None, gr=18, alpha=1.0, spacing=0):
    if alpha <= 0: return
    if alpha < 1:
        d0 = ImageDraw.Draw(img)
        l, t_, r, b = d0.textbbox(xy, s, font=font, anchor=anchor)
        pad = gr * 3 + 4
        p = Image.new("RGBA", (int(r - l + 2 * pad), int(b - t_ + 2 * pad)), (0, 0, 0, 0))
        text(p, (xy[0] - l + pad, xy[1] - t_ + pad), s, font, fill, anchor, glow, gr, 1.0)
        a = np.asarray(p).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        img.alpha_composite(Image.fromarray(a), (int(l - pad), int(t_ - pad))); return
    if glow: glow_text(img, xy, s, font, glow, gr, anchor)
    ImageDraw.Draw(img).text(xy, s, font=font, fill=fill, anchor=anchor)

def tracked(img, xy, s, font, fill, track=8, alpha=1.0):
    d = ImageDraw.Draw(img)
    tot = sum(d.textlength(ch, font=font) for ch in s) + track * (len(s) - 1)
    x = xy[0] - tot / 2
    for ch in s:
        text(img, (x, xy[1]), ch, font, fill, anchor="lm", alpha=alpha)
        x += d.textlength(ch, font=font) + track

def money(v): return "${:,}".format(int(round(v)))

_stamp_cache = {}
def stamp(img, s, cx, cy, age, size=84, angle=-7, color=RED):
    age = age + (REAL_T - CONTENT_T)
    if age < 0: return
    if (s, size) not in _stamp_cache:
        f = F(FB, size); d0 = ImageDraw.Draw(img)
        tw = d0.textlength(s, font=f); th = size
        pw, ph = int(tw + 110), int(th + 90)
        p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
        d.rounded_rectangle([10, 10, pw - 10, ph - 10], radius=18, outline=color + (255,), width=12)
        d.text((pw / 2, ph / 2 + 2), s, font=f, fill=color + (255,), anchor="mm")
        a = np.asarray(p).astype(np.float32)
        rng = np.random.default_rng(len(s))
        n = rng.random((ph // 6 + 1, pw // 6 + 1)).astype(np.float32)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((pw, ph), Image.BILINEAR)) / 255.0
        a[..., 3] *= np.where(n > 0.78, 0.25, 1.0)
        base = Image.fromarray(a.astype(np.uint8)).rotate(angle, expand=True, resample=Image.BICUBIC)
        glow = base.filter(ImageFilter.GaussianBlur(16))
        _stamp_cache[(s, size)] = (base, glow)
    base, glow = _stamp_cache[(s, size)]
    k = eo(age / 0.14); sc = 1 + 1.3 * (1 - k)
    al = clamp(age / 0.08)
    for im_ in (glow, glow, base):
        w_, h_ = int(im_.width * sc), int(im_.height * sc)
        q = im_.resize((w_, h_), Image.BILINEAR) if sc != 1 else im_
        if al < 1:
            arr = np.asarray(q).copy(); arr[..., 3] = (arr[..., 3] * al).astype(np.uint8); q = Image.fromarray(arr)
        img.alpha_composite(q, (int(cx - w_ / 2), int(cy - h_ / 2)))

# ---------------------------------------------------------------- carro 2D (silueta con luz de borde verde)
def make_car():
    S = 2; w, h = 1600 * S, 760 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def P(pts): return [(x * S, y * S) for x, y in pts]
    body = P([(70, 520), (78, 450), (110, 410), (240, 380), (520, 360), (690, 230), (760, 212), (1040, 210), (1120, 228),
              (1300, 355), (1470, 385), (1530, 420), (1545, 470), (1540, 520)])
    roof = P([(110, 410), (240, 380), (520, 360), (690, 230), (760, 212), (1040, 210), (1120, 228), (1300, 355), (1470, 385), (1530, 420)])
    d.polygon(body, fill=(28, 31, 30, 255))
    d.rectangle([70 * S, 470 * S, 1540 * S, 540 * S], fill=(22, 24, 23, 255))
    win = P([(560, 362), (705, 248), (885, 240), (885, 362)]); win2 = P([(915, 362), (915, 240), (1070, 240), (1225, 362)])
    d.polygon(win, fill=(52, 66, 60, 255)); d.polygon(win2, fill=(52, 66, 60, 255))
    d.line(P([(140, 450), (1500, 450)]), fill=(60, 66, 63, 255), width=4 * S)
    d.line(P([(900, 380), (900, 520)]), fill=(10, 10, 10, 255), width=3 * S)
    d.line(P([(560, 380), (560, 520)]), fill=(10, 10, 10, 255), width=3 * S)
    for cx in (370, 1270):
        d.ellipse([(cx - 135) * S, (400) * S, (cx + 135) * S, (670) * S], fill=(14, 15, 14, 255))
        d.ellipse([(cx - 112) * S, (423) * S, (cx + 112) * S, (647) * S], fill=(6, 6, 6, 255))
        d.ellipse([(cx - 70) * S, (465) * S, (cx + 70) * S, (605) * S], fill=(70, 76, 73, 255))
        for k in range(5):
            a = k * 2 * math.pi / 5
            d.line([(cx * S, 535 * S), ((cx + 62 * math.cos(a)) * S, (535 + 62 * math.sin(a)) * S)], fill=(30, 32, 31, 255), width=12 * S)
        d.ellipse([(cx - 18) * S, 517 * S, (cx + 18) * S, 553 * S], fill=(110, 116, 113, 255))
    d.polygon(P([(1500, 405), (1538, 425), (1540, 445), (1490, 440)]), fill=(240, 255, 245, 255))
    d.polygon(P([(74, 440), (98, 420), (110, 450), (76, 458)]), fill=(90, 90, 90, 255))
    rim = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(rim)
    dr.line(roof, fill=GREEN + (255,), width=7 * S, joint="curve")
    glow = rim.filter(ImageFilter.GaussianBlur(22 * S))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow); out.alpha_composite(glow); out.alpha_composite(im); out.alpha_composite(rim)
    # reflejo en el piso
    refl = im.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, w, int(h * 0.45)))
    ra = np.asarray(refl).astype(np.float32)
    ra[..., 3] *= np.linspace(0.22, 0, ra.shape[0])[:, None]
    full = Image.new("RGBA", (w, int(h * 1.3)), (0, 0, 0, 0))
    full.alpha_composite(out); full.alpha_composite(Image.fromarray(ra.astype(np.uint8)), (0, int(670 * S)))
    return full.resize((1600, int(760 * 1.3)), Image.LANCZOS)
CAR = None
def car(img, cx, cy, width, alpha=1.0):
    global CAR
    if CAR is None: CAR = make_car()
    sc = width / CAR.width
    q = CAR.resize((int(CAR.width * sc), int(CAR.height * sc)), Image.BILINEAR)
    if alpha < 1:
        a = np.asarray(q).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); q = Image.fromarray(a)
    # cy = línea de las ruedas (y=670 en coordenadas del carro)
    img.alpha_composite(q, (int(cx - q.width / 2), int(cy - 670 * sc)))

def check(d, cx, cy, s, col, w=14):
    d.line([(cx - s, cy), (cx - s * 0.3, cy + s * 0.7), (cx + s, cy - s * 0.8)], fill=col, width=w, joint="curve")

# ---------------------------------------------------------------- escenas
def s1(img, t, lt):  # carro nuevo en showroom + $40,000
    d = ImageDraw.Draw(img)
    car(img, W / 2, 1180, 980)
    text(img, (W / 2, 1400), "CARRO NUEVO", F(FS, 44), GRAY, alpha=eo(prog(t, 0.3, 0.8)))
    if t >= 1.2:
        k = prog(t, 1.3, 2.15); v = round(40000 * eo(k) / 100) * 100
        a = eo(prog(t, 1.2, 1.45))
        text(img, (W / 2, 1540), money(v), F(FM, 150), WHITE, glow=GREEN, gr=22, alpha=a)
        text(img, (W / 2, 1650), "DÓLARES", F(FS, 40), GREEN, alpha=eo(prog(t, 2.2, 2.6)))

def s2(img, t, lt):  # sale del concesionario y vale menos
    d = ImageDraw.Draw(img)
    # piso / carretera
    d.line([(0, 1250), (W, 1250)], fill=(40, 46, 43), width=3)
    off = (t * 900) % 240
    for k in range(-1, 6):
        x = k * 240 - off
        d.rectangle([x, 1330, x + 120, 1340], fill=(70, 78, 74))
    # letrero del concesionario que se va quedando atrás
    sx = W / 2 - (t - 3.05) * 260 + 120
    d.rounded_rectangle([sx - 330, 440, sx + 330, 570], radius=14, outline=(60, 68, 64), width=4)
    text(img, (sx, 505), "CONCESIONARIO", F(FX, 62), (200, 205, 202), glow=GREEN, gr=14)
    d.line([(sx - 200, 570), (sx - 200, 1250)], fill=(40, 46, 43), width=8)
    d.line([(sx + 200, 570), (sx + 200, 1250)], fill=(40, 46, 43), width=8)
    cx = lerp(W / 2 - 60, W / 2 + 40, eio(prog(t, 3.05, 8.8)))
    bump = math.sin(t * 22) * 2
    car(img, cx, 1250 + bump, 900)
    # etiqueta de precio
    red = t >= 6.72
    col = RED if red else WHITE
    ty = 740
    text(img, (W / 2, ty), "$40,000", F(FM, 140), col, glow=RED if red else GREEN, gr=22)
    if red:
        k = eo(prog(t, 6.72, 6.95))
        x0, x1 = W / 2 - 300, W / 2 - 300 + 600 * k
        glow_line(img, [(x0, ty + 8), (x1, ty - 8)], RED, 12)
        a = eo(prog(t, 6.8, 7.1))
        text(img, (W / 2, 880), "▼ VALE MENOS", F(FB, 70), RED, glow=RED, gr=16, alpha=a)
    else:
        text(img, (W / 2, 870), "AL SALIR DEL CONCESIONARIO", F(FS, 36), GRAY, alpha=eo(prog(t, 3.6, 4.2)))
    stamp(img, "MUCHO MENOS", W / 2, 1530, t - 7.62, size=96)

def glow_line(img, pts, col, width, r=12):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    pad = r * 3 + width
    l, tp = int(min(xs) - pad), int(min(ys) - pad)
    p = Image.new("RGBA", (int(max(xs) - l + pad) + 1, int(max(ys) - tp + pad) + 1), (0, 0, 0, 0))
    q = [(x - l, y - tp) for x, y in pts]
    ImageDraw.Draw(p).line(q, fill=col + (255,), width=width + 6, joint="curve")
    g = p.filter(ImageFilter.GaussianBlur(r))
    img.alpha_composite(g, (l, tp)); img.alpha_composite(g, (l, tp))
    ImageDraw.Draw(img).line(pts, fill=col + (255,), width=width, joint="curve")

def s3(img, t, lt):  # "Esto se llama depreciación" (claro)
    d = ImageDraw.Draw(img)
    text(img, (W / 2, 780), "ESTO SE LLAMA", F(FS, 48), GRAY, alpha=eo(prog(t, 8.95, 9.3)))
    word = "DEPRECIACIÓN"; n = int(len(word) * clamp((t - 9.65) / 0.55) + 0.999) if t >= 9.65 else 0
    f = F(FB, 112)
    full_w = d.textlength(word, font=f)
    if n: d.text((W / 2 - full_w / 2, 940), word[:n], font=f, fill=BLACK, anchor="lm")
    k = eo(prog(t, 10.0, 10.5))
    d.rectangle([W / 2 - full_w / 2, 1035, W / 2 - full_w / 2 + full_w * k, 1052], fill=GREEN)
    a = eo(prog(t, 10.3, 10.7))
    text(img, (W / 2, 1150), "Lo que pierde de valor", F(FS, 50), (90, 90, 90), alpha=a)
    text(img, (W / 2, 1215), "un bien con el tiempo", F(FS, 50), (90, 90, 90), alpha=a)
    # mini gráfico de bajada
    if t > 10.0:
        k = eo(prog(t, 10.0, 11.0))
        pts = [(W / 2 - 220 + 440 * i / 20, 1380 + 160 * (1 - 0.8 ** (i / 4)) / (1 - 0.8 ** 5)) for i in range(int(20 * k) + 1)]
        if len(pts) > 1: d.line(pts, fill=BLACK, width=10, joint="curve")
        d.line([(W / 2 - 240, 1560), (W / 2 + 240, 1560)], fill=GRAY, width=3)

def s4(img, t, lt):  # gráfico: -20% primer año = -$8,000
    d = ImageDraw.Draw(img)
    text(img, (W / 2, 560), "VALOR DEL CARRO · PRIMER AÑO", F(FM, 34), GREEN, alpha=eo(prog(t, 11.3, 11.7)))
    if int(t * 2) % 2 == 0: d.ellipse([110, 549, 128, 567], fill=RED)
    x0, x1, y0, y1 = 130, 950, 640, 1160
    for i in range(6):
        y = y0 + (y1 - y0) * i / 5; d.line([(x0, y), (x1, y)], fill=(34, 40, 37), width=2)
    for i in range(7):
        x = x0 + (x1 - x0) * i / 6; d.line([(x, y0), (x, y1)], fill=(28, 33, 30), width=2)
    text(img, (x0, y1 + 40), "HOY", F(FM, 30), GRAY, anchor="lm")
    text(img, (x1, y1 + 40), "AÑO 1", F(FM, 30), GRAY, anchor="rm")
    text(img, (x0 + 10, y0 - 30 + 0), "$40,000", F(FM, 32), WHITE, anchor="lm")
    k = eio(prog(t, 11.8, 15.4))
    n = 60
    pts = []
    for i in range(int(n * k) + 1):
        u = i / n
        v = 1 - u * 0.86 - 0.05 * math.sin(u * 19) * u
        pts.append((x0 + (x1 - x0) * u, y0 + 40 + (y1 - y0 - 80) * (1 - v)))
    if len(pts) > 1:
        poly = pts + [(pts[-1][0], y1), (pts[0][0], y1)]
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).polygon(poly, fill=RED + (45,))
        img.alpha_composite(ov)
        glow_line(img, pts, RED, 8)
        ex, ey = pts[-1]; r = 14 + 4 * math.sin(t * 10)
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=WHITE)
    if t >= 13.3:
        v = round(20 * eo(prog(t, 13.36, 13.95)))
        text(img, (W / 2, 1350), "-%d%%" % v, F(FM, 210), RED, glow=RED, gr=26)
        text(img, (W / 2, 1470), "EN EL PRIMER AÑO", F(FS, 40), GRAY, alpha=eo(prog(t, 14.4, 14.9)))
    if t >= 16.6:
        v = round(8000 * eo(prog(t, 16.66, 17.3)) / 100) * 100
        text(img, (W / 2, 1590), "-" + money(v), F(FM, 120), RED, glow=RED, gr=20, alpha=eo(prog(t, 16.6, 16.8)))
    stamp(img, "SOLO POR ESTRENARLO", W / 2, 1000, t - 17.76, size=78)

def s5(img, t, lt):  # financiado: debes más de lo que vale
    d = ImageDraw.Draw(img)
    text(img, (W / 2, 570), "SI LO COMPRASTE FINANCIADO", F(FX, 46), WHITE, alpha=eo(prog(t, 19.6, 20.0)))
    base = 1330; bw = 260
    lx, rx = W / 2 - 190, W / 2 + 190
    g = eo(prog(t, 20.3, 21.3))
    debt_h = 560 * g
    shrink = eio(prog(t, 22.5, 23.9))
    val_h = 560 * g * (1 - 0.35 * shrink)
    crash = eio(prog(t, 24.95, 25.5))
    val_h *= (1 - crash)
    # barra deuda (roja, glow)
    if debt_h > 2:
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
        do.rectangle([lx - bw / 2, base - debt_h, lx + bw / 2, base], fill=RED + (255,))
        img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(26))); img.alpha_composite(ov)
    if val_h > 2:
        d.rectangle([rx - bw / 2, base - val_h, rx + bw / 2, base], fill=GREEN)
    d.line([(120, base), (W - 120, base)], fill=GRAY, width=3)
    a = eo(prog(t, 20.6, 21.0))
    text(img, (lx, base + 55), "LO QUE DEBES", F(FX, 40), RED, alpha=a)
    lab = "LO QUE VALE" if t < 25.4 else "YA NO LO TIENES"
    text(img, (rx, base + 55), lab, F(FX, 40), GREEN if t < 25.4 else GRAY, alpha=a)
    if 22.9 <= t < 24.9:
        k = eo(prog(t, 23.2, 23.9))
        ytop, ybot = base - debt_h, base - val_h
        if k > 0:
            xb = rx + bw / 2 + 40
            glow_line(img, [(xb, ytop), (xb + 30, ytop), (xb + 30, ytop + (ybot - ytop) * k), (xb, ytop + (ybot - ytop) * k)], RED, 6, 8)
            text(img, (W / 2, 690), "DEBES MÁS DE LO QUE VALE", F(FB, 56), RED, glow=RED, gr=14, alpha=k)
    if 24.62 <= t:
        k = prog(t, 24.62, 24.9)
        # grieta del choque
        cx, cy = rx, base - 280
        rng = np.random.default_rng(3)
        pts = [(cx, cy)]
        for i in range(int(7 * eo(k))):
            pts.append((pts[-1][0] + rng.uniform(-60, 60), pts[-1][1] + rng.uniform(25, 55)))
        if len(pts) > 1 and t < 25.6: glow_line(img, pts, WHITE, 5, 6)
        text(img, (W / 2, 690), "SI LO CHOCAS O LO QUIERES VENDER", F(FB, 50), WHITE, alpha=eo(prog(t, 24.65, 24.9)) * (1 - prog(t, 26.1, 26.3)))
    # cuotas que siguen
    if t >= 26.3:
        text(img, (W / 2, 690), "POR UN CARRO QUE YA NO TIENES", F(FX, 46), WHITE)
        for i in range(6):
            x = W / 2 - 375 + i * 150; y = 1530
            on = t >= 26.9 + i * 0.28
            d.rounded_rectangle([x - 58, y - 58, x + 58, y + 58], radius=12, outline=RED if on else (60, 60, 60), width=5)
            text(img, (x, y - 85), "CUOTA", F(FM, 22), GRAY)
            if on: check(d, x, y, 28, RED, 10)
        stamp(img, "SIGUES PAGANDO", W / 2, 930, t - 26.30, size=88)

def curve_v(u):  # valor relativo por años (0..5)
    return 0.35 + 0.65 * (0.78 ** u) - 0.04 * (1 - math.exp(-u))

def s6(img, t, lt):  # claro: curva de depreciación, zona 2-3 años
    d = ImageDraw.Draw(img)
    text(img, (W / 2, 565), "CURVA DE VALOR DE UN CARRO", F(FM, 34), (90, 90, 90), alpha=eo(prog(t, 28.9, 29.3)))
    x0, x1, y0, y1 = 140, 960, 660, 1260
    vmin, vmax = 0.30, 1.02
    def P(u): return (x0 + (x1 - x0) * u / 5, y0 + (y1 - y0) * (1 - (curve_v(u) - vmin) / (vmax - vmin)))
    for i in range(6):
        x = x0 + (x1 - x0) * i / 5
        d.line([(x, y0), (x, y1)], fill=(225, 222, 214), width=2)
        text(img, (x, y1 + 40), "NUEVO" if i == 0 else str(i), F(FM, 32), (90, 90, 90))
    d.line([(x0, y1), (x1, y1)], fill=GRAY, width=3)
    text(img, (W / 2, y1 + 95), "AÑOS DE USO", F(FS, 34), GRAY)
    # zona cara (0-1) en rojo
    if t >= 33.7:
        k = eo(prog(t, 33.74, 34.3))
        us = [i / 40 for i in range(41)]
        poly = [P(u) for u in us] + [(P(1)[0], y1), (x0, y1)]
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).polygon(poly, fill=RED + (int(90 * k),))
        img.alpha_composite(ov)
        text(img, (P(0.55)[0] + 40, y1 - 90), "LA PARTE", F(FB, 36), RED, alpha=k)
        text(img, (P(0.55)[0] + 40, y1 - 50), "MÁS CARA", F(FB, 36), RED, alpha=k)
    # zona inteligente (2-3) en verde
    if t >= 31.4:
        k = eo(prog(t, 31.5, 32.1))
        xa, xb = x0 + (x1 - x0) * 2 / 5, x0 + (x1 - x0) * 3 / 5
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rectangle([xa, y0, xb, y1], fill=GREEN + (int(70 * k),))
        img.alpha_composite(ov)
        d.rectangle([xa, y0, xb, y0 + 8], fill=GREEN)
        text(img, ((xa + xb) / 2, y0 - 34), "AQUÍ", F(FB, 40), GREEN, alpha=k)
    k = eio(prog(t, 29.0, 30.9))
    pts = [P(5 * i / 80) for i in range(int(80 * k) + 1)]
    if len(pts) > 1: d.line(pts, fill=BLACK, width=10, joint="curve")
    if len(pts): ex, ey = pts[-1]; d.ellipse([ex - 13, ey - 13, ex + 13, ey + 13], fill=BLACK)
    if t >= 32.0:
        a = eo(prog(t, 32.0, 32.6))
        text(img, (W / 2, 1490), "2 O 3 AÑOS DE USO", F(FB, 74), GREEN, alpha=a)
        text(img, (W / 2, 1570), "lo que elige quien sabe de dinero", F(FS, 40), (90, 90, 90), alpha=eo(prog(t, 32.6, 33.1)))
    stamp(img, "YA LA PAGÓ OTRO", W / 2 + 60, 1700, t - 35.42, size=64, angle=-5)

def s7(img, t, lt):  # no es malo, pero sabe cuánto cuesta
    d = ImageDraw.Draw(img)
    car(img, W / 2, 900, 760, alpha=eo(prog(t, 36.9, 37.3)))
    a = eo(prog(t, 37.0, 37.4))
    text(img, (W / 2, 1080), "UN CARRO NUEVO", F(FX, 56), WHITE, alpha=a)
    if t >= 38.1:
        k = eo(prog(t, 38.2, 38.5))
        text(img, (W / 2 + 20, 1160), "NO ES MALO", F(FB, 66), GREEN, alpha=k)
        if k > 0: check(d, W / 2 - 230, 1162, 26 * k, GREEN, 12)
    if t >= 38.8:
        a = eo(prog(t, 38.86, 39.2))
        text(img, (W / 2 - 230, 1330), "PRECIO", F(FM, 54), GRAY, alpha=a)
        text(img, (W / 2, 1330), "≠", F(FM, 70), WHITE, alpha=a)
        text(img, (W / 2 + 240, 1330), "COSTO REAL", F(FM, 54), GREEN, glow=GREEN, gr=12, alpha=a)
    if t >= 39.7:
        a = eo(prog(t, 39.8, 40.2))
        text(img, (W / 2, 1500), "¿CUÁNTO TE CUESTA", F(FB, 78), WHITE, alpha=a)
        a2 = eo(prog(t, 41.1, 41.35))
        text(img, (W / 2, 1600), "DE VERDAD?", F(FB, 92), GREEN, glow=GREEN, gr=18, alpha=a2)

REAL_T = 0.0
CONTENT_T = 0.0
LOGO = None
_h = Image.new('RGBA', (198, 198), (0, 0, 0, 0))
ImageDraw.Draw(_h).ellipse([34, 34, 164, 164], fill=(230, 240, 235, 70))
HALO = _h.filter(ImageFilter.GaussianBlur(14))
def s8(img, t, lt):  # cierre con logo
    global LOGO
    if LOGO is None: LOGO = Image.open(os.path.join(HERE, "logo_dinero_sin_filtro.png")).convert("RGBA")
    k = eback(prog(t, 41.95, 42.5))
    sz = max(2, int(400 * k))
    lg = LOGO.resize((sz, sz), Image.LANCZOS)
    # halo
    halo = Image.new("RGBA", (700, 700), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([150, 150, 550, 550], fill=GREEN + (int(120 * clamp(k)),))
    halo = halo.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(halo, (int(W / 2 - 350), int(880 - 350)))
    img.alpha_composite(lg, (int(W / 2 - sz / 2), int(880 - sz / 2)))
    a = eo(prog(t, 42.45, 42.9))
    tracked(img, (W / 2, 1200), "DINERO SIN FILTRO", F(FB, 84), WHITE, track=6, alpha=a)
    a = eo(prog(t, 43.9, 44.3))
    text(img, (W / 2, 1340), "El dinero que no entiendes...", F(FS, 50), GRAY, alpha=a)
    a = eo(prog(t, 45.3, 45.7))
    text(img, (W / 2, 1420), "termina controlándote a ti.", F(FX, 54), RED, glow=RED, gr=14, alpha=a)

DRAW = [s1, s2, s3, s4, s5, s6, s7, s8]

# ---------------------------------------------------------------- capas precalculadas
def _grid_bg(theme):
    w, h = W + 200, H + 200
    base = BG_DARK if theme == "dark" else BG_LIGHT
    im = Image.new("RGB", (w, h), base); d = ImageDraw.Draw(im)
    gc = (24, 34, 28) if theme == "dark" else (232, 229, 221)
    for x in range(0, w, 90): d.line([(x, 0), (x, h)], fill=gc, width=2)
    for y in range(0, h, 90): d.line([(0, y), (w, y)], fill=gc, width=2)
    rng = np.random.default_rng(1 if theme == "dark" else 2)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    for _ in range(40):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(6, 22)
        c = GREEN if theme == "dark" else (200, 196, 186)
        do.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(rng.uniform(25, 70)),))
    im = im.convert("RGBA"); im.alpha_composite(ov)
    return im.filter(ImageFilter.GaussianBlur(3)).convert("RGB")

def _particles(theme):
    w, h = W + 400, H + 400
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    rng = np.random.default_rng(11)
    for _ in range(26):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(12, 46)
        c = (120, 230, 160) if theme == "dark" else (180, 175, 160)
        do.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(rng.uniform(30, 80)),))
    return ov.filter(ImageFilter.GaussianBlur(14))

LAYERS = {}
def layers():
    if not LAYERS:
        for th in ("dark", "light"):
            LAYERS["bg_" + th] = _grid_bg(th); LAYERS["fg_" + th] = _particles(th)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2
        LAYERS["vig"] = np.clip(1 - 0.75 * r2, 0.25, 1)[..., None]
        # haz de luz diagonal desde arriba
        beam = np.zeros((H // 4, W // 4), np.float32)
        y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        dist = np.abs((x - W / 8) - (y) * 0.32) - (12 + y * 0.18)
        beam = np.clip(1 - dist / 40, 0, 1) * np.clip(1 - y / (H / 4), 0, 1) ** 1.2
        LAYERS["beam"] = np.asarray(Image.fromarray((beam * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(20))).astype(np.float32)[..., None] / 255
        rng = np.random.default_rng(5)
        LAYERS["grain"] = []
        for _ in range(6):
            g = rng.normal(0, 1, (H // 3, W // 3)).astype(np.float32)
            g = np.asarray(Image.fromarray(np.clip(g * 40 + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)
            LAYERS["grain"].append(((g - 128) / 40)[..., None])
    return LAYERS

# ---------------------------------------------------------------- fotograma
def frame(fi):
    L = layers()
    global REAL_T, CONTENT_T
    t = fi / FPS; REAL_T = t
    tc = content_time(t); CONTENT_T = tc
    si, a, b, th = scene_at(t)
    lt = t - a
    # cámara: empuje lento + deriva + golpe en freezes + temblor
    z = 1.03 + 0.05 * clamp(lt / max(1, b - a))
    dx = 22 * math.sin(t * 0.7 + si) ; dy = 16 * math.cos(t * 0.53 + si * 2)
    for f in FREEZES:
        age = t - f
        if 0 <= age < 0.6:
            z += 0.05 * math.exp(-age * 7)
            dx += 16 * math.exp(-age * 9) * math.sin(age * 90); dy += 12 * math.exp(-age * 9) * math.cos(age * 77)
    if 24.62 <= t < 25.3:
        age = t - 24.62; dx += 28 * math.exp(-age * 6) * math.sin(age * 70); dy += 22 * math.exp(-age * 6) * math.cos(age * 63)
    # capa 1: fondo (lejano, desenfocado)
    bg = L["bg_" + th]
    ox, oy = 100 + dx * 0.35 + 30 * math.sin(lt * 0.25), 100 + dy * 0.35 - lt * 6 % 80
    frame_im = bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).convert("RGBA")
    # capa 2: contenido
    cont = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    DRAW[si](cont, tc, tc - a)
    cx, cy = W / 2, H / 2
    cont = cont.transform((W, H), Image.AFFINE, (1 / z, 0, cx - cx / z - dx, 0, 1 / z, cy - cy / z - dy), resample=Image.BICUBIC)
    frame_im.alpha_composite(cont)
    # capa 3: partículas cercanas (bokeh)
    fg = L["fg_" + th]
    px, py = 200 + dx * 1.8 + 60 * math.sin(t * 0.3), (200 + dy * 1.8 - t * 40) % 400
    frame_im.alpha_composite(fg.crop((int(px), int(py), int(px) + W, int(py) + H)))
    # UI: subtítulos, barra de progreso, logo
    draw_subs(frame_im, t)
    d = ImageDraw.Draw(frame_im)
    pw = W * t / TOTAL
    d.rectangle([0, 0, W, 10], fill=(40, 40, 40) if th == "dark" else (220, 218, 212))
    glow_line(frame_im, [(0, 5), (max(1, pw), 5)], GREEN, 10, 8)
    if si != 7:
        global LOGO
        if LOGO is None: LOGO = Image.open(os.path.join(HERE, "logo_dinero_sin_filtro.png")).convert("RGBA")
        sl = LOGO.resize((118, 118), Image.LANCZOS)
        if th == "dark": frame_im.alpha_composite(HALO, (46 - 40, H - 46 - 118 - 40))
        frame_im.alpha_composite(sl, (46, H - 46 - 118))
    # post: haz, light leaks, flash, viñeta, grano
    arr = np.asarray(frame_im.convert("RGB")).astype(np.float32)
    dark = th == "dark"
    beam_k = (0.20 if dark else 0.06) * (0.85 + 0.15 * math.sin(t * 2.3))
    if si in (0, 7): beam_k *= 1.6
    arr += L["beam"] * beam_k * np.array([170, 255, 200], np.float32)
    # light leak verde (mancha suave que se desplaza)
    lx = W * (0.5 + 0.55 * math.sin(t * 0.37 + 1.3)); ly = H * (0.5 + 0.5 * math.cos(t * 0.23))
    sm = np.zeros((96, 54), np.float32)
    yy, xx = np.mgrid[0:96, 0:54].astype(np.float32)
    sm = np.exp(-(((xx - lx / 20) / 16) ** 2 + ((yy - ly / 20) / 22) ** 2))
    leak = np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    lk = (0.20 if dark else 0.10)
    col = np.array([40, 200, 110], np.float32) if not (si == 4 and t > 19.6) else np.array([220, 50, 40], np.float32)
    arr += leak * lk * col
    # flash en transiciones y freezes
    fl = 0
    for a_, b_, _ in SCENES[1:]:
        age = t - a_
        if -0.04 <= age < 0.25: fl = max(fl, 0.65 * math.exp(-max(0, age) * 14))
    for f in FREEZES:
        age = t - f
        if 0 <= age < 0.2: fl = max(fl, 0.35 * math.exp(-age * 18))
    if 24.62 <= t < 24.9: fl = max(fl, 0.8 * math.exp(-(t - 24.62) * 12))
    if fl: arr += 255 * fl
    # barrido (wipe) verde diagonal
    for a_, b_, _ in SCENES[1:]:
        age = t - a_ + 0.18
        if 0 <= age < 0.36:
            k = age / 0.36
            yy2 = np.arange(H, dtype=np.float32)[:, None]; xx2 = np.arange(W, dtype=np.float32)[None, :]
            pos = (xx2 + yy2 * 0.35) - (-700 + k * (W + H * 0.35 + 1400))
            band = np.clip(1 - np.abs(pos) / 260, 0, 1) ** 1.5
            arr = arr * (1 - band[..., None] * 0.7) + band[..., None] * np.array([31, 163, 91], np.float32) * 1.2
    arr *= L["vig"] if dark else (0.55 + 0.45 * L["vig"])
    arr += L["grain"][(fi // 2) % 6] * (4.5 if dark else 3)
    return np.clip(arr, 0, 255).astype(np.uint8)

def render_chunk(args):
    ci, a, b = args
    path = os.path.join(OUT, "seg_%02d.mp4" % ci)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for fi in range(a, b): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()
    return path

def events():
    ev = []
    for a_, b_, _ in SCENES[1:]:
        if a_ < TOTAL: ev.append(("whoosh", a_ - 0.2))
    for f in FREEZES: ev.append(("golpe", f))
    for f in (7.62, 17.76, 26.30, 35.42): ev.append(("sello", f))
    ev += [("golpe", 9.68), ("golpe", 24.62), ("choque", 24.62), ("golpe", 42.0)]
    for a_, b_ in ((1.3, 2.15), (13.36, 13.95), (16.66, 17.3)):
        x = a_
        while x < b_: ev.append(("tic", x)); x += 0.07
    for i in range(6): ev.append(("tic", 26.9 + i * 0.28))
    ev.append(("tic", 6.72))
    return ev

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "preview":
        for s in sys.argv[2:]:
            fi = int(float(s) * FPS)
            Image.fromarray(frame(fi)).save(os.path.join(OUT, "prev_%06.2f.png" % float(s)))
    elif mode == "render":
        n = 8; step = math.ceil(NFR / n)
        jobs = [(i, i * step, min(NFR, (i + 1) * step)) for i in range(n)]
        with Pool(4) as pool: segs = pool.map(render_chunk, jobs)
        with open(os.path.join(OUT, "segs.txt"), "w") as f:
            for s in segs: f.write("file '%s'\n" % s)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "segs.txt"),
                        "-c", "copy", os.path.join(OUT, "video_mudo.mp4")], check=True)
        json.dump(events(), open(os.path.join(OUT, "eventos.json"), "w"))
        print("frames", NFR)
