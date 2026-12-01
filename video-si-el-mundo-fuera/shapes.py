"""Reusable vector drawings: globe, people, animals, buildings, icons."""
from lib import *

# ---------- dotted globe ----------
_CONT = [  # lon, lat, sx, sy, weight
    (-100, 48, 28, 16, 1), (-85, 35, 12, 10, .8), (-115, 62, 25, 9, 1), (-42, 72, 12, 7, .9),
    (-60, -12, 14, 18, 1), (-68, -38, 7, 12, .9), (-75, 5, 8, 8, .8),
    (15, 50, 14, 8, .9), (25, 60, 14, 8, .8), (20, 8, 15, 16, 1), (25, -18, 10, 12, 1), (45, 20, 8, 8, .7),
    (90, 50, 35, 13, 1), (100, 65, 30, 8, .9), (78, 20, 7, 8, .9), (105, 25, 12, 10, .9), (115, 0, 12, 5, .6),
    (135, -25, 14, 9, 1), (138, 37, 3, 6, .7), (0, -82, 180, 6, 1),
]


def _landmask(lon, lat):
    v = 0
    for (lo, la, sx, sy, w) in _CONT:
        d = ((lon - lo + 180) % 360) - 180
        v += w * math.exp(-((d / sx) ** 2 + ((lat - la) / sy) ** 2))
    v += 0.18 * math.sin(lon * 0.21) * math.cos(lat * 0.17)
    return v


LAND = []
for la in range(-86, 87, 4):
    step = 4 / max(math.cos(math.radians(la)), 0.15)
    lo = -180.0
    while lo < 180:
        if _landmask(lo, la) > 0.55:
            LAND.append((math.radians(lo), math.radians(la)))
        lo += step
LAND = np.array(LAND)


def globe(ctx, cx, cy, r, rot, tilt=0.35, land=LB, glow=True, ocean=True):
    if glow:
        g = cairo.RadialGradient(cx, cy, r * 0.9, cx, cy, r * 1.35)
        g.add_color_stop_rgba(0, *LB, 0.22)
        g.add_color_stop_rgba(1, *LB, 0)
        ctx.set_source(g)
        circle(ctx, cx, cy, r * 1.35)
        ctx.fill()
    if ocean:
        g = cairo.RadialGradient(cx - r * .35, cy - r * .35, r * .1, cx, cy, r)
        g.add_color_stop_rgb(0, *hx('#2f3a96'))
        g.add_color_stop_rgb(1, *hx('#171a55'))
        ctx.set_source(g)
        circle(ctx, cx, cy, r)
        ctx.fill()
    lon = LAND[:, 0] + rot
    lat = LAND[:, 1]
    x = np.cos(lat) * np.sin(lon)
    y0 = np.sin(lat)
    z0 = np.cos(lat) * np.cos(lon)
    y = y0 * math.cos(tilt) - z0 * math.sin(tilt)
    z = y0 * math.sin(tilt) + z0 * math.cos(tilt)
    vis = z > 0.02
    for lo_, hi_, a in ((0.02, 0.35, 0.45), (0.35, 0.7, 0.75), (0.7, 1.01, 1.0)):
        m = vis & (z >= lo_) & (z < hi_)
        for xi, yi, zi in zip(x[m], y[m], z[m]):
            circle(ctx, cx + xi * r, cy - yi * r, r * 0.017 * (0.55 + 0.45 * zi))
        rgb(ctx, land, a)
        ctx.fill()
    # terminator shading
    g = cairo.LinearGradient(cx - r, cy - r, cx + r, cy + r)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.06)
    g.add_color_stop_rgba(0.55, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.45)
    ctx.set_source(g)
    circle(ctx, cx, cy, r)
    ctx.fill()
    circle(ctx, cx, cy, r)
    rgb(ctx, LB, 0.9)
    ctx.set_line_width(max(3, r * 0.02))
    ctx.stroke()


