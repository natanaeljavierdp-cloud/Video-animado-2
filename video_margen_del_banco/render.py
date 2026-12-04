# -*- coding: utf-8 -*-
"""Dinero Sin Filtro — "El margen del banco". Render 2D cinematográfico (Pillow + numpy)."""
import math, os, sys, json, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1080, 1920
FPS = 24
S = 1.5                     # supersampling of the main layer
HERE = os.path.dirname(os.path.abspath(__file__))
END = 57.887
NFR = int(math.ceil(END * FPS))   # 1390

DARK = (14, 15, 14); BONE = (247, 245, 240); BLACK = (17, 17, 17)
GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48)
WHITE = (255, 255, 255)

FONTS = {
    'black': '/usr/share/fonts/opentype/inter/Inter-Black.otf',
    'xb': '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',
    'bold': '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
    'semi': '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',
    'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf',
    'monob': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf',
    'monom': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf',
}
_fc = {}
def font(k, px):
    px = max(4, int(round(px)))
    key = (k, px)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(FONTS[k], px)
    return _fc[key]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def pr(t, a, b): return clamp((t - a) / (b - a)) if b != a else float(t >= a)
def lerp(a, b, u): return a + (b - a) * u
def eo(u): u = clamp(u); return 1 - (1 - u) ** 3
def ei(u): u = clamp(u); return u ** 3
def eio(u): u = clamp(u); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def eback(u):
    u = clamp(u); c1 = 1.70158; c3 = c1 + 1
    if u <= 0: return 0.0
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2
def mix(c1, c2, u): return tuple(int(round(lerp(a, b, u))) for a, b in zip(c1, c2))
def sc(c, k): return tuple(int(clamp(v * k, 0, 255)) for v in c)

# ---------------------------------------------------------------- canvas wrapper
class Cv:
    """Draw in world coordinates (1080x1920 space) onto a scaled canvas.
    glow=True -> RGB additive-ish canvas, alpha folds into colour."""
    def __init__(self, img, s, glow=False):
        self.img = img; self.s = s; self.glow = glow
        self.d = ImageDraw.Draw(img)
        self.ox = 0.0; self.oy = 0.0
    def P(self, x, y): return ((x - self.ox) * self.s, (y - self.oy) * self.s)
    def _col(self, c, a):
        if c is None: return None
        if self.glow: return sc(c[:3], a)
        return tuple(c[:3]) + (int(255 * a),)
    def _patch(self, bbox, fn, a):
        """draw fn(draw, P) on a temp patch then composite (for alpha<1)."""
        x0, y0 = self.P(bbox[0], bbox[1]); x1, y1 = self.P(bbox[2], bbox[3])
        x0 = int(math.floor(x0)) - 2; y0 = int(math.floor(y0)) - 2
        x1 = int(math.ceil(x1)) + 2; y1 = int(math.ceil(y1)) + 2
        iw, ih = self.img.size
        cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(iw, x1), min(ih, y1)
        if cx1 <= cx0 or cy1 <= cy0: return
        patch = Image.new('RGBA', (cx1 - cx0, cy1 - cy0), (0, 0, 0, 0))
        dd = ImageDraw.Draw(patch)
        P = lambda x, y: ((x - self.ox) * self.s - cx0, (y - self.oy) * self.s - cy0)
        fn(dd, P)
        if a < 0.999:
            al = patch.getchannel('A').point(lambda v: int(v * a))
            patch.putalpha(al)
        self.img.alpha_composite(patch, (cx0, cy0))

    def rect(self, x0, y0, x1, y1, fill=None, r=0, outline=None, w=0, a=1.0):
        if a <= 0.003: return
        if self.glow or a >= 0.999:
            f = self._col(fill, a) if fill else None
            o = self._col(outline, a) if outline else None
            p0 = self.P(x0, y0); p1 = self.P(x1, y1)
            if p1[0] - p0[0] < 1 or p1[1] - p0[1] < 1: return
            self.d.rounded_rectangle([p0, p1], radius=r * self.s, fill=f, outline=o, width=int(round(w * self.s)))
        else:
            def fn(dd, P):
                p0 = P(x0, y0); p1 = P(x1, y1)
                if p1[0] - p0[0] < 1 or p1[1] - p0[1] < 1: return
                dd.rounded_rectangle([p0, p1], radius=r * self.s, fill=tuple(fill[:3]) + (255,) if fill else None,
                                     outline=tuple(outline[:3]) + (255,) if outline else None, width=int(round(w * self.s)))
            self._patch((x0 - w, y0 - w, x1 + w, y1 + w), fn, a)

    def ellipse(self, cx, cy, rx, ry=None, fill=None, outline=None, w=0, a=1.0):
        if a <= 0.003: return
        ry = rx if ry is None else ry
        if rx <= 0 or ry <= 0: return
        if self.glow or a >= 0.999:
            p0 = self.P(cx - rx, cy - ry); p1 = self.P(cx + rx, cy + ry)
            self.d.ellipse([p0, p1], fill=self._col(fill, a) if fill else None,
                           outline=self._col(outline, a) if outline else None, width=int(round(w * self.s)))
        else:
            def fn(dd, P):
                dd.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=tuple(fill[:3]) + (255,) if fill else None,
                           outline=tuple(outline[:3]) + (255,) if outline else None, width=int(round(w * self.s)))
            self._patch((cx - rx - w, cy - ry - w, cx + rx + w, cy + ry + w), fn, a)

    def arc(self, cx, cy, r, a0, a1, col, w, a=1.0):
        if a <= 0.003 or a1 <= a0: return
        if self.glow or a >= 0.999:
            self.d.arc([self.P(cx - r, cy - r), self.P(cx + r, cy + r)], a0, a1, fill=self._col(col, a), width=max(1, int(round(w * self.s))))
        else:
            def fn(dd, P):
                dd.arc([P(cx - r, cy - r), P(cx + r, cy + r)], a0, a1, fill=tuple(col[:3]) + (255,), width=max(1, int(round(w * self.s))))
            self._patch((cx - r - w, cy - r - w, cx + r + w, cy + r + w), fn, a)

    def line(self, pts, col, w, a=1.0, joint='curve'):
        if a <= 0.003 or len(pts) < 2: return
        if self.glow or a >= 0.999:
            self.d.line([self.P(*p) for p in pts], fill=self._col(col, a), width=max(1, int(round(w * self.s))), joint=joint)
            if w >= 4:
                for p in (pts[0], pts[-1]):
                    q = self.P(*p); rr = w * self.s / 2 - 0.5
                    self.d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=self._col(col, a))
        else:
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            def fn(dd, P):
                dd.line([P(*p) for p in pts], fill=tuple(col[:3]) + (255,), width=max(1, int(round(w * self.s))), joint=joint)
            self._patch((min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w), fn, a)

    def poly(self, pts, fill, a=1.0, outline=None, w=0):
        if a <= 0.003: return
        if self.glow or a >= 0.999:
            self.d.polygon([self.P(*p) for p in pts], fill=self._col(fill, a) if fill else None,
                           outline=self._col(outline, a) if outline else None, width=int(round(w * self.s)) if outline else 0)
        else:
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            def fn(dd, P):
                dd.polygon([P(*p) for p in pts], fill=tuple(fill[:3]) + (255,) if fill else None)
            self._patch((min(xs), min(ys), max(xs), max(ys)), fn, a)

    def tw(self, s, k, size, track=0):
        f = font(k, size * self.s)
        if track == 0:
            return f.getlength(s) / self.s
        return (sum(f.getlength(ch) for ch in s) + track * self.s * (len(s) - 1)) / self.s

    def text(self, x, y, s, k, size, col, a=1.0, anchor='mm', track=0):
        if a <= 0.003 or not s: return
        f = font(k, size * self.s)
        if track:
            tw = self.tw(s, k, size, track)
            if anchor[0] == 'm': x0 = x - tw / 2
            elif anchor[0] == 'r': x0 = x - tw
            else: x0 = x
            an = 'l' + anchor[1]
            cx = x0
            for ch in s:
                self.text(cx, y, ch, k, size, col, a, an)
                cx += f.getlength(ch) / self.s + track
            return
        if self.glow or a >= 0.999:
            self.d.text(self.P(x, y), s, font=f, fill=self._col(col, a), anchor=anchor)
        else:
            bb = self.d.textbbox(self.P(x, y), s, font=f, anchor=anchor)
            wb = ((bb[0]) / self.s + self.ox, (bb[1]) / self.s + self.oy, (bb[2]) / self.s + self.ox, (bb[3]) / self.s + self.oy)
            def fn(dd, P):
                dd.text(P(x, y), s, font=f, fill=tuple(col[:3]) + (255,), anchor=anchor)
            self._patch(wb, fn, a)

    def sprite(self, spr, cx, cy, wworld, angle=0.0, a=1.0, sy=1.0):
        """spr: RGBA image. placed centred at (cx,cy) with world width wworld."""
        if a <= 0.003 or wworld < 1: return
        tw = max(1, int(round(wworld * self.s)))
        th = max(1, int(round(spr.size[1] * wworld / spr.size[0] * self.s * abs(sy))))
        im = spr.resize((tw, th), Image.LANCZOS if tw < spr.size[0] else Image.BICUBIC)
        if abs(angle) > 0.05:
            im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
        if self.glow:
            im = im.convert('RGBA')
            arr = np.asarray(im).astype(np.float32)
            rgb = arr[..., :3] * (arr[..., 3:4] / 255.0) * a
            im2 = Image.fromarray(rgb.clip(0, 255).astype(np.uint8), 'RGB')
            px, py = self.P(cx, cy)
            pos = (int(round(px - im.size[0] / 2)), int(round(py - im.size[1] / 2)))
            region = (pos[0], pos[1], pos[0] + im.size[0], pos[1] + im.size[1])
            base = self.img.crop(region)
            self.img.paste(ImageChops.add(base, im2), region[:2])
            return
        if a < 0.999:
            im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        px, py = self.P(cx, cy)
        pos = (int(round(px - im.size[0] / 2)), int(round(py - im.size[1] / 2)))
        paste_rgba(self.img, im, pos)

    def shadow(self, x0, y0, x1, y1, r=20, blur=30, a=0.5, dy=18, col=(0, 0, 0)):
        if self.glow or a <= 0.003: return
        spr = shadow_sprite(x1 - x0, y1 - y0, r, blur)
        pad = blur * 2
        self.sprite(tint(spr, col), (x0 + x1) / 2, (y0 + y1) / 2 + dy, (x1 - x0) + 2 * pad, a=a)


def paste_rgba(dst, im, pos):
    iw, ih = dst.size
    x, y = pos
    if x >= iw or y >= ih or x + im.size[0] <= 0 or y + im.size[1] <= 0: return
    cx0, cy0 = max(0, -x), max(0, -y)
    cx1, cy1 = min(im.size[0], iw - x), min(im.size[1], ih - y)
    sub = im.crop((cx0, cy0, cx1, cy1))
    dst.alpha_composite(sub, (x + cx0, y + cy0))

_shc = {}
def shadow_sprite(w, h, r, blur):
    key = (int(w / 4), int(h / 4), int(r / 4), int(blur / 4))
    if key in _shc: return _shc[key]
    k = 0.25
    pad = blur * 2
    im = Image.new('L', (int((w + 2 * pad) * k) + 2, int((h + 2 * pad) * k) + 2), 0)
    ImageDraw.Draw(im).rounded_rectangle([pad * k, pad * k, (pad + w) * k, (pad + h) * k], radius=r * k, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(blur * k / 2))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.putalpha(im)
    _shc[key] = out
    return out

