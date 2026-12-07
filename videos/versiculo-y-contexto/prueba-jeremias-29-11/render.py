# -*- coding: utf-8 -*-
"""Versículo y Contexto — video de prueba (10 s, sin audio audible).
Estilo "Documental épico antiguo". Motion graphics 2D: Pillow + numpy + ffmpeg.
Uso: python3 render.py [salida.mp4] [--preview t1,t2,...]
"""
import math, os, sys, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, NF = 1080, 1920, 24, 240
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.environ.get("FONT_DIR", os.path.join(HERE, "fonts"))

NAVY = (14, 26, 43)
CREAM = (247, 244, 236)
GOLD = (154, 116, 50)
GOLDB = (217, 181, 106)
CORNER_DARK = (170, 154, 122)
CORNER_LIGHT = (138, 118, 86)

# ---------------------------------------------------------------- utilidades
_fc = {}
def F(name, size):
    k = (name, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONT_DIR, name + ".ttf"), int(size))
    return _fc[k]

def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def ss(x):
    x = cl(x); return x * x * (3 - 2 * x)

def eio(x):
    x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2

def eout(x):
    x = cl(x); return 1 - (1 - x) ** 3

def lerp(a, b, t):
    return a + (b - a) * t

def win(t, a, b, fi=0.25, fo=0.2):
    """alpha de una ventana [a,b] con fundidos"""
    if t < a or t > b: return 0.0
    return min(ss((t - a) / fi) if fi > 0 else 1, ss((b - t) / fo) if fo > 0 else 1)

def rgba(col, a=255):
    return tuple(col) + (a,)

def word_img(text, font, fill, pad=0):
    asc, desc = font.getmetrics()
    w = int(math.ceil(font.getlength(text))) + 2 * pad
    im = Image.new("RGBA", (max(w, 1), asc + desc + 2 * pad), rgba(fill, 0))
    ImageDraw.Draw(im).text((pad, pad), text, font=font, fill=rgba(fill))
    return im

def with_glow(im, radius, strength=1.0, color=None):
    a = im.split()[3]
    g = a.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        g = g.point(lambda v: min(255, int(v * strength)))
    col = color or im.getpixel((im.width // 2, im.height // 2))[:3]
    gl = Image.new("RGBA", im.size, rgba(col, 0)); gl.putalpha(g)
    return gl

def pad_img(im, p):
    out = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), im.getpixel((0, 0))[:3] + (0,))
    out.paste(im, (p, p)); return out

def fade(im, a):
    if a >= 0.999: return im
    im = im.copy(); al = im.split()[3].point(lambda v: int(v * a)); im.putalpha(al); return im

def paste(dst, im, x, y, a=1.0):
    if a <= 0.003: return
    dst.alpha_composite(fade(im, a) if a < 0.999 else im, (int(round(x)), int(round(y))))

def layout(tokens, font, maxw, lh):
    """tokens: [(palabra, color)] -> lineas [[(palabra,color,x)]], anchos"""
    sp = font.getlength(" ")
    lines, cur, cw = [], [], 0
    for w_, c in tokens:
        ww = font.getlength(w_)
        if cur and cw + sp + ww > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        x = cw + (sp if cur else 0)
        cur.append((w_, c, x, ww)); cw = x + ww
    if cur: lines.append((cur, cw))
    return lines

# -------------------------------------------------------------- mipmaps/capas
class Mip:
    def __init__(self, img, s0, origin=(0, 0), levels=5):
        self.lv = [(img, s0)]
        for _ in range(levels - 1):
            im, s = self.lv[-1]
            if im.width < 64: break
            self.lv.append((im.reduce(2), s / 2))
        self.origin = origin

    def blit(self, dst, Z, C, O=(W / 2, H / 2), alpha=1.0):
        im, s = self.lv[0]
        for li, ls in self.lv:
            if ls >= Z * 0.8: im, s = li, ls
        k = s / Z
        c = (C[0] - O[0] / Z - self.origin[0]) * s
        f = (C[1] - O[1] / Z - self.origin[1]) * s
        out = im.transform((W, H), Image.AFFINE, (k, 0, c, 0, k, f), resample=Image.BICUBIC)
        if alpha < 0.999: out = fade(out, alpha)
        dst.alpha_composite(out)

def draw2x(size, fn, bg=(0, 0, 0, 0), s=2):
    """dibuja a 2x y reduce (antialias)"""
    im = Image.new("RGBA", (size[0] * s, size[1] * s), bg)
    fn(ImageDraw.Draw(im), s, im)
    return im.resize(size, Image.LANCZOS)

def noise_tex(w, h, scale, seed, octaves=3):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        sw, sh = max(2, int(w / scale * 2 ** o)), max(2, int(h / scale * 2 ** o))
        n = rng.random((sh, sw)).astype(np.float32)
        im = Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * amp; tot += amp; amp *= 0.5
    return acc / tot

def grad_img(w, h, stops):
    ys = np.linspace(0, 1, h)
    cols = np.zeros((h, 3), np.float32)
    ps = [p for p, _ in stops]
    for ch in range(3):
        cols[:, ch] = np.interp(ys, ps, [c[ch] for _, c in stops])
    arr = np.repeat(cols[:, None, :], w, axis=1)
    return arr

def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

# ===================================================================== ASSETS
A = {}

def build_global():
    # rayos diagonales (textura a media resolución)
    rng = np.random.default_rng(7)
    tw, th = 1100, 1500
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    ang = math.radians(28)
    u = xx * math.cos(ang) - yy * math.sin(ang)  # coordenada perpendicular al rayo
    v = xx * math.sin(ang) + yy * math.cos(ang)
    for key, seed in (("raysA", 1), ("raysB", 2)):
        r = np.random.default_rng(seed)
        tex = np.zeros((th, tw), np.float32)
        for _ in range(9):
            c = r.uniform(-700, 1100); wdt = r.uniform(12, 70); a = r.uniform(0.25, 1)
            tex += a * np.exp(-((u - c) / wdt) ** 2)
        tex *= np.clip(1.25 - v / 1500, 0, 1) ** 1.4  # se desvanecen hacia abajo
        A[key] = tex / tex.max()
    # viñeta
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    A["vig"] = (1 - 0.55 * np.clip(d - 0.55, 0, 1) ** 1.6 / (0.85 ** 1.6)).clip(0.4, 1)[..., None]
    # polvo
    rng = np.random.default_rng(11)
    n = 170
    A["dust"] = dict(x=rng.uniform(0, W, n), y=rng.uniform(0, H, n),
                     vx=rng.uniform(-14, 10, n), vy=rng.uniform(-34, -6, n),
                     depth=rng.choice([0, 1, 2], n, p=[0.6, 0.3, 0.1]),
                     ph=rng.uniform(0, 6.28, n), fr=rng.uniform(0.6, 2.2, n),
                     wob=rng.uniform(4, 18, n))
    spr = []
    for rad, sig in ((5, 1.2), (10, 2.6), (26, 8.0)):
        yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1].astype(np.float32)
        g = np.exp(-(xx ** 2 + yy ** 2) / (2 * sig ** 2))
        if rad == 26: g = np.clip(g * 1.6, 0, 1) * 0.55  # bokeh
        spr.append(g)
    A["spr"] = spr

def scene_tokens(text, golds):
    toks = []
    for w_ in text.split(" "):
        core = w_.strip("¿?¡!.,…:;")
        toks.append((w_, "k" if core.lower() in golds else "n"))
    return toks

def build_subs():
    font = F("Montserrat-Black", 62)
    subs = [
        ("¿Este versículo es para ti?", {"para", "ti"}, 0.0, 3.8, 0),
        ("Mira lo que dice antes", {"antes"}, 3.95, 5.5, 1),
        ("Una carta a los exiliados en Babilonia", {"babilonia"}, 5.75, 7.55, 1),
        ("¿Lo sabías?", {"sabías"}, 9.0, 10.5, 0),
    ]
    out = []
    for text, golds, a, b, light in subs:
        toks = scene_tokens(text, golds)
        lines = layout(toks, font, 990, 84)
        items = []
        y0 = 250 if len(lines) == 1 else 215
        for li, (ln, lw) in enumerate(lines):
            x0 = (W - lw) / 2
            for w_, c, x, ww in ln:
                fill = (GOLDB if light == 0 else GOLD) if c == "k" else (CREAM if light == 0 else NAVY)
                im = pad_img(word_img(w_, font, fill), 14)
                if light == 0:
                    sh = with_glow(im, 9, 1.4, (0, 0, 0))
                else:
                    sh = with_glow(im, 10, 0.9, (247, 244, 236))
                    sh2 = with_glow(im, 3, 0.35, (60, 45, 20))
                    sh.alpha_composite(sh2)
                base = Image.new("RGBA", im.size, (0, 0, 0, 0))
                base.alpha_composite(sh); base.alpha_composite(im)
                items.append(dict(im=base, x=x0 + x - 14, y=y0 + li * 84 - 14))
        out.append(dict(items=items, a=a, b=b))
    A["subs"] = out

