import json, math, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

D = os.path.dirname(os.path.abspath(__file__)) + '/..'
FD = D + '/fonts/'
W, H, FPS = 1080, 1920, 24
AUDIO_END = 74.125
NF = int(round(AUDIO_END * FPS))
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
PARCH = (240, 229, 203); GRAYGOLD_D = (168, 150, 112); GRAYGOLD_L = (112, 92, 58)
WORDS = json.load(open(D + '/w/aligned.json'))

def T(i): return WORDS[i][1]
def find(word, after=0.0):
    for w, s, e in WORDS:
        if s >= after - 1e-6 and w.strip('.,:;¿?«»…').lower() == word.lower(): return s
    raise KeyError(word)

# ---------------- utilities ----------------
_fc = {}
def font(name, size, wght=None):
    k = (name, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(FD + name + '.ttf', size)
        if wght is not None:
            try: f.set_variation_by_axes([wght])
            except Exception: pass
        _fc[k] = f
    return _fc[k]
CORM = lambda s, w=600: font('CormorantGaramond', s, w)
CORMI = lambda s, w=500: font('CormorantGaramond-Italic', s, w)
CINZ = lambda s, w=700: font('Cinzel', s, w)
MONT = lambda s, w=900: font('Montserrat', s, w)

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eob(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, x): return a + (b - a) * x
def lerpc(a, b, x): return tuple(int(lerp(a[i], b[i], x)) for i in range(3))

def text_img(txt, f, fill, stroke=0, sfill=None, glow=0, gcol=None, spacing=0):
    """RGBA image of text with optional glow."""
    if spacing:
        ws = [f.getlength(c) + spacing for c in txt]; tw = int(sum(ws))
    else:
        tw = int(f.getlength(txt))
    asc, desc = f.getmetrics()
    pad = stroke + glow * 3 + 4
    im = Image.new('RGBA', (tw + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if spacing:
        x = pad
        for c, wdt in zip(txt, ws):
            d.text((x, pad), c, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill); x += wdt
    else:
        d.text((pad, pad), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    if glow:
        a = im.split()[3].filter(ImageFilter.GaussianBlur(glow))
        g = Image.new('RGBA', im.size, (gcol or fill)[:3] + (0,)); g.putalpha(a.point(lambda v: min(255, int(v * 1.6))))
        g.alpha_composite(im); im = g
    return im

def paste(dst, im, cx, cy, alpha=1.0, scale=1.0, anchor='c'):
    if alpha <= 0.003: return
    if abs(scale - 1) > 1e-3:
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
    if alpha < 0.999:
        im = im.copy(); a = im.split()[3].point(lambda v: int(v * alpha)); im.putalpha(a)
    if anchor == 'c': x, y = cx - im.width // 2, cy - im.height // 2
    elif anchor == 'l': x, y = cx, cy - im.height // 2
    elif anchor == 'r': x, y = cx - im.width, cy - im.height // 2
    else: x, y = cx, cy
    x, y = int(round(x)), int(round(y))
    # clip
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(im.width, dst.width - x), min(im.height, dst.height - y)
    if ex <= sx or ey <= sy: return
    if sx or sy or ex < im.width or ey < im.height: im = im.crop((sx, sy, ex, ey))
    dst.alpha_composite(im, (x + sx, y + sy))

def ssdraw(size, fn, k=2):
    big = Image.new('RGBA', (size[0] * k, size[1] * k), (0, 0, 0, 0))
    fn(ImageDraw.Draw(big), k)
    return big.resize(size, Image.LANCZOS)

def glowify(im, r=10, strength=1.4):
    a = im.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * strength)))
    g = Image.new('RGBA', im.size, (0, 0, 0, 0))
    col = Image.new('RGBA', im.size, GOLDB + (255,)); g = Image.composite(col, g, a)
    g.putalpha(a); g.alpha_composite(im); return g

def gradient(top, bot, stops=None):
    y = np.linspace(0, 1, H)[:, None]
    if stops is None: stops = [(0, top), (1, bot)]
    ys = [s[0] for s in stops]; arr = np.zeros((H, 1, 3))
    for c in range(3): arr[:, 0, c] = np.interp(y[:, 0], ys, [s[1][c] for s in stops])
    arr = np.repeat(arr, W, 1)
    return arr

def radial(cx, cy, r, col, strength):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    m = np.exp(-d ** 2) * strength
    return m[:, :, None] * np.array(col)[None, None, :]

def arr2im(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')

# wrap words into lines for given font/width
def layout(words, f, maxw, lh, cx, cy, space=None):
    sp = space or f.getlength(' ')
    lines, cur, cw = [], [], 0
    for i, w in enumerate(words):
        ww = f.getlength(w)
        if cur and cw + sp + ww > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + ww; cur.append((i, w, ww))
    if cur: lines.append((cur, cw))
    pos = {}
    y0 = cy - (len(lines) - 1) * lh / 2
    for li, (ln, lw) in enumerate(lines):
        x = cx - lw / 2
        for i, w, ww in ln:
            pos[i] = (x, y0 + li * lh, ww); x += ww + sp
    return pos, len(lines)

def draw_words(dst, words, times, f, colfn, maxw, lh, cx, cy, t, rise=18, fade=0.22, glow=0, alpha=1.0):
    pos, nl = layout(words, f, maxw, lh, cx, cy)
    asc, desc = f.getmetrics()
    for i, w in enumerate(words):
        p = prog(t, times[i] - 0.05, times[i] - 0.05 + fade)
        if p <= 0: continue
        col = colfn(i, w)
        key = (w, f.path, f.size, str(f.getname()), col, glow)
        im = _wc.get(key)
        if im is None:
            im = text_img(w, f, col, glow=glow); _wc[key] = im
        x, y, ww = pos[i]
        pad = (im.width - ww) / 2
        paste(dst, im, int(x - pad), int(y - im.height / 2 + (1 - eo(p)) * rise), alpha=eo(p) * alpha, anchor='tl')
    return pos, nl
_wc = {}

# ---------------- global overlays (precomputed) ----------------
rng = np.random.default_rng(3)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1.6) ** 1.4).clip(0.25, 1)[:, :, None]
GRAIN = [rng.normal(0, 7, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [np.kron(g, np.ones((2, 2), np.float32))[:, :, None] for g in GRAIN]
# light rays: diagonal bands
def make_rays():
    w2, h2 = 1600, 2600
    u = (np.mgrid[0:h2, 0:w2][1] * math.cos(0.5) + np.mgrid[0:h2, 0:w2][0] * math.sin(0.5))
    v = np.mgrid[0:h2, 0:w2][0] / h2
    m = np.zeros((h2, w2), np.float32)
    for c, wdt, a in [(300, 60, .8), (520, 120, .55), (760, 40, .9), (980, 160, .4), (1250, 70, .7), (1500, 110, .5)]:
        m += a * np.exp(-((u - c) / wdt) ** 2)
    m *= (1 - v) ** 1.3
    return m
RAYS = make_rays()
NP = 150
P = dict(x=rng.uniform(0, W, NP), y=rng.uniform(0, H, NP), z=rng.choice([0.5, 1.0, 1.7], NP, p=[.5, .35, .15]),
         vy=rng.uniform(8, 30, NP), ph=rng.uniform(0, 6.28, NP), fr=rng.uniform(0.2, 0.7, NP))
def dot_sprite(r):
    s = int(r * 4 + 4); a = np.zeros((s, s), np.float32); c = s / 2
    yy_, xx_ = np.mgrid[0:s, 0:s]; d = np.sqrt((xx_ - c + .5) ** 2 + (yy_ - c + .5) ** 2)
    a = np.exp(-(d / r) ** 2) + 0.35 * np.exp(-(d / (r * 2.2)) ** 2)
    im = Image.new('RGBA', (s, s), GOLDB + (0,)); im.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
    return im
DOTS = {z: dot_sprite(r) for z, r in [(0.5, 1.6), (1.0, 2.6), (1.7, 4.6)]}

def overlays(frame_rgba, t, cam, theme, fi, rays_a=1.0, dark=0.0):
    a = np.asarray(frame_rgba.convert('RGB')).astype(np.float32)
    # rays
    ox = int(150 + 60 * math.sin(t * 0.21) + cam[1] * 0.4); oy = int(200 + 40 * math.cos(t * 0.17) + cam[2] * 0.4)
    r = RAYS[oy:oy + H, ox:ox + W]
    fl = 0.8 + 0.2 * math.sin(t * 1.3) * math.sin(t * 0.7 + 1)
    ra = (0.16 if theme == 'dark' else 0.10) * fl * rays_a
    rc = np.array(GOLDB if theme == 'dark' else (255, 236, 190), np.float32)
    a = a + r[:, :, None] * ra * (rc[None, None, :] - a * 0.35)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    # dust (front parallax)
    dx, dy = cam[1] * 1.6, cam[2] * 1.6
    for i in range(NP):
        z = P['z'][i]
        x = (P['x'][i] + 18 * math.sin(t * P['fr'][i] + P['ph'][i]) + dx * z + t * 6 * z) % (W + 40) - 20
        y = (P['y'][i] - t * P['vy'][i] * z + dy * z) % (H + 40) - 20
        al = 0.35 + 0.45 * (0.5 + 0.5 * math.sin(t * 2 * P['fr'][i] + P['ph'][i]))
        if theme != 'dark': al *= 0.8
        sp = DOTS[z]
        paste(im, sp, x, y, alpha=al)
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    v = VIG if theme == 'dark' else (1 - (1 - VIG) * 0.55)
    a = a * v * (1 - dark)
    a = a + GRAIN[fi % 6]
    return np.clip(a, 0, 255).astype(np.uint8)

# ---------------- giant background word ----------------
_bw = {}
def bg_word(word, col):
    k = (word, col)
    if k not in _bw:
        f = CINZ(560 if len(word) <= 2 else 330, 900)
        im = text_img(word, f, col)
        sc = min(1.6, (W * 1.5) / im.width) if len(word) > 2 else 1.0
        im = im.resize((int(im.width * sc), int(im.height * sc)), Image.BICUBIC)
        im = im.filter(ImageFilter.GaussianBlur(16))
        _bw[k] = im
    return _bw[k]

# ---------------- camera ----------------
def apply_cam(layer, z, dx, dy):
    """Zoom about center + offset."""
    if abs(z - 1) < 1e-4 and abs(dx) < 0.01 and abs(dy) < 0.01: return layer
    a = 1 / z
    cx, cy = W / 2, H / 2
    return layer.transform((W, H), Image.AFFINE, (a, 0, cx - a * (cx + dx), 0, a, cy - a * (cy + dy)), resample=Image.BILINEAR)

# ===================== ASSETS =====================
LW = 4
def obj_mug():
    def fn(d, k):
        g = GOLDB + (255,); w = LW * k
        d.rounded_rectangle((40 * k, 80 * k, 210 * k, 290 * k), 22 * k, outline=g, width=w)
        d.arc((180 * k, 120 * k, 270 * k, 240 * k), -90, 90, fill=g, width=w)
        for i, x in enumerate((90, 125, 160)):
            pts = [((x + 10 * math.sin(j / 3 + i)) * k, (68 - j * 5) * k) for j in range(10)]
            d.line(pts, fill=g, width=int(w * 0.7))
    im = ssdraw((300, 320), fn)
    t = text_img('Jeremías', CORM(30, 700), GOLDB); paste(im, t, 125, 165)
    t = text_img('29:11', CINZ(34, 800), GOLDB); paste(im, t, 125, 205)
    return im
def obj_frame():
    def fn(d, k):
        g = GOLDB + (255,); w = LW * k
        d.line([(150 * k, 10 * k), (60 * k, 70 * k)], fill=g, width=int(w * .6)); d.line([(150 * k, 10 * k), (240 * k, 70 * k)], fill=g, width=int(w * .6))
        d.ellipse((143 * k, 3 * k, 157 * k, 17 * k), outline=g, width=w)
        d.rectangle((20 * k, 70 * k, 280 * k, 330 * k), outline=g, width=w)
        d.rectangle((42 * k, 92 * k, 258 * k, 308 * k), outline=g, width=int(w * .6))
        for x in (55, 245):
            d.line([(x * k, 105 * k), (x * k, 295 * k)], fill=g, width=int(w * .3))
    im = ssdraw((300, 340), fn)
    paste(im, text_img('Jeremías', CORMI(36, 600), GOLDB), 150, 175)
    paste(im, text_img('29:11', CINZ(44, 800), GOLDB), 150, 230)
    return im
def obj_card():
    def fn(d, k):
        g = GOLDB + (255,); w = LW * k
        d.rounded_rectangle((15 * k, 60 * k, 285 * k, 320 * k), 10 * k, outline=g, width=w)
        d.line([(15 * k, 60 * k), (150 * k, 150 * k), (285 * k, 60 * k)], fill=g, width=int(w * .5))
        # mortarboard
        d.polygon([(150 * k, 0), (240 * k, 30 * k), (150 * k, 60 * k), (60 * k, 30 * k)], outline=g, width=w)
        d.line([(100 * k, 45 * k), (100 * k, 75 * k)], fill=g, width=int(w * .6))
        d.line([(200 * k, 45 * k), (200 * k, 75 * k)], fill=g, width=int(w * .6))
        d.line([(230 * k, 32 * k), (232 * k, 85 * k)], fill=g, width=int(w * .5)); d.ellipse((225 * k, 82 * k, 239 * k, 96 * k), fill=g)
    im = ssdraw((300, 330), fn)
    paste(im, text_img('¡Felicidades!', CORMI(30, 600), GOLDB), 150, 190)
    paste(im, text_img('Jeremías 29:11', CINZ(26, 800), GOLDB), 150, 250)
    return im

def skyline_jerusalem(width=1400, col=(9, 17, 29), rim=GOLDB, seed=1, scale=1.0, height=420):
    r = np.random.default_rng(seed)
    def fn(d, k):
        hh = height
        pts = [(0, hh * k)]
        x = 0; base = hh - 150 * scale
        while x < width:
            seg = r.integers(0, 6)
            if seg == 0:  # tower
                tw = r.integers(50, 80) * scale; th = r.integers(70, 120) * scale
                pts += [(x * k, base * k), (x * k, (base - th) * k)]
                for c in range(3):
                    cx0 = x + c * tw / 3
                    pts += [(cx0 * k, (base - th - 14 * scale) * k), ((cx0 + tw / 6) * k, (base - th - 14 * scale) * k), ((cx0 + tw / 6) * k, (base - th) * k), ((cx0 + tw / 3) * k, (base - th) * k)]
                pts += [((x + tw) * k, (base - th) * k), ((x + tw) * k, base * k)]; x += tw
            elif seg == 1:  # dome
                dw = r.integers(60, 100) * scale; bh = r.integers(30, 70) * scale
                pts += [(x * k, base * k), (x * k, (base - bh) * k)]
                for a in range(0, 181, 15):
                    ang = math.radians(180 - a)
                    pts.append(((x + dw / 2 + math.cos(ang) * dw / 2) * k, (base - bh - math.sin(ang) * dw / 2.2) * k))
                pts += [((x + dw) * k, (base - bh) * k), ((x + dw) * k, base * k)]; x += dw
            else:  # crenellated wall
                ww = r.integers(60, 140) * scale
                c = 0
                while c < ww:
                    pts += [((x + c) * k, (base - 12 * scale) * k), ((x + c + 10 * scale) * k, (base - 12 * scale) * k), ((x + c + 10 * scale) * k, base * k), ((x + c + 20 * scale) * k, base * k)]
                    c += 20 * scale
                x += ww
        pts += [(width * k, base * k), (width * k, hh * k)]
        d.polygon(pts, fill=col + (255,))
        d.line(pts[1:-1], fill=rim + (255,), width=max(2, int(2.5 * k)))
    return ssdraw((width, height), fn)

def hills(width, height, col, seed, amp=60, rim=None):
    r = np.random.default_rng(seed)
    xs = np.linspace(0, width, 60)
    ys = height * 0.4 + amp * np.sin(xs / width * 6 + r.uniform(0, 6)) + amp * 0.5 * np.sin(xs / width * 15 + r.uniform(0, 6))
    def fn(d, k):
        pts = [(0, height * k)] + [(x * k, y * k) for x, y in zip(xs, ys)] + [(width * k, height * k)]
        d.polygon(pts, fill=col + (255,))
        if rim: d.line(pts[1:-1], fill=rim + (255,), width=2 * k)
    return ssdraw((width, height), fn)

def person(h=120, col=NAVY, kind='adult', pose=0.0, staff=False, veil=False, child=False, bent=0.0):
    """Simple faceless silhouette, pose = walking phase."""
    def fn(d, k):
        s = h / 120 * k; c = col + (255,)
        cx = 40 * s
        lean = bent * 12 * s
        hy = (14 + bent * 6) * s
        d.ellipse((cx - 11 * s + lean, hy - 11 * s, cx + 11 * s + lean, hy + 11 * s), fill=c)
        if veil: d.polygon([(cx - 13 * s + lean, hy - 6 * s), (cx + 13 * s + lean, hy - 6 * s), (cx + 22 * s, 70 * s), (cx - 22 * s, 70 * s)], fill=c)
        # robe
        d.polygon([(cx - 12 * s + lean, 26 * s), (cx + 12 * s + lean, 26 * s), (cx + 24 * s, 100 * s), (cx - 24 * s, 100 * s)], fill=c)
        sw = math.sin(pose) * 10 * s
        d.line([(cx - 6 * s, 98 * s), (cx - 6 * s + sw, 119 * s)], fill=c, width=int(7 * s))
        d.line([(cx + 6 * s, 98 * s), (cx + 6 * s - sw, 119 * s)], fill=c, width=int(7 * s))
        if staff:
            d.line([(cx + 22 * s, 30 * s), (cx + 30 * s, 119 * s)], fill=c, width=int(4 * s))
            d.line([(cx + 10 * s + lean, 40 * s), (cx + 23 * s, 50 * s)], fill=c, width=int(6 * s))
    return ssdraw((int(80 * h / 120), h + 2), fn)

_pc = {}
def person_c(h, col, phase_bin, **kw):
    k = (h, col, phase_bin, tuple(sorted(kw.items())))
    if k not in _pc: _pc[k] = person(h, col, pose=phase_bin / 8 * 2 * math.pi, **kw)
    return _pc[k]

# ===================== SCENES =====================
# Timing from voice
t_tazas, t_cuadros, t_tarjetas = find('tazas'), find('cuadros'), find('tarjetas')
t_70a = find('setenta', 6)
FREEZES = [t_70a, find('Setenta', 47)]
t_verse = find('Porque', 8); t_verse_end = find('esperáis')
t_jer29 = find('Jeremías', 18); t_v1 = find('versículo', 20); t_judios = find('judíos', 22); t_bab1 = find('Babilonia', 25)
t_entiempo = find('En', 25.5); t_hanan = find('profeta', 26); t_dos = find('dos', 29); t_pero = find('Pero', 30)
t_edif = find('Edifiquen'); t_plant = find('Planten'); t_cas = find('Cásense'); t_hijos = find('hijos'); t_proc = find('procuren')
t_ciudad = find('ciudad', 38); t_debab = find('Babilonia', 39.3)
t_v10 = find('El', 41); t_cuando = find('cuando', 43); t_setenta2 = FREEZES[1]
t_muchos = find('Muchos'); t_entonces = find('Entonces'); t_dios_va = find('Dios', 54.5); t_mis = find('mis', 55)
t_signif2 = find('Significa', 57); t_dios_fiel = find('Dios', 58); t_aunque = find('aunque'); t_yeso = find('Y', 61.8)
t_ytu = find('Y', 64); t_que = find('qué'); t_cuent = find('Cuéntamelo'); t_sig = find('Sígueme'); t_porque2 = find('Porque', 70)

S = [  # name, start, end, theme, bgword
    ('hook', 0.0, 8.95, 'dark', 'CONTEXTO'),
    ('verse', 8.95, 18.2, 'dark', 'CONTEXTO'),
    ('parch', 18.2, 23.15, 'cream', 'CONTEXTO'),
    ('map', 23.15, 27.15, 'cream', 'BABILONIA'),
    ('hanan', 27.15, 33.05, 'dark', 'BABILONIA'),
    ('life', 33.05, 41.15, 'dark', 'BABILONIA'),
    ('v10', 41.15, 49.6, 'cream', '70'),
    ('timeline', 49.6, 54.9, 'dark', '70'),
    ('twist', 54.9, 64.25, 'dark', '70'),
    ('question', 64.25, 68.95, 'dark', 'CONTEXTO'),
    ('sign', 68.95, AUDIO_END + 0.01, 'cream', 'CONTEXTO'),
]
TRANS = {  # transition into scene i : (type, duration)
    1: ('fade', 0.45), 2: ('fade', 0.5), 3: ('fade', 0.35), 4: ('fade', 0.4), 5: ('page', 0.55),
    6: ('page', 0.55), 7: ('fade', 0.4), 8: ('fade', 0.45), 9: ('fade', 0.4), 10: ('page', 0.6)}

CORNERS = {
    'hook': ["JEREMÍAS 29/CARTA/AL EXILIO", "VERSÍCULOS/MAL/CITADOS", "TAZAS/CUADROS/TARJETAS", "UNA PROMESA/QUE/TARDÓ"],
    'verse': ["JEREMÍAS 29:11/REINA-VALERA/1960", "JERUSALÉN/CIUDAD/AMURALLADA", "JUDÁ/SIGLO VI/A.C.", "PENSAMIENTOS/DE PAZ/Y NO DE MAL"],
    'parch': ["JEREMÍAS 29:1/CARTA/AL EXILIO", "DESTINO/LOS/CAUTIVOS", "REMITENTE/EL PROFETA/JEREMÍAS", "LEER/EL CAPÍTULO/COMPLETO"],
    'map': ["BABILONIA/MESOPOTAMIA/RÍO ÉUFRATES", "RUTA/DEL/EXILIO", "JUDÁ/SIGLO VI/A.C.", "MAPA/ANTIGUO/ORIENTE"],
    'hanan': ["JEREMÍAS 28/EL PROFETA/HANANÍAS", "PROMESA/DE/DOS AÑOS", "JERUSALÉN/REY/SEDEQUÍAS", "PROFECÍA/NO/CUMPLIDA"],
    'life': ["JEREMÍAS 29:5-7/VIDA EN/EL EXILIO", "BABILONIA/MESOPOTAMIA/RÍO ÉUFRATES", "CASAS/HUERTOS/FAMILIAS", "LA PAZ/DE LA/CIUDAD"],
    'v10': ["JEREMÍAS 29:10/LA PROMESA/DEL REGRESO", "SETENTA/AÑOS/DE ESPERA", "REINA-VALERA/1960/CITA", "BABILONIA/IMPERIO/NEOBABILÓNICO"],
    'timeline': ["597 – 538/A.C./CRONOLOGÍA", "UNA/GENERACIÓN/ENTERA", "DESIERTO/CAMINO/DE REGRESO", "ESDRAS 1/DECRETO/DE CIRO"],
    'twist': ["JEREMÍAS 29:11/EN SU/CONTEXTO", "DIOS/ES/FIEL", "LA ESPERA/MÁS LARGA/QUE UNA VIDA", "VERSÍCULOS/MAL/CITADOS"],
    'question': ["TU/TURNO/COMENTA", "PROMESAS/QUE/ESPERAMOS", "JEREMÍAS 29/CARTA/AL EXILIO", "VERSÍCULO/Y/CONTEXTO"],
    'sign': ["VERSÍCULO/Y/CONTEXTO", "SERIE/VERSÍCULOS/MAL CITADOS", "JEREMÍAS 29/CARTA/AL EXILIO", "SÍGUEME/PARA MÁS/CONTEXTO"],
}

# ---------- cached assets ----------
A = {}
def asset(name, fn):
    if name not in A: A[name] = fn()
    return A[name]

def bg_dark():
    return arr2im(gradient(None, None, [(0, (8, 15, 26)), (0.45, (16, 30, 50)), (1, (7, 13, 22))]) + radial(W / 2, H * 0.45, 700, (30, 30, 20), 0.6))
def bg_cream():
    a = gradient(None, None, [(0, (238, 232, 216)), (0.5, CREAM), (1, (236, 228, 210))]) + radial(W / 2, H * 0.45, 800, (8, 6, 2), 0.8)
    return arr2im(a)
def bg_sunset():
    return arr2im(gradient(None, None, [(0, (10, 18, 32)), (0.30, (24, 36, 60)), (0.52, (110, 70, 52)), (0.62, (205, 140, 70)), (0.68, (232, 186, 110)), (0.70, (60, 40, 32)), (1, (12, 12, 18))]))

def parchment_page(w, h, seed=0):
    r = np.random.default_rng(seed)
    yy_, xx_ = np.mgrid[0:h, 0:w].astype(np.float32)
    ex = np.minimum(np.minimum(xx_, w - xx_), np.minimum(yy_, h - yy_))
    edge = np.clip(ex / 60, 0, 1) ** 0.6
    noise = np.kron(r.normal(0, 1, (h // 16 + 1, w // 16 + 1)), np.ones((16, 16)))[:h, :w]
    noise = np.asarray(Image.fromarray(((noise + 3) * 40).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))).astype(np.float32) / 120 - 1
    base = np.array(PARCH, np.float32)
    a = base[None, None, :] * (0.86 + 0.14 * edge[:, :, None]) + noise[:, :, None] * 8
    a[..., 2] -= (1 - edge) * 25
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(im)
    d.rectangle((26, 26, w - 27, h - 27), outline=GOLD + (255,), width=3)
    d.rectangle((38, 38, w - 39, h - 39), outline=GOLD + (140,), width=1)
    return im

# page content for scene 3 (verse 11 on a page with 29:1 at top)
V11 = "Porque yo sé los pensamientos que tengo acerca de vosotros, dice Jehová, pensamientos de paz, y no de mal, para daros el fin que esperáis.".split()
V1 = "… a todo el pueblo que Nabucodonosor llevó cautivo de Jerusalén a Babilonia".split()
PG_W, PG_H = 900, 1400
def page_scene3():
    pg = parchment_page(PG_W, PG_H, 4)
    d = ImageDraw.Draw(pg)
    paste(pg, text_img('JEREMÍAS', CINZ(40, 800), GOLD, spacing=6), PG_W // 2, 95)
    paste(pg, text_img('CAPÍTULO 29', CINZ(24, 600), GOLD, spacing=4), PG_W // 2, 140)
    d.line((PG_W / 2 - 160, 170, PG_W / 2 + 160, 170), fill=GOLD + (200,), width=2)
    # filler lines (other verses, faint)
    for y in list(range(560, 640, 30)) + list(range(1110, 1300, 30)):
        L = 620 + (y * 37 % 160)
        d.line((PG_W / 2 - L / 2, y, PG_W / 2 + L / 2, y), fill=(150, 135, 110, 90), width=6)
    return pg
V11_POS = None
def pg_shadow():
    im = Image.new('RGBA', (PG_W + 160, PG_H + 160), (0, 0, 0, 0)); ImageDraw.Draw(im).rectangle((60, 60, PG_W + 100, PG_H + 100), fill=(60, 45, 20, 110))
    return im.filter(ImageFilter.GaussianBlur(25))

# map
MAP_W, MAP_H = 1240, 2080
CITY = {'JERUSALÉN': (300, 1330), 'BABILONIA': (930, 1290), 'CARQUEMIS': (560, 520), 'DAMASCO': (400, 1000), 'NÍNIVE': (1000, 470)}
ROUTE = [(300, 1330), (330, 1200), (390, 1050), (420, 900), (470, 720), (560, 540), (640, 600), (700, 720), (760, 860), (820, 1010), (870, 1150), (930, 1290)]
def euphrates():
    return [(470, 250), (520, 380), (560, 520), (650, 620), (720, 760), (780, 900), (840, 1040), (880, 1170), (930, 1290), (990, 1420), (1060, 1560), (1140, 1700)]
def map_image():
    r = np.random.default_rng(9)
    base = parchment_page(MAP_W, MAP_H, 11)
    def fn(d, k):
        # mediterranean
        coast = [(0, 300), (150, 320), (260, 420), (310, 600), (320, 800), (300, 980), (260, 1150), (220, 1330), (160, 1500), (60, 1640), (0, 1700)]
        d.polygon([(x * k, y * k) for x, y in coast], fill=(196, 206, 200, 255))
        d.line([(x * k, y * k) for x, y in coast], fill=GOLD + (255,), width=4 * k)
        for j in range(18):  # wave hatches
            y = 380 + j * 70; x0 = 30 + (j % 3) * 40
            for i in range(2):
                xx0 = x0 + i * 90
                if xx0 + 40 < 230 - abs(y - 900) * 0.05:
                    d.arc((xx0 * k, y * k, (xx0 + 40) * k, (y + 20) * k), 200, 340, fill=(120, 140, 140, 255), width=2 * k)
        # rivers
        eu = euphrates()
        d.line([(x * k, y * k) for x, y in eu], fill=(110, 140, 150, 255), width=7 * k, joint='curve')
        tig = [(800, 250), (860, 380), (980, 470), (1040, 640), (1080, 820), (1100, 1000), (1120, 1200), (1150, 1400), (1170, 1650)]
        d.line([(x * k, y * k) for x, y in tig], fill=(110, 140, 150, 200), width=5 * k, joint='curve')
        # desert stipple
        for _ in range(900):
            x = r.uniform(430, 860); y = r.uniform(1100, 1900)
            if y > 1500 - (x - 430) * 0.2 or x < 800:
                d.ellipse(((x - 1.6) * k, (y - 1.6) * k, (x + 1.6) * k, (y + 1.6) * k), fill=(170, 140, 90, 200))
        # mountains north
        for i in range(10):
            x = 380 + i * 70; y = 330 + (i % 3) * 25
            d.line([((x - 25) * k, (y + 25) * k), (x * k, (y - 15) * k), ((x + 25) * k, (y + 25) * k)], fill=GOLD + (200,), width=3 * k)
        # compass rose
        cx, cy, R = 170, 1850, 95
        d.ellipse(((cx - R) * k, (cy - R) * k, (cx + R) * k, (cy + R) * k), outline=GOLD + (255,), width=3 * k)
        d.ellipse(((cx - R * .7) * k, (cy - R * .7) * k, (cx + R * .7) * k, (cy + R * .7) * k), outline=GOLD + (160,), width=2 * k)
        for a in range(8):
            ang = a * math.pi / 4; L = R * (1.15 if a % 2 == 0 else 0.7); w_ = 14
            p1 = (cx + math.cos(ang) * L, cy + math.sin(ang) * L)
            pl = (cx + math.cos(ang + 1.57) * w_, cy + math.sin(ang + 1.57) * w_); pr = (cx + math.cos(ang - 1.57) * w_, cy + math.sin(ang - 1.57) * w_)
            d.polygon([(p1[0] * k, p1[1] * k), (pl[0] * k, pl[1] * k), (cx * k, cy * k)], fill=GOLD + (255,))
            d.polygon([(p1[0] * k, p1[1] * k), (pr[0] * k, pr[1] * k), (cx * k, cy * k)], outline=GOLD + (255,), width=2 * k)
    lay = ssdraw((MAP_W, MAP_H), fn)
    base.alpha_composite(lay)
    paste(base, text_img('N', CINZ(34, 800), GOLD), 170, 1725)
    paste(base, text_img('MAR', CINZ(30, 700), (90, 105, 110), spacing=8), 140, 760)
    paste(base, text_img('MEDITERRÁNEO', CINZ(26, 700), (90, 105, 110), spacing=5).rotate(90, expand=True, resample=Image.BICUBIC), 150, 1050)
    rl = text_img('RÍO ÉUFRATES', CORMI(38, 600), (70, 100, 110)).rotate(-52, expand=True, resample=Image.BICUBIC)
    paste(base, rl, 790, 890)
    paste(base, text_img('DESIERTO', CINZ(30, 700), (150, 115, 60), spacing=10), 640, 1600)
    paste(base, text_img('DE ARABIA', CINZ(24, 700), (150, 115, 60), spacing=8), 640, 1645)
    paste(base, text_img('MESOPOTAMIA', CINZ(26, 700), GOLD, spacing=8), 980, 1090)
    for nm, (x, y) in CITY.items():
        if nm in ('JERUSALÉN', 'BABILONIA'): continue
        ImageDraw.Draw(base).ellipse((x - 7, y - 7, x + 7, y + 7), fill=NAVY + (255,))
        paste(base, text_img(nm.title(), CORM(30, 700), NAVY), x + 15, y - 20, anchor='l')
    return base

def prophet_img(arm):  # arm: 0 down .. 1 raised
    def fn(d, k):
        c = (5, 10, 18, 255); g = GOLDB + (255,)
        s = k
        # cloak body
        body = [(260, 330), (330, 340), (400, 520), (440, 900), (470, 1100), (120, 1100), (150, 900), (190, 520)]
        d.polygon([(x * s, y * s) for x, y in body], fill=c)
        d.ellipse((240 * s, 220 * s, 340 * s, 330 * s), fill=c)
        hood = [(225, 300), (290, 195), (360, 300), (380, 420), (200, 420)]
        d.polygon([(x * s, y * s) for x, y in hood], fill=c)
        d.line([(x * s, y * s) for x, y in hood + [hood[0]]], fill=g, width=3 * s)
        d.line([(x * s, y * s) for x, y in body[1:5]], fill=g, width=3 * s)
        # beard hint
        d.polygon([(268 * s, 300 * s), (320 * s, 300 * s), (300 * s, 380 * s)], fill=c)
        # arm with sleeve: from shoulder (360,420)
        ang = math.radians(lerp(100, 215, arm))
        sx, sy = 360, 430
        ex = sx + math.cos(ang) * -170; ey = sy - math.sin(ang) * 170
        ex = sx + 190 * math.cos(math.radians(lerp(80, -60, arm))); ey = sy + 190 * math.sin(math.radians(lerp(80, -60, arm)))
        d.line([(sx * s, sy * s), (ex * s, ey * s)], fill=c, width=70 * s)
        hx = ex + 22 * math.cos(math.radians(lerp(80, -60, arm))); hy = ey + 40 * math.sin(math.radians(lerp(80, -60, arm)))
        d.ellipse(((hx - 26) * s, (hy - 30) * s, (hx + 26) * s, (hy + 30) * s), fill=c)
        d.line([(170 * s, 1100 * s), (120 * s, 300 * s)], fill=c, width=16 * s)  # staff
    return ssdraw((640, 1110), fn)

def ziggurat():
    def fn(d, k):
        c = (40, 30, 34, 255); g = (230, 170, 100, 255)
        y = 520; w = 620
        for i in range(5):
            x0 = 320 - w / 2; h_ = 80
            d.rectangle((x0 * k, (y - h_) * k, (x0 + w) * k, y * k), fill=c)
            d.line([(x0 * k, (y - h_) * k), ((x0 + w) * k, (y - h_) * k)], fill=g, width=2 * k)
            y -= h_; w *= 0.74
        d.rectangle(((320 - 30) * k, (y - 70) * k, (320 + 30) * k, y * k), fill=c)
        d.polygon([(300 * k, 520 * k), (340 * k, 520 * k), (330 * k, 200 * k), (310 * k, 200 * k)], fill=(50, 38, 40, 255))
    return ssdraw((640, 540), fn)

def house_line(w=200, h=170):
    def fn(d, k):
        g = (245, 225, 180, 255); lw = 3 * k
        d.rectangle((10 * k, 60 * k, (w - 10) * k, (h - 2) * k), outline=g, width=lw)
        d.rectangle((20 * k, 40 * k, (w - 20) * k, 60 * k), outline=g, width=lw)
        d.rectangle(((w / 2 - 20) * k, (h - 70) * k, (w / 2 + 20) * k, (h - 2) * k), outline=g, width=lw)
        d.rectangle((35 * k, 85 * k, 65 * k, 115 * k), outline=g, width=lw)
        d.rectangle(((w - 65) * k, 85 * k, (w - 35) * k, 115 * k), outline=g, width=lw)
        d.line([(w * .7 * k, 40 * k), (w * .7 * k, 10 * k)], fill=g, width=lw)
    return ssdraw((w, h), fn)
def palm(h=260):
    def fn(d, k):
        c = (18, 18, 26, 255)
        pts = [(100 + 10 * math.sin(i / 6), 260 - i * 8) for i in range(28)]
        d.line([(x * k, y * k) for x, y in pts], fill=c, width=12 * k)
        tx, ty = pts[-1]
        for a in range(0, 360, 40):
            ang = math.radians(a)
            ex, ey = tx + math.cos(ang) * 80, ty + math.sin(ang) * 40 + 25
            mx, my = tx + math.cos(ang) * 45, ty + math.sin(ang) * 20 - 18
            d.line([(tx * k, ty * k), (mx * k, my * k), (ex * k, ey * k)], fill=c, width=9 * k, joint='curve')
    return ssdraw((200, 270), fn)
def bush():
    def fn(d, k):
        c = (18, 18, 26, 255)
        d.line([(60 * k, 120 * k), (60 * k, 50 * k)], fill=c, width=8 * k)
        for cx, cy, r in [(60, 45, 34), (35, 60, 24), (85, 60, 24)]:
            d.ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=c)
    return ssdraw((120, 122), fn)

# ------------------------------------------------------------
def word_reveal_mask(im, p, direction='up'):
    """reveal image progressively with soft edge (line drawing effect)."""
    if p >= 1: return im
    if p <= 0: return None
    a = np.asarray(im.split()[3]).astype(np.float32)
    h_ = a.shape[0]
    yv = np.linspace(1, 0, h_)[:, None] if direction == 'up' else np.linspace(0, 1, a.shape[1])[None, :]
    m = np.clip((p * 1.15 - yv) / 0.15, 0, 1)
    out = im.copy(); out.putalpha(Image.fromarray((a * m).astype(np.uint8)))
    return out

def layer_bgword(base, word, theme, t, dx, dy):
    col = GOLDB if theme == 'dark' else GOLD
    bw = bg_word(word, col)
    al = 0.13 if theme == 'dark' else 0.10
    paste(base, bw, W / 2 + dx * 0.3 + 60 * math.sin(t * 0.13), H * 0.46 + dy * 0.3, alpha=al)

def vtxt(i, w):  # verse color
    return GOLDB

# ======== scene renderers: return (RGBA frame, cam tuple, extra) ========
def scene_hook(t, lt):
    base = asset('bg_dark', bg_dark).copy()
    z = 1.0 + 0.05 * lt / 9; dx = 20 * math.sin(lt * 0.4); dy = -15 * lt / 9
    layer_bgword(base, 'CONTEXTO', 'dark', t, dx, dy)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    objs = [(asset('mug', obj_mug), t_tazas, 215, 1500, -6), (asset('frame', obj_frame), t_cuadros, 540, 1430, 3), (asset('card', obj_card), t_tarjetas, 865, 1520, 7)]
    off = prog(t, t_70a + 0.3, t_70a + 1.1)
    for im, ts, x, y, rot in objs:
        p = prog(t, ts - 0.08, ts + 0.3)
        if p <= 0: continue
        sc = 0.5 + 0.5 * eob(p)
        al = clamp(p * 2) * (1 - 0.85 * off)
        fl = 1 + 6 * math.sin(lt * 1.3 + x) / 100
        ri = im.rotate(rot + 2 * math.sin(lt * 0.8 + x), expand=True, resample=Image.BICUBIC)
        paste(mid, ri, x, y + 8 * math.sin(lt * 1.1 + x), alpha=al, scale=sc * fl)
    # center text
    l1 = asset('h_l1', lambda: text_img('Esta promesa tardó', CORM(84, 400), CREAM))
    l2 = asset('h_l2', lambda: text_img('70 AÑOS', CINZ(180, 900), GOLDB, glow=18, gcol=GOLD))
    pulse = 1 + 0.07 * math.exp(-max(0, t - t_70a) * 5) * (t >= t_70a)
    paste(mid, l1, W / 2, 860)
    paste(mid, l2, W / 2, 1040, scale=pulse)
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    dark = 0.32 * prog(t, t_70a, t_70a + 0.05) * (1 - 0.5 * prog(t, t_70a + 0.3, t_70a + 1.2))
    return base, (z, dx, dy), dict(dark=dark)

def scene_verse(t, lt):
    base = asset('bg_dark', bg_dark).copy()
    dur = 9.25
    z = 1.0 + 0.06 * lt / dur; dx = 25 * math.sin(lt * 0.3); dy = -20 * lt / dur
    layer_bgword(base, 'CONTEXTO', 'dark', t, dx, dy)
    # skyline parallax: far hills, far city, near city
    far = asset('sky_far', lambda: skyline_jerusalem(1500, (22, 36, 56), (120, 105, 80), seed=4, scale=0.7, height=360))
    near = asset('sky_near', lambda: skyline_jerusalem(1500, (6, 12, 21), GOLDB, seed=2, scale=1.0, height=420))
    paste(base, far, W / 2 + dx * 0.5 - 40 * lt / dur, H - 330 + dy * 0.5, alpha=1)
    glow = asset('cityglow', lambda: arr2im(radial(W / 2, H - 380, 420, (90, 70, 30), 0.9)))
    paste(base, near, W / 2 + dx * 1.3 + 30 - 70 * lt / dur, H - 210 + dy * 1.2)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    times = [WORDS[i][1] for i in range(len(WORDS)) if t_verse - 0.01 <= WORDS[i][1] <= t_verse_end + 0.01]
    draw_words(mid, V11, times, CORM(80, 600), lambda i, w: GOLDB, 920, 104, W / 2, 900, t, glow=6)
    p = prog(t, t_verse_end + 0.3, t_verse_end + 0.8)
    paste(mid, asset('ref11', lambda: text_img('Jeremías 29:11 (RVR1960)', CINZ(40, 700), GOLDB, glow=6)), W / 2, 1430 + 12 * (1 - eo(p)), alpha=eo(p))
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), {}

def scene_parch(t, lt):
    base = asset('bg_cream', bg_cream).copy()
    layer_bgword(base, 'CONTEXTO', 'cream', t, 0, 0)
    # zoom out from verse
    zp = eo(prog(lt, 0, 1.6))
    z = lerp(1.9, 1.0, zp) + 0.04 * lt / 5; dx = 15 * math.sin(lt * 0.5); dy = lerp(-120, 0, zp)
    pg = asset('page3', page_scene3).copy()
    # verse on page (navy) fully
    vt = [0] * len(V11)
    draw_words(pg, V11, vt, CORM(46, 600), lambda i, w: NAVY, 760, 58, PG_W / 2, 870, 99)
    paste(pg, asset('p3lab', lambda: text_img('29:11', CINZ(28, 800), GOLD)), PG_W / 2, 690)
    # 29:1 reveal
    t1 = t_v1 - 0.1
    times = [t1 + i * 0.16 for i in range(len(V1))]
    paste(pg, asset('p3lab1', lambda: text_img('29:1', CINZ(28, 800), GOLD)), PG_W / 2, 230, alpha=eo(prog(t, t1 - 0.3, t1)))
    draw_words(pg, V1, times, CORM(44, 700), lambda i, w: GOLD if 'Babilonia' in w else NAVY, 760, 56, PG_W / 2, 380, t, rise=8)
    # highlight Babilonia glow
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shadow = asset('pgshadow', pg_shadow)
    paste(mid, shadow, W / 2 + 10, H / 2 + 60 + 20)
    # page flip near end: light sweep
    paste(mid, pg, W / 2, H / 2 + 60)
    fp = prog(t, 22.6, 23.15)
    if fp > 0:
        sweep = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sweep)
        x = lerp(W + 200, -300, ss(fp))
        d.polygon([(x, 0), (x + 220, 0), (x + 20, H), (x - 200, H)], fill=(255, 250, 235, 120))
        sweep = sweep.filter(ImageFilter.GaussianBlur(30)); mid.alpha_composite(sweep)
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), {}

def scene_map(t, lt):
    mp = asset('map', map_image).copy()
    d = ImageDraw.Draw(mp)
    # route drawing
    rp = ss(prog(t, t_judios - 0.4, t_bab1 + 0.05))
    seglen = [math.dist(ROUTE[i], ROUTE[i + 1]) for i in range(len(ROUTE) - 1)]; tot = sum(seglen)
    target = rp * tot; pts = [ROUTE[0]]; acc = 0; head = ROUTE[0]
    for i, L in enumerate(seglen):
        if acc + L <= target: pts.append(ROUTE[i + 1]); acc += L; head = ROUTE[i + 1]
        else:
            f = (target - acc) / L; head = (lerp(ROUTE[i][0], ROUTE[i + 1][0], f), lerp(ROUTE[i][1], ROUTE[i + 1][1], f)); pts.append(head); break
    route = Image.new('RGBA', mp.size, (0, 0, 0, 0)); rd = ImageDraw.Draw(route)
    if len(pts) > 1:
        # dashed gold route
        rd.line(pts, fill=GOLD + (255,), width=9, joint='curve')
        route = glowify(route, 8, 1.2)
        mp.alpha_composite(route)
    # cities glow
    for nm in ('JERUSALÉN', 'BABILONIA'):
        x, y = CITY[nm]
        on = 1.0 if nm == 'JERUSALÉN' else eo(prog(t, t_bab1 - 0.2, t_bab1 + 0.3))
        g = asset('cglow', lambda: dot_sprite(14))
        paste(mp, g, x, y, alpha=on * (0.8 + 0.2 * math.sin(t * 5)), scale=1.8)
        d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=GOLD + (255,), outline=NAVY + (255,), width=3)
        lab = asset('lab' + nm, lambda nm=nm: text_img(nm, CINZ(38, 900), NAVY, stroke=4, sfill=PARCH))
        paste(mp, lab, x, y + 48, alpha=max(on, 0.0))
    # captives walking along route behind head
    if rp > 0.05:
        for k in range(7):
            back = (k + 1) * 46
            tg = target - back
            if tg < 0: continue
            acc = 0; pos = ROUTE[0]
            for i, L in enumerate(seglen):
                if acc + L >= tg: f = (tg - acc) / L; pos = (lerp(ROUTE[i][0], ROUTE[i + 1][0], f), lerp(ROUTE[i][1], ROUTE[i + 1][1], f)); break
                acc += L
            ph = int(((t * 2.2 + k * 0.3) % 1) * 8)
            pim = person_c(46, NAVY, ph, child=False, veil=(k % 3 == 1), staff=(k % 4 == 0))
            paste(mp, pim, pos[0] + 22, pos[1] - 26)
    # parchment shrinks onto Jerusalem
    sp = prog(lt, 0, 0.9)
    jx, jy = CITY['JERUSALÉN']
    pgs = asset('page3small', lambda: page_scene3().resize((PG_W // 6, PG_H // 6), Image.LANCZOS))
    # camera: start zoomed on Jerusalem, pull out, then pan toward Babylon
    zp = eo(prog(lt, 0, 1.3))
    z = lerp(2.4, 1.12, zp) - 0.04 * prog(lt, 1.3, 4)
    fx = lerp(jx, MAP_W / 2 + 40 * prog(lt, 1.3, 4), zp); fy = lerp(jy, MAP_H / 2 - 30, zp)
    paste(mp, pgs, jx - 55, jy - 120, scale=lerp(1.0, 0.65, eo(sp)), alpha=1 - 0.35 * prog(lt, 1.5, 3))
    # camera transform map -> screen
    a = 1 / z
    frame = mp.transform((W, H), Image.AFFINE, (a, 0, fx - a * W / 2, 0, a, fy - a * H / 2), resample=Image.BILINEAR)
    base = asset('bg_cream', bg_cream).copy(); base.alpha_composite(frame)
    layer_bgword(base, 'BABILONIA', 'cream', t, 0, 0)
    return base, (z, (fx - MAP_W / 2) * 0.2, (fy - MAP_H / 2) * 0.1), {}

def scene_hanan(t, lt):
    base = asset('bg_dark', bg_dark).copy()
    dur = 5.9
    z = 1.0 + 0.06 * lt / dur; dx = -25 * lt / dur; dy = 10 * math.sin(lt * 0.5)
    layer_bgword(base, 'BABILONIA', 'dark', t, dx, dy)
    paste(base, asset('hglow', lambda: arr2im(radial(330, 1350, 520, (120, 90, 40), 0.7))), W / 2, H / 2, alpha=0.9)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    arm = ss(prog(t, t_hanan + 0.3, t_hanan + 1.2))
    pim = asset(f'pro{int(arm*12)}', lambda: prophet_img(int(arm * 12) / 12))
    paste(mid, pim, 300 + dx * 0.4, 1420, scale=1.0)
    lab = asset('hname', lambda: text_img('HANANÍAS', CINZ(46, 800), GOLDB, spacing=10, glow=5))
    paste(mid, lab, 300, 790, alpha=eo(prog(t, t_hanan, t_hanan + 0.6)) * (1 - prog(t, t_pero, t_pero + .6)))
    # 2 AÑOS
    tx, ty = 640, 700
    big = asset('2anos', lambda: text_img('2 AÑOS', CINZ(160, 900), GOLDB, glow=14, gcol=GOLD))
    pa = prog(t, t_dos - 0.1, t_dos + 0.35)
    brk = prog(t, t_pero + 0.75, t_pero + 0.85)
    shake = 6 * math.sin(t * 70) * (t_pero <= t < t_pero + 0.85)
    if pa > 0 and brk < 1:
        paste(mid, big, tx + shake, ty, alpha=eo(pa), scale=0.7 + 0.3 * eob(pa))
        cp = prog(t, t_pero, t_pero + 0.75)
        if cp > 0:
            cr = asset('cracks', make_cracks)
            mask = word_reveal_mask(cr, cp, 'x')
            if mask: paste(mid, mask, tx + shake, ty)
    # shatter particles
    if brk > 0:
        pts = asset('2pts', lambda: text_points(big, 2600))
        st = t - (t_pero + 0.8)
        if st >= 0 and st < 1.6:
            pp = pts.copy(); n = len(pp)
            rs = np.random.default_rng(5); v = rs.normal(0, 1, (n, 2)) * [260, 220]; v[:, 1] -= 120
            xy = pp + v * st + np.array([0, 160]) * st * st
            al = max(0, 1 - st / 1.5)
            pl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); arr = np.zeros((H, W), np.float32)
            xi = (xy[:, 0] + tx - big.width / 2).astype(int); yi = (xy[:, 1] + ty - big.height / 2).astype(int)
            ok = (xi >= 1) & (xi < W - 1) & (yi >= 1) & (yi < H - 1)
            np.add.at(arr, (yi[ok], xi[ok]), 1.0)
            arr = np.asarray(Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
            pl = Image.new('RGBA', (W, H), GOLDB + (0,)); pl.putalpha(Image.fromarray(np.clip(arr * al * 1.5, 0, 255).astype(np.uint8)))
            mid.alpha_composite(pl)
    pr = prog(t, t_dos + 0.5, t_dos + 1.0)
    paste(mid, asset('r283', lambda: text_img('Jeremías 28:3', CINZ(38, 700), GOLDB, glow=5)), tx, ty + 150, alpha=eo(pr) * (1 - prog(t, t_pero + 0.8, t_pero + 1.2)))
    # after: "Pero Dios dijo otra cosa" -> subtle phrase
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), {}

def make_cracks():
    big = A['2anos']
    rs = np.random.default_rng(12)
    im = Image.new('RGBA', big.size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for c in range(7):
        x, y = big.width * (0.15 + 0.12 * c), big.height * rs.uniform(0.2, 0.8)
        pts = [(x, y)]
        for _ in range(9):
            x += rs.normal(0, 25); y += rs.normal(0, 30); pts.append((x, y))
        d.line(pts, fill=(255, 245, 220, 255), width=4)
        d.line([pts[0], (pts[0][0] + rs.normal(0, 60), pts[0][1] - 70)], fill=(255, 245, 220, 255), width=3)
    im = Image.composite(im, Image.new('RGBA', im.size, (0, 0, 0, 0)), big.split()[3].point(lambda v: 255 if v > 120 else 0))
    return glowify(im, 4, 2)

def text_points(im, n):
    a = np.asarray(im.split()[3])
    ys, xs = np.nonzero(a > 160)
    rs = np.random.default_rng(1); idx = rs.choice(len(xs), min(n, len(xs)), replace=False)
    return np.stack([xs[idx], ys[idx]], 1).astype(np.float32)

def scene_life(t, lt):
    base = asset('bg_sun', bg_sunset).copy()
    dur = 8.1
    z = 1.0 + 0.05 * lt / dur; dx = 30 * math.sin(lt * 0.25); dy = 0
    layer_bgword(base, 'BABILONIA', 'dark', t, dx, dy)
    # sun
    paste(base, asset('sun', lambda: dot_sprite(90)), W / 2 + 120 + dx * 0.2, 1270 - 20 * lt / dur, alpha=0.9, scale=1.0)
    zg = asset('zig', ziggurat)
    paste(base, zg, W / 2 + 140 + dx * 0.35, 1080 + dy, alpha=1)
    hl = asset('hills_life', lambda: hills(1500, 520, (16, 14, 22), 3, 25))
    paste(base, hl, W / 2 + dx * 0.7, 1310 + 520 // 2)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gy = 1440  # ground line
    # houses drawing in
    for i, (x, s) in enumerate([(200, 1.0), (450, 0.8), (840, 0.9)]):
        p = prog(t, t_edif + i * 0.25, t_edif + i * 0.25 + 0.9)
        hi = asset(f'house{i}', lambda s=s: house_line(int(220 * s), int(180 * s)))
        m = word_reveal_mask(hi, p, 'up')
        if m: paste(mid, m, x, gy - hi.height // 2 + 4)
    # gardens growing
    for i, x in enumerate([90, 330, 610, 990]):
        p = eob(prog(t, t_plant + i * 0.2, t_plant + i * 0.2 + 0.7))
        if p <= 0: continue
        im = asset('palm' if i % 2 == 0 else 'bush', palm if i % 2 == 0 else bush)
        sc = max(0.05, p) * (1.0 if i % 2 == 0 else 0.9)
        h_ = int(im.height * sc)
        paste(mid, im, x, gy - h_ // 2 + 6, scale=sc)
    # couple + children
    pc = prog(t, t_cas - 0.1, t_cas + 0.5)
    if pc > 0:
        walk = (lt * 0.0)
        paste(mid, person_c(170, (14, 12, 20), 0), 520, gy - 85, alpha=eo(pc))
        paste(mid, person_c(160, (14, 12, 20), 0, veil=True), 580, gy - 80, alpha=eo(pc))
        # hands joined
    pk = prog(t, t_hijos - 0.5, t_hijos + 0.2)
    if pk > 0:
        for j, x in enumerate((700, 760)):
            ph = int(((t * 2 + j * .5) % 1) * 8)
            paste(mid, person_c(95, (14, 12, 20), ph), x + 40 * pk, gy - 48 + 6 * abs(math.sin(t * 6 + j)), alpha=eo(pk))
    # peace glow
    pg = prog(t, t_proc, t_proc + 1.0) * (1 - prog(t, t_ciudad + 0.15, t_ciudad + 0.4) * 0.7)
    # pause dim before "de Babilonia" then big word
    pb = prog(t, t_debab - 0.25, t_debab + 0.25)
    if pb > 0:
        bab = asset('babw', lambda: text_img('BABILONIA', CINZ(130, 900), GOLDB, glow=20, gcol=GOLD))
        paste(mid, bab, W / 2, 820, alpha=eo(pb), scale=0.9 + 0.1 * eo(pb) + 0.02 * prog(t, t_debab, 41))
        pr = prog(t, t_debab + 0.1, t_debab + 0.6)
        paste(mid, asset('r57', lambda: text_img('Jeremías 29:5-7', CINZ(40, 700), GOLDB, glow=5)), W / 2, 960, alpha=eo(pr))
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    if pg > 0:
        paste(base, asset('peace', lambda: arr2im(radial(W / 2, 1300, 600, (90, 70, 30), 1.0))), W / 2, H / 2, alpha=0.0)
    dark = 0.22 * prog(t, t_ciudad + 0.2, t_ciudad + 0.45) * (1 - prog(t, t_debab - 0.1, t_debab + 0.3))
    return base, (z, dx, dy), dict(dark=dark, rays=1 + pg)

V10 = "Cuando en Babilonia se cumplan los setenta años, yo os visitaré".split()
def scene_v10(t, lt):
    base = asset('bg_cream', bg_cream).copy()
    dur = 8.45
    z = 1.04 + 0.06 * lt / dur; dx = 18 * math.sin(lt * 0.4); dy = -15 * lt / dur
    layer_bgword(base, '70', 'cream', t, dx, dy)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pg = asset('page7', lambda: parchment_page(PG_W, PG_H, 7)).copy()
    paste(pg, asset('p7h', lambda: text_img('JEREMÍAS 29', CINZ(36, 800), GOLD, spacing=6)), PG_W / 2, 110)
    lab = asset('p7lab', lambda: text_img('29:10', CINZ(110, 900), GOLD, glow=0))
    paste(pg, lab, PG_W / 2, 330, alpha=eo(prog(t, t_v10 + 0.2, t_v10 + 0.9)))
    i0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_cuando) < 1e-6)
    times = [WORDS[i0 + k][1] for k in range(len(V10))]
    gold_set = {'Babilonia', 'setenta', 'años,'}
    draw_words(pg, V10, times, CORM(68, 700), lambda i, w: GOLD if w in gold_set else NAVY, 760, 86, PG_W / 2, 700, t)
    pr = prog(t, times[-1] + 0.3, times[-1] + 0.8)
    paste(pg, asset('r10', lambda: text_img('Jeremías 29:10', CINZ(40, 800), GOLD)), PG_W / 2, 1000, alpha=eo(pr))
    paste(mid, asset('pgshadow', pg_shadow), W / 2 + 10, H / 2 + 80)
    paste(mid, pg, W / 2, H / 2 + 60)
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    # freeze: 70 AÑOS slam
    fz = prog(t, t_setenta2, t_setenta2 + 0.06)
    dark = 0
    if fz > 0:
        ov = Image.new('RGBA', (W, H), NAVY + (int(200 * fz),)); base.alpha_composite(ov)
        sl = prog(t, t_setenta2, t_setenta2 + 0.18)
        big = asset('70big', lambda: text_img('70', CINZ(520, 900), GOLDB, glow=26, gcol=GOLD))
        ano = asset('70ano', lambda: text_img('AÑOS', CINZ(150, 900), GOLDB, glow=16, gcol=GOLD))
        s = lerp(1.35, 1.0, eo(sl)) + 0.03 * prog(t, t_setenta2 + 0.3, 49.6)
        paste(base, big, W / 2, 860, alpha=eo(sl), scale=s)
        paste(base, ano, W / 2, 1180, alpha=eo(sl), scale=s)
        dark = 0.25 * (1 - prog(t, t_setenta2 + 0.3, t_setenta2 + 0.8))
    return base, (z, dx, dy), dict(dark=dark)

TL = [(150, '597 a.C.', 'Exilio y carta\nde Jeremías', -1), (400, '586 a.C.', 'Cae\nJerusalén', 1), (670, '539 a.C.', 'Cae\nBabilonia', -1), (930, '538 a.C.', 'Comienza\nel regreso', 1)]
def scene_timeline(t, lt):
    base = asset('bg_desert', lambda: arr2im(gradient(None, None, [(0, (10, 18, 32)), (0.35, (30, 38, 62)), (0.6, (150, 92, 58)), (0.72, (226, 170, 100)), (0.76, (120, 80, 50)), (1, (40, 28, 26))]))).copy()
    dur = 5.3
    z = 1.0 + 0.05 * lt / dur; dx = -50 * lt / dur; dy = 0
    layer_bgword(base, '70', 'dark', t, dx, dy)
    paste(base, asset('dsun', lambda: dot_sprite(80)), 760 + dx * 0.2, 1390, alpha=0.8)
    paste(base, asset('jer_far', lambda: skyline_jerusalem(520, (60, 40, 40), (240, 190, 120), seed=8, scale=0.45, height=200)), 900 + dx * 0.3, 1370)
    for i, (c, yo, sp_) in enumerate([((90, 58, 45), 1490, 0.4), ((60, 40, 36), 1600, 0.8), ((30, 22, 24), 1760, 1.3)]):
        hm = asset(f'dune{i}', lambda c=c, i=i: hills(1600, 600, c, 20 + i, 40 + 15 * i))
        paste(base, hm, W / 2 + dx * sp_, yo + 300 - 230)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(mid)
    y0 = 860
    lp = eo(prog(t, 49.6, 50.3))
    d.line((80, y0, 80 + (W - 160) * lp, y0), fill=GOLDB + (200,), width=4)
    node_t = [t_muchos + 0.2, t_muchos + 1.0, t_muchos + 1.8, t_muchos + 2.6]
    for (x, yr, desc, side), nt in zip(TL, node_t):
        p = prog(t, nt, nt + 0.35)
        if p <= 0: continue
        paste(mid, asset('ng', lambda: dot_sprite(16)), x, y0, alpha=eo(p), scale=1.6)
        d.ellipse((x - 12, y0 - 12, x + 12, y0 + 12), fill=GOLDB + (int(255 * eo(p)),))
        yi = asset('y' + yr, lambda yr=yr: text_img(yr, CINZ(44, 900), GOLDB, glow=5))
        di = asset('d' + yr, lambda desc=desc: multiline(desc, MONT(30, 700), CREAM))
        if side < 0:
            paste(mid, yi, x, y0 - 160 - 10 * (1 - eo(p)), alpha=eo(p)); paste(mid, di, x, y0 - 85, alpha=eo(p))
        else:
            paste(mid, yi, x, y0 + 70 + 10 * (1 - eo(p)), alpha=eo(p)); paste(mid, di, x, y0 + 150, alpha=eo(p))
        d.line((x, y0 + (-40 if side < 0 else 14), x, y0 + (-14 if side < 0 else 40)), fill=GOLDB + (int(200 * eo(p)),), width=2)
    # elders fade, children walk toward Jerusalem
    fade_e = prog(t, t_muchos + 1.3, t_muchos + 2.8)
    gy = 1560
    for j, x in enumerate((140, 250, 340)):
        ph = int(((t * 1.2 + j * .3) % 1) * 8)
        paste(mid, person_c(170, (14, 10, 14), ph, staff=True, bent=0.6), x + lt * 18, gy - 80 + j * 10, alpha=1 - fade_e)
    ch = prog(t, t_muchos + 2.2, t_muchos + 3.0)
    if ch > 0:
        for j in range(4):
            ph = int(((t * 2.2 + j * .25) % 1) * 8)
            x = 160 + j * 90 + (lt - 2.6) * 70
            paste(mid, person_c(100, (14, 10, 14), ph), x, gy - 40 + (j % 2) * 15, alpha=eo(ch))
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), dict(rays=1.4)

def multiline(txt, f, col):
    ims = [text_img(s, f, col) for s in txt.split('\n')]
    w_ = max(i.width for i in ims); h_ = sum(i.height - 14 for i in ims) + 14
    out = Image.new('RGBA', (w_, h_), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, ((w_ - i.width) // 2, y)); y += i.height - 14
    return out

MIS = "Dios va a cumplir mis planes este año".split()
FIEL2 = "aunque la espera dure más que tu vida".split()
def scene_twist(t, lt):
    base = asset('bg_dark', bg_dark).copy()
    dur = 9.35
    z = 1.0 + 0.07 * lt / dur; dx = 15 * math.sin(lt * 0.35); dy = -20 * lt / dur
    layer_bgword(base, '70', 'dark', t, dx, dy)
    # beam from above
    bp_ = eo(prog(t, t_dios_fiel - 0.3, t_dios_fiel + 0.8)) * (1 + 0.3 * prog(t, t_yeso, t_yeso + 1.5))
    if bp_ > 0:
        beam = asset('beam', make_beam)
        paste(base, beam, W / 2, H / 2, alpha=min(1, bp_ * 0.9))
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    up = eo(prog(t, t_signif2 - 0.2, t_signif2 + 0.6))
    # verse 11 small
    va = eo(prog(lt, 0, 0.6)) * (1 - 0.6 * up)
    v11s = asset('v11s', lambda: multiline('«Porque yo sé los pensamientos\nque tengo acerca de vosotros…»', CORMI(52, 500), CREAM))
    paste(mid, v11s, W / 2, lerp(620, 470, up), alpha=va)
    paste(mid, asset('v11r', lambda: text_img('Jeremías 29:11', CINZ(32, 700), GOLDB)), W / 2, lerp(735, 585, up), alpha=va)
    # misreading
    i0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_dios_va) < 1e-6)
    times = [WORDS[i0 + k][1] for k in range(len(MIS))]
    ma = 1 - 0.7 * up
    pos, _ = draw_words(mid, MIS, times, CORM(58, 600), lambda i, w: CREAM, 1040, 80, W / 2, lerp(900, 730, up), t, alpha=ma)
    # strike-through "mis planes este año"
    sp = eo(prog(t, times[-1] + 0.15, times[-1] + 0.6))
    if sp > 0:
        x0 = pos[4][0] - 8; x1 = pos[7][0] + pos[7][2] + 8; yl = pos[4][1] + 6
        x1s = lerp(x0, x1, sp)
        ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(ln).line((x0, yl, x1s, yl - 4), fill=GOLDB + (255,), width=7)
        mid.alpha_composite(glowify(ln, 6, 1.5) if False else ln)
    # Dios es fiel
    pf = eo(prog(t, t_dios_fiel - 0.1, t_dios_fiel + 0.4))
    paste(mid, asset('fiel', lambda: text_img('Dios es fiel', CORM(110, 400), CREAM, glow=8, gcol=GOLD)), W / 2, 1000 + 15 * (1 - pf), alpha=pf)
    j0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_aunque) < 1e-6)
    times2 = [WORDS[j0 + k][1] for k in range(len(FIEL2))]
    draw_words(mid, FIEL2, times2, CINZ(70, 800), lambda i, w: GOLDB, 900, 96, W / 2, 1200, t, glow=8)
    fs = 1 + 0.04 * prog(t, t_yeso, t_yeso + 1.8)
    base.alpha_composite(apply_cam(mid, z * fs, dx, dy))
    return base, (z, dx, dy), dict(rays=1 + bp_ * 0.6)

def make_beam():
    yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
    wdt = 120 + yy_ * 0.28
    m = np.exp(-((xx_ - W / 2) / wdt) ** 2) * np.clip(1 - yy_ / (H * 0.95), 0, 1) ** 0.8
    im = Image.new('RGBA', (W, H), GOLDB + (0,)); im.putalpha(Image.fromarray((m * 120).astype(np.uint8)))
    return im

Q = "¿Qué promesa de Dios sigues esperando?".split()
def scene_question(t, lt):
    base = asset('bg_dark', bg_dark).copy()
    dur = 4.7
    z = 1.0 + 0.06 * lt / dur; dx = 12 * math.sin(lt * 0.6); dy = -10 * lt / dur
    layer_bgword(base, 'CONTEXTO', 'dark', t, dx, dy)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    paste(mid, asset('ytu', lambda: text_img('Y tú,', CORMI(80, 500), CREAM)), W / 2, 690, alpha=eo(prog(t, t_ytu - 0.05, t_ytu + 0.2)))
    i0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_que) < 1e-6)
    times = [WORDS[i0 + k][1] for k in range(len(Q))]
    draw_words(mid, Q, times, MONT(104, 900), lambda i, w: GOLDB if w.startswith(('promesa', 'esperando')) else CREAM, 940, 128, W / 2, 940, t, glow=0)
    pc = eo(prog(t, t_cuent - 0.1, t_cuent + 0.4))
    paste(mid, asset('cuent', lambda: text_img('Cuéntamelo en los comentarios', MONT(44, 600), GOLDB, glow=4)), W / 2, 1230 + 10 * (1 - pc), alpha=pc)
    bub = asset('bub', make_bubble)
    paste(mid, bub, W / 2, 1360, alpha=pc, scale=0.8 + 0.2 * eob(pc))
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), dict(rays=0.8)

