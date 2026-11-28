# Capital Curioso — "Noviembre de 2026: el mes en que Nicaragua debía votar… y no lo hará"
# Render de cuadros con pycairo -> ffmpeg (BGRA crudo).  Uso: render.py START END OUT.mp4
import cairo, json, math, sys, os, subprocess, functools
import numpy as np
from PIL import Image, ImageFilter, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__)) + "/.."
IMG = BASE + "/in/img/imagenes-nicaragua/"
W, H, FPS = 1080, 1920, 30
VDUR = 78.03

# ---------- paleta ----------
def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
NAVY, NAVY2, RED = hexc('0B1F3A'), hexc('13294B'), hexc('C8102E')
WHITE, LGRAY, MGRAY, INK = hexc('FFFFFF'), hexc('D9DEE6'), hexc('8C9BB0'), hexc('050B16')
DEEP = hexc('060F1F')

# ---------- utilidades ----------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x, s=1.7): x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def lerp(a, b, p): return a + (b - a) * p
def src(c, col, a=1.0): c.set_source_rgba(col[0], col[1], col[2], col[3] * a)

def pil2surf(im):
    im = im.convert('RGBA'); a = np.asarray(im).astype(np.float32)
    al = a[..., 3:4] / 255.0; rgb = a[..., :3] * al
    bgra = np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], a[..., 3]]).astype(np.uint8)
    h, w = bgra.shape[:2]; stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride), np.uint8); buf[:, :w * 4] = bgra.reshape(h, w * 4)
    s = cairo.ImageSurface.create_for_data(bytearray(buf.tobytes()), cairo.FORMAT_ARGB32, w, h, stride)
    return s

# ---------- tipografía ----------
FONTS = {'anton': ('Anton', 0, 0), 'mont': ('Montserrat', 0, 1), 'montr': ('Montserrat', 0, 0),
         'osw': ('Oswald', 0, 1), 'oswr': ('Oswald', 0, 0), 'play': ('Playfair Display', 1, 1), 'type': ('Courier Prime', 0, 1)}
def font(c, f, size):
    fam, it, bd = FONTS[f]
    c.select_font_face(fam, cairo.FONT_SLANT_ITALIC if it else cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bd else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
def tw(c, s, f, size): font(c, f, size); e = c.text_extents(s); return e.x_advance
def text(c, s, x, y, size, f='mont', col=WHITE, align='c', a=1.0, stroke=0, scol=INK, spacing=0):
    if a <= 0 or not s: return
    font(c, f, size)
    if spacing:
        widths = [c.text_extents(ch).x_advance for ch in s]; total = sum(widths) + spacing * (len(s) - 1)
    else:
        total = c.text_extents(s).x_advance
    x0 = x - total / 2 if align == 'c' else (x - total if align == 'r' else x)
    c.new_path()
    if spacing:
        xx = x0
        for ch, wdt in zip(s, widths): c.move_to(xx, y); c.text_path(ch); xx += wdt + spacing
    else:
        c.move_to(x0, y); c.text_path(s)
    if stroke:
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(stroke); src(c, scol, a); c.stroke_preserve()
    src(c, col, a); c.fill()
    return total

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

# ---------- fotos: gradación fría de cine ----------
DUO = np.array([[0.0, 4, 9, 18], [0.35, 22, 38, 64], [0.7, 98, 122, 156], [1.0, 222, 230, 240]])
def duotone(l):
    out = np.zeros(l.shape + (3,), np.float32)
    for ch in range(3): out[..., ch] = np.interp(l, DUO[:, 0], DUO[:, ch + 1])
    return out
def grade(im, keep=0.22):
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    l = (a @ np.array([.299, .587, .114], np.float32)) / 255.0
    l = np.clip((l - 0.04) * 1.12, 0, 1) ** 1.12              # contraste y bajar medios
    d = duotone(l)
    if keep > 0:
        gray = (l * 255)[..., None]; desat = gray + (a - gray) * 0.45
        desat *= np.array([0.86, 0.95, 1.08], np.float32); desat *= 0.88
        d = d * (1 - keep) + desat * keep
    return Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))

PHOTO_SPEC = {  # recorte opcional, cuánto color original conservar (0 = monocromo azul: rosados eliminados)
    'ortega': ('ortega.jpg', None, .22), 'murillo': ('murillo.jpg', (215, 0, 795, 630), 0.0),
    'somoza': ('somoza.jpg', None, .12), 'somoza1936': ('somoza_1936.jpg', None, 0.0),
    'rev': ('revolucion1979.jpg', None, 0.0), 'revb': ('revolucion1979_b.jpg', None, 0.0),
    'pasaporte': ('pasaporte.jpg', None, 0.0), 'urna': ('urna.jpg', None, .15),
}
@functools.lru_cache(None)
def photo(key):
    f, crop, keep = PHOTO_SPEC[key]; im = Image.open(IMG + f).convert('RGB')
    if crop: im = im.crop(crop)
    g = grade(im, keep)
    if key == 'urna': g = Image.fromarray((np.asarray(g).astype(np.float32) * .68).astype(np.uint8))
    return g
@functools.lru_cache(None)
def photo_surf(key): return pil2surf(photo(key))
@functools.lru_cache(None)
def blur_bg(key, dark=0.42):
    im = photo(key); s = max(W * 1.25 / im.width, H * 1.25 / im.height)
    im = im.resize((int(im.width * s / 4), int(im.height * s / 4)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10))
    a = np.asarray(im).astype(np.float32) * dark
    navy = np.array([11, 31, 58], np.float32); a = a * 0.55 + navy * 0.45 * (a.mean(2, keepdims=True) / 80 + .5)
    return pil2surf(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))

def paint_cover(c, surf, cx, cy, w, h, zoom=1.0, panx=0, pany=0, a=1.0):
    sw, sh = surf.get_width(), surf.get_height(); s = max(w / sw, h / sh) * zoom
    c.save(); c.rectangle(cx - w / 2, cy - h / 2, w, h); c.clip()
    c.translate(cx + panx * (sw * s - w) / 2, cy + pany * (sh * s - h) / 2); c.scale(s, s)
    c.set_source_surface(surf, -sw / 2, -sh / 2); c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint_with_alpha(a); c.restore()

def photo_bg(c, key, tl, dur, a=1.0, dark=0.42):
    p = tl / max(dur, .1)
    paint_cover(c, blur_bg(key, dark), W / 2, H / 2, W, H, 1.05 + 0.06 * p, 0, 0, a)