def draw_subs(img, t):
    for s in A["subs"]:
        if t < s["a"] or t > s["b"]: continue
        fo = ss((s["b"] - t) / 0.18)
        for i, it in enumerate(s["items"]):
            ta = s["a"] + i * 0.2
            p = (t - ta) / 0.22
            if p <= 0 and not (s["a"] == 0.0 and i == 0): continue
            if s["a"] == 0.0 and i == 0: p = max(p, 0.6)
            a = ss(p) * fo
            sc = 0.82 + 0.18 * eout(p) + 0.06 * math.sin(math.pi * cl(p))
            im = it["im"]
            if abs(sc - 1) > 0.01:
                im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
            cx = it["x"] + it["im"].width / 2; cy = it["y"] + it["im"].height / 2 + 14 * (1 - eout(p))
            paste(img, im, cx - im.width / 2, cy - im.height / 2, a)

CORNERS = [
    (0.0, 3.8, [["JEREMÍAS 29", "CARTA", "AL EXILIO"], ["JUDÁ", "SIGLO VI", "A.C."],
                ["JERUSALÉN", "CIUDAD", "AMURALLADA"], ["REINA-VALERA", "1960", "JEREMÍAS 29:11"]], 0),
    (3.8, 5.6, [["JEREMÍAS 29", "VERSÍCULOS", "10 Y 11"], ["TEXTO", "COMPLETO", "EN CONTEXTO"],
                ["SETENTA", "AÑOS", "DE EXILIO"], ["REINA-VALERA", "1960", "JEREMÍAS 29:10-11"]], 1),
    (5.6, 7.6, [["BABILONIA", "MESOPOTAMIA", "RÍO ÉUFRATES"], ["CRECIENTE", "FÉRTIL", "RUTA DEL NORTE"],
                ["JERUSALÉN", "HACIA", "BABILONIA"], ["MAPA", "ANTIGUO", "ORIENTE PRÓXIMO"]], 1),
    (7.6, 10.5, [["IMPERIO", "NEOBABILÓNICO", "NABUCODONOSOR II"], ["SIGLO VI", "A.C.", "CRONOLOGÍA"],
                 ["EXILIADOS", "DE JUDÁ", "EN BABILONIA"], ["ZIGURAT", "DE", "BABILONIA"]], 0),
]

def build_corners():
    font = F("Cinzel-Bold", 23)
    out = []
    for a, b, sets, light in CORNERS:
        col = CORNER_DARK if light == 0 else CORNER_LIGHT
        ims = []
        for ci, lines in enumerate(sets):
            blk = Image.new("RGBA", (380, 3 * 33 + 10), rgba(col, 0))
            d = ImageDraw.Draw(blk)
            right = ci in (1, 3)
            for li, ln in enumerate(lines):
                # espaciado de letras
                txt = ln
                tw = sum(font.getlength(ch) for ch in txt) + 3.2 * (len(txt) - 1)
                x = 380 - tw if right else 0
                for ch in txt:
                    d.text((x, li * 33), ch, font=font, fill=rgba(col, 235 if li == 0 else 190))
                    x += font.getlength(ch) + 3.2
            ims.append(blk)
        out.append(dict(a=a, b=b, ims=ims))
    A["corners"] = out

def draw_corners(img, t):
    pos = [(62, 70), (W - 62 - 380, 70), (62, H - 70 - 109), (W - 62 - 380, H - 70 - 109)]
    for c in A["corners"]:
        al = win(t, c["a"] - 0.05, c["b"] + 0.05, 0.3, 0.2) if c["a"] > 0 else win(t, -1, c["b"] + 0.05, 0.1, 0.2)
        if al <= 0: continue
        dy = 8 * (1 - ss((t - c["a"]) / 0.4)) if c["a"] > 0 else 0
        for i, im in enumerate(c["ims"]):
            paste(img, im, pos[i][0], pos[i][1] + dy, al)
        # pequeño filete dorado bajo esquinas superiores
    return img

# ------------------------------------------------------------------- ESCENA 1
VERSE = "Porque yo sé los pensamientos que tengo acerca de vosotros…"
V1_SIZE, V1_LH, V1_W, V1_CY = 88, 102, 900, 900

def city_layer(seed, base_y, kind, col, rim=None):
    Wl, Hl = 1500, 900  # coordenadas de capa: x -210..1290 sobre pantalla, y 1020..1920
    rng = random.Random(seed)
    def fn(d, s, im):
        def P(x, y): return (x * s, y * s)
        if kind == "far":
            pts = [P(0, Hl)]
            x = 0
            while x <= Wl:
                y = base_y + 40 * math.sin(x / 210 + seed) + 25 * math.sin(x / 77)
                pts.append(P(x, y)); x += 20
            pts.append(P(Wl, Hl)); d.polygon(pts, fill=col)
            # murallas lejanas
            x = 260
            while x < 1250:
                w_ = rng.randint(30, 70); h_ = rng.randint(30, 70)
                d.rectangle([P(x, base_y - h_ + 10), P(x + w_, base_y + 40)], fill=col)
                x += w_ + rng.randint(0, 30)
        elif kind == "mid":
            wall_top = base_y
            # colina
            hill = [P(0, Hl)] + [P(x, wall_top + 70 + 30 * math.sin(x / 260)) for x in range(0, Wl + 1, 20)] + [P(Wl, Hl)]
            d.polygon(hill, fill=col)
            # muralla con almenas
            x0, x1 = 120, 1380
            d.rectangle([P(x0, wall_top), P(x1, wall_top + 120)], fill=col)
            x = x0
            while x < x1:
                d.rectangle([P(x, wall_top - 16), P(x + 14, wall_top + 2)], fill=col); x += 26
            # torres
            for tx in (120, 330, 560, 820, 1060, 1330):
                tw = 70; th = 95 + rng.randint(-10, 20)
                d.rectangle([P(tx - tw / 2, wall_top - th), P(tx + tw / 2, wall_top + 30)], fill=col)
                for k in range(4):
                    bx = tx - tw / 2 + k * (tw / 3.6)
                    d.rectangle([P(bx, wall_top - th - 16), P(bx + 12, wall_top - th + 2)], fill=col)
            # casas detrás de la muralla
            for _ in range(40):
                hx = rng.uniform(180, 1320); hw = rng.uniform(30, 75); hh = rng.uniform(20, 70)
                d.rectangle([P(hx, wall_top - hh), P(hx + hw, wall_top + 5)], fill=col)
            # templo (bloque alto con pórtico)
            tx = 700
            d.rectangle([P(tx - 90, wall_top - 150), P(tx + 90, wall_top)], fill=col)
            d.rectangle([P(tx - 120, wall_top - 80), P(tx + 120, wall_top)], fill=col)
            d.rectangle([P(tx - 40, wall_top - 190), P(tx + 40, wall_top - 140)], fill=col)
            # puerta (arco más oscuro)
            if rim:
                d.rectangle([P(950, wall_top + 50), P(990, wall_top + 120)], fill=(6, 10, 18, 255))
                d.ellipse([P(950, wall_top + 30), P(990, wall_top + 70)], fill=(6, 10, 18, 255))
        elif kind == "near":
            pts = [P(0, Hl)] + [P(x, base_y + 60 * math.sin(x / 330 + 1) + 25 * math.sin(x / 90)) for x in range(0, Wl + 1, 15)] + [P(Wl, Hl)]
            d.polygon(pts, fill=col)
            # olivos
            for ox in (90, 260, 1180, 1350):
                gy = base_y + 60 * math.sin(ox / 330 + 1) + 25 * math.sin(ox / 90)
                d.line([P(ox, gy + 10), P(ox + 6, gy - 70)], fill=col, width=9 * s)
                for _ in range(16):
                    rx = ox + rng.uniform(-60, 60); ry = gy - 80 + rng.uniform(-40, 30); rr = rng.uniform(16, 32)
                    d.ellipse([P(rx - rr, ry - rr * 0.7), P(rx + rr, ry + rr * 0.7)], fill=col)
            for _ in range(10):
                rx = rng.uniform(0, Wl); gy = base_y + 60 * math.sin(rx / 330 + 1) + 25 * math.sin(rx / 90)
                d.ellipse([P(rx - 30, gy - 14), P(rx + 30, gy + 20)], fill=col)
    im = draw2x((Wl, Hl), fn, bg=rgba(col[:3], 0))
    if rim:
        # luz de borde dorada en la parte superior de las siluetas
        a = np.asarray(im.split()[3], np.float32) / 255
        sh = np.zeros_like(a); sh[3:, :] = a[:-3, :]
        edge = np.clip(a - sh, 0, 1)
        arr = np.asarray(im, np.float32).copy()
        for ch in range(3):
            arr[..., ch] = arr[..., ch] * (1 - edge) + rim[ch] * edge
        im = Image.fromarray(arr.astype(np.uint8))
    return Mip(im, 1.0, origin=(-210, 1020), levels=1)

