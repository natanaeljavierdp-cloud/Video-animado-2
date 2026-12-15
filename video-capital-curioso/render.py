import json, math, sys, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = '/tmp/claude-0/s/091492115504/scratchpad'
W, H, FPS = 1080, 1920, 30
END = 59.6
NAVY = (11, 31, 58); RED = (214, 40, 40); WHITE = (255, 255, 255); GB = (159, 179, 200)
BLUE = (30, 90, 170)

# ---------------------------------------------------------------- fonts
FD = S + '/fonts/'
_fc = {}
def font(kind, size):
    k = (kind, size)
    if k in _fc: return _fc[k]
    if kind == 'anton': f = ImageFont.truetype(FD + 'Anton-Regular.ttf', size)
    elif kind == 'emoji': f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    else:
        f = ImageFont.truetype(FD + 'Montserrat[wght].ttf', size)
        f.set_variation_by_axes([{'xb': 850, 'b': 700, 'sb': 600, 'm': 500}[kind]])
    _fc[k] = f; return f

# ---------------------------------------------------------------- easing
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def prog(t, t0, d): return clamp((t - t0) / d)
def eio(x): x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x + 2)**3 / 2
def eout(x): x = clamp(x); return 1 - (1 - x)**3
def eback(x, s=2.2):
    x = clamp(x); c3 = s + 1; return 1 + c3*(x - 1)**3 + s*(x - 1)**2
def eelastic(x):
    x = clamp(x)
    if x in (0, 1): return x
    return 2**(-10*x) * math.sin((x*10 - .75) * 2*math.pi/3) + 1
def lerp(a, b, x): return a + (b - a) * x

# ---------------------------------------------------------------- timeline
T = dict(hook=0.85, f1=4.36, s2=5.6, s3=9.55, delcy=11.0, maduro=14.24, decree=16.85, ind=17.75,
         s4=19.75, c0=19.94, c1=20.9, f2=22.56, s5=27.5, rodeo=28.3, fifty=29.86, romero=32.54, c182=33.66,
         s6=35.5, ramdin=36.84, clap=37.82, quote=38.55, urna=39.5, s7=41.0, lista=43.98, qsale=47.7, qqueda=48.62,
         s8=49.6, left=51.3, right=52.6, cta=55.3)
FREEZES = [(T['f1'], .5), (T['f2'], .5)]
def anim_time(t):
    for fs, fd in FREEZES:
        if fs <= t < fs + fd: return fs
    return t
def in_freeze(t):
    for fs, fd in FREEZES:
        if fs <= t < fs + fd: return (t - fs) / fd
    return None

# camera keys: t, lon, lat, R
CAM = [(0.0, -20, 18, 330), (0.25, -24, 17, 350), (1.75, -66.2, 7.3, 4300), (5.6, -66.4, 7.5, 5000),
       (6.7, -40, 22, 760), (9.5, -37, 23.5, 820), (10.6, -66.3, 7.9, 5200), (19.6, -65.9, 7.6, 6100),
       (20.5, -66.4, 7.8, 3900), (27.4, -66.7, 8.1, 4400), (29.0, -66.55, 9.32, 22000), (35.4, -66.6, 9.4, 26000),
       (36.7, -67.5, 13.5, 2500), (40.9, -68.6, 14.6, 2800), (41.9, -66.5, 7.4, 5000), (49.5, -66.2, 7.2, 6000),
       (50.4, -66.5, 7.8, 3500), (END + .1, -66.7, 8.0, 4300)]
def camera(t):
    for i in range(len(CAM) - 1):
        a, b = CAM[i], CAM[i + 1]
        if a[0] <= t <= b[0]:
            x = (t - a[0]) / (b[0] - a[0])
            big = abs(math.log(b[3] / a[3])) > .5 or abs(a[1] - b[1]) > 3
            e = eio(x) if big else x
            return (lerp(a[1], b[1], e), lerp(a[2], b[2], e), math.exp(lerp(math.log(a[3]), math.log(b[3]), e)))
    l = CAM[-1]; return l[1], l[2], l[3]

