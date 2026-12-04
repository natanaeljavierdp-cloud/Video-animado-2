import numpy as np, json, math, sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 24
DUR = 70.19
NF = int(math.ceil(DUR * FPS))
BASE = os.path.dirname(os.path.abspath(__file__))
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
DARK = (14, 15, 14); BONE = (247, 245, 240); BLACK = (17, 17, 17)
GREEN = (31, 163, 91); GREY = (138, 138, 138); RED = (217, 59, 48); WHITE = (255, 255, 255)

_f = {}
def F(path, size):
    k = (path, size)
    if k not in _f: _f[k] = ImageFont.truetype(path, size)
    return _f[k]
def FI(w, size): return F(INTER % w, size)

def cl(x, a=0., b=1.): return max(a, min(b, x))
def pr(t, a, b): return cl((t - a) / (b - a))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return 3 * x * x - 2 * x * x * x
def eb(x):
    x = cl(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def money(v, dec=0): return "$" + (f"{v:,.{dec}f}")

# ---------- compositing ----------
def comp(base, img, x, y, alpha=1.0):
    """paste RGBA img with top-left at (x,y), clipped"""
    x, y = int(round(x)), int(round(y))
    if alpha <= 0.003: return
    if alpha < 1:
        img = img.copy(); a = img.getchannel("A").point(lambda v: int(v * alpha)); img.putalpha(a)
    bw, bh = base.size; iw, ih = img.size
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + iw, bw), min(y + ih, bh)
    if x1 <= x0 or y1 <= y0: return
    base.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))

def place(base, img, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.01 or alpha <= 0.003: return
    if abs(scale - 1) > 0.002:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05: img = img.rotate(rot, Image.BICUBIC, expand=True)
    comp(base, img, cx - img.width / 2, cy - img.height / 2, alpha)

_tc = {}
def timg(text, font, fill, glow=None, glow_r=18, stroke=0, sfill=(0, 0, 0), pad=None):
    k = (text, id(font), fill, glow, glow_r, stroke, sfill)
    if k in _tc: return _tc[k]
    pad = pad if pad is not None else (glow_r * 3 if glow else stroke + 4)
    bb = font.getbbox(text, stroke_width=stroke)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    if glow:
        g = Image.new("RGBA", (w, h), glow + (0,))
        g.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(glow_r)).point(lambda v: min(255, int(v * 0.85))))
        g2 = Image.new("RGBA", (w, h), glow + (0,))
        g2.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(glow_r / 3)).point(lambda v: int(v * 0.6)))
        g.alpha_composite(g2); g.alpha_composite(im); im = g
    if len(_tc) > 3000: _tc.clear()
    _tc[k] = im
    return im

def glow_shape(draw_fn, size, color, r=14, strength=1.6):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im))
    g = Image.new("RGBA", size, color + (0,))
    g.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * strength))))
    g.alpha_composite(im); return g

# ---------- backgrounds ----------
def make_bg(col, gridcol, ga, glowcol, ga2):
    bw, bh = W + 240, H + 240
    a = np.zeros((bh, bw, 3), np.float32); a[:] = col
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    g = np.exp(-(((xx - bw * 0.55) / 650) ** 2 + ((yy - bh * 0.42) / 900) ** 2))
    a += g[..., None] * (np.array(glowcol, np.float32) - col) * ga2
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x in range(0, bw, 90): d.line([(x, 0), (x, bh)], fill=gridcol + (ga,), width=2)
    for y in range(0, bh, 90): d.line([(0, y), (bw, y)], fill=gridcol + (ga,), width=2)
    rng = np.random.default_rng(1)
    f = F(MONO, 26)
    for i in range(60):
        x, y = rng.integers(0, bw), rng.integers(0, bh)
        v = rng.integers(100, 99999)
        d.text((x, y), f"{v:,}", font=f, fill=gridcol + (int(ga * 1.3),))
    ov = ov.filter(ImageFilter.GaussianBlur(2.2))  # depth of field on far layer
    im.alpha_composite(ov); return im
BG_DARK = make_bg(DARK, GREEN, 26, GREEN, 0.10)
BG_LIGHT = make_bg(BONE, (190, 186, 178), 70, (230, 240, 232), 0.6)
BG_DARK_LOW = make_bg((10, 11, 10), GREEN, 16, GREEN, 0.05)

def bg(kind, cx, cy):
    src = {"dark": BG_DARK, "light": BG_LIGHT, "low": BG_DARK_LOW}[kind]
    x = int(120 + cx * 0.35); y = int(120 + cy * 0.35)
    return src.crop((x, y, x + W, y + H))

# bokeh foreground sprites
rngb = np.random.default_rng(7)
BOKEH = []
for i in range(9):
    r = int(rngb.integers(20, 60))
    s = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse([r, r, r * 3, r * 3], fill=GREEN + (int(rngb.integers(25, 55)),))
    s = s.filter(ImageFilter.GaussianBlur(r * 0.35))
    BOKEH.append((s, float(rngb.uniform(0, W)), float(rngb.uniform(0, H)), float(rngb.uniform(-12, 12)), float(rngb.uniform(-30, -8))))
def bokeh(cv, t, cx, cy, light=False):
    for s, x, y, vx, vy in BOKEH:
        px = (x + vx * t + cx * 1.8) % (W + 200) - 100; py = (y + vy * t + cy * 1.8) % (H + 200) - 100
        comp(cv, s, px - s.width / 2, py - s.height / 2, 0.5 if light else 1.0)

