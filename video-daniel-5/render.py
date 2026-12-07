import json, math, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
FPS = 24
VDUR = 88.08
NF = int(round(VDUR * FPS))
D = os.path.dirname(os.path.abspath(__file__))
FD = D + '/fonts/'

NIGHT = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106); CREAM = (247, 244, 236)
WHITE = (255, 255, 255); CORNERC = (176, 156, 112)

_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + name + '.ttf', size)
    return _fc[k]

words = json.load(open(D + '/aligned.json'))

def ease(x):
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def eout(x):
    x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def lin(t, a, b):
    return min(1, max(0, (t - a) / (b - a))) if b > a else float(t >= a)
def mix(a, b, k): return a + (b - a) * k
def col(c, a=255): return (int(c[0]), int(c[1]), int(c[2]), int(a))

# ------------------------------------------------------------------ helpers
def blank(w=W, h=H, c=(0, 0, 0, 0)): return Image.new('RGBA', (w, h), c)

def glow(img, r, strength=1.0):
    g = img.filter(ImageFilter.GaussianBlur(r))
    if strength != 1.0:
        a = np.asarray(g).astype(np.float32); a[..., 3] *= strength
        g = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return g

def with_alpha(img, k):
    if k >= 0.999: return img
    a = np.asarray(img).copy(); a[..., 3] = (a[..., 3].astype(np.float32) * max(0, k)).astype(np.uint8)
    return Image.fromarray(a)

