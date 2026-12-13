import numpy as np, json, math, sys, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
FPS = 24
MAIN = 59.5
NF = int(MAIN * FPS)
D = '/tmp/claude-0/s/611935390629/scratchpad/work/'
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50)
GOLD_L = (214, 176, 98); GOLD_XL = (240, 214, 150)
GREEN1 = (143, 167, 122); GREEN2 = (176, 192, 146); GREEN3 = (110, 138, 100); GREEN_D = (84, 110, 82)
BLUE_R = (160, 186, 200)
F_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
F_XB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
F_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
F_SERIF_I = '/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf'
if not os.path.exists(F_BLACK): F_BLACK = F_XB
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, t): return a + (b - a) * t
def mixc(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

# ------------------------------------------------------------------ utilidades de dibujo
SS = 2  # supersampling para capas estáticas
class Canvas:
    def __init__(s, w, h, bg=(0, 0, 0, 0)):
        s.w, s.h = w, h
        s.im = Image.new('RGBA', (w * SS, h * SS), bg); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * SS, y * SS) for x, y in pts]
    def poly(s, pts, fill=None, outline=None, width=2):
        s.d.polygon(s.P(pts), fill=fill)
        if outline: s.d.line(s.P(pts + [pts[0]]), fill=outline, width=int(width * SS), joint='curve')
    def ell(s, cx, cy, rx, ry, fill=None, outline=None, width=2):
        s.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=fill,
                    outline=outline, width=int(width * SS) if outline else 0)
    def line(s, pts, fill, width=2): s.d.line(s.P(pts), fill=fill, width=int(width * SS), joint='curve')
    def rect(s, x0, y0, x1, y1, fill=None, outline=None, width=2, r=0):
        s.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill, outline=outline,
                              width=int(width * SS) if outline else 0)
    def get(s): return s.im.resize((s.w, s.h), Image.LANCZOS)

def blob_pts(cx, cy, r, n=48, amp=0.08, seed=0, sx=1, sy=1, phase=0):
    rg = np.random.default_rng(seed); a1, a2, a3 = rg.uniform(0, 6, 3)
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        rr = r * (1 + amp * math.sin(3 * th + a1 + phase) + amp * 0.6 * math.sin(5 * th + a2 - phase * 1.3)
                  + amp * 0.4 * math.sin(7 * th + a3))
        pts.append((cx + rr * math.cos(th) * sx, cy + rr * math.sin(th) * sy))
    return pts

def radial(w, h, cx, cy, r, color, alpha=1.0, power=2.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power * alpha
    arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = color; arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')

def vgrad(w, h, c1, c2, stops=None):
    t = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(c1)[None, None] * (1 - t) + np.array(c2)[None, None] * t)
    arr = np.repeat(arr, w, 1).astype(np.uint8)
    return Image.fromarray(arr, 'RGB').convert('RGBA')

def paper(w, h, base=CREAM, seed=1):
    rg = np.random.default_rng(seed)
    n = rg.normal(0, 1, (h // 4, w // 4)).astype(np.float32)
    n = np.array(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) - 128
    arr = np.array(base, np.float32)[None, None] + n[..., None] * 0.12
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    glow = np.clip(1 - np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.42) / h) ** 2) * 1.6, 0, 1)
    arr += glow[..., None] * np.array([6, 4, -2], np.float32)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGB').convert('RGBA')

# ------------------------------------------------------------------ cámara / capas
LW, LH = 1240, 2200  # capas más grandes que el cuadro para mover la cámara
def cam_layer(img, cx, cy, zoom, rot=0.0):
    """Coloca la capa img (cualquier tamaño) con el punto (cx,cy) de la capa en el centro del cuadro."""
    a = math.cos(rot) / zoom; b = math.sin(rot) / zoom
    # mapea pixel de salida (X,Y) -> capa
    c = cx - a * (W / 2) - b * (H / 2)
    f = cy + b * (W / 2) - a * (H / 2)
    return img.transform((W, H), Image.AFFINE, (a, b, c, -b, a, f), resample=Image.BICUBIC)

def place(frame, sprite, x, y, scale=1.0, rot=0.0, alpha=1.0):
    """pega sprite centrado en (x,y)"""
    sp = sprite
    if scale != 1.0:
        sw, sh = max(1, int(sp.width * scale)), max(1, int(sp.height * scale))
        sp = sp.resize((sw, sh), Image.BICUBIC)
    if rot: sp = sp.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        al = sp.getchannel('A').point(lambda v: int(v * alpha)); sp = sp.copy(); sp.putalpha(al)
    frame.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2))) if (0 <= int(x - sp.width / 2) and 0 <= int(y - sp.height / 2) and int(x + sp.width / 2) <= W and int(y + sp.height / 2) <= H) else frame.paste(sp, (int(x - sp.width / 2), int(y - sp.height / 2)), sp)

