#!/usr/bin/env python3
"""La Ciencia del Remedio — "¿La manzanilla borra las ojeras?"
Infografía médica 2D: pycairo + Pillow + numpy, codificada con ffmpeg en paralelo.

Uso:  python3 render.py            -> render completo + export final
      python3 render.py --still T  -> PNG de prueba en el segundo T
"""
import json, math, os, random, subprocess, sys
from multiprocessing import Process

import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "assets")
BUILD = os.path.join(ROOT, "build")
W, H, FPS = 1080, 1920, 24
DUR = 54.0
NF = int(round(DUR * FPS))
PI = math.pi

# ---------------------------------------------------------------- palette
def hx(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

BG, G, DG, TQ, RED = "#f3f8ef", "#3fa34d", "#1f4d3a", "#7fd3c4", "#e5482f"
WHITE, INK = "#ffffff", "#111111"

def col(c, h, a=1.0):
    r, g, b = hx(h)
    c.set_source_rgba(r, g, b, a)

def rgba255(h, a=1.0):
    r, g, b = hx(h)
    return (int(r * 255), int(g * 255), int(b * 255), int(a * 255))

# ---------------------------------------------------------------- easing
def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def prog(t, a, b):
    return cl((t - a) / (b - a))

def eo(x):
    x = cl(x); return 1 - (1 - x) ** 3

def eio(x):
    x = cl(x); return x * x * (3 - 2 * x)

def eback(x, s=1.70158):
    x = cl(x)
    if x <= 0.02:
        return 0.0
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

def pop(t, t0, d=0.45):
    return eback(prog(t, t0, t0 + d))

def fade(t, t0, d=0.25):
    return eo(prog(t, t0, t0 + d))

# ---------------------------------------------------------------- text
FONTS = {w: os.path.join(A, "fonts", f"M{w}.ttf") for w in (600, 700, 800, 900)}
_fonts, _tc = {}, {}

def font(w, s):
    k = (w, s)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(FONTS[w], s)
    return _fonts[k]

def pil2cairo(img):
    a = np.asarray(img.convert("RGBA")).astype(np.uint16)
    al = a[..., 3]
    out = np.empty((img.height, img.width, 4), np.uint8)
    for i, ch in ((0, 2), (1, 1), (2, 0)):
        out[..., i] = (a[..., ch] * al // 255).astype(np.uint8)
    out[..., 3] = al
    surf = cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, img.width, img.height, img.width * 4)
    return surf, out

def tsurf(s, size, color=INK, weight=900, stroke=0, scol=WHITE, alpha=1.0):
    key = (s, size, color, weight, stroke, scol, alpha)
    if key in _tc:
        return _tc[key][0]
    f = font(weight, size)
    asc, desc = f.getmetrics()
    bb = f.getbbox(s, stroke_width=stroke)
    pad = stroke + 6
    w = max(1, bb[2] - bb[0] + 2 * pad)
    h = asc + desc + 2 * pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    d.text((pad - bb[0], pad), s, font=f, fill=rgba255(color, alpha),
           stroke_width=stroke, stroke_fill=rgba255(scol, alpha))
    _tc[key] = pil2cairo(img)
    return _tc[key][0]

def blit(c, surf, x, y, anchor="c", scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.02:
        return
    w, h = surf.get_width(), surf.get_height()
    ox = {"c": -w / 2, "l": 0, "r": -w}[anchor]
    c.save()
    c.translate(x, y)
    if rot:
        c.rotate(rot)
    if scale != 1:
        c.scale(scale, scale)
    c.set_source_surface(surf, ox, -h / 2)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint_with_alpha(alpha)
    c.restore()

def text(c, s, x, y, size, color=INK, weight=900, anchor="c", scale=1.0, alpha=1.0, rot=0.0, stroke=0, scol=WHITE):
    blit(c, tsurf(s, size, color, weight, stroke, scol), x, y, anchor, scale, alpha, rot)

def twidth(s, size, weight=900):
    return font(weight, size).getlength(s)

# ---------------------------------------------------------------- primitives
def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -PI / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, PI / 2)
    c.arc(x + r, y + h - r, r, PI / 2, PI)
    c.arc(x + r, y + r, r, PI, 1.5 * PI)
    c.close_path()

def shadow(c, x, y, w, h, r, a=0.16, spread=22, dy=16):
    n = 9
    for i in range(n):
        k = i / (n - 1)
        s = spread * (1 - k)
        rrect(c, x - s, y - s + dy, w + 2 * s, h + 2 * s, r + s)
        col(c, DG, a / n * 1.6)
        c.fill()

def card(c, x, y, w, h, r=34, fill=WHITE, border=None, bw=6, a=1.0, sh=0.16):
    if sh:
        shadow(c, x, y, w, h, r, sh * a)
    rrect(c, x, y, w, h, r)
    col(c, fill, a)
    c.fill_preserve()
    if border:
        c.set_line_width(bw)
        col(c, border, a)
        c.stroke()
    else:
        c.new_path()

def ellipse(c, x, y, rx, ry, rot=0.0):
    if rx < 0.3 or ry < 0.3:
        return
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(rx, ry)
    c.new_sub_path()
    c.arc(0, 0, 1, 0, 2 * PI)
    c.restore()

def circle(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, r, 0, 2 * PI)

def glow(c, x, y, r, h, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    rr, gg, bb = hx(h)
    g.add_color_stop_rgba(0, rr, gg, bb, a)
    g.add_color_stop_rgba(1, rr, gg, bb, 0)
    c.set_source(g)
    circle(c, x, y, r)
    c.fill()

def snowflake(c, x, y, r, lw=6, h=WHITE, a=1.0, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    col(c, h, a)
    c.set_line_width(lw)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(6):
        c.save()
        c.rotate(i * PI / 3)
        c.move_to(0, 0); c.line_to(0, -r)
        for f in (0.45, 0.72):
            c.move_to(0, -r * f); c.line_to(-r * 0.22, -r * (f + 0.2))
            c.move_to(0, -r * f); c.line_to(r * 0.22, -r * (f + 0.2))
        c.stroke()
        c.restore()
    c.restore()

def check_mark(c, x, y, s, p, h=G, lw=12):
    if p <= 0:
        return
    pts = [(-0.45, 0.0), (-0.12, 0.33), (0.5, -0.38)]
    c.save(); c.translate(x, y)
    col(c, h); c.set_line_width(lw)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    l1 = math.dist(pts[0], pts[1]); l2 = math.dist(pts[1], pts[2]); L = (l1 + l2) * p
    c.move_to(pts[0][0] * s, pts[0][1] * s)
    if L <= l1:
        k = L / l1
        c.line_to((pts[0][0] + (pts[1][0] - pts[0][0]) * k) * s, (pts[0][1] + (pts[1][1] - pts[0][1]) * k) * s)
    else:
        c.line_to(pts[1][0] * s, pts[1][1] * s)
        k = (L - l1) / l2
        c.line_to((pts[1][0] + (pts[2][0] - pts[1][0]) * k) * s, (pts[1][1] + (pts[2][1] - pts[1][1]) * k) * s)
    c.stroke(); c.restore()

def cross_mark(c, x, y, s, h=RED, lw=12):
    c.save(); c.translate(x, y); col(c, h); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-s, -s); c.line_to(s, s); c.move_to(s, -s); c.line_to(-s, s); c.stroke(); c.restore()

def badge(c, x, y, r, fill, kind, p=1.0):
    if p <= 0:
        return
    c.save(); c.translate(x, y); c.scale(p, p)
    circle(c, 0, 0, r + 5); col(c, WHITE); c.fill()
    circle(c, 0, 0, r); col(c, fill); c.fill()
    if kind == "check":
        check_mark(c, 0, 2, r * 1.15, 1.0, WHITE, r * 0.26)
    else:
        cross_mark(c, 0, 0, r * 0.42, WHITE, r * 0.26)
    c.restore()

# ---- illustrations
def chamomile(c, x, y, r, rot=0.0, petals=18, a=1.0):
    if r < 2:
        return
    c.save(); c.translate(x, y); c.rotate(rot)
    for i in range(petals):
        ang = i * 2 * PI / petals
        ellipse(c, math.cos(ang) * r * 0.6, math.sin(ang) * r * 0.6, r * 0.42, r * 0.135, ang)
        col(c, WHITE, a); c.fill_preserve()
        col(c, "#cfdcc8", a); c.set_line_width(max(1.5, r * 0.012)); c.stroke()
        c.move_to(math.cos(ang) * r * 0.32, math.sin(ang) * r * 0.32)
        c.line_to(math.cos(ang) * r * 0.78, math.sin(ang) * r * 0.78)
        col(c, "#e6eee2", a); c.set_line_width(max(1, r * 0.01)); c.stroke()
    g = cairo.RadialGradient(-r * 0.1, -r * 0.12, r * 0.02, 0, 0, r * 0.36)
    g.add_color_stop_rgba(0, 1, 0.9, 0.42, a)
    g.add_color_stop_rgba(1, 0.93, 0.62, 0.1, a)
    circle(c, 0, 0, r * 0.34); c.set_source(g); c.fill()
    rng = random.Random(3)
    for _ in range(40):
        ang = rng.random() * 2 * PI; d = math.sqrt(rng.random()) * r * 0.3
        circle(c, math.cos(ang) * d, math.sin(ang) * d, r * 0.018)
        col(c, "#c97f0f", 0.55 * a); c.fill()
    c.restore()

def teabag(c, x, y, s=1.0, rot=0.0, frost=0.0, string=900, used=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    if string:
        col(c, "#b9a47a", a); c.set_line_width(4)
        c.move_to(0, -112); c.curve_to(10, -300, -10, -500, 0, -112 - string); c.stroke()
    shadow(c, -92, -110, 184, 225, 24, 0.14 * a, 14, 12)
    rrect(c, -92, -110, 184, 225, 24)
    g = cairo.LinearGradient(-92, -110, 92, 115)
    p1, p2 = ("#f4ead4", "#e8d8b3") if used < 0.5 else ("#d8bd8c", "#b88d55")
    g.add_color_stop_rgb(0, *hx(p1)); g.add_color_stop_rgb(1, *hx(p2))
    c.set_source(g); c.fill_preserve()
    col(c, "#cdb688", a); c.set_line_width(4); c.stroke()
    # sealed top band
    c.rectangle(-92, -110, 184, 32); col(c, "#e2cfa3", a); c.fill()
    c.move_to(-92, -78)
    for i in range(12):
        c.line_to(-92 + (i + 0.5) * 184 / 12, -70); c.line_to(-92 + (i + 1) * 184 / 12, -78)
    c.line_to(92, -110); c.line_to(-92, -110); c.close_path(); col(c, "#e2cfa3", a); c.fill()
    rrect(c, -14, -108, 28, 14, 3); col(c, "#a7adb0", a); c.fill()
    rng = random.Random(11)
    for _ in range(46):
        px, py = rng.uniform(-75, 75), rng.uniform(-55, 100)
        circle(c, px, py, rng.uniform(2, 4.5))
        col(c, rng.choice(["#c9b36b", "#9fb46a", "#d9b44a"]), 0.55 * a); c.fill()
    chamomile(c, 0, 28, 42, 0.3, 12, a)
    if used > 0:
        ellipse(c, 15, 40, 60, 45, 0.4); col(c, "#8a5a2b", 0.35 * used * a); c.fill()
    if frost > 0:
        rrect(c, -92, -110, 184, 225, 24)
        g = cairo.LinearGradient(-92, -110, 92, 115)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.55 * frost * a)
        g.add_color_stop_rgba(0.5, *hx(TQ), 0.18 * frost * a)
        g.add_color_stop_rgba(1, 1, 1, 1, 0.4 * frost * a)
        c.set_source(g); c.fill()
        rng = random.Random(5)
        for _ in range(9):
            snowflake(c, rng.uniform(-75, 75), rng.uniform(-90, 100), rng.uniform(8, 16), 2.5, WHITE, 0.9 * frost * a, rng.random())
    c.restore()

def ice_cube(c, x, y, s, rot=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    glow(c, 0, 0, 120, TQ, 0.35 * a)
    rrect(c, -60, -60, 120, 120, 22)
    g = cairo.LinearGradient(-60, -60, 60, 60)
    g.add_color_stop_rgba(0, 0.93, 0.99, 0.98, 0.95 * a)
    g.add_color_stop_rgba(1, *hx(TQ), 0.95 * a)
    c.set_source(g); c.fill_preserve()
    col(c, "#4fb3a3", a); c.set_line_width(5); c.stroke()
    rrect(c, -44, -46, 40, 16, 8); col(c, WHITE, 0.85 * a); c.fill()
    rrect(c, -46, -24, 14, 40, 7); col(c, WHITE, 0.6 * a); c.fill()
    c.restore()

def spoon(c, x, y, s, rot=0.0, frost=1.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    glow(c, 0, 0, 230, TQ, 0.35 * frost * a)
    # handle
    c.move_to(90, -14); c.curve_to(250, -22, 420, -30, 560, -34)
    c.curve_to(590, -35, 600, 0, 572, 6)
    c.curve_to(430, 10, 250, 14, 90, 16); c.close_path()
    g = cairo.LinearGradient(0, -40, 0, 20)
    g.add_color_stop_rgba(0, 0.93, 0.95, 0.96, a); g.add_color_stop_rgba(0.5, 0.7, 0.75, 0.78, a)
    g.add_color_stop_rgba(1, 0.86, 0.89, 0.9, a)
    c.set_source(g); c.fill_preserve(); col(c, "#7f8c92", a); c.set_line_width(3); c.stroke()
    # bowl
    ellipse(c, 0, 0, 125, 82)
    g = cairo.RadialGradient(-30, -25, 10, 0, 0, 130)
    g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(0.6, 0.78, 0.83, 0.86, a)
    g.add_color_stop_rgba(1, 0.55, 0.62, 0.66, a)
    c.set_source(g); c.fill_preserve(); col(c, "#7f8c92", a); c.set_line_width(4); c.stroke()
    ellipse(c, -40, -30, 40, 14, -0.3); col(c, WHITE, 0.8 * a); c.fill()
    if frost > 0:
        ellipse(c, 0, 0, 125, 82)
        col(c, TQ, 0.22 * frost * a); c.fill()
        rng = random.Random(9)
        for _ in range(12):
            snowflake(c, rng.uniform(-100, 520), rng.uniform(-40, 40) if rng.random() < .5 else rng.uniform(-60, 60),
                      rng.uniform(6, 13), 2.2, WHITE, 0.95 * frost * a, rng.random())
    c.restore()

def flask_outline(c, x, y, s, kind, rot):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    if kind == 0:   # erlenmeyer
        c.move_to(-14, -60); c.line_to(-14, -20); c.line_to(-46, 50); c.curve_to(-50, 60, -44, 62, -36, 62)
        c.line_to(36, 62); c.curve_to(44, 62, 50, 60, 46, 50); c.line_to(14, -20); c.line_to(14, -60)
        c.move_to(-22, -60); c.line_to(22, -60)
    elif kind == 1:  # test tube
        c.move_to(-14, -64); c.line_to(-14, 46); c.arc_negative(0, 46, 14, PI, 0); c.line_to(14, -64)
        c.move_to(-20, -64); c.line_to(20, -64)
    elif kind == 2:  # round flask
        c.move_to(-12, -64); c.line_to(-12, -28); c.arc_negative(0, 14, 44, -1.85, -1.29 + 2 * PI - 2 * PI)
        c.new_sub_path(); circle(c, 0, 14, 44); c.move_to(12, -28); c.line_to(12, -64)
        c.move_to(-18, -64); c.line_to(18, -64)
    else:            # beaker
        c.move_to(-40, -50); c.line_to(-36, 56); c.line_to(36, 56); c.line_to(40, -50)
        for i in range(3):
            c.move_to(-36, -20 + i * 22); c.line_to(-22, -20 + i * 22)
    c.restore()

# ---------------------------------------------------------------- static layers
BGW, BGH, BGOX, BGOY = W + 360, H + 440, -180, -220

def make_bg():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BGW, BGH)
    c = cairo.Context(s)
    col(c, BG); c.paint()
    g = cairo.RadialGradient(BGW / 2, BGH * 0.45, 50, BGW / 2, BGH * 0.45, BGH * 0.7)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.55); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g); c.paint()
    rng = random.Random(21)
    cols, rows = 4, 7
    for i in range(cols):
        for j in range(rows):
            x = (i + 0.5) * BGW / cols + rng.uniform(-90, 90)
            y = (j + 0.5) * BGH / rows + rng.uniform(-80, 80)
            k = rng.randrange(4); s_ = rng.uniform(1.0, 1.9); r = rng.uniform(-0.35, 0.35)
            flask_outline(c, x, y, s_, k, r)
            col(c, DG, 0.065); c.set_line_width(4.5 / s_ * 1.4)
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
            for _ in range(2):
                circle(c, x + rng.uniform(-50, 50), y + rng.uniform(-90, -40), rng.uniform(4, 9))
                col(c, TQ, 0.12); c.fill()
    # molecule hexagons
    for _ in range(10):
        x, y, r = rng.uniform(0, BGW), rng.uniform(0, BGH), rng.uniform(20, 34)
        c.new_path()
        for k in range(7):
            a = k * PI / 3 + PI / 6
            (c.move_to if k == 0 else c.line_to)(x + r * math.cos(a), y + r * math.sin(a))
        col(c, G, 0.06); c.set_line_width(3.5); c.stroke()
    return s

def make_frost():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    for (cx, cy) in ((0, 0), (W, 0), (0, H), (W, H)):
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, 620)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.75); g.add_color_stop_rgba(0.35, *hx(TQ), 0.3)
        g.add_color_stop_rgba(1, *hx(TQ), 0)
        c.set_source(g); c.paint()
    for (x0, x1, y) in ((0, W, 0), (0, W, H)):
        g = cairo.LinearGradient(0, y, 0, abs(y - 160))
        g.add_color_stop_rgba(0, 1, 1, 1, 0.4); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.rectangle(0, min(y, y - 160 if y else 0), W, 160); c.fill()
    rng = random.Random(4)
    c.set_line_cap(cairo.LINE_CAP_ROUND)

    def branch(x, y, ang, ln, d):
        if d == 0 or ln < 6:
            return
        x2, y2 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
        c.move_to(x, y); c.line_to(x2, y2)
        c.set_line_width(max(1.0, d * 0.9)); c.set_source_rgba(1, 1, 1, 0.22 + 0.1 * d); c.stroke()
        for f in (0.4, 0.75):
            bx, by = x + math.cos(ang) * ln * f, y + math.sin(ang) * ln * f
            branch(bx, by, ang + 0.9 + rng.uniform(-.2, .2), ln * 0.42, d - 1)
            branch(bx, by, ang - 0.9 + rng.uniform(-.2, .2), ln * 0.42, d - 1)
        branch(x2, y2, ang + rng.uniform(-.4, .4), ln * 0.6, d - 1)

    for (cx, cy, base) in ((0, 0, PI / 4), (W, 0, 3 * PI / 4), (0, H, -PI / 4), (W, H, -3 * PI / 4)):
        for _ in range(9):
            off = rng.uniform(-PI / 4, PI / 4)
            sx = cx + (rng.uniform(0, 260) if cx == 0 else -rng.uniform(0, 260))
            sy = cy + (rng.uniform(0, 260) if cy == 0 else -rng.uniform(0, 260))
            branch(sx, sy, base + off, rng.uniform(60, 120), 4)
    return s

