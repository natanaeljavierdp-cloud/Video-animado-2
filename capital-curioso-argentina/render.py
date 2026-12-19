"""Render 2D del video (Python + numpy/OpenCV/PIL -> ffmpeg).
Uso: python3 render.py <frame_ini> <frame_fin> <salida.mp4>   |  python3 render.py still <t> <png>
"""
import os, sys, math, json, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *  # noqa

Image.MAX_IMAGE_PIXELS = None
SCR = WORK
FONTS = os.path.join(SCR, "fonts")
IMGS = os.path.join(SCR, "imgs")
MAPD = os.path.join(SCR, "map")

NAVY = (11, 31, 58)
RED = (214, 40, 40)
WHITE = (255, 255, 255)
GRAYBLUE = (143, 163, 191)
BLUE = (46, 111, 216)

# ---------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, t0, d):
    return clamp((t - t0) / d) if d > 0 else float(t >= t0)


def eo(x):  # ease out cubic
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def eback(x, s=1.7):
    x = clamp(x)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        p = {
            "anton": os.path.join(FONTS, "Anton.ttf"),
            "black": "/usr/share/fonts/opentype/inter/Inter-Black.otf",
            "xbold": "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
            "bold": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
            "semi": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
            "med": "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
        }[name]
        _fc[k] = ImageFont.truetype(p, size)
    return _fc[k]


_sc = {}


def text_sprite(txt, fname, size, color=WHITE, shadow=True, stroke=0, stroke_col=(0, 0, 0), track=0):
    k = (txt, fname, size, color, shadow, stroke, stroke_col, track)
    if k in _sc:
        return _sc[k]
    f = font(fname, size)
    if track:
        widths = [f.getlength(c) + track for c in txt]
        tw = int(sum(widths) - track)
    else:
        tw = int(f.getlength(txt))
    asc, desc = f.getmetrics()
    pad = 30
    im = Image.new("RGBA", (tw + pad * 2 + stroke * 2, asc + desc + pad * 2 + stroke * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    org = (pad + stroke, pad + stroke)

    def draw(dd, col, sw=0):
        if track:
            x = org[0]
            for c in txt:
                dd.text((x, org[1]), c, font=f, fill=col, stroke_width=sw, stroke_fill=stroke_col if sw else None)
                x += f.getlength(c) + track
        else:
            dd.text(org, txt, font=f, fill=col, stroke_width=sw, stroke_fill=stroke_col if sw else None)

    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(sh), (0, 0, 0, 200), stroke)
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.08 + 3))
        im = Image.alpha_composite(im, sh)
        d = ImageDraw.Draw(im)
    draw(d, color + (255,) if len(color) == 3 else color, stroke)
    bb = im.getbbox()
    im = im.crop(bb) if bb else im
    _sc[k] = im
    return im


def paste(dst, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0, anchor="c"):
    """Pega sprite RGBA en dst (PIL RGBA) con escala/alfa/rotación, centrado en (cx,cy)."""
    if alpha <= 0.003 or scale <= 0.01:
        return
    s = spr
    if abs(scale - 1) > 1e-3:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = s.getchannel("A").point(lambda v: int(v * alpha))
        s = s.copy()
        s.putalpha(a)
    if anchor == "c":
        x, y = int(cx - s.width / 2), int(cy - s.height / 2)
    elif anchor == "l":
        x, y = int(cx), int(cy - s.height / 2)
    elif anchor == "tl":
        x, y = int(cx), int(cy)
    else:
        x, y = int(cx - s.width), int(cy - s.height / 2)
    dst.alpha_composite(s, (x, y)) if (x >= 0 and y >= 0 and x + s.width <= dst.width and y + s.height <= dst.height) else _safe_comp(dst, s, x, y)


def _safe_comp(dst, s, x, y):
    tmp = Image.new("RGBA", dst.size, (0, 0, 0, 0))
    tmp.paste(s, (x, y))
    dst.alpha_composite(tmp)


def rrect(size, radius, fill, outline=None, width=0, shadow=True):
    w, h = size
    pad = 40 if shadow else 0
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 10, pad + w, pad + h + 10), radius, fill=(0, 0, 0, 170))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), radius, fill=fill, outline=outline, width=width)
    return im


# ---------------------------------------------------------------- mapa
MJ = json.load(open(os.path.join(MAPD, "map.json")))
MAP0 = cv2.imread(os.path.join(MAPD, "map.png"))[:, :, ::-1].copy()
MAP1 = cv2.pyrDown(MAP0)
MASKS0 = {k: cv2.imread(os.path.join(MAPD, f"mask_{k}.png"), 0) for k in ["ARG", "MEX", "EGY", "CHE"]}
MASKS1 = {k: cv2.pyrDown(v) for k, v in MASKS0.items()}


def geo2canvas(lon, lat):
    return ((lon - MJ["LON0"]) * MJ["PPD"], (MJ["LAT0"] - lat) * MJ["PPD"])


class Cam:
    def __init__(self, keys):
        k = np.array(keys, float)
        self.t0, self.t1 = k[0, 0], k[-1, 0]
        self.f = [PchipInterpolator(k[:, 0], k[:, i]) for i in (1, 2)]
        self.z = PchipInterpolator(k[:, 0], np.log(k[:, 3]))

    def __call__(self, t):
        t = clamp(t, self.t0, self.t1)
        return float(self.f[0](t)), float(self.f[1](t)), float(np.exp(self.z(t)))


def cam_matrix(cam, level):
    lon, lat, ppd = cam
    base = MJ["PPD"] / (2 ** level)
    s = ppd / base
    cx, cy = geo2canvas(lon, lat)
    cx /= 2 ** level
    cy /= 2 ** level
    return np.array([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]], np.float32)


def geo2screen(cam, lon, lat):
    l, la, ppd = cam
    return (W / 2 + (lon - l) * ppd, H / 2 - (lat - la) * ppd)


def render_map(cam):
    level = 1 if cam[2] < 15 else 0
    src = MAP1 if level else MAP0
    M = cam_matrix(cam, level)
    out = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(6, 16, 32))
    return out.astype(np.float32) / 255.0, M, level


def highlight(img, cam, M, level, code, amt, color=RED, glow=1.0):
    if amt <= 0.003:
        return img
    src = (MASKS1 if level else MASKS0)[code]
    m = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    if m.max() < 0.01:
        return img
    col = np.array(color, np.float32) / 255.0
    small = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (0, 0), 9)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    er = cv2.erode(m, np.ones((5, 5), np.uint8))
    edge = np.clip(m - er, 0, 1)
    img = img * (1 - (0.62 * amt * m)[..., None]) + col * (0.62 * amt * m)[..., None]
    img = img + col * (g * 0.9 * amt * glow)[..., None]
    img = img + (np.array([1.0, 0.75, 0.75], np.float32) * (edge * 0.9 * amt)[..., None])
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------- fotos
def load_photo(name):
    im = Image.open(os.path.join(IMGS, name)).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    a = a * 0.6 + lum[..., None] * 0.4
    navy = np.array(NAVY, np.float32) / 255.0
    a = a ** 1.1 * 0.78 + navy * 0.30
    a[..., 2] = np.clip(a[..., 2] * 1.06, 0, 1)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


