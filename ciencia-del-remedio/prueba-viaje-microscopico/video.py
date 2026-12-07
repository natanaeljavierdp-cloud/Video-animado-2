"""La Ciencia del Remedio — prueba 10 s, estilo "viaje microscópico".
Motion graphics 2D con pycairo + Pillow + numpy. Cada fotograma se dibuja a 1080x1920.
Uso:  python3 video.py preview 0.5 2.4 ...   (PNG de muestra)
      python3 video.py render salida.mp4 audio.wav
"""
import math, sys, os, subprocess, functools
import numpy as np
import cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 24, 10.0
NF = int(FPS * DUR)
SS = 2  # el texto se rasteriza al doble y se dibuja a 0.5 (nitidez al animar escala)

FD = '/usr/share/fonts/opentype/inter/'
FONTS = {
    'black': FD + 'InterDisplay-Black.otf',
    'xbold': FD + 'Inter-ExtraBold.otf',
    'bold': FD + 'Inter-Bold.otf',
    'semi': FD + 'Inter-SemiBold.otf',
    'med': FD + 'Inter-Medium.otf',
    'light': FD + 'Inter-Light.otf',
    'thin': FD + 'Inter-ExtraLight.otf',
    'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',
}

def hexc(h, a=1.0):
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

BG_DARK = hexc('#0B1A14'); BG_LIGHT = hexc('#f3f8ef')
GREEN = hexc('#3fa34d'); DGREEN = hexc('#1f4d3a'); TURQ = hexc('#7fd3c4'); RED = hexc('#e5482f')
AMBER = hexc('#e0a526'); WHITE = (1, 1, 1, 1); INK = hexc('#10241a')

# ---------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, u): return a + (b - a) * u
def prog(t, a, b): return clamp((t - a) / (b - a))
def ease_out(u): return 1 - (1 - u) ** 3
def ease_in(u): return u ** 3
def ease_io(u): return u * u * (3 - 2 * u)
def ease_back(u, s=1.7):
    u -= 1; return u * u * ((s + 1) * u + s) + 1
def spring(u, freq=3.0, damp=5.0):
    return 1 - math.exp(-damp * u) * math.cos(2 * math.pi * freq * u)
def mixc(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))
def with_a(c, a): return (c[0], c[1], c[2], c[3] * a)

def _own(data, w, h):
    tmp = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(out); c.set_source_surface(tmp, 0, 0); c.paint()
    del c, tmp
    return out

def pil_to_surface(img):
    """PIL RGBA -> cairo ARGB32 (premultiplicado)."""
    arr = np.asarray(img.convert('RGBA'), dtype=np.uint16)
    a = arr[..., 3:4]
    rgb = (arr[..., :3] * a + 127) // 255
    bgra = np.concatenate([rgb[..., ::-1], a], axis=2).astype(np.uint8)
    h, w = bgra.shape[:2]
    data = bytearray(bgra.tobytes())
    return _own(data, w, h)

def surface_blur(surf, radius):
    """Desenfoca una superficie cairo (premultiplicada, se puede desenfocar canal a canal)."""
    w, h = surf.get_width(), surf.get_height()
    surf.flush()
    arr = np.ndarray((h, w, 4), np.uint8, surf.get_data()).copy()
    img = Image.frombuffer('RGBA', (w, h), arr.tobytes(), 'raw', 'RGBA', 0, 1)
    img = img.filter(ImageFilter.GaussianBlur(radius))
    data = bytearray(img.tobytes())
    return _own(data, w, h)

@functools.lru_cache(maxsize=None)
def font(name, size): return ImageFont.truetype(FONTS[name], size)

class Txt:
    pass

@functools.lru_cache(maxsize=4096)
def text_img(segments, fname, size, track=0.0, glow=0.0):
    """segments: tupla de (texto, color_hex). Devuelve Txt con superficie al doble de resolución."""
    f = font(fname, int(size * SS))
    asc, desc = f.getmetrics()
    tr = track * size * SS
    # medir
    chars = []
    x = 0.0
    for txt, col in segments:
        if tr == 0:
            chars.append((txt, col, x)); x += f.getlength(txt)
        else:
            for ch in txt:
                chars.append((ch, col, x)); x += f.getlength(ch) + tr
    if tr: x -= tr
    pad = int(8 * SS + glow * SS * 3)
    w = int(math.ceil(x)) + 2 * pad; h = asc + desc + 2 * pad
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for txt, col, cx in chars:
        d.text((pad + cx, pad + asc), txt, font=f, fill=col, anchor='ls')
    o = Txt()
    o.w, o.h, o.pad, o.asc = w, h, pad, asc
    o.tw = x / SS  # ancho de tinta en px finales
    o.surf = pil_to_surface(img)
    o.glow = None
    if glow:
        g = img.filter(ImageFilter.GaussianBlur(glow * SS))
        o.glow = pil_to_surface(g)
    return o

def draw_txt(ctx, o, x, y, anchor='c', scale=1.0, alpha=1.0, rot=0.0, glow_a=0.0):
    """anchor: 'c' centro de caja, 'l' izquierda (x) / centro vertical, 'r' derecha."""
    if alpha <= 0.001: return
    ctx.save()
    ctx.translate(x, y)
    if rot: ctx.rotate(rot)
    ctx.scale(scale / SS, scale / SS)
    if anchor == 'c': ax = o.w / 2
    elif anchor == 'l': ax = o.pad
    else: ax = o.w - o.pad
    ay = o.h / 2
    for src, a in ((o.glow, glow_a), (o.surf, 1.0)):
        if src is None or a <= 0: continue
        ctx.set_source_surface(src, -ax, -ay)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(alpha * a)
    ctx.restore()

def T(text, fname, size, color='#ffffff', track=0.0, glow=0.0):
    if isinstance(text, str): text = ((text, color),)
    return text_img(tuple(text), fname, size, track, glow)

def fit_size(segments, fname, size, maxw):
    o = T(segments, fname, size)
    return size if o.tw <= maxw else size * maxw / o.tw

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def glow_stroke(ctx, color, width, layers=((5, .06), (3, .12), (1.8, .22))):
    """Traza el path actual con halo + núcleo."""
    for mul, a in layers:
        ctx.set_source_rgba(*with_a(color, a)); ctx.set_line_width(width * mul)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*color); ctx.set_line_width(width); ctx.stroke()

def radial(ctx, x, y, r, color, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *with_a(color, a))
    g.add_color_stop_rgba(1, *with_a(color, 0))
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

