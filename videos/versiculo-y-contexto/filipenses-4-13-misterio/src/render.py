import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import A, WORDS, FPS, MAIN_FRAMES, VERSE_I, GREEK_TEXT, W as WD

FW, FH = 1080, 1920
M = 140          # layer margin
SS = 2           # supersampling for line art
CREAM = (247, 244, 236)
GOLD = (154, 116, 50)
GOLD_L = (201, 160, 88)   # lighter tint of the brand gold for glows / subtitle keywords
SIL = (4, 6, 10)
BG = np.array([14, 26, 43], np.float32) * 0.30

F_SUB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
F_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
F_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fc = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ss(x):  # smoothstep
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ss((t - a) / max(1e-6, b - a))


# --------------------------------------------------------------- canvases
class Cv:
    """Supersampled drawing canvas in frame coordinates (+margin)."""

    def __init__(self, w=FW, h=FH, m=M):
        self.w, self.h, self.m = w, h, m
        self.img = Image.new("RGBA", ((w + 2 * m) * SS, (h + 2 * m) * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def P(self, pts):
        return [((x + self.m) * SS, (y + self.m) * SS) for x, y in pts]

    def B(self, box):
        x0, y0, x1, y1 = box
        return [(x0 + self.m) * SS, (y0 + self.m) * SS, (x1 + self.m) * SS, (y1 + self.m) * SS]

    def line(self, pts, col=CREAM, a=255, w=2.0):
        self.d.line(self.P(pts), fill=col + (int(a),), width=max(1, int(w * SS)), joint="curve")

    def poly(self, pts, fill=None, col=CREAM, a=255, w=2.0):
        self.d.polygon(self.P(pts), fill=fill, outline=col + (int(a),) if col else None,
                       width=max(1, int(w * SS)))

    def ell(self, box, fill=None, col=CREAM, a=255, w=2.0):
        self.d.ellipse(self.B(box), fill=fill, outline=col + (int(a),) if col else None,
                       width=max(1, int(w * SS)))

    def arc(self, box, s, e, col=CREAM, a=255, w=2.0):
        self.d.arc(self.B(box), s, e, fill=col + (int(a),), width=max(1, int(w * SS)))

    def rrect(self, box, r, fill=None, col=CREAM, a=255, w=2.0):
        self.d.rounded_rectangle(self.B(box), r * SS, fill=fill, outline=col + (int(a),) if col else None,
                                 width=max(1, int(w * SS)))

    def text(self, xy, s, path, size, col=CREAM, a=255, anchor="mm"):
        x, y = xy
        self.d.text(((x + self.m) * SS, (y + self.m) * SS), s, font=font(path, size * SS),
                    fill=col + (int(a),), anchor=anchor)

    def done(self):
        return self.img.resize((self.w + 2 * self.m, self.h + 2 * self.m), Image.LANCZOS)


def silhouette(cv, draw_fn, rim=2.6, rim_a=235, fill=SIL):
    """draw_fn(d, P, B) draws filled white shapes on a mask; result: dark fill + cream rim."""
    mask = Image.new("L", cv.img.size, 0)
    d = ImageDraw.Draw(mask)
    draw_fn(d, cv.P, cv.B)
    bb = mask.getbbox()
    if not bb:
        return
    pad = 20
    bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(mask.width, bb[2] + pad), min(mask.height, bb[3] + pad))
    sub = mask.crop(bb)
    k = int(rim * SS) * 2 + 1
    dil = sub.filter(ImageFilter.MaxFilter(k))
    rim_m = Image.fromarray(np.clip(np.asarray(dil, np.int16) - np.asarray(sub, np.int16), 0, 255).astype(np.uint8))
    fill_img = Image.new("RGBA", sub.size, fill + (255,))
    rim_img = Image.new("RGBA", sub.size, CREAM + (rim_a,))
    region = cv.img.crop(bb)
    region.paste(fill_img, (0, 0), sub)
    region.paste(rim_img, (0, 0), rim_m.point(lambda v: v * rim_a // 255))
    cv.img.paste(region, bb[:2])


def thick(d, P, a, b, w):
    (x0, y0), (x1, y1) = P([a, b])
    d.line([(x0, y0), (x1, y1)], fill=255, width=int(w * SS))
    r = w * SS / 2
    for x, y in ((x0, y0), (x1, y1)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def place(img, depth, cam):
    dx, dy, z = cam
    zz = 1 + (z - 1) * depth
    ox, oy = dx * depth, dy * depth
    m = (img.width - FW) / 2
    my = (img.height - FH) / 2
    data = (1 / zz, 0, FW / 2 + m - ox - (FW / 2) / zz, 0, 1 / zz, FH / 2 + my - oy - (FH / 2) / zz)
    return img.transform((FW, FH), Image.AFFINE, data, resample=Image.BILINEAR)


def cam_pt(x, y, depth, cam):
    """frame point (layer coords) -> screen coords after camera."""
    dx, dy, z = cam
    zz = 1 + (z - 1) * depth
    return ((x + dx * depth - FW / 2) * zz + FW / 2, (y + dy * depth - FH / 2) * zz + FH / 2)


# --------------------------------------------------------------- shared art
def stone_wall(cv, a=34, y0=-120, y1=FH + 120, bw=170, bh=86):
    rnd = np.random.RandomState(3)
    y = y0
    row = 0
    while y < y1:
        cv.line([(-M, y), (FW + M, y)], a=a, w=1.4)
        x = -M - (bw / 2 if row % 2 else 0) + rnd.randint(-20, 20)
        while x < FW + M:
            cv.line([(x, y), (x, y + bh)], a=a, w=1.4)
            x += bw + rnd.randint(-30, 30)
        y += bh
        row += 1


def chain(cv, x0, y0, x1, y1, link=26, a=150, w=2.2):
    n = int(math.hypot(x1 - x0, y1 - y0) / (link * 0.78))
    ang = math.atan2(y1 - y0, x1 - x0)
    for i in range(n):
        t = i / max(1, n - 1)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cy += math.sin(t * math.pi) * 18  # sag
        if i % 2 == 0:
            L, Wd = link / 2, link / 3.4
        else:
            L, Wd = link / 2, link / 8
        pts = []
        for k in range(16):
            th = 2 * math.pi * k / 16
            px, py = L * math.cos(th), Wd * math.sin(th)
            pts.append((cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang)))
        cv.poly(pts, fill=SIL + (255,), a=a, w=w)


def candle(cv, x, ytop, h=90, wd=30, a=210):
    cv.rrect((x - wd / 2, ytop, x + wd / 2, ytop + h), 4, fill=SIL + (255,), a=a, w=2.2)
    cv.line([(x, ytop), (x, ytop - 12)], a=200, w=2)
    cv.ell((x - 40, ytop + h - 8, x + 40, ytop + h + 10), fill=SIL + (255,), a=a, w=2)


def flame_layer(x, y, t, scale=1.0, inten=1.0):
    """returns (RGBA image cropped, (x0,y0)) for additive emissive flame."""
    s = 160
    im = Image.new("RGBA", (s, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fl = 1 + 0.08 * math.sin(t * 17.0) + 0.05 * math.sin(t * 29.0 + 1.3)
    sway = 3 * math.sin(t * 5.3) + 2 * math.sin(t * 11.1)
    cx, base = s / 2, s * 2 - 40
    hgt = 70 * scale * fl
    wid = 17 * scale
    pts = []
    for k in range(40):
        u = k / 39
        yy = base - hgt * u
        ww = wid * math.sin(math.pi * min(1, u * 1.35 + 0.02)) ** 0.8 * (1 - u) ** 0.35
        pts.append((cx + ww + sway * u * u, yy))
    for k in range(39, -1, -1):
        u = k / 39
        yy = base - hgt * u
        ww = wid * math.sin(math.pi * min(1, u * 1.35 + 0.02)) ** 0.8 * (1 - u) ** 0.35
        pts.append((cx - ww + sway * u * u, yy))
    d.polygon(pts, fill=(255, 190, 110, int(255 * inten)))
    inner = [(cx + (px - cx) * 0.5, base - (base - py) * 0.6) for px, py in pts]
    d.polygon(inner, fill=(255, 240, 210, int(255 * inten)))
    glow = im.filter(ImageFilter.GaussianBlur(14))
    im = Image.alpha_composite(glow, im)
    return im, (int(x - s / 2), int(y - (s * 2 - 40)))


# --------------------------------------------------------------- text helpers
def text_img(s, path, size, col=CREAM, stroke=0, stroke_col=(3, 5, 9), spacing=0):
    f = font(path, size)
    if spacing:
        widths = [f.getlength(c) for c in s]
        tw = int(sum(widths) + spacing * (len(s) - 1)) + 2 * stroke + 8
        asc, desc = f.getmetrics()
        im = Image.new("RGBA", (tw, asc + desc + 2 * stroke + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = stroke + 4
        for c, w in zip(s, widths):
            d.text((x, stroke + 4), c, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=stroke_col + (255,))
            x += w + spacing
        return im
    bb = f.getbbox(s, stroke_width=stroke)
    im = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), s, font=f, fill=col + (255,), stroke_width=stroke,
                            stroke_fill=stroke_col + (255,))
    return im


def paste_c(dst, im, cx, cy, alpha=1.0):
    if alpha <= 0.003:
        return
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    dst.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


_card_cache = {}


def card(tag, lines, w=820, size=48):
    k = (tag, tuple(lines), w, size)
    if k in _card_cache:
        return _card_cache[k]
    lh = int(size * 1.28)
    h = 120 + lh * len(lines) + 40
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 10, fill=(13, 17, 24, 245), outline=CREAM + (220,), width=3)
    d.rounded_rectangle([30, 30, 10 + w, 10 + h], 6, outline=CREAM + (60,), width=1)
    tg = text_img(tag, F_SANS_B, 34, col=(13, 17, 24), spacing=6)
    d.rounded_rectangle([52, 46, 52 + tg.width + 28, 46 + tg.height + 10], 4, fill=CREAM + (235,))
    im.alpha_composite(tg, (66, 51))
    for i, ln in enumerate(lines):
        d.text((56, 130 + i * lh), ln, font=font(F_SERIF_B, size), fill=CREAM + (255,))
    # pin
    cx = 20 + w // 2
    d.ellipse([cx - 11, 8, cx + 11, 30], fill=(40, 34, 28, 255), outline=CREAM + (200,), width=2)
    _card_cache[k] = im
    return im


# --------------------------------------------------------------- scenes
class Scene:
    tint = (1.0, 0.86, 0.66)
    def __init__(self):
        self.built = False

    def build(self):
        pass

    def get(self, t):
        if not self.built:
            self.build()
            self.built = True
        return self.frame(t)


class S_Writer(Scene):
    """Man in chains writing by candlelight."""
    def build(self):
        far = Cv(); stone_wall(far, a=30)
        chain(far, 150, 560, 170, 1000, a=110)
        far.ell((140, 1000, 200, 1060), fill=SIL + (255,), a=110)
        chain(far, 900, 520, 930, 880, a=90)
        self.far = far.done()
        mid = Cv()
        # floor
        mid.line([(-M, 1640), (FW + M, 1640)], a=60, w=1.6)
        # table
        def tbl(d, P, B):
            d.rectangle(B((230, 1250, 930, 1272)), fill=255)
            thick(d, P, (280, 1272), (290, 1640), 18)
            thick(d, P, (880, 1272), (870, 1640), 18)
            # stool
            d.rectangle(B((300, 1395, 470, 1410)), fill=255)
            thick(d, P, (320, 1410), (315, 1640), 12)
            thick(d, P, (450, 1410), (455, 1640), 12)
        silhouette(mid, tbl, rim=2.0, rim_a=170)
        def man(d, P, B):
            d.ellipse(B((392, 1000, 486, 1094)), fill=255)          # head (bowed)
            d.polygon(P([(410, 1080), (470, 1092), (540, 1140), (520, 1250), (470, 1395), (360, 1398),
                         (352, 1260), (372, 1140)]), fill=255)       # hunched torso / robe
            thick(d, P, (500, 1130), (560, 1215), 44)               # upper arm
            thick(d, P, (560, 1215), (650, 1238), 36)               # forearm on table
            d.ellipse(B((640, 1222, 676, 1250)), fill=255)
            d.polygon(P([(360, 1390), (470, 1390), (560, 1420), (560, 1460), (400, 1460)]), fill=255)  # thigh
            thick(d, P, (545, 1440), (540, 1620), 34)               # shin
            d.polygon(P([(520, 1600), (600, 1600), (610, 1638), (520, 1638)]), fill=255)  # foot
        silhouette(mid, man, rim=2.6, rim_a=240)
        # quill
        mid.line([(662, 1236), (720, 1120)], a=230, w=2.2)
        mid.poly([(700, 1160), (735, 1095), (742, 1100), (712, 1168)], fill=SIL + (255,), a=220, w=1.6)
        # parchment on table
        mid.poly([(600, 1248), (780, 1248), (790, 1240), (610, 1238)], fill=(30, 25, 18, 255), a=200, w=1.6)
        for k in range(3):
            mid.line([(620 + k * 4, 1243 - k * 2), (700 + k * 20, 1243 - k * 2)], a=90, w=1)
        # shackle chain to the wall
        chain(mid, 560, 1600, 120, 1520, a=170)
        mid.ell((95, 1495, 140, 1540), fill=SIL + (255,), a=170)
        candle(mid, 840, 1165, h=85)
        self.mid = mid.done()
        self.flame = (840, 1150)

    def frame(self, t):
        cam = (-14 * t, -10 * t, 1.0 + 0.012 * t)
        lx, ly = cam_pt(*self.flame, 0.8, cam)
        return dict(layers=[(self.far, 0.45), (self.mid, 0.8)], cam=cam, light=(lx, ly - 30, 560, 1.15),
                    amb=0.28, flames=[(self.flame, 0.8, 1.0)], haze=0.65)


class S_Athlete(Scene):
    def build(self):
        far = Cv()
        rnd = np.random.RandomState(7)
        for row in range(9):  # far crowd dots
            y = 1290 + row * 46
            for x in range(-M, FW + M, 26):
                r = 5 + row * 0.6
                far.ell((x + rnd.randint(-6, 6) - r, y - r, x + r, y + r), a=26 + row * 3, w=1.2)
        far.arc((-300, 1120, FW + 300, 1700), 180, 360, a=40, w=1.5)
        self.far = far.done()
        mid = Cv()
        def body(d, P, B):
            d.ellipse(B((462, 720, 618, 876)), fill=255)          # head
            d.rectangle(B((515, 860, 565, 930)), fill=255)         # neck
            d.polygon(P([(360, 930), (720, 930), (690, 1250), (650, 1600), (430, 1600), (390, 1250)]), fill=255)
            thick(d, P, (395, 960), (300, 700), 74)
            thick(d, P, (300, 700), (255, 420), 62)
            d.ellipse(B((205, 330, 305, 440)), fill=255)
            thick(d, P, (685, 960), (780, 700), 74)
            thick(d, P, (780, 700), (825, 420), 62)
            d.ellipse(B((775, 330, 875, 440)), fill=255)
        silhouette(mid, body, rim=3.0, rim_a=245)
        # tattoo on right forearm
        tat = text_img("FIL 4:13", F_SANS_B, 40 * SS, col=CREAM, spacing=3 * SS)
        ang = math.degrees(math.atan2(-(420 - 700), 825 - 780))  # forearm direction
        tat = tat.rotate(ang, expand=True, resample=Image.BICUBIC)
        cx, cy = (802 + M) * SS, (560 + M) * SS
        mid.img.alpha_composite(tat, (int(cx - tat.width / 2), int(cy - tat.height / 2)))
        self.mid = mid.done()

    def frame(self, t):
        cam = (-40 * ss(t / 3.6), 150 + 50 * ss(t / 3.6), 1.0 + 0.08 * ss(t / 3.6))
        return dict(layers=[(self.far, 0.4), (self.mid, 0.85)], cam=cam, light=(930, 180, 1150, 1.15),
                    amb=0.30, haze=0.5)


class S_Verse(Scene):
    def build(self):
        far = Cv(); stone_wall(far, a=22)
        self.far = far.done()
        mid = Cv()
        mid.rrect((120, 610, 960, 1480), 8, fill=(27, 22, 15, 255), a=200, w=2.4)
        for y in (600, 1470):
            mid.rrect((90, y - 26, 990, y + 26), 26, fill=(22, 18, 12, 255), a=220, w=2.4)
        for y in range(700, 1440, 38):
            mid.line([(170, y), (910, y)], a=14, w=1)
        candle(mid, 940, 1530, h=80)
        self.mid = mid.done()
        self.cite = text_img("FILIPENSES 4:13", F_SERIF_B, 46, spacing=5)
        self.lines = [["“Todo", "lo", "puedo"], ["en", "Cristo"], ["que", "me"], ["fortalece.”"]]
        self.wt = [WORDS[VERSE_I + i][1] for i in range(9)]

    def frame(self, t):
        cam = (10 * math.sin(t * 0.4), -30 * t / 5, 1.02 + 0.012 * t)
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        T = A["fil"] + t
        x0, y0 = cam_pt(540, 700, 0.8, cam)
        paste_c(ov, self.cite, x0, y0, ramp(T, A["fil"], A["fil"] + 0.4))
        d = ImageDraw.Draw(ov)
        a = ramp(T, A["fil"] + 0.2, A["fil"] + 0.6)
        if a > 0:
            p1, p2 = cam_pt(330, 752, 0.8, cam), cam_pt(750, 752, 0.8, cam)
            d.line([p1, p2], fill=CREAM + (int(120 * a),), width=2)
        f = font(F_SERIF_B, 96)
        k = 0
        for li, ln in enumerate(self.lines):
            widths = [f.getlength(w + " ") for w in ln]
            x = 540 - (sum(widths) - f.getlength(" ")) / 2
            y = 890 + li * 135
            for w, wd in zip(ln, widths):
                al = ramp(T, self.wt[k] - 0.05, self.wt[k] + 0.25)
                if al > 0:
                    px, py = cam_pt(x, y, 0.8, cam)
                    d.text((px, py + 12 * (1 - al)), w, font=f, fill=CREAM + (int(255 * al),), anchor="ls")
                x += wd
                k += 1
        fx, fy = 940, 1515
        lx, ly = cam_pt(fx, fy - 60, 0.8, cam)
        return dict(layers=[(self.far, 0.4), (self.mid, 0.8)], cam=cam, light=(lx, ly - 250, 1100, 1.1),
                    amb=0.42, overlay=ov, ov_lit=0.85, flames=[((fx, fy), 0.8, 0.9)], haze=0.5)


class S_Cell(Scene):
    def build(self):
        far = Cv(); stone_wall(far, a=36)
        # window with bars
        far.rrect((640, 400, 880, 640), 4, fill=(26, 22, 16, 255), a=200, w=3)
        for k in range(1, 5):
            x = 640 + k * 48
            far.line([(x, 400), (x, 640)], a=230, w=5)
        far.line([(640, 520), (880, 520)], a=200, w=4)
        far.line([(-M, 1560), (FW + M, 1560)], a=70, w=1.6)
        self.far = far.done()
        mid = Cv()
        chain(mid, 250, 860, 300, 1480, a=170)
        mid.ell((228, 830, 272, 874), a=180, w=3)
        def fig(d, P, B):
            d.ellipse(B((392, 1150, 470, 1228)), fill=255)               # bowed head
            d.polygon(P([(330, 1210), (420, 1215), (470, 1290), (480, 1460), (330, 1560), (300, 1400)]), fill=255)
            d.polygon(P([(430, 1420), (580, 1330), (620, 1350), (640, 1560), (600, 1560), (570, 1410), (480, 1480)]), fill=255)
            thick(d, P, (430, 1270), (560, 1360), 36)
            d.polygon(P([(580, 1540), (680, 1540), (685, 1562), (580, 1562)]), fill=255)
        silhouette(mid, fig, rim=2.6, rim_a=230)
        chain(mid, 620, 1548, 300, 1478, link=22, a=160)
        self.mid = mid.done()
        beam = Image.new("L", (FW, FH), 0)
        ImageDraw.Draw(beam).polygon([(640, 420), (880, 420), (520, 1560), (120, 1560)], fill=60)
        self.beam = np.asarray(beam.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255

    def frame(self, t):
        cam = (20 * t / 5.5, -18 * t / 5.5, 1.0 + 0.04 * t / 5.5)
        T = A["mira"] + t
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        a = ramp(T, A["preso"], A["preso"] + 0.45)
        if a > 0:
            c = card("PISTA 1", ["lo escribió", "desde la prisión"], w=760, size=58)
            c = c.rotate(-2.0 * a + 0.5, expand=True, resample=Image.BICUBIC)
            paste_c(ov, c, 540 + 120 * (1 - a), 1715 + 30 * (1 - a), a)
        lx, ly = cam_pt(760, 520, 0.45, cam)
        return dict(layers=[(self.far, 0.45), (self.mid, 0.8)], cam=cam, light=(lx, ly + 300, 900, 1.0),
                    amb=0.30, overlay=ov, ov_lit=0.95, beam=self.beam, haze=0.4)


class S_Scroll(Scene):
    H2 = 3400
    def build(self):
        cv = Cv(FW, self.H2, M)
        cv.rrect((150, -100, 930, self.H2 + 100), 4, fill=(27, 22, 15, 255), a=170, w=2.2)
        rnd = np.random.RandomState(11)
        y = 120
        while y < self.H2 - 60:
            x = 260
            while x < 880:
                L = rnd.randint(30, 110)
                if x + L > 880:
                    break
                cv.line([(x, y), (x + L, y)], a=38, w=3)
                x += L + 18
            y += 54
        for yy, s in ((620, "4:11"), (1500, "4:12"), (2600, "4:13")):
            cv.text((205, yy), s, F_SERIF_B, 30, a=150)
        self.layer = cv.done()

    def cam_y(self, T):
        p = ramp(T, A["yhay"] + 0.4, A["unvers"] + 0.9)
        return 2600 - 1100 * p  # scroll y at screen centre

    def frame(self, t):
        T = A["yhay"] + t
        cy = self.cam_y(T)
        z = 1.04 + 0.03 * t / 6
        dx = 8 * math.sin(t * 0.5)
        img = self.layer
        m = M
        data = (1 / z, 0, FW / 2 + m - dx - (FW / 2) / z, 0, 1 / z, cy + m - (FH / 2) / z)
        lay = img.transform((FW, FH), Image.AFFINE, data, resample=Image.BILINEAR)
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # label "Filipenses 4:12"
        sy = (1500 - cy) * z + FH / 2
        a = ramp(T, A["unvers"] + 0.2, A["unvers"] + 0.8)
        lab = text_img("Filipenses 4:12", F_SERIF_B, 76)
        paste_c(ov, lab, 560, sy - 70, a)
        if a > 0:  # investigation ring drawn progressively
            p = ramp(T, A["unvers"] + 0.6, A["unvers"] + 1.6)
            d.arc([140, sy - 165, 980, sy + 25], -200, -200 + 360 * p, fill=CREAM + (200,), width=3)
        sy13 = (2600 - cy) * z + FH / 2
        lab13 = text_img("Filipenses 4:13", F_SERIF_B, 54)
        paste_c(ov, lab13, 560, sy13 - 60, 0.75 * (1 - ramp(T, A["unvers"], A["unvers"] + 0.8)))
        lit = 1 + 0.35 * a
        return dict(layers=[], pre=lay, cam=(0, 0, 1), light=(540, sy - 40, 950, 1.05 * lit), amb=0.30,
                    overlay=ov, ov_lit=0.95, haze=0.45)


class S_Greek(Scene):
    tint = (1.0, 0.92, 0.80)
    def build(self):
        self.word = text_img(GREEK_TEXT, F_SERIF_B, 128)
        g = Image.new("L", (self.word.width + 200, self.word.height + 200), 0)
        g.paste(self.word.getchannel("A"), (100, 100))
        self.glow = g.filter(ImageFilter.GaussianBlur(26))
        self.lab = text_img("EN GRIEGO", F_SANS_B, 34, spacing=8)
        self.ini = text_img("“iniciado en un misterio”", F_SERIF, 50)
        far = Cv(); stone_wall(far, a=14)
        self.far = far.done()

    def frame(self, t):
        T = A["engriego"] + t
        cam = (0, -12 * t / 8, 1.0 + 0.015 * t)
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        add = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        wy = 930
        paste_c(ov, self.lab, 540, wy - 130, 0.75 * ramp(T, A["engriego"], A["engriego"] + 0.5))
        # letters light up left -> right
        p = ramp(T, A["palabra"] - 0.1, A["palabra"] + 1.3)
        if p > 0:
            w = self.word
            cut = int(w.width * min(1, p * 1.15))
            mask = Image.new("L", w.size, 0)
            ImageDraw.Draw(mask).rectangle([0, 0, cut, w.height], fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(18))
            wi = w.copy()
            wi.putalpha(Image.fromarray((np.asarray(w.getchannel("A"), np.float32) * np.asarray(mask, np.float32) / 255).astype(np.uint8)))
            paste_c(ov, wi, 540, wy)
            pulse = 0.85 + 0.15 * math.sin(T * 2.1)
            gl = Image.new("RGBA", self.glow.size, (255, 226, 180, 0))
            gm = np.asarray(self.glow, np.float32) * np.asarray(mask.resize(self.glow.size), np.float32) / 255
            gl.putalpha(Image.fromarray(np.clip(gm * 1.1 * pulse, 0, 255).astype(np.uint8)))
            paste_c(add, gl, 540, wy)
        paste_c(ov, self.ini, 540, wy + 170, ramp(T, A["iniciado"], A["iniciado"] + 0.5) * 0.9)
        # PISTA 2
        a2 = ramp(T, A["aparece"] + 0.25, A["aparece"] + 0.7)
        c2 = card("PISTA 2", ["aparece una sola vez", "en el Nuevo Testamento"], w=830, size=50)
        c2y = 1500 + 30 * (1 - a2)
        paste_c(ov, c2.rotate(1.2, expand=True, resample=Image.BICUBIC), 540 - 100 * (1 - a2), c2y, a2)
        # board: PISTA 1 back, connected with fine lines
        a1 = ramp(T, A["era"] + 0.1, A["era"] + 0.6)
        if a1 > 0:
            c1 = card("PISTA 1", ["desde la prisión"], w=560, size=44)
            paste_c(ov, c1.rotate(-2, expand=True, resample=Image.BICUBIC), 330, 560, a1)
            d = ImageDraw.Draw(ov)
            pl = ramp(T, A["era"] + 0.4, A["era"] + 1.6)
            segs = [((330, 655), (540, 712)), ((540 + self.word.width / 2 - 20, wy + 50), (880, 1500 - c2.height / 2 + 40))]
            for i, (pa, pb) in enumerate(segs):
                q = clamp(pl * 2 - i)
                if q > 0:
                    d.line([pa, (pa[0] + (pb[0] - pa[0]) * q, pa[1] + (pb[1] - pa[1]) * q)], fill=CREAM + (170,), width=2)
            if pl > 0:
                d.ellipse([533, 705, 547, 719], fill=CREAM + (200,))
        inten = 0.25 + 0.9 * p
        return dict(layers=[(self.far, 0.4)], cam=cam, light=(540, wy, 650, inten), amb=0.22, overlay=ov,
                    ov_lit=1.0, add=add, haze=0.35)


class S_Table(Scene):
    def build(self):
        far = Cv(); stone_wall(far, a=18)
        self.far = far.done()
        mid = Cv()
        # left: empty plate on bare floor/board
        mid.line([(60, 1265), (470, 1265)], a=120, w=2)
        mid.ell((120, 1205, 420, 1275), fill=SIL + (255,), a=220, w=2.6)
        mid.ell((180, 1222, 360, 1258), a=120, w=1.6)
        mid.poly([(380, 1180), (440, 1215), (430, 1235), (368, 1205)], fill=SIL + (255,), a=180, w=2)  # tipped cup
        # right: full table
        def tbl(d, P, B):
            d.rectangle(B((570, 1262, 1030, 1282)), fill=255)
            thick(d, P, (600, 1282), (605, 1560), 16)
            thick(d, P, (1000, 1282), (995, 1560), 16)
        silhouette(mid, tbl, rim=2.0, rim_a=150)
        mid.ell((640, 1215, 860, 1268), fill=SIL + (255,), a=220, w=2.4)
        mid.ell((675, 1150, 820, 1238), fill=SIL + (255,), a=210, w=2.2)        # bread
        for k in range(3):
            mid.arc((700 + k * 35, 1160, 740 + k * 35, 1210), 200, 300, a=150, w=1.6)
        for gx, gy in ((880, 1230), (905, 1228), (893, 1208), (918, 1206), (870, 1208), (905, 1188), (885, 1250)):
            mid.ell((gx - 13, gy - 13, gx + 13, gy + 13), fill=SIL + (255,), a=200, w=1.8)  # grapes
        mid.poly([(940, 1262), (935, 1180), (950, 1130), (945, 1100), (990, 1100), (985, 1130), (1000, 1180), (995, 1262)],
                 fill=SIL + (255,), a=210, w=2.2)  # jug
        mid.poly([(600, 1262), (590, 1200), (640, 1200), (630, 1262)], fill=SIL + (255,), a=200, w=2)  # cup
        self.mid = mid.done()
        self.lab = {s: text_img(s, F_SERIF_B, 48) for s in ("con hambre", "con la mesa llena", "sin nada", "con mucho")}
        self.paz = text_img("EN PAZ", F_SANS_B, 36, spacing=8)

    def frame(self, t):
        T = A["ycual"] + t
        cam = (-12 * t / 7, -20 * t / 7, 1.0 + 0.05 * t / 7)
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        lp = cam_pt(270, 1200, 0.8, cam)
        rp = cam_pt(800, 1150, 0.8, cam)
        mid = ((lp[0] + rp[0]) / 2, min(lp[1], rp[1]) - 120)
        q = ramp(T, A["estar"], A["mesa_e"])
        if q > 0:
            pts = [lp]
            n = 40
            for i in range(1, n + 1):
                u = i / n * q
                # quadratic curve through mid
                x = (1 - u) ** 2 * lp[0] + 2 * (1 - u) * u * mid[0] + u * u * rp[0]
                y = (1 - u) ** 2 * lp[1] + 2 * (1 - u) * u * (mid[1] - 60) + u * u * rp[1]
                pts.append((x, y))
            d.line(pts, fill=CREAM + (170,), width=2)
        ap = ramp(T, A["paz"], A["paz"] + 0.4)
        if ap > 0:
            mx, my = mid[0], mid[1] - 30 + 30
            d.ellipse([mx - 8, my - 8 + 0, mx + 8, my + 8], fill=CREAM + (int(220 * ap),))
            paste_c(ov, self.paz, mx, my - 50, ap)
        sw = ramp(T, A["conmucho"] - 0.1, A["conmucho"] + 0.3)
        la, lb = cam_pt(270, 1350, 0.8, cam), cam_pt(800, 1350, 0.8, cam)
        paste_c(ov, self.lab["con hambre"], *la, ramp(T, A["hambre"], A["hambre"] + 0.35) * (1 - sw))
        paste_c(ov, self.lab["con la mesa llena"], *lb, ramp(T, A["mesa"] - 0.2, A["mesa"] + 0.2) * (1 - sw))
        paste_c(ov, self.lab["con mucho"], *lb, sw)
        paste_c(ov, self.lab["sin nada"], *la, ramp(T, A["sinnada"], A["sinnada"] + 0.35))
        return dict(layers=[(self.far, 0.4), (self.mid, 0.8)], cam=cam, light=(540, 900, 820, 0.95), amb=0.30,
                    overlay=ov, ov_lit=0.95, haze=0.45)


class S_Answer(Scene):
    def build(self):
        far = Cv(); stone_wall(far, a=16)
        self.far = far.done()
        self.h = text_img("“todo lo puedo”", F_SERIF, 58)
        self.l1 = text_img("todo lo voy a lograr", F_SERIF_B, 76)
        l2a = text_img("todo lo puedo", F_SERIF_B, 96, col=GOLD, stroke=3, stroke_col=(20, 14, 6))
        l2b = text_img("atravesar", F_SERIF_B, 120, col=GOLD, stroke=3, stroke_col=(20, 14, 6))
        self.l2 = Image.new("RGBA", (max(l2a.width, l2b.width), l2a.height + l2b.height + 10), (0, 0, 0, 0))
        self.l2.alpha_composite(l2a, ((self.l2.width - l2a.width) // 2, 0))
        self.l2.alpha_composite(l2b, ((self.l2.width - l2b.width) // 2, l2a.height + 10))
        g = Image.new("L", (self.l2.width + 240, self.l2.height + 240), 0)
        g.paste(self.l2.getchannel("A"), (120, 120))
        self.l2g = g.filter(ImageFilter.GaussianBlur(30))

    def frame(self, t):
        T = A["entonces"] + t
        frz = A["atravesar"] + 0.05
        tc = min(T, frz) - A["entonces"]
        cam = (0, -16 * tc / 8, 1.0 + 0.02 * tc)
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        add = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        paste_c(ov, self.h, 540, 680, 0.85 * ramp(T, A["todolopuedo1"], A["todolopuedo1"] + 0.4))
        y1, y2 = 880, 1150
        a1 = ramp(T, A["todovoy"] - 0.05, A["todovoy"] + 0.35)
        paste_c(ov, self.l1, 540, y1, a1 * (1 - 0.45 * ramp(T, A["lograr_e"] + 0.2, A["lograr_e"] + 0.7)))
        st = ramp(T, A["lograr_e"] - 0.05, A["lograr_e"] + 0.35)
        if st > 0:
            x0 = 540 - self.l1.width / 2 - 14
            x1 = x0 + (self.l1.width + 28) * st
            d.line([(x0, y1 + 4), (x1, y1 - 2)], fill=CREAM + (240,), width=7)
        a2 = ramp(T, A["todoatr"] - 0.05, A["todoatr"] + 0.5)
        if a2 > 0:
            paste_c(ov, self.l2, 540, y2, a2)
            gl = Image.new("RGBA", self.l2g.size, GOLD_L + (0,))
            flash = 1 + 0.8 * math.exp(-max(0, T - A["atravesar"]) * 3) * (T > A["atravesar"])
            gl.putalpha(self.l2g.point(lambda v: int(min(255, v * 0.55 * a2 * flash))))
            paste_c(add, gl, 540, y2)
        # light: dims into silence, then opens gold
        dim = ramp(T, A["lograr_e"] + 0.15, A["lograr_e"] + 0.55)
        opn = ramp(T, A["significa2"] - 0.05, A["atravesar"] + 0.3)
        inten = 0.9 * (1 - dim) + 0.12 * dim
        inten = inten * (1 - opn) + 1.15 * opn
        gold = opn
        return dict(layers=[(self.far, 0.4)], cam=cam, light=(540, 1150 - 400 * (1 - opn), 600 + 300 * opn, inten),
                    amb=0.22 + 0.15 * opn, overlay=ov, ov_lit=0.75 + 0.25 * (1 - dim * (1 - opn)), add=add,
                    gold=gold, haze=0.55 + 0.15 * opn, dustk=1 + 1.5 * opn, gold_amt=40)


class S_Dawn(Scene):
    tint = (1.05, 0.86, 0.55)
    def build(self):
        sky = Cv()
        rnd = np.random.RandomState(5)
        for _ in range(90):
            x, y, r = rnd.randint(-M, FW + M), rnd.randint(-M, 1200), rnd.uniform(1.2, 2.6)
            sky.ell((x - r, y - r, x + r, y + r), fill=CREAM + (int(rnd.uniform(60, 200)),), col=None)
        self.sky = sky.done()
        mid = Cv()
        def hill(d, P, B):
            pts = [(-M, 1480)] + [(x, 1470 - 40 * math.sin((x + 200) / 700 * math.pi)) for x in range(-M, FW + M + 1, 20)] + [(FW + M, FH + M), (-M, FH + M)]
            d.polygon(P(pts), fill=255)
        silhouette(mid, hill, rim=2.0, rim_a=150)
        def fig(d, P, B):
            d.ellipse(B((506, 960, 574, 1028)), fill=255)
            d.rectangle(B((526, 1020, 554, 1046)), fill=255)
            d.polygon(P([(478, 1046), (602, 1046), (596, 1240), (484, 1240)]), fill=255)
            thick(d, P, (488, 1060), (470, 1230), 30)
            thick(d, P, (592, 1060), (610, 1230), 30)
            thick(d, P, (512, 1230), (508, 1452), 40)
            thick(d, P, (568, 1230), (572, 1452), 40)
        silhouette(mid, fig, rim=2.8, rim_a=245)
        self.mid = mid.done()
        yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
        d2 = ((xx - 540) / 900) ** 2 + ((yy - 1430) / 700) ** 2
        self.dawn = np.exp(-d2 * 2.2)[..., None] * np.array(GOLD_L, np.float32)[None, None] / 255
        self.dawn2 = np.exp(-((yy - 1440) / 140) ** 2 * 1.0)[..., None] * np.array((235, 190, 120), np.float32) / 255
        rays = Image.new("L", (FW, FH), 0)
        dr = ImageDraw.Draw(rays)
        for k in range(-7, 8):
            ang = math.radians(-90 + k * 11)
            dr.polygon([(540, 1440), (540 + 1600 * math.cos(ang - 0.03), 1440 + 1600 * math.sin(ang - 0.03)),
                        (540 + 1600 * math.cos(ang + 0.03), 1440 + 1600 * math.sin(ang + 0.03))], fill=40)
        self.rays = np.asarray(rays.filter(ImageFilter.GaussianBlur(22)), np.float32)[..., None] / 255

    def frame(self, t):
        T = A["noes"] + t
        cam = (0, 30 * t / 11, 1.0 + 0.05 * t / 11)
        p = ramp(T, A["aunasi"] - 0.4, A["pie_e"] + 0.8)
        p0 = ramp(T, A["noes"] - 0.2, A["noes"] + 0.6)  # residual gold from the answer fades
        g = 0.18 * (1 - p0) + 0.95 * p
        add = (self.dawn * (0.55 * g) + self.dawn2 * (0.5 * p) + self.rays * self.dawn * (0.9 * p)) * 255
        return dict(layers=[(self.sky, 0.2), (self.mid, 0.8)], cam=cam, light=(540, 1400, 900, 0.45 + 0.9 * p),
                    amb=0.30 + 0.15 * p, addarr=add, gold=0.5 * p, haze=0.3, sky_under=True, dustk=1 + p)


class S_Question(S_Dawn):
    def build(self):
        S_Dawn.build(self)
        self.lines = [["¿Qué", "estás"], ["atravesando", "hoy"], ["que", "solo", "puedes"], ["con", "Él?"]]
        i0 = __import__("timeline").find("qué estás")
        self.wt = [WORDS[i0 + k][1] for k in range(9)]

    def frame(self, t):
        T = A["ytu"] + t
        cam = (0, 230 + 10 * t / 5, 1.0 + 0.02 * t / 5)
        dim = 0.6
        add = (self.dawn * 0.95 * dim + self.dawn2 * 0.5 * dim + self.rays * self.dawn * 0.9 * dim) * 255
        ov = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f = font(F_SERIF_B, 100)
        k = 0
        for li, ln in enumerate(self.lines):
            widths = [f.getlength(w + " ") for w in ln]
            x = 540 - (sum(widths) - f.getlength(" ")) / 2
            y = 640 + li * 135
            for w, wd in zip(ln, widths):
                al = ramp(T, self.wt[k] - 0.1, self.wt[k] + 0.25)
                if al > 0:
                    col = GOLD_L if w == "atravesando" else CREAM
                    d.text((x, y + 10 * (1 - al)), w, font=f, fill=col + (int(255 * al),), anchor="ls",
                           stroke_width=3, stroke_fill=(3, 5, 9, int(200 * al)))
                x += wd
                k += 1
        return dict(layers=[(self.sky, 0.2), (self.mid, 0.8)], cam=cam, light=(540, 1400, 900, 0.9), amb=0.35,
                    addarr=add, overlay=ov, ov_lit=1.0, gold=0.4, haze=0.3, sky_under=True, scene_dim=0.55)


class S_End(Scene):
    def build(self):
        far = Cv(); stone_wall(far, a=24)
        self.far = far.done()
        mid = Cv()
        def tbl(d, P, B):
            d.rectangle(B((150, 1300, 930, 1322)), fill=255)
            thick(d, P, (200, 1322), (210, 1700), 18)
            thick(d, P, (880, 1322), (870, 1700), 18)
        silhouette(mid, tbl, rim=2.0, rim_a=160)
        mid.rrect((330, 1235, 690, 1295), 30, fill=(27, 22, 15, 255), a=210, w=2.4)   # rolled scroll
        mid.ell((310, 1232, 370, 1298), fill=(22, 18, 12, 255), a=210, w=2.2)
        mid.ell((650, 1232, 710, 1298), fill=(22, 18, 12, 255), a=210, w=2.2)
        mid.line([(500, 1235), (500, 1295)], a=150, w=3)
        candle(mid, 800, 1210, h=90)
        self.mid = mid.done()

    def frame(self, t):
        cam = (10 * t / 6, -20 * t / 6, 1.03 + 0.02 * t / 6)
        T = A["sigueme"] + t
        endt = (MAIN_FRAMES / FPS)
        out = ramp(T, endt - 1.4, endt - 0.2)
        lx, ly = cam_pt(800, 1150, 0.8, cam)
        return dict(layers=[(self.far, 0.4), (self.mid, 0.8)], cam=cam, light=(lx, ly - 40, 620, 1.1 * (1 - out)),
                    amb=0.30 * (1 - out), flames=[((800, 1195), 0.8, 1 - out)], haze=0.6)


SCENES = [
    (0.0, A["dos"] - 0.12, S_Writer, None),
    (A["dos"] - 0.12, A["fil"] - 0.18, S_Athlete, ("freeze", A["pero"])),
    (A["fil"] - 0.18, A["mira"] - 0.15, S_Verse, None),
    (A["mira"] - 0.15, A["yhay"] - 0.12, S_Cell, None),
    (A["yhay"] - 0.12, A["engriego"] - 0.15, S_Scroll, None),
    (A["engriego"] - 0.15, A["ycual"] - 0.15, S_Greek, None),
    (A["ycual"] - 0.15, A["entonces"] - 0.15, S_Table, None),
    (A["entonces"] - 0.15, A["noes"] - 0.12, S_Answer, None),
    (A["noes"] - 0.12, A["ytu"] - 0.05, S_Dawn, None),
    (A["ytu"] - 0.05, A["sigueme"] - 0.15, S_Question, None),
    (A["sigueme"] - 0.15, 99.0, S_End, None),
]
DIP = 0.24   # light off / on transition half-width


# --------------------------------------------------------------- subtitles
KEY = {"encadenado", "filipenses", "413", "preso", "pista", "secreto", "misterio", "atravesar", "él", "contexto"}


def build_chunks():
    import re
    chunks, cur = [], []
    for i, (w, a, b) in enumerate(WORDS):
        if cur and (a - WORDS[i - 1][2] > 0.32 or (w.startswith('"') and len(cur) >= 1 and not WORDS[cur[-1]][0].endswith('"'))):
            last = re.sub(r"[^\wáéíóúüñ]", "", WORDS[cur[-1]][0].lower())
            if len(cur) > 1 and last in ("o", "y", "que", "en"):
                chunks.append(cur[:-1]); cur = [cur[-1]]
            else:
                chunks.append(cur); cur = []
        cur.append(i)
        txt = " ".join(WORDS[j][0] for j in cur)
        end_p = re.search(r"[.,?;!…]\"?$|[.,?]”?$", w) is not None
        nxt = WORDS[i + 1][0] if i + 1 < len(WORDS) else ""
        FUNC = {"o", "y", "en", "de", "la", "el", "un", "una", "sin", "con", "que", "lo", "a", "si", "me", "es", "para", "los", "ese", "era", "no", "se", "dos"}
        if end_p and (len(cur) >= 2 or (len(nxt) and nxt[0].isupper())):
            chunks.append(cur); cur = []
        elif (len(cur) >= 4 or len(txt) >= 22) and not (re.search(r"[.,?]”?\"?$", nxt) and len(txt + " " + nxt) <= 30 and len(cur) < 5):
            if len(cur) > 1 and re.sub(r"[^\wáéíóúüñ]", "", w.lower()) in FUNC:
                k = len(cur) - 1
                while k > 1 and re.sub(r"[^\wáéíóúüñ]", "", WORDS[cur[k - 1]][0].lower()) in FUNC:
                    k -= 1
                chunks.append(cur[:k]); cur = cur[k:]
            else:
                chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    out = []
    for k, c in enumerate(chunks):
        s = WORDS[c[0]][1] - 0.06
        e = WORDS[c[-1]][2] + 0.45
        if k + 1 < len(chunks):
            e = min(e, WORDS[chunks[k + 1][0]][1] - 0.07)
        ws = []
        for j in c:
            w = WORDS[j][0]
            if w.startswith('"'):
                w = "“" + w[1:]
            w = w.replace('"', "”")
            ws.append(w)
        out.append((s, e, ws))
    return out


CHUNKS = None
_sub_cache = {}


def sub_img(words):
    k = tuple(words)
    if k in _sub_cache:
        return _sub_cache[k]
    import re
    f = font(F_SUB, 76)
    stroke = 9
    # wrap into lines of max 900px
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and f.getlength(test) > 900:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    lines.append(cur)
    lh = 96
    im = Image.new("RGBA", (FW, lh * len(lines) + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, ln in enumerate(lines):
        widths = [f.getlength(w) for w in ln]
        sp = f.getlength(" ")
        x = FW / 2 - (sum(widths) + sp * (len(ln) - 1)) / 2
        y = 30 + li * lh + 70
        for w, wd in zip(ln, widths):
            nw = re.sub(r"[^\wáéíóúüñ]", "", w.lower())
            key = nw in KEY and (nw != "él" or w.startswith("Él"))
            col = GOLD_L if key else CREAM
            d.text((x, y), w, font=f, fill=col + (255,), anchor="ls", stroke_width=stroke, stroke_fill=(5, 8, 13, 255))
            x += wd + sp
    sh = im.getchannel("A").filter(ImageFilter.GaussianBlur(10))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow.putalpha(sh.point(lambda v: v * 160 // 255))
    out = Image.alpha_composite(shadow, im)
    _sub_cache[k] = out
    return out


# --------------------------------------------------------------- frame compositor
G = {}


def init():
    yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
    G["xx"], G["yy"] = xx, yy
    r = np.sqrt(((xx - FW / 2) / (FW * 0.62)) ** 2 + ((yy - FH / 2) / (FH * 0.60)) ** 2)
    G["vig"] = (1 - 0.88 * np.clip((r - 0.35) / 0.85, 0, 1) ** 1.6)[..., None].astype(np.float32)
    bgv = 1 - 0.35 * (yy / FH)
    G["bg"] = (BG[None, None, :] * bgv[..., None]).astype(np.float32)
    rnd = np.random.RandomState(42)
    G["grain"] = [rnd.normal(0, 1, (FH // 2, FW // 2)).astype(np.float32) for _ in range(12)]
    G["dust"] = rnd.rand(170, 5).astype(np.float32)
    G["scenes"] = [(a, b, cls(), extra) for a, b, cls, extra in SCENES]
    global CHUNKS
    CHUNKS = build_chunks()


def gauss(lx, ly, rad):
    # computed at quarter res for speed
    q = 4
    xx = G["xx"][::q, ::q]; yy = G["yy"][::q, ::q]
    g = np.exp(-(((xx - lx) ** 2 + (yy - ly) ** 2) / (rad * rad)))
    return np.asarray(Image.fromarray(g.astype(np.float32), "F").resize((FW, FH), Image.BILINEAR))


def flicker(t):
    return 1 + 0.06 * math.sin(t * 7.3 * 6.283) * 0.5 + 0.05 * math.sin(t * 2.1 * 6.283 + 1) + 0.04 * math.sin(t * 13.7 * 6.283 + 2.2)


def render(fi):
    t = fi / FPS
    for idx, (a, b, sc, extra) in enumerate(G["scenes"]):
        if a <= t < b:
            break
    tl = t - a
    freeze_k = 0.0
    if extra and extra[0] == "freeze" and t >= extra[1]:
        tl = extra[1] - a
        freeze_k = ramp(t, extra[1], extra[1] + 0.5)
    S = sc.get(tl)
    fl = flicker(t) if freeze_k == 0 else 1.0
    lx, ly, rad, inten = S["light"]
    inten *= fl
    if freeze_k:
        inten *= 1 - 0.78 * freeze_k
    if idx == 0:
        inten *= ramp(t, 0.0, 0.8)
    gold = S.get("gold", 0.0)
    tint = np.array(sc.tint, np.float32) * (1 - gold) + np.array((1.08, 0.86, 0.48), np.float32) * gold
    g = gauss(lx + 6 * math.sin(t * 3.1), ly + 4 * math.sin(t * 2.3), rad)
    # composite layers
    content = S["pre"].copy() if "pre" in S else Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    for img, dep in S["layers"]:
        content.alpha_composite(place(img, dep, S["cam"]))
    c = np.asarray(content, np.float32)
    ca = c[..., 3:4] / 255
    L = (S["amb"] + inten * g * 1.25)[..., None] * tint[None, None, :]
    frame = G["bg"] * (1 + 2.5 * inten * g[..., None])
    haze = S.get("haze", 0.5) * inten * g[..., None] * np.array((62, 42, 22), np.float32) * (1 + gold * 0.6)
    frame = frame + haze
    if "beam" in S:
        frame = frame + S["beam"][..., None] * np.array((120, 90, 55), np.float32) * fl
    if "addarr" in S and S.get("sky_under"):
        frame = frame + S["addarr"]
    frame = frame * (1 - ca) + c[..., :3] * L * ca
    if "addarr" in S and not S.get("sky_under"):
        frame = frame + S["addarr"]
    if gold > 0:
        gg = gauss(lx, ly, rad * 1.3)
        frame = frame + (gold * S.get("gold_amt", 70) * gg)[..., None] * np.array((1.0, 0.75, 0.35), np.float32)
    # overlay
    if "overlay" in S:
        o = np.asarray(S["overlay"], np.float32)
        oa = o[..., 3:4] / 255
        ol = S.get("ov_lit", 0.9)
        Lo = (ol + (1 - ol) * np.clip(g * 1.5, 0, 1))[..., None]
        frame = frame * (1 - oa) + o[..., :3] * Lo * oa
    if "add" in S:
        ad = np.asarray(S["add"], np.float32)
        frame = frame + ad[..., :3] * (ad[..., 3:4] / 255)
    # flames (emissive)
    for (fx, fy), dep, fa in S.get("flames", []):
        if fa <= 0.01:
            continue
        sx, sy = cam_pt(fx, fy, dep, S["cam"])
        im, (x0, y0) = flame_layer(sx, sy, t if not freeze_k else extra[1], inten=fa)
        x1, y1 = x0 + im.width, y0 + im.height
        if 0 <= x0 and x1 <= FW and 0 <= y0 and y1 <= FH:
            fa_ = np.asarray(im, np.float32)
            frame[y0:y1, x0:x1] += fa_[..., :3] * (fa_[..., 3:4] / 255) * 0.95
    # dust motes in the light
    dk = S.get("dustk", 1.0)
    dl = Image.new("L", (FW // 2, FH // 2), 0)
    dd = ImageDraw.Draw(dl)
    td = t if not freeze_k else extra[1]
    for px, py, sz, sp, ph in G["dust"]:
        x = (px * FW + 18 * math.sin(td * 0.3 + ph * 9) + td * 6 * (ph - 0.5)) % FW
        y = (py * FH - td * (8 + 18 * sp)) % FH
        gl = math.exp(-((x - lx) ** 2 + (y - ly) ** 2) / (rad * rad * 1.2))
        v = int(min(255, (7 + 240 * gl) * inten * dk * (0.5 + 0.5 * math.sin(td * (1 + sp) + ph * 6)) ** 2))
        r = 0.6 + 1.6 * sz
        dd.ellipse([x / 2 - r, y / 2 - r, x / 2 + r, y / 2 + r], fill=v)
    dl = dl.filter(ImageFilter.GaussianBlur(0.8)).resize((FW, FH), Image.BILINEAR)
    frame = frame + np.asarray(dl, np.float32)[..., None] / 255 * np.array((235, 215, 180), np.float32) * 0.8
    # vignette
    frame = frame * G["vig"]
    # transitions: light off / on between scenes
    br = 1.0
    for k, (a2, b2, _, ex) in enumerate(G["scenes"]):
        if k == 0:
            continue
        br = min(br, ss(abs(t - a2) / DIP) * 0.97 + 0.03)
    br *= S.get("scene_dim", 1.0) if False else 1.0
    frame = frame * br
    # grain
    gr = G["grain"][fi % 12]
    gr = np.asarray(Image.fromarray(gr, "F").resize((FW, FH), Image.BILINEAR))
    frame = frame + gr[..., None] * 5.0
    # subtitles
    in_q = A["que"] - 0.1 <= t < A["sigueme"] - 0.2
    for s0, e0, words in CHUNKS:
        if s0 <= t < e0 and not in_q:
            im = sub_img(words)
            al = ramp(t, s0, s0 + 0.12) * (1 - ramp(t, e0 - 0.1, e0))
            sa = np.asarray(im, np.float32)
            y0 = 215
            h = sa.shape[0]
            pa = sa[..., 3:4] / 255 * al
            frame[y0:y0 + h] = frame[y0:y0 + h] * (1 - pa) + sa[..., :3] * pa
            break
    return np.clip(frame, 0, 255).astype(np.uint8).tobytes()


def main():
    import multiprocessing as mp
    out = sys.argv[1]
    frames = list(range(MAIN_FRAMES))
    if len(sys.argv) > 2:  # preview specific times
        init()
        for tt in sys.argv[2:]:
            fi = int(float(tt) * FPS)
            Image.frombytes("RGB", (FW, FH), render(fi)).save(f"{out}/prev_{float(tt):06.2f}.png")
        return
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{FW}x{FH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    with mp.Pool(4, initializer=init) as pool:
        for k, buf in enumerate(pool.imap(render, frames, chunksize=6)):
            ff.stdin.write(buf)
            if k % 120 == 0:
                print("frame", k, flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main()
