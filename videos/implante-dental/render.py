"""Video "Rayos X Naranja" — implante dental. Render de cuadros (PIL + cairo) enviado a ffmpeg.
Uso: python3 render.py [--preview t1,t2,...]  (preview = guarda PNG sueltos en build/)
"""
import json, math, sys, subprocess, os
import numpy as np
import cairo
from PIL import Image, ImageFilter
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
DUR = 39.0
ORANGE = (1.0, 0.55, 0.08)
ORANGE_HI = (1.0, 0.72, 0.30)
WHITE = (1, 1, 1)
BASE = max(W / 1536, H / 2720)  # escala que llena la pantalla
PRE = 0.86                       # pre-reducción Lanczos (anti-aliasing)

# ---------------------------------------------------------------- escenas
T1, T2, T3, T4 = 9.55, 20.85, 28.85, 33.62
SCENES = [
    dict(img='img/escena1_mandibula.png', t0=0.0, t1=T1, c0=(850, 1450), c1=(940, 1560), z0=1.04, z1=1.15,
         kw='IMPLANTE', rest=' dental', tag='01 · DIAGNÓSTICO'),
    dict(img='img/escena2_corte.png', t0=T1, t1=T2, c0=(780, 1250), c1=(800, 1330), z0=1.05, z1=1.16,
         kw='PLAN', rest=' en 3D', tag='02 · PLANIFICACIÓN'),
    dict(img='img/escena3_tornillo.png', t0=T2, t1=T3, c0=(768, 1020), c1=(785, 880), z0=1.05, z1=1.25,
         kw='EL HUESO', rest=' se une', tag='03 · OSTEOINTEGRACIÓN'),
    dict(img='img/escena4_final.png', t0=T3, t1=T4, c0=(800, 1250), c1=(790, 1210), z0=1.22, z1=1.06,
         kw='LISTO', rest=' y firme', tag='04 · RESULTADO'),
    dict(img='img/escena4_final.png', t0=T4, t1=DUR, c0=(805, 1030), c1=(805, 1090), z0=1.28, z1=1.42,
         kw=None, rest=None, tag=None, end=True),
]
CUTS = [T1, T2, T3, T4]

# etiquetas: (escena, t_aparición, punto en la imagen fuente, desplazamiento en pantalla del texto, texto, subtexto)
LABELS = [
    (0, 5.40, (1300, 1900), (-150, 150), 'HUESO', 'MANDÍBULA'),
    (0, 7.12, (975, 1600), (-260, -330), 'SIN MUELA', 'ZONA A TRATAR'),
    (1, 10.00, (880, 640), (150, -40), 'CORONA', 'CERÁMICA'),
    (1, 13.32, (1060, 1690), (40, 150), 'HUESO', 'DENSIDAD OK'),
    (1, 14.76, (560, 1830), (-150, 170), 'NERVIO', 'NO TOCAR'),
    (1, 18.08, (712, 1330), (-230, -110), 'EJE DEL IMPLANTE', 'Ø 4.1 MM'),
    (2, 21.00, (600, 1650), (-150, -120), 'TORNILLO', 'EJE DE TITANIO'),
    (2, 24.48, (1290, 1250), (-60, -130), 'HUESO', 'CRECIENDO'),
    (2, 26.08, (1000, 1420), (100, 130), 'ROSCA', 'AGARRE'),
    (3, 29.20, (805, 1480), (-220, 140), 'EJE DEL IMPLANTE', 'INTEGRADO'),
    (3, 30.68, (930, 700), (130, -110), 'CORONA', 'A MEDIDA'),
    (3, 31.60, (300, 1880), (40, 130), 'HUESO', 'FIRME'),
]

PANELS = [  # (t, título, subtítulo)
    (10.36, 'ESCANEO 3D', 'CBCT · 0.2 MM'),
    (12.64, 'CORTE AXIAL', 'Z 14.6 MM'),
    (17.75, 'PLAN', 'Ø 4.1 × 11.5 MM'),
]
OSTEO = (22.88, 28.2)  # panel de progreso de unión ósea

KEYWORDS = {'implante', 'tornillo', 'titanio', 'hueso', 'muela', 'escaneo', '3d', 'mandíbula', 'nervio',
            'esquivar', 'raíz', 'increíble', 'rosca', 'abraza', 'firme', 'corona', 'diente', 'miedo', 'comentarios'}


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- subtítulos
WORDS = json.load(open('audio/palabras.json'))