def make_bubble():
    def fn(d, k):
        g = GOLDB + (255,)
        d.rounded_rectangle((10 * k, 10 * k, 150 * k, 100 * k), 24 * k, outline=g, width=4 * k)
        d.polygon([(40 * k, 98 * k), (70 * k, 98 * k), (30 * k, 130 * k)], fill=g)
        for x in (50, 80, 110): d.ellipse(((x - 7) * k, 48 * k, (x + 7) * k, 62 * k), fill=g)
    return ssdraw((160, 140), fn)

SG1 = "Sígueme en Versículo y Contexto".split()
SG2 = "Porque un versículo sin contexto… es solo media historia.".split()
def scene_sign(t, lt):
    base = asset('bg_cream', bg_cream).copy()
    dur = 5.2
    z = 1.0 + 0.05 * lt / dur; dx = 10 * math.sin(lt * 0.5); dy = -12 * lt / dur
    layer_bgword(base, 'CONTEXTO', 'cream', t, dx, dy)
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bk = asset('book', make_book)
    paste(mid, bk, W / 2, 640, alpha=eo(prog(lt, 0.2, 0.8)))
    i0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_sig) < 1e-6)
    times = [WORDS[i0 + k][1] for k in range(len(SG1))]
    draw_words(mid, SG1[:2], times[:2], CINZ(60, 700), lambda i, w: NAVY, 1000, 86, W / 2, 860, t)
    draw_words(mid, SG1[2:], times[2:], CINZ(74, 900), lambda i, w: GOLD, 1000, 86, W / 2, 960, t, glow=3)
    j0 = next(i for i, w in enumerate(WORDS) if abs(w[1] - t_porque2) < 1e-6)
    times2 = [WORDS[j0 + k][1] for k in range(len(SG2))]
    draw_words(mid, SG2, times2, CORMI(74, 600), lambda i, w: GOLD if w.startswith('contexto') else NAVY, 900, 88, W / 2, 1180, t)
    base.alpha_composite(apply_cam(mid, z, dx, dy))
    return base, (z, dx, dy), {}