# ---------------------------------------------------------------- sprites
@functools.lru_cache(maxsize=None)
def molecule_sprites(kind):
    S = 320
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    c = cairo.Context(surf); c.translate(S / 2, S / 2)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    col = GREEN if kind == 'sugar' else TURQ
    hi = hexc('#b9f5bf') if kind == 'sugar' else hexc('#d8fff7')
    radial(c, 0, 0, 150, col, 0.22)
    if kind == 'sugar':  # anillo hexagonal tipo glucosa
        R = 62
        pts = [(R * math.cos(math.pi / 6 + k * math.pi / 3), R * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
        side = [(0, 1.75), (2, 1.7), (4, 1.8), (5, 1.6)]
    else:  # anillo pentagonal tipo ácido ascórbico
        R = 56
        pts = [(R * math.cos(-math.pi / 2 + k * 2 * math.pi / 5), R * math.sin(-math.pi / 2 + k * 2 * math.pi / 5)) for k in range(5)]
        side = [(0, 1.85), (1, 1.75), (3, 1.75), (4, 1.7)]
    bonds = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    ends = []
    for i, m in side:
        e = (pts[i][0] * m, pts[i][1] * m); bonds.append((pts[i], e)); ends.append(e)
    for (a, b) in bonds:
        c.move_to(*a); c.line_to(*b)
    glow_stroke(c, col, 7, ((4, .07), (2.4, .14), (1.5, .3)))
    if kind != 'sugar':  # doble enlace
        a, b = pts[2], pts[3]
        nx, ny = (b[1] - a[1]), -(b[0] - a[0]); l = math.hypot(nx, ny); nx, ny = nx / l * 11, ny / l * 11
        c.move_to(a[0] - nx, a[1] - ny); c.line_to(b[0] - nx, b[1] - ny)
        c.set_source_rgba(*with_a(col, .8)); c.set_line_width(4); c.stroke()
    for p, r in [(p, 15) for p in pts] + [(e, 11) for e in ends]:
        radial(c, p[0], p[1], r * 2.6, col, .35)
        g = cairo.RadialGradient(p[0] - r * .35, p[1] - r * .35, 1, p[0], p[1], r)
        g.add_color_stop_rgba(0, 1, 1, 1, 1); g.add_color_stop_rgba(.45, *hi); g.add_color_stop_rgba(1, *col)
        c.set_source(g); c.arc(p[0], p[1], r, 0, 2 * math.pi); c.fill()
    surf.flush()
    levels = [surf] + [surface_blur(surf, r) for r in (3, 7, 13, 22)]
    return levels

@functools.lru_cache(maxsize=None)
def dot_sprites():
    S = 96
    out = []
    for blur in (0, 3, 8, 16):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
        radial(c, S / 2, S / 2, 30, hexc('#ffe9b0'), .5)
        c.set_source_rgba(1, .96, .85, .95); c.arc(S / 2, S / 2, 9, 0, 2 * math.pi); c.fill()
        s.flush()
        out.append(surface_blur(s, blur) if blur else s)
    return out

@functools.lru_cache(maxsize=None)
def giant_word(word, color):
    o = text_img(((word, color),), 'black', 560, 0.0, 0.0)
    img_s = o.surf
    return surface_blur(img_s, 18 * SS), o

def draw_sprite(ctx, surf, x, y, size, rot=0.0, alpha=1.0):
    sw = surf.get_width()
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(size / sw, size / sw)
    ctx.set_source_surface(surf, -sw / 2, -surf.get_height() / 2)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha); ctx.restore()

# ---------------------------------------------------------------- cámara global
def cam_drift(t, k=1.0):
    return (k * (10 * math.sin(t * 0.7) + 4 * math.sin(t * 1.9)),
            k * (8 * math.sin(t * 0.9 + 1) + 3 * math.sin(t * 2.3)))

# ---------------------------------------------------------------- fondo oscuro
def bg_dark(ctx, t, honey=0.0):
    ctx.set_source_rgba(*BG_DARK); ctx.paint()
    radial(ctx, 260 + 60 * math.sin(t * .5), 560 + 40 * math.cos(t * .4), 820, GREEN, .20)
    radial(ctx, 860 + 50 * math.cos(t * .6), 1450 + 60 * math.sin(t * .45), 760, TURQ, .14)
    if honey > 0:
        radial(ctx, 540, 960, 1150, hexc('#d98a1f'), .26 * honey)

# ---------------------------------------------------------------- escena 1: frasco
def draw_jar(ctx, t):
    # foco de estudio
    radial(ctx, 540, 1020, 760, hexc('#e8fff2'), .16)
    radial(ctx, 540, 1060, 420, hexc('#ffcf6a'), .10)
    # sombra en el piso
    ctx.save(); ctx.translate(560, 1452); ctx.scale(1, .16)
    radial(ctx, 0, 0, 380, (0, 0, 0, 1), .75); ctx.restore()
    x0, x1, y0, y1 = 330, 750, 820, 1440
    # vidrio (cuerpo)
    rrect(ctx, x0, y0, x1 - x0, y1 - y0, 70)
    ctx.set_source_rgba(1, 1, 1, .05); ctx.fill()
    # miel
    hy = 905
    ctx.save(); rrect(ctx, x0 + 14, y0 + 14, x1 - x0 - 28, y1 - y0 - 28, 58); ctx.clip()
    ctx.move_to(x0, hy)
    for i in range(0, 41):
        xx = x0 + (x1 - x0) * i / 40
        ctx.line_to(xx, hy + 6 * math.sin(i * .5 + t * 3) * .5 + 10 * math.sin(math.pi * i / 40))
    ctx.line_to(x1, y1); ctx.line_to(x0, y1); ctx.close_path()
    g = cairo.LinearGradient(0, hy, 0, y1)
    g.add_color_stop_rgba(0, *hexc('#ffd56a')); g.add_color_stop_rgba(.45, *hexc('#e8901f'))
    g.add_color_stop_rgba(1, *hexc('#94500e'))
    ctx.set_source(g); ctx.fill()
    radial(ctx, 480, 1060, 260, hexc('#fff1b0'), .45)  # luz interna
    radial(ctx, 650, 1300, 200, hexc('#ff9d2a'), .25)
    # burbujas en la miel
    for k in range(9):
        bx = 380 + (k * 47) % 330; by = 1380 - ((t * 40 + k * 97) % 460)
        ctx.set_source_rgba(1, .95, .75, .35); ctx.arc(bx, by, 4 + k % 3 * 2, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # etiqueta
    rrect(ctx, x0 + 40, 1150, x1 - x0 - 80, 150, 16)
    ctx.set_source_rgba(*hexc('#f3e6c4', .95)); ctx.fill()
    rrect(ctx, x0 + 52, 1162, x1 - x0 - 104, 126, 10)
    ctx.set_source_rgba(*DGREEN); ctx.set_line_width(3); ctx.stroke()
    draw_txt(ctx, T('MIEL', 'black', 78, '#1f4d3a', track=.12), 540, 1226)
    # reflejos del vidrio
    g = cairo.LinearGradient(x0, 0, x0 + 70, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, .0); g.add_color_stop_rgba(.4, 1, 1, 1, .38); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); rrect(ctx, x0 + 22, y0 + 60, 50, y1 - y0 - 140, 25); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .22); rrect(ctx, x1 - 52, y0 + 90, 16, 260, 8); ctx.fill()
    rrect(ctx, x0, y0, x1 - x0, y1 - y0, 70)
    ctx.set_source_rgba(.85, 1, .95, .55); ctx.set_line_width(4); ctx.stroke()
    # tapa
    rrect(ctx, 352, 742, 376, 92, 18)
    g = cairo.LinearGradient(0, 742, 0, 834)
    g.add_color_stop_rgba(0, *hexc('#2f6f53')); g.add_color_stop_rgba(1, *hexc('#163a2b'))
    ctx.set_source(g); ctx.fill()
    for k in range(1, 12):
        ctx.move_to(352 + k * 31.3, 752); ctx.line_to(352 + k * 31.3, 824)
        ctx.set_source_rgba(1, 1, 1, .08); ctx.set_line_width(3); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, .25); rrect(ctx, 366, 750, 348, 10, 5); ctx.fill()

