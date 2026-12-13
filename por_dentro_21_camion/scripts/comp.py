# Composicion 2D: fondo, glow, neon, desenfoque ligero, etiquetas, subtitulos, textos, transiciones.
import json, math, os, sys, re, unicodedata, difflib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
D = os.path.dirname(os.path.abspath(__file__))
RD = os.path.join(D, 'render')
NF = 1410
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
YEL = (255, 210, 26)
CYAN = (34, 211, 238)
WHITE = (255, 255, 255)
_fc = {}
def font(sz):
    if sz not in _fc: _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, a, b): return cl((t - a) / (b - a))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def back_out(u, s=1.9):
    u = cl(u) - 1
    return u * u * ((s + 1) * u + s) + 1

# ---------------------------------------------------------------- subtitles
SCRIPT = """¿Por qué el camión de basura no se llena enseguida, si recoge la basura de todo el barrio? Porque por dentro la está aplastando sin parar.
Atrás tiene una boca grande donde cae la basura. Pero esa boca no es solo un hueco: ahí adentro hay dos placas de acero enormes.
Una baja como una pala, barre toda la basura hacia arriba… y la otra la empuja con fuerza hacia el fondo del camión.
Pero eso no es todo. Esas placas no las mueve el motor directamente. Las mueven pistones llenos de aceite a una presión tan alta que pueden empujar toneladas.
Y hay algo más. Adentro, al fondo, hay una pared que se va echando para atrás poco a poco. La basura queda apretada entre las dos… y se aplasta hasta ocupar mucho menos espacio.
Por eso un solo camión puede recoger la basura de cientos de casas en un viaje.
Y cuando llega al vertedero, la puerta de atrás se levanta… y esa misma pared empuja toda la basura hacia afuera.
¿Sabías que el camión aplastaba la basura? Cuéntame en los comentarios.
Síguenos para ver más cosas… por dentro."""

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

sw = SCRIPT.split()
ww = json.load(open(os.path.join(D, 'words.json')))
a_n = [norm(x) for x in sw]; b_n = [norm(x['w']) for x in ww]
sm_ = difflib.SequenceMatcher(None, a_n, b_n, autojunk=False)
tim = [None] * len(sw)
for tag, i1, i2, j1, j2 in sm_.get_opcodes():
    if tag in ('equal', 'replace'):
        for k in range(i2 - i1):
            j = j1 + min(k, j2 - j1 - 1) if j2 > j1 else None
            if j is not None: tim[i1 + k] = (ww[j]['s'], ww[j]['e'])
for i in range(len(tim)):
    if tim[i] is None:
        prev = tim[i - 1] if i else (0, 0)
        tim[i] = (prev[1], prev[1] + 0.2)

KEY = set('basura camion aplastando boca placas acero enormes pala arriba empuja fuerza fondo pistones aceite presion '
          'toneladas pared apretada aplasta espacio cientos casas vertedero puerta levanta afuera aplastaba comentarios '
          'siguenos dentro motor hueco'.split())
chunks = []
cur = []
for i, w in enumerate(sw):
    cur.append(i)
    end_p = bool(re.search(r'[,.?:…!]$', w))
    if end_p or len(cur) >= 3 and not (len(cur) == 3 and i + 1 < len(sw) and len(sw[i + 1]) <= 2 and not end_p) or len(cur) >= 4:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
SUBS = []
for ci, c in enumerate(chunks):
    s = tim[c[0]][0] - 0.04
    e = tim[c[-1]][1] + 0.25
    if ci + 1 < len(chunks):
        e = min(max(e, tim[chunks[ci + 1][0]][0] - 0.06), tim[chunks[ci + 1][0]][0] - 0.02)
    SUBS.append((s, e, [sw[k] for k in c]))
json.dump(SUBS, open(os.path.join(D, 'subs.json'), 'w'), ensure_ascii=False, indent=0)

def draw_rich(dr, x, y, parts, sz, stroke, anchor_center=True):
    # parts: list of (text, color); draws on one line centered at x
    f = font(sz)
    sp = f.getlength(' ')
    widths = [f.getlength(p[0]) for p in parts]
    total = sum(widths) + sp * (len(parts) - 1)
    cx = x - total / 2 if anchor_center else x
    for (txt, col), wdt in zip(parts, widths):
        dr.text((cx, y), txt, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor='lm')
        cx += wdt + sp
    return total