def make_book():
    def fn(d, k):
        g = GOLD + (255,); n = NAVY + (255,); w = 4 * k
        cx = 160
        d.arc(((cx - 150) * k, 20 * k, (cx + 0) * k, 120 * k), 200, 340, fill=n, width=w)
        d.arc(((cx + 0) * k, 20 * k, (cx + 150) * k, 120 * k), 200, 340, fill=n, width=w)
        d.line([((cx - 145) * k, 52 * k), ((cx - 145) * k, 150 * k)], fill=n, width=w)
        d.line([((cx + 145) * k, 52 * k), ((cx + 145) * k, 150 * k)], fill=n, width=w)
        d.arc(((cx - 150) * k, 100 * k, (cx + 0) * k, 200 * k), 200, 340, fill=n, width=w)
        d.arc(((cx + 0) * k, 100 * k, (cx + 150) * k, 200 * k), 200, 340, fill=n, width=w)
        d.line([(cx * k, 38 * k), (cx * k, 130 * k)], fill=n, width=w)
        d.polygon([((cx + 40) * k, 40 * k), ((cx + 62) * k, 40 * k), ((cx + 62) * k, 185 * k), ((cx + 51) * k, 172 * k), ((cx + 40) * k, 185 * k)], fill=g)
    return ssdraw((320, 200), fn)

