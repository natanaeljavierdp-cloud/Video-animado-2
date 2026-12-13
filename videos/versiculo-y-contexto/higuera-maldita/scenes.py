"""Escenas de 'La higuera que Jesús maldijo'. Tiempos en segundos globales (sincronizados con la voz)."""
import math, numpy as np
from gfx import *
from art import *

C = {}   # caché de capas por proceso
def once(key, fn):
    if key not in C: C[key] = fn()
    return C[key]

def flipped(spr, key):
    return once(("flip", key), lambda: spr.transpose(Image.FLIP_LEFT_RIGHT))

def pers(dst, pose, phase, jesus, wx, wy, cam, p=1.0, sc=1.0, alpha=1.0, flip=False, color=NAVY):
    spr = person(pose, phase, jesus, color)
    if flip: spr = flipped(spr, (pose, int(round(phase * 12)) % 12 if pose == "walk" else 0, jesus, color))
    ax = 300 - PERSON_ANCHOR[0] if flip else PERSON_ANCHOR[0]
    put(dst, spr, ax, PERSON_ANCHOR[1], wx, wy, cam, p, sc, 0, alpha, key=("p", pose, phase, jesus, flip, color))

def tsp(txt, f, col, **k): return once(("t", txt, f.path, f.size, col), lambda: text_sprite(txt, f, col, **k))
def rsp(segs, f): return once(("r", tuple(segs), f.path, f.size), lambda: rich_sprite(segs, f))
def screen(dst, spr, x, y, alpha=1.0, sc=1.0, rise=0.0):
    draw_sprite(dst, spr, spr.width / 2, spr.height / 2, x, y + rise, sc, 0, alpha)
def appear(dst, spr, x, y, t, t0, dur=0.45, sc_from=0.96):
    a = ramp(t, t0, t0 + dur)
    if a > 0: screen(dst, spr, x, y, a, lerp(sc_from, 1, eout((t - t0) / dur)), (1 - eout((t - t0) / dur)) * 30)

def chip(txt, col=GOLD):
    def mk():
        f = font("xbold", 40); w = int(f.getlength(txt)) + 70
        pen = Pen(w + 20, 96, 2); pen.rect(10, 10, w + 10, 86, fill=(250, 247, 240), outline=col, width=3, r=38)
        pen.text((w + 20) / 2, 48, txt, f, col); return pen.done()
    return once(("chip", txt, col), mk)

def citation(txt):
    def mk():
        f = font("xbold", 60); w = int(f.getlength(txt))
        pen = Pen(w + 300, 110, 2); cx = (w + 300) / 2
        pen.text(cx, 55, txt, f, GOLD)
        pen.line([(10, 58), (cx - w / 2 - 24, 58)], GOLD, 3); pen.line([(cx + w / 2 + 24, 58), (w + 290, 58)], GOLD, 3)
        pen.ell(cx - w / 2 - 24, 58, 6, fill=GOLD); pen.ell(cx + w / 2 + 24, 58, 6, fill=GOLD)
        return pen.done()
    return once(("cite", txt), mk)

def hills(pen, ybase, amp, seed, fill, outline=None, lw=2.5, freq=(1.3, 2.7, 5.1)):
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 3)
    xs = np.linspace(-120, 1200, 140)
    ys = ybase - amp * (0.55 * np.sin(xs / 1080 * freq[0] * 3.14 + ph[0]) + 0.3 * np.sin(xs / 1080 * freq[1] * 3.14 + ph[1]) + 0.15 * np.sin(xs / 1080 * freq[2] * 3.14 + ph[2]))
    pts = list(zip(xs, ys)) + [(1200, 2150), (-120, 2150)]
    pen.poly(pts, fill=fill)
    if outline: pen.line(list(zip(xs, ys)), outline, lw)

def sun_glow(r, col=(250, 228, 170)):
    def mk():
        n = int(r * 4); y, x = np.mgrid[:n, :n] - n / 2; d = np.sqrt(x * x + y * y) / r
        a = np.clip(np.exp(-(d ** 2) * 1.6) * 0.85 + (d < 0.42) * 0.4, 0, 1)
        out = np.zeros((n, n, 4), np.uint8); out[..., :3] = col; out[..., 3] = (a * 255).astype(np.uint8)
        return Image.fromarray(out, "RGBA").convert("RGBa")
    return once(("sun", r, col), mk)

def rays_sprite():
    def mk():
        n = 2400; y, x = np.mgrid[:n, :n] - n / 2; ang = np.arctan2(y, x); d = np.sqrt(x * x + y * y)
        a = (np.cos(ang * 9) * 0.5 + 0.5) ** 6 * np.exp(-d / 900) * (d > 60)
        out = np.zeros((n, n, 4), np.uint8); out[..., 0] = 252; out[..., 1] = 232; out[..., 2] = 180
        out[..., 3] = (a * 120).astype(np.uint8)
        return Image.fromarray(out, "RGBA").resize((1200, 1200), Image.LANCZOS).convert("RGBa")
    return once("rays", mk)

def fill_layer(col):
    return once(("fill", col), lambda: Image.new("RGBA", (LW, LH), col + (255,)).convert("RGBa"))

