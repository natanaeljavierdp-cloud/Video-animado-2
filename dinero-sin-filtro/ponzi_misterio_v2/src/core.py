import math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 1080, 1920
FPS = 24
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'dl', 'tex')
CACHE = os.path.join(ROOT, 'cache')
os.makedirs(CACHE, exist_ok=True)

BG = (14, 15, 14)
GREEN = (31, 163, 91)
BONE = (247, 245, 240)
GREY = (138, 138, 138)
RED = (217, 59, 48)
INK = (17, 17, 17)

F_SUB = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
F_BOLD = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
F_MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf'
F_TYPE = '/usr/share/fonts/opentype/courier-prime/Courier Prime Bold.otf'
F_TYPE_R = '/usr/share/fonts/opentype/courier-prime/Courier Prime.otf'
F_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'

_fonts = {}
def font(path, size):
    k = (path, int(size))
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, int(size))
    return _fonts[k]

# ---------------- easing / helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, t):
    return a + (b - a) * t

def smooth(t):
    t = clamp(t); return t * t * (3 - 2 * t)

def ease_out(t):
    t = clamp(t); return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t); return t ** 3

def ease_io(t):
    t = clamp(t); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2

def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)

def back_out(t, s=1.70158):
    t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1

def noise1(t, seed=0, freqs=(0.13, 0.31, 0.57)):
    """smooth pseudo-random signal in [-1,1]"""
    v = 0; amp = 0
    for i, f in enumerate(freqs):
        a = 1.0 / (i + 1)
        v += a * math.sin(t * f * 2 * math.pi + seed * 1.7 + i * 2.3) * math.cos(t * f * 1.37 * math.pi + seed * 0.9 + i)
        amp += a
    return v / amp

# ---------------- textures
_tex = {}
def tex(name, size=None, tint=None, bright=1.0, contrast=1.0):
    key = (name, size, tint, bright, contrast)
    if key in _tex:
        return _tex[key]
    d = os.path.join(TEX, name)
    f = [x for x in os.listdir(d) if x.endswith('.jpg')][0]
    im = Image.open(os.path.join(d, f)).convert('RGB')
    if size:
        # tile if needed
        tw, th = size
        base = im
        if tw > base.width or th > base.height:
            big = Image.new('RGB', (max(tw, base.width), max(th, base.height)))
            for yy in range(0, big.height, base.height):
                for xx in range(0, big.width, base.width):
                    big.paste(base, (xx, yy))
            base = big
        im = base.crop((0, 0, tw, th))
    a = np.asarray(im).astype(np.float32) / 255.0
    if contrast != 1.0:
        m = a.mean(axis=(0, 1), keepdims=True)
        a = (a - m) * contrast + m
    a = a * bright
    if tint is not None:
        lum = a.mean(axis=2, keepdims=True)
        a = lum * (np.array(tint, np.float32) / 255.0)[None, None, :] * 2.0 * 0.5 + a * 0.0
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    _tex[key] = out
    return out

def tex_tinted(name, size, color, strength=1.0, detail=1.0):
    """multiply-style tint: color * (luminance normalized around 1)"""
    base = tex(name, size)
    a = np.asarray(base).astype(np.float32) / 255.0
    lum = a.mean(axis=2, keepdims=True)
    lum = (lum - lum.mean()) * detail + 1.0
    c = np.array(color, np.float32)[None, None, :] / 255.0
    out = c * lum
    out = out * strength + a * (1 - strength)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def fbm_noise(w, h, scale=64, octaves=4, seed=0):
    rng = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp = 1.0; tot = 0
    s = scale
    for o in range(octaves):
        sw, sh = max(2, int(w / s) + 2), max(2, int(h / s) + 2)
        n = rng.rand(sh, sw).astype(np.float32)
        im = Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im).astype(np.float32) / 255.0 * amp
        tot += amp; amp *= 0.5; s /= 2
    return out / tot

