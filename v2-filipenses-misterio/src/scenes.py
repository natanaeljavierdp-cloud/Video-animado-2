import numpy as np, json, math
from PIL import Image, ImageDraw, ImageFilter
from common import *
from engine import *

C = {}


def cached(key, fn):
    if key not in C:
        C[key] = fn()
    return C[key]


def meta(name):
    return cached('meta_' + name, lambda: json.load(open(f'{CACHE}/{name}.json')))


def child_pos(psx, psy, k, rot, squash, off):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ox, oy = off[0] * k, off[1] * k * squash
    return psx + c * ox - s * oy, psy + s * ox + c * oy


# ---------------- text images ----------------
def text_mask(text, fpath, size, pad=40):
    f = font(fpath, size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255)
    return np.asarray(im, np.float32) / 255


def gold_rgb(h, w, seed=0):
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    g = np.array([0.42, 0.27, 0.07]) + (np.array([0.98, 0.78, 0.40]) - np.array([0.42, 0.27, 0.07])) * np.clip(1 - np.abs(ys - 0.38) * 2.2, 0, 1)[..., None]
    n = fbm(h, w, seed, 4, 8)[..., None]
    return np.clip(g * (0.85 + 0.3 * n), 0, 1) * np.ones((1, w, 1))


def ink_layer(text, fpath, size, color=(0.13, 0.08, 0.05), seed=0):
    m = text_mask(text, fpath, size)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size * 0.008 + 0.4)), np.float32) / 255
    n = fbm(m.shape[0], m.shape[1], seed, 4, 10)
    col = np.ones(m.shape + (3,), np.float32) * np.array(color) * (0.8 + 0.5 * n[..., None])
    return col, np.clip(m * (0.75 + 0.35 * n), 0, 1)


def gold_layer(text, fpath, size, seed=0):
    m = text_mask(text, fpath, size)
    col = gold_rgb(m.shape[0], m.shape[1], seed)
    # dark ink edge
    edge = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size * 0.015)), np.float32) / 255
    col = col * (0.55 + 0.45 * np.clip(m * 1.4 - (1 - edge) * 0.3, 0, 1))[..., None]
    # dark ink outline so gold reads on parchment
    ol = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    outl = np.clip(ol - m, 0, 1)
    col = col * (1 - outl[..., None]) + np.array([0.18, 0.10, 0.03]) * outl[..., None]
    m = np.maximum(m, outl * 0.85)
    return col, m


def reveal(col, m, p, soft=30, mode='x', extra=None):
    h, w = m.shape
    if mode == 'x':
        # find content extents
        xs = np.where(m.max(0) > 0.05)[0]
        if len(xs) == 0:
            return to_rgba_img(col, m * 0)
        a, b = xs[0], xs[-1]
        edge = a + (b - a + soft) * p
        ramp = np.clip((edge - np.arange(w, dtype=np.float32)) / soft, 0, 1)[None, :]
    a2 = m * ramp
    return to_rgba_img(col, a2)


def shadow_of(m, R=18):
    g = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(R))
    ga = np.asarray(g, np.float32) / 255
    return to_rgba_img(np.zeros(ga.shape + (3,)), np.clip(ga * 1.6, 0, 0.85))


def glow_of(m, p, R, col=(1.0, 0.75, 0.35)):
    g = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(R))
    ga = np.asarray(g, np.float32) / 255 * p
    return to_rgba_img(np.ones(ga.shape + (3,)) * np.array(col), np.clip(ga * 2.2, 0, 1))


def edge_x(m, p, soft=30):
    xs = np.where(m.max(0) > 0.05)[0]
    a, b = xs[0], xs[-1]
    return a + (b - a + soft) * p - soft * 0.5


# ---------------- common scene parts ----------------
def candle_flame(fr, cam, d, sx, sy, k, t, seed=0, inten=1.0):
    cm = meta('candle_meta')
    W2, H2 = cm['size']
    wx, wy = cm['wick']
    fx, fy = child_pos(sx, sy, k, 0, 1, (wx - W2 / 2, wy - H2 / 2))
    px, py, sc = project(cam, d, fx, fy)
    size = 95 * k * sc / d * 1.0
    fl = flicker(t, seed)
    draw_flame(fr, px, py, size * (0.95 + 0.1 * (fl - 1) * 3), t, seed, intensity=inten)
    return px, py, size, fl


def add_dust(fr, cam, t, Lm, seed, gain=1.0):
    dust = cached(('dust', seed), lambda: Dust(240, seed))
    dust.draw(fr, cam, t, Lm, gain)


def add_smoke_haze(fr, Lm, t, gain=0.08, col=(1.0, 0.75, 0.45)):
    s = smoke_field(t)
    lum = Lm.mean(-1)
    fr.E += (s * np.clip(lum - 0.2, 0, 4))[..., None] * np.array(col) * gain


# ============ S1: hook - cell, hand writing ============
GREEK = ["οὐχ ὅτι καθ᾽ ὑστέρησιν λέγω· ἐγὼ γὰρ ἔμαθον",
         "ἐν οἷς εἰμι αὐτάρκης εἶναι. οἶδα καὶ",
         "ταπεινοῦσθαι, οἶδα καὶ περισσεύειν· ἐν παντὶ",
         "καὶ ἐν πᾶσιν μεμύημαι, καὶ χορτάζεσθαι",
         "καὶ πεινᾶν, καὶ περισσεύειν καὶ ὑστερεῖσθαι."]
GREEK_W = "πάντα ἰσχύω ἐν τῷ ἐνδυναμοῦντί με."


