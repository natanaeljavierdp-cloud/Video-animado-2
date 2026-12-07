# Dinero Sin Filtro — prueba de estilo (10 s, 1080x1920, 30 fps). 100% 2D: Pillow + numpy + ffmpeg.
import math, json, subprocess, sys, os
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS, DUR = 1080, 1920, 30, 10.0
N = int(DUR * FPS)
BLACK = (10, 10, 10); GREEN = (31, 163, 91); RED = (217, 59, 48); BONE = (247, 245, 240); GRAY = (138, 138, 138)
FD = "/usr/share/fonts/opentype/inter/"; FM = "/usr/share/fonts/truetype/jetbrains-mono/"
_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        path = {"light": FD + "Inter-Light.otf", "med": FD + "Inter-Medium.otf", "semi": FD + "Inter-SemiBold.otf",
                "bold": FD + "InterDisplay-Bold.otf", "xbold": FD + "InterDisplay-ExtraBold.otf",
                "mono": FM + "JetBrainsMono-Bold.ttf", "monom": FM + "JetBrainsMono-Medium.ttf"}[name]
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------------- utilidades ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x): x = clamp(x); return x ** 3
def prog(t, a, b): return clamp((t - a) / (b - a))
def lerp(a, b, x): return a + (b - a) * x

def fast_blur(img, r, down=4):
    w, h = img.size
    s = img.resize((max(1, w // down), max(1, h // down)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(0.5, r / down)))
    return s.resize((w, h), Image.BILINEAR)

def with_alpha(img, a):
    if a >= 0.999: return img
    im = img.copy(); al = im.getchannel("A").point(lambda v: int(v * a)); im.putalpha(al); return im

def paste_over(base, layer, xy, alpha=1.0):
    if alpha <= 0.002: return
    layer = with_alpha(layer, alpha)
    x, y = int(round(xy[0])), int(round(xy[1]))
    # recorte a los límites
    lx0, ly0 = max(0, -x), max(0, -y)
    lx1, ly1 = min(layer.width, base.width - x), min(layer.height, base.height - y)
    if lx1 <= lx0 or ly1 <= ly0: return
    base.alpha_composite(layer.crop((lx0, ly0, lx1, ly1)), (x + lx0, y + ly0))

def add_light(base_rgba, layer_rgba, gain=1.0):
    """mezcla aditiva de una capa de luz"""
    a = np.asarray(layer_rgba, dtype=np.float32)
    b = np.asarray(base_rgba, dtype=np.float32).copy()
    b[..., :3] += a[..., :3] * (a[..., 3:4] / 255.0) * gain
    return Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), "RGBA")

def camera(img, zoom, rot_deg, dx=0.0, dy=0.0, fill=BLACK):
    th = math.radians(rot_deg); c, s = math.cos(th), math.sin(th)
    cx, cy = W / 2, H / 2
    a, b = c / zoom, s / zoom; d, e = -s / zoom, c / zoom
    cc = cx - a * (cx + dx) - b * (cy + dy); f = cy - d * (cx + dx) - e * (cy + dy)
    return img.transform((W, H), Image.AFFINE, (a, b, cc, d, e, f), resample=Image.BICUBIC, fillcolor=fill + (255,))

def radial(cx, cy, r, w=W, h=H):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / (r * r)))

