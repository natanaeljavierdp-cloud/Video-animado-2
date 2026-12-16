import json, math, sys, os, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/s/856680332207/scratchpad'
WK = f'{S}/work'
FLAGDIR = f'{S}/flags/Banderas Capital Curioso'
FPS = 30
VW, VH = 1080, 1920
SS = 2
T_END = 56.0

NAVY = (11, 31, 58); RED = (214, 40, 40); WHITE = (255, 255, 255); GRAYB = (159, 179, 200)
LIGHT = (205, 218, 235); BLUE = (58, 123, 213); GOLD = (244, 197, 66)

meta = json.load(open(f'{WK}/mapmeta.json'))
PXR = meta['PX_PER_RAD']; LON0 = meta['LON0']; Y0 = math.log(math.tan(math.pi/4 + math.radians(meta['LAT0'])/2))
PXDEG = PXR * math.pi / 180
def proj(lon, lat):
    return (math.radians(lon - LON0) * PXR, (Y0 - math.log(math.tan(math.pi/4 + math.radians(lat)/2))) * PXR)

# ---------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d) if d > 0 else float(t >= t0)
def eo3(x): return 1 - (1 - x)**3
def eio3(x): return 4*x*x*x if x < 0.5 else 1 - (-2*x + 2)**3 / 2
def eback(x, s=1.9):
    x = clamp(x); c3 = s + 1
    return 1 + c3 * (x - 1)**3 + s * (x - 1)**2
def lerp(a, b, x): return a + (b - a) * x
def pop(t, t0, d=0.38): return eback(prog(t, t0, d)) if t >= t0 else 0.0
def fade(t, t0, t1, fin=0.25, fout=0.3):
    if t < t0 or t > t1 + fout: return 0.0
    return min(prog(t, t0, fin), 1 - prog(t, t1, fout))

# ---------------- freezes (visual hold) & hits
FREEZES = [(6.12, 0.5), (12.08, 0.5), (41.22, 0.5)]
def vis_time(t):
    for s, d in FREEZES:
        if s <= t < s + d: return s
    return t
def freeze_state(t):
    for s, d in FREEZES:
        if s <= t < s + d: return (t - s) / d
    return None

# ---------------- camera
CAM = [(0.0, -78, 2, 95, 'c'), (0.95, -101.5, 22.5, 24, 'l'), (8.6, -99.5, 20.8, 19.5, 'c'),
       (9.8, -59.0, 4.9, 15.5, 'l'), (14.9, -58.8, 4.8, 13.5, 'c'), (17.3, -72, 8, 42, 'l'),
       (31.3, -70, 2, 37, 'l'), (42.2, -64, -10, 40, 'l'), (50.72, -63, -14, 42, 'c'),
       (51.8, -76.5, -11.5, 89, 'l'), (60, -76.5, -11.8, 84, 'l')]
def camera(t):
    for (t0, lo0, la0, w0, e), (t1, lo1, la1, w1, _) in zip(CAM[:-1], CAM[1:]):
        if t0 <= t <= t1:
            x = (t - t0) / (t1 - t0); x = eio3(x) if e == 'c' else x
            lo = lerp(lo0, lo1, x); la = lerp(la0, la1, x)
            # interpolate width in log space for natural zoom
            w = math.exp(lerp(math.log(w0), math.log(w1), x))
            break
    else:
        lo, la, w = CAM[-1][1:4]
    # gentle constant drift
    lo += 0.25 * math.sin(t * 0.37) * w / 20
    la += 0.18 * math.cos(t * 0.29) * w / 20
    bx, by = proj(lo, la)
    s = VW / (w * PXDEG)
    return bx, by, s
def to_screen(cam, lon, lat):
    bx, by, s = cam; px, py = proj(lon, lat)
    return (VW/2 + (px - bx) * s, VH/2 + (py - by) * s)

# ---------------- assets
def load_pyramid():
    lv = [Image.open(f'{WK}/basemap.png').convert('RGB')]
    for i in range(4):
        a = lv[-1]; lv.append(a.reduce(2))
    return lv
PYR = None
MASKS = {}
CODES = ['MX', 'GT', 'SV', 'DO', 'GY', 'PY', 'PA', 'AR', 'BR']
FLAGFILES = {'MX': '01_Mexico', 'GT': '02_Guatemala', 'SV': '03_El_Salvador', 'DO': '04_Republica_Dominicana',
             'GY': '05_Guyana', 'PY': '06_Paraguay', 'PA': '07_Panama', 'AR': '08_Argentina', 'BR': '09_Brasil'}
NAMES = {'MX': 'MÉXICO', 'GT': 'GUATEMALA', 'SV': 'EL SALVADOR', 'DO': 'REPÚBLICA DOMINICANA', 'GY': 'GUYANA',
         'PY': 'PARAGUAY', 'PA': 'PANAMÁ', 'AR': 'ARGENTINA', 'BR': 'BRASIL'}
SHORT = dict(NAMES, DO='REP. DOMINICANA')
VAL = {'GY': 18.7, 'DO': 4.4, 'PY': 4.1, 'PA': 4.1, 'SV': 3.9, 'GT': 3.8, 'AR': 3.0, 'BR': 2.0, 'MX': 1.8}
GEO = {'MX': (-102.5, 23.8), 'GT': (-90.3, 15.6), 'SV': (-88.9, 13.75), 'DO': (-70.5, 18.85), 'GY': (-58.95, 5.0),
       'PY': (-58.3, -23.3), 'PA': (-80.2, 8.55), 'AR': (-65.5, -35.5), 'BR': (-51.5, -10.0)}

FONTS = {'black': f'{S}/fonts/Poppins-Black.ttf', 'xb': f'{S}/fonts/Poppins-ExtraBold.ttf',
         'bold': f'{S}/fonts/Poppins-Bold.ttf', 'semi': f'{S}/fonts/Poppins-SemiBold.ttf'}
@functools.lru_cache(None)
def font(kind, size): return ImageFont.truetype(FONTS[kind], int(round(size * SS)))

