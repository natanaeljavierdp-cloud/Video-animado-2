# Composición final: capas (objeto EXR + brillo PNG + profundidad) con numpy + Pillow; textos 2D.
# Uso: python3 comp.py RENDER_DIR F0 F1 | ffmpeg ...   (o con PREVIEW=salida.png FRAMES=a,b,c)
import numpy as np, json, sys, os, math, random
import OpenEXR
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
RD = sys.argv[1]
WORDS = json.load(open('/home/user/work/words.json'))
FB = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
FX = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
FM = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)
def up(t, a, b): return sm((t - a) / (b - a))
def pulse(t, a, b, fi=0.2, fo=0.3): return up(t, a, a + fi) * (1 - up(t, b - fo, b))

YEL = (255, 210, 31); CYAN = (56, 224, 255); WHITE = (255, 255, 255)

def s2l(c): c = np.asarray(c, np.float32) / 255; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)

# ------------------------------------------------------------------ fondo estático (una vez)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
c0 = s2l((0x0F, 0x17, 0x24)); c1 = s2l((0x1E, 0x2A, 0x3D))
g = (yy / H)[..., None]
BG = c0 * (1 - g) + c1 * g
# luz de borde detrás (resplandor radial)
r = np.sqrt(((xx - W * 0.5) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.40)) ** 2)
BG = BG + (np.exp(-r * r * 2.2)[..., None] * s2l((70, 110, 170)) * 0.55)
VIG = (1 - 0.55 * np.clip((np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2) - 0.55), 0, 1) ** 1.4)[..., None]
BG = BG.astype(np.float32); VIG = VIG.astype(np.float32)
del yy, xx, r, g

# ------------------------------------------------------------------ palabra gigante de fondo (pre-render desenfocada)
def giant(word):
    f = font(FB, 600)
    bb = f.getbbox(word)
    im = Image.new('L', (bb[2] - bb[0] + 200, bb[3] - bb[1] + 200), 0)
    ImageDraw.Draw(im).text((100 - bb[0], 100 - bb[1]), word, font=f, fill=255)
    im = im.rotate(90, expand=True)
    return im.filter(ImageFilter.GaussianBlur(18))
GIANT = {'BÓVEDA': giant('BÓVEDA'), 'DINERO': giant('DINERO')}

# ------------------------------------------------------------------ subtítulos
KEYW = {'cajero', 'caja', 'fuerte', 'billetes', 'billete', 'pantalla', 'tarjetas', 'tarjeta', 'teclado', 'clave', 'computadora',
        'bóveda', 'acero', 'cajas', 'chip', 'código', 'secreto', 'banco', 'segundo', 'magia', 'rodillos', 'sensor', 'grosor',
        'rechazo', 'ranura', 'tragar', 'dinero', 'dentro', 'abrirlo', 'pegados', 'roto', 'comentarios', 'cajeros'}
def clean(w): return w.strip('.,¡!¿?…').lower()

def build_chunks():
    ws = [list(w) for w in WORDS]
    # corrección de texto de cierre
    chunks = []; cur = []
    for i, (w, a, b) in enumerate(ws):
        cur.append((w, a, b))
        end = w[-1] in '.,!?' or len(cur) >= 4 or (i + 1 < len(ws) and ws[i + 1][1] - b > 0.35)
        if i + 1 < len(ws) and ws[i + 1][0][0] in '¿¡' : end = True
        if end:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for c in chunks:
        a = c[0][1]; b = c[-1][2]
        out.append([c, a, b])
    for i in range(len(out) - 1):
        out[i][2] = min(out[i + 1][1], out[i][2] + 0.35)
    return out