def logo_globe(ctx, cx, cy, r, t, lw=None):
    """brand globe outline with meridians (like the cierre)"""
    lw = lw or r * 0.065
    ctx.save()
    ctx.set_line_width(lw * 0.55)
    rgb(ctx, LB, 0.85)
    ctx.save()
    circle(ctx, cx, cy, r)
    ctx.clip()
    # rotating meridians
    for k in range(3):
        ph = (t * 0.25 + k / 3) % 1.0
        sx = math.cos(ph * math.pi)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(max(abs(sx), 0.02), 1)
        circle(ctx, 0, 0, r)
        ctx.restore()
        ctx.stroke()
    for la in (-0.5, 0, 0.5):
        yy = cy + la * r
        ww = r * math.sqrt(1 - la * la)
        ctx.move_to(cx - ww, yy)
        ctx.curve_to(cx - ww * .5, yy + r * 0.07, cx + ww * .5, yy + r * 0.07, cx + ww, yy)
        ctx.stroke()
    ctx.restore()
    circle(ctx, cx, cy, r)
    ctx.set_line_width(lw)
    rgb(ctx, LB)
    ctx.stroke()
    ctx.restore()


# ---------- people ----------
def person(ctx, x, yb, h, kind=0):
    """silhouette standing at baseline yb, height h. path only (caller fills)"""
    hr = h * 0.095
    ctx.new_sub_path()
    ctx.arc(x, yb - h + hr, hr, 0, 2 * math.pi)
    sw = h * 0.15  # shoulder half width
    top = yb - h + hr * 2 + h * 0.02
    if kind == 1:  # dress
        ctx.move_to(x - sw * 0.8, top + h * 0.04)
        ctx.curve_to(x - sw, top, x + sw, top, x + sw * 0.8, top + h * 0.04)
        ctx.line_to(x + sw * 1.25, yb - h * 0.25)
        ctx.line_to(x - sw * 1.25, yb - h * 0.25)
        ctx.close_path()
        rrect(ctx, x - sw * 0.55, yb - h * 0.28, sw * 0.38, h * 0.28, sw * 0.18)
        rrect(ctx, x + sw * 0.17, yb - h * 0.28, sw * 0.38, h * 0.28, sw * 0.18)
    else:
        rrect(ctx, x - sw, top, sw * 2, h * 0.42, sw * 0.6)
        rrect(ctx, x - sw * 0.9, top + h * 0.3, sw * 0.82, yb - top - h * 0.3, sw * 0.38)
        rrect(ctx, x + sw * 0.08, top + h * 0.3, sw * 0.82, yb - top - h * 0.3, sw * 0.38)
    # arms
    rrect(ctx, x - sw * 1.42, top + h * 0.02, sw * 0.42, h * 0.38, sw * 0.21)
    rrect(ctx, x + sw * 1.0, top + h * 0.02, sw * 0.42, h * 0.38, sw * 0.21)


def puff(ctx, x, y, p, size=60, col=WH):
    """smoke puff particles, p 0..1"""
    if p <= 0 or p >= 1:
        return
    e = ease_out(p)
    rnd = random.Random(int(x * 13 + y))
    for i in range(12):
        a = i / 12 * 2 * math.pi + rnd.uniform(-.3, .3)
        d = size * (0.3 + 1.1 * e) * rnd.uniform(0.7, 1.2)
        rr = size * (0.18 + 0.25 * e) * rnd.uniform(0.6, 1.2)
        circle(ctx, x + math.cos(a) * d, y + math.sin(a) * d - e * size * 0.4, rr)
        rgb(ctx, col, (1 - p) * 0.55)
        ctx.fill()
    circle(ctx, x, y, size * (0.2 + 1.4 * e))
    rgb(ctx, col, (1 - p) * 0.7)
    ctx.set_line_width(5 * (1 - p) + 1)
    ctx.stroke()


# ---------- animals (side silhouettes, box ~300x200, ground y=200, facing right) ----------
WOLF = [(8, 122), (26, 98), (52, 84), (82, 76), (150, 74), (200, 70), (224, 58), (230, 32), (238, 10), (247, 30),
        (256, 38), (282, 52), (300, 60), (296, 71), (268, 76), (246, 86), (240, 112), (243, 150), (246, 194), (234, 197),
        (228, 150), (222, 128), (214, 150), (216, 194), (204, 197), (198, 140), (172, 116), (122, 116), (104, 140),
        (110, 194), (98, 197), (90, 150), (84, 132), (78, 150), (78, 194), (66, 197), (64, 140), (62, 110), (44, 106), (24, 126), (12, 132)]
