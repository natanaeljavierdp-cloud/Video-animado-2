import cairo, math, json, sys, os, random
import numpy as np

W, H, FPS = 1080, 1920, 30
WD = sys.argv[1] if len(sys.argv) > 1 else '.'
T_END = 60.29
NF = int(math.ceil(T_END * FPS))

NAVY = (11/255, 31/255, 58/255)
NAVY2 = (0.075, 0.19, 0.34)
NAVY3 = (0.11, 0.25, 0.43)
RED = (214/255, 40/255, 40/255)
WHITE = (1, 1, 1)
GRAY = (0.58, 0.66, 0.77)
GRAYD = (0.30, 0.39, 0.52)
GREEN = (0.13, 0.78, 0.38)
BLACK = (0, 0, 0)

F_BLACK = 'Inter Display Black'
F_XB = 'Inter Display ExtraBold'
F_SB = 'Inter Display SemiBold'

# ---------------- easing ----------------
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def pr(t, a, b): return cl((t - a) / (b - a)) if b > a else (1.0 if t >= a else 0.0)
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def ei(x): x = cl(x); return x ** 3
def eio(x): x = cl(x); return 4*x**3 if x < .5 else 1 - (-2*x + 2)**3 / 2
def eob(x, s=1.9):
    x = cl(x); c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
def elastic(x):
    x = cl(x)
    if x == 0 or x == 1: return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi / 3)) + 1
def lerp(a, b, x): return a + (b - a) * x

# ---------------- drawing helpers ----------------
def rgba(cr, c, a=1.0): cr.set_source_rgba(c[0], c[1], c[2], a)

def rrect(cr, x, y, w, h, r):
    r = min(r, w/2, h/2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi/2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi/2)
    cr.arc(x + r, y + h - r, r, math.pi/2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3*math.pi/2)
    cr.close_path()

_cap = {}
def text(cr, s, x, y, size, col=WHITE, font=F_BLACK, align='c', a=1.0, maxw=None, shadow=True):
    """y = vertical center of capitals"""
    if a <= 0.003: return 0
    cr.select_font_face(font)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    if maxw and ext.x_advance > maxw:
        size = size * maxw / ext.x_advance
        cr.set_font_size(size); ext = cr.text_extents(s)
    capk = (font, round(size, 1))
    if capk not in _cap:
        _cap[capk] = cr.text_extents('H').height
    ch = _cap[capk]
    w = ext.x_advance
    if align == 'c': x0 = x - w/2
    elif align == 'r': x0 = x - w
    else: x0 = x
    y0 = y + ch/2
    if shadow:
        cr.move_to(x0 + size*0.03, y0 + size*0.05)
        cr.set_source_rgba(0, 0, 0, 0.35 * a)
        cr.show_text(s)
    cr.move_to(x0, y0)
    rgba(cr, col, a)
    cr.show_text(s)
    return w

def tw(cr, s, size, font=F_BLACK):
    cr.select_font_face(font); cr.set_font_size(size)
    return cr.text_extents(s).x_advance

def scale_at(cr, cx, cy, s, rot=0.0):
    cr.translate(cx, cy); cr.rotate(rot); cr.scale(s, s); cr.translate(-cx, -cy)

def source_card(cr, label, t, t0, y=1440):
    p = eo(pr(t, t0, t0 + 0.4))
    if p <= 0: return
    cr.save()
    w = tw(cr, label, 30, F_SB) + 70
    x = 540 - w/2 + (1 - p) * -60
    rrect(cr, x, y - 30, w, 60, 14)
    rgba(cr, NAVY, 0.85 * p); cr.fill_preserve()
    rgba(cr, GRAYD, p); cr.set_line_width(2); cr.stroke()
    rgba(cr, RED, p); rrect(cr, x + 16, y - 14, 8, 28, 3); cr.fill()
    text(cr, label, x + 38, y, 30, GRAY, F_SB, 'l', a=p, shadow=False)
    cr.restore()

def pill(cr, s, cx, cy, size, fg, bg, a=1.0, padx=28, pady=16, font=F_BLACK):
    w = tw(cr, s, size, font) + padx*2
    h = size*0.72 + pady*2
    rrect(cr, cx - w/2, cy - h/2, w, h, h/2)
    rgba(cr, bg, a); cr.fill()
    text(cr, s, cx, cy, size, fg, font, a=a, shadow=False)
    return w