PH = {n: load_photo(n + ".jpg") for n in ["messi", "argentina", "mexico", "aficion", "infantino"]}


def kb(name, w, h, p, z0=1.04, z1=1.16, dx=0.0, dy=0.0, focus=(0.5, 0.5)):
    """Ken Burns: recorte tipo cover con zoom z0->z1 y paneo; p en [0,1]."""
    im = PH[name]
    iw, ih = im.size
    ar = w / h
    if iw / ih > ar:
        bh, bw = ih, ih * ar
    else:
        bw, bh = iw, iw / ar
    z = z0 + (z1 - z0) * p
    cw, ch = bw / z, bh / z
    cx = clamp(focus[0] * iw + dx * p * iw, cw / 2, iw - cw / 2)
    cy = clamp(focus[1] * ih + dy * p * ih, ch / 2, ih - ch / 2)
    return im.resize((w, h), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))


def photo_card(name, w, h, p, border=4, **kw):
    ph = kb(name, w, h, p, **kw).convert("RGBA")
    pad = 36
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((pad, pad + 12, pad + w, pad + h + 12), fill=(0, 0, 0, 190))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    im.paste(ph, (pad, pad))
    # viñeta interior
    ImageDraw.Draw(im).rectangle((pad, pad, pad + w - 1, pad + h - 1), outline=RED + (255,), width=border)
    return im


# ---------------------------------------------------------------- post
rng = np.random.default_rng(7)
GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) for g in GRAIN]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
VIGN = np.clip(1.0 - 0.62 * np.clip(r - 0.35, 0, None) ** 1.6, 0.25, 1).astype(np.float32)
del yy, xx, r


def to_pil(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def to_np(im):
    return np.asarray(im.convert("RGB")).astype(np.float32) / 255.0


def darken(a, k):
    return a * k


# ---------------------------------------------------------------- iconos
def icon_bubble(sz=90, col=WHITE):
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 6, sz - 4, sz * 0.72), 18, fill=col + (255,))
    d.polygon([(sz * 0.22, sz * 0.66), (sz * 0.18, sz * 0.94), (sz * 0.45, sz * 0.70)], fill=col + (255,))
    for i in range(3):
        cx = sz * (0.32 + i * 0.18)
        d.ellipse((cx - 6, sz * 0.39 - 6, cx + 6, sz * 0.39 + 6), fill=RED + (255,))
    return im


def icon_angry(sz=90):
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 6, sz - 4, sz * 0.72), 18, fill=RED + (255,))
    d.polygon([(sz * 0.70, sz * 0.66), (sz * 0.80, sz * 0.94), (sz * 0.52, sz * 0.70)], fill=RED + (255,))
    f = font("black", int(sz * 0.42))
    d.text((sz / 2, sz * 0.38), "!#?", font=f, fill=WHITE, anchor="mm")
    return im


def icon_heart(sz=90, broken=True):
    S = sz * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(200):
        a = i / 200 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((S / 2 + x * S / 36, S / 2 - y * S / 36 - S * 0.03))
    d.polygon(pts, fill=RED + (255,))
    if broken:
        zz = [(S * 0.50, S * 0.16), (S * 0.43, S * 0.36), (S * 0.56, S * 0.50), (S * 0.45, S * 0.66), (S * 0.52, S * 0.86)]
        d.line(zz, fill=(0, 0, 0, 0), width=int(S * 0.06), joint="curve")
    im = im.resize((sz, sz), Image.LANCZOS)
    return im


ICONS = [icon_bubble(84), icon_angry(84), icon_heart(84), icon_heart(70), icon_bubble(64, GRAYBLUE)]


# ---------------------------------------------------------------- subtítulos
def build_groups():
    groups, cur = [], []
    for i, w in enumerate(WORDS):
        cur.append(w)
        txt = w["w"]
        nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
        brk = txt[-1] in ".,?…" or len(cur) >= 3 or (nxt and nxt["s"] - w["e"] > 0.35)
        if brk or nxt is None:
            groups.append(cur)
            cur = []
    out = []
    for gi, g in enumerate(groups):
        t0 = g[0]["s"] - 0.05
        t1 = groups[gi + 1][0]["s"] - 0.05 if gi + 1 < len(groups) else g[-1]["e"] + 0.6
        t1 = min(t1, g[-1]["e"] + 0.9)
        out.append((t0, t1, g))
    return out


GROUPS = build_groups()


def clean(w):
    return w.strip(".,").upper()


def draw_subs(frame, t):
    for t0, t1, g in GROUPS:
        if t0 <= t < t1:
            break
    else:
        return
    fs = 76
    words = [clean(w["w"]) for w in g]
    sprites = [text_sprite(x, "anton", fs, WHITE, shadow=True, stroke=3, stroke_col=(5, 12, 25)) for x in words]
    space = 6
    tot = sum(s.width for s in sprites) + space * (len(sprites) - 1)
    scale = min(1.0, 960 / tot)
    x = W / 2 - tot * scale / 2
    y = 330
    fade = clamp((t1 - t) / 0.12)
    for w, s in zip(g, sprites):
        sw = s.width * scale
        if t >= w["s"] - 0.03:
            pp = prog(t, w["s"] - 0.03, 0.12)
            active = w["s"] - 0.03 <= t < w["e"] + 0.08
            if active:
                ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                hpad = 10
                ImageDraw.Draw(ov).rounded_rectangle(
                    (x - hpad, y - 52 * scale, x + sw + hpad, y + 50 * scale), 8, fill=RED + (int(235 * pp * fade),))
                frame.alpha_composite(ov)
            paste(frame, s, x + sw / 2, y, scale * (0.85 + 0.15 * eback(pp)), alpha=pp * fade)
        x += sw + space * scale


# ---------------------------------------------------------------- cámara global del mapa
CAMS = [
    (S1, S3_CARDS - 0.6, Cam([
        (0.0, -70, -14, 10.6), (S2, -70, -18, 12.0), (S2 + 1.3, -76, -6, 11.0), (S3 - 0.1, -78, 4, 11.3),
        (S3 + 1.0, -79, 12, 12.0), (S3_CARDS, -78.5, 12.5, 12.4)])),
    (S3_CARDS - 0.6, S4, Cam([(S3_CARDS - 0.6, -78.5, 12.3, 12.4), (S3_CARDS + 0.8, -74, -2, 12.6), (S4, -70, -12, 13.6)])),
    (S4, S6, Cam([(S4, -64, -36, 20), (S6, -64, -36, 25)])),
    (S6, S7, Cam([(S6, -60, -20, 12), (S7, -60, -20, 13)])),
    (S7, S8, Cam([(S7, -58, -2, 10.5), (S7 + 0.25, -50, 2, 10.6), (S7 + 1.25, 20, 36, 12.8),
                  (T("suiza"), 19, 38, 14.0), (S8, 15, 41, 15.5)])),
    (S8, S9, Cam([(S8, 8.5, 47.4, 22), (S9, 8.5, 47.2, 28)])),
    (S9, TOTAL, Cam([(S9, -70, -8, 11.0), (END_MAIN, -66, -22, 13.5), (TOTAL, -66, -22, 13.8)])),
]