HORSE = [(4, 116), (14, 80), (34, 62), (60, 58), (150, 60), (182, 48), (202, 24), (208, 4), (216, 16), (226, 14),
         (262, 50), (262, 62), (242, 62), (226, 54), (212, 62), (206, 96), (208, 134), (212, 194), (200, 197), (196, 136),
         (190, 132), (192, 194), (180, 197), (176, 128), (150, 120), (92, 120), (82, 132), (86, 194), (74, 197), (68, 138),
         (62, 134), (60, 194), (48, 197), (46, 122), (42, 96), (36, 88), (28, 104), (12, 124)]
BEAR = [(16, 124), (24, 84), (54, 58), (100, 44), (140, 30), (172, 30), (196, 46), (204, 60), (206, 44), (218, 36),
        (232, 44), (244, 52), (262, 60), (276, 72), (288, 80), (292, 94), (284, 104), (262, 108), (240, 114), (226, 126),
        (230, 194), (196, 197), (192, 158), (176, 152), (110, 152), (100, 160), (102, 194), (66, 197), (58, 160), (36, 150), (20, 138)]


def animal(ctx, shape, x, yb, w, flip=False):
    """draw path of animal with baseline yb, centered x, width w"""
    sc = w / 300
    pts = [((-(px - 150) if flip else (px - 150)) * sc + x, (py - 200) * sc + yb) for px, py in shape]
    smooth_path(ctx, pts, True, 0.35)


# ---------- buildings ----------
def make_buildings(seed, n, x0, x1, yb, hmin, hmax, wmin=90, wmax=180):
    rnd = random.Random(seed)
    out = []
    x = x0
    while x < x1:
        w = rnd.randint(wmin, wmax)
        h = rnd.randint(hmin, hmax)
        out.append(dict(x=x, w=w, h=h, yb=yb, roof=rnd.choice([0, 0, 1, 2]), seed=rnd.random()))
        x += w + rnd.randint(-10, 14)
    return out


def building_path(ctx, b, dx=0):
    x, w, h, yb = b['x'] + dx, b['w'], b['h'], b['yb']
    ctx.rectangle(x, yb - h, w, h)
    if b['roof'] == 1:
        ctx.rectangle(x + w * 0.3, yb - h - 30, w * 0.4, 30)
        ctx.rectangle(x + w * 0.48, yb - h - 90, 5, 60)
    elif b['roof'] == 2:
        ctx.move_to(x + w * 0.15, yb - h)
        ctx.line_to(x + w * 0.5, yb - h - 60)
        ctx.line_to(x + w * 0.85, yb - h)
        ctx.close_path()