CHUNKS = build_chunks()
# cierre: "Síguenos para ver / más cosas… / por dentro."
def _fix_end():
    ws = [list(w) for w in WORDS]
    i = [k for k, w in enumerate(ws) if w[0].startswith('Síguenos')][0]
    tail = ws[i:]
    tail = [(w if w != 'cosas' else 'cosas…', a, b) for w, a, b in tail]
    groups = [tail[0:3], tail[3:5], tail[5:]]
    while CHUNKS and CHUNKS[-1][1] >= tail[0][1] - 0.01: CHUNKS.pop()
    for gi, gr in enumerate(groups):
        CHUNKS.append([gr, gr[0][1], gr[-1][2] + 0.35])
    for k in range(len(CHUNKS) - 1):
        CHUNKS[k][2] = min(CHUNKS[k][2], CHUNKS[k + 1][1])
    CHUNKS[-1][2] = 60.5
_fix_end()
# la frase final la dice el cierre: se quita de la narración
while CHUNKS and CHUNKS[-1][1] >= 57.3: CHUNKS.pop()
CHUNKS[-1][2] = 57.6

QUESTION = (53.05, 56.0)   # durante la pregunta no se repite en subtítulo

def draw_sub(ov, t):
    if QUESTION[0] <= t < QUESTION[1]: return
    for c, a, b in CHUNKS:
        if a - 0.05 <= t < b:
            words = c
            f = font(FB, 74)
            parts = []
            for w, wa, wb in words:
                col = YEL if clean(w) in KEYW else WHITE
                parts.append((w, col, wa))
            sp = f.getlength(' ')
            tw = sum(f.getlength(p[0]) for p in parts) + sp * (len(parts) - 1)
            scale = min(1.0, 980 / tw)
            if scale < 1: f = font(FB, int(74 * scale)); sp = f.getlength(' '); tw = sum(f.getlength(p[0]) for p in parts) + sp * (len(parts) - 1)
            x = W / 2 - tw / 2; y = 248
            k = up(t, a - 0.05, a + 0.12)
            d = ImageDraw.Draw(ov)
            for w, col, wa in parts:
                vis = t >= wa - 0.06
                if vis:
                    kk = up(t, wa - 0.06, wa + 0.06)
                    dy = int((1 - kk) * 14)
                    d.text((x, y + dy), w, font=f, fill=col + (int(255 * kk),), stroke_width=9, stroke_fill=(0, 0, 0, int(255 * kk)))
                x += f.getlength(w) + sp
            return

# ------------------------------------------------------------------ texto central palabra por palabra (desde desenfoque, degradado blanco->amarillo)
def grad_word(word, size, yellow_full=False):
    f = font(FB, size)
    bb = f.getbbox(word)
    w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).text((30 - bb[0], 30 - bb[1]), word, font=f, fill=255)
    gy = np.linspace(0, 1, h)[:, None, None]
    top = np.array(WHITE, np.float32); bot = np.array(YEL, np.float32)
    if yellow_full: top = np.array((255, 236, 120), np.float32)
    col = (top * (1 - gy) + bot * gy) * np.ones((h, w, 1))
    rgba = np.dstack([col, np.asarray(mask, np.float32)]).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    # borde oscuro suave para legibilidad
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh.putalpha(mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.75)))
    sh.alpha_composite(im)
    return sh
_gw = {}
def gword(word, size, yf=False):
    k = (word, size, yf)
    if k not in _gw: _gw[k] = grad_word(word, size, yf)
    return _gw[k]

def paste_word(ov, im, cx, cy, k, blur_from=14):
    if k <= 0: return
    b = (1 - k) * blur_from
    s = 0.82 + 0.18 * k
    im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if b > 0.5: im2 = im2.filter(ImageFilter.GaussianBlur(b))
    if k < 1:
        a = np.asarray(im2).copy(); a[..., 3] = (a[..., 3] * k).astype(np.uint8); im2 = Image.fromarray(a, 'RGBA')
    ov.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))

CENTER = [  # (palabra, t_in, t_out, x, y, size)
    ('CAJA', 2.06, 3.7, W / 2, 900, 210), ('FUERTE', 2.36, 3.7, W / 2, 1110, 210),
    ('¡MAGIA!', 35.6, 36.9, W / 2, 1000, 200),
]
QWORDS = ['¿ALGUNA', 'VEZ', 'UN', 'CAJERO', 'SE', 'QUEDÓ', 'CON', 'TU', 'TARJETA', 'O', 'TU', 'DINERO?']
QT = [53.10, 53.42, 53.56, 53.76, 54.10, 54.30, 54.48, 54.62, 54.76, 55.30, 55.46, 55.64]
QLINES = [[0, 1], [2, 3], [4, 5, 6, 7], [8], [9, 10, 11]]