# =============== 1. GANCHO 0 – 9.0 ===============
FREEZE1 = 8.08
def s_hook(dst, t):
    tt = min(t, FREEZE1)
    cam = Cam(1.0 + 0.10 * ease(tt / FREEZE1), 540 + 14 * math.sin(tt * 0.4), 960 - 30 * ease(tt / FREEZE1))
    sky = once("h_sky", lambda: vgrad([(-200, (250, 247, 240)), (800, (249, 240, 222)), (1360, (243, 218, 182))]))
    def far():
        pen = layer_pen(); pen.ell(300, 1280, 110, fill=(250, 232, 186))
        hills(pen, 1330, 70, 1, (224, 210, 182), GOLD_L, 2); return pen.done()
    def mid():
        pen = layer_pen()
        pen.poly([(-120, 1385), (1200, 1385), (1200, 2150), (-120, 2150)], fill=(226, 214, 180))
        hills(pen, 1400, 25, 4, (214, 204, 160), None)
        for i in range(6):
            y = 1450 + i * i * 22; pen.line([(-120, y), (1200, y + 10)], (206, 194, 150), 2)
        pen.poly([(300, 2150), (800, 2150), (585, 1420), (548, 1420)], fill=(236, 222, 190))
        pen.line([(300, 2150), (548, 1420)], GOLD_L, 3); pen.line([(800, 2150), (585, 1420)], GOLD_L, 3)
        return pen.done()
    def fg():
        pen = layer_pen(); rng = np.random.default_rng(9)
        for _ in range(70):
            x = rng.uniform(-100, 1180); y = rng.uniform(1820, 2050)
            if 280 < x < 820: continue
            for k in range(4):
                a = math.pi / 2 + rng.uniform(-0.5, 0.5); l = rng.uniform(30, 70)
                pen.line([(x, y), (x + math.cos(a) * l, y - math.sin(a) * l)], (96, 120, 72), 3)
        for _ in range(8):
            x = rng.choice([rng.uniform(-80, 260), rng.uniform(840, 1160)]); y = rng.uniform(1880, 2000)
            pen.ell(x, y, rng.uniform(18, 34), rng.uniform(10, 18), fill=(190, 178, 150), outline=GOLD_L, width=2)
        return pen.done()
    put_layer(dst, sky, cam, 0.1)
    put_layer(dst, once("h_far", far), cam, 0.3)
    put_layer(dst, once("h_mid", mid), cam, 0.6)
    tree, ax, ay = once("tree_lush", lambda: make_tree("lush", 3))
    put(dst, tree, ax, ay, 640, 1440, cam, 0.8, 0.86, 0.5 * math.sin(tt * 1.4), ramp(tt, 0.0, 0.6), key="tree_lush")
    put_layer(dst, once("h_fg", fg), cam, 1.25)
    # signo de interrogación dorado
    if tt > 2.8:
        q = once("qmark", lambda: text_sprite("?", font("serifb", 560), GOLD))
        qg, pad = once("qmark_g", lambda: glow_of(q, 28, (252, 246, 230), 1.6))
        k = back((tt - 2.8) / 0.5)
        X, Y, ze = cam.map(800, 760, 1.05)
        rot = 9 + 3 * math.sin(tt * 1.7)
        draw_sprite(dst, qg, qg.width / 2, qg.height / 2, X, Y, ze * k, rot, 0.95)
        draw_sprite(dst, q, q.width / 2, q.height / 2, X, Y, ze * k, rot)
    if tt > 6.15:
        sp = rsp([("¿", GOLD), ("Injusto", NAVY), ("?", GOLD)], font("black", 150))
        g, pad = once("inj_g", lambda: glow_of(sp, 22, (250, 246, 236), 2.2))
        a = ramp(tt, 6.15, 6.5); sc = lerp(1.25, 1.0, eout((tt - 6.15) / 0.35))
        draw_sprite(dst, g, g.width / 2, g.height / 2, 540, 1640, sc, -3, a)
        draw_sprite(dst, sp, sp.width / 2, sp.height / 2, 540, 1640, sc, -3, a)

# =============== 2a. MAPA 9.0 – 11.1 ===============
MAP_J = (300, 1180); MAP_B = (820, 1020)
def map_path():
    pts = []
    for i in range(61):
        u = i / 60; p0, p1, p2 = MAP_B, (600, 820), MAP_J
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]
        pts.append((x, y))
    return pts