_tc = {}
def tint(spr, col):
    key = (id(spr), col)
    if key in _tc: return _tc[key]
    out = Image.new('RGBA', spr.size, col + (0,)); out.putalpha(spr.getchannel('A'))
    _tc[key] = out
    return out

# ---------------------------------------------------------------- sprites
R = 2.0  # sprite px per world px
_spr = {}
def sp(name):
    if name in _spr: return _spr[name]
    f = globals()['mk_' + name]
    _spr[name] = f()
    return _spr[name]

def _sc(w, h):
    img = Image.new('RGBA', (int(w * R), int(h * R)), (0, 0, 0, 0))
    return img, Cv(img, R)

def mk_bill():
    w, h = 320, 150
    img, c = _sc(w, h)
    c.rect(2, 2, w - 2, h - 2, fill=GREEN, r=14)
    c.rect(12, 12, w - 12, h - 12, outline=(120, 214, 160), w=2, r=8)
    for i in range(7):
        c.line([(30, 30 + i * 15), (100, 30 + i * 15)], (25, 140, 78), 2)
        c.line([(220, 30 + i * 15), (290, 30 + i * 15)], (25, 140, 78), 2)
    c.ellipse(w / 2, h / 2, 46, fill=(26, 140, 78), outline=(140, 222, 175), w=3)
    c.text(w / 2, h / 2 + 2, '$', 'black', 58, BONE)
    c.text(22, 28, '1,000', 'mono', 18, (230, 250, 238), anchor='lm')
    c.text(w - 22, h - 26, '1,000', 'mono', 18, (230, 250, 238), anchor='rm')
    return img

def mk_bill_plain():
    w, h = 320, 150
    img, c = _sc(w, h)
    c.rect(2, 2, w - 2, h - 2, fill=GREEN, r=14)
    c.rect(12, 12, w - 12, h - 12, outline=(120, 214, 160), w=2, r=8)
    c.text(26, 30, '1,000', 'mono', 18, (230, 250, 238), anchor='lm')
    c.text(w - 26, h - 28, '1,000', 'mono', 18, (230, 250, 238), anchor='rm')
    c.ellipse(w / 2, h / 2 + 30, 10, fill=(26, 140, 78))
    return img

def mk_stack():
    w, h = 360, 200
    img, c = _sc(w, h)
    b = sp('bill')
    for i, (dx, dy, an) in enumerate([(-10, 18, -4), (6, 8, 3), (0, 0, 0)]):
        c.shadow(w / 2 - 160 + dx, h / 2 - 75 + dy, w / 2 + 160 + dx, h / 2 + 75 + dy, r=14, blur=10, a=0.35, dy=6)
        c.sprite(b, w / 2 + dx, h / 2 + dy - 10, 320, angle=an)
    return img

def mk_coin():
    w = 120
    img, c = _sc(w, w)
    c.ellipse(60, 60, 56, fill=(150, 150, 142))
    c.ellipse(60, 60, 50, fill=(200, 199, 190))
    c.ellipse(56, 55, 44, fill=(222, 221, 212))
    c.ellipse(60, 60, 38, outline=(160, 160, 152), w=3)
    c.text(60, 62, '¢', 'black', 50, (120, 120, 112))
    return img

def mk_card_red(kind):
    w, h = 320, 200
    img, c = _sc(w + 40, h + 40)
    c.ox = -20; c.oy = -20
    c.rect(0, 0, w, h, fill=(24, 18, 18), r=22, outline=RED, w=3)
    if kind == 'tc':
        c.rect(28, 58, 82, 98, fill=(70, 60, 50), r=8)
        c.line([(28, 78), (82, 78)], (40, 34, 30), 2)
        c.text(30, 140, 'TARJETA DE', 'black', 30, RED, anchor='lm')
        c.text(30, 174, 'CRÉDITO', 'black', 30, RED, anchor='lm')
        c.text(w - 26, 36, '•••• 0000', 'monob', 18, (150, 90, 85), anchor='rm')
    else:
        c.text(30, 40, 'CONTRATO', 'monob', 18, (150, 90, 85), anchor='lm')
        for i in range(3):
            c.line([(30, 76 + i * 18), (210 - i * 40, 76 + i * 18)], (90, 50, 48), 4)
        c.text(30, 160, 'PRÉSTAMO', 'black', 40, RED, anchor='lm')
    return img

def mk_card_tc(): return mk_card_red('tc')
def mk_card_pr(): return mk_card_red('pr')

def mk_card_glow(kind):
    w, h = 320, 200
    img = Image.new('RGBA', (int((w + 40) * R), int((h + 40) * R)), (0, 0, 0, 0))
    c = Cv(img, R); c.ox = -20; c.oy = -20
    c.rect(0, 0, w, h, outline=RED, w=6, r=22)
    if kind == 'tc':
        c.text(30, 140, 'TARJETA DE', 'black', 30, RED, anchor='lm')
        c.text(30, 174, 'CRÉDITO', 'black', 30, RED, anchor='lm')
    else:
        c.text(30, 160, 'PRÉSTAMO', 'black', 40, RED, anchor='lm')
    return img
def mk_card_tc_g(): return mk_card_glow('tc')
def mk_card_pr_g(): return mk_card_glow('pr')

RECEIPT_ROWS = [
    ('hdr', 'RECIBO · PRÉSTAMO', ''),
    ('sep', '', ''),
    ('row', 'MONTO PRESTADO', '$1,000.00', 0),
    ('row', 'TASA ANUAL', '24.0%', 1),
    ('row', 'INTERESES', '$240.00', 1),
    ('row', 'COMISIÓN APERTURA', '$35.00', 1),
    ('row', 'CARGO POR SERVICIO', '$12.50', 1),
    ('row', 'SEGURO', '$18.00', 1),
    ('row', 'INTERÉS MORATORIO', '$22.40', 1),
    ('sep', '', ''),
    ('tot', 'TOTAL A PAGAR', '$1,327.90'),
    ('sep', '', ''),
    ('note', 'EJEMPLO ILUSTRATIVO', ''),
]
def _receipt(glow):
    w, h = 400, 1000
    img = Image.new('RGBA', (int(w * R), int(h * R)), (0, 0, 0, 0))
    c = Cv(img, R)
    if not glow:
        c.rect(0, 0, w, h, fill=BONE)
        # zigzag top edge (near camera end)
    y = 70
    for row in RECEIPT_ROWS:
        k = row[0]
        if k == 'hdr':
            if not glow: c.text(w / 2, y, row[1], 'mono', 24, BLACK)
            y += 70
        elif k == 'sep':
            if not glow:
                for xx in range(24, w - 24, 16): c.line([(xx, y), (xx + 8, y)], GRAY, 2)
            y += 50
        elif k == 'row':
            isred = row[3]
            if not glow: c.text(24, y, row[1], 'monob', 19, (60, 60, 60), anchor='lm')
            if isred or not glow:
                c.text(w - 24, y, row[2], 'mono', 26, RED if isred else BLACK, anchor='rm')
            y += 72
        elif k == 'tot':
            if not glow: c.text(24, y, row[1], 'mono', 24, BLACK, anchor='lm')
            y += 70
            c.text(w / 2, y, row[2], 'mono', 64, RED)
            y += 100
        elif k == 'note':
            if not glow: c.text(w / 2, y, row[1], 'monob', 16, GRAY)
            y += 60
    # flip so that header is at the bottom (the paper comes out header-first toward camera)
    return img
def mk_receipt(): return _receipt(False)
def mk_receipt_g(): return _receipt(True)

def mk_logo_light(): return Image.open(os.path.join(HERE, 'logo_light.png')).convert('RGBA')
def mk_logo_dark(): return Image.open(os.path.join(HERE, 'logo_dark.png')).convert('RGBA')

# ---------------------------------------------------------------- reusable drawings
def bank_icon(c, cx, cy, s, col, a=1.0, fill=None):
    """minimal bank pictogram, s = width"""
    u = s / 100.0
    c.poly([(cx - 50 * u, cy - 18 * u), (cx, cy - 46 * u), (cx + 50 * u, cy - 18 * u)], col, a)
    c.rect(cx - 46 * u, cy - 16 * u, cx + 46 * u, cy - 9 * u, fill=col, a=a)
    for i in range(4):
        x = cx - 33 * u + i * 22 * u
        c.rect(x - 5 * u, cy - 6 * u, x + 5 * u, cy + 26 * u, fill=col, a=a)
    c.rect(cx - 50 * u, cy + 29 * u, cx + 50 * u, cy + 37 * u, fill=col, a=a)

def person_icon(c, cx, cy, s, col, a=1.0):
    u = s / 100.0
    c.ellipse(cx, cy - 22 * u, 17 * u, fill=col, a=a)
    c.rect(cx - 32 * u, cy + 2 * u, cx + 32 * u, cy + 46 * u, r=28 * u, fill=col, a=a)

def check(c, cx, cy, s, col, w, a=1.0, prog=1.0):
    p1 = (cx - 0.45 * s, cy + 0.02 * s); p2 = (cx - 0.12 * s, cy + 0.33 * s); p3 = (cx + 0.5 * s, cy - 0.32 * s)
    if prog <= 0: return
    if prog < 0.4:
        u = prog / 0.4
        c.line([p1, (lerp(p1[0], p2[0], u), lerp(p1[1], p2[1], u))], col, w, a)
    else:
        u = (prog - 0.4) / 0.6
        c.line([p1, p2, (lerp(p2[0], p3[0], u), lerp(p2[1], p3[1], u))], col, w, a, joint='curve')

def arrow(c, x0, y0, x1, y1, col, w, a=1.0, head=26):
    ang = math.atan2(y1 - y0, x1 - x0)
    c.line([(x0, y0), (x1 - math.cos(ang) * head * 0.6, y1 - math.sin(ang) * head * 0.6)], col, w, a)
    hx, hy = x1, y1
    l = (hx - head * math.cos(ang - 0.45), hy - head * math.sin(ang - 0.45))
    r = (hx - head * math.cos(ang + 0.45), hy - head * math.sin(ang + 0.45))
    c.poly([(hx, hy), l, r], col, a)

# ---------------------------------------------------------------- backgrounds / post maps
BGS = 1.3
def make_bg(kind, seed):
    bw, bh = int(W * BGS), int(H * BGS)
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    if kind == 'dark':
        base = np.array(DARK, np.float32)[None, None] * np.ones((bh, bw, 1), np.float32)
        gx, gy = bw * (0.5 + rng.uniform(-.15, .15)), bh * (0.42 + rng.uniform(-.06, .06))
        d = np.sqrt(((xx - gx) / (bw * .55)) ** 2 + ((yy - gy) / (bh * .42)) ** 2)
        glow = np.exp(-d ** 2 * 1.6)[..., None]
        base = base + glow * np.array([10, 46, 26], np.float32)
        img = Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert('RGBA')
        c = Cv(img, 1.0)
        # studio grid, very faint
        for x in range(0, bw, 90): c.line([(x, 0), (x, bh)], (40, 60, 48), 1, a=0.35)
        for y in range(0, bh, 90): c.line([(0, y), (bw, y)], (40, 60, 48), 1, a=0.35)
        # far bokeh
        for i in range(22):
            x, y = rng.uniform(0, bw), rng.uniform(0, bh)
            r = rng.uniform(20, 90)
            col = GREEN if rng.random() < .6 else BONE
            c.ellipse(x, y, r, fill=col, a=rng.uniform(.04, .12))
        img = img.filter(ImageFilter.GaussianBlur(9))
    else:
        base = np.array(BONE, np.float32)[None, None] * np.ones((bh, bw, 1), np.float32)
        gx, gy = bw * 0.5, bh * 0.35
        d = np.sqrt(((xx - gx) / (bw * .6)) ** 2 + ((yy - gy) / (bh * .5)) ** 2)
        warm = np.array([4, 2, -6], np.float32) if kind == 'light' else np.array([6, 0, -16], np.float32)
        base = base + np.exp(-d ** 2)[..., None] * warm - (d[..., None] * 8)
        img = Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert('RGBA')
        c = Cv(img, 1.0)
        for x in range(0, bw, 72): c.line([(x, 0), (x, bh)], (226, 222, 212), 2, a=0.8)
        for y in range(0, bh, 72): c.line([(0, y), (bw, y)], (226, 222, 212), 2, a=0.8)
        for i in range(10):
            x, y = rng.uniform(0, bw), rng.uniform(0, bh)
            c.ellipse(x, y, rng.uniform(40, 120), fill=(255, 255, 255), a=rng.uniform(.2, .45))
        img = img.filter(ImageFilter.GaussianBlur(3.5))
    return img.convert('RGB')

