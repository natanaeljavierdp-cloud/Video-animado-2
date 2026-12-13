#!/usr/bin/env python3
# Dinero Sin Filtro - Remesas. Render 2D (Pillow + numpy). Uso: render.py frame_ini frame_fin salida.mp4
import sys, json, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
DUR = 51.2
BLACK = (17, 17, 17); DARKBG = (14, 15, 14); BONE = (247, 245, 240)
GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48); WHITE = (255, 255, 255)

FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FXB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FBO = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
FONTS = {"black": FB, "xb": FXB, "bold": FBO, "semi": FSB, "mono": FM}
_fc = {}
def font(k, s):
    key = (k, s)
    if key not in _fc: _fc[key] = ImageFont.truetype(FONTS[k], s)
    return _fc[key]

# ---------------- utilidades ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x, s=1.7):
    x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x

def fmt_miles(n): return f"{int(round(n)):,}".replace(",", ".")

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def text_img(s, size, color, fk="black", glow=None, glow_r=16, stroke=0, stroke_col=(0, 0, 0), track=0):
    key = ("t", s, size, color, fk, glow, glow_r, stroke, stroke_col, track)
    def mk():
        f = font(fk, size)
        d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        if track:
            ws = [d0.textlength(c, font=f) + track for c in s]; tw = int(sum(ws) - track)
        else:
            tw = int(d0.textlength(s, font=f))
        asc, desc = f.getmetrics()
        pad = (glow_r * 3 if glow else 6) + stroke
        im = Image.new("RGBA", (tw + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if track:
            x = pad
            for c, wc in zip(s, ws):
                d.text((x, pad), c, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=stroke_col)
                x += wc
        else:
            d.text((pad, pad), s, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=stroke_col)
        if glow:
            a = im.split()[3]
            g = Image.new("RGBA", im.size, glow + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(glow_r)))
            g2 = Image.new("RGBA", im.size, glow + (0,)); g2.putalpha(a.filter(ImageFilter.GaussianBlur(glow_r / 3)))
            g2.putalpha(g2.split()[3].point(lambda v: int(v * .45)))
            core = Image.new("RGBA", im.size, tuple(int(c + (255 - c) * .06) for c in color) + (0,)); core.putalpha(a)
            out = Image.new("RGBA", im.size, (0, 0, 0, 0))
            out.alpha_composite(g); out.alpha_composite(g2); out.alpha_composite(core)
            im = out
        return im
    return cached(key, mk)

def paste(L, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if spr is None or alpha <= 0.003 or scale <= 0.01: return
    im = spr
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    x = int(round(cx - im.width / 2)); y = int(round(cy - im.height / 2))
    L.alpha_composite(im, dest=(max(0, x), max(0, y)), source=(max(0, -x), max(0, -y)))

def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=fill, outline=outline, width=width)
    return im

def glass_card(w, h, kind="dark", accent=None, glow=None, r=36):
    key = ("card", w, h, kind, accent, glow, r)
    def mk():
        pad = 60
        im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        if glow:
            g = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=glow + (170,))
            g = g.filter(ImageFilter.GaussianBlur(26)); im.alpha_composite(g)
        if kind == "dark":
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 14, pad + w, pad + h + 14], r, fill=(0, 0, 0, 150))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
            body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            # degradado de cristal
            grad = np.zeros((h, w, 4), np.uint8)
            yy = np.linspace(0, 1, h)[:, None]
            grad[..., 0:3] = 255
            grad[..., 3] = (34 - 18 * yy).astype(np.uint8)
            gimg = Image.fromarray(grad, "RGBA")
            mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
            tint = Image.new("RGBA", (w, h), (20, 26, 22, 175)); tint.putalpha(ImageChops.multiply(tint.split()[3], mask))
            body.alpha_composite(tint)
            gimg.putalpha(ImageChops.multiply(gimg.split()[3], mask)); body.alpha_composite(gimg)
            oc = (accent + (255,)) if accent else (255, 255, 255, 70)
            ImageDraw.Draw(body).rounded_rectangle([0, 0, w - 1, h - 1], r, outline=oc, width=4 if accent else 2)
            # brillo superior
            hl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(hl).rounded_rectangle([18, 8, w - 18, 12], 2, fill=(255, 255, 255, 60))
            body.alpha_composite(hl)
            im.alpha_composite(body, dest=(pad, pad))
        else:
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([pad + 6, pad + 18, pad + w - 6, pad + h + 18], r, fill=(60, 50, 30, 60))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
            fillc = (255, 255, 255, 235) if not accent else (236, 248, 240, 245)
            oc = (accent + (255,)) if accent else (226, 222, 213, 255)
            ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=fillc, outline=oc, width=6 if accent else 2)
        return im
    return cached(key, mk)

def compose(base, spr, cx, cy):
    out = base.copy(); paste(out, spr, cx, cy); return out

