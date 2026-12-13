# Composicion 2D: fondo, glow/neon, desenfoque ligero, etiquetas, subtitulos, flujo, aire, fundido.
# Uso: python comp.py [frame_inicio frame_fin --png]  (sin args: todo el video a ffmpeg)
import json, math, os, sys, glob, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
DUR = 55.954
NFR = int(math.ceil(DUR * FPS))
FR = '/tmp/claude-0/s/995693761875/scratchpad/frames'
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'

def hx(h):
    h = h.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
YEL = hx('#FFD60A'); CYAN = hx('#22D3EE'); WHITE = (255, 255, 255); BLACK = (0, 0, 0)

# ---------------- meta de camara ----------------
META = {}
for p in glob.glob(os.path.join(FR, 'meta_*.jsonl')):
    for line in open(p):
        try:
            r = json.loads(line)
        except Exception:
            continue
        META[r['f']] = r

def projector(f):
    r = META[f]
    M = np.array(r['cam'])
    inv = np.linalg.inv(M)
    k = r['lens'] / 36.0 * H
    sh = r.get('shift', 0.0) * H
    def proj(p):
        pc = inv @ np.array([p[0], p[1], p[2], 1.0])
        d = -pc[2]
        if d <= 0.01:
            return None
        return (W / 2 + pc[0] / d * k, H / 2 - pc[1] / d * k + sh)
    right = M[:3, 0].copy(); right[2] = 0
    n = np.linalg.norm(right); right = right / n if n > 1e-6 else np.array([1.0, 0, 0])
    return proj, r, right

# ---------------- utilidades ----------------
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(a, b, t):
    u = cl((t - a) / (b - a)); return u * u * (3 - 2 * u)
def back(a, b, t):
    u = cl((t - a) / (b - a)); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

_fonts = {}
def font(sz):
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]

