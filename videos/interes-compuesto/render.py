#!/usr/bin/env python3
"""Dinero Sin Filtro - "Empezar a los 20 o a los 35" (interes compuesto).
Render 2D 100% Python (Pillow + numpy) + ffmpeg. 1080x1920, 30 fps."""
import json, math, os, sys, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("WORK", HERE)
MAIN_END = 58.2

BLACK = (10, 10, 10); GREEN = (31, 163, 91); RED = (217, 59, 48)
BONE = (247, 245, 240); GRAY = (138, 138, 138); INK = (17, 17, 17)
LGRAY = (205, 208, 206)

FD = "/usr/share/fonts/opentype/inter/"
F_THIN = FD + "Inter-Light.otf"
F_REG = FD + "Inter-Regular.otf"
F_MED = FD + "Inter-Medium.otf"
F_BOLD = FD + "Inter-Bold.otf"
F_BLACK = FD + "InterDisplay-Black.otf"
F_XB = FD + "InterDisplay-ExtraBold.otf"
F_MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
F_MONO_R = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"


@lru_cache(None)
def F(path, size):
    return ImageFont.truetype(path, int(size))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def lin(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


# ------------------------------------------------------------------ words
WORDS = json.load(open(os.path.join(WORK, "words.json")))
DISP = {i: w[0] for i, w in enumerate(WORDS)}
SKIP = set()


def merge(i, j, txt):
    DISP[i] = txt
    SKIP.add(j)


merge(34, 35, "250,000!")
merge(71, 72, "7%")
merge(81, 82, "380,000")
merge(95, 96, "120,000.")
DISP[97] = "¡Solo"
DISP[138] = "Dinero"; DISP[139] = "Sin"; DISP[140] = "Filtro."
DISP[141] = "Porque"; DISP[146] = "entiendes..."
T0 = {i: w[1] for i, w in enumerate(WORDS)}

# (i0, i1, split, y, mode)  mode: g = verde, r = rojo
PHRASES = [
    (0, 6, 3, 430, "g"), (7, 17, 13, 430, "g"), (18, 25, 23, 430, "g"),
    (26, 30, 28, 430, "g"), (31, 33, 99, 820, "g"),
    (36, 40, 39, 560, "g"), (41, 44, 43, 560, "g"), (45, 51, 49, 560, "g"), (52, 56, 54, 560, "g"),
    (57, 65, 63, 390, "g"), (66, 74, 69, 390, "g"), (75, 83, 79, 390, "g"),
    (84, 91, 89, 390, "g"), (92, 96, 95, 390, "g"),
    (97, 101, 98, 900, "g"), (102, 107, 103, 900, "g"),
    (108, 113, 110, 470, "g"), (114, 123, 119, 470, "g"),
    (124, 130, 128, 470, "g"), (131, 135, 134, 470, "g"),
    (136, 140, 138, 600, "g"), (141, 150, 147, 600, "r"),
]
SCENES = [  # start, end, kind
    (0.0, 14.45, 1), (14.45, 23.5, 2), (23.5, 37.95, 3), (37.95, 42.3, 5),
    (42.3, 47.3, 6), (47.3, 52.1, 7), (52.1, MAIN_END, 8)]
THEME = {1: "d", 2: "d", 3: "l", 5: "d", 6: "d", 7: "d", 8: "d"}
TRANS = 0.22


def phrase_window(k):
    i0 = PHRASES[k][0]
    st = T0[i0] - 0.12
    if k + 1 < len(PHRASES):
        en = T0[PHRASES[k + 1][0]] - 0.15
    else:
        en = MAIN_END
    for s, e, _ in SCENES:
        if s <= T0[i0] < e:
            en = min(en, e - 0.02)
    return st, en


# ------------------------------------------------------------------ text helpers
@lru_cache(4096)
def tmask(txt, path, size, stroke=0, pad=26):
    f = F(path, size)
    l, t, r, b = f.getbbox(txt, anchor="ls", stroke_width=stroke)
    im = Image.new("L", (r - l + 2 * pad, b - t + 2 * pad), 0)
    ImageDraw.Draw(im).text((-l + pad, -t + pad), txt, font=f, fill=255, anchor="ls",
                            stroke_width=stroke, stroke_fill=255)
    return im, (l - pad, t - pad)


def tw(txt, path, size):
    return F(path, size).getlength(txt)


def draw_text(img, xy, txt, path, size, fill, anchor="ls", alpha=1.0, tracking=0):
    """Simple text with alpha. anchor: ls/ms/rs (left/mid/right baseline)."""
    if alpha <= 0.003:
        return
    if tracking:
        widths = [tw(c, path, size) + tracking for c in txt]
        total = sum(widths) - tracking
        x = xy[0] - (total / 2 if anchor[0] == "m" else total if anchor[0] == "r" else 0)
        for c, w in zip(txt, widths):
            draw_text(img, (x, xy[1]), c, path, size, fill, "ls", alpha)
            x += w
        return
    m, (ox, oy) = tmask(txt, path, size)
    w = tw(txt, path, size)
    x = xy[0] - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)
    if alpha < 1:
        m = m.point(lambda v: int(v * alpha))
    img.paste(fill, (int(round(x + ox)), int(round(xy[1] + oy))), m)


