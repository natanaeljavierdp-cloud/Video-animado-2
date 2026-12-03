# -*- coding: utf-8 -*-
"""La Ciencia del Remedio - '¿La papa baja la fiebre?' 2D infographic renderer.
pycairo (vector) + Pillow (text, blur) + numpy (grade, grain) -> ffmpeg."""
import json, math, os, sys, subprocess
import numpy as np
import cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
FONT = os.path.join(ROOT, 'fonts', 'Montserrat.ttf')
W, H, FPS = 1080, 1920, 24
DUR = 54.5176
NFRAMES = int(math.ceil(DUR * FPS))
SS = 2  # sprite supersampling

C_BG = '#f3f8ef'; C_G = '#3fa34d'; C_DG = '#1f4d3a'; C_T = '#7fd3c4'; C_R = '#e5482f'
C_INK = '#111111'

def hx(c, a=1.0):
    c = c.lstrip('#'); return (int(c[0:2], 16)/255, int(c[2:4], 16)/255, int(c[4:6], 16)/255, a)
def rgb255(c):
    c = c.lstrip('#'); return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
def col(ctx, c, a=1.0): ctx.set_source_rgba(*hx(c, a))

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lin(t, a, b): return clamp((t-a)/(b-a)) if b != a else float(t >= a)
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def eout(x): x = clamp(x); return 1-(1-x)**3
def eback(x, s=1.70158):
    x = clamp(x); x -= 1; return 1 + x*x*((s+1)*x + s)
def mix(a, b, k): return a + (b-a)*k

# ---------------------------------------------------------------- sprites
_fonts = {}
def font(size, weight='Black'):
    k = (size, weight)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); _fonts[k] = f
    return _fonts[k]

def pil_to_surface(img):
    a = np.asarray(img.convert('RGBA')).astype(np.uint16)
    al = a[..., 3:4]
    pm = (a[..., :3]*al + 127)//255
    bgra = np.empty(a.shape, np.uint8)
    bgra[..., 0] = pm[..., 2]; bgra[..., 1] = pm[..., 1]; bgra[..., 2] = pm[..., 0]; bgra[..., 3] = a[..., 3]
    bgra = np.ascontiguousarray(bgra)
    h, w = bgra.shape[:2]
    s = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, w, h, w*4)
    return (s, bgra)

_spr = {}
def text_sprite(segs, size, weight='Black', stroke=0, stroke_col='#ffffff', shadow=0.0, track=0):
    """segs: list of (text, color). Returns (surface, w, h) in logical px."""
    if isinstance(segs, str): segs = [(segs, C_INK)]
    key = (tuple(segs), size, weight, stroke, stroke_col, shadow, track)
    if key in _spr: return _spr[key]
    f = font(size*SS, weight)
    sw = stroke*SS
    asc, desc = f.getmetrics()
    widths = []
    for t, c in segs:
        if track: widths.append(sum(f.getlength(ch) + track*SS for ch in t))
        else: widths.append(f.getlength(t))
    tw = sum(widths)
    pad = sw + 30*SS
    iw, ih = int(tw + 2*pad), int(asc + desc + 2*pad)
    img = Image.new('RGBA', (iw, ih), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = pad; by = pad + asc
    for (t, c), wdt in zip(segs, widths):
        if track:
            xx = x
            for ch in t:
                d.text((xx, by), ch, font=f, fill=rgb255(c), anchor='ls', stroke_width=sw, stroke_fill=rgb255(stroke_col))
                xx += f.getlength(ch) + track*SS
        else:
            d.text((x, by), t, font=f, fill=rgb255(c), anchor='ls', stroke_width=sw, stroke_fill=rgb255(stroke_col))
        x += wdt
    if shadow > 0:
        al = img.split()[3].filter(ImageFilter.GaussianBlur(7*SS))
        sh = Image.new('RGBA', (iw, ih), (20, 45, 30, 0))
        sh.putalpha(al.point(lambda v: int(v*shadow)))
        base = Image.new('RGBA', (iw, ih), (0, 0, 0, 0))
        base.alpha_composite(sh, (0, 5*SS)); base.alpha_composite(img)
        img = base
    surf = pil_to_surface(img)
    r = (surf, iw/SS, ih/SS, tw/SS)
    _spr[key] = r
    return r

def blit(ctx, spr, x, y, sc=1.0, alpha=1.0, rot=0.0, anchor='c'):
    surf, w, h = spr[0][0], spr[1], spr[2]
    if alpha <= 0.003 or sc <= 0.001: return
    ctx.save(); ctx.translate(x, y)
    if rot: ctx.rotate(rot)
    ctx.scale(sc/SS, sc/SS)
    ox = -w*SS/2 if anchor == 'c' else 0
    ctx.set_source_surface(surf, ox, -h*SS/2)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha); ctx.restore()

def fit_text(segs, size, maxw, **kw):
    while size > 20:
        s = text_sprite(segs, size, **kw)
        if s[3] <= maxw: return s
        size -= 4
    return s

_logo = None
def logo_sprite():
    global _logo
    if _logo is None:
        a = np.asarray(Image.open(os.path.join(ROOT, 'in', 'logo.png')).convert('RGB')).astype(np.float32)
        bg = np.array([243, 248, 239], np.float32)
        d = np.abs(a - bg).max(axis=2)
        al = np.clip((d - 3)/45, 0, 1)[..., None]
        pm = np.clip(a - (1-al)*bg, 0, 255)
        bgra = np.zeros(a.shape[:2] + (4,), np.uint8)
        bgra[..., 0] = pm[..., 2]; bgra[..., 1] = pm[..., 1]; bgra[..., 2] = pm[..., 0]; bgra[..., 3] = (al[..., 0]*255).round()
        bgra = np.ascontiguousarray(bgra)
        s = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, 1080, 1080, 1080*4)
        _logo = (s, bgra)
    return _logo

# ---------------------------------------------------------------- primitives
def rrect(ctx, x, y, w, h, r):
    r = min(r, w/2, h/2)
    ctx.new_sub_path()
    ctx.arc(x+w-r, y+r, r, -math.pi/2, 0); ctx.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    ctx.arc(x+r, y+h-r, r, math.pi/2, math.pi); ctx.arc(x+r, y+r, r, math.pi, 1.5*math.pi)
    ctx.close_path()

def ellipse(ctx, x, y, rx, ry):
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, .01), max(ry, .01)); ctx.arc(0, 0, 1, 0, 2*math.pi); ctx.restore()

_shadows = {}
def soft_shadow(ctx, x, y, w, h, r, blur=22, alpha=0.18, dy=14):
    key = (int(w), int(h), int(r), blur)
    if key not in _shadows:
        pad = blur*3
        img = Image.new('L', (int(w)+2*pad, int(h)+2*pad), 0)
        ImageDraw.Draw(img).rounded_rectangle([pad, pad, pad+int(w), pad+int(h)], radius=int(r), fill=255)
        img = img.filter(ImageFilter.GaussianBlur(blur))
        rgba = Image.new('RGBA', img.size, (20, 50, 35, 0)); rgba.putalpha(img)
        _shadows[key] = (pil_to_surface(rgba), pad)
    (s, buf), pad = _shadows[key]
    ctx.save(); ctx.set_source_surface(s, x-pad, y-pad+dy); ctx.paint_with_alpha(alpha); ctx.restore()

def card(ctx, x, y, w, h, r=40, fill='#ffffff', a=1.0, border=None, bw=6):
    soft_shadow(ctx, x, y, w, h, r, alpha=0.2*a)
    rrect(ctx, x, y, w, h, r); col(ctx, fill, a)
    if border: ctx.fill_preserve(); col(ctx, border, a); ctx.set_line_width(bw); ctx.stroke()
    else: ctx.fill()