def tracked(text, fnt, fill, spacing):
    w = int(sum(fnt.getlength(ch) for ch in text) + spacing * (len(text) - 1)) + 4
    asc, desc = fnt.getmetrics()
    im = Image.new("RGBA", (max(w, 1), asc + desc + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 0
    for ch in text:
        d.text((x, 0), ch, font=fnt, fill=fill); x += fnt.getlength(ch) + spacing
    return im

# ---------------- recursos precalculados (por proceso) ----------------
R = {}
def res():
    if R: return R
    # fondo oscuro con brillo verde desde abajo y esquinas
    g = 0.55 * radial(W / 2, H + 150, 820) + 0.22 * radial(0, 0, 520) + 0.22 * radial(W, 0, 520) \
        + 0.28 * radial(0, H, 560) + 0.28 * radial(W, H, 560)
    R["glow"] = g.astype(np.float32)
    base = np.zeros((H, W, 3), np.float32) + np.array(BLACK, np.float32)
    R["dark_base"] = base
    # viñeta
    v = radial(W / 2, H / 2, 1250)
    R["vig_dark"] = Image.fromarray((np.clip(150 + 105 * v, 0, 255)).astype(np.uint8)).convert("RGB")
    R["vig_light"] = Image.fromarray((np.clip(222 + 33 * v, 0, 255)).astype(np.uint8)).convert("RGB")
    # palabra gigante "Interés"
    f = font("bold", 720); wd = int(f.getlength("Interés")) + 200
    im = Image.new("RGBA", (wd, 1000), (0, 0, 0, 0)); ImageDraw.Draw(im).text((100, 80), "Interés", font=f, fill=BONE + (255,))
    R["big_interes"] = with_alpha(im.filter(ImageFilter.GaussianBlur(22)), 0.10)
    f = font("bold", 720); wd = int(f.getlength("Ahorro")) + 200
    im = Image.new("RGBA", (wd, 1000), (0, 0, 0, 0)); ImageDraw.Draw(im).text((100, 80), "Ahorro", font=f, fill=(200, 197, 190, 255))
    R["big_ahorro"] = with_alpha(im.filter(ImageFilter.GaussianBlur(26)), 0.42)
    # logos
    lw = Image.open("logo_dinero_sin_filtro.png").resize((112, 112), Image.LANCZOS)
    ring = Image.new("RGBA", (112, 112), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([0, 0, 111, 111], outline=(255, 255, 255, 38), width=2)  # borde sutil para separarlo del fondo oscuro
    lw = Image.alpha_composite(lw, ring); ld = lw
    R["logo_w"], R["logo_d"] = lw, ld
    # partículas bokeh
    rng = np.random.default_rng(3)
    R["bokeh"] = [(rng.uniform(-200, W + 200), rng.uniform(-200, H + 200), rng.uniform(0.2, 1.0), rng.uniform(0, 6.28),
                   GREEN if rng.random() < 0.65 else (200, 205, 200)) for _ in range(46)]
    # siluetas oscuras (escena blanca)
    sil = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sil)
    for (x, s) in [(330, 1.0), (520, 1.25), (700, 0.95), (880, 1.15), (1040, 1.05), (210, 0.85), (620, 0.8)]:
        top = 1580 - 120 * s
        d.ellipse([x - 58 * s, top - 125 * s, x + 58 * s, top - 5 * s], fill=(20, 20, 20, 255))
        d.rounded_rectangle([x - 135 * s, top + 10 * s, x + 135 * s, H + 300], radius=int(110 * s), fill=(20, 20, 20, 255))
    sil = sil.filter(ImageFilter.GaussianBlur(26))
    fade = np.ones((H, W), np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None]
    fade *= np.clip((1860 - yy) / 260, 0, 1)  # se aclara abajo (logo y esquinas legibles)
    xx = np.arange(W, dtype=np.float32)[None, :]
    fade *= np.clip(0.25 + (xx - 120) / 420, 0, 1)
    a = np.asarray(sil.getchannel("A"), np.float32) * fade * 0.34
    sil.putalpha(Image.fromarray(a.astype(np.uint8)))
    R["sil"] = sil
    # ruido fino
    nr = np.random.default_rng(11)
    R["noise"] = [nr.normal(0, 1.6, (H, W, 1)).astype(np.float32) for _ in range(6)]
    # tarjeta base
    R["card"] = {}
    return R

# ---------------- texto animado palabra por palabra ----------------
PAD = 60
def build_line(words, fnt, cx, baseline, fill_fn, stroke=0, stroke_col=None, glow=None):
    full = " ".join(words); total = fnt.getlength(full); x0 = cx - total / 2
    asc, desc = fnt.getmetrics(); out = []
    for i, wd in enumerate(words):
        pre = " ".join(words[:i]) + (" " if i else "")
        wx = x0 + fnt.getlength(pre); ww = int(fnt.getlength(wd)) + 2 * PAD
        hh = asc + desc + 2 * PAD
        mask = Image.new("L", (ww, hh), 0); ImageDraw.Draw(mask).text((PAD, PAD + asc), wd, font=fnt, fill=255, anchor="ls")
        # color por coordenada global
        xs = np.arange(ww, dtype=np.float32) + wx - PAD
        col = fill_fn(xs)  # (ww,3)
        rgb = np.broadcast_to(col[None, :, :], (hh, ww, 3)).astype(np.uint8)
        im = Image.fromarray(np.dstack([rgb, np.asarray(mask)]), "RGBA")
        if stroke:
            sm = Image.new("L", (ww, hh), 0)
            ImageDraw.Draw(sm).text((PAD, PAD + asc), wd, font=fnt, fill=255, anchor="ls", stroke_width=stroke, stroke_fill=255)
            st = Image.new("RGBA", (ww, hh), stroke_col + (0,)); st.putalpha(sm)
            st.alpha_composite(im); im = st
        gl = None
        if glow is not None:
            gl = with_alpha(im.filter(ImageFilter.GaussianBlur(glow[0])), glow[1])
        out.append(dict(img=im, glow=gl, x=wx - PAD, y=baseline - asc - PAD, w=fnt.getlength(wd)))
    return out, (x0, x0 + total)

def draw_words(canvas, words, times, t, dur=0.55, blur0=18, dy0=38):
    for wd, t0 in zip(words, times):
        p = ease_out(prog(t, t0, t0 + dur))
        if p <= 0: continue
        b = (1 - p) * blur0; dy = (1 - p) * dy0
        im = wd["img"]
        if b > 0.4: im = im.filter(ImageFilter.GaussianBlur(b))
        if wd["glow"] is not None: paste_over(canvas, wd["glow"], (wd["x"], wd["y"] + dy), p)
        paste_over(canvas, im, (wd["x"], wd["y"] + dy), min(1, p * 1.25))

def guides(canvas, t, t0, y_top, y_bot, col, x_l=70, x_r=W - 70, alpha=1.0):
    p = ease_io(prog(t, t0, t0 + 0.8))
    if p <= 0: return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    a = int(col[3] * alpha); c = col[:3] + (a,)
    half = (W / 2 - 20) * p
    for y in (y_top, y_bot):
        d.line([(W / 2 - half, y), (W / 2 + half, y)], fill=c, width=1)
    vh = (y_bot - y_top + 120) / 2 * p; ym = (y_top + y_bot) / 2
    for x in (x_l, x_r):
        d.line([(x, ym - vh), (x, ym + vh)], fill=c, width=1)
    cs = 14; c2 = col[:3] + (min(255, int(a * 2.2)),)
    for x in (x_l, x_r, W / 2):
        for y in (y_top, y_bot):
            if p > 0.6 or x == W / 2:
                d.line([(x - cs, y), (x + cs, y)], fill=c2, width=2); d.line([(x, y - cs), (x, y + cs)], fill=c2, width=2)
    # marcas pequeñas
    for i in range(1, 6):
        x = W / 2 - half + i * (2 * half) / 6
        d.line([(x, y_bot - 5), (x, y_bot + 5)], fill=c, width=1)
    canvas.alpha_composite(layer)

def arcs_layer(t, strength=1.0):
    w, h = W // 2, H // 2
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    arcs = [(-60, 170, 300, 26, 55, GREEN), (w + 40, 760, 330, -21, 70, (190, 195, 190)),
            (w / 2, h + 120, 400, 14, 42, GREEN), (-40, 860, 240, 33, 38, BONE), (w + 30, 90, 230, -30, 48, GREEN)]
    for (cx, cy, r, sp, ln, col) in arcs:
        st = (t * sp * 3 + cx) % 360
        d.arc([cx - r, cy - r, cx + r, cy + r], st, st + ln, fill=col + (int(230 * strength),), width=2)
    glow = L.filter(ImageFilter.GaussianBlur(6))
    out = Image.alpha_composite(with_alpha(glow, 1.0), L)
    out = Image.alpha_composite(out, with_alpha(glow, 0.8))
    return out.resize((W, H), Image.BILINEAR)

def dark_bg(t, k=1.0, shift=0.0):
    r = res()
    g = R["glow"] * (0.85 + 0.15 * math.sin(t * 1.3)) * k
    arr = R["dark_base"] + g[..., None] * np.array(GREEN, np.float32) * 0.62
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

# ---------------- ESCENA 1 (0–3 s) ----------------
L1_TIMES = [0.25, 0.50]; L2_TIMES = [0.95, 1.20, 1.50]
S1 = {}
def s1_text():
    if S1: return S1
    f1 = font("light", 96)
    def white(xs): return np.tile(np.array(BONE, np.float32), (len(xs), 1))
    l1, _ = build_line(["Tu", "tarjeta"], f1, W / 2, 850, white)
    words2 = ["te", "cobra", "esto."]
    size = 200
    while font("xbold", size).getlength(" ".join(words2)) > 880: size -= 2
    f2 = font("xbold", size); tot = f2.getlength(" ".join(words2)); x0 = W / 2 - tot / 2
    def grad_wr(xs):
        u = np.clip((xs - x0) / tot, 0, 1)[:, None]; u = u ** 1.1
        return np.array(BONE, np.float32) * (1 - u) + np.array(RED, np.float32) * u
    l2, _ = build_line(words2, f2, W / 2, 850 + int(size * 1.08), grad_wr, glow=(16, 0.55))
    S1.update(l1=l1, l2=l2, size=size, base2=850 + int(size * 1.08))
    return S1

CORNERS = [
    (["TU DINERO", "SIN", "FILTRO"], ["DATOS", "REALES", "CLAROS"], ["ENTIENDE", "ANTES DE", "FIRMAR"], ["DINERO", "SIN", "FILTRO"]),
    (["SALDO", "PENDIENTE", "EN VIVO"], ["TASA", "ANUAL", "28%"], ["CADA MES", "SUMA", "INTERÉS"], ["DINERO", "SIN", "FILTRO"]),
    (["LEE", "LA LETRA", "PEQUEÑA"], ["COMPARA", "ANTES DE", "ACEPTAR"], ["AHORRA", "CON", "CLARIDAD"], ["DINERO", "SIN", "FILTRO"]),
]

def scene1(t):
    r = res(); s = s1_text()
    img = dark_bg(t)
    # palabra gigante de fondo (desenfocada, se sale de pantalla)
    bi = R["big_interes"]
    paste_over(img, bi, (-260 - 70 * t, 520 - 10 * t), ease(prog(t, 0, 0.8)))
    img = Image.alpha_composite(img, arcs_layer(t, 0.9 * ease(prog(t, 0, 0.6))))
    y_top = 850 - 120; y_bot = s["base2"] + 70
    guides(img, t, 0.1, y_top, y_bot, (138, 138, 138, 70))
    draw_words(img, s["l1"], L1_TIMES, t)
    draw_words(img, s["l2"], L2_TIMES, t, dur=0.6, blur0=24, dy0=46)
    return img

def cam1(t):
    return 1.035 + 0.04 * ease_io(t / 3.0), lerp(-0.45, 0.35, ease_io(t / 3.0))

# ---------------- TARJETA DE CRISTAL ----------------
CW, CH, SC = 860, 480, 1.5
def card_base(light):
    r = res()
    if light in R["card"]: return R["card"][light]
    w, h = int(CW * SC), int(CH * SC)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(46 * SC), fill=255)
    A = 242 if light else 178
    fill = Image.new("RGBA", (w, h), (16, 21, 18, 0))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    sheen = np.clip(1 - (x / w * 0.7 + y / h * 0.9), 0, 1) ** 2 * 34
    arr = np.zeros((h, w, 4), np.float32); arr[..., 0] = 16 + sheen; arr[..., 1] = 21 + sheen; arr[..., 2] = 18 + sheen
    arr[..., 3] = np.asarray(m, np.float32) / 255 * A
    fill = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    # línea de brillo interior superior
    d = ImageDraw.Draw(fill)
    d.rounded_rectangle([3, 3, w - 4, h - 4], radius=int(44 * SC), outline=(255, 255, 255, 26), width=2)
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([1, 1, w - 2, h - 2], radius=int(46 * SC), outline=GREEN + (255,), width=int(3 * SC))
    mask = Image.new("RGBA", (w, h), (255, 255, 255, 0)); mask.putalpha(m)
    R["card"][light] = (fill, border, mask)
    return R["card"][light]

COUNT_A, COUNT_B = 3.75, 5.05
TYPE_A, TYPE_B = 5.15, 6.05
TYPED = "Interés anual: 28%"
def counter_val(t): return int(round(1000 * ease_out(prog(t, COUNT_A, COUNT_B))))
def typed_n(t): return int(len(TYPED) * clamp((t - TYPE_A) / (TYPE_B - TYPE_A)) + 1e-6) if t >= TYPE_A else 0

def card_content(t, light=False):
    fill, border, mask = card_base(light)
    im = fill.copy(); d = ImageDraw.Draw(im); S = SC
    d.ellipse([56 * S, 56 * S, 70 * S, 70 * S], fill=GREEN + (255,))
    hdr = tracked("TARJETA DE CRÉDITO", font("semi", int(21 * S)), (150, 150, 146, 255), 3 * S)
    im.alpha_composite(hdr, (int(82 * S), int(49 * S)))
    fm = font("monom", int(24 * S)); txt = "•••• 4821"
    d.text(((CW - 56) * S - fm.getlength(txt), 50 * S), txt, font=fm, fill=(150, 150, 146, 255))
    d.text((56 * S, 128 * S), "Saldo pendiente", font=font("med", int(32 * S)), fill=(205, 205, 200, 255))
    v = counter_val(t); ctext = f"${v:,}"
    fc = font("mono", int(124 * S))
    flash = math.exp(-max(0, t - COUNT_B) * 4) if t >= COUNT_B else 0
    ccol = tuple(int(lerp(c1, c2, flash * 0.0)) for c1, c2 in zip(BONE, BONE))
    d.text((50 * S, 170 * S), ctext, font=fc, fill=ccol + (255,))
    d.line([(56 * S, 340 * S), ((CW - 56) * S, 340 * S)], fill=(255, 255, 255, 40), width=2)
    # tasa escrita en vivo
    n = typed_n(t); fi = font("monom", int(40 * S))
    tx, ty = 56 * S, 378 * S
    if n > 0:
        lay = Image.new("RGBA", (int(760 * S), int(90 * S)), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text((10 * S, 12 * S), TYPED[:n], font=fi, fill=RED + (255,))
        glow = lay.filter(ImageFilter.GaussianBlur(7 * S))
        im.alpha_composite(with_alpha(glow, 0.9), (int(tx - 10 * S), int(ty - 12 * S)))
        im.alpha_composite(lay, (int(tx - 10 * S), int(ty - 12 * S)))
    # cursor parpadeante
    if t >= TYPE_A - 0.4:
        on = (t < TYPE_B and n < len(TYPED)) or (int(t * 2.2) % 2 == 0)
        if on:
            cx = tx + fi.getlength(TYPED[:n]) + 4 * S
            d.rectangle([cx, ty + 2 * S, cx + 5 * S, ty + 50 * S], fill=RED + (255,))
    return im, border, mask

def rotmat(rx, ry, rz):
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz

FOC = 1700.0
def project(pose, pts):
    rx, ry, rz, Z, cx, cy, sc = pose
    M = rotmat(rx, ry, rz); out = []
    for (x, y) in pts:
        X = M @ np.array([x * sc, y * sc, 0.0]); z = X[2] + Z
        out.append((cx + FOC * X[0] / z, cy + FOC * X[1] / z))
    return out

def persp_coeffs(dst, src):
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()

def draw_card(canvas, t, pose, light=False, dof=0.0, alpha=1.0):
    content, border, mask = card_content(t, light)
    corners = [(-CW / 2, -CH / 2), (CW / 2, -CH / 2), (CW / 2, CH / 2), (-CW / 2, CH / 2)]
    P = project(pose, corners)
    xs = [p[0] for p in P]; ys = [p[1] for p in P]
    m = 50
    x0, y0 = int(math.floor(min(xs))) - m, int(math.floor(min(ys))) - m
    x1, y1 = int(math.ceil(max(xs))) + m, int(math.ceil(max(ys))) + m
    bw, bh = x1 - x0, y1 - y0
    if bw <= 2 or bh <= 2: return P
    sw, sh = content.size
    co = persp_coeffs([(px - x0, py - y0) for px, py in P], [(0, 0), (sw, 0), (sw, sh), (0, sh)])
    tr = lambda im: im.transform((bw, bh), Image.PERSPECTIVE, co, resample=Image.BICUBIC)
    pc, pb, pm = tr(content), tr(border), tr(mask)
    if dof > 0.5:
        pc = pc.filter(ImageFilter.GaussianBlur(dof)); pb = pb.filter(ImageFilter.GaussianBlur(dof)); pm = pm.filter(ImageFilter.GaussianBlur(dof))
    # sombra suave (en escena clara)
    if light:
        sh_ = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); sh_.putalpha(pm.getchannel("A").point(lambda v: int(v * 0.45)))
        sh_ = sh_.filter(ImageFilter.GaussianBlur(28))
        paste_over(canvas, sh_, (x0, y0 + 34), alpha)
    # vidrio esmerilado: desenfoca lo que hay detrás
    bx0, by0, bx1, by1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if bx1 > bx0 and by1 > by0:
        back = canvas.crop((bx0, by0, bx1, by1)).filter(ImageFilter.GaussianBlur(18))
        mk = pm.getchannel("A").crop((bx0 - x0, by0 - y0, bx1 - x0, by1 - y0))
        if alpha < 1: mk = mk.point(lambda v: int(v * alpha))
        canvas.paste(back, (bx0, by0), mk)
    # glow del borde neón
    gl1 = pb.filter(ImageFilter.GaussianBlur(9)); gl2 = fast_blur(pb, 34, 2)
    paste_over(canvas, gl2, (x0, y0), alpha * (0.9 if not light else 0.6))
    paste_over(canvas, gl1, (x0, y0), alpha)
    paste_over(canvas, pc, (x0, y0), alpha)
    paste_over(canvas, pb, (x0, y0), alpha)
    return P

# ---------------- ESCENA 2 (3–6,5 s) ----------------
def pose2(t):
    fly = ease_out(prog(t, 2.85, 4.35))
    Z = lerp(FOC * 5.0, FOC, fly)
    st = ease_io(prog(t, 3.0, 6.0))
    rx = lerp(20, 0, st) + 1.2 * math.sin(t * 1.1); ry = lerp(-38, 0, st) + 1.5 * math.sin(t * 0.8 + 1)
    rz = lerp(-9, 0, st) + 0.4 * math.sin(t * 0.9)
    cy = H / 2 - 20 + lerp(120, 0, fly) + 8 * math.sin(t * 1.4)
    return (rx, ry, rz, Z, W / 2, cy, 1.0), fly

def bokeh_layer(t, fly, light=False):
    w, h = W // 2, H // 2
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    sc = 1 + 1.4 * fly
    for (x, y, z, ph, col) in R["bokeh"]:
        k = 1 + (sc - 1) * z
        px = (W / 2 + (x - W / 2) * k + 20 * math.sin(t * 0.5 + ph)) / 2
        py = (H / 2 + (y - H / 2) * k - 30 * t * z) / 2
        rr = (4 + 22 * z) / 2 * (0.8 + 0.4 * k)
        a = int(110 * (1 - z * 0.5))
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col + (a,))
    return L.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)

