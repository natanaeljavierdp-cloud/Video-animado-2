import math, random, json, os, re
import numpy as np
import cairo
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 24
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, 'fonts')
F_BLACK = os.path.join(FD, 'Poppins-Black.ttf')
F_XBOLD = os.path.join(FD, 'Poppins-ExtraBold.ttf')
F_BOLD = os.path.join(FD, 'Poppins-Bold.ttf')
F_SEMI = os.path.join(FD, 'Poppins-SemiBold.ttf')
F_MONT = os.path.join(FD, 'Montserrat.ttf')
F_EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'


def hx(h, a=None):
    h = h.lstrip('#')
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else c + (a,)


BG1, BG2 = hx('#14123a'), hx('#1d1a52')
OR = hx('#ff7a1a')
LB = hx('#8fa8ff')
WH = (1, 1, 1)
NAVY = hx('#2a2770')
NAVY2 = hx('#3a3690')
DARK = hx('#0d0b26')
GREEN = hx('#4cc26a')
GREEN2 = hx('#2e9e57')
WATER = hx('#3d6fd6')
WARM = hx('#ffd27a')


# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b != a else float(t >= a)


def lerp(a, b, x):
    return a + (b - a) * x


def lerpc(c1, c2, x):
    return tuple(lerp(a, b, x) for a, b in zip(c1, c2))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def back(x, s=1.9):
    x = clamp(x)
    if x >= 1:
        return 1.0
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def popsc(t, t0, d=0.38):
    """pop-in scale with overshoot"""
    if t < t0:
        return 0.0
    return back((t - t0) / d)


def fade(t, a, b, c=None, d=None):
    v = prog(t, a, b)
    if c is not None:
        v *= 1 - prog(t, c, d)
    return v


def noise1(t, seed=0):
    # smooth value noise
    i = math.floor(t)
    f = t - i

    def r(n):
        return (math.sin((n + seed * 57.13) * 127.1) * 43758.5453) % 1.0
    return lerp(r(i), r(i + 1), smooth(f))


# ---------------- text ----------------
_tcache = {}
_KEEP = []


def pil_to_surface(img):
    arr = np.asarray(img.convert('RGBA')).astype(np.uint16)
    a = arr[..., 3:4]
    pre = (arr[..., :3] * a // 255).astype(np.uint8)
    bgra = np.concatenate([pre[..., ::-1], a.astype(np.uint8)], axis=2)
    h, w = bgra.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride // 4, 4), np.uint8)
    buf[:, :w] = bgra
    surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)
    _KEEP.append(buf)
    return surf


def font(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def rich_text(parts, fpath, size, stroke=0, stroke_fill=(0, 0, 0), spacing=0, wght=None, shadow=0):
    """parts: list of (text, rgb tuple 0-1). Single line. Returns cairo surface."""
    key = ('r', tuple(parts), fpath, size, stroke, stroke_fill, spacing, wght, shadow)
    if key in _tcache:
        return _tcache[key]
    f = font(fpath, size, wght)
    # measure
    widths = []
    for txt, _ in parts:
        if spacing:
            w = sum(f.getlength(ch) + spacing for ch in txt) - spacing
        else:
            w = f.getlength(txt)
        widths.append(w)
    asc, desc = f.getmetrics()
    pad = stroke + 6 + shadow
    tw = int(sum(widths) + 2 * pad) + 2
    th = int(asc + desc + 2 * pad) + 2
    img = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sf = tuple(int(c * 255) for c in stroke_fill)
    for pass_ in (['shadow'] if shadow else []) + ['main']:
        x = pad
        for (txt, col), w in zip(parts, widths):
            fill = tuple(int(c * 255) for c in col[:3]) + ((int(col[3] * 255),) if len(col) > 3 else (255,))
            off = shadow if pass_ == 'shadow' else 0
            fl = (0, 0, 0, 150) if pass_ == 'shadow' else fill
            sfill = (0, 0, 0, 150) if pass_ == 'shadow' else sf
            if spacing:
                xx = x
                for ch in txt:
                    d.text((xx + off, pad + off), ch, font=f, fill=fl, stroke_width=stroke, stroke_fill=sfill)
                    xx += f.getlength(ch) + spacing
            else:
                d.text((x + off, pad + off), txt, font=f, fill=fl, stroke_width=stroke, stroke_fill=sfill)
            x += w
    s = pil_to_surface(img)
    _tcache[key] = s
    return s


def text(s, fpath, size, col=WH, **kw):
    return rich_text([(s, col)], fpath, size, **kw)


def emoji(ch, size):
    key = ('e', ch, size)
    if key in _tcache:
        return _tcache[key]
    f = ImageFont.truetype(F_EMOJI, 109)
    img = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10, 10), ch, font=f, embedded_color=True)
    img = img.crop(img.getbbox())
    sc = size / img.height
    img = img.resize((max(1, int(img.width * sc)), size), Image.LANCZOS)
    s = pil_to_surface(img)
    _tcache[key] = s
    return s