# ---------- shapes ----------
def car_img():
    S = 2; w, h = 980 * S, 400 * S
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    body = [(20, 250), (40, 200), (160, 175), (300, 90), (420, 70), (600, 72), (720, 160), (900, 185), (955, 215), (960, 280), (940, 310), (30, 310)]
    d.polygon([(x * S, y * S) for x, y in body], fill=255)
    d.rounded_rectangle([20 * S, 230 * S, 960 * S, 320 * S], radius=30 * S, fill=255)
    for wx in (210, 760):
        d.ellipse([(wx - 92) * S, (300 - 92) * S, (wx + 92) * S, (300 + 92) * S], fill=0)
    m = m.resize((980, 400), Image.LANCZOS)
    rim = ImageChops.subtract(m, ImageChops.offset(m, -5, 6))
    out = Image.new("RGBA", (980, 400), (5, 6, 5, 0)); out.putalpha(m)
    glow = Image.new("RGBA", (980, 400), GREEN + (0,)); glow.putalpha(rim.filter(ImageFilter.GaussianBlur(6)).point(lambda v: min(255, v * 3)))
    rimc = Image.new("RGBA", (980, 400), (120, 230, 160, 0)); rimc.putalpha(rim)
    d2 = ImageDraw.Draw(out)
    # windows
    d2.polygon([(320, 100), (420, 84), (500, 84), (500, 168), (200, 178)], fill=(22, 30, 25, 255))
    d2.polygon([(520, 84), (590, 86), (690, 166), (520, 168)], fill=(22, 30, 25, 255))
    for wx in (210, 760):
        d2.ellipse([wx - 78, 222, wx + 78, 378], fill=(8, 8, 8, 255), outline=(60, 70, 64, 255), width=6)
        d2.ellipse([wx - 40, 260, wx + 40, 340], fill=(30, 34, 32, 255), outline=(90, 110, 98, 255), width=4)
    out.alpha_composite(glow); out.alpha_composite(rimc)
    return out
CAR = car_img()

def tag_img(text, col, glow=None, w=860, h=280):
    k = ("tag", text, col, glow)
    if k in _tc: return _tc[k]
    pad = 60
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(pad + 90, pad), (pad + w, pad), (pad + w, pad + h), (pad + 90, pad + h), (pad, pad + h / 2)]
    d.polygon(pts, fill=(242, 239, 230, 255))
    d.ellipse([pad + 50, pad + h / 2 - 18, pad + 86, pad + h / 2 + 18], fill=(20, 20, 20, 255))
    d.line([(pad + 110, pad + 18), (pad + w - 18, pad + 18)], fill=(200, 196, 188, 255), width=3)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(20)).point(lambda v: v // 2))
    sh = ImageChops.offset(sh, 10, 18); sh.alpha_composite(im); im = sh
    f = F(MONO, 150 if len(text) <= 6 else 128)
    ti = timg(text, f, col, glow=glow, glow_r=14)
    comp(im, ti, pad + 90 + (w - 90) / 2 - ti.width / 2, pad + h / 2 - ti.height / 2)
    _tc[k] = im; return im

def stamp_img(text, size=92, col=RED):
    k = ("stamp", text, size)
    if k in _tc: return _tc[k]
    f = FI("Black", size); bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = 70; bw, bh = tw + 80, th + 70
    im = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=18, outline=col + (255,), width=12)
    d.text((pad + 40 - bb[0], pad + 35 - bb[1]), text, font=f, fill=col + (255,))
    rng = np.random.default_rng(len(text))
    n = (rng.random((im.height, im.width)) > 0.12).astype(np.uint8) * 255
    n = Image.fromarray(n).filter(ImageFilter.GaussianBlur(1.2))
    a = ImageChops.multiply(im.getchannel("A"), n); im.putalpha(a)
    g = Image.new("RGBA", im.size, (255, 60, 50, 0)); g.putalpha(a.filter(ImageFilter.GaussianBlur(16)))
    g.alpha_composite(im); _tc[k] = g; return g

def stamp(cv, text, cx, cy, t, t0, rot=-9, size=92):
    if t < t0: return
    p = pr(t, t0, t0 + 0.16)
    sc = 2.4 - 1.4 * eo(p)
    place(cv, stamp_img(text, size), cx, cy, sc, cl(p * 1.5), rot)

def anchor_img():
    S = 2; w, h = 520 * S, 640 * S
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    cx = w // 2
    d.ellipse([cx - 62 * S, 10 * S, cx + 62 * S, 134 * S], fill=255)
    d.ellipse([cx - 32 * S, 40 * S, cx + 32 * S, 104 * S], fill=0)
    d.rounded_rectangle([cx - 26 * S, 120 * S, cx + 26 * S, 560 * S], radius=12 * S, fill=255)
    d.rounded_rectangle([cx - 160 * S, 180 * S, cx + 160 * S, 222 * S], radius=20 * S, fill=255)
    d.ellipse([cx - 190 * S, 170 * S, cx - 130 * S, 232 * S], fill=255)
    d.ellipse([cx + 130 * S, 170 * S, cx + 190 * S, 232 * S], fill=255)
    d.arc([cx - 230 * S, 160 * S, cx + 230 * S, 610 * S], 20, 160, fill=255, width=46 * S)
    d.polygon([(cx - 250 * S, 330 * S), (cx - 170 * S, 420 * S), (cx - 235 * S, 450 * S)], fill=255)
    d.polygon([(cx + 250 * S, 330 * S), (cx + 170 * S, 420 * S), (cx + 235 * S, 450 * S)], fill=255)
    m = m.resize((520, 640), Image.LANCZOS)
    yy, xx = np.mgrid[0:640, 0:520].astype(np.float32)
    shade = 0.55 + 0.45 * np.cos((xx - 210) / 260 * 1.6) * (1 - yy / 1400)
    col = np.stack([200 * shade, 206 * shade, 203 * shade], -1).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(col).convert("RGBA"); im.putalpha(m)
    rim = ImageChops.subtract(m, ImageChops.offset(m, -4, 5))
    rc = Image.new("RGBA", im.size, (140, 240, 180, 0)); rc.putalpha(rim)
    g = Image.new("RGBA", im.size, GREEN + (0,)); g.putalpha(rim.filter(ImageFilter.GaussianBlur(8)).point(lambda v: min(255, v * 3)))
    im.alpha_composite(rc); g.alpha_composite(im); return g
ANCHOR = anchor_img()

def arrow_img(length, col, width=46, glow=True):
    k = ("arrow", length, col, width)
    if k in _tc: return _tc[k]
    pad = 50; w = width * 3 + pad * 2; h = length + pad * 2
    def dr(d):
        cx = w / 2
        d.rectangle([cx - width / 2, pad, cx + width / 2, pad + length - width * 1.6], fill=col + (255,))
        d.polygon([(cx - width * 1.5, pad + length - width * 1.8), (cx + width * 1.5, pad + length - width * 1.8), (cx, pad + length)], fill=col + (255,))
    im = glow_shape(dr, (int(w), int(h)), col, r=16, strength=2.2) if glow else None
    _tc[k] = im; return im