def scene2(t):
    r = res()
    img = dark_bg(t, 0.9)
    pose, fly = pose2(t)
    img = Image.alpha_composite(img, bokeh_layer(t, fly))
    img = Image.alpha_composite(img, arcs_layer(t, 0.55))
    dof = 9 * (1 - fly)
    P = draw_card(img, t, pose, False, dof)
    # guías y cruces alrededor de la tarjeta cuando se endereza
    ga = ease(prog(t, 5.0, 5.8))
    if ga > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        ys = [min(p[1] for p in P) - 40, max(p[1] for p in P) + 40]
        for y in ys: d.line([(40, y), (W - 40, y)], fill=(138, 138, 138, int(70 * ga)), width=1)
        for (px, py) in P:
            ox = -28 if px < W / 2 else 28; oy = -28 if py < H / 2 else 28
            cx, cy = px + ox, py + oy
            d.line([(cx - 14, cy), (cx + 14, cy)], fill=(190, 190, 185, int(190 * ga)), width=2)
            d.line([(cx, cy - 14), (cx, cy + 14)], fill=(190, 190, 185, int(190 * ga)), width=2)
        img.alpha_composite(lay)
    return img

def cam2(t):
    p = prog(t, 3.0, 6.5)
    return 1.03 + 0.035 * ease_io(p), lerp(0.3, -0.3, ease_io(p))

