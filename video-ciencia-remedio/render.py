#!/usr/bin/env python3
"""
La Ciencia del Remedio — "¿El ajo BAJA la presión?"
Infografía médica 2D (pycairo + Pillow + numpy) renderizada en paralelo y
codificada con ffmpeg. 1080x1920, 24 fps.

Uso:  python3 render.py --audio voz.mp3 --logo logo.png --cierre cierre.mp4 --out final.mp4
"""
import argparse, json, math, os, random, subprocess, sys, unicodedata
from multiprocessing import Process

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 24
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/opentype/inter"
F_BLACK = os.path.join(FONT_DIR, "Inter-Black.otf")
F_XBOLD = os.path.join(FONT_DIR, "Inter-ExtraBold.otf")
F_BOLD = os.path.join(FONT_DIR, "Inter-Bold.otf")
F_SEMI = os.path.join(FONT_DIR, "Inter-SemiBold.otf")


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


BG = hexc("#f3f8ef")
GREEN = hexc("#3fa34d")
DARK = hexc("#1f4d3a")
TURQ = hexc("#7fd3c4")
RED = hexc("#e5482f")
WHITE = (1.0, 1.0, 1.0, 1.0)
INK = hexc("#111111")
WARM = (1.0, 0.86, 0.62)

# ----------------------------------------------------------------------------- timing
# Límites de escena (s). Cada transición está centrada en el límite.
BOUNDS = [0.0, 11.6, 16.45, 26.1, 30.9, 36.25, 43.3]
TR = 0.25  # media duración de la transición
DURATION = 49.0


# ----------------------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lin(t, t0, t1):
    return clamp((t - t0) / (t1 - t0)) if t1 != t0 else float(t >= t0)


def eo3(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def eback(x, s=1.9):
    x = clamp(x)
    x -= 1
    return 1 + x * x * ((s + 1) * x + s)


def pop(t, t0, d=0.35):
    """0 -> 1 con rebote."""
    v = eback(lin(t, t0, t0 + d))
    return v if v > 0.004 else 0.0


def mix(a, b, k):
    return a + (b - a) * k


# ----------------------------------------------------------------------------- cairo helpers
def new_surface():
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)


def set_rgba(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], c[3] * a)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def soft_shadow(ctx, x, y, w, h, r, alpha=0.18, spread=26, dy=18):
    """Sombra suave con capas concéntricas."""
    n = 10
    for i in range(n):
        k = i / (n - 1)
        e = spread * (1 - k)
        ctx.save()
        rrect(ctx, x - e, y - e + dy, w + 2 * e, h + 2 * e, r + e)
        ctx.set_source_rgba(0.07, 0.2, 0.14, alpha / n * 1.6 * k)
        ctx.fill()
        ctx.restore()


def radial_glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(0.45, col[0], col[1], col[2], a * 0.45)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


_KEEP = []