def s_map(dst, t):
    u = t - 9.0
    cam = Cam(1.06 + 0.06 * ease(u / 2.3), lerp(610, 470, ease(u / 2.3)), 1080)
    def base():
        pen = layer_pen()
        pen.rect(-120, -200, 1200, 2120, fill=PARCH)
        pen.rect(40, 560, 1040, 1660, fill=(244, 238, 222), outline=GOLD, width=4, r=24)
        pen.rect(56, 576, 1024, 1644, outline=GOLD_L, width=1.6, r=18)
        rng = np.random.default_rng(2)
        for k in range(6):   # curvas de nivel del Monte de los Olivos
            pen.ell(600, 1000, 120 + k * 46, 60 + k * 24, outline=(214, 196, 150), width=1.6)
        pen.text(600, 1000, "Monte de los", font("serifi", 34), GOLD); pen.text(600, 1040, "Olivos", font("serifi", 34), GOLD)
        # Jerusalén: murallas y templo
        jx, jy = MAP_J
        pen.rect(jx - 120, jy - 70, jx + 120, jy + 80, fill=(234, 224, 198), outline=NAVY, width=3)
        for x in range(jx - 120, jx + 121, 30): pen.rect(x - 6, jy - 84, x + 6, jy - 70, fill=NAVY)
        for x in (jx - 120, jx + 120): pen.rect(x - 16, jy - 100, x + 16, jy + 80, fill=(234, 224, 198), outline=NAVY, width=3)
        pen.rect(jx - 40, jy - 40, jx + 40, jy + 30, fill=GOLD_P, outline=GOLD, width=3)
        pen.rect(jx - 14, jy - 10, jx + 14, jy + 30, fill=GOLD)
        pen.text(jx, jy + 140, "Jerusalén", font("black", 64), NAVY)
        # Betania: casitas
        bx, by = MAP_B
        for dx, dy in ((-50, 10), (10, -20), (60, 20)):
            pen.rect(bx + dx - 26, by + dy - 20, bx + dx + 26, by + dy + 22, fill=(234, 224, 198), outline=NAVY, width=3)
            pen.poly([(bx + dx - 32, by + dy - 20), (bx + dx, by + dy - 46), (bx + dx + 32, by + dy - 20)], fill=GOLD_P, outline=NAVY, width=3)
        pen.text(bx, by + 110, "Betania", font("black", 64), NAVY)
        # rosa de los vientos
        cx, cy = 900, 1500
        pen.ell(cx, cy, 54, outline=GOLD, width=2.5)
        for a in range(4):
            ang = a * math.pi / 2; pen.poly([(cx + math.cos(ang) * 70, cy - math.sin(ang) * 70), (cx + math.cos(ang + 0.6) * 16, cy - math.sin(ang + 0.6) * 16), (cx, cy), (cx + math.cos(ang - 0.6) * 16, cy - math.sin(ang - 0.6) * 16)], fill=GOLD if a == 1 else GOLD_P, outline=GOLD, width=1.5)
        pen.text(cx, cy - 96, "N", font("xbold", 34), GOLD)
        return pen.done()
    put_layer(dst, once("m_base", base), cam, 1.0)
    pts = map_path(); prog = ease((u - 0.2) / 1.7)
    dot = once("m_dot", lambda: (lambda p: (p.ell(10, 10, 7, fill=GOLD), p.done())[1])(Pen(20, 20, 3)))
    n = int(prog * 60)
    for i in range(0, n + 1, 2): put(dst, dot, 10, 10, pts[i][0], pts[i][1], cam, 1.0)
    if prog > 0.02:
        x, y = pts[n]
        pers(dst, "walk", u * 1.8, True, x, y - 14, cam, 1.0, 0.22, flip=True)
    if u > 1.3:
        put(dst, tsp("≈ 3 km", font("xbold", 40), GOLD), 60, 30, 560, 1170, cam, 1.0, 1.0, 0, ramp(u, 1.3, 1.6))

# =============== 2b. CAMINO AL AMANECER 11.1 – 14.45 ===============
def s_walk(dst, t):
    u = t - 11.1
    cam = Cam(1.0 + 0.05 * u / 3.4, 520 + 30 * u, 980)
    sky = once("w_sky", lambda: vgrad([(-200, (246, 238, 222)), (700, (247, 228, 200)), (1300, (244, 202, 156))]))
    put_layer(dst, sky, cam, 0.05)
    sg = sun_glow(260)
    put(dst, sg, sg.width / 2, sg.height / 2, 460, 1290, cam, 0.1)
    def far():
        pen = layer_pen(); pen.ell(460, 1290, 120, fill=(250, 222, 160))
        hills(pen, 1290, 80, 5, (220, 196, 164), GOLD_L, 2); return pen.done()
    def mid():
        pen = layer_pen(); hills(pen, 1330, 60, 8, (198, 176, 140), GOLD, 2.5, (1.0, 2.0, 4.0)); return pen.done()
    def near():
        pen = layer_pen()
        pen.poly([(-120, 1500), (1200, 1470), (1200, 2150), (-120, 2150)], fill=(168, 146, 112))
        pen.line([(-120, 1500), (1200, 1470)], GOLD, 3)
        pen.poly([(-120, 1560), (1200, 1530), (1200, 1600), (-120, 1640)], fill=(186, 164, 128))
        return pen.done()
    put_layer(dst, once("w_far", far), cam, 0.25)
    put_layer(dst, once("w_mid", mid), cam, 0.5)
    # la higuera aparece de lejos (12.9 s)
    ap = ramp(t, 12.85, 13.5)
    if ap > 0:
        tree, ax, ay = once("tree_lush", lambda: make_tree("lush", 3))
        put(dst, tree, ax, ay, 860, 1300, cam, 0.5, 0.38 * lerp(0.8, 1.0, ap), 0, ap, key="tree_lush")
        ring = once("ring", lambda: (lambda p: (p.ell(100, 100, 88, outline=GOLD, width=4), p.done())[1])(Pen(200, 200, 2)))
        k = (t - 12.85) / 1.2
        if k < 1: put(dst, ring, 100, 100, 860, 1210, cam, 0.5, 1.0 + 1.4 * k, 0, (1 - k) * 0.9)
    put_layer(dst, once("w_near", near), cam, 1.0)
    for i in range(5):
        x = 330 + 80 * u - i * 120
        pers(dst, "walk", u * 1.5 + i * 0.27, i == 0, x, 1600 - i * 2, cam, 1.0, 0.95 - i * 0.03)