# ---------------- IMPACTO (6,5–7,0 s) ----------------
BEAM_A, BEAM_HIT = 6.5, 6.72
def beams(img, t):
    w, h = W // 2, H // 2
    L = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    p = ease_in(prog(t, BEAM_A, BEAM_HIT)) ; cx, cy = w / 2, h / 2
    ext = 1400
    dirs = [((1, 1.15), GREEN, -1), ((-1, 1.15), (215, 220, 215), 1)]
    for (dx, dy), col, sgn in dirs:
        n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
        # entra desde un extremo y cruza el centro
        sx, sy = cx - dx * ext * sgn, cy - dy * ext * sgn
        hx, hy = lerp(sx, cx + dx * ext * sgn, 0.5 + 0.5 * p if p >= 1 else 0.52 * p), lerp(sy, cy + dy * ext * sgn, 0.5 + 0.5 * p if p >= 1 else 0.52 * p)
        if t >= BEAM_HIT: hx, hy = cx + dx * ext * sgn, cy + dy * ext * sgn
        d.line([(sx, sy), (hx, hy)], fill=col + (255,), width=4)
    core = L.copy()
    g1 = L.filter(ImageFilter.GaussianBlur(8)); g2 = fast_blur(L, 40, 2)
    lay = Image.alpha_composite(Image.alpha_composite(g2, g1), g1)
    lay = Image.alpha_composite(lay, core)
    # destello central
    hit = prog(t, BEAM_HIT - 0.04, BEAM_HIT + 0.2)
    if hit > 0:
        fl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
        rr = 20 + 260 * ease_out(hit)
        fd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(235, 255, 240, 255))
        fl = fl.filter(ImageFilter.GaussianBlur(40))
        lay = Image.alpha_composite(lay, fl)
    lay = lay.resize((W, H), Image.BILINEAR)
    img = add_light(img, lay, 1.25)
    # destello de negro a blanco
    fp = prog(t, BEAM_HIT + 0.02, 7.0)
    if fp > 0:
        rad = radial(W / 2, H / 2, 200 + 2400 * ease_in(fp) ) if False else None
        wv = ease_in(fp)
        white = Image.new("RGBA", (W, H), (255, 255, 252, 255))
        img = Image.blend(img, white, wv)
    return img

