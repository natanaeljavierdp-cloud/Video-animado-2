from lib import *
from shapes import *


def fit(surf, maxw):
    return min(1.0, maxw / surf.get_width())


# =========================== 1. EARTH / PEOPLE ===========================
P_X = [110, 215, 320, 430, 540, 650, 760, 865, 970]
P_H = [190, 150, 205, 175, 215, 160, 195, 140, 185]
P_K = [0, 1, 0, 0, 1, 0, 1, 0, 0]
P_T = [4.35, 2.55, 6.0, 3.15, 7.6, 3.7, 5.4, 4.85, 6.75]  # disappear times


def s_earth(ctx, t):
    a = ease_out(prog(t, 0, 0.8))
    sc = 0.85 + 0.15 * a
    ctx.save()
    ctx.translate(540, 870)
    ctx.scale(sc, sc)
    ctx.push_group()
    globe(ctx, 0, 0, 290, -1.2 + t * 0.32)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()
    # horizon
    yb = 1335
    ctx.move_to(40, yb + 2)
    ctx.line_to(1040, yb + 2)
    rgb(ctx, LB, 0.35)
    ctx.set_line_width(3)
    ctx.stroke()
    for x, h, k, td in zip(P_X, P_H, P_K, P_T):
        app = ease_out(prog(t, 0.2 + x / 3000, 0.7 + x / 3000))
        if t < td:
            pre = prog(t, td - 0.25, td)  # wobble before vanishing
            s = 1 + 0.08 * math.sin(pre * 30) * pre
            ctx.save()
            ctx.translate(x, yb)
            ctx.scale(s, s)
            ctx.translate(-x, -yb)
            person(ctx, x, yb, h * (0.9 + 0.1 * app), k)
            rgb(ctx, lerpc(LB, WH, pre), 0.92 * app)
            ctx.fill()
            ctx.restore()
        else:
            p = prog(t, td, td + 0.7)
            if p < 0.25:  # silhouette pops out
                q = p / 0.25
                ctx.save()
                ctx.translate(x, yb - h / 2)
                ctx.scale(1 + 0.3 * q, 1 + 0.3 * q)
                ctx.translate(-x, -(yb - h / 2))
                person(ctx, x, yb, h, k)
                rgb(ctx, WH, 0.9 * (1 - q))
                ctx.fill()
                ctx.restore()
            puff(ctx, x, yb - h * 0.5, p, 55)
            burst(ctx, x, yb - h * 0.5, t, td, LB, n=8, r0=30, r1=90, dur=0.35, width=4)
    # title
    s1 = text('¿Y SI LOS HUMANOS', F_XBOLD, 80)
    s2 = text('DESAPARECIERAN?', F_BLACK, 104, OR)
    blit(ctx, s1, 540, 1500, popsc(t, 0.9) * fit(s1, 960))
    sc2 = popsc(t, 1.25) * fit(s2, 980) * (1 + 0.03 * math.sin(t * 3))
    blit(ctx, s2, 540, 1625, sc2)


# =========================== 2. CITY LIGHTS OFF ===========================
B_BACK = make_buildings(3, 0, -40, 1120, 1650, 380, 640, 110, 190)
B_FRONT = make_buildings(7, 0, -30, 1120, 1720, 280, 560, 100, 170)
WIN = []
_r = random.Random(11)
for b in B_FRONT:
    for wdw in windows_of(b):
        lit = _r.random() > 0.12
        WIN.append((wdw, lit, _r.uniform(15.75, 20.35), _r.choice([WARM, WARM, WARM, OR]), _r.random()))
WIN_B = []
for b in B_BACK:
    for wdw in windows_of(b, 12, 16, 22, 26, 20):
        WIN_B.append((wdw, _r.random() > 0.4, _r.uniform(15.9, 20.0)))
N_LIT = sum(1 for w in WIN if w[1])
LAMPS = [(130, 17.1), (400, 18.3), (680, 19.0), (950, 19.9)]


def lit_frac(t):
    return sum(1 for w in WIN if w[1] and t < w[2]) / N_LIT


def win_on(t, toff, ph):
    if t >= toff:
        return 0.0
    if t > toff - 0.3:
        return 1.0 if math.sin((t + ph) * 70) > -0.2 else 0.25
    return 1.0


def s_city(ctx, t):
    lf = lit_frac(t)
    # city glow
    g = cairo.RadialGradient(540, 1450, 50, 540, 1450, 800)
    g.add_color_stop_rgba(0, *OR, 0.28 * lf)
    g.add_color_stop_rgba(1, *OR, 0)
    ctx.set_source(g)
    ctx.rectangle(0, 500, W, 1420)
    ctx.fill()
    for b in B_BACK:
        building_path(ctx, b)
    rgb(ctx, hx('#1b1949'))
    ctx.fill()
    for (x, y, w, h), lit, toff in WIN_B:
        if lit:
            o = win_on(t, toff, x * 0.1)
            if o > 0:
                ctx.rectangle(x, y, w, h)
    rgb(ctx, WARM, 0.45)
    ctx.fill()
    for b in B_FRONT:
        building_path(ctx, b)
    rgb(ctx, hx('#25225f'))
    ctx.fill()
    # front building edges light
    for b in B_FRONT:
        ctx.rectangle(b['x'], b['yb'] - b['h'], 4, b['h'])
    rgb(ctx, LB, 0.18)
    ctx.fill()
    # windows
    off_col = hx('#17154a')
    for (x, y, w, h), lit, toff, col, ph in WIN:
        o = win_on(t, toff, ph * 10) if lit else 0
        ctx.rectangle(x, y, w, h)
        if o > 0:
            rgb(ctx, lerpc(off_col, col, o))
        else:
            rgb(ctx, off_col)
        ctx.fill()
        # turn-off spark
        if lit and toff <= t < toff + 0.25:
            p = (t - toff) / 0.25
            circle(ctx, x + w / 2, y + h / 2, 6 + 18 * p)
            rgb(ctx, WARM, 0.5 * (1 - p))
            ctx.fill()
    # ground + street lamps
    ctx.rectangle(0, 1720, W, 200)
    rgb(ctx, hx('#100e2e'))
    ctx.fill()
    ctx.rectangle(0, 1720, W, 4)
    rgb(ctx, LB, 0.25)
    ctx.fill()
    for lx, toff in LAMPS:
        ctx.rectangle(lx - 4, 1560, 8, 160)
        ctx.rectangle(lx - 4, 1560, 40, 8)
        rgb(ctx, hx('#3a3690'))
        ctx.fill()
        on = win_on(t, toff, lx)
        if on > 0:
            g = cairo.RadialGradient(lx + 32, 1574, 2, lx + 32, 1574, 150)
            g.add_color_stop_rgba(0, *WARM, 0.55 * on)
            g.add_color_stop_rgba(1, *WARM, 0)
            ctx.set_source(g)
            circle(ctx, lx + 32, 1574, 150)
            ctx.fill()
        circle(ctx, lx + 32, 1572, 9)
        rgb(ctx, WARM if on > 0 else hx('#3a3690'))
        ctx.fill()
    # power plant (sky left)
    s = popsc(t, 12.95)
    if s > 0:
        ctx.save()
        ctx.translate(250, 840)
        ctx.scale(s, s)
        ok = t < 15.1
        # cooling tower
        ctx.move_to(-110, 0)
        ctx.curve_to(-70, -60, -70, -110, -85, -170)
        ctx.line_to(15, -170)
        ctx.curve_to(0, -110, 0, -60, 40, 0)
        ctx.close_path()
        rgb(ctx, LB)
        ctx.fill()
        ctx.rectangle(60, -150, 26, 150)
        ctx.rectangle(-120, -4, 230, 8)
        rgb(ctx, LB)
        ctx.fill()
        # steam
        steam_a = 1 - prog(t, 15.1, 16.0)
        for i in range(6):
            ph = (t * 0.7 + i / 6) % 1
            circle(ctx, -35 + math.sin(i * 2 + t) * 10 + ph * 40, -180 - ph * 120, 20 + ph * 30)
            rgb(ctx, WH, 0.35 * (1 - ph) * steam_a)
            ctx.fill()
        # bolt badge
        circle(ctx, 120, -150, 38)
        rgb(ctx, OR if ok else hx('#55507a'))
        ctx.fill()
        icon_bolt(ctx, 120, -150, 26, WH)
        if not ok:
            q = popsc(t, 15.1, 0.3)
            ctx.save()
            ctx.translate(120, -150)
            ctx.scale(q, q)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(-30, -30)
            ctx.line_to(30, 30)
            ctx.move_to(30, -30)
            ctx.line_to(-30, 30)
            rgb(ctx, hx('#ff3b3b'))
            ctx.set_line_width(12)
            ctx.stroke()
            ctx.restore()
        ctx.restore()
        lbl = text('PLANTAS ELÉCTRICAS', F_BOLD, 30)
        blit(ctx, lbl, 250, 885, s)
        burst(ctx, 250, 760, t, 12.95)
    if t >= 15.1:
        pill(ctx, 250, 950, text('SIN CONTROL', F_XBOLD, 34), OR, scale=popsc(t, 15.1),
             icon=lambda c, x, y: icon_warn(c, x, y, 16, WH), icon_w=44)
        burst(ctx, 250, 950, t, 15.1, WH)
    # energy meter (sky right)
    s = popsc(t, 11.1)
    if s > 0:
        ctx.save()
        ctx.translate(810, 760)
        ctx.scale(s, s)
        blit(ctx, text('ENERGÍA', F_XBOLD, 34, LB, spacing=4), 0, -95)
        rrect(ctx, -120, -50, 230, 100, 20)
        rgb(ctx, WH)
        ctx.set_line_width(7)
        ctx.stroke()
        rrect(ctx, 115, -20, 16, 40, 5)
        ctx.fill()
        fw = 206 * lf
        if fw > 1:
            rrect(ctx, -108, -38, fw, 76, 12)
            rgb(ctx, lerpc(hx('#ff3b3b'), OR, clamp(lf * 2)) if lf < 0.5 else lerpc(OR, GREEN, (lf - 0.5) * 2))
            ctx.fill()
        icon_bolt(ctx, -5, 0, 30, WH)
        blit(ctx, text(f'{round(lf * 100)}%', F_BLACK, 56), 0, 105)
        ctx.restore()
        burst(ctx, 810, 760, t, 11.1)