def build_s1():
    bg = grad_img(W, H, [(0, (8, 15, 27)), (0.45, (14, 26, 43)), (0.7, (26, 40, 62)), (0.82, (44, 52, 66)), (1, (14, 22, 36))])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - 560) / 620) ** 2 + ((yy - 1430) / 300) ** 2))
    bg += g[..., None] * np.array([110, 80, 30], np.float32) * 0.55
    A["s1bg"] = to_img(bg).convert("RGBA")
    # CONTEXTO gigante desenfocado
    f = F("Cinzel-Bold", 300)
    im = pad_img(word_img("CONTEXTO", f, GOLDB), 80)
    im = im.filter(ImageFilter.GaussianBlur(13))
    im = fade(im, 0.16)
    A["ctx"] = im
    A["far"] = city_layer(3, 360, "far", (34, 50, 76, 255))
    A["mid"] = city_layer(5, 430, "mid", (17, 28, 46, 255), rim=(150, 120, 70))
    A["near"] = city_layer(9, 720, "near", (6, 11, 20, 255), rim=(90, 72, 40))
    # versículo palabra por palabra
    font = F("Cormorant-SemiBold", V1_SIZE)
    toks = [(w_, "g") for w_ in VERSE.split(" ")]
    lines = layout(toks, font, V1_W, V1_LH)
    A["v1_lines"] = lines
    words = []
    n = len(lines)
    for li, (ln, lw) in enumerate(lines):
        x0 = (W - lw) / 2; y = V1_CY - n * V1_LH / 2 + li * V1_LH
        for w_, c, x, ww in ln:
            im = pad_img(word_img(w_, font, GOLDB), 30)
            gl = with_glow(im, 16, 1.6, (255, 210, 130))
            sh = with_glow(im, 10, 1.2, (0, 0, 0))
            words.append(dict(im=im, gl=gl, sh=sh, x=x0 + x - 30, y=y - 30))
    A["v1_words"] = words
    A["v1_bottom"] = V1_CY + n * V1_LH / 2
    ref = pad_img(word_img("Jeremías 29:11", F("Cinzel-Bold", 42), GOLDB), 20)
    A["ref1"] = (ref, with_glow(ref, 12, 1.2, (255, 200, 120)))

def render_s1(t):
    img = A["s1bg"].copy()
    p = t / 3.4
    z = 1 + 0.07 * p
    dx = -36 * p
    def cam(par):  # zoom y desplazamiento de cada capa
        return 1 + (z - 1) * par, (W / 2 - dx * par, H / 2 - 10 * p * par)
    # CONTEXTO
    zc, C = cam(0.35)
    ctx = A["ctx"]
    cw, ch = int(ctx.width * zc), int(ctx.height * zc)
    c2 = ctx.resize((cw, ch), Image.BILINEAR)
    paste(img, c2, W / 2 - cw / 2 + 40 * math.sin(t * 0.5) + dx * 0.35, 640 - ch / 2, 1.0)
    for name, par in (("far", 0.45), ("mid", 0.8), ("near", 1.35)):
        zz, C = cam(par)
        A[name].blit(img, zz, C)
    # versículo
    vz = 1 + 0.025 * p
    vl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, wd in enumerate(A["v1_words"]):
        ta = 0.5 + i * 0.27
        q = (t - ta) / 0.45
        if q <= 0: continue
        a = ss(q)
        pulse = math.exp(-((q - 0.55) / 0.35) ** 2)
        y = wd["y"] + 10 * (1 - eout(q))
        paste(vl, wd["sh"], wd["x"], y, a * 0.7)
        paste(vl, wd["gl"], wd["x"], y, a * (0.35 + 0.9 * pulse))
        paste(vl, wd["im"], wd["x"], y, a)
    q = (t - 3.0) / 0.4
    if q > 0:
        ref, gl = A["ref1"]
        x = W / 2 - ref.width / 2; y = A["v1_bottom"] + 34 + 8 * (1 - eout(q))
        paste(vl, gl, x, y, ss(q) * 0.8); paste(vl, ref, x, y, ss(q))
        # filete
        d = ImageDraw.Draw(vl); lw = 160 * eout(q)
        yy = A["v1_bottom"] + 20
        d.line([(W / 2 - lw, yy), (W / 2 + lw, yy)], fill=rgba(GOLDB, int(150 * ss(q))), width=2)
    if abs(vz - 1) > 0.001:
        vl = vl.resize((int(W * vz), int(H * vz)), Image.BICUBIC)
        vl = vl.crop(((vl.width - W) // 2, (vl.height - H) // 2, (vl.width - W) // 2 + W, (vl.height - H) // 2 + H))
    img.alpha_composite(vl)
    return img

# ------------------------------------------------------------------- ESCENA 2
PAGE_W = 940
PS = 2  # px por unidad de mundo en la página
V10 = ("29:10 Porque así dijo Jehová: Cuando en Babilonia se cumplan los setenta años, yo os visitaré, "
       "y despertaré sobre vosotros mi buena palabra, para haceros volver a este lugar.")
V11B = "…dice Jehová, pensamientos de paz, y no de mal, para daros el fin que esperáis."
K2 = 1.9  # zoom inicial de la escena 2

def build_page():
    s = PS
    fs10 = 41; lh10 = 56; tw = 790
    f10 = F("Cormorant-Medium", fs10 * s)
    f10g = F("Cormorant-SemiBold", fs10 * s)
    fnum = F("Cinzel-Bold", 30 * s)
    # tokens 29:10
    toks = []
    for w_ in V10.split(" "):
        core = w_.strip(",.:;")
        c = "n"
        if w_ == "29:10": c = "num"
        elif core in ("Babilonia",): c = "hl_bab"
        elif core in ("setenta",): c = "hl_set"
        elif core in ("años",) and toks and toks[-1][0] == "setenta": c = "hl_set2"
        toks.append((w_, c))
    # para medir con la fuente a escala 1
    f10_1 = F("Cormorant-Medium", fs10)
    L10 = layout(toks, f10_1, tw, lh10)
    toks11 = [(w_, "n") for w_ in V11B.split(" ")]
    L11 = layout(toks11, f10_1, tw, lh10)
    vlines = A["v1_lines"]
    vh = len(vlines) * V1_LH / K2
    head_h = 70
    content = head_h + 40 + len(L10) * lh10 + 50 + 30 + vh + 40 + len(L11) * lh10 + 50 + 40
    PH = max(1150, content + 170)
    top = 1080 - PH / 2
    px0 = 540 - PAGE_W / 2
    M = 50
    origin = (px0 - M, top - M)
    RW, RH = int((PAGE_W + 2 * M) * s), int((PH + 2 * M) * s)
    def wp(x, y): return ((x - origin[0]) * s, (y - origin[1]) * s)
    # papel
    rng = np.random.default_rng(21)
    mask = Image.new("L", (RW, RH), 0)
    pts = []
    def jit(i, n): return rng.normal(0, 2.2) + 4 * math.sin(i * 0.37) * rng.uniform(0.3, 1)
    steps = 90
    for i in range(steps):
        pts.append(wp(px0 + PAGE_W * i / steps, top + jit(i, steps)))
    for i in range(steps):
        pts.append(wp(px0 + PAGE_W + jit(i, steps), top + PH * i / steps))
    for i in range(steps):
        pts.append(wp(px0 + PAGE_W * (1 - i / steps), top + PH + jit(i, steps)))
    for i in range(steps):
        pts.append(wp(px0 + jit(i, steps), top + PH * (1 - i / steps)))
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    # muescas
    d = ImageDraw.Draw(mask)
    for _ in range(14):
        side = rng.integers(4); r = rng.uniform(4, 11) * s
        if side == 0: c = wp(rng.uniform(px0, px0 + PAGE_W), top)
        elif side == 1: c = wp(px0 + PAGE_W, rng.uniform(top, top + PH))
        elif side == 2: c = wp(rng.uniform(px0, px0 + PAGE_W), top + PH)
        else: c = wp(px0, rng.uniform(top, top + PH))
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    m = np.asarray(mask, np.float32) / 255
    inner = np.asarray(mask.filter(ImageFilter.GaussianBlur(34 * s)), np.float32) / 255
    burn = np.clip(1 - (inner - 0.25) / 0.6, 0, 1) ** 1.5
    nz = noise_tex(RW, RH, 160 * s, 4, 4)
    fine = np.random.default_rng(5).random((RH, RW)).astype(np.float32)
    base = np.array([238, 226, 196], np.float32)
    arr = np.ones((RH, RW, 3), np.float32) * base
    arr *= (0.93 + 0.12 * nz)[..., None]
    arr *= (0.97 + 0.04 * fine)[..., None]
    burnc = np.array([150, 105, 55], np.float32)
    arr = arr * (1 - 0.65 * burn[..., None]) + burnc * 0.65 * burn[..., None]
    # manchas
    st = noise_tex(RW, RH, 260 * s, 9, 2)
    stain = np.clip((st - 0.62) * 5, 0, 1) * 0.18
    arr = arr * (1 - stain[..., None]) + np.array([170, 130, 80]) * stain[..., None]
    # sombra
    sh = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18 * s))
    sh = np.asarray(sh, np.float32) / 255
    shs = np.zeros_like(sh); dy, dx = 14 * s, 8 * s
    shs[dy:, dx:] = sh[:-dy, :-dx]
    out = np.zeros((RH, RW, 4), np.float32)
    sha = shs * 0.42
    out[..., :3] = np.array(NAVY, np.float32) * (1 - m[..., None]) + arr * m[..., None]
    out[..., 3] = 255 * (m + sha * (1 - m))
    page = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(page)
    # encabezado y adornos
    y = top + 70
    hdr = word_img("JEREMÍAS · CAPÍTULO 29", F("Cinzel-Bold", 28 * s), GOLD)
    page.alpha_composite(hdr, (int(wp(540, 0)[0] - hdr.width / 2), int(wp(0, y - 20)[1])))
    y += 50
    def orn(yc, half):
        a, b = wp(540 - half, yc), wp(540 + half, yc)
        d.line([a, b], fill=rgba(GOLD, 200), width=2 * s)
        c = wp(540, yc); r = 7 * s
        d.polygon([(c[0], c[1] - r), (c[0] + r, c[1]), (c[0], c[1] + r), (c[0] - r, c[1])], fill=rgba(GOLD))
    orn(y, 200)
    y += 50
    lines_layers = []  # (imagen de línea, x, y) en px raster; para fundidos
    hl = {}
    def render_line(ln, fsz, lx, ly, kind):
        lw_ = int((tw + 40) * s); lh_ = int(lh10 * 1.3 * s)
        im = Image.new("RGBA", (lw_, lh_), rgba(NAVY, 0))
        dd = ImageDraw.Draw(im)
        for w_, c, x, ww in ln:
            fnt = f10; col = NAVY
            if c == "num": fnt = F("Cinzel-Bold", 30 * s); col = GOLD
            elif c.startswith("hl"): fnt = f10g; col = GOLD
            yo = 8 * s if c == "num" else 0
            dd.text((x * s, yo), w_, font=fnt, fill=rgba(col))
            if c.startswith("hl"):
                hl.setdefault(c, []).append((lx + x, ly, ww))
        return im
    for li, (ln, lw) in enumerate(L10):
        lx = 540 - tw / 2; ly = y + li * lh10
        lines_layers.append(dict(im=render_line(ln, fs10, lx, ly, "10"), wx=lx, wy=ly, grp=10, i=li))
    y += len(L10) * lh10 + 40
    orn(y, 120)
    y += 40
    vtop = y
    # versículo 11 (mismo diseño que la escena 1, escalado 1/K2)
    fv = F("Cormorant-SemiBold", V1_SIZE / K2 * s)
    for li, (ln, lw) in enumerate(vlines):
        x0 = 540 - lw / K2 / 2
        for w_, c, x, ww in ln:
            d.text(wp(x0 + x / K2, vtop + li * V1_LH / K2), w_, font=fv, fill=rgba(GOLD))
    vy_screen = H / 2 + (V1_CY - H / 2) * 1.025  # centro del versículo en pantalla al congelar
    P = (540, vtop + vh / 2 + (H / 2 - vy_screen) / (K2 * 1.025))
    y = vtop + vh + 40
    for li, (ln, lw) in enumerate(L11):
        lx = 540 - lw / 2; ly = y + li * lh10
        lines_layers.append(dict(im=render_line(ln, fs10, 540 - tw / 2, ly, "11"), wx=lx, wy=ly, grp=11, i=li, shift=(lx - (540 - tw / 2))))
    y += len(L11) * lh10 + 30
    orn(y, 200)
    rv = word_img("REINA-VALERA 1960", F("Cinzel-Regular", 22 * s), GOLD)
    page.alpha_composite(rv, (int(wp(540, 0)[0] - rv.width / 2), int(wp(0, y + 22)[1])))
    A["page_base"] = page
    A["page_lines"] = lines_layers
    A["page_hl"] = hl
    A["page_origin"] = origin
    A["page_P"] = P
    A["page_center"] = (540, top + PH / 2)
    A["page_H"] = PH
    # fondo crema con textura
    nz = noise_tex(W + 200, H + 200, 300, 33, 3)
    bg = np.ones((H + 200, W + 200, 3), np.float32) * np.array(CREAM, np.float32)
    bg *= (0.95 + 0.07 * nz)[..., None]
    A["cream_bg"] = to_img(bg).convert("RGBA")
    # página final (todo visible) para la escena 3
    A["page_full"] = Mip(page_composite(99), PS, origin=origin, levels=7)