# =============== 3. SIN FRUTO 14.45 – 16.75 ===============
def s_nofruit(dst, t):
    u = t - 14.45
    zk = ease((u - 1.0) / 1.2)
    cam = Cam(1.0 + 0.55 * zk, lerp(540, 560, zk), lerp(960, 900, zk))
    sky = once("n_sky", lambda: vgrad([(-200, (246, 244, 232)), (1900, (232, 230, 206))]))
    put_layer(dst, sky, cam, 0.1)
    def br():
        pen = layer_pen(); rng = np.random.default_rng(4)
        for (x0, y0, x1, y1, w) in [(-100, 1400, 700, 700, 44), (1180, 1300, 420, 820, 38), (250, 1120, 560, 520, 26), (820, 1050, 600, 560, 22), (460, 760, 330, 500, 16)]:
            pen.poly(seg_poly(x0, y0, x1, y1, w, w * 0.55), fill=TRUNK, outline=TRUNK_D, width=2.5)
            pen.line([(x0, y0 - w * 0.2), (x1, y1 - w * 0.12)], GOLD_L, 2)
        return pen.done()
    put_layer(dst, once("n_br", br), cam, 0.7)
    beam_a = ramp(u, 0.9, 1.5)
    if beam_a > 0:
        sg = sun_glow(300, (252, 240, 200)); put(dst, sg, sg.width / 2, sg.height / 2, 560, 860, cam, 0.7, 1.0, 0, beam_a * 0.8)
    def leaves(side):
        pen = layer_pen(); rng = np.random.default_rng(10 + side)
        x0, x1 = ((-120, 640) if side == 0 else (440, 1200))
        pts = [(rng.uniform(250, 1700), rng.uniform(x0, x1)) for _ in range(150)]
        for y, x in sorted(pts):
            col = [GREEN_D, GREEN, GREEN_L, GREEN_XL][rng.integers(4)]
            draw_leaf(pen, x, y - 80, rng.uniform(70, 115), rng.uniform(0.3, 2.8), col, tuple(int(c * 0.72) for c in col), GOLD_L, 2.2)
        return pen.done()
    op = 330 * ease((u - 0.45) / 0.75)
    sway = 6 * math.sin(u * 3)
    for side in (0, 1):
        L = once(("n_lv", side), lambda: leaves(side))
        put(dst, L, LW / 2, LH / 2, 540 + (-op if side == 0 else op) + sway, 960, cam, 0.9)
    # Jesús en silueta aparta las hojas
    jx = 300 - 60 * ease(u / 0.6); a = 1 - ramp(u, 1.1, 1.5)
    if a > 0: pers(dst, "reach", 0, True, jx, 2120, cam, 1.15, 2.0, a)

# =============== 4. VERSÍCULO 16.75 – 20.15 ===============
def s_verse(dst, t):
    u = t - 16.75
    cam = Cam(1.0 + 0.05 * u / 3.4, 540, 1000)
    def base():
        pen = layer_pen(); pen.rect(-120, -200, 1200, 2120, fill=PARCH)
        pen.rect(70, 600, 1010, 1520, fill=(250, 247, 240), outline=GOLD, width=4, r=30)
        pen.rect(90, 620, 990, 1500, outline=GOLD_L, width=1.6, r=22)
        for (x, y, a) in ((150, 680, -0.8), (930, 680, -2.3), (150, 1440, 0.8), (930, 1440, 2.3)):
            pen.poly(leaf_pts(x, y, 46, a), outline=GOLD_L, width=2)
        draw_book(pen, 540, 710, 0.22, GOLD, 3)
        return pen.done()
    put_layer(dst, once("v_base", base), cam, 1.0)
    l1 = tsp("…nada halló sino hojas,", font("serifi", 60), (60, 66, 80))
    l2 = tsp("pues no era", font("serifb", 118), NAVY)
    l3 = tsp("tiempo de higos.", font("serifb", 118), GOLD)
    for spr, y, t0 in ((l1, 880, 17.0), (l2, 1030, 17.95), (l3, 1170, 18.25)):
        a = ramp(t, t0, t0 + 0.45)
        if a > 0:
            X, Y, ze = cam.map(540, y + 26 * (1 - eout((t - t0) / 0.45)))
            draw_sprite(dst, spr, spr.width / 2, spr.height / 2, X, Y, ze, 0, a)
    for spr, y, t0 in ((citation("Marcos 11:13"), 1330, 18.9), (tsp("Reina-Valera 1960", font("semi", 34), (110, 112, 120)), 1410, 19.1)):
        a = ramp(t, t0, t0 + 0.4)
        if a > 0:
            X, Y, ze = cam.map(540, y); draw_sprite(dst, spr, spr.width / 2, spr.height / 2, X, Y, ze, 0, a)

# =============== 5. LA CLAVE 20.15 – 33.55 ===============
def bz(s):
    p0, p1, p2 = (-120, 1230), (540, 1180), (1200, 990)
    return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0], (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1])
def branch_layer():
    pen = layer_pen(); pts = [bz(i / 80) for i in range(81)]
    for i in range(80):
        w = lerp(46, 18, i / 80)
        pen.poly(seg_poly(*pts[i], *pts[i + 1], w, lerp(46, 18, (i + 1) / 80)), fill=TRUNK)
        pen.ell(*pts[i + 1], w / 2 - 0.5, fill=TRUNK)
    pen.line([(x, y - 9) for x, y in pts], GOLD_L, 2.2)
    return pen.done()
def leaf_sprite(col=GREEN_L):
    def mk():
        pen = Pen(240, 300, 2); draw_leaf(pen, 120, 140, 100, math.pi / 2, col, tuple(int(c * 0.7) for c in col), GOLD_L, 2.4)
        pen.line([(120, 175), (120, 290)], tuple(int(c * 0.6) for c in col), 6); return pen.done()
    return once(("leaf", col), mk)
LEAVES_A = [(0.16, 1, 0.85), (0.29, -1, 0.75), (0.42, 1, 0.9), (0.55, -1, 0.8), (0.68, 1, 0.85), (0.82, -1, 0.7)]
FRUITS_A = [(0.22, 1), (0.35, -1), (0.49, 1), (0.62, -1), (0.75, 1)]
def fruit_pos(s, side):
    x, y = bz(s); return x, y - 30 * side if side > 0 else y + 30
