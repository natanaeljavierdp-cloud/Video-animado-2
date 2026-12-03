#!/usr/bin/env python3
"""La Ciencia del Remedio - "¿El jengibre quita las náuseas?"
Infografía médica 2D (pycairo + numpy + Pillow), render en paralelo por tramos.

Uso:
  python3 render.py frames 0 24 120 ...    -> PNG de prueba en out/test/
  python3 render.py chunks 4               -> tramos lossless en out/chunks/
"""
import json, math, os, subprocess, sys
from contextlib import contextmanager
from multiprocessing import Pool

import cairo
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "out")

W, H, FPS = 1080, 1920, 24
DUR = 49.75                      # voz = 49.63 s
NFRAMES = int(round(DUR * FPS))


def hx(c, a=1.0):
    c = c.lstrip("#")
    return (int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255, a)


BG, G, DG, T, R = "#f3f8ef", "#3fa34d", "#1f4d3a", "#7fd3c4", "#e5482f"
WHITE, GREY = "#ffffff", "#b9c5bd"
FONT_BLACK, FONT_XB = "Inter Black", "Inter ExtraBold"

# ------------------------------------------------------------------ utilidades
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ss(x):                               # smoothstep
    x = clamp(x)
    return x * x * (3 - 2 * x)


def eout(x):                             # ease out cubic
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eback(x, s=1.70158):                 # ease out back
    x = clamp(x)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    return tuple(lerp(a, b, t) for a, b in zip(c1, c2))


def prog(t, t0, d):
    return clamp((t - t0) / d)


def rgba(ctx, c, a=None):
    if isinstance(c, str):
        c = hx(c)
    if a is not None:
        c = (c[0], c[1], c[2], c[3] * a)
    ctx.set_source_rgba(*c)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def ellipse(ctx, cx, cy, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.scale(rx, ry)
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def shadow(ctx, x, y, w, h, r, a=1.0, dy=14):
    for k in range(7):
        e = 4 + k * 5
        rrect(ctx, x - e + 2, y - e + dy + 4, w + 2 * e - 4, h + 2 * e - 4, r + e)
        ctx.set_source_rgba(0.12, 0.30, 0.23, 0.022 * a)
        ctx.fill()


def font(ctx, size, face=FONT_BLACK):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, x, y, size, color, face=FONT_BLACK, anchor="c", stroke=None,
         sw=12, alpha=1.0, spacing=0.0):
    """Dibuja texto; y = línea base. anchor c/l/r. Devuelve ancho."""
    font(ctx, size, face)
    if spacing:
        widths = [ctx.text_extents(ch).x_advance + spacing for ch in s]
        tw = sum(widths) - spacing
    else:
        tw = ctx.text_extents(s).x_advance
    x0 = x - tw / 2 if anchor == "c" else x - tw if anchor == "r" else x
    ctx.new_path()
    if spacing:
        cx = x0
        for ch, wch in zip(s, widths):
            ctx.move_to(cx, y)
            ctx.text_path(ch)
            cx += wch
    else:
        ctx.move_to(x0, y)
        ctx.text_path(s)
    if stroke:
        rgba(ctx, stroke, alpha)
        ctx.set_line_width(sw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    rgba(ctx, color, alpha)
    ctx.fill()
    return tw


def text_w(ctx, s, size, face=FONT_BLACK):
    font(ctx, size, face)
    return ctx.text_extents(s).x_advance


@contextmanager
def saved(ctx):
    ctx.save()
    try:
        yield
    finally:
        ctx.restore()


@contextmanager
def group(ctx, alpha):
    ctx.push_group()
    try:
        yield
    finally:
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(clamp(alpha))


@contextmanager
def scaled_at(ctx, cx, cy, s, rot=0.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.scale(s, s)
    ctx.translate(-cx, -cy)
    try:
        yield
    finally:
        ctx.restore()


def pop(t, t0, d=0.45):
    """(escala, alpha) para un elemento que aparece en t0."""
    p = prog(t, t0, d)
    return (0.6 + 0.4 * eback(p, 2.2)) if p > 0 else 0.0, ss(p * 1.6)


# ------------------------------------------------------------------ cámara
class Cam:
    """Push-in lento + paralaje por profundidad."""

    def __init__(self, ctx, t, t0, t1, zoom=1.0, push=0.06, shake=(0, 0)):
        self.ctx, self.t = ctx, t
        p = clamp((t - t0) / max(0.01, t1 - t0))
        self.z = zoom * (1 + push * ss(p * 0.5 + 0.5 * p))
        self.dx = math.sin(t * 0.35 + t0) * 10
        self.dy = math.cos(t * 0.27 + t0) * 8
        self.shake = shake

    @contextmanager
    def layer(self, depth):
        ctx = self.ctx
        ctx.save()
        z = 1 + (self.z - 1) * depth
        ctx.translate(W / 2 + self.dx * depth + self.shake[0] * depth,
                      H / 2 + self.dy * depth + self.shake[1] * depth)
        ctx.scale(z, z)
        ctx.translate(-W / 2, -H / 2)
        try:
            yield
        finally:
            ctx.restore()


# ------------------------------------------------------------------ fondo
def flask_path(ctx, x, y, s):
    """Erlenmeyer con base en (x,y)."""
    ctx.move_to(x - 0.32 * s, y - s)
    ctx.line_to(x - 0.32 * s, y - 0.62 * s)
    ctx.line_to(x - 0.7 * s, y - 0.06 * s)
    ctx.curve_to(x - 0.76 * s, y + 0.02 * s, x - 0.7 * s, y + 0.04 * s, x - 0.6 * s, y + 0.04 * s)
    ctx.line_to(x + 0.6 * s, y + 0.04 * s)
    ctx.curve_to(x + 0.7 * s, y + 0.04 * s, x + 0.76 * s, y + 0.02 * s, x + 0.7 * s, y - 0.06 * s)
    ctx.line_to(x + 0.32 * s, y - 0.62 * s)
    ctx.line_to(x + 0.32 * s, y - s)
    ctx.move_to(x - 0.44 * s, y - s)
    ctx.line_to(x + 0.44 * s, y - s)


def tube_path(ctx, x, y, s):
    ctx.move_to(x - 0.16 * s, y - s)
    ctx.line_to(x - 0.16 * s, y - 0.12 * s)
    ctx.arc_negative(x, y - 0.12 * s, 0.16 * s, math.pi, 0)
    ctx.line_to(x + 0.16 * s, y - s)
    ctx.move_to(x - 0.24 * s, y - s)
    ctx.line_to(x + 0.24 * s, y - s)


def round_flask_path(ctx, x, y, s):
    r = 0.42 * s
    a = math.asin(0.13 * s / r)
    ctx.move_to(x - 0.13 * s, y - s)
    ctx.line_to(x - 0.13 * s, y - 2 * r + 0.05 * s)
    ctx.arc_negative(x, y - r, r, -math.pi / 2 - a, -math.pi / 2 + a + 0.0001 - 2 * math.pi)
    ctx.line_to(x + 0.13 * s, y - s)


BG_ITEMS = [  # tipo, x, y, tamaño, fase
    ("f", 140, 520, 190, 0.0), ("t", 960, 430, 170, 1.0), ("r", 930, 1180, 200, 2.0),
    ("f", 170, 1420, 150, 3.0), ("t", 70, 930, 140, 4.0), ("f", 880, 1560, 170, 5.0),
    ("r", 330, 260, 120, 6.0), ("t", 760, 240, 110, 2.5), ("f", 560, 1740, 120, 1.5),
]


def draw_background(ctx, cam, t, tint=None):
    rgba(ctx, BG)
    ctx.paint()
    with cam.layer(0.25):
        g = cairo.RadialGradient(W / 2, H * 0.45, 50, W / 2, H * 0.45, 1100)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.7)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g)
        ctx.paint()
        if tint:
            g = cairo.RadialGradient(W / 2, H * 0.45, 80, W / 2, H * 0.45, 1000)
            g.add_color_stop_rgba(0, *tint)
            c = list(tint)
            c[3] = 0
            g.add_color_stop_rgba(1, *c)
            ctx.set_source(g)
            ctx.paint()
        ctx.set_line_width(7)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for kind, x, y, s, ph in BG_ITEMS:
            yy = y + math.sin(t * 0.6 + ph) * 12
            ctx.new_path()
            with scaled_at(ctx, x, yy, 1, math.sin(t * 0.3 + ph) * 0.05):
                {"f": flask_path, "t": tube_path, "r": round_flask_path}[kind](ctx, x, yy, s)
            rgba(ctx, DG, 0.07)
            ctx.stroke()
        # burbujas tenues
        for i in range(14):
            ph = i * 1.37
            p = (t * 0.05 + i / 14) % 1
            x = (i * 173) % W
            y = H * (1.05 - p * 1.1)
            ctx.arc(x + math.sin(t + ph) * 20, y, 6 + (i % 4) * 4, 0, 2 * math.pi)
            rgba(ctx, T, 0.18 * math.sin(math.pi * p))
            ctx.fill()