def draw_lemon(ctx, cx, cy, r, rot):
    ctx.save(); ctx.translate(cx, cy)
    ctx.save(); ctx.translate(14, 22); radial(ctx, 0, 0, r * 1.25, (0, 0, 0, 1), .5); ctx.restore()
    radial(ctx, 0, 0, r * 1.6, hexc('#ffe45c'), .18)
    ctx.rotate(rot)
    ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgba(*hexc('#f2c41b')); ctx.fill()
    ctx.arc(0, 0, r * .9, 0, 2 * math.pi); ctx.set_source_rgba(*hexc('#fff7d6')); ctx.fill()
    n = 10
    for k in range(n):
        a0 = 2 * math.pi * k / n + .05; a1 = 2 * math.pi * (k + 1) / n - .05
        ctx.move_to(math.cos((a0 + a1) / 2) * r * .1, math.sin((a0 + a1) / 2) * r * .1)
        ctx.arc(0, 0, r * .82, a0, a1); ctx.close_path()
        g = cairo.RadialGradient(0, 0, r * .1, 0, 0, r * .82)
        g.add_color_stop_rgba(0, *hexc('#fff2a8')); g.add_color_stop_rgba(1, *hexc('#f9d53a'))
        ctx.set_source(g); ctx.fill()
        ctx.move_to(math.cos((a0 + a1) / 2) * r * .3, math.sin((a0 + a1) / 2) * r * .3)
        ctx.line_to(math.cos((a0 + a1) / 2) * r * .7, math.sin((a0 + a1) / 2) * r * .7)
        ctx.set_source_rgba(1, 1, 1, .35); ctx.set_line_width(2.5); ctx.stroke()
    for k in (1, 4, 7):
        a = 2 * math.pi * (k + .5) / n
        ctx.save(); ctx.translate(math.cos(a) * r * .38, math.sin(a) * r * .38); ctx.rotate(a); ctx.scale(1, .55)
        ctx.arc(0, 0, 9, 0, 2 * math.pi); ctx.set_source_rgba(*hexc('#fffbe8')); ctx.fill(); ctx.restore()
    ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .35); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()

def scene_jar(ctx, t):
    # cámara: leve push-in 0–1 s y zoom fuerte hacia la miel 1.0–1.95 s
    px, py = 540, 1000
    if t < 1.0:
        S = 1.0 + .07 * ease_out(t / 1.0); C = (px, py)
    else:
        u = prog(t, 1.0, 1.95)
        S = 1.07 * math.exp(math.log(16) * ease_in(u) ** .8)
        C = (px, lerp(py, 960, ease_io(u)))
    dx, dy = cam_drift(t, .6)
    ctx.save()
    ctx.translate(C[0] + dx, C[1] + dy); ctx.scale(S, S); ctx.translate(-px, -py)
    draw_jar(ctx, t)
    # el limón con paralaje (capa delantera más rápida)
    ctx.save(); ctx.translate(540, 1000); ctx.scale(1 + (S - 1) * .25 / S, 1 + (S - 1) * .25 / S); ctx.translate(-540, -1000)
    ctx.restore()
    ctx.restore()
    # limón: capa frontal, se aparta más rápido al hacer zoom
    Sl = S ** 1.15
    lx = 540 + (760 - px) * Sl + dx * 1.6 + (220 * ease_in(prog(t, 1.0, 1.7)))
    ly = C[1] + (1335 - py) * Sl + dy * 1.6
    draw_lemon(ctx, lx, ly, 165 * Sl, -.25 + t * .18)
    # destellos alrededor
    for k in range(14):
        a = k * 2.4 + t * .4; rr = 380 + 60 * math.sin(k * 1.7 + t)
        x = 540 + math.cos(a) * rr * S ** .5; y = 1080 + math.sin(a) * rr * 1.25 * S ** .5
        al = (.5 + .5 * math.sin(t * 3 + k)) * .7
        ctx.set_source_rgba(1, .93, .7, al * .6); ctx.arc(x, y, 3 + k % 3, 0, 2 * math.pi); ctx.fill()

def title_block(ctx, t):
    if t > 1.35: return
    out = ease_in(prog(t, 1.0, 1.35))
    s1 = fit_size((('¿MIEL CON LIMÓN', '#ffffff'),), 'black', 112, 960)
    l1 = T('¿MIEL CON LIMÓN', 'black', s1, '#ffffff', glow=6)
    l2 = T((('PARA LA ', '#ffffff'), ('TOS', '#3fa34d'), ('?', '#ffffff')), 'black', s1 * 1.08, glow=6)
    u1 = ease_out(prog(t, 0.0, .3)); u2 = ease_back(prog(t, .12, .45))
    y_off = -260 * out
    draw_txt(ctx, l1, 540, 300 + (1 - u1) * -50 + y_off, alpha=u1 * (1 - out), glow_a=.35)
    draw_txt(ctx, l2, 540, 430 + y_off, scale=lerp(.7, 1, u2), alpha=clamp(u2 * 1.5) * (1 - out), glow_a=.35)
    # brillo bajo "TOS"
    if u2 > 0:
        tw = l2.tw * s1 / s1
        radial(ctx, 540 + tw * .2, 430 + y_off, 160, GREEN, .22 * u2 * (1 - out))

# ---------------------------------------------------------------- escena 2: micro
def _speed(t):
    if t < 1.4: return 0.0
    if t < 2.1: return lerp(2.4, .35, ease_out(prog(t, 1.4, 2.1)))
    if t < 3.2: return .35
    return lerp(.35, 3.2, ease_in(prog(t, 3.2, 3.95)))

CAMZ = np.cumsum([_speed(i / 240) / 240 for i in range(240 * 11)])
def camz(t): return float(CAMZ[min(int(t * 240), len(CAMZ) - 1)])

RNG = np.random.default_rng(11)
MOLS = [dict(x=RNG.uniform(-900, 900), y=RNG.uniform(-1300, 1300), z=RNG.uniform(0, 6),
             kind='sugar' if RNG.random() < .62 else 'vitc', rot=RNG.uniform(0, 6.3),
             vr=RNG.uniform(-.6, .6), size=RNG.uniform(150, 230)) for _ in range(34)]
DUST = [dict(x=RNG.uniform(-1100, 1100), y=RNG.uniform(-1600, 1600), z=RNG.uniform(0, 6),
             s=RNG.uniform(.4, 1.2), ph=RNG.uniform(0, 6.3)) for _ in range(130)]
FOCUS = 1.6

def project(o, t, period=6.0, near=.28):
    d = ((o['z'] - camz(t) - near) % period) + near
    sc = 1.0 / d
    a = clamp((period - d) / 1.2) * clamp((d - near) / .25)
    return d, sc, a

def blur_level(d, nlev):
    e = abs(d - FOCUS)
    return min(nlev - 1, int(e * 2.2))