def early_fruit():
    def mk():
        pen = Pen(80, 90, 3)
        pen.line([(40, 8), (40, 26)], TRUNK_D, 5)
        pen.ell(40, 50, 26, 30, fill=(160, 170, 86), outline=GOLD, width=3); pen.ell(32, 40, 7, fill=(206, 214, 150))
        return pen.done()
    return once("efruit", mk)
FREEZE2 = 32.8
def s_key(dst, t, B=None):
    if B is None: B = t >= 28.7
    tt = min(t, FREEZE2)
    u = tt - (28.7 if B else 20.15)
    cam = Cam(1.02 + 0.05 * ease(u / 6), 540 + 10 * math.sin(u * 0.5), 1100)
    put_layer(dst, once("k_bg", lambda: vgrad([(-200, (250, 247, 240)), (1100, (246, 240, 226)), (2000, (238, 230, 210))])), cam, 0.2)
    sg = sun_glow(420, (252, 244, 222)); put(dst, sg, sg.width / 2, sg.height / 2, 540, 1100, cam, 0.3, 1.0, 0, 0.9)
    put_layer(dst, once("k_branch", branch_layer), cam, 1.0, ramp(u, 0.0 if B else 1.5, 0.4 if B else 2.1))
    if not B:
        if 20.3 < tt < 22.3:
            ttl = tsp("La clave", font("serifb", 150), GOLD)
            g, pad = once("clave_g", lambda: glow_of(ttl, 26, (252, 240, 205), 1.8))
            a = ramp(tt, 20.3, 20.75) * (1 - ramp(tt, 21.85, 22.3)); sc = lerp(0.9, 1.0, eout((tt - 20.3) / 1.2))
            draw_sprite(dst, g, g.width / 2, g.height / 2, 540, 1000, sc, 0, a)
            draw_sprite(dst, ttl, ttl.width / 2, ttl.height / 2, 540, 1000, sc, 0, a)
            orn = once("clave_orn", lambda: (lambda p: (p.line([(10, 20), (330, 20)], GOLD, 3), p.ell(170, 20, 9, fill=GOLD), p.line([(10, 20), (330, 20)], GOLD, 3), p.done())[-1])(Pen(340, 40, 2)))
            screen(dst, orn, 540, 1110, a, lerp(0.4, 1, eout((tt - 20.4) / 0.8)))
        if tt > 21.8: screen(dst, chip("EN ESA ÉPOCA DEL AÑO"), 540, 600, ramp(tt, 21.8, 22.2))
        for i, (s, side, sz) in enumerate(LEAVES_A):
            t0 = 22.1 + i * 0.4; k = back((tt - t0) / 0.45)
            if tt > t0:
                x, y = bz(s); put(dst, leaf_sprite(), 120, 290, x, y, cam, 1.0, sz * k, (0 if side > 0 else 180) + (12 if i % 2 else -10), 1.0)
        if tt > 24.7:
            put(dst, tsp("hojas nuevas", font("xbold", 50), GREEN_D), 0, 30, 90, 900, cam, 1.0, 1.0, 0, ramp(tt, 24.7, 25.1))
        for i, (s, side) in enumerate(FRUITS_A):
            t0 = 26.7 + i * 0.09
            if tt > t0:
                x, y = fruit_pos(s, side); k = back((tt - t0) / 0.4)
                ring = once("fring", lambda: (lambda p: (p.ell(60, 60, 52, outline=GOLD, width=4), p.done())[1])(Pen(120, 120, 2)))
                pulse = 1 + 0.08 * math.sin((tt - t0) * 5)
                put(dst, ring, 60, 60, x, y + 10, cam, 1.0, k * pulse, 0, 0.9)
                put(dst, early_fruit(), 40, 50, x, y + 10, cam, 1.0, k)
        if tt > 27.15:
            a = ramp(tt, 27.15, 27.55)
            def lead():
                pen = layer_pen()
                for (s, side) in FRUITS_A:
                    x, y = fruit_pos(s, side); pen.line([(540, 1420), (x, y + 10 + (40 if side < 0 else 60))], GOLD, 2.2)
                return pen.done()
            put_layer(dst, once("k_lead", lead), cam, 1.0, a)
            def pill():
                f = font("black", 58); w = int(f.getlength("frutos tempranos")) + 80
                pen = Pen(w, 110, 2); pen.rect(4, 4, w - 4, 106, fill=GOLD, r=50); pen.text(w / 2, 56, "frutos tempranos", f, (250, 247, 240)); return pen.done()
            pl = once("k_pill", pill); put(dst, pl, pl.width / 2, pl.height / 2, 540, 1450, cam, 1.0, lerp(0.9, 1, a), 0, a)
    else:
        screen(dst, chip("ESTA HIGUERA", NAVY), 540, 600, ramp(t, 28.75, 29.1))
        for i, (s, side, sz) in enumerate(LEAVES_A + [(0.36, 1, 0.95), (0.74, -1, 0.9)]):
            x, y = bz(s); put(dst, leaf_sprite(GREEN), 120, 290, x, y, cam, 1.0, sz * 1.25, (0 if side > 0 else 180) + (12 if i % 2 else -10) + 2 * math.sin(u * 2 + i), 1.0)
        if tt > 30.35:
            for i, (s, side) in enumerate(FRUITS_A):
                x, y = fruit_pos(s, side)
                dc = once("dcirc", lambda: (lambda p: (p.dashed_circle(60, 60, 44, GOLD, 4), p.done())[1])(Pen(120, 120, 2)))
                put(dst, dc, 60, 60, x, y + 10, cam, 1.0, 1.0, (tt - 30.35) * 20, ramp(tt, 30.35 + i * 0.08, 30.7 + i * 0.08))
        if tt > 31.4:
            panel = once("k_panel", lambda: (lambda p: (p.rect(10, 10, 930, 290, fill=(250, 247, 240), outline=GOLD, width=3, r=30), p.done())[1])(Pen(940, 300, 2)))
            a = ramp(tt, 31.4, 31.8)
            screen(dst, panel, 540, 1560, a * 0.95)
            appear(dst, tsp("hojas sin fruto", font("black", 92), NAVY), 540, 1490, tt, 31.45)
            appear(dst, rsp([("= ", GOLD), ("no dará fruto", GOLD)], font("black", 92)), 540, 1625, tt, 31.85)