SCENES = dict(hook=scene_hook, verse=scene_verse, parch=scene_parch, map=scene_map, hanan=scene_hanan, life=scene_life,
              v10=scene_v10, timeline=scene_timeline, twist=scene_twist, question=scene_question, sign=scene_sign)

# ---------------- subtitles ----------------
GOLDKEY = {'setenta', 'babilonia', 'fiel', 'esperando'}
HIDE = [(t_verse - 0.3, t_verse_end + 0.9), (t_cuando - 0.2, find('visitaré') + 0.6), (t_dios_fiel - 0.2, t_yeso - 0.05), (t_ytu - 0.1, AUDIO_END + 1)]
def build_chunks():
    chunks = []; cur = []
    for i, (w, s, e) in enumerate(WORDS):
        cur.append(i)
        endp = w.endswith(('.', ',', ':', '?', '…', '»', '...'))
        if len(cur) >= 3 or endp or (i + 1 < len(WORDS) and WORDS[i + 1][1] - e > 0.45):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for k, c in enumerate(chunks):
        st = WORDS[c[0]][1]; en = WORDS[c[-1]][2] + 0.35
        if k + 1 < len(chunks): en = min(en + 0.4, WORDS[chunks[k + 1][0]][1])
        out.append((st, en, c))
    return out
