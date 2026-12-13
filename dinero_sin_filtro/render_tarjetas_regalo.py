# -*- coding: utf-8 -*-
"""Dinero Sin Filtro - Las tarjetas de regalo.
Render 2D (Pillow + numpy) en paralelo -> ffmpeg. 1080x1920, 24 fps."""
import json, math, os, random, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
DUR = 55.0  # duracion de la narracion (54.99 s)

BG_DARK = (14, 15, 14)
BONE = (247, 245, 240)
BLACK = (17, 17, 17)
GREEN = (31, 163, 91)
GRAY = (138, 138, 138)
RED = (217, 59, 48)
WHITE = (245, 245, 240)

F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
F_MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"


@lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return x * x * (3 - 2 * x)


def back_out(x, s=1.7):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, x):
    return a + (b - a) * x


# ----------------------------------------------------------------- dibujo base
def text_img(txt, fnt, fill, stroke=0, stroke_fill=(0, 0, 0), spacing=6, align="center"):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    bb = d.multiline_textbbox((0, 0), txt, font=fnt, stroke_width=stroke, spacing=spacing, align=align)
    w, h = int(math.ceil(bb[2] - bb[0])) + 8, int(math.ceil(bb[3] - bb[1])) + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).multiline_text((4 - bb[0], 4 - bb[1]), txt, font=fnt, fill=fill, stroke_width=stroke,
                                      stroke_fill=stroke_fill, spacing=spacing, align=align)
    return im


def glow(im, radius=18, strength=1.6, color=None):
    """Glow neon: blur a baja resolucion + original encima."""
    w, h = im.size
    pad = radius * 3
    base = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    src = im
    if color is not None:
        src = Image.new("RGBA", im.size, color + (255,))
        src.putalpha(im.getchannel("A"))
    gsrc = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gsrc.paste(src, (pad, pad), src)
    base.paste(im, (pad, pad), im)
    small = gsrc.resize((max(1, base.width // 4), max(1, base.height // 4)), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(radius / 4))
    g = small.resize(gsrc.size, Image.BILINEAR)
    if strength != 1:
        a = np.asarray(g.getchannel("A"), dtype=np.float32) * strength
        g.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    out = Image.new("RGBA", base.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(base)
    return out


def paste(canvas, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if im is None or alpha <= 0.003 or scale <= 0.003:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    x, y = int(round(cx - im.width / 2)), int(round(cy - im.height / 2))
    canvas.alpha_composite(im, (x, y)) if x >= 0 and y >= 0 and x + im.width <= canvas.width and y + im.height <= canvas.height \
        else safe_composite(canvas, im, x, y)


def safe_composite(canvas, im, x, y):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(canvas.width, x + im.width), min(canvas.height, y + im.height)
    if x1 <= x0 or y1 <= y0:
        return
    crop = im.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    canvas.alpha_composite(crop, (x0, y0))


def vgrad(w, h, c1, c2):
    a = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = np.array(c1, np.float32) * (1 - a) + np.array(c2, np.float32) * a
    arr = np.broadcast_to(arr, (h, w, 3))
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def rounded_mask(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


# ----------------------------------------------------------------- objetos
@lru_cache(None)
def logo(size=512):
    ss = 4
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = int(S * 0.06)
    d.ellipse((m, m, S - m, S - m), fill=BLACK + (255,))
    f = font(F_BLACK, int(S * 0.56))
    bb = d.textbbox((0, 0), "$", font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((S - tw) / 2 - bb[0], (S - th) / 2 - bb[1]), "$", font=f, fill=(255, 255, 255, 255))
    r = S * 0.075
    cx, cy = S * 0.80, S * 0.20
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN + (255,))
    return im.resize((size, size), Image.LANCZOS)


CARD_W, CARD_H = 640, 404


@lru_cache(None)
def card_front(amount="$50", state="normal"):
    """Tarjeta de regalo generica con lazo verde. state: normal | empty | green"""
    w, h = CARD_W, CARD_H
    body = vgrad(w, h, (36, 40, 38), (16, 18, 17)).convert("RGBA")
    d = ImageDraw.Draw(body)
    # brillo diagonal
    sheen = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sheen).polygon([(w * 0.05, 0), (w * 0.38, 0), (w * 0.10, h), (-w * 0.2, h)], fill=38)
    sheen = sheen.filter(ImageFilter.GaussianBlur(18))
    body = Image.composite(Image.new("RGBA", (w, h), (255, 255, 255, 255)), body, sheen)
    d = ImageDraw.Draw(body)
    # cinta
    rx = int(w * 0.70)
    gcol = GREEN if state != "empty" else (70, 76, 72)
    dark = tuple(int(c * 0.65) for c in gcol)
    d.rectangle((rx - 26, 0, rx + 26, h), fill=gcol)
    d.rectangle((rx - 26, 0, rx - 20, h), fill=dark)
    d.rectangle((rx + 20, 0, rx + 26, h), fill=dark)
    ry = int(h * 0.40)
    d.rectangle((0, ry - 22, w, ry + 22), fill=gcol)
    d.rectangle((0, ry + 17, w, ry + 22), fill=dark)
    # texto
    tc = (235, 235, 230) if state != "empty" else (120, 120, 118)
    d.text((34, 30), "TARJETA DE REGALO", font=font(F_XB, 30), fill=tc)
    d.text((34, 70), "REGALO", font=font(F_BOLD, 22), fill=GRAY)
    am_col = {"normal": (245, 245, 240), "empty": (110, 110, 108), "green": GREEN, "red": RED}[state]
    d.text((34, h - 128), amount, font=font(F_MONO, 92), fill=am_col)
    for i in range(4):
        d.text((w - 210 + i * 46, h - 54), "••••"[i], font=font(F_BOLD, 26), fill=GRAY)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.paste(body, (0, 0), rounded_mask(w, h, 34))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, w - 2, h - 2), 34, outline=(60, 66, 62), width=3)
    # lazo
    bow = Image.new("RGBA", (260 * 3, 200 * 3), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bow)
    cx, cy = 130 * 3, 100 * 3
    light = tuple(min(255, int(c * 1.25)) for c in gcol)
    for sgn in (-1, 1):
        loop = Image.new("RGBA", bow.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(loop)
        ld.ellipse((cx - 95 * 3, cy - 42 * 3, cx + 5 * 3, cy + 42 * 3), fill=gcol + (255,), outline=dark + (255,), width=12)
        ld.ellipse((cx - 70 * 3, cy - 20 * 3, cx - 15 * 3, cy + 20 * 3), fill=dark + (255,))
        loop = loop.rotate(-22, Image.BICUBIC, center=(cx, cy))
        if sgn > 0:
            loop = loop.transpose(Image.FLIP_LEFT_RIGHT)
        bow.alpha_composite(loop)
    bd = ImageDraw.Draw(bow)
    bd.polygon([(cx - 10 * 3, cy), (cx - 60 * 3, cy + 95 * 3), (cx - 30 * 3, cy + 88 * 3)], fill=gcol)
    bd.polygon([(cx + 10 * 3, cy), (cx + 60 * 3, cy + 95 * 3), (cx + 30 * 3, cy + 88 * 3)], fill=dark)
    bd.ellipse((cx - 26 * 3, cy - 24 * 3, cx + 26 * 3, cy + 24 * 3), fill=light, outline=dark, width=10)
    bow = bow.resize((260, 200), Image.LANCZOS)
    im.alpha_composite(bow, (rx - 130, ry - 100))
    if state == "empty":
        a = np.asarray(im.getchannel("A"), np.float32) * 0.85
        im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


@lru_cache(None)
def card_back():
    w, h = CARD_W, CARD_H
    body = vgrad(w, h, (30, 33, 31), (14, 16, 15)).convert("RGBA")
    d = ImageDraw.Draw(body)
    d.rectangle((0, 50, w, 120), fill=(5, 5, 5))
    d.rectangle((34, 160, w - 200, 210), fill=(220, 220, 215))
    for i in range(46):
        x = 40 + i * 8
        if (i * 7) % 5 != 0:
            d.rectangle((x, 250, x + (3 if i % 3 else 5), 320), fill=(200, 200, 195))
    d.text((34, h - 70), "SALDO NO REEMBOLSABLE", font=font(F_BOLD, 22), fill=GRAY)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.paste(body, (0, 0), rounded_mask(w, h, 34))
    ImageDraw.Draw(im).rounded_rectangle((1, 1, w - 2, h - 2), 34, outline=(60, 66, 62), width=3)
    ImageDraw.Draw(im).rectangle((int(w * 0.70) - 26, 0, int(w * 0.70) + 26, 50), fill=GREEN)
    return im


def spun_card(angle, amount="$50", state="normal", scale=1.0):
    c = math.cos(angle)
    face = card_front(amount, state) if c >= 0 else card_back()
    sx = max(0.02, abs(c))
    w = max(2, int(CARD_W * sx * scale))
    h = int(CARD_H * scale * (1 - 0.06 * (1 - sx)))
    im = face.resize((w, h), Image.BICUBIC)
    if sx < 0.98:  # sombreado lateral para dar volumen
        shade = Image.new("RGBA", im.size, (0, 0, 0, int(120 * (1 - sx))))
        shade.putalpha(ImageChops.multiply(shade.getchannel("A"), im.getchannel("A")))
        im.alpha_composite(shade)
    return im


@lru_cache(None)
def padlock(closed_amt_q=0):
    """closed_amt_q: 0..20 (cuantizado); 20 = cerrado"""
    k = closed_amt_q / 20.0
    ss = 2
    w, h = 340, 470
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (255, 80, 66, 255)
    bx0, by0, bx1, by1 = 30, 210, 310, 450
    lift = (1 - k) * 80
    # arco
    sw = 22
    ax0, ax1 = 80, 260
    top = 40 - lift
    d.arc(((ax0) * ss, top * ss, ax1 * ss, (top + 200) * ss), 180, 360, fill=col, width=sw * ss)
    d.line((ax1 * ss, (top + 100) * ss, ax1 * ss, (by0 + 10) * ss), fill=col, width=sw * ss)
    left_end = by0 + 10 - lift * 0.0
    d.line((ax0 * ss, (top + 100) * ss, ax0 * ss, (min(left_end, top + 100 + 120 + lift * 0.2)) * ss), fill=col, width=sw * ss)
    # cuerpo
    d.rounded_rectangle((bx0 * ss, by0 * ss, bx1 * ss, by1 * ss), 34 * ss, fill=(40, 8, 6, 230), outline=col, width=18 * ss)
    cx = (bx0 + bx1) / 2
    d.ellipse(((cx - 26) * ss, 290 * ss, (cx + 26) * ss, 342 * ss), fill=col)
    d.polygon([((cx - 14) * ss, 330 * ss), ((cx + 14) * ss, 330 * ss), ((cx + 8) * ss, 396 * ss), ((cx - 8) * ss, 396 * ss)], fill=col)
    im = im.resize((w, h), Image.LANCZOS)
    return glow(im, 30, 1.8, color=RED)


@lru_cache(None)
def wallet():
    w, h = 330, 240
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 30, w, h), 30, fill=(48, 52, 50), outline=(80, 86, 82), width=4)
    d.rounded_rectangle((14, 0, w - 40, 70), 14, fill=GREEN, outline=(20, 110, 60), width=3)  # billetes asomando
    d.text((30, 10), "$", font=font(F_BLACK, 44), fill=(15, 80, 45))
    d.rounded_rectangle((0, 70, w, h), 30, fill=(56, 60, 58), outline=(90, 96, 92), width=4)
    for x in range(20, w - 20, 16):
        d.line((x, 86, x + 8, 86), fill=(100, 106, 102), width=3)
    d.rounded_rectangle((w - 110, 120, w + 6, 190), 20, fill=(40, 44, 42), outline=(100, 106, 102), width=4)
    d.ellipse((w - 70, 140, w - 40, 170), fill=GRAY)
    return im


@lru_cache(None)
def bill():
    w, h = 170, 84
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 8, fill=GREEN, outline=(18, 100, 55), width=4)
    d.ellipse((w / 2 - 28, h / 2 - 28, w / 2 + 28, h / 2 + 28), outline=(18, 100, 55), width=4)
    f = font(F_BLACK, 40)
    d.text((w / 2, h / 2), "$", font=f, fill=(12, 70, 40), anchor="mm")
    return im