LOGO = Image.open(os.path.join(BASE, "logo.png")).convert("RGBA")
LOGO_S = LOGO.resize((118, 118), Image.LANCZOS)
halo = Image.new("RGBA", (178, 178), (0, 0, 0, 0)); ImageDraw.Draw(halo).ellipse([30, 34, 148, 152], fill=(255, 255, 255, 60))
halo = halo.filter(ImageFilter.GaussianBlur(10))
LOGO_SMALL = halo.copy(); LOGO_SMALL.alpha_composite(LOGO_S, (30, 30))
LOGO_BIG = LOGO.resize((420, 420), Image.LANCZOS)

# ---------- timeline ----------
SUBS = json.load(open(os.path.join(BASE, "subs.json")))
FREEZES = [3.12, 10.48, 15.72, 27.5, 54.58, 61.8, 64.36]
CUTS = [5.94, 12.2, 20.64, 28.06, 37.04, 45.58, 57.88, 65.38]
SCENES = [(0, "s1"), (5.94, "s2a"), (12.2, "s2b"), (20.64, "s3"), (28.06, "s4"), (37.04, "s5"), (45.58, "s6"), (57.88, "s7"), (65.38, "s8")]

def cam_time(t):
    tc = t
    for f in FREEZES: tc -= cl(t - f, 0, 0.55)
    return tc
def camera(t):
    tc = cam_time(t)
    cx = math.sin(tc * 0.45) * 26 + math.sin(tc * 1.3) * 6
    cy = math.cos(tc * 0.33) * 22
    sx = sy = 0
    for f in FREEZES:
        if 0 <= t - f < 0.35:
            a = (1 - (t - f) / 0.35) * 18
            sx += math.sin(t * 97) * a; sy += math.cos(t * 83) * a
    return cx, cy, sx, sy

# ---------- scenes ----------
def s1(t, cv, cx, cy):
    # car silhouette slides in with light sweep
    p = eo(pr(t, 0, 1.6))
    place(cv, CAR, 540 + cx * 0.8 - 120 * (1 - p), 1330 + cy * 0.8, 1.0 + 0.04 * t / 6, p)
    # floor reflection line
    d = ImageDraw.Draw(cv)
    d.line([(0, 1545 + cy * 0.8), (W, 1545 + cy * 0.8)], fill=GREEN + (90,), width=3)
    # tag
    if t >= 1.9:
        pt = eb(pr(t, 1.9, 2.45))
        y = 760 + cy - 80 * (1 - pt)
        # string from tag to car
        d.line([(420 + cx, y + 60), (330 + cx, 1240 + cy * 0.8)], fill=(200, 196, 188, 200), width=4)
        if t < 3.96:
            img = tag_img("$10,000", BLACK)
        else:
            v = 10000 - 150 * eo(pr(t, 4.05, 4.85))
            img = tag_img(money(round(v)), GREEN, glow=(60, 255, 140))
        sw = pr(t, 3.96, 4.15)
        sc = (0.4 + 0.6 * pt) * (1 + 0.06 * math.exp(-max(0, t - 4.0) * 6) if t > 4 else 1)
        place(cv, img, 540 + cx, y, sc * (1 - 0.15 * math.sin(math.pi * sw)), cl(pt * 2), -3 + 3 * pt)
        if 2.9 <= t < 4.05:
            ps = eo(pr(t, 2.95, 3.2))
            x0, x1 = 240 + cx, 240 + cx + 640 * ps
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.line([(x0, y + 20), (x1, y - 25)], fill=RED + (255,), width=22)
            g = lay.filter(ImageFilter.GaussianBlur(14)); cv.alpha_composite(g); cv.alpha_composite(g); cv.alpha_composite(lay)
            stamp(cv, "NUNCA", 560 + cx, 1010 + cy, t, 3.12, -10, 110)
        if t >= 4.6:
            ft = timg("PRECIO EXACTO", FI("Black", 46), GREEN, glow=GREEN, glow_r=10)
            place(cv, ft, 540 + cx, 560 + cy, 1, pr(t, 4.6, 5.0))

def line_chart(cv, x0, y0, w, h, pts, prog, col, width=8, dot=True):
    n = len(pts); k = prog * (n - 1)
    P = [(x0 + w * i / (n - 1), y0 + h - h * pts[i]) for i in range(n)]
    i = int(k); f = k - i
    seg = P[:i + 1]
    if i + 1 < n: seg.append((P[i][0] + (P[i + 1][0] - P[i][0]) * f, P[i][1] + (P[i + 1][1] - P[i][1]) * f))
    if len(seg) < 2: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line(seg, fill=col + (255,), width=width, joint="curve")
    if dot: d.ellipse([seg[-1][0] - 14, seg[-1][1] - 14, seg[-1][0] + 14, seg[-1][1] + 14], fill=col + (255,))
    g = lay.filter(ImageFilter.GaussianBlur(10)); cv.alpha_composite(g); cv.alpha_composite(lay)
    return seg[-1]

