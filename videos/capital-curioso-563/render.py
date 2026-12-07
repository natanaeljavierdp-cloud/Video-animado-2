import json, math, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy import ndimage

S = '/tmp/claude-0/s/503159345244/scratchpad'
Image.MAX_IMAGE_PIXELS = None
W, H, FPS = 1080, 1920, 30
DUR = 61.39
NF = int(round(DUR * FPS))
FX, FY = 470, 1000  # default focus point on screen (right margin kept free)

RED = (214, 40, 40)
NAVY = (11, 31, 58)
WHITE = (255, 255, 255)
GRAYB = (150, 165, 180)

FB = '/usr/share/fonts/opentype/inter/'
_fc = {}
def font(w, size):
    k = (w, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FB + {'b': 'Inter-Bold.otf', 'xb': 'Inter-ExtraBold.otf', 'k': 'Inter-Black.otf', 'm': 'Inter-Medium.otf', 's': 'Inter-SemiBold.otf'}[w], size)
    return _fc[k]

# ---------------------------------------------------------------- projection
def mx(lon): return (lon + 180.0) / 360.0
def my(lat):
    return (1 - math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) / math.pi) / 2

# ---------------------------------------------------------------- textures
TEX = []
for n in ['L0', 'L1', 'L2']:
    meta = json.load(open(f'{S}/w/tex_{n}.json'))
    im = Image.open(f'{S}/w/tex_{n}.png').convert('RGB')
    im.load()
    TEX.append((meta, im))
OCEAN = (5, 13, 17)

def render_tex(level, cx, cy, z, rot, fx, fy):
    meta, im = TEX[level]
    tz = meta['tz']
    # screen (u,v) -> world: wx = cx + ((u-fx)cos + (v-fy)sin)/z ...
    c, s = math.cos(rot), math.sin(rot)
    k = tz / z
    # tex px = (wx - x0)*tz
    a = c * k; b = s * k
    d = -s * k; e = c * k
    ox = (cx - meta['x0']) * tz - a * fx - b * fy
    oy = (cy - meta['y0']) * tz - d * fx - e * fy
    return im.transform((W, H), Image.AFFINE, (a, b, ox, d, e, oy), resample=Image.BILINEAR, fillcolor=OCEAN)

def view_inside(level, cx, cy, z, fx, fy):
    meta = TEX[level][0]
    r = math.hypot(max(fx, W - fx), max(fy, H - fy)) / z
    return (cx - r > meta['x0'] and cx + r < meta['x1'] and cy - r > meta['y0'] and cy + r < meta['y1'])

def base_map(cx, cy, z, rot, fx, fy):
    # choose level blend
    cand = []
    for L, (lo, hi) in [(1, (8500, 13000)), (2, (55000, 80000))]:
        if view_inside(L, cx, cy, z, fx, fy):
            cand.append((L, lo, hi))
    lev, w2 = 0, 0.0
    img = None
    best = 0; bw = 1.0; prev = 0
    for L, lo, hi in cand:
        if z >= lo:
            prev = best; best = L
            bw = min(1.0, (z - lo) / (hi - lo))
    if best == 0:
        return render_tex(0, cx, cy, z, rot, fx, fy)
    top = render_tex(best, cx, cy, z, rot, fx, fy)
    if bw >= 1.0:
        return top
    low = render_tex(prev, cx, cy, z, rot, fx, fy)
    return Image.blend(low, top, bw)

# ---------------------------------------------------------------- geo features
def load_geo():
    d = json.load(open(f'{S}/geo/ne_10m.geojson'))
    out = {}
    for f in d['features']:
        a3 = f['properties'].get('ADM0_A3')
        if a3 in ('SLV', 'GTM', 'HND', 'HTI'):
            g = f['geometry']
            polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            rings = []
            for p in polys:
                ring = np.array(p[0], np.float64)
                if len(ring) < 8 and a3 != 'SLV':
                    continue
                wx = (ring[:, 0] + 180) / 360
                wy = (1 - np.log(np.tan(np.pi / 4 + np.radians(ring[:, 1]) / 2)) / np.pi) / 2
                rings.append(np.stack([wx, wy], 1))
            out[a3] = rings
    return out
GEO = load_geo()

class Cam:
    def __init__(s, cx, cy, z, rot, fx, fy):
        s.cx, s.cy, s.z, s.rot, s.fx, s.fy = cx, cy, z, rot, fx, fy
        s.c, s.s = math.cos(rot), math.sin(rot)
    def pts(s, arr):
        dx = (arr[:, 0] - s.cx) * s.z; dy = (arr[:, 1] - s.cy) * s.z
        u = s.c * dx - s.s * dy + s.fx
        v = s.s * dx + s.c * dy + s.fy
        return np.stack([u, v], 1)
    def ll(s, lon, lat):
        p = s.pts(np.array([[mx(lon), my(lat)]]))[0]
        return float(p[0]), float(p[1])