def register(display_val, drawer_open=0.0):
    w, h = 470, 520
    im = Image.new("RGBA", (w, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # pantalla
    d.polygon([(120, 0), (350, 0), (370, 130), (100, 130)], fill=(30, 33, 31), outline=(90, 96, 92))
    d.rectangle((140, 24, 330, 100), fill=(6, 20, 12))
    txt = "$%d" % display_val
    d.text((235, 62), txt, font=font(F_MONO, 50), fill=GREEN, anchor="mm")
    # cuerpo
    d.polygon([(40, 140), (430, 140), (470, 380), (0, 380)], fill=(52, 56, 54), outline=(96, 102, 98))
    for r in range(3):
        for c in range(4):
            x = 110 + c * 66 + r * 6
            y = 180 + r * 58
            d.rounded_rectangle((x, y, x + 50, y + 40), 8, fill=(30, 33, 31), outline=(110, 116, 112), width=2)
    d.rectangle((0, 380, w, 520), fill=(40, 44, 42), outline=(96, 102, 98), width=3)
    off = int(drawer_open * 60)
    d.rectangle((30, 430 + off, w - 30, 500 + off), fill=(60, 64, 62), outline=(120, 126, 122), width=3)
    d.rounded_rectangle((w / 2 - 50, 455 + off, w / 2 + 50, 470 + off), 6, fill=GRAY)
    if off > 4:
        d.rectangle((30, 430, w - 30, 430 + off), fill=(8, 30, 18))
        for i in range(5):
            d.rectangle((50 + i * 80, 432, 110 + i * 80, 430 + off - 2), fill=GREEN)
    return im


def drawer(open_amt, light=False, w=760, h=470):
    """Comoda vista frontal; open_amt 0..1 (cajon superior)."""
    im = Image.new("RGBA", (w, h + 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body = (44, 47, 45) if not light else (205, 200, 190)
    edge = (90, 96, 92) if not light else (150, 145, 135)
    front = (58, 62, 60) if not light else (225, 220, 210)
    top_y = 60
    d.rectangle((0, top_y, w, top_y + h), fill=body, outline=edge, width=4)
    d.rectangle((-0, top_y - 24, w, top_y), fill=edge)
    for i in range(1, 3):
        y = top_y + 30 + i * 140
        d.rectangle((40, y, w - 40, y + 120), fill=front, outline=edge, width=3)
        d.rounded_rectangle((w / 2 - 60, y + 52, w / 2 + 60, y + 66), 7, fill=GRAY)
    y = top_y + 30
    if open_amt > 0.01:
        k = open_amt
        d.rectangle((40, y, w - 40, y + 120), fill=(6, 7, 6) if not light else (60, 58, 54))
        # interior (perspectiva): el frente baja y crece
        fy = y + 120 * k * 0.55
        grow = 30 * k
        d.polygon([(40, y), (w - 40, y), (w - 40 + grow, fy), (40 - grow, fy)], fill=(22, 24, 23) if not light else (120, 115, 105))
        d.rectangle((40 - grow, fy, w - 40 + grow, fy + 120 + 10 * k), fill=front, outline=edge, width=3)
        d.rounded_rectangle((w / 2 - 60, fy + 52, w / 2 + 60, fy + 66), 7, fill=GRAY)
    else:
        d.rectangle((40, y, w - 40, y + 120), fill=front, outline=edge, width=3)
        d.rounded_rectangle((w / 2 - 60, y + 52, w / 2 + 60, y + 66), 7, fill=GRAY)
    return im


def storefront(closed_k, lights):
    w, h = 900, 980
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 120, w, h), fill=(38, 41, 39), outline=(80, 86, 82), width=4)
    d.rectangle((0, 0, w, 130), fill=(26, 28, 27), outline=(80, 86, 82), width=4)
    d.text((w / 2, 66), "TIENDA", font=font(F_BLACK, 76), fill=(200, 200, 195), anchor="mm")
    # toldo
    for i in range(10):
        x0 = i * 90
        col = GREEN if i % 2 == 0 else (30, 33, 31)
        if lights < 0.5:
            col = tuple(int(c * 0.55) for c in col)
        d.polygon([(x0, 140), (x0 + 90, 140), (x0 + 96, 250), (x0 - 6, 250)], fill=col)
        d.chord((x0 - 6, 220, x0 + 96, 280), 0, 180, fill=col)
    # vitrina
    wl = (int(lerp(18, 120, lights)), int(lerp(22, 150, lights)), int(lerp(20, 120, lights)))
    d.rectangle((60, 330, 480, 760), fill=wl, outline=(110, 116, 112), width=8)
    d.line((270, 330, 270, 760), fill=(110, 116, 112), width=6)
    if lights > 0.3:
        for i in range(3):
            d.rounded_rectangle((90 + i * 120, 600, 170 + i * 120, 660), 8, fill=(60, 66, 62))
    # puerta
    d.rectangle((560, 330, 840, h - 10), fill=(24, 26, 25), outline=(110, 116, 112), width=8)
    d.rectangle((590, 370, 810, 640), fill=wl)
    d.ellipse((800, 660, 822, 682), fill=GRAY)
    return im


@lru_cache(None)
def sign_img(closed):
    txt, col = ("CERRADO", RED) if closed else ("ABIERTO", GREEN)
    w, h = 300, 120
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w - 4, h - 4), 18, fill=(12, 12, 12), outline=col, width=8)
    d.text((w / 2, h / 2), txt, font=font(F_BLACK, 52), fill=col, anchor="mm")
    return glow(im, 22, 1.5, color=col)


