import numpy as np, math, sys, os, subprocess, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = '/tmp/claude-0/s/122980627529/scratchpad/'
FD = S + 'fonts/'
W, H = 1080, 1920
FPS = 24
DUR = 24.27
NF = int(round(DUR * FPS))
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
WHITE = (255, 255, 255)

@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(FD + name + '.ttf', size)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eob(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, p): return a + (b - a) * p

# ---------------- sprites ----------------
@functools.lru_cache(None)
def tsprite(text, fname, size, fill, track=0, glow=None, shadow=False):
    f = font(fname, size)
    if track:
        widths = [f.getlength(c) for c in text]
        tw = int(sum(widths) + track * (len(text) - 1))
    else:
        tw = int(f.getlength(text))
    asc, desc = f.getmetrics()
    pad = int(size * 0.5)
    im = Image.new('RGBA', (tw + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def draw(dr, col):
        if track:
            x = pad
            for c, w_ in zip(text, widths):
                dr.text((x, pad), c, font=f, fill=col); x += w_ + track
        else:
            dr.text((pad, pad), text, font=f, fill=col)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), (0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.08))
        out = Image.alpha_composite(out, sh)
    if glow:
        g = Image.new('RGBA', im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(g), glow)
        g = g.filter(ImageFilter.GaussianBlur(size * 0.18))
        out = Image.alpha_composite(out, g); out = Image.alpha_composite(out, g)
    draw(d, fill + (255,) if len(fill) == 3 else fill)
    out = Image.alpha_composite(out, im)
    return out, pad, tw

def tw_of(text, fname, size, track=0):
    f = font(fname, size)
    if track: return sum(f.getlength(c) for c in text) + track * (len(text) - 1)
    return f.getlength(text)

def paste(dst, spr, x, y, alpha=1.0, scale=1.0):
    """paste sprite with its top-left at x,y (floats); scale around sprite center"""
    if alpha <= 0.003: return
    if scale != 1.0:
        w0, h0 = spr.size
        nw, nh = max(1, int(w0 * scale)), max(1, int(h0 * scale))
        cx, cy = x + w0 / 2, y + h0 / 2
        spr = spr.resize((nw, nh), Image.BICUBIC)
        x, y = cx - nw / 2, cy - nh / 2
    if alpha < 0.999:
        a = spr.getchannel('A').point(lambda v: int(v * alpha))
        spr = spr.copy(); spr.putalpha(a)
    x, y = int(round(x)), int(round(y))
    sw, sh = spr.size
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(dst.size[0], x + sw), min(dst.size[1], y + sh)
    if x1 <= x0 or y1 <= y0: return
    dst.alpha_composite(spr.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))

def text_c(dst, text, fname, size, fill, cx, cy, alpha=1, scale=1, track=0, glow=None, shadow=False):
    spr, pad, tw = tsprite(text, fname, size, fill, track, glow, shadow)
    asc, desc = font(fname, size).getmetrics()
    paste(dst, spr, cx - tw / 2 - pad, cy - (asc + desc) / 2 - pad - size * 0.05, alpha, scale)

def text_l(dst, text, fname, size, fill, x, cy, alpha=1, scale=1, track=0, glow=None, shadow=False):
    spr, pad, tw = tsprite(text, fname, size, fill, track, glow, shadow)
    asc, desc = font(fname, size).getmetrics()
    paste(dst, spr, x - pad, cy - (asc + desc) / 2 - pad - size * 0.05, alpha, scale)

def layout_words(words, fname, size, maxw, sp=None):
    f = font(fname, size)
    sp = sp if sp is not None else f.getlength(' ')
    lines = [[]]; lw = 0
    for w in words:
        ww = f.getlength(w)
        if lines[-1] and lw + sp + ww > maxw:
            lines.append([]); lw = 0
        lw += (sp if lines[-1] else 0) + ww
        lines[-1].append((w, ww))
    return lines, sp

# ---------------- line-art helper (2x supersample) ----------------
SSF = 2
class Art:
    def __init__(self):
        self.im = Image.new('RGBA', (W * SSF, H * SSF), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def line(self, pts, col, w, p=1.0):
        pts = progress_pts(pts, p)
        if len(pts) < 2: return
        q = [(x * SSF, y * SSF) for x, y in pts]
        self.d.line(q, fill=col, width=int(w * SSF), joint='curve')
        r = w * SSF / 2
        for x, y in (q[0], q[-1]):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    def poly(self, pts, fill, outline=None, w=1):
        q = [(x * SSF, y * SSF) for x, y in pts]
        self.d.polygon(q, fill=fill)
        if outline: self.line(list(pts) + [pts[0]], outline, w)
    def ellipse(self, box, fill=None, outline=None, w=1):
        self.d.ellipse([v * SSF for v in box], fill=fill, outline=outline, width=int(w * SSF))
    def rrect(self, box, r, fill=None, outline=None, w=1):
        self.d.rounded_rectangle([v * SSF for v in box], int(r * SSF), fill=fill, outline=outline, width=int(w * SSF))
    def arc(self, box, a0, a1, col, w):
        self.d.arc([v * SSF for v in box], a0, a1, fill=col, width=int(w * SSF))
    def get(self):
        return self.im.resize((W, H), Image.LANCZOS)

def progress_pts(pts, p):
    if p >= 1: return list(pts)
    if p <= 0: return []
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(seg); target = tot * p; out = [pts[0]]; acc = 0
    for i, s in enumerate(seg):
        if acc + s >= target:
            u = (target - acc) / s if s else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u)))
            return out
        out.append(pts[i + 1]); acc += s
    return out

def rgba(c, a): return (c[0], c[1], c[2], int(255 * clamp(a)))