def make_vignette():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.save(); c.translate(W / 2, H / 2); c.scale(1.0, H / W)
    g = cairo.RadialGradient(0, 0, W * 0.38, 0, 0, W * 0.98)
    g.add_color_stop_rgba(0, *hx(DG), 0); g.add_color_stop_rgba(1, *hx(DG), 0.26)
    c.set_source(g); c.paint(); c.restore()
    return s

def make_logo():
    im = Image.open(os.path.join(A, "logo.png")).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    bgc = a[5, 5]
    d = np.abs(a - bgc).max(axis=2)
    alpha = np.clip(d / 45.0, 0, 1)
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    bbox = img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    img = img.crop((bbox[0] - 20, bbox[1] - 20, bbox[2] + 20, bbox[3] + 20))
    sc = 860 / img.width
    img = img.resize((int(img.width * sc), int(img.height * sc)), Image.LANCZOS)
    return pil2cairo(img)

# ---------------------------------------------------------------- timeline
SCENES = [  # (start, end, name)
    (0.00, 5.85, "hook"),
    (5.85, 13.45, "question"),
    (13.45, 21.10, "skin"),
    (21.10, 28.65, "flower"),
    (28.65, 38.05, "warning"),
    (38.05, 40.65, "verdict"),
    (40.65, 48.20, "clipboard"),
    (48.20, DUR, "logo"),
]
TR = 0.32