def parch1_written():
    def mk():
        im = load('parch1').convert('RGBA')
        arr = np.asarray(im, np.float32) / 255
        rgb, a = arr[..., :3].copy(), arr[..., 3]
        y = 250
        for i, ln in enumerate(GREEK):
            col, m = ink_layer(ln, F_SERIF_I, 74, seed=i)
            h, w = m.shape
            x0 = 230
            sub = (slice(y - 40, y - 40 + h), slice(x0 - 40, x0 - 40 + w))
            rgb[sub] = rgb[sub] * (1 - m[..., None]) + col * m[..., None]
            y += 150
        return mips_of(to_rgba_img(rgb, a)), y
    return cached('p1w', mk)


def s1_line():
    return cached('s1line', lambda: ink_layer(GREEK_W, F_SERIF_I, 74, seed=9))


def hand_img():
    def mk():
        Wh, Hh = 700, 520
        S2 = 2
        im = Image.new('L', (Wh * S2, Hh * S2), 0)
        d = ImageDraw.Draw(im)
        ox, oy = 120, 230   # wrist
        def P(pts):
            return [((ox + x) * S2, (oy + y) * S2) for x, y in pts]
        def cap(a, b, w):
            pa, pb = P([a])[0], P([b])[0]
            d.line([pa, pb], fill=255, width=int(w * S2))
            r = w * S2 / 2
            for q in (pa, pb):
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
        palm = [(-140, -62), (0, -58), (90, -70), (160, -66), (178, -20), (170, 40), (140, 92), (70, 96), (0, 70), (-140, 66)]
        d.polygon(P(catmull(palm, 8)), fill=255)
        cap((150, -50), (205, 0), 40)      # index proximal
        cap((205, 0), (252, 62), 34)       # index distal (along quill)
        cap((160, -10), (220, 64), 36)     # middle finger
        cap((220, 64), (196, 104), 32)
        cap((140, 40), (178, 104), 36)     # ring/pinky curled
        cap((178, 104), (150, 118), 30)
        cap((60, -40), (150, -38), 40)     # thumb base
        cap((150, -38), (226, 6), 32)      # thumb tip (above quill)
        im = im.resize((Wh, Hh), Image.LANCZOS)
        m = np.asarray(im, np.float32) / 255
        col = np.ones((Hh, Wh, 3), np.float32) * np.array([0.04, 0.035, 0.04])
        # rim (light from right/top-right)
        sh = np.roll(np.roll(m, 4, 0), -7, 1)
        rim = np.clip(m - sh, 0, 1)
        rim = np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255 * m
        em = to_rgba_img(np.ones((Hh, Wh, 3)) * np.array([1.0, 0.68, 0.3]), np.clip(rim * 1.6, 0, 1))
        nib = (ox + 262, oy + 84)
        return mips_of(to_rgba_img(col, m)), mips_of(em), (Wh, Hh), nib, (ox, oy)
    return cached('hand', mk)


