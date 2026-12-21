from common import *
from engine import *
import assets as A

# ------------------------------------------------------------------ helpers
_mem = {}


def mem(key, fn):
    if key not in _mem:
        _mem[key] = fn()
    return _mem[key]


def get(name, fn):
    return asset(name, fn)


def candle(fr, cam, X, Y, Z, t, scale=1.0, blur=0.0, light=2.2, radius=700, flare=0.6, seed=0, alpha=1.0):
    """candle standing with its base at (X,Y)"""
    body = get("candle", lambda: A.candle_body(90, 360))
    hold = get("holder", lambda: A.holder(220))
    fr.place(hold, X, Y, Z, cam, scale=scale, blur=blur, anchor=(0.5, 0.55), alpha=alpha)
    r = fr.place(body, X, Y - 10 * scale, Z, cam, scale=scale, blur=blur, anchor=(0.5, 1.0), alpha=alpha)
    # flame
    fl, anc = flame_img(t, seed, 1.0)
    wy = Y - 10 * scale - (400) * scale + 8 * scale
    fx, fy, s = fr.project(X, wy, Z, cam)
    fl_s = s * scale * 0.55
    fr.place(fl, X, wy, Z, cam, scale=scale * 0.55, blur=blur * 0.5, anchor=(anc[0] / fl.width, anc[1] / fl.height),
             add=True, alpha=alpha)
    flick = 1.0 + 0.10 * math.sin(t * 11.3 + seed) + 0.07 * math.sin(t * 17.9 + 2 * seed) + 0.05 * math.sin(t * 5.1)
    if alpha > 0.01:
        cy = fy - 60 * fl_s
        fr.lights.append((fx, cy, radius * s * scale, light * flick * alpha, (255, 196, 128)))
        fr.add_glow(fx, cy, 230 * fl_s * 2, 0.55 * flick * alpha, (255, 170, 90))
        fr.add_glow(fx, cy, 70 * fl_s * 2, 0.6 * flick * alpha, (255, 220, 160))
        if flare:
            fr.flare.append((fx, cy, flare * flick * alpha))
    return fx, fy - 60 * fl_s


def table(fr, cam, Y=520, Z=1150, blur=4, X=0, alpha=1.0):
    tb = get("table", A.b_table)
    fr.place(tb, X, Y, Z, cam, scale=1.05, blur=blur, anchor=(0.5, 0.35), alpha=alpha)


def coins_cluster(fr, cam, specs, t, blur_fn=None):
    for (name, r, n, seed, X, Y, Z, sc) in specs:
        st = get(name, lambda r=r, n=n, seed=seed: A.coin_stack(r, n, seed))
        b = blur_fn(Z) if blur_fn else 0
        sh = mem(("sh", name), lambda st=st: shadow_of(st, 10, 0.7))
        fr.place(sh, X + 14, Y + 8, Z, cam, scale=sc, blur=b, anchor=(0.5, 1.0))
        fr.place(st, X, Y, Z, cam, scale=sc, blur=b, anchor=(0.5, 1.0))


def dof(Zfocus, k=0.022, maxb=26):
    return lambda Z: min(maxb, abs(Z - Zfocus) * k)


def flash_env(t, t0, dur=0.5, peak=0.35):
    if t < t0:
        return 0.0
    x = (t - t0) / dur
    return peak * math.exp(-x * 3) if x < 3 else 0.0


# ================================================================== S1 HOOK
T_FREEZE1 = 2.72


def s1(fr, t):
    # camera: dolly toward parchment, freeze at 2.72
    tc = min(t, T_FREEZE1) + max(0, t - 3.35) * 0.35
    hx, hy, hr = handheld(t, 1.0, 1)
    if T_FREEZE1 <= t < 3.35:
        hx, hy, hr = handheld(T_FREEZE1, 1.0, 1)
        # impact shake
        k = math.exp(-(t - T_FREEZE1) * 9)
        hx += 6 * k * math.sin(t * 70)
        hy += 4 * k * math.cos(t * 63)
    cam = Cam(-40 + tc * 18 + hx, 60 + tc * 10 + hy, -120 + ease(tc / 4.0) * 380, -1.5 + tc * 0.4 + hr)
    fr.amb = 0.26
    table(fr, cam, Y=430, Z=1250, blur=3)
    candle(fr, cam, -360, 60, 1260, t, scale=1.15, blur=3.5, light=2.4, radius=900)
    # parchment + ink
    P = mem("s1parch", lambda: _s1_parch())
    pimg, pink, order, info, crack, cpoly = P
    sh = mem("s1psh", lambda: shadow_of(pimg, 22, 0.85))
    focusZ = 1000
    fd = dof(focusZ, 0.03)
    fr.place(sh, 30, 230, 1000, cam, scale=1.0, blur=fd(1000), rot=-4)
    # compose ink with write-on & crack
    prog = seg(t, 0.05, 2.35)
    comp = pimg.copy()
    ia = np.asarray(pink, np.float32) / 255
    alpha = ia[..., 3] * clamp01((prog * 1.02 - order) * 30)
    cp = seg(t, T_FREEZE1 + 0.02, T_FREEZE1 + 0.55)
    inkrgb = ia[..., :3].copy()
    if cp > 0:
        alpha = alpha * (1 - crack * cp * 0.95)
        inkrgb = inkrgb * (1 - 0.25 * cp) + 0.25 * cp * np.array([0.32, 0.27, 0.22])
    inkl = to_img(inkrgb, alpha)
    if cp > 0:
        # split along main crack
        mtop = Image.new("L", inkl.size, 0)
        ImageDraw.Draw(mtop).polygon(cpoly, fill=255)
        top = Image.new("RGBA", inkl.size, (0, 0, 0, 0))
        top.paste(inkl, (0, 0), mtop)
        bot = Image.new("RGBA", inkl.size, (0, 0, 0, 0))
        bot.paste(inkl, (0, 0), ImageChops.invert(mtop))
        off = 4 * cp
        comp.alpha_composite(top, (int(-off * 0.6), int(-off)))
        comp.alpha_composite(bot, (int(off * 0.5), int(off * 0.7)))
        # crack lines
        cl = mem("s1cracklines", lambda: _s1_cracklines(pimg.size))
        n = max(2, int(len(cl[0]) * min(1, cp * 1.3)))
        dd = ImageDraw.Draw(comp)
        for line in cl:
            nn = max(2, int(len(line) * min(1, cp * 1.3)))
            dd.line(line[:nn], fill=(40, 26, 14, 230), width=3)
            dd.line([(x + 1, y + 2) for x, y in line[:nn]], fill=(255, 240, 210, 120), width=1)
    else:
        comp.alpha_composite(inkl)
    fr.place(comp, 0, 200, 1000, cam, scale=1.0, blur=fd(1000), rot=-4)
    # coins
    coins_cluster(fr, cam, [
        ("st9", 70, 9, 1, -330, 520, 960, 1.0),
        ("st5", 70, 5, 2, -200, 560, 930, 1.0),
        ("st12", 64, 12, 3, 360, 420, 1080, 1.0),
        ("st3", 60, 3, 4, 250, 520, 1000, 1.0),
        ("st14", 80, 14, 6, 420, 900, 640, 1.0),
        ("st7", 80, 7, 7, -480, 880, 600, 1.0),
    ], t, fd)
    # single coins on table glint
    for i, (x, y, z) in enumerate(((120, 520, 990), (-60, 580, 980), (520, 600, 1000))):
        c = get("coin1_%d" % i, lambda i=i: A.coin_stack(46, 1, 10 + i))
        fr.place(c, x, y, z, cam, blur=fd(z), anchor=(0.5, 1))
        gx, gy, s = fr.project(x + 10, y - 20, z, cam)
        tw = max(0, math.sin(t * 2.1 + i * 2.3)) ** 8
        fr.add_glow(gx, gy, 40, 0.5 * tw, (255, 220, 150))
    fr.rays = 0.55
    fr.ray_origin = (W * 0.1, -300)
    fr.ray_angle = -18
    fr.dust = 0.9
    fr.smoke = 0.6
    fr.flash = flash_env(t, T_FREEZE1, 0.35, 0.22)
    fr.desat = 0.35 * math.exp(-max(0, t - T_FREEZE1) * 2.5) if t >= T_FREEZE1 else 0
    return cam