def vignette(ctx):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.30, W / 2, H * 0.48, H * 0.72)
    g.add_color_stop_rgba(0, 0.12, 0.30, 0.23, 0)
    g.add_color_stop_rgba(1, 0.12, 0.30, 0.23, 0.20)
    ctx.set_source(g)
    ctx.paint()


# ------------------------------------------------------------------ tarjetas / chips
def card(ctx, x, y, w, h, r=34, fill=WHITE, border=None, bw=6, a=1.0):
    shadow(ctx, x, y, w, h, r, a)
    rrect(ctx, x, y, w, h, r)
    rgba(ctx, fill, a)
    ctx.fill_preserve()
    if border:
        rgba(ctx, border, a)
        ctx.set_line_width(bw)
        ctx.stroke()
    ctx.new_path()


def chip(ctx, s, cx, cy, size, fg, bg, a=1.0, pad=26, face=FONT_BLACK):
    w = text_w(ctx, s, size, face) + pad * 2
    h = size * 1.55
    card(ctx, cx - w / 2, cy - h / 2, w, h, h / 2, bg, a=a)
    text(ctx, s, cx, cy + size * 0.36, size, fg, face, alpha=a)
    return w


def hexagon(ctx, cx, cy, r, rot=0.0):
    for i in range(6):
        a = rot + i * math.pi / 3
        (ctx.move_to if i == 0 else ctx.line_to)(cx + r * math.cos(a), cy + r * math.sin(a))
    ctx.close_path()


def molecule(ctx, cx, cy, r, color, t=0.0, a=1.0):
    ctx.set_line_width(r * 0.16)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    rot = math.sin(t * 1.2) * 0.12
    with scaled_at(ctx, cx, cy, 1, rot):
        hexagon(ctx, cx - r * 0.87, cy, r * 0.5, math.pi / 6)
        hexagon(ctx, cx, cy - r * 0.5, r * 0.5, math.pi / 6)
        ctx.move_to(cx + r * 0.43, cy - r * 0.25)
        ctx.line_to(cx + r * 1.0, cy + r * 0.1)
        ctx.line_to(cx + r * 1.45, cy - r * 0.2)
        rgba(ctx, color, a)
        ctx.stroke()
        for px, py in ((cx + r * 1.45, cy - r * 0.2), (cx - r * 1.3, cy + r * 0.25)):
            ctx.arc(px, py, r * 0.14, 0, 2 * math.pi)
            ctx.fill()


# ------------------------------------------------------------------ objetos
def ginger_slice(ctx, cx, cy, r, sy=1.0, rot=0.0, a=1.0):
    with saved(ctx):
        ctx.translate(cx, cy)
        ctx.rotate(rot)
        ctx.scale(1, sy)
        ctx.arc(0, 0, r, 0, 2 * math.pi)
        rgba(ctx, "#d6a85e", a)
        ctx.fill()
        ctx.arc(0, 0, r * 0.84, 0, 2 * math.pi)
        rgba(ctx, "#f7e3a1", a)
        ctx.fill()
        ctx.arc(0, 0, r * 0.55, 0, 2 * math.pi)
        rgba(ctx, "#eccd78", a)
        ctx.set_line_width(r * 0.06)
        ctx.stroke()
        for i in range(9):
            ang = i * 0.7 + 0.3
            rr = r * (0.2 + 0.5 * ((i * 37) % 10) / 10)
            ctx.arc(rr * math.cos(ang), rr * math.sin(ang), r * 0.045, 0, 2 * math.pi)
            ctx.fill()


def steam(ctx, t, cx, top, width=120, n=46, height=520, warm=True):
    for i in range(n):
        p = (t * 0.32 + i / n + (i * 0.618) % 0.07) % 1.0
        side = ((i * 0.618) % 1 - 0.5) * width
        y = top - p * height
        x = cx + side * (1 - 0.4 * p) + math.sin(p * 6.0 + i * 1.7 + t * 1.4) * (18 + 55 * p)
        r = 22 + p * 75
        a = math.sin(math.pi * p) ** 1.3 * 0.42
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        col = (1.0, 0.985, 0.95) if warm else (1, 1, 1)
        g.add_color_stop_rgba(0, *col, a)
        g.add_color_stop_rgba(1, *col, 0)
        ctx.set_source(g)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()


def cup(ctx, cx, cy, s, t, slices=True):
    """Taza vista de frente. (cx,cy) = centro de la boca."""
    ow = 9 * s
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # platito
    ellipse(ctx, cx, cy + 300 * s, 300 * s, 46 * s)
    rgba(ctx, "#fffaf0")
    ctx.fill_preserve()
    rgba(ctx, DG)
    ctx.set_line_width(ow)
    ctx.stroke()
    ellipse(ctx, cx, cy + 292 * s, 190 * s, 24 * s)
    rgba(ctx, "#efe6d4")
    ctx.fill()
    # asa
    ctx.new_path()
    ctx.arc(cx + 205 * s, cy + 105 * s, 72 * s, -math.pi / 2, math.pi / 2)
    rgba(ctx, DG)
    ctx.set_line_width(34 * s)
    ctx.stroke()
    ctx.arc(cx + 205 * s, cy + 105 * s, 72 * s, -math.pi / 2, math.pi / 2)
    rgba(ctx, "#fffaf0")
    ctx.set_line_width(16 * s)
    ctx.stroke()
    # cuerpo
    ctx.move_to(cx - 230 * s, cy)
    ctx.curve_to(cx - 225 * s, cy + 210 * s, cx - 150 * s, cy + 290 * s, cx - 60 * s, cy + 290 * s)
    ctx.line_to(cx + 60 * s, cy + 290 * s)
    ctx.curve_to(cx + 150 * s, cy + 290 * s, cx + 225 * s, cy + 210 * s, cx + 230 * s, cy)
    ctx.close_path()
    g = cairo.LinearGradient(cx - 230 * s, 0, cx + 230 * s, 0)
    g.add_color_stop_rgb(0, 1, 0.985, 0.95)
    g.add_color_stop_rgb(0.65, 1, 0.97, 0.91)
    g.add_color_stop_rgb(1, 0.93, 0.88, 0.80)
    ctx.set_source(g)
    ctx.fill_preserve()
    rgba(ctx, DG)
    ctx.set_line_width(ow)
    ctx.stroke()
    # franja verde decorativa
    ctx.move_to(cx - 218 * s, cy + 80 * s)
    ctx.curve_to(cx - 80 * s, cy + 98 * s, cx + 80 * s, cy + 98 * s, cx + 218 * s, cy + 80 * s)
    rgba(ctx, G, 0.85)
    ctx.set_line_width(14 * s)
    ctx.stroke()
    # boca + té
    ellipse(ctx, cx, cy, 230 * s, 48 * s)
    rgba(ctx, "#fffaf0")
    ctx.fill_preserve()
    rgba(ctx, DG)
    ctx.set_line_width(ow)
    ctx.stroke()
    ellipse(ctx, cx, cy + 6 * s, 205 * s, 36 * s)
    g = cairo.RadialGradient(cx - 40 * s, cy, 10, cx, cy + 6 * s, 210 * s)
    g.add_color_stop_rgb(0, 0.96, 0.74, 0.38)
    g.add_color_stop_rgb(1, 0.80, 0.52, 0.20)
    ctx.set_source(g)
    ctx.fill()
    if slices:
        for i, (dx, r) in enumerate(((-95, 46), (30, 54), (125, 40))):
            bob = math.sin(t * 1.6 + i * 2) * 3 * s
            ginger_slice(ctx, cx + dx * s, cy + 6 * s + bob, r * s, 0.26, 0, 0.96)
        # brillo
        ellipse(ctx, cx - 70 * s, cy - 2 * s, 60 * s, 8 * s)
        rgba(ctx, WHITE, 0.35)
        ctx.fill()


def capsule(ctx, cx, cy, L, r, rot, a=1.0):
    with saved(ctx):
        ctx.translate(cx, cy)
        ctx.rotate(rot)
        rrect(ctx, -L / 2, -r, L, 2 * r, r)
        rgba(ctx, WHITE, a)
        ctx.fill()
        ctx.save()
        ctx.rectangle(0, -r - 2, L / 2 + 2, 2 * r + 4)
        ctx.clip()
        rrect(ctx, -L / 2, -r, L, 2 * r, r)
        rgba(ctx, G, a)
        ctx.fill()
        ctx.restore()
        rrect(ctx, -L / 2, -r, L, 2 * r, r)
        rgba(ctx, DG, a)
        ctx.set_line_width(7)
        ctx.stroke()
        ctx.move_to(0, -r)
        ctx.line_to(0, r)
        ctx.stroke()
        rrect(ctx, -L / 2 + r * 0.5, -r * 0.6, L * 0.35, r * 0.35, r * 0.17)
        rgba(ctx, WHITE, 0.6 * a)
        ctx.fill()


def tablet(ctx, cx, cy, r, a=1.0):
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    rgba(ctx, WHITE, a)
    ctx.fill_preserve()
    rgba(ctx, DG, a)
    ctx.set_line_width(7)
    ctx.stroke()
    ctx.move_to(cx - r * 0.6, cy)
    ctx.line_to(cx + r * 0.6, cy)
    ctx.stroke()