# =========================== 3. SUBWAY FLOOD ===========================
_r = random.Random(5)
ROCKS = [(_r.uniform(0, 1080), _r.uniform(720, 1900), _r.uniform(6, 22)) for _ in range(70)]
ROCKS = [r for r in ROCKS if not (1020 < r[1] < 1440)]
SKY = make_buildings(21, 0, -20, 1100, 700, 70, 175, 60, 120)
BUB = [(_r.uniform(20, 1060), _r.uniform(24.4, 26.8), _r.uniform(5, 16), _r.uniform(0, 6)) for _ in range(70)]
DRIPS = [(_r.uniform(80, 1000), _r.uniform(21.8, 24.6)) for _ in range(26)]
TUN_T, TUN_B = 1040, 1420


def water_level(t):
    return lerp(TUN_B + 2, TUN_T - 30, ease_io(prog(t, 24.3, 26.6)))


def s_subway(ctx, t):
    # surface skyline
    for b in SKY:
        building_path(ctx, b)
    rgb(ctx, hx('#211e58'))
    ctx.fill()
    # soil
    g = cairo.LinearGradient(0, 700, 0, 1920)
    g.add_color_stop_rgb(0, *hx('#2a2150'))
    g.add_color_stop_rgb(1, *hx('#130f2b'))
    ctx.set_source(g)
    ctx.rectangle(0, 700, W, 1220)
    ctx.fill()
    ctx.rectangle(0, 700, W, 6)
    rgb(ctx, LB, 0.5)
    ctx.fill()
    for x, y, r in ROCKS:
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(1.5, 1)
        circle(ctx, 0, 0, r)
        ctx.restore()
    rgb(ctx, hx('#3a2f66'), 0.6)
    ctx.fill()
    # tunnel
    ctx.rectangle(0, TUN_T, W, TUN_B - TUN_T)
    g = cairo.LinearGradient(0, TUN_T, 0, TUN_B)
    g.add_color_stop_rgb(0, *hx('#2f2b74'))
    g.add_color_stop_rgb(1, *hx('#1e1b52'))
    ctx.set_source(g)
    ctx.fill()
    for x in range(-20, 1100, 130):
        ctx.rectangle(x, TUN_T, 10, TUN_B - TUN_T)
    rgb(ctx, hx('#3d3990'), 0.7)
    ctx.fill()
    ctx.rectangle(0, TUN_T - 14, W, 14)
    ctx.rectangle(0, TUN_B, W, 16)
    rgb(ctx, hx('#4a4699'))
    ctx.fill()
    # tunnel lamps
    pumps_on = t < 23.6
    for x in range(85, 1080, 260):
        fl = 1.0 if pumps_on else (0.35 + 0.3 * (math.sin(t * 40 + x) > 0.6))
        g = cairo.RadialGradient(x, TUN_T + 6, 2, x, TUN_T + 6, 130)
        g.add_color_stop_rgba(0, *WARM, 0.45 * fl)
        g.add_color_stop_rgba(1, *WARM, 0)
        ctx.set_source(g)
        circle(ctx, x, TUN_T + 6, 130)
        ctx.fill()
        rrect(ctx, x - 24, TUN_T, 48, 12, 5)
        rgb(ctx, WARM, 0.4 + 0.6 * fl)
        ctx.fill()
    # metro sign
    s = popsc(t, 23.0)
    if s > 0:
        pill(ctx, 830, 1120, text('METRO', F_BLACK, 40), NAVY2, scale=s, outline=LB)
    # rails & train
    ctx.rectangle(0, 1398, W, 8)
    rgb(ctx, LB, 0.6)
    ctx.fill()
    rrect(ctx, 110, 1225, 800, 168, 34)
    rgb(ctx, hx('#4b56b8'))
    ctx.fill()
    ctx.rectangle(110, 1330, 800, 16)
    rgb(ctx, OR)
    ctx.fill()
    for i in range(6):
        rrect(ctx, 150 + i * 125, 1252, 90, 60, 10)
    rgb(ctx, hx('#151340'))
    ctx.fill()
    for x in (190, 330, 690, 830):
        circle(ctx, x, 1395, 18)
    rgb(ctx, hx('#0f0d2a'))
    ctx.fill()
    # pump room
    rrect(ctx, 70, 770, 220, 170, 18)
    rgb(ctx, hx('#1a1645'))
    ctx.fill_preserve()
    rgb(ctx, LB, 0.4)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.rectangle(168, 700, 16, 70)
    ctx.rectangle(168, 940, 16, 100)
    rgb(ctx, hx('#5a62b8'))
    ctx.fill()
    # pump speed
    if t < 23.6:
        ang = t * 14
    else:
        d = min(t - 23.6, 0.8)
        ang = 23.6 * 14 + 14 * (d - d * d / 1.6)
    if pumps_on:
        for k in range(4):
            yy = 1030 - ((t * 160 + k * 85) % 330)
            ctx.rectangle(171, yy, 10, 26)
        rgb(ctx, WATER)
        ctx.fill()
    circle(ctx, 176, 855, 52)
    rgb(ctx, NAVY2)
    ctx.fill_preserve()
    rgb(ctx, LB)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.save()
    ctx.translate(176, 855)
    ctx.rotate(ang)
    for k in range(4):
        ctx.rotate(math.pi / 2)
        rrect(ctx, -8, -44, 16, 40, 8)
    rgb(ctx, OR if pumps_on else hx('#6a6699'))
    ctx.fill()
    ctx.restore()
    # drips
    lvl = water_level(t)
    for x, td in DRIPS:
        p = prog(t, td, td + 0.45)
        if 0 < p < 1:
            y = TUN_T + 4 + (TUN_B - TUN_T) * p * p
            if y < lvl:
                ctx.save()
                ctx.translate(x, y)
                ctx.scale(0.7, 1)
                circle(ctx, 0, 0, 8)
                ctx.restore()
    rgb(ctx, hx('#7fb0ff'), 0.85)
    ctx.fill()
    # water
    if t > 21.8:
        puddle = lerp(TUN_B + 2, TUN_B - 16, prog(t, 21.8, 24.3))
        lv = min(puddle, lvl)
        ctx.save()
        ctx.rectangle(0, TUN_T, W, TUN_B - TUN_T + 2)
        ctx.clip()
        ctx.move_to(0, TUN_B + 5)
        for x in range(0, W + 30, 30):
            ctx.line_to(x, lv + 7 * math.sin(x / 70 + t * 4) + 4 * math.sin(x / 31 - t * 6))
        ctx.line_to(W, TUN_B + 5)
        ctx.close_path()
        g = cairo.LinearGradient(0, lv, 0, TUN_B)
        g.add_color_stop_rgba(0, *hx('#4f86ee'), 0.82)
        g.add_color_stop_rgba(1, *hx('#1e3d9a'), 0.92)
        ctx.set_source(g)
        ctx.fill()
        ctx.move_to(0, lv)
        for x in range(0, W + 30, 30):
            ctx.line_to(x, lv + 7 * math.sin(x / 70 + t * 4) + 4 * math.sin(x / 31 - t * 6))
        rgb(ctx, hx('#a9c8ff'), 0.9)
        ctx.set_line_width(5)
        ctx.stroke()
        for bx, bt, br, ph in BUB:
            if t < bt:
                continue
            y = TUN_B - (t - bt) * 260
            if y < lv + 10 or y > TUN_B:
                continue
            circle(ctx, bx + 10 * math.sin(t * 5 + ph), y, br)
        rgb(ctx, WH, 0.7)
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.restore()
    # labels
    a_ny = 1.0
    pill(ctx, 650, 820, text('NUEVA YORK', F_BLACK, 40), OR, scale=popsc(t, 20.95),
         icon=lambda c, x, y: icon_pin(c, x, y, 22), icon_w=44)
    burst(ctx, 650, 820, t, 20.95, WH)
    if t > 23.6:
        a = 1 - prog(t, 25.7, 25.95)
        pill(ctx, 650, 940, text('BOMBAS APAGADAS', F_XBOLD, 34), hx('#e03b3b'), scale=popsc(t, 23.6), alpha=a,
             icon=lambda c, x, y: icon_bolt(c, x, y, 18, WH), icon_w=36)
        burst(ctx, 650, 940, t, 23.6)
    if t > 26.0:
        pill(ctx, 650, 940, text('TÚNELES INUNDADOS', F_XBOLD, 34), WATER, scale=popsc(t, 26.0))
        burst(ctx, 650, 940, t, 26.0, WH)