def scene1(t, fr, tt=None):
    """t: scene clock (frozen in freeze)"""
    cam = Cam()
    p = ease_io(t / 7.2)
    hx, hy, hr = handheld(t, 1.0, 1)
    # parchment geometry
    pk, psx, psy, prot, psq = 0.40, 40, 430, -2, 0.5
    wp = float(np.clip((t - 0.5) / 6.5, 0, 1))
    col, m = s1_line()
    ln_y = 250 + 150 * len(GREEK)
    ex = edge_x(m, wp, 30)
    iw, ih = 2200, 1500
    lw, lh = m.shape[1], m.shape[0]
    line_off = (190 + lw / 2 - iw / 2, ln_y - 40 + lh / 2 - ih / 2)
    wig = 5 * math.sin(t * 21) + 3 * math.sin(t * 34)
    lift = 0 if wp < 1 else -50 * ease((t - 7.0) / 0.3)
    pen = child_pos(psx, psy, pk, prot, psq, (190 + ex - iw / 2, ln_y + 12 - ih / 2 + wig))
    pen = (pen[0], pen[1] + lift)
    cam.z = lerp(0.0, 0.95, p)
    tgt = (lerp(-40, pen[0] - 60, p), lerp(-60, pen[1] - 60, p))
    cam.x = tgt[0] * 2.05 + hx
    cam.y = tgt[1] * 2.05 + hy
    cam.roll = lerp(-1.6, 0.8, p) + hr
    cam.focus = 2.05
    cam.aperture = 1.1
    if tt is not None and tt > 7.8:
        q = ease(min(1, (tt - 7.8) / 0.25)) ** 1.5
        cx, cy = child_pos(400, 300, 0.42, 0, 1, (0, -250))
        cam.z = lerp(cam.z, 1.93, q)
        cam.x = lerp(cam.x, cx * 2.02, q)
        cam.y = lerp(cam.y, cy * 2.02, q)
    bgk, bgx, bgy = 0.62, -120, -60
    fr.add_layer(get_img('cell_bg'), cam, 4.0, bgx, bgy, bgk)
    fr.add_layer(get_img('win_moon'), cam, 4.0, bgx, bgy, bgk, emissive=True, gain=1.0)
    sm = smoke_field(t * 0.6)
    E0 = fr.E.copy()
    fr.add_layer(get_img('shaft'), cam, 3.98, bgx, bgy, bgk, emissive=True, gain=1.0)
    fr.E = E0 + (fr.E - E0) * (0.10 + 0.22 * sm[..., None]) * np.array([0.55, 0.68, 1.0])
    fr.add_layer(get_img('patch'), cam, 4.0, bgx, bgy, bgk, emissive=True, gain=0.10)
    fr.add_layer(get_img('shackle'), cam, 3.95, -330, -180, 0.42)
    # hand geometry
    hl, hel, (Wh, Hh), nib, wrist = hand_img()
    hk = 0.36
    hand_c = (pen[0] - (nib[0] - Wh / 2) * hk, pen[1] - (nib[1] - Hh / 2) * hk)
    wrist_s = (hand_c[0] + (wrist[0] - Wh / 2) * hk - 40 * hk, hand_c[1] + (wrist[1] - Hh / 2) * hk)
    # figure (arm ends at wrist)
    size, fk = 1200, 1.1
    u2s = size / 1000 * fk
    feet = (-540, 1240)
    pose = dict(POSES['write'])
    ha = ((wrist_s[0] - feet[0]) / u2s, (wrist_s[1] - feet[1]) / u2s)
    dha = (ha[0] - pose['ha'][0], ha[1] - pose['ha'][1])
    pose['ha'] = ha
    pose['el'] = (pose['el'][0] + dha[0] * 0.5, pose['el'][1] + dha[1] * 0.35)
    pose['head'] = (pose['head'][0] + 4 * math.sin(t * 0.8), pose['head'][1] + 3 * math.sin(t * 0.6))
    alb, em, anc = draw_figure(pose, size, quill=False, rim_dir=(1, -0.2), rim2_dir=(0.3, -1))
    fcx = feet[0]; fcy = feet[1] - (anc[1] - alb.size[1] / 2) * fk
    fr.add_layer(mips_of(alb), cam, 2.07, fcx, fcy, fk)
    fr.add_layer(mips_of(em), cam, 2.07, fcx, fcy, fk, emissive=True, gain=0.9)
    fr.add_layer(get_img('desk'), cam, 2.06, 80, 640, 0.6)
    fr.add_layer(get_img('parch1_sh'), cam, 2.055, psx + 12, psy + 14, pk, rot=prot, squash=psq, alpha=0.9)
    lv, _ = parch1_written()
    fr.add_layer(lv, cam, 2.05, psx, psy, pk, rot=prot, squash=psq)
    lsx, lsy = child_pos(psx, psy, pk, prot, psq, line_off)
    fr.add_layer(mips_of(reveal(col, m, wp, 30)), cam, 2.05, lsx, lsy, pk, rot=prot, squash=psq)
    # arm over parchment + hand + quill
    arm = arm_only(alb, pose, size)
    fr.add_layer(mips_of(arm), cam, 2.07, fcx, fcy, fk)
    qrot = -122 + 3 * math.sin(t * 9)
    qk = 0.24
    qc = child_pos(pen[0], pen[1], qk, qrot, 1, (700 - 0, 210 - 214))
    fr.add_layer(get_img('quill'), cam, 2.045, qc[0], qc[1], qk, rot=qrot)
    fr.add_layer(hl, cam, 2.044, hand_c[0], hand_c[1], hk)
    fr.add_layer(hel, cam, 2.044, hand_c[0], hand_c[1], hk, emissive=True, gain=1.0)
    fr.add_layer(get_img('inkpot'), cam, 2.04, 440, 560, 0.3)
    fr.add_layer(get_img('candle'), cam, 2.02, 400, 300, 0.42)
    fr.add_layer(get_img('chain_fg'), cam, 0.95, -330, -80, 0.8)
    fr.add_layer(get_img('chain_fg2'), cam, 1.25, 470, -420, 0.75)
    fx, fy, fsize, fl = candle_flame(fr, cam, 2.02, 400, 300, 0.42, t, 1)
    wx, wy, _ = project(cam, 4.0, bgx + (1740 - 1350) * bgk, bgy + (850 - 1900) * bgk)
    lights = [(fx, fy, 650 * (fsize / 40) ** 0.5, (1.0, 0.62, 0.28), 2.8 * fl),
              (wx, wy + 500, 1000, (0.35, 0.45, 0.75), 0.4)]
    Lm = light_map(lights, (0.07, 0.08, 0.12))
    add_smoke_haze(fr, Lm, t, 0.06)
    add_dust(fr, cam, t, Lm, 1)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.8)
    return Lm


def arm_only(alb, pose, size):
    """keep only forearm/hand region of figure (in front of desk)"""
    arr = np.asarray(alb, np.float32).copy()
    Wc, Hc = alb.size
    sc = size / 1000.0
    ox, oy = Wc / 2, Hc * 0.93
    elx = ox + pose['el'][0] * sc
    yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
    keep = np.clip((xx - elx) / (25 * sc), 0, 1)
    arr[..., 3] *= keep
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')


# ============ Bible scenes ============
SPK, SPD, SPY = 0.28, 2.2, 60


def spread_off(px, py):
    return (px - 1850) * SPK, (py - 1300) * SPK + SPY


def title_layer():
    def mk():
        col, m = gold_layer('Filipenses 4:13', F_SERIF_B, 150, seed=3)
        return col, m
    return cached('title', mk)


def bible_base(fr, cam, t, spread='spreadB', candle=(-390, -430, 1.75, 0.42), extra_lights=()):
    fr.add_layer(get_img('wood_table'), cam, 2.6, 0, 0, 0.62)
    if isinstance(spread, str):
        lv = get_img(spread)
    else:
        lv = spread
    # shadow under book
    fr.add_layer(get_img('spread_sh'), cam, 2.21, 14, SPY + 18, SPK, alpha=0.85)
    fr.add_layer(lv, cam, SPD, 0, SPY, SPK)
    return lv


def bible_candle(fr, cam, t, cx=-360, cy=-430, d=2.1, k=0.36, seed=2, inten=1.0):
    fr.add_layer(get_img('candle'), cam, d, cx, cy, k)
    return candle_flame(fr, cam, d, cx, cy, k, t, seed, inten)


