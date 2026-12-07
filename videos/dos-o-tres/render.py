# -*- coding: utf-8 -*-
# Versículo y Contexto — "Los «dos o tres» no son la asistencia" (corto)
import numpy as np, math, os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
FD = BASE + '/fonts/'
W, H, FPS = 1080, 1920, 24
VOICE_LEN = 25.391
NFR = int(math.ceil(VOICE_LEN * FPS))  # 610 frames
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
WHITE = (255, 255, 255); CORNER = (166, 148, 112)

def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def seg(t, a, b): return clamp((t - a) / (b - a))
def ss_(t, a, b): return sm(seg(t, a, b))
def eob(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, x): return a + (b - a) * x
def bump(t, a, b):  # 0 ->1 ->0
    if t <= a or t >= b: return 0.
    return math.sin(math.pi * (t - a) / (b - a))

# ---------------------------------------------------------------- fonts
_fc = {}
CINZEL, CORM, CORMI, MONT = 'Cinzel.ttf', 'Cormorant.ttf', 'CormorantI.ttf', 'Montserrat.ttf'
def font(name, size, w):
    k = (name, int(size), w)
    if k not in _fc:
        f = ImageFont.truetype(FD + name, int(size))
        f.set_variation_by_axes([w])
        _fc[k] = f
    return _fc[k]

def tlen(txt, f, tr=0):
    if not tr: return f.getlength(txt)
    return sum(f.getlength(c) for c in txt) + tr * (len(txt) - 1)
def dtext(d, xy, txt, f, fill, tr=0):
    if not tr: d.text(xy, txt, font=f, fill=fill); return
    x, y = xy
    for ch in txt:
        d.text((x, y), ch, font=f, fill=fill); x += f.getlength(ch) + tr

# ---------------------------------------------------------------- words / timing
TOK = ["«Donde", "están", "dos", "o", "tres»...", "no", "habla", "de", "cuántos", "llegan", "al", "culto.",
       "Desde", "el", "versículo", "quince,", "Jesús", "explica", "cómo", "reconciliarte", "con", "un", "hermano:",
       "primero", "a", "solas,", "luego", "con", "dos", "o", "tres", "testigos,", "luego", "ante", "la", "iglesia.",
       "Esos", "son", "los", "dos", "o", "tres.", "Y", "Dios", "prometió", "estar", "contigo", "todos", "los", "días.",
       "¿Lo", "sabías?", "Sígueme", "en", "Versículo", "y", "Contexto.", "Porque", "un", "versículo", "sin",
       "contexto...", "es", "solo", "media", "historia."]
WJ = json.load(open(BASE + '/words.json'))
assert len(WJ) == len(TOK), (len(WJ), len(TOK))
WS = [w[1] for w in WJ]; WE = [w[2] for w in WJ]
KEYS = {2, 3, 4, 11, 24, 25, 28, 29, 30, 31, 35, 39, 40, 41, 47, 48, 49, 51, 54, 55, 56, 61, 64, 65}
CHUNKS = [(0, 5), (5, 9), (9, 12), (12, 16), (16, 19), (19, 23), (23, 26), (26, 32), (32, 36), (36, 42), (42, 47), (47, 50)]

# ---------------------------------------------------------------- generic helpers
class Cam:
    def __init__(s, z=1., px=0., py=0., sx=0., sy=0.): s.z, s.px, s.py, s.sx, s.sy = z, px, py, sx, sy
def w2s(cam, wx, wy, d):
    z = 1 + (cam.z - 1) * d
    return 540 + (wx - 540 - cam.px * d) * z + cam.sx, 960 + (wy - 960 - cam.py * d) * z + cam.sy, z

def comp(canvas, img, x, y):
    x = int(round(x)); y = int(round(y)); w, h = img.size
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    if (x0, y0, x1, y1) != (x, y, x + w, y + h): img = img.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    canvas.alpha_composite(img, (x0, y0))

def with_alpha(img, a):
    if a >= 0.999: return img
    r, g, b, al = img.split()
    al = al.point([int(i * a) for i in range(256)])
    return Image.merge('RGBA', (r, g, b, al))

def put(canvas, spr, wx, wy, cam=None, d=1., scale=1., alpha=1., ax=.5, ay=1., ss=1):
    if alpha <= 0.004: return
    if cam is None: sx, sy, z = wx, wy, 1.
    else: sx, sy, z = w2s(cam, wx, wy, d)
    k = scale * z / ss
    w = max(1, int(round(spr.size[0] * k))); h = max(1, int(round(spr.size[1] * k)))
    im = spr if (w, h) == spr.size else spr.resize((w, h), Image.LANCZOS)
    comp(canvas, with_alpha(im, alpha), sx - ax * w, sy - ay * h)

def bg_view(bg, cam, d):
    bw, bh = bg.size
    z = 1 + (cam.z - 1) * d
    a = 1 / z
    c = bw / 2 - 540 / z + cam.px * d - cam.sx / z
    f = bh / 2 - 960 / z + cam.py * d - cam.sy / z
    return bg.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), Image.BICUBIC)

def grad_v(w, h, stops):  # stops [(pos0..1, (r,g,b))]
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3), np.float32)
    ps = [s[0] for s in stops]
    for c in range(3):
        out[:, 0, c] = np.interp(ys[:, 0], ps, [s[1][c] for s in stops])
    return np.repeat(out, w, axis=1)