# ---------------- ESCENA 3 (7–10 s) ----------------
L3A_TIMES = [7.45]; L3B_TIMES = [7.95, 8.20, 8.45]
S3 = {}
def s3_text():
    if S3: return S3
    f1 = font("light", 96)
    def dark(xs): return np.tile(np.array(BLACK, np.float32), (len(xs), 1))
    b1 = 560
    l1, _ = build_line(["Entiéndelo"], f1, W / 2, b1, dark)
    words2 = ["antes", "de", "firmar."]
    size = 200
    while font("xbold", size).getlength(" ".join(words2)) > 870: size -= 2
    f2 = font("xbold", size); tot = f2.getlength(" ".join(words2)); x0 = W / 2 - tot / 2
    def grad_wg(xs):
        u = np.clip((xs - x0) / tot, 0, 1)[:, None] ** 0.9
        return np.array((255, 255, 255), np.float32) * (1 - u) + np.array(GREEN, np.float32) * u
    b2 = b1 + int(size * 1.08)
    l2, _ = build_line(words2, f2, W / 2, b2, grad_wg, stroke=5, stroke_col=BLACK)
    S3.update(l1=l1, l2=l2, b2=b2, size=size)
    return S3

def pose3(t):
    p = prog(t, 7.0, 10.0)
    return (lerp(4, -2, ease_io(p)), lerp(-7, 5, ease_io(p)), 0.0, FOC, W / 2, 1195 + 6 * math.sin(t * 1.3), 0.78)

