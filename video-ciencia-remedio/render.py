#!/usr/bin/env python3
"""La Ciencia del Remedio — "¿Vaporub en los pies quita la tos?"

Infografía médica 2D (pycairo + numpy + Pillow), render en paralelo y ffmpeg.
Uso:  python3 render.py [--workers N] [--preview t1,t2,...]
"""
import json, math, os, subprocess, sys, argparse, shutil
from multiprocessing import Process
import numpy as np
import cairo
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda p: os.path.join(HERE, "assets", p)
OUT = os.path.join(HERE, "out")
W, H, FPS = 1080, 1920, 24
AUDIO = A("voz_miguel.mp3")
CLOSING = A("cierre_la_ciencia_del_remedio.mp4")
MUSIC = A("musica_fondo.mp3")
DUR = 54.6
NFR = int(math.ceil(DUR * FPS))

def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

BG = hexc("#f3f8ef"); GREEN = hexc("#3fa34d"); DARK = hexc("#1f4d3a")
TURQ = hexc("#7fd3c4"); RED = hexc("#e5482f"); WHITE = (1, 1, 1, 1); INK = (0.06, 0.08, 0.07, 1)
SKIN = hexc("#f1c3a5"); SKIN_D = hexc("#d99c7b")

F_BLACK, F_XB, F_BOLD, F_SEMI = "Montserrat Black", "Montserrat ExtraBold", "Montserrat", "Montserrat SemiBold"

# ---------------------------------------------------------------- easing / util
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lin(t, a, b): return clamp((t - a) / (b - a)) if b != a else float(t >= a)
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def einout(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x, s=1.9):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def mix(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))
def appear(t, t0, d=0.45): return back(lin(t, t0, t0 + d))

# ---------------------------------------------------------------- cairo helpers
def rgba(ctx, c, a=None):
    ctx.set_source_rgba(c[0], c[1], c[2], c[3] if a is None else c[3] * a)