def build_chunks():
    chunks, cur = [], []
    for w in WORDS:
        cur.append(w)
        txt = ' '.join(x[0] for x in cur)
        if w[0][-1] in ',.:?…' or len(cur) >= 4 or len(txt) >= 19:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        s = c[0][1] - 0.06
        e = chunks[i + 1][0][1] - 0.06 if i + 1 < len(chunks) else c[-1][2] + 1.2
        e = min(e, c[-1][2] + 0.7)
        out.append((s, e, c))
    return out


CHUNKS = build_chunks()

# ---------------------------------------------------------------- imágenes
_cache = {}


def load(path):
    if path in _cache: return _cache[path]
    im = Image.open(path).convert('RGB')
    small = im.resize((round(im.width * PRE), round(im.height * PRE)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = np.clip((r - b - 70) / 110, 0, 1) * np.clip((r - 120) / 100, 0, 1)
    m = Image.fromarray((mask * 255).astype(np.uint8)).resize((im.width // 4, im.height // 4), Image.BOX)
    _cache[path] = (im, small, m)
    return _cache[path]


def cam(sc, t):
    u = ease((t - sc['t0']) / (sc['t1'] - sc['t0'])) * 0.85 + 0.15 * (t - sc['t0']) / (sc['t1'] - sc['t0'])
    cx = sc['c0'][0] + (sc['c1'][0] - sc['c0'][0]) * u
    cy = sc['c0'][1] + (sc['c1'][1] - sc['c0'][1]) * u
    z = sc['z0'] + (sc['z1'] - sc['z0']) * u
    return cx, cy, BASE * z


def to_screen(p, cx, cy, S):
    return ((p[0] - cx) * S + W / 2, (p[1] - cy) * S + H / 2)


def render_image(sc, t):
    im, small, mask = load(sc['img'])
    cx, cy, S = cam(sc, t)
    if S < PRE * 1.05:
        src, k = small, PRE
    else:
        src, k = im, 1.0
    s = S / k
    data = (1 / s, 0, cx * k - W / (2 * s), 0, 1 / s, cy * k - H / (2 * s))
    frame = src.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC, fillcolor=(0, 0, 0))
    q = 4
    md = (1 / S, 0, (cx - W / (2 * S)) / q, 0, 1 / S, (cy - H / (2 * S)) / q)
    mframe = mask.transform((W // q, H // q), Image.AFFINE, md, resample=Image.BILINEAR, fillcolor=0)
    return np.asarray(frame).astype(np.float32) / 255, mframe, (cx, cy, S)


# ---------------------------------------------------------------- utilidades cairo
def new_surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    return s, cairo.Context(s)


def font(c, name, size):
    c.select_font_face(name, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def spaced(c, txt, x, y, spacing, measure=False):
    xx = x
    for ch in txt:
        if not measure:
            c.move_to(xx, y); c.show_text(ch)
        xx += c.text_extents(ch).x_advance + spacing
    return xx - x - spacing


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


class Both:
    """Dibuja en la capa normal (ov) y, si glow=True, también en la capa de brillo (gl)."""

    def __init__(self, ov, gl):
        self.ov, self.gl = ov, gl

    def __call__(self, fn, glow=False, gamt=0.99):
        fn(self.ov, 1.0)
        if glow: fn(self.gl, gamt)


# ---------------------------------------------------------------- capas de interfaz
def draw_grid(c, t, cam_xy, alpha):
    if alpha <= 0: return
    step = 54
    ox = -(cam_xy[0] * 0.15) % step
    oy = -(cam_xy[1] * 0.15) % step
    c.set_line_width(1)
    c.set_source_rgba(1, 0.6, 0.2, 0.055 * alpha)
    x = ox
    while x < W:
        c.move_to(int(x) + .5, 0); c.line_to(int(x) + .5, H); x += step
    y = oy
    while y < H:
        c.move_to(0, int(y) + .5); c.line_to(W, int(y) + .5); y += step
    c.stroke()
    # cruces
    c.set_source_rgba(1, 0.7, 0.35, 0.16 * alpha)
    c.set_line_width(1.2)
    for gx in range(0, 6):
        for gy in range(0, 10):
            px = ox + gx * step * 4 + step * 2
            py = oy + gy * step * 4 + step * 2
            c.move_to(px - 7, py); c.line_to(px + 7, py)
            c.move_to(px, py - 7); c.line_to(px, py + 7)
    c.stroke()
    # esquinas de visor
    c.set_source_rgba(1, 0.6, 0.2, 0.55 * alpha)
    c.set_line_width(2.5)
    m, L = 26, 46
    for (x0, y0, dx, dy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        c.move_to(x0, y0 + dy * L); c.line_to(x0, y0); c.line_to(x0 + dx * L, y0)
    c.stroke()


def draw_rulers(c, t, cam_xy, S, alpha):
    if alpha <= 0: return
    y0, y1 = 330, 1490
    mm_px = 20 * (S / BASE)  # 1 mm en pantalla, sigue al zoom
    off = (cam_xy[1] * S * 0.3) % (mm_px * 5)
    font(c, 'DejaVu Sans Mono', 15)
    for side in (0, 1):
        xb = 18 if side == 0 else W - 18
        d = 1 if side == 0 else -1
        c.set_source_rgba(1, 0.62, 0.25, 0.75 * alpha)
        c.set_line_width(1.3)
        c.move_to(xb + .5, y0); c.line_to(xb + .5, y1); c.stroke()
        i = 0
        y = y0 + off
        k0 = int((cam_xy[1] * S * 0.3) // (mm_px * 5))
        while y < y1:
            n = i
            major = n % 5 == 0
            L = 22 if major else 9
            c.set_source_rgba(1, 0.62, 0.25, (0.85 if major else 0.5) * alpha)
            c.move_to(xb, int(y) + .5); c.line_to(xb + d * L, int(y) + .5); c.stroke()
            if major:
                val = (i // 5 - k0) * 5 + 40
                txt = f'{abs(val)}'
                c.set_source_rgba(1, 0.8, 0.6, 0.7 * alpha)
                tw = c.text_extents(txt).x_advance
                c.move_to(xb + d * 28 - (tw if side else 0), int(y) + 5); c.show_text(txt)
            y += mm_px
            i += 1
        c.set_source_rgba(1, 0.8, 0.6, 0.6 * alpha)
        c.move_to(xb + (6 if side == 0 else -32), y1 + 22); c.show_text('mm')


def draw_hud_text(c, t, alpha):
    if alpha <= 0: return
    font(c, 'DejaVu Sans Mono', 17)
    c.set_source_rgba(1, 0.75, 0.45, 0.65 * alpha)
    c.move_to(84, 62); c.show_text('TC DENTAL · RAYOS X')
    blink = 0.5 + 0.5 * math.sin(t * 6)
    tc = f'{int(t // 60):02d}:{t % 60:05.2f}'
    txt = f'REC  {tc}'
    tw = c.text_extents(txt).x_advance
    c.move_to(W - 84 - tw, 62); c.show_text(txt)
    c.set_source_rgba(1, 0.3, 0.1, (0.4 + 0.6 * blink) * alpha)
    c.arc(W - 84 - tw - 16, 56, 6, 0, 2 * math.pi); c.fill()


def fit_size(c, parts, maxw, size):
    while size > 40:
        tot = 0
        for fnt, txt in parts:
            font(c, fnt, size); tot += c.text_extents(txt).x_advance
        if tot <= maxw: return size, tot
        size -= 2
    return size, tot


def draw_title(B, t, sc, alpha_out):
    kw, rest = sc['kw'], sc['rest']
    if kw is None: return
    tt = t - sc['t0']
    a_in = ease_out((tt - 0.05) / 0.45)
    a = a_in * alpha_out
    if a <= 0: return
    c0 = B.ov
    size, tot = fit_size(c0, [('Inter Black', kw), ('Inter ExtraLight', rest)], 960, 118)
    x0 = (W - tot) / 2
    y = 250
    font(c0, 'Inter Black', size)
    kww = c0.text_extents(kw).x_advance
    kscale = 1 + 0.12 * (1 - ease_out(tt / 0.5))

    def kwdraw(c, g):
        c.save()
        c.translate(x0 + kww / 2, y - size * 0.35)
        c.scale(kscale, kscale)
        font(c, 'Inter Black', size)
        c.set_source_rgba(*ORANGE_HI, a * g)
        c.move_to(-kww / 2, size * 0.35); c.show_text(kw)
        c.restore()
    B(kwdraw, glow=True, gamt=0.9)

    ar = ease_out((tt - 0.25) / 0.45) * alpha_out
    slide = 40 * (1 - ar)

    def restdraw(c, g):
        font(c, 'Inter ExtraLight', size)
        c.set_source_rgba(1, 1, 1, ar)
        c.move_to(x0 + kww + slide, y); c.show_text(rest)
    B(restdraw)

    # etiqueta de etapa y línea bajo el título
    def tagdraw(c, g):
        font(c, 'DejaVu Sans Mono', 22)
        c.set_source_rgba(1, 0.7, 0.35, a * 0.9 * g)
        tw = spaced(c, sc['tag'], 0, 0, 3, measure=True)
        spaced(c, sc['tag'], (W - tw) / 2, 120, 3)
        lw = 240 * ease_out((tt - 0.2) / 0.6) * alpha_out
        c.set_line_width(3)
        c.move_to(W / 2 - lw / 2, 286); c.line_to(W / 2 + lw / 2, 286); c.stroke()
    B(tagdraw, glow=True, gamt=0.6)


def draw_label(B, t, t_on, anchor, off, text, sub, alpha_out):
    tt = t - t_on
    if tt < 0 or alpha_out <= 0: return
    ax, ay = anchor
    fx, fy = ax + off[0], ay + off[1]
    side = 1 if off[0] >= 0 else -1
    ex, ey = ax + off[0] * 0.45, fy  # codo
    # texto primero, luego la línea se dibuja HACIA la pieza
    at = ease_out(tt / 0.3) * alpha_out
    p = ease_out((tt - 0.1) / 0.55)
    font(B.ov, 'Inter SemiBold', 30)
    tw = spaced(B.ov, text, 0, 0, 3, measure=True)
    tx = fx + 14 if side > 0 else fx - 14 - tw
    tx = min(max(tx, 60), W - 60 - tw)
    l1 = abs(fx - ex)
    l2 = math.hypot(ex - ax, ey - ay)
    tot = l1 + l2
    d = p * tot

    def line(c, g):
        c.set_source_rgba(*ORANGE_HI, alpha_out * g)
        c.set_line_width(2.4)
        c.move_to(fx, fy)
        if d <= l1:
            c.line_to(fx + (ex - fx) * d / l1, fy)
        else:
            c.line_to(ex, ey)
            u = (d - l1) / l2
            c.line_to(ex + (ax - ex) * u, ey + (ay - ey) * u)
        c.stroke()
        # pequeño cuadro en el extremo del texto
        c.rectangle(fx - 3, fy - 3, 6, 6); c.fill()
        if p >= 0.999:
            pulse = 0.5 + 0.5 * math.sin((t - t_on) * 5)
            c.set_source_rgba(1, 0.85, 0.55, alpha_out * g)
            c.arc(ax, ay, 7, 0, 2 * math.pi); c.fill()
            c.set_source_rgba(*ORANGE_HI, alpha_out * (0.35 + 0.4 * pulse) * g)
            c.set_line_width(2)
            c.arc(ax, ay, 14 + 6 * pulse, 0, 2 * math.pi); c.stroke()
            # anillo de impacto
            k = (tt - 0.65) / 0.6
            if 0 < k < 1:
                c.set_source_rgba(*ORANGE_HI, (1 - k) * alpha_out * g)
                c.arc(ax, ay, 10 + 50 * ease_out(k), 0, 2 * math.pi); c.stroke()
    B(line, glow=True)

    def txt(c, g):
        # fondo para legibilidad
        c.set_source_rgba(0, 0, 0, 0.55 * at)
        rrect(c, tx - 10, fy - 36, tw + 20, 66, 8); c.fill()
        font(c, 'Inter SemiBold', 30)
        c.set_source_rgba(1, 1, 1, at)
        spaced(c, text, tx, fy - 6, 3)
        font(c, 'DejaVu Sans Mono', 17)
        c.set_source_rgba(1, 0.68, 0.3, at)
        spaced(c, sub, tx, fy + 20, 2)
    B(txt)


def draw_panels(B, t, alpha_out):
    x, y0, pw, ph, gap = 48, 340, 268, 70, 14
    rows = [(p[0], p[1], p[2], None) for p in PANELS]
    if t >= OSTEO[0]:
        prog = ease((t - OSTEO[0]) / (OSTEO[1] - OSTEO[0]))
        rows.append((OSTEO[0], 'UNIÓN ÓSEA', f'MES {1 + min(3, int(prog * 4))} · {int(prog * 100):3d}%', prog))
    for i, (t_on, title, sub, prog) in enumerate(rows):
        tt = t - t_on
        if tt < 0: continue
        a = ease_out(tt / 0.35) * alpha_out
        if a <= 0: continue
        wgrow = ease_out(tt / 0.4)
        y = y0 + i * (ph + gap)
        xx = x - 30 * (1 - a)

        def panel(c, g, xx=xx, y=y, a=a, wgrow=wgrow, title=title, sub=sub, prog=prog, tt=tt):
            w = pw * (0.3 + 0.7 * wgrow)
            if g == 1.0:
                c.set_source_rgba(0.02, 0.02, 0.02, 0.62 * a)
                rrect(c, xx, y, w, ph, 14); c.fill()
            c.set_source_rgba(*ORANGE, 0.85 * a * g)
            c.set_line_width(1.6)
            rrect(c, xx, y, w, ph, 14); c.stroke()
            blink = 1 if (tt % 1.0) < 0.6 else 0.35
            c.set_source_rgba(*ORANGE_HI, a * blink * g)
            c.arc(xx + 24, y + 26, 6, 0, 2 * math.pi); c.fill()
            if g == 1.0 and wgrow > 0.6:
                ta = a * ease((wgrow - 0.6) / 0.4)
                font(c, 'Inter SemiBold', 23)
                c.set_source_rgba(1, 1, 1, ta)
                spaced(c, title, xx + 42, y + 34, 2)
                font(c, 'DejaVu Sans Mono', 15)
                c.set_source_rgba(1, 0.7, 0.35, ta)
                c.move_to(xx + 42, y + 56); c.show_text(sub)
                if prog is not None:
                    c.set_source_rgba(1, 1, 1, 0.15 * ta)
                    c.rectangle(xx + 160, y + 48, 90, 8); c.fill()
                    c.set_source_rgba(*ORANGE_HI, ta)
                    c.rectangle(xx + 160, y + 48, 90 * prog, 8); c.fill()
        B(panel, glow=True, gamt=0.5)


def draw_subs(B, t):
    for (s, e, words) in CHUNKS:
        if not (s <= t < e): continue
        tt = t - s
        a = ease_out(tt / 0.12) * (1 - ease((t - (e - 0.1)) / 0.1))
        sc = 0.88 + 0.12 * ease_out(tt / 0.16)
        size = 74
        c = B.ov
        widths = []
        for w in words:
            font(c, 'Inter ExtraBold', size)
            widths.append(c.text_extents(w[0]).x_advance)
        space = size * 0.28
        tot = sum(widths) + space * (len(words) - 1)
        if tot > 980:
            size = int(size * 980 / tot); tot = 980
            widths = [x * size / 74 for x in widths]; space = size * 0.28
        y = 1630
        x = W / 2 - tot / 2
        for w, wd in zip(words, widths):
            key = w[0].strip('¿?¡!,.:…').lower() in KEYWORDS
            active = w[1] - 0.03 <= t < w[2] + 0.12
            spoken = t >= w[1] - 0.03
            lift = -6 if active else 0

            def dw(c, g, x=x, w=w, key=key, spoken=spoken, lift=lift):
                c.save()
                c.translate(W / 2, y); c.scale(sc, sc); c.translate(-W / 2, -y)
                font(c, 'Inter ExtraBold', size)
                c.move_to(x, y + lift)
                c.text_path(w[0])
                if g == 1.0:
                    c.set_source_rgba(0, 0, 0, 0.8 * a)
                    c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND)
                    c.stroke_preserve()
                col = ORANGE_HI if key else WHITE
                op = a * (1.0 if spoken else 0.55)
                c.set_source_rgba(*col, op * (g if key else 1))
                c.fill()
                c.restore()
            B(dw, glow=key, gamt=0.8)
            x += wd + space


def draw_dashed_axis(B, t, sc_i, cam_t):
    cx, cy, S = cam_t
    if sc_i == 1:
        t_on = 10.6
        p0 = to_screen((777, 800), cx, cy, S)
        p1 = to_screen((777, 1140), cx, cy, S)
    elif sc_i == 2:
        t_on = 21.0
        p0 = to_screen((768, 330), cx, cy, S)
        p1 = to_screen((768, 2420), cx, cy, S)
    else:
        return
    tt = t - t_on
    if tt < 0: return
    grow = ease_out(tt / 0.8)
    fade = 1 - ease((t - (T2 - 0.25 if sc_i == 1 else T3 - 0.25)) / 0.25)

    def dl(c, g):
        c.set_source_rgba(*ORANGE_HI, fade * (0.95 if sc_i == 1 else 0.6) * g)
        c.set_line_width(3 if sc_i == 1 else 2)
        c.set_dash([14, 10], -t * 40)
        c.move_to(*p0)
        c.line_to(p0[0] + (p1[0] - p0[0]) * grow, p0[1] + (p1[1] - p0[1]) * grow)
        c.stroke()
        c.set_dash([])
        if sc_i == 1 and grow > 0.98:
            # punta de flecha
            c.move_to(p1[0] - 12, p1[1] - 16); c.line_to(p1[0], p1[1]); c.line_to(p1[0] + 12, p1[1] - 16)
            c.stroke()
    B(dl, glow=True)


def draw_measure(B, t, cam_t):
    """Escena 2: cotas de medición del implante y margen hasta el nervio."""
    cx, cy, S = cam_t
    tt = t - 12.96
    if tt < 0: return
    fade = 1 - ease((t - (T2 - 0.25)) / 0.25)
    g1 = ease_out(tt / 0.7)
    xs = 905
    top = to_screen((xs, 1140), cx, cy, S)
    bot = to_screen((xs, 1603), cx, cy, S)
    nerve = to_screen((xs, 1800), cx, cy, S)

    def m(c, g):
        c.set_source_rgba(*ORANGE_HI, fade * g)
        c.set_line_width(2)
        ym = top[1] + (bot[1] - top[1]) * g1
        c.move_to(top[0], top[1]); c.line_to(top[0], ym); c.stroke()
        for (px, py) in [top, (top[0], ym)]:
            c.move_to(px - 12, py); c.line_to(px + 12, py); c.stroke()
        if g == 1.0 and g1 > 0.5:
            font(c, 'DejaVu Sans Mono', 22)
            c.set_source_rgba(1, 0.85, 0.6, fade * ease((g1 - .5) / .5))
            c.move_to(top[0] + 18, (top[1] + bot[1]) / 2 + 8); c.show_text('11.5 mm')
        t2 = ease_out((t - 14.9) / 0.6)
        if t2 > 0:
            c.set_source_rgba(1, 0.35, 0.15, fade * g)
            c.set_dash([5, 5])
            ye = bot[1] + (nerve[1] - bot[1]) * t2
            c.move_to(bot[0], bot[1]); c.line_to(bot[0], ye); c.stroke(); c.set_dash([])
            c.move_to(bot[0] - 10, ye); c.line_to(bot[0] + 10, ye); c.stroke()
            if g == 1.0:
                font(c, 'DejaVu Sans Mono', 20)
                c.set_source_rgba(1, 0.6, 0.45, fade * t2)
                c.move_to(bot[0] + 16, (bot[1] + nerve[1]) / 2 + 7); c.show_text('MARGEN 2 mm')
    B(m, glow=True, gamt=0.7)


def draw_scan(B, t):
    """Barrido de escáner (escena 1 al principio y escena 2 en 'escaneo')."""
    for (t0, d) in [(0.25, 1.8), (10.36, 2.0)]:
        k = (t - t0) / d
        if not 0 <= k <= 1: continue
        y = 300 + (1500 - 300) * ease(k)
        a = math.sin(math.pi * k)

        def sc(c, g):
            grad = cairo.LinearGradient(0, y - 120, 0, y)
            grad.add_color_stop_rgba(0, *ORANGE, 0)
            grad.add_color_stop_rgba(1, *ORANGE, 0.22 * a)
            c.set_source(grad); c.rectangle(0, y - 120, W, 120); c.fill()
            c.set_source_rgba(*ORANGE_HI, 0.9 * a * g)
            c.set_line_width(3)
            c.move_to(0, y); c.line_to(W, y); c.stroke()
        B(sc, glow=True)


def draw_endcard(B, t):
    tt = t - T4
    if tt < 0: return
    a1 = ease_out((tt - 0.25) / 0.5)
    a2 = ease_out((tt - 0.55) / 0.5)
    c = B.ov
    l1 = '¿Te harías'
    size1 = 112
    font(c, 'Inter ExtraLight', size1)
    w1 = c.text_extents(l1).x_advance
    size2, tot2 = fit_size(c, [('Inter ExtraLight', 'un '), ('Inter Black', 'IMPLANTE?')], 980, 150)
    font(c, 'Inter ExtraLight', size2)
    wu = c.text_extents('un ').x_advance

    def q1(c, g):
        font(c, 'Inter ExtraLight', size1)
        c.set_source_rgba(1, 1, 1, a1)
        c.move_to((W - w1) / 2, 340 + 30 * (1 - a1)); c.show_text(l1)
    B(q1)
    x2 = (W - tot2) / 2
    y2 = 340 + size2 + 10
    pulse = 0.75 + 0.25 * math.sin(tt * 4)
    sc2 = 1 + 0.15 * (1 - a2)

    def q2(c, g):
        c.save()
        c.translate(W / 2, y2 - size2 * 0.35); c.scale(sc2, sc2); c.translate(-W / 2, -(y2 - size2 * 0.35))
        font(c, 'Inter ExtraLight', size2)
        if g == 1.0:
            c.set_source_rgba(1, 1, 1, a2)
            c.move_to(x2, y2); c.show_text('un ')
        font(c, 'Inter Black', size2)
        c.set_source_rgba(*ORANGE_HI, a2 * (g * pulse if g != 1.0 else 1))
        c.move_to(x2 + wu, y2); c.show_text('IMPLANTE?')
        c.restore()
    B(q2, glow=True, gamt=1.2)
    # píldora "Cuéntame en los comentarios"
    a3 = ease_out((t - 36.13) / 0.4)
    if a3 > 0:
        txt = 'CUÉNTAME EN LOS COMENTARIOS ↓'

        def pill(c, g):
            font(c, 'Inter Bold', 30)
            tw = spaced(c, txt, 0, 0, 2, measure=True)
            px, py = (W - tw) / 2 - 30, 1730 + 20 * (1 - a3)
            if g == 1.0:
                c.set_source_rgba(0, 0, 0, 0.6 * a3)
                rrect(c, px, py, tw + 60, 70, 35); c.fill()
            c.set_source_rgba(*ORANGE, a3 * g)
            c.set_line_width(2.5)
            rrect(c, px, py, tw + 60, 70, 35); c.stroke()
            if g == 1.0:
                c.set_source_rgba(1, 1, 1, a3)
                spaced(c, txt, px + 30, py + 46, 2)
        B(pill, glow=True, gamt=0.7)


# ---------------------------------------------------------------- composición
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.45 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1))[..., None]
SCRIM = (1 - 0.78 * np.clip(1 - yy / 470, 0, 1) ** 1.6 - 0.55 * np.clip((yy - 1420) / 500, 0, 1) ** 1.4)[..., None]
RAD = np.exp(-(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H * 0.45) / (H * 0.45)) ** 2))[..., None]
del yy, xx


def surf_np(s):
    s.flush()
    a = np.ndarray((H, W, 4), np.uint8, buffer=s.get_data())
    return a[..., [2, 1, 0]].astype(np.float32) / 255, a[..., 3:4].astype(np.float32) / 255


def scene_at(t):
    for i, sc in enumerate(SCENES):
        if sc['t0'] <= t < sc['t1']: return i
    return len(SCENES) - 1


def frame(fi):
    t = fi / FPS
    i = scene_at(t)
    sc = SCENES[i]
    img, mframe, camt = render_image(sc, t)
    # fundido cruzado alrededor del corte
    XF = 0.22
    for T in CUTS:
        if T - XF <= t < T and i + 1 < len(SCENES):
            k = ease((t - (T - XF)) / XF)
            nxt = SCENES[i + 1]
            img2, m2, _ = render_image(nxt, nxt['t0'] + (t - T) * 0.3)
            img = img * (1 - k) + img2 * k
    end = sc.get('end', False)
    if end:
        img = img * 0.55
    # bloom del implante (pulso)
    pulse = 0.55 + 0.45 * math.sin(t * 2.6)
    bloom_amt = 0.35 + 0.25 * pulse + (0.6 + 0.4 * pulse if end else 0)
    mb = mframe.filter(ImageFilter.GaussianBlur(10))
    mb = np.asarray(mb.resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    img = img + mb * np.array(ORANGE, np.float32) * bloom_amt
    img = img * VIG * SCRIM

    ov_s, ov = new_surface()
    gl_s, gl = new_surface()
    B = Both(ov, gl)
    # visibilidad general de la interfaz
    ui = 1.0 if not end else 1 - ease((t - T4) / 0.4)
    draw_grid(ov, t, camt[:2], 1.0)
    draw_rulers(ov, t, camt[:2], camt[2], 1.0)
    draw_hud_text(ov, t, 1.0)
    draw_scan(B, t)
    if not end:
        aout = 1 - ease((t - (sc['t1'] - 0.25)) / 0.25)
        draw_title(B, t, sc, aout)
        draw_dashed_axis(B, t, i, camt)
        if i == 1: draw_measure(B, t, camt)
        for (si, t_on, p, off, txt, sub) in LABELS:
            if si != i: continue
            anc = to_screen(p, *camt)
            draw_label(B, t, t_on, anc, off, txt, sub, aout)
    draw_panels(B, t, ui)
    draw_endcard(B, t)
    draw_subs(B, t)

    # brillo de la interfaz
    grgb, ga = surf_np(gl_s)
    gimg = Image.fromarray((np.clip(grgb, 0, 1) * 255).astype(np.uint8))
    small = gimg.resize((W // 4, H // 4), Image.BOX)
    b1 = np.asarray(small.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    b2 = np.asarray(small.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    img = img + b1 * 0.9 + b2 * 0.8
    orgb, oa = surf_np(ov_s)
    img = img * (1 - oa) + orgb
    # destello naranja en las transiciones
    fl = 0.0
    for T in CUTS:
        fl += math.exp(-((t - T) / 0.11) ** 2)
    if fl > 0.01:
        img = img + fl * (RAD * np.array([1.0, 0.5, 0.1], np.float32) * 1.1 + RAD ** 3 * 0.6)
    # fundidos de entrada/salida
    fin = ease(t / 0.35) * (1 - ease((t - (DUR - 0.6)) / 0.6))
    img = img * fin
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()


def sfx_events():
    ev = [{'k': 'whoosh', 't': T} for T in CUTS]
    ev += [{'k': 'hum', 't': 0.15, 'd': 2.1}, {'k': 'hum', 't': 10.3, 'd': 2.3}]
    ev += [{'k': 'beep', 't': p[0], 'f': 1700 + 250 * i, 'pan': -0.6} for i, p in enumerate(PANELS)]
    ev += [{'k': 'beep', 't': OSTEO[0], 'f': 2300, 'pan': -0.6}, {'k': 'beep', 't': OSTEO[1], 'f': 2600, 'pan': -0.6}]
    ev += [{'k': 'tick', 't': l[1] + 0.6, 'pan': 0.4 if l[3][0] > 0 else -0.4} for l in LABELS]
    ev += [{'k': 'click', 't': 18.64}, {'k': 'click', 't': T2 + 0.15}]
    ev += [{'k': 'riser', 't': T4}]
    json.dump(ev, open('build/sfx_events.json', 'w'))


if __name__ == '__main__':
    os.makedirs('build', exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[1] == '--preview':
        for ts in sys.argv[2].split(','):
            fi = int(float(ts) * FPS)
            Image.frombytes('RGB', (W, H), frame(fi)).save(f'build/prev_{float(ts):05.2f}.png')
        sys.exit()
    sfx_events()
    n = int(DUR * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high',
                           '-pix_fmt', 'yuv420p', '-tune', 'film', 'build/video_mudo.mp4'], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, fr in enumerate(pool.imap(frame, range(n), chunksize=4)):
            ff.stdin.write(fr)
            if k % 150 == 0: print('frame', k, '/', n, flush=True)
    ff.stdin.close(); ff.wait()
    print('video ok')