def pil_to_surface(img):
    """PIL RGBA -> cairo ARGB32 (premultiplicado)."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    al = a[..., 3:4] / 255.0
    rgb = a[..., :3] * al
    bgra = np.empty(a.shape, np.uint8)
    bgra[..., 0] = rgb[..., 2]
    bgra[..., 1] = rgb[..., 1]
    bgra[..., 2] = rgb[..., 0]
    bgra[..., 3] = a[..., 3]
    h, w = bgra.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride // 4, 4), np.uint8)
    buf[:, :w] = bgra
    surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)
    _KEEP.append(buf)  # evitar que el buffer se libere
    return surf


# ----------------------------------------------------------------------------- texto
_FONTS = {}
_TXT = {}


def font(path, size):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def text_sprite(text, size, color, fpath=F_BLACK, stroke=0, stroke_col=(255, 255, 255, 255),
                shadow=0, spacing=0):
    """Devuelve (surface, w, h) de un texto con contorno y sombra opcional. Cacheado."""
    key = (text, size, color, fpath, stroke, stroke_col, shadow, spacing)
    if key in _TXT:
        return _TXT[key]
    f = font(fpath, size)
    col = tuple(int(c * 255) for c in color) if isinstance(color[0], float) else color
    # medir
    if spacing:
        widths = [f.getlength(ch) for ch in text]
        tw = sum(widths) + spacing * (len(text) - 1)
    else:
        tw = f.getlength(text)
    asc, desc = f.getmetrics()
    pad = stroke + shadow * 3 + 8
    iw, ih = int(tw + 2 * pad), int(asc + desc + 2 * pad)
    layer = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def draw_text(dr, fill, sw, sc):
        if spacing:
            x = pad
            for ch, wch in zip(text, widths):
                dr.text((x, pad), ch, font=f, fill=fill, stroke_width=sw, stroke_fill=sc)
                x += wch + spacing
        else:
            dr.text((pad, pad), text, font=f, fill=fill, stroke_width=sw, stroke_fill=sc)

    if shadow:
        sh = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        draw_text(ImageDraw.Draw(sh), (10, 40, 25, 110), stroke, (10, 40, 25, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow))
        sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -shadow * 0.8))
        layer = Image.alpha_composite(layer, sh)
        d = ImageDraw.Draw(layer)
    sc = tuple(int(c * 255) for c in stroke_col) if isinstance(stroke_col[0], float) else stroke_col
    draw_text(d, col, stroke, sc)
    res = (pil_to_surface(layer), iw, ih)
    _TXT[key] = res
    return res


def blit(ctx, spr, x, y, scale=1.0, alpha=1.0, rot=0.0, ax=0.5, ay=0.5):
    surf, w, h = spr
    if alpha <= 0.002 or scale <= 0.001:
        return
    ctx.save()
    ctx.translate(x, y)
    if rot:
        ctx.rotate(rot)
    ctx.scale(scale, scale)
    ctx.translate(-w * ax, -h * ay)
    ctx.set_source_surface(surf, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def text(ctx, s, x, y, size, color, fpath=F_BLACK, scale=1.0, alpha=1.0, rot=0.0, ax=0.5, ay=0.5,
         stroke=0, stroke_col=(255, 255, 255, 255), shadow=0, spacing=0):
    blit(ctx, text_sprite(s, size, color, fpath, stroke, stroke_col, shadow, spacing), x, y,
         scale, alpha, rot, ax, ay)


# ----------------------------------------------------------------------------- fondo
def build_background():
    """Fondo de laboratorio con frascos tenues, desenfocado (1.3x para paralaje)."""
    S = 1.3
    bw, bh = int(W * S), int(H * S)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
    c = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, bh)
    g.add_color_stop_rgb(0, *hexc("#f6faf2")[:3])
    g.add_color_stop_rgb(1, *hexc("#e9f3e4")[:3])
    c.set_source(g)
    c.paint()
    rnd = random.Random(7)
    # grandes círculos suaves
    for _ in range(9):
        radial_glow(c, rnd.uniform(0, bw), rnd.uniform(0, bh), rnd.uniform(220, 420),
                    rnd.choice([GREEN, TURQ]), 0.07)
    # frascos
    kinds = ["erlen", "round", "tube", "beaker"]
    placed = []
    for i in range(26):
        for _ in range(40):
            x, y = rnd.uniform(40, bw - 40), rnd.uniform(60, bh - 60)
            if all((x - px) ** 2 + (y - py) ** 2 > 200 ** 2 for px, py in placed):
                break
        placed.append((x, y))
        s = rnd.uniform(0.6, 1.25)
        draw_flask(c, rnd.choice(kinds), x, y, s, rnd.uniform(-0.25, 0.25), 0.075)
    # rejilla de puntos sutil
    c.set_source_rgba(*DARK[:3], 0.045)
    for yy in range(0, bh, 54):
        for xx in range(0, bw, 54):
            c.arc(xx + (yy // 54 % 2) * 27, yy, 2.2, 0, 2 * math.pi)
            c.fill()
    surf.flush()
    # desenfoque con PIL
    arr = np.ndarray((bh, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :bw]
    img = Image.fromarray(arr[..., [2, 1, 0, 3]].copy(), "RGBA").filter(ImageFilter.GaussianBlur(5))
    return pil_to_surface(img), bw, bh


def draw_flask(c, kind, x, y, s, rot, a):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    c.set_line_width(9)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == "erlen":
        c.move_to(-22, -90); c.line_to(-22, -30); c.line_to(-75, 70)
        c.curve_to(-82, 85, -75, 92, -60, 92); c.line_to(60, 92)
        c.curve_to(75, 92, 82, 85, 75, 70); c.line_to(22, -30); c.line_to(22, -90)
        liquid = lambda: (c.move_to(-52, 30), c.line_to(52, 30), c.line_to(72, 80), c.line_to(-72, 80), c.close_path())
    elif kind == "round":
        c.move_to(-18, -95); c.line_to(-18, -38)
        c.arc_negative(0, 25, 66, math.radians(-106), math.radians(-74 + 360))
        c.line_to(18, -95)
        liquid = lambda: (c.arc(0, 25, 58, math.radians(10), math.radians(170)), c.close_path())
    elif kind == "tube":
        c.move_to(-20, -95); c.line_to(-20, 70); c.arc_negative(0, 70, 20, math.pi, 0); c.line_to(20, -95)
        liquid = lambda: (c.rectangle(-14, 10, 28, 60), c.arc_negative(0, 70, 14, math.pi, 0))
    else:
        c.move_to(-62, -80); c.line_to(-55, 85); c.line_to(55, 85); c.line_to(62, -80)
        liquid = lambda: c.rectangle(-52, 10, 104, 68)
    c.set_source_rgba(*DARK[:3], a)
    c.stroke()
    liquid()
    c.set_source_rgba(*TURQ[:3], a * 1.4)
    c.fill()
    c.restore()


# ----------------------------------------------------------------------------- capas globales
class Assets:
    def __init__(self, logo_path):
        self.bg, self.bgw, self.bgh = build_background()
        self.logo = build_logo(logo_path)
        rnd = random.Random(3)
        self.bokeh = [(rnd.uniform(-100, W + 100), rnd.uniform(0, H), rnd.uniform(25, 85),
                       rnd.choice([GREEN, TURQ, TURQ, WHITE]), rnd.uniform(0.08, 0.2),
                       rnd.uniform(6, 22), rnd.uniform(0, 6.28)) for _ in range(18)]
        self.front = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(110, 190),
                       rnd.choice([GREEN, TURQ]), rnd.uniform(0.05, 0.09),
                       rnd.uniform(25, 45), rnd.uniform(0, 6.28)) for _ in range(5)]
        # grano de película
        self.grain = []
        nr = np.random.default_rng(11)
        for _ in range(8):
            n = nr.normal(128, 38, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)
            img = Image.fromarray(n, "L").resize((W, H), Image.BILINEAR).convert("RGBA")
            self.grain.append(pil_to_surface(img))
        self.words = json.load(open(os.path.join(HERE, "words.json")))
        self.chunks = build_chunks(self.words)
        self.meter_vals = simulate_meter()


def build_logo(path):
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    bg = np.array([243, 248, 239], np.float32)
    d = np.abs(im - bg).max(axis=2)
    a = np.clip(d / 60.0, 0, 1)
    # des-mezclar el fondo del borde antialias
    rgb = np.where(a[..., None] > 0.01, (im - bg * (1 - a[..., None])) / np.maximum(a[..., None], 0.01), im)
    rgba = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    bb = img.getbbox()
    img = img.crop((bb[0] - 10, bb[1] - 10, bb[2] + 10, bb[3] + 10))
    return pil_to_surface(img), img.size[0], img.size[1]


# ----------------------------------------------------------------------------- subtítulos
KEY = {"ajo", "presión", "presion", "crudo", "ayunas", "verdad", "ciencia", "sorprendente",
       "alicina", "compuesto", "machacas", "estudios", "análisis", "suplementos", "bajaron",
       "puntos", "alta", "efecto", "pequeño", "medicamento", "veredicto", "ayuda", "poco",
       "cura", "médico", "remedio", "baja", "sí", "sígueme", "creencia", "funciona"}
WARN = {"ojo", "reemplaza", "anticoagulantes", "exceso", "riesgo", "sangrado", "aumentar"}


def norm(w):
    return "".join(ch for ch in w.lower() if ch.isalpha() or ch in "áéíóúñü")


def build_chunks(words):
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        txt = " ".join(x["w"] for x in cur)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end_punct = w["w"][-1] in ".,?!"
        gap = (nxt["s"] - w["e"]) if nxt else 9
        if (nxt is None or end_punct or len(cur) >= 4 or len(txt) >= 17 or gap > 0.35
                or (nxt and len(txt) + len(nxt["w"]) > 21)):
            chunks.append(cur)
            cur = []
    out = []
    for i, ch in enumerate(chunks):
        s = ch[0]["s"] - 0.06
        e_last = ch[-1]["e"]
        nxt = chunks[i + 1][0]["s"] - 0.06 if i + 1 < len(chunks) else 99
        e = min(nxt, e_last + 0.45) if nxt - e_last > 0.6 else nxt
        if i == len(chunks) - 1:
            e = DURATION
        out.append((s, e, ch))
    return out


def draw_subtitles(ctx, A, t):
    for s, e, ch in A.chunks:
        if not (s <= t < e):
            continue
        size = 82
        sprs = []
        for w in ch:
            n = norm(w["w"])
            col = RED if n in WARN else GREEN if n in KEY else INK
            sprs.append(text_sprite(w["w"].upper(), size, col, F_BLACK, stroke=10,
                                    stroke_col=(255, 255, 255, 255), shadow=6))
        space = 4
        total = sum(sp[1] for sp in sprs) - 2 * 0 + space * (len(sprs) - 1)
        sc = min(1.0, 1010 / total)
        x = W / 2 - total * sc / 2
        y = 238
        fade = min(lin(t, s, s + 0.08), 1 - lin(t, e - 0.1, e))
        for w, sp in zip(ch, sprs):
            ww = sp[1] * sc
            k = lin(t, w["s"] - 0.05, w["s"] + 0.12)
            if k <= 0:
                x += ww + space * sc
                continue
            p = eback(k, 2.4)
            active = w["s"] - 0.05 <= t < w["e"] + 0.05
            boost = 1.0 + (0.08 * (1 - lin(t, w["s"], w["e"] + 0.2)) if active else 0)
            blit(ctx, sp, x + ww / 2, y + (1 - p) * 30, sc * (0.7 + 0.3 * p) * boost, fade * clamp(k * 2))
            x += ww + space * sc
        break


# ----------------------------------------------------------------------------- medidor
METER_KEYS = [(0, .5), (11.6, .5), (16.5, .52), (19.5, .62), (22.2, .8), (24.5, .9), (26.2, .9),
              (27.6, .64), (30.9, .62), (31.6, .44), (36.2, .44), (37.2, .5), (49, .5)]


def meter_target(t):
    for (t0, v0), (t1, v1) in zip(METER_KEYS, METER_KEYS[1:]):
        if t0 <= t <= t1:
            v = mix(v0, v1, eio(lin(t, t0, t1)))
            break
    else:
        v = 0.5
    if t < 11.0:  # "buscando" la verdad en la pregunta inicial
        v += 0.22 * math.sin(t * 2.1) * math.sin(min(t, 6.0) / 6 * math.pi / 2) * (1 - lin(t, 9, 11))
    return v


def simulate_meter():
    n = int(DURATION * FPS) + 2
    vals = np.zeros(n)
    v, vel = 0.5, 0.0
    sub = 8
    dt = 1 / FPS / sub
    for i in range(n):
        for j in range(sub):
            tt = (i + j / sub) / FPS
            tgt = meter_target(tt)
            acc = 140 * (tgt - v) - 14 * vel
            vel += acc * dt
            v += vel * dt
        vals[i] = v
    return vals


def draw_gauge(ctx, cx, cy, R, v, lw=26, labels=True, label_size=30, needle_col=DARK):
    a0, a1 = math.pi, 2 * math.pi
    # pista
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(lw + 10)
    ctx.set_source_rgba(*DARK[:3], 0.10)
    ctx.arc(cx, cy, R, a0, a1)
    ctx.stroke()
    # arco degradado: MITO (gris) -> turquesa -> VERDAD (verde)
    segs = 60
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.set_line_width(lw)
    c0, c1, c2 = hexc("#a9b8ae"), TURQ, GREEN
    for i in range(segs):
        k = i / (segs - 1)
        col = [mix(c0[j], c1[j], k * 2) if k < .5 else mix(c1[j], c2[j], (k - .5) * 2) for j in range(3)]
        ctx.set_source_rgb(*col)
        ctx.arc(cx, cy, R, a0 + (a1 - a0) * i / segs, a0 + (a1 - a0) * (i + 1.05) / segs)
        ctx.stroke()
    # marcas
    ctx.set_line_width(max(2, lw * 0.12))
    for i in range(11):
        ang = a0 + (a1 - a0) * i / 10
        r0, r1 = R - lw * 0.95, R - lw * (1.45 if i % 5 == 0 else 1.2)
        ctx.set_source_rgba(*DARK[:3], 0.55)
        ctx.move_to(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
        ctx.line_to(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
        ctx.stroke()
    # aguja
    ang = a0 + (a1 - a0) * clamp(v, -0.03, 1.03)
    L = R - lw * 0.4
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(ang)
    ctx.move_to(-lw * 0.5, -lw * 0.22)
    ctx.line_to(L, 0)
    ctx.line_to(-lw * 0.5, lw * 0.22)
    ctx.close_path()
    ctx.set_source_rgba(0, 0, 0, 0.15)
    ctx.save(); ctx.translate(3, 5); ctx.fill_preserve(); ctx.restore()
    set_rgba(ctx, needle_col)
    ctx.fill()
    ctx.restore()
    ctx.arc(cx, cy, lw * 0.62, 0, 2 * math.pi)
    set_rgba(ctx, needle_col)
    ctx.fill()
    ctx.arc(cx, cy, lw * 0.25, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    if labels:
        pd = 8 + 4  # padding del sprite
        text(ctx, "MITO", cx - R - lw * 0.6 - pd, cy + lw * 0.7, label_size, hexc("#6f8277"), F_BLACK, ax=0, ay=0)
        text(ctx, "VERDAD", cx + R + lw * 0.6 + pd, cy + lw * 0.7, label_size, GREEN, F_BLACK, ax=1, ay=0)


def draw_meter_hud(ctx, A, t, fi):
    alpha = 1 - lin(t, 43.3, 43.8)
    alpha *= lin(t, 0.4, 0.9)
    if alpha <= 0:
        return
    v = A.meter_vals[min(fi, len(A.meter_vals) - 1)]
    x, y, w, h = 32, 1586, 396, 300
    ctx.push_group()
    soft_shadow(ctx, x, y, w, h, 34, 0.22)
    rrect(ctx, x, y, w, h, 34)
    ctx.set_source_rgba(1, 1, 1, 0.94)
    ctx.fill()
    rrect(ctx, x, y, w, h, 34)
    ctx.set_line_width(3)
    ctx.set_source_rgba(*GREEN[:3], 0.35)
    ctx.stroke()
    text(ctx, "MEDIDOR DE VERDAD", x + w / 2, y + 36, 25, DARK, F_BLACK, spacing=2)
    hl = 0.0
    if 36.9 < t < 43.3:  # veredicto: el medidor late
        hl = 0.5 + 0.5 * math.sin((t - 36.9) * 6)
        radial_glow(ctx, x + w / 2, y + 190, 170, GREEN, 0.18 * hl)
    draw_gauge(ctx, x + w / 2, y + 200, 128, v, lw=24, label_size=26)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


# ----------------------------------------------------------------------------- barra de progreso
def draw_progress(ctx, t):
    p = clamp(t / DURATION)
    ctx.rectangle(0, 0, W, 16)
    ctx.set_source_rgba(*DARK[:3], 0.14)
    ctx.fill()
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0, *TURQ[:3])
    g.add_color_stop_rgb(1, *GREEN[:3])
    ctx.rectangle(0, 0, W * p, 16)
    ctx.set_source(g)
    ctx.fill()
    radial_glow(ctx, W * p, 8, 34, (1, 1, 1), 0.9)
    # marcas de escena
    for b in BOUNDS[1:]:
        xb = W * b / DURATION
        ctx.rectangle(xb - 1.5, 0, 3, 16)
        ctx.set_source_rgba(1, 1, 1, 0.8)
        ctx.fill()


# ----------------------------------------------------------------------------- objetos
def draw_garlic(ctx, cx, cy, R, phase=0.0, squash=1.0, shade=1.0):
    """Diente de ajo. phase = ángulo de giro (eje Y simulado)."""
    cphase = math.cos(phase)
    sx = (0.32 + 0.68 * abs(cphase)) * (1 if cphase >= 0 else -1)
    ctx.save()
    ctx.translate(cx, cy + R * (1 - squash) * 0.9)
    ctx.scale(R * sx * (1 + (1 - squash) * 0.6), R * squash)
    path = [((0.03, -1.0),),
            ((0.38, -0.62), (0.78, -0.05), (0.64, 0.55)),
            ((0.57, 0.86), (0.22, 0.94), (-0.08, 0.92)),
            ((-0.42, 0.9), (-0.58, 0.76), (-0.52, 0.48)),
            ((-0.46, 0.08), (-0.22, -0.52), (0.03, -1.0))]

    def mk():
        ctx.move_to(*path[0][0])
        for seg in path[1:]:
            ctx.curve_to(*seg[0], *seg[1], *seg[2])
        ctx.close_path()

    mk()
    g = cairo.LinearGradient(-0.6, -0.4, 0.75, 0.5)
    g.add_color_stop_rgb(0, 1.0, 0.985, 0.95)
    g.add_color_stop_rgb(0.45, 0.965, 0.925, 0.83)
    g.add_color_stop_rgb(1, 0.80 * shade, 0.70 * shade, 0.52 * shade)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    # vetas que se desplazan con el giro
    sp = math.sin(phase)
    for i, k in enumerate([-0.35, -0.12, 0.12, 0.34, 0.52]):
        off = k + sp * 0.12
        ctx.move_to(0.03, -1.0)
        ctx.curve_to(off + 0.25, -0.5, off + 0.18, 0.3, off * 0.9, 0.92)
        ctx.set_source_rgba(0.62, 0.48, 0.30, 0.22 if i % 2 else 0.14)
        ctx.set_line_width(0.022)
        ctx.stroke()
    # tinte violeta de la piel
    ctx.move_to(0.3, -0.5)
    ctx.curve_to(0.6, -0.1, 0.62, 0.35, 0.5, 0.7)
    ctx.set_source_rgba(0.72, 0.5, 0.66, 0.22)
    ctx.set_line_width(0.07)
    ctx.stroke()
    # brillo
    hg = cairo.RadialGradient(-0.15 + sp * 0.12, -0.15, 0, -0.15 + sp * 0.12, -0.15, 0.55)
    hg.add_color_stop_rgba(0, 1, 1, 1, 0.75)
    hg.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(hg)
    ctx.paint()
    # base (raíz)
    ctx.rectangle(-1, 0.74, 2, 0.4)
    bg = cairo.LinearGradient(0, 0.74, 0, 0.95)
    bg.add_color_stop_rgba(0, 0.74, 0.62, 0.42, 0)
    bg.add_color_stop_rgba(1, 0.68, 0.55, 0.36, 0.85)
    ctx.set_source(bg)
    ctx.fill()
    ctx.restore()
    mk()
    ctx.set_source_rgba(0.55, 0.42, 0.25, 0.7)
    ctx.set_line_width(0.025)
    ctx.stroke()
    # punta
    ctx.move_to(-0.02, -0.96)
    ctx.curve_to(0.02, -1.08, 0.07, -1.12, 0.12, -1.16)
    ctx.set_source_rgba(0.6, 0.47, 0.28, 0.9)
    ctx.set_line_width(0.03)
    ctx.stroke()
    # pelitos de raíz
    for i in range(7):
        xx = -0.35 + i * 0.12
        ctx.move_to(xx, 0.9)
        ctx.line_to(xx + (i - 3) * 0.02, 1.0 + (i % 2) * 0.03)
        ctx.set_source_rgba(0.55, 0.42, 0.25, 0.6)
        ctx.set_line_width(0.012)
        ctx.stroke()
    ctx.restore()


def draw_floor_shadow(ctx, cx, cy, rx, ry, a=0.25):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, 0.06, 0.2, 0.13, a)
    g.add_color_stop_rgba(1, 0.06, 0.2, 0.13, 0)
    ctx.set_source(g)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def draw_tensiometer(ctx, cx, cy, R, val):
    """Esfigmomanómetro aneroide: dial + manguera + pera + brazalete. val en mmHg."""
    # manguera
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(R * 0.1)
    ctx.set_source_rgba(*DARK[:3], 1)
    ctx.move_to(cx, cy + R * 0.95)
    ctx.curve_to(cx, cy + R * 1.7, cx - R * 1.1, cy + R * 1.3, cx - R * 1.0, cy + R * 2.05)
    ctx.stroke()
    ctx.move_to(cx + R * 0.3, cy + R * 0.9)
    ctx.curve_to(cx + R * 0.7, cy + R * 1.6, cx + R * 1.2, cy + R * 1.5, cx + R * 1.05, cy + R * 2.0)
    ctx.stroke()
    # brazalete
    rrect(ctx, cx - R * 1.6, cy + R * 1.95, R * 1.3, R * 0.62, R * 0.16)
    ctx.set_source_rgba(*TURQ[:3], 1)
    ctx.fill_preserve()
    ctx.set_source_rgba(*DARK[:3], 1)
    ctx.set_line_width(R * 0.06)
    ctx.stroke()
    for i in range(3):
        ctx.move_to(cx - R * 1.45 + i * R * 0.38, cy + R * 2.05)
        ctx.line_to(cx - R * 1.45 + i * R * 0.38, cy + R * 2.47)
        ctx.set_source_rgba(1, 1, 1, 0.5)
        ctx.set_line_width(R * 0.04)
        ctx.stroke()
    # pera
    ctx.save()
    ctx.translate(cx + R * 1.05, cy + R * 2.25)
    ctx.scale(R * 0.34, R * 0.44)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    g = cairo.RadialGradient(-0.35, -0.4, 0.05, 0, 0, 1)
    g.add_color_stop_rgb(0, *hexc("#3d7a5f")[:3])
    g.add_color_stop_rgb(1, *DARK[:3])
    ctx.set_source(g)
    ctx.fill()
    ctx.restore()
    # dial
    draw_floor_shadow(ctx, cx + R * 0.1, cy + R * 0.15, R * 1.15, R * 1.1, 0.25)
    ctx.arc(cx, cy, R, 0, 2 * math.pi)
    set_rgba(ctx, DARK)
    ctx.fill()
    ctx.arc(cx, cy, R * 0.86, 0, 2 * math.pi)
    g = cairo.RadialGradient(cx - R * 0.3, cy - R * 0.3, 0, cx, cy, R)
    g.add_color_stop_rgb(0, 1, 1, 1)
    g.add_color_stop_rgb(1, 0.92, 0.96, 0.93)
    ctx.set_source(g)
    ctx.fill()
    a_start, a_end = math.radians(135), math.radians(405)
    for i in range(0, 31):
        ang = a_start + (a_end - a_start) * i / 30
        big = i % 5 == 0
        r0, r1 = R * 0.8, R * (0.66 if big else 0.73)
        ctx.move_to(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
        ctx.line_to(cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
        ctx.set_source_rgba(*DARK[:3], 1)
        ctx.set_line_width(R * (0.035 if big else 0.018))
        ctx.stroke()
        if big:
            rr = R * 0.52
            text(ctx, str(i * 10), cx + math.cos(ang) * rr, cy + math.sin(ang) * rr,
                 max(10, int(R * 0.15)), DARK, F_BOLD)
    text(ctx, "mmHg", cx, cy + R * 0.42, max(10, int(R * 0.14)), hexc("#6f8277"), F_BOLD)
    ang = a_start + (a_end - a_start) * clamp(val / 300, 0, 1)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(ang)
    ctx.move_to(-R * 0.15, -R * 0.04)
    ctx.line_to(R * 0.78, 0)
    ctx.line_to(-R * 0.15, R * 0.04)
    ctx.close_path()
    set_rgba(ctx, GREEN)
    ctx.fill()
    ctx.restore()
    ctx.arc(cx, cy, R * 0.08, 0, 2 * math.pi)
    set_rgba(ctx, DARK)
    ctx.fill()
    # reflejo del cristal
    ctx.save()
    ctx.arc(cx, cy, R * 0.86, 0, 2 * math.pi)
    ctx.clip()
    ctx.move_to(cx - R, cy - R * 0.2)
    ctx.curve_to(cx - R * 0.3, cy - R * 0.55, cx + R * 0.3, cy - R * 0.75, cx + R, cy - R * 0.6)
    ctx.line_to(cx + R, cy - R)
    ctx.line_to(cx - R, cy - R)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.fill()
    ctx.restore()


def draw_pill(ctx, cx, cy, L, r, rot):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    draw_floor_shadow(ctx, 10, r * 1.9, L * 0.7, r * 0.5, 0.25)
    # mitad turquesa
    ctx.save()
    rrect(ctx, -L / 2, -r, L, 2 * r, r)
    ctx.clip()
    ctx.rectangle(-L / 2, -r, L / 2, 2 * r)
    set_rgba(ctx, TURQ)
    ctx.fill()
    ctx.rectangle(0, -r, L / 2, 2 * r)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    g = cairo.LinearGradient(0, -r, 0, r)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.55)
    g.add_color_stop_rgba(0.35, 1, 1, 1, 0.0)
    g.add_color_stop_rgba(1, 0.05, 0.2, 0.14, 0.25)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()
    rrect(ctx, -L / 2, -r, L, 2 * r, r)
    set_rgba(ctx, DARK)
    ctx.set_line_width(r * 0.14)
    ctx.stroke()
    ctx.move_to(0, -r)
    ctx.line_to(0, r)
    ctx.stroke()
    ctx.restore()


def draw_check(ctx, cx, cy, R, col=GREEN, sc=1.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    set_rgba(ctx, col)
    ctx.fill()
    ctx.move_to(-R * 0.45, 0.02 * R)
    ctx.line_to(-R * 0.12, R * 0.35)
    ctx.line_to(R * 0.5, -R * 0.32)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(R * 0.2)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    ctx.restore()


def draw_card(ctx, x, y, w, h, r=40, border=None, bw=0, fill=(1, 1, 1, 1), shadow=0.22):
    soft_shadow(ctx, x, y, w, h, r, shadow)
    rrect(ctx, x, y, w, h, r)
    set_rgba(ctx, fill)
    ctx.fill()
    if border:
        rrect(ctx, x, y, w, h, r)
        set_rgba(ctx, border)
        ctx.set_line_width(bw)
        ctx.stroke()


def scale_at(ctx, cx, cy, s, rot=0.0):
    s = s if abs(s) > 0.004 else 0.004
    ctx.translate(cx, cy)
    if rot:
        ctx.rotate(rot)
    ctx.scale(s, s)
    ctx.translate(-cx, -cy)


# ----------------------------------------------------------------------------- escenas
def light_cone(ctx, x, y, angle, length, width, a):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    g = cairo.LinearGradient(-width, 0, width, 0)
    g.add_color_stop_rgba(0, *WARM, 0)
    g.add_color_stop_rgba(0.5, *WARM, a)
    g.add_color_stop_rgba(1, *WARM, 0)
    ctx.move_to(-width * 0.15, 0)
    ctx.line_to(width * 0.15, 0)
    ctx.line_to(width, length)
    ctx.line_to(-width, length)
    ctx.close_path()
    ctx.set_source(g)
    ctx.fill()
    ctx.restore()
    # caída a lo largo
    return


def scene1(ctx, A, lt, t):
    # luz dramática: oscurecer bordes + cono cálido desde arriba
    g = cairo.RadialGradient(540, 760, 120, 540, 860, 1150)
    g.add_color_stop_rgba(0, 0.05, 0.18, 0.12, 0)
    g.add_color_stop_rgba(1, 0.05, 0.18, 0.12, 0.42)
    ctx.set_source(g)
    ctx.paint()
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    flick = 0.9 + 0.1 * math.sin(lt * 3.1)
    light_cone(ctx, 560, -80, 0.04 * math.sin(lt * 0.5), 1500, 520, 0.22 * flick)
    ctx.restore()
    radial_glow(ctx, 540, 760, 520, WARM + (1,), 0.45)

    # ajo gigante girando
    e = eo3(lin(lt, 0.0, 1.1))
    R = 300 * (0.6 + 0.4 * e)
    bob = math.sin(lt * 1.6) * 14
    phase = lt * 1.9 + 0.3
    draw_floor_shadow(ctx, 540, 1130, 260 * (0.85 + 0.15 * abs(math.cos(phase))), 46, 0.33 * e)
    ctx.push_group()
    draw_garlic(ctx, 540, 770 + bob, R, phase)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(clamp(e * 1.5))
    # destellos alrededor
    for i in range(6):
        ang = i * 1.047 + lt * 0.4
        rr = 380 + 20 * math.sin(lt * 2 + i)
        tw = 0.5 + 0.5 * math.sin(lt * 3 + i * 1.7)
        radial_glow(ctx, 540 + math.cos(ang) * rr, 770 + math.sin(ang) * rr * 0.8, 18 + 10 * tw,
                    (1, 0.95, 0.8), 0.6 * tw * e)

    # tensiómetro a un lado ("les baja la presión")
    k = pop(lt, 4.05, 0.5)
    if k > 0:
        val = mix(165, 128, eio(lin(lt, 5.1, 6.3))) + 3 * math.sin(lt * 9) * (1 - lin(lt, 5, 6.5))
        ctx.save()
        scale_at(ctx, 850, 1010, k, (1 - k) * 0.5)
        draw_tensiometer(ctx, 850, 1010, 118, val)
        ctx.restore()
        # flecha hacia abajo
        ka = lin(lt, 5.2, 5.6)
        if ka > 0:
            y0 = 840 + 40 * eo3(lin(lt, 5.2, 6.3))
            ctx.save()
            ctx.translate(985, y0)
            ctx.move_to(-16, -40); ctx.line_to(16, -40); ctx.line_to(16, 0); ctx.line_to(34, 0)
            ctx.line_to(0, 40); ctx.line_to(-34, 0); ctx.line_to(-16, 0); ctx.close_path()
            set_rgba(ctx, GREEN, ka)
            ctx.fill()
            ctx.restore()

    # título grande
    kt = lin(lt, 0.15, 0.75)
    if kt > 0:
        s = mix(1.6, 1.0, eo3(kt))
        al = clamp(kt * 2)
        y1, y2 = 1330, 1462
        ctx.save()
        scale_at(ctx, 540, 1395, s)
        # "¿El ajo BAJA"
        a = text_sprite("¿EL AJO", 118, DARK, F_BLACK, stroke=10, shadow=8)
        b = text_sprite("BAJA", 118, GREEN, F_BLACK, stroke=10, shadow=8)
        pad = 10 + 24 + 8
        gap = 34
        tw = (a[1] - 2 * pad) + gap + (b[1] - 2 * pad)
        xa = 540 - tw / 2 - pad
        blit(ctx, a, xa, y1, ax=0, alpha=al)
        pulse = 1 + 0.06 * math.sin(max(0, lt - 1.0) * 4) * (1 if 5.0 < lt < 6.5 else 0.3)
        blit(ctx, b, 540 + tw / 2 - (b[1] - 2 * pad) / 2, y1, scale=pulse, alpha=al)
        text(ctx, "LA PRESIÓN?", 540, y2, 118, DARK, F_BLACK, stroke=10, shadow=8, alpha=al)
        ctx.restore()
    # "¿Funciona de verdad?" -> signos de interrogación flotantes
    kq = lin(lt, 6.5, 7.0) * (1 - lin(lt, 10.6, 11.4))
    if kq > 0:
        for i, (qx, qy, qs) in enumerate([(200, 560, 90), (880, 540, 70), (230, 1040, 60)]):
            yy = qy + math.sin(lt * 2 + i) * 14
            text(ctx, "?", qx, yy, qs, GREEN if i != 1 else TURQ, F_BLACK, alpha=kq * 0.9,
                 rot=math.sin(lt + i) * 0.25, scale=pop(lt, 6.5 + i * 0.15, 0.4))


def mortar(ctx, cx, cy, front=True):
    w = 300
    if not front:
        ctx.save()
        ctx.translate(cx, cy - 10)
        ctx.scale(w, 46)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        set_rgba(ctx, hexc("#2b6b51"))
        ctx.fill()
        return
    ctx.move_to(cx - w, cy - 10)
    ctx.curve_to(cx - w, cy + 230, cx + w, cy + 230, cx + w, cy - 10)
    ctx.save()
    ctx.translate(cx, cy - 10)
    ctx.scale(w, 46)
    ctx.arc(0, 0, 1, 0, math.pi)
    ctx.restore()
    ctx.close_path()
    g = cairo.LinearGradient(cx - w, 0, cx + w, 0)
    g.add_color_stop_rgb(0, *hexc("#5fbfae")[:3])
    g.add_color_stop_rgb(0.4, *TURQ[:3])
    g.add_color_stop_rgb(1, *hexc("#3f9a8a")[:3])
    ctx.set_source(g)
    ctx.fill()
    # borde
    ctx.save()
    ctx.translate(cx, cy - 10)
    ctx.scale(w, 46)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    set_rgba(ctx, DARK)
    ctx.set_line_width(14)
    ctx.stroke()
    # pie
    rrect(ctx, cx - 130, cy + 200, 260, 40, 18)
    set_rgba(ctx, DARK)
    ctx.fill()
    # brillo
    ctx.move_to(cx - w + 60, cy + 40)
    ctx.curve_to(cx - w + 80, cy + 120, cx - 120, cy + 170, cx - 60, cy + 180)
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.set_line_width(16)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def scene2(ctx, A, lt, t):
    hits = [2.33, 2.95, 3.6]  # 13.93, 14.55, 15.2 aprox ("machacas")
    mx, my = 540, 1090
    draw_floor_shadow(ctx, mx, my + 250, 330, 50, 0.3)
    mortar(ctx, mx, my, front=False)
    # golpe del mazo
    hy = 0.0
    for h in hits:
        d = lt - h
        if -0.35 < d < 0:
            hy = max(hy, 1 - (d / -0.35))
        elif 0 <= d < 0.25:
            hy = max(hy, 1 - d / 0.25)
    raise_amt = eio(lin(lt, 1.7, 2.1)) * (1 - lin(lt, 3.6, 4.2))
    # ajo (se aplasta)
    crush = 0.0
    for h in hits:
        crush = max(crush, eo3(lin(lt, h, h + 0.12)) * (0.33 if h == hits[0] else 0.66 if h == hits[1] else 0.85))
    if crush < 0.84:
        draw_garlic(ctx, mx, my - 120 + crush * 40, 160, 0.4 + lt * 0.4 * (1 - crush), squash=1 - crush * 0.75)
    # pasta
    if crush > 0.3:
        kp = lin(crush, 0.3, 0.85)
        ctx.save()
        ctx.translate(mx, my - 26)
        ctx.scale(200 * kp + 60, 40 * kp + 10)
        ctx.arc(0, 0, 1, math.pi, 2 * math.pi)
        ctx.curve_to(0.6, 0.2, -0.6, 0.2, -1, 0)
        ctx.restore()
        ctx.set_source_rgb(0.95, 0.9, 0.72)
        ctx.fill()
        for i in range(9):
            rx = mx + (i - 4) * 38
            ctx.arc(rx, my - 36 + (i % 3) * 6, 12 + (i % 2) * 6, 0, 2 * math.pi)
            ctx.set_source_rgb(0.9 + (i % 2) * 0.05, 0.86, 0.65)
            ctx.fill()
    mortar(ctx, mx, my, front=True)
    # mazo
    py = mix(my - 330, my - 430, raise_amt)
    pxm = mix(mx + 230, mx + 90, eio(lin(lt, 1.5, 2.0)))
    if raise_amt > 0 and hy > 0:
        py = mix(my - 430, my - 140, hy)
    ctx.save()
    ctx.translate(pxm, py)
    ctx.rotate(-0.35)
    rrect(ctx, -34, -250, 68, 280, 34)
    g = cairo.LinearGradient(-34, 0, 34, 0)
    g.add_color_stop_rgb(0, *hexc("#2b6b51")[:3])
    g.add_color_stop_rgb(0.5, *hexc("#3f8a6a")[:3])
    g.add_color_stop_rgb(1, *DARK[:3])
    ctx.set_source(g)
    ctx.fill()
    ctx.arc(0, 10, 52, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    ctx.restore()
    # impacto: onda
    for h in hits:
        d = lt - h
        if 0 <= d < 0.45:
            ctx.save()
            ctx.translate(mx, my - 40)
            ctx.scale(1, 0.35)
            ctx.arc(0, 0, 120 + d * 700, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(*GREEN[:3], 0.6 * (1 - d / 0.45))
            ctx.set_line_width(10)
            ctx.stroke()
    # partículas verdes
    rnd = random.Random(5)
    LBL_Y = 500
    for i in range(90):
        h = hits[i % 3]
        t0 = h + rnd.uniform(0, 0.35)
        d = lt - t0
        if d <= 0:
            continue
        ang = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
        sp = rnd.uniform(260, 700)
        life = rnd.uniform(1.4, 2.6)
        px = mx + math.cos(ang) * sp * min(d, 0.5) * 1.3 + math.sin(d * 3 + i) * 18
        py0 = my - 60 + math.sin(ang) * sp * min(d, 0.5) * 1.1
        # atraídas hacia la etiqueta
        att = eio(lin(d, 0.4, life))
        px = mix(px, 540 + rnd.uniform(-260, 260), att * 0.7)
        py0 = mix(py0, LBL_Y + 170 + rnd.uniform(-60, 60), att * 0.8)
        a = (1 - lin(d, life - 0.4, life))
        r = rnd.uniform(5, 14)
        col = rnd.choice([GREEN, GREEN, TURQ, hexc("#9be15d")])
        radial_glow(ctx, px, py0, r * 3.2, col, 0.35 * a)
        ctx.arc(px, py0, r, 0, 2 * math.pi)
        set_rgba(ctx, col, a)
        ctx.fill()
    # molécula de alicina estilizada
    km = lin(lt, 2.6, 3.2)
    if km > 0:
        atoms = [(-260, 0, "C", DARK), (-150, -40, "S", GREEN), (-40, 10, "S", GREEN), (-50, 120, "O", TURQ),
                 (70, -30, "C", DARK), (180, 10, "C", DARK), (270, -40, "C", DARK)]
        cy = LBL_Y + 190
        ctx.set_line_width(10)
        for (x0, y0, *_), (x1, y1, *_) in zip(atoms[:3] + atoms[4:-1], atoms[1:3] + atoms[4:]):
            pass
        bonds = [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (5, 6)]
        for bi, (a, b) in enumerate(bonds):
            kb = lin(lt, 2.6 + bi * 0.08, 2.9 + bi * 0.08)
            x0, y0 = atoms[a][0], atoms[a][1]
            x1, y1 = atoms[b][0], atoms[b][1]
            ctx.move_to(540 + x0, cy + y0)
            ctx.line_to(540 + mix(x0, x1, kb), cy + mix(y0, y1, kb))
            set_rgba(ctx, DARK, 0.7)
            ctx.stroke()
        for i, (x0, y0, lab, col) in enumerate(atoms):
            s = pop(lt, 2.6 + i * 0.07, 0.35)
            if s <= 0:
                continue
            fl = math.sin(lt * 2 + i) * 6
            radial_glow(ctx, 540 + x0, cy + y0 + fl, 70 * s, col, 0.25)
            ctx.arc(540 + x0, cy + y0 + fl, 36 * s, 0, 2 * math.pi)
            set_rgba(ctx, col)
            ctx.fill()
            ctx.arc(540 + x0 - 10 * s, cy + y0 + fl - 12 * s, 10 * s, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.35)
            ctx.fill()
            text(ctx, lab, 540 + x0, cy + y0 + fl, 36, WHITE, F_BLACK, scale=s)
    # etiqueta ALICINA
    kl = pop(lt, 0.95, 0.45)
    if kl > 0:
        glow = 0.0
        for h in hits:
            glow = max(glow, 1 - lin(lt, h + 0.3, h + 1.0)) if lt > h + 0.3 else glow
        big = 1 + 0.18 * eo3(lin(lt, hits[0] + 0.3, hits[0] + 0.8))
        ctx.save()
        scale_at(ctx, 540, LBL_Y, kl * big)
        radial_glow(ctx, 540, LBL_Y, 330, GREEN, 0.25 + 0.3 * glow)
        draw_card(ctx, 540 - 270, LBL_Y - 72, 540, 144, 72, fill=GREEN, shadow=0.3)
        rrect(ctx, 540 - 258, LBL_Y - 60, 516, 120, 60)
        ctx.set_source_rgba(1, 1, 1, 0.35)
        ctx.set_line_width(4)
        ctx.stroke()
        text(ctx, "ALICINA", 540, LBL_Y + 2, 96, WHITE, F_BLACK, spacing=6)
        ctx.restore()


def scene3(ctx, A, lt, t):
    # papeles de estudio detrás (capa intermedia)
    for i, (ox, oy, r) in enumerate([(-300, -60, -0.16), (300, -20, 0.14), (-250, 520, 0.1)]):
        k = eo3(lin(lt, 0.1 + i * 0.12, 0.7 + i * 0.12))
        ctx.save()
        ctx.translate(540 + ox * (0.8 + 0.2 * k) + math.sin(lt * 0.6 + i) * 10, 820 + oy + (1 - k) * 200)
        ctx.rotate(r)
        ctx.push_group()
        draw_card(ctx, -190, -250, 380, 500, 24, shadow=0.12)
        for j in range(9):
            ctx.rectangle(-140, -190 + j * 46, 280 - (j % 3) * 60, 14)
            ctx.set_source_rgba(*DARK[:3], 0.16)
            ctx.fill()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(0.55 * k)
        ctx.restore()
    # tarjeta principal
    k = eo3(lin(lt, 0.0, 0.6))
    x, y, w, h = 80, 450, 920, 1010
    ctx.save()
    ctx.translate(0, (1 - k) * 260)
    scale_at(ctx, 540, 950, 0.9 + 0.1 * k)
    ctx.push_group()
    draw_card(ctx, x, y, w, h, 46)
    # cabecera
    ctx.save()
    rrect(ctx, x, y, w, h, 46)
    ctx.clip()
    ctx.rectangle(x, y, w, 150)
    set_rgba(ctx, DARK)
    ctx.fill()
    ctx.restore()
    # icono documento
    ctx.save()
    ctx.translate(x + 85, y + 75)
    rrect(ctx, -30, -40, 60, 80, 8)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    for j in range(4):
        ctx.rectangle(-18, -24 + j * 15, 36 - (j == 3) * 14, 6)
        set_rgba(ctx, DARK)
        ctx.fill()
    ctx.arc(22, 28, 20, 0, 2 * math.pi)
    set_rgba(ctx, GREEN)
    ctx.fill()
    ctx.restore()
    text(ctx, "ANÁLISIS DE ESTUDIOS", x + 140, y + 62, 54, WHITE, F_BLACK, ax=0)
    text(ctx, "Metaanálisis · suplementos de ajo", x + 142, y + 112, 30, TURQ, F_SEMI, ax=0)
    text(ctx, "Personas con presión alta", x + 60, y + 205, 34, hexc("#5b6e63"), F_BOLD, ax=0)
    # gráfico
    gx0, gy0, gx1, gy1 = x + 150, y + 300, x + w - 60, y + h - 150
    vmin, vmax = 100, 160
    yv = lambda v: gy1 - (v - vmin) / (vmax - vmin) * (gy1 - gy0)
    ctx.set_line_width(2)
    for v in range(100, 161, 20):
        ctx.move_to(gx0, yv(v))
        ctx.line_to(gx1, yv(v))
        ctx.set_source_rgba(*DARK[:3], 0.12)
        ctx.stroke()
        text(ctx, str(v), gx0 - 18, yv(v), 28, hexc("#6f8277"), F_BOLD, ax=1)
    text(ctx, "Presión sistólica (mmHg)", x + 48, (gy0 + gy1) / 2, 26, hexc("#6f8277"), F_BOLD,
         rot=-math.pi / 2)
    ctx.move_to(gx0, gy1)
    ctx.line_to(gx1, gy1)
    set_rgba(ctx, DARK)
    ctx.set_line_width(4)
    ctx.stroke()
    bw = 210
    cxs = [gx0 + (gx1 - gx0) * 0.28, gx0 + (gx1 - gx0) * 0.72]
    g1 = eo3(lin(lt, 1.0, 1.9))
    g2 = eo3(lin(lt, 2.6, 3.4))
    drop = eio(lin(lt, 3.9, 5.0))  # "bajaron la presión"
    vals = [mix(vmin, 150, g1), mix(vmin, mix(150, 142, drop), g2)]
    cols = [hexc("#8fa69a"), GREEN]
    labels = ["SIN AJO", "CON AJO"]
    for i in range(2):
        bx = cxs[i] - bw / 2
        top = yv(vals[i])
        if vals[i] > vmin + 0.5:
            ctx.save()
            ctx.rectangle(bx - 2, top - 2, bw + 4, gy1 - top + 2)
            ctx.clip()
            rrect(ctx, bx, top, bw, gy1 - top + 16, 18)
            gg = cairo.LinearGradient(bx, 0, bx + bw, 0)
            gg.add_color_stop_rgb(0, *[c * 1.08 for c in cols[i][:3]])
            gg.add_color_stop_rgb(1, *[c * 0.85 for c in cols[i][:3]])
            ctx.set_source(gg)
            ctx.fill()
            ctx.restore()
            text(ctx, f"{vals[i]:.0f}", cxs[i], top - 36, 44, DARK, F_BLACK,
                 alpha=lin(lt, 1.2 + i * 1.6, 1.6 + i * 1.6))
        text(ctx, labels[i], cxs[i], gy1 + 46, 36, DARK if i == 0 else GREEN, F_BLACK)
    # línea de referencia y flecha
    ka = lin(lt, 5.0, 5.4)
    if ka > 0:
        yr = yv(150)
        ctx.set_dash([14, 10])
        ctx.move_to(cxs[0] - bw / 2, yr)
        ctx.line_to(cxs[1] + bw / 2 + 20, yr)
        set_rgba(ctx, DARK, 0.5 * ka)
        ctx.set_line_width(4)
        ctx.stroke()
        ctx.set_dash([])
        ax_ = cxs[1] + bw / 2 + 50
        ctx.move_to(ax_, yr + 4)
        ctx.line_to(ax_, yv(142) - 14)
        set_rgba(ctx, GREEN, ka)
        ctx.set_line_width(8)
        ctx.stroke()
        ctx.move_to(ax_ - 18, yv(142) - 22)
        ctx.line_to(ax_ + 18, yv(142) - 22)
        ctx.line_to(ax_, yv(142) + 2)
        ctx.close_path()
        ctx.fill()
        sp = pop(lt, 5.1, 0.4)
        draw_card(ctx, cxs[1] - 180, yv(150) - 190, 360, 84, 42, fill=TURQ, shadow=0.15) if sp > 0.99 else None
        if sp > 0:
            ctx.save()
            scale_at(ctx, cxs[1], yv(150) - 148, sp)
            if sp <= 0.99:
                draw_card(ctx, cxs[1] - 180, yv(150) - 190, 360, 84, 42, fill=TURQ, shadow=0.15)
            text(ctx, "↓ algunos puntos", cxs[1], yv(150) - 148, 36, DARK, F_BLACK)
            ctx.restore()
    ctx.pop_group_to_source()
    ctx.paint()
    ctx.restore()
    # sello "¡SÍ, HAY EFECTO!"
    ks = pop(lt, 8.0, 0.45)
    if ks > 0:
        ctx.save()
        BX, BY = 770, 392
        scale_at(ctx, BX, BY, ks, -0.08)
        radial_glow(ctx, BX, BY, 220, GREEN, 0.35)
        draw_card(ctx, BX - 210, BY - 62, 420, 124, 62, fill=GREEN, shadow=0.3)
        draw_check(ctx, BX - 140, BY, 40, WHITE)
        ctx.move_to(BX - 140 - 18, BY + 1)
        ctx.line_to(BX - 140 - 5, BY + 14)
        ctx.line_to(BX - 140 + 20, BY - 13)
        set_rgba(ctx, GREEN)
        ctx.set_line_width(9)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        text(ctx, "HAY EFECTO", BX + 40, BY + 2, 50, WHITE, F_BLACK)
        ctx.restore()


def scene4(ctx, A, lt, t):
    # tarjeta "Efecto PEQUEÑO"
    k = pop(lt, 0.15, 0.5)
    if k > 0:
        ctx.save()
        scale_at(ctx, 540, 560, k)
        draw_card(ctx, 110, 450, 860, 220, 50)
        text(ctx, "EFECTO", 540, 515, 64, DARK, F_BLACK, spacing=4)
        ps = 1 + 0.05 * math.sin(lt * 5) * lin(lt, 1.3, 1.6)
        text(ctx, "PEQUEÑO", 540, 605, 104, GREEN, F_BLACK, scale=ps)
        ctx.restore()
    # lupa sobre un efecto diminuto
    kl = eo3(lin(lt, 0.6, 1.3))
    if kl > 0:
        lx, ly = 330 + 20 * math.sin(lt * 1.2), 960 + 14 * math.cos(lt * 1.5)
        ctx.save()
        ctx.translate(0, (1 - kl) * 120)
        ctx.push_group()
        # barra base: escala completa con un tramo diminuto
        draw_card(ctx, 110, 1150, 460, 120, 30, shadow=0.15)
        text(ctx, "Cambio en la presión", 340, 1182, 26, hexc("#6f8277"), F_BOLD)
        rrect(ctx, 140, 1215, 400, 28, 14)
        ctx.set_source_rgba(*DARK[:3], 0.12)
        ctx.fill()
        fillw = 400 * 0.12 * eo3(lin(lt, 1.2, 1.8))
        rrect(ctx, 140, 1215, max(28, fillw), 28, 14)
        set_rgba(ctx, GREEN)
        ctx.fill()
        # lupa
        draw_floor_shadow(ctx, lx + 20, ly + 260, 160, 30, 0.2)
        ctx.move_to(lx + 110, ly + 110)
        ctx.line_to(lx + 200, ly + 200)
        set_rgba(ctx, DARK)
        ctx.set_line_width(38)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.arc(lx, ly, 150, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.85)
        ctx.fill_preserve()
        set_rgba(ctx, DARK)
        ctx.set_line_width(22)
        ctx.stroke()
        ctx.arc(lx, ly, 135, 0, 2 * math.pi)
        ctx.set_source_rgba(*TURQ[:3], 0.18)
        ctx.fill()
        # flechita pequeña dentro
        ctx.save()
        ctx.translate(lx, ly + 6 * math.sin(lt * 4))
        ctx.move_to(-10, -30); ctx.line_to(10, -30); ctx.line_to(10, 4); ctx.line_to(22, 4)
        ctx.line_to(0, 30); ctx.line_to(-22, 4); ctx.line_to(-10, 4); ctx.close_path()
        set_rgba(ctx, GREEN)
        ctx.fill()
        ctx.restore()
        text(ctx, "pocos mmHg", lx, ly + 70, 30, DARK, F_BLACK)
        ctx.move_to(lx - 80, ly - 90)
        ctx.curve_to(lx - 40, ly - 120, lx + 10, ly - 125, lx + 40, ly - 115)
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.set_line_width(12)
        ctx.stroke()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(kl)
        ctx.restore()
    # pastilla
    kp = pop(lt, 2.2, 0.55)
    if kp > 0:
        rot = -0.5 + 0.12 * math.sin(lt * 1.3)
        fy = 930 + 18 * math.sin(lt * 1.7)
        ctx.save()
        scale_at(ctx, 780, fy, kp)
        radial_glow(ctx, 780, fy, 240, TURQ, 0.35)
        draw_pill(ctx, 780, fy, 300, 64, rot)
        ctx.restore()
        # texto "No reemplaza tu medicamento"
        kt = pop(lt, 2.45, 0.45)
        ctx.save()
        scale_at(ctx, 780, 1210, kt)
        draw_card(ctx, 575, 1120, 450, 180, 36, border=DARK, bw=5)
        # icono prohibido
        ctx.arc(630, 1170, 26, 0, 2 * math.pi)
        set_rgba(ctx, RED)
        ctx.set_line_width(8)
        ctx.stroke()
        ctx.move_to(612, 1152)
        ctx.line_to(648, 1188)
        ctx.stroke()
        text(ctx, "NO REEMPLAZA", 822, 1172, 38, DARK, F_BLACK)
        text(ctx, "tu medicamento", 800, 1245, 42, GREEN, F_BLACK)
        ctx.restore()


def draw_triangle_warn(ctx, cx, cy, s, col=RED):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(s, s)
    ctx.move_to(0, -1)
    ctx.line_to(0.95, 0.68)
    ctx.line_to(-0.95, 0.68)
    ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(0.22)
    set_rgba(ctx, col)
    ctx.stroke_preserve()
    ctx.fill()
    ctx.restore()
    text(ctx, "!", cx, cy + s * 0.12, int(s * 1.05), WHITE, F_BLACK)


def draw_drop(ctx, cx, cy, s, col=RED):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(s, s)
    ctx.move_to(0, -1.2)
    ctx.curve_to(0.3, -0.7, 0.8, -0.2, 0.8, 0.3)
    ctx.curve_to(0.8, 0.8, 0.4, 1.1, 0, 1.1)
    ctx.curve_to(-0.4, 1.1, -0.8, 0.8, -0.8, 0.3)
    ctx.curve_to(-0.8, -0.2, -0.3, -0.7, 0, -1.2)
    ctx.close_path()
    g = cairo.RadialGradient(-0.3, -0.1, 0.05, 0, 0.2, 1.1)
    g.add_color_stop_rgb(0, *[min(1, c * 1.25) for c in col[:3]])
    g.add_color_stop_rgb(1, *[c * 0.8 for c in col[:3]])
    ctx.set_source(g)
    ctx.fill()
    ctx.arc(-0.35, 0.35, 0.16, 0, 2 * math.pi)
    ctx.set_source_rgba(1, 1, 1, 0.6)
    ctx.fill()
    ctx.restore()


def scene5(ctx, A, lt, t):
    # tinte rojo sutil + pulso
    pulse = 0.5 + 0.5 * math.sin(lt * 5.5)
    ctx.set_source_rgba(*RED[:3], 0.05 + 0.03 * pulse)
    ctx.paint()
    k = pop(lt, 0.0, 0.5)
    shake = math.sin(lt * 60) * 9 * (1 - lin(lt, 0.2, 0.6)) + math.sin(lt * 55) * 7 * (lin(lt, 1.9, 2.0) - lin(lt, 2.0, 2.3))
    x, y, w, h = 90, 470, 900, 960
    ctx.save()
    ctx.translate(shake, 0)
    scale_at(ctx, 540, 950, k)
    radial_glow(ctx, 540, 950, 700, RED, 0.18 + 0.12 * pulse)
    draw_card(ctx, x, y, w, h, 50, border=RED, bw=14, shadow=0.3)
    ctx.save()
    rrect(ctx, x, y, w, h, 50)
    ctx.clip()
    ctx.rectangle(x, y, w, 170)
    set_rgba(ctx, RED)
    ctx.fill()
    # rayas de precaución
    ctx.rectangle(x, y + 170, w, 22)
    ctx.clip()
    for i in range(-2, 30):
        ctx.move_to(x + i * 44, y + 192)
        ctx.line_to(x + i * 44 + 22, y + 170)
        ctx.line_to(x + i * 44 + 44, y + 170)
        ctx.line_to(x + i * 44 + 22, y + 192)
        ctx.close_path()
    ctx.set_source_rgba(*RED[:3], 0.5)
    ctx.fill()
    ctx.restore()
    draw_triangle_warn(ctx, x + 105, y + 92, 50, WHITE)
    text(ctx, "!", x + 105, y + 98, 52, RED, F_BLACK)
    text(ctx, "ADVERTENCIA", x + 180, y + 88, 66, WHITE, F_BLACK, ax=0, spacing=3)
    text(ctx, "¿Tomas", 540, y + 290, 72, DARK, F_BLACK, alpha=lin(lt, 0.1, 0.3))
    text(ctx, "ANTICOAGULANTES?", 540, y + 390, 76, RED, F_BLACK, scale=pop(lt, 0.4, 0.4))
    # píldoras anticoagulantes + ajo "en exceso"
    ke = pop(lt, 2.0, 0.4)
    if ke > 0:
        for i in range(3):
            draw_garlic(ctx, 330 + i * 90, y + 560 + (i % 2) * 10, 60 * ke, 0.6 + i)
        text(ctx, "en exceso", 420, y + 660, 34, DARK, F_BLACK, alpha=ke)
        text(ctx, "+", 590, y + 560, 80, RED, F_BLACK, scale=ke)
        draw_pill(ctx, 740, y + 560, 170, 38, -0.4 + 0.05 * math.sin(lt * 2))
    # Riesgo de sangrado
    kr = pop(lt, 3.6, 0.5)
    if kr > 0:
        ctx.save()
        scale_at(ctx, 540, y + 830, kr)
        rrect(ctx, x + 60, y + 750, w - 120, 160, 80)
        set_rgba(ctx, RED)
        ctx.fill()
        bs = 1 + 0.08 * math.sin(lt * 7)
        draw_drop(ctx, x + 160, y + 832, 50 * bs, WHITE)
        draw_drop(ctx, x + 160, y + 836, 30 * bs, RED)
        text(ctx, "RIESGO DE SANGRADO", 580, y + 832, 54, WHITE, F_BLACK)
        ctx.restore()
    ctx.restore()


def scene6(ctx, A, lt, t):
    k = pop(lt, 0.0, 0.5)
    text(ctx, "VEREDICTO", 540, 470, 92, DARK, F_BLACK, scale=k, spacing=10, shadow=6)
    rrect(ctx, 540 - 190 * k, 535, 380 * k, 10, 5)
    set_rgba(ctx, GREEN)
    ctx.fill()
    # gran medidor
    kg = eo3(lin(lt, 0.1, 0.7))
    v = 0.5 + 0.18 * math.exp(-lt * 2.2) * math.cos(lt * 9) * (1 if lt > 0.3 else 0) - 0.06 * (1 - lin(lt, 0, 0.5))
    ctx.save()
    ctx.translate(0, (1 - kg) * 200)
    ctx.push_group()
    draw_card(ctx, 130, 600, 820, 440, 50)
    draw_gauge(ctx, 540, 925, 265, v, lw=52, label_size=40)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(kg)
    ctx.restore()
    # sello AYUDA UN POCO
    ks = lin(lt, 0.9, 1.15)
    if ks > 0:
        s = mix(2.6, 1.0, eo3(ks))
        a = clamp(ks * 1.6)
        ctx.save()
        cx, cy = 540, 1165
        scale_at(ctx, cx, cy, s, -0.10)
        ctx.push_group()
        rrect(ctx, cx - 390, cy - 95, 780, 190, 30)
        ctx.set_source_rgba(1, 1, 1, 0.92)
        ctx.fill()
        rrect(ctx, cx - 390, cy - 95, 780, 190, 30)
        set_rgba(ctx, GREEN)
        ctx.set_line_width(14)
        ctx.stroke()
        rrect(ctx, cx - 368, cy - 73, 736, 146, 20)
        ctx.set_line_width(5)
        ctx.stroke()
        text(ctx, "AYUDA UN POCO", cx, cy + 4, 92, GREEN, F_BLACK)
        # textura de sello (huecos)
        rnd = random.Random(9)
        ctx.set_operator(cairo.OPERATOR_DEST_OUT)
        for _ in range(140):
            ctx.arc(cx + rnd.uniform(-390, 390), cy + rnd.uniform(-95, 95), rnd.uniform(1.5, 5), 0, 2 * math.pi)
            ctx.set_source_rgba(0, 0, 0, rnd.uniform(0.3, 0.8))
            ctx.fill()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
        ctx.restore()
        # golpe: anillo
        d = lt - 1.15
        if 0 < d < 0.5:
            ctx.save()
            ctx.translate(540, 1165)
            ctx.scale(1, 0.4)
            ctx.arc(0, 0, 400 + d * 600, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(*GREEN[:3], 0.5 * (1 - d / 0.5))
            ctx.set_line_width(8)
            ctx.stroke()
    text(ctx, "pero no es una cura", 540, 1318, 46, DARK, F_XBOLD, alpha=lin(lt, 2.1, 2.5))
    # botón VE AL MÉDICO
    kb = pop(lt, 3.9, 0.5)
    if kb > 0:
        bp = 1 + 0.04 * math.sin(lt * 6) * lin(lt, 4.4, 4.6)
        tap = lin(lt, 5.75, 5.85) - lin(lt, 5.95, 6.15)
        bs = kb * bp * (1 - 0.06 * tap)
        cx, cy = 540, 1440
        ctx.save()
        scale_at(ctx, cx, cy, bs)
        radial_glow(ctx, cx, cy, 380, GREEN, 0.25 + 0.15 * math.sin(lt * 6))
        soft_shadow(ctx, cx - 350, cy - 78, 700, 156, 78, 0.3)
        rrect(ctx, cx - 350, cy - 78, 700, 156, 78)
        g = cairo.LinearGradient(0, cy - 78, 0, cy + 78)
        g.add_color_stop_rgb(0, *[min(1, c * 1.15) for c in GREEN[:3]])
        g.add_color_stop_rgb(1, *[c * 0.85 for c in GREEN[:3]])
        ctx.set_source(g)
        ctx.fill()
        # estetoscopio simple
        ctx.save()
        ctx.translate(cx - 262, cy - 6)
        ctx.set_source_rgb(1, 1, 1)
        ctx.set_line_width(8)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-22, -40); ctx.curve_to(-26, 0, -10, 18, 0, 18)
        ctx.curve_to(10, 18, 26, 0, 22, -40)
        ctx.stroke()
        ctx.move_to(0, 18); ctx.curve_to(0, 50, 34, 50, 34, 20)
        ctx.stroke()
        ctx.arc(34, 10, 13, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
        text(ctx, "VE AL MÉDICO", cx + 50, cy + 3, 64, WHITE, F_BLACK)
        ctx.restore()
        # mano / cursor que toca
        kc = lin(lt, 5.2, 5.8)
        if kc > 0:
            hx = mix(900, 720, eo3(kc))
            hy = mix(1650, 1480, eo3(kc)) + 12 * tap
            if tap > 0:
                ctx.arc(cx + 180, cy + 20, 30 + 60 * lin(lt, 5.85, 6.3), 0, 2 * math.pi)
                ctx.set_source_rgba(1, 1, 1, 0.7 * (1 - lin(lt, 5.85, 6.3)))
                ctx.set_line_width(6)
                ctx.stroke()
            draw_cursor(ctx, hx, hy, clamp(kc * 3))


def draw_cursor(ctx, x, y, a):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(1.6, 1.6)
    ctx.move_to(0, 0)
    ctx.line_to(0, 62)
    ctx.line_to(15, 48)
    ctx.line_to(26, 72)
    ctx.line_to(36, 67)
    ctx.line_to(25, 44)
    ctx.line_to(44, 44)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, a)
    ctx.fill_preserve()
    ctx.set_source_rgba(*DARK[:3], a)
    ctx.set_line_width(4)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    ctx.restore()


def scene7(ctx, A, lt, t):
    surf, lw, lh = A.logo
    k = eo3(lin(lt, 0.05, 0.9))
    s = mix(0.6, 1.0, k) * (1 + 0.03 * lt / 5.7)
    target_w = 860
    sc = target_w / lw * s
    cy = 980
    radial_glow(ctx, 540, cy - 120, 620, (1, 1, 1), 0.9 * k)
    radial_glow(ctx, 540, cy - 120, 460, TURQ, 0.18 * k)
    ctx.save()
    ctx.translate(540, cy + (1 - k) * 80)
    ctx.scale(sc, sc)
    ctx.translate(-lw / 2, -lh / 2)
    ctx.set_source_surface(surf, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint_with_alpha(clamp(k * 1.4))
    ctx.restore()
    # hojitas/partículas
    rnd = random.Random(21)
    for i in range(26):
        x0 = rnd.uniform(80, 1000)
        sp = rnd.uniform(40, 120)
        y0 = 1500 - ((lt * sp + rnd.uniform(0, 1200)) % 1200)
        r = rnd.uniform(5, 13)
        a = 0.55 * k * clamp((1500 - y0) / 200) * clamp((y0 - 300) / 200)
        radial_glow(ctx, x0 + math.sin(lt + i) * 20, y0, r * 3, rnd.choice([GREEN, TURQ]), a)
    kt = pop(lt, 0.4, 0.5)
    if kt > 0:
        ctx.save()
        scale_at(ctx, 540, 1560, kt)
        rrect(ctx, 540 - 230, 1560 - 50, 460, 100, 50)
        set_rgba(ctx, GREEN)
        ctx.fill()
        text(ctx, "¡SÍGUEME!", 540, 1562, 54, WHITE, F_BLACK)
        ctx.restore()
    text(ctx, "Un remedio sin ciencia es solo una creencia", 540, 1680, 34, DARK, F_XBOLD,
         alpha=lin(lt, 2.4, 2.9))


SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]


# ----------------------------------------------------------------------------- render de capa de escena
def camera(si, lt, L):
    p = clamp(lt / L)
    z = 1.0 + 0.075 * eio(p) + (0.0 if si != 0 else 0.03 * eio(p))
    px = 22 * math.sin(lt * 0.35 + si * 1.3)
    py = 14 * math.sin(lt * 0.27 + si * 2.1)
    return z, px, py


def render_scene(A, si, t, surf):
    ctx = cairo.Context(surf)
    t0 = BOUNDS[si]
    t1 = BOUNDS[si + 1] if si + 1 < len(BOUNDS) else DURATION
    lt = max(0.0, t - t0)
    z, px, py = camera(si, lt, t1 - t0)
    # fondo (paralaje lento, desenfocado)
    zb = 1 + (z - 1) * 0.35
    ctx.save()
    ctx.translate(W / 2 + px * 0.3, H / 2 + py * 0.3)
    ctx.scale(zb / 1.25, zb / 1.25)
    drift = t * 6
    ctx.translate(-A.bgw / 2 + math.sin(t * 0.07) * 30, -A.bgh / 2 - (drift % 1) * 0 + math.cos(t * 0.05) * 30)
    ctx.set_source_surface(A.bg, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    ctx.paint()
    ctx.restore()
    # bokeh medio
    zm = 1 + (z - 1) * 0.6
    for (x, y, r, col, a, sp, ph) in A.bokeh:
        yy = (y - t * sp) % (H + 200) - 100
        xx = x + math.sin(t * 0.3 + ph) * 30
        xx = W / 2 + (xx - W / 2) * zm + px * 0.6
        yy = H / 2 + (yy - H / 2) * zm + py * 0.6
        radial_glow(ctx, xx, yy, r * zm, col, a)
    # contenido principal (nítido) con push-in
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-W / 2 + px, -H / 2 + py)
    SCENES[si](ctx, A, lt, t)
    ctx.restore()
    # partículas desenfocadas en primer plano (paralaje rápido)
    zf = 1 + (z - 1) * 1.6
    for (x, y, r, col, a, sp, ph) in A.front:
        yy = (y + t * sp) % (H + 400) - 200
        xx = x + math.sin(t * 0.2 + ph) * 60
        xx = W / 2 + (xx - W / 2) * zf + px * 1.8
        yy = H / 2 + (yy - H / 2) * zf + py * 1.8
        radial_glow(ctx, xx, yy, r * zf, col, a)


def zoom_blur_paint(ctx, src, s0, s1, alpha, n=7):
    """Pinta src escalado desde s0 hasta s1 (promedio de n copias) => desenfoque de movimiento radial."""
    ctx.push_group()
    for i in range(n):
        s = s0 + (s1 - s0) * (i / max(1, n - 1))
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.scale(s, s)
        ctx.translate(-W / 2, -H / 2)
        ctx.set_source_surface(src, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
        ctx.paint_with_alpha(1.0 / (i + 1))
        ctx.restore()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def scene_index(t):
    si = 0
    for i, b in enumerate(BOUNDS):
        if t >= b:
            si = i
    return si


def draw_lens_fx(ctx, A, t):
    # rayos de luz cálida que cruzan la escena
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SCREEN)
    for i, (x0, ang, wd, sp, a) in enumerate([(-200, 0.42, 160, 22, 0.16), (250, 0.42, 90, 30, 0.12),
                                              (700, 0.42, 220, 16, 0.10), (1150, 0.42, 120, 26, 0.12)]):
        x = (x0 + t * sp) % 1700 - 300
        breathe = 0.6 + 0.4 * math.sin(t * 0.7 + i * 1.9)
        ctx.save()
        ctx.translate(x, -200)
        ctx.rotate(-ang)
        g = cairo.LinearGradient(-wd, 0, wd, 0)
        g.add_color_stop_rgba(0, *WARM, 0)
        g.add_color_stop_rgba(0.5, *WARM, a * breathe)
        g.add_color_stop_rgba(1, *WARM, 0)
        ctx.rectangle(-wd, 0, 2 * wd, 2600)
        ctx.set_source(g)
        ctx.fill()
        ctx.restore()
    ctx.restore()
    # resplandor cálido en esquina superior
    radial_glow(ctx, 120, 80, 700, WARM, 0.22)
    # viñeta
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.28, W / 2, H * 0.5, H * 0.72)
    g.add_color_stop_rgba(0, 0.05, 0.16, 0.1, 0)
    g.add_color_stop_rgba(1, 0.05, 0.16, 0.1, 0.30)
    ctx.set_source(g)
    ctx.paint()


def draw_flash(ctx, t):
    """Destello de luz de apertura y en el logo."""
    for tf, dur, strength in [(0.15, 0.9, 1.0), (43.32, 0.8, 0.8)]:
        d = t - tf
        if 0 <= d < dur:
            k = (1 - d / dur) ** 2 * strength
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_ADD)
            radial_glow(ctx, W / 2, 900, 900 * (0.6 + d), (1, 0.97, 0.88), 0.9 * k)
            # destello anamórfico
            ctx.save()
            ctx.translate(W / 2, 900)
            ctx.scale(1.0, 0.035)
            radial_glow(ctx, 0, 0, 1300, (1, 0.92, 0.75), 0.9 * k)
            ctx.restore()
            for i, (off, rr) in enumerate([(-0.35, 60), (0.25, 35), (0.6, 90)]):
                radial_glow(ctx, W / 2 + off * 700, 900 + off * 500, rr, TURQ, 0.35 * k)
            ctx.restore()
            ctx.set_source_rgba(1, 1, 1, 0.55 * k * (1 - min(1, d / 0.25)))
            ctx.paint()


def render_frame(A, fi, out, tmpA, tmpB):
    t = fi / FPS
    # ¿transición?
    trans = None
    for i, b in enumerate(BOUNDS[1:], start=1):
        if b - TR <= t < b + TR:
            trans = (i - 1, i, (t - (b - TR)) / (2 * TR))
    ctx = cairo.Context(out)
    if trans:
        a, b, p = trans
        for s in (tmpA, tmpB):
            c = cairo.Context(s)
            c.set_operator(cairo.OPERATOR_CLEAR)
            c.paint()
        render_scene(A, a, t, tmpA)
        render_scene(A, b, t, tmpB)
        pa = p
        ctx.set_source_rgb(*BG[:3])
        ctx.paint()
        # sale con zoom hacia dentro + desenfoque
        sA = 1 + 0.55 * pa ** 2
        zoom_blur_paint(ctx, tmpA, sA, sA * (1 + 0.16 * math.sin(math.pi * min(1, pa * 1.2))), 1.0)
        # entra desde zoom grande con desenfoque
        sB = 1 + 0.35 * (1 - eo3(pa))
        mixk = eio(lin(pa, 0.25, 0.75))
        zoom_blur_paint(ctx, tmpB, sB, sB * (1 + 0.16 * math.sin(math.pi * max(0, 1 - pa * 1.2 + 0.2) / 1.2)), mixk)
        # destello suave en el punto medio
        fl = 1 - abs(pa - 0.5) * 2
        ctx.set_source_rgba(1, 0.98, 0.92, 0.35 * fl ** 2)
        ctx.paint()
    else:
        render_scene(A, scene_index(t), t, out)
    draw_lens_fx(ctx, A, t)
    draw_flash(ctx, t)
    # HUD
    draw_progress(ctx, t)
    draw_meter_hud(ctx, A, t, fi)
    draw_subtitles(ctx, A, t)
    # grano de película
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.set_source_surface(A.grain[fi % len(A.grain)], 0, 0)
    ctx.paint_with_alpha(0.07)
    ctx.restore()
    out.flush()


# ----------------------------------------------------------------------------- workers
def worker(wid, f0, f1, logo, outdir):
    A = Assets(logo)
    out, tA, tB = new_surface(), new_surface(), new_surface()
    path = os.path.join(outdir, f"part_{wid:02d}.mkv")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-qp", "0",
           "-pix_fmt", "yuv444p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    stride = out.get_stride()
    for fi in range(f0, f1):
        render_frame(A, fi, out, tA, tB)
        buf = np.ndarray((H, stride // 4, 4), np.uint8, out.get_data())[:, :W]
        p.stdin.write(buf.tobytes())
        if wid == 0 and (fi - f0) % 24 == 0:
            print(f"  worker0 {fi - f0}/{f1 - f0}", flush=True)
    p.stdin.close()
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--logo", required=True)
    ap.add_argument("--cierre", required=True)
    ap.add_argument("--musica", default="", help="música de fondo (opcional), se mezcla bajo la voz")
    ap.add_argument("--musica-db", type=float, default=-17.0, help="volumen base de la música (dB)")
    ap.add_argument("--solo-mezcla", action="store_true", help="reutiliza work/main.mkv y solo rehace el montaje")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", default=os.path.join(HERE, "work"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--frames", default="", help="f0:f1 solo para pruebas")
    ap.add_argument("--stills", default="", help="lista de segundos para PNG de prueba")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)

    if a.stills:
        A = Assets(a.logo)
        out, tA, tB = new_surface(), new_surface(), new_surface()
        for s in a.stills.split(","):
            fi = int(round(float(s) * FPS))
            render_frame(A, fi, out, tA, tB)
            out.write_to_png(os.path.join(a.work, f"still_{float(s):05.2f}.png"))
        return

    total = int(round(DURATION * FPS))
    if a.solo_mezcla:
        return final_mix(a, os.path.join(a.work, "main.mkv"), total / FPS)
    if a.frames:
        f0, f1 = map(int, a.frames.split(":"))
    else:
        f0, f1 = 0, total
    n = a.jobs
    step = math.ceil((f1 - f0) / n)
    procs = []
    for i in range(n):
        s, e = f0 + i * step, min(f1, f0 + (i + 1) * step)
        if s >= e:
            continue
        pr = Process(target=worker, args=(i, s, e, a.logo, a.work))
        pr.start()
        procs.append((i, pr))
    for _, pr in procs:
        pr.join()
    lst = os.path.join(a.work, "parts.txt")
    with open(lst, "w") as f:
        for i, _ in procs:
            f.write(f"file 'part_{i:02d}.mkv'\n")
    main_mkv = os.path.join(a.work, "main.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    main_mkv], check=True)

    final_mix(a, main_mkv, (f1 - f0) / FPS)


def final_mix(a, main_mkv, dur_main):
# montaje final: animación + voz, cierre al final (fundido corto), H.264 High CRF 18, AAC 320k
    xf = 0.3
    off = dur_main - xf
    filt = (
        f"[0:v]fps={FPS},format=yuv444p,setsar=1[v0];"
        f"[2:v]fps={FPS},scale={W}:{H}:flags=lanczos,format=yuv444p,setsar=1[v1];"
        f"[v0][v1]xfade=transition=fade:duration={xf}:offset={off:.3f},"
        f"scale=out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p[v];"
        f"[1:a]aresample=48000,apad=whole_dur={off:.3f}[a0];"
        f"[2:a]aresample=48000,adelay={int(off * 1000)}:all=1[a1];"
        f"[a0][a1]amix=inputs=2:duration=longest:normalize=0,"
        f"aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
    )
    inputs = ["-i", main_mkv, "-i", a.audio, "-i", a.cierre]
    if a.musica:
        # voz -> sidechain: la música baja cuando Miguel habla y sube en las pausas;
        # entra en fundido y se desvanece justo antes del cierre (que trae su propio audio)
        fo = off - 1.8
        filt = filt.replace("[1:a]aresample=48000,apad", "[1:a]aresample=48000,asplit=2[vsc][vv];[vv]apad")
        filt = filt.replace("[a0][a1]amix=inputs=2", "[a0][a1][mus]amix=inputs=3")
        filt += (f";[3:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{off:.3f},"
                 f"volume={a.musica_db}dB,afade=t=in:d=1.2,afade=t=out:st={fo:.3f}:d=1.8[mraw];"
                 f"[vsc]aformat=channel_layouts=stereo,apad=whole_dur={off:.3f}[sc];"
                 f"[mraw][sc]sidechaincompress=threshold=0.03:ratio=4:attack=60:release=450:makeup=1[mus]")
        inputs += ["-i", a.musica]
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", *inputs,
                    "-filter_complex", filt, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
                    "-level", "4.2", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", a.out],
                   check=True)
    print("OK ->", a.out)


if __name__ == "__main__":
    main()