def cam_at(t):
    for a, b, c in CAMS:
        if a <= t < b:
            return c(t)
    return CAMS[-1][2](t)


def map_bg(t, highlights=(), dim=1.0):
    cam = cam_at(t)
    img, M, lvl = render_map(cam)
    for code, amt, col in highlights:
        img = highlight(img, cam, M, lvl, code, amt, col)
    return img * dim, cam


def pulse(t, f=1.1):
    return 0.5 + 0.5 * math.sin(t * f * 2 * math.pi)


def tag(frame, txt, x, y, a=1.0, bg=RED, fs=34):
    s = text_sprite(txt, "black", fs, WHITE, shadow=False, track=2)
    box = rrect((s.width + 36, s.height + 22), 6, bg + (240,), shadow=False)
    paste(frame, box, x, y, alpha=a, anchor="l")
    paste(frame, s, x + 18, y, alpha=a, anchor="l")


def source(frame, txt, x, y, a=1.0, fs=24, anchor="l"):
    s = text_sprite(txt, "semi", fs, (200, 212, 230), shadow=True)
    paste(frame, s, x, y, alpha=a, anchor=anchor)


def marker(frame, x, y, t, col=RED, r=12):
    ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for k in range(2):
        ph = (t * 0.9 + k * 0.5) % 1.0
        rr = r + ph * 46
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=col + (int(220 * (1 - ph)),), width=4)
    d.ellipse((x - r, y - r, x + r, y + r), fill=col + (255,), outline=WHITE + (255,), width=3)
    frame.alpha_composite(ov)


# ======================================================================== ESCENAS
def sc1(t, vt):
    """Gancho: mapa, Argentina en rojo con pulso, '¿LA MÁS ODIADA?', messi.jpg."""
    hl = 0.55 + 0.45 * pulse(vt) if vt > 0.3 else 0
    hl *= eo(prog(vt, 0.2, 0.5))
    img, cam = map_bg(vt, [("ARG", hl, RED)])
    fr = to_pil(img)
    ax, ay = geo2screen(cam, -64, -35)
    marker(fr, ax, ay, vt)
    # pregunta grande (entra en el golpe)
    tm = T("más")
    p = prog(t, tm, 0.35)
    if p > 0:
        s1 = text_sprite("¿LA MÁS", "anton", 150, WHITE, stroke=4, stroke_col=NAVY)
        s2 = text_sprite("ODIADA?", "anton", 210, RED, stroke=5, stroke_col=(40, 0, 0))
        sc = 1.6 - 0.6 * eback(p) + 0.03 * (t - tm)
        paste(fr, s1, W / 2, 560, sc, alpha=clamp(p * 2))
        paste(fr, s2, W / 2, 745, sc * 1.0, alpha=clamp(p * 2))
    # messi
    pm = prog(t, 2.2, 0.6)
    if pm > 0:
        card = photo_card("messi", 400, 520, prog(t, 2.2, 3.5), focus=(0.5, 0.4))
        x = -300 + (330 - (-300)) * eo(pm)
        paste(fr, card, x, 1240, rot=3 * (1 - eo(pm)) + 1.5)
        tag(fr, "MUNDIAL 2026", 560, 1080, a=prog(t, T("mundial"), 0.3))
        sb = text_sprite("ARGENTINA", "anton", 92, WHITE)
        paste(fr, sb, 570, 1175, anchor="l", alpha=prog(t, 3.9, 0.3))
        sb2 = text_sprite("BAJO LA LUPA", "anton", 64, GRAYBLUE)
        paste(fr, sb2, 572, 1262, anchor="l", alpha=prog(t, 4.2, 0.3))
    return fr


SOURCES = [(-99, 22), (-47, -12), (-74, 4), (-71, -32), (-56, -33), (-98, 38), (-76, -10), (-80, -1), (-66, 8), (-88, 15)]
random.seed(3)
PARTS = []
for i in range(70):
    s = SOURCES[i % len(SOURCES)]
    PARTS.append(dict(src=(s[0] + random.uniform(-3, 3), s[1] + random.uniform(-3, 3)), t0=S2 + 0.05 + random.uniform(0, 2.6),
                      dur=random.uniform(0.9, 1.4), icon=random.randrange(len(ICONS)), bend=random.uniform(-260, 260),
                      rot=random.uniform(-25, 25), sc=random.uniform(0.7, 1.15)))


def sc2(t, vt):
    """Las redes: lluvia de comentarios y corazones rotos hacia Argentina."""
    img, cam = map_bg(t, [("ARG", 0.7 + 0.3 * pulse(t, 1.6), RED)])
    fr = to_pil(img)
    tx, ty = geo2screen(cam, -64, -34)
    marker(fr, tx, ty, t)
    for k, s in enumerate(SOURCES):
        sx, sy = geo2screen(cam, *s)
        a = prog(t, S2 + 0.05 * k, 0.3)
        if a > 0:
            ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=GRAYBLUE + (int(255 * a),))
            fr.alpha_composite(ov)
    for p in PARTS:
        u = (t - p["t0"]) / p["dur"]
        if 0 <= u <= 1:
            sx, sy = geo2screen(cam, *p["src"])
            mx, my = (sx + tx) / 2 + p["bend"], (sy + ty) / 2 - 120
            e = eio(u)
            x = (1 - e) ** 2 * sx + 2 * (1 - e) * e * mx + e * e * tx
            y = (1 - e) ** 2 * sy + 2 * (1 - e) * e * my + e * e * ty
            sc = p["sc"] * (0.4 + 0.8 * math.sin(math.pi * min(1, u * 1.2)))
            paste(fr, ICONS[p["icon"]], x, y, sc, alpha=min(1, (1 - u) * 4, u * 6), rot=p["rot"] * (1 - u))
    # rótulo
    pa = prog(t, S2 + 0.1, 0.35)
    s = text_sprite("LAS REDES", "anton", 120, WHITE, stroke=3, stroke_col=NAVY)
    paste(fr, s, W / 2, 560, 0.9 + 0.1 * eback(pa) + 0.02 * (t - S2), alpha=pa)
    s2 = text_sprite("DIJERON QUE SÍ", "anton", 96, RED, stroke=3, stroke_col=(40, 0, 0))
    paste(fr, s2, W / 2, 690, 0.9 + 0.1 * eback(prog(t, T("dijeron"), 0.3)), alpha=prog(t, T("dijeron"), 0.3))
    # contador de menciones
    pc = prog(t, S2 + 0.3, 2.8)
    n = int(1500 + 98000 * eo(pc))
    cnt = text_sprite(f"{n:,}".replace(",", "."), "anton", 84, WHITE)
    paste(fr, cnt, 90, 1330, anchor="l", alpha=prog(t, S2 + 0.3, 0.3))
    paste(fr, text_sprite("COMENTARIOS NEGATIVOS*", "xbold", 30, GRAYBLUE), 94, 1400, anchor="l", alpha=prog(t, S2 + 0.3, 0.3))
    source(fr, "*Cifra ilustrativa", 94, 1445, a=prog(t, S2 + 0.3, 0.3))
    return fr


