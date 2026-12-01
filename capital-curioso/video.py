"""Capital Curioso — "¿El permiso de trabajo te protege de ICE?"
Render cuadro por cuadro (1080x1920, 30 fps) con PIL; los cuadros se envían a ffmpeg por stdin.
Uso: python3 video.py <dir_assets> <words.json> <mix.wav> <salida.mp4>
"""
import json, math, os, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H, FPS = 1080, 1920, 30
ASSETS, WORDS, MIX, OUT = sys.argv[1:5]
CLOSE_T = 46.0                     # empieza el cierre de marca
CLOSE_DUR = 3.5
TOTAL = CLOSE_T + CLOSE_DUR
NFRAMES = int(round(TOTAL * FPS))

NAVY = (10, 40, 90)
NAVY_D = (5, 20, 48)
NAVY_L = (28, 70, 140)
RED = (254, 74, 85)
WHITE = (255, 255, 255)
GREEN = (46, 204, 113)
PAPER = (246, 243, 236)

FD = "/usr/share/fonts/opentype/inter/"
def F(name, size): return _font(FD + name, size)
@lru_cache(None)
def _font(p, s): return ImageFont.truetype(p, s)
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# ----------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d)
def eo(x): return 1 - (1 - x) ** 3                      # ease out cubic
def eio(x): return 3 * x * x - 2 * x * x * x
def eback(x, s=1.70158):
    x = x - 1; return x * x * ((s + 1) * x + s) + 1      # ease out back

def paste(dst, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """Compone un sprite RGBA centrado en (cx,cy) con escala/alfa/rotación."""
    if alpha <= 0.003 or scale <= 0.01: return
    s = spr
    if rot:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * scale)), max(1, round(s.height * scale))), Image.LANCZOS if scale < 1 else Image.BICUBIC)
    if alpha < 0.999:
        a = s.getchannel("A").point(lambda v: int(v * alpha))
        s = s.copy(); s.putalpha(a)
    x, y = round(cx - s.width / 2), round(cy - s.height / 2)
    dst.alpha_composite(s, (x, y)) if x >= 0 and y >= 0 and x + s.width <= W and y + s.height <= H else _safe(dst, s, x, y)

def _safe(dst, s, x, y):
    l, t = max(0, -x), max(0, -y)
    r, b = min(s.width, W - x), min(s.height, H - y)
    if r <= l or b <= t: return
    dst.alpha_composite(s.crop((l, t, r, b)), (x + l, y + t))

class _ov:
    def __init__(self, fr): self.fr = fr
    def __getattr__(self, n):
        def f(*a, **k):
            l = Image.new("RGBA", self.fr.size, (0, 0, 0, 0)); getattr(ImageDraw.Draw(l), n)(*a, **k); self.fr.alpha_composite(l)
        return f

def ss_canvas(w, h, k=3):
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), k
def ss_done(im, k): return im.resize((im.width // k, im.height // k), Image.LANCZOS)

def text_img(txt, font, fill=WHITE, stroke=0, stroke_fill=(0, 0, 0), shadow=0, pad=12, baseline=False):
    bb = font.getbbox(txt, stroke_width=stroke)
    if baseline:  # caja vertical constante para alinear palabras sueltas
        asc, desc = font.getmetrics(); bb = (bb[0], -stroke, bb[2], asc + desc + stroke)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w + shadow * 2, h + shadow * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - bb[0] + shadow * 1.4, pad - bb[1] + shadow * 1.6), txt, font=font, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow * 0.6)))
        d = ImageDraw.Draw(im)
    d.text((pad - bb[0] + shadow, pad - bb[1] + shadow), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def emoji_img(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    k = size / im.height
    return im.resize((round(im.width * k), size), Image.LANCZOS)

def wrap(txt, font, maxw):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if font.getlength(test) <= maxw or not cur: cur = test
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def multiline(lines, font, fill=WHITE, spacing=1.12, align="center", colors=None, shadow=4):
    imgs = []
    for i, ln in enumerate(lines):
        imgs.append(text_img(ln, font, fill=(colors[i] if colors else fill), shadow=shadow))
    lh = int(font.size * spacing)
    w = max(i.width for i in imgs); h = lh * (len(imgs) - 1) + imgs[-1].height
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for k, im in enumerate(imgs):
        x = (w - im.width) // 2 if align == "center" else 0
        out.alpha_composite(im, (x, k * lh))
    return out

def rrect(w, h, r, fill, outline=None, width=0, k=3):
    im, d, k = ss_canvas(w, h, k)
    d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), r * k, fill=fill, outline=outline, width=width * k)
    return ss_done(im, k)

def glow(spr, radius, color, strength=1.0):
    pad = radius * 2
    base = Image.new("RGBA", (spr.width + pad * 2, spr.height + pad * 2), (0, 0, 0, 0))
    a = Image.new("L", base.size, 0); a.paste(spr.getchannel("A"), (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", base.size, color + (0,)); g.putalpha(a)
    g.alpha_composite(spr, (pad, pad)); return g

# ----------------------------------------------------------------- fondos (fotos)
PHOTOS = {
    "passport": "73a339cf-image.jpg", "office": "fe1c230f-image.jpg", "justice": "516e0cab-image.jpg",
    "plane": "257d023b-image.jpg", "turnstile": "71538746-image.jpg", "airport": "31d38f3c-image.jpg",
    "guards": "3824cc5b-image.jpg",
}
BG_SCALE = 1.22
_bg_cache = {}
def bg_base(key, blur=0, dark=0.55):
    ck = (key, blur, dark)
    if ck in _bg_cache: return _bg_cache[ck]
    im = Image.open(os.path.join(ASSETS, PHOTOS[key])).convert("RGB")
    tw, th = int(W * BG_SCALE), int(H * BG_SCALE)
    k = max(tw / im.width, th / im.height)
    im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((l, t, l + tw, t + th))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    # grading: desatura y tiñe azul marino, oscurece
    a = np.asarray(im).astype(np.float32) / 255
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = a * 0.45 + lum * 0.55
    tint = np.array(NAVY, np.float32) / 255
    a = a * (1 - dark) + (a * 0.5 + tint * 0.9) * dark * 0.9
    a = np.clip(a * (1 - dark * 0.45) * 1.05, 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8)).convert("RGBA")
    _bg_cache[ck] = out; return out

def kenburns(key, t, t0, t1, z0=1.0, z1=1.12, dx=0.0, dy=0.0, blur=0, dark=0.55):
    base = bg_base(key, blur, dark)
    p = eio(clamp((t - t0) / max(0.01, t1 - t0)))
    z = z0 + (z1 - z0) * p
    cw, ch = base.width / (BG_SCALE * z) * 1.0, base.height / (BG_SCALE * z)
    cx = base.width / 2 + dx * p * base.width * 0.05
    cy = base.height / 2 + dy * p * base.height * 0.05
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return base.resize((W, H), Image.BICUBIC, box=box, reducing_gap=None)

def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.58)) ** 2)
    a = np.clip((d - 0.55) / 0.7, 0, 1) ** 1.6 * 0.85
    # degradado extra arriba (subtítulos) y abajo
    top = np.clip(1 - y / 560, 0, 1) ** 1.5 * 0.75
    bot = np.clip((y - 1500) / 420, 0, 1) ** 1.5 * 0.6
    a = np.clip(a + top + bot, 0, 0.92)
    im = np.zeros((H, W, 4), np.uint8); im[..., 0:3] = NAVY_D; im[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(im, "RGBA")

def navy_gradient():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H * 0.42) / H) ** 2)
    c0, c1 = np.array(NAVY_L, np.float32), np.array(NAVY_D, np.float32)
    k = np.clip(d / 0.75, 0, 1)[..., None]
    a = c0 * (1 - k) + c1 * k
    im = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
    # retícula sutil tipo "data"
    d2 = ImageDraw.Draw(im)
    for gx in range(0, W, 60): d2.line((gx, 0, gx, H), fill=(255, 255, 255, 8))
    for gy in range(0, H, 60): d2.line((0, gy, W, gy), fill=(255, 255, 255, 8))
    return Image.alpha_composite(Image.new("RGBA", (W, H), NAVY_D + (255,)), im)

