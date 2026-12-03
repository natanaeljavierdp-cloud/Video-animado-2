#!/usr/bin/env python3
"""La Ciencia del Remedio — "¿El vinagre QUEMA grasa?"
Infografía médica 2D (pycairo + Pillow + numpy) renderizada en paralelo y codificada con ffmpeg.
Uso: python3 render.py --audio voz.mp3 --logo logo.png --outro cierre.mp4 --out final.mp4
"""
import argparse, json, math, os, random, subprocess, sys, contextlib
from functools import lru_cache
from multiprocessing import Pool

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24

# ---------------------------------------------------------------- paleta
def hx(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

BG = '#f3f8ef'; GREEN = '#3fa34d'; DARK = '#1f4d3a'; TURQ = '#7fd3c4'; RED = '#e5482f'
AMBER = '#e8a33a'; AMBER_L = '#f7c96a'; INK = '#111111'; GREY = '#9aa79f'; WHITE = '#ffffff'

# ---------------------------------------------------------------- tiempos
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
AUDIO_DUR = 48.588
N_FRAMES = int(math.ceil(AUDIO_DUR * FPS))
TOTAL = N_FRAMES / FPS
CUTS = [0.0, 7.7, 12.9, 19.9, 27.8, 38.6, 43.0, TOTAL]
TW = 0.32  # media duración de cada transición

# ---------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, u): return a + (b - a) * u
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def ease_out(u): u = clamp(u); return 1 - (1 - u) ** 3
def ease_io(u): u = clamp(u); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def back(u, s=1.7):
    u = clamp(u); u -= 1; return u * u * ((s + 1) * u + s) + 1
def ap(t, t0, d=0.45): return clamp((t - t0) / d)
def mix_col(c1, c2, u):
    a, b = hx(c1), hx(c2); return tuple(lerp(a[i], b[i], u) for i in range(4))

FONT_FILES = {
    'black': '/usr/share/fonts/opentype/inter/Inter-Black.otf',
    'xbold': '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',
    'bold': '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
    'semi': '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',
}

@lru_cache(maxsize=None)
def font(name, size): return ImageFont.truetype(FONT_FILES[name], size)

def pil2surf(im):
    a = np.asarray(im.convert('RGBA'), dtype=np.uint16)
    al = a[..., 3:4]
    rgb = (a[..., :3] * al + 127) // 255
    bgra = np.concatenate([rgb[..., ::-1], al], axis=2).astype(np.uint8)
    h, w = bgra.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride), np.uint8); buf[:, :w * 4] = bgra.reshape(h, w * 4)
    surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)
    return surf, buf

@lru_cache(maxsize=6000)
def txt(s, size, color=INK, fnt='black', stroke=0, scol=WHITE):
    f = font(fnt, size); asc, desc = f.getmetrics(); pad = 6
    w = int(math.ceil(f.getlength(s))) + 2 * stroke + 2 * pad
    h = asc + desc + 2 * stroke + 2 * pad
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad + stroke, pad + stroke), s, font=f, fill=color,
                            stroke_width=stroke, stroke_fill=scol)
    surf, buf = pil2surf(im)
    return surf, buf, w, h

def tw(s, size, fnt='black'): return font(fnt, size).getlength(s)

def text(ctx, s, size, color, x, y, fnt='black', anchor='c', alpha=1.0, scale=1.0, rot=0.0,
         stroke=0, scol=WHITE, max_w=None):
    if alpha <= 0.003 or scale <= 0.001: return
    if max_w:
        while size > 10 and tw(s, size, fnt) > max_w: size -= 2
    surf, _, w, h = txt(s, size, color, fnt, stroke, scol)
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale, scale)
    ox = {'c': -w / 2, 'l': -6 - stroke, 'r': -w + 6 + stroke}[anchor]
    ctx.set_source_surface(surf, ox, -h / 2 - size * 0.06)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha); ctx.restore()

def wrap(s, size, fnt, max_w):
    lines, cur = [], ''
    for wd in s.split():
        cand = (cur + ' ' + wd).strip()
        if tw(cand, size, fnt) <= max_w or not cur: cur = cand
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def src(ctx, c, a=None):
    col = hx(c) if isinstance(c, str) else c
    if a is not None: col = (col[0], col[1], col[2], a)
    ctx.set_source_rgba(*col)

def soft_shadow(ctx, x, y, w, h, r, alpha=0.16, spread=26, dy=14):
    for i in range(8):
        k = (i + 1) / 8; e = spread * k
        rrect(ctx, x - e * .5, y + dy - e * .5 + e * .3, w + e, h + e, r + e)
        ctx.set_source_rgba(0.12, 0.30, 0.23, alpha * (1 - k) * 0.28); ctx.fill()

def card(ctx, x, y, w, h, r=36, fill=WHITE, border=None, bw=4, alpha=1.0, shadow=True):
    if shadow: soft_shadow(ctx, x, y, w, h, r, 0.18 * alpha)
    rrect(ctx, x, y, w, h, r); src(ctx, fill, hx(fill)[3] * alpha if isinstance(fill, str) else alpha); ctx.fill()
    if border:
        rrect(ctx, x, y, w, h, r); src(ctx, border, alpha); ctx.set_line_width(bw); ctx.stroke()

def radial(ctx, x, y, r, col, a0, a1=0.0, r0=0.0):
    g = cairo.RadialGradient(x, y, r0, x, y, r); c = hx(col)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], a0); g.add_color_stop_rgba(1, c[0], c[1], c[2], a1)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

@contextlib.contextmanager
def layer(ctx, cam, depth):
    z, dx, dy = cam
    s = 1 + (z - 1) * depth
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(s, s)
    ctx.translate(-W / 2 + dx * depth, -H / 2 + dy * depth)
    try: yield
    finally: ctx.restore()

@contextlib.contextmanager
def xf(ctx, x, y, s=1.0, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    try: yield
    finally: ctx.restore()

# ---------------------------------------------------------------- íconos de laboratorio
def erlenmeyer(ctx, s):  # centrado en (0,0), alto ~ 2*s
    ctx.move_to(-0.22 * s, -s); ctx.line_to(-0.22 * s, -0.35 * s); ctx.line_to(-0.78 * s, 0.85 * s)
    ctx.curve_to(-0.84 * s, 1.0 * s, -0.8 * s, 1.0 * s, -0.6 * s, 1.0 * s)
    ctx.line_to(0.6 * s, 1.0 * s); ctx.curve_to(0.8 * s, 1.0 * s, 0.84 * s, 1.0 * s, 0.78 * s, 0.85 * s)
    ctx.line_to(0.22 * s, -0.35 * s); ctx.line_to(0.22 * s, -s)

def round_flask(ctx, s):
    th = math.acos(0.2 / 0.62)
    ctx.move_to(-0.2 * s, -s); ctx.line_to(-0.2 * s, 0.35 * s - 0.62 * s * math.sin(th))
    ctx.arc_negative(0, 0.35 * s, 0.62 * s, -(math.pi - th), -th)
    ctx.line_to(0.2 * s, -s)

def test_tube(ctx, s):
    ctx.move_to(-0.18 * s, -s); ctx.line_to(-0.18 * s, 0.82 * s)
    ctx.arc_negative(0, 0.82 * s, 0.18 * s, math.pi, 0); ctx.line_to(0.18 * s, -s)

BG_ITEMS = []
_r = random.Random(7)
for (x, y, s, kind, d) in [(120, 360, 120, 0, .25), (950, 300, 95, 1, .35), (880, 1560, 150, 0, .3),
                           (160, 1480, 110, 2, .4), (560, 1780, 90, 1, .25), (1010, 980, 130, 2, .3),
                           (70, 900, 85, 1, .35), (720, 230, 70, 2, .2), (330, 1830, 70, 0, .2),
                           (980, 1880, 80, 2, .3)]:
    BG_ITEMS.append((x, y, s, kind, d, _r.uniform(-.25, .25), _r.uniform(0, 6.28)))
BG_BUBBLES = [(_r.uniform(0, W), _r.uniform(0, H), _r.uniform(6, 22), _r.uniform(.15, .45), _r.uniform(0, 9)) for _ in range(26)]

def background(ctx, t, cam):
    src(ctx, BG); ctx.paint()
    radial(ctx, W * .5, H * .38, 1100, WHITE, 0.55)
    for (x, y, s, kind, d, rot, ph) in BG_ITEMS:
        with layer(ctx, cam, d):
            with xf(ctx, x, y + 10 * math.sin(t * .5 + ph), 1, rot + .03 * math.sin(t * .4 + ph)):
                [erlenmeyer, round_flask, test_tube][kind](ctx, s)
                ctx.set_line_width(max(5, s * .06)); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_line_join(cairo.LINE_JOIN_ROUND); src(ctx, DARK, .075); ctx.stroke()
                # líquido tenue
                ctx.save(); [erlenmeyer, round_flask, test_tube][kind](ctx, s); ctx.close_path(); ctx.clip()
                ctx.rectangle(-s, .45 * s + 6 * math.sin(t + ph), 2 * s, 2 * s); src(ctx, TURQ, .12); ctx.fill(); ctx.restore()
    with layer(ctx, cam, .5):
        for (x, y, r, sp, ph) in BG_BUBBLES:
            yy = (y - t * 40 * sp) % (H + 100) - 50
            ctx.arc(x + 12 * math.sin(t * sp * 2 + ph), yy, r, 0, 6.283); ctx.set_line_width(3)
            src(ctx, TURQ, .22); ctx.stroke()

def cam_for(i, t):
    t0, t1 = CUTS[i], CUTS[i + 1]
    u = clamp((t - t0) / (t1 - t0))
    z = 1.0 + 0.075 * ease_io(u)
    return (z, 16 * math.sin(t * .45 + i), 10 * math.cos(t * .37 + i))

# ---------------------------------------------------------------- elementos
def god_rays(ctx, sx, sy, ang, spread, length, n, t, col=AMBER_L, a=0.16):
    for k in range(n):
        th = ang + spread * (k / (n - 1) - .5) + .02 * math.sin(t * .7 + k * 1.3)
        wdt = .018 + .012 * math.sin(k * 2.1 + t * .5)
        g = cairo.LinearGradient(sx, sy, sx + math.cos(th) * length, sy + math.sin(th) * length)
        c = hx(col); aa = a * (.6 + .4 * math.sin(t * .9 + k))
        g.add_color_stop_rgba(0, c[0], c[1], c[2], aa); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        ctx.move_to(sx, sy)
        ctx.line_to(sx + math.cos(th - wdt) * length, sy + math.sin(th - wdt) * length)
        ctx.line_to(sx + math.cos(th + wdt) * length, sy + math.sin(th + wdt) * length)
        ctx.close_path(); ctx.set_source(g); ctx.fill()

def flare(ctx, x, y, k, t):
    if k <= 0.002: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_SCREEN)
    radial(ctx, x, y, 520 * (0.7 + .3 * k), AMBER_L, .55 * k)
    radial(ctx, x, y, 140, WHITE, .95 * k)
    # destello anamórfico horizontal
    ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.035)
    radial(ctx, 0, 0, 900 * (.6 + .4 * k), WHITE, .9 * k); ctx.restore()
    ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.012)
    radial(ctx, 0, 0, 1300, AMBER_L, .8 * k); ctx.restore()
    # fantasmas
    cx, cy = W / 2, H / 2
    for j, (f, r, c) in enumerate([(.4, 60, TURQ), (.8, 26, AMBER_L), (1.3, 90, GREEN), (1.7, 40, AMBER_L)]):
        px, py = x + (cx - x) * f * 2, y + (cy - y) * f * 2
        radial(ctx, px, py, r, c, .28 * k, .02 * k, r * .6)
    ctx.restore()

