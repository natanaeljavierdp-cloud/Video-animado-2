"""Ilustraciones planas: higuera, siluetas, palomas, mesas, templo, mapa, libro."""
import math, numpy as np
from gfx import *

def leaf_pts(cx, cy, s, ang):
    """hoja de higuera palmeada de 5 lóbulos; ang = dirección (rad, 0 = derecha, y hacia arriba)."""
    lobes = [(0, 1.0), (0.78, 0.86), (-0.78, 0.86), (1.55, 0.6), (-1.55, 0.6)]
    pts = []
    for ph in np.linspace(-math.pi, math.pi, 120, endpoint=False):
        r = 0.24 + max(w * math.exp(-((ph - pk) / 0.33) ** 2) for pk, w in lobes) * 0.76
        r *= s
        pts.append((cx + r * math.cos(ang + ph), cy - r * math.sin(ang + ph)))
    return pts

def draw_leaf(pen, cx, cy, s, ang, fill, line, vein, lw=1.6):
    pen.poly(leaf_pts(cx, cy, s, ang), fill=fill, outline=line, width=lw)
    for pk, w in [(0, 0.9), (0.78, 0.7), (-0.78, 0.7)]:
        a = ang + pk
        pen.line([(cx, cy), (cx + s * w * math.cos(a), cy - s * w * math.sin(a))], vein, lw * 0.8)
    pen.line([(cx, cy), (cx - s * 0.35 * math.cos(ang), cy + s * 0.35 * math.sin(ang))], line, lw * 1.4)

def gen_branches(rng, x, y, ang, ln, wd, depth, segs, tips):
    x2 = x + math.cos(ang) * ln; y2 = y - math.sin(ang) * ln
    segs.append((x, y, x2, y2, wd, wd * 0.66, depth))
    if depth == 0: tips.append((x2, y2)); return
    n = 3 if depth >= 3 else 2
    spread = 0.95 if depth >= 3 else 0.7
    for i in range(n):
        off = (i / (n - 1) - 0.5) * 2 * spread if n > 1 else 0
        a = ang + off + rng.uniform(-0.18, 0.18)
        a = max(0.15, min(math.pi - 0.15, a))
        gen_branches(rng, x2, y2, a, ln * rng.uniform(0.66, 0.8), wd * 0.66, depth - 1, segs, tips)

def gen_roots(rng, x, y, ang, ln, wd, depth, segs):
    x2 = x + math.cos(ang) * ln; y2 = y - math.sin(ang) * ln
    segs.append((x, y, x2, y2, wd, wd * 0.6, depth))
    if depth == 0: return
    for i in range(2 if depth > 1 else 3):
        a = ang + rng.uniform(-0.75, 0.75)
        a = max(-math.pi + 0.25, min(-0.25, a))
        gen_roots(rng, x2, y2, a, ln * rng.uniform(0.6, 0.78), wd * 0.6, depth - 1, segs)

def seg_poly(x, y, x2, y2, w1, w2):
    dx, dy = x2 - x, y2 - y; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
    return [(x + nx * w1 / 2, y + ny * w1 / 2), (x2 + nx * w2 / 2, y2 + ny * w2 / 2),
            (x2 - nx * w2 / 2, y2 - ny * w2 / 2), (x - nx * w1 / 2, y - ny * w1 / 2)]