# =========================== 4. NATURE RETURNS ===========================
NB = [dict(x=25, w=230, h=600, yb=1360, roof=0), dict(x=275, w=250, h=680, yb=1360, roof=0),
      dict(x=555, w=230, h=640, yb=1360, roof=0), dict(x=810, w=245, h=560, yb=1360, roof=0)]
_r = random.Random(9)


def _vine(b, seed):
    r = random.Random(seed)
    pts = []
    x = b['x'] + r.uniform(20, b['w'] - 20)
    y = b['yb']
    while y > b['yb'] - b['h'] + 30:
        pts.append((x, y))
        y -= r.uniform(40, 70)
        x = clamp(x + r.uniform(-60, 60), b['x'] + 12, b['x'] + b['w'] - 12)
    return pts


VINES = []
for i, b in enumerate(NB):
    for k in range(2):
        VINES.append((_vine(b, i * 10 + k), 32.4 + i * 0.25 + k * 0.4))
CRACKS = []
for i, cx in enumerate([170, 420, 690, 930]):
    pts = [(cx, 1640)]
    y = 1640
    x = cx
    while y > 1405:
        y -= _r.uniform(25, 45)
        x += _r.uniform(-30, 30)
        pts.append((x, max(y, 1402)))
    CRACKS.append((pts, 30.5 + i * 0.22))
TUFTS = [(x, 28.2 + _r.uniform(0, 1.8)) for x in range(40, 1060, 75)]


def partial_poly(ctx, pts, p):
    if p <= 0:
        return None
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(segs) * p
    ctx.move_to(*pts[0])
    last = pts[0]
    for i, s in enumerate(segs):
        if total >= s:
            ctx.line_to(*pts[i + 1])
            last = pts[i + 1]
            total -= s
        else:
            f = total / s
            last = (lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f))
            ctx.line_to(*last)
            break
    return last


def leaf(ctx, x, y, s, ang, col=GREEN):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.move_to(0, 0)
    ctx.curve_to(s * 0.5, -s * 0.5, s, -s * 0.2, s * 1.2, 0)
    ctx.curve_to(s, s * 0.2, s * 0.5, s * 0.5, 0, 0)
    rgb(ctx, col)
    ctx.fill()
    ctx.restore()