METER_KEYS = [  # (time, target)  0 = MITO, 1 = VERDAD
    (0.0, 0.5), (4.4, 0.62), (6.3, 0.5), (11.1, 0.3), (18.4, 0.24), (22.2, 0.62),
    (25.5, 0.5), (29.3, 0.42), (38.3, 1.0), (38.75, 0.12), (39.2, 0.43),
]

def meter_target(t):
    v = METER_KEYS[0][1]
    for kt, kv in METER_KEYS:
        if t >= kt:
            v = kv
    return v

def simulate_meter():
    vals, x, v = [], 0.5, 0.0
    sub = 8
    dt = 1 / FPS / sub
    for f in range(NF):
        for s in range(sub):
            t = (f * sub + s) * dt
            tgt = meter_target(t)
            a = 55 * (tgt - x) - 8.5 * v
            v += a * dt; x += v * dt
        vals.append(x)
    return vals

def cold_level(t):
    up = eio(prog(t, 0.0, 1.2)) * 0.45
    up = max(up, eio(prog(t, 5.6, 7.9)))
    down = 1 - eio(prog(t, 20.7, 21.5))
    return up * down

# ---------------------------------------------------------------- subtitles
GREEN_W = {"manzanilla", "fría", "frío", "ojeras", "desaparecen", "truco", "contrae", "vasos", "sanguíneos",
           "hinchazón", "cuchara", "apigenina", "antiinflamatorio", "estudios", "veredicto", "alivia",
           "sueño", "genética", "piel", "ciencia", "remedio", "creencia", "sígueme", "mismo"}
RED_W = {"cuidado", "alérgico", "margaritas", "polen", "irritarte", "nunca", "reutilizadas", "rojo",
         "picazón", "médico"}

def norm(w):
    return w.lower().strip("¿?¡!,.;:")

def build_chunks():
    words = json.load(open(os.path.join(A, "words.json")))
    chunks, cur = [], []
    for i, (w, s, e) in enumerate(words):
        cur.append((w.rstrip(",.;"), s, e))
        txt = " ".join(x[0] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = w[-1] in ",.?" or len(cur) >= 4 or len(txt) >= 19 or (nxt and nxt[1] - e > 0.45)
        if brk or nxt is None:
            chunks.append(cur); cur = []
    out = []
    for i, ch in enumerate(chunks):
        start = ch[0][1] - 0.06
        end = ch[-1][2] + 0.5
        if i + 1 < len(chunks):
            end = min(end if chunks[i + 1][0][1] - ch[-1][2] > 0.6 else chunks[i + 1][0][1] - 0.06, chunks[i + 1][0][1] - 0.06)
        out.append((start, end, ch))
    return out

def draw_subs(c, t, chunks):
    SZ, MAXW = 78, 980
    for (s, e, ch) in chunks:
        if not (s <= t < e):
            continue
        a = fade(t, s, 0.12) * (1 - prog(t, e - 0.08, e))
        dy = 18 * (1 - eo(prog(t, s, s + 0.18)))
        items = []
        for (w, ws, we) in ch:
            n = norm(w)
            colr = RED if n in RED_W else G if n in GREEN_W else INK
            surf = tsurf(w, SZ, colr, 900, 9, WHITE)
            items.append((surf, ws, we))
        sp = SZ * 0.32
        lines, line, lw = [], [], 0
        for it in items:
            wdt = it[0].get_width() - 30
            if line and lw + sp + wdt > MAXW:
                lines.append((line, lw)); line, lw = [], 0
            lw += (sp if line else 0) + wdt
            line.append((it, wdt))
        if line:
            lines.append((line, lw))
        y = 170 if len(lines) == 1 else 140
        for (line, lw) in lines:
            x = 540 - lw / 2
            for (surf, ws, we), wdt in line:
                k = prog(t, ws, ws + 0.28)
                sc = 1 + 0.10 * math.sin(PI * k) if 0 < k < 1 else 1.0
                # soft drop shadow
                blit(c, surf, x + wdt / 2 + 3, y + dy + 6, "c", sc, a * 0.18)
                blit(c, surf, x + wdt / 2, y + dy, "c", sc, a)
                x += wdt + sp
            y += SZ * 1.12

# ---------------------------------------------------------------- HUD
def draw_progress(c, t):
    p = cl(t / DUR)
    rrect(c, 40, 34, 1000, 14, 7); col(c, DG, 0.14); c.fill()
    if p > 0:
        g = cairo.LinearGradient(40, 0, 1040, 0)
        g.add_color_stop_rgb(0, *hx(G)); g.add_color_stop_rgb(1, *hx(TQ))
        rrect(c, 40, 34, max(14, 1000 * p), 14, 7); c.set_source(g); c.fill()
        glow(c, 40 + 1000 * p, 41, 30, TQ, 0.6)
        circle(c, 40 + 1000 * p, 41, 10); col(c, WHITE); c.fill()
        circle(c, 40 + 1000 * p, 41, 6); col(c, G); c.fill()

def meter_arc_colors():
    return [(0.0, "#9aa8a1"), (0.5, TQ), (1.0, G)]

def mix(h1, h2, k):
    a, b = hx(h1), hx(h2)
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))