CH1 = [0.05, 0.12, 0.09, 0.2, 0.18, 0.3, 0.27, 0.42, 0.38, 0.55, 0.52, 0.7, 0.66, 0.85, 0.95]
def s2a(t, cv, cx, cy):
    if t < 10.4:
        d = ImageDraw.Draw(cv)
        x0, y0, w, h = 120 + cx, 820 + cy, 840, 560
        for i in range(5):
            d.line([(x0, y0 + h * i / 4), (x0 + w, y0 + h * i / 4)], fill=(60, 70, 64, 255), width=2)
        f = F(MONO, 26)
        for i, v in enumerate(["10,000", "9,900", "9,850", "9,800", "9,700"]):
            pass
        end = line_chart(cv, x0, y0, w, h, CH1, eio(pr(t, 6.0, 9.0)), GREEN)
        pt = eo(pr(t, 7.6, 8.1))
        place(cv, timg("+ DINERO", FI("Black", 120), GREEN, glow=GREEN, glow_r=16), 540 + cx * 1.2, 650 + cy * 1.2, 0.8 + 0.2 * eb(pt), pt)
        pb = eo(pr(t, 8.8, 9.2))
        place(cv, timg("EN TU BOLSILLO", F(MONO, 52), WHITE), 540 + cx * 1.2, 1500 + cy * 1.2, 1, pb)
        place(cv, timg("$9,850", F(MONO, 60), GREEN, glow=GREEN, glow_r=8), 540 + cx, 1600 + cy, 1, eo(pr(t, 6.1, 6.6)))
    else:
        p = pr(t, 10.48, 10.64)
        sc = 1.7 - 0.7 * eo(p) + 0.03 * (t - 10.48)
        place(cv, timg("ANCLAJE", FI("Black", 190), WHITE, glow=(80, 90, 85), glow_r=20), 540 + cx * 0.5, 860 + cy * 0.5, sc, cl(p * 2))
        p2 = pr(t, 11.4, 11.55)
        place(cv, timg("PRECISO", FI("Black", 190), GREEN, glow=GREEN, glow_r=22), 540 + cx * 0.5, 1070 + cy * 0.5, sc * (1.5 - 0.5 * eo(p2)), cl(p2 * 2))
        d = ImageDraw.Draw(cv); lw = 760 * eo(pr(t, 10.6, 11.2))
        d.line([(540 - lw / 2 + cx * 0.5, 1200 + cy * 0.5), (540 + lw / 2 + cx * 0.5, 1200 + cy * 0.5)], fill=GREEN + (255,), width=6)

ORBIT = ["$9,850", "$9,800", "$9,900", "$9,750", "$9,820", "$9,880"]
def s2b(t, cv, cx, cy):
    d = ImageDraw.Draw(cv)
    # negotiation table in perspective
    ty = 1370 + cy * 0.9
    tab = [(250 + cx * 0.9, ty), (830 + cx * 0.9, ty), (1250, H + 40), (-170, H + 40)]
    d.polygon(tab, fill=(24, 27, 25, 255))
    for i in range(1, 8):
        yy = ty + (H + 40 - ty) * (i / 8) ** 1.5
        d.line([(0, yy), (W, yy)], fill=(34, 38, 35, 255), width=2)
    d.line(tab[:2], fill=GREEN + (230,), width=5)
    # two chairs hint / papers
    d.polygon([(330 + cx, ty + 70), (500 + cx, ty + 60), (520 + cx, ty + 150), (320 + cx, ty + 165)], fill=(220, 218, 210, 200))
    place(cv, timg("MESA DE NEGOCIACIÓN", F(MONO, 30), GREY), 540 + cx, ty + 300, 1, pr(t, 12.4, 13.0))
    # anchor drop
    ld = 15.72
    if t < 15.3: ay = None
    else:
        p = pr(t, 15.3, ld); ay = -400 + (ty - 200 + 400) * p * p
        if t > ld: ay = ty - 200 + 10 * math.exp(-(t - ld) * 8) * math.sin((t - ld) * 40)
    # pre-anchor: "primer número" text
    if t < 15.5:
        pn = eo(pr(t, 13.6, 14.1))
        place(cv, timg("1er NÚMERO", FI("Black", 96), WHITE), 540 + cx, 760 + cy, 0.8 + 0.2 * pn, pn * (1 - pr(t, 15.2, 15.5)))
        place(cv, timg("$9,850", F(MONO, 150), GREEN, glow=GREEN, glow_r=14), 540 + cx, 950 + cy, 0.8 + 0.2 * pn, pn * (1 - pr(t, 15.2, 15.5)))
    if ay is not None:
        ax = 540 + cx * 0.9
        if t > ld:
            # dust burst
            pd = pr(t, ld, ld + 0.6)
            for k in range(14):
                a = math.pi * (k / 13)
                r = 40 + 260 * eo(pd)
                d.ellipse([ax + math.cos(a) * r - 6, ty - math.sin(a) * r * 0.25 - 6, ax + math.cos(a) * r + 6, ty - math.sin(a) * r * 0.25 + 6], fill=(140, 150, 145, int(200 * (1 - pd))))
            # green lines to orbiting numbers
            pl = eo(pr(t, 16.2, 17.4))
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            nodes = []
            for i, s in enumerate(ORBIT):
                ang = i / len(ORBIT) * 2 * math.pi + (t - 16) * 0.35
                nx = ax + math.cos(ang) * 360; ny = 640 + cy + math.sin(ang) * 250
                nodes.append((nx, ny, s, ang))
                ox, oy = ax, ay - 150
                dl.line([(ox, oy), (ox + (nx - ox) * pl, oy + (ny - oy) * pl)], fill=GREEN + (255,), width=4)
            g = lay.filter(ImageFilter.GaussianBlur(8)); cv.alpha_composite(g); cv.alpha_composite(lay)
            for nx, ny, s, ang in nodes:
                place(cv, timg(s, F(MONO, 58), WHITE, glow=GREEN, glow_r=10), nx, ny, 0.85 + 0.15 * math.sin(ang), pr(t, 16.6, 17.6))
            if t > 18.4:
                pp = eo(pr(t, 18.5, 19.0))
                place(cv, timg("NO TODOS PESAN IGUAL", FI("Black", 64), GREEN, glow=GREEN, glow_r=10), 540 + cx, 1290 + cy, 1, pp)
        place(cv, ANCHOR, ax, ay, 0.65, 1)