def _s1_parch():
    w, h = 980, 640
    pimg = parch_img(w, h, seed=11)
    f = font("hand", 58)
    lines = ["El dinero es la raíz", "de todos los males"]
    m, info = text_mask(lines, f, 130, align="center", width=w - 140, pad=70)
    # center mask in parchment
    mm = Image.new("L", (w, h), 0)
    ox, oy = (w - m.width) // 2, (h - m.height) // 2 + 10
    mm.paste(m, (ox, oy))
    info = [(a + ox, b + ox, c + oy, d + oy) for (a, b, c, d) in info]
    a = np.asarray(mm, np.float32) / 255
    n = fnoise(w, h, 6, 2, 3)
    a = a * (0.8 + 0.2 * n)
    ink = np.ones((h, w, 3), np.float32) * np.array([0.10, 0.07, 0.05])
    pink = to_img(ink, a)
    order = ink_order(info, (w, h))
    cr = A.crackle(w, h, 7, 700, 1.4)
    # main crack polygon (top piece)
    rng = np.random.RandomState(2)
    pts = []
    x = 0
    y = h * 0.58
    while x < w:
        pts.append((x, y))
        x += rng.uniform(20, 45)
        y += rng.uniform(-18, 14) - 1.2
    pts.append((w, y))
    poly = [(0, 0), (w, 0)] + pts[::-1]
    _s1_main[:] = pts
    return pimg, pink, order, info, cr, poly


_s1_main = []


def _s1_cracklines(size):
    w, h = size
    rng = np.random.RandomState(9)
    main = [(x, y) for x, y in _s1_main if 70 < x < w - 60]
    lines = [main]
    for k in range(4):
        i = rng.randint(2, len(main) - 2)
        x, y = main[i]
        br = [(x, y)]
        ang = rng.uniform(-1.2, 1.2) + (math.pi / 2 if k % 2 else -math.pi / 2)
        for j in range(8):
            x += math.cos(ang) * rng.uniform(10, 22)
            y += math.sin(ang) * rng.uniform(10, 22)
            ang += rng.uniform(-0.5, 0.5)
            br.append((x, y))
        lines.append(br)
    return lines


# ================================================================== S2 ECHO SILHOUETTES

def _church():
    w, h = 1700, 2300
    im, d, S = sil_canvas(w, h)
    # pulpit + preacher
    figure(d, 850 * S, 1560 * S, 820 * S, "modern")
    d.polygon([(560 * S, 1250 * S), (1140 * S, 1250 * S), (1060 * S, 1800 * S), (640 * S, 1800 * S)], fill=255)
    d.rectangle([520 * S, 1200 * S, 1180 * S, 1265 * S], fill=255)
    d.rectangle([600 * S, 1800 * S, 1100 * S, 1880 * S], fill=255)
    # raised arm gesture
    d.polygon([(970 * S, 950 * S), (1180 * S, 820 * S), (1205 * S, 850 * S), (995 * S, 1000 * S)], fill=255)
    return sil_finish(im, w, h, rim=(220, 176, 100), rim_dir=(0.2, -1), rim_w=6)