def phone(ctx, t, tl):
    x, y, w, h = -170, -330, 340, 660
    soft_shadow(ctx, x, y, w, h, 46, .25, 40, 22)
    rrect(ctx, x, y, w, h, 46); src(ctx, '#1d2925'); ctx.fill()
    rrect(ctx, x + 14, y + 14, w - 28, h - 28, 34); src(ctx, '#ffffff'); ctx.fill()
    rrect(ctx, -46, y + 24, 92, 22, 11); src(ctx, '#1d2925'); ctx.fill()
    text(ctx, '9:41', 20, INK, x + 52, y + 36, 'bold')
    heads = [(0.6, '¡QUEMA GRASA EN 7 DÍAS!', 'VIRAL'), (1.9, 'El truco del vinagre que DERRITE la barriga', 'TENDENCIA'),
             (3.3, '¡ADIÓS GRASA SIN DIETA NI EJERCICIO!', '+2M VISTAS')]
    yy = y + 74
    for (t0, s, tag) in heads:
        u = ap(tl, t0, .45)
        if u <= 0: break
        lines = wrap(s, 23, 'black', 205)
        hh = max(120, 46 + 26 * len(lines) + 16)
        with xf(ctx, 0, yy + hh / 2 + (1 - back(u)) * 40, .9 + .1 * back(u)):
            rrect(ctx, -150, -hh / 2, 300, hh, 18); src(ctx, '#f4f6f5', u); ctx.fill()
            rrect(ctx, -150, -hh / 2, 300, hh, 18); src(ctx, '#e3e8e5', u); ctx.set_line_width(2); ctx.stroke()
            # miniatura (botella)
            rrect(ctx, -138, -hh / 2 + 14, 62, hh - 28, 12); src(ctx, AMBER_L, .8 * u); ctx.fill()
            rrect(ctx, -118, -hh / 2 + 34, 22, hh - 56, 7); src(ctx, AMBER, u); ctx.fill()
            rrect(ctx, -61, -hh / 2 + 12, 4 + tw(tag, 16, 'black') + 14, 26, 13); src(ctx, '#ff7a1a', u); ctx.fill()
            text(ctx, tag, 16, WHITE, -61 + 9, -hh / 2 + 25, 'black', 'l', u)
            for li, ln in enumerate(lines):
                text(ctx, ln, 23, INK, -61, -hh / 2 + 60 + li * 26, 'black', 'l', u)
        yy += hh + 12
    # reacción
    if tl > 4.2:
        u = back(ap(tl, 4.2, .4))
        rrect(ctx, x + w - 120, y + h - 92, 96, 52, 26); src(ctx, '#ff7a1a', clamp(u)); ctx.fill()
        text(ctx, '99+', 26, WHITE, x + w - 72, y + h - 66, 'black', 'c', clamp(u), u)

def spoon(ctx, t, glow):
    # mango
    ctx.save(); ctx.rotate(0.42)
    g = cairo.LinearGradient(0, -30, 0, 30)
    g.add_color_stop_rgb(0, .93, .95, .94); g.add_color_stop_rgb(.5, .72, .77, .75); g.add_color_stop_rgb(1, .88, .9, .89)
    ctx.move_to(150, -18); ctx.curve_to(260, -24, 360, -28, 420, -27)
    ctx.curve_to(460, -26, 460, 26, 420, 27); ctx.curve_to(360, 28, 260, 24, 150, 18); ctx.close_path()
    ctx.set_source(g); ctx.fill_preserve(); src(ctx, DARK, .5); ctx.set_line_width(3); ctx.stroke()
    ctx.restore()
    # cuenco
    ctx.save(); ctx.scale(1, .6)
    g = cairo.RadialGradient(-30, -60, 20, 0, 0, 210)
    g.add_color_stop_rgb(0, .97, .98, .97); g.add_color_stop_rgb(1, .66, .71, .69)
    ctx.arc(0, 0, 200, 0, 6.283); ctx.set_source(g); ctx.fill_preserve()
    src(ctx, DARK, .55); ctx.set_line_width(4); ctx.stroke()
    # vinagre a contraluz
    g = cairo.RadialGradient(40, -40, 10, 0, 0, 175)
    g.add_color_stop_rgba(0, 1, .93, .62, 1); g.add_color_stop_rgba(.55, .95, .72, .25, 1); g.add_color_stop_rgba(1, .78, .48, .12, 1)
    ctx.arc(0, 8, 168, 0, 6.283); ctx.set_source(g); ctx.fill()
    ctx.restore()
    # reflejos
    ctx.save(); ctx.scale(1, .6)
    ctx.arc(-60, -40, 52 + 6 * math.sin(t * 2), 3.5, 5.2); ctx.set_line_width(10); src(ctx, WHITE, .75); ctx.stroke()
    radial(ctx, 50, -10, 90, '#fff6cf', .55 * glow)
    ctx.restore()
    # gota
    ph = (t * .7) % 1.0
    dy = 120 + 380 * ph * ph
    a = clamp(1 - ph * 1.1)
    ctx.save(); ctx.translate(150, dy)
    ctx.move_to(0, -26); ctx.curve_to(14, -6, 16, 6, 0, 14); ctx.curve_to(-16, 6, -14, -6, 0, -26)
    src(ctx, AMBER, .9 * a); ctx.fill(); ctx.restore()