def scene2(t, fr, tt):
    # t: global time
    st = t - 8.05
    p = ease_io(st / 4.6)
    cam = Cam()
    hx, hy, hr = handheld(t, 0.8, 2)
    cam.z = lerp(0.15, 1.5, p)
    cam.keystone = lerp(-0.00042, -0.00004, ease_io(st / 3.0))
    ax, ay = lerp(-40, -300, p), lerp(120, -205, p)
    cam.x, cam.y = ax * SPD + hx, ay * SPD + hy
    cam.roll = lerp(2.5, -0.4, p) + hr
    cam.focus = 2.2
    cam.aperture = 0.9
    bible_base(fr, cam, t)
    # verse highlight
    hv = ease((t - 9.9) / 0.9)
    if hv > 0:
        fr.add_layer(get_img('hlB13'), cam, SPD, 0, SPY, SPK, alpha=hv)
        fr.add_layer(get_img('hlB13_glow'), cam, SPD, 0, SPY, SPK, emissive=True, gain=0.6 * hv * (0.85 + 0.15 * math.sin(t * 3)))
    # title
    ta = ease((t - 8.25) / 0.7)
    if ta > 0:
        col, m = title_layer()
        tx, ty = spread_off(970, 290)
        sweep = np.clip((t - 8.25) / 1.0, 0, 1)
        img = reveal(col, m, sweep, 120)
        fr.add_layer(mips_of(shadow_of(m)), cam, SPD - 0.005, tx + 3, ty + 4, SPK, alpha=ta * 0.8)
        fr.add_layer(mips_of(img), cam, SPD - 0.02, tx, ty, SPK, alpha=ta)
        fr.add_layer(mips_of(glow_of(m, ta, 30)), cam, SPD - 0.02, tx, ty, SPK, emissive=True, gain=0.7 + 0.8 * math.exp(-((t - 8.7) / 0.35) ** 2))
    fx, fy, fsize, fl = bible_candle(fr, cam, t)
    lights = [(fx, fy, 1150 * (fsize / 40) ** 0.4, (1.0, 0.64, 0.3), 2.5 * fl), (W * 0.6, H * 1.1, 900, (0.9, 0.6, 0.35), 0.35)]
    if hv > 0:
        vx, vy = spread_off(608, 490)
        px, py, _ = project(cam, SPD, vx, vy)
        lights.append((px, py, 420, (1.0, 0.8, 0.45), 0.9 * hv))
    Lm = light_map(lights, (0.08, 0.09, 0.13))
    add_smoke_haze(fr, Lm, t, 0.05)
    add_dust(fr, cam, t, Lm, 2)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.9)
    return Lm


def turn_spread(theta):
    """page turning backward: B-left lifts and flips to the right, revealing A."""
    A = cached('A_rgba', lambda: load('spreadA').convert('RGBA'))
    B = cached('B_rgba', lambda: load('spreadB').convert('RGBA'))
    base = cached('AB', lambda: Image.composite(B, A, _right_mask(A.size)))
    out = base.copy()
    PT, PB, GUT, PW = 110, 2440, 1850, 1720
    c = math.cos(theta)
    lift = 0.16 * math.sin(theta)
    hgt = PB - PT
    if c > 0:
        page = cached('Bleft', lambda: B.crop((110, 0, 1830, 2600)))
        xo = GUT - PW * c
        shade = 0.55 + 0.45 * c
    else:
        page = cached('Aright', lambda: A.crop((1870, 0, 3590, 2600)))
        xo = GUT + PW * (-c)
        shade = 0.55 + 0.45 * (-c)
    # destination quad: inner edge at gutter, outer edge lifted (taller)
    if c > 0:
        dst = [(xo, -lift * hgt * 0.5), (GUT, 0), (GUT, 2600), (xo, 2600 + lift * hgt * 0.5)]
    else:
        dst = [(GUT, 0), (xo, -lift * hgt * 0.5), (xo, 2600 + lift * hgt * 0.5), (GUT, 2600)]
    pw, ph = page.size
    src = [(0, 0), (pw, 0), (pw, ph), (0, ph)]
    # shadow cast onto pages under the turning page
    sh = Image.new('L', out.size, 0)
    sd = ImageDraw.Draw(sh)
    sx0 = min(xo, GUT); sx1 = max(xo, GUT)
    spread = (sx1 - sx0) * 0.35 + 40
    if c > 0:
        sd.rectangle([sx0 - spread, PT, GUT, PB], fill=int(120 * math.sin(theta)))
    else:
        sd.rectangle([GUT, PT, sx1 + spread, PB], fill=int(120 * math.sin(theta)))
    sh = sh.filter(ImageFilter.GaussianBlur(60))
    dark = Image.new('RGBA', out.size, (0, 0, 0, 255))
    out = Image.composite(dark, out, sh.point(lambda v: v))
    out.putalpha(base.split()[3])
    # perspective map
    A8 = []
    for (x, y), (u, v) in zip(dst, src):
        A8.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A8.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    Bv = np.array([q for uv in src for q in uv], np.float64)
    co = np.linalg.solve(np.array(A8, np.float64), Bv)
    warped = page.transform(out.size, Image.PERSPECTIVE, tuple(co), Image.BICUBIC)
    arr = np.asarray(warped, np.float32)
    # shading gradient across the turning page
    xs = np.arange(out.size[0], dtype=np.float32)
    rel = np.clip(np.abs(xs - GUT) / (abs(xo - GUT) + 1), 0, 1)
    g = shade * (0.8 + 0.25 * np.sin(rel * np.pi * 0.9 + 0.2))
    arr[..., :3] *= g[None, :, None]
    warped = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    out.alpha_composite(warped)
    return out


def _right_mask(size):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rectangle([1850, 0, size[0], size[1]], fill=255)
    return m


