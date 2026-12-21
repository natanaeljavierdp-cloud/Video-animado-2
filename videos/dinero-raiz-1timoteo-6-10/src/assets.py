"""asset builders (cached to disk by engine.asset)"""
from common import *
from engine import asset
from scipy.spatial import cKDTree


def persp_coeffs(src, dst):
    # find coeffs mapping dst->src for PIL PERSPECTIVE
    A = []
    B = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def b_table():
    w, h = 2400, 1800
    wood = tex_scaled("Wood049", "Color", (w, h), 1.3)
    wd = tex_scaled("Wood049", "Displacement", (w, h), 1.3)
    lum = wood.mean(2)
    n = fnoise(w, h, 400, 3, 4)
    t = clamp01(0.35 + 0.7 * (lum - lum.mean()) + 0.2 * (n - 0.5))
    rgb = gradient_map(t, [(0, (14, 9, 6)), (0.35, (42, 26, 15)), (0.65, (82, 54, 32)), (1, (140, 100, 62))])
    rgb *= np.clip(shade_from_height(wd * 6, 1.0), 0.75, 1.25)[..., None]
    # scratches
    sc = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(sc)
    rng = np.random.RandomState(3)
    for i in range(500):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.normal(0, 0.3)
        L = rng.uniform(20, 160)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=int(rng.uniform(30, 110)), width=1)
    sc = np.asarray(sc.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    rgb += sc[..., None] * np.array([0.10, 0.07, 0.04])
    img = to_img(rgb)
    # perspective: far edge narrower
    W2, H2 = 3000, 2000
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    dst = [(W2 * 0.18, 0), (W2 * 0.82, 0), (W2, H2), (0, H2)]
    co = persp_coeffs(src, dst)
    out = img.transform((W2, H2), Image.PERSPECTIVE, co, Image.BICUBIC)
    a = np.asarray(out, np.float32) / 255
    yy = np.linspace(0, 1, H2, dtype=np.float32)[:, None, None]
    a = a * (0.15 + 0.85 * smooth(0.0, 0.7, yy))
    m = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(m).polygon(dst, fill=255)
    ma = np.asarray(m.filter(ImageFilter.GaussianBlur(30)), np.float32) / 255
    ma *= smooth(0.0, 0.22, yy[..., 0])
    return to_img(a, ma)


def b_wall():
    w, h = 2600, 2600
    rock = tex_scaled("Rock030", "Color", (w, h), 1.4)
    rh = tex_scaled("Rock030", "Displacement", (w, h), 1.4)
    lum = rock.mean(2)
    t = clamp01(0.3 + 0.8 * (lum - lum.mean()))
    rgb = gradient_map(t, [(0, (8, 10, 16)), (0.4, (28, 30, 38)), (0.7, (64, 58, 54)), (1, (110, 96, 80))])
    rgb *= np.clip(shade_from_height(rh * 10, 1.0), 0.6, 1.4)[..., None]
    return to_img(rgb)


def crackle(w, h, seed=5, n=900, width=1.6):
    rng = np.random.RandomState(seed)
    pts = rng.rand(n, 2) * [w, h]
    tree = cKDTree(pts)
    yy, xx = np.mgrid[0:h, 0:w]
    q = np.stack([xx.ravel(), yy.ravel()], 1)
    d, _ = tree.query(q, k=2)
    e = (d[:, 1] - d[:, 0]).reshape(h, w).astype(np.float32)
    return clamp01(1 - e / width)


def b_feather():
    w, h = 140, 620
    S = 3
    m = Image.new("L", (w * S, h * S), 0)
    d = ImageDraw.Draw(m)
    # shaft from tip (bottom) to top
    pts_l, pts_r = [], []
    for i in range(41):
        v = i / 40
        y = (h - 20 - v * (h - 40)) * S
        wv = (math.sin(min(1, v * 1.15) * math.pi) ** 0.8) * (w * 0.42) * (v > 0.12)
        wv *= 1 + 0.05 * math.sin(v * 40)
        pts_l.append((w / 2 * S - wv * S * 0.85 - v * 10 * S, y))
        pts_r.append((w / 2 * S + wv * S - v * 10 * S, y))
    d.polygon(pts_l + pts_r[::-1], fill=255)
    a = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = fnoise(w, h, 10, 2, 3)
    barbs = 0.75 + 0.25 * np.sin((yy * 0.9 + np.abs(xx - w / 2) * 1.6))
    t = clamp01(0.55 + 0.3 * (n - 0.5) + 0.2 * (barbs - 0.75) - 0.3 * np.abs(xx - w / 2) / w)
    rgb = gradient_map(t, [(0, (60, 52, 46)), (0.5, (190, 178, 160)), (1, (245, 238, 225))])
    im = to_img(rgb, a)
    d2 = ImageDraw.Draw(im)
    d2.line([(w / 2, h - 2), (w / 2 - 10, 20)], fill=(235, 225, 205, 255), width=3)
    d2.polygon([(w / 2 - 3, h - 60), (w / 2 + 3, h - 60), (w / 2, h)], fill=(30, 22, 16, 255))
    return im


def gold_text(text, fnt, glow=10, emboss=True, colors=None):
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    bb = d.textbbox((0, 0), text, font=fnt)
    pad = glow * 3 + 10
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((pad - bb[0], pad - bb[1]), text, font=fnt, fill=255)
    a = np.asarray(m, np.float32) / 255
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    hgt = blur_arr(a, 2.0)
    sh = shade_from_height(hgt * 6, 1.0)
    t = clamp01(0.35 + 0.45 * (1 - (yy - pad / h) * 1.2) * 0.6 + 0.5 * (sh - 1) + 0.2)
    rgb = gradient_map(t, colors or [(0, (90, 60, 20)), (0.35, (154, 116, 50)), (0.6, (210, 168, 86)), (0.85, (245, 214, 140)), (1, (255, 246, 210))])
    g = blur_arr(a, glow)
    out_a = clamp01(a + g * 0.9)
    glowc = np.array([0.85, 0.6, 0.25], np.float32)
    rgb = rgb * a[..., None] + glowc * (1 - a[..., None])
    return to_img(rgb, out_a)


def b_scroll(name, seed, illus):
    """returns sheet image (with name + illustration)"""
    w, h = 640, 1060
    rgb, a, _ = parchment(w, h, seed, margin=8, rough=0.35, creases=2)
    a[:, :] = np.maximum(a, 0)  # keep
    # side edges straight-ish (scroll) : mask only left/right irregular
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    en = fnoise(w, h, 50, 3, seed + 2) - 0.5
    dx = np.minimum(xx, w - 1 - xx) + 10 * en - 6
    a = smooth(0, 2, dx)
    img = to_img(rgb, a)
    # illustration ink
    ink = Image.new("L", (w * 2, h * 2), 0)
    illus(ImageDraw.Draw(ink), w * 2, h * 2, seed, ink)
    ink = ink.resize((w, h), Image.LANCZOS)
    ia = np.asarray(ink, np.float32) / 255 * (0.82 + 0.18 * fnoise(w, h, 20, 2, seed + 4))
    base = np.asarray(img, np.float32) / 255
    inkc = np.array([0.20, 0.13, 0.07], np.float32)
    base[..., :3] = base[..., :3] * (1 - ia[..., None] * 0.85) + inkc * ia[..., None] * 0.85
    img = Image.fromarray((base * 255).astype(np.uint8), "RGBA")
    # name in gold
    fs = 88 if len(name) < 8 else 64
    if len(name) > 12:
        lines = name.split(" DE ")
        lines = [lines[0], "DE " + lines[1]]
    else:
        lines = [name]
    y = 60
    for ln in lines:
        gt = gold_text(ln, font("cinzel_b", fs), glow=6)
        img.alpha_composite(gt, (int((w - gt.width) / 2), y - 20))
        y += int(fs * 1.05)
    # ornament line
    d = ImageDraw.Draw(img)
    yl = y + 10
    d.line([(120, yl), (w - 120, yl)], fill=(154, 116, 50, 220), width=3)
    d.ellipse([w / 2 - 8, yl - 8, w / 2 + 8, yl + 8], fill=(180, 140, 66, 255))
    return img


def ill_abraham(d, w, h, seed, ink):
    rng = np.random.RandomState(seed)
    gy = h * 0.78
    # hills
    pts = [(0, h)]
    for i in range(41):
        x = i / 40 * w
        pts.append((x, gy - 60 - 70 * math.sin(i / 40 * 3.1 + 0.5) - 30 * math.sin(i / 40 * 9)))
    pts.append((w, h))
    d.polygon(pts, fill=150)
    # stars
    for i in range(40):
        x, y = rng.uniform(80, w - 80), rng.uniform(h * 0.36, h * 0.55)
        r = rng.uniform(2, 5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=230)
    # tents
    for (cx, s) in ((w * 0.3, 1.0), (w * 0.62, 0.8), (w * 0.82, 0.6)):
        base = gy - 40 * s
        tw, th = 300 * s, 230 * s
        d.polygon([(cx - tw / 2, base), (cx, base - th), (cx + tw / 2, base)], fill=255)
        d.polygon([(cx - tw * 0.12, base), (cx, base - th * 0.55), (cx + tw * 0.12, base)], fill=60)
        d.line([(cx, base - th - 30 * s), (cx, base - th)], fill=255, width=int(8 * s))
    # sheep
    for i in range(9):
        x = rng.uniform(w * 0.1, w * 0.9)
        y = gy + rng.uniform(30, 160)
        s = 0.6 + (y - gy) / 300
        d.ellipse([x - 50 * s, y - 32 * s, x + 50 * s, y + 18 * s], fill=255)
        d.ellipse([x + 40 * s, y - 34 * s, x + 70 * s, y - 8 * s], fill=255)
        for lx in (-30, -10, 15, 32):
            d.line([(x + lx * s, y + 10 * s), (x + lx * s, y + 45 * s)], fill=255, width=max(2, int(7 * s)))
    # shepherd
    figure(d, w * 0.15, gy + 110, 330, "robe")
    d.line([(w * 0.15 + 60, gy - 230), (w * 0.15 + 75, gy + 110)], fill=255, width=9)
    d.arc([w * 0.15 + 40, gy - 270, w * 0.15 + 100, gy - 210], 180, 360, fill=255, width=9)


def ill_job(d, w, h, seed, ink):
    rng = np.random.RandomState(seed)
    gy = h * 0.74
    d.rectangle([0, gy, w, h], fill=70)
    # fields rows
    for i in range(12):
        y = gy + 20 + i * 26
        d.line([(0, y), (w, y + rng.uniform(-6, 6))], fill=200, width=4)
    # wheat stalks
    for i in range(40):
        x = rng.uniform(0, w)
        y = gy + rng.uniform(0, 60)
        d.line([(x, y), (x + 6, y - 90)], fill=230, width=4)
        d.ellipse([x - 4, y - 120, x + 14, y - 80], fill=230)
    # sun
    d.ellipse([w * 0.66, h * 0.38, w * 0.86, h * 0.38 + w * 0.2], outline=220, width=8)
    for k in range(12):
        a = k * math.pi / 6
        cx, cy = w * 0.76, h * 0.38 + w * 0.1
        d.line([(cx + math.cos(a) * w * 0.12, cy + math.sin(a) * w * 0.12), (cx + math.cos(a) * w * 0.15, cy + math.sin(a) * w * 0.15)], fill=220, width=6)
    # camels
    for (cx, s) in ((w * 0.3, 1.0), (w * 0.62, 0.85), (w * 0.85, 0.65)):
        by = gy - 40 * s
        d.ellipse([cx - 120 * s, by - 150 * s, cx + 110 * s, by - 50 * s], fill=255)
        d.ellipse([cx - 60 * s, by - 210 * s, cx + 30 * s, by - 110 * s], fill=255)  # hump
        d.polygon([(cx + 90 * s, by - 120 * s), (cx + 160 * s, by - 250 * s), (cx + 190 * s, by - 250 * s), (cx + 120 * s, by - 90 * s)], fill=255)
        d.ellipse([cx + 150 * s, by - 280 * s, cx + 230 * s, by - 235 * s], fill=255)
        for lx in (-90, -55, 55, 85):
            d.line([(cx + lx * s, by - 80 * s), (cx + lx * s, by + 40 * s)], fill=255, width=int(14 * s))
        d.line([(cx - 115 * s, by - 110 * s), (cx - 150 * s, by - 40 * s)], fill=255, width=int(6 * s))


def ill_jose(d, w, h, seed, ink):
    rng = np.random.RandomState(seed)
    gy = h * 0.86
    # rock cliff
    pts = [(0, h), (0, h * 0.42)]
    for i in range(30):
        x = i / 29 * w
        pts.append((x, h * 0.40 + 40 * math.sin(i * 0.9) + rng.uniform(-15, 15) + (i / 29) * 30))
    pts += [(w, h)]
    d.polygon(pts, fill=150)
    # rock texture lines
    for i in range(60):
        x, y = rng.uniform(0, w), rng.uniform(h * 0.46, gy)
        d.line([(x, y), (x + rng.uniform(-40, 40), y + rng.uniform(10, 40))], fill=210, width=3)
    # tomb opening
    cx, cy = w * 0.42, gy - 10
    d.rounded_rectangle([cx - 140, cy - 320, cx + 140, cy], radius=130, fill=255)
    # round stone
    d.ellipse([cx + 130, cy - 290, cx + 420, cy], fill=200)
    d.ellipse([cx + 150, cy - 270, cx + 400, cy - 20], outline=255, width=6)
    d.rectangle([0, gy, w, h], fill=120)
    figure(d, w * 0.16, gy + 40, 380, "robe")


def b_scroll_full(which):
    if which == 0:
        return b_scroll("ABRAHAM", 31, ill_abraham)
    if which == 1:
        return b_scroll("JOB", 32, ill_job)
    return b_scroll("JOSÉ DE ARIMATEA", 33, ill_jose)


def b_roller(w=760, d=64):
    S = 1
    h = d
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wood = tex_scaled("Wood066", "Color", (w, h), 0.4).mean(2)
    v = (yy - h / 2) / (h / 2)
    cyl = np.sqrt(np.clip(1 - v ** 2, 0, 1))
    t = clamp01(0.15 + 0.6 * cyl - 0.2 * v + 0.25 * (wood - 0.5))
    rgb = gradient_map(t, [(0, (14, 8, 4)), (0.4, (70, 40, 20)), (0.75, (140, 92, 50)), (1, (210, 160, 100))])
    m = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle([0, 0, w - 1, h - 1], radius=h / 2, fill=255)
    img = to_img(rgb, np.asarray(m, np.float32) / 255)
    # brass knobs
    k = holder(110).resize((54, 70))
    kn = Image.new("RGBA", (w + 60, h + 20), (0, 0, 0, 0))
    kn.alpha_composite(img, (30, 10))
    for x in (0, w + 6):
        gl = glow_sprite(30, (220, 170, 80), 0.6)
        knob = Image.new("RGBA", (54, h + 20), (0, 0, 0, 0))
        kd = ImageDraw.Draw(knob)
        for i in range(27):
            c = int(80 + 150 * math.sin(i / 27 * math.pi))
            kd.ellipse([i, 2 + i * 0.3, 54 - i, h + 18 - i * 0.3], fill=(c, int(c * 0.75), int(c * 0.35), 255))
        kn.alpha_composite(knob, (x, 0))
    return kn


def b_echo_text():
    f = font("garamond_i", 62)
    lines = ["«El dinero es la raíz", "de todos los males»"]
    m, info = text_mask(lines, f, 76, align="center", pad=30)
    a = np.asarray(m, np.float32) / 255
    rgb = np.ones(a.shape + (3,), np.float32) * (np.array(CREAM) / 255)
    g = blur_arr(a, 8)
    return to_img(rgb, clamp01(a + g * 0.5))