def radial(w, h, cx, cy, r, power=2.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return np.clip(1 - d, 0, 1) ** power

def rgba_from(arr_rgb, alpha):
    a = np.dstack([np.clip(arr_rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')

def glow_img(w, h, color, power=2.0, alpha=1.0):
    g = radial(w, h, w / 2, h / 2, min(w, h) / 2, power)
    rgb = np.ones((h, w, 3), np.float32) * np.array(color, np.float32)
    return rgba_from(rgb, g * 255 * alpha)

def shadow_of(im, blur=12, opacity=0.6, grow=0):
    a = im.split()[-1]
    if grow:
        a = a.filter(ImageFilter.MaxFilter(grow * 2 + 1))
    a = a.point(lambda v: int(v * opacity))
    pad = blur * 3
    sh = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    m = Image.new('L', sh.size, 0); m.paste(a, (pad, pad))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    sh.putalpha(m)
    return sh, pad

# ---------------- camera & layers
FOCAL = 1000.0

class Cam:
    def __init__(self, x=0, y=0, z=0, roll=0.0, zoom=1.0, focus=1000.0, ap=0.0):
        self.x, self.y, self.z, self.roll, self.zoom, self.focus, self.ap = x, y, z, roll, zoom, focus, ap

class Layer:
    """img: RGBA, placed with its center at world (x,y) at depth z. res = image pixels per world unit."""
    def __init__(self, img, x=0, y=0, z=1000, res=1.0, rot=0.0, alpha=1.0, blur_extra=0.0, add=False, nodof=False, scale=1.0):
        self.img, self.x, self.y, self.z, self.res, self.rot, self.alpha = img, x, y, z, res, rot, alpha
        self.blur_extra, self.add, self.nodof, self.scale = blur_extra, add, nodof, scale

def _affine(layer, cam):
    d = layer.z - cam.z
    if d <= 1:
        return None
    s = FOCAL / d * cam.zoom * layer.scale
    px = s / layer.res
    iw, ih = layer.img.size
    # img coords (u,v) -> local centered -> rotate by layer.rot -> scale -> world offset -> roll
    cr, sr = math.cos(math.radians(layer.rot)), math.sin(math.radians(layer.rot))
    A = np.array([[cr, -sr], [sr, cr]]) * px
    b = np.array([(layer.x - cam.x) * s, (layer.y - cam.y) * s])
    rc, rs = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
    R = np.array([[rc, -rs], [rs, rc]])
    A = R @ A
    b = R @ b + np.array([W / 2, H / 2])
    # local centered: u - iw/2
    b = b - A @ np.array([iw / 2, ih / 2])
    return A, b, s

def blur_amount(layer, cam):
    if layer.nodof or cam.ap <= 0:
        return layer.blur_extra
    d = layer.z - cam.z
    fd = max(1.0, cam.focus - cam.z)
    return min(40.0, cam.ap * abs(1.0 - fd / d)) + layer.blur_extra

def render_layer(canvas, layer, cam):
    """canvas: RGBA Image W x H. composite layer onto it."""
    if layer.alpha <= 0.003:
        return
    r = _affine(layer, cam)
    if r is None:
        return
    A, b, s = r
    iw, ih = layer.img.size
    corners = np.array([[0, 0], [iw, 0], [0, ih], [iw, ih]], np.float64)
    sc = corners @ A.T + b
    blur = blur_amount(layer, cam)
    pad = int(blur * 3) + 2
    x0 = int(math.floor(sc[:, 0].min())) - pad; x1 = int(math.ceil(sc[:, 0].max())) + pad
    y0 = int(math.floor(sc[:, 1].min())) - pad; y1 = int(math.ceil(sc[:, 1].max())) + pad
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    # if blurring, render the padded region (clamped loosely) so blur has context
    rx0, ry0 = max(x0, -pad), max(y0, -pad)
    rx1, ry1 = min(x1, W + pad), min(y1, H + pad)
    ow, oh = rx1 - rx0, ry1 - ry0
    if ow <= 0 or oh <= 0:
        return
    Ainv = np.linalg.inv(A)
    # screen (X,Y) = A*(u,v)+b => (u,v) = Ainv*((X,Y)-b); X = x + rx0
    c = Ainv @ (np.array([rx0, ry0]) - b)
    coeffs = (Ainv[0, 0], Ainv[0, 1], c[0], Ainv[1, 0], Ainv[1, 1], c[1])
    down = abs(np.linalg.det(A)) ** 0.5
    src = layer.img
    resample = Image.BICUBIC if down > 0.6 else Image.BILINEAR
    if down < 0.45:
        # pre-reduce for antialias
        f = max(1, int(1 / down / 1.2))
        if f > 1:
            src = layer.img.reduce(f)
            S = np.diag([f, f])
            A2 = A @ S
            Ainv = np.linalg.inv(A2)
            c = Ainv @ (np.array([rx0, ry0]) - b)
            coeffs = (Ainv[0, 0], Ainv[0, 1], c[0], Ainv[1, 0], Ainv[1, 1], c[1])
    out = src.transform((ow, oh), Image.AFFINE, coeffs, resample=resample)
    if blur > 0.6:
        out = out.convert('RGBa')
        if blur > 6:
            f = 2 if blur < 16 else 4
            sm = out.resize((max(1, ow // f), max(1, oh // f)), Image.BILINEAR)
            sm = sm.filter(ImageFilter.GaussianBlur(blur / f))
            out = sm.resize((ow, oh), Image.BILINEAR)
        else:
            out = out.filter(ImageFilter.GaussianBlur(blur))
        out = out.convert('RGBA')
    if layer.alpha < 0.999:
        a = out.split()[-1].point(lambda v, k=layer.alpha: int(v * k))
        out.putalpha(a)
    # crop to visible
    crop = out.crop((cx0 - rx0, cy0 - ry0, cx1 - rx0, cy1 - ry0))
    if layer.add:
        base = canvas.crop((cx0, cy0, cx1, cy1))
        ba = np.asarray(base).astype(np.float32)
        ca = np.asarray(crop).astype(np.float32)
        ba[..., :3] = np.minimum(255, ba[..., :3] + ca[..., :3] * (ca[..., 3:4] / 255.0))
        canvas.paste(Image.fromarray(ba.astype(np.uint8), 'RGBA'), (cx0, cy0))
    else:
        canvas.alpha_composite(crop, (cx0, cy0))

def compose(layers, cam, bg=BG):
    canvas = Image.new('RGBA', (W, H), bg + (255,))
    for L in sorted(layers, key=lambda l: -l.z):
        render_layer(canvas, L, cam)
    return canvas

def screen_pos(x, y, z, cam):
    d = z - cam.z
    s = FOCAL / d * cam.zoom
    X = (x - cam.x) * s; Y = (y - cam.y) * s
    rc, rs = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
    return W / 2 + rc * X - rs * Y, H / 2 + rs * X + rc * Y, s

def handheld(t, amt=1.0, seed=0):
    return (noise1(t * 1.0, seed) * 9 * amt, noise1(t * 1.1, seed + 5) * 9 * amt, noise1(t * 0.8, seed + 11) * 0.35 * amt)

# ---------------- post FX (numpy float)
_vig = None
def vignette():
    global _vig
    if _vig is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.60)) ** 2)
        _vig = np.clip(1 - 0.78 * np.clip(d - 0.45, 0, 1) ** 1.4 * 1.6, 0.12, 1).astype(np.float32)[..., None]
    return _vig

_grain = None
def grain(i):
    global _grain
    if _grain is None:
        rng = np.random.RandomState(7)
        _grain = []
        for k in range(10):
            g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
            gi = Image.fromarray(np.clip(g * 40 + 128, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
            _grain.append((np.asarray(gi).astype(np.float32) - 128) / 40.0)
    return _grain[i % 10]

def bloom(arr, thr=0.78, strength=0.55, radius=28):
    """arr float 0..1 HxWx3"""
    lum = arr.max(axis=2)
    m = np.clip((lum - thr) / (1 - thr), 0, 1)[..., None] * arr
    im = Image.fromarray((m * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(radius / 4))
    b = np.asarray(im.resize((W, H), Image.BILINEAR)).astype(np.float32) / 255.0
    return arr + b * strength

def beam_layer(t, x0, y0, ang_deg, spread_deg, length, color=(200, 255, 220), inten=0.22, seed=0):
    """volumetric light beam with drifting smoke (additive float array HxWx3)."""
    key = ('beam', x0, y0, ang_deg, spread_deg, length)
    y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
    dx, dy = x - x0, y - y0
    ang = np.degrees(np.arctan2(dy, dx))
    da = np.abs((ang - ang_deg + 180) % 360 - 180)
    dist = np.sqrt(dx * dx + dy * dy)
    cone = np.clip(1 - da / spread_deg, 0, 1) ** 1.6
    fall = np.clip(1 - dist / length, 0, 1) ** 1.2
    b = cone * fall
    # smoke modulation: two scrolling noise fields
    n = smoke_field(t, seed)
    b = b * (0.55 + 0.9 * n)
    im = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    a = np.asarray(im).astype(np.float32)[..., None] / 255.0
    return a * (np.array(color, np.float32) / 255.0) * inten

_smoke = None
def smoke_field(t, seed=0):
    global _smoke
    if _smoke is None:
        _smoke = [fbm_noise(W // 4 * 2, H // 4 * 2, scale=90, octaves=4, seed=s) for s in range(3)]
    a = _smoke[seed % 3]
    h, w = H // 4, W // 4
    ox = int((t * 9) % w); oy = int((t * 5) % h)
    n1 = a[oy:oy + h, ox:ox + w]
    b = _smoke[(seed + 1) % 3]
    ox2 = int((w - (t * 6) % w)); oy2 = int((t * 3) % h)
    n2 = b[oy2:oy2 + h, ox2 % w:ox2 % w + w]
    if n2.shape != (h, w):
        n2 = b[:h, :w]
    return (n1 * 0.6 + n2 * 0.4)

def grade(arr, lift=BG, green_shadow=0.03, sat=0.9, contrast=1.16):
    lum = arr.mean(axis=2, keepdims=True)
    arr = lum + (arr - lum) * sat
    arr = (arr - 0.5) * contrast + 0.5
    lf = np.array(lift, np.float32) / 255.0
    arr = arr * (1 - lf) + lf
    sh = np.clip(1 - lum * 2.2, 0, 1)
    arr = arr + sh * np.array([0, green_shadow, green_shadow * 0.4], np.float32)
    return arr

def leak(t, side=0, color=GREEN, inten=0.25):
    """green light leak blob drifting at frame edge (float add HxWx3)"""
    cx = (W * 1.05 if side == 0 else -W * 0.05) + noise1(t, 3) * 120
    cy = H * (0.3 + 0.25 * noise1(t * 0.5, 9))
    g = radial(W // 4, H // 4, cx / 4, cy / 4, 260, 1.8)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    a = np.asarray(im).astype(np.float32)[..., None] / 255.0
    return a * np.array(color, np.float32) / 255.0 * inten

def post(canvas, fi, t, beams=None, leak_amt=0.0, leak_side=0, flash=0.0, flash_color=(255, 255, 250), red_flash=0.0,
         bloom_amt=0.5, desat=0.0, sat=0.92, extra_add=None, mult=None, raw=False):
    arr = np.asarray(canvas.convert('RGB')).astype(np.float32) / 255.0
    if mult is not None:
        arr = arr * mult
    if beams is not None:
        arr = arr + beams
    if extra_add is not None:
        arr = arr + extra_add
    if leak_amt > 0:
        arr = arr + leak(t, leak_side, inten=leak_amt)
    arr = bloom(arr, strength=bloom_amt)
    arr = grade(arr, sat=sat * (1 - desat))
    arr = arr * vignette()
    if red_flash > 0:
        arr = arr + np.array(RED, np.float32) / 255.0 * red_flash * (0.5 + 0.5 * (1 - vignette()))
    if flash > 0:
        arr = arr * (1 - flash) + np.array(flash_color, np.float32) / 255.0 * flash
    arr = arr + grain(fi)[..., None] * 0.013
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

# ---------------- dust particles
class Dust:
    def __init__(self, n=70, seed=1, area=(-700, -1100, 700, 1100), zr=(300, 1500)):
        rng = random.Random(seed)
        self.p = [(rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3]), rng.uniform(*zr), rng.uniform(1.5, 4.5),
                   rng.uniform(0, 6.28), rng.uniform(0.3, 1.0)) for _ in range(n)]
        self.dot = {}

    def sprite(self, r):
        r = max(2, int(r))
        if r not in self.dot:
            self.dot[r] = glow_img(r * 4, r * 4, BONE, 1.6)
        return self.dot[r]

    def layers(self, t, bright=1.0):
        out = []
        for (x, y, z, r, ph, b) in self.p:
            xx = x + math.sin(t * 0.3 + ph) * 40 + t * 6
            yy = y + math.cos(t * 0.23 + ph * 1.3) * 30 - t * 8
            tw = 0.5 + 0.5 * math.sin(t * 1.7 + ph * 3)
            out.append(Layer(self.sprite(r * 2), xx, yy, z, res=1.0, alpha=0.45 * b * tw * bright, add=True))
        return out

# ---------------- typewriter text
def typed_text(text, size, color=BONE, fontpath=F_TYPE, nchars=None, seed=3, ink=True, spacing=0):
    f = font(fontpath, size)
    rng = random.Random(seed)
    n = len(text) if nchars is None else max(0, min(len(text), nchars))
    bbox = f.getbbox('M')
    cw = f.getlength('M') + spacing
    w = int(cw * len(text) + size); h = int(size * 1.6)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ch in enumerate(text[:n]):
        dy = rng.uniform(-size * 0.03, size * 0.03)
        a = int(255 * rng.uniform(0.82, 1.0))
        d.text((size * 0.3 + i * cw, size * 0.2 + dy), ch, font=f, fill=color + (a,))
    if ink:
        a = np.asarray(im).astype(np.float32)
        nz = fbm_noise(w, h, scale=6, octaves=2, seed=seed)
        a[..., 3] *= np.clip(0.55 + nz * 0.8, 0, 1)
        im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return im

def text_img(text, size, color, fontpath=F_SUB, stroke=0, stroke_color=(0, 0, 0), pad=20):
    f = font(fontpath, size)
    bb = f.getbbox(text, stroke_width=stroke)
    w = bb[2] - bb[0] + pad * 2; h = bb[3] - bb[1] + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), text, font=f, fill=color + (255,) if len(color) == 3 else color,
           stroke_width=stroke, stroke_fill=stroke_color)
    return im

def neon(im, color, radius=18, strength=1.6):
    """add glow around an RGBA text image"""
    pad = radius * 2
    big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    a = big.split()[-1].filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: min(255, int(v * strength)))
    g = Image.new('RGBA', big.size, color + (0,))
    g.putalpha(a)
    g2 = Image.new('RGBA', big.size, color + (0,))
    g2.putalpha(big.split()[-1].filter(ImageFilter.GaussianBlur(radius / 3)))
    out = Image.new('RGBA', big.size, (0, 0, 0, 0))
    out.alpha_composite(g); out.alpha_composite(g2); out.alpha_composite(big)
    return out

def paste_center(canvas, im, cx, cy, alpha=1.0, scale=1.0, rot=0.0):
    if alpha <= 0.003:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    # clip
    canvas.alpha_composite(im, (0, 0), (0, 0)) if False else None
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    w = min(im.width - sx0, canvas.width - dx0); h = min(im.height - sy0, canvas.height - dy0)
    if w > 0 and h > 0:
        canvas.alpha_composite(im.crop((sx0, sy0, sx0 + w, sy0 + h)), (dx0, dy0))

def pool_mask(cx, cy, r, floor=0.25, power=1.4, ry=None):
    q = 4
    y, x = np.mgrid[0:H // q, 0:W // q].astype(np.float32) * q
    ry = ry or r
    d = np.sqrt(((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2)
    m = floor + (1 - floor) * np.clip(1 - d, 0, 1) ** power
    im = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im).astype(np.float32)[..., None] / 255.0

def vblur(img, amount):
    """vertical motion blur via squash-stretch resampling"""
    if amount < 1.5:
        return img
    k = max(1, int(amount))
    sm = img.resize((W, max(8, H // k)), Image.BILINEAR)
    return sm.resize((W, H), Image.BICUBIC)

def hblur(img, amount):
    if amount < 1.5:
        return img
    k = max(1, int(amount))
    sm = img.resize((max(8, W // k), H), Image.BILINEAR)
    return sm.resize((W, H), Image.BICUBIC)

def place(img, z, sx, sy, sw, rot=0.0, **kw):
    s0 = FOCAL / z
    wx = (sx - W / 2) / s0; wy = (sy - H / 2) / s0
    res = img.width / (sw / s0)
    return Layer(img, wx, wy, z, res=res, rot=rot, **kw)