# ---------------- background ----------------
rng = np.random.default_rng(3)
NOISE = []
for i in range(6):
    n = rng.integers(0, 255, (H//2, W//2), dtype=np.uint8)
    a = 14
    arr = np.zeros((H//2, W//2, 4), dtype=np.uint8)
    v = (n.astype(np.uint16) * a // 255).astype(np.uint8)
    arr[..., 0] = v; arr[..., 1] = v; arr[..., 2] = v; arr[..., 3] = a
    surf = cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32, W//2, H//2)
    NOISE.append((surf, arr))

VIG = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
_c = cairo.Context(VIG)
g = cairo.RadialGradient(540, 960, 380, 540, 960, 1250)
g.add_color_stop_rgba(0, 0, 0, 0, 0)
g.add_color_stop_rgba(0.6, 0, 0, 0, 0.25)
g.add_color_stop_rgba(1, 0, 0, 0, 0.78)
_c.set_source(g); _c.paint()

def background(cr, t):
    rgba(cr, NAVY); cr.paint()
    g = cairo.RadialGradient(540, 980, 50, 540, 980, 900)
    g.add_color_stop_rgba(0, 0.12, 0.27, 0.47, 0.55)
    g.add_color_stop_rgba(1, 0.12, 0.27, 0.47, 0)
    cr.set_source(g); cr.paint()
    # grid (drifting slowly)
    sp = 72
    ox = (t * 6) % sp; oy = (t * 10) % sp
    cr.set_line_width(1.5)
    for i in range(-4, W // sp + 6):
        x = i * sp + ox
        rgba(cr, WHITE, 0.07 if i % 4 == 0 else 0.035)
        cr.move_to(x, -400); cr.line_to(x, H + 400); cr.stroke()
    for j in range(-6, H // sp + 8):
        y = j * sp + oy
        rgba(cr, WHITE, 0.07 if j % 4 == 0 else 0.035)
        cr.move_to(-400, y); cr.line_to(W + 400, y); cr.stroke()

# ---------------- subtitles ----------------
WORDS = json.load(open(os.path.join(WD, 'words.json')))
def build_words():
    out = []
    i = 0
    while i < len(WORDS):
        s, e, w = WORDS[i]
        if i + 1 < len(WORDS) and WORDS[i+1][2] == '%':
            w = w + '%'; e = WORDS[i+1][1]; i += 1
        out.append([s, e, w.upper()])
        i += 1
    return out
SW = build_words()
def build_groups():
    groups = []; cur = []
    for k, (s, e, w) in enumerate(SW):
        if cur:
            prev = cur[-1]
            gap = s - prev[1]
            ln = sum(len(x[2]) + 1 for x in cur) + len(w)
            if gap > 0.28 or prev[2][-1] in '.,?!' or len(cur) >= 5 or ln > 26:
                groups.append(cur); cur = []
        cur.append([s, e, w])
    if cur: groups.append(cur)
    res = []
    for gi, gr in enumerate(groups):
        st = gr[0][0] - 0.05
        en = groups[gi+1][0][0] - 0.05 if gi + 1 < len(groups) else T_END + 1
        en = min(en, gr[-1][1] + 1.2)
        res.append((st, en, gr))
    return res
GROUPS = build_groups()

def subtitles(cr, t):
    cur = None
    for st, en, gr in GROUPS:
        if st <= t < en: cur = (st, en, gr); break
    if not cur: return
    st, en, gr = cur
    size = 70; maxw = 860; space = 22
    widths = [tw(cr, w[2], size) for w in gr]
    # line wrap
    lines = [[]]; lw = 0
    for i, wd in enumerate(widths):
        if lines[-1] and lw + space + wd > maxw:
            lines.append([]); lw = 0
        lw += (space if lines[-1] else 0) + wd
        lines[-1].append(i)
    ap = eo(pr(t, st, st + 0.12))
    act_i = -1
    for i, wd in enumerate(gr):
        if t >= wd[0] - 0.03: act_i = i
    if act_i == len(gr) - 1 and t > gr[-1][1] + 0.25: act_i = -1
    lh = 92
    y0 = 330 - (len(lines) - 1) * lh / 2 + (1 - ap) * 20
    # panel
    totw = max(sum(widths[i] for i in ln) + space * (len(ln) - 1) for ln in lines)
    ph = len(lines) * lh + 46
    rrect(cr, 540 - totw/2 - 34, y0 - lh/2 - 23 + 0, totw + 68, ph, 26)
    rgba(cr, (0.03, 0.09, 0.18), 0.62 * ap); cr.fill()
    for li, ln in enumerate(lines):
        lwid = sum(widths[i] for i in ln) + space * (len(ln) - 1)
        x = 540 - lwid / 2
        y = y0 + li * lh
        for i in ln:
            s, e, w = gr[i]
            active = (i == act_i)
            sc = 1.0
            if active:
                sc = 1 + 0.10 * (1 - eo(pr(t, s - 0.03, s + 0.12))) + 0.04
            col = RED if active else WHITE
            cr.save()
            scale_at(cr, x + widths[i]/2, y, sc)
            if active:
                rrect(cr, x - 10, y - 46, widths[i] + 20, 92, 14)
                rgba(cr, WHITE, 0.0); cr.fill()
            text(cr, w, x, y, size, col, F_BLACK, 'l', a=ap)
            cr.restore()
            x += widths[i] + space

# ---------------- SFX log ----------------
SFX = []
def sfx(name, t, gain=1.0): SFX.append((name, t, gain))

# ================= SCENE 1: hook (0 - 4.16) =================
def bubble(cr, cx, cy, w, h, fill, label, fg, tail_left=True, a=1.0):
    rrect(cr, cx - w/2, cy - h/2, w, h, 44)
    if tail_left:
        cr.move_to(cx - w*0.25, cy + h/2 - 2); cr.line_to(cx - w*0.36, cy + h/2 + 60); cr.line_to(cx - w*0.05, cy + h/2 - 2)
    else:
        cr.move_to(cx + w*0.25, cy + h/2 - 2); cr.line_to(cx + w*0.36, cy + h/2 + 60); cr.line_to(cx + w*0.05, cy + h/2 - 2)
    cr.close_path()
    cr.save(); cr.translate(8, 12); rgba(cr, BLACK, 0.3*a); cr.fill_preserve(); cr.restore()
    rgba(cr, fill, a); cr.fill()
    text(cr, label, cx, cy, 104, fg, F_BLACK, a=a, shadow=False)

R1 = random.Random(11)
PARTS = [(R1.uniform(0, 2*math.pi), R1.uniform(350, 900), R1.choice([RED, WHITE, GREEN]), R1.uniform(8, 18)) for _ in range(40)]

def scene1(cr, t):
    tc = 2.62
    # bubbles
    if t < tc + 0.12:
        pin1 = eob(pr(t, 0.05, 0.55)); pin2 = eob(pr(t, 0.3, 0.8))
        mv = ei(pr(t, 2.15, tc))
        b1x = lerp(-300, 300, pin1); b1y = 840 + 14*math.sin(t*3.1)
        b2x = lerp(1380, 780, pin2); b2y = 1100 + 14*math.sin(t*2.7 + 1)
        b1x = lerp(b1x, 470, mv); b1y = lerp(b1y, 960, mv)
        b2x = lerp(b2x, 610, mv); b2y = lerp(b2y, 960, mv)
        sq = 1 - eo(pr(t, tc, tc + 0.12))
        for (bx, by, fill, lab, fg, tl, rot) in [(b1x, b1y, RED, 'HOLA', WHITE, True, -0.06), (b2x, b2y, WHITE, 'HELLO', NAVY, False, 0.06)]:
            cr.save(); scale_at(cr, bx, by, sq * (1 + 0.04*math.sin(t*5)), rot * math.sin(t*2))
            bubble(cr, bx, by, 400, 210, fill, lab, fg, tl)
            cr.restore()
        # little language labels
        la = pr(t, 0.6, 0.9) * (1 - mv)
        text(cr, 'ESPAÑOL', b1x, b1y + 190, 34, GRAY, F_XB, a=la)
        text(cr, 'INGLÉS', b2x, b2y + 190, 34, GRAY, F_XB, a=la)
    # impact
    if t >= tc:
        lt = t - tc
        # ring
        rp = eo(pr(lt, 0, 0.5))
        if rp < 1:
            cr.arc(540, 960, 80 + 520*rp, 0, 2*math.pi); rgba(cr, WHITE, 0.8*(1-rp)); cr.set_line_width(18*(1-rp)+2); cr.stroke()
            cr.arc(540, 960, 40 + 380*rp, 0, 2*math.pi); rgba(cr, GREEN, 0.6*(1-rp)); cr.set_line_width(10*(1-rp)+1); cr.stroke()
        pp = pr(lt, 0, 0.8)
        if pp < 1:
            for ang, sp, col, sz in PARTS:
                d = sp * eo(pp)
                rgba(cr, col, 1 - pp)
                cr.arc(540 + math.cos(ang)*d, 960 + math.sin(ang)*d + 200*pp*pp, sz*(1-pp*0.5), 0, 2*math.pi); cr.fill()
        # dollar
        s = elastic(pr(lt, 0.0, 1.1)) * (1 + 0.15 * eo(pr(lt, 0.9, 1.5)))
        bounce = abs(math.sin(lt * 6.5)) * 60 * math.exp(-lt * 1.6) if lt > 0.6 else 0
        cy = 920 - bounce
        cr.save(); scale_at(cr, 540, cy, max(s, 0.001), 0.05*math.sin(lt*4))
        gg = cairo.RadialGradient(540, cy, 20, 540, cy, 330)
        gg.add_color_stop_rgba(0, GREEN[0], GREEN[1], GREEN[2], 0.45)
        gg.add_color_stop_rgba(1, GREEN[0], GREEN[1], GREEN[2], 0)
        cr.set_source(gg); cr.arc(540, cy, 330, 0, 2*math.pi); cr.fill()
        cr.arc(540, cy, 215, 0, 2*math.pi); rgba(cr, GREEN); cr.set_line_width(16); cr.stroke()
        text(cr, '$', 540, cy, 330, GREEN, F_BLACK)
        cr.restore()
        # "+ SUELDO" chip
        sp_ = eob(pr(t, 3.45, 3.8))
        if sp_ > 0:
            cr.save(); scale_at(cr, 540, 1290, sp_)
            pill(cr, 'MÁS SUELDO', 560, 1290, 64, WHITE, RED, padx=40, pady=22)
            # arrow up
            ax = 540 - tw(cr, 'MÁS SUELDO', 64)/2 - 40 - 50
            cr.move_to(ax, 1250); cr.line_to(ax - 34, 1300); cr.line_to(ax + 34, 1300); cr.close_path(); rgba(cr, GREEN); cr.fill()
            cr.rectangle(ax - 12, 1295, 24, 40); cr.fill()
            cr.restore()

sfx('whoosh', 0.05, 0.5); sfx('pop', 0.35, 0.5); sfx('pop', 0.6, 0.5)
sfx('whoosh', 2.2, 0.5); sfx('register', 2.62, 0.9); sfx('pop', 3.45, 0.6)

# ================= SCENE 2: language (4.16 - 14.12) =================
US = [(-124.7,48.4),(-122.8,49.0),(-95.2,49.0),(-94.8,49.4),(-89.6,48.0),(-84.8,46.6),(-82.5,45.3),(-82.4,43.0),
      (-79.0,43.3),(-76.8,43.6),(-75.0,44.9),(-71.5,45.0),(-70.0,46.7),(-67.8,47.1),(-67.0,44.8),(-70.0,43.7),
      (-70.7,42.0),(-70.0,41.7),(-71.9,41.3),(-74.0,40.6),(-74.0,39.5),(-74.9,38.9),(-75.2,38.0),(-76.0,37.0),
      (-75.7,35.5),(-77.0,34.6),(-79.0,33.4),(-80.9,32.0),(-81.4,30.7),(-80.6,28.5),(-80.0,26.7),(-80.4,25.2),
      (-81.1,25.1),(-81.8,26.1),(-82.7,27.7),(-82.7,29.0),(-84.0,30.0),(-85.3,29.7),(-86.5,30.4),(-88.0,30.4),
      (-89.6,30.2),(-89.4,29.2),(-90.5,29.1),(-92.0,29.6),(-93.8,29.7),(-94.7,29.4),(-96.5,28.3),(-97.4,27.4),
      (-97.2,25.9),(-99.1,26.4),(-100.3,28.2),(-101.4,29.8),(-102.7,29.7),(-103.2,29.0),(-104.5,29.6),(-106.5,31.8),
      (-108.2,31.8),(-108.2,31.3),(-111.1,31.3),(-114.8,32.5),(-117.1,32.5),(-118.4,33.8),(-120.6,34.6),(-121.9,36.6),
      (-122.5,37.8),(-123.8,39.8),(-124.4,42.0),(-124.0,46.3)]
K = math.cos(math.radians(38))
LON0, LON1, LAT0, LAT1 = -124.7, -67.0, 25.0, 49.4
MW = 880; MS = MW / ((LON1 - LON0) * K); MH = (LAT1 - LAT0) * MS
MX0 = 540 - MW/2; MY0 = 830 - MH/2
def proj(lon, lat): return (MX0 + (lon - LON0) * K * MS, MY0 + (LAT1 - lat) * MS)
USP = [proj(*p) for p in US]
SEGL = []
for i in range(len(USP)):
    a = USP[i]; b = USP[(i+1) % len(USP)]
    SEGL.append(math.hypot(b[0]-a[0], b[1]-a[1]))
TOTL = sum(SEGL)
def inpoly(x, y, P):
    c = False; n = len(P); j = n - 1
    for i in range(n):
        xi, yi = P[i]; xj, yj = P[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi): c = not c
        j = i
    return c
HOT = [(-118.2,34.0,1.0),(-98.5,29.4,1.0),(-96.8,32.8,0.7),(-80.3,26.5,0.9),(-73.9,40.8,0.8),(-112.0,33.4,0.8),(-106.6,35.1,0.8),(-87.7,41.9,0.6),(-121.9,37.4,0.6),(-104.9,39.7,0.5),(-115.1,36.2,0.5),(-106.4,31.8,0.9),(-117.1,32.8,0.8)]
R2 = random.Random(5)
DOTS = []
sp = 21
for gy in range(int(MY0), int(MY0 + MH), sp):
    for gx in range(int(MX0), int(MX0 + MW), sp):
        x = gx + (sp/2 if (gy // sp) % 2 else 0)
        if inpoly(x, gy + sp/2, USP):
            lon = LON0 + (x - MX0) / (K * MS); lat = LAT1 - (gy + sp/2 - MY0) / MS
            d = 0.04 + 0.9 * sum(w * math.exp(-((lon-hx)**2 + (lat-hy)**2) / 18) for hx, hy, w in HOT)
            red = R2.random() < min(0.95, d)
            DOTS.append((x, gy + sp/2, red, R2.uniform(5.55, 8.9) if red else 0, d))

def draw_map(cr, t, a=1.0):
    p = pr(t, 4.2, 5.3)
    # fill
    cr.move_to(*USP[0])
    for q in USP[1:]: cr.line_to(*q)
    cr.close_path()
    rgba(cr, NAVY3, 0.55 * eo(pr(t, 4.6, 5.4)) * a); cr.fill()
    # dots
    for x, y, red, td, d in DOTS:
        base = eo(pr(t, 4.6 + (x - MX0) / MW * 0.6, 5.2 + (x - MX0) / MW * 0.6))
        if base <= 0: continue
        if red and t >= td:
            q = pr(t, td, td + 0.25); s = 1 + 0.8 * math.sin(math.pi * q)
            rgba(cr, RED, a); cr.arc(x, y, 6.5 * s, 0, 2*math.pi); cr.fill()
        else:
            rgba(cr, GRAY, 0.35 * base * a); cr.arc(x, y, 4.2, 0, 2*math.pi); cr.fill()
    # outline progressive
    L = TOTL * eio(p)
    cr.move_to(*USP[0]); acc = 0
    for i in range(len(USP)):
        b = USP[(i+1) % len(USP)]; a_ = USP[i]
        if acc + SEGL[i] <= L:
            cr.line_to(*b); acc += SEGL[i]
        else:
            f = (L - acc) / SEGL[i] if SEGL[i] else 0
            cr.line_to(a_[0] + (b[0]-a_[0]) * f, a_[1] + (b[1]-a_[1]) * f); break
    rgba(cr, WHITE, 0.9 * a); cr.set_line_width(4); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
    # label
    text(cr, 'EE. UU.', MX0 + 40, MY0 - 10, 34, GRAY, F_XB, 'l', a=eo(pr(t, 4.4, 4.9)) * a)

def fmt(n): return f'{int(n):,}'.replace(',', '.')

def medal(cr, cx, cy, r, t):
    # ribbons
    for sgn in (-1, 1):
        cr.move_to(cx + sgn*40, cy + r*0.5); cr.line_to(cx + sgn*110, cy + r + 120)
        cr.line_to(cx + sgn*60, cy + r + 95); cr.line_to(cx + sgn*20, cy + r + 140); cr.line_to(cx + sgn*-20, cy + r*0.6); cr.close_path()
        rgba(cr, RED if sgn < 0 else WHITE); cr.fill()
    rgba(cr, BLACK, 0.35); cr.arc(cx + 8, cy + 14, r, 0, 2*math.pi); cr.fill()
    g = cairo.LinearGradient(cx - r, cy - r, cx + r, cy + r)
    g.add_color_stop_rgb(0, 0.92, 0.25, 0.25); g.add_color_stop_rgb(1, 0.6, 0.08, 0.1)
    cr.set_source(g); cr.arc(cx, cy, r, 0, 2*math.pi); cr.fill()
    rgba(cr, WHITE); cr.set_line_width(10); cr.arc(cx, cy, r - 22, 0, 2*math.pi); cr.stroke()
    # shine sweep
    sh = (t * 0.6) % 1.6
    cr.save(); cr.arc(cx, cy, r, 0, 2*math.pi); cr.clip()
    sx = cx - r * 1.6 + sh * r * 2.4
    cr.move_to(sx, cy - r); cr.line_to(sx + 60, cy - r); cr.line_to(sx - 40, cy + r); cr.line_to(sx - 100, cy + r); cr.close_path()
    rgba(cr, WHITE, 0.25); cr.fill(); cr.restore()
    text(cr, '#2', cx, cy, r * 0.95, WHITE, F_BLACK)

def building(cr, x, base, w, h, t, seed, a=1.0):
    rgba(cr, NAVY3, a); cr.rectangle(x, base - h, w, h); cr.fill()
    rgba(cr, GRAY, a); cr.set_line_width(4); cr.rectangle(x, base - h, w, h); cr.stroke()
    rr = random.Random(seed)
    cols = 3; rows = int((h - 40) // 56)
    for r in range(rows):
        for c in range(cols):
            on = (math.sin(t * 3 + rr.random() * 9) > 0.2)
            rgba(cr, WHITE if on else GRAYD, (0.9 if on else 0.6) * a)
            cr.rectangle(x + 16 + c * (w - 32) / cols + 4, base - h + 24 + r * 56, (w - 32) / cols - 14, 32); cr.fill()

def scene2(cr, t):
    # Phase A: map + counter (4.16 - 9.42)
    if t < 9.62:
        out = ei(pr(t, 9.3, 9.6))
        cr.save(); cr.translate(-900 * out, 0)
        a = 1 - out
        draw_map(cr, t, a)
        p = eo(pr(t, 5.6, 7.5))
        val = 45_000_000 * p
        sz = 132
        pin = eob(pr(t, 5.5, 5.85))
        cr.save(); scale_at(cr, 540, 1170, max(pin, 0.001) * (1 + 0.06 * math.sin(math.pi * pr(t, 7.4, 7.8))))
        text(cr, '≈' + fmt(val), 540, 1170, sz, RED, F_BLACK, a=a, maxw=900)
        cr.restore()
        la = eo(pr(t, 7.62, 8.0))
        cr.save(); cr.translate(0, (1 - la) * 30)
        pill(cr, 'HABLAN ESPAÑOL EN CASA', 540, 1295, 46, NAVY, WHITE, a=la * a, padx=34, pady=18)
        cr.restore()
        cr.restore()
    # Phase B: medal (9.42 - 12.1)
    if 9.4 <= t < 12.3:
        inn = eo(pr(t, 9.42, 9.75)); out = ei(pr(t, 11.95, 12.25))
        cr.save(); cr.translate(900 * (1 - inn) - 900 * out, 0)
        d = eob(pr(t, 9.45, 10.0))
        my = lerp(500, 800, d)
        cr.save(); scale_at(cr, 540, my, 0.6 + 0.4 * d, 0.25 * (1 - d) + 0.03 * math.sin(t * 2.5))
        medal(cr, 540, my, 175, t)
        cr.restore()
        ta = eo(pr(t, 10.0, 10.35))
        text(cr, 'IDIOMA DEL PAÍS', 540, 1170, 72, WHITE, F_BLACK, a=ta)
        # ranking bars
        for i, (lab, frac, col, t0) in enumerate([('1  INGLÉS', 0.95, GRAY, 10.35), ('2  ESPAÑOL', 0.42, RED, 10.6)]):
            bp = eo(pr(t, t0, t0 + 0.6))
            y = 1275 + i * 90
            rrect(cr, 120, y - 34, 840, 68, 16); rgba(cr, NAVY2, 0.8 * bp); cr.fill()
            if bp > 0:
                rrect(cr, 120, y - 34, max(840 * frac * bp, 30), 68, 16); rgba(cr, col, 1); cr.fill()
            text(cr, lab, 145, y, 40, NAVY if i == 0 else WHITE, F_BLACK, 'l', a=bp, shadow=False)
        cr.restore()
    # Phase C: companies (12.1 - 14.12)
    if t >= 12.1:
        inn = eo(pr(t, 12.1, 12.4))
        cr.save(); cr.translate(900 * (1 - inn), 0)
        base = 1250
        for i, (x, w, h, t0) in enumerate([(150, 220, 420, 12.2), (420, 240, 560, 12.32), (700, 220, 360, 12.44)]):
            rp = eob(pr(t, t0, t0 + 0.45))
            hh = h * rp
            if hh > 2: building(cr, x, base, w, hh, t, i)
            # speech bubble "ES"
            bp = eob(pr(t, 13.3 + i * 0.12, 13.6 + i * 0.12))
            if bp > 0:
                bx = x + w/2; by = base - h - 80 + 6 * math.sin(t * 4 + i)
                cr.save(); scale_at(cr, bx, by, bp)
                rrect(cr, bx - 70, by - 46, 140, 92, 24); rgba(cr, RED); cr.fill()
                cr.move_to(bx - 15, by + 44); cr.line_to(bx, by + 72); cr.line_to(bx + 18, by + 44); cr.close_path(); cr.fill()
                text(cr, 'ES', bx, by, 48, WHITE, F_BLACK, shadow=False)
                cr.restore()
        rgba(cr, GRAY); cr.rectangle(90, base, 900, 6); cr.fill()
        ta = eo(pr(t, 12.4, 12.7))
        text(cr, 'LAS EMPRESAS', 540, 1355, 74, WHITE, F_BLACK, a=ta)
        tb = eob(pr(t, 13.3, 13.6))
        cr.save(); scale_at(cr, 540, 1450, max(tb, 0.001))
        text(cr, 'LO NECESITAN', 540, 1450, 86, RED, F_BLACK)
        cr.restore()
        cr.restore()
    src_y = 1440 if t < 12.1 else 1560
    if t < 12.1:
        source_card(cr, 'Fuente: Oficina del Censo', t, 6.0, 1470)

sfx('whoosh', 4.0, 0.6)
for k in range(22): sfx('tick', 5.6 + k * 0.085, 0.35)
sfx('pop', 7.62, 0.5); sfx('whoosh', 9.3, 0.5); sfx('pop', 9.95, 0.6); sfx('pop', 10.35, 0.4); sfx('pop', 10.6, 0.4)
sfx('whoosh', 12.05, 0.5); sfx('pop', 12.2, 0.4); sfx('pop', 12.32, 0.4); sfx('pop', 12.44, 0.4); sfx('pop', 13.3, 0.5)

# ================= SCENE 3: money (14.12 - 25.54) =================
R3 = random.Random(21)
BILLS = [(R3.uniform(120, 960), R3.uniform(-0.9, 0.0), R3.uniform(0.9, 1.5), R3.uniform(-1, 1), R3.uniform(0, 6), R3.uniform(0.75, 1.15)) for _ in range(22)]

def bill(cr, x, y, rot, s, a=1.0):
    cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(s, s)
    rrect(cr, -95, -48, 190, 96, 10); rgba(cr, (0.08, 0.52, 0.26), a); cr.fill()
    rrect(cr, -84, -38, 168, 76, 8); rgba(cr, GREEN, a); cr.set_line_width(4); cr.stroke()
    cr.arc(0, 0, 28, 0, 2*math.pi); rgba(cr, (0.06, 0.4, 0.2), a); cr.fill()
    text(cr, '$', 0, 0, 44, (0.75, 1, 0.82), F_BLACK, a=a, shadow=False)
    cr.restore()

def doc_icon(cr, cx, cy, s, t):
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    rgba(cr, BLACK, 0.3); rrect(cr, -150 + 10, -190 + 14, 300, 380, 22); cr.fill()
    rgba(cr, WHITE); rrect(cr, -150, -190, 300, 380, 22); cr.fill()
    rgba(cr, RED); cr.rectangle(-110, -150, 140, 22); cr.fill()
    for i in range(6):
        ln = 220 if i % 3 else 160
        rgba(cr, GRAY); cr.rectangle(-110, -100 + i * 40, ln, 14); cr.fill()
    # mini chart
    for i, hh in enumerate([40, 70, 55, 100]):
        rgba(cr, RED if i == 3 else GRAYD); cr.rectangle(-110 + i * 45, 170 - 30 - hh * (0.6 + 0.4 * math.sin(t * 3 + i) ** 2), 30, hh * (0.6 + 0.4 * math.sin(t * 3 + i) ** 2)); cr.fill()
    cr.restore()
    # magnifier
    mx = cx + 120 * s + 30 * math.sin(t * 2); my = cy + 60 * s + 20 * math.cos(t * 2)
    rgba(cr, RED); cr.set_line_width(22 * s); cr.arc(mx, my, 70 * s, 0, 2*math.pi); cr.stroke()
    cr.move_to(mx + 50 * s, my + 50 * s); cr.line_to(mx + 120 * s, my + 120 * s); cr.set_line_width(30 * s); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    cr.set_line_cap(cairo.LINE_CAP_BUTT)

def scene3(cr, t):
    # Phase A: study (14.12 - 16.72)
    if t < 16.95:
        out = ei(pr(t, 16.65, 16.95))
        cr.save(); cr.translate(-900 * out, 0)
        p = eob(pr(t, 14.15, 14.6))
        doc_icon(cr, 540, 870, 1.05 * max(p, 0.001), t)
        p1 = eob(pr(t, 15.0, 15.3)); p2 = eob(pr(t, 16.0, 16.3))
        cr.save(); scale_at(cr, 540, 1200, max(p1, .001)); pill(cr, 'PREPLY', 540, 1200, 70, WHITE, RED, padx=44, pady=22); cr.restore()
        cr.save(); scale_at(cr, 540, 1320, max(p2, .001)); text(cr, 'CITADO POR FORBES', 540, 1320, 56, WHITE, F_BLACK); cr.restore()
        cr.restore()
    # Phase B: bars (16.72 - 22.28)
    if 16.7 <= t < 22.55:
        inn = eo(pr(t, 16.72, 17.05)); out = ei(pr(t, 22.25, 22.55))
        cr.save(); cr.translate(900 * (1 - inn) - 900 * out, 0)
        base = 1270; hmax = 470
        g1 = eo(pr(t, 16.9, 17.7)); g2 = eo(pr(t, 17.5, 18.7))
        h1 = hmax / 1.19 * g1; h2 = hmax * g2
        rgba(cr, GRAY); cr.rectangle(110, base, 860, 6); cr.fill()
        # gray bar
        hl = 0.5 + 0.5 * math.sin(pr(t, 20.5, 21.5) * math.pi * 3) if 20.5 < t < 21.5 else 0
        rgba(cr, GRAY); cr.rectangle(220, base - h1, 250, h1); cr.fill()
        if hl > 0:
            rgba(cr, WHITE, hl); cr.set_line_width(8); cr.rectangle(216, base - h1 - 4, 258, h1 + 8); cr.stroke()
        rgba(cr, RED); cr.rectangle(610, base - h2, 250, h2); cr.fill()
        # highlight sheen on red bar
        rgba(cr, WHITE, 0.15); cr.rectangle(610, base - h2, 60, h2); cr.fill()
        la = eo(pr(t, 17.0, 17.4))
        text(cr, '1  IDIOMA', 345, base + 60, 50, GRAY, F_BLACK, a=la)
        text(cr, 'BILINGÜE', 735, base + 60, 50, RED, F_BLACK, a=eo(pr(t, 17.4, 17.8)))
        # +19%
        pp = eob(pr(t, 18.72, 19.1), 2.4)
        if pp > 0:
            y = base - hmax - 95 + 8 * math.sin(t * 4)
            cr.save(); scale_at(cr, 735, y, pp)
            pill(cr, '+19%', 735, y, 104, WHITE, RED, padx=36, pady=24)
            cr.restore()
            # dashed compare line
            rgba(cr, WHITE, 0.7 * pr(t, 18.9, 19.3)); cr.set_dash([14, 12]); cr.set_line_width(4)
            cr.move_to(220, base - hmax / 1.19); cr.line_to(860, base - hmax / 1.19); cr.stroke(); cr.set_dash([])
        ep = eo(pr(t, 18.3, 18.6))
        text(cr, 'EN PROMEDIO', 345, base - hmax / 1.19 - 50, 38, WHITE, F_XB, a=ep)
        cr.restore()
    # Phase C: $14,000 (22.28 - 25.54)
    if t >= 22.28:
        inn = eo(pr(t, 22.28, 22.6))
        cr.save(); cr.translate(900 * (1 - inn), 0)
        # bills
        for bx, delay, spd, rs, ph, sc in BILLS:
            tt = t - 23.25 - (delay + 0.9) * 0.6
            if tt < 0: continue
            y = 600 + tt * 480 * spd
            x = bx + 40 * math.sin(tt * 3 + ph)
            if y > 1700: continue
            bill(cr, x, y, rs * 0.6 + 0.5 * math.sin(tt * 2.5 + ph), sc * 0.85, 0.55)
        ha = eo(pr(t, 23.0, 23.3))
        text(cr, 'HASTA', 540, 820, 70, WHITE, F_BLACK, a=ha)
        cp = eo(pr(t, 23.22, 24.1))
        pin = eob(pr(t, 23.2, 23.5))
        cr.save(); scale_at(cr, 540, 980, max(pin, .001) * (1 + 0.07 * math.sin(math.pi * pr(t, 24.06, 24.4))))
        s1 = '$' + fmt(14000 * cp)
        w1 = tw(cr, s1, 170); w2 = tw(cr, '/AÑO', 72)
        x0 = 540 - (w1 + w2 + 10) / 2
        gg = cairo.RadialGradient(540, 980, 10, 540, 980, 420)
        gg.add_color_stop_rgba(0, GREEN[0], GREEN[1], GREEN[2], 0.28); gg.add_color_stop_rgba(1, GREEN[0], GREEN[1], GREEN[2], 0)
        cr.set_source(gg); cr.paint()
        text(cr, s1, x0, 980, 170, GREEN, F_BLACK, 'l')
        text(cr, '/AÑO', x0 + w1 + 10, 1000, 72, WHITE, F_BLACK, 'l', a=eo(pr(t, 24.78, 25.0)))
        cr.restore()
        ea = eo(pr(t, 24.4, 24.8))
        pill(cr, 'EXTRA', 540, 1150, 58, WHITE, RED, a=ea, padx=40, pady=18)
    source_card(cr, 'Fuente: Preply / Forbes, 2026', t, 15.2, 1450)

sfx('whoosh', 13.98, 0.6); sfx('pop', 14.2, 0.5); sfx('pop', 15.0, 0.6); sfx('pop', 16.0, 0.6)
sfx('whoosh', 16.68, 0.5); sfx('pop', 18.72, 0.8); sfx('whoosh', 22.25, 0.5)
for k in range(10): sfx('tick', 23.22 + k * 0.085, 0.35)
sfx('register', 24.06, 0.9)

# ================= SCENE 4: where (25.54 - 37.54) =================
def ic_med(cr, cx, cy, s):
    rgba(cr, WHITE); rrect(cr, cx - 70*s, cy - 70*s, 140*s, 140*s, 26*s); cr.fill()
    rgba(cr, RED); cr.rectangle(cx - 18*s, cy - 50*s, 36*s, 100*s); cr.fill(); cr.rectangle(cx - 50*s, cy - 18*s, 100*s, 36*s); cr.fill()
def ic_book(cr, cx, cy, s):
    rgba(cr, WHITE)
    for sg in (-1, 1):
        cr.move_to(cx, cy - 46*s); cr.curve_to(cx + sg*30*s, cy - 66*s, cx + sg*60*s, cy - 66*s, cx + sg*80*s, cy - 56*s)
        cr.line_to(cx + sg*80*s, cy + 56*s); cr.curve_to(cx + sg*60*s, cy + 46*s, cx + sg*30*s, cy + 46*s, cx, cy + 62*s); cr.close_path(); cr.fill()
    rgba(cr, RED); cr.set_line_width(6*s)
    for i in range(3):
        for sg in (-1, 1):
            cr.move_to(cx + sg*16*s, cy - 30*s + i*26*s); cr.line_to(cx + sg*64*s, cy - 34*s + i*26*s); cr.stroke()
def ic_gov(cr, cx, cy, s):
    rgba(cr, WHITE)
    cr.arc(cx, cy - 34*s, 40*s, math.pi, 2*math.pi); cr.fill()
    cr.rectangle(cx - 4*s, cy - 100*s, 8*s, 30*s); cr.fill()
    rgba(cr, RED); cr.rectangle(cx + 4*s, cy - 100*s, 30*s, 18*s); cr.fill()
    rgba(cr, WHITE); cr.rectangle(cx - 80*s, cy - 34*s, 160*s, 16*s); cr.fill()
    for i in range(5): cr.rectangle(cx - 70*s + i*32*s, cy - 14*s, 14*s, 62*s); cr.fill()
    cr.rectangle(cx - 88*s, cy + 50*s, 176*s, 18*s); cr.fill()
def ic_bank(cr, cx, cy, s):
    rgba(cr, WHITE)
    cr.move_to(cx - 90*s, cy - 30*s); cr.line_to(cx, cy - 86*s); cr.line_to(cx + 90*s, cy - 30*s); cr.close_path(); cr.fill()
    for i in range(4): cr.rectangle(cx - 70*s + i*40*s, cy - 18*s, 20*s, 64*s); cr.fill()
    cr.rectangle(cx - 90*s, cy + 50*s, 180*s, 18*s); cr.fill()
    rgba(cr, GREEN); cr.arc(cx, cy - 46*s, 18*s, 0, 2*math.pi); cr.fill()
    text(cr, '$', cx, cy - 46*s, 26*s, NAVY, F_BLACK, shadow=False)
def ic_head(cr, cx, cy, s):
    rgba(cr, WHITE); cr.set_line_width(14*s)
    cr.arc(cx, cy, 64*s, math.pi * 1.05, math.pi * 1.95); cr.stroke()
    rrect(cr, cx - 82*s, cy - 10*s, 34*s, 66*s, 12*s); cr.fill()
    rrect(cr, cx + 48*s, cy - 10*s, 34*s, 66*s, 12*s); cr.fill()
    cr.set_line_width(8*s); cr.move_to(cx + 64*s, cy + 56*s); cr.curve_to(cx + 60*s, cy + 90*s, cx + 30*s, cy + 90*s, cx + 6*s, cy + 88*s); cr.stroke()
    rgba(cr, RED); rrect(cr, cx - 16*s, cy + 76*s, 32*s, 22*s, 10*s); cr.fill()

ICONS = [(ic_med, 'SALUD', None, 27.04, 250, 860), (ic_book, 'EDUCACIÓN', 'BILINGÜE', 27.76, 540, 860), (ic_gov, 'GOBIERNO', 'LOCAL', 28.88, 830, 860),
         (ic_bank, 'BANCOS', None, 30.02, 395, 1170), (ic_head, 'SERVICIO AL', 'CLIENTE', 30.48, 685, 1170)]

def scene4(cr, t):
    hp = eob(pr(t, 25.6, 25.95))
    if t < 32.2:
        out = ei(pr(t, 31.9, 32.2))
        cr.save(); cr.translate(-900 * out, 0)
        cr.save(); scale_at(cr, 540, 610, max(hp, .001))
        w1 = tw(cr, '¿DÓNDE SE PAGA ', 72); w2 = tw(cr, 'MÁS?', 72)
        x0 = 540 - (w1 + w2) / 2
        text(cr, '¿DÓNDE SE PAGA ', x0, 610, 72, WHITE, F_BLACK, 'l'); text(cr, 'MÁS?', x0 + w1, 610, 72, RED, F_BLACK, 'l')
        cr.restore()
        last = max([i for i, ic in enumerate(ICONS) if t >= ic[3]], default=-1)
        for i, (fn, l1, l2, t0, cx, cy) in enumerate(ICONS):
            p = eob(pr(t, t0 - 0.05, t0 + 0.3), 2.2)
            if p <= 0: continue
            cy2 = cy + 8 * math.sin(t * 2.4 + i)
            cr.save(); scale_at(cr, cx, cy2, p * 1.03)
            rrect(cr, cx - 128, cy2 - 135, 256, 280, 30)
            rgba(cr, NAVY2, 0.95); cr.fill_preserve()
            rgba(cr, RED if i == last else GRAYD); cr.set_line_width(6 if i == last else 3); cr.stroke()
            fn(cr, cx, cy2 - 35, 0.95)
            if l2:
                text(cr, l1, cx, cy2 + 70, 30, WHITE, F_BLACK, maxw=220); text(cr, l2, cx, cy2 + 108, 30, WHITE, F_BLACK, maxw=220)
            else:
                text(cr, l1, cx, cy2 + 88, 34, WHITE, F_BLACK, maxw=220)
            cr.restore()
        cr.restore()
    else:
        inn = eo(pr(t, 32.0, 32.35))
        cr.save(); cr.translate(900 * (1 - inn), 0)
        # card
        rrect(cr, 90, 560, 900, 900, 40); rgba(cr, NAVY2, 0.92); cr.fill_preserve(); rgba(cr, GRAYD); cr.set_line_width(3); cr.stroke()
        rgba(cr, RED); rrect(cr, 90, 560, 900, 18, 9); cr.fill()
        mv = eio(pr(t, 34.74, 35.2))
        # coin icon
        cp = eob(pr(t, 32.3, 32.65))
        coy = lerp(760, 690, mv)
        cr.save(); scale_at(cr, 540, coy, max(cp, .001) * lerp(1, 0.7, mv), 0.2 * math.sin(t * 3))
        cr.arc(540, coy, 95, 0, 2*math.pi); rgba(cr, GREEN); cr.fill()
        cr.arc(540, coy, 75, 0, 2*math.pi); rgba(cr, (0.06, 0.45, 0.22)); cr.set_line_width(8); cr.stroke()
        text(cr, '+$', 540, coy, 84, WHITE, F_BLACK, shadow=False)
        cr.restore()
        # spanish line
        sy = lerp(1000, 1290, mv)
        ws = [('PAGO', 33.14), ('EXTRA', 33.38), ('POR', 33.68), ('IDIOMA', 33.9)]
        line1 = 'PAGO EXTRA'; line2 = 'POR IDIOMA'
        a1 = eob(pr(t, 33.1, 33.4)); a2 = eob(pr(t, 33.65, 33.95))
        sz = lerp(96, 64, mv)
        cr.save(); scale_at(cr, 540, sy, max(a1, .001)); text(cr, line1, 540, sy, sz, RED, F_BLACK); cr.restore()
        cr.save(); scale_at(cr, 540, sy + sz * 1.15, max(a2, .001)); text(cr, line2, 540, sy + sz * 1.15, sz, RED, F_BLACK); cr.restore()
        # english
        if t >= 34.74:
            text(cr, 'EN INGLÉS', 540, 820, 34, GRAY, F_XB, a=eo(pr(t, 34.8, 35.1)))
            full = 'LANGUAGE DIFFERENTIAL PAY'
            n = int(len(full) * pr(t, 35.76, 37.2))
            l1 = full[:min(n, 8)]; l2 = full[9:n] if n > 9 else ''
            text(cr, l1, 540, 925, 82, WHITE, F_BLACK)
            text(cr, l2, 540, 1025, 82, WHITE, F_BLACK, maxw=820)
            if (t * 3) % 1 < 0.5 and n < len(full):
                cx = 540 + tw(cr, l2 if n > 9 else l1, 82) / 2 + 12
                rgba(cr, RED); cr.rectangle(cx, (1025 if n > 9 else 925) - 40, 10, 80); cr.fill()
            ep = eob(pr(t, 35.4, 35.7))
            cr.save(); scale_at(cr, 540, 1150, max(ep, .001)); text(cr, '=', 540, 1150, 110, RED, F_BLACK); cr.restore()
        cr.restore()

sfx('whoosh', 25.4, 0.6); sfx('pop', 25.6, 0.5)
for ic in ICONS: sfx('pop', ic[3], 0.6)
sfx('whoosh', 31.95, 0.5); sfx('register', 32.3, 0.55); sfx('pop', 33.14, 0.4); sfx('pop', 33.68, 0.4); sfx('whoosh', 34.74, 0.4)
for k in range(0, 25, 2): sfx('tick', 35.76 + k * 1.44 / 25, 0.25)
sfx('pop', 35.4, 0.5)

# ================= SCENE 5: mistake (37.54 - 45.94) =================
def eye(cr, cx, cy, s, t):
    bl = 1.0
    for tb in (39.2, 41.0):
        if tb < t < tb + 0.16: bl = abs(math.cos(math.pi * (t - tb) / 0.16))
    cr.save(); cr.translate(cx, cy); cr.scale(s, s * max(bl, 0.08))
    cr.move_to(-240, 0); cr.curve_to(-120, -170, 120, -170, 240, 0); cr.curve_to(120, 170, -120, 170, -240, 0); cr.close_path()
    rgba(cr, WHITE); cr.fill_preserve(); rgba(cr, RED); cr.set_line_width(14); cr.stroke()
    lx = 30 * math.sin(t * 1.7)
    cr.arc(lx, 0, 95, 0, 2*math.pi); rgba(cr, RED); cr.fill()
    cr.arc(lx, 0, 46, 0, 2*math.pi); rgba(cr, NAVY); cr.fill()
    cr.arc(lx + 28, -30, 18, 0, 2*math.pi); rgba(cr, WHITE); cr.fill()
    cr.restore()

def gift(cr, cx, cy, s, rot):
    cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(s, s)
    rgba(cr, BLACK, 0.3); cr.rectangle(-150 + 10, -60 + 16, 300, 230); cr.fill()
    rgba(cr, RED); cr.rectangle(-150, -60, 300, 230); cr.fill()
    rgba(cr, (0.75, 0.12, 0.12)); cr.rectangle(-170, -120, 340, 80); cr.fill()
    rgba(cr, WHITE); cr.rectangle(-22, -120, 44, 290); cr.fill(); cr.rectangle(-170, -92, 340, 26); cr.fill()
    cr.set_line_width(20)
    for sg in (-1, 1):
        cr.move_to(0, -122); cr.curve_to(sg * 40, -230, sg * 140, -200, sg * 30, -124); cr.stroke()
    # tag
    cr.move_to(110, -40); cr.line_to(190, 40); rgba(cr, WHITE); cr.set_line_width(4); cr.stroke()
    cr.save(); cr.translate(190, 60); cr.rotate(-0.12)
    rrect(cr, -10, -10, 300, 84, 14); rgba(cr, WHITE); cr.fill()
    text(cr, 'TU ESPAÑOL', 140, 32, 44, NAVY, F_BLACK, shadow=False)
    cr.restore()
    cr.restore()

def scene5(cr, t):
    # eye phase
    if t < 38.9:
        p = eob(pr(t, 37.7, 38.0), 2.5)
        out = ei(pr(t, 38.55, 38.9))
        cr.save(); cr.translate(0, -700 * out)
        if t < 37.78:
            text(cr, 'PERO…', 540, 960, 110, WHITE, F_BLACK, a=eo(pr(t, 37.5, 37.7)))
        else:
            eye(cr, 540, 860, max(p, .001), t)
            cr.save(); scale_at(cr, 540, 1150, max(p, .001), -0.05)
            text(cr, '¡OJO!', 540, 1150, 170, RED, F_BLACK)
            cr.restore()
        cr.restore()
    # chips
    if 38.6 <= t < 44.2:
        out = ei(pr(t, 43.85, 44.15))
        cr.save(); cr.translate(-900 * out, 0)
        items = [('EN TU TRABAJO…', 38.75, WHITE), ('TE PIDEN TRADUCIR', 39.8, WHITE), ('ATENDER CLIENTES', 40.55, WHITE), ('EN ESPAÑOL', 41.3, RED)]
        for i, (lab, t0, col) in enumerate(items):
            p = eo(pr(t, t0, t0 + 0.3))
            if p <= 0: continue
            y = 660 + i * 125
            x = 120 + (1 - p) * 500
            rrect(cr, x, y - 50, 840, 100, 22); rgba(cr, NAVY2, 0.95 * p); cr.fill_preserve(); rgba(cr, GRAYD, p); cr.set_line_width(3); cr.stroke()
            cr.arc(x + 55, y, 26, 0, 2*math.pi); rgba(cr, col, p); cr.fill()
            text(cr, lab, x + 100, y, 50, col, F_BLACK, 'l', a=p, maxw=700)
        # $0 stamp
        sp = pr(t, 42.5, 42.75)
        if sp > 0:
            s = lerp(2.2, 1.0, eo(sp))
            shake = 10 * math.sin(t * 60) * (1 - pr(t, 42.75, 43.1))
            cr.save(); scale_at(cr, 540 + shake, 1290, s, -0.12)
            rrect(cr, 540 - 300, 1290 - 110, 600, 220, 26); rgba(cr, RED, sp); cr.set_line_width(14); cr.stroke()
            text(cr, 'SIN PAGO EXTRA', 540, 1235, 58, RED, F_BLACK, a=sp)
            text(cr, '$0', 540, 1335, 96, WHITE, F_BLACK, a=sp)
            cr.move_to(470, 1380); cr.line_to(610, 1290); rgba(cr, RED, sp); cr.set_line_width(10); cr.stroke()
            cr.restore()
        cr.restore()
    # gift
    if t >= 43.85:
        p = eob(pr(t, 43.85, 44.2))
        fl = ei(pr(t, 44.5, 45.35))
        gx = lerp(470, 1300, fl); gy = lerp(880, 300, fl) + 10 * math.sin(t * 4) - 260 * math.sin(math.pi * fl) * 0.5
        if fl < 1:
            # trail
            for k in range(1, 6):
                f2 = max(0, fl - k * 0.04)
                if fl > 0:
                    tx = lerp(470, 1300, f2); ty = lerp(880, 300, f2) - 260 * math.sin(math.pi * f2) * 0.5
                    rgba(cr, WHITE, 0.12 * (6 - k) / 6 * (fl > 0.02)); cr.arc(tx, ty, 90 - k * 10, 0, 2*math.pi); cr.fill()
            gift(cr, gx, gy, max(p, .001) * lerp(1, 0.35, fl), lerp(0, 1.1, fl) + 0.05 * math.sin(t * 3))
        ta = eob(pr(t, 44.2, 44.5)); tb = eob(pr(t, 45.0, 45.3))
        pulse = 1 + 0.03 * math.sin(t * 6)
        cr.save(); scale_at(cr, 540, 1210, max(ta, .001) * pulse); text(cr, 'ESTÁS REGALANDO', 540, 1210, 84, RED, F_BLACK, maxw=880); cr.restore()
        cr.save(); scale_at(cr, 540, 1320, max(tb, .001) * pulse); text(cr, 'UNA HABILIDAD', 540, 1320, 84, RED, F_BLACK, maxw=880); cr.restore()

sfx('whoosh', 37.4, 0.6); sfx('flash', 37.78, 0.9)
sfx('whoosh', 38.6, 0.4)
for t0 in (38.75, 39.8, 40.55, 41.3): sfx('pop', t0, 0.5)
sfx('flash', 42.5, 0.6); sfx('pop', 43.9, 0.5); sfx('whoosh', 44.5, 0.8); sfx('pop', 44.2, 0.5)

# ================= SCENE 6: 3 steps (45.94 - 55.42) =================
STEPS = [('1', 'PONLO EN TU CURRÍCULUM', 'COMO HABILIDAD PROFESIONAL', 45.94, 47.06, 47.52),
         ('2', 'PREGUNTA POR EL PAGO EXTRA', '¿TU EMPRESA LO TIENE?', 49.28, 51.52, 50.08),
         ('3', 'BUSCA EMPLEOS BILINGÜES', 'QUE PIDAN ESPAÑOL', 52.52, 54.62, 53.54)]
def scene6(cr, t):
    hp = eob(pr(t, 45.94, 46.3))
    cr.save(); scale_at(cr, 540, 610, max(hp, .001))
    w1 = tw(cr, '3 ', 84); w2 = tw(cr, 'PASOS', 84)
    x0 = 540 - (w1 + w2) / 2
    text(cr, '3 ', x0, 610, 84, RED, F_BLACK, 'l'); text(cr, 'PASOS', x0 + w1, 610, 84, WHITE, F_BLACK, 'l')
    cr.restore()
    active = max([i for i, s in enumerate(STEPS) if t >= s[3]], default=0)
    for i, (num, lab, sub, t0, tc, ts) in enumerate(STEPS):
        p = eo(pr(t, t0, t0 + 0.35))
        if p <= 0: continue
        y = 820 + i * 235
        x = 90 + (1 - p) * 800
        act = (i == active)
        sc = 1.0 + (0.03 if act else 0) * (0.5 + 0.5 * math.sin(t * 4))
        cr.save(); scale_at(cr, 540, y, sc)
        rrect(cr, x, y - 95, 860, 190, 30)
        rgba(cr, NAVY2, 0.95); cr.fill_preserve()
        rgba(cr, RED if act else GRAYD); cr.set_line_width(6 if act else 3); cr.stroke()
        dim = 1.0 if act else 0.55
        cr.arc(x + 85, y, 52, 0, 2*math.pi); rgba(cr, RED); cr.fill()
        text(cr, num, x + 85, y, 64, WHITE, F_BLACK, shadow=False)
        text(cr, lab, x + 160, y - 22, 46, WHITE, F_BLACK, 'l', a=dim, maxw=560)
        text(cr, sub, x + 160, y + 40, 30, GRAY, F_XB, 'l', a=dim * eo(pr(t, ts, ts + 0.3)), maxw=560)
        # check
        cp = eob(pr(t, tc, tc + 0.3), 2.5)
        if cp > 0:
            cx = x + 780;
            cr.save(); scale_at(cr, cx, y, cp)
            cr.arc(cx, y, 40, 0, 2*math.pi); rgba(cr, WHITE); cr.fill()
            cr.move_to(cx - 20, y + 2); cr.line_to(cx - 5, y + 18); cr.line_to(cx + 22, y - 16)
            rgba(cr, RED); cr.set_line_width(11); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
            cr.set_line_cap(cairo.LINE_CAP_BUTT)
            cr.restore()
        cr.restore()

sfx('whoosh', 45.8, 0.6)
for s in STEPS:
    sfx('whoosh', s[3], 0.35); sfx('pop', s[4], 0.75)

# ================= SCENE 7: poll (55.42 - end) =================
def scene7(cr, t):
    p = eob(pr(t, 55.42, 55.8))
    up = eio(pr(t, 58.85, 59.25))
    cy = 880 - 120 * up
    cr.save(); scale_at(cr, 540, cy, max(p, .001) * lerp(1, 0.86, up))
    x, y, w, h = 130, cy - 300, 820, 600
    rgba(cr, BLACK, 0.35); rrect(cr, x + 10, y + 16, w, h, 40); cr.fill()
    rgba(cr, WHITE); rrect(cr, x, y, w, h, 40); cr.fill()
    pill(cr, 'ENCUESTA', 540, y + 70, 30, WHITE, RED, padx=24, pady=12)
    text(cr, '¿TE PAGAN MÁS POR', 540, y + 165, 58, NAVY, F_BLACK, shadow=False, maxw=740)
    text(cr, 'HABLAR ESPAÑOL?', 540, y + 240, 58, NAVY, F_BLACK, shadow=False, maxw=740)
    for i, (lab, tt, col) in enumerate([('SÍ', 58.0, RED), ('NO', 58.44, NAVY)]):
        oy = y + 355 + i * 125
        op = eo(pr(t, 55.9 + i * 0.15, 56.2 + i * 0.15))
        rrect(cr, x + 60, oy - 48, w - 120, 96, 48); rgba(cr, (0.9, 0.92, 0.95), op); cr.fill()
        fp = eo(pr(t, tt, tt + 0.35))
        if fp > 0:
            cr.save(); rrect(cr, x + 60, oy - 48, w - 120, 96, 48); cr.clip()
            rgba(cr, col); cr.rectangle(x + 60, oy - 48, (w - 120) * fp, 96); cr.fill()
            rp = pr(t, tt, tt + 0.5)
            if rp < 1:
                cr.arc(x + 160, oy, 30 + 300 * rp, 0, 2*math.pi); rgba(cr, WHITE, 0.4 * (1 - rp)); cr.fill()
            cr.restore()
        pulse = 1 + 0.08 * math.sin(math.pi * pr(t, tt, tt + 0.3))
        cr.save(); scale_at(cr, 540, oy, pulse)
        text(cr, lab, 540, oy, 54, WHITE if fp > 0.5 else NAVY, F_BLACK, a=op, shadow=False)
        cr.restore()
    cr.restore()
    # comment
    if t >= 58.9:
        lt = t - 58.9
        bp = eob(pr(t, 58.9, 59.2), 2.6)
        by = 1255 - abs(math.sin(lt * 7)) * 40 * math.exp(-lt * 1.5)
        cr.save(); scale_at(cr, 540, by, max(bp, .001))
        rrect(cr, 540 - 100, by - 70, 200, 140, 46); rgba(cr, WHITE); cr.fill()
        cr.move_to(470, by + 60); cr.line_to(450, by + 105); cr.line_to(510, by + 66); cr.close_path(); cr.fill()
        for k in range(3):
            rgba(cr, RED); cr.arc(495 + k * 45, by, 15, 0, 2*math.pi); cr.fill()
        cr.restore()
        ta = eo(pr(t, 59.0, 59.3))
        text(cr, 'TE LEO EN LOS COMENTARIOS', 540, 1405, 52, WHITE, F_BLACK, a=ta, maxw=860)
        ay = 1475 + 14 * math.sin(t * 8)
        if ta > 0:
            rgba(cr, RED, ta); cr.move_to(540 - 34, ay); cr.line_to(540 + 34, ay); cr.line_to(540, ay + 40); cr.close_path(); cr.fill()
            cr.rectangle(540 - 11, ay - 30, 22, 32); cr.fill()

sfx('whoosh', 55.3, 0.6); sfx('pop', 55.5, 0.5); sfx('pop', 58.0, 0.7); sfx('pop', 58.44, 0.7); sfx('pop', 58.92, 0.8)

# ================= timeline / camera / transitions =================
SCENES = [(0.0, scene1), (4.16, scene2), (14.12, scene3), (25.54, scene4), (37.54, scene5), (45.94, scene6), (55.42, scene7)]
CUTS = [4.16, 14.12, 25.54, 37.54, 45.94, 55.42]
PUNCH = [(2.62, 0.06), (7.5, 0.04), (9.95, 0.04), (13.32, 0.04), (18.72, 0.06), (24.06, 0.06), (37.78, 0.07), (42.6, 0.05), (44.2, 0.04), (47.06, 0.03), (51.52, 0.03), (54.62, 0.03), (58.92, 0.04)]

def camera(t):
    si = max(i for i, s in enumerate(SCENES) if t >= s[0])
    s0 = SCENES[si][0]; s1 = SCENES[si + 1][0] if si + 1 < len(SCENES) else T_END
    p = (t - s0) / (s1 - s0)
    z = 1.0 + 0.06 * eio(p)
    for tp, a in PUNCH:
        if tp <= t < tp + 0.6:
            q = (t - tp) / 0.6; z += a * math.sin(math.pi * min(1, q * 2.2)) * (1 - q) * 1.4
    dx = 18 * math.sin(t * 0.55 + si) ; dy = 14 * math.sin(t * 0.42 + 2 * si)
    whip = 0
    for b in CUTS:
        if b - 0.14 <= t < b: whip = -380 * ei((t - (b - 0.14)) / 0.14)
        elif b <= t < b + 0.22: whip = 380 * (1 - eo((t - b) / 0.22))
    return z, dx + whip, dy, si

def transitions(cr, t):
    for b in CUTS:
        if b - 0.18 <= t < b + 0.2:
            p = (t - (b - 0.18)) / 0.38
            cx = 1080 + 800 - 2760 * p
            for off, wdt, col, a in [(0, 560, RED, 0.95), (330, 60, WHITE, 0.9)]:
                x = cx + off
                cr.move_to(x - wdt/2 + 350, -50); cr.line_to(x + wdt/2 + 350, -50); cr.line_to(x + wdt/2 - 350, H + 50); cr.line_to(x - wdt/2 - 350, H + 50); cr.close_path()
                rgba(cr, col, a); cr.fill()
            fa = max(0, 1 - abs(t - b) / 0.12)
            if fa > 0: rgba(cr, WHITE, 0.35 * fa); cr.paint()
    # red flash at "ojo"
    if 37.78 <= t < 38.3:
        rgba(cr, RED, 0.85 * (1 - eo(pr(t, 37.78, 38.3)))); cr.paint()
    if 42.5 <= t < 42.8:
        rgba(cr, RED, 0.45 * (1 - eo(pr(t, 42.5, 42.8)))); cr.paint()

def frame(fi):
    t = fi / FPS
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    z, dx, dy, si = camera(t)
    cr.save()
    cr.translate(540 + dx, 1000 + dy); cr.scale(z, z); cr.translate(-540, -1000)
    background(cr, t)
    SCENES[si][1](cr, t)
    cr.restore()
    cr.set_source_surface(VIG, 0, 0); cr.paint()
    ns = NOISE[fi % len(NOISE)][0]
    cr.save(); cr.scale(2, 2); cr.set_source_surface(ns, 0, 0); cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    transitions(cr, t)
    subtitles(cr, t)
    surf.flush()
    return bytes(surf.get_data())

if __name__ == '__main__':
    mode = sys.argv[2] if len(sys.argv) > 2 else 'video'
    if mode == 'sfx':
        json.dump(SFX, open(os.path.join(WD, 'sfx.json'), 'w')); print(len(SFX), 'sfx')
    elif mode == 'stills':
        for tt in [float(x) for x in sys.argv[3].split(',')]:
            fi = int(round(tt * FPS))
            data = frame(fi)
            s = cairo.ImageSurface.create_for_data(bytearray(data), cairo.FORMAT_ARGB32, W, H)
            s.write_to_png(os.path.join(WD, f'still_{tt:05.2f}.png'))
    else:
        from multiprocessing import Pool
        out = sys.stdout.buffer
        with Pool(4) as pool:
            for i, d in enumerate(pool.imap(frame, range(NF), chunksize=4)):
                out.write(d)
                if i % 150 == 0: print('frame', i, file=sys.stderr, flush=True)