def s3(t, cv, cx, cy):
    drop = eo(pr(t, 25.85, 26.2))
    bob = math.sin(t * 2.2) * 22 * (1 - drop)
    y = 940 + cy + bob + 230 * drop
    if t < 25.9: txt, col, gl = "$10,000", WHITE, (120, 130, 125)
    else:
        v = 10000 - 2000 * eo(pr(t, 25.9, 27.4)); txt, col, gl = money(round(v / 10) * 10), RED, RED
    pin = eo(pr(t, 21.8, 22.4))
    alpha = pin * (0.72 + 0.12 * math.sin(t * 3)) if t < 25.9 else 1
    place(cv, timg(txt, F(MONO, 200), col, glow=gl, glow_r=18), 480 + cx, y, 0.9 + 0.1 * pin, alpha, math.sin(t * 1.4) * 2.5 * (1 - drop))
    if t < 21.8:
        place(cv, timg("NÚMERO REDONDO", FI("Black", 90), WHITE), 540 + cx, 900 + cy, 1, eo(pr(t, 20.7, 21.2)) * (1 - pr(t, 21.5, 21.8)))
    pi = eo(pr(t, 23.4, 23.8))
    if t < 25.7:
        place(cv, timg("¿INVENTADO?", FI("Black", 64), GREY), 480 + cx * 1.3, 700 + cy * 1.3 + bob * 0.5, 0.9 + 0.1 * pi, pi)
    # feather-light particles
    d = ImageDraw.Draw(cv)
    for k in range(18):
        px = (k * 137 + t * 30) % W; py = (k * 311 - t * 50 * (1 + k % 3)) % H
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(200, 210, 205, 70))
    if t >= 25.6:
        pa = eo(pr(t, 25.6, 25.9))
        place(cv, arrow_img(520, RED), 900 + cx, 620 + cy + 280 * pa, 1, cl(pa * 2))
    if t >= 26.76:
        pb = eb(pr(t, 26.76, 27.0))
        bub = bubble("Te doy 8 mil")
        place(cv, bub, 470 + cx * 1.2, 650 + cy * 1.2, pb, cl(pb * 2))
    stamp(cv, "REBAJA GRANDE", 540 + cx, 1480 + cy, t, 27.5, -8, 96)

def bubble(text):
    k = ("bub", text)
    if k in _tc: return _tc[k]
    f = FI("ExtraBold", 72); bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 110, bb[3] - bb[1] + 90
    im = Image.new("RGBA", (w + 40, h + 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], radius=46, fill=(250, 250, 247, 255))
    d.polygon([(120, 20 + h - 4), (200, 20 + h - 4), (110, 20 + h + 60)], fill=(250, 250, 247, 255))
    d.text((20 + 55 - bb[0], 20 + 45 - bb[1]), text, font=f, fill=BLACK)
    _tc[k] = im; return im

CALC = ["10,000 x 0.985 = 9,850", "prom. mercado: 9,862", "comp. A: 9,790", "comp. B: 9,910", "km: 48,200", "ajuste: -150", "año: 2021", "Δ precio: -1.5%"]
CALC_POS = [(80, 520), (80, 1110), (90, 1180), (640, 1180), (80, 600), (640, 1110), (80, 680), (640, 690)]
CH2 = [0.3, 0.42, 0.38, 0.5, 0.47, 0.58, 0.52, 0.6, 0.57, 0.62]
def paper(w, h, rot, seed):
    k = ("paper", w, h, rot, seed)
    if k in _tc: return _tc[k]
    im = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([40, 40, 40 + w, 40 + h], fill=(255, 255, 255, 255))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: v // 4))
    sh = ImageChops.offset(sh, 8, 12); sh.alpha_composite(im); im = sh; d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    d.rectangle([70, 70, 70 + w * 0.5, 92], fill=(60, 60, 60, 255))
    for i in range(int((h - 120) / 30)):
        d.rectangle([70, 120 + i * 30, 70 + (w - 60) * rng.uniform(0.5, 1), 130 + i * 30], fill=(205, 205, 200, 255))
    im = im.rotate(rot, Image.BICUBIC, expand=True); _tc[k] = im; return im

def s4(t, cv, cx, cy):
    # research sheets behind (far layer)
    pp = eo(pr(t, 32.4, 33.2))
    place(cv, paper(320, 420, 8, 1), 90 + cx * 0.5 - 200 * (1 - pp), 1000 + cy * 0.5, 1, pp * 0.8)
    place(cv, paper(320, 420, -6, 2), 1000 + cx * 0.5 + 200 * (1 - pp), 980 + cy * 0.5, 1, pp * 0.8)
    # market chart panel
    if t > 32.6:
        d = ImageDraw.Draw(cv)
        x0, y0 = 600 + cx * 0.7, 450 + cy * 0.7
        d.rounded_rectangle([x0, y0, x0 + 400, y0 + 240], radius=14, fill=(255, 255, 255, int(255 * pp)), outline=(210, 206, 200, 255), width=2)
        line_chart(cv, x0 + 25, y0 + 40, 350, 170, CH2, eio(pr(t, 32.8, 33.8)), GREEN, 6, False)
        place(cv, timg("MERCADO", F(MONO, 24), GREY), x0 + 75, y0 + 30, 1, pp)
    # calculations
    for i, (s, (x, y)) in enumerate(zip(CALC, CALC_POS)):
        a = pr(t, 31.3 + i * 0.12, 31.6 + i * 0.12)
        if a > 0:
            im = timg(s, F(MONO, 32), (110, 110, 105))
            comp(cv, im, x + cx * 1.3, y + cy * 1.3, a)
    # main number
    pin = eo(pr(t, 29.1, 29.5))
    nudge = 28 * eo(pr(t, 34.9, 35.3))
    v = 9850 if t < 34.9 else 9850
    place(cv, timg("$9,850", F(MONO, 210), BLACK), 540 + cx, 930 + cy + nudge, 0.85 + 0.15 * pin, pin)
    d = ImageDraw.Draw(cv); lw = 640 * eo(pr(t, 29.4, 29.9))
    d.line([(540 - lw / 2 + cx, 1050 + cy + nudge), (540 + lw / 2 + cx, 1050 + cy + nudge)], fill=GREEN + (255,), width=8)
    if t < 29.1:
        place(cv, timg("NÚMERO EXACTO", FI("Black", 90), BLACK), 540 + cx, 930 + cy, 1, eo(pr(t, 28.15, 28.5)) * (1 - pr(t, 28.8, 29.1)))
    # small counter-offer arrow
    if t > 34.6:
        pa = eo(pr(t, 34.6, 34.95))
        place(cv, arrow_img(130, GREEN, 24), 540 + cx, 745 + cy + 20 * pa, 1, pa)
        place(cv, timg("contraoferta", F(MONO, 28), (90, 90, 90)), 700 + cx, 760 + cy, 1, pa)
    # comparison bars
    if t > 35.4:
        bx, by = 90 + cx, 1340 + cy
        pa = eo(pr(t, 35.5, 36.2)); pb = eo(pr(t, 36.0, 36.6))
        place(cv, timg("REBAJA CON NÚMERO REDONDO", F(MONO, 30), (70, 70, 70)), bx + 250, by, 1, pr(t, 35.4, 35.7))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle([bx, by + 35, bx + 20 + 820 * pa, by + 125], radius=10, fill=RED + (255,))
        g = lay.filter(ImageFilter.GaussianBlur(14)); cv.alpha_composite(g); cv.alpha_composite(lay)
        if pa > 0.8: place(cv, timg("-$2,000", F(MONO, 52), WHITE), bx + 700, by + 80, 1, pr(t, 35.9, 36.1))
        place(cv, timg("REBAJA CON NÚMERO EXACTO", F(MONO, 30), (70, 70, 70)), bx + 250, by + 190, 1, pr(t, 35.9, 36.2))
        ImageDraw.Draw(cv).rounded_rectangle([bx, by + 225, bx + 20 + 170 * pb, by + 315], radius=10, fill=GREEN + (255,))