def make_tree(state="lush", seed=3, roots=False, n_leaves=280, fruits=0):
    """devuelve (sprite RGBa, ancla_x, ancla_y). Lienzo 1000 x (1100 o 1560). Base en (500,1060)."""
    H = 1560 if roots else 1100
    pen = Pen(1200, H, 2)
    rng = np.random.default_rng(seed)
    segs, tips = [], []
    bx, by = 600, 1060
    # tronco corto y ramas abiertas (porte típico de higuera)
    gen_branches(rng, bx, by, math.pi / 2 + 0.05, 250, 58, 4, segs, tips)
    dry = state == "dry"
    tc, tl = (GRAY, GRAY_D) if dry else (TRUNK, TRUNK_D)
    if roots:
        rs = []
        for a in (-0.45, -0.95, -1.6, -2.2, -2.7):
            gen_roots(rng, bx + (a + 1.6) * 14, by - 6, a, 150, 34, 3, rs)
        for (x, y, x2, y2, w1, w2, d) in rs:
            pen.poly(seg_poly(x, y, x2, y2, w1, w2), fill=tc, outline=tl, width=2)
            pen.ell(x2, y2, w2 / 2, fill=tc)
    for (x, y, x2, y2, w1, w2, d) in segs:
        pen.poly(seg_poly(x, y, x2, y2, w1, w2), fill=tc, outline=tl, width=2.2)
        pen.ell(x2, y2, w2 / 2 + 0.5, fill=tc)
    for (x, y, x2, y2, w1, w2, d) in segs:   # brillo dorado fino en un lado
        if d >= 2:
            pen.line([(x - w1 * 0.22, y), (x2 - w2 * 0.22, y2)], GOLD_L if not dry else GRAY_L, 1.6)
    if state in ("lush", "fruit"):
        pts = []
        for _ in range(n_leaves):
            if rng.random() < 0.55:
                tx, ty = tips[rng.integers(len(tips))]
                x, y = tx + rng.normal(0, 55), ty + rng.normal(0, 50)
            else:
                a = rng.uniform(0, 2 * math.pi); r = math.sqrt(rng.random())
                x, y = 600 + 400 * r * math.cos(a), 470 + 270 * r * math.sin(a)
            pts.append((y + rng.normal(0, 40), x, y))
        pts.sort()
        for i, (_, x, y) in enumerate(pts):
            depth = i / len(pts)
            col = [GREEN_D, GREEN, GREEN_L, GREEN_XL][min(3, int(depth * 3.2 + rng.uniform(0, 0.8)))]
            line = tuple(int(c * 0.72) for c in col)
            draw_leaf(pen, x, y, rng.uniform(40, 62), rng.uniform(0.6, 2.5), col, line,
                      GOLD_L if rng.random() < 0.5 else tuple(min(255, int(c * 1.18)) for c in col), 1.5)
        fr = []
        for _ in range(fruits):
            a = rng.uniform(0, 2 * math.pi); r = math.sqrt(rng.random()) * 0.92
            fx, fy = 600 + 380 * r * math.cos(a), 480 + 250 * r * math.sin(a)
            fr.append((fx, fy))
            rr = rng.uniform(15, 20)
            pen.ell(fx, fy, rr, rr * 1.12, fill=(214, 168, 72), outline=GOLD, width=2.2)
            pen.ell(fx - rr * 0.3, fy - rr * 0.35, rr * 0.28, fill=(246, 226, 168))
            pen.line([(fx, fy - rr * 1.1), (fx + 3, fy - rr * 1.5)], TRUNK_D, 2.5)
        make_tree.last_fruits = fr
    elif dry:
        for _ in range(22):   # hojitas secas colgando
            tx, ty = tips[rng.integers(len(tips))]
            x, y = tx + rng.normal(0, 25), ty + rng.normal(10, 20)
            pen.poly([(x, y), (x - 7, y + 22), (x + 2, y + 34), (x + 8, y + 20)], fill=(168, 150, 118), outline=(120, 106, 84), width=1.4)
    make_tree.last_tips = tips
    return pen.done(), 600, 1060

def make_root_glow():
    """solo raíces, para el brillo dorado."""
    pen = Pen(1200, 1560, 2); rng = np.random.default_rng(11)
    segs, tips = [], []
    gen_branches(rng, 600, 1060, math.pi / 2 + 0.05, 250, 58, 4, segs, tips)  # mismo estado de rng
    rs = []
    for a in (-0.45, -0.95, -1.6, -2.2, -2.7):
        gen_roots(rng, 600 + (a + 1.6) * 14, 1054, a, 150, 34, 3, rs)
    for (x, y, x2, y2, w1, w2, d) in rs:
        pen.poly(seg_poly(x, y, x2, y2, w1 + 6, w2 + 6), fill=GOLD_L)
    return pen.done()