def draw_center(ov, t):
    for w, a, b, x, y, s in CENTER:
        if a - 0.1 <= t < b:
            k = up(t, a - 0.08, a + 0.2) * (1 - up(t, b - 0.25, b))
            paste_word(ov, gword(w, s), x, y, k)
    if QT[0] - 0.1 <= t < 57.25:
        fade = 1 - up(t, 56.9, 57.25)
        ys = [700, 850, 990, 1150, 1330]
        sizes = [118, 118, 92, 190, 104]
        for li, idxs in enumerate(QLINES):
            f = font(FB, sizes[li])
            ws = [QWORDS[i] for i in idxs]
            sp = f.getlength(' ')
            tw = sum(f.getlength(x) for x in ws) + sp * (len(ws) - 1)
            x = W / 2 - tw / 2
            for i in idxs:
                wd = QWORDS[i]
                k = up(t, QT[i] - 0.08, QT[i] + 0.18) * fade
                yf = wd == 'TARJETA'
                im = gword(wd, sizes[li], yf) if not yf else yellow_word(wd, sizes[li])
                cw = f.getlength(wd)
                paste_word(ov, im, x + cw / 2, ys[li], k)
                x += cw + sp

_yw = {}
def yellow_word(word, size):
    k = (word, size)
    if k in _yw: return _yw[k]
    f = font(FB, size); bb = f.getbbox(word)
    w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).text((30 - bb[0], 30 - bb[1]), word, font=f, fill=255)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    im.putalpha(mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.75)))
    y = Image.new('RGBA', (w, h), YEL + (255,)); y.putalpha(mask)
    im.alpha_composite(y)
    _yw[k] = im
    return im

# ------------------------------------------------------------------ etiquetas flotantes
LABELS = [
    (9.95, 10.85, 'impresora', '', 'IMPRESORA', -1), (10.05, 10.85, 'camara', '', 'CÁMARA', 1),
    (10.86, 12.6, 'pantalla', 'LA ', 'PANTALLA', 1), (11.76, 13.5, 'lector', 'LECTOR DE ', 'TARJETAS', 1),
    (13.18, 15.2, 'teclado', 'TECLADO ', 'CIFRADO', -1), (15.56, 17.0, 'computadora', '', 'COMPUTADORA', -1),
    (17.64, 19.3, 'boveda', 'BÓVEDA DE ', 'ACERO', -1), (18.88, 20.7, 'cajas', 'CAJAS DE ', 'BILLETES', -1),
    (22.14, 23.4, 'chip', 'CHIP ', 'LEÍDO', 1),
    (36.95, 38.8, 'rodillos', 'RODILLOS DE ', 'GOMA', 1), (39.08, 41.3, 'sensor', 'SENSOR DE ', 'GROSOR', 1),
    (44.6, 46.1, 'rechazo', '', 'RECHAZO', -1), (46.2, 47.9, 'apilador', '', 'APILADOR', -1),
    (48.4, 50.4, 'ranura', '', 'RANURA', -1),
]