def scene_micro(ctx, t, alpha):
    ctx.push_group()
    cx, cy = 540, 960
    dx, dy = cam_drift(t, 1.0)
    # palabra gigante desenfocada "Miel"
    gw, o = giant_word('Miel', '#3fa34d')
    gs = 1.0 + .05 * t
    ctx.save(); ctx.translate(540 + dx * .3 - 20 * t, 700 + dy * .3); ctx.scale(gs / SS, gs / SS)
    ctx.set_source_surface(gw, -o.w / 2, -o.h / 2); ctx.paint_with_alpha(.30); ctx.restore()
    # objetos en profundidad (orden lejos -> cerca)
    items = []
    for m in MOLS:
        d, sc, a = project(m, t)
        items.append((d, 'm', m, sc, a))
    for p in DUST:
        d, sc, a = project(p, t)
        items.append((d, 'd', p, sc, a))
    items.sort(key=lambda it: -it[0])
    hero_out = ease_in(prog(t, 3.25, 3.8))
    for d, typ, o_, sc, a in items:
        if a <= 0.01: continue
        par = 1 + .6 * sc  # paralaje: lo cercano se mueve más
        x = cx + o_['x'] * sc * .55 + dx * par; y = cy + o_['y'] * sc * .55 + dy * par
        if typ == 'm':
            lev = molecule_sprites(o_['kind'])
            spr = lev[blur_level(d, len(lev))]
            size = o_['size'] * sc * .9
            if size > 2600: continue
            draw_sprite(ctx, spr, x, y, size, o_['rot'] + o_['vr'] * t, a * (.55 + .45 * clamp(1.4 / d)))
        else:
            lev = dot_sprites()
            spr = lev[min(3, int(abs(d - FOCUS) * 2.5))]
            fl = .6 + .4 * math.sin(t * 2 + o_['ph'])
            draw_sprite(ctx, spr, x + 12 * math.sin(t + o_['ph']), y - 20 * t, 70 * sc * o_['s'], 0, a * fl * .8)
    # moléculas protagonistas (en foco) + etiquetas
    lab_a = clamp(prog(t, 1.95, 2.25)) * (1 - hero_out)
    for kind, hx, hy, size, lab, lab_t, side in (
            ('sugar', 400, 1010, 300, 'AZÚCARES NATURALES', 1.95, 1),
            ('vitc', 720, 1330, 230, 'VITAMINA C · LIMÓN', 2.55, -1)):
        e = ease_out(prog(t, 1.55, 2.2))
        grow = 1 + .06 * (t - 2) + 2.5 * ease_in(prog(t, 3.25, 3.8))
        ox = (hx - 540) * (grow - 1) * 1.3; oy = (hy - 960) * (grow - 1) * 1.3
        X = hx + ox + dx * 1.3 + 8 * math.sin(t * 1.3 + hx); Y = hy + oy + dy * 1.3 + 10 * math.cos(t * 1.1 + hy)
        ha = e * (1 - hero_out)
        lev = molecule_sprites(kind)
        draw_sprite(ctx, lev[0], X, Y, size * grow * lerp(.6, 1, e), .3 * t + hx, ha)
        # etiqueta con línea fina
        u = ease_out(prog(t, lab_t, lab_t + .35)) * (1 - hero_out)
        if u > 0:
            col = GREEN if kind == 'sugar' else TURQ
            sx, sy = X + side * size * .28, Y - size * .28 if side > 0 else Y + size * .22
            if side > 0:
                ex, ey = 640, 790; hx2 = 1000
            else:
                ex, ey = 560, 1530; hx2 = 1010
            ctx.set_line_width(2.2); ctx.set_source_rgba(*with_a(col, u))
            ctx.move_to(sx, sy)
            mx = lerp(sx, ex, clamp(u * 2)); my = lerp(sy, ey, clamp(u * 2))
            ctx.line_to(mx, my)
            if u > .5: ctx.line_to(lerp(ex, hx2, clamp((u - .5) * 2)), ey)
            ctx.stroke()
            ctx.arc(sx, sy, 7, 0, 2 * math.pi); ctx.set_source_rgba(*with_a(col, u)); ctx.fill()
            radial(ctx, sx, sy, 30, col, .5 * u)
            lt = T(lab, 'bold', 34, '#ffffff', track=.08, glow=5)
            ta = clamp((u - .45) * 2.2)
            draw_txt(ctx, lt, 1010, ey - 34, anchor='r', alpha=ta, glow_a=.25)
            sub = 'DE LA MIEL' if kind == 'sugar' else 'ANTIOXIDANTE'
            draw_txt(ctx, T(sub, 'med', 22, '#9fd8c8' if kind != 'sugar' else '#9fd9a6', track=.18), 1010, ey + 28, anchor='r', alpha=ta * .9)
    # vetas de velocidad al entrar
    sp = _speed(t)
    if sp > 1.0:
        k = clamp((sp - 1) / 2)
        for i in range(36):
            a = i * 2.39996
            r0 = (i * 53 + t * 2900) % 1300 + 80
            ctx.move_to(cx + math.cos(a) * r0, cy + math.sin(a) * r0)
            ctx.line_to(cx + math.cos(a) * (r0 + 90 * k + 40), cy + math.sin(a) * (r0 + 90 * k + 40))
            ctx.set_source_rgba(1, .9, .7, .25 * k); ctx.set_line_width(2); ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

# ---------------------------------------------------------------- escena 3: garganta
def Lw(y): return 300 + 70 * math.sin(y * .0035 + .5) + 22 * math.sin(y * .011)
def Rw(y): return 790 + 70 * math.sin(y * .0035 + 2.0) + 22 * math.sin(y * .009 + 1)
SPOTS = [(-1, 560), (1, 700), (-1, 1040), (1, 1180), (-1, 1420), (1, 1560), (-1, 300), (1, 360)]