def scene4(t, fr, tt):
    st = t - 17.75
    cam = Cam()
    hx, hy, hr = handheld(t, 0.8, 4)
    # path: close on v13 -> pull back for page turn -> push to v12
    v13 = spread_off(608, 490)
    mid = (0, SPY - 30)
    v12 = spread_off(3141, 2120)
    if t < 19.5:
        q = ease_io((t - 17.75) / 1.75)
        z = lerp(1.35, 0.55, q); a = (lerp(v13[0], mid[0], q), lerp(v13[1], mid[1], q))
    elif t < 20.9:
        z = 0.55; a = mid
    else:
        q = ease_io((t - 20.9) / 1.9)
        z = lerp(0.55, 1.3, q); a = (lerp(mid[0], v12[0], q), lerp(mid[1], v12[1], q))
    cam.z = z
    cam.x, cam.y = a[0] * SPD + hx, a[1] * SPD + hy
    cam.roll = -0.8 + 1.2 * math.sin(st * 0.3) + hr
    cam.keystone = -0.00008
    # rack focus: foreground candle sharp then page
    if t < 20.6:
        cam.focus = 2.2
    else:
        cam.focus = lerp(1.72, 2.2, ease_io((t - 21.1) / 0.8))
    cam.aperture = 1.25
    # spread image
    if t < 19.55:
        lv = 'spreadB'
    elif t < 20.65:
        th = math.pi * ease_io((t - 19.55) / 1.1)
        lv = mips_of(turn_spread(max(0.02, min(math.pi - 0.02, th))))
    else:
        lv = 'spreadA'
    bible_base(fr, cam, t, lv)
    if t < 19.55:
        fr.add_layer(get_img('hlB13'), cam, SPD, 0, SPY, SPK, alpha=0.9)
        fr.add_layer(get_img('hlB13_glow'), cam, SPD, 0, SPY, SPK, emissive=True, gain=0.25)
    if t > 20.65:
        h1 = ease((t - 21.3) / 0.8)
        fr.add_layer(get_img('hlA12'), cam, SPD, 0, SPY, SPK, alpha=0.35 * h1)
        h2 = ease((t - 22.45) / 0.6)
        if h2 > 0:
            fr.add_layer(get_img('hlA12key'), cam, SPD, 0, SPY, SPK, alpha=h2)
            fr.add_layer(get_img('hlA12key_glow'), cam, SPD, 0, SPY, SPK, emissive=True, gain=0.45 * h2 * (0.9 + 0.1 * math.sin(t * 4)))
    fx, fy, fsize, fl = bible_candle(fr, cam, t)
    lights = [(fx, fy, 1150 * (fsize / 40) ** 0.4, (1.0, 0.64, 0.3), 2.4 * fl), (W * 0.6, H * 1.1, 900, (0.9, 0.6, 0.35), 0.35)]
    if t > 20.6:
        cx, cy, ck, cd = 470, 640, 0.5, 1.72
        fr.add_layer(get_img('candle'), cam, cd, cx, cy, ck)
        gx, gy, gs, gf = candle_flame(fr, cam, cd, cx, cy, ck, t, 7, inten=0.7)
        lights.append((gx, gy, 600, (1.0, 0.62, 0.28), 0.9 * gf))
        lens_flare(fr, gx, gy - gs * 0.4, 0.6)
    Lm = light_map(lights, (0.06, 0.07, 0.1))
    add_smoke_haze(fr, Lm, t, 0.05)
    add_dust(fr, cam, t, Lm, 4)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.7)
    return Lm


# ============ S3 / S8 cell ============
CK, CX, CY = 0.8, 0, 0


def cell_common(fr, cam, t, dawn=0.0, pose_t=0.0, shaft_gain=1.0):
    fr.add_layer(get_img('cell_bg'), cam, 4.0, CX, CY, CK)
    if dawn < 1:
        fr.add_layer(get_img('win_moon'), cam, 4.0, CX, CY, CK, emissive=True, gain=1.0 - dawn)
    if dawn > 0:
        fr.add_layer(get_img('win_dawn'), cam, 4.0, CX, CY, CK, emissive=True, gain=dawn * 1.3)
    sm = smoke_field(t * 0.6, 8, -14)
    E0 = fr.E.copy()
    fr.add_layer(get_img('shaft'), cam, 3.98, CX, CY, CK, emissive=True, gain=1.0)
    scol = np.array([0.55, 0.68, 1.0]) * (1 - dawn) + np.array([1.0, 0.72, 0.38]) * dawn
    fr.E = E0 + (fr.E - E0) * ((0.12 + 0.26 * sm[..., None]) * scol * (1 + 1.4 * dawn) * shaft_gain)
    fr.add_layer(get_img('patch'), cam, 4.0, CX, CY, CK, emissive=True, gain=0.12 + 0.3 * dawn)
    fr.add_layer(get_img('shackle'), cam, 3.95, -560, 260, 0.55)
    # Paul
    pose = lerp_pose(POSES['seat'], POSES['stand'], ease_io(pose_t))
    breath = 4 * math.sin(t * 1.3)
    pose['head'] = (pose['head'][0], pose['head'][1] + breath)
    pose['sh'] = (pose['sh'][0], pose['sh'][1] + breath * 0.6)
    size, fk = 1100, 0.62
    alb, em, anc = cached(('paul', round(pose_t, 3), round(breath, 1)), lambda: draw_figure(pose, size, rim_dir=(-1, -0.2), rim2_dir=(-0.4, -1)))
    feet = (-220, 760)
    fcy = feet[1] - (anc[1] - alb.size[1] / 2) * fk
    fr.add_layer(mips_of(alb), cam, 3.7, feet[0], fcy, fk)
    fr.add_layer(mips_of(em), cam, 3.7, feet[0], fcy, fk, emissive=True, gain=0.7 + 0.8 * dawn)
    # floor candle
    fr.add_layer(get_img('candle'), cam, 3.6, 70, 700, 0.26)
    return candle_flame(fr, cam, 3.6, 70, 700, 0.26, t, 3, inten=0.9)


