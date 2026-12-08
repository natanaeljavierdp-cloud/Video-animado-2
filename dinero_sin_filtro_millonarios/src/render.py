# -*- coding: utf-8 -*-
"""Dinero Sin Filtro — "Cómo viven los millonarios sin vender nada".
Render 2D (Pillow + numpy) a 1080x1920, 30 fps. Uso: python3 render.py <frame_ini> <frame_fin> <salida.mp4>
"""
import json, math, os, sys, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = 50.285714
NFR = math.ceil(DUR * FPS)

BLACK = (10, 10, 10); GREEN = (31, 163, 91); RED = (217, 59, 48)
BONE = (247, 245, 240); GRAY = (138, 138, 138); END_BONE = (245, 244, 237)
LGRAY = (215, 220, 217)

FD = '/usr/share/fonts/opentype/inter/'
FM = '/usr/share/fonts/truetype/jetbrains-mono/'

@lru_cache(None)
def F(name, size):
    p = FM + name if name.startswith('JetBrains') else FD + name
    return ImageFont.truetype(p, int(size))

WORDS = json.load(open(os.path.join(ROOT, 'src', 'words.json')))
def ws(i): return WORDS[i]['s']
def we(i): return WORDS[i]['e']

# ---------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def prog(t, a, d): return clamp((t - a) / d) if d > 0 else float(t >= a)
def lerp(a, b, k): return a + (b - a) * k
def lerpc(c1, c2, k): return tuple(int(lerp(c1[i], c2[i], k)) for i in range(3))

def set_alpha(im, a):
    if a >= 0.999: return im
    im = im.copy()
    al = im.getchannel('A').point(lambda v, a=a: int(v * a))
    im.putalpha(al); return im

def paste(cv, sp, cx, cy, a=1.0):
    """Pega sp centrado en (cx,cy) con opacidad a, recortando a los bordes."""
    if a <= 0.003 or sp is None: return
    sp = set_alpha(sp, a)
    x0 = int(round(cx - sp.width / 2)); y0 = int(round(cy - sp.height / 2))
    paste_xy(cv, sp, x0, y0)

def paste_xy(cv, sp, x0, y0):
    sx0 = max(0, -x0); sy0 = max(0, -y0)
    dx0 = max(0, x0); dy0 = max(0, y0)
    w = min(sp.width - sx0, cv.width - dx0); h = min(sp.height - sy0, cv.height - dy0)
    if w <= 0 or h <= 0: return
    cv.alpha_composite(sp, (dx0, dy0), (sx0, sy0, sx0 + w, sy0 + h))