def windows_of(b, cw=18, ch=24, gx=16, gy=20, margin=16):
    out = []
    x, w, h, yb = b['x'], b['w'], b['h'], b['yb']
    cols = max(1, int((w - 2 * margin + gx) // (cw + gx)))
    offx = (w - (cols * cw + (cols - 1) * gx)) / 2
    rows = int((h - 2 * margin + gy) // (ch + gy))
    for r in range(rows):
        for c in range(cols):
            out.append((x + offx + c * (cw + gx), yb - h + margin + r * (ch + gy), cw, ch))
    return out


# ---------- icons ----------
def icon_clock(ctx, x, y, r, t, spin=0.0):
    circle(ctx, x, y, r)
    rgb(ctx, WH)
    ctx.set_line_width(r * 0.2)
    ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    a1 = t * 0.6 + spin * 2 * math.pi
    a2 = t * 0.05 + spin * 2 * math.pi / 12
    ctx.move_to(x, y)
    ctx.line_to(x + math.sin(a1) * r * 0.65, y - math.cos(a1) * r * 0.65)
    ctx.move_to(x, y)
    ctx.line_to(x + math.sin(a2) * r * 0.42, y - math.cos(a2) * r * 0.42)
    ctx.set_line_width(r * 0.18)
    rgb(ctx, OR)
    ctx.stroke()


def icon_bolt(ctx, x, y, s, col=OR):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.02, 0.12), (-0.2, 1), (0.55, -0.15), (0.03, -0.15), (0.28, -1)]
    poly(ctx, [(x + px * s, y + py * s) for px, py in pts])
    rgb(ctx, col)
    ctx.fill()


def icon_pin(ctx, x, y, s, col=WH):
    ctx.new_sub_path()
    ctx.arc(x, y - s * 0.3, s * 0.55, math.pi * 0.85, math.pi * 2.15)
    ctx.line_to(x, y + s * 0.85)
    ctx.close_path()
    rgb(ctx, col)
    ctx.fill()
    circle(ctx, x, y - s * 0.3, s * 0.22)
    rgb(ctx, OR)
    ctx.fill()


def icon_flask(ctx, x, y, s, col=WH):
    ctx.move_to(x - s * 0.22, y - s)
    ctx.line_to(x - s * 0.22, y - s * 0.3)
    ctx.line_to(x - s * 0.75, y + s * 0.75)
    ctx.curve_to(x - s * 0.8, y + s * 0.95, x - s * 0.7, y + s, x - s * 0.55, y + s)
    ctx.line_to(x + s * 0.55, y + s)
    ctx.curve_to(x + s * 0.7, y + s, x + s * 0.8, y + s * 0.95, x + s * 0.75, y + s * 0.75)
    ctx.line_to(x + s * 0.22, y - s * 0.3)
    ctx.line_to(x + s * 0.22, y - s)
    ctx.close_path()
    rgb(ctx, col)
    ctx.fill()
    ctx.move_to(x - s * 0.5, y + s * 0.45)
    ctx.line_to(x + s * 0.5, y + s * 0.45)
    ctx.line_to(x + s * 0.68, y + s * 0.8)
    ctx.line_to(x - s * 0.68, y + s * 0.8)
    ctx.close_path()
    rgb(ctx, OR)
    ctx.fill()


def icon_warn(ctx, x, y, s, col=OR):
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    poly(ctx, [(x, y - s), (x + s * 1.1, y + s * 0.85), (x - s * 1.1, y + s * 0.85)])
    rgb(ctx, col)
    ctx.set_line_width(s * 0.25)
    ctx.stroke_preserve()
    ctx.fill()
    rrect(ctx, x - s * 0.1, y - s * 0.45, s * 0.2, s * 0.75, s * 0.1)
    circle(ctx, x, y + s * 0.55, s * 0.12)
    rgb(ctx, DARK)
    ctx.fill()
    ctx.restore()


def icon_radiation(ctx, x, y, r, rot=0, col=OR):
    circle(ctx, x, y, r)
    rgb(ctx, col)
    ctx.fill()
    for k in range(3):
        a = rot + k * 2 * math.pi / 3 - math.pi / 2
        ctx.move_to(x + math.cos(a - 0.5) * r * 0.25, y + math.sin(a - 0.5) * r * 0.25)
        ctx.arc(x, y, r * 0.8, a - 0.5, a + 0.5)
        ctx.arc_negative(x, y, r * 0.25, a + 0.5, a - 0.5)
        ctx.close_path()
    circle(ctx, x, y, r * 0.14)
    rgb(ctx, DARK)
    ctx.fill()


def bottle_path(ctx, x, y, L, D):
    """horizontal bottle, cap at left, x,y = left of cap center"""
    cap = L * 0.07
    neck = L * 0.12
    sh = L * 0.1
    r = D / 2
    nr = D * 0.2
    rrect(ctx, x, y - nr * 1.15, cap, nr * 2.3, 6)
    ctx.move_to(x + cap, y - nr)
    ctx.line_to(x + cap + neck, y - nr)
    ctx.curve_to(x + cap + neck + sh * 0.6, y - nr, x + cap + neck + sh * 0.4, y - r, x + cap + neck + sh, y - r)
    ctx.line_to(x + L - r * 0.4, y - r)
    ctx.curve_to(x + L, y - r, x + L, y + r, x + L - r * 0.4, y + r)
    ctx.line_to(x + cap + neck + sh, y + r)
    ctx.curve_to(x + cap + neck + sh * 0.4, y + r, x + cap + neck + sh * 0.6, y + nr, x + cap + neck, y + nr)
    ctx.line_to(x + cap, y + nr)
    ctx.close_path()