@functools.lru_cache(None)
def shadow(w, h):
    pad = 60; im = Image.new('L', (w + 2 * pad, h + 2 * pad), 0)
    im.paste(200, (pad, pad + 18, pad + w, pad + h + 18)); im = im.filter(ImageFilter.GaussianBlur(26))
    rgba = Image.merge('RGBA', [Image.new('L', im.size, 2), Image.new('L', im.size, 6), Image.new('L', im.size, 14), im])
    return pil2surf(rgba)

def framed(c, key, cx, cy, w, h, tl, dur, a=1.0, rot=0, zoom0=1.02, zoom1=1.12, pan=(0, 0), scale=1.0, tag=None, off=(0, 0)):
    if a <= 0: return
    w, h = int(w), int(h)
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(scale, scale)
    sh = shadow(w, h); c.set_source_surface(sh, -w / 2 - 60, -h / 2 - 60); c.paint_with_alpha(a)
    p = clamp(tl / max(dur, .1)); z = lerp(zoom0, zoom1, p)
    paint_cover(c, photo_surf(key), 0, 0, w, h, z, off[0] + pan[0] * (p - .5) * 2, off[1] + pan[1] * (p - .5) * 2, a)
    c.rectangle(-w / 2, -h / 2, w, h); src(c, LGRAY, .9 * a); c.set_line_width(4); c.stroke()
    if tag: ref_tag(c, w / 2 - 14, h / 2 - 14, a, tag)
    c.restore()

def ref_tag(c, xr, yb, a=1.0, s="Imagen de referencia"):
    font(c, 'montr', 22); tws = c.text_extents(s).x_advance
    rrect(c, xr - tws - 24, yb - 38, tws + 24, 38, 6); src(c, DEEP, .78 * a); c.fill()
    text(c, s, xr - 12, yb - 12, 22, 'montr', LGRAY, 'r', a)

def source_line(c, s, a=1.0, y=1572):
    text(c, s, W / 2, y, 26, 'montr', MGRAY, 'c', a)

def lower_third(c, name, role, t, t0, y=1380, x=70, maxw=None):
    p = eo(prog(t, t0, t0 + .45)); a = prog(t, t0, t0 + .25)
    if a <= 0: return
    font(c, 'mont', 46); nw = c.text_extents(name).x_advance
    font(c, 'osw', 32); rw = c.text_extents(role.upper()).x_advance
    bw = max(nw, rw) + 70; bw = min(bw, maxw) if maxw else bw
    c.save(); c.rectangle(x, y - 10, (bw + 20) * p, 150); c.clip()
    rrect(c, x, y, bw, 128, 4); src(c, NAVY, .92); c.fill()
    c.rectangle(x, y, 10, 128); src(c, RED); c.fill()
    text(c, name, x + 34, y + 58, 46, 'mont', WHITE, 'l', a)
    text(c, role.upper(), x + 34, y + 106, 32, 'osw', LGRAY, 'l', a, spacing=1.5)
    c.restore()

# ---------- fondos y acabado ----------
def make_vbg():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *DEEP[:3]); g.add_color_stop_rgb(.5, *NAVY[:3]); g.add_color_stop_rgb(1, *DEEP[:3])
    c.set_source(g); c.paint()
    r = cairo.RadialGradient(W / 2, H * .5, 50, W / 2, H * .5, 1000); r.add_color_stop_rgba(0, *NAVY2[:3], .9); r.add_color_stop_rgba(1, *NAVY2[:3], 0)
    c.set_source(r); c.paint()
    c.set_line_width(1)
    for x in range(0, W + 1, 90): c.move_to(x, 0); c.line_to(x, H)
    for y in range(0, H + 1, 90): c.move_to(0, y); c.line_to(W, y)
    c.set_source_rgba(.55, .65, .85, .045); c.stroke()
    return s
VBG = make_vbg()
def vbg(c, t, a=1.0):
    c.save(); c.translate(-20 * math.sin(t * .1), -30 * math.cos(t * .08)); c.scale(1.04, 1.04)
    c.set_source_surface(VBG, -10, -10); c.paint_with_alpha(a); c.restore()

def make_vignette():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    c.scale(1, H / W * .8)
    r = cairo.RadialGradient(W / 2, W / 2 / .8, W * .3, W / 2, W / 2 / .8, W * .8)
    r.add_color_stop_rgba(0, 0, 0, 0, 0); r.add_color_stop_rgba(.6, 0.0, 0.01, 0.03, .35); r.add_color_stop_rgba(1, 0.0, 0.01, 0.03, .82)
    c.set_source(r); c.paint(); return s