def country_mask(cam, a3, scale=1):
    m = Image.new('L', (W // scale, H // scale), 0)
    d = ImageDraw.Draw(m)
    for r in GEO[a3]:
        p = cam.pts(r) / scale
        if p[:, 0].max() < -50 or p[:, 0].min() > W / scale + 50 or p[:, 1].max() < -50 or p[:, 1].min() > H / scale + 50:
            continue
        d.polygon([tuple(x) for x in p], fill=255)
    return m

def tint_country(base, cam, a3, color, alpha, glow=0.0, extrude=0, edge=None):
    if alpha <= 0.01:
        return base
    m = country_mask(cam, a3)
    if m.getbbox() is None:
        return base
    arr = np.asarray(base).astype(np.float32)
    lum = arr.mean(2, keepdims=True) / 255.0
    ma = np.asarray(m).astype(np.float32)[..., None] / 255.0 * alpha
    col = np.array(color, np.float32)
    if extrude:
        sh = ndimage.shift(ma[..., 0], (extrude, 0), order=0)[..., None]
        sh = np.clip(sh - ma, 0, 1)
        arr = arr * (1 - sh * 0.85) + (col * 0.28) * sh * 0.85
    tinted = col * (0.42 + 1.25 * lum)
    arr = arr * (1 - ma) + tinted * ma
    if glow > 0:
        small = m.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9))
        g = np.asarray(small.resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255.0
        arr = arr + col * g * glow * alpha * 0.55
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if edge:
        d = ImageDraw.Draw(out)
        for r in GEO[a3]:
            p = cam.pts(r)
            d.line([tuple(x) for x in p] + [tuple(p[0])], fill=edge, width=2)
    return out

def dashed_outline(draw, cam, a3, t, color=(255, 255, 255, 230), dash=14, gap=10, width=3, prog=1.0):
    for r in GEO[a3]:
        p = cam.pts(r)
        if len(p) < 20: continue
        seg = np.diff(p, axis=0)
        L = np.hypot(seg[:, 0], seg[:, 1])
        cum = np.concatenate([[0], np.cumsum(L)])
        tot = cum[-1] * prog
        period = dash + gap
        off = (t * 40) % period
        s0 = -off
        while s0 < tot:
            a, b = max(0, s0), min(tot, s0 + dash)
            if b > a:
                pa = np.interp(a, cum, p[:, 0]), np.interp(a, cum, p[:, 1])
                pb = np.interp(b, cum, p[:, 0]), np.interp(b, cum, p[:, 1])
                draw.line([pa, pb], fill=color, width=width)
            s0 += period

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def prog(t, t0, d): return clamp((t - t0) / d)
def env(t, t0, t1, fi=0.35, fo=0.35):
    return clamp((t - t0) / fi) * clamp((t1 - t) / fo)

# ---------------------------------------------------------------- camera path
# keyframes: t, lon, lat, logz, rot(deg), fy ; transitions eased; holds drift
KF = [
    (0.0, -40.0, 18.0, 1250, -4, 1150),
    (2.4, -87.2, 14.6, 21000, 0, 1180),
    (7.5, -88.2, 14.2, 30000, 2, 1180),
    (9.3, -88.85, 13.72, 105000, -2, 800),
    (21.6, -88.75, 13.62, 135000, 1.5, 820),
    (23.0, -88.9, 13.75, 80000, -1, 900),
    (34.5, -88.8, 13.7, 95000, 2, 900),
    (36.4, -80.9, 16.0, 15500, 0, 1000),
    (43.6, -80.0, 16.3, 17500, -2, 980),
    (45.2, -72.45, 18.6, 120000, 1, 760),
    (48.8, -72.38, 18.57, 150000, -1.5, 760),
    (50.4, -88.9, 13.72, 60000, 1, 920),
    (57.2, -88.9, 13.72, 78000, -1.5, 920),
    (59.0, -76.0, -3.0, 4600, 0, 1175),
    (61.4, -77.0, -4.0, 5200, -2, 1175),
]
FAST = {1, 3, 5, 7, 9, 11, 13}  # indexes of keyframes that END a fast move (eased in-out)

def cam_at(t):
    for i in range(len(KF) - 1):
        a, b = KF[i], KF[i + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            fast = (i + 1) in FAST
            e = eio(u) if fast else u
            x0, y0, x1, y1 = mx(a[1]), my(a[2]), mx(b[1]), my(b[2])
            lz0, lz1 = math.log(a[3]), math.log(b[3])
            lz = lz0 + (lz1 - lz0) * e
            dist = math.hypot(x1 - x0, y1 - y0) * math.exp(min(lz0, lz1))
            if fast and dist > 900:  # zoom out-in hop for long flights
                lz -= math.sin(math.pi * e) * min(1.4, math.log(dist / 900 + 1) * 0.6)
            # pan in screen-scale-aware manner: interpolate with ease
            cx = x0 + (x1 - x0) * e
            cy = y0 + (y1 - y0) * e
            rot = a[4] + (b[4] - a[4]) * e
            fy = a[5] + (b[5] - a[5]) * e
            z = math.exp(lz)
            # gentle continuous drift
            z *= 1 + 0.012 * math.sin(t * 0.7)
            cx += math.sin(t * 0.31) * 18 / z
            cy += math.cos(t * 0.27) * 14 / z
            return Cam(cx, cy, z, math.radians(rot), FX, fy)
    b = KF[-1]
    return Cam(mx(b[1]), my(b[2]), b[3], math.radians(b[4]), FX, b[5])

# ---------------------------------------------------------------- post FX
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
VIGN = np.clip(1.0 - 0.75 * np.clip(rr - 0.35, 0, 1) ** 1.4, 0.2, 1)[..., None].astype(np.float32)
HAZE = np.clip(1 - np.abs(yy - H * 0.45) / (H * 0.6), 0, 1)[..., None].astype(np.float32)
del yy, xx, rr

def post(img, t, rng):
    a = np.asarray(img).astype(np.float32)
    a = a * VIGN
    a = a + HAZE * np.array([14, 20, 26], np.float32) * 0.8  # light mist
    g = rng.normal(0, 5.5, (H // 2, W // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    a = a + g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- drawing helpers
def rgba(c, a): return (c[0], c[1], c[2], int(clamp(a) * 255))

def text_size(txt, f):
    b = f.getbbox(txt)
    return b[2] - b[0], b[3] - b[1], b

def shadow_text(layer, xy, txt, f, fill, shadow=0.85, anchor='la', blur=6, off=(0, 4)):
    sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + off[0], xy[1] + off[1]), txt, font=f, fill=(0, 0, 0, int(255 * shadow)), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(sh)
    ImageDraw.Draw(layer).text(xy, txt, font=f, fill=fill, anchor=anchor)

def solve_persp(src, dst):
    # coefficients mapping dst(output) -> src(input)
    A = []; B = []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); B.append(X)
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y]); B.append(Y)
    return np.linalg.solve(np.array(A, float), np.array(B, float))

def place3d(layer, card, cx, cy, scale=1.0, rx=0.0, ry=0.0, rz=0.0, alpha=1.0, shadow=True):
    """paste RGBA card tilted in 3D, centered at cx,cy. angles in degrees"""
    if alpha <= 0.01 or scale <= 0.01:
        return
    w, h = card.size
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    f = 1400.0
    pts = []
    for (x, y) in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        x *= scale; y *= scale; zz = 0.0
        # rot y
        x, zz = x * math.cos(ry) + zz * math.sin(ry), -x * math.sin(ry) + zz * math.cos(ry)
        # rot x
        y, zz = y * math.cos(rx) - zz * math.sin(rx), y * math.sin(rx) + zz * math.cos(rx)
        # rot z
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
        k = f / (f + zz)
        pts.append((cx + x * k, cy + y * k))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    bx0, by0 = int(math.floor(min(xs))) - 2, int(math.floor(min(ys))) - 2
    bx1, by1 = int(math.ceil(max(xs))) + 2, int(math.ceil(max(ys))) + 2
    bw, bh = bx1 - bx0, by1 - by0
    if bw <= 2 or bh <= 2:
        return
    dst = [(p[0] - bx0, p[1] - by0) for p in pts]
    co = solve_persp([(0, 0), (w, 0), (w, h), (0, h)], dst)
    warped = card.transform((bw, bh), Image.PERSPECTIVE, tuple(co), resample=Image.BICUBIC)
    if alpha < 1:
        al = warped.getchannel('A').point(lambda v: int(v * alpha))
        warped.putalpha(al)
    if shadow:
        sh = Image.new('RGBA', (bw + 80, bh + 80), (0, 0, 0, 0))
        a = warped.getchannel('A').point(lambda v: int(v * 0.6))
        sh.paste(Image.new('RGBA', (bw, bh), (0, 0, 0, 255)), (40, 40), a)
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        layer.alpha_composite(sh, (bx0 - 40 + 10, by0 - 40 + 22)) if bx0 - 30 >= 0 and by0 - 18 >= 0 else _safe_comp(layer, sh, bx0 - 30, by0 - 18)
    _safe_comp(layer, warped, bx0, by0)

def _safe_comp(layer, im, x, y):
    # alpha_composite with negative offsets handled
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.size[0] or sy >= im.size[1]:
        return
    im2 = im.crop((sx, sy, im.size[0], im.size[1]))
    x, y = max(0, x), max(0, y)
    if x >= layer.size[0] or y >= layer.size[1]:
        return
    im2 = im2.crop((0, 0, min(im2.size[0], layer.size[0] - x), min(im2.size[1], layer.size[1] - y)))
    layer.alpha_composite(im2, (x, y))

def rounded_card(w, h, fill=(8, 12, 18, 200), border=(255, 255, 255, 220), bw=2, r=14):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((1, 1, w - 2, h - 2), r, fill=fill, outline=border, width=bw)
    return c