def lowfreq_noise(w, h, cell, seed, amp):
    rng = np.random.RandomState(seed)
    n = rng.rand(h // cell + 2, w // cell + 2).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return (np.asarray(im, np.float32) / 255 - 0.5) * 2 * amp

def to_img(arr): return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- figures
def _std_shape(d, cx, h, S, col, ox=0, oy=0):
    def P(x, y): return (cx + x * h * S + ox, y * h * S + oy)
    def E(x0, y0, x1, y1): a = P(x0, y0); b = P(x1, y1); d.ellipse([a[0], a[1], b[0], b[1]], fill=col)
    E(-0.085, 0.02, 0.085, 0.19)
    d.polygon([P(-0.045, 0.16), P(0.045, 0.16), P(0.055, 0.23), P(-0.055, 0.23)], fill=col)
    E(-0.16, 0.2, 0.16, 0.34)
    d.polygon([P(-0.16, 0.27), P(0.16, 0.27), P(0.205, 0.997), P(-0.205, 0.997)], fill=col)

def mk_standing(h, body=NAVY, rim=GOLDB, rimw=3, S=4):
    w = int(h * 0.48)
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    _std_shape(d, w * S / 2, h, S, rim + (255,), rimw * S, -rimw * S * .5)
    _std_shape(d, w * S / 2, h, S, body + (255,))
    return im.resize((w, h), Image.LANCZOS)

def mk_pair(h, sep, arms, body=NAVY, rim=GOLDB, rimw=3, S=4):
    w = int(sep + h * 0.48)
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cl, cr = (w / 2 - sep / 2) * S, (w / 2 + sep / 2) * S
    def armpoly(col, ox, oy):
        for c0, sgn in ((cl, 1), (cr, -1)):
            x0, y0 = c0 + sgn * 0.11 * h * S, 0.30 * h * S
            x1, y1 = w / 2 * S - sgn * 0.02 * h * S, 0.50 * h * S
            dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L; r = 0.035 * h * S
            d.polygon([(x0 + nx * r + ox, y0 + ny * r + oy), (x1 + nx * r * .8 + ox, y1 + ny * r * .8 + oy),
                       (x1 - nx * r * .8 + ox, y1 - ny * r * .8 + oy), (x0 - nx * r + ox, y0 - ny * r + oy)], fill=col)
        rr = 0.042 * h * S; cx, cy = w / 2 * S + ox, 0.5 * h * S + oy
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
    for col, ox, oy in ((rim + (255,), rimw * S, -rimw * S * .5), (body + (255,), 0, 0)):
        _std_shape(d, cl, h, S, col, ox, oy); _std_shape(d, cr, h, S, col, ox, oy)
        if arms: armpoly(col, ox, oy)
    return im.resize((w, h), Image.LANCZOS)

def mk_seated(h, body=(8, 14, 25), rim=GOLDB, rimw=2, S=4):
    w = int(h * 0.56)
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def shape(col, ox, oy):
        cx = w * S / 2
        def P(x, y): return (cx + x * h * S + ox, y * h * S + oy)
        def E(x0, y0, x1, y1): a = P(x0, y0); b = P(x1, y1); d.ellipse([a[0], a[1], b[0], b[1]], fill=col)
        E(-0.1, 0.03, 0.1, 0.24)
        d.polygon([P(-0.05, 0.2), P(0.05, 0.2), P(0.06, 0.29), P(-0.06, 0.29)], fill=col)
        E(-0.23, 0.26, 0.23, 0.48)
        d.rectangle([P(-0.225, 0.37), P(0.225, 1.0)], fill=col)
    shape(rim + (255,), rimw * S, -rimw * S * .6); shape(body + (255,), 0, 0)
    return im.resize((w, h), Image.LANCZOS)

def mk_kneel(h, body=NAVY, rim=GOLDB, rimw=4, S=4):
    w = int(h * 0.8)
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def shape(col, ox, oy):
        def P(x, y): return (x * h * S + ox, y * h * S + oy)
        d.rounded_rectangle([P(0.06, 0.87), P(0.56, 0.995)], radius=0.05 * h * S, fill=col)
        d.polygon([P(0.10, 0.95), P(0.11, 0.62), P(0.20, 0.42), P(0.36, 0.33), P(0.50, 0.36), P(0.52, 0.50),
                   P(0.44, 0.70), P(0.48, 0.95)], fill=col)
        a = P(0.42, 0.17); b = P(0.59, 0.34); d.ellipse([a[0], a[1], b[0], b[1]], fill=col)
        d.polygon([P(0.42, 0.42), P(0.58, 0.40), P(0.66, 0.30), P(0.70, 0.31), P(0.67, 0.42), P(0.50, 0.52)], fill=col)
    shape(rim + (255,), rimw * S, -rimw * S * .6); shape(body + (255,), 0, 0)
    return im.resize((w, h), Image.LANCZOS)

def mk_pew(hi=False, S=4):
    w, h = 430, 150
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([22 * S, 100 * S, 42 * S, h * S], fill=(8, 14, 25, 255))
    d.rectangle([388 * S, 100 * S, 408 * S, h * S], fill=(8, 14, 25, 255))
    d.rounded_rectangle([0, 6 * S, w * S, 108 * S], radius=12 * S, fill=(10, 17, 30, 255))
    d.rounded_rectangle([-2 * S, 0, (w + 2) * S, 16 * S], radius=8 * S, fill=(24, 38, 58, 255))
    gc = GOLDB + (255,) if hi else (120, 94, 50, 255)
    d.rounded_rectangle([4 * S, 0, (w - 4) * S, 4 * S], radius=2 * S, fill=gc)
    for k in range(3):
        x = (90 + k * 125) * S
        d.line([(x, 30 * S), (x, 96 * S)], fill=(20, 32, 50, 255), width=2 * S)
    out = im.resize((w, h), Image.LANCZOS)
    if hi:
        g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.rounded_rectangle([0, 0, w, 12], radius=6, fill=GOLDB + (200,))
        g = g.filter(ImageFilter.GaussianBlur(8))
        out = Image.alpha_composite(g, out)
    return out

def stone_block(bw, bh, seed, label=None, top_band=18, lsize=44):
    rng = np.random.RandomState(seed)
    arr = grad_v(bw, bh, [(0, (222, 212, 190)), (1, (184, 170, 142))])
    arr += lowfreq_noise(bw, bh, 18, seed, 7)[..., None]
    arr += rng.normal(0, 3.5, (bh, bw, 1)).astype(np.float32)
    arr[:top_band] = arr[:top_band] * 0.4 + np.array([238, 230, 212], np.float32) * 0.6
    arr[top_band:top_band + 3] *= 0.82
    im = to_img(arr).convert('RGBA'); d = ImageDraw.Draw(im)
    for _ in range(4):
        x = rng.randint(20, bw - 20); y = rng.randint(top_band + 20, bh - 10)
        pts = [(x, y)]
        for k in range(5):
            x += rng.randint(-14, 15); y += rng.randint(6, 20); pts.append((x, y))
        d.line(pts, fill=(150, 136, 110, 160), width=2)
    d.rectangle([0, 0, bw - 1, bh - 1], outline=GOLD + (255,), width=3)
    if label:
        f = font(CINZEL, lsize, 800)
        tw = tlen(label, f, 4)
        x = (bw - tw) / 2; y = top_band + 26
        dtext(d, (x + 2, y + 2), label, f, (120, 104, 78, 255), 4)
        dtext(d, (x, y), label, f, GOLD + (255,), 4)
    return im

# ---------------------------------------------------------------- rich text
def rich_sprite(words, f, maxw, line_h, ss=2, align='center', pad=30, halo=None, breaks=()):
    """words: list of (text, rgba, key). returns (img@ss, boxes in 1x coords relative to img/ss, keymask)"""
    space = f.getlength(' ')
    lines, cur, cw = [], [], 0
    for i, wd in enumerate(words):
        wl = f.getlength(wd[0])
        if cur and (cw + space + wl > maxw * ss or i in breaks):
            lines.append(cur); cur, cw = [], 0
        cur.append((i, wd, wl)); cw += (space if len(cur) > 1 else 0) + wl
    if cur: lines.append(cur)
    widths = [sum(x[2] for x in l) + space * (len(l) - 1) for l in lines]
    P = pad * ss
    Wd = int(max(widths)) + 2 * P; Hd = int(line_h * ss * (len(lines) - 1) + f.size * 1.25) + 2 * P
    img = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    km = Image.new('L', (Wd, Hd), 0); kd = ImageDraw.Draw(km)
    boxes = {}
    for li, l in enumerate(lines):
        x = P + ((Wd - 2 * P - widths[li]) / 2 if align == 'center' else 0)
        y = P + li * line_h * ss
        for (i, wd, wl) in l:
            d.text((x, y), wd[0], font=f, fill=wd[1])
            if wd[2]: kd.text((x, y), wd[0], font=f, fill=255)
            boxes[i] = (x / ss, y / ss, wl / ss, f.size / ss)
            x += wl + space
    if halo is not None:
        a = img.split()[3].filter(ImageFilter.GaussianBlur(halo[1] * ss))
        a = a.point([min(255, int(v * halo[2])) for v in range(256)])
        hl = Image.new('RGBA', img.size, halo[0] + (0,)); hl.putalpha(a)
        img = Image.alpha_composite(hl, img)
    return img, boxes, km

# ---------------------------------------------------------------- assets
A = {}
def build_assets():
    # vignette & grain
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - 540) / 540) ** 2 * 0.55 + ((yy - 960) / 960) ** 2 * 0.95)
    A['vig'] = np.clip(1 - 0.62 * np.clip(r - 0.42, 0, None) ** 1.6, 0.25, 1).astype(np.float32)
    rng = np.random.RandomState(7)
    A['grain'] = [rng.normal(0, 1, (H, W)).astype(np.float32) for _ in range(10)]
    A['yy'], A['xx'] = yy, xx

    BW, BH = 1300, 2310  # world (540,960) at center; world = u - 110, v - 195
    # ---- hall
    hall = grad_v(BW, BH, [(0, (8, 14, 25)), (0.35, (16, 30, 50)), (0.52, (19, 34, 55)), (0.5201, (22, 38, 60)),
                           (1, (10, 18, 30))])
    hall += lowfreq_noise(BW, BH, 40, 3, 4)[..., None]
    him = to_img(hall).convert('RGBA'); d = ImageDraw.Draw(him)
    glow = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for wx in (250, 830):
        u = wx + 110
        x0, x1, y0, y1 = u - 75, u + 75, 440 + 195, 840 + 195
        gd.rectangle([x0 - 30, y0 - 30, x1 + 30, y1 + 30], fill=GOLDB + (90,))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    him = Image.alpha_composite(him, glow); d = ImageDraw.Draw(him)
    for wx in (250, 830):
        u = wx + 110
        x0, x1, y0, y1 = u - 75, u + 75, 440 + 195, 840 + 195
        win = Image.new('RGBA', (150, y1 - y0), (0, 0, 0, 0))
        wa = grad_v(150, y1 - y0, [(0, (250, 226, 170)), (1, (150, 110, 55))])
        m = Image.new('L', (150 * 4, (y1 - y0) * 4), 0); md = ImageDraw.Draw(m)
        md.rectangle([0, 75 * 4, 150 * 4, (y1 - y0) * 4], fill=255); md.ellipse([0, 0, 150 * 4, 150 * 4], fill=255)
        m = m.resize((150, y1 - y0), Image.LANCZOS)
        wi = to_img(wa).convert('RGBA'); wi.putalpha(m.point(lambda v: int(v * 0.6)))
        wd = ImageDraw.Draw(wi)
        wd.line([(75, 0), (75, y1 - y0)], fill=(14, 26, 43, 255), width=7)
        for yy_ in range(130, y1 - y0, 110): wd.line([(0, yy_), (150, yy_)], fill=(14, 26, 43, 255), width=5)
        him.alpha_composite(wi, (x0, y0))
    for wx in (40, 540, 1040):
        u = wx + 110
        d.rectangle([u - 40, 120 + 195, u + 40, 1000 + 195], fill=(20, 35, 56, 255))
        d.line([(u - 40, 120 + 195), (u - 40, 1000 + 195)], fill=(80, 66, 42, 255), width=2)
        d.line([(u + 40, 120 + 195), (u + 40, 1000 + 195)], fill=(80, 66, 42, 255), width=2)
    d.line([(0, 1000 + 195), (BW, 1000 + 195)], fill=(90, 72, 40, 255), width=3)
    for k in range(-8, 9):
        d.line([(540 + 110 + k * 30, 1195), (540 + 110 + k * 260, BH)], fill=(40, 46, 52, 255), width=2)
    A['hall'] = him.convert('RGB')
    # hall rays (world sprite, L)
    rays = Image.new('L', (BW, BH), 0); rd = ImageDraw.Draw(rays)
    for wx, inten in ((250, 120), (830, 95)):
        u = wx + 110
        rd.polygon([(u - 70, 600 + 195), (u + 80, 570 + 195), (u + 420, 2000 + 195), (u + 60, 2000 + 195)], fill=inten)
        rd.polygon([(u - 20, 560 + 195), (u + 30, 560 + 195), (u + 230, 2000 + 195), (u + 120, 2000 + 195)], fill=inten + 60)
    A['hall_rays'] = rays.filter(ImageFilter.GaussianBlur(28))

    # ---- parchment
    par = np.ones((BH, BW, 3), np.float32) * np.array(CREAM, np.float32)
    par += lowfreq_noise(BW, BH, 60, 11, 5)[..., None] * np.array([1, 1, 1.4], np.float32)
    par += lowfreq_noise(BW, BH, 14, 12, 2.5)[..., None]
    yy2, xx2 = np.mgrid[0:BH, 0:BW].astype(np.float32)
    ed = np.sqrt(((xx2 - BW / 2) / (BW / 2)) ** 2 + ((yy2 - BH / 2) / (BH / 2)) ** 2)
    par -= (np.clip(ed - 0.6, 0, None) ** 1.5 * 40)[..., None] * np.array([0.6, 0.8, 1.2], np.float32)
    A['paper'] = to_img(par).convert('RGB')
    pim = A['paper'].convert('RGBA')
    vtxt = [("15", "Por tanto, si tu hermano peca contra ti, ve y repréndele estando tú y él solos; si te oyere, has ganado a tu hermano."),
            ("16", "Mas si no te oyere, toma aún contigo a uno o dos, para que en boca de dos o tres testigos conste toda palabra."),
            ("17", "Si no los oyere a ellos, dilo a la iglesia; y si no oyere a la iglesia, tenle por gentil y publicano."),
            ("18", "De cierto os digo que todo lo que atéis en la tierra, será atado en el cielo; y todo lo que desatéis en la tierra, será desatado en el cielo."),
            ("19", "Otra vez os digo, que si dos de vosotros se pusieren de acuerdo en la tierra acerca de cualquiera cosa que pidieren, les será hecho por mi Padre que está en los cielos."),
            ("20", "Porque donde están dos o tres congregados en mi nombre, allí estoy yo en medio de ellos.")]
    words = []
    for n, tx in vtxt:
        words.append((n, (154, 116, 50, 70), False))
        words += [(w, (154, 116, 50, 46), False) for w in tx.split()]
    timg, _, _ = rich_sprite(words, font(CORMI, 88, 500), 1060, 58, ss=2, align='left', pad=0)
    timg = timg.resize((timg.size[0] // 2, timg.size[1] // 2), Image.LANCZOS)
    pim.alpha_composite(timg, (120, 330))
    A['parch'] = pim.convert('RGB')

    # ---- dawn
    dawn = grad_v(BW, BH, [(0, (10, 20, 36)), (0.25, (16, 30, 52)), (0.45, (48, 52, 76)), (0.56, (150, 108, 86)),
                           (0.66, (232, 170, 96)), (0.72, (246, 205, 140)), (1, (120, 80, 50))])
    cx, cy = 540 + 110, 1400 + 195
    rr = np.sqrt((xx2 - cx) ** 2 + ((yy2 - cy) * 1.3) ** 2)
    dawn += (np.exp(-rr / 380) * 90)[..., None] * np.array([1, 0.78, 0.45], np.float32)
    A['dawn'] = to_img(dawn).convert('RGB')
    def hill(w, h, base, amps, col, rim, seed):
        S = 2
        im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        xs = np.linspace(0, w, 200)
        ys = base + sum(a * np.sin(xs / p + ph) for a, p, ph in amps)
        pts = [(x * S, y * S) for x, y in zip(xs, ys)]
        d.polygon(pts + [(w * S, h * S), (0, h * S)], fill=rim + (255,))
        d.polygon([(x, y + 4 * S) for x, y in pts] + [(w * S, h * S), (0, h * S)], fill=col + (255,))
        return im.resize((w, h), Image.LANCZOS)
    A['hill_far'] = hill(1700, 900, 120, [(40, 160, 0.3), (22, 70, 1.2)], (38, 40, 58), (150, 110, 70), 1)
    A['hill_near'] = hill(1700, 900, 160, [(50, 260, 2.2), (14, 90, 0.4)], (12, 22, 38), (230, 180, 110), 2)
    sun = Image.new('RGBA', (400, 400), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    sd.ellipse([60, 60, 340, 340], fill=(255, 220, 150, 120)); sun = sun.filter(ImageFilter.GaussianBlur(45))
    sd = ImageDraw.Draw(sun); sd.ellipse([135, 135, 265, 265], fill=(255, 240, 205, 255))
    A['sun'] = sun

    # ---- question bg
    rq = np.sqrt(((A['xx'] - 540) / 700) ** 2 + ((A['yy'] - 900) / 1100) ** 2)
    q = np.array([26, 44, 70], np.float32) * (1 - np.clip(rq, 0, 1))[..., None] + np.array([7, 13, 24], np.float32) * np.clip(rq, 0, 1)[..., None]
    A['qbg'] = to_img(q).convert('RGB').resize((BW, BH), Image.BICUBIC)
    sp = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sp)
    sd.polygon([(470, -50), (610, -50), (980, 1500), (100, 1500)], fill=110)
    sd.polygon([(520, -50), (560, -50), (700, 1500), (380, 1500)], fill=90)
    A['qrays'] = np.asarray(sp.filter(ImageFilter.GaussianBlur(45)), np.float32) / 255

    # ---- cream page (S6)
    A['cream'] = A['paper']
    # book outline halves
    def book(S=4, w=1000, h=640, lw=9):
        im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        def bez(p0, p1, p2, n=60):
            return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                     (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]
        c = w / 2
        for sgn in (-1, 1):
            top = bez((c, 90), (c + sgn * 220, -10), (c + sgn * 470, 60))
            bot = bez((c + sgn * 470, 560), (c + sgn * 220, 500), (c, 620))
            pts = top + [(c + sgn * 470, 560)] + bot
            d.line([(x * S, y * S) for x, y in pts], fill=GOLD + (255,), width=lw * S, joint='curve')
        d.line([(c * S, 90 * S), (c * S, 620 * S)], fill=GOLD + (255,), width=lw * S)
        bx = c + 90
        d.line([(bx * S, 40 * S), (bx * S, 210 * S), ((bx + 26) * S, 180 * S), ((bx + 52) * S, 210 * S), ((bx + 52) * S, 30 * S)],
               fill=GOLD + (255,), width=lw * S, joint='curve')
        im = im.resize((w, h), Image.LANCZOS)
        return im
    bk = book()
    A['book'] = bk
    A['book_L'] = bk.crop((0, 0, 500, bk.size[1])); A['book_R'] = bk.crop((500, 0, bk.size[0], bk.size[1]))

    # ---- giant word
    f = font(CINZEL, 330, 800)
    tw = int(tlen('TESTIGOS', f, 20)) + 200
    gm = Image.new('L', (tw, 520), 0); dtext(ImageDraw.Draw(gm), (100, 60), 'TESTIGOS', f, 255, 20)
    gm = gm.filter(ImageFilter.GaussianBlur(13))
    for name, col, a in (('giant_d', GOLDB, 0.11), ('giant_c', NAVY, 0.065)):
        g = Image.new('RGBA', gm.size, col + (0,)); g.putalpha(gm.point(lambda v, a=a: int(v * a))); A[name] = g

    # ---- dots
    def dot(r, col, blur):
        s = int(r * 2 + blur * 6 + 4)
        im = Image.new('RGBA', (s, s), col + (0,)); m = Image.new('L', (s, s), 0)
        ImageDraw.Draw(m).ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=255)
        if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
        im.putalpha(m); return im
    A['dots'] = {}
    for mode, col in (('d', (240, 205, 130)), ('c', (170, 128, 55))):
        A['dots'][mode] = [dot(1.6, col, 0.6), dot(3, col, 1.2), dot(9, col, 6)]
    A['gdot'] = dot(4, GOLD, 0.5); A['gdotb'] = dot(4, GOLDB, 0.5)
    shadow = Image.new('RGBA', (200, 50), (60, 45, 20, 0)); m = Image.new('L', (200, 50), 0)
    ImageDraw.Draw(m).ellipse([20, 15, 180, 35], fill=110); shadow.putalpha(m.filter(ImageFilter.GaussianBlur(6)))
    A['shadow'] = shadow
    gl = Image.new('RGBA', (500, 500), GOLDB + (0,)); m = Image.new('L', (500, 500), 0)
    ImageDraw.Draw(m).ellipse([100, 100, 400, 400], fill=150); gl.putalpha(m.filter(ImageFilter.GaussianBlur(60)))
    A['glow'] = gl

    # ---- figures
    A['pew'] = mk_pew(False); A['pew_hi'] = mk_pew(True)
    A['seated'] = mk_seated(250)
    A['figA'] = mk_standing(230); A['figW'] = mk_standing(220, body=GOLD, rim=(240, 214, 150), rimw=3)
    A['figG'] = mk_standing(170, rimw=2); A['figG2'] = mk_standing(150, body=(40, 52, 70), rimw=2)
    A['pair0'] = mk_pair(230, 150, False); A['pair1'] = mk_pair(230, 150, True)
    A['kneel'] = mk_kneel(300, body=(10, 18, 32), rim=(250, 200, 120), rimw=4)

    # ---- steps
    A['step1'] = stone_block(400, 260, 1, 'A SOLAS')
    A['step2'] = stone_block(300, 470, 2, 'TESTIGOS', lsize=38)
    A['step3'] = stone_block(290, 680, 3, 'IGLESIA', lsize=40)
    band = grad_v(2000, 700, [(0, (236, 228, 210)), (1, (214, 202, 178))])
    bim = to_img(band).convert('RGBA'); bd = ImageDraw.Draw(bim)
    bd.rectangle([0, 0, 2000, 4], fill=GOLD + (255,))
    A['ground'] = bim

    # ---- hook title
    f1 = font(CORM, 104 * 2, 400); f2 = font(CINZEL, 86 * 2, 800)
    l1 = 'Los «dos o tres»'; l2 = 'NO SON LA ASISTENCIA'
    w2 = tlen(l2, f2, 4)
    if w2 > 990 * 2: f2 = font(CINZEL, int(86 * 2 * 990 * 2 / w2), 800); w2 = tlen(l2, f2, 4)
    w1 = tlen(l1, f1)
    TW, TH = int(max(w1, w2)) + 160, 520
    tim = Image.new('RGBA', (TW, TH), (0, 0, 0, 0)); td = ImageDraw.Draw(tim)
    td.text(((TW - w1) / 2, 40), l1, font=f1, fill=CREAM + (255,))
    gmask = Image.new('L', (TW, TH), 0); dtext(ImageDraw.Draw(gmask), ((TW - w2) / 2, 290), l2, f2, 255, 4)
    gglow = Image.new('RGBA', (TW, TH), GOLDB + (0,)); gglow.putalpha(gmask.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.75)))
    sh = Image.new('RGBA', (TW, TH), (0, 0, 0, 0)); sh.putalpha(tim.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.8)))
    gfill = Image.new('RGBA', (TW, TH), GOLDB + (255,)); gfill.putalpha(gmask)
    t2 = Image.alpha_composite(sh, gglow); t2 = Image.alpha_composite(t2, tim); t2 = Image.alpha_composite(t2, gfill)
    td2 = ImageDraw.Draw(t2)
    td2.line([(TW / 2 - 160, 262), (TW / 2 + 160, 262)], fill=GOLDB + (200,), width=4)
    A['title'] = t2

    # ---- cite card MATEO 18
    cw_, ch_ = 1000 * 2, 330 * 2
    cim = Image.new('RGBA', (cw_, ch_), (0, 0, 0, 0)); cd = ImageDraw.Draw(cim)
    fa = font(CINZEL, 130 * 2, 800); fb = font(CINZEL, 44 * 2, 600)
    ta, tb = 'MATEO 18', 'VERSÍCULOS 15 AL 20'
    wa = tlen(ta, fa, 8); wb = tlen(tb, fb, 10)
    halo = Image.new('L', (cw_, ch_), 0); hd = ImageDraw.Draw(halo)
    dtext(hd, ((cw_ - wa) / 2, 20), ta, fa, 255, 8); dtext(hd, ((cw_ - wb) / 2, 400), tb, fb, 255, 10)
    hl = Image.new('RGBA', (cw_, ch_), CREAM + (0,)); hl.putalpha(halo.filter(ImageFilter.GaussianBlur(20)))
    cim = Image.alpha_composite(cim, hl); cd = ImageDraw.Draw(cim)
    dtext(cd, ((cw_ - wa) / 2, 20), ta, fa, GOLD + (255,), 8)
    cd.line([(cw_ / 2 - 420, 350), (cw_ / 2 - 60, 350)], fill=GOLD + (255,), width=5)
    cd.line([(cw_ / 2 + 60, 350), (cw_ / 2 + 420, 350)], fill=GOLD + (255,), width=5)
    cd.ellipse([cw_ / 2 - 12, 338, cw_ / 2 + 12, 362], fill=GOLD + (255,))
    dtext(cd, ((cw_ - wb) / 2, 400), tb, fb, NAVY + (255,), 10)
    A['card'] = cim

    # ---- verse 18:16 (left block)
    f = font(CORM, 52 * 2, 600)
    ws = [(w, NAVY + (255,), False) for w in '…para que en boca de'.split()]
    ws += [(w, GOLD + (255,), True) for w in ['dos', 'o', 'tres', 'testigos']]
    ws += [(w, NAVY + (255,), False) for w in 'conste toda palabra.'.split()]
    vim, _, _ = rich_sprite(ws, f, 540, 60, ss=2, align='left', pad=24, halo=(CREAM, 10, 2.2))
    fc = font(CINZEL, 40 * 2, 700)
    out = Image.new('RGBA', (vim.size[0], vim.size[1] + 110), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    dtext(od, (48, 24), 'MATEO 18:16', fc, GOLD + (255,), 6)
    od.line([(48, 120), (48 + 260, 120)], fill=GOLD + (255,), width=4)
    out.alpha_composite(vim, (0, 110))
    A['v1816'] = out

    # ---- slab 18:20
    SW, SH = 960, 400
    slab = stone_block(SW, SH, 9, None, top_band=16).resize((SW * 2, SH * 2), Image.BICUBIC)
    sd = ImageDraw.Draw(slab)
    sd.rectangle([0, 0, SW * 2 - 1, SH * 2 - 1], outline=GOLD + (255,), width=6)
    fcit = font(CINZEL, 40 * 2, 800)
    cit = 'MATEO 18:20'; wc = tlen(cit, fcit, 8)
    dtext(sd, ((SW * 2 - wc) / 2, 44), cit, fcit, GOLD + (255,), 8)
    f = font(CORM, 54 * 2, 700)
    txt = 'Porque donde están dos o tres congregados en mi nombre, allí estoy yo en medio de ellos.'.split()
    ws = [(w, NAVY + (255,), False) for w in txt]
    for k in (3, 4, 5): ws[k] = (txt[k], NAVY + (255,), True)
    vim, boxes, _ = rich_sprite(ws, f, 880, 66, ss=2, align='center', pad=0, breaks={6})
    ox = (SW * 2 - vim.size[0]) // 2; oy = 230
    slab.alpha_composite(vim, (ox, oy))
    # annotation layer
    ann = Image.new('RGBA', slab.size, (0, 0, 0, 0)); ad = ImageDraw.Draw(ann)
    bx0 = boxes[3][0] * 2 + ox; bx1 = (boxes[5][0] + boxes[5][2]) * 2 + ox; by = boxes[3][1] * 2 + oy
    hl = Image.new('RGBA', slab.size, (0, 0, 0, 0)); hld = ImageDraw.Draw(hl)
    hld.rounded_rectangle([bx0 - 14, by + 18, bx1 + 14, by + 122], radius=16, fill=GOLDB + (110,))
    ann = Image.alpha_composite(ann, hl); ad = ImageDraw.Draw(ann)
    ad.line([(bx0 - 6, by + 128), (bx1 + 6, by + 128)], fill=GOLD + (255,), width=7)
    fa = font(CORMI, 58 * 2, 700)
    ta = 'testigos'; wa = fa.getlength(ta)
    axc = (bx0 + bx1) / 2
    am = Image.new('L', slab.size, 0); ImageDraw.Draw(am).text((axc - wa / 2, by - 112), ta, font=fa, fill=255)
    gl2 = Image.new('RGBA', slab.size, (255, 250, 235, 0)); gl2.putalpha(am.filter(ImageFilter.GaussianBlur(10)))
    ann = Image.alpha_composite(ann, gl2); ad = ImageDraw.Draw(ann)
    ad.text((axc - wa / 2, by - 112), ta, font=fa, fill=GOLD + (255,))
    ad.polygon([(axc - 16, by + 12), (axc + 16, by + 12), (axc, by - 6)], fill=GOLD + (255,))
    A['slab'] = slab; A['slab_ann'] = ann

    # ---- verse 28:20
    f = font(CORM, 62 * 2, 600)
    txt = '…he aquí yo estoy con vosotros todos los días, hasta el fin del mundo.'.split()
    ws = [(w, CREAM + (255,), False) for w in txt]
    for k in (6, 7, 8): ws[k] = (txt[k], GOLDB + (255,), True)
    vim, _, km = rich_sprite(ws, f, 900, 72, ss=2, align='center', pad=40, halo=((5, 10, 20), 12, 1.6), breaks={6, 9})
    fc = font(CINZEL, 44 * 2, 700); cit = 'MATEO 28:20'; wc = tlen(cit, fc, 8)
    out = Image.new('RGBA', (max(vim.size[0], int(wc) + 100), vim.size[1] + 140), (0, 0, 0, 0)); od = ImageDraw.Draw(out)
    dtext(od, ((out.size[0] - wc) / 2, 20), cit, fc, GOLDB + (255,), 8)
    od.line([(out.size[0] / 2 - 140, 128), (out.size[0] / 2 + 140, 128)], fill=GOLDB + (220,), width=4)
    out.alpha_composite(vim, ((out.size[0] - vim.size[0]) // 2, 140))
    kg = Image.new('L', out.size, 0); kg.paste(km, ((out.size[0] - vim.size[0]) // 2, 140))
    glow = Image.new('RGBA', out.size, GOLDB + (0,)); glow.putalpha(kg.filter(ImageFilter.GaussianBlur(22)).point(lambda v: min(255, v * 2)))
    A['v2820'] = out; A['v2820_glow'] = glow
    f = font(CORMI, 46 * 2, 600)
    cap, _, _ = rich_sprite([(w, (246, 232, 205, 255), False) for w in 'Solo o en grupo pequeño: Él está contigo.'.split()],
                            f, 1000, 50, ss=2, pad=30, halo=((5, 10, 20), 10, 1.5))
    A['cap'] = cap

# ---------------------------------------------------------------- word layouts (subtitles & big center text)
_wcache = {}
def word_sprite(i, size, mode, weight=900):
    k = (i, size, mode, weight)
    if k in _wcache: return _wcache[k]
    f = font(MONT, size * 2, weight)
    key = i in KEYS
    if mode == 'd':
        col = GOLDB if key else WHITE; halo = (0, 0, 0); ha = 2.0
    else:
        col = GOLD if key else NAVY; halo = CREAM; ha = 2.6
    txt = TOK[i]
    w = f.getlength(txt); P = 30
    im = Image.new('RGBA', (int(w) + 2 * P, int(size * 2 * 1.3) + 2 * P), (0, 0, 0, 0))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).text((P, P), txt, font=f, fill=255)
    hl = Image.new('RGBA', im.size, halo + (0,)); hl.putalpha(m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * ha))))
    fill = Image.new('RGBA', im.size, col + (255,)); fill.putalpha(m)
    im = Image.alpha_composite(hl, fill)
    _wcache[k] = (im, P)
    return _wcache[k]

_lcache = {}
def layout(idx, size, maxw, lh, top=None, cy=None, breaks=()):
    k = (tuple(idx), size, top, cy, tuple(breaks))
    if k in _lcache: return _lcache[k]
    f = font(MONT, size, 900); sp = f.getlength(' ')
    lines, cur, cw = [], [], 0
    for i in idx:
        wl = f.getlength(TOK[i])
        if cur and (cw + sp + wl > maxw or i in breaks): lines.append(cur); cur, cw = [], 0
        cur.append((i, wl)); cw += (sp if len(cur) > 1 else 0) + wl
    if cur: lines.append(cur)
    y0 = top if top is not None else cy - lh * len(lines) / 2
    pos = []
    for li, l in enumerate(lines):
        tw = sum(x[1] for x in l) + sp * (len(l) - 1)
        x = 540 - tw / 2
        for i, wl in l:
            pos.append((i, x + wl / 2, y0 + li * lh + lh / 2)); x += wl + sp
    _lcache[k] = pos
    return pos

def draw_words(canvas, pos, size, t, dk, alpha=1., dim=0.28, popk=0.14, pop_t=0.14):
    for i, cx, cy in pos:
        st = WS[i] - 0.04
        p = seg(t, st, st + pop_t)
        a = (dim + (1 - dim) * p) if dim > 0 else p
        if a <= 0.003: continue
        sc = 1 + popk * (1 - eout(p)) if p > 0 else 1
        for mode, wgt in (('d', dk), ('c', 1 - dk)):
            if wgt <= 0.01: continue
            im, P = word_sprite(i, size, mode)
            w = im.size[0] / 2 * sc; h = im.size[1] / 2 * sc
            spr = im.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
            comp(canvas, with_alpha(spr, a * wgt * alpha), cx - w / 2, cy - h / 2 + (size * 0.08))

# ---------------------------------------------------------------- scenes
def finish(img, rays=None, strength=0., col=GOLDB, mode='screen'):
    arr = np.asarray(img.convert('RGB'), np.float32)
    if rays is not None and strength > 0:
        r = (rays * strength)[..., None]
        c = np.array(col, np.float32) / 255
        if mode == 'screen': arr = 255 - (255 - arr) * (1 - r * c)
        else: arr = arr * (1 - r) + np.array(col, np.float32) * r
    return arr

T_FREEZE, T_FREEZE_END = 4.74, 5.04
def s1_tv(t): return t if t < T_FREEZE else max(T_FREEZE, t - (T_FREEZE_END - T_FREEZE))

def scene1(t):
    tv = s1_tv(t)
    z = 1.0 + 0.10 * sm(tv / 4.74) + 0.06 * ss_(tv, 4.0, 4.74) + 0.05 * ss_(tv, 4.74, 5.6)
    cam = Cam(z, lerp(-25, 25, clamp(tv / 5.6)), -15 * sm(tv / 5.6))
    img = bg_view(A['hall'], cam, 0.35).convert('RGBA')
    put(img, A['giant_d'], 540 + 140 * math.sin(tv * 0.35) - 40 * tv, 1080, cam, 0.5, ay=0.5)
    order = 0
    for k in range(6, -1, -1):
        d = 1.0 - 0.07 * k; s = 1 / (1 + 0.55 * k); y = 1020 + 680 * s
        for side in (-1, 1):
            cx = 540 + side * 275 * s
            keep = (k == 2 and side == -1)
            if keep:
                for j, dx in enumerate((-125, 0, 120)):
                    put(img, A['seated'], cx + dx * s, y - 30 * s + (6 * s if j == 1 else 0), cam, d, scale=s * (1.0 if j != 1 else 0.93))
                put(img, A['pew'], cx, y, cam, d, scale=s)
                continue
            order += 1
            te = 5.04 + 0.035 * ((order * 7) % 13)
            a = 1 - seg(tv + 0.3 * (t >= T_FREEZE_END), te, te + 0.32) if t >= T_FREEZE_END else 1.0
            if a <= 0: continue
            hscan = bump(tv, 3.1 + 0.055 * order, 3.1 + 0.055 * order + 0.45)
            put(img, A['pew'], cx, y - (1 - a) * 30 * s, cam, d, scale=s, alpha=a)
            if hscan > 0: put(img, A['pew_hi'], cx, y, cam, d, scale=s, alpha=hscan * a)
            # erase particles
            if t >= T_FREEZE_END and te < t < te + 1.1:
                rng = np.random.RandomState(order)
                for p in range(10):
                    lt = t - te; px0 = cx + (rng.rand() - 0.5) * 400 * s; py0 = y - rng.rand() * 110 * s
                    put(img, A['dots']['d'][1], px0 + (rng.rand() - 0.5) * 60 * lt, py0 - (60 + rng.rand() * 120) * lt,
                        cam, d, alpha=clamp(1 - lt / 1.1), ay=0.5)
    ta = 1 - ss_(t, 5.2, 5.55)
    tsc = 1 + 0.035 * sm(tv / 4.74)
    put(img, A['title'], 540 - 8 * tv, 985 - 12 * tv, None, scale=0.86 * tsc, alpha=ta, ay=0.5, ss=2)
    rs = 0.45 + 0.4 * bump(tv, 1.6, 2.9) + 0.25 * bump(tv, 4.0, 4.74)
    rays = np.asarray(bg_view(A['hall_rays'], cam, 0.5), np.float32) / 255
    return finish(img, rays, rs)

THUDS = [9.8, 11.68, 13.56, 14.62]
def stairs(t):
    z = 1.06 + 0.04 * ss_(t, 5.55, 9.8) + 0.025 * ss_(t, 9.8, 14.44) - 0.235 * ss_(t, 14.4, 15.5)
    py = 150 - 90 * ss_(t, 14.4, 15.5)
    px = 30 * math.sin(t * 0.45) - 10
    sx = sy = 0
    for te in THUDS:
        if t > te:
            e = math.exp(-(t - te) * 13) * (7 if te != 14.62 else 3)
            sy += e * math.sin(2 * math.pi * 18 * (t - te)); sx += e * 0.5 * math.cos(2 * math.pi * 14 * (t - te))
    cam = Cam(z, px, py, sx, sy)
    img = bg_view(A['parch'], cam, 0.3).convert('RGBA')
    put(img, A['giant_c'], 540 - 120 * math.sin(t * 0.3) + 20 * t, 1180, cam, 0.5, ay=0.5)
    # cite card
    ca = ss_(t, 5.85, 6.25) * (1 - ss_(t, 9.0, 9.4))
    put(img, A['card'], 540, 830, cam, 0.9, scale=1 + 0.08 * (1 - eout(seg(t, 5.85, 6.4))) + 0.02 * seg(t, 6, 9.4), alpha=ca, ay=0.5, ss=2)
    # verse 18:16
    va = ss_(t, 11.7, 12.05) * (1 - ss_(t, 14.3, 14.6))
    put(img, A['v1816'], 40, 690 + 25 * (1 - eout(seg(t, 11.7, 12.2))), cam, 0.85, alpha=va, ax=0, ay=0, ss=2)
    # slab 18:20 with glow
    sa = ss_(t, 14.45, 14.9)
    if sa > 0:
        put(img, A['glow'], 540, 660, cam, 0.9, scale=3.2, alpha=sa * (0.55 + 0.25 * bump(t, 15.1, 16.3)), ay=0.5)
        put(img, A['slab'], 540, 440 - 50 * (1 - eout(seg(t, 14.45, 14.95))), cam, 0.9,
            scale=1 + 0.05 * (1 - eout(seg(t, 14.45, 14.95))), alpha=sa, ay=0, ss=2)
        aa = ss_(t, 15.1, 15.4)
        if aa > 0:
            put(img, A['slab_ann'], 540, 440, cam, 0.9, alpha=aa, ay=0, ss=2)
    # steps
    GROUND = 1700
    steps = [(A['step1'], 70, 1480, 9.8), (A['step2'], 470, 1270, 11.68), (A['step3'], 770, 1060, 13.56)]
    tops = []
    for spr, x0, top, ts in steps:
        r = eob(seg(t, ts, ts + 0.34)) if t > ts else 0
        ytop = GROUND - (GROUND - top) * r
        tops.append(ytop)
        if r > 0: put(img, spr, x0, ytop, cam, 1.0, ax=0, ay=0)
    # figures
    fa = ss_(t, 6.45, 6.8)
    def fig(spr, x, y, a=1., sc=1.):
        put(img, A['shadow'], x, y + 6, cam, 1.0, scale=sc * 0.7, alpha=a * 0.8, ay=0.5)
        put(img, spr, x, y, cam, 1.0, scale=sc, alpha=a)
    # A & B
    ax_ = 160 + 35 * ss_(t, 14.6, 15.15)
    wb = seg(t, 9.0, 9.75)
    bx_ = lerp(850, 360, sm(wb)) - 15 * ss_(t, 14.6, 15.15)
    bob = -7 * abs(math.sin(wb * math.pi * 5)) if 0 < wb < 1 else 0
    yA = tops[0]; yB = tops[0] if bx_ < 470 else GROUND
    if t < 15.15:
        fig(A['figA'], ax_, yA - 12 * (1 - fa), fa)
        fig(A['figA'], bx_, yB + bob - 12 * (1 - fa), fa)
    else:
        cx = (ax_ + bx_) / 2
        put(img, A['glow'], cx, yA - 110, cam, 1.0, scale=0.9, alpha=0.8 * ss_(t, 15.3, 15.7), ay=0.5)
        put(img, A['shadow'], cx, yA + 6, cam, 1.0, scale=1.3, alpha=0.8, ay=0.5)
        k = ss_(t, 15.2, 15.45)
        put(img, A['pair0'], cx, yA, cam, 1.0, alpha=1 - k * 0.0)
        put(img, A['pair1'], cx, yA, cam, 1.0, alpha=k)
    # arc between A & B
    if 7.5 < t < 9.6:
        n = 40; shown = int(n * eout(seg(t, 7.56, 8.7))); arca = 1 - ss_(t, 9.2, 9.6)
        for j in range(shown):
            u = j / (n - 1)
            x = lerp(215, 795, u); y = 1440 - 110 * math.sin(math.pi * u)
            put(img, A['gdot'], x, y, cam, 1.0, alpha=arca * (0.5 + 0.5 * (j % 2)), ay=0.5)
    # witnesses
    if t > 10.7:
        ww = seg(t, 10.76, 11.6)
        bobw = -6 * abs(math.sin(ww * math.pi * 6)) if ww < 1 else 0
        for x_end, x_st in ((560, 1150), (690, 1260)):
            x = lerp(x_st, x_end, eout(ww))
            y = tops[1] if t > 11.68 else GROUND
            fig(A['figW'], x, y + bobw, 1.0)
    # church group
    if t > 13.56:
        ga = ss_(t, 13.6, 13.95)
        for x, dy, spr in ((830, -14, 'figG2'), (930, -16, 'figG2'), (1020, -14, 'figG2'),
                           (800, 0, 'figG'), (880, 2, 'figG'), (965, 0, 'figG'), (1040, 3, 'figG')):
            put(img, A[spr], x, tops[2] + dy, cam, 1.0, alpha=ga)
    put(img, A['ground'], 540, GROUND, cam, 1.0, ay=0)
    return finish(img, None)

def stairs_rays():
    pass

def dawn(t):
    u = ss_(t, 16.1, 19.0)
    cam = Cam(1.0 + 0.09 * u, -20 + 40 * u, 40 - 70 * u)
    img = bg_view(A['dawn'], cam, 0.25).convert('RGBA')
    sy_ = 1470 - 120 * ss_(t, 16.1, 19.2)
    put(img, A['sun'], 540, sy_, cam, 0.35, ay=0.5)
    put(img, A['giant_d'], 540 + 100 * math.sin(t * 0.3), 1120, cam, 0.45, ay=0.5, alpha=0.8)
    put(img, A['hill_far'], 540, 1270, cam, 0.55, ay=0)
    put(img, A['hill_near'], 700, 1380, cam, 1.0, ay=0)
    put(img, A['glow'], 620, 1420, cam, 1.0, scale=1.3, alpha=0.6, ay=0.5)
    put(img, A['kneel'], 610, 1555, cam, 1.0)
    va = ss_(t, 16.55, 17.0)
    put(img, A['v2820'], 540, 600 + 30 * (1 - eout(seg(t, 16.55, 17.1))), cam, 0.85, alpha=va, ay=0, ss=2)
    ga = ss_(t, 17.6, 17.95) * (0.75 + 0.25 * math.sin(t * 6))
    put(img, A['v2820_glow'], 540, 600, cam, 0.85, alpha=ga, ay=0, ss=2)
    put(img, A['cap'], 540, 1080, cam, 0.85, alpha=ss_(t, 17.95, 18.3), ay=0, ss=2)
    # radial rays from sun
    sx, sy, _ = w2s(cam, 540, sy_, 0.35)
    ang = np.arctan2(A['yy'] - sy, A['xx'] - sx)
    rr = np.sqrt((A['xx'] - sx) ** 2 + (A['yy'] - sy) ** 2)
    pat = (0.5 + 0.5 * np.cos(ang * 11 + t * 0.35)) ** 3 * (0.6 + 0.4 * np.cos(ang * 5 - t * 0.2))
    rays = (pat * np.exp(-rr / 900) * (ang < 0.15)).astype(np.float32)
    return finish(img, rays, 0.42, col=(255, 214, 150))

def question(t):
    u = seg(t, 18.8, 19.9)
    cam = Cam(1.0 + 0.1 * u, 0, 0)
    img = bg_view(A['qbg'], cam, 0.5).convert('RGBA')
    put(img, A['giant_d'], 540 - 150 * u + 60, 1150, cam, 0.5, ay=0.5)
    pos = layout([50, 51], 150, 1000, 170, cy=930)
    sub = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_words(sub, pos, 150, t, 1.0, dim=0, popk=0.35, pop_t=0.18)
    k = 1 + 0.06 * u
    if k != 1:
        sub = sub.resize((int(W * k), int(H * k)), Image.BICUBIC).crop((int((W * k - W) / 2), int((H * k - H) / 2), int((W * k - W) / 2) + W, int((H * k - H) / 2) + H))
    img.alpha_composite(sub)
    lw = eout(seg(t, 19.2, 19.55)) * 300
    if lw > 2:
        d = ImageDraw.Draw(img); d.line([(540 - lw, 1060), (540 + lw, 1060)], fill=GOLDB + (255,), width=4)
    return finish(img, A['qrays'], 0.55)

def sig(t):
    page_b = t >= 21.82
    u = seg(t, 19.6, 25.4)
    cam = Cam(1.02 + 0.06 * u, 15 * math.sin(t * 0.5), 0)
    img = bg_view(A['cream'], cam, 0.3).convert('RGBA')
    put(img, A['giant_c'], 540 + 120 * math.sin(t * 0.3), 1250, cam, 0.5, ay=0.5)
    endf = 1 - ss_(t, 25.12, 25.40)
    if not page_b:
        # small book icon drawing on
        p = eout(seg(t, 20.5, 21.1))
        if p > 0:
            bk = A['book'].resize((300, 192), Image.LANCZOS)
            cw = max(1, int(bk.size[0] * p)); bk = bk.crop((0, 0, cw, bk.size[1]))
            sx, sy, z = w2s(cam, 540, 690, 1.0)
            comp(img, with_alpha(bk, 0.95), sx - 150, sy - 96)
        pos = layout([52, 53, 54, 55, 56], 84, 980, 108, cy=960, breaks={54})
        draw_words(img, pos, 84, t, 0.0, dim=0, popk=0.25, pop_t=0.16)
    else:
        sh = seg(t, 24.3, 24.75)
        put(img, A['book_L'], 540, 1000, cam, 0.7, scale=1.0, alpha=(0.16 + 0.22 * sh) * endf, ax=1.0, ay=0.5)
        put(img, A['book_R'], 540, 1000, cam, 0.7, scale=1.0, alpha=0.16 * (1 - sh) * endf, ax=0.0, ay=0.5)
        pos = layout(list(range(57, 66)), 80, 980, 104, cy=990, breaks={60, 62})
        draw_words(img, pos, 80, t, 0.0, dim=0, popk=0.25, pop_t=0.16, alpha=endf)
        pm = {i: (x, y) for i, x, y in pos}
        f80 = font(MONT, 80, 900)
        ux0 = pm[64][0] - f80.getlength(TOK[64]) / 2; ux1 = pm[65][0] + f80.getlength(TOK[65]) / 2
        uy = pm[64][1] + 50
        lw = eout(seg(t, 24.4, 24.9)) * (ux1 - ux0)
        if lw > 2:
            d = ImageDraw.Draw(img); d.line([(ux0, uy), (ux0 + lw, uy)], fill=GOLD + (int(255 * endf),), width=6)
    arr = np.asarray(img.convert('RGB'), np.float32)
    if endf < 1:
        arr = arr * endf + np.array([247, 243, 235], np.float32) * (1 - endf)
    return arr

def page_turn(a, b, p):
    """a: old, b: new revealed from the right as page a turns away to the left."""
    p = sm(p)
    xx, yy = A['xx'], A['yy']
    edge = (W + 260) * (1 - p) - 200 + (yy / H) * 220 * (1 - abs(2 * p - 1))
    out = np.where((xx < edge)[..., None], a, b)
    # shadow on new page next to the edge
    dist = xx - edge
    shadow = np.clip(1 - dist / 140, 0, 1) * (dist > 0) * 0.45 * (1 - p * 0.5)
    out = out * (1 - shadow[..., None])
    # curl strip (back of page)
    cw = 90 * (1 - abs(2 * p - 1)) + 30
    strip = (dist > -cw) & (dist <= 0)
    shade = np.clip(-dist / cw, 0, 1)
    back = np.array([236, 228, 210], np.float32)[None, None, :] * (0.78 + 0.22 * shade[..., None])
    out = np.where(strip[..., None], back, out)
    return out

# ---------------------------------------------------------------- overlays
CORNERS = [
    (0.0, ["MATEO 18:20", "EL VERSÍCULO", "MÁS CITADO"], ["UN SALÓN", "CASI", "VACÍO"], ["¿CUÁNTOS", "LLEGARON", "HOY?"], ["REINA-VALERA", "1960", "TEXTO BÍBLICO"]),
    (5.8, ["MATEO 18", "RESTAURAR", "AL HERMANO"], ["VERSÍCULOS", "15 AL 20", "EL CONTEXTO"], ["PASO 1", "PASO 2", "PASO 3"], ["A SOLAS", "TESTIGOS", "IGLESIA"]),
    (14.44, ["MATEO 18:20", "EN SU", "CONTEXTO"], ["DOS O TRES", "SON LOS", "TESTIGOS"], ["MATEO 18:16", "DEUT. 19:15", "LA LEY"], ["RECONCILIAR", "ANTES QUE", "CONTAR"]),
    (16.25, ["MATEO 28:20", "UNA PROMESA", "PERSONAL"], ["SOLO", "O EN", "GRUPO"], ["TODOS", "LOS", "DÍAS"], ["HASTA EL", "FIN DEL", "MUNDO"]),
    (18.95, ["UNA PREGUNTA", "PARA", "TI"], ["COMPÁRTELO", "CON", "ALGUIEN"], ["LEE", "EL", "CONTEXTO"], ["MATEO", "18", "15 AL 20"]),
    (19.8, ["VERSÍCULO", "Y", "CONTEXTO"], ["LA BIBLIA", "CON EL TEXTO", "EN LA MANO"], ["SÍGUEME", "PARA", "MÁS"], ["REINA", "VALERA", "1960"]),
]
def draw_corners(ov, t, fade):
    d = ImageDraw.Draw(ov); f = font(CINZEL, 23, 700); tr = 3; lh = 31
    for ci, c in enumerate(CORNERS):
        t0 = c[0]; t1 = CORNERS[ci + 1][0] if ci + 1 < len(CORNERS) else 99
        a = ss_(t, t0 - 0.05, t0 + 0.25) if ci > 0 else 1.0
        a *= 1 - ss_(t, t1 - 0.05, t1 + 0.2) if t1 < 99 else 1.0
        a *= fade
        if a <= 0.01: continue
        col = CORNER + (int(225 * a),)
        for li, s in enumerate(c[1]): dtext(d, (50, 54 + li * lh), s, f, col, tr)
        for li, s in enumerate(c[2]): dtext(d, (W - 50 - tlen(s, f, tr), 54 + li * lh), s, f, col, tr)
        for li, s in enumerate(c[3]): dtext(d, (50, H - 54 - (3 - li) * lh), s, f, col, tr)
        for li, s in enumerate(c[4]): dtext(d, (W - 50 - tlen(s, f, tr), H - 54 - (3 - li) * lh), s, f, col, tr)

def draw_cta(ov, t):
    a = ss_(t, 3.0, 3.3) * (1 - ss_(t, 25.02, 25.25))
    if a <= 0.01: return
    f = font(MONT, 31, 700); txt = 'Video completo en mi perfil'
    tw = f.getlength(txt); pw = tw + 96; ph = 62
    x0 = 540 - pw / 2; y0 = 1712
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=31, fill=(14, 26, 43, int(190 * a)), outline=GOLDB + (int(220 * a),), width=2)
    d.polygon([(x0 + 30, y0 + 20), (x0 + 30, y0 + 42), (x0 + 48, y0 + 31)], fill=GOLDB + (int(255 * a),))
    d.text((x0 + 62, y0 + 13), txt, font=f, fill=CREAM + (int(255 * a),))
    ov.alpha_composite(lay)