# =============== 6. EL TEMPLO 33.55 – 40.0 ===============
TABLES = [(150, -1), (450, 1), (760, -1)]
def s_temple(dst, t):
    u = t - 33.55
    zk = ease((u - 2.6) / 1.6)
    cam = Cam(1.0 + 0.12 * zk, 540, lerp(1000, 1260, zk))
    put_layer(dst, once("t_sky", lambda: vgrad([(-200, (250, 247, 240)), (1000, (246, 238, 220)), (1300, (240, 228, 204))])), cam, 0.1)
    def temple():
        pen = layer_pen(); hills(pen, 1100, 40, 12, (232, 222, 200), None); draw_temple(pen); return pen.done()
    put_layer(dst, once("t_temple", temple), cam, 0.6, ramp(u, 0.0, 0.9))
    def court():
        pen = layer_pen(); pen.poly([(-120, 1330), (1200, 1330), (1200, 2150), (-120, 2150)], fill=(236, 226, 202))
        pen.line([(-120, 1330), (1200, 1330)], GOLD, 3)
        for i in range(9): pen.line([(-120, 1380 + i * i * 9), (1200, 1380 + i * i * 9)], (222, 208, 178), 2)
        for x in range(-400, 1500, 120): pen.line([(540 + (x - 540) * 0.35, 1330), (x, 2150)], (222, 208, 178), 2)
        return pen.done()
    put_layer(dst, once("t_court", court), cam, 0.85)
    # Jesús en la entrada (silueta, sin violencia)
    if t > 36.2:
        pers(dst, "point" if t > 37.3 else "down", 0, True, 540, 1340, cam, 0.85, 0.62, ramp(t, 36.2, 36.7))
    # mesas que se vuelcan + monedas
    table = once("table", make_table); coin = once("coin", make_coin); cage = once("cage", make_cage)
    G = 1660
    for i, (x, d) in enumerate(TABLES):
        tf = 37.46 + i * 0.2; k = (t - tf) / 0.45
        rot = 0 if k <= 0 else d * 80 * (eout(k) if k < 1 else 1 + 0.04 * math.sin((t - tf - 0.45) * 18) * math.exp(-(t - tf - 0.45) * 6))
        ax = 18 if d < 0 else 182
        put(dst, table, ax, 104, x + (0 if d < 0 else 164), G, cam, 1.0, 1.0, rot)
        if i == 1 and t < tf + 0.05:
            put(dst, cage, 30, 52, x + 82, G - 86, cam, 1.0)
        for c in range(4):
            cx0, cy0 = x + 30 + c * 34, G - 92
            if t < tf + 0.1:
                put(dst, coin, 12, 12, cx0, cy0, cam, 1.0, 0.9)
            else:
                tau = t - tf - 0.1; vx = d * (60 + c * 40) * (1 if d > 0 else 1); vy = -260 - c * 30
                y = cy0 + vy * tau + 900 * tau * tau
                if y > G - 4: y = G - 4; xx = cx0 + vx * min(tau, 0.45)
                else: xx = cx0 + vx * tau
                put(dst, coin, 12, 12, xx, y, cam, 1.0, 0.9)
    # palomas que salen volando
    rng = np.random.default_rng(21)
    for k in range(7):
        t0 = 37.62 + k * 0.1; tau = t - t0
        if tau <= 0: continue
        dirx = [-1, 1, -1, 1, 1, -1, 1][k]
        x = 540 + rng.uniform(-40, 40) + dirx * (180 + 40 * k) * tau
        y = G - 90 - (300 + 30 * k) * tau - 60 * tau * tau
        fr = [0, 1, 2, 1][int(tau * 16 + k) % 4]
        spr = doves()[fr]
        if dirx < 0: spr = flipped(spr, ("dove", fr))
        put(dst, spr, 60, 50, x, y, cam, 1.0, 0.8 + 0.05 * k, -12 * dirx * 0 + (-14 if dirx > 0 else 14), min(1, tau * 6))
    # siluetas que salen caminando hacia los lados
    for k, (x0, d) in enumerate([(60, -1), (330, -1), (650, 1), (960, 1)]):
        ts = 38.0 + k * 0.12
        if t < ts: pers(dst, "down", 0, False, x0, G + 60, cam, 1.0, 0.6, flip=d < 0)
        else:
            tau = t - ts; pers(dst, "walk", tau * 1.6, False, x0 + d * 150 * tau, G + 60, cam, 1.0, 0.6, flip=d < 0)
    if t > 36.8: appear(dst, citation("Marcos 11:15"), 540, 1790, t, 36.8)