def scene_throat(ctx, t, alpha):
    ctx.push_group()
    u_in = ease_out(prog(t, 3.5, 4.2))
    S = lerp(.55, 1.0, u_in) * (1 + .05 * prog(t, 4.2, 5.6))
    dx, dy = cam_drift(t, 1.0)
    # palabra gigante "Tos"
    gw, o = giant_word('Tos', '#7fd3c4')
    ctx.save(); ctx.translate(540 + dx * .3 + 15 * (t - 4), 1150 + dy * .3); ctx.scale(1.15 / SS, 1.15 / SS)
    ctx.set_source_surface(gw, -o.w / 2, -o.h / 2); ctx.paint_with_alpha(.26); ctx.restore()
    ctx.save(); ctx.translate(540 + dx, 960 + dy); ctx.scale(S, S); ctx.translate(-540, -960)
    ys = list(range(-400, 2401, 20))
    # lumen (interior): brillo turquesa tenue
    radial(ctx, 545, 960, 520, TURQ, .10)
    for side in (-1, 1):
        f = Lw if side < 0 else Rw
        edge = [(f(y), y) for y in ys]
        far = -300 if side < 0 else 1380
        ctx.move_to(far, -400)
        for p in edge: ctx.line_to(*p)
        ctx.line_to(far, 2400); ctx.close_path()
        g = cairo.LinearGradient(far, 0, (Lw(960) if side < 0 else Rw(960)), 0)
        g.add_color_stop_rgba(0, *hexc('#3a1a1f')); g.add_color_stop_rgba(.65, *hexc('#a4505a'))
        g.add_color_stop_rgba(1, *hexc('#e58f8a'))
        ctx.set_source(g); ctx.fill()
        # estrías del tejido
        for k, off in enumerate((38, 80, 130, 190)):
            ctx.move_to(edge[0][0] - side * off, edge[0][1])
            for (x, y) in edge[1:]: ctx.line_to(x - side * off, y)
            ctx.set_source_rgba(1, .8, .78, .10 - k * .018); ctx.set_line_width(5 - k); ctx.stroke()
        # borde
        ctx.move_to(*edge[0])
        for p in edge[1:]: ctx.line_to(*p)
        ctx.set_source_rgba(*hexc('#ffc4b6', .8)); ctx.set_line_width(4); ctx.stroke()
    # recubrimiento de miel que baja
    yc = lerp(-400, 2300, ease_io(prog(t, 3.85, 5.15)))
    for side in (-1, 1):
        f = Lw if side < 0 else Rw
        pts = [(f(y) - side * 12, y) for y in ys if y <= yc]
        if len(pts) > 1:
            ctx.move_to(*pts[0])
            for p in pts[1:]: ctx.line_to(*p)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            glow_stroke(ctx, hexc('#f6b02c'), 22, ((3.2, .10), (2.0, .2), (1.4, .35)))
            ctx.move_to(pts[0][0] - side * 4, pts[0][1])
            for p in pts[1:]: ctx.line_to(p[0] - side * 4, p[1])
            ctx.set_source_rgba(1, .95, .7, .85); ctx.set_line_width(4); ctx.stroke()
            # gota en el frente
            gx, gy = pts[-1]
            radial(ctx, gx, gy + 10, 60, hexc('#ffd36b'), .6)
            ctx.arc(gx, gy + 14, 16, 0, 2 * math.pi); ctx.set_source_rgba(*hexc('#ffcd55')); ctx.fill()
    # zonas irritadas: pulsan y se calman al quedar cubiertas
    for i, (side, y) in enumerate(SPOTS):
        f = Lw if side < 0 else Rw
        x = f(y) + side * 30
        cover = clamp((yc - y) / 220)
        pulse = .5 + .5 * math.sin(t * 9 + i * 1.3)
        a = (1 - cover * .85) * (.55 + .45 * pulse)
        col = mixc(hexc('#ff7a4d'), hexc('#ffd36b'), cover)
        radial(ctx, x, y, 70 + 15 * pulse, col, .55 * a)
        for k in range(5):
            ang = k * 1.256 + t * .5
            ctx.move_to(x + math.cos(ang) * 12, y + math.sin(ang) * 12)
            ctx.line_to(x + math.cos(ang) * (26 + 10 * pulse * (1 - cover)), y + math.sin(ang) * (26 + 10 * pulse * (1 - cover)))
            ctx.set_source_rgba(*with_a(col, a)); ctx.set_line_width(3); ctx.stroke()
    # gotitas de miel cayendo por el centro
    for k in range(16):
        y = (k * 137 + (t - 3.8) * 700) % 2300 - 250
        x = 545 + 120 * math.sin(k * 2.1) + 10 * math.sin(t * 2 + k)
        if (t - 3.8) * 700 + k * 137 < 2300 and t > 3.8:
            radial(ctx, x, y, 20, hexc('#ffd36b'), .55); ctx.arc(x, y, 5, 0, 2 * math.pi)
            ctx.set_source_rgba(1, .9, .6, .9); ctx.fill()
    anchor = (Lw(880) + 14, 880)
    ctx.restore()
    # llamada "CAPA PROTECTORA" (coordenadas de pantalla)
    u = ease_out(prog(t, 4.35, 4.75))
    if u > 0:
        ax = 540 + dx + (anchor[0] - 540) * S; ay = 960 + dy + (anchor[1] - 960) * S
        ex, ey = 560, 700
        ctx.set_source_rgba(*with_a(hexc('#ffd36b'), u)); ctx.set_line_width(2.2)
        ctx.move_to(ax, ay); ctx.line_to(lerp(ax, ex, clamp(u * 2)), lerp(ay, ey, clamp(u * 2)))
        if u > .5: ctx.line_to(lerp(ex, 1000, clamp((u - .5) * 2)), ey)
        ctx.stroke()
        radial(ctx, ax, ay, 34, hexc('#ffd36b'), .7 * u)
        ctx.arc(ax, ay, 7, 0, 2 * math.pi); ctx.set_source_rgba(1, .95, .8, u); ctx.fill()
        ta = clamp((u - .45) * 2.2)
        lt = T('CAPA PROTECTORA', 'bold', 40, '#ffffff', track=.08, glow=6)
        rrect(ctx, 1010 - lt.tw - 28, ey - 84, lt.tw + 40, 64, 14)
        ctx.set_source_rgba(*with_a(BG_DARK, .72 * ta)); ctx.fill()
        draw_txt(ctx, lt, 1000, ey - 52, anchor='r', alpha=ta, glow_a=.3)
        st = T('LA MIEL CUBRE LA ZONA IRRITADA', 'med', 21, '#ffe1a6', track=.14)
        rrect(ctx, 1010 - st.tw - 22, ey + 10, st.tw + 32, 38, 10)
        ctx.set_source_rgba(*with_a(BG_DARK, .72 * ta)); ctx.fill()
        draw_txt(ctx, st, 1000, ey + 28, anchor='r', alpha=ta)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

# ---------------------------------------------------------------- modo claro
def draw_flask(ctx, x, y, s, kind, col):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.set_line_width(3 / s); ctx.set_source_rgba(*col)
    if kind == 0:  # erlenmeyer
        ctx.move_to(-14, -60); ctx.line_to(-14, -18); ctx.line_to(-46, 50); ctx.line_to(46, 50)
        ctx.line_to(14, -18); ctx.line_to(14, -60); ctx.stroke()
        ctx.move_to(-30, 18); ctx.line_to(30, 18); ctx.stroke()
    elif kind == 1:  # balón
        ctx.arc(0, 20, 40, -math.pi / 2 + .35, 1.5 * math.pi - .35); ctx.stroke()
        ctx.move_to(-13, -18); ctx.line_to(-13, -62); ctx.move_to(13, -18); ctx.line_to(13, -62); ctx.stroke()
    else:  # tubo
        ctx.move_to(-12, -60); ctx.line_to(-12, 40); ctx.arc_negative(0, 40, 12, math.pi, 0); ctx.line_to(12, -60); ctx.stroke()
        ctx.move_to(-12, 0); ctx.line_to(12, 0); ctx.stroke()
    ctx.restore()

FLASKS = [(RNG.uniform(60, 1020), RNG.uniform(120, 1850), RNG.uniform(1.0, 2.2), int(RNG.integers(0, 3)),
           RNG.uniform(.4, 1.0), RNG.uniform(-.3, .3)) for _ in range(16)]

def bg_light(ctx, t):
    ctx.set_source_rgba(*BG_LIGHT); ctx.paint()
    radial(ctx, 540, 900, 900, (1, 1, 1, 1), .7)
    radial(ctx, 1000, 200, 600, hexc('#cfe9c9'), .5)
    radial(ctx, 80, 1700, 600, hexc('#d6efe9'), .5)
    for (x, y, s, k, depth, rot) in FLASKS:
        px = x - (t - 5.5) * 30 * depth
        py = y - (t - 5.5) * 18 * depth
        draw_flask(ctx, px, py, s, k, with_a(GREEN, .07 + .06 * depth))
    # rejilla de puntos tenue
    ctx.set_source_rgba(*with_a(DGREEN, .05))
    off = (t * 12) % 60
    for yy in range(0, H + 60, 60):
        for xx in range(0, W + 60, 60):
            ctx.rectangle(xx - off, yy - off * .5, 3, 3)
    ctx.fill()

CARD_W, CARD_H = 920, 660
CARD_C = (540, 905)

