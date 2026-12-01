import cairo, math, json, sys, subprocess, random

W, H, FPS = 1080, 1920, 30
AUDIO_DUR = 56.033
NFRAMES = int(math.ceil(AUDIO_DUR * FPS))

def hx(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16)/255, int(h[2:4], 16)/255, int(h[4:6], 16)/255, a)

CREAM = '#F7F4EC'; NAVY = '#0E1A2B'; GOLD = '#9A7432'
SKIN = '#C99A6E'; CAMEL = '#B98B52'; CAMEL_D = '#94683A'; LEATHER = '#5B3B20'; HAIR = '#4A3424'
GREEN = '#8DB35B'; GREEN_D = '#6C9443'; GREEN_L = '#BCD68E'; HONEY = '#E7B04A'; HONEY_L = '#F3CF7A'
PARCH = '#FBF6E8'; SAND1 = '#EFE3C8'; SAND2 = '#E6D3AE'; SAND3 = '#DBC194'; HILL = '#ECE2CC'
RIVER = '#8FB1C9'; RIVER_L = '#B9D0DF'

def src(c, col, a=None):
    r, g, b, aa = hx(col) if isinstance(col, str) else col
    c.set_source_rgba(r, g, b, aa if a is None else a)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else (1.0 if t >= a else 0.0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 3*x*x - 2*x*x*x
def back(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x

# ---------------- text ----------------
SANS = 'Inter Black'; SERIF = 'Liberation Serif'

def setfont(c, font, size):
    if font == SERIF: c.select_font_face(SERIF, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    elif font == 'serif-i': c.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
    elif font == 'Inter': c.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    else: c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def twidth(c, s, font, size):
    setfont(c, font, size); return c.text_extents(s).x_advance

def text(c, s, x, y, size, col=NAVY, font=SANS, align='c', alpha=1.0, halo=None, halo_w=0, scale=1.0, track=0):
    """y = baseline"""
    if alpha <= 0.001: return
    c.save()
    setfont(c, font, size)
    w = c.text_extents(s).x_advance + track * max(0, len(s) - 1)
    c.translate(x, y - size * 0.35)
    c.scale(scale, scale)
    ox = {'c': -w / 2, 'l': 0, 'r': -w}[align]
    c.move_to(ox, size * 0.35)
    if track:
        for ch in s:
            c.text_path(ch); c.rel_move_to(track, 0)
    else:
        c.text_path(s)
    if halo:
        src(c, halo, alpha); c.set_line_width(halo_w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    src(c, col, alpha); c.fill()
    c.restore()

def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi/2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi/2)
    c.arc(x + r, y + h - r, r, math.pi/2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5*math.pi)
    c.close_path()

def fill_stroke(c, fill, stroke=NAVY, lw=3, alpha=1.0):
    if fill: src(c, fill, alpha); c.fill_preserve()
    if stroke: src(c, stroke, alpha); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    else: c.new_path()

# ---------------- backgrounds ----------------
def sky(c, horizon=1250):
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgb(0, *hx(CREAM)[:3]); g.add_color_stop_rgb(1, *hx('#F4E9D2')[:3])
    c.set_source(g); c.paint()

def sun(c, x, y, r, t, glow=0.0):
    if glow > 0:
        g = cairo.RadialGradient(x, y, r * 0.5, x, y, r * (3 + 2 * glow))
        g.add_color_stop_rgba(0, *hx('#F1D79A')[:3], 0.55 * glow); g.add_color_stop_rgba(1, *hx('#F1D79A')[:3], 0)
        c.set_source(g); c.paint()
    c.save(); c.translate(x, y); c.rotate(t * 0.08)
    src(c, GOLD, 0.55); c.set_line_width(2.5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(16):
        a = i * math.pi * 2 / 16; r1 = r * 1.25; r2 = r * (1.55 if i % 2 == 0 else 1.4)
        c.move_to(math.cos(a) * r1, math.sin(a) * r1); c.line_to(math.cos(a) * r2, math.sin(a) * r2)
    c.stroke(); c.restore()
    c.arc(x, y, r, 0, 2 * math.pi); fill_stroke(c, '#F2DFB2', GOLD, 3)

def wave_layer(c, base, amp, freq, phase, col, line=GOLD, lw=2.5, alpha=1.0):
    c.move_to(-60, H + 10)
    x = -60
    while x <= W + 60:
        y = base + amp * math.sin(x * freq + phase) + amp * 0.45 * math.sin(x * freq * 2.3 + phase * 1.7)
        c.line_to(x, y); x += 18
    c.line_to(W + 60, H + 10); c.close_path()
    src(c, col, alpha); c.fill_preserve(); c.new_path()
    x = -60; first = True
    while x <= W + 60:
        y = base + amp * math.sin(x * freq + phase) + amp * 0.45 * math.sin(x * freq * 2.3 + phase * 1.7)
        (c.move_to if first else c.line_to)(x, y); first = False; x += 18
    src(c, line, 0.8 * alpha); c.set_line_width(lw); c.stroke()

def hills(c, base, shift):
    c.move_to(-60, H)
    pts = [(-60, base), (120, base - 90), (260, base - 30), (420, base - 140), (600, base - 50), (760, base - 120), (930, base - 40), (1140, base - 100)]
    c.line_to(*pts[0])
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]; x1, y1 = pts[i]; mx = (x0 + x1) / 2
        c.curve_to(mx + shift, y0, mx + shift, y1, x1 + shift, y1)
    c.line_to(W + 80, H); c.close_path()
    src(c, HILL); c.fill_preserve(); src(c, GOLD, 0.45); c.set_line_width(2); c.stroke()

def desert(c, lt, horizon=1180, sunx=760, suny=880, speed=1.0, sun_glow=0.0):
    sky(c, horizon)
    sun(c, sunx, suny, 95, lt, sun_glow)
    hills(c, horizon, -lt * 4 * speed)
    wave_layer(c, horizon + 70, 26, 0.006, lt * 0.10 * speed, SAND1)
    wave_layer(c, horizon + 250, 40, 0.0045, 1.3 + lt * 0.22 * speed, SAND2)
    wave_layer(c, horizon + 470, 55, 0.0035, 2.6 + lt * 0.42 * speed, SAND3)
    # wind lines
    src(c, GOLD, 0.35); c.set_line_width(2.5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(5):
        x = (i * 260 - lt * 60 * speed) % (W + 300) - 150; y = 620 + i * 95
        c.move_to(x, y); c.curve_to(x + 40, y - 12, x + 90, y + 12, x + 140, y); c.stroke()

def book_icon(c, x, y, s, alpha=1.0, draw=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    src(c, GOLD, alpha); c.set_line_width(5 / s * s); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(0, -60); c.curve_to(-40, -78, -90, -78, -130, -62); c.line_to(-130, 60); c.curve_to(-90, 44, -40, 44, 0, 62)
    c.curve_to(40, 44, 90, 44, 130, 60); c.line_to(130, -62); c.curve_to(90, -78, 40, -78, 0, -60); c.line_to(0, 62)
    c.stroke()
    c.move_to(40, -70); c.line_to(40, -5); c.line_to(55, -20); c.line_to(70, -5); c.line_to(70, -70); c.stroke()
    c.restore()

# ---------------- characters ----------------
def limb(c, x0, y0, x1, y1, w, col):
    c.move_to(x0, y0); c.line_to(x1, y1)
    src(c, NAVY); c.set_line_width(w + 6); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke_preserve()
    src(c, col); c.set_line_width(w); c.stroke()

def juan(c, x, y, s, phase=0.0, walking=True, point=None, flip=False):
    """feet at (x,y). point = angle (radians) of pointing arm, or None."""
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    sw = math.sin(phase) if walking else 0.0
    bob = -abs(math.sin(phase)) * 10 if walking else math.sin(phase * 0.5) * 2
    c.translate(0, bob)
    hip = (0, -215)
    # staff (behind)
    sx = -95 + sw * 10
    c.move_to(sx, -560); c.line_to(sx - 12, 10)
    src(c, NAVY); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke_preserve(); src(c, '#8A6236'); c.set_line_width(8); c.stroke()
    # back arm (holding staff)
    limb(c, -40, -395, sx + 4, -300, 26, CAMEL_D)
    c.arc(sx + 2, -300, 17, 0, 6.3); fill_stroke(c, SKIN, NAVY, 3)
    # legs
    for k, sgn in ((0, -1), (1, 1)):
        a = sgn * sw * 0.38
        fx = hip[0] + math.sin(a) * 215 + (k - 0.5) * 22; fy = hip[1] + math.cos(a) * 215
        limb(c, hip[0] + (k - 0.5) * 30, hip[1], fx, fy, 30, SKIN)
        c.save(); c.translate(fx + 12, fy + 2); c.scale(1.6, 0.7); c.arc(0, 0, 18, 0, 6.3); c.restore(); fill_stroke(c, LEATHER, NAVY, 3)
    # tunic
    c.move_to(-62, -415); c.curve_to(-75, -330, -95, -240, -108, -140)
    zig = [(-108, -140), (-84, -118), (-60, -140), (-36, -116), (-12, -140), (12, -116), (36, -140), (60, -116), (84, -140), (108, -118)]
    for p in zig[1:]: c.line_to(p[0] + sw * 6, p[1])
    c.curve_to(95, -240, 75, -330, 62, -415); c.curve_to(30, -440, -30, -440, -62, -415); c.close_path()
    fill_stroke(c, CAMEL, NAVY, 3.5)
    # fur texture
    src(c, CAMEL_D, 0.9); c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND)
    rnd = random.Random(7)
    for i in range(26):
        tx = rnd.uniform(-75, 75); ty = rnd.uniform(-400, -160)
        if abs(ty + 280) < 18: continue
        c.move_to(tx, ty); c.line_to(tx + 6, ty + 12); c.move_to(tx + 9, ty); c.line_to(tx + 15, ty + 12)
    c.stroke()
    # belt
    rrect(c, -78, -296, 156, 26, 8); fill_stroke(c, LEATHER, NAVY, 3)
    c.move_to(22, -272); c.line_to(16 + sw * 4, -222); c.move_to(34, -272); c.line_to(38 + sw * 4, -228)
    src(c, NAVY); c.set_line_width(10); c.stroke_preserve(); src(c, LEATHER); c.set_line_width(5); c.stroke()
    # front arm
    if point is None:
        ax = 48 - sw * 40; ay = -275
        limb(c, 42, -395, ax, ay, 26, CAMEL_D)
        c.arc(ax, ay, 17, 0, 6.3); fill_stroke(c, SKIN, NAVY, 3)
    else:
        ex = 42 + math.cos(point) * 105; ey = -395 + math.sin(point) * 105
        hx_ = ex + math.cos(point) * 95; hy_ = ey + math.sin(point) * 95
        limb(c, 42, -395, ex, ey, 26, CAMEL_D); limb(c, ex, ey, hx_, hy_, 22, SKIN)
        c.arc(hx_, hy_, 16, 0, 6.3); fill_stroke(c, SKIN, NAVY, 3)
        limb(c, hx_, hy_, hx_ + math.cos(point) * 26, hy_ + math.sin(point) * 26, 8, SKIN)
    # neck + head (no facial features)
    limb(c, 0, -420, 0, -445, 26, SKIN)
    c.arc(0, -490, 50, 0, 6.3); fill_stroke(c, SKIN, NAVY, 3.5)
    # hair
    c.move_to(-52, -480); c.curve_to(-62, -560, 55, -570, 54, -488); c.curve_to(40, -520, -30, -528, -52, -480); c.close_path()
    fill_stroke(c, HAIR, NAVY, 3)
    c.move_to(-52, -485); c.curve_to(-66, -440, -62, -410, -48, -395); c.line_to(-40, -470); c.close_path(); fill_stroke(c, HAIR, NAVY, 3)
    # beard
    c.move_to(-46, -478); c.curve_to(-46, -400, 46, -400, 46, -478); c.curve_to(30, -455, -30, -455, -46, -478); c.close_path()
    fill_stroke(c, HAIR, NAVY, 3)
    c.restore()

def hopper(c, x, y, s, t=0.0, leg_ext=0.0, flip=False, alpha=1.0, rot=0.0):
    """cute grasshopper centered ~ body center, length ~320*s, facing right"""
    if alpha <= 0.01: return
    c.push_group()
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(-s if flip else s, s)
    # back leg (big)
    kx, ky = lerp(-40, -60, leg_ext), lerp(-70, -40, leg_ext)
    fx, fy = lerp(-30, -150, leg_ext), lerp(40, 70, leg_ext)
    c.save(); c.translate(-20, 0); c.rotate(-0.5 + leg_ext * 0.3); c.scale(1, 0.45); c.arc(-30, 0, 62, 0, 6.3); c.restore()
    fill_stroke(c, GREEN, NAVY, 3.5)
    limb(c, kx, ky, fx, fy, 12, GREEN_D)
    # far legs
    limb(c, 55, 20, 40, 72, 9, GREEN_D); limb(c, 95, 22, 110, 70, 9, GREEN_D)
    # body
    c.save(); c.scale(1, 0.62); c.arc(0, 0, 105, 0, 6.3); c.restore(); fill_stroke(c, GREEN, NAVY, 3.5)
    # belly stripes
    src(c, GREEN_D, 0.7); c.set_line_width(4)
    for i in range(4):
        bx = -70 + i * 26; c.move_to(bx, 18); c.curve_to(bx + 4, 32, bx + 10, 40, bx + 14, 46)
    c.stroke()
    # wing
    c.move_to(-95, -18); c.curve_to(-40, -70, 40, -62, 60, -34); c.curve_to(20, -30, -40, -24, -95, -18); c.close_path()
    fill_stroke(c, GREEN_D, NAVY, 3)
    # head
    c.arc(118, -22, 58, 0, 6.3); fill_stroke(c, GREEN, NAVY, 3.5)
    # cheek
    c.arc(140, 2, 11, 0, 6.3); src(c, '#E59A86', 0.55); c.fill()
    # eye
    c.arc(128, -36, 22, 0, 6.3); fill_stroke(c, '#FFFFFF', NAVY, 3)
    c.arc(134, -34, 12, 0, 6.3); src(c, NAVY); c.fill()
    c.arc(138, -40, 4.5, 0, 6.3); src(c, '#FFFFFF'); c.fill()
    # smile
    c.arc(150, -4, 12, 0.3, 1.9); src(c, NAVY); c.set_line_width(3.5); c.stroke()
    # antennae
    for k in (0, 1):
        w = math.sin(t * 4 + k) * 8
        c.move_to(108 + k * 14, -74); c.curve_to(100 + k * 20, -130, 70 + k * 40 + w, -160, 50 + k * 50 + w, -165)
        src(c, NAVY); c.set_line_width(3.5); c.stroke()
        c.arc(50 + k * 50 + w, -165, 8, 0, 6.3); fill_stroke(c, GOLD, NAVY, 2.5)
    # front legs
    limb(c, 70, 28, 62, 78, 9, GREEN); limb(c, 100, 26, 120, 76, 9, GREEN)
    c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(alpha)

def honey_cake(c, x, y, s, alpha=1.0, t=0.0):
    if alpha <= 0.01: return
    c.push_group(); c.save(); c.translate(x, y); c.scale(s, s)
    # plate
    c.save(); c.scale(1, 0.28); c.arc(0, 260, 170, 0, 6.3); c.restore(); fill_stroke(c, '#FFFDF7', GOLD, 3)
    # cake side
    c.move_to(-130, 0); c.line_to(-130, 60); c.curve_to(-130, 110, 130, 110, 130, 60); c.line_to(130, 0)
    fill_stroke(c, '#D9A15A', NAVY, 3.5)
    # top
    c.save(); c.scale(1, 0.35); c.arc(0, 0, 130, 0, 6.3); c.restore(); fill_stroke(c, '#E9BC72', NAVY, 3.5)
    # honey drizzle
    c.move_to(-120, -6)
    for i, dx in enumerate(range(-120, 121, 30)):
        dy = 22 + (18 if i % 2 else 6) + (math.sin(t * 2 + i) * 4)
        c.curve_to(dx + 6, 10, dx + 10, dy, dx + 15, dy); c.curve_to(dx + 20, dy, dx + 24, 10, dx + 30, -4)
    c.curve_to(80, -40, -80, -40, -120, -6); c.close_path()
    fill_stroke(c, HONEY, GOLD, 2.5)
    # sesame dots / shine
    src(c, '#FFF4D6', 0.9)
    for px, py in ((-40, -12), (10, -20), (50, -8), (-10, 0)):
        c.save(); c.translate(px, py); c.scale(1.6, 0.8); c.arc(0, 0, 4, 0, 6.3); c.restore(); c.fill()
    c.restore(); c.pop_group_to_source(); c.paint_with_alpha(alpha)

def hexagon(c, x, y, r):
    for i in range(6):
        a = math.pi / 6 + i * math.pi / 3
        (c.move_to if i == 0 else c.line_to)(x + r * math.cos(a), y + r * math.sin(a))
    c.close_path()

def honeycomb(c, x, y, s, t, alpha=1.0):
    if alpha <= 0.01: return
    c.push_group(); c.save(); c.translate(x, y); c.scale(s, s)
    r = 52; dx = r * math.sqrt(3); cells = [(0, 0), (1, 0), (-1, 0), (0.5, -1), (-0.5, -1), (0.5, 1), (-0.5, 1), (1.5, -1), (1.5, 1)]
    for cx, cy in cells:
        px, py = cx * dx, cy * r * 1.5
        hexagon(c, px, py, r); fill_stroke(c, HONEY, GOLD, 4)
        hexagon(c, px, py, r * 0.62); src(c, HONEY_L, 0.85); c.fill()
    # drips
    for i, (px, ph) in enumerate(((-40, 0.0), (45, 0.45), (100, 0.75))):
        p = ((t * 0.55 + ph) % 1.0)
        base = 1.0 * r * 1.5 + r * 0.6
        L = 30 + 90 * eio(min(1, p * 1.6))
        c.move_to(px - 14, base - 10); c.curve_to(px - 14, base + L * 0.6, px - 9, base + L, px, base + L)
        c.curve_to(px + 9, base + L, px + 14, base + L * 0.6, px + 14, base - 10); c.close_path()
        fill_stroke(c, HONEY, GOLD, 2.5)
        if p > 0.62:
            q = (p - 0.62) / 0.38; dy = base + L + 20 + q * q * 260
            c.save(); c.translate(px, dy); c.move_to(0, -16); c.curve_to(10, -2, 12, 6, 0, 12); c.curve_to(-12, 6, -10, -2, 0, -16); c.restore()
            fill_stroke(c, HONEY, GOLD, 2, alpha=1 - q)
    c.restore(); c.pop_group_to_source(); c.paint_with_alpha(alpha)

def check(c, x, y, r, p, alpha=1.0):
    if p <= 0: return
    sc = back(prog(p, 0, 0.5))
    c.save(); c.translate(x, y); c.scale(sc, sc)
    c.arc(0, 0, r, 0, 6.3); fill_stroke(c, GOLD, None, alpha=alpha)
    q = prog(p, 0.3, 1.0)
    pts = [(-r * 0.45, 0), (-r * 0.1, r * 0.35), (r * 0.5, -r * 0.35)]
    c.move_to(*pts[0])
    if q < 0.4: c.line_to(lerp(pts[0][0], pts[1][0], q / 0.4), lerp(pts[0][1], pts[1][1], q / 0.4))
    else:
        c.line_to(*pts[1]); qq = (q - 0.4) / 0.6; c.line_to(lerp(pts[1][0], pts[2][0], qq), lerp(pts[1][1], pts[2][1], qq))
    src(c, CREAM, alpha); c.set_line_width(r * 0.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    c.restore()

def label(c, s, x, y, size, p, col=NAVY, bg='#FFFDF7', border=GOLD):
    if p <= 0: return
    sc = back(p); w = twidth(c, s, SANS, size) + size * 1.1; h = size * 1.7
    c.save(); c.translate(x, y); c.scale(sc, sc)
    rrect(c, -w / 2 + 6, -h / 2 + 8, w, h, h / 2); src(c, NAVY, 0.12); c.fill()
    rrect(c, -w / 2, -h / 2, w, h, h / 2); fill_stroke(c, bg, border, 4)
    text(c, s, 0, size * 0.35, size, col, SANS)
    c.restore()

def basket(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.save(); c.scale(1, 0.3); c.arc(0, 30, 120, 0, 6.3); c.restore(); src(c, NAVY, 0.08); c.fill()
    c.move_to(-95, -60); c.curve_to(-90, 10, -70, 30, 0, 30); c.curve_to(70, 30, 90, 10, 95, -60); c.close_path()
    fill_stroke(c, '#C9995A', NAVY, 3)
    src(c, '#9E7034'); c.set_line_width(3)
    for yy in (-40, -18, 4): c.move_to(-90, yy); c.curve_to(-40, yy + 12, 40, yy + 12, 90, yy)
    c.stroke()
    for xx in range(-70, 80, 28): c.move_to(xx, -58); c.line_to(xx * 0.8, 26)
    c.stroke()
    c.save(); c.scale(1, 0.25); c.arc(0, -240, 96, 0, 6.3); c.restore(); fill_stroke(c, '#B5844A', NAVY, 3)
    # tiny cute hoppers peeking
    hopper(c, -30, -78, 0.22, 0); hopper(c, 35, -70, 0.2, 1, flip=True)
    c.restore()

def scroll(c, cx, cy, w, h, p):
    """parchment scroll unrolling vertically; p 0..1"""
    hh = h * eo(p)
    top = cy - hh / 2
    rrect(c, cx - w / 2 + 8, top + 10, w, hh, 10); src(c, NAVY, 0.10); c.fill()
    c.rectangle(cx - w / 2, top, w, hh); fill_stroke(c, PARCH, GOLD, 3)
    for yy in (top, top + hh):
        rrect(c, cx - w / 2 - 30, yy - 22, w + 60, 44, 22); fill_stroke(c, '#E8D6AE', GOLD, 3)
        for k in (-1, 1):
            c.arc(cx + k * (w / 2 + 30), yy, 26, 0, 6.3); fill_stroke(c, '#C9A46A', GOLD, 3)
    return top, hh

def seal(c, x, y, r, p, rot=-0.22):
    if p <= 0: return
    sc = lerp(2.2, 1.0, eo(p)) if p < 1 else 1.0
    a = clamp(p * 3)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc)
    for i in range(24):
        ang = i * math.pi * 2 / 24; rr = r if i % 2 == 0 else r * 0.9
        (c.move_to if i == 0 else c.line_to)(math.cos(ang) * rr, math.sin(ang) * rr)
    c.close_path(); fill_stroke(c, GOLD, None, alpha=a)
    c.arc(0, 0, r * 0.76, 0, 6.3); src(c, CREAM, a); c.set_line_width(4); c.stroke()
    text(c, 'PERMITIDO', 0, r * 0.1, r * 0.25, CREAM, SANS, alpha=a)
    c.restore()

def sparkle(c, x, y, r, a=1.0, col=GOLD):
    if a <= 0: return
    c.move_to(x, y - r); c.curve_to(x, y, x, y, x + r, y); c.curve_to(x, y, x, y, x, y + r); c.curve_to(x, y, x, y, x - r, y); c.curve_to(x, y, x, y, x, y - r)
    src(c, col, a); c.fill()

def camera(c, lt, dur, z0=1.0, z1=1.06, fx=W / 2, fy=H / 2):
    z = lerp(z0, z1, eio(lt / dur) if dur > 0 else 0)
    c.translate(fx, fy); c.scale(z, z); c.translate(-fx, -fy)

# ---------------- scenes ----------------
SC = [(0.0, 8.45), (8.45, 14.6), (14.6, 20.12), (20.12, 27.75), (27.75, 42.55), (42.55, 50.62), (50.62, AUDIO_DUR)]

def s1(c, t):
    lt = t; dur = 8.45
    c.save(); camera(c, lt, dur, 1.0, 1.08, W / 2, 1300)
    desert(c, lt, 1180, 780, 860, 1.0)
    # footprints
    src(c, '#C8AE80', 0.7)
    for i in range(8):
        fx = 140 + i * 70 - (lt * 20) % 70; fy = 1640 + (i % 2) * 24
        if fx < lerp(80, 560, lt / dur):
            c.save(); c.translate(fx, fy); c.scale(1.6, 0.6); c.arc(0, 0, 10, 0, 6.3); c.restore(); c.fill()
    jx = lerp(240, 560, lt / dur)
    juan(c, jx, 1660, 1.05, phase=lt * 5.2, walking=True)
    c.restore()
    # grasshopper hop toward camera from ~6.6s
    hp = prog(t, 6.5, 8.3)
    if hp > 0:
        x = lerp(1000, 800, hp); s = lerp(0.35, 1.2, eio(hp))
        y = lerp(1700, 1560, hp) - math.sin(hp * math.pi) * 380
        hopper(c, x, y, s, t, leg_ext=clamp(math.sin(hp * math.pi) * 1.3), flip=True, rot=-0.25 * math.cos(hp * math.pi))
    elif t > 5.6:
        hopper(c, 980, 1720, 0.35, t, flip=True, alpha=prog(t, 5.6, 6.0))

def s2(c, t):
    lt = t - 8.45; dur = 6.15
    c.save(); camera(c, lt, dur, 1.0, 1.05)
    sky(c, H)
    # decorative page lines
    src(c, GOLD, 0.18); c.set_line_width(2)
    for i in range(12):
        yy = 520 + i * 90 + (lt * 6) % 90; c.move_to(120, yy); c.line_to(W - 120, yy)
    c.stroke()
    book_icon(c, W / 2, 1530, 1.6, alpha=0.9)
    c.restore()
    # title
    p = prog(t, 8.5, 8.9)
    text(c, 'Marcos 1:6', W / 2, 860, 170, NAVY, SERIF, alpha=clamp(p * 2), scale=back(p))
    lp = eo(prog(t, 8.8, 9.6))
    src(c, GOLD); c.set_line_width(5); c.move_to(W / 2 - 260 * lp, 920); c.line_to(W / 2 + 260 * lp, 920); c.stroke()
    sparkle(c, W / 2 - 290, 910, 16 * lp); sparkle(c, W / 2 + 290, 910, 16 * lp)
    text(c, 'Juan el Bautista…', W / 2, 1010, 62, NAVY, 'serif-i', alpha=prog(t, 11.15, 11.5))
    # phrase word by word
    lines = [[('«comía', 12.30), ('langostas', 12.56)], [('y', 13.34), ('miel', 13.52), ('silvestre»', 13.72)]]
    for li, words in enumerate(lines):
        size = 96; sp = 26
        ws = [twidth(c, w, SANS, size) for w, _ in words]
        total = sum(ws) + sp * (len(ws) - 1); x = W / 2 - total / 2
        for (w, ts), wd in zip(words, ws):
            q = prog(t, ts - 0.05, ts + 0.25)
            text(c, w, x + wd / 2, 1170 + li * 125 + (1 - eo(q)) * 40, size, GOLD, SANS, alpha=q, halo=CREAM, halo_w=14)
            x += wd + sp
    # floating icons
    f = prog(t, 13.0, 13.6)
    hopper(c, 230, 1520 + math.sin(t * 2) * 12, 0.42, t, alpha=f)
    honeycomb(c, 850, 1500 + math.cos(t * 2) * 12, 0.5, t, alpha=f)

def s3(c, t):
    lt = t - 14.6; dur = 5.52
    c.save(); camera(c, lt, dur, 1.0, 1.06, W / 2, 1100)
    sky(c, H)
    # ground
    wave_layer(c, 1420, 14, 0.006, lt * 0.2, SAND1)
    wave_layer(c, 1600, 20, 0.005, 1 + lt * 0.3, SAND2)
    c.restore()
    # grasshopper (left)
    a = prog(t, 14.65, 15.1)
    hy = 1180 - abs(math.sin(lt * 2.4)) * 40 * (1 if t < 17.4 else 0.3)
    hopper(c, 330, hy + (1 - eo(a)) * 120, 0.9, t, alpha=a)
    # honeycomb (right)
    b = prog(t, 15.4, 15.9)
    honeycomb(c, 800, 1050 + (1 - eo(b)) * 120 + math.sin(t * 1.5) * 8, 0.95, t, alpha=b)
    text(c, 'miel silvestre', 800, 1560, 50, GOLD, SANS, alpha=prog(t, 16.0, 16.4), halo=CREAM, halo_w=10)
    # label + check
    lp = prog(t, 17.55, 17.95)
    label(c, 'langosta = saltamontes', W / 2, 760, 64, lp)
    check(c, 330, 940, 52, prog(t, 18.0, 18.7))
    # arrow from label to grasshopper
    if lp > 0:
        src(c, GOLD, lp); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(330, 830); c.line_to(330, 870); c.stroke()

def s4(c, t):
    lt = t - 20.12; dur = 7.63
    c.save(); camera(c, lt, dur, 1.0, 1.07, W / 2, 1200)
    desert(c, lt, 1250, 220, 1050, 0.6)
    basket(c, 800, 1640, 1.1)
    c.restore()
    tag = prog(t, 25.45, 25.85)
    label(c, 'Desierto de Judea', 300, 1520, 44, tag)
    label(c, 'comida de gente pobre', 760, 1800, 44, prog(t, 26.65, 27.05))
    # scroll
    p = prog(t, 20.2, 21.2)
    top, hh = scroll(c, W / 2, 900, 760, 520, p)
    c.save(); c.rectangle(0, top, W, hh); c.clip()
    q = prog(t, 21.3, 21.7)
    text(c, 'Levítico 11:22', W / 2, 800, 100, NAVY, SERIF, alpha=q)
    src(c, GOLD, q); c.set_line_width(4); c.move_to(W / 2 - 200, 838); c.line_to(W / 2 + 200, 838); c.stroke()
    r = prog(t, 22.0, 22.6)
    text(c, '«…la langosta', W / 2, 935, 58, NAVY, 'serif-i', alpha=r)
    text(c, 'según su especie…»', W / 2, 1008, 58, NAVY, 'serif-i', alpha=r)
    c.restore()
    seal(c, W / 2 + 300, 1120, 110, prog(t, 23.95, 24.35))

def s5(c, t):
    lt = t - 27.75; dur = 14.8
    c.save(); camera(c, lt, dur, 1.0, 1.05)
    sky(c, H)
    src(c, GOLD, 0.14); c.set_line_width(2)
    for i in range(14):
        yy = 430 + i * 100; c.move_to(90, yy); c.line_to(W - 90, yy)
    c.stroke()
    c.restore()
    # curiosity: magnifier + sparkles (27.8 - 30)
    m = prog(t, 27.8, 28.2) * (1 - prog(t, 29.7, 30.1))
    if m > 0:
        mx = W / 2 + math.sin(lt * 2.2) * 160; my = 1000 + math.cos(lt * 1.6) * 60
        c.save(); c.translate(mx, my); c.scale(back(prog(t, 27.8, 28.2)), back(prog(t, 27.8, 28.2)))
        c.push_group()
        c.move_to(95, 95); c.line_to(200, 200); src(c, NAVY); c.set_line_width(34); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        c.move_to(110, 110); c.line_to(200, 200); src(c, LEATHER); c.set_line_width(22); c.stroke()
        c.arc(0, 0, 135, 0, 6.3); src(c, '#FFFFFF', 0.6); c.fill_preserve(); src(c, GOLD); c.set_line_width(14); c.stroke()
        text(c, '?', 0, 60, 170, GOLD, SANS)
        c.pop_group_to_source(); c.paint_with_alpha(m); c.restore()
        for i in range(5):
            a = i * 1.3 + lt * 0.8; sparkle(c, W / 2 + math.cos(a) * 330, 1000 + math.sin(a) * 300, 18 + 8 * math.sin(lt * 4 + i), m)
    # tag ebionitas
    e = prog(t, 29.9, 30.3)
    label(c, 'Ebionitas, siglos después', W / 2, 560, 48, e)
    # parchment sheet
    sp_ = prog(t, 30.9, 31.5)
    if sp_ > 0:
        c.save(); c.translate(0, (1 - eo(sp_)) * 200)
        a = sp_
        c.push_group()
        rrect(c, 110 + 10, 680 + 12, 860, 560, 24); src(c, NAVY, 0.10); c.fill()
        rrect(c, 110, 680, 860, 560, 24); fill_stroke(c, PARCH, GOLD, 4)
        # scribe scribbles before word appears
        wr = prog(t, 33.1, 34.9) * (1 - prog(t, 35.0, 35.3))
        if wr > 0:
            src(c, NAVY, 0.35 * wr); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
            for li in range(4):
                yy = 800 + li * 80; L = clamp(wr * 4 - li) * 640
                c.move_to(220, yy)
                x = 220
                while x < 220 + L:
                    c.line_to(x, yy + math.sin(x * 0.12) * 8); x += 8
                c.stroke()
            qx = 220 + clamp(wr * 4 - min(3, int(wr * 4))) * 640; qy = 800 + min(3, int(wr * 4)) * 80
            # quill
            c.save(); c.translate(qx, qy); c.rotate(-0.6)
            c.move_to(0, 0); c.curve_to(20, -60, 40, -140, 30, -220); c.curve_to(0, -150, -10, -60, 0, 0)
            fill_stroke(c, '#FFFDF7', GOLD, 3); c.restore()
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()
    # greek word
    g = prog(t, 35.2, 35.6)
    sw = prog(t, 38.2, 38.75)  # swap
    if g > 0:
        size = 150; y0 = 930
        rest = 'κρίδες'
        a_old, a_new = 'ἀ', 'ἐγ'
        w_rest = twidth(c, rest, SANS, size)
        w_old = twidth(c, a_old, SANS, size); w_new = twidth(c, a_new, SANS, size)
        wpre = lerp(w_old, w_new, eio(sw))
        x0 = W / 2 - (wpre + w_rest) / 2
        sc = back(g)
        c.save(); c.translate(W / 2, y0); c.scale(sc, sc); c.translate(-W / 2, -y0)
        # old prefix flips out upward
        if sw < 1:
            c.save(); c.translate(x0 + w_old / 2, y0 - 50 - eio(sw) * 120); c.scale(1, max(0.01, 1 - eio(sw)));
            text(c, a_old, 0, 50, size, NAVY, SANS, alpha=1 - sw); c.restore()
        if sw > 0:
            c.save(); c.translate(x0 + w_new / 2, y0 - 50 + (1 - eo(sw)) * 140); c.scale(1, max(0.01, eo(sw)))
            text(c, a_new, 0, 50, size, GOLD, SANS, alpha=sw); c.restore()
        text(c, rest, x0 + wpre, y0, size, NAVY, SANS, align='l')
        c.restore()
        # transliteration + meaning
        if sw < 0.5:
            text(c, '(akrides) = langostas', W / 2, 1060, 60, NAVY, 'Inter', alpha=g * (1 - sw * 2))
        else:
            text(c, '(enkrides) = tortas de miel', W / 2, 1060, 60, GOLD, 'Inter', alpha=(sw - 0.5) * 2, halo=CREAM, halo_w=6)
        if 0 < sw < 1:
            for i in range(6):
                a = i * math.pi / 3 + sw * 2; rr = 60 + sw * 120
                sparkle(c, x0 + 40 + math.cos(a) * rr, y0 - 50 + math.sin(a) * rr, 18 * (1 - sw))
    # grasshopper -> honey cake
    mo = prog(t, 39.35, 39.95)
    hg = prog(t, 35.5, 35.9)
    if hg > 0:
        bob = math.sin(t * 2.5) * 10
        hs = 0.62 * (1 - eio(mo) * 0.7)
        hopper(c, W / 2, 1420 + bob, hs, t, alpha=hg * (1 - mo))
        cs = 0.95 * back(prog(t, 39.6, 40.1))
        honey_cake(c, W / 2, 1400 + bob, cs, alpha=prog(t, 39.6, 39.8), t=t)
        if 0 < mo < 1:
            c.arc(W / 2, 1420, 60 + 240 * eo(mo), 0, 6.3); src(c, GOLD, (1 - mo) * 0.9); c.set_line_width(8); c.stroke()
            for i in range(8):
                a = i * math.pi / 4; rr = 90 + 200 * eo(mo); sparkle(c, W / 2 + math.cos(a) * rr, 1420 + math.sin(a) * rr, 22 * (1 - mo))
    label(c, '¿Juan vegetariano?', W / 2, 1760, 50, prog(t, 41.4, 41.8))

def road_path(c, p=1.0, width_scale=1.0):
    # from bottom right to vanishing point
    pts = []
    n = 60
    for i in range(n + 1):
        u = i / n * p
        x = 640 + 80 * (1 - u) ** 2 + 18 * math.sin(u * math.pi) * (1 - u)
        y = 1255 + (1960 - 1255) * (1 - u) ** 2
        w = (520 * (1 - u) ** 2 + 4) * width_scale
        pts.append((x, y, w))
    return pts

def draw_road(c, p, glow=0.0):
    if p <= 0: return
    pts = road_path(c, p)
    c.move_to(pts[0][0] - pts[0][2] / 2, pts[0][1])
    for x, y, w in pts: c.line_to(x - w / 2, y)
    for x, y, w in reversed(pts): c.line_to(x + w / 2, y)
    c.close_path()
    g = cairo.LinearGradient(0, 1940, 0, 1185)
    base = '#E9CF95'
    g.add_color_stop_rgba(0, *hx(base)[:3], 1); g.add_color_stop_rgba(1, *hx('#F6E7C3')[:3], 1)
    c.set_source(g); c.fill_preserve(); src(c, GOLD); c.set_line_width(3); c.stroke()
    if glow > 0:
        c.move_to(pts[0][0], pts[0][1])
        for x, y, w in pts: c.line_to(x, y)
        src(c, '#FFF6DA', glow); c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        c.move_to(pts[0][0], pts[0][1])
        for x, y, w in pts: c.line_to(x, y)
        src(c, GOLD, glow * 0.7); c.set_line_width(6); c.stroke()
    # dashed center marks
    src(c, GOLD, 0.6); c.set_line_width(4)
    for i in range(0, len(pts) - 2, 6):
        x, y, w = pts[i]; x2, y2, _ = pts[i + 2]; c.move_to(x, y); c.line_to(x2, y2)
    c.stroke()

def river(c, lt):
    c.move_to(-60, 1500)
    c.curve_to(150, 1430, 300, 1560, 440, 1520); c.curve_to(560, 1480, 520, 1400, 600, 1330)
    c.line_to(640, 1330); c.curve_to(600, 1420, 640, 1520, 470, 1590); c.curve_to(300, 1660, 150, 1560, -60, 1660); c.close_path()
    fill_stroke(c, RIVER, NAVY, 2.5)
    src(c, RIVER_L, 0.9); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(6):
        u = ((lt * 0.15 + i / 6) % 1.0)
        x = lerp(560, 20, u); y = lerp(1380, 1580, u) + math.sin(u * 6) * 10
        c.move_to(x, y); c.line_to(x + 40, y - 6); c.stroke()

def reeds(c, x, y, lt, n=5):
    for i in range(n):
        sway = math.sin(lt * 1.5 + i) * 6
        bx = x + i * 16
        c.move_to(bx, y); c.curve_to(bx, y - 60, bx + sway, y - 110, bx + sway * 1.5, y - 140 - (i % 3) * 20)
        src(c, NAVY); c.set_line_width(6); c.stroke_preserve(); src(c, '#7E9A52'); c.set_line_width(3); c.stroke()
        c.save(); c.translate(bx + sway * 1.5, y - 150 - (i % 3) * 20); c.scale(0.5, 1.2); c.arc(0, 0, 12, 0, 6.3); c.restore()
        fill_stroke(c, '#8B6A3E', NAVY, 2)

def s6(c, t):
    lt = t - 42.55; dur = 8.07
    c.save(); camera(c, lt, dur, 1.0, 1.07, 640, 1250)
    desert(c, lt, 1190, 760, 1000, 0.4)
    draw_road(c, eio(prog(t, 44.6, 46.4)))
    river(c, lt)
    reeds(c, 40, 1700, lt); reeds(c, 560, 1650, lt, 3)
    pa = lerp(-0.2, -0.45, eio(prog(t, 44.3, 44.9)))
    juan(c, 290, 1790, 0.95, phase=lt * 2, walking=False, point=pa if t > 44.3 else None)
    c.restore()
    k = prog(t, 46.85, 47.3)
    if k > 0:
        c.save(); sc = back(k); c.translate(W / 2, 760); c.scale(sc, sc); c.translate(-W / 2, -760)
        rrect(c, 110 + 8, 590 + 10, 860, 330, 30); src(c, NAVY, 0.10); c.fill()
        rrect(c, 110, 590, 860, 330, 30); fill_stroke(c, '#FFFDF7', GOLD, 4)
        text(c, 'Isaías 40:3', W / 2, 705, 92, NAVY, SERIF)
        src(c, GOLD); c.set_line_width(4); c.move_to(W / 2 - 170, 735); c.line_to(W / 2 + 170, 735); c.stroke()
        vq = prog(t, 48.6, 49.0)
        text(c, '«Voz que clama', W / 2, 815, 62, GOLD, SANS, alpha=vq)
        text(c, 'en el desierto»', W / 2, 890, 62, GOLD, SANS, alpha=prog(t, 49.45, 49.8))
        c.restore()

def s7(c, t):
    lt = t - 50.62; dur = AUDIO_DUR - 50.62
    glow = eio(prog(t, 50.7, 52.2))
    c.save(); camera(c, lt, dur, 1.07, 1.22, 640, 1190)
    desert(c, lt + 8, 1190, 640, 1150, 0.3, sun_glow=glow)
    # rays from horizon
    c.save(); c.translate(640, 1250)
    for i in range(11):
        a = -math.pi + (i + 0.5) * math.pi / 11 + math.sin(lt * 0.5) * 0.02
        c.move_to(0, 0); c.line_to(math.cos(a - 0.04) * 1400, math.sin(a - 0.04) * 1400); c.line_to(math.cos(a + 0.04) * 1400, math.sin(a + 0.04) * 1400); c.close_path()
    src(c, '#E9C97E', 0.18 * glow); c.fill(); c.restore()
    draw_road(c, 1.0, glow=glow * (0.7 + 0.3 * math.sin(lt * 3)))
    # small walking Juan far on the road
    u = 0.35 + lt * 0.03
    pts = road_path(c, 1.0); x, y, w = pts[int(u * 60)]
    juan(c, x, y, lerp(0.42, 0.12, u), phase=lt * 4, walking=True)
    c.restore()
    b = prog(t, 50.75, 51.3)
    if b > 0:
        c.save(); c.translate(0, (1 - eo(b)) * 40)
        rrect(c, 140, 470, 800, 420, 36); src(c, CREAM, 0.88 * b); c.fill()
        book_icon(c, W / 2, 590, 0.75, alpha=b)
        text(c, 'Versículo', W / 2, 760, 110, NAVY, SERIF, alpha=b)
        lp = eo(prog(t, 51.2, 51.9))
        src(c, GOLD, b); c.set_line_width(3)
        c.move_to(W / 2 - 300, 822); c.line_to(W / 2 - 300 + 120 * lp, 822); c.move_to(W / 2 + 300, 822); c.line_to(W / 2 + 300 - 120 * lp, 822); c.stroke()
        text(c, 'Y CONTEXTO', W / 2, 838, 40, GOLD, 'Inter', alpha=prog(t, 51.9, 52.3), track=8)
        c.restore()
    # fade to cream at the end to match closing clip
    f = prog(t, AUDIO_DUR - 0.45, AUDIO_DUR - 0.02)
    if f > 0: src(c, CREAM, f); c.paint()

SCENES = [s1, s2, s3, s4, s5, s6, s7]
TRANS = {1: 'fade', 2: 'page', 3: 'fade', 4: 'page', 5: 'fade', 6: 'fade'}
TD = 0.5

# ---------------- subtitles ----------------
def load_words():
    w = json.load(open('words.json'))
    fix = {'sólo': 'solo', 'versículo': 'versículo'}
    out = []
    for i, (s, a, b) in enumerate(w):
        out.append([s, a, b])
    # spelling/transcription fixes
    txt = [x[0] for x in out]
    for i in range(len(out) - 2):
        if txt[i] == 'No' and txt[i + 1] == 'está' and txt[i + 2] == 'en':
            out[i + 1][0] = 'es'; out[i + 2][0] = 'tan'
    for x in out:
        if x[0] == 'sólo': x[0] = 'solo'
        if x[0] == '1,': x[0] = '1,'
        if x[0] == 'versículo' and False: pass
    # brand name capitalization: "Sígueme en versículo y contexto,"
    for i in range(len(out) - 3):
        if out[i][0] == 'Sígueme':
            out[i + 2][0] = 'Versículo'; out[i + 4][0] = 'Contexto,'
    return out

def make_groups(words):
    groups = []; cur = []
    for i, w in enumerate(words):
        cur.append(i)
        end_punct = w[0][-1] in '.,!?¡¿:;'
        nxt_gap = (words[i + 1][1] - w[2]) if i + 1 < len(words) else 9
        chars = sum(len(words[j][0]) + 1 for j in cur)
        nxt_len = len(words[i + 1][0]) if i + 1 < len(words) else 0
        if end_punct or len(cur) >= 4 or nxt_gap > 0.45 or chars + nxt_len > 20:
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    res = []
    for gi, g in enumerate(groups):
        st = words[g[0]][1] - 0.05
        en = words[groups[gi + 1][0]][1] - 0.05 if gi + 1 < len(groups) else AUDIO_DUR - 0.5
        en = min(en, words[g[-1]][2] + 0.7)
        res.append((st, en, g))
    return res

WORDS = load_words()
GROUPS = make_groups(WORDS)

def subtitles(c, t):
    for st, en, g in GROUPS:
        if st <= t < en: break
    else:
        return
    size = 92; sp = 34
    ws = [twidth(c, WORDS[i][0], SANS, size) for i in g]
    total = sum(ws) + sp * (len(ws) - 1)
    if total > W - 120:
        f = (W - 120) / total; size *= f; ws = [w * f for w in ws]; sp *= f; total = W - 120
    pop = lerp(0.6, 1.0, back(prog(t, st, st + 0.2))); fade = prog(en - t, 0, 0.08)
    cy = 300
    c.save(); c.translate(W / 2, cy); c.scale(pop, pop); c.translate(-W / 2, -cy)
    x = W / 2 - total / 2
    # active word
    act = None
    for i in g:
        if WORDS[i][1] - 0.03 <= t: act = i
    for i, wd in zip(g, ws):
        s = WORDS[i][0]
        on = (i == act)
        k = back(prog(t, WORDS[i][1] - 0.03, WORDS[i][1] + 0.12)) if on else 1.0
        sc = 1.0 + 0.06 * (k if on else 0) * (1 - prog(t, WORDS[i][1] + 0.12, WORDS[i][1] + 0.35) * 0.5)
        col = GOLD if on else NAVY
        text(c, s, x + wd / 2, cy + size * 0.35, size, col, SANS, alpha=fade, halo=CREAM, halo_w=size * 0.24, scale=sc)
        x += wd + sp
    c.restore()

# ---------------- compositor ----------------
def scene_at(t):
    for i, (a, b) in enumerate(SC):
        if a <= t < b: return i
    return len(SC) - 1

def render_scene(i, t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    c.set_antialias(cairo.ANTIALIAS_GOOD)
    SCENES[i](c, t); return s

def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
    i = scene_at(t)
    done = False
    for j in range(1, len(SC)):
        b = SC[j][0]
        if b - TD / 2 <= t < b + TD / 2:
            p = eio((t - (b - TD / 2)) / TD)
            A = render_scene(j - 1, min(t, SC[j - 1][1] - 0.001) if False else t)
            B = render_scene(j, max(t, b))
            c.set_source_surface(A); c.paint()
            if TRANS[j] == 'fade':
                c.set_source_surface(B); c.paint_with_alpha(p)
            else:
                # page turn: sweep from right to left with a curled edge
                ex = W * (1 - p) * 1.25 - W * 0.1
                c.save(); c.move_to(ex + 160, 0); c.line_to(W + 10, 0); c.line_to(W + 10, H); c.line_to(ex - 160, H); c.close_path(); c.clip()
                c.set_source_surface(B); c.paint(); c.restore()
                # curl strip
                c.move_to(ex + 160, 0); c.line_to(ex + 160 - 120 * (1 - p) - 40, 0); c.line_to(ex - 160 - 120 * (1 - p) - 40, H); c.line_to(ex - 160, H); c.close_path()
                g = cairo.LinearGradient(ex - 120, 0, ex + 40, 0)
                g.add_color_stop_rgb(0, *hx('#EFE6D0')[:3]); g.add_color_stop_rgb(1, *hx('#FBF8F0')[:3])
                c.set_source(g); c.fill_preserve(); src(c, GOLD, 0.8); c.set_line_width(3); c.stroke()
                gs = cairo.LinearGradient(ex + 160, 0, ex + 230, 0)
                gs.add_color_stop_rgba(0, 0.05, 0.1, 0.17, 0.18); gs.add_color_stop_rgba(1, 0.05, 0.1, 0.17, 0)
                c.save(); c.move_to(ex + 160, 0); c.line_to(ex + 260, 0); c.line_to(ex - 60, H); c.line_to(ex - 160, H); c.close_path(); c.set_source(gs); c.fill(); c.restore()
            done = True; break
    if not done:
        SCENES[i](c, t)
    subtitles(c, t)
    return surf

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).write_to_png(f'still_{float(ts):05.2f}.png')
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for n in range(a, b):
            s = frame(n / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
        p.stdin.close(); p.wait()
