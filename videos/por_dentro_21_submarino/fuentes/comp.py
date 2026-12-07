"""Compositor numpy + Pillow (+cv2 para desenfoques). Uso: comp.py START END [camjson]"""
import sys, json, math, time, os, glob, re
import numpy as np, cv2, OpenEXR
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tl import *

D = '/tmp/claude-0/s/199535344599/scratchpad/sub'
W, H = 1080, 1920
FB = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
FXB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FSB = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
YEL = (255, 206, 31)
cv2.setNumThreads(4)

def hx(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s) if s > 0.3 else a
CYAN = hx('#22D3EE'); YELc = hx('#FFC81E')

def load_cam():
    cam = {}
    for p in sorted(glob.glob(f'{D}/work/cam_*.json')):
        if 'test' in p and len(sys.argv) <= 3: continue
        cam.update(json.load(open(p)))
    if len(sys.argv) > 3:
        cam.update(json.load(open(sys.argv[3])))
    return cam
CAM = load_cam()
SUBS = json.load(open(f'{D}/work/subs.json'))['subs']
for sb in SUBS:
    if sb['s'] < 60: sb['keys'] = [k for k in sb['keys'] if 'DENTRO' not in k]

# ================================================================ fondo estático (una vez)
def make_bg():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = hx('#0F1724') * (1 - y) + hx('#1E2A3D') * y
    bg = np.repeat(bg, W, axis=1).copy()
    hor = 1430
    fy = np.clip((np.arange(H) - hor) / 140, 0, 1).astype(np.float32)[:, None, None]
    bg = bg * (1 - 0.45 * fy) + hx('#0A0F18') * 0.45 * fy
    g = Image.new('L', (W, H), 0); d = ImageDraw.Draw(g)
    vx = W / 2
    for i in range(-30, 31):
        d.line([(vx + i * 10, hor), (vx + i * 230, H + 400)], fill=255, width=2)
    for dd in range(4, 70):
        yy = hor + 2000 / dd
        d.line([(0, yy), (W, yy)], fill=255, width=2)
    ga = np.asarray(g, np.float32)[..., None] / 255
    fade = np.clip((np.arange(H) - hor) / 380, 0, 1).astype(np.float32)[:, None, None]
    bg += ga * fade * 0.07 * hx('#7FB6FF')
    hz = np.exp(-((np.arange(H) - hor) / 60.0) ** 2).astype(np.float32)[:, None, None]
    bg += hz * 0.05 * hx('#6FA8FF')
    return np.clip(bg, 0, 1), hor
BG, HOR = make_bg()

def giant(word):
    f = ImageFont.truetype(FB, 560)
    b = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), word, font=f)
    im = Image.new('L', (b[2] - b[0] + 200, 760), 0)
    ImageDraw.Draw(im).text((100 - b[0], 80 - b[1]), word, font=f, fill=255)
    return blur(np.asarray(im, np.float32) / 255, 14)
GIANT = {'SUBMARINO': giant('SUBMARINO'), 'PRESIÓN': giant('PRESIÓN')}

def rays():
    out = []
    rng = np.random.default_rng(3)
    for k in range(5):
        im = np.zeros((H // 4, W // 4), np.float32)
        x0 = rng.uniform(0.05, 0.95) * W / 4; ang = rng.uniform(-0.35, 0.1); w0 = rng.uniform(8, 22)
        pts = np.array([[x0 - w0, -10], [x0 + w0, -10], [x0 + w0 * 3 + math.tan(ang) * H / 4, H / 4 * 0.85],
                        [x0 - w0 * 3 + math.tan(ang) * H / 4, H / 4 * 0.85]], np.int32)
        cv2.fillPoly(im, [pts], 1.0)
        im *= np.linspace(1, 0, H // 4, dtype=np.float32)[:, None] ** 1.3
        out.append(cv2.resize(blur(im, 6), (W, H)))
    return out
RAYS = rays()

def arc_sprite(color, cx, cy, r, a0, a1, width):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=255, width=width)
    core = np.asarray(im, np.float32) / 255
    glow = blur(core, 10) * 1.6 + blur(core, 30) * 1.2 + core * 0.9
    return glow[..., None] * np.array(color, np.float32)
ARC_Y = arc_sprite(hx('#FFC81E') * 0.5, -260, 330, 520, 300, 420, 7)
ARC_C = arc_sprite(hx('#22D3EE') * 0.5, W + 240, H - 460, 560, 120, 240, 7)

def radial(size, sigma):
    yy, xx = np.mgrid[-size:size, -size:size].astype(np.float32)
    return np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2))
BACK = radial(900, 320)[..., None]
SPR = {s: radial(int(s * 4) + 2, s) for s in (1.5, 2.5, 4, 6)}

def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    return np.clip(1 - 0.55 * np.clip(r - 0.45, 0, 1) ** 1.4 * 1.6, 0.35, 1)[..., None].astype(np.float32)
VIG = vignette()