RNG = np.random.RandomState(42)
NP = 70
P_x0 = RNG.rand(NP) * W; P_y0 = RNG.rand(NP) * H; P_vx = (RNG.rand(NP) - 0.5) * 30; P_vy = 15 + RNG.rand(NP) * 45
P_sz = RNG.choice([0, 0, 0, 1, 1, 2], NP); P_ph = RNG.rand(NP) * 6.28
def draw_dust(ov, t, dk, fade):
    for mode, wgt in (('d', dk), ('c', 1 - dk)):
        if wgt < 0.02: continue
        for j in range(NP):
            s = P_sz[j]; spd = (0.6, 1.0, 1.6)[s]
            x = (P_x0[j] + P_vx[j] * t * spd + 25 * math.sin(t * 0.7 + P_ph[j])) % (W + 60) - 30
            y = (P_y0[j] - P_vy[j] * t * spd) % (H + 60) - 30
            tw = 0.55 + 0.45 * math.sin(t * 2.3 + P_ph[j] * 3)
            base = (0.75, 0.55, 0.20)[s] * (1.0 if mode == 'd' else 0.7)
            spr = A['dots'][mode][s]
            comp(ov, with_alpha(spr, base * tw * wgt * fade), x - spr.size[0] / 2, y - spr.size[1] / 2)

