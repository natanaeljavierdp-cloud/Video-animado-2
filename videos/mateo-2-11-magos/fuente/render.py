import numpy as np, json, math, sys, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache

D = '/tmp/claude-0/s/690521762323/scratchpad'
FD = D + '/fonts2/'
W, H, FPS = 1080, 1920, 24
VOICE_END = 72.0
NFR = int(VOICE_END * FPS)
NAVY = (14, 26, 43); CREAM = (247, 244, 236); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
GRAYN = (160, 168, 178)

# ------------------------------------------------------------------ utils
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ss((t - a) / (b - a)) if b > a else float(t >= a)
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k

@lru_cache(None)
def font(name, size, wg):
    f = ImageFont.truetype(FD + name + '.ttf', max(4, int(size)))
    f.set_variation_by_axes([wg])
    return f

@lru_cache(20000)
def wimg(text, fn, size, wg, color, stroke=0, scol=NAVY, track=0):
    f = font(fn, size, wg)
    pad = stroke + int(size * 0.5) + 4
    if track:
        widths = [f.getlength(c) for c in text]
        tw = sum(widths) + track * (len(text) - 1)
    else:
        tw = f.getlength(text)
    im = Image.new('RGBA', (int(tw) + 2 * pad, int(size * 1.7) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    by = pad + int(size * 1.15)
    if track:
        x = pad
        for c, w_ in zip(text, widths):
            d.text((x, by), c, font=f, fill=color + (255,), anchor='ls', stroke_width=stroke, stroke_fill=scol + (255,))
            x += w_ + track
    else:
        d.text((pad, by), text, font=f, fill=color + (255,), anchor='ls', stroke_width=stroke, stroke_fill=scol + (255,))
    return im, pad, by, tw

def tlen(text, fn, size, wg, track=0):
    f = font(fn, size, wg)
    if track: return sum(f.getlength(c) for c in text) + track * (len(text) - 1)
    return f.getlength(text)

@lru_cache(4000)
def glowimg(text, fn, size, wg, color, rad):
    im, pad, by, tw = wimg(text, fn, size, wg, color)
    g = Image.new('RGBA', (im.width + rad * 4, im.height + rad * 4), (0, 0, 0, 0))
    g.alpha_composite(im, (rad * 2, rad * 2))
    g = g.filter(ImageFilter.GaussianBlur(rad))
    return g, rad * 2

def mulalpha(im, a):
    if a >= 0.999: return im
    im = im.copy()
    al = im.getchannel('A').point(lambda v: int(v * a))
    im.putalpha(al)
    return im

def paste(canvas, im, x, y, a=1.0):
    if a <= 0.003: return
    x, y = int(round(x)), int(round(y))
    if x >= canvas.width or y >= canvas.height or x + im.width <= 0 or y + im.height <= 0: return
    cx0, cy0 = max(0, -x), max(0, -y)
    cx1, cy1 = min(im.width, canvas.width - x), min(im.height, canvas.height - y)
    if cx0 or cy0 or cx1 < im.width or cy1 < im.height:
        im = im.crop((cx0, cy0, cx1, cy1))
    canvas.alpha_composite(mulalpha(im, a), (x + cx0, y + cy0))

def text_at(canvas, text, fn, size, wg, color, x, y, a=1.0, align='c', stroke=0, scol=NAVY, track=0, scale=1.0, glow=None):
    """x,y = anchor point on baseline. align c/l/r"""
    if a <= 0.003: return
    sz = size * scale
    im, pad, by, tw = wimg(text, fn, int(round(sz)), wg, color, stroke, scol, int(round(track * scale)))
    ox = {'c': tw / 2, 'l': 0, 'r': tw}[align]
    if glow:
        g, gp = glowimg(text, fn, int(round(sz)), wg, glow[0], glow[1])
        paste(canvas, g, x - ox - pad - gp, y - by - gp, a * glow[2])
    paste(canvas, im, x - ox - pad, y - by, a)

class SS:
    """2x supersampled RGBA drawing surface"""
    def __init__(s, w, h, k=2):
        s.k = k; s.im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * s.k, y * s.k) for x, y in pts]
    def poly(s, pts, fill=None, outline=None, width=1):
        s.d.polygon(s.P(pts), fill=fill, outline=outline, width=int(width * s.k) if outline else 0)
    def line(s, pts, fill, width, joint='curve'):
        s.d.line(s.P(pts), fill=fill, width=max(1, int(width * s.k)), joint=joint)
    def ell(s, cx, cy, rx, ry, fill=None, outline=None, width=1):
        k = s.k; s.d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=fill, outline=outline, width=int(width * k) if outline else 0)
    def rect(s, x0, y0, x1, y1, fill=None, outline=None, width=1, r=0):
        k = s.k
        if r: s.d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], r * k, fill=fill, outline=outline, width=int(width * k) if outline else 0)
        else: s.d.rectangle([x0 * k, y0 * k, x1 * k, y1 * k], fill=fill, outline=outline, width=int(width * k) if outline else 0)
    def arc(s, cx, cy, r, a0, a1, fill, width):
        k = s.k; s.d.arc([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], a0, a1, fill=fill, width=int(width * k))
    def out(s): return s.im.reduce(s.k)

def C(c, a=255): return tuple(c) + (int(a),)

def cam(layer, z, cx, cy, size=(W, H)):
    return layer.transform(size, Image.AFFINE, (1 / z, 0, cx - 540 / z, 0, 1 / z, cy - 960 / z), resample=Image.BICUBIC)

def w2s(px, py, z, cx, cy): return ((px - cx) * z + 540, (py - cy) * z + 960)

# ------------------------------------------------------------------ words / timing
EXACT = ("Los reyes magos nunca llegaron al pesebre. Y la Biblia tampoco dice que fueran reyes... ni que fueran tres. "
         "Mateo dos, uno no los llama reyes. Dice: «vinieron del oriente a Jerusalén unos magos». Sabios que estudiaban las estrellas. "
         "¿Eran tres? La Biblia no dice cuántos. Dice que trajeron tres regalos: oro, incienso y mirra. Los nombres Melchor, Gaspar y Baltasar llegaron siglos después, por tradición. "
         "Ahora, el detalle clave. «Y al entrar en la casa, vieron al niño con su madre María, y postrándose, lo adoraron.» Mateo dos, once. "
         "No dice establo. Dice casa. Y no dice recién nacido. Dice niño. "
         "Los pastores sí fueron al pesebre esa noche, en Lucas dos. Pero los magos llegaron después, quizá meses más tarde. Por eso Herodes calculó el tiempo de dos años para abajo. "
         "La tradición no es mala. Pero el texto cuenta algo hermoso: gente que vino de muy lejos buscando al Rey... y lo adoró donde estuviera. "
         "Y tú, ¿en tu nacimiento los magos están junto al pesebre? Cuéntamelo en los comentarios. "
         "Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia.")
TOK = EXACT.split()
WH = json.load(open(D + '/w/words.json'))
assert len(TOK) == len(WH), (len(TOK), len(WH))
WORDS = [[TOK[i], WH[i][1], WH[i][2]] for i in range(len(TOK))]

def norm(s): return ''.join(c for c in s.lower() if c.isalnum())
KEYS = {'pesebre', 'reyes', 'tres', 'magos', 'casa', 'niño', 'rey'}

# subtitles: display tokens
disp = []
i = 0
while i < len(WORDS):
    w, a, b = WORDS[i]
    if w == 'Mateo' and WORDS[i + 1][0] == 'dos,':
        nx = WORDS[i + 2][0]
        num = '2:1' if norm(nx) == 'uno' else '2:11'
        punct = '.' if nx.endswith('.') else ''
        disp.append(['Mateo', a, b, False]); disp.append([num + punct, WORDS[i + 1][1], WORDS[i + 2][2], False]); i += 3; continue
    if w == 'dos.' and WORDS[i - 1][0] == 'Lucas':
        disp.append(['2.', a, b, False]); i += 1; continue
    key = norm(w) in KEYS or (norm(w) == 'dos' and i + 1 < len(WORDS) and norm(WORDS[i + 1][0]) == 'años') or (norm(w) == 'años' and norm(WORDS[i - 1][0]) == 'dos')
    disp.append([w, a, b, key]); i += 1

GROUPS = []
cur = []
for d_ in disp:
    cur.append(d_)
    txt = ' '.join(x[0] for x in cur)
    nxt_w = disp[disp.index(d_) + 1][0] if d_ is not disp[-1] else ''
    if norm(d_[0]) == 'dos' and norm(nxt_w) == 'años': continue
    if d_[0] in ('el', 'de', 'las', 'al', 'para', 'que', 'y', 'en', 'los', 'la', 'un', 'algo') and len(txt) < 30 and nxt_w: continue
    if d_[0][-1] in '.?»' or d_[0] == 'Mateo' and False or (d_[0][-1] in ',:' and len(txt) >= 5) or ':' in d_[0][:-1] or len(cur) >= 5 or len(txt + ' ' + nxt_w) > 26:
        GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
HIDE = [(-1, 3.3), (9.80, 13.45), (28.9, 36.3), (55.8, 58.85), (61.5, 99)]
SUBS = []
for gi, g in enumerate(GROUPS):
    s0 = g[0][1]; s1 = g[-1][2]
    nxt = GROUPS[gi + 1][0][1] if gi + 1 < len(GROUPS) else s1 + 1
    e = min(nxt, s1 + 0.6)
    if any(a <= s0 < b for a, b in HIDE): continue
    SUBS.append((s0 - 0.05, e, g))

def wt(word, after=0.0):
    """time of first spoken word matching (normalized) after time"""
    for w, a, b in WORDS:
        if norm(w) == norm(word) and a >= after - 1e-6: return a
    raise KeyError(word)

# ------------------------------------------------------------------ global effects
rng = np.random.RandomState(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r2 = ((xx - 540) / 620) ** 2 + ((yy - 960) / 1050) ** 2
VIG_D = (1 - 0.55 * np.clip(r2, 0, 2) ** 1.4).clip(0.25, 1)[..., None]
VIG_L = (1 - 0.22 * np.clip(r2, 0, 2) ** 1.5).clip(0.6, 1)[..., None]
GRAIN = [(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)) for _ in range(6)]
GRAIN = [np.kron(g, np.ones((2, 2), np.float32))[..., None] for g in GRAIN]