def warn_triangle(ctx, cx, cy, s, fg, bg):
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(cx, cy - s)
    ctx.line_to(cx + s * 1.1, cy + s * 0.85)
    ctx.line_to(cx - s * 1.1, cy + s * 0.85)
    ctx.close_path()
    rgba(ctx, bg)
    ctx.set_line_width(s * 0.25)
    ctx.stroke_preserve()
    ctx.fill()
    rrect(ctx, cx - s * 0.1, cy - s * 0.45, s * 0.2, s * 0.75, s * 0.1)
    rgba(ctx, fg)
    ctx.fill()
    ctx.arc(cx, cy + s * 0.55, s * 0.12, 0, 2 * math.pi)
    ctx.fill()


def person_pregnant(ctx, cx, cy, s, color, a=1.0):
    rgba(ctx, color, a)
    ctx.arc(cx, cy - 0.62 * s, 0.22 * s, 0, 2 * math.pi)
    ctx.fill()
    ctx.move_to(cx - 0.26 * s, cy + 0.9 * s)
    ctx.line_to(cx - 0.22 * s, cy - 0.2 * s)
    ctx.curve_to(cx - 0.2 * s, cy - 0.34 * s, cx + 0.2 * s, cy - 0.34 * s, cx + 0.22 * s, cy - 0.2 * s)
    ctx.curve_to(cx + 0.62 * s, cy - 0.05 * s, cx + 0.62 * s, cy + 0.5 * s, cx + 0.2 * s, cy + 0.52 * s)
    ctx.line_to(cx + 0.22 * s, cy + 0.9 * s)
    ctx.close_path()
    ctx.fill()


def flame(ctx, cx, cy, s, a=1.0, t=0.0):
    f = 1 + math.sin(t * 9) * 0.05
    for k, col in ((1.0, R), (0.62, "#ff9a3d"), (0.32, "#ffd36b")):
        ss_ = s * k
        ctx.move_to(cx, cy - ss_ * 1.25 * f)
        ctx.curve_to(cx + ss_ * 0.9, cy - ss_ * 0.4, cx + ss_ * 0.85, cy + ss_ * 0.6, cx, cy + ss_ * 0.62)
        ctx.curve_to(cx - ss_ * 0.85, cy + ss_ * 0.6, cx - ss_ * 0.9, cy - ss_ * 0.3, cx, cy - ss_ * 1.25 * f)
        rgba(ctx, col, a)
        ctx.fill()


def med_cross(ctx, cx, cy, s, fg, bg, a=1.0):
    ctx.arc(cx, cy, s, 0, 2 * math.pi)
    rgba(ctx, bg, a)
    ctx.fill()
    rrect(ctx, cx - s * 0.18, cy - s * 0.58, s * 0.36, s * 1.16, s * 0.08)
    rrect(ctx, cx - s * 0.58, cy - s * 0.18, s * 1.16, s * 0.36, s * 0.08)
    rgba(ctx, fg, a)
    ctx.fill()