def rr(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def soft_shadow(ctx, x, y, w, h, r, a=0.16, spread=26, dy=14):
    for i in range(10):
        k = i / 9
        rr(ctx, x - spread * (1 - k), y + dy - spread * (1 - k), w + 2 * spread * (1 - k), h + 2 * spread * (1 - k), r + spread * (1 - k))
        ctx.set_source_rgba(0.07, 0.2, 0.14, a / 10)
        ctx.fill()

def card(ctx, x, y, w, h, r=36, fill=WHITE, border=None, bw=6, shadow=0.16):
    if shadow: soft_shadow(ctx, x, y, w, h, r, shadow)
    rr(ctx, x, y, w, h, r); rgba(ctx, fill); ctx.fill_preserve()
    if border: rgba(ctx, border); ctx.set_line_width(bw); ctx.stroke()
    else: ctx.new_path()

def font(ctx, face, size):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def tw(ctx, s, face, size):
    font(ctx, face, size); return ctx.text_extents(s).x_advance

def text(ctx, s, x, y, size, color=INK, face=F_XB, anchor="c", stroke=None, sw=0, alpha=1.0, spacing=0):
    """y is the baseline-centre (cap-height centred)."""
    font(ctx, face, size)
    fe = ctx.font_extents()
    if spacing:
        widths = [ctx.text_extents(ch).x_advance for ch in s]
        w = sum(widths) + spacing * (len(s) - 1)
    else:
        w = ctx.text_extents(s).x_advance
    x0 = x - w / 2 if anchor == "c" else (x - w if anchor == "r" else x)
    yb = y + size * 0.36
    ctx.new_path()
    if spacing:
        cx = x0
        for ch, cw in zip(s, widths):
            ctx.move_to(cx, yb); ctx.text_path(ch); cx += cw + spacing
    else:
        ctx.move_to(x0, yb); ctx.text_path(s)
    if stroke is not None:
        rgba(ctx, stroke, alpha); ctx.set_line_width(sw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    rgba(ctx, color, alpha); ctx.fill()
    return w

def glow(ctx, x, y, r, c, a=0.5):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

def push(ctx, x, y, s=1.0, rot=0.0):
    ctx.save(); ctx.translate(x, y)
    if rot: ctx.rotate(rot)
    if s != 1.0: s = max(s, 1e-3); ctx.scale(s, s)

# ---------------------------------------------------------------- illustrations
def erlenmeyer(ctx, s, c, lw=6):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(-22, -90); ctx.line_to(-22, -30); ctx.line_to(-70, 60); ctx.curve_to(-76, 74, -70, 80, -56, 80)
    ctx.line_to(56, 80); ctx.curve_to(70, 80, 76, 74, 70, 60); ctx.line_to(22, -30); ctx.line_to(22, -90)
    ctx.move_to(-32, -90); ctx.line_to(32, -90)
    ctx.restore(); rgba(ctx, c); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()

def tube(ctx, s, c, lw=6):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(-18, -100); ctx.line_to(-18, 70); ctx.arc_negative(0, 70, 18, math.pi, 0); ctx.line_to(18, -100)
    ctx.move_to(-26, -100); ctx.line_to(26, -100)
    ctx.restore(); rgba(ctx, c); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()

def flask_round(ctx, s, c, lw=6):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(-16, -100); ctx.line_to(-16, -10)
    ctx.arc_negative(0, 40, 52, math.radians(-108), math.radians(-72))
    ctx.line_to(16, -100); ctx.move_to(-26, -100); ctx.line_to(26, -100)
    ctx.restore(); rgba(ctx, c); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()

def beaker(ctx, s, c, lw=6):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(-60, -80); ctx.line_to(-50, 70); ctx.curve_to(-49, 80, -45, 82, -38, 82); ctx.line_to(38, 82)
    ctx.curve_to(45, 82, 49, 80, 50, 70); ctx.line_to(60, -80)
    for yy in (-30, 0, 30): ctx.move_to(-44, yy); ctx.line_to(-24, yy)
    ctx.restore(); rgba(ctx, c); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()

def jar(ctx, s=1.0, lid_open=0.0, glass=TURQ):
    """Frasco de ungüento genérico, sin marca."""
    ctx.save(); ctx.scale(s, s)
    soft_shadow(ctx, -125, -70, 250, 170, 40, 0.2, 20, 18)
    # glass body
    rr(ctx, -125, -70, 250, 170, 44)
    g = cairo.LinearGradient(-125, 0, 125, 0)
    g.add_color_stop_rgba(0, glass[0] * .75, glass[1] * .8, glass[2] * .85, 1)
    g.add_color_stop_rgba(.45, glass[0], glass[1], glass[2], 1)
    g.add_color_stop_rgba(1, glass[0] * .7, glass[1] * .78, glass[2] * .82, 1)
    ctx.set_source(g); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    # blank label
    rr(ctx, -95, -20, 190, 82, 14); rgba(ctx, WHITE, .92); ctx.fill()
    for i, yy in enumerate((2, 22, 42)):
        rr(ctx, -70, yy - 4, 140 - i * 40, 8, 4); rgba(ctx, GREEN if i == 0 else TURQ, .7); ctx.fill()
    # highlight
    rr(ctx, -108, -52, 16, 120, 8); rgba(ctx, WHITE, .45); ctx.fill()
    # ointment top + lid
    ctx.save(); ctx.translate(0, -70)
    if lid_open > 0:
        ctx.save(); ctx.scale(1, 0.32); ctx.arc(0, 0, 112, 0, 2 * math.pi); ctx.restore()
        rgba(ctx, hexc("#e9f7f2")); ctx.fill()
    if lid_open >= 1: ctx.restore(); ctx.restore(); return
    ctx.translate(0, -lid_open * 170); ctx.push_group()
    rr(ctx, -132, -52, 264, 58, 20); rgba(ctx, DARK); ctx.fill()
    for xx in range(-110, 120, 22):
        ctx.move_to(xx, -44); ctx.line_to(xx, -2)
    rgba(ctx, WHITE, .12); ctx.set_line_width(5); ctx.stroke()
    rr(ctx, -120, -46, 240, 10, 5); rgba(ctx, WHITE, .18); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - lid_open)
    ctx.restore(); ctx.restore()

def sock_path(ctx):
    ctx.move_to(-260, -40); ctx.line_to(-34, -40)
    ctx.curve_to(-16, -42, -6, -92, -2, -142)
    ctx.curve_to(2, -182, 56, -192, 66, -150)
    ctx.curve_to(76, -112, 78, -40, 74, 8)
    ctx.curve_to(72, 46, 32, 48, 0, 44)
    ctx.line_to(-260, 44); ctx.close_path()

def foot_with_sock(ctx, shade=1.0, wiggle=0.0):
    ctx.save(); ctx.rotate(wiggle)
    sock_path(ctx)
    g = cairo.LinearGradient(0, -190, 0, 48)
    g.add_color_stop_rgba(0, .98 * shade, .98 * shade, .97 * shade, 1)
    g.add_color_stop_rgba(1, .84 * shade, .88 * shade, .86 * shade, 1)
    ctx.set_source(g); ctx.fill_preserve()
    rgba(ctx, DARK); ctx.set_line_width(7); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.save(); ctx.clip()
    # toe + heel patches
    ctx.arc(32, -150, 52, 0, 2 * math.pi); rgba(ctx, GREEN, .9 * shade); ctx.fill()
    ctx.arc(46, 30, 46, 0, 2 * math.pi); rgba(ctx, GREEN, .9 * shade); ctx.fill()
    # cuff stripes
    for i, xx in enumerate((-210, -180, -150)):
        ctx.rectangle(xx, -50, 16, 110); rgba(ctx, TURQ if i % 2 else GREEN, shade); ctx.fill()
    ctx.restore(); ctx.restore()

def feet_pair(ctx, t, s=1.0):
    push(ctx, 0, 0, s)
    push(ctx, 70, -38, 0.97); foot_with_sock(ctx, 0.86, 0.03 * math.sin(t * 2.1)); ctx.restore()
    push(ctx, 0, 0); foot_with_sock(ctx, 1.0, 0.03 * math.sin(t * 2.1 + 1.3)); ctx.restore()
    ctx.restore()

def leaf(ctx, s, c=GREEN, rot=0.0):
    ctx.save(); ctx.rotate(rot); ctx.scale(s, s)
    ctx.move_to(0, 60); ctx.curve_to(-55, 20, -45, -45, 0, -70); ctx.curve_to(45, -45, 55, 20, 0, 60)
    rgba(ctx, c); ctx.fill()
    ctx.move_to(0, 62); ctx.line_to(0, -55); rgba(ctx, WHITE, .7); ctx.set_line_width(4); ctx.stroke()
    for k in (-30, -5, 20):
        ctx.move_to(0, k + 12); ctx.line_to(-22, k - 8); ctx.move_to(0, k + 12); ctx.line_to(22, k - 8)
    ctx.set_line_width(3); ctx.stroke()
    ctx.restore()

def crystal(ctx, s):
    ctx.save(); ctx.scale(s, s)
    pts = [(0, -66), (44, -30), (36, 44), (0, 66), (-40, 40), (-46, -26)]
    ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()
    rgba(ctx, hexc("#eef8f6")); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    ctx.move_to(0, -66); ctx.line_to(-4, 10); ctx.line_to(36, 44); ctx.move_to(-4, 10); ctx.line_to(-40, 40)
    ctx.move_to(-4, 10); ctx.line_to(0, 66); rgba(ctx, TURQ); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()

def eucalyptus(ctx, s):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(0, 75); ctx.curve_to(10, 20, -10, -30, 4, -80); rgba(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    for i, (x, y, r) in enumerate([(-26, 40, 24), (28, 18, 24), (-24, -10, 21), (24, -38, 19), (-14, -62, 16)]):
        ctx.arc(x, y, r, 0, 2 * math.pi); rgba(ctx, hexc("#8fbfa8") if i % 2 else hexc("#6fa98f")); ctx.fill_preserve()
        rgba(ctx, DARK); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()

def head_path(ctx):
    ctx.move_to(120, 270)
    ctx.curve_to(130, 170, 225, 110, 215, -40)
    ctx.curve_to(205, -205, 60, -285, -60, -255)
    ctx.curve_to(-150, -230, -192, -145, -187, -72)
    ctx.curve_to(-188, -48, -200, -25, -236, 12)
    ctx.curve_to(-246, 24, -230, 38, -204, 40)
    ctx.curve_to(-210, 58, -198, 72, -204, 88)
    ctx.curve_to(-210, 104, -194, 118, -188, 134)
    ctx.curve_to(-172, 170, -112, 180, -60, 172)
    ctx.line_to(-40, 270); ctx.close_path()

def brain(ctx, glowk=0.0, t=0.0):
    ctx.save(); ctx.translate(30, -125)
    if glowk > 0: glow(ctx, 0, 0, 230, TURQ, 0.55 * glowk)
    lobes = [(-80, 10, 62), (-30, -40, 66), (40, -42, 64), (92, 0, 56), (50, 38, 60), (-20, 36, 62)]
    for x, y, r in lobes:
        ctx.arc(x, y, r, 0, 2 * math.pi); ctx.new_sub_path()
    rgba(ctx, mix(hexc("#cdebd0"), hexc("#bff0e6"), glowk)); ctx.fill()
    for x, y, r in lobes:
        ctx.arc(x, y, r, 0, 2 * math.pi)
        rgba(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
    # fill again to hide inner strokes, keep outline look
    for x, y, r in lobes:
        ctx.arc(x, y, r - 4, 0, 2 * math.pi); ctx.new_sub_path()
    rgba(ctx, mix(hexc("#cdebd0"), hexc("#bff0e6"), glowk)); ctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for pts in [(-100, 0, -60, -20, -40, 10), (-30, -60, 0, -30, 30, -55), (50, -10, 80, -30, 100, 10),
                (-40, 40, -10, 20, 20, 45), (40, 30, 60, 50, 90, 30)]:
        ctx.move_to(pts[0], pts[1]); ctx.curve_to(pts[2], pts[3], pts[2] + 10, pts[3] + 30, pts[4], pts[5])
    rgba(ctx, GREEN); ctx.set_line_width(6); ctx.stroke()
    ctx.restore()

def moon(ctx, r):
    glow(ctx, 0, 0, r * 3.2, hexc("#dfe9ff"), 0.35)
    ctx.arc(0, 0, r, 0, 2 * math.pi); rgba(ctx, hexc("#fbf6dc")); ctx.fill()
    for x, y, rr_ in ((-r * .3, -r * .2, r * .18), (r * .25, r * .25, r * .14), (r * .15, -r * .4, r * .09)):
        ctx.arc(x, y, rr_, 0, 2 * math.pi); rgba(ctx, hexc("#e6dfbd")); ctx.fill()

def warn_triangle(ctx, s, c=RED):
    ctx.save(); ctx.scale(s, s)
    ctx.move_to(0, -62); ctx.line_to(66, 52); ctx.line_to(-66, 52); ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); rgba(ctx, c); ctx.set_line_width(18); ctx.stroke_preserve(); ctx.fill()
    rr(ctx, -8, -24, 16, 48, 8); rgba(ctx, WHITE); ctx.fill()
    ctx.arc(0, 38, 9, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

def baby(ctx, s, t):
    ctx.save(); ctx.scale(s, s)
    ctx.arc(0, 0, 90, 0, 2 * math.pi); rgba(ctx, SKIN); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    ctx.move_to(-10, -88); ctx.curve_to(-30, -120, 20, -130, 10, -100); rgba(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    for x in (-34, 34):  # closed eyes
        ctx.arc(x, -6, 14, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    for x in (-58, 58):
        ctx.arc(x, 22, 16, 0, 2 * math.pi); rgba(ctx, hexc("#f2a08a"), .6); ctx.fill()
    ctx.arc(0, 18, 9, 0, math.pi * 2); rgba(ctx, SKIN_D); ctx.fill()  # nose
    ctx.arc(0, 50, 22, 0, 2 * math.pi); rgba(ctx, TURQ); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()

def no_sign(ctx, r, k=1.0):
    ctx.save(); ctx.set_line_width(r * 0.16)
    ctx.arc(0, 0, r, 0, 2 * math.pi); rgba(ctx, RED); ctx.stroke()
    a = math.radians(-135); b = math.radians(45)
    ctx.move_to(r * math.cos(a), r * math.sin(a))
    ctx.line_to(r * math.cos(a) + (r * math.cos(b) - r * math.cos(a)) * k, r * math.sin(a) + (r * math.sin(b) - r * math.sin(a)) * k)
    ctx.stroke(); ctx.restore()

def kid(ctx, s, t, dots=0.0):
    ctx.save(); ctx.scale(s, s)
    # pillow + blanket (lying)
    rr(ctx, -330, -120, 240, 150, 70); rgba(ctx, WHITE); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(6); ctx.stroke()
    # torso
    rr(ctx, -150, -70, 380, 150, 70); rgba(ctx, hexc("#cfe9f0")); ctx.fill_preserve(); rgba(ctx, DARK); ctx.stroke()
    # neck + head
    rr(ctx, -190, -40, 70, 70, 20); rgba(ctx, SKIN); ctx.fill_preserve(); rgba(ctx, DARK); ctx.stroke()
    ctx.arc(-240, -20, 78, 0, 2 * math.pi); rgba(ctx, SKIN); ctx.fill_preserve(); rgba(ctx, DARK); ctx.stroke()
    ctx.arc(-240, -36, 80, math.pi * 1.0, math.pi * 1.9); rgba(ctx, hexc("#5a3b2a")); ctx.fill()
    ctx.arc(-250, -10, 13, 0.1 * math.pi, 0.9 * math.pi); rgba(ctx, DARK); ctx.set_line_width(5); ctx.stroke()
    ctx.arc(-200, 25, 14, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    # blanket over legs
    ctx.move_to(60, -80); ctx.curve_to(200, -110, 360, -90, 420, -40); ctx.line_to(430, 90); ctx.line_to(40, 90); ctx.close_path()
    rgba(ctx, GREEN); ctx.fill_preserve(); rgba(ctx, DARK); ctx.stroke()
    # application dots (chest + neck)
    if dots > 0:
        for (x, y) in ((-155, -5), (-60, 0), (0, -10)):
            pr = (t * 1.6 + x * 0.01) % 1.0
            ctx.arc(x, y, 18 + 50 * pr, 0, 2 * math.pi); rgba(ctx, TURQ, dots * (1 - pr)); ctx.set_line_width(6); ctx.stroke()
            ctx.arc(x, y, 18 * dots, 0, 2 * math.pi); rgba(ctx, TURQ, dots); ctx.fill_preserve(); rgba(ctx, DARK, dots); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()

# ---------------------------------------------------------------- precomputed assets (per process)
_CACHE = {}

def bg_lab_surface():
    if "bg" in _CACHE: return _CACHE["bg"]
    PW, PH = 1500, 2500
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    ctx = cairo.Context(surf)
    rng = np.random.default_rng(7)
    shapes = [erlenmeyer, tube, flask_round, beaker]
    pos = []
    for gy in range(0, PH, 330):
        for gx in range(0, PW, 360):
            pos.append((gx + rng.uniform(40, 300), gy + rng.uniform(40, 260)))
    for i, (x, y) in enumerate(pos):
        ctx.save(); ctx.translate(x, y); ctx.rotate(rng.uniform(-0.35, 0.35))
        shapes[i % 4](ctx, rng.uniform(0.7, 1.25), (DARK[0], DARK[1], DARK[2], 0.075), 7)
        ctx.restore()
    for i in range(60):  # tiny bubbles / dots
        x, y = rng.uniform(0, PW), rng.uniform(0, PH)
        ctx.arc(x, y, rng.uniform(4, 10), 0, 2 * math.pi); ctx.set_source_rgba(GREEN[0], GREEN[1], GREEN[2], 0.07); ctx.fill()
    _CACHE["bg"] = surf
    return surf

def logo_surface():
    if "logo" in _CACHE: return _CACHE["logo"]
    im = np.asarray(Image.open(A("logo.png")).convert("RGB")).astype(np.float32)
    bgc = np.array([243, 248, 239], np.float32)
    d = np.sqrt(((im - bgc) ** 2).sum(-1))
    a = np.clip((d - 6) / 26, 0, 1)
    # un-premix from bg so edges stay clean
    rgb = np.where(a[..., None] > 0.01, (im - bgc * (1 - a[..., None])) / np.maximum(a[..., None], 0.01), 0)
    rgb = np.clip(rgb, 0, 255)
    pm = rgb * a[..., None]
    h, w = a.shape
    buf = np.zeros((h, w, 4), np.uint8)
    buf[..., 0] = pm[..., 2]; buf[..., 1] = pm[..., 1]; buf[..., 2] = pm[..., 0]; buf[..., 3] = a * 255
    surf = cairo.ImageSurface.create_for_data(memoryview(np.ascontiguousarray(buf)), cairo.FORMAT_ARGB32, w, h)
    _CACHE["logo"] = (surf, buf)
    return _CACHE["logo"]

VIGNETTE = None
def vignette():
    global VIGNETTE
    if VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        VIGNETTE = (1 - 0.32 * np.clip(r, 0, 1.6) ** 2.4).clip(0.45, 1)[..., None]
    return VIGNETTE

# ---------------------------------------------------------------- timeline
SCENES = [0.0, 10.95, 14.95, 21.95, 28.85, 36.6, 42.75, 48.95, DUR]
TR = 0.32  # half-length of zoom/blur transitions

def scene_of(t):
    for i in range(len(SCENES) - 1):
        if t < SCENES[i + 1]: return i
    return len(SCENES) - 2

# truth meter: 0 = MITO, 1 = VERDAD
METER_KEYS = [(0, .5), (7.4, .5), (7.9, .86), (9.4, .62), (11.9, .6), (16.0, .62), (19.4, .74), (21.9, .7),
              (22.6, .42), (23.8, .28), (25.6, .18), (28.4, .12), (31.4, .2), (33.3, .36), (36.7, .34),
              (42.8, .3), (44.7, .05), (DUR, .05)]

def meter_series():
    if "meter" in _CACHE: return _CACHE["meter"]
    ts = np.arange(NFR + 2) / FPS
    target = np.interp(ts, [k[0] for k in METER_KEYS], [k[1] for k in METER_KEYS])
    # spring (slightly underdamped) – deterministic in every process
    x, v, out = .5, 0.0, []
    sub = 8; dt = 1 / FPS / sub; w0 = 9.0; z = 0.55
    for tg in target:
        for _ in range(sub):
            a = w0 * w0 * (tg - x) - 2 * z * w0 * v
            v += a * dt; x += v * dt
        out.append(x)
    _CACHE["meter"] = np.array(out)
    return _CACHE["meter"]

# ---------------------------------------------------------------- subtitles
GREEN_WORDS = {"VAPORUB", "PIES", "MEDIAS", "MAÑANA", "TOS", "MAGIA", "CIENCIA", "MENTOL", "ALCANFOR", "EUCALIPTO",
               "HUELES", "CEREBRO", "FRESCO", "RESPIRARAS", "MEJOR", "ESTUDIO", "NIÑOS", "PECHO", "CUELLO", "DORMIR",
               "VEREDICTO", "MÉDICO", "REMEDIO", "CREENCIA", "SEMANAS", "TRES", "DESAPARECIÓ", "ENGAÑA", "SÍGUEME"}
RED_WORDS = {"ATENCIÓN", "NUNCA", "MENORES", "DOS", "AÑOS", "NARIZ", "BEBÉ", "MITO", "NINGÚN"}

FUNC = {'en', 'el', 'la', 'los', 'de', 'que', 'y', 'a', 'un', 'al', 'tu', 'si', 'es', 'ni', 'lo', 'les', 'del', 'sin'}

def load_chunks():
    if "chunks" in _CACHE: return _CACHE["chunks"]
    words = json.load(open(A("words.json")))
    fix = {"alcánfor,": "alcanfor,", "vaporub": "Vaporub"}
    words = [[fix.get(w, w).replace("lcánfor", "lcanfor"), a, b] for w, a, b in words]
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        punct = w[0][-1] in ".,!?"
        gap = nxt is not None and nxt[1] - w[2] > 0.45
        if nxt is None or len(cur) >= 4 or (punct and len(cur) >= 2) or gap or (punct and w[0][-1] in ".!?"):
            carry = []
            if nxt is not None and not punct and not gap and len(cur) >= 3 and cur[-1][0].lower() in FUNC:
                carry = [cur.pop()]
            chunks.append(cur); cur = carry
    out = []
    for i, c in enumerate(chunks):
        st = c[0][1] - 0.06
        en = min(chunks[i + 1][0][1] - 0.06 if i + 1 < len(chunks) else DUR, c[-1][2] + 0.7)
        out.append((st, en, c))
    _CACHE["chunks"] = out
    return out

def word_color(w, t):
    key = w.upper().strip(".,!?¡¿")
    if key in RED_WORDS: return RED
    if key in GREEN_WORDS: return GREEN
    return INK

def draw_subtitles(ctx, t):
    for st, en, c in load_chunks():
        if not (st <= t < en): continue
        k_in = back(lin(t, st, st + 0.22), 2.2); k_out = 1 - ease(lin(t, en - 0.12, en))
        size = 84
        words = [w[0].upper() for w in c]
        space = size * 0.44
        widths = [tw(ctx, w, F_BLACK, size) for w in words]
        lines, line, lw_ = [], [], 0
        for i, wd in enumerate(widths):
            add = wd + (space if line else 0)
            if line and lw_ + add > 940:
                lines.append(line); line, lw_ = [], 0; add = wd
            line.append(i); lw_ += add
        lines.append(line)
        lh = size * 1.12
        y0 = 300 - (len(lines) - 1) * lh / 2
        ctx.save(); ctx.translate(540, 300); s = 0.82 + 0.18 * k_in; ctx.scale(s, s); ctx.translate(-540, -300)
        a = clamp(lin(t, st, st + 0.1)) * k_out
        for li, ln in enumerate(lines):
            total = sum(widths[i] for i in ln) + space * (len(ln) - 1)
            x = 540 - total / 2; y = y0 + li * lh
            for i in ln:
                wst, wen = c[i][1], c[i][2]
                active = wst - 0.05 <= t < wen + 0.05
                pop = 1 + 0.10 * math.sin(math.pi * clamp(lin(t, wst - 0.05, wst + 0.2)))
                col = word_color(words[i], t)
                ctx.save(); cx = x + widths[i] / 2
                ctx.translate(cx, y); ctx.scale(pop, pop); ctx.translate(-cx, -y)
                # shadow + white outline + fill
                text(ctx, words[i], x + 4, y + 7, size, (0, 0, 0, .18), F_BLACK, "l", (0, 0, 0, .18), 22, a)
                text(ctx, words[i], x, y, size, col, F_BLACK, "l", WHITE, 20, a)
                if active and col == INK:
                    pass
                ctx.restore()
                x += widths[i] + space
        ctx.restore()

# ---------------------------------------------------------------- HUD: progress bar + truth meter
def draw_progress(ctx, t):
    p = clamp(t / DUR)
    rr(ctx, 40, 44, W - 80, 18, 9); ctx.set_source_rgba(DARK[0], DARK[1], DARK[2], .14); ctx.fill()
    if p > 0:
        g = cairo.LinearGradient(40, 0, 40 + (W - 80) * p, 0)
        g.add_color_stop_rgba(0, *TURQ[:3], 1); g.add_color_stop_rgba(1, *GREEN[:3], 1)
        rr(ctx, 40, 44, max(18, (W - 80) * p), 18, 9); ctx.set_source(g); ctx.fill()
        glow(ctx, 40 + (W - 80) * p, 53, 30, GREEN, .5)
        ctx.arc(40 + (W - 80) * p, 53, 12, 0, 2 * math.pi); rgba(ctx, WHITE); ctx.fill_preserve(); rgba(ctx, GREEN); ctx.set_line_width(5); ctx.stroke()

def draw_meter(ctx, t, fi):
    v = float(meter_series()[min(fi, NFR)])
    k = eout(lin(t, 0.6, 1.3))
    if k <= 0: return
    x0, y0, w, h = 36, 1560 + (1 - k) * 400, 420, 320
    card(ctx, x0, y0, w, h, 34, (1, 1, 1, .96), None, shadow=.2)
    text(ctx, "MEDIDOR DE VERDAD", x0 + w / 2, y0 + 44, 27, DARK, F_XB, spacing=1.5)
    cx, cy, R = x0 + w / 2, y0 + 250, 150
    # arc gradient segments MITO(red) -> VERDAD(green)
    n = 40
    for i in range(n):
        a0 = math.pi + math.pi * i / n; a1 = math.pi + math.pi * (i + 1.08) / n
        q = i / (n - 1)
        col = mix(RED, TURQ, q * 2) if q < .5 else mix(TURQ, GREEN, (q - .5) * 2)
        ctx.arc(cx, cy, R, a0, a1); rgba(ctx, col); ctx.set_line_width(30); ctx.stroke()
    for i in range(11):
        a = math.pi + math.pi * i / 10
        ctx.move_to(cx + (R - 30) * math.cos(a), cy + (R - 30) * math.sin(a))
        ctx.line_to(cx + (R - 42 - (6 if i % 5 == 0 else 0)) * math.cos(a), cy + (R - 42 - (6 if i % 5 == 0 else 0)) * math.sin(a))
    rgba(ctx, DARK, .5); ctx.set_line_width(4); ctx.stroke()
    text(ctx, "MITO", x0 + 62, y0 + 290, 30, RED, F_BLACK)
    text(ctx, "VERDAD", x0 + w - 82, y0 + 290, 30, GREEN, F_BLACK)
    vv = clamp(v, -0.03, 1.03)
    ang = math.pi + math.pi * vv + 0.02 * math.sin(t * 9)
    nx, ny = cx + (R - 18) * math.cos(ang), cy + (R - 18) * math.sin(ang)
    ctx.move_to(cx + 14 * math.cos(ang + math.pi / 2), cy + 14 * math.sin(ang + math.pi / 2)); ctx.line_to(nx, ny)
    ctx.line_to(cx + 14 * math.cos(ang - math.pi / 2), cy + 14 * math.sin(ang - math.pi / 2)); ctx.close_path()
    rgba(ctx, DARK); ctx.fill()
    ctx.arc(cx, cy, 22, 0, 2 * math.pi); rgba(ctx, DARK); ctx.fill()
    ctx.arc(cx, cy, 9, 0, 2 * math.pi); rgba(ctx, TURQ); ctx.fill()
    if t > 44.7:  # final lock pulse
        p = (t - 44.7) % 1.2 / 1.2
        rr(ctx, x0 - 6 * p, y0 - 6 * p, w + 12 * p, h + 12 * p, 34 + 6 * p); rgba(ctx, RED, .5 * (1 - p)); ctx.set_line_width(6); ctx.stroke()

# ---------------------------------------------------------------- camera / parallax
def cam_apply(ctx, cam, depth):
    z, px, py = cam
    s = 1 + (z - 1) * depth
    ctx.translate(W / 2, H / 2); ctx.scale(s, s); ctx.translate(-W / 2 + px * depth, -H / 2 + py * depth)

def draw_bg_lab(ctx, cam, t, tint=None):
    rgba(ctx, BG); ctx.paint()
    ctx.save(); cam_apply(ctx, cam, 0.3)
    ctx.translate(math.sin(t * 0.15) * 20, -(t * 6) % 330)
    ctx.set_source_surface(bg_lab_surface(), -210, -290); ctx.paint()
    ctx.restore()

def bokeh(ctx, cam, t, seed, n=9, color=WHITE, a=0.35):
    rng = np.random.default_rng(seed)
    ctx.save(); cam_apply(ctx, cam, 1.6)
    for i in range(n):
        x = rng.uniform(-100, W + 100); y = rng.uniform(300, H - 100); r = rng.uniform(25, 80)
        sp = rng.uniform(8, 25); ph = rng.uniform(0, 6)
        yy = (y - t * sp) % (H + 200) - 100
        glow(ctx, x + 30 * math.sin(t * .4 + ph), yy, r, color, a * (0.6 + 0.4 * math.sin(t + ph)))
    ctx.restore()

def scene_cam(i, t, extra=1.0):
    st, en = SCENES[i], SCENES[i + 1]
    p = lin(t, st, en)
    z = (1.0 + 0.085 * einout(p)) * extra
    px = 26 * math.sin(p * math.pi * 1.2 + i) ; py = -20 * einout(p) + 10 * math.sin(t * .5)
    return (z, px, py)

# ---------------------------------------------------------------- scenes
def night_k(t): return 1 - ease(lin(t, 4.1, 5.9))

def scene1(ctx, t, cam):
    n = night_k(t)
    # room wall
    rgba(ctx, mix(BG, hexc("#e6eef2"), n)); ctx.paint()
    ctx.save(); cam_apply(ctx, cam, 0.3)
    ctx.translate(0, -(t * 4) % 330); ctx.set_source_surface(bg_lab_surface(), -210, -290); ctx.paint_with_alpha(.6)
    ctx.restore()
    # window (depth .45)
    ctx.save(); cam_apply(ctx, cam, 0.45)
    wx, wy, ww, wh = 560, 420, 420, 520
    soft_shadow(ctx, wx, wy, ww, wh, 26, .18)
    rr(ctx, wx, wy, ww, wh, 26)
    sky = cairo.LinearGradient(0, wy, 0, wy + wh)
    top = mix(hexc("#ffd8a0"), hexc("#13204a"), n); bot = mix(hexc("#cfeef0"), hexc("#34508a"), n)
    sky.add_color_stop_rgba(0, *top[:3], 1); sky.add_color_stop_rgba(1, *bot[:3], 1)
    ctx.set_source(sky); ctx.fill_preserve(); ctx.save(); ctx.clip()
    rng = np.random.default_rng(3)
    for _ in range(26):
        x, y = rng.uniform(wx, wx + ww), rng.uniform(wy, wy + wh * .7)
        tw_ = .5 + .5 * math.sin(t * 3 + x)
        ctx.arc(x, y, rng.uniform(2, 4.5), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, .9, n * tw_); ctx.fill()
    # moon sets / sun rises
    mt = lin(t, 3.8, 6.0)
    push(ctx, wx + 290 - 120 * mt, wy + 150 + 420 * ease(mt)); moon(ctx, 62); ctx.restore()
    st_ = ease(lin(t, 4.6, 7.5))
    sy = wy + wh + 80 - 380 * st_
    glow(ctx, wx + 140, sy, 260, hexc("#ffd27a"), .9 * st_)
    ctx.arc(wx + 140, sy, 70, 0, 2 * math.pi); ctx.set_source_rgba(1, .86, .45, st_); ctx.fill()
    # distant hills
    ctx.move_to(wx, wy + wh); ctx.curve_to(wx + 120, wy + wh - 130, wx + 260, wy + wh - 40, wx + ww, wy + wh - 120)
    ctx.line_to(wx + ww, wy + wh); ctx.close_path(); rgba(ctx, mix(hexc("#8cc79a"), hexc("#1e3358"), n)); ctx.fill()
    ctx.restore()
    rr(ctx, wx, wy, ww, wh, 26); rgba(ctx, DARK); ctx.set_line_width(16); ctx.stroke()
    ctx.move_to(wx + ww / 2, wy); ctx.line_to(wx + ww / 2, wy + wh); ctx.move_to(wx, wy + wh / 2); ctx.line_to(wx + ww, wy + wh / 2)
    ctx.set_line_width(12); ctx.stroke()
    # curtain
    ctx.move_to(wx - 40, wy - 40); ctx.curve_to(wx + 40, wy + 200, wx - 20, wy + 400, wx + 30, wy + wh + 60)
    ctx.line_to(wx - 60, wy + wh + 60); ctx.line_to(wx - 60, wy - 40); ctx.close_path(); rgba(ctx, TURQ, .85); ctx.fill()
    ctx.restore()
    # light beam from window
    ctx.save(); cam_apply(ctx, cam, 0.7)
    beam = cairo.LinearGradient(700, 700, 400, 1400)
    bc = mix(hexc("#ffe3a8"), hexc("#a9c4ff"), n)
    beam.add_color_stop_rgba(0, *bc[:3], .32); beam.add_color_stop_rgba(1, *bc[:3], 0)
    ctx.move_to(560, 520); ctx.line_to(980, 520); ctx.line_to(820, 1500); ctx.line_to(80, 1500); ctx.close_path()
    ctx.set_source(beam); ctx.fill()
    ctx.restore()
    # bed + feet (depth 1.0)
    ctx.save(); cam_apply(ctx, cam, 1.0)
    rr(ctx, -80, 1180, 1000, 130, 40); rgba(ctx, WHITE); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(8); ctx.stroke()
    rr(ctx, -80, 1300, 1000, 300, 30); rgba(ctx, hexc("#2f6b52")); ctx.fill()
    for xx in range(-40, 900, 120):
        ctx.move_to(xx, 1320); ctx.line_to(xx, 1590)
    rgba(ctx, WHITE, .08); ctx.set_line_width(30); ctx.stroke()
    push(ctx, 520, 1150, 1.0); feet_pair(ctx, t, 1.0); ctx.restore()
    # blanket
    ctx.move_to(-100, 1010); ctx.curve_to(80, 960, 220, 990, 300, 1060)
    ctx.curve_to(330, 1110, 300, 1180, 290, 1215); ctx.line_to(-100, 1215); ctx.close_path()
    rgba(ctx, GREEN); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(8); ctx.stroke()
    for xx in (40, 150): ctx.move_to(xx, 1000); ctx.curve_to(xx + 20, 1080, xx - 10, 1140, xx + 10, 1210)
    rgba(ctx, DARK, .35); ctx.set_line_width(6); ctx.stroke()
    # nightstand + jar
    rr(ctx, 70, 860, 0, 0, 0)
    ctx.restore()
    ctx.save(); cam_apply(ctx, cam, 1.15)
    rr(ctx, 40, 860, 340, 40, 14); rgba(ctx, hexc("#c9a27a")); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(7); ctx.stroke()
    push(ctx, 210, 760, 0.82 + 0.03 * math.sin(t * 1.3)); jar(ctx, 1.0, ease(lin(t, 2.0, 2.8)) * 0.0); ctx.restore()
    # vapor lines from jar during night
    for i in range(3):
        p = (t * .35 + i / 3) % 1
        x = 160 + i * 50; y = 640 - p * 220
        ctx.move_to(x, y + 60); ctx.curve_to(x - 20, y + 30, x + 20, y + 10, x, y - 20)
        rgba(ctx, TURQ, .7 * math.sin(math.pi * p)); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.restore()
    # morning "¡Magia!" sparkles around feet
    mk = lin(t, 7.4, 8.0) * (1 - lin(t, 10.0, 10.9))
    if mk > 0:
        ctx.save(); cam_apply(ctx, cam, 1.0)
        for i in range(7):
            a = i / 7 * 2 * math.pi + t * .8; r = 210 + 25 * math.sin(t * 3 + i)
            sparkle(ctx, 560 + r * math.cos(a), 1050 + r * 0.8 * math.sin(a), 22 * eout(mk), GREEN if i % 2 else TURQ)
        ctx.restore()
    # zzz at night
    if n > 0:
        for i in range(3):
            p = (t * .4 + i / 3) % 1
            text(ctx, "z", 740 + p * 90 + i * 8, 900 - p * 160, 40 + i * 12, DARK, F_BLACK, alpha=n * math.sin(math.pi * p))

def sparkle(ctx, x, y, r, c):
    ctx.save(); ctx.translate(x, y)
    ctx.move_to(0, -r); ctx.curve_to(0, 0, 0, 0, r, 0); ctx.curve_to(0, 0, 0, 0, 0, r)
    ctx.curve_to(0, 0, 0, 0, -r, 0); ctx.curve_to(0, 0, 0, 0, 0, -r); rgba(ctx, c); ctx.fill()
    ctx.restore()

def title_overlay(ctx, t):
    """Opening big title with flare; then it settles into a banner."""
    if t > 10.6: return
    k_in = eout(lin(t, 0.05, 0.7))
    settle = einout(lin(t, 2.6, 3.4))
    out = 1 - ease(lin(t, 10.2, 10.6))
    cy = 1000 + (1420 - 1000) * settle
    s = (1.25 - 0.25 * k_in) * (1 - 0.38 * settle)
    # scrim during big title
    sc = (1 - settle) * k_in
    if sc > 0:
        ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0.04, 0.08, 0.16, .38 * sc); ctx.fill()
    ctx.save(); ctx.translate(540, cy); ctx.scale(s, s)
    a = k_in * out
    bw, bh = 940, 420
    card(ctx, -bw / 2, -bh / 2, bw, bh, 48, (1, 1, 1, .97 * a), None, shadow=.25 * a)
    rr(ctx, -bw / 2, -bh / 2, bw, bh, 48); rgba(ctx, GREEN, a); ctx.set_line_width(8); ctx.stroke()
    text(ctx, "¿VAPORUB EN", 0, -118, 92, DARK, F_BLACK, alpha=a)
    text(ctx, "LOS PIES", 0, -18, 92, GREEN, F_BLACK, alpha=a)
    # QUITA LA TOS — QUITA highlighted
    wq = tw(ctx, "QUITA", F_BLACK, 104); wr = tw(ctx, " LA TOS?", F_BLACK, 104)
    x = -(wq + wr) / 2
    rr(ctx, x - 14, 40, wq + 28, 118, 22); rgba(ctx, GREEN, a); ctx.fill()
    text(ctx, "QUITA", x, 98, 104, WHITE, F_BLACK, "l", alpha=a)
    text(ctx, " LA TOS?", x + wq, 98, 104, DARK, F_BLACK, "l", alpha=a)
    # glint sweep across card
    gp = lin(t, 0.35, 1.25)
    if 0 < gp < 1:
        ctx.save(); rr(ctx, -bw / 2, -bh / 2, bw, bh, 48); ctx.clip()
        gx = -bw / 2 - 200 + (bw + 400) * eout(gp)
        g = cairo.LinearGradient(gx - 120, 0, gx + 120, 0)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(.5, 1, 1, 1, .75); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.save(); ctx.rotate(0.3); ctx.rectangle(gx - 140, -600, 280, 1200); ctx.set_source(g); ctx.fill(); ctx.restore()
        ctx.restore()
    ctx.restore()
    # flash + lens flare
    fl = 1 - lin(t, 0.0, 0.55)
    if fl > 0:
        ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(1, 1, 1, .85 * fl ** 1.5); ctx.fill()
    fp = lin(t, 0.1, 1.6)
    if 0 < fp < 1:
        fa = math.sin(math.pi * fp)
        fx = 120 + 840 * eout(fp); fy = 780 + 60 * fp
        glow(ctx, fx, fy, 260, (1, .97, .85, 1), .7 * fa)
        glow(ctx, fx, fy, 70, (1, 1, 1, 1), .95 * fa)
        g = cairo.LinearGradient(0, fy, W, fy)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(fx / W, 1, .98, .9, .8 * fa); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.rectangle(0, fy - 5, W, 10); ctx.set_source(g); ctx.fill()
        for k, (rr_, c) in enumerate(((30, TURQ), (55, GREEN), (20, WHITE))):
            dx = (540 - fx) * (0.6 + k * 0.5); dy = (960 - fy) * (0.6 + k * 0.5)
            glow(ctx, fx + dx, fy + dy, rr_ * 2, c, .35 * fa)

def chip(ctx, label, icon, x, y, k, t, ph):
    if k <= 0: return
    bob = 14 * math.sin(t * 1.7 + ph)
    rot = 0.05 * math.sin(t * 1.1 + ph)
    push(ctx, x, y + bob, k, rot)
    w, h = 640, 190
    card(ctx, -w / 2, -h / 2, w, h, 95, WHITE, GREEN, 7, .22)
    ctx.arc(-w / 2 + 95, 0, 72, 0, 2 * math.pi); rgba(ctx, hexc("#e6f5ec")); ctx.fill()
    push(ctx, -w / 2 + 95, 0); icon(ctx, t); ctx.restore()
    text(ctx, label, -w / 2 + 200, 0, 64, DARK, F_BLACK, "l")
    ctx.restore()

def scene2(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    ctx.save(); cam_apply(ctx, cam, 0.6)
    glow(ctx, 540, 1300, 420, TURQ, .35)
    push(ctx, 540, 1330, 1.15); jar(ctx, 1.0, eout(lin(t, 11.0, 11.6))); ctx.restore()
    # vapor rising from open jar
    for i in range(5):
        p = (t * .45 + i / 5) % 1
        x = 440 + i * 50; y = 1180 - p * 420
        ctx.move_to(x, y + 80); ctx.curve_to(x - 30, y + 40, x + 30, y + 10, x, y - 30)
        rgba(ctx, TURQ, .8 * math.sin(math.pi * p)); ctx.set_line_width(10); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.restore()
    ctx.save(); cam_apply(ctx, cam, 1.0)
    chip(ctx, "MENTOL", lambda c, tt: leaf(c, .9, GREEN, 0.3), 470, 560, appear(t, 11.9), t, 0)
    chip(ctx, "ALCANFOR", lambda c, tt: crystal(c, .85), 610, 790, appear(t, 12.9), t, 1.7)
    chip(ctx, "EUCALIPTO", lambda c, tt: eucalyptus(c, .8), 480, 1020, appear(t, 13.8), t, 3.1)
    ctx.restore()
    bokeh(ctx, cam, t, 21, color=TURQ, a=.18)

def scene3(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    ctx.save(); cam_apply(ctx, cam, 1.0)
    hx, hy = 640, 900
    push(ctx, hx, hy, 1.25)
    soft_shadow(ctx, -200, -250, 420, 520, 200, .12, 30, 20)
    head_path(ctx); rgba(ctx, hexc("#e2f3ec")); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(9); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    # nasal passage
    ctx.move_to(-200, 30); ctx.curve_to(-150, 20, -120, -20, -90, -60); ctx.curve_to(-70, -80, -40, -90, -10, -95)
    ctx.set_dash([2, 18]); ctx.set_line_cap(cairo.LINE_CAP_ROUND); rgba(ctx, TURQ); ctx.set_line_width(10); ctx.stroke(); ctx.set_dash([])
    gk = ease(lin(t, 16.4, 17.6))
    brain(ctx, gk * (0.75 + 0.25 * math.sin(t * 5)), t)
    # signal pulses along the passage once smell arrives
    if t > 15.8:
        for i in range(3):
            p = ((t - 15.8) * .9 + i / 3) % 1
            pts = [(-200, 30), (-150, 20), (-120, -20), (-90, -60), (-40, -90), (-10, -95)]
            idx = p * (len(pts) - 1); j = int(idx); f = idx - j
            j2 = min(j + 1, len(pts) - 1)
            x = pts[j][0] + (pts[j2][0] - pts[j][0]) * f; y = pts[j][1] + (pts[j2][1] - pts[j][1]) * f
            glow(ctx, x, y, 34, TURQ, .9); ctx.arc(x, y, 9, 0, 2 * math.pi); rgba(ctx, WHITE); ctx.fill()
    # eye
    ctx.arc(-120, -70, 12, 0, 2 * math.pi); rgba(ctx, DARK); ctx.fill()
    ctx.restore()
    # odor waves from jar to the nose
    jx, jy = 200, 1160
    push(ctx, jx, jy, 0.75); jar(ctx, 1.0, 1.0); ctx.restore()
    nx, ny = hx - 236 * 1.25, hy + 12 * 1.25
    ang = math.atan2(ny - (jy - 100), nx - jx)
    for i in range(6):
        p = (t * .55 + i / 6) % 1
        cx_ = jx + (nx - jx) * p; cy_ = (jy - 100) + (ny - (jy - 100)) * p
        r = 40 + 50 * p
        ctx.arc(cx_, cy_, r, ang - 0.9, ang + 0.9)
        rgba(ctx, TURQ, math.sin(math.pi * p) * lin(t, 15.0, 15.5)); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.restore()
    # label
    k = appear(t, 18.4)
    if k > 0:
        ctx.save(); cam_apply(ctx, cam, 1.25)
        push(ctx, 540, 1395, k)
        card(ctx, -430, -95, 860, 190, 95, WHITE, TURQ, 8, .22)
        # snowflake icon
        push(ctx, -330, 0)
        ctx.arc(0, 0, 66, 0, 2 * math.pi); rgba(ctx, TURQ, .35); ctx.fill()
        for a in range(6):
            ctx.save(); ctx.rotate(a * math.pi / 3 + t * .4)
            ctx.move_to(0, 0); ctx.line_to(0, -46); ctx.move_to(0, -30); ctx.line_to(-12, -42); ctx.move_to(0, -30); ctx.line_to(12, -42)
            ctx.restore()
        rgba(ctx, DARK); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.restore()
        text(ctx, "Sensación de", -230, -32, 50, DARK, F_XB, "l")
        text(ctx, "aire fresco", -230, 34, 62, GREEN, F_BLACK, "l")
        ctx.restore(); ctx.restore()
    # floating "engaña" tag near brain
    k2 = appear(t, 16.5) * (1 - ease(lin(t, 18.2, 18.6)))
    if k2 > 0:
        ctx.save(); cam_apply(ctx, cam, 1.2)
        push(ctx, 700, 560, k2, -0.06)
        card(ctx, -200, -55, 400, 110, 55, GREEN, None, shadow=.2)
        text(ctx, "¡ENGAÑO!", 0, 0, 52, WHITE, F_BLACK)
        ctx.restore(); ctx.restore()
    bokeh(ctx, cam, t, 31, color=TURQ, a=.16)

def scene4(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    ctx.save(); cam_apply(ctx, cam, 1.0)
    # bed edge
    rr(ctx, -80, 1110, 1240, 120, 40); rgba(ctx, WHITE); ctx.fill_preserve(); rgba(ctx, DARK); ctx.set_line_width(8); ctx.stroke()
    push(ctx, 600, 1060, 1.35); feet_pair(ctx, t, 1.0); ctx.restore()
    # weak waves that fade out before rising far
    for i in range(4):
        p = (t * .5 + i / 4) % 1
        y = 800 - p * 260
        ctx.arc(630, y, 50 + 40 * p, math.pi * 1.2, math.pi * 1.8)
        rgba(ctx, TURQ, .7 * (1 - p) ** 2); ctx.set_line_width(10); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.restore()
    # big question mark
    kq = appear(t, 22.3, .5)
    if kq > 0:
        ctx.save(); cam_apply(ctx, cam, 1.3)
        push(ctx, 860 + 8 * math.sin(t * 3), 640 + 18 * math.sin(t * 2.2), kq, 0.12 * math.sin(t * 1.5))
        ctx.arc(0, 0, 120, 0, 2 * math.pi); rgba(ctx, GREEN); ctx.fill()
        text(ctx, "?", 0, 6, 190, WHITE, F_BLACK)
        ctx.restore(); ctx.restore()
    # nose with "no smell" sign
    kn = appear(t, 23.5)
    if kn > 0:
        ctx.save(); cam_apply(ctx, cam, 1.2)
        push(ctx, 230, 620, kn)
        ctx.arc(0, 0, 105, 0, 2 * math.pi); rgba(ctx, WHITE); ctx.fill()
        ctx.move_to(-10, -60); ctx.curve_to(-20, -20, -50, 10, -48, 30); ctx.curve_to(-46, 50, -10, 52, 10, 40)
        rgba(ctx, DARK); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        no_sign(ctx, 100, ease(lin(t, 23.7, 24.1)))
        ctx.restore(); ctx.restore()
    # message card
    k = appear(t, 22.4)
    if k > 0:
        ctx.save(); cam_apply(ctx, cam, 1.2)
        push(ctx, 540, 1370, k)
        card(ctx, -440, -100, 880, 200, 40, WHITE, GREEN, 8, .22)
        text(ctx, "En los pies...", 0, -36, 64, DARK, F_BLACK)
        text(ctx, "no lo hueles", 0, 42, 70, GREEN, F_BLACK)
        ctx.restore(); ctx.restore()
    # "0 estudios" badge
    k3 = appear(t, 25.4)
    if k3 > 0:
        ctx.save(); cam_apply(ctx, cam, 1.3)
        push(ctx, 560, 560, k3, -0.06)
        card(ctx, -170, -95, 340, 190, 30, DARK, None, shadow=.25)
        text(ctx, "0", -95, 0, 120, TURQ, F_BLACK)
        text(ctx, "ESTUDIOS", 40, -22, 36, WHITE, F_BLACK)
        text(ctx, "que lo prueben", 40, 28, 27, WHITE, F_SEMI)
        ctx.restore(); ctx.restore()
    bokeh(ctx, cam, t, 41, a=.25)

def scene5(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    ctx.save(); cam_apply(ctx, cam, 0.8)
    # study sheet
    k = appear(t, 29.0, .55)
    push(ctx, 540, 900, k, -0.02)
    card(ctx, -420, -380, 840, 760, 40, WHITE, None, shadow=.22)
    rr(ctx, -420, -380, 840, 140, 40); rgba(ctx, GREEN); ctx.fill()
    ctx.rectangle(-420, -280, 840, 40); ctx.fill()
    # magnifier icon
    ctx.arc(-330, -310, 32, 0, 2 * math.pi); rgba(ctx, WHITE); ctx.set_line_width(10); ctx.stroke()
    ctx.move_to(-307, -287); ctx.line_to(-280, -260); ctx.stroke()
    text(ctx, "ESTUDIO CIENTÍFICO", -250, -310, 52, WHITE, F_BLACK, "l")
    # kid illustration
    push(ctx, 70, -40, 0.95); kid(ctx, 1.0, t, ease(lin(t, 32.5, 33.4))); ctx.restore()
    # bullet rows
    rows = [("Niños", 31.4, GREEN), ("En pecho y cuello", 32.5, DARK), ("Mejor sueño", 34.7, GREEN)]
    for i, (lab, t0, c) in enumerate(rows):
        kk = eout(lin(t, t0, t0 + .35))
        if kk <= 0: continue
        y = 150 + i * 72
        ctx.arc(-340, y, 22, 0, 2 * math.pi); rgba(ctx, c, kk); ctx.fill()
        ctx.move_to(-351, y); ctx.line_to(-343, y + 9); ctx.line_to(-328, y - 9); rgba(ctx, WHITE, kk); ctx.set_line_width(6); ctx.stroke()
        text(ctx, lab, -296 + 30 * (1 - kk), y, 50, c, F_BLACK, "l", alpha=kk)
    ctx.restore()
    ctx.restore()
    # moon + zzz for better sleep
    kz = appear(t, 34.8)
    if kz > 0:
        ctx.save(); cam_apply(ctx, cam, 1.3)
        push(ctx, 850, 420, kz)
        ctx.arc(0, 0, 80, 0, 2 * math.pi); rgba(ctx, hexc("#1f4d3a")); ctx.fill()
        ctx.arc(28, -18, 62, 0, 2 * math.pi); rgba(ctx, BG); ctx.fill()
        for i in range(3):
            p = (t * .5 + i / 3) % 1
            text(ctx, "Z", -110 - p * 60, -40 - p * 120, 40 + 16 * i, GREEN, F_BLACK, alpha=math.sin(math.pi * p))
        ctx.restore(); ctx.restore()
    # summary pill
    kp = appear(t, 33.0)
    if kp > 0:
        ctx.save(); cam_apply(ctx, cam, 1.2)
        push(ctx, 540, 1395, kp)
        card(ctx, -470, -70, 940, 140, 70, GREEN, None, shadow=.22)
        text(ctx, "Niños: pecho y cuello = mejor sueño", 0, 0, 40, WHITE, F_BLACK)
        ctx.restore(); ctx.restore()
    bokeh(ctx, cam, t, 51, color=TURQ, a=.16)

def scene6(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    # red pulsing ambience
    pulse = .5 + .5 * math.sin(t * 6)
    glow(ctx, 540, 900, 760, RED, .14 + .08 * pulse)
    ctx.save(); cam_apply(ctx, cam, 1.0)
    k = appear(t, 36.75, .5)
    shake = 10 * math.exp(-6 * max(0, t - 37.7)) * math.sin(t * 60) if t > 37.7 else 0
    push(ctx, 540 + shake, 900, k)
    card(ctx, -440, -430, 880, 860, 44, RED, None, shadow=.3)
    rr(ctx, -410, -400, 820, 800, 30); rgba(ctx, WHITE, .9); ctx.set_line_width(5); ctx.set_dash([18, 14]); ctx.stroke(); ctx.set_dash([])
    push(ctx, 0, -300, 1.1 + .06 * pulse); warn_triangle(ctx, 1.0, WHITE)
    ctx.restore()
    text(ctx, "¡ATENCIÓN!", 0, -175, 72, WHITE, F_BLACK)
    kn = eout(lin(t, 37.75, 38.1))
    text(ctx, "NUNCA", 0, -70, 118 * (0.6 + .4 * kn), WHITE, F_BLACK, alpha=kn)
    k2 = eout(lin(t, 38.6, 39.0))
    text(ctx, "en menores de 2 años", 0, 30, 54, WHITE, F_XB, alpha=k2)
    k3 = eout(lin(t, 40.4, 40.8))
    text(ctx, "ni cerca de la nariz", 0, 110, 54, WHITE, F_XB, alpha=k3)
    text(ctx, "de un bebé", 0, 178, 54, WHITE, F_XB, alpha=k3)
    # baby with no-sign
    kb = appear(t, 39.2)
    if kb > 0:
        push(ctx, 0, 330, kb * .62)
        ctx.arc(0, 0, 150, 0, 2 * math.pi); rgba(ctx, WHITE); ctx.fill()
        baby(ctx, 1.0, t)
        no_sign(ctx, 150, ease(lin(t, 41.3, 41.8)))
        ctx.restore()
    ctx.restore()
    ctx.restore()

def scene7(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    ctx.save(); cam_apply(ctx, cam, 0.9)
    # VEREDICTO header
    kh = appear(t, 42.85)
    if kh > 0:
        push(ctx, 540, 520, kh)
        card(ctx, -300, -62, 600, 124, 62, DARK, None, shadow=.2)
        text(ctx, "VEREDICTO", 0, 0, 62, WHITE, F_BLACK, spacing=4)
        ctx.restore()
    # feet thumbnail + stamp
    push(ctx, 540, 820, 0.8)
    card(ctx, -380, -200, 760, 400, 40, WHITE, None, shadow=.2)
    ctx.save(); rr(ctx, -380, -200, 760, 400, 40); ctx.clip()
    push(ctx, 40, 120, 0.9); feet_pair(ctx, t, 1.0); ctx.restore()
    ctx.restore()
    ctx.restore()
    ks = lin(t, 44.62, 44.88)
    if ks > 0:
        s = 2.6 - 1.6 * eout(ks)
        push(ctx, 540, 830, s, -0.18)
        a = clamp(ks * 2)
        rr(ctx, -330, -120, 660, 240, 26); rgba(ctx, WHITE, .85 * a); ctx.fill()
        rr(ctx, -330, -120, 660, 240, 26); rgba(ctx, RED, a); ctx.set_line_width(14); ctx.stroke()
        rr(ctx, -306, -96, 612, 192, 16); ctx.set_line_width(5); ctx.stroke()
        text(ctx, "EN LOS PIES:", 0, -48, 52, RED, F_BLACK, alpha=a, spacing=2)
        text(ctx, "MITO", 0, 40, 120, RED, F_BLACK, alpha=a, spacing=10)
        ctx.restore()
        # impact ring
        if 44.88 < t < 45.5:
            p = lin(t, 44.88, 45.5)
            ctx.arc(540, 830, 300 + 300 * p, 0, 2 * math.pi); rgba(ctx, RED, .5 * (1 - p)); ctx.set_line_width(10); ctx.stroke()
    ctx.restore()
    # clipboard
    kc = appear(t, 45.7, .5)
    if kc > 0:
        ctx.save(); cam_apply(ctx, cam, 1.15)
        push(ctx, 650, 1300, kc, 0.03)
        card(ctx, -300, -250, 600, 500, 34, hexc("#c9a27a"), DARK, 7, .25)
        rr(ctx, -260, -200, 520, 420, 18); rgba(ctx, WHITE); ctx.fill()
        rr(ctx, -90, -280, 180, 70, 18); rgba(ctx, DARK); ctx.fill()
        ctx.arc(0, -262, 14, 0, 2 * math.pi); rgba(ctx, hexc("#c9a27a")); ctx.fill()
        text(ctx, "¿Tos más de", 0, -125, 52, DARK, F_BLACK)
        text(ctx, "3 semanas?", 0, -55, 64, GREEN, F_BLACK)
        # calendar ticks
        for i in range(3):
            kk = eout(lin(t, 46.9 + i * .18, 47.2 + i * .18))
            x = -120 + i * 120
            rr(ctx, x - 44, -10, 88, 70, 12); rgba(ctx, DARK, .12); ctx.fill()
            if kk > 0:
                ctx.move_to(x - 22, 25); ctx.line_to(x - 5, 42); ctx.line_to(x + 26, 5)
                rgba(ctx, GREEN, kk); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        kb = appear(t, 47.9, .4)
        if kb > 0:
            pulse = 1 + .04 * math.sin((t - 47.9) * 7) * (t > 48.3)
            push(ctx, 0, 150, kb * pulse)
            glow(ctx, 0, 0, 280, GREEN, .35)
            card(ctx, -270, -52, 540, 104, 52, GREEN, None, shadow=.25)
            # cross icon
            rr(ctx, -232, -12, 50, 24, 6); rgba(ctx, WHITE); ctx.fill(); rr(ctx, -219, -25, 24, 50, 6); ctx.fill()
            text(ctx, "VE AL MÉDICO", 30, 0, 46, WHITE, F_BLACK)
            ctx.restore()
        ctx.restore(); ctx.restore()
    bokeh(ctx, cam, t, 61, a=.22)

def scene8(ctx, t, cam):
    draw_bg_lab(ctx, cam, t)
    glow(ctx, 540, 860, 700, (1, 1, 1, 1), .8)
    ctx.save(); cam_apply(ctx, cam, 1.0)
    k = appear(t, 49.05, .7)
    surf, _ = logo_surface()
    push(ctx, 540, 830, 0.86 * k)
    ctx.set_source_surface(surf, -540, -540); ctx.paint()
    ctx.restore()
    kt = eout(lin(t, 49.2, 49.7))
    push(ctx, 540, 1290, .8 + .2 * kt)
    card(ctx, -300, -58, 600, 116, 58, GREEN, None, shadow=.22 * kt) if kt > 0 else None
    if kt > 0: text(ctx, "¡SÍGUEME!", 0, 0, 60, WHITE, F_BLACK, alpha=kt)
    ctx.restore()
    k2 = eout(lin(t, 51.3, 51.8))
    if k2 > 0:
        text(ctx, "Un remedio sin ciencia", 540, 1430, 50, DARK, F_XB, alpha=k2)
        w = text(ctx, "es solo una creencia", 540, 1500, 50, GREEN, F_BLACK, alpha=eout(lin(t, 52.7, 53.2)))
    ctx.restore()
    # light flare on logo arrival
    fp = lin(t, 49.0, 50.2)
    if 0 < fp < 1:
        fa = math.sin(math.pi * fp)
        fx = 200 + 700 * eout(fp)
        glow(ctx, fx, 700, 240, (1, .97, .85, 1), .6 * fa)
        glow(ctx, fx, 700, 60, (1, 1, 1, 1), .9 * fa)
        g = cairo.LinearGradient(0, 700, W, 700)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(fx / W, 1, .98, .9, .7 * fa); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.rectangle(0, 696, W, 8); ctx.set_source(g); ctx.fill()
    bokeh(ctx, cam, t, 71, color=TURQ, a=.2)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]

# ---------------------------------------------------------------- frame composition
def surf_to_rgb(surf):
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(H, surf.get_stride() // 4, 4)[:, :W]
    return buf[..., 2::-1].astype(np.float32)

def render_scene(i, t, extra_zoom=1.0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    cam = scene_cam(i, t, extra_zoom)
    SCENE_FN[i](ctx, t, cam)
    surf.flush()
    return surf_to_rgb(surf)

def blur(img, r):
    if r < 0.6: return img
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)

def scene_layer(t):
    i = scene_of(t)
    # boundaries around t
    b_next = SCENES[i + 1] if i + 1 < len(SCENES) - 1 else None
    b_prev = SCENES[i] if i > 0 else None
    if b_next is not None and t > b_next - TR:
        k = lin(t, b_next - TR, b_next)          # 0..1 approaching cut
        a = render_scene(i, t, 1 + 0.38 * k * k)
        a = blur(a, 22 * k * k)
        if k > 0.55:                                # crossfade into incoming
            bb = render_scene(i + 1, t, 0.78)
            bb = blur(bb, 22)
            m = ease(lin(k, 0.55, 1.0)) * 0.5
            a = a * (1 - m) + bb * m
        return a
    if b_prev is not None and t < b_prev + TR:
        k = lin(t, b_prev, b_prev + TR)          # 0..1 after cut
        b = render_scene(i, t, 0.78 + 0.22 * eout(k))
        b = blur(b, 22 * (1 - k) ** 2)
        if k < 0.45:
            a = blur(render_scene(i - 1, t, 1.38), 22)
            m = 0.5 * (1 - ease(lin(k, 0, 0.45)))
            b = b * (1 - m) + a * m
        return b
    return render_scene(i, t)

def grade(img, t):
    n = night_k(t)
    warm = (1 - n) * (1 - 0.65 * ease(lin(t, 10.6, 11.2)))
    if n > 0:
        night = img * np.array([0.50, 0.60, 0.92], np.float32) + np.array([4, 10, 40], np.float32)
        img = img * (1 - n) + night * n
    if warm > 0:
        wm = img * np.array([1.05, 1.0, 0.88], np.float32) + np.array([8, 4, 0], np.float32)
        img = img * (1 - warm * .7) + wm * warm * .7
    return img

def compose(fi):
    t = fi / FPS
    img = scene_layer(t)
    img = grade(img, t)
    img = img * vignette()
    # HUD
    hs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    hc = cairo.Context(hs); hc.set_antialias(cairo.ANTIALIAS_BEST)
    title_overlay(hc, t); draw_progress(hc, t); draw_meter(hc, t, fi); draw_subtitles(hc, t)
    hs.flush()
    hb = np.frombuffer(hs.get_data(), np.uint8).reshape(H, hs.get_stride() // 4, 4)[:, :W].astype(np.float32)
    ha = hb[..., 3:4] / 255.0
    img = hb[..., 2::-1] + img * (1 - ha)
    # film grain
    rng = np.random.default_rng(1000 + fi)
    g = rng.standard_normal((H // 2, W // 2), dtype=np.float32) * 4.2
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    img = img + g[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- render
def worker(idx, f0, f1, path):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-qp", "0", "-pix_fmt", "yuv444p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(compose(fi).tobytes())
        if (fi - f0) % 48 == 0: print(f"[w{idx}] {fi - f0}/{f1 - f0}", flush=True)
    p.stdin.close(); p.wait()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--preview", default="")
    ap.add_argument("--range", default="")
    ap.add_argument("--final-only", action="store_true", help="re-encode final mp4 from out/main_lossless.mkv")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.preview:
        for s in args.preview.split(","):
            fi = int(round(float(s) * FPS))
            Image.fromarray(compose(fi)).save(os.path.join(OUT, f"prev_{float(s):05.2f}.png"))
        return
    f0, f1 = (map(int, args.range.split(":")) if args.range else (0, NFR))
    nw = args.workers
    if args.final_only: return finalize()
    edges = [f0 + (f1 - f0) * k // nw for k in range(nw + 1)]
    parts = [os.path.join(OUT, f"part_{k:02d}.mkv") for k in range(nw)]
    procs = [Process(target=worker, args=(k, edges[k], edges[k + 1], parts[k])) for k in range(nw)]
    [p.start() for p in procs]; [p.join() for p in procs]
    lst = os.path.join(OUT, "parts.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    os.path.join(OUT, "main_lossless.mkv")], check=True)
    for q in parts: os.remove(q)
    finalize()

def finalize():
    main_v = os.path.join(OUT, "main_lossless.mkv")
    final = os.path.join(OUT, "la_ciencia_del_remedio_vaporub_pies.mp4")
    d = NFR / FPS
    fc = ("[0:v]format=yuv420p,setsar=1[v0];"
          # voz
          "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=%(d).4f,asplit=2[vo][vsc];"
          # música: bucle con fundido cruzado de 3 s, -13 dB, fade in/out
          "[3:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[m1][m2];"
          "[m1][m2]acrossfade=d=3:c1=tri:c2=tri,atrim=0:%(d).4f,asetpts=N/SR/TB,volume=-13dB,"
          "afade=t=in:d=1.0,afade=t=out:st=%(fo).4f:d=1.8[mus];"
          # ducking: la música baja cuando habla Miguel
          "[mus][vsc]sidechaincompress=threshold=0.025:ratio=5:attack=25:release=400:makeup=1[duck];"
          "[vo][duck]amix=inputs=2:normalize=0:duration=first,volume=2.5dB,alimiter=limit=0.95[a0];"
          "[2:v]fps=24,scale=1080:1920:flags=lanczos,format=yuv420p,setsar=1[v1];"
          "[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
          "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]") % {"d": d, "fo": d - 1.8}
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", main_v, "-i", AUDIO, "-i", CLOSING, "-i", MUSIC,
                    "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
                    "-level", "4.2", "-pix_fmt", "yuv420p", "-tune", "film", "-r", "24",
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", final], check=True)
    print("OK ->", final)

if __name__ == "__main__":
    main()