def card_transform(t):
    u = prog(t, 5.7, 6.2)
    if t < 6.2:
        e = ease_out(u)
        y = lerp(CARD_C[1] + 620, CARD_C[1], e); rot = lerp(-.24, -.05, e); sc = lerp(.86, .98, e)
    else:
        v = prog(t, 6.2, 6.6)
        sp = spring(v, 2.0, 6.0)
        y = CARD_C[1]; rot = lerp(-.05, 0, sp); sc = lerp(.98, 1.0, sp) + .045 * math.sin(math.pi * clamp(v * 2.2)) * (1 - v)
    out = ease_in(prog(t, 8.0, 8.35))
    y -= 700 * out
    return CARD_C[0], y, rot, sc, 1 - out

def scene_light(ctx, t):
    """Escenas 5.7–10 s sobre fondo claro (se usa también durante el barrido)."""
    lb = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    bg_light(cairo.Context(lb), t)
    ctx.set_source_surface(lb, 0, 0); ctx.paint()
    if t < 8.4:
        cx, cy, rot, sc, ca = card_transform(t)
        if ca > 0 and t >= 5.7:
            draw_card(ctx, t, lb, cx, cy, rot, sc, ca)
        draw_warning(ctx, t)
    draw_phrase(ctx, t)

def card_path(ctx, cx, cy, rot, sc):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(sc, sc)
    rrect(ctx, -CARD_W / 2, -CARD_H / 2, CARD_W, CARD_H, 44)
    ctx.restore()

def draw_card(ctx, t, lb, cx, cy, rot, sc, ca):
    # sombra suave
    for k in range(8):
        ctx.save(); ctx.translate(cx, cy + 30); ctx.rotate(rot); ctx.scale(sc, sc)
        g = 6 * k
        rrect(ctx, -CARD_W / 2 - g, -CARD_H / 2 - g + 10, CARD_W + 2 * g, CARD_H + 2 * g, 44 + g)
        ctx.restore()
        ctx.set_source_rgba(*with_a(DGREEN, .022 * ca)); ctx.fill()
    # vidrio esmerilado: fondo desenfocado recortado
    y0 = int(clamp(cy - 620, 0, H)); y1 = int(clamp(cy + 620, 0, H))
    if y1 - y0 > 10:
        crop = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, y1 - y0)
        c2 = cairo.Context(crop); c2.set_source_surface(lb, 0, -y0); c2.paint()
        bl = surface_blur(crop, 22)
        card_path(ctx, cx, cy, rot, sc)
        ctx.save(); ctx.clip()
        ctx.set_source_surface(bl, 0, y0); ctx.paint_with_alpha(ca)
        g = cairo.LinearGradient(0, cy - CARD_H / 2, 0, cy + CARD_H / 2)
        g.add_color_stop_rgba(0, 1, 1, 1, .78 * ca); g.add_color_stop_rgba(1, 1, 1, 1, .52 * ca)
        ctx.set_source(g); ctx.paint()
        ctx.restore()
    card_path(ctx, cx, cy, rot, sc)
    ctx.set_source_rgba(*with_a(GREEN, .9 * ca)); ctx.set_line_width(2.5); ctx.stroke()
    # contenido (coordenadas locales de la tarjeta)
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(sc, sc)
    L = -CARD_W / 2 + 60
    # brillo de vidrio
    g = cairo.LinearGradient(-CARD_W / 2, -CARD_H / 2, 0, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, .55 * ca); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.save(); rrect(ctx, -CARD_W / 2 + 3, -CARD_H / 2 + 3, CARD_W - 6, 120, 40); ctx.set_source(g); ctx.fill(); ctx.restore()
    a1 = ca * clamp(prog(t, 6.05, 6.3))
    # cabecera
    ctx.arc(L + 12, -CARD_H / 2 + 92, 12, 0, 2 * math.pi); ctx.set_source_rgba(*with_a(GREEN, a1)); ctx.fill()
    radial(ctx, L + 12, -CARD_H / 2 + 92, 34, GREEN, .35 * a1)
    draw_txt(ctx, T('Revisión Cochrane · 2018', 'semi', 42, '#1f4d3a'), L + 42, -CARD_H / 2 + 92, anchor='l', alpha=a1)
    ctx.move_to(L, -CARD_H / 2 + 150); ctx.line_to(L + (CARD_W - 120) * ease_out(prog(t, 6.1, 6.5)), -CARD_H / 2 + 150)
    ctx.set_source_rgba(*with_a(GREEN, .35 * ca)); ctx.set_line_width(2); ctx.stroke()
    lines = [(('La miel puede ', '#10241a'), ('aliviar', '#2f8a3c')),
             (('la tos', '#2f8a3c'), (' en niños mejor', '#10241a')),
             (('que no tomar nada', '#10241a'),)]
    for i, seg in enumerate(lines):
        u = ease_out(prog(t, 6.2 + i * .12, 6.55 + i * .12))
        draw_txt(ctx, T(seg, 'bold', 62), L, -CARD_H / 2 + 230 + i * 80 + (1 - u) * 24, anchor='l', alpha=ca * u)
    # barra con contador
    ub = ease_io(prog(t, 6.45, 7.45))
    ab = ca * clamp(prog(t, 6.35, 6.6))
    by = CARD_H / 2 - 110
    draw_txt(ctx, T('NIÑOS EN LOS ESTUDIOS', 'semi', 25, '#5b6e63', track=.14), L, by - 52, anchor='l', alpha=ab)
    n = int(round(899 * ub))
    draw_txt(ctx, T(f'{n:03d}', 'mono', 50, '#1f4d3a'), CARD_W / 2 - 60, by - 56, anchor='r', alpha=ab)
    bw = CARD_W - 120
    rrect(ctx, L, by, bw, 18, 9); ctx.set_source_rgba(*with_a(DGREEN, .12 * ab)); ctx.fill()
    if ub > 0:
        rrect(ctx, L, by, max(18, bw * ub), 18, 9)
        g = cairo.LinearGradient(L, 0, L + bw, 0)
        g.add_color_stop_rgba(0, *with_a(TURQ, ab)); g.add_color_stop_rgba(1, *with_a(GREEN, ab))
        ctx.set_source(g); ctx.fill()
        radial(ctx, L + bw * ub - 6, by + 9, 40, GREEN, .5 * ab)
        ctx.arc(L + bw * ub - 9, by + 9, 7, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, ab); ctx.fill()
    for k in range(1, 10):
        ctx.move_to(L + bw * k / 10, by + 26); ctx.line_to(L + bw * k / 10, by + 34)
        ctx.set_source_rgba(*with_a(DGREEN, .25 * ab)); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()

def draw_warning(ctx, t):
    u = prog(t, 6.95, 7.2)
    if u <= 0: return
    out = ease_in(prog(t, 8.0, 8.3))
    a = ease_out(u) * (1 - out)
    shake = 7 * math.sin(t * 70) * (1 - prog(t, 7.0, 7.35)) if t < 7.35 else 0
    y = 1335 - 400 * out
    tx = T('No dar miel a menores de 1 año', 'semi', 40, '#e5482f', glow=8)
    w = tx.tw + 110
    x0 = 540 - w / 2 + shake
    pulse = .5 + .5 * math.sin(t * 6)
    radial(ctx, 540 + shake, y, w * .6, RED, (.10 + .08 * pulse) * a)
    rrect(ctx, x0, y - 40, w, 80, 40)
    ctx.set_source_rgba(*with_a(hexc('#fff3f0'), .9 * a)); ctx.fill_preserve()
    ctx.set_source_rgba(*with_a(RED, a)); ctx.set_line_width(2.5); ctx.stroke()
    # icono de advertencia
    ix, iy = x0 + 46, y + 2
    ctx.move_to(ix, iy - 19); ctx.line_to(ix + 20, iy + 16); ctx.line_to(ix - 20, iy + 16); ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*with_a(RED, a)); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(3.5)
    ctx.move_to(ix, iy - 7); ctx.line_to(ix, iy + 4); ctx.stroke()
    ctx.arc(ix, iy + 10, 2.4, 0, 2 * math.pi); ctx.fill()
    draw_txt(ctx, tx, x0 + 80, y, anchor='l', alpha=a, glow_a=.35 + .25 * pulse)