def arc_color(v):
    st = meter_arc_colors()
    for i in range(len(st) - 1):
        if st[i][0] <= v <= st[i + 1][0]:
            return mix(st[i][1], st[i + 1][1], (v - st[i][0]) / (st[i + 1][0] - st[i][0]))
    return hx(st[-1][1])

def gauge(c, cx, cy, r, th, v, label_size=24, needle_w=8, a=1.0):
    n = 60
    for i in range(n):
        a0 = PI + PI * i / n; a1 = PI + PI * (i + 1.02) / n
        c.new_path(); c.arc(cx, cy, r, a0, a1)
        c.set_source_rgba(*arc_color((i + 0.5) / n), a); c.set_line_width(th); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(5):
        ang = PI + PI * k / 4
        c.move_to(cx + math.cos(ang) * (r - th * 0.9), cy + math.sin(ang) * (r - th * 0.9))
        c.line_to(cx + math.cos(ang) * (r - th * 1.25), cy + math.sin(ang) * (r - th * 1.25))
        col(c, DG, 0.35 * a); c.set_line_width(max(2, th * 0.12)); c.stroke()
    ang = PI + PI * cl(v, -0.05, 1.05)
    L = r - th * 0.3
    c.move_to(cx, cy); c.line_to(cx + math.cos(ang) * L, cy + math.sin(ang) * L)
    col(c, DG, a); c.set_line_width(needle_w); c.stroke()
    circle(c, cx, cy, needle_w * 1.7); col(c, DG, a); c.fill()
    circle(c, cx, cy, needle_w * 0.7); col(c, WHITE, a); c.fill()
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    text(c, "MITO", cx - r, cy + th * 0.5 + label_size * 0.95, label_size, DG, 800, alpha=a)
    text(c, "VERDAD", cx + r, cy + th * 0.5 + label_size * 0.95, label_size, G, 900, alpha=a)

def draw_meter(c, t, v, a=1.0):
    x, y, w, h = 34, 1668, 432, 222
    card(c, x, y, w, h, 30, WHITE, None, 0, 0.93 * a, 0.14)
    text(c, "MEDIDOR DE VERDAD", x + w / 2, y + 30, 25, DG, 900, alpha=a)
    gauge(c, x + w / 2, y + 168, 112, 24, v, 22, 7, a)

# ---------------------------------------------------------------- camera
CAM = {"push": 0.0, "zoom": 0.0, "dx": 0.0, "dy": 0.0, "sx": 0.0, "sy": 0.0}

class cam:
    def __init__(self, c, depth=1.0):
        self.c, self.d = c, depth

    def __enter__(self):
        c = self.c
        c.save()
        k = 1 + CAM["push"] * self.d + CAM["zoom"]
        c.translate(540 + CAM["sx"], 1000 + CAM["sy"])
        c.scale(k, k)
        c.translate(-540 + CAM["dx"] * self.d, -1000 + CAM["dy"] * self.d)

    def __exit__(self, *a):
        self.c.restore()

# ---------------------------------------------------------------- scenes
def sc_hook(c, t, u):
    # framed portrait
    with cam(c, 1.0):
        x0, y0, w0, h0 = 120, 400, 840, 830
        shadow(c, x0, y0, w0, h0, 60, 0.2)
        rrect(c, x0, y0, w0, h0, 60); c.save(); c.clip()
        g = cairo.LinearGradient(0, y0, 0, y0 + h0)
        g.add_color_stop_rgb(0, *hx("#dff3ee")); g.add_color_stop_rgb(1, *hx("#cfeadf"))
        c.set_source(g); c.paint()
        cx = 540
        ellipse(c, cx, 690, 400, 300); col(c, "#5a3b2c"); c.fill()                    # hair back
        ellipse(c, cx - 352, 1000, 46, 80); col(c, "#e8b48f"); c.fill()             # ears
        ellipse(c, cx + 352, 1000, 46, 80); col(c, "#e8b48f"); c.fill()
        ellipse(c, cx, 1030, 345, 450)
        gg = cairo.RadialGradient(cx - 80, 950, 60, cx, 1030, 470)
        gg.add_color_stop_rgb(0, *hx("#f8d6b8")); gg.add_color_stop_rgb(1, *hx("#eab48e"))
        c.set_source(gg); c.fill()
        c.move_to(cx - 360, 820)                                                   # fringe
        c.curve_to(cx - 300, 560, cx + 150, 520, cx + 365, 790)
        c.curve_to(cx + 260, 700, cx + 80, 640, cx - 60, 700)
        c.curve_to(cx - 180, 740, cx - 260, 760, cx - 360, 820)
        col(c, "#5a3b2c"); c.fill()
        dark = 1 - 0.55 * eio(prog(t, 4.45, 5.3))
        for sgn in (-1, 1):
            ex = cx + sgn * 175
            c.move_to(ex - 95, 862); c.curve_to(ex - 40, 830, ex + 40, 830, ex + 95, 860)   # brow
            col(c, "#5a3b2c"); c.set_line_width(20); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            ellipse(c, ex, 1018, 105, 40); col(c, "#8d6aa8", 0.38 * dark); c.fill()        # ojera
            ellipse(c, ex, 1004, 88, 26); col(c, "#7a5a96", 0.22 * dark); c.fill()
            c.move_to(ex - 80, 960); c.curve_to(ex - 30, 1000, ex + 30, 1000, ex + 80, 960)  # closed lid
            col(c, "#3d2a22"); c.set_line_width(9); c.stroke()
            for i in range(5):
                lx = ex - 52 + i * 26
                c.move_to(lx, 984 + (abs(i - 2) * -4) + 6); c.line_to(lx + (i - 2) * 6, 1006 - abs(i - 2) * 3)
                c.set_line_width(5); c.stroke()
            glow(c, ex + sgn * 50, 1110, 80, "#ff8f8f", 0.18)
        c.move_to(cx - 8, 980); c.curve_to(cx - 30, 1080, cx - 50, 1120, cx - 20, 1140)       # nose
        c.curve_to(cx, 1150, cx + 25, 1145, cx + 40, 1132)
        col(c, "#c98a66"); c.set_line_width(7); c.stroke()
        c.move_to(cx - 70, 1205); c.curve_to(cx - 20, 1225, cx + 20, 1225, cx + 70, 1205)
        col(c, "#b86a5c"); c.set_line_width(8); c.stroke()
        c.restore()
        rrect(c, x0, y0, w0, h0, 60); col(c, WHITE); c.set_line_width(10); c.stroke()
    # tea bags (foreground parallax)
    with cam(c, 1.5):
        for i, sgn in enumerate((-1, 1)):
            t0 = 0.35 + i * 0.25
            k = eback(prog(t, t0, t0 + 1.9), 1.2)
            lift = 70 * eio(prog(t, 4.3, 4.9))
            by = -350 + (975 - -350) * k - lift
            sway = math.sin(t * 2.2 + i) * 0.05 * (1 - k) + sgn * 0.06
            teabag(c, 540 + sgn * 178, by, 1.0, sway, frost=0.85, string=1100)
            if k > 0.95:
                rng = random.Random(i)
                for j in range(4):   # cold vapor
                    ph = (t * 0.4 + j / 4 + i * 0.13) % 1
                    circle(c, 540 + sgn * 178 + rng.uniform(-70, 70) + math.sin(ph * 6 + j) * 14, by - 40 - ph * 160, 18 + ph * 30)
                    col(c, WHITE, 0.32 * (1 - ph)); c.fill()
        if t > 4.45:   # sparkle "desaparecen"
            for j, (sx, sy) in enumerate(((330, 1050), (760, 1080), (560, 1000))):
                p = prog(t, 4.5 + j * 0.12, 5.2 + j * 0.12)
                if 0 < p < 1:
                    s = math.sin(PI * p)
                    snowflake(c, sx, sy, 34 * s, 4, WHITE, s, p * 2)
    # title
    with cam(c, 0.8):
        p1, p2, p3 = pop(t, 0.15), pop(t, 0.35, 0.5), pop(t, 0.55)
        text(c, "¿La manzanilla", 540, 1330, 92, DG, 900, scale=p1, alpha=cl(p1))
        bs = p2 * (1 + 0.04 * math.sin(t * 5))
        text(c, "BORRA", 540, 1465, 168, G, 900, scale=bs, alpha=cl(p2), stroke=6, scol=WHITE)
        # eraser swoosh
        sw = eo(prog(t, 4.1, 4.7))
        if sw > 0:
            c.move_to(330, 1530); c.line_to(330 + 420 * sw, 1530)
            col(c, TQ, 0.9); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        text(c, "las ojeras?", 540, 1600, 92, DG, 900, scale=p3, alpha=cl(p3))