# ---------------------------------------------------------------- map
TEX = {}
def tex():
    if not TEX:
        TEX['w'] = np.load(S + '/assets/world_rgb.npy'); TEX['wv'] = np.load(S + '/assets/world_ven.npy')
        TEX['r'] = np.load(S + '/assets/reg_rgb.npy'); TEX['rv'] = np.load(S + '/assets/reg_ven.npy')
        rh, rw = TEX['rv'].shape
        f = np.ones((rh, rw), np.float32)
        ramp = 250
        lin = np.clip(np.arange(rw) / ramp, 0, 1) * np.clip((rw - 1 - np.arange(rw)) / ramp, 0, 1)
        lin2 = np.clip(np.arange(rh) / ramp, 0, 1) * np.clip((rh - 1 - np.arange(rh)) / ramp, 0, 1)
        TEX['rf'] = (lin2[:, None] * lin[None, :]).astype(np.float32)
        rng = np.random.default_rng(3)
        st = np.zeros((H, W), np.float32)
        n = 1400
        xs, ys = rng.integers(0, W, n), rng.integers(0, H, n)
        st[ys, xs] = rng.random(n) ** 3
        st = np.maximum(st, cv2.GaussianBlur(st, (0, 0), 1.2) * 2)
        TEX['stars'] = st
    return TEX

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def render_map(lon0, lat0, R):
    tx = tex()
    xn = (XX - W / 2) / R; yn = (H / 2 - YY) / R
    rho2 = xn * xn + yn * yn
    inside = rho2 < 1
    cosc = np.sqrt(np.clip(1 - rho2, 0, 1))
    p0 = math.radians(lat0); l0 = math.radians(lon0)
    lat = np.degrees(np.arcsin(np.clip(cosc * math.sin(p0) + yn * math.cos(p0), -1, 1)))
    lon = lon0 + np.degrees(np.arctan2(xn, cosc * math.cos(p0) - yn * math.sin(p0)))
    lon = (lon + 180) % 360 - 180
    # world
    need_world = True
    ur = ((lon + 92) / 0.005).astype(np.float32); vr = ((30 - lat) / 0.005).astype(np.float32)
    rh, rw = tx['rv'].shape
    inreg = (ur >= 1) & (ur < rw - 2) & (vr >= 1) & (vr < rh - 2) & inside
    if R > 1000 and inreg.all():
        need_world = False
    img = None
    if need_world:
        uw = ((lon + 180) / 0.044).astype(np.float32); vw = ((90 - lat) / 0.044).astype(np.float32)
        img = cv2.remap(tx['w'], uw, vw, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
        vm = cv2.remap(tx['wv'], uw, vw, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
    if R > 600 and inreg.any():
        ri = cv2.remap(tx['r'], ur, vr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        rv = cv2.remap(tx['rv'], ur, vr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255
        if img is None:
            img, vm = ri, rv
        else:
            fa = cv2.remap(tx['rf'], ur, vr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            fa = (fa * inreg)
            if R < 1500: fa *= clamp((R - 600) / 900)
            img = img * (1 - fa[..., None]) + ri * fa[..., None]
            vm = vm * (1 - fa) + rv * fa
    # limb + space
    shade = 1.3 * (0.45 + 0.55 * np.sqrt(cosc))
    img *= shade[..., None]
    if not inside.all():
        img *= inside[..., None]
        rho = np.sqrt(rho2)
        atm = np.exp(-np.clip(rho - 1, 0, None) * R / 22.0) * (~inside) * 1.0
        inner = np.clip((rho - 0.9) / 0.1, 0, 1) ** 3 * inside
        glow = np.clip(atm + inner * 0.6, 0, 1)
        img += glow[..., None] * np.array([60, 130, 230], np.float32) * 0.85
        img += (tx['stars'] * (~inside))[..., None] * 230
        vm = vm * inside
    return img, vm

def project(lon, lat, cam, h=0.0):
    lon0, lat0, R = cam
    p0 = math.radians(lat0); p = math.radians(lat); dl = math.radians(lon - lon0)
    cosc = math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(dl)
    k = R * (1 + h)
    x = W / 2 + k * math.cos(p) * math.sin(dl)
    y = H / 2 - k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(dl))
    return x, y, cosc > -0.02

# ---------------------------------------------------------------- sprites
def pil2spr(im):
    a = np.asarray(im.convert('RGBA'), np.float32) / 255.
    return np.dstack([a[..., :3] * a[..., 3:4] * 255, a[..., 3]])

def blit(dst, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    h, w = spr.shape[:2]
    if scale != 1.0 or rot != 0.0:
        ang = math.radians(rot)
        nw = int(abs(w * math.cos(ang)) * scale + abs(h * math.sin(ang)) * scale) + 4
        nh = int(abs(w * math.sin(ang)) * scale + abs(h * math.cos(ang)) * scale) + 4
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        spr = cv2.warpAffine(spr, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        h, w = nh, nw
    x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0: return
    s = spr[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = s[..., 3:4] * alpha
    reg = dst[dy0:dy1, dx0:dx1]
    reg *= (1 - a); reg += s[..., :3] * alpha

_sc = {}
def cached(key, fn):
    if key not in _sc: _sc[key] = fn()
    return _sc[key]

def text_img(txt, f, fill=WHITE, stroke=0, sfill=(0, 0, 0), shadow=10, emb=False):
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bb = d0.textbbox((0, 0), txt, font=f, stroke_width=stroke, embedded_color=emb)
    pad = 30 + shadow
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - bb[0], pad - bb[1] + shadow // 2), txt, font=f, fill=(0, 0, 0, 200),
                                stroke_width=stroke, stroke_fill=(0, 0, 0, 200), embedded_color=emb)
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow / 1.6)))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), txt, font=f, fill=fill, stroke_width=stroke,
                            stroke_fill=sfill, embedded_color=emb)
    return im

def fit_font(kind, size, txt, maxw, stroke=0):
    while size > 20:
        f = font(kind, size)
        bb = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), txt, font=f, stroke_width=stroke)
        if bb[2] - bb[0] <= maxw: return f
        size -= 4
    return font(kind, size)

def tspr(txt, kind, size, fill=WHITE, maxw=900, stroke=0, sfill=(0, 0, 0), shadow=10):
    return cached(('t', txt, kind, size, fill, maxw, stroke, shadow),
                  lambda: pil2spr(text_img(txt, fit_font(kind, size, txt, maxw, stroke), fill, stroke, sfill, shadow)))

def emoji_spr(ch, size):
    def mk():
        im = text_img(ch, font('emoji', 109), shadow=0, emb=True)
        im = im.crop(im.getbbox())
        im = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
        return pil2spr(im)
    return cached(('e', ch, size), mk)

def aa_circle_mask(D, ss=4):
    m = Image.new('L', (D * ss, D * ss), 0)
    ImageDraw.Draw(m).ellipse((0, 0, D * ss - 1, D * ss - 1), fill=255)
    return m.resize((D, D), Image.LANCZOS)