DOC = None
def doc_img():
    w, h = 900, 1180
    im = Image.new("RGBA", (w, h), (250, 248, 242, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(200, 196, 188, 255), width=3)
    d.text((w / 2, 80), "UNIVERSIDAD DE COLUMBIA", font=F(SERIF, 46), fill=BLACK, anchor="mm")
    d.text((w / 2, 140), "Escuela de Negocios · Estudio de negociación", font=F(SERIF_R, 26), fill=(90, 90, 90), anchor="mm")
    d.line([(60, 180), (w - 60, 180)], fill=(60, 60, 60), width=2)
    d.text((60, 210), "Primeras ofertas exactas vs. redondas", font=F(SERIF, 34), fill=BLACK)
    rng = np.random.default_rng(5)
    for i in range(9):
        d.rectangle([60, 280 + i * 30, 60 + (w - 120) * rng.uniform(0.6, 1), 290 + i * 30], fill=(195, 192, 185))
    d.text((60, 580), "Figura 1. Rebaja de la contraoferta", font=F(SERIF, 28), fill=BLACK)
    # axes
    d.line([(140, 640), (140, 1060), (820, 1060)], fill=(60, 60, 60), width=3)
    d.text((70, 850), "Rebaja", font=F(SERIF_R, 24), fill=(80, 80, 80), anchor="mm")
    for i in range(1, 5): d.line([(140, 1060 - i * 95), (820, 1060 - i * 95)], fill=(225, 222, 215), width=1)
    return im
DOC = doc_img()

def s5(t, cv, cx, cy):
    p0 = eo(pr(t, 37.04, 37.6))
    doc = DOC.copy(); d = ImageDraw.Draw(doc)
    # bars inside doc
    pa = eo(pr(t, 40.2, 41.0)); pb = eo(pr(t, 41.2, 41.9))
    d.rectangle([230, 1060 - 360 * pa, 410, 1060], fill=RED)
    d.rectangle([560, 1060 - 110 * pb, 740, 1060], fill=GREEN)
    d.text((320, 1095), "Oferta redonda", font=F(SERIF, 26), fill=BLACK, anchor="mm")
    d.text((650, 1095), "Oferta exacta", font=F(SERIF, 26), fill=BLACK, anchor="mm")
    if t > 42.8:
        pm = eo(pr(t, 42.8, 43.2))
        d.text((650, 1060 - 110 - 50), "MUCHO MENOS", font=FI("Black", 40), fill=GREEN + (int(255 * pm),), anchor="mm")
    zoom = 0.98 + 0.05 * pr(t, 37, 45.5)
    dx, dy = 540 + cx * 0.8, 1000 + cy * 0.8 + 120 * (1 - p0)
    sc = zoom
    di = doc.resize((int(900 * sc), int(1180 * sc)), Image.BICUBIC).rotate(-1.5, Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", (di.width + 80, di.height + 80), (0, 0, 0, 0))
    sh.putalpha(Image.new("L", sh.size, 0)); dd = ImageDraw.Draw(sh); dd.rectangle([40, 40, 40 + di.width, 40 + di.height], fill=(0, 0, 0, 140))
    sh = sh.filter(ImageFilter.GaussianBlur(24))
    comp(cv, sh, dx - sh.width / 2 + 14, dy - sh.height / 2 + 24, p0)
    comp(cv, di, dx - di.width / 2, dy - di.height / 2, p0)
    # magnifier path
    if t > 37.6:
        if t < 39.6:
            k = eio(pr(t, 37.6, 39.4)); mx, my = 260 + 520 * k, 440 + 40 * math.sin(k * 6)
        elif t < 42.4:
            k = eio(pr(t, 39.6, 40.8)); mx, my = 780 - 400 * k, 480 + 600 * k
        else:
            k = eio(pr(t, 42.4, 43.0)); mx, my = 380 + 270 * k, 1080 + 40 * k
        mx += cx * 0.8; my += cy * 0.8
        R = 130
        src = cv.crop((int(mx - R / 1.5), int(my - R / 1.5), int(mx + R / 1.5), int(my + R / 1.5))).resize((2 * R, 2 * R), Image.BICUBIC)
        m = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
        src.putalpha(ImageChops.multiply(src.getchannel("A"), m))
        a = pr(t, 37.6, 38.0)
        comp(cv, src, mx - R, my - R, a)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.line([(mx + R * 0.72, my + R * 0.72), (mx + R * 1.6, my + R * 1.6)], fill=(30, 30, 30, 255), width=34)
        dl.ellipse([mx - R, my - R, mx + R, my + R], outline=(40, 40, 40, 255), width=16)
        dl.ellipse([mx - R + 6, my - R + 6, mx + R - 6, my + R - 6], outline=(170, 175, 172, 255), width=4)
        dl.arc([mx - R + 30, my - R + 30, mx + R - 30, my + R - 30], 200, 250, fill=(255, 255, 255, 160), width=8)
        comp(cv, lay, 0, 0, a)

def house_img():
    w, h = 900, 760
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(130, 300), (450, 60), (770, 300)], fill=(6, 8, 7, 255))
    d.rectangle([180, 290, 720, 600], fill=(6, 8, 7, 255))
    d.rectangle([600, 110, 660, 230], fill=(6, 8, 7, 255))
    for x in (250, 560):
        d.rectangle([x, 360, x + 90, 450], fill=(60, 120, 80, 255))
    d.rectangle([410, 430, 490, 600], fill=(30, 50, 38, 255))
    d.line([(130, 300), (450, 60), (770, 300)], fill=GREEN + (255,), width=6)
    g = im.filter(ImageFilter.GaussianBlur(10)); g.alpha_composite(im)
    # sign
    d = ImageDraw.Draw(g)
    d.rectangle([140, 520, 156, 760], fill=(200, 196, 188, 255))
    d.rectangle([90, 470, 570, 700], fill=(242, 239, 230, 255), outline=(20, 20, 20, 255), width=6)
    d.text((330, 520), "SE VENDE", font=FI("Black", 46), fill=BLACK, anchor="mm")
    d.text((330, 620), "$347,900", font=F(MONO, 82), fill=(15, 120, 64), anchor="mm")
    return g