def place(canvas, layer, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """composite layer with its center at (cx,cy), scaled & rotated"""
    if alpha <= 0.003: return
    L = layer
    if rot:
        L = L.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 1e-3:
        nw, nh = max(1, int(L.width * scale)), max(1, int(L.height * scale))
        L = L.resize((nw, nh), Image.BICUBIC)
    if alpha < 0.999: L = with_alpha(L, alpha)
    x = int(round(cx - L.width / 2)); y = int(round(cy - L.height / 2))
    canvas.alpha_composite(L, (0, 0), (max(0, -x), max(0, -y))) if False else _ac(canvas, L, x, y)

def _ac(canvas, L, x, y):
    sx, sy = max(0, -x), max(0, -y)
    if x >= canvas.width or y >= canvas.height or x + L.width <= 0 or y + L.height <= 0: return
    crop = L.crop((sx, sy, min(L.width, canvas.width - x), min(L.height, canvas.height - y)))
    canvas.alpha_composite(crop, (max(0, x), max(0, y)))

def cam_layer(canvas, layer, cam, depth, base=(0, 0)):
    """layer is bigger than canvas; centered; cam=(x,y,zoom). depth 0..1.5"""
    cx, cy, z = cam
    zz = 1 + (z - 1) * depth
    place(canvas, layer, W / 2 + base[0] - cx * depth * zz, H / 2 + base[1] - cy * depth * zz, zz)

def text_img(txt, font, fill, stroke=0, sfill=None, spacing=0):
    d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bb = d.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 8 + 2 * stroke, bb[3] - bb[1] + 8 + 2 * stroke
    im = blank(w, h)
    ImageDraw.Draw(im).text((4 - bb[0] + stroke, 4 - bb[1] + stroke), txt, font=font, fill=fill,
                            stroke_width=stroke, stroke_fill=sfill)
    return im

def tw(txt, font):
    return ImageDraw.Draw(Image.new('RGBA', (1, 1))).textlength(txt, font=font)

def glow_text(txt, font, fill, gcol, r=14, gs=1.2):
    t = text_img(txt, font, fill)
    pad = r * 3
    big = blank(t.width + pad * 2, t.height + pad * 2)
    g = text_img(txt, font, gcol)
    big.alpha_composite(g, (pad, pad))
    out = glow(big, r, gs)
    out.alpha_composite(t, (pad, pad))
    return out

# ------------------------------------------------------------------ global FX
rng = np.random.default_rng(3)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG = np.clip(1 - 0.55 * np.clip(_r - 0.35, 0, 1) ** 1.6, 0, 1)[..., None].astype(np.float32)
GRAIN = [(rng.standard_normal((H // 2, W // 2)).astype(np.float32)) for _ in range(6)]
GRAIN = [np.asarray(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32) - 128 for g in GRAIN]

def make_rays():
    im = blank(W + 800, H + 800)
    d = ImageDraw.Draw(im)
    r2 = np.random.default_rng(11)
    for i in range(9):
        x0 = r2.uniform(-200, W + 600); wd = r2.uniform(40, 160)
        a = int(r2.uniform(14, 34))
        d.polygon([(x0, 0), (x0 + wd, 0), (x0 + wd - 900, H + 800), (x0 - 900 - wd * 0.6, H + 800)], fill=(217, 181, 106, a))
    return im.filter(ImageFilter.GaussianBlur(40))
RAYS = make_rays()

DUST = rng.uniform(0, 1, (110, 5))  # x,y,size,speed,phase
def dust_sprite(r):
    s = int(r * 8) + 4
    im = blank(s, s); d = ImageDraw.Draw(im)
    c = s / 2
    d.ellipse((c - r * 2.5, c - r * 2.5, c + r * 2.5, c + r * 2.5), fill=(217, 181, 106, 50))
    im = im.filter(ImageFilter.GaussianBlur(r * 1.2))
    d = ImageDraw.Draw(im); d.ellipse((c - r * 0.7, c - r * 0.7, c + r * 0.7, c + r * 0.7), fill=(255, 230, 170, 230))
    return im
DS = [dust_sprite(r) for r in (1.2, 2.0, 3.0, 4.5)]

def draw_dust(cv, t, cam, amount=1.0):
    for i, (x, y, s, sp, ph) in enumerate(DUST):
        depth = 0.3 + s * 1.2
        px = (x * (W + 200) + 40 * math.sin(t * 0.4 + ph * 6) - cam[0] * depth * 0.6) % (W + 200) - 100
        py = (y * (H + 200) - t * (8 + 30 * sp) - cam[1] * depth * 0.6) % (H + 200) - 100
        k = int(min(3, s * 4))
        tw_ = 0.55 + 0.45 * math.sin(t * (1.5 + sp * 3) + ph * 9)
        a = amount * tw_
        spr = DS[k]
        if a > 0.05: place(cv, spr, px, py, 1.0, a)

def make_bigword(w):
    f = F('Cinzel-700', 420)
    t = text_img(w, f, (217, 181, 106, 255))
    pad = 120
    im = blank(t.width + pad * 2, t.height + pad * 2); im.alpha_composite(t, (pad, pad))
    im = im.rotate(90, expand=True) if False else im
    return glow(im, 22)
BIG = {'MENE': make_bigword('MENE'), 'BALANZA': make_bigword('BALANZA')}

# ------------------------------------------------------------------ backgrounds
def grad_bg(top, bot, w=W + 400, h=H + 400):
    a = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a)
    arr = np.repeat(arr, w, axis=1)
    out = np.dstack([arr, np.full((h, w, 1), 255)]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')

def radial(w, h, cx, cy, rad, c, a):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.clip(1 - np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / rad, 0, 1) ** 2
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = c; arr[..., 3] = (k * a).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')

SS = 2  # supersample for line art

def candelabrum(scale=1.0):
    w, h = int(260 * SS), int(760 * SS)
    im = blank(w, h); d = ImageDraw.Draw(im)
    c = w // 2; g = col(GOLD, 255); gb = col(GOLDB, 255)
    lw = 5 * SS
    d.line((c, 120 * SS, c, 700 * SS), fill=g, width=lw * 2)
    d.polygon([(c - 70 * SS, 740 * SS), (c + 70 * SS, 740 * SS), (c + 20 * SS, 690 * SS), (c - 20 * SS, 690 * SS)], fill=g)
    for k, r in ((1, 50), (2, 95)):
        d.arc((c - r * SS, 40 * SS, c + r * SS, (40 + 2 * r * 1.1) * SS), 0, 180, fill=g, width=lw)
    for x in (-95, -50, 0, 50, 95):
        top = 100 if x == 0 else 100
        d.line((c + x * SS, (100 + 0) * SS, c + x * SS, (100 + abs(x) * 1.1) * SS), fill=g, width=lw)
        d.rectangle((c + x * SS - 10 * SS, 88 * SS, c + x * SS + 10 * SS, 104 * SS), fill=gb)
    im = im.resize((int(w / SS * scale), int(h / SS * scale)), Image.LANCZOS)
    return im

def flame_layer(t, n=5, spacing=50, scale=1.0):
    w, h = int(600 * scale), int(300 * scale)
    im = blank(w, h); d = ImageDraw.Draw(im)
    for i in range(n):
        x = w / 2 + (i - (n - 1) / 2) * spacing * scale
        fl = 1 + 0.15 * math.sin(t * 13 + i * 2.1) + 0.08 * math.sin(t * 29 + i)
        fh = 34 * scale * fl; fw = 10 * scale
        y = h * 0.62
        d.ellipse((x - 26 * scale, y - 60 * scale, x + 26 * scale, y + 14 * scale), fill=(240, 190, 90, 70))
        d.polygon([(x - fw, y), (x, y - fh * 1.6), (x + fw, y)], fill=(255, 215, 130, 255))
        d.ellipse((x - fw, y - fw, x + fw, y + fw * 0.6), fill=(255, 225, 150, 255))
    return im.filter(ImageFilter.GaussianBlur(2.5 * scale))

def stone_wall(w, h, base=(24, 38, 58)):
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = base; arr[..., 3] = 255
    im = Image.fromarray(arr, 'RGBA'); d = ImageDraw.Draw(im)
    r2 = np.random.default_rng(5)
    bh = 110
    for row, y in enumerate(range(0, h, bh)):
        off = (row % 2) * 140
        for x in range(-off, w, 280):
            v = int(r2.uniform(-6, 6))
            d.rectangle((x + 3, y + 3, x + 277, y + bh - 3), fill=(base[0] + 4 + v, base[1] + 6 + v, base[2] + 8 + v, 255))
    noise = (np.random.default_rng(9).standard_normal((h // 4, w // 4)) * 6).astype(np.float32)
    nz = np.asarray(Image.fromarray((noise + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32) - 128
    a = np.asarray(im).astype(np.float32); a[..., :3] += nz[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))

def person(d, x, y, s, fill, cup=0.0, hat=False, hood=False, crown=False):
    """simple silhouette seated/standing torso; cup: 0 lowered..1 raised"""
    hr = 17 * s
    d.ellipse((x - hr, y - 95 * s - hr, x + hr, y - 95 * s + hr), fill=fill)
    d.polygon([(x - 34 * s, y), (x - 26 * s, y - 70 * s), (x, y - 78 * s), (x + 26 * s, y - 70 * s), (x + 34 * s, y)], fill=fill)
    if hat:
        d.polygon([(x - 16 * s, y - 105 * s), (x + 16 * s, y - 105 * s), (x + 10 * s, y - 140 * s), (x - 10 * s, y - 140 * s)], fill=fill)
    if crown:
        d.polygon([(x - 18 * s, y - 106 * s), (x - 18 * s, y - 128 * s), (x - 9 * s, y - 116 * s), (x, y - 132 * s), (x + 9 * s, y - 116 * s), (x + 18 * s, y - 128 * s), (x + 18 * s, y - 106 * s)], fill=fill)
    # arm with cup
    sx, sy = x + 22 * s, y - 62 * s
    ang = mix(-0.3, 1.25, cup)
    ex, ey = sx + 34 * s * math.cos(-ang + 0.6), sy - 34 * s * math.sin(ang * 0.8 + 0.2)
    hx, hy = ex + 26 * s * math.cos(-ang), ey - 30 * s * math.sin(ang)
    d.line((sx, sy, ex, ey, hx, hy), fill=fill, width=int(11 * s), joint='curve')
    return hx, hy

def cup_shape(d, x, y, s, fill):
    d.polygon([(x - 12 * s, y - 18 * s), (x + 12 * s, y - 18 * s), (x + 6 * s, y - 2 * s), (x - 6 * s, y - 2 * s)], fill=fill)
    d.line((x, y - 2 * s, x, y + 8 * s), fill=fill, width=max(1, int(3 * s)))
    d.line((x - 7 * s, y + 9 * s, x + 7 * s, y + 9 * s), fill=fill, width=max(1, int(3 * s)))

# ---------- Scene 1 / 3 / 5 wall
WALL = stone_wall(W + 500, H + 500)
WALL_GLOW = radial(W + 500, H + 500, 250, 1350, 900, (230, 170, 80), 120)
WALL.alpha_composite(WALL_GLOW)
WALL.alpha_composite(radial(W + 500, H + 500, (W + 500) / 2, 800, 700, (217, 181, 106), 35))
CANDLE = candelabrum(1.0)

def party_shadows(t, h=700, alpha=110):
    im = blank(W + 600, h); d = ImageDraw.Draw(im)
    for i in range(11):
        x = 40 + i * 110 + 25 * math.sin(i * 1.7)
        cup = 0.5 + 0.5 * math.sin(t * 0.9 + i * 1.3)
        s = 1.6 + 0.3 * math.sin(i * 2.3)
        hx, hy = person(d, x, h, s, (6, 10, 18, alpha), cup=cup)
        cup_shape(d, hx, hy - 6, s, (6, 10, 18, alpha))
    return im.filter(ImageFilter.GaussianBlur(10))

# Aramaic
ARAM = ['מְנֵא', 'מְנֵא', 'תְּקֵל', 'וּפַרְסִין']
LAT = ['MENE,', 'MENE,', 'TEKEL,', 'UPARSIN']

def aram_line(size, fill, gap=46):
    f = F('Frank-700', size)
    ims = [text_img(w, f, fill) for w in ARAM]  # logical words; layout RTL
    tot = sum(i.width for i in ims) + gap * 3
    hh = max(i.height for i in ims)
    pos = []; x = tot
    for im in ims:
        x -= im.width; pos.append(x); x -= gap
    return ims, pos, tot, hh

def wall_writing(progress, size=120, color=GOLDB, glowr=16):
    """returns RGBA of aramaic writing revealed right->left by progress 0..1 and pen x"""
    ims, pos, tot, hh = aram_line(size, col(color))
    pad = 60
    im = blank(tot + pad * 2, hh + pad * 2)
    for w_, x in zip(ims, pos): im.alpha_composite(w_, (x + pad, pad))
    cut = int(pad + tot * (1 - progress))
    a = np.asarray(im).copy(); a[:, :max(0, cut)] = 0
    im = Image.fromarray(a)
    g = glow(im, glowr, 1.6)
    g.alpha_composite(im)
    return g, cut

def hand_img(t, s=1.0):
    """luminous fingers only"""
    w, h = int(340 * SS * s), int(360 * SS * s)
    im = blank(w, h); d = ImageDraw.Draw(im)
    k = SS * s
    fingers = [(-55, 60, 150, -12), (-20, 40, 175, -4), (15, 45, 165, 4), (48, 70, 135, 12)]
    for i, (fx, fy, L, ang) in enumerate(fingers):
        a = math.radians(ang + 3 * math.sin(t * 3 + i))
        bx, by = w / 2 + fx * k, h * 0.78 + fy * k * 0.3
        tx, ty = bx + math.sin(a) * L * k, by - math.cos(a) * L * k
        steps = 14
        for j in range(steps):
            u = j / (steps - 1)
            px, py = mix(bx, tx, u), mix(by, ty, u)
            r = (17 - 3 * u) * k
            al = int(255 * (0.15 + 0.85 * u))
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 228, 160, al))
    # thumb
    bx, by = w / 2 - 80 * k, h * 0.82
    for j in range(10):
        u = j / 9; px, py = bx - 40 * k * u, by - 70 * k * u; r = (16 - 2 * u) * k
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 228, 160, int(255 * (0.1 + 0.8 * u))))
    # fade knuckles bottom
    a = np.asarray(im).astype(np.float32)
    fade = np.clip((np.arange(h) / h - 0.55) / 0.35, 0, 1)[:, None]
    a[..., 3] *= (1 - fade)
    im = Image.fromarray(a.astype(np.uint8)).resize((w // SS, h // SS), Image.LANCZOS)
    g = glow(im, 18 * s, 2.0)
    g = Image.alpha_composite(g, glow(im, 5 * s, 1.0))
    g.alpha_composite(im)
    return g

# ---------- Scene 2 banquet
def column(h, s=1.0, fill=(30, 46, 70, 255), line=GOLD):
    w = int(170 * s); im = blank(w + 40, h); d = ImageDraw.Draw(im)
    c = (w + 40) / 2
    d.rectangle((c - 50 * s, 120 * s, c + 50 * s, h), fill=fill)
    for i in range(-2, 3):
        d.line((c + i * 18 * s, 140 * s, c + i * 18 * s, h), fill=col(line, 90), width=max(1, int(2 * s)))
    # capital: double volutes (babylonian/persian style)
    d.rectangle((c - 90 * s, 70 * s, c + 90 * s, 120 * s), fill=fill, outline=col(line, 200), width=max(1, int(3 * s)))
    for sg in (-1, 1):
        d.ellipse((c + sg * 62 * s - 26 * s, 74 * s, c + sg * 62 * s + 26 * s, 126 * s), outline=col(line, 220), width=max(1, int(3 * s)))
        d.ellipse((c + sg * 62 * s - 10 * s, 90 * s, c + sg * 62 * s + 10 * s, 110 * s), fill=col(line, 200))
    d.rectangle((c - 100 * s, 40 * s, c + 100 * s, 70 * s), fill=fill, outline=col(line, 200), width=max(1, int(3 * s)))
    return im

def winged_lion(s=1.0, c=GOLD):
    w, h = int(360 * s * SS), int(300 * s * SS)
    im = blank(w, h); d = ImageDraw.Draw(im); k = s * SS; lw = max(2, int(4 * k)); cc = col(c, 230)
    # body
    d.rounded_rectangle((70 * k, 150 * k, 290 * k, 220 * k), radius=int(30 * k), outline=cc, width=lw)
    for x in (95, 130, 240, 275):
        d.line((x * k, 215 * k, x * k, 280 * k), fill=cc, width=lw)
    # head (crowned, bearded)
    d.ellipse((260 * k, 95 * k, 330 * k, 165 * k), outline=cc, width=lw)
    d.rectangle((268 * k, 70 * k, 322 * k, 97 * k), outline=cc, width=lw)
    for j in range(4): d.line(((270 + j * 14) * k, 160 * k, (272 + j * 14) * k, 200 * k), fill=cc, width=lw // 2 + 1)
    # wing
    for j in range(5):
        d.arc(((80 + j * 18) * k, (30 + j * 22) * k, (300 - j * 10) * k, (260 - j * 10) * k), 200, 300, fill=cc, width=lw)
    d.line((70 * k, 170 * k, 30 * k, 230 * k), fill=cc, width=lw)
    return im.resize((w // SS, h // SS), Image.LANCZOS)

def banquet_bg():
    bg = grad_bg((10, 18, 32), (22, 34, 54), W + 700, H + 500)
    bg.alpha_composite(radial(W + 700, H + 500, (W + 700) / 2, 700, 900, (217, 160, 80), 70))
    wl = winged_lion(1.3)
    for x in (130, 600, 1070):
        place(bg, wl, x + 160, 700, 1.0, 0.55)
    for x in (-40, 370, 830, 1290, 1700):
        cl = column(1500, 0.95)
        _ac(bg, cl, x, 380)
    # back tables
    d = ImageDraw.Draw(bg)
    for i in range(16):
        x = i * 115 + 20
        hx, hy = person(d, x, 1500, 1.15, (8, 14, 26, 255), cup=0.3 + 0.3 * ((i * 7) % 3))
    d.rectangle((0, 1495, W + 700, 1540), fill=(40, 30, 20, 255))
    d.line((0, 1495, W + 700, 1495), fill=col(GOLD, 200), width=3)
    for x in range(30, W + 700, 70): candle_dot(d, x, 1488)
    return bg.filter(ImageFilter.GaussianBlur(1.8))

def candle_dot(d, x, y):
    d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(240, 180, 90, 60)); d.ellipse((x - 4, y - 8, x + 4, y + 2), fill=(255, 220, 140, 255))

def banquet_mid(t, raise_k):
    im = blank(W + 500, 900); d = ImageDraw.Draw(im)
    for i in range(9):
        x = 40 + i * 175
        cup = raise_k * (0.75 + 0.25 * math.sin(t * 3 + i)) + (1 - raise_k) * (0.25 + 0.15 * math.sin(t * 1.3 + i * 2))
        hx, hy = person(d, x, 640, 2.2, (4, 8, 16, 255), cup=cup)
        cup_shape(d, hx, hy - 8, 2.2, col(GOLDB, 255))
    d.rectangle((0, 630, W + 500, 700), fill=(52, 38, 22, 255))
    d.line((0, 630, W + 500, 630), fill=col(GOLDB, 255), width=4)
    for x in range(60, W + 500, 160):
        d.ellipse((x - 30, 610, x + 30, 632), fill=col(GOLD, 255))
    d.rectangle((0, 700, W + 500, 900), fill=(6, 10, 18, 255))
    return im

def vessels(t):
    im = blank(900, 520); d = ImageDraw.Draw(im)
    def vessel(x, y, s, kind):
        g = col(GOLDB); dk = col(GOLD)
        if kind == 0:  # goblet
            d.polygon([(x - 60 * s, y - 160 * s), (x + 60 * s, y - 160 * s), (x + 35 * s, y - 70 * s), (x - 35 * s, y - 70 * s)], fill=g)
            d.rectangle((x - 8 * s, y - 70 * s, x + 8 * s, y - 15 * s), fill=dk)
            d.ellipse((x - 50 * s, y - 25 * s, x + 50 * s, y), fill=g)
        elif kind == 1:  # jar
            d.ellipse((x - 70 * s, y - 170 * s, x + 70 * s, y - 10 * s), fill=g)
            d.rectangle((x - 30 * s, y - 210 * s, x + 30 * s, y - 150 * s), fill=g)
            d.rectangle((x - 42 * s, y - 220 * s, x + 42 * s, y - 205 * s), fill=dk)
            d.rectangle((x - 40 * s, y - 15 * s, x + 40 * s, y), fill=dk)
        else:  # bowl
            d.chord((x - 90 * s, y - 120 * s, x + 90 * s, y), 0, 180, fill=g)
            d.rectangle((x - 30 * s, y - 8 * s, x + 30 * s, y + 6 * s), fill=dk)
        for j in range(3):
            d.line((x - 30 * s + j * 25 * s, y - 140 * s, x - 36 * s + j * 25 * s, y - 40 * s), fill=(255, 240, 200, 120), width=max(1, int(5 * s)))
    vessel(240, 420, 1.2, 0); vessel(450, 430, 1.4, 1); vessel(670, 420, 1.2, 2)
    out = glow(im, 25, 0.9); out.alpha_composite(im)
    # sparkle sweeping
    sp = blank(900, 520); ds = ImageDraw.Draw(sp)
    for i, (x, y) in enumerate([(220, 270), (470, 230), (690, 340), (430, 380)]):
        k = max(0, math.sin(t * 2.4 + i * 1.6)) ** 6
        r = 40 * k + 1
        ds.polygon([(x, y - r), (x + r * 0.15, y), (x, y + r), (x - r * 0.15, y)], fill=(255, 250, 230, int(255 * k)))
        ds.polygon([(x - r, y), (x, y + r * 0.15), (x + r, y), (x, y - r * 0.15)], fill=(255, 250, 230, int(255 * k)))
    out.alpha_composite(glow(sp, 4, 1.5)); out.alpha_composite(sp)
    return out

def _pill(w, h):
    im = blank(w, h); ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=(6, 10, 18, 200)); return im

def mini_map(t, w=330, h=300):
    im = blank(w, h); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=(236, 226, 200, 235), outline=col(GOLD), width=3)
    river = [(40, 30), (90, 70), (120, 110), (150, 150), (185, 190), (220, 240), (250, 285)]
    d.line(river, fill=(70, 110, 150, 255), width=6, joint='curve')
    tig = [(150, 20), (190, 70), (215, 120), (235, 175), (250, 230), (255, 285)]
    d.line(tig, fill=(70, 110, 150, 160), width=4, joint='curve')
    pul = 0.5 + 0.5 * math.sin(t * 4)
    bx, by = 160, 170
    d.ellipse((bx - 22 - 8 * pul, by - 22 - 8 * pul, bx + 22 + 8 * pul, by + 22 + 8 * pul), fill=(217, 181, 106, 110))
    d.ellipse((bx - 9, by - 9, bx + 9, by + 9), fill=col(GOLD))
    d.text((bx - 140, by - 12), 'BABILONIA', font=F('Cinzel-700', 22), fill=NIGHT)
    d.text((22, 250), 'ÉUFRATES', font=F('Cinzel-500', 17), fill=(70, 110, 150))
    return im

# ---------- Scene 4 throne
def throne_bg():
    bg = grad_bg((10, 16, 30), (26, 38, 60), W + 600, H + 500)
    bg.alpha_composite(radial(W + 600, H + 500, (W + 600) / 2, 900, 800, (217, 170, 90), 60))
    d = ImageDraw.Draw(bg)
    for x in (120, 1500):
        _ac(bg, column(1700, 1.1), x - 100, 250)
    # steps
    for i in range(4):
        y = 1450 + i * 50
        d.rectangle((260 - i * 60, y, W + 340 + i * 60, y + 50), fill=(30 + i * 3, 44 + i * 3, 66 + i * 3, 255), outline=col(GOLD, 150), width=2)
    d.rectangle((0, 1650, W + 600, H + 500), fill=(12, 18, 32, 255))
    return bg

def throne_img():
    im = blank(520, 820); d = ImageDraw.Draw(im)
    d.rectangle((60, 40, 460, 760), fill=(36, 30, 26, 255), outline=col(GOLD), width=6)
    d.polygon([(60, 40), (260, -40 + 60), (460, 40)], fill=col(GOLD))
    d.rectangle((20, 520, 500, 600), fill=(46, 36, 26, 255), outline=col(GOLD), width=5)
    for x in (40, 480): d.rectangle((x - 18, 600, x + 18, 800), fill=col(GOLD))
    return im

def king_img(pale):
    im = blank(400, 560); d = ImageDraw.Draw(im)
    c = mix(np.array((4, 8, 16)), np.array((120, 135, 155)), pale)
    fill = col(c)
    x, y = 200, 480
    # seated body
    d.ellipse((x - 38, y - 330 - 38, x + 38, y - 330 + 38), fill=fill)
    d.polygon([(x - 42, y - 348), (x - 42, y - 400), (x - 22, y - 372), (x, y - 410), (x + 22, y - 372), (x + 42, y - 400), (x + 42, y - 348)], fill=col(GOLDB))
    d.polygon([(x - 90, y - 60), (x - 70, y - 270), (x, y - 290), (x + 70, y - 270), (x + 90, y - 60)], fill=fill)
    d.rectangle((x - 95, y - 80, x + 95, y), fill=fill)
    return im

def sage_img(s=1.0):
    im = blank(int(180 * s), int(420 * s)); d = ImageDraw.Draw(im)
    x = 90 * s; fill = (5, 9, 18, 255)
    d.polygon([(x - 70 * s, 420 * s), (x - 40 * s, 120 * s), (x + 40 * s, 120 * s), (x + 70 * s, 420 * s)], fill=fill)
    return im

def sage_head(s=1.0):
    im = blank(int(120 * s), int(160 * s)); d = ImageDraw.Draw(im); fill = (5, 9, 18, 255)
    x = 60 * s
    d.ellipse((x - 30 * s, 70 * s, x + 30 * s, 130 * s), fill=fill)
    d.polygon([(x - 28 * s, 85 * s), (x + 28 * s, 85 * s), (x + 18 * s, 10 * s), (x - 18 * s, 10 * s)], fill=fill)
    d.polygon([(x - 20 * s, 120 * s), (x + 20 * s, 120 * s), (x, 160 * s)], fill=fill)  # beard
    return im

def elder_img(step):
    im = blank(300, 620); d = ImageDraw.Draw(im)
    fill = (5, 9, 18, 255); x = 150
    d.polygon([(x - 95, 620), (x - 55, 170), (x - 30, 120), (x + 30, 120), (x + 60, 170), (x + 100, 620)], fill=fill)
    d.ellipse((x - 42, 70, x + 42, 160), fill=fill)
    d.chord((x - 62, 60, x + 62, 200), 180, 360, fill=fill)  # hood
    d.polygon([(x - 25, 150), (x + 25, 150), (x, 250)], fill=fill)
    sx = x + 95 + 6 * math.sin(step)
    d.line((sx, 140, sx + 8, 620), fill=col(GOLD), width=8)
    # rim light
    out = blank(300, 620)
    edge = im.filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(edge).copy(); a[..., :3] = GOLDB; a[..., 3] = (a[..., 3] * 0.8).astype(np.uint8)
    out.alpha_composite(Image.fromarray(a), (-4, -3))
    out.alpha_composite(im)
    return out

def goblet_img():
    im = blank(120, 120); d = ImageDraw.Draw(im)
    cup_shape(d, 60, 60, 3.0, col(GOLDB))
    return im

# ---------- balance
def balance_img(tilt, s=1.0, crown_on_left=True, alpha_beam=1.0, reveal=1.0, left_item='crown'):
    w, h = int(900 * SS * s), int(900 * SS * s)
    im = blank(w, h); d = ImageDraw.Draw(im); k = SS * s
    g = col(GOLDB); gd = col(GOLD)
    cx, top = w / 2, 160 * k
    lw = int(7 * k)
    # post and base
    d.line((cx, top, cx, 780 * k), fill=g, width=int(14 * k))
    d.polygon([(cx - 170 * k, 840 * k), (cx + 170 * k, 840 * k), (cx + 90 * k, 780 * k), (cx - 90 * k, 780 * k)], fill=g)
    d.ellipse((cx - 26 * k, top - 26 * k, cx + 26 * k, top + 26 * k), fill=g)
    d.polygon([(cx - 16 * k, top - 20 * k), (cx + 16 * k, top - 20 * k), (cx, top - 90 * k)], fill=g)
    a = math.radians(tilt)  # positive: left side up
    L = 330 * k
    lx, ly = cx - L * math.cos(a), top - L * math.sin(a)
    rx, ry = cx + L * math.cos(a), top + L * math.sin(a)
    d.line((lx, ly, rx, ry), fill=g, width=int(12 * k))
    for (px, py, side) in ((lx, ly, -1), (rx, ry, 1)):
        d.ellipse((px - 12 * k, py - 12 * k, px + 12 * k, py + 12 * k), fill=g)
        pan_y = py + 300 * k
        d.line((px, py, px - 110 * k, pan_y), fill=gd, width=int(4 * k))
        d.line((px, py, px + 110 * k, pan_y), fill=gd, width=int(4 * k))
        d.chord((px - 130 * k, pan_y - 45 * k, px + 130 * k, pan_y + 45 * k), 0, 180, fill=g)
        if side == -1 and left_item == 'crown':
            cxp, cyp = px, pan_y - 8 * k
            d.polygon([(cxp - 50 * k, cyp), (cxp - 50 * k, cyp - 55 * k), (cxp - 25 * k, cyp - 25 * k), (cxp, cyp - 65 * k), (cxp + 25 * k, cyp - 25 * k), (cxp + 50 * k, cyp - 55 * k), (cxp + 50 * k, cyp)], fill=gd)
        if side == 1:
            d.polygon([(px - 60 * k, pan_y - 5 * k), (px + 60 * k, pan_y - 5 * k), (px + 40 * k, pan_y - 70 * k), (px - 40 * k, pan_y - 70 * k)], fill=(120, 96, 60, 255))
    im = im.resize((w // SS, h // SS), Image.LANCZOS)
    if reveal < 1:
        a_ = np.asarray(im).copy(); cut = int(im.height * reveal)
        a_[cut:] = 0
        im = Image.fromarray(a_)
    out = glow(im, 20 * s, 0.9); out.alpha_composite(im)
    return out

def crown_big(split=0.0):
    w, h = 520, 340
    im = blank(w + 400, h + 300)
    def half(side):
        hi = blank(w, h); d = ImageDraw.Draw(hi)
        d.polygon([(40, 300), (40, 90), (130, 190), (260, 40), (390, 190), (480, 90), (480, 300)], fill=col(GOLDB))
        d.rectangle((40, 260, 480, 300), fill=col(GOLD))
        for x in (40, 260, 480): d.ellipse((x - 16, (90 if x != 260 else 40) - 16, x + 16, (90 if x != 260 else 40) + 16), fill=(255, 230, 170, 255))
        a = np.asarray(hi).copy()
        # jagged split line
        for y in range(h):
            cxs = 260 + int(14 * math.sin(y * 0.09))
            if side < 0: a[y, cxs:] = 0
            else: a[y, :cxs] = 0
        return Image.fromarray(a)
    L, R = half(-1), half(1)
    dx = 110 * ease(split); dy = 120 * ease(split) ** 2; rot = 14 * ease(split)
    place(im, L.rotate(rot, Image.BICUBIC, expand=True), im.width / 2 - dx, im.height / 2 + dy)
    place(im, R.rotate(-rot, Image.BICUBIC, expand=True), im.width / 2 + dx, im.height / 2 + dy)
    out = glow(im, 22, 1.0); out.alpha_composite(im)
    return out

# ---------- Map (scene 7)
def parchment(w, h):
    arr = np.zeros((h, w, 4), np.float32); arr[..., :3] = CREAM; arr[..., 3] = 255
    nz = np.random.default_rng(2).standard_normal((h // 8, w // 8)).astype(np.float32)
    nz = np.asarray(Image.fromarray(((nz * 30) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) - 128
    arr[..., 0] += nz * 0.15; arr[..., 1] += nz * 0.15; arr[..., 2] += nz * 0.2 - 6
    y, x = np.mgrid[0:h, 0:w]
    e = np.clip(np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) - 0.6, 0, 1)
    arr[..., :3] -= (e * 60)[..., None] * np.array([0.6, 0.8, 1.2])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')

def map_layer():
    w, h = W + 400, 1300
    im = parchment(w, h); d = ImageDraw.Draw(im)
    ox, oy = 200, 0
    # coast / gulf
    d.polygon([(ox + 600, 1150), (ox + 760, 1040), (ox + 900, 1080), (ox + 1100, 1180), (ox + 1100, 1300), (ox + 560, 1300)], fill=(160, 185, 200, 255))
    eu = [(ox + 40, 160), (ox + 160, 300), (ox + 260, 480), (ox + 360, 640), (ox + 470, 820), (ox + 560, 980), (ox + 640, 1120)]
    ti = [(ox + 330, 120), (ox + 420, 300), (ox + 520, 470), (ox + 610, 650), (ox + 680, 860), (ox + 700, 1060)]
    d.line(eu, fill=(80, 120, 150, 255), width=10, joint='curve')
    d.line(ti, fill=(80, 120, 150, 200), width=8, joint='curve')
    # mountains east (zagros)
    for i in range(9):
        x = ox + 780 + (i % 3) * 70 + i * 8; y = 250 + i * 90
        d.polygon([(x - 40, y + 30), (x, y - 30), (x + 40, y + 30)], outline=col(GOLD, 200), width=4)
    for (txt, x, y, s, c) in (('ÉUFRATES', ox - 10, 380, 30, (70, 110, 150)), ('TIGRIS', ox + 520, 330, 30, (70, 110, 150)),
                              ('MEDIA', ox + 820, 150, 42, NIGHT), ('PERSIA', ox + 870, 960, 42, NIGHT)):
        d.text((x, y), txt, font=F('Cinzel-700', s), fill=c)
    # compass
    cx, cy = ox - 100, 1130
    d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), outline=col(GOLD), width=3)
    d.polygon([(cx, cy - 75), (cx + 12, cy), (cx, cy + 75), (cx - 12, cy)], fill=col(GOLD))
    d.text((cx - 10, cy - 115), 'N', font=F('Cinzel-700', 30), fill=GOLD)
    d.rectangle((6, 6, w - 7, h - 7), outline=col(GOLD), width=4)
    return im

BABX, BABY = 200 + 420, 720  # in map layer coordinates

def banner(t, i, c1, c2):
    im = blank(130, 300); d = ImageDraw.Draw(im)
    d.line((20, 10, 20, 300), fill=col(GOLD), width=7)
    d.ellipse((12, 2, 28, 18), fill=col(GOLDB))
    pts = []
    for j in range(11):
        u = j / 10; x = 24 + u * 95
        wv = 7 * math.sin(t * 5 + u * 5 + i)
        pts.append((x, 30 + wv))
    bot = [(x, y + 110) for x, y in pts[::-1]]
    d.polygon(pts + bot, fill=c1)
    cx = 70; cy = 85 + 7 * math.sin(t * 5 + 2.5 + i)
    if i % 2 == 0:
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=c2, width=5)  # sun disk
        for a in range(0, 360, 45):
            r = math.radians(a); d.line((cx + 26 * math.cos(r), cy + 26 * math.sin(r), cx + 36 * math.cos(r), cy + 36 * math.sin(r)), fill=c2, width=4)
    else:
        d.polygon([(cx - 30, cy), (cx, cy - 22), (cx + 30, cy), (cx, cy + 22)], outline=c2, width=5)
    return im

# ---------- page-turn transition
def page_turn(old, new, k):
    """reveal new from right to left with a curling page edge"""
    if k <= 0: return old
    if k >= 1: return new
    o = np.asarray(old).astype(np.float32); n = np.asarray(new).astype(np.float32)
    x = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(H, dtype=np.float32)[:, None]
    edge = W * (1 - ease(k)) * 1.15 - 60 + 80 * np.sin(y / H * math.pi) * (1 - k)
    m = (x > edge).astype(np.float32)
    out = o * (1 - m[..., None]) + n * m[..., None]
    # curl shading: light back of page strip just left of edge, shadow on new side
    dist = x - edge
    back = np.clip(1 - np.abs(dist + 45) / 45, 0, 1) * (dist < 0)
    shadow = np.clip(1 - dist / 90, 0, 1) * (dist >= 0) * 0.45
    out = out * (1 - shadow[..., None]) * (1 - back[..., None] * 0.6) + np.array([235, 225, 200, 255], np.float32) * (back[..., None] * 0.6)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))

# ------------------------------------------------------------------ text pieces
def word_reveal_block(toks, t, center_y, font, color, gold_set=(), maxw=900, lh=None, align='center', glowc=None):
    """toks: list of (text,start). returns image W x ?; words fade/slide in at their start"""
    lh = lh or int(font.size * 1.18)
    lines = []; cur = []; curw = 0; sp = tw(' ', font)
    for w_, st in toks:
        ww = tw(w_, font)
        if cur and curw + sp + ww > maxw:
            lines.append(cur); cur = []; curw = 0
        cur.append((w_, st, ww)); curw += (sp if curw else 0) + ww
    if cur: lines.append(cur)
    hgt = lh * len(lines) + 40
    im = blank(W, hgt); d = ImageDraw.Draw(im)
    gl = blank(W, hgt); dg = ImageDraw.Draw(gl)
    for li, line in enumerate(lines):
        lw_ = sum(x[2] for x in line) + sp * (len(line) - 1)
        x = (W - lw_) / 2; y = 20 + li * lh
        for w_, st, ww in line:
            k = eout((t - st) / 0.28)
            if k > 0:
                key = w_.strip('.,;:«»¿?¡!…').lower()
                c = GOLDB if key in gold_set else color
                yo = (1 - k) * 18
                d.text((x, y + yo), w_, font=font, fill=col(c, 255 * k))
                if glowc: dg.text((x, y + yo), w_, font=font, fill=col(glowc, 200 * k))
            x += ww + sp
    if glowc:
        g = glow(gl, 12, 1.0); g.alpha_composite(im); im = g
    return im, hgt

def corner_block(lines, alpha=1.0):
    f = F('Cinzel-700', 21)
    ims = [text_img(l, f, col(CORNERC, 255 * alpha)) for l in lines]
    return ims

CORNERS = [
    (0.0, [["DANIEL 5", "BABILONIA", "539 A.C."], ["SERIE", "MISTERIOS", "BÍBLICOS"], ["LA MANO", "EN LA", "PARED"], ["UNA NOCHE", "UN IMPERIO", "CAE"]]),
    (9.4, [["REY", "BELSASAR", "EL BANQUETE"], ["MIL", "PRÍNCIPES", "INVITADOS"], ["VASOS", "DEL", "TEMPLO"], ["DANIEL 5:1-4", "RVR1960", "BABILONIA"]]),
    (21.2, [["DANIEL 5:5", "EN AQUELLA", "MISMA HORA"], ["LOS DEDOS", "DE UNA", "MANO"], ["DELANTE", "DEL", "CANDELERO"], ["PARED", "DEL", "PALACIO"]]),
    (27.4, [["EL REY", "SE PONE", "PÁLIDO"], ["DANIEL 5:6-8", "RVR1960", "BABILONIA"], ["LOS SABIOS", "NO PUEDEN", "LEER"], ["UN", "ANCIANO", "DANIEL"]]),
    (37.2, [["ARAMEO", "MENE TEKEL", "UPARSIN"], ["DANIEL 5:25", "RVR1960", "LA ESCRITURA"], ["PESOS", "Y", "MONEDAS"], ["CUATRO", "PALABRAS", "UNA SENTENCIA"]]),
    (44.2, [["MENE", "TEKEL", "PERES"], ["CONTADO", "PESADO", "DIVIDIDO"], ["DANIEL", "5:26-28", "RVR1960"], ["LA", "BALANZA", "DE DIOS"]]),
    (65.2, [["MEDOS", "Y PERSAS", "NUEVO IMPERIO"], ["DANIEL 5:30-31", "RVR1960", "ESA NOCHE"], ["RÍO", "ÉUFRATES", "BABILONIA"], ["605 A.C.", "539 A.C.", "LÍNEA DE TIEMPO"]]),
    (71.6, [["LO TENÍA", "TODO", "BELSASAR"], ["LA", "BALANZA", "DE DIOS"], ["HALLADO", "FALTO", "DANIEL 5:27"], ["UNA", "LECCIÓN", "ETERNA"]]),
    (76.5, [["TU", "VIDA", "HOY"], ["¿QUÉ", "PESARÍA", "MÁS?"], ["TE LEO", "EN LOS", "COMENTARIOS"], ["DANIEL 5", "VERSÍCULO", "Y CONTEXTO"]]),
    (82.1, [["VERSÍCULO", "Y", "CONTEXTO"], ["SERIE", "MISTERIOS", "BÍBLICOS"], ["DANIEL 5", "BABILONIA", "539 A.C."], ["MEDIA", "HISTORIA", "NO BASTA"]]),
]
_corner_cache = {}
def draw_corners(cv, t, light=False):
    idx = max(i for i, (s, _) in enumerate(CORNERS) if t >= s)
    s0 = CORNERS[idx][0]
    a = ease((t - s0) / 0.6)
    key = (idx, light)
    if key not in _corner_cache:
        c = (154, 128, 80) if light else CORNERC
        f = F('Cinzel-700', 21)
        _corner_cache[key] = [[text_img(l, f, col(c)) for l in blk] for blk in CORNERS[idx][1]]
    blocks = _corner_cache[key]
    m = 52
    for bi, blk in enumerate(blocks):
        for li, im in enumerate(blk):
            if bi == 0: x, y = m, m + li * 28
            elif bi == 1: x, y = W - m - im.width, m + li * 28
            elif bi == 2: x, y = m, H - m - (3 - li) * 28
            else: x, y = W - m - im.width, H - m - (3 - li) * 28
            place(cv, im, x + im.width / 2, y + im.height / 2, 1.0, a * 0.95)

# ---- subtitles
KEY = {'mano', 'daniel', 'contado', 'pesado', 'dividido', 'persia', 'balanza'}
def is_key(i):
    w = words[i][0].strip('.,;:«»¿?¡!…').lower()
    if w in KEY: return True
    ctx = [x[0].strip('.,;:«»¿?¡!…').lower() for x in words]
    if w in ('cuatro', 'palabras') and ctx[i - 1:i + 1] == ['cuatro', 'palabras'] or (w == 'cuatro' and ctx[i + 1] == 'palabras'): return True
    if w == 'palabras' and ctx[i - 1] == 'cuatro': return True
    for j in range(i - 2, i + 1):
        if ctx[j:j + 3] == ['vasos', 'de', 'oro']: return True
    return False

# quote / center-text intervals where subtitles are hidden
NOSUB = [(21.2, 27.4), (37.2, 43.8), (47.2, 61.3), (71.6, 88.2)]
def build_chunks():
    chunks = []; cur = []
    for i, (w, s, e) in enumerate(words):
        cur.append(i)
        txt = ' '.join(words[j][0] for j in cur)
        end_punct = w[-1] in '.,:;?…»' or w.endswith('...')
        nxt_gap = words[i + 1][1] - e if i + 1 < len(words) else 9
        if len(cur) >= 3 or len(txt) > 16 or end_punct or nxt_gap > 0.35:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for ci, c in enumerate(chunks):
        s = words[c[0]][1]
        e = words[c[-1]][2] + 0.25
        if ci + 1 < len(chunks): e = min(e + 0.4, words[chunks[ci + 1][0]][1])
        out.append((s, e, c))
    return out
CHUNKS = build_chunks()

def subtitle(cv, t, light_bg=False):
    for a, b in NOSUB:
        if a <= t < b: return
    for s, e, c in CHUNKS:
        if s - 0.05 <= t < e:
            f = F('Mont-900', 66)
            base = NIGHT if light_bg else WHITE
            parts = []
            for i in c:
                w = words[i][0].replace('«', '').replace('»', '')
                if w in ('...',): continue
                parts.append((w.upper(), GOLDB if not light_bg and is_key(i) else (GOLD if is_key(i) else base), words[i][1]))
            # layout up to 2 lines
            sp = tw(' ', f); tot = sum(tw(p[0], f) for p in parts) + sp * (len(parts) - 1)
            lines = [parts]
            if tot > 920 and len(parts) > 1:
                lines = [parts[:len(parts) // 2 + len(parts) % 2], parts[len(parts) // 2 + len(parts) % 2:]]
            k = eout((t - s) / 0.15)
            sc = 0.9 + 0.1 * k
            y0 = 250
            for li, ln in enumerate(lines):
                lw_ = sum(tw(p[0], f) for p in ln) + sp * (len(ln) - 1)
                img = blank(int(lw_) + 60, 110); d = ImageDraw.Draw(img)
                x = 30
                for txt, cc, st in ln:
                    if light_bg:
                        d.text((x, 15), txt, font=f, fill=col(cc))
                    else:
                        d.text((x, 15), txt, font=f, fill=col(cc), stroke_width=5, stroke_fill=(8, 14, 24, 220))
                    x += tw(txt, f) + sp
                if not light_bg:
                    sh = img.filter(ImageFilter.GaussianBlur(10)); a_ = np.asarray(sh).copy(); a_[..., :3] = 0
                    a_[..., 3] = (a_[..., 3] * 0.7).astype(np.uint8)
                    place(cv, Image.fromarray(a_), W / 2, y0 + li * 82 + 8, sc, k)
                place(cv, img, W / 2, y0 + li * 82, sc, k)
            return

# ------------------------------------------------------------------ cameras
def cam(t, seed, amp=40, z0=1.0, z1=1.08, t0=0, t1=10):
    u = lin(t, t0, t1)
    x = amp * math.sin(t * 0.37 + seed) + amp * 0.5 * math.sin(t * 0.91 + seed * 2)
    y = amp * 0.6 * math.cos(t * 0.29 + seed * 3)
    return (x, y, mix(z0, z1, ease(u)))

# ------------------------------------------------------------------ static scene caches
CACHE = {}
def get(name, fn):
    if name not in CACHE: CACHE[name] = fn()
    return CACHE[name]

def wt(i): return words[i][1]
def find(word, after=0.0):
    for w, s, e in words:
        if s >= after and w.strip('.,;:«»¿?¡!…').lower() == word.lower(): return s
    raise KeyError(word)

def toks_between(t0, t1):
    return [(w, s) for w, s, e in words if t0 <= s < t1]

# ------------------------------------------------------------------ scenes
def scene1(t, tf):
    # tf: time used for animation (freeze)
    cv = blank(); c = cam(tf, 1, 35, 1.0, 1.10, 0, 9)
    cam_layer(cv, WALL, c, 0.5)
    # party shadows at bottom (far)
    ps = party_shadows(tf)
    place(cv, ps, W / 2 - c[0] * 0.3, 1650 - c[1] * 0.3, 1.0, 0.9)
    # candelabrum mid layer
    place(cv, CANDLE, 190 - c[0] * 0.9, 1250 - c[1] * 0.9, 1.0)
    fl = flame_layer(tf)
    place(cv, fl, 190 - c[0] * 0.9, 1250 - 380 + 1 - c[1] * 0.9, 1.0)
    # writing: progress across 0..8.3
    prog = ease(lin(tf, 0.0, 8.3))
    wimg, cut = wall_writing(prog, 90)
    wx, wy = W / 2 - c[0] * 0.6, 640 - c[1] * 0.6
    place(cv, wimg, wx, wy, c[2])
    # hand at pen position
    penx = wx + (cut - wimg.width / 2) * c[2]
    peny = wy + 10 * math.sin(tf * 7) - 20
    if prog < 0.999:
        place(cv, hand_img(tf, 1.0), penx + 40, peny - 120, 1.0, min(1, tf * 3 + 0.6))
    # center text
    if tf >= 1.6:
        k = eout((tf - 1.78) / 0.5)
        t1 = get('s1l1', lambda: glow_text('Una mano escribió', F('Corm-500i', 76), col(CREAM), col(GOLDB), 10, 0.6))
        place(cv, t1, W / 2, 1000 - 15 * (1 - k), 1.0, k)
    if tf >= 4.2:
        k = eout((tf - 4.32) / 0.45)
        t2 = get('s1l2', lambda: glow_text('4 PALABRAS', F('Cinzel-700', 150), col(GOLDB), col(GOLDB), 22, 1.0))
        place(cv, t2, W / 2, 1150, 0.85 + 0.15 * k, k)
    return cv, c

def scene2(t):
    cv = blank(); c = cam(t, 2, 45, 1.0, 1.12, 9.4, 21.2)
    c = (c[0] + mix(-120, 120, lin(t, 9.4, 21.2)), c[1], c[2])
    bg = get('banq', banquet_bg)
    cam_layer(cv, bg, c, 0.5)
    raise_k = ease(lin(t, 18.1, 18.8)) * (1 - 0.2 * ease(lin(t, 20.5, 21.2)))
    mid = banquet_mid(t, raise_k)
    place(cv, mid, W / 2 - c[0] * 1.0, 1530 - c[1] * 1.0, 1.0)
    # vessels foreground from 14.8
    if t >= 14.6:
        k = eout((t - 14.8) / 0.7)
        v = vessels(t)
        place(cv, v, W / 2 - c[0] * 1.4, 1180 + (1 - k) * 80 - c[1] * 1.4, 1.0, k)
        lab = get('lab', lambda: text_img('Del templo de Jerusalén', F('Corm-500i', 46), col(GOLDB)))
        k2 = eout((t - 16.4) / 0.5)
        if k2 > 0:
            ln = blank(lab.width + 40, lab.height + 30); dl = ImageDraw.Draw(ln)
            dl.line((20, lab.height + 18, lab.width + 20, lab.height + 18), fill=col(GOLD), width=2)
            ln.alpha_composite(lab, (20, 0))
            pill = get('pill', lambda: _pill(ln.width + 40, ln.height + 20))
            place(cv, pill, W / 2 - c[0] * 1.4, 1478 - c[1] * 1.4, 1.0, k2)
            place(cv, ln, W / 2 - c[0] * 1.4, 1478 - c[1] * 1.4, 1.0, k2)
    # map card 9.6-17
    km = eout((t - 9.6) / 0.5) * (1 - ease((t - 14.2) / 0.5))
    if km > 0:
        place(cv, mini_map(t), 210, 1330, 0.9 + 0.1 * km, km)
    # title
    if t < 12.0:
        k = eout((t - 9.55) / 0.5) * (1 - ease((t - 11.4) / 0.5))
        tt = get('babtitle', lambda: glow_text('BABILONIA', F('Cinzel-700', 128), col(GOLDB), col(GOLDB), 24, 1.1))
        place(cv, tt, W / 2, 760, 0.92 + 0.08 * k, k)
    if 11.0 <= t < 14.5:
        k = eout((t - 11.0) / 0.5) * (1 - ease((t - 14.0) / 0.4))
        tt = get('belsa', lambda: glow_text('Rey Belsasar', F('Corm-500i', 90), col(CREAM), col(GOLDB), 12, 0.7))
        place(cv, tt, W / 2, 780, 1.0, k)
    if 18.6 <= t:
        k = eout((t - 19.6) / 0.5)
        tt = get('alaban', lambda: glow_text('alaban a sus dioses', F('Corm-500i', 70), col(CREAM), col(GOLDB), 12, 0.6))
        place(cv, tt, W / 2, 760, 1.0, k)
    return cv, c

def scene3(t):
    cv = blank(); c = cam(t, 3, 25, 1.08, 1.32, 21.2, 27.4)
    cam_layer(cv, WALL, c, 0.7)
    place(cv, CANDLE, 150 - c[0] * 1.0, 1330 - c[1] * 1.0, c[2] * 0.95)
    place(cv, flame_layer(t), 150 - c[0], 1330 - 361 * c[2] * 0.95 - c[1], c[2] * 0.95)
    prog = ease(lin(t, 21.4, 27.2))
    wimg, cut = wall_writing(prog, 88)
    wx, wy = W / 2 - c[0] * 0.8, 520 - c[1] * 0.8
    place(cv, wimg, wx, wy, c[2])
    penx = wx + (cut - wimg.width / 2) * c[2]
    if prog < 0.999:
        place(cv, hand_img(t, 1.1), penx + 50, wy - 130 + 8 * math.sin(t * 6), 1.0, 1.0)
    # dark panel for verse
    pn = get('panel', lambda: radial(W, 900, W / 2, 450, 700, (6, 10, 20), 200))
    place(cv, pn, W / 2, 1200)
    toks = toks_between(21.2, 27.4)
    toks = [(w.replace('«', '').replace('»', ''), s) for w, s in toks]
    toks[0] = ('«' + toks[0][0], toks[0][1]); toks[-1] = (toks[-1][0] + '»', toks[-1][1])
    blk, h_ = word_reveal_block(toks, t, 0, F('Corm-700', 80), CREAM, gold_set={'mano', 'dedos'}, maxw=920, glowc=GOLD)
    place(cv, blk, W / 2, 1180)
    k = eout((t - 26.9) / 0.4)
    if k > 0:
        cite = get('c55', lambda: text_img('Daniel 5:5 (RVR1960)', F('Cinzel-700', 40), col(GOLDB)))
        place(cv, cite, W / 2, 1180 + h_ / 2 + 50, 1.0, k)
    return cv, c

def scene4(t):
    cv = blank(); c = cam(t, 4, 35, 1.0, 1.1, 27.4, 37.2)
    bg = get('throneb', throne_bg)
    cam_layer(cv, bg, c, 0.5)
    th = get('throne', throne_img)
    kx = W / 2 - c[0] * 0.9; base_y = 1480 - c[1] * 0.9
    elder_k = lin(t, 34.4, 36.6)
    focus = ease(lin(t, 34.4, 35.5))
    place(cv, th, kx, base_y - 400, 1.0, 1 - 0.4 * focus)
    pale = ease(lin(t, 28.4, 29.4))
    shrink = 1 - 0.18 * ease(lin(t, 28.6, 31.5))
    shake = 4 * math.sin(t * 40) * (lin(t, 29.7, 30.0) * (1 - lin(t, 31.6, 32.0)))
    king = king_img(pale)
    place(cv, king, kx + shake, base_y - 100 - 280 * shrink + 280, shrink, 1 - 0.4 * focus)
    # goblet: in hand then falls & rolls
    gob = get('gob', goblet_img)
    if t < 29.0:
        place(cv, gob, kx + 130, base_y - 330, 1.0)
    else:
        u = t - 29.0
        if u < 0.6:
            gx = kx + 130 + 60 * u; gy = base_y - 330 + 0.5 * 2200 * u * u
            rot = -u * 300
        else:
            v = min(u - 0.6, 3.0); dec = 1 - math.exp(-v * 1.2)
            gx = kx + 166 + 330 * dec; gy = base_y - 330 + 396 + 70; rot = -180 - 360 * dec
            gy = min(gy, base_y + 140)
        place(cv, gob, gx, gy, 1.0, 1.0, rot)
    # sages
    if t >= 32.2:
        k = eout((t - 32.3) / 0.6) * (1 - 0.5 * focus)
        for i, sx in enumerate((-370, -240, 240, 370)):
            body = get('sage', lambda: sage_img(1.0)); hd = get('sageh', lambda: sage_head(1.0))
            x = kx + sx * 1.05 - c[0] * 0.3; y = base_y + 40
            nod = 12 * math.sin((t - 32.3) * 7 + i) * lin(t, 32.3, 32.5) * (1 - lin(t, 34.2, 34.6))
            place(cv, body, x, y - 210, 1.0, k)
            place(cv, hd, x, y - 420 + 20, 1.0, k, nod)
    # elder enters
    if t >= 34.3:
        ex = mix(-200, W / 2 - 230, eout(elder_k))
        el = elder_img(t * 6)
        place(cv, el, ex - c[0] * 1.2, base_y - 160 - c[1] * 1.2 + 6 * abs(math.sin(t * 6)) * (1 - elder_k), 1.15)
    if t >= 36.5:
        k = eout((t - 36.7) / 0.45)
        dn = get('daniel', lambda: glow_text('DANIEL', F('Cinzel-700', 170), col(GOLDB), col(GOLDB), 26, 1.3))
        place(cv, dn, W / 2, 760, 0.8 + 0.2 * k, k)
    # pale label
    if 28.4 <= t < 32.2:
        k = eout((t - 28.6) / 0.4) * (1 - ease((t - 31.8) / 0.4))
        tt = get('palido', lambda: glow_text('pálido', F('Corm-500i', 96), col(CREAM), col(GOLDB), 12, 0.6))
        place(cv, tt, W / 2, 700, 1.0, k)
    if 32.3 <= t < 34.5:
        k = eout((t - 32.4) / 0.4) * (1 - ease((t - 34.1) / 0.4))
        tt = get('nadie', lambda: glow_text('Nadie lo puede leer', F('Corm-500i', 80), col(CREAM), col(GOLDB), 12, 0.6))
        place(cv, tt, W / 2, 700, 1.0, k)
    return cv, c

LATIN_T = None
def scene5(t, tf):
    cv = blank(); c = cam(tf, 5, 22, 1.15, 1.22, 37.2, 44.2)
    cam_layer(cv, WALL, c, 0.6)
    pn = get('panel5', lambda: radial(W, 1300, W / 2, 650, 900, (6, 10, 20), 170))
    place(cv, pn, W / 2, 900)
    # verse intro line
    vt = [(w.replace('«', ''), s) for w, s in toks_between(37.2, 39.0)]
    vt[0] = ('«' + vt[0][0], vt[0][1])
    blk, h_ = word_reveal_block(vt, tf, 0, F('Corm-700', 78), CREAM, maxw=950)
    place(cv, blk, W / 2, 560)
    # aramaic letters lighting one by one (right to left)
    ims, pos, tot, hh = get('aram150', lambda: aram_line(104, col(GOLDB), 44))
    ims_dim, _, _, _ = get('aram150d', lambda: aram_line(104, (90, 80, 60, 255), 44))
    pad = 70
    layer = blank(tot + pad * 2, hh + pad * 2)
    # letter count per word (base letters)
    counts = [3, 3, 3, 6]; order = 0
    starts = 37.9; per = 0.11
    lat_times = [39.58, 40.08, 40.76, 41.26]
    for wi, (wimg, x) in enumerate(zip(ims, pos)):
        n = counts[wi]
        # reveal from right side of the word progressively
        k_letters = min(n, max(0, (tf - starts) / per - order))
        order += n
        frac = k_letters / n
        layer.alpha_composite(ims_dim[wi], (x + pad, pad))
        if frac > 0:
            a = np.asarray(wimg).copy(); cut = int(wimg.width * (1 - frac)); a[:, :cut] = 0
            layer.alpha_composite(Image.fromarray(a), (x + pad, pad))
    # morph out as latin appears
    g = glow(layer, 18, 1.5); g.alpha_composite(layer)
    fade_aram = 1 - 0.55 * ease(lin(tf, 39.5, 41.8))
    place(cv, g, W / 2 - c[0] * 0.2, 800, 1.0, fade_aram)
    # latin line
    f = F('Cinzel-700', 66)
    sp = tw(' ', f); widths = [tw(w, f) for w in LAT]; tot2 = sum(widths) + sp * 3
    x = (W - tot2) / 2
    for i, w in enumerate(LAT):
        k = eout((tf - lat_times[i] + 0.05) / 0.35)
        if k > 0:
            im = get('lat' + str(i), lambda w=w: glow_text(w, f, col(GOLDB), col(GOLDB), 16, 1.2))
            # flash arc from aramaic word
            ax = W / 2 + (pos[i] + ims[i].width / 2 - tot / 2)
            tx_ = x + widths[i] / 2
            u = eout((tf - lat_times[i]) / 0.3)
            px = mix(ax, tx_, u); py = mix(800, 1010, u) - 60 * math.sin(u * math.pi)
            if u < 1:
                fl = get('flare', lambda: glow(text_img('•', F('Mont-900', 60), col((255, 240, 200))), 10, 2))
                place(cv, fl, px, py, 1.5, 1 - u)
            place(cv, im, tx_, 1010 + (1 - k) * 30, 0.8 + 0.2 * k, k)
        x += widths[i] + sp
    k = eout((tf - 41.9) / 0.4)
    if k > 0:
        pr = get('pron', lambda: text_img('MÉ-ne, MÉ-ne, TÉ-kel, u-far-SÍN', F('Mont-600', 44), col(CREAM)))
        place(cv, pr, W / 2, 1120, 1.0, k * 0.9)
    k = eout((tf - 42.3) / 0.4)
    if k > 0:
        ct = get('c525', lambda: text_img('Daniel 5:25 (RVR1960)', F('Cinzel-700', 42), col(GOLDB)))
        place(cv, ct, W / 2, 1210, 1.0, k)
    return cv, c

def dark_bg():
    bg = grad_bg((8, 14, 26), (18, 30, 50), W + 400, H + 400)
    bg.alpha_composite(radial(W + 400, H + 400, (W + 400) / 2, 600, 1000, (217, 170, 90), 55))
    # faint stone pattern
    s = stone_wall(W + 400, H + 400, (12, 22, 38))
    s = with_alpha(s, 0.35); bg.alpha_composite(s)
    return bg

def card(title, body_toks, cite, t, t0, title_gold_word):
    f1 = F('Cinzel-700', 84); f2 = F('Corm-700', 70)
    im = blank(W, 560)
    ti = get('ct' + title, lambda: glow_text(title, f1, col(GOLDB), col(GOLDB), 14, 1.0))
    place(im, ti, W / 2, 90)
    blk, h_ = word_reveal_block(body_toks, t, 0, f2, CREAM, gold_set=(title_gold_word,), maxw=900)
    place(im, blk, W / 2, 200 + h_ / 2)
    k = eout((t - (body_toks[-1][1] + 0.3)) / 0.4)
    if k > 0:
        ci = get('ci' + cite, lambda: text_img(cite, F('Cinzel-700', 40), col(GOLDB)))
        place(im, ci, W / 2, 230 + h_ + 20, 1.0, k)
    return im

def scene6(t):
    cv = blank(); c = cam(t, 6, 30, 1.0, 1.08, 44.2, 65.2)
    bg = get('dark', dark_bg)
    cam_layer(cv, bg, c, 0.5)
    # balance
    rev = ease(lin(t, 44.3, 45.6))
    tilt = 0.0
    tilt += 2.5 * math.sin(t * 1.3) * (1 - lin(t, 53.6, 54.1))
    slam = lin(t, 54.1, 54.35)
    over = math.sin(lin(t, 54.35, 55.6) * math.pi * 3) * 3 * (1 - lin(t, 54.35, 55.6))
    tilt += 24 * ease(slam) + (over if t > 54.35 else 0)
    bal_y = 1390
    dim = 1 - 0.6 * ease(lin(t, 56.2, 56.7)) * (1 - ease(lin(t, 61.2, 61.7))) - 0.35 * lin(t, 61.4, 62.0)
    bi = balance_img(tilt, 1.0, reveal=rev)
    place(cv, bi, W / 2 - c[0] * 1.0, bal_y - c[1] * 1.0, 1.0, dim)
    # intro labels (pesos y monedas)
    if 44.2 <= t < 47.3:
        k = eout((t - 45.6) / 0.5) * (1 - ease((t - 46.9) / 0.35))
        tt = get('pesos', lambda: glow_text('pesos y monedas', F('Corm-500i', 84), col(CREAM), col(GOLDB), 12, 0.6))
        place(cv, tt, W / 2, 640, 1.0, k)
        k2 = eout((t - 44.4) / 0.4) * (1 - ease((t - 46.9) / 0.35))
        tt2 = get('arameas', lambda: glow_text('PALABRAS ARAMEAS', F('Cinzel-700', 70), col(GOLDB), col(GOLDB), 14, 1.0))
        place(cv, tt2, W / 2, 520, 1.0, k2)
    cards = [
        (47.24, 51.4, 'MENE = contado', toks_between(48.7, 51.0), 'Daniel 5:26', 'contado'),
        (51.4, 56.25, 'TEKEL = pesado', toks_between(53.0, 56.0), 'Daniel 5:27', 'pesado'),
        (56.25, 61.45, 'PERES = dividido', toks_between(57.45, 61.0), 'Daniel 5:28', 'dividido'),
    ]
    for (a, b, title, bt, ci, gw) in cards:
        if a - 0.01 <= t < b + 0.4:
            kin = eout((t - a) / 0.35); kout = ease((t - b) / 0.35)
            im = card(title, bt, ci + ' (RVR1960)', t, a, gw)
            place(cv, im, W / 2 + (1 - kin) * 300 - kout * 400, 620, 1.0, kin * (1 - kout))
    # crown split for PERES (shown above balance between cards and balance)
    if 56.3 <= t < 61.8:
        k = eout((t - 56.4) / 0.4) * (1 - ease((t - 61.3) / 0.4))
        cr = crown_big(lin(t, 58.84, 59.6))
        place(cv, cr, W / 2 - c[0] * 1.1, 1180 - c[1] * 1.1, 0.6, k)
    # PERES / PERSIA
    if t >= 61.5:
        k1 = eout((t - 61.6) / 0.4)
        k2 = eout((t - 64.28) / 0.4)
        gl = lin(t, 64.5, 64.9)
        f = F('Cinzel-700', 150)
        def word_im(w, common, gk):
            ws = [tw(ch, f) for ch in w]; tot = sum(ws) + 12 * (len(w) - 1)
            im = blank(int(tot) + 120, 260); d = ImageDraw.Draw(im); gl_ = blank(im.width, 260); dg = ImageDraw.Draw(gl_)
            x = 60
            for i, ch in enumerate(w):
                cc = mix(np.array(CREAM), np.array((255, 214, 120)), gk) if i in common else np.array(CREAM) * (1 - 0.35 * gk)
                d.text((x, 40), ch, font=f, fill=col(cc))
                if i in common and gk > 0: dg.text((x, 40), ch, font=f, fill=col(GOLDB, 255 * gk))
                x += ws[i] + 12
            g = glow(gl_, 20, 1.8); g.alpha_composite(im); return g
        place(cv, word_im('PERES', {0, 1, 2, 4}, gl), W / 2, 560, 1.0, k1)
        if k2 > 0:
            place(cv, word_im('PERSIA', {0, 1, 2, 3}, gl), W / 2, 900 + (1 - k2) * 40, 1.0, k2)
        if t > 62.5:
            k3 = eout((t - 62.6) / 0.4)
            sw = get('suena', lambda: text_img('suena casi igual', F('Corm-500i', 60), col(GOLDB)))
            place(cv, sw, W / 2, 735, 1.0, k3 * (1 - k2 * 0.0))
    return cv, c

def scene7(t):
    cv = blank(); c = cam(t, 7, 25, 1.0, 1.12, 65.2, 71.6)
    bg = get('parch', lambda: parchment(W + 400, H + 400))
    cam_layer(cv, bg, c, 0.4)
    mp = get('map', map_layer)
    mx, my = W / 2 - c[0] * 0.8, 790 - c[1] * 0.8
    m2 = mp.copy() if False else None
    place(cv, mp, mx, my, 0.68 * c[2])
    sc = 0.68 * c[2]
    def mpt(px, py): return mx + (px - mp.width / 2) * sc, my + (py - mp.height / 2) * sc
    bx, by = mpt(BABX, BABY)
    pul = 0.5 + 0.5 * math.sin(t * 5)
    dot = blank(200, 200); dd = ImageDraw.Draw(dot)
    dd.ellipse((100 - 40 - 20 * pul, 100 - 40 - 20 * pul, 100 + 40 + 20 * pul, 100 + 40 + 20 * pul), fill=(217, 181, 106, 120))
    dd.ellipse((84, 84, 116, 116), fill=col(GOLD)); dd.ellipse((92, 92, 108, 108), fill=col(CREAM))
    place(cv, glow(dot, 8, 1.0), bx, by); place(cv, dot, bx, by)
    lb = get('blab', lambda: text_img('BABILONIA', F('Cinzel-700', 44), col(NIGHT)))
    place(cv, lb, bx - 170, by - 60)
    # banners from east
    adv = eout(lin(t, 65.4, 68.6))
    cols = [((128, 40, 50, 255), col(GOLDB)), ((40, 70, 120, 255), col(GOLDB)), ((128, 40, 50, 255), col(GOLDB)), ((40, 70, 120, 255), col(GOLDB)), ((128, 40, 50, 255), col(GOLDB))]
    for i in range(5):
        sx, sy = mpt(1500, 380 + i * 150)
        ex_, ey_ = mpt(BABX + 230 + (i % 2) * 70, BABY - 260 + i * 110)
        px = mix(sx, ex_, adv); py = mix(sy, ey_, adv)
        place(cv, banner(t, i, *cols[i]), px, py, 0.8)
    # arrow trail
    if adv > 0.05:
        tr = blank(W, H); dtr = ImageDraw.Draw(tr)
        sx, sy = mpt(1500, 700); ex_, ey_ = mpt(BABX + 160, BABY)
        px, py = mix(sx, ex_, adv), mix(sy, ey_, adv)
        for j in range(30):
            u = j / 30
            if u > adv: break
            qx, qy = mix(sx, ex_, u), mix(sy, ey_, u)
            dtr.ellipse((qx - 5, qy - 5, qx + 5, qy + 5), fill=col(GOLD, 200))
        cv.alpha_composite(tr)
    lbm = get('mp', lambda: text_img('MEDOS Y PERSAS', F('Cinzel-700', 40), (128, 40, 50, 255)))
    place(cv, lbm, mpt(1120, 60)[0], mpt(1120, 60)[1], 1.0, eout((t - 65.6) / 0.4))
    # timeline
    ty = 1560
    tl = blank(W, 360); d = ImageDraw.Draw(tl)
    x0, x1 = 170, 910
    d.line((x0, 120, x1, 120), fill=col(GOLD, 120), width=6)
    prog = ease(lin(t, 66.4, 69.2))
    d.line((x0, 120, mix(x0, x1, prog), 120), fill=col(GOLD), width=8)
    k605 = eout((t - 66.2) / 0.4); k539 = eout((t - 69.1) / 0.4)
    for x, k, yr, lab in ((x0, k605, '605 a.C.', 'Daniel llega\na Babilonia'), (x1, k539, '539 a.C.', 'Cae\nBabilonia')):
        r = 18 + 8 * k
        d.ellipse((x - r, 120 - r, x + r, 120 + r), fill=col(GOLD, 120 + 135 * k), outline=col(NIGHT), width=3)
        f1 = F('Cinzel-700', 46); f2 = F('Mont-600', 32)
        w1 = tw(yr, f1)
        d.text((x - w1 / 2, 20), yr, font=f1, fill=col(NIGHT, 90 + 165 * k))
        for li, ln in enumerate(lab.split('\n')):
            w2 = tw(ln, f2)
            d.text((x - w2 / 2, 165 + li * 40), ln, font=f2, fill=col(NIGHT, 60 + 195 * k))
    tl = glow(tl, 3, 0.4).copy() if False else tl
    place(cv, tl, W / 2, ty)
    # daniel 5:31
    k = eout((t - 67.6) / 0.5)
    if k > 0:
        dt = get('d531', lambda: text_img('Daniel 5:31: «Y Darío de Media tomó el reino»', F('Corm-500i', 46), col(GOLD)))
        place(cv, dt, W / 2, 1335, 1.0, k)
    return cv, c

def scene8(t):
    cv = blank(); c = cam(t, 8, 20, 1.04, 1.12, 71.6, 76.5)
    bg = get('dark', dark_bg)
    cam_layer(cv, bg, c, 0.5)
    # light cone from above
    cone = get('cone', lambda: glow(_cone(), 40, 1.0))
    place(cv, cone, W / 2 - c[0] * 0.8, 820 - c[1] * 0.8, 1.0, 0.9 + 0.1 * math.sin(t * 2))
    tilt = 24 + 1.5 * math.sin(t * 1.2)
    bi = balance_img(tilt, 1.0)
    place(cv, bi, W / 2 - c[0], 1330 - c[1], 1.0)
    k = eout((t - 71.74) / 0.5)
    l1 = get('l8a', lambda: glow_text('Lo tenía todo…', F('Corm-500i', 88), col(CREAM), col(GOLDB), 10, 0.6))
    place(cv, l1, W / 2, 560, 1.0, k)
    toks = [('pero', 73.52), ('le', 74.94), ('faltó', 75.4), ('peso', 75.8)]
    blk, h_ = word_reveal_block(toks, t, 0, F('Cinzel-700', 96), GOLDB, maxw=1000, glowc=GOLDB)
    place(cv, blk, W / 2, 700)
    return cv, c

def _cone():
    im = blank(1100, 1500); d = ImageDraw.Draw(im)
    d.polygon([(470, 0), (630, 0), (1000, 1500), (100, 1500)], fill=(240, 200, 120, 70))
    return im

def scene9(t):
    cv = blank(); c = cam(t, 9, 25, 1.0, 1.08, 76.5, 82.1)
    bg = get('dark', dark_bg)
    cam_layer(cv, bg, c, 0.5)
    tilt = 6 * math.sin(t * 1.4)
    bi = balance_img(tilt, 0.9)
    place(cv, bi, W / 2 - c[0], 1470 - c[1], 1.0, 0.55)
    toks = [(w, s) for w, s in toks_between(77.2, 80.9)]
    toks = [('Si' if w == 'si' else w, s) for w, s in toks]
    toks = [(w.replace('hoy,', 'hoy…'), s) for w, s in toks]
    blk, h_ = word_reveal_block(toks, t, 0, F('Corm-700', 104), CREAM, gold_set={'balanza', 'pesaría'}, maxw=960, glowc=GOLD)
    place(cv, blk, W / 2, 760)
    k = eout((t - 80.98) / 0.45)
    if k > 0:
        tl = get('teleo', lambda: glow_text('Te leo en los comentarios', F('Mont-600', 54), col(GOLDB), col(GOLDB), 10, 0.6))
        place(cv, tl, W / 2, 760 + h_ / 2 + 80 + (1 - k) * 20, 1.0, k)
    return cv, c

def book_lines():
    im = blank(560 * SS, 300 * SS); d = ImageDraw.Draw(im); k = SS
    g = col(GOLD); lw = 6 * k
    d.arc((20 * k, 40 * k, 540 * k, 420 * k), 200, 270, fill=g, width=lw)
    d.line((280 * k, 40 * k, 280 * k, 280 * k), fill=g, width=lw)
    d.arc((20 * k, 20 * k, 280 * k, 120 * k), 180, 360, fill=g, width=lw)
    d.arc((280 * k, 20 * k, 540 * k, 120 * k), 180, 360, fill=g, width=lw)
    d.line((20 * k, 70 * k, 20 * k, 250 * k), fill=g, width=lw); d.line((540 * k, 70 * k, 540 * k, 250 * k), fill=g, width=lw)
    d.arc((20 * k, 220 * k, 280 * k, 320 * k), 180, 360, fill=g, width=lw)
    d.arc((280 * k, 220 * k, 540 * k, 320 * k), 180, 360, fill=g, width=lw)
    d.polygon([(380 * k, 30 * k), (420 * k, 30 * k), (420 * k, 130 * k), (400 * k, 112 * k), (380 * k, 130 * k)], outline=g, width=lw)
    return im.resize((560, 300), Image.LANCZOS)

def scene10(t, line):
    cv = blank(); c = cam(t, 10, 18, 1.0, 1.06, 82.1, 88.1)
    bg = get('parch10', lambda: parchment(W + 400, H + 400))
    cam_layer(cv, bg, c, 0.4)
    bk = get('book', book_lines)
    place(cv, bk, W / 2 - c[0] * 0.8, 640 - c[1] * 0.8, 0.85)
    if line == 1:
        toks = toks_between(82.1, 84.4)
        blk, h_ = word_reveal_block(toks, t, 0, F('Corm-700', 100), NIGHT, gold_set={'versículo', 'contexto'}, maxw=900)
    else:
        toks = toks_between(84.4, 88.1)
        toks = [(w if w != 'contexto' else 'contexto…', s) for w, s in toks]
        blk, h_ = word_reveal_block(toks, t, 0, F('Corm-700', 92), NIGHT, gold_set={'media', 'historia', 'contexto…'}, maxw=920)
    place(cv, blk, W / 2 - c[0] * 1.0, 1080 - c[1] * 1.0)
    return cv, c

# ------------------------------------------------------------------ frame compositor
SCENES = [(0, 9.4, 'dark'), (9.4, 21.2, 'dark'), (21.2, 27.4, 'dark'), (27.4, 37.2, 'dark'), (37.2, 44.2, 'dark'),
          (44.2, 65.2, 'dark'), (65.2, 71.6, 'light'), (71.6, 76.5, 'dark'), (76.5, 82.1, 'dark'), (82.1, 84.4, 'light'), (84.4, 99, 'light')]
PAGE_T = {9.4: 'fade', 21.2: 'page', 27.4: 'page', 37.2: 'page', 44.2: 'page', 65.2: 'page', 71.6: 'page', 76.5: 'fade', 82.1: 'page', 84.4: 'page'}

def render_scene(i, t):
    if i == 0:
        tf = t
        if 8.42 <= t < 8.72: tf = 8.42
        return scene1(t, tf)
    if i == 1: return scene2(t)
    if i == 2: return scene3(t)
    if i == 3: return scene4(t)
    if i == 4:
        tf = t
        if 37.62 <= t < 37.92: tf = 37.62
        return scene5(t, tf)
    if i == 5: return scene6(t)
    if i == 6: return scene7(t)
    if i == 7: return scene8(t)
    if i == 8: return scene9(t)
    if i == 9: return scene10(t, 1)
    return scene10(t, 2)

def full_scene(i, t):
    """scene + bigword + rays + dust + corners, before grade"""
    cv, c = render_scene(i, t)
    light = SCENES[i][2] == 'light'
    frozen = (8.42 <= t < 8.72) or (37.62 <= t < 37.92)
    tt = 8.42 if 8.42 <= t < 8.72 else (37.62 if 37.62 <= t < 37.92 else t)
    # big blurred word behind (draw beneath: composite onto a base)
    word = 'MENE' if t < 44.2 else 'BALANZA'
    base = blank(); bw = BIG[word]
    sc = (W * 1.25) / bw.width if word == 'BALANZA' else (W * 1.1) / bw.width
    place(base, bw, W / 2 - c[0] * 0.2 + 30 * math.sin(tt * 0.2), 980 - c[1] * 0.2, sc * (1 + 0.03 * math.sin(tt * 0.3)), 0.10 if not light else 0.08)
    # put the big word over background but under content: approximate by blending on top with low alpha
    cv.alpha_composite(base)
    # rays
    place(cv, RAYS, W / 2 + 120 * math.sin(tt * 0.15) - c[0] * 0.3, H / 2 - c[1] * 0.3, 1.0, 0.55 if light else 0.85)
    draw_dust(cv, tt, c, 0.6 if light else 1.0)
    return cv, light

def grade(cv, t, light):
    a = np.asarray(cv.convert('RGB')).astype(np.float32)
    a *= VIG
    a += GRAIN[(int(t * FPS) // 2) % 6][..., None] * 0.12
    return a

def frame(n):
    t = n / FPS
    i = max(k for k, s in enumerate(SCENES) if t >= s[0])
    cv, light = full_scene(i, t)
    # transition from previous scene
    s0 = SCENES[i][0]
    if i > 0 and t - s0 < 0.5:
        k = (t - s0) / 0.5
        typ = PAGE_T.get(s0, 'fade')
        prev, _ = full_scene(i - 1, s0 - 1 / FPS)
        if typ == 'page':
            cv = page_turn(prev, cv, k)
        else:
            if s0 == 9.4:
                pass  # coming from black (scene1 ends dark)
            else:
                cv = Image.blend(prev, cv, ease(k))
    a = grade(cv, t, light)
    # scene 1 freeze darkening
    if 8.42 <= t < 9.4:
        if t < 8.72: a = a * 0.8 + 255 * 0.08 * (1 - (t - 8.42) / 0.3)
        else: a *= 1 - 0.92 * ease((t - 8.72) / 0.6)
    if 9.4 <= t < 9.9: a *= 0.08 + 0.92 * ease((t - 9.4) / 0.5)
    # scene 5 freeze flash
    if 37.62 <= t < 38.1:
        k = 1 - (t - 37.62) / 0.48
        a = a * (1 - 0.35 * k) + np.array([217, 181, 106]) * 0.25 * k
    # final fade into cream for the closing clip
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    img = img.convert('RGBA')
    draw_corners(img, t, light)
    subtitle(img, t, light)
    if t > VDUR - 0.35:
        k = ease((t - (VDUR - 0.35)) / 0.35)
        img = Image.blend(img, Image.new('RGBA', (W, H), col(CREAM)), k)
    return img.convert('RGB')

if __name__ == '__main__':
    import subprocess
    a, b = int(sys.argv[1]), int(sys.argv[2])
    outdir = sys.argv[3]
    if len(sys.argv) > 4 and sys.argv[4] == 'png':
        for n in range(a, b):
            frame(n).save(f'{outdir}/f{n:05d}.png')
    else:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', f'{outdir}/part_{a:05d}.mp4'], stdin=subprocess.PIPE)
        for n in range(a, b):
            p.stdin.write(frame(n).tobytes())
        p.stdin.close(); p.wait()