CHUNKS = build_chunks()
def clean(w): return w.replace('«', '').replace('»', '').replace('...', '…')
def is_gold(i):
    w = WORDS[i][0].strip('.,:;¿?«»…').lower()
    if w in GOLDKEY: return True
    if w == 'dos' and i + 1 < len(WORDS) and WORDS[i + 1][0].lower().startswith('años'): return True
    if w == 'años' and WORDS[i - 1][0].lower() == 'dos': return True
    return False
_sc = {}
def sub_img(c, theme):
    k = (tuple(c), theme)
    if k in _sc: return _sc[k]
    f = MONT(62, 900)
    base_col = (255, 255, 255) if theme == 'dark' else NAVY
    gold = GOLDB if theme == 'dark' else GOLD
    parts = [(clean(WORDS[i][0]), gold if is_gold(i) else base_col) for i in c]
    parts = [(p.upper(), col) for p, col in parts]
    sp = f.getlength(' ')
    # wrap 2 lines if too wide
    ws = [f.getlength(p) for p, _ in parts]
    lines = [[]]; cw = 0
    for (p, col), w_ in zip(parts, ws):
        if lines[-1] and cw + sp + w_ > 900: lines.append([]); cw = 0
        lines[-1].append((p, col, w_)); cw += w_ + sp
    lh = 76; hh = lh * len(lines) + 40
    im = Image.new('RGBA', (W, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    scol = (0, 0, 0, 170) if theme == 'dark' else (247, 244, 236, 200)
    for li, ln in enumerate(lines):
        tw = sum(x[2] for x in ln) + sp * (len(ln) - 1); x = (W - tw) / 2; y = 14 + li * lh
        for p, col, w_ in ln:
            d.text((x, y), p, font=f, fill=col, stroke_width=5, stroke_fill=scol[:3]); x += w_ + sp
    sh = im.split()[3].filter(ImageFilter.GaussianBlur(8))
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0) if theme == 'dark' else (247, 244, 236, 0))
    shadow.putalpha(sh.point(lambda v: int(v * (0.6 if theme == 'dark' else 0.5))))
    shadow.alpha_composite(im); _sc[k] = shadow
    return shadow