def page_composite(t):
    page = A["page_base"].copy()
    s = PS; org = A["page_origin"]
    d = ImageDraw.Draw(page)
    # resaltados
    for key, ta in (("hl_bab", 4.85), ("hl_set", 5.05), ("hl_set2", 5.17)):
        q = cl((t - ta) / 0.28)
        if q <= 0: continue
        for (x, y, ww) in A["page_hl"].get(key, []):
            x0 = (x - 4 - org[0]) * s; y0 = (y + 10 - org[1]) * s
            x1 = x0 + (ww + 8) * s * eout(q); y1 = (y + 50 - org[1]) * s
            d.rounded_rectangle([x0, y0, x1, y1], radius=6 * s, fill=rgba(GOLDB, int(85 * min(1, q * 2))))
    for L in A["page_lines"]:
        ta = (4.15 if L["grp"] == 10 else 4.5) + L["i"] * 0.11
        q = cl((t - ta) / 0.35)
        if q <= 0: continue
        sh = L.get("shift", 0)
        x = (L["wx"] - sh - org[0]) * s + (sh * s)
        y = (L["wy"] - org[1]) * s + 8 * s * (1 - eout(q))
        paste(page, L["im"], (L["wx"] - org[0]) * s, y, ss(q))
    return page

def s2_cam(t):
    u = cl((t - 3.7) / 0.85)
    e = eio(u)
    Z = math.exp(lerp(math.log(K2 * 1.025), math.log(1.0), e))
    if t > 4.55: Z = 1.0 - 0.07 * cl((t - 4.55) / 1.05)
    P, PC = A["page_P"], A["page_center"]
    C = (lerp(P[0], PC[0], e), lerp(P[1], PC[1], e))
    # pequeña deriva
    C = (C[0] + 6 * math.sin(t * 0.9), C[1] - 6 * cl((t - 4.5) / 1.1))
    return Z, C

def render_s2(t):
    Z, C = s2_cam(t)
    img = Image.new("RGBA", (W, H))
    bg = A["cream_bg"]
    ox = 100 + 30 * math.sin(t * 0.4); oy = 100 - 20 * (t - 3.7) / 1.9
    img.alpha_composite(bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H)))
    page = page_composite(t)
    if Z < 1.3:
        Mip(page.reduce(2), PS / 2, origin=A["page_origin"], levels=1).blit(img, Z, C)
    else:
        Mip(page, PS, origin=A["page_origin"], levels=1).blit(img, Z, C)
    return img

# ------------------------------------------------------------------- ESCENA 3
MAP_W, MAP_H = 1300, 2300
MS = 2
JER = (455, 1440); BAB = (990, 1462)
PAGE_ON_MAP = (300, 1400); PAGE_MAP_W = 110
COAST = [(140, 830), (260, 846), (360, 832), (430, 868), (468, 885), (456, 950), (442, 1050), (432, 1150),
         (418, 1250), (402, 1350), (388, 1450), (368, 1560), (335, 1650), (250, 1682), (140, 1692)]
EUPH = [(700, 690), (722, 790), (702, 880), (760, 980), (850, 1120), (920, 1280), (975, 1420), (1040, 1580),
        (1100, 1740), (1140, 1900)]
TIGR = [(860, 720), (900, 850), (985, 1000), (1050, 1180), (1080, 1330), (1112, 1500), (1150, 1700), (1150, 1900)]
ROUTE = [JER, (468, 1330), (500, 1210), (522, 1090), (565, 985), (640, 905), (700, 884), (746, 990),
         (836, 1128), (905, 1288), (960, 1426), BAB]

def smooth(pts, n=8):
    """Catmull-Rom"""
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out