def glitch(img, amt, rng):
    if amt <= 0.01: return img
    a = np.asarray(img).copy()
    h = a.shape[0]
    for _ in range(int(3 + amt * 6)):
        y0 = rng.integers(0, h); hh = rng.integers(2, max(3, h // 6))
        sh = int(rng.integers(-30, 30) * amt)
        a[y0:y0 + hh] = np.roll(a[y0:y0 + hh], sh, axis=1)
    out = Image.fromarray(a)
    r, g, b, al = out.split()
    o = int(8 * amt)
    r = ImageChops.offset(r, o, 0); b = ImageChops.offset(b, -o, 0)
    return Image.merge('RGBA', (r, g, b, al))

def pin_label(layer, x, y, txt, alpha=1.0, size=30, color=WHITE, tcol=NAVY, up=True):
    if alpha <= 0.01: return
    f = font('xb', size)
    tw, th, bb = text_size(txt, f)
    pw, ph = tw + 28, size + 20
    lab = Image.new('RGBA', (pw, ph + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(lab)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 8, fill=color + (255,))
    d.polygon([(pw / 2 - 10, ph - 2), (pw / 2 + 10, ph - 2), (pw / 2, ph + 12)], fill=color + (255,))
    d.text((pw / 2, ph / 2), txt, font=f, fill=tcol, anchor='mm')
    if alpha < 1:
        lab.putalpha(lab.getchannel('A').point(lambda v: int(v * alpha)))
    yoff = (1 - alpha) * 20
    sh = Image.new('RGBA', (pw + 40, ph + 54), (0, 0, 0, 0))
    sh.paste((0, 0, 0, int(140 * alpha)), (20, 24, 20 + pw, 24 + ph))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    _safe_comp(layer, sh, int(x - pw / 2 - 20), int(y - ph - 14 - 20 + yoff))
    _safe_comp(layer, lab, int(x - pw / 2), int(y - ph - 14 + yoff))
    d = ImageDraw.Draw(layer)
    d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color + (int(255 * alpha),))

def pulse_dot(layer, x, y, t, t0, alpha=1.0, crosshair=False, r=11):
    if alpha <= 0.01: return
    d = ImageDraw.Draw(layer)
    for k in range(2):
        ph = ((t - t0) * 0.9 + k * 0.5) % 1.0
        rad = r + ph * 60
        d.ellipse((x - rad, y - rad, x + rad, y + rad), outline=rgba(RED, alpha * (1 - ph) * 0.9), width=3)
    gl = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((50, 50, 110, 110), fill=rgba(RED, 0.7 * alpha))
    gl = gl.filter(ImageFilter.GaussianBlur(14))
    _safe_comp(layer, gl, int(x - 80), int(y - 80))
    beat = 1 + 0.18 * math.sin((t - t0) * 6.3)
    rr = r * beat
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=rgba(RED, alpha), outline=rgba(WHITE, alpha), width=3)
    if crosshair:
        R = 46; ang = (t - t0) * 0.6
        d.ellipse((x - R, y - R, x + R, y + R), outline=rgba(WHITE, 0.85 * alpha), width=2)
        for k in range(4):
            a = ang + k * math.pi / 2
            x0, y0 = x + math.cos(a) * (R - 12), y + math.sin(a) * (R - 12)
            x1, y1 = x + math.cos(a) * (R + 16), y + math.sin(a) * (R + 16)
            d.line([(x0, y0), (x1, y1)], fill=rgba(WHITE, alpha), width=3)

def fmt_int(n): return f'{int(n):,}'

# ---------------------------------------------------------------- static card art
def art_cecot(w, h):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    # night sky gradient
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(14 + 10 * k), int(24 + 16 * k), int(40 + 18 * k), 255))
    gy = int(h * 0.78)
    d.rectangle((0, gy, w, h), fill=(18, 24, 30, 255))
    # perimeter walls (two rings)
    d.rectangle((10, gy - 34, w - 10, gy + 6), fill=(70, 84, 100, 255))
    for x in range(10, w - 10, 16):
        d.line([(x, gy - 34), (x, gy - 44)], fill=(110, 125, 140, 255), width=2)
    d.line([(10, gy - 44), (w - 10, gy - 44)], fill=(110, 125, 140, 255), width=2)
    # main blocks
    blocks = [(30, 0.40, 0.30), (0.30, 0.52, 0.42), (0.52, 0.74, 0.36), (0.74, 0.95, 0.30)]
    for i, (a, b, hh) in enumerate(blocks):
        x0 = int(a * w) if a > 1 else int(a * w)
        x0 = 30 if i == 0 else int(a * w); x1 = int(b * w)
        top = gy - 34 - int(hh * h)
        d.rectangle((x0, top, x1, gy - 34), fill=(48 + i * 6, 62 + i * 6, 80 + i * 6, 255), outline=(120, 140, 160, 255))
        d.rectangle((x0, top, x1, top + 6), fill=(90, 106, 124, 255))
        for yy in range(top + 18, gy - 40, 16):
            for xx in range(x0 + 10, x1 - 8, 22):
                d.rectangle((xx, yy, xx + 8, yy + 3), fill=(28, 36, 48, 255))
    # watchtowers
    for tx in [18, int(w * 0.5), w - 34]:
        d.rectangle((tx, gy - 120, tx + 14, gy - 34), fill=(82, 96, 112, 255))
        d.polygon([(tx - 8, gy - 120), (tx + 22, gy - 120), (tx + 7, gy - 138)], fill=(100, 116, 134, 255))
        d.ellipse((tx + 3, gy - 116, tx + 11, gy - 108), fill=RED + (255,))
    # red detail stripe + lights
    d.rectangle((0, gy - 4, w, gy), fill=RED + (255,))
    # searchlight beams (soft)
    beam = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(int(w * .5) + 7, gy - 118), (int(w * .2), 0), (int(w * .38), 0)], fill=(200, 220, 255, 40))
    beam = beam.filter(ImageFilter.GaussianBlur(6))
    c.alpha_composite(beam)
    return c

def silhouette(d, x, y, s, col):
    d.ellipse((x - 7 * s, y - 22 * s, x + 7 * s, y - 8 * s), fill=col)
    d.rounded_rectangle((x - 13 * s, y - 7 * s, x + 13 * s, y + 14 * s), int(7 * s), fill=col)