def draw_phrase(ctx, t):
    if t < 8.05: return
    l1 = T('No cura la tos', 'light', 88, '#111111')
    s2 = fit_size((('pero sí la calma.', '#3fa34d'),), 'xbold', 132, 960)
    l2 = T('pero sí la calma.', 'xbold', s2, '#3fa34d', glow=10)
    u1 = ease_out(prog(t, 8.05, 8.4))
    draw_txt(ctx, l1, 540, 650 + (1 - u1) * 30, alpha=u1)
    u2 = prog(t, 8.3, 8.6)
    if u2 > 0:
        sc = lerp(1.35, 1.0, ease_back(u2, 2.2)) if u2 < 1 else 1.0
        # franja de resaltado
        hw = l2.tw * ease_out(prog(t, 8.5, 8.9))
        rrect(ctx, 540 - l2.tw / 2 - 10, 812, hw + 20, 52, 12)
        ctx.set_source_rgba(*with_a(GREEN, .14)); ctx.fill()
        draw_txt(ctx, l2, 540, 800, scale=sc, alpha=clamp(u2 * 2), glow_a=.35)

# ---------------------------------------------------------------- HUD
def meter_value(t):
    if t < 5.6:
        e = ease_out(prog(t, 0, .6))
        return .5 + e * (.055 * math.sin(t * 7.3) + .03 * math.sin(t * 13.7) + .015 * math.sin(t * 23))
    if t < 8.4:
        u = ease_io(prog(t, 5.8, 7.6))
        wob = (1 - u) * .03 * math.sin(t * 9) + .01 * math.sin(t * 17)
        return lerp(.5, .58, u) + wob
    u = prog(t, 8.4, 9.2)
    return .58 + (.66 - .58) * spring(u, 2.2, 4.5) + .004 * math.sin(t * 20)

def meter_layout(t):
    home = (250, 1655); big = (540, 1260)
    if t < 8.45 or t > 9.85: return home, 1.0
    if t < 8.75: u = ease_out(prog(t, 8.45, 8.75))
    elif t < 9.4: u = 1.0
    else: u = 1 - ease_io(prog(t, 9.4, 9.85))
    return (lerp(home[0], big[0], u), lerp(home[1], big[1], u)), lerp(1, 1.85, u)

def draw_meter(ctx, t, light):
    (mx, my), sc = meter_layout(t)
    v = meter_value(t)
    ctx.save(); ctx.translate(mx, my); ctx.scale(sc, sc)
    # panel
    if sc > 1.01:
        radial(ctx, 0, -40, 420, mixc(TURQ, GREEN, light), .18 * (sc - 1) / .85)
    rrect(ctx, -212, -192, 424, 330, 30)
    ctx.set_source_rgba(*mixc((.04, .1, .08, .78), (1, 1, 1, .86), light)); ctx.fill_preserve()
    ctx.set_source_rgba(*with_a(mixc(TURQ, GREEN, light), .55)); ctx.set_line_width(2); ctx.stroke()
    R = 150
    # arco de color mito -> verdad
    nseg = 60
    for k in range(nseg):
        a0 = math.pi + math.pi * k / nseg; a1 = math.pi + math.pi * (k + 1) / nseg + .005
        u = k / (nseg - 1)
        col = mixc(RED, AMBER, u * 2) if u < .5 else mixc(AMBER, GREEN, (u - .5) * 2)
        ctx.arc(0, 0, R, a0, a1); ctx.set_source_rgba(*with_a(col, .9)); ctx.set_line_width(9); ctx.stroke()
    # marcas finas
    tick_col = mixc((.85, .95, .9, 1), DGREEN, light)
    for k in range(41):
        a = math.pi + math.pi * k / 40
        r0 = R - 20 if k % 5 == 0 else R - 13
        ctx.move_to(math.cos(a) * r0, math.sin(a) * r0); ctx.line_to(math.cos(a) * (R - 7), math.sin(a) * (R - 7))
        ctx.set_source_rgba(*with_a(tick_col, .8 if k % 5 == 0 else .4)); ctx.set_line_width(2 if k % 5 == 0 else 1.2)
        ctx.stroke()
    # aguja con brillo
    a = math.pi + math.pi * clamp(v)
    needle = mixc((1, 1, 1, 1), INK, light)
    tip = (math.cos(a) * (R - 26), math.sin(a) * (R - 26))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-math.cos(a) * 18, -math.sin(a) * 18); ctx.line_to(*tip)
    glow_stroke(ctx, needle, 4.5, ((4, .06), (2.4, .12)))
    radial(ctx, tip[0], tip[1], 26, mixc(TURQ, GREEN, light), .6)
    radial(ctx, 0, 0, 34, mixc(TURQ, GREEN, light), .35)
    ctx.arc(0, 0, 13, 0, 2 * math.pi); ctx.set_source_rgba(*needle); ctx.fill()
    ctx.arc(0, 0, 5, 0, 2 * math.pi); ctx.set_source_rgba(*mixc(TURQ, GREEN, light)); ctx.fill()
    # etiquetas
    draw_txt(ctx, T('MITO', 'xbold', 27, '#e5482f', track=.1), -150, 34)
    draw_txt(ctx, T('VERDAD', 'xbold', 27, '#3fa34d', track=.1), 145, 34)
    if t < 5.6:
        ro = T('¿MITO O VERDAD?', 'bold', 26, '#cfe5dc' if light < .5 else '#1f4d3a', track=.08); rc = None
    elif t < 8.45:
        dots = '.' * (int(t * 4) % 4)
        ro = T('ANALIZANDO' + dots.ljust(3), 'bold', 26, '#1f4d3a', track=.08); rc = None
    else:
        ro = T('VERDAD A MEDIAS', 'black', 31, '#c88a0e', track=.06, glow=6); rc = 1
    pop = 1.0
    if t >= 8.45: pop = 1 + .25 * math.exp(-(t - 8.45) * 8)
    draw_txt(ctx, ro, 0, 92, scale=pop, glow_a=.45 if rc else 0)
    ctx.restore()
    # onda expansiva en el veredicto
    if 8.58 < t < 9.3:
        u = prog(t, 8.58, 9.3)
        ctx.arc(mx, my, 120 + 520 * ease_out(u), 0, 2 * math.pi)
        ctx.set_source_rgba(*with_a(AMBER, .5 * (1 - u))); ctx.set_line_width(6 * (1 - u) + 1); ctx.stroke()