@lru_cache(None)
def stamp(txt, size=96, rot=-8):
    f = font(F_BLACK, size)
    t = text_img(txt, f, RED + (255,))
    w, h = t.width + 70, t.height + 50
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, w - 6, h - 6), 16, outline=RED + (255,), width=12)
    im.alpha_composite(t, (35, 25))
    # textura gastada de sello
    rng = np.random.default_rng(7)
    a = np.asarray(im.getchannel("A"), np.float32)
    holes = rng.random(a.shape) < 0.07
    a[holes] *= 0.25
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    im = glow(im, 26, 1.3, color=RED)
    return im.rotate(rot, Image.BICUBIC, expand=True)


@lru_cache(None)
def neon_text(txt, size, color, fnt=F_BLACK):
    t = text_img(txt, font(fnt, size), color + (255,), spacing=10)
    return glow(t, 34, 2.0, color=color)


@lru_cache(None)
def mono_text(txt, size, color):
    return text_img(txt, font(F_MONO, size), color + (255,))


@lru_cache(None)
def arrow_up(color=RED):
    w, h = 220, 420
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(w / 2, 0), (w, 160), (w * 0.66, 160), (w * 0.66, h), (w * 0.34, h), (w * 0.34, 160), (0, 160)],
              fill=color + (255,))
    return glow(im, 36, 2.0, color=color)


@lru_cache(None)
def comment_icon(col=GREEN):
    w, h = 300, 260
    ss = 3
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10 * ss, 10 * ss, 290 * ss, 200 * ss), 60 * ss, outline=col + (255,), width=16 * ss)
    d.polygon([(70 * ss, 186 * ss), (130 * ss, 192 * ss), (60 * ss, 255 * ss)], fill=col + (255,))
    im = im.resize((w, h), Image.LANCZOS)
    return glow(im, 26, 1.4, color=col)


@lru_cache(None)
def magnifier():
    w, h = 330, 330
    ss = 3
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line((200 * ss, 200 * ss, 310 * ss, 310 * ss), fill=(40, 40, 40, 255), width=38 * ss)
    d.ellipse((20 * ss, 20 * ss, 230 * ss, 230 * ss), outline=(30, 30, 30, 255), width=20 * ss)
    return im.resize((w, h), Image.LANCZOS)


@lru_cache(None)
def advice_card(txt, icon="check"):
    w, h = 900, 230
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((34, 40, w + 30, h + 40), 30, fill=(0, 0, 0, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 26, w + 30, h + 26), 30, fill=(255, 255, 255, 255), outline=(225, 220, 210), width=3)
    d.rounded_rectangle((30, 26, 52, h + 26), 10, fill=GREEN)
    cx, cy = 130, 26 + h / 2
    d.ellipse((cx - 52, cy - 52, cx + 52, cy + 52), fill=GREEN)
    d.line((cx - 24, cy + 2, cx - 6, cy + 22, cx + 28, cy - 20), fill=(255, 255, 255), width=14, joint="curve")
    t = text_img(txt, font(F_BLACK, 66), BLACK + (255,), spacing=8, align="left")
    im.alpha_composite(t, (210, int(26 + h / 2 - t.height / 2)))
    return im


# ----------------------------------------------------------------- fondo / FX
RNG = np.random.default_rng(1234)


