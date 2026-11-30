"""Composición 2D: fondo degradado, contornos (pase de IDs), etiquetas flotantes,
subtítulos sincronizados y cierre. Escribe frames RGB crudos a stdout (para ffmpeg)
o PNG sueltos con --png.

python3 comp.py RENDER_DIR ID_DIR anchors.json words.json outro.mp4 [--frames a b step] [--png OUTDIR] [--no-outro]
"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 66.5
NF = int(round(DUR * FPS))
OUTRO_T = 63.3
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
RED = (255, 52, 52)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

# ------------------------------------------------------------- etiquetas
# (ancla, inicio, fin, texto con *clave*, desplazamiento dx, dy en px)
LABELS = [
    ('cab', 3.6, 6.2, 'La *CABINA*', -200, 150),
    ('cables', 3.8, 6.2, '*CABLES*', -230, -140),
    ('pulley', 4.0, 6.2, '*POLEA*', -250, -120),
    ('motor', 4.2, 6.2, '*MOTOR*', 200, -120),
    ('cw', 4.4, 6.2, '*CONTRAPESO*', 120, 140),
    ('rails', 4.6, 6.2, '*RIELES*', 0, -300),
    ('brakes', 4.8, 6.2, '*FRENOS*', 140, 170),
    ('sensor', 4.95, 6.2, '*SENSOR*', 230, 60),
    ('cabBottom', 6.5, 8.45, 'Abajo: *VACÍO*', -120, 230),
    ('cables', 8.55, 12.85, 'Cables de *ACERO*', -230, -160),
    ('pulley', 13.1, 15.8, 'Gran *POLEA*', -260, -230),
    ('cw', 18.3, 21.0, 'El *CONTRAPESO*', 40, -260),
    ('cab', 21.4, 25.7, 'Cabina + *GENTE*', -170, -200),
    ('cw', 21.6, 25.7, '≈ mismo *PESO*', 140, -220),
    ('motor', 26.5, 28.35, 'El *MOTOR*', -220, 240),
    ('cab', 30.4, 32.9, 'Cabina *SUBE* ↑', -200, -170),
    ('cw', 31.7, 32.9, 'Contrapeso *BAJA* ↓', 60, 200),
    ('cab', 33.3, 35.7, 'Cabina *BAJA* ↓', -200, 200),
    ('cw', 34.4, 35.7, 'Contrapeso *SUBE* ↑', 60, -200),
    ('broken', 36.8, 38.2, '¡Se *ROMPE*!', -220, -200),
    ('cablesTop', 38.4, 42.2, 'Cada uno aguanta *SOLO*', -150, -220),
    ('cab', 42.8, 44.7, 'Demasiado *RÁPIDO*', -170, -220),
    ('sensor', 44.85, 46.5, '*SENSOR* de velocidad', 100, 260),
    ('brakes', 47.6, 51.8, '*FRENOS* de seguridad', 60, 280),
    ('railsB', 49.3, 51.8, 'Se agarran del *RIEL*', -40, -330),
    ('plat', 53.0, 57.6, 'Año *1854*', 160, -60),
    ('inventor', 55.5, 57.6, 'Inventor en *NUEVA YORK*', -150, -260),
    ('rope', 58.15, 59.8, '¡Cortan la *CUERDA*!', -120, -200),
    ('pawl', 59.1, 61.45, '¡No se *CAYÓ*!', 60, 260),
]

def parse(text):
    """'a *b* c' -> [(texto, rojo?)]"""
    out = []
    parts = text.split('*')
    for i, p in enumerate(parts):
        if p:
            out.append((p, i % 2 == 1))
    return out

_fonts = {}
def font(sz):
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]

def text_runs_size(runs, f):
    w = 0
    for s, _ in runs:
        w += f.getlength(s)
    asc, desc = f.getmetrics()
    return w, asc + desc

def draw_runs(d, x, y, runs, f, stroke):
    for s, red in runs:
        d.text((x, y), s, font=f, fill=RED if red else WHITE, stroke_width=stroke, stroke_fill=BLACK)
        x += f.getlength(s)

def draw_label(img, anchor, txt, dx, dy, a):
    """a: progreso de aparición 0..1 (y desaparición)."""
    if a <= 0:
        return
    ax, ay, az = anchor
    if az <= 0:
        return
    pop = 1.0 + 0.12 * math.sin(clamp(a) * math.pi) if a < 1 else 1.0
    sz = int(round(62 * (0.6 + 0.4 * sm(a)) * pop))
    f = font(max(sz, 10))
    runs = parse(txt)
    tw, th = text_runs_size(runs, f)
    lx, ly = ax + dx, ay + dy
    # mantener dentro de la zona segura
    lx = clamp(lx, 40 + tw / 2, W - 40 - tw / 2)
    ly = clamp(ly, 170, 1330)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # línea fina desde la pieza a la etiqueta
    la = sm(a * 1.6)
    # punto del borde de la caja de texto más cercano a la pieza
    bx = clamp(ax, lx - tw / 2 + 10, lx + tw / 2 - 10)
    by = clamp(ay, ly - th / 2 + 6, ly + th / 2 - 6)
    if abs(ay - ly) * tw > abs(ax - lx) * th:
        by = ly + (th / 2 if ay > ly else -th / 2)
    ex = ax + (bx - ax) * la
    ey = ay + (by - ay) * la
    d.line([(ax, ay), (ex, ey)], fill=(0, 0, 0, 255), width=7)
    d.line([(ax, ay), (ex, ey)], fill=(255, 255, 255, 255), width=3)
    r = 9
    d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=4)
    if a > 0.25:
        draw_runs(d, lx - tw / 2, ly - th / 2, runs, f, max(4, int(sz * 0.13)))
    alpha = clamp(a * 3)
    if alpha < 1:
        arr = np.asarray(layer).copy()
        arr[..., 3] = (arr[..., 3] * alpha).astype(np.uint8)
        layer = Image.fromarray(arr)
    img.alpha_composite(layer)

# ------------------------------------------------------------- subtítulos
KEY = {'ascensor', 'sostiene', 'cabina', 'piso', 'cables', 'cable', 'acero', 'polea', 'secreto',
       'contrapeso', 'balanza', 'motor', 'fuerza', 'sube', 'baja', 'rompe', 'solo', 'rápido',
       'sensor', 'frenos', 'seguridad', 'rieles', 'detiene', '1854', 'cayó', 'seguro', 'cuerda', 'pesa'}

def norm(w):
    return w.lower().strip('¿?¡!,.;:')

def make_chunks(words):
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        txt = ' '.join(x['w'] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end = w['w'][-1] in ',.?!' or len(txt) >= 16 or nxt is None or \
            (nxt and nxt['s'] - w['e'] > 0.35)
        if nxt is not None and len(txt + ' ' + nxt['w']) > 22:
            end = True
        if end:
            chunks.append(cur)
            cur = []
    out = []
    for i, c in enumerate(chunks):
        t0 = c[0]['s'] - 0.05
        t1 = chunks[i + 1][0]['s'] - 0.05 if i + 1 < len(chunks) else c[-1]['e'] + 0.5
        t1 = min(t1, c[-1]['e'] + 0.9)
        out.append((t0, t1, c))
    return out

def draw_subs(img, t, chunks):
    for t0, t1, c in chunks:
        if t0 <= t < t1:
            f = font(76)
            words = [x['w'] for x in c]
            runs = []
            for k, x in enumerate(c):
                s = x['w'] + (' ' if k < len(c) - 1 else '')
                runs.append((s, norm(x['w']) in KEY))
            tw, th = text_runs_size(runs, f)
            # pop de entrada
            a = sm((t - t0) / 0.12)
            sc = 0.85 + 0.15 * a
            if sc < 0.999:
                f = font(int(76 * sc))
                tw, th = text_runs_size(runs, f)
            d = ImageDraw.Draw(img)
            x = W / 2 - tw / 2
            y = 1500 - th / 2
            # palabra actual: ligero subrayado-resaltado en amarillo
            for k, x_ in enumerate(c):
                s, red = runs[k]
                col = RED if red else WHITE
                if x_['s'] <= t < x_['e'] + 0.08 and not red:
                    col = (255, 236, 80)
                d.text((x, y), s, font=f, fill=col, stroke_width=9, stroke_fill=BLACK)
                x += f.getlength(s)
            return

# ---------------------------------------------------------------- fondo
def gradient():
    y = np.linspace(0, 1, H)[:, None, None]
    x = np.linspace(-1, 1, W)[None, :, None]
    top = np.array([0.86, 0.90, 0.94])
    bot = np.array([0.60, 0.67, 0.76])
    g = top * (1 - y) + bot * y
    v = 1 - 0.06 * (x ** 2)
    return np.clip(g * v, 0, 1).astype(np.float32)

BG = gradient()

def outline_mask(idimg):
    a = idimg.astype(np.int32)
    code = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    mag = (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)
    e = np.zeros(code.shape, bool)
    dx = (code[:, 1:] != code[:, :-1]) & ~mag[:, 1:] & ~mag[:, :-1]
    dy = (code[1:, :] != code[:-1, :]) & ~mag[1:, :] & ~mag[:-1, :]
    e[:, 1:] |= dx
    e[:, :-1] |= dx
    e[1:, :] |= dy
    e[:-1, :] |= dy
    m = Image.fromarray((e * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    return np.asarray(m).astype(np.float32)[..., None] / 255.0

def compose(f, rdir, idir, anchors, chunks, outro, no_outro=False):
    t = f / FPS
    rp = os.path.join(rdir, f'{f:05d}.png')
    im = Image.open(rp).convert('RGBA')
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    arr = np.asarray(im).astype(np.float32) / 255.0
    col = arr[..., :3] * arr[..., 3:4] + BG * (1 - arr[..., 3:4])
    ip = os.path.join(idir, f'{f:05d}.png')
    if os.path.exists(ip):
        idm = np.asarray(Image.open(ip).convert('RGB'))
        if idm.shape[:2] != (H, W):
            idm = np.asarray(Image.fromarray(idm).resize((W, H), Image.NEAREST))
        m = outline_mask(idm)
        col = col * (1 - m * 0.92)
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    fr = anchors[min(f, len(anchors) - 1)]
    for key, a0, a1, txt, dx, dy in LABELS:
        if a0 - 0.01 <= t <= a1 + 0.3:
            a = min(clamp((t - a0) / 0.35), 1 - clamp((t - a1) / 0.25))
            if t > a1:
                a = 1 - clamp((t - a1) / 0.25)
                if a <= 0:
                    continue
            draw_label(img, fr[key], txt, dx, dy, a)
    if no_outro or t < OUTRO_T + 0.25:
        draw_subs(img, t, chunks)
    out = img.convert('RGB')
    if not no_outro and t >= OUTRO_T:
        k = min(int(round((t - OUTRO_T) * FPS)), len(outro) - 1)
        o = outro[k]
        a = sm((t - OUTRO_T) / 0.3)
        out = Image.blend(out, o, a)
    return out

def load_outro(path):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True, check=True).stdout
    n = len(p) // (W * H * 3)
    return [Image.frombuffer('RGB', (W, H), p[i * W * H * 3:(i + 1) * W * H * 3]) for i in range(n)]

if __name__ == '__main__':
    args = sys.argv[1:]
    rdir, idir, anc, wj, outro_p = args[:5]
    a, b, step = 0, NF, 1
    png = None
    no_outro = '--no-outro' in args
    if '--frames' in args:
        i = args.index('--frames')
        a, b, step = int(args[i + 1]), int(args[i + 2]), int(args[i + 3])
    if '--png' in args:
        png = args[args.index('--png') + 1]
        os.makedirs(png, exist_ok=True)
    anchors = json.load(open(anc))
    chunks = make_chunks(json.load(open(wj)))
    outro = load_outro(outro_p)
    out = sys.stdout.buffer
    for f in range(a, b, step):
        im = compose(f, rdir, idir, anchors, chunks, outro, no_outro)
        if png:
            im.save(os.path.join(png, f'{f:05d}.jpg'), quality=88)
        else:
            out.write(im.tobytes())
