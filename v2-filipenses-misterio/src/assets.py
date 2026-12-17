import numpy as np, json
from PIL import Image, ImageDraw, ImageFilter
from common import *


def rect_sdf(h, w, margin):
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    d = np.minimum(np.minimum(xs - margin, w - 1 - margin - xs), np.minimum(ys - margin, h - 1 - margin - ys))
    return d


def make_parchment(w, h, seed, L=(-0.45, -0.55, 0.75), margin=70, wrinkle=1.7, name=None):
    rng = np.random.default_rng(seed)
    lum5 = tile_tex('Paper005', 'Color', w, h, 0.6).mean(-1)
    lum6 = tile_tex('Paper006', 'Color', w, h, 1.0).mean(-1)
    l5 = (lum5 - lum5.mean()) / (lum5.std() + 1e-6)
    l6 = (lum6 - lum6.mean()) / (lum6.std() + 1e-6)
    base = np.array([0.93, 0.85, 0.66], np.float32)
    rgb = base[None, None] * (1 + 0.04 * l5[..., None] + 0.05 * l6[..., None])
    # mottled aging
    m1 = fbm(h, w, seed, 6, 3)
    m2 = fbm(h, w, seed + 1, 5, 9)
    rgb *= (0.86 + 0.18 * m1[..., None])
    stain = smoothstep(0.62, 0.85, m2)
    rgb = rgb * (1 - 0.22 * stain[..., None]) + np.array([0.55, 0.38, 0.18]) * 0.22 * stain[..., None]
    # ring stains
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for k in range(2):
        cx, cy, r = rng.uniform(0.2, 0.8) * w, rng.uniform(0.6, 0.9) * h, rng.uniform(0.06, 0.1) * w
        dd = np.abs(np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) - r)
        ring = np.exp(-(dd / 6) ** 2) * 0.18 + np.exp(-(dd / 30) ** 2) * 0.05
        rgb *= (1 - ring[..., None] * np.array([0.6, 0.8, 1.0]))
    # fibers
    fib = Image.new('L', (w, h), 0)
    fd = ImageDraw.Draw(fib)
    for _ in range(int(w * h / 900)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.normal(0.3, 0.6)
        ln = rng.uniform(8, 40)
        fd.line([(x, y), (x + ln * np.cos(a), y + ln * np.sin(a))], fill=int(rng.uniform(40, 140)), width=1)
    fiba = np.asarray(fib.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    rgb *= (1 - 0.12 * fiba[..., None])
    # wrinkles (real crumpled paper normals)
    nrm = load_tex('Paper003', 'NormalGL', (w, h))
    sh = shade_normal(nrm.copy(), L, wrinkle)
    sh2 = shade_normal(tile_tex('Paper005', 'NormalGL', w, h, 0.6), L, 0.8)
    rgb *= (sh * sh2)[..., None]
    # irregular, worn edges
    d = rect_sdf(h, w, margin)
    n1 = fbm(h, w, seed + 2, 6, 5)
    n2 = fbm(h, w, seed + 3, 4, 30)
    de = d + (n1 - 0.5) * 90 + (n2 - 0.5) * 18
    alpha = np.clip(de / 1.5 + 0.5, 0, 1)
    burn = np.exp(-np.clip(de, 0, None) / 55)
    rgb = rgb * (1 - 0.55 * burn[..., None]) + np.array([0.36, 0.22, 0.10]) * 0.55 * burn[..., None] * 0.6
    rim = np.exp(-np.clip(de, 0, None) / 6)
    rgb *= (1 - 0.35 * rim[..., None])
    # small holes / chips
    for _ in range(0):
        cx, cy = rng.uniform(0.1, 0.9) * w, rng.choice([rng.uniform(0.05, 0.12), rng.uniform(0.88, 0.95)]) * h
        r = rng.uniform(5, 14)
        hole = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) < r
        alpha[hole] = 0
    img = to_rgba_img(rgb, alpha)
    if name:
        save(img, name)
    return img, alpha


def shadow_from_alpha(alpha, blur, strength=0.75, pad=0):
    a = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(a, np.float32) / 255 * strength
    return to_rgba_img(np.zeros(alpha.shape + (3,)), a)


def make_wood(w, h, name, tone=(0.55, 0.42, 0.32), L=(-0.4, -0.6, 0.7), scale=0.7, rot=False):
    col = tile_tex('Planks023A', 'Color', w, h, scale)
    nrm = tile_tex('Planks023A', 'NormalGL', w, h, scale)
    ao = tile_tex('Planks023A', 'AmbientOcclusion', w, h, scale)[..., 0]
    sh = shade_normal(nrm, L, 1.4)
    rgb = col * np.array(tone) * 1.6 * sh[..., None] * (0.6 + 0.4 * ao[..., None])
    wear = fbm(h, w, 5, 5, 4)
    rgb *= (0.8 + 0.3 * wear[..., None])
    img = to_rgba_img(rgb)
    if rot:
        img = img.rotate(90, expand=True)
    save(img, name)
    return img


def make_cell():
    Wc, Hc = 2700, 3800
    floor_y = 2750
    col = tile_tex('Bricks100', 'Color', Wc, Hc, 0.62)
    nrm = tile_tex('Bricks100', 'NormalGL', Wc, Hc, 0.62)
    ao = tile_tex('Bricks100', 'AmbientOcclusion', Wc, Hc, 0.62)[..., 0]
    gray = col.mean(-1, keepdims=True)
    col = gray * 0.55 + col * 0.45
    sh = shade_normal(nrm, (0.35, 0.25, 0.8), 1.8)
    wall = col * np.array([0.62, 0.6, 0.6]) * sh[..., None] * (0.45 + 0.55 * ao[..., None])
    damp = fbm(Hc, Wc, 31, 6, 3)
    wall *= (0.6 + 0.55 * damp[..., None])
    ys = np.arange(Hc, dtype=np.float32)
    wall *= (0.75 + 0.25 * np.clip((ys - 600) / 2000, 0, 1))[:, None, None]
    # floor in perspective
    ft = tile_tex('PavingStones119', 'Color', 3000, 1400, 0.45)
    fn = tile_tex('PavingStones119', 'NormalGL', 3000, 1400, 0.45)
    fsh = shade_normal(fn, (0.2, -0.6, 0.7), 1.6)
    fl = ft.mean(-1, keepdims=True) * 0.6 + ft * 0.4
    fl = np.clip(fl * fsh[..., None] * 0.62, 0, 1)
    fimg = to_rgba_img(fl)
    fh = Hc - floor_y
    # perspective: far edge (top) narrower
    src_w, src_h = fimg.size
    def persp_coeffs(dst, src):
        A = []
        for (x, y), (u, v) in zip(dst, src):
            A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B = np.array([c for uv in src for c in uv], np.float64)
        return np.linalg.solve(np.array(A, np.float64), B)
    dst = [(0, 0), (Wc, 0), (Wc, fh), (0, fh)]
    src = [(src_w * 0.28, 0), (src_w * 0.72, 0), (src_w * 1.0, src_h), (0, src_h)]
    c = persp_coeffs(dst, src)
    fw = fimg.transform((Wc, fh), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    fa = np.asarray(fw.convert('RGB'), np.float32) / 255
    fa *= (0.55 + 0.45 * np.linspace(0, 1, fh, dtype=np.float32))[:, None, None]
    img = wall.copy()
    img[floor_y:] = fa
    # base shadow at wall/floor junction
    jd = np.abs(ys - floor_y)
    img *= (1 - 0.55 * np.exp(-jd / 60))[:, None, None]
    # --- window (high, arched)
    wx0, wx1, wy0, wy1 = 1520, 1960, 520, 1180
    win = Image.new('L', (Wc, Hc), 0)
    wd = ImageDraw.Draw(win)
    wd.rectangle([wx0, wy0 + 220, wx1, wy1], fill=255)
    wd.ellipse([wx0, wy0, wx1, wy0 + 440], fill=255)
    rec = Image.new('L', (Wc, Hc), 0)
    rd = ImageDraw.Draw(rec)
    rd.rectangle([wx0 - 70, wy0 + 200, wx1 + 70, wy1 + 60], fill=255)
    rd.ellipse([wx0 - 70, wy0 - 70, wx1 + 70, wy0 + 510], fill=255)
    reca = np.asarray(rec.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    img *= (1 - 0.45 * reca[..., None])
    # sill highlight
    sill = np.zeros((Hc, Wc), np.float32); sill[wy1 + 20:wy1 + 60, wx0 - 70:wx1 + 70] = 1
    sill = np.asarray(Image.fromarray((sill * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255
    img = img * (1 + 0.6 * sill[..., None])
    wa = np.asarray(win.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    # bars in window
    bars = Image.new('L', (Wc, Hc), 0)
    bd = ImageDraw.Draw(bars)
    for bx in np.linspace(wx0 + 90, wx1 - 90, 4):
        bd.rectangle([bx - 17, wy0 - 20, bx + 17, wy1 + 20], fill=255)
    bd.rectangle([wx0 - 10, 860, wx1 + 10, 890], fill=255)
    ba = np.asarray(bars.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    ba = ba * wa
    open_a = wa * (1 - ba)
    barcol = np.array([0.10, 0.09, 0.09])
    img = img * (1 - wa[..., None]) + barcol * ba[..., None]
    alpha = np.ones((Hc, Wc), np.float32)
    save(to_rgba_img(img, alpha), 'cell_bg')
    # emissive sky masks for window (moon & dawn)
    yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
    moon = np.exp(-(((xx - 1820) ** 2 + (yy - 700) ** 2) / (2 * 90 ** 2)))
    skym = np.array([0.30, 0.42, 0.62]) * (0.55 + 0.45 * (1 - (yy - wy0) / (wy1 - wy0)))[..., None] + np.array([0.9, 0.95, 1.0]) * moon[..., None] * 1.4
    save(to_rgba_img(np.clip(skym, 0, 1), open_a), 'win_moon')
    dawn = np.array([1.0, 0.72, 0.38])[None, None] * (0.75 + 0.35 * ((yy - wy0) / (wy1 - wy0)))[..., None] + np.array([1.0, 0.95, 0.8]) * np.exp(-(((xx - 1740) ** 2 + (yy - 1100) ** 2) / (2 * 180 ** 2)))[..., None]
    save(to_rgba_img(np.clip(dawn, 0, 1), open_a), 'win_dawn')
    # light shaft mask (from window down-left to floor)
    shaft = Image.new('L', (Wc, Hc), 0)
    sd = ImageDraw.Draw(shaft)
    sd.polygon([(wx0 + 30, wy0 + 120), (wx1 - 20, wy0 + 160), (1150, 3500), (180, 3350)], fill=255)
    sa = np.asarray(shaft.filter(ImageFilter.GaussianBlur(70)), np.float32) / 255
    fall = np.clip(1 - (yy - wy0) / 3400, 0.15, 1) ** 1.2
    sa = sa * fall
    save(to_rgba_img(np.ones((Hc, Wc, 3)), sa), 'shaft')
    # moonlit floor patch
    patch = Image.new('L', (Wc, Hc), 0)
    ImageDraw.Draw(patch).polygon([(300, 3150), (1150, 3200), (1250, 3650), (150, 3600)], fill=255)
    pa = np.asarray(patch.filter(ImageFilter.GaussianBlur(60)), np.float32) / 255
    save(to_rgba_img(np.ones((Hc, Wc, 3)), pa), 'patch')
    json.dump(dict(W=Wc, H=Hc, floor=floor_y, win=[wx0, wy0, wx1, wy1]), open(f'{CACHE}/cell_meta.json', 'w'))


def iron_rgb(h, w, seed=0, scale=0.5):
    r = tile_tex('Rust009', 'Color', w, h, scale)
    m = tile_tex('Metal041B', 'Color', w, h, scale)
    mix = fbm(h, w, seed, 4, 6)[..., None]
    base = (m.mean(-1, keepdims=True) * 0.25) * (1 - mix * 0.6) + r * 0.35 * mix * 0.6
    return base


def make_bars():
    Wb, Hb = 1600, 3800
    img = np.zeros((Hb, Wb, 3), np.float32)
    a = np.zeros((Hb, Wb), np.float32)
    iron = iron_rgb(Hb, Wb, 3)
    for bx in (260, 800, 1340):
        x0, x1 = bx - 48, bx + 48
        xs = np.arange(x0, x1, dtype=np.float32)
        u = (xs - bx) / 48
        nz = np.sqrt(np.clip(1 - u ** 2, 0, 1))
        shade = 0.25 + 0.9 * np.clip(nz * 0.6 + u * 0.5, 0, 1) + 1.2 * np.exp(-((u - 0.45) / 0.12) ** 2)
        img[:, x0:x1] = iron[:, x0:x1] * shade[None, :, None]
        a[:, x0:x1] = np.clip((1 - np.abs(u)) * 20, 0, 1)[None, :]
    for by in (420, 3300):
        img[by - 40:by + 40, 150:1450] = iron[by - 40:by + 40, 150:1450] * (0.5 + 0.6 * np.sin(np.linspace(0, np.pi, 80)))[:, None, None]
        a[by - 40:by + 40, 150:1450] = 1
        for bx in (260, 800, 1340):
            yy, xx = np.mgrid[by - 30:by + 30, bx - 30:bx + 30]
            rr = np.sqrt((yy - by) ** 2 + (xx - bx) ** 2)
            m = rr < 26
            img[by - 30:by + 30, bx - 30:bx + 30][m] = (iron[by - 30:by + 30, bx - 30:bx + 30] * 1.4)[m]
    save(to_rgba_img(img, a), 'bars')


def draw_chain(w, h, path_pts, link=110, thick=24, seed=0):
    """draws chain along path; returns rgba image"""
    iron = iron_rgb(h, w, seed, 0.35)
    rgb = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), np.float32)
    pts = catmull(path_pts, 30, closed=False)
    pts = np.array(pts, np.float32)
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    cum = np.concatenate([[0], np.cumsum(seg)])
    step = link * 0.72
    k = 0
    s = 0.0
    while s < cum[-1]:
        i = np.searchsorted(cum, s) - 1
        i = max(0, min(i, len(pts) - 2))
        t = (s - cum[i]) / (seg[i] + 1e-6)
        p = pts[i] + (pts[i + 1] - pts[i]) * t
        d = pts[i + 1] - pts[i]; d /= (np.linalg.norm(d) + 1e-6)
        ang = np.degrees(np.arctan2(d[1], d[0]))
        lw, lh = (link, link * 0.62) if k % 2 == 0 else (link, thick * 1.1)
        S = int(link * 1.6)
        m = Image.new('L', (S, S), 0)
        md = ImageDraw.Draw(m)
        c = S / 2
        if k % 2 == 0:
            md.ellipse([c - lw / 2, c - lh / 2, c + lw / 2, c + lh / 2], fill=255)
            md.ellipse([c - lw / 2 + thick, c - lh / 2 + thick, c + lw / 2 - thick, c + lh / 2 - thick], fill=0)
        else:
            md.rounded_rectangle([c - lw / 2, c - lh / 2, c + lw / 2, c + lh / 2], radius=lh / 2, fill=255)
        m = m.rotate(-ang, resample=Image.BICUBIC)
        ma = np.asarray(m, np.float32) / 255
        # tube shading from blurred mask
        inner = np.asarray(m.filter(ImageFilter.GaussianBlur(thick * 0.28)), np.float32) / 255
        hl = np.asarray(m.filter(ImageFilter.GaussianBlur(thick * 0.15)), np.float32) / 255
        hl = np.roll(np.roll(hl, -3, 0), -3, 1)
        x0 = int(p[0] - S / 2); y0 = int(p[1] - S / 2)
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(w, x0 + S), min(h, y0 + S)
        if xb <= xa or yb <= ya:
            s += step; k += 1; continue
        sub = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
        mm = ma[sub]
        sh = (0.25 + 1.1 * inner[sub] ** 2 + 0.9 * np.clip(hl[sub] - inner[sub], 0, 1))
        col = iron[ya:yb, xa:xb] * 2.2 * sh[..., None]
        rgb[ya:yb, xa:xb] = rgb[ya:yb, xa:xb] * (1 - mm[..., None]) + col * mm[..., None]
        al[ya:yb, xa:xb] = np.maximum(al[ya:yb, xa:xb], mm)
        s += step; k += 1
    return to_rgba_img(rgb, al)


def make_chains():
    # foreground hanging chain (catenary-ish, from top-left)
    img = draw_chain(1400, 3200, [(250, -100), (330, 900), (520, 1900), (760, 2500), (1150, 2750), (1500, 2700)], link=150, thick=32, seed=1)
    save(img, 'chain_fg')
    img2 = draw_chain(700, 2400, [(120, -100), (180, 800), (280, 1700), (420, 2500)], link=120, thick=26, seed=2)
    save(img2, 'chain_fg2')
    # wall shackle: ring + U chain
    w, h = 900, 1300
    img3 = draw_chain(w, h, [(200, 120), (210, 500), (330, 900), (520, 1050), (700, 900), (760, 600)], link=80, thick=18, seed=3)
    ring = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(ring)
    d.ellipse([150, 40, 260, 150], outline=255, width=20)
    d.rectangle([185, 20, 225, 60], fill=255)
    ra = np.asarray(ring, np.float32) / 255
    base = np.asarray(img3, np.float32) / 255
    rgb = base[..., :3] * (1 - ra[..., None]) + np.array([0.16, 0.12, 0.10]) * ra[..., None]
    al = np.maximum(base[..., 3], ra)
    save(to_rgba_img(rgb, al), 'shackle')


def make_candle(name='candle', h=520, w=260, seed=0):
    rng = np.random.default_rng(seed)
    H2, W2 = h + 120, w + 160
    rgb = np.zeros((H2, W2, 3), np.float32)
    a = np.zeros((H2, W2), np.float32)
    cx = W2 / 2
    top = 60
    bw = w * 0.5
    # body
    xs = np.arange(W2, dtype=np.float32)
    u = (xs - cx) / bw
    ys = np.arange(H2, dtype=np.float32)
    body = (np.abs(u)[None, :] < 1) & (ys[:, None] > top) & (ys[:, None] < h)
    shade = (0.45 + 0.75 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) * (0.7 + 0.3 * u))
    wax = np.array([0.93, 0.86, 0.68])
    tex = fbm(H2, W2, seed, 4, 12)
    col = wax[None, None] * shade[None, :, None] * (0.92 + 0.12 * tex[..., None])
    glow = np.exp(-np.clip(ys - top, 0, None) / 140)[:, None, None] * np.array([0.35, 0.22, 0.05])
    col = col + glow
    rgb[body] = col[body]
    a[body] = 1
    # top rim ellipse (melted pool)
    tm = Image.new('L', (W2, H2), 0)
    ImageDraw.Draw(tm).ellipse([cx - bw, top - 18, cx + bw, top + 18], fill=255)
    tma = np.asarray(tm, np.float32) / 255
    rgb = rgb * (1 - tma[..., None]) + np.array([1.0, 0.86, 0.55]) * tma[..., None]
    a = np.maximum(a, tma)
    # drips
    dm = Image.new('L', (W2, H2), 0)
    dd = ImageDraw.Draw(dm)
    for k in range(5):
        x = cx + rng.uniform(-0.9, 0.9) * bw
        ln = rng.uniform(40, 160)
        wdt = rng.uniform(10, 22)
        dd.rounded_rectangle([x - wdt / 2, top - 5, x + wdt / 2, top + ln], radius=wdt / 2, fill=255)
    dma = np.asarray(dm.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255 * a
    rgb = rgb * (1 + 0.18 * dma[..., None])
    # wick
    wk = Image.new('L', (W2, H2), 0)
    ImageDraw.Draw(wk).line([(cx, top + 4), (cx + 2, top - 26)], fill=255, width=3)
    wka = np.asarray(wk, np.float32) / 255
    rgb = rgb * (1 - wka[..., None]) + np.array([0.05, 0.04, 0.03]) * wka[..., None]
    a = np.maximum(a, wka)
    # holder dish
    hm = Image.new('L', (W2, H2), 0)
    hd = ImageDraw.Draw(hm)
    hd.ellipse([10, h - 40, W2 - 10, h + 60], fill=255)
    hma = np.asarray(hm, np.float32) / 255
    clay = np.array([0.35, 0.22, 0.14]) * (0.7 + 0.4 * tex[..., None])
    rim_sh = np.clip((ys - (h - 40)) / 100, 0, 1)[:, None, None]
    clay = clay * (1.2 - 0.6 * rim_sh)
    rgb = rgb * (1 - hma[..., None]) + clay * hma[..., None]
    rgb = np.where(((ys[:, None] < h) & body)[..., None], np.asarray(rgb), rgb)
    # redraw body over dish front-top
    a = np.maximum(a, hma)
    save(to_rgba_img(rgb, a), name)
    json.dump(dict(wick=[cx + 2, top - 26], size=[W2, H2]), open(f'{CACHE}/{name}_meta.json', 'w'))


def make_quill():
    w, h = 1400, 420
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    # vane shape (feather) along x
    top = [(80, 210), (300, 120), (700, 60), (1100, 70), (1340, 160)]
    bot = [(1340, 175), (1100, 260), (700, 300), (350, 280), (160, 225)]
    poly = catmull(top + bot, 10, closed=True)
    d.polygon(poly, fill=255)
    ma = np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # barbs
    barb = 0.5 + 0.5 * np.sin((xx * 0.9 + np.abs(yy - 190) * 2.4) * 0.35)
    edge = fbm(h, w, 4, 5, 20)
    col = np.array([0.93, 0.9, 0.84]) * (0.55 + 0.35 * barb[..., None] + 0.2 * edge[..., None])
    col *= (0.6 + 0.4 * np.clip(1 - np.abs(yy - 190) / 140, 0, 1))[..., None]
    # shaft
    s = Image.new('L', (w, h), 0)
    ImageDraw.Draw(s).line([(0, 214), (1380, 168)], fill=255, width=9)
    sa = np.asarray(s, np.float32) / 255
    col = col * (1 - sa[..., None]) + np.array([0.85, 0.8, 0.7]) * sa[..., None]
    a = np.maximum(ma, sa)
    # nib dark
    nib = (xx < 70) & (np.abs(yy - 214) < 6)
    col[nib] = 0.05
    save(to_rgba_img(col, a), 'quill')


def make_inkpot():
    w, h = 360, 360
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([40, 110, 320, 340], radius=50, fill=255)
    d.rectangle([120, 50, 240, 130], fill=255)
    d.ellipse([110, 35, 250, 70], fill=255)
    ma = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    xs = np.arange(w, dtype=np.float32)
    u = (xs - 180) / 140
    sh = 0.3 + 0.7 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + 1.3 * np.exp(-((u + 0.45) / 0.1) ** 2)
    col = np.array([0.12, 0.10, 0.12]) * sh[None, :, None] * np.ones((h, 1, 1))
    save(to_rgba_img(col, ma), 'inkpot')


def sphere(r, color, L=(-0.5, -0.6, 0.62), spec=0.4, tex=None, squash=(1, 1), seed=0):
    S = int(2 * r + 4)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    x = (xx - S / 2) / (r * squash[0]); y = (yy - S / 2) / (r * squash[1])
    rr = x ** 2 + y ** 2
    m = np.clip((1 - rr) * r * 0.5, 0, 1)
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    Lv = np.array(L, np.float32); Lv /= np.linalg.norm(Lv)
    dif = np.clip(x * Lv[0] + y * Lv[1] + z * Lv[2], 0, 1)
    Hv = Lv + np.array([0, 0, 1]); Hv /= np.linalg.norm(Hv)
    sp = np.clip(x * Hv[0] + y * Hv[1] + z * Hv[2], 0, 1) ** 30 * spec
    c = np.array(color, np.float32)[None, None] * (0.18 + 0.95 * dif[..., None])
    if tex is not None:
        c *= tex[:S, :S, None]
    c += sp[..., None]
    return c, m


def paste(rgb, a, c, m, x, y):
    h, w = m.shape
    x, y = int(x - w / 2), int(y - h / 2)
    rgb[y:y + h, x:x + w] = rgb[y:y + h, x:x + w] * (1 - m[..., None]) + c * m[..., None]
    a[y:y + h, x:x + w] = np.maximum(a[y:y + h, x:x + w], m)


def make_bread(rgb, a, x, y, r, seed, hard=False):
    tex = 0.8 + 0.4 * fbm(int(2 * r + 4), int(2 * r + 4), seed, 5, 8)
    col = (0.62, 0.38, 0.16) if not hard else (0.48, 0.32, 0.17)
    c, m = sphere(r, col, tex=tex, squash=(1.0, 0.62), spec=0.15)
    # score/cracks
    S = m.shape[0]
    cr = Image.new('L', (S, S), 0)
    cd = ImageDraw.Draw(cr)
    rng = np.random.default_rng(seed)
    n = 3 if not hard else 6
    for k in range(n):
        x0 = S / 2 + rng.uniform(-0.5, 0.5) * r
        cd.line([(x0 - r * 0.2, S / 2 - r * 0.35), (x0 + r * 0.15, S / 2 + r * 0.1)], fill=255, width=max(2, int(r * 0.05)))
    cra = np.asarray(cr.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255 * m
    c = c * (1 - 0.55 * cra[..., None])
    if not hard:
        c = c + cra[..., None] * np.array([0.35, 0.3, 0.2])
    paste(rgb, a, c, m, x, y)


def make_tables():
    for nm, full in (('table_empty', False), ('table_full', True)):
        w, h = 1000, 1100
        rgb = np.zeros((h, w, 3), np.float32)
        a = np.zeros((h, w), np.float32)
        wood = tile_tex('Planks023A', 'Color', w, h, 0.4)
        wn = tile_tex('Planks023A', 'NormalGL', w, h, 0.4)
        wsh = shade_normal(wn, (-0.3, -0.7, 0.6), 1.3)
        wood = wood * np.array([0.75, 0.6, 0.48]) * 1.5 * wsh[..., None]
        # tabletop (trapezoid)
        tm = Image.new('L', (w, h), 0)
        td = ImageDraw.Draw(tm)
        td.polygon([(110, 520), (890, 520), (990, 690), (10, 690)], fill=255)
        tma = np.asarray(tm.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
        rgb = rgb * (1 - tma[..., None]) + wood * 1.05 * tma[..., None]
        # front edge
        fm = Image.new('L', (w, h), 0)
        ImageDraw.Draw(fm).rectangle([10, 690, 990, 750], fill=255)
        fma = np.asarray(fm, np.float32) / 255
        rgb = rgb * (1 - fma[..., None]) + wood * 0.55 * fma[..., None]
        # legs
        lm = Image.new('L', (w, h), 0)
        ld = ImageDraw.Draw(lm)
        for lx in (60, 900):
            ld.rectangle([lx, 750, lx + 50, 1090], fill=255)
        for lx in (170, 800):
            ld.rectangle([lx, 690, lx + 34, 1000], fill=255)
        lma = np.asarray(lm, np.float32) / 255
        rgb = rgb * (1 - lma[..., None]) + wood * 0.35 * lma[..., None]
        a = np.maximum.reduce([a, tma, fma, lma])
        rng = np.random.default_rng(3)
        if not full:
            # plate with hard bread crust, empty cup
            c, m = sphere(150, (0.42, 0.33, 0.26), squash=(1, 0.3), spec=0.1)
            paste(rgb, a, c, m, 430, 600)
            make_bread(rgb, a, 450, 585, 70, 11, hard=True)
            make_bread(rgb, a, 380, 600, 30, 12, hard=True)
            # cup
            cm = Image.new('L', (w, h), 0)
            ImageDraw.Draw(cm).polygon([(680, 470), (790, 470), (775, 610), (695, 610)], fill=255)
            cma = np.asarray(cm.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
            xs = np.arange(w, dtype=np.float32)
            sh = 0.35 + 0.8 * np.clip(1 - np.abs(xs - 715) / 70, 0, 1)
            rgb = rgb * (1 - cma[..., None]) + (np.array([0.40, 0.24, 0.15]) * sh[None, :, None]) * cma[..., None]
            a = np.maximum(a, cma)
            # crumbs
            for k in range(14):
                c, m = sphere(rng.uniform(3, 6), (0.5, 0.35, 0.18), spec=0)
                paste(rgb, a, c, m, rng.uniform(250, 650), rng.uniform(620, 670))
        else:
            # pitcher
            pm = Image.new('L', (w, h), 0)
            pts = [(760, 300), (800, 300), (810, 340), (870, 420), (880, 520), (850, 600), (710, 600), (680, 520), (690, 420), (750, 340)]
            ImageDraw.Draw(pm).polygon(catmull(pts, 8), fill=255)
            pma = np.asarray(pm.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
            xs = np.arange(w, dtype=np.float32)
            sh = 0.3 + 0.9 * np.clip(1 - np.abs(xs - 760) / 110, 0, 1)
            rgb = rgb * (1 - pma[..., None]) + (np.array([0.55, 0.30, 0.17]) * sh[None, :, None]) * pma[..., None]
            a = np.maximum(a, pma)
            # big plate
            c, m = sphere(230, (0.48, 0.38, 0.30), squash=(1, 0.28), spec=0.1)
            paste(rgb, a, c, m, 400, 610)
            # loaves
            make_bread(rgb, a, 300, 560, 95, 21)
            make_bread(rgb, a, 470, 545, 85, 22)
            # grapes cluster
            for k in range(26):
                gx = 560 + rng.normal(0, 28); gy = 600 + rng.uniform(-40, 40) + abs(gx - 560) * 0.2
                c, m = sphere(rng.uniform(15, 19), (0.30, 0.10, 0.28), spec=0.6)
                paste(rgb, a, c, m, gx, gy)
            # figs / pomegranates
            for (fx, fy, fr, fc) in ((180, 620, 42, (0.55, 0.12, 0.10)), (650, 640, 38, (0.62, 0.14, 0.10)), (250, 655, 30, (0.38, 0.22, 0.30))):
                c, m = sphere(fr, fc, spec=0.35)
                paste(rgb, a, c, m, fx, fy)
            # olives bowl
            c, m = sphere(70, (0.36, 0.24, 0.15), squash=(1, 0.45), spec=0.1)
            paste(rgb, a, c, m, 800, 640)
            for k in range(9):
                c, m = sphere(11, (0.22, 0.26, 0.10), spec=0.5)
                paste(rgb, a, c, m, 800 + rng.uniform(-40, 40), 625 + rng.uniform(-10, 8))
        save(to_rgba_img(rgb, a), nm)


def make_dark_wall(name, w=2400, h=3600):
    col = tile_tex('Bricks100', 'Color', w, h, 0.6)
    nrm = tile_tex('Bricks100', 'NormalGL', w, h, 0.6)
    sh = shade_normal(nrm, (0.1, -0.4, 0.8), 1.6)
    g = col.mean(-1, keepdims=True)
    rgb = (g * 0.6 + col * 0.4) * 0.5 * sh[..., None]
    rgb *= (0.6 + 0.5 * fbm(h, w, 9, 5, 3))[..., None]
    save(to_rgba_img(rgb), name)


def make_smoke():
    n = fbm(1024, 1024, 77, 7, 3, 0.6)
    n2 = fbm(1024, 1024, 78, 6, 6, 0.55)
    s = np.clip((n * 0.6 + n2 * 0.4 - 0.35) * 2.2, 0, 1)
    # make tileable by mirroring
    s = np.concatenate([s, s[:, ::-1]], 1)
    s = np.concatenate([s, s[::-1]], 0)
    np.save(f'{CACHE}/smoke.npy', s.astype(np.float16))


def make_desk():
    w, h = 2400, 700
    wood = tile_tex('Planks023A', 'Color', w, h, 0.5)
    wn = tile_tex('Planks023A', 'NormalGL', w, h, 0.5)
    sh = shade_normal(wn, (-0.3, -0.7, 0.6), 1.3)
    wood = wood * np.array([0.75, 0.6, 0.48]) * 1.4 * sh[..., None]
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(220, 0), (2180, 0), (2400, 520), (0, 520)], fill=255)
    top = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    fm = Image.new('L', (w, h), 0)
    ImageDraw.Draw(fm).rectangle([0, 520, 2400, 640], fill=255)
    fr = np.asarray(fm, np.float32) / 255
    ys = np.arange(h, dtype=np.float32)
    rgb = wood * (0.7 + 0.3 * (ys / 520))[:, None, None] * top[..., None] + wood * 0.45 * fr[..., None]
    a = np.maximum(top, fr)
    save(to_rgba_img(rgb, a), 'desk')


if __name__ == '__main__':
    import sys
    which = sys.argv[1:] or ['all']
    if 'all' in which or 'parch' in which:
        img, al = make_parchment(2200, 1500, 5, name='parch1')          # S1 writing parchment (landscape)
        save(shadow_from_alpha(al, 30, 0.8), 'parch1_sh')
        img, al = make_parchment(1900, 2600, 6, name='parch2')          # S5 greek word (portrait)
        save(shadow_from_alpha(al, 40, 0.8), 'parch2_sh')
        img, al = make_parchment(1900, 2700, 7, name='parch3')          # S7 lograr/atravesar
        save(shadow_from_alpha(al, 40, 0.8), 'parch3_sh')
    if 'all' in which or 'wood' in which:
        make_wood(3400, 3400, 'wood_table')
        make_dark_wall('dark_wall')
    if 'all' in which or 'cell' in which:
        make_cell()
    if 'all' in which or 'iron' in which:
        make_bars(); make_chains()
    if 'all' in which or 'props' in which:
        make_candle(); make_quill(); make_inkpot(); make_tables(); make_smoke(); make_desk()