def draw_subs(frame, t, theme):
    for a, b in HIDE:
        if a <= t <= b: return
    for st, en, c in CHUNKS:
        if st - 0.04 <= t < en:
            im = sub_img(c, theme)
            p = eo(prog(t, st - 0.04, st + 0.12))
            paste(frame, im, W / 2, 300 + 12 * (1 - p), alpha=p * (1 - prog(t, en - 0.08, en)), scale=0.94 + 0.06 * p)
            return

_cc = {}
def corner_img(txt, theme, align):
    k = (txt, theme, align)
    if k not in _cc:
        col = GRAYGOLD_D if theme == 'dark' else GRAYGOLD_L
        f = CINZ(21, 700)
        lines = txt.split('/')
        ims = [text_img(s, f, col, spacing=3) for s in lines]
        w_ = max(i.width for i in ims); im = Image.new('RGBA', (w_, 3 * 30 + 16), (0, 0, 0, 0))
        for j, i in enumerate(ims):
            x = 0 if align == 'l' else w_ - i.width
            im.alpha_composite(i, (x, j * 30))
        _cc[k] = im
    return _cc[k]
def draw_corners(frame, name, theme, alpha):
    cs = CORNERS[name]
    for j, (x, y, al) in enumerate([(50, 60, 'l'), (W - 50, 60, 'r'), (50, H - 160, 'l'), (W - 50, H - 160, 'r')]):
        im = corner_img(cs[j], theme, al)
        paste(frame, im, x if al == 'l' else x - im.width, y, alpha=alpha * 0.9, anchor='tl')
    d = ImageDraw.Draw(frame)

