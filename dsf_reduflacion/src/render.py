import json, math, sys, os, subprocess, random
import numpy as np
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 24
DUR = 51.25
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
DARK = (14, 15, 14); BONE = (247, 245, 240); BLACK = (17, 17, 17)
GREEN = (31, 163, 91); GREY = (138, 138, 138); RED = (217, 59, 48); WHITE = (255, 255, 255)

SUBS = json.load(open(os.path.join(BASE, "subs.json")))
LOGO = Image.open(os.path.join(BASE, "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_S = LOGO.resize((112, 112), Image.LANCZOS)

# ---- timeline -------------------------------------------------------------
CUTS = [0.0, 6.24, 12.64, 19.0, 23.18, 32.18, 37.16, 43.6, 46.46]
FREEZES = [(6.78, 0.55), (8.1, 0.35), (19.02, 0.6), (42.2, 0.3)]
FLASHES = [0.0, 6.78, 19.02] + CUTS[1:]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def back(x):
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def prog(t, a, d):
    return clamp((t - a) / d)


@lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


@lru_cache(512)
def text_img(s, path, size, fill, stroke=0, sfill=None, pad=12):
    f = font(path, size)
    b = f.getbbox(s, stroke_width=stroke)
    im = Image.new("RGBA", (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im


def paste(base, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def glow(base, layer, radius=28, strength=1.6):
    sm = layer.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 4))
    sm = sm.resize((W, H), Image.BILINEAR)
    arr = np.asarray(sm).astype(np.float32)
    rgb = arr[..., :3] * (arr[..., 3:4] / 255.0) * strength
    b = np.asarray(base).astype(np.float32)
    b[..., :3] = np.minimum(255, b[..., :3] + rgb)
    out = Image.fromarray(b.astype(np.uint8), "RGBA")
    out.alpha_composite(layer)
    return out


def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


# ---- precomputed backgrounds ---------------------------------------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def make_dark_bg(seed=1):
    rnd = random.Random(seed)
    b = np.zeros((H, W, 3), np.float32) + np.array(DARK, np.float32)
    d = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    b += np.exp(-(d / 0.42) ** 2)[..., None] * np.array([6, 34, 18], np.float32)
    im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).convert("RGBA")
    # bokeh (background layer, blurred = depth of field)
    bk = new_layer(); dr = ImageDraw.Draw(bk)
    for _ in range(26):
        x, y, r = rnd.randint(-100, W + 100), rnd.randint(0, H), rnd.randint(30, 110)
        c = GREEN if rnd.random() < 0.75 else (200, 220, 200)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=c + (rnd.randint(18, 45),))
    bk = bk.filter(ImageFilter.GaussianBlur(22))
    big = Image.new("RGBA", (W + 200, H + 200), (0, 0, 0, 0))
    big.alpha_composite(im.resize((W + 200, H + 200)))
    big.alpha_composite(bk.resize((W + 200, H + 200)))
    return big


def make_light_bg():
    b = np.zeros((H, W, 3), np.float32) + np.array(BONE, np.float32)
    d = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.5) / H) ** 2)
    b -= (d ** 2 * 40)[..., None]
    im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).convert("RGBA")
    bk = new_layer(); dr = ImageDraw.Draw(bk); rnd = random.Random(5)
    for _ in range(14):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(40, 120)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=GREEN + (rnd.randint(10, 22),))
    bk = bk.filter(ImageFilter.GaussianBlur(26))
    im.alpha_composite(bk)
    return im.resize((W + 200, H + 200))


DARK_BG = make_dark_bg(1)
DARK_BG2 = make_dark_bg(7)
LIGHT_BG = make_light_bg()

VIG = (1 - 0.62 * np.clip(np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2) - 0.35, 0, 1) ** 1.6)[..., None]
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 7.5, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [np.asarray(Image.fromarray(g).resize((W, H), Image.BILINEAR))[..., None] for g in GRAIN]
# light beam mask
beam = np.clip(1 - np.abs((xx - W * 0.62) + (yy - H * 0.0) * -0.45) / 230, 0, 1) ** 2 * np.clip(1 - yy / (H * 1.1), 0, 1)
BEAM = beam[..., None].astype(np.float32)