def sc_question(c, t, u):
    with cam(c, 0.9):
        p = pop(t, 5.95)
        text(c, "¿Es la manzanilla...", 540, 520, 80, DG, 900, scale=p, alpha=cl(p))
        pf = pop(t, 6.45, 0.6)
        big = 1 - 0.3 * eio(prog(t, 11.0, 11.8))
        if pf > 0:
            c.save(); c.translate(260, 760); c.scale(pf * big, pf * big)
            glow(c, 0, 0, 190, G, 0.18)
            chamomile(c, 0, 0, 150, t * 0.25)
            c.restore()
        pv = pop(t, 7.2, 0.4)
        if pv > 0:
            circle(c, 540, 760, 62 * pv); col(c, DG); c.fill()
            text(c, "VS", 540, 762, 46, WHITE, 900, scale=pv)
        pi_ = pop(t, 7.6, 0.6)
        grow = 1 + 0.25 * eio(prog(t, 11.0, 11.8))
        if pi_ > 0:
            c.save(); c.translate(820, 760); c.scale(pi_ * grow, pi_ * grow)
            glow(c, 0, 0, 220, TQ, 0.45)
            ice_cube(c, -30, 30, 1.05, -0.12)
            snowflake(c, 70, -60, 70, 9, "#4fb3a3", 0.95, t * 0.4)
            c.restore()
        po = pop(t, 7.2)
        text(c, "...o el", 540, 965, 76, DG, 900, scale=po, alpha=cl(po))
        pF = pop(t, 7.9, 0.6)
        if pF > 0:
            pulse = 1 + 0.06 * math.sin(PI * prog(t, 12.3, 12.9))
            glow(c, 540, 1140, 420 * pF, TQ, 0.4)
            text(c, "FRÍO?", 540, 1140, 230, "#5cc2b1", 900, scale=pF * pulse, stroke=12, scol=DG)
            text(c, "FRÍO?", 540, 1140, 230, TQ, 900, scale=pF * pulse, alpha=0.65)
            rng = random.Random(8)
            for i in range(26):   # frost crystals growing on letters
                st = 8.0 + i * 0.09
                q = eo(prog(t, st, st + 0.5))
                if q > 0:
                    snowflake(c, 540 + rng.uniform(-300, 300) * pF, 1140 + rng.uniform(-80, 80) * pF,
                              rng.uniform(10, 24) * q, 3, WHITE, 0.95, rng.random() * 3)
        # "el truco" chip
        pc = pop(t, 9.4, 0.4) * (1 - prog(t, 10.7, 10.95))
        if pc > 0.01:
            c.save(); c.translate(540, 1370); c.scale(pc, pc)
            card(c, -280, -50, 560, 100, 50, DG, None)
            text(c, "AQUÍ ESTÁ EL TRUCO", 0, 2, 38, WHITE, 900)
            c.restore()
        # balance tipping toward the cold
        pb = fade(t, 10.9, 0.35)
        if pb > 0:
            ang = 0.2 * eback(prog(t, 11.3, 12.2), 2.2)
            c.save(); c.translate(0, 40 * (1 - pb))
            bx, by = 600, 1350
            c.move_to(bx, by); c.line_to(bx - 70, 1600); c.line_to(bx + 70, 1600); c.close_path()
            col(c, DG, pb); c.fill()
            rrect(c, bx - 120, 1592, 240, 22, 11); col(c, DG, pb); c.fill()
            L = 300
            ex1 = (bx - L * math.cos(ang), by - L * math.sin(ang))
            ex2 = (bx + L * math.cos(ang), by + L * math.sin(ang))
            c.move_to(*ex1); c.line_to(*ex2); col(c, DG, pb); c.set_line_width(16)
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            circle(c, bx, by, 18); col(c, G, pb); c.fill()
            for (ex, ey), kind in ((ex1, 0), (ex2, 1)):
                py = ey + 120
                c.move_to(ex, ey); c.line_to(ex - 80, py); c.move_to(ex, ey); c.line_to(ex + 80, py)
                col(c, DG, 0.6 * pb); c.set_line_width(4); c.stroke()
                c.move_to(ex - 100, py); c.curve_to(ex - 80, py + 50, ex + 80, py + 50, ex + 100, py)
                c.close_path(); col(c, DG, pb); c.fill()
                if kind == 0:
                    chamomile(c, ex, py - 40, 48, 0, 14, pb)
                else:
                    ice_cube(c, ex, py - 44, 0.55, 0.1, pb)
            c.restore()

def vessel_path(c, y0, amp, ph, bulge_f):
    c.new_path()
    for i in range(0, 61):
        x = 80 + i * 920 / 60
        y = y0 + amp * math.sin(x / 140 + ph) + bulge_f(x) * 0.35
        (c.move_to if i == 0 else c.line_to)(x, y)

def sc_skin(c, t, u):
    with cam(c, 1.0):
        x0, y0, w0, h0 = 80, 410, 920, 720
        shadow(c, x0, y0, w0, h0, 44, 0.2)
        rrect(c, x0, y0, w0, h0, 44); col(c, WHITE); c.fill()
        rrect(c, x0, y0, w0, h0, 44); c.save(); c.clip()
        g = cairo.LinearGradient(0, y0, 0, y0 + 260)
        g.add_color_stop_rgb(0, *hx("#e9f7f3")); g.add_color_stop_rgb(1, *hx("#f7fbf8"))
        c.set_source(g); c.paint()
        hb = 95 - 70 * eio(prog(t, 15.9, 17.4))
        base = 690
        bulge = lambda x: hb * math.exp(-((x - 470) / 175) ** 2)
        def surf_path(off=0):
            c.move_to(x0 - 5, y0 + h0 + 5)
            for i in range(0, 93):
                x = x0 + i * 10
                c.line_to(x, base - bulge(x) + off)
            c.line_to(x0 + w0 + 5, y0 + h0 + 5); c.close_path()
        surf_path(); col(c, "#f2bf9c"); c.fill()
        surf_path(36); col(c, "#f9dccb"); c.fill()
        rng = random.Random(2)
        for i in range(16):   # fat cells
            circle(c, 100 + i * 60 + rng.uniform(-10, 10), 1080 + rng.uniform(-14, 14), 34)
            col(c, "#fbeebf"); c.fill_preserve(); col(c, "#ecd58f"); c.set_line_width(3); c.stroke()
        vw = 40 - 22 * eio(prog(t, 14.0, 15.7))
        for j, (vy, amp) in enumerate(((800, 22), (905, 16), (1000, 20))):
            vessel_path(c, vy, amp, j * 1.7, bulge)
            col(c, "#6c4d98"); c.set_line_width(vw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            vessel_path(c, vy - vw * 0.12, amp, j * 1.7, bulge)
            col(c, "#a98fd0", 0.8); c.set_line_width(vw * 0.32); c.stroke()
            for k in range(9):   # flowing cells
                ph = (t * 0.16 + k / 9 + j * 0.07) % 1
                x = 80 + ph * 920
                y = vy + amp * math.sin(x / 140 + j * 1.7) + bulge(x) * 0.35
                circle(c, x, y, vw * 0.22); col(c, "#d9c9f0", 0.9); c.fill()
        # cold waves into skin
        cw = cold_level(t) * (1 - prog(t, 20.0, 21.0))
        for k in range(4):
            ph = (t * 0.7 + k / 4) % 1
            y = 560 + ph * 360
            c.move_to(620, y)
            for i in range(1, 21):
                c.line_to(620 + i * 16, y + 10 * math.sin(i * 0.9 + t * 4))
            col(c, TQ, 0.9 * (1 - ph) * cw); c.set_line_width(7); c.stroke()
        # squeeze chevrons on vessels
        sq = prog(t, 14.0, 15.9)
        if 0 < sq < 1 or 14.0 < t < 16.2:
            a = math.sin(PI * prog(t, 14.0, 16.2))
            for vy in (800, 905, 1000):
                for sgn in (-1, 1):
                    yy = vy + sgn * (vw * 0.5 + 22 + 8 * math.sin(t * 10))
                    c.move_to(300 - 16, yy - sgn * 12); c.line_to(300, yy); c.line_to(300 + 16, yy - sgn * 12)
                    col(c, G, a); c.set_line_width(6); c.stroke()
        c.restore()
        rrect(c, x0, y0, w0, h0, 44); col(c, DG, 0.15); c.set_line_width(4); c.stroke()
        card(c, 110, 438, 360, 62, 31, DG, None, sh=0)
        text(c, "PIEL BAJO EL OJO", 290, 470, 30, WHITE, 900)
        ice_cube(c, 820, base - bulge(820) - 70 + 6 * math.sin(t * 3), 0.85, 0.15)
        snowflake(c, 940, 540, 32, 5, "#4fb3a3", 0.9, t * 0.5)
        # labels
        pl1 = pop(t, 14.7)
        if pl1 > 0:
            c.save(); c.translate(300, 1195); c.scale(pl1, pl1)
            card(c, -230, -44, 460, 88, 44, WHITE, "#6c4d98", 5)
            text(c, "VASOS SE CONTRAEN", 0, 2, 34, "#4e3577", 900); c.restore()
        pl2 = pop(t, 16.3)
        if pl2 > 0:
            c.save(); c.translate(790, 1195); c.scale(pl2, pl2)
            card(c, -190, -44, 380, 88, 44, G, None)
            text(c, "HINCHAZÓN", -30, 2, 36, WHITE, 900)
            c.move_to(140, -22); c.line_to(140, 18); c.move_to(124, 4); c.line_to(140, 22); c.line_to(156, 4)
            col(c, WHITE); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); c.restore()
    with cam(c, 1.4):
        ps = eo(prog(t, 17.95, 18.8))
        if ps > 0:
            spoon(c, 270 + 700 * (1 - ps), 1380, 0.9, -0.06, 1.0, cl(ps * 2))
        pc = pop(t, 19.45)
        if pc > 0:
            c.save(); c.translate(690, 1545); c.scale(pc, pc)
            card(c, -300, -62, 600, 124, 40, WHITE, TQ, 6)
            for dy_ in (-11, 11):
                c.move_to(-262, dy_)
                c.curve_to(-250, dy_ - 12, -238, dy_ + 12, -222, dy_)
                col(c, G); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            text(c, "Hace casi lo mismo", 30, 2, 50, DG, 900)
            c.restore()