def _church_bg():
    w, h = 2200, 2600
    rgb = np.zeros((h, w, 3), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb += np.array([0.03, 0.05, 0.09])
    a = np.ones((h, w), np.float32)
    img = to_img(rgb, a)
    d = ImageDraw.Draw(img)
    # arched windows glowing
    for cx in (500, 1100, 1700):
        win = Image.new("L", (w, h), 0)
        wd = ImageDraw.Draw(win)
        wd.rounded_rectangle([cx - 150, 500, cx + 150, 1500], radius=150, fill=255)
        wa = np.asarray(win.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
        glow = blur_arr(wa, 60)
        col = np.array([0.95, 0.72, 0.38], np.float32)
        base = np.asarray(img, np.float32) / 255
        mull = ((np.abs(xx - cx) < 8) | (np.abs(yy - 1000) < 8)) * wa
        base[..., :3] += (wa * 0.85 * (1 - mull) + glow * 0.45)[..., None] * col * (0.6 + 0.4 * (1 - (yy - 500) / 1000))[..., None]
        img = to_img(base[..., :3], base[..., 3])
    # pillars
    pil = Image.new("L", (w, h), 0)
    pd = ImageDraw.Draw(pil)
    for cx in (800, 1400):
        pd.rectangle([cx - 70, 300, cx + 70, h], fill=255)
    pil = sil_finish(pil.resize((w * 2, h * 2)), w, h, fill=(6, 10, 18), rim=(150, 120, 70), rim_dir=(-1, 0), rim_w=4)
    img.alpha_composite(pil)
    return img


def _pews():
    w, h = 2400, 700
    im, d, S = sil_canvas(w, h)
    rng = np.random.RandomState(4)
    for row in range(2):
        y = (330 + row * 200) * S
        d.rectangle([0, y, w * S, y + 260 * S], fill=255)
        for i in range(9):
            x = (rng.uniform(-50, 50) + 150 + i * 260) * S
            r = rng.uniform(55, 70) * S
            d.ellipse([x - r, y - 2.3 * r, x + r, y - 0.1 * r], fill=255)
            d.ellipse([x - 1.8 * r, y - 0.9 * r, x + 1.8 * r, y + 1.5 * r], fill=255)
    return sil_finish(im, w, h, fill=(4, 7, 12), rim=(200, 160, 90), rim_dir=(0, -1), rim_w=5)


def _family():
    w, h = 1900, 1300
    im, d, S = sil_canvas(w, h)
    # table
    d.rectangle([250 * S, 820 * S, 1650 * S, 880 * S], fill=255)
    d.rectangle([330 * S, 880 * S, 370 * S, 1280 * S], fill=255)
    d.rectangle([1530 * S, 880 * S, 1570 * S, 1280 * S], fill=255)
    # seated people (upper body) around
    for (x, hh, k) in ((420, 520, "robe"), (760, 600, "modern"), (1120, 430, "modern"), (1460, 560, "robe")):
        figure(d, x * S, 1180 * S, hh * 1.0 * S * 1.25, "modern")
    # lamp cord
    d.line([(950 * S, 0), (950 * S, 300 * S)], fill=255, width=6 * S)
    d.polygon([(860 * S, 360 * S), (1040 * S, 360 * S), (990 * S, 290 * S), (910 * S, 290 * S)], fill=255)
    return sil_finish(im, w, h, rim=(230, 180, 100), rim_dir=(0, -1), rim_w=6)


def _family_empty():
    w, h = 1900, 1300
    im, d, S = sil_canvas(w, h)
    d.rectangle([250 * S, 820 * S, 1650 * S, 880 * S], fill=255)
    d.rectangle([330 * S, 880 * S, 370 * S, 1280 * S], fill=255)
    d.rectangle([1530 * S, 880 * S, 1570 * S, 1280 * S], fill=255)
    for x in (420, 760, 1120, 1460):
        d.rectangle([(x - 70) * S, 560 * S, (x - 45) * S, 1280 * S], fill=255)
        d.rectangle([(x + 45) * S, 560 * S, (x + 70) * S, 1280 * S], fill=255)
        d.rectangle([(x - 70) * S, 560 * S, (x + 70) * S, 600 * S], fill=255)
        d.rectangle([(x - 70) * S, 680 * S, (x + 70) * S, 700 * S], fill=255)
        d.rectangle([(x - 80) * S, 960 * S, (x + 80) * S, 1000 * S], fill=255)
    d.line([(950 * S, 0), (950 * S, 300 * S)], fill=255, width=6 * S)
    d.polygon([(860 * S, 360 * S), (1040 * S, 360 * S), (990 * S, 290 * S), (910 * S, 290 * S)], fill=255)
    return sil_finish(im, w, h, rim=(230, 180, 100), rim_dir=(0, -1), rim_w=6)


def _house_bg():
    w, h = 2400, 2400
    img = Image.new("RGBA", (w, h), (10, 14, 22, 255))
    d = ImageDraw.Draw(img)
    # window with night blue + warm wall glow
    win = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(win)
    wd.rectangle([1500, 600, 2000, 1300], fill=(40, 60, 100, 255))
    wd.rectangle([1740, 600, 1760, 1300], fill=(10, 14, 22, 255))
    wd.rectangle([1500, 940, 2000, 960], fill=(10, 14, 22, 255))
    img.alpha_composite(win.filter(ImageFilter.GaussianBlur(2)))
    # picture frames
    d.rectangle([400, 700, 800, 1000], outline=(60, 46, 30, 255), width=14)
    return img


def _street_bg():
    w, h = 2800, 2400
    img = Image.new("RGBA", (w, h), (8, 12, 22, 255))
    rng = np.random.RandomState(8)
    im, d, S = sil_canvas(w, h, 1)
    x = 0
    wins = []
    while x < w:
        bw = rng.uniform(220, 420)
        bh = rng.uniform(700, 1500)
        d.rectangle([x, h - 300 - bh, x + bw, h], fill=255)
        for i in range(int(bw // 70)):
            for j in range(int(bh // 110)):
                if rng.rand() < 0.35:
                    wins.append((x + 30 + i * 70, h - 300 - bh + 40 + j * 110))
        x += bw + rng.uniform(0, 40)
    b = sil_finish(im, w, h, fill=(10, 14, 24), rim=(120, 100, 70), rim_dir=(0, -1), rim_w=3)
    img.alpha_composite(b)
    d2 = ImageDraw.Draw(img)
    for (wx, wy) in wins:
        c = rng.uniform(0.5, 1)
        d2.rectangle([wx, wy, wx + 34, wy + 54], fill=(int(220 * c), int(160 * c), int(80 * c), 255))
    return img


def _walker(seed, kind="modern"):
    w, h = 300, 900
    im, d, S = sil_canvas(w, h)
    figure(d, 150 * S, 880 * S, 840 * S, kind)
    return sil_finish(im, w, h, rim=(220, 170, 90), rim_dir=(-1, -0.3), rim_w=5)


def _lamp_post():
    w, h = 300, 1600
    im, d, S = sil_canvas(w, h)
    d.rectangle([140 * S, 200 * S, 160 * S, 1600 * S], fill=255)
    d.polygon([(100 * S, 120 * S), (200 * S, 120 * S), (180 * S, 220 * S), (120 * S, 220 * S)], fill=255)
    d.rectangle([115 * S, 1500 * S, 185 * S, 1600 * S], fill=255)
    return sil_finish(im, w, h, rim=(240, 190, 110), rim_dir=(0, -1), rim_w=4)


def echo(fr, cam, t, t0, X=0, Y=420, Z=900):
    e = get("echo", A.b_echo_text)
    a = seg(t, t0 + 0.05, t0 + 0.45)
    for k, (sc, al, bl) in enumerate(((1.0, 0.9, 0), (1.12, 0.35, 3), (1.26, 0.16, 6))):
        drift = (t - t0) * (8 + k * 10)
        fr.place(e, X, Y - drift * 0.4, Z - k * 40, cam, scale=sc + (t - t0) * 0.02 * k, alpha=a * al, blur=bl)


def s2(fr, t, sub=None):
    hx, hy, hr = handheld(t, 1.2, 2)
    if sub is None:
        sub = 0 if t < 7.45 else (1 if t < 8.35 else 2)
    if sub == 0:
        lt = t - 4.45
        cam = Cam(-120 + lt * 70 + hx, 40 + hy, -150 + lt * 40, -1 + lt * 0.5 + hr)
        bg = get("church_bg", _church_bg)
        fr.place(bg, 0, -150, 1900, cam, scale=1.0, blur=10)
        fr.place(get("church", _church), 0, 260, 1150, cam, scale=0.95, blur=1)
        fr.place(get("pews", _pews), 80, 1250, 650, cam, scale=1.0, blur=12)
        fr.lights.append((W * 0.5, H * 0.2, 1400, 1.2, (255, 200, 130)))
        fr.amb = 0.55
        fr.rays = 1.0
        fr.ray_origin = (W * 0.55, -100)
        fr.ray_angle = 8
        echo(fr, cam, t, 4.45, 0, 380, 850)
    elif sub == 1:
        lt = t - 7.45
        cam = Cam(160 - lt * 120 + hx, 60 + hy, -100 + lt * 60, 1 + hr)
        fr.place(get("house_bg", _house_bg), 0, 0, 1900, cam, blur=12)
        fr.place(get("family", _family), 0, 150, 1100, cam, scale=1.0, blur=1)
        lx, ly, s = fr.project(0, 150 - 650 + 330, 1100, cam)
        fr.lights.append((lx, ly, 900, 2.2, (255, 190, 110)))
        fr.add_glow(lx, ly + 10, 260, 0.7, (255, 190, 110))
        fr.amb = 0.4
        fr.rays = 0.4
        fr.ray_origin = (lx, ly)
        fr.ray_angle = 0
        echo(fr, cam, t, 7.45, 0, 420, 850)
    else:
        lt = t - 8.35
        cam = Cam(-200 + lt * 160 + hx, 0 + hy, -100 + lt * 50, -0.5 + hr)
        fr.place(get("street_bg", _street_bg), 0, -250, 2000, cam, blur=8)
        lp = get("lamp", _lamp_post)
        fr.place(lp, 380, 700, 1150, cam, anchor=(0.5, 1), blur=2)
        lx, ly, s = fr.project(380, 700 - 1600 + 170, 1150, cam)
        fr.lights.append((lx, ly, 900, 2.0, (255, 196, 120)))
        fr.add_glow(lx, ly, 200, 0.8, (255, 200, 120))
        for i, (x0, z, sp, sc) in enumerate(((-500, 1100, 90, 0.85), (300, 1050, -70, 0.8), (-100, 1000, 60, 0.9), (700, 650, -240, 1.0))):
            wk = get("walker%d" % i, lambda i=i: _walker(i))
            bob = abs(math.sin((t + i) * 6)) * 6
            fr.place(wk, x0 + sp * lt * 2, 760 - bob, z, cam, scale=sc, anchor=(0.5, 1), blur=(14 if z < 800 else 1))
        fr.amb = 0.5
        fr.rays = 0.3
        fr.ray_origin = (lx, ly)
        fr.ray_angle = 0
        echo(fr, cam, t, 8.35, 0, 400, 850)
    fr.dust = 0.6
    fr.smoke = 0.7
    return cam


# ================================================================== BIBLE scenes
def bible():
    return get("bible", lambda: _bible_build())


def bmeta():
    bible()
    return mem("bmeta", lambda: json.load(open(f"{CACHE}/bible_meta.json")))


def _bible_build():
    im, meta = bible_image()
    json.dump(meta, open(f"{CACHE}/bible_meta.json", "w"))
    return im


BK = 0.5  # bible world scale


def b2w(px, py):
    """bible image px -> world coords (bible centered at 0,0 at scale BK)"""
    bw, bh = bmeta()["size"]
    return (px - bw / 2) * BK, (py - bh / 2) * BK


def v_overlay(verse=10, words_range=None, key="v10gold"):
    """gold glowing overlay of verse words on transparent bible-size image"""
    def build():
        meta = bmeta()
        bw, bh = meta["size"]
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        fnt = font("garamond", 46)
        fnum = font("garamond_b", 30)
        ws = [w for w in meta["words"] if w["v"] == verse]
        if words_range:
            ws = ws[words_range[0]:words_range[1]]
        for w in ws:
            f = fnum if w["k"] == "#" else fnt
            d.text((w["x"], w["y"] + (-6 if w["k"] == "#" else 0)), w["t"], font=f, fill=(196, 146, 52, 255))
        g = im.filter(ImageFilter.GaussianBlur(9))
        out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        out.alpha_composite(g)
        out.alpha_composite(g)
        out.alpha_composite(im)
        return out
    return get(key, build)


def word_box(verse, idx):
    ws = [w for w in bmeta()["words"] if w["v"] == verse]
    return ws[idx]


def bible_scene(fr, cam, t, blur=0.0, candle_pos=(-980, -420), v10=0.0, ov=None, ova=0.0):
    table(fr, cam, Y=380, Z=1100, blur=4 + blur * 0.5)
    b = bible()
    sh = mem("bsh", lambda: shadow_of(b, 30, 0.9))
    fr.place(sh, 30, 40, 1000, cam, scale=BK, blur=blur)
    fr.place(b, 0, 0, 1000, cam, scale=BK, blur=blur)
    if v10 > 0:
        fr.place(v_overlay(), 0, 0, 1000, cam, scale=BK, blur=blur, alpha=v10)
    if ov is not None and ova > 0:
        fr.place(ov, 0, 0, 1000, cam, scale=BK, blur=blur, alpha=ova)
    cx, cy = candle_pos
    return candle(fr, cam, cx, cy, 960, t, scale=1.2, blur=max(2, blur), light=2.4, radius=1100)


def s3(fr, t):
    lt = t - 9.3
    hx, hy, hr = handheld(t, 0.8, 3)
    meta = bmeta()
    w0 = word_box(10, 0)
    tx, ty = b2w(w0["x"] + 230, w0["y"] + 60)
    k = ease(min(1, max(0, (lt - 0.2) / 4.6)))
    cam = Cam(lerp(60, tx, k) + hx, lerp(80, ty + 40, k) + hy, lerp(-900, 520, k), lerp(-3, 0.5, k) + hr)
    fr.amb = 0.42
    v10 = seg(t, 12.4, 13.6) * 0.95
    bible_scene(fr, cam, t, blur=0, v10=v10)
    # big title 1 Timoteo 6:10 (screen space, glowing gold)
    ti = get("title_1tim", lambda: A.gold_text("1 Timoteo 6:10", font("cinzel_b", 150), glow=16))
    a = seg(t, 11.3, 11.9) * (1 - seg(t, 14.2, 14.6))
    if a > 0:
        scam = Cam(0, 0, 0, 0)
        sc = min(1.0, 980 / ti.width) * (0.94 + 0.06 * ease(min(1, (t - 11.3) / 2.5)))
        fr.place(ti, 0, -300, 1000, scam, scale=sc, alpha=a)
        fr.add_glow(W / 2, 660, 520, 0.30 * a, (255, 190, 100))
    fr.rays = 0.7
    fr.ray_origin = (W * 0.15, -200)
    fr.ray_angle = -15
    fr.dust = 0.8
    fr.smoke = 0.5
    return cam


# ================================================================== S4 PABLO

def _paul():
    w, h = 1400, 1500
    im, d, S = sil_canvas(w, h)
    s = S
    # seated figure profile facing right, leaning forward
    # head
    d.ellipse([430 * s, 260 * s, 590 * s, 440 * s], fill=255)
    # hood / hair & beard
    d.ellipse([400 * s, 240 * s, 580 * s, 420 * s], fill=255)
    d.polygon([(540 * s, 380 * s), (600 * s, 400 * s), (590 * s, 480 * s), (520 * s, 470 * s)], fill=255)
    # back & robe
    d.polygon([(420 * s, 380 * s), (560 * s, 430 * s), (700 * s, 560 * s), (760 * s, 820 * s), (700 * s, 1100 * s),
               (720 * s, 1380 * s), (300 * s, 1380 * s), (300 * s, 1000 * s), (330 * s, 640 * s)], fill=255)
    # arm extended to desk
    d.polygon([(560 * s, 520 * s), (700 * s, 600 * s), (980 * s, 820 * s), (1010 * s, 880 * s), (960 * s, 900 * s),
               (660 * s, 720 * s), (540 * s, 650 * s)], fill=255)
    d.ellipse([975 * s, 840 * s, 1045 * s, 900 * s], fill=255)
    # quill in hand
    d.polygon([(1010 * s, 870 * s), (1150 * s, 600 * s), (1175 * s, 610 * s), (1030 * s, 880 * s)], fill=255)
    # stool
    d.rectangle([280 * s, 1280 * s, 760 * s, 1330 * s], fill=255)
    d.rectangle([310 * s, 1330 * s, 350 * s, 1500 * s], fill=255)
    d.rectangle([690 * s, 1330 * s, 730 * s, 1500 * s], fill=255)
    return sil_finish(im, w, h, rim=(232, 182, 104), rim_dir=(1, -0.4), rim_w=7)


def _desk():
    w, h = 1800, 700
    wood = tex_scaled("Wood066", "Color", (w, h), 0.8)
    lum = wood.mean(2)
    t = clamp01(0.3 + 0.8 * (lum - lum.mean()))
    rgb = gradient_map(t, [(0, (10, 6, 4)), (0.5, (48, 30, 18)), (1, (120, 82, 50))])
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    rgb *= (0.5 + 0.6 * (1 - yy))
    a = np.ones((h, w), np.float32)
    im = to_img(rgb, a)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 14], fill=(150, 110, 70, 255))
    return im


def _paul_parch():
    w, h = 1000, 640
    pimg = parch_img(w, h, seed=41)
    f = font("hand", 50)
    lines = ["El amor al dinero es", "la raíz de todos los males"]
    m, info = text_mask(lines, f, 120, align="left", pad=60)
    mm = Image.new("L", (w, h), 0)
    ox, oy = (w - m.width) // 2 - 10, 120
    mm.paste(m, (ox, oy))
    info = [(a + ox, b + ox, c + oy + 20, d + oy + 20) for (a, b, c, d) in info]
    a = np.asarray(mm, np.float32) / 255 * (0.8 + 0.2 * fnoise(w, h, 6, 2, 5))
    pink = to_img(np.ones((h, w, 3), np.float32) * np.array([0.09, 0.06, 0.04]), a)
    order = ink_order(info, (w, h))
    return pimg, pink, order, info


T_WRITE0, T_WRITE1 = 16.55, 19.45


def s4(fr, t):
    lt = t - 14.6
    hx, hy, hr = handheld(t, 0.9, 4)
    k = ease(min(1, max(0, (lt - 0.6) / 2.4)))
    # parchment lies on desk ~ world (300, 300) Z=1000 ; paul at Z=1250
    P_ = mem("pparch", _paul_parch)
    pp_ = min(1, max(0, (t - T_WRITE0) / (T_WRITE1 - T_WRITE0)))
    penx_ = ink_pos(P_[3], pp_)[0] - 500
    cam = Cam(lerp(-120, 300, k) + hx + penx_ * 0.3 * k, lerp(-150, 330, k) + hy, lerp(-500, 130, k) + lt * 10, lerp(2, -1, k) + hr)
    fr.amb = 0.3
    wall = get("wall", A.b_wall)
    fr.place(wall, 0, -300, 2100, cam, scale=2.6, blur=8)
    # window glow on wall (moonlight)
    wx, wy, s = fr.project(-700, -900, 2100, cam)
    fr.add_glow(wx, wy, 520 * s, 0.25, (120, 150, 220))
    focus_paul = 1 - seg(t, 15.9, 16.6)  # rack focus to parchment
    bpaul = lerp(10, 0.5, focus_paul)
    bparch = lerp(0, 8, focus_paul)
    fr.place(get("paul", _paul), -260, 520, 1300, cam, scale=1.0, anchor=(0.5, 1.0), blur=bpaul)
    fr.place(get("desk", _desk), 150, 240, 1080, cam, scale=1.0, anchor=(0.5, 0.0), blur=bparch * 0.6)
    candle(fr, cam, 620, 260, 1060, t, scale=1.0, blur=bparch * 0.5 + 1, light=2.6, radius=1000)
    # parchment (perspective squashed) on desk
    P = mem("pparch", _paul_parch)
    pimg, pink, order, info = P
    prog = seg(t, T_WRITE0, T_WRITE1) if t < T_WRITE1 else 1.0
    # linear rather than eased for handwriting
    prog = min(1, max(0, (t - T_WRITE0) / (T_WRITE1 - T_WRITE0)))
    comp = pimg.copy()
    ia = np.asarray(pink, np.float32) / 255
    al = ia[..., 3] * clamp01((prog - order) * 40)
    comp.alpha_composite(to_img(ia[..., :3], al))
    sq = comp.resize((comp.width, int(comp.height * 0.62)), Image.BICUBIC)
    shp = mem("pparch_sh", lambda: shadow_of(sq, 14, 0.8))
    fr.place(shp, 315, 340, 1000, cam, blur=bparch * 0.8)
    fr.place(sq, 300, 330, 1000, cam, blur=bparch * 0.8)
    # quill writing by itself
    q = get("feather", A.b_feather)
    px, py = ink_pos(info, prog)
    if prog >= 1:
        lift = seg(t, T_WRITE1, T_WRITE1 + 0.5)
    else:
        lift = 0
    jitter = math.sin(t * 40) * 3 if 0 < prog < 1 else 0
    wxq = 300 + (px - pimg.width / 2)
    wyq = 330 + (py - pimg.height / 2) * 0.62 - 6 - lift * 60 + jitter
    if t > 15.6:
        qa = seg(t, 15.7, 16.3)
        qsh = mem("qsh", lambda: shadow_of(q, 8, 0.6))
        fr.place(qsh, wxq + 40, wyq + 30, 1000, cam, scale=0.55, rot=-32, anchor=(0.5, 1.0), alpha=qa * 0.8, blur=bparch)
        fr.place(q, wxq, wyq, 995, cam, scale=0.55, rot=-32, anchor=(0.5, 1.0), alpha=qa, blur=bparch * 0.7)
    fr.rays = 0.5
    fr.ray_origin = (W * 0.05, H * 0.15)
    fr.ray_angle = -60
    fr.dust = 0.8
    fr.smoke = 0.8
    return cam


# ================================================================== S5 EL AMOR AL
T_AMOR = 20.76


def _amor_ink():
    f = font("script", 112)
    m, info = text_mask(["EL AMOR AL"], f, 130, pad=30)
    return m, info


def _closeup_page():
    w, h = 1500, 2150
    rgb, a, _ = parchment(w, h, 51, tone="bible", margin=2, rough=0.05, creases=0)
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    rgb *= (0.62 + 0.38 * smooth(0, 0.22, xx))[..., None]
    img = to_img(rgb, np.ones((h, w), np.float32))
    d = ImageDraw.Draw(img)
    f = font("garamond", 80)
    fn = font("garamond_b", 50)
    lh = 116
    X = 160
    col = (34, 26, 20, 255)
    fade = (34, 26, 20, 140)
    m, info = _amor_ink()
    gap_w = m.width - 30
    rows = [("", "que hunden a los hombres en", fade), ("", "destrucción y perdición;", fade),
            ("10", "porque raíz de todos los", col), ("GAP", "", col),
            ("", "el cual codiciando algunos,", col), ("", "se extraviaron de la fe, y", col),
            ("", "fueron traspasados de", col), ("", "muchos dolores.", col),
            ("11", "Mas tú, oh hombre de Dios,", fade), ("", "huye de estas cosas, y sigue", fade),
            ("", "la justicia, la piedad, la fe,", fade), ("", "el amor, la paciencia, la", fade),
            ("", "mansedumbre.", fade), ("12", "Pelea la buena batalla de", fade), ("", "la fe, echa mano de la vida", fade)]
    y = 130
    meta = {}
    for num, txt, c in rows:
        if num == "GAP":
            d.text((X, y), "males es", font=f, fill=c)
            gx = X + d.textlength("males es ", font=f)
            d.text((gx + gap_w, y), "dinero,", font=f, fill=c)
            meta["gap"] = (gx, y, gap_w, lh)
            meta["din"] = (gx + gap_w, y, d.textlength("dinero,", font=f))
        elif num:
            d.text((X - 10, y + 8), num, font=fn, fill=(150, 100, 40, c[3]))
            d.text((X + 70, y), txt, font=f, fill=c)
        else:
            d.text((X, y), txt, font=f, fill=c)
        y += lh
    _cp_meta.update(meta)
    json.dump(_cp_meta, open(f"{CACHE}/cp_meta.json", "w"))
    return img


_cp_meta = {}


def cp_meta():
    return mem("cpm", lambda: (get("closeup_page", _closeup_page), json.load(open(f"{CACHE}/cp_meta.json")))[1])


def s5(fr, t):
    lt = t - 19.65
    page = get("closeup_page", _closeup_page)
    cm = cp_meta()
    gx, gy, gw, glh = cm["gap"]
    M = mem("amorink", _amor_ink)
    m, info = M
    # world: page centered at 0,0 at Z=1000 scale 1
    tgx, tgy = gx + gw * 0.5 - page.width / 2 + 40, gy + 60 - page.height / 2
    hx, hy, hr = handheld(t, 0.5, 5)
    frozen = t < T_AMOR
    if frozen:
        cam = Cam(tgx - 30 + hx * 0.3, tgy + 120 + hy * 0.3, -40 + lt * 6, -1.5)
    else:
        k = ease(min(1, (t - T_AMOR) / 4.0))
        punch = 50 * math.exp(-(t - T_AMOR) * 6)
        cam = Cam(tgx - 30 + 30 * k + hx, tgy + 120 - 40 * k + hy, -33 + punch + 150 * k, -1.5 + 1.5 * k + hr)
    fr.amb = 0.34
    rf = seg(t, T_AMOR - 0.05, T_AMOR + 0.45)
    pb = lerp(9, 0, rf)
    cb = lerp(0, 22, rf)
    fr.place(page, 0, 0, 1000, cam, blur=pb)
    ix = gx - page.width / 2 + gw / 2 + 34
    iy = gy - page.height / 2 + 58
    p = min(1, max(0, (t - T_AMOR) / 1.0))
    if p > 0:
        order = mem("amorord", lambda: ink_order(info, m.size))
        a = np.asarray(m, np.float32) / 255 * clamp01((p - order) * 30)
        gl = blur_arr(a, 8)
        glow_k = 0.6 + 0.4 * seg(t, 22.2, 23.0) * (0.8 + 0.2 * math.sin(t * 4))
        rgb = np.ones(a.shape + (3,), np.float32) * np.array([0.86, 0.66, 0.26])
        rgb = rgb * a[..., None] + np.array([1.0, 0.72, 0.3]) * (1 - a[..., None])
        im = to_img(rgb, clamp01(a + gl * glow_k))
        fr.place(im, ix, iy, 998, cam, scale=1.0, rot=-1.5, blur=pb)
        sx, sy, s = fr.project(ix, iy, 998, cam)
        fr.add_glow(sx, sy, 460, 0.22 * p * glow_k, (255, 190, 90))
        if p < 1:
            px, py = ink_pos(info, p)
            qx, qy, s = fr.project(ix + (px - m.width / 2), iy + (py - m.height / 2), 998, cam)
            fr.add_glow(qx, qy, 70, 1.0, (255, 225, 160))
    if t > 22.2:
        dx_, dy_, dw = cm["din"]
        sx, sy, s = fr.project(dx_ + dw / 2 - page.width / 2, dy_ + 60 - page.height / 2, 1000, cam)
        fr.add_glow(sx, sy, 300, 0.2 * seg(t, 22.2, 23.0), (255, 190, 90))
    coins_cluster(fr, cam, [("st9", 70, 9, 1, tgx - 330, tgy + 900, 600, 1.0),
                            ("st5", 70, 5, 2, tgx + 380, tgy + 960, 620, 1.0)], t, lambda Z: cb)
    candle(fr, cam, tgx + 620, tgy - 150, 1200, t, scale=1.1, blur=10, light=2.4, radius=1100, flare=0.4)
    fr.rays = 0.5
    fr.ray_origin = (W * 0.9, -100)
    fr.ray_angle = 20
    fr.dust = 0.6 if frozen else 0.8
    fr.smoke = 0.5
    fr.flash = flash_env(t, T_AMOR, 0.3, 0.18)
    if frozen:
        fr.desat = 0.25 * seg(t, 19.65, 19.9)
    return cam


# ================================================================== S6 COIN TO HEART

def _person_big():
    w, h = 1100, 2300
    im, d, S = sil_canvas(w, h)
    figure(d, 550 * S, 2600 * S, 2500 * S, "modern")
    return sil_finish(im, w, h, fill=(9, 14, 24), rim=(200, 170, 120), rim_dir=(-0.8, -0.6), rim_w=8)


def _bokeh_bg(seed=3, warm=True):
    w, h = 2000, 2600
    img = np.zeros((h, w, 3), np.float32) + np.array([0.02, 0.035, 0.06])
    rng = np.random.RandomState(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lay = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(40):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(20, 70)
        c = (rng.uniform(0.5, 1) * (200 if warm else 120), rng.uniform(0.4, 0.8) * 150, rng.uniform(0.3, 1) * (90 if warm else 200))
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * 0.5) for v in c))
    lay = np.asarray(lay.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    img += lay
    return to_img(img)


def s6(fr, t):
    lt = t - 24.9
    hx, hy, hr = handheld(t, 1.0, 6)
    # coin path: pocket (right hip) -> heart (left chest)
    pocket = (-235, 640)
    heart = (85, 110)
    k_up = seg(t, 27.3, 29.25)
    camy = lerp(80, -160, ease(min(1, max(0, (t - 26.4) / 3.0))))
    cam = Cam(20 + hx + lt * 6, camy + hy, -250 + lt * 70, 1.0 - lt * 0.3 + hr)
    fr.amb = 0.45
    fr.place(get("bokeh_bg", _bokeh_bg), 0, 0, 2200, cam, blur=6)
    # back light
    bx, by, s = fr.project(0, -500, 2000, cam)
    fr.add_glow(bx, by + 500, 1400, 0.38, (80, 100, 150))
    fr.add_glow(bx - 200, by + 300, 800, 0.22, (230, 170, 90))
    fr.place(get("person_big", _person_big), 0, 450, 1000, cam, scale=1.0, anchor=(0.5, 0.5))
    # coin
    out = seg(t, 26.3, 27.0)
    if out > 0:
        x = lerp(pocket[0], heart[0], ease(k_up))
        y = lerp(pocket[1] + 60 * (1 - out), heart[1], ease(k_up)) - math.sin(k_up * math.pi) * 60
        x += math.sin(k_up * math.pi) * 120
        face = get("coinface", lambda: coin_face(60, 2))
        spin = math.cos(t * 3.0)
        sc = 0.9
        cimg = face.resize((max(2, int(face.width * max(0.08, abs(spin)))), face.height), Image.BICUBIC)
        fr.place(cimg, x, y, 990, cam, scale=sc, alpha=out)
        sx, sy, s = fr.project(x, y, 990, cam)
        fr.add_glow(sx, sy, 150, 0.35 * out, (255, 200, 120))
        cold = seg(t, 29.1, 29.6)
        if cold > 0:
            pul = 0.8 + 0.2 * math.sin(t * 5)
            fr.add_glow(sx, sy, 520, 0.55 * cold * pul, (150, 200, 255))
            fr.add_glow(sx, sy, 160, 0.8 * cold * pul, (220, 240, 255))
            fr.lights.append((sx, sy, 600, 1.4 * cold, (150, 190, 255)))
    fr.lights.append((W * 0.2, H * 0.1, 1300, 1.1, (255, 200, 140)))
    fr.rays = 0.5
    fr.ray_origin = (W * 0.2, -150)
    fr.ray_angle = -12
    fr.dust = 0.7
    fr.smoke = 0.6
    return cam


# ================================================================== S7 WORK FOR IT

def _worker():
    w, h = 1300, 1500
    im, d, S = sil_canvas(w, h)
    s = S
    figure(d, 650 * s, 2050 * s, 1800 * s, "modern")
    return sil_finish(im, w, h, fill=(9, 14, 24), rim=(230, 180, 100), rim_dir=(0.3, -1), rim_w=8)


def s7(fr, t):
    lt = t - 29.7
    hx, hy, hr = handheld(t, 0.9, 7)
    cam = Cam(-200 + lt * 80 + hx, -40 + hy, -200 + lt * 40, -0.8 + lt * 0.25 + hr)
    fr.amb = 0.34
    rack = seg(t, 32.4, 32.9) * (1 - seg(t, 33.9, 34.3))
    # background family table, empty chairs, lamp fading
    lamp = 1 - seg(t, 31.0, 34.0)
    bgblur = lerp(16, 2, rack)
    fr.place(get("house_bg", _house_bg), 0, -100, 2400, cam, blur=14)
    fr.place(get("family_empty", _family_empty), 0, -40, 1800, cam, scale=1.0, blur=bgblur, alpha=0.55 + 0.45 * lamp)
    lx, ly, s = fr.project(0, -40 - 650 + 330, 1800, cam)
    fr.lights.append((lx, ly, 900 * s * 1.6, 2.0 * lamp, (255, 190, 110)))
    fr.add_glow(lx, ly + 10, 300 * s * 1.6, 0.7 * lamp, (255, 190, 110))
    # worker + table with coins
    fgb = lerp(0, 12, rack)
    wx_, wy_, s_ = fr.project(120, 0, 1200, cam)
    fr.add_glow(wx_, wy_ - 150, 1200, 0.5 * (0.5 + 0.5 * lamp), (110, 120, 160))
    fr.place(get("worker", _worker), 120, 260, 1000, cam, scale=1.0, anchor=(0.5, 0.5), blur=fgb)
    table(fr, cam, Y=420, Z=950, blur=fgb + 2)
    specs = []
    rng = np.random.RandomState(70)
    for i in range(9):
        n = int(rng.uniform(4, 15))
        specs.append(("w%02d" % i, 62, n, 70 + i, rng.uniform(-520, 640), 560 + rng.uniform(-40, 160), 940 - i * 8, 1.0))
    coins_cluster(fr, cam, specs, t, lambda Z: fgb)
    # hand counting coin (a coin flipping above pile)
    cx_, cy_ = 200, 470 - abs(math.sin(t * 4)) * 60
    face = get("coinface", lambda: coin_face(60, 2))
    spin = math.cos(t * 7)
    cimg = face.resize((max(2, int(face.width * max(0.1, abs(spin)))), face.height), Image.BICUBIC)
    fr.place(cimg, cx_, cy_, 930, cam, scale=0.7, blur=fgb)
    cx, cy = candle(fr, cam, -560, 480, 960, t, scale=1.0, blur=fgb + 1, light=2.2, radius=900)
    fr.rays = 0.4
    fr.ray_origin = (lx, ly)
    fr.ray_angle = 0
    fr.dust = 0.7
    fr.smoke = 0.6
    return cam


# ================================================================== S8a BIBLE LINES
def s8a(fr, t):
    lt = t - 34.5
    hx, hy, hr = handheld(t, 0.6, 8)
    w0 = word_box(10, 0)
    ws = [w for w in bmeta()["words"] if w["v"] == 10]
    # camera slides along line downward through verse 10
    last = ws[-1]
    k = ease(min(1, lt / 4.0))
    sx0, sy0 = b2w(w0["x"] + 220, w0["y"] + 40)
    sx1, sy1 = b2w(last["x"] + 40, last["y"] + 40)
    cam = Cam(lerp(sx0, sx1 - 120, k) + hx, lerp(sy0, sy1, k) + hy, 560 + 40 * math.sin(lt * 0.6), lerp(1.5, -1.5, k) + hr)
    fr.amb = 0.4
    # progressive highlight of "el cual codiciando algunos," and following words
    idx_cual = next(i for i, w in enumerate(ws) if w["t"] == "cual") - 1
    n_hl = 0
    tt = [(36.9, 4), (37.9, 7), (38.3, 10)]  # gradually reveal more words
    ov = None
    ova = 0.0
    prog = seg(t, 36.8, 38.6)
    nwords = int(round(prog * (len(ws) - idx_cual)))
    if nwords > 0:
        ov = v_overlay(10, (idx_cual, idx_cual + nwords), key="v10hl_%d" % nwords)
        ova = 1.0
    bible_scene(fr, cam, t, blur=0, v10=0.25, ov=ov, ova=ova)
    fr.rays = 0.6
    fr.ray_origin = (W * 0.1, -200)
    fr.ray_angle = -15
    fr.dust = 0.8
    fr.smoke = 0.5
    return cam


# ================================================================== S8b PATH

def _ground():
    w, h = 3000, 2000
    rock = tex_scaled("Rock030", "Color", (w, h), 1.0).mean(2)
    t = clamp01(0.2 + 0.6 * (rock - rock.mean()))
    rgb = gradient_map(t, [(0, (6, 8, 12)), (0.5, (22, 22, 26)), (1, (60, 52, 44))])
    img = to_img(rgb)
    W2, H2 = 3600, 2200
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    dst = [(W2 * 0.35, 0), (W2 * 0.65, 0), (W2, H2), (0, H2)]
    out = img.transform((W2, H2), Image.PERSPECTIVE, A.persp_coeffs(src, dst), Image.BICUBIC)
    a = np.asarray(out, np.float32) / 255
    yy = np.linspace(0, 1, H2, dtype=np.float32)[:, None, None]
    a *= smooth(0.0, 0.5, yy)
    m = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(m).polygon(dst, fill=255)
    return to_img(a, np.asarray(m, np.float32) / 255)


def _foot(left=True):
    w, h = 60, 140
    S = 4
    im = Image.new("L", (w * S, h * S), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([12 * S, 40 * S, 52 * S, 130 * S], fill=255)
    d.ellipse([10 * S, 10 * S, 54 * S, 80 * S], fill=255)
    for i, (x, r) in enumerate(((16, 7), (27, 6), (37, 5.5), (45, 5), (52, 4))):
        d.ellipse([(x - r) * S, (0) * S, (x + r) * S, (2 * r) * S], fill=255)
    im = im.resize((w, h), Image.LANCZOS)
    if not left:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(im, np.float32) / 255
    rgb = np.ones((h, w, 3), np.float32) * np.array([0.05, 0.04, 0.03])
    return to_img(rgb, a * 0.85)


def path_x(z):
    return 60 * math.sin(z / 900.0)


def path_steps():
    """list of (x, z, left, branch, start_time)"""
    steps = []
    for i in range(30):
        z = 650 + i * 130
        x = path_x(z)
        steps.append((x + (-26 if i % 2 else 26), z, i % 2 == 0, 0, 38.6 + i * 0.075))
    for b, side, zb in ((1, -1, 1300), (2, 1, 1750), (3, -1, 2300)):
        x = path_x(zb)
        for i in range(16):
            z = zb + i * 120
            x += side * (20 + i * 9)
            steps.append((x + (-26 if i % 2 else 26), z, i % 2 == 0, b, 39.0 + b * 0.3 + i * 0.09))
    return steps


def _night_bg():
    w, h = 1400, 2200
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    rgb = np.zeros((h, w, 3), np.float32) + gradient_map(np.tile(yy, (1, w)), [(0, (4, 7, 14)), (0.5, (14, 24, 40)), (0.56, (30, 34, 44)), (1, (4, 6, 10))])
    rng = np.random.RandomState(3)
    img = to_img(rgb)
    d = ImageDraw.Draw(img)
    for i in range(160):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.5)
        r = rng.uniform(0.6, 2.0)
        c = int(rng.uniform(120, 230))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.9)))
    # hills
    pts = [(0, h * 0.56)]
    for i in range(41):
        pts.append((i / 40 * w, h * 0.53 - 50 * math.sin(i * 0.4) - 25 * math.sin(i * 1.3)))
    pts += [(w, h), (0, h)]
    d.polygon(pts, fill=(5, 7, 11))
    return img