def bottle(ctx, t, emph):
    # cuerpo de botella centrado (0,0) ~ alto 760
    def path():
        ctx.move_to(-48, -400); ctx.line_to(-48, -270)
        ctx.curve_to(-48, -210, -165, -200, -165, -110)
        ctx.line_to(-165, 300); ctx.curve_to(-165, 345, -140, 360, -100, 360)
        ctx.line_to(100, 360); ctx.curve_to(140, 360, 165, 345, 165, 300)
        ctx.line_to(165, -110); ctx.curve_to(165, -200, 48, -210, 48, -270); ctx.line_to(48, -400); ctx.close_path()
    path(); src(ctx, '#eef9f6', .55); ctx.fill()
    # líquido ámbar
    ctx.save(); path(); ctx.clip()
    lvl = -120
    ctx.move_to(-200, lvl)
    for i in range(0, 41):
        xx = -200 + i * 10; ctx.line_to(xx, lvl + 7 * math.sin(xx * .035 + t * 2.4))
    ctx.line_to(200, 400); ctx.line_to(-200, 400); ctx.close_path()
    g = cairo.LinearGradient(-165, 0, 165, 0)
    g.add_color_stop_rgba(0, .80, .48, .12, .95); g.add_color_stop_rgba(.55, .95, .70, .24, .95); g.add_color_stop_rgba(1, 1, .86, .45, .95)
    ctx.set_source(g); ctx.fill()
    # núcleo de luz dorada que atraviesa
    radial(ctx, 70, 60, 260, '#fff1b8', .6 + .15 * math.sin(t * 1.6))
    # burbujas
    for k in range(14):
        sp = .3 + (k * 37 % 11) / 11
        by = 340 - ((t * 60 * sp + k * 97) % 450)
        bx = -130 + (k * 53) % 260 + 6 * math.sin(t * 2 + k)
        ctx.arc(bx, by, 4 + k % 4 * 2, 0, 6.283); src(ctx, WHITE, .55); ctx.fill()
    ctx.restore()
    # brillo del vidrio
    ctx.move_to(-130, -80); ctx.line_to(-130, 290); ctx.set_line_width(16); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    src(ctx, WHITE, .65); ctx.stroke()
    ctx.move_to(128, -60); ctx.line_to(128, 120); ctx.set_line_width(7); src(ctx, WHITE, .5); ctx.stroke()
    path(); src(ctx, DARK); ctx.set_line_width(8); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    # tapa
    rrect(ctx, -60, -455, 120, 70, 14); src(ctx, DARK); ctx.fill()
    for k in range(5):
        ctx.rectangle(-48 + k * 24, -446, 6, 52); src(ctx, '#2f6b52'); ctx.fill()
    # etiqueta
    with xf(ctx, 0, 110, 1 + .06 * emph):
        soft_shadow(ctx, -140, -120, 280, 240, 20, .12, 10, 6)
        rrect(ctx, -140, -120, 280, 240, 20); src(ctx, WHITE); ctx.fill()
        rrect(ctx, -140, -120, 280, 240, 20); src(ctx, GREEN); ctx.set_line_width(5); ctx.stroke()
        if emph > 0:
            rrect(ctx, -148, -128, 296, 256, 26); src(ctx, GREEN, .5 * emph); ctx.set_line_width(8); ctx.stroke()
        leaf(ctx, 0, -78, 26)
        text(ctx, 'ÁCIDO', 48, GREEN, 0, -18, 'black')
        text(ctx, 'ACÉTICO', 48, GREEN, 0, 34, 'black', max_w=250)
        text(ctx, 'vinagre de manzana', 20, DARK, 0, 84, 'bold')

def leaf(ctx, x, y, s, col=GREEN):
    ctx.save(); ctx.translate(x, y); ctx.rotate(.5)
    ctx.move_to(0, -s); ctx.curve_to(s * .9, -s * .5, s * .9, s * .5, 0, s)
    ctx.curve_to(-s * .9, s * .5, -s * .9, -s * .5, 0, -s); src(ctx, col); ctx.fill()
    ctx.move_to(0, -s * .8); ctx.line_to(0, s * .9); ctx.set_line_width(max(1.5, s * .08)); src(ctx, '#d9f2dd'); ctx.stroke()
    ctx.restore()

def atom(ctx, x, y, r, col):
    c = hx(col)
    g = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r)
    g.add_color_stop_rgb(0, min(1, c[0] + .35), min(1, c[1] + .35), min(1, c[2] + .35))
    g.add_color_stop_rgb(1, c[0] * .85, c[1] * .85, c[2] * .85)
    ctx.arc(x, y, r, 0, 6.283); ctx.set_source(g); ctx.fill()

def molecule(ctx, x, y, s, rot, alpha=1.0):
    # CH3COOH
    pts = {'C1': (-40, 0), 'C2': (40, 0), 'O1': (85, -62), 'O2': (100, 50), 'H4': (160, 30),
           'H1': (-95, -40), 'H2': (-100, 35), 'H3': (-40, 72)}
    bonds = [('C1', 'C2'), ('C2', 'O1'), ('C2', 'O2'), ('O2', 'H4'), ('C1', 'H1'), ('C1', 'H2'), ('C1', 'H3')]
    ctx.push_group()
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    P = {k: (v[0] - 30, v[1] - 10) for k, v in pts.items()}
    for a, b in bonds:
        (x1, y1), (x2, y2) = P[a], P[b]
        off = [0] if (a, b) != ('C2', 'O1') else [-6, 6]
        for o in off:
            nx, ny = -(y2 - y1), (x2 - x1); L = math.hypot(nx, ny); nx, ny = nx / L * o, ny / L * o
            ctx.move_to(x1 + nx, y1 + ny); ctx.line_to(x2 + nx, y2 + ny)
            ctx.set_line_width(9 if len(off) == 1 else 6); src(ctx, '#5b7a6c'); ctx.stroke()
    for k, (px, py) in P.items():
        if k.startswith('C'): atom(ctx, px, py, 30, DARK)
        elif k.startswith('O'): atom(ctx, px, py, 28, '#4fb8a6')
        else:
            atom(ctx, px, py, 17, '#f4f7f5'); ctx.arc(px, py, 17, 0, 6.283); src(ctx, '#9fb3a9'); ctx.set_line_width(2); ctx.stroke()
    ctx.restore(); ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def person_icon(ctx, x, y, s, col):
    ctx.arc(x, y - s * .55, s * .28, 0, 6.283); src(ctx, col); ctx.fill()
    ctx.move_to(x - s * .45, y + s * .55); ctx.curve_to(x - s * .45, y - s * .1, x + s * .45, y - s * .1, x + s * .45, y + s * .55)
    ctx.close_path(); ctx.fill()

def magnifier(ctx, x, y, s, col):
    ctx.arc(x - s * .15, y - s * .15, s * .45, 0, 6.283); src(ctx, col); ctx.set_line_width(s * .14); ctx.stroke()
    ctx.move_to(x + s * .17, y + s * .17); ctx.line_to(x + s * .55, y + s * .55); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(s * .2); ctx.stroke()

def check(ctx, x, y, s, col=WHITE, lw=None):
    ctx.move_to(x - s * .45, y); ctx.line_to(x - s * .12, y + s * .32); ctx.line_to(x + s * .5, y - s * .35)
    ctx.set_line_width(lw or s * .2); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    src(ctx, col); ctx.stroke()

def warn_tri(ctx, x, y, s, col=WHITE, mark=RED):
    ctx.move_to(x, y - s * .55); ctx.line_to(x + s * .6, y + s * .48); ctx.line_to(x - s * .6, y + s * .48); ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(s * .14); src(ctx, col); ctx.fill_preserve(); ctx.stroke()
    rrect(ctx, x - s * .06, y - s * .22, s * .12, s * .4, s * .06); src(ctx, mark); ctx.fill()
    ctx.arc(x, y + s * .32, s * .07, 0, 6.283); ctx.fill()

