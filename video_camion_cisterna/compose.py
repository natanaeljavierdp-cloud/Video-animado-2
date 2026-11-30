# -*- coding: utf-8 -*-
"""Compone los fotogramas renderizados: fondo degradado, sombra simple,
etiquetas flotantes con linea, subtitulos y fundidos. Salida: MP4 sin audio.
Uso: python compose.py FRAMES_DIR words.json salida.mp4 [f0 f1]"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
T_END = 67.474
NF = math.ceil(T_END * FPS)
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
RED = (232, 38, 28)

SC_T = [0.0, 7.85, 15.62, 24.15, 30.9, 36.78, 40.2, 50.5, 57.3, 64.7]
XF = 0.25

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, s=1.7):
    x = clamp(x); c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2

def scenes_for(t):
    out = []
    for i, t0 in enumerate(SC_T):
        t1 = SC_T[i + 1] if i + 1 < len(SC_T) else 999
        if t0 - (XF if i > 0 else 0) <= t < t1 + XF:
            out.append(i)
    return out

# ---------------------------------------------------------------- fondo
def gradient():
    top = np.array([228, 236, 244], float); bot = np.array([160, 178, 197], float)
    y = np.linspace(0, 1, H)[:, None, None]
    g = top * (1 - y) + bot * y
    xx = np.linspace(-1, 1, W)[None, :, None]; yy = np.linspace(-1, 1, H)[:, None, None]
    v = 1 - 0.10 * np.clip(xx ** 2 * 0.8 + (yy * 0.9) ** 2 - 0.2, 0, 1)
    g = g * v
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
BG = gradient()

def shadow_layer(pts):
    s = 4
    im = Image.new('L', (W // s, H // s), 0)
    d = ImageDraw.Draw(im)
    poly = [(p[0] / s, p[1] / s) for p in pts]
    # elipse que envuelve el poligono proyectado
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    cx, cy = sum(xs) / 4, sum(ys) / 4
    d.polygon(poly, fill=150)
    im = im.filter(ImageFilter.GaussianBlur(9))
    im = im.resize((W, H), Image.BILINEAR)
    col = Image.new('RGBA', (W, H), (40, 52, 72, 0))
    col.putalpha(im)
    return col

# ---------------------------------------------------------------- texto
_fc = {}
def font(sz):
    if sz not in _fc: _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

def draw_rich(d, x, y, words, sz, fill, stroke_fill, stroke, red_set, red=RED):
    f = font(sz); sp = f.getlength(' ')
    for w in words:
        c = red if w.strip('¿?¡!.,').lower() in red_set else fill
        d.text((x, y), w, font=f, fill=c, stroke_width=stroke, stroke_fill=stroke_fill)
        x += f.getlength(w) + sp

def rich_width(words, sz):
    f = font(sz)
    return sum(f.getlength(w) for w in words) + f.getlength(' ') * (len(words) - 1)

# ---------------------------------------------------------------- etiquetas
LABELS = {
    1: [('gauge', 'Casi presión normal', {'normal'}, 10.46, 99, (540, 640))],
    2: [('oval', 'Forma ovalada', {'ovalada'}, 16.0, 99, (540, 600)),
        ('alu', 'Aluminio', {'aluminio'}, 21.9, 99, (300, 1560))],
    3: [('bulk', 'Compartimentos', {'compartimentos'}, 25.7, 99, (540, 620)),
        ('gas', 'Gasolina', {'gasolina'}, 27.4, 99, (800, 1560)),
        ('die', 'Diésel', {'diésel'}, 28.1, 99, (260, 1460))],
    4: [('baf', 'Rompeolas', {'rompeolas'}, 31.84, 99, (540, 620))],
    5: [('test', 'Sin rompeolas', {'sin'}, 36.86, 99, (540, 620))],
    6: [('valve', 'Válvula de respiro', {'respiro'}, 42.36, 99, (540, 1580))],
    7: [('ring', 'Protección', {'protección'}, 51.74, 53.45, (540, 620)),
        ('bv', 'Cierre de emergencia', {'emergencia'}, 54.98, 99, (540, 1560))],
    8: [('cable', 'Cable a tierra', {'tierra'}, 60.4, 99, (540, 1620))],
}

def draw_label(img, anchor, text, reds, t, t_in, t_out, pos):
    if t < t_in or t > t_out + 0.25: return
    a_out = 1 - clamp((t - t_out) / 0.25)
    ax, ay, az = anchor
    if az <= 0: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    words = text.split(' '); sz = 66
    tw = rich_width(words, sz); th = sz
    lx, ly = pos
    box = (lx - tw / 2 - 14, ly - th / 2 - 10, lx + tw / 2 + 14, ly + th / 2 + 18)
    # punto de conexion: borde de la caja mas cercano al ancla
    cx = clamp(ax, box[0] + 30, box[2] - 30)
    cy = box[3] if ay > box[3] else (box[1] if ay < box[1] else ly)
    u = sm((t - t_in) / 0.3)
    ex, ey = cx + (ax - cx) * 1.0, cy + (ay - cy) * 1.0
    sx, sy = ax + (cx - ax) * u, ay + (cy - ay) * u
    onscreen = -50 < ax < W + 50 and -50 < ay < H + 50
    if onscreen:
        d.line([(ax, ay), (sx, sy)], fill=(0, 0, 0, 255), width=10)
        d.line([(ax, ay), (sx, sy)], fill=(255, 255, 255, 255), width=5)
        r = 11
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=4)
    # texto con pop
    k = back((t - t_in - 0.12) / 0.3)
    if k > 0.01:
        tl = Image.new('RGBA', (int(tw + 60), int(th + 60)), (0, 0, 0, 0))
        draw_rich(ImageDraw.Draw(tl), 30, 18, words, sz, (255, 255, 255), (0, 0, 0), 9, reds)
        nw, nh = max(1, int(tl.width * k)), max(1, int(tl.height * k))
        tl = tl.resize((nw, nh), Image.BICUBIC)
        lay.alpha_composite(tl, (int(lx - nw / 2), int(ly - nh / 2)))
    if a_out < 1:
        al = lay.getchannel('A').point(lambda v: int(v * a_out)); lay.putalpha(al)
    img.alpha_composite(lay)

# ---------------------------------------------------------------- subtitulos
KEY = {'gasolina', 'explota', 'dentro', 'presión', 'normal', 'líquido', 'vapores', 'ovalada', 'bajita',
       'peso', 'suelo', 'estable', 'aluminio', 'compartimentos', 'diésel', 'rompeolas', 'huecos', 'frenan',
       'ola', 'empujar', 'válvula', 'respiro', 'aire', 'vuelca', 'sola', 'protegidas', 'emergencia', 'golpe',
       'cable', 'tierra', 'estática', 'chispa', 'síguenos', 'derrama', 'alta', 'liviano', 'resistente', 'mezclarlos',
       'cerca', 'curioso', 'secreto', 'tapas', 'chofer'}
FUNC = {'de', 'la', 'el', 'y', 'a', 'en', 'un', 'una', 'los', 'las', 'del', 'que', 'se', 'lo', 'con', 'para',
        'por', 'no', 'sus', 'su', 'si', 'ni', 'va', 'sin', 'más'}

def chunks(words):
    out = []; cur = []
    for i, w in enumerate(words):
        cur.append(w)
        txt = w['w']
        end_p = txt[-1] in ',.?!'
        last = cur[-1]['w'].strip(',.?!¿¡').lower()
        n = len(cur)
        if end_p or (n >= 3 and last not in FUNC):
            out.append(cur); cur = []
        elif n >= 4:
            j = max([k for k in range(n - 1) if cur[k]['w'].strip(',.?!¿¡').lower() not in FUNC] or [n - 1])
            out.append(cur[:j + 1]); cur = cur[j + 1:]
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        s = c[0]['s']; e = c[-1]['e'] + 0.25
        if i + 1 < len(out):
            nx = out[i + 1][0]['s']
            e = nx if nx - c[-1]['e'] < 0.7 else min(e, nx)
        txt = [w['w'].replace(',', '').replace('.', '') for w in c]
        res.append((s, e, txt))
    return res

def draw_sub(img, t, subs):
    for s, e, txt in subs:
        if s - 0.03 <= t < e:
            k = back((t - s + 0.03) / 0.16, 2.2)
            a = clamp((t - s + 0.03) / 0.08)
            sz = 100
            tw = rich_width(txt, sz)
            if tw > 960: sz = int(sz * 960 / tw); tw = rich_width(txt, sz)
            tl = Image.new('RGBA', (int(tw + 80), sz + 80), (0, 0, 0, 0))
            ks = [w.strip('¿?¡!.,').lower() for w in txt if w.strip('¿?¡!.,').lower() in KEY]
            draw_rich(ImageDraw.Draw(tl), 40, 22, txt, sz, (12, 12, 12), (255, 255, 255), 14, set(ks[-1:]))
            # halo suave extra
            halo = tl.getchannel('A').filter(ImageFilter.GaussianBlur(6))
            hl = Image.new('RGBA', tl.size, (255, 255, 255, 0)); hl.putalpha(halo.point(lambda v: min(255, int(v * 0.8))))
            hl.alpha_composite(tl); tl = hl
            nw, nh = max(1, int(tl.width * k)), max(1, int(tl.height * k))
            tl = tl.resize((nw, nh), Image.BICUBIC)
            if a < 1: tl.putalpha(tl.getchannel('A').point(lambda v: int(v * a)))
            img.alpha_composite(tl, (int(540 - nw / 2), int(300 - nh / 2)))
            break

# ---------------------------------------------------------------- principal
def compose_frame(fdir, f, subs):
    t = f / FPS
    meta = json.load(open(os.path.join(fdir, f'{f:05d}.json')))
    layers = []
    for i in scenes_for(t):
        im = BG.copy()
        m = meta.get(str(i), {})
        if '_shadow' in m:
            im.alpha_composite(shadow_layer(m['_shadow']))
        r = Image.open(os.path.join(fdir, f'{i}_{f:05d}.png')).convert('RGBA')
        im.alpha_composite(r)
        for (key, text, reds, t0, t1, pos) in LABELS.get(i, []):
            if key in m:
                t_out = min(t1, (SC_T[i + 1] if i + 1 < len(SC_T) else 99) - 0.05)
                draw_label(im, m[key], text, reds, t, t0, t_out, pos)
        layers.append((i, im))
    if len(layers) == 1:
        out = layers[0][1]
    else:
        (i0, a), (i1, b) = layers[0], layers[1]
        tb = SC_T[i1]
        u = sm((t - (tb - XF)) / (2 * XF))
        out = Image.blend(a, b, u)
    draw_sub(out, t, subs)
    fade = clamp((t - (T_END - 0.65)) / 0.6)
    out = out.convert('RGB')
    if fade > 0:
        out = Image.blend(out, Image.new('RGB', (W, H), (0, 0, 0)), fade)
    return out

if __name__ == '__main__':
    fdir, wj, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    f0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    f1 = int(sys.argv[5]) if len(sys.argv) > 5 else NF
    subs = chunks(json.load(open(wj)))
    if outp.endswith('.png'):
        compose_frame(fdir, f0, subs).save(outp); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
                          '-pix_fmt', 'yuv420p', outp], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(compose_frame(fdir, f, subs).tobytes())
        if f % 100 == 0: print('comp', f, flush=True)
    p.stdin.close(); p.wait()