def blur_small(im, r, f=4):
    w, h = im.size
    s = im.resize((max(1, w // f), max(1, h // f)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(.5, r / f)))
    return s.resize((w, h), Image.BILINEAR)

def find_coeffs(pa, pb):
    A = []
    for p1, p2 in zip(pa, pb):
        A.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        A.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(A, float); B = np.array(pb, float).reshape(8)
    return np.linalg.solve(A, B).tolist()

def tilt(img, ry, rx, f=1700.0):
    """Inclina un sprite en 3D (grados). Devuelve el sprite proyectado (centro conservado)."""
    if abs(ry) < .05 and abs(rx) < .05: return img
    w, h = img.size
    ry = math.radians(ry); rx = math.radians(rx)
    pts = []
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x1 = x * math.cos(ry); z1 = x * math.sin(ry)
        y1 = y * math.cos(rx) - z1 * math.sin(rx); z2 = y * math.sin(rx) + z1 * math.cos(rx)
        s = f / (f + z2); pts.append((x1 * s, y1 * s))
    ext = max(max(abs(p[0]) for p in pts), max(abs(p[1]) for p in pts) * 0)
    mx = max(abs(p[0]) for p in pts); my = max(abs(p[1]) for p in pts)
    ow, oh = int(2 * mx) + 4, int(2 * my) + 4
    out = [(p[0] + ow / 2, p[1] + oh / 2) for p in pts]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    c = find_coeffs(out, src)
    return img.transform((ow, oh), Image.PERSPECTIVE, c, Image.BICUBIC)

def rrect(d, box, r, **kw): d.rounded_rectangle(box, r, **kw)

# ---------------------------------------------------------------- texto
@lru_cache(None)
def text_sprite(txt, font_name, size, mode, stroke=0, track=0):
    """mode: ('solid', rgb) | ('grad', rgb_bottom). Altura fija por fuente para degradados coherentes."""
    font = F(font_name, size)
    asc, desc = font.getmetrics()
    pad = 24 + stroke
    w = int(font.getlength(txt) + track * max(0, len(txt) - 1)) + 2 * pad
    h = asc + desc + 2 * pad
    mask = Image.new('L', (w, h), 0); md = ImageDraw.Draw(mask)
    def draw_txt(dr, fill, sw=0):
        if track:
            x = pad
            for ch in txt:
                dr.text((x, pad), ch, font=font, fill=fill, stroke_width=sw, stroke_fill=fill)
                x += font.getlength(ch) + track
        else:
            dr.text((pad, pad), txt, font=font, fill=fill, stroke_width=sw, stroke_fill=fill)
    draw_txt(md, 255)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if stroke:
        sm = Image.new('L', (w, h), 0); draw_txt(ImageDraw.Draw(sm), 255, stroke)
        dark = Image.new('RGBA', (w, h), (10, 10, 10, 255)); dark.putalpha(sm)
        out.alpha_composite(dark)
    if mode[0] == 'solid':
        col = Image.new('RGBA', (w, h), tuple(mode[1]) + (255,))
    else:
        top = np.array(BONE, np.float32); bot = np.array(mode[1], np.float32)
        y0 = pad + asc * 0.18; y1 = pad + asc * 1.02
        k = np.clip((np.arange(h) - y0) / (y1 - y0), 0, 1)
        k = k * k * (3 - 2 * k)
        g = top[None, :] * (1 - k[:, None]) + bot[None, :] * k[:, None]
        g = np.repeat(g[:, None, :], w, 1).astype(np.uint8)
        col = Image.fromarray(g, 'RGB').convert('RGBA')
    col.putalpha(mask)
    out.alpha_composite(col)
    return out, pad, asc

def draw_text(d, xy, txt, font, fill, anchor='la', track=0):
    if not track:
        d.text(xy, txt, font=font, fill=fill, anchor=anchor); return
    wtot = sum(font.getlength(c) for c in txt) + track * (len(txt) - 1)
    x, y = xy
    if anchor[0] == 'm': x -= wtot / 2
    elif anchor[0] == 'r': x -= wtot
    for c in txt:
        d.text((x, y), c, font=font, fill=fill, anchor='l' + anchor[1]); x += font.getlength(c) + track

def tsize(txt, font, track=0):
    return sum(font.getlength(c) for c in txt) + track * (len(txt) - 1) if track else font.getlength(txt)

# ---------------------------------------------------------------- subtítulos (palabra por palabra)
# Cada bloque: (indices línea 1, indices línea 2, modo línea 2, textos opcionales)
# mode: 'g' degradado verde, 'r' degradado rojo, 'G' verde sólido, 'stack' tres líneas gigantes
def R(a, b): return list(range(a, b + 1))
CHUNKS = [
    dict(l1=R(0, 2), l2=[3]),
    dict(l1=R(4, 5), l2=[6]),
    dict(l1=R(7, 9), l2=R(10, 11)),
    dict(l1=R(12, 13), l2=R(14, 17), upper=True, impact=True),
    dict(l1=R(18, 20), l2=R(21, 23)),
    dict(l1=R(24, 26), l2=[27]),
    dict(l1=R(28, 29), l2=[30]),
    dict(l1=R(31, 33), l2=[34]),
    dict(l1=R(35, 36), l2=[37]),
    dict(l1=R(38, 40), l2=R(41, 42), mode='r'),
    dict(l1=R(43, 44), l2=[45], mode='r'),
    dict(l1=[46], l2=R(47, 48)),
    dict(l1=[49], l2=[50]),
    dict(l1=R(51, 53), l2=R(54, 55)),
    dict(l1=R(56, 60), l2=[61]),
    dict(l1=R(62, 63), l2=[64]),
    dict(l1=R(65, 69), l2=R(70, 71)),
    dict(l1=R(72, 75), l2=[76], mode='r'),
    dict(l1=R(77, 78), l2=[79], mode='r'),
    dict(l1=R(80, 81), l2=R(82, 83)),
    dict(l1=[84], l2=[85]),
    dict(l1=R(86, 89), l2=R(90, 91)),
    dict(l1=R(92, 93), l2=[94]),
    dict(l1=R(95, 98), l2=R(99, 100)),
    dict(l1=R(101, 103), l2=R(104, 105)),
    dict(stack=[[106], R(107, 108), R(109, 110)]),
    dict(l1=[], l2=R(111, 112), mode='G', upper=True),
    dict(l1=R(113, 116), l2=R(117, 118)),
    dict(l1=[119], l2=[120]),
    dict(l1=R(121, 122), l2=R(123, 125)),
    dict(l1=R(126, 129), l2=R(130, 131)),
    dict(l1=[132], l2=R(133, 135)),
]
DISPLAY = {131: 'entiendes...'}

def wtext(i, upper=False):
    s = DISPLAY.get(i, WORDS[i]['w'])
    return s.upper() if upper else s

# ---------------------------------------------------------------- escenas
SCENES = [
    dict(id=1, name='GANCHO', t0=0.0, kind='dark', word='SUELDO', TY=1130,
         tr=['SUELDO: BAJO', 'GASTO: ALTO', 'PREGUNTA ABIERTA'], bl=['ARCHIVO 01', 'OFICINA / NOCHE', 'MODO: ANÁLISIS']),
    dict(id=2, name='DE QUÉ VIVEN', t0=7.70, kind='dark', word='ACTIVOS', TY=1040,
         tr=['ACCIONES', 'EMPRESAS', 'PROPIEDADES'], bl=['ARCHIVO 02', 'INGRESO ≠ SALARIO', 'VENDER = IMPUESTO']),
    dict(id=3, name='LA ESTRATEGIA', t0=18.05, kind='dark', word='PRÉSTAMO', TY=1105,
         tr=['GARANTÍA: ACCIONES', 'TASA: BAJA', 'ESTADO: APROBADO'], bl=['ARCHIVO 03', 'BANCO GENÉRICO', 'FLUJO DE DINERO']),
    dict(id=4, name='LA CLAVE', t0=25.55, kind='light', word='CLAVE', TY=1180,
         tr=['SUELDO → IMPUESTO', 'PRÉSTAMO → DEUDA', 'NO ES INGRESO'], bl=['ARCHIVO 04', 'COMPARACIÓN', 'DOS COLUMNAS']),
    dict(id=5, name='LA RUEDA', t0=29.62, kind='dark', word='CICLO', TY=1010,
         tr=['ACCIONES ↑', 'PRÉSTAMO ↺', 'CICLO ABIERTO'], bl=['ARCHIVO 05', 'GRÁFICA EN VIVO', 'TENDENCIA: SUBE']),
    dict(id=6, name='EL NOMBRE', t0=34.92, kind='dark', word='ESPERAR', TY=1060,
         tr=['COMPRAR', 'PEDIR PRESTADO', 'ESPERAR'], bl=['ARCHIVO 06', 'ESTRATEGIA', 'ESTADO: LEGAL']),
    dict(id=7, name='CIERRE', t0=45.00, kind='dark', word='FILTRO', TY=1190,
         tr=['SÍGUEME', 'DINERO SIN FILTRO', 'FIN DEL ARCHIVO'], bl=['ARCHIVO 07', 'ENTIENDE TU DINERO', 'SIN FILTRO']),
]
for i, s in enumerate(SCENES):
    s['t1'] = SCENES[i + 1]['t0'] if i + 1 < len(SCENES) else DUR + 1
TRANS = 0.32  # duración del fundido entre escenas

def scene_at(t):
    for s in SCENES:
        if s['t0'] <= t < s['t1']: return s
    return SCENES[-1]

# tiempos de los bloques
for c in CHUNKS:
    idx = sum(c['stack'], []) if 'stack' in c else c['l1'] + c['l2']
    c['idx'] = idx; c['t0'] = ws(idx[0]); c['last'] = we(idx[-1])
for i, c in enumerate(CHUNKS):
    sc = scene_at(c['t0'] + 0.01)
    nxt = CHUNKS[i + 1]['t0'] if i + 1 < len(CHUNKS) else DUR + 5
    c['t1'] = min(nxt - 0.06, sc['t1'] - 0.08) if i + 1 < len(CHUNKS) else DUR + 5
    c['scene'] = sc

IMPACTS = [we(17) - 0.62, ws(71), ]   # "molestar", "ingreso"
IMPACTS = [ws(17), ws(71)]
GOLPES_STACK = [ws(106), ws(107), ws(109)]

# ---------------------------------------------------------------- fondos
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

@lru_cache(None)
def dark_base():
    base = np.empty((H, W, 3), np.float32); base[:] = np.array(BLACK, np.float32) / 255
    g = np.array(GREEN, np.float32) / 255
    d1 = ((XX - 540) / 900) ** 2 + ((YY - 2150) / 820) ** 2
    glow = 0.30 * np.exp(-d1 * 1.6)
    d2 = (XX / 520) ** 2 + (YY / 520) ** 2
    d3 = ((XX - W) / 560) ** 2 + ((YY - H) / 620) ** 2
    d4 = ((XX - W) / 480) ** 2 + (YY / 480) ** 2
    glow += 0.10 * np.exp(-d2 * 2) + 0.16 * np.exp(-d3 * 2) + 0.06 * np.exp(-d4 * 2)
    base += glow[..., None] * g[None, None, :]
    return base

@lru_cache(None)
def light_base():
    base = np.empty((H, W, 3), np.float32); base[:] = np.array(BONE, np.float32) / 255
    grid = ((XX % 54) < 1.2) | ((YY % 54) < 1.2)
    base[grid] *= 0.965
    g = np.array(GREEN, np.float32) / 255
    d2 = (XX / 560) ** 2 + (YY / 560) ** 2
    d3 = ((XX - W) / 600) ** 2 + ((YY - H) / 600) ** 2
    k = (0.10 * np.exp(-d2 * 2) + 0.12 * np.exp(-d3 * 2))[..., None]
    base = base * (1 - k) + g[None, None, :] * k
    r = ((XX - 540) / 760) ** 2 + ((YY - 960) / 1250) ** 2
    base *= (1 - 0.10 * np.clip(r, 0, 1.6))[..., None]
    return base

@lru_cache(None)
def vignette():
    r = ((XX - 540) / 700) ** 2 + ((YY - 960) / 1150) ** 2
    return (1 - 0.42 * np.clip(r - 0.25, 0, 1.4) / 1.4)[..., None].astype(np.float32)

@lru_cache(None)
def silhouettes():
    """Siluetas oscuras desenfocadas abajo (personas y edificios), más anchas para paralaje."""
    im = Image.new('RGBA', (W + 240, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(7)
    x = 0
    while x < W + 240:  # edificios
        bw = int(rng.integers(70, 150)); bh = int(rng.integers(160, 430))
        d.rectangle((x, 700 - bh, x + bw, 700), fill=(4, 6, 5, 255)); x += bw + int(rng.integers(0, 20))
    for cx, sc in ((150, 1.0), (430, 1.25), (760, 1.1), (1050, 0.95), (1240, 1.2)):  # personas
        hy = 700 - int(330 * sc)
        d.ellipse((cx - 50 * sc, hy, cx + 50 * sc, hy + 120 * sc), fill=(2, 3, 2, 255))
        d.rounded_rectangle((cx - 140 * sc, hy + 120 * sc, cx + 140 * sc, 760), int(70 * sc), fill=(2, 3, 2, 255))
    im = im.filter(ImageFilter.GaussianBlur(14))
    return np.asarray(im).astype(np.float32) / 255

@lru_cache(None)
def giant_word(word, light):
    font = F('Inter-Black.otf', 380)
    w = int(font.getlength(word)) + 120
    im = Image.new('L', (w, 520), 0)
    ImageDraw.Draw(im).text((60, 40), word, font=font, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(7))
    return np.asarray(im).astype(np.float32) / 255

def arcs_layer(t, light):
    s = 2; w, h = W // s, H // s
    L = Image.new('L', (w, h), 0); G = Image.new('L', (w, h), 0)
    dg, dl = ImageDraw.Draw(G), ImageDraw.Draw(L)
    a = t * 9
    arcs = [((-560, 120, 260, 940), 300 + a, 352 + a, dg),
            ((760, 380, 1460, 1080), 120 - a * .8, 175 - a * .8, dg),
            ((-280, 520, 380, 1180), 290 + a * 1.2, 330 + a * 1.2, dl),
            ((620, -260, 1160, 280), 60 + a * .6, 120 + a * .6, dl)]
    for box, a0, a1, dr in arcs:
        dr.arc(tuple(v / s for v in box), a0, a1, fill=255, width=2)
    gl = np.asarray(G, np.float32) / 255; ll = np.asarray(L, np.float32) / 255
    glb = np.asarray(Image.fromarray((gl * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    llb = np.asarray(Image.fromarray((ll * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    g = np.array(GREEN, np.float32) / 255; l = np.array(LGRAY, np.float32) / 255
    out = (gl * .55 + glb * 2.2)[..., None] * g + (ll * .35 + llb * 1.4)[..., None] * l
    out = out * (0.35 if light else 1.0)
    return np.repeat(np.repeat(out, 2, 0), 2, 1)

def background(sc, t):
    light = sc['kind'] == 'light'
    bg = (light_base() if light else dark_base()).copy()
    lt = t - sc['t0']
    # palabra gigante de fondo, desenfocada y transparente
    gw = giant_word(sc['word'], light)
    x0 = int(540 - gw.shape[1] / 2 + 70 - lt * 16); y0 = 560
    xs0, xs1 = max(0, -x0), min(gw.shape[1], W - x0)
    if xs1 > xs0:
        reg = bg[y0:y0 + gw.shape[0], x0 + xs0:x0 + xs1]
        a = gw[:, xs0:xs1][..., None] * (0.06 if light else 0.045)
        col = np.array((20, 20, 20) if light else BONE, np.float32) / 255
        reg[:] = reg * (1 - a) + col * a
    if not light:
        sil = silhouettes()
        ox = int(120 + 60 * math.sin(t * 0.25))
        part = sil[:, ox:ox + W]
        a = part[..., 3:4] * 0.95
        bg[H - 700:] = bg[H - 700:] * (1 - a) + part[..., :3] * a
        # luz verde de borde sobre las siluetas
    if sc['id'] == 1:
        office_bg(bg, t)
    bg += arcs_layer(t, light)
    return bg

@lru_cache(None)
def office_layers():
    """Ventana con persianas iluminadas en verde (desenfocada) + silueta de persona en escritorio."""
    win = Image.new('RGBA', (W, 1100), (0, 0, 0, 0)); d = ImageDraw.Draw(win)
    for i in range(16):
        y = 140 + i * 44
        d.rectangle((210, y, 870, y + 26), fill=(31, 163, 91, 70 + (i % 3) * 10))
    d.rectangle((530, 130, 548, 860), fill=(0, 0, 0, 255))
    win = win.filter(ImageFilter.GaussianBlur(9))
    per = Image.new('RGBA', (W, 1100), (0, 0, 0, 0)); d = ImageDraw.Draw(per)
    d.ellipse((470, 430, 610, 600), fill=(3, 4, 3, 255))
    d.rounded_rectangle((350, 590, 730, 1000), 150, fill=(3, 4, 3, 255))
    d.rectangle((330, 860, 750, 935), fill=(3, 4, 3, 255))   # escritorio
    d.rectangle((150, 855, 930, 878), fill=(6, 8, 7, 255))
    rim = per.getchannel('A').filter(ImageFilter.GaussianBlur(10))
    rimg = Image.new('RGBA', per.size, GREEN + (0,)); rimg.putalpha(rim.point(lambda v: int(min(255, v * 0.9)) if v < 250 else 0))
    per = per.filter(ImageFilter.GaussianBlur(2.2))
    return (np.asarray(win, np.float32) / 255, np.asarray(rimg, np.float32) / 255, np.asarray(per, np.float32) / 255)

def office_bg(bg, t):
    win, rim, per = office_layers()
    k = 0.85 + 0.15 * math.sin(t * 2.1)
    reg = bg[0:1100]
    reg += win[..., :3] * win[..., 3:4] * 1.4 * k
    reg += rim[..., :3] * rim[..., 3:4] * 0.8
    a = per[..., 3:4]
    reg[:] = reg * (1 - a) + per[..., :3] * a

# ---------------------------------------------------------------- piezas gráficas
@lru_cache(None)
def glass_card(w, h, accent=GREEN, r=34, fill=(14, 20, 17, 205)):
    m = 44
    im = Image.new('RGBA', (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    gl = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((m, m, m + w, m + h), r, outline=accent + (255,), width=6)
    gl = gl.filter(ImageFilter.GaussianBlur(16))
    gl.putalpha(gl.getchannel('A').point(lambda v: int(v * 0.85)))
    im.alpha_composite(gl)
    body = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(body)
    rrect(d, (m, m, m + w, m + h), r, fill=fill)
    sheen = Image.new('L', im.size, 0); sd = ImageDraw.Draw(sheen)
    for i in range(int(h * .45)):
        sd.line((m, m + i, m + w, m + i), fill=int(26 * (1 - i / (h * .45))))
    mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).rounded_rectangle((m, m, m + w, m + h), r, fill=255)
    from PIL import ImageChops
    sheen = ImageChops.multiply(sheen, mask)
    wl = Image.new('RGBA', im.size, (255, 255, 255, 0)); wl.putalpha(sheen)
    body.alpha_composite(wl)
    d = ImageDraw.Draw(body)
    rrect(d, (m, m, m + w, m + h), r, outline=accent + (235,), width=3)
    rrect(d, (m + 6, m + 6, m + w - 6, m + h - 6), r - 6, outline=(255, 255, 255, 28), width=1)
    im.alpha_composite(body)
    return im, m

@lru_cache(None)
def app_icon(kind, size=176, col=GREEN):
    m = 50; S = size + 2 * m
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    gl = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((m, m, m + size, m + size), 44, fill=col + (200,))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(22)))
    grad = np.zeros((size, size, 4), np.uint8)
    k = np.linspace(0, 1, size)[:, None]
    c0 = np.array([12, 52, 32]); c1 = np.array(col)
    grad[..., :3] = (c0 * (1 - k[..., None]) + c1 * k[..., None]).astype(np.uint8)[:, :1, :].repeat(size, 1) if False else \
        (c1[None, None, :] * (1 - k[..., None] * .75) + c0[None, None, :] * (k[..., None] * .75)).astype(np.uint8)
    mask = Image.new('L', (size, size), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), 44, fill=255)
    gi = Image.fromarray(grad[..., :3], 'RGB').convert('RGBA'); gi.putalpha(mask)
    im.alpha_composite(gi, (m, m))
    d = ImageDraw.Draw(im)
    rrect(d, (m, m, m + size, m + size), 44, outline=(255, 255, 255, 70), width=2)
    c = m + size / 2; s = size / 176
    wcol = BONE + (255,)
    if kind == 'acciones':
        pts = [(c - 55 * s, c + 35 * s), (c - 20 * s, c), (c + 8 * s, c + 20 * s), (c + 52 * s, c - 32 * s)]
        d.line(pts, fill=wcol, width=int(11 * s), joint='curve')
        d.polygon([(c + 62 * s, c - 44 * s), (c + 24 * s, c - 40 * s), (c + 58 * s, c - 6 * s)], fill=wcol)
    elif kind == 'empresas':
        d.rectangle((c - 40 * s, c - 58 * s, c + 40 * s, c + 56 * s), outline=wcol, width=int(9 * s))
        for i in range(3):
            for j in range(2):
                x = c - 20 * s + j * 30 * s; y = c - 38 * s + i * 28 * s
                d.rectangle((x - 7 * s, y - 6 * s, x + 7 * s, y + 8 * s), fill=wcol)
    elif kind == 'propiedades':
        d.polygon([(c - 62 * s, c - 2 * s), (c, c - 58 * s), (c + 62 * s, c - 2 * s)], outline=wcol, width=int(9 * s))
        d.rectangle((c - 42 * s, c - 4 * s, c + 42 * s, c + 54 * s), outline=wcol, width=int(9 * s))
        d.rectangle((c - 12 * s, c + 18 * s, c + 12 * s, c + 54 * s), fill=wcol)
    elif kind == 'banco':
        d.polygon([(c - 62 * s, c - 22 * s), (c, c - 60 * s), (c + 62 * s, c - 22 * s)], fill=wcol)
        for j in range(4):
            x = c - 42 * s + j * 28 * s
            d.rectangle((x - 7 * s, c - 14 * s, x + 7 * s, c + 36 * s), fill=wcol)
        d.rectangle((c - 64 * s, c + 42 * s, c + 64 * s, c + 56 * s), fill=wcol)
    return im

@lru_cache(None)
def hand_sprite():
    S = 420; im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    sh = Image.new('L', (S, S), 0); d = ImageDraw.Draw(sh)
    d.rounded_rectangle((182, 40, 236, 230), 27, fill=255)        # índice
    for i, (x, top) in enumerate(((240, 150), (292, 168), (338, 190))):
        d.rounded_rectangle((x, top, x + 48, 290), 24, fill=255)  # dedos doblados
    d.rounded_rectangle((150, 190, 386, 390), 70, fill=255)       # palma
    d.rounded_rectangle((90, 210, 150, 330), 30, fill=255)        # pulgar
    d.polygon([(110, 300), (170, 220), (200, 300), (150, 360)], fill=255)
    edge = sh.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    fill = Image.new('RGBA', (S, S), (200, 255, 225, 0)); fill.putalpha(sh.point(lambda v: v * 50 // 255))
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    out.alpha_composite(fill)
    eg = Image.new('RGBA', (S, S), (225, 255, 238, 0)); eg.putalpha(edge)
    out.alpha_composite(eg)
    glow = Image.new('RGBA', (S, S), GREEN + (0,)); glow.putalpha(edge.filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, v * 3)))
    final = Image.new('RGBA', (S, S), (0, 0, 0, 0)); final.alpha_composite(glow); final.alpha_composite(out)
    return final  # punta del índice en (209, 42)

@lru_cache(None)
def money_stack():
    w, h = 230, 104; im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((24, 30, 24 + w, 30 + h), 10, fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    for k in range(4):
        y = 20 + (3 - k) * 7
        rrect(d, (20, y, 20 + w, y + h - 21), 8, fill=(22 - k * 2, 120 - k * 10, 66 - k * 6, 255), outline=(120, 210, 160, 255), width=2)
    rrect(d, (20, 20, 20 + w, 20 + h - 21), 8, fill=(28, 140, 80, 255), outline=(150, 230, 185, 255), width=2)
    d.ellipse((20 + w / 2 - 26, 20 + 15, 20 + w / 2 + 26, 20 + 67), outline=(210, 245, 225, 255), width=3)
    d.text((20 + w / 2, 20 + 41), '$', font=F('JetBrainsMono-ExtraBold.ttf', 40), fill=(230, 250, 238, 255), anchor='mm')
    d.rectangle((20 + w / 2 - 70, 20, 20 + w / 2 - 50, 20 + h - 21), fill=(240, 236, 220, 255))
    return im

def check_mark(d, cx, cy, s, col, w=6):
    d.line([(cx - s, cy), (cx - s * .3, cy + s * .7), (cx + s, cy - s * .7)], fill=col, width=w, joint='curve')

def corner_brackets(d, box, L, col, w=4):
    x0, y0, x1, y1 = box
    for (x, y, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(x, y + dy * L), (x, y), (x + dx * L, y)], fill=col, width=w)

def beam_line(gd, d, p0, p1, k, col=GREEN, width=4):
    """Haz de luz de p0 a p1 con avance k (0..1)."""
    if k <= 0: return
    x = lerp(p0[0], p1[0], k); y = lerp(p0[1], p1[1], k)
    gd.line([p0, (x, y)], fill=col + (255,), width=width * 4)
    d.line([p0, (x, y)], fill=(235, 255, 242, 230), width=max(2, width // 2))

def bezier(p0, p1, p2, n=40):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]

def typed(s, t, t0, cps=26):
    n = int(clamp((t - t0) * cps, 0, len(s)))
    return s[:n], n < len(s) and t >= t0

def cursor(t): return (int(t * 2.2) % 2) == 0

def fmt_money(v): return '$ ' + f'{int(v):,}'

# ---------------------------------------------------------------- contenido por escena
def sc1(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    # tarjeta izquierda: recibo de sueldo pequeño
    k = eout(prog(t, 0.55, 0.9))
    if k > 0:
        card, m = glass_card(380, 330)
        c = card.copy(); cd = ImageDraw.Draw(c)
        draw_text(cd, (m + 30, m + 34), 'RECIBO DE SUELDO', F('Inter-Bold.otf', 26), BONE, track=2)
        cd.line((m + 30, m + 80, m + 350, m + 80), fill=(255, 255, 255, 40), width=1)
        rows = [('EMPLEADO', '●●●●●'), ('PERIODO', 'MENSUAL'), ('SUELDO', 'BAJO')]
        for i, (a, b) in enumerate(rows):
            tt = 1.1 + i * 0.35
            if t < tt: break
            sb, cur = typed(b, t, tt + .1, 18)
            cd.text((m + 30, m + 108 + i * 52), a, font=F('JetBrainsMono-Medium.ttf', 22), fill=GRAY)
            colb = RED if a == 'SUELDO' else BONE
            cd.text((m + 350, m + 108 + i * 52), sb + ('▌' if cur and cursor(t) else ''), font=F('JetBrainsMono-Bold.ttf', 24), fill=colb, anchor='ra')
        bk = eout(prog(t, ws(10), .5))
        rrect(cd, (m + 30, m + 280, m + 350, m + 292), 6, fill=(255, 255, 255, 30))
        rrect(cd, (m + 30, m + 280, m + 30 + 320 * .16 * bk + 1, m + 292), 6, fill=RED + (255,))
        sp = tilt(c, lerp(34, 6, k), lerp(-14, -2, k))
        paste(cv, sp, lerp(150, 262, k), 560 + 6 * math.sin(t * 1.3), k)
    # tarjeta derecha: contador de gastos que sube a millones
    k2 = eout(prog(t, 1.2, 0.9))
    if k2 > 0:
        card, m = glass_card(400, 330)
        c = card.copy(); cd = ImageDraw.Draw(c)
        draw_text(cd, (m + 30, m + 34), 'GASTOS', F('Inter-Bold.otf', 26), BONE, track=2)
        cd.ellipse((m + 350, m + 40, m + 366, m + 56), fill=GREEN + (255,))
        cd.line((m + 30, m + 80, m + 370, m + 80), fill=(255, 255, 255, 40), width=1)
        v = 4_800_000 * eio(prog(t, ws(5), we(6) - ws(5) + .5))
        cd.text((m + 200, m + 150), fmt_money(v), font=F('JetBrainsMono-ExtraBold.ttf', 50), fill=BONE, anchor='mm')
        cd.text((m + 200, m + 205), 'MILLONES / AÑO', font=F('JetBrainsMono-Medium.ttf', 22), fill=GREEN, anchor='mm')
        # mini barras
        for i in range(8):
            hh = 14 + 70 * eio(prog(t, ws(5) + i * .08, .5)) * (i + 1) / 8
            rrect(cd, (m + 40 + i * 42, m + 310 - hh, m + 68 + i * 42, m + 310), 4, fill=GREEN + (220,))
        sp = tilt(c, lerp(-34, -6, k2), lerp(-14, -2, k2))
        paste(cv, sp, lerp(930, 818, k2), 560 + 6 * math.sin(t * 1.2 + 1), k2)
        if v > 0:
            gd.rounded_rectangle((lerp(930, 818, k2) - 150, 520, lerp(930, 818, k2) + 150, 600), 30, fill=GREEN + (90,))

ICON_POS = {'acciones': (225, 470), 'empresas': (540, 470), 'propiedades': (855, 470)}
def sc2(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    times = {'acciones': ws(27), 'empresas': ws(28), 'propiedades': ws(30)}
    alert = ws(41)
    # haces entre íconos
    kb = prog(t, ws(28) + .1, .5); kc = prog(t, ws(30) + .1, .5)
    beam_line(gd, d, (313, 470), (452, 470), eout(kb))
    beam_line(gd, d, (628, 470), (767, 470), eout(kc))
    for name, (x, y) in ICON_POS.items():
        k = eout(prog(t, times[name] - .08, .45))
        if k <= 0: continue
        ic = app_icon(name)
        sc = lerp(.6, 1, k)
        sp = ic.resize((int(ic.width * sc), int(ic.height * sc)), Image.BICUBIC)
        bob = 5 * math.sin(t * 1.6 + x)
        paste(cv, sp, x, y + bob + (1 - k) * 40, k)
        f = F('Inter-Bold.otf', 27)
        draw_text(d, (x, y + 120), name.upper(), f, BONE + (int(255 * k),), anchor='mm', track=3)
    # botón VENDER y mano de luz
    kbtn = eout(prog(t, ws(32), .4))
    tap = ws(40)
    if kbtn > 0:
        red_k = prog(t, tap, .25)
        col = lerpc(GREEN, RED, red_k)
        bx, by = 540, 700
        rrect(gd, (bx - 140, by - 38, bx + 140, by + 38), 38, fill=col + (int(160 * kbtn),))
        rrect(d, (bx - 140, by - 38, bx + 140, by + 38), 38, fill=(14, 20, 17, int(220 * kbtn)), outline=col + (int(255 * kbtn),), width=3)
        draw_text(d, (bx, by), 'VENDER', F('Inter-Black.otf', 32), BONE + (int(255 * kbtn),), anchor='mm', track=4)
        if t > tap:  # onda del toque
            q = prog(t, tap, .6)
            rr = 30 + 150 * eout(q)
            d.ellipse((bx - rr, by - rr * .55, bx + rr, by + rr * .55), outline=(255, 255, 255, int(200 * (1 - q))), width=3)
    kh_in = eio(prog(t, ws(31) + .2, 1.4)); kh_out = prog(t, alert + .5, .5)
    if kh_in > 0 and kh_out < 1:
        hs = hand_sprite()
        tip0 = (1180, 1080); tip1 = (560, 718)
        press = 14 * math.exp(-((t - tap) / .09) ** 2)
        hover = 10 * math.sin(t * 3) * (1 - prog(t, tap - .3, .3))
        tx = lerp(tip0[0], tip1[0], kh_in) + hover + eio(kh_out) * 520; ty = lerp(tip0[1], tip1[1], kh_in) + press - eio(kh_out) * 60
        paste_xy(cv, set_alpha(hs, (1 - kh_out) * .95), int(tx - 209), int(ty - 42))
        gd.ellipse((tx - 40, ty - 40, tx + 40, ty + 40), fill=(150, 255, 200, int(120 * (1 - kh_out))))
    # tarjeta roja de alerta
    ka = eout(prog(t, alert, .5))
    if ka > 0:
        card, m = glass_card(860, 230, RED, fill=(28, 10, 9, 215))
        c = card.copy(); cd = ImageDraw.Draw(c)
        cx, cy = m + 110, m + 115
        cd.polygon([(cx, cy - 52), (cx + 58, cy + 46), (cx - 58, cy + 46)], outline=RED + (255,), width=6)
        cd.line((cx, cy - 16, cx, cy + 18), fill=RED + (255,), width=8)
        cd.ellipse((cx - 5, cy + 27, cx + 5, cy + 37), fill=RED + (255,))
        draw_text(cd, (m + 210, m + 58), 'ALERTA', F('JetBrainsMono-Bold.ttf', 24), RED, track=4)
        cd.text((m + 210, m + 98), 'VENDER = PAGAR', font=F('Inter-Black.otf', 56), fill=BONE)
        cd.text((m + 210, m + 158), 'IMPUESTOS', font=F('Inter-Black.otf', 56), fill=RED)
        sp = tilt(c, lerp(-26, 0, ka), lerp(18, 0, ka))
        shake = 8 * math.sin(t * 70) * math.exp(-(t - alert) * 6) if t > alert else 0
        paste(cv, sp, 540 + shake, 1430 + (1 - ka) * 120, ka)
        gd.rounded_rectangle((120, 1330, 960, 1530), 40, fill=RED + (int(110 * ka),))

def sc3(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    T0 = ws(49)
    k = eout(prog(t, T0 - .2, 1.0))
    tg = ws(53); tapp = ws(58); tmon = ws(61); tint = ws(63)
    cardpos = (540, 560)
    if k > 0:
        card, m = glass_card(700, 560)
        c = card.copy(); cd = ImageDraw.Draw(c)
        ic = app_icon('banco', 84)
        c.alpha_composite(ic, (m + 6, m + 6))
        cd.text((m + 160, m + 50), 'BANCO', font=F('Inter-Black.otf', 38), fill=BONE)
        cd.text((m + 160, m + 98), 'Préstamos', font=F('Inter-Medium.otf', 24), fill=GRAY)
        cd.line((m + 40, m + 160, m + 660, m + 160), fill=(255, 255, 255, 40), width=1)
        s, cur = typed('SOLICITUD DE PRÉSTAMO', t, T0 + .1, 30)
        draw_text(cd, (m + 40, m + 192), s + ('▌' if cur and cursor(t) else ''), F('JetBrainsMono-Bold.ttf', 28), BONE)
        fl = F('JetBrainsMono-Medium.ttf', 25); fv = F('JetBrainsMono-ExtraBold.ttf', 30)
        rows = [('GARANTÍA', 'ACCIONES', ws(55)), ('MONTO', None, tmon - .1), ('TASA', 'BAJA', tint)]
        for i, (a, b, tt) in enumerate(rows):
            y = m + 260 + i * 66
            cd.text((m + 40, y), a, font=fl, fill=GRAY)
            cd.line((m + 40, y + 46, m + 660, y + 46), fill=(255, 255, 255, 22), width=1)
            if t < tt:
                if cursor(t): cd.text((m + 660, y), '_', font=fv, fill=GRAY, anchor='ra')
                continue
            if b is None:
                v = 5_000_000 * eio(prog(t, tt, .7))
                cd.text((m + 660, y - 2), fmt_money(v), font=fv, fill=BONE, anchor='ra')
            else:
                sb, cur = typed(b, t, tt, 22)
                cd.text((m + 660, y - 2), sb + ('▌' if cur and cursor(t) else ''), font=fv, fill=GREEN, anchor='ra')
        ka = eout(prog(t, tapp, .4))
        if ka > 0:
            col = GREEN + (int(255 * ka),)
            rrect(cd, (m + 40, m + 470, m + 660, m + 530), 30, fill=(31, 163, 91, int(60 * ka)), outline=col, width=3)
            draw_text(cd, (m + 330, m + 500), 'APROBADO', F('Inter-Black.otf', 30), BONE + (int(255 * ka),), anchor='mm', track=5)
            check_mark(cd, m + 230, m + 500, 13, col, 5)
        sp = tilt(c, lerp(-30, 0, k), lerp(16, 0, k))
        paste(cv, sp, cardpos[0], cardpos[1] + (1 - k) * 80 + 4 * math.sin(t * 1.1), k)
    # acciones como garantía: el ícono se desliza al banco
    ki = eout(prog(t, ws(51) - .1, .4))
    if ki > 0:
        km = eio(prog(t, ws(53), we(55) - ws(53)))
        p = bezier((170, 1560), (-90, 1000), (330, 640), 50)[int(km * 49)]
        sc_ = lerp(1.0, .42, km)
        ic = app_icon('acciones')
        sp = ic.resize((int(ic.width * sc_), int(ic.height * sc_)), Image.BICUBIC)
        a = ki * (1 - prog(t, we(55) + .05, .25))
        paste(cv, sp, p[0], p[1], a)
        if a > 0 and km < 1:
            draw_text(d, (p[0], p[1] + 120 * sc_), 'ACCIONES', F('Inter-Bold.otf', 26), BONE + (int(255 * a),), anchor='mm', track=3)
        if 0 < km < 1:
            pts = bezier((170, 1560), (-90, 1000), (330, 640), 50)[:int(km * 49) + 1]
            if len(pts) > 1:
                gd.line(pts, fill=GREEN + (200,), width=14)
                d.line(pts, fill=(220, 255, 235, 160), width=2)
    # el banco devuelve fajos de dinero por un haz de luz
    tb = ws(58)
    kb = eio(prog(t, tb, .8))
    path = bezier((890, 640), (1060, 1150), (760, 1540), 60)
    if kb > 0:
        n = int(kb * 59) + 1
        gd.line(path[:n], fill=GREEN + (230,), width=18)
        d.line(path[:n], fill=(225, 255, 238, 220), width=3)
        for j in range(5):  # partículas que viajan por el haz
            u = ((t - tb) * .9 + j / 5) % 1.0
            if u < kb:
                x, y = path[int(u * 59)]
                d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(240, 255, 245, 255))
                gd.ellipse((x - 22, y - 22, x + 22, y + 22), fill=GREEN + (255,))
    ms = money_stack()
    for j in range(5):
        tj = tb + .45 + j * .2
        kj = eout(prog(t, tj, .3))
        if kj <= 0: continue
        x = 760 + (j % 2) * 26 - 13; y = 1600 - j * 30 - (1 - kj) * 90
        paste(cv, ms, x, y, kj)
    if t > tb + .45:
        gd.ellipse((560, 1420, 960, 1720), fill=GREEN + (70,))
    # llamada INTERESES BAJOS
    kc = eout(prog(t, tint, .45))
    if kc > 0:
        px, py = 760, 230
        f = F('Inter-Black.otf', 34)
        tw = tsize('INTERESES BAJOS', f, 3)
        box = (px - tw / 2 - 34, py - 36, px + tw / 2 + 34, py + 36)
        rrect(gd, box, 36, fill=GREEN + (int(170 * kc),))
        rrect(d, box, 36, fill=GREEN + (int(255 * kc),))
        draw_text(d, (px, py + 2), 'INTERESES BAJOS', f, (8, 20, 12, int(255 * kc)), anchor='mm', track=3)
        d.line([(px - 160, py + 36), (px - 160, py + 36 + 150 * kc)], fill=GREEN + (int(255 * kc),), width=3)
        d.ellipse((px - 167, py + 180 * kc, px - 153, py + 194 * kc), fill=GREEN + (int(255 * kc),)) if kc > .95 else None

def sc4(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    cols = [dict(x=295, title='SUELDO', sub='paga impuestos', col=RED, t0=SCENES[3]['t0'] + .1, ts=ws(75), arrow=ws(74)),
            dict(x=785, title='PRÉSTAMO', sub='no es ingreso', col=GREEN, t0=ws(67), ts=ws(71), arrow=ws(68))]
    for c in cols:
        k = eout(prog(t, c['t0'], .5))
        if k <= 0: continue
        x = c['x']; y0, y1 = 330, 860
        a = int(255 * k)
        rrect(d, (x - 220, y0, x + 220, y1), 26, fill=(255, 255, 255, int(150 * k)))
        corner_brackets(d, (x - 220 - 14, y0 - 14, x + 220 + 14, y1 + 14), int(44 * k) + 1, (10, 10, 10, a), 5)
        draw_text(d, (x, y0 + 60), '[ ' + ('A' if c['title'] == 'SUELDO' else 'B') + ' ]', F('JetBrainsMono-Bold.ttf', 24), GRAY + (a,), anchor='mm', track=4)
        f = F('Inter-Black.otf', 70 if c['title'] == 'SUELDO' else 62)
        d.text((x, y0 + 165), c['title'], font=f, fill=(10, 10, 10, a), anchor='mm')
        ka = eout(prog(t, c['arrow'], .35))
        if ka > 0:
            ya, yb = y0 + 235, y0 + 235 + 120 * ka
            d.line((x, ya, x, yb), fill=(10, 10, 10, a), width=6)
            if ka > .6:
                d.polygon([(x - 20, yb - 8), (x + 20, yb - 8), (x, yb + 18)], fill=(10, 10, 10, a))
        ks = eout(prog(t, c['ts'] - .05, .4))
        if ks > 0:
            fs = F('Inter-Black.otf', 44)
            tw = fs.getlength(c['sub'])
            box = (x - tw / 2 - 24, y0 + 395, x + tw / 2 + 24, y0 + 470)
            rrect(gd, box, 18, fill=c['col'] + (int(180 * ks),))
            rrect(d, box, 18, fill=c['col'] + (int(255 * ks),))
            d.text((x, y0 + 431), c['sub'], font=fs, fill=BONE + (int(255 * ks),), anchor='mm')
    # "VS" central
    kv = eout(prog(t, ws(67), .4))
    if kv > 0:
        d.ellipse((540 - 38, 560 - 38, 540 + 38, 560 + 38), fill=(10, 10, 10, int(255 * kv)))
        d.text((540, 561), 'VS', font=F('Inter-Black.otf', 30), fill=BONE + (int(255 * kv),), anchor='mm')

def sc5(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    T0 = SCENES[4]['t0']
    k = eout(prog(t, T0, .6))
    if k > 0:
        card, m = glass_card(900, 560)
        c = card.copy(); cd = ImageDraw.Draw(c)
        draw_text(cd, (m + 40, m + 36), 'ACCIONES', F('Inter-Black.otf', 34), BONE, track=3)
        ku = prog(t, ws(84), .3)
        draw_text(cd, (m + 860, m + 44), 'SUBIENDO ▲' if ku > 0 else 'EN VIVO ●', F('JetBrainsMono-Bold.ttf', 24), GREEN, anchor='ra', track=2)
        gx0, gy0, gx1, gy1 = m + 40, m + 110, m + 860, m + 520
        for i in range(5):
            y = gy0 + i * (gy1 - gy0) / 4
            cd.line((gx0, y, gx1, y), fill=(255, 255, 255, 22), width=1)
        for i in range(7):
            x = gx0 + i * (gx1 - gx0) / 6
            cd.line((x, gy0, x, gy1), fill=(255, 255, 255, 14), width=1)
        rng = np.random.default_rng(3)
        n = 60
        base = np.linspace(0, 1, n) ** 1.6
        noise = np.cumsum(rng.normal(0, .03, n)); noise -= np.linspace(noise[0], noise[-1], n)
        vals = np.clip(base * .85 + .07 + noise * .6, 0.03, .97)
        kd = eio(prog(t, T0 + .2, ws(85) + .6 - T0 - .2))
        nn = max(2, int(kd * (n - 1)) + 1)
        pts = [(gx0 + i / (n - 1) * (gx1 - gx0), gy1 - vals[i] * (gy1 - gy0)) for i in range(nn)]
        area = Image.new('L', c.size, 0)
        ImageDraw.Draw(area).polygon(pts + [(pts[-1][0], gy1), (pts[0][0], gy1)], fill=60)
        ga = Image.new('RGBA', c.size, GREEN + (0,)); ga.putalpha(area)
        c.alpha_composite(ga)
        cd.line(pts, fill=GREEN + (255,), width=6, joint='curve')
        ex, ey = pts[-1]
        cd.ellipse((ex - 10, ey - 10, ex + 10, ey + 10), fill=BONE + (255,))
        sp = tilt(c, lerp(-24, 0, k), lerp(14, 0, k))
        paste(cv, sp, 540, 520 + (1 - k) * 80, k)
        if pts:
            gd.ellipse((540 - 450 + ex - m - 30, 520 - 280 + ey - m - 30, 540 - 450 + ex - m + 30, 520 - 280 + ey - m + 30), fill=GREEN + (255,))
    # rueda: flecha circular de luz
    cx, cy, r = 540, 1445, 200
    kr = eio(prog(t, T0 + .3, 1.0))
    if kr > 0:
        rot = (t - T0) * 70
        box = (cx - r, cy - r, cx + r, cy + r)
        d.ellipse(box, outline=(255, 255, 255, 25), width=2)
        a0 = -90 + rot; a1 = a0 + 300 * kr
        gd.arc(box, a0, a1, fill=GREEN + (255,), width=18)
        d.arc(box, a0, a1, fill=(225, 255, 238, 255), width=5)
        ah = math.radians(a1)
        hx, hy = cx + r * math.cos(ah), cy + r * math.sin(ah)
        tx, ty = -math.sin(ah), math.cos(ah)
        nx, ny = math.cos(ah), math.sin(ah)
        d.polygon([(hx + tx * 30, hy + ty * 30), (hx - tx * 6 + nx * 22, hy - ty * 6 + ny * 22), (hx - tx * 6 - nx * 22, hy - ty * 6 - ny * 22)], fill=(225, 255, 238, 255))
    nodes = [('PIDE PRESTADO', (540, 1245), T0 + .35, [ws(93)]),
             ('SUS ACCIONES SUBEN', (790, 1575), ws(82), []),
             ('PAGA O PIDE OTRO', (290, 1575), ws(89), [])]
    f = F('Inter-Black.otf', 28)
    for name, (x, y), tt, again in nodes:
        kn = eout(prog(t, tt, .4))
        if kn <= 0: continue
        hi = math.exp(-max(0, t - tt) * 2.5)
        for ta in again:
            if t > ta: hi = max(hi, math.exp(-(t - ta) * 2.5))
        tw = tsize(name, f, 2)
        box = (x - tw / 2 - 26, y - 32, x + tw / 2 + 26, y + 32)
        rrect(gd, box, 32, fill=GREEN + (int((90 + 160 * hi) * kn),))
        rrect(d, box, 32, fill=(14, 20, 17, int(235 * kn)), outline=GREEN + (int(255 * kn),), width=3)
        draw_text(d, (x, y + 1), name, f, BONE + (int(255 * kn),), anchor='mm', track=2)
    if kr > 0:
        d.text((cx, cy), '$', font=F('JetBrainsMono-ExtraBold.ttf', 96), fill=(31, 163, 91, int(200 * kr)), anchor='mm')

def sc6(t, cv, gl):
    d = ImageDraw.Draw(cv); gd = ImageDraw.Draw(gl)
    T0 = SCENES[5]['t0']
    k = eout(prog(t, T0 + .05, .8))
    hide = prog(t, ws(106) - .2, .3) * (1 - prog(t, ws(111) - .1, .4))
    a = k * (1 - .82 * hide)
    if a > 0:
        card, m = glass_card(760, 300)
        c = card.copy(); cd = ImageDraw.Draw(c)
        draw_text(cd, (m + 40, m + 38), 'MUNDO DE LAS FINANZAS', F('JetBrainsMono-Bold.ttf', 24), GRAY, track=3)
        cd.line((m + 40, m + 84, m + 720, m + 84), fill=(255, 255, 255, 40), width=1)
        cd.text((m + 40, m + 112), 'ESTRATEGIA:', font=F('JetBrainsMono-Medium.ttf', 28), fill=GRAY)
        name = 'COMPRAR · PEDIR PRESTADO · ESPERAR'
        s, cur = typed(name, t, ws(106), 17)
        if t < ws(106):
            s, cur = '', True
        cd.text((m + 40, m + 160), s + ('▌' if cur and cursor(t) else ''), font=F('JetBrainsMono-ExtraBold.ttf', 27), fill=BONE)
        kl = eout(prog(t, ws(112), .4))
        if kl > 0:
            box = (m + 40, m + 222, m + 300, m + 272)
            rrect(cd, box, 25, fill=(31, 163, 91, int(255 * kl)))
            check_mark(cd, m + 76, m + 247, 11, BONE + (int(255 * kl),), 5)
            draw_text(cd, (m + 104, m + 248), 'LEGAL', F('Inter-Black.otf', 28), BONE + (int(255 * kl),), anchor='lm', track=4)
        else:
            cd.text((m + 40, m + 230), 'ESTADO: ___', font=F('JetBrainsMono-Medium.ttf', 26), fill=GRAY)
        sp = tilt(c, lerp(28, 0, k), lerp(-12, 0, k))
        paste(cv, sp, 540, 470 + (1 - k) * 80 + 5 * math.sin(t * 1.2), a)
    # pulso verde detrás de ES LEGAL
    kl = prog(t, ws(111), .8)
    if 0 < kl < 1:
        r = 200 + 500 * eout(kl)
        d.ellipse((540 - r, 960 - r * .5, 540 + r, 960 + r * .5), outline=GREEN + (int(200 * (1 - kl)),), width=4)

def sc7(t, cv, gl):
    T0 = ws(121)
    k = eout(prog(t, T0 - .5, .9))
    if k > 0:
        lg = logo_big()
        sc_ = lerp(.82, 1, k) * (1 + .02 * math.sin(t * 1.5))
        sp = lg.resize((int(lg.width * sc_), int(lg.height * sc_)), Image.BICUBIC)
        paste(cv, sp, 540, 640, k)
        gd = ImageDraw.Draw(gl)
        gd.ellipse((540 - 260, 640 - 300, 540 + 260, 640 + 150), fill=GREEN + (int(80 * k),))

SCENE_FN = {1: sc1, 2: sc2, 3: sc3, 4: sc4, 5: sc5, 6: sc6, 7: sc7}

# ---------------------------------------------------------------- logo
@lru_cache(None)
def logo_rgba(dark_bg=True):
    """Extrae el logo oficial (fondo hueso) a RGBA; en fondo oscuro la tinta pasa a blanco hueso."""
    im = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'logo.png')).convert('RGB'), np.float32)
    bg = np.array([251, 250, 245], np.float32)
    lum = im.mean(2)
    green = (im[..., 1] - im[..., 0] > 40)
    a_ink = np.clip((lum.max() - lum) / (lum.max() - 30), 0, 1)
    a_ink[lum > 238] = 0
    a = np.where(green, 1.0, a_ink)
    gm = Image.fromarray((green * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    green = np.asarray(gm) > 0
    a = np.where(green, np.maximum(a, np.clip((im[..., 1] - im[..., 0]) / 120, 0, 1)), a)
    ink = np.array(BONE if dark_bg else (17, 17, 17), np.float32)
    rgb = np.where(green[..., None], np.array(GREEN, np.float32), ink)
    out = np.dstack([rgb, a * 255]).astype(np.uint8)
    img = Image.fromarray(out, 'RGBA')
    bb = img.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox()
    return img.crop(bb)

@lru_cache(None)
def logo_small(dark_bg=True):
    lg = logo_rgba(dark_bg); w = 150
    return lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)

@lru_cache(None)
def logo_big():
    lg = logo_rgba(True); w = 470
    return lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)

# ---------------------------------------------------------------- HUD
@lru_cache(None)
def hud_static(sid, light):
    sc = SCENES[sid - 1]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lc = (10, 10, 10, 34) if light else (247, 245, 240, 26)
    for x in (56, 1024): d.line((x, 120, x, 1800), fill=lc, width=1)
    for y in (120, 1800): d.line((56, y, 1024, y), fill=lc, width=1)
    d.line((540, 120, 540, 150), fill=lc, width=1); d.line((540, 1770, 540, 1800), fill=lc, width=1)
    cc = (10, 10, 10, 140) if light else (31, 163, 91, 200)
    for (x, y) in ((56, 120), (1024, 120), (56, 1800), (1024, 1800), (540, 120), (540, 1800), (56, 960), (1024, 960)):
        d.line((x - 11, y, x + 11, y), fill=cc, width=2); d.line((x, y - 11, x, y + 11), fill=cc, width=2)
    f = F('JetBrainsMono-Medium.ttf', 17)
    gcol = GRAY + (255,)
    tl = ['DINERO SIN FILTRO', 'CÓMO VIVEN LOS MILLONARIOS', f"{sc['id']:02d} / 07 — {sc['name']}"]
    for i, s in enumerate(tl): draw_text(d, (74, 34 + i * 24), s, f, gcol, track=2)
    for i, s in enumerate(sc['tr']): draw_text(d, (1006, 34 + i * 24), s, f, gcol, anchor='ra', track=2)
    for i, s in enumerate(sc['bl']): draw_text(d, (74, 1650 + i * 24), s, f, gcol, track=2)
    lg = logo_small(not light); paste_xy(im, lg, 74, 1890 - lg.height)
    return im

def hud_dynamic(cv, t, light):
    d = ImageDraw.Draw(cv)
    f = F('JetBrainsMono-Medium.ttf', 17)
    fr = int(round(t * FPS))
    tc = f"TC {fr // FPS // 60:02d}:{fr // FPS % 60:02d}:{fr % FPS:02d}"
    rec = ('● REC' if (fr // 15) % 2 == 0 else '  REC')
    for i, s in enumerate([rec, tc, '1080 × 1920 · 30 FPS']):
        col = (RED + (255,)) if (i == 0 and '●' in s) else GRAY + (255,)
        draw_text(d, (1006, 1838 + i * 24), s, f, col, anchor='ra', track=2)

# ---------------------------------------------------------------- texto central
def chunk_layout(c):
    if 'layout' in c: return c['layout']
    light = c['scene']['kind'] == 'light'
    items = []
    TY = c['scene']['TY']
    if 'stack' in c:
        lines = [[wtext(i, True) for i in ln] for ln in c['stack']]
        f = F('Inter-Black.otf', 150); size = 150
        while max(f.getlength(' '.join(l)) for l in lines) > 960: size -= 4; f = F('Inter-Black.otf', size)
        lh = size * 1.12
        for li, ln in enumerate(c['stack']):
            words = [wtext(i, True) for i in ln]
            full = ' '.join(words); x = 540 - f.getlength(full) / 2
            y = TY - lh + li * lh
            for j, i in enumerate(ln):
                pre = ' '.join(words[:j]) + (' ' if j else '')
                items.append(dict(i=i, txt=words[j], font='Inter-Black.otf', size=size, mode=('grad', GREEN), stroke=0,
                                  x=x + f.getlength(pre), y=y, big=True))
        c['layout'] = items; return items
    mode = c.get('mode', 'g')
    l2col = {'g': ('grad', GREEN), 'r': ('grad', RED), 'G': ('solid', GREEN)}[mode]
    w1 = [wtext(i) for i in c['l1']]; w2 = [wtext(i, c.get('upper', False)) for i in c['l2']]
    f1 = F('Inter-Light.otf', 64)
    s2 = 176 if mode != 'G' else 190
    f2 = F('Inter-Black.otf', s2)
    while f2.getlength(' '.join(w2)) > 950: s2 -= 4; f2 = F('Inter-Black.otf', s2)
    asc2, _ = f2.getmetrics(); asc1, _ = f1.getmetrics()
    total = (asc1 + 18 if w1 else 0) + asc2
    ytop = TY - total / 2
    stroke = 5 if light else 0
    if w1:
        full = ' '.join(w1); x = 540 - f1.getlength(full) / 2
        for j, i in enumerate(c['l1']):
            pre = ' '.join(w1[:j]) + (' ' if j else '')
            items.append(dict(i=i, txt=w1[j], font='Inter-Light.otf', size=64, mode=('solid', (10, 10, 10) if light else BONE),
                              stroke=0, x=x + f1.getlength(pre), y=ytop, big=False))
        ytop += asc1 + 18
    full = ' '.join(w2); x = 540 - f2.getlength(full) / 2
    for j, i in enumerate(c['l2']):
        pre = ' '.join(w2[:j]) + (' ' if j else '')
        items.append(dict(i=i, txt=w2[j], font='Inter-Black.otf', size=s2, mode=l2col, stroke=stroke,
                          x=x + f2.getlength(pre), y=ytop - asc2 * .12, big=True))
    c['layout'] = items; return items

def draw_subs(cv, glow, t):
    for c in CHUNKS:
        if t < c['t0'] - .1 or t > c['t1'] + .3: continue
        q = prog(t, c['t1'], .22)
        if q >= 1: continue
        for it in chunk_layout(c):
            st = ws(it['i']) - .05
            p = prog(t, st, .3)
            if p <= 0: continue
            e = eout(p)
            sp, pad, asc = text_sprite(it['txt'], it['font'], it['size'], it['mode'], it['stroke'])
            a = e * (1 - q)
            b = (1 - e) * 16 + q * 12
            if b > .6: sp = sp.filter(ImageFilter.GaussianBlur(b))
            dy = (1 - e) * 34 - q * 26
            sc_ = 1 + (1 - e) * .06
            if sc_ > 1.001: sp = sp.resize((int(sp.width * sc_), int(sp.height * sc_)), Image.BILINEAR)
            x = it['x'] - pad - (sp.width - (sp.width / sc_)) / 2
            y = it['y'] - pad + dy - (sp.height - sp.height / sc_) / 2
            paste_xy(cv, set_alpha(sp, a), int(x), int(y))
            if it['big'] and c['scene']['kind'] == 'dark':
                gs = set_alpha(sp, a * (.55 if c.get('mode') == 'G' else .28))
                paste_xy(glow, gs, int(x), int(y))

# ---------------------------------------------------------------- impactos (haces en X + destello)
HY, HX = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
def beams(t):
    out = None; flash = 0.0
    for ti in IMPACTS:
        dt = t - ti
        if dt < -.22 or dt > .9: continue
        grow = eout(prog(t, ti - .22, .22))
        fade = math.exp(-max(0, dt) * 3.2) if dt > 0 else 1.0
        if out is None: out = np.zeros((H // 2, W // 2, 3), np.float32)
        for (p0, p1, col) in (((-60, -120), (W + 60, H + 120), GREEN), ((W + 60, -120), (-60, H + 120), LGRAY)):
            x0, y0 = p0[0] / 2, p0[1] / 2; x1, y1 = p1[0] / 2, p1[1] / 2
            vx, vy = x1 - x0, y1 - y0; L = math.hypot(vx, vy); vx /= L; vy /= L
            u = ((HX - x0) * vx + (HY - y0) * vy) / L
            dd = np.abs((HX - x0) * vy - (HY - y0) * vx)
            vis = np.clip((grow - u) * 30, 0, 1) if grow < 1 else 1.0
            wide = 1 + max(0, dt) * 3
            I = (np.exp(-(dd / (1.6 * wide)) ** 2) * 1.6 + np.exp(-(dd / (9 * wide)) ** 2) * .7 + np.exp(-(dd / (40 * wide)) ** 2) * .3) * vis * fade
            out += I[..., None] * (np.array(col, np.float32) / 255)[None, None, :]
        if dt >= 0: flash = max(flash, .85 * math.exp(-dt / .09))
    if out is not None:
        out = np.repeat(np.repeat(out, 2, 0), 2, 1)
    return out, flash

def shake(t):
    s = 0.0
    for ti in IMPACTS + GOLPES_STACK + [ws(111)]:
        dt = t - ti
        if 0 <= dt < .5: s += 14 * math.exp(-dt * 9)
    return s

# ---------------------------------------------------------------- cámara
def cam_affine(z, rot, dx, dy):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # salida -> entrada: in = C + R^-1 (out - C - d) / z
    a = c / z; b = s / z; cc = -s / z; dd = c / z
    ox, oy = 540 + dx, 960 + dy
    return (a, b, 540 - a * ox - b * oy, cc, dd, 960 - cc * ox - dd * oy)

def camera(sc, t):
    lt = t - sc['t0']; dur = sc['t1'] - sc['t0']
    z = 1.0 + .055 * eio(clamp(lt / max(dur, 1)))
    rot = .55 * math.sin(t * .55 + sc['id'])
    dx = 10 * math.sin(t * .4 + sc['id'] * 2); dy = 8 * math.sin(t * .33)
    sh = shake(t)
    dx += sh * math.sin(t * 91); dy += sh * math.cos(t * 77)
    return z, rot, dx, dy

def render_scene(sc, t):
    light = sc['kind'] == 'light'
    bg = background(sc, t)
    z, rot, dx, dy = camera(sc, t)
    bgi = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8), 'RGB')
    bgi = bgi.transform((W, H), Image.AFFINE, cam_affine(1 + (z - 1) * .5 + .02, rot * .5, dx * .4, dy * .4), Image.BILINEAR)
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    SCENE_FN[sc['id']](t, cv, gl)
    aff = cam_affine(z, rot, dx, dy)
    cv = cv.transform((W, H), Image.AFFINE, aff, Image.BICUBIC)
    base = bgi.convert('RGBA'); base.alpha_composite(cv)
    arr = np.asarray(base.convert('RGB'), np.float32) / 255
    if gl.getbbox():
        gl = gl.transform((W, H), Image.AFFINE, aff, Image.BILINEAR)
        gb = np.asarray(blur_small(gl, 34), np.float32) / 255
        arr += gb[..., :3] * gb[..., 3:4] * (0.55 if light else 1.1)
    return arr

NOISE = None
def frame(fi):
    global NOISE
    t = fi / FPS
    sc = scene_at(t)
    arr = render_scene(sc, t)
    # fundido cruzado entre escenas
    i = SCENES.index(sc)
    if i > 0 and t - sc['t0'] < TRANS / 2:
        prev = SCENES[i - 1]; k = .5 + (t - sc['t0']) / TRANS
        arr = arr * ease(k) + render_scene(prev, t) * (1 - ease(k))
    elif i + 1 < len(SCENES) and SCENES[i + 1]['t0'] - t < TRANS / 2:
        nx = SCENES[i + 1]; k = .5 - (nx['t0'] - t) / TRANS
        arr = arr * (1 - ease(k)) + render_scene(nx, t) * ease(k)
    light = sc['kind'] == 'light'
    arr *= vignette() if not light else (1 - (1 - vignette()) * .4)
    # texto central (espacio de pantalla)
    tl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); tg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_subs(tl, tg, t)
    if tg.getbbox():
        gb = np.asarray(blur_small(tg, 26), np.float32) / 255
        arr += gb[..., :3] * gb[..., 3:4] * .9
    hud = hud_static(sc['id'], light).copy()
    hud.alpha_composite(tl)
    hud_dynamic(hud, t, light)
    # barra de progreso
    hd = ImageDraw.Draw(hud)
    px = int(W * clamp(t / DUR))
    hd.rectangle((0, 0, px, 5), fill=GREEN + (255,))
    pg = Image.new('RGBA', (W, 40), (0, 0, 0, 0)); ImageDraw.Draw(pg).rectangle((0, 0, px, 8), fill=GREEN + (200,))
    pg = pg.filter(ImageFilter.GaussianBlur(6))
    ha = np.asarray(hud, np.float32) / 255
    arr = arr * (1 - ha[..., 3:4]) + ha[..., :3] * ha[..., 3:4]
    pga = np.asarray(pg, np.float32) / 255
    arr[:40] += pga[..., :3] * pga[..., 3:4] * .8
    # haces en X + destello
    b, fl = beams(t)
    if b is not None: arr += b
    if fl > 0: arr = arr * (1 - fl) + fl
    # fundido final al blanco hueso del cierre
    kf = prog(t, DUR - .42, .38)
    if kf > 0:
        arr = arr * (1 - eio(kf)) + (np.array(END_BONE, np.float32) / 255) * eio(kf)
    if NOISE is None:
        NOISE = np.random.default_rng(1).normal(0, 1.1, (4, H, W, 1)).astype(np.float32) / 255
    arr += NOISE[fi % 4]
    return (np.clip(arr, 0, 1) * 255 + .5).astype(np.uint8)

def main():
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    if out.endswith('.png'):
        Image.fromarray(frame(a)).save(out); return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi).tobytes())
        if (fi - a) % 60 == 0: print(out, fi, flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    main()