def draw_labels(ov, t, an):
    d = ImageDraw.Draw(ov)
    for a, b, key, wt, yt, side in LABELS:
        if not (a <= t < b): continue
        p = an.get(key)
        if not p or p[2] <= 0: continue
        px, py = p[0], p[1]
        if not (-50 < px < W + 50 and 300 < py < H - 150): continue
        k = up(t, a, a + 0.3) * (1 - up(t, b - 0.25, b))
        f = font(FB, 50)
        tw = f.getlength(wt) + f.getlength(yt)
        # posición del rótulo
        if side > 0 and px + 90 + tw > W - 40: side = -1
        if side < 0 and px - 90 - tw < 40: side = 1
        lx = px + side * 90; ly = py - 130
        ly = max(420, min(H - 260, ly))
        tx = lx if side > 0 else lx - tw
        tx = max(40, min(W - 40 - tw, tx))
        al = int(255 * k)
        # línea fina con punto
        ex = px + (lx - px) * k; ey = py + (ly + 30 - py) * k
        d.line([(px, py), (ex, ey)], fill=(255, 255, 255, al), width=3)
        d.line([(ex, ey), (ex + side * (tw + 10) * k if side > 0 else ex - (tw + 10) * k, ey)], fill=(255, 255, 255, al), width=3)
        d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=YEL + (al,), outline=(0, 0, 0, al), width=2)
        if k > 0.3:
            ka = int(255 * up(t, a + 0.1, a + 0.4) * (1 - up(t, b - 0.25, b)))
            x0 = (min(ex, ex + (tw + 10) * side) if side > 0 else ex - tw - 10) + 5
            y0 = ey - 66
            d.text((x0, y0), wt, font=f, fill=(255, 255, 255, ka), stroke_width=6, stroke_fill=(0, 0, 0, ka))
            d.text((x0 + f.getlength(wt), y0), yt, font=f, fill=YEL + (ka,), stroke_width=6, stroke_fill=(0, 0, 0, ka))

# ------------------------------------------------------------------ esquinas
CORN = [(0, 8.9, ['CÓMO', 'FUNCIONA', 'POR DENTRO']), (8.9, 34.4, ['PIEZA', 'POR', 'PIEZA']),
        (34.4, 53.05, ['BILLETE', 'POR', 'BILLETE']), (53.05, 99, ['CÓMO', 'FUNCIONA', 'POR DENTRO'])]
CORN_ALT = {0: ['VISTA', 'EN', 'SECCIÓN'], 1: ['VISTA', 'EXPLOTADA', 'x16 TECLAS'], 2: ['CÁMARA', 'LENTA', '24 FPS'], 3: ['PIEZA', 'POR', 'PIEZA']}
def draw_corners(ov, t):
    d = ImageDraw.Draw(ov)
    f = font(FS, 24)
    for i, (a, b, lines) in enumerate(CORN):
        if a <= t < b:
            k = up(t, a, a + 0.4) * (1 - up(t, b - 0.3, b)) if i > 0 else (1 - up(t, b - 0.3, b))
            alt = CORN_ALT[i]
            al = int(150 * k)
            col = (170, 182, 200, al)
            for j, ln in enumerate(lines):
                d.text((44, 44 + j * 30), ln, font=f, fill=col)
                d.text((W - 44 - f.getlength(alt[j]), 44 + j * 30), alt[j], font=f, fill=col)
                d.text((44, H - 44 - 90 + j * 30), alt[j], font=f, fill=col)
                d.text((W - 44 - f.getlength(ln), H - 44 - 90 + j * 30), ln, font=f, fill=col)

# ------------------------------------------------------------------ clave -> código secreto, banco, contador, check
CODE_CH = '#%&@§ΔΣΩλψЖ¥?!<>{}[]/\\=+'
def draw_code(ov, t, an):
    if not (23.55 <= t < 28.3): return
    d = ImageDraw.Draw(ov)
    k = 1 - up(t, 27.9, 28.3)
    cx, cy = W / 2, 560
    f = font(FM, 120)
    n = sum(1 for tp in (23.66, 23.86, 24.06, 24.26) if t >= tp)
    # caja
    bw, bh = 560, 190
    al = int(230 * k)
    d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), radius=28, fill=(10, 16, 28, int(190 * k)), outline=CYAN + (al,), width=4)
    rnd = random.Random(int(t * 12))
    for i in range(4):
        x = cx - 195 + i * 130
        if i >= n: continue
        m = up(t, 25.44 + i * 0.22, 25.60 + i * 0.22)
        if m < 0.5:
            ch, col = '*', WHITE
        else:
            ch = rnd.choice(CODE_CH) if t < 27.0 else CODE_CH[(i * 7 + 3) % len(CODE_CH)]
            col = YEL if (i + int(t * 6)) % 2 else CYAN
        tw = f.getlength(ch)
        d.text((x - tw / 2 + 20, cy - 78), ch, font=f, fill=col + (al,), stroke_width=4, stroke_fill=(0, 0, 0, al))
    if t >= 25.6:
        f2 = font(FB, 46)
        kk = int(255 * up(t, 25.6, 25.9) * k)
        tx = 'CÓDIGO '; ty = 'SECRETO'
        tw = f2.getlength(tx + ty)
        d.text((cx - tw / 2, cy + 110), tx, font=f2, fill=(255, 255, 255, kk), stroke_width=6, stroke_fill=(0, 0, 0, kk))
        d.text((cx - tw / 2 + f2.getlength(tx), cy + 110), ty, font=f2, fill=YEL + (kk,), stroke_width=6, stroke_fill=(0, 0, 0, kk))