def make_rays():
    RW, RH = W + 600, H + 400
    y, x = np.mgrid[0:RH, 0:RW].astype(np.float32)
    ang = math.radians(28)
    u = x * math.cos(ang) - y * math.sin(ang)
    v = x * math.sin(ang) + y * math.cos(ang)
    I = np.zeros_like(u)
    r = np.random.RandomState(3)
    for k in range(9):
        c = r.uniform(-500, 1300); wdt = r.uniform(25, 110); s = r.uniform(0.35, 1.0)
        I += s * np.exp(-((u - c) / wdt) ** 2)
    I *= np.clip(1.25 - v / (RH * 1.1), 0, 1) ** 1.3
    return (I / I.max()).astype(np.float32)
RAYS = make_rays()

def rays(t, strength):
    ox = int(150 + 120 * math.sin(t * 0.21)); oy = int(100 + 60 * math.sin(t * 0.13 + 1))
    R = RAYS[oy:oy + H, ox:ox + W]
    pul = 0.8 + 0.2 * math.sin(t * 1.3)
    return R[..., None] * strength * pul

@lru_cache(8)
def dot(r, col):
    s = int(r * 6) + 2
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    a = np.zeros((s, s), np.float32)
    y, x = np.mgrid[0:s, 0:s]
    d2 = ((x - s / 2) ** 2 + (y - s / 2) ** 2) / (r * r)
    a = np.exp(-d2 * 1.2) * 0.9 + np.exp(-d2 * 0.25) * 0.25
    arr = np.zeros((s, s, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = np.clip(a * 255, 0, 255)
    return Image.fromarray(arr, 'RGBA')

DR = np.random.RandomState(11)
DUST = [(DR.uniform(0, W), DR.uniform(0, H), DR.uniform(0.8, 3.2), DR.uniform(5, 22), DR.uniform(0, 6.28), DR.uniform(0.3, 1.2)) for _ in range(80)]
def dust(canvas, t, dark, amt=1.0):
    col = GOLDB if dark else (190, 150, 80)
    for x0, y0, r, sp, ph, fl in DUST:
        y = (y0 - t * sp) % (H + 40) - 20
        x = x0 + 30 * math.sin(t * 0.4 * fl + ph)
        a = (0.45 + 0.55 * math.sin(t * 2.0 * fl + ph) ** 2) * amt * (1.0 if dark else 0.75)
        im = dot(round(r * 2) / 2, col)
        paste(canvas, im, x - im.width / 2, y - im.height / 2, a)

@lru_cache(4)
def bigword(word, dark):
    im, pad, by, tw = wimg(word, 'Cinzel', 400, 900, (230, 200, 140) if dark else NAVY)
    big = Image.new('RGBA', (im.width + 160, im.height + 160), (0, 0, 0, 0))
    big.alpha_composite(im, (80, 80))
    return big.filter(ImageFilter.GaussianBlur(16))

def draw_bigword(canvas, word, t, dark, a=1.0):
    im = bigword(word, dark)
    x = 540 - im.width / 2 + 60 * math.sin(t * 0.17)
    y = 1000 - im.height / 2 + 40 * math.sin(t * 0.11)
    paste(canvas, im, x, y, (0.13 if dark else 0.07) * a)

# ------------------------------------------------------------------ backgrounds
@lru_cache(4)
def bg_night(warm=False):
    y = np.linspace(0, 1, H)[:, None, None]
    top = np.array([8, 15, 28], np.float32); bot = np.array([22, 38, 60], np.float32)
    if warm: bot = np.array([58, 40, 24], np.float32)
    arr = top + (bot - top) * y ** 1.2
    arr = np.broadcast_to(arr, (H, W, 3)).copy()
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGB').convert('RGBA')

@lru_cache(4)
def bg_paper(kind='cream'):
    r = np.random.RandomState(5)
    base = np.array(CREAM if kind == 'cream' else (236, 224, 198), np.float32)
    n = r.normal(0, 1, (H // 16, W // 16)).astype(np.float32)
    n = np.array(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) - 128
    arr = base + n[..., None] * (0.12 if kind == 'cream' else 0.25)
    if kind != 'cream':
        edge = ((xx - 540) / 560) ** 2 + ((yy - 960) / 1000) ** 2
        arr = arr * (1 - 0.18 * np.clip(edge, 0, 1.5)[..., None] ** 2) + np.array([-6, -10, -18]) * np.clip(edge, 0, 1)[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGB').convert('RGBA')

@lru_cache(2)
def stars_layer():
    r = random.Random(4)
    s = SS(1500, 2500, 1)
    for _ in range(420):
        x, y = r.uniform(0, 1500), r.uniform(0, 1700)
        rr = r.choice([0.8, 1.0, 1.2, 1.6, 2.2])
        a = r.randint(80, 230)
        s.ell(x, y, rr, rr, fill=(255, 240, 210, a))
    im = s.out()
    g = im.filter(ImageFilter.GaussianBlur(3))
    g.alpha_composite(im)
    return g

def draw_stars(canvas, t, z, cx, cy, a=1.0):
    L = cam(stars_layer(), 1 + (z - 1) * 0.4, 750 + (cx - 540) * 0.4, 1250 + (cy - 960) * 0.4)
    paste(canvas, L, 0, 0, a)

# ------------------------------------------------------------------ figures
def figure(s, x, y, h, col, kind='magus', face=1, rim=None):
    hr = h * 0.072
    if kind == 'mary':
        h = h * 0.78
    sh_y = y - h * 0.80          # shoulder line
    hx, hy = x + face * h * 0.02, sh_y - hr * 1.55
    sw = h * 0.25; hw = h * 0.40
    shapes = []
    # robe with slight flare (8-pt polygon)
    robe = [(x - sw * 0.42, sh_y - h * 0.01), (x + sw * 0.42, sh_y - h * 0.01), (x + sw * 0.55, sh_y + h * 0.10),
            (x + hw * 0.42, y - h * 0.22), (x + hw * 0.52 + face * h * 0.02, y), (x - hw * 0.52 + face * h * 0.02, y),
            (x - hw * 0.42, y - h * 0.22), (x - sw * 0.55, sh_y + h * 0.10)]
    if kind == 'mary':
        robe = [(x - sw * 0.40, sh_y), (x + sw * 0.40, sh_y), (x + sw * 0.62, sh_y + h * 0.25), (x + face * hw * 0.2 + hw * 0.55, y - h * 0.12), (x + face * hw * 0.2 + hw * 0.62, y), (x - hw * 0.62 + face * hw * 0.2, y), (x - hw * 0.5 + face * hw * 0.2, y - h * 0.15), (x - sw * 0.62, sh_y + h * 0.25)]
    shapes.append(('poly', robe))
    shapes.append(('ell', (x, sh_y + h * 0.012, sw * 0.5, h * 0.035)))
    shapes.append(('poly', [(hx - hr * 0.35, hy + hr * 0.6), (hx + hr * 0.35, hy + hr * 0.6), (x + hr * 0.45, sh_y), (x - hr * 0.45, sh_y)]))
    shapes.append(('ell', (hx, hy, hr, hr * 1.12)))
    # sleeve / arm in front (bent forward)
    ax = x + face * sw * 0.18
    shapes.append(('poly', [(ax - face * sw * 0.18, sh_y + h * 0.03), (ax + face * sw * 0.22, sh_y + h * 0.05),
                            (ax + face * sw * 0.62, sh_y + h * 0.27), (ax + face * sw * 0.42, sh_y + h * 0.33), (ax - face * sw * 0.05, sh_y + h * 0.22)]))
    shapes.append(('ell', (ax + face * sw * 0.56, sh_y + h * 0.31, hr * 0.45, hr * 0.45)))
    def hood(drop):
        shapes.append(('ell', (hx - face * hr * 0.15, hy - hr * 0.12, hr * 1.32, hr * 1.3)))
        shapes.append(('poly', [(hx - face * hr * 0.15 - hr * 1.3, hy), (hx - face * hr * 0.15 + hr * 1.25, hy), (x + sw * 0.58, sh_y + h * drop), (x - sw * 0.62, sh_y + h * drop)]))
    if kind == 'mary': hood(0.22)
    if kind == 'magus':
        shapes.append(('ell', (hx, hy - hr * 0.62, hr * 1.32, hr * 0.78)))
        shapes.append(('ell', (hx + face * hr * 0.2, hy - hr * 1.2, hr * 0.55, hr * 0.5)))
    if kind == 'joseph':
        shapes.append(('line', ([(x + face * sw * 0.75, sh_y - h * 0.12), (x + face * sw * 0.85, y)], h * 0.02)))
        hood(0.06)
    if kind == 'shepherd':
        sx = x + face * sw * 0.85
        shapes.append(('line', ([(sx, sh_y - h * 0.16), (sx, y)], h * 0.018)))
        shapes.append(('arc', (sx - face * h * 0.045, sh_y - h * 0.16, h * 0.045, h * 0.018)))
        hood(0.05)
    for typ, p in shapes:
        if rim:
            if typ == 'poly': s.poly([(a + rim[1], b - rim[1] * 0.3) for a, b in p], fill=rim[0])
            elif typ == 'ell': s.ell(p[0] + rim[1], p[1] - rim[1] * 0.3, p[2], p[3], fill=rim[0])
    for typ, p in shapes:
        if typ == 'poly': s.poly(p, fill=col)
        elif typ == 'ell': s.ell(*p, fill=col)
        elif typ == 'line': s.line(p[0], col, p[1])
        elif typ == 'arc': s.arc(p[0], p[1], p[2], 180, 360, col, p[3])
    return (hx, hy, hr)

def crown(s, hx, hy, hr, col):
    b = hy - hr * 0.55
    w = hr * 1.15
    s.poly([(hx - w, b), (hx - w, b - hr * 0.9), (hx - w * 0.5, b - hr * 0.45), (hx, b - hr * 1.15), (hx + w * 0.5, b - hr * 0.45), (hx + w, b - hr * 0.9), (hx + w, b)], fill=col)

def gift(s, x, y, w, col, lid=None):
    s.rect(x - w / 2, y - w * 0.7, x + w / 2, y, fill=col)
    s.rect(x - w * 0.56, y - w * 0.85, x + w * 0.56, y - w * 0.66, fill=lid or col)

def manger(s, x, y, w, col, babycol, halo=None):
    if halo: s.ell(x, y - w * 0.42, w * 0.55, w * 0.32, fill=halo)
    s.line([(x - w * 0.45, y), (x + w * 0.3, y - w * 0.4)], col, w * 0.05)
    s.line([(x + w * 0.45, y), (x - w * 0.3, y - w * 0.4)], col, w * 0.05)
    s.poly([(x - w * 0.55, y - w * 0.5), (x + w * 0.55, y - w * 0.5), (x + w * 0.42, y - w * 0.28), (x - w * 0.42, y - w * 0.28)], fill=col)
    s.ell(x, y - w * 0.53, w * 0.3, w * 0.11, fill=babycol)
    s.ell(x + w * 0.24, y - w * 0.58, w * 0.1, w * 0.1, fill=babycol)

def star4(s, x, y, r, col, thin=0.18):
    pts = []
    for k in range(8):
        a = k * math.pi / 4 - math.pi / 2
        rr = r if k % 2 == 0 else r * thin
        if k in (2, 6): rr = r * 0.75 if k % 2 == 0 else rr
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    s.poly(pts, fill=col)

@lru_cache(16)
def glow_blob(rx, ry, col, blur):
    pad = blur * 3
    im = Image.new('RGBA', (int(rx * 2 + pad * 2), int(ry * 2 + pad * 2)), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([pad, pad, pad + rx * 2, pad + ry * 2], fill=col)
    return im.filter(ImageFilter.GaussianBlur(blur))

def blob(canvas, x, y, rx, ry, col, blur, a=1.0):
    g = glow_blob(int(rx), int(ry), col, int(blur))
    paste(canvas, g, x - g.width / 2, y - g.height / 2, a)

# ------------------------------------------------------------------ corners
CORNERS = {
    1: ["MATEO 2|LOS MAGOS|DEL ORIENTE", "ESPECIAL|DE|NAVIDAD", "BELÉN|JUDEA|SIGLO I", "TRADICIÓN|FRENTE AL|TEXTO"],
    2: ["MATEO 2:1|REINA-VALERA|1960", "MAGOS|SABIOS DEL|ORIENTE", "MESOPOTAMIA|PERSIA|ORIENTE", "ESTRELLAS|Y|SEÑALES"],
    3: ["MATEO 2:11|TRES|REGALOS", "ORO|INCIENSO|MIRRA", "MELCHOR|GASPAR|BALTASAR", "TRADICIÓN|SIGLOS|DESPUÉS"],
    4: ["MATEO 2:11|EL DETALLE|CLAVE", "LA CASA|EL NIÑO|SU MADRE", "REINA-VALERA|1960|RVR", "CONTEXTO|VERSÍCULOS|7 AL 12"],
    5: ["CASA|NO|ESTABLO", "NIÑO|NO|RECIÉN NACIDO", "BELÉN|JUDEA|SIGLO I", "LEER|EL TEXTO|COMPLETO"],
    6: ["LUCAS 2|LOS PASTORES|ESA NOCHE", "MATEO 2|LOS MAGOS|DESPUÉS", "ORIENTE|JERUSALÉN|BELÉN", "MATEO 2:16|DOS AÑOS|PARA ABAJO"],
    7: ["MATEO 2:11|LO|ADORARON", "DE MUY|LEJOS|AL REY", "BELÉN|JUDEA|SIGLO I", "ORO|INCIENSO|MIRRA"],
    8: ["TU|NACIMIENTO|EN CASA", "LOS MAGOS|JUNTO AL|PESEBRE", "CUÉNTAMELO|EN LOS|COMENTARIOS", "ESPECIAL|DE|NAVIDAD"],
    9: ["VERSÍCULO|Y|CONTEXTO", "MATEO 2|LOS MAGOS|DEL ORIENTE", "UN VERSÍCULO|SIN CONTEXTO|MEDIA HISTORIA", "SÍGUEME|PARA|MÁS"],
}
def corners(canvas, sid, dark, t):
    col = (176, 158, 118) if dark else (150, 132, 96)
    a = 0.85
    m = 54
    for ci, spec in enumerate(CORNERS[sid]):
        lines = spec.split('|')
        right = ci in (1, 3); bottom = ci in (2, 3)
        x = W - m if right else m
        ys = [1808, 1838, 1868] if bottom else [86, 116, 146]
        for li, ln in enumerate(lines):
            text_at(canvas, ln, 'Cinzel', 20, 600, col, x, ys[li], a * (0.95 if li == 1 else 0.8), align='r' if right else 'l', track=3)
    # corner ticks
    s = ImageDraw.Draw(canvas)
    tc = col + (110,)
    for (x, y, dx, dy) in [(30, 30, 1, 1), (W - 30, 30, -1, 1), (30, H - 30, 1, -1), (W - 30, H - 30, -1, -1)]:
        s.line([(x, y + dy * 34), (x, y), (x + dx * 34, y)], fill=tc, width=2)

# ------------------------------------------------------------------ rich text (word-by-word)
def layout(items, maxw, lh, cx, top):
    """items: list of dict(text,fn,size,wg). returns list of (x_left, baseline_y)"""
    lines = [[]]; widths = [0]
    for it in items:
        wl = tlen(it['text'], it['fn'], it['size'], it['wg'])
        sp = tlen(' ', it['fn'], it['size'], it['wg']) * 1.05
        cur = widths[-1]
        if lines[-1] and (cur + sp + wl > maxw or it.get('nl')):
            lines.append([]); widths.append(0); cur = 0
        if lines[-1]: cur += sp
        lines[-1].append((it, cur)); widths[-1] = cur + wl
    pos = []
    for li, ln in enumerate(lines):
        x0 = cx - widths[li] / 2
        for it, ox in ln:
            pos.append((x0 + ox, top + li * lh))
    return pos, len(lines)

def rich(canvas, items, pos, t, rise=16, dur=0.22, glowcol=None, a=1.0, dx=0, dy=0, scale=1.0, sc_c=(540, 960)):
    for it, (x, y) in zip(items, pos):
        k = ramp(t, it['t'], it['t'] + dur)
        if k <= 0: continue
        pop = 1.0
        if it.get('key'):
            pk = (t - it['t']) / 0.35
            pop = 1 + 0.12 * math.sin(math.pi * cl(pk)) if 0 < pk < 1 else 1.0
        xx_ = sc_c[0] + (x - sc_c[0]) * scale + dx; yy_ = sc_c[1] + (y - sc_c[1]) * scale + dy + rise * (1 - eout(k))
        sz = it['size'] * scale
        wl = tlen(it['text'], it['fn'], it['size'], it['wg']) * scale
        g = None
        if it.get('key') and glowcol: g = (glowcol, 14, 0.9)
        text_at(canvas, it['text'], it['fn'], it['size'], it['wg'], it['col'], xx_ + wl / 2, yy_, a * k, 'c', scale=scale * pop, glow=g)

def words_between(t0, t1):
    return [w for w in WORDS if t0 - 1e-6 <= w[1] <= t1 + 1e-6]

# ------------------------------------------------------------------ SCENE 1: gancho
@lru_cache(2)
def s1_layers():
    s = SS(W, H)
    gl = C(GOLDB, 150)
    s.line([(110, 1240), (540, 1030), (970, 1240)], gl, 5)
    s.line([(170, 1210), (170, 1700)], gl, 4); s.line([(910, 1210), (910, 1700)], gl, 4)
    s.line([(60, 1702), (1020, 1702)], C(GOLDB, 120), 3)
    gc = C(GOLDB)
    figure(s, 205, 1700, 280, gc, 'shepherd', 1)
    figure(s, 300, 1700, 250, gc, 'shepherd', 1)
    figure(s, 400, 1700, 330, gc, 'joseph', 1)
    figure(s, 488, 1700, 300, gc, 'mary', 1)
    manger(s, 578, 1700, 150, gc, C((255, 240, 205)))
    nat = s.out()
    k = SS(W, H)
    for x, h, gift_ in [(700, 325, 1), (800, 345, 1), (905, 315, 1)]:
        hx, hy, hr = figure(k, x, 1700, h, gc, 'king', -1)
        crown(k, hx, hy, hr, gc)
        gift(k, x - 52, 1700 - h * 0.42, 38, C((255, 226, 160)))
    kings = k.out()
    return nat, kings

def scene1(t):
    cv = bg_night().copy()
    z = 1.04 + 0.025 * t; cx = 540 + 14 * math.sin(t * 0.5); cy = 960 - 6 * t
    draw_bigword(cv, 'MAGOS', t, True)
    draw_stars(cv, t, z, cx, cy)
    # star
    sx, sy = w2s(540, 470, 1 + (z - 1) * 0.6, cx, cy)
    tw = 1 + 0.08 * math.sin(t * 5.0) + 0.25 * math.exp(-((t - 0.3) / 0.25) ** 2)
    blob(cv, sx, sy, 140 * tw, 140 * tw, (255, 220, 150, 120), 60)
    s = SS(W, H); star4(s, sx, sy, 70 * tw, C((255, 240, 205)), 0.12); s.ell(sx, sy, 10, 10, fill=(255, 255, 240, 255))
    cv.alpha_composite(s.out())
    # beam from star to manger
    nat, kings = s1_layers()
    cv.alpha_composite(cam(nat, z, cx, cy))
    mx, my = w2s(578, 1650, z, cx, cy)
    blob(cv, mx, my, 120, 60, (255, 220, 150, 110), 40)
    # kings leave after freeze
    k = ramp(t, 6.9, 7.6)
    kl = cam(kings, z, cx - 260 * eout(k), cy)
    paste(cv, kl, 0, 0, 1 - k)
    # center text
    a = 1 - ramp(t, 6.95, 7.3)
    k1 = eout(t / 0.5) if t > 0 else 0
    text_at(cv, 'Los reyes magos', 'CormorantGaramond', 96, 400, (246, 238, 222), 540, 860 - 6 * t, a * (0.6 + 0.4 * k1))
    fit = 64
    while tlen('NUNCA LLEGARON AL PESEBRE', 'Cinzel', fit, 800) > 990: fit -= 1
    text_at(cv, 'NUNCA LLEGARON AL PESEBRE', 'Cinzel', fit, 800, GOLDB, 540, 965 - 6 * t, a, glow=(GOLDB, 16, 0.55), scale=1 + 0.02 * math.sin(t))
    return cv

# ------------------------------------------------------------------ SCENE 2: magos, no reyes
CONST = [
    ([(150, 380), (250, 330), (350, 360), (420, 300), (520, 330), (470, 430), (350, 360)], 7.7),
    ([(640, 260), (720, 340), (840, 310), (930, 380), (880, 470), (760, 450), (720, 340)], 9.4),
    ([(110, 640), (200, 560), (300, 600), (260, 700), (380, 760)], 11.3),
    ([(700, 620), (800, 560), (900, 640), (960, 560), (1010, 700)], 12.8),
    ([(400, 950), (480, 880), (560, 930), (650, 860)], 13.9),
]
@lru_cache(2)
def s2_tower():
    s = SS(1300, 2200)
    o = 110
    dk = (9, 17, 30, 255); gl = C(GOLDB, 200)
    steps = [(330, 1640, 1300, 2200), (430, 1470, 1150, 1640), (530, 1330, 1020, 1470)]
    for x0, y0, x1, y1 in steps:
        s.rect(x0 + o, y0, x1 + o, y1, fill=dk, outline=gl, width=3)
        for xx_ in range(x0 + 30, x1, 60): s.line([(xx_ + o, y0 + 10), (xx_ + o, y1 - 4)], C(GOLDB, 40), 2)
    s.poly([(560 + o, 1330), (690 + o, 1230), (990 + o, 1230), (990 + o, 1330)], fill=dk, outline=gl, width=2)
    s.line([(470 + o, 1640), (560 + o, 1470)], gl, 3)
    gc = C(GOLDB)
    heads = []
    for x, h in [(640, 230), (745, 250), (850, 225)]:
        heads.append(figure(s, x + o, 1232, h, gc, 'magus', -1))
    s.line([(745 + o - 20, 1232 - 250 * 0.6), (745 + o - 95, 1232 - 250 * 1.02)], gc, 9)
    return s.out(), [(hx - o, hy, hr) for hx, hy, hr in heads]

def scene2(t):
    cv = bg_night().copy()
    lt = t - 7.3
    z = 1.0 + 0.012 * lt; cx = 540 + 25 * math.sin(lt * 0.35); cy = 1000 - 10 * lt
    draw_bigword(cv, 'MAGOS', t, True)
    draw_stars(cv, t, z, cx, cy)
    # constellations (back layer parallax 0.6)
    zb = 1 + (z - 1) * 0.6; cxb = 540 + (cx - 540) * 0.6; cyb = 960 + (cy - 960) * 0.6
    s = SS(W, H)
    for pts, t0 in CONST:
        n = len(pts) - 1
        for i in range(n):
            k = ramp(t, t0 + i * 0.28, t0 + i * 0.28 + 0.32)
            if k <= 0: continue
            p0 = w2s(*pts[i], zb, cxb, cyb); p1 = w2s(*pts[i + 1], zb, cxb, cyb)
            pe = (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))
            s.line([p0, pe], C(GOLDB, 170), 2.4)
        for i, p in enumerate(pts):
            k = ramp(t, t0 + (i - 1) * 0.28, t0 + (i - 1) * 0.28 + 0.2)
            if k > 0:
                q = w2s(*p, zb, cxb, cyb); s.ell(q[0], q[1], 5 * k, 5 * k, fill=(255, 236, 190, 255))
    ov = s.out()
    g = ov.filter(ImageFilter.GaussianBlur(6))
    cv.alpha_composite(g); cv.alpha_composite(ov)
    tower, heads = s2_tower()
    zt = 1 + (z - 1) * 1.3
    cv.alpha_composite(cam(tower, zt, cx + 110 + (cx - 540) * 0.3, cy))
    # crowns dissolving
    kd = ramp(t, 8.45, 9.5)
    s = SS(W, H)
    for i, (hx, hy, hr) in enumerate(heads):
        px, py = w2s(hx + 110, hy, zt, cx + 110 + (cx - 540) * 0.3, cy)
        if kd < 1:
            crown(s, px, py - hr * zt * 1.0 - 10 * kd, hr * zt, C(GOLDB, 255 * (1 - kd)))
    cv.alpha_composite(s.out())
    if 8.3 < t < 11.5:
        r = random.Random(1)
        for i, (hx, hy, hr) in enumerate(heads):
            px, py = w2s(hx + 110, hy, zt, cx + 110 + (cx - 540) * 0.3, cy)
            for j in range(26):
                st = 8.45 + r.uniform(0, 0.8); life = r.uniform(1.0, 2.0)
                k = (t - st) / life
                if 0 < k < 1:
                    x = px + r.uniform(-24, 24) + r.uniform(-60, 60) * k
                    y = py - hr * 1.4 - r.uniform(40, 220) * eout(k)
                    im = dot(r.choice([1.0, 1.5, 2.0]), GOLDB)
                    paste(cv, im, x - im.width / 2, y - im.height / 2, (1 - k))
    # verse
    vw = words_between(10.5, 12.6)
    items = []
    for w, a_, b_ in vw:
        tx = w.replace('«', '').replace('»', '').rstrip(',.')
        items.append(dict(text=tx, fn='CormorantGaramond', size=88, wg=600, col=GOLDB, t=a_ - 0.05, key=norm(tx) == 'magos'))
    items[0]['text'] = '«' + items[0]['text']; items[-1]['text'] = items[-1]['text'] + '»'
    pos, nl = layout(items, 900, 104, 540, 760)
    va = 1 - ramp(t, 15.2, 15.6)
    blob(cv, 540, 800, 470, 180, (5, 10, 20, 170), 60, ramp(t, 10.3, 10.8) * va)
    rich(cv, items, pos, t, glowcol=GOLDB, a=va)
    text_at(cv, 'Mateo 2:1 (RVR1960)', 'Cinzel', 40, 700, GOLDB, 540, 760 + nl * 104 + 10, ramp(t, 12.9, 13.3) * va, track=2)
    return cv

# ------------------------------------------------------------------ SCENE 3: ¿eran tres?
GROUP = [(330, 250, 0.5), (420, 290, 0.9), (505, 260, 0.6), (585, 300, 0.95), (665, 255, 0.55), (745, 280, 0.85), (230, 235, 0.4), (840, 240, 0.45)]
@lru_cache(2)
def s3_three():
    s = SS(W, H)
    for x, h in [(420, 290), (540, 305), (660, 285)]:
        figure(s, x, 1250, h, C(GOLDB), 'magus', 1)
    return s.out()
@lru_cache(2)
def s3_group():
    out = []
    for x, h, _ in GROUP:
        s = SS(W, H); figure(s, x, 1250, h, C(GOLDB), 'magus', 1 if x < 540 else -1); out.append(s.out())
    return out
CH = [(215, 'ORO', 'oro,'), (540, 'INCIENSO', 'incienso'), (865, 'MIRRA', 'mirra.')]
@lru_cache(4)
def chest(lit):
    s = SS(300, 260)
    col = C(GOLDB) if lit else C((120, 98, 60))
    dk = (20, 30, 46, 255)
    s.rect(30, 110, 270, 240, fill=dk, outline=col, width=4)
    s.poly([(24, 112), (276, 112), (258, 52), (42, 52)], fill=dk, outline=col)
    s.line([(24, 112), (276, 112), (258, 52), (42, 52), (24, 112)], col, 4)
    s.line([(150, 52), (150, 240)], col, 4)
    s.rect(132, 118, 168, 150, fill=col)
    for x in (60, 240): s.line([(x, 112), (x, 240)], col, 3)
    return s.out()

def scene3(t):
    cv = bg_night().copy()
    lt = t - 15.6
    push = ramp(t, 27.5, 28.32)
    z = 1.0 + 0.008 * lt + 0.22 * push; cx = 540 + 20 * math.sin(lt * 0.3); cy = 1000 - 6 * lt + 120 * push
    draw_bigword(cv, 'MAGOS', t, True)
    draw_stars(cv, t, z, cx, cy)
    t3 = 1 - ramp(t, 16.8, 17.4)
    dimg = 1 - 0.55 * ramp(t, 22.4, 23.0)
    if t3 > 0: paste(cv, cam(s3_three(), z, cx, cy), 0, 0, t3)
    if t3 < 1:
        for i, L in enumerate(s3_group()):
            fl = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 1.7 + i * 1.9))
            paste(cv, cam(L, z, cx, cy), 0, 0, (1 - t3) * fl * GROUP[i][2] * dimg)
        qa = ramp(t, 17.2, 17.6) * (1 - ramp(t, 22.3, 22.8))
        qx, qy = w2s(540, 905, z, cx, cy)
        text_at(cv, '?', 'Cinzel', 300, 900, GOLDB, qx, qy, qa, glow=(GOLDB, 24, 0.8), scale=(1 + 0.05 * math.sin(t * 3)) * z)
    # chests
    for i, (x, lab, wd) in enumerate(CH):
        ta = wt(wd, 20)
        rise = ramp(t, 18.7 + i * 0.18, 19.3 + i * 0.18)
        if rise <= 0: continue
        px, py = w2s(x, 1560 + 60 * (1 - eout(rise)), z, cx, cy)
        lit = ramp(t, ta - 0.05, ta + 0.25)
        if lit > 0:
            fl = 1 + 0.25 * math.exp(-((t - ta - 0.15) / 0.25) ** 2)
            blob(cv, px, py - 100 * z, 190 * z * fl, 150 * z * fl, (255, 205, 120, 150), 55, lit)
        ci = chest(False)
        cs = ci.resize((int(ci.width * z), int(ci.height * z)), Image.BICUBIC)
        paste(cv, cs, px - cs.width / 2, py - cs.height, rise)
        if lit > 0:
            cl_ = chest(True).resize(cs.size, Image.BICUBIC)
            paste(cv, cl_, px - cs.width / 2, py - cs.height, lit)
            text_at(cv, lab, 'Cinzel', 46, 800, GOLDB, px, py + 70 * z, lit, track=4, glow=(GOLDB, 10, 0.5 * lit))
            if t - ta < 1.2:
                r = random.Random(i)
                for j in range(14):
                    k = (t - ta) / r.uniform(0.6, 1.2)
                    if 0 < k < 1:
                        ang = r.uniform(-2.6, -0.5); d_ = 160 * eout(k)
                        im = dot(r.choice([1.0, 1.5, 2.2]), (255, 230, 170))
                        paste(cv, im, px + d_ * math.cos(ang) - im.width / 2, py - 120 * z + d_ * math.sin(ang), 1 - k)
    # names (gray) + tradition label
    for nm, y_, wdn in [('Melchor', 640, 'Melchor,'), ('Gaspar', 750, 'Gaspar'), ('Baltasar', 860, 'Baltasar')]:
        ta = wt(wdn, 22)
        k = ramp(t, ta - 0.05, ta + 0.3)
        if k > 0:
            text_at(cv, nm, 'CormorantGaramond-Italic', 100, 500, (178, 184, 192), 540 + (cx - 540) * -0.2, y_ + 14 * (1 - eout(k)), k * (1 - push * 0.5))
    k = ramp(t, wt('siglos') - 0.1, wt('siglos') + 0.3)
    if k > 0:
        text_at(cv, 'TRADICIÓN, SIGLOS DESPUÉS', 'Montserrat', 30, 700, (170, 160, 140), 540, 950, k * (1 - push * 0.5), track=5)
        s = ImageDraw.Draw(cv)
        s.line([(330, 972), (330 + 420 * eout(k), 972)], fill=(170, 160, 140, int(150 * k)), width=2)
    return cv

# ------------------------------------------------------------------ SCENE 4: Mateo 2:11 page
V = {
    7: "Entonces Herodes, llamando en secreto a los magos, indagó de ellos diligentemente el tiempo de la aparición de la estrella;",
    8: "y enviándolos a Belén, dijo: Id allá y averiguad con diligencia acerca del niño; y cuando le halléis, hacédmelo saber, para que yo también vaya y le adore.",
    9: "Ellos, habiendo oído al rey, se fueron; y he aquí la estrella que habían visto en el oriente iba delante de ellos, hasta que llegando, se detuvo sobre donde estaba el niño.",
    10: "Y al ver la estrella, se regocijaron con muy grande gozo.",
    11: "Y al entrar en la casa, vieron al niño con su madre María, y postrándose, lo adoraron; y abriendo sus tesoros, le ofrecieron presentes: oro, incienso y mirra.",
    12: "Pero siendo avisados por revelación en sueños que no volviesen a Herodes, regresaron a su tierra por otro camino.",
}
PM, COLW, GUT, LH, FS = 140, 900, 140, 116, 84
PW = PM * 2 + COLW * 2 + GUT
NQ = 17  # words of v11 quoted

@lru_cache(1)
def s4_page():
    cols = [[7, 8, 9], [10, 11, 12]]
    ystart = 470
    lay = {}
    hmax = 0
    for ci, vs in enumerate(cols):
        cx = PM + ci * (COLW + GUT) + COLW / 2
        y = ystart
        for v in vs:
            items = [dict(text=w, fn='CormorantGaramond', size=FS, wg=600 if v == 11 else 500) for w in V[v].split()]
            pos, nl = layout(items, COLW, LH, cx, y)
            # left-align instead of centered for page look, except keep centered for v11 (matches big verse)
            lay[v] = (items, pos, nl, cx, y)
            y += nl * LH + 70
        hmax = max(hmax, y)
    PH = int(hmax + 120)
    rest = SS(PW, PH, 1)
    rest.rect(20, 20, PW - 20, PH - 20, fill=(240, 232, 214, 255), outline=C(GOLD, 200), width=4)
    rest.rect(44, 44, PW - 44, PH - 44, outline=C(GOLD, 120), width=2)
    rest.line([(PM + COLW + GUT / 2, 420), (PM + COLW + GUT / 2, PH - 110)], C(GOLD, 120), 2)
    restim = rest.out()
    text_at(restim, 'MATEO 2', 'Cinzel', 140, 800, NAVY, PW / 2, 250, 1, track=10)
    text_at(restim, 'SANTA BIBLIA · REINA-VALERA 1960', 'Cinzel', 40, 600, GOLD, PW / 2, 340, 1, track=6)
    v11 = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    for v, (items, pos, nl, cx, y) in lay.items():
        tgt = v11 if v == 11 else restim
        if v == 11:
            x0 = min(p[0] for p in pos); x1 = max(p[0] + tlen(it['text'], it['fn'], it['size'], it['wg']) for it, p in zip(items, pos))
            hl = SS(PW, PH, 1); hl.rect(x0 - 40, y - FS - 30, x1 + 40, y + (nl - 1) * LH + 50, fill=C(GOLDB, 70), r=18)
            restim.alpha_composite(hl.out())
        text_at(restim, str(v), 'Cinzel', 46, 800, GOLD, min(p[0] for p in pos) - 34, y - 40, 1, align='r')
        for i, (it, (x, yy_)) in enumerate(zip(items, pos)):
            if v == 11 and i < NQ: continue
            col = (40, 52, 70) if v != 11 else (90, 80, 62)
            text_at(tgt if v != 11 else restim, it['text'], it['fn'], it['size'], it['wg'], col, x + tlen(it['text'], it['fn'], it['size'], it['wg']) / 2, yy_, 1)
    return restim, lay, PH

def v11_items(t_hl=True):
    restim, lay, PH = s4_page()
    items, pos, nl, cx, y = lay[11]
    qw = words_between(29.0, 34.5)
    out = []
    for i in range(NQ):
        tx = items[i]['text']
        if i == NQ - 1: tx = 'adoraron.'
        key = norm(tx) in ('casa', 'niño')
        out.append(dict(text=tx, fn='CormorantGaramond', size=FS, wg=700 if key else 600, col=(214, 168, 72) if key else GOLD, t=qw[i][1] - 0.04, key=key))
    return out, pos[:NQ], (cx, y, nl)

def scene4(t):
    cv = bg_paper('cream').copy()
    restim, lay, PH = s4_page()
    items, pos, (vcx, vy, vnl) = v11_items()
    c0 = (vcx, vy + (vnl - 1) * LH / 2 - 30)
    pull = ramp(t, 35.25, 36.45)
    zf = min(1000 / PW, 1440 / PH)
    z = math.exp(lerp(math.log(1.0), math.log(zf), pull)) * (1 + 0.01 * max(0, t - 36.45))
    cx = lerp(c0[0] + 18 * math.sin(t * 0.4), PW / 2, pull); cy = lerp(c0[1] + 8 * (t - 29) - 30, PH / 2 - 70 / zf, pull)
    draw_bigword(cv, 'CASA', t, False)
    if pull > 0:
        if z < 0.75:
            half = restim.resize((restim.width // 2, restim.height // 2), Image.LANCZOS) if not hasattr(scene4, 'half') else scene4.half
            scene4.half = half
            L = cam(half, z * 2, cx / 2, cy / 2)
        else:
            L = cam(restim, z, cx, cy)
        paste(cv, L, 0, 0, pull ** 0.7)
    # quoted words drawn live with camera mapping
    s_ = z
    dx = 540 - cx * z; dy = 960 - cy * z
    for it, (x, y) in zip(items, pos):
        k = ramp(t, it['t'], it['t'] + 0.22)
        if k <= 0: continue
        if it['text'] == 'adoraron.' and pull > 0.35: it = dict(it, text='adoraron;')
        wl = tlen(it['text'], it['fn'], it['size'], it['wg'])
        sx, sy = (x + wl / 2) * z + dx, (y + 16 * (1 - eout(k))) * z + dy
        pop = 1.0
        if it['key']:
            pk = (t - it['t']) / 0.4
            pop = 1 + 0.14 * math.sin(math.pi * cl(pk)) if 0 < pk < 1 else 1.0
        g = ((230, 180, 80), 16, 0.85 * (1 - pull * 0.6)) if it['key'] else None
        text_at(cv, it['text'], it['fn'], it['size'], it['wg'], it['col'], sx, sy, k, scale=s_ * pop, glow=g)
        if it['key']:
            ku = ramp(t, it['t'] + 0.15, it['t'] + 0.5)
            d = ImageDraw.Draw(cv)
            if ku > 0:
                d.line([(sx - wl / 2 * z, sy + 16 * z), (sx - wl / 2 * z + wl * z * ku, sy + 16 * z)], fill=(214, 168, 72, 230), width=max(2, int(5 * z)))
    # citation
    ca = ramp(t, 35.1, 35.4) * (1 - ramp(t, 35.4, 35.9))
    cyy = (vy + (vnl - 1) * LH + 110) * z + dy
    text_at(cv, 'Mateo 2:11 (RVR1960)', 'Cinzel', 48, 800, GOLD, 540, cyy, ca, track=3)
    if t > 35.7:
        text_at(cv, 'MATEO 2:11', 'Cinzel', 46, 800, GOLD, 540, 1820 - 30, ramp(t, 35.9, 36.4), track=6)
    return cv

# ------------------------------------------------------------------ SCENE 5: casa vs establo
@lru_cache(1)
def s5_art():
    s = SS(W, H)
    nv = C(NAVY, 230)
    # stable (left)
    s.line([(70, 860), (290, 700), (510, 860)], nv, 4)
    s.line([(100, 840), (100, 1160)], nv, 4); s.line([(480, 840), (480, 1160)], nv, 4)
    s.line([(60, 1162), (520, 1162)], nv, 4)
    for x in range(120, 470, 34): s.line([(x, 870), (x + 10, 1150)], C(NAVY, 60), 2)
    s.line([(205, 1160), (290, 1080), (375, 1160)], nv, 3)
    s.poly([(200, 1080), (380, 1080), (360, 1110), (220, 1110)], outline=nv, width=3)
    for x in range(215, 370, 16): s.line([(x, 1080), (x + 8, 1066)], nv, 2)
    # house (right)
    s.rect(630, 830, 1000, 1162, outline=nv, width=4)
    s.rect(615, 800, 1015, 832, outline=nv, width=4)
    for x in range(640, 1000, 46): s.rect(x, 784, x + 22, 800, outline=nv, width=3)
    s.line([(1000, 1162), (1040, 1162)], nv, 4)
    s.poly([(690, 1162), (690, 1020), (740, 980), (790, 1020), (790, 1162)], outline=nv, width=4)
    s.rect(860, 930, 950, 1010, outline=nv, width=4)
    s.line([(905, 930), (905, 1010)], nv, 3)
    s.line([(580, 1162), (1050, 1162)], nv, 3)
    return s.out()

def scene5(t):
    cv = bg_paper('cream').copy()
    lt = t - 36.9
    z = 1.0 + 0.01 * lt; cx = 540 + 10 * math.sin(lt * 0.5); cy = 980 + 4 * lt
    draw_bigword(cv, 'CASA', t, False)
    ta_casa = wt('casa', 38)
    lit = ramp(t, ta_casa - 0.1, ta_casa + 0.4)
    for (x, y, rx, ry) in [(905, 970, 110, 90), (740, 1080, 90, 110)]:
        p = w2s(x, y, z, cx, cy)
        blob(cv, p[0], p[1], rx * z, ry * z, (240, 190, 100, 190), 40, lit)
    # windows fill
    s = SS(W, H)
    if lit > 0:
        a = int(200 * lit)
        p0 = w2s(862, 932, z, cx, cy); p1 = w2s(948, 1008, z, cx, cy); s.rect(*p0, *p1, fill=(232, 182, 90, a))
        pts = [w2s(*q, z, cx, cy) for q in [(692, 1160), (692, 1021), (740, 983), (788, 1021), (788, 1160)]]
        s.poly(pts, fill=(232, 182, 90, a))
    cv.alpha_composite(s.out())
    cv.alpha_composite(cam(s5_art(), z, cx, cy))
    d = SS(W, H)
    p0 = w2s(540, 690, z, cx, cy); p1 = w2s(540, 1200, z, cx, cy)
    d.line([p0, p1], C(GOLD, 200), 3)
    # strike establo
    ta = wt('establo.') + 0.15
    for i, (a_, b_) in enumerate([((70, 720), (510, 1190)), ((510, 720), (70, 1190))]):
        k = ramp(t, ta + i * 0.22, ta + i * 0.22 + 0.3)
        if k > 0:
            q0 = w2s(*a_, z, cx, cy); q1 = w2s(*b_, z, cx, cy)
            d.line([q0, (lerp(q0[0], q1[0], k), lerp(q0[1], q1[1], k))], C((200, 150, 60), 240), 10)
    ov = d.out(); cv.alpha_composite(ov)
    la, lb = w2s(290, 1250, z, cx, cy), w2s(815, 1250, z, cx, cy)
    text_at(cv, 'ESTABLO', 'Cinzel', 50, 700, NAVY, la[0], la[1], ramp(t, 37.1, 37.5) * (1 - 0.5 * ramp(t, ta, ta + 0.5)), track=6)
    text_at(cv, 'CASA', 'Cinzel', 62, 900, GOLD, lb[0], lb[1], ramp(t, ta_casa - 0.1, ta_casa + 0.25), track=8, glow=((220, 170, 70), 12, 0.6))
    # recién nacido -> niño
    tr = wt('recién')
    k = ramp(t, tr - 0.1, tr + 0.25)
    if k > 0:
        p = w2s(540, 1450, z, cx, cy)
        text_at(cv, 'recién nacido', 'CormorantGaramond', 112, 600, NAVY, p[0], p[1] + 14 * (1 - eout(k)), k * (1 - 0.45 * ramp(t, tr + 0.9, tr + 1.3)))
        ks = ramp(t, tr + 0.65, tr + 0.95)
        if ks > 0:
            wl = tlen('recién nacido', 'CormorantGaramond', 112, 600) * z
            dd = ImageDraw.Draw(cv)
            dd.line([(p[0] - wl / 2 - 10, p[1] - 34), (p[0] - wl / 2 - 10 + (wl + 20) * ks, p[1] - 34)], fill=(200, 150, 60, 240), width=9)
    tn = wt('niño.', 40)
    k = ramp(t, tn - 0.08, tn + 0.25)
    if k > 0:
        p = w2s(540, 1665, z, cx, cy)
        pop = 1 + 0.12 * math.sin(math.pi * cl((t - tn) / 0.4))
        text_at(cv, 'niño', 'CormorantGaramond', 150, 700, (200, 150, 55), p[0], p[1], k, scale=pop, glow=((225, 175, 75), 16, 0.8))
    return cv

# ------------------------------------------------------------------ SCENE 6: mapa + línea de tiempo
def catmull(pts, n=24):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in range(2)))
    out.append(pts[-1])
    return out
ROUTE = catmull([(985, 830), (840, 690), (650, 600), (470, 610), (330, 700), (232, 820), (215, 905)])
JER, BEL = (232, 820), (215, 905)
@lru_cache(1)
def s6_map():
    s = SS(W, H)
    sea = [(0, 380), (130, 390), (165, 520), (150, 680), (175, 820), (150, 960), (170, 1120), (120, 1260), (0, 1260)]
    s.poly(sea, fill=(150, 170, 172, 110))
    for i in range(6):
        y = 500 + i * 120
        s.line([(20, y), (60, y - 8), (100, y)], (90, 110, 120, 110), 2)
    nv = C(NAVY, 170)
    s.line(sea[:-1], nv, 3)
    s.line(catmull([(600, 380), (640, 500), (700, 620), (760, 760), (850, 900), (930, 1000)], 12), C((80, 110, 130), 200), 4)
    s.line(catmull([(700, 380), (760, 480), (800, 600), (870, 720), (930, 860), (960, 980)], 12), C((80, 110, 130), 200), 4)
    r = random.Random(2)
    for _ in range(40):
        x, y = r.uniform(280, 1040), r.uniform(420, 1250)
        s.arc(x, y, 18, 200, 340, (150, 120, 70, 90), 2)
    s.rect(30, 340, 1050, 1290, outline=C(GOLD, 160), width=3)
    # compass
    cx_, cy_ = 960, 1200
    star4(s, cx_, cy_, 50, C(GOLD, 200), 0.22)
    s.ell(cx_, cy_, 22, 22, outline=C(GOLD, 200), width=2)
    out = s.out()
    for txt, x, y, sz in [('MAR', 80, 700, 26), ('GRANDE', 80, 732, 22), ('MESOPOTAMIA', 760, 560, 30), ('PERSIA', 960, 900, 30), ('ORIENTE', 930, 790, 24)]:
        text_at(out, txt, 'Cinzel', sz, 700, (60, 70, 85) if txt != 'ORIENTE' else GOLD, x, y, 0.85, track=4)
    text_at(out, 'N', 'Cinzel', 26, 800, GOLD, 960, 1135, 1)
    return out

def palace(s, x, y, col):
    s.rect(x - 110, y - 90, x + 110, y, fill=col)
    s.rect(x - 130, y - 108, x + 130, y - 90, fill=col)
    for k in (-80, 0, 80):
        s.ell(x + k, y - 112, 26 if k else 40, 30 if k else 50, fill=col)
        s.rect(x + k - 4, y - 175 if not k else y - 150, x + k + 4, y - 120, fill=col)
    s.rect(x - 150, y - 60, x - 110, y, fill=col); s.rect(x + 110, y - 60, x + 150, y, fill=col)

TL = [(200, 'Noche del nacimiento:', 'pastores', '(Lucas 2)', 'pastores'),
      (540, 'Meses después:', 'magos en la casa', '(Mateo 2)', 'magos'),
      (880, 'Herodes:', 'de dos años para abajo', '(Mateo 2:16)', 'Herodes')]

def scene6(t):
    cv = bg_paper('parch').copy()
    lt = t - 41.75
    z = 1.0 + 0.006 * lt; cx = 540 + 12 * math.sin(lt * 0.4); cy = 960 + 3 * lt
    cv.alpha_composite(cam(s6_map(), z, cx, cy))
    # cities
    s = SS(W, H)
    for (x, y), nm in [(JER, 'JERUSALÉN'), (BEL, 'BELÉN')]:
        p = w2s(x, y, z, cx, cy); s.ell(p[0], p[1], 9, 9, fill=C(NAVY), outline=C(GOLD), width=2)
    # route
    t_r0, t_r1 = wt('magos', 45) - 0.2, wt('tarde.') + 0.1
    k = ramp(t, t_r0, t_r1)
    if k > 0:
        n = max(2, int(len(ROUTE) * k))
        pts = [w2s(*p, z, cx, cy) for p in ROUTE[:n]]
        for i in range(0, len(pts) - 1, 2):
            s.line([pts[i], pts[i + 1]], C((185, 140, 55)), 6)
    cv.alpha_composite(s.out())
    for (x, y), nm, dxl in [(JER, 'JERUSALÉN', 30), (BEL, 'BELÉN', 30)]:
        p = w2s(x, y, z, cx, cy)
        text_at(cv, nm, 'Cinzel', 30, 800, NAVY, p[0] + dxl, p[1] + 10, 1, align='l', track=3)
    if k > 0:
        n = max(2, int(len(ROUTE) * k))
        hx, hy = w2s(*ROUTE[n - 1], z, cx, cy)
        blob(cv, hx, hy - 50, 70, 70, (255, 210, 120, 200), 26)
        s2 = SS(W, H); star4(s2, hx, hy - 50, 34, C((255, 236, 190)), 0.15); cv.alpha_composite(s2.out())
    # shepherds ring at Belén
    tp = wt('pastores')
    kp = ramp(t, tp - 0.1, tp + 0.4)
    if kp > 0:
        p = w2s(*BEL, z, cx, cy)
        ph = ((t - tp) % 1.4) / 1.4
        d = ImageDraw.Draw(cv)
        rr = 14 + 50 * ph
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=GOLD + (int(220 * (1 - ph) * kp),), width=3)
        text_at(cv, 'PASTORES · LUCAS 2', 'Montserrat', 24, 800, GOLD, p[0] + 30, p[1] + 48, kp * (1 - ramp(t, 45.3, 45.8)), align='l', track=2)
    # Herodes palace
    th = wt('Herodes')
    kh = ramp(t, th - 0.1, th + 0.5)
    if kh > 0:
        s3 = SS(W, H)
        p = w2s(470, 1140, z, cx, cy)
        palace(s3, p[0], p[1] + 30 * (1 - eout(kh)), C(NAVY, int(235 * kh)))
        hx = p[0]; hy = p[1] - 6
        hh = figure(s3, hx + 175, p[1] + 30 * (1 - eout(kh)), 120, C(NAVY, int(235 * kh)), 'king', -1)
        crown(s3, hh[0], hh[1], hh[2], C(NAVY, int(235 * kh)))
        blob(cv, p[0] + 40, p[1] - 70, 230, 120, (255, 225, 160, 120), 40, kh)
        cv.alpha_composite(s3.out())
        text_at(cv, 'HERODES', 'Cinzel', 28, 800, NAVY, p[0] + 20, p[1] + 40, kh, track=4)
    # timeline
    ty = 1450
    d = SS(W, H)
    d.line([(140, ty), (940, ty)], C((150, 130, 95), 200), 4)
    nodes = [wt('pastores') - 0.05, wt('después,', 46) - 0.1, wt('Herodes') - 0.05]
    prog = 0
    if t > nodes[0]:
        prog = 200 + 340 * ramp(t, nodes[0] + 0.2, nodes[1]) + 340 * ramp(t, nodes[1] + 0.2, nodes[2])
        d.line([(140, ty), (prog, ty)], C((200, 150, 55)), 7)
    for i, (x, l1, l2, l3, _) in enumerate(TL):
        on = ramp(t, nodes[i], nodes[i] + 0.3)
        d.ell(x, ty, 18, 18, fill=C((200, 150, 55)) if on > 0.5 else (236, 224, 198, 255), outline=C(GOLD), width=4)
    for i, (x, l1, l2, l3, _) in enumerate(TL):
        on = ramp(t, nodes[i], nodes[i] + 0.3)
        if on > 0: blob(cv, x, ty, 40, 40, (255, 200, 110, 200), 16, on)
    cv.alpha_composite(d.out())
    tda = wt('dos', 50)
    for i, (x, l1, l2, l3, _) in enumerate(TL):
        on = ramp(t, nodes[i], nodes[i] + 0.35)
        a = 0.35 + 0.65 * on
        yo = 10 * (1 - eout(on))
        text_at(cv, l1, 'Montserrat', 26, 800, NAVY, x, ty + 70 + yo, a)
        hi = (i == 2 and t > tda)
        text_at(cv, l2, 'CormorantGaramond', 38 if i != 2 else 34, 700, (176, 128, 40) if hi else (50, 60, 76), x, ty + 116 + yo, a, glow=((220, 170, 70), 8, 0.6 * ramp(t, tda, tda + 0.3)) if i == 2 else None)
        text_at(cv, l3, 'Cinzel', 24, 700, GOLD, x, ty + 156 + yo, a, track=2)
    text_at(cv, 'LÍNEA DE TIEMPO', 'Cinzel', 26, 700, GOLD, 540, ty - 60, 0.9, track=8)
    return cv

# ------------------------------------------------------------------ SCENE 7: el giro
@lru_cache(1)
def s7_ext():
    s = SS(W, H)
    dk = (10, 16, 28, 255); gl = C(GOLDB, 200)
    s.rect(-10, 1500, W + 10, H, fill=(8, 12, 22, 255))
    s.rect(300, 1020, 860, 1500, fill=dk, outline=gl, width=4)
    s.rect(280, 990, 880, 1022, fill=dk, outline=gl, width=4)
    for x in range(300, 860, 50): s.rect(x, 970, x + 24, 990, fill=dk, outline=gl, width=2)
    s.rect(100, 1200, 300, 1500, fill=dk, outline=C(GOLDB, 120), width=3)
    s.rect(860, 1250, 1010, 1500, fill=dk, outline=C(GOLDB, 120), width=3)
    s.poly([(500, 1500), (500, 1330), (580, 1270), (660, 1330), (660, 1500)], fill=(240, 190, 110, 255))
    s.rect(720, 1120, 810, 1200, fill=(240, 190, 110, 255))
    s.rect(380, 1120, 450, 1190, fill=(200, 150, 80, 200))
    return s.out()

def bowing(s, x, y, h, b, col, face=1):
    ang = math.radians(lerp(10, 50, b))
    s.poly([(x - face * h * 0.30, y), (x - face * h * 0.28, y - h * 0.10), (x - face * h * 0.18, y - h * 0.22),
            (x + face * h * 0.02, y - h * 0.26), (x + face * h * 0.16, y - h * 0.16), (x + face * h * 0.26, y - h * 0.04), (x + face * h * 0.28, y)], fill=col)
    hipx, hipy = x - face * h * 0.12, y - h * 0.20
    L = h * 0.40
    dx_, dy_ = face * math.sin(ang), -math.cos(ang)
    nx_, ny_ = -dy_ * face, dx_ * face  # perpendicular (back side)
    shx, shy = hipx + dx_ * L, hipy + dy_ * L
    wb, wf = h * 0.11, h * 0.08
    s.poly([(hipx - face * nx_ * wb, hipy - ny_ * wb), (shx - face * nx_ * wb * 0.9, shy - ny_ * wb * 0.9), (shx + dx_ * h * 0.04, shy + dy_ * h * 0.04),
            (shx + face * nx_ * wf, shy + ny_ * wf), (hipx + face * nx_ * wf + dx_ * h * 0.05, hipy + ny_ * wf)], fill=col)
    s.ell(hipx, hipy, h * 0.1, h * 0.1, fill=col)
    s.ell(shx, shy, h * 0.085, h * 0.08, fill=col)
    a2 = ang + 0.35 + 0.5 * b
    hd = h * 0.07
    hx, hy = shx + face * h * 0.115 * math.sin(a2), shy - h * 0.115 * math.cos(a2)
    s.line([(shx, shy), (hx, hy)], col, h * 0.06)
    s.ell(hx, hy, hd, hd * 1.08, fill=col)
    s.ell(hx - face * hd * 0.2, hy - hd * 0.55, hd * 1.3, hd * 0.75, fill=col)
    ex, ey = shx + face * h * (0.20 - 0.04 * b), shy + h * (0.10 + 0.10 * b)
    s.line([(shx, shy + h * 0.03), (ex, ey)], col, h * 0.055)
    s.ell(ex, ey, h * 0.034, h * 0.034, fill=col)

def scene7(t):
    lt = t - 52.2
    ka = ramp(t, 54.3, 54.9)
    cv = bg_night().copy()
    if ka < 1:
        z = 1.0 + 0.16 * ramp(t, 52.2, 55.0); cx = 580; cy = 1250 - 40 * ramp(t, 52.2, 55)
        draw_bigword(cv, 'CASA', t, True)
        draw_stars(cv, t, z, cx, cy)
        sp = w2s(580, 560, 1 + (z - 1) * 0.5, cx, cy)
        blob(cv, sp[0], sp[1], 110, 110, (255, 220, 150, 120), 45)
        s = SS(W, H); star4(s, sp[0], sp[1], 52, C((255, 240, 205)), 0.12); cv.alpha_composite(s.out())
        dp = w2s(580, 1400, z, cx, cy)
        blob(cv, dp[0], dp[1] + 120, 260, 70, (240, 180, 90, 150), 40)
        gy = w2s(0, 1500, z, cx, cy)[1]
        ImageDraw.Draw(cv).rectangle([0, gy, W, H], fill=(8, 12, 22, 255))
        cv.alpha_composite(cam(s7_ext(), z, cx, cy))
        blob(cv, dp[0], dp[1], 160, 200, (255, 200, 110, 90), 50)
    if ka > 0:
        iv = bg_night(True).copy()
        z = 1.0 + 0.008 * (t - 54.3); cx = 540 + 12 * math.sin(t * 0.3); cy = 960
        draw_bigword(iv, 'CASA', t, True)
        # warm light from door at left
        blob(iv, 40, 1200, 260, 480, (250, 190, 100, 170), 90)
        s = SS(W, H)
        s.rect(-10, 960, 30, 1500, fill=(30, 24, 20, 255))
        s.poly([(0, 1000), (60, 990), (70, 1500), (0, 1500)], fill=(255, 215, 140, 230))
        s.poly([(60, 990), (70, 1500), (1080, 1900), (1080, 1450)], fill=(255, 210, 130, 28))
        s.rect(-5, 1500, W + 5, H, fill=(22, 18, 16, 255))
        s.line([(0, 1500), (W, 1500)], C(GOLDB, 120), 3)
        dk = (12, 14, 22, 255)
        # Mary with child (right)
        mx = 860
        blob(iv, mx - 60, 1320, 200, 160, (255, 225, 160, 170), 45)
        figure(s, mx, 1500, 420, C(GOLDB), 'mary', -1)
        s.ell(mx - 62, 1330, 46, 22, fill=(255, 244, 220, 255))
        s.ell(mx - 100, 1322, 18, 18, fill=(255, 244, 220, 255))
        iv.alpha_composite(s.out())
        s = SS(W, H)
        b = ramp(t, 54.8, 56.6)
        for i, (x, h, ph) in enumerate([(200, 330, 0.0), (420, 350, 0.25), (630, 320, 0.5)]):
            bb = 0.15 + 0.85 * ramp(t, 54.8 + ph, 56.2 + ph)
            bowing(s, x, 1500, h, bb, C(GOLDB, 255), 1)
        for x in (300, 520, 720):
            gift(s, x + 30, 1500, 40, C((255, 226, 160)), C((255, 240, 200)))
        iv.alpha_composite(cam(s.out(), z, cx, cy))
        iv = Image.blend(cv, iv, ka) if ka < 1 else iv
        cv = iv
    # text
    tv_ = [('Vinieron', wt('vino')), ('de', wt('de', 56.6)), ('muy', wt('muy')), ('lejos', wt('lejos'))]
    ia = [dict(text=w, fn='CormorantGaramond-Italic', size=92, wg=500, col=(246, 238, 222), t=a_ - 0.04) for w, a_ in tv_]
    pos, _ = layout(ia, 950, 100, 540, 690)
    blob(cv, 540, 740, 500, 190, (10, 10, 18, 150), 60, ramp(t, 56.2, 56.6))
    rich(cv, ia, pos, t)
    tb_ = [('buscando', wt('buscando')), ('al', wt('al', 57.9)), ('Rey', wt('rey,'))]
    ib = [dict(text=w, fn='Cinzel', size=92, wg=800, col=GOLDB, t=a_ - 0.04, key=(w == 'Rey')) for w, a_ in tb_]
    pos, _ = layout(ib, 1020, 120, 540, 830)
    rich(cv, ib, pos, t, glowcol=GOLDB)
    return cv

# ------------------------------------------------------------------ SCENE 8: pregunta
@lru_cache(1)
def s8_bg():
    s = SS(W, H)
    gc = C(GOLDB, 255)
    s.line([(180, 1560), (540, 1400), (900, 1560)], C(GOLDB, 140), 4)
    figure(s, 430, 1780, 260, gc, 'joseph', 1)
    figure(s, 515, 1780, 230, gc, 'mary', 1)
    manger(s, 600, 1780, 120, gc, C((255, 240, 205)))
    # magi far away on hill (left)
    s.poly([(0, 1720), (250, 1640), (420, 1700), (420, 1920), (0, 1920)], fill=(18, 30, 48, 255))
    for x in (60, 100, 140):
        figure(s, x, 1668 - (x - 60) * 0.15, 90, gc, 'magus', 1)
    return s.out()

def scene8(t):
    cv = bg_night().copy()
    lt = t - 60.8
    z = 1.02 + 0.012 * lt; cx = 540 + 16 * math.sin(lt * 0.45); cy = 960 - 5 * lt
    draw_bigword(cv, 'CASA', t, True)
    draw_stars(cv, t, z, cx, cy)
    paste(cv, cam(s8_bg(), z, cx, cy), 0, 0, 0.55)
    sp = w2s(540, 1250, 1 + (z - 1) * 0.6, cx, cy)
    qw = words_between(61.5, 63.7)
    items = []
    for i, (w, a_, b_) in enumerate(qw):
        tx = w
        if i == 0: tx = '¿En'
        key = norm(w) in ('magos', 'pesebre')
        items.append(dict(text=tx, fn='CormorantGaramond', size=104, wg=600, col=GOLDB if key else (246, 238, 222), t=a_ - 0.04, key=key))
    pos, nl = layout(items, 960, 118, 540, 760)
    blob(cv, 540, 820, 500, 230, (5, 10, 20, 170), 60, ramp(t, 61.2, 61.6))
    rich(cv, items, pos, t, glowcol=GOLDB)
    tc = wt('Cuéntamelo')
    k = ramp(t, tc - 0.05, tc + 0.3)
    if k > 0:
        y = 760 + nl * 118 + 90
        pop = 1 + 0.08 * math.sin(math.pi * cl((t - tc) / 0.35))
        wl = tlen('Cuéntamelo en los comentarios', 'Montserrat', 46, 800)
        s = SS(W, H)
        bx = 570 - wl / 2 - 52; by = y - 16
        s.rect(bx - 30, by - 26, bx + 30, by + 22, outline=C(GOLDB), width=4, r=10)
        s.poly([(bx - 12, by + 20), (bx - 18, by + 40), (bx + 4, by + 20)], fill=C(GOLDB))
        for dxx in (-14, 0, 14): s.ell(bx + dxx, by - 2, 4, 4, fill=C(GOLDB))
        ov = s.out(); paste(cv, ov, 0, 0, k)
        text_at(cv, 'Cuéntamelo en los comentarios', 'Montserrat', 46, 800, GOLDB, 540 + 30, y, k, scale=pop)
    return cv

# ------------------------------------------------------------------ SCENE 9: firma
@lru_cache(1)
def book():
    s = SS(700, 420)
    g = C(GOLD, 230)
    s.line([(350, 90), (350, 380)], g, 4)
    for side in (-1, 1):
        s.line([(350, 90), (350 + side * 140, 60), (350 + side * 300, 80), (350 + side * 300, 360), (350 + side * 140, 345), (350, 380)], g, 4)
        for k in range(5):
            y0 = 130 + k * 42
            s.line([(350 + side * 50, y0 + 6), (350 + side * 150, y0 - 6), (350 + side * 250, y0)], C(GOLD, 140), 3)
    s.poly([(470, 66), (500, 66), (500, 160), (485, 145), (470, 160)], fill=g)
    return s.out()

def scene9(t, part):
    cv = bg_paper('cream').copy()
    lt = t - 65.9
    z = 1.0 + 0.01 * lt
    draw_bigword(cv, 'CASA', t, False)
    b = book()
    bs = b.resize((int(b.width * z), int(b.height * z)), Image.BICUBIC)
    paste(cv, bs, 540 - bs.width / 2, 1320 + 10 * math.sin(t * 1.2) - bs.height / 2, 0.75)
    blob(cv, 540, 1300, 260, 120, (230, 190, 110, 90), 50)
    l1 = [dict(text=w, fn='Montserrat', size=58, wg=900, col=NAVY, t=a_ - 0.04) for w, a_, b_ in words_between(65.9, 66.5)]
    l1 += [dict(text=w, fn='CormorantGaramond', size=104, wg=700, col=NAVY if norm(w) == 'versículo' else GOLD, t=a_ - 0.04) for w, a_, b_ in words_between(66.55, 67.5)]
    if part == 0:
        pos1, _ = layout(l1[:2], 900, 90, 540, 720)
        pos2, _ = layout(l1[2:], 980, 110, 540, 850)
        rich(cv, l1, pos1 + pos2, t)
    else:
        pos1, _ = layout(l1[:2], 900, 60, 540, 505)
        pos2, _ = layout(l1[2:], 980, 80, 540, 650)
        rich(cv, l1, pos1 + pos2, max(t, 69), scale=0.75, sc_c=(540, 600))
        d = ImageDraw.Draw(cv)
        d.line([(400, 700), (680, 700)], fill=GOLD + (150,), width=2)
        l2 = []
        for w, a_, b_ in words_between(67.9, 71.0):
            key = norm(w) in ('media', 'historia')
            l2.append(dict(text=w, fn='CormorantGaramond-Italic' if not key else 'CormorantGaramond', size=88 if not key else 98, wg=500 if not key else 700, col=GOLD if key else NAVY, t=a_ - 0.04, key=key, nl=(w == 'es')))
        pos, _ = layout(l2, 1000, 112, 540, 840)
        rich(cv, l2, pos, t, glowcol=(225, 180, 90))
    return cv

# ------------------------------------------------------------------ compositor
SC = [
    (1, 0.0, 7.6, True, scene1, 'MAGOS'),
    (2, 7.3, 15.9, True, scene2, 'MAGOS'),
    (3, 15.6, 28.9, True, scene3, 'MAGOS'),
    (4, 28.62, 37.4, False, scene4, 'CASA'),
    (5, 36.95, 42.2, False, scene5, 'CASA'),
    (6, 41.75, 52.7, False, scene6, 'CASA'),
    (7, 52.2, 61.3, True, scene7, 'CASA'),
    (8, 60.8, 66.3, True, scene8, 'CASA'),
    (9, 65.9, 72.1, False, None, 'CASA'),
]
TRANS = {2: ('fade', 0.3), 3: ('fade', 0.3), 4: ('page', 0.38), 5: ('page', 0.38), 6: ('page', 0.38), 7: ('fade', 0.4), 8: ('fade', 0.35), 9: ('page', 0.38)}
FREEZES = [(6.6, 0.3), (28.32, 0.3)]

def render_scene(sid, t):
    sc = SC[sid - 1]
    dark = sc[3]
    if sid == 9:
        tp = 67.82
        if t < tp: cv = scene9(t, 0)
        elif t > tp + 0.36: cv = scene9(t, 1)
        else:
            A = scene9(t, 0); B = scene9(t, 1)
            cv = Image.fromarray(page_blend(np.asarray(A.convert('RGB'), np.float32), np.asarray(B.convert('RGB'), np.float32), (t - tp) / 0.36, False).astype(np.uint8)).convert('RGBA')
    else:
        cv = sc[4](t)
    # effects inside scene: dust + corners
    dust(cv, t, dark)
    corners(cv, sid, dark, t)
    arr = np.asarray(cv.convert('RGB'), np.float32)
    R = rays(t, 1.0)
    if dark:
        arr = arr + R * np.array([110, 82, 36], np.float32) * 0.55
    else:
        arr = arr * (1 - R * 0.10) + R * 0.10 * np.array([235, 200, 130], np.float32)
    return arr

def page_blend(A, B, k, dark):
    k = ss(k)
    # diagonal sweep from right to left
    ang = 0.35
    edge = W * 1.4 * (1 - k) - 200
    d = xx + (yy - 960) * ang - edge  # >0 : new page
    m = np.clip(d / 18 + 0.5, 0, 1)[..., None]
    shadow = np.exp(-np.clip(-d, 0, None) / 70)[..., None] * (1 - m) * 0.35 * math.sin(math.pi * k)
    hl = np.exp(-np.abs(d - 20) / 25)[..., None] * 40 * math.sin(math.pi * k)
    out = A * (1 - m) + B * m
    out = out * (1 - shadow) + hl * m
    return out

def scene_at(t):
    act = [s for s in SC if s[1] <= t < s[2]]
    return act

def subtitle(cv, t, dark):
    for s0, e, g in SUBS:
        if s0 <= t < e:
            k = ramp(t, s0, s0 + 0.12) * (1 - ramp(t, e - 0.1, e))
            sc = 0.88 + 0.12 * eout((t - s0) / 0.14)
            col = (255, 255, 255) if dark else NAVY
            kc = GOLDB if dark else GOLD
            items = [dict(text=w[0], fn='Montserrat', size=60, wg=900, col=kc if w[3] else col) for w in g]
            pos, nl = layout(items, 940, 74, 540, 300)
            if dark:
                blob(cv, 540, 280 + (nl - 1) * 37, 470, 70 + nl * 25, (4, 8, 16, 150), 40, k)
            for it, (x, y) in zip(items, pos):
                wl = tlen(it['text'], 'Montserrat', 60, 900)
                xx_ = 540 + (x + wl / 2 - 540) * sc; yy_ = 300 + (y - 300) * sc
                text_at(cv, it['text'], 'Montserrat', 60, 900, it['col'], xx_, yy_, k, scale=sc, stroke=2 if dark else 0, scol=(8, 14, 24))
            return

def frame(i):
    t = i / FPS
    tv = t; fd = 0.0
    for f0, fl in FREEZES:
        if f0 <= t < f0 + fl: tv = f0; fd = 1.0
        elif f0 + fl <= t < f0 + fl + 0.35: fd = 1 - (t - f0 - fl) / 0.35
    act = scene_at(tv)
    if len(act) == 1:
        arr = render_scene(act[0][0], tv); dark = act[0][3]
    else:
        a, b = act[0], act[1]
        typ, dur = TRANS[b[0]]
        k = cl((tv - b[1]) / dur)
        if k <= 0:
            arr = render_scene(a[0], tv); dark = a[3]
        elif k >= 1:
            arr = render_scene(b[0], tv); dark = b[3]
        else:
            A = render_scene(a[0], tv); B = render_scene(b[0], tv)
            arr = page_blend(A, B, k, a[3]) if typ == 'page' else A * (1 - ss(k)) + B * ss(k)
            dark = b[3] if k > 0.5 else a[3]
    cv = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert('RGBA')
    subtitle(cv, t, dark)
    arr = np.asarray(cv.convert('RGB'), np.float32)
    arr = arr * (VIG_D if dark else VIG_L)
    if fd > 0:
        arr = arr * (1 - 0.42 * fd)
    arr = arr + GRAIN[i % 6] * (5.0 if dark else 4.0)
    return arr.clip(0, 255).astype(np.uint8)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'test':
        for tt in sys.argv[2:]:
            Image.fromarray(frame(int(float(tt) * FPS))).save(f'{D}/test/t_{tt}.png')
    elif mode == 'subs':
        for s0, e, g in SUBS: print(f'{s0:6.2f}-{e:6.2f}', ' '.join(('*' if w[3] else '') + w[0] for w in g))
    else:
        import subprocess
        k, n = int(sys.argv[2]), int(sys.argv[3])
        a = NFR * k // n; b = NFR * (k + 1) // n
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', f'{D}/seg/seg{k}.mp4'], stdin=subprocess.PIPE)
        for i in range(a, b):
            p.stdin.write(frame(i).tobytes())
            if (i - a) % 50 == 0: print(k, i, flush=True)
        p.stdin.close(); p.wait()