def sc_flower(c, t, u):
    with cam(c, 0.6):
        glow(c, 540, 800, 420, G, 0.14)
        rng = random.Random(1)
        for i in range(6):   # floating molecules
            ang = t * 0.3 + i * PI / 3
            mx, my = 540 + math.cos(ang) * 390, 800 + math.sin(ang) * 300
            c.new_path()
            for k in range(7):
                a = k * PI / 3 + t * 0.2
                (c.move_to if k == 0 else c.line_to)(mx + 26 * math.cos(a), my + 26 * math.sin(a))
            col(c, G, 0.35); c.set_line_width(4); c.stroke()
    with cam(c, 1.0):
        pf = eback(prog(t, 21.15, 21.9), 1.2)
        c.move_to(540, 1000); c.curve_to(520, 1080, 560, 1120, 545, 1180)
        col(c, "#5c9e46", cl(pf)); c.set_line_width(16); c.stroke()
        for sgn in (-1, 1):
            c.move_to(540, 1080); c.curve_to(540 + sgn * 60, 1040, 540 + sgn * 120, 1060, 540 + sgn * 150, 1010)
            col(c, "#5c9e46", cl(pf)); c.set_line_width(9); c.stroke()
        chamomile(c, 540, 790, 270 * pf, 0.1 * math.sin(t * 0.5) + t * 0.05, 20)
    with cam(c, 1.3):
        p1 = pop(t, 22.15)
        if p1 > 0:
            c.save(); c.translate(540, 1265); c.scale(p1, p1)
            card(c, -450, -95, 900, 190, 40, WHITE, G, 7)
            text(c, "APIGENINA", 0, -24, 96, G, 900)
            text(c, "– antiinflamatorio", 0, 52, 46, DG, 800)
            c.restore()
        p2 = pop(t, 25.4)
        if p2 > 0:
            c.save(); c.translate(540, 1480); c.scale(p2, p2)
            card(c, -450, -72, 900, 144, 36, "#e8f1e4", DG, 5)
            # document icon with question mark
            rrect(c, -405, -48, 74, 96, 10); col(c, WHITE); c.fill_preserve(); col(c, DG); c.set_line_width(5); c.stroke()
            text(c, "?", -368, 2, 54, DG, 900)
            text(c, "Sin buenos estudios", 45, -22, 46, DG, 900)
            text(c, "sobre ojeras", 45, 30, 46, DG, 900)
            c.restore()

def warn_triangle(c, x, y, s, fill=RED, mark=WHITE):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, -50); c.line_to(52, 40); c.line_to(-52, 40); c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND); col(c, fill); c.set_line_width(14); c.stroke_preserve(); c.fill()
    rrect(c, -6, -22, 12, 40, 6); col(c, mark); c.fill()
    circle(c, 0, 28, 7); c.fill()
    c.restore()

def sc_warning(c, t, u):
    shake = 10 * math.sin(t * 60) * (1 - prog(t, 28.75, 29.2)) if t > 28.75 else 0
    CAM["sx"] += shake
    with cam(c, 1.0):
        p = max(0.03, eback(prog(t, 28.7, 29.15), 1.4))
        c.save(); c.translate(540, 810); c.scale(p, p); c.translate(-540, -810)
        x0, y0, w0, h0 = 80, 430, 920, 740
        shadow(c, x0, y0, w0, h0, 44, 0.22)
        rrect(c, x0, y0, w0, h0, 44); col(c, WHITE); c.fill()
        rrect(c, x0, y0, w0, h0, 44); c.save(); c.clip()
        c.rectangle(x0, y0, w0, 130); col(c, RED); c.fill()
        c.restore()
        rrect(c, x0, y0, w0, h0, 44); col(c, RED); c.set_line_width(9); c.stroke()
        warn_triangle(c, 190, 497, 0.62, WHITE, RED)
        warn_triangle(c, 890, 497, 0.62, WHITE, RED)
        text(c, "¡CUIDADO!", 540, 497, 78, WHITE, 900)
        # daisy + pollen
        pd = pop(t, 31.2)
        if pd > 0:
            chamomile(c, 245, 760, 120 * pd, t * 0.3, 16)
            rng = random.Random(6)
            for i in range(18):
                ang = rng.random() * 2 * PI + t * 0.4; d = 140 + rng.uniform(0, 40) + 10 * math.sin(t * 3 + i)
                circle(c, 245 + math.cos(ang) * d, 760 + math.sin(ang) * d * 0.8, rng.uniform(5, 9) * pd)
                col(c, "#e9b42c", 0.85); c.fill()
        pq = fade(t, 30.25, 0.3)
        text(c, "¿Alergia a", 680, 680, 62, INK, 900, alpha=pq)
        text(c, "margaritas", 680, 758, 70, RED, 900, alpha=fade(t, 31.15, 0.3), scale=pop(t, 31.15))
        text(c, "o polen?", 680, 838, 62, INK, 900, alpha=fade(t, 31.85, 0.3))
        pi_ = pop(t, 32.9)
        if pi_ > 0:
            text(c, "Puede irritar.", 540, 1010, 96, RED, 900, scale=pi_)
            c.move_to(260, 1080)
            for i in range(1, 29):
                c.line_to(260 + i * 20, 1080 + (8 if i % 2 else -8))
            col(c, RED, cl(pi_)); c.set_line_width(6); c.stroke()
        c.restore()
    with cam(c, 1.3):
        p2 = pop(t, 34.7, 0.5)
        if p2 > 0:
            c.save(); c.translate(540, 1385); c.scale(p2, p2)
            card(c, -450, -175, 900, 350, 40, WHITE, RED, 6)
            teabag(c, -150, -65, 0.46, -0.06, 0, 0)
            badge(c, -95, -5, 32, G, "check", pop(t, 35.4, 0.35))
            teabag(c, 150, -65, 0.46, 0.08, 0, 0, used=1.0)
            badge(c, 205, -5, 32, RED, "x", pop(t, 36.3, 0.35))
            text(c, "Bolsitas limpias,", 0, 72, 52, DG, 900)
            text(c, "nunca reutilizadas", 0, 130, 52, RED, 900, alpha=fade(t, 36.2, 0.25))
            c.restore()