@lru_cache(None)
def bg_dark():
    w, h = int(W * 1.25), int(H * 1.25)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.55, h * 0.38
    r = np.sqrt(((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2)
    g = np.exp(-(r / 0.38) ** 2)
    arr = np.zeros((h, w, 3), np.float32)
    arr[:] = BG_DARK
    arr += g[..., None] * np.array([6, 34, 18], np.float32)
    # sutil reticula tipo Bloomberg
    grid = ((xx.astype(int) % 90) < 2) | ((yy.astype(int) % 90) < 2)
    arr += grid[..., None] * np.array([4, 10, 6], np.float32) * (0.4 + g[..., None])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    return im.convert("RGBA")


@lru_cache(None)
def bg_light():
    w, h = int(W * 1.25), int(H * 1.25)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w * 0.5) / w) ** 2 + ((yy - h * 0.35) / h) ** 2)
    arr = np.zeros((h, w, 3), np.float32)
    arr[:] = BONE
    arr -= (r[..., None] * 26)
    grid = ((xx.astype(int) % 90) < 2) | ((yy.astype(int) % 90) < 2)
    arr -= grid[..., None] * 7
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    return im.convert("RGBA")


@lru_cache(None)
def bokeh_sprite(r, col, a):
    s = int(r * 4)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=col + (a,))
    return im.filter(ImageFilter.GaussianBlur(r * 0.35))


BOKEH = [(RNG.random() * W, RNG.random() * H, int(RNG.integers(10, 34)), RNG.random() * 6.28, RNG.random() * 0.6 + 0.2)
         for _ in range(26)]
DUST = [(RNG.random() * W, RNG.random() * H, int(RNG.integers(2, 6)), RNG.random() * 6.28, RNG.random() * 1.0 + 0.4)
        for _ in range(60)]


def draw_bokeh(c, t, light, cam):
    col = GREEN if not light else (200, 190, 170)
    for x, y, r, ph, sp in BOKEH:
        xx = (x + math.sin(t * 0.3 * sp + ph) * 40 - cam[0] * 0.4) % (W + 80) - 40
        yy = (y - t * 14 * sp - cam[1] * 0.4) % (H + 80) - 40
        a = int(40 + 30 * math.sin(t * sp + ph)) if not light else 50
        paste(c, bokeh_sprite(r, col, max(10, a)), xx, yy)


def draw_fg_dust(c, t, light, cam):
    col = (190, 230, 205) if not light else (120, 110, 95)
    for x, y, r, ph, sp in DUST:
        xx = (x + math.sin(t * 0.7 * sp + ph) * 30 - cam[0] * 1.6) % W
        yy = (y - t * 30 * sp - cam[1] * 1.6) % H
        paste(c, bokeh_sprite(r, col, 110 if not light else 70), xx, yy)


@lru_cache(None)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    v = 1 - np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * 0.72
    return v[..., None].astype(np.float32)


@lru_cache(None)
def beam():
    w, h = W // 2, H // 2
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).polygon([(w * 0.05, -10), (w * 0.32, -10), (w * 1.05, h * 0.95), (w * 0.55, h * 1.05)], fill=70)
    im = im.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
    a = np.asarray(im, np.float32)[..., None] / 255.0
    return a * np.array([60, 200, 120], np.float32)