def bezier_pts(p0, p1, ctrl, n=120):
    u = np.linspace(0, 1, n)[:, None]
    p0, p1, c = map(np.array, (p0, p1, ctrl))
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * c + u ** 2 * p1


def draw_route(fr, cam, t, t0, dur):
    a = geo2screen(cam, -99.1, 19.4)
    b = geo2screen(cam, -58.4, -34.6)
    ctrl = ((a[0] + b[0]) / 2 - 330, (a[1] + b[1]) / 2 - 40)
    pts = bezier_pts(a, b, ctrl)
    p = eo(prog(t, t0, dur))
    nshow = max(2, int(len(pts) * p))
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    seg = pts[:nshow]
    # glow
    d.line([tuple(q) for q in seg], fill=RED + (90,), width=18, joint="curve")
    ov = ov.filter(ImageFilter.GaussianBlur(8))
    d = ImageDraw.Draw(ov)
    off = int(t * 40) % 24
    for i in range(0, nshow - 1):
        if ((i * 6 + off) // 12) % 2 == 0:
            d.line([tuple(seg[i]), tuple(seg[i + 1])], fill=RED + (255,), width=7)
    hx, hy = seg[-1]
    d.ellipse((hx - 12, hy - 12, hx + 12, hy + 12), fill=WHITE + (255,))
    fr.alpha_composite(ov)
    marker(fr, a[0], a[1], t, GRAYBLUE, 11)
    if p > 0.98:
        marker(fr, b[0], b[1], t, RED, 12)
    return a, b


def year_card(year, score, w=400, h=150):
    im = rrect((w, h), 10, NAVY + (235,), outline=GRAYBLUE + (120,), width=2)
    d = ImageDraw.Draw(im)
    pad = 40
    d.rectangle((pad, pad, pad + 10, pad + h), fill=RED + (255,))
    d.text((pad + 34, pad + 12), year, font=font("anton", 70), fill=WHITE)
    d.text((pad + 210, pad + 30), score, font=font("anton", 46), fill=GRAYBLUE)
    d.text((pad + 34, pad + 104), "ARGENTINA GANA", font=font("black", 28), fill=RED)
    return im


CARDS = [year_card("1930", "6-3"), year_card("2006", "2-1"), year_card("2010", "3-1"), year_card("2022", "2-0")]


def sc3(t, vt):
    """Historial vs México."""
    img, cam = map_bg(t, [("ARG", 0.65 + 0.25 * pulse(t), RED), ("MEX", 0.55 * eo(prog(t, S3 + 0.2, 0.5)), GRAYBLUE)])
    if t > S3_CARDS - 0.3:
        img = img * (1 - 0.35 * eo(prog(t, S3_CARDS - 0.3, 0.5)))
    fr = to_pil(img)
    a, b = draw_route(fr, cam, t, S3 + 0.1, 1.8)
    la = prog(t, S3 + 0.5, 0.3)
    paste(fr, text_sprite("MÉXICO", "black", 34, WHITE), a[0] - 24, a[1] + 30, anchor="r", alpha=la)
    paste(fr, text_sprite("ARGENTINA", "black", 34, WHITE), b[0] - 26, b[1] + 38, anchor="r", alpha=prog(t, S3 + 1.8, 0.3))
    # pantalla dividida (fase A)
    pin = eo(prog(t, S3 + 0.05, 0.5))
    pout = eo(prog(t, S3_CARDS - 0.35, 0.4))
    if pin > 0 and pout < 1:
        pp = prog(t, S3, 4.0)
        L = photo_card("mexico", 470, 330, pp, focus=(0.5, 0.45))
        R = photo_card("argentina", 470, 330, pp, focus=(0.5, 0.45), dx=-0.05)
        yy = 650 - 60 * pout
        paste(fr, L, -260 + (290 - -260) * pin, yy, alpha=1 - pout)
        paste(fr, R, W + 260 - (W + 260 - 790) * pin, yy, alpha=1 - pout)
        vs = rrect((110, 110), 55, RED + (255,), outline=WHITE + (255,), width=4)
        paste(fr, vs, W / 2, yy, eback(prog(t, S3 + 0.45, 0.35)) * (1 - pout))
        paste(fr, text_sprite("VS", "anton", 54, WHITE, shadow=False), W / 2, yy, eback(prog(t, S3 + 0.45, 0.35)) * (1 - pout))
        paste(fr, text_sprite("4 COPAS DEL MUNDO", "anton", 72, WHITE, stroke=2, stroke_col=NAVY), 620, 890,
              alpha=prog(t, T("cuatro"), 0.3) * (1 - pout), scale=0.9 + 0.1 * eback(prog(t, T("cuatro"), 0.3)))
    # fase B: contador + tarjetas
    if t >= S3_CARDS - 0.3:
        k = sum(1 for y in YEARS if t >= y)
        pk = prog(t, YEARS[k - 1], 0.25) if k else 0
        num = text_sprite(str(k), "anton", 300, RED if k else WHITE, stroke=5, stroke_col=(40, 0, 0))
        paste(fr, num, 250, 640, 1.0 + 0.25 * (1 - eo(pk)), alpha=prog(t, S3_CARDS - 0.3, 0.3))
        paste(fr, text_sprite("VICTORIAS", "anton", 76, WHITE), 430, 590, anchor="l", alpha=prog(t, S3_CARDS - 0.3, 0.3))
        paste(fr, text_sprite("ANTE MÉXICO", "anton", 60, GRAYBLUE), 432, 670, anchor="l", alpha=prog(t, S3_CARDS - 0.3, 0.3))
        paste(fr, text_sprite("EN MUNDIALES", "anton", 60, GRAYBLUE), 432, 735, anchor="l", alpha=prog(t, S3_CARDS - 0.3, 0.3))
        pos = [(275, 900), (705, 900), (275, 1080), (705, 1080)]
        for i, (y, c) in enumerate(zip(YEARS, CARDS)):
            pc = prog(t, y, 0.35)
            if pc > 0:
                x, yy = pos[i]
                paste(fr, c, x, yy + 40 * (1 - eo(pc)), 0.8 + 0.2 * eback(pc) + 0.012 * (t - y), alpha=clamp(pc * 2.5))
        source(fr, "Fuente: registros oficiales de la Copa del Mundo (FIFA)", 70, 1215, a=prog(t, S3_CARDS, 0.4))
    return fr


def sc4(t, vt):
    """'Ninguna otra selección': 4 gigante."""
    img, cam = map_bg(t, [("ARG", 0.9, RED)])
    img = img * 0.45
    fr = to_pil(img)
    p = prog(t, S4, 0.3)
    big = text_sprite("4", "anton", 820, RED, stroke=8, stroke_col=(60, 0, 0))
    paste(fr, big, W / 2, 1010, 1.5 - 0.5 * eback(p) + 0.04 * (t - S4), alpha=clamp(p * 3))
    paste(fr, text_sprite("NINGUNA OTRA", "anton", 96, WHITE, stroke=3, stroke_col=NAVY), W / 2, 480, alpha=prog(t, S4 + 0.1, 0.3))
    paste(fr, text_sprite("SELECCIÓN", "anton", 96, WHITE, stroke=3, stroke_col=NAVY), W / 2, 585, alpha=prog(t, S4 + 0.3, 0.3))
    paste(fr, text_sprite("VICTORIAS DE ARGENTINA", "black", 44, WHITE), W / 2, 1445, alpha=prog(t, S4 + 0.8, 0.3))
    paste(fr, text_sprite("SOBRE EL TRICOLOR EN MUNDIALES", "black", 40, GRAYBLUE), W / 2, 1502, alpha=prog(t, T("tricolor"), 0.3))
    source(fr, "Fuente: registros oficiales de la Copa del Mundo (FIFA)", W / 2, 1560, a=prog(t, S4 + 0.8, 0.3), anchor="c")
    return fr


# cancha
PX0, PY0, PX1, PY1 = 110, 640, 900, 1500


def pitch_img():
    w, h = PX1 - PX0, PY1 - PY0
    im = rrect((w, h), 14, (16, 42, 40, 235), outline=GRAYBLUE + (200,), width=3)
    d = ImageDraw.Draw(im)
    o = 40
    # franjas de césped
    for i in range(8):
        if i % 2 == 0:
            d.rectangle((o + 3, o + i * h / 8, o + w - 3, o + (i + 1) * h / 8), fill=(19, 50, 47, 235))
    lc = (220, 230, 240, 200)
    d.rounded_rectangle((o, o, o + w, o + h), 14, outline=lc, width=3)
    # área grande y chica (portería arriba)
    aw, ah = w * 0.6, h * 0.2
    d.rectangle((o + w / 2 - aw / 2, o, o + w / 2 + aw / 2, o + ah), outline=lc, width=3)
    d.rectangle((o + w / 2 - aw / 4.5, o, o + w / 2 + aw / 4.5, o + ah * 0.4), outline=lc, width=3)
    d.arc((o + w / 2 - 110, o + ah - 70, o + w / 2 + 110, o + ah + 70), 20, 160, fill=lc, width=3)
    d.ellipse((o + w / 2 - 5, o + ah * 0.7 - 5, o + w / 2 + 5, o + ah * 0.7 + 5), fill=lc)
    # medio campo
    d.line((o, o + h - 2, o + w, o + h - 2), fill=lc, width=3)
    d.arc((o + w / 2 - 120, o + h - 120, o + w / 2 + 120, o + h + 120), 180, 360, fill=lc, width=3)
    # portería
    d.rectangle((o + w / 2 - 60, o - 22, o + w / 2 + 60, o), outline=WHITE + (255,), width=4)
    return im


PITCH = pitch_img()


def pt(u, v):
    return PX0 + u * (PX1 - PX0), PY0 + v * (PY1 - PY0)


def sc5(t, vt):
    """Tévez 2010: cancha 2D, línea de fuera de juego."""
    img, cam = map_bg(t, [("ARG", 0.6, RED)])
    fr = to_pil(img * 0.55)
    pin = eo(prog(t, S5, 0.45))
    paste(fr, text_sprite("SUDÁFRICA 2010 · OCTAVOS", "black", 38, WHITE), W / 2, 470, alpha=pin)
    paste(fr, text_sprite("ARGENTINA 3-1 MÉXICO", "anton", 58, GRAYBLUE), W / 2, 525, alpha=prog(t, S5 + 0.2, 0.3))
    paste(fr, PITCH, (PX0 + PX1) / 2, (PY0 + PY1) / 2 + 80 * (1 - pin), 0.92 + 0.08 * pin + 0.008 * (t - S5), alpha=pin)
    if pin < 0.5:
        return fr
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    t_gol = T("gol")
    # posiciones
    defy = 0.26  # último defensor
    tev = (0.56, 0.17)
    defs = [(0.30, 0.27), (0.45, defy), (0.66, 0.28), (0.78, 0.31)]
    gk = (0.5, 0.06)
    passer = (0.38, 0.45)
    # línea fuera de juego
    pl = prog(t, T("aunque"), 0.6)
    if pl > 0:
        x0, y0 = pt(0, defy)
        x1, _ = pt(1, defy)
        xe = x0 + (x1 - x0) * eo(pl)
        d.line((x0, y0, xe, y0), fill=RED + (255,), width=6)
        d.rectangle((x0, pt(0, tev[1])[1], xe, y0), fill=RED + (int(70 * eo(pl)),))
    for p in defs + [gk]:
        x, y = pt(*p)
        d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=(230, 235, 240, 255), outline=NAVY + (255,), width=4)
    for p in [passer]:
        x, y = pt(*p)
        d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=(120, 180, 230, 255), outline=WHITE + (255,), width=4)
    tx, ty = pt(*tev)
    d.ellipse((tx - 21, ty - 21, tx + 21, ty + 21), fill=(120, 180, 230, 255), outline=RED + (255,), width=5)
    # balón: pase -> Tévez -> gol
    t_pass0, t_pass1, t_shot1 = S5 + 0.5, t_gol, T("tévez") + 0.15
    if t < t_pass0:
        bx, by = pt(passer[0] + 0.03, passer[1] - 0.02)
    elif t < t_pass1:
        u = eio(prog(t, t_pass0, t_pass1 - t_pass0))
        a, b = pt(passer[0] + 0.03, passer[1] - 0.02), (tx, ty + 24)
        bx, by = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - 60 * math.sin(math.pi * u)
    else:
        u = eo(prog(t, t_pass1, t_shot1 - t_pass1))
        a, b = (tx, ty + 24), pt(0.47, -0.005)
        bx, by = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
    d.ellipse((bx - 11, by - 11, bx + 11, by + 11), fill=WHITE + (255,), outline=(0, 0, 0, 255), width=2)
    fr.alpha_composite(ov)
    paste(fr, text_sprite("TÉVEZ", "black", 32, WHITE), tx + 30, ty - 8, anchor="l", alpha=prog(t, S5 + 0.4, 0.3))
    if pl > 0.3:
        tag(fr, "FUERA DE JUEGO", pt(0, defy)[0] + 16, pt(0, defy)[1] + 50, a=prog(t, T("fuera"), 0.25))
    # sello GOL VÁLIDO
    ps = prog(t, T("valió"), 0.25)
    if ps > 0:
        st = Image.new("RGBA", (560, 170), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((6, 6, 554, 164), 16, outline=WHITE + (255,), width=10)
        sd.text((280, 88), "GOL VÁLIDO", font=font("anton", 104), fill=WHITE, anchor="mm")
        paste(fr, st, W / 2 - 40, 1130, 2.0 - 1.0 * eo(ps), alpha=clamp(ps * 2) * 0.95, rot=-9)
    source(fr, "Fuente: transmisión oficial del partido, 27/06/2010", PX0, PY1 + 40, a=pin)
    return fr


HASH = [("#VARgentina", 0), ("#ArgenFIFA", 1)]


def post_card(tag_txt, n, w=760, h=250):
    im = rrect((w, h), 22, (255, 255, 255, 245))
    d = ImageDraw.Draw(im)
    o = 40
    d.ellipse((o + 28, o + 28, o + 108, o + 108), fill=RED)
    d.text((o + 68, o + 68), "#", font=font("black", 46), fill=WHITE, anchor="mm")
    d.text((o + 130, o + 30), "Tendencia · Latinoamérica", font=font("semi", 26), fill=(100, 112, 130))
    d.text((o + 130, o + 62), tag_txt, font=font("black", 58), fill=NAVY)
    d.text((o + 30, o + 160), f"{n:,}".replace(",", "."), font=font("anton", 64), fill=RED)
    d.text((o + 330, o + 186), "publicaciones*", font=font("bold", 30), fill=(70, 82, 100))
    # barra de tendencia
    return im


def sc6(t, vt):
    """Tendencias, fondo aficion.jpg."""
    p = prog(t, S6, S7 - S6)
    bg = kb("aficion", W, H, p, z0=1.05, z1=1.22, focus=(0.5, 0.45), dy=-0.04)
    a = to_np(bg) * 0.62
    fr = to_pil(a)
    ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle((26, 26, W - 27, H - 27), outline=RED + (255,), width=4)
    ImageDraw.Draw(ov).rectangle((0, 0, W, H), fill=NAVY + (60,))
    fr.alpha_composite(ov)
    pa = prog(t, S6 + 0.1, 0.35)
    paste(fr, text_sprite("PERO ESO", "anton", 120, WHITE, stroke=3, stroke_col=NAVY), W / 2, 560, alpha=pa * (1 - prog(t, T("mundial", 2) - 0.2, 0.3)))
    paste(fr, text_sprite("NO ES TODO", "anton", 120, RED, stroke=3, stroke_col=(40, 0, 0)), W / 2, 690, alpha=prog(t, T("todo"), 0.3) * (1 - prog(t, T("mundial", 2) - 0.2, 0.3)))
    tm = T("mundial", 2) - 0.1
    pt_ = prog(t, tm, 0.35)
    if pt_ > 0:
        tag(fr, "TENDENCIAS · MUNDIAL 2026", 90, 520, a=pt_)
        # gráfico de tendencia subiendo
        gx0, gy0, gw, gh = 90, 600, 800, 230
        pg = eo(prog(t, tm + 0.1, 2.8))
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle((gx0, gy0, gx0 + gw, gy0 + gh), fill=NAVY + (170,))
        for i in range(1, 4):
            d.line((gx0, gy0 + gh * i / 4, gx0 + gw, gy0 + gh * i / 4), fill=GRAYBLUE + (60,), width=1)
        n = 60
        pts = []
        for i in range(int(n * pg) + 1):
            u = i / n
            v = 0.08 + 0.85 * (u ** 2.2) + 0.05 * math.sin(u * 23) * u
            pts.append((gx0 + u * gw, gy0 + gh - v * gh))
        if len(pts) > 1:
            d.line(pts, fill=RED + (255,), width=6, joint="curve")
            hx, hy = pts[-1]
            d.ellipse((hx - 10, hy - 10, hx + 10, hy + 10), fill=WHITE + (255,))
        fr.alpha_composite(ov)
        paste(fr, text_sprite("MENCIONES", "xbold", 26, GRAYBLUE), gx0 + 14, gy0 + 22, anchor="l", alpha=pt_)
    for i, (htxt, _) in enumerate(HASH):
        th = T("vargentina") if i == 0 else T("argenfifa")
        ph = prog(t, th, 0.4)
        if ph > 0:
            n = int(20000 + (148000 if i == 0 else 96000) * eo(prog(t, th, 2.6)) + (t - th) * 900)
            card = post_card(htxt, n)
            y = 1000 + i * 300
            paste(fr, card, 470, y, 0.6 + 0.4 * eback(ph) + 0.015 * (t - th), alpha=clamp(ph * 2.5))
    if t > T("vargentina"):
        source(fr, "*Cifras ilustrativas · Fuente: tendencias en redes sociales, Mundial 2026", 90, 1610, a=prog(t, T("vargentina"), 0.4), fs=22)
    return fr


def quote_card(lines, src, w=760, big=False):
    h = 250 if big else 220
    im = rrect((w, h), 12, NAVY + (238,), outline=RED + (255,), width=3)
    d = ImageDraw.Draw(im)
    o = 40
    d.text((o + 26, o - 6), "“", font=font("anton", 120), fill=RED)
    y = o + 30
    for ln, f in lines:
        d.text((o + 90, y), ln, font=f, fill=WHITE)
        y += f.size + 12
    d.text((o + 90, o + h - 50), src, font=font("semi", 24), fill=GRAYBLUE)
    return im


Q1 = quote_card([("Egipto denunció", font("black", 52)), ("el arbitraje", font("black", 52))], "Fuente: Federación Egipcia de Fútbol")
Q2 = quote_card([("INACEPTABLE", font("anton", 96))], "Fuente: técnico de Suiza, Murat Yakin", big=True)


def sc7(t, vt):
    """Egipto y Suiza."""
    tz = T("suiza")
    img, cam = map_bg(t, [("EGY", eo(prog(t, S7 + 0.9, 0.4)) * (0.75 + 0.25 * pulse(t)), RED),
                          ("CHE", eo(prog(t, tz, 0.4)) * (0.8 + 0.2 * pulse(t)), RED)])
    fr = to_pil(img)
    ex, ey = geo2screen(cam, 30.5, 26.8)
    sx, sy = geo2screen(cam, 8.2, 46.8)
    pe = prog(t, S7 + 1.0, 0.4)
    if pe > 0:
        marker(fr, ex, ey, t)
        paste(fr, text_sprite("EGIPTO", "black", 36, WHITE), ex - 30, ey - 40, anchor="r", alpha=pe)
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).line((ex, ey, 470, 1180), fill=WHITE + (int(200 * pe),), width=3)
        fr.alpha_composite(ov)
        paste(fr, Q1, 470, 1300 + 40 * (1 - eo(pe)), 0.85 + 0.15 * eback(pe) + 0.01 * (t - S7), alpha=clamp(pe * 2))
    ps = prog(t, tz, 0.4)
    if ps > 0:
        marker(fr, sx, sy, t)
        paste(fr, text_sprite("SUIZA", "black", 36, WHITE), sx - 30, sy + 40, anchor="r", alpha=ps)
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).line((sx, sy, 470, 760), fill=WHITE + (int(200 * ps),), width=3)
        fr.alpha_composite(ov)
        paste(fr, Q2, 470, 640 - 40 * (1 - eo(ps)), 0.85 + 0.15 * eback(ps) + 0.01 * (t - tz), alpha=clamp(ps * 2))
        paste(fr, text_sprite("sobre una expulsión", "semi", 30, GRAYBLUE), 470, 835, alpha=prog(t, T("expulsión"), 0.3))
    return fr