def make_maps():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2); ny = (yy - H / 2) / (H / 2)
    d = np.sqrt(nx ** 2 * 1.0 + ny ** 2 * 0.55)
    vig_d = (1 - 0.62 * np.clip(d - 0.35, 0, 1.2) ** 1.6).clip(0.25, 1)[..., None]
    vig_l = (1 - 0.22 * np.clip(d - 0.45, 0, 1.2) ** 1.6).clip(0.6, 1)[..., None]
    # light beam (diagonal band), wider than frame for sliding
    bw = int(W * 1.8)
    yb, xb = np.mgrid[0:H, 0:bw].astype(np.float32)
    ang = math.radians(18)
    dist = (xb - bw * 0.35) * math.cos(ang) + (yb) * math.sin(ang) * -0.55
    beam = np.exp(-(dist / 120) ** 2) * 0.8 + np.exp(-(dist / 300) ** 2) * 0.5
    beam *= np.clip(1.15 - yb / H, 0, 1) ** 1.2
    rng = np.random.default_rng(7)
    grains = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    grains = [np.asarray(Image.fromarray(g).resize((W, H), Image.BILINEAR))[..., None] for g in grains]
    return vig_d, vig_l, beam.astype(np.float32), grains

def bokeh_sprite(r, col, blur):
    s = int(r * 2 + blur * 4)
    im = Image.new('RGBA', (s, s), col + (0,))
    m = Image.new('L', (s, s), 0)
    ImageDraw.Draw(m).ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    im.putalpha(m)
    return im

# ---------------------------------------------------------------- timeline
SCENES = [  # (start, end, kind, fn-name)
    (0.00, 4.70, 'dark', 's1'),
    (4.70, 11.30, 'dark', 's2'),
    (11.30, 20.90, 'light', 's3'),
    (20.90, 28.80, 'dark', 's4'),
    (28.80, 31.70, 'dark', 's5'),
    (31.70, 40.55, 'dark', 's6'),
    (40.55, 44.10, 'dark', 's7'),
    (44.10, 49.85, 'warm', 's8'),
    (49.85, 52.75, 'light', 's9'),
    (52.75, 99.0, 'dark', 's10'),
]
TRANS = {4.70: 'whip', 11.30: 'zoom', 20.90: 'whip', 28.80: 'whipv', 31.70: 'flare',
         40.55: 'zoom', 44.10: 'flare', 49.85: 'whip', 52.75: 'zoom'}
FLARES = [11.30, 31.70, 44.10, 52.75, 36.30]
FREEZES = [8.52, 23.96, 41.36]
HOLD = 0.38
HITS = FREEZES  # flash + punch

def anim_t(t):
    for f in FREEZES:
        if f <= t < f + HOLD: return f
    return t

def scene_at(t):
    for i, s in enumerate(SCENES):
        if s[0] <= t < s[1]: return i
    return len(SCENES) - 1

# ---------------------------------------------------------------- subtitles
# * = green keyword, ! = red keyword (what costs money)
SUBS = [
    (0.00, 'Tú le guardas *tu *dinero al banco'),
    (1.88, 'y el banco te paga *casi *nada'),
    (4.76, 'pero cuando tú le pides prestado'),
    (6.70, 'te cobra !muchísimo.'),
    (8.52, '¿Por qué?'),
    (9.70, 'Te lo explico *sin *filtro.'),
    (11.36, 'Cuando guardas dinero en una *cuenta *de *ahorros,'),
    (13.56, 'en muchos bancos te pagan *menos *del *1% *al *año,'),
    (16.68, '*mil *dólares guardados un año entero'),
    (18.84, 'y te ganas *unos *pocos *dólares.'),
    (20.96, 'Pero el banco no deja *tu *dinero'),
    (22.30, 'quieto en una caja.'),
    (23.96, '*Lo *presta'),
    (24.68, 'a otra persona'),
    (25.72, 'en un !préstamo o en una !tarjeta !de !crédito'),
    (28.16, 'y ahí le cobra !10, !20% !o !más.'),
    (31.76, 'Esa diferencia entre *lo *poquito que te paga a ti'),
    (34.30, 'y !lo !mucho que le cobra al otro'),
    (35.92, 'se llama *margen,'),
    (37.40, 'y es una de las formas principales'),
    (39.12, 'en que el banco !gana !dinero.'),
    (40.62, 'O sea,'),
    (41.36, 'el banco !hace !negocio con *tu *propio *dinero.'),
    (44.14, '*La *buena *noticia:'),
    (45.20, 'hay cuentas de ahorro que pagan *bastante *más.'),
    (47.68, '*Compara antes de dejar tu dinero dormido.'),
    (49.88, '¿Y a ti, *cuánto te paga tu banco?'),
    (51.70, 'Te leo en los *comentarios.'),
    (52.82, 'Sígueme en *Dinero *Sin *Filtro'),
    (54.76, None),
]
_subc = {}
def sub_img(text, light):
    key = (text, light)
    if key in _subc: return _subc[key]
    size = 62; maxw = 930
    f = font('black', size)
    words = []
    for wd in text.split(' '):
        col = 'n'
        if wd.startswith('*'): col, wd = 'g', wd[1:]
        elif wd.startswith('!'): col, wd = 'r', wd[1:]
        words.append((wd, col))
    lines = [[]]; cur = 0; sp_w = f.getlength(' ')
    for wd, col in words:
        wl = f.getlength(wd)
        if lines[-1] and cur + sp_w + wl > maxw:
            lines.append([]); cur = 0
        cur += (sp_w if lines[-1] else 0) + wl
        lines[-1].append((wd, col))
    lh = int(size * 1.18)
    im = Image.new('RGBA', (W, lh * len(lines) + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = BLACK if light else BONE
    cols = {'n': base, 'g': GREEN if not light else (22, 140, 76), 'r': RED}
    for li, ln in enumerate(lines):
        tw = sum(f.getlength(w) for w, _ in ln) + sp_w * (len(ln) - 1)
        x = (W - tw) / 2; y = 20 + li * lh
        for wd, col in ln:
            d.text((x, y), wd, font=f, fill=cols[col] + (255,))
            x += f.getlength(wd) + sp_w
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sa = im.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * (0.85 if not light else 0.35)))
    shc = Image.new('RGBA', im.size, ((0, 0, 0) if not light else (90, 80, 60)) + (0,)); shc.putalpha(sa)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.alpha_composite(shc, (0, 5)); out.alpha_composite(im)
    _subc[key] = out
    return out

# ================================================================= SCENES
# each returns camera dict: zoom, fx, fy, rot ; draws on c (main) and g (glow)

def s1(c, g, t, tr):
    cam = dict(zoom=lerp(1.0, 1.10, eio(pr(t, 0, 4.7))), fx=540, fy=lerp(1060, 1230, eio(pr(t, 0, 4.7))), rot=0)
    # floor reflection line
    c.rect(0, 1482, 1080, 1920, fill=(10, 11, 10), a=0.8)
    c.line([(80, 1482), (1000, 1482)], (60, 80, 66), 2, a=0.6)
    g.ellipse(540, 1482, 420, 18, fill=GREEN, a=0.25)
    # building
    bx = 540
    c.shadow(220, 1000, 860, 1480, r=10, blur=60, a=0.6, dy=20)
    c.poly([(195, 1000), (540, 815), (885, 1000)], (30, 33, 30))
    c.poly([(240, 985), (540, 840), (840, 985)], (22, 24, 22))
    c.line([(195, 1000), (540, 815), (885, 1000)], (120, 140, 125), 3, a=0.8)
    g.line([(195, 1000), (540, 815), (885, 1000)], GREEN, 3, a=0.35)
    c.rect(215, 1000, 865, 1062, fill=(34, 37, 34))
    c.line([(215, 1000), (865, 1000)], (150, 165, 152), 2, a=0.6)
    c.text(540, 1032, 'B A N C O', 'monob', 28, (150, 158, 150))
    # door glow
    c.rect(455, 1150, 625, 1414, fill=(4, 6, 5))
    door_pulse = 0.55 + 0.25 * math.sin(tr * 2.2)
    g.rect(470, 1170, 610, 1414, fill=GREEN, a=0.30 * door_pulse)
    c.rect(470, 1180, 610, 1414, fill=(14, 40, 26), a=0.6)
    for x in (265, 395, 685, 815):
        c.rect(x - 34, 1062, x + 34, 1414, fill=(40, 43, 40))
        c.rect(x - 34, 1062, x - 20, 1414, fill=(62, 66, 62))
        c.rect(x + 22, 1062, x + 34, 1414, fill=(26, 28, 26))
        c.rect(x - 42, 1062, x + 42, 1078, fill=(48, 52, 48))
    for i, (wd, y) in enumerate([(700, 1414), (740, 1436), (780, 1458)]):
        c.rect(540 - wd / 2, y, 540 + wd / 2, y + 24, fill=(36 - i * 4, 39 - i * 4, 36 - i * 4))
        c.line([(540 - wd / 2, y), (540 + wd / 2, y)], (90, 100, 92), 2, a=0.6)
    # light spill from door on steps
    g.poly([(470, 1414), (610, 1414), (700, 1482), (380, 1482)], GREEN, a=0.18 * door_pulse)

    # stack of bills floating into the door
    u = pr(t, 0.15, 2.75)
    if u < 1:
        e = eio(u)
        x = lerp(820, 540, e) + 30 * math.sin(t * 1.7) * (1 - e)
        y = lerp(1760, 1300, e) + 18 * math.sin(t * 2.3) * (1 - e)
        s = lerp(1.25, 0.16, e ** 0.9)
        ang = lerp(-16, 0, e) + 3 * math.sin(t * 1.3) * (1 - e)
        a = 1 - pr(u, 0.86, 1.0)
        c.shadow(x - 150 * s, y + 80 * s, x + 150 * s, y + 120 * s, r=40, blur=40, a=0.5 * a, dy=0)
        c.sprite(sp('stack'), x, y, 360 * s, angle=ang, a=a)
        g.sprite(sp('stack'), x, y, 360 * s, angle=ang, a=0.25 * a)
    # the tiny coin coming back
    if t >= 3.15:
        k = t - 3.15
        floor = 1560
        x = 540 + 120 * eo(pr(k, 0, 1.4))
        s = lerp(0.35, 1.0, eo(pr(k, 0, 0.6)))
        # bounce physics: drop + bounces
        bounces = [(0.0, 0.42, 1330, floor), (0.42, 0.72, None, 70), (0.72, 0.92, None, 28), (0.92, 1.04, None, 9)]
        y = floor
        for a0, a1, y0, hgt in bounces:
            if a0 <= k < a1:
                q = (k - a0) / (a1 - a0)
                if y0 is not None:
                    y = lerp(y0, floor, q ** 2)
                else:
                    y = floor - hgt * 4 * q * (1 - q)
        spin = abs(math.cos(k * 9)) * 0.8 + 0.2 if k < 1.0 else 1.0
        c.ellipse(x, floor + 22 * s, 40 * s, 8 * s, fill=(0, 0, 0), a=0.5)
        c.sprite(sp('coin'), x, y, 56 * s, sy=1.0, angle=0) if spin > .99 else c.sprite(sp('coin').resize((int(240 * spin) + 1, 240)), x, y, 56 * s * spin)
        g.ellipse(x, y, 30 * s, fill=(200, 200, 190), a=0.18)
        if k > 1.1:
            a = pr(k, 1.1, 1.35)
            c.text(x, floor + 70, '¢', 'mono', 30, GRAY, a=a * 0.0)
    return cam