def art_video(w, h):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(16 + 8 * k), int(22 + 10 * k), int(34 + 12 * k), 255))
    # big screen
    sx0, sy0, sx1, sy1 = int(w * .12), int(h * .08), int(w * .88), int(h * .46)
    d.rectangle((sx0 - 6, sy0 - 6, sx1 + 6, sy1 + 6), fill=(60, 70, 84, 255))
    d.rectangle((sx0, sy0, sx1, sy1), fill=(40, 70, 110, 255))
    # screen content: grid of tiles w/ silhouettes (video feed)
    cols, rows = 4, 2
    tw = (sx1 - sx0) / cols; th = (sy1 - sy0) / rows
    for i in range(cols):
        for j in range(rows):
            x0 = sx0 + i * tw + 3; y0 = sy0 + j * th + 3
            d.rectangle((x0, y0, x0 + tw - 6, y0 + th - 6), fill=(30, 52, 84, 255))
            silhouette(d, x0 + tw / 2 - 3, y0 + th * 0.62, 0.9, (120, 140, 165, 255))
    d.rectangle((sx0, sy1 - 10, sx1, sy1), fill=RED + (255,))
    # REC dot
    d.ellipse((sx0 + 8, sy0 + 8, sx0 + 20, sy0 + 20), fill=RED + (255,))
    # rows of identical grey silhouettes (seen from behind)
    for r_ in range(4):
        y = int(h * .60 + r_ * h * .105)
        s = 0.9 + r_ * 0.12
        n = 7 - (r_ % 2)
        for k in range(n):
            x = int(w * 0.08 + (k + (0.5 if r_ % 2 else 0)) * (w * 0.84) / 6.5)
            silhouette(d, x, y, s, (112 + r_ * 8, 118 + r_ * 8, 126 + r_ * 8, 255))
    # camera icon top-right
    cx, cy = w - 70, int(h * .55)
    d.rounded_rectangle((cx - 34, cy - 18, cx + 14, cy + 18), 6, fill=WHITE + (255,))
    d.polygon([(cx + 16, cy - 4), (cx + 36, cy - 16), (cx + 36, cy + 16), (cx + 16, cy + 4)], fill=WHITE + (255,))
    d.ellipse((cx - 24, cy - 8, cx - 14, cy + 2), fill=RED + (255,))
    return c

def make_scene_card(art, label, w=400, h=330):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rectangle((0, 0, w - 1, h - 1), fill=(10, 14, 20, 235))
    ah = h - 62
    c.paste(art(w - 16, ah - 8), (8, 8))
    d.rectangle((0, 0, w - 1, h - 1), outline=WHITE + (235,), width=2)
    d.rectangle((8, ah + 6, 16, h - 12), fill=RED + (255,))
    f = font('xb', 25)
    d.text((28, ah + 6 + (h - 12 - ah - 6) / 2), label, font=f, fill=WHITE, anchor='lm')
    return c

def icon_shield(sz, col=WHITE):
    c = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    s = sz / 100
    pts = [(50, 6), (88, 20), (84, 58), (50, 94), (16, 58), (12, 20)]
    d.polygon([(x * s, y * s) for x, y in pts], fill=col + (255,))
    pts2 = [(50, 18), (77, 28), (74, 56), (50, 82), (26, 56), (23, 28)]
    d.polygon([(x * s, y * s) for x, y in pts2], fill=RED + (255,))
    d.line([(36 * s, 50 * s), (47 * s, 62 * s), (66 * s, 38 * s)], fill=col + (255,), width=int(7 * s))
    return c

def icon_scale(sz, col=WHITE):
    c = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    s = sz / 100
    L = lambda *p: [(x * s, y * s) for x, y in p]
    d.line(L((50, 12), (50, 84)), fill=col + (255,), width=int(6 * s))
    d.line(L((16, 24), (84, 24)), fill=col + (255,), width=int(6 * s))
    d.ellipse(L((44, 6), (56, 18)), fill=RED + (255,))
    d.rectangle(L((30, 84), (70, 92)), fill=col + (255,))
    for cx in (22, 78):
        d.line(L((cx, 24), (cx - 13, 58)), fill=col + (255,), width=int(3 * s))
        d.line(L((cx, 24), (cx + 13, 58)), fill=col + (255,), width=int(3 * s))
        d.chord(L((cx - 16, 44), (cx + 16, 72)), 0, 180, fill=col + (255,))
    return c