# =============== 7. LA LECCIÓN (pantalla dividida) 40.0 – 45.5 ===============
def s_split(dst, t):
    u = t - 40.0
    camL = Cam(1.0 + 0.06 * u / 5.5, 270, 1080); camR = Cam(1.06 - 0.06 * u / 5.5, 810, 1080)
    A = Image.new("RGBA", (FW, FH), CREAM + (255,))
    put_layer(A, once("sp_l", lambda: vgrad([(-200, (247, 246, 236)), (1300, (236, 238, 218))])), camL, 0.2)
    def gl():
        pen = layer_pen(); pen.ell(270, 1400, 330, 60, fill=(196, 206, 158), outline=GOLD_L, width=2.5); return pen.done()
    put_layer(A, once("sp_gl", gl), camL, 1.0)
    tree, ax, ay = once("tree_lush", lambda: make_tree("lush", 3))
    put(A, tree, ax, ay, 270, 1400, camL, 1.0, 0.5, 0.6 * math.sin(u * 1.5), key="tree_lush")
    Bm = Image.new("RGBA", (FW, FH), CREAM + (255,))
    put_layer(Bm, once("sp_r", lambda: vgrad([(-200, (250, 247, 240)), (1300, (242, 232, 210))])), camR, 0.2)
    def tr():
        pen = layer_pen(); draw_temple(pen, 810, 1290, 0.5)
        pen.ell(810, 1420, 330, 50, fill=(232, 220, 194), outline=GOLD_L, width=2.5); return pen.done()
    put_layer(Bm, once("sp_tr", tr), camR, 1.0)
    rng = np.random.default_rng(3)
    for k in range(11):
        x = 600 + k * 44 + 8 * math.sin(u * 0.8 + k); y = 1400 + (k % 3) * 18
        pers(Bm, "walk" if k % 2 else "down", u * 0.9 + k * 0.2, False, x, y, camR, 1.0, 0.3, flip=k % 3 == 0)
    dst.alpha_composite(A.crop((0, 0, 540, FH)), (0, 0))
    dst.alpha_composite(Bm.crop((540, 0, FW, FH)), (540, 0))
    # divisor dorado
    h = ease(u / 0.7)
    dv = once("sp_div", lambda: (lambda p: (p.line([(6, 0), (6, 1000)], GOLD, 5), p.done())[1])(Pen(12, 1000, 2)))
    draw_sprite(dst, dv, 6, 0, 540, 500, 1.0, 0, 1.0) if h >= 1 else draw_sprite(dst, dv.crop((0, 0, 12, max(1, int(1000 * h)))), 6, 0, 540, 500, 1.0)
    screen(dst, chip("la higuera"), 270, 580, ramp(u, 0.3, 0.7)); screen(dst, chip("el templo"), 810, 580, ramp(u, 0.5, 0.9))
    if t > 42.1:
        panel = once("sp_panel", lambda: (lambda p: (p.rect(10, 10, 990, 300, fill=(250, 247, 240), outline=GOLD, width=3, r=30), p.done())[1])(Pen(1000, 310, 2)))
        screen(dst, panel, 540, 1640, ramp(t, 42.1, 42.4) * 0.96)
        appear(dst, tsp("apariencia por fuera,", font("black", 76), NAVY), 540, 1580, t, 42.15)
        appear(dst, tsp("sin fruto por dentro", font("black", 76), GOLD), 540, 1700, t, 43.95)

# =============== 8. AL DÍA SIGUIENTE 45.5 – 50.4 ===============
def s_dry(dst, t):
    u = t - 45.5
    zk = ease((t - 48.4) / 1.4)
    cam = Cam(1.0 + 0.28 * zk + 0.02 * u / 5, lerp(560, 640, zk), lerp(1000, 1420, zk))
    put_layer(dst, once("d_sky", lambda: vgrad([(-200, (240, 240, 236)), (1100, (234, 232, 224)), (1250, (228, 224, 212))])), cam, 0.1)
    def far():
        pen = layer_pen(); hills(pen, 1200, 50, 14, (214, 210, 198), GRAY_L, 2); return pen.done()
    put_layer(dst, once("d_far", far), cam, 0.35)
    def soil():
        pen = layer_pen(); rng = np.random.default_rng(6)
        pen.rect(-120, 1252, 1200, 2150, fill=(220, 204, 174))
        for _ in range(160):
            x, y = rng.uniform(-100, 1180), rng.uniform(1290, 2100); pen.ell(x, y, rng.uniform(2, 6), fill=(200, 182, 150))
        for k in range(4): pen.line([(-120, 1420 + k * 170), (1200, 1440 + k * 170)], (208, 190, 158), 2)
        pen.line([(-120, 1252), (1200, 1252)], GOLD, 3.5)
        for x in (380, 760, 900):
            pen.line([(x, 1252), (x + 14, 1272), (x + 4, 1290), (x + 20, 1312)], (150, 130, 100), 2.5)
        return pen.done()
    put_layer(dst, once("d_soil", soil), cam, 1.0)
    tree, ax, ay = once("tree_dry", lambda: make_tree("dry", 11, roots=True))
    put(dst, tree, ax, ay, 640, 1254, cam, 1.0, 0.95)
    gk = ramp(t, 48.5, 49.3)
    if gk > 0:
        rg = once("root_glow", lambda: glow_of(make_root_glow(), 14, (226, 182, 96), 2.0))
        spr, pad = rg; pulse = 0.75 + 0.25 * math.sin((t - 48.5) * 5)
        put(dst, spr, 600 + pad, 1060 + pad, 640, 1254, cam, 1.0, 0.95, 0, gk * pulse)
        put(dst, tree, ax, ay, 640, 1254, cam, 1.0, 0.95, 0, 0.55 * gk)
    for k, x in enumerate((150, 265, 375)):
        pose = "down" if t < 46.85 + k * 0.1 else ("point" if k == 2 else "raised")
        pers(dst, pose, 0, False, x, 1256, cam, 1.0, 0.7 - 0.03 * k)
    if t > 46.0:
        panel = once("d_panel", lambda: (lambda p: (p.rect(10, 10, 1000, 270, fill=(250, 247, 240), outline=GOLD, width=3, r=26), p.done())[1])(Pen(1010, 280, 2)))
        screen(dst, panel, 540, 1720, ramp(t, 46.0, 46.4) * 0.93)
        appear(dst, tsp("“Y pasando por la mañana, vieron que la higuera", font("serifi", 44), NAVY), 540, 1650, t, 46.05)
        appear(dst, rsp([("se había secado ", NAVY), ("desde las raíces", GOLD), (".”", NAVY)], font("serifbi", 48)), 540, 1714, t, 46.25)
        appear(dst, citation("Marcos 11:20"), 540, 1800, t, 46.6)