def draw_bank(ov, gl, t, an):
    d = ImageDraw.Draw(ov)
    # banco (arriba, fuera del cajero): ícono genérico sin marca
    if 29.4 <= t < 34.2:
        k = up(t, 29.4, 29.8) * (1 - up(t, 33.8, 34.2))
        cx, cy = W / 2, 520
        al = int(255 * k)
        # columnas de un edificio genérico
        d.polygon([(cx - 120, cy - 40), (cx, cy - 110), (cx + 120, cy - 40)], fill=(20, 30, 46, int(220 * k)), outline=CYAN + (al,))
        for i in range(4):
            x = cx - 90 + i * 60
            d.rectangle((x - 12, cy - 30, x + 12, cy + 60), fill=(20, 30, 46, int(220 * k)), outline=CYAN + (al,), width=3)
        d.rectangle((cx - 130, cy + 62, cx + 130, cy + 80), fill=(20, 30, 46, int(220 * k)), outline=CYAN + (al,), width=3)
        f = font(FB, 52)
        tx = 'TU '; ty = 'BANCO'
        tw = f.getlength(tx + ty)
        d.text((cx - tw / 2, cy + 100), tx, font=f, fill=(255, 255, 255, al), stroke_width=6, stroke_fill=(0, 0, 0, al))
        d.text((cx - tw / 2 + f.getlength(tx), cy + 100), ty, font=f, fill=CYAN + (al,), stroke_width=6, stroke_fill=(0, 0, 0, al))
        gd = ImageDraw.Draw(gl)
        gd.polygon([(cx - 120, cy - 40), (cx, cy - 110), (cx + 120, cy - 40)], outline=CYAN, width=4)
        # pregunta "¿tiene dinero?"
        if 30.5 <= t < 32.3:
            kq = up(t, 30.5, 30.8) * (1 - up(t, 32.0, 32.3))
            f2 = font(FB, 56); q = '¿TIENE DINERO?'
            tw = f2.getlength(q); aq = int(255 * kq)
            d.text((cx - tw / 2, cy + 175), q, font=f2, fill=(255, 255, 255, aq), stroke_width=7, stroke_fill=(0, 0, 0, aq))
    # contador "1 s"
    if 32.24 <= t < 34.35:
        k = up(t, 32.24, 32.4) * (1 - up(t, 34.0, 34.35))
        v = cl((t - 32.30) / (33.55 - 32.30))
        txt = '%.1f s' % v if v < 1 else '1 s'
        im = gword(txt, 230, True) if v >= 1 else gword_num(txt)
        paste_word(ov, im, W / 2, 1080, k, blur_from=6)
    # marca de aprobado amarilla
    if 33.0 <= t < 34.3:
        k = up(t, 33.0, 33.2) * (1 - up(t, 34.0, 34.3))
        cx, cy = W / 2, 800
        s = 1.0 + 0.25 * (1 - up(t, 33.0, 33.25))
        R = 95 * s
        al = int(255 * k)
        d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=YEL + (al,), width=12, fill=(30, 26, 6, int(160 * k)))
        pts = [(cx - R * 0.48, cy + R * 0.02), (cx - R * 0.12, cy + R * 0.38), (cx + R * 0.52, cy - R * 0.36)]
        d.line(pts, fill=YEL + (al,), width=22, joint='curve')
        gd = ImageDraw.Draw(gl)
        gd.ellipse((cx - R, cy - R, cx + R, cy + R), outline=YEL, width=14)
        gd.line(pts, fill=YEL, width=24)