def person_img(name, D, gray=False):
    src = Image.open(S + f'/in/fotos-venezuela/{name}.png').convert('RGBA')
    bg = Image.new('RGBA', src.size, NAVY + (255,)); src = Image.alpha_composite(bg, src).convert('RGB')
    # crop inset to avoid the source edge
    k = int(src.width * 0.015); src = src.crop((k, k, src.width - k, src.height - k))
    ph = src.resize((D, D), Image.LANCZOS)
    if gray:
        g = ph.convert('L'); ph = Image.merge('RGB', (g, g, g))
        ph = Image.blend(ph, Image.new('RGB', ph.size, (60, 60, 60)), .15)
    B = 6; pad = 40
    T_ = D + 2 * B + 2 * pad
    im = Image.new('RGBA', (T_, T_), (0, 0, 0, 0))
    sh = Image.new('RGBA', (T_, T_), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((pad, pad + 12, pad + D + 2 * B, pad + 12 + D + 2 * B), fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    ring = Image.new('RGBA', (D + 2 * B, D + 2 * B), RED + (255,))
    im.paste(ring, (pad, pad), aa_circle_mask(D + 2 * B))
    im.paste(ph, (pad + B, pad + B), aa_circle_mask(D))
    return im

def person(name, D, gray=False):
    return cached(('p', name, D, gray), lambda: pil2spr(person_img(name, D, gray)))

def rounded(w, h, r, fill):
    ss = 3
    im = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=fill)
    return im.resize((w, h), Image.LANCZOS)

def label_img(name, role, maxw=900):
    fn = fit_font('b', 46, name, maxw - 80); fr = fit_font('m', 32, role, maxw - 80)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    b1 = d0.textbbox((0, 0), name, font=fn); b2 = d0.textbbox((0, 0), role, font=fr)
    w = max(b1[2] - b1[0], b2[2] - b2[0]) + 76
    h = (b1[3] - b1[1]) + (b2[3] - b2[1]) + 64
    pad = 24
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 8, pad + w, pad + h + 8), 14, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
    box = rounded(w, h, 14, NAVY + (245,))
    im.alpha_composite(box, (pad, pad))
    d = ImageDraw.Draw(im)
    d.rectangle((pad, pad + 14, pad + 9, pad + h - 14), fill=RED)
    y = pad + 20
    d.text((pad + 38 - b1[0], y - b1[1]), name, font=fn, fill=WHITE)
    y += b1[3] - b1[1] + 16
    d.text((pad + 38 - b2[0], y - b2[1]), role, font=fr, fill=GB)
    return im

def label(name, role): return cached(('l', name, role), lambda: pil2spr(label_img(name, role)))

def pill_img(lines, fill=RED, fg=WHITE, kind='xb', size=34, padx=26, pady=14):
    fs = [font(kind, size) for _ in lines]
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bbs = [d0.textbbox((0, 0), l, font=f) for l, f in zip(lines, fs)]
    lh = [b[3] - b[1] for b in bbs]
    w = max(b[2] - b[0] for b in bbs) + padx * 2; h = sum(lh) + 10 * (len(lines) - 1) + pady * 2
    pad = 20
    im = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 6, pad + w, pad + h + 6), 12, fill=(0, 0, 0, 160))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8)))
    im.alpha_composite(rounded(w, h, 12, fill + (250,)), (pad, pad))
    d = ImageDraw.Draw(im); y = pad + pady
    for l, f, b in zip(lines, fs, bbs):
        d.text((pad + (w - (b[2] - b[0])) / 2 - b[0], y - b[1]), l, font=f, fill=fg); y += b[3] - b[1] + 10
    return im

def pill(lines, **kw): return cached(('pill', tuple(lines), tuple(sorted(kw.items()))), lambda: pil2spr(pill_img(lines, **kw)))