def callout(canvas, t, t0, anchor, elbow_y, end_x, label, align):
    p = ease_io(prog(t, t0, t0 + 0.6))
    if p <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ax, ay = anchor; ex, ey = ax, elbow_y
    seg1 = abs(ey - ay); seg2 = abs(end_x - ex); tot = seg1 + seg2; L = tot * p
    col = (25, 25, 25, 210)
    if L <= seg1:
        d.line([(ax, ay), (ax, ay + math.copysign(L, ey - ay))], fill=col, width=2)
    else:
        d.line([(ax, ay), (ex, ey)], fill=col, width=2)
        d.line([(ex, ey), (ex + math.copysign(L - seg1, end_x - ex), ey)], fill=col, width=2)
    pr = 9 * ease_out(prog(t, t0, t0 + 0.25))
    d.ellipse([ax - pr, ay - pr, ax + pr, ay + pr], outline=GREEN + (255,), width=3)
    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=GREEN + (255,))
    canvas.alpha_composite(lay)
    la = ease_out(prog(t, t0 + 0.35, t0 + 0.8))
    if la > 0:
        tl = tracked(label, font("semi", 24), (25, 25, 25, 255), 4)
        x = end_x - tl.width if align == "right" else end_x
        paste_over(canvas, tl, (x, ey - 40 + (1 - la) * 10), la)