_gn = {}
def gword_num(txt):
    if txt not in _gn:
        if len(_gn) > 64: _gn.clear()
        _gn[txt] = grad_word(txt, 230)
    return _gn[txt]

# ------------------------------------------------------------------ neón, haces en X
def neon(gl_draw, ov_draw, t):
    # arcos que se mueven lento por los bordes
    for i, (cx, cy, R, col, sp, ext) in enumerate([(-640, 720, 760, YEL, 2.2, 38), (W + 640, 1250, 760, CYAN, -2.0, 40),
                                                     (-600, 1500, 720, CYAN, 1.8, 30), (W + 620, 520, 740, YEL, -1.6, 30)]):
        # ángulo base orientado hacia el centro de la pantalla
        base = math.degrees(math.atan2(H / 2 - cy, W / 2 - cx))
        a = base - ext / 2 + 14 * math.sin(t * 0.35 * sp / 2 + i)
        box = (cx - R, cy - R, cx + R, cy + R)
        gl_draw.arc(box, a, a + ext, fill=col, width=12)
        ov_draw.arc(box, a, a + ext, fill=col + (220,), width=4)

def xbeam_k(t):
    k = 0.0
    k = max(k, cl(1 - abs(t - 0.10) / 0.9) if t < 1.2 else 0)
    if 34.35 <= t < 36.2: k = max(k, up(t, 34.35, 34.5) * (1 - up(t, 35.0, 36.2)))
    return k

def xbeams(bg_img, gl_draw, t, cx, cy):
    k = xbeam_k(t)
    if k <= 0.01: return
    L = 2400
    for ang, col in ((58, YEL), (-58, CYAN)):
        a = math.radians(ang)
        dx, dy = math.cos(a) * L, math.sin(a) * L
        p0 = (cx - dx, cy - dy); p1 = (cx + dx, cy + dy)
        gl_draw.line([p0, p1], fill=tuple(int(c * k) for c in col), width=int(40 * k) + 4)
        gl_draw.line([p0, p1], fill=tuple(int(255 * k) for _ in range(3)), width=int(10 * k) + 2)