def s2(c, g, t, tr):
    u = t - 4.70
    cam = dict(zoom=lerp(1.0, 1.07, eio(pr(u, 0, 3.8))), fx=540, fy=lerp(1080, 1180, eio(pr(u, 0, 3.8))), rot=0)
    # exit door close-up
    c.rect(0, 0, 1080, 1180, fill=(24, 26, 24), a=0.0)
    for x in (230, 850):
        c.rect(x - 70, 520, x + 70, 1190, fill=(40, 43, 40))
        c.rect(x - 70, 520, x - 45, 1190, fill=(62, 66, 62))
        c.rect(x + 48, 520, x + 70, 1190, fill=(26, 28, 26))
    c.rect(120, 480, 960, 570, fill=(36, 39, 36))
    c.line([(120, 480), (960, 480)], (140, 150, 142), 2, a=0.6)
    c.text(540, 526, 'S A L I D A', 'monob', 34, (175, 180, 175))
    c.rect(330, 610, 750, 1190, fill=(5, 6, 5))
    g.rect(350, 630, 730, 1190, fill=RED, a=0.10 + 0.04 * math.sin(tr * 3))
    c.rect(330, 1190, 750, 1210, fill=(50, 54, 50))
    c.rect(0, 1210, 1080, 1920, fill=(10, 11, 10), a=0.85)
    # receipt unrolling toward camera
    p = eo(pr(u, 0.55, 3.6)) if u < 3.6 else 1.0
    if u >= 0.55:
        rec = sp('receipt'); recg = sp('receipt_g')
        L = max(0.02, p)
        top_y = 1180; top_w = 300
        bot_y = lerp(top_y + 40, 2050, L)
        bot_w = lerp(top_w, 980, L ** 0.8)
        drift = 12 * math.sin(tr * 1.4)
        quad = [(540 - top_w / 2, top_y), (540 + top_w / 2, top_y), (540 + bot_w / 2 + drift, bot_y), (540 - bot_w / 2 + drift, bot_y)]
        # visible part: bottom L of the (rotated) sprite = rows near header end
        hh = rec.size[1]
        crop = (0, int(hh * (1 - L)), rec.size[0], hh)
        warp_into(c, rec, crop, quad, shadow=True)
        warp_into(g, recg, crop, quad, glow=True, a=0.9)
    # ¿POR QUÉ? overlay
    if tr >= 8.52:
        q = tr - 8.52
        dim = 0.55 * eo(pr(q, 0, 0.15))
        if tr >= 9.70:
            dim = lerp(0.55, 0.82, eo(pr(tr, 9.70, 9.9)))
        c.rect(0, 0, 1080, 1920, fill=(6, 7, 6), a=dim)
        if tr < 9.75:
            s = lerp(1.35, 1.0, eo(pr(q, 0, 0.14)))
            a = pr(q, 0, 0.06) * (1 - pr(tr, 9.62, 9.75))
            c.text(540, 880, '¿POR QUÉ?', 'black', 175 * s, BONE, a=a)
            g.text(540, 880, '¿POR QUÉ?', 'black', 175 * s, (200, 255, 220), a=0.55 * a)
            c.rect(330, 1000, 750, 1008, fill=RED, a=a * eo(pr(q, 0.1, 0.4)))
            g.rect(330, 1000, 750, 1008, fill=RED, a=a)
        else:
            q2 = tr - 9.70
            a1 = eo(pr(q2, 0, 0.25))
            c.text(540, 800 + 20 * (1 - a1), 'TE LO EXPLICO', 'black', 84, BONE, a=a1)
            a2 = eo(pr(q2, 0.55, 0.85))
            s2_ = lerp(1.25, 1.0, a2)
            c.text(540, 940, 'SIN FILTRO', 'black', 140 * s2_, GREEN, a=a2)
            g.text(540, 940, 'SIN FILTRO', 'black', 140 * s2_, GREEN, a=0.9 * a2)
            cam = dict(zoom=1.0 + 0.04 * eio(pr(q2, 0, 1.6)), fx=540, fy=900, rot=0)
    return cam