# ---------------- personas en silueta ----------------
def make_person(pose="down", phase=0.0, jesus=False, color=NAVY, hood=True):
    pen = Pen(300, 420, 3); X0, Y0 = 150, 400
    def P(x, y): return (X0 + x, Y0 + y)
    col = color + (255,)
    sw = math.sin(phase * 2 * math.pi) if pose == "walk" else 0
    bob = abs(math.cos(phase * 2 * math.pi)) * 4 if pose == "walk" else 0
    oy = -bob
    # pies
    for sx in (-1, 1):
        st = sx * sw * 14
        pen.ell(*P(sx * 12 + st, -6 + oy * 0), 13, 7, fill=col)
    # túnica
    robe = [P(-28, -238 + oy), P(28, -238 + oy), P(36, -150 + oy), P(46 + sw * 5, -10), P(30, -4), P(-30, -4), P(-46 + sw * 5, -10), P(-36, -150 + oy)]
    pen.poly(robe, fill=col)
    # brazos
    aw = 15
    def arm(pts): pen.line([P(x, y + oy) for x, y in pts], col, aw)
    if pose in ("down", "walk"):
        s2 = sw * 10
        arm([(-30, -226), (-40 - s2 * 0.3, -170), (-38 - s2, -122)]); arm([(30, -226), (40 + s2 * 0.3, -170), (38 + s2, -122)])
    elif pose == "reach":
        arm([(-30, -226), (-40, -170), (-38, -122)]); arm([(28, -228), (70, -280), (104, -332)])
        pen.ell(*P(108, -338 + oy), 10, fill=col)
    elif pose == "raised":
        arm([(-28, -226), (-62, -262), (-56, -320)]); arm([(28, -226), (62, -262), (56, -320)])
        pen.ell(*P(-56, -326 + oy), 10, fill=col); pen.ell(*P(56, -326 + oy), 10, fill=col)
    elif pose == "point":
        arm([(-30, -226), (-40, -170), (-38, -122)]); arm([(28, -226), (90, -230), (130, -236)])
    elif pose == "carry":
        arm([(-30, -226), (-50, -190), (-20, -165)]); arm([(30, -226), (50, -190), (20, -165)])
        pen.rect(*P(-34, -200 + oy), *P(34, -150 + oy), fill=col, r=6)
    # cuello y cabeza
    pen.rect(*P(-10, -258 + oy), *P(10, -230 + oy), fill=col)
    if jesus:
        pen.ell(*P(0, -262 + oy), 27, 34, fill=col)
        pen.poly([P(-26, -262 + oy), P(26, -262 + oy), P(32, -218 + oy), P(-32, -218 + oy)], fill=col)
    elif hood:
        pen.ell(*P(0, -266 + oy), 26, 30, fill=col)
        pen.poly([P(-26, -266 + oy), P(26, -266 + oy), P(34, -226 + oy), P(-34, -226 + oy)], fill=col)
    pen.ell(*P(0, -270 + oy), 22, 25, fill=col)
    if jesus:   # contorno dorado fino y faja: identificación respetuosa, sin rostro
        pen.poly(robe, outline=GOLD_L, width=2.2)
        pen.line([P(-26, -232 + oy), P(36, -120 + oy)], GOLD_L, 3)
    return pen.done()

_pc = {}
def person(pose="down", phase=0.0, jesus=False, color=NAVY):
    ph = int(round(phase * 12)) % 12 if pose == "walk" else 0
    k = (pose, ph, jesus, color)
    if k not in _pc: _pc[k] = make_person(pose, ph / 12, jesus, color)
    return _pc[k]
PERSON_ANCHOR = (150, 400)

# ---------------- paloma ----------------
def make_dove(wing):
    pen = Pen(120, 90, 3); body = (240, 241, 244); ln = NAVY
    pen.poly([(14, 52), (38, 42), (38, 62)], fill=body, outline=ln, width=1.6)            # cola
    pen.ell(60, 50, 30, 14, fill=body, outline=ln, width=1.8)                             # cuerpo
    pen.ell(92, 40, 11, fill=body, outline=ln, width=1.8)                                 # cabeza
    pen.poly([(102, 38), (112, 41), (102, 44)], fill=GOLD)                               # pico
    wy = {0: -34, 1: 0, 2: 26}[wing]
    pen.poly([(48, 46), (78, 46), (58 + 4, 46 + wy), (40, 46 + wy * 0.9)], fill=(226, 230, 236), outline=ln, width=1.6)
    return pen.done()
DOVES = None
def doves():
    global DOVES
    if DOVES is None: DOVES = [make_dove(i) for i in range(3)]
    return DOVES

# ---------------- mesa de cambista ----------------
def make_table():
    pen = Pen(200, 110, 3)
    pen.rect(6, 20, 194, 38, fill=(120, 92, 62), outline=NAVY, width=2)
    pen.line([(10, 22), (190, 22)], GOLD_L, 2)
    for x in (22, 178):
        pen.line([(x, 38), (x - 4 if x < 100 else x + 4, 104)], NAVY, 7)
    pen.line([(22, 70), (178, 70)], NAVY, 4)
    return pen.done()   # ancla esquina inferior izquierda (18, 104)

def make_coin():
    pen = Pen(24, 24, 3); pen.ell(12, 12, 9, fill=(214, 172, 80), outline=GOLD, width=1.6); return pen.done()

def make_cage():
    pen = Pen(60, 56, 3)
    pen.arc(30, 30, 24, 22, 180, 360, NAVY, 2.5); pen.line([(6, 52), (54, 52)], NAVY, 3)
    for x in range(10, 54, 9): pen.line([(x, 52), (x, 14 + abs(x - 30) * 0.5)], NAVY, 1.4)
    return pen.done()

