import numpy as np, json, os, sys, glob, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = os.path.dirname(os.path.abspath(__file__))
FPS = 24
NFR = 1459
WID, HEI = 1080, 1920
FONT = '/usr/share/fonts/opentype/montserrat/Montserrat-Black.otf'
FONT2 = '/usr/share/fonts/opentype/montserrat/Montserrat-ExtraBold.otf'
if not os.path.exists(FONT2): FONT2 = FONT
_fc = {}
def font(sz, f=FONT):
    k = (sz, f)
    if k not in _fc: _fc[k] = ImageFont.truetype(f, sz)
    return _fc[k]

# ------------------------------------------------------------ background
yy = np.linspace(0, 1, HEI)[:, None]
xx = np.linspace(-1, 1, WID)[None, :]
top = np.array([138, 158, 182], float); bot = np.array([206, 215, 226], float)
g = yy[..., None] * bot + (1 - yy[..., None]) * top
rad = np.clip(1 - ((xx * 0.9) ** 2 + ((yy - 0.55) * 1.4) ** 2), 0, 1)[..., None]
BG = np.clip(g + rad * 22, 0, 255).astype(np.float32)

# ------------------------------------------------------------ subtitles
words = json.load(open(os.path.join(W, 'words.json')))
fix = {'pinta,': 'tinta,', 'describir,': 'de escribir,'}
toks = [(a, b, fix.get(t, t).upper()) for a, b, t in words]
GTXT = """¿CÓMO ESCRIBE|UN BOLÍGRAFO|CON UNA SOLA BOLITA?|MIRA POR DENTRO.|POR DENTRO TIENE|UN TUBITO LARGO|LLENO DE TINTA,|ES EL DEPÓSITO.|ABAJO ESTÁ LA PUNTA,|Y EN LA PUNTA|UNA BOLITA DE METAL|DIMINUTA,|DE MENOS|DE UN MILÍMETRO.|LA BOLITA ESTÁ ENCAJADA|EN UN ASIENTO,|COMO UNA PELOTA|EN UN HUECO.|PUEDE GIRAR|PARA TODOS LADOS,|PERO NO|SE PUEDE SALIR.|LA TINTA ES ESPESA,|COMO UNA PASTA.|BAJA POR EL TUBO|Y MOJA LA BOLITA|POR ARRIBA.|CUANDO ESCRIBES,|LA BOLITA RUEDA|SOBRE EL PAPEL.|AL GIRAR,|SACA LA TINTA|DE ADENTRO|Y LA DEJA|EN EL PAPEL,|COMO UN RODILLO|DE PINTURA.|Y CUANDO DEJAS|DE ESCRIBIR,|LA MISMA BOLITA|TAPA LA PUNTA,|PARA QUE LA TINTA|NO SE SEQUE|NI SE DERRAME.|ARRIBA,|UN HUEQUITO|DEJA ENTRAR AIRE|MIENTRAS LA TINTA BAJA.|SI NO,|SE HARÍA UN VACÍO|Y LA TINTA|SE QUEDARÍA PEGADA.|¿Y POR QUÉ FALLA|SI ESCRIBES BOCA ARRIBA?|PORQUE LA TINTA BAJA|GRACIAS A LA GRAVEDAD.|BOCA ARRIBA,|LA TINTA SE ALEJA|DE LA BOLITA.|Y LA BOLITA|SE QUEDA SECA.|SÍGUENOS PARA VER|MÁS COSAS|POR DENTRO."""
groups = []
i = 0
for gt in GTXT.split('|'):
    target = gt.split(' ')
    grp = []
    got = []
    while i < len(toks) and len(got) < len(target):
        grp.append(toks[i]); got += toks[i][2].split(' '); i += 1
    assert got == target, (got, target)
    groups.append([(a, b, w) for a, b, w in grp])
assert i == len(toks)
SUBS = []
for k, grp in enumerate(groups):
    t0 = grp[0][0] - 0.05
    nxt = groups[k + 1][0][0] - 0.05 if k + 1 < len(groups) else 60.75
    t1 = min(nxt, grp[-1][1] + 0.6)
    SUBS.append((t0, t1, ' '.join(w[2] for w in grp).split(' ')))
KEYW = ('TINTA', 'BOLITA', 'GIRA', 'GIRAR', 'AIRE', 'GRAVEDAD')
def is_key(w):
    core = ''.join(ch for ch in w if ch.isalpha() or ch in 'ÁÉÍÓÚÑÜ')
    return core in KEYW

RED = (232, 30, 30)