VIG = make_vignette()
rng = np.random.default_rng(3)
GRAIN = [rng.normal(0, 7.5, (H // 2, W // 2)).astype(np.int16).repeat(2, 0).repeat(2, 1)[..., None] for _ in range(8)]

# ---------- subtítulos ----------
WORDS = json.load(open(BASE + "/work/words.json"))
def clean(w):
    return w.strip(' .,;:').upper()
def build_groups():
    gs, cur = [], []
    for i, w in enumerate(WORDS):
        cur.append(i)
        chars = sum(len(clean(WORDS[j]['w'])) + 1 for j in cur)
        end_p = w['w'][-1] in '.,?:;'
        nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
        gap = (nxt['s'] - w['e']) if nxt else 9
        if end_p or len(cur) >= 4 or chars >= 17 or gap > .45:
            gs.append(cur); cur = []
    if cur: gs.append(cur)
    return gs
GROUPS = build_groups()
def subtitles(c, t):
    for gi, g in enumerate(GROUPS):
        st = WORDS[g[0]]['s'] - .05
        nst = WORDS[GROUPS[gi + 1][0]]['s'] - .05 if gi + 1 < len(GROUPS) else VDUR
        en = min(nst, WORDS[g[-1]]['e'] + .6)
        if st <= t < en: break
    else: return
    words = [clean(WORDS[j]['w']) for j in g]
    active = None
    for j in g:
        nxt = WORDS[j + 1]['s'] if j + 1 < len(WORDS) else 99
        if WORDS[j]['s'] - .03 <= t < max(nxt - .03, WORDS[j]['s'] + .1): active = j
    size = 70; font(c, 'mont', size); sp = c.text_extents(' ').x_advance + 16
    ws = [c.text_extents(w).x_advance for w in words]
    # partir en líneas de máx 940 px
    lines, line, lw = [], [], 0
    for k, w in enumerate(ws):
        if line and lw + sp + w > 940: lines.append(line); line, lw = [], 0
        lw = lw + (sp if line else 0) + w; line.append(k)
    lines.append(line)
    pin = eback(prog(t, st, st + .18), 1.4); a = prog(t, st, st + .1)
    y0 = 300 - (len(lines) - 1) * 44
    for li, ln in enumerate(lines):
        total = sum(ws[k] for k in ln) + sp * (len(ln) - 1); x = W / 2 - total / 2; y = y0 + li * 88
        for k in ln:
            isact = g[k] == active
            col = RED if isact else WHITE
            c.save(); cx = x + ws[k] / 2
            sc = (0.85 + 0.15 * pin) * (1.04 if isact else 1.0)
            c.translate(cx, y - 25); c.scale(sc, sc); c.translate(-cx, -(y - 25))
            text(c, words[k], x, y, size, 'mont', col, 'l', a, stroke=14, scol=INK)
            c.restore(); x += ws[k] + sp

# ---------- piezas vectoriales ----------
def red_x(c, cx, cy, s, p, lw=26):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(lw); src(c, RED)
    p1, p2 = eo(prog(p, 0, .5)), eo(prog(p, .5, 1))
    if p1 > 0: c.move_to(cx - s, cy - s); c.line_to(cx - s + 2 * s * p1, cy - s + 2 * s * p1); c.stroke()
    if p2 > 0: c.move_to(cx + s, cy - s); c.line_to(cx + s - 2 * s * p2, cy - s + 2 * s * p2); c.stroke()

def padlock(c, cx, cy, s, close, a=1.0):
    c.save(); c.translate(cx, cy); c.scale(s, s)
    lift = (1 - close) * 70
    c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_BUTT); src(c, LGRAY, a)
    c.new_path(); c.move_to(-62, -20 - lift); c.line_to(-62, -80 - lift); c.arc(0, -80 - lift, 62, math.pi, 2 * math.pi)
    c.line_to(62, -20 - lift - (1 - close) * 45); c.stroke()
    rrect(c, -110, -30, 220, 190, 22); src(c, RED, a); c.fill_preserve(); src(c, INK, .5 * a); c.set_line_width(4); c.stroke()
    c.arc(0, 45, 22, 0, 2 * math.pi); src(c, INK, .85 * a); c.fill()
    c.rectangle(-9, 50, 18, 55); c.fill()
    c.restore()

def person(c, x, y, s, col, a=1.0):
    src(c, col, a); c.arc(x, y - s * .55, s * .28, 0, 2 * math.pi); c.fill()
    c.new_path(); c.move_to(x - s * .5, y + s * .5); c.curve_to(x - s * .5, y - s * .2, x + s * .5, y - s * .2, x + s * .5, y + s * .5); c.close_path(); c.fill()

def stamp(c, s, cx, cy, size, t, t0, rot=-.12, col=RED, sub=None):
    p = prog(t, t0, t0 + .22)
    if p <= 0: return
    sc = lerp(2.4, 1.0, eo(p)); a = p
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(sc, sc)
    font(c, 'anton', size); tws = c.text_extents(s).x_advance
    bh = size * 1.25 + (size * .5 if sub else 0)
    rrect(c, -tws / 2 - 34, -bh / 2, tws + 68, bh, 10); src(c, col, a); c.set_line_width(9); c.stroke()
    rrect(c, -tws / 2 - 22, -bh / 2 + 12, tws + 44, bh - 24, 6); src(c, DEEP, .55 * a); c.fill()
    text(c, s, 0, size * .36 - (size * .22 if sub else 0), size, 'anton', col, 'c', a)
    if sub: text(c, sub, 0, size * .36 + size * .38, size * .32, 'osw', col, 'c', a, spacing=2)
    c.restore()

def chip(c, s, cx, cy, size, a, fill=RED, col=WHITE, f='osw'):
    if a <= 0: return
    font(c, f, size); tws = c.text_extents(s).x_advance
    rrect(c, cx - tws / 2 - 26, cy - size * .85, tws + 52, size * 1.45, 6); src(c, fill, a); c.fill()
    text(c, s, cx, cy + size * .3, size, f, col, 'c', a)

def big_counter(c, t, cx, cy, steps, label, sub, tlabel, maxseg):
    # steps: [(tiempo, valor)] ; rueda vertical tipo tragamonedas entre valores
    vals = [v for _, v in steps]; cur = 0; rollp = 1.0
    for i, (ts, v) in enumerate(steps):
        if t >= ts: cur = i; rollp = eo(prog(t, ts, ts + .28))
    if t < steps[0][0]: return
    a0 = prog(t, steps[0][0] - .1, steps[0][0] + .15)
    text(c, label, cx, cy - 330, 46, 'osw', LGRAY, 'c', a0, spacing=6)
    size = 470
    c.save(); c.rectangle(0, cy - 380 + 80, W, 470); c.clip()
    newv, oldv = vals[cur], vals[cur - 1] if cur > 0 else None
    off = (1 - rollp) * 420
    col = RED if cur == len(vals) - 1 and len(vals) > 1 else WHITE
    if oldv is not None and rollp < 1:
        text(c, str(oldv), cx, cy + 160 - rollp * 420, size, 'anton', WHITE, 'c', 1 - rollp)
    text(c, str(newv), cx, cy + 160 + off, size, 'anton', col, 'c', a0)
    c.restore()
    text(c, sub, cx, cy + 290, 96, 'anton', WHITE, 'c', prog(t, tlabel, tlabel + .2), spacing=8)
    # barra de segmentos (años)
    n = vals[cur] if cur < len(vals) else vals[-1]; segw = 104; gap = 14; tot = maxseg * segw + (maxseg - 1) * gap
    x0 = cx - tot / 2; y = cy + 370
    for k in range(maxseg):
        on = k < n; last = k == n - 1 and cur > 0
        rrect(c, x0 + k * (segw + gap), y, segw, 26, 5)
        if on: src(c, RED if last else LGRAY, a0 * (rollp if last else 1)); c.fill()
        else: src(c, MGRAY, .25 * a0); c.fill()
    for k in range(maxseg):
        text(c, str(k + 1), x0 + k * (segw + gap) + segw / 2, y + 70, 30, 'osw', MGRAY, 'c', a0 * .8)

# mapa
GEO = json.load(open(BASE + "/data/ca.json")); USA = json.load(open(BASE + "/data/us.json"))
def map_tx(lon, lat, view):
    (lx0, lx1, ly0, ly1) = view; k = math.cos(math.radians(13))
    sx = W / ((lx1 - lx0) * k); x = (lon - lx0) * k * sx; y = H / 2 - (lat - (ly0 + ly1) / 2) * sx
    return x, y
def draw_map(c, view, t, hl):
    for name, polys in GEO.items():
        for poly in polys:
            c.new_path()
            for i, (lo, la) in enumerate(poly):
                x, y = map_tx(lo, la, view); (c.move_to if i == 0 else c.line_to)(x, y)
            c.close_path()
            if name == 'Nicaragua':
                src(c, RED, hl); c.fill_preserve(); src(c, NAVY2, 1 - hl); c.fill_preserve()
                src(c, WHITE, .9); c.set_line_width(3); c.stroke()
            else:
                src(c, NAVY2, .95); c.fill_preserve(); src(c, hexc('3A5A8A'), .9); c.set_line_width(2); c.stroke()

# ---------- ESCENAS ----------
def sc_calendar(c, t):
    vbg(c, t)
    T0 = 0.0; drop = eback(prog(t, 0, .7), 1.2); shake = math.sin(t * 60) * 8 * (1 - prog(t, 5.96, 6.3)) * (t > 5.96)
    cx, cy = W / 2 + shake, lerp(-700, 990, drop); w, h = 820, 860
    c.save(); c.translate(cx, cy); c.rotate(lerp(-.15, -.02, drop))
    sh = shadow(w, h); c.set_source_surface(sh, -w / 2 - 60, -h / 2 - 60); c.paint()
    rrect(c, -w / 2, -h / 2, w, h, 26); src(c, NAVY2); c.fill_preserve(); src(c, hexc('3A5A8A')); c.set_line_width(3); c.stroke()
    c.save(); rrect(c, -w / 2, -h / 2, w, h, 26); c.clip(); c.rectangle(-w / 2, -h / 2, w, 230); src(c, RED); c.fill(); c.restore()
    for k in (-1, 1):  # anillas
        rrect(c, k * 230 - 16, -h / 2 - 50, 32, 90, 16); src(c, LGRAY); c.fill()
    months = ['AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE']; mi = min(3, int(prog(t, .1, 1.0) * 4))
    text(c, months[mi], 0, -h / 2 + 125, 104, 'anton', WHITE, 'c', spacing=4)
    text(c, '2026', 0, -h / 2 + 200, 56, 'osw', WHITE, 'c', .9, spacing=10)
    days = 'LMMJVSD'; gx0, gw = -w / 2 + 60, (w - 120) / 7
    for i, d in enumerate(days): text(c, d, gx0 + gw * (i + .5), -h / 2 + 300, 38, 'osw', MGRAY, 'c')
    # noviembre 2026: el 1 cae domingo
    for day in range(1, 31):
        idx = day - 1 + 6; r, col = idx // 7, idx % 7
        text(c, str(day), gx0 + gw * (col + .5), -h / 2 + 385 + r * 88, 46, 'mont', LGRAY if col < 6 else WHITE, 'c', .92)
    c.restore()
    text(c, 'EL MES DE LAS ELECCIONES', W / 2, 1530, 50, 'osw', LGRAY, 'c', prog(t, 3.6, 3.9), spacing=4)
    if t > 5.9: red_x(c, cx, cy + 40, 360, prog(t, 5.96, 6.35), 40)

def sc_urna(c, t, t0=6.85):
    tl = t - t0
    paint_cover(c, photo_surf('urna'), W / 2, H / 2, W, H, 1.12 + .05 * tl, -.3 + .1 * tl, 0)
    c.rectangle(0, 0, W, H); src(c, NAVY, .5); c.fill()
    ref_tag(c, W - 40, 1650)
    close = eo(prog(t, 7.3, 7.55)); drop = eback(prog(t, 6.9, 7.3))
    padlock(c, W / 2, lerp(500, 1000, drop), 1.6, close, prog(t, 6.9, 7.05))
    if t > 7.55:
        r = prog(t, 7.55, 8.1); c.arc(W / 2, 1000, 200 + 260 * r, 0, 2 * math.pi); src(c, RED, .5 * (1 - r)); c.set_line_width(8); c.stroke()

def sc_map(c, t, t0=8.22, t1=11.84):
    vbg(c, t)
    far = (-94.5, -75.5, 5, 20); near = (-90.3, -80.4, 9.2, 16.2)
    z = eio(prog(t, 9.1, 11.0)); view = tuple(lerp(a, b, z) for a, b in zip(far, near))
    hl = prog(t, 8.5, 9.0) * (0.8 + 0.2 * math.sin(t * 5))
    c.save(); c.translate(0, -60); draw_map(c, view, t, hl)
    # etiquetas
    for name, lo, la in [('MÉXICO', -91.6, 17.6), ('GUATEMALA', -90.3, 15.4), ('HONDURAS', -86.8, 14.75), ('EL SALVADOR', -89.0, 13.2), ('COSTA RICA', -84.0, 9.8), ('PANAMÁ', -80.3, 8.4), ('COLOMBIA', -75.8, 6.5), ('CUBA', -79.0, 21.8)]:
        x, y = map_tx(lo, la, view); text(c, name, x, y, 30, 'osw', MGRAY, 'c', .85 * (1 - z * .4), spacing=2)
    x, y = map_tx(-85.0, 12.75, view)
    text(c, 'NICARAGUA', x, y, lerp(40, 92, z), 'anton', WHITE, 'c', prog(t, 8.5, 8.9), stroke=10, scol=INK, spacing=3)
    c.restore()
    # tarjeta reforma
    a = prog(t, 8.35, 8.65); p = eo(a)
    c.save(); c.translate(0, (1 - p) * 60)
    rrect(c, 90, 1270, 900, 210, 10); src(c, DEEP, .9 * a); c.fill_preserve(); src(c, LGRAY, .4 * a); c.set_line_width(2); c.stroke()
    c.rectangle(90, 1270, 12, 210); src(c, RED, a); c.fill()
    text(c, 'ENERO 2025', 140, 1345, 46, 'osw', RED, 'l', a, spacing=4)
    text(c, 'Reforma a la Constitución', 140, 1420, 56, 'mont', WHITE, 'l', prog(t, 10.4, 10.7))
    c.restore()
    source_line(c, 'Fuente: AP / EFE', prog(t, 8.6, 9.0))

def sc_counter56(c, t):
    vbg(c, t)
    big_counter(c, t, W / 2, 960, [(12.0, 5), (14.48, 6)], 'PERIODO PRESIDENCIAL', 'AÑOS', 14.84, 6)
    text(c, '5  →  6', W / 2, 1530, 60, 'anton', LGRAY, 'c', prog(t, 14.5, 14.8), spacing=4)
    source_line(c, 'Fuente: AP / EFE', 1)

def sc_copres(c, t, t0=15.24, t1=20.8):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'ortega', tl, dur)
    pm = eo(prog(t, 15.6, 16.2)); po = eo(prog(t, 17.9, 18.5))
    framed(c, 'ortega', 290 - (1 - po) * 400, 930, 450, 600, tl, dur, po, rot=-.03, pan=(0, -.2))
    framed(c, 'murillo', 790 + (1 - pm) * 400, 930, 450, 600, tl, dur, pm, rot=.03, pan=(.1, 0))
    def lt(x, name, role, ta):
        a = prog(t, ta, ta + .3); p = eo(a)
        if a <= 0: return
        c.save(); c.rectangle(x - 240, 1260, 480 * p, 150); c.clip()
        rrect(c, x - 235, 1270, 470, 130, 4); src(c, NAVY, .93); c.fill(); c.rectangle(x - 235, 1270, 10, 130); src(c, RED); c.fill()
        text(c, name, x - 205, 1325, 40, 'mont', WHITE, 'l', a); text(c, role, x - 205, 1375, 30, 'osw', LGRAY, 'l', a, spacing=2)
        c.restore()
    lt(290, 'Daniel Ortega', 'COPRESIDENTE', 18.3)
    lt(790, 'Rosario Murillo', 'COPRESIDENTA', 16.45)
    if t > 19.5: chip(c, 'ESPOSOS · COPRESIDENTES', W / 2, 560, 44, prog(t, 19.5, 19.8))
    elif t > 17.5: chip(c, 'ESPOSA DE DANIEL ORTEGA', W / 2, 560, 44, prog(t, 17.6, 17.9) , fill=NAVY2)
    source_line(c, 'Fuente: AP / EFE', 1, 1490)

def sc_timeline(c, t, years=(2025, 2026, 2027, 2028)):
    vbg(c, t)
    y = 1000; x0, x1 = 110, 970; p = eo(prog(t, 20.85, 21.5))
    text(c, 'ELECCIONES PRESIDENCIALES', W / 2, 640, 54, 'osw', LGRAY, 'c', prog(t, 20.9, 21.2), spacing=4)
    c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); src(c, LGRAY, .8)
    c.move_to(x0, y); c.line_to(lerp(x0, x1, p), y); c.stroke()
    xs = [lerp(x0 + 60, x1 - 60, i / 3) for i in range(4)]
    for i, (yr, x) in enumerate(zip(years, xs)):
        a = prog(t, 20.9 + i * .12, 21.2 + i * .12)
        is27 = yr == 2027; on27 = prog(t, 22.26, 22.45)
        r = 22 + (14 * eback(on27) if is27 else 0)
        c.arc(x, y, r, 0, 2 * math.pi); src(c, RED if (is27 and on27 > 0) else NAVY2, a); c.fill_preserve(); src(c, LGRAY, a); c.set_line_width(5); c.stroke()
        col = RED if (is27 and on27 > 0) else WHITE
        text(c, str(yr), x, y + 120, 64 if yr in (2026, 2027) else 48, 'anton', col, 'c', a * (1 if yr in (2026, 2027) else .55))
    # 2026 tachado
    x26 = xs[1]; sp = eo(prog(t, 21.6, 21.9))
    if sp > 0:
        c.set_line_width(12); src(c, RED); c.move_to(x26 - 90, y + 98); c.line_to(x26 - 90 + 180 * sp, y + 72); c.stroke()
        text(c, 'NOVIEMBRE', x26, y - 70, 34, 'osw', MGRAY, 'c', 1, spacing=3)
    # flecha que salta 2026 -> 2027
    ap = eo(prog(t, 21.85, 22.26))
    if ap > 0:
        xa, xb = x26, xs[2]; mx, my = (xa + xb) / 2, y - 260
        n = 40; c.new_path()
        for k in range(int(n * ap) + 1):
            u = k / n; bx = (1 - u) ** 2 * xa + 2 * (1 - u) * u * mx + u * u * xb; by = (1 - u) ** 2 * (y - 40) + 2 * (1 - u) * u * my + u * u * (y - 40)
            (c.move_to if k == 0 else c.line_to)(bx, by)
        src(c, RED); c.set_line_width(10); c.stroke()
        if ap >= 1:
            c.move_to(xb, y - 36); c.line_to(xb - 36, y - 80); c.line_to(xb + 12, y - 92); c.close_path(); c.fill()
    if t > 22.3: chip(c, 'ELECCIONES MOVIDAS A 2027', W / 2, 1380, 46, prog(t, 22.3, 22.6))