def build_map():
    s = MS
    RW, RH = MAP_W * s, MAP_H * s
    nz = noise_tex(RW // 2, RH // 2, 220, 41, 4)
    nz = np.asarray(Image.fromarray((nz * 255).astype(np.uint8)).resize((RW, RH), Image.BICUBIC), np.float32) / 255
    arr = np.ones((RH, RW, 3), np.float32) * np.array([234, 221, 190], np.float32)
    arr *= (0.9 + 0.15 * nz)[..., None]
    yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
    dd = np.sqrt(((xx / RW - 0.5) / 0.5) ** 2 + ((yy / RH - 0.5) / 0.5) ** 2)
    burn = np.clip((dd - 0.75) / 0.6, 0, 1)
    arr = arr * (1 - 0.6 * burn[..., None]) + np.array([140, 95, 50]) * 0.6 * burn[..., None]
    img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    # mar
    sea = Image.new("L", (RW, RH), 0); ds = ImageDraw.Draw(sea)
    cpts = [(x * s, y * s) for x, y in smooth(COAST, 6)]
    ds.polygon([(0, 830 * s)] + cpts + [(0, 1692 * s), (0, RH * 0 + 1692 * s)], fill=255)
    ds.polygon([(0, 0), (0, 830 * s)] + [(0, 0)], fill=0)
    sea_rgb = Image.new("RGBA", (RW, RH), (186, 196, 188, 255))
    img.paste(Image.blend(img.convert("RGB"), sea_rgb.convert("RGB"), 0.55).convert("RGBA"), (0, 0), sea)
    d = ImageDraw.Draw(img)
    ink = (70, 58, 44, 255); inkl = (110, 90, 62, 160)
    d.line(cpts, fill=ink, width=3 * s, joint="curve")
    # línea paralela costera
    off = [(x - 14 * s, y + (6 * s if y < 900 * s else 0)) for x, y in cpts]
    d.line(off, fill=inkl, width=1 * s)
    # olas
    rng = random.Random(3)
    for _ in range(70):
        x = rng.uniform(150, 400); y = rng.uniform(880, 1660)
        if ImageDraw and sea.getpixel((int(x * s), int(y * s))) < 200 or sea.getpixel((int((x + 30) * s), int(y * s))) < 200: continue
        d.arc([x * s, y * s, (x + 26) * s, (y + 12) * s], 200, 340, fill=(80, 90, 100, 150), width=2 * s)
    # cuadrícula de mapa antiguo
    for gx in range(200, 1200, 160):
        for gy in range(700, 2000, 18):
            d.line([(gx * s, gy * s), (gx * s, (gy + 8) * s)], fill=(140, 110, 70, 60), width=1 * s)
    for gy in range(760, 2000, 160):
        for gx in range(150, 1160, 18):
            d.line([(gx * s, gy * s), ((gx + 8) * s, gy * s)], fill=(140, 110, 70, 60), width=1 * s)
    # desierto (punteado + dunas)
    for _ in range(900):
        x = rng.uniform(520, 960); y = rng.uniform(1180, 1900)
        if x > 470 + (y - 1180) * 0.75 + 420: continue
        r = rng.uniform(0.8, 1.8) * s
        d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=(160, 120, 70, 150))
    for _ in range(26):
        x = rng.uniform(540, 880); y = rng.uniform(1250, 1880)
        d.arc([x * s, y * s, (x + 40) * s, (y + 16) * s], 200, 340, fill=(150, 110, 60, 170), width=2 * s)
    # montañas
    def mtn(x, y, w_, h_):
        pk = (x * s, (y - h_) * s)
        d.polygon([(x - w_ / 2) * s, y * s, pk[0], pk[1], (x + w_ / 2) * s, y * s], fill=(222, 204, 168, 255))
        d.line([((x - w_ / 2) * s, y * s), pk, ((x + w_ / 2) * s, y * s)], fill=ink, width=2 * s)
        for k in range(1, 5):
            fx = x + w_ * 0.08 * k; fy = y - h_ + h_ * 0.22 * k
            d.line([(x * s + (fx - x) * 0.2 * s, (y - h_ + 6) * s), (fx * s, fy * s)], fill=inkl, width=1 * s)
    for i, x in enumerate(range(300, 980, 46)):
        mtn(x + rng.uniform(-8, 8), 790 + 18 * math.sin(i) + (12 if i % 2 else 0), 50, 34 + rng.uniform(0, 18))
    for i, y in enumerate(range(880, 1420, 50)):
        mtn(1120 + 25 * math.sin(i * 1.3), y, 46, 30 + rng.uniform(0, 14))
    for y in (1040, 1110, 1180):
        mtn(478, y, 36, 26)
    # ríos
    for riv, wdt in ((EUPH, 4), (TIGR, 3)):
        pts = [(x * s, y * s) for x, y in smooth(riv, 8)]
        d.line(pts, fill=(80, 105, 120, 255), width=wdt * s, joint="curve")
    # marco doble
    fx0, fy0, fx1, fy1 = 130, 650, 1170, 2020
    d.rectangle([fx0 * s, fy0 * s, fx1 * s, fy1 * s], outline=(120, 90, 50, 255), width=3 * s)
    d.rectangle([(fx0 + 12) * s, (fy0 + 12) * s, (fx1 - 12) * s, (fy1 - 12) * s], outline=(120, 90, 50, 200), width=1 * s)
    # rosa de los vientos
    cx, cy, R = 262, 1865, 82
    for k in range(16):
        a = k * math.pi / 8 - math.pi / 2
        rr = R if k % 4 == 0 else (R * 0.62 if k % 2 == 0 else R * 0.4)
        wd_ = 0.16 if k % 4 == 0 else 0.2
        tip = (cx + rr * math.cos(a), cy + rr * math.sin(a))
        l = (cx + R * 0.13 * math.cos(a - math.pi / 2), cy + R * 0.13 * math.sin(a - math.pi / 2))
        r = (cx + R * 0.13 * math.cos(a + math.pi / 2), cy + R * 0.13 * math.sin(a + math.pi / 2))
        d.polygon([(cx * s, cy * s), (l[0] * s, l[1] * s), (tip[0] * s, tip[1] * s)], fill=(154, 116, 50, 255))
        d.polygon([(cx * s, cy * s), (r[0] * s, r[1] * s), (tip[0] * s, tip[1] * s)], fill=(70, 58, 44, 255))
    d.ellipse([(cx - R * 0.55) * s, (cy - R * 0.55) * s, (cx + R * 0.55) * s, (cy + R * 0.55) * s], outline=(70, 58, 44, 200), width=1 * s)
    nfont = F("Cinzel-Bold", 22 * s)
    d.text((cx * s, (cy - R - 6) * s), "N", font=nfont, fill=(70, 58, 44, 255), anchor="ms")
    # "Desierto" tenue
    d.text((730 * s, 1560 * s), "Desierto", font=F("Cormorant-Italic", 34 * s), fill=(130, 95, 55, 170), anchor="mm")
    A["map"] = Mip(img, MS, origin=(0, 0), levels=4)
    # etiquetas (en espacio de pantalla)
    lab = {}
    def label(txt, font, col, rot=0, glow=None):
        im = pad_img(word_img(txt, font, col), 10)
        halo = with_glow(im, 6, 1.6, (240, 228, 200))
        base = Image.new("RGBA", im.size, (0, 0, 0, 0)); base.alpha_composite(halo); base.alpha_composite(im)
        if rot: base = base.rotate(rot, resample=Image.BICUBIC, expand=True)
        return base
    lab["jer"] = label("Jerusalén", F("Cinzel-Bold", 34), NAVY)
    lab["bab"] = label("Babilonia", F("Cinzel-Bold", 40), GOLD)
    lab["mar1"] = label("Mar", F("Cormorant-Italic", 38), (40, 60, 80))
    lab["mar2"] = label("Mediterráneo", F("Cormorant-Italic", 38), (40, 60, 80))
    ang = math.degrees(math.atan2(1280 - 980, 920 - 760))
    lab["euf"] = label("Río Éufrates", F("Cormorant-Italic", 36), (40, 60, 80), rot=-ang)
    A["maplab"] = lab
    rp = smooth(ROUTE, 10)
    segs = [0]
    for i in range(1, len(rp)):
        segs.append(segs[-1] + math.dist(rp[i - 1], rp[i]))
    A["route"] = (rp, segs)

def s3_cam(t):
    Z0 = 0.93 * PAGE_W / PAGE_MAP_W
    u = cl((t - 5.6) / 0.8)
    e = eio(u)
    Z = math.exp(lerp(math.log(Z0), math.log(1.12), e))
    if t > 6.4: Z = 1.12 - 0.12 * cl((t - 6.4) / 1.75)
    C0 = PAGE_ON_MAP
    # en el inicio el centro de cámara coincide con el centro de la página (continuidad con la escena 2)
    Z2, C2 = s2_cam(5.6)
    q = PAGE_MAP_W / PAGE_W
    PC = A["page_center"]
    C0 = (PAGE_ON_MAP[0] + (C2[0] - PC[0]) * q, PAGE_ON_MAP[1] + (C2[1] - PC[1]) * q)
    C1 = (640 + 10 * math.sin(t * 0.7), 1210)
    C = (lerp(C0[0], C1[0], e), lerp(C0[1], C1[1], e))
    return Z, C