def sub_layer(t, layer):
    if t >= 55.95: return
    for s, e, words in SUBS:
        if s <= t < e:
            u = (t - s) / 0.16
            sc = 0.75 + 0.25 * back_out(u, 2.5) if u < 1 else 1.0
            sz = int(96 * sc)
            parts = [(w.upper(), YEL if norm(w) in KEY else WHITE) for w in words]
            f = font(96)
            tot = sum(f.getlength(p[0]) for p in parts) + f.getlength(' ') * (len(parts) - 1)
            if tot > 980: sz = int(sz * 980 / tot)
            dr = ImageDraw.Draw(layer)
            draw_rich(dr, W / 2, 330 + (1 - min(1, u)) * 18, parts, sz, max(6, sz // 9))
            break

# ---------------------------------------------------------------- labels
LABELS = [  # t0, t1, anchor, parts
    (10.5, 14.05, 'cab', [('CABINA', YEL)]),
    (10.8, 14.05, 'chassis', [('CHASIS', YEL)]),
    (11.1, 14.05, 'body', [('CAJA', YEL)]),
    (11.4, 14.05, 'tail', [('COMPUERTA', YEL), ('TRASERA', WHITE)]),
    (11.8, 14.05, 'pistons', [('PISTONES', YEL)]),
    (12.1, 14.05, 'pump', [('BOMBA', YEL)]),
    (12.7, 14.05, 'plates', [('PLACAS', YEL), ('DE ACERO', WHITE)]),
    (15.1, 21.0, 'sweep', [('PALA', YEL)]),
    (18.35, 21.0, 'slide', [('EMPUJADOR', YEL)]),
    (22.7, 24.3, 'pump', [('BOMBA', YEL), ('HIDRÁULICA', WHITE)]),
    (25.4, 30.15, 'hero', [('PISTÓN', YEL), ('HIDRÁULICO', WHITE)]),
    (26.7, 30.15, 'oil', [('ACEITE', YEL), ('A PRESIÓN', WHITE)]),
    (32.9, 41.15, 'eject', [('PLACA', WHITE), ('EYECTORA', YEL)]),
    (47.2, 49.3, 'tailgate', [('COMPUERTA', YEL)]),
    (49.4, 51.95, 'eject', [('PLACA', WHITE), ('EYECTORA', YEL)]),
]
LSIDE = {}  # sticky side per label

def label_layer(t, meta, layer, glow):
    dr = ImageDraw.Draw(layer)
    dg = ImageDraw.Draw(glow)
    a = meta['a']
    placed = []
    for li, (t0, t1, key, parts) in enumerate(LABELS):
        if not (t0 <= t < t1) or key not in a: continue
        ax, ay, az = a[key]
        if key == 'pump' and t > 20: ay += 55
        if az <= 0 or not (-50 < ax < W + 50 and 450 < ay < H + 50): continue
        u = seg(t, t0, t0 + 0.3)
        out = seg(t, t1 - 0.2, t1)
        alpha = 1 - out
        if li not in LSIDE:
            LSIDE[li] = 1 if ax < W / 2 else -1
        side = LSIDE[li]
        f = font(54)
        sp = f.getlength(' ')
        tw = sum(f.getlength(p[0]) for p in parts) + sp * (len(parts) - 1)
        lx = ax + side * 170
        ly = ay - 150
        # keep inside frame
        lx = min(max(lx, 40 + tw / 2 + 10), W - 40 - tw / 2 - 10) if True else lx
        ly = min(max(ly, 560), H - 120)
        # avoid overlap with already placed labels
        for (px, py) in placed:
            if abs(py - ly) < 80 and abs(px - lx) < 400:
                ly = py + 90 if ly >= py else py - 90
        placed.append((lx, ly))
        ex_ = lx - side * (tw / 2 + 14)
        ex_, ey = ex_, ly
        # line grows
        gx = ax + (ex_ - ax) * ss(u * 1.6)
        gy = ay + (ey - ay) * ss(u * 1.6)
        A = int(255 * alpha)
        dr.line([(ax, ay), (gx, gy)], fill=(0, 0, 0, A), width=7)
        dr.line([(ax, ay), (gx, gy)], fill=(255, 255, 255, A), width=3)
        r = 9
        dr.ellipse([ax - r - 3, ay - r - 3, ax + r + 3, ay + r + 3], fill=(0, 0, 0, A))
        dr.ellipse([ax - r, ay - r, ax + r, ay + r], fill=CYAN + (A,))
        dg.ellipse([ax - 22, ay - 22, ax + 22, ay + 22], fill=CYAN + (int(200 * alpha),))
        dg.line([(ax, ay), (gx, gy)], fill=CYAN + (int(110 * alpha),), width=8)
        tu = seg(t, t0 + 0.18, t0 + 0.42)
        if tu > 0:
            sc = 0.7 + 0.3 * back_out(tu, 2.2)
            sz = int(54 * sc)
            tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            dt = ImageDraw.Draw(tmp)
            draw_rich(dt, lx, ly, [(p[0], p[1] + (255,)) for p in parts], sz, 7)
            if alpha < 1 or tu < 1:
                al = np.array(tmp.split()[3], dtype=np.float32) * alpha * min(1, tu * 1.5)
                tmp.putalpha(Image.fromarray(al.astype(np.uint8)))
            layer.alpha_composite(tmp)

def dim_line(t, meta, layer, glow):
    if not (36.3 <= t < 41.1): return
    a = meta['a']
    if 'pileL' not in a or 'pileR' not in a: return
    x0, y0, _ = a['pileL']; x1, y1, _ = a['pileR']
    al = seg(t, 36.3, 36.6) * (1 - seg(t, 40.9, 41.1))
    A = int(255 * al)
    dr = ImageDraw.Draw(layer); dg = ImageDraw.Draw(glow)
    y = (y0 + y1) / 2
    for (w_, c) in ((9, (0, 0, 0, A)), (4, CYAN + (A,))):
        dr.line([(x0, y), (x1, y)], fill=c, width=w_)
        dr.line([(x0, y - 22), (x0, y + 22)], fill=c, width=w_)
        dr.line([(x1, y - 22), (x1, y + 22)], fill=c, width=w_)
    dg.line([(x0, y), (x1, y)], fill=CYAN + (int(160 * al),), width=14)

# ---------------------------------------------------------------- big texts
def big_text(layer, glow, t):
    dr = ImageDraw.Draw(layer)
    if 0.1 <= t < 4.5:   # animated question mark
        u = seg(t, 0.1, 0.5)
        out = seg(t, 4.2, 4.5)
        sc = back_out(u, 2.6) * (1 - out)
        if sc > 0.02:
            sz = int(330 * sc)
            ang = 8 * math.sin(t * 3.2)
            tmp = Image.new('RGBA', (700, 700), (0, 0, 0, 0))
            d = ImageDraw.Draw(tmp)
            d.text((350, 350), '?', font=font(max(10, sz)), fill=YEL + (255,), stroke_width=max(2, sz // 14), stroke_fill=(0, 0, 0), anchor='mm')
            tmp = tmp.rotate(ang, resample=Image.BICUBIC)
            y = 720 + 25 * math.sin(t * 4.0)
            layer.alpha_composite(tmp, (int(770 - 350), int(y - 350)))
            g = tmp.copy()
            glow.alpha_composite(g, (int(770 - 350), int(y - 350)))
    if 52.2 <= t < 55.9:
        u = seg(t, 52.2, 52.55)
        out = seg(t, 55.65, 55.9)
        sc = back_out(u, 2.4) * (1 - out)
        if sc > 0.02:
            ang = 3 * math.sin((t - 52.2) * 5)
            tmp = Image.new('RGBA', (W, 400), (0, 0, 0, 0))
            d = ImageDraw.Draw(tmp)
            sz = int(118 * sc)
            draw_rich(d, W / 2, 200, [('¿SABÍAS', WHITE + (255,)), ('ESTO?', YEL + (255,))], sz, max(3, sz // 11))
            tmp = tmp.rotate(ang, resample=Image.BICUBIC)
            layer.alpha_composite(tmp, (0, 1380))
            glow.alpha_composite(tmp, (0, 1380))
    if 56.05 <= t:
        lines = [([('SÍGUENOS', YEL)], 56.05), ([('PARA VER MÁS COSAS…', WHITE)], 56.35), ([('POR', WHITE), ('DENTRO.', YEL)], 57.05)]
        for i, (parts, t0) in enumerate(lines):
            u = seg(t, t0, t0 + 0.3)
            if u <= 0: continue
            sc = 0.6 + 0.4 * back_out(u, 2.4)
            sz = int((112 if i != 1 else 84) * sc)
            y = 1360 + i * 135
            tmp = Image.new('RGBA', (W, 220), (0, 0, 0, 0))
            d = ImageDraw.Draw(tmp)
            draw_rich(d, W / 2, 110, [(p[0], p[1] + (255,)) for p in parts], sz, max(3, sz // 10))
            if u < 1:
                al = np.array(tmp.split()[3], dtype=np.float32) * min(1, u * 2)
                tmp.putalpha(Image.fromarray(al.astype(np.uint8)))
            layer.alpha_composite(tmp, (0, int(y - 110)))

# ---------------------------------------------------------------- background
yy = np.linspace(0, 1, H)[:, None]
top = np.array([0x0F, 0x17, 0x24], np.float32) / 255
bot = np.array([0x1E, 0x2A, 0x3D], np.float32) / 255
BG = (top[None, None, :] * (1 - yy[..., None]) + bot[None, None, :] * yy[..., None]) * np.ones((H, W, 1), np.float32)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
RAD = np.exp(-(((X - 540) / 620) ** 2 + ((Y - 860) / 760) ** 2))
BACKLIGHT = RAD[..., None] * np.array([0.10, 0.20, 0.32], np.float32)
VIGN = 1 - 0.35 * np.clip(((X - 540) / 760) ** 2 + ((Y - 960) / 1250) ** 2, 0, 1) ** 1.4
EDGE = np.clip((np.abs(Y - 980) - 640) / 320, 0, 1) ** 1.2  # blur mask top/bottom
CUTS = [7.3, 41.25, 45.7, 52.05]

def blur_np(a, r, down=4):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    sm = im.resize((W // down, H // down), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / down))
    return np.asarray(sm.resize((W, H), Image.BILINEAR), dtype=np.float32) / 255

def frame(f):
    t = f / FPS
    meta = json.load(open(os.path.join(RD, f'm{f:05d}.json')))
    rim = np.asarray(Image.open(os.path.join(RD, f'f{f:05d}.png')).convert('RGBA'), dtype=np.float32) / 255
    rgb, al = rim[..., :3], rim[..., 3:4]
    rgb = np.clip(rgb * 1.22 + 0.015, 0, 1) ** 0.88          # lift (maqueta bright)
    bgc = BG + BACKLIGHT * (1.0 if meta['env'] == 'studio' else 0.6)
    img = bgc * (1 - al) + rgb * al
    # glow: bright saturated parts
    mx = img.max(axis=2, keepdims=True); mn = img.min(axis=2, keepdims=True)
    sat = (mx - mn) / (mx + 1e-4)
    mask = np.clip((mx - 0.55) / 0.35, 0, 1) * np.clip((sat - 0.35) / 0.4, 0, 1)
    glow = blur_np(img * mask, 28, 4) * 0.75 + blur_np(img * mask, 70, 8) * 0.45
    img = 1 - (1 - img) * (1 - glow)
    # light blur on top/bottom edges
    bl = blur_np(img, 5, 2)
    img = img * (1 - EDGE[..., None] * 0.7) + bl * (EDGE[..., None] * 0.7)
    img = img * VIGN[..., None]
    # overlays
    base = Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8)).convert('RGBA')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    label_layer(t, meta, layer, gl)
    dim_line(t, meta, layer, gl)
    big_text(layer, gl, t)
    sub_layer(t, layer)
    g = gl.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
    ga = np.asarray(g, dtype=np.float32) / 255
    out = np.asarray(base, dtype=np.float32)[..., :3] / 255
    out = 1 - (1 - out) * (1 - ga[..., :3] * ga[..., 3:4] * 0.9)
    base = Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8)).convert('RGBA')
    base.alpha_composite(layer)
    out = np.asarray(base, dtype=np.float32)[..., :3] / 255
    # transitions: flash at cuts
    for c in CUTS:
        d = abs(t - c)
        if d < 0.2:
            k = (1 - d / 0.2) ** 2
            out = out * (1 - 0.75 * k) + np.array([0.75, 0.95, 1.0]) * 0.75 * k
    if t < 0.25:
        out *= seg(t, 0, 0.25) * 0.6 + 0.4
    # fade to black at the end
    fb = seg(t, 58.15, 58.7)
    out *= (1 - fb)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

if __name__ == '__main__':
    if '--range' in sys.argv:
        a0, a1 = [int(x) for x in sys.argv[sys.argv.index('--range') + 1].split(',')]
        os.makedirs(os.path.join(D, 'fix'), exist_ok=True)
        for f in range(a0, a1):
            Image.fromarray(frame(f)).save(os.path.join(D, 'fix', f'c{f:05d}.png'))
        sys.exit()
    if '--test' in sys.argv:
        for f in [int(x) for x in sys.argv[sys.argv.index('--test') + 1].split(',')]:
            Image.fromarray(frame(f)).save(os.path.join(D, f'comp_{f:05d}.png'))
        sys.exit()
    out = os.path.join(D, 'main_video.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '8', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(NF):
        p.stdin.write(frame(f).tobytes())
        if f % 50 == 0: print('comp', f, flush=True)
    p.stdin.close(); p.wait()
    print('done')