def sc_julio(c, t, t0=23.56, t1=28.1):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'ortega', tl, dur)
    framed(c, 'ortega', W / 2, 900, 640, 800, tl, dur, prog(t, t0, t0 + .3), zoom0=1.05, zoom1=1.2, pan=(0, -.3))
    chip(c, 'JULIO 2026', W / 2, 520, 48, prog(t, 23.85, 24.1))
    # multitud
    for k in range(9):
        a = prog(t, 25.1 + k * .05, 25.3 + k * .05); x = W / 2 - 4 * 70 + k * 70
        person(c, x, 1250 + (k % 2) * 10, 54, LGRAY, a * .9)
    text(c, 'FRENTE A MILES DE SEGUIDORES', W / 2, 1355, 40, 'osw', WHITE, 'c', prog(t, 25.2, 25.5), stroke=8, scol=INK, spacing=3)
    lower_third(c, 'Daniel Ortega', 'Copresidente de Nicaragua', t, 26.5, y=1420)

QUOTE = '«Aquí no volverán a haber elecciones.»'
def sc_quote(c, t, t0=28.1):
    c.set_source_rgb(*DEEP[:3]); c.paint(); vbg(c, t, .35)
    a = prog(t, t0, t0 + .2)
    cx, cy, w, h = W / 2, 980, 940, 720
    c.save(); c.translate(0, (1 - eo(a)) * 40)
    rrect(c, cx - w / 2, cy - h / 2, w, h, 12); src(c, NAVY, .95 * a); c.fill_preserve(); src(c, LGRAY, .35 * a); c.set_line_width(2); c.stroke()
    c.rectangle(cx - w / 2, cy - h / 2, w, 10); src(c, RED, a); c.fill()
    text(c, '“', cx - w / 2 + 90, cy - h / 2 + 230, 300, 'play', RED, 'c', a)
    # máquina de escribir sincronizada con las palabras (28.22 -> 29.9)
    n = len(QUOTE); k = int(n * prog(t, 28.2, 29.95))
    shown = QUOTE[:k]
    lines = ['«Aquí no volverán', 'a haber', 'elecciones.»']; acc = 0; yy = cy - 80
    for ln in lines:
        part = shown[acc:acc + len(ln)]; acc += len(ln) + 1
        text(c, part, cx - w / 2 + 80, yy, 86, 'play', WHITE, 'l', a); yy += 112
    if k < n and int(t * 4) % 2 == 0:
        pass
    text(c, '— Daniel Ortega', cx - w / 2 + 80, cy + h / 2 - 110, 44, 'mont', LGRAY, 'l', prog(t, 29.9, 30.2))
    text(c, 'Discurso ante seguidores · julio de 2026', cx - w / 2 + 80, cy + h / 2 - 55, 28, 'montr', MGRAY, 'l', prog(t, 30.0, 30.3))
    c.restore()