# ---------------- fondos ----------------
BW, BH = 1300, 2300
def make_bg(kind):
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    if kind == "dark":
        base = np.array(DARKBG, np.float32)[None, None, :] * np.ones((BH, BW, 1), np.float32)
        d = np.sqrt(((xx - BW * .55) / 700) ** 2 + ((yy - BH * .28) / 900) ** 2)
        g = np.exp(-d ** 2 * 1.6)[..., None]
        base += g * np.array([10, 52, 28], np.float32)
        # haz de luz diagonal
        u = (xx - BW * .78) * math.cos(0.42) + (yy) * math.sin(0.42) * 0.0
        beam = np.exp(-(((xx - (BW * .9 - yy * .38)) / 140) ** 2)) * np.clip(1 - yy / BH, 0, 1) ** 1.5
        base += beam[..., None] * np.array([26, 60, 38], np.float32)
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        bok = Image.new("RGBA", (BW, BH), (0, 0, 0, 0)); d2 = ImageDraw.Draw(bok)
        rnd = random.Random(3)
        for _ in range(26):
            x, y, r = rnd.randint(0, BW), rnd.randint(0, BH), rnd.randint(14, 60)
            c = GREEN if rnd.random() < .7 else (200, 220, 205)
            d2.ellipse([x - r, y - r, x + r, y + r], fill=c + (rnd.randint(18, 45),))
        img.alpha_composite(bok.filter(ImageFilter.GaussianBlur(10)))
        # rejilla tipo Bloomberg muy sutil
        grid = Image.new("RGBA", (BW, BH), (0, 0, 0, 0)); dg = ImageDraw.Draw(grid)
        for x in range(0, BW, 90): dg.line([x, 0, x, BH], fill=(255, 255, 255, 9))
        for y in range(0, BH, 90): dg.line([0, y, BW, y], fill=(255, 255, 255, 9))
        img.alpha_composite(grid.filter(ImageFilter.GaussianBlur(1.2)))
    else:
        base = np.array(BONE, np.float32)[None, None, :] * np.ones((BH, BW, 1), np.float32)
        d = np.sqrt(((xx - BW * .5) / 900) ** 2 + ((yy - BH * .3) / 1100) ** 2)
        base -= (d[..., None] ** 2) * np.array([16, 16, 18], np.float32)
        g = np.exp(-(((xx - BW * .2) / 500) ** 2 + ((yy - BH * .15) / 600) ** 2))
        base += g[..., None] * np.array([-14, 4, -8], np.float32)
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        bok = Image.new("RGBA", (BW, BH), (0, 0, 0, 0)); d2 = ImageDraw.Draw(bok)
        rnd = random.Random(5)
        for _ in range(18):
            x, y, r = rnd.randint(0, BW), rnd.randint(0, BH), rnd.randint(20, 70)
            d2.ellipse([x - r, y - r, x + r, y + r], fill=(GREEN if rnd.random() < .5 else (255, 255, 255)) + (rnd.randint(14, 30),))
        img.alpha_composite(bok.filter(ImageFilter.GaussianBlur(14)))
    return img

def make_fg():
    im = Image.new("RGBA", (BW + 400, BH + 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rnd = random.Random(11)
    for _ in range(12):
        x, y, r = rnd.randint(0, BW + 400), rnd.randint(0, BH + 400), rnd.randint(30, 90)
        c = GREEN if rnd.random() < .6 else (230, 240, 230)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (rnd.randint(14, 32),))
    for _ in range(60):
        x, y, r = rnd.randint(0, BW + 400), rnd.randint(0, BH + 400), rnd.randint(2, 5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 255, 220, rnd.randint(40, 110)))
    return im.filter(ImageFilter.GaussianBlur(5))

def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    v = np.clip(1 - 0.55 * np.clip(d - 0.45, 0, 1) ** 1.6, 0, 1)
    return Image.fromarray((np.stack([v] * 3, -1) * 255).astype(np.uint8), "RGB")