CORNERS = [
    (0.0, ('REMEDIO\nBAJO\nLA LUPA', 'CASO\nN.º 001\nTOS', 'MUESTRA\nMIEL\n+ LIMÓN', 'LA CIENCIA\nDEL\nREMEDIO')),
    (1.0, ('VIAJE\nAL\nCUERPO', 'ESCALA\nMOLECULAR\nx 10 000', 'AZÚCARES\n+\nVITAMINA C', 'ENFOQUE\nPROFUNDIDAD\nACTIVA')),
    (3.5, ('VIAJE\nAL\nCUERPO', 'ZONA\nGARGANTA\nIRRITADA', 'CAPA\nDE\nMIEL', 'PROTECCIÓN\nEN\nCURSO')),
    (5.6, ('LO QUE DICE\nLA\nCIENCIA', 'FUENTE\nCOCHRANE\n2018', 'EVIDENCIA\nEN\nNIÑOS', 'MENORES\nDE 1 AÑO\nSIN MIEL')),
    (8.0, ('VEREDICTO\nFINAL\n—', 'ALIVIA\nPERO\nNO CURA', 'VERDAD\nA\nMEDIAS', 'LA CIENCIA\nDEL\nREMEDIO')),
]

def draw_corners(ctx, t, light):
    idx = max(i for i, (st, _) in enumerate(CORNERS) if t >= st)
    st, texts = CORNERS[idx]
    a = clamp((t - st) / .25) if idx > 0 else clamp(t / .3)
    if idx + 1 < len(CORNERS): a *= clamp((CORNERS[idx + 1][0] - t) / .12)
    col = '#7d9389' if light < .5 else '#7f8f86'
    pos = [(42, 44, 'l'), (900, 44, 'r'), (42, 1828, 'l'), (1038, 1828, 'r')]
    for (x, y, an), txt in zip(pos, texts):
        for li, line in enumerate(txt.split('\n')):
            o = T(line, 'semi', 19, col, track=.16)
            draw_txt(ctx, o, x + (1 - a) * (-14 if an == 'l' else 14), y + li * 25, anchor=an, alpha=a * .95)

@functools.lru_cache(maxsize=None)
def logo_surface():
    """Logo recreado: frasco de laboratorio con hoja verde, estilo plano."""
    S = 220
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
    c.translate(S / 2, S / 2)
    c.arc(0, 0, 104, 0, 2 * math.pi); c.set_source_rgba(*hexc('#f3f8ef')); c.fill()
    c.arc(0, 0, 104, 0, 2 * math.pi); c.set_source_rgba(*GREEN); c.set_line_width(6); c.stroke()
    # frasco
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    def flask():
        c.move_to(-16, -58); c.line_to(-16, -16); c.line_to(-52, 50); c.line_to(52, 50); c.line_to(16, -16); c.line_to(16, -58)
    # líquido
    c.save(); flask(); c.close_path(); c.clip()
    c.rectangle(-60, 12, 120, 40); c.set_source_rgba(*GREEN); c.fill(); c.restore()
    flask(); c.set_source_rgba(*DGREEN); c.set_line_width(9); c.stroke()
    c.move_to(-24, -58); c.line_to(24, -58); c.stroke()
    # hoja
    c.save(); c.translate(22, -64); c.rotate(-.6)
    c.move_to(0, 0); c.curve_to(10, -30, 40, -34, 52, -30); c.curve_to(46, -6, 22, 8, 0, 0); c.close_path()
    c.set_source_rgba(*GREEN); c.fill()
    c.move_to(4, -3); c.curve_to(18, -14, 32, -22, 46, -28); c.set_source_rgba(*DGREEN); c.set_line_width(3.5); c.stroke()
    c.restore()
    s.flush()
    return s

def draw_logo(ctx):
    s = logo_surface(); size = 96
    ctx.save(); ctx.translate(986, 92); ctx.scale(size / 220, size / 220)
    ctx.set_source_surface(s, -110, -110); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
    ctx.restore()

def draw_progress(ctx, t):
    p = t / DUR
    ctx.rectangle(0, 0, W, 7); ctx.set_source_rgba(1, 1, 1, .08); ctx.fill()
    ctx.rectangle(0, 0, W * p, 7); ctx.set_source_rgba(*GREEN); ctx.fill()
    radial(ctx, W * p, 3, 34, GREEN, .7)

def vignette(ctx, light):
    g = cairo.RadialGradient(540, 960, 520, 540, 960, 1250)
    c = mixc((0, 0, 0, 1), DGREEN, light)
    g.add_color_stop_rgba(0, *with_a(c, 0)); g.add_color_stop_rgba(1, *with_a(c, lerp(.62, .16, light)))
    ctx.set_source(g); ctx.paint()

# ---------------------------------------------------------------- fotograma
def render(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    light = ease_io(prog(t, 5.5, 5.7))
    if t < 5.72:
        honey = clamp(prog(t, 1.3, 1.8)) * (1 - prog(t, 3.4, 4.0))
        bg_dark(ctx, t, honey)
        if t < 1.98:
            ja = 1 - ease_io(prog(t, 1.5, 1.95))
            ctx.push_group(); scene_jar(ctx, t); ctx.pop_group_to_source(); ctx.paint_with_alpha(ja)
        if 1.4 < t < 4.15:
            scene_micro(ctx, t, ease_io(prog(t, 1.45, 1.9)) * (1 - ease_io(prog(t, 3.65, 4.1))))
        if t > 3.5:
            scene_throat(ctx, t, ease_io(prog(t, 3.55, 3.95)))
        title_block(ctx, t)
    if t >= 5.5:
        # barrido diagonal hacia el modo claro
        k = lerp(-700, 2300, ease_io(prog(t, 5.5, 5.7)))
        ctx.save()
        if t < 5.7:
            ctx.move_to(-10, -10); ctx.line_to(k + 600, -10); ctx.line_to(k - 400, H + 10); ctx.line_to(-10, H + 10)
            ctx.close_path(); ctx.clip()
        scene_light(ctx, t)
        ctx.restore()
        if t < 5.7:
            ctx.move_to(k + 600, -10); ctx.line_to(k - 400, H + 10)
            glow_stroke(ctx, (1, 1, 1, 1), 6, ((14, .08), (6, .2), (2.5, .5)))
    vignette(ctx, light)
    # destello
    fl = math.exp(-((t - 5.6) / .07) ** 2) * .55
    if fl > .01:
        ctx.set_source_rgba(1, 1, 1, fl); ctx.paint()
    draw_progress(ctx, t)
    draw_corners(ctx, t, light)
    draw_logo(ctx)
    draw_meter(ctx, t, light)
    surf.flush()
    return surf

def frame_bytes(i):
    s = render(i / FPS)
    return bytes(s.get_data())

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'preview':
        outdir = os.environ.get('OUT', '.')
        for a in sys.argv[2:]:
            tt = float(a)
            render(tt).write_to_png(os.path.join(outdir, f'f_{tt:05.2f}.png'))
    elif mode == 'render':
        out, audio = sys.argv[2], sys.argv[3]
        from multiprocessing import Pool
        cmd = ['ffmpeg', '-y', '-loglevel', 'error',
               '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-i', audio,
               '-map', '0:v', '-map', '1:a',
               '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
               '-t', f'{DUR:.3f}', '-movflags', '+faststart', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for k, b in enumerate(pool.imap(frame_bytes, range(NF), chunksize=2)):
                p.stdin.write(b)
                if k % 24 == 0: print('frame', k, flush=True)
        p.stdin.close(); p.wait()
        print('done', p.returncode)