def stamp(c, x, y, s, rot, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    rrect(c, -440, -125, 880, 250, 30); col(c, G, a); c.set_line_width(12); c.stroke()
    rrect(c, -418, -103, 836, 206, 20); col(c, G, a); c.set_line_width(4); c.stroke()
    text(c, "ALIVIA LA HINCHAZÓN,", 0, -38, 64, G, 900, alpha=a)
    text(c, "NO LAS OJERAS", 0, 46, 76, G, 900, alpha=a)
    rng = random.Random(12)   # grunge specks
    for _ in range(120):
        circle(c, rng.uniform(-440, 440), rng.uniform(-125, 125), rng.uniform(1.5, 5))
        col(c, BG, 0.55 * a); c.fill()
    c.restore()

def sc_verdict(c, t, u):
    slam = 39.0
    if slam < t < slam + 0.35:
        k = 1 - prog(t, slam, slam + 0.35)
        CAM["sx"] += 14 * math.sin(t * 70) * k; CAM["sy"] += 10 * math.cos(t * 64) * k
    with cam(c, 0.9):
        p = max(0.03, pop(t, 38.1, 0.4))
        c.save(); c.translate(540, 520); c.scale(p, p)
        card(c, -230, -52, 460, 104, 52, DG, None)
        text(c, "VEREDICTO", 0, 3, 56, WHITE, 900); c.restore()
        pg = max(0.03, eo(prog(t, 38.1, 38.5)))
        c.save(); c.translate(540, 1000); c.scale(pg, pg); c.translate(-540, -1000)
        card(c, 140, 640, 800, 470, 46, WHITE, None)
        gauge(c, 540, 1000, 300, 58, METER[min(NF - 1, int(t * FPS))], 40, 16)
        c.restore()
    with cam(c, 1.3):
        if t > slam - 0.02:
            k = prog(t, slam - 0.02, slam + 0.22)
            s = 2.4 - 1.4 * eo(k)
            a = cl(k * 1.8)
            if k >= 1 and t < slam + 0.6:   # dust ring
                q = prog(t, slam + 0.22, slam + 0.6)
                rrect(c, 540 - 440 - 60 * q, 1330 - 125 - 40 * q, 880 + 120 * q, 250 + 80 * q, 40)
                col(c, G, 0.35 * (1 - q)); c.set_line_width(6); c.stroke()
            stamp(c, 540, 1330, s, -0.08, a)

def clip_icon(c, kind, x, y, t):
    c.save(); c.translate(x, y)
    if kind == 0:   # moon
        circle(c, 0, 0, 30); col(c, "#5a6bb0"); c.fill()
        circle(c, 14, -10, 26); col(c, WHITE); c.fill()
        text(c, "z", 30, -26, 24, "#5a6bb0", 900)
    elif kind == 1:  # DNA
        for i in range(13):
            yy = -34 + i * 5.7
            xa = 22 * math.sin(i * 0.55 + t * 2)
            circle(c, xa, yy, 4.2); col(c, G); c.fill()
            circle(c, -xa, yy, 4.2); col(c, TQ); c.fill()
            if i % 2 == 0:
                c.move_to(xa, yy); c.line_to(-xa, yy); col(c, DG, 0.5); c.set_line_width(2.5); c.stroke()
    else:            # skin layers
        rrect(c, -30, -30, 60, 60, 12); col(c, "#f9dccb"); c.fill()
        c.move_to(-30, -12); c.curve_to(-10, -22, 10, -2, 30, -12); c.line_to(30, -30); c.line_to(-30, -30); c.close_path()
        col(c, "#f2bf9c"); c.fill()
        rrect(c, -30, -30, 60, 60, 12); col(c, DG, 0.5); c.set_line_width(3); c.stroke()
    c.restore()

def sc_clipboard(c, t, u):
    with cam(c, 1.0):
        p = eback(prog(t, 40.7, 41.3), 1.2)
        c.save(); c.translate(540, 900 + 500 * (1 - p)); c.rotate(-0.025)
        shadow(c, -390, -450, 780, 880, 40, 0.24)
        rrect(c, -390, -450, 780, 880, 40); col(c, DG); c.fill()
        rrect(c, -355, -380, 710, 780, 16); col(c, WHITE); c.fill()
        rrect(c, -140, -485, 280, 92, 22)
        g = cairo.LinearGradient(0, -485, 0, -393)
        g.add_color_stop_rgb(0, 0.86, 0.88, 0.9); g.add_color_stop_rgb(1, 0.6, 0.64, 0.67)
        c.set_source(g); c.fill()
        circle(c, 0, -455, 16); col(c, DG); c.fill()
        text(c, "CAUSAS REALES", 0, -300, 62, DG, 900)
        text(c, "de las ojeras", 0, -238, 42, G, 800)
        c.move_to(-300, -195); c.line_to(300, -195); col(c, DG, 0.18); c.set_line_width(4); c.stroke()
        for i, (lab, tw) in enumerate((("Sueño", 42.06), ("Genética", 42.84), ("Piel", 43.9))):
            yy = -95 + i * 165
            pi_ = pop(t, tw - 0.05, 0.4)
            rrect(c, -300, yy - 38, 76, 76, 16); col(c, DG, 0.85); c.set_line_width(6); c.stroke()
            check_mark(c, -262, yy, 70, eo(prog(t, tw + 0.1, tw + 0.45)), G, 13)
            if pi_ > 0:
                c.save(); c.translate(-150, yy); c.scale(pi_, pi_); clip_icon(c, i, 0, 0, t); c.restore()
                text(c, lab, -80, yy + 3, 76, DG, 900, "l", scale=1, alpha=cl(pi_))
            c.move_to(-300, yy + 72); c.line_to(300, yy + 72); col(c, DG, 0.08); c.set_line_width(3); c.stroke()
        c.restore()
    with cam(c, 1.3):
        pe = pop(t, 45.25)
        if pe > 0:
            c.save(); c.translate(540, 1400); c.scale(pe, pe)
            ellipse(c, -370, 0, 38, 22); col(c, WHITE); c.fill_preserve(); col(c, RED); c.set_line_width(5); c.stroke()
            circle(c, -370, 0, 12); col(c, RED); c.fill()
            for k in range(3):
                c.move_to(-402 + k * 30, -28); c.line_to(-408 + k * 36, -44); col(c, RED); c.set_line_width(4); c.stroke()
            text(c, "Ojo rojo o con picazón", 30, 2, 54, RED, 900)
            c.restore()
        pb = pop(t, 46.1, 0.5)
        if pb > 0:
            press = 1 - 0.07 * math.sin(PI * prog(t, 47.2, 47.5))
            for k in range(2):   # pulse rings
                q = ((t - 47.2) / 1.0 + k * 0.5) % 1 if t > 47.2 else -1
                if q >= 0:
                    rrect(c, 540 - 330 - 40 * q, 1545 - 66 - 30 * q, 660 + 80 * q, 132 + 60 * q, 66 + 30 * q)
                    col(c, RED, 0.45 * (1 - q)); c.set_line_width(6); c.stroke()
            c.save(); c.translate(540, 1545); c.scale(pb * press, pb * press)
            shadow(c, -330, -66, 660, 132, 66, 0.3)
            rrect(c, -330, -66, 660, 132, 66); col(c, RED); c.fill()
            rrect(c, -320, -60, 640, 50, 25); col(c, WHITE, 0.16); c.fill()
            c.rectangle(-261, -32, 22, 64); c.rectangle(-282, -11, 64, 22); col(c, WHITE); c.fill()
            text(c, "VE AL MÉDICO", 52, 3, 64, WHITE, 900)
            c.restore()

def sc_logo(c, t, u):
    with cam(c, 0.6):
        rng = random.Random(14)
        for i in range(14):
            ang = rng.random() * 2 * PI; d = 300 + 260 * eo(prog(t, 48.3, 50.0)) + rng.uniform(0, 120)
            circle(c, 540 + math.cos(ang) * d, 900 + math.sin(ang) * d, rng.uniform(6, 14))
            col(c, rng.choice([G, TQ]), 0.35 * fade(t, 48.3, 0.5)); c.fill()
    with cam(c, 1.0):
        p = eback(prog(t, 48.3, 49.0), 1.3)
        glow(c, 540, 900, 600, WHITE, 0.9 * cl(p))
        glow(c, 540, 900, 460, TQ, 0.22 * cl(p))
        surf = LOGO[0]
        blit(c, surf, 540, 900, "c", p * (1 + 0.03 * prog(t, 49, 54)), cl(p * 1.5))
        # light sweep across the logo
        sw = prog(t, 49.2, 50.4)
        if 0 < sw < 1:
            c.save()
            w, h = surf.get_width(), surf.get_height()
            c.rectangle(540 - w / 2, 900 - h / 2, w, h); c.clip()
            x = 540 - w / 2 - 300 + (w + 600) * sw
            g = cairo.LinearGradient(x - 120, 0, x + 120, 0)
            g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.55); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(g); c.mask_surface(surf, 540 - w / 2, 900 - h / 2)
            c.restore()

SCENE_FN = {"hook": sc_hook, "question": sc_question, "skin": sc_skin, "flower": sc_flower,
            "warning": sc_warning, "verdict": sc_verdict, "clipboard": sc_clipboard, "logo": sc_logo}

# ---------------------------------------------------------------- globals per worker
BGS = FROST = VIG = LOGO = CHUNKS = METER = PARTS = NOISE = None

