"""Capital Curioso · Serie del Caribe 2027 — render 2D motion graphics (Python + cairo + OpenCV)."""
import math, json, os, sys, re, subprocess
import numpy as np, cairo, cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from geo import Y, wrap

W = geo.W
FW, FH, FPS = 1080, 1920, 30
END = 66.35  # fin de la parte animada (luego va el cierre)

NAVY = (11 / 255, 31 / 255, 58 / 255)
RED = (214 / 255, 40 / 255, 40 / 255)
WHITE = (1, 1, 1)
GRAYB = (143 / 255, 163 / 255, 191 / 255)   # gris azulado
F_BLACK = 'Inter Display Black'
F_XB = 'Inter ExtraBold'
F_SB = 'Inter SemiBold'


# ============================================================ utilidades
def clamp01(x): return max(0.0, min(1.0, x))
def P(t, a, b): return clamp01((t - a) / (b - a)) if b > a else float(t >= a)
def eio(x): x = clamp01(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp01(x); return x ** 3
def eback(x):
    x = clamp01(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def fade(t, a, b, fi=.25, fo=.25):
    """visible de a a b con fundido de entrada y salida."""
    return clamp01((t - a) / fi) * clamp01((b - t) / fo) if fo > 0 else clamp01((t - a) / fi) * (t < b)


# ============================================================ tiempos (de Whisper)
FREEZES = [(5.66, 0.42), (20.70, 0.45), (47.52, 0.48)]
WIPES = [33.50, 48.50, 55.30]


def tau(t):
    for tf, d in FREEZES:
        if tf <= t < tf + d:
            return tf
    return t


def in_freeze(t):
    for tf, d in FREEZES:
        if tf <= t < tf + d:
            return tf, d
    return None


# ============================================================ geografía en memoria
class GeoData:
    def __init__(self):
        sel = {'KOR', 'VEN', 'MEX', 'DOM', 'PRI', 'CUB', 'USA', 'HTI', 'JAM', 'COL'}
        self.c = {}
        for rec, rings, _ in geo.read_shapes('ne_10m_admin_0_countries', lambda r: r['ADM0_A3'] in sel):
            self.c[rec['ADM0_A3']] = self._prep(rings, min_pts=4)
        self.a1 = {}
        for rec, rings, _ in geo.read_shapes('ne_10m_admin_1_states_provinces',
                                              lambda r: r['name'] in ('Jalisco', 'Florida', 'Sonora') and r['admin'] in ('Mexico', 'United States of America')):
            self.a1[rec['name']] = self._prep(rings, min_pts=4)

    @staticmethod
    def _prep(rings, min_pts=4):
        out = []
        for r in rings:
            if len(r) < min_pts:
                continue
            x = wrap(r[:, 0]); y = Y(r[:, 1])
            out.append(np.stack([x, y], 1))
        return out


# ============================================================ cámara
class Cam:
    def __init__(self, x, y, s):
        self.x, self.y, self.s = x, y, s

    def uv(self, lon, lat):
        x = wrap(lon) if np.ndim(lon) == 0 else lon
        return 540 + (float(wrap(lon)) - self.x) * self.s, 960 - (float(Y(lat)) - self.y) * self.s

    def uvxy(self, x, y):
        return 540 + (x - self.x) * self.s, 960 - (y - self.y) * self.s


def focus(lon, lat, s, u0=540, v0=960):
    x = float(wrap(lon)); y = float(Y(lat))
    return (x - (u0 - 540) / s, y - (960 - v0) / s, math.log(s))


def interp_state(a, b, u, bump=0.0):
    ls = lerp(a[2], b[2], u) - bump * 4 * u * (1 - u)
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), ls)


# --- ruta gran círculo Seúl → Hermosillo
def great_circle(p1, p2, n=400):
    la1, lo1 = map(math.radians, p1); la2, lo2 = map(math.radians, p2)
    v1 = np.array([math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1)])
    v2 = np.array([math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2)])
    om = math.acos(np.clip(v1 @ v2, -1, 1))
    ts = np.linspace(0, 1, n)
    pts = [(math.sin((1 - t) * om) * v1 + math.sin(t * om) * v2) / math.sin(om) for t in ts]
    lat = np.degrees([math.asin(p[2]) for p in pts])
    lon = np.degrees([math.atan2(p[1], p[0]) for p in pts])
    return np.stack([wrap(lon), Y(lat)], 1)


SEOUL = (37.5665, 126.978)
HMO = (29.0729, -110.9559)
GDL = (20.6597, -103.3496)
CCS = (10.4806, -66.9036)
MIA = (25.7617, -80.1918)
ROUTE = great_circle(SEOUL, HMO)
ROUTE_LEN = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ROUTE, axis=0).T))])
ROUTE_LEN /= ROUTE_LEN[-1]


def route_point(p):
    i = np.searchsorted(ROUTE_LEN, p)
    i = min(max(i, 1), len(ROUTE) - 1)
    a, b = ROUTE_LEN[i - 1], ROUTE_LEN[i]
    u = (p - a) / (b - a + 1e-12)
    return ROUTE[i - 1] * (1 - u) + ROUTE[i] * u


def arc_xy(p1, p2, n=120, lift=0.18):
    """Arco curvo (estético) entre dos puntos lat/lon en coordenadas mercator."""
    x1, y1 = float(wrap(p1[1])), float(Y(p1[0]))
    x2, y2 = float(wrap(p2[1])), float(Y(p2[0]))
    t = np.linspace(0, 1, n)
    dx, dy = x2 - x1, y2 - y1
    nx, ny = -dy, dx
    k = lift * np.sin(np.pi * t)
    return np.stack([x1 + dx * t + nx * k, y1 + dy * t + ny * k], 1)


CCS_GDL = arc_xy(CCS, GDL, lift=-0.22)
HMO_MIA = arc_xy(HMO, MIA, lift=-0.20)

S_CARIB0 = focus(-70.5, 17.0, 26)
S_CARIB1 = focus(-71.5, 17.8, 33)
S_KOREA = focus(127.75, 36.2, 78, 540, 960)
S_KOREA2 = focus(127.75, 36.2, 84, 540, 960)
S_HMO = focus(HMO[1], HMO[0], 58, 540, 820)
S_HMO2 = focus(HMO[1], HMO[0], 66, 540, 820)
S_HMO3 = focus(HMO[1], HMO[0], 72, 560, 800)
S_VE = focus(-66.2, 6.8, 70, 540, 900)
S_VE2 = focus(-66.2, 6.8, 77, 540, 900)
S_WIDE = focus(-85.13, 15.6, 20.6, 500, 860)
S_WIDE2 = focus(-85.13, 15.6, 21.4, 500, 860)
S_TL0 = focus(-75.0, 16.0, 30)
S_TL1 = focus(-66.0, 19.0, 38)
S_HMO_B = focus(HMO[1], HMO[0], 60, 540, 820)
S_HMO_B2 = focus(HMO[1], HMO[0], 64, 540, 820)
S_MIA = focus(MIA[1], MIA[0], 72, 560, 760)
S_MIA2 = focus(MIA[1], MIA[0], 82, 560, 760)
S_POLL0 = focus(-70.0, 18.0, 28)
S_POLL1 = focus(-70.8, 18.6, 36)