def gauge(ctx, cx, cy, r, v, thick, label_size, t, alpha=1.0, glow=True):
    """Medidor semicircular MITO↔VERDAD. v en [0,1]."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # pista
    ctx.arc(cx, cy, r, math.pi, 2 * math.pi)
    rgba(ctx, "#e3ebe4", alpha)
    ctx.set_line_width(thick + 10)
    ctx.stroke()
    lg = cairo.LinearGradient(cx - r, 0, cx + r, 0)
    lg.add_color_stop_rgba(0, *hx("#9aa7a0", alpha))
    lg.add_color_stop_rgba(0.5, *hx(T, alpha))
    lg.add_color_stop_rgba(1, *hx(G, alpha))
    ctx.arc(cx, cy, r, math.pi, 2 * math.pi)
    ctx.set_source(lg)
    ctx.set_line_width(thick)
    ctx.stroke()
    # marcas
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    for i in range(11):
        a = math.pi + i * math.pi / 10
        r1, r2 = r - thick * 0.9, r - thick * (1.3 if i % 5 == 0 else 1.1)
        ctx.move_to(cx + r1 * math.cos(a), cy + r1 * math.sin(a))
        ctx.line_to(cx + r2 * math.cos(a), cy + r2 * math.sin(a))
    rgba(ctx, DG, 0.35 * alpha)
    ctx.set_line_width(max(2, thick * 0.12))
    ctx.stroke()
    # etiquetas
    hi = ss((v - 0.78) / 0.1)
    text(ctx, "MITO", cx - r, cy + label_size * 1.45, label_size, "#7d8a83", alpha=alpha)
    if glow and hi > 0:
        pulse = 0.5 + 0.5 * math.sin(t * 6)
        gw = text_w(ctx, "VERDAD", label_size)
        g = cairo.RadialGradient(cx + r, cy + label_size, 0, cx + r, cy + label_size, gw)
        g.add_color_stop_rgba(0, *hx(G, 0.35 * hi * (0.6 + 0.4 * pulse) * alpha)[:3], 0.35 * hi * (0.6 + 0.4 * pulse) * alpha)
        g.add_color_stop_rgba(1, *hx(G)[:3], 0)
        ctx.set_source(g)
        ctx.arc(cx + r, cy + label_size, gw, 0, 2 * math.pi)
        ctx.fill()
    text(ctx, "VERDAD", cx + r, cy + label_size * 1.45, label_size, lerpc(hx(DG), hx(G), hi), alpha=alpha)
    # aguja
    ang = math.pi + clamp(v) * math.pi
    L = r - thick * 0.4
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(cx + 3, cy + 5)
    ctx.line_to(cx + L * math.cos(ang) + 3, cy + L * math.sin(ang) + 5)
    ctx.set_source_rgba(0, 0, 0, 0.12 * alpha)
    ctx.set_line_width(thick * 0.32)
    ctx.stroke()
    ctx.move_to(cx, cy)
    ctx.line_to(cx + L * math.cos(ang), cy + L * math.sin(ang))
    rgba(ctx, DG, alpha)
    ctx.set_line_width(thick * 0.30)
    ctx.stroke()
    ctx.arc(cx, cy, thick * 0.55, 0, 2 * math.pi)
    rgba(ctx, DG, alpha)
    ctx.fill()
    ctx.arc(cx, cy, thick * 0.24, 0, 2 * math.pi)
    rgba(ctx, T, alpha)
    ctx.fill()


# ------------------------------------------------------------------ guion
SCENES = [  # (inicio, fin)
    (0.0, 8.1), (8.1, 11.0), (11.0, 15.5), (15.5, 20.6),
    (20.6, 32.2), (32.2, 40.3), (40.3, 43.9), (43.9, DUR),
]
TRANS = 0.5
WARN = (32.2, 40.3)

METER_KEYS = [(0.0, .50), (5.0, .60), (9.0, .66), (16.6, .74), (18.4, .93),
              (23.1, .64), (26.6, .69), (30.0, .62), (33.4, .55), (41.5, .84)]


def meter_value(t):
    v = METER_KEYS[0][1]
    for i in range(1, len(METER_KEYS)):
        t0, v1 = METER_KEYS[i]
        v0 = METER_KEYS[i - 1][1]
        if t >= t0:
            p = (t - t0) / 0.9
            if p < 1:
                # muelle amortiguado
                e = 1 - math.exp(-5 * p) * math.cos(p * 9)
                v = v0 + (v1 - v0) * e
            else:
                v = v1
    return v + math.sin(t * 7.3) * 0.004 + math.sin(t * 3.1) * 0.003


# ------------------------------------------------------------------ escenas
def scene1(ctx, t, zoom):
    t0, t1 = SCENES[0]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.08)
    draw_background(ctx, cam, t, tint=(1.0, 0.86, 0.62, 0.35))
    # ventana de cocina con luz cálida
    with cam.layer(0.35):
        wx, wy, ww, wh = 600, 440, 380, 470
        g = cairo.RadialGradient(wx + ww / 2, wy + wh / 2, 40, wx + ww / 2, wy + wh / 2, 520)
        g.add_color_stop_rgba(0, 1, 0.86, 0.6, 0.55)
        g.add_color_stop_rgba(1, 1, 0.86, 0.6, 0)
        ctx.set_source(g)
        ctx.paint()
        rrect(ctx, wx, wy, ww, wh, 26)
        g = cairo.LinearGradient(wx, wy, wx + ww, wy + wh)
        g.add_color_stop_rgb(0, 1, 0.95, 0.80)
        g.add_color_stop_rgb(1, 1, 0.84, 0.58)
        ctx.set_source(g)
        ctx.fill_preserve()
        rgba(ctx, DG, 0.55)
        ctx.set_line_width(14)
        ctx.stroke()
        ctx.move_to(wx + ww / 2, wy)
        ctx.line_to(wx + ww / 2, wy + wh)
        ctx.move_to(wx, wy + wh / 2)
        ctx.line_to(wx + ww, wy + wh / 2)
        ctx.set_line_width(10)
        ctx.stroke()
        # cortinas
        for side in (-1, 1):
            x = wx + ww / 2 + side * (ww / 2 + 10)
            ctx.move_to(x, wy - 30)
            ctx.curve_to(x - side * 90, wy + 140, x + side * 10, wy + 300, x - side * 70, wy + wh + 40)
            ctx.line_to(x + side * 40, wy + wh + 40)
            ctx.line_to(x + side * 40, wy - 30)
            ctx.close_path()
            rgba(ctx, G, 0.30)
            ctx.fill()
        # repisa con frasco
        rrect(ctx, 90, 700, 300, 18, 9)
        rgba(ctx, DG, 0.25)
        ctx.fill()
        rrect(ctx, 150, 590, 80, 110, 18)
        rgba(ctx, T, 0.45)
        ctx.fill()
        rrect(ctx, 260, 620, 70, 80, 16)
        rgba(ctx, G, 0.35)
        ctx.fill()
    # mesa
    with cam.layer(0.7):
        rrect(ctx, -60, 1180, W + 120, 520, 40)
        g = cairo.LinearGradient(0, 1180, 0, 1700)
        g.add_color_stop_rgb(0, 0.93, 0.85, 0.71)
        g.add_color_stop_rgb(1, 0.88, 0.78, 0.62)
        ctx.set_source(g)
        ctx.fill()
        for i in range(5):
            ctx.move_to(-60, 1230 + i * 70)
            ctx.curve_to(300, 1220 + i * 70, 700, 1245 + i * 70, W + 60, 1228 + i * 70)
        rgba(ctx, "#b8925e", 0.25)
        ctx.set_line_width(4)
        ctx.stroke()
        # raíz y rodajas sobre la mesa
        ginger_slice(ctx, 870, 1290, 52, 0.45, 0.2)
        ginger_slice(ctx, 960, 1255, 40, 0.45, -0.3)
        ginger_slice(ctx, 170, 1300, 46, 0.45, 0.1)
    # contraluz cálido detrás de la taza
    with cam.layer(0.9):
        flick = 1 + 0.04 * math.sin(t * 2.3) + 0.03 * math.sin(t * 5.1)
        g = cairo.RadialGradient(540, 640, 20, 540, 680, 560 * flick)
        g.add_color_stop_rgba(0, 1.0, 0.90, 0.66, 0.85)
        g.add_color_stop_rgba(0.45, 1.0, 0.78, 0.45, 0.35)
        g.add_color_stop_rgba(1, 1.0, 0.78, 0.45, 0)
        ctx.set_source(g)
        ctx.paint()
    with cam.layer(1.0):
        steam(ctx, t, 540, 870, width=260, n=56, height=640)
        cup(ctx, 540, 900, 1.0, t)
    with cam.layer(1.15):
        steam(ctx, t + 3.7, 560, 860, width=200, n=22, height=520)
    # título de apertura
    with cam.layer(1.25):
        p1 = prog(t, 0.15, 0.55)
        p2 = prog(t, 0.45, 0.55)
        out = 1 - prog(t, 7.3, 0.6)
        if p1 > 0:
            s1 = 0.7 + 0.3 * eback(p1, 1.8)
            with scaled_at(ctx, 540, 1300, s1):
                text(ctx, "¿El jengibre", 540, 1335, 112, DG, stroke=WHITE, sw=22, alpha=ss(p1 * 2) * out)
        if p2 > 0:
            wq = text_w(ctx, "QUITA", 112)
            wl = text_w(ctx, " las náuseas?", 92)
            tot = wq + 46 + wl
            fit = min(1.0, 820 / tot)
            s2 = (0.6 + 0.4 * eback(p2, 2.4)) * fit
            with scaled_at(ctx, 540, 1440, s2):
                x0 = 540 - tot / 2
                a = ss(p2 * 2) * out
                rrect(ctx, x0 - 6, 1370, wq + 52, 130, 30)
                rgba(ctx, G, a)
                ctx.fill()
                text(ctx, "QUITA", x0 + 20, 1476, 112, WHITE, anchor="l", alpha=a)
                text(ctx, " las náuseas?", x0 + wq + 46, 1474, 92, DG, anchor="l",
                     stroke=WHITE, sw=20, alpha=a)
    # destello de apertura
    if t < 1.4:
        fl = math.exp(-((t - 0.12) / 0.22) ** 2) if t > 0.12 else 1.0
        rgba(ctx, WHITE, 0.92 * fl)
        ctx.paint()
        # barrido de luz anamórfico
        p = prog(t, 0.35, 0.9)
        if 0 < p < 1:
            x = lerp(-300, W + 300, eout(p))
            g = cairo.LinearGradient(x - 260, 0, x + 260, 0)
            g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0)
            g.add_color_stop_rgba(0.5, 1, 0.97, 0.88, 0.75 * math.sin(math.pi * p))
            g.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
            ctx.set_source(g)
            rrect(ctx, -10, 1250, W + 20, 280, 140)
            ctx.fill()
            g = cairo.RadialGradient(x, 1400, 0, x, 1400, 240)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.9 * math.sin(math.pi * p))
            g.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.set_source(g)
            ctx.paint()


ROOT_BLOBS = [  # cx, cy, rx, ry, rot
    (540, 830, 330, 100, 0.0), (300, 760, 110, 80, -0.5), (230, 860, 90, 62, 0.4),
    (720, 740, 95, 85, 0.3), (830, 830, 110, 70, 0.1), (640, 930, 80, 52, -0.2),
    (420, 920, 70, 50, 0.3), (880, 700, 60, 45, -0.6),
]


def root_shape(ctx):
    ctx.set_line_width(20)
    for b in ROOT_BLOBS:
        ellipse(ctx, *b)
        rgba(ctx, DG)
        ctx.stroke()
    for b in ROOT_BLOBS:
        ellipse(ctx, *b)
        g = cairo.LinearGradient(0, 700, 0, 960)
        g.add_color_stop_rgb(0, 0.90, 0.74, 0.50)
        g.add_color_stop_rgb(1, 0.78, 0.58, 0.34)
        ctx.set_source(g)
        ctx.fill()
    # anillos de la piel
    ctx.set_line_width(4)
    for x in (260, 360, 470, 610, 700, 800):
        ctx.move_to(x, 760)
        ctx.curve_to(x + 14, 800, x + 14, 860, x, 900)
    rgba(ctx, "#a8773f", 0.45)
    ctx.stroke()


def scene2(ctx, t, zoom):
    t0, t1 = SCENES[1]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.07)
    draw_background(ctx, cam, t)
    lt = t - t0
    op = eout(prog(lt, 0.35, 0.9))                 # apertura del corte
    gap = 150 * op
    with cam.layer(1.0):
        # luz detrás
        g = cairo.RadialGradient(540, 830, 10, 540, 830, 520)
        g.add_color_stop_rgba(0, *hx("#fff3c4")[:3], 0.9 * op)
        g.add_color_stop_rgba(1, *hx("#fff3c4")[:3], 0)
        ctx.set_source(g)
        ctx.paint()
        for side in (-1, 1):
            with saved(ctx):
                ctx.translate(side * gap / 2, -12 * op)
                with scaled_at(ctx, 540, 830, 1, side * 0.07 * op):
                    if side < 0:
                        ctx.rectangle(-100, 0, 540, H)
                    else:
                        ctx.rectangle(540, 0, W, H)
                    ctx.clip()
                    root_shape(ctx)
                    # cara del corte
                    fw = 8 + 46 * op
                    ellipse(ctx, 540, 830, fw, 104)
                    rgba(ctx, DG)
                    ctx.set_line_width(9)
                    ctx.stroke_preserve()
                    rgba(ctx, "#f8e39a")
                    ctx.fill()
                    ellipse(ctx, 540, 830, fw * 0.62, 66)
                    rgba(ctx, "#e9c35f", 0.9)
                    ctx.set_line_width(5)
                    ctx.stroke()
                    for k in range(7):
                        yy = 830 + (k - 3) * 22
                        ctx.arc(540 + math.sin(k * 2.1) * fw * 0.3, yy, 4, 0, 2 * math.pi)
                    rgba(ctx, "#d9a53a", 0.8 * op)
                    ctx.fill()
        # línea de corte (destello)
        cp = prog(lt, 0.05, 0.35)
        if 0 < cp < 1:
            y0, y1 = 680, 980
            ctx.move_to(540, y0)
            ctx.line_to(540, lerp(y0, y1, eout(cp)))
            rgba(ctx, WHITE, 1 - cp * 0.5)
            ctx.set_line_width(10)
            ctx.stroke()
        # partículas que salen del corte
        for i in range(26):
            p = (lt * 0.5 + i / 26) % 1
            if lt < 0.9:
                continue
            ang = -math.pi / 2 + ((i * 0.618) % 1 - 0.5) * 2.2
            d = 60 + p * 340
            x = 540 + math.cos(ang) * d * 0.9
            y = 830 + math.sin(ang) * d * 0.5 + p * 260
            ctx.arc(x, y, 5 + 4 * (1 - p), 0, 2 * math.pi)
            rgba(ctx, "#f2c94c" if i % 2 else G, 0.8 * math.sin(math.pi * p))
            ctx.fill()
    with cam.layer(1.2):
        for i, (name, tt, cx) in enumerate((("GINGEROLES", 9.12, 290), ("SHOGAOLES", 10.08, 790))):
            s, a = pop(t, tt - 0.1)
            if a <= 0:
                continue
            # línea al corte
            ctx.move_to(540 + (-1 if i == 0 else 1) * gap / 2, 900)
            ctx.curve_to(540 + (cx - 540) * 0.2, 1040, cx, 1000, cx, 1110)
            ctx.set_dash([4, 16])
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_line_width(7)
            rgba(ctx, G, a * 0.8)
            ctx.stroke()
            ctx.set_dash([])
            with scaled_at(ctx, cx, 1250, s):
                card(ctx, cx - 225, 1110, 450, 290, 36, WHITE, G, 6, a)
                rrect(ctx, cx - 225, 1110, 450, 14, 7)
                molecule(ctx, cx - 10, 1200, 56, G if i == 0 else T, t + i, a)
                text(ctx, name, cx, 1330, 62, DG, alpha=a)
                text(ctx, "compuesto activo", cx, 1375, 32, G, FONT_XB, alpha=a)


def stomach_path(ctx, cx, cy, s):
    ctx.move_to(cx - 120 * s, cy - 300 * s)
    ctx.curve_to(cx - 60 * s, cy - 330 * s, cx + 10 * s, cy - 320 * s, cx + 40 * s, cy - 250 * s)
    ctx.curve_to(cx + 90 * s, cy - 150 * s, cx + 300 * s, cy - 150 * s, cx + 270 * s, cy + 80 * s)
    ctx.curve_to(cx + 250 * s, cy + 250 * s, cx + 60 * s, cy + 330 * s, cx - 120 * s, cy + 250 * s)
    ctx.curve_to(cx - 200 * s, cy + 215 * s, cx - 250 * s, cy + 170 * s, cx - 300 * s, cy + 190 * s)
    ctx.curve_to(cx - 330 * s, cy + 200 * s, cx - 340 * s, cy + 120 * s, cx - 300 * s, cy + 100 * s)
    ctx.curve_to(cx - 230 * s, cy + 70 * s, cx - 200 * s, cy + 60 * s, cx - 170 * s, cy + 20 * s)
    ctx.curve_to(cx - 120 * s, cy - 60 * s, cx - 170 * s, cy - 200 * s, cx - 120 * s, cy - 300 * s)
    ctx.close_path()


def scene3(ctx, t, zoom):
    t0, t1 = SCENES[2]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.07)
    calm = ss((t - 12.4) / 2.6)
    tint = lerpc(hx(R, 0.10), hx(G, 0.10), calm)
    draw_background(ctx, cam, t, tint=tint)
    cx, cy, s = 560, 900, 1.15
    sig = 1 - prog(t, 11.0, 0.35) * 0
    with cam.layer(0.9):
        # esófago
        ctx.move_to(cx - 95 * s, cy - 290 * s)
        ctx.curve_to(cx - 90 * s, cy - 420 * s, cx - 70 * s, cy - 420 * s, cx - 60 * s, cy - 450 * s)
        rgba(ctx, DG)
        ctx.set_line_width(92 * s)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.move_to(cx - 95 * s, cy - 290 * s)
        ctx.curve_to(cx - 90 * s, cy - 420 * s, cx - 70 * s, cy - 420 * s, cx - 60 * s, cy - 450 * s)
        rgba(ctx, "#f6d6cf")
        ctx.set_line_width(72 * s)
        ctx.stroke()
        # estómago
        stomach_path(ctx, cx, cy, s)
        rgba(ctx, DG)
        ctx.set_line_width(14)
        ctx.stroke_preserve()
        inner = lerpc(hx("#f9cfc5"), hx("#d6f1e6"), calm)
        rgba(ctx, inner)
        ctx.fill()
        with saved(ctx):
            stomach_path(ctx, cx, cy, s * 0.86)
            ctx.translate(0, 0)
            ctx.clip()
            stomach_path(ctx, cx, cy, s * 0.86)
            rgba(ctx, WHITE, 0.45)
            ctx.fill()
            # ondas
            amp = lerp(42, 7, calm)
            freq = lerp(0.045, 0.018, calm)
            spd = lerp(7.0, 2.0, calm)
            col = lerpc(hx(R), hx(G), calm)
            ctx.set_line_width(13)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for k in range(6):
                y0 = cy - 220 + k * 92
                for xi in range(0, 81):
                    x = cx - 400 + xi * 10
                    y = y0 + math.sin(x * freq + t * spd + k * 1.3) * amp * (0.7 + 0.3 * math.sin(k + t))
                    (ctx.move_to if xi == 0 else ctx.line_to)(x, y)
                rgba(ctx, col, 0.55 + 0.1 * (k % 2))
                ctx.stroke()
        # moléculas que llegan (compuestos)
        for i in range(5):
            p = prog(t, 11.1 + i * 0.25, 1.6)
            if 0 < p < 1:
                x = lerp(-80, cx - 120 + i * 60, eout(p))
                y = lerp(1300 + i * 30, cy + 40 - i * 40, eout(p))
                molecule(ctx, x, y, 30, G, t + i, ss(p * 3) * (1 - ss((p - 0.8) * 5)))
    # señales nerviosas al cerebro
    with cam.layer(1.05):
        bx, by = 870, 560
        sp = prog(t, 13.3, 0.5)
        ctx.move_to(cx + 200, cy - 170)
        ctx.curve_to(cx + 380, cy - 220, bx - 40, by + 260, bx, by + 70)
        ctx.set_line_width(9)
        ctx.set_dash([2, 18])
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        rgba(ctx, DG, 0.4)
        ctx.stroke()
        ctx.set_dash([])
        pts = [(cx + 200, cy - 170), (cx + 380, cy - 220), (bx - 40, by + 260), (bx, by + 70)]

        def bez(u):
            a, b, c, d = pts
            return tuple((1 - u) ** 3 * a[j] + 3 * (1 - u) ** 2 * u * b[j] + 3 * (1 - u) * u * u * c[j]
                         + u ** 3 * d[j] for j in range(2))
        col = lerpc(hx(R), hx(G), calm)
        rate = lerp(1.6, 0.5, calm)
        for i in range(4):
            u = (t * rate + i / 4) % 1
            x, y = bez(u)
            g = cairo.RadialGradient(x, y, 0, x, y, 34)
            g.add_color_stop_rgba(0, *col[:3], 0.9)
            g.add_color_stop_rgba(1, *col[:3], 0)
            ctx.set_source(g)
            ctx.arc(x, y, 34, 0, 2 * math.pi)
            ctx.fill()
        # cerebro
        for (dx, dy, r) in ((-45, -10, 52), (10, -35, 58), (55, -5, 50), (-15, 30, 50), (40, 32, 44)):
            ctx.arc(bx + dx, by + dy, r + 7, 0, 2 * math.pi)
            rgba(ctx, DG)
            ctx.fill()
        for (dx, dy, r) in ((-45, -10, 52), (10, -35, 58), (55, -5, 50), (-15, 30, 50), (40, 32, 44)):
            ctx.arc(bx + dx, by + dy, r, 0, 2 * math.pi)
            rgba(ctx, lerpc(hx("#ffd9d2"), hx("#dff4ec"), calm))
            ctx.fill()
        ctx.move_to(bx - 70, by)
        ctx.curve_to(bx - 40, by - 40, bx - 10, by + 30, bx + 20, by - 10)
        ctx.curve_to(bx + 40, by - 40, bx + 60, by + 20, bx + 80, by - 5)
        rgba(ctx, DG, 0.6)
        ctx.set_line_width(6)
        ctx.stroke()
        # chips
        s1, a1 = pop(t, 11.5)
        if a1 > 0:
            with scaled_at(ctx, 300, 1330, s1):
                chip(ctx, "ESTÓMAGO", 300, 1330, 48, WHITE, DG, a1)
        s2, a2 = pop(t, 13.45)
        if a2 > 0:
            with scaled_at(ctx, 790, 800, s2):
                chip(ctx, "SEÑALES DE NÁUSEA", 790, 800, 36, WHITE, lerpc(hx(R), hx(G), calm), a2)
        s3, a3 = pop(t, 14.6)
        if a3 > 0:
            with scaled_at(ctx, 760, 1330, s3):
                chip(ctx, "✓ SE CALMAN", 760, 1330, 48, WHITE, G, a3)


def scene4(ctx, t, zoom):
    t0, t1 = SCENES[3]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.06)
    draw_background(ctx, cam, t)
    with cam.layer(1.0):
        x, y, w, h = 80, 470, 920, 1000
        card(ctx, x, y, w, h, 44, WHITE)
        with saved(ctx):
            rrect(ctx, x, y, w, h, 44)
            ctx.clip()
            ctx.rectangle(x, y, w, 120)
            rgba(ctx, DG)
            ctx.fill()
        # icono documento
        rrect(ctx, x + 50, y + 28, 52, 66, 8)
        rgba(ctx, WHITE)
        ctx.fill()
        for k in range(3):
            ctx.rectangle(x + 60, y + 44 + k * 14, 32, 6)
        rgba(ctx, DG)
        ctx.fill()
        text(ctx, "ESTUDIO CLÍNICO", x + 130, y + 80, 44, WHITE, anchor="l", spacing=3)
        # embarazada
        s, a = pop(t, 16.3)
        if a > 0:
            with scaled_at(ctx, x + 150, y + 290, s):
                ctx.arc(x + 150, y + 290, 105, 0, 2 * math.pi)
                rgba(ctx, "#e4f3df", a)
                ctx.fill()
                person_pregnant(ctx, x + 140, y + 300, 135, G, a)
        p = prog(t, 15.7, 0.5)
        text(ctx, "Embarazadas:", x + 290, y + 260, 70, DG, anchor="l", alpha=ss(p * 2))
        p = prog(t, 18.6, 0.5)
        with scaled_at(ctx, x + 290, y + 350, 0.8 + 0.2 * eback(p)):
            text(ctx, "mejor que", x + 290, y + 345, 66, G, anchor="l", alpha=ss(p * 2))
            text(ctx, "placebo", x + 290, y + 420, 66, G, anchor="l", alpha=ss(p * 2))
        # gráfico
        gx, gy, gh = x + 130, y + 900, 380
        ctx.move_to(gx, gy - gh - 20)
        ctx.line_to(gx, gy)
        ctx.line_to(x + w - 90, gy)
        rgba(ctx, DG, 0.8)
        ctx.set_line_width(6)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        for k in range(1, 4):
            ctx.move_to(gx + 6, gy - k * gh / 3.3)
            ctx.line_to(x + w - 90, gy - k * gh / 3.3)
        rgba(ctx, DG, 0.10)
        ctx.set_line_width(3)
        ctx.stroke()
        text(ctx, "ALIVIO DE NÁUSEAS", gx + 20, gy - gh - 30, 30, DG, FONT_XB, anchor="l", alpha=0.7)
        bars = (("Placebo", 0.36, GREY, 17.3), ("Jengibre", 0.88, G, 18.3))
        for i, (lab, hv, col, tt) in enumerate(bars):
            bp = eback(prog(t, tt, 0.7), 1.2)
            bx = gx + 110 + i * 330
            bh = gh * hv * bp
            if bh > 1:
                rrect(ctx, bx, gy - bh, 200, bh + 18, 18)
                rgba(ctx, col)
                ctx.fill()
                ctx.rectangle(bx, gy, 200, 20)
                rgba(ctx, WHITE)
                ctx.fill()
                if i == 1:
                    # brillo
                    g = cairo.LinearGradient(bx, 0, bx + 200, 0)
                    g.add_color_stop_rgba(0, 1, 1, 1, 0.0)
                    g.add_color_stop_rgba(0.3, 1, 1, 1, 0.25)
                    g.add_color_stop_rgba(0.6, 1, 1, 1, 0.0)
                    ctx.set_source(g)
                    rrect(ctx, bx, gy - bh, 200, bh, 18)
                    ctx.fill()
            text(ctx, lab, bx + 100, gy + 60, 42, DG, alpha=ss(prog(t, tt - 0.2, 0.4)))
        # check
        s, a = pop(t, 19.5)
        if a > 0:
            cxk, cyk = gx + 440 + 100 + 120, gy - gh * 0.88 - 20
            with scaled_at(ctx, cxk, cyk, s):
                ctx.arc(cxk, cyk, 52, 0, 2 * math.pi)
                rgba(ctx, G, a)
                ctx.fill()
                ctx.move_to(cxk - 24, cyk + 2)
                ctx.line_to(cxk - 6, cyk + 20)
                ctx.line_to(cxk + 26, cyk - 18)
                rgba(ctx, WHITE, a)
                ctx.set_line_width(12)
                ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.stroke()
        # barrido de brillo al entrar
        p = prog(t, 15.6, 1.0)
        if 0 < p < 1:
            with saved(ctx):
                rrect(ctx, x, y, w, h, 44)
                ctx.clip()
                sx = lerp(x - 400, x + w + 400, p)
                g = cairo.LinearGradient(sx - 150, 0, sx + 150, 0)
                g.add_color_stop_rgba(0, 1, 1, 1, 0)
                g.add_color_stop_rgba(0.5, 1, 1, 1, 0.5)
                g.add_color_stop_rgba(1, 1, 1, 1, 0)
                ctx.set_source(g)
                ctx.paint()


def balance_angle(t):
    a = math.sin(t * 4) * 0.05 * (1 - prog(t, 20.6, 2.5))
    keys = [(23.1, 0.16), (26.5, 0.05), (29.9, 0.20)]
    v = 0.0
    prev = 0.0
    for tk, ang in keys:
        if t >= tk:
            p = (t - tk) / 1.0
            e = 1 - math.exp(-4 * p) * math.cos(p * 8) if p < 1.5 else 1
            v = prev + (ang - prev) * e
        prev = ang if t >= tk else prev
    return a + v


def scene5(ctx, t, zoom):
    t0, t1 = SCENES[4]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.05)
    draw_background(ctx, cam, t)
    th = balance_angle(t)
    px, py, half, sl = 540, 770, 330, 250
    with cam.layer(0.95):
        # base y poste
        rrect(ctx, px - 190, 1400, 380, 46, 23)
        rgba(ctx, DG)
        ctx.fill()
        rrect(ctx, px - 20, py, 40, 640, 14)
        ctx.fill()
        ctx.arc(px, py, 34, 0, 2 * math.pi)
        rgba(ctx, G)
        ctx.fill_preserve()
        rgba(ctx, DG)
        ctx.set_line_width(8)
        ctx.stroke()
        ends = []
        for side in (-1, 1):
            ex = px + side * half * math.cos(th)
            ey = py + side * half * math.sin(th)
            ends.append((ex, ey))
        with scaled_at(ctx, px, py, 1, th):
            rrect(ctx, px - half - 20, py - 14, 2 * half + 40, 28, 14)
            rgba(ctx, DG)
            ctx.fill()
        for i, (ex, ey) in enumerate(ends):
            pan_y = ey + sl
            ctx.move_to(ex, ey)
            ctx.line_to(ex - 120, pan_y)
            ctx.move_to(ex, ey)
            ctx.line_to(ex + 120, pan_y)
            rgba(ctx, DG, 0.7)
            ctx.set_line_width(5)
            ctx.stroke()
            ctx.arc(ex, ey, 14, 0, 2 * math.pi)
            rgba(ctx, DG)
            ctx.fill()
            # contenido del plato
            if i == 0:
                steam(ctx, t, ex, pan_y - 105, width=80, n=14, height=200)
                cup(ctx, ex, pan_y - 112, 0.33, t)
            else:
                capsule(ctx, ex - 40, pan_y - 40, 120, 30, -0.35)
                tablet(ctx, ex + 55, pan_y - 32, 34)
                capsule(ctx, ex + 10, pan_y - 86, 110, 27, 0.5)
            # plato
            ctx.move_to(ex - 140, pan_y)
            ctx.curve_to(ex - 110, pan_y + 50, ex + 110, pan_y + 50, ex + 140, pan_y)
            ctx.close_path()
            rgba(ctx, T)
            ctx.fill_preserve()
            rgba(ctx, DG)
            ctx.set_line_width(8)
            ctx.stroke()
            lab = "TÉ DE JENGIBRE" if i == 0 else "MEDICAMENTO"
            text(ctx, lab, ex, pan_y + 100, 38, DG, stroke=BG, sw=10)
    with cam.layer(1.15):
        # titular
        p = prog(t, 20.75, 0.5)
        if p > 0:
            with scaled_at(ctx, 540, 560, 0.8 + 0.2 * eback(p)):
                text(ctx, "¿Mejor que una pastilla?", 540, 580, 74, DG, stroke=WHITE, sw=18,
                     alpha=ss(p * 2))
        # sello NO
        if t >= 23.0:
            p = prog(t, 23.05, 0.28)
            out = 1 - prog(t, 26.1, 0.35)
            s = lerp(2.4, 1.0, eout(p))
            a = ss(p * 2) * out
            with scaled_at(ctx, 540, 690, s, -0.12):
                rrect(ctx, 540 - 120, 690 - 70, 240, 140, 30)
                rgba(ctx, WHITE, a * 0.92)
                ctx.fill_preserve()
                rgba(ctx, R, a)
                ctx.set_line_width(12)
                ctx.stroke()
                text(ctx, "NO", 540, 690 + 46, 130, R, alpha=a)
            if 0 < p < 1:
                ring = eout(p)
                ctx.arc(540, 690, 120 + ring * 220, 0, 2 * math.pi)
                rgba(ctx, R, (1 - ring) * 0.5)
                ctx.set_line_width(10)
                ctx.stroke()
        s, a = pop(t, 26.4)
        out = 1 - prog(t, 29.3, 0.3)
        if a > 0 and out > 0:
            with scaled_at(ctx, 540, 690, s):
                chip(ctx, "≈ tratamientos suaves", 540, 690, 46, WHITE, G, a * out)
        s, a = pop(t, 29.6)
        if a > 0:
            with scaled_at(ctx, 540, 690, s):
                chip(ctx, "No supera a los medicamentos", 540, 690, 42, WHITE, DG, a)


def scene6(ctx, t, zoom):
    t0, t1 = SCENES[5]
    sh = (0, 0)
    for tt in (32.4, 35.6, 38.1):
        d = t - tt
        if 0 < d < 0.35:
            k = (1 - d / 0.35) * 14
            sh = (math.sin(d * 90) * k, math.cos(d * 70) * k * 0.6)
    cam = Cam(ctx, t, t0, t1, zoom, push=0.05, shake=sh)
    pulse = 0.5 + 0.5 * math.sin(t * 4)
    draw_background(ctx, cam, t, tint=hx(R, 0.06 + 0.05 * pulse))
    with cam.layer(1.0):
        x, y, w, h = 70, 470, 940, 1020
        # resplandor rojo
        for k in range(6):
            e = 10 + k * 14
            rrect(ctx, x - e, y - e, w + 2 * e, h + 2 * e, 50 + e)
            rgba(ctx, R, (0.05 + 0.04 * pulse) * (1 - k / 6))
            ctx.set_line_width(14)
            ctx.stroke()
        card(ctx, x, y, w, h, 46, "#fffaf8", R, 10)
        with saved(ctx):
            rrect(ctx, x, y, w, h, 46)
            ctx.clip()
            ctx.rectangle(x, y, w, 170)
            rgba(ctx, R)
            ctx.fill()
            # franjas de advertencia
            for k in range(-2, 22):
                xx = x + k * 60 + (t * 40) % 60
                ctx.move_to(xx, y + 170)
                ctx.line_to(xx + 30, y + 170)
                ctx.line_to(xx + 10, y + 190)
                ctx.line_to(xx - 20, y + 190)
                ctx.close_path()
            rgba(ctx, R, 0.35)
            ctx.fill()
        ws = 1 + 0.06 * pulse
        with scaled_at(ctx, x + 110, y + 88, ws):
            warn_triangle(ctx, x + 110, y + 90, 50, R, WHITE)
        text(ctx, "ADVERTENCIA", x + 190, y + 112, 74, WHITE, anchor="l", spacing=2)
        rows = [
            (32.4, "flame", ("En exceso:", DG), ("acidez", R)),
            (35.6, "preg", ("¿Embarazada o con", DG), ("anticoagulantes?", R)),
            (38.1, "cross", ("Consulta a", DG), ("tu médico", R)),
        ]
        for i, (tt, ic, l1, l2) in enumerate(rows):
            s, a = pop(t, tt - 0.05)
            if a <= 0:
                continue
            ry = y + 330 + i * 255
            with scaled_at(ctx, x + 140, ry, s):
                ctx.arc(x + 140, ry, 80, 0, 2 * math.pi)
                rgba(ctx, "#fde3dd", a)
                ctx.fill()
                if ic == "flame":
                    flame(ctx, x + 140, ry + 8, 52, a, t)
                elif ic == "preg":
                    person_pregnant(ctx, x + 130, ry + 6, 95, R, a)
                    capsule(ctx, x + 190, ry + 50, 60, 15, -0.6, a)
                else:
                    med_cross(ctx, x + 140, ry, 62, WHITE, R, a)
            dx = 60 * (1 - eout(prog(t, tt - 0.05, 0.45)))
            text(ctx, l1[0], x + 260 + dx, ry - 8, 56, l1[1], anchor="l", alpha=a)
            text(ctx, l2[0], x + 260 + dx, ry + 62, 64, l2[1], anchor="l", alpha=a)
            if i < 2:
                ctx.move_to(x + 70, ry + 128)
                ctx.line_to(x + w - 70, ry + 128)
                rgba(ctx, R, 0.18 * a)
                ctx.set_line_width(3)
                ctx.stroke()


def scene7(ctx, t, zoom):
    t0, t1 = SCENES[6]
    d = t - 41.58
    sh = (0, 0)
    if 0 < d < 0.4:
        k = (1 - d / 0.4) * 22
        sh = (math.sin(d * 80) * k, math.cos(d * 65) * k)
    cam = Cam(ctx, t, t0, t1, zoom, push=0.07, shake=sh)
    draw_background(ctx, cam, t, tint=hx(G, 0.10))
    with cam.layer(1.0):
        p = prog(t, 40.5, 0.5)
        with scaled_at(ctx, 540, 560, 0.8 + 0.2 * eback(p)):
            text(ctx, "VEREDICTO", 540, 590, 96, DG, stroke=WHITE, sw=18, alpha=ss(p * 2), spacing=6)
        # rayos de luz verdes
        rp = ss((t - 41.5) / 0.6)
        if rp > 0:
            with saved(ctx):
                ctx.translate(540, 1000)
                ctx.rotate(t * 0.15)
                for k in range(14):
                    ctx.rotate(2 * math.pi / 14)
                    ctx.move_to(0, 0)
                    ctx.line_to(900, -70)
                    ctx.line_to(900, 70)
                    ctx.close_path()
                g = cairo.RadialGradient(0, 0, 100, 0, 0, 900)
                g.add_color_stop_rgba(0, *hx(G)[:3], 0.16 * rp)
                g.add_color_stop_rgba(1, *hx(G)[:3], 0)
                ctx.set_source(g)
                ctx.fill()
        card(ctx, 140, 680, 800, 520, 50, WHITE)
        gauge(ctx, 540, 1050, 290, meter_value(t), 56, 46, t)
    with cam.layer(1.2):
        if d > -0.05:
            p = prog(t, 41.55, 0.3)
            s = lerp(2.6, 1.0, eout(p))
            a = ss(p * 2.5)
            cx, cy = 540, 1390
            with scaled_at(ctx, cx, cy, s, -0.09):
                rrect(ctx, cx - 380, cy - 130, 760, 260, 36)
                rgba(ctx, WHITE, a * 0.95)
                ctx.fill_preserve()
                rgba(ctx, G, a)
                ctx.set_line_width(14)
                ctx.stroke()
                rrect(ctx, cx - 358, cy - 108, 716, 216, 24)
                ctx.set_line_width(5)
                ctx.stroke()
                text(ctx, "VERDAD", cx, cy + 10, 118, G, alpha=a, spacing=4)
                lp = prog(t, 42.7, 0.35)
                text(ctx, "CON LÍMITES", cx, cy + 82, 56, DG, alpha=a * (0.35 + 0.65 * ss(lp * 2)),
                     spacing=4)
            if 0 < p < 1 or 0 < d < 0.8:
                q = clamp(d / 0.8)
                ctx.arc(cx, cy, 200 + q * 500, 0, 2 * math.pi)
                rgba(ctx, G, (1 - q) * 0.45)
                ctx.set_line_width(14)
                ctx.stroke()
                for i in range(22):
                    ang = i * 2 * math.pi / 22 + 0.3
                    r = 260 + eout(q) * 380
                    ctx.arc(cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.7, 9 * (1 - q) + 2,
                            0, 2 * math.pi)
                    rgba(ctx, G if i % 2 else T, 1 - q)
                    ctx.fill()


LOGO = None


def logo_surface():
    global LOGO
    if LOGO is None:
        im = Image.open(os.path.join(ASSETS, "logo.png")).convert("RGBA")
        arr = np.ascontiguousarray(np.array(im)[..., [2, 1, 0, 3]])
        LOGO = (cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32,
                                                   im.width, im.height, im.width * 4), arr)
    return LOGO[0]


def scene8(ctx, t, zoom):
    t0, t1 = SCENES[7]
    cam = Cam(ctx, t, t0, t1, zoom, push=0.05)
    draw_background(ctx, cam, t)
    with cam.layer(1.0):
        p = eout(prog(t, t0, 1.0))
        s = 0.95 * (0.9 + 0.1 * p)
        lx, ly = 540, 330 + 0.95 * 540
        surf = logo_surface()
        with saved(ctx):
            ctx.translate(lx, ly)
            ctx.scale(s, s)
            ctx.translate(-540, -540)
            pat = cairo.SurfacePattern(surf)
            pat.set_filter(cairo.FILTER_BEST)
            ctx.set_source(pat)
            ctx.rectangle(0, 0, 1080, 1080)
            ctx.fill()
        # barrido de luz
        q = prog(t, 44.6, 1.3)
        if 0 < q < 1:
            with saved(ctx):
                ctx.rectangle(100, 450, 880, 700)
                ctx.clip()
                sx = lerp(0, W + 300, q)
                g = cairo.LinearGradient(sx - 200, 300, sx + 200, 900)
                g.add_color_stop_rgba(0, 1, 1, 1, 0)
                g.add_color_stop_rgba(0.5, 1, 1, 1, 0.55)
                g.add_color_stop_rgba(1, 1, 1, 1, 0)
                ctx.set_source(g)
                ctx.paint()
        s2, a2 = pop(t, 44.0)
        if a2 > 0:
            with scaled_at(ctx, 540, 1260, s2 * (1 + 0.03 * math.sin(t * 5))):
                chip(ctx, "¡SÍGUEME!", 540, 1260, 72, WHITE, G, a2, pad=70)
        a3 = ss(prog(t, 46.4, 0.5))
        dy = 30 * (1 - eout(prog(t, 46.4, 0.5)))
        text(ctx, "Un remedio sin ciencia", 540, 1430 + dy, 54, DG, alpha=a3)
        a4 = ss(prog(t, 47.8, 0.5))
        text(ctx, "es solo una creencia", 540, 1500 + dy, 54, G, alpha=a4)


SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]

# ------------------------------------------------------------------ subtítulos
GREEN_WORDS = {"jengibre", "té", "abuela", "razón", "gingeroles", "shogaoles", "estómago", "náuseas",
               "embarazadas", "placebo", "pastilla", "ciencia", "medicamentos", "suaves", "verdad",
               "límites", "remedio", "creencia", "veredicto", "compuestos", "señales"}
RED_WORDS = {"acidez", "embarazada", "anticoagulantes", "consulta", "médico", "grandes", "cantidades",
             "exceso"}
FIX = {"asides.": "acidez.", "Veredicto?": "¿Veredicto?"}


def norm(w):
    return w.strip("¿?¡!.,;:…").lower()


def load_subs():
    words = json.load(open(os.path.join(ASSETS, "words.json")))
    out = []
    for i, w in enumerate(words):
        s = FIX.get(w["w"], w["w"])
        if s == "mejor" and abs(w["s"] - 21.5) < 0.2:
            s = "¿mejor"
        n = norm(s)
        if (n in RED_WORDS and WARN[0] <= w["s"] <= WARN[1]) or (n == "no" and (23 < w["s"] < 23.5 or 29.9 < w["s"] < 30.5)):
            col = R
        elif n in GREEN_WORDS:
            col = G
        else:
            col = "#111111"
        out.append(dict(w=s, s=w["s"], e=max(w["e"], w["s"] + 0.08), c=col))
    # agrupar en frases cortas
    chunks, cur = [], []
    for i, w in enumerate(out):
        if cur:
            prev = cur[-1]
            length = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            if (len(cur) >= 3 or length > 19 or prev["w"][-1] in ".,?!…" or w["s"] - prev["e"] > 0.35):
                chunks.append(cur)
                cur = []
        cur.append(w)
    chunks.append(cur)
    res = []
    for i, c in enumerate(chunks):
        start = c[0]["s"] - 0.05
        end = chunks[i + 1][0]["s"] - 0.05 if i + 1 < len(chunks) else c[-1]["e"] + 0.4
        end = min(end, c[-1]["e"] + 0.9)
        res.append((start, end, c))
    return res


SUBS = None


def draw_subs(ctx, t):
    global SUBS
    if SUBS is None:
        SUBS = load_subs()
    for start, end, ws in SUBS:
        if not (start <= t < end):
            continue
        size = 84
        font(ctx, size)
        sp = ctx.text_extents(" ").x_advance
        widths = [ctx.text_extents(w["w"]).x_advance for w in ws]
        total = sum(widths) + sp * (len(ws) - 1)
        if total > 980:
            size = size * 980 / total
            font(ctx, size)
            sp = ctx.text_extents(" ").x_advance
            widths = [ctx.text_extents(w["w"]).x_advance for w in ws]
            total = sum(widths) + sp * (len(ws) - 1)
        ent = prog(t, start, 0.14)
        ext = 1 - prog(t, end - 0.08, 0.08)
        sc = 0.86 + 0.14 * eback(ent, 2.0)
        cy = 262
        with scaled_at(ctx, 540, cy - size * 0.35, sc):
            x = 540 - total / 2
            for w, wd in zip(ws, widths):
                active = w["s"] - 0.04 <= t < w["e"] + 0.05
                said = t >= w["s"] - 0.04
                k = prog(t, w["s"] - 0.04, 0.12)
                ws_ = 1 + 0.10 * math.sin(math.pi * k) + (0.03 if active else 0)
                a = (1.0 if said else 0.55) * ss(ent * 2) * ext
                with scaled_at(ctx, x + wd / 2, cy - size * 0.35, ws_):
                    if active and w["c"] == "#111111":
                        # subrayado suave para la palabra en curso
                        rrect(ctx, x - 8, cy + 14, wd + 16, 12, 6)
                        rgba(ctx, T, 0.9 * a)
                        ctx.fill()
                    text(ctx, w["w"], x, cy, size, w["c"], anchor="l", stroke=WHITE, sw=16, alpha=a)
                x += wd + sp
        break


# ------------------------------------------------------------------ HUD
def draw_hud(ctx, t):
    # barra de progreso
    p = clamp(t / DUR)
    rgba(ctx, DG, 0.15)
    ctx.rectangle(0, 0, W, 14)
    ctx.fill()
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0, *hx(T)[:3])
    g.add_color_stop_rgb(1, *hx(G)[:3])
    ctx.set_source(g)
    rrect(ctx, -8, 0, W * p + 8, 14, 7)
    ctx.fill()
    gx = W * p
    gg = cairo.RadialGradient(gx, 7, 0, gx, 7, 30)
    gg.add_color_stop_rgba(0, 1, 1, 1, 0.9)
    gg.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(gg)
    ctx.arc(gx, 7, 30, 0, 2 * math.pi)
    ctx.fill()
    # subtítulos
    draw_subs(ctx, t)
    # medidor de verdad (fijo abajo a la izquierda)
    x, y, w, h = 36, 1608, 400, 272
    card(ctx, x, y, w, h, 30, WHITE, a=0.94)
    text(ctx, "MEDIDOR DE VERDAD", x + w / 2, y + 46, 25, DG, FONT_BLACK, spacing=1.5)
    gauge(ctx, x + w / 2, y + 200, 128, meter_value(t), 26, 23, t)


# ------------------------------------------------------------------ composición
def scene_index(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return len(SCENES) - 1


def render_scene(i, t, zoom=1.0):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(s)
    if zoom != 1.0:
        ctx.translate(W / 2, H / 2)
        ctx.scale(zoom, zoom)
        ctx.translate(-W / 2, -H / 2)
    SCENE_FN[i](ctx, t, 1.0)
    return s


def surf_np(s):
    s.flush()
    return np.ndarray((H, W, 4), np.uint8, s.get_data()).copy()


def blur_np(arr, r):
    if r < 0.5:
        return arr
    im = Image.fromarray(arr, "RGBA").resize((W // 2, H // 2), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(r / 2)).resize((W, H), Image.BICUBIC)
    return np.asarray(im)


def render_frame(f):
    t = f / FPS
    # ¿transición?
    trans = None
    for i in range(1, len(SCENES)):
        b = SCENES[i][0]
        if b - TRANS / 2 <= t < b + TRANS / 2:
            trans = (i - 1, i, (t - (b - TRANS / 2)) / TRANS)
    if trans:
        ia, ib, p = trans
        e = ss(p)
        A = surf_np(render_scene(ia, t, 1 + 0.22 * ss(p)))
        B = surf_np(render_scene(ib, t, 1.18 - 0.18 * ss(p)))
        A = blur_np(A, 26 * ss(p * 1.2)).astype(np.float32)
        B = blur_np(B, 26 * (1 - ss(p * 1.2 - 0.2))).astype(np.float32)
        out = (A * (1 - e) + B * e)
        # destello en el corte
        out += 30 * math.sin(math.pi * p)
        arr = np.ascontiguousarray(np.clip(out, 0, 255).astype(np.uint8))
        arr[..., 3] = 255
        surf = cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32, W, H, W * 4)
        keep = arr
    else:
        surf = render_scene(scene_index(t), t)
        keep = None
    ctx = cairo.Context(surf)
    vignette(ctx)
    draw_hud(ctx, t)
    # fundido a fondo limpio para enlazar con el video de cierre
    fo = ss((t - 48.95) / 0.5)
    if fo > 0:
        rgba(ctx, BG, fo)
        ctx.paint()
    surf.flush()
    data = bytes(surf.get_data())
    del keep
    return data


def render_chunk(args):
    idx, f0, f1 = args
    os.makedirs(os.path.join(OUT, "chunks"), exist_ok=True)
    path = os.path.join(OUT, "chunks", f"chunk_{idx:02d}.mkv")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-qp", "0",
           "-pix_fmt", "yuv444p", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        pr.stdin.write(render_frame(f))
        if (f - f0) % 48 == 0:
            print(f"[tramo {idx}] frame {f}/{f1}", flush=True)
    pr.stdin.close()
    pr.wait()
    return path


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "chunks"
    if mode == "frames":
        os.makedirs(os.path.join(OUT, "test"), exist_ok=True)
        for a in sys.argv[2:]:
            f = int(round(float(a) * FPS))
            d = render_frame(f)
            arr = np.frombuffer(d, np.uint8).reshape(H, W, 4)[..., [2, 1, 0]]
            Image.fromarray(arr).save(os.path.join(OUT, "test", f"t{float(a):05.2f}.png"))
            print("ok", a)
    else:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
        nchunks = n * 2
        step = math.ceil(NFRAMES / nchunks)
        jobs = [(i, i * step, min(NFRAMES, (i + 1) * step)) for i in range(nchunks)]
        with Pool(n) as pool:
            paths = pool.map(render_chunk, jobs)
        with open(os.path.join(OUT, "chunks", "list.txt"), "w") as fh:
            for p in paths:
                fh.write(f"file '{p}'\n")
        print("listo:", len(paths), "tramos,", NFRAMES, "frames")


if __name__ == "__main__":
    main()