def sc_sept(c, t, t0=30.82):
    vbg(c, t)
    a = prog(t, t0, t0 + .3); p = eo(a)
    c.save(); c.translate(W / 2, 980 + (1 - p) * 120); c.rotate(-.04)
    w, h = 700, 880
    sh = shadow(w, h); c.set_source_surface(sh, -w / 2 - 60, -h / 2 - 60); c.paint_with_alpha(a)
    rrect(c, -w / 2, -h / 2, w, h, 8); src(c, NAVY2, a); c.fill_preserve(); src(c, hexc('3A5A8A'), a); c.set_line_width(3); c.stroke()
    text(c, 'REPÚBLICA DE NICARAGUA', 0, -h / 2 + 90, 34, 'osw', MGRAY, 'c', a, spacing=4)
    text(c, 'REFORMA', 0, -h / 2 + 200, 96, 'anton', WHITE, 'c', a, spacing=4)
    text(c, 'CONSTITUCIONAL', 0, -h / 2 + 270, 52, 'osw', LGRAY, 'c', a, spacing=6)
    for i in range(9):
        lp = prog(t, 31.2 + i * .12, 31.5 + i * .12); ww = (520 if i % 3 != 2 else 340) * lp
        rrect(c, -260, -h / 2 + 340 + i * 44, ww, 14, 7); src(c, MGRAY, .45 * a); c.fill()
    c.restore()
    chip(c, 'SEPTIEMBRE 2026', W / 2, 520, 50, prog(t, 30.95, 31.25))
    stamp(c, 'APROBADA', W / 2 + 40, 1230, 110, t, 33.34, rot=-.14, sub='EN PRIMERA VOTACIÓN')