HOUSE = house_img()

def s6(t, cv, cx, cy):
    if t < 48.4:
        p = eo(pr(t, 45.6, 46.3))
        place(cv, timg("LAS TIENDAS", FI("Black", 120), WHITE), 540 + cx, 880 + cy, 1, p * (1 - pr(t, 48.0, 48.4)))
        place(cv, timg("LO SABEN", FI("Black", 120), GREEN, glow=GREEN, glow_r=14), 540 + cx, 1030 + cy, 1, eo(pr(t, 46.85, 47.2)) * (1 - pr(t, 48.0, 48.4)))
        return
    fz = cam_time(t)
    # tag $19.97
    pt = eo(pr(t, 48.5, 49.0))
    move = eio(pr(t, 50.9, 51.5))
    z = 1.0 + 0.04 * (fz - 48.5)
    tx, ty = 540 + cx - 250 * move, 900 + cy - 300 * move
    tg = tag_img("$19.97", (15, 120, 64), w=620, h=250)
    place(cv, tg, tx, ty, (0.8 + 0.2 * pt) * z * (1 - 0.45 * move), pt, -8)
    if t > 51.0:
        ph = eo(pr(t, 51.1, 51.7))
        hz = 0.9 + 0.035 * (fz - 51.1)
        place(cv, HOUSE, 560 + cx * 1.1 + 150 * move, 1180 + cy + 200 * (1 - ph), hz, ph)
    stamp(cv, "NO ES CASUALIDAD", 540 + cx * 0.3, 1000 + cy * 0.3, t, 54.58, -8, 84)
    if t > 55.3:
        pd = eo(pr(t, 55.34, 55.7))
        place(cv, timg("Diseñado para que", FI("ExtraBold", 66), WHITE), 540, 1600, 1, pd)
        place(cv, timg("no regatees", FI("Black", 84), RED, glow=RED, glow_r=14), 540, 1700, 1, eo(pr(t, 56.7, 57.0)))

CARDS = [("TU SUELDO", 3000, 3140, 59.6), ("TU CARRO", 10000, 9850, 60.4), ("TU RENTA", 1200, 1185, 61.0)]
def card_bg():
    im = Image.new("RGBA", (940, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 939, 199], radius=26, fill=(22, 25, 23, 240), outline=GREEN + (200,), width=3)
    return im
CARD = card_bg()
def s7(t, cv, cx, cy):
    ph = eo(pr(t, 57.9, 58.4))
    place(cv, timg("LA PRÓXIMA VEZ QUE NEGOCIES", F(MONO, 40), GREY), 540 + cx * 0.6, 560 + cy * 0.6, 1, ph)
    for i, (lab, a, b, t0) in enumerate(CARDS):
        if t < t0 - 0.05: continue
        p = eo(pr(t, t0 - 0.05, t0 + 0.3))
        y = 730 + i * 235 + cy * 0.8; x = 540 + cx * 0.8 + 700 * (1 - p)
        place(cv, CARD, x, y, 1, p)
        comp(cv, timg(lab, FI("Black", 56), WHITE), x - 440, y - 36, p)
        m = eio(pr(t, t0 + 0.4, t0 + 0.95))
        v = a + (b - a) * m
        col = GREY if m < 1 else GREEN
        im = timg(money(round(v)), F(MONO, 74), col, glow=(GREEN if m >= 1 else None), glow_r=10)
        comp(cv, im, x + 440 - im.width + (30 if m >= 1 else 0), y - im.height / 2, p)
    if t > 61.8:
        p = pr(t, 61.8, 61.95)
        place(cv, timg("NO REDONDEES.", FI("Black", 120), WHITE), 540 + cx * 0.4, 1480 + cy * 0.4, 1.6 - 0.6 * eo(p), cl(p * 2))
    if t > 64.36:
        p = pr(t, 64.36, 64.5)
        place(cv, timg("DEFIÉNDELO.", FI("Black", 140), GREEN, glow=GREEN, glow_r=20), 540 + cx * 0.4, 1650 + cy * 0.4, 1.6 - 0.6 * eo(p), cl(p * 2))

def s8(t, cv, cx, cy):
    p = eo(pr(t, 65.4, 66.0))
    # green ring glow behind logo
    place(cv, RING, 540 + cx * 0.5, 960 + cy * 0.5, 0.9 + 0.1 * p, p)
    place(cv, LOGO_BIG, 540 + cx * 0.5, 960 + cy * 0.5, 0.85 + 0.15 * p, p)
    pt = eo(pr(t, 65.8, 66.4))
    place(cv, timg("DINERO SIN FILTRO", FI("Black", 86), WHITE), 540 + cx * 0.5, 1280 + cy * 0.5, 1, pt)
    pt2 = eo(pr(t, 67.0, 67.5))
    place(cv, timg("FINANZAS SIN ADORNOS", F(MONO, 34), GREEN), 540 + cx * 0.5, 1370 + cy * 0.5, 1, pt2)
RING = glow_shape(lambda d: d.ellipse([90, 90, 590, 590], outline=GREEN + (255,), width=6), (680, 680), GREEN, 26, 2.5)

SCN = {"s1": (s1, "dark"), "s2a": (s2a, "dark"), "s2b": (s2b, "dark"), "s3": (s3, "dark"), "s4": (s4, "light"),
       "s5": (s5, "dark"), "s6": (s6, "low"), "s7": (s7, "dark"), "s8": (s8, "dark")}