# ---- props ----------------------------------------------------------------
def cookie(r, col=(200, 150, 90), chips=True):
    im = Image.new("RGBA", (2 * r + 4, 2 * r + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([2, 2, 2 * r + 2, 2 * r + 2], fill=col, outline=(150, 100, 55), width=max(2, r // 10))
    if chips:
        rnd = random.Random(r)
        for _ in range(5):
            a = rnd.random() * 6.28; rr = rnd.random() * r * 0.6; cr = max(2, r // 7)
            x = r + 2 + math.cos(a) * rr; y = r + 2 + math.sin(a) * rr
            d.ellipse([x - cr, y - cr, x + cr, y + cr], fill=(80, 50, 30))
    return im


def bag(w, h, body=(30, 60, 44), label="GALLETAS", window=None):
    """Generic snack bag. window = (n_visible, n_total, red_idx, red_alpha) shows cookies inside."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    crimp = max(10, h // 22)
    d.rounded_rectangle([0, crimp, w, h - crimp], radius=w // 10, fill=body)
    zig = []
    n = 14
    for i in range(n + 1):
        x = w * i / n; zig.append((x, 0 if i % 2 == 0 else crimp))
    d.polygon([(0, crimp + 6)] + zig + [(w, crimp + 6)], fill=tuple(max(0, c - 10) for c in body))
    zig2 = [(x, h - y) for x, y in zig]
    d.polygon([(0, h - crimp - 6)] + zig2 + [(w, h - crimp - 6)], fill=tuple(max(0, c - 10) for c in body))
    # highlight stripe
    d.rectangle([int(w * 0.12), crimp + 10, int(w * 0.17), h - crimp - 10], fill=(255, 255, 255, 28))
    # label band
    bh = int(h * 0.16); by = int(h * 0.16)
    d.rectangle([0, by, w, by + bh], fill=GREEN)
    t = text_img(label, BOLD, max(18, int(bh * 0.5)), WHITE)
    im.alpha_composite(t, (int(w / 2 - t.width / 2), int(by + bh / 2 - t.height / 2)))
    if window:
        nv, ntot, red_idx, ra = window
        wx0, wy0, wx1, wy1 = int(w * 0.12), int(h * 0.40), int(w * 0.88), int(h * 0.88)
        d.rounded_rectangle([wx0, wy0, wx1, wy1], radius=18, fill=(245, 240, 228, 235), outline=(255, 255, 255, 120), width=3)
        cols = 2; rows = (ntot + 1) // 2
        cw = (wx1 - wx0) / cols; ch = (wy1 - wy0) / rows
        r = int(min(cw, ch) * 0.40)
        for k in range(ntot):
            cx = wx0 + cw * (k % cols + 0.5); cy = wy0 + ch * (k // cols + 0.5)
            if k < nv:
                c = cookie(r); im.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
            if k == red_idx and ra > 0:
                c = cookie(r, col=RED, chips=False)
                a = c.getchannel("A").point(lambda v: int(v * ra)); c.putalpha(a)
                im.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
    else:
        c = cookie(int(w * 0.22)); im.alpha_composite(c, (int(w / 2 - c.width / 2), int(h * 0.60 - c.height / 2)))
    return im


def price_tag(txt="$3.99", s=1.0, col=WHITE, tcol=BLACK):
    w, h = int(330 * s), int(160 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    nose = int(55 * s)
    d.polygon([(0, h / 2), (nose, 0), (w, 0), (w, h), (nose, h)], fill=col)
    d.ellipse([nose * 0.45 - 10 * s, h / 2 - 10 * s, nose * 0.45 + 10 * s, h / 2 + 10 * s], fill=(60, 60, 60))
    t = text_img(txt, MONO, int(82 * s), tcol)
    im.alpha_composite(t, (int(nose + (w - nose) / 2 - t.width / 2), int(h / 2 - t.height / 2)))
    return im


def stamp(txt_lines, col=RED, size=70, rot=-7):
    imgs = [text_img(s, BOLD, size, col) for s in txt_lines]
    w = max(i.width for i in imgs) + 70; h = sum(i.height for i in imgs) + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w - 4, h - 4], radius=16, outline=col, width=9)
    d.rounded_rectangle([18, 18, w - 18, h - 18], radius=10, outline=col, width=3)
    y = 30
    for i in imgs:
        im.alpha_composite(i, (int(w / 2 - i.width / 2), y)); y += i.height
    # rough ink texture
    rnd = np.random.default_rng(len(txt_lines[0]))
    a = np.asarray(im.getchannel("A")).astype(np.float32)
    a *= (rnd.random(a.shape) > 0.12) * 0.9 + 0.1
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im.rotate(rot, Image.BICUBIC, expand=True)


def glass_card(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=36, fill=(255, 255, 255, 26), outline=(255, 255, 255, 90), width=3)
    d.rounded_rectangle([3, 3, w - 4, h // 2], radius=34, fill=(255, 255, 255, 10))
    return im


def roll_icon(k):  # k: 0..1 shrink
    s = 240; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    R = int(100 - 38 * k)
    d.ellipse([s / 2 - R, s / 2 - R, s / 2 + R, s / 2 + R], fill=(240, 240, 235), outline=(200, 200, 195), width=4)
    for rr in range(R - 14, 30, -14):
        d.ellipse([s / 2 - rr, s / 2 - rr, s / 2 + rr, s / 2 + rr], outline=(210, 210, 205), width=2)
    d.ellipse([s / 2 - 28, s / 2 - 28, s / 2 + 28, s / 2 + 28], fill=(150, 120, 90))
    d.ellipse([s / 2 - 16, s / 2 - 16, s / 2 + 16, s / 2 + 16], fill=(40, 40, 40))
    return im


def deterg_icon(k):
    s = 240; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 50, 180, 225], radius=24, fill=(40, 110, 200))
    d.rectangle([95, 22, 145, 52], fill=(230, 230, 230))
    d.rounded_rectangle([75, 110, 165, 175], radius=10, fill=WHITE)
    lvl = 1 - 0.45 * k
    top = 220 - 160 * lvl
    d.rectangle([64, top, 176, 220], fill=(90, 170, 255, 150))
    n = 6 - int(round(3 * k))
    for i in range(6):
        c = (120, 200, 255) if i < n else RED
        d.ellipse([12, 40 + i * 32, 34, 62 + i * 32], fill=c if i < n else c + (int(200 * (1 - k * 0.6)),))
    return im


def juice_icon(k):
    s = 240; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bw = int(110 - 46 * k)
    d.rectangle([s / 2 - 18, 20, s / 2 + 18, 46], fill=(240, 180, 40))
    d.polygon([(s / 2 - 18, 46), (s / 2 + 18, 46), (s / 2 + bw / 2, 90), (s / 2 - bw / 2, 90)], fill=(255, 200, 120, 220))
    d.rounded_rectangle([s / 2 - bw / 2, 88, s / 2 + bw / 2, 228], radius=18, fill=(255, 160, 40, 230), outline=(255, 230, 190), width=3)
    d.rectangle([s / 2 - bw / 2 + 6, 130, s / 2 + bw / 2 - 6, 170], fill=(255, 255, 255, 210))
    return im


def eye_icon(open_=True, col=GREEN):
    im = Image.new("RGBA", (200, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if open_:
        d.ellipse([10, 15, 190, 105], outline=col, width=10)
        d.ellipse([70, 30, 130, 90], fill=col)
    else:
        d.arc([10, -30, 190, 80], 20, 160, fill=col, width=10)
        for x in (50, 100, 150):
            d.line([x, 78, x - 6 + (x - 100) * 0.2, 100], fill=col, width=8)
    return im


def comment_icon(t):
    im = Image.new("RGBA", (300, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 290, 190], radius=50, fill=GREEN)
    d.polygon([(70, 180), (60, 250), (140, 185)], fill=GREEN)
    for i in range(3):
        ph = (t * 3 - i * 0.25) % 1.0
        yo = -18 * max(0, math.sin(ph * math.pi)) if ph < 0.5 else 0
        x = 90 + i * 60
        d.ellipse([x - 18, 100 + yo - 18, x + 18, 100 + yo + 18], fill=WHITE)
    return im


def magnifier(content, r=170):
    im = Image.new("RGBA", (2 * r + 200, 2 * r + 200), (0, 0, 0, 0))
    mask = Image.new("L", (2 * r, 2 * r), 0); ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    c = content.resize((2 * r, 2 * r), Image.BICUBIC).convert("RGBA"); c.putalpha(mask)
    im.alpha_composite(c, (10, 10))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, 2 * r + 16, 2 * r + 16], outline=(40, 40, 40), width=16)
    d.arc([40, 40, 2 * r - 20, 2 * r - 20], 200, 250, fill=(255, 255, 255), width=8)
    a = math.radians(45); x0 = 10 + r + math.cos(a) * (r + 6); y0 = 10 + r + math.sin(a) * (r + 6)
    d.line([x0, y0, x0 + 150 * math.cos(a), y0 + 150 * math.sin(a)], fill=(40, 40, 40), width=34)
    return im


# ---- scenes ---------------------------------------------------------------
def bg_layer(base_bg, cam):
    ox, oy = 100 + cam[0] * 0.35, 100 + cam[1] * 0.35
    return base_bg.crop((int(ox), int(oy), int(ox) + W, int(oy) + H))


def scene_hook(t, cam):
    img = bg_layer(DARK_BG, cam)
    L = new_layer(); G = new_layer()
    k = ease(prog(t, 2.54, 2.6))  # shrink
    s = 1.0 - 0.24 * k
    bx, by = W / 2 + cam[0], 1080 + cam[1]
    b = bag(520, 760)
    appear = eout(prog(t, 0.0, 0.5))
    paste(L, b, bx, by - 30 * (1 - appear), scale=s * (0.9 + 0.1 * appear), alpha=appear)
    if k > 0:
        ow = int(520 * s) + 30; oh = int(760 * s) + 30
        dr = ImageDraw.Draw(G)
        dr.rounded_rectangle([bx - ow / 2, by - oh / 2, bx + ow / 2, by + oh / 2], radius=50, outline=RED + (int(255 * k),), width=10)
        # ghost of original size
        dr2 = ImageDraw.Draw(L)
        gw, gh = 520 + 10, 760 + 10
        if k > 0.05:
            for i in range(0, int(gw), 40):
                dr2.line([bx - gw / 2 + i, by - gh / 2, bx - gw / 2 + i + 20, by - gh / 2], fill=GREY + (int(160 * k),), width=4)
                dr2.line([bx - gw / 2 + i, by + gh / 2, bx - gw / 2 + i + 20, by + gh / 2], fill=GREY + (int(160 * k),), width=4)
            for i in range(0, int(gh), 40):
                dr2.line([bx - gw / 2, by - gh / 2 + i, bx - gw / 2, by - gh / 2 + i + 20], fill=GREY + (int(160 * k),), width=4)
                dr2.line([bx + gw / 2, by - gh / 2 + i, bx + gw / 2, by - gh / 2 + i + 20], fill=GREY + (int(160 * k),), width=4)
    # fixed price tag (does not change)
    tag = price_tag("$3.99", 1.1)
    paste(L, tag, W / 2 + 250 + cam[0] * 1.3, 640 + cam[1] * 1.3, rot=-12, alpha=eout(prog(t, 0.3, 0.4)))
    if t > 4.2:
        lab = text_img("EL PRECIO NO CAMBIA", BOLD, 50, WHITE, 3, (0, 0, 0))
        paste(L, lab, W / 2, 1600 + cam[1], alpha=eout(prog(t, 4.2, 0.3)))
    img.alpha_composite(L)
    return glow(img, G, 36, 2.0) if k > 0 else img


def scene_trap(t, cam):
    img = bg_layer(DARK_BG2, cam)
    L = new_layer(); G = new_layer()
    if t < 6.78:
        lab = text_img("SE LLAMA...", BOLD, 80, GREY)
        paste(L, lab, W / 2 + cam[0], 820 + cam[1], alpha=eout(prog(t, 6.24, 0.2)))
    else:
        p = eout(prog(t, 6.78, 0.18))
        word = text_img("REDUFLACIÓN", BOLD, 128, RED)
        paste(G, word, W / 2 + cam[0], 700 + cam[1], scale=1.35 - 0.35 * p, alpha=p)
    if t >= 8.1:
        p = prog(t, 8.1, 0.22)
        st = stamp(["MISMO PRECIO,", "MENOS PRODUCTO"], RED, 66)
        paste(G, st, W / 2 + cam[0] * 1.2, 930 + cam[1] * 1.2, scale=2.2 - 1.2 * eout(p), alpha=clamp(p * 3))
    if t >= 9.3:
        a = eout(prog(t, 9.3, 0.4))
        bx, by = W / 2 + cam[0], 1430 + cam[1]
        bw, bh = 420, 520
        dr = ImageDraw.Draw(L)
        lvl = 1.0 - 0.32 * ease(prog(t, 11.3, 0.9))
        x0, y0, x1, y1 = bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2
        dr.rounded_rectangle([x0, y0, x1, y1], radius=40, outline=(255, 255, 255, int(200 * a)), width=6)
        fy = y1 - (bh - 20) * lvl
        dr.rounded_rectangle([x0 + 12, fy, x1 - 12, y1 - 12], radius=28, fill=GREEN + (int(220 * a),))
        if lvl < 0.99:
            dg = ImageDraw.Draw(G)
            dg.rectangle([x0 + 12, y0 + 12, x1 - 12, fy - 4], fill=RED + (int(70 * a),))
            lab = text_img("AIRE", BOLD, 54, RED)
            paste(G, lab, bx, (y0 + fy) / 2, alpha=clamp((1 - lvl) * 6))
        lab = text_img("PRODUCTO", BOLD, 44, WHITE)
        paste(L, lab, bx, (fy + y1) / 2, alpha=a)
        tag = price_tag("$3.99", 0.8)
        paste(L, tag, x1 + 80, y0 + 20, rot=-14, alpha=a)
    img.alpha_composite(L)
    return glow(img, G, 40, 2.2)


def scene_example(t, cam):
    img = bg_layer(DARK_BG, cam)
    L = new_layer(); G = new_layer()
    p = eout(prog(t, 12.7, 0.45))
    lost = prog(t, 16.0, 0.9)  # cookie disappears
    nv_r = 10 if lost < 0.5 else 9
    ra = 0 if t < 15.76 else (clamp((t - 15.76) / 0.2) if lost < 0.5 else 1 - clamp((lost - 0.5) * 2))
    bL = bag(400, 640, label="GALLETAS", window=(10, 10, -1, 0))
    bR = bag(400, 640, label="GALLETAS", window=(nv_r, 10, 9, ra))
    yb = 1060
    paste(L, bL, 290 - 500 * (1 - p) + cam[0], yb + cam[1], alpha=p)
    if t >= 15.4:
        rs = 1.0 - 0.06 * ease(prog(t, 15.6, 0.5))
    else:
        rs = 1.0
    paste(L, bR, 790 + 500 * (1 - p) + cam[0], yb + cam[1], scale=rs, alpha=p)
    if ra > 0:
        dg = ImageDraw.Draw(G)
        dg.rounded_rectangle([790 - 215 + cam[0], yb - 340 + cam[1], 790 + 215 + cam[0], yb + 340 + cam[1]], radius=44, outline=RED + (int(255 * min(1, ra + 0.3)),), width=8)
    # weights
    if t >= 14.08:
        w1 = text_img("300 g", MONO, 96, WHITE)
        paste(L, w1, 290 + cam[0], 1480 + cam[1], scale=back(prog(t, 14.08, 0.3)))
    if t >= 15.76:
        w2 = text_img("270 g", MONO, 96, RED)
        paste(G, w2, 790 + cam[0], 1480 + cam[1], scale=back(prog(t, 15.76, 0.3)))
    if t >= 14.4:
        c1 = text_img("10 GALLETAS", MONO, 40, GREY)
        paste(L, c1, 290 + cam[0], 1575 + cam[1], alpha=eout(prog(t, 14.4, 0.3)))
    if t >= 16.1:
        c2 = text_img("9 GALLETAS" if lost >= 0.5 else "10 GALLETAS", MONO, 40, RED)
        paste(G, c2, 790 + cam[0], 1575 + cam[1], alpha=eout(prog(t, 16.1, 0.3)))
    # same price tags
    pa = eout(prog(t, 16.98, 0.3))
    if pa > 0:
        for x in (290, 790):
            paste(L, price_tag("$3.99", 0.9), x + cam[0] * 1.3, 640 + cam[1] * 1.3, rot=-6, scale=0.8 + 0.2 * back(prog(t, 16.98, 0.3)), alpha=pa)
        eq = text_img("=", MONO, 120, GREEN)
        paste(L, eq, 540 + cam[0] * 1.3, 640 + cam[1] * 1.3, alpha=pa)
    if t >= 18.1:
        lab = text_img("MISMA BOLSA", BOLD, 56, WHITE, 3, (0, 0, 0))
        paste(L, lab, 540 + cam[0], 1700 + cam[1], alpha=eout(prog(t, 18.1, 0.25)))
    img.alpha_composite(L)
    return glow(img, G, 30, 2.0)


def scene_figure(t, cam):
    img = bg_layer(DARK_BG2, cam)
    L = new_layer(); G = new_layer()
    m = ease(prog(t, 19.9, 0.4))
    fz = text_img("TÚ NO NOTAS", BOLD, 112, WHITE, 4, (0, 0, 0))
    fz2 = text_img("NADA", BOLD, 150, RED)
    sc = (1.0 - 0.38 * m) * (1.15 - 0.15 * eout(prog(t, 19.02, 0.15)))
    yA = 820 - 270 * m; yB = 980 - 330 * m
    paste(L, fz, W / 2 + cam[0], yA + cam[1], scale=sc, alpha=eout(prog(t, 19.0, 0.1)))
    paste(G, fz2, W / 2 + cam[0], yB + cam[1], scale=sc, alpha=eout(prog(t, 19.3, 0.12)))
    if t >= 20.0:
        a = eout(prog(t, 20.0, 0.3))
        lab = text_img("PRECIO REAL:", MONO, 84, WHITE)
        paste(L, lab, W / 2 + cam[0], 980 + cam[1], alpha=a)
        v = int(round(11 * ease(prog(t, 20.6, 1.8))))
        num = text_img(f"+{v:02d}%", MONO, 230, RED)
        paste(G, num, W / 2 - 70 + cam[0] * 1.2, 1220 + cam[1] * 1.2, alpha=a)
        # red rising arrow
        ap = ease(prog(t, 20.6, 1.8))
        dg = ImageDraw.Draw(G)
        ax = 900 + cam[0] * 1.2; ay0 = 1360 + cam[1] * 1.2; ay1 = ay0 - 300 * ap
        if ap > 0.02:
            dg.line([ax, ay0, ax, ay1 + 30], fill=RED + (255,), width=26)
            dg.polygon([(ax - 50, ay1 + 40), (ax + 50, ay1 + 40), (ax, ay1 - 40)], fill=RED + (255,))
        note = text_img("300 g → 270 g  =  +11% por gramo", BOLD, 40, GREY)
        paste(L, note, W / 2 + cam[0], 1450 + cam[1], alpha=eout(prog(t, 22.36, 0.3)))
    img.alpha_composite(L)
    return glow(img, G, 34, 2.2)


CARDS = [(24.74, "PAPEL DE BAÑO", "MENOS HOJAS", roll_icon, 0),
         (27.06, "DETERGENTE", "MENOS LAVADAS", deterg_icon, 1),
         (28.88, "JUGO", "BOTELLA MÁS FLACA", juice_icon, 2)]


def scene_more(t, cam):
    img = bg_layer(DARK_BG, cam)
    L = new_layer(); G = new_layer()
    # intro: "no son solo las galletas" – cookie bag slides away
    if t < 25.0:
        p = ease(prog(t, 23.7, 1.0))
        paste(L, bag(380, 560), W / 2 - 900 * p + cam[0], 1080 + cam[1], rot=12 * p, alpha=1 - p * 0.6)
        q = text_img("+ PRODUCTOS", BOLD, 70, GREEN)
        paste(L, q, W / 2 + cam[0], 1500 + cam[1], alpha=eout(prog(t, 23.4, 0.3)) * (1 - p))
    card = glass_card(900, 330)
    for i, (t0, title, sub, icon, idx) in enumerate(CARDS):
        if t < t0 - 0.05:
            continue
        p = eout(prog(t, t0 - 0.05, 0.3))
        cy = 700 + idx * 380
        cx = W / 2 + 1100 * (1 - p) + cam[0] * (1 + 0.15 * idx)
        cy += cam[1] * (1 + 0.15 * idx)
        paste(L, card, cx, cy)
        k = ease(prog(t, t0 + 0.6, 1.3))
        ic = icon(k)
        paste(L, ic, cx - 300, cy, scale=1.05)
        tt = text_img(title, BOLD, 50, WHITE)
        paste(L, tt, cx + 120, cy - 50)
        st = text_img(sub, BOLD, 48 if len(sub) < 14 else 40, RED)
        paste(G, st, cx + 120, cy + 45, alpha=clamp(k * 2.5))
        if idx == 0:
            # arrows inward
            pass
    img.alpha_composite(L)
    return glow(img, G, 26, 2.0)


def scene_trick(t, cam):
    img = bg_layer(DARK_BG2, cam)
    L = new_layer(); G = new_layer()
    a = eout(prog(t, 32.3, 0.3))
    ttl = text_img("LAS EMPRESAS LO SABEN", BOLD, 62, WHITE, 3, (0, 0, 0))
    paste(L, ttl, W / 2 + cam[0], 600 + cam[1], alpha=a)
    if t >= 33.9:
        p = back(prog(t, 33.9, 0.35))
        paste(L, text_img("LO QUE TÚ MIRAS", BOLD, 44, GREY), W / 2 + cam[0], 820 + cam[1], alpha=clamp(p))
        paste(G, eye_icon(True, GREEN), W / 2 - 330 + cam[0] * 1.2, 960 + cam[1] * 1.2, scale=p)
        paste(G, text_img("PRECIO", BOLD, 130, GREEN), W / 2 + 120 + cam[0] * 1.2, 960 + cam[1] * 1.2, scale=p)
    if t >= 35.2:
        p = back(prog(t, 35.2, 0.35))
        paste(L, text_img("LO QUE CASI NADIE MIRA", BOLD, 44, GREY), W / 2 + cam[0], 1220 + cam[1], alpha=clamp(p))
    if t >= 36.14:
        p = back(prog(t, 36.14, 0.35))
        paste(G, eye_icon(False, RED), W / 2 - 260 + cam[0] * 1.2, 1370 + cam[1] * 1.2, scale=p)
        paste(G, text_img("PESO", BOLD, 130, RED), W / 2 + 110 + cam[0] * 1.2, 1370 + cam[1] * 1.2, scale=p)
    img.alpha_composite(L)
    return glow(img, G, 30, 1.8)


def shelf_label(hl):
    w, h = 900, 520
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=24, fill=WHITE, outline=(205, 205, 200), width=4)
    d.rectangle([0, 0, w, 90], fill=BLACK)
    im.alpha_composite(text_img("GALLETAS  ·  270 g", BOLD, 46, WHITE), (36, 14))
    im.alpha_composite(text_img("PRECIO", BOLD, 34, GREY), (36, 120))
    im.alpha_composite(text_img("$3.99", MONO, 128, BLACK), (24, 175))
    bx0, by0, bx1, by1 = 470, 140, 870, 470
    fill = tuple(int(245 + (c - 245) * hl) for c in GREEN) if hl > 0 else (240, 240, 236)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=20, fill=fill, outline=GREEN if hl > 0 else (210, 210, 205), width=6)
    tc = WHITE if hl > 0.5 else BLACK
    t1 = text_img("PRECIO POR ONZA", BOLD, 34, tc)
    im.alpha_composite(t1, (int((bx0 + bx1) / 2 - t1.width / 2), by0 + 30))
    t2 = text_img("$0.42", MONO, 120, tc)
    im.alpha_composite(t2, (int((bx0 + bx1) / 2 - t2.width / 2), by0 + 110))
    im.alpha_composite(text_img("COD 000123", MONO, 26, GREY), (36, 450))
    return im


def scene_tip(t, cam):
    img = bg_layer(LIGHT_BG, cam)
    L = new_layer(); G = new_layer()
    # shelf
    d = ImageDraw.Draw(L)
    sy = 860 + cam[1]
    d.rectangle([0, sy, W, sy + 40], fill=(205, 200, 190))
    for i in range(4):
        paste(L, bag(190, 290, body=(40, 80, 60) if i % 2 else (60, 60, 64), label="···"), 150 + i * 260 + cam[0] * 0.7, sy - 150 + cam[1] * 0.0, alpha=eout(prog(t, 37.3 + i * 0.1, 0.3)))
    hl = ease(prog(t, 40.18, 0.4))
    lab = shelf_label(hl)
    lx, ly = W / 2 + cam[0], 1230 + cam[1]
    paste(L, lab, lx, ly, scale=0.9 + 0.1 * eout(prog(t, 38.84, 0.4)), alpha=eout(prog(t, 38.84, 0.3)))
    if hl > 0:
        dg = ImageDraw.Draw(G)
        dg.rounded_rectangle([lx - 450 + 470 - 8, ly - 260 + 140 - 8, lx - 450 + 870 + 8, ly - 260 + 470 + 8], radius=26, outline=GREEN + (int(255 * hl),), width=8)
    # magnifier
    if t >= 39.6:
        mp = ease(prog(t, 39.6, 0.8))
        tx = lx - 450 + 670; ty = ly - 260 + 305
        mx = tx + 500 * (1 - mp) + 10 * math.sin(t * 2); my = ty + 300 * (1 - mp) + 8 * math.cos(t * 2.3)
        cr = 200
        ox, oy = mx - tx, my - ty
        src = lab.crop((int(670 - cr + ox), int(305 - cr + oy), int(670 + cr + ox), int(305 + cr + oy)))
        bgc = Image.new("RGBA", src.size, BONE + (255,)); bgc.alpha_composite(src)
        paste(L, magnifier(bgc, 260), mx + 90, my + 90)
    if t >= 41.96:
        p = prog(t, 42.2, 0.22)
        st = stamp(["ESE NÚMERO", "NO MIENTE"], GREEN, 64, rot=6)
        paste(L, st, W / 2 + cam[0] * 1.2, 1640 + cam[1] * 1.2, scale=2.0 - 1.0 * eout(p), alpha=clamp(p * 3))
    img.alpha_composite(L)
    return glow(img, G, 22, 0.6)


def scene_question(t, cam):
    img = bg_layer(DARK_BG, cam)
    L = new_layer(); G = new_layer()
    lines = ["¿QUÉ PRODUCTO", "TE ENCOGIERON?"]
    for i, s in enumerate(lines):
        p = back(prog(t, 43.65 + i * 0.25, 0.35))
        paste(G, text_img(s, BOLD, 92, GREEN), W / 2 + cam[0], 820 + i * 140 + cam[1], scale=p)
    p = back(prog(t, 44.4, 0.4))
    bob = 14 * math.sin(t * 5)
    paste(L, comment_icon(t), W / 2 + cam[0] * 1.3, 1300 + bob + cam[1] * 1.3, scale=p)
    if t >= 45.16:
        paste(L, text_img("TE LEO EN LOS COMENTARIOS", BOLD, 48, WHITE), W / 2 + cam[0], 1560 + cam[1], alpha=eout(prog(t, 45.16, 0.3)))
    img.alpha_composite(L)
    return glow(img, G, 30, 1.2)


def scene_close(t, cam):
    img = bg_layer(DARK_BG2, cam)
    L = new_layer(); G = new_layer()
    p = back(prog(t, 46.5, 0.5))
    lg = LOGO.resize((460, 460), Image.LANCZOS)
    paste(L, lg, W / 2 + cam[0], 950 + cam[1], scale=p)
    dg = ImageDraw.Draw(G)
    r = 250 * p
    dg.ellipse([W / 2 - r + cam[0], 950 - r + cam[1], W / 2 + r + cam[0], 950 + r + cam[1]], outline=GREEN + (160,), width=6)
    paste(L, text_img("DINERO SIN FILTRO", BOLD, 76, WHITE), W / 2 + cam[0], 1300 + cam[1], alpha=eout(prog(t, 47.0, 0.4)))
    paste(L, text_img("ENTIENDE TU DINERO", MONO, 40, GREEN), W / 2 + cam[0], 1400 + cam[1], alpha=eout(prog(t, 48.0, 0.4)))
    img.alpha_composite(L)
    img = glow(img, G, 30, 1.4)
    return img


SCENES = [scene_hook, scene_trap, scene_example, scene_figure, scene_more, scene_trick, scene_tip, scene_question, scene_close]
LIGHT_SCENES = {6}

# ---- subtitles ------------------------------------------------------------
GREEN_W = {"favorito", "igual", "galletas", "300", "270", "precio", "onza", "unidad", "número", "encogido", "comentarios", "dinero", "sin", "filtro", "súper", "etiqueta", "entiendes", "sígueme", "mismo", "misma"}
RED_W = {"robando", "reduflación", "menos", "nada", "10%", "caro", "flaca", "peso", "controlándote", "subirte", "aire"}


def strip(w):
    return w.lower().strip("¿?.,!…")


@lru_cache(256)
def sub_img(words, light):
    f = font(BOLD, 74)
    parts = []
    for w in words:
        k = strip(w)
        col = RED if k in RED_W else GREEN if k in GREEN_W else WHITE
        parts.append((w.upper(), col))
    # layout: wrap to max width
    maxw = 1010; lines = [[]]; cur = 0; sp = f.getlength(" ")
    for s, c in parts:
        wl = f.getlength(s)
        if lines[-1] and cur + sp + wl > maxw:
            lines.append([]); cur = 0
        lines[-1].append((s, c, wl)); cur += (sp if cur else 0) + wl
    lh = 92
    im = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for li, ln in enumerate(lines):
        tw = sum(x[2] for x in ln) + sp * (len(ln) - 1); x = (W - tw) / 2
        for s, c, wl in ln:
            d.text((x, 20 + li * lh), s, font=f, fill=c, stroke_width=9, stroke_fill=(0, 0, 0))
            x += wl + sp
    sh = im.copy().filter(ImageFilter.GaussianBlur(10))
    a = sh.getchannel("A").point(lambda v: int(v * 0.6)); blk = Image.new("RGBA", im.size, (0, 0, 0, 255)); blk.putalpha(a)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(blk); out.alpha_composite(im)
    return out


def draw_subs(img, t, light):
    for s in SUBS:
        if s["start"] - 0.02 <= t < s["end"]:
            im = sub_img(tuple(s["words"]), light)
            p = prog(t, s["start"] - 0.02, 0.12)
            sc = 1.12 - 0.12 * eout(p)
            paste(img, im, W / 2, 330 + im.height / 2 - 60, scale=sc, alpha=clamp(p * 2.5))
            break


# ---- camera / post --------------------------------------------------------
def cam_time(t):
    tt = t
    for a, d in FREEZES:
        if t >= a + d:
            tt -= d
        elif t >= a:
            tt -= (t - a)
    return tt


def frame(i):
    t = i / FPS
    si = max(k for k in range(len(CUTS)) if t >= CUTS[k])
    tc = cam_time(t)
    cam = (26 * math.sin(tc * 0.55) + 12 * math.sin(tc * 1.3), 18 * math.sin(tc * 0.42 + 1.0))
    # impact shake
    for a, d in FREEZES:
        if a <= t < a + 0.18:
            s = (1 - (t - a) / 0.18) * 14
            cam = (cam[0] + s * math.sin(t * 90), cam[1] + s * math.cos(t * 77))
    img = SCENES[si](t, cam)
    light = si in LIGHT_SCENES
    # slow push-in zoom per scene
    z = 1.0 + 0.05 * clamp((tc - cam_time(CUTS[si])) / 6.0)
    if si == 0:
        z += 0.10 * ease(prog(t, 2.54, 3.2))
    if z > 1.001:
        cw, ch = W / z, H / z
        img = img.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BICUBIC)
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    if not light:
        # light beam + green leak
        arr += BEAM * np.array([30, 60, 40], np.float32) * (0.75 + 0.25 * math.sin(t * 0.8))
        lx = W * (0.5 + 0.6 * math.sin(t * 0.23 + si)); ly = H * (0.25 + 0.5 * (0.5 + 0.5 * math.sin(t * 0.17 + si * 2)))
        leak = np.exp(-(((xx[::4, ::4] - lx) / 520) ** 2 + ((yy[::4, ::4] - ly) / 700) ** 2))
        leak = np.asarray(Image.fromarray((leak * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
        arr += leak * np.array([10, 52, 26], np.float32)
        arr *= VIG
    else:
        arr *= (0.55 + 0.45 * VIG)
    arr += GRAIN[i % len(GRAIN)] * (0.6 if light else 1.0)
    # flashes
    for f in FLASHES:
        if f <= t < f + 0.16:
            arr = arr + (255 - arr) * (1 - (t - f) / 0.16) * 0.85
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # swipe band at cuts
    for c in CUTS[1:]:
        if c - 0.12 <= t < c + 0.14:
            p = (t - (c - 0.12)) / 0.26
            x = -500 + p * (W + 1000)
            band = new_layer(); d = ImageDraw.Draw(band)
            d.polygon([(x - 160, 0), (x + 220, 0), (x + 20, H), (x - 360, H)], fill=GREEN + (230,))
            d.polygon([(x + 240, 0), (x + 280, 0), (x + 80, H), (x + 40, H)], fill=WHITE + (200,))
            img.alpha_composite(band)
    # HUD: progress bar, subs, logo
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=(0, 0, 0, 160) if not light else (210, 210, 205, 255))
    d.rectangle([0, 0, int(W * t / DUR), 14], fill=GREEN)
    draw_subs(img, t, light)
    img.alpha_composite(LOGO_S, (44, H - 44 - 112))
    return img.convert("RGB")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        for tt in sys.argv[2:]:
            frame(int(float(tt) * FPS)).save(os.path.join(BASE, "stills", f"s_{tt}.png"))
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for i in range(a, b):
            p.stdin.write(frame(i).tobytes())
        p.stdin.close(); p.wait()