# partículas cian del océano (suben más rápido cuando el submarino baja)
RNG = np.random.default_rng(11)
NP_ = 120
PX = RNG.uniform(0, W, NP_); PY = RNG.uniform(0, H, NP_); PS = RNG.choice([1.5, 2.5, 4], NP_, p=[0.5, 0.35, 0.15])
PB = RNG.uniform(0.25, 1.0, NP_); PPH = RNG.uniform(0, 6.28, NP_)
OFF = np.zeros(NF + 2)
for i in range(1, NF + 2):
    t = i / FPS
    vz = (sub_z(t) - sub_z(t - 1 / FPS)) * FPS          # velocidad vertical del submarino
    OFF[i] = OFF[i - 1] + (18 - vz * 260) / FPS

def add_sprite(dst, spr, cx, cy, color, k):
    h, w = spr.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xa >= xb or ya >= yb: return
    s = spr[ya - y0:yb - y0, xa - x0:xb - x0]
    if s.ndim == 2: s = s[..., None]
    dst[ya:yb, xa:xb] += s * np.array(color, np.float32) * k

def beam(angle_deg, cx, cy, width, length=2800):
    im = np.zeros((H // 2, W // 2), np.float32)
    a = math.radians(angle_deg)
    dx, dy = math.sin(a) * length / 4, -math.cos(a) * length / 4
    cv2.line(im, (int(cx / 2 - dx), int(cy / 2 - dy)), (int(cx / 2 + dx), int(cy / 2 + dy)), 1.0, max(1, int(width / 2)), cv2.LINE_AA)
    im = blur(im, width * 0.45) * 1.3 + blur(im, width * 1.5) * 0.8
    return cv2.resize(im, (W, H))

# ================================================================ textos
def font(p, s): return ImageFont.truetype(p, s)
_DR = ImageDraw.Draw(Image.new('L', (1, 1)))
def clean(w): return re.sub(r'[¿?¡!.,…:*]', '', w)

def text_rgba(words, fpath, size, stroke, keys=(), gradient=False, maxw=1000, spacing=0.26, color=(255, 255, 255), keycol=YEL):
    f = font(fpath, size)
    while True:
        sp = size * spacing
        ws = [_DR.textbbox((0, 0), w, font=f, stroke_width=stroke) for w in words]
        tw = sum(b[2] - b[0] for b in ws) + sp * (len(words) - 1)
        if tw <= maxw or size < 24: break
        size = int(size * 0.94); f = font(fpath, size); stroke = max(2, int(stroke * 0.94)) if stroke else 0
    hh = int(size * 1.35 + stroke * 2)
    im = Image.new('RGBA', (int(tw) + 4 * stroke + 8, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 2 * stroke + 4
    kc = [clean(k) for k in keys]
    for w, b in zip(words, ws):
        col = keycol if clean(w) in kc else color
        d.text((x - b[0], stroke + size * 0.1), w, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += b[2] - b[0] + sp
    if gradient:
        a = np.asarray(im, np.float32).copy()
        g = np.linspace(0, 1, a.shape[0])[:, None]
        if keys == 'ALLYEL':
            pass
        for c, (c0, c1) in enumerate(zip((255, 255, 255), (255, 200, 40))):
            a[..., c] = c0 * (1 - g) + c1 * g
        im = Image.fromarray(a.astype(np.uint8))
    return im

def shadow(im, k=0.75, r=12):
    a = np.asarray(im.getchannel('A'))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(Image.fromarray((a * k).astype(np.uint8)))
    pad = r * 3
    big = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); big.paste(sh, (pad, pad))
    return big.filter(ImageFilter.GaussianBlur(r))

def paste(canvas, im, cx, cy, alpha=1.0, scale=1.0, blur_r=0.0):
    if alpha <= 0.003: return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if blur_r > 0.3:
        pad = int(blur_r * 3)
        big = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); big.paste(im, (pad, pad))
        im = big.filter(ImageFilter.GaussianBlur(blur_r))
    if alpha < 1:
        a = im.getchannel('A').point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))) if (
        cx - im.width / 2 >= 0 and cy - im.height / 2 >= 0 and cx + im.width / 2 <= W and cy + im.height / 2 <= H) else _paste_clip(canvas, im, cx, cy)

def _paste_clip(canvas, im, cx, cy):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    canvas.alpha_composite(layer)

# ---- palabras clave grandes al centro (palabra por palabra)
def CW(t, word, y, size=150, yellow=False):
    im = text_rgba([word], FB, size, 0, gradient=not yellow, color=YEL if yellow else (255, 255, 255))
    return (t, im, shadow(im), y)