def make_leak():
    LW, LH = 1800, 2700
    im = Image.new("RGB", (LW, LH), (0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([1150, 100, 1750, 900], fill=(20, 120, 60))
    d.ellipse([1300, 200, 1650, 600], fill=(80, 180, 110))
    d.ellipse([-100, 1800, 500, 2600], fill=(18, 100, 50))
    d.ellipse([700, 1200, 1000, 1500], fill=(30, 90, 50))
    return im.filter(ImageFilter.GaussianBlur(140))

def make_grain():
    rng = np.random.default_rng(7); out = []
    for _ in range(6):
        n = rng.normal(14, 6, (H // 2, W // 2)).clip(0, 28).astype(np.uint8)
        g = Image.fromarray(n, "L").resize((W, H), Image.BILINEAR)
        out.append(Image.merge("RGB", [g, g, g]))
    return out

def make_band():
    im = Image.new("RGBA", (900, 2600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(380, 0), (520, 0), (520, 2600), (380, 2600)], fill=(180, 255, 210, 255))
    d.polygon([(250, 0), (650, 0), (650, 2600), (250, 2600)], fill=(31, 163, 91, 120))
    im = im.filter(ImageFilter.GaussianBlur(40))
    return im.rotate(-14, resample=Image.BICUBIC, expand=False)

# ---------------- mapa ----------------
NA = [(-124.7,48.4),(-95,49),(-89,48),(-84,46.5),(-82.5,45),(-79,43.3),(-76,44),(-71,45),(-69,47.4),(-67,45),(-70,43.7),(-70.5,41.7),(-74,40.6),(-76,38),(-76.3,35.5),(-78,33.8),(-81,31.7),(-80.1,27),(-80.4,25.2),(-81.8,26.5),(-82.7,28.5),(-84,30),(-86.5,30.4),(-89.6,30.2),(-91,29.2),(-94,29.6),(-97.2,27.8),(-97.5,25),(-97.7,22),(-96.5,19.5),(-94.5,18.2),(-91,18.6),(-90.4,21),(-87,21.5),(-87.5,18.2),(-88.3,16),(-84,15.8),(-83.2,15),(-83.6,11),(-81.7,9),(-79.5,9.6),(-77.4,8.6),(-78.5,7.5),(-80,7.3),(-83,8.2),(-85.7,10),(-87.5,13),(-91.5,14),(-94,16),(-96.5,15.7),(-99,16.6),(-101.5,17.8),(-105.5,20.5),(-105.3,22.5),(-109.4,25.5),(-112.2,29),(-114.8,31.5),(-117.1,32.5),(-120,34.5),(-122.4,37.8),(-124,42),(-124,46)]
SA = [(-77.4,8.6),(-75,10.8),(-71.5,12.3),(-68,10.6),(-62,10.7),(-60,8.5),(-57,6),(-52,4.8),(-50,1.8),(-48,-1),(-44,-2.5),(-38.5,-3.7),(-35,-5.5),(-35,-9),(-38.5,-13),(-39,-17.5),(-40.5,-21),(-43,-23),(-48,-26),(-48.5,-28.5),(-53,-33.7),(-57,-35),(-57.5,-38.5),(-62,-39),(-65,-42),(-67.5,-46),(-66,-48),(-69,-51.5),(-68.5,-55),(-72,-54),(-74,-50),(-75.5,-46),(-73.5,-40),(-73.3,-37),(-71.5,-31),(-70.4,-23.5),(-70.3,-18.4),(-75.5,-15),(-78,-10),(-81.2,-5),(-80,-2),(-80.4,0.5),(-78.9,1.8),(-77.5,4),(-77.3,7)]
CUBA = [(-85,21.9),(-82,23.1),(-79,22.6),(-77.5,21.8),(-74.2,20.2),(-77.7,19.9),(-81,21.6),(-84,21.6)]
HISP = [(-74.4,18.4),(-72.8,19.9),(-69.9,19.6),(-68.3,18.6),(-71,18.2),(-74.4,18.1)]
PR = [(-67.2,18.5),(-65.6,18.5),(-65.6,18.0),(-67.2,18.0)]
MW, MH, MX0, MY0 = 900, 1048, 90, 500
def proj(lon, lat): return (MX0 + (lon + 125) / 91 * MW, MY0 + (50 - lat) / 106 * MH)
def make_map():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mask = Image.new("L", (W, H), 0); dm = ImageDraw.Draw(mask)
    for poly in (NA, SA, CUBA, HISP, PR): dm.polygon([proj(*p) for p in poly], fill=255)
    us = Image.new("L", (W, H), 0); ImageDraw.Draw(us).polygon([proj(*p) for p in NA[:31]] + [proj(-97.5,25.9), proj(-117,32.6)] + [proj(*p) for p in NA[57:]], fill=255)
    m = np.array(mask); u = np.array(us); d = ImageDraw.Draw(im)
    step = 15
    for y in range(MY0, MY0 + MH, step):
        for x in range(MX0, MX0 + MW, step):
            if m[y, x] > 0:
                isus = u[y, x] > 0 and y < proj(0, 25.8)[1]
                c = (95, 110, 100, 255) if isus else (70, 82, 74, 255)
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=c)
    return im

def bezier(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])

def draw_arc(d, p0, p1, p2, upto, col, widths=((30, 28), (16, 70), (7, 255))):
    n = max(2, int(60 * upto)); pts = [bezier(p0, p1, p2, upto * i / n) for i in range(n + 1)]
    for wdt, a in widths: d.line(pts, fill=col + (a,), width=wdt, joint="curve")

def envelope():
    def mk():
        im = Image.new("RGBA", (230, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([5, 5, 225, 155], 14, fill=(247, 245, 240, 255), outline=(200, 195, 185, 255), width=3)
        d.line([(8, 10), (115, 88), (222, 10)], fill=(190, 185, 175, 255), width=5, joint="curve")
        d.line([(8, 152), (88, 80)], fill=(215, 210, 200, 255), width=3); d.line([(222, 152), (142, 80)], fill=(215, 210, 200, 255), width=3)
        d.ellipse([88, 62, 142, 116], fill=GREEN + (255,))
        f = font("black", 38); d.text((115, 88), "$", font=f, fill=WHITE + (255,), anchor="mm")
        return im
    return cached("env", mk)

def ring(r, col, w=6, a=255):
    return cached(("ring", r, col, w, a), lambda: _ring(r, col, w, a))
def _ring(r, col, w, a):
    im = Image.new("RGBA", (2 * r + 20, 2 * r + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([10, 10, 10 + 2 * r, 10 + 2 * r], outline=col + (a,), width=w); return im
def dot(r, col):
    def mk():
        im = Image.new("RGBA", (6 * r, 6 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse([r, r, 5 * r, 5 * r], fill=col + (70,)); im = im.filter(ImageFilter.GaussianBlur(r / 1.5))
        ImageDraw.Draw(im).ellipse([2 * r, 2 * r, 4 * r, 4 * r], fill=col + (255,)); return im
    return cached(("dot", r, col), mk)

# ---------------- sprites varios ----------------
def stamp(txt, w=820, h=170):
    def mk():
        pad = 40
        im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([pad, pad, pad + w, pad + h], 22, outline=RED + (255,), width=12)
        d.rounded_rectangle([pad + 20, pad + 20, pad + w - 20, pad + h - 20], 12, outline=RED + (255,), width=4)
        f = font("black", int(h * .46)); d.text((pad + w / 2, pad + h / 2 + 2), txt, font=f, fill=RED + (255,), anchor="mm")
        rng = np.random.default_rng(len(txt))
        n = (rng.random((im.height, im.width)) > 0.16).astype(np.uint8) * 255
        n = Image.fromarray(n, "L").filter(ImageFilter.GaussianBlur(1.1)).point(lambda v: 255 if v > 120 else 0)
        a = ImageChops.multiply(im.split()[3], n)
        glow = Image.new("RGBA", im.size, RED + (0,)); glow.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .7)))
        im.putalpha(a); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(glow); out.alpha_composite(im)
        return out
    return cached(("stamp", txt, w, h), mk)

def receipt():
    def mk():
        w, h = 640, 760
        im = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([40, 56, 40 + w, 56 + h], fill=(0, 0, 0, 170)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
        p = Image.new("RGBA", (w, h), (250, 248, 242, 255)); d = ImageDraw.Draw(p)
        # borde dentado inferior
        for x in range(0, w, 32): d.polygon([(x, h), (x + 16, h - 18), (x + 32, h)], fill=(0, 0, 0, 0))
        fb = font("black", 40); fm = font("mono", 34); fs = font("semi", 26)
        d.text((w / 2, 70), "COMPROBANTE", font=fb, fill=BLACK, anchor="mm")
        d.text((w / 2, 116), "ENVÍO DE DINERO", font=fs, fill=GRAY, anchor="mm")
        for x in range(40, w - 40, 22): d.line([x, 160, x + 11, 160], fill=(180, 175, 165), width=3)
        rows = [("ENVÍAS", "$200"), ("COMISIÓN", "$0"), ("TASA", "57"), ("RECIBEN", "11.400")]
        for i, (a, b) in enumerate(rows):
            y = 220 + i * 92
            d.text((50, y), a, font=fm, fill=BLACK, anchor="lm"); d.text((w - 50, y), b, font=fm, fill=BLACK, anchor="rm")
            for x in range(50 + int(d.textlength(a, font=fm)) + 14, w - 60 - int(d.textlength(b, font=fm)), 14):
                d.ellipse([x, y + 8, x + 4, y + 12], fill=(170, 165, 155))
        for x in range(40, w - 40, 22): d.line([x, 600, x + 11, 600], fill=(180, 175, 165), width=3)
        d.text((w / 2, 650), "GRACIAS POR SU ENVÍO", font=fs, fill=GRAY, anchor="mm")
        im.alpha_composite(p, dest=(40, 40)); return im
    return cached("receipt", mk)

def magnifier():
    def mk():
        im = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.line([(185, 185), (275, 275)], fill=(40, 40, 40, 255), width=30)
        d.ellipse([20, 20, 200, 200], fill=(200, 230, 255, 60), outline=(30, 30, 30, 255), width=14)
        d.arc([50, 50, 170, 170], 200, 250, fill=(255, 255, 255, 200), width=8)
        return im
    return cached("mag", mk)

def xmark(s=120, col=RED):
    def mk():
        im = Image.new("RGBA", (s + 60, s + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.line([(30, 30), (30 + s, 30 + s)], fill=col + (255,), width=s // 6)
        d.line([(30 + s, 30), (30, 30 + s)], fill=col + (255,), width=s // 6)
        g = im.filter(ImageFilter.GaussianBlur(10)); out = Image.new("RGBA", im.size); out.alpha_composite(g); out.alpha_composite(im); return out
    return cached(("x", s, col), mk)

def check(s=60, col=WHITE):
    def mk():
        im = Image.new("RGBA", (s + 20, s + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.line([(10, 10 + s * .55), (10 + s * .38, 10 + s * .9), (10 + s, 10 + s * .12)], fill=col + (255,), width=max(4, s // 7), joint="curve")
        return im
    return cached(("chk", s, col), mk)

def arrow_down(col=RED):
    def mk():
        im = Image.new("RGBA", (220, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle([85, 30, 135, 130], fill=col + (255,)); d.polygon([(40, 120), (180, 120), (110, 210)], fill=col + (255,))
        g = im.filter(ImageFilter.GaussianBlur(14)); out = Image.new("RGBA", im.size); out.alpha_composite(g); out.alpha_composite(g); out.alpha_composite(im); return out
    return cached(("arr", col), mk)

def hook_icon():
    def mk():
        im = Image.new("RGBA", (260, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        c = (200, 205, 200, 255)
        d.line([(150, 0), (150, 250)], fill=(120, 125, 120, 255), width=6)  # sedal
        d.ellipse([136, 236, 164, 264], outline=c, width=8)
        d.line([(150, 262), (150, 330)], fill=c, width=16)
        d.arc([60, 250, 160, 380], 0, 200, fill=c, width=16)
        d.polygon([(52, 300), (86, 300), (60, 260)], fill=c)
        return im
    return cached("hook", mk)

def comment_icon(t):
    im = Image.new("RGBA", (380, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 360, 250], 60, fill=(14, 40, 26, 255), outline=GREEN + (255,), width=12)
    d.polygon([(90, 238), (170, 238), (80, 315)], fill=GREEN + (255,))
    d.polygon([(104, 236), (150, 236), (96, 286)], fill=(14, 40, 26, 255))
    for i in range(3):
        ph = (t * 3.2 - i * .25) % 1.0
        dy = -18 * math.sin(math.pi * clamp(ph * 2)) if ph < .5 else 0
        x = 120 + i * 70; y = 135 + dy
        d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=WHITE + (255,))
    g = im.filter(ImageFilter.GaussianBlur(18)); out = Image.new("RGBA", im.size); out.alpha_composite(g); out.alpha_composite(im)
    return out

def mini_bubble(s):
    def mk():
        im = Image.new("RGBA", (s + 20, s + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([5, 5, s + 5, int(s * .7) + 5], s // 5, fill=GREEN + (200,))
        d.polygon([(int(s * .25), int(s * .7)), (int(s * .5), int(s * .7)), (int(s * .2), s)], fill=GREEN + (200,))
        return im
    return cached(("mb", s), mk)

LOGO = Image.open(os.path.join(HERE, "assets", "logo.png")).convert("RGBA")
def logo(sz): return cached(("logo", sz), lambda: LOGO.resize((sz, sz), Image.LANCZOS))

# ---------------- subtítulos ----------------
WORDS = json.load(open(os.path.join(HERE, "words.json")))
def clean_word(w):
    w = w.upper()
    if w.startswith("'"): w = "“" + w[1:]
    if w.endswith("'"): w = w[:-1] + "”"
    w = w.replace("',", "”,").replace("'.", "”.")
    return w
REDW = {"COSTANDO", "NEGOCIO", "TASA", "CAMBIO", "57", "DIFERENCIA", "600", "MENOS", "MILES", "GANCHO", "COBRAN", "CONTROLÁNDOTE", "NINGÚN"}
GREENW = {"DINERO", "PAÍS", "REAL", "60", "FAMILIA", "RECIBE", "COMPARA", "ENTREGUE", "COMENTARIOS", "FILTRO", "200", "DÓLARES", "MISMA", "CANTIDAD"}
def word_color(w, st):
    k = "".join(c for c in w.upper() if c.isalnum())
    if 46.0 <= st <= 46.7: return GREEN   # Dinero Sin Filtro
    if k == "TASA" and 11.0 < st < 11.5: return GREEN  # tasa real
    if k == "COMISIÓN" and (3.0 < st < 4.2 or 29.0 < st < 30.2): return RED
    if k == "COBRAN" and 34 < st < 35.5: return RED
    if k in REDW: return RED
    if k in GREENW: return GREEN
    return WHITE

def build_chunks():
    chunks, cur = [], []
    for i, (w, s, e) in enumerate(WORDS):
        cur.append((clean_word(w), s, e))
        chars = sum(len(x[0]) + 1 for x in cur)
        nxt = WORDS[i + 1][1] if i + 1 < len(WORDS) else None
        brk = w[-1] in ".?,:" or chars > 18 or len(cur) >= 4 or (nxt is not None and nxt - e > 0.35)
        if brk: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for j, c in enumerate(chunks):
        st = c[0][1] - 0.04
        en = chunks[j + 1][0][1] - 0.04 if j + 1 < len(chunks) else DUR
        en = min(en, c[-1][2] + 0.6) if j + 1 < len(chunks) else DUR
        out.append((st, en, c))
    return out
CHUNKS = build_chunks()
SUB_SIZE = 76
def draw_subs(L, t):
    for st, en, c in CHUNKS:
        if st <= t < en: break
    else: return
    f = font("black", SUB_SIZE); spw = 40
    sprites = [(text_img(w, SUB_SIZE, word_color(w, s), "black", stroke=9, stroke_col=(8, 8, 8)), s, w) for w, s, e in c]
    # disposición en líneas
    wid = [sp[0].width - 30 for sp in sprites]
    def lw(a, b): return sum(wid[a:b]) + spw * (b - a - 1)
    n = len(sprites)
    if lw(0, n) <= 940: lines = [(sprites, lw(0, n))]
    else:
        k = min(range(1, n), key=lambda k: max(lw(0, k), lw(k, n)))
        lines = [(sprites[:k], lw(0, k)), (sprites[k:], lw(k, n))]
    y0 = 300 - (len(lines) - 1) * 46
    for li, (ln, lw) in enumerate(lines):  # noqa
        x = W / 2 - lw / 2; y = y0 + li * 92
        for spr, s, w in ln:
            ww = spr.width - 30
            ci = prog(t, st, st + 0.12)
            act = math.exp(-((t - (s + 0.06)) / 0.11) ** 2) if t < s + 0.06 else math.exp(-((t - (s + 0.06)) / 0.25) ** 2)
            sc = (0.85 + 0.15 * eo(ci)) * (1 + 0.06 * act)
            paste(L, spr, x + ww / 2, y - 6 * act, sc, alpha=ci * (0.78 + 0.22 * max(act, float(t >= s))))
            x += ww + spw

# ---------------- escenas ----------------
SCENES = [(0.0, 6.32, "gancho", "dark"), (6.32, 10.56, "trampa", "dark"), (10.56, 18.81, "ejemplo", "dark"),
          (18.81, 23.79, "cifra", "dark"), (23.79, 28.83, "calendario", "dark"), (28.83, 33.06, "remate", "dark"),
          (33.06, 42.25, "consejo", "light"), (42.25, 45.37, "pregunta", "dark"), (45.37, DUR, "cierre", "dark")]
FREEZES = [9.52, 21.44, 31.36]
FLASHES = [0.0, 3.44, 9.52, 21.44, 31.36]

def card_with(w, h, kind, accent, glow, items):
    key = ("cw", w, h, kind, accent, glow, tuple((i[0], i[1], i[2], i[3], i[4], i[5], i[6]) for i in items))
    def mk():
        base = glass_card(w, h, kind, accent, glow).copy()
        ox, oy = 60, 60
        for (s, size, col, fk, x, y, gl) in items:
            paste(base, text_img(s, size, col, fk, glow=gl, glow_r=14), ox + x, oy + y)
        return base
    return cached(key, mk)

def sc_gancho(L, t):
    mp = cached("map", make_map)
    p = eo(prog(t, 0, .5)); paste(L, mp, W / 2, H / 2 + 40 * (1 - p), 1.06 - .06 * p, alpha=p)
    d = ImageDraw.Draw(L)
    O = proj(-96, 38); D = proj(-72, 5); C = (O[0] + 330, O[1] + 190)
    D2 = proj(-101, 21); C2 = (O[0] + 40, (O[1] + D2[1]) / 2)
    D3 = proj(-70.3, 19.0); C3 = (O[0] + 260, O[1] + 40)
    for (dd, cc, t0) in ((D2, C2, 1.0), (D3, C3, 1.3)):
        u = eio(prog(t, t0, t0 + 1.0))
        if u > 0: draw_arc(d, O, cc, dd, u, GREEN, ((12, 30), (4, 160)))
        if u >= 1: paste(L, dot(7, GREEN), *dd)
    u = eio(prog(t, 0.3, 2.4))
    if u > 0: draw_arc(d, O, C, D, u, GREEN)
    paste(L, dot(10, GREEN), *O)
    pr = (t * 1.2) % 1; paste(L, ring(int(16 + 50 * pr), GREEN, 5), *O, alpha=1 - pr)
    if 0.3 <= t:
        uu = min(u, 1.0); pt = bezier(O, C, D, uu); pt2 = bezier(O, C, D, min(1, uu + .02))
        ang = -math.degrees(math.atan2(pt2[1] - pt[1], pt2[0] - pt[0])) if uu < 1 else 0
        bob = 6 * math.sin(t * 6) if uu >= 1 else 0
        sc = 0.75 + 0.25 * math.sin(math.pi * uu) if uu < 1 else 0.85
        paste(L, envelope(), pt[0], pt[1] - 40 * (1 - abs(1 - 2 * uu)) + bob - 10, sc, rot=ang * .5)
    if t > 2.4:
        pr = prog(t, 2.4, 3.2); paste(L, ring(int(20 + 120 * pr), GREEN, 8), *D, alpha=1 - pr)
        paste(L, dot(10, GREEN), *D)
    paste(L, text_img("EE. UU.", 38, (170, 180, 172), "bold", track=4), proj(-100, 44)[0], proj(-100, 44)[1] - 6, alpha=prog(t, .4, .9))
    paste(L, text_img("LATINOAMÉRICA", 38, (170, 180, 172), "bold", track=4), proj(-60, -18)[0], proj(-60, -18)[1], alpha=prog(t, 1.2, 1.7))
    # tarjeta $0 COMISIÓN
    if t >= 1.6:
        red = t >= 3.44
        col = RED if red else WHITE
        items = [("$0", 120, (RED if red else GREEN), "mono", 150, 110, RED if red else GREEN), ("COMISIÓN", 96, col, "black", 500, 112, RED if red else None)]
        spr = card_with(860, 230, "dark", RED if red else None, RED if red else None, items)
        p = eback(prog(t, 1.6, 1.95)); sh = 0
        if red: sh = 14 * math.sin(t * 90) * (1 - prog(t, 3.44, 3.8))
        paste(L, spr, W / 2 + sh, 1420, 0.6 + 0.4 * p, alpha=prog(t, 1.6, 1.75))
        if red:
            q = prog(t, 3.44, 3.6); paste(L, text_img("CUESTA MÁS DE LO QUE CREES", 40, RED, "xb", glow=RED, glow_r=8, track=2), W / 2, 1580, alpha=prog(t, 4.5, 4.8))

def sc_trampa(L, t):
    p = eo(prog(t, 6.45, 6.8)); move = eio(prog(t, 8.2, 8.7))
    y = lerp(860, 640, move); sc = lerp(1.0, 0.6, move)
    paste(L, text_img("COMISIÓN", 160, GRAY, "black"), W / 2, y, sc, alpha=p * lerp(1, .55, move))
    s = eo(prog(t, 7.2, 7.5))
    if s > 0:
        tw = text_img("COMISIÓN", 160, GRAY, "black").width - 60
        x0 = W / 2 - tw * sc / 2; x1 = x0 + tw * sc * s
        d = ImageDraw.Draw(L); d.line([x0, y + 10 * sc, x1, y + 10 * sc], fill=RED + (255,), width=int(18 * sc))
    if t >= 8.77:
        pass
    if t >= 9.52:
        p = prog(t, 9.52, 9.70); sc = lerp(1.9, 1.0, eo(p))
        paste(L, text_img("TASA DE", 170, WHITE, "black", glow=RED, glow_r=22), W / 2, 960, sc, alpha=clamp(p * 4))
        p2 = prog(t, 9.62, 9.80); sc2 = lerp(1.9, 1.0, eo(p2))
        paste(L, text_img("CAMBIO", 190, WHITE, "black", glow=RED, glow_r=22), W / 2, 1150, sc2, alpha=clamp(p2 * 4))
    if t >= 9.95:
        p = prog(t, 9.95, 10.1); paste(L, stamp("AQUÍ TE COBRAN"), W / 2, 1400, lerp(2.3, 1.0, eo(p)), alpha=clamp(p * 3), rot=8)

def sc_ejemplo(L, t):
    paste(L, text_img("EJEMPLO", 40, GRAY, "xb", track=10), W / 2, 560, alpha=prog(t, 10.7, 11.0) * (1 - prog(t, 16.2, 16.4)))
    up = eio(prog(t, 16.29, 16.7)); cy = lerp(900, 700, up); sc = lerp(1.0, 0.78, up)
    for (t0, x, lab, end, col) in ((12.62, 290, "TASA REAL:", 60, GREEN), (15.1, 790, "TE DAN:", 57, RED)):
        if t < t0: continue
        v = int(round(end * eo(prog(t, t0, t0 + .45))))
        items = [(lab, 46, WHITE, "black", 220, 70, None), (str(v), 190, col, "mono", 220, 210, col), ("PESOS POR DÓLAR", 28, GRAY, "bold", 220, 340, None)]
        spr = card_with(440, 400, "dark", col, col if t > t0 + .45 else None, items)
        p = eback(prog(t, t0, t0 + .35))
        xx = lerp(W / 2, x, up) if False else (W / 2 + (x - W / 2) * sc)
        paste(L, spr, xx, cy, sc * (0.6 + 0.4 * p), alpha=prog(t, t0, t0 + .15))
    if t >= 15.1:
        paste(L, text_img("VS", 54, GRAY, "black"), W / 2, cy, sc, alpha=prog(t, 15.2, 15.5))
    if t >= 16.29:
        p = eo(prog(t, 16.29, 16.75)); ry = lerp(2300, 1330, p)
        paste(L, receipt(), W / 2, ry)
        if t >= 16.75:
            # lupa que busca
            path = [(360, 1150), (700, 1150), (380, 1240), (720, 1240), (380, 1330), (720, 1330), (560, 1420)]
            u = prog(t, 16.75, 18.0) * (len(path) - 1); i = min(int(u), len(path) - 2); f = eio(u - i)
            mx = lerp(path[i][0], path[i + 1][0], f); my = lerp(path[i][1], path[i + 1][1], f)
            if t > 18.0: mx, my = path[-1]; mx += 10 * math.sin((t - 18) * 30) * (1 - prog(t, 18, 18.4))
            paste(L, magnifier(), mx + 40, my + 40)
            if t >= 18.0:
                q = prog(t, 18.0, 18.15); paste(L, xmark(110), mx - 30, my - 40, lerp(1.8, 1, eo(q)), alpha=clamp(q * 3))
                paste(L, stamp("LA DIFERENCIA NO APARECE", 860, 120), W / 2, 1560, lerp(1.6, 1, eo(prog(t, 18.15, 18.3))), alpha=prog(t, 18.15, 18.25), rot=-4)

def sc_cifra(L, t):
    rows = [(19.2, 760, "TASA REAL", 60, GREEN, 12000), (20.35, 1080, "TE DAN", 57, RED, 11400)]
    for t0, y, lab, rate, col, total in rows:
        if t < t0: continue
        v = total * eo(prog(t, t0 + .25, t0 + .85))
        items = [(lab, 36, col, "black", 160, 46, None), (f"$200 × {rate} =", 78, WHITE, "mono", 480, 120, None),
                 (f"{fmt_miles(v)} PESOS", 92, col, "mono", 480, 222, col)]
        spr = card_with(960, 290, "dark", col, None, items)
        p = eo(prog(t, t0, t0 + .3)); paste(L, spr, W / 2 + 200 * (1 - p), y, alpha=p)
    if t >= 21.44:
        p = prog(t, 21.44, 21.6)
        paste(L, text_img("–600 PESOS", 140, RED, "mono", glow=RED, glow_r=24), W / 2, 1390, lerp(2.0, 1.0, eo(p)), alpha=clamp(p * 4))
        b = 22 * abs(math.sin((t - 21.44) * 5))
        paste(L, arrow_down(), W / 2, 1580 + b, alpha=prog(t, 21.6, 21.8))

MESES = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]
def sc_calendario(L, t):
    paste(L, text_img("CADA MES: –600 PESOS", 52, RED, "black", glow=RED, glow_r=10, track=2), W / 2, 590, alpha=prog(t, 23.9, 24.2))
    tw, th, g = 280, 150, 24
    for i, m in enumerate(MESES):
        r, c = divmod(i, 3); x = W / 2 + (c - 1) * (tw + g); y = 740 + r * (th + g)
        ta = 24.0 + i * 0.2; on = t >= ta
        appear = prog(t, 23.85 + i * .03, 24.1 + i * .03)
        items = [(m, 52, WHITE if on else (150, 150, 150), "black", tw / 2, 52 if on else 75, None)]
        if on: items.append(("–600", 40, RED, "mono", tw / 2, 108, RED))
        spr = card_with(tw, th, "dark", RED if on else None, None, items)
        pp = eback(prog(t, ta, ta + .2)) if on else 1
        paste(L, spr, x, y, (0.8 + 0.2 * eo(appear)) * (0.9 + 0.1 * pp), alpha=appear)
    n = sum(1 for i in range(12) if t >= 24.0 + i * .2)
    if n > 0:
        pulse = 1 + 0.08 * math.exp(-((t - 26.44) * 6) ** 2) if t > 26.2 else 1
        paste(L, text_img(f"–{fmt_miles(n * 600)} PESOS", 116, RED, "mono", glow=RED, glow_r=22), W / 2, 1490, pulse)
        paste(L, text_img("AL AÑO", 54, WHITE, "black", track=8), W / 2, 1610, alpha=prog(t, 26.4, 26.7))

def sc_remate(L, t):
    p = eo(prog(t, 28.9, 29.4))
    paste(L, hook_icon(), W / 2, 410 + 120 * p, alpha=p)
    if t >= 29.0:
        items = [("“CERO COMISIÓN”", 80, WHITE, "black", 440, 100, None)]
        spr = card_with(880, 200, "dark", None, None, items)
        paste(L, spr, W / 2, 760, 0.7 + 0.3 * eback(prog(t, 29.0, 29.35)), alpha=prog(t, 29.0, 29.15))
    if t >= 30.4:
        q = prog(t, 30.4, 30.55); paste(L, text_img("= EL GANCHO", 96, RED, "black", glow=RED, glow_r=18), W / 2, 930, lerp(1.7, 1, eo(q)), alpha=clamp(q * 4))
    if t >= 31.36:
        q = prog(t, 31.36, 31.52); paste(L, text_img("LA TASA", 200, WHITE, "black", glow=RED, glow_r=24), W / 2, 1180, lerp(1.9, 1, eo(q)), alpha=clamp(q * 4))
    if t >= 32.38:
        q = prog(t, 32.38, 32.52); paste(L, stamp("AQUÍ TE COBRAN"), W / 2, 1430, lerp(2.3, 1, eo(q)), alpha=clamp(q * 3), rot=-7)

def sc_consejo(L, t):
    p = eo(prog(t, 33.15, 33.5))
    paste(L, text_img("NO MIRES CUÁNTO TE COBRAN", 54, GRAY, "black"), W / 2, 540, alpha=p * lerp(1, .6, prog(t, 35.36, 35.7)))
    s = eo(prog(t, 35.0, 35.36))
    if s > 0:
        tw = text_img("NO MIRES CUÁNTO TE COBRAN", 54, GRAY, "black").width - 12
        x0 = W / 2 - tw / 2; ImageDraw.Draw(L).line([x0, 548, x0 + tw * s, 548], fill=RED + (255,), width=9)
    q = eo(prog(t, 35.4, 35.75))
    paste(L, text_img("MIRA CUÁNTO RECIBE", 80, BLACK, "black"), W / 2, 650 + 30 * (1 - q), alpha=q)
    q2 = eo(prog(t, 36.56, 36.9))
    paste(L, text_img("TU FAMILIA AL FINAL", 80, GREEN, "black"), W / 2, 745 + 30 * (1 - q2), alpha=q2)
    if t >= 39.44:
        chip = cached("chip", lambda: compose(rrect(560, 76, 38, BLACK + (255,)), text_img("MISMA CANTIDAD: $200", 38, WHITE, "black"), 280, 38))
        paste(L, chip, W / 2, 850, 0.8 + 0.2 * eback(prog(t, 39.44, 39.7)), alpha=prog(t, 39.44, 39.6))
    data = [("EMPRESA A", 11400, 37.76), ("EMPRESA B", 11900, 38.16), ("EMPRESA C", 11650, 38.48)]
    hl = t >= 41.4
    for i, (nm, val, t0) in enumerate(data):
        if t < t0: continue
        y = 1000 + i * 235
        v = val * eo(prog(t, t0 + .15, t0 + .9))
        best = hl and i == 1
        items = [(nm, 50, BLACK, "black", 200, 70, None), ("TU FAMILIA RECIBE:", 28, GRAY, "bold", 200, 135, None),
                 (fmt_miles(v), 74, GREEN if best else BLACK, "mono", 650, 80, None), ("PESOS", 28, GRAY, "bold", 650, 145, None)]
        spr = card_with(900, 200, "light", GREEN if best else None, GREEN if best else None, items)
        p = eo(prog(t, t0, t0 + .35))
        dim = 0.5 if (hl and not best) else 1.0
        sc = 1 + (0.05 * eback(prog(t, 41.4, 41.7)) if best else 0)
        paste(L, spr, W / 2 + 260 * (1 - p), y, sc, alpha=p * dim)
        if best:
            badge = cached("badge", lambda: compose(compose(rrect(330, 64, 32, GREEN + (255,)), text_img("MÁS ENTREGA", 30, WHITE, "black"), 145, 32), check(30), 290, 32))
            paste(L, badge, W / 2 + 270, y - 100, eback(prog(t, 41.5, 41.8)), alpha=prog(t, 41.5, 41.6))

def sc_pregunta(L, t):
    p = eback(prog(t, 42.3, 42.65))
    wob = 4 * math.sin(t * 5)
    paste(L, comment_icon(t), W / 2, 760, 0.3 + 0.7 * p, alpha=prog(t, 42.3, 42.4), rot=wob)
    for k, (s, y, t0) in enumerate((("¿A QUÉ PAÍS", 1060, 42.45), ("MANDAS DINERO?", 1200, 42.95))):
        q = prog(t, t0, t0 + .25)
        paste(L, text_img(s, 100, GREEN, "black", glow=GREEN, glow_r=20), W / 2, y + 40 * (1 - eo(q)), alpha=q)
    paste(L, text_img("CUÉNTAMELO EN LOS COMENTARIOS", 44, WHITE, "black", track=2), W / 2, 1380, alpha=prog(t, 43.85, 44.1))
    rnd = random.Random(4)
    for i in range(7):
        t0 = 43.0 + i * .3;
        if t < t0: continue
        u = (t - t0) / 2.2; x = rnd.randint(120, 960); s = rnd.randint(50, 90)
        paste(L, mini_bubble(s), x, 1750 - u * 900, alpha=clamp(1 - u) * .8)

def sc_cierre(L, t):
    p = eback(prog(t, 45.45, 45.9))
    pulse = (t * .9) % 1
    paste(L, ring(int(200 + 160 * pulse), GREEN, 6), W / 2, 880, alpha=(1 - pulse) * prog(t, 45.6, 46))
    glow = cached("logoglow", lambda: _logo_glow())
    paste(L, glow, W / 2, 880, 0.6 + 0.4 * p, alpha=prog(t, 45.45, 45.8) * (0.8 + .2 * math.sin(t * 3)))
    paste(L, logo(380), W / 2, 880, 0.6 + 0.4 * p, alpha=prog(t, 45.45, 45.6))
    q = prog(t, 46.0, 46.4)
    paste(L, text_img("DINERO", 100, WHITE, "black", track=6), W / 2, 1170 + 30 * (1 - eo(q)), alpha=q)
    q2 = prog(t, 46.4, 46.8)
    paste(L, text_img("SIN FILTRO", 100, GREEN, "black", glow=GREEN, glow_r=16, track=6), W / 2, 1290 + 30 * (1 - eo(q2)), alpha=q2)
def _logo_glow():
    im = Image.new("RGBA", (700, 700), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse([150, 150, 550, 550], fill=GREEN + (150,))
    return im.filter(ImageFilter.GaussianBlur(60))

SCFN = {"gancho": sc_gancho, "trampa": sc_trampa, "ejemplo": sc_ejemplo, "cifra": sc_cifra, "calendario": sc_calendario,
        "remate": sc_remate, "consejo": sc_consejo, "pregunta": sc_pregunta, "cierre": sc_cierre}

# ---------------- composición ----------------
BG = {}; FG = None; VIG = None; LEAK = None; GRAIN = None; BAND = None
def init():
    global FG, VIG, LEAK, GRAIN, BAND
    BG["dark"] = make_bg("dark"); BG["light"] = make_bg("light")
    FG = make_fg(); VIG = make_vignette(); LEAK = make_leak(); GRAIN = make_grain(); BAND = make_band()

def cam_time(t):
    # el tiempo de cámara se congela durante los freeze
    c = t
    for f in FREEZES:
        if t > f: c -= min(t - f, 0.5)
    return c

def render(t):
    sc = next(s for s in SCENES if s[0] <= t < s[1]) if t < DUR else SCENES[-1]
    st, en, name, kind = sc
    ct = cam_time(t); lt = ct - cam_time(st)
    # cámara: push-in lento + paneo suave
    z = 1.035 + 0.045 * clamp((t - st) / max(1, en - st)) + 0.015 * math.sin(ct * 0.7)
    for f in FREEZES:
        z += 0.06 * math.exp(-((t - f) / 0.18) ** 2) if t >= f else 0
    px = 14 * math.sin(ct * 0.45 + st); py = 10 * math.cos(ct * 0.37 + st)
    bg = BG[kind]
    bx = int((BW - W) / 2 - px * 0.5 + 40 * math.sin(lt * 0.15)); by = int((BH - H) / 2 - py * 0.5 - 30 * lt / 8)
    frame = bg.crop((bx, by, bx + W, by + H))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCFN[name](L, t)
    frame.alpha_composite(L)
    fx = int(200 + px * 1.8 + 60 * math.sin(ct * .21)); fy = int(200 + py * 1.8 - 40 * ct % 400)
    fy = int(200 + py * 1.8 + 120 * math.sin(ct * .17))
    fga = FG.crop((fx, fy, fx + W, fy + H))
    if kind == "light":
        a = fga.split()[3].point(lambda v: v // 2); fga.putalpha(a)
    frame.alpha_composite(fga)
    # aplicar cámara
    zw, zh = W / z, H / z; cx, cy = W / 2 + px, H / 2 + py
    cx = min(max(cx, zw / 2), W - zw / 2); cy = min(max(cy, zh / 2), H - zh / 2)
    box = (cx - zw / 2, cy - zh / 2, cx + zw / 2, cy + zh / 2)
    img = frame.convert("RGB").resize((W, H), Image.BICUBIC, box=box)
    # freeze: desaturar y contraste
    for f in FREEZES:
        if f <= t < f + 0.55:
            k = 1 - prog(t, f + .25, f + .55)
            img = ImageEnhance.Color(img).enhance(1 - 0.75 * k); img = ImageEnhance.Contrast(img).enhance(1 + 0.25 * k)
    # light leak
    lx = int(150 + 140 * math.sin(t * .23)); ly = int(300 + 200 * math.sin(t * .17 + 1))
    leak = LEAK.crop((lx, ly, lx + W, ly + H))
    if kind == "light": leak = leak.point(lambda v: v // 3)
    img = ImageChops.screen(img, leak)
    # transiciones (barrido + flash)
    for s in SCENES[1:]:
        tb = s[0]
        if tb - 0.14 <= t <= tb + 0.2:
            u = prog(t, tb - 0.14, tb + 0.2)
            band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            band.alpha_composite(BAND, dest=(int(-900 + u * (W + 900)), 0), source=(0, 200))
            img = ImageChops.screen(img, band.convert("RGB"))
            if abs(t - tb) < 0.06: img = Image.blend(img, Image.new("RGB", (W, H), (235, 255, 240)), 0.55)
    for f in FLASHES:
        if f <= t < f + 0.16:
            img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.8 * (1 - prog(t, f, f + 0.16)))
    # viñeta + grano
    img = ImageChops.multiply(img, VIG)
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    img = ImageChops.add(img, g, 1.0, -14)
    # HUD (fuera de cámara)
    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud)
    d.rounded_rectangle([40, 44, W - 40, 56], 6, fill=(255, 255, 255, 55))
    pw = (W - 80) * clamp(t / DUR)
    if pw > 12: d.rounded_rectangle([40, 44, 40 + pw, 56], 6, fill=GREEN + (255,))
    draw_subs(hud, t)
    if name != "cierre" or t < 45.5:
        paste(hud, logo(120), 48 + 60, H - 190 + 60)
    img = img.convert("RGBA"); img.alpha_composite(hud)
    out = img.convert("RGB")
    if t > DUR - 0.3: out = Image.blend(out, Image.new("RGB", (W, H), (0, 0, 0)), prog(t, DUR - 0.3, DUR))
    return out

if __name__ == "__main__":
    init()
    if sys.argv[1] == "still":
        for tt in sys.argv[2:]:
            render(float(tt)).save(os.path.join(HERE, "stills", f"s_{float(tt):05.2f}.jpg"), quality=88)
        sys.exit()
    f0, f1, outp = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv444p", outp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(render(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