def m2s(p, Z, C):
    return ((p[0] - C[0]) * Z + W / 2, (p[1] - C[1]) * Z + H / 2)

def render_s3(t, draw_overlay=True):
    Z, C = s3_cam(t)
    img = Image.new("RGBA", (W, H))
    bg = A["cream_bg"]
    img.alpha_composite(bg.crop((100, 60, 100 + W, 60 + H)))
    ma = ss((t - 5.6) / 0.3)
    A["map"].blit(img, Z, C, alpha=ma)
    if draw_overlay:
        overlay_route(img, t, Z, C)
    # página sobre Jerusalén
    q = PAGE_MAP_W / PAGE_W
    PC = A["page_center"]
    Zp = Z * q
    Cp = (PC[0] - (PAGE_ON_MAP[0] - C[0]) / q, PC[1] - (PAGE_ON_MAP[1] - C[1]) / q)
    A["page_full"].blit(img, Zp, Cp)
    if draw_overlay:
        overlay_labels(img, t, Z, C)
    return img

def overlay_route(img, t, Z, C):
    rp, segs = A["route"]
    p = eio((t - 6.2) / 1.15)
    S = 2
    if p > 0:
        Lt = p * segs[-1]
        pts = []
        for i, pt in enumerate(rp):
            if segs[i] <= Lt: pts.append(pt)
            else:
                a = rp[i - 1]; f = (Lt - segs[i - 1]) / max(1e-6, segs[i] - segs[i - 1])
                pts.append((lerp(a[0], pt[0], f), lerp(a[1], pt[1], f))); break
        sp = [m2s(pt, Z, C) for pt in pts]
        # brillo
        gl = Image.new("L", (W // 2, H // 2), 0)
        ImageDraw.Draw(gl).line([(x / 2, y / 2) for x, y in sp], fill=255, width=7, joint="curve")
        gl = gl.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
        glow = Image.new("RGBA", (W, H), rgba(GOLDB, 0)); glow.putalpha(gl.point(lambda v: int(v * 0.85)))
        img.alpha_composite(glow)
        ln = Image.new("L", (W * S, H * S), 0)
        dl = ImageDraw.Draw(ln)
        dl.line([(x * S, y * S) for x, y in sp], fill=255, width=int(6.5 * S), joint="curve")
        ln = ln.resize((W, H), Image.LANCZOS)
        line = Image.new("RGBA", (W, H), (176, 128, 44, 0)); line.putalpha(ln)
        img.alpha_composite(line)
        # cabeza brillante
        hx, hy = sp[-1]
        if p < 1:
            hd = draw2x((80, 80), lambda d, s, im: d.ellipse([28 * s, 28 * s, 52 * s, 52 * s], fill=(255, 236, 190, 255)))
            hg = with_glow(pad_img(hd, 20), 14, 2.0, (255, 210, 130))
            paste(img, hg, hx - 60, hy - 60, 1); paste(img, pad_img(hd, 20), hx - 60, hy - 60, 1)
    # marcadores de ciudad
    for key, pos, ta in (("jer", JER, 6.1), ("bab", BAB, 6.2 + 1.15 * 0.97)):
        q = (t - ta) / 0.35
        x, y = m2s(pos, Z, C)
        if q > 0:
            r = 30 + 60 * cl(q / 2)
            ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(ring)
            ra = int(200 * (1 - cl(q / 2)))
            if ra > 0: dr.ellipse([x - r, y - r, x + r, y + r], outline=rgba(GOLDB, ra), width=4)
            img.alpha_composite(ring)
            bright = 0.6 + 0.4 * math.exp(-q * 0.8)
            dot = A.setdefault("dot", draw2x((60, 60), lambda d, s, im: (d.ellipse([18 * s, 18 * s, 42 * s, 42 * s], fill=(255, 226, 160, 255)),
                                                                          d.ellipse([18 * s, 18 * s, 42 * s, 42 * s], outline=(120, 80, 30, 255), width=3 * s))))
            dg = A.setdefault("dotg", with_glow(pad_img(A["dot"], 30), 18, 2.2, (255, 200, 110)))
            paste(img, dg, x - 60, y - 60, ss(q) * bright)
            paste(img, pad_img(A["dot"], 30), x - 60, y - 60, ss(q))
        else:
            dot0 = A.setdefault("dot0", draw2x((30, 30), lambda d, s, im: d.ellipse([7 * s, 7 * s, 23 * s, 23 * s], fill=(70, 58, 44, 255))))
            paste(img, dot0, x - 15, y - 15, ss((t - 5.7) / 0.3))

def overlay_labels(img, t, Z, C):
    lab = A["maplab"]
    items = [("mar1", (272, 1105), 5.95), ("mar2", (272, 1150), 6.05), ("jer", (470, 1505), 6.15),
             ("euf", (905, 1160), 6.65), ("bab", (950, 1530), 7.3)]
    for key, pos, ta in items:
        q = (t - ta) / 0.35
        if q <= 0: continue
        x, y = m2s(pos, Z, C)
        im = lab[key]
        paste(img, im, x - im.width / 2, y - im.height / 2 + 8 * (1 - eout(q)), ss(q))

# ------------------------------------------------------------------- ESCENA 4
def crest_near(x):
    return 1390 - 55 * math.sin((x + 150) / 360) - 18 * math.sin(x / 140)

def build_s4():
    sky = grad_img(W + 300, H, [(0, (10, 20, 36)), (0.22, (16, 30, 52)), (0.38, (54, 52, 82)),
                                 (0.47, (140, 82, 70)), (0.53, (214, 128, 58)), (0.575, (246, 186, 96)),
                                 (0.62, (240, 170, 80)), (1, (120, 70, 40))])
    yy, xx = np.mgrid[0:H, 0:W + 300].astype(np.float32)
    sx, sy = 560 + 150, 1040
    r = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
    sky += (np.exp(-(r / 520) ** 2) * 0.55)[..., None] * np.array([255, 190, 100], np.float32)
    sky += (np.exp(-(r / 230) ** 2) * 0.5)[..., None] * np.array([255, 210, 140], np.float32)
    sun = np.clip((175 - r) / 3, 0, 1)
    sky = sky * (1 - sun[..., None]) + np.array([255, 236, 186], np.float32) * sun[..., None]
    A["sky"] = to_img(sky).convert("RGBA")
    def ridge(fn_y, col, extra=None, rim=None, seed=0):
        Wl, Hl = 1500, 1200
        def fn(d, s, im):
            pts = [(0, Hl * s)] + [(x * s, (fn_y(x) - 720) * s) for x in range(0, Wl + 1, 6)] + [(Wl * s, Hl * s)]
            d.polygon(pts, fill=col)
            if extra: extra(d, s)
        im = draw2x((Wl, Hl), fn, bg=rgba(col[:3], 0))
        if rim:
            a = np.asarray(im.split()[3], np.float32) / 255
            sh = np.zeros_like(a); sh[4:, :] = a[:-4, :]
            edge = np.clip(a - sh, 0, 1)
            arr = np.asarray(im, np.float32).copy()
            for ch in range(3): arr[..., ch] = arr[..., ch] * (1 - edge) + rim[ch] * edge
            im = Image.fromarray(arr.astype(np.uint8))
        return Mip(im, 1.0, origin=(-210, 720), levels=1)
    rng = random.Random(8)
    hs = [rng.uniform(0, 1) for _ in range(40)]
    def far_y(x):
        return 1090 - 70 * abs(math.sin(x / 170 + 0.5)) - 40 * abs(math.sin(x / 61)) - 30 * math.sin(x / 400)
    A["s4far"] = ridge(far_y, (150, 88, 84, 255), rim=(240, 170, 100))
    def mid_y(x):
        return 1165 - 22 * math.sin(x / 230 + 2) - 10 * math.sin(x / 90)
    def zig(d, s):
        bx, by = 1080, mid_y(1080) + 6
        tiers = [(240, 44), (180, 40), (124, 38), (74, 34)]
        y = by
        for w_, h_ in tiers:
            d.rectangle([(bx - w_ / 2) * s, (y - h_ - 720) * s, (bx + w_ / 2) * s, (y - 720 + 2) * s], fill=(70, 42, 50, 255))
            y -= h_
        d.rectangle([(bx - 22) * s, (y - 30 - 720) * s, (bx + 22) * s, (y - 720) * s], fill=(70, 42, 50, 255))
        d.polygon([((bx - 26) * s, (by - 720) * s), ((bx + 26) * s, (by - 720) * s), ((bx + 8) * s, (by - 160 - 720) * s), ((bx - 8) * s, (by - 160 - 720) * s)], fill=(60, 36, 44, 255))
        # palmeras lejanas
        for px in (880, 930, 1250, 1300):
            gy = mid_y(px)
            d.line([(px * s, (gy - 720) * s), ((px + 6) * s, (gy - 70 - 720) * s)], fill=(70, 42, 50, 255), width=4 * s)
            for a in range(0, 360, 45):
                ar = math.radians(a)
                d.line([((px + 6) * s, (gy - 70 - 720) * s), ((px + 6 + 34 * math.cos(ar)) * s, (gy - 70 + 16 * math.sin(ar) + 10 - 720) * s)], fill=(70, 42, 50, 255), width=4 * s)
    A["s4mid"] = ridge(mid_y, (70, 42, 50, 255), extra=zig, rim=(250, 176, 96))
    A["s4near"] = ridge(crest_near, (13, 18, 30, 255), rim=(200, 140, 70))
    # rayos radiales del sol
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    ang = np.arctan2(yy - 520, xx - 280)
    rr = np.sqrt((yy - 520) ** 2 + (xx - 280) ** 2)
    rays = (0.5 + 0.5 * np.cos(ang * 14)) ** 6 + 0.6 * (0.5 + 0.5 * np.cos(ang * 9 + 1)) ** 8
    rays *= np.clip(1 - rr / 700, 0, 1) ** 1.5 * np.clip(rr / 60, 0, 1)
    rays *= (yy < 520)
    A["sunrays"] = rays.astype(np.float32)
    # textos
    l1 = pad_img(word_img("x", F("Cormorant-Medium", 66), CREAM), 20)
    toks = "Escrito hace más de".split(" ")
    f1 = F("Cormorant-Medium", 68)
    sp = f1.getlength(" ")
    tot = sum(f1.getlength(w_) for w_ in toks) + sp * (len(toks) - 1)
    x = W / 2 - tot / 2
    ws = []
    for w_ in toks:
        im = pad_img(word_img(w_, f1, CREAM), 24)
        ws.append(dict(im=im, sh=with_glow(im, 12, 1.5, (20, 10, 10)), x=x - 24, y=600 - 24))
        x += f1.getlength(w_) + sp
    A["s4w"] = ws
    big = pad_img(word_img("2.600 años", F("Cinzel-Bold", 150), GOLDB), 40)
    A["s4big"] = (big, with_glow(big, 22, 1.5, (255, 200, 110)), with_glow(big, 14, 1.6, (15, 8, 8)))
    # línea de tiempo
    fy = F("Cinzel-Bold", 40); fd = F("Cormorant-SemiBold", 36)
    ev = [(170, "597 a.C.", ["Exilio y carta", "de Jeremías"]), (540, "586 a.C.", ["Cae", "Jerusalén"]), (910, "539 a.C.", ["Cae", "Babilonia"])]
    tl = []
    for x, yr, desc in ev:
        yi_on = pad_img(word_img(yr, fy, GOLDB), 16); yi_off = pad_img(word_img(yr, fy, (150, 140, 125)), 16)
        ds = [pad_img(word_img(dl, fd, CREAM), 12) for dl in desc]
        tl.append(dict(x=x, yr_on=yi_on, yr_off=yi_off, g=with_glow(yi_on, 14, 1.8, (255, 200, 110)), desc=ds,
                       dsh=[with_glow(dm, 8, 1.4, (0, 0, 0)) for dm in ds]))
    A["tl"] = tl

def s4_cam(t):
    p = cl((t - 7.6) / 2.4)
    return p

def walker(phase, scale, kind):
    """silueta de persona caminando (teatro de sombras)"""
    S = 3
    w_, h_ = 120, 220
    col = (13, 18, 30, 255)
    def fn(d, s, im):
        s = S
        cx = 60
        bob = 3 * abs(math.sin(phase * math.pi))
        sw = math.sin(phase * math.pi)
        top = 40 + bob
        # piernas/pies bajo la túnica
        for sgn in (1, -1):
            fx = cx + sgn * sw * 16
            d.polygon([((cx - 6) * s, 180 * s), ((cx + 6) * s, 180 * s), ((fx + 5) * s, 214 * s), ((fx - 5) * s, 214 * s)], fill=col)
            d.ellipse([(fx - 9) * s, 208 * s, (fx + 11) * s, 218 * s], fill=col)
        # túnica
        lean = 6
        d.polygon([((cx - 16 + lean) * s, (top + 30) * s), ((cx + 16 + lean) * s, (top + 30) * s),
                   ((cx + 30) * s, 196 * s), ((cx - 28) * s, 196 * s)], fill=col)
        # capucha/cabeza
        d.ellipse([(cx - 13 + lean) * s, (top - 2) * s, (cx + 15 + lean) * s, (top + 28) * s], fill=col)
        d.polygon([((cx - 16 + lean) * s, (top + 10) * s), ((cx - 26 + lean) * s, (top + 48) * s), ((cx - 4 + lean) * s, (top + 30) * s)], fill=col)
        # bastón
        sx = cx + 26 + sw * 6
        d.line([((sx - 8) * s, (top + 10) * s), ((sx + 6) * s, 216 * s)], fill=col, width=4 * s)
        d.line([((cx + 6 + lean) * s, (top + 50) * s), ((sx - 4) * s, (top + 62) * s)], fill=col, width=9 * s)
        if kind == 1:  # fardo a la espalda
            d.ellipse([(cx - 34) * s, (top + 26) * s, (cx - 4) * s, (top + 70) * s], fill=col)
        if kind == 2:  # niño de la mano: figura pequeña
            pass
    im = Image.new("RGBA", (w_ * S, h_ * S), rgba(col[:3], 0))
    fn(ImageDraw.Draw(im), S, im)
    ow, oh = max(1, int(w_ * scale)), max(1, int(h_ * scale))
    return im.resize((ow, oh), Image.LANCZOS)

def render_s4(t):
    p = s4_cam(t)
    img = Image.new("RGBA", (W, H))
    sx = 150 - 40 * p
    img.alpha_composite(A["sky"].crop((int(sx), 0, int(sx) + W, H)))
    # rayos del sol (rotación lenta)
    rays = A["sunrays"]
    rim = Image.fromarray((rays * 255).astype(np.uint8)).rotate(4 * math.sin(t * 0.5), center=(280, 520), resample=Image.BILINEAR)
    rim = rim.resize((W, H), Image.BILINEAR)
    ar = np.asarray(img, np.float32)
    ar[..., :3] += (np.asarray(rim, np.float32) / 255 * 0.22)[..., None] * np.array([255, 210, 140], np.float32)
    img = Image.fromarray(np.clip(ar, 0, 255).astype(np.uint8), "RGBA")
    z = 1 + 0.05 * p
    for name, par, dx in (("s4far", 0.3, -30), ("s4mid", 0.6, -60), ("s4near", 1.0, -110)):
        zz = 1 + (z - 1) * par
        C = (W / 2 - dx * p, H / 2)
        A[name].blit(img, zz, C)
    # caminantes sobre la duna cercana
    zz = z; C = (W / 2 + 110 * p, H / 2)
    for i in range(6):
        lx = 210 + i * 92 + 28 * (t - 7.6) + (14 if i % 2 else 0)
        sc = 0.72 if i != 3 else 0.5
        ph = (t * 1.25 + i * 0.37) % 2
        im = walker(ph, sc * zz, 1 if i in (0, 4) else 0)
        gy = crest_near(lx + 210) + 10
        sxx, syy = (lx - C[0]) * zz + W / 2, (gy - C[1]) * zz + H / 2
        img.alpha_composite(im, (int(sxx - im.width / 2), int(syy - im.height + 6 * zz)))
    # frase central
    for i, wd in enumerate(A["s4w"]):
        q = (t - (8.0 + i * 0.24)) / 0.4
        if q <= 0: continue
        y = wd["y"] + 12 * (1 - eout(q))
        paste(img, wd["sh"], wd["x"], y, ss(q) * 0.8); paste(img, wd["im"], wd["x"], y, ss(q))
    q = (t - 8.85) / 0.45
    if q > 0:
        big, gl, sh = A["s4big"]
        sc = 1.25 - 0.25 * eout(q)
        bw, bh = int(big.width * sc), int(big.height * sc)
        x = W / 2 - bw / 2; y = 760 - bh / 2
        pul = 0.6 + 0.4 * math.exp(-((q - 0.6) / 0.5) ** 2)
        for im_, a in ((sh, 0.9), (gl, pul), (big, 1)):
            paste(img, im_.resize((bw, bh), Image.BICUBIC) if sc != 1 else im_, x, y, ss(q) * a)
    # línea de tiempo
    ly = 1590; x0, x1 = 110, 970
    tlp = eio((t - 8.0) / 1.5)
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ain = ss((t - 7.85) / 0.3)
    d.line([(x0 * 2, ly * 2), (x1 * 2, ly * 2)], fill=(150, 140, 125, int(150 * ain)), width=4)
    xe = lerp(x0, x1, tlp)
    if tlp > 0:
        d.line([(x0 * 2, ly * 2), (xe * 2, ly * 2)], fill=rgba(GOLDB), width=8)
    for ev in A["tl"]:
        lit = xe >= ev["x"] - 2 and tlp > 0
        r = 11
        d.ellipse([(ev["x"] - r) * 2, (ly - r) * 2, (ev["x"] + r) * 2, (ly + r) * 2], fill=rgba(GOLDB if lit else (60, 60, 70), int(255 * ain)), outline=rgba(GOLDB, int(255 * ain)), width=4)
    ov = ov.resize((W, H), Image.LANCZOS)
    gl = ov.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(gl); img.alpha_composite(ov)
    for i, ev in enumerate(A["tl"]):
        tlit = 8.0 + 1.5 * (ev["x"] - x0) / (x1 - x0) * 0.75
        q = (t - (7.9 + i * 0.12)) / 0.35
        if q <= 0: continue
        lit = cl((xe - ev["x"] + 30) / 60) if tlp > 0 else 0
        yo = ev["yr_off"]
        x = ev["x"] - yo.width / 2; y = ly - 78
        paste(img, yo, x, y, ss(q) * (1 - lit))
        paste(img, ev["yr_on"], x, y, ss(q) * lit)
        if i == 0 and lit > 0:
            pul = 0.7 + 0.3 * math.sin(t * 6)
            paste(img, ev["g"], x, y, lit * pul)
            # anillo de realce
            rr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(rr).rounded_rectangle([ev["x"] - 140, ly - 92, ev["x"] + 140, ly + 128], radius=18, outline=rgba(GOLDB, int(170 * lit)), width=3)
            img.alpha_composite(rr.filter(ImageFilter.GaussianBlur(1)))
        for k, dm in enumerate(ev["desc"]):
            dx_ = ev["x"] - dm.width / 2; dy_ = ly + 22 + k * 42
            paste(img, ev["dsh"][k], dx_, dy_, ss(q) * 0.8)
            paste(img, dm, dx_, dy_, ss(q) * (0.75 + 0.25 * lit))
    return img

# ------------------------------------------------------------ POST GLOBAL
def lightness(t):
    if t < 3.7: return 0.0
    if t < 3.9: return ss((t - 3.7) / 0.2)
    if t < 7.6: return 1.0
    return 1 - ss((t - 7.6) / 0.5)

def post(img, t, freeze_t=None):
    tt = t if freeze_t is None else freeze_t
    L = lightness(tt)
    arr = np.asarray(img.convert("RGB"), np.float32)
    # rayos
    ra = A["raysA"]; rb = A["raysB"]
    wa = 0.5 + 0.5 * math.sin(tt * 0.9)
    ox = int(60 + 40 * math.sin(tt * 0.35)); oy = int(30 + 25 * tt)
    tex = ra[oy:oy + H // 2, ox:ox + W // 2] * wa + rb[oy:oy + H // 2, ox + 40:ox + 40 + W // 2] * (1 - wa)
    tex = np.asarray(Image.fromarray((tex * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    strength = lerp(0.30, 0.16, L)
    if tt >= 7.6: strength = lerp(0.36, 0.16, L)
    rc = np.array([255, 205, 130], np.float32)
    arr = arr + (tex * strength)[..., None] * (rc - arr * 0.5) * 0.9
    # polvo
    D = A["dust"]; spr = A["spr"]
    dust = np.zeros((H, W), np.float32)
    for i in range(len(D["x"])):
        dep = D["depth"][i]
        par = (0.5, 1.0, 1.8)[dep]
        x = (D["x"][i] + D["vx"][i] * tt * par + D["wob"][i] * math.sin(tt * 0.8 + D["ph"][i])) % (W + 80) - 40
        y = (D["y"][i] + D["vy"][i] * tt * par) % (H + 80) - 40
        tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(tt * D["fr"][i] * 2.2 + D["ph"][i]))
        g = spr[dep]; r = g.shape[0] // 2
        xi, yi = int(x), int(y)
        x0, y0 = max(0, xi - r), max(0, yi - r); x1, y1 = min(W, xi + r + 1), min(H, yi + r + 1)
        if x1 <= x0 or y1 <= y0: continue
        dust[y0:y1, x0:x1] += g[y0 - (yi - r):y1 - (yi - r), x0 - (xi - r):x1 - (xi - r)] * tw
    dust = np.clip(dust, 0, 1)
    add = np.array([255, 214, 140], np.float32)
    darkc = np.array([168, 124, 52], np.float32)
    a_add = dust * 0.95 * (1 - L)
    a_ov = dust * 0.75 * L
    arr = arr + a_add[..., None] * add * 0.9
    arr = arr * (1 - a_ov[..., None]) + darkc * a_ov[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    draw_subs(out, tt)
    draw_corners(out, tt)
    arr = np.asarray(out.convert("RGB"), np.float32) * A["vig"]
    return arr

def grain(arr, seed):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
    n2 = rng.standard_normal((H, W)).astype(np.float32) * 3.0
    lum = arr.mean(axis=2, keepdims=True) / 255
    amt = (0.10 + 0.12 * (1 - np.abs(lum - 0.5) * 2))
    return np.clip(arr + (n[..., None] * amt + n2[..., None]), 0, 255)

def page_turn(a_img, b_img, p):
    """paso de página: a se levanta de derecha a izquierda revelando b"""
    A_ = np.asarray(a_img, np.float32); B_ = np.asarray(b_img, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    slope = 0.28
    edge = lerp(W + 400, -500, eio(p))
    pos = xx - (edge + (yy - H / 2) * slope)  # >0 lado revelado
    band = 150 * math.sin(math.pi * cl(p)) + 30
    out = np.where((pos > band)[..., None], B_, A_)
    # dorso de la página (franja curvada)
    m = (pos > 0) & (pos <= band)
    f = np.clip(pos / band, 0, 1)
    back = np.array([236, 224, 196], np.float32)[None, None, :] * (0.72 + 0.28 * np.sin(f * math.pi))[..., None]
    out = np.where(m[..., None], back, out)
    # sombra sobre la escena revelada
    shp = np.clip(1 - (pos - band) / 110, 0, 1) * (pos > band)
    out = out * (1 - 0.55 * shp[..., None])
    # sombra suave sobre la página que queda
    sh2 = np.clip(1 + pos / 60, 0, 1) * (pos <= 0)
    out = out * (1 - 0.25 * sh2[..., None])
    return out

def frame(i):
    t = i / FPS
    if t < 3.4:
        arr = post(render_s1(t), t)
    elif t < 3.7:
        dk = 1 - 0.28 * ss((t - 3.4) / 0.08)
        arr = post(render_s1(3.4), t, freeze_t=3.4) * dk
        # leve destello al congelar
        arr = arr + 30 * math.exp(-((t - 3.4) / 0.04) ** 2)
        return np.clip(grain(arr, 340), 0, 255).astype(np.uint8)  # grano congelado
    elif t < 3.9:
        a = ss((t - 3.7) / 0.2)
        fz = post(render_s1(3.4), t, freeze_t=3.4) * 0.72
        arr = fz * (1 - a) + post(render_s2(t), t) * a
    elif t < 5.6:
        arr = post(render_s2(t), t)
    elif t < 7.6:
        arr = post(render_s3(t), t)
    elif t < 8.1:
        p = (t - 7.6) / 0.5
        a = render_s3(t).convert("RGB"); b = render_s4(t).convert("RGB")
        arr = post(Image.fromarray(np.clip(page_turn(a, b, p), 0, 255).astype(np.uint8)), t)
    else:
        arr = post(render_s4(t), t)
    return np.clip(grain(arr, i), 0, 255).astype(np.uint8)

def build_all():
    build_global(); build_subs(); build_corners(); build_s1(); build_page(); build_map(); build_s4()

def _work(i):
    return i, frame(i).tobytes()

if __name__ == "__main__":
    args = sys.argv[1:]
    build_all()
    if args and args[0] == "--preview":
        outdir = args[2] if len(args) > 2 else "."
        for ts in args[1].split(","):
            i = int(round(float(ts) * FPS))
            Image.fromarray(frame(i)).save(os.path.join(outdir, f"f_{i:03d}.png"))
            print("ok", ts, flush=True)
        sys.exit(0)
    out = args[0] if args else os.path.join(HERE, "versiculo-contexto-prueba-jeremias-29-11.mp4")
    import multiprocessing as mp
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-tune", "film", "-c:a", "aac", "-b:a", "320k", "-t", "10", "-movflags", "+faststart", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    ctx = mp.get_context("fork")
    with ctx.Pool(4) as pool:
        for i, buf in pool.imap(_work, range(NF), chunksize=2):
            pr.stdin.write(buf)
            if i % 24 == 0: print("cuadro", i, flush=True)
    pr.stdin.close(); pr.wait()
    print("listo", out)