def sc_seven(c, t):
    vbg(c, t)
    big_counter(c, t, W / 2, 960, [(35.25, 5), (35.75, 6), (36.26, 7)], 'NUEVOS MANDATOS', 'AÑOS', 36.56, 7)
    text(c, 'ANTES 5  ·  LUEGO 6  ·  AHORA 7', W / 2, 1530, 44, 'osw', LGRAY, 'c', prog(t, 36.4, 36.7), spacing=3)

def sc_candid(c, t, t0=37.4):
    vbg(c, t)
    text(c, 'CANDIDATURAS', W / 2, 600, 70, 'anton', WHITE, 'c', prog(t, t0, t0 + .25), spacing=6)
    for i in range(3):
        x = W / 2 + (i - 1) * 310; y = 900; a = prog(t, t0 + i * .1, t0 + .25 + i * .1); p = eo(a)
        c.save(); c.translate(x, y + (1 - p) * 60)
        rrect(c, -130, -170, 260, 340, 14); src(c, NAVY2, a); c.fill_preserve(); src(c, hexc('3A5A8A'), a); c.set_line_width(3); c.stroke()
        person(c, 0, -10, 150, MGRAY, a)
        rrect(c, -90, 110, 180, 18, 9); src(c, MGRAY, .5 * a); c.fill()
        c.restore()
        xp = prog(t, 37.62 + i * .15, 38.0 + i * .15)
        if xp > 0: red_x(c, x, y, 120, xp, 20)
    text(c, 'FUERA', W / 2, 1180, 90, 'anton', RED, 'c', prog(t, 38.1, 38.3), spacing=10)
    stamp(c, '«TRAIDORES A LA PATRIA»', W / 2, 1360, 78, t, 40.44, rot=-.05)
    text(c, 'Así llama el gobierno a sus opositores', W / 2, 1520, 36, 'montr', LGRAY, 'c', prog(t, 40.9, 41.2))

def sc_452(c, t, t0=42.1, t1=46.8):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'pasaporte', tl, dur, dark=.35)
    framed(c, 'pasaporte', W / 2, 760, 560, 490, tl, dur, prog(t, t0, t0 + .3), tag="Imagen de referencia", pan=(.2, 0))
    v = int(round(452 * eo(prog(t, 42.35, 43.9))))
    a = prog(t, 42.2, 42.4)
    text(c, 'AL MENOS', W / 2, 1110, 46, 'osw', LGRAY, 'c', a, spacing=6)
    land = prog(t, 43.9, 44.15); sc = 1 + .12 * math.sin(math.pi * land)
    c.save(); c.translate(W / 2, 1330); c.scale(sc, sc)
    text(c, str(v), 0, 0, 260, 'anton', RED if v == 452 else WHITE, 'c', a, stroke=10, scol=INK)
    c.restore()
    text(c, 'OPOSITORES', W / 2, 1420, 64, 'anton', WHITE, 'c', prog(t, 44.2, 44.45), spacing=6)
    text(c, 'SIN NACIONALIDAD', W / 2, 1495, 50, 'osw', RED, 'c', prog(t, 45.6, 45.9), spacing=5)