def debate_card(txt_lines, icon, w=380, h=250):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((1, 1, w - 2, h - 2), 14, fill=(8, 14, 24, 225), outline=WHITE + (230,), width=2)
    ic = icon(96)
    c.alpha_composite(ic, (w // 2 - 48, 22))
    f = font('k', 31)
    y = 136
    for ln in txt_lines:
        d.text((w / 2, y), ln, font=f, fill=WHITE, anchor='mt'); y += 38
    d.rectangle((w / 2 - 30, h - 14, w / 2 + 30, h - 9), fill=RED + (255,))
    return c

def clipping_card(w=640, h=400):
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    fold = 54
    d.polygon([(0, 0), (w - fold, 0), (w, fold), (w, h), (0, h)], fill=(240, 238, 232, 255))
    d.polygon([(w - fold, 0), (w - fold, fold), (w, fold)], fill=(196, 192, 184, 255))
    d.line([(w - fold, 0), (w - fold, fold), (w, fold)], fill=(160, 156, 150, 255), width=2)
    d.text((32, 30), 'FISCALÍA DE EL SALVADOR / AP', font=font('xb', 21), fill=(110, 110, 110))
    d.line([(32, 64), (w - 80, 64)], fill=(30, 30, 30), width=2)
    hf = font('k', 36)
    d.text((32, 82), 'Juicio masivo a 563', font=hf, fill=(18, 18, 22))
    d.text((32, 126), 'acusados del Barrio 18', font=hf, fill=(18, 18, 22))
    bf = font('s', 25)
    d.text((32, 190), '14,497 imputaciones presentadas', font=bf, fill=(60, 60, 64))
    # highlighted line
    tw, th, bb = text_size('19,423 imputaciones', font('xb', 30))
    d.rectangle((26, 236, 32 + tw + 12, 236 + 46), fill=(255, 221, 51, 255))
    d.text((32, 241), '19,423 imputaciones', font=font('xb', 30), fill=(16, 16, 16))
    d.text((32, 300), 'contadas víctima por víctima', font=bf, fill=(60, 60, 64))
    d.text((32, 336), 'Piden cadena perpetua', font=bf, fill=(60, 60, 64))
    for y in (378,):
        d.line([(32, y), (w - 32, y)], fill=(200, 196, 190), width=2)
    return c

CARD_CECOT = make_scene_card(art_cecot, 'CECOT · MÁXIMA SEGURIDAD')
CARD_VIDEO = make_scene_card(art_video, 'POR VIDEOCONFERENCIA')
CARD_LEFT = debate_card(['EL MODELO', 'QUE SE NECESITA'], icon_shield)
CARD_RIGHT = debate_card(['SUSPENDE', 'GARANTÍAS BÁSICAS'], icon_scale)
CLIP = clipping_card()

EMOJI = None
try:
    ef = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    e = Image.new('RGBA', (140, 140), (0, 0, 0, 0))
    ImageDraw.Draw(e).text((10, 10), '👇', font=ef, embedded_color=True)
    EMOJI = e.crop(e.getbbox()).resize((52, 52), Image.LANCZOS)
except Exception as ex:
    print('emoji fail', ex)

# ---------------------------------------------------------------- subtitles
WORDS = json.load(open(f'{S}/w/words.json'))
def clean_words(W_):
    out = []
    i = 0
    while i < len(W_):
        w, s, e = W_[i]
        if i + 1 < len(W_):
            n = W_[i + 1][0]
            if w.isdigit() and (n.startswith('.') and n[1:4].isdigit()):
                out.append([w + ',' + n[1:], s, W_[i + 1][2]]); i += 2; continue
            if w.isdigit() and n == '%':
                out.append([w + '%', s, W_[i + 1][2]]); i += 2; continue
            if w == 'mega' and n.startswith('-'):
                out.append(['megacárcel.', s, W_[i + 1][2]]); i += 2; continue
        if w.lower().startswith('secot'):
            w = 'CECOT' + w[5:]
        out.append([w, s, e]); i += 1
    return out
WORDS = clean_words(WORDS)
# group into lines
GROUPS = []
cur = []
for i, (w, s, e) in enumerate(WORDS):
    cur.append([w, s, e])
    txt = ' '.join(x[0] for x in cur)
    nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
    brk = (w[-1] in '.,?!' or len(txt) > 20 or len(cur) >= 4 or nxt is None or (nxt[1] - e) > 0.35)
    if nxt is not None and len(txt + ' ' + nxt[0]) > 24:
        brk = True
    if brk:
        GROUPS.append(cur); cur = []
for gi, g in enumerate(GROUPS):
    g_start = g[0][1]
    g_end = GROUPS[gi + 1][0][1] if gi + 1 < len(GROUPS) else DUR
    if g_end - g[-1][2] > 0.9: g_end = g[-1][2] + 0.6
    GROUPS[gi] = (g_start, g_end, g)

SUB_Y = 452
def draw_subs(layer, t):
    for (gs, ge, g) in GROUPS:
        if gs - 0.05 <= t < ge:
            f = font('k', 56)
            words = [x[0] for x in g]
            widths = [f.getlength(w_) for w_ in words]
            sp = f.getlength(' ')
            tot = sum(widths) + sp * (len(words) - 1)
            x = FX - tot / 2
            x = max(50, min(x, 900 - tot))
            sh = Image.new('RGBA', (W, 200), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            xx = x
            for w_, wd in zip(words, widths):
                sd.text((xx + 2, 100 + 5), w_, font=f, fill=(0, 0, 0, 230), anchor='ls'); xx += wd + sp
            sh = sh.filter(ImageFilter.GaussianBlur(7))
            layer.alpha_composite(sh, (0, SUB_Y - 100))
            d = ImageDraw.Draw(layer)
            xx = x
            pop = clamp((t - gs) / 0.12)
            for (w_, s, e), wd in zip(g, widths):
                active = s - 0.03 <= t < max(e, s + 0.12) + 0.02
                col = RED if active else WHITE
                d.text((xx, SUB_Y + (1 - pop) * 10), w_, font=f, fill=col + (int(255 * pop),), anchor='ls', stroke_width=2, stroke_fill=(0, 0, 0, int(180 * pop)))
                xx += wd + sp
            return

# ---------------------------------------------------------------- title block
CHAPTERS = [(7.72, 'EL JUICIO'), (21.82, 'LAS CIFRAS'), (34.66, 'DE EL SALVADOR A HAITÍ'), (48.96, 'EL DEBATE')]
def draw_title(layer, t, rng):
    d = ImageDraw.Draw(layer)
    x0, y0 = 60, 165
    blk = Image.new('RGBA', (900, 230), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blk)
    bd.rectangle((0, 4, 7, 160), fill=RED + (255,))
    tf = font('k', 44)
    bd.text((24, 0), '563 ACUSADOS,', font=tf, fill=WHITE)
    bd.text((24, 50), 'UNA SOLA AUDIENCIA', font=tf, fill=WHITE)
    bd.text((24, 108), 'INVESTIGACIÓN GLOBAL', font=font('b', 22), fill=GRAYB)
    # chapter
    ch, ct0 = None, 0
    for (ts, name) in CHAPTERS:
        if t >= ts: ch, ct0 = name, ts
    gl = 0.0
    if ch:
        dt = t - ct0
        n = int(clamp(dt / 0.55) * len(ch) + 0.999) if dt < 0.55 else len(ch)
        txt = ch[:n]
        cf = font('k', 26)
        tw = cf.getlength(ch)
        bd.rectangle((24, 140, 24 + tw + 24, 140 + 40), fill=RED + (255,))
        cursor = '▌' if (dt < 0.9 and int(dt * 8) % 2 == 0) else ''
        bd.text((36, 160), txt + cursor if n < len(ch) or dt < 0.9 else txt, font=cf, fill=WHITE, anchor='lm')
        gl = clamp(1 - dt / 0.35)
    if gl > 0:
        blk = glitch(blk, gl, rng)
    sh = blk.copy()
    sh = Image.new('RGBA', blk.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 200), (0, 0), blk.getchannel('A'))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    layer.alpha_composite(sh, (x0 + 2, y0 + 4))
    layer.alpha_composite(blk, (x0, y0))

# ---------------------------------------------------------------- scene overlays
def counter_val(t, t0, t1, v0, v1):
    u = eout(prog(t, t0, t1 - t0))
    return v0 + (v1 - v0) * u

def big_number(layer, txt, cx, cy, size, alpha, col=RED, glow=True, scale=1.0):
    if alpha <= 0.01: return
    f = font('k', int(size * scale))
    tmp = Image.new('RGBA', (W, int(size * 1.8)), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((cx, tmp.size[1] / 2), txt, font=f, fill=col + (int(255 * alpha),), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, int(160 * alpha)))
    if glow:
        g = tmp.filter(ImageFilter.GaussianBlur(18))
        layer.alpha_composite(g, (0, int(cy - tmp.size[1] / 2)))
    layer.alpha_composite(tmp, (0, int(cy - tmp.size[1] / 2)))

def label_text(layer, txt, cx, cy, size, alpha, col=WHITE, w='k', anchor='mm'):
    if alpha <= 0.01: return
    f = font(w, size)
    shadow_text(layer, (cx, cy), txt, f, col + (int(255 * alpha),), shadow=0.9 * alpha, anchor=anchor)

def strong_phrase(layer, t, t0, t1):
    a = env(t, t0, t1, 0.25, 0.4)
    if a <= 0.01: return
    sc = 0.86 + 0.14 * back(prog(t, t0, 0.45)) + 0.02 * (t - t0) / 4
    w, h = 900, 330
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    # tags
    tf = font('k', 22)
    x = 40
    for tag in ['EL SALVADOR', 'JUICIO MASIVO']:
        tw = tf.getlength(tag)
        d.rectangle((x, 10, x + tw + 24, 46), fill=RED + (255,))
        d.text((x + 12, 28), tag, font=tf, fill=WHITE, anchor='lm')
        x += tw + 36
    d.rectangle((24, 62, w - 24, h - 14), fill=(6, 10, 18, 190), outline=WHITE + (255,), width=4)
    f1 = font('k', 92); f2 = font('k', 64)
    txt1 = '563 ACUSADOS,'
    txt2 = 'UNA SOLA AUDIENCIA'
    gl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.text((w / 2, 140), txt1, font=f1, fill=(255, 255, 255, 255), anchor='mm')
    gd.text((w / 2, 245), txt2, font=f2, fill=(255, 255, 255, 255), anchor='mm')
    glow = gl.filter(ImageFilter.GaussianBlur(14))
    c.alpha_composite(glow); c.alpha_composite(glow)
    d.text((w / 2, 140), txt1, font=f1, fill=WHITE, anchor='mm')
    d.text((w / 2, 245), txt2, font=f2, fill=WHITE, anchor='mm')
    place3d(layer, c, FX, 720, scale=sc, rx=4, ry=-6 + 4 * math.sin(t * 0.8), alpha=a)

def stat_card(layer, num, sub, cx, cy, t, t0, t1, extra=None, w=760, h=420, rz=-2.5, jolt=0.0, rng=None):
    a = env(t, t0, t1, 0.3, 0.4)
    if a <= 0.01: return
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((1, 1, w - 2, h - 2), 18, fill=(4, 6, 10, 200), outline=WHITE + (235,), width=2)
    d.rectangle((30, 28, 90, 34), fill=RED + (255,))
    f = font('k', 150)
    gl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gl).text((w / 2, 150), num, font=f, fill=RED + (255,), anchor='mm')
    c.alpha_composite(gl.filter(ImageFilter.GaussianBlur(16)))
    d.text((w / 2, 150), num, font=f, fill=RED, anchor='mm')
    yy = 262
    for (txt, sz, col, al) in sub:
        if al > 0.01:
            d.text((w / 2, yy + (1 - al) * 12), txt, font=font('k', sz), fill=col + (int(255 * al),), anchor='mm')
        yy += sz + 20
    if extra: extra(c, d)
    ent = prog(t, t0, 0.55)
    sc = 0.7 + 0.3 * back(ent)
    ry = 14 * (1 - ent) - 8 + 2 * math.sin(t * 0.9)
    if rng is not None and ent < 0.4:
        c = glitch(c, 1 - ent / 0.4, rng)
    sc *= 1 + jolt * 0.06
    place3d(layer, c, cx, cy, scale=sc, rx=8, ry=ry, rz=rz, alpha=a)

def connector(layer, p0, p1, alpha):
    if alpha <= 0.01: return
    d = ImageDraw.Draw(layer)
    d.line([p0, p1], fill=rgba(WHITE, 0.8 * alpha), width=2)
    d.ellipse((p1[0] - 5, p1[1] - 5, p1[0] + 5, p1[1] + 5), fill=rgba(WHITE, alpha))

def bezier(p0, p1, p2, n=80):
    ts = np.linspace(0, 1, n)[:, None]
    return (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * p1 + ts ** 2 * p2

def arc_route(layer, a, b, cam, t, t0, dur, bend=0.25, comet=True, width=5, alpha=1.0):
    if alpha <= 0.01 or t < t0: return
    P0 = np.array(cam.ll(*a)); P2 = np.array(cam.ll(*b))
    mid = (P0 + P2) / 2; dv = P2 - P0
    nrm = np.array([dv[1], -dv[0]])
    if nrm[1] > 0: nrm = -nrm
    P1 = mid + nrm * bend
    pts = bezier(P0, P1, P2, 120)
    u = eio(prog(t, t0, dur))
    k = max(2, int(u * 119) + 1)
    seg = [tuple(p) for p in pts[:k]]
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.line(seg, fill=rgba(RED, 0.9 * alpha), width=width + 8)
    gl = gl.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR)
    layer.alpha_composite(gl)
    d = ImageDraw.Draw(layer)
    d.line(seg, fill=rgba(RED, alpha), width=width, joint='curve')
    if comet and u < 1.0:
        hx, hy = pts[k - 1]
        for j in range(12):
            i2 = max(0, k - 1 - j * 2)
            px_, py_ = pts[i2]
            r = 12 - j * 0.8
            d.ellipse((px_ - r, py_ - r, px_ + r, py_ + r), fill=rgba((255, 230, 220), alpha * (1 - j / 12) * 0.8))
        g2 = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(g2).ellipse((70, 70, 130, 130), fill=(255, 255, 255, int(220 * alpha)))
        g2 = g2.filter(ImageFilter.GaussianBlur(16))
        _safe_comp(layer, g2, int(hx - 100), int(hy - 100))

def donut(layer, cx, cy, frac, alpha, R=150, wd=34):
    if alpha <= 0.01: return
    c = Image.new('RGBA', (2 * R + 60, 2 * R + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    o = 30
    d.ellipse((o - 14, o - 14, o + 2 * R + 14, o + 2 * R + 14), fill=(4, 6, 10, 200), outline=WHITE + (220,), width=2)
    d.arc((o, o, o + 2 * R, o + 2 * R), 0, 360, fill=(60, 70, 84, 255), width=wd)
    if frac > 0:
        g = Image.new('RGBA', c.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).arc((o, o, o + 2 * R, o + 2 * R), -90, -90 + 360 * frac, fill=RED + (255,), width=wd)
        c.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
        d.arc((o, o, o + 2 * R, o + 2 * R), -90, -90 + 360 * frac, fill=RED + (255,), width=wd)
    d.text((o + R, o + R), f'{int(round(frac * 100))}%', font=font('k', 96), fill=WHITE, anchor='mm')
    if alpha < 1:
        c.putalpha(c.getchannel('A').point(lambda v: int(v * alpha)))
    _safe_comp(layer, c, int(cx - c.size[0] / 2), int(cy - c.size[1] / 2))

def rotulo(layer, t, t0, t1, txt):
    a = env(t, t0, t1, 0.4, 0.4)
    if a <= 0.01: return
    f = font('k', 26)
    tw = f.getlength(txt)
    wv = int((tw + 50) * eout(prog(t, t0, 0.5)))
    x0, y0 = 60, 1488
    d = ImageDraw.Draw(layer)
    d.rectangle((x0, y0, x0 + wv, y0 + 52), fill=(11, 31, 58, int(235 * a)))
    d.rectangle((x0, y0, x0 + 8, y0 + 52), fill=rgba(RED, a))
    if wv > tw + 30:
        d.text((x0 + 28, y0 + 26), txt, font=f, fill=rgba(WHITE, a), anchor='lm')

CAPITALS = [(-99.13, 19.43), (-74.07, 4.71), (-77.04, -12.05), (-66.9, 10.48), (-70.65, -33.45), (-58.38, -34.6),
            (-69.93, 18.48), (-78.47, -0.18), (-87.2, 14.08), (-90.51, 14.64), (-79.52, 8.98), (-68.15, -16.5),
            (-57.6, -25.3), (-56.16, -34.9), (-82.37, 23.11), (-84.09, 9.93), (-86.25, 12.13), (-47.9, -15.8)]
SV = (-89.19, 13.69)
TECO = (-88.78, 13.53)
PAP = (-72.34, 18.54)

# ---------------------------------------------------------------- frame
def frame(fi):
    t = fi / FPS
    rng = np.random.default_rng(fi * 7919 + 13)
    cam = cam_at(t)
    # motion-blur estimate
    c2 = cam_at(min(DUR, t + 1 / FPS))
    sp = abs(math.log(c2.z / cam.z)) * 900 + math.hypot(c2.cx - cam.cx, c2.cy - cam.cy) * cam.z
    nsub = 1 if sp < 10 else (3 if sp < 40 else 5)
    if nsub == 1:
        base = base_map(cam.cx, cam.cy, cam.z, cam.rot, cam.fx, cam.fy)
    else:
        acc = None
        for k in range(nsub):
            cc = cam_at(t + (k / nsub - 0.5) / FPS * 1.2)
            im = np.asarray(base_map(cc.cx, cc.cy, cc.z, cc.rot, cc.fx, cc.fy)).astype(np.float32)
            acc = im if acc is None else acc + im
        base = Image.fromarray((acc / nsub).astype(np.uint8))

    # ---- country tints
    # El Salvador red throughout (after 1.2s)
    sv_a = ss(prog(t, 1.2, 0.8))
    if t > 57.2:
        sv_a = 1.0
    gt_a = ss(prog(t, 1.8, 0.8)) * (1 - ss(prog(t, 8.0, 1.0)))
    if gt_a > 0.01:
        base = tint_country(base, cam, 'GTM', (40, 110, 105), gt_a * 0.75)
        base = tint_country(base, cam, 'HND', (92, 66, 128), gt_a * 0.75)
    ht_a = ss(prog(t, 37.6, 1.0)) * (1 - ss(prog(t, 49.5, 1.0)))
    if ht_a > 0.01:
        base = tint_country(base, cam, 'HTI', (52, 92, 150), ht_a * 0.85, glow=0.4)
    if sv_a > 0.01:
        base = tint_country(base, cam, 'SLV', RED, sv_a * 0.92, glow=0.9 + 0.2 * math.sin(t * 2.5), extrude=int(clamp(cam.z / 9000, 2, 16)), edge=(240, 70, 60))

    # blur map behind the counter (hook)
    bl = env(t, 0.0, 2.6, 0.3, 0.4)
    if bl > 0.01:
        small = base.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6 * bl))
        base = Image.blend(base, small.resize((W, H), Image.BILINEAR), bl)
        base = Image.blend(base, Image.new('RGB', (W, H), (0, 0, 0)), 0.25 * bl)
    # general darkening when big cards on screen
    dk = max(env(t, 22.2, 34.4, 0.5, 0.5) * 0.30, env(t, 57.6, 62, 0.6, 0.5) * 0.25)
    if dk > 0.01:
        base = Image.blend(base, Image.new('RGB', (W, H), (2, 6, 12)), dk)

    base = post(base, t, rng)
    L = base.convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # ---------------- S1 hook
    if t < 8.4:
        pa = env(t, 2.0, 8.0, 0.4, 0.5)
        if pa > 0.01:
            x, y = cam.ll(-90.35, 15.6); pin_label(ov, x, y, 'GUATEMALA', pa, 24)
            x, y = cam.ll(-86.6, 14.8); pin_label(ov, x, y, 'HONDURAS', pa, 24)
            x, y = cam.ll(-88.9, 13.75); pin_label(ov, x, y + 4, 'EL SALVADOR', pa, 26, color=RED, tcol=WHITE)
        ca = env(t, 0.0, 2.55, 0.15, 0.3)
        if ca > 0.01:
            v = counter_val(t, 0.08, 1.05, 0, 563)
            hit = clamp(1 - (t - 1.05) / 0.3) if t > 1.05 else 0
            big_number(ov, fmt_int(v), FX, 760, 260, ca, scale=1 + 0.08 * hit)
            label_text(ov, 'ACUSADOS EN UNA', FX, 930, 46, ca * clamp((t - 1.15) / 0.3))
            label_text(ov, 'SOLA AUDIENCIA', FX, 990, 46, ca * clamp((t - 1.3) / 0.3))
        strong_phrase(ov, t, 2.45, 7.55)

    # ---------------- S2 juicio
    if 7.6 < t < 22.3:
        a2 = env(t, 8.6, 22.0, 0.5, 0.4)
        if a2 > 0.01:
            dashed_outline(d, cam, 'SLV', t, color=rgba(WHITE, a2 * 0.95), width=3, prog=eout(prog(t, 8.6, 1.4)))
        tx, ty = cam.ll(*TECO)
        da = env(t, 10.4, 22.0, 0.3, 0.4)
        pulse_dot(ov, tx, ty, t, 10.4, da, crosshair=True)
        if da > 0.01:
            label_text(ov, 'TECOLUCA', tx + 62, ty - 34, 30, da * clamp((t - 10.6) / 0.3), anchor='lm')
        rotulo(ov, t, 8.0, 21.6, 'PANDILLA BARRIO 18 · JUICIO MASIVO · 1 DIC 2026')
        # cards
        va = env(t, 15.6, 21.7, 0.4, 0.4)
        ca_ = env(t, 17.2, 21.7, 0.4, 0.4)
        vx, vy = 255, 1215; cx_, cy_ = 680, 1250
        if va > 0.01:
            connector(ov, (tx, ty), (vx + 40, vy - 150), va * clamp((t - 15.6) / 0.3))
            e_ = back(prog(t, 15.6, 0.5))
            place3d(ov, CARD_VIDEO, vx, vy + (1 - e_) * 80, scale=0.95 * (0.8 + 0.2 * e_), rx=6, ry=12 + 2 * math.sin(t), rz=-3, alpha=va)
        if ca_ > 0.01:
            connector(ov, (tx, ty), (cx_ - 40, cy_ - 160), ca_ * clamp((t - 17.2) / 0.3))
            e_ = back(prog(t, 17.2, 0.5))
            place3d(ov, CARD_CECOT, cx_, cy_ + (1 - e_) * 80, scale=0.95 * (0.8 + 0.2 * e_), rx=6, ry=-12 + 2 * math.sin(t * 1.1), rz=3, alpha=ca_)

    # ---------------- S3 cifras
    if 22.0 < t < 34.8:
        n1 = counter_val(t, 23.3, 24.4, 0, 14497)
        n2 = counter_val(t, 29.85, 30.9, 14497, 19423)
        num = n2 if t >= 29.85 else n1
        jolt = max(clamp(1 - (t - 24.4) / 0.3) if t > 24.4 else 0, clamp(1 - (t - 30.9) / 0.3) if t > 30.9 else 0)
        phase2 = t >= 29.85
        sub = [('IMPUTACIONES', 44, WHITE, clamp((t - 23.6) / 0.3)),
               ('CONTADAS VÍCTIMA POR VÍCTIMA' if phase2 else ' ', 30, GRAYB, clamp((t - 29.9) / 0.3) if phase2 else 0)]
        stat_card(ov, fmt_int(num), sub, FX, 830, t, 22.3, 34.5, jolt=jolt, rng=rng)
        pa = env(t, 32.65, 34.5, 0.3, 0.4)
        if pa > 0.01:
            sc = 1 + 0.25 * (1 - back(prog(t, 32.65, 0.4)))
            ff = font('k', int(48 * sc))
            tw = ff.getlength('PIDEN CADENA PERPETUA')
            d.rectangle((FX - tw / 2 - 20, 1095 - 36 * sc, FX + tw / 2 + 20, 1095 + 36 * sc), fill=rgba(RED, pa))
            d.text((FX, 1095), 'PIDEN CADENA PERPETUA', font=ff, fill=rgba(WHITE, pa), anchor='mm')
        # clipping
        if 25.6 < t < 34.6:
            ci = prog(t, 25.7, 0.8); co = prog(t, 33.7, 0.8)
            if ci > 0 and co < 1:
                e_ = eout(ci)
                rz = (1 - e_) * 200 - 6 + 2 * math.sin(t)
                x = FX + (1 - e_) * -500 + eio(co) * 700
                card = CLIP
                if co > 0:
                    card = CLIP.filter(ImageFilter.GaussianBlur(10 * co))
                place3d(ov, card, x, 1330, scale=0.95 * (0.6 + 0.4 * e_), rx=10, ry=-10, rz=rz, alpha=clamp(ci * 2) * (1 - co))

    # ---------------- S4 Haiti
    if 34.6 < t < 49.6:
        ra = env(t, 36.5, 49.3, 0.2, 0.5)
        arc_route(ov, SV, PAP, cam, t, 36.66, 2.5, bend=0.22, alpha=ra)
        if ra > 0.01:
            x, y = cam.ll(*SV); d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=rgba(WHITE, ra))
        ha = env(t, 38.9, 49.3, 0.4, 0.5)
        x, y = cam.ll(-72.9, 19.2)
        pin_label(ov, x, y, 'HAITÍ', ha * (1 - env(t, 44.0, 60, 0.6, 0.1)) if t < 44.6 else 0, 30)
        sa = env(t, 40.4, 43.7, 0.3, 0.4)
        if sa > 0.01:
            v = counter_val(t, 40.64, 41.5, 0, 2500)
            stat_card(ov, '≈' + fmt_int(v), [('SOLDADOS', 44, WHITE, clamp((t - 41.4) / 0.3)), ('(SEGÚN BUKELE)', 30, GRAYB, clamp((t - 41.6) / 0.3))],
                      FX, 1250, t, 40.4, 43.7, w=700, h=440, rz=2, jolt=clamp(1 - (t - 41.5) / 0.3) if t > 41.5 else 0, rng=rng)
        pp = env(t, 44.3, 49.3, 0.3, 0.5)
        if pp > 0.01:
            x, y = cam.ll(*PAP)
            pulse_dot(ov, x, y, t, 44.3, pp, crosshair=True)
            label_text(ov, 'PUERTO PRÍNCIPE', x + 60, y + 46, 30, pp, anchor='lm' if x < 560 else 'rm')
        da = env(t, 45.9, 49.2, 0.4, 0.4)
        if da > 0.01:
            fr = 0.70 * eout(prog(t, 47.1, 0.85))
            sc_ = 1 + 0.05 * (clamp(1 - (t - 47.95) / 0.3) if t > 47.95 else 0)
            donut(ov, FX, 1170, fr, da, R=int(150 * sc_))
            label_text(ov, 'CONTROLADO POR PANDILLAS', FX, 1400, 38, da)
            label_text(ov, '(ESTIMADO)', FX, 1448, 28, da, col=GRAYB)

    # ---------------- S5 debate
    if 49.8 < t < 57.6:
        la = env(t, 50.4, 57.3, 0.4, 0.4); ra_ = env(t, 54.7, 57.3, 0.4, 0.4)
        # alternate pulse
        pl = 1 + 0.045 * max(0, math.sin((t - 50.4) * 3.0)) if t < 54.6 else 1 + 0.03 * max(0, math.sin((t - 54.6) * 3.0 + math.pi))
        pr = 1 + 0.045 * max(0, math.sin((t - 54.7) * 3.0))
        if la > 0.01:
            e_ = back(prog(t, 50.4, 0.5))
            place3d(ov, CARD_LEFT, 235 - (1 - e_) * 120, 700, scale=pl * (0.8 + 0.2 * e_), rx=5, ry=16 + 2 * math.sin(t), rz=-3, alpha=la)
        if ra_ > 0.01:
            e_ = back(prog(t, 54.7, 0.5))
            place3d(ov, CARD_RIGHT, 700 + (1 - e_) * 120, 1260, scale=pr * (0.8 + 0.2 * e_), rx=5, ry=-16 + 2 * math.sin(t * 1.1), rz=3, alpha=ra_)
        if la > 0.01 or ra_ > 0.01:
            x, y = cam.ll(-88.9, 13.72)
            if la > 0.01: connector(ov, (x, y), (330, 830), la * 0.8)
            if ra_ > 0.01: connector(ov, (x, y), (620, 1130), ra_ * 0.8)

    # ---------------- Poll
    if t > 57.3:
        na = env(t, 57.6, 99, 0.4, 0.1)
        for i, cp in enumerate(CAPITALS):
            arc_route(ov, SV, cp, cam, t, 57.7 + i * 0.08, 1.2, bend=0.18, comet=True, width=4, alpha=na * 0.9)
        for cp in CAPITALS:
            if t > 58.9:
                x, y = cam.ll(*cp)
                r_ = 5 + 2 * math.sin(t * 5 + x)
                d.ellipse((x - r_, y - r_, x + r_, y + r_), fill=rgba(RED, na), outline=rgba(WHITE, na), width=2)
        qa = env(t, 58.3, 99, 0.35, 0.1)
        if qa > 0.01:
            e_ = back(prog(t, 58.3, 0.5))
            q = Image.new('RGBA', (880, 270), (0, 0, 0, 0))
            qd = ImageDraw.Draw(q)
            qd.rounded_rectangle((2, 2, 876, 266), 18, fill=(6, 10, 18, 215), outline=WHITE + (255,), width=3)
            qd.text((440, 92), '¿COPIARÍAS ESTE', font=font('k', 68), fill=WHITE, anchor='mm')
            qd.text((440, 178), 'MODELO EN TU PAÍS?', font=font('k', 68), fill=RED, anchor='mm')
            place3d(ov, q, FX, 680, scale=0.85 + 0.15 * e_, rx=4, ry=-4 + 3 * math.sin(t), alpha=qa)
        for k, (lab, yv, t0) in enumerate([('SÍ', 1240, 58.8), ('NO', 1385, 59.0)]):
            oa = env(t, t0, 99, 0.3, 0.1)
            if oa > 0.01:
                e_ = back(prog(t, t0, 0.45))
                o = Image.new('RGBA', (680, 120), (0, 0, 0, 0))
                od = ImageDraw.Draw(o)
                od.rounded_rectangle((2, 2, 676, 116), 16, fill=(11, 31, 58, 235), outline=WHITE + (230,), width=2)
                od.ellipse((30, 30, 90, 90), outline=WHITE + (255,), width=5)
                if k == 0:
                    sel = clamp((math.sin(t * 2.2) + 1) / 2)
                else:
                    sel = clamp((math.sin(t * 2.2 + math.pi) + 1) / 2)
                od.ellipse((44, 44, 76, 76), fill=RED + (int(255 * sel),))
                od.text((126, 60), lab, font=font('k', 64), fill=WHITE, anchor='lm')
                od.rectangle((280, 54, 640, 66), fill=(60, 74, 94, 255))
                place3d(ov, o, FX + (1 - e_) * (-300 if k == 0 else 300), yv, scale=1.0 + 0.02 * sel, rx=4, ry=6 if k == 0 else -6, rz=-1.5 if k == 0 else 1.5, alpha=oa)
        ca = env(t, 60.0, 99, 0.35, 0.1)
        if ca > 0.01:
            f = font('k', 44)
            txt = 'Te leo en los comentarios'
            tw = f.getlength(txt) + (64 if EMOJI else 0)
            x0 = FX - tw / 2
            shadow_text(ov, (x0, 1500), txt, f, rgba(WHITE, ca), shadow=0.9 * ca, anchor='lm')
            if EMOJI:
                bob = 6 * math.sin(t * 8)
                e2 = EMOJI.copy(); e2.putalpha(e2.getchannel('A').point(lambda v: int(v * ca)))
                _safe_comp(ov, e2, int(x0 + f.getlength(txt) + 12), int(1500 - 28 + bob))

    draw_subs(ov, t)
    draw_title(ov, t, rng)
    L.alpha_composite(ov)
    # opening fade-in
    if t < 0.35:
        L = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), L, t / 0.35)
    return L.convert('RGB')

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for tt in sys.argv[2:]:
            frame(int(float(tt) * FPS)).save(f'{S}/w/still_{tt}.png')
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(frame(fi).tobytes())
            if fi % 30 == 0: print(out, fi, flush=True)
        p.stdin.close(); p.wait()