FLAG_BASE = {}
def build_flag_base(code, D=640):
    im = Image.open(f'{FLAGDIR}/{FLAGFILES[code]}.png').convert('RGB')
    w, h = im.size; m = min(w, h)
    sq = im.crop(((w - m)//2, (h - m)//2, (w - m)//2 + m, (h - m)//2 + m)).resize((D, D), Image.LANCZOS)
    big = 4 * D
    cm = Image.new('L', (big, big), 0); ImageDraw.Draw(cm).ellipse((0, 0, big - 1, big - 1), fill=255)
    cm = cm.resize((D, D), Image.LANCZOS)
    flag = sq.convert('RGBA'); flag.putalpha(cm)
    # white ring (thin)
    ring = Image.new('L', (big, big), 0); dr = ImageDraw.Draw(ring)
    rw = int(big * 0.035)
    dr.ellipse((0, 0, big - 1, big - 1), fill=255); dr.ellipse((rw, rw, big - 1 - rw, big - 1 - rw), fill=0)
    ring = ring.resize((D, D), Image.LANCZOS)
    white = Image.new('RGBA', (D, D), (255, 255, 255, 0)); white.putalpha(ring)
    flag.alpha_composite(white)
    # shadow
    P = int(D * 0.25); T = D + 2 * P
    sh = Image.new('L', (T, T), 0); ImageDraw.Draw(sh).ellipse((P, P + int(D*0.05), P + D, P + D + int(D*0.05)), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(D * 0.05))
    out = Image.new('RGBA', (T, T), (0, 0, 0, 0)); out.putalpha(sh)
    out.alpha_composite(flag, (P, P))
    return out  # flag diameter D inside T

@functools.lru_cache(512)
def flag_sprite(code, d2):
    # d2 = diameter in canvas (2x) px
    b = FLAG_BASE[code]; T = b.size[0]
    tgt = max(2, int(round(T * d2 / 640)))
    return b.resize((tgt, tgt), Image.LANCZOS)

# ---------------- canvas helpers (coords in 1x; canvas is 2x)
def comp(cv, img, x2, y2):
    x2 = int(round(x2)); y2 = int(round(y2))
    W2, H2 = cv.size; w, h = img.size
    sx0 = max(0, -x2); sy0 = max(0, -y2); sx1 = min(w, W2 - x2); sy1 = min(h, H2 - y2)
    if sx1 <= sx0 or sy1 <= sy0: return
    if (sx0, sy0, sx1, sy1) != (0, 0, w, h): img = img.crop((sx0, sy0, sx1, sy1))
    cv.alpha_composite(img, (x2 + sx0, y2 + sy0))
def with_alpha(img, a):
    if a >= 0.999: return img
    img = img.copy(); al = img.getchannel('A').point(lambda v: int(v * a)); img.putalpha(al); return img
def paste(cv, img, x, y, anchor=(0.5, 0.5), scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.004:
        img = img.resize((max(1, int(img.size[0] * scale)), max(1, int(img.size[1] * scale))), Image.BICUBIC)
    if abs(rot) > 0.01: img = img.rotate(rot, Image.BICUBIC, expand=True)
    img = with_alpha(img, alpha)
    comp(cv, img, x * SS - img.size[0] * anchor[0], y * SS - img.size[1] * anchor[1])
def draw_flag(cv, code, x, y, d, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.003: return
    d2 = d * SS * scale
    sp = flag_sprite(code, int(round(d2)))
    sp = with_alpha(sp, alpha)
    comp(cv, sp, x * SS - sp.size[0] / 2, y * SS - sp.size[1] / 2)

@functools.lru_cache(2048)
def text_img(txt, kind, size, fill=WHITE, stroke=0, sfill=(0, 0, 0), shadow=0.55):
    f = font(kind, size)
    sw = int(stroke * SS)
    bb = f.getbbox(txt, stroke_width=sw)
    pad = int(size * SS * 0.25) + sw
    w = bb[2] - bb[0] + 2 * pad; h = bb[3] - bb[1] + 2 * pad
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow > 0:
        sh = Image.new('L', (w, h), 0)
        ImageDraw.Draw(sh).text((pad - bb[0], pad - bb[1] + int(size * SS * 0.05)), txt, font=f, fill=int(255 * shadow), stroke_width=sw, stroke_fill=int(255*shadow))
        sh = sh.filter(ImageFilter.GaussianBlur(size * SS * 0.06))
        im.putalpha(sh)
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=sfill + (255,))
    # record visual box offsets: content starts at pad
    im.info['pad'] = pad
    return im
def put_text(cv, txt, kind, size, x, y, anchor='mm', fill=WHITE, stroke=0, sfill=(0, 0, 0), alpha=1.0, scale=1.0, rot=0, shadow=0.55):
    im = text_img(txt, kind, size, fill, stroke, sfill, shadow)
    ax = {'l': 0.0, 'm': 0.5, 'r': 1.0}[anchor[0]]; ay = {'t': 0.0, 'm': 0.5, 'b': 1.0}[anchor[1]]
    pad = im.info.get('pad', 0)
    w, h = im.size
    # anchor relative to content box (excluding pad)
    cx = pad + (w - 2 * pad) * ax; cy = pad + (h - 2 * pad) * ay
    paste(cv, im, x, y, anchor=(cx / w, cy / h), scale=scale, alpha=alpha, rot=rot)
def text_w(txt, kind, size):
    f = font(kind, size); bb = f.getbbox(txt); return (bb[2] - bb[0]) / SS

def layer(cv, box, fn, alpha=1.0):
    # box in 1x; fn(draw, ox, oy) draws in 2x coords relative to box origin
    x0, y0, x1, y1 = [int(round(v * SS)) for v in box]
    x0 -= 4; y0 -= 4; x1 += 4; y1 += 4
    if x1 <= x0 or y1 <= y0 or alpha <= 0.003: return
    im = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), x0, y0)
    comp(cv, with_alpha(im, alpha), x0, y0)
def rrect(cv, box, r, fill, alpha=1.0):
    def f(d, ox, oy):
        d.rounded_rectangle((box[0]*SS - ox, box[1]*SS - oy, box[2]*SS - ox, box[3]*SS - oy), radius=r*SS, fill=fill)
    if box[2] - box[0] < 1: return
    layer(cv, box, f, alpha)

# ---------------- map rendering
def map_frame(cam):
    bx, by, s = cam
    # choose pyramid level
    lvl = clamp(math.log2(1 / s) if s < 1 else 0, 0, 4)
    l0 = int(math.floor(lvl)); l1 = min(4, l0 + 1); fr = lvl - l0
    def sample(L):
        f = 2 ** L; sc = s * f
        data = (1 / sc, 0, bx / f - VW / 2 / sc, 0, 1 / sc, by / f - VH / 2 / sc)
        return np.asarray(PYR[L].transform((VW, VH), Image.AFFINE, data, Image.BILINEAR), np.float32)
    a = sample(l0)
    if fr > 0.02 and l1 != l0: a = a * (1 - fr) + sample(l1) * fr
    return a
def mask_frame(cam, code, blur=1.5):
    bx, by, s = cam
    m, (x0, y0) = MASKS[code]
    data = (1 / s, 0, bx - VW / 2 / s - x0, 0, 1 / s, by - VH / 2 / s - y0)
    # cheap reject
    sx, sy = VW/2 + (x0 - bx) * s, VH/2 + (y0 - by) * s
    ex, ey = sx + m.size[0] * s, sy + m.size[1] * s
    if ex < 0 or ey < 0 or sx > VW or sy > VH: return None
    mm = m.transform((VW, VH), Image.AFFINE, data, Image.BILINEAR)
    if blur: mm = mm.filter(ImageFilter.GaussianBlur(blur))
    return mm

# ---------------- precomputed overlays
def make_vignette():
    yy, xx = np.mgrid[0:VH, 0:VW].astype(np.float32)
    dx = (xx - VW / 2) / (VW / 2); dy = (yy - VH / 2) / (VH / 2)
    r = np.sqrt(dx * dx * 0.9 + dy * dy * 0.75)
    v = 1 - 0.62 * np.clip((r - 0.45) / 0.85, 0, 1) ** 1.6
    return v[..., None]
def make_grain(n=8):
    r = np.random.default_rng(3); out = []
    for i in range(n):
        g = r.normal(0, 1, (VH // 2, VW // 2)).astype(np.float32)
        g = np.asarray(Image.fromarray(g, 'F').resize((VW, VH), Image.BILINEAR))
        out.append(g[..., None] * 3.2)
    return out
@functools.lru_cache(4)
def texture():
    # subtle paper/scan texture (static, slow scroll applied)
    r = np.random.default_rng(11)
    g = r.random((VH // 8, VW // 8)).astype(np.float32)
    g = np.asarray(Image.fromarray(g, 'F').resize((VW + 64, VH + 64), Image.BICUBIC))
    return (g - 0.5)[..., None] * 6
PARTS = np.random.default_rng(5).random((70, 4))

# ---------------- subtitles
WORDS = json.load(open(f'{WK}/words_final.json'))
def build_chunks():
    chunks = []; cur = []
    for w in WORDS:
        txt = w['w'].upper()
        if cur:
            ln = sum(len(x['t']) + 1 for x in cur) + len(txt)
            if ln > 17 or cur[-1]['t'][-1] in '.,:?' or len(cur) >= 4:
                chunks.append(cur); cur = []
        cur.append(dict(t=txt, s=w['s'], e=w['e']))
    if cur: chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        start = c[0]['s'] - 0.05
        end = chunks[i + 1][0]['s'] - 0.05 if i + 1 < len(chunks) else c[-1]['e'] + 0.6
        end = min(end, c[-1]['e'] + 0.9)
        out.append((start, end, c))
    return out
CHUNKS = build_chunks()
def draw_subs(cv, t):
    for (s0, e0, c) in CHUNKS:
        if s0 <= t < e0:
            size = 66; sp = 18
            ws = [text_w(w['t'], 'xb', size) for w in c]
            total = sum(ws) + sp * (len(c) - 1)
            x = VW / 2 - total / 2; y = 300
            out_a = 1 - prog(t, e0 - 0.08, 0.08)
            for w, wd in zip(c, ws):
                if t >= w['s'] - 0.04:
                    active = w['s'] - 0.04 <= t < max(w['e'], w['s'] + 0.12)
                    sc = 1 + 0.18 * (1 - prog(t, w['s'] - 0.04, 0.14))
                    col = RED if active else WHITE
                    a = prog(t, w['s'] - 0.04, 0.06) * out_a
                    put_text(cv, w['t'], 'xb', size, x + wd / 2, y, 'mm', fill=col, stroke=4.5, sfill=(5, 12, 26), alpha=a, scale=sc, shadow=0.7)
                x += wd + sp
            return

# ---------------- icons
def draw_derrick(cv, cx, by, h, sc, alpha, t):
    if sc <= 0.01 or alpha <= 0: return
    H = h * sc; W = H * 0.62
    box = (cx - W, by - H - 20, cx + W, by + 30)
    def f(d, ox, oy):
        def P(x, y): return ((cx + x * sc) * SS - ox, (by - y * sc) * SS - oy)
        lw = int(max(2, 7 * sc * SS / 2))
        hh = h; bw = h * 0.36; tw = h * 0.07
        # platform
        d.rounded_rectangle((*P(-bw - 30, 14), *P(bw + 30, -6)), radius=6, fill=(230, 236, 245))
        # legs
        L = [P(-bw, 10), P(-tw, hh * 0.9)]; R = [P(bw, 10), P(tw, hh * 0.9)]
        d.line(L, fill=WHITE, width=lw + 4); d.line(R, fill=WHITE, width=lw + 4)
        # braces
        n = 6
        for i in range(n):
            y1 = 10 + (hh * 0.9 - 10) * i / n; y2 = 10 + (hh * 0.9 - 10) * (i + 1) / n
            x1 = bw - (bw - tw) * i / n; x2 = bw - (bw - tw) * (i + 1) / n
            d.line([P(-x1, y1), P(x2, y2)], fill=(200, 212, 228), width=lw)
            d.line([P(x1, y1), P(-x2, y2)], fill=(200, 212, 228), width=lw)
            d.line([P(-x2, y2), P(x2, y2)], fill=WHITE, width=lw)
        # crown block
        d.rectangle((*P(-tw - 14, hh), *P(tw + 14, hh * 0.9)), fill=RED)
        d.polygon([P(-tw - 4, hh), P(tw + 4, hh), P(0, hh + 26)], fill=WHITE)
        # oil drop bouncing
        bob = 6 * math.sin(t * 5)
        dx, dy = bw + 55, hh * 0.45 + bob
        d.ellipse((*P(dx - 26, dy + 4), *P(dx + 26, dy - 48)), fill=(10, 10, 14), outline=WHITE, width=max(2, lw // 2))
        d.polygon([P(dx - 23, dy - 10), P(dx + 23, dy - 10), P(dx, dy + 40)], fill=(10, 10, 14))
        d.line([P(dx - 23, dy - 12), P(dx, dy + 40)], fill=WHITE, width=max(2, lw // 2))
        d.line([P(dx + 23, dy - 12), P(dx, dy + 40)], fill=WHITE, width=max(2, lw // 2))
        d.ellipse((*P(dx - 12, dy - 14), *P(dx - 4, dy - 30)), fill=(120, 130, 150))
    layer(cv, (box[0] - 80, box[1] - 60, box[2] + 120, box[3] + 20), f, alpha)
def draw_crown(cv, x, y, w, alpha=1.0, sc=1.0):
    w = w * sc
    if w < 2: return
    def f(d, ox, oy):
        def P(a, b): return ((x + a * w) * SS - ox, (y + b * w) * SS - oy)
        d.polygon([P(-0.5, 0.25), P(-0.5, -0.25), P(-0.25, 0.0), P(0, -0.38), P(0.25, 0.0), P(0.5, -0.25), P(0.5, 0.25)], fill=GOLD)
        for (a, b) in [(-0.5, -0.29), (0, -0.42), (0.5, -0.29)]:
            d.ellipse((*P(a - 0.07, b - 0.07), *P(a + 0.07, b + 0.07)), fill=GOLD)
        d.rectangle((*P(-0.5, 0.28), *P(0.5, 0.36)), fill=GOLD)
    layer(cv, (x - w, y - w, x + w, y + w), f, alpha)
def tri(cv, x, y, s, col, alpha=1.0, down=True):
    def f(d, ox, oy):
        sg = 1 if down else -1
        d.polygon([((x - s) * SS - ox, (y - sg * s * 0.6) * SS - oy), ((x + s) * SS - ox, (y - sg * s * 0.6) * SS - oy), (x * SS - ox, (y + sg * s * 0.7) * SS - oy)], fill=col)
    layer(cv, (x - s, y - s, x + s, y + s), f, alpha)
def line(cv, pts, col, width, alpha=1.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    def f(d, ox, oy):
        d.line([(p[0] * SS - ox, p[1] * SS - oy) for p in pts], fill=col, width=int(width * SS), joint='curve')
    layer(cv, (min(xs) - width, min(ys) - width, max(xs) + width, max(ys) + width), f, alpha)

def fmt(v, dec=1):
    s = f'{v:.{dec}f}'.replace('.', ',')
    return s

# =============== SCENES =================
SFX = []
def scene1(cv, t, cam):
    a_all = 1 - prog(t, 7.15, 0.45)
    if a_all <= 0: return
    # 2027
    p = pop(t, 0.25, 0.5)
    if p > 0:
        sc = lerp(1.7, 1.0, eo3(prog(t, 0.25, 0.35))) * (1 + 0.012 * math.sin(t * 2.2))
        put_text(cv, '2027', 'black', 190, VW / 2, 500, 'mm', fill=WHITE, alpha=prog(t, 0.25, 0.15) * a_all, scale=sc, shadow=0.8)
        w = 300 * eo3(prog(t, 0.55, 0.4))
        rrect(cv, (VW/2 - w/2, 590, VW/2 + w/2, 600), 5, RED, a_all)
        put_text(cv, 'CRECIMIENTO DEL PIB · PROYECCIÓN', 'semi', 27, VW / 2, 630, 'mm', fill=LIGHT, alpha=prog(t, 0.8, 0.3) * a_all)
    # stair slots
    slots = [(310, 780), (460, 1010), (610, 1240), (760, 1470)]
    D = 170
    events = [('GT', 3.24), ('SV', 4.56), ('DO', 5.82)]
    n = sum(1 for c, te in events if t >= te)
    # mexico position
    def mx_pos(k):
        if k == 0: return (540, 1010, 250)
        return (*slots[k], D)
    if n == 0:
        mx = mx_pos(0)
    else:
        te = events[n - 1][1]; x = eio3(prog(t, te, 0.42))
        a0 = mx_pos(n - 1); a1 = mx_pos(n)
        mx = tuple(lerp(a0[i], a1[i], x) for i in range(3))
    # steps (platforms)
    for i in range(1, n + 1):
        sx, sy = slots[i - 1]
        ap = prog(t, events[i - 1][1], 0.3) * a_all
    for i in range(n + 1 if n > 0 else 0):
        sx, sy = slots[i]
        ap = (prog(t, events[max(0, i - 1)][1], 0.4) if i > 0 else prog(t, 3.24, 0.4)) * a_all
        line(cv, [(sx - 100, sy + D/2 + 12), (sx + 100, sy + D/2 + 12)], (190, 205, 225), 3, ap * 0.8)
    # other flags
    for k, (c, te) in enumerate(events):
        if t >= te - 0.01:
            sx, sy = slots[k]
            fl = 2.5 * math.sin(t * 2 + k)
            draw_flag(cv, c, sx, sy + fl, D, pop(t, te), a_all)
            put_text(cv, SHORT[c] if c != 'DO' else 'REP. DOMINICANA', 'bold', 25, sx, sy + D/2 + 36, 'mm', alpha=prog(t, te + 0.15, 0.2) * a_all, stroke=2.5, sfill=(5, 12, 26))
    # mexico
    mp = pop(t, 0.95, 0.45)
    fl = 2.5 * math.sin(t * 2.3)
    draw_flag(cv, 'MX', mx[0], mx[1] + fl, mx[2], mp, a_all)
    put_text(cv, 'MÉXICO', 'xb' if n == 0 else 'bold', 34 if n == 0 else 25, mx[0], mx[1] + mx[2] / 2 + (40 if n == 0 else 36), 'mm', alpha=prog(t, 1.2, 0.25) * a_all, stroke=2.5, sfill=(5, 12, 26), fill=WHITE)
    # red arrows on each drop
    if n > 0:
        te = events[n - 1][1]
        ar = prog(t, te + 0.25, 0.15) * a_all
        bob = 6 * math.sin(t * 7)
        tri(cv, mx[0] + mx[2] / 2 + 40, mx[1] - 8 + bob, 24, RED, ar)
        put_text(cv, f'-{n}', 'black', 40, mx[0] + mx[2] / 2 + 40, mx[1] + 48 + bob, 'mm', fill=RED, alpha=ar, stroke=2, sfill=(5,12,26))

def guyana_flag_pos(t):
    return 300, 700
def scene2(cv, t, cam):
    if t < 9.9 or t > 17.2: return
    # flag + name
    fx, fy = 290, 610
    p = pop(t, 10.1, 0.42)
    out = eio3(prog(t, 16.25, 0.6))
    fx2 = lerp(fx, -260, out); rot = -25 * out
    a = 1.0
    draw_flag(cv, 'GY', fx2, fy + 3 * math.sin(t * 2), 210, p, a)
    nm_a = prog(t, 10.3, 0.25) * (1 - prog(t, 15.0, 0.3))
    put_text(cv, 'GUYANA', 'black', 76, 425, fy - 14, 'lm', alpha=nm_a, shadow=0.8)
    put_text(cv, 'CRECIMIENTO 2027', 'semi', 28, 428, fy + 46, 'lm', fill=LIGHT, alpha=nm_a)
    # strike-through
    if t >= 15.44:
        k = eo3(prog(t, 15.44, 0.28))
        r = 105
        x0, y0 = fx2 - r, fy - r * 0.2 + 30; x1, y1 = fx2 + r, fy - r * 0.2 - 30
        line(cv, [(x0, fy + 70), (lerp(x0, x1, k), lerp(fy + 70, fy - 70, k))], RED, 14, 1 - out)
        line(cv, [(x0, fy - 70), (lerp(x0, x1, k), lerp(fy - 70, fy + 70, k))], RED, 14, 1 - out)
        sp = pop(t, 15.75, 0.35)
        if sp > 0:
            stx = lerp(560, 300, out); sty = 640
            w = 330
            def f(d, ox, oy):
                d.rounded_rectangle(((stx - w/2) * SS - ox, (sty - 46) * SS - oy, (stx + w/2) * SS - ox, (sty + 46) * SS - oy), radius=14 * SS, fill=RED, outline=WHITE, width=4 * SS)
            # rotated stamp: draw to temp
            tmp = Image.new('RGBA', (int((w + 40) * SS), int(140 * SS)), (0, 0, 0, 0))
            d = ImageDraw.Draw(tmp)
            d.rounded_rectangle((10 * SS, 10 * SS, (w + 30) * SS, 120 * SS), radius=14 * SS, fill=RED + (255,), outline=WHITE + (255,), width=5 * SS)
            ti = text_img('SIN GUYANA', 'black', 52, WHITE, 0, (0, 0, 0), 0)
            pd = ti.info['pad']
            tmp.alpha_composite(ti, (int(tmp.size[0] / 2 - ti.size[0] / 2), int(65 * SS - ti.size[1] / 2)))
            paste(cv, tmp, stx, sty, scale=sp * (1 + 0.6 * (1 - prog(t, 15.75, 0.18))), alpha=prog(t, 15.75, 0.08) * (1 - out), rot=8)
    # counter
    ca = prog(t, 10.7, 0.2) * (1 - prog(t, 15.0, 0.4))
    if ca > 0:
        v = 18.7 * eo3(prog(t, 10.76, 1.32))
        sc = 1 + 0.08 * (1 - prog(t, 12.08, 0.25)) * (t >= 12.08)
        put_text(cv, '+' + fmt(v) + '%', 'black', 178, 75, 1330, 'lm', fill=WHITE, alpha=ca, scale=sc, shadow=0.85)
        sub_a = prog(t, 12.5, 0.25) * ca
        put_text(cv, 'EN UN SOLO AÑO', 'xb', 40, 80, 1460, 'lm', fill=RED, alpha=sub_a, stroke=2, sfill=(5, 12, 26))
    # derrick
    dp = pop(t, 13.45, 0.45)
    da = 1 - prog(t, 15.0, 0.4)
    if dp > 0 and da > 0:
        draw_derrick(cv, 840, 1470, 250, dp, da, t)
        put_text(cv, 'PETRÓLEO', 'xb', 30, 840, 1515, 'mm', fill=WHITE, alpha=prog(t, 13.7, 0.25) * da, stroke=2, sfill=(5, 12, 26))

# ranking layout
ROWS = {'DO': 655, 'PY': 760, 'PA': 865, 'SV': 970, 'GT': 1075, 'AR': 1290, 'BR': 1395, 'MX': 1500}
ROW_T = {'DO': (18.8, 21.1, 1.0), 'PY': (24.92, 26.45, 0.9), 'PA': (25.82, 26.45, 0.9), 'SV': (29.62, 29.95, 0.7),
         'GT': (30.58, 30.85, 0.6), 'AR': (32.68, 33.9, 0.75), 'BR': (35.06, 36.15, 0.65), 'MX': (37.36, 40.36, 0.86)}
BX0 = 150; BSCALE = 520 / 4.4
def chart_alpha(t): return prog(t, 17.0, 0.4) * (1 - prog(t, 46.62, 0.45))
def scene34(cv, t, cam):
    ca = chart_alpha(t)
    if ca <= 0: return
    out = eio3(prog(t, 46.62, 0.5))
    # header
    put_text(cv, 'CRECIMIENTO DEL PIB 2027', 'bold', 29, 62, 560, 'lm', fill=LIGHT, alpha=ca * prog(t, 17.2, 0.3))
    bp = pop(t, 17.0, 0.4)
    if bp > 0:
        rrect(cv, (742, 538, 935, 582), 22, RED, ca)
        put_text(cv, 'SIN GUYANA', 'black', 24, 838, 560, 'mm', alpha=ca * min(1, bp))
    for code, y in ROWS.items():
        t0, tb, dur = ROW_T[code]
        if t < t0: continue
        giant = code in ('AR', 'BR', 'MX')
        y = y + 0 * out
        shake = 0
        if code == 'MX' and t >= 41.22:
            shake = 3.2 * math.sin(t * 61) * (0.6 + 0.4 * math.sin(t * 3))
        if code == 'MX' and tb + dur > t >= tb: shake = 1.2 * math.sin(t * 50)
        slide = (1 - eo3(prog(t, t0, 0.45))) * -40
        ra = prog(t, t0, 0.25) * ca
        # track
        rrect(cv, (BX0, y - 6, BX0 + BSCALE * 4.4 + 4, y + 30), 18, (255, 255, 255), ra * 0.07)
        # bar
        k = eo3(prog(t, tb, dur))
        v = VAL[code] * k
        L = BSCALE * v
        col = RED if giant else LIGHT
        if code == 'DO': col = (235, 242, 252)
        if L > 2:
            if code == 'DO' and t > tb + dur:
                glow = 0.35 + 0.15 * math.sin(t * 4)
                rrect(cv, (BX0 - 6, y - 12, BX0 + L + 6, y + 36), 24, (255, 255, 255), ra * glow * 0.5)
            rrect(cv, (BX0 + shake, y - 6, BX0 + L + shake, y + 30), 18, col, ra)
            # shine sweep
            per = 2.6
            ph = ((t - tb - dur) % per) / per if t > tb + dur else -1
            if 0 <= ph < 0.5:
                sx = BX0 + (L + 80) * ph * 2 - 60
                xa, xb = max(BX0 + 6, sx), min(BX0 + L - 6, sx + 50)
                if xb > xa: rrect(cv, (xa + shake, y - 2, xb + shake, y + 26), 10, (255, 255, 255), ra * (0.55 if not giant else 0.35))
        # value
        if t >= tb:
            put_text(cv, fmt(v) + ' %', 'black', 42, BX0 + L + 16 + shake, y + 12, 'lm', fill=RED if giant else WHITE, alpha=ra * prog(t, tb, 0.1), stroke=2, sfill=(5, 12, 26))
        # name
        put_text(cv, NAMES[code], 'semi', 23, BX0 + 2 + slide * -0.5, y - 26, 'lm', fill=WHITE, alpha=ra, stroke=2, sfill=(5, 12, 26))
        # flag
        draw_flag(cv, code, 92 + shake, y + 10 + 1.5 * math.sin(t * 2 + y), 80, pop(t, t0, 0.4), ca)
        if code == 'DO' and t >= tb + dur:
            cp = pop(t, tb + dur + 0.1, 0.4)
            draw_crown(cv, 92, y - 42, 44, ca, cp)
            nw = text_w(NAMES[code], 'semi', 23)
            put_text(cv, '1.º', 'black', 24, BX0 + nw + 16, y - 26, 'lm', fill=GOLD, alpha=ca * prog(t, tb + dur + 0.1, 0.2), stroke=2, sfill=(5, 12, 26))
    # empate tag
    ep = pop(t, 26.0, 0.4)
    if ep > 0:
        xb = BX0 + BSCALE * 4.1 + 140
        line(cv, [(xb - 14, 760 + 4), (xb, 760 + 4), (xb, 865 + 18), (xb - 14, 865 + 18)], RED, 4, ca * min(1, ep))
        rrect(cv, (xb + 10, 810 - 20, xb + 10 + 128 * ep, 810 + 22), 20, RED, ca)
        put_text(cv, 'EMPATE', 'black', 22, xb + 10 + 64 * ep, 811, 'mm', alpha=ca * prog(t, 26.1, 0.15), scale=max(0.01, ep))
    # gigantes header
    gp = pop(t, 31.3, 0.35)
    if gp > 0:
        sc = lerp(1.8, 1.0, eo3(prog(t, 31.3, 0.25)))
        put_text(cv, '¿Y LOS GIGANTES?', 'black', 58, VW / 2 - 40, 1183, 'mm', fill=WHITE, alpha=ca * prog(t, 31.3, 0.08), scale=sc, stroke=3, sfill=(5, 12, 26), shadow=0.8)
        lw = 70 * eo3(prog(t, 31.5, 0.3))
        rrect(cv, (60, 1180, 60 + lw, 1186), 3, RED, ca)
        rrect(cv, (950 - lw - 70, 1180, 950 - 70, 1186), 3, RED, ca)
    # promedio line
    if t >= 43.86:
        xp = BX0 + BSCALE * 2.5
        k = eo3(prog(t, 43.86, 0.9))
        ytop, ybot = 600, 1545
        ycur = lerp(ytop, ybot, k)
        def f(d, ox, oy):
            yy = ytop
            while yy < ycur:
                d.rounded_rectangle(((xp - 2.5) * SS - ox, yy * SS - oy, (xp + 2.5) * SS - ox, min(yy + 16, ycur) * SS - oy), radius=2 * SS, fill=WHITE)
                yy += 28
        layer(cv, (xp - 6, ytop, xp + 6, ybot), f, ca)
        lp = pop(t, 45.76, 0.4)
        if lp > 0:
            w = 520
            rrect(cv, (xp - w / 2 * lp, 1556, xp + w / 2 * lp, 1604), 24, WHITE, ca)
            put_text(cv, 'PROMEDIO DE LATINOAMÉRICA · 2,5 %', 'black', 22, xp, 1581, 'mm', fill=NAVY, alpha=ca * prog(t, 45.86, 0.15), shadow=0)

def scene5b(cv, t, cam):
    if t < 47.0 or t > 51.6: return
    out = eio3(prog(t, 50.72, 0.55))
    a = 1 - out
    hp = pop(t, 47.3, 0.4)
    put_text(cv, 'PEQUEÑOS vs. GIGANTES', 'black', 50, VW / 2, 560, 'mm', alpha=a * prog(t, 47.3, 0.15), scale=max(0.01, hp), shadow=0.8)
    # RD
    lx, rx, fy = 285, 795, 960
    p1 = pop(t, 47.64, 0.45); p2 = pop(t, 48.3, 0.45)
    off = out * 400
    draw_flag(cv, 'DO', lx - off, fy + 4 * math.sin(t * 2), 250, p1, a)
    draw_flag(cv, 'MX', rx + off, fy + 4 * math.sin(t * 2 + 1), 250, p2, a)
    if p1 > 0:
        put_text(cv, 'REP. DOMINICANA', 'bold', 28, lx - off, fy + 160, 'mm', alpha=a * prog(t, 47.8, 0.2), stroke=2, sfill=(5, 12, 26))
        v = 4.4 * eo3(prog(t, 47.8, 0.6))
        put_text(cv, fmt(v) + ' %', 'black', 96, lx - off, fy + 245, 'mm', alpha=a * prog(t, 47.8, 0.2), stroke=3, sfill=(5, 12, 26))
    if p2 > 0:
        put_text(cv, 'MÉXICO', 'bold', 28, rx + off, fy + 160, 'mm', alpha=a * prog(t, 48.45, 0.2), stroke=2, sfill=(5, 12, 26))
        v = 1.8 * eo3(prog(t, 48.45, 0.6))
        put_text(cv, fmt(v) + ' %', 'black', 96, rx + off, fy + 245, 'mm', fill=RED, alpha=a * prog(t, 48.45, 0.2), stroke=3, sfill=(5, 12, 26))
    xp = pop(t, 49.62, 0.4)
    if xp > 0:
        sc = lerp(2.2, 1.0, eo3(prog(t, 49.62, 0.25))) * (1 + 0.03 * math.sin(t * 6))
        put_text(cv, '×2', 'black', 150, VW / 2, fy - 10, 'mm', fill=RED, alpha=a * prog(t, 49.62, 0.06), scale=sc, stroke=5, sfill=WHITE, shadow=0.8)
        put_text(cv, 'MÁS DEL DOBLE', 'black', 30, VW / 2, fy + 95, 'mm', alpha=a * prog(t, 49.8, 0.2), stroke=2, sfill=(5, 12, 26))

UP_ORDER = ['GY', 'DO', 'PY', 'PA', 'SV', 'GT']; DOWN_ORDER = ['AR', 'BR', 'MX']
LEADER = {'MX': (0, 0), 'GT': (-80, 70), 'SV': (-5, 95), 'PA': (-45, 125), 'DO': (45, -50), 'GY': (35, -35), 'PY': (0, 0), 'AR': (0, 0), 'BR': (0, 0)}
def zones_alpha(t): return prog(t, 51.84, 0.5)
def scene6(cv, t, cam):
    if t < 50.72: return
    za = zones_alpha(t)
    if za > 0:
        rrect(cv, (40, 470, 1040, 930), 30, (30, 90, 190), za * 0.30)
        rrect(cv, (40, 1090, 1040, 1550), 30, (190, 30, 40), za * 0.28 * prog(t, 54.2, 0.4) + za * 0.12)
        line(cv, [(40, 470), (1040, 470)], (110, 160, 240), 3, za * 0.9)
        line(cv, [(40, 1550), (1040, 1550)], RED, 3, za * 0.9)
        ap = pop(t, 52.3, 0.4)
        if ap > 0:
            rrect(cv, (VW/2 - 95 * ap, 492, VW/2 + 95 * ap, 544), 26, BLUE, za)
            put_text(cv, 'ARRIBA', 'black', 30, VW/2, 519, 'mm', alpha=za, scale=max(.01, ap), shadow=0)
        bp = pop(t, 54.3, 0.4)
        if bp > 0:
            rrect(cv, (VW/2 - 95 * bp, 1110, VW/2 + 95 * bp, 1162), 26, RED, za)
            put_text(cv, 'ABAJO', 'black', 30, VW/2, 1137, 'mm', alpha=za, scale=max(.01, bp), shadow=0)
    # flags on map then to zones
    order = ['MX', 'GT', 'SV', 'PA', 'DO', 'GY', 'BR', 'PY', 'AR']
    for i, c in enumerate(order):
        t0 = 51.0 + i * 0.07
        p = pop(t, t0, 0.4)
        if p <= 0: continue
        gx, gy = to_screen(cam, *GEO[c])
        ox, oy = LEADER[c]
        mx_, my_ = gx + ox, gy + oy
        if c in UP_ORDER:
            j = UP_ORDER.index(c); zx, zy, zd = 125 + j * 154, 710, 112; tm = 52.4 + j * 0.09
        else:
            j = DOWN_ORDER.index(c); zx, zy, zd = 250 + j * 250, 1310, 140; tm = 54.38 + j * 0.1
        k = eio3(prog(t, tm, 0.65))
        x = lerp(mx_, zx, k); y = lerp(my_, zy, k) - math.sin(k * math.pi) * 60
        d = lerp(68, zd, k)
        if (ox or oy) and k < 1:
            line(cv, [(gx, gy), (x, y)], WHITE, 2, (1 - k) * min(1, p))
            def dot(dd, oxx, oyy, gx=gx, gy=gy):
                dd.ellipse(((gx - 5) * SS - oxx, (gy - 5) * SS - oyy, (gx + 5) * SS - oxx, (gy + 5) * SS - oyy), fill=WHITE)
            layer(cv, (gx - 6, gy - 6, gx + 6, gy + 6), dot, (1 - k) * min(1, p))
        draw_flag(cv, c, x, y + 2 * math.sin(t * 2.2 + i), d, p)
        if k > 0.6:
            va = prog(k, 0.6, 0.4)
            giant = c in DOWN_ORDER
            put_text(cv, fmt(VAL[c]) + ' %', 'black', 30 if not giant else 38, zx, zy + zd / 2 + 30, 'mm', fill=RED if giant else WHITE, alpha=va, stroke=2.5, sfill=(5, 12, 26))
    # ¿Y TU PAÍS?
    tp = pop(t, 51.2, 0.42)
    if tp > 0:
        sc = lerp(1.9, 1.0, eo3(prog(t, 51.2, 0.3))) * (1 + 0.015 * math.sin(t * 3))
        rrect(cv, (VW/2 - 330, 960, VW/2 + 330, 1062), 50, (8, 20, 40), 0.75 * prog(t, 51.2, 0.2))
        put_text(cv, '¿Y TU PAÍS?', 'black', 82, VW / 2, 1010, 'mm', alpha=prog(t, 51.2, 0.08), scale=sc, stroke=3, sfill=(5, 12, 26), shadow=0.8)

def highlights(t, cam, fr):
    """returns list of (mask, color, alpha)"""
    out = []
    a = prog(t, 1.0, 0.5) * (1 - prog(t, 8.6, 0.8))
    if a > 0: out.append(('MX', RED, 0.30 * a, True))
    a = prog(t, 9.9, 0.4) * (1 - prog(t, 16.0, 0.8))
    if a > 0: out.append(('GY', RED, (0.55 + 0.15 * math.sin(t * 5)) * a, True))
    za = prog(t, 51.3, 0.5)
    if za > 0:
        for c in UP_ORDER: out.append((c, (60, 130, 230), 0.45 * za, True))
        for c in DOWN_ORDER: out.append((c, RED, 0.45 * za, True))
    return out

def dim_amount(t):
    # darkness overlay for legibility
    base = 0.08
    d = base + 0.10 * prog(t, 1.0, 0.6) * (1 - prog(t, 8.6, 0.5))
    d += 0.40 * prog(t, 16.4, 0.8) * (1 - prog(t, 50.72, 0.6))
    d += 0.10 * prog(t, 51.8, 0.5)
    return d

SOURCE_T = (7.3, 50.6)

# ---------------- frame
VIG = None; GRAIN = None
def init():
    global PYR, VIG, GRAIN
    PYR = load_pyramid()
    for c in CODES:
        MASKS[c] = (Image.open(f'{WK}/mask_{c}.png'), tuple(meta['masks'][c]))
        FLAG_BASE[c] = build_flag_base(c)
    VIG = make_vignette(); GRAIN = make_grain()

def render(fi):
    t_real = fi / FPS
    t = vis_time(t_real)
    fz = freeze_state(t_real)
    cam = camera(t)
    fr = map_frame(cam)
    # desaturate/darken map a bit (dark satellite)
    fr *= 1.18
    # highlights
    for code, col, a, edge in highlights(t, cam, fr):
        m = mask_frame(cam, code, 1.2)
        if m is None: continue
        ma = np.asarray(m, np.float32)[..., None] / 255.0
        fr = fr * (1 - ma * a) + np.array(col, np.float32) * ma * a
        if edge:
            e = np.asarray(m.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] / 255.0
            rim = np.clip((ma - e) * 3.0, 0, 1) + np.clip((e - ma) * 1.5, 0, 1) * 0.6
            fr = fr + np.array(col, np.float32) * rim * min(1, a * 2.2) * 0.9 + 60 * rim * min(1, a * 2.2)
    # dim
    d = dim_amount(t)
    yy = np.linspace(0, 1, VH, dtype=np.float32)[:, None, None]
    fr = fr * (1 - d) + np.array(NAVY, np.float32) * d * 0.5
    # top gradient for subtitles readability
    topg = np.clip(1 - yy / 0.25, 0, 1) ** 1.5 * 0.45
    fr = fr * (1 - topg)
    # UI canvas
    cv = Image.new('RGBA', (VW * SS, VH * SS), (0, 0, 0, 0))
    # particles (dust)
    def pd(dd, ox, oy):
        for (px, py, ps, pv) in PARTS:
            x = (px * VW + t * (8 + 14 * pv)) % VW; y = (py * VH - t * (10 + 20 * ps)) % VH
            r = 1.2 + 2.2 * ps; al = int(40 + 70 * (0.5 + 0.5 * math.sin(t * (1 + pv) + px * 9)))
            dd.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), fill=(200, 220, 255, al))
    pl = Image.new('RGBA', cv.size, (0, 0, 0, 0)); pd(ImageDraw.Draw(pl), 0, 0); cv.alpha_composite(pl)
    scene1(cv, t, cam)
    scene2(cv, t, cam)
    scene34(cv, t, cam)
    scene5b(cv, t, cam)
    scene6(cv, t, cam)
    sa = prog(t_real, SOURCE_T[0], 0.4) * (1 - prog(t_real, SOURCE_T[1], 0.4))
    if sa > 0:
        put_text(cv, 'Fuente: Banco Mundial y CEPAL, proyecciones 2027', 'semi', 22, 62, 1640, 'lm', fill=GRAYB, alpha=sa, stroke=1.5, sfill=(5, 12, 26), shadow=0.5)
    draw_subs(cv, t_real)
    ui = cv.reduce(SS)
    ua = np.asarray(ui, np.float32)
    al = ua[..., 3:4] / 255.0
    fr = fr * (1 - al) + ua[..., :3] * al
    # freeze effects: flash + punch + contrast
    if fz is not None:
        flash = max(0, 1 - fz / 0.22) * 0.55
        fr = fr * (1 - flash) + 255 * flash
        g = fr.mean(axis=2, keepdims=True)
        fr = g + (fr - g) * 0.55
        fr = (fr - 128) * 1.12 + 128
    # texture, vignette, grain
    tx = texture(); ox = int(16 + 16 * math.sin(t_real * 0.3)); oy = int(16 + 16 * math.cos(t_real * 0.23))
    fr = fr + tx[oy:oy + VH, ox:ox + VW]
    fr = fr * VIG
    fr = fr + GRAIN[fi % len(GRAIN)]
    out = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))
    # punch zoom / shake
    pz = 1.0; shx = shy = 0
    if fz is not None:
        pz = 1.0 + 0.045 * eo3(min(1, fz * 3))
    for (s, d) in FREEZES:
        if s <= t_real < s + 0.35:
            k = 1 - (t_real - s) / 0.35
            shx = 10 * k * math.sin(t_real * 90); shy = 8 * k * math.cos(t_real * 77)
    for hs in (31.3, 49.62):
        if hs <= t_real < hs + 0.3:
            k = 1 - (t_real - hs) / 0.3; shx = 7 * k * math.sin(t_real * 90); shy = 5 * k * math.cos(t_real * 70)
    if pz != 1.0 or shx or shy:
        w2, h2 = VW / pz, VH / pz
        x0 = (VW - w2) / 2 - shx; y0 = (VH - h2) / 2 - shy
        out = out.transform((VW, VH), Image.EXTENT, (x0, y0, x0 + w2, y0 + h2), Image.BICUBIC)
    return out

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        init()
        for tt in sys.argv[2:]:
            render(int(round(float(tt) * FPS))).save(f'{WK}/still_{tt}.png')
    elif mode == 'chunk':
        a, b, outp = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        init()
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{VW}x{VH}', '-r', str(FPS),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', outp], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(render(fi).tobytes())
            if fi % 60 == 0: print(outp, fi, flush=True)
        p.stdin.close(); p.wait()