def tuft(ctx, x, y, s):
    for k, a in enumerate((-0.5, -0.15, 0.2, 0.55)):
        ctx.move_to(x - 8 + k * 5, y)
        quad_to(ctx, x + a * 30 * s, y - 30 * s, x + a * 55 * s, y - 52 * s)
    rgb(ctx, GREEN)
    ctx.set_line_width(5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def bird(ctx, x, y, s, t):
    f = math.sin(t * 12) * 0.6
    ctx.move_to(x - s, y - s * f)
    quad_to(ctx, x - s * 0.4, y - s * 0.4, x, y)
    quad_to(ctx, x + s * 0.4, y - s * 0.4, x + s, y - s * f)
    rgb(ctx, WH, 0.9)
    ctx.set_line_width(5)
    ctx.stroke()


def deer(ctx, x, yb, w, t, flip=True):
    animal(ctx, HORSE, x, yb, w, flip)
    rgb(ctx, LB)
    ctx.fill()
    sc = w / 300
    hx_ = x - (218 - 150) * sc if flip else x + (218 - 150) * sc
    hy = yb - 190 * sc
    d = -1 if flip else 1
    ctx.set_line_width(5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sgn in (0, 1):
        bx = hx_ + d * sgn * 8
        ctx.move_to(bx, hy)
        ctx.line_to(bx - d * 18, hy - 50)
        ctx.move_to(bx - d * 9, hy - 25)
        ctx.line_to(bx + d * 10, hy - 45)
        ctx.move_to(bx - d * 15, hy - 40)
        ctx.line_to(bx - d * 38, hy - 52)
    rgb(ctx, LB)
    ctx.stroke()


def s_nature(ctx, t):
    # moon
    circle(ctx, 880, 640, 52)
    rgb(ctx, hx('#e8ecff'), 0.9)
    ctx.fill()
    circle(ctx, 905, 625, 48)
    rgb(ctx, BG2)
    ctx.fill()
    for b in NB:
        building_path(ctx, b)
    rgb(ctx, hx('#25225f'))
    ctx.fill()
    for b in NB:
        for (x, y, w, h) in windows_of(b, 26, 34, 22, 28, 24):
            ctx.rectangle(x, y, w, h)
    rgb(ctx, hx('#17154a'))
    ctx.fill()
    # sidewalk, road, soil
    ctx.rectangle(0, 1360, W, 40)
    rgb(ctx, hx('#34307a'))
    ctx.fill()
    ctx.rectangle(0, 1400, W, 240)
    rgb(ctx, hx('#1d1b3e'))
    ctx.fill()
    for x in range(-40, 1100, 160):
        rrect(ctx, x, 1514, 90, 12, 6)
    rgb(ctx, WH, 0.45)
    ctx.fill()
    ctx.rectangle(0, 1640, W, 280)
    rgb(ctx, hx('#160f28'))
    ctx.fill()
    # tufts
    for x, td in TUFTS:
        s = ease_out(prog(t, td, td + 0.6))
        if s > 0:
            tuft(ctx, x, 1362, s)
    # cracks + roots
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for pts, td in CRACKS:
        p = ease_out(prog(t, td, td + 0.7))
        # root from soil
        rp = ease_out(prog(t, td + 0.1, td + 1.2))
        if rp > 0:
            rpts = [(pts[0][0] + math.sin(k) * 25, 1920 - k * 70) for k in range(5)] + pts[1:]
            end = partial_poly(ctx, rpts, rp)
            rgb(ctx, hx('#7a5a3a'))
            ctx.set_line_width(16)
            ctx.stroke()
            partial_poly(ctx, [(x + 30, y + 10) for x, y in rpts[:6]], rp)
            ctx.set_line_width(7)
            ctx.stroke()
        if p > 0:
            partial_poly(ctx, pts, p)
            rgb(ctx, hx('#06050f'))
            ctx.set_line_width(9)
            ctx.stroke()
            # lifted asphalt chunk
            burst(ctx, pts[-1][0], 1400, t, td + 0.5, hx('#8a86b8'), n=6, r0=10, r1=50, dur=0.4)
        sp = ease_out(prog(t, td + 1.0, td + 1.7))
        if sp > 0:
            x, y = pts[-1][0], 1398
            ctx.move_to(x, y + 10)
            ctx.line_to(x, y - 70 * sp)
            rgb(ctx, GREEN2)
            ctx.set_line_width(8)
            ctx.stroke()
            for k in range(3):
                leaf(ctx, x, y - 20 * sp - k * 20 * sp, 34 * sp, -0.6 if k % 2 else -2.5)
    # vines
    for pts, td in VINES:
        p = ease_io(prog(t, td, td + 1.6))
        if p <= 0:
            continue
        partial_poly(ctx, pts, p)
        rgb(ctx, GREEN2)
        ctx.set_line_width(7)
        ctx.stroke()
        n = len(pts)
        for i in range(1, n):
            if i / (n - 1) <= p:
                x, y = pts[i]
                leaf(ctx, x, y, 28, -0.4 + (i % 2) * -2.4)
                leaf(ctx, x + 6, y + 20, 22, 0.3 + (i % 2) * 2.6, GREEN2)
    # animals
    if t > 33.6:
        for i in range(5):
            bx = -100 + (t - 33.6) * 300 + i * 70
            by = 600 + (i % 2) * 40 + i * 12
            bird(ctx, bx, by, 22 + i % 3 * 4, t + i)
        dx = 1250 - (t - 33.6) * 220
        bob = abs(math.sin(t * 6)) * 6
        deer(ctx, dx, 1500 - bob, 210, t)
    s = popsc(t, 28.2)
    pill(ctx, 540, 590, text('LA NATURALEZA VUELVE', F_BLACK, 40), GREEN2, scale=s,
         icon=lambda c, x, y: leaf(c, x - 18, y + 6, 34, -0.8, WH), icon_w=44)
    burst(ctx, 540, 590, t, 28.2, GREEN)


# =========================== 5. CHERNOBYL ===========================
DOT = (600, 800)
_r = random.Random(4)
RIVER = [(700, 380), (660, 560), (690, 700), (650, 800), (700, 920), (720, 1060), (680, 1250)]
BORDER = [(-100, 690), (120, 660), (260, 700), (420, 680), (560, 720), (640, 700), (800, 660), (1000, 690), (1200, 650)]


def s_chernobyl(ctx, t):
    cx0, cy0, cw, ch = 70, 520, 940, 610
    ctx.save()
    rrect(ctx, cx0, cy0, cw, ch, 36)
    rgb(ctx, hx('#17144a'))
    ctx.fill_preserve()
    ctx.clip()
    z = 1 + 0.55 * ease_io(prog(t, 34.9, 37.3))
    ctx.translate(*DOT)
    ctx.scale(z, z)
    ctx.translate(-DOT[0], -DOT[1])
    for x in range(-200, 1300, 60):
        ctx.move_to(x, 300)
        ctx.line_to(x, 1400)
    for y in range(300, 1400, 60):
        ctx.move_to(-200, y)
        ctx.line_to(1300, y)
    rgb(ctx, LB, 0.07)
    ctx.set_line_width(2)
    ctx.stroke()
    # land regions
    smooth_path(ctx, BORDER + [(1200, 1400), (-100, 1400)], True, 0.4)
    rgb(ctx, hx('#221f66'))
    ctx.fill()
    smooth_path(ctx, BORDER + [(1200, 300), (-100, 300)], True, 0.4)
    rgb(ctx, hx('#1c1957'))
    ctx.fill()
    smooth_path(ctx, BORDER, False, 0.4)
    ctx.set_dash([14, 10])
    rgb(ctx, LB, 0.5)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.set_dash([])
    smooth_path(ctx, RIVER, False, 0.5)
    rgb(ctx, hx('#4f86ee'), 0.8)
    ctx.set_line_width(10)
    ctx.stroke()
    ctx.save()
    ctx.translate(700, 950)
    ctx.scale(1, 2.2)
    circle(ctx, 0, 0, 28)
    ctx.restore()
    rgb(ctx, hx('#4f86ee'), 0.8)
    ctx.fill()
    blit(ctx, text('BIELORRUSIA', F_BOLD, 26, LB, spacing=5), 420, 655, alpha=0.6)
    blit(ctx, text('UCRANIA', F_BOLD, 30, LB, spacing=6), 470, 905, alpha=0.6)
    circle(ctx, 760, 1080, 9)
    rgb(ctx, WH, 0.8)
    ctx.fill()
    blit(ctx, text('Kiev', F_SEMI, 26, WH), 820, 1080, alpha=0.7)
    # pulse
    ring_pulse(ctx, *DOT, t, 1.4, 150, OR, 5)
    s = popsc(t, 37.0)
    circle(ctx, *DOT, 12 + 2 * math.sin(t * 6))
    rgb(ctx, OR)
    ctx.fill()
    if s > 0:
        ctx.save()
        ctx.translate(*DOT)
        ctx.scale(s / z, s / z)
        icon_radiation(ctx, 0, -95, 44, t * 0.8)
        ctx.restore()
    ctx.restore()
    rrect(ctx, cx0, cy0, cw, ch, 36)
    rgb(ctx, LB, 0.5)
    ctx.set_line_width(4)
    ctx.stroke()
    # label
    if t >= 37.0:
        n = round(40 * ease_out(prog(t, 37.9, 38.7)))
        sf = rich_text([('CHERNÓBIL', OR), (' · ', WH), (f'{n} AÑOS SIN PERSONAS', WH)], F_XBOLD, 40)
        sc = popsc(t, 37.0) * fit(sf, 860)
        pill(ctx, 540, 1135, sf, DARK, scale=sc, outline=OR)
        burst(ctx, 540, 1135, t, 37.0, OR, r0=80, r1=200)
        burst(ctx, 540, 1135, t, 38.7, WH, r0=80, r1=200)
    # animals
    yb = 1540
    ctx.move_to(40, yb + 2)
    ctx.line_to(1040, yb + 2)
    rgb(ctx, GREEN2, 0.8 * prog(t, 40.5, 41.2))
    ctx.set_line_width(4)
    ctx.stroke()
    for (shape, x, w, td, name) in ((WOLF, 195, 290, 41.25, 'LOBOS'), (HORSE, 540, 300, 41.8, 'CABALLOS SALVAJES'),
                                    (BEAR, 880, 285, 42.95, 'OSOS')):
        s = popsc(t, td, 0.45)
        if s <= 0:
            continue
        ctx.save()
        ctx.translate(x, yb)
        ctx.scale(s, s)
        animal(ctx, shape, 0, 0, w)
        rgb(ctx, LB)
        ctx.fill()
        for k in range(5):
            tuft(ctx, -w / 2 + k * w / 4, 2, 0.6)
        ctx.restore()
        lbl = text(name, F_BLACK, 34, OR if name != 'CABALLOS SALVAJES' else OR)
        blit(ctx, lbl, x, yb + 50, s * fit(lbl, 330))
        burst(ctx, x, yb - 100, t, td, WH)


# =========================== 6. BRIDGE ===========================
RUST = hx('#c4572b')
_r = random.Random(13)
RSPOTS = [(_r.choice([_r.uniform(305, 335), _r.uniform(745, 775), _r.uniform(60, 1020)]), 0, _r.uniform(4, 11)) for _ in range(60)]
RSPOTS = [(x, _r.uniform(780, 1320) if (300 < x < 340 or 740 < x < 780) else _r.uniform(1172, 1200), r) for x, _, r in RSPOTS]
TOWERS = (320, 760)
DECK_Y = 1180
TOP_Y = 770


def cable_y(x, sag_extra=0):
    l, r = TOWERS
    if x < l:
        return lerp(DECK_Y, TOP_Y, ((x - 60) / (l - 60)) ** 1.6)
    if x > r:
        return lerp(DECK_Y, TOP_Y, ((1020 - x) / (1020 - r)) ** 1.6)
    u = (x - l) / (r - l)
    return TOP_Y + (DECK_Y - 40 - TOP_Y + sag_extra) * (1 - (2 * u - 1) ** 2)


def s_bridge(ctx, t):
    rust = smooth(prog(t, 45.6, 48.8))
    col = lerpc(LB, RUST, rust)
    # hills
    smooth_path(ctx, [(-50, 1260), (150, 1060), (330, 1150), (560, 1010), (800, 1130), (1000, 1040), (1150, 1200), (1150, 1300), (-50, 1300)], True, 0.4)
    rgb(ctx, hx('#1b1850'))
    ctx.fill()
    # water
    g = cairo.LinearGradient(0, 1290, 0, 1920)
    g.add_color_stop_rgb(0, *hx('#24459e'))
    g.add_color_stop_rgb(1, *hx('#121e55'))
    ctx.set_source(g)
    ctx.rectangle(0, 1290, W, 630)
    ctx.fill()
    for k in range(8):
        y = 1330 + k * 70
        ctx.move_to(0, y)
        for x in range(0, W + 40, 40):
            ctx.line_to(x, y + 6 * math.sin(x / 50 + t * 2 + k))
    rgb(ctx, WH, 0.12)
    ctx.set_line_width(3)
    ctx.stroke()
    # banks
    poly(ctx, [(-10, 1190), (130, 1190), (190, 1300), (230, 1920), (-10, 1920)])
    poly(ctx, [(1090, 1190), (950, 1190), (890, 1300), (850, 1920), (1090, 1920)])
    rgb(ctx, hx('#211d58'))
    ctx.fill()
    shake = 0
    if t > 48.9:
        shake = 5 * math.sin(t * 60) * (1 - prog(t, 50.0, 50.3))
    ctx.save()
    ctx.translate(shake, 0)
    fall = ease_in(prog(t, 49.2, 49.95))
    drop = 520 * ease_in(prog(t, 49.55, 50.3))
    sag = 380 * ease_in(prog(t, 49.15, 49.8))
    # towers
    for x in TOWERS:
        ctx.rectangle(x - 17, TOP_Y - 10, 34, 1330 - TOP_Y)
        ctx.rectangle(x - 26, TOP_Y - 24, 52, 22)
    ctx.rectangle(TOWERS[0] - 17, 860, 34, 22)
    rgb(ctx, col)
    ctx.fill()
    # cables
    ctx.move_to(60, DECK_Y)
    for x in range(60, 1021, 10):
        ctx.line_to(x, cable_y(x, sag))
    rgb(ctx, col)
    ctx.set_line_width(7)
    ctx.stroke()
    # hangers
    for x in range(80, 1010, 34):
        if abs(x - TOWERS[0]) < 20 or abs(x - TOWERS[1]) < 20:
            continue
        mid = TOWERS[0] < x < TOWERS[1]
        snap = 48.9 + abs(x - 540) / 220 * 0.35
        if mid and t > snap:
            continue
        ctx.move_to(x, cable_y(x, sag))
        ctx.line_to(x, DECK_Y)
    rgb(ctx, col, 0.85)
    ctx.set_line_width(3)
    ctx.stroke()
    # deck: sides fixed, middle halves fall
    ctx.rectangle(40, DECK_Y, TOWERS[0] - 40, 26)
    ctx.rectangle(TOWERS[1], DECK_Y, 1040 - TOWERS[1], 26)
    rgb(ctx, col)
    ctx.fill()
    for piv, x0, x1, d in ((TOWERS[0], TOWERS[0], 540, 1), (TOWERS[1], 540, TOWERS[1], -1)):
        ctx.save()
        ctx.translate(piv, DECK_Y + drop * 0.6)
        ctx.rotate(d * fall * 1.05)
        ctx.translate(-piv, -DECK_Y)
        ctx.rectangle(x0 + (3 if d < 0 else 0), DECK_Y, x1 - x0 - 3, 26)
        rgb(ctx, col)
        ctx.fill()
        # truss
        for x in range(int(x0) + 10, int(x1) - 10, 40):
            ctx.move_to(x, DECK_Y + 26)
            ctx.line_to(x + 20, DECK_Y + 50)
            ctx.line_to(x + 40, DECK_Y + 26)
        rgb(ctx, col, 0.8)
        ctx.set_line_width(4)
        ctx.stroke()
        ctx.restore()
    for x in range(50, TOWERS[0] - 20, 40):
        ctx.move_to(x, DECK_Y + 26)
        ctx.line_to(x + 20, DECK_Y + 50)
        ctx.line_to(x + 40, DECK_Y + 26)
    for x in range(TOWERS[1] + 10, 1020, 40):
        ctx.move_to(x, DECK_Y + 26)
        ctx.line_to(x + 20, DECK_Y + 50)
        ctx.line_to(x + 40, DECK_Y + 26)
    rgb(ctx, col, 0.8)
    ctx.set_line_width(4)
    ctx.stroke()
    # rust spots
    if rust > 0:
        for x, y, r in RSPOTS:
            if TOWERS[0] + 20 < x < TOWERS[1] - 20 and y > 1100 and fall > 0:
                continue
            circle(ctx, x, y, r * rust)
        rgb(ctx, hx('#7a2e14'), 0.9)
        ctx.fill()
    ctx.restore()
    # splash
    for sx in (420, 660):
        p = prog(t, 49.85, 50.35)
        if 0 < p < 1:
            for k in range(14):
                a = -math.pi / 2 + (k - 6.5) * 0.18
                d = 40 + 260 * ease_out(p)
                circle(ctx, sx + math.cos(a) * d, 1300 + math.sin(a) * d + 400 * p * p, 9 * (1 - p) + 3)
            rgb(ctx, hx('#a9c8ff'), 1 - p)
            ctx.fill()
    # labels
    if t < 46.8:
        pill(ctx, 540, 590, text('SEGÚN LOS CIENTÍFICOS', F_XBOLD, 36), NAVY2, scale=popsc(t, 43.85),
             alpha=1 - prog(t, 46.4, 46.8), outline=LB, icon=lambda c, x, y: icon_flask(c, x, y, 20), icon_w=44)
        burst(ctx, 540, 590, t, 43.85, LB)
    else:
        pill(ctx, 540, 590, text('PUENTES DE ACERO', F_BLACK, 40), lerpc(NAVY2, RUST, rust), scale=popsc(t, 47.1), outline=LB)
        burst(ctx, 540, 590, t, 47.1)
    if t > 48.3:
        pill(ctx, 540, 690, text('SIN MANTENIMIENTO', F_XBOLD, 34), OR, scale=popsc(t, 48.3),
             icon=lambda c, x, y: icon_warn(c, x, y, 15, WH), icon_w=42)
        burst(ctx, 540, 690, t, 48.3, WH)


# =========================== 7. CRUMBLE ===========================
CB = [(70, 200, 790), (300, 230, 960), (560, 210, 880), (800, 210, 740)]
BLOCKS = []
_r = random.Random(17)
for bi, (bx, bw, bh) in enumerate(CB):
    rows = bh // 60
    for r in range(rows):
        cuts = sorted(_r.sample(range(30, bw - 30), 1))
        xs = [0] + cuts + [bw]
        for k in range(len(xs) - 1):
            BLOCKS.append(dict(bi=bi, x=bx + xs[k], w=xs[k + 1] - xs[k], y=1650 - (r + 1) * 60, h=60, row=r,
                               rot=_r.uniform(-0.9, 0.9), vx=_r.uniform(-60, 60), dl=_r.uniform(0, 0.12)))


def s_crumble(ctx, t):
    shake = 0
    if t > 51.0:
        shake = 4 * prog(t, 51.0, 52.3) * math.sin(t * 55)
    for b in BLOCKS:
        bi = b['bi']
        ts = 52.3 + bi * 0.14 + (CB[bi][2] // 60 - b['row']) * 0.012 + b['dl']
        ts -= (CB[bi][2] // 60 - b['row']) * 0.02
        dt = max(0.0, t - ts)
        dy = 0.5 * 2600 * dt * dt
        x, y = b['x'] + shake, b['y'] + dy
        if y > 1700:
            continue
        ctx.save()
        ctx.translate(x + b['w'] / 2 + b['vx'] * dt, y + b['h'] / 2)
        ctx.rotate(b['rot'] * dt)
        ctx.rectangle(-b['w'] / 2, -b['h'] / 2, b['w'] - 2, b['h'] - 2)
        rgb(ctx, hx('#2c2975'))
        ctx.fill()
        # window
        ctx.rectangle(-b['w'] / 2 + 16, -12, min(28, b['w'] - 32), 26)
        rgb(ctx, hx('#16144a'))
        ctx.fill()
        if (b['row'] + bi) % 3 == 0:
            leaf(ctx, -b['w'] / 2 + 6, 20, 22, -0.4)
        ctx.restore()
    # cracks before collapse
    cp = prog(t, 50.8, 52.2)
    if cp > 0:
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for bi, (bx, bw, bh) in enumerate(CB):
            if t > 52.3 + bi * 0.14:
                continue
            r = random.Random(bi)
            pts = [(bx + bw * 0.5, 1650 - bh)]
            for k in range(8):
                pts.append((bx + bw * r.uniform(0.2, 0.8) + shake, 1650 - bh + bh * (k + 1) / 9))
            partial_poly(ctx, pts, cp)
            rgb(ctx, hx('#05040e'))
            ctx.set_line_width(6)
            ctx.stroke()
    # ground
    ctx.rectangle(0, 1650, W, 270)
    rgb(ctx, hx('#120f2c'))
    ctx.fill()
    # dust
    for bi, (bx, bw, bh) in enumerate(CB):
        p = prog(t, 52.35 + bi * 0.14, 53.6 + bi * 0.14)
        if p <= 0:
            continue
        r = random.Random(bi * 7)
        for k in range(9):
            dx = bx + bw / 2 + r.uniform(-1, 1) * bw * (0.5 + p)
            dy = 1650 - r.uniform(0, 200) * ease_out(p)
            circle(ctx, dx, dy, (50 + 90 * ease_out(p)) * r.uniform(0.6, 1.2))
            rgb(ctx, hx('#6e6aa8'), 0.35 * (1 - p * 0.5))
            ctx.fill()
    pill(ctx, 540, 590, text('SIGLOS DESPUÉS...', F_BLACK, 42), OR, scale=popsc(t, 50.45))
    burst(ctx, 540, 590, t, 50.45, WH)


# =========================== 8. WHAT REMAINS ===========================
def pyramid(ctx, cx, yb, hw, h):
    poly(ctx, [(cx - hw, yb), (cx, yb - h), (cx + hw * 0.18, yb)])
    rgb(ctx, hx('#ffa14d'))
    ctx.fill()
    poly(ctx, [(cx + hw * 0.18, yb), (cx, yb - h), (cx + hw, yb)])
    rgb(ctx, hx('#b8551f'))
    ctx.fill()
    ctx.save()
    poly(ctx, [(cx - hw, yb), (cx, yb - h), (cx + hw, yb)])
    ctx.clip()
    for k in range(1, 9):
        y = yb - h * k / 9
        ctx.move_to(cx - hw, y)
        ctx.line_to(cx + hw, y)
    rgb(ctx, hx('#5a2a10'), 0.22)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.restore()


def radio_waves(ctx, cx, cy, r0, t, t0):
    if t < t0:
        return
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(5):
        p = (t - t0) / 1.6 - k / 5
        if p < 0:
            continue
        p = p % 1.0
        rr = r0 + 30 + p * 760
        ctx.new_sub_path()
        ctx.arc(cx, cy, rr, -math.pi * 0.5, -math.pi * 0.08)
        rgb(ctx, OR if k % 2 else LB, (1 - p) * 0.95)
        ctx.set_line_width(10 * (1 - p) + 3)
        ctx.stroke()


def s_remains(ctx, t):
    camx = 1080 * ease_io(prog(t, 57.75, 58.35)) + 1080 * ease_io(prog(t, 60.4, 61.0))
    # big question mark intro
    qa = fade(t, 53.4, 53.8, 55.0, 55.5)
    if qa > 0:
        g = cairo.RadialGradient(540, 1000, 10, 540, 1000, 420)
        g.add_color_stop_rgba(0, *OR, 0.35 * qa)
        g.add_color_stop_rgba(1, *OR, 0)
        ctx.set_source(g)
        circle(ctx, 540, 1000, 420)
        ctx.fill()
        blit(ctx, text('?', F_BLACK, 520, OR), 540, 1000 + 10 * math.sin(t * 2.5), popsc(t, 53.45, 0.5), qa,
             rot=0.08 * math.sin(t * 1.7))
    ctx.save()
    ctx.translate(-camx, 0)
    # ---- panel 1: pyramids
    if camx < 1080:
        circle(ctx, 860, 660, 60)
        rgb(ctx, hx('#f3f1ff'), 0.9)
        ctx.fill()
        for (x, y, r) in ((840, 645, 12), (880, 685, 8), (875, 640, 6)):
            circle(ctx, x, y, r)
        rgb(ctx, hx('#c9c6ee'))
        ctx.fill()
        rise = 1 - back(prog(t, 55.25, 56.1), 1.2)
        ctx.save()
        ctx.rectangle(-100, 0, 1300, 1395)
        ctx.clip()
        ctx.translate(0, rise * 520)
        pyramid(ctx, 230, 1395, 150, 215)
        pyramid(ctx, 840, 1395, 190, 275)
        pyramid(ctx, 530, 1395, 300, 430)
        ctx.restore()
        smooth_path(ctx, [(-100, 1400), (200, 1380), (500, 1395), (800, 1375), (1150, 1395), (1150, 1920), (-100, 1920)], True, 0.4)
        rgb(ctx, hx('#5a3346'))
        ctx.fill()
        smooth_path(ctx, [(-100, 1520), (300, 1480), (700, 1530), (1150, 1490), (1150, 1920), (-100, 1920)], True, 0.4)
        rgb(ctx, hx('#45283c'))
        ctx.fill()
        if t > 55.5:
            pill(ctx, 540, 1560, text('PUEDEN DURAR MILES DE AÑOS', F_XBOLD, 38), OR, scale=popsc(t, 56.5) * 0.98)
            burst(ctx, 540, 1560, t, 56.5, WH, r0=90, r1=220)
            pill(ctx, 540, 600, text('LAS PIRÁMIDES', F_BLACK, 42), NAVY2, scale=popsc(t, 55.45), outline=LB)
            burst(ctx, 540, 600, t, 55.45, LB)
    # ---- panel 2: plastic bottle
    if 0 < camx < 2160 or 57.6 < t < 61:
        ox = 1080
        ctx.rectangle(ox - 100, 1330, 1300, 600)
        rgb(ctx, hx('#2a2048'))
        ctx.fill()
        for k in range(10):
            r = random.Random(k)
            circle(ctx, ox + r.uniform(0, 1080), 1350 + r.uniform(0, 400), r.uniform(5, 14))
        rgb(ctx, hx('#3e3168'))
        ctx.fill()
        drop = 1 - back(prog(t, 57.95, 58.6), 1.4)
        ctx.save()
        ctx.translate(0, -drop * 700)
        ctx.translate(ox + 540, 1170)
        ctx.rotate(-0.06)
        ctx.translate(-(ox + 540), -1170)
        L, D = 860, 300
        bx, by = ox + 110, 1170
        ctx.save()
        ctx.translate(4, 18)
        bottle_path(ctx, bx, by, L, D)
        ctx.restore()
        rgb(ctx, (0, 0, 0), 0.3)
        ctx.fill()
        bottle_path(ctx, bx, by, L, D)
        g = cairo.LinearGradient(0, by - D / 2, 0, by + D / 2)
        g.add_color_stop_rgba(0, *hx('#bcd0ff'), 0.45)
        g.add_color_stop_rgba(1, *hx('#5d78d6'), 0.35)
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.save()
        ctx.clip()
        lx0 = bx + L * 0.37
        lw = L * 0.45
        ctx.rectangle(lx0, by - D, lw, D * 2)
        rgb(ctx, OR)
        ctx.fill()
        ctx.rectangle(lx0, by - D, 6, D * 2)
        ctx.rectangle(lx0 + lw - 6, by - D, 6, D * 2)
        rgb(ctx, hx('#c95a0c'))
        ctx.fill()
        ctx.restore()
        bottle_path(ctx, bx, by, L, D)
        rgb(ctx, LB)
        ctx.set_line_width(6)
        ctx.stroke()
        rrect(ctx, bx, by - D * 0.23, L * 0.07, D * 0.46, 6)
        rgb(ctx, LB)
        ctx.fill()
        ctx.move_to(bx + L * 0.22, by - D * 0.36)
        ctx.line_to(bx + L * 0.9, by - D * 0.36)
        rgb(ctx, WH, 0.55)
        ctx.set_line_width(10)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        s = popsc(t, 58.85)
        t1 = text('TARDA SIGLOS', F_BLACK, 44)
        t2 = text('EN DESAPARECER', F_BLACK, 44)
        cxl = lx0 + lw / 2
        blit(ctx, t1, cxl, by - 30, s * fit(t1, lw - 40))
        blit(ctx, t2, cxl, by + 34, s * fit(t2, lw - 40))
        ctx.restore()
        burst(ctx, ox + 540, 1170, t, 58.85, WH, r0=200, r1=330)
        pill(ctx, ox + 540, 600, text('EL PLÁSTICO', F_BLACK, 42), NAVY2, scale=popsc(t, 58.15), outline=LB)
        burst(ctx, ox + 540, 600, t, 58.15, LB)
        # hourglass-ish century counter
        if t > 59.2:
            n = int(round(450 * ease_out(prog(t, 59.25, 60.3)) / 10) * 10)
            pill(ctx, ox + 540, 1520, text(f'HASTA {n} AÑOS', F_XBOLD, 40), OR, scale=popsc(t, 59.25))
    # ---- panel 3: radio waves
    if camx > 1080:
        ox = 2160
        gx, gy = ox + 300, 1420
        radio_waves(ctx, gx, gy, 260, t, 60.75)
        globe(ctx, gx, gy, 260, t * 0.3)
        # antenna
        ax, ay = gx + 120, gy - 230
        ctx.move_to(ax, ay)
        ctx.line_to(ax + 40, ay - 120)
        ctx.move_to(ax + 40, ay - 120)
        ctx.line_to(ax + 80, ay)
        ctx.move_to(ax + 12, ay - 40)
        ctx.line_to(ax + 68, ay - 40)
        rgb(ctx, WH)
        ctx.set_line_width(7)
        ctx.stroke()
        circle(ctx, ax + 40, ay - 126, 12)
        rgb(ctx, OR)
        ctx.fill()
        pill(ctx, ox + 540, 600, text('SEÑALES DE RADIO', F_BLACK, 42), NAVY2, scale=popsc(t, 61.0), outline=LB)
        burst(ctx, ox + 540, 600, t, 61.0, LB)
        pill(ctx, ox + 640, 1820 - 1110, text('VIAJANDO POR EL ESPACIO', F_XBOLD, 32), OR, scale=popsc(t, 62.65))
        burst(ctx, ox + 640, 710, t, 62.65, WH)
    ctx.restore()


# =========================== 9. POLL ===========================
def mini_icon(ctx, kind, x, y):
    if kind == 0:
        poly(ctx, [(x - 34, y + 24), (x, y - 28), (x + 6, y + 24)])
        rgb(ctx, hx('#ffa14d'))
        ctx.fill()
        poly(ctx, [(x + 6, y + 24), (x, y - 28), (x + 34, y + 24)])
        rgb(ctx, hx('#b8551f'))
        ctx.fill()
    elif kind == 1:
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(-math.pi / 2)
        bottle_path(ctx, -40, 0, 80, 34)
        rgb(ctx, LB)
        ctx.fill()
        ctx.rectangle(-8, -17, 30, 34)
        rgb(ctx, OR)
        ctx.fill()
        ctx.restore()
    else:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(x - 16, y + 26)
        ctx.line_to(x, y - 6)
        ctx.line_to(x + 16, y + 26)
        rgb(ctx, WH)
        ctx.set_line_width(5)
        ctx.stroke()
        for k in (1, 2):
            ctx.new_sub_path()
            ctx.arc(x, y - 10, 12 * k, -math.pi * 0.85, -math.pi * 0.15)
        rgb(ctx, LB)
        ctx.set_line_width(4)
        ctx.stroke()


def s_poll(ctx, t):
    a = ease_out(prog(t, 63.85, 64.3))
    ctx.save()
    ctx.translate(540, 1080)
    ctx.scale(0.9 + 0.1 * back(prog(t, 63.85, 64.35)), 0.9 + 0.1 * back(prog(t, 63.85, 64.35)))
    ctx.translate(-540, -1080)
    rrect(ctx, 60, 540, 960, 1080, 44)
    rgb(ctx, hx('#1b1850'), 0.96 * a)
    ctx.fill_preserve()
    rgb(ctx, LB, 0.45 * a)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.restore()
    pill(ctx, 540, 610, text('ENCUESTA', F_BLACK, 32, spacing=4), OR, scale=popsc(t, 64.0))
    tt = text('¿QUÉ DURARÍA MÁS?', F_BLACK, 70)
    blit(ctx, tt, 540, 730, popsc(t, 64.15) * fit(tt, 880))
    opts = [('A', 'LAS PIRÁMIDES'), ('B', 'EL PLÁSTICO'), ('C', 'LAS SEÑALES DE RADIO')]
    sel = int((t - 65.1) / 0.45) % 3 if t > 65.1 else -1
    for i, (L, name) in enumerate(opts):
        t0 = 64.35 + i * 0.16
        if t < t0:
            continue
        sl = 1 - back(prog(t, t0, t0 + 0.45), 1.3)
        y = 880 + i * 180
        x0 = 110 + sl * 900
        on = sel == i
        rrect(ctx, x0, y - 72, 860, 144, 36)
        rgb(ctx, hx('#2f2b80') if not on else hx('#3a3399'))
        ctx.fill_preserve()
        rgb(ctx, OR if on else LB, 0.95 if on else 0.35)
        ctx.set_line_width(6 if on else 3)
        ctx.stroke()
        circle(ctx, x0 + 80, y, 46)
        rgb(ctx, OR)
        ctx.fill()
        blit(ctx, text(L, F_BLACK, 52), x0 + 80, y + 2)
        mini_icon(ctx, i, x0 + 180, y)
        nm = text(name, F_XBOLD, 44)
        blit(ctx, nm, x0 + 240, y + 2, fit(nm, 590), ax=0)
        # radio check
        circle(ctx, x0 + 800, y, 22)
        rgb(ctx, WH, 0.8)
        ctx.set_line_width(4)
        ctx.stroke()
        if on:
            circle(ctx, x0 + 800, y, 13)
            rgb(ctx, OR)
            ctx.fill()
        burst(ctx, x0 + 80, y, t, t0 + 0.3, WH, n=8, r0=50, r1=90, dur=0.3)
    s = popsc(t, 65.6)
    if s > 0:
        bob = math.sin(t * 7) * 6
        tx = rich_text([('COMENTA ', OR), ('TU RESPUESTA', WH)], F_BLACK, 54)
        sc = s * fit(tx, 760)
        tw = tx.get_width() * sc
        blit(ctx, tx, 540 - 40, 1480, sc)
        blit(ctx, emoji('👇', 72), 540 - 40 + tw / 2 + 40, 1478 + bob * 1.5, s)
        burst(ctx, 540, 1480, t, 65.6, OR, r0=120, r1=260)


# =========================== 10. LOGO ===========================
def s_logo(ctx, t):
    cx, cy = 540, 930
    g = cairo.RadialGradient(cx, cy, 20, cx, cy, 520)
    g.add_color_stop_rgba(0, *LB, 0.22 * prog(t, 67.2, 67.8))
    g.add_color_stop_rgba(1, *LB, 0)
    ctx.set_source(g)
    circle(ctx, cx, cy, 520)
    ctx.fill()
    s = popsc(t, 67.2, 0.5)
    if s > 0:
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(s, s)
        circle(ctx, 0, 0, 228)
        rgb(ctx, hx('#1d1a52'))
        ctx.fill()
        logo_globe(ctx, 0, 0, 228, t)
        s2 = popsc(t, 67.4, 0.45)
        circle(ctx, 0, 0, 130 * s2)
        rgb(ctx, OR)
        ctx.fill()
        blit(ctx, text('?', F_BLACK, 210), 0, 8, popsc(t, 67.55, 0.4), rot=0.1 * math.sin(t * 2))
        ctx.restore()
        ring_pulse(ctx, cx, cy, t, 2.0, 360, LB, 3, 2)
    blit(ctx, text('SÍGUEME EN', F_MONT, 44, LB, wght=700, spacing=8), 540, 1255, popsc(t, 67.3))
    s1 = text('SI EL MUNDO', F_XBOLD, 124)
    blit(ctx, s1, 540, 1385, popsc(t, 67.6) * fit(s1, 960))
    s2_ = text('FUERA...', F_XBOLD, 138, OR, spacing=10)
    blit(ctx, s2_, 540, 1535, popsc(t, 67.9) * fit(s2_, 900))
    burst(ctx, 540, 1460, t, 67.9, OR, n=14, r0=260, r1=420, dur=0.5)