def stamp_img(txt, size, maxw):
    f = fit_font('anton', size, txt, maxw - 80)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    b = d0.textbbox((0, 0), txt, font=f)
    w, h = b[2] - b[0] + 80, b[3] - b[1] + 60
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 10 + w, 10 + h), 16, outline=RED + (255,), width=10)
    d.rounded_rectangle((24, 24, w - 4, h - 4), 10, outline=RED + (255,), width=4)
    d.text((10 + 40 - b[0], 10 + 30 - b[1]), txt, font=f, fill=RED + (255,))
    a = np.asarray(im, np.float32)
    rng = np.random.default_rng(len(txt))
    n = cv2.resize(rng.random((a.shape[0] // 6 + 1, a.shape[1] // 6 + 1)).astype(np.float32), (a.shape[1], a.shape[0]))
    n2 = rng.random(a.shape[:2]).astype(np.float32)
    a[..., 3] *= np.clip(0.55 + n * 0.6, 0, 1) * (n2 > 0.06)
    return Image.fromarray(a.astype(np.uint8))

def stamp(txt, size=150, maxw=860): return cached(('st', txt, size, maxw), lambda: pil2spr(stamp_img(txt, size, maxw)))

# ---------------------------------------------------------------- glow layer helpers
def add_glow(frame, layer, sigma=12, gain=1.0):
    small = cv2.resize(layer, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (0, 0), sigma / 4)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    frame += g * gain

# ---------------------------------------------------------------- subtitles
WORDS = json.load(open(S + '/words.json'))
FIX = {'Mmm,': 'Mmm…', 'aplaudió.': 'aplaudió…', 'verdad': 'verdad…'}
for w_ in WORDS:
    w_['d'] = FIX.get(w_['w'], w_['w'])
def build_groups():
    gs = []; cur = []
    for i, w_ in enumerate(WORDS):
        cur.append(w_)
        txt = ' '.join(x['d'] for x in cur)
        nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
        brk = w_['w'][-1] in '.,?!…:' or len(cur) >= 3 or len(txt) > 16 or (nxt and nxt['s'] - w_['e'] > 0.45)
        if nxt and len(txt + ' ' + nxt['d']) > 22: brk = True
        if brk or nxt is None:
            gs.append(cur); cur = []
    out = []
    for i, g in enumerate(gs):
        s = g[0]['s'] - 0.05
        e = gs[i + 1][0]['s'] - 0.05 if i + 1 < len(gs) else g[-1]['e'] + 0.6
        e = min(e, g[-1]['e'] + 0.7)
        out.append((s, e, g))
    return out
GROUPS = build_groups()

def clean(w):
    w = w.upper()
    return w.rstrip('.,:') if not w.endswith('…') else w

def sub_sprite(gi, active):
    def mk():
        g = GROUPS[gi][2]
        words = [clean(x['d']) for x in g]
        size = 74
        while True:
            f = font('xb', size)
            d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
            sp = d0.textlength(' ', font=f)
            ws = [d0.textlength(w, font=f) for w in words]
            tot = sum(ws) + sp * (len(words) - 1)
            if tot <= 900 or size < 40: break
            size -= 4
        asc, desc = f.getmetrics()
        pad = 30
        im = Image.new('RGBA', (int(tot) + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        d = ImageDraw.Draw(im)
        x = pad
        for i, w in enumerate(words):
            ds.text((x, pad + 6), w, font=f, fill=(0, 0, 0, 220), stroke_width=7, stroke_fill=(0, 0, 0, 220))
            x += ws[i] + sp
        im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), im)
        d = ImageDraw.Draw(im); x = pad
        for i, w in enumerate(words):
            col = RED if i == active else WHITE
            d.text((x, pad), w, font=f, fill=col, stroke_width=6, stroke_fill=(8, 16, 30))
            x += ws[i] + sp
        return pil2spr(im)
    return cached(('sub', gi, active), mk)

def draw_subs(frame, t):
    for gi, (s, e, g) in enumerate(GROUPS):
        if s <= t < e:
            act = 0
            for i, w_ in enumerate(g):
                if t >= w_['s'] - 0.04: act = i
            a = clamp((t - s) / 0.08) * clamp((e - t) / 0.08)
            sc = 0.92 + 0.08 * eout(prog(t, s, 0.12))
            blit(frame, sub_sprite(gi, act), W / 2, 300, sc, a)
            return

# ---------------------------------------------------------------- scene elements
def pop_scale(t, t0, d=0.45):
    if t < t0: return 0
    return max(0, eback(prog(t, t0, d), 2.4))

def scene_alpha(t, s, e, fi=0.2, fo=0.25):
    return clamp((t - s) / fi) * clamp((e - t) / fo)

def wob(t, k=1.0, ph=0.0):
    return math.sin(t * 1.3 * k + ph) * 6, math.cos(t * 1.1 * k + ph * 1.7) * 5

def decree_spr(pr):
    q = int(pr * 16)
    def mk():
        w, h = 560, 680
        im = Image.new('RGBA', (w + 60, h + 60), (0, 0, 0, 0))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((30, 42, 30 + w, 42 + h), fill=(0, 0, 0, 170))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
        paper = np.full((h, w, 3), (238, 233, 222), np.float32)
        rng = np.random.default_rng(5)
        paper += cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.5)[..., None] * 6
        pim = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).convert('RGBA')
        d = ImageDraw.Draw(pim)
        d.rectangle((18, 18, w - 19, h - 19), outline=(150, 140, 120), width=2)
        f1 = font('b', 22); f2 = font('anton', 74); f3 = font('sb', 24)
        t1 = 'REPÚBLICA BOLIVARIANA DE VENEZUELA'
        d.text(((w - d.textlength(t1, font=f1)) / 2, 44), t1, font=f1, fill=(40, 50, 70))
        d.line((60, 84, w - 60, 84), fill=NAVY, width=3)
        t2 = 'DECRETO'
        d.text(((w - d.textlength(t2, font=f2)) / 2, 96), t2, font=f2, fill=NAVY)
        t3 = 'Ley de amnistía e indulto'
        d.text(((w - d.textlength(t3, font=f3)) / 2, 200), t3, font=f3, fill=(70, 80, 100))
        n = 14
        for i in range(n):
            if i / n > pr: break
            y = 260 + i * 26
            ww = (w - 120) * (0.6 + 0.4 * ((i * 37) % 10) / 10) if i % 5 != 4 else (w - 120) * 0.45
            d.rounded_rectangle((60, y, 60 + ww, y + 10), 4, fill=(160, 160, 165))
        d.line((w - 250, h - 70, w - 70, h - 70), fill=(60, 60, 70), width=2)
        im.alpha_composite(pim, (30, 30))
        return pil2spr(im)
    return cached(('dec', q), mk)

def list_spr(pr):
    q = int(pr * 18)
    def mk():
        w, h = 600, 760
        im = Image.new('RGBA', (w + 60, h + 60), (0, 0, 0, 0))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((30, 44, 30 + w, 44 + h), fill=(0, 0, 0, 180))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
        rng = np.random.default_rng(9)
        paper = np.full((h, w, 3), (236, 232, 220), np.float32)
        paper += cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.5)[..., None] * 6
        pim = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).convert('RGBA')
        d = ImageDraw.Draw(pim)
        fT = font('anton', 64); fn = font('b', 30); fx = font('m', 30)
        t = 'LISTA DE LIBERADOS'
        d.text(((w - d.textlength(t, font=fT)) / 2, 30), t, font=fT, fill=NAVY)
        d.line((50, 120, w - 50, 120), fill=RED, width=4)
        rows = 12
        for i in range(rows):
            y = 150 + i * 49
            d.text((50, y), f'{i + 1:02d}.', font=fn, fill=(60, 60, 70))
            d.text((120, y), 'XXXXXXXX XXXXXXX', font=fx, fill=(150, 150, 150))
            p = clamp(pr * rows * 1.0 - i)
            if p > 0:
                ww = (w - 170) * (0.7 + 0.3 * ((i * 53) % 7) / 7) * eout(p)
                d.rectangle((110, y - 2, 110 + ww, y + 36), fill=(12, 12, 14))
            d.line((50, y + 44, w - 50, y + 44), fill=(205, 200, 190), width=1)
        im.alpha_composite(pim, (30, 30))
        return pil2spr(im)
    return cached(('list', q), mk)