def text_sprite(txt, fnt, fill, stroke=0, stroke_fill=None, glow=None, glow_r=18, pad=40):
    bb = fnt.getbbox(txt, stroke_width=stroke)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    if glow:
        g = Image.new('RGBA', (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.text((pad - bb[0], pad - bb[1]), txt, font=fnt, fill=glow + (255,), stroke_width=stroke + 6)
        g = g.filter(ImageFilter.GaussianBlur(glow_r)); g.alpha_composite(im); im = g
    return im

def add_glow(frame, sprite_alpha_img, color, x, y, alpha):
    pass

# ------------------------------------------------------------------ elementos
def draw_tree(c, cx, base_y, s=1.0, canopy=GREEN1, canopy2=GREEN2, outline=GOLD, seed=3):
    tw = 46 * s
    trunk = [(cx - tw, base_y), (cx - tw * 0.55, base_y - 260 * s), (cx - tw * 1.6, base_y - 380 * s),
             (cx - tw * 1.2, base_y - 395 * s), (cx, base_y - 300 * s), (cx + tw * 1.3, base_y - 400 * s),
             (cx + tw * 1.7, base_y - 385 * s), (cx + tw * 0.55, base_y - 260 * s), (cx + tw, base_y)]
    c.poly(trunk, fill=(150, 118, 84, 255), outline=outline, width=3)
    c.line([(cx, base_y - 20 * s), (cx, base_y - 280 * s)], fill=(120, 92, 62, 255), width=3)
    rg = np.random.default_rng(seed)
    blobs = [(0, -560, 300), (-230, -470, 200), (230, -470, 200), (-120, -700, 210), (140, -690, 210), (0, -400, 220)]
    for i, (dx, dy, r) in enumerate(blobs):
        c.poly(blob_pts(cx + dx * s, base_y + dy * s, r * s, seed=seed + i, amp=0.06),
               fill=(canopy if i % 2 == 0 else canopy2) + (255,), outline=outline + (255,), width=3)
    for i in range(14):
        a = rg.uniform(0, 6.28); rr = rg.uniform(40, 260) * s
        x = cx + math.cos(a) * rr; y = base_y - 560 * s + math.sin(a) * rr * 0.8
        c.line([(x - 18 * s, y), (x, y - 12 * s), (x + 18 * s, y)], fill=outline + (200,), width=2)

def draw_bush(c, cx, cy, r, col=GREEN3, seed=0, outline=GOLD):
    for i in range(5):
        dx = (i - 2) * r * 0.55; dy = -abs(i - 2) * -r * 0.1
        c.poly(blob_pts(cx + dx, cy + dy, r * (0.75 if i % 2 else 0.95), seed=seed + i, amp=0.07),
               fill=col + (255,), outline=outline + (255,), width=2.5)

def draw_person_far(c, x, y, h, col=NAVY, long_hair=False):
    """silueta lejana muy sencilla (cabeza y hombros); el resto siempre queda oculto por arbustos"""
    r = h * 0.17
    c.ell(x, y - h + r, r, r, fill=col + (255,))
    if long_hair:
        c.poly([(x - r * 1.05, y - h + r), (x + r * 1.05, y - h + r), (x + r * 1.25, y - h + r * 3.4), (x - r * 1.25, y - h + r * 3.4)], fill=col + (255,))
    c.poly([(x - r * 0.45, y - h + r * 1.9), (x + r * 0.45, y - h + r * 1.9), (x + r * 1.7, y - h + r * 3.0),
            (x + r * 1.9, y), (x - r * 1.9, y), (x - r * 1.7, y - h + r * 3.0)], fill=col + (255,))

def draw_deer(c, x, y, s=1.0, col=NAVY):
    c.ell(x, y, 60 * s, 26 * s, fill=col + (255,))
    for lx in (-40, -25, 30, 45):
        c.line([(x + lx * s, y + 10 * s), (x + lx * s, y + 70 * s)], fill=col + (255,), width=7 * s)
    c.poly([(x + 40 * s, y - 15 * s), (x + 60 * s, y - 70 * s), (x + 80 * s, y - 70 * s), (x + 62 * s, y)], fill=col + (255,))
    c.ell(x + 78 * s, y - 78 * s, 18 * s, 12 * s, fill=col + (255,))
    for dx in (-1, 1):
        c.line([(x + 72 * s, y - 88 * s), (x + (72 + dx * 14) * s, y - 120 * s), (x + (72 + dx * 26) * s, y - 128 * s)], fill=col + (255,), width=4 * s)

def draw_rabbit(c, x, y, s=1.0, col=NAVY):
    c.ell(x, y, 26 * s, 20 * s, fill=col + (255,)); c.ell(x + 22 * s, y - 16 * s, 12 * s, 11 * s, fill=col + (255,))
    c.ell(x + 20 * s, y - 40 * s, 4 * s, 15 * s, fill=col + (255,)); c.ell(x + 28 * s, y - 38 * s, 4 * s, 14 * s, fill=col + (255,))

def draw_river(c, y0, y1, xs, width0, width1):
    left, right = [], []
    for i in range(40):
        t = i / 39; y = lerp(y0, y1, t)
        x = np.interp(t, np.linspace(0, 1, len(xs)), xs); wd = lerp(width0, width1, t ** 1.4)
        left.append((x - wd / 2, y)); right.append((x + wd / 2, y))
    c.poly(left + right[::-1], fill=BLUE_R + (255,))
    c.line(left, fill=GOLD + (255,), width=2.5); c.line(right, fill=GOLD + (255,), width=2.5)
    return left, right

def apple_sprite(phase, size=520, struck=0.0, color=(196, 52, 44)):
    S = size * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = S / 2, S / 2 + S * 0.04
    sx = 0.82 + 0.18 * abs(math.cos(phase))
    r = S * 0.36
    pts = []
    for i in range(120):
        th = 2 * math.pi * i / 120
        rr = r * (1 - 0.13 * max(0, math.cos(th + math.pi / 2)) ** 6 - 0.05 * max(0, math.cos(th - math.pi / 2)) ** 8)
        x = rr * math.cos(th) * sx * 1.05; y = rr * math.sin(th) * 0.95
        pts.append((cx + x, cy + y))
    d.polygon(pts, fill=color + (255,))
    # sombreado: lado oscuro que gira
    sh = Image.new('L', (S, S), 0); sd = ImageDraw.Draw(sh)
    off = math.sin(phase) * r * 0.55
    sd.ellipse([cx - r * 1.3 + off + r * 0.6, cy - r * 1.2, cx + r * 1.3 + off + r * 0.6, cy + r * 1.2], fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(S * 0.05))
    mask = Image.new('L', (S, S), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    sh = ImageChops.multiply(sh, mask)
    dark = Image.new('RGBA', (S, S), (110, 20, 24, 255)); dark.putalpha(sh); im.alpha_composite(dark)
    # brillo
    hx = cx - r * 0.42 - math.sin(phase) * r * 0.3
    hl = Image.new('RGBA', (S, S), (0, 0, 0, 0)); ImageDraw.Draw(hl).ellipse([hx - r * 0.13, cy - r * 0.55, hx + r * 0.13, cy - r * 0.18], fill=(255, 240, 225, 170))
    im.alpha_composite(hl.filter(ImageFilter.GaussianBlur(S * 0.012)))
    # contorno dorado fino
    d.line(pts + [pts[0]], fill=GOLD + (255,), width=int(S * 0.008))
    # tallo y hoja
    stx = cx + math.sin(phase) * r * 0.25
    d.line([(stx, cy - r * 0.78), (stx + r * 0.08, cy - r * 1.12)], fill=(92, 64, 40, 255), width=int(S * 0.025))
    lf = math.cos(phase)
    leaf = [(stx + r * 0.05, cy - r * 0.98), (stx + r * (0.05 + 0.25 * lf), cy - r * 1.25),
            (stx + r * (0.05 + 0.55 * lf), cy - r * 1.18), (stx + r * (0.05 + 0.3 * lf), cy - r * 0.98)]
    d.polygon(leaf, fill=GREEN3 + (255,)); d.line(leaf + [leaf[0]], fill=GOLD + (255,), width=int(S * 0.006))
    return im.resize((size, size), Image.LANCZOS)

def fig_leaf_sprite(size=360, seed=0, col=GREEN1):
    c = Canvas(size, size)
    cx, cy = size / 2, size * 0.58
    rg = np.random.default_rng(seed)
    pts = []
    lobes = [(-90, 1.0), (-150, 0.82), (-30, 0.82), (150, 0.55), (30, 0.55)]
    for i in range(200):
        th = -math.pi + 2 * math.pi * i / 200
        r = size * 0.2
        for ang, L in lobes:
            d = math.atan2(math.sin(th - math.radians(ang)), math.cos(th - math.radians(ang)))
            r = max(r, size * 0.30 * L * math.exp(-(d / 0.62) ** 2) + size * 0.16)
        r *= 1 + 0.03 * math.sin(th * 23 + seed)
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    c.poly(pts, fill=col + (255,), outline=GOLD + (255,), width=3)
    c.line([(cx, cy), (cx + 6, cy + size * 0.32)], fill=(120, 100, 60, 255), width=5)
    for ang, L in lobes:
        a = math.radians(ang)
        c.line([(cx, cy), (cx + math.cos(a) * size * 0.4 * L, cy + math.sin(a) * size * 0.4 * L)], fill=GOLD + (230,), width=2.5)
    return c.get()

def fig_sprite(size=300, col=(176, 132, 64), glow=True):
    c = Canvas(size, size); cx, cy = size / 2, size * 0.56
    pts = []
    for i in range(80):
        th = 2 * math.pi * i / 80
        r = size * 0.3 * (1 + 0.35 * max(0, -math.sin(th)) ** 3 * -0.9)
        x = math.cos(th) * r * (0.9 - 0.45 * max(0, -math.sin(th)) ** 2); y = math.sin(th) * r * (1.15 if math.sin(th) < 0 else 0.95)
        pts.append((cx + x, cy + y))
    c.poly(pts, fill=col + (255,), outline=GOLD_XL + (255,), width=3)
    c.line([(cx, cy - size * 0.34), (cx + size * 0.04, cy - size * 0.44)], fill=(110, 80, 40, 255), width=6)
    for k in (-0.12, 0, 0.12):
        c.line([(cx + size * k, cy - size * 0.2), (cx + size * k * 1.6, cy + size * 0.22)], fill=GOLD_XL + (180,), width=2)
    return c.get()

def grapes_sprite(size=300):
    c = Canvas(size, size); cx = size / 2
    c.line([(cx, size * 0.12), (cx + 10, size * 0.22)], fill=(110, 80, 40, 255), width=6)
    rows = [4, 3, 3, 2, 1]
    y = size * 0.3
    for n in rows:
        for i in range(n):
            x = cx + (i - (n - 1) / 2) * size * 0.14
            c.ell(x, y, size * 0.075, size * 0.075, fill=(110, 76, 130, 255), outline=GOLD_L + (255,), width=2)
        y += size * 0.12
    c.poly(blob_pts(cx + size * 0.12, size * 0.2, size * 0.09, seed=4, amp=0.15), fill=GREEN1 + (255,), outline=GOLD + (255,), width=2)
    return c.get()

def pomegranate_sprite(size=300):
    c = Canvas(size, size); cx, cy = size / 2, size * 0.56
    c.poly([(cx - 30, cy - size * 0.28), (cx - 22, cy - size * 0.4), (cx - 8, cy - size * 0.32), (cx, cy - size * 0.43),
            (cx + 8, cy - size * 0.32), (cx + 22, cy - size * 0.4), (cx + 30, cy - size * 0.28)], fill=(150, 40, 50, 255), outline=GOLD + (255,), width=2)
    c.ell(cx, cy, size * 0.3, size * 0.28, fill=(176, 50, 60, 255), outline=GOLD + (255,), width=3)
    c.ell(cx - size * 0.1, cy - size * 0.08, size * 0.05, size * 0.08, fill=(220, 120, 120, 160))
    return c.get()

def qmark_sprite(size, col=GOLD, stroke=NAVY):
    return text_sprite('?', font(F_BLACK, size), col + (255,), stroke=max(2, size // 60), stroke_fill=stroke + (255,), glow=GOLD_XL, glow_r=max(6, size // 18))

# ------------------------------------------------------------------ subtítulos
ALIGN = json.load(open(D + 'aligned.json'))
KEYW = {'manzana', 'manzanas', 'fruto', 'malum', 'higuera', 'desobediencia'}
def kw(tok, idx):
    base = tok.strip('¿?¡!.,:;"…').lower()
    if base in KEYW: return True
    # ¿Dónde estás tú?
    if ALIGN[idx][0] in ('¿Dónde', 'estás', 'tú?') and 120 <= idx <= 126: return True
    return False
# índice de ¿Dónde estás tú?
for i in range(len(ALIGN)):
    if ALIGN[i][0] == '¿Dónde': DONDE = i
def kw2(i):
    if DONDE <= i <= DONDE + 2: return True
    return ALIGN[i][0].strip('¿?¡!.,:;"…').lower() in KEYW

PHR = ['¿Adán y Eva comieron una manzana?', 'La Biblia nunca dice eso.', 'Dios les dio todo el huerto del Edén,',
 'con una sola condición:', 'mas del árbol de la ciencia', 'del bien y del mal no comerás.', 'Pero el texto solo habla',
 'de un fruto.', 'Nunca dice cuál.', 'Entonces, ¿de dónde salió la manzana?', 'Siglos después, en latín,',
 'la palabra para "mal"', 'y la palabra para "manzana"', 'se escribían casi igual:', 'malum.', 'Y los artistas de Europa',
 'empezaron a pintar manzanas.', 'Y fíjate en un detalle:', 'lo primero que hacen después de comer',
 'es cubrirse con hojas de higuera.', 'Por eso, algunos piensan', 'que pudo ser un higo…',
 'pero la verdad es que nadie lo sabe.', 'Lo importante nunca fue la fruta,', 'sino la desobediencia.',
 'Y aun así, Dios los buscó', 'y les preguntó:', '¿Dónde estás tú?', '¿Y tú, sabías que la Biblia',
 'nunca dice que era una manzana?', 'Cuéntamelo en los comentarios.', 'Sígueme en Versículo y Contexto.',
 'Porque un versículo sin contexto...', 'es solo media historia.']
def build_chunks():
    out = []; k = 0
    for ph in PHR:
        n = len(ph.split()); idx = list(range(k, k + n))
        assert ' '.join(ALIGN[i][0] for i in idx) == ph, ph
        out.append([idx, ALIGN[idx[0]][1], ALIGN[idx[-1]][2]]); k += n
    assert k == len(ALIGN)
    for j in range(len(out)):
        nxt = out[j + 1][1] if j + 1 < len(out) else MAIN
        out[j][2] = min(nxt - 0.02, out[j][2] + 0.6)
    return out
CHUNKS = build_chunks()

def render_sub(frame, t):
    for idxs, s, e in CHUNKS:
        if s - 0.05 <= t <= e:
            big = t > 48.6 and t < 53.9
            fs = 96 if big else 80
            if DONDE <= idxs[0] <= DONDE + 2: fs = 92
            f = font(F_BLACK, fs)
            words = [(i, ALIGN[i][0]) for i in idxs]
            # wrap en líneas
            lines = []; line = []; maxw = 940
            for i, w in words:
                test = ' '.join(x[1] for x in line + [(i, w)])
                if line and f.getlength(test) > maxw: lines.append(line); line = []
                line.append((i, w))
            lines.append(line)
            y = 250 if not big else 230
            lh = int(fs * 1.18)
            fade = clamp((e - t) / 0.12)
            for ln in lines:
                total = f.getlength(' '.join(w for _, w in ln))
                x = (W - total) / 2
                for i, w in ln:
                    ws = ALIGN[i][1]
                    p = clamp((t - ws + 0.05) / 0.16)
                    if p <= 0:
                        x += f.getlength(w + ' '); continue
                    col = GOLD if kw2(i) else NAVY
                    sc = 0.85 + 0.15 * back(p)
                    key = (w, fs, col)
                    sp = SUBCACHE.get(key)
                    if sp is None:
                        sp = text_sprite(w, f, col + (255,), stroke=7, stroke_fill=CREAM + (255,), pad=14)
                        SUBCACHE[key] = sp
                    ww = f.getlength(w)
                    cxw = x + ww / 2; cyw = y + fs * 0.55 + (1 - eout(p)) * 18
                    place(frame, sp, cxw, cyw, scale=sc, alpha=min(p * 1.5, 1) * fade)
                    x += f.getlength(w + ' ')
                y += lh
            return
SUBCACHE = {}

# ------------------------------------------------------------------ efectos globales
def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
    v = 1 - np.clip(d - 0.55, 0, 1) ** 1.6 * 0.55
    return v[..., None].astype(np.float32)
VIG = make_vignette()
GRAIN = [np.random.default_rng(100 + i).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for i in range(6)]
GRAIN = [np.array(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32) - 128 for g in GRAIN]

DUST_RG = np.random.default_rng(42)
DUST = DUST_RG.uniform(0, 1, (70, 5))  # x, y, size, speed, phase
def dot_sprite(r, col):
    s = int(r * 6) + 2
    im = radial(s, s, s / 2, s / 2, s / 2, col, 1.0, 2.2)
    return im
DOTS = [dot_sprite(r, GOLD_XL) for r in (3, 4, 6, 8)]
def render_dust(frame, t, strength=1.0, region=None):
    for k, (x, y, sz, sp, ph) in enumerate(DUST):
        yy = ((y - t * (0.01 + sp * 0.025)) % 1.0) * H
        xx = (x * W + math.sin(t * 0.6 + ph * 6) * 30) % W
        tw = 0.45 + 0.55 * math.sin(t * (1 + sp * 2) + ph * 9) ** 2
        a = tw * strength * (0.5 + sz * 0.5)
        if region is not None: a *= region(xx, yy)
        if a < 0.03: continue
        spr = DOTS[int(sz * 3.99)]
        place(frame, spr, xx, yy, alpha=min(1, a))

def finish(frame, t, fi):
    arr = np.asarray(frame.convert('RGB')).astype(np.float32)
    arr *= VIG
    arr += GRAIN[fi % 6][..., None] * 0.12
    return np.clip(arr, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ ESCENAS
def light_rays(w, h, cx, cy, n=14, col=GOLD_XL, alpha=0.35, spread=1.0, seed=2):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rg = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rg.uniform(-0.1, 0.1); wd = rg.uniform(0.04, 0.09) * spread
        L = max(w, h) * 1.2
        d.polygon([(cx, cy), (cx + math.cos(a - wd) * L, cy + math.sin(a - wd) * L), (cx + math.cos(a + wd) * L, cy + math.sin(a + wd) * L)],
                  fill=col + (int(255 * alpha * rg.uniform(0.4, 1)),))
    return im.filter(ImageFilter.GaussianBlur(25))

class S1:
    def __init__(s):
        s.bg = paper(LW, LH, seed=11)
        s.rays = light_rays(1600, 1600, 800, 800, 16, alpha=0.4)
        s.glow = radial(900, 900, 450, 450, 450, GOLD_XL, 0.6, 1.6)
        s.title = text_sprite('¿Manzana?', font(F_BLACK, 150), NAVY + (255,), stroke=0, glow=GOLD_XL, glow_r=22)
        s.title_g = text_sprite('¿Manzana?', font(F_BLACK, 150), GOLD + (255,), stroke=3, stroke_fill=NAVY + (255,), glow=GOLD_XL, glow_r=22)
    def draw(s, t):
        T = min(t, 3.02)  # freeze en "nunca dice eso"
        fr = cam_layer(s.bg, LW / 2 + math.sin(T * 0.4) * 30, LH / 2 + T * 8, 1.0 + T * 0.012)
        rays = s.rays.rotate(T * 6, resample=Image.BICUBIC)
        place(fr, rays, W / 2, 900, scale=1.0, alpha=0.9)
        place(fr, s.glow, W / 2, 900, alpha=0.8)
        ap = apple_sprite(T * 2.4, 560)
        bob = math.sin(T * 2) * 10
        sc = 0.9 + 0.1 * eout(T / 0.8)
        place(fr, ap, W / 2, 900 + bob, scale=sc)
        # tachado dorado
        p = clamp((T - 1.45) / 0.35)
        if p > 0:
            x0, y0, x1, y1 = W / 2 - 300, 900 + 250, W / 2 + 300, 900 - 260
            ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            xe, ye = lerp(x0, x1, eout(p)), lerp(y0, y1, eout(p))
            od.line([(x0, y0), (xe, ye)], fill=GOLD_XL + (180,), width=46)
            ov = ov.filter(ImageFilter.GaussianBlur(10))
            od = ImageDraw.Draw(ov); od.line([(x0, y0), (xe, ye)], fill=GOLD + (255,), width=26)
            od.line([(x0, y0), (xe, ye)], fill=NAVY + (255,), width=3)
            fr.alpha_composite(ov)
        q = clamp((T - 1.55) / 0.4)
        if q > 0:
            place(fr, s.title_g, W / 2, 1420 + (1 - eout(q)) * 40, scale=0.6 + 0.4 * back(q), alpha=q)
        if t >= 3.02:
            fl = clamp(1 - (t - 3.02) / 0.25)
            if fl > 0: fr.alpha_composite(Image.new('RGBA', (W, H), (255, 250, 235, int(160 * fl))))
        return fr

class S2:  # Edén
    def __init__(s):
        bg = paper(LW, LH, seed=12)
        c = Canvas(LW, LH)
        c.ell(LW * 0.68, 640, 120, 120, fill=GOLD_XL + (255,), outline=GOLD + (255,), width=3)
        for i in range(12):
            a = i * math.pi / 6
            c.line([(LW * 0.68 + math.cos(a) * 150, 640 + math.sin(a) * 150), (LW * 0.68 + math.cos(a) * 200, 640 + math.sin(a) * 200)], fill=GOLD + (255,), width=3)
        # colinas lejanas
        hills = [(0, 1080)] + [(x, 1000 - 70 * math.sin(x / 210) - 40 * math.sin(x / 90)) for x in range(0, LW + 40, 40)] + [(LW, 1080), (LW, LH), (0, LH)]
        c.poly(hills, fill=(206, 214, 182, 255), outline=GOLD + (255,), width=2.5)
        bg.alpha_composite(c.get()); s.bg = bg
        # capa media: río, árboles, animales, Adán y Eva lejos
        m = Canvas(LW, LH)
        hills2 = [(x, 1180 - 50 * math.sin(x / 160 + 1)) for x in range(0, LW + 40, 40)]
        m.poly(hills2 + [(LW, LH), (0, LH)], fill=(188, 202, 160, 255), outline=GOLD + (255,), width=2.5)
        s.river_l, s.river_r = draw_river(m, 1150, LH, [LW * 0.5, LW * 0.42, LW * 0.6, LW * 0.45, LW * 0.5], 30, 520)
        for (x, y, sc, sd) in [(160, 1260, 0.55, 1), (1060, 1250, 0.6, 2), (330, 1180, 0.4, 3), (900, 1170, 0.42, 4), (620, 1150, 0.3, 5)]:
            draw_tree(m, x, y, sc, seed=sd)
        draw_deer(m, 820, 1390, 0.8)
        draw_rabbit(m, 360, 1460, 1.0)
        # Adán y Eva: siluetas lejanas detrás de arbustos
        draw_person_far(m, 590, 1268, 70); draw_person_far(m, 640, 1270, 64, long_hair=True)
        draw_bush(m, 615, 1270, 52, seed=9)
        draw_bush(m, 250, 1520, 80, seed=20); draw_bush(m, 980, 1540, 90, seed=30)
        s.mid = m.get()
        f = Canvas(LW + 200, LH)
        for (x, y, r, sd) in [(60, 2000, 240, 40), (1300, 2020, 260, 50), (640, 2180, 220, 60)]:
            draw_bush(f, x, y, r * 0.8, col=GREEN_D, seed=sd)
        s.fg = f.get()
        s.leaf = fig_leaf_sprite(300, seed=5, col=GREEN3)
    def draw(s, t):
        u = t - 4.3
        fr = cam_layer(s.bg, LW / 2 + u * 6, LH / 2 - 60, 1.02 + u * 0.004)
        fr.alpha_composite(cam_layer(s.mid, LW / 2 + u * 14, LH / 2 - 60 + u * 4, 1.02 + u * 0.012))
        # brillos en el río
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        fr.alpha_composite(cam_layer(s.fg, (LW + 200) / 2 + u * 30, LH / 2 - 60 + u * 6, 1.02 + u * 0.02))
        # pájaros
        for k in range(4):
            bx = (100 + k * 160 + u * 90) % (W + 200) - 100; by = 520 + k * 40 + math.sin(u * 2 + k) * 15
            wg = math.sin(u * 10 + k) * 14
            od.line([(bx - 22, by - wg), (bx, by), (bx + 22, by - wg)], fill=NAVY + (255,), width=4)
        fr.alpha_composite(ov)
        return fr

class S3:  # el árbol
    def __init__(s):
        s.bg = paper(LW, LH, seed=13)
        c = Canvas(LW, LH)
        hills = [(x, 1500 - 40 * math.sin(x / 200)) for x in range(0, LW + 40, 40)]
        c.poly(hills + [(LW, LH), (0, LH)], fill=(196, 208, 168, 255), outline=GOLD + (255,), width=2.5)
        draw_bush(c, 180, 1560, 70, seed=3); draw_bush(c, 1060, 1570, 80, seed=4)
        s.ground = c.get()
        t = Canvas(900, 1000); draw_tree(t, 450, 980, 1.05, canopy=(150, 176, 120), canopy2=(176, 196, 140), seed=7)
        s.tree = t.get()
        s.glow = radial(1200, 1200, 600, 600, 600, GOLD_XL, 0.95, 1.4)
        s.rays = light_rays(1600, 1600, 800, 800, 18, alpha=0.45, seed=5)
        f1 = font(F_SERIF, 64)
        s.verse_lines = ['«mas del árbol', 'de la ciencia del bien', 'y del mal', 'no comerás»']
        s.verse_sp = [text_sprite(l, f1, NAVY + (255,), stroke=5, stroke_fill=CREAM + (255,), pad=20) for l in s.verse_lines]
        s.ref = text_sprite('Génesis 2:17', font(F_BLACK, 60), GOLD + (255,), stroke=3, stroke_fill=CREAM + (255,), glow=GOLD_XL, glow_r=12)
        s.card = Canvas(940, 560); s.card.rect(10, 10, 930, 550, fill=CREAM + (225,), outline=GOLD + (255,), width=3, r=36)
        s.card.rect(28, 28, 912, 532, outline=GOLD + (140,), width=1.5, r=26); s.card = s.card.get()
        s.line_times = [8.82, 9.8, 10.76, 11.32]
    def draw(s, t, zoom_extra=0.0):
        u = t - 8.5
        z = 1.0 + u * 0.01
        fr = cam_layer(s.bg, LW / 2, LH / 2, z)
        pulse = 0.85 + 0.15 * math.sin(t * 3)
        place(fr, s.rays.rotate(u * 4, resample=Image.BICUBIC), W / 2, 700, alpha=0.8)
        place(fr, s.glow, W / 2, 700, scale=1.0 + 0.03 * math.sin(t * 2.2), alpha=pulse)
        fr.alpha_composite(cam_layer(s.ground, LW / 2 + u * 8, LH / 2 - 140, z + u * 0.006))
        place(fr, s.tree, W / 2 + u * 4, 640 + 30, scale=0.95 + u * 0.012)
        render_dust(fr, t, 1.2)
        p0 = clamp((t - 8.7) / 0.4)
        if p0 > 0:
            cy = 1420
            place(fr, s.card, W / 2, cy + (1 - eout(p0)) * 60, alpha=p0)
            for i, sp in enumerate(s.verse_sp):
                q = clamp((t - s.line_times[i] + 0.1) / 0.35)
                if q > 0: place(fr, sp, W / 2, cy - 180 + i * 92 + (1 - eout(q)) * 20, alpha=q)
            q = clamp((t - 11.9) / 0.4)
            if q > 0: place(fr, s.ref, W / 2, cy + 205, scale=0.7 + 0.3 * back(q), alpha=q)
        return fr

class S4:  # un fruto
    def __init__(s, s3):
        s.s3 = s3
        s.bg = paper(LW, LH, seed=14)
        c = Canvas(LW, LH)
        for i in range(26):
            rg = np.random.default_rng(i)
            x, y = rg.uniform(-100, LW + 100), rg.uniform(-100, LH + 100)
            c.poly(blob_pts(x, y, rg.uniform(160, 300), seed=i, amp=0.08), fill=(GREEN1 if i % 2 else GREEN2) + (255,), outline=GOLD + (255,), width=3)
        s.canopy = c.get()
        s.glow = radial(900, 900, 450, 450, 450, GOLD_XL, 1.0, 1.4)
        s.q = qmark_sprite(300)
        s.t1 = text_sprite('solo dice:', font(F_BLACK, 84), NAVY + (255,), stroke=6, stroke_fill=CREAM + (255,), pad=16)
        s.t2 = text_sprite('fruto', font(F_BLACK, 150), GOLD + (255,), stroke=6, stroke_fill=CREAM + (255,), glow=GOLD_XL, glow_r=16)
        s.ref = text_sprite('Génesis 3:6', font(F_BLACK, 60), GOLD + (255,), stroke=3, stroke_fill=CREAM + (255,), glow=GOLD_XL, glow_r=12)
        s.card = Canvas(760, 520); s.card.rect(10, 10, 750, 510, fill=CREAM + (232,), outline=GOLD + (255,), width=3, r=36); s.card = s.card.get()
    def draw(s, t):
        u = t - 12.5
        z = 1.0 + u * 0.02 + (0.03 if t > 15.36 else 0) * ease((t - 15.36) / 0.4)
        fr = cam_layer(s.bg, LW / 2, LH / 2, z)
        fr.alpha_composite(cam_layer(s.canopy, LW / 2 + u * 10, LH / 2 + u * 6, z + 0.02))
        # sombra cálida para contraste
        fr.alpha_composite(radial(W, H, W / 2, 760, 600, CREAM, 0.85, 1.2))
        # fruto: silueta dorada sin forma definida (blob que cambia)
        p = clamp((t - 13.0) / 0.6)
        if p > 0:
            place(fr, s.glow, W / 2, 760, scale=0.8 + 0.1 * math.sin(t * 3), alpha=p)
            c = Canvas(520, 520)
            c.poly(blob_pts(260, 260, 150, n=64, amp=0.16, seed=3, phase=t * 1.7), fill=GOLD_L + (255,), outline=GOLD + (255,), width=4)
            c.poly(blob_pts(240, 230, 60, n=40, amp=0.2, seed=8, phase=t * 2.3), fill=GOLD_XL + (180,))
            place(fr, c.get(), W / 2, 760 + math.sin(t * 2) * 8, scale=0.6 + 0.4 * back(p), alpha=p)
        q = clamp((t - 14.4) / 0.45)
        if q > 0:
            pul = 1 + (0.12 * math.sin((t - 15.36) * 8) * math.exp(-(t - 15.36) * 2) if t > 15.36 else 0)
            place(fr, s.q, W / 2 + 250, 560, scale=(0.5 + 0.5 * back(q)) * pul, rot=-12, alpha=q)
        r = clamp((t - 14.5) / 0.4)
        if r > 0:
            place(fr, s.card, W / 2, 1390 + (1 - eout(r)) * 50, alpha=r)
            place(fr, s.t1, W / 2, 1230, alpha=r)
            place(fr, s.t2, W / 2, 1375, scale=0.7 + 0.3 * back(r), alpha=r)
            rr = clamp((t - 14.9) / 0.4)
            if rr > 0: place(fr, s.ref, W / 2, 1535, alpha=rr)
        return fr

class S5:  # MALUM
    def __init__(s):
        s.bg = paper(LW, LH, base=(240, 233, 216), seed=15)
        s.f = font(F_SERIF, 190)
        s.malum = text_sprite('MALUM', s.f, GOLD + (255,), stroke=3, stroke_fill=NAVY + (255,), glow=GOLD_XL, glow_r=20)
        s.mal = text_sprite('mal', font(F_SERIF, 120), NAVY + (255,), stroke=4, stroke_fill=CREAM + (255,), pad=20)
        s.manz = text_sprite('manzana', font(F_SERIF, 96), GOLD + (255,), stroke=4, stroke_fill=NAVY + (255,), glow=GOLD_XL, glow_r=12, pad=20)
        s.lat = text_sprite('latín', font(F_SERIF_I, 70), GOLD + (255,), pad=14)
        s.apple = apple_sprite(0.6, 200)
    def parchment(s, h):
        w = 900
        c = Canvas(w + 80, int(h) + 200)
        c.rect(40, 100, w + 40, h + 100, fill=(232, 216, 180, 255), outline=GOLD + (255,), width=3)
        for k in range(6):
            yy = 100 + (k + 1) * h / 7
            c.line([(80, yy), (w, yy + (k % 2) * 4)], fill=(205, 186, 146, 255), width=2)
        for yy in (100, h + 100):
            c.rect(20, yy - 40, w + 60, yy + 40, fill=(214, 192, 148, 255), outline=GOLD + (255,), width=3, r=40)
            c.ell(30, yy, 18, 40, fill=(180, 150, 104, 255)); c.ell(w + 50, yy, 18, 40, fill=(180, 150, 104, 255))
        return c.get()
    def draw(s, t):
        u = t - 16.7
        fr = cam_layer(s.bg, LW / 2 + math.sin(u * 0.3) * 30, LH / 2 + u * 4, 1.02 + u * 0.006)
        render_dust(fr, t, 0.8)
        op = eout((t - 17.0) / 1.3)
        h = 120 + 980 * op
        par = s.parchment(h)
        place(fr, par, W / 2, 1020, scale=1.0)
        if op > 0.6:
            a = clamp((t - 20.8) / 0.5)
            if a > 0:
                place(fr, s.lat, W / 2, 680, alpha=a)
                split = clamp((t - 22.2) / 0.6)
                pulse = 1 + 0.08 * math.exp(-max(0, t - 26.1) * 3) * (1 if t > 26.1 else 0)
                place(fr, s.malum, W / 2, 840 - split * 40, scale=(0.7 + 0.3 * back(a)) * pulse, alpha=a)
                # flechas y división
                ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
                for side, tt0 in ((-1, 22.2), (1, 23.5)):
                    pp = clamp((t - tt0) / 0.45)
                    if pp > 0:
                        x0, y0 = W / 2 + side * 60, 930; x1, y1 = W / 2 + side * 200, 1110
                        xe, ye = lerp(x0, x1, eout(pp)), lerp(y0, y1, eout(pp))
                        od.line([(x0, y0), (xe, ye)], fill=GOLD + (255,), width=7)
                        if pp > 0.95:
                            ang = math.atan2(y1 - y0, x1 - x0)
                            od.polygon([(x1 + math.cos(ang) * 22, y1 + math.sin(ang) * 22), (x1 + math.cos(ang + 2.4) * 22, y1 + math.sin(ang + 2.4) * 22), (x1 + math.cos(ang - 2.4) * 22, y1 + math.sin(ang - 2.4) * 22)], fill=GOLD + (255,))
                fr.alpha_composite(ov)
                pm = clamp((t - 22.3) / 0.4)
                pz = clamp((t - 23.6) / 0.4)
                pul2 = 1 + 0.1 * math.exp(-max(0, t - 26.1) * 3) * (1 if t > 26.1 else 0)
                if pm > 0: place(fr, s.mal, W / 2 - 240, 1220, scale=(0.6 + 0.4 * back(pm)) * pul2, alpha=pm)
                if pz > 0:
                    place(fr, s.manz, W / 2 + 190, 1220, scale=(0.6 + 0.4 * back(pz)) * pul2, alpha=pz)
                    place(fr, s.apple, W / 2 + 190, 1380, scale=0.6 + 0.4 * back(pz), alpha=pz)
        return fr

class S5b:  # marco de pintura europea (estilo plano propio)
    def __init__(s):
        s.wall = paper(LW, LH, base=(226, 220, 204), seed=16)
        c = Canvas(LW, LH)
        for x in range(0, LW, 120): c.line([(x, 0), (x, LH)], fill=(214, 206, 188, 255), width=2)
        s.wall.alpha_composite(c.get())
        # cuadro
        fw, fh = 820, 1040
        p = Canvas(fw, fh)
        p.rect(0, 0, fw, fh, fill=(176, 136, 70, 255), outline=NAVY + (255,), width=3, r=6)
        p.rect(26, 26, fw - 26, fh - 26, fill=(202, 164, 92, 255), outline=GOLD_XL + (255,), width=3)
        p.rect(52, 52, fw - 52, fh - 52, fill=(140, 104, 50, 255), outline=NAVY + (255,), width=2)
        for (x, y) in [(26, 26), (fw - 26, 26), (26, fh - 26), (fw - 26, fh - 26)]:
            p.ell(x, y, 30, 30, fill=GOLD_L + (255,), outline=NAVY + (255,), width=2)
        # pintura interior (tonos de óleo antiguo, plano)
        ix0, iy0, ix1, iy1 = 70, 70, fw - 70, fh - 70
        sky = vgrad(ix1 - ix0, iy1 - iy0, (120, 108, 82), (196, 168, 112))
        p.im.paste(sky.resize(((ix1 - ix0) * SS, (iy1 - iy0) * SS)), (ix0 * SS, iy0 * SS))
        p.poly([(ix0, 760), (ix0 + 200, 700), (ix0 + 420, 740), (ix1, 690), (ix1, iy1), (ix0, iy1)], fill=(86, 92, 58, 255), outline=GOLD + (255,), width=2)
        draw_tree(p, fw / 2, 820, 0.85, canopy=(74, 92, 60), canopy2=(92, 110, 70), outline=GOLD, seed=12)
        s.frame = p.get(); s.fw, s.fh = fw, fh
        s.apple = apple_sprite(0.3, 150, color=(186, 48, 40))
        s.glow = radial(400, 400, 200, 200, 200, GOLD_XL, 1.0, 1.6)
        s.spot = radial(1400, 1400, 700, 700, 700, (255, 244, 214), 0.6, 1.5)
    def draw(s, t):
        T = min(t, 29.2)
        u = T - 26.6
        fr = cam_layer(s.wall, LW / 2 + u * 10, LH / 2, 1.0 + u * 0.01)
        place(fr, s.spot, W / 2, 900, alpha=0.9)
        sc = 0.92 + u * 0.018
        place(fr, s.frame, W / 2, 1000, scale=sc)
        p = clamp((T - 28.85) / 0.35)
        if p > 0:
            ax, ay = W / 2 + 80 * sc, 1000 + (-170) * sc
            place(fr, s.glow, ax, ay, scale=sc, alpha=p * 0.9)
            place(fr, s.apple, ax, ay, scale=sc * (0.4 + 0.6 * back(p)), alpha=p)
        if t >= 29.2:
            fl = clamp(1 - (t - 29.2) / 0.25)
            if fl > 0: fr.alpha_composite(Image.new('RGBA', (W, H), (255, 250, 235, int(160 * fl))))
        return fr

class S6:  # higuera
    def __init__(s):
        s.bg = paper(LW, LH, seed=17)
        c = Canvas(LW, LH)
        for k in range(5):
            y = 300 + k * 380
            c.line([(-50, y), (LW * 0.5, y + 80), (LW + 50, y - 30)], fill=(190, 160, 120, 255), width=10)
        s.branches = c.get()
        s.leaves = [fig_leaf_sprite(420, seed=i * 3, col=(GREEN1, GREEN3, GREEN2)[i % 3]) for i in range(5)]
        rg = np.random.default_rng(9)
        s.fall = [(rg.uniform(0, W), rg.uniform(0, 1.5), rg.uniform(0.7, 1.3), rg.uniform(0.12, 0.2), rg.uniform(0, 6), i % 5) for i in range(14)]
        s.fig = fig_sprite(380)
        s.glow = radial(900, 900, 450, 450, 450, GOLD_XL, 1.0, 1.5)
        s.t_higo = text_sprite('¿un higo?', font(F_BLACK, 130), GOLD + (255,), stroke=6, stroke_fill=NAVY + (255,), glow=GOLD_XL, glow_r=16)
        s.ref = text_sprite('Génesis 3:7', font(F_BLACK, 60), GOLD + (255,), stroke=3, stroke_fill=CREAM + (255,), glow=GOLD_XL, glow_r=12)
        s.fruits = [fig_sprite(240), grapes_sprite(240), pomegranate_sprite(240), apple_sprite(0.5, 240)]
        s.q = qmark_sprite(560)
        s.nadie = text_sprite('nadie lo sabe', font(F_BLACK, 110), NAVY + (255,), stroke=6, stroke_fill=CREAM + (255,), glow=GOLD_XL, glow_r=14)
    def draw(s, t):
        u = t - 29.8
        fr = cam_layer(s.bg, LW / 2 + u * 8, LH / 2 + u * 5, 1.02 + u * 0.005)
        bra = cam_layer(s.branches, LW / 2 + u * 15, LH / 2, 1.05)
        
        # hojas cayendo (siempre algunas; más densas al inicio)
        dens = 1.0 if t < 35.6 else max(0.25, 1 - (t - 35.6) / 1.0)
        for (x, y0, sc, sp, ph, li) in s.fall:
            y = ((y0 + u * sp * 1.6) % 1.5 - 0.25) * H
            xx = x + math.sin(u * 1.5 + ph) * 90
            rot = math.sin(u * 1.2 + ph) * 40 + ph * 30
            place(fr, s.leaves[li], xx, y, scale=sc * 1.05, rot=rot, alpha=dens)
        p = clamp((t - 35.6) / 0.6)
        if t < 38.2 and p > 0:
            fo = clamp((38.25 - t) / 0.25)
            place(fr, s.glow, W / 2, 880, alpha=p * fo)
            place(fr, s.fig, W / 2, 880 + math.sin(t * 2) * 10, scale=0.5 + 0.5 * back(p), alpha=p * fo)
            q = clamp((t - 37.45) / 0.35)
            if q > 0:
                place(fr, s.t_higo, W / 2, 1300, scale=0.6 + 0.4 * back(q), alpha=q * fo)
                place(fr, s.ref, W / 2, 1450, alpha=q * fo)
        if t >= 38.2:
            qq = clamp((t - 38.3) / 0.6)
            place(fr, s.q, W / 2, 860, scale=0.6 + 0.4 * back(qq), alpha=qq * 0.9)
            for k, spf in enumerate(s.fruits):
                pk = clamp((t - 38.3 - k * 0.17) / 0.35)
                if pk > 0:
                    x = 160 + k * 253; y = 1230 + math.sin(t * 2 + k) * 10
                    place(fr, spf, x, y, scale=0.5 + 0.5 * back(pk), alpha=pk)
            n = clamp((t - 39.1) / 0.35)
            if n > 0: place(fr, s.nadie, W / 2, 1480, scale=0.7 + 0.3 * back(n), alpha=n)
        render_dust(fr, t, 0.7)
        return fr

class Garden:  # base de jardín para desobediencia / pregunta / amanecer
    def __init__(s, seed=21):
        s.bg = paper(LW, LH, seed=seed)
        c = Canvas(LW, LH)
        hills = [(x, 1250 - 60 * math.sin(x / 230 + 2)) for x in range(0, LW + 40, 40)]
        c.poly(hills + [(LW, LH), (0, LH)], fill=(190, 204, 164, 255), outline=GOLD + (255,), width=2.5)
        for (x, y, sc, sd) in [(150, 1400, 0.75, 1), (1100, 1420, 0.8, 2), (360, 1310, 0.5, 3), (880, 1300, 0.5, 4)]:
            draw_tree(c, x, y, sc, seed=sd)
        s.mid = c.get()
        tc = Canvas(900, 1000); draw_tree(tc, 450, 980, 0.9, canopy=(170, 184, 112), canopy2=(196, 200, 128), seed=7)
        s.tree = tc.get()
        f = Canvas(LW + 200, LH)
        for (x, y, r, sd) in [(150, 1680, 200, 40), (1250, 1690, 210, 50), (700, 1820, 180, 60)]:
            draw_bush(f, x, y, r * 0.8, col=GREEN_D, seed=sd)
        s.fg = f.get()
        s.people = Canvas(200, 160); draw_person_far(s.people, 70, 150, 120); draw_person_far(s.people, 140, 152, 110, long_hair=True)
        s.people = s.people.get()

class S7(Garden):  # desobediencia
    def __init__(s):
        super().__init__(22)
        s.glow = radial(1000, 1000, 500, 500, 500, GOLD_XL, 0.9, 1.4)
    def draw(s, t):
        u = t - 40.1
        fr = cam_layer(s.bg, LW / 2 + u * 6, LH / 2, 1.02 + u * 0.01)
        dark = ease((t - 40.6) / 3.0)
        place(fr, s.glow, W / 2, 760, alpha=1 - dark * 0.9)
        fr.alpha_composite(cam_layer(s.mid, LW / 2 + u * 12, LH / 2, 1.03 + u * 0.012))
        place(fr, s.tree, W / 2 + u * 3, 820, scale=0.9 + u * 0.01)
        # siluetas: caminan hacia la derecha y se esconden tras los arbustos
        pm = ease((t - 40.9) / 2.7)
        px = lerp(W * 0.42, W * 0.9, pm); py = lerp(1330, 1590, pm)
        place(fr, s.people, px, py, scale=1.2 + pm * 0.5)
        fr.alpha_composite(cam_layer(s.fg, (LW + 200) / 2 + u * 34, LH / 2 + 40, 1.03 + u * 0.02))
        ov = Image.new('RGBA', (W, H), NAVY + (int(120 * dark),)); fr.alpha_composite(ov)
        return fr

class S8(Garden):  # ¿Dónde estás tú?
    def __init__(s):
        super().__init__(23)
        s.big = text_sprite('¿Dónde estás tú?', font(F_SERIF, 108), GOLD_XL + (255,), stroke=4, stroke_fill=NAVY + (255,), glow=GOLD, glow_r=24)
        s.ref = text_sprite('Génesis 3:9', font(F_BLACK, 64), GOLD_L + (255,), stroke=3, stroke_fill=NAVY + (255,), glow=GOLD, glow_r=12)
    def beam(s, t, p):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        sw = math.sin(t * 0.5) * 40
        d.polygon([(80 + sw, -50), (380 + sw, -50), (W * 0.78, H + 50), (W * 0.18, H + 50)], fill=GOLD_XL + (int(150 * p),))
        d.polygon([(170 + sw, -50), (300 + sw, -50), (W * 0.62, H + 50), (W * 0.34, H + 50)], fill=(255, 240, 200, int(130 * p)))
        return im.filter(ImageFilter.GaussianBlur(40))
    def draw(s, t):
        u = t - 43.9
        fr = cam_layer(s.bg, LW / 2 + u * 4, LH / 2, 1.04 + u * 0.006)
        fr.alpha_composite(cam_layer(s.mid, LW / 2 + u * 8, LH / 2, 1.05 + u * 0.008))
        place(fr, s.tree, W / 2, 820, scale=0.92 + u * 0.006)
        fr.alpha_composite(cam_layer(s.fg, (LW + 200) / 2 + u * 18, LH / 2 + 40, 1.05 + u * 0.012))
        fr.alpha_composite(Image.new('RGBA', (W, H), NAVY + (130,)))
        p = ease((t - 44.1) / 1.6)
        fr.alpha_composite(s.beam(t, p))
        render_dust(fr, t, 1.6 * p, region=lambda x, y: clamp(1 - abs(x - (W * 0.45 + (y / H - 0.5) * 300)) / 330))
        q = ease((t - 47.4) / 0.9)
        if q > 0:
            place(fr, s.big, W / 2, 1150 - (1 - q) * 30, scale=0.92 + 0.08 * q, alpha=q)
            r = ease((t - 47.9) / 0.7)
            if r > 0: place(fr, s.ref, W / 2, 1320, alpha=r)
        return fr

class S9(Garden):  # amanecer, fruta dorada
    def __init__(s):
        super().__init__(24)
        s.sky = vgrad(LW, LH, (246, 214, 170), CREAM)
        s.sun = radial(900, 900, 450, 450, 450, (255, 220, 150), 1.0, 1.3)
        c = Canvas(300, 300); c.ell(150, 150, 50, 50, fill=(255, 236, 180, 255), outline=GOLD + (255,), width=3); s.sundisk = c.get()
        s.glow = radial(700, 700, 350, 350, 350, GOLD_XL, 1.0, 1.5)
        s.br = Canvas(700, 300); s.br.line([(0, 200), (250, 150), (450, 140), (700, 60)], fill=(150, 118, 84, 255), width=14)
        s.br.poly(blob_pts(250, 120, 60, seed=2, amp=0.12, sx=1.4, sy=0.6), fill=GREEN1 + (255,), outline=GOLD + (255,), width=2.5)
        s.br.poly(blob_pts(520, 90, 50, seed=3, amp=0.12, sx=1.4, sy=0.6), fill=GREEN2 + (255,), outline=GOLD + (255,), width=2.5)
        s.br = s.br.get()
    def draw(s, t):
        u = t - 48.7
        fr = cam_layer(s.sky, LW / 2, LH / 2, 1.0 + u * 0.005)
        sy = 820 - ease(u / 5) * 240
        place(fr, s.sun, W / 2, sy, scale=1.5, alpha=0.95)
        place(fr, s.sundisk, W / 2, sy)
        fr.alpha_composite(cam_layer(s.mid, LW / 2 + u * 10, LH / 2 - 40, 1.03 + u * 0.01))
        fr.alpha_composite(cam_layer(s.fg, (LW + 200) / 2 + u * 22, LH / 2 + 60, 1.04 + u * 0.016))
        place(fr, s.br, W / 2 - 60, 840)
        c = Canvas(300, 300)
        c.poly(blob_pts(150, 150, 70, n=56, amp=0.1, seed=5, phase=t * 1.2), fill=GOLD_L + (255,), outline=GOLD + (255,), width=3)
        c.poly(blob_pts(130, 128, 22, n=30, amp=0.2, seed=6, phase=t), fill=(255, 246, 214, 200))
        place(fr, s.glow, W / 2 + 70, 960, scale=1 + 0.08 * math.sin(t * 2.5), alpha=0.9)
        place(fr, c.get(), W / 2 + 70, 960 + math.sin(t * 1.6) * 6, rot=math.sin(t) * 6)
        render_dust(fr, t, 1.0)
        return fr

class S10:  # libro abierto, frase de cierre
    def __init__(s):
        s.bg = paper(LW, LH, seed=25)
        s.rays = light_rays(1700, 1700, 850, 850, 16, alpha=0.4, seed=9)
        c = Canvas(900, 600)
        cx = 450
        c.poly([(cx, 140), (cx - 380, 100), (cx - 400, 460), (cx, 500)], fill=(252, 250, 244, 255), outline=NAVY + (255,), width=4)
        c.poly([(cx, 140), (cx + 380, 100), (cx + 400, 460), (cx, 500)], fill=(252, 250, 244, 255), outline=NAVY + (255,), width=4)
        c.poly([(cx - 400, 460), (cx, 500), (cx + 400, 460), (cx + 410, 490), (cx, 530), (cx - 410, 490)], fill=NAVY + (255,))
        for k in range(6):
            y = 180 + k * 48
            c.line([(cx - 330, y - 6), (cx - 50, y + 12)], fill=GOLD + (200,), width=3)
            c.line([(cx + 50, y + 12), (cx + 330, y - 6)], fill=GOLD + (200,), width=3)
        c.poly([(cx + 40, 135), (cx + 90, 128), (cx + 90, 330), (cx + 65, 300), (cx + 40, 330)], fill=GOLD + (255,))
        c.line([(cx, 140), (cx, 500)], fill=NAVY + (255,), width=3)
        s.book = c.get()
        s.glow = radial(1100, 1100, 550, 550, 550, GOLD_XL, 0.8, 1.5)
    def draw(s, t):
        u = t - 53.8
        fr = cam_layer(s.bg, LW / 2, LH / 2 + u * 6, 1.0 + u * 0.01)
        place(fr, s.rays.rotate(u * 5, resample=Image.BICUBIC), W / 2, 1000, alpha=0.9)
        place(fr, s.glow, W / 2, 1000)
        place(fr, s.book, W / 2, 1050 + math.sin(t * 1.5) * 8, scale=1.0 + u * 0.015)
        # página que pasa
        pp = (u * 0.7) % 1.0
        if False:
            ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            bx = W / 2; ex = bx + 380 * math.cos(math.pi * ease(pp))
            od.polygon([(bx, 1050 - 220), (ex, 1050 - 250 + 20 * math.sin(math.pi * pp)), (ex + 10 * math.sin(math.pi * pp), 1050 + 115), (bx, 1050 + 160)], fill=(255, 253, 248, 230), outline=NAVY + (255,))
            fr.alpha_composite(ov)
        render_dust(fr, t, 1.0)
        return fr

# ------------------------------------------------------------------ timeline + transiciones
SC = None
def build():
    global SC
    s3 = S3()
    SC = dict(s1=S1(), s2=S2(), s3=s3, s4=S4(s3), s5=S5(), s5b=S5b(), s6=S6(), s7=S7(), s8=S8(), s9=S9(), s10=S10())
# (inicio, fin, escena)
TL = [(0, 4.45, 's1'), (4.3, 8.7, 's2'), (8.5, 12.75, 's3'), (12.5, 16.85, 's4'), (16.7, 26.75, 's5'),
      (26.6, 29.95, 's5b'), (29.8, 40.25, 's6'), (40.1, 44.05, 's7'), (43.9, 48.9, 's8'), (48.7, 53.95, 's9'), (53.8, MAIN, 's10')]
TRANS = {4.3: 'page', 8.5: 'fade', 12.5: 'zoom', 16.7: 'page', 26.6: 'page', 29.8: 'fade', 40.1: 'fade', 43.9: 'fade', 48.7: 'fade', 53.8: 'page'}
TD = {'page': 0.45, 'fade': 0.5, 'zoom': 0.5}

def page_turn(a, b, p):
    """b aparece detrás de una página que pasa de derecha a izquierda"""
    p = ease(p)
    x = W * (1 - p) * 1.25 - W * 0.12
    mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
    md.polygon([(x + 120, 0), (W + 10, 0), (W + 10, H), (x - 120, H)], fill=255)
    out = Image.composite(b, a, mask)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    w2 = 140 * (1 - abs(p - 0.5) * 1.2)
    od.polygon([(x + 120, 0), (x + 120 - w2, 0), (x - 120 - w2, H), (x - 120, H)], fill=(250, 247, 240, 235))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.polygon([(x + 120, 0), (x + 170, 0), (x - 70, H), (x - 120, H)], fill=NAVY + (90,))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    out.alpha_composite(sh); out.alpha_composite(ov)
    od2 = ImageDraw.Draw(out); od2.line([(x + 120 - w2, 0), (x - 120 - w2, H)], fill=GOLD + (255,), width=2)
    return out

def scene_frame(name, t): return SC[name].draw(t)

def render_frame(fi):
    t = fi / FPS
    act = [(s, e, n) for (s, e, n) in TL if s <= t < e]
    if len(act) == 1:
        fr = scene_frame(act[0][2], t)
    else:
        (s0, e0, n0), (s1, e1, n1) = act[0], act[1]
        kind = TRANS.get(s1, 'fade'); p = clamp((t - s1) / (e0 - s1))
        a = scene_frame(n0, t); b = scene_frame(n1, t)
        if kind == 'page': fr = page_turn(a, b, p)
        elif kind == 'zoom':
            za = a.resize((int(W * (1 + p * 0.6)), int(H * (1 + p * 0.6))), Image.BICUBIC)
            za = za.crop(((za.width - W) // 2, int((za.height - H) * 0.35), (za.width - W) // 2 + W, int((za.height - H) * 0.35) + H))
            fr = Image.blend(za, b, ease(p))
        else: fr = Image.blend(a, b, ease(p))
    render_sub(fr, t)
    return finish(fr, t, fi)

if __name__ == '__main__':
    mode = sys.argv[1]
    build()
    if mode == 'still':
        for ts in sys.argv[2:]:
            t = float(ts); arr = render_frame(int(round(t * FPS)))
            Image.fromarray(arr).save(D + f'still_{t:05.2f}.png')
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3])
        out = sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(a, min(b, NF)):
            p.stdin.write(render_frame(fi).tobytes())
        p.stdin.close(); p.wait()