def potato_slice(ctx, x, y, r, squash=1.0, rot=0.0, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    sq = max(abs(squash), 0.06)
    # thickness edge when tilted
    if sq < 0.98:
        ctx.save(); ctx.translate(0, r*0.12*(1-sq)); ctx.scale(r, r*sq); ctx.arc(0, 0, 1, 0, 2*math.pi); ctx.restore()
        col(ctx, '#d9b77a', a); ctx.fill()
    ctx.save(); ctx.scale(r, r*sq); ctx.arc(0, 0, 1, 0, 2*math.pi); ctx.restore()
    col(ctx, '#f5e3a8', a); ctx.fill_preserve(); col(ctx, '#b98a4e', a); ctx.set_line_width(max(3, r*0.09)); ctx.stroke()
    ctx.save(); ctx.scale(r*0.78, r*0.78*sq); ctx.arc(0, 0, 1, 0, 2*math.pi); ctx.restore()
    col(ctx, '#fbefc6', a*0.9); ctx.fill()
    for dx, dy, rr in ((-0.35, -0.2, 0.07), (0.3, 0.25, 0.06), (0.05, -0.45, 0.05), (0.42, -0.15, 0.045)):
        ellipse(ctx, dx*r, dy*r*sq, rr*r, rr*r*sq); col(ctx, '#e3c88c', a); ctx.fill()
    ctx.restore()

def whole_potato(ctx, x, y, s, a=1.0, rot=-0.15):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    ctx.move_to(-150, -20)
    ctx.curve_to(-160, -95, -60, -120, 10, -100); ctx.curve_to(90, -80, 160, -100, 175, -20)
    ctx.curve_to(190, 60, 120, 110, 20, 100); ctx.curve_to(-60, 95, -140, 80, -150, -20); ctx.close_path()
    col(ctx, '#c9975a', a); ctx.fill_preserve(); col(ctx, '#7d5530', a); ctx.set_line_width(7); ctx.stroke()
    ctx.move_to(-110, 40); ctx.curve_to(-60, 70, 40, 75, 120, 40); col(ctx, '#b4844a', a); ctx.set_line_width(14); ctx.stroke()
    for dx, dy, rr in ((-80, -40, 9), (40, -55, 7), (95, 10, 8), (-20, 30, 6), (130, -40, 5)):
        ellipse(ctx, dx, dy, rr, rr*0.7); col(ctx, '#8a5d33', a); ctx.fill()
    ellipse(ctx, -40, -70, 50, 16); col(ctx, '#ffffff', 0.18*a); ctx.fill()
    ctx.restore()

def face(ctx, cx, cy, s=1.0, mood='sad', a=1.0, flush=1.0):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    lw = 7
    # neck/shoulders
    ctx.move_to(-120, 260); ctx.curve_to(-120, 330, -110, 360, -260, 420); ctx.line_to(260, 420)
    ctx.curve_to(110, 360, 120, 330, 120, 260); ctx.close_path()
    col(ctx, '#efc3a0', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(lw); ctx.stroke()
    # ears
    for sx in (-1, 1):
        ellipse(ctx, sx*262, 20, 38, 62); col(ctx, '#f2c6a4', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(lw); ctx.stroke()
    ellipse(ctx, 0, 0, 265, 320); col(ctx, '#f7d6ba', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(lw); ctx.stroke()
    # hair
    ctx.save(); ellipse(ctx, 0, 0, 268, 323); ctx.clip()
    ctx.move_to(-300, 20); ctx.curve_to(-300, -420, 300, -420, 300, 20)
    ctx.curve_to(260, -150, 200, -250, 60, -245); ctx.curve_to(10, -300, -80, -250, -120, -240)
    ctx.curve_to(-230, -230, -270, -120, -300, 20); ctx.close_path()
    col(ctx, '#5a3a28', a); ctx.fill(); ctx.restore()
    ellipse(ctx, 0, 0, 265, 320); col(ctx, C_DG, a); ctx.set_line_width(lw); ctx.stroke()
    # cheeks (fever flush)
    for sx in (-1, 1):
        g = cairo.RadialGradient(sx*150, 110, 5, sx*150, 110, 85)
        g.add_color_stop_rgba(0, 0.95, 0.55, 0.45, 0.55*a*flush); g.add_color_stop_rgba(1, 0.95, 0.55, 0.45, 0)
        ctx.set_source(g); ellipse(ctx, sx*150, 110, 90, 70); ctx.fill()
    col(ctx, C_DG, a); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx in (-1, 1):
        # brows (worried)
        ctx.move_to(sx*60, -55); ctx.curve_to(sx*100, -75, sx*140, -72, sx*170, -55); ctx.stroke()
        # closed eyes
        ctx.move_to(sx*65, 20); ctx.curve_to(sx*90, 45, sx*140, 45, sx*165, 20); ctx.stroke()
    ctx.move_to(-10, 60); ctx.curve_to(-30, 115, -20, 130, 10, 130); ctx.stroke()
    if mood == 'sad':
        ctx.move_to(-55, 205); ctx.curve_to(-25, 180, 25, 180, 55, 205)
    else:
        ctx.move_to(-55, 190); ctx.curve_to(-25, 215, 25, 215, 55, 190)
    ctx.stroke()
    ctx.restore()

def panuelo(ctx, cx, cy, s, a=1.0, drop=0.0, wob=0.0):
    """cloth band over forehead. cy = forehead line."""
    ctx.save(); ctx.translate(cx, cy - drop); ctx.scale(s, s)
    k = 1 + wob
    ctx.move_to(-285, -20*k); ctx.curve_to(-150, -95*k, 150, -95*k, 285, -20*k)
    ctx.line_to(290, 55); ctx.curve_to(150, -5, -150, -5, -290, 55); ctx.close_path()
    col(ctx, '#e9f6f2', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(6); ctx.stroke()
    for off in (-40, 0, 40):
        ctx.move_to(-280, -10*k + off*0.5 + 12); ctx.curve_to(-150, -80*k + off*0.5 + 30, 150, -80*k + off*0.5 + 30, 280, -10*k + off*0.5 + 12)
    col(ctx, C_T, a*0.85); ctx.set_line_width(9); ctx.stroke()
    # knot
    for sx, ang in ((1, 0.5), (1, 1.1)):
        ctx.save(); ctx.translate(295, 20); ctx.rotate(ang); ellipse(ctx, 50, 0, 55, 22); ctx.restore()
        col(ctx, '#e9f6f2', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()

def flask_icon(ctx, x, y, s, rot, a):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    ctx.move_to(-18, -60); ctx.line_to(-18, -15); ctx.line_to(-55, 50); ctx.curve_to(-60, 62, -55, 70, -42, 70)
    ctx.line_to(42, 70); ctx.curve_to(55, 70, 60, 62, 55, 50); ctx.line_to(18, -15); ctx.line_to(18, -60)
    ctx.move_to(-28, -60); ctx.line_to(28, -60)
    col(ctx, C_DG, a); ctx.set_line_width(5); ctx.stroke()
    ctx.move_to(-38, 30); ctx.line_to(38, 30); ctx.line_to(52, 58); ctx.line_to(-52, 58); ctx.close_path()
    col(ctx, C_T, a*1.4); ctx.fill()
    ctx.restore()

def tube_icon(ctx, x, y, s, rot, a):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    ctx.move_to(-16, -70); ctx.line_to(-16, 55); ctx.arc_negative(0, 55, 16, math.pi, 0); ctx.line_to(16, -70)
    col(ctx, C_DG, a); ctx.set_line_width(5); ctx.stroke()
    ctx.move_to(-11, 10); ctx.line_to(-11, 55); ctx.arc_negative(0, 55, 11, math.pi, 0); ctx.line_to(11, 10); ctx.close_path()
    col(ctx, C_G, a*1.4); ctx.fill()
    ctx.restore()

def beaker_icon(ctx, x, y, s, rot, a):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    ctx.move_to(-50, -60); ctx.line_to(-45, 60); ctx.line_to(45, 60); ctx.line_to(50, -60)
    col(ctx, C_DG, a); ctx.set_line_width(5); ctx.stroke()
    for yy in (-25, 0, 25): ctx.move_to(-45, yy); ctx.line_to(-25, yy)
    ctx.stroke()
    ctx.restore()

# ---------------------------------------------------------------- global layers
_bg = None
def background():
    global _bg
    if _bg is None:
        bw, bh = 1300, 2300
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, bw, bh)
        c = cairo.Context(s)
        g = cairo.RadialGradient(bw/2, bh*0.45, 100, bw/2, bh*0.45, bh*0.7)
        g.add_color_stop_rgb(0, 0.968, 0.984, 0.957); g.add_color_stop_rgb(1, 0.93, 0.96, 0.915)
        c.set_source(g); c.paint()
        rng = np.random.default_rng(7)
        items = []
        for i in range(26):
            items.append((rng.uniform(40, bw-40), rng.uniform(40, bh-40), rng.uniform(0.9, 1.9), rng.uniform(-0.5, 0.5), i % 3))
        for x, y, sc, rot, k in items:
            [flask_icon, tube_icon, beaker_icon][k](c, x, y, sc, rot, 0.07)
        for i in range(60):
            x, y, r = rng.uniform(0, bw), rng.uniform(0, bh), rng.uniform(4, 14)
            c.arc(x, y, r, 0, 2*math.pi); c.set_source_rgba(*hx(C_T, 0.10)); c.fill()
        # dotted grid (infographic paper)
        c.set_source_rgba(*hx(C_DG, 0.035))
        for yy in range(0, bh, 46):
            for xx in range(0, bw, 46):
                c.rectangle(xx, yy, 3, 3)
        c.fill()
        _bg = s
    return _bg

_vig = None
def vignette():
    global _vig
    if _vig is None:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
        c.translate(W/2, H/2); c.scale(1.0, H/W)
        g = cairo.RadialGradient(0, 0, W*0.38, 0, 0, W*0.95)
        g.add_color_stop_rgba(0, 0.08, 0.16, 0.1, 0); g.add_color_stop_rgba(1, 0.08, 0.16, 0.1, 0.42)
        c.set_source(g); c.paint(); _vig = s
    return _vig

_grain = None
def grain(i):
    global _grain
    if _grain is None:
        rng = np.random.default_rng(3)
        _grain = []
        for k in range(8):
            n = rng.normal(0, 5.0, (H//2, W//2)).astype(np.float32)
            n = np.repeat(np.repeat(n, 2, 0), 2, 1)
            _grain.append(n.astype(np.int16))
    return _grain[i % 8]

# ---------------------------------------------------------------- words / subtitles
WORDS = json.load(open(os.path.join(BASE, 'words.json')))
FIX = {'papá': 'papa', 'funciona?': 'funciona?'}
for w in WORDS:
    w[2] = FIX.get(w[2], w[2])
for i, w in enumerate(WORDS):
    if w[2] == 'Pero' and WORDS[i+1][2].startswith('funciona'): w[2] = '¿Pero'

GREEN = set('papa cruda frente pañuelo fiebre generación funciona realmente fría húmeda alivio piel cerebro adentro absorbe toxinas estudio veredicto alivia sensación ciencia remedio creencia'.split())
RED = set('peligroso alta tres días bebé meses médico inmediato mito ningún'.split())
def norm(t): return t.lower().strip('¿?¡!.,;:')

def build_chunks():
    chunks, cur = [], []
    for i, w in enumerate(WORDS):
        if cur:
            prev = cur[-1]
            gap = w[0] - prev[1]
            if len(cur) >= 3 or prev[2][-1] in '.,?' or gap > 0.45:
                chunks.append(cur); cur = []
        cur.append(w)
    if cur: chunks.append(cur)
    out = []
    for k, ch in enumerate(chunks):
        st = ch[0][0] - 0.06
        if k+1 < len(chunks):
            nx = chunks[k+1][0][0] - 0.06
            en = nx if nx - ch[-1][1] < 0.9 else ch[-1][1] + 0.5
        else:
            en = DUR
        out.append((st, en, ch))
    return out
CHUNKS = build_chunks()
SUB_SIZE = 82
def word_color(w, t):
    n = norm(w[2])
    if n in RED: return C_R
    if n == 'no' and 25 < w[0] < 49: return C_R
    if n in GREEN: return C_G
    return C_INK

def draw_subtitles(ctx, t):
    for st, en, ch in CHUNKS:
        if not (st <= t < en): continue
        out_a = 1 - lin(t, en-0.08, en)
        sprs = [text_sprite([(w[2].upper(), word_color(w, t))], SUB_SIZE, 'Black', stroke=11, shadow=0.45) for w in ch]
        space = SUB_SIZE*0.26
        lines, cur, cw = [], [], 0
        for w, s in zip(ch, sprs):
            ww = s[3]
            if cur and cw + space + ww > 980:
                lines.append((cur, cw)); cur, cw = [], 0
            cw = cw + (space if cur else 0) + ww; cur.append((w, s))
        if cur: lines.append((cur, cw))
        y0 = 205 - (len(lines)-1)*48
        for li, (items, lw) in enumerate(lines):
            x = W/2 - lw/2; y = y0 + li*96
            for w, s in items:
                p = lin(t, w[0]-0.04, w[0]+0.12)
                if p <= 0: x += s[3] + space; continue
                sc = 1 + 0.18*(1-eback(p, 2.4)) if p < 1 else 1
                sc = mix(0.6, 1.0, eback(p, 2.6))
                blit(ctx, s, x + s[3]/2, y, sc, min(1, p*1.6)*out_a)
                x += s[3] + space

def draw_progress(ctx, t):
    p = clamp(t/DUR)
    x0, x1, y = 60, 1020, 52
    rrect(ctx, x0, y-7, x1-x0, 14, 7); col(ctx, C_DG, 0.15); ctx.fill()
    if p > 0:
        g = cairo.LinearGradient(x0, 0, x1, 0)
        g.add_color_stop_rgba(0, *hx(C_T)[:3], 1); g.add_color_stop_rgba(1, *hx(C_G)[:3], 1)
        rrect(ctx, x0, y-7, max(14, (x1-x0)*p), 14, 7); ctx.set_source(g); ctx.fill()
        ctx.arc(x0 + (x1-x0)*p, y, 13, 0, 2*math.pi); col(ctx, '#ffffff'); ctx.fill_preserve()
        col(ctx, C_G); ctx.set_line_width(5); ctx.stroke()

# meter (spring-smoothed, deterministic)
METER_KEYS = [(0, 0.0), (18.6, 0.38), (20.5, 0.05), (23.5, -0.62), (26.4, -0.8), (44.95, -1.0)]
def meter_target(t):
    v = 0.0
    for k, val in METER_KEYS:
        if t >= k: v = val
    return v
_mv = None
def meter_val(t):
    global _mv
    if _mv is None:
        dt = 1/240; n = int((DUR+5)/dt); arr = np.zeros(n); x, vel = 0.0, 0.0
        for i in range(n):
            tt = i*dt; tgt = meter_target(tt)
            acc = 60*(tgt - x) - 7.5*vel; vel += acc*dt; x += vel*dt; arr[i] = x
        _mv = arr
    i = min(int(t*240), len(_mv)-1)
    wob = 0.10*math.sin(t*3.1)*(1-lin(t, 14, 17)) + 0.015*math.sin(t*7.3)
    return clamp(_mv[i] + wob, -1.04, 1.04)

def draw_meter(ctx, t, a):
    if a <= 0: return
    x, y, w, h = 36, 1600, 400, 282
    ctx.push_group()
    card(ctx, x, y, w, h, 34, '#ffffff', 0.96)
    blit(ctx, text_sprite([('MEDIDOR DE VERDAD', C_DG)], 25, 'ExtraBold', track=2), x+w/2, y+38)
    cx, cy, R = x + w/2, y + 232, 140
    n = 60
    for i in range(n):
        a0 = math.pi + math.pi*i/n; a1 = math.pi + math.pi*(i+1.05)/n
        k = i/(n-1)
        if k < 0.5: c0, c1, kk = hx(C_R), hx('#f1b44a'), k/0.5
        else: c0, c1, kk = hx('#f1b44a'), hx(C_G), (k-0.5)/0.5
        cc = [mix(c0[j], c1[j], kk) for j in range(3)]
        ctx.arc(cx, cy, R, a0, a1); ctx.set_source_rgb(*cc); ctx.set_line_width(28); ctx.stroke()
    for i in range(11):
        ang = math.pi + math.pi*i/10
        r0, r1 = R-24, R-(36 if i % 5 == 0 else 30)
        ctx.move_to(cx + r0*math.cos(ang), cy + r0*math.sin(ang)); ctx.line_to(cx + r1*math.cos(ang), cy + r1*math.sin(ang))
    col(ctx, C_DG, 0.5); ctx.set_line_width(3); ctx.stroke()
    v = meter_val(t)
    ang = math.pi + (v+1)/2*math.pi
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang)
    ctx.move_to(0, -11); ctx.line_to(R-20, 0); ctx.line_to(0, 11); ctx.close_path()
    col(ctx, C_DG); ctx.fill(); ctx.restore()
    ctx.arc(cx, cy, 18, 0, 2*math.pi); col(ctx, C_DG); ctx.fill()
    ctx.arc(cx, cy, 7, 0, 2*math.pi); col(ctx, '#ffffff'); ctx.fill()
    mito_on = v < -0.55; ver_on = v > 0.3
    blit(ctx, text_sprite([('MITO', C_R)], 30 if mito_on else 26, 'Black'), cx - R + 8, cy + 30, alpha=1.0 if mito_on else 0.75)
    blit(ctx, text_sprite([('VERDAD', C_G)], 30 if ver_on else 26, 'Black'), cx + R - 22, cy + 30, alpha=1.0 if ver_on else 0.75)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)

# ---------------------------------------------------------------- scenes
SCENES = [0.0, 7.3, 12.7, 20.2, 25.5, 31.7, 43.7, 48.9, DUR]
TR = 0.32

def caption(ctx, lt, segs, y, size=78, delay=0.25, maxw=960, weight='Black'):
    p = lin(lt, delay, delay+0.45)
    if p <= 0: return
    s = fit_text(segs, size, maxw, weight=weight, shadow=0.25)
    blit(ctx, s, W/2, y + 40*(1-eout(p)), mix(0.85, 1, eback(p)), p)

def scene1(ctx, lt, t):
    # title with flash
    p = lin(lt, 0.1, 0.75)
    s1 = text_sprite([('¿LA PAPA', C_DG)], 112, 'Black', shadow=0.3)
    s2 = fit_text([('BAJA', C_G), (' LA FIEBRE?', C_DG)], 112, 980, shadow=0.3)
    sc = mix(1.35, 1.0, eout(p))
    blit(ctx, s1, W/2, 470, sc, p); blit(ctx, s2, W/2, 590, sc, lin(lt, 0.25, 0.85))
    # pillow
    cx, cy = 540, 1250
    card(ctx, 150, 1000, 780, 560, 120, '#ffffff', 1)
    rrect(ctx, 150, 1000, 780, 560, 120); col(ctx, C_T, 0.18); ctx.fill()
    ctx.move_to(200, 1080); ctx.curve_to(400, 1040, 680, 1040, 880, 1080); col(ctx, C_DG, 0.12); ctx.set_line_width(6); ctx.stroke()
    breathe = 1 + 0.006*math.sin(lt*2.2)
    face(ctx, cx, cy, 0.92*breathe, 'sad', 1, flush=1.0)
    fy = cy - 0.92*175
    # blanket
    ctx.move_to(150, 1500); ctx.curve_to(400, 1460, 700, 1470, 930, 1495); ctx.line_to(930, 1700); ctx.line_to(150, 1700); ctx.close_path()
    col(ctx, C_T); ctx.fill_preserve(); col(ctx, C_DG); ctx.set_line_width(7); ctx.stroke()
    ctx.move_to(150, 1535); ctx.curve_to(400, 1495, 700, 1505, 930, 1530); col(ctx, '#ffffff', 0.7); ctx.set_line_width(10); ctx.stroke()
    # heat shimmer before slices
    hs = 1 - lin(lt, 3.0, 4.5)
    for i in range(3):
        ph = (lt*0.8 + i/3) % 1
        ctx.save(); ctx.translate(cx + (i-1)*120, fy - 120 - ph*140)
        ctx.move_to(0, 0)
        for k in range(4): ctx.rel_curve_to(12, -12, -12, -24, 0, -36)
        col(ctx, '#f1b44a', 0.55*hs*math.sin(ph*math.pi)); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke(); ctx.restore()
    # slices falling (slow motion)
    targets = [(cx-120, fy+10, 0.6, -0.15), (cx+5, fy-8, 1.15, 0.05), (cx+125, fy+12, 1.7, 0.2)]
    for i, (tx, ty, t0, rr) in enumerate(targets):
        fall = 1.4
        p = lin(lt, t0-fall, t0)
        if lt < t0 - fall: continue
        e = 1 - (1-p)**2.2  # decelerating = slow-mo feel
        y = mix(-250 - i*80, ty, e)
        x = tx + 40*math.sin((1-p)*3 + i)*(1-p)
        spin = (1-p)*5.5 + i
        squash = math.cos(spin)*0.85 if p < 1 else 0.42
        if p >= 1:
            b = lin(lt, t0, t0+0.35); squash = 0.42 + 0.12*math.sin(b*math.pi)*(1-b)
        else:
            squash = mix(math.cos(spin), 0.42, smooth(lin(p, 0.75, 1.0)))
        potato_slice(ctx, x, y, 78, squash, rr + (1-p)*0.6, 1)
        if p < 1:  # motion streaks
            ctx.move_to(x, y-90); ctx.line_to(x, y-200); col(ctx, '#ffffff', 0.5*(1-p)); ctx.set_line_width(4); ctx.stroke()
    # pañuelo drops at ~3.0
    pp = lin(lt, 2.85, 3.6)
    if pp > 0:
        drop = 420*(1-eout(pp)); wob = 0.25*math.sin(pp*9)*(1-pp)
        panuelo(ctx, cx, fy - 10, 0.92, min(1, pp*3), drop, wob)
    # drip / sweat
    if lt > 4.5:
        k = (lt - 4.5) % 1.6 / 1.6
        ellipse(ctx, cx + 230, fy + 120 + k*60, 9, 13); col(ctx, C_T, 0.8*(1-k)); ctx.fill()

def portrait(ctx, cx, cy, s, kind):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    skin = '#c9a27a'; dark = '#5e4431'
    hair = {'old': '#e8dccb', 'adult': '#4a3526', 'kid': '#6b4a30', 'baby': '#8a6a48'}[kind]
    hs = {'baby': 0.85, 'kid': 0.9}.get(kind, 1.0)
    # body
    ctx.move_to(-120, 210); ctx.curve_to(-110, 110, -60, 90, 0, 90); ctx.curve_to(60, 90, 110, 110, 120, 210); ctx.close_path()
    col(ctx, '#8d6c4c'); ctx.fill()
    ctx.save(); ctx.scale(hs, hs)
    if kind == 'old':
        ellipse(ctx, 0, -100, 45, 35); col(ctx, hair); ctx.fill()
    ellipse(ctx, 0, 0, 72, 88); col(ctx, skin); ctx.fill_preserve(); col(ctx, dark); ctx.set_line_width(4); ctx.stroke()
    ctx.save(); ellipse(ctx, 0, 0, 74, 90); ctx.clip()
    ctx.move_to(-90, 10); ctx.curve_to(-90, -130, 90, -130, 90, 10); ctx.curve_to(70, -40, 40, -60, 0, -55); ctx.curve_to(-40, -60, -70, -40, -90, 10)
    col(ctx, hair); ctx.fill(); ctx.restore()
    col(ctx, dark); ctx.set_line_width(4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx in (-1, 1):
        ctx.move_to(sx*18, 18); ctx.curve_to(sx*25, 26, sx*38, 26, sx*45, 18); ctx.stroke()
    if kind == 'old':
        for sx in (-1, 1): ctx.arc(sx*31, 20, 17, 0, 2*math.pi); ctx.stroke()
        ctx.move_to(-14, 20); ctx.line_to(14, 20); ctx.stroke()
    ctx.move_to(-14, 52); ctx.curve_to(-5, 58, 5, 58, 14, 52); ctx.stroke()
    # slice + band on forehead (the remedy)
    potato_slice(ctx, 0, -28, 26, 0.55, 0, 0.95)
    ctx.move_to(-75, -40); ctx.curve_to(-30, -62, 30, -62, 75, -40); col(ctx, '#efe3cf'); ctx.set_line_width(14); ctx.stroke()
    ctx.restore(); ctx.restore()

def photo(ctx, cx, cy, rot, kind, year, a=1.0):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot)
    soft_shadow(ctx, -150, -175, 300, 350, 8, blur=12, alpha=0.25, dy=8)
    rrect(ctx, -150, -175, 300, 350, 8); col(ctx, '#fbf6ea'); ctx.fill()
    ctx.rectangle(-128, -153, 256, 256); col(ctx, '#d8c09a'); ctx.fill()
    ctx.save(); ctx.rectangle(-128, -153, 256, 256); ctx.clip()
    portrait(ctx, 0, -10, 0.95, kind)
    g = cairo.RadialGradient(0, -25, 60, 0, -25, 200); g.add_color_stop_rgba(0, 0.4, 0.28, 0.15, 0); g.add_color_stop_rgba(1, 0.4, 0.28, 0.15, 0.45)
    ctx.set_source(g); ctx.paint(); ctx.restore()
    blit(ctx, text_sprite([(year, '#6b5238')], 34, 'Bold'), 0, 140)
    # tape
    ctx.save(); ctx.translate(0, -175); ctx.rotate(-0.08); ctx.rectangle(-45, -16, 90, 32); col(ctx, '#e8dfc4', 0.85); ctx.fill(); ctx.restore()
    ctx.restore()

SPREADS = [
    [('old', '1958', -0.06)], [('old', '1974', 0.05)],
    [('adult', '1991', 0.04)], [('kid', '2009', -0.05)],
    [('baby', '2026', -0.03)], None,
]
def page(ctx, x0, y0, items, lt, which):
    rrect(ctx, x0, y0, 425, 600, 10); col(ctx, '#f7eedb'); ctx.fill()
    g = cairo.LinearGradient(x0, 0, x0+425, 0)
    if which == 'L': g.add_color_stop_rgba(0.75, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.3, 0.2, 0.1, 0.25)
    else: g.add_color_stop_rgba(0, 0.3, 0.2, 0.1, 0.25); g.add_color_stop_rgba(0.25, 0, 0, 0, 0)
    rrect(ctx, x0, y0, 425, 600, 10); ctx.set_source(g); ctx.fill()
    if items is None:
        p = lin(lt, 4.0, 4.4)
        s = text_sprite([('?', C_G)], 300, 'Black')
        blit(ctx, s, x0+212, y0+300 + 10*math.sin(lt*4), mix(0.3, 1, eback(p, 3)), p)
        return
    for kind, year, rot in items:
        photo(ctx, x0+212, y0+300, rot, kind, year)

def scene2(ctx, lt, t):
    caption(ctx, lt, [('De ', C_DG), ('generación', C_G)], 455, 84, 0.2)
    caption(ctx, lt, [('en ', C_DG), ('generación', C_G)], 552, 84, 1.0)
    ox, oy = 540, 1050
    ctx.save(); ctx.translate(0, 25*math.sin(lt*0.9))
    card(ctx, 75, 715, 930, 660, 28, C_DG, 1)
    rrect(ctx, 75, 715, 930, 660, 28); col(ctx, '#2a5f48'); ctx.set_line_width(10); ctx.stroke()
    y0 = 745
    flips = [(1.1, 2.0), (2.5, 3.4)]
    k = 0
    for i, (a, b) in enumerate(flips):
        if lt >= b: k = i+1
    cur = None
    for i, (a, b) in enumerate(flips):
        if a <= lt < b: cur = (i, (lt-a)/(b-a))
    if cur is None:
        page(ctx, 112, y0, SPREADS[2*k], lt, 'L'); page(ctx, 543, y0, SPREADS[2*k+1], lt, 'R')
    else:
        i, p = cur; p = smooth(p)
        page(ctx, 112, y0, SPREADS[2*i], lt, 'L'); page(ctx, 543, y0, SPREADS[2*i+3], lt, 'R')
        f = math.cos(math.pi*p)
        ctx.save(); ctx.translate(540, 0)
        if abs(f) < 0.03:
            pass
        elif f > 0:
            ctx.scale(f, 1); page(ctx, 3, y0, SPREADS[2*i+1], lt, 'R')
        else:
            ctx.scale(-f, 1); page(ctx, -428, y0, SPREADS[2*i+2], lt, 'L')
        ctx.restore()
        # shade on flipping page
        wdt = 425*abs(f)
        x = 540 if f > 0 else 540 - wdt
        ctx.rectangle(x, y0, wdt, 600); col(ctx, '#3b2a18', 0.25*(1-abs(f))); ctx.fill()
    ctx.rectangle(537, y0, 6, 600); col(ctx, '#3b2a18', 0.35); ctx.fill()
    ctx.restore()

def thermometer(ctx, x, top, bot, temp, a=1.0):
    lvl = clamp((temp - 35)/(42 - 35))
    rrect(ctx, x-40, top-20, 80, bot-top+40, 40); col(ctx, '#ffffff', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.set_line_width(8); ctx.stroke()
    ctx.arc(x, bot+55, 72, 0, 2*math.pi); col(ctx, '#ffffff', a); ctx.fill_preserve(); col(ctx, C_DG, a); ctx.stroke()
    ctx.arc(x, bot+55, 54, 0, 2*math.pi); col(ctx, C_R, a); ctx.fill()
    y = mix(bot, top+10, lvl)
    rrect(ctx, x-17, y, 34, bot-y+40, 17); col(ctx, C_R, a); ctx.fill()
    ctx.arc(x-18, bot+38, 14, 0, 2*math.pi); col(ctx, '#ffffff', 0.45*a); ctx.fill()
    for i, tt in enumerate(range(35, 43)):
        yy = mix(bot, top+10, (tt-35)/7)
        ctx.move_to(x+40, yy); ctx.line_to(x+68, yy); col(ctx, C_DG, a); ctx.set_line_width(4); ctx.stroke()
        blit(ctx, text_sprite([(f'{tt}°', C_DG)], 30, 'Bold'), x+102, yy, alpha=a)
    return y

def scene3(ctx, lt, t):
    caption(ctx, lt, [('Alivio ', C_DG), ('en la piel', C_G)], 470, 90, 4.6)
    temp = mix(36.5, 39.4, smooth(lin(lt, 0.3, 2.4)))
    ty = thermometer(ctx, 190, 700, 1330, temp)
    # reading pill
    s = text_sprite([(f'{temp:.1f}°C', '#ffffff')], 46, 'Black')
    rrect(ctx, 105, ty-36, 0, 0, 0)
    pw = s[3] + 40
    ctx.save(); ctx.translate(0, 0)
    rrect(ctx, 270, ty-34, pw, 68, 34); col(ctx, C_R); ctx.fill()
    blit(ctx, s, 270+pw/2, ty)
    ctx.restore()
    # face with remedy
    fx, fy0, sc = 680, 1110, 0.74
    face(ctx, fx, fy0, sc, 'sad', 1, flush=0.9)
    fy = fy0 - 175*sc
    for i, ox in enumerate((-95, 0, 95)):
        potato_slice(ctx, fx+ox*sc*1.2, fy + (6 if i != 1 else -6), 60, 0.42, 0)
    panuelo(ctx, fx, fy - 8, sc)
    # cold waves
    wv = lin(lt, 3.3, 3.9)
    if wv > 0:
        for i in range(5):
            ph = ((lt - 3.3)*0.55 + i/5) % 1
            r = 70 + ph*330
            ctx.save(); ctx.translate(fx, fy - 20); ctx.scale(1.25, 0.8)
            ctx.arc(0, 0, r, math.pi*1.15, math.pi*1.85)
            ctx.restore()
            col(ctx, C_T, wv*0.9*(1-ph)); ctx.set_line_width(14*(1-ph)+3); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        # snowflakes
        for i in range(7):
            ph = ((lt-3.3)*0.35 + i/7) % 1
            x = fx + math.sin(i*2.3)*230 + math.sin(lt*1.5+i)*15
            y = fy - 60 - ph*360
            ctx.save(); ctx.translate(x, y); ctx.rotate(lt + i)
            for k in range(3):
                ctx.rotate(math.pi/3); ctx.move_to(-14, 0); ctx.line_to(14, 0)
            col(ctx, C_T, wv*(1-ph)); ctx.set_line_width(4); ctx.stroke(); ctx.restore()
    # skin-level label "piel: más fresca" vs "fiebre: igual"
    pl = lin(lt, 5.6, 6.1)
    if pl > 0:
        s1 = text_sprite([('PIEL: ', C_DG), ('MÁS FRESCA', '#2b9c8a')], 34, 'Black')
        s2 = text_sprite([('FIEBRE: ', C_DG), ('IGUAL', C_R)], 34, 'Black')
        w = max(s1[3], s2[3]) + 50
        x = 680 - w/2; y = 1395
        ctx.save(); ctx.translate(0, 30*(1-eout(pl)))
        card(ctx, x, y, w, 150, 26, '#ffffff', pl)
        blit(ctx, s1, 680, y+48, alpha=pl)
        blit(ctx, s2, 680, y+104, alpha=lin(lt, 7.4, 7.8))
        ctx.restore()

def head_profile(ctx):
    ctx.move_to(390, 1480)
    ctx.curve_to(380, 1350, 300, 1270, 262, 1140)
    ctx.curve_to(200, 920, 260, 660, 500, 620)
    ctx.curve_to(700, 590, 820, 720, 830, 860)
    ctx.curve_to(835, 900, 840, 920, 850, 945)
    ctx.curve_to(880, 1000, 905, 1030, 900, 1050)
    ctx.curve_to(895, 1070, 870, 1075, 850, 1078)
    ctx.curve_to(860, 1095, 860, 1110, 848, 1120)
    ctx.curve_to(858, 1135, 852, 1155, 838, 1165)
    ctx.curve_to(842, 1200, 830, 1235, 790, 1245)
    ctx.curve_to(740, 1255, 700, 1270, 690, 1320)
    ctx.line_to(690, 1480); ctx.close_path()

def scene4(ctx, lt, t):
    caption(ctx, lt, [('La fiebre se controla', C_DG)], 445, 66, 0.15)
    caption(ctx, lt, [('DESDE ADENTRO', C_G)], 535, 100, 2.6)
    ctx.save(); ctx.translate(0, 40)
    soft_shadow(ctx, 260, 640, 600, 840, 300, blur=30, alpha=0.15)
    head_profile(ctx); col(ctx, '#f7d6ba'); ctx.fill_preserve(); col(ctx, C_DG); ctx.set_line_width(9); ctx.stroke()
    # skull cut line
    ctx.save(); head_profile(ctx); ctx.clip()
    ctx.arc(520, 870, 290, 0, 2*math.pi); col(ctx, '#fbe9dc'); ctx.fill_preserve(); col(ctx, '#e8c9b2'); ctx.set_line_width(14); ctx.stroke()
    ctx.restore()
    # brain
    pulse = 1 + 0.012*math.sin(lt*5)
    ctx.save(); ctx.translate(520, 850); ctx.scale(pulse, pulse); ctx.translate(-520, -850)
    def brain_path():
        ctx.move_to(300, 900); ctx.curve_to(260, 760, 360, 650, 500, 655)
        ctx.curve_to(640, 640, 770, 720, 760, 850); ctx.curve_to(770, 930, 700, 960, 620, 950)
        ctx.curve_to(540, 980, 420, 970, 360, 950); ctx.curve_to(320, 945, 305, 925, 300, 900); ctx.close_path()
    brain_path(); col(ctx, '#f3c3bd'); ctx.fill_preserve(); col(ctx, '#b86b66'); ctx.set_line_width(6); ctx.stroke()
    ctx.save(); brain_path(); ctx.clip()
    col(ctx, '#d98d87'); ctx.set_line_width(6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    rng = np.random.default_rng(11)
    for i in range(16):
        x, y = rng.uniform(320, 740), rng.uniform(680, 940)
        ctx.move_to(x, y)
        for k in range(3): ctx.rel_curve_to(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(-45, 45), rng.uniform(-35, 35))
        ctx.stroke()
    ctx.restore()
    ellipse(ctx, 370, 985, 75, 48); col(ctx, '#eab2ab'); ctx.fill_preserve(); col(ctx, '#b86b66'); ctx.set_line_width(5); ctx.stroke()
    rrect(ctx, 470, 940, 60, 220, 28); col(ctx, '#eab2ab'); ctx.fill_preserve(); col(ctx, '#b86b66'); ctx.stroke()
    ctx.restore()
    # thermostat (hypothalamus)
    tx, ty = 575, 950
    ap = lin(lt, 1.6, 2.1)
    if ap > 0:
        for i in range(3):
            ph = (lt*0.9 + i/3) % 1
            ctx.arc(tx, ty, 50 + ph*170, 0, 2*math.pi); col(ctx, C_R, 0.45*(1-ph)*ap); ctx.set_line_width(6); ctx.stroke()
        sc = eback(ap, 2.5)
        ctx.save(); ctx.translate(tx, ty); ctx.scale(sc, sc)
        ctx.arc(0, 0, 62, 0, 2*math.pi); col(ctx, '#ffffff'); ctx.fill_preserve(); col(ctx, C_R); ctx.set_line_width(10); ctx.stroke()
        for i in range(9):
            ang = math.pi*0.75 + i*(math.pi*1.5/8)
            ctx.move_to(42*math.cos(ang), 42*math.sin(ang)); ctx.line_to(52*math.cos(ang), 52*math.sin(ang))
        col(ctx, C_DG); ctx.set_line_width(4); ctx.stroke()
        nd = math.pi*0.75 + math.pi*1.5*(0.82 + 0.05*math.sin(lt*4))
        ctx.move_to(0, 0); ctx.line_to(38*math.cos(nd), 38*math.sin(nd)); col(ctx, C_R); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.arc(0, 0, 9, 0, 2*math.pi); col(ctx, C_DG); ctx.fill()
        ctx.restore()
        # label
        lp = lin(lt, 2.0, 2.5)
        ctx.move_to(tx-45, ty+45); ctx.line_to(mix(tx-45, 300, lp), mix(ty+45, 1270, lp)); col(ctx, C_R, lp); ctx.set_line_width(5); ctx.stroke()
        s = text_sprite([('TERMOSTATO', '#ffffff')], 34, 'Black', track=1)
        w = s[3] + 44
        rrect(ctx, 300 - w/2, 1270-34, w, 68, 34); col(ctx, C_R, lp); ctx.fill()
        blit(ctx, s, 300, 1270, alpha=lp)
    # potato on the outside, small & faded
    fp = lin(lt, 0.0, 0.4)
    potato_slice(ctx, 835, 800, 48, 0.45, 1.25, 0.95*fp)
    ctx.restore()

def scene5(ctx, lt, t):
    caption(ctx, lt, [('NO', C_R), (' absorbe la fiebre', C_DG)], 450, 72, 0.6)
    caption(ctx, lt, [('ni las ', C_DG), ('toxinas', C_G)], 540, 72, 2.2)
    card(ctx, 140, 650, 800, 820, 50, '#ffffff', 1)
    whole_potato(ctx, 470, 980, 1.35)
    potato_slice(ctx, 700, 1160, 95, 0.95, 0.2)
    potato_slice(ctx, 760, 1010, 80, 0.8, -0.3)
    # red X drawn
    for i, (x0, y0, x1, y1, a, b) in enumerate(((290, 760, 790, 1300, 1.0, 1.35), (790, 760, 290, 1300, 1.3, 1.65))):
        p = eout(lin(lt, a, b))
        if p <= 0: continue
        ctx.move_to(x0, y0); ctx.line_to(mix(x0, x1, p), mix(y0, y1, p))
        col(ctx, '#ffffff'); ctx.set_line_width(64); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.move_to(x0, y0); ctx.line_to(mix(x0, x1, p), mix(y0, y1, p))
        col(ctx, C_R); ctx.set_line_width(44); ctx.stroke()
    # badge: 0 estudios
    bp = lin(lt, 3.6, 4.0)
    if bp > 0:
        sc = eback(bp, 2.2)
        ctx.save(); ctx.translate(540, 1380); ctx.scale(sc, sc)
        s = text_sprite([('0 ESTUDIOS', '#ffffff'), (' lo demuestran', '#ffffff')], 40, 'Black')
        w = s[3] + 120
        rrect(ctx, -w/2, -46, w, 92, 46); col(ctx, C_DG); ctx.fill()
        # doc icon
        ctx.save(); ctx.translate(-w/2 + 52, 0)
        rrect(ctx, -18, -24, 36, 48, 5); col(ctx, '#ffffff'); ctx.fill()
        for yy in (-10, 0, 10): ctx.move_to(-10, yy); ctx.line_to(10, yy)
        col(ctx, C_DG); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
        blit(ctx, s, 25, 0)
        ctx.restore()

def scene6(ctx, lt, t):
    # clipboard
    card(ctx, 110, 470, 860, 1100, 50, C_DG, 1)
    rrect(ctx, 150, 530, 780, 1000, 22); col(ctx, '#ffffff'); ctx.fill()
    rrect(ctx, 150, 530, 780, 170, 22); col(ctx, C_R); ctx.fill()
    ctx.rectangle(150, 640, 780, 60); col(ctx, C_R); ctx.fill()
    rrect(ctx, 390, 440, 300, 110, 30); col(ctx, '#a9bdb2'); ctx.fill_preserve(); col(ctx, C_DG); ctx.set_line_width(6); ctx.stroke()
    ctx.arc(540, 475, 18, 0, 2*math.pi); col(ctx, C_DG); ctx.fill()
    # header: warning triangle + text
    def tri(x, y, s, fill, mark):
        ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
        ctx.move_to(0, -50); ctx.line_to(55, 45); ctx.line_to(-55, 45); ctx.close_path()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); col(ctx, fill); ctx.set_line_width(14); ctx.stroke_preserve(); ctx.fill()
        rrect(ctx, -6, -20, 12, 40, 6); col(ctx, mark); ctx.fill()
        ctx.arc(0, 32, 7, 0, 2*math.pi); ctx.fill(); ctx.restore()
    tri(235, 615, 0.85, '#ffffff', C_R)
    blit(ctx, text_sprite([('SEÑALES DE ALERTA', '#ffffff')], 52, 'Black'), 575, 618)
    # body: before items -> big pulsing warning
    pre = 1 - lin(lt, 4.2, 4.6)
    if pre > 0:
        pul = 1 + 0.06*math.sin(lt*6)
        tri(540, 960, 2.3*pul, C_R, '#ffffff')
        g = lin(lt, 0.2, 0.6)
        blit(ctx, text_sprite([('Lo peligroso:', C_DG)], 52, 'ExtraBold'), 540, 1180, alpha=g*pre)
        blit(ctx, text_sprite([('dejar de ', C_DG), ('vigilar', C_R), (' la fiebre', C_DG)], 52, 'Black'), 540, 1260, alpha=lin(lt, 2.4, 2.8)*pre)
    items = [(4.6, 'thermo', [('Fiebre ', C_DG), ('muy alta', C_R)]),
             (5.75, 'cal', [('Más de ', C_DG), ('3 días', C_R)]),
             (7.6, 'baby', [('Bebé ', C_R), ('menor de ', C_DG), ('3 meses', C_R)])]
    for i, (t0, icon, segs) in enumerate(items):
        p = lin(lt, t0, t0+0.4)
        if p <= 0: continue
        y = 805 + i*175
        ctx.save(); ctx.translate(80*(1-eout(p)), 0)
        rrect(ctx, 185, y-70, 710, 140, 30); col(ctx, '#fdebe7', p); ctx.fill()
        ctx.arc(270, y, 52, 0, 2*math.pi); col(ctx, C_R, p); ctx.fill()
        ctx.save(); ctx.translate(270, y); col(ctx, '#ffffff', p); ctx.set_line_width(6)
        if icon == 'thermo':
            rrect(ctx, -9, -32, 18, 46, 9); ctx.stroke(); ctx.arc(0, 20, 14, 0, 2*math.pi); ctx.fill(); ctx.rectangle(-3, -10, 6, 25); ctx.fill()
        elif icon == 'cal':
            rrect(ctx, -26, -24, 52, 50, 6); ctx.stroke(); ctx.rectangle(-26, -24, 52, 14); ctx.fill()
            blit(ctx, text_sprite([('3', '#ffffff')], 28, 'Black'), 0, 9, alpha=p)
        else:
            ctx.arc(0, 2, 26, 0, 2*math.pi); ctx.stroke()
            ctx.arc(-9, 0, 3.5, 0, 2*math.pi); ctx.fill(); ctx.arc(9, 0, 3.5, 0, 2*math.pi); ctx.fill()
            ctx.arc(0, 8, 8, 0.2, math.pi-0.2); ctx.stroke()
            ctx.move_to(-4, -24); ctx.curve_to(-2, -34, 8, -34, 6, -26); ctx.stroke()
        ctx.restore()
        s = fit_text(segs, 50, 560, weight='Black')
        blit(ctx, s, 330, y, alpha=p, anchor='l')
        ctx.restore()
    # button
    bp = lin(lt, 9.9, 10.3)
    if bp > 0:
        sc = eback(bp, 2.5) * (1 + 0.035*math.sin(max(0, lt-10.3)*7))
        by = 1385
        for i in range(2):
            ph = ((lt - 10.3)*0.8 + i/2) % 1 if lt > 10.3 else 0
            if lt > 10.3:
                rrect(ctx, 540-300-ph*40, by-60-ph*30, 600+ph*80, 120+ph*60, 60+ph*30); col(ctx, C_R, 0.5*(1-ph)); ctx.set_line_width(6); ctx.stroke()
        ctx.save(); ctx.translate(540, by); ctx.scale(sc, sc)
        soft_shadow(ctx, -300, -60, 600, 120, 60, alpha=0.35)
        st = text_sprite([('VE AL MÉDICO', '#ffffff')], 58, 'Black'); bw = st[3] + 170
        rrect(ctx, -bw/2, -60, bw, 120, 60); col(ctx, C_R); ctx.fill()
        blit(ctx, st, 40, 0)
        # cross icon
        ctx.save(); ctx.translate(-bw/2 + 70, 0); ctx.arc(0, 0, 34, 0, 2*math.pi); col(ctx, '#ffffff'); ctx.fill()
        ctx.rectangle(-8, -22, 16, 44); ctx.rectangle(-22, -8, 44, 16); col(ctx, C_R); ctx.fill(); ctx.restore()
        ctx.restore()

STAMP_T = 44.92
def scene7(ctx, lt, t):
    caption(ctx, lt, [('VEREDICTO', C_DG)], 455, 110, 0.15, weight='Black')
    card(ctx, 170, 600, 740, 640, 50, '#ffffff', 1)
    ctx.save(); ctx.rectangle(170, 600, 740, 640); ctx.clip()
    face(ctx, 540, 1010, 0.62, 'sad', 1, 0.8)
    fy = 1010 - 175*0.62
    for ox in (-70, 0, 70): potato_slice(ctx, 540+ox, fy, 44, 0.42, 0)
    panuelo(ctx, 540, fy-6, 0.62)
    ctx.restore()
    sp = lin(t, STAMP_T - 0.05, STAMP_T + 0.16)
    if sp > 0:
        sc = mix(3.2, 1.0, sp**1.6)
        # dust burst
        if t > STAMP_T + 0.1:
            k = lin(t, STAMP_T + 0.1, STAMP_T + 0.9)
            for i in range(14):
                ang = i/14*2*math.pi + 0.3
                r = 230 + 160*eout(k)
                ctx.arc(540 + r*math.cos(ang)*1.3, 920 + r*math.sin(ang)*0.8, 10*(1-k)+1, 0, 2*math.pi); col(ctx, C_R, 0.6*(1-k)); ctx.fill()
        ctx.save(); ctx.translate(540, 920); ctx.rotate(-0.2); ctx.scale(sc, sc)
        s = text_sprite([('MITO', C_R)], 200, 'Black', track=6)
        w = s[3] + 90
        rrect(ctx, -w/2, -125, w, 250, 34); col(ctx, '#ffffff', 0.8*sp); ctx.fill_preserve()
        col(ctx, C_R, sp); ctx.set_line_width(16); ctx.stroke()
        rrect(ctx, -w/2+18, -107, w-36, 214, 22); ctx.set_line_width(5); ctx.stroke()
        blit(ctx, s, 0, 8, alpha=sp)
        ctx.restore()
    rows = [(45.74, True, [('Alivia ', C_DG), ('la sensación', C_G)]), (47.3, False, [('NO ', C_R), ('baja la fiebre', C_DG)])]
    for i, (t0, ok, segs) in enumerate(rows):
        p = lin(t, t0-0.05, t0+0.35)
        if p <= 0: continue
        y = 1335 + i*120
        ctx.save(); ctx.translate(0, 30*(1-eout(p)))
        rrect(ctx, 200, y-50, 680, 100, 50); col(ctx, '#ffffff', 0.95*p); ctx.fill()
        ctx.arc(260, y, 34, 0, 2*math.pi); col(ctx, C_G if ok else C_R, p); ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); col(ctx, '#ffffff', p); ctx.set_line_width(8)
        if ok: ctx.move_to(244, y); ctx.line_to(256, y+13); ctx.line_to(278, y-12)
        else: ctx.move_to(248, y-12); ctx.line_to(272, y+12); ctx.move_to(272, y-12); ctx.line_to(248, y+12)
        ctx.stroke()
        blit(ctx, fit_text(segs, 50, 560, weight='Black'), 315, y, alpha=p, anchor='l')
        ctx.restore()

def scene8(ctx, lt, t):
    p = lin(lt, 0.0, 0.8)
    sc = mix(0.82, 1.0, eback(p, 1.6))
    lsurf = logo_sprite()[0]
    size = 860
    ctx.save(); ctx.translate(540, 920); ctx.scale(sc*size/1080, sc*size/1080); ctx.translate(-540, -540)
    g = cairo.RadialGradient(540, 470, 50, 540, 470, 560)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.9*p); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.arc(540, 470, 560, 0, 2*math.pi); ctx.fill()
    ctx.set_source_surface(lsurf, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint_with_alpha(p)
    # glint sweep
    gp = lin(lt, 0.8, 1.8)
    if 0 < gp < 1:
        gx = mix(-300, 1400, gp)
        lg = cairo.LinearGradient(gx-160, 0, gx+160, 300)
        lg.add_color_stop_rgba(0, 1, 1, 1, 0); lg.add_color_stop_rgba(0.5, 1, 1, 1, 0.85); lg.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(lg); ctx.mask_surface(lsurf, 0, 0)
    ctx.restore()
    bp = lin(lt, 0.15, 0.55)
    if bp > 0:
        s = text_sprite([('¡SÍGUEME!', '#ffffff')], 64, 'Black')
        w = s[3] + 90
        ctx.save(); ctx.translate(540, 1395); ctx.scale(eback(bp, 2.2), eback(bp, 2.2))
        soft_shadow(ctx, -w/2, -55, w, 110, 55, alpha=0.3)
        rrect(ctx, -w/2, -55, w, 110, 55); col(ctx, C_G); ctx.fill()
        blit(ctx, s, 0, 0); ctx.restore()
    caption(ctx, lt, [('Un remedio sin ', C_DG), ('ciencia', C_G)], 1530, 60, 2.4, weight='ExtraBold')
    caption(ctx, lt, [('es solo una ', C_DG), ('creencia', C_G)], 1610, 60, 4.2, weight='ExtraBold')

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]

def scene_zoom(i, lt):
    dur = SCENES[i+1] - SCENES[i]
    return 1 + 0.075*smooth(clamp(lt/dur))

def render_scene_to(ctx, i, t, extra_zoom=1.0, shake=(0, 0)):
    lt = t - SCENES[i]
    z = scene_zoom(i, max(lt, 0)) * extra_zoom
    ctx.save()
    ctx.translate(540 + shake[0], 1000 + shake[1]); ctx.scale(z, z); ctx.translate(-540, -1000)
    SCENE_FN[i](ctx, lt, t)
    ctx.restore()

def scene_index(t):
    for i in range(len(SCENES)-1):
        if t < SCENES[i+1]: return i
    return len(SCENES)-2

def blur_surface_arr(arr, r):
    im = Image.frombuffer('RGBA', (W, H), arr.tobytes(), 'raw', 'RGBA', 0, 1)
    im = im.filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).copy()

def particles(ctx, t, z):
    rng = np.random.default_rng(5)
    xs = rng.uniform(0, W, 22); ys = rng.uniform(0, H, 22); rs = rng.uniform(5, 16, 22); sp = rng.uniform(25, 60, 22)
    ctx.save(); ctx.translate(540, 1000); ctx.scale(z, z); ctx.translate(-540, -1000)
    for x, y, r, s in zip(xs, ys, rs, sp):
        yy = (y - s*t) % (H + 100) - 50
        xx = x + 18*math.sin(t*0.6 + y)
        ctx.arc(xx, yy, r, 0, 2*math.pi); col(ctx, C_T, 0.16); ctx.fill_preserve()
        col(ctx, '#ffffff', 0.25); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()

def render_frame(fi):
    t = fi / FPS
    arr = np.zeros((H, W, 4), np.uint8)
    surf = cairo.ImageSurface.create_for_data(memoryview(arr), cairo.FORMAT_ARGB32, W, H, W*4)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    # background parallax
    bz = 1 + 0.02*math.sin(t*0.12) + 0.01*t/DUR
    ctx.save(); ctx.translate(540, 960); ctx.scale(bz, bz)
    ctx.translate(-650 + 25*math.sin(t*0.17), -1150 + 60*math.sin(t*0.09) - 0.0)
    ctx.set_source_surface(background(), 0, 0); ctx.paint(); ctx.restore()
    # scene layer with transitions
    i = scene_index(t)
    shake = (0, 0)
    if STAMP_T < t < STAMP_T + 0.45:
        k = 1 - (t - STAMP_T)/0.45
        shake = (18*k*math.sin(t*90), 14*k*math.cos(t*77))
    trans = None
    for b in range(1, len(SCENES)-1):
        if abs(t - SCENES[b]) < TR: trans = b
    if trans is None:
        render_scene_to(ctx, i, t, 1.0, shake)
    else:
        b = trans; p = (t - (SCENES[b]-TR))/(2*TR); w = smooth(p)
        la = np.zeros((H, W, 4), np.uint8); lb = np.zeros((H, W, 4), np.uint8)
        for arrx, idx, ez in ((la, b-1, 1 + 0.35*smooth(p)), (lb, b, 1.0 + 0.3*(1-smooth(p)))):
            s2 = cairo.ImageSurface.create_for_data(memoryview(arrx), cairo.FORMAT_ARGB32, W, H, W*4)
            c2 = cairo.Context(s2); render_scene_to(c2, idx, t, ez); s2.flush(); del c2, s2
        comb = (la.astype(np.float32)*(1-w) + lb.astype(np.float32)*w).astype(np.uint8)
        r = 16*math.sin(math.pi*p)
        if r > 0.5: comb = blur_surface_arr(comb, r)
        cs = cairo.ImageSurface.create_for_data(memoryview(comb), cairo.FORMAT_ARGB32, W, H, W*4)
        ctx.set_source_surface(cs, 0, 0); ctx.paint()
        # white light wipe
        ctx.set_source_rgba(1, 1, 1, 0.35*math.sin(math.pi*p)); ctx.paint()
    particles(ctx, t, 1 + 0.12*smooth(clamp((t - SCENES[i])/(SCENES[i+1]-SCENES[i]))))
    # end fade into cierre background
    ef = lin(t, DUR - 0.35, DUR)
    if ef > 0: col(ctx, C_BG, ef); ctx.paint()
    surf.flush()
    # warm vintage (sepia) grade at the start
    s = 0.62*(1 - lin(t, 11.0, 13.2))
    if s > 0.005:
        rgb = arr[..., :3].astype(np.float32)  # B,G,R
        B, G, R = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        sr = 0.393*R + 0.769*G + 0.189*B; sg = 0.349*R + 0.686*G + 0.168*B; sb = 0.272*R + 0.534*G + 0.131*B
        sep = np.stack([sb, sg, sr], -1)
        sep *= 0.93
        out = rgb*(1-s) + sep*s
        arr[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    # UI
    if ef < 1:
        ctx.push_group()
        draw_progress(ctx, t)
        draw_subtitles(ctx, t)
        draw_meter(ctx, t, 1 - lin(t, 48.9, 49.5))
        ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - ef)
    # opening flash
    fl = 0.0
    if t < 1.6:
        fl = math.exp(-((t - 0.32)/0.22)**2) if t < 0.32 else math.exp(-(t-0.32)*2.6)
    if t > STAMP_T - 0.02: fl = max(fl, 0.55*math.exp(-max(0, t-STAMP_T)*8)*(t < STAMP_T+0.8))
    if fl > 0.01:
        g = cairo.RadialGradient(540, 560, 20, 540, 560, 1300)
        g.add_color_stop_rgba(0, 1, 0.98, 0.9, fl); g.add_color_stop_rgba(0.45, 1, 0.95, 0.82, 0.55*fl); g.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        ctx.set_source(g); ctx.paint()
        ctx.save(); ctx.translate(540, 560); ctx.scale(1, 0.05)
        g2 = cairo.RadialGradient(0, 0, 0, 0, 0, 700); g2.add_color_stop_rgba(0, 1, 1, 1, 0.9*fl); g2.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g2); ctx.arc(0, 0, 700, 0, 2*math.pi); ctx.fill(); ctx.restore()
    ctx.set_source_surface(vignette(), 0, 0); ctx.paint()
    surf.flush()
    g = grain(fi)
    rgb = arr[..., :3].astype(np.int16); rgb += g[..., None]
    arr[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return arr

def work(args):
    a, b, out = args
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '10', '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render_frame(fi).tobytes())
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        os.makedirs(os.path.join(BASE, 'prev'), exist_ok=True)
        for ts in sys.argv[2:]:
            arr = render_frame(int(float(ts)*FPS))
            Image.fromarray(arr[..., [2, 1, 0]]).save(os.path.join(BASE, 'prev', f'p_{ts}.png'))
    else:
        from multiprocessing import Pool
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        nchunks = n*3
        step = math.ceil(NFRAMES/nchunks)
        jobs = [(k*step, min(NFRAMES, (k+1)*step), os.path.join(BASE, f'chunk_{k:02d}.mp4')) for k in range(nchunks)]
        with Pool(n) as pool:
            for r in pool.imap(work, jobs): print('done', r, flush=True)
        with open(os.path.join(BASE, 'chunks.txt'), 'w') as f:
            for j in jobs: f.write(f"file '{j[2]}'\n")