def warp_into(c, spr, crop, quad, shadow=False, glow=False, a=1.0):
    src = spr.crop(crop)
    sw, sh = src.size
    if sh < 2: return
    qs = [c.P(*p) for p in quad]
    minx = int(min(p[0] for p in qs)) - 2; miny = int(min(p[1] for p in qs)) - 2
    maxx = int(max(p[0] for p in qs)) + 2; maxy = int(max(p[1] for p in qs)) + 2
    ow, oh = maxx - minx, maxy - miny
    dst = [(p[0] - minx, p[1] - miny) for p in qs]
    srcpts = [(0, 0), (sw, 0), (sw, sh), (0, sh)]
    coeffs = persp_coeffs(dst, srcpts)
    im = src.transform((ow, oh), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    if shadow and not c.glow:
        m = im.getchannel('A').resize((max(1, ow // 8), max(1, oh // 8))).filter(ImageFilter.GaussianBlur(3)).resize((ow, oh))
        shd = Image.new('RGBA', (ow, oh), (0, 0, 0, 0)); shd.putalpha(m.point(lambda v: int(v * 0.7)))
        paste_rgba(c.img, shd, (minx + int(10 * c.s), miny + int(40 * c.s)))
    if c.glow:
        arr = np.asarray(im).astype(np.float32)
        rgb = arr[..., :3] * arr[..., 3:4] / 255 * a
        base = c.img.crop((minx, miny, maxx, maxy))
        c.img.paste(ImageChops.add(base, Image.fromarray(rgb.clip(0, 255).astype(np.uint8))), (minx, miny))
    else:
        # simple depth shading: darker far away
        paste_rgba(c.img, im, (minx, miny))

def persp_coeffs(pa, pb):
    m = []
    for p1, p2 in zip(pa, pb):
        m.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        m.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(m, float); B = np.array(pb, float).reshape(8)
    return np.linalg.solve(A, B).tolist()

def s3(c, g, t, tr):
    u = t - 11.30
    fy = lerp(1000, 1120, eio(pr(t, 16.45, 17.25)))
    cam = dict(zoom=lerp(1.0, 1.04, eio(pr(u, 0, 9.6))), fx=540, fy=fy, rot=0)
    ent = eo(pr(u, 0.0, 0.55))
    dy = 90 * (1 - ent)
    X0, X1, Y0, Y1 = 140, 940, 560 + dy, 1730 + dy
    c.shadow(X0, Y0, X1, Y1, r=48, blur=60, a=0.22 * ent, dy=30, col=(60, 50, 30))
    c.rect(X0, Y0, X1, Y1, fill=WHITE, r=48, a=ent)
    c.rect(X0, Y0, X1, Y0 + 120, fill=(244, 242, 236), r=48, a=ent)
    c.rect(X0, Y0 + 70, X1, Y0 + 120, fill=(244, 242, 236), a=ent)
    c.ellipse(X0 + 70, Y0 + 60, 12, fill=GREEN, a=ent)
    c.text(X0 + 98, Y0 + 60, 'CUENTA DE AHORROS', 'xb', 34, BLACK, a=ent, anchor='lm', track=3)
    c.text(X1 - 50, Y0 + 60, '•••• 4821', 'monob', 24, GRAY, a=ent, anchor='rm')
    a2 = ent * eo(pr(u, 0.4, 0.9))
    c.text(540, Y0 + 190, 'TASA ANUAL', 'monob', 30, GRAY, a=a2, track=6)
    # big percentage
    q = pr(t, 14.40, 16.05)
    if q < 1:
        v = lerp(4.00, 0.40, eio(q))
        s = f'{v:.2f}%'
        col = BLACK
    else:
        s = '<1%'
        col = BLACK
    big_s = 1.0 + 0.08 * math.exp(-max(0, t - 16.05) * 6) * (t > 16.05)
    c.text(540, Y0 + 340, s, 'mono', 170 * big_s, col, a=a2)
    if q > 0 and q < 1:
        c.text(860, Y0 + 300, '↓', 'black', 70, GRAY, a=a2 * 0.8)
    al = eo(pr(t, 15.4, 15.9))
    c.rect(540 - 330, Y0 + 445, 540 + 330, Y0 + 525, fill=(232, 246, 238), r=40, a=al)
    c.text(540, Y0 + 486, 'MENOS DE 1% AL AÑO', 'black', 46, (22, 130, 72), a=al)
    # divider
    c.line([(X0 + 60, Y0 + 590), (X1 - 60, Y0 + 590)], (225, 222, 214), 3, a=ent)
    # ---- counter section
    a3 = eo(pr(t, 16.5, 16.95))
    cnt = eo(pr(t, 16.70, 17.45))
    c.text(540, Y0 + 700, f'${int(round(1000 * cnt)):,}', 'mono', 120, BLACK, a=a3)
    c.text(540, Y0 + 800, 'GUARDADOS 1 AÑO', 'black', 44, BLACK, a=a3, track=2)
    # months timeline
    tl = eio(pr(t, 17.5, 18.9))
    bx0, bx1, by = X0 + 90, X1 - 90, Y0 + 875
    c.rect(bx0, by - 4, bx1, by + 4, fill=(230, 227, 220), r=4, a=a3)
    c.rect(bx0, by - 4, lerp(bx0, bx1, tl), by + 4, fill=BLACK, r=4, a=a3 * (tl > 0.005))
    for i in range(13):
        x = lerp(bx0, bx1, i / 12)
        c.ellipse(x, by, 6, fill=BLACK if i / 12 <= tl + 1e-3 else (210, 206, 198), a=a3)
    c.text(bx0, by + 32, 'MES 0', 'monob', 20, GRAY, a=a3, anchor='lm')
    c.text(bx1, by + 32, 'MES 12', 'monob', 20, GRAY, a=a3, anchor='rm')
    # gains
    a4 = eo(pr(t, 18.85, 19.25))
    c.text(X0 + 90, Y0 + 975, 'GANAS:', 'black', 40, BLACK, a=a4, anchor='lm')
    c.text(X0 + 260, Y0 + 975, '→', 'black', 40, GRAY, a=a4, anchor='lm')
    gb0, gb1, gy = X0 + 90, X1 - 90, Y0 + 1040
    c.rect(gb0, gy - 18, gb1, gy + 18, fill=(236, 233, 226), r=18, a=a4)
    grow = eo(pr(t, 19.2, 20.6))
    c.rect(gb0, gy - 18, gb0 + 36 + 8 * grow, gy + 18, fill=GREEN, r=18, a=a4)
    g.rect(gb0, gy - 18, gb0 + 36 + 8 * grow, gy + 18, fill=GREEN, a=0.4 * a4)
    c.text(gb1, gy - 50, '100%', 'monob', 20, (190, 186, 178), a=a4, anchor='rm')
    a5 = eo(pr(t, 19.45, 19.85))
    c.text(X0 + 310, Y0 + 975, 'UNOS POCOS DÓLARES', 'black', 36, (22, 140, 76), a=a5, anchor='lm')
    c.text(540, Y0 + 1120, 'Ejemplo ilustrativo', 'semi', 24, GRAY, a=ent)
    return cam

def safe_door(c, g, f, t):
    """safe body + door swinging. f in [0,1] open fraction."""
    X0, X1, Y0, Y1 = 230, 850, 700, 1400
    c.shadow(X0, Y0, X1, Y1, r=30, blur=70, a=0.7, dy=40)
    c.rect(X0, Y0, X1, Y1, fill=(44, 47, 44), r=34)
    c.rect(X0 + 6, Y0 + 6, X1 - 6, Y1 - 6, fill=(34, 37, 34), r=30)
    c.line([(X0 + 30, Y0 + 3), (X1 - 30, Y0 + 3)], (110, 118, 110), 3, a=0.8)
    for x in (X0 + 70, X1 - 70):
        c.rect(x - 30, Y1, x + 30, Y1 + 30, fill=(26, 28, 26), r=6)
    # interior
    ix0, ix1, iy0, iy1 = 275, 805, 745, 1355
    c.rect(ix0, iy0, ix1, iy1, fill=(7, 8, 7), r=14)
    for yy in (950, 1150):
        c.rect(ix0 + 10, yy, ix1 - 10, yy + 10, fill=(30, 33, 30))
        c.line([(ix0 + 10, yy), (ix1 - 10, yy)], (70, 76, 70), 2, a=f)
    # light beam inside
    if f > 0.25:
        b = pr(f, 0.25, 1)
        g.poly([(500, iy0), (580, iy0), (760, iy1), (320, iy1)], (210, 255, 230), a=0.22 * b)
        c.poly([(500, iy0), (580, iy0), (760, iy1), (320, iy1)], (210, 240, 220), a=0.07 * b)
        g.rect(470, iy0, 610, iy0 + 10, fill=WHITE, a=0.8 * b)
    # door
    ang = f * math.radians(112)
    hinge = ix0
    wd = ix1 - ix0
    xe = hinge + wd * math.cos(ang)
    persp = 1 + 0.22 * math.sin(ang)
    hh = (iy1 - iy0)
    ye0 = iy0 - (persp - 1) * hh / 2; ye1 = iy1 + (persp - 1) * hh / 2
    if ang < math.pi / 2:
        face = (52, 56, 52)
        c.poly([(hinge, iy0), (xe, ye0), (xe, ye1), (hinge, iy1)], face)
        c.poly([(hinge, iy0), (xe, ye0), (xe, ye0 + 8), (hinge, iy0 + 8)], (80, 86, 80))
        cx = (hinge + xe) / 2; cy = (iy0 + iy1) / 2
        k = max(0.02, math.cos(ang))
        c.ellipse(cx, cy, 110 * k, 110 * (1 + (persp - 1) / 2), fill=(40, 43, 40), outline=(120, 128, 120), w=4)
        c.ellipse(cx, cy, 70 * k, 70, fill=(30, 32, 30), outline=(90, 96, 90), w=3)
        if k > 0.15:
            for i in range(12):
                a_ = math.radians(i * 30 + t * 0)
                c.line([(cx + 70 * k * math.cos(a_), cy + 70 * math.sin(a_)), (cx + 90 * k * math.cos(a_), cy + 90 * math.sin(a_))], (120, 128, 120), 3)
            c.ellipse(cx, cy, 18 * k, 18, fill=(150, 158, 150))
            for i in range(3):
                a_ = math.radians(i * 120 + 90 + f * 400)
                c.line([(cx, cy), (cx + 60 * k * math.cos(a_), cy + 60 * math.sin(a_))], (150, 158, 150), 8)
        c.line([(xe, ye0), (xe, ye1)], (110, 118, 110), 3, a=0.7)
    else:
        face = (30, 33, 30)
        c.poly([(hinge, iy0), (xe, ye0), (xe, ye1), (hinge, iy1)], face)
        c.line([(xe, ye0), (xe, ye1)], (90, 96, 90), 4)
        for k_ in range(4):
            yy = lerp(iy0 + 80, iy1 - 80, k_ / 3)
            c.rect(min(xe, hinge) + 10, yy - 6, max(xe, hinge) - 10, yy + 6, fill=(50, 54, 50), r=4)

def s4(c, g, t, tr):
    u = t - 20.90
    pan = eio(pr(t, 24.45, 25.75)) * 900
    cam = dict(zoom=lerp(1.0, 1.12, eio(pr(t, 20.9, 24.0))) - 0.07 * eio(pr(t, 24.45, 25.75)), fx=540,
               fy=lerp(1100, 1060, eio(pr(u, 0, 3))), rot=0)
    c.ox = pan; g.ox = pan
    c.rect(-200 + pan, 1430, 2200, 1920, fill=(10, 11, 10), a=0.8)
    c.line([(-200, 1430), (2200, 1430)], (60, 80, 66), 2, a=0.5)
    f = eio(pr(t, 21.55, 23.75))
    safe_door(c, g, f, t)
    # bills flying to the person
    PX = 1440
    for i in range(6):
        t0 = 24.45 + i * 0.13
        q = pr(t, t0, t0 + 1.25)
        if 0 < q < 1:
            e = eio(q)
            x0, y0 = 540, 1050
            x1, y1 = PX + (i - 2.5) * 20, 1230 - i * 4
            cx = lerp(x0, x1, e)
            cy = lerp(y0, y1, e) - math.sin(e * math.pi) * (260 + 40 * (i % 3))
            ang = math.sin(t * 7 + i) * 25 + (i - 3) * 6
            fl = 0.55 + 0.45 * abs(math.cos(t * 9 + i * 1.3))
            s = lerp(0.6, 0.9, math.sin(e * math.pi)) * (1 - 0.35 * e)
            a = 1 - pr(q, 0.85, 1)
            c.sprite(sp('bill'), cx, cy, 320 * s, angle=ang, a=a, sy=fl)
            g.sprite(sp('bill'), cx, cy, 320 * s, angle=ang, a=0.25 * a, sy=fl)
    # person silhouette
    ap = eo(pr(t, 24.6, 25.4))
    if ap > 0:
        c.shadow(PX - 200, 1380, PX + 200, 1440, r=30, blur=30, a=0.6 * ap, dy=0)
        c.ellipse(PX, 880, 82, fill=(34, 37, 34), a=ap)
        c.rect(PX - 34, 955, PX + 34, 1010, fill=(30, 33, 30), a=ap)
        c.rect(PX - 215, 1000, PX + 215, 1440, r=120, fill=(34, 37, 34), a=ap)
        c.rect(PX - 215, 1200, PX + 215, 1440, fill=(34, 37, 34), a=ap)
        g.arc(PX, 880, 84, 200, 340, GREEN, 4, a=0.6 * ap)
        g.arc(PX - 95, 1120, 120, 200, 270, GREEN, 4, a=0.4 * ap)
        g.arc(PX + 95, 1120, 120, 270, 340, GREEN, 4, a=0.4 * ap)
        c.arc(PX, 880, 82, 205, 335, (120, 200, 150), 3, a=0.6 * ap)
        # received money stack in front of body
        n = sum(1 for i in range(6) if t > 24.45 + i * 0.13 + 1.2)
        for k in range(n):
            c.sprite(sp('bill_plain'), PX, 1250 - k * 7, 230, a=ap)
    # cards
    for kind, t0, x, y, an in (('pr', 26.20, PX - 300, 1170, 8), ('tc', 27.10, PX + 300, 1170, -8)):
        q = pr(t, t0, t0 + 0.45)
        if q > 0:
            s = eback(q)
            yy = y + 10 * math.sin(tr * 2 + x)
            c.shadow(x - 150 * s, yy - 80, x + 150 * s, yy + 110, r=22, blur=40, a=0.6 * q, dy=30)
            c.sprite(sp('card_' + kind), x, yy, 360 * s, angle=an, a=clamp(q * 2))
            g.sprite(sp('card_' + kind + '_g'), x, yy, 360 * s, angle=an, a=0.9 * clamp(q * 2))
    # LO PRESTA
    if 23.96 <= tr < 25.2:
        q = tr - 23.96
        s = lerp(1.4, 1.0, eo(pr(q, 0, 0.14)))
        a = pr(q, 0, 0.05) * (1 - pr(tr, 24.85, 25.2))
        # draw in screen space (cancel pan)
        c.ox = 0; g.ox = 0
        c.rect(0, 0, 1080, 1920, fill=(5, 6, 5), a=0.35 * a)
        c.text(540, 1060, 'LO PRESTA', 'black', 150 * s, BONE, a=a)
        g.text(540, 1060, 'LO PRESTA', 'black', 150 * s, GREEN, a=0.9 * a)
        c.ox = pan; g.ox = pan
    c.ox = 0; g.ox = 0
    return cam

PX_PER_PCT = 38
def chart_axes(c, base, x0, x1, a=1.0, top_pct=20):
    for p in range(0, top_pct + 1, 5):
        y = base - p * PX_PER_PCT
        c.line([(x0, y), (x1, y)], (60, 66, 62) if p else (140, 146, 140), 2 if p == 0 else 1, a=a * (0.9 if p == 0 else 0.6))
        c.text(x0 - 14, y, f'{p}%', 'monob', 22, GRAY, a=a, anchor='rm')

def neon_bar(c, g, x0, x1, base, hgt, col, a=1.0):
    if hgt <= 0.5: return
    c.rect(x0, base - hgt, x1, base, fill=col, a=a)
    c.rect(x0, base - hgt, x0 + (x1 - x0) * 0.22, base, fill=sc(col, 1.18), a=a * 0.6)
    c.rect(x0, base - hgt, x1, base - hgt + 6, fill=mix(col, WHITE, 0.5), a=a)
    g.rect(x0 - 4, base - hgt - 4, x1 + 4, base, outline=col, w=8, a=0.9 * a)
    g.rect(x0, base - hgt, x1, base, fill=col, a=0.22 * a)

def s5(c, g, t, tr):
    u = t - 28.80
    h2 = eo(pr(t, 29.55, 30.45))
    cam = dict(zoom=lerp(1.02, 1.08, eio(pr(u, 0, 2.9))), fx=560, fy=lerp(1180, 960, eio(pr(t, 29.6, 30.8))), rot=0)
    base = 1520
    ent = eo(pr(u, 0, 0.35))
    chart_axes(c, base, 150, 960, a=ent)
    # green tiny
    neon_bar(c, g, 190, 340, base, 0.8 * PX_PER_PCT, GREEN, a=ent)
    c.text(265, base - 70, '<1%', 'mono', 44, GREEN, a=ent)
    g.text(265, base - 70, '<1%', 'mono', 44, GREEN, a=0.5 * ent)
    c.text(265, base + 46, 'TE PAGA', 'black', 30, GRAY, a=ent)
    h1 = eo(pr(t, 28.95, 29.55))
    neon_bar(c, g, 430, 610, base, 10 * PX_PER_PCT * h1, RED)
    if h1 > 0.05:
        v = 10 * h1
        c.text(520, base - 10 * PX_PER_PCT * h1 - 50, f'{v:.0f}%', 'mono', 64, RED, a=pr(h1, 0.05, 0.3))
        g.text(520, base - 10 * PX_PER_PCT * h1 - 50, f'{v:.0f}%', 'mono', 64, RED, a=0.9 * pr(h1, 0.05, 0.3))
    extra = 2.2 * eo(pr(t, 30.5, 31.6))
    hh = (20 * h2 + extra) * PX_PER_PCT
    neon_bar(c, g, 690, 870, base, hh, RED)
    if h2 > 0.05:
        v = 20 * h2
        y = base - hh - 60
        c.text(780, y, f'{v:.0f}%', 'mono', 72, RED, a=pr(h2, 0.05, 0.3))
        g.text(780, y, f'{v:.0f}%', 'mono', 72, RED, a=0.9 * pr(h2, 0.05, 0.3))
        a_m = eo(pr(t, 30.75, 31.1))
        c.text(780, y - 70, 'O MÁS', 'black', 46, RED, a=a_m)
        g.text(780, y - 70, 'O MÁS', 'black', 46, RED, a=0.8 * a_m)
        arrow(c, 780, y - 110, 780, y - 170 - 10 * math.sin(tr * 6), RED, 6, a=a_m, head=24)
    a_c = eo(pr(t, 29.0, 29.4))
    c.text(650, base + 46, 'TE COBRA', 'black', 30, RED, a=a_c)
    return cam

def s6(c, g, t, tr):
    global PX_PER_PCT
    PX_PER_PCT = 34
    try:
        return _s6(c, g, t, tr)
    finally:
        PX_PER_PCT = 38

def _s6(c, g, t, tr):
    u = t - 31.70
    cam = dict(zoom=lerp(1.0, 1.04, eio(pr(u, 0, 8.8))), fx=540, fy=lerp(1010, 1110, eio(pr(t, 37.2, 38.2))), rot=0)
    base = 1400
    redH = 20 * PX_PER_PCT
    ent = eo(pr(u, 0, 0.45))
    for p in range(0, 21, 5):
        y = base - p * PX_PER_PCT
        c.line([(110, y), (970, y)], (55, 60, 56), 1 if p else 2, a=0.55 * ent)
    # bars
    gx0, gx1 = 150, 340; rx0, rx1 = 740, 930
    gh = 0.8 * PX_PER_PCT
    neon_bar(c, g, gx0, gx1, base, gh, GREEN, a=ent)
    neon_bar(c, g, rx0, rx1, base, redH * eo(pr(u, 0.0, 0.5)), RED, a=1)
    c.text((gx0 + gx1) / 2, base - gh - 44, '<1%', 'mono', 44, GREEN, a=ent)
    c.text((rx0 + rx1) / 2, base - redH - 50, '20%', 'mono', 60, RED, a=ent)
    g.text((rx0 + rx1) / 2, base - redH - 50, '20%', 'mono', 60, RED, a=0.8 * ent)
    # guide lines (diferencia)
    gl = eio(pr(t, 32.1, 32.9))
    if gl > 0:
        yg = base - gh; yr = base - redH
        x = gx1 + 10
        while x < lerp(gx1, rx0, gl) - 4:
            c.line([(x, yg), (min(x + 14, rx0 - 6), yg)], GREEN, 3, a=0.9); x += 26
        x = rx0 - 10
        while x > lerp(rx0, gx1, gl) + 4:
            c.line([(x, yr), (max(x - 14, gx1 + 6), yr)], RED, 3, a=0.9); x -= 26
    # labels
    la = eback(pr(t, 33.2, 33.6))
    if la > 0:
        c.text((gx0 + gx1) / 2, base + 50, 'LO QUE TE', 'black', 30, GREEN, a=clamp(la))
        c.text((gx0 + gx1) / 2, base + 88, 'PAGA A TI', 'black', 30, GREEN, a=clamp(la))
    lb = eback(pr(t, 34.82, 35.22))
    if lb > 0:
        c.text((rx0 + rx1) / 2, base + 50, 'LO QUE LE COBRA', 'black', 30, RED, a=clamp(lb))
        c.text((rx0 + rx1) / 2, base + 88, 'AL OTRO', 'black', 30, RED, a=clamp(lb))
        g.text((rx0 + rx1) / 2, base + 50, 'LO QUE LE COBRA', 'black', 30, RED, a=0.5 * clamp(lb))
    # MARGEN region
    m = eo(pr(t, 36.25, 36.65))
    if m > 0:
        mx0, mx1 = gx1 + 30, rx0 - 30
        y0 = base - redH; y1 = base - gh
        hcur = lerp(y1, y0, m)
        pulse = 0.85 + 0.15 * math.sin(tr * 5)
        c.rect(mx0, hcur, mx1, y1, fill=GREEN, a=0.40 * pulse, r=8)
        c.rect(mx0, hcur, mx1, y1, outline=(120, 230, 165), w=3, r=8, a=0.9)
        g.rect(mx0, hcur, mx1, y1, outline=GREEN, w=10, a=0.8 * pulse)
        g.rect(mx0, hcur, mx1, y1, fill=GREEN, a=0.18 * pulse)
        if m > 0.6:
            am = pr(m, 0.6, 1)
            cx = (mx0 + mx1) / 2
            arrow(c, cx, (y0 + y1) / 2 - 90, cx, y0 + 16, WHITE, 5, a=am, head=22)
            arrow(c, cx, (y0 + y1) / 2 + 90, cx, y1 - 16, WHITE, 5, a=am, head=22)
            s = lerp(1.3, 1.0, eo(pr(t, 36.4, 36.6)))
            c.text(cx, (y0 + y1) / 2, 'MARGEN', 'black', 70 * s, WHITE, a=am)
            g.text(cx, (y0 + y1) / 2, 'MARGEN', 'black', 70 * s, (150, 255, 190), a=0.5 * am)
    # arrow down to bank
    ab = eo(pr(t, 37.4, 37.9))
    if ab > 0:
        cx = 540; ytop = base + 10; ybank = 1600
        arrow(c, cx, ytop, cx, lerp(ytop, ybank - 80, ab), RED, 7, a=1, head=28)
        g.line([(cx, ytop), (cx, lerp(ytop, ybank - 80, ab))], RED, 7, a=0.8)
        bs = 1.0 + 0.06 * sum(math.exp(-max(0, t - tc) * 7) * (t > tc) for tc in (38.0, 38.6, 39.2, 39.8))
        bank_icon(c, cx, ybank, 140 * bs, BONE, a=ab)
        g.ellipse(cx, ybank, 100, fill=RED, a=0.25 * ab)
        c.text(cx, ybank + 110, 'LA GANANCIA DEL BANCO', 'black', 44, RED, a=eo(pr(t, 37.7, 38.1)))
        g.text(cx, ybank + 110, 'LA GANANCIA DEL BANCO', 'black', 44, RED, a=0.8 * eo(pr(t, 37.7, 38.1)))
        for k, tc in enumerate((37.6, 38.2, 38.8, 39.4)):
            q = pr(t, tc, tc + 0.45)
            if 0 < q < 1:
                y = lerp(base - gh - 200, ybank - 40, ei(q))
                x = 540 + (k % 2 * 2 - 1) * 14
                c.sprite(sp('coin'), x, y, 40, a=1 - pr(q, 0.85, 1))
    return cam

def s7(c, g, t, tr):
    u = t - 40.55
    cam = dict(zoom=lerp(1.0, 1.07, eio(pr(u, 0, 3.6))), fx=540, fy=1080, rot=lerp(-0.6, 0.6, pr(u, 0, 3.6)))
    # spotlight
    g.poly([(470, 300), (610, 300), (980, 1560), (100, 1560)], (230, 255, 240), a=0.05)
    c.poly([(470, 300), (610, 300), (980, 1560), (100, 1560)], (210, 230, 215), a=0.05)
    c.ellipse(540, 1520, 420, 50, fill=(40, 50, 44), a=0.5)
    CX, CY, RR = 540, 1060, 330
    draw = eio(pr(t, 40.6, 41.3))
    c.arc(CX, CY, RR, -90, -90 + 360 * draw, (90, 98, 92), 4)
    nodes = [(-90, 'TÚ', GREEN, 'p'), (0, 'BANCO', BONE, 'b'), (90, 'OTRA PERSONA', GRAY, 'p'), (180, 'BANCO', RED, 'b')]
    for i, (ang, lab, col, ic) in enumerate(nodes):
        a = eo(pr(t, 40.65 + i * 0.12, 40.95 + i * 0.12))
        if a <= 0: continue
        x = CX + RR * math.cos(math.radians(ang)); y = CY + RR * math.sin(math.radians(ang))
        c.ellipse(x, y, 66, fill=(20, 22, 20), outline=col, w=4, a=a)
        g.ellipse(x, y, 68, outline=col, w=6, a=0.55 * a)
        if ic == 'b': bank_icon(c, x, y + 2, 66, col, a=a)
        else: person_icon(c, x, y, 70, col, a=a)
        ly = y + 100 if ang != -90 else y - 100
        if ang == 90: ly = y + 98
        c.text(x, ly, lab, 'black', 30, col, a=a)
        if i == 3:
            c.text(x, ly + 36, '+ INTERESES', 'mono', 26, RED, a=a)
            g.text(x, ly + 36, '+ INTERESES', 'mono', 26, RED, a=0.7 * a)
    # arrow heads along the ring (clockwise)
    for k in range(4):
        ang = math.radians(-45 + 90 * k)
        x = CX + RR * math.cos(ang); y = CY + RR * math.sin(ang)
        tx, ty = -math.sin(ang), math.cos(ang)
        a = draw
        c.poly([(x + tx * 16, y + ty * 16), (x - tx * 10 + math.cos(ang) * 12, y - ty * 10 + math.sin(ang) * 12),
                (x - tx * 10 - math.cos(ang) * 12, y - ty * 10 - math.sin(ang) * 12)], (150, 158, 150), a)
    # centre bank, grows each lap
    LAP = 1.05; T0 = 41.36 + HOLD
    laps = max(0.0, (t - T0) / LAP)
    grow = 1 + 0.13 * math.floor(laps) + 0.13 * eo(clamp((laps % 1 - 0.85) / 0.15)) if t > T0 else 1.0
    ca = eo(pr(t, 40.8, 41.2))
    g.ellipse(CX, CY, 110 * grow, fill=RED, a=0.18 * ca)
    bank_icon(c, CX, CY - 10, 150 * grow, BONE, a=ca)
    gain = int(37 * (laps if t > T0 else 0))
    c.text(CX, CY + 100 * grow, 'GANANCIA', 'black', 26, RED, a=ca * pr(t, T0, T0 + 0.3))
    g.text(CX, CY + 100 * grow, 'GANANCIA', 'black', 26, RED, a=0.6 * ca * pr(t, T0, T0 + 0.3))
    # travelling money dot
    if t > T0:
        ph = laps % 1
        for k in range(10):
            pk = ph - k * 0.012
            ang = math.radians(-90 + 360 * pk)
            x = CX + RR * math.cos(ang); y = CY + RR * math.sin(ang)
            col = GREEN if (pk % 1) < 0.5 else RED
            rr = 18 - k * 1.3
            c.ellipse(x, y, rr, fill=mix(col, WHITE, 0.3 if k == 0 else 0), a=1 - k / 10)
            g.ellipse(x, y, rr + 8, fill=col, a=0.8 * (1 - k / 10))
    return cam

def s8(c, g, t, tr):
    u = t - 44.10
    cam = dict(zoom=lerp(1.0, 1.06, eio(pr(u, 0, 5.7))), fx=540, fy=lerp(980, 1080, eio(pr(t, 47.4, 48.4))), rot=0)
    # warm light
    c.poly([(380, 0), (700, 0), (1080, 1300), (0, 1300)], (255, 236, 200), a=0.10)
    # left card
    a1 = eo(pr(t, 44.30, 44.80)); y1 = 30 * (1 - a1)
    L = (100, 620 + y1, 520, 1180 + y1)
    c.shadow(*L, r=36, blur=50, a=0.18 * a1, dy=24, col=(80, 60, 30))
    c.rect(*L, fill=(236, 233, 226), r=36, a=a1)
    c.text(140, L[1] + 60, 'CUENTA A', 'monob', 26, GRAY, a=a1, anchor='lm', track=2)
    c.rect(140, L[1] + 230, 480, L[1] + 244, fill=(220, 216, 208), r=7, a=a1)
    c.rect(140, L[1] + 230, 160, L[1] + 244, fill=GRAY, r=7, a=a1)
    c.text(310, L[1] + 380, 'PAGA', 'black', 62, GRAY, a=a1)
    c.text(310, L[1] + 450, 'POCO', 'black', 62, GRAY, a=a1)
    # right card
    a2 = eo(pr(t, 45.20, 45.75)); y2 = 30 * (1 - a2)
    Rr = (560, 620 + y2, 980, 1180 + y2)
    gl = eo(pr(t, 46.3, 46.8))
    pulse = 0.85 + 0.15 * math.sin(tr * 4)
    c.shadow(*Rr, r=36, blur=60, a=0.28 * a2, dy=24, col=(10, 90, 50))
    c.rect(*Rr, fill=GREEN, r=36, a=a2)
    g.rect(Rr[0] - 6, Rr[1] - 6, Rr[2] + 6, Rr[3] + 6, fill=GREEN, a=0.5 * gl * pulse)
    c.text(600, Rr[1] + 60, 'CUENTA B', 'monob', 26, (210, 245, 225), a=a2, anchor='lm', track=2)
    c.rect(600, Rr[1] + 230, 940, Rr[1] + 244, fill=(22, 130, 72), r=7, a=a2)
    c.rect(600, Rr[1] + 230, lerp(620, 860, eo(pr(t, 45.6, 46.8))), Rr[1] + 244, fill=WHITE, r=7, a=a2)
    c.text(770, Rr[1] + 345, 'PAGA', 'black', 58, WHITE, a=a2)
    c.text(770, Rr[1] + 412, 'BASTANTE', 'black', 58, WHITE, a=a2)
    c.text(770, Rr[1] + 479, 'MÁS', 'black', 58, WHITE, a=a2)
    # check badge
    cb = eback(pr(t, 46.45, 46.85))
    if cb > 0:
        bx, by = 960, Rr[1] + 10
        c.shadow(bx - 50 * cb, by - 50 * cb, bx + 50 * cb, by + 50 * cb, r=50, blur=20, a=0.25, dy=8)
        c.ellipse(bx, by, 52 * cb, fill=WHITE)
        check(c, bx, by, 52 * cb, GREEN, 10, prog=eo(pr(t, 46.55, 46.9)))
    # compara
    ac = eo(pr(t, 47.68, 48.1))
    c.text(540, 1290 + 20 * (1 - ac), 'COMPARA ANTES DE DEJAR', 'black', 54, BLACK, a=ac)
    c.text(540, 1360 + 20 * (1 - ac), 'TU DINERO DORMIDO', 'black', 54, (22, 140, 76), a=ac)
    # sleeping bill wakes up
    ab = eo(pr(t, 47.9, 48.4))
    if ab > 0:
        wake = pr(t, 49.05, 49.25)
        hop = math.sin(pr(t, 49.05, 49.45) * math.pi) * 22
        bx, byy = 540, 1560 - hop + 4 * math.sin(tr * 1.6) * (1 - wake)
        c.shadow(bx - 170, byy + 70, bx + 170, byy + 90, r=20, blur=24, a=0.25 * ab, dy=0)
        c.sprite(sp('bill_plain'), bx, byy, 360, a=ab, angle=-2 * (1 - wake))
        ec = (12, 80, 44)
        for ex in (bx - 50, bx + 50):
            if wake < 1:
                c.arc(ex, byy - 12, 18, 20, 160, ec, 5, a=ab * (1 - wake))
            if wake > 0:
                blink = 1.0 if not (49.7 < t < 49.78) else 0.15
                c.ellipse(ex, byy - 2, 9 * wake, 12 * wake * blink, fill=ec, a=ab)
                c.ellipse(ex + 3, byy - 6, 3 * wake, 3 * wake, fill=WHITE, a=ab)
        if wake < 1:
            for k in range(3):
                q = ((t - 47.9) * 0.6 + k / 3) % 1
                c.text(bx + 190 + q * 40, byy - 60 - q * 110, 'z', 'black', 26 + 14 * k, GRAY, a=ab * (1 - wake) * math.sin(q * math.pi))
    return cam

def s9(c, g, t, tr):
    u = t - 49.85
    cam = dict(zoom=lerp(1.0, 1.06, eio(pr(u, 0, 3))), fx=540, fy=lerp(1000, 1090, eio(pr(t, 51.4, 52.2))), rot=0)
    a = eo(pr(u, 0, 0.4))
    X0, X1, Y0, Y1 = 110, 970, 590, 1460
    c.shadow(X0, Y0, X1, Y1, r=44, blur=60, a=0.2 * a, dy=26, col=(60, 50, 30))
    c.rect(X0, Y0, X1, Y1, fill=WHITE, r=44, a=a)
    c.ellipse(X0 + 64, Y0 + 62, 10, fill=GREEN, a=a)
    c.text(X0 + 88, Y0 + 62, 'ENCUESTA', 'monob', 26, GREEN, a=a, anchor='lm', track=4)
    c.text(540, Y0 + 160, '¿CUÁNTO TE PAGA', 'black', 64, BLACK, a=a)
    c.text(540, Y0 + 236, 'TU BANCO?', 'black', 64, BLACK, a=a)
    opts = ['MENOS DE 1%', '1% A 3%', 'MÁS DE 3%', 'NO SÉ']
    sweep = ((t - 50.3) / 0.45) if t > 50.3 else -1
    for i, o in enumerate(opts):
        ai = eo(pr(t, 50.0 + i * 0.1, 50.4 + i * 0.1))
        y = Y0 + 360 + i * 120
        dx = 60 * (1 - ai)
        act = clamp(1 - abs(sweep % 4.0 - i) * 1.6) if sweep >= 0 else 0
        c.rect(X0 + 50 + dx, y - 46, X1 - 50 + dx, y + 46, fill=mix((246, 244, 239), (226, 244, 233), act), r=46, a=ai,
               outline=mix((226, 222, 214), GREEN, act), w=3)
        c.ellipse(X0 + 110 + dx, y, 20, outline=mix((190, 186, 178), GREEN, act), w=4, a=ai)
        if act > 0.2: c.ellipse(X0 + 110 + dx, y, 10 * act, fill=GREEN, a=ai)
        mono = '%' in o
        c.text(X0 + 155 + dx, y + 2, o, 'mono' if mono else 'black', 42, BLACK, a=ai, anchor='lm')
    # meter needle
    ac = eback(pr(t, 51.70, 52.1))
    if ac > 0:
        y = 1580
        tw = c.tw('DÍMELO EN LOS COMENTARIOS', 'black', 44) + 130
        c.shadow(540 - tw / 2, y - 50, 540 + tw / 2, y + 50, r=50, blur=30, a=0.25, dy=14, col=(10, 90, 50))
        c.rect(540 - tw / 2 * ac, y - 50, 540 + tw / 2 * ac, y + 50, fill=GREEN, r=50)
        g.rect(540 - tw / 2 * ac, y - 50, 540 + tw / 2 * ac, y + 50, fill=GREEN, a=0.4)
        bx = 540 - tw / 2 + 55
        c.rect(bx - 22, y - 18, bx + 22, y + 12, fill=WHITE, r=8, a=clamp(ac))
        c.poly([(bx - 10, y + 10), (bx - 14, y + 24), (bx + 4, y + 10)], WHITE, clamp(ac))
        c.text(bx + 45, y + 2, 'DÍMELO EN LOS COMENTARIOS', 'black', 44, WHITE, a=clamp(ac), anchor='lm')
    return cam

FINAL_WORDS = [  # word, time, line
    ('EL', 54.86, 0), ('DINERO', 55.00, 0), ('QUE', 55.22, 1), ('NO', 55.34, 1), ('ENTIENDES', 55.62, 1),
    ('TERMINA', 56.24, 2), ('CONTROLÁNDOTE', 56.80, 3), ('A', 57.42, 4), ('TI', 57.56, 4)]
def s10(c, g, t, tr):
    u = t - 52.75
    cam = dict(zoom=lerp(1.0, 1.09, eio(pr(u, 0, 5.2))), fx=540, fy=lerp(1000, 1030, pr(u, 0, 5)), rot=0)
    # logo
    al = eo(pr(t, 52.85, 53.4)) * (1 - eo(pr(t, 54.55, 54.85)))
    if al > 0:
        s = lerp(0.92, 1.0, eo(pr(t, 52.85, 53.6)))
        c.sprite(sp('logo_light'), 540, 1000, 620 * s, a=al)
        g.ellipse(540, 870, 200, fill=GREEN, a=0.25 * al * (0.8 + 0.2 * math.sin(tr * 3)))
        c.text(540, 1345, 'SÍGUEME', 'monob', 34, GREEN, a=al, track=12)
    # final phrase word by word
    if t > 54.7:
        size = 88
        lines = {}
        for w_, tw_, ln in FINAL_WORDS: lines.setdefault(ln, []).append((w_, tw_))
        y0 = 790
        for ln, ws in lines.items():
            sp_w = c.tw(' ', 'black', size)
            tot = sum(c.tw(w_, 'black', size) for w_, _ in ws) + sp_w * (len(ws) - 1)
            x = 540 - tot / 2
            y = y0 + ln * 116
            for w_, tw_ in ws:
                q = pr(t, tw_ - 0.05, tw_ + 0.22)
                ww = c.tw(w_, 'black', size)
                if q > 0:
                    a = eo(q)
                    key = w_ in ('CONTROLÁNDOTE',)
                    col = GREEN if key else BONE
                    c.text(x + ww / 2, y + 26 * (1 - a), w_, 'black', size, col, a=a)
                    flash = math.exp(-max(0, t - tw_) * 3.5)
                    g.text(x + ww / 2, y + 26 * (1 - a), w_, 'black', size, GREEN, a=a * (0.2 + 0.5 * flash))
                x += ww + sp_w
    return cam

SCENE_FN = dict(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, s7=s7, s8=s8, s9=s9, s10=s10)

# ================================================================= frame composer
class R_:
    pass
RS = R_()
def init():
    RS.bgs = {}
    seeds = {'s1': 1, 's2': 2, 's3': 3, 's4': 4, 's5': 5, 's6': 6, 's7': 7, 's8': 8, 's9': 9, 's10': 10}
    for st, en, kind, fn in SCENES:
        RS.bgs[fn] = make_bg(kind, seeds[fn])
    RS.vig_d, RS.vig_l, RS.beam, RS.grains = make_maps()
    rng = np.random.default_rng(11)
    RS.parts = []
    for i in range(18):
        r = float(rng.uniform(6, 46)); blur = r * 0.45 + 3
        RS.parts.append(dict(x=rng.uniform(-100, W + 100), y=rng.uniform(0, H), r=r, blur=blur, vy=rng.uniform(-30, -8),
                             vx=rng.uniform(-8, 8), ph=rng.uniform(0, 6.28), g=rng.random() < .55, a=rng.uniform(.18, .5)))
    RS.spr_cache = {}

def part_sprite(p, kind):
    key = (id(p), kind)
    if key not in RS.spr_cache:
        if kind == 'dark':
            col = GREEN if p['g'] else (230, 240, 230)
        else:
            col = (255, 255, 255) if p['g'] else (200, 190, 170)
        RS.spr_cache[key] = bokeh_sprite(p['r'], col, p['blur'])
    return RS.spr_cache[key]

def affine(zoom, fx, fy, rot, k, s, dx=0, dy=0, cx=W / 2, cy=H / 2):
    th = math.radians(rot); co, si = math.cos(th), math.sin(th)
    # source = s * (F + R * ((p/k - C - d)) / zoom)
    a = s * co / (zoom * k); b = -s * si / (zoom * k)
    d_ = s * si / (zoom * k); e = s * co / (zoom * k)
    px0 = -cx - dx; py0 = -cy - dy
    c_ = s * (fx + (co * px0 - si * py0) / zoom)
    f = s * (fy + (si * px0 + co * py0) / zoom)
    return (a, b, c_, d_, e, f)

def trans_state(t):
    """returns extra camera (dx, dy, zoommul), motion blur (h, v), zoomblur"""
    dx = dy = 0.0; zm = 1.0; mbh = mbv = 0.0; zb = 0.0
    for T, kind in TRANS.items():
        if T - 0.22 < t < T + 0.22:
            if t < T:
                p = ei(pr(t, T - 0.22, T))
                sgn = -1
            else:
                p = 1 - eo(pr(t, T, T + 0.22))
                sgn = 1
            if kind == 'whip':
                dx += sgn * -1 * 0  # placeholder
                dx += (-p * 1100) if t < T else (p * 1100)
                mbh = max(mbh, p)
            elif kind == 'whipv':
                dy += (-p * 1500) if t < T else (p * 1500)
                mbv = max(mbv, p)
            elif kind == 'zoom':
                if t < T: zm *= 1 + 2.2 * p
                else: zm *= 1 + 0.6 * p
                zb = max(zb, p)
    return dx, dy, zm, mbh, mbv, zb

def shake(t):
    dx = 3.2 * math.sin(1.31 * t) + 1.7 * math.sin(2.93 * t + 1.1) + 0.8 * math.sin(6.1 * t + 0.3)
    dy = 2.8 * math.sin(1.07 * t + 2.0) + 1.5 * math.sin(3.71 * t + 0.4) + 0.7 * math.sin(5.3 * t + 2.1)
    rot = 0.13 * math.sin(0.83 * t + 0.5) + 0.05 * math.sin(2.1 * t)
    for h in HITS:
        if h <= t < h + 0.6:
            k = math.exp(-(t - h) * 9)
            dx += 14 * k * math.sin((t - h) * 70); dy += 10 * k * math.cos((t - h) * 63)
    return dx, dy, rot

def render_frame(fi):
    tr = fi / FPS
    t = anim_t(tr)
    si = scene_at(tr)
    st, en, kind, fn = SCENES[si]
    light = kind != 'dark'
    basecol = BONE if light else DARK
    main = Image.new('RGBA', (int(W * S), int(H * S)), basecol + (0,))
    glow = Image.new('RGB', (W // 2, H // 2), (0, 0, 0))
    c = Cv(main, S); g = Cv(glow, 0.5, glow=True)
    cam = SCENE_FN[fn](c, g, t, tr)
    sdx, sdy, srot = shake(t)
    tdx, tdy, tzm, mbh, mbv, zb = trans_state(tr)
    # punch zoom on hits
    pz = 1.0
    for h in HITS:
        if h <= tr < h + HOLD + 0.3:
            pz += 0.05 * math.exp(-(tr - h) * 5)
    zoom = cam['zoom'] * tzm * pz
    fx, fy, rot = cam['fx'], cam['fy'], cam.get('rot', 0) + srot
    dx, dy = sdx + tdx, sdy + tdy
    # background with parallax
    bg = RS.bgs[fn]
    bz = 1 + (zoom - 1) * 0.35
    bfx = bg.size[0] / 2 + (fx - W / 2) * 0.35; bfy = bg.size[1] / 2 + (fy - H / 2) * 0.35
    A = affine(bz, bfx, bfy, rot * 0.5, 1.0, 1.0, dx * 0.4, dy * 0.4)
    frame = bg.transform((W, H), Image.AFFINE, A, Image.BILINEAR).convert('RGBA')
    A = affine(zoom, fx, fy, rot, 1.0, S, dx, dy)
    mt = main.transform((W, H), Image.AFFINE, A, Image.BICUBIC)
    frame.alpha_composite(mt)
    # foreground bokeh particles (parallax 1.6)
    pkind = 'dark' if not light else 'light'
    pf = 1.6
    for p in RS.parts:
        x = (p['x'] + p['vx'] * tr + 25 * math.sin(tr * 0.5 + p['ph'])) % (W + 200) - 100
        y = (p['y'] + p['vy'] * tr) % (H + 200) - 100
        x = W / 2 + (x - W / 2) * (1 + (zoom - 1) * pf) - (fx - W / 2) * pf * 0.3 + dx * pf
        y = H / 2 + (y - H / 2) * (1 + (zoom - 1) * pf) - (fy - H / 2) * pf * 0.3 + dy * pf
        spr = part_sprite(p, pkind)
        a = p['a'] * (0.5 if light else 1.0) * (0.75 + 0.25 * math.sin(tr * 1.3 + p['ph']))
        im = spr if a >= 0.99 else spr.copy()
        if a < 0.99: im.putalpha(spr.getchannel('A').point(lambda v, a=a: int(v * a)))
        paste_rgba(frame, im, (int(x - spr.size[0] / 2), int(y - spr.size[1] / 2)))
    # glow layer
    A = affine(zoom, fx, fy, rot, 0.25, 0.5, dx, dy)
    gs = glow.transform((W // 4, H // 4), Image.AFFINE, A, Image.BILINEAR)
    g1 = np.asarray(gs.filter(ImageFilter.GaussianBlur(3)), np.float32)
    g2 = np.asarray(gs.filter(ImageFilter.GaussianBlur(11)), np.float32)
    gg = g1 * 0.9 + g2 * 1.1
    gimg = Image.fromarray(np.clip(gg, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    F = np.asarray(frame.convert('RGB'), np.float32) / 255.0
    G = np.asarray(gimg, np.float32) / 255.0
    if light:
        F = 1 - (1 - F) * (1 - G * 0.8)
    else:
        F = F + G * 0.75
    # light beam
    off = int((tr * 22) % (RS.beam.shape[1] - W - 1))
    bm = RS.beam[:, off:off + W][..., None]
    bcol = np.array([0.55, 1.0, 0.75], np.float32) * 0.07 if not light else np.array([1.0, 0.95, 0.85], np.float32) * 0.05
    F = F + bm * bcol
    # flares
    for fl in FLARES:
        if fl - 0.15 < tr < fl + 0.45:
            k = math.exp(-((tr - fl) / 0.16) ** 2)
            yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
            xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
            cy_ = -0.1
            streak = np.exp(-((yy - cy_) / 0.012) ** 2) * np.exp(-(xx / 0.9) ** 2)
            bloom = np.exp(-((xx) ** 2 + ((yy - cy_) * 0.56) ** 2) / 0.18)
            F = F + (streak[..., None] * 0.9 + bloom[..., None] * 0.35) * np.array([0.35, 1.0, 0.6], np.float32) * k
    # vignette
    F = F * (RS.vig_l if light else RS.vig_d)
    # freeze: contrast up
    for f in FREEZES:
        if f <= tr < f + HOLD + 0.25:
            k = 1.0 if tr < f + HOLD else 1 - pr(tr, f + HOLD, f + HOLD + 0.25)
            F = (F - 0.5) * (1 + 0.35 * k) + 0.5
            lum = F.mean(axis=2, keepdims=True)
            F = lum + (F - lum) * (1 - 0.35 * k)
    # flash
    for h in HITS:
        if h - 0.02 <= tr < h + 0.2:
            k = math.exp(-max(0, tr - h) * 22)
            F = F + (1 - F) * 0.85 * k
    # fade to bone at end
    if tr > 57.40:
        k = eio(pr(tr, 57.40, 57.88))
        F = F * (1 - k) + np.array(BONE, np.float32) / 255 * k
    F = np.clip(F, 0, 1)
    img = Image.fromarray((F * 255).astype(np.uint8))
    # motion blur for whips / zoom blur
    if mbh > 0.05:
        k = int(1 + mbh * 60)
        bl = img.resize((max(8, W // k), H), Image.BOX).resize((W, H), Image.BILINEAR)
        img = Image.blend(img, bl, clamp(mbh * 1.5))
    if mbv > 0.05:
        k = int(1 + mbv * 60)
        bl = img.resize((W, max(8, H // k)), Image.BOX).resize((W, H), Image.BILINEAR)
        img = Image.blend(img, bl, clamp(mbv * 1.5))
    if zb > 0.05:
        acc = np.asarray(img, np.float32)
        n = 4
        for i in range(1, n + 1):
            z = 1 + 0.06 * zb * i
            cw, ch = W / z, H / z
            cr = img.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BILINEAR)
            acc = acc + np.asarray(cr, np.float32)
        img = Image.fromarray((acc / (n + 1)).astype(np.uint8))
    # grain
    F = np.asarray(img, np.float32)
    gr = RS.grains[fi % len(RS.grains)]
    F = F + gr * (5.0 if not light else 3.6)
    img = Image.fromarray(np.clip(F, 0, 255).astype(np.uint8)).convert('RGBA')
    # ---------- UI overlays
    ov_light = light and tr < 57.4
    # subtitles
    cur = None
    for i, (ts, txt) in enumerate(SUBS):
        if tr >= ts: cur = (i, ts, txt)
    if cur and cur[2]:
        i, ts, txt = cur
        nxt = SUBS[i + 1][0] if i + 1 < len(SUBS) else 99
        q = eo(pr(tr, ts, ts + 0.12))
        out = 1 - pr(tr, nxt - 0.06, nxt)
        sim = sub_img(txt, ov_light)
        s = lerp(0.94, 1.0, q)
        im = sim if s > 0.999 else sim.resize((int(sim.size[0] * s), int(sim.size[1] * s)), Image.BICUBIC)
        a = q * out
        if a < 0.999:
            im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        paste_rgba(img, im, (int(W / 2 - im.size[0] / 2), int(205 + 10 * (1 - q))))
    # progress bar
    d = ImageDraw.Draw(img)
    pw = W * min(1, tr / END)
    trk = Image.new('RGBA', (W, 10), ((0, 0, 0) if ov_light else (255, 255, 255)) + (int(255 * 0.12),))
    img.alpha_composite(trk, (0, 0))
    d.rectangle([0, 0, pw, 9], fill=GREEN + (255,))
    d.ellipse([pw - 7, -2, pw + 7, 12], fill=(120, 230, 165, 255))
    # logo bottom-left
    lg = RS.logo_small_d if ov_light else RS.logo_small_l
    if tr < 57.5:
        paste_rgba(img, lg, (44, 1790))
    return img.convert('RGB')

def prep_logo():
    for name, attr in (('logo_light', 'logo_small_l'), ('logo_dark', 'logo_small_d')):
        im = sp(name)
        w = 150
        h = int(im.size[1] * w / im.size[0])
        small = im.resize((w, h), Image.LANCZOS)
        small.putalpha(small.getchannel('A').point(lambda v: int(v * 0.92)))
        setattr(RS, attr, small)

def worker(args):
    a, b, out = args
    init(); prep_logo()
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-pix_fmt', 'yuv444p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render_frame(fi).tobytes())
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        init(); prep_logo()
        for ts in sys.argv[2:]:
            fi = int(round(float(ts) * FPS))
            render_frame(fi).save(os.path.join(HERE, 'stills', f'f_{float(ts):05.2f}.png'))
    elif mode == 'render':
        from multiprocessing import Pool
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        chunks = 16
        bounds = [int(NFR * i / chunks) for i in range(chunks + 1)]
        jobs = [(bounds[i], bounds[i + 1], os.path.join(HERE, 'parts', f'p{i:02d}.mkv')) for i in range(chunks)]
        os.makedirs(os.path.join(HERE, 'parts'), exist_ok=True)
        with Pool(n) as pool:
            for r in pool.imap_unordered(worker, jobs):
                print('done', r, flush=True)