def line_group(t_end, items):
    # items: lista de (t, palabra, y, size, yellow) -> se reparten horizontalmente por línea
    lines = {}
    for it in items:
        lines.setdefault(it[2], []).append(it)
    out = []
    for y, its in lines.items():
        ims = [text_rgba([w], FB, sz, 0, gradient=not yl, color=YEL if yl else (255, 255, 255)) for _, w, _, sz, yl in its]
        gap = 28
        tot = sum(i.width for i in ims) + gap * (len(ims) - 1)
        sc_ = min(1.0, 1010 / tot)
        x = W / 2 - tot * sc_ / 2
        for (tt, w, _, sz, yl), im in zip(its, ims):
            if sc_ < 1: im = im.resize((int(im.width * sc_), int(im.height * sc_)), Image.LANCZOS)
            out.append((tt, im, shadow(im), x + im.width / 2, y))
            x += im.width + gap * sc_
    return (t_end, out)

CENTRAL = [
    line_group(5.3, [(2.05, 'SE', 1330, 150, False), (2.24, 'HUNDE', 1330, 150, False),
                     (2.48, 'A', 1490, 150, False), (2.62, 'PROPÓSITO', 1490, 150, True)]),
    line_group(9.7, [(8.55, 'ABRIRLO', 1420, 190, False)]),
    line_group(30.4, [(28.28, 'MÁS', 1450, 150, False), (28.58, 'PESADO', 1450, 150, True)]),
    line_group(36.7, [(35.28, 'FLOTA', 1450, 170, True)]),
    line_group(39.0, [(38.26, 'PRESIÓN', 1440, 170, True)]),
    line_group(51.3, [(49.95, 'ESCUCHA', 1450, 170, True)]),
    line_group(61.6, [(58.78, '¿TE', 1230, 112, False), (58.95, 'ATREVERÍAS', 1230, 112, False),
                      (59.26, 'A', 1360, 112, False), (59.4, 'VIVIR', 1360, 112, False),
                      (59.58, 'MESES', 1530, 220, True),
                      (60.06, 'BAJO', 1700, 112, False), (60.34, 'EL', 1700, 112, False), (60.5, 'MAR?', 1700, 112, False)]),
]

# ---- subtítulos (arriba al centro)
SUB_IM = [text_rgba(s['words'], FB, 84, 8, keys=s['keys'], maxw=960) for s in SUBS]

# ---- etiquetas flotantes
def parse_label(s):
    words = s.split(' '); keys = [clean(w) for w in words if w.startswith('**')]
    words = [w.replace('**', '') for w in words]
    return text_rgba(words, FXB, 54, 6, keys=keys, maxw=640)
LABELS = [
    (9.6, 12.95, 'phull', 'Casco **interior** de acero'),
    (11.55, 12.95, 'interior', 'Literas y **control**'),
    (13.1, 16.5, 'tank_f', 'Tanque de **lastre**'),
    (13.35, 16.5, 'tank_a', 'Tanque de **lastre**'),
    (14.5, 16.5, 'trim', 'Tanques de **compensación**'),
    (16.65, 18.8, 'bowplanes', '**Timón** de proa'),
    (16.9, 18.8, 'stern', '**Timón** en cruz'),
    (17.15, 18.8, 'sailplanes', '**Timón** de vela'),
    (18.9, 19.9, 'prop', '**Hélice** con su eje'),
    (19.0, 19.9, 'motor', '**Motor** eléctrico'),
    (19.1, 19.9, 'battery', '**Baterías**'),
    (19.95, 21.7, 'masts', 'Mástiles y **periscopio**'),
    (21.8, 23.2, 'sonar', '**Sonar** esférico'),
    (24.4, 26.8, 'vent_f', '**Válvulas** abiertas'),
    (31.3, 35.3, 'bottles', 'Aire **comprimido**'),
    (55.1, 58.5, 'o2', 'Máquina de **oxígeno**'),
]
LAB_IM = [parse_label(l[3]) for l in LABELS]

# ---- esquinas
CORN = [
    (0.0, ['CÓMO|FUNCIONA|POR DENTRO', 'BAJO|EL|MAR', '01|EL|GANCHO', 'SE HUNDE|A|PROPÓSITO']),
    (8.3, ['PIEZA|POR|PIEZA', 'VISTA|EXPLOTADA|3D', '02|LAS|PIEZAS', 'CÓMO|FUNCIONA|POR DENTRO']),
    (23.2, ['BAJO|EL|MAR', 'LASTRE|AGUA|Y AIRE', '03|BAJAR|Y SUBIR', 'CÓMO|FUNCIONA|POR DENTRO']),
    (36.6, ['BAJO|EL|MAR', '+1 ATM|CADA|10 M', '04|LA|PRESIÓN', 'PIEZA|POR|PIEZA']),
    (47.2, ['BAJO|EL|MAR', 'SIN LUZ|SOLO|SONIDO', '05|EL|SONAR', 'CÓMO|FUNCIONA|POR DENTRO']),
    (54.9, ['PIEZA|POR|PIEZA', 'AGUA|A|OXÍGENO', '06|EL|AIRE', 'BAJO|EL|MAR']),
    (58.7, ['CÓMO|FUNCIONA|POR DENTRO', 'BAJO|EL|MAR', '07|LA|PREGUNTA', 'PIEZA|POR|PIEZA']),
]
def corner_im(texts):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(FSB, 21); col = (138, 147, 163, 215)
    for (x, y, al), txt in zip([(44, 44, 'l'), (W - 44, 44, 'r'), (44, H - 44 - 3 * 27, 'l'), (W - 44, H - 44 - 3 * 27, 'r')], texts):
        for i, l in enumerate(txt.split('|')):
            b = d.textbbox((0, 0), l, font=f)
            xx = x if al == 'l' else x - (b[2] - b[0])
            d.text((xx, y + i * 27), l, font=f, fill=col)
    return im