def tooth(ctx, x, y, s, dmg, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    def p():
        ctx.move_to(-70, -60); ctx.curve_to(-95, -110, -40, -125, -20, -100)
        ctx.curve_to(-5, -88, 5, -88, 20, -100); ctx.curve_to(40, -125, 95, -110, 70, -60)
        ctx.curve_to(60, -20, 62, 10, 52, 50); ctx.curve_to(45, 95, 40, 125, 22, 125)
        ctx.curve_to(8, 125, 8, 60, 0, 40); ctx.curve_to(-8, 60, -8, 125, -22, 125)
        ctx.curve_to(-40, 125, -45, 95, -52, 50); ctx.curve_to(-62, 10, -60, -20, -70, -60); ctx.close_path()
    p(); g = cairo.LinearGradient(-70, -100, 70, 100)
    g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, .88, .92, .9); ctx.set_source(g); ctx.fill()
    ctx.save(); p(); ctx.clip()
    # esmalte dañado (erosión)
    if dmg > 0:
        ctx.save(); ctx.translate(-10, -70); ctx.scale(1, .5)
        radial(ctx, 0, 0, 90 * dmg, '#d9b98a', .7 * dmg); ctx.restore()
        for (px, py, r) in [(-35, -60, 9), (25, -70, 7), (5, -40, 6), (40, -30, 5), (-20, -20, 4)]:
            ctx.arc(px, py, r * dmg, 0, 6.283); src(ctx, '#b8875a', .9 * dmg); ctx.fill()
        cr = [(-5, -95), (-12, -70), (2, -55), (-8, -30), (4, -10)]
        n = int(1 + dmg * (len(cr) - 1))
        ctx.move_to(*cr[0])
        for q in cr[1:n + 1]: ctx.line_to(*q)
        ctx.set_line_width(5); src(ctx, RED, dmg); ctx.stroke()
        ctx.move_to(40, -95); ctx.line_to(30, -70); ctx.line_to(42, -52)
        ctx.set_line_width(4); src(ctx, RED, clamp(dmg * 2 - 1)); ctx.stroke()
    ctx.restore()
    p(); src(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
    ctx.move_to(-45, -78); ctx.curve_to(-55, -60, -52, -40, -48, -20); ctx.set_line_width(8); src(ctx, WHITE, .9); ctx.stroke()
    ctx.restore()

def throat(ctx, x, y, s, irr, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    # cabeza y cuello (frente)
    ctx.move_to(-60, -150); ctx.curve_to(-70, -40, -40, 10, -45, 40)
    ctx.curve_to(-48, 80, -50, 110, -110, 140); ctx.line_to(110, 140)
    ctx.curve_to(50, 110, 48, 80, 45, 40); ctx.curve_to(40, 10, 70, -40, 60, -150); ctx.close_path()
    src(ctx, '#e9f4ec'); ctx.fill_preserve(); src(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
    ctx.move_to(-60, -40); ctx.curve_to(-20, -5, 20, -5, 60, -40); src(ctx, DARK, .5); ctx.set_line_width(5); ctx.stroke()
    # tráquea
    ctx.move_to(0, -5); ctx.line_to(0, 125); src(ctx, '#c9dccf'); ctx.set_line_width(26); ctx.stroke()
    if irr > 0:
        pul = .75 + .25 * math.sin(t * 7)
        radial(ctx, 0, 55, 85, RED, .55 * irr * pul)
        radial(ctx, 0, 55, 40, RED, .8 * irr)
        for k in range(3):
            a = -math.pi / 2 + (k - 1) * .9
            r0 = 70 + 10 * math.sin(t * 5 + k)
            ctx.move_to(math.cos(a) * r0 * 1.2, 55 + math.sin(a) * r0)
            ctx.line_to(math.cos(a) * (r0 + 28) * 1.2, 55 + math.sin(a) * (r0 + 28))
            ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, RED, irr); ctx.stroke()
    ctx.restore()

def glass(ctx, x, y, s, t, drop):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    def p():
        ctx.move_to(-60, -90); ctx.line_to(-48, 90); ctx.line_to(48, 90); ctx.line_to(60, -90)
    ctx.save(); p(); ctx.close_path(); ctx.clip()
    ctx.move_to(-70, -40)
    for i in range(15): ctx.line_to(-70 + i * 10, -40 + 4 * math.sin(i * .9 + t * 3))
    ctx.line_to(70, 100); ctx.line_to(-70, 100); ctx.close_path()
    src(ctx, TURQ, .75); ctx.fill()
    radial(ctx, 0, 0, 60, AMBER_L, .45 * drop)
    ctx.restore()
    p(); src(ctx, DARK); ctx.set_line_width(7); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    ctx.move_to(-38, -60); ctx.line_to(-30, 60); src(ctx, WHITE, .8); ctx.set_line_width(8); ctx.stroke()
    ph = (t * .8) % 1
    dy = -140 + 110 * ph * ph
    ctx.translate(10, dy)
    ctx.move_to(0, -22); ctx.curve_to(12, -4, 14, 6, 0, 14); ctx.curve_to(-14, 6, -12, -4, 0, -22)
    src(ctx, AMBER, clamp(1.4 - ph * 1.3) * drop); ctx.fill()
    ctx.restore()

def doctor(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.arc(0, 0, 100, 0, 6.283); src(ctx, '#e6f6f2'); ctx.fill()
    ctx.arc(0, 0, 100, 0, 6.283); src(ctx, TURQ); ctx.set_line_width(6); ctx.stroke()
    ctx.save(); ctx.arc(0, 0, 97, 0, 6.283); ctx.clip()
    ctx.move_to(-85, 110); ctx.curve_to(-80, 30, 80, 30, 85, 110); ctx.close_path(); src(ctx, WHITE); ctx.fill_preserve()
    src(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    ctx.move_to(0, 38); ctx.line_to(-22, 100); ctx.line_to(22, 100); ctx.close_path(); src(ctx, GREEN); ctx.fill()
    ctx.arc(0, -25, 38, 0, 6.283); src(ctx, '#f2d6bf'); ctx.fill_preserve(); src(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()
    # estetoscopio
    ctx.move_to(-35, 45); ctx.curve_to(-40, 85, 10, 95, 30, 70); src(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
    ctx.arc(34, 66, 11, 0, 6.283); src(ctx, TURQ); ctx.fill()
    ctx.restore()

def plate(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ctx.arc(0, 0, 100, 0, 6.283); src(ctx, WHITE); ctx.fill_preserve(); src(ctx, '#cfe3d6'); ctx.set_line_width(8); ctx.stroke()
    ctx.arc(0, 0, 80, 0, 6.283); src(ctx, '#f3f8ef'); ctx.fill()
    ctx.move_to(0, 0); ctx.arc(0, 0, 76, math.pi / 2, 3 * math.pi / 2); ctx.close_path(); src(ctx, '#58b865'); ctx.fill()
    ctx.move_to(0, 0); ctx.arc(0, 0, 76, -math.pi / 2, 0); ctx.close_path(); src(ctx, '#e7b46a'); ctx.fill()
    ctx.move_to(0, 0); ctx.arc(0, 0, 76, 0, math.pi / 2); ctx.close_path(); src(ctx, '#d98a6a'); ctx.fill()
    for (lx, ly) in [(-40, -30), (-50, 20), (-25, 45), (-20, -55)]: leaf(ctx, lx, ly, 15, '#2f8a3e')
    ctx.move_to(0, -76); ctx.line_to(0, 76); ctx.move_to(0, 0); ctx.line_to(76, 0); src(ctx, WHITE); ctx.set_line_width(4); ctx.stroke()
    # tenedor
    ctx.move_to(-125, -70); ctx.line_to(-125, 80); src(ctx, '#9aa79f'); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.move_to(125, -70); ctx.line_to(125, 80); ctx.stroke()
    ctx.restore()

def walker(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    ph = t * 6.0
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    bob = 4 * abs(math.sin(ph))
    hip = (0, 20 - bob); sh = (8, -45 - bob)
    def limb(base, a1, a2, l1, l2, col, w):
        kx, ky = base[0] + math.sin(a1) * l1, base[1] + math.cos(a1) * l1
        fx, fy = kx + math.sin(a2) * l2, ky + math.cos(a2) * l2
        ctx.move_to(*base); ctx.line_to(kx, ky); ctx.line_to(fx, fy); src(ctx, col); ctx.set_line_width(w); ctx.stroke()
    sw = math.sin(ph) * .55
    limb(hip, -sw, -sw - .35 * max(0, math.sin(ph + 1.5)), 48, 48, '#2f6b52', 18)
    limb(sh, sw * .9, sw * .9 + .5, 38, 36, '#2f6b52', 14)
    ctx.move_to(*hip); ctx.line_to(*sh); src(ctx, GREEN); ctx.set_line_width(26); ctx.stroke()
    limb(hip, sw, sw - .35 * max(0, math.sin(ph - 1.6)), 48, 48, DARK, 18)
    limb(sh, -sw * .9, -sw * .9 + .5, 38, 36, DARK, 14)
    ctx.arc(14, -78 - bob, 20, 0, 6.283); src(ctx, DARK); ctx.fill()
    ctx.move_to(-90, 118); ctx.line_to(90, 118); src(ctx, '#cfe3d6'); ctx.set_line_width(6); ctx.stroke()
    ctx.restore()

def scale_icon(ctx, x, y, s, kg):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    soft_shadow(ctx, -150, -150, 300, 300, 60, .2, 20, 12)
    rrect(ctx, -150, -150, 300, 300, 60); src(ctx, WHITE); ctx.fill_preserve(); src(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    rrect(ctx, -95, -120, 190, 80, 18); src(ctx, '#173a2c'); ctx.fill()
    text(ctx, f'{kg:.1f}', 50, '#7dff9b', -12, -80, 'black', 'c')
    text(ctx, 'kg', 24, '#7dff9b', 62, -70, 'black')
    for sx in (-1, 1):
        ctx.save(); ctx.translate(sx * 55, 50); ctx.scale(1, 1.6)
        ctx.arc(0, 0, 34, 0, 6.283); src(ctx, '#e6efe9'); ctx.fill(); ctx.restore()
    ctx.restore()

def calendar(ctx, x, y, s, month, prog):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    soft_shadow(ctx, -160, -150, 320, 320, 30, .2, 20, 12)
    rrect(ctx, -160, -150, 320, 320, 30); src(ctx, WHITE); ctx.fill_preserve(); src(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    ctx.save(); rrect(ctx, -160, -150, 320, 320, 30); ctx.clip()
    ctx.rectangle(-160, -150, 320, 90); src(ctx, GREEN); ctx.fill(); ctx.restore()
    for rx in (-90, 90):
        rrect(ctx, rx - 10, -175, 20, 50, 10); src(ctx, DARK); ctx.fill()
    text(ctx, f'MES {month}', 46, WHITE, 0, -102, 'black')
    for i in range(20):
        cx, cy = -120 + (i % 5) * 60, -25 + (i // 5) * 52
        done = i < int(prog * 20)
        ctx.arc(cx, cy, 17, 0, 6.283); src(ctx, GREEN if done else '#e1ebe4'); ctx.fill()
        if done: check(ctx, cx, cy, 20, WHITE, 5)
    ctx.restore()

# ---------------------------------------------------------------- escenas
def scene0(ctx, t, cam):  # gancho
    tl = t - CUTS[0]
    background(ctx, t, cam)
    with layer(ctx, cam, .7):
        god_rays(ctx, -60, 360, .55, .9, 1500, 9, t, AMBER_L, .20)
        radial(ctx, 330, 820, 470, AMBER_L, .55)
    with layer(ctx, cam, .85):
        u = ease_out(ap(tl, .3, .7))
        with xf(ctx, 780 + (1 - u) * 300, 810, 1, .09):
            ctx.push_group(); phone(ctx, t, tl); ctx.pop_group_to_source(); ctx.paint_with_alpha(u)
    with layer(ctx, cam, 1.15):
        u = ease_out(ap(tl, .05, .8))
        with xf(ctx, 300 - (1 - u) * 260, 830 + 8 * math.sin(t * 1.3), 1, -.08):
            spoon(ctx, t, 1)
        radial(ctx, 330, 800, 210, '#fff4c8', .45 + .1 * math.sin(t * 2))
    # título grande
    with layer(ctx, cam, 1.0):
        u = ap(tl, .15, .7); k = back(u, 1.4)
        if u > 0:
            sc = 1.35 - .35 * k
            text(ctx, '¿El vinagre', 104, DARK, 540, 1290, 'black', alpha=clamp(u * 2), scale=sc, stroke=6)
            u2 = ap(tl, .45, .7); k2 = back(u2, 1.6)
            if u2 > 0:
                ss = (1.3 - .3 * k2) * 0.8
                wq = tw('QUEMA ', 150); wg = tw('grasa?', 150); tot = wq + wg
                x0 = 540 - tot / 2 * ss
                text(ctx, 'QUEMA', 150, GREEN, x0, 1440, 'black', 'l', clamp(u2 * 2), ss, stroke=7)
                text(ctx, 'grasa?', 150, DARK, x0 + wq * ss, 1440, 'black', 'l', clamp(u2 * 2), ss, stroke=7)

def scene1(ctx, t, cam):  # botella ácido acético
    tl = t - CUTS[1]
    background(ctx, t, cam)
    with layer(ctx, cam, .6):
        god_rays(ctx, 1150, 330, 2.35, .55, 1700, 11, t, AMBER_L, .22)
    with layer(ctx, cam, .8):
        ctx.save(); ctx.translate(380, 1380); ctx.scale(1, .22)
        radial(ctx, 0, 0, 380, AMBER, .45); ctx.restore()
        radial(ctx, 540, 960, 520, AMBER_L, .5 + .08 * math.sin(t * 1.4))
    mols = [(220, 640, .75, .4, 10.4), (870, 600, .6, .55, 10.7), (180, 1250, .55, .7, 11.0),
            (880, 1250, .8, 1.25, 11.3), (560, 1560, .45, .3, 11.6), (930, 900, .45, .5, 11.9)]
    for i, (mx, my, ms, d, t0) in enumerate(mols[:3]):
        u = back(ap(t, t0, .5))
        if u > 0:
            with layer(ctx, cam, d):
                molecule(ctx, mx + 20 * math.sin(t * .8 + i), my - 30 * tl * .3 + 15 * math.cos(t + i), ms * u, t * .5 + i, clamp(u))
    with layer(ctx, cam, 1.0):
        u = ease_out(ap(tl, 0, .7))
        emph = smooth(ap(t, 11.3, .3)) * (1 - .3 * smooth(ap(t, 12.2, .5)))
        with xf(ctx, 540, 1000 + (1 - u) * 120, .92 + .08 * u):
            bottle(ctx, t, emph)
        u = back(ap(t, 11.9, .45))
        if u > 0:
            rrect(ctx, 540 - 150 * u, 465 - 40, 300 * u, 80, 40); src(ctx, DARK, clamp(u)); ctx.fill()
            text(ctx, 'CH₃COOH', 44, WHITE, 540, 465, 'black', alpha=clamp(u), scale=u)
    for i, (mx, my, ms, d, t0) in enumerate(mols[3:]):
        u = back(ap(t, t0, .5))
        if u > 0:
            with layer(ctx, cam, d):
                molecule(ctx, mx + 20 * math.sin(t * .8 + i), my - 30 * tl * .3 + 15 * math.cos(t + i), ms * u, -t * .4 + i, clamp(u))

def glucose(x, k):
    return 0.18 + k * 0.72 * math.exp(-((x - 0.33) / 0.17) ** 2) + 0.05 * math.exp(-((x - .75) / .2) ** 2)

def scene2(ctx, t, cam):  # gráfico azúcar
    tl = t - CUTS[2]
    background(ctx, t, cam)
    with layer(ctx, cam, 1.0):
        # ficha estudios pequeños
        u = back(ap(t, 12.95, .5))
        if u > 0:
            with xf(ctx, 540, 520, .8 + .2 * u):
                card(ctx, -420, -72, 840, 144, 72, WHITE, TURQ, 5, clamp(u))
                ctx.arc(-340, 0, 50, 0, 6.283); src(ctx, '#e6f6f2'); ctx.fill()
                magnifier(ctx, -338, 0, 60, DARK)
                text(ctx, 'Estudios pequeños', 54, DARK, -265, -16, 'black', 'l', clamp(u))
                text(ctx, 'pocas personas · efecto modesto', 30, '#4c6b5d', -263, 34, 'bold', 'l', clamp(u))
                for k in range(3): person_icon(ctx, 300 + k * 42, 8, 46, GREEN if k == 0 else '#b9d9c0')
        # tarjeta gráfico
        u = ease_out(ap(t, 13.6, .6))
        if u > 0:
            with xf(ctx, 0, (1 - u) * 80):
                ctx.push_group()
                cx, cy, cw, ch = 70, 650, 940, 700
                card(ctx, cx, cy, cw, ch, 40)
                text(ctx, 'Azúcar en sangre después de comer', 40, DARK, 540, cy + 60, 'black', max_w=860)
                ax0, ay0, ax1, ay1 = 160, 790, 960, 1180
                ctx.move_to(ax0, ay0 - 10); ctx.line_to(ax0, ay1); ctx.line_to(ax1, ay1)
                src(ctx, DARK); ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
                for gy in range(1, 4):
                    yy = ay1 - gy * (ay1 - ay0) / 4
                    ctx.move_to(ax0 + 10, yy); ctx.line_to(ax1, yy); src(ctx, DARK, .08); ctx.set_line_width(2); ctx.stroke()
                text(ctx, 'tiempo →', 28, '#4c6b5d', ax1 - 70, ay1 + 34, 'bold')
                text(ctx, 'comida', 26, '#4c6b5d', ax0 + 10, ay1 + 34, 'bold', 'l')
                p = ease_io(ap(t, 14.3, 3.0))
                def curve(k, col, lw, dash):
                    n = 120
                    for i in range(int(n * p) + 1):
                        x = i / n
                        px = ax0 + x * (ax1 - ax0); py = ay1 - glucose(x, k) * (ay1 - ay0)
                        (ctx.move_to if i == 0 else ctx.line_to)(px, py)
                    ctx.set_dash(dash); src(ctx, col); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke(); ctx.set_dash([])
                    return px, py
                curve(1.0, GREY, 7, [18, 14])
                ex, ey = curve(.80, GREEN, 9, [])
                if p > 0:
                    radial(ctx, ex, ey, 28, GREEN, .45); ctx.arc(ex, ey, 10, 0, 6.283); src(ctx, GREEN); ctx.fill()
                # flecha "un poco"
                v = back(ap(t, 16.3, .5))
                if v > 0:
                    px = ax0 + .33 * (ax1 - ax0)
                    y1 = ay1 - glucose(.33, 1.0) * (ay1 - ay0); y2 = ay1 - glucose(.33, .8) * (ay1 - ay0)
                    ctx.move_to(px, y1 + 8); ctx.line_to(px, y1 + 8 + (y2 - y1 - 22) * clamp(v)); src(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
                    ctx.move_to(px - 14, y2 - 20); ctx.line_to(px, y2 - 4); ctx.line_to(px + 14, y2 - 20); ctx.stroke()
                    with xf(ctx, px + 160, y1 + 30, v):
                        rrect(ctx, -110, -34, 220, 68, 34); src(ctx, TURQ); ctx.fill()
                        text(ctx, '↓ un poco', 36, DARK, 0, 0, 'black')
                # leyenda
                ly = cy + ch - 60
                ctx.move_to(200, ly); ctx.line_to(270, ly); ctx.set_dash([14, 10]); src(ctx, GREY); ctx.set_line_width(7); ctx.stroke(); ctx.set_dash([])
                text(ctx, 'sin vinagre', 32, '#4c6b5d', 285, ly, 'bold', 'l')
                ctx.move_to(580, ly); ctx.line_to(650, ly); src(ctx, GREEN); ctx.set_line_width(9); ctx.stroke()
                text(ctx, 'con vinagre', 32, DARK, 665, ly, 'black', 'l')
                ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(u))
        # llenura
        u = back(ap(t, 18.2, .5))
        if u > 0:
            with xf(ctx, 540, 1450, u):
                card(ctx, -400, -62, 800, 124, 62, WHITE, GREEN, 5)
                ctx.arc(-330, 0, 44, 0, 6.283); src(ctx, GREEN); ctx.fill()
                text(ctx, '+', 64, WHITE, -330, 0, 'black')
                text(ctx, 'Más sensación de llenura', 44, DARK, -265, 0, 'black', 'l', max_w=620)

def flame(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s / 100, s / 100)
    f = 1 + .05 * math.sin(t * 9)
    ctx.scale(1, f)
    ctx.move_to(0, -120); ctx.curve_to(60, -60, 90, -10, 80, 40); ctx.curve_to(70, 100, -70, 100, -80, 40)
    ctx.curve_to(-88, -10, -40, -40, -20, -80); ctx.curve_to(-10, -40, 10, -50, 0, -120)
    g = cairo.LinearGradient(0, -120, 0, 100); g.add_color_stop_rgb(0, 1, .8, .35); g.add_color_stop_rgb(1, .93, .55, .15)
    ctx.set_source(g); ctx.fill()
    ctx.move_to(0, -20); ctx.curve_to(35, 10, 40, 40, 30, 60); ctx.curve_to(15, 85, -15, 85, -30, 60); ctx.curve_to(-40, 35, -15, 10, 0, -20)
    src(ctx, '#fff1b8'); ctx.fill()
    ctx.restore()

def scene3(ctx, t, cam):  # Japón
    tl = t - CUTS[3]
    background(ctx, t, cam)
    with layer(ctx, cam, 1.0):
        # pregunta con llama
        q = ap(t, 19.95, .4) * (1 - ap(t, 21.2, .4))
        if q > 0:
            with xf(ctx, 540, 960, .6 + .4 * back(ap(t, 19.95, .5))):
                radial(ctx, 0, 0, 340, AMBER_L, .5 * q)
                ctx.push_group(); flame(ctx, 0, -30, 190, t)
                text(ctx, '?', 200, DARK, 170, -150, 'black', stroke=8)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(q)
        u = ease_out(ap(t, 21.3, .6))
        if u > 0:
            with xf(ctx, 0, (1 - u) * 90):
                ctx.push_group()
                card(ctx, 70, 450, 940, 1110, 44)
                # cabecera
                rrect(ctx, 110, 490, 860, 150, 30); src(ctx, '#e8f4ec'); ctx.fill()
                ctx.save(); ctx.translate(190, 565)
                ctx.move_to(0, 45); ctx.curve_to(-55, -10, -40, -60, 0, -60); ctx.curve_to(40, -60, 55, -10, 0, 45)
                src(ctx, GREEN); ctx.fill(); ctx.arc(0, -22, 16, 0, 6.283); src(ctx, WHITE); ctx.fill(); ctx.restore()
                text(ctx, 'ESTUDIO · JAPÓN', 54, DARK, 255, 540, 'black', 'l')
                text(ctx, 'adultos con sobrepeso · 12 semanas', 30, '#4c6b5d', 257, 598, 'bold', 'l')
                # báscula
                kg = lerp(82.0, 80.5, ease_io(ap(t, 23.6, 1.4)))
                scale_icon(ctx, 300, 900, 100, kg)
                v = back(ap(t, 24.6, .45))
                if v > 0:
                    with xf(ctx, 300, 1120, v):
                        rrect(ctx, -170, -42, 340, 84, 42); src(ctx, GREEN); ctx.fill()
                        text(ctx, '−1 a 2 kg', 48, WHITE, 0, 0, 'black')
                # calendario
                m = 1 + (t > 25.3) + (t > 25.8)
                calendar(ctx, 775, 905, 100, m, clamp((t - 22.5) / 4.0))
                v = back(ap(t, 25.6, .45))
                if v > 0:
                    with xf(ctx, 775, 1120, v):
                        rrect(ctx, -150, -42, 300, 84, 42); src(ctx, DARK); ctx.fill()
                        text(ctx, '3 meses', 48, WHITE, 0, 0, 'black')
                # muy poquito
                v = back(ap(t, 26.9, .4), 2.4)
                if v > 0:
                    with xf(ctx, 540, 1330, v, -.05):
                        text(ctx, 'MUY POQUITO', 104, DARK, 0, 0, 'black', stroke=0, max_w=860)
                    # barra comparativa
                    bw = 760
                    rrect(ctx, 160, 1430, bw, 44, 22); src(ctx, '#e1ebe4'); ctx.fill()
                    rrect(ctx, 160, 1430, max(44, bw * .06 * clamp(v)), 44, 22); src(ctx, GREEN); ctx.fill()
                    text(ctx, 'lo que promete internet', 26, '#4c6b5d', 920, 1500, 'bold', 'r')
                    text(ctx, 'lo real', 26, GREEN, 160, 1500, 'black', 'l')
                ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(u))

def scene4(ctx, t, cam):  # advertencia
    tl = t - CUTS[4]
    background(ctx, t, cam)
    with layer(ctx, cam, 1.0):
        u = back(ap(t, 27.85, .55), 1.3)
        if u <= 0: return
        with xf(ctx, 540, 1005, .85 + .15 * u):
            ctx.push_group()
            x0, y0, w, h = -470, -560, 940, 1110
            soft_shadow(ctx, x0, y0, w, h, 44, .25)
            radial(ctx, 0, 0, 700, RED, .10)
            rrect(ctx, x0, y0, w, h, 44); src(ctx, WHITE); ctx.fill()
            ctx.save(); rrect(ctx, x0, y0, w, h, 44); ctx.clip()
            ctx.rectangle(x0, y0, w, 130); src(ctx, RED); ctx.fill(); ctx.restore()
            rrect(ctx, x0, y0, w, h, 44); src(ctx, RED); ctx.set_line_width(8); ctx.stroke()
            warn_tri(ctx, x0 + 92, y0 + 66, 74 * (1 + .06 * math.sin(t * 6)))
            text(ctx, 'ADVERTENCIA', 66, WHITE, x0 + 160, y0 + 64, 'black', 'l')
            # fila 1
            v = back(ap(t, 29.3, .45))
            if v > 0:
                with xf(ctx, -230, -280, v):
                    ctx.arc(0, 0, 150, 0, 6.283); src(ctx, '#fdeeea'); ctx.fill()
                    tooth(ctx, 0, -5, 105, ease_out(ap(t, 29.7, 1.3)), t)
                text(ctx, 'Esmalte dañado', 42, RED, -230, -85, 'black', alpha=clamp(v))
            v = back(ap(t, 31.5, .45))
            if v > 0:
                with xf(ctx, 230, -280, v):
                    ctx.arc(0, 0, 150, 0, 6.283); src(ctx, '#fdeeea'); ctx.fill()
                    ctx.save(); ctx.arc(0, 0, 150, 0, 6.283); ctx.clip()
                    throat(ctx, 0, 10, 95, ease_out(ap(t, 31.8, .8)), t); ctx.restore()
                text(ctx, 'Garganta irritada', 42, RED, 230, -85, 'black', alpha=clamp(v))
            ctx.move_to(x0 + 50, -30); ctx.line_to(x0 + w - 50, -30); src(ctx, RED, .25); ctx.set_line_width(3); ctx.stroke()
            # fila 2
            v = back(ap(t, 33.1, .45))
            if v > 0:
                with xf(ctx, -330, 110, v): glass(ctx, 0, 0, 100, t, 1)
                text(ctx, 'Nunca puro.', 70, RED, -190, 55, 'black', 'l', clamp(v), max_w=620)
            v = back(ap(t, 33.8, .45))
            if v > 0:
                text(ctx, 'Siempre diluido.', 70, GREEN, -190, 145, 'black', 'l', clamp(v), max_w=630)
            ctx.move_to(x0 + 50, 245); ctx.line_to(x0 + w - 50, 245); src(ctx, RED, .25); ctx.set_line_width(3); ctx.stroke()
            # fila 3
            v = back(ap(t, 35.3, .45))
            if v > 0:
                with xf(ctx, -330, 395, v * .95): doctor(ctx, 0, 0, 100)
                text(ctx, '¿Diabetes o reflujo?', 56, RED, -190, 345, 'black', 'l', clamp(v), max_w=630)
            v = back(ap(t, 37.1, .45))
            if v > 0:
                text(ctx, 'Pregunta a tu médico', 56, DARK, -190, 435, 'black', 'l', clamp(v), max_w=630)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(u))

def scene5(ctx, t, cam):  # veredicto
    tl = t - CUTS[5]
    background(ctx, t, cam)
    with layer(ctx, cam, 1.0):
        u = back(ap(t, 38.65, .5))
        if u > 0:
            text(ctx, 'VEREDICTO', 110, DARK, 540, 540, 'black', alpha=clamp(u), scale=.8 + .2 * u)
            ww = tw('VEREDICTO', 110) / 2 + 30
            for sx in (-1, 1):
                ctx.move_to(540 + sx * ww, 545); ctx.line_to(540 + sx * (ww + 90 * clamp(u)), 545)
                src(ctx, GREEN); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        v = ap(t, 39.5, .2)
        if v > 0:
            sc = lerp(2.3, 1.0, ease_out(v))
            if v >= 1:  # polvo del impacto
                d = ap(t, 39.7, .6)
                for k in range(16):
                    a = k / 16 * 6.283; r = 330 + 200 * ease_out(d)
                    ctx.arc(540 + math.cos(a) * r * 1.2, 840 + math.sin(a) * r * .55, 10 * (1 - d), 0, 6.283)
                    src(ctx, RED, .5 * (1 - d)); ctx.fill()
            with xf(ctx, 540, 840, sc, -.09):
                ctx.push_group()
                rrect(ctx, -400, -160, 800, 320, 34); src(ctx, '#fff5f2'); ctx.fill()
                rrect(ctx, -400, -160, 800, 320, 34); src(ctx, RED); ctx.set_line_width(16); ctx.stroke()
                rrect(ctx, -372, -132, 744, 264, 22); src(ctx, RED); ctx.set_line_width(5); ctx.stroke()
                text(ctx, 'NO QUEMA', 118, RED, 0, -50, 'black', max_w=700)
                text(ctx, 'GRASA', 118, RED, 0, 72, 'black', max_w=700)
                # textura de sello
                rr = random.Random(3)
                ctx.set_operator(cairo.OPERATOR_DEST_OUT)
                for k in range(140):
                    ctx.arc(rr.uniform(-400, 400), rr.uniform(-160, 160), rr.uniform(1.5, 5), 0, 6.283)
                    ctx.set_source_rgba(0, 0, 0, rr.uniform(.3, .8)); ctx.fill()
                ctx.set_operator(cairo.OPERATOR_OVER)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(v * 3))
        for i, (t0, lab, fn) in enumerate([(40.95, 'Comida real', plate), (41.55, 'Movimiento', walker)]):
            w_ = back(ap(t, t0, .5))
            if w_ <= 0: continue
            cx = 300 + i * 480
            with xf(ctx, cx, 1300 + (1 - clamp(w_)) * 60, .85 + .15 * w_):
                ctx.push_group()
                card(ctx, -210, -190, 420, 400, 40, WHITE, GREEN, 5)
                fn(ctx, 0, -40, 95 if i == 0 else 105, t)
                text(ctx, lab, 46, DARK, 0, 145, 'black', max_w=380)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(w_))
            s_ = back(ap(t, 42.45 + i * .08, .4), 2.5)
            if s_ > 0:
                with xf(ctx, cx + 175, 1300 - 175, s_):
                    ctx.arc(0, 0, 52, 0, 6.283); src(ctx, GREEN); ctx.fill()
                    ctx.arc(0, 0, 52, 0, 6.283); src(ctx, WHITE); ctx.set_line_width(6); ctx.stroke()
                    text(ctx, 'SÍ', 44, WHITE, 0, 2, 'black')

LOGO = None
def load_logo(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    bg = np.array([243, 248, 239], np.float32)
    d = np.sqrt(((im - bg) ** 2).sum(-1))
    a = np.clip((d - 4) / 26, 0, 1)
    col = np.where(a[..., None] > 0.01, (im - bg * (1 - a[..., None])) / np.maximum(a[..., None], 0.01), 0)
    col = np.clip(col, 0, 255)
    rgba = np.dstack([col, a * 255]).astype(np.uint8)
    return pil2surf(Image.fromarray(rgba, 'RGBA'))

def scene6(ctx, t, cam):  # logo
    tl = t - CUTS[6]
    background(ctx, t, cam)
    with layer(ctx, cam, .6):
        ctx.save(); ctx.translate(540, 880); ctx.rotate(t * .08)
        god_rays(ctx, 0, 0, 0, 6.283 * 11 / 12, 1100, 12, t, AMBER_L, .16 * ease_out(ap(tl, 0, .8)))
        ctx.restore()
        radial(ctx, 540, 880, 560, WHITE, .8)
    with layer(ctx, cam, 1.0):
        u = back(ap(tl, .05, .8), 1.3)
        if u > 0:
            surf, _ = LOGO
            s = 1.0 * (.8 + .2 * u)
            ctx.save(); ctx.translate(540, 900); ctx.scale(s, s)
            ctx.set_source_surface(surf, -540, -540); ctx.get_source().set_filter(cairo.FILTER_BEST)
            ctx.paint_with_alpha(clamp(u)); ctx.restore()
        v = back(ap(t, 43.3, .5))
        if v > 0:
            with xf(ctx, 540, 1480, v):
                rrect(ctx, -230, -55, 460, 110, 55); src(ctx, GREEN); ctx.fill()
                text(ctx, '¡SÍGUEME!', 58, WHITE, 0, 0, 'black')
        v = ap(t, 45.5, .6)
        if v > 0:
            text(ctx, 'Un remedio sin ciencia', 44, DARK, 540, 1620, 'xbold', alpha=v)
            text(ctx, 'es solo una creencia.', 44, GREEN, 540, 1680, 'black', alpha=v)

SCENES = [scene0, scene1, scene2, scene3, scene4, scene5, scene6]

# ---------------------------------------------------------------- HUD
def meter_target(t):
    keys = [(0, 0.0), (3.6, .1), (4.8, .45), (6.6, .5), (8.0, -.1), (9.6, -.2), (11.4, .05), (15.1, .3), (18.4, .4),
            (20.2, .05), (24.7, -.35), (27.0, -.72), (29.5, -.78), (36.0, -.8), (39.6, -.96), (48.7, -.96)]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t < b:
            # cambio rápido al inicio de cada tramo
            return lerp(va, vb, smooth(clamp((t - a) / min(.9, b - a))))
    return keys[-1][1]

def build_meter():
    dt = 1 / 480; k = 70.0; c = 2 * .42 * math.sqrt(k)
    x, v = 0.0, 0.0; out = []; tt = 0.0
    for f in range(N_FRAMES + 2):
        target_t = f / FPS
        while tt < target_t:
            a = k * (meter_target(tt) - x) - c * v; v += a * dt; x += v * dt; tt += dt
        out.append(x)
    return out
METER = None

def draw_meter(ctx, t, f, alpha):
    if alpha <= 0: return
    val = clamp(METER[f] + .015 * math.sin(t * 11) * (abs(METER[f]) < .9), -1.05, 1.05)
    ctx.push_group()
    x, y, w, h = 34, 1600, 420, 290
    card(ctx, x, y, w, h, 34, '#ffffff', None)
    rrect(ctx, x, y, w, h, 34); src(ctx, DARK, .12); ctx.set_line_width(3); ctx.stroke()
    text(ctx, 'MEDIDOR DE VERDAD', 27, DARK, x + w / 2, y + 38, 'black')
    cx, cy, r = x + w / 2, y + 205, 140
    n = 60
    for i in range(n):
        a0 = math.pi + math.pi * i / n; a1 = math.pi + math.pi * (i + 1) / n + .01
        u = i / (n - 1)
        col = mix_col('#8f9c95', TURQ, u * 2) if u < .5 else mix_col(TURQ, GREEN, (u - .5) * 2)
        ctx.arc(cx, cy, r, a0, a1); ctx.set_line_width(30); ctx.set_source_rgba(*col); ctx.stroke()
    for i in range(11):
        a = math.pi + math.pi * i / 10
        ctx.move_to(cx + math.cos(a) * (r - 30), cy + math.sin(a) * (r - 30))
        ctx.line_to(cx + math.cos(a) * (r - (44 if i % 5 == 0 else 38)), cy + math.sin(a) * (r - (44 if i % 5 == 0 else 38)))
        src(ctx, DARK, .5); ctx.set_line_width(4 if i % 5 == 0 else 2); ctx.stroke()
    mito = clamp((-val - .55) / .35); ver = clamp((val - .55) / .35)
    # etiquetas
    for lab, lx, hl, col in [('MITO', cx - r + 30, mito, DARK), ('VERDAD', cx + r - 50, ver, GREEN)]:
        if hl > 0:
            ww = tw(lab, 30) + 28
            rrect(ctx, lx - ww / 2, cy + 26, ww, 46, 23); src(ctx, col, hl); ctx.fill()
        text(ctx, lab, 30, col, lx, cy + 48, 'black', alpha=1 - hl)
        if hl > 0: text(ctx, lab, 30, WHITE, lx, cy + 48, 'black', alpha=hl)
    # aguja
    a = val * math.pi / 2
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(a)
    ctx.move_to(-9, 0); ctx.line_to(0, -(r - 8)); ctx.line_to(9, 0); ctx.close_path()
    src(ctx, DARK); ctx.fill(); ctx.restore()
    ctx.arc(cx, cy, 20, 0, 6.283); src(ctx, DARK); ctx.fill()
    ctx.arc(cx, cy, 8, 0, 6.283); src(ctx, TURQ); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)

def draw_progress(ctx, t):
    u = clamp(t / TOTAL)
    ctx.rectangle(0, 0, W, 14); src(ctx, DARK, .14); ctx.fill()
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0, *hx(GREEN)[:3]); g.add_color_stop_rgb(1, *hx(TURQ)[:3])
    ctx.rectangle(0, 0, W * u, 14); ctx.set_source(g); ctx.fill()
    radial(ctx, W * u, 7, 26, WHITE, .9)

# subtítulos
GREEN_KW = {'vinagre', 'manzana', 'grasa', 'derrite', 'internet', 'verdad', 'ácido', 'acético', 'estudios', 'pequeños', 'bajar',
            'azúcar', 'llenura', 'quemar', 'japón', '1', '2', 'kilos', '3', 'meses', 'poquito', 'siempre', 'diluido',
            'agua', 'médico', 'veredicto', 'comida', 'movimiento', 'sí', 'ciencia', 'remedio', 'sígueme', 'creencia'}
RED_KW = {'puro', 'dañar', 'esmalte', 'dientes', 'irritar', 'garganta', 'diabetes', 'reflujo'}
def norm(w): return w.lower().strip('¿?¡!.,;:')

def build_chunks():
    chunks, cur = [], []
    for i, (w, a, b) in enumerate(WORDS):
        cur.append((w, a, b))
        L = sum(len(x[0]) + 1 for x in cur)
        end = w[-1] in '.,?!' or len(cur) >= 4 or L > 19
        nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
        if nxt and len(nxt[0]) <= 2 and not end: continue
        if end or nxt is None: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for j, c in enumerate(chunks):
        st = c[0][1] - 0.06
        en = chunks[j + 1][0][1] - 0.06 if j + 1 < len(chunks) else c[-1][2] + .5
        en = min(en, c[-1][2] + 0.7)
        out.append((st, en, c))
    return out
CHUNKS = build_chunks()

def word_color(w, a):
    n = norm(w)
    if 39.5 <= a <= 40.3: return RED  # "no quema grasa"
    if n in RED_KW: return RED
    if n in GREEN_KW: return GREEN
    return INK

def draw_subs(ctx, t):
    for (st, en, c) in CHUNKS:
        if not (st <= t < en): continue
        size = 84
        sp = tw(' ', size) + 14
        lines, cur, cw = [], [], 0
        for (w, a, b) in c:
            ww = tw(w, size)
            if cur and cw + sp + ww > 940: lines.append((cur, cw)); cur, cw = [], 0
            cw = cw + (sp if cur else 0) + ww; cur.append((w, a, b, ww))
        lines.append((cur, cw))
        k_in = ease_out((t - st) / .18); k_out = clamp((en - t) / .12)
        al = clamp(k_in) * k_out
        y0 = 250 - (len(lines) - 1) * 52
        for li, (ln, lw) in enumerate(lines):
            x = 540 - lw / 2; y = y0 + li * 104 + (1 - clamp(k_in)) * 18
            for (w, a, b, ww) in ln:
                pop = 1 + .12 * math.sin(math.pi * clamp((t - a) / .22)) if t >= a else 1
                said = t >= a - .02
                col = word_color(w, a)
                # sombra suave
                text(ctx, w, size, '#1f4d3a', x + ww / 2 + 2, y + 6, 'black', 'c', al * .10, pop, stroke=10, scol='#1f4d3a')
                text(ctx, w, size, col, x + ww / 2, y, 'black', 'c', al * (1 if said else .55), pop, stroke=9, scol=WHITE)
                x += ww + sp
        break

# ---------------------------------------------------------------- composición
VIG = None
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    v = 1 - .20 * np.clip(d - .35, 0, 1.2) ** 1.6
    # tono cálido muy leve
    return np.dstack([v * .985, v, v * 1.0])[..., :3].astype(np.float32)  # BGR

def new_surface():
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)

def render_scene(i, t):
    s = new_surface(); ctx = cairo.Context(s)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    SCENES[i](ctx, t, cam_for(i, t))
    s.flush()
    return np.ndarray((H, W, 4), np.uint8, s.get_data()).copy()

def zoom_blur(arr, scale, blur):
    im = Image.frombuffer('RGBA', (W, H), arr.tobytes(), 'raw', 'RGBA', 0, 1)
    if scale != 1.0:
        cx, cy = W / 2, H / 2; a = 1 / scale
        im = im.transform((W, H), Image.AFFINE, (a, 0, cx - cx * a, 0, a, cy - cy * a), resample=Image.BICUBIC)
    if blur > .3:
        sm = im.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur / 2))
        im = sm.resize((W, H), Image.BICUBIC)
    return np.asarray(im, dtype=np.uint8)

def scene_index(t):
    for i in range(len(SCENES)):
        if CUTS[i] <= t < CUTS[i + 1]: return i
    return len(SCENES) - 1

def frame(f):
    t = f / FPS
    i = scene_index(t)
    # transiciones con zoom + desenfoque
    arr = None
    for b_i in range(1, len(SCENES)):
        b = CUTS[b_i]
        if b - TW <= t < b + TW:
            u = (t - (b - TW)) / (2 * TW); e = ease_io(u)
            A = zoom_blur(render_scene(b_i - 1, t), 1 + .32 * e, 22 * math.sin(math.pi * min(1, e * 1.0)) + 16 * e)
            B = zoom_blur(render_scene(b_i, t), 1 + .22 * (1 - e), 22 * (1 - e))
            m = smooth((u - .3) / .4)
            arr = (A.astype(np.float32) * (1 - m) + B.astype(np.float32) * m)
            break
    if arr is None:
        arr = render_scene(i, t).astype(np.float32)
    # viñeta suave
    arr[..., :3] *= VIG
    # destello inicial / final
    buf = np.ascontiguousarray(np.clip(arr, 0, 255).astype(np.uint8))
    s = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, W, H, W * 4)
    ctx = cairo.Context(s)
    if t < 2.2:
        k = math.sin(math.pi * clamp((t - .15) / 1.6)) ** 1.5
        flare(ctx, lerp(-100, 1180, ease_io(clamp((t - .1) / 1.8))), 1330, k, t)
    if CUTS[6] <= t < CUTS[6] + 2.0:
        k = math.sin(math.pi * clamp((t - CUTS[6] - .1) / 1.5)) ** 1.5
        flare(ctx, lerp(1150, -80, ease_io(clamp((t - CUTS[6]) / 1.7))), 620, k * .9, t)
    # luz ámbar global en la escena de la botella
    # HUD
    draw_progress(ctx, t)
    meter_alpha = 1 - ap(t, CUTS[6] - .1, .5)
    draw_meter(ctx, t, f, ease_out(ap(t, .3, .6)) * meter_alpha)
    draw_subs(ctx, t)
    # fundido final a fondo para empalmar con el cierre
    fo = ap(t, TOTAL - .4, .4)
    if fo > 0:
        src(ctx, BG, fo); ctx.paint()
    s.flush()
    out = np.ndarray((H, W, 4), np.uint8, s.get_data())
    # grano de película leve (a media resolución -> grano más orgánico)
    rng = np.random.default_rng(1000 + f)
    g = rng.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    o = np.clip(out[..., :3].astype(np.float32) + g, 0, 255).astype(np.uint8)
    out = np.dstack([o, np.full((H, W, 1), 255, np.uint8)])
    return out.tobytes()

def init_worker(logo_path):
    global LOGO, METER, VIG
    LOGO = load_logo(logo_path); METER = build_meter(); VIG = vignette()

def worker(args):
    k, f0, f1, outp, logo = args
    init_worker(logo)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '6', '-pix_fmt', 'yuv444p', outp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(frame(f))
        if (f - f0) % 48 == 0: print(f'[w{k}] {f - f0}/{f1 - f0}', flush=True)
    p.stdin.close(); p.wait()
    return outp

def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument('--audio', required=True); ap_.add_argument('--logo', required=True)
    ap_.add_argument('--outro', required=True); ap_.add_argument('--music', default=''); ap_.add_argument('--out', required=True)
    ap_.add_argument('--work', default='/tmp/vinagre_work'); ap_.add_argument('--jobs', type=int, default=os.cpu_count())
    ap_.add_argument('--preview', type=str, default='')
    a = ap_.parse_args()
    os.makedirs(a.work, exist_ok=True)
    if a.preview:  # frames sueltos para revisar
        init_worker(a.logo)
        for tt in a.preview.split(','):
            f = int(float(tt) * FPS)
            arr = np.frombuffer(frame(f), np.uint8).reshape(H, W, 4)[..., [2, 1, 0]]
            Image.fromarray(arr).save(os.path.join(a.work, f'prev_{float(tt):05.2f}.png'))
        return
    n = a.jobs * 2
    step = math.ceil(N_FRAMES / n)
    jobs = [(k, k * step, min(N_FRAMES, (k + 1) * step), os.path.join(a.work, f'part{k:02d}.mp4'), a.logo) for k in range(n)]
    with Pool(a.jobs) as pool:
        parts = pool.map(worker, jobs, chunksize=1)
    lst = os.path.join(a.work, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    dur = N_FRAMES / FPS
    fc = (f"[0:v]setsar=1,format=yuv420p[a];"
          f"[1:v]fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p[b];"
          f"[a][b]concat=n=2:v=1:a=0[v];"
          f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=4dB,apad,atrim=0:{dur:.4f}[va];"
          f"[1:a]aresample=48000,aformat=channel_layouts=stereo[ca];")
    total = dur + 4.0
    if a.music:  # música de fondo con ducking bajo la voz; se desvanece al entrar el cierre
        fc += (f"[va][ca]concat=n=2:v=0:a=1,asplit=2[narr][key];"
               f"[3:a]aresample=48000,aformat=channel_layouts=stereo,volume=-9dB,afade=t=in:d=0.6,"
               f"afade=t=out:st={dur:.3f}:d=1.4,apad,atrim=0:{total:.3f}[mus];"
               f"[mus][key]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350:makeup=1[duck];"
               f"[narr][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000[aout]")
    else:
        fc += "[va][ca]concat=n=2:v=0:a=1[aout]"
    cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', a.outro, '-i', a.audio] + (['-i', a.music] if a.music else []) + [
           '-filter_complex', fc, '-map', '[v]', '-map', '[aout]',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
           '-r', str(FPS), '-tune', 'film', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-movflags', '+faststart', a.out]
    subprocess.run(cmd, check=True)
    print('OK', a.out)

if __name__ == '__main__':
    main()