GRAIN = [np.repeat(np.repeat(np.random.default_rng(i).normal(0, 7.5, (H // 2, W // 2, 1)).astype(np.float32), 2, 0), 2, 1)
         for i in range(6)]


@lru_cache(None)
def leak_sprite():
    s = 900
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2)
    a = np.clip(1 - r, 0, 1) ** 2
    return a


def post(arr, t, light, freeze=0.0, flash=0.0):
    """arr float32 HxWx3."""
    if not light:
        k = 0.55 + 0.25 * math.sin(t * 0.8)
        arr += beam() * k
        # light leaks verdes en los bordes
        L = leak_sprite()
        s = L.shape[0]
        for i, (bx, by) in enumerate(((0.0, 0.15), (1.0, 0.7))):
            cx = int(bx * W + math.sin(t * 0.5 + i * 2) * 140)
            cy = int(by * H + math.cos(t * 0.37 + i) * 260)
            x0, y0 = cx - s // 2, cy - s // 2
            xa, ya = max(0, x0), max(0, y0)
            xb, yb = min(W, x0 + s), min(H, y0 + s)
            if xb > xa and yb > ya:
                inten = 0.5 + 0.5 * math.sin(t * 0.9 + i * 1.7)
                arr[ya:yb, xa:xb] += L[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.array([20, 90, 45], np.float32) * inten
    if freeze > 0:
        lum = arr.mean(axis=2, keepdims=True)
        arr = arr * (1 - 0.2 * freeze) + lum * 0.2 * freeze
    arr *= vignette() if not light else (0.35 + 0.65 * vignette())
    arr += GRAIN[int(t * FPS) % len(GRAIN)] * (1.0 if not light else 0.6)
    if flash > 0:
        arr = arr * (1 - flash) + 255 * flash
    return arr


# ----------------------------------------------------------------- subtitulos
SCRIPT = ("¿Vas a regalar una tarjeta de regalo esta Navidad? Millones de dólares en esas tarjetas nunca se usan... "
          "y adivina quién se queda con ese dinero. La tienda. Tú pagas hoy, la tienda cobra hoy... y si la tarjeta no "
          "se usa, ese dinero se queda con ellos. Mira. Te regalan una tarjeta de 50 dólares. Compras algo de 43. Te "
          "quedan 7 dólares... y esa tarjeta se queda en una gaveta para siempre. Ahora multiplica eso por millones de "
          "personas. Cada Navidad, los saldos que nadie usa suman miles de millones de dólares. Y hay algo más: si la "
          "tienda cierra, o la tarjeta se pierde, ese dinero puede desaparecer contigo. Si vas a regalar una, que sea de "
          "un lugar donde esa persona compra siempre. Y si tú tienes tarjetas guardadas, búscalas hoy y gástalas hasta el "
          "último centavo. ¿Tú tienes una tarjeta de regalo olvidada en la casa? Te leo en los comentarios. Sígueme en "
          "Dinero Sin Filtro. Porque el dinero que no entiendes... termina controlándote a ti.")


def build_words():
    wj = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))
    toks = SCRIPT.split()
    assert len(toks) == len(wj), (len(toks), len(wj))
    out = []
    for i, (tok, w) in enumerate(zip(toks, wj)):
        out.append(dict(text=tok, s=w[0], e=w[1], i=i))
    return out


WORDS = build_words()

RED_WORDS = {"nunca", "usan...", "tienda.", "ellos.", "gaveta", "siempre.", "miles", "millones", "cierra,", "pierde,",
             "desaparecer", "olvidada"}
GREEN_WORDS = {"Navidad?", "regalo", "50", "43.", "7", "búscalas", "gástalas", "último", "centavo.", "Dinero", "Sin",
               "Filtro.", "comentarios.", "compra", "siempre.", "Navidad,", "entiendes..."}


def word_color(wd):
    t, i = wd["text"], wd["i"]
    # contexto: "siempre." de la gaveta es rojo; el de "compra siempre" verde
    if t == "siempre.":
        return RED if wd["s"] < 30 else GREEN
    if t in ("millones",) and not (29 < wd["s"] < 31.5):
        return None
    if t in RED_WORDS:
        return RED
    if t in GREEN_WORDS:
        return GREEN
    if t == "tienda" and 10 < wd["s"] < 11.5:
        return RED
    return None


def build_chunks():
    chunks, cur = [], []
    for wd in WORDS:
        cur.append(wd)
        end = wd["text"][-1] in ".?,:!" or wd["text"].endswith("...")
        nxt_gap = 0
        if wd["i"] + 1 < len(WORDS):
            nxt_gap = WORDS[wd["i"] + 1]["s"] - wd["e"]
        if len(cur) >= 4 or (end and len(cur) >= 2) or nxt_gap > 0.45 or (end and wd["text"][-1] in ".?"):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    res = []
    for k, ch in enumerate(chunks):
        s = ch[0]["s"] - 0.08
        e = chunks[k + 1][0]["s"] - 0.08 if k + 1 < len(chunks) else DUR
        e = min(e, ch[-1]["e"] + 0.9)
        res.append((s, e, ch))
    return res


CHUNKS = build_chunks()


@lru_cache(None)
def sub_word(txt, color, light):
    f = font(F_BLACK, 74)
    fill = (color or ((255, 255, 255) if not light else BLACK)) + (255,)
    stroke_fill = (0, 0, 0) if not light else (255, 255, 255)
    return text_img(txt.upper(), f, fill, stroke=7 if not light else 6, stroke_fill=stroke_fill)


def draw_subs(c, t, light):
    for s, e, ch in CHUNKS:
        if s <= t < e:
            break
    else:
        return
    imgs = [(sub_word(wd["text"], word_color(wd), light), wd) for wd in ch]
    space = 20
    maxw = 980
    lines, cur, cw = [], [], 0
    for im, wd in imgs:
        if cur and cw + space + im.width > maxw:
            lines.append((cur, cw))
            cur, cw = [], 0
        cw += (space if cur else 0) + im.width
        cur.append((im, wd))
    lines.append((cur, cw))
    appear = ease_out(prog(t, s, s + 0.12))
    y = 250 + (1 - appear) * 24
    lh = 92
    for line, lw in lines:
        x = (W - lw) / 2
        for im, wd in line:
            active = wd["s"] - 0.05 <= t < wd["e"] + 0.05
            sc = 1.0 + (0.08 * (1 - prog(t, wd["s"], wd["s"] + 0.18)) if active else 0)
            a = 1.0 if t >= wd["s"] - 0.05 else 0.55
            paste(c, im, x + im.width / 2, y + lh / 2, scale=sc, alpha=a * appear)
            x += im.width + space
        y += lh


# ----------------------------------------------------------------- escenas
SCENES = [  # nombre, inicio, fin, claro?
    ("gancho", 0.0, 8.6, False),
    ("trampa", 8.6, 15.5, False),
    ("ejemplo", 15.5, 24.42, False),
    ("cifra", 24.42, 31.5, False),
    ("mas", 31.5, 37.3, False),
    ("consejo", 37.3, 46.05, True),
    ("pregunta", 46.05, 49.9, False),
    ("cierre", 49.9, DUR, False),
]
FREEZES = [(8.68, 9.3), (14.4, 15.4), (30.9, 31.45), (33.06, 33.6)]
PUNCH = [0.0, 7.22, 8.68, 14.4, 30.3, 30.9, 33.06, 46.15]


def scene_at(t):
    for sc in SCENES:
        if sc[1] <= t < sc[2]:
            return sc
    return SCENES[-1]


def camera(t, sc):
    """Movimiento de camara continuo (zoom lento + deriva) con 'congelado' en freezes."""
    name, a, b, _ = sc
    tt = t
    for fa, fb in FREEZES:
        if fa <= t < fb:
            tt = fa
    p = (tt - a) / (b - a)
    zoom = 1.0 + 0.05 * p
    dx = math.sin(tt * 0.45) * 18
    dy = math.cos(tt * 0.33) * 14 - p * 20
    for pt in PUNCH:
        if pt <= t < pt + 0.35:
            zoom += 0.06 * (1 - (t - pt) / 0.35) ** 2
    return zoom, dx, dy


def apply_cam(layer, zoom, dx, dy, depth):
    """Transforma una capa con zoom/traslacion proporcional a la profundidad (paralaje)."""
    z = 1 + (zoom - 1) * depth
    if abs(z - 1) < 1e-3 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return layer
    cx, cy = W / 2, H / 2
    a = 1 / z
    return layer.transform((W, H), Image.AFFINE,
                           (a, 0, cx - a * (cx + dx * depth), 0, a, cy - a * (cy + dy * depth)), Image.BICUBIC)


def s_gancho(c, t):
    # tarjeta girando en el aire
    spin_speed = 2.6 * (1 - 0.75 * prog(t, 5.5, 7.2))
    ang = t * spin_speed + 0.3
    if t > 7.2:
        ang = round(ang / (2 * math.pi)) * 2 * math.pi + (ang - round(ang / (2 * math.pi)) * 2 * math.pi) * (1 - prog(t, 7.2, 7.8))
    bob = math.sin(t * 2.1) * 22
    cy = 1080 + bob
    entry = back_out(prog(t, 0.0, 0.6))
    sc = 1.15 * (0.4 + 0.6 * entry)
    tilt = math.sin(t * 1.3) * 7
    card = spun_card(ang, "$50", "normal", sc)
    # sombra en el piso
    sh = Image.new("RGBA", (500, 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((0, 0, 500, 80), fill=(0, 0, 0, 120))
    paste(c, sh.filter(ImageFilter.GaussianBlur(14)), W / 2, 1500, scale=0.8 + 0.1 * math.sin(t * 2.1))
    paste(c, card, W / 2, cy, rot=tilt)
    # dinero "flotando" (millones de dolares)
    if t > 2.8:
        k = prog(t, 2.8, 3.4)
        for i in range(6):
            ph = i * 1.1
            x = W / 2 + math.cos(t * 0.8 + ph) * (300 + i * 18)
            y = cy + math.sin(t * 0.8 + ph) * 330
            paste(c, bill(), x, y, scale=0.55, rot=math.degrees(t + ph) % 360, alpha=k * 0.85 * (1 - prog(t, 6.0, 6.8)))
    # candado
    if t > 6.25:
        k = ease_out(prog(t, 6.25, 6.85))
        y = lerp(-300, cy - 40, k)
        closed = prog(t, 6.9, 7.22)
        lk = padlock(int(round(closed * 20)))
        paste(c, lk, W / 2, y, scale=1.15)


def s_trampa(c, t):
    k_in = ease_out(prog(t, 8.6, 9.2))
    wx, wy = 250, 1000
    rx, ry = 790, 950
    paste(c, wallet(), wx - (1 - k_in) * 400, wy, scale=1.0)
    # billetes volando de la billetera a la caja
    n_bills = 0
    for i in range(14):
        st = 9.75 + i * 0.17
        p = prog(t, st, st + 0.7)
        if t >= st + 0.7:
            n_bills += 1
        if 0 < p < 1:
            e = ease_in_out(p)
            x = lerp(wx + 40, rx, e)
            y = lerp(wy - 60, ry - 40, e) - math.sin(e * math.pi) * 330
            paste(c, bill(), x, y, scale=0.75 - 0.25 * e, rot=(1 - e) * 40 - 20 + i * 7)
    val = int(round(lerp(0, 50, min(1, n_bills / 14.0))))
    drawer_open = prog(t, 11.1, 11.4) * (1 - prog(t, 12.0, 12.4))
    reg = register(val, drawer_open)
    paste(c, reg, rx + (1 - k_in) * 400, ry + 60, scale=0.95)
    # tarjeta al lado, se queda vacia
    emp = prog(t, 12.4, 13.2)
    am = "$50" if emp < 0.5 else "$0"
    st = "normal" if emp < 0.5 else "empty"
    card = card_front(am, st)
    paste(c, card, W / 2 - 40, 1530 + (1 - k_in) * 300, scale=0.72, rot=4 - 2 * emp, alpha=1 - 0.35 * emp)
    if emp > 0.5:
        lab = mono_text("SALDO SIN USAR", 34, GRAY)
        paste(c, lab, W / 2 - 40, 1720, alpha=prog(t, 12.8, 13.2))
    # sello LA TIENDA GANA
    if t > 14.4:
        k = prog(t, 14.4, 14.6)
        sc = lerp(2.4, 1.0, ease_out(k))
        shake = (1 - prog(t, 14.55, 14.9)) * 14
        paste(c, stamp("LA TIENDA GANA", 104), W / 2 + random.uniform(-shake, shake), 1290 + random.uniform(-shake, shake),
              scale=sc, alpha=k)


def s_ejemplo(c, t):
    # tarjeta llega
    kin = back_out(prog(t, 15.6, 16.4))
    fall = prog(t, 22.0, 22.75)
    phase_dr = prog(t, 21.3, 21.9)
    amount = "$50" if t < 21.0 else "$7"
    state = "normal" if t < 21.0 else "red"
    if fall <= 0:
        x = W / 2 + (1 - kin) * 700
        y = 820 - phase_dr * 60
        ang = (1 - kin) * 4 * math.pi + math.sin(t * 1.5) * 0.25
        paste(c, spun_card(ang, amount, state, 0.95 - 0.25 * phase_dr), x, y, rot=math.sin(t * 1.1) * 4)
    # contador monoespaciado
    if t > 17.3:
        a = 1 - prog(t, 21.2, 21.8)
        y0 = 1250 - prog(t, 21.2, 21.8) * 80
        v1 = int(round(50 * ease_out(prog(t, 17.38, 17.8))))
        parts = [("$%d" % v1, WHITE)]
        if t > 19.2:
            v2 = int(round(43 * ease_out(prog(t, 19.26, 19.7))))
            parts.append((" – $%d" % v2, WHITE))
        if t > 20.5:
            v3 = int(round(7 * ease_out(prog(t, 20.54, 20.9))))
            parts.append((" = ", WHITE))
            parts.append(("$%d" % v3, RED))
        ims = []
        for txt, col in parts:
            if col == RED:
                ims.append(glow(mono_text(txt, 112, col), 22, 1.6, color=RED))
            else:
                ims.append(mono_text(txt, 112, col))
        total = sum(i.width for i in ims)
        x = W / 2 - total / 2
        for im in ims:
            paste(c, im, x + im.width / 2, y0, alpha=a)
            x += im.width
        if a > 0:
            lab = text_img("TE QUEDAN 7 DÓLARES", font(F_XB, 44), GRAY + (255,))
            paste(c, lab, W / 2, y0 + 120, alpha=a * prog(t, 20.6, 21.0))
    # gaveta
    if t > 21.2:
        kd = ease_out(prog(t, 21.2, 21.8))
        op = 1.0 - ease_in_out(prog(t, 23.0, 23.45))
        dy = 1430 + (1 - kd) * 700
        dr_img = drawer(op)
        dr_x = W / 2
        # tarjeta cayendo DENTRO del cajon (detras del frente)
        if fall > 0 and op > 0.02:
            e = fall ** 2
            y = lerp(700, dy - dr_img.height / 2 + 140, e)
            cimg = spun_card(0.0, amount, state, lerp(0.7, 0.55, e))
            cimg = cimg.rotate(lerp(0, 75, e), Image.BICUBIC, expand=True)
            # recorte: solo se ve por encima del borde del cajon
            clip_y = dy - dr_img.height / 2 + 90 + 120 * op * 0.55
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            paste(layer, cimg, dr_x, y)
            if e > 0.6:
                ImageDraw.Draw(layer).rectangle((0, int(clip_y), W, H), fill=(0, 0, 0, 0))
            c.alpha_composite(layer)
        paste(c, dr_img, dr_x, dy)
        # polvo
        if t > 23.4:
            kk = prog(t, 23.4, 24.4)
            rng = random.Random(5)
            for i in range(70):
                ang = rng.uniform(math.pi * 1.05, math.pi * 1.95)
                sp = rng.uniform(90, 360)
                x = dr_x + rng.uniform(-330, 330) + math.cos(ang) * sp * kk
                y = dy - dr_img.height / 2 + 60 + math.sin(ang) * sp * kk * 0.6 + kk * kk * 60
                r = rng.randint(3, 10)
                paste(c, bokeh_sprite(r, (170, 170, 160), 150), x, y, alpha=(1 - kk) * 0.9)
            # capa de polvo encima de la comoda
            dust = Image.new("RGBA", (760, 40), (0, 0, 0, 0))
            dd = ImageDraw.Draw(dust)
            for i in range(260):
                x = rng.uniform(0, 760)
                y = rng.uniform(0, 40)
                dd.point((x, y), fill=(160, 160, 150, int(200 * kk)))
            paste(c, dust.filter(ImageFilter.GaussianBlur(0.6)), dr_x, dy - dr_img.height / 2 + 40)


# posiciones de las mini tarjetas (cifra)
_r = random.Random(42)
MINI_POS = [(_r.uniform(60, W - 60), _r.uniform(470, H - 160), _r.uniform(-30, 30), _r.uniform(0, 1)) for _ in range(720)]


@lru_cache(None)
def mini_card(s=110):
    return card_front("$50", "normal").resize((s, int(s * CARD_H / CARD_W)), Image.LANCZOS)


@lru_cache(None)
def text_targets():
    t = text_img("MILES DE\nMILLONES", font(F_BLACK, 150), (255, 255, 255, 255), spacing=14)
    a = np.asarray(t.getchannel("A")) > 128
    ys, xs = np.nonzero(a)
    rng = np.random.default_rng(3)
    idx = rng.choice(len(xs), size=len(MINI_POS), replace=False)
    ox, oy = W / 2 - t.width / 2, 1000 - t.height / 2
    return [(xs[i] + ox, ys[i] + oy) for i in idx]


def s_cifra(c, t):
    n = int(min(len(MINI_POS), 2 ** max(0, (t - 24.65) / 0.42)))
    fly = ease_in_out(prog(t, 29.55, 30.25))
    targets = text_targets()
    fade_cards = prog(t, 30.15, 30.5)
    if fade_cards < 1:
        ms = mini_card()
        small = mini_card(36)
        for i in range(n if fly == 0 else len(MINI_POS)):
            x, y, r, ph = MINI_POS[i]
            if fly == 0:
                born = 24.65 + math.log2(i + 1) * 0.42
                kk = back_out(prog(t, born, born + 0.25))
                jitter = math.sin(t * 2 + ph * 6) * 4
                sc = (0.55 + 0.45 * (1 - min(1, n / 400))) * kk
                paste(c, ms, x, y + jitter, scale=sc, rot=r)
            else:
                tx, ty = targets[i]
                xx, yy = lerp(x, tx, fly), lerp(y, ty, fly)
                im = ms if fly < 0.5 else small
                sc = lerp(0.6, 1.0, fly) if im is small else lerp(0.6, 0.3, fly)
                paste(c, im, xx, yy, scale=sc, rot=r * (1 - fly), alpha=1 - fade_cards)
        if fly == 0 and n > 1:
            lab = mono_text("× %s" % format(n * 1389, ",").replace(",", "."), 70, GRAY)
            paste(c, lab, W / 2, 1720, alpha=prog(t, 25.3, 25.8))
    if t > 30.15:
        k = prog(t, 30.15, 30.5)
        flick = 1.0 if t > 30.6 else (0.6 + 0.4 * (int(t * 30) % 2))
        paste(c, neon_text("MILES DE\nMILLONES", 150, RED), W / 2, 1000, alpha=k * flick, scale=1 + 0.03 * math.sin(t * 3))
        ka = ease_out(prog(t, 30.25, 30.85))
        paste(c, arrow_up(), W / 2 + 410, lerp(1620, 1360, ka), alpha=ka, scale=0.6)
        # linea de grafica subiendo
        pts = []
        for i in range(12):
            x = 120 + i * 60
            y = 1480 - (i / 11) ** 2 * 260 * ka + math.sin(i * 1.7) * 18
            pts.append((x, y))
        lay = Image.new("RGBA", (W, 400), (0, 0, 0, 0))
        nseg = int(ka * 11)
        if nseg >= 1:
            ImageDraw.Draw(lay).line([(x, y - 1200) for x, y in pts[:nseg + 1]], fill=RED + (255,), width=10, joint="curve")
            paste(c, glow(lay, 20, 1.4, color=RED), W / 2 - 60, 1400)
    if t > 30.9:
        k = prog(t, 30.9, 31.08)
        shake = (1 - prog(t, 31.05, 31.35)) * 12
        paste(c, stamp("SALDOS QUE NADIE USA", 76, -6), W / 2 + random.uniform(-shake, shake), 1560,
              scale=lerp(2.2, 1.0, ease_out(k)), alpha=k)


def s_mas(c, t):
    kin = ease_out(prog(t, 31.5, 32.1))
    closed = prog(t, 33.0, 33.25)
    lights = 1 - prog(t, 33.1, 33.5)
    sf = storefront(closed, lights)
    sx, sy = W / 2, 1010 + (1 - kin) * 200
    paste(c, sf, sx, sy, scale=0.98, alpha=kin)
    # cartel que gira
    flip = abs(math.cos(closed * math.pi))
    sign = sign_img(closed >= 0.5)
    sign = sign.resize((sign.width, max(2, int(sign.height * max(0.05, flip)))), Image.BICUBIC)
    swing = math.sin(t * 3.2) * 4 * (1 + 2 * (1 - prog(t, 33.25, 34.5)) * (closed >= 0.5))
    paste(c, sign, sx + 0.98 * (700 - 450), sy - 490 + 0.98 * 520, rot=swing, alpha=kin)
    # tarjeta que se desvanece
    kc = ease_out(prog(t, 33.6, 34.2))
    if kc > 0:
        dis = prog(t, 35.4, 36.9)
        card = spun_card(math.sin(t * 1.2) * 0.3, "$7", "normal", 0.8)
        if dis > 0:
            rng = np.random.default_rng(11)
            noise = rng.random((card.height // 8 + 1, card.width // 8 + 1))
            noise = np.kron(noise, np.ones((8, 8)))[:card.height, :card.width]
            a = np.asarray(card.getchannel("A"), np.float32)
            a[noise < dis * 1.1] = 0
            card = card.copy()
            card.putalpha(Image.fromarray(a.astype(np.uint8)))
        cy = 1620 + (1 - kc) * 300
        paste(c, card, W / 2, cy, rot=-3, alpha=kc)
        if dis > 0:
            rr = random.Random(9)
            for i in range(90):
                st = rr.uniform(0, 0.8)
                p = prog(dis, st, st + 0.35)
                if 0 < p < 1:
                    x = W / 2 + rr.uniform(-250, 250) + p * rr.uniform(-60, 140)
                    y = cy + rr.uniform(-150, 150) - p * rr.uniform(120, 380)
                    col = RED if i % 3 == 0 else (150, 150, 145)
                    paste(c, bokeh_sprite(rr.randint(3, 7), col, 220), x, y, alpha=1 - p)


def s_consejo(c, t):
    k1 = ease_out(prog(t, 37.4, 37.9))
    paste(c, advice_card("REGALA DONDE\nSÍ COMPRA"), W / 2 + (1 - k1) * -900, 640, alpha=k1)
    k2 = ease_out(prog(t, 41.4, 41.9))
    if k2 > 0:
        paste(c, advice_card("BUSCA TUS TARJETAS\nY GÁSTALAS"), W / 2 + (1 - k2) * 900, 920, alpha=k2)
    # gaveta clara + lupa
    kd = ease_out(prog(t, 41.9, 42.4))
    if kd > 0:
        op = ease_out(prog(t, 43.1, 43.5))
        dr = drawer(op, light=True, w=640, h=400)
        dx, dy = W / 2, 1480 + (1 - kd) * 500
        # tarjeta encontrada dentro del cajon
        if op > 0.3:
            found = prog(t, 43.3, 43.7)
            spent = prog(t, 44.12, 44.9)
            amt = "$%d" % int(round(7 * (1 - spent)))
            cimg = card_front(amt, "green")
            cimg = glow(cimg.resize((300, int(300 * CARD_H / CARD_W)), Image.LANCZOS), 26, 1.4 * found, color=GREEN)
            paste(c, cimg, dx, dy - dr.height / 2 + 40 - found * 110, rot=-6, alpha=found)
        paste(c, dr, dx, dy)
        # lupa barriendo
        if t < 43.14:
            p = prog(t, 42.3, 43.14)
            mx = dx + math.cos(p * math.pi * 1.5) * 220
            my = dy - 60 + math.sin(p * math.pi * 1.5) * 90
        else:
            mx = dx + math.cos(math.pi * 1.5) * 220 * (1 - prog(t, 43.14, 43.4))
            my = dy - 190 - 40 * ease_out(prog(t, 43.14, 43.6))
        paste(c, magnifier(), mx + 70, my + 70, alpha=kd)
        if t > 44.9:
            ok = text_img("¡GASTADA HASTA EL ÚLTIMO CENTAVO!", font(F_BLACK, 44), GREEN + (255,))
            paste(c, ok, W / 2, 1790, alpha=prog(t, 44.9, 45.3), scale=back_out(prog(t, 44.9, 45.3)))


def s_pregunta(c, t):
    k = back_out(prog(t, 46.1, 46.6))
    paste(c, neon_text("¿TIENES UNA\nTARJETA\nOLVIDADA?", 128, GREEN), W / 2, 880, scale=0.6 + 0.4 * k, alpha=prog(t, 46.1, 46.3))
    ki = back_out(prog(t, 46.9, 47.4))
    if ki > 0:
        bob = math.sin(t * 4) * 10
        ic = comment_icon()
        paste(c, ic, W / 2, 1400 + bob, scale=ki * (1 + 0.04 * math.sin(t * 6)))
        # puntos escribiendo
        for i in range(3):
            ph = (t * 3 - i * 0.33) % 1
            up = math.sin(ph * math.pi) * 14 if ph < 1 else 0
            d = bokeh_sprite(14, GREEN, 255)
            paste(c, d, W / 2 - 70 + i * 70, 1385 + bob - up, scale=ki)
        # notificacion
        kn = back_out(prog(t, 48.6, 48.9))
        if kn > 0:
            badge = Image.new("RGBA", (90, 90), (0, 0, 0, 0))
            ImageDraw.Draw(badge).ellipse((0, 0, 89, 89), fill=RED)
            ImageDraw.Draw(badge).text((45, 45), "1", font=font(F_BLACK, 52), fill=(255, 255, 255), anchor="mm")
            paste(c, badge, W / 2 + 140, 1270 + bob, scale=kn)
        # burbujas que suben
        for i in range(6):
            st = 47.2 + i * 0.4
            p = prog(t, st, st + 1.6)
            if 0 < p < 1:
                paste(c, comment_icon(), W / 2 + math.sin(i * 2.3) * 380, 1650 - p * 520, scale=0.28, alpha=(1 - p) * 0.8)


def s_cierre(c, t):
    k = back_out(prog(t, 49.95, 50.5))
    pulse = 1 + 0.03 * math.sin(t * 4)
    lg = glow(logo(420), 40, 1.0, color=GREEN)
    paste(c, lg, W / 2, 930, scale=k * pulse * 0.95)
    kt = ease_out(prog(t, 50.4, 50.9))
    t1 = text_img("DINERO", font(F_BLACK, 110), (255, 255, 255, 255))
    t2 = text_img("SIN FILTRO", font(F_BLACK, 110), GREEN + (255,))
    paste(c, t1, W / 2, 1300 + (1 - kt) * 60, alpha=kt)
    paste(c, glow(t2, 22, 1.2, color=GREEN), W / 2, 1420 + (1 - kt) * 60, alpha=kt)


SCENE_FN = dict(gancho=s_gancho, trampa=s_trampa, ejemplo=s_ejemplo, cifra=s_cifra, mas=s_mas,
                consejo=s_consejo, pregunta=s_pregunta, cierre=s_cierre)


def render_scene(t, sc):
    name, a, b, light = sc
    zoom, dx, dy = camera(t, sc)
    random.seed(int(t * 1000))
    # capa 1: fondo (lejos, desenfocado)
    bgsrc = bg_light() if light else bg_dark()
    z = 1 + (zoom - 1) * 0.4
    bw, bh = W * 1.12 / z, H * 1.12 / z
    cx = bgsrc.width / 2 + dx * 0.4 + math.sin(t * 0.1) * 30
    cy = bgsrc.height / 2 + dy * 0.4
    bg = bgsrc.crop((int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2))).resize((W, H), Image.BILINEAR)
    draw_bokeh(bg, t, light, (dx, dy))
    # capa 2: objetos
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FN[name](mid, t)
    mid = apply_cam(mid, zoom, dx, dy, 1.0)
    bg.alpha_composite(mid)
    # capa 3: particulas en primer plano (desenfocadas, se mueven mas)
    draw_fg_dust(bg, t, light, (dx * 1.6, dy * 1.6))
    return bg


def freeze_amt(t):
    for fa, fb in FREEZES:
        if fa <= t < fb:
            return min(1, (t - fa) / 0.08) * (1 - prog(t, fb - 0.15, fb))
    return 0.0


def flash_amt(t):
    f = 0.0
    for pt in [0.0] + [sc[1] for sc in SCENES[1:]] + PUNCH:
        if pt <= t < pt + 0.22:
            f = max(f, 0.85 * (1 - (t - pt) / 0.22) ** 2)
    return f


def frame(fi):
    t = fi / FPS
    sc = scene_at(t)
    img = render_scene(t, sc)
    light = sc[3]
    # transicion con barrido (whip) en los cambios de escena
    TR = 0.28
    for k, s2 in enumerate(SCENES[1:], 1):
        if abs(t - s2[1]) < TR / 2:
            prev, nxt = SCENES[k - 1], s2
            p = (t - (s2[1] - TR / 2)) / TR
            A = render_scene(min(t, prev[2] - 1e-3), prev)
            B = render_scene(max(t, nxt[1]), nxt)
            e = ease_in_out(p)
            off = int(e * W)
            comp = Image.new("RGBA", (W, H))
            comp.paste(A, (-off, 0))
            comp.paste(B, (W - off, 0))
            # desenfoque de movimiento horizontal (barato)
            comp = comp.resize((W // 24, H), Image.BILINEAR).resize((W, H), Image.BILINEAR) if 0.15 < p < 0.85 else comp
            img = comp
            light = nxt[3] if p > 0.5 else prev[3]
    draw_subs(img, t, light)
    # barra de progreso + logo
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 12), fill=(40, 44, 42, 255) if not light else (215, 210, 200, 255))
    d.rectangle((0, 0, int(W * t / DUR), 12), fill=GREEN + (255,))
    paste(img, logo(120), 40 + 60, H - 40 - 60)
    arr = np.asarray(img.convert("RGB"), np.float32)
    arr = post(arr, t, light, freeze_amt(t), flash_amt(t))
    if t > DUR - 0.25:
        arr *= max(0.0, (DUR - t) / 0.25)
    return np.clip(arr, 0, 255).astype(np.uint8)


def worker(args):
    wid, f0, f1, outdir = args
    out = os.path.join(outdir, "part_%02d.mp4" % wid)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", "-threads", "2", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame(fi).tobytes())
        if (fi - f0) % 48 == 0:
            print("w%d %d/%d" % (wid, fi - f0, f1 - f0), flush=True)
    p.stdin.close()
    p.wait()
    return out


if __name__ == "__main__":
    import multiprocessing as mp
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        outdir = sys.argv[2]
        for t in [float(x) for x in sys.argv[3:]]:
            Image.fromarray(frame(int(round(t * FPS)))).save(os.path.join(outdir, "f_%05.2f.jpg" % t), quality=88)
        sys.exit()
    outdir = sys.argv[1]
    nf = int(round(DUR * FPS))
    nw = int(os.environ.get("NW", "4"))
    bounds = [round(i * nf / nw) for i in range(nw + 1)]
    jobs = [(i, bounds[i], bounds[i + 1], outdir) for i in range(nw)]
    with mp.Pool(nw) as pool:
        parts = pool.map(worker, jobs)
    with open(os.path.join(outdir, "parts.txt"), "w") as f:
        for p in parts:
            f.write("file '%s'\n" % p)
    print("done")