# ---------- post overlays ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.62 * np.clip(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1) ** 1.3)[..., None]
GRAIN = [np.random.default_rng(i).normal(0, 4.0, (H // 2, W // 2)).astype(np.float32) for i in range(8)]
def beam_layer():
    d = (xx * 0.5 + yy * 0.86)  # direction
    perp = (xx * 0.86 - yy * 0.5)
    return perp
PERP = beam_layer()
del yy, xx

def post(arr, t, kind):
    f = arr.astype(np.float32)
    # haz de luz diagonal
    c = 300 + 160 * math.sin(t * 0.25)
    beam = np.exp(-((PERP - c) / 140) ** 2) * (0.10 if kind != "light" else 0.05)
    f += beam[..., None] * np.array([150, 255, 190], np.float32)
    # light leak verde (movimiento)
    lx = W * (0.85 + 0.25 * math.sin(t * 0.37)); ly = H * (0.15 + 0.12 * math.cos(t * 0.29))
    sub = 8
    gy, gx = np.mgrid[0:H:sub, 0:W:sub].astype(np.float32)
    leak = np.exp(-(((gx - lx) / 420) ** 2 + ((gy - ly) / 520) ** 2)) * (0.32 if kind != "light" else 0.18)
    leak = np.repeat(np.repeat(leak, sub, 0), sub, 1)[:H, :W]
    f += leak[..., None] * np.array([40, 220, 110], np.float32)
    f *= VIG if kind != "light" else (0.55 + 0.45 * VIG)
    g = GRAIN[int(t * FPS) % 8]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    f += g[..., None]
    return f.clip(0, 255).astype(np.uint8)

def transitions(cv, t):
    d = ImageDraw.Draw(cv)
    for c in CUTS:
        dt = t - c
        if -0.2 <= dt <= 0.12:
            p = (dt + 0.2) / 0.32
            x = -700 + 2500 * p
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.polygon([(x, 0), (x + 420, 0), (x - 200, H), (x - 620, H)], fill=(10, 12, 10, 255))
            dl.polygon([(x + 420, 0), (x + 470, 0), (x - 150, H), (x - 200, H)], fill=GREEN + (255,))
            cv.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
    flashes = [(c, 0.55) for c in CUTS] + [(f, 0.45) for f in FREEZES]
    a = 0
    for c, s in flashes:
        dt = t - c
        if 0 <= dt < 0.3: a = max(a, s * (1 - dt / 0.3) ** 2)
    if a > 0: cv.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * a))))

GREENW = {"carro", "9,850", "dinero", "bolsillo", "anclaje", "preciso", "ancla", "exacto", "cuentas", "investigaste", "mercado", "pequeña", "columbia",
          "menos", "19.97", "347,900", "sueldo", "renta", "defiéndelo", "sin", "filtro", "comprobaron", "precios"}
REDW = {"nunca", "10,000", "inventaste", "bajarte", "bastante", "8,000", "redondo", "casualidad", "regatees", "redondees", "controlándote"}
def norm(w): return w.lower().strip(".,?¡!…").rstrip(".")
SUBF = FI("Black", 76)
def subtitles(cv, t):
    for s, e, words in SUBS:
        if s <= t < e: break
    else: return
    p = eb(pr(t, s, s + 0.14))
    words = [w.upper() for w in words]
    sp = SUBF.getlength(" ")
    lines = [[]]; lw = 0
    for w in words:
        wl = SUBF.getlength(w)
        if lines[-1] and lw + sp + wl > 940: lines.append([]); lw = 0
        lines[-1].append(w); lw += (sp if len(lines[-1]) > 1 else 0) + wl
    lay = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for li, ln in enumerate(lines):
        tot = sum(SUBF.getlength(w) for w in ln) + sp * (len(ln) - 1)
        x = W / 2 - tot / 2; y = 60 + li * 96
        for w in ln:
            n = norm(w.lower())
            col = GREEN if n in GREENW else RED if n in REDW else WHITE
            if col != WHITE: col = tuple(min(255, int(c * 1.15)) for c in col)
            d.text((x + 4, y + 7), w, font=SUBF, fill=(0, 0, 0, 160), stroke_width=9, stroke_fill=(0, 0, 0, 160))
            d.text((x, y), w, font=SUBF, fill=col, stroke_width=9, stroke_fill=(8, 8, 8))
            x += SUBF.getlength(w) + sp
    place(cv, lay, W / 2, 330, 0.88 + 0.12 * p, cl(p * 1.5))

def frame(i):
    t = i / FPS
    name = [n for s, n in SCENES if t >= s][-1]
    fn, kind = SCN[name]
    cx, cy, sx, sy = camera(t)
    cv = bg(kind, cx, cy).copy()
    fn(t, cv, cx, cy)
    bokeh(cv, t, cx, cy, kind == "light")
    # zoom push + punch, with shake
    sc_start = [s for s, n in SCENES if t >= s][-1]
    z = 1.0 + 0.035 * cl((cam_time(t) - cam_time(sc_start)) / 8)
    for f in FREEZES:
        if t >= f: z += 0.05 * math.exp(-(t - f) * 7)
    cw, ch = W / z, H / z
    x0 = (W - cw) / 2 - sx; y0 = (H - ch) / 2 - sy
    rgb = cv.convert("RGB").resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    arr = post(np.asarray(rgb), t, kind)
    out = Image.fromarray(arr).convert("RGBA")
    transitions(out, t)
    # end fade before cierre
    if t > DUR - 0.35:
        out.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * pr(t, DUR - 0.35, DUR)))))
    # progress bar
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, W, 12], fill=(40, 44, 41, 220))
    d.rectangle([0, 0, int(W * t / DUR), 12], fill=GREEN + (255,))
    subtitles(out, t)
    if name != "s8": comp(out, LOGO_SMALL, 16, H - 178 - 16)
    return out.convert("RGB")

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for ts in sys.argv[2:]:
            frame(int(float(ts) * FPS)).save(os.path.join(BASE, f"still_{ts}.png"))
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for i in range(a, min(b, NF)):
            p.stdin.write(frame(i).tobytes())
        p.stdin.close(); p.wait()