def scene3(t, fr, tt):
    st = t - 12.68
    cam = Cam()
    p = ease_io(st / 5.1)
    hx, hy, hr = handheld(t, 1.0, 3)
    cam.z = lerp(0.35, 0.85, p)
    a = (lerp(260, -150, p), lerp(-560, 380, p))
    if tt is not None and tt > 17.5:
        q = ease(min(1, (tt - 17.5) / 0.3)) ** 1.5
        cx, cy = child_pos(70, 700, 0.26, 0, 1, (0, -230))
        cam.z = lerp(cam.z, 3.45, q)
        a = (lerp(a[0], cx, q), lerp(a[1], cy, q))
    cam.x, cam.y = a[0] * 4.0 + hx, a[1] * 4.0 + hy
    cam.roll = lerp(1.5, -1.0, p) + hr
    cam.focus = 3.7
    cam.aperture = 1.0
    fx, fy, fsize, fl = cell_common(fr, cam, t)
    fr.add_layer(get_img('bars'), cam, 1.6, 25, 0, 0.8)
    wx, wy, _ = project(cam, 4.0, CX + (1740 - 1350) * CK, CY + (850 - 1900) * CK)
    px, py, _ = project(cam, 3.8, -220, 560)
    lights = [(fx, fy, 450, (1.0, 0.62, 0.28), 1.6 * fl),
              (wx, wy, 800, (0.45, 0.55, 0.85), 1.0),
              (px, py, 700, (0.4, 0.5, 0.8), 0.7)]
    Lm = light_map(lights, (0.07, 0.08, 0.12))
    add_smoke_haze(fr, Lm, t, 0.04, (0.7, 0.8, 1.0))
    add_dust(fr, cam, t, Lm, 3, 0.8)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.4)
    return Lm


def scene8(t, fr, tt):
    st = t - 44.45
    cam = Cam()
    p = ease_io(st / 6.8)
    hx, hy, hr = handheld(t, 0.9, 8)
    stand = ease_io((t - 49.9) / 1.25)
    cam.z = lerp(0.25, 0.8, p)
    a = (lerp(60, -100, p), lerp(-150, lerp(330, 170, stand), p))
    cam.x, cam.y = a[0] * 4.0 + hx, a[1] * 4.0 + hy
    cam.roll = lerp(-1.0, 0.8, p) + hr
    cam.focus = 3.7
    cam.aperture = 1.0
    dawn = ease_io((t - 44.8) / 4.8)
    fx, fy, fsize, fl = cell_common(fr, cam, t, dawn=dawn, pose_t=stand)
    wx, wy, _ = project(cam, 4.0, CX + (1740 - 1350) * CK, CY + (850 - 1900) * CK)
    px, py, _ = project(cam, 3.8, -220, 560)
    wc = np.array([0.45, 0.55, 0.85]) * (1 - dawn) + np.array([1.0, 0.7, 0.38]) * dawn
    lights = [(fx, fy, 380, (1.0, 0.62, 0.28), 1.2 * fl),
              (wx, wy, 800 + 500 * dawn, tuple(wc), 0.8 + 1.6 * dawn),
              (px, py, 650 + 300 * dawn, tuple(wc), 0.55 + 1.1 * dawn)]
    Lm = light_map(lights, (0.07 + 0.03 * dawn, 0.08 + 0.02 * dawn, 0.12))
    add_smoke_haze(fr, Lm, t, 0.05, tuple(wc * 0.8 + 0.2))
    add_dust(fr, cam, t, Lm, 8, 1.0)
    lens_flare(fr, wx, wy, 0.5 * dawn)
    return Lm


# ============ S5 parchment greek ============
def s5_layers():
    def mk():
        ref = ink_layer('Filipenses 4:12', F_SERIF_I, 92, seed=4)
        gr = gold_layer('μεμύημαι', F_SERIF_I, 250, seed=5)
        sub = ink_layer('«iniciado en un misterio»', F_SERIF_I, 108, color=(0.30, 0.19, 0.07), seed=6)
        return ref, gr, sub
    return cached('s5', mk)


def scene5(t, fr, tt):
    st = t - 23.25
    cam = Cam()
    p = ease_io(st / 8.1)
    hx, hy, hr = handheld(t, 0.8, 5)
    cam.z = lerp(0.3, 0.72, p)
    a = (lerp(-30, 10, p), lerp(40, 40, p))
    cam.x, cam.y = a[0] * 2.0 + hx, a[1] * 2.0 + hy
    cam.roll = lerp(-2.5, 1.2, p) + hr
    cam.focus = 2.0
    cam.aperture = 1.0
    fr.add_layer(get_img('wood_table'), cam, 2.5, 0, 0, 0.6, rot=8)
    pk, psx, psy, prot = 0.42, 0, 0, -3
    fr.add_layer(get_img('parch2_sh'), cam, 2.01, 16, 22, pk, rot=prot, alpha=0.9)
    fr.add_layer(get_img('parch2'), cam, 2.0, psx, psy, pk, rot=prot)
    (rc, rm), (gc, gm), (sc_, sm_) = s5_layers()
    pw, ph = 1900, 2600
    r1 = ease((t - 23.5) / 0.8)
    if r1 > 0:
        ox, oy = child_pos(psx, psy, pk, prot, 1, (0, 430 - ph / 2))
        fr.add_layer(mips_of(reveal(rc, rm, r1, 40)), cam, 2.0, ox, oy, pk, rot=prot)
    gp = np.clip((t - 24.4) / 2.3, 0, 1)
    gpos = child_pos(psx, psy, pk, prot, 1, (0, 1150 - ph / 2))
    glow_amt = ease((t - 25.8) / 3.0)
    if gp > 0:
        fr.add_layer(mips_of(reveal(gc, gm, gp, 60)), cam, 2.0, gpos[0], gpos[1], pk, rot=prot)
        fr.add_layer(mips_of(glow_of(gm, 1.0, 26)), cam, 2.0, gpos[0], gpos[1], pk, rot=prot, emissive=True, gain=(0.08 + 0.3 * glow_amt) * gp)
    sp = np.clip((t - 29.6) / 1.5, 0, 1)
    if sp > 0:
        ox, oy = child_pos(psx, psy, pk, prot, 1, (0, 1560 - ph / 2))
        fr.add_layer(mips_of(reveal(sc_, sm_, sp, 50)), cam, 2.0, ox, oy, pk, rot=prot)
    fr.add_layer(get_img('quill'), cam, 1.96, 300, 600, 0.42, rot=-38)
    fr.add_layer(get_img('inkpot'), cam, 1.94, 370, -600, 0.42)
    fx, fy, fsize, fl = bible_candle(fr, cam, t, -420, -470, 1.75, 0.45, seed=5, inten=1.0 + 0.4 * glow_amt)
    gx, gy, _ = project(cam, 2.0, gpos[0], gpos[1])
    lights = [(fx, fy, (800 + 500 * glow_amt) * (fsize / 40) ** 0.4, (1.0, 0.64, 0.3), (1.0 + 0.9 * glow_amt) * fl),
              (gx, gy, 380 + 250 * glow_amt, (1.0, 0.78, 0.42), 0.3 + 1.3 * glow_amt * gp)]
    Lm = light_map(lights, (0.06, 0.07, 0.1))
    add_smoke_haze(fr, Lm, t, 0.05)
    add_dust(fr, cam, t, Lm, 5)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.8)
    return Lm


