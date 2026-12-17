import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import os, math

ROOT = '/tmp/claude-0/s/288245316906/scratchpad/fil'
TEX = ROOT + '/dl'
CACHE = ROOT + '/cache'
os.makedirs(CACHE, exist_ok=True)
W, H, FPS = 1080, 1920, 24

NAVY = np.array([14, 26, 43], np.float32) / 255
GOLD = np.array([154, 116, 50], np.float32) / 255
GOLD_HI = np.array([232, 190, 110], np.float32) / 255
CREAM = np.array([247, 244, 236], np.float32) / 255

F_SERIF = '/usr/share/fonts/truetype/freefont/FreeSerif.ttf'
F_SERIF_B = '/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf'
F_SERIF_I = '/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf'
F_SERIF_BI = '/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf'
F_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
F_XBOLD = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'

_fonts = {}


def font(path, size):
    k = (path, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]


def load_tex(name, kind='Color', size=None):
    im = Image.open(f'{TEX}/{name}/{name}_2K-JPG_{kind}.jpg').convert('RGB')
    if size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def tile_tex(name, kind, w, h, scale=1.0):
    """tile texture to w x h, scale = texture pixel size multiplier"""
    t = Image.open(f'{TEX}/{name}/{name}_2K-JPG_{kind}.jpg').convert('RGB')
    s = int(2048 * scale)
    t = t.resize((s, s), Image.LANCZOS)
    out = Image.new('RGB', (w, h))
    for y in range(0, h, s):
        for x in range(0, w, s):
            out.paste(t, (x, y))
    return np.asarray(out, np.float32) / 255


def fbm(h, w, seed=0, octaves=6, base=4, persist=0.55):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gs = base * (2 ** o)
        gh = max(2, int(gs * h / max(h, w)) + 2)
        gw = max(2, int(gs * w / max(h, w)) + 2)
        g = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC)
        acc += amp * np.asarray(im)
        tot += amp
        amp *= persist
    acc /= tot
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc


def shade_normal(nrm_rgb, L, strength=1.0):
    n = nrm_rgb * 2 - 1
    n[..., 2] = np.abs(n[..., 2])
    L = np.array(L, np.float32)
    L = L / np.linalg.norm(L)
    d = np.clip((n * L).sum(-1), 0, 1)
    flat = L[2]
    s = d / (flat + 1e-6)
    return 1 + (s - 1) * strength


def to_rgba_img(rgb, alpha=None):
    rgb = np.clip(rgb, 0, 1)
    if alpha is None:
        alpha = np.ones(rgb.shape[:2], np.float32)
    a = np.clip(alpha, 0, 1)
    arr = np.dstack([rgb, a[..., None]]) * 255
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')


def save(img, name):
    img.save(f'{CACHE}/{name}.png')


def load(name):
    return Image.open(f'{CACHE}/{name}.png')


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return float(x * x * (3 - 2 * x))


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return float(0.5 - 0.5 * math.cos(math.pi * x))


def lerp(a, b, t):
    return a + (b - a) * t


def catmull(points, n=12, closed=True):
    pts = list(points)
    if closed:
        P = [pts[-1]] + pts + pts[:2]
    else:
        P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [np.array(P[j], np.float32) for j in (i - 1, i, i + 1, i + 2)]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(tuple(q))
    if not closed:
        out.append(tuple(P[-2]))
    return out