def add_glow(arr, mask_img, pos, color, strength, radius=14, scale=4):
    """Additive glow of an L mask into float array arr (H,W,3) at pos."""
    w, h = mask_img.size
    sw, sh = max(1, w // scale), max(1, h // scale)
    g = mask_img.resize((sw, sh), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / scale))
    pad = int(radius * 1.5)
    gp = Image.new("L", (sw + 2 * pad // scale + 2, sh + 2 * pad // scale + 2), 0)
    gp.paste(g, (pad // scale + 1, pad // scale + 1))
    gp = gp.filter(ImageFilter.GaussianBlur(radius / scale)).resize(
        ((sw + 2 * pad // scale + 2) * scale, (sh + 2 * pad // scale + 2) * scale), Image.BILINEAR)
    x0 = int(pos[0]) - (pad // scale + 1) * scale
    y0 = int(pos[1]) - (pad // scale + 1) * scale
    ga = np.asarray(gp, np.float32) / 255.0
    X0, Y0 = max(0, x0), max(0, y0)
    X1, Y1 = min(W, x0 + ga.shape[1]), min(H, y0 + ga.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    sub = ga[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    arr[Y0:Y1, X0:X1] += sub * (np.array(color, np.float32) / 255.0) * strength


@lru_cache(64)
def gradient(w, h, c1, c2, diag=True):
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    g = clamp_arr((xs * 0.65 + ys * 0.55) / 1.2) if diag else np.broadcast_to(xs, (h, w))
    g = g ** 1.15
    c1 = np.array(c1, np.float32); c2 = np.array(c2, np.float32)
    out = c1[None, None, :] * (1 - g[..., None]) + c2[None, None, :] * g[..., None]
    return Image.fromarray(out.astype(np.uint8), "RGB")


def clamp_arr(a):
    return np.clip(a, 0, 1)


# ------------------------------------------------------------------ captions
LINE1_W = 960


@lru_cache(64)
def layout_phrase(k):
    i0, i1, split, y, mode = PHRASES[k]
    idx = [i for i in range(i0, i1 + 1) if i not in SKIP]
    l1 = [i for i in idx if i < split]
    l2 = [i for i in idx if i >= split]
    s1 = 62
    txt1 = " ".join(DISP[i] for i in l1)
    while l1 and tw(txt1, F_THIN, s1) > LINE1_W:
        s1 -= 2
    # line2 sizing
    def fits(size, lines):
        return all(tw(" ".join(DISP[i] for i in ln), F_BLACK, size) <= LINE1_W for ln in lines)
    lines2 = []
    s2 = 0
    if l2:
        best1 = next((s for s in range(150, 50, -4) if fits(s, [l2])), 54)
        best2, split2 = 54, None
        for cut in range(1, len(l2)):
            a, b = l2[:cut], l2[cut:]
            s = next((s for s in range(150, 50, -4) if fits(s, [a, b])), 54)
            bal = abs(tw(" ".join(DISP[i] for i in a), F_BLACK, 100) - tw(" ".join(DISP[i] for i in b), F_BLACK, 100))
            score = s - bal * 0.01
            if split2 is None or score > split2[0]:
                split2 = (score, s, cut)
        if best1 >= 104 or split2 is None or split2[1] < best1 * 1.25:
            lines2, s2 = [l2], best1
        else:
            cut = split2[2]
            lines2, s2 = [l2[:cut], l2[cut:]], split2[1]
    # positions (baseline coords)
    items = []  # (idx, x, baseline, path, size, line)
    lh2 = s2 * 1.04
    gap = s1 * 0.55 if l1 and l2 else 0
    total = (s1 if l1 else 0) + gap + lh2 * len(lines2)
    top = y - total / 2
    if l1:
        bl = top + s1 * 0.95
        sp = tw(" ", F_THIN, s1)
        wtot = tw(txt1, F_THIN, s1)
        x = W / 2 - wtot / 2
        for i in l1:
            items.append((i, x, bl, F_THIN, s1, 1))
            x += tw(DISP[i], F_THIN, s1) + sp
        top = top + s1 + gap
    block = None
    if lines2:
        bx0 = W
        bx1 = 0
        for n, ln in enumerate(lines2):
            bl = top + lh2 * n + s2 * 0.82
            txt = " ".join(DISP[i] for i in ln)
            wtot = tw(txt, F_BLACK, s2)
            sp = tw(" ", F_BLACK, s2)
            x = W / 2 - wtot / 2
            bx0 = min(bx0, x); bx1 = max(bx1, x + wtot)
            for i in ln:
                items.append((i, x, bl, F_BLACK, s2, 2))
                x += tw(DISP[i], F_BLACK, s2) + sp
        block = (int(bx0) - 40, int(top - 30), int(bx1) + 40, int(top + lh2 * len(lines2) + 40))
    return items, block, mode


def word_state(t, i):
    p = (t - (T0[i] - 0.06)) / 0.30
    return clamp(p)


def draw_caption(img, arr_glow, t, theme):
    for k in range(len(PHRASES)):
        st, en = phrase_window(k)
        if not (st <= t <= en + 0.25):
            continue
        fade = 1 - ease(lin(t, en - 0.05, en + 0.2))
        if fade <= 0:
            continue
        items, block, mode = layout_phrase(k)
        light = theme == "l"
        c1 = INK if light else (236, 234, 228)
        # line 1
        for (i, x, bl, path, size, ln) in items:
            if ln != 1:
                continue
            p = word_state(t, i)
            if p <= 0:
                continue
            e = ease_out(p)
            m, (ox, oy) = tmask(DISP[i], path, size)
            r = (1 - e) * 9
            if r > 0.4:
                m = m.filter(ImageFilter.GaussianBlur(r))
            a = e * fade
            if a < 1:
                m = m.point(lambda v, a=a: int(v * a))
            img.paste(c1, (int(x + ox), int(bl + oy + (1 - e) * 26)), m)
        if block is None:
            continue
        bx0, by0, bx1, by1 = block
        bw, bh = bx1 - bx0, by1 - by0
        fillm = Image.new("L", (bw, bh), 0)
        strokem = Image.new("L", (bw, bh), 0) if light else None
        any_vis = False
        for (i, x, bl, path, size, ln) in items:
            if ln != 2:
                continue
            p = word_state(t, i)
            if p <= 0:
                continue
            any_vis = True
            e = ease_out(p)
            m, (ox, oy) = tmask(DISP[i], path, size)
            r = (1 - e) * 12
            a = e * fade
            pos = (int(x + ox - bx0), int(bl + oy - by0 + (1 - e) * 34))
            mm = m.filter(ImageFilter.GaussianBlur(r)) if r > 0.4 else m
            if a < 1:
                mm = mm.point(lambda v, a=a: int(v * a))
            fillm.paste(mm, pos, mm)
            if light:
                sm, (sox, soy) = tmask(DISP[i], path, size, stroke=5)
                sm = sm.filter(ImageFilter.GaussianBlur(r)) if r > 0.4 else sm
                if a < 1:
                    sm = sm.point(lambda v, a=a: int(v * a))
                strokem.paste(sm, (int(x + sox - bx0), int(bl + soy - by0 + (1 - e) * 34)), sm)
        if not any_vis:
            continue
        gc = RED if mode == "r" else GREEN
        endc = (255, 112, 98) if mode == "r" else (52, 205, 118)
        add_glow(arr_glow, fillm, (bx0, by0), gc, 0.55 if not light else 0.28, radius=26)
        if light:
            img.paste(INK, (bx0, by0), strokem)
        img.paste(gradient(bw, bh, (255, 255, 255), endc), (bx0, by0), fillm)


# ------------------------------------------------------------------ backgrounds
def radial(cx, cy, rx, ry, power=2.0):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
    return np.exp(-d * power)


def person_mask(w, h, cx, base, scale):
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    hr = 70 * scale
    hy = base - 330 * scale
    d.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=255)
    d.rounded_rectangle((cx - 38 * scale, hy + hr * .5, cx + 38 * scale, hy + hr + 20 * scale), 20, fill=255)
    d.ellipse((cx - 215 * scale, hy + hr - 5 * scale, cx + 215 * scale, base + 300 * scale), fill=255)
    return im


def build_dark_bg():
    a = np.zeros((H, W, 3), np.float32) + np.array(BLACK, np.float32) / 255
    g = np.array(GREEN, np.float32) / 255
    a += radial(540, 2150, 1100, 700, 1.4)[..., None] * g * 0.55
    a += radial(-80, -60, 520, 520, 1.6)[..., None] * g * 0.16
    a += radial(1160, -60, 520, 520, 1.6)[..., None] * g * 0.12
    a += radial(-60, 2000, 600, 600, 1.6)[..., None] * g * 0.18
    a += radial(1140, 2000, 600, 600, 1.6)[..., None] * g * 0.18
    # blurred silhouettes (DOF)
    sm = Image.new("L", (W, H), 0)
    for cx, sc, base in [(110, 1.25, 1880), (380, 1.0, 1960), (720, 1.15, 1920), (990, 1.3, 1870), (560, 0.8, 2010)]:
        sm = ImageChops.lighter(sm, person_mask(W, H, cx, base, sc))
    sm = sm.filter(ImageFilter.GaussianBlur(22))
    s = np.asarray(sm, np.float32)[..., None] / 255
    a = a * (1 - s * 0.85) + np.array((6, 8, 7), np.float32) / 255 * s * 0.85
    # vignette
    v = radial(540, 960, 900, 1500, 0.9)
    a *= (0.55 + 0.45 * v)[..., None]
    return a


def build_light_bg():
    a = np.zeros((H, W, 3), np.float32) + np.array(BONE, np.float32) / 255
    v = radial(540, 900, 1000, 1500, 0.9)
    a *= (0.90 + 0.10 * v)[..., None]
    g = np.array(GREEN, np.float32) / 255
    a = a * (1 - radial(540, 2150, 1000, 520, 1.5)[..., None] * 0.12) + radial(540, 2150, 1000, 520, 1.5)[..., None] * g * 0.12
    return a


BG = {}


def arcs_layer(t, theme):
    lw, lh = W // 2, H // 2
    im = Image.new("L", (lw, lh), 0)
    im2 = Image.new("L", (lw, lh), 0)
    d = ImageDraw.Draw(im); d2 = ImageDraw.Draw(im2)
    specs = [(-380, -260, 520, 640, 0.10, 0), (180, 520, 980, 1420, -0.07, 1), (-500, 640, 300, 1500, 0.05, 0),
             (60, -520, 860, 240, -0.06, 1)]
    for x0, y0, x1, y1, sp, which in specs:
        a0 = (t * sp * 60 + x0) % 360
        dd = d if which == 0 else d2
        dd.arc((x0, y0, x1, y1), a0, a0 + 70, fill=255, width=1)
        dd.arc((x0 + 14, y0 + 14, x1 - 14, y1 - 14), a0 + 180, a0 + 215, fill=150, width=1)
    out = []
    for m in (im, im2):
        g = m.filter(ImageFilter.GaussianBlur(3))
        mm = ImageChops.add(m, g, scale=0.6)
        out.append(np.asarray(mm.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255)
    return out


@lru_cache(16)
def bg_word(txt, light):
    size = 400
    f = F(F_BLACK, size)
    while f.getlength(txt) > 1000:
        size -= 20; f = F(F_BLACK, size)
    m, (ox, oy) = tmask(txt, F_BLACK, size, pad=60)
    m = m.filter(ImageFilter.GaussianBlur(9))
    return m


def paste_bg_word(img, t, txt, light, y=1020):
    m = bg_word(txt, light)
    x = W / 2 - m.size[0] / 2 + math.sin(t * 0.25) * 40 - 20 + (t % 100) * -4
    a = 0.07 if not light else 0.06
    col = (255, 255, 255) if not light else (60, 64, 62)
    mm = m.point(lambda v: int(v * a))
    img.paste(col, (int(x), int(y - m.size[1] / 2)), mm)


# ------------------------------------------------------------------ shapes / sprites
@lru_cache(8)
def logo_img(size):
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = S * 0.06
    d.ellipse((pad, pad, S - pad, S - pad), fill=(17, 17, 17, 255))
    f = F(F_BLACK, int(S * 0.62))
    d.text((S / 2, S / 2 + S * 0.01), "$", font=f, fill=(255, 255, 255, 255), anchor="mm")
    r = S * 0.085
    cx, cy = S * 0.835, S * 0.165
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN + (255,))
    return im.resize((size, size), Image.LANCZOS)


def save_logo(path):
    logo_img(1024).save(path)


@lru_cache(32)
def coin_sprite(r):
    S = max(4, int(r * 2 * 3))
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, S - 1, S - 1), fill=(24, 120, 68, 255))
    k = S * 0.09
    d.ellipse((k, k, S - 1 - k, S - 1 - k), fill=(40, 190, 106, 255), outline=(150, 240, 185, 255), width=max(1, int(S * 0.03)))
    if r >= 9:
        d.text((S / 2, S / 2), "$", font=F(F_BLACK, int(S * 0.55)), fill=(236, 255, 242, 255), anchor="mm")
    return im.resize((int(r * 2), int(r * 2)), Image.LANCZOS)


def glass_card(w, h, accent=GREEN, radius=34, light_bg=False, alpha=190):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = (16, 20, 18, alpha) if not light_bg else (22, 26, 24, 225)
    d.rounded_rectangle((4, 4, w - 5, h - 5), radius, fill=fill)
    # top sheen
    sh = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sh).rounded_rectangle((4, 4, w - 5, h // 2), radius, fill=26)
    sh = sh.filter(ImageFilter.GaussianBlur(20))
    im.paste((255, 255, 255), (0, 0), ImageChops.multiply(sh, im.getchannel("A").point(lambda v: 255 if v else 0)))
    # neon border w/ glow
    bm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(bm).rounded_rectangle((4, 4, w - 5, h - 5), radius, outline=255, width=3)
    glow = bm.filter(ImageFilter.GaussianBlur(5))
    base = im.copy()
    layer = Image.new("RGBA", (w, h), accent + (0,))
    layer.putalpha(ImageChops.add(glow, bm))
    return Image.alpha_composite(base, layer)


def find_coeffs(pa, pb):
    m = []
    for p1, p2 in zip(pa, pb):
        m.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        m.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(m, dtype=np.float64)
    B = np.array(pb, dtype=np.float64).reshape(8)
    return np.linalg.solve(A, B).tolist()


def paste_tilted(img, card, cx, cy, tilt, alpha=1.0, scale=1.0):
    """tilt: 0 = flat; 1 = strongly rotated in 3D (y-axis) + slight rotation."""
    w, h = card.size
    w2, h2 = w * scale, h * scale
    k = tilt
    dx = w2 * 0.16 * k
    dy = h2 * 0.10 * k
    rot = 0.12 * k
    pts = [(-w2 / 2 + dx, -h2 / 2 + dy * 0.2), (w2 / 2 - dx * 0.3, -h2 / 2 - dy),
           (w2 / 2 - dx * 0.3, h2 / 2 + dy), (-w2 / 2 + dx, h2 / 2 - dy * 0.2)]
    c, s = math.cos(rot), math.sin(rot)
    pts = [(x * c - y * s, x * s + y * c) for x, y in pts]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    bx0, by0 = int(min(xs)) - 2, int(min(ys)) - 2
    bw, bh = int(max(xs)) - bx0 + 3, int(max(ys)) - by0 + 3
    dst = [(x - bx0, y - by0) for x, y in pts]
    co = find_coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)])
    out = card.transform((bw, bh), Image.PERSPECTIVE, co, Image.BICUBIC)
    if alpha < 1:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(out, (int(cx + bx0), int(cy + by0)), out)


def brackets(d, box, color, L=40, w=3):
    x0, y0, x1, y1 = box
    for (x, y, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line((x, y, x + sx * L, y), fill=color, width=w)
        d.line((x, y, x, y + sy * L), fill=color, width=w)


def beams(arr, t, t0, tc, t_end):
    """Two neon beams forming an X; cross at tc."""
    if t < t0 or t > t_end:
        return
    p = ease_io(lin(t, t0, tc))
    fade = 1 - ease(lin(t, tc + 0.25, t_end))
    lw, lh = W // 2, H // 2
    for (a, b, col) in [((-60, -40), (W + 60, H + 40), GREEN), ((W + 60, -40), (-60, H + 40), (225, 228, 226))]:
        m = Image.new("L", (lw, lh), 0)
        d = ImageDraw.Draw(m)
        # each beam grows from both ends toward the middle line
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ex = a[0] + (b[0] - a[0]) * p
        ey = a[1] + (b[1] - a[1]) * p
        d.line((a[0] / 2, a[1] / 2, ex / 2, ey / 2), fill=255, width=3)
        g1 = m.filter(ImageFilter.GaussianBlur(4))
        g2 = m.resize((lw // 4, lh // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        core = np.asarray(m.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        gg1 = np.asarray(g1.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        gg2 = np.asarray(g2.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        c = np.array(col, np.float32) / 255
        boost = 1 + 1.5 * math.exp(-((t - tc) / 0.12) ** 2)
        arr += (core * 1.2 + gg1 * c * 2.2 + gg2 * c * 6.0 * boost) * fade + core * 0.6 * fade
    if t >= tc - 0.02:
        # bright cross point flare
        q = math.exp(-max(0, t - tc) / 0.35)
        arr += radial_small(540, 960, 260)[..., None] * np.array((1, 1, 1), np.float32) * q * 1.2


@lru_cache(4)
def radial_small(cx, cy, r):
    return radial(cx, cy, r, r, 1.0)


def flash_amount(t, tc):
    if t < tc - 0.08 or t > tc + 0.7:
        return 0.0
    if t < tc:
        return ease(lin(t, tc - 0.08, tc)) * 0.92
    return 0.92 * (1 - ease_out(lin(t, tc, tc + 0.6)))


# ------------------------------------------------------------------ scene 1
@lru_cache(2)
def silhouette_sprite():
    w, h = 420, 520
    m = person_mask(w, h, w // 2, 330, 0.85)
    m = m.crop((0, 0, w, 420))
    w, h = m.size
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = gradient(w, h, (48, 52, 50), (16, 18, 17), diag=False).rotate(90, expand=False)
    gr = Image.fromarray(np.tile(np.linspace(52, 14, h, dtype=np.float32)[:, None, None], (1, w, 3)).astype(np.uint8))
    body.paste(gr, (0, 0), m)
    edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(7)))
    rim = edge.filter(ImageFilter.GaussianBlur(2))
    rimL = Image.new("RGBA", (w, h), GREEN + (0,))
    rimL.putalpha(ImageChops.multiply(rim.point(lambda v: min(255, v * 2)), m))
    return Image.alpha_composite(body, rimL)


@lru_cache(2)
def piggy_sprite():
    w, h = 340, 250
    S = 2
    m = Image.new("L", (w * S, h * S), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((40 * S, 50 * S, 290 * S, 215 * S), fill=255)  # body
    d.rounded_rectangle((270 * S, 105 * S, 325 * S, 160 * S), 18 * S, fill=255)  # snout
    d.polygon([(95 * S, 70 * S), (120 * S, 18 * S), (150 * S, 62 * S)], fill=255)  # ear
    for lx in (85, 125, 205, 245):
        d.rounded_rectangle((lx * S, 190 * S, (lx + 26) * S, 240 * S), 8 * S, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(5)))
    im = Image.new("RGBA", (w, h), (31, 163, 91, 0))
    im.putalpha(m.point(lambda v: int(v * 0.16)))
    glow = edge.filter(ImageFilter.GaussianBlur(6))
    L = Image.new("RGBA", (w, h), (60, 210, 120, 0))
    L.putalpha(ImageChops.add(edge, glow, scale=0.8))
    im = Image.alpha_composite(im, L)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((140, 50, 200, 58), 4, fill=(210, 255, 225, 230))  # slot
    d.ellipse((276, 122, 286, 132), fill=(200, 250, 220, 200))
    d.ellipse((300, 122, 310, 132), fill=(200, 250, 220, 200))
    d.ellipse((232, 92, 244, 104), fill=(230, 255, 240, 230))  # eye
    # sheen
    sh = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sh).ellipse((80, 70, 200, 110), fill=60)
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.paste((255, 255, 255), (0, 0), ImageChops.multiply(sh, m))
    return im


@lru_cache(2)
def chip_sprite():
    w, h = 230, 70
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, w - 3, h - 3), 34, fill=(18, 30, 23, 220), outline=(60, 215, 125, 255), width=3)
    d.text((w / 2, h / 2 + 1), "$100/mes", font=F(F_MONO, 34), fill=(120, 245, 170, 255), anchor="mm")
    return im


def scene1(img, arr, t):
    d = ImageDraw.Draw(img)
    dim = 1.0
    if 6.8 < t < 10.0:
        dim = 1 - 0.55 * ease(lin(t, 6.8, 7.2)) * (1 - ease(lin(t, 9.6, 10.0)))
    gone = ease(lin(t, 12.72, 12.82))
    vis = (1 - gone) * ease(lin(t, 0.0, 0.5))
    if vis > 0.01:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        panels = [(70, 700, 520, 1680, 0.0, "20 AÑOS", 11, 1.55), (560, 700, 1010, 1680, 0.0, "35 AÑOS", 17, 5.98)]
        ld.line((540, 760, 540, 1620), fill=(110, 115, 112, 120), width=1)
        for n, (x0, y0, x1, y1, _, lab, wi, drop0) in enumerate(panels):
            cx = (x0 + x1) / 2
            act = lin(t, T0[wi], T0[wi] + 0.3)
            col = tuple(int(LGRAY[c] * (1 - act) + GREEN[c] * act) for c in range(3))
            brackets(ld, (x0, y0, x1, y1), col + (230,), L=46, w=3)
            bob = math.sin(t * 1.3 + n) * 5
            sil = silhouette_sprite()
            layer.alpha_composite(sil, (int(cx - sil.size[0] / 2), int(740 + bob)))
            # label
            if act > 0:
                e = ease_out(act)
                m, (ox, oy) = tmask(lab, F_BOLD, 58)
                ww = tw(lab, F_BOLD, 58)
                a = int(255 * e)
                lm = m.point(lambda v, a=a: v * a // 255)
                layer.paste((247, 245, 240, 255), (int(cx - ww / 2 + ox), int(1225 + oy + (1 - e) * 20)), lm)
            else:
                ld.text((cx, 1225), "— —", font=F(F_BOLD, 58), fill=(110, 115, 112, 140), anchor="ms")
            # piggy
            pg = piggy_sprite()
            px, py = int(cx - pg.size[0] / 2), 1340
            layer.alpha_composite(pg, (px, py))
            # coins inside piggy
            period = 1.05
            ndone = 0 if t < drop0 else int((t - drop0) / period)
            if t >= drop0 + 0.55:
                ndone = int((t - drop0 - 0.55) / period) + 1
            ndone = min(ndone, 14)
            for c in range(ndone):
                rr = 15
                ccx = px + 95 + (c % 5) * 34 + (c // 5 % 2) * 17
                ccy = py + 190 - (c // 5) * 26
                layer.alpha_composite(coin_sprite(rr), (int(ccx - rr), int(ccy - rr)))
            # falling chip
            if t >= drop0 and t < 12.7:
                ph = (t - drop0) % period
                k = ph / 0.6
                if k <= 1:
                    ch = chip_sprite()
                    y = 1272 + (1388 - 1272) * (k ** 2)
                    sc = 1 - 0.45 * clamp((k - 0.6) / 0.4)
                    a = 1 - clamp((k - 0.82) / 0.18)
                    chs = ch.resize((int(ch.size[0] * sc), int(ch.size[1] * sc)), Image.BICUBIC)
                    if a < 1:
                        chs.putalpha(chs.getchannel("A").point(lambda v, a=a: int(v * a)))
                    layer.alpha_composite(chs, (int(cx - chs.size[0] / 2), int(y - chs.size[1] / 2)))
        a = vis * dim
        if a < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v, a=a: int(v * a)))
        img.paste(layer, (0, 0), layer)
    # question mark
    if 6.85 < t < 10.0:
        e = ease_out(lin(t, T0[18], T0[18] + 0.5))
        out = 1 - ease(lin(t, 9.5, 9.95))
        size = int(520 * (0.8 + 0.2 * e) * (1 + 0.02 * math.sin(t * 4)))
        m, (ox, oy) = tmask("?", F_BLACK, size)
        ww = tw("?", F_BLACK, size)
        a = e * out
        mm = m.point(lambda v, a=a: int(v * a))
        x, y = int(540 - ww / 2 + ox), int(1400 + oy)
        add_glow(arr, mm, (x, y), GREEN, 1.3, radius=40)
        img.paste(gradient(mm.size[0], mm.size[1], (255, 255, 255), (52, 205, 118)), (x, y), mm)
    # hero counter
    if t >= 12.78:
        p = ease_out(lin(t, 12.8, 13.62))
        val = int(round(250000 * p / 1000.0)) * 1000 if p < 1 else 250000
        txt = "+$" + f"{val:,}"
        sc = 1 + 0.18 * (1 - ease_out(lin(t, 12.8, 13.3)))
        size = int(176 * sc)
        m, (ox, oy) = tmask(txt, F_MONO, size)
        ww = tw(txt, F_MONO, size)
        x, y = int(540 - ww / 2 + ox), int(1090 + size * 0.35 + oy)
        add_glow(arr, m, (x, y), GREEN, 0.9, radius=36)
        img.paste(gradient(m.size[0], m.size[1], (255, 255, 255), (52, 205, 118)), (x, y), m)
        draw_text(img, (540, 1250), "MÁS DE DIFERENCIA A LOS 65", F_MED, 30, GRAY, "ms",
                  alpha=ease(lin(t, 13.2, 13.7)), tracking=4)


# ------------------------------------------------------------------ scene 2
COIN_EVENTS = [(15.76, 1), (16.52, 2), (18.18, 4), (19.98, 7), (21.36, 13), (22.66, 24), (23.04, 40)]


def coin_birth(i):
    prev_n, prev_t = 0, 15.76
    for te, n in COIN_EVENTS:
        if i < n:
            return te + (i - prev_n) * 0.035
        prev_n = n
    return 99


@lru_cache(2)
def ball_glow():
    S = 400
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.sqrt((xs - S / 2) ** 2 + (ys - S / 2) ** 2) / (S / 2)
    g = np.exp(-d ** 2 * 3.0)
    return g


def scene2(img, arr, t):
    paste_bg_word(img, t, "Interés", False, 1000)
    tt = t - 14.45
    cx = 280 + 260 * ease_out(lin(t, 14.5, 16.6))
    cy = 1300 + math.sin(t * 1.4) * 10
    r = 95 + 70 * ease(lin(t, 15.7, 18.2)) + 60 * ease(lin(t, 18.9, 21.6)) + 95 * ease_out(lin(t, 22.5, 23.4))
    ang = (cx - 280) / r + tt * 0.35
    # glow behind
    g = ball_glow()
    gs = int(r * 4.2)
    gi = Image.fromarray((g * 255).astype(np.uint8)).resize((gs, gs), Image.BILINEAR)
    x0, y0 = int(cx - gs / 2), int(cy - gs / 2)
    ga = np.asarray(gi, np.float32) / 255
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + gs), min(H, y0 + gs)
    arr[Y0:Y1, X0:X1] += ga[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * np.array(GREEN, np.float32) / 255 * 0.9
    # ball body
    S = int(r * 2) + 8
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    dd = np.sqrt((xs - S / 2) ** 2 + (ys - S / 2) ** 2) / r
    inside = np.clip((1 - dd) * r / 1.5, 0, 1)
    rim = np.clip(dd, 0, 1) ** 4
    col = np.zeros((S, S, 4), np.float32)
    col[..., 0] = 20 + 60 * rim; col[..., 1] = 90 + 150 * rim; col[..., 2] = 55 + 90 * rim
    col[..., 3] = (60 + 170 * rim) * inside
    hl = np.exp(-(((xs - S * 0.36) / (r * 0.35)) ** 2 + ((ys - S * 0.3) / (r * 0.22)) ** 2))
    col[..., :3] += hl[..., None] * 120
    col[..., 3] = np.maximum(col[..., 3], hl * 140 * inside)
    body = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGBA")
    # coins
    coins = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    n_vis = [i for i in range(40) if t >= coin_birth(i)]
    N = max(1, len(n_vis))
    cr = max(10, min(r * 0.42, r * 0.95 / math.sqrt(N) * 0.95))
    golden = math.pi * (3 - math.sqrt(5))
    for i in n_vis:
        e = ease_out(lin(t, coin_birth(i), coin_birth(i) + 0.35))
        if N == 1:
            px, py = 0, 0
        else:
            rad = (r - cr * 1.1) * math.sqrt((i + 0.5) / N)
            th = i * golden + ang
            px, py = rad * math.cos(th), rad * math.sin(th)
        rr = cr * (0.4 + 0.6 * e) * 0.9
        cs = coin_sprite(int(max(5, rr)))
        if e < 1:
            cs = cs.copy(); cs.putalpha(cs.getchannel("A").point(lambda v, e=e: int(v * e)))
        coins.alpha_composite(cs, (int(S / 2 + px - cs.size[0] / 2), int(S / 2 + py - cs.size[1] / 2)))
    clipm = Image.fromarray((inside * 255).astype(np.uint8))
    coins.putalpha(ImageChops.multiply(coins.getchannel("A"), clipm))
    body.alpha_composite(coins)
    # rim line
    ImageDraw.Draw(body).ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), outline=(110, 240, 160, 220), width=3)
    img.paste(body, (int(cx - S / 2), int(cy - S / 2)), body)
    # floor reflection line
    d = ImageDraw.Draw(img)
    d.line((120, int(cy + r + 18), 960, int(cy + r + 18)), fill=(40, 70, 52), width=1)
    # snow sparkles
    if t > 22.4:
        rng = np.random.default_rng(7)
        for k in range(60):
            a0 = rng.uniform(0, 2 * math.pi); sp = rng.uniform(0.6, 1.4)
            life = (t - 22.4) * sp
            rad = r + 30 + life * 160 * rng.uniform(0.5, 1.2)
            x = cx + rad * math.cos(a0 + life * 0.3); y = cy + rad * math.sin(a0 + life * 0.3)
            s = rng.uniform(2, 5)
            a = clamp(1 - life / 1.4)
            if a > 0:
                d.ellipse((x - s, y - s, x + s, y + s), fill=tuple(int(c * a + 10 * (1 - a)) for c in (200, 255, 220)))
    # counter label inside scene
    draw_text(img, (540, 1720), f"MONEDAS: {len(n_vis):02d}", F_MONO_R, 30, (140, 150, 145), "ms",
              alpha=ease(lin(t, 16.0, 16.4)), tracking=3)


# ------------------------------------------------------------------ scene 3/4 chart
CX0, CX1, CY0, CY1 = 170, 950, 700, 1210
VMAX = 400000
r_m = 0.07 / 12


def fv(start, age):
    n = max(0, (age - start) * 12)
    return 100 * ((1 + r_m) ** n - 1) / r_m


FV20 = fv(20, 65); FV35 = fv(35, 65)


def ax(age):
    return CX0 + (age - 20) / 45 * (CX1 - CX0)


def ay(v):
    return CY1 - v / VMAX * (CY1 - CY0)


def curve_pts(start, scale, age_end):
    ages = np.linspace(start, age_end, 140)
    return [(ax(a), ay(fv(start, a) * scale)) for a in ages]


def scene3(img, arr, t):
    paste_bg_word(img, t, "Tiempo", True, 1040)
    d = ImageDraw.Draw(img)
    ap = ease_out(lin(t, 23.55, 24.3))
    # grid
    for v in (100000, 200000, 300000, 400000):
        y = ay(v)
        x1 = CX0 + (CX1 - CX0) * ap
        d.line((CX0, y, x1, y), fill=(222, 220, 214), width=1)
        draw_text(img, (CX0 - 16, y + 9), f"${v // 1000}K", F_MONO_R, 24, (150, 150, 146), "rs", alpha=ap)
    d.line((CX0, CY1, CX0 + (CX1 - CX0) * ap, CY1), fill=(60, 62, 60), width=2)
    for age in (20, 30, 35, 40, 50, 60, 65):
        x = ax(age)
        d.line((x, CY1, x, CY1 + 10), fill=(60, 62, 60), width=2)
        draw_text(img, (x, CY1 + 46), str(age), F_MONO_R, 28, (90, 92, 90) if age not in (20, 35, 65) else INK, "ms", alpha=ap)
    draw_text(img, (CX1, CY1 + 90), "EDAD", F_MED, 22, GRAY, "rs", alpha=ap, tracking=4)
    # green curve
    p = ease_io(lin(t, 24.0, 31.36))
    s20 = 380000 / FV20
    if p > 0:
        age_end = 20 + 45 * p
        pts = curve_pts(20, s20, age_end)
        # area
        area = Image.new("L", (W, H), 0)
        ImageDraw.Draw(area).polygon(pts + [(pts[-1][0], CY1), (pts[0][0], CY1)], fill=38)
        img.paste(GREEN, (0, 0), area)
        lm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(lm).line(pts, fill=255, width=7, joint="curve")
        add_glow(arr, lm.crop((CX0 - 20, CY0 - 60, CX1 + 30, CY1 + 20)), (CX0 - 20, CY0 - 60), GREEN, 0.35, radius=16)
        img.paste(GREEN, (0, 0), lm)
        hx, hy = pts[-1]
        d.ellipse((hx - 13, hy - 13, hx + 13, hy + 13), fill=GREEN, outline=(255, 255, 255), width=4)
        val = 380000 if p >= 1 else int(fv(20, age_end) * s20)
        txt = "≈ $" + f"{val:,}"
        lx = min(hx - 24, CX1 - 10)
        draw_text(img, (lx, hy - 34), txt, F_MONO, 50, (20, 120, 64), "rs")
        draw_text(img, (lx, hy - 96), "DESDE LOS 20", F_MED, 22, (90, 92, 90), "rs", tracking=3,
                  alpha=ease(lin(t, 24.3, 24.8)))
    # gray curve
    q = ease_io(lin(t, 34.22, 36.9))
    s35 = 120000 / FV35
    if q > 0:
        age_end = 35 + 30 * q
        pts = curve_pts(35, s35, age_end)
        d.line(pts, fill=(120, 122, 120), width=7, joint="curve")
        hx, hy = pts[-1]
        d.ellipse((hx - 12, hy - 12, hx + 12, hy + 12), fill=(120, 122, 120), outline=(255, 255, 255), width=4)
        val = 120000 if q >= 1 else int(fv(35, age_end) * s35)
        la = ease(lin(t, 36.6, 37.0))
        draw_text(img, (hx - 24, hy - 26), "≈ $" + f"{val:,}", F_MONO, 44, (95, 97, 95), "rs", alpha=la)
        draw_text(img, (hx - 24, hy - 82), "DESDE LOS 35", F_MED, 22, (110, 112, 110), "rs", tracking=3, alpha=la)
    # start marker 35
    if t > 33.5:
        a = ease(lin(t, 33.5, 34.2))
        x = ax(35)
        for yy in range(CY0, CY1, 16):
            d.line((x, yy, x, yy + 8), fill=(int(247 - 110 * a),) * 3, width=2)
    # footnote callout
    fa = ease(lin(t, 26.54, 27.1))
    if fa > 0:
        x = ax(44)
        y0 = ay(fv(20, 44) * s20) + 18
        yl = 1330
        cur = y0 + (yl - 40 - y0) * ease_out(lin(t, 26.54, 27.0))
        d.line((x, y0, x, cur), fill=(150, 150, 146), width=1)
        d.ellipse((x - 4, y0 - 4, x + 4, y0 + 4), fill=(150, 150, 146))
        draw_text(img, (540, yl), "Suponiendo 7% anual promedio. No es una garantía.", F_REG, 28, (110, 110, 106), "ms", alpha=fa)
    # comparison cards (scene 4)
    if t > 34.5:
        e = ease_out(lin(t, 34.6, 35.5))
        
        brackets(d, (70, 1372, 1010, 1758), (150, 150, 146), L=30, w=2)
        for n, (lab, val, col, t_bar) in enumerate([("DESDE LOS 20", 380000, GREEN, (34.8, 35.6)),
                                                    ("DESDE LOS 35", 120000, (150, 152, 150), (34.22, 36.9))]):
            cw, ch = 400, 360
            card = glass_card(cw, ch, accent=GREEN if n == 0 else (170, 172, 170), light_bg=True)
            cd = ImageDraw.Draw(card)
            cd.text((30, 50), lab, font=F(F_MED, 24), fill=(170, 175, 172, 255))
            bp = ease_io(lin(t, *t_bar))
            v = val * bp if n == 0 else (120000 if t >= 36.9 else fv(35, 35 + 30 * bp) * s35)
            bh = 165 * v / 380000
            cd.rounded_rectangle((30, 330 - max(bh, 6), 370, 330), 10, fill=col + (255,))
            vv = int(round(v)) if bp < 1 else val
            cd.text((370, 330 - max(bh, 6) - 16), "≈ $" + f"{vv:,}", font=F(F_MONO, 40), fill=(245, 245, 240, 255), anchor="rs")
            paste_tilted(img, card, 290 + n * 500, 1565, tilt=(1 - e) * (1 if n == 0 else -1), alpha=e, scale=1.0)
        for k in range(3):
            c = GREEN if k == 1 else (190, 190, 186)
            d.ellipse((540 - 30 + k * 30 - 6, 1786 - 6, 540 - 30 + k * 30 + 6, 1786 + 6), fill=c)


# ------------------------------------------------------------------ scene 5
def scene5(img, arr, t):
    paste_bg_word(img, t, "×3", False, 1300)
    beams(arr, t, 38.25, T0[98], 40.0)
    d = ImageDraw.Draw(img)
    # timeline 20 -> 35 bracket
    a = ease(lin(t, 38.9, 39.5))
    if a > 0:
        y = 1330
        x0, x1 = 200, 880
        d.line((x0, y, x0 + (x1 - x0) * a, y), fill=(90, 95, 92), width=2)
        for x, lab in ((x0, "20"), (x1, "35")):
            d.line((x, y - 14, x, y + 14), fill=(150, 155, 152), width=2)
            draw_text(img, (x, y + 60), lab, F_MONO, 44, (200, 202, 198), "ms", alpha=a)
        draw_text(img, (540, y - 30), "15 AÑOS", F_MONO_R, 30, GREEN, "ms", alpha=a, tracking=6)
    b = ease_out(lin(t, T0[105], T0[105] + 0.5))
    if b > 0:
        draw_text(img, (540, 1560), "≈ 3×", F_MONO, int(120 + 20 * (1 - b)), (60, 205, 118), "ms", alpha=b)
        draw_text(img, (540, 1620), "$380,000 vs $120,000", F_MONO_R, 32, GRAY, "ms", alpha=b)


# ------------------------------------------------------------------ scene 6
HG_CX, HG_TOP, HG_BOT, HG_NECK = 540, 900, 1640, 1270


def hg_half(y):
    if y < HG_NECK:
        s = (HG_NECK - y) / (HG_NECK - HG_TOP)
    else:
        s = (y - HG_NECK) / (HG_BOT - HG_NECK)
    s = clamp(s)
    return 18 + 205 * (math.sin(s * math.pi / 2) ** 0.9) * (1 - 0.18 * max(0, s - 0.85) / 0.15)


@lru_cache(2)
def hg_masks():
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    left = [(HG_CX - hg_half(y), y) for y in range(HG_TOP, HG_BOT + 1, 4)]
    right = [(HG_CX + hg_half(y), y) for y in range(HG_BOT, HG_TOP - 1, -4)]
    d.polygon(left + right, fill=255)
    edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(7)))
    # coin texture
    tex = Image.new("RGB", (W, H), (14, 70, 40))
    td = ImageDraw.Draw(tex)
    rng = np.random.default_rng(3)
    for yy in range(HG_TOP, HG_BOT + 30, 18):
        for xx in range(300, 790, 24):
            ox = (yy // 18 % 2) * 12 + rng.uniform(-3, 3)
            td.ellipse((xx + ox - 11, yy - 7, xx + ox + 11, yy + 7), fill=(36, 170, 96), outline=(120, 235, 165))
    return m, edge, tex


def scene6(img, arr, t):
    paste_bg_word(img, t, "Tiempo", False, 1050)
    m, edge, tex = hg_masks()
    p = lin(t, 42.3, 47.3)
    top_level = HG_TOP + 120 + 200 * p  # y of top pile surface
    fill_b = 0.15 + 0.6 * p
    bot_level = HG_BOT - (HG_BOT - HG_NECK) * fill_b * 0.75
    pile = Image.new("L", (W, H), 0)
    pd = ImageDraw.Draw(pile)
    pd.rectangle((0, top_level, W, HG_NECK - 10), fill=255)
    pd.polygon([(0, HG_BOT), (0, bot_level + 40), (HG_CX, bot_level - 25), (W, bot_level + 40), (W, HG_BOT)], fill=255)
    pile = ImageChops.multiply(pile, m)
    # glass fill
    glass = m.point(lambda v: int(v * 0.10))
    img.paste((150, 230, 190), (0, 0), glass)
    img.paste(tex, (0, 0), pile)
    # falling coins
    d = ImageDraw.Draw(img)
    for k in range(10):
        ph = (t * 1.6 + k / 10) % 1
        y = HG_NECK + ph * (bot_level - 20 - HG_NECK)
        x = HG_CX + math.sin(k * 2.3 + t) * 6
        wv = 11 * abs(math.cos(t * 6 + k))
        d.ellipse((x - wv - 2, y - 9, x + wv + 2, y + 9), fill=(60, 210, 120), outline=(170, 255, 200))
    # outline glow
    add_glow(arr, edge.crop((300, HG_TOP - 20, 780, HG_BOT + 20)), (300, HG_TOP - 20), GREEN, 0.9, radius=18)
    img.paste((90, 225, 145), (0, 0), edge)
    # caps
    for y in (HG_TOP - 34, HG_BOT + 4):
        d.rounded_rectangle((HG_CX - 270, y, HG_CX + 270, y + 30), 12, fill=(20, 26, 23), outline=(70, 210, 130), width=2)
    for x in (HG_CX - 250, HG_CX + 250):
        d.line((x, HG_TOP - 4, x, HG_BOT + 4), fill=(55, 70, 62), width=6)


# ------------------------------------------------------------------ scene 7
def scene7(img, arr, t):
    paste_bg_word(img, t, "Hoy", False, 1050)
    e = ease_out(lin(t, 47.35, 48.3))
    cw, chh = 600, 640
    card = glass_card(cw, chh, radius=40)
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((4, 4, cw - 5, 130), 40, fill=(31, 163, 91, 235))
    cd.rectangle((4, 90, cw - 5, 130), fill=(31, 163, 91, 235))
    for x in (170, 430):
        cd.ellipse((x - 18, 40, x + 18, 76), fill=(12, 14, 13, 255))
        cd.rounded_rectangle((x - 7, -10, x + 7, 58), 6, fill=(220, 224, 222, 255))
    hoy_p = ease_out(lin(t, T0[135] - 0.05, T0[135] + 0.45))
    if hoy_p <= 0:
        cd.text((cw / 2, 104), "EL MEJOR MOMENTO", font=F(F_BOLD, 30), fill=(10, 30, 18, 255), anchor="ms")
        strike = ease_io(lin(t, T0[130], T0[130] + 0.4))
        colw = tuple(int(BONE[c] * (1 - strike) + (150, 80, 75)[c] * strike) for c in range(3))
        cd.text((cw / 2, 440), "AYER", font=F(F_BLACK, 190), fill=colw + (255,), anchor="ms")
        cd.text((cw / 2, 540), "PASADO", font=F(F_MED, 26), fill=(130, 135, 132, 255), anchor="ms")
        if strike > 0:
            x0, x1 = 70, 70 + (cw - 140) * strike
            sm = Image.new("L", (cw, chh), 0)
            ImageDraw.Draw(sm).line((x0, 395, x1, 360), fill=255, width=14)
            gl = sm.filter(ImageFilter.GaussianBlur(10))
            L = Image.new("RGBA", (cw, chh), RED + (0,))
            L.putalpha(ImageChops.add(sm, gl, scale=0.7))
            card.alpha_composite(L)
    else:
        cd.text((cw / 2, 104), "EL SEGUNDO MEJOR", font=F(F_BOLD, 30), fill=(10, 30, 18, 255), anchor="ms")
        size = int(230 * (0.7 + 0.3 * hoy_p))
        hm, (ox, oy) = tmask("HOY", F_BLACK, size)
        ww = tw("HOY", F_BLACK, size)
        hm2 = hm.point(lambda v: int(v * hoy_p))
        gl = hm2.filter(ImageFilter.GaussianBlur(18))
        L = Image.new("RGBA", hm.size, (60, 230, 130, 0)); L.putalpha(gl)
        pos = (int(cw / 2 - ww / 2 + ox), int(460 + oy))
        card.alpha_composite(L, pos)
        card.alpha_composite(L, pos)
        card.paste((120, 255, 170, 255), pos, hm2)
        cd.text((cw / 2, 545), "EMPIEZA AQUÍ", font=F(F_MED, 26), fill=(130, 200, 160, 255), anchor="ms")
    paste_tilted(img, card, 540, 1230, tilt=1 - e, alpha=e)
    if hoy_p > 0:
        q = math.exp(-max(0, t - T0[135]) / 0.4) * hoy_p
        arr += radial_small(540, 1230, 380)[..., None] * np.array(GREEN, np.float32) / 255 * q * 0.8


# ------------------------------------------------------------------ scene 8
def scene8(img, arr, t):
    e = ease_out(lin(t, 52.15, 52.9))
    size = int(380 * (0.8 + 0.2 * e))
    lg = logo_img(size)
    ring = Image.new("L", (size + 200, size + 200), 0)
    ImageDraw.Draw(ring).ellipse((100 - 10, 100 - 10, 100 + size + 10, 100 + size + 10), outline=255, width=6)
    add_glow(arr, ring.point(lambda v: int(v * e)), (540 - size / 2 - 100, 1250 - size / 2 - 100), GREEN, 1.4, radius=30)
    l2 = lg.copy(); l2.putalpha(lg.getchannel("A").point(lambda v: int(v * e)))
    img.paste(l2, (int(540 - size / 2), int(1250 - size / 2)), l2)
    a = ease(lin(t, 52.6, 53.2))
    draw_text(img, (540, 1560), "DINERO SIN FILTRO", F_BOLD, 54, BONE, "ms", alpha=a, tracking=8)
    d = ImageDraw.Draw(img)
    if a > 0:
        d.line((540 - 140 * a, 1600, 540 + 140 * a, 1600), fill=GREEN, width=4)


SCENE_FN = {1: scene1, 2: scene2, 3: scene3, 5: scene5, 6: scene6, 7: scene7, 8: scene8}

# ------------------------------------------------------------------ HUD
CORNERS = {
    1: (["DINERO SIN FILTRO", "EP. INTERÉS COMPUESTO", "PARTE 01 / 07"], ["CASO", "2 PERSONAS", "$100 / MES"],
        ["USD", "AHORRO MENSUAL", "MISMO MONTO"], ["HORIZONTE", "HASTA LOS 65", "45 VS 30 AÑOS"]),
    2: (["DINERO SIN FILTRO", "CONCEPTO", "PARTE 02 / 07"], ["DEFINICIÓN", "INTERÉS", "COMPUESTO"],
        ["EFECTO", "BOLA DE NIEVE", "EXPONENCIAL"], ["INTERÉS SOBRE", "INTERÉS", "CADA AÑO"]),
    3: (["DINERO SIN FILTRO", "LA CARRERA", "PARTE 03 / 07"], ["SUPUESTO", "7% ANUAL PROM.", "NO GARANTIZADO"],
        ["APORTE", "$100 / MES", "20 → 65 AÑOS"], ["RESULTADO", "APROXIMADO", "ILUSTRATIVO"]),
    5: (["DINERO SIN FILTRO", "LA DIFERENCIA", "PARTE 04 / 07"], ["DIFERENCIA", "15 AÑOS", "DE TIEMPO"],
        ["RESULTADO", "CASI EL TRIPLE", "≈ 3×"], ["$380K", "VS", "$120K"]),
    6: (["DINERO SIN FILTRO", "EL SECRETO", "PARTE 05 / 07"], ["VARIABLE", "CLAVE", "TIEMPO"],
        ["NO ES", "CUÁNTO", "TIENES"], ["ES CUÁNTO", "TIEMPO", "LE DAS"]),
    7: (["DINERO SIN FILTRO", "EL MOMENTO", "PARTE 06 / 07"], ["MEJOR", "MOMENTO", "AYER"],
        ["SEGUNDO", "MEJOR", "HOY"], ["EMPIEZA", "CON LO QUE", "TENGAS"]),
    8: (["DINERO SIN FILTRO", "SÍGUEME", "PARTE 07 / 07"], ["FINANZAS", "SIN", "RODEOS"],
        ["ENTIENDE", "TU", "DINERO"], ["NUEVO", "VIDEO", "CADA SEMANA"]),
}


def scene_at(t):
    for s, e, k in SCENES:
        if s <= t < e:
            return s, e, k
    return SCENES[-1]


def draw_hud(img, t, kind, theme):
    d = ImageDraw.Draw(img)
    light = theme == "l"
    gl = (205, 203, 197) if light else (42, 46, 44)
    for x in (54, W - 54):
        d.line((x, 120, x, H - 120), fill=gl, width=1)
    for y in (120, H - 120):
        d.line((54, y, W - 54, y), fill=gl, width=1)
    cc = (150, 150, 146) if light else (95, 100, 97)
    for (x, y) in [(54, 120), (W - 54, 120), (54, H - 120), (W - 54, H - 120), (540, 120), (540, H - 120), (54, 960), (W - 54, 960)]:
        d.line((x - 10, y, x + 10, y), fill=cc, width=2)
        d.line((x, y - 10, x, y + 10), fill=cc, width=2)
    tl, tr, bl, br = CORNERS[kind]
    col = (128, 128, 124) if light else GRAY
    fs, lh = 19, 25
    for n, s in enumerate(tl):
        draw_text(img, (74, 52 + n * lh), s, F_MED, fs, col, "ls", tracking=2)
    for n, s in enumerate(tr):
        draw_text(img, (W - 74, 52 + n * lh), s, F_MED, fs, col, "rs", tracking=2)
    for n, s in enumerate(bl):
        draw_text(img, (176, H - 78 + n * lh - 2 * lh + 20), s, F_MED, fs, col, "ls", tracking=2)
    for n, s in enumerate(br):
        draw_text(img, (W - 74, H - 78 + n * lh - 2 * lh + 20), s, F_MED, fs, col, "rs", tracking=2)
    # progress
    p = clamp(t / MAIN_END)
    d.rectangle((0, 0, W, 5), fill=(205, 203, 197) if light else (30, 34, 32))
    d.rectangle((0, 0, int(W * p), 5), fill=GREEN)
    lg = logo_img(84)
    img.paste(lg, (74, H - 104 - 20), lg)


# ------------------------------------------------------------------ frame
def camera(img, t, extra_zoom=0.0, shift=0.0):
    z = 1.045 + 0.022 * math.sin(2 * math.pi * t / 13.0) + extra_zoom
    rot = math.radians(0.55 * math.sin(2 * math.pi * t / 10.5))
    px = 10 * math.sin(t * 0.31) + shift
    py = 12 * math.sin(t * 0.23)
    c, s = math.cos(rot), math.sin(rot)
    cx, cy = W / 2, H / 2
    a, b, d_, e = c / z, s / z, -s / z, c / z
    C = cx - px - (a * cx + b * cy)
    Fq = cy - py - (d_ * cx + e * cy)
    return img.transform((W, H), Image.AFFINE, (a, b, C, d_, e, Fq), Image.BICUBIC)


def render_scene(t, kind):
    theme = THEME[kind]
    key = theme
    if key not in BG:
        BG[key] = build_dark_bg() if theme == "d" else build_light_bg()
    arr = BG[key].copy()
    a1, a2 = arcs_layer(t, theme)
    if theme == "d":
        arr += a1 * np.array(GREEN, np.float32) / 255 * 0.9 + a2 * np.array((170, 175, 172), np.float32) / 255 * 0.35
    else:
        arr -= a1 * 0.10 + a2 * 0.06
        arr += a1 * np.array(GREEN, np.float32) / 255 * 0.08
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    glow = np.zeros((H, W, 3), np.float32)
    SCENE_FN[kind](img, glow, t)
    draw_caption(img, glow, t, theme)
    out = np.asarray(img, np.float32) / 255
    if theme == "d":
        out = out + glow
    else:
        out = out + glow * 0.5
    out = np.clip(out, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGB")


def render_frame(t):
    s, e, kind = scene_at(t)
    img = camera(render_scene(t, kind), t)
    theme = THEME[kind]
    # transitions
    idx = [k for k, sc in enumerate(SCENES) if sc[2] == kind][0]
    if idx > 0 and t < s + TRANS:  # incoming
        prev = SCENES[idx - 1]
        k = ease_io((t - (s - TRANS)) / (2 * TRANS))
        a = camera(render_scene(min(t, prev[1] - 0.001), prev[2]), t, extra_zoom=0.10 * k)
        img = camera(render_scene(t, kind), t, extra_zoom=-0.06 * (1 - k))
        img = Image.blend(a, img, k)
    elif idx + 1 < len(SCENES) and t > e - TRANS:  # outgoing
        nxt = SCENES[idx + 1]
        k = ease_io((t - (e - TRANS)) / (2 * TRANS))
        b = camera(render_scene(max(t, nxt[0]), nxt[2]), t, extra_zoom=-0.06 * (1 - k))
        a = camera(render_scene(t, kind), t, extra_zoom=0.10 * k)
        img = Image.blend(a, b, k)
        if k > 0.5:
            theme = THEME[nxt[2]]; kind = nxt[2]
    draw_hud(img, t, kind, theme)
    # flashes
    fl = max(flash_amount(t, 12.8), flash_amount(t, T0[98]))
    # soft white sweep at scene cuts
    for (s2, e2, k2) in SCENES[1:]:
        if abs(t - s2) < 0.15:
            fl = max(fl, 0.18 * (1 - abs(t - s2) / 0.15))
    if fl > 0:
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), fl)
    return img


def render_range(f0, f1, out):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(render_frame(f / FPS).tobytes())
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    if sys.argv[1] == "frame":
        for tt in sys.argv[3:]:
            render_frame(float(tt)).save(os.path.join(sys.argv[2], f"f_{float(tt):05.2f}.png"))
    elif sys.argv[1] == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == "logo":
        save_logo(sys.argv[2])