def sc_2021(c, t, t0=46.8):
    vbg(c, t)
    chip(c, 'ELECCIONES 2021', W / 2, 520, 52, prog(t, 46.9, 47.2))
    cols, sz = 8, 104; x0 = W / 2 - (cols - 1) * sz / 2; y0 = 690
    for i in range(39):
        r, cl = divmod(i, cols); a = prog(t, 48.3 + i * .05, 48.5 + i * .05)
        x, y = x0 + cl * sz, y0 + r * 120
        person(c, x, y, 70, hexc('6F86A8'), a)
        bp = prog(t, 50.3 + (i % 8) * .02, 50.55)
        if bp > 0:  # barrotes
            c.set_line_width(6); src(c, LGRAY, bp)
            for b in (-28, -9, 9, 28): c.move_to(x + b, y - 55); c.line_to(x + b, y - 55 + 110 * eo(bp)); c.stroke()
    a = prog(t, 50.45, 50.6); sc = 1 + .15 * math.sin(math.pi * prog(t, 50.5, 50.75))
    c.save(); c.translate(W / 2, 1450); c.scale(sc, sc)
    text(c, 'AL MENOS 39', 0, 0, 150, 'anton', RED, 'c', a, stroke=10, scol=INK, spacing=3); c.restore()
    text(c, 'OPOSITORES DETENIDOS', W / 2, 1545, 56, 'anton', WHITE, 'c', prog(t, 51.4, 51.7), spacing=5)

def sc_usa(c, t, t0=53.25):
    vbg(c, t)
    a = prog(t, t0, t0 + .4); p = eo(prog(t, t0, t0 + 1.5))
    lx0, lx1, ly0, ly1 = -126, -66, 24, 50
    s = 940 / (lx1 - lx0); k = math.cos(math.radians(38))
    c.save(); c.translate(W / 2, 920); c.scale(1 + .04 * p, 1 + .04 * p)
    c.new_path()
    for i, (lo, la) in enumerate(USA):
        x = (lo - (lx0 + lx1) / 2) * s * k * 1.25; y = -(la - (ly0 + ly1) / 2) * s
        (c.move_to if i == 0 else c.line_to)(x, y)
    c.close_path(); src(c, NAVY2, a); c.fill_preserve(); src(c, LGRAY, .8 * a); c.set_line_width(3); c.stroke()
    c.restore()
    text(c, 'ESTADOS UNIDOS', W / 2, 640, 84, 'anton', WHITE, 'c', a, spacing=6)
    stamp(c, 'NO RECONOCE', W / 2, 930, 120, t, 54.48, rot=-.1, sub='SU PRESIDENCIA')

def sc_curioso(c, t, t0=56.1):
    c.set_source_rgb(*DEEP[:3]); c.paint(); vbg(c, t, .5 * prog(t, 56.6, 57.2))
    a = prog(t, 56.2, 56.6)
    # lupa (marca)
    c.save(); c.translate(W / 2, 900); s = 1 + .05 * math.sin(t * 3); c.scale(s, s)
    c.arc(0, 0, 150, 0, 2 * math.pi); src(c, WHITE, a); c.set_line_width(34); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(56); src(c, RED, a); c.move_to(118, 118); c.line_to(250, 250); c.stroke()
    text(c, '?', 0, 75, 210, 'anton', RED, 'c', prog(t, 56.9, 57.2))
    c.restore()
    sp = lerp(40, 6, eo(prog(t, 56.6, 57.4)))
    text(c, 'LO MÁS', W / 2, 1300, 80, 'osw', LGRAY, 'c', prog(t, 56.68, 56.95), spacing=sp)
    text(c, 'CURIOSO', W / 2, 1460, 170, 'anton', WHITE, 'c', prog(t, 57.15, 57.35), spacing=sp)

def sc_rev(c, t, t0=57.95, t1=60.1):
    tl = t - t0; dur = 4.0
    photo_bg(c, 'rev', tl, dur)
    framed(c, 'rev', W / 2, 920, 960, 640, tl, dur, prog(t, t0, t0 + .3), pan=(.3, 0))
    chip(c, '1979', W / 2, 520, 60, prog(t, 58.1, 58.4))
    lower_third(c, 'Revolución Sandinista', 'Managua · julio de 1979', t, 58.3, y=1330)

def sc_somoza(c, t, t0=60.1, t1=65.0):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'somoza1936', tl, dur)
    framed(c, 'somoza1936', 380, 760, 560, 400, tl, dur, prog(t, t0, t0 + .3), rot=-.04, pan=(.3, 0))
    framed(c, 'somoza', 720, 1040, 460, 425, tl, dur, prog(t, 61.5, 61.8), rot=.04, scale=lerp(1.2, 1, eo(prog(t, 61.5, 61.8))))
    text(c, 'DINASTÍA SOMOZA', W / 2, 560, 84, 'anton', WHITE, 'c', prog(t, 60.1, 60.4), stroke=10, scol=INK, spacing=4)
    # línea de tiempo 1936 -> 1979
    y = 1390; x0, x1 = 150, 930; p = eo(prog(t, 62.2, 63.6))
    c.set_line_width(10); c.set_line_cap(cairo.LINE_CAP_ROUND); src(c, RED); c.move_to(x0, y); c.line_to(lerp(x0, x1, p), y); c.stroke()
    for x, yr, tt in [(x0, '1936', 62.2), (x1, '1979', 63.6)]:
        a = prog(t, tt, tt + .2); c.arc(x, y, 18, 0, 2 * math.pi); src(c, WHITE, a); c.fill()
        text(c, yr, x, y + 80, 56, 'anton', WHITE, 'c', a)
    v = int(round(43 * eo(prog(t, 62.3, 63.82))))
    if t > 62.3:
        sc = 1 + .15 * math.sin(math.pi * prog(t, 63.82, 64.1))
        c.save(); c.translate(W / 2, y - 40); c.scale(sc, sc)
        text(c, f'+40 AÑOS' if t >= 63.82 else f'{v} AÑOS', 0, 0, 90, 'anton', WHITE, 'c', 1, stroke=10, scol=INK, spacing=3); c.restore()
    text(c, 'La familia gobernó Nicaragua 1936–1979', W / 2, 1560, 32, 'montr', LGRAY, 'c', prog(t, 61.6, 61.9))