def scene3(t):
    r = res(); s = s3_text()
    img = Image.new("RGBA", (W, H), BONE + (255,))
    # tinte verde muy suave
    paste_over(img, R["big_ahorro"], (-300 + 60 * (t - 7), 1020 - 400), 1.0)
    paste_over(img, R["sil"], (-20 * (t - 7), 0), 1.0)
    pose = pose3(t)
    P = draw_card(img, t, pose, light=True)
    # anclas de llamadas en coordenadas de la tarjeta
    a1 = project(pose, [(150, 10)])[0]          # contador
    a2 = project(pose, [(-300, 214)])[0]        # tasa (letra pequeña)
    callout(img, t, 7.85, a1, 905, 985, "LO QUE TE COBRAN", "right")
    card_bottom = max(p[1] for p in P)
    callout(img, t, 8.35, a2, card_bottom + 95, 95, "LETRA PEQUEÑA", "left")
    guides(img, t, 7.25, 560 - 125, s["b2"] + 62, (40, 40, 40, 60))
    draw_words(img, s["l1"], L3A_TIMES, t)
    draw_words(img, s["l2"], L3B_TIMES, t, dur=0.6, blur0=24, dy0=46)
    return img

def cam3(t):
    p = prog(t, 7.0, 10.0)
    return 1.02 + 0.075 * ease_in(p) * 0.6 + 0.045 * p, lerp(0.25, -0.25, ease_io(p))

# ---------------- HUD (fuera de cámara) ----------------
def corner_imgs(idx, dark):
    key = ("corn", idx, dark)
    if key in R: return R[key]
    f = font("semi", 22); col = GRAY + (255,)
    imgs = []
    for lines in CORNERS[idx]:
        ims = [tracked(l, f, col, 3.5) for l in lines]
        w = max(i.width for i in ims); h = 30 * len(ims)
        imgs.append((ims, w, h))
    R[key] = imgs
    return imgs