VW, VH = 860, 560
VX, VY = 480, 880


def sc8(t, vt):
    """Infantino: video falso, sello SACADO DE CONTEXTO, FIFA niega."""
    img, cam = map_bg(vt, [("CHE", 0.5, RED)])
    fr = to_pil(img * 0.5)
    pin = eo(prog(vt, S8, 0.45))
    tsac = T("sacados")
    paste(fr, text_sprite("Y HAY ALGO MÁS", "anton", 84, WHITE, stroke=3, stroke_col=NAVY), W / 2, 500, alpha=pin * (1 - prog(vt, T("circularon") - 0.25, 0.2)))
    pv = prog(vt, S8 + 0.3, 0.5)
    if pv > 0:
        frame_im = Image.new("RGBA", (VW + 80, VH + 160), (0, 0, 0, 0))
        sh = Image.new("RGBA", frame_im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((40, 50, 40 + VW, 40 + VH + 90), 14, fill=(0, 0, 0, 190))
        frame_im = Image.alpha_composite(frame_im, sh.filter(ImageFilter.GaussianBlur(16)))
        d = ImageDraw.Draw(frame_im)
        d.rounded_rectangle((40, 40, 40 + VW, 40 + VH + 80), 14, fill=(14, 20, 32, 255))
        ph = kb("infantino", VW - 20, VH - 20, prog(vt, S8, 12), z0=1.02, z1=1.2, focus=(0.5, 0.4))
        if vt >= tsac:
            # congelado + desaturado tras el sello
            a = to_np(ph)
            g = a @ np.array([0.299, 0.587, 0.114], np.float32)
            a = a * 0.4 + g[..., None] * 0.6
            ph = Image.fromarray((a * 255).astype(np.uint8))
        frame_im.paste(ph.convert("RGBA"), (50, 50))
        d.rectangle((50, 50, 50 + VW - 21, 50 + VH - 21), outline=RED + (255,), width=4)
        # barra de reproducción
        prg = min(prog(vt, S8 + 0.3, tsac - S8 - 0.3), 1)
        by = 40 + VH + 25
        d.rectangle((60, by, 40 + VW - 20, by + 8), fill=(70, 80, 100, 255))
        d.rectangle((60, by, 60 + (VW - 80) * prg, by + 8), fill=RED + (255,))
        d.ellipse((60 + (VW - 80) * prg - 10, by - 6, 60 + (VW - 80) * prg + 10, by + 14), fill=WHITE + (255,))
        secs = int(prg * 38)
        d.text((60, by + 22), f"0:{secs:02d} / 0:38", font=font("semi", 24), fill=GRAYBLUE)
        d.text((40 + VW - 20, by + 22), "VIDEO VIRAL", font=font("black", 24), fill=RED, anchor="ra")
        paste(fr, frame_im, VX, VY + 60 * (1 - eo(pv)), 0.9 + 0.1 * eo(pv) + 0.006 * (vt - S8), alpha=clamp(pv * 2))
        # botón play
        if vt < tsac:
            pb = Image.new("RGBA", (170, 170), (0, 0, 0, 0))
            pd = ImageDraw.Draw(pb)
            pd.ellipse((5, 5, 165, 165), fill=(255, 255, 255, 60), outline=WHITE + (255,), width=6)
            pd.polygon([(66, 48), (66, 122), (126, 85)], fill=WHITE + (255,))
            paste(fr, pb, VX, VY - 30, 1 + 0.06 * math.sin(vt * 5), alpha=pv * 0.95)
    # compartidos
    pc = prog(vt, T("circularon") + 0.05, 0.3)
    if pc > 0:
        n = int(3000 + 2400000 * eo(prog(vt, T("circularon"), 5)))
        paste(fr, text_sprite(f"{n:,}".replace(",", ".") + " vistas*", "anton", 64, WHITE), 70, 500, anchor="l", alpha=pc)
        if vt < T("verificadores") - 0.3:
            tag(fr, "INFANTINO · CELEBRACIONES", 70, 1290, a=pc)
        source(fr, "*Cifra ilustrativa", 72, 560, a=pc)
    # verificación: barrido
    if T("verificadores") - 0.3 <= vt < tsac:
        u = ((vt - T("verificadores") + 0.3) / 0.9) % 1
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        yy = VY - VH / 2 + 20 + u * (VH - 40)
        ImageDraw.Draw(ov).rectangle((VX - VW / 2 + 10, yy - 3, VX + VW / 2 - 10, yy + 3), fill=(120, 200, 255, 220))
        ImageDraw.Draw(ov).rectangle((VX - VW / 2 + 10, yy - 40, VX + VW / 2 - 10, yy), fill=(120, 200, 255, 40))
        fr.alpha_composite(ov)
        tag(fr, "VERIFICANDO…", 70, 1290, a=1, bg=BLUE)
    # sello
    ps = prog(t, tsac, 0.25)
    if ps > 0:
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        k = eo(prog(t, tsac, 0.2))
        x0, y0, x1, y1 = VX - VW / 2 + 20, VY - VH / 2 + 20, VX + VW / 2 - 20, VY + VH / 2 - 20
        d.line((x0, y0, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k), fill=RED + (240,), width=14)
        d.line((x1, y0, x1 - (x1 - x0) * k, y0 + (y1 - y0) * k), fill=RED + (240,), width=14)
        fr.alpha_composite(ov)
        st = Image.new("RGBA", (860, 230), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((8, 8, 852, 222), 18, fill=RED + (235,), outline=WHITE + (255,), width=8)
        sd.text((430, 84), "SACADO DE", font=font("anton", 80), fill=WHITE, anchor="mm")
        sd.text((430, 160), "CONTEXTO", font=font("anton", 80), fill=WHITE, anchor="mm")
        paste(fr, st, VX, VY - 20, 2.2 - 1.2 * eo(ps) + 0.01 * (t - tsac), alpha=clamp(ps * 2), rot=8)
        source(fr, "Fuente: AFP Factual / Chequeado", VX, VY + VH / 2 + 150, a=prog(t, tsac + 0.2, 0.3), fs=28, anchor="c")
    pf = prog(t, T("fifa") - 0.2, 0.35)
    if pf > 0:
        card = rrect((800, 150), 12, (255, 255, 255, 245))
        d = ImageDraw.Draw(card)
        d.rectangle((40, 40, 52, 190), fill=RED)
        d.text((80, 58), "LA FIFA NIEGA FAVORITISMO", font=font("anton", 58), fill=NAVY)
        d.text((82, 140), "Fuente: declaraciones oficiales de la FIFA", font=font("semi", 24), fill=(90, 100, 120))
        paste(fr, card, 470, 1470 + 40 * (1 - eo(pf)), 0.85 + 0.15 * eback(pf) + 0.01 * (t - T("fifa")), alpha=clamp(pf * 2))
    return fr


def button(txt, col, w=380, h=160, glow=0.0):
    im = rrect((w, h), 26, col + (255,), outline=WHITE + (255,), width=5)
    d = ImageDraw.Draw(im)
    d.text((40 + w / 2, 40 + h / 2), txt, font=font("anton", 66), fill=WHITE, anchor="mm")
    return im


BTN_B = button("ES LA MEJOR", BLUE)
BTN_R = button("LA AYUDAN", RED)


def sc9(t, vt):
    """Encuesta final."""
    img, cam = map_bg(t, [("ARG", 0.6 + 0.4 * pulse(t, 1.3), RED)])
    fr = to_pil(img * 0.6)
    pa = prog(t, S9, 0.35)
    paste(fr, text_sprite("AHORA TE TOCA A TI", "anton", 96, WHITE, stroke=3, stroke_col=NAVY), W / 2, 520, 0.9 + 0.1 * eback(pa), alpha=pa)
    tq = T("argentina", 6) if False else T("gana") - 0.4
    pq = prog(t, tq, 0.35)
    paste(fr, text_sprite("¿POR QUÉ GANA ARGENTINA?", "black", 50, GRAYBLUE), W / 2, 625, alpha=pq)
    pb = eo(prog(t, tq + 0.1, 0.5))
    tm, ta = T("mejor"), T("ayudan")
    sb = 1 + 0.12 * math.exp(-max(0, t - tm) * 4) * (t >= tm)
    sr = 1 + 0.12 * math.exp(-max(0, t - ta) * 4) * (t >= ta)
    paste(fr, BTN_B, -250 + (255 + 250) * pb, 790, sb, alpha=pb)
    paste(fr, BTN_R, W + 250 - (W + 250 - 745) * pb, 790, sr, alpha=pb)
    vs = rrect((96, 96), 48, NAVY + (255,), outline=WHITE + (255,), width=4)
    paste(fr, vs, 500, 790, eback(prog(t, tq + 0.4, 0.3)))
    paste(fr, text_sprite("VS", "anton", 46, WHITE, shadow=False), 500, 790, eback(prog(t, tq + 0.4, 0.3)))
    # barra que se pelea
    pbar = prog(t, tq + 0.4, 0.4)
    if pbar > 0:
        x0, x1, y0, y1 = 70, 930, 940, 1010
        v = 0.5 + 0.16 * math.sin(t * 2.3) + 0.08 * math.sin(t * 5.1 + 1) + 0.04 * math.sin(t * 11.3)
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        xm = x0 + (x1 - x0) * v
        a = int(255 * pbar)
        d.rounded_rectangle((x0, y0, x1, y1), 35, fill=RED + (a,))
        d.rounded_rectangle((x0, y0, xm + 30, y1), 35, fill=BLUE + (a,))
        d.rectangle((xm, y0, xm + 30, y1), fill=RED + (a,))
        d.polygon([(xm - 8, y0 - 14), (xm + 22, y0 - 14), (xm + 7, y0 + 6)], fill=WHITE + (a,))
        fr.alpha_composite(ov)
        pct = int(round(v * 100))
        paste(fr, text_sprite(f"{pct}%", "anton", 50, WHITE), x0 + 30, 975, anchor="l", alpha=pbar)
        paste(fr, text_sprite(f"{100 - pct}%", "anton", 50, WHITE), x1 - 30, 975, anchor="r", alpha=pbar)
        source(fr, "Encuesta abierta · vota en los comentarios", 70, 1050, a=pbar)
    tc = T("te", 2)
    pc = prog(t, tc - 0.1, 0.35)
    if pc > 0:
        card = rrect((820, 170), 20, (255, 255, 255, 248))
        card.alpha_composite(icon_bubble(110, NAVY).resize((110, 110)), (70, 70))
        d = ImageDraw.Draw(card)
        d.text((210, 72), "TE LEO EN LOS", font=font("anton", 56), fill=NAVY)
        d.text((210, 132), "COMENTARIOS", font=font("anton", 56), fill=RED)
        paste(fr, card, 480, 1240 + 40 * (1 - eo(pc)), 0.85 + 0.15 * eback(pc) + 0.012 * max(0, t - tc), alpha=clamp(pc * 2))
    return fr


SCENE_FN = [sc1, sc2, sc3, sc4, sc5, sc6, sc7, sc8, sc9]


# ---------------------------------------------------------------- composición
def vtime(t):
    for f in FREEZES:
        if f <= t < f + FREEZE_DUR:
            return f
    return t


def scene_index(t):
    i = 0
    for k, s in enumerate(SCENES[:-1]):
        if t >= s:
            i = k
    return i


XF = 0.28  # crossfade entre escenas


def compose(t):
    vt = vtime(t)
    i = scene_index(t)
    fr = SCENE_FN[i](t, vt)
    a = to_np(fr)
    # transición: la escena saliente se mezcla con zoom
    if i > 0 and t < SCENES[i] + XF and SCENES[i] not in FREEZES:
        u = (t - SCENES[i]) / XF
        prev = to_np(SCENE_FN[i - 1](t, vt))
        z = 1 + 0.10 * eo(u)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        prev = cv2.warpAffine(prev, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        cur_z = 1.06 - 0.06 * eo(u)
        M2 = cv2.getRotationMatrix2D((W / 2, H / 2), 0, cur_z)
        a = cv2.warpAffine(a, M2, (W, H), borderMode=cv2.BORDER_REFLECT)
        k = eio(u)
        a = prev * (1 - k) + a * k
        a = a + (1 - abs(2 * u - 1)) * 0.06
    # cámara global: deriva lenta constante
    z = 1.025 + 0.012 * math.sin(t * 0.37)
    dx = 9 * math.sin(t * 0.23)
    dy = 12 * math.sin(t * 0.17 + 1)
    rot = 0.25 * math.sin(t * 0.21)
    # golpe en freeze
    sh = 0
    for f in FREEZES:
        if f <= t < f + 0.6:
            u = (t - f) / 0.6
            z += 0.07 * (1 - eo(u))
            sh = (1 - u)
    M = cv2.getRotationMatrix2D((W / 2 + dx, H / 2 + dy), rot, z)
    if sh:
        M[0, 2] += 14 * sh * math.sin(t * 90)
        M[1, 2] += 10 * sh * math.cos(t * 77)
    a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # freeze: desaturado + flash + aberración cromática
    for f in FREEZES:
        if f <= t < f + FREEZE_DUR + 0.25:
            u = (t - f) / (FREEZE_DUR + 0.25)
            g = a @ np.array([0.299, 0.587, 0.114], np.float32)
            k = 0.55 * (1 - eo(u))
            a = a * (1 - k) + g[..., None] * k
            fl = max(0, 1 - (t - f) / 0.12)
            a = a + np.array([1.0, 0.5, 0.5], np.float32) * fl * 0.55
            off = int(10 * (1 - u))
            if off:
                a[..., 0] = np.roll(a[..., 0], off, axis=1)
                a[..., 2] = np.roll(a[..., 2], -off, axis=1)
    # grade + viñeta + grano
    a = np.clip(a, 0, 1)
    a = a * VIGN[..., None]
    a = a + GRAIN[int(t * FPS) % len(GRAIN)][..., None] * 0.022
    a = np.clip(a, 0, 1)
    fr = to_pil(a)
    draw_subs(fr, t)
    return fr


def main():
    if sys.argv[1] == "still":
        for tt in sys.argv[2].split(","):
            compose(float(tt)).convert("RGB").save(sys.argv[3].replace("%", tt))
        return
    f0, f1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    import subprocess
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        t = fi / FPS
        p.stdin.write(compose(t).convert("RGB").tobytes())
        if fi % 30 == 0:
            print(out, fi, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()