def draw_words(img, cx, cy, wlist, size, fill=(15, 15, 18), halo=(255, 255, 255), stroke=None, keyred=True, scale=1.0, maxw=980):
    """draw a line (or two) of words centred at cx,cy"""
    sz = int(size * scale)
    if sz < 4: return
    f = font(sz)
    sw = stroke if stroke is not None else max(2, int(sz * 0.14))
    sp = f.getlength(' ')
    def lw(ws): return sum(f.getlength(w) for w in ws) + sp * (len(ws) - 1)
    lines = [wlist]
    if lw(wlist) > maxw * scale and len(wlist) > 1:
        best = None
        for c in range(1, len(wlist)):
            m = max(lw(wlist[:c]), lw(wlist[c:]))
            if best is None or m < best[0]: best = (m, c)
        lines = [wlist[:best[1]], wlist[best[1]:]]
    while max(lw(l) for l in lines) > maxw * scale * 1.02 and sz > 30:
        sz -= 4; f = font(sz); sp = f.getlength(' '); sw = max(2, int(sz * 0.14))
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 0.98)
    y0 = cy - lh * len(lines) / 2
    d = ImageDraw.Draw(img)
    for li, l in enumerate(lines):
        x = cx - lw(l) / 2
        y = y0 + li * lh
        for w in l:
            col = RED if (keyred and is_key(w)) else fill
            d.text((x, y), w, font=f, fill=col, stroke_width=sw, stroke_fill=halo)
            x += f.getlength(w) + sp

def pop_scale(t, t0, dur=0.18):
    u = (t - t0) / dur
    if u >= 1: return 1.0
    if u <= 0: return 0.0
    return 0.55 + 0.45 * u + 0.18 * math.sin(u * math.pi)

def draw_subs(img, t):
    for t0, t1, ws in SUBS:
        if t0 <= t < t1:
            s = pop_scale(t, t0)
            layer = Image.new('RGBA', (WID, 360), (0, 0, 0, 0))
            draw_words(layer, WID / 2, 180, ws, 92, scale=1.0)
            if s < 1:
                w2, h2 = int(WID * s), int(360 * s)
                if w2 < 2: return
                layer = layer.resize((w2, h2), Image.LANCZOS)
                img.alpha_composite(layer, (int((WID - w2) / 2), int(330 - h2 / 2)))
            else:
                img.alpha_composite(layer, (0, 330 - 180))

# ------------------------------------------------------------ labels
# (t0, t1, anchor, offset_px, [(text, red?, size)])
LABELS = [
    (7.45, 8.5, 'tube', (230, 120), [('DEPÓSITO', True, 84)]),
    (11.1, 14.35, 'ball', (170, 360), [('BOLITA', True, 86), ('menos de 1 mm', False, 58)]),
    (15.85, 21.45, 'lip', (-150, 420), [('ASIENTO', True, 86)]),
    (41.95, 47.9, 'hole', (300, 230), [('HUEQUITO', False, 76), ('DE AIRE', 'AIRE', 76)]),
    (52.05, 55.9, 'arrow', (-90, 400), [('GRAVEDAD', True, 86)]),
]
QMARKS = [(0.35, 3.0, 'tip', (230, -400)), (55.85, 56.9, 'tip', (170, -260))]