# =============== 9. PREGUNTA FINAL 50.4 – 55.75 ===============
def s_question(dst, t):
    u = t - 50.4
    cam = Cam(1.0 + 0.08 * u / 5.4, 540, 1060)
    put_layer(dst, once("q_sky", lambda: vgrad([(-200, (250, 240, 216)), (800, (250, 230, 196)), (1340, (246, 204, 150))])), cam, 0.05)
    r = rays_sprite(); put(dst, r, 600, 600, 540, 1250, cam, 0.15, 1.6, u * 3, 0.8)
    sg = sun_glow(300); put(dst, sg, sg.width / 2, sg.height / 2, 540, 1250, cam, 0.15)
    def hl():
        pen = layer_pen(); pen.ell(540, 1250, 140, fill=(252, 226, 160))
        hills(pen, 1330, 50, 17, (150, 170, 104), GOLD, 3, (1.0, 2.2, 4.4))
        pen.poly([(-120, 1500), (1200, 1480), (1200, 2150), (-120, 2150)], fill=(124, 146, 86)); pen.line([(-120, 1500), (1200, 1480)], GOLD, 3)
        return pen.done()
    put_layer(dst, once("q_hills", hl), cam, 0.5)
    tree, ax, ay = once("tree_fruit", lambda: make_tree("fruit", 5, fruits=48))
    fr = once("tree_fruit_pos", lambda: list(make_tree.last_fruits))
    sc = 0.95; bx, by = 540, 1500
    put(dst, tree, ax, ay, bx, by, cam, 0.8, sc, 0.4 * math.sin(u * 1.3), key="tree_fruit")
    spark = once("spark", lambda: make_soft_dot(9).convert("RGBa"))
    for i, (fx, fy) in enumerate(fr[::3]):
        tw = max(0, math.sin(u * 2.2 + i * 1.7)) ** 3
        if tw > 0.05:
            wx = bx + (fx - ax) * sc; wy = by + (fy - ay) * sc
            put(dst, spark, spark.width / 2, spark.height / 2, wx - 6, wy - 8, cam, 0.8, 1.6, 0, tw)

# =============== 10. CIERRE 55.75 – 62.0 ===============
def s_close(dst, t):
    u = t - 55.75
    cam = Cam(1.0 + 0.05 * u / 6, 540, 1080)
    fade_out = 1 - ramp(t, 61.2, 61.95)
    put_layer(dst, fill_layer(CREAM), cam, 0)
    r = rays_sprite(); put(dst, r, 600, 600, 540, 1150, cam, 0.5, 1.3, -u * 2, 0.55 * ramp(u, 0.2, 1.2) * fade_out)
    def book():
        pen = layer_pen(); draw_book(pen, 540, 1180, 1.2, GOLD, 6); return pen.done()
    a = ramp(u, 0.1, 0.9) * fade_out
    put_layer(dst, once("c_book", book), Cam(cam.z * lerp(0.94, 1, eout(u / 1.0)), 540, 1080), 1.0, a)

SCENES = [(0.0, 9.0, s_hook), (9.0, 11.1, s_map), (11.1, 14.45, s_walk), (14.45, 16.75, s_nofruit),
          (16.75, 20.15, s_verse), (20.15, 28.7, s_key), (28.7, 33.55, s_key), (33.55, 40.0, s_temple),
          (40.0, 45.5, s_split), (45.5, 50.4, s_dry), (50.4, 55.75, s_question), (55.75, 62.0, s_close)]
TRANS = {9.0: "page", 11.1: "fade", 14.45: "fade", 16.75: "fade", 20.15: "page", 28.7: "page",
         33.55: "fade", 40.0: "fade", 45.5: "page", 50.4: "fade", 55.75: "page"}
FREEZES = [(8.08, 8.42, 9.0), (32.8, 32.8, 33.55)]   # (inicio, golpe, fin)
SFX = [["rustle", 0.2], ["pop", 2.8], ["pop", 6.15], ["boom", 8.42], ["page", 9.0], ["whoosh", 11.1], ["wind", 11.0],
       ["whoosh", 14.45], ["rustle", 14.9], ["whoosh", 16.75], ["page", 20.15], ["pop", 26.7], ["page", 28.7],
       ["pop", 30.35], ["boom", 32.8], ["whoosh", 33.55], ["thud", 37.5], ["thud", 37.7], ["thud", 37.9],
       ["wings", 37.65], ["whoosh", 40.0], ["page", 45.5], ["wind", 45.6], ["whoosh", 48.45], ["whoosh", 50.4], ["page", 55.75]]