# ------------------------------------------------------------------ utilidades de imagen
def blur_small(arr8, factor, radius):
    """arr8: uint8 HxWx3 -> desenfoque barato en baja resolución -> float32 0..1 a tamaño completo"""
    im = Image.fromarray(arr8)
    sm_ = im.resize((W // factor, H // factor), Image.BOX).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(sm_.resize((W, H), Image.BILINEAR), np.float32) / 255

def blur_mask(m8, factor, radius):
    im = Image.fromarray(m8, 'L')
    sm_ = im.resize((W // factor, H // factor), Image.BOX).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(sm_.resize((W, H), Image.BILINEAR), np.float32) / 255

def load_exr(fr):
    f = OpenEXR.File(os.path.join(RD, 'm_%05d.exr' % fr))
    rgba = None; z = None
    for p in f.parts:
        for k, v in p.channels.items():
            if k.endswith('Combined'): rgba = v.pixels.astype(np.float32)
            elif k.endswith('.Z') or k.endswith('Depth.Z') or k == 'Z' or k.endswith('Depth'): z = v.pixels.astype(np.float32)
    if z is not None and z.ndim == 3: z = z[..., 0]
    return rgba, z

def frame(fr):
    t = fr / FPS
    rgba, z = load_exr(fr)
    an = json.load(open(os.path.join(RD, 'a_%05d.json' % fr)))
    glow = np.asarray(Image.open(os.path.join(RD, 'g_%05d.png' % fr)).convert('RGB'))
    rgb = np.clip(rgba[..., :3], 0, 4); alpha = np.clip(rgba[..., 3:4], 0, 1)

    # ---- fondo dinámico (palabra gigante + arcos + haces), en sRGB 8 bits sobre fondo estático
    bgover = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    word = 'BÓVEDA' if t < 34.4 else 'DINERO'
    gim = GIANT[word]
    kk = 1 - up(t, 34.0, 34.4) if t < 34.4 else up(t, 34.4, 34.9)
    if t > 59.0: kk *= 1 - up(t, 59.0, 60.0)
    gx = int(W / 2 - gim.width / 2 + 60 * math.sin(t * 0.25))
    gy = int(H / 2 - gim.height / 2 - 40 * t % 1 * 0)
    ga = gim.point(lambda v: int(v * 0.16 * kk))
    bgover.paste(Image.new('RGBA', gim.size, (190, 205, 230, 255)), (gx, gy), ga)
    gl_img = Image.new('RGB', (W, H), (0, 0, 0))
    gl_draw = ImageDraw.Draw(gl_img)
    bo_draw = ImageDraw.Draw(bgover)
    neon(gl_draw, bo_draw, t)
    c = an.get('centro', [W / 2, H / 2, 1])
    cx = cl(c[0], 200, W - 200); cy = cl(c[1], 500, H - 500)
    xbeams(bgover, gl_draw, t, cx, cy)
    bo = np.asarray(bgover, np.float32) / 255
    bg = BG * (1 - bo[..., 3:4]) + s2l(bo[..., :3] * 255) * bo[..., 3:4]
    # haces visibles detrás del objeto: añadir núcleo al fondo
    g8 = np.asarray(gl_img)
    gb = g8.astype(np.float32) / 255
    gbb = blur_small(g8, 4, 4) * 0.9 + blur_small(g8, 12, 6) * 0.9
    bg = bg + s2l(np.clip(gb * 0.6 + gbb, 0, 1) * 255) * 1.1

    # ---- resaltado de pieza (canal R del pase de brillo)
    hl = glow[..., 0]
    hl_on = hl.max() > 40
    col = rgb.copy()
    if hl_on:
        hk = hl.max() / 255.0
        hn = (hl.astype(np.float32) / max(1, hl.max()))
        h8 = (hn * 255).astype(np.uint8)
        dil = blur_mask(h8, 2, 3)
        dil = np.clip(dil * 3.0, 0, 1)[..., None]
        col = col * (1 - 0.55 * hk * (1 - dil))
        col = col + hn[..., None] * s2l(YEL) * 0.06 * hk
        edge = np.clip(dil[..., 0] - hn, 0, 1) * hk
    else:
        edge = None
    # ---- luz de borde (rim) sobre la silueta del objeto
    a8 = (alpha[..., 0] * 255).astype(np.uint8)
    ab = blur_mask(a8, 4, 4)
    rim = np.clip(alpha[..., 0] - ab, 0, 1)[..., None] * 2.2
    col = col + rim * s2l((150, 200, 255)) * 0.6
    # ---- objeto sobre fondo (premultiplicado)
    out = col + bg * (1 - alpha)
    # ---- profundidad: desenfoque según distancia al foco
    if z is not None:
        zc = z[H // 2 - 160:H // 2 + 160, W // 2 - 120:W // 2 + 120]
        zc = zc[zc < 1e3]
        if zc.size > 50:
            zf = float(np.median(zc))
            coc = np.clip(np.abs(np.where(z < 1e3, z, zf * 3) - zf) / (zf * 0.9) - 0.12, 0, 1)
            coc = coc * alpha[..., 0] + (1 - alpha[..., 0]) * 0.0
            if coc.max() > 0.05:
                o8 = (l2s(out) * 255).astype(np.uint8)
                bl = s2l(blur_small(o8, 3, 3.0) * 255)
                cc = np.clip(coc * 1.4, 0, 1)[..., None]
                out = out * (1 - cc) + bl * cc
    # ---- capa de luces: amarillo/cian del pase de brillo + borde de pieza + neón/haces
    gy_ = glow[..., 1].astype(np.float32) / 255; gc_ = glow[..., 2].astype(np.float32) / 255
    L = gy_[..., None] * np.array([1.0, 0.82, 0.15], np.float32) + gc_[..., None] * np.array([0.22, 0.88, 1.0], np.float32)
    if edge is not None:
        L = L + np.clip(edge * 1.6, 0, 1)[..., None] * np.array([1.0, 0.85, 0.1], np.float32)
    if xbeam_k(t) > 0.01:
        L = L + gb * 0.45
    L8 = (np.clip(L, 0, 1) * 255).astype(np.uint8)
    b1 = blur_small(L8, 4, 3); b2 = blur_small(L8, 8, 6); b3 = blur_small(L8, 16, 6)
    # destello anamórfico suave
    st = Image.fromarray(L8).resize((W // 16, H // 8), Image.BOX).filter(ImageFilter.BoxBlur(0))
    st = np.asarray(st.resize((W // 64, H // 8), Image.BOX).resize((W, H), Image.BILINEAR), np.float32) / 255
    bloom = L * 0.85 + b1 * 0.9 + b2 * 0.8 + b3 * 0.7 + st * 0.35
    out = out + s2l(np.clip(bloom, 0, 1) * 255) * 1.0 + bloom * 0.25
    # destellos de transición
    fl = 0.0
    fl = max(fl, 0.45 * (1 - up(t, 0.0, 0.17)))
    fl = max(fl, 0.35 * pulse(t, 8.85, 9.25, 0.08, 0.3))
    fl = max(fl, 0.45 * pulse(t, 34.38, 34.8, 0.05, 0.35))
    fl = max(fl, 0.25 * pulse(t, 53.0, 53.4, 0.08, 0.3))
    if fl > 0: out = out + fl
    if 44.95 <= t < 45.6:   # destello en la caja de rechazo
        p = an.get('rechazo')
        if p:
            k = 1 - (t - 44.95) / 0.65
            yy, xx = np.ogrid[0:H, 0:W]
            d2 = ((xx - p[0]) ** 2 + (yy - p[1]) ** 2) / (260.0 ** 2)
            out = out + (np.exp(-d2)[..., None] * s2l(YEL) * 0.9 * k).astype(np.float32)
    # ---- viñeta y tono
    out = out * VIG
    out = out * 1.08
    s = l2s(out / (1 + 0.12 * out))
    img = Image.fromarray((np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8))

    # ---- textos 2D
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ovd = ImageDraw.Draw(ov)
    draw_corners(ov, t)
    draw_labels(ov, t, an)
    gl2 = Image.new('RGB', (W, H), (0, 0, 0))
    draw_code(ov, t, an)
    draw_bank(ov, gl2, t, an)
    draw_center(ov, t)
    draw_sub(ov, t)
    g2 = np.asarray(gl2)
    if g2.max() > 0:
        gb = blur_small(g2, 4, 5)
        base = np.asarray(img, np.float32) / 255
        img = Image.fromarray((np.clip(base + gb * 0.9, 0, 1) * 255).astype(np.uint8))
    img = img.convert('RGBA'); img.alpha_composite(ov); img = img.convert('RGB')
    # fundido a negro final
    if t > 57.3:
        k = up(t, 57.3, 57.9)
        img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), k)
    return img

if __name__ == '__main__':
    if os.environ.get('PREVIEW'):
        frs = [int(x) for x in os.environ['FRAMES'].split(',')]
        ims = [frame(f) for f in frs]
        cols = min(len(ims), 4); rows = (len(ims) + cols - 1) // cols
        sc = 0.3
        Wt, Ht = int(W * sc), int(H * sc)
        M = Image.new('RGB', (Wt * cols, Ht * rows))
        for i, im in enumerate(ims): M.paste(im.resize((Wt, Ht), Image.LANCZOS), ((i % cols) * Wt, (i // cols) * Ht))
        M.save(os.environ['PREVIEW'])
        if os.environ.get('FULL'): ims[0].save(os.environ['FULL'])
    else:
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        out = sys.stdout.buffer
        import time
        for fr in range(f0, f1):
            t0 = time.time()
            out.write(frame(fr).tobytes())
            if fr % 48 == 0: print('comp', fr, '%.2f' % (time.time() - t0), file=sys.stderr, flush=True)