def hud(img, t):
    r = res()
    light = t >= 7.0
    # textos de esquina con cambio por escena
    bounds = [0.0, 3.0, 7.0, 10.01]
    for i in range(3):
        a = ease(prog(t, bounds[i] + 0.05, bounds[i] + 0.4)) * (1 - ease(prog(t, bounds[i + 1] - 0.25, bounds[i + 1])) if i < 2 else 1)
        if i == 0: a = ease(prog(t, 0.0, 0.5)) * (1 - ease(prog(t, 2.75, 3.0)))
        if a <= 0: continue
        cs = corner_imgs(i, light)
        m = 56
        spots = [("tl", m, 62), ("tr", W - m, 62), ("bl", m + 112 + 20, H - m), ("br", W - m, H - m)]
        for (ims, w, h), (k, x, y) in zip(cs, spots):
            for j, li in enumerate(ims):
                yy = (y + j * 30) if k[0] == "t" else (y - h + j * 30)
                xx = x if k[1] == "l" else x - li.width
                paste_over(img, li, (xx, yy), a)
    # logo
    lg = R["logo_d"] if light else R["logo_w"]
    paste_over(img, lg, (52, H - 52 - 112), 1.0)
    # barra de progreso
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 4], fill=(128, 128, 128, 60) if not light else (0, 0, 0, 30))
    pw = int(W * t / DUR)
    if pw > 0:
        bar = Image.new("RGBA", (W, 24), (0, 0, 0, 0)); bd = ImageDraw.Draw(bar)
        bd.rectangle([0, 0, pw, 4], fill=GREEN + (255,))
        gl = bar.filter(ImageFilter.GaussianBlur(4))
        img.alpha_composite(gl); img.alpha_composite(bar)
    return img

# ---------------- composición por cuadro ----------------
def frame(i):
    t = i / FPS
    r = res()
    if t < 2.80:
        z, rot = cam1(t); img = camera(scene1(t), z, rot); vig = "d"
    elif t < 3.25:
        w = ease_io(prog(t, 2.80, 3.25))
        z, rot = cam1(t)
        a = camera(scene1(t), z * (1 + 0.55 * ease_in(w)), rot + 1.5 * w)
        if w > 0.05: a = fast_blur(a, 30 * w, 4) if w > 0.15 else a.filter(ImageFilter.GaussianBlur(10 * w))
        z2, rot2 = cam2(t); b = camera(scene2(t), z2, rot2)
        img = Image.blend(a, b, w); vig = "d"
    elif t < 7.0:
        z, rot = cam2(t); img = camera(scene2(t), z, rot)
        if t >= BEAM_A: img = beams(img, t)
        vig = "d"
    else:
        z, rot = cam3(t); img = camera(scene3(t), z, rot, fill=BONE); vig = "l"
        fo = 1 - ease_out(prog(t, 7.0, 7.4))
        if fo > 0: img = Image.blend(img, Image.new("RGBA", (W, H), (255, 255, 252, 255)), fo)
    rgb = img.convert("RGB")
    if vig == "d" and not (t >= 6.75 and t < 7.0):
        rgb = ImageChops.multiply(rgb, R["vig_dark"])
    elif vig == "l":
        rgb = ImageChops.multiply(rgb, R["vig_light"])
    img = hud(rgb.convert("RGBA"), t)
    arr = np.asarray(img.convert("RGB"), np.float32) + R["noise"][i % 6]
    return np.clip(arr, 0, 255).astype(np.uint8).tobytes()

def events():
    ev = {"whoosh": [2.98, 6.6, 7.05], "click": [], "tick": [], "key": [], "boom": [BEAM_HIT - 0.02]}
    ev["click"] = L2_TIMES + L3B_TIMES + [7.45]
    last = 0
    for i in range(N):
        t = i / FPS
        v = counter_val(t)
        if v != last and v > 0: ev["tick"].append(t)
        last = v
    ev["tick"] += [7.85, 8.35]
    prev = 0
    for i in range(int(TYPE_A * FPS), int(TYPE_B * FPS) + 2):
        n = typed_n(i / FPS)
        if n > prev and TYPED[n - 1] != " ": ev["key"].append(i / FPS)
        prev = n
    return ev

if __name__ == "__main__":
    json.dump(events(), open("eventos.json", "w"), indent=1)
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        os.makedirs(sys.argv[2], exist_ok=True)
        for tt in [float(x) for x in sys.argv[3:]]:
            i = int(round(tt * FPS))
            Image.frombytes("RGB", (W, H), frame(i)).save(f"{sys.argv[2]}/f_{tt:05.2f}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                           "video_mudo.mp4"], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, b in enumerate(pool.imap(frame, range(N), chunksize=2)):
            ff.stdin.write(b)
            if k % 30 == 0: print("frame", k, flush=True)
    ff.stdin.close(); ff.wait()
    print("listo")