def text_img(parts, sz, stroke, shadow=True):
    """parts: [(texto, color)] en una linea -> imagen RGBA recortada"""
    f = font(sz)
    full = ''.join(p[0] for p in parts)
    bb = f.getbbox(full, stroke_width=stroke)
    w = bb[2] - bb[0] + 2 * stroke + 20; h = bb[3] - bb[1] + 2 * stroke + 24
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 10 + stroke - bb[0]; y = 10 + stroke - bb[1]
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        xx = x
        for t, c in parts:
            sd.text((xx + 5, y + 7), t, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
            xx += f.getlength(t)
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        im.alpha_composite(sh)
    xx = x
    for t, c in parts:
        d.text((xx, y), t, font=f, fill=c + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        xx += f.getlength(t)
    return im

def paste_scaled(canvas, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 0.005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if abs(rot) > 0.1:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = im.getchannel('A').point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# ---------------- subtitulos ----------------
KEY = {'hielo', 'golpes', 'remolino', 'motor', 'miles', 'ventilador', 'quemaría', 'vaso', 'dentada', 'rompecabezas', 'giro',
       'cuchillas', 'iguales', 'arriba', 'abajo', 'alturas', 'paredes', 'lados', 'centro', 'pedacito', 'licuadora',
       'comentarios', 'dentro', 'rápido', 'base', 'remolino'}
words = [w for w in json.load(open(os.path.join(HERE, 'words.json')))['words'] if w['type'] == 'word' and not w['text'].startswith('[')]
chunks = []
cur = []
for i, w in enumerate(words):
    cur.append(w)
    t = w['text']
    end_punct = t[-1] in '.,?…!'
    nxt_gap = (words[i + 1]['start'] - w['end']) if i + 1 < len(words) else 9
    if len(cur) >= 4 or end_punct or nxt_gap > 0.35 or (len(cur) >= 3 and len(''.join(x['text'] for x in cur)) > 16):
        chunks.append(cur); cur = []
if cur:
    chunks.append(cur)
SUBS = []
for j, c in enumerate(chunks):
    st = c[0]['start'] - 0.04
    en = chunks[j + 1][0]['start'] - 0.04 if j + 1 < len(chunks) else c[-1]['end'] + 0.4
    en = min(en, c[-1]['end'] + 0.7)
    SUBS.append((st, en, c))
SUB_CACHE = {}
def sub_img(j):
    if j in SUB_CACHE:
        return SUB_CACHE[j]
    c = SUBS[j][2]
    parts = []
    for k, w in enumerate(c):
        t = w['text'].upper()
        core = w['text'].lower().strip('¿?¡!.,…')
        col = YEL if core in KEY else WHITE
        parts.append((t + (' ' if k < len(c) - 1 else ''), col))
    sz = 96
    im = text_img(parts, sz, 11)
    while im.width > 1010 and sz > 60:
        sz -= 6; im = text_img(parts, sz, 10)
    SUB_CACHE[j] = im
    return im

# ---------------- etiquetas ----------------
# (texto, ancla, t_in, t_out, lado(-1 izq/1 der), color)
LABELS = [
    ('TAPA', 'tapa', 6.0, 9.55, 1, WHITE),
    ('VASO', 'vaso', 6.3, 9.55, -1, WHITE),
    ('CUCHILLAS', 'cuchillas_tip', 6.6, 9.55, -1, WHITE),
    ('EMPAQUE', 'empaque', 6.9, 9.55, 1, WHITE),
    ('ACOPLE', 'acople', 7.2, 9.55, 1, WHITE),
    ('BASE', 'base', 7.5, 9.55, 1, WHITE),
    ('MOTOR', 'motor', 7.8, 9.55, -1, WHITE),
    ('VENTILADOR', 'ventilador', 8.1, 9.55, -1, WHITE),
    ('MOTOR', 'motor', 10.04, 13.7, -1, YEL),
    ('VENTILADOR', 'ventilador', 14.16, 16.15, 1, YEL),
    ('ACOPLE', 'acople', 18.96, 23.6, -1, YEL),
    ('CUCHILLAS', 'cuchillas_tip', 25.36, 32.7, -1, YEL),
]
LAB_CACHE = {}
def label_img(txt, col):
    k = (txt, col)
    if k not in LAB_CACHE:
        LAB_CACHE[k] = text_img([(txt, col)], 60, 8)
    return LAB_CACHE[k]

def draw_line(d, p0, p1, width=4):
    d.line([p0, p1], fill=(0, 0, 0, 200), width=width + 4)
    d.line([p0, p1], fill=(255, 255, 255, 255), width=width)

def draw_labels(canvas, ov_glow, t, proj):
    d = ImageDraw.Draw(canvas)
    placed = {-1: [], 1: []}
    items = []
    for (txt, an, ti, to, side, col) in LABELS:
        if not (ti <= t <= to + 0.25):
            continue
        p = proj(ANCH_W[an])
        if p is None:
            continue
        items.append((p[1], txt, an, ti, to, side, col, p))
    items.sort()
    for (py, txt, an, ti, to, side, col, p) in items:
        a_in = ss(ti, ti + 0.25, t); a_out = 1 - ss(to, to + 0.25, t)
        a = a_in * a_out
        if a <= 0.01:
            continue
        im = label_img(txt, col)
        lx = p[0] + side * 150
        ly = p[1] - 40
        # evitar choques verticales en el mismo lado
        for oy in placed[side]:
            if abs(ly - oy) < 78:
                ly = oy + 78
        ly = cl(ly, 470, H - 140)
        placed[side].append(ly)
        # caja de texto a la izquierda/derecha del extremo de la linea
        bx = lx + side * (im.width / 2 - 10)
        bx = cl(bx, im.width / 2 + 10, W - im.width / 2 - 10)
        endx = bx - side * (im.width / 2 - 12)
        g = ss(ti, ti + 0.22, t)
        ex = p[0] + (endx - p[0]) * g; ey = p[1] + (ly + 4 - p[1]) * g
        if a > 0.05:
            draw_line(d, p, (ex, ey))
            r = 9
            d.ellipse([p[0] - r - 3, p[1] - r - 3, p[0] + r + 3, p[1] + r + 3], fill=(0, 0, 0, 220))
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=CYAN + (255,))
            gd = ImageDraw.Draw(ov_glow)
            gd.ellipse([p[0] - 14, p[1] - 14, p[0] + 14, p[1] + 14], fill=CYAN + (200,))
        sc = 0.7 + 0.3 * back(ti + 0.12, ti + 0.4, t)
        paste_scaled(canvas, im, bx, ly, scale=sc, alpha=ss(ti + 0.1, ti + 0.3, t) * a_out)

# anclas en coordenadas de mundo por cuadro (se leen de META)
ANCH_W = {}

# ---------------- particulas de aire ----------------
random.seed(5)
AIR = [(random.uniform(0, 2 * math.pi), random.random(), random.uniform(0.8, 1.3), random.uniform(-0.05, 0.12)) for _ in range(90)]
def draw_air(ov, ovg, t, proj):
    inten = ss(10.7, 11.4, t) * 0.55 + ss(14.0, 14.4, t) * 0.45
    inten *= 1 - ss(16.0, 16.8, t)
    if inten <= 0.01:
        return
    d = ImageDraw.Draw(ov); dg = ImageDraw.Draw(ovg)
    for (phi, ph, sp, dz) in AIR:
        u = (t * 0.9 * sp + ph) % 1.0
        r = 0.32 + 1.25 * u
        ang = phi + u * 0.6
        z = 0.2 + dz + 0.25 * u * dz * 4
        p = proj((r * math.cos(ang), r * math.sin(ang), z))
        if p is None:
            continue
        al = inten * math.sin(math.pi * u)
        rad = 7 - 3 * u
        for k in range(3):  # estela de puntitos
            uu = max(0, u - k * 0.035)
            rr = 0.32 + 1.25 * uu
            q = proj((rr * math.cos(phi + uu * 0.6), rr * math.sin(phi + uu * 0.6), 0.2 + dz + 0.25 * uu * dz * 4))
            if q is None:
                continue
            rk = rad * (1 - k * 0.3)
            d.ellipse([q[0] - rk, q[1] - rk, q[0] + rk, q[1] + rk], fill=CYAN + (int(255 * al * (1 - k * 0.3)),))
        dg.ellipse([p[0] - rad * 2, p[1] - rad * 2, p[0] + rad * 2, p[1] + rad * 2], fill=CYAN + (int(200 * al),))

# ---------------- flujo del remolino ----------------
def loop_pt(s, side, right, jz):
    s2 = 2 * math.pi * s
    rr = 0.27 + 0.19 * math.cos(s2)
    zz = 2.02 + 0.44 * math.sin(s2)
    rr *= 1 + (zz - 1.6) * 0.12
    v = right * rr * side
    return (v[0], v[1], zz + jz)

def arrow_head(d, p, q, col, size=26):
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    a = (q[0], q[1]); b = (q[0] - ux * size - uy * size * 0.6, q[1] - uy * size + ux * size * 0.6)
    c = (q[0] - ux * size + uy * size * 0.6, q[1] - uy * size - ux * size * 0.6)
    d.polygon([a, b, c], fill=col + (255,), outline=(0, 0, 0, 255))

def draw_flow(ov, ovg, t, proj, right, jz):
    inten = ss(34.0, 34.8, t) * (1 - ss(44.5, 46.0, t))
    if inten <= 0.01:
        return
    d = ImageDraw.Draw(ov); dg = ImageDraw.Draw(ovg)
    for side in (-1, 1):
        N = 64
        pts = [proj(loop_pt(i / N, side, right, jz)) for i in range(N + 1)]
        if any(p is None for p in pts):
            continue
        # linea punteada animada
        off = (t * 1.2) % 1.0
        for i in range(N):
            s = i / N
            if ((s * 10 - off * 1.0 * 10 / 10 * 10) % 1.0) < 0.55:
                up = math.cos(2 * math.pi * s) > 0.15  # lado de la pared
                col = WHITE if up else CYAN
                d.line([pts[i], pts[i + 1]], fill=(0, 0, 0, int(200 * inten)), width=11)
                d.line([pts[i], pts[i + 1]], fill=col + (int(255 * inten),), width=6)
                dg.line([pts[i], pts[i + 1]], fill=col + (int(220 * inten),), width=16)
        # flechas que viajan
        for k in range(4):
            s = (k / 4 + t * 0.55) % 1.0
            p = proj(loop_pt(s, side, right, jz)); q = proj(loop_pt(s + 0.02, side, right, jz))
            up = math.cos(2 * math.pi * s) > 0.15
            if p and q:
                arrow_head(d, p, q, WHITE if up else CYAN, size=int(30 * inten) + 4)
    # flecha central hacia abajo
    for k in range(3):
        s = (k / 3 + t * 0.7) % 1.0
        z0 = 2.45 - 0.75 * s
        p = proj((0, 0, z0 + jz)); q = proj((0, 0, z0 - 0.06 + jz))
        if p and q:
            arrow_head(d, p, q, CYAN, size=int(34 * inten) + 4)

# ---------------- alturas de golpe (escena 5) ----------------
def draw_heights(ov, ovg, t, proj, right, jz):
    for (z, t0, col) in ((1.82, 27.6, YEL), (1.565, 29.0, CYAN)):
        a = ss(t0, t0 + 0.3, t) * (1 - ss(32.5, 32.9, t))
        if a <= 0.01:
            continue
        d = ImageDraw.Draw(ov); dg = ImageDraw.Draw(ovg)
        p0 = proj(tuple(-right * 0.62 + np.array([0, 0, z + jz])))
        p1 = proj(tuple(right * 0.62 + np.array([0, 0, z + jz])))
        if not (p0 and p1):
            continue
        n = 14
        for i in range(n):
            if i % 2:
                continue
            a0 = (p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n)
            a1 = (p0[0] + (p1[0] - p0[0]) * (i + 1) / n, p0[1] + (p1[1] - p0[1]) * (i + 1) / n)
            d.line([a0, a1], fill=(0, 0, 0, int(200 * a)), width=10)
            d.line([a0, a1], fill=col + (int(255 * a),), width=5)
            dg.line([a0, a1], fill=col + (int(200 * a),), width=14)
        # destellos de impacto que laten
        for k, side in enumerate((-1, 1)):
            ph = (t * 1.1 + k * 0.5) % 1.0
            if ph < 0.35:
                q = proj(tuple(right * side * 0.4 + np.array([0, 0, z + jz])))
                if q:
                    star(d, dg, q, 22 + 70 * ph, col, a * (1 - ph / 0.35))

def star(d, dg, c, r, col, a):
    if a <= 0.01:
        return
    for k in range(8):
        ang = k * math.pi / 4 + 0.2
        r0 = r * 0.35
        p0 = (c[0] + math.cos(ang) * r0, c[1] + math.sin(ang) * r0)
        p1 = (c[0] + math.cos(ang) * r, c[1] + math.sin(ang) * r)
        d.line([p0, p1], fill=(0, 0, 0, int(180 * a)), width=9)
        d.line([p0, p1], fill=col + (int(255 * a),), width=5)
        dg.line([p0, p1], fill=col + (int(255 * a),), width=14)

# ---------------- fondo ----------------
yy = np.linspace(0, 1, H)[:, None, None]
top = np.array(hx('#0F1724'), np.float32) / 255; bot = np.array(hx('#1E2A3D'), np.float32) / 255
BG = (top * (1 - yy) + bot * yy) * np.ones((1, W, 1), np.float32)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(((X - W / 2) / (W * 0.62)) ** 2 + ((Y - H * 0.52) / (H * 0.6)) ** 2, 0, 1)[..., None]
BLURMASK = np.clip((VIG - 0.35) / 0.65, 0, 1) * 0.85

def back_light(cx, cy):
    g = np.exp(-(((X - cx) / 470) ** 2 + ((Y - cy) / 640) ** 2))[..., None]
    return g * (np.array(hx('#3A6A9E'), np.float32) / 255) * 0.55

def blur_np(a, scale, rad):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    sm = im.resize((W // scale, H // scale), Image.BILINEAR).filter(ImageFilter.GaussianBlur(rad))
    return np.asarray(sm.resize((W, H), Image.BILINEAR), np.float32) / 255

# textos grandes
Q_IMG = text_img([('?', YEL)], 330, 18)
PREG = text_img([('¿QUÉ PREPARAS ', WHITE), ('TÚ?', YEL)], 86, 11)
SIG1 = text_img([('SÍGUENOS PARA VER', WHITE)], 76, 10)
SIG2 = text_img([('MÁS COSAS…', WHITE)], 76, 10)
SIG3 = text_img([('POR DENTRO.', YEL)], 96, 12)
print('anchos', PREG.width, SIG1.width, SIG2.width)

def frame(f):
    t = f / FPS
    proj, meta, right = projector(f)
    for k, v in meta['anch'].items():
        ANCH_W[k] = v
    jz = meta['jarz']
    # fondo + luz trasera siguiendo el centro de la licuadora
    c = proj((0, 0, 1.9 + jz * 0.5))
    cx, cy = (c if c else (W / 2, H * 0.55))
    cx = cl(cx, 200, W - 200); cy = cl(cy, 500, H - 300)
    bg = BG + back_light(cx, cy)
    rgba = np.asarray(Image.open(os.path.join(FR, 'f_%05d.png' % f)).convert('RGBA'), np.float32) / 255
    a = rgba[..., 3:4]
    img = rgba[..., :3] * a + bg * (1 - a)
    # overlays (neon)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ovg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_air(ov, ovg, t, proj)
    draw_flow(ov, ovg, t, proj, right, jz)
    draw_heights(ov, ovg, t, proj, right, jz)
    # destello del hielo roto
    if 3.33 < t < 4.1:
        p = proj((-0.26, -0.14, 1.72 + jz))
        if p:
            u = (t - 3.33) / 0.77
            d = ImageDraw.Draw(ov); dg = ImageDraw.Draw(ovg)
            star(d, dg, p, 40 + 160 * u, CYAN, 1 - u)
            star(d, dg, p, 20 + 90 * u, WHITE, 1 - u)
    # glow: partes brillantes + neon
    lum = img.max(axis=2, keepdims=True)
    bright = img * np.clip((lum - 0.55) / 0.45, 0, 1)
    og = np.asarray(ovg, np.float32) / 255
    gsrc = bright * 0.8 + og[..., :3] * og[..., 3:4]
    glow = blur_np(gsrc, 4, 9) * 0.9 + blur_np(gsrc, 8, 14) * 0.6
    img = 1 - (1 - img) * (1 - np.clip(glow, 0, 1))
    # desenfoque ligero en bordes + viñeta
    bl = blur_np(img, 2, 2.2)
    img = img * (1 - BLURMASK) + bl * BLURMASK
    img = img * (1 - 0.32 * VIG)
    # overlays nitidos
    o = np.asarray(ov, np.float32) / 255
    img = o[..., :3] * o[..., 3:4] + img * (1 - o[..., 3:4])
    canvas = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    # etiquetas
    lab = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_labels(lab, Image.new('RGBA', (W, H), (0, 0, 0, 0)), t, proj)
    canvas.alpha_composite(lab)
    # signo de pregunta animado (gancho)
    if t < 3.1:
        s = back(0.05, 0.45, t) * (1 - ss(2.75, 3.05, t))
        paste_scaled(canvas, Q_IMG, 800 + 14 * math.sin(t * 3), 640 + 18 * math.sin(t * 4.2), scale=max(s, 0.01), rot=12 * math.sin(t * 2.6))
    # pregunta al publico
    if 49.35 < t < 53.2:
        s = back(49.4, 49.85, t) * (1 - ss(52.9, 53.15, t))
        paste_scaled(canvas, PREG, W / 2, 1520 + 10 * math.sin(t * 3.5), scale=max(s, 0.01) * (1 + 0.03 * math.sin(t * 6)))
    # frase final
    if t > 53.15:
        s1 = back(53.2, 53.55, t); s2 = back(53.9, 54.3, t)
        s3 = back(55.15, 55.45, t)
        paste_scaled(canvas, SIG1, W / 2, 1400, scale=max(s1, 0.01), alpha=ss(53.15, 53.3, t))
        paste_scaled(canvas, SIG2, W / 2, 1500, scale=max(s2, 0.01), alpha=ss(53.85, 54.0, t))
        paste_scaled(canvas, SIG3, W / 2, 1615, scale=max(s3, 0.01), alpha=ss(55.1, 55.2, t))
    # subtitulos arriba al centro
    if t < 53.12:
        for j, (st, en, c) in enumerate(SUBS):
            if st <= t < en:
                im = sub_img(j)
                u = (t - st)
                sc = 0.82 + 0.18 * back(st, st + 0.2, t)
                paste_scaled(canvas, im, W / 2, 255, scale=sc, alpha=ss(st, st + 0.08, t))
    out = np.asarray(canvas.convert('RGB'), np.float32)
    # fundido a negro final
    fade = ss(55.45, DUR - 0.02, t)
    if fade > 0:
        out = out * (1 - fade)
    return out.astype(np.uint8)

if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[3] == '--png':
        for f in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
            Image.fromarray(frame(f)).save('/tmp/claude-0/s/995693761875/scratchpad/comp_%05d.png' % f)
        sys.exit()
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/995693761875/scratchpad/main_lossless.mkv'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
    for f in range(NFR):
        p.stdin.write(frame(f).tobytes())
        if f % 100 == 0:
            print('comp', f, flush=True)
    p.stdin.close(); p.wait()
    print('done')