# ----------------------------------------------------------------- iconos / gráficos
def ead_card():
    w, h = 820, 520
    im, d, k = ss_canvas(w, h, 3)
    S = lambda *v: tuple(int(a * k) for a in v)
    d.rounded_rectangle(S(0, 0, w - 1, h - 1), 34 * k, fill=(236, 241, 248))
    # bandas de seguridad suaves
    for i in range(0, w + h, 18):
        d.line(S(i, 0, i - h, h), fill=(222, 230, 242), width=3 * k)
    d.rounded_rectangle(S(0, 0, w - 1, 120), 34 * k, fill=NAVY)
    d.rectangle(S(0, 60, w - 1, 120), fill=NAVY)
    d.rectangle(S(0, 120, w - 1, 132), fill=RED)
    d.text(S(36, 26), "PERMISO DE TRABAJO", font=F("InterDisplay-Black.otf", 46 * k), fill=WHITE)
    d.text(S(38, 82), "EMPLOYMENT AUTHORIZATION · EAD", font=F("Inter-SemiBold.otf", 22 * k), fill=(190, 205, 230))
    # foto genérica
    d.rounded_rectangle(S(36, 165, 236, 425), 18 * k, fill=(196, 208, 224))
    d.ellipse(S(91, 200, 181, 290), fill=(140, 158, 184))
    d.pieslice(S(56, 300, 216, 470), 180, 360, fill=(140, 158, 184))
    d.rounded_rectangle(S(36, 165, 236, 425), 18 * k, outline=(160, 175, 200), width=2 * k)
    lab = F("Inter-Bold.otf", 20 * k); val = F("InterDisplay-Bold.otf", 34 * k)
    rows = [("APELLIDO", "XXXXXX"), ("NOMBRE", "XXXXXX"), ("CATEGORÍA", "C00"), ("VÁLIDO HASTA", "00/00/0000")]
    for i, (a, b) in enumerate(rows):
        y = 162 + i * 66
        d.text(S(270, y), a, font=lab, fill=(110, 125, 150))
        d.text(S(270, y + 22), b, font=val, fill=NAVY)
    # chip y MRZ genérica
    d.rounded_rectangle(S(660, 170, 770, 250), 14 * k, fill=(214, 182, 96))
    for yy in (190, 210, 230): d.line(S(660, yy, 770, yy), fill=(180, 150, 70), width=2 * k)
    d.text(S(36, 452), "IAUSA<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<", font=_font("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 26 * k), fill=(120, 135, 160))
    out = ss_done(im, k)
    # marca de agua "MUESTRA"
    wm = text_img("MUESTRA", F("InterDisplay-Black.otf", 120), fill=(254, 74, 85, 40), pad=4).rotate(18, expand=True, resample=Image.BICUBIC)
    out.alpha_composite(wm, ((w - wm.width) // 2 + 120, (h - wm.height) // 2 + 40))
    mask = rrect(w, h, 34, (255, 255, 255, 255)).getchannel("A")
    out.putalpha(ImageChops.multiply(out.getchannel("A"), mask))
    sh = Image.new("RGBA", (w + 120, h + 120), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (60, 75, 60 + w, 75 + h)); sh = sh.filter(ImageFilter.GaussianBlur(26))
    sh.alpha_composite(out, (60, 60)); return sh

def circle_icon(size, bg, draw_fn, ring=None):
    im, d, k = ss_canvas(size, size, 3)
    d.ellipse((0, 0, size * k - 1, size * k - 1), fill=bg)
    if ring: d.ellipse((6 * k, 6 * k, (size - 6) * k, (size - 6) * k), outline=ring, width=4 * k)
    draw_fn(d, size * k, k)
    return ss_done(im, k)

def check_icon(size):
    def f(d, s, k):
        d.line([(s * .27, s * .52), (s * .44, s * .68), (s * .74, s * .34)], fill=WHITE, width=int(s * .1), joint="curve")
        for p in ((s * .27, s * .52), (s * .74, s * .34)):
            r = s * .05; d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=WHITE)
    return glow(circle_icon(size, GREEN, f), 18, GREEN, 0.8)

def x_icon(size):
    def f(d, s, k):
        w = int(s * .1)
        for a, b in (((.32, .32), (.68, .68)), ((.68, .32), (.32, .68))):
            d.line([(s * a[0], s * a[1]), (s * b[0], s * b[1])], fill=WHITE, width=w)
            for p in (a, b):
                r = s * .05; d.ellipse((s * p[0] - r, s * p[1] - r, s * p[0] + r, s * p[1] + r), fill=WHITE)
    return glow(circle_icon(size, RED, f), 18, RED, 0.8)

def plane_shape(d, cx, cy, sc, fill):
    # avión de perfil apuntando a la derecha
    P = lambda pts: [(cx + x * sc, cy + y * sc) for x, y in pts]
    d.rounded_rectangle((cx - 0.9 * sc, cy - 0.11 * sc, cx + 0.95 * sc, cy + 0.11 * sc), 0.11 * sc, fill=fill)
    d.polygon(P([(0.15, 0), (-0.25, -0.85), (-0.05, -0.85), (0.45, 0)]), fill=fill)
    d.polygon(P([(0.15, 0), (-0.25, 0.85), (-0.05, 0.85), (0.45, 0)]), fill=fill)
    d.polygon(P([(-0.65, 0), (-0.9, -0.42), (-0.78, -0.42), (-0.5, 0)]), fill=fill)
    d.polygon(P([(-0.65, 0), (-0.9, 0.42), (-0.78, 0.42), (-0.5, 0)]), fill=fill)

def plane_icon(size):
    def f(d, s, k): plane_shape(d, s / 2, s / 2, s * 0.32, WHITE)
    return circle_icon(size, NAVY_L, f, ring=(255, 255, 255, 120))

def shield_icon(size, label, bg, fg):
    def f(d, s, k):
        cx = s / 2
        pts = [(cx, s * .18), (s * .76, s * .27), (s * .74, s * .55), (cx, s * .82), (s * .26, s * .55), (s * .24, s * .27)]
        d.polygon(pts, fill=fg)
        fn = F("InterDisplay-Black.otf", int(s * .17))
        tw = fn.getlength(label)
        d.text((cx - tw / 2, s * .37), label, font=fn, fill=bg)
    return circle_icon(size, bg, f, ring=(255, 255, 255, 120))

def star_badge(size, label):
    def f(d, s, k):
        cx, cy = s / 2, s / 2
        pts = []
        for i in range(10):
            r = s * (.34 if i % 2 == 0 else .2)
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=WHITE)
        d.ellipse((cx - s * .17, cy - s * .17, cx + s * .17, cy + s * .17), fill=RED)
        fn = F("InterDisplay-Black.otf", int(s * .12)); tw = fn.getlength(label)
        d.text((cx - tw / 2, cy - s * .085), label, font=fn, fill=WHITE)
    return circle_icon(size, RED, f, ring=(255, 255, 255, 140))

def doc_icon(size):
    im, d, k = ss_canvas(size, size, 3); s = size * k
    d.polygon([(s * .2, s * .08), (s * .64, s * .08), (s * .8, s * .24), (s * .8, s * .92), (s * .2, s * .92)], fill=NAVY)
    d.polygon([(s * .64, s * .08), (s * .64, s * .24), (s * .8, s * .24)], fill=NAVY_L)
    for i in range(4): d.rounded_rectangle((s * .3, s * (.36 + i * .1), s * (.7 if i < 3 else .55), s * (.36 + i * .1) + s * .035), s * .02, fill=(200, 212, 230))
    d.ellipse((s * .5, s * .7, s * .72, s * .92), fill=RED)
    pts = [(s * .61 + s * .07 * math.cos(-math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else .45),
            s * .81 + s * .07 * math.sin(-math.pi / 2 + i * math.pi / 5) * (1 if i % 2 == 0 else .45)) for i in range(10)]
    d.polygon(pts, fill=WHITE)
    return ss_done(im, k)

def seal_stamp(size):
    im, d, k = ss_canvas(size, size, 3); s = size * k; c = s / 2
    col = RED + (235,)
    d.ellipse((s * .03, s * .03, s * .97, s * .97), outline=col, width=int(s * .035))
    d.ellipse((s * .2, s * .2, s * .8, s * .8), outline=col, width=int(s * .02))
    fn = F("InterDisplay-Black.otf", int(s * .085))
    txt = "  FUENTE OFICIAL  ★  REGISTRO FEDERAL  ★"
    total = sum(fn.getlength(ch) for ch in txt)
    ang = -math.pi / 2 - (total / (s * .38)) / 2
    tmp_r = s * .385
    for ch in txt:
        cw = fn.getlength(ch)
        a = ang + (cw / 2) / tmp_r
        g = Image.new("RGBA", (int(s * .14), int(s * .14)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((g.width / 2 - cw / 2, g.height * .1), ch, font=fn, fill=col)
        g = g.rotate(-math.degrees(a + math.pi / 2), resample=Image.BICUBIC)
        im.alpha_composite(g, (int(c + tmp_r * math.cos(a) - g.width / 2), int(c + tmp_r * math.sin(a) - g.height / 2)))
        ang += cw / tmp_r
    f2 = F("InterDisplay-Black.otf", int(s * .12))
    for txt2, yy in (("DHS", .36), ("2026", .52)):
        tw = f2.getlength(txt2); d.text((c - tw / 2, s * yy), txt2, font=f2, fill=col)
    out = ss_done(im, k)
    # textura de tinta (ruido) para efecto sello
    rng = np.random.default_rng(3)
    nz = (rng.random((size, size)) > 0.18).astype(np.uint8) * 255
    a = np.asarray(out.getchannel("A")).astype(np.uint16) * nz // 255
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out

def magnifier(size, col=RED):
    im, d, k = ss_canvas(size, size, 3); s = size * k
    d.ellipse((s * .06, s * .06, s * .66, s * .66), fill=(254, 74, 85, 45), outline=col, width=int(s * .07))
    d.line([(s * .6, s * .6), (s * .9, s * .9)], fill=col, width=int(s * .12))
    r = s * .06; d.ellipse((s * .9 - r, s * .9 - r, s * .9 + r, s * .9 + r), fill=col)
    d.arc((s * .16, s * .16, s * .56, s * .56), 200, 250, fill=(255, 255, 255, 160), width=int(s * .025))
    return ss_done(im, k)

def arrow_img(length, col=WHITE):
    im, d, k = ss_canvas(length, 40, 3)
    d.line([(0, 20 * k), ((length - 22) * k, 20 * k)], fill=col, width=6 * k)
    d.polygon([((length - 30) * k, 6 * k), (length * k, 20 * k), ((length - 30) * k, 34 * k)], fill=col)
    return ss_done(im, k)

# --- mapa de EE. UU. (contorno aproximado de los 48 estados contiguos, dibujado a mano)
US = [(-124.7, 48.4), (-123.1, 48.2), (-122.8, 49.0), (-95.2, 49.0), (-94.8, 49.4), (-94.6, 48.7), (-91.4, 48.1), (-89.6, 48.0),
      (-88.4, 48.3), (-84.8, 46.9), (-84.3, 46.5), (-83.6, 46.1), (-82.5, 45.3), (-82.4, 43.0), (-83.1, 42.0), (-82.5, 41.7),
      (-79.0, 42.9), (-79.2, 43.4), (-76.4, 44.2), (-75.0, 44.9), (-71.5, 45.0), (-70.8, 45.4), (-70.0, 46.7), (-69.2, 47.45),
      (-68.2, 47.35), (-67.8, 47.1), (-67.8, 45.7), (-67.0, 44.8), (-68.8, 44.4), (-70.2, 43.6), (-70.8, 42.9), (-70.6, 42.6),
      (-71.0, 42.3), (-70.0, 41.8), (-70.5, 41.5), (-71.9, 41.3), (-73.6, 40.95), (-74.0, 40.6), (-74.0, 40.0), (-74.9, 38.9),
      (-75.1, 38.5), (-75.9, 37.3), (-76.0, 36.9), (-75.5, 35.3), (-76.5, 34.7), (-77.9, 33.9), (-79.2, 33.2), (-80.9, 32.0),
      (-81.4, 30.7), (-81.0, 29.2), (-80.5, 28.0), (-80.0, 26.7), (-80.2, 25.7), (-80.9, 25.1), (-81.7, 25.9), (-82.6, 27.5),
      (-82.8, 28.9), (-83.7, 29.9), (-84.5, 30.0), (-85.4, 29.7), (-86.5, 30.4), (-88.0, 30.4), (-89.6, 30.2), (-89.2, 29.1),
      (-90.5, 29.1), (-91.8, 29.5), (-93.8, 29.7), (-94.8, 29.3), (-96.4, 28.3), (-97.2, 27.6), (-97.4, 25.9), (-99.1, 26.4),
      (-100.3, 28.0), (-101.4, 29.8), (-102.4, 29.8), (-103.1, 29.0), (-104.5, 29.6), (-106.5, 31.8), (-108.2, 31.8), (-108.2, 31.3),
      (-111.1, 31.3), (-114.8, 32.5), (-114.7, 32.7), (-117.1, 32.5), (-118.4, 33.8), (-120.6, 34.6), (-121.9, 36.6), (-122.5, 37.8),
      (-123.7, 38.9), (-124.4, 40.4), (-124.2, 41.9), (-124.5, 42.8), (-124.0, 46.2), (-124.1, 47.0)]
AIRPORTS = [("SEA", -122.3, 47.45), ("SFO", -122.4, 37.6), ("LAX", -118.4, 33.94), ("LAS", -115.15, 36.08), ("PHX", -112.0, 33.43),
            ("DEN", -104.67, 39.86), ("DFW", -97.04, 32.9), ("IAH", -95.34, 29.98), ("ORD", -87.9, 41.98), ("ATL", -84.43, 33.64),
            ("MCO", -81.3, 28.43), ("MIA", -80.29, 25.8), ("JFK", -73.78, 40.64), ("BOS", -71.0, 42.36)]
MAP_W = 1000
LON0, LON1, LAT0, LAT1 = -125.5, -66.2, 24.5, 49.6
KX = math.cos(math.radians(38))
MAP_H = int(MAP_W * (LAT1 - LAT0) / ((LON1 - LON0) * KX))
def proj(lon, lat): return ((lon - LON0) / (LON1 - LON0) * MAP_W, (LAT1 - lat) / (LAT1 - LAT0) * MAP_H)

def us_map():
    pad = 40
    im, d, k = ss_canvas(MAP_W + pad * 2, MAP_H + pad * 2, 3)
    pts = [((x + pad) * k, (y + pad) * k) for x, y in (proj(*p) for p in US)]
    d.polygon(pts, fill=(24, 62, 128, 235))
    # retícula de puntos tipo "data map" dentro del contorno
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    dots = Image.new("RGBA", im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(dots)
    step = 22 * k
    for yy in range(0, im.height, step):
        for xx in range(0, im.width, step):
            dd.ellipse((xx - 3 * k, yy - 3 * k, xx + 3 * k, yy + 3 * k), fill=(120, 165, 230, 70))
    dots.putalpha(ImageChops.multiply(dots.getchannel("A"), mask))
    im.alpha_composite(dots)
    d.line(pts + [pts[0]], fill=(150, 190, 245, 255), width=4 * k, joint="curve")
    out = ss_done(im, k)
    return glow(out, 22, (60, 120, 220), 0.55), pad + 44  # 44 = pad del glow

# ----------------------------------------------------------------- subtítulos
WORDS_ = json.load(open(WORDS))
FIX = {"EAB,": "EAD,"}
for w in WORDS_: w["w"] = FIX.get(w["w"], w["w"])
SUB_FONT = F("InterDisplay-Black.otf", 70)
def build_groups():
    groups, cur = [], []
    for i, w in enumerate(WORDS_):
        if cur and (len(cur) >= 4 or w["s"] - cur[-1]["e"] > 0.33 or cur[-1]["w"][-1] in ".,?!" or
                    SUB_FONT.getlength(" ".join(x["w"] for x in cur + [w]).upper()) > 940):
            groups.append(cur); cur = []
        cur.append(w)
    groups.append(cur)
    out = []
    for gi, g in enumerate(groups):
        end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.5
        end = min(end, g[-1]["e"] + 0.6)
        out.append((g[0]["s"], end, g))
    return out
GROUPS = build_groups()
_wcache = {}
def word_sprite(txt, hl):
    key = (txt, hl)
    if key not in _wcache:
        t = text_img(txt.upper(), SUB_FONT, fill=WHITE, stroke=5, stroke_fill=(5, 15, 40), shadow=5, pad=8, baseline=True)
        if hl:
            bg = rrect(t.width + 14, t.height - 6, 18, RED + (255,))
            im = Image.new("RGBA", (t.width + 14, t.height + 4), (0, 0, 0, 0))
            im.alpha_composite(bg, (0, 6)); im.alpha_composite(t, (7, 0)); t = im
        _wcache[key] = t
    return _wcache[key]

def draw_subs(fr, t):
    for (a, b, g) in GROUPS:
        if not (a - 0.05 <= t < b): continue
        gin = eo(prog(t, a - 0.05, 0.18))
        sprites = [word_sprite(w["w"], False) for w in g]
        space = 14
        total = sum(s.width for s in sprites) + space * (len(sprites) - 1)
        x = W / 2 - total / 2
        cy = 330 + (1 - gin) * 25
        for w, s in zip(g, sprites):
            cx = x + s.width / 2
            if t >= w["s"] - 0.03:
                active = w["s"] - 0.03 <= t < max(w["e"], w["s"] + 0.18)
                if active:
                    hs = word_sprite(w["w"], True)
                    pop = 1 + 0.10 * (1 - eo(prog(t, w["s"] - 0.03, 0.15)))
                    paste(fr, hs, cx, cy, pop, gin)
                else:
                    p = eo(prog(t, w["s"] - 0.03, 0.12))
                    paste(fr, s, cx, cy + (1 - p) * 14, 1.0, gin * p)
            x += s.width + space
        return

# ----------------------------------------------------------------- recursos pre-construidos
class R: pass
def build():
    r = R()
    r.vig = make_vignette()
    r.grad = navy_gradient()
    r.card = ead_card()
    r.q = glow(text_img("?", F("InterDisplay-Black.otf", 300), fill=RED, pad=10), 30, RED, 0.9)
    r.h1 = multiline(["¿Te protege"], F("InterDisplay-Black.otf", 118), shadow=6)
    r.h2 = multiline(["de ICE?"], F("InterDisplay-Black.otf", 140), fill=RED, shadow=6)
    # escena 2
    r.chip = rrect(560, 74, 37, RED + (255,))
    r.chip.alpha_composite(text_img("PERMISO DE TRABAJO (EAD)", F("Inter-ExtraBold.otf", 32), pad=0), (36, 18))
    r.panel = rrect(470, 800, 36, (8, 26, 62, 205), outline=(120, 160, 220, 110), width=2)
    r.yes = text_img("SÍ", F("InterDisplay-Black.otf", 56), fill=GREEN, pad=4)
    r.no = text_img("NO", F("InterDisplay-Black.otf", 56), fill=RED, pad=4)
    r.check = check_icon(170)
    r.x = x_icon(120)
    f54 = F("InterDisplay-ExtraBold.otf", 56)
    r.t_ok = multiline(wrap("Te permite trabajar", f54, 400), f54, shadow=3)
    f44 = F("InterDisplay-ExtraBold.otf", 44)
    r.t_x1 = multiline(wrap("No te da estatus migratorio", f44, 400), f44, shadow=3)
    r.t_x2 = multiline(wrap("No frena una deportación", f44, 400), f44, shadow=3)
    r.legal = text_img("Información general, no es asesoría legal", F("Inter-Medium.otf", 30), fill=(205, 215, 235), shadow=2)
    # escena 3
    r.paper = rrect(920, 860, 30, PAPER + (255,))
    sh = Image.new("RGBA", (1040, 980), (0, 0, 0, 0)); sh.paste((0, 0, 0, 160), (60, 80, 980, 940))
    r.paper_sh = sh.filter(ImageFilter.GaussianBlur(30))
    r.doc = doc_icon(110)
    r.aviso = text_img("AVISO OFICIAL", F("Inter-Black.otf", 30), fill=RED, pad=0)
    r.aviso2 = text_img("Departamento de Seguridad Nacional", F("Inter-SemiBold.otf", 26), fill=(110, 120, 140), pad=0)
    r.qmark = text_img("“", _font(SERIF_B, 230), fill=RED, pad=0)
    fq = _font(SERIF_B, 64)
    r.qlines = wrap("La autorización laboral por sí sola no impide una expulsión.", fq, 760)
    r.qfont = fq
    r.qwords = []  # (línea, sprite)
    for li, ln in enumerate(r.qlines):
        for w in ln.split():
            r.qwords.append((li, w, text_img(w, fq, fill=NAVY, pad=4, baseline=True)))
    r.src = multiline(["Aviso del DHS · Registro Federal", "5 de junio de 2026"], F("Inter-Bold.otf", 34), fill=NAVY, shadow=0, align="left")
    r.seal = seal_stamp(220)
    # escena 4
    r.hay = glow(text_img("Y HAY MÁS…", F("InterDisplay-Black.otf", 110), fill=WHITE, shadow=6), 20, RED, 0.5)
    r.i_plane = plane_icon(210); r.i_tsa = shield_icon(210, "TSA", NAVY_L, WHITE); r.i_ice = star_badge(210, "ICE")
    fl = F("Inter-ExtraBold.otf", 36)
    r.l_plane = text_img("Vuelo", fl, shadow=3); r.l_tsa = text_img("TSA", fl, shadow=3); r.l_ice = text_img("ICE", fl, fill=RED, shadow=3)
    r.arrow = arrow_img(110)
    r.datos = multiline(["Datos de vuelos", "dentro de EE. UU."], F("InterDisplay-Black.otf", 76), colors=[WHITE, (140, 190, 255)], shadow=5)
    src = rrect(980, 104, 18, (8, 26, 62, 225))
    ImageDraw.Draw(src).rectangle((0, 0, 12, 104), fill=RED)
    src.alpha_composite(text_img("FUENTE", F("Inter-Black.otf", 24), fill=RED, pad=0), (36, 16))
    src.alpha_composite(text_img("AILA – Asociación de Abogados de Inmigración", F("Inter-Bold.otf", 34), pad=0), (36, 50))
    r.srcbar = src
    r.list = passenger_list()
    r.mag = magnifier(230)
    hl = rrect(960, 150, 24, RED + (255,))
    hl.alpha_composite(multiline(["Personas con orden final", "de deportación"], F("InterDisplay-Black.otf", 52), shadow=0), (40, 10))
    r.hl = glow(hl, 26, RED, 0.7)
    # escena 5
    r.map, r.map_pad = us_map()
    r.dot = glow(circle_icon(26, RED + (255,), lambda d, s, k: None), 16, RED, 1.0)
    r.ring = ring_img(120)
    r.ap_font = F("Inter-ExtraBold.otf", 24)
    r.ap = {c: text_img(c, r.ap_font, fill=WHITE, shadow=2, pad=2) for c, *_ in AIRPORTS}
    r.arr = multiline(["Arrestos en", "aeropuertos"], F("InterDisplay-Black.otf", 108), colors=[WHITE, RED], shadow=6)
    # escena 6
    r.si = text_img("SI TE DETIENEN:", F("InterDisplay-Black.otf", 84), shadow=6)
    tips = [("1", "Mantén la calma", "🧘"), ("2", "No corras", "🚫"), ("3", "Pide un abogado", "⚖️")]
    r.tips = [tip_card(n, txt, em) for n, txt, em in tips]
    # escena 7
    r.sab = multiline(["¿Sabías esto?"], F("InterDisplay-Black.otf", 120), shadow=6)
    r.btnA = poll_btn("A)", "Sí", "👍"); r.btnB = poll_btn("B)", "No", "😳")
    sh_ = text_img("Mándaselo a quien lo necesite  →", F("Inter-Bold.otf", 40), fill=(220, 230, 250), shadow=3)
    r.share = sh_
    r.brand = brand_bug()
    # cierre de marca
    r.close = load_close()
    return r

def passenger_list():
    w, h = 960, 640
    im = rrect(w, h, 28, (240, 244, 250, 245))
    d = ImageDraw.Draw(im)
    fh = F("Inter-Black.otf", 24); fr = F("Inter-SemiBold.otf", 26); mono = _font("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 26)
    d.rounded_rectangle((0, 0, w, 74), 28, fill=NAVY); d.rectangle((0, 40, w, 74), fill=NAVY)
    d.text((34, 24), "LISTA DE PASAJEROS · VUELOS NACIONALES", font=fh, fill=WHITE)
    rng = np.random.default_rng(11)
    for i in range(8):
        y = 96 + i * 66
        if i % 2 == 0: d.rectangle((14, y - 8, w - 14, y + 52), fill=(226, 233, 244))
        d.text((34, y + 6), f"{1042 + i * 37:05d}", font=mono, fill=(90, 105, 130))
        nw = int(rng.uniform(220, 340))
        d.rounded_rectangle((170, y + 8, 170 + nw, y + 36), 10, fill=(150, 165, 190))   # nombre oculto
        d.text((600, y + 6), f"VUELO {rng.integers(100, 2999)}", font=fr, fill=NAVY)
        d.text((820, y + 6), ["ATL", "LAX", "ORD", "DFW", "MIA", "JFK", "DEN", "IAH"][i], font=fr, fill=(90, 105, 130))
    return im

def ring_img(size):
    im, d, k = ss_canvas(size, size, 3)
    d.ellipse((4 * k, 4 * k, (size - 4) * k, (size - 4) * k), outline=RED + (255,), width=4 * k)
    return ss_done(im, k)

def tip_card(num, txt, em):
    w, h = 960, 210
    c = rrect(w, h, 34, (8, 26, 62, 215), outline=(120, 160, 220, 110), width=2)
    badge = glow(circle_icon(150, RED + (255,), lambda d, s, k: None), 16, RED, 0.6)
    nb = text_img(num, F("InterDisplay-Black.otf", 110), pad=0)
    badge.alpha_composite(nb, ((badge.width - nb.width) // 2, (badge.height - nb.height) // 2 - 4))
    out = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    out.alpha_composite(c, (20, 20))
    out.alpha_composite(badge, (20 + 30 - 16, 20 + (h - badge.height) // 2))
    e = emoji_img(em, 96)
    out.alpha_composite(e, (20 + 222, 20 + (h - e.height) // 2))
    t = text_img(txt, F("InterDisplay-Black.otf", 62), shadow=3)
    out.alpha_composite(t, (20 + 345, 20 + (h - t.height) // 2))
    return out

def poll_btn(letter, txt, em):
    w, h = 820, 170
    b = rrect(w, h, 85, WHITE + (255,))
    d = ImageDraw.Draw(b)
    t = text_img(f"{letter} {txt}", F("InterDisplay-Black.otf", 80), fill=NAVY, pad=0)
    b.alpha_composite(t, (70, (h - t.height) // 2 - 4))
    e = emoji_img(em, 100); b.alpha_composite(e, (w - e.width - 50, (h - e.height) // 2))
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); sh.paste((0, 0, 0, 140), (40, 54, 40 + w, 54 + h))
    sh = sh.filter(ImageFilter.GaussianBlur(18)); sh.alpha_composite(b, (40, 40)); return sh

def brand_bug():
    m = magnifier(52, RED)
    t1 = text_img("CAPITAL", F("Inter-Black.otf", 24), pad=0); t2 = text_img("CURIOSO", F("Inter-Black.otf", 24), fill=RED, pad=0)
    out = Image.new("RGBA", (220, 60), (0, 0, 0, 0))
    out.alpha_composite(m, (0, 4)); out.alpha_composite(t1, (64, 6)); out.alpha_composite(t2, (64, 32))
    return out

def load_close():
    p = os.path.join(ASSETS, "1bc15753-capital_curioso_cierre.mp4")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [raw[i * W * H * 3:(i + 1) * W * H * 3] for i in range(n)]

# ----------------------------------------------------------------- escenas
SC = [(0.0, 6.1), (6.1, 15.7), (15.7, 23.1), (23.1, 35.6), (35.6, 38.2), (38.2, 42.9), (42.9, CLOSE_T)]

def s1(fr, t, r):
    fr.alpha_composite(kenburns("passport", t, 0, 6.1, 1.05, 1.2, 0.3, -0.2, blur=14, dark=0.75))
    fr.alpha_composite(r.vig)
    p = eo(prog(t, 0.05, 0.7))
    z = 0.86 + 0.16 * (t / 6.1) + (0.03 * eo(prog(t, 4.74, 0.3)) if t > 4.74 else 0)
    shake = math.sin(t * 60) * 6 * (1 - prog(t, 4.74, 0.35)) if t > 4.74 else 0
    paste(fr, r.card, W / 2 + shake, 960 + (1 - p) * 300, z * (0.9 + 0.1 * p), p, rot=-3 + 2 * prog(t, 0, 6.1))
    # signo de interrogación palpitante
    qp = eback(prog(t, 0.6, 0.5))
    beat = 1 + 0.09 * max(0, math.sin(2 * math.pi * 1.3 * (t - 0.6))) ** 3
    paste(fr, r.q, 860, 700, qp * beat, clamp(qp), rot=12)
    a1 = eo(prog(t, 0.9, 0.5)); a2 = eback(prog(t, 2.8, 0.45))
    paste(fr, r.h1, W / 2, 1390 + (1 - a1) * 60, 1, a1)
    paste(fr, r.h2, W / 2, 1530, 0.6 + 0.4 * a2, clamp(a2 * 1.4))

def s2(fr, t, r):
    fr.alpha_composite(kenburns("office", t, 6.1, 15.7, 1.0, 1.1, -0.3, 0.1, blur=6, dark=0.8))
    fr.alpha_composite(r.vig)
    c = eback(prog(t, 6.25, 0.45)); paste(fr, r.chip, W / 2, 560, 0.7 + 0.3 * c, clamp(c * 2))
    for i, (x, ta) in enumerate(((300, 6.5), (780, 6.7))):
        p = eo(prog(t, ta, 0.55))
        paste(fr, r.panel, x, 1060 + (1 - p) * 200, 1, p)
        paste(fr, r.yes if i == 0 else r.no, x, 715 + (1 - p) * 200, 1, p)
    # divisor (se dibuja)
    dp = eo(prog(t, 6.6, 0.6))
    if dp > 0:
        _ov(fr).line((540, 670, 540, 670 + 780 * dp), fill=(255, 255, 255, 90), width=3)
    # columna izquierda: check verde
    ck = eback(prog(t, 10.1, 0.45), 2.2)
    paste(fr, r.check, 300, 940, ck, clamp(ck * 2))
    tp = eo(prog(t, 10.3, 0.4)); paste(fr, r.t_ok, 300, 1130 + (1 - tp) * 30, 1, tp)
    # columna derecha: X una por una
    for (ta, txt, y) in ((11.62, r.t_x1, 850), (13.82, r.t_x2, 1190)):
        xp = eback(prog(t, ta, 0.4), 2.5)
        sh = math.sin((t - ta) * 70) * 10 * (1 - prog(t, ta, 0.35)) if t > ta else 0
        paste(fr, r.x, 780 + sh, y, xp, clamp(xp * 2))
        tp = eo(prog(t, ta + 0.12, 0.35)); paste(fr, txt, 780, y + 150 + (1 - tp) * 25, 1, tp)
    lp_ = eo(prog(t, 6.9, 0.6)); paste(fr, r.legal, W / 2, 1560, 1, lp_)

def s3(fr, t, r):
    fr.alpha_composite(kenburns("justice", t, 15.7, 23.1, 1.12, 1.0, 0.2, -0.1, blur=5, dark=0.78))
    fr.alpha_composite(r.vig)
    p = eo(prog(t, 15.75, 0.6))
    cy = 1010 + (1 - p) * 260
    paste(fr, r.paper_sh, W / 2, cy + 10, 1, p)
    paste(fr, r.paper, W / 2, cy, 1, p)
    top = cy - 430
    if p > 0.01:
        paste(fr, r.doc, 140 + 55, top + 95, 1, p)
        paste(fr, r.aviso, 270 + r.aviso.width / 2, top + 78, 1, p)
        paste(fr, r.aviso2, 270 + r.aviso2.width / 2, top + 118, 1, p)
        _ov(fr).line((100, top + 180, 100 + 880 * eo(prog(t, 16.0, 0.6)), top + 180), fill=(200, 205, 215, int(255 * p)), width=3)
        paste(fr, r.qmark, 135, top + 262, 1, eo(prog(t, 15.9, 0.4)))
    # cita palabra por palabra
    n = len(r.qwords); lh = 84
    x = {}
    ts = [15.95 + i * (2.0 / n) for i in range(n)]
    for i, (li, w, spr) in enumerate(r.qwords):
        if li not in x: x[li] = 190
        wp = eo(prog(t, ts[i], 0.25))
        paste(fr, spr, x[li] + spr.width / 2, top + 260 + li * lh + (1 - wp) * 18, 1, wp * p)
        x[li] += spr.width + r.qfont.getlength(" ") - 8
    # subrayado rojo bajo "no impide una expulsión"
    up = eo(prog(t, 18.2, 0.5))
    ylast = top + 260 + (len(r.qlines) - 1) * lh + 44
    if up > 0:
        _ov(fr).line((190, ylast, 190 + (x[len(r.qlines) - 1] - 190) * up, ylast), fill=RED + (230,), width=8)
    # rótulo de fuente
    sp = eo(prog(t, 17.95, 0.5))
    sy = top + 260 + len(r.qlines) * lh + 70
    _ov(fr).rectangle((140, sy - 6, 148, sy + r.src.height - 30), fill=RED + (int(255 * sp * p),))
    paste(fr, r.src, 170 + r.src.width / 2 + (1 - sp) * -30, sy + r.src.height / 2 - 18, 1, sp * p)
    # sello animado
    st = prog(t, 19.85, 0.18)
    if st > 0:
        sc = 1.9 - 0.9 * eo(st)
        paste(fr, r.seal, 860, top + 120, sc, clamp(st * 1.5), rot=-14 + 6 * (1 - st))

def s4(fr, t, r):
    if t < 32.3:
        fr.alpha_composite(kenburns("plane", t, 23.1, 32.3, 1.0, 1.15, 0, -0.3, blur=2, dark=0.7))
    else:
        bgA = kenburns("turnstile", t, 31.9, 35.6, 1.04, 1.12, 0.2, 0, blur=6, dark=0.82)
        if t < 32.6:
            bgB = kenburns("plane", t, 23.1, 32.3, 1.0, 1.15, 0, -0.3, blur=2, dark=0.7)
            bgA = Image.blend(bgB, bgA, eio(prog(t, 32.3, 0.3)))
        fr.alpha_composite(bgA)
    fr.alpha_composite(r.vig)
    # "Y HAY MÁS…"
    hp_ = eback(prog(t, 23.18, 0.4)); ho = 1 - eo(prog(t, 24.3, 0.35))
    paste(fr, r.hay, W / 2, 960, 0.6 + 0.4 * hp_, clamp(hp_ * 2) * ho)
    # barra de fuente AILA
    sp = eo(prog(t, 24.25, 0.5)) * (1 - eo(prog(t, 35.2, 0.3)))
    paste(fr, r.srcbar, W / 2 + (1 - sp) * -200, 1610, 1, sp)
    # flujo avión → TSA → ICE
    out = eo(prog(t, 31.9, 0.4))
    fy = 870 - out * 330
    fa = 1 - out
    icons = [(r.i_plane, r.l_plane, 190, 26.95), (r.i_tsa, r.l_tsa, 540, 27.2), (r.i_ice, r.l_ice, 890, 28.42)]
    for k, (ic, lb, x, ta) in enumerate(icons):
        ip = eback(prog(t, ta, 0.45), 2)
        paste(fr, ic, x, fy, ip * (1 + 0.04 * math.sin(t * 4 + k)), clamp(ip * 2) * fa)
        paste(fr, lb, x, fy + 145, 1, eo(prog(t, ta + 0.15, 0.3)) * fa)
    for k, (x0, ta) in enumerate(((365, 27.1), (715, 28.2))):
        ap = eo(prog(t, ta, 0.35))
        if ap > 0 and fa > 0:
            aw = r.arrow.crop((0, 0, max(1, int(r.arrow.width * ap)), r.arrow.height))
            paste(fr, aw, x0 - r.arrow.width / 2 + aw.width / 2, fy, 1, fa)
            # paquetes de datos viajando
            if ap >= 1:
                for j in range(3):
                    ph = ((t * 1.2 + j / 3) % 1)
                    px = x0 - 55 + ph * 100
                    a = math.sin(ph * math.pi) * fa
                    paste(fr, r.dot, px, fy - 38, 0.55, a)
    dp = eo(prog(t, 29.6, 0.5)) * fa
    paste(fr, r.datos, W / 2, 1200 + (1 - dp) * 40, 1, dp)
    # lista + lupa
    lp_ = eo(prog(t, 32.0, 0.5)) * (1 - eo(prog(t, 35.25, 0.3)))
    ly = 1000
    if lp_ > 0:
        paste(fr, r.list, W / 2, ly + (1 - lp_) * 120, 1, lp_)
        sweep = eio(prog(t, 32.3, 2.0))
        row_hl = 5
        y_rows = [ly - 320 + 96 + i * 66 + 22 for i in range(8)]
        target = y_rows[row_hl]
        my = y_rows[0] + (y_rows[-1] - y_rows[0]) * sweep if t < 34.3 else y_rows[-1] + (target - y_rows[-1]) * eo(prog(t, 34.3, 0.15))
        mx = 300 + 420 * math.sin(sweep * math.pi * 2.2) * 0.5 + 200
        # barra de escaneo
        if t < 34.4:
            _ov(fr).rectangle((70, my - 26, 1010, my + 26), fill=RED + (int(60 * lp_),))
        hp2 = eback(prog(t, 34.4, 0.4), 1.6)
        if hp2 > 0:
            _ov(fr).rectangle((62, target - 32, 1018, target + 32), fill=RED + (int(70 * lp_),), outline=RED + (255,), width=4)
            paste(fr, r.hl, W / 2, ly + 470, 0.7 + 0.3 * hp2, clamp(hp2 * 2) * lp_)
        paste(fr, r.mag, mx, my + 40, 1, lp_)

def s5(fr, t, r):
    fr.alpha_composite(kenburns("airport", t, 35.6, 38.2, 1.0, 1.08, 0, 0.2, blur=8, dark=0.88))
    fr.alpha_composite(r.vig)
    p = eo(prog(t, 35.6, 0.5))
    mz = 1.08 - 0.08 * p
    mcx, mcy = W / 2, 930
    paste(fr, r.map, mcx, mcy, mz, p)
    ox = mcx - r.map.width * mz / 2 + r.map_pad * mz
    oy = mcy - r.map.height * mz / 2 + r.map_pad * mz
    for k, (code, lon, lat) in enumerate(AIRPORTS):
        ta = 36.0 + k * 0.11
        if t < ta: continue
        x, y = proj(lon, lat); x = ox + x * mz; y = oy + y * mz
        dp = eback(prog(t, ta, 0.3), 2.5)
        rp = ((t - ta) % 1.1) / 1.1
        paste(fr, r.ring, x, y, 0.2 + rp * 0.9, (1 - rp) * 0.9)
        paste(fr, r.dot, x, y, dp, clamp(dp * 2))
        dx = 34 if code not in ("MIA", "BOS", "JFK", "MCO") else -34
        paste(fr, r.ap[code], x + dx, y - 26, 1, eo(prog(t, ta + 0.1, 0.25)) * 0.95)
    tp = eback(prog(t, 35.9, 0.45))
    paste(fr, r.arr, W / 2, 1420, 0.8 + 0.2 * tp, clamp(tp * 2))

def s6(fr, t, r):
    fr.alpha_composite(kenburns("guards", t, 38.2, 42.9, 1.0, 1.1, 0.1, 0, blur=6, dark=0.82))
    fr.alpha_composite(r.vig)
    hp_ = eback(prog(t, 38.25, 0.4)); paste(fr, r.si, W / 2, 600, 0.7 + 0.3 * hp_, clamp(hp_ * 2))
    for k, ta in enumerate((39.5, 40.56, 41.78)):
        p = eback(prog(t, ta, 0.45), 1.4)
        paste(fr, r.tips[k], W / 2 + (1 - clamp(p)) * 500, 840 + k * 250, 1, clamp(p * 1.6))

def s7(fr, t, r):
    fr.alpha_composite(r.grad)
    hp_ = eback(prog(t, 42.95, 0.45))
    paste(fr, r.sab, W / 2, 700, 0.6 + 0.4 * hp_, clamp(hp_ * 2))
    for k, (b, ta) in enumerate(((r.btnA, 43.25), (r.btnB, 43.45))):
        p = eback(prog(t, ta, 0.4), 2)
        pulse = 1 + 0.025 * math.sin((t - ta) * 5 + k * 1.5) if t > ta + 0.4 else 1
        paste(fr, b, W / 2, 960 + k * 220, p * pulse, clamp(p * 2))
    sp = eo(prog(t, 44.28, 0.4))
    paste(fr, r.share, W / 2, 1460 + (1 - sp) * 30, 1, sp)
    # salida: zoom + destello hacia el cierre
    zp = prog(t, 45.6, 0.4)
    if zp > 0:
        fl = Image.new("RGBA", (W, H), WHITE + (int(200 * zp * zp),)); fr.alpha_composite(fl)

SCENES = [s1, s2, s3, s4, s5, s6, s7]

def wipe(fr, t):
    """Cortinilla diagonal roja/azul en los cortes de escena."""
    for (a, _) in SC[1:]:
        d = t - (a - 0.22)
        if 0 <= d <= 0.44:
            p = d / 0.44
            dr = ImageDraw.Draw(fr)
            for col, off in ((RED + (255,), 0.0), (NAVY + (255,), 0.12)):
                q = eio(clamp((p - off) / 0.88))
                x = -1400 + q * (W + 2400)
                dr.polygon([(x, 0), (x + 420, 0), (x + 420 - 700, H), (x - 700, H)], fill=col)

def render_frame(i):
    t = i / FPS
    r = RES
    if t >= CLOSE_T:
        j = min(int((t - CLOSE_T) * FPS), len(r.close) - 1)
        fr = Image.frombytes("RGB", (W, H), r.close[j]).convert("RGBA")
        fl = 1 - prog(t, CLOSE_T, 0.35)
        if fl > 0: fr.alpha_composite(Image.new("RGBA", (W, H), WHITE + (int(200 * fl * fl),)))
        draw_subs(fr, t)
        return fr.convert("RGB").tobytes()
    fr = Image.new("RGBA", (W, H), NAVY_D + (255,))
    for (a, b), fn in zip(SC, SCENES):
        if a <= t < b: fn(fr, t, r); break
    fr.alpha_composite(r.brand, (40, 70))
    # barra de progreso superior
    ImageDraw.Draw(fr).rectangle((0, 0, int(W * t / TOTAL), 8), fill=RED + (255,))
    wipe(fr, t)
    draw_subs(fr, t)
    return fr.convert("RGB").tobytes()

RES = None
def init():
    global RES
    RES = build()

if __name__ == "__main__":
    only = os.environ.get("FRAMES")
    if only:  # previsualización de cuadros sueltos
        init()
        for s in only.split(","):
            i = int(float(s) * FPS)
            Image.frombytes("RGB", (W, H), render_frame(i)).save(f"prev_{s}.png")
        sys.exit()
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", MIX, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
                            "-tune", "film", "-x264-params", "aq-mode=3", "-movflags", "+faststart",
                            "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
                            "-t", f"{TOTAL:.3f}", OUT], stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=init) as pool:
        for k, buf in enumerate(pool.imap(render_frame, range(NFRAMES), chunksize=4)):
            enc.stdin.write(buf)
            if k % 150 == 0: print(f"{k}/{NFRAMES}", flush=True)
    enc.stdin.close(); enc.wait()
    print("done", OUT)