def seq(t, keys):
    """keys: [(t, state, bump, ease)] — interpolación por tramos."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, s0, b0, e0), (t1, s1, _, _) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return interp_state(s0, s1, e0(u), b0)
    return keys[-1][1]


lin = lambda u: u
CAM_KEYS = [
    (0.00, S_CARIB0, 0, eio), (5.00, S_CARIB1, math.log(33 / 15), eio), (5.62, S_KOREA, 0, lin),
    (12.88, S_KOREA2, 0, lin),
]


def camera(t):
    if t < 6.10:
        st = seq(t, CAM_KEYS[:3] + [(6.10, focus(127.75, 36.2, 79), 0, lin)])
    elif t < 18.55:
        # ruta: sigue la cabeza del trazo y aterriza en Hermosillo
        p = eio(P(t, 6.15, 9.45))
        head = route_point(min(1.0, p + 0.05))
        s_follow = 30.0
        st_follow = (head[0], head[1], math.log(s_follow))
        st0 = focus(127.75, 36.2, 79)
        if t < 6.85:
            st = interp_state(st0, st_follow, eio(P(t, 6.10, 6.85)))
        elif t < 8.75:
            st = st_follow
        elif t < 9.62:
            st = interp_state(st_follow, S_HMO, eio(P(t, 8.75, 9.62)))
        elif t < 12.88:
            st = interp_state(S_HMO, S_HMO2, P(t, 9.62, 12.88))
        else:
            st = interp_state(S_HMO2, S_HMO3, P(t, 12.88, 18.55))
    elif t < 33.5:
        st = seq(t, [(18.55, S_HMO3, 0.55, eio), (20.55, S_VE, 0, lin), (25.50, S_VE2, 0.0, eio),
                     (26.95, S_WIDE, 0, lin), (29.50, S_WIDE2, 0.0, eio), (30.75, S_VE, 0, lin),
                     (33.50, S_VE2, 0, lin)])
    elif t < 48.5:
        st = interp_state(S_TL0, S_TL1, P(t, 33.5, 48.5))
    elif t < 55.3:
        st = seq(t, [(48.5, S_HMO_B, 0, lin), (50.85, S_HMO_B2, 0.25, eio), (53.10, S_MIA, 0, lin), (55.3, S_MIA2, 0, lin)])
    else:
        st = interp_state(S_POLL0, S_POLL1, P(t, 55.3, END))
    x, y, ls = st
    s = math.exp(ls)
    # mantener la vista dentro de la textura
    half = 960 / s
    y = min(max(y, geo.YMIN + half), geo.YMAX - half)
    return Cam(x, y, s)


# ============================================================ mapa base
class BaseMap:
    def __init__(self):
        self.tiers = []
        for name, lon0, lon1, lat0, lat1, ppd in geo.TIER_DEFS:
            t = geo.Tier(name, lon0, lon1, lat0, lat1, ppd)
            lv = []
            i = 0
            while os.path.exists(f'{geo.TILES}/{name}_{i}.npy'):
                lv.append(np.load(f'{geo.TILES}/{name}_{i}.npy', mmap_mode='r'))
                i += 1
            self.tiers.append((t, lv))

    def render(self, cam, out=None):
        x0 = cam.x - 540 / cam.s; x1 = cam.x + 540 / cam.s
        y0 = cam.y - 960 / cam.s; y1 = cam.y + 960 / cam.s
        best = None
        for t, lv in self.tiers:
            if t.name == 'world':
                continue
            if x0 >= t.lon0 and x1 <= t.lon1 and y0 >= t.ybot and y1 <= t.ytop:
                best = (t, lv)
        if best is None:
            best = self.tiers[0]
        t, lv = best
        # nivel mip
        li = 0
        while li + 1 < len(lv) and t.ppd / 2 ** (li + 1) >= cam.s * 0.95:
            li += 1
        img = lv[li]
        ppd = t.ppd / 2 ** li
        k = ppd / cam.s
        M = np.array([[k, 0, (cam.x - t.lon0) * ppd - 540 * k],
                      [0, k, (t.ytop - cam.y) * ppd - 960 * k]], np.float64)
        return cv2.warpAffine(img, M, (FW, FH), dst=out, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(18, 9, 3, 255))


# ============================================================ texto
def set_font(ctx, font, size):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_w(ctx, s, font, size, tracking=0.0):
    set_font(ctx, font, size)
    return ctx.text_extents(s).x_advance + tracking * size * max(0, len(s) - 1)


def fit_size(ctx, s, font, size, maxw, tracking=0.0):
    w = text_w(ctx, s, font, size, tracking)
    return size if w <= maxw else size * maxw / w


def text(ctx, s, x, y, size, font=F_BLACK, rgb=WHITE, a=1.0, anchor='l', tracking=0.0, shadow=0.55, outline=0.0, scale=1.0):
    """dibuja texto con base en y. anchor l/c/r."""
    if a <= 0.003:
        return 0
    set_font(ctx, font, size)
    w = ctx.text_extents(s).x_advance + tracking * size * max(0, len(s) - 1)
    ctx.save()
    ox = {'l': 0, 'c': -w / 2, 'r': -w}[anchor]
    ctx.translate(x, y)
    if scale != 1.0:
        cy = -size * 0.36
        ctx.translate((ox + w / 2), cy); ctx.scale(scale, scale); ctx.translate(-(ox + w / 2), -cy)

    def path():
        ctx.new_path()
        if tracking == 0:
            ctx.move_to(ox, 0); ctx.text_path(s)
        else:
            xx = ox
            for ch in s:
                ctx.move_to(xx, 0); ctx.text_path(ch)
                xx += ctx.text_extents(ch).x_advance + tracking * size
    if shadow > 0:
        ctx.save(); ctx.translate(0, size * 0.05)
        path(); ctx.set_source_rgba(0, 0, 0.02, shadow * a * 0.6)
        ctx.set_line_width(size * 0.16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve(); ctx.fill()
        ctx.restore()
    if outline > 0:
        path(); ctx.set_source_rgba(*NAVY, a * 0.9); ctx.set_line_width(outline); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    path(); ctx.set_source_rgba(*rgb, a); ctx.fill()
    ctx.restore()
    return w


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def card(ctx, x, y, w, h, a=1.0, accent=True, fill=0.88, r=18, border=True):
    if a <= 0.003:
        return
    # sombra
    for i in range(4):
        rrect(ctx, x - 2 - i * 3, y + 6 - i * 2, w + 4 + i * 6, h + 4 + i * 6, r + i * 3)
        ctx.set_source_rgba(0, 0, 0, 0.08 * a); ctx.fill()
    rrect(ctx, x, y, w, h, r)
    g = cairo.LinearGradient(x, y, x, y + h)
    g.add_color_stop_rgba(0, 0.075, 0.17, 0.30, fill * a)
    g.add_color_stop_rgba(1, *NAVY, fill * a)
    ctx.set_source(g); ctx.fill()
    if border:
        rrect(ctx, x + .75, y + .75, w - 1.5, h - 1.5, r)
        ctx.set_source_rgba(*GRAYB, 0.35 * a); ctx.set_line_width(1.5); ctx.stroke()
    if accent:
        ctx.save(); rrect(ctx, x, y, w, h, r); ctx.clip()
        ctx.rectangle(x, y, 10, h); ctx.set_source_rgba(*RED, a); ctx.fill()
        ctx.restore()


# ============================================================ banderas (vector, hechas a mano)
def _gray(rgb, g):
    l = 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
    l = 0.25 + l * 0.55
    return tuple(c * (1 - g) + l * g for c in rgb)


def star(ctx, cx, cy, R, rot=-math.pi / 2, r_ratio=0.382):
    for i in range(10):
        ang = rot + i * math.pi / 5
        rr = R if i % 2 == 0 else R * r_ratio
        x, y = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.close_path()


def flag(ctx, code, x, y, w, gray=0.0, a=1.0, shadow=True, sweep=None):
    """bandera 3:2 con esquinas redondeadas. sweep: (u) recolorea de izq a der (gris→color)."""
    if a <= 0.003:
        return
    h = w * 2 / 3
    if shadow:
        for i in range(4):
            rrect(ctx, x - i * 2, y + 4 + i * 2, w + i * 4, h + i * 2, w * 0.05 + i)
            ctx.set_source_rgba(0, 0, 0, 0.10 * a); ctx.fill()
    ctx.push_group()
    if sweep is None:
        _flag_body(ctx, code, x, y, w, h, gray)
    else:
        _flag_body(ctx, code, x, y, w, h, 1.0)
        ctx.save(); ctx.rectangle(x - 2, y - 2, (w + 4) * sweep, h + 4); ctx.clip()
        _flag_body(ctx, code, x, y, w, h, 0.0)
        ctx.restore()
    # brillo sutil
    g = cairo.LinearGradient(x, y, x, y + h)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.10); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.12)
    ctx.rectangle(x, y, w, h); ctx.set_source(g); ctx.fill()
    pat = ctx.pop_group()
    ctx.save()
    rrect(ctx, x, y, w, h, w * 0.05); ctx.clip()
    ctx.set_source(pat); ctx.paint_with_alpha(a)
    ctx.restore()
    rrect(ctx, x, y, w, h, w * 0.05)
    ctx.set_source_rgba(1, 1, 1, 0.35 * a); ctx.set_line_width(max(1.2, w * 0.008)); ctx.stroke()


def _flag_body(ctx, code, x, y, w, h, g):
    C = lambda *c: ctx.set_source_rgb(*_gray(c, g))
    if code == 'DO':
        blue, red = (0, 45 / 255, 98 / 255), (206 / 255, 17 / 255, 38 / 255)
        cw = h * 0.16
        C(*blue); ctx.rectangle(x, y, w / 2, h / 2); ctx.fill()
        C(*red); ctx.rectangle(x + w / 2, y, w / 2, h / 2); ctx.fill()
        C(*red); ctx.rectangle(x, y + h / 2, w / 2, h / 2); ctx.fill()
        C(*blue); ctx.rectangle(x + w / 2, y + h / 2, w / 2, h / 2); ctx.fill()
        C(1, 1, 1); ctx.rectangle(x + w / 2 - cw / 2, y, cw, h); ctx.fill(); ctx.rectangle(x, y + h / 2 - cw / 2, w, cw); ctx.fill()
        # escudo simplificado
        sx, sy, s = x + w / 2, y + h / 2, h * 0.13
        C(1, 1, 1); ctx.arc(sx, sy, s * 1.15, 0, 2 * math.pi); ctx.fill()
        C(*blue); ctx.rectangle(sx - s * .55, sy - s * .6, s * .5, s * .55); ctx.fill()
        C(*red); ctx.rectangle(sx + s * .05, sy - s * .6, s * .5, s * .55); ctx.fill()
        C(*red); ctx.rectangle(sx - s * .55, sy + s * .02, s * .5, s * .55); ctx.fill()
        C(*blue); ctx.rectangle(sx + s * .05, sy + s * .02, s * .5, s * .55); ctx.fill()
        C(0.1, 0.5, 0.25); ctx.set_line_width(s * 0.18)
        ctx.arc(sx, sy, s * 1.0, math.pi * 0.15, math.pi * 0.85); ctx.stroke()
    elif code == 'VE':
        C(1, 204 / 255, 0); ctx.rectangle(x, y, w, h / 3 + 1); ctx.fill()
        C(0, 36 / 255, 125 / 255); ctx.rectangle(x, y + h / 3, w, h / 3 + 1); ctx.fill()
        C(207 / 255, 20 / 255, 43 / 255); ctx.rectangle(x, y + 2 * h / 3, w, h / 3); ctx.fill()
        C(1, 1, 1)
        cx, cy, R = x + w / 2, y + h * 0.66, h * 0.30
        for i in range(8):
            ang = math.radians(180 + 20 + i * (140 / 7))
            star(ctx, cx + R * math.cos(ang), cy + R * math.sin(ang), h * 0.045, rot=ang + math.pi / 2 - math.pi)
            ctx.fill()
    elif code == 'MX':
        C(0, 104 / 255, 71 / 255); ctx.rectangle(x, y, w / 3 + 1, h); ctx.fill()
        C(1, 1, 1); ctx.rectangle(x + w / 3, y, w / 3 + 1, h); ctx.fill()
        C(206 / 255, 17 / 255, 38 / 255); ctx.rectangle(x + 2 * w / 3, y, w / 3, h); ctx.fill()
        cx, cy, s = x + w / 2, y + h / 2, h * 0.16
        C(0.45, 0.30, 0.12); ctx.save(); ctx.translate(cx, cy - s * .15); ctx.scale(1, 1.15); ctx.arc(0, 0, s * .62, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        C(0.62, 0.45, 0.18); ctx.arc(cx + s * .35, cy - s * .55, s * .25, 0, 2 * math.pi); ctx.fill()
        C(0, 104 / 255, 71 / 255); ctx.set_line_width(s * 0.16)
        ctx.arc(cx, cy + s * 0.05, s * 0.95, math.pi * 0.2, math.pi * 0.8); ctx.stroke()
        C(0.2, 0.45, 0.65); ctx.rectangle(cx - s * .5, cy + s * .62, s, s * .14); ctx.fill()
    elif code == 'PR':
        red, blue = (237 / 255, 0, 0), (0, 80 / 255, 240 / 255)
        for i in range(5):
            C(*(red if i % 2 == 0 else (1, 1, 1))); ctx.rectangle(x, y + i * h / 5, w, h / 5 + 1); ctx.fill()
        C(*blue); ctx.move_to(x, y); ctx.line_to(x + w * 0.45, y + h / 2); ctx.line_to(x, y + h); ctx.close_path(); ctx.fill()
        C(1, 1, 1); star(ctx, x + w * 0.15, y + h / 2, h * 0.13); ctx.fill()
    elif code == 'KR':
        C(1, 1, 1); ctx.rectangle(x, y, w, h); ctx.fill()
        cx, cy = x + w / 2, y + h / 2
        r = h / 4
        th = math.atan2(h, w)
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(th)
        red, blue = (205 / 255, 46 / 255, 58 / 255), (0, 71 / 255, 160 / 255)
        C(*blue); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.fill()
        C(*red); ctx.arc(0, 0, r, math.pi, 2 * math.pi); ctx.fill()        # mitad superior roja
        C(*red); ctx.arc(-r / 2, 0, r / 2, 0, 2 * math.pi); ctx.fill()
        C(*blue); ctx.arc(r / 2, 0, r / 2, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        # trigramas
        bw, gap = h / 12, h / 24
        L = h / 2
        def trig(ang, pattern):
            ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang)
            d0 = r + r / 2
            for k, solid in enumerate(pattern):
                d = d0 + k * (bw + gap)
                C(0, 0, 0)
                if solid:
                    ctx.rectangle(d, -L / 2, bw, L); ctx.fill()
                else:
                    ctx.rectangle(d, -L / 2, bw, L / 2 - gap / 2); ctx.fill()
                    ctx.rectangle(d, gap / 2, bw, L / 2 - gap / 2); ctx.fill()
            ctx.restore()
        trig(math.pi + th, (1, 1, 1))     # geon (arriba-izq)
        trig(th, (0, 0, 0))               # gon (abajo-der)
        trig(-th, (0, 1, 0))              # gam (arriba-der)
        trig(math.pi - th, (1, 0, 1))     # ri (abajo-izq)


# ============================================================ emoji 👇 (fuente del sistema)
_EMOJI = None
def emoji_surface():
    global _EMOJI
    if _EMOJI is None:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), '👇', font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        a = np.array(im).astype(np.float32)
        al = a[..., 3:4] / 255
        pre = np.concatenate([a[..., 2:3] * al, a[..., 1:2] * al, a[..., 0:1] * al, a[..., 3:4]], 2).astype(np.uint8)
        pre = np.ascontiguousarray(pre)
        s = cairo.ImageSurface.create_for_data(pre, cairo.FORMAT_ARGB32, pre.shape[1], pre.shape[0])
        _EMOJI = (s, pre)
    return _EMOJI[0]


# ============================================================ capas de mapa
def path_xy(ctx, cam, arr):
    u = 540 + (arr[:, 0] - cam.x) * cam.s
    v = 960 - (arr[:, 1] - cam.y) * cam.s
    if u.max() < -50 or u.min() > FW + 50 or v.max() < -50 or v.min() > FH + 50:
        return
    # simplificación por píxel
    if len(u) > 60:
        keep = np.ones(len(u), bool)
        du = np.abs(np.diff(u)) + np.abs(np.diff(v))
        acc = 0.0
        for i in range(1, len(u) - 1):
            acc += du[i - 1]
            if acc < 1.2:
                keep[i] = False
            else:
                acc = 0.0
        u, v = u[keep], v[keep]
    ctx.move_to(u[0], v[0])
    for a, b in zip(u[1:], v[1:]):
        ctx.line_to(a, b)
    ctx.close_path()


def region(ctx, cam, rings, fill=0.0, stroke=0.0, rgb=RED, glow=True, width=3.0):
    if fill <= 0 and stroke <= 0:
        return
    ctx.new_path()
    for r in rings:
        path_xy(ctx, cam, r)
    if fill > 0:
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.set_source_rgba(*rgb, fill); ctx.fill_preserve()
    if stroke > 0:
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        if glow:
            for wd, al in ((width * 6, 0.07), (width * 3.2, 0.14)):
                ctx.set_line_width(wd); ctx.set_source_rgba(*rgb, al * stroke); ctx.stroke_preserve()
        ctx.set_line_width(width); ctx.set_source_rgba(*[min(1, c * 1.15 + 0.08) for c in rgb], stroke); ctx.stroke_preserve()
    ctx.new_path()


def polyline(ctx, cam, arr, p=1.0, rgb=RED, width=5, a=1.0, dash=None, head=True, glow=True):
    if p <= 0 or a <= 0:
        return None
    n = len(arr)
    m = max(2, int(round(n * p)))
    pts = arr[:m].copy()
    # punto final interpolado
    fp = (n - 1) * p
    i = int(fp)
    if i < n - 1:
        pts[-1] = arr[i] * (1 - (fp - i)) + arr[i + 1] * (fp - i)
    u = 540 + (pts[:, 0] - cam.x) * cam.s
    v = 960 - (pts[:, 1] - cam.y) * cam.s
    ctx.new_path()
    ctx.move_to(u[0], v[0])
    for a_, b_ in zip(u[1:], v[1:]):
        ctx.line_to(a_, b_)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if glow:
        for wd, al in ((width * 5, 0.08), (width * 2.6, 0.18)):
            ctx.set_line_width(wd); ctx.set_source_rgba(*rgb, al * a); ctx.stroke_preserve()
    if dash:
        ctx.set_dash(dash)
    ctx.set_line_width(width); ctx.set_source_rgba(*rgb, a); ctx.stroke()
    ctx.set_dash([])
    if head:
        hx, hy = u[-1], v[-1]
        g = cairo.RadialGradient(hx, hy, 0, hx, hy, width * 6)
        g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(0.25, 1, .55, .55, .8 * a); g.add_color_stop_rgba(1, *RED, 0)
        ctx.set_source(g); ctx.arc(hx, hy, width * 6, 0, 2 * math.pi); ctx.fill()
    return u[-1], v[-1]


def pin(ctx, x, y, t0, t, rgb=RED, size=1.0, pulse=True):
    """pin que cae en (x,y) desde t0."""
    p = P(t, t0, t0 + 0.35)
    if p <= 0:
        return
    drop = (1 - eback(p)) * -120 * size
    a = clamp01(p * 3)
    if pulse:
        for k in range(2):
            ph = ((t - t0) * 0.8 + k * 0.5) % 1.0
            ctx.arc(x, y, (14 + ph * 70) * size, 0, 2 * math.pi)
            ctx.set_source_rgba(*rgb, (1 - ph) * 0.55 * a); ctx.set_line_width(3 * size); ctx.stroke()
    ctx.save(); ctx.scale(1, 0.35)
    ctx.arc(x, y / 0.35, 12 * size, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, 0.45 * a); ctx.fill()
    ctx.restore()
    yy = y + drop
    R = 22 * size
    ctx.move_to(x, yy)
    ctx.curve_to(x - R * 0.2, yy - R * 0.9, x - R * 1.05, yy - R * 1.4, x - R * 1.05, yy - R * 2.05)
    ctx.arc(x, yy - R * 2.05, R * 1.05, math.pi, 2 * math.pi)
    ctx.curve_to(x + R * 1.05, yy - R * 1.4, x + R * 0.2, yy - R * 0.9, x, yy)
    ctx.close_path()
    ctx.set_source_rgba(*rgb, a); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.set_line_width(2.5 * size); ctx.stroke()
    ctx.arc(x, yy - R * 2.05, R * 0.42, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()


def city_dot(ctx, x, y, t, a=1.0, rgb=RED, r=9, t0=0):
    if a <= 0:
        return
    for k in range(2):
        ph = ((t - t0) * 0.9 + k * 0.5) % 1.0
        ctx.arc(x, y, r + ph * 55, 0, 2 * math.pi)
        ctx.set_source_rgba(*rgb, (1 - ph) * 0.6 * a); ctx.set_line_width(3); ctx.stroke()
    g = cairo.RadialGradient(x, y, 0, x, y, r * 3)
    g.add_color_stop_rgba(0, *rgb, 0.7 * a); g.add_color_stop_rgba(1, *rgb, 0)
    ctx.set_source(g); ctx.arc(x, y, r * 3, 0, 2 * math.pi); ctx.fill()
    ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source_rgba(*rgb, a); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(3); ctx.stroke()


def label_tag(ctx, x, y, s, a=1.0, size=34, rgb=WHITE, bg=NAVY, anchor='l', font=F_XB):
    if a <= 0:
        return
    w = text_w(ctx, s, font, size, 0.04)
    pad = size * 0.45
    bx = {'l': x, 'c': x - (w + 2 * pad) / 2, 'r': x - w - 2 * pad}[anchor]
    rrect(ctx, bx, y - size * 1.05, w + 2 * pad, size * 1.45, size * 0.3)
    ctx.set_source_rgba(*bg, 0.88 * a); ctx.fill_preserve()
    ctx.set_source_rgba(*GRAYB, 0.4 * a); ctx.set_line_width(1.5); ctx.stroke()
    text(ctx, s, bx + pad, y - size * 0.12, size, font, rgb, a, 'l', tracking=0.04, shadow=0)


def dim(ctx, a):
    if a > 0:
        ctx.rectangle(0, 0, FW, FH); ctx.set_source_rgba(0.01, 0.03, 0.07, a); ctx.fill()


def slam(t, t0, dur=0.16):
    """(escala, alfa) para texto que golpea."""
    p = P(t, t0, t0 + dur)
    return lerp(1.7, 1.0, eout(p)), clamp01(p * 1.6)


# ============================================================ subtítulos
SCRIPT = ("¿La Serie del Caribe es solo del Caribe? ... Pues en 2027 va a jugar Corea del Sur. "
          "Sí, como lo oyes. Un equipo coreano va a estar en Hermosillo, México, del 1 al 7 de febrero, cara a cara con los campeones de "
          "República Dominicana, Venezuela, México y Puerto Rico. Pero eso no es todo... Venezuela vuelve. En 2026 no fue: la serie iba a ser en "
          "Caracas, se mudó a Jalisco, y Venezuela decidió no mandar a su campeón. Ahora su liga confirmó que en 2027 sí estará. "
          "Y aquí se pone bueno... En 2025 ganó República Dominicana, con los Leones del Escogido de Albert Pujols. En 2026, sin Venezuela, "
          "la final fue entre dos equipos mexicanos. O sea... todos llegan con cuentas pendientes. Y hay algo más: después de Hermosillo, "
          "todo indica que la Serie del Caribe se jugará tres años seguidos en Miami. Entonces dime tú... ¿quién se lleva la Serie del Caribe 2027? "
          "¿República Dominicana, Venezuela, México, Puerto Rico... o Corea? Te leo.")


def build_subs():
    words = json.load(open(f'{W}/assets/words.json'))
    toks = [w for w in SCRIPT.replace(' ...', '...').split() if w != '...']
    assert len(toks) == len(words), (len(toks), len(words))
    items = []
    for tk, w in zip(toks, words):
        items.append({'w': tk.upper().replace('...', ''), 's': w['s'], 'e': w['e'], 'brk': tk.endswith('...')})
    # corrige finales: no más largos que el inicio de la siguiente
    for i in range(len(items) - 1):
        items[i]['e'] = min(items[i]['e'], items[i + 1]['s'])
    chunks, cur = [], []
    for it in items:
        cur.append(it)
        txt = ' '.join(x['w'] for x in cur)
        brk = it['brk'] or re.search(r'[.,?:!…]$', it['w']) or len(cur) >= 4 or len(txt) >= 19
        if brk:
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        a = ch[0]['s'] - 0.06
        nxt = chunks[i + 1][0]['s'] - 0.06 if i + 1 < len(chunks) else END + 1
        b = min(nxt, ch[-1]['e'] + 0.7)
        out.append((a, b, ch))
    return out


def draw_subs(ctx, t, subs):
    for a, b, ch in subs:
        if a <= t < b:
            size = 64
            words = [c['w'] for c in ch]
            set_font(ctx, F_BLACK, size)
            sp = ctx.text_extents(' ').x_advance
            ws = [ctx.text_extents(w).x_advance for w in words]
            tot = sum(ws) + sp * (len(ws) - 1)
            if tot > 880:
                size *= 880 / tot; set_font(ctx, F_BLACK, size)
                sp = ctx.text_extents(' ').x_advance; ws = [ctx.text_extents(w).x_advance for w in words]
                tot = sum(ws) + sp * (len(ws) - 1)
            x = 490 - tot / 2
            y = 300
            app = eout(P(t, a, a + 0.12))
            for c, w_, wd in zip(ch, words, ws):
                active = c['s'] - 0.03 <= t < max(c['e'], c['s'] + 0.12)
                # palabra activa: la última que empezó
                sc = 1.0
                col = WHITE
                if active:
                    col = RED
                    sc = 1.0 + 0.10 * (1 - eout(P(t, c['s'] - 0.03, c['s'] + 0.12)))
                yy = y + (1 - app) * 18
                text(ctx, w_, x, yy, size, F_BLACK, col, app, 'l', shadow=0.9, outline=7, scale=sc)
                x += wd + sp
            break


# ============================================================ escenas
G = None


def map_layer(ctx, t, cam):
    """capas vectoriales sobre el mapa, en coordenadas de cámara."""
    g = G
    if t < 6.10:
        # Caribe: siluetas de los países de la serie
        a = 1 - P(t, 4.9, 5.2)
        for k in ('DOM', 'PRI', 'VEN', 'MEX', 'CUB'):
            region(ctx, cam, g.c[k], fill=0.0, stroke=0.55 * a, rgb=(0.85, 0.9, 1.0), width=1.6, glow=False)
        # Corea resaltada
        pk = eout(P(t, 5.36, 5.62))
        if pk > 0:
            pulse = 0.08 * math.sin(t * 6)
            region(ctx, cam, g.c['KOR'], fill=0.55 * pk + pulse * pk, stroke=pk, rgb=RED, width=3.5)
    elif t < 18.55:
        region(ctx, cam, g.c['KOR'], fill=0.45 * (1 - P(t, 6.1, 7.0)) + 0.0, stroke=1 - 0.6 * P(t, 6.1, 7.0), rgb=RED, width=3)
        p = eio(P(t, 6.15, 9.45))
        a = 1 - 0.6 * P(t, 12.6, 13.2)
        # ruta punteada de fondo + trazo rojo
        polyline(ctx, cam, ROUTE, 1.0, rgb=GRAYB, width=2, a=0.35 * clamp01((t - 6.1) * 3) * a, dash=[6, 10], head=False, glow=False)
        polyline(ctx, cam, ROUTE, p, rgb=RED, width=6, a=a, head=p < 0.999)
        # origen Seúl
        sx, sy = cam.uv(SEOUL[1], SEOUL[0])
        city_dot(ctx, sx, sy, t, a=clamp01((t - 6.1) * 4) * (1 - P(t, 9.5, 10)), r=8)
        hx, hy = cam.uv(HMO[1], HMO[0])
        region(ctx, cam, g.a1['Sonora'], fill=0.22 * P(t, 9.55, 10.0) * a, stroke=0.7 * P(t, 9.55, 10.0) * a, rgb=RED, width=2.2)
        pin(ctx, hx, hy, 9.50, t, size=1.25)
    elif t < 33.5:
        pv = eout(P(t, 20.45, 20.70))
        pulse = 0.06 * math.sin(t * 5)
        region(ctx, cam, g.c['VEN'], fill=(0.55 + pulse) * pv, stroke=pv, rgb=RED, width=3.5)
        cx, cy = cam.uv(CCS[1], CCS[0])
        gx, gy = cam.uv(GDL[1], GDL[0])
        aw = fade(t, 25.2, 29.9, 0.25, 0.4)
        pin(ctx, cx, cy, 25.20, t, size=1.0) if t < 29.9 else None
        if aw > 0:
            lp = eio(P(t, 25.80, 26.85))
            polyline(ctx, cam, CCS_GDL, 1.0, rgb=GRAYB, width=2, a=0.4 * aw, dash=[6, 10], head=False, glow=False)
            end = polyline(ctx, cam, CCS_GDL, lp, rgb=RED, width=6, a=aw, head=lp < 0.999)
            ja = P(t, 26.5, 26.9) * aw
            region(ctx, cam, g.a1['Jalisco'], fill=0.5 * ja, stroke=ja, rgb=RED, width=3)
            if ja > 0:
                city_dot(ctx, gx, gy, t, a=ja, r=8, t0=26.5)
            # etiqueta 2026 en el centro de la línea
            mid = CCS_GDL[len(CCS_GDL) // 2]
            mx, my = cam.uvxy(mid[0], mid[1])
            la = P(t, 26.1, 26.4) * aw
            if la > 0:
                text(ctx, '2026', mx, my - 26, 62, F_BLACK, WHITE, la, 'c', shadow=0.9, outline=6)
            label_tag(ctx, cx - 10, cy + 62, 'CARACAS', aw * P(t, 25.3, 25.6), 32, anchor='c')
            label_tag(ctx, gx, gy + 62, 'JALISCO', ja, 32, anchor='c')
    elif t < 48.5:
        pass
    elif t < 55.3:
        hx, hy = cam.uv(HMO[1], HMO[0])
        mx, my = cam.uv(MIA[1], MIA[0])
        pin(ctx, hx, hy, 48.70, t, size=1.1)
        label_tag(ctx, hx, hy + 60, 'HERMOSILLO 2027', P(t, 49.0, 49.3), 32, anchor='c')
        ap = eio(P(t, 50.85, 53.0))
        polyline(ctx, cam, HMO_MIA, ap, rgb=RED, width=5, a=1.0, dash=[18, 12], head=ap < 0.999)
        fa = P(t, 52.7, 53.2)
        boost = 1 + 0.6 * math.exp(-max(0, t - 54.72) * 3) * (t >= 54.72)
        region(ctx, cam, g.a1['Florida'], fill=0.35 * fa * min(boost, 1.5), stroke=fa, rgb=RED, width=3)
        if fa > 0:
            city_dot(ctx, mx, my, t, a=fa, r=11 * boost, t0=52.7)
            label_tag(ctx, mx, my + 70, 'MIAMI', fa, 44, anchor='c', font=F_BLACK)


def ui_layer(ctx, t, rt):
    """capa de interfaz. t = tiempo de escena (congelable), rt = tiempo real."""
    # ---------------- ESCENA 1: gancho
    if t < 6.10:
        sc, al = slam(t, 0.10, 0.2)
        out = eio(P(t, 4.95, 5.20))
        if out < 1:
            ctx.save()
            ctx.translate(-out * 900, 0)
            dr = 1 + 0.03 * t / 5
            ctx.translate(490, 1150); ctx.scale(dr, dr); ctx.translate(-490, -1150)
            rrect(ctx, 60, 1020, 860, 330, 26); ctx.set_source_rgba(*NAVY, 0.62 * al); ctx.fill()
            text(ctx, '¿SOLO DEL', 490, 1150, fit_size(ctx, '¿SOLO DEL', F_BLACK, 130, 800), F_BLACK, WHITE, al, 'c', scale=sc)
            text(ctx, 'CARIBE?', 490, 1300, fit_size(ctx, 'CARIBE?', F_BLACK, 150, 800), F_BLACK, RED, al, 'c', scale=sc)
            ca = eout(P(t, 3.40, 3.65))
            if ca > 0:
                label_tag(ctx, 490, 1440 + (1 - ca) * 30, 'SERIE DEL CARIBE · 2027', ca, 38, anchor='c')
            ctx.restore()
        # Corea: bandera + nombre
        k = P(t, 5.40, 5.62)
        if k > 0:
            s = eback(k)
            ctx.save(); ctx.translate(820, 830); ctx.scale(s, s); ctx.translate(-820, -830)
            flag(ctx, 'KR', 710, 760, 220)
            ctx.restore()
            sc2, a2 = slam(t, 5.46, 0.18)
            text(ctx, 'COREA DEL SUR', 490, 1380, fit_size(ctx, 'COREA DEL SUR', F_BLACK, 108, 860), F_BLACK, WHITE, a2, 'c', scale=sc2, outline=8)
            text(ctx, 'SERIE DEL CARIBE 2027', 490, 1450, 40, F_XB, RED, a2, 'c', tracking=0.08, outline=5)
    # ---------------- ESCENA 2: la sede
    elif t < 18.55:
        # distancia
        da = fade(t, 6.5, 9.7, 0.3, 0.3)
        if da > 0:
            p = eio(P(t, 6.15, 9.45))
            km = int(round(10464 * p))
            card(ctx, 160, 1250, 660, 190, da)
            text(ctx, 'COREA DEL SUR → MÉXICO', 200, 1300, 30, F_XB, GRAYB, da, tracking=0.06, shadow=0)
            num = f'{km:,}'.replace(',', '.')
            w = text(ctx, num, 200, 1405, 96, F_BLACK, WHITE, da, shadow=0.4)
            text(ctx, 'KM', 200 + w + 16, 1405, 50, F_BLACK, RED, da, shadow=0)
        # tarjeta Hermosillo
        ha = fade(t, 9.70, 12.95, 0.25, 0.3)
        if ha > 0:
            s = lerp(0.92, 1.0, eback(P(t, 9.70, 10.0))) + 0.02 * P(t, 10, 12.9)
            ctx.save(); ctx.translate(490, 1300); ctx.scale(s, s); ctx.translate(-490, -1300)
            card(ctx, 70, 1150, 840, 290, ha)
            text(ctx, 'SEDE 2027', 110, 1205, 30, F_XB, RED, ha, tracking=0.1, shadow=0)
            da2 = eout(P(t, 11.10, 11.45)) * ha
            hw = text(ctx, 'HERMOSILLO', 110, 1300, 92, F_BLACK, WHITE, ha, shadow=0.3)
            text(ctx, ' ·', 110 + hw, 1300, 92, F_BLACK, RED, da2, shadow=0)
            # icono calendario
            cx0, cy0 = 112, 1338
            rrect(ctx, cx0, cy0, 62, 62, 10); ctx.set_source_rgba(1, 1, 1, da2); ctx.fill()
            ctx.rectangle(cx0, cy0, 62, 18); ctx.set_source_rgba(*RED, da2); ctx.fill()
            text(ctx, '7', cx0 + 31, cy0 + 56, 34, F_BLACK, NAVY, da2, 'c', shadow=0)
            text(ctx, '1 AL 7 DE FEBRERO 2027', 192, 1390, fit_size(ctx, '1 AL 7 DE FEBRERO 2027', F_BLACK, 56, 690), F_BLACK, WHITE, da2, shadow=0.3)
            ctx.restore()
        # formación de banderas
        if t >= 12.6:
            dim(ctx, 0.62 * P(t, 12.6, 13.1))
            zz = 1 + 0.035 * P(t, 12.9, 18.55)
            ctx.save(); ctx.translate(490, 960); ctx.scale(zz, zz); ctx.translate(-490, -960)
            hd = P(t, 12.9, 13.2)
            text(ctx, 'CARA A CARA', 490, 470, 44, F_BLACK, GRAYB, hd, 'c', tracking=0.14, shadow=0.4)
            cxm, cym = 490, 880
            spots = [('DO', 'REP. DOMINICANA', 14.72, -235, -265), ('VE', 'VENEZUELA', 15.92, 235, -265),
                     ('MX', 'MÉXICO', 16.84, -235, 225), ('PR', 'PUERTO RICO', 17.86, 235, 225)]
            # líneas al centro
            for code, name, t0, dx, dy in spots:
                la = P(t, t0, t0 + 0.3)
                if la > 0:
                    ctx.move_to(cxm, cym); ctx.line_to(cxm + dx * eout(la), cym + dy * eout(la))
                    ctx.set_source_rgba(*RED, 0.7); ctx.set_line_width(3); ctx.set_dash([10, 8]); ctx.stroke(); ctx.set_dash([])
            for code, name, t0, dx, dy in spots:
                k = P(t, t0, t0 + 0.28)
                if k <= 0:
                    continue
                s = eback(k)
                fw = 230
                fx, fy = cxm + dx - fw / 2, cym + dy - fw / 3
                ctx.save(); ctx.translate(cxm + dx, cym + dy); ctx.scale(s, s); ctx.translate(-(cxm + dx), -(cym + dy))
                flag(ctx, code, fx, fy, fw)
                text(ctx, name, cxm + dx, fy + fw * 2 / 3 + 50, fit_size(ctx, name, F_BLACK, 36, 300), F_BLACK, WHITE, 1, 'c', outline=5)
                text(ctx, 'CAMPEÓN', cxm + dx, fy + fw * 2 / 3 + 88, 24, F_XB, GRAYB, 1, 'c', tracking=0.14, shadow=0.5)
                ctx.restore()
            # Corea al centro
            k = P(t, 12.95, 13.25)
            if k > 0:
                s = eback(k) * (1 + 0.04 * math.sin(t * 3))
                fw = 270
                ctx.save(); ctx.translate(cxm, cym); ctx.scale(s, s); ctx.translate(-cxm, -cym)
                ctx.arc(cxm, cym, 220, 0, 2 * math.pi)
                gg = cairo.RadialGradient(cxm, cym, 0, cxm, cym, 220)
                gg.add_color_stop_rgba(0, *RED, 0.35); gg.add_color_stop_rgba(1, *RED, 0)
                ctx.set_source(gg); ctx.fill()
                flag(ctx, 'KR', cxm - fw / 2, cym - fw / 3, fw)
                text(ctx, 'COREA DEL SUR', cxm, cym + fw / 3 + 54, 40, F_BLACK, WHITE, 1, 'c', outline=6)
                text(ctx, 'INVITADO', cxm, cym + fw / 3 + 92, 24, F_XB, RED, 1, 'c', tracking=0.16, shadow=0.5)
                ctx.restore()
            ctx.restore()
            # contador de países
            n = 0
            for tt in (12.95, 14.72, 15.92, 16.84, 17.86):
                if t >= tt:
                    n += 1
            if n:
                last = max(tt for tt in (12.95, 14.72, 15.92, 16.84, 17.86) if t >= tt)
                bump = 1 + 0.25 * (1 - eout(P(t, last, last + 0.25)))
                fin = P(t, 18.0, 18.3)
                cw = 520
                card(ctx, 490 - cw / 2, 1335, cw, 150, P(t, 12.95, 13.25), accent=False, fill=0.9)
                w1 = text_w(ctx, str(n), F_BLACK, 120)
                lab = ' PAÍS' if n == 1 else ' PAÍSES'
                w2 = text_w(ctx, lab, F_BLACK, 64)
                x0 = 490 - (w1 + w2) / 2
                text(ctx, str(n), x0 + w1 / 2, 1455, 120, F_BLACK, RED if fin > 0 else WHITE, 1, 'c', scale=bump)
                text(ctx, lab, x0 + w1, 1440, 64, F_BLACK, WHITE, 1, 'l')
    # ---------------- ESCENA 3: Venezuela vuelve
    elif t < 33.5:
        sc, al = slam(t, 20.52, 0.18)
        va = al * (1 - P(t, 21.9, 22.2))
        if va > 0:
            rrect(ctx, 70, 1150, 840, 300, 26); ctx.set_source_rgba(*NAVY, 0.7 * va); ctx.fill()
            text(ctx, 'VENEZUELA', 490, 1280, fit_size(ctx, 'VENEZUELA', F_BLACK, 140, 800), F_BLACK, WHITE, va, 'c', scale=sc)
            text(ctx, 'VUELVE', 490, 1410, 140, F_BLACK, RED, va, 'c', scale=sc)
        # chip 2026
        ya = fade(t, 22.50, 29.8, 0.2, 0.3)
        if ya > 0:
            s = eback(P(t, 22.50, 22.75))
            ctx.save(); ctx.translate(250, 500); ctx.scale(s, s); ctx.translate(-250, -500)
            card(ctx, 70, 420, 360, 150, ya)
            text(ctx, '2026', 100, 535, 104, F_BLACK, WHITE, ya, shadow=0.3)
            ctx.restore()
            text(ctx, 'NO FUE', 455, 515, 54, F_BLACK, RED, ya * P(t, 23.2, 23.45), outline=6)
        # bandera gris con X — NO PARTICIPÓ
        fa = fade(t, 27.70, 33.6, 0.22, 0.2)
        if fa > 0:
            s = lerp(0.85, 1.0, eback(P(t, 27.70, 27.98)))
            mv = eio(P(t, 29.6, 30.6))
            fcx, fcy = 490, lerp(1270, 1190, mv)
            ctx.save(); ctx.translate(fcx, fcy); ctx.scale(s, s); ctx.translate(-fcx, -fcy)
            fw = 300
            sw = eio(P(t, 31.62, 32.05))
            flag(ctx, 'VE', fcx - fw / 2, fcy - fw / 3, fw, gray=1.0, a=fa, sweep=sw if sw > 0 else None)
            xa = fa * (1 - sw)
            if xa > 0:
                xp = eout(P(t, 27.85, 28.15))
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                for (x1, y1, x2, y2) in ((fcx - 130, fcy - 85, fcx + 130, fcy + 85), (fcx + 130, fcy - 85, fcx - 130, fcy + 85)):
                    ctx.move_to(x1, y1); ctx.line_to(lerp(x1, x2, xp), lerp(y1, y2, xp))
                    ctx.set_source_rgba(*RED, xa); ctx.set_line_width(22); ctx.stroke()
            ctx.restore()
            # sello NO PARTICIPÓ
            sa = fa * (1 - P(t, 31.6, 31.9))
            ps = P(t, 28.30, 28.48)
            if ps > 0 and sa > 0:
                ss = lerp(1.6, 1.0, eout(ps))
                ctx.save(); ctx.translate(490, 1440); ctx.rotate(math.radians(-4)); ctx.scale(ss, ss)
                w = text_w(ctx, 'NO PARTICIPÓ', F_BLACK, 70)
                rrect(ctx, -w / 2 - 26, -70, w + 52, 96, 14)
                ctx.set_source_rgba(*NAVY, 0.85 * sa * clamp01(ps * 2)); ctx.fill_preserve()
                ctx.set_source_rgba(*RED, sa * clamp01(ps * 2)); ctx.set_line_width(6); ctx.stroke()
                text(ctx, 'NO PARTICIPÓ', 0, 0, 70, F_BLACK, RED, sa * clamp01(ps * 2), 'c', shadow=0)
                ctx.restore()
            # 2027: REGRESA
            sc2, a2 = slam(t, 31.95, 0.18)
            if a2 > 0:
                rrect(ctx, 70, 1330, 840, 140, 24); ctx.set_source_rgba(*NAVY, 0.8 * a2); ctx.fill()
                w1 = text_w(ctx, '2027: ', F_BLACK, 104)
                w2 = text_w(ctx, 'REGRESA', F_BLACK, 104)
                sz = fit_size(ctx, '2027: REGRESA', F_BLACK, 104, 800)
                f = sz / 104
                x0 = 490 - (w1 + w2) * f / 2
                ctx.save(); ctx.translate(490, 1440); ctx.scale(sc2, sc2); ctx.translate(-490, -1440)
                text(ctx, '2027: ', x0, 1440, sz, F_BLACK, WHITE, a2)
                text(ctx, 'REGRESA', x0 + w1 * f, 1440, sz, F_BLACK, RED, a2)
                ctx.restore()
    # ---------------- ESCENA 4: últimos campeones
    elif t < 48.5:
        dim(ctx, 0.66)
        zz = 1 + 0.03 * P(t, 33.5, 48.5)
        ctx.save(); ctx.translate(490, 950); ctx.scale(zz, zz); ctx.translate(-490, -950)
        cd = 1 - 0.72 * eio(P(t, 47.30, 47.52))  # se atenúan para el remate
        text(ctx, 'LOS ÚLTIMOS CAMPEONES', 100, 450, 36, F_XB, GRAYB, P(t, 33.6, 34.0) * cd, tracking=0.12, shadow=0.3)
        # línea de tiempo que se dibuja sola
        lp = eio(P(t, 33.65, 34.9))
        X0 = 110
        ctx.move_to(X0, 500); ctx.line_to(X0, 500 + 900 * lp)
        ctx.set_source_rgba(*GRAYB, 0.6 * cd); ctx.set_line_width(5); ctx.stroke()
        lp2 = eio(P(t, 35.28, 35.9)) * (1 - 0) + eio(P(t, 40.70, 41.4))
        ctx.move_to(X0, 500); ctx.line_to(X0, 500 + 470 * min(lp2, 1) + 430 * max(0, lp2 - 1))
        ctx.set_source_rgba(*RED, cd); ctx.set_line_width(6); ctx.stroke()

        def node(y, t0):
            k = P(t, t0, t0 + 0.25)
            if k <= 0:
                ctx.arc(X0, y, 12, 0, 2 * math.pi); ctx.set_source_rgba(*GRAYB, 0.8 * cd * P(t, 33.9, 34.6)); ctx.fill()
                return
            ctx.arc(X0, y, 12 + 10 * eback(k), 0, 2 * math.pi); ctx.set_source_rgba(*RED, cd); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, cd); ctx.set_line_width(4); ctx.stroke()
            ph = ((t - t0) * 0.8) % 1
            ctx.arc(X0, y, 22 + ph * 40, 0, 2 * math.pi); ctx.set_source_rgba(*RED, (1 - ph) * 0.5 * cd); ctx.set_line_width(3); ctx.stroke()

        node(570, 35.28)
        node(1040, 40.70)
        # 2025
        y1 = eout(P(t, 35.62, 35.9))
        text(ctx, '2025:', 160 - (1 - y1) * 40, 600, 100, F_BLACK, WHITE, y1 * cd, shadow=0.4)
        c1 = eout(P(t, 36.88, 37.15))
        if c1 > 0:
            ctx.save(); ctx.translate((1 - c1) * 60, 0)
            card(ctx, 150, 630, 770, 150, c1 * cd)
            flag(ctx, 'DO', 180, 657, 140, a=c1 * cd)
            text(ctx, 'REPÚBLICA', 345, 697, 50, F_BLACK, WHITE, c1 * cd, shadow=0)
            text(ctx, 'DOMINICANA', 345, 752, 50, F_BLACK, WHITE, c1 * cd, shadow=0)
            ctx.restore()
        c2 = eout(P(t, 38.52, 38.8))
        text(ctx, '(Leones del Escogido)', 165, 830, 42, F_XB, GRAYB, c2 * cd, shadow=0.4)
        c3 = eout(P(t, 39.66, 39.95))
        if c3 > 0:
            ctx.save(); ctx.translate((1 - c3) * 60, 0)
            card(ctx, 150, 860, 770, 100, c3 * cd, fill=0.94)
            sz = fit_size(ctx, 'ALBERT PUJOLS · MÁNAGER', F_BLACK, 46, 700)
            w = text(ctx, 'ALBERT PUJOLS · ', 185, 927, sz, F_BLACK, WHITE, c3 * cd, shadow=0)
            text(ctx, 'MÁNAGER', 185 + w, 927, sz, F_BLACK, RED, c3 * cd, shadow=0)
            ctx.restore()
        # 2026
        y2 = eout(P(t, 40.98, 41.25))
        text(ctx, '2026:', 160 - (1 - y2) * 40, 1070, 100, F_BLACK, WHITE, y2 * cd, shadow=0.4)
        c4 = eout(P(t, 42.0, 42.25))
        if c4 > 0:
            ctx.save(); ctx.translate(478, 1045)
            flag(ctx, 'VE', 0, -28, 54, gray=1.0, a=c4 * cd, shadow=False)
            text(ctx, 'SIN VENEZUELA', 68, 8, 34, F_XB, GRAYB, c4 * cd, shadow=0.4)
            ctx.restore()
        c5 = eout(P(t, 43.0, 43.3))
        if c5 > 0:
            ctx.save(); ctx.translate((1 - c5) * 60, 0)
            card(ctx, 150, 1110, 770, 210, c5 * cd)
            flag(ctx, 'MX', 180, 1140, 140, a=c5 * cd)
            text(ctx, 'FINAL ENTRE', 345, 1180, 48, F_BLACK, WHITE, c5 * cd, shadow=0)
            text(ctx, 'DOS EQUIPOS', 345, 1234, 48, F_BLACK, WHITE, c5 * cd, shadow=0)
            text(ctx, 'MEXICANOS', 345, 1288, 48, F_BLACK, RED, c5 * cd, shadow=0)
            # mini MX vs MX
            mv = eout(P(t, 44.0, 44.3)) * c5 * cd
            if mv > 0:
                flag(ctx, 'MX', 180, 1250, 48, a=mv, shadow=False)
                text(ctx, 'VS', 250, 1283, 22, F_BLACK, GRAYB, mv, 'c', shadow=0)
                flag(ctx, 'MX', 272, 1250, 48, a=mv, shadow=False)
            ctx.restore()
        ctx.restore()
        # CUENTAS PENDIENTES
        sc, al = slam(t, 47.36, 0.16)
        if al > 0:
            ctx.rectangle(0, 790, FW, 360); ctx.set_source_rgba(0.01, 0.03, 0.07, 0.75 * al); ctx.fill()
            ctx.rectangle(0, 790, FW, 6); ctx.set_source_rgba(*RED, al); ctx.fill()
            ctx.rectangle(0, 1144, FW, 6); ctx.set_source_rgba(*RED, al); ctx.fill()
            zz2 = 1 + 0.04 * P(t, 47.6, 48.5)
            sz = fit_size(ctx, 'PENDIENTES', F_BLACK, 140, 840)
            ctx.save(); ctx.translate(490, 970); ctx.scale(zz2, zz2); ctx.translate(-490, -970)
            text(ctx, 'CUENTAS', 490, 945, sz, F_BLACK, RED, al, 'c', scale=sc)
            text(ctx, 'PENDIENTES', 490, 1095, sz, F_BLACK, RED, al, 'c', scale=sc)
            ctx.restore()
    # ---------------- ESCENA 5: lo que viene
    elif t < 55.3:
        na = P(t, 49.8, 50.2)
        ca = eout(P(t, 53.30, 53.6))
        if ca > 0:
            ctx.save(); ctx.translate(0, (1 - ca) * 60)
            card(ctx, 110, 1170, 760, 250, ca)
            text(ctx, 'SEDE · TRES AÑOS SEGUIDOS', 150, 1222, 30, F_XB, GRAYB, ca, tracking=0.06, shadow=0)
            years = [(53.50, '2028'), (53.80, '2029'), (54.12, '2030')]
            cur = None
            for tt, yv in years:
                if t >= tt:
                    cur = (tt, yv)
            # contador grande con rodillo
            if cur:
                tt, yv = cur
                k = eout(P(t, tt, tt + 0.16))
                ctx.save(); rrect(ctx, 140, 1240, 330, 160, 10); ctx.clip()
                prev = str(int(yv) - 1)
                if k < 1 and yv != '2028':
                    text(ctx, prev, 150, 1380 - k * 150, 128, F_BLACK, WHITE, 1 - k, shadow=0)
                text(ctx, yv, 150, 1380 + (1 - k) * 150, 128, F_BLACK, RED if yv == '2030' else WHITE, 1, shadow=0)
                ctx.restore()
            # píldoras 2028 2029 2030
            for i, (tt, yv) in enumerate(years):
                on = P(t, tt, tt + 0.12)
                px, py = 520 + i * 116, 1300
                rrect(ctx, px, py, 104, 58, 29)
                ctx.set_source_rgba(*(RED if on > 0 else GRAYB), (0.95 if on > 0 else 0.25) * ca); ctx.fill()
                text(ctx, yv, px + 52, py + 41, 30, F_BLACK, WHITE, ca * (0.5 + 0.5 * on), 'c', shadow=0)
            text(ctx, 'MIAMI', 520, 1395, 44, F_BLACK, WHITE, ca * P(t, 54.7, 54.95), shadow=0)
            ctx.restore()
        text(ctx, 'Según reportes · sin anuncio oficial', 490, 1468, 32, F_SB, GRAYB, na, 'c', shadow=0.8, outline=4)
    # ---------------- ESCENA 6: encuesta
    else:
        dim(ctx, 0.70 * P(t, 55.3, 55.6))
        zz = 1 + 0.025 * P(t, 55.3, END)
        ctx.save(); ctx.translate(490, 900); ctx.scale(zz, zz); ctx.translate(-490, -900)
        q = [('¿QUIÉN SE LLEVA LA', 55.40, WHITE), ('SERIE DEL CARIBE', 56.0, WHITE), ('2027?', 56.6, RED)]
        for i, (s_, t0, col) in enumerate(q):
            k = eout(P(t, t0, t0 + 0.25))
            sz = fit_size(ctx, '¿QUIÉN SE LLEVA LA', F_BLACK, 76, 840)
            text(ctx, s_, 490, 470 + i * 84 + (1 - k) * 30, sz if i < 2 else 92, F_BLACK, col, k, 'c', outline=6)
        opts = [('DO', 'REPÚBLICA DOMINICANA', 59.58), ('VE', 'VENEZUELA', 61.34), ('MX', 'MÉXICO', 62.32),
                ('PR', 'PUERTO RICO', 63.20), ('KR', 'COREA DEL SUR', 64.62)]
        starts = [57.0, 57.25, 57.5, 57.75, 58.0]
        nxt = [o[2] for o in opts[1:]] + [99]
        for i, ((code, name, tl), ts) in enumerate(zip(opts, starts)):
            k = P(t, ts, ts + 0.3)
            if k <= 0:
                continue
            y = 696 + i * 121
            ap = eout(k)
            lit = P(t, tl, tl + 0.12)
            active = tl <= t < nxt[i]
            done = t >= nxt[i]
            s = (1 + 0.05 * (1 - eout(P(t, tl, tl + 0.3))) * (t >= tl)) * (1.03 if active else 1.0)
            ctx.save(); ctx.translate(490, y + 54); ctx.scale(s, s); ctx.translate(-490, -(y + 54))
            ctx.translate((1 - ap) * 120, 0)
            bx, bw, bh = 80, 820, 108
            if active:
                for gi in range(3):
                    rrect(ctx, bx - 6 - gi * 6, y - 6 - gi * 6, bw + 12 + gi * 12, bh + 12 + gi * 12, 30 + gi * 6)
                    ctx.set_source_rgba(*RED, 0.12 * lit); ctx.fill()
            rrect(ctx, bx, y, bw, bh, 28)
            if active:
                ctx.set_source_rgba(*RED, ap * (0.85 + 0.15 * lit)); ctx.fill_preserve()
            else:
                ctx.set_source_rgba(*NAVY, 0.92 * ap); ctx.fill_preserve()
            ctx.set_source_rgba(*(RED if done else GRAYB), (0.9 if done else 0.5) * ap); ctx.set_line_width(3 if done else 2); ctx.stroke()
            flag(ctx, code, bx + 24, y + 22, 96, a=ap, shadow=False)
            text(ctx, name, bx + 148, y + 70, fit_size(ctx, name, F_BLACK, 46, 560), F_BLACK, WHITE, ap, shadow=0.3)
            # círculo de selección
            ccx, ccy = bx + bw - 54, y + bh / 2
            ctx.arc(ccx, ccy, 20, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.9 * ap); ctx.set_line_width(3); ctx.stroke()
            if t >= tl:
                ctx.arc(ccx, ccy, 11 * eback(P(t, tl, tl + 0.2)), 0, 2 * math.pi)
                ctx.set_source_rgba(1, 1, 1, ap); ctx.fill()
            ctx.restore()
        ctx.restore()
        # COMENTA 👇
        sc, al = slam(t, 65.30, 0.18)
        if al > 0:
            bob = 8 * math.sin(t * 9)
            sz = 96
            w = text_w(ctx, 'COMENTA', F_BLACK, sz)
            em = emoji_surface()
            ew = 92
            tot = w + 24 + ew
            x0 = 490 - tot / 2
            ctx.save(); ctx.translate(490, 1425); ctx.scale(sc, sc); ctx.translate(-490, -1425)
            rrect(ctx, x0 - 34, 1362, tot + 68, 126, 63); ctx.set_source_rgba(*RED, al); ctx.fill()
            text(ctx, 'COMENTA', x0, 1460, sz, F_BLACK, WHITE, al, shadow=0.3)
            ctx.save(); ctx.translate(x0 + w + 24, 1378 + bob); ctx.scale(ew / em.get_width(), ew / em.get_width())
            ctx.set_source_surface(em, 0, 0); ctx.paint_with_alpha(al); ctx.restore()
            ctx.restore()


# ============================================================ post
_VIG = None
_GRAIN = None


def post_assets():
    global _VIG, _GRAIN
    if _VIG is None:
        yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
        d = np.sqrt(((xx - 540) / 620) ** 2 + ((yy - 960) / 1050) ** 2)
        _VIG = (1 - 0.55 * np.clip(d - 0.45, 0, 1) ** 1.4)[..., None].astype(np.float32)
        rng = np.random.default_rng(7)
        _GRAIN = [cv2.GaussianBlur(rng.normal(0, 7.5, (FH, FW)).astype(np.float32), (0, 0), 0.7) for _ in range(10)]
    return _VIG, _GRAIN


def scrims(ctx):
    g = cairo.LinearGradient(0, 0, 0, 470)
    g.add_color_stop_rgba(0, 0.0, 0.02, 0.05, 0.78); g.add_color_stop_rgba(0.6, 0.0, 0.02, 0.05, 0.42); g.add_color_stop_rgba(1, 0, 0.02, 0.05, 0)
    ctx.rectangle(0, 0, FW, 470); ctx.set_source(g); ctx.fill()
    g = cairo.LinearGradient(0, FH - 520, 0, FH)
    g.add_color_stop_rgba(0, 0, 0.02, 0.05, 0); g.add_color_stop_rgba(1, 0, 0.02, 0.05, 0.6)
    ctx.rectangle(0, FH - 520, FW, 520); ctx.set_source(g); ctx.fill()


def brand_bug(ctx, t):
    """marca discreta arriba a la izquierda."""
    a = 0.85
    ctx.rectangle(48, 92, 8, 40); ctx.set_source_rgba(*RED, a); ctx.fill()
    text(ctx, 'CAPITAL CURIOSO', 68, 124, 30, F_BLACK, WHITE, a, tracking=0.08, shadow=0.6)


def wipe(ctx, t):
    for T in WIPES:
        if T - 0.2 <= t <= T + 0.2:
            u = (t - (T - 0.2)) / 0.4
            sk = 500
            span = FW + sk + 2400
            x = -2400 - sk + span * eio(u)
            ctx.move_to(x, 0); ctx.line_to(x + 2400, 0); ctx.line_to(x + 2400 + sk, FH); ctx.line_to(x + sk, FH); ctx.close_path()
            ctx.set_source_rgba(*NAVY, 1); ctx.fill()
            for off, col in ((2400, RED), (-40, RED)):
                ctx.move_to(x + off, 0); ctx.line_to(x + off + 40, 0); ctx.line_to(x + off + 40 + sk, FH); ctx.line_to(x + off + sk, FH); ctx.close_path()
                ctx.set_source_rgba(*col, 1); ctx.fill()


# ============================================================ frame
BM = None
SUBS = None


def init():
    global BM, G, SUBS
    BM = BaseMap(); G = GeoData(); SUBS = build_subs()


def render_frame(fi):
    rt = fi / FPS
    t = tau(rt)
    cam = camera(t)
    # desenfoque de movimiento
    fz = in_freeze(rt)
    if fz is None:
        c1 = camera(t - 0.5 / FPS); c2 = camera(t + 0.5 / FPS)
        disp = math.hypot((c2.x - c1.x) * cam.s, (c2.y - c1.y) * cam.s) + abs(math.log(c2.s / c1.s)) * 900
    else:
        disp = 0
    n = int(min(10, max(1, math.ceil(disp / 14))))
    if n == 1:
        base = BM.render(cam)
    else:
        acc = np.zeros((FH, FW, 4), np.float32)
        for i in range(n):
            ti = t + ((i + 0.5) / n - 0.5) * 0.8 / FPS
            acc += BM.render(camera(ti))
        base = (acc / n).astype(np.uint8)
    base = np.ascontiguousarray(base)
    if fz is not None:
        tf, d = fz
        k = 1 - P(rt, tf + d - 0.08, tf + d)
        f = base[..., :3].astype(np.float32)
        l = f.mean(axis=2, keepdims=True)
        f = f * (1 - 0.6 * k) + l * 0.6 * k
        f = (f - 110) * (1 + 0.25 * k) + 110
        base[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
    surf = cairo.ImageSurface.create_for_data(base, cairo.FORMAT_RGB24, FW, FH)
    ctx = cairo.Context(surf)
    map_layer(ctx, t, cam)
    scrims(ctx)
    ui_layer(ctx, t, rt)
    draw_subs(ctx, rt, SUBS)
    brand_bug(ctx, rt)
    wipe(ctx, rt)
    surf.flush()
    img = base[..., :3].astype(np.float32)
    # congelado: gradación + destello
    if fz is not None:
        tf, d = fz
        fl = math.exp(-(rt - tf) / 0.06) * 0.55
        img = img * (1 - fl) + 255 * fl
    vig, grain = post_assets()
    img = img * vig + grain[fi % len(grain)][..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    # sacudida en los golpes
    for tf, d in FREEZES:
        if tf <= rt < tf + 0.3:
            a = 16 * math.exp(-(rt - tf) / 0.08)
            dx = int(round(a * math.sin(rt * 97))); dy = int(round(a * math.cos(rt * 83)))
            img = cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (FW, FH), borderMode=cv2.BORDER_REFLECT)
    return img  # BGR


def render_range(a, b, out):
    init()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{FW}x{FH}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '8', '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render_frame(fi).tobytes())
    p.stdin.close(); p.wait()


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still':
        init()
        os.makedirs(f'{W}/stills', exist_ok=True)
        for ts in sys.argv[2:]:
            fi = int(round(float(ts) * FPS))
            cv2.imwrite(f'{W}/stills/f_{float(ts):05.2f}.jpg', render_frame(fi), [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif cmd == 'range':
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