def label_block(lines, scale=1.0):
    imgs = []
    for txt, red, sz in lines:
        f = font(max(6, int(sz * scale)))
        sw = max(2, int(sz * scale * 0.13))
        if red == 'AIRE':
            parts = [('DE ', False), ('AIRE', True)]
        else:
            parts = [(txt, red)]
        wtot = sum(f.getlength(p) for p, _ in parts) + 2 * sw + 4
        asc, desc = f.getmetrics()
        im = Image.new('RGBA', (int(wtot) + 4, asc + desc + 2 * sw + 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = sw + 2
        for p, r in parts:
            d.text((x, sw + 2), p, font=f, fill=RED if r else (255, 255, 255), stroke_width=sw, stroke_fill=(0, 0, 0))
            x += f.getlength(p)
        imgs.append(im)
    wmax = max(i.width for i in imgs); htot = sum(i.height for i in imgs) - 8 * (len(imgs) - 1)
    out = Image.new('RGBA', (wmax, htot), (0, 0, 0, 0))
    y = 0
    for im in imgs:
        out.alpha_composite(im, ((wmax - im.width) // 2, y)); y += im.height - 8
    return out

def draw_labels(img, t, anch):
    d = ImageDraw.Draw(img)
    for t0, t1, key, off, lines in LABELS:
        if not (t0 <= t < t1 + 0.2) or key not in anch: continue
        ax, ay, az = anch[key]
        if az <= 0: continue
        px, py = ax * WID, ay * HEI
        fade = 1.0 if t < t1 else max(0, 1 - (t - t1) / 0.2)
        s = pop_scale(t, t0 + 0.12, 0.22) * fade
        lx = min(max(px + off[0], 200), WID - 200); ly = min(max(py + off[1], 560), HEI - 200)
        fw = label_block(lines, 1.0).width
        lx = min(max(lx, fw / 2 + 30), WID - fw / 2 - 30)
        # leader line grows first
        u = min(1, max(0, (t - t0) / 0.15)) * fade
        if u > 0:
            ex, ey = px + (lx - px) * u, py + (ly - py) * u
            d.line([(px, py), (ex, ey)], fill=(0, 0, 0, 255), width=9)
            d.line([(px, py), (ex, ey)], fill=(255, 255, 255, 255), width=4)
            r = 9 * u
            d.ellipse([px - r - 3, py - r - 3, px + r + 3, py + r + 3], fill=(0, 0, 0, 255))
            d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 225, 0, 255))
        if s > 0.02:
            blk = label_block(lines, s)
            full = label_block(lines, 1.0)
            lx2 = min(max(lx, full.width / 2 + 30), WID - full.width / 2 - 30)
            img.alpha_composite(blk, (int(lx2 - blk.width / 2), int(ly - blk.height / 2)))
    for t0, t1, key, off in QMARKS:
        if not (t0 <= t < t1) or key not in anch: continue
        ax, ay, az = anch[key]
        s = pop_scale(t, t0, 0.25) * (1 if t < t1 - 0.2 else max(0, (t1 - t) / 0.2))
        bob = 18 * math.sin((t - t0) * 5)
        cx = min(max(ax * WID + off[0], 140), WID - 140); cy = min(max(ay * HEI + off[1] + bob, 600), HEI - 200)
        sz = int(210 * s)
        if sz < 8: continue
        f = font(sz)
        q = Image.new('RGBA', (sz * 2, int(sz * 1.6)), (0, 0, 0, 0))
        ImageDraw.Draw(q).text((sz * 0.5, sz * 0.15), '?', font=f, fill=(255, 205, 0), stroke_width=max(3, sz // 14), stroke_fill=(0, 0, 0))
        q = q.rotate(-12 + 6 * math.sin(t * 3), resample=Image.BICUBIC)
        img.alpha_composite(q, (int(cx - q.width / 2), int(cy - q.height / 2)))

# ------------------------------------------------------------ edges
def edges(idimg):
    a = idimg.astype(np.int16)
    m = np.zeros(a.shape[:2], bool)
    dx = (np.abs(a[:, 1:] - a[:, :-1]).max(axis=2) > 10)
    dy = (np.abs(a[1:, :] - a[:-1, :]).max(axis=2) > 10)
    m[:, 1:] |= dx; m[:, :-1] |= dx
    m[1:, :] |= dy; m[:-1, :] |= dy
    f = m.astype(np.float32)
    # thicken slightly + soften (box blur 3x3)
    p = np.pad(f, 1, mode='edge')
    b = sum(p[1 + j:1 + j + f.shape[0], 1 + i:1 + i + f.shape[1]] for j in (-1, 0, 1) for i in (-1, 0, 1)) / 9.0
    return np.clip(np.maximum(f * 0.85, b * 1.6), 0, 1)

def compose(fr, anch):
    t = fr / FPS
    main = np.asarray(Image.open(os.path.join(W, 'main', '%05d.png' % fr)).convert('RGBA'), dtype=np.float32)
    a = main[..., 3:4] / 255.0
    rgb = main[..., :3] * a + BG * (1 - a)
    idp = os.path.join(W, 'id', '%05d.png' % fr)
    if os.path.exists(idp):
        e = edges(np.asarray(Image.open(idp).convert('RGB')))[..., None]
        rgb = rgb * (1 - e * 0.92) + np.array([18, 20, 28], np.float32) * (e * 0.92)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert('RGBA')
    draw_labels(img, t, anch)
    draw_subs(img, t)
    out = np.asarray(img.convert('RGB'), dtype=np.float32)
    fade0, fade1 = 60.05, 60.70
    if t > fade0:
        out *= max(0.0, 1 - (t - fade0) / (fade1 - fade0))
    return out.astype(np.uint8)

def load_anchors():
    A = {}
    for p in glob.glob(os.path.join(W, 'anchors_*.json')):
        for k, v in json.load(open(p)).items(): A[int(k)] = v
    return A

if __name__ == '__main__':
    mode = sys.argv[1]
    A = load_anchors()
    if mode == 'test':
        frs = [int(x) for x in sys.argv[2].split(',')]
        for fr in frs:
            Image.fromarray(compose(fr, A.get(fr, {}))).save(os.path.join(W, 'c_%05d.png' % fr))
    else:
        out = sys.argv[2]
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (WID, HEI), '-r', str(FPS), '-i', '-',
               '-c:v', 'libx264', '-preset', 'slow', '-crf', '10', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-tune', 'animation', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for fr in range(NFR):
            p.stdin.write(compose(fr, A.get(fr, {})).tobytes())
            if fr % 100 == 0: print('comp', fr, flush=True)
        p.stdin.close(); p.wait()