def bar_spr(w, h, col):
    w = max(2, int(w))
    return cached(('bar', w, h, col), lambda: pil2spr(rounded(w, h, min(12, w // 2), col + (255,))))

def ring_layer(layer, x, y, r, col, a, th=4):
    cv2.circle(layer, (int(x * 4), int(y * 4)), int(r * 4), tuple(float(c * a) for c in col), int(th * 4),
               cv2.LINE_AA, 2)

# diaspora
CCS = (-66.9, 10.5)
DEST = [('ESTADOS UNIDOS', (-80.2, 25.8), 6.0), ('ESPAÑA', (-3.7, 40.4), 6.45),
        ('COLOMBIA', (-74.1, 4.7), 6.9), ('REP. DOMINICANA', (-69.9, 18.5), 7.35)]

def gc_points(a, b, n=60):
    def v(lo, la):
        lo, la = math.radians(lo), math.radians(la)
        return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    va, vb = v(*a), v(*b)
    om = math.acos(clamp(float(va @ vb), -1, 1))
    pts = []
    for i in range(n + 1):
        s = i / n
        p = (math.sin((1 - s) * om) * va + math.sin(s * om) * vb) / math.sin(om)
        pts.append((math.degrees(math.atan2(p[1], p[0])), math.degrees(math.asin(p[2] / np.linalg.norm(p))), s))
    return pts, om

# ---------------------------------------------------------------- frame
def frame(t):
    te = anim_time(t)
    cam = camera(te)
    img, vm = render_map(*cam)
    # venezuela highlight
    va = 0.0
    if te >= 1.0: va = 0.9 * eout(prog(te, 1.1, 0.7))
    if T['s2'] + .3 <= te < T['s3']: va = 0.9 * (1 - eout(prog(te, T['s2'] + .2, .5))) + 0.55 * eout(prog(te, T['s2'] + .6, .6))
    if te >= T['s3']: va = 0.32
    if T['s5'] <= te < T['s6']: va = lerp(0.32, 0.1, eio(prog(te, T['s5'], 1.2)))
    if te >= T['s6']: va = lerp(0.1, 0.32, eio(prog(te, T['s6'], 1.0)))
    pulse = 0.5 + 0.5 * math.sin(te * 4)
    if va > 0:
        fill = vm * va * (0.38 + 0.08 * pulse)
        img = img * (1 - fill[..., None]) + np.array(RED, np.float32) * fill[..., None]
        k = max(1, int(3 * min(1.5, cam[2] / 4000)))
        er = cv2.erode(vm, np.ones((3, 3), np.uint8), iterations=k)
        edge = np.clip(vm - er, 0, 1) * va
        gl = edge[..., None] * np.array([255, 70, 60], np.float32)
        img = img * (1 - edge[..., None] * 0.9) + gl * 0.9
        add_glow(img, gl, 14, 0.9 + 0.4 * pulse)
    # dimming for data scenes
    dim = 0.0
    dim = max(dim, 0.35 * scene_alpha(te, T['s3'], T['s4'] + .3, .6, .3))
    dim = max(dim, 0.62 * scene_alpha(te, T['s4'], T['s5'], .4, .5))
    dim = max(dim, 0.25 * scene_alpha(te, T['s5'], T['s6'], .4, .4))
    dim = max(dim, 0.35 * scene_alpha(te, T['s6'], T['s7'], .4, .4))
    dim = max(dim, 0.55 * scene_alpha(te, T['s7'], T['s8'], .4, .4))
    dim = max(dim, 0.45 * clamp((te - T['s8']) / .4))
    if dim > 0:
        img = img * (1 - dim) + np.array(NAVY, np.float32) * dim * 0.6
    fx = np.zeros((H, W, 3), np.float32)
    # ======================= SCENE 1
    if te < T['s2'] + .3:
        a = scene_alpha(te, T['hook'], T['s2'] + .1, .05, .25)
        if a > 0:
            p = prog(te, T['hook'], .35)
            sc = lerp(1.7, 1.0, eout(p)); dx, dy = wob(te)
            blit(img, tspr('¿TODOS', 'anton', 190, maxw=900, shadow=16), W / 2 + dx, 560 + dy, sc, a * clamp(p * 3))
            blit(img, tspr('LIBRES?', 'anton', 190, fill=WHITE, maxw=900, shadow=16), W / 2 + dx, 760 + dy, sc,
                 a * clamp(p * 3))
    # ======================= SCENE 2 diaspora
    if T['s2'] <= te < T['s3'] + .2:
        a = scene_alpha(te, T['s2'] + .2, T['s3'] + .1, .3, .3)
        ox, oy, ov = project(*CCS, cam)
        lay = np.zeros((H * 4 // 4, W, 3), np.float32)
        for name, dst, t0 in DEST:
            pts, om = gc_points(CCS, dst)
            p = eio(prog(te, t0, .7))
            if p <= 0: continue
            hmax = 0.10 * om
            poly = []
            for lo, la, s in pts:
                if s > p: break
                x, y, vis = project(lo, la, cam, hmax * math.sin(math.pi * s))
                poly.append((x, y))
            if len(poly) > 1:
                arr = np.array(poly, np.float32)
                cv2.polylines(img, [np.int32(arr * 16)], False, tuple(float(c * a) for c in (255, 255, 255)), 3,
                              cv2.LINE_AA, 4)
                cv2.polylines(lay, [np.int32(arr * 16)], False, (255 * a, 60 * a, 60 * a), 8, cv2.LINE_AA, 4)
                hx, hy = poly[-1]
                cv2.circle(lay, (int(hx * 16), int(hy * 16)), 14 * 16, (255 * a, 200 * a, 200 * a), -1, cv2.LINE_AA, 4)
            if p >= 1:
                x, y, _ = project(*dst, cam)
                q = prog(te, t0 + .7, .4)
                pu = 0.5 + 0.5 * math.sin(te * 6 + t0)
                cv2.circle(img, (int(x * 16), int(y * 16)), int((9 + 3 * pu) * 16), (255, 255, 255), -1, cv2.LINE_AA, 4)
                cv2.circle(lay, (int(x * 16), int(y * 16)), int((22 + 10 * pu) * 16), (255 * a, 80 * a, 70 * a), -1,
                           cv2.LINE_AA, 4)
                rr = 14 + 60 * ((te * 0.9 + t0) % 1)
                cv2.circle(img, (int(x * 16), int(y * 16)), int(rr * 16),
                           tuple(float(c * a * (1 - ((te * 0.9 + t0) % 1))) for c in (255, 120, 110)), 3, cv2.LINE_AA, 4)
                lx = clamp(x, 170, 880); ly = y - 62
                if name == 'COLOMBIA': lx, ly = clamp(x - 40, 150, 880), y + 62
                blit(img, pill([name], fill=NAVY, size=30), lx, ly, eback(q), a)
        cv2.circle(img, (int(ox * 16), int(oy * 16)), 12 * 16, (255, 255, 255), -1, cv2.LINE_AA, 4)
        cv2.circle(lay, (int(ox * 16), int(oy * 16)), 34 * 16, (255 * a, 50 * a, 50 * a), -1, cv2.LINE_AA, 4)
        add_glow(img, lay, 16, 1.4)
        blit(img, pill(['VENEZUELA'], fill=RED, size=34), ox + 150, oy + 20, eback(prog(te, T['s2'] + .4, .4)), a)
    # ======================= SCENE 3 Delcy / Maduro / decree
    if T['s3'] <= te < T['s4'] + .3:
        a = scene_alpha(te, T['s3'], T['s4'] + .05, .2, .3)
        dp = eio(prog(te, T['decree'], .6))
        # delcy
        ps = pop_scale(te, T['delcy'])
        dx, dy = wob(te, 1, 0.3)
        dxp, dyp = lerp(610, 720, dp), lerp(790, 520, dp)
        dsc = lerp(1.0, 0.5, dp)
        blit(img, person('delcy', 400), dxp + dx, dyp + dy, ps * dsc, a)
        la = clamp((te - T['delcy'] - .3) / .3) * (1 - clamp(dp * 2.5))
        blit(img, label('Delcy Rodríguez', 'Presidenta encargada de Venezuela'), W / 2, 1105 + (1 - eout(la)) * 40, 1, a * la)
        # maduro
        if te >= T['maduro']:
            mp = pop_scale(te, T['maduro'])
            g = eio(prog(te, T['maduro'] + .45, .6))
            mx, my = lerp(215, 340, dp), lerp(630, 520, dp)
            msc = lerp(1.0, 0.85, dp) * mp
            dx2, dy2 = wob(te, 1.2, 2)
            blit(img, person('maduro', 200), mx + dx2, my + dy2, msc, a * (1 - g))
            blit(img, person('maduro', 200, True), mx + dx2, my + dy2, msc, a * g)
            ta = clamp((te - T['maduro'] - .35) / .3)
            blit(img, pill(['CAPTURADO POR EE. UU.', 'ENERO 2026'], fill=RED, size=26, padx=18, pady=12),
                 mx + dx2, my + dy2 + 105 * lerp(1, .85, dp) + 45, lerp(.8, 1, eout(ta)) * lerp(1, .8, dp), a * ta)
        # decree
        if te >= T['decree']:
            pr = prog(te, T['decree'] + .2, 1.6)
            y = lerp(1500, 1060, eout(prog(te, T['decree'], .5)))
            rot = lerp(8, -2, eout(prog(te, T['decree'], .6))) + math.sin(te * 1.5) * 0.6
            blit(img, decree_spr(pr), W / 2, y, 1.0, a, rot)
            if te >= T['ind']:
                sp = prog(te, T['ind'], .18)
                blit(img, stamp('INDULTO', 130, 480), W / 2 + 20, y + 150, lerp(2.4, 1.0, eout(sp)), a * clamp(sp * 2), -14)
    # ======================= SCENE 4 counter
    if T['s4'] <= te < T['s5'] + .2:
        a = scene_alpha(te, T['s4'], T['s5'], .2, .35)
        cp = eout(prog(te, T['c0'], T['c1'] - T['c0']))
        val = int(round(1000 * cp))
        txt = ('+' if cp >= 1 else '') + (f'{val:,}'.replace(',', '.'))
        sp = eio(prog(te, T['f2'] + .5, .5))  # split progress
        ny = lerp(800, 520, sp); ns = lerp(1.0, 0.5, sp)
        dx, dy = wob(te, 1.4)
        punch = 1 + 0.06 * math.exp(-max(0, te - T['c1']) * 6) * (te >= T['c1'])
        blit(img, tspr(txt, 'anton', 330, maxw=900, shadow=18), W / 2 + dx, ny + dy, ns * punch, a)
        blit(img, tspr('PERSONAS INDULTADAS', 'xb', 58, fill=GB, maxw=860), W / 2 + dx, ny + dy + 230 * ns, lerp(1, 0.8, sp),
             a * clamp((te - T['c0']) / .3) * (1 - sp))
        if te >= T['f2'] + .5:
            # bar morph and split
            bp = eout(prog(te, T['f2'] + .55, .3))
            sp2 = eio(prog(te, T['f2'] + .9, .45))
            mv = eio(prog(te, T['f2'] + 1.3, .5))
            full = 860
            rw, gw = full * 0.3, full * 0.7
            gap = 24 * sp2
            x0 = W / 2 - full / 2
            # red
            rx = lerp(x0 + rw / 2 - gap / 2, x0 + rw / 2, mv); ry = lerp(800, 870, mv)
            gx = lerp(x0 + rw + gw / 2 + gap / 2, x0 + gw / 2, mv); gy = lerp(800, 1190, mv)
            hbar = 110
            rcol = tuple(int(lerp(255, c, sp2)) for c in RED); gcol = tuple(int(lerp(255, c, sp2)) for c in (120, 132, 148))
            blit(img, bar_spr(rw * bp, hbar, rcol), rx - (rw - rw * bp) / 2 + dx, ry + dy, 1, a)
            blit(img, bar_spr(gw * bp, hbar, gcol), gx - (gw - gw * bp) / 2 + dx, gy + dy, 1, a)
            la = eout(prog(te, T['f2'] + 1.6, .4))
            blit(img, tspr('300 PRESOS', 'anton', 120, fill=RED, maxw=860, shadow=14), W / 2 + dx, 735 + dy, lerp(.7, 1, la), a * la)
            la2 = eout(prog(te, T['f2'] + 1.9, .4))
            blit(img, tspr('700 YA AFUERA', 'anton', 120, fill=(200, 210, 222), maxw=860, shadow=14), W / 2 + dx, 1055 + dy,
                 lerp(.7, 1, la2), a * la2)
            blit(img, tspr('(medidas cautelares)', 'sb', 44, fill=GB, maxw=860), W / 2 + dx, 1300 + dy, 1, a * la2)
    # ======================= SCENE 5 El Rodeo
    if T['s5'] <= te < T['s6'] + .2:
        a = scene_alpha(te, T['s5'], T['s6'], .2, .3)
        x, y, _ = project(-66.55, 10.45, cam)
        da = eout(prog(te, T['rodeo'], .4)) * a
        lay = np.zeros((H, W, 3), np.float32)
        if da > 0:
            for k in range(3):
                ph = (te * 0.8 + k / 3) % 1
                cv2.circle(img, (int(x * 16), int(y * 16)), int((14 + 110 * ph) * 16),
                           tuple(float(c * da * (1 - ph)) for c in (255, 90, 80)), 4, cv2.LINE_AA, 4)
            cv2.circle(img, (int(x * 16), int(y * 16)), 13 * 16, (255, 255, 255), -1, cv2.LINE_AA, 4)
            cv2.circle(lay, (int(x * 16), int(y * 16)), 40 * 16, (255 * da, 50 * da, 50 * da), -1, cv2.LINE_AA, 4)
            add_glow(img, lay, 18, 1.5)
            blit(img, pill(['CÁRCEL EL RODEO'], fill=NAVY, size=36), x, y - 80, eback(prog(te, T['rodeo'] + .1, .45)), a)
        if te >= T['fifty'] - .1:
            fp = eout(prog(te, T['fifty'] - .1, .5))
            v = int(round(50 * fp))
            rp = eio(prog(te, T['romero'] - .2, .5))
            bx, by = lerp(x, x, rp), y + 150
            blit(img, tspr(str(v), 'anton', 170, maxw=600, shadow=14), bx, by, eback(prog(te, T['fifty'] - .1, .4)), a)
            blit(img, tspr('PRIMEROS LIBERADOS', 'xb', 34, fill=GB, maxw=600), bx, by + 105, 1, a * fp)
        if te >= T['romero']:
            ps = pop_scale(te, T['romero'])
            dx, dy = wob(te, 1, 1)
            blit(img, person('romero', 280), W / 2 + dx, 1000 + dy, ps, a)
            la = eout(prog(te, T['romero'] + .3, .3))
            blit(img, label('Alfredo Romero', 'Foro Penal'), W / 2, 1190 + (1 - la) * 30, 1, a * la)
        if te >= T['c182']:
            cp = eout(prog(te, T['c182'], 1.0))
            v = int(round(lerp(50, 182, cp)))
            punch = 1 + 0.08 * math.exp(-max(0, te - T['c182'] - 1.0) * 6) * (te >= T['c182'] + 1.0)
            blit(img, tspr(str(v), 'anton', 190, maxw=600, shadow=16), W / 2 - 175, 1350, eback(prog(te, T['c182'], .35)) * punch, a)
            blit(img, pill(['LIBERADOS'], fill=RED, size=50, padx=22, pady=14), W / 2 + 175, 1350,
                 eback(prog(te, T['c182'] + .25, .4)), a)
    # ======================= SCENE 6 OEA
    if T['s6'] <= te < T['s7'] + .2:
        a = scene_alpha(te, T['s6'], T['s7'], .2, .3)
        ps = pop_scale(te, T['ramdin'])
        dx, dy = wob(te, 1, 4)
        blit(img, person('ramdin', 320), W / 2 + dx, 730 + dy, ps, a)
        la = eout(prog(te, T['ramdin'] + .3, .3))
        blit(img, label('Albert Ramdin', 'Secretario general de la OEA'), W / 2, 950 + (1 - la) * 30, 1, a * la)
        for ch, t0, cx in (('👏', T['clap'], 175), ('🗳', T['urna'], 880)):
            if te >= t0:
                s = pop_scale(te, t0)
                bob = math.sin(te * 5) * 6
                rot = math.sin(te * 9) * 8 if ch == '👏' else 0
                blit(img, pill([' '], fill=NAVY, size=100, padx=50, pady=30), cx, 680 + bob, s, a)
                blit(img, emoji_spr(ch, 120), cx, 680 + bob, s, a, rot)
        if te >= T['quote']:
            q = eout(prog(te, T['quote'], .45))
            def mkq():
                w, h = 880, 270
                im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
                sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
                ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + w, 28 + h), 18, fill=(0, 0, 0, 170))
                im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(12)))
                im.alpha_composite(rounded(w, h, 18, (245, 245, 248, 250)), (20, 20))
                d = ImageDraw.Draw(im)
                d.text((44, -10), '“', font=font('anton', 200), fill=RED)
                f = font('xb', 54)
                d.text((150, 62), 'Pide elecciones', font=f, fill=NAVY)
                d.text((150, 128), 'libres y justas”', font=f, fill=NAVY)
                d.rectangle((150, 214, 154, 252), fill=RED)
                d.text((168, 214), 'Fuente: OEA, 15 dic 2026', font=font('sb', 30), fill=(90, 105, 125))
                return pil2spr(im)
            blit(img, cached('quote', mkq), W / 2, lerp(1330, 1250, q), lerp(.9, 1, q), a * q)
    # ======================= SCENE 7 list
    if T['s7'] <= te < T['s8'] + .2:
        a = scene_alpha(te, T['s7'], T['s8'], .2, .3)
        e = eout(prog(te, T['s7'], .6))
        pr = prog(te, T['s7'] + .5, 3.0)
        pulse_l = 1 + 0.05 * math.exp(-max(0, te - T['lista']) * 5) * (te >= T['lista'])
        blit(img, list_spr(pr), 470, lerp(1300, 820, e) + math.sin(te * 1.2) * 6, pulse_l, a, -3 + math.sin(te * .9) * 1.2)
        qp = pop_scale(te, T['s7'] + .9, .5)
        beat = 1 + 0.09 * max(0, math.sin(te * 2 * math.pi * 1.4)) ** 4
        lay = np.zeros((H, W, 3), np.float32)
        blit(lay, tspr('?', 'anton', 470, fill=RED, maxw=600, shadow=0), 830, 900, qp * beat * 1.05, a)
        add_glow(img, lay, 26, 0.9 * beat)
        blit(img, tspr('?', 'anton', 470, fill=RED, maxw=600, shadow=18), 830, 900, qp * beat, a, 8)
        s1 = eback(prog(te, T['qsale'], .4)); s2 = eback(prog(te, T['qqueda'], .4))
        blit(img, tspr('¿QUIÉN SALE?', 'anton', 120, maxw=880, shadow=16), W / 2, 1300, s1, a * clamp(s1))
        blit(img, tspr('¿QUIÉN SE QUEDA?', 'anton', 120, fill=RED, maxw=880, stroke=0, shadow=16), W / 2, 1440, s2, a * clamp(s2))
    # ======================= SCENE 8 poll
    if te >= T['s8']:
        a = clamp((te - T['s8']) / .35)
        op = eio(prog(te, T['s8'], .5))
        # panels
        lw = int(W / 2 * op)
        if lw > 0:
            img[:, :lw] = img[:, :lw] * (1 - 0.5 * a) + np.array(BLUE, np.float32) * 0.5 * a
            img[:, W - lw:] = img[:, W - lw:] * (1 - 0.45 * a) + np.array(RED, np.float32) * 0.45 * a
        hl = 1 + 0.06 * math.exp(-max(0, te - T['left']) * 4) * (te >= T['left'])
        hr = 1 + 0.06 * math.exp(-max(0, te - T['right']) * 4) * (te >= T['right'])
        t1 = eback(prog(te, T['s8'] + .2, .45)); t2 = eback(prog(te, T['s8'] + .35, .45))
        blit(img, tspr('CAMBIO', 'anton', 100, maxw=440, shadow=14), 270, 520, t1 * hl, a)
        blit(img, tspr('DE VERDAD', 'anton', 100, maxw=440, shadow=14), 270, 640, t1 * hl, a)
        blit(img, tspr('JUGADA', 'anton', 100, maxw=400, shadow=14), 790, 520, t2 * hr, a)
        blit(img, tspr('POLÍTICA', 'anton', 100, maxw=400, shadow=14), 790, 640, t2 * hr, a)
        # VS
        vs = pop_scale(te, T['s8'] + .5)
        blit(img, pill(['VS'], fill=NAVY, size=54, padx=22, pady=16), W / 2, 820, vs, a)
        # live poll
        fill = eout(prog(te, T['s8'] + .7, 1.2))
        lp = 50 + 9 * math.sin(te * 1.7) + 5 * math.sin(te * 3.9 + 1) + 3 * math.sin(te * 7.3)
        lp = clamp(lp, 30, 70)
        rp = 100 - lp
        base = 1400; mh = 430
        for cx, pc, col in ((270, lp, (70, 140, 230)), (790, rp, (240, 70, 70))):
            hh = mh * pc / 100 * fill
            ba = a * (1 - 0.8 * eout(prog(te, T['cta'], .3)))
            if hh > 2:
                b = bar_spr(200, int(hh), col)
                blit(img, b, cx, base - hh / 2, 1, ba)
            blit(img, tspr(f'{int(round(pc))}%', 'anton', 96, maxw=300, shadow=12), cx, base - hh - 70, 1, ba * clamp(fill * 3))
        cv2.line(img, (60 * 16, base * 16), (930 * 16, base * 16), (255, 255, 255), 3, cv2.LINE_AA, 4)
        blit(img, pill(['EN VIVO'], fill=RED, size=28, padx=16, pady=8), W / 2, 1460, 1, a * (0.75 + 0.25 * math.sin(te * 6)))
        if te >= T['cta']:
            c = eout(prog(te, T['cta'], .35))
            band = (H, W)
            y0, y1 = 930, 1430
            img[y0:y1] = img[y0:y1] * (1 - 0.78 * c) + np.array(NAVY, np.float32) * 0.78 * c
            s = eback(prog(te, T['cta'], .45))
            blit(img, tspr('¿CONFÍAS O NO?', 'anton', 150, maxw=880, shadow=18), W / 2, 1080, s, c)
            ps = eback(prog(te, T['cta'] + .35, .45))
            bob = math.sin(te * 6) * 10
            blit(img, emoji_spr('👇', 130), 290, 1280 + bob, ps, c)
            blit(img, pill(['COMENTA'], fill=RED, size=80, padx=30, pady=18), 600, 1280, ps * (1 + 0.04 * math.sin(te * 5)), c)
    # ======================= freeze effect
    fz = in_freeze(t)
    if fz is not None:
        g = img.mean(axis=2, keepdims=True)
        img = img * 0.25 + g * 0.75
        img = (img - 128) * 1.15 + 128
        fl = math.exp(-fz * 10) * 0.6
        img = img * (1 - fl) + 255 * fl
        cv2.rectangle(img, (0, 0), (W, H), (214, 40, 40), 18)
    # freeze-1 stamp
    if T['f1'] <= t < T['s2'] + .3:
        sp = prog(t, T['f1'] + .02, .16)
        a = clamp((T['s2'] + .3 - t) / .3)
        sh = math.exp(-max(0, t - T['f1'] - .16) * 12) * 14
        blit(img, stamp('NO TAN RÁPIDO', 150, 880), W / 2 + math.sin(t * 90) * sh, 1150 + math.cos(t * 80) * sh,
             lerp(2.6, 1.0, eout(sp)), a * clamp(sp * 2), -9)
    # global shake on freezes
    if fz is not None and fz < 0.4:
        amp = (1 - fz / 0.4) * 12
        M = np.float32([[1, 0, math.sin(t * 97) * amp], [0, 1, math.cos(t * 83) * amp]])
        img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    draw_subs(img, t)
    # fade in from black at start
    if t < 0.25: img *= t / 0.25
    return np.clip(img, 0, 255).astype(np.uint8)

def main():
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '10', '-pix_fmt', 'yuv444p', out],
                         stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            Image.fromarray(frame(float(ts))).save(f'{S}/still_{ts}.jpg', quality=88)
    else:
        main()