def init():
    global BGS, FROST, VIG, LOGO, CHUNKS, METER, PARTS, NOISE
    BGS, FROST, VIG, LOGO = make_bg(), make_frost(), make_vignette(), make_logo()
    CHUNKS, METER = build_chunks(), simulate_meter()
    rng = random.Random(77)
    PARTS = [(rng.uniform(0, W), rng.uniform(0, H + 200), rng.uniform(25, 90), rng.uniform(2, 9),
              rng.random() * 6.28, rng.uniform(0.6, 1.6), rng.random() < 0.25, rng.uniform(0.6, 1.6)) for _ in range(110)]
    nr = np.random.default_rng(5)
    NOISE = [nr.normal(0, 4.2, (H // 2, W // 2)).astype(np.int16) for _ in range(6)]

def scene_at(t):
    for i, (s, e, n) in enumerate(SCENES):
        if s <= t < e or i == len(SCENES) - 1:
            return i, s, e, n

def draw_particles(c, t, cold):
    if cold <= 0.01:
        return
    for (x0, y0, sp, sz, ph, fr, star, depth) in PARTS:
        y = (y0 + sp * t * depth) % (H + 200) - 100
        x = x0 + 26 * math.sin(t * 0.5 * fr + ph) + CAM["dx"] * depth
        a = cold * (0.55 + 0.45 * math.sin(t * 3 * fr + ph))
        if star and sz > 4:
            glow(c, x, y, sz * 4, TQ, 0.35 * a)
            snowflake(c, x, y, sz * 2.2, 2.2, WHITE, a, ph + t * 0.6)
        else:
            glow(c, x, y, sz * 2.5, TQ, 0.25 * a)
            circle(c, x, y, sz * 0.6); col(c, WHITE, a); c.fill()

def cold_rays(c, t, cold):
    g = cairo.RadialGradient(540, -200, 100, 540, -200, 1500)
    g.add_color_stop_rgba(0, *hx(TQ), 0.38 * cold); g.add_color_stop_rgba(1, *hx(TQ), 0)
    c.set_source(g); c.paint()
    for k in range(3):
        x = 180 + k * 360 + 60 * math.sin(t * 0.3 + k)
        c.move_to(x - 40, -10); c.line_to(x + 60, -10); c.line_to(x + 330, H * 0.8); c.line_to(x + 90, H * 0.8); c.close_path()
        g = cairo.LinearGradient(0, 0, 0, H * 0.8)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.22 * cold * (0.7 + 0.3 * math.sin(t + k))); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.fill()

def render_frame(fi):
    t = fi / FPS
    idx, s, e, name = scene_at(t)
    D = e - s
    u = t - s
    CAM["push"] = 0.07 * eio(u / D)
    CAM["dx"] = 16 * math.sin(t * 0.42); CAM["dy"] = 11 * math.cos(t * 0.33)
    CAM["sx"] = CAM["sy"] = 0.0
    zoom, blur = 0.0, 0.0
    if idx < len(SCENES) - 1 and t > e - TR:
        k = prog(t, e - TR, e) ** 2
        zoom, blur = 0.28 * k, 22 * k
    if idx > 0 and u < TR:
        k = (1 - u / TR) ** 2
        zoom, blur = -0.1 * k, 22 * k
    CAM["zoom"] = zoom

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    col(c, BG); c.paint()
    with cam(c, 0.3):
        c.set_source_surface(BGS, BGOX + 40 * math.sin(t * 0.15), BGOY + 50 * math.sin(t * 0.11)); c.paint()
    SCENE_FN[name](c, t, u)

    if blur > 0.6:
        surf.flush()
        arr = np.ndarray((H, W, 4), np.uint8, buffer=surf.get_data())
        small = Image.fromarray(arr.copy(), "RGBA").resize((W // 2, H // 2), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(blur / 2)).resize((W, H), Image.BICUBIC)
        arr[:] = np.asarray(small)
        surf.mark_dirty()
        c = cairo.Context(surf)

    cold = cold_level(t)
    if cold > 0.01:
        cold_rays(c, t, cold)
        c.set_source_surface(FROST, 0, 0); c.paint_with_alpha(min(1, cold * 1.05))
        draw_particles(c, t, cold)
    if name == "warning":   # red alert pulse
        a = 0.22 * math.sin(PI * prog(t, 29.2, 30.2))
        if a > 0:
            g = cairo.RadialGradient(540, 960, 500, 540, 960, 1200)
            g.add_color_stop_rgba(0, *hx(RED), 0); g.add_color_stop_rgba(1, *hx(RED), a)
            c.set_source(g); c.paint()
    c.set_source_surface(VIG, 0, 0); c.paint()

    # opening flash + lens streak, logo flash
    fl = 0.0
    if t < 0.8:
        fl = (1 - t / 0.8) ** 2
        x = -300 + t / 0.8 * 1700
        g = cairo.LinearGradient(x - 260, 0, x + 260, 0)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.8); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); ellipse(c, x, 1460, 600, 40); c.fill()
        glow(c, x, 1460, 260, TQ, 0.5)
    if 48.2 <= t < 49.0:
        fl = max(fl, 0.75 * (1 - prog(t, 48.2, 49.0)) ** 2)
    if fl > 0:
        c.set_source_rgba(1, 1, 1, fl); c.paint()

    # HUD (not affected by camera/blur)
    hud = 1 - prog(t, 53.2, 53.7)
    draw_progress(c, t)
    draw_subs(c, t, CHUNKS)
    draw_meter(c, t, METER[fi], hud)
    # end: dissolve to the plain background so the closing clip cuts in seamlessly
    end = prog(t, 53.35, 53.85)
    if end > 0:
        col(c, "#f1f7ee", eio(end)); c.paint()

    surf.flush()
    arr = np.ndarray((H, W, 4), np.uint8, buffer=surf.get_data())
    n = NOISE[fi % len(NOISE)]
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)[..., None]
    out = np.clip(arr[..., :3].astype(np.int16) + n, 0, 255).astype(np.uint8)
    arr[..., :3] = out
    return arr

# ---------------------------------------------------------------- encoding
X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-tune", "film", "-r", str(FPS), "-g", "48", "-colorspace", "bt709", "-color_primaries", "bt709",
        "-color_trc", "bt709"]

def worker(k, f0, f1):
    init()
    out = os.path.join(BUILD, f"seg_{k:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:flags=lanczos",
                          "-threads", "2", *X264, out], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(render_frame(fi).tobytes())
        if (fi - f0) % 48 == 0:
            print(f"[w{k}] {fi - f0}/{f1 - f0}", flush=True)
    p.stdin.close(); p.wait()

def main():
    os.makedirs(BUILD, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--audio-only":
        mux(os.path.join(BUILD, "video.mp4"))
        return
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        init()
        for ts in sys.argv[2:]:
            fi = int(float(ts) * FPS)
            arr = render_frame(fi)
            Image.fromarray(arr[..., [2, 1, 0]].copy()).save(os.path.join(BUILD, f"still_{float(ts):05.2f}.png"))
        return
    nw = int(os.environ.get("WORKERS", "6"))
    bounds = [round(NF * i / nw) for i in range(nw + 1)]
    procs = [Process(target=worker, args=(k, bounds[k], bounds[k + 1])) for k in range(nw)]
    for p in procs: p.start()
    for p in procs: p.join()
    assert all(p.exitcode == 0 for p in procs)
    # closing clip -> same encoder settings
    cierre_v = os.path.join(BUILD, "seg_99_cierre.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(A, "cierre.mp4"), "-an",
                    "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos:out_color_matrix=bt709,format=yuv420p",
                    *X264, cierre_v], check=True)
    lst = os.path.join(BUILD, "list.txt")
    with open(lst, "w") as f:
        for k in range(nw):
            f.write(f"file 'seg_{k:02d}.mp4'\n")
        f.write("file 'seg_99_cierre.mp4'\n")
    video = os.path.join(BUILD, "video.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video], check=True)
    mux(video)

def build_audio():
    """Voz + música de fondo (extendida con cruce, con ducking bajo la voz) + audio del cierre."""
    audio = os.path.join(BUILD, "audio.m4a")
    mus = os.path.join(A, "musica.mp3")
    fc = (f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={DUR},asplit=2[voz][key];"
          "[2:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[m1][m2];"
          f"[m1][m2]acrossfade=d=3:c1=tri:c2=tri,atrim=0:{DUR},asetpts=N/SR/TB,"
          f"volume=0.30,afade=t=in:d=0.6,afade=t=out:st={DUR - 2.2}:d=2.2[mus];"
          "[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350:makeup=1[duck];"
          "[voz][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[main];"
          "[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[main][a1]concat=n=2:v=0:a=1[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(A, "voz.mp3"), "-i", os.path.join(A, "cierre.mp4"),
                    "-i", mus, "-filter_complex", fc,
                    "-map", "[a]", "-c:a", "aac", "-b:a", "320k", audio], check=True)
    return audio

def mux(video):
    audio = build_audio()
    final = os.path.join(ROOT, "la_ciencia_del_remedio_manzanilla_ojeras.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-movflags", "+faststart", "-shortest", final], check=True)
    print("OK ->", final)

if __name__ == "__main__":
    main()