CORN_IM = [(t, corner_im(c)) for t, c in CORN]

# ---- contadores
def counter_im(txt, size, col=(255, 255, 255), stroke=0, f=FB):
    return text_rgba(txt.split(' '), f, size, stroke, color=col, maxw=1000, spacing=0.22)
SMALL = {k: counter_im(k, 40, (170, 182, 198), 0, FXB) for k in ('PROFUNDIDAD', 'CADA 10 M', 'TONELADAS POR M²', 'PRESIÓN TOTAL')}
NUMCACHE = {}
def num_im(txt, size, col):
    k = (txt, size, col)
    if k not in NUMCACHE: NUMCACHE[k] = counter_im(txt, size, col)
    return NUMCACHE[k]

# ---- siluetas para el sonar (montaña submarina y ballena)
def silhouettes():
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    pts = [(-20, H), (60, 1640), (170, 1700), (280, 1520), (360, 1590), (470, 1420), (560, 1500), (640, 1460), (760, 1620), (860, 1590), (980, 1700), (1100, 1680), (1100, H)]
    d.polygon(pts, fill=255)
    wl = Image.new('L', (W, H), 0); d = ImageDraw.Draw(wl)
    cx, cy = 260, 560
    d.ellipse([cx - 190, cy - 52, cx + 150, cy + 50], fill=255)
    d.polygon([(cx + 120, cy - 30), (cx + 260, cy - 8), (cx + 260, cy + 12), (cx + 120, cy + 34)], fill=255)
    d.polygon([(cx + 250, cy), (cx + 320, cy - 60), (cx + 300, cy + 2), (cx + 320, cy + 58)], fill=255)
    d.polygon([(cx - 40, cy + 30), (cx + 10, cy + 100), (cx + 30, cy + 34)], fill=255)
    d.ellipse([cx - 210, cy - 40, cx - 120, cy + 44], fill=255)
    return blur(np.asarray(m, np.float32) / 255, 1.5), blur(np.asarray(wl, np.float32) / 255, 1.5), (560, 1520), (cx, cy)
MOUNT, WHALE, MOUNT_C, WHALE_C = silhouettes()
def edge(a):
    return np.clip(a - cv2.erode(a, np.ones((5, 5), np.uint8)), 0, 1)
MOUNT_E, WHALE_E = edge(MOUNT), edge(WHALE)
PINGS = [50.0, 51.25, 52.5, 53.75]
PING_V = 1150.0

IMPACTS = [2.62, 38.26, 46.0]
TRANS = [8.38, 23.05, 54.9, 58.82]

# ================================================================ utilidades
def load_A(f):
    ex = OpenEXR.File(f'{D}/frames_a/a_{f:04d}.exr')
    c = z = None
    for p in ex.parts:
        for k, v in p.channels.items():
            if 'Combined' in k: c = v.pixels.astype(np.float32)
            if k.endswith('.Z') or k.endswith('Depth.Z') or k == 'Z': z = v.pixels.astype(np.float32)
    a = np.clip(c[..., 3:4], 0, 1)
    rgb = np.clip(c[..., :3] / np.maximum(a, 1e-4), 0, None)
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    rgb = np.clip(rgb, 0, 1) * a
    return rgb, a, z