# ---------------- precomputed backgrounds ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
rng = np.random.default_rng(3)
def noise_tex(sig, blur):
    n = Image.fromarray((rng.standard_normal((H // 2, W // 2)) * 40 + 128).clip(0, 255).astype(np.uint8))
    n = n.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    return (np.asarray(n, np.float32) - 128) / 40 * sig
dark = np.zeros((H, W, 3), np.float32)
c0 = np.array([30, 46, 70], np.float32); c1 = np.array([7, 13, 24], np.float32)
m = np.clip(rr, 0, 1)[..., None]
dark = c0 * (1 - m) + c1 * m
dark += noise_tex(3.0, 6)[..., None]
cream = np.array(CREAM, np.float32) * (1 - 0.10 * np.clip(rr, 0, 1.3)[..., None] ** 2)
cream = cream - np.array([0, 4, 12], np.float32) * np.clip(rr, 0, 1.2)[..., None]
fib = noise_tex(5.0, 1.2) + noise_tex(4.0, 12)
cream += fib[..., None]
def giant(col, alpha):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font('Cinzel-Bold', 400)
    tw = f.getlength('CASA')
    d.text(((W - tw) / 2, H * 0.40), 'CASA', font=f, fill=col + (255,))
    im = im.filter(ImageFilter.GaussianBlur(16))
    a = np.asarray(im, np.float32)[..., 3:] / 255 * alpha
    return a
gd = giant(GOLDB, 0.11); gc = giant(NAVY, 0.07)
BG = {'dark': (dark * (1 - gd) + np.array(GOLDB, np.float32) * gd).clip(0, 255),
      'cream': (cream * (1 - gc) + np.array(NAVY, np.float32) * gc).clip(0, 255)}
BGI = {k: Image.fromarray(v.astype(np.uint8)) for k, v in BG.items()}

# light rays (from upper right)
def make_rays():
    big = Image.new('L', (W, H), 0); d = ImageDraw.Draw(big)
    ox, oy = W * 0.82, -260
    r2 = np.random.default_rng(11)
    for i in range(16):
        ang = math.radians(95 + i * 4.6 + r2.uniform(-1.5, 1.5))
        wd = math.radians(r2.uniform(0.8, 2.3))
        L = 3200
        p1 = (ox + L * math.cos(ang - wd), oy + L * math.sin(ang - wd))
        p2 = (ox + L * math.cos(ang + wd), oy + L * math.sin(ang + wd))
        d.polygon([(ox, oy), p1, p2], fill=int(r2.uniform(60, 150)))
    big = big.filter(ImageFilter.GaussianBlur(28))
    a = np.asarray(big, np.float32) / 255
    fall = np.clip(1 - yy / (H * 1.05), 0, 1) ** 1.2
    return a * fall
RAYS = make_rays()
RAYS_I = Image.fromarray((RAYS * 255).astype(np.uint8))

VIG = {'dark': (1 - 0.55 * np.clip(rr - 0.35, 0, 1) ** 1.4)[..., None],
       'cream': (1 - 0.30 * np.clip(rr - 0.45, 0, 1) ** 1.4)[..., None]}
GRAIN = [(np.random.default_rng(100 + i).standard_normal((H, W)).astype(np.float32) * 5.0) for i in range(6)]

# dust particles
PN = 120
pr = np.random.default_rng(21)
P_x = pr.uniform(0, W, PN); P_y = pr.uniform(0, H, PN)
P_vx = pr.uniform(-6, 10, PN); P_vy = pr.uniform(-28, -6, PN)
P_s = pr.choice([1, 2, 3, 4], PN, p=[0.45, 0.3, 0.17, 0.08]); P_ph = pr.uniform(0, 6.28, PN)
DOT = {}
for s in (1, 2, 3, 4):
    r = s * 3 + 2
    g = np.mgrid[-r:r + 1, -r:r + 1]
    k = np.exp(-(g[0] ** 2 + g[1] ** 2) / (2 * (s * 0.9 + 0.3) ** 2)).astype(np.float32)
    DOT[s] = k

# soft glow sprite
def glow_sprite(rad, col, a=1.0):
    n = rad * 2
    g = np.mgrid[0:n, 0:n].astype(np.float32)
    d = np.sqrt((g[0] - rad) ** 2 + (g[1] - rad) ** 2) / rad
    al = np.clip(1 - d, 0, 1) ** 2.2 * a
    im = np.zeros((n, n, 4), np.uint8); im[..., :3] = col; im[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(im, 'RGBA')
GLOW = {}
def glow(rad, col, a=1.0):
    k = (rad, col, round(a, 2))
    if k not in GLOW: GLOW[k] = glow_sprite(rad, col, a)
    return GLOW[k]

# ---------------- timeline ----------------
SCENES = [  # name, start, mode
    ('hook', 0.0, 'dark'), ('verse', 3.88, 'cream'), ('contrast', 7.6, 'dark'),
    ('timeline', 13.45, 'dark'), ('question', 17.5, 'cream'), ('follow', 18.9, 'dark'), ('half', 20.75, 'cream')]
TRANS = {1: ('flash', 0.30), 2: ('fade', 0.30), 3: ('fade', 0.35), 4: ('fade', 0.30), 5: ('page', 0.50), 6: ('page', 0.50)}
FREEZE = (3.16, 3.46)

def vtime(t):
    return FREEZE[0] if FREEZE[0] <= t < FREEZE[1] else t

def scene_at(t):
    idx = 0
    for i, s in enumerate(SCENES):
        if t >= s[1]: idx = i
    return idx

def scene_end(i): return SCENES[i + 1][1] if i + 1 < len(SCENES) else DUR

CORNERS = {
    'hook': ['MATEO 2|BELÉN|JUDEA', 'VERSÍCULO 11|REINA-VALERA|1960', 'UN DETALLE|QUE CASI|NADIE NOTA', 'LECTURA|ATENTA|DEL TEXTO'],
    'verse': ['MATEO 2:11|REINA-VALERA|1960', 'LOS MAGOS|ENTRAN|A LA CASA', 'BELÉN|DE|JUDEA', 'EL NIÑO|CON SU|MADRE MARÍA'],
    'contrast': ['MATEO 2|NO DICE|ESTABLO', 'MATEO 2|DICE|CASA', 'LUCAS 2|EL PESEBRE|ESA NOCHE', 'MATEO 2|EL NIÑO|CON SU MADRE'],
    'timeline': ['LUCAS 2|LOS PASTORES|ESA NOCHE', 'MATEO 2|LOS MAGOS|DESPUÉS', 'LA ESTRELLA|SOBRE|BELÉN', 'UNA LÍNEA|DE|TIEMPO'],
    'question': ['MATEO 2:11|CASA|NIÑO', 'LEE|CON|CONTEXTO', 'BELÉN|DE|JUDEA', 'REINA-VALERA|1960|ESTUDIO'],
    'follow': ['VERSÍCULO|Y|CONTEXTO', 'SÍGUEME|PARA|MÁS', 'LA BIBLIA|CON EL TEXTO|EN LA MANO', 'MATEO 2|BELÉN|JUDEA'],
    'half': ['VERSÍCULO|Y|CONTEXTO', 'SIN CONTEXTO|SOLO|MEDIA HISTORIA', 'LEE|EL TEXTO|COMPLETO', 'MATEO 2|BELÉN|JUDEA'],
}

KEY = {'casa', 'niño', 'establo', 'recién', 'nacido', 'pastores', 'meses'}
def is_key(w):
    return w.lower().strip('.,:;«»¿?¡!') in KEY
SUBS = [  # (words with times), end ; only shown in hook (first two), contrast, timeline
    ([('Mateo', 0.0), ('2:11', 0.58)], 1.24),
    ([('tiene', 1.24), ('un', 1.6), ('detalle', 1.72), ('que', 2.04)], 2.22),
    ([('No', 7.9), ('dice', 8.02), ('establo:', 8.3)], 9.4),
    ([('dice', 9.4), ('casa.', 9.62)], 10.62),
    ([('No', 10.68), ('dice', 10.78), ('recién', 11.02), ('nacido:', 11.4)], 12.4),
    ([('dice', 12.4), ('niño.', 12.5)], 13.4),
    ([('Los', 13.52), ('magos', 13.62), ('llegaron', 13.98)], 14.32),
    ([('después', 14.32), ('que', 14.76), ('los', 15.0), ('pastores,', 15.14)], 16.0),
    ([('quizá', 16.0), ('meses', 16.24), ('más', 16.64), ('tarde.', 16.86)], 17.45),
]

# ---------------- page used in hook ----------------
VERSE_PAGE = [('9', 'Ellos, habiendo oído al rey, se fueron; y he aquí la estrella que habían visto en el oriente iba delante de ellos, hasta que llegando, se detuvo sobre donde estaba el niño.'),
              ('10', 'Y al ver la estrella, se regocijaron con muy grande gozo.'),
              ('11', 'Y al entrar en la casa, vieron al niño con su madre María, y postrándose, lo adoraron; y abriendo sus tesoros, le ofrecieron presentes: oro, incienso y mirra.')]
PW, PH = 720, 900
def build_page(hl):
    im = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
    a = np.zeros((PH, PW, 4), np.float32)
    g = np.mgrid[0:PH, 0:PW].astype(np.float32)
    e = np.minimum(np.minimum(g[0], PH - g[0]), np.minimum(g[1], PW - g[1]))
    shade = np.clip(e / 70, 0, 1) ** 0.6
    base = np.array([236, 226, 203], np.float32)
    a[..., :3] = base * (0.80 + 0.20 * shade)[..., None] + noise_tex(4, 1.5)[:PH, :PW, None]
    a[..., 3] = 255
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(im)
    d.rectangle((26, 26, PW - 27, PH - 27), outline=GOLD + (255,), width=3)
    d.rectangle((38, 38, PW - 39, PH - 39), outline=GOLD + (150,), width=1)
    ft = font('Cinzel-Bold', 40)
    tw = ft.getlength('MATEO 2'); d.text(((PW - tw) / 2, 70), 'MATEO 2', font=ft, fill=GOLD)
    d.line((PW / 2 - 140, 135, PW / 2 + 140, 135), fill=GOLD, width=2)
    fb = font('Cormorant-Medium', 41); fn = font('Cinzel-Bold', 24)
    x0, x1 = 80, PW - 80; y = 170; lh = 52; casa = None
    for num, txt in VERSE_PAGE:
        x = x0
        d.text((x, y + 4), num, font=fn, fill=GOLD); x += fn.getlength(num) + 8
        for wd in txt.split(' '):
            ww = fb.getlength(wd)
            if x + ww > x1: x = x0; y += lh
            col = NAVY
            if num == '11' and wd == 'casa,' and casa is None:
                casa = (x + fb.getlength('casa') / 2, y + 26)
                if hl > 0:
                    d.rounded_rectangle((x - 6, y + 4, x + fb.getlength('casa') + 6, y + 50), 8, fill=tuple(int(lerp(c0_, c1_, 0.45 * hl)) for c0_, c1_ in zip((234, 224, 200), GOLDB)) + (255,))
                    d.line((x - 2, y + 50, x + fb.getlength('casa') + 2, y + 50), fill=GOLD + (int(255 * hl),), width=4)
                    col = tuple(int(lerp(NAVY[i], (125, 88, 28)[i], hl)) for i in range(3))
            d.text((x, y), wd, font=fb, fill=col + (235,))
            x += ww + fb.getlength(' ')
        y += lh + 14
    return im, casa
PAGE0, CASA_PT = build_page(0)
PAGE1, _ = build_page(1)

# ---------------- scene renderers (mid layer RGBA) ----------------
def hook(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hl = sm((t - 2.6) / 0.5) * 0.85
    page = Image.blend(PAGE0, PAGE1, hl) if 0 < hl < 1 else (PAGE1 if hl >= 1 else PAGE0)
    ang = -3 + 1.2 * math.sin(t * 0.8)
    sc = lerp(1.10, 1.0, eo(t / 1.8))
    rp = page.resize((int(PW * sc), int(PH * sc)), Image.BICUBIC).rotate(ang, Image.BICUBIC, expand=True)
    pcx, pcy = 540, 930
    # halo
    paste(mid, glow(560, GOLDB, 0.35), pcx - 560, pcy - 560)
    # shadow
    shp = Image.new('RGBA', rp.size, (0, 0, 0, 0)); shp.putalpha(rp.getchannel('A').point(lambda v: int(v * 0.55)))
    shp = shp.filter(ImageFilter.GaussianBlur(18))
    paste(mid, shp, pcx - rp.size[0] / 2 + 14, pcy - rp.size[1] / 2 + 22)
    paste(mid, rp, pcx - rp.size[0] / 2, pcy - rp.size[1] / 2, alpha=sm(t / 0.35))
    # casa point after transform
    cx0, cy0 = (CASA_PT[0] - PW / 2) * sc, (CASA_PT[1] - PH / 2) * sc
    a = math.radians(-ang)
    tx = pcx + cx0 * math.cos(a) - cy0 * math.sin(a); ty = pcy + cx0 * math.sin(a) + cy0 * math.cos(a)
    # lens path
    p = eo(t / 1.7)
    lx = lerp(1000, tx, p) + 10 * math.sin(t * 2.1) * (1 - p * 0.5)
    ly = lerp(1560, ty, p) + 8 * math.cos(t * 1.7)
    R = 150; mag = 1.75
    box = (int(lx - R / mag), int(ly - R / mag), int(lx + R / mag), int(ly + R / mag))
    crop = mid.crop(box).resize((2 * R, 2 * R), Image.BICUBIC)
    maskn = np.zeros((2 * R, 2 * R), np.uint8)
    mimg = Image.fromarray(maskn); ImageDraw.Draw(mimg).ellipse((0, 0, 2 * R - 1, 2 * R - 1), fill=255)
    lens = Image.new('RGBA', (2 * R, 2 * R), (0, 0, 0, 0)); lens.paste(crop, (0, 0), mimg)
    # glass tint
    tint = Image.new('RGBA', (2 * R, 2 * R), (255, 240, 210, 0)); tint.putalpha(mimg.point(lambda v: int(v * 0.10)))
    lens = Image.alpha_composite(lens, tint)
    art = Art()
    # handle
    ha = math.radians(45); hx0, hy0 = lx + (R + 8) * math.cos(ha), ly + (R + 8) * math.sin(ha)
    hx1, hy1 = lx + (R + 250) * math.cos(ha), ly + (R + 250) * math.sin(ha)
    art.line([(hx0, hy0), (hx1, hy1)], (60, 40, 20, 255), 40)
    art.line([(hx0, hy0), (hx1, hy1)], GOLD + (255,), 32)
    art.line([(hx0 + 30 * math.cos(ha), hy0 + 30 * math.sin(ha)), (hx1 - 10, hy1 - 10)], GOLDB + (255,), 8)
    art.line([(hx0, hy0), (hx0 + 34 * math.cos(ha), hy0 + 34 * math.sin(ha))], GOLDB + (255,), 46)
    am = art.get()
    paste(mid, am, 0, 0)
    paste(mid, lens, lx - R, ly - R)
    art = Art()
    art.ellipse((lx - R - 9, ly - R - 9, lx + R + 9, ly + R + 9), outline=GOLD + (255,), w=20)
    art.ellipse((lx - R - 4, ly - R - 4, lx + R + 4, ly + R + 4), outline=GOLDB + (255,), w=6)
    art.arc((lx - R + 22, ly - R + 22, lx + R - 22, ly + R - 22), 200, 250, (255, 255, 255, 120), 7)
    paste(mid, art.get(), 0, 0)
    if hl > 0:
        ring = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        paste(ring, glow(260, GOLDB, 0.5 * hl), lx - 260, ly - 260)
        ImageDraw.Draw(ring).ellipse((lx - R + 4, ly - R + 4, lx + R - 4, ly + R - 4), fill=(0, 0, 0, 0))
        paste(mid, ring, 0, 0)
    # texts
    a1 = sm((t - 1.72) / 0.3)
    if a1 > 0:
        paste(mid, glow(500, (5, 10, 20), 0.6 * a1), 40, 1100)
        text_c(mid, 'Un detalle que', 'Cormorant-LightItalic', 78, (250, 247, 240), 540, 1540 + 20 * (1 - a1), a1, shadow=True)
    a2 = (t - 2.22) / 0.35
    if a2 > 0:
        size = 84
        while tw_of('CASI NADIE NOTA', 'Cinzel-Bold', size, 4) > 960: size -= 2
        text_c(mid, 'CASI NADIE NOTA', 'Cinzel-Bold', size, GOLDB, 540, 1650, sm(a2), scale=lerp(1.35, 1.0, eob(a2)), track=4,
               glow=GOLDB + (150,), shadow=True)
        d = ImageDraw.Draw(mid)
        wl = 420 * eo((t - 2.5) / 0.5)
        if wl > 0:
            d.line((540 - wl, 1720, 540 + wl, 1720), fill=GOLDB + (200,), width=2)
    return mid

VERSE = [('«Y', 3.88), ('al', 4.22), ('entrar', 4.32), ('en', 4.62), ('la', 4.78), ('casa,', 4.88), ('vieron', 5.5), ('al', 5.72),
         ('niño', 5.92), ('con', 6.24), ('su', 6.5), ('madre', 6.68), ('María».', 6.92)]
VL, VSP = layout_words([w for w, _ in VERSE], 'Cormorant-Bold', 98, 800)

def verse(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    art = Art()
    op = eo(lt / 0.55)
    cy = 1000; hh = 470 * op
    top, bot = cy - hh, cy + hh
    art.rrect((95, top, 985, bot), 10, fill=(240, 232, 212, 255))
    art.rrect((120, top + 22, 960, bot - 22), 6, outline=GOLD + (200,), w=2.5)
    for yb in (top, bot):
        art.rrect((60, yb - 22, 1020, yb + 22), 22, fill=NAVY + (255,))
        art.rrect((70, yb - 12, 1010, yb + 12), 12, outline=GOLD + (255,), w=2)
        for xk in (52, 1028):
            art.ellipse((xk - 20, yb - 20, xk + 20, yb + 20), fill=GOLD + (255,))
    pg = art.get()
    shp = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shp.putalpha(pg.getchannel('A').point(lambda v: int(v * 0.25)))
    paste(mid, shp.filter(ImageFilter.GaussianBlur(20)), 10, 24)
    paste(mid, pg, 0, 0)
    if op < 0.95: return mid
    # ornament
    d = ImageDraw.Draw(mid)
    oy = 640
    ow = 160 * eo((lt - 0.4) / 0.5)
    d.line((540 - ow - 30, oy, 540 - 30, oy), fill=GOLD, width=2); d.line((540 + 30, oy, 540 + 30 + ow, oy), fill=GOLD, width=2)
    d.polygon([(540, oy - 12), (552, oy), (540, oy + 12), (528, oy)], fill=GOLD)
    # verse
    lh = 122
    y0 = 950 - (len(VL) - 1) * lh / 2 - 60
    f = font('Cormorant-Bold', 98)
    i = 0
    for li, line in enumerate(VL):
        lw = sum(ww for _, ww in line) + VSP * (len(line) - 1)
        x = 540 - lw / 2
        for w, ww in line:
            st = VERSE[i][1]; i += 1
            a = (t - st) / 0.22
            if a > 0:
                key = w.strip('.,«»') in ('casa', 'niño')
                ycen = y0 + li * lh + 14 * (1 - eo(a))
                if key:
                    sw = eo((t - st) / 0.4)
                    hl = Image.new('RGBA', (int(ww + 24), 84), (0, 0, 0, 0))
                    ImageDraw.Draw(hl).rounded_rectangle((0, 0, int((ww + 24) * sw), 83), 14, fill=GOLDB + (120,))
                    paste(mid, hl, x - 12, ycen - 36)
                    paste(mid, glow(int(ww * 0.9), GOLDB, 0.45), x + ww / 2 - int(ww * 0.9), ycen - int(ww * 0.9))
                text_l(mid, w, 'Cormorant-Bold', 98, GOLD if key else NAVY, x, ycen, sm(a),
                       scale=lerp(1.25, 1, eob(a)) if key else 1)
            x += ww + VSP
    ar = sm((lt - 0.5) / 0.4)
    text_c(mid, 'Mateo 2:11 (RVR1960)', 'Cinzel-Bold', 48, GOLD, 540, 1330, ar, track=2)
    d.line((540 - 220 * ar, 1385, 540 + 220 * ar, 1385), fill=GOLD + (int(200 * ar),), width=2)
    return mid

def stable_lines():
    L = []
    L.append([(120, 905), (290, 760), (460, 905)])
    L.append([(150, 905), (150, 1185)]); L.append([(430, 905), (430, 1185)])
    L.append([(120, 905), (460, 905)])
    L.append([(100, 1185), (480, 1185)])
    L.append([(200, 790 + 35), (290, 780 - 10)])
    L.append([(215, 1095), (365, 1095), (345, 1150), (235, 1150), (215, 1095)])
    L.append([(240, 1150), (225, 1185)]); L.append([(340, 1150), (355, 1185)])
    for k in range(6):
        x = 228 + k * 22; L.append([(x, 1095), (x + 12, 1072 - (k % 2) * 6)])
    for k in range(5):
        x = 175 + k * 55; L.append([(x, 1183), (x + 18, 1168)])
    L.append([(150, 960), (430, 960)])
    return L
def house_lines():
    L = []
    L.append([(650, 1185), (650, 895), (950, 895), (950, 1185)])
    L.append([(630, 895), (970, 895)]); L.append([(640, 878), (960, 878)])
    L.append([(630, 895), (640, 878)]); L.append([(970, 895), (960, 878)])
    L.append([(620, 1185), (990, 1185)])
    L.append([(765, 1185), (765, 1100), (795, 1072), (825, 1100), (825, 1185)])
    # outer stairs
    L.append([(990, 1185), (950, 1105)])
    for k in range(5):
        y = 1185 - k * 18; L.append([(990 - k * 9, y), (950, y)])
    return L
STL = stable_lines(); HSL = house_lines()

def contrast(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    partB = sm((t - 10.62) / 0.35)
    aA = 1 - partB
    if aA > 0.01:
        art = Art()
        dv = eo(lt / 0.45)
        art.line([(540, 1020 - 440 * dv), (540, 1020 + 440 * dv)], GOLDB + (int(200 * aA),), 2.5)
        dim = 1 - 0.5 * sm((t - 8.9) / 0.4)
        p = eo((lt - 0.1) / 0.9)
        cA = rgba((236, 230, 216), 0.9 * aA * dim)
        n = len(STL)
        for i, ln in enumerate(STL):
            art.line(ln, cA, 3.2, clamp(p * n - i * 0.55))
        # strike
        sp = eo((t - 8.35) / 0.4)
        if sp > 0:
            art.line([(110, 1235), (470, 795)], GOLDB + (int(255 * aA),), 11, sp)
        # house
        hp = eo((t - 8.9) / 0.7)
        lit = sm((t - 9.55) / 0.35)
        hc = tuple(int(lerp(a, b, lit)) for a, b in zip((200, 196, 186), GOLDB))
        n2 = len(HSL)
        for i, ln in enumerate(HSL):
            art.line(ln, rgba(hc, 0.85 * aA), 3.2 if not lit else 3.6, clamp(hp * n2 - i * 0.6))
        if lit > 0:
            paste(mid, glow(330, (255, 190, 110), 0.55 * lit * aA), 800 - 330, 1060 - 330)
            art.poly([(767, 1183), (767, 1101), (795, 1075), (823, 1101), (823, 1183)], rgba((255, 205, 130), 0.95 * lit * aA))
            art.rrect((862, 950, 908, 996), 4, fill=rgba((255, 210, 140), lit * aA), outline=rgba(GOLDB, aA), w=3)
            art.rrect((690, 950, 730, 990), 4, fill=rgba((255, 210, 140), lit * aA), outline=rgba(GOLDB, aA), w=3)
        paste(mid, art.get(), 0, 0)
        la = sm((lt - 0.4) / 0.4) * aA * dim
        text_c(mid, 'ESTABLO', 'Cinzel-Bold', 54, (236, 230, 216), 290, 1300, la, track=3)
        if sp > 0:
            d = ImageDraw.Draw(mid)
            d.line((160, 1303, 160 + 260 * sp, 1303), fill=GOLDB + (int(255 * aA),), width=6)
        cl = (t - 9.62) / 0.3
        if cl > 0:
            text_c(mid, 'CASA', 'Cinzel-Bold', 62, GOLDB, 800, 1300, sm(cl) * aA, scale=lerp(1.4, 1, eob(cl)), track=4,
                   glow=GOLDB + (160,))
        if hp > 0 and lit <= 0:
            text_c(mid, '?', 'Cinzel-Bold', 54, (200, 196, 186), 800, 1300, 0.5 * sm((t - 9.0) / 0.3))
    if partB > 0.01:
        art = Art()
        # ornament frame
        ow = 300 * eo((t - 10.8) / 0.5)
        art.line([(540 - ow, 690), (540 + ow, 690)], rgba(GOLDB, partB * 0.8), 2)
        art.line([(540 - ow, 1390), (540 + ow, 1390)], rgba(GOLDB, partB * 0.8), 2)
        paste(mid, art.get(), 0, 0)
        dimr = 1 - 0.55 * sm((t - 12.2) / 0.3)
        for w, st, x in (('recién', 11.02, None), ('nacido', 11.4, None)):
            pass
        a1 = sm((t - 11.0) / 0.25); a2 = sm((t - 11.38) / 0.25)
        fw = tw_of('recién nacido', 'Cormorant-SemiBoldItalic', 124)
        x0 = 540 - fw / 2
        text_l(mid, 'recién', 'Cormorant-SemiBoldItalic', 124, (245, 240, 230), x0, 880, a1 * partB * dimr, shadow=True)
        text_l(mid, 'nacido', 'Cormorant-SemiBoldItalic', 124, (245, 240, 230),
               x0 + tw_of('recién ', 'Cormorant-SemiBoldItalic', 124), 880, a2 * partB * dimr, shadow=True)
        sp = eo((t - 11.95) / 0.35)
        if sp > 0:
            art = Art()
            art.line([(x0 - 20, 900), (x0 + fw + 20, 870)], rgba(GOLDB, partB), 10, sp)
            paste(mid, art.get(), 0, 0)
        na = (t - 12.5) / 0.35
        if na > 0:
            paste(mid, glow(380, GOLDB, 0.35 * sm(na)), 540 - 380, 1170 - 380)
            text_c(mid, 'niño', 'Cinzel-Bold', 200, GOLDB, 540, 1170, sm(na) * partB, scale=lerp(1.5, 1, eob(na)), track=6,
                   glow=GOLDB + (170,), shadow=True)
    return mid

# stars for night
sr_ = np.random.default_rng(5)
STARS = [(sr_.uniform(40, 1040), sr_.uniform(440, 980), sr_.uniform(1, 2.6), sr_.uniform(0, 6.28)) for _ in range(90)]
def figure(art, x, y, s, col, rim, crown=0, staff=False, step=0.0):
    b = math.sin(step) * 3
    body = [(x - 26 * s, y), (x - 15 * s, y - 95 * s + b), (x + 15 * s, y - 95 * s + b), (x + 28 * s, y)]
    art.poly(body, col, rim, 2)
    hy = y - 112 * s + b
    art.ellipse((x - 15 * s, hy - 16 * s, x + 15 * s, hy + 16 * s), fill=col, outline=rim, w=2)
    if crown == 1:
        art.poly([(x - 14 * s, hy - 10 * s), (x - 16 * s, hy - 34 * s), (x - 6 * s, hy - 22 * s), (x, hy - 38 * s),
                  (x + 6 * s, hy - 22 * s), (x + 16 * s, hy - 34 * s), (x + 14 * s, hy - 10 * s)], col, rim, 2)
    elif crown == 2:
        art.poly([(x - 18 * s, hy - 8 * s), (x, hy - 44 * s), (x + 18 * s, hy - 8 * s)], col, rim, 2)
    elif crown == 3:
        art.ellipse((x - 20 * s, hy - 26 * s, x + 20 * s, hy - 2 * s), fill=col, outline=rim, w=2)
    # gift
    art.rrect((x + 16 * s, y - 70 * s + b, x + 34 * s, y - 52 * s + b), 2, fill=rim)
    if staff:
        art.line([(x - 30 * s, y), (x - 34 * s, y - 140 * s + b)], rim, 3)

def tl_x(t):
    pts = [(13.55, 130), (15.14, 270), (16.24, 810), (17.2, 950)]
    if t <= pts[0][0]: return 130
    for (t0, x0), (t1, x1) in zip(pts, pts[1:]):
        if t <= t1: return lerp(x0, x1, sm((t - t0) / (t1 - t0)) if t1 - t0 < 1.3 else (t - t0) / (t1 - t0))
    return 950

def timeline(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    art = Art()
    for (x, y, r, ph) in STARS:
        a = 0.35 + 0.35 * math.sin(t * 2.5 + ph)
        art.ellipse((x - r, y - r, x + r, y + r), fill=rgba((240, 230, 205), a))
    # big star
    sx, sy = 820, 560
    burst = math.exp(-max(0, t - 16.2) * 2.5) if t >= 16.2 else 0
    sb = 0.6 + 0.4 * sm(lt / 0.6) + 0.5 * burst
    paste(mid, glow(int(170 + 140 * burst), GOLDB, min(1, 0.55 * sb)), sx - int(170 + 140 * burst), sy - int(170 + 140 * burst))
    rs = 1 + 0.06 * math.sin(t * 3) + 0.35 * burst
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rad = (62 if k % 2 == 0 else 14) * rs
        if k % 4 == 2: rad *= 0.75
        pts.append((sx + rad * math.cos(ang), sy + rad * math.sin(ang)))
    art.poly(pts, rgba((255, 238, 190), 1))
    art.line([(sx, sy + 60 * rs), (sx, sy + 330)], rgba(GOLDB, 0.35), 2)
    # dunes
    def dune(y0, amp, ph, col, edge):
        pts = [(x, y0 + amp * math.sin(x / 210 + ph) + 0.5 * amp * math.sin(x / 90 + ph * 2)) for x in range(-20, 1110, 20)]
        art.poly(pts + [(1100, 1210), (-20, 1210)], col)
        art.line(pts, edge, 2)
        return pts
    dune(1010, 22, 0.4, (19, 33, 54, 255), rgba(GOLDB, 0.35))
    # house under star
    hx, hy = 820, 1005
    art.poly([(hx - 70, hy), (hx - 70, hy - 90), (hx + 70, hy - 90), (hx + 70, hy)], (10, 18, 30, 255), rgba(GOLDB, 0.7), 2)
    art.rrect((hx - 16, hy - 50, hx + 16, hy), 3, fill=rgba((255, 200, 120), 0.9))
    art.rrect((hx + 30, hy - 72, hx + 52, hy - 52), 2, fill=rgba((255, 200, 120), 0.9))
    paste(mid, glow(110, (255, 190, 110), 0.4), hx - 110, hy - 140)
    # magi walking
    wx = lerp(-80, 560, lt / 4.05)
    for k, (dx, cr, st) in enumerate(((0, 1, True), (-95, 2, False), (-185, 3, True))):
        x = wx + dx
        y = 1012 + 12 * math.sin(x / 210 + 0.4)
        figure(art, x, y, 0.95, (6, 12, 22, 255), rgba(GOLDB, 0.9), cr, st, step=t * 9 + k)
    dune(1080, 16, 2.0, (15, 27, 45, 255), rgba(GOLDB, 0.25))
    # timeline
    ba = sm(lt / 0.3)
    art.line([(130, 1250), (950, 1250)], rgba((200, 190, 170), 0.3 * ba), 4)
    xh = tl_x(t)
    if t > 13.55:
        art.line([(130, 1250), (xh, 1250)], rgba(GOLDB, 1), 7)
    for nx, nt in ((270, 15.14), (810, 16.24)):
        on = sm((t - nt) / 0.25)
        art.ellipse((nx - 16, 1234, nx + 16, 1266), fill=rgba(GOLDB if on else (60, 70, 85), max(ba, on)), outline=rgba(GOLDB, ba), w=3)
    # sheep icon above node 1
    a1 = sm((t - 15.1) / 0.3)
    if a1 > 0:
        c = rgba((240, 232, 214), a1)
        art.ellipse((240, 1160, 300, 1198), outline=c, w=3)
        art.ellipse((292, 1156, 316, 1178), outline=c, w=3)
        art.line([(252, 1196), (252, 1214)], c, 3); art.line([(288, 1196), (288, 1214)], c, 3)
        art.line([(225, 1214), (225, 1130), (232, 1120), (242, 1126)], c, 3)
    a2 = sm((t - 16.2) / 0.3)
    if a2 > 0:
        c = rgba(GOLDB, a2)
        q = []
        for k in range(8):
            ang = math.pi / 4 * k - math.pi / 2; rad = 26 if k % 2 == 0 else 7
            q.append((810 + rad * math.cos(ang), 1190 + rad * math.sin(ang)))
        art.poly(q, c)
    paste(mid, art.get(), 0, 0)
    if t > 13.55 and t < 17.4:
        paste(mid, glow(60, GOLDB, 0.9), xh - 60, 1250 - 60)
    if a1 > 0:
        paste(mid, glow(90, GOLDB, 0.5 * a1), 270 - 90, 1250 - 90)
        text_l(mid, 'Noche del nacimiento:', 'Montserrat-Medium', 38, (240, 236, 226), 120, 1320 + 12 * (1 - a1), a1)
        text_l(mid, 'pastores', 'Cinzel-Bold', 70, GOLDB, 118, 1392 + 12 * (1 - a1), a1, glow=GOLDB + (110,), track=2)
    if a2 > 0:
        paste(mid, glow(90, GOLDB, 0.5 * a2), 810 - 90, 1250 - 90)
        txt1 = 'Meses después:'; txt2 = 'magos en la casa'
        w1 = tw_of(txt1, 'Montserrat-Medium', 38); w2 = tw_of(txt2, 'Cinzel-Bold', 56, 2)
        text_l(mid, txt1, 'Montserrat-Medium', 38, (240, 236, 226), 960 - w1, 1490 + 12 * (1 - a2), a2)
        text_l(mid, txt2, 'Cinzel-Bold', 56, GOLDB, 960 - w2, 1556 + 12 * (1 - a2), a2, glow=GOLDB + (110,), track=2)
    return mid

def question(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    art = Art()
    # faint magnifier outline
    R = 330; cx, cy = 540, 960
    a0 = sm(lt / 0.3) * 0.35
    rot = lt * 40
    art.arc((cx - R, cy - R, cx + R, cy + R), rot, rot + 300 * eo(lt / 0.8), rgba(GOLD, a0), 4)
    art.line([(cx + R * 0.72, cy + R * 0.72), (cx + R * 1.15, cy + R * 1.15)], rgba(GOLD, a0), 14, eo(lt / 0.8))
    paste(mid, art.get(), 0, 0)
    words = [('¿Lo', 17.68, 0), ('habías', 17.78, 0), ('notado?', 18.02, 1)]
    f = 'Cormorant-Bold'
    w1 = tw_of('¿Lo habías', f, 150)
    x = 540 - w1 / 2
    for w, st, ln in words:
        a = (t - st) / 0.25
        if ln == 0:
            if a > 0: text_l(mid, w, f, 150, NAVY, x, 880, sm(a), scale=lerp(1.3, 1, eob(a)))
            x += tw_of(w + ' ', f, 150)
        else:
            if a > 0:
                paste(mid, glow(300, GOLDB, 0.4 * sm(a)), 540 - 300, 1060 - 300)
                text_c(mid, w, f, 170, GOLD, 540, 1060, sm(a), scale=lerp(1.4, 1, eob(a)), glow=GOLDB + (200,))
    return mid

def book(art, cx, cy, s, col, a=1.0, right_a=1.0, bm=True):
    c = rgba(col, a); cr = rgba(col, a * right_a)
    w, h = 150 * s, 100 * s
    # left page
    art.line([(cx, cy - h * 0.82), (cx - w * 0.5, cy - h), (cx - w, cy - h * 0.92), (cx - w, cy + h * 0.55)], c, 4 * s)
    art.line([(cx - w, cy + h * 0.55), (cx - w * 0.5, cy + h * 0.45), (cx, cy + h * 0.72)], c, 4 * s)
    art.line([(cx, cy - h * 0.82), (cx, cy + h * 0.72)], c, 4 * s)
    art.line([(cx, cy - h * 0.82), (cx + w * 0.5, cy - h), (cx + w, cy - h * 0.92), (cx + w, cy + h * 0.55)], cr, 4 * s)
    art.line([(cx + w, cy + h * 0.55), (cx + w * 0.5, cy + h * 0.45), (cx, cy + h * 0.72)], cr, 4 * s)
    if bm:
        bx = cx + w * 0.28
        art.line([(bx, cy - h * 0.98), (bx, cy - h * 0.25), (bx + 14 * s, cy - h * 0.38), (bx + 28 * s, cy - h * 0.25), (bx + 28 * s, cy - h * 0.94)], cr, 4 * s)

def follow(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    art = Art()
    ba = sm((lt - 0.1) / 0.5)
    book(art, 540, 1380, 1.6, GOLDB, ba)
    paste(mid, glow(320, GOLDB, 0.3 * ba), 540 - 320, 1380 - 320)
    paste(mid, art.get(), 0, 0)
    a = (t - 18.94) / 0.3; b = (t - 19.38) / 0.25
    w1 = tw_of('Sígueme en', 'Cormorant-Bold', 92)
    if a > 0: text_l(mid, 'Sígueme', 'Cormorant-Bold', 92, (245, 240, 230), 540 - w1 / 2, 700, sm(a), scale=lerp(1.2, 1, eob(a)))
    if b > 0: text_l(mid, 'en', 'Cormorant-Bold', 92, (245, 240, 230), 540 - w1 / 2 + tw_of('Sígueme ', 'Cormorant-Bold', 92), 700, sm(b))
    c = (t - 19.56) / 0.3
    if c > 0: text_c(mid, 'Versículo', 'Cormorant-Bold', 150, (250, 246, 238), 540, 880, sm(c), scale=lerp(1.25, 1, eob(c)), shadow=True)
    d_ = (t - 20.0) / 0.3
    if d_ > 0:
        text_c(mid, 'Y CONTEXTO', 'Cinzel-Bold', 58, GOLDB, 540, 1030, sm(d_), track=14, glow=GOLDB + (120,))
        dd = ImageDraw.Draw(mid); L = 110 * eo(d_)
        dd.line((540 - 250 - L, 1030, 540 - 250, 1030), fill=GOLDB, width=3)
        dd.line((540 + 250, 1030, 540 + 250 + L, 1030), fill=GOLDB, width=3)
    return mid

HALF = [('Porque', 20.86, 0), ('un', 21.08, 0), ('versículo', 21.26, 0), ('sin', 21.66, 1), ('contexto...', 21.9, 1),
        ('es', 22.46, 2), ('solo', 22.98, 2), ('media', 23.24, 3), ('historia.', 23.48, 3)]
def half(t, lt):
    mid = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lines = {0: [], 1: [], 2: [], 3: []}
    for w, st, ln in HALF: lines[ln].append((w, st))
    spec = {0: ('Cormorant-Bold', 96, NAVY, 600), 1: ('Cormorant-Bold', 96, NAVY, 715), 2: ('Cormorant-Bold', 96, NAVY, 860),
            3: ('Cormorant-Bold', 128, GOLD, 990)}
    for ln, ws in lines.items():
        fn, sz, col, y = spec[ln]
        full = ' '.join(w for w, _ in ws)
        x = 540 - tw_of(full, fn, sz) / 2
        for w, st in ws:
            a = (t - st) / 0.25
            if a > 0:
                if ln == 3 and w == 'media':
                    paste(mid, glow(420, GOLDB, 0.35 * sm(a)), 540 - 420, y - 420)
                text_l(mid, w, fn, sz, col, x, y + 12 * (1 - eo(a)), sm(a), scale=lerp(1.3, 1, eob(a)) if ln == 3 else 1,
                       glow=(GOLDB + (150,)) if ln == 3 else None)
            x += tw_of(w + ' ', fn, sz)
    # book whose right page fades (half story)
    art = Art()
    ba = sm((lt - 0.2) / 0.5)
    ra = 1 - 0.8 * sm((t - 23.3) / 0.6)
    book(art, 540, 1340, 1.4, GOLD, ba, ra)
    paste(mid, art.get(), 0, 0)
    return mid

RENDER = {'hook': hook, 'verse': verse, 'contrast': contrast, 'timeline': timeline, 'question': question, 'follow': follow, 'half': half}

# ---------------- camera & composition ----------------
def cam(t, i):
    st, en = SCENES[i][1], scene_end(i)
    p = (t - st) / max(0.1, en - st)
    z = 1.0 + 0.055 * sm(p) + 0.008 * math.sin(t * 1.3)
    if t >= FREEZE[0]: z += 0.06 * math.exp(-(t - FREEZE[0]) * 6) if t < FREEZE[0] + 1.2 else 0
    dx = 16 * math.sin(t * 0.71 + i) + 10 * math.sin(t * 1.9)
    dy = 12 * math.sin(t * 0.53 + 1 + i)
    return z, dx, dy

def xform(img, z, dx, dy, resample=Image.BICUBIC):
    cx, cy = W / 2, H / 2
    a = 1 / z
    return img.transform((W, H), Image.AFFINE, (a, 0, cx - (cx + dx) * a, 0, a, cy - (cy + dy) * a), resample)

def compose_scene(i, t, real_t):
    name, st, mode = SCENES[i]
    z, dx, dy = cam(t, i)
    bg = xform(BGI[mode], 1.07 + (z - 1) * 0.4, dx * 0.4, dy * 0.4)
    base = np.asarray(bg, np.float32)
    # rays
    ra = xform(RAYS_I, 1.0 + 0.03 * math.sin(t * 0.4), dx * 0.6 + 40 * math.sin(t * 0.25), dy * 0.6)
    ray = np.asarray(ra, np.float32)[..., None] / 255
    inten = (0.30 if mode == 'dark' else 0.16) * (0.8 + 0.2 * math.sin(t * 0.9))
    gc = np.array(GOLDB, np.float32)
    if mode == 'dark':
        base = base + ray * inten * gc
    else:
        base = base * (1 - ray * inten * 0.35) + ray * inten * 0.35 * np.array([255, 236, 190], np.float32)
    mid = RENDER[name](t, t - st)
    mid = xform(mid, z, dx, dy)
    ma = np.asarray(mid, np.float32)
    al = ma[..., 3:] / 255
    base = base * (1 - al) + ma[..., :3] * al
    # dust (front layer)
    fx, fy = dx * 1.7, dy * 1.7
    tt = t
    px = (P_x + P_vx * tt + 14 * np.sin(tt * 0.5 + P_ph) + fx) % W
    py = (P_y + P_vy * tt + fy) % H
    dcol = gc if mode == 'dark' else np.array(GOLD, np.float32)
    add = np.zeros((H, W), np.float32)
    for k in range(PN):
        s = P_s[k]; ker = DOT[s]; r = ker.shape[0] // 2
        x, y = int(px[k]), int(py[k])
        if x - r < 0 or y - r < 0 or x + r + 1 > W or y + r + 1 > H: continue
        fl = 0.55 + 0.45 * math.sin(tt * 2 + P_ph[k])
        add[y - r:y + r + 1, x - r:x + r + 1] += ker * fl
    dust_a = (0.75 if mode == 'dark' else 0.45)
    base = base * (1 - np.clip(add, 0, 1)[..., None] * dust_a) + np.clip(add, 0, 1)[..., None] * dust_a * dcol
    base = base * VIG[mode]
    return base

def page_mix(A, B, p, newmode):
    # page turn: B revealed from right to left with curl band
    p = eo(p)
    xb = (W + 260) - p * (W + 620) + 0.22 * (yy - H / 2)
    inB = (xx > xb)[..., None]
    out = np.where(inB, B, A)
    # shadow on B near the edge
    d = (xx - xb)
    sh = np.clip(1 - d / 140, 0, 1) * (d > 0)
    out = out * (1 - 0.45 * sh[..., None])
    # page back band (curl) over A, left of edge
    band = (d <= 0) & (d > -110)
    bshade = np.clip(-d / 110, 0, 1)
    pc = np.array([238, 230, 210], np.float32) * (0.82 + 0.18 * bshade)[..., None]
    out = np.where(band[..., None], pc, out)
    edge = np.exp(-(d / 3) ** 2)[..., None]
    out = out * (1 - 0.3 * edge)
    return out

# ---------------- HUD ----------------
def corners(img, name, mode, a):
    if a <= 0: return
    col = (166, 150, 118) if mode == 'dark' else (150, 136, 108)
    txts = CORNERS[name]
    fn, sz, tr = 'Cinzel-Regular', 23, 3
    for ci, txt in enumerate(txts):
        lines = txt.split('|')
        for li, ln in enumerate(lines):
            y = (78 + li * 32) if ci < 2 else (H - 150 + li * 32)
            w = tw_of(ln, fn, sz, tr)
            x = 56 if ci % 2 == 0 else W - 56 - w
            text_l(img, ln, fn, sz, col, x, y, a * 0.95, track=tr)
    d = ImageDraw.Draw(img)
    c = col + (int(150 * a),)
    for (x, y, sx, sy) in ((36, 50, 1, 1), (W - 36, 50, -1, 1), (36, H - 70, 1, -1), (W - 36, H - 70, -1, -1)):
        d.line((x, y, x + 34 * sx, y), fill=c, width=2); d.line((x, y, x, y + 34 * sy), fill=c, width=2)

def subtitles(img, t):
    for words, end in SUBS:
        if words[0][1] - 0.02 <= t < end:
            fn, sz = 'Montserrat-Black', 66
            lines, sp = layout_words([w for w, _ in words], fn, sz, 940)
            i = 0
            for li, line in enumerate(lines):
                lw = sum(ww for _, ww in line) + sp * (len(line) - 1)
                x = 540 - lw / 2
                for w, ww in line:
                    st = words[i][1]; i += 1
                    a = (t - st + 0.03) / 0.12
                    if a > 0:
                        col = GOLDB if is_key(w) else WHITE
                        text_l(img, w, fn, sz, col, x, 290 + li * 84, sm(a), scale=lerp(1.18, 1, eo(a)), shadow=True)
                    x += ww + sp
            out = clamp((end - t) / 0.1)
            return

def footer(img, t, mode):
    a = sm((t - 3.0) / 0.3) * (1 - sm((t - 23.92) / 0.3))
    if a <= 0: return
    col = (240, 234, 220) if mode == 'dark' else NAVY
    text_c(img, 'Video completo en mi perfil', 'Montserrat-Medium', 32, col, 540, H - 112, a * 0.85, track=1)
    d = ImageDraw.Draw(img)
    w = tw_of('Video completo en mi perfil', 'Montserrat-Medium', 32, 1)
    c = (GOLDB if mode == 'dark' else GOLD) + (int(200 * a),)
    d.line((540 - w / 2, H - 84, 540 + w / 2, H - 84), fill=c, width=2)

def frame(fi):
    real_t = fi / FPS
    t = vtime(real_t)
    i = scene_at(t)
    img = compose_scene(i, t, real_t)
    mode = SCENES[i][2]
    if i in TRANS:
        kind, d = TRANS[i]
        st = SCENES[i][1]
        if st <= t < st + d:
            A = compose_scene(i - 1, t, real_t)
            p = (t - st) / d
            if kind == 'page':
                img = page_mix(A, img, p, mode)
            else:
                img = A * (1 - sm(p)) + img * sm(p)
                if kind == 'flash':
                    img = img + (1 - abs(p * 2 - 1)) * 70
    # freeze flash
    if FREEZE[0] <= real_t < FREEZE[0] + 0.25:
        img = img + (1 - (real_t - FREEZE[0]) / 0.25) * np.array([60, 45, 20], np.float32)
    hud = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGBA')
    name = SCENES[i][0]
    ca = sm((t - SCENES[i][1]) / 0.3)
    corners(hud, name, mode, ca)
    subtitles(hud, t)
    footer(hud, real_t, mode)
    out = np.asarray(hud.convert('RGB'), np.float32)
    out += GRAIN[fi % 6][..., None]
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    import multiprocessing as mp
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        for tt in [float(x) for x in sys.argv[2:]]:
            Image.fromarray(frame(int(round(tt * FPS)))).save(S + f'work/test_{tt:05.2f}.png')
        sys.exit()
    out = S + 'work/main.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    with mp.Pool(4) as pool:
        for k, fr in enumerate(pool.imap(frame, range(NF), chunksize=2)):
            p.stdin.write(fr.tobytes())
            if k % 48 == 0: print('frame', k, flush=True)
    p.stdin.close(); p.wait()
    print('done', NF)