def sc_hoy(c, t, t0=65.0, t1=69.15):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'murillo', tl, dur)
    framed(c, 'ortega', 330, 900, 470, 600, tl, dur, prog(t, t0, t0 + .3), rot=-.035)
    framed(c, 'murillo', 760, 960, 450, 560, tl, dur, prog(t, t0 + .15, t0 + .45), rot=.035)
    chip(c, 'HOY', W / 2, 520, 60, prog(t, 65.1, 65.4))
    text(c, 'LA OPOSICIÓN LO ACUSA DE', W / 2, 1330, 42, 'osw', LGRAY, 'c', prog(t, 65.8, 66.1), stroke=8, scol=INK, spacing=3)
    stamp(c, '¿DINASTÍA ORTEGA-MURILLO?', W / 2, 1450, 68, t, 68.0, rot=-.03)

def sc_mirror(c, t, t0=69.15, t1=73.8):
    tl = t - t0; dur = t1 - t0
    c.set_source_rgb(*DEEP[:3]); c.paint()
    # mitad superior: 1979 ; inferior: hoy
    framed(c, 'revb', W / 2, 760, 900, 520, tl, dur, prog(t, t0, t0 + .3), pan=(.3, 0))
    framed(c, 'ortega', W / 2, 1290, 900, 440, tl, dur, prog(t, 71.3, 71.6), zoom0=1.0, zoom1=1.06, pan=(0, .1), off=(0, .55))
    chip(c, '1979 · CONTRA EL DICTADOR', W / 2, 520, 40, prog(t, 69.4, 69.7))
    chip(c, 'HOY', 190, 1110, 40, prog(t, 71.4, 71.7))
    p = eo(prog(t, 71.2, 71.6)); c.set_line_width(6); src(c, RED); c.move_to(90, 1030); c.line_to(90 + 900 * p, 1030); c.stroke()
    q = prog(t, 73.0, 73.3)
    if q > 0:
        c.rectangle(0, 0, W, H); src(c, DEEP, .55 * q); c.fill()
        sc = lerp(2.0, 1.0, eo(q)); c.save(); c.translate(W / 2, 1180); c.scale(sc, sc)
        text(c, '?', 0, 0, 640, 'anton', RED, 'c', q, stroke=14, scol=INK); c.restore()

def sc_cta(c, t, t0=73.8, t1=78.03):
    tl = t - t0; dur = t1 - t0
    photo_bg(c, 'urna', tl, dur, dark=.35)
    framed(c, 'urna', W / 2, 820, 800, 560, tl, dur, prog(t, t0, t0 + .3), tag="Imagen de referencia")
    text(c, '¿VOLVERÁ A VOTAR', W / 2, 1250, 100, 'anton', WHITE, 'c', prog(t, 74.3, 74.6), stroke=10, scol=INK, spacing=3)
    text(c, 'NICARAGUA?', W / 2, 1370, 110, 'anton', RED, 'c', prog(t, 74.5, 74.8), stroke=10, scol=INK, spacing=3)
    a = prog(t, 76.5, 76.75); p = eback(a)
    if a > 0:
        c.save(); c.translate(W / 2, 1520); c.scale(p, p)
        rrect(c, -330, -60, 660, 110, 55); src(c, RED); c.fill()
        c.move_to(-200, 45); c.line_to(-240, 90); c.line_to(-160, 45); c.close_path(); c.fill()
        text(c, 'TE LEO EN LOS COMENTARIOS', 0, 14, 40, 'osw', WHITE, 'c', 1, spacing=2)
        c.restore()

SCENES = [  # (inicio, función)
    (0.0, sc_calendar), (6.85, sc_urna), (8.22, sc_map), (11.84, sc_counter56), (15.24, sc_copres),
    (20.8, sc_timeline), (23.56, sc_julio), (28.1, sc_quote), (30.82, sc_sept), (35.2, sc_seven),
    (37.4, sc_candid), (42.1, sc_452), (46.8, sc_2021), (53.25, sc_usa), (56.1, sc_curioso),
    (57.95, sc_rev), (60.1, sc_somoza), (65.0, sc_hoy), (69.15, sc_mirror), (73.8, sc_cta)]
XF = 0.22
CUTS_HARD = {7.44}

def scene_at(t):
    idx = max(i for i, (s, _) in enumerate(SCENES) if s <= t); return idx

def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    c.set_source_rgb(*DEEP[:3]); c.paint()
    i = scene_at(t); s0, fn = SCENES[i]; p = prog(t, s0, s0 + XF)
    if i > 0 and p < 1:
        c.push_group(); SCENES[i - 1][1](c, t); prev = c.pop_group()
        c.save(); c.set_source(prev); c.paint(); c.restore()
        c.push_group(); c.translate((1 - eo(p)) * 90, 0); fn(c, t); new = c.pop_group()
        c.set_source(new); c.paint_with_alpha(p)
    else:
        fn(c, t)
    # flash suave en golpes
    for b in BOOMS:
        fp = prog(t, b, b + .25)
        if 0 < fp < 1: c.rectangle(0, 0, W, H); c.set_source_rgba(.8, .85, 1, .10 * (1 - fp)); c.fill()
    c.set_source_surface(VIG, 0, 0); c.paint()
    subtitles(c, t)
    surf.flush()
    arr = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    arr[..., :3] = np.clip(arr[..., :3].astype(np.int16) + g, 0, 255).astype(np.uint8)
    return arr

CUES = {
    "whoosh": [s for s, _ in SCENES[1:]] ,
    "boom": [5.96, 7.44, 14.48, 22.26, 28.22, 33.34, 36.26, 40.44, 43.9, 50.54, 54.48, 57.22, 63.82, 68.0, 73.0],
    "tick": [[20.8, 23.5], [73.8, 76.4]],
    "type": [[28.22, 29.95, 26], [10.4, 11.7, 9], [31.2, 32.3, 10]],
    "ding": [29.97],
    "riser": [[55.0, 2.2]],
}
BOOMS = CUES["boom"]

if __name__ == '__main__':
    if sys.argv[1] == 'cues':
        json.dump(CUES, open(sys.argv[2], 'w')); sys.exit()
    if sys.argv[1] == 'still':
        for ts in sys.argv[3:]:
            a = frame(float(ts)); Image.fromarray(a[..., [2, 1, 0]]).resize((540, 960)).save(f"{sys.argv[2]}/f_{float(ts):05.2f}.png")
        sys.exit()
    f0, f1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