def depth_blur(rgb, a, z, zf, strength):
    if z is None: return rgb, a
    zz = np.where(a[..., 0] > 0.02, z, np.nan)
    zz = np.nan_to_num(zz, nan=zf * 1.5, posinf=zf * 1.5)
    coc = np.clip(np.abs(zz - zf) / np.maximum(zz, 0.1) * strength, 0, 1)
    coc = blur(coc, 6)[..., None]
    pm = np.concatenate([rgb, a], -1)
    small = cv2.resize(pm, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    b1 = cv2.resize(blur(small, 1.4), (W, H)); b2 = cv2.resize(blur(small, 3.8), (W, H))
    w1 = np.clip(coc * 2, 0, 1); w2 = np.clip(coc * 2 - 1, 0, 1)
    out = pm * (1 - w1) + b1 * w1
    out = out * (1 - w2) + b2 * w2
    return out[..., :3], out[..., 3:4]

def shift(img, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderValue=0)

def bubble(dst, x, y, r, k, col=(0.75, 0.95, 1.0)):
    if k <= 0.01: return
    cv2.circle(dst, (int(x * 4), int(y * 4)), int(r * 4), tuple(float(c * k) for c in col), 2 * 4 // 3 + 1, cv2.LINE_AA, shift=2)
    add_sprite(dst, SPR[1.5], x - r * 0.35, y - r * 0.35, (1, 1, 1), 0.5 * k)

def arrow(dst, p0, p1, col, k, th=7):
    p0 = np.array(p0); p1 = np.array(p1)
    d = p1 - p0; L = np.linalg.norm(d) + 1e-6; u = d / L; n = np.array([-u[1], u[0]])
    hb = p1 - u * 30
    c = tuple(float(v * k) for v in col)
    cv2.line(dst, tuple(int(v) for v in p0), tuple(int(v) for v in hb), c, th, cv2.LINE_AA)
    tri = np.array([p1, hb + n * 18, hb - n * 18], np.int32)
    cv2.fillConvexPoly(dst, tri, c, cv2.LINE_AA)

def polyline_pt(pts, u):
    pts = np.array(pts); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    s = u * L
    for i, l in enumerate(seg):
        if s <= l or i == len(seg) - 1:
            return pts[i] + (pts[i + 1] - pts[i]) * min(s / max(l, 1e-6), 1)
        s -= l

# ================================================================ fotograma
def comp(f):
    info = CAM[str(f)]
    t = f / FPS
    Pp = lambda k: np.array([info[k][0] * W, info[k][1] * H])
    vis = lambda k, m=0.04: m < info[k][0] < 1 - m and m < info[k][1] < 1 - m and info[k][2] > 0
    dark = 1 - 0.42 * win(t, 47.5, 55.0, 0.8, 0.7)
    # ---------------- fondo
    img = BG.copy()
    # palabra gigante de fondo
    wpres = win(t, 36.6, 47.2, 0.6, 0.6)
    for word, k in (('SUBMARINO', 1 - wpres), ('PRESIÓN', wpres)):
        if k < 0.01: continue
        g = GIANT[word]; gh, gw = g.shape
        x0 = int(W / 2 - gw / 2 + 140 * math.sin(t * 0.11) - 30 * t % 1 * 0)
        x0 = int(-((t * 22) % 1) * 0 + W / 2 - gw / 2 + 160 * math.sin(t * 0.13))
        y0 = 470 - gh // 2
        xa, xb = max(x0, 0), min(x0 + gw, W)
        img[y0:y0 + gh, xa:xb] += g[:, xa - x0:xb - x0, None] * 0.075 * hx('#DDE6F5') * k
    # rayos de luz desde arriba
    rl = np.zeros((H, W), np.float32)
    for i, r in enumerate(RAYS):
        rl += r * (0.5 + 0.5 * math.sin(t * (0.3 + 0.07 * i) + i * 1.7))
    img += rl[..., None] * hx('#7FD8F0') * 0.06
    # arcos de neón lentos
    ang = 7 * math.sin(t * 0.45)
    img += cv2.warpAffine(ARC_Y, cv2.getRotationMatrix2D((-260, 330), ang, 1.0), (W, H)) * (0.8 + 0.2 * math.sin(t * 2.1))
    img += cv2.warpAffine(ARC_C, cv2.getRotationMatrix2D((W + 240, H - 460), -ang * 1.2, 1.0), (W, H)) * (0.8 + 0.2 * math.cos(t * 1.7))
    img *= dark
    # siluetas del sonar
    sil = win(t, 47.6, 55.0, 1.0, 0.8)
    if sil > 0.01:
        img = img * (1 - MOUNT[..., None] * 0.55 * sil) + MOUNT[..., None] * hx('#0B1424') * 0.55 * sil
        img = img * (1 - WHALE[..., None] * 0.6 * sil) + WHALE[..., None] * hx('#0B1424') * 0.6 * sil
    # luz de fondo detrás del objeto
    cx, cy = Pp('center')
    add_sprite(img, BACK, cx, cy, hx('#4F86FF') * (1 - rings_glow(t)) + hx('#FFC84A') * rings_glow(t), 0.17)
    # haces en X (impacto)
    for ti in IMPACTS:
        imp = sm((t - ti) / 0.08) * (1 - sm((t - ti - 0.1) / 0.75))
        if imp > 0.01:
            sx, sy = Pp('sub')
            bx = beam(34, sx, sy, 26) + beam(-34, sx, sy, 26)
            img += bx[..., None] * hx('#FFE27A') * 0.8 * imp
    # partículas cian (fondo)
    pl = np.zeros((H, W, 3), np.float32)
    off = OFF[min(f, NF)]
    for i in range(NP_):
        y = (PY[i] - off * (0.5 + PB[i])) % (H + 40) - 20
        x = PX[i] + 14 * math.sin(t * 0.6 + PPH[i])
        add_sprite(pl, SPR[PS[i]], x, y, CYAN, 0.55 * PB[i] * (0.7 + 0.3 * math.sin(t * 2 + PPH[i])))
    img += pl * dark
    # ---------------- objeto
    rgb, a, z = load_A(f)
    zf = info['dist']
    rgb, a = depth_blur(rgb, a, z, zf, 1.4 if zf < 6 else 0.7)
    rgb = rgb * (0.78 + 0.22 * dark)
    B = cv2.imread(f'{D}/frames_b/b_{f:04d}.png')[..., ::-1].astype(np.float32) / 255
    dm_s = ((B[..., 2] > 0.5) & (B[..., 0] < 0.15) & (B[..., 1] < 0.15)).astype(np.float32)
    B[dm_s > 0.5] = 0
    glow = cv2.resize(B, (W, H), interpolation=cv2.INTER_LINEAR)
    dmask = cv2.resize(dm_s, (W, H), interpolation=cv2.INTER_LINEAR)
    focus = focus_amount(t)
    if focus > 0.01 and dmask.max() > 0.5:
        m = blur(cv2.dilate(dmask, np.ones((15, 15), np.uint8)), 8)[..., None]
        rgb = rgb * (1 - 0.66 * focus * (1 - m))
    # reflejo en el piso
    rows = np.where(a[..., 0].max(axis=1) > 0.2)[0]
    if len(rows):
        fy = max(rows[-1] + 30, HOR)
        if fy < H - 60:
            refl = np.concatenate([rgb, a], -1)[::-1].copy()
            refl = shift(refl, 0, 2 * fy - H + 1)
            rr = np.arange(H, dtype=np.float32)
            fall = (np.clip(1 - (rr - fy) / 480, 0, 1) * (rr > fy))[:, None, None]
            refl = blur(refl, 5) * fall * 0.18
            img = img * (1 - refl[..., 3:4]) + refl[..., :3]
    # luz de borde
    a2 = a[..., 0]
    rim = blur(np.clip(a2 - shift(a2, 7, 9), 0, 1), 1.5)[..., None]
    rgb = rgb + rim * a * hx('#9CC8FF') * 0.5
    img = img * (1 - a) + rgb
    # borde amarillo de la pieza destacada
    if focus > 0.01:
        e = np.clip(cv2.dilate(dmask, np.ones((9, 9), np.uint8)) - dmask, 0, 1)
        glow += e[..., None] * YELc * focus * 1.25
        img += e[..., None] * YELc * focus * 0.6
    # ---------------- efectos (agua, aire, presión, sonar, oxígeno)
    fx = np.zeros((H, W, 3), np.float32)
    ppu = max(info.get('ppu', 100), 20)
    fil = filling(t); blo = blowing(t); vo = valve_open(t)
    for k in ('f', 'a'):
        if fil > 0.01 and vis('open_' + k, -0.1):
            o = Pp('open_' + k); c = Pp('tc_' + k)
            for i in range(16):   # chorros de agua (puntitos cian) entrando por abajo
                u = (i / 16 + t * 1.3) % 1
                p = o + np.array([0, 0.9 * ppu]) * (1 - u) * 0.6 + (c - o) * u * 0.9 + np.array([math.sin(i * 2.3) * 0.12 * ppu, 0])
                add_sprite(fx, SPR[2.5], p[0], p[1], CYAN * 1.3, fil * sm(u * 5) * sm((1 - u) * 4))
        if vo > 0.01 and fil > 0.01 and vis('vent_' + k, -0.1):
            v = Pp('vent_' + k)
            for i in range(10):   # burbujas de aire escapando arriba
                u = (i / 10 + t * 0.8) % 1
                bubble(fx, v[0] + math.sin(u * 9 + i) * 0.1 * ppu, v[1] - u * 2.6 * ppu, 3 + 6 * u + (i % 3), vo * fil * (1 - u) * sm(u * 8))
        if blo > 0.01:
            pts = [np.array([q[0] * W, q[1] * H]) for q in info['pipe_' + k]]
            for i in range(12):   # aire comprimido (puntitos blancos) por las tuberías
                u = (i / 12 + t * 0.9) % 1
                p = polyline_pt(pts, u)
                add_sprite(fx, SPR[2.5], p[0], p[1], (1, 1, 1), 1.4 * blo * sm(u * 6) * sm((1 - u) * 6))
            if vis('open_' + k, -0.1):
                o = Pp('open_' + k)
                for i in range(14):   # agua expulsada hacia abajo
                    u = (i / 14 + t * 1.1) % 1
                    p = o + np.array([math.sin(i * 1.7) * 0.25 * ppu * u, u * 1.6 * ppu])
                    add_sprite(fx, SPR[2.5], p[0], p[1], CYAN * 1.3, blo * (1 - u) * sm(u * 6))
    # flechas de presión
    pr = win(t, 38.25, 47.2, 0.5, 0.6)
    if pr > 0.01:
        c = Pp('sub'); hxv = (Pp('nose') - Pp('tail')) / 2 * 1.1; hyv = (Pp('top') - Pp('bot')) / 2 * 2.3
        n_ = 18
        for i in range(n_):
            th = i / n_ * math.tau
            dirv = hxv * math.cos(th) + hyv * math.sin(th)
            pulse = 0.08 * math.sin(t * 5 - i * 0.5) - 0.06 * win(t, 44.0, 47.2)
            tip = c + dirv * (1.18 + pulse); base = c + dirv * (1.62 + pulse)
            arrow(fx, base, tip, (0.75, 0.95, 1.0), 1.1 * pr * sm((t - 38.25 - i * 0.03) / 0.4))
    # sonar: ondas concéntricas y eco
    if sil > 0.01 and vis('sonar', -0.2):
        s0 = Pp('sonar')
        for tp in PINGS:
            dt = t - tp
            if 0 < dt < 2.2:
                r = dt * PING_V
                for j in range(3):
                    rj = r - j * 38
                    if rj > 5:
                        cv2.circle(fx, (int(s0[0]), int(s0[1])), int(rj), tuple(float(v) for v in CYAN * 1.1 * (1 - dt / 2.2) * (1 - j * 0.3)), 4, cv2.LINE_AA)
            for sc_, ce, E in ((MOUNT_C, MOUNT_C, MOUNT_E), (WHALE_C, WHALE_C, WHALE_E)):
                dist = np.linalg.norm(np.array(ce) - s0)
                th_ = tp + dist / PING_V
                de = t - th_
                if 0 < de < 1.4:
                    fx += E[..., None] * CYAN * 1.6 * (1 - de / 1.4) * sil
                    re_ = de * PING_V * 0.8
                    cv2.circle(fx, (int(ce[0]), int(ce[1])), int(re_ + 10), tuple(float(v) for v in CYAN * 0.7 * (1 - de / 1.4)), 3, cv2.LINE_AA)
        fx += (MOUNT_E + WHALE_E)[..., None] * CYAN * 0.18 * sil
    # oxígeno: entra agua, salen burbujas cian
    ox = win(t, 55.2, 58.6, 0.4, 0.4)
    if ox > 0.01:
        pi_, pc, po = Pp('o2_in'), Pp('o2_cell'), Pp('o2_out')
        for i in range(10):
            u = (i / 10 + t * 0.7) % 1
            p = pi_ + (Pp('o2') - pi_) * u
            add_sprite(fx, SPR[4], p[0], p[1], CYAN * 0.8, ox * sm(u * 5) * sm((1 - u) * 5))
        for i in range(12):
            u = (i / 12 + t * 0.55) % 1
            p = pc + (po - pc) * u + np.array([math.sin(u * 8 + i) * 12, -u * 40])
            bubble(fx, p[0], p[1], 5 + 7 * u, ox * sm(u * 6) * (1 - u) * 1.3, (0.3, 0.95, 1.0))
    img += fx
    glow += fx * 0.8
    # ---------------- bloom y destellos
    g4 = cv2.resize(glow, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bloom = blur(g4, 2) * 0.9 + blur(g4, 7) * 0.8 + blur(g4, 18) * 0.7
    bloom = cv2.resize(bloom, (W, H), interpolation=cv2.INTER_LINEAR)
    streak = cv2.resize(cv2.blur(g4, (101, 1)), (W, H), interpolation=cv2.INTER_LINEAR)
    img += glow * 0.55 + bloom * 0.85 + streak * 0.3
    for ti in IMPACTS:
        fl = sm((t - ti) / 0.05) * (1 - sm((t - ti - 0.05) / 0.35))
        img += fl * 0.16
    # transiciones: barrido con desenfoque + destello
    for ti in TRANS:
        k = math.exp(-((t - ti) / 0.16) ** 2)
        if k > 0.02:
            img = img * (1 - k * 0.8) + cv2.blur(img, (int(9 + 90 * k), 1)) * k * 0.8
            img += k * 0.12
    img = np.clip(img * VIG, 0, 1)
    out = Image.fromarray((img * 255 + 0.5).astype(np.uint8)).convert('RGBA')

    # ---------------- textos 2D
    # contadores
    def counter(val_txt, size, col, y, a_, label=None, ly=None):
        if a_ <= 0.01: return
        im = num_im(val_txt, size, col)
        paste(out, shadow(im, 0.7, 10), W / 2, y + 6, a_)
        paste(out, im, W / 2, y, a_)
        if label:
            paste(out, SMALL[label], W / 2, ly, a_)
    a_ = win(t, -1.0, 6.3, 0.2, 0.5)
    if a_ > 0.01:
        v = 300 * eio(t / 3.3) if t < 3.6 else 300 * (1 - eio((t - 3.9) / 1.8))
        counter(f'{int(round(v))} M', 96, (255, 255, 255), 1772, a_, 'PROFUNDIDAD', 1700)
    a_ = win(t, 39.05, 41.5, 0.25, 0.3)
    if a_ > 0.01:
        pop = 1 + 0.08 * max(0, math.sin((t - 39.05) * 6)) * (1 - sm((t - 39.6) / 0.5))
        im = num_im('+1 ATMÓSFERA', 96, YEL)
        paste(out, shadow(im), W / 2, 1640, a_); paste(out, im, W / 2, 1636, a_, pop)
        paste(out, SMALL['CADA 10 M'], W / 2, 1745, a_)
    a_ = win(t, 41.55, 45.0, 0.25, 0.35)
    if a_ > 0.01:
        u = eio((t - 41.6) / 0.9)
        counter(f'{int(round(300 * u))} M', 104, (255, 255, 255), 1630, a_, 'PROFUNDIDAD', 1555)
        na = int(round(1 + 30 * u))
        im = num_im(f'≈ {na} ATMÓSFERA' + ('S' if na != 1 else ''), 60, YEL)
        paste(out, shadow(im), W / 2, 1738, a_); paste(out, im, W / 2, 1734, a_)
    a_ = win(t, 45.3, 47.3, 0.2, 0.35)
    if a_ > 0.01:
        u = eio((t - 45.45) / 0.75)
        counter(f'{int(round(300 * u))}', 150, YEL, 1630, a_)
        paste(out, SMALL['TONELADAS POR M²'], W / 2, 1735, a_)
    # palabras clave centrales
    for t_end, items in CENTRAL:
        if t < items[0][0] - 0.1 or t > t_end + 0.1: continue
        fo = 1 - sm((t - (t_end - 0.35)) / 0.35)
        for (tt, im, sh, x, y) in items:
            k = sm((t - tt) / 0.22)
            if k <= 0: continue
            scl = 1.15 - 0.15 * k
            paste(out, sh, x, y + 10, k * fo, scl, (1 - k) * 16)
            paste(out, im, x, y, k * fo, scl, (1 - k) * 16)
    # etiquetas flotantes
    placed = []
    for (t0, t1, anc, _), im in zip(LABELS, LAB_IM):
        lab = win(t, t0, t1, 0.25, 0.3)
        if lab < 0.01 or not vis(anc): continue
        ax, ay = Pp(anc)
        lx = ax - 330 if ax > W / 2 else ax + 330
        lx = min(max(lx, im.width / 2 + 30), W - im.width / 2 - 30)
        ly = min(max(ay - 200, 420), 1560)
        for _ in range(8):
            if any(abs(ly - py) < 92 and abs(lx - px) < (im.width + pw) / 2 for px, py, pw in placed):
                ly += 100 if ay > H / 2 else -100
        placed.append((lx, ly, im.width))
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        kk = sm((t - t0) / 0.4)
        sx0, sy0 = lx, ly + im.height / 2 - 8
        ex, ey = sx0 + (ax - sx0) * kk, sy0 + (ay - sy0) * kk
        d.line([(sx0, sy0), (ex, ey)], fill=(255, 255, 255, int(230 * lab)), width=3)
        d.ellipse([ex - 9, ey - 9, ex + 9, ey + 9], outline=(255, 206, 31, int(255 * lab)), width=3)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(255, 206, 31, int(255 * lab)))
        out.alpha_composite(ov)
        paste(out, shadow(im, 0.6, 8), lx, ly + 4, lab)
        paste(out, im, lx, ly, lab, 0.92 + 0.08 * sm((t - t0) / 0.25))
    # subtítulos arriba al centro (no durante la pregunta)
    q = win(t, 58.72, 61.0, 0.12, 0.12)
    for sb, im in zip(SUBS, SUB_IM):
        if sb['s'] <= t < sb['e']:
            k = sm((t - sb['s']) / 0.12) * (1 - sm((t - (sb['e'] - 0.08)) / 0.08)) * (1 - q)
            pop = 0.86 + 0.14 * sm((t - sb['s']) / 0.14) + 0.04 * math.sin(min((t - sb['s']) / 0.16, 1) * math.pi)
            paste(out, im, W / 2, 262, k, pop)
    # esquinas (cambian por escena)
    for i, (tc, im) in enumerate(CORN_IM):
        tn = CORN_IM[i + 1][0] if i + 1 < len(CORN_IM) else 99
        k = sm((t - tc) / 0.4) if i else 1.0
        k *= 1 - sm((t - tn) / 0.4)
        if k > 0.01:
            if k < 1:
                im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * k)))
            out.alpha_composite(im)
    o = np.asarray(out.convert('RGB'), np.float32)
    o *= 1 - sm((t - 64.45) / 0.5)
    return Image.fromarray(o.astype(np.uint8))

if __name__ == '__main__':
    if sys.argv[1] == 'list':
        frames = [int(x) for x in sys.argv[2].split(',')]
    else:
        frames = range(int(sys.argv[1]), int(sys.argv[2]))
    times = []
    for f in frames:
        t0 = time.time()
        comp(f).save(f'{D}/comp/c_{f:04d}.png', compress_level=1)
        times.append(time.time() - t0)
        print('COMP', f, round(times[-1], 2), flush=True)