def blit(ctx, surf, x, y, scale=1.0, alpha=1.0, ax=0.5, ay=0.5, rot=0.0):
    if alpha <= 0.003 or scale <= 0.003:
        return
    w, h = surf.get_width(), surf.get_height()
    ctx.save()
    ctx.translate(x, y)
    if rot:
        ctx.rotate(rot)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surf, -w * ax, -h * ay)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


# ---------------- shapes ----------------
def rgb(ctx, c, a=1.0):
    if len(c) == 4:
        ctx.set_source_rgba(c[0], c[1], c[2], c[3] * a)
    else:
        ctx.set_source_rgba(c[0], c[1], c[2], a)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def circle(ctx, x, y, r):
    ctx.new_sub_path()
    ctx.arc(x, y, max(r, 0.01), 0, 2 * math.pi)


def smooth_path(ctx, pts, closed=True, tension=0.5):
    n = len(pts)
    if n < 3:
        return
    P = pts
    ctx.move_to(*P[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = P[(i - 1) % n] if closed or i > 0 else P[0]
        p1 = P[i]
        p2 = P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed or i + 2 < n else P[-1]
        k = tension / 3
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        ctx.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        ctx.close_path()


def poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def pill(ctx, cx, cy, surf, bg=OR, alpha=1.0, scale=1.0, padx=34, pady=14, outline=None, icon=None, icon_w=0):
    """label pill centered at cx,cy with text surface"""
    if alpha <= 0 or scale <= 0:
        return
    tw, th = surf.get_width(), surf.get_height()
    w = tw + 2 * padx + icon_w
    h = th + 2 * pady - 16
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(scale, scale)
    ctx.push_group()
    # shadow
    rrect(ctx, -w / 2 + 4, -h / 2 + 8, w, h, h / 2)
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.fill()
    rrect(ctx, -w / 2, -h / 2, w, h, h / 2)
    rgb(ctx, bg)
    ctx.fill_preserve()
    if outline:
        rgb(ctx, outline)
        ctx.set_line_width(4)
        ctx.stroke()
    else:
        ctx.new_path()
    if icon:
        icon(ctx, -w / 2 + padx + icon_w / 2 - 6, 0)
    blit(ctx, surf, -w / 2 + padx + icon_w + tw / 2, 1)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)
    ctx.restore()
    return w, h


def burst(ctx, x, y, t, t0, col=OR, n=10, r0=40, r1=120, dur=0.45, width=6):
    """little 'pop' radial lines"""
    if t < t0 or t > t0 + dur:
        return
    p = (t - t0) / dur
    e = ease_out(p)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        a = i / n * 2 * math.pi + 0.3
        ra = r0 + (r1 - r0) * e
        rb = ra + (1 - p) * 34 + 4
        ctx.move_to(x + math.cos(a) * ra, y + math.sin(a) * ra)
        ctx.line_to(x + math.cos(a) * rb, y + math.sin(a) * rb)
    rgb(ctx, col, 1 - p)
    ctx.set_line_width(width * (1 - p * 0.6))
    ctx.stroke()
    ctx.restore()


def ring_pulse(ctx, x, y, t, period=1.2, rmax=120, col=OR, width=5, n=3, phase=0):
    for k in range(n):
        p = ((t + phase) / period + k / n) % 1.0
        circle(ctx, x, y, 10 + rmax * p)
        rgb(ctx, col, (1 - p) * 0.8)
        ctx.set_line_width(width)
        ctx.stroke()


def quad_to(ctx, x1, y1, x2, y2):
    x0, y0 = ctx.get_current_point()
    ctx.curve_to(x0 + 2 / 3 * (x1 - x0), y0 + 2 / 3 * (y1 - y0), x2 + 2 / 3 * (x1 - x2), y2 + 2 / 3 * (y1 - y2), x2, y2)
