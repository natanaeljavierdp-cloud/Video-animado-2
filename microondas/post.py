# -*- coding: utf-8 -*-
"""Composicion 2D: fondo degradado + sombra + render 3D + contornos + etiquetas + subtitulos.

Uso: python3 post.py RENDERDIR anchors.json words.json OUT.mkv [f0 f1]
     (si OUT termina en / se escriben PNG sueltos, para revisar)
"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
NF = 1511
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
RED = (255, 43, 43)
KEYW = {'MAGNETRÓN', 'ONDAS', 'AGUA', 'CALOR', 'REJILLA', 'SEGURO', 'MICROONDAS'}
FIX = {'rosarse,': 'rozarse,'}

rdir, anc_path, words_path, out = sys.argv[1:5]
f0 = int(sys.argv[5]) if len(sys.argv) > 5 else 0
f1 = int(sys.argv[6]) if len(sys.argv) > 6 else NF - 1
ANC = json.load(open(anc_path))
WORDS = json.load(open(words_path))

_fonts = {}


def font(sz):
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]


def ease_back(x):
    x = min(max(x, 0.0), 1.0)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ fondo
yy = np.linspace(0, 1, H)[:, None]
xx = np.linspace(-1, 1, W)[None, :]
top = np.array([212, 223, 234], float)
bot = np.array([140, 160, 182], float)
g = top[None, None, :] * (1 - yy[..., None]) + bot[None, None, :] * yy[..., None]
vig = 1 - 0.06 * (xx ** 2)[..., None]
BG = Image.fromarray(np.clip(g * vig, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


# ------------------------------------------------------------------ subtitulos
def build_chunks():
    ws = []
    for w, a, b in WORDS:
        w = FIX.get(w, w)
        ws.append([w, a, b])
    chunks = []
    cur = []
    for i, (w, a, b) in enumerate(ws):
        if cur:
            gap = a - cur[-1][2]
            dur = b - cur[0][1]
            if len(cur) >= 4 or gap > 0.32 or dur > 1.5 or (len(cur) >= 3 and len(w) > 9):
                chunks.append(cur)
                cur = []
        cur.append([w, a, b])
        if w[-1] in ',.?!' and len(cur) >= 1:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    # fusionar trozos de una sola palabra corta con el siguiente si estan pegados
    out_ = []
    for c in chunks:
        if out_ and len(out_[-1]) == 1 and len(out_[-1][0][0]) <= 3 and len(c) < 4 and c[0][1] - out_[-1][-1][2] < 0.3 \
                and out_[-1][0][0][-1] not in ',.?!':
            out_[-1].extend(c)
        else:
            out_.append(c)
    res = []
    for i, c in enumerate(out_):
        st = c[0][1] - 0.04
        en = c[-1][2] + 0.35
        if i + 1 < len(out_):
            en = min(max(en, c[-1][2] + 0.1), out_[i + 1][0][1] - 0.04) if out_[i + 1][0][1] - c[-1][2] < 0.6 else en
        res.append((st, en, [w for w, _, _ in c]))
    return res


CHUNKS = build_chunks()
_subcache = {}


def word_key(w):
    return w.upper().strip('¿?¡!.,')


def sub_image(words):
    k = tuple(words)
    if k in _subcache:
        return _subcache[k]
    sz = 96
    while True:
        f = font(sz)
        sp = f.getlength(' ')
        toks = [w.upper() for w in words]
        widths = [f.getlength(t) for t in toks]
        tw = sum(widths) + sp * (len(toks) - 1)
        if tw <= 960 or sz <= 60:
            break
        sz -= 4
    stroke = max(10, sz // 7)
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (int(tw) + 2 * stroke + 20, asc + desc + 2 * stroke + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = stroke + 10
    for t, wd, w in zip(toks, widths, words):
        col = RED if word_key(w) in KEYW else (0, 0, 0)
        d.text((x, stroke + 10), t, font=f, fill=col, stroke_width=stroke, stroke_fill=(255, 255, 255))
        x += wd + sp
    # sombra suave para separar del fondo
    a = im.split()[3].filter(ImageFilter.GaussianBlur(6))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: int(v * 0.35)))
    base = Image.new('RGBA', im.size, (0, 0, 0, 0))
    base.alpha_composite(sh, (0, 4))
    base.alpha_composite(im)
    _subcache[k] = base
    return base


def draw_sub(frame, t):
    for st, en, words in CHUNKS:
        if st <= t < en:
            im = sub_image(words)
            p = (t - st) / 0.16
            s = 0.55 + 0.45 * ease_back(p)
            a = min(1.0, (t - st) / 0.06, (en - t) / 0.06)
            if s != 1.0:
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            if a < 1:
                im = im.copy()
                im.putalpha(im.split()[3].point(lambda v: int(v * a)))
            frame.alpha_composite(im, (int(W / 2 - im.width / 2), int(330 - im.height / 2)))
            return


# ------------------------------------------------------------------ etiquetas
# (texto blanco, palabra clave roja, inicio, fin, ancla, desplazamiento px)
LABELS = [
    ('el corazón', 'MAGNETRÓN', 6.72, 13.35, 'mag', (-250, -330)),
    ('el canal', 'GUÍA DE ONDAS', 15.48, 18.75, 'guide', (-170, -300)),
    ('rebotan en las', 'PAREDES DE METAL', 19.0, 23.95, 'walls', (230, -330)),
    ('moléculas de', 'AGUA', 26.42, 33.15, 'agua', (250, 330)),
    ('el roce produce', 'CALOR', 36.86, 37.42, 'calor', (230, 330)),
    ('el roce produce', 'CALOR', 37.48, 39.2, 'soup', (0, 0)),
    ('reparte el calor', 'PLATO GIRATORIO', 39.58, 45.95, 'plate', (60, 300)),
    ('de metal con huequitos', 'REJILLA', 47.6, 49.35, 'rejilla', (180, 380)),
    ('la luz', 'SÍ PASA', 49.86, 51.75, 'eye', (40, 340)),
    ('la microonda es', 'GRANDE', 53.5, 56.0, 'wavebig', (-200, 330)),
    ('el huequito es', 'PEQUEÑO', 54.18, 56.0, 'hole', (60, -300)),
    ('apaga el magnetrón', 'SEGURO', 57.46, 59.85, 'seguro', (260, 260)),
]
_labcache = {}


def label_image(t1, t2):
    k = (t1, t2)
    if k in _labcache:
        return _labcache[k]
    f1_, f2_ = font(46), font(76)
    w1, w2 = f1_.getlength(t1.upper()), f2_.getlength(t2)
    while max(w1, w2) > 860:
        f2_ = font(f2_.size - 4)
        w2 = f2_.getlength(t2)
    wd = int(max(w1, w2)) + 40
    hh = 46 + 76 + 50
    im = Image.new('RGBA', (wd, hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((wd / 2, 8), t1.upper(), font=f1_, fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0), anchor='mt')
    d.text((wd / 2, 58), t2, font=f2_, fill=RED, stroke_width=9, stroke_fill=(0, 0, 0), anchor='mt')
    _labcache[k] = im
    return im


def draw_line(d, p, q, prog):
    q2 = (p[0] + (q[0] - p[0]) * prog, p[1] + (q[1] - p[1]) * prog)
    d.line([p, q2], fill=(0, 0, 0, 255), width=7)
    d.line([p, q2], fill=(255, 255, 255, 255), width=3)
    r = 9
    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=3)


def label_pos(name, f, off):
    a = ANC[f][name]
    return a[0], a[1], a[0] + off[0], a[1] + off[1]


def draw_labels(frame, f, t):
    over = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    any_ = False
    for t1, t2, st, en, anc, off in LABELS:
        if not (st <= t < en):
            continue
        any_ = True
        im = label_image(t1, t2)
        p_in = (t - st) / 0.28
        a = min(1.0, (en - t) / 0.18)
        if anc == 'soup':
            # al volver a la sopa: etiqueta fija sin linea
            cx, cy = W / 2, 1450
            ax = None
        else:
            ax, ay, cx, cy = label_pos(anc, f, off)
        cx = min(max(cx, im.width / 2 + 30), W - im.width / 2 - 30)
        cy = min(max(cy, 560 + im.height / 2), 1560 - im.height / 2)
        if ax is not None:
            # la linea llega al borde de la etiqueta
            ty = cy - im.height / 2 + 6 if ay < cy else cy + im.height / 2 - 10
            draw_line(d, (ax, ay), (cx, ty), smooth(p_in * 1.6))
        s = 0.3 + 0.7 * ease_back(p_in)
        li = im
        if s != 1:
            li = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        over.alpha_composite(li, (int(cx - li.width / 2), int(cy - li.height / 2)))
        if a < 1:
            pass
    # icono OFF
    if 58.34 <= t < 59.9:
        p = (t - 58.34) / 0.25
        ax, ay, _ = ANC[f]['magoff']
        s = 0.3 + 0.7 * ease_back(p)
        bw, bh = int(190 * s), int(96 * s)
        cx, cy = ax + 40, ay - 200
        cy = max(cy, 600)
        d.line([(ax, ay), (cx, cy)], fill=(0, 0, 0, 255), width=7)
        d.line([(ax, ay), (cx, cy)], fill=(255, 255, 255, 255), width=3)
        d.rounded_rectangle([cx - bw / 2 - 6, cy - bh / 2 - 6, cx + bw / 2 + 6, cy + bh / 2 + 6], radius=bh // 2 + 6,
                            fill=(0, 0, 0, 255))
        d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=bh // 2, fill=(235, 40, 40, 255))
        if s > 0.6:
            d.text((cx, cy + 2), 'OFF', font=font(int(64 * s)), fill=(255, 255, 255), anchor='mm', stroke_width=4,
                   stroke_fill=(0, 0, 0))
        any_ = True
    if any_:
        if 'a' in locals():
            pass
        frame.alpha_composite(over)


# ------------------------------------------------------------------ contornos
def contour_alpha(idimg):
    a = np.asarray(idimg)
    rgb = a[..., :3].astype(np.int32)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    key[a[..., 3] < 128] = -1
    e = np.zeros(key.shape, bool)
    dx = key[:, 1:] != key[:, :-1]
    dy = key[1:, :] != key[:-1, :]
    e[:, 1:] |= dx
    e[:, :-1] |= dx
    e[1:, :] |= dy
    e[:-1, :] |= dy
    m = Image.fromarray((e * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.7))
    return m.point(lambda v: min(255, int(v * 1.6)))


# ------------------------------------------------------------------ sombra
def draw_shadow(frame, f):
    fr = ANC[f]
    if fr['cam'] != 'CamA':
        return
    poly = fr['shadow']
    if any(p[2] <= 0.05 for p in poly):
        return
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    if max(xs) - min(xs) > 4 * W or max(ys) - min(ys) > 4 * H:
        return
    sc = 4
    lay = Image.new('L', (W // sc, H // sc), 0)
    d = ImageDraw.Draw(lay)
    cx, cy = sum(xs) / 4, sum(ys) / 4
    pts = [((x - cx) * 1.06 + cx + 0, (y - cy) * 1.06 + cy + 10) for x, y in zip(xs, ys)]
    d.polygon([(x / sc, y / sc) for x, y in pts], fill=95)
    span = max(max(xs) - min(xs), 1) / sc
    lay = lay.filter(ImageFilter.GaussianBlur(max(3, span * 0.06)))
    lay = lay.resize((W, H), Image.BILINEAR)
    black = Image.new('RGBA', (W, H), (20, 30, 45, 0))
    black.putalpha(lay)
    frame.alpha_composite(black)


# ------------------------------------------------------------------ principal
def flash_amount(f):
    a = 0.0
    for sw in (round(26.40 * FPS), round(37.45 * FPS)):
        d = abs(f - sw + 0.5)
        a = max(a, max(0.0, 0.7 - d * 0.14))
    return a


def compose(f):
    t = f / FPS
    frame = BG.copy()
    draw_shadow(frame, f)
    col = Image.open(os.path.join(rdir, 'color', '%04d.png' % f)).convert('RGBA')
    frame.alpha_composite(col)
    idp = os.path.join(rdir, 'id', '%04d.png' % f)
    if os.path.exists(idp):
        ca = contour_alpha(Image.open(idp).convert('RGBA'))
        ink = Image.new('RGBA', (W, H), (12, 12, 16, 0))
        ink.putalpha(ca)
        frame.alpha_composite(ink)
    fa = flash_amount(f)
    if fa > 0:
        frame = Image.blend(frame, Image.new('RGBA', (W, H), (255, 250, 235, 255)), fa)
    draw_labels(frame, f, t)
    draw_sub(frame, t)
    if t > 62.25:
        k = smooth((t - 62.25) / 0.66)
        frame = Image.blend(frame, Image.new('RGBA', (W, H), (0, 0, 0, 255)), k)
    return frame.convert('RGB')


if __name__ == '__main__':
    if out.endswith('/'):
        os.makedirs(out, exist_ok=True)
        for f in range(f0, f1 + 1):
            compose(f).save(os.path.join(out, '%04d.png' % f))
    else:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast',
                              '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
        for f in range(f0, f1 + 1):
            p.stdin.write(compose(f).tobytes())
            if f % 50 == 0:
                print('post', f, flush=True)
        p.stdin.close()
        p.wait()