# ============ S6 tables ============
def light_x(t):
    keys = [(31.3, 0), (33.2, 0), (34.0, -1), (34.75, -1), (35.25, 1), (36.5, 1), (37.0, -1), (37.4, -1), (37.75, -0.3)]
    for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
        if a <= t <= b:
            return lerp(va, vb, ease_io((t - a) / (b - a)))
    return keys[-1][1] if t > keys[-1][0] else 0


def scene6(t, fr, tt):
    st = t - 31.3
    cam = Cam()
    hx, hy, hr = handheld(t, 0.8, 6)
    lx = light_x(t)
    cam.z = lerp(0.2, 0.4, ease_io(st / 6.4))
    cam.x = lx * 70 * 2 + hx
    cam.y = 120 * 2 + hy
    cam.roll = lx * 0.8 + hr
    cam.focus = 2.0
    cam.aperture = 0.9
    fr.add_layer(get_img('cell_bg'), cam, 3.6, 0, -330, 0.6)
    TX = 285
    fr.add_layer(get_img('table_empty'), cam, 2.0, -TX, 260, 0.42)
    fr.add_layer(get_img('table_full'), cam, 2.0, TX, 260, 0.42)
    lights = []
    on = ease((t - 31.4) / 0.6)
    beam_x = lx * TX
    bx, by, _ = project(cam, 2.0, beam_x, 240)
    topx, topy, _ = project(cam, 2.0, beam_x * 0.7, -1100)
    # volumetric cone
    cone = Image.new('L', (W // 4, H // 4), 0)
    cw0, cw1 = 40, 300
    ImageDraw.Draw(cone).polygon([((topx - cw0) / 4, topy / 4), ((topx + cw0) / 4, topy / 4), ((bx + cw1) / 4, (by + 60) / 4), ((bx - cw1) / 4, (by + 60) / 4)], fill=255)
    cone = cone.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)
    ca = np.asarray(cone, np.float32) / 255
    sm = smoke_field(t * 0.7, 6, -18)
    fr.E += (ca * (0.25 + 0.6 * sm))[..., None] * np.array([1.0, 0.78, 0.45]) * 0.32 * on
    lights.append((bx, by - 40, 420, (1.0, 0.72, 0.38), 2.6 * on))
    lights.append((bx, by - 400, 700, (1.0, 0.72, 0.38), 0.5 * on))
    Lm = light_map(lights, (0.08, 0.09, 0.13))
    add_dust(fr, cam, t, Lm, 6, 1.2)
    return Lm


# ============ S7 answer ============
def s7_layers():
    def mk():
        l1 = ink_layer('«todo lo puedo»', F_SERIF_I, 150, seed=11)
        l2 = ink_layer('no significa', F_SERIF_I, 100, color=(0.25, 0.16, 0.08), seed=12)
        l3 = ink_layer('todo lo voy a', F_SERIF_I, 130, seed=13)
        l4 = ink_layer('lograr', F_SERIF_I, 230, seed=14)
        l5 = ink_layer('significa', F_SERIF_I, 100, color=(0.25, 0.16, 0.08), seed=15)
        l6 = ink_layer('todo lo puedo', F_SERIF_I, 130, seed=16)
        g = gold_layer('atravesar', F_SERIF_BI, 250, seed=17)
        return l1, l2, l3, l4, l5, l6, g
    return cached('s7', mk)


S7Y = [430, 650, 880, 1130, 1420, 1610, 1950]


def strike_layer(w, h, p, seed=0):
    """gold ink strike-through stroke (wavy), progress p"""
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    n = 40
    pts = []
    for i in range(n + 1):
        x = 30 + (w - 60) * i / n
        y = h / 2 + 10 * math.sin(i * 0.5 + seed) - 18 * (i / n - 0.5)
        pts.append((x, y))
    cut = int(n * p)
    if cut >= 1:
        for i in range(cut):
            wdt = 26 - 10 * abs(i / n - 0.5)
            d.line([pts[i], pts[i + 1]], fill=255, width=int(wdt))
            r = wdt / 2
            d.ellipse([pts[i + 1][0] - r, pts[i + 1][1] - r, pts[i + 1][0] + r, pts[i + 1][1] + r], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    col = gold_rgb(h, w, seed)
    return col, m


def scene7(t, fr, tt):
    st = t - 37.75
    cam = Cam()
    frozen = 42.0 <= tt < 42.6
    tc = t
    hx, hy, hr = handheld(tc, 0.7, 7)
    # camera follows writing line
    yline = [(37.75, 430), (39.6, 560), (40.6, 880), (41.9, 1130), (43.4, 1420), (44.45, 1800)]
    yy = yline[-1][1]
    for (a, va), (b, vb) in zip(yline[:-1], yline[1:]):
        if a <= tc <= b:
            yy = lerp(va, vb, ease_io((tc - a) / (b - a)))
            break
    if tc < yline[0][0]:
        yy = yline[0][1]
    pk, prot = 0.45, 2
    _, ly = child_pos(0, 0, pk, prot, 1, (0, yy - 1350))
    push = ease_io((tc - 43.6) / 0.9)
    cam.z = lerp(0.62, 0.8, ease_io(st / 6)) + 0.12 * push
    cam.x = hx + 10
    cam.y = ly * 2.0 + hy
    cam.roll = lerp(-1.0, 0.5, ease_io(st / 6)) + hr
    cam.focus = 2.0
    cam.aperture = 1.0
    fr.add_layer(get_img('wood_table'), cam, 2.5, 0, 0, 0.6, rot=-6)
    fr.add_layer(get_img('parch3_sh'), cam, 2.01, 16, 22, pk, rot=prot, alpha=0.9)
    fr.add_layer(get_img('parch3'), cam, 2.0, 0, 0, pk, rot=prot)
    L = s7_layers()
    times = [(38.55, 1.0), (39.65, 0.7), (40.5, 0.6), (41.2, 0.7), (42.0, 0.4), (42.75, 0.75), (43.65, 0.6)]
    ph = 2700
    lograr_pos = None
    for i, ((col, m), (t0, du)) in enumerate(zip(L, times)):
        p = np.clip((t - t0) / du, 0, 1)
        if p <= 0:
            continue
        ox, oy = child_pos(0, 0, pk, prot, 1, (0 if i != 6 else 0, S7Y[i] - ph / 2))
        if i == 3:
            lograr_pos = (ox, oy, m.shape)
        if i == 6:
            fr.add_layer(mips_of(reveal(col, m, p, 80)), cam, 1.99, ox, oy, pk, rot=prot)
            g = 0.10 + 0.3 * math.exp(-((t - 44.0) / 0.5) ** 2)
            fr.add_layer(mips_of(glow_of(m, p, 34)), cam, 1.99, ox, oy, pk, rot=prot, emissive=True, gain=g)
        else:
            fr.add_layer(mips_of(reveal(col, m, p, 40)), cam, 2.0, ox, oy, pk, rot=prot)
    # strike-through on 'lograr'
    sp = np.clip((t - 42.03) / 0.4, 0, 1)
    if sp > 0 and lograr_pos:
        ox, oy, shp = lograr_pos
        col, m = strike_layer(shp[1] + 60, 160, sp, 3)
        fr.add_layer(mips_of(to_rgba_img(col, m)), cam, 1.995, ox, oy + 10 * pk, pk, rot=prot)
        fr.add_layer(mips_of(glow_of(m, 1.0, 14)), cam, 1.995, ox, oy + 10 * pk, pk, rot=prot, emissive=True, gain=0.22)
    fx, fy, fsize, fl = bible_candle(fr, cam, tc, 400, -520, 1.75, 0.48, seed=7)
    lights = [(fx, fy, 950 * (fsize / 40) ** 0.4, (1.0, 0.64, 0.3), 1.3 * fl)]
    ap = ease((t - 43.65) / 0.5)
    if ap > 0:
        ox, oy = child_pos(0, 0, pk, prot, 1, (0, S7Y[6] - ph / 2))
        gx, gy, _ = project(cam, 2.0, ox, oy)
        lights.append((gx, gy, 500, (1.0, 0.78, 0.42), 0.8 * ap))
    Lm = light_map(lights, (0.06, 0.07, 0.1))
    add_smoke_haze(fr, Lm, tc, 0.05)
    add_dust(fr, cam, tc, Lm, 7)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.7)
    return Lm


# ============ S9/S10 final Bible ============
def scene9(t, fr, tt):
    st = t - 51.25
    cam = Cam()
    p = ease_io(st / 9.9)
    hx, hy, hr = handheld(t, 0.7, 9)
    v13 = spread_off(608, 490)
    cam.z = lerp(1.35, -0.25, p)
    a = (lerp(v13[0], 20, p), lerp(v13[1], 40, p))
    cam.x, cam.y = a[0] * SPD + hx, a[1] * SPD + hy
    cam.keystone = lerp(-0.00003, -0.00034, p)
    cam.roll = lerp(-0.5, 2.0, p) + hr
    cam.focus = 2.2
    cam.aperture = 0.9
    bible_base(fr, cam, t)
    fr.add_layer(get_img('hlB13'), cam, SPD, 0, SPY, SPK, alpha=0.95)
    fr.add_layer(get_img('hlB13_glow'), cam, SPD, 0, SPY, SPK, emissive=True, gain=0.3 * (0.85 + 0.15 * math.sin(t * 2.5)))
    fx, fy, fsize, fl = bible_candle(fr, cam, t)
    lights = [(fx, fy, 1150 * (fsize / 40) ** 0.4, (1.0, 0.64, 0.3), 2.5 * fl), (W * 0.6, H * 1.1, 900, (0.9, 0.6, 0.35), 0.35)]
    Lm = light_map(lights, (0.08, 0.09, 0.13))
    add_smoke_haze(fr, Lm, t, 0.05)
    add_dust(fr, cam, t, Lm, 9)
    lens_flare(fr, fx, fy - fsize * 0.4, 0.9)
    return Lm