def dark_w(t):
    # 1 = dark scene, 0 = cream
    if t < 5.75: return 1.
    if t < 5.85: return 1 - seg(t, 5.75, 5.85)
    if t < 16.2: return 0.
    if t < 16.3: return seg(t, 16.2, 16.3)
    if t < 19.75: return 1.
    if t < 19.85: return 1 - seg(t, 19.75, 19.85)
    return 0.

def subtitle_chunk(t):
    for ci, (a, b) in enumerate(CHUNKS):
        st = WS[a] - 0.1
        en = (WS[CHUNKS[ci + 1][0]] - 0.1) if ci + 1 < len(CHUNKS) else 18.92
        if st <= t < en: return ci, st, en
    return None

def render(i):
    t = i / FPS
    if t < 5.55: arr = scene1(t)
    elif t < 6.05: arr = page_turn(scene1(t), stairs(t), seg(t, 5.55, 6.05))
    elif t < 16.1: arr = stairs(t)
    elif t < 16.45:
        p = seg(t, 16.1, 16.45); a = stairs(t); b = dawn(t)
        arr = a * (1 - sm(p)) + b * sm(p)
        arr = 255 - (255 - arr) * (1 - 0.55 * bump(t, 16.1, 16.45) * np.array([1, 0.9, 0.7], np.float32))
    elif t < 18.85: arr = dawn(t)
    elif t < 19.05:
        p = sm(seg(t, 18.85, 19.05)); arr = dawn(t) * (1 - p) + question(t) * p
    elif t < 19.6: arr = question(t)
    elif t < 20.0: arr = page_turn(question(t), sig(t), seg(t, 19.6, 20.0))
    elif 21.62 <= t < 21.98:
        arr = page_turn(sig(21.80), sig(max(t, 21.82)), seg(t, 21.62, 21.98))
    else: arr = sig(t)
    dk = dark_w(t)
    fade = 1 - ss_(t, 25.1, 25.38)  # overlays fade before cierre
    ov = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
    draw_dust(ov, s1_tv(t), dk, fade)
    sc = subtitle_chunk(t)
    if sc:
        ci, st, en = sc; a, b = CHUNKS[ci]
        ca = ss_(t, st, st + 0.12) * (1 - ss_(t, en - 0.06, en))
        pos = layout(list(range(a, b)), 64, 940, 80, top=245)
        draw_words(ov, pos, 64, t, dk, alpha=ca, dim=0.32, popk=0.12)
    draw_corners(ov, t, fade)
    draw_cta(ov, t)
    arr = np.asarray(ov.convert('RGB'), np.float32)
    # freeze flash
    if T_FREEZE <= t < T_FREEZE_END + 0.25:
        fl = 0.5 * (1 - seg(t, T_FREEZE, T_FREEZE_END + 0.25)) ** 2
        arr = 255 - (255 - arr) * (1 - fl * np.array([1, 0.92, 0.75], np.float32))
    vig_k = (0.85 * dk + 0.45 * (1 - dk)) * fade
    if T_FREEZE <= t < T_FREEZE_END: vig_k = 1.25
    v = 1 - (1 - A['vig']) * vig_k
    arr = arr * v[..., None]
    arr += (A['grain'][i % 10] * (4.5 * fade + 0.0))[..., None]
    return np.clip(arr, 0, 255).astype(np.uint8).tobytes()

build_assets()

if __name__ == '__main__':
    from multiprocessing import Pool
    mode = sys.argv[1]
    if mode == 'test':
        ts = [float(x) for x in sys.argv[2:]]
        for t in ts:
            i = int(round(t * FPS))
            Image.frombytes('RGB', (W, H), render(i)).save(BASE + '/test/f_%05.2f.png' % t)
        sys.exit()
    out = sys.argv[2]
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, fr in enumerate(pool.imap(render, range(NFR), chunksize=4)):
            p.stdin.write(fr)
            if k % 48 == 0: print('frame', k, flush=True)
    p.stdin.close(); p.wait()
    print('done')