# ---------------- templo (líneas doradas) ----------------
def draw_temple(pen, cx=540, base=1260, s=1.0, crowd=False):
    G = GOLD; F = (240, 230, 206); F2 = (232, 218, 186); lw = 3 * s
    X = lambda x: cx + (x - 540) * s; Y = lambda y: base + (y - 1260) * s
    # pórticos laterales
    for x0, x1 in ((60, 330), (750, 1020)):
        pen.rect(X(x0), Y(1000), X(x1), Y(1036), fill=F2, outline=G, width=lw)
        pen.poly([(X(x0 - 10), Y(1000)), (X(x1 + 10), Y(1000)), (X(x1 - 10), Y(980)), (X(x0 + 10), Y(980))], fill=F, outline=G, width=lw)
        for x in np.arange(x0 + 14, x1 - 4, 30):
            pen.line([(X(x), Y(1036)), (X(x), Y(1250))], G, 2.4 * s)
            pen.rect(X(x - 7), Y(1036), X(x + 7), Y(1044), fill=G)
    # santuario
    pen.rect(X(330), Y(860), X(750), Y(1250), fill=F, outline=G, width=lw)
    pen.rect(X(290), Y(640), X(790), Y(880), fill=F, outline=G, width=lw)
    for x in np.arange(300, 790, 22): pen.line([(X(x), Y(640)), (X(x + 8), Y(620))], G, 2 * s)
    pen.line([(X(290), Y(620)), (X(790), Y(620))], G, 2 * s)
    for y in (700, 820): pen.line([(X(296), Y(y)), (X(784), Y(y))], G, 1.8 * s)
    for x in (360, 430, 650, 720):
        pen.line([(X(x), Y(880)), (X(x), Y(1250))], G, 3 * s)
        pen.rect(X(x - 12), Y(872), X(x + 12), Y(884), fill=G)
    pen.rect(X(470), Y(760), X(610), Y(1250), fill=(48, 52, 62), outline=G, width=lw)
    pen.arc(X(540), Y(760), 70 * s, 40 * s, 180, 360, G, 3 * s)
    for i in range(7):   # vid dorada sobre la puerta
        pen.ell(X(478 + i * 21), Y(742), 7 * s, fill=G)
    # plataforma y escalones
    pen.rect(X(40), Y(1250), X(1040), Y(1290), fill=F2, outline=G, width=lw)
    for i in range(4):
        pen.line([(X(380 - i * 18), Y(1300 + i * 14)), (X(700 + i * 18), Y(1300 + i * 14))], G, 2 * s)

# ---------------- libro (como el logo) ----------------
def draw_book(pen, cx, cy, s, col=GOLD, lw=4):
    w, h = 300 * s, 190 * s
    for side in (-1, 1):
        pts = []
        for i in range(31):
            u = i / 30; x = cx + side * u * w
            y = cy - h / 2 - math.sin(u * math.pi) * 18 * s + u * 6 * s
            pts.append((x, y))
        pen.line(pts, col, lw)
        pts2 = [(cx + side * (i / 30) * w, cy + h / 2 - math.sin(i / 30 * math.pi) * 18 * s + 10 * s) for i in range(31)]
        pen.line(pts2, col, lw)
        pen.line([pts[-1], pts2[-1]], col, lw)
        for k in range(1, 5):   # líneas de texto
            yy = cy - h / 2 + k * h / 5.2
            pen.line([(cx + side * 40 * s, yy), (cx + side * (w - 40 * s), yy + 4 * s)], col + (110,) if len(col) == 3 else col, lw * 0.5)
    pen.line([(cx, cy - h / 2 - 2 * s), (cx, cy + h / 2 + 10 * s)], col, lw)
    bx = cx + 70 * s   # marcapáginas
    pen.poly([(bx, cy - h / 2 - 14 * s), (bx + 34 * s, cy - h / 2 - 14 * s), (bx + 34 * s, cy - h / 2 + 90 * s),
              (bx + 17 * s, cy - h / 2 + 70 * s), (bx, cy - h / 2 + 90 * s)], fill=col)

def make_soft_dot(r):
    n = int(r * 6) | 1; y, x = np.mgrid[:n, :n] - n // 2
    a = np.exp(-(x ** 2 + y ** 2) / (2 * (r * 0.9) ** 2))
    out = np.zeros((n, n, 4), np.uint8); out[..., 0] = 236; out[..., 1] = 200; out[..., 2] = 120; out[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")