def _ground_flat():
    w, h = 1400, 1100
    rock = tex_scaled("Rock030", "Color", (w, h), 0.7).mean(2)
    t = clamp01(0.25 + 0.7 * (rock - rock.mean()))
    rgb = gradient_map(t, [(0, (4, 5, 8)), (0.5, (18, 18, 22)), (1, (50, 44, 38))])
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    rgb *= 0.35 + 0.65 * yy
    return to_img(rgb)


def _print_sprites():
    L = _foot(True)
    a = np.asarray(L, np.float32)[..., 3] / 255
    a = a / max(1e-3, a.max())
    imp = to_img(np.ones(a.shape + (3,), np.float32) * np.array([0.08, 0.05, 0.03]), a * 0.75)
    g = blur_arr(a, 3)
    glow = to_img(np.ones(a.shape + (3,), np.float32) * np.array([1.0, 0.74, 0.35]), clamp01(a * 0.9 + g * 0.6))
    return imp, glow


def s8b(fr, t):
    lt = t - 38.6
    hx, hy, hr = handheld(t, 0.8, 9)
    cam = Cam(hx * 0.6, -80 + hy * 0.5, lt * 120, hr * 0.5)
    fr.amb = 0.55
    GY = 420
    scam = Cam(0, 0, 0, 0)
    fr.place(get("night_bg", _night_bg), 0, -200, 1000, scam, scale=1.0)
    gf = get("ground_flat", _ground_flat)
    hy_ = 960 + (0 - cam.y) * 0  # horizon screen y
    fr.place(gf, 0, 1980 - 960, 1000, scam, scale=1.0, anchor=(0.5, 1.0))
    # lit path polygon
    left, right = [], []
    zs = [cam.z + 120 + (i ** 1.6) * 6 for i in range(80)]
    for z in zs:
        x = path_x(z)
        lx_, ly_, s_ = fr.project(x - 190, GY, z, cam)
        rx_, ry_, _ = fr.project(x + 190, GY, z, cam)
        left.append((lx_ / 2, ly_ / 2))
        right.append((rx_ / 2, ry_ / 2))
    m = Image.new("L", (W // 2, H // 2), 0)
    ImageDraw.Draw(m).polygon(left + right[::-1], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    ma = np.asarray(m, np.float32) / 255
    yyy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    ma = ma * (0.25 + 0.75 * smooth(0.5, 1.0, yyy))
    pathc = np.ones((H, W, 3), np.float32) * np.array([0.62, 0.48, 0.28])
    ptex = mem("pathtex", lambda: tex_scaled("Rock030", "Color", (W, H), 0.8).mean(2))
    pathc *= (0.75 + 0.5 * ptex[..., None])
    fr.canvas.alpha_composite(to_img(pathc, ma * 0.85))
    imp, glow = mem("prints", _print_sprites)
    for (x, z, lf, br, st) in path_steps():
        a = seg(t, st, st + 0.2)
        if a <= 0 or z <= cam.z + 150:
            continue
        on_path = abs(x - path_x(z)) < 175
        img = imp if on_path else glow
        if not lf:
            img = mem(("flip", on_path), lambda img=img: img.transpose(Image.FLIP_LEFT_RIGHT))
        sq = mem(("sq", on_path, lf), lambda img=img: img.resize((img.width, int(img.height * 0.42)), Image.BICUBIC))
        dist = abs(x - path_x(z))
        rot = 0 if br == 0 else (-14 if x < path_x(z) else 14)
        if on_path:
            fr.place(sq, x, GY, z, cam, scale=1.6, alpha=a, rot=rot)
        else:
            fade = clamp01(1 - (dist - 175) / 750)
            fr.place(sq, x, GY, z, cam, scale=1.6, alpha=a * (0.15 + 0.85 * fade), rot=rot, add=True)
    fr.lights.append((W / 2, H * 0.85, 900, 1.4, (255, 200, 130)))
    fr.rays = 0.9
    fr.ray_origin = (W * 0.5, -300)
    fr.ray_angle = 0
    fr.dust = 0.8
    fr.smoke = 1.0
    return cam


# ================================================================== S9 SCROLLS
SCROLL_X = [-720, 0, 720]
T_UNROLL = [45.74, 46.62, 47.10]


def scroll_draw(fr, cam, i, t, X, Y, Z, blur=0):
    sheet = get("scroll%d" % i, lambda: A.b_scroll_full(i))
    roller = get("roller", lambda: A.b_roller(700, 60))
    p = ease(min(1, max(0, (t - T_UNROLL[i]) / 0.9))) if t >= T_UNROLL[i] else 0.0
    hfull = sheet.height
    hv = int(30 + (hfull - 30) * p)
    crop = sheet.crop((0, 0, sheet.width, hv))
    top_y = Y - hfull / 2
    sh = mem(("scsh", i), lambda: shadow_of(sheet, 16, 0.7))
    if hv > 2:
        shc = sh.crop((0, 0, sh.width, hv + 60))
        fr.place(shc, X + 24, top_y + 14 - 48, Z + 5, cam, anchor=(0.5, 0.0), blur=blur)
        fr.place(crop, X, top_y, Z, cam, anchor=(0.5, 0.0), blur=blur)
    fr.place(roller, X, top_y, Z - 2, cam, anchor=(0.5, 0.5), blur=blur, scale=0.9)
    # bottom roller with paper roll thickness
    roll_y = top_y + hv
    fr.place(roller, X, roll_y, Z - 2, cam, anchor=(0.5, 0.5), blur=blur, scale=0.9 + 0.2 * (1 - p))
    if p > 0 and p < 1:
        sx, sy, s = fr.project(X, roll_y, Z, cam)
        fr.add_glow(sx, sy, 200 * s, 0.25, (255, 200, 120))
    if p > 0.3:
        # name glow
        sx, sy, s = fr.project(X, top_y + 110, Z, cam)
        fr.add_glow(sx, sy, 260 * s, 0.22 * seg(p, 0.3, 1), (255, 190, 90))
    return p


def s9(fr, t):
    lt = t - 41.75
    hx, hy, hr = handheld(t, 0.9, 10)
    # camera path
    if t < 45.3:
        k = ease(lt / 3.55)
        cx = lerp(0, -700, k)
        cz = lerp(-950, -80, k)
    elif t < 48.3:
        k = ease((t - 45.3) / 3.0)
        cx = lerp(-700, 720, k)
        cz = -80 + 30 * math.sin(k * math.pi)
    else:
        k = ease(min(1, (t - 48.3) / 3.0))
        cx = lerp(720, 0, k)
        cz = lerp(-80, -1250, k)
    cam = Cam(cx + hx, -60 + hy, cz, 0.6 * math.sin(lt * 0.4) + hr)
    fr.amb = 0.38
    wall = get("wall", A.b_wall)
    fr.place(wall, 0, -200, 2300, cam, scale=3.0, blur=10)
    table(fr, cam, Y=720, Z=1150, blur=4)
    for i, X in enumerate(SCROLL_X):
        scroll_draw(fr, cam, i, t, X, 60, 1000, blur=0)
    candle(fr, cam, -1160, 640, 1060, t, scale=1.1, blur=2, light=2.0, radius=900)
    candle(fr, cam, 1180, 660, 1080, t + 3.3, scale=1.0, blur=2, light=1.8, radius=900, seed=3, flare=0.3)
    fr.lights.append((W * 0.5, H * 0.3, 1200, 0.9, (255, 200, 130)))
    fr.rays = 0.8
    fr.ray_origin = (W * 0.5, -250)
    fr.ray_angle = 4
    fr.dust = 0.9
    fr.smoke = 0.7
    return cam


# ================================================================== S10 BALANCE
T_MANDA = 54.98


def _scale_base():
    w, h = 900, 1500
    met = tex_scaled("Metal032", "Color", (w, h), 0.5).mean(2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    cx = w / 2
    d.rectangle([cx - 22, 120, cx + 22, 1330], fill=255)
    d.ellipse([cx - 50, 60, cx + 50, 160], fill=255)
    d.polygon([(cx - 60, 1250), (cx + 60, 1250), (cx + 180, 1400), (cx - 180, 1400)], fill=255)
    d.rounded_rectangle([cx - 330, 1390, cx + 330, 1480], radius=24, fill=255)
    for y in (400, 800, 1100):
        d.ellipse([cx - 40, y - 20, cx + 40, y + 20], fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    u = (xx - cx) / 300
    t = clamp01(0.45 + 0.35 * np.cos(np.clip(u * 3, -3, 3)) * (np.abs(u) < 1.2) - 0.2 * u + 0.15 * (met - 0.5))
    rgb = gradient_map(t, [(0, (20, 12, 4)), (0.4, (90, 62, 22)), (0.75, (180, 138, 60)), (1, (250, 220, 150))])
    return to_img(rgb, a)


def _beam():
    w, h = 1300, 90
    met = tex_scaled("Metal032", "Color", (w, h), 0.5).mean(2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(0, 38), (w / 2, 20), (w, 38), (w, 52), (w / 2, 70), (0, 52)], fill=255)
    d.ellipse([w / 2 - 40, 5, w / 2 + 40, 85], fill=255)
    d.ellipse([0, 25, 40, 65], fill=255)
    d.ellipse([w - 40, 25, w, 65], fill=255)
    a = np.asarray(m, np.float32) / 255
    v = (yy - 45) / 30
    t = clamp01(0.5 + 0.4 * np.cos(np.clip(v * 1.5, -3, 3)) - 0.25 * v + 0.15 * (met - 0.5))
    rgb = gradient_map(t, [(0, (20, 12, 4)), (0.4, (90, 62, 22)), (0.75, (180, 138, 60)), (1, (250, 220, 150))])
    return to_img(rgb, a)


def _pan(content):
    w, h = 520, 760
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # chains
    for (x0, x1) in ((w / 2, 40), (w / 2, w - 40), (w / 2, w / 2 + 6)):
        n = 26
        for i in range(n):
            a = i / n
            x = lerp(x0, x1, a)
            y = lerp(10, 600, a)
            d.ellipse([x - 5, y - 9, x + 5, y + 9], outline=(190, 148, 70, 255), width=3)
    d.ellipse([w / 2 - 14, 0, w / 2 + 14, 28], outline=(210, 170, 90, 255), width=6)
    # dish
    dish = A.holder(w - 20)
    dish = dish.resize((w - 20, 150))
    img.alpha_composite(dish, (10, 585))
    if content == "coins":
        for i, (dx, n, r) in enumerate(((-120, 6, 50), (0, 9, 52), (110, 5, 48), (-50, 3, 46), (60, 4, 44))):
            st = A.coin_stack(r, n, 90 + i)
            img.alpha_composite(st, (int(w / 2 + dx - st.width / 2), int(640 - st.height + (i // 3) * 20)))
    return img


def _mini_bible():
    b = bible()
    s = b.resize((int(b.width * 0.13), int(b.height * 0.13)), Image.LANCZOS)
    return s


def s10(fr, t):
    lt = t - 52.1
    hx, hy, hr = handheld(t, 0.9, 11)
    cam = Cam(math.sin(lt * 0.35) * 120 + hx, -230 + hy, -720 + lt * 60, math.sin(lt * 0.3) * 1.2 + hr)
    light = seg(t, T_MANDA - 0.05, T_MANDA + 1.4)
    fr.amb = 0.34 + 0.5 * light
    fr.place(get("wall", A.b_wall), 0, -200, 2200, cam, scale=3.0, blur=10)
    table(fr, cam, Y=640, Z=1150, blur=5)
    base = get("scale_base", _scale_base)
    fr.place(mem("sbsh", lambda: shadow_of(base, 16, 0.7)), 40, 660 - 40, 1005, cam, anchor=(0.5, 1.0), blur=1)
    fr.place(base, 0, 620, 1000, cam, anchor=(0.5, 1.0))
    # beam angle (deg): + means right side down
    if t < T_MANDA:
        ang = -9 + 1.2 * math.sin(lt * 1.3)
    else:
        x = t - T_MANDA
        ang = 10 - 19 * math.exp(-x * 1.6) * math.cos(x * 4.0)
    pivot = (0, 620 - 1500 + 110)
    beam = get("beam", _beam)
    fr.place(beam, pivot[0], pivot[1], 999, cam, rot=ang)
    L = 610
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    left = (pivot[0] - L * ca, pivot[1] - L * sa)
    right = (pivot[0] + L * ca, pivot[1] + L * sa)
    pc = get("pan_coins", lambda: _pan("coins"))
    pb = get("pan_empty", lambda: _pan("none"))
    fr.place(pc, left[0], left[1] - 10, 998, cam, anchor=(0.5, 0.0))
    fr.place(pb, right[0], right[1] - 10, 998, cam, anchor=(0.5, 0.0))
    mb = get("mini_bible", _mini_bible)
    bx, by = right[0], right[1] - 10 + 610
    fr.place(mb, bx, by, 997, cam, anchor=(0.5, 0.75), scale=1.0)
    gx, gy, s = fr.project(bx, by - 60, 997, cam)
    gl = 0.5 + 0.5 * light + 0.08 * math.sin(t * 3)
    fr.add_glow(gx, gy, 300 * s, 0.45 * gl, (255, 196, 100))
    fr.add_glow(gx, gy, 900 * s * (1 + light * 1.5), 0.25 * gl * (0.4 + light), (255, 180, 90))
    fr.lights.append((gx, gy, 500 + 1500 * light, 1.0 + 2.6 * light, (255, 196, 120)))
    fr.flare.append((gx, gy, 0.3 + 0.7 * light))
    fr.rays = 0.6 + 0.9 * light
    fr.ray_origin = (gx, gy - 300)
    fr.ray_angle = 0
    fr.grade_warm = light * 1.0
    fr.dust = 0.8 + 0.4 * light
    fr.smoke = 0.6
    return cam


# ================================================================== S11/S12 QUESTION + CLOSING

def _q_line(text, colors):
    """text segments [(str, gold?)]"""
    f = font("black", 104)
    d = ImageDraw.Draw(Image.new("L", (10, 10)))
    full = "".join(s for s, g in text)
    bb = d.textbbox((0, 0), full, font=f, stroke_width=10)
    pad = 40
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    dd = ImageDraw.Draw(img)
    x = pad - bb[0]
    for s, g in text:
        col = (214, 168, 80, 255) if g else CREAM + (255,)
        if g:
            gd.text((x, pad - bb[1]), s, font=f, fill=(255, 180, 70, 200), stroke_width=8, stroke_fill=(255, 180, 70, 200))
        dd.text((x, pad - bb[1]), s, font=f, fill=col, stroke_width=10, stroke_fill=NAVY + (255,))
        x += d.textlength(s, font=f)
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out


def s11(fr, t):
    lt = t - 56.4
    hx, hy, hr = handheld(t, 0.7, 12)
    w0 = word_box(10, 0)
    tx, ty = b2w(w0["x"] + 230, w0["y"] + 120)
    k = ease(min(1, lt / 9.0))
    cam = Cam(lerp(tx, -150, k) + hx, lerp(ty, -150, k) + hy, lerp(560, -1000, k), lerp(1.0, -2.0, k) + hr)
    fr.amb = 0.4
    fade = 1 - seg(t, 64.7, 65.45)
    v10 = 0.9
    cxx, cyy = bible_scene(fr, cam, t, blur=lerp(0, 7, seg(t, 56.9, 57.4)) * (1 - seg(t, 60.2, 60.8)), v10=v10)
    # closing: drift toward candle
    fr.rays = 0.8
    fr.ray_origin = (W * 0.15, -200)
    fr.ray_angle = -15
    fr.dust = 0.9
    fr.smoke = 0.6
    fr.amb *= fade * (1 - 0.35 * seg(t, 56.9, 57.4) * (1 - seg(t, 60.2, 60.8)))
    # screen-space question text
    q1 = get("q1", lambda: _q_line([("¿TE LO ENSEÑARON", False)], None))
    q2 = get("q2", lambda: _q_line([("COMPLETO…", True)], None))
    q3 = get("q3", lambda: _q_line([("O ", False), ("A MEDIAS?", True)], None))
    out = 1 - seg(t, 60.15, 60.6)
    scam = Cam(0, 0, 0, 0)
    for img, t0, y in ((q1, 56.95, 880), (q2, 58.38, 1030), (q3, 59.02, 1180)):
        a = seg(t, t0 - 0.05, t0 + 0.25) * out
        if a > 0:
            sc = 0.92 + 0.08 * ease(min(1, (t - t0 + 0.05) / 0.3))
            sc = sc * min(1, 1000 / img.width)
            fr.place(img, 0, y - 960 + 0, 1000, scam, scale=sc, alpha=a)
    return cam