# ---------------- frame assembly ----------------
def scene_at(t):
    for i, s in enumerate(S):
        if s[1] <= t < s[2]: return i
    return len(S) - 1

def anim_time(t):
    for f in FREEZES:
        if f <= t < f + 0.3: return f
    return t

def render_scene(i, t):
    name, st, en, theme, bw = S[i]
    img, cam, ex = SCENES[name](t, t - st)
    return img, cam, ex, theme

def render_frame(fi):
    tr = fi / FPS
    t = anim_time(tr)
    i = scene_at(t)
    img, cam, ex, theme = render_scene(i, t)
    rays = ex.get('rays', 1.0); dark = ex.get('dark', 0.0)
    # transition from previous scene
    if i in TRANS:
        typ, dur = TRANS[i]
        st = S[i][1]
        p = prog(t, st, st + dur)
        if p < 1:
            pimg, pcam, pex, ptheme = render_scene(i - 1, t)
            if typ == 'fade':
                img = Image.blend(pimg, img, ss(p))
            else:  # page turn: diagonal sweep with curl highlight
                q = ss(p)
                m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
                x = lerp(W + 400, -500, q)
                d.polygon([(x, 0), (W + 600, 0), (W + 600, H), (x + 400, H)], fill=255)
                m = m.filter(ImageFilter.GaussianBlur(6))
                img = Image.composite(img, pimg, m)
                # curl shading strip
                sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
                d.polygon([(x - 90, 0), (x, 0), (x + 400, H), (x + 310, H)], fill=(255, 250, 235, 150))
                d.polygon([(x, 0), (x + 40, 0), (x + 440, H), (x + 400, H)], fill=(40, 30, 20, 90))
                img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
            if p < 0.5: theme = ptheme
    # overlays
    fr = overlays(img, t, cam, theme, fi, rays_a=rays, dark=dark)
    frame = Image.fromarray(fr).convert('RGBA')
    # corners (fade at scene changes)
    name = S[i][0]
    ca = min(prog(t, S[i][1], S[i][1] + 0.5), 1 - prog(t, S[i][2] - 0.3, S[i][2])) if i > 0 else 1 - prog(t, S[i][2] - 0.3, S[i][2])
    draw_corners(frame, name, theme if not (i in TRANS and prog(t, S[i][1], S[i][1] + TRANS[i][1]) < 0.5) else S[i][3], ca)
    draw_subs(frame, tr, S[i][3])
    return np.asarray(frame.convert('RGB'))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'test':
        for tt in map(float, sys.argv[3:]):
            fi = int(tt * FPS)
            Image.fromarray(render_frame(fi)).save(f'{sys.argv[2]}/t_{tt:06.2f}.jpg', quality=88)
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(render_frame(fi).tobytes())
            if fi % 48 == 0: print(out, fi, flush=True)
        p.stdin.close(); p.wait()
