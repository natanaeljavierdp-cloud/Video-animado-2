# Jeremías 29:11 no se escribió para tu taza — Versículo y Contexto (corto)
import math, random, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 24
S = 2  # supersampling for the middle layer
VOICE_END = 25.45
NFR = int(round(VOICE_END * FPS))
FD = '/tmp/claude-0/s/059299902820/scratchpad/fonts/'
FONTS = {'cinzel': FD + 'Cinzel%5Bwght%5D.ttf', 'corm': FD + 'CormorantGaramond%5Bwght%5D.ttf',
         'cormi': FD + 'CormorantGaramond-Italic%5Bwght%5D.ttf', 'mont': FD + 'Montserrat%5Bwght%5D.ttf'}
_fc = {}
def F(name, size, w):
    k = (name, int(size), w)
    if k not in _fc:
        f = ImageFont.truetype(FONTS[name], int(size)); f.set_variation_by_axes([w]); _fc[k] = f
    return _fc[k]

CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
WHITE = (255, 255, 255); GREYGOLD_D = (176, 160, 124); GREYGOLD_L = (140, 122, 88)

def cl(x, a=0., b=1.): return max(a, min(b, x))
def ss(a, b, t):
    x = cl((t - a) / (b - a)) if b != a else (1. if t >= b else 0.)
    return x * x * (3 - 2 * x)
def eob(x):  # ease out back
    x = cl(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def lerp(a, b, x): return a + (b - a) * x
def mix(c1, c2, x): return tuple(int(lerp(a, b, x)) for a, b in zip(c1, c2))

# ---------------- word timings (transcript corrected with exact text) ----------------
WT = [(0.0, 0.64, 'Jeremías'), (0.64, 0.94, '29:11'), (0.94, 1.56, ''), (1.56, 2.04, 'no'), (2.04, 2.2, 'se'),
      (2.2, 2.62, 'escribió'), (2.62, 2.78, 'para'), (2.78, 2.96, 'tu'), (2.96, 3.58, 'taza.'),
      (3.66, 3.86, 'Se'), (3.86, 4.34, 'escribió'), (4.34, 4.46, 'a'), (4.46, 4.88, 'judíos'),
      (4.88, 5.46, 'cautivos'), (5.46, 5.66, 'en'), (5.66, 6.26, 'Babilonia.'),
      (6.26, 6.74, 'Y'), (6.74, 6.86, 'el'), (6.86, 7.24, 'versículo'), (7.24, 7.58, '10'), (7.58, 8.0, 'dice'),
      (8.0, 8.34, 'cuándo'), (8.34, 8.6, 'se'), (8.6, 9.06, 'cumple:'), (9.34, 9.58, 'cuando'),
      (9.58, 10.08, 'pasen'), (10.08, 10.62, 'setenta'), (10.62, 11.22, 'años.'),
      (11.72, 11.92, 'No'), (11.92, 12.24, 'es'), (12.24, 12.64, '«Dios'), (12.64, 13.14, 'cumplirá'),
      (13.14, 13.28, 'mis'), (13.28, 13.56, 'planes'), (13.56, 13.9, 'este'), (13.9, 14.22, 'año».'),
      (14.6, 14.92, 'Es:'), (14.92, 15.44, 'Dios'), (15.44, 15.68, 'es'), (15.68, 16.14, 'fiel,'),
      (16.14, 16.48, 'aunque'), (16.48, 16.7, 'la'), (16.7, 17.04, 'espera'), (17.04, 17.36, 'sea'),
      (17.36, 17.86, 'larga.')]
# subtitle chunks: (start, end, [word indices])
def idx(a, b): return list(range(a, b))
CHUNKS = [(0.0, 1.56, [0, 1]), (1.56, 2.62, [3, 4, 5]), (2.62, 3.62, [6, 7, 8]), (3.66, 4.88, [9, 10, 11, 12]),
          (4.88, 6.26, [13, 14, 15]), (6.26, 7.58, [16, 17, 18, 19]), (7.58, 9.2, [20, 21, 22, 23]),
          (9.34, 11.55, [24, 25, 26, 27]), (11.72, 13.14, [28, 29, 30, 31]), (13.14, 14.45, [32, 33, 34, 35]),
          (14.6, 16.14, [36, 37, 38, 39]), (16.14, 18.0, [40, 41, 42, 43, 44])]
KEYS = {'taza.', 'cautivos', 'Babilonia.', 'setenta', 'años.', 'fiel,'}

# ---------------- precomputed backgrounds ----------------
BW, BH = 1300, 2300
def radial(w, h, c_in, c_out, power=1.6):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h * 0.45) / (h / 2)) ** 2) / 1.3
    r = np.clip(r, 0, 1) ** power
    a = np.array(c_in, np.float32); b = np.array(c_out, np.float32)
    return a[None, None] * (1 - r[..., None]) + b[None, None] * r[..., None]

def big70(color, alpha):
    lay = Image.new('L', (BW, BH), 0)
    d = ImageDraw.Draw(lay)
    d.text((BW / 2, BH * 0.47), '70', font=F('cinzel', 1050, 900), fill=255, anchor='mm')
    lay = lay.filter(ImageFilter.GaussianBlur(22))
    a = np.asarray(lay, np.float32)[..., None] / 255. * alpha
    return a, np.array(color, np.float32)

rng = np.random.default_rng(7)
def make_bg(dark):
    if dark:
        base = radial(BW, BH, (24, 40, 62), (7, 13, 23))
        a, c = big70(GOLDB, 0.10)
    else:
        base = radial(BW, BH, (250, 248, 241), (226, 216, 194))
        n = rng.normal(0, 1, (BH // 4, BW // 4)).astype(np.float32)
        n = np.asarray(Image.fromarray(((n * 20) + 128).clip(0, 255).astype(np.uint8)).resize((BW, BH), Image.BICUBIC), np.float32) - 128
        base = base + n[..., None] * 0.12
        a, c = big70(NAVY, 0.075)
    base = base * (1 - a) + c[None, None] * a
    return np.clip(base, 0, 255)
BG = {True: make_bg(True), False: make_bg(False)}

def make_rays():
    lay = Image.new('L', (1600, 2600), 0); d = ImageDraw.Draw(lay)
    r = random.Random(3)
    for i in range(9):
        x = r.uniform(-300, 1500); w = r.uniform(40, 170); v = r.randint(70, 200)
        d.polygon([(x, -200), (x + w, -200), (x + w + 1500, 2800), (x + 1500, 2800)], fill=v)
    lay = lay.filter(ImageFilter.GaussianBlur(38))
    return np.asarray(lay, np.float32) / 255.
RAYS = make_rays()

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - 0.42 * np.clip((((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2 * 0.9) / 1.4, 0, 1) ** 1.5
VIG = VIG[..., None]
GRAIN = [np.random.default_rng(i).normal(0, 6.5, (H, W, 1)).astype(np.float32) for i in range(6)]

def back_layer(dark, t, cam, ray_amt):
    zx, dx, dy = cam
    ox = int((BW - W) / 2 - dx * 0.45 + 60 * math.sin(t * 0.21)); oy = int((BH - H) / 2 - dy * 0.45)
    ox = int(cl(ox, 0, BW - W)); oy = int(cl(oy, 0, BH - H))
    img = BG[dark][oy:oy + H, ox:ox + W].copy()
    if ray_amt > 0:
        rx = int(200 + 120 * math.sin(t * 0.25)); ry = int(300 + 80 * math.cos(t * 0.19))
        r = RAYS[ry:ry + H, rx:rx + W][..., None]
        flick = 0.85 + 0.15 * math.sin(t * 1.7)
        col = np.array(GOLDB if dark else (232, 196, 120), np.float32)
        amt = ray_amt * flick * (0.32 if dark else 0.35)
        img = img + (col[None, None] - img) * r * amt
    return img

# ---------------- dust ----------------
DR = random.Random(11)
DUST = [(DR.uniform(0, W), DR.uniform(0, H), DR.uniform(0.6, 3.6), DR.uniform(8, 30), DR.uniform(0, 6.28), DR.uniform(0.3, 1.0)) for _ in range(85)]
def sprite(r):
    s = int(r * 6) + 3
    y, x = np.mgrid[0:s, 0:s].astype(np.float32); c = (s - 1) / 2
    a = np.exp(-((x - c) ** 2 + (y - c) ** 2) / (2 * (r * 0.9) ** 2))
    return a
SPR = {k: sprite(k) for k in (1, 2, 3, 4)}

def add_glow_points(img, pts, color):
    """img float HxWx3; pts list of (x,y,r,alpha). additive soft dots"""
    col = np.array(color, np.float32)
    for x, y, r, a in pts:
        k = max(1, min(4, int(round(r))))
        sp = SPR[k]; s = sp.shape[0]
        x0 = int(x - s / 2); y0 = int(y - s / 2)
        if x0 < 0 or y0 < 0 or x0 + s > W or y0 + s > H: continue
        reg = img[y0:y0 + s, x0:x0 + s]
        m = sp[..., None] * a
        reg[:] = reg * (1 - m) + col * m + (255 - reg) * m * 0.25

def dust_pts(t, cam, mult=1.0):
    zx, dx, dy = cam
    out = []
    for x0, y0, r, sp, ph, a in DUST:
        y = (y0 - sp * t) % (H + 40) - 20
        x = x0 + 18 * math.sin(t * 0.6 + ph) - dx * 1.5 * 0.4
        y = y - dy * 1.5 * 0.4
        tw = 0.55 + 0.45 * math.sin(t * 2.3 + ph * 3)
        out.append((x % W, y, r, a * tw * mult))
    return out

# ---------------- middle-layer drawing helpers (2x) ----------------
class L:
    """a 2x transparent layer; coords given in 1x"""
    def __init__(self):
        self.im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def P(self, pts): return [(x * S, y * S) for x, y in pts]
    def line(self, pts, col, w, joint='curve'): self.d.line(self.P(pts), fill=col, width=int(w * S), joint=joint)
    def poly(self, pts, fill=None, outline=None, w=1): self.d.polygon(self.P(pts), fill=fill, outline=outline, width=int(w * S))
    def ell(self, cx, cy, rx, ry, fill=None, outline=None, w=1):
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=int(w * S))
    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, w=1):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=fill, outline=outline, width=int(w * S))
    def text(self, xy, s, font, size, wt, fill, anchor='mm', spacing=0):
        f = F(font, size * S, wt)
        if spacing:
            # letter-spaced text
            widths = [f.getlength(ch) + spacing * S for ch in s]; tw = sum(widths) - spacing * S
            x = xy[0] * S - (tw / 2 if anchor[0] == 'm' else 0)
            for ch, wd in zip(s, widths):
                self.d.text((x, xy[1] * S), ch, font=f, fill=fill, anchor='l' + anchor[1]); x += wd
        else:
            self.d.text((xy[0] * S, xy[1] * S), s, font=f, fill=fill, anchor=anchor)
    def tlen(self, s, font, size, wt): return F(font, size * S, wt).getlength(s) / S

def glow_layer(layer, radius, strength=1.0, color=None):
    """returns a blurred copy (for additive glow) of a 2x layer"""
    g = layer.im.filter(ImageFilter.GaussianBlur(radius * S))
    if color is not None:
        g = Image.merge('RGBA', [Image.new('L', g.size, c) for c in color] + [g.getchannel('A')])
    if strength != 1.0:
        a = g.getchannel('A').point(lambda v: min(255, int(v * strength))); g.putalpha(a)
    return g

def opac(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a))); return im

def compose_mid(layers, cam):
    """layers: list of RGBA 2x images; returns 1x RGBA transformed by camera"""
    base = layers[0]
    for l in layers[1:]:
        base = Image.alpha_composite(base, l)
    small = base.reduce(S)
    z, dx, dy = cam
    cx, cy = W / 2, H / 2
    a = 1 / z
    data = (a, 0, cx - cx * a - dx, 0, a, cy - cy * a - dy)
    return small.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)

def paste_rgba(img, rgba):
    a = np.asarray(rgba, np.float32)
    al = a[..., 3:4] / 255.
    return img * (1 - al) + a[..., :3] * al

# ---------------- SCENE 1: the cup ----------------
CUP_C = (540, 900)
def cup_shape(t):
    ang = t * 1.7  # rotation
    return ang

def draw_cup(L1, ang, alpha_col, label=True, outline_only=False):
    cx, cy = CUP_C
    c = math.cos(ang); s = math.sin(ang)
    top_w, bot_w, hgt = 210, 170, 330
    yt, yb = cy - hgt / 2, cy + hgt / 2
    col = alpha_col
    # body
    L1.line([(cx - top_w, yt), (cx - bot_w, yb - 30)], col, 7)
    L1.line([(cx + top_w, yt), (cx + bot_w, yb - 30)], col, 7)
    L1.d.arc([(cx - bot_w) * S, (yb - 70) * S, (cx + bot_w) * S, (yb + 10) * S], 0, 180, fill=col, width=7 * S)
    # rim ellipse
    L1.ell(cx, yt, top_w, 36, outline=col, w=7)
    L1.ell(cx, yt, top_w - 18, 26, outline=mix(col[:3], (0, 0, 0), 0.0) + (110,), w=3)
    # steam lines
    # handle: side depends on sin
    hx = cx + (top_w - 5) * (1 if s >= 0 else -1) * 1.0
    hw = 120 * abs(s) + 12
    if abs(s) > 0.08:
        d = 1 if s >= 0 else -1
        x0 = cx + d * (top_w - 20)
        bb = [min(x0, x0 + d * hw) * S, (yt + 60) * S, max(x0, x0 + d * hw) * S, (yt + 240) * S]
        if d > 0: L1.d.arc(bb, -90, 90, fill=col, width=8 * S)
        else: L1.d.arc(bb, 90, 270, fill=col, width=8 * S)
    # decorative bands
    for k, yy_ in enumerate((yt + 55, yb - 55)):
        wv = lerp(top_w, bot_w, (yy_ - yt) / (hgt - 30)) - 4
        L1.d.arc([(cx - wv) * S, (yy_ - 22) * S, (cx + wv) * S, (yy_ + 22) * S], 0, 180, fill=col[:3] + (150,), width=3 * S)
    # label on the face, visible when facing (cos>0)
    if label and c > 0.05:
        f = F('cinzel', 50 * S, 800)
        txt1 = 'Jeremías'; txt2 = '29:11'
        lay = Image.new('RGBA', (int(420 * S), int(190 * S)), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        dd.text((210 * S, 55 * S), txt1, font=f, fill=GOLDB + (255,), anchor='mm')
        dd.text((210 * S, 130 * S), txt2, font=F('cinzel', 64 * S, 900), fill=GOLDB + (255,), anchor='mm')
        dd.line([(80 * S, 92 * S), (340 * S, 92 * S)], fill=GOLDB + (200,), width=2 * S)
        # heart-ish small ornament
        sx = max(1, int(lay.width * c))
        off = s * 120  # slide as it rotates
        lay = lay.resize((sx, lay.height), Image.BICUBIC)
        lay = opac(lay, cl(c * 1.4))
        L1.im.alpha_composite(lay, (int((cx + off) * S - sx / 2), int((cy - 70) * S)))
    return [(cx + top_w * math.cos(u) , yt + 36 * math.sin(u)) for u in np.linspace(0, 6.28, 40)]

def cup_points():
    cx, cy = CUP_C; pts = []
    r = random.Random(5)
    for i in range(420):
        u = r.random()
        side = r.random()
        if side < 0.35:
            a = r.uniform(0, 6.283); pts.append((cx + 210 * math.cos(a), cy - 165 + 36 * math.sin(a)))
        elif side < 0.75:
            yv = r.uniform(-165, 135); wv = lerp(210, 170, (yv + 165) / 300) * (1 if r.random() < .5 else -1)
            pts.append((cx + wv, cy + yv))
        elif side < 0.9:
            a = r.uniform(0, 3.14); pts.append((cx + 170 * math.cos(a), cy + 125 + 40 * math.sin(a)))
        else:
            pts.append((cx + r.uniform(-150, 150), cy + r.uniform(-120, 120)))
    vel = [(r.uniform(-1, 1) * 520, r.uniform(-1.2, 0.6) * 520, r.uniform(1.2, 4.0), r.random()) for _ in pts]
    return pts, vel
CUP_PTS = cup_points()

T_FREEZE, T_BREAK = 2.96, 3.26
def scene1(t):
    dark = True
    te = t if t < T_FREEZE else (T_FREEZE if t < T_BREAK else t - (T_BREAK - T_FREEZE))
    cam = (1.0 + 0.05 * ss(0, 3.6, te) + 0.03 * (t >= T_FREEZE) * ss(T_FREEZE, T_FREEZE + 0.12, t), 30 * math.sin(te * 0.8), -40 + 30 * te)
    sh = 0
    if t >= T_FREEZE: sh = 14 * math.exp(-(t - T_FREEZE) * 9)
    cam = (cam[0], cam[1] + sh * math.sin(t * 90), cam[2] + sh * math.cos(t * 77))
    img = back_layer(dark, te, cam, 0.9)
    layers = []
    l1 = L()
    # halo behind cup
    if t < T_BREAK + 0.1:
        ang = cup_shape(te) + 0.4
        a_in = 1.0
        col = GOLDB + (int(255 * a_in),)
        draw_cup(l1, ang, col)
        l1.im = opac(l1.im, a_in if t < T_BREAK else max(0, 1 - (t - T_BREAK) / 0.1))
        g = glow_layer(l1, 14, 1.6)
        layers += [g, l1.im]
    # texts
    lt = L()
    a1 = ss(1.56, 1.8, t)
    if a1 > 0:
        lt.text((540, 1340 - 18 * (1 - eo((t - 1.56) / .4))), 'No se escribió', 'corm', 92, 400, WHITE + (int(255 * a1),))
    a2 = (t - 2.62) / 0.28
    if a2 > 0:
        sc = lerp(1.45, 1.0, eob(a2)) if a2 < 1 else 1.0
        f = 128 * sc
        lt.text((540, 1490), 'PARA TU TAZA', 'cinzel', f * 0.84, 900, GOLDB + (int(255 * cl(a2 * 2)),))
    if a1 > 0 or a2 > 0:
        layers += [glow_layer(lt, 10, 1.1), lt.im]
    if layers:
        mid = compose_mid([Image.new('RGBA', (W * S, H * S))] + layers, cam)
        img = paste_rgba(img, mid)
    # freeze flash
    if T_FREEZE <= t < T_FREEZE + 0.18:
        img = img + (255 - img) * 0.2 * (1 - (t - T_FREEZE) / 0.18)
    # shatter dust
    if t >= T_BREAK:
        dt = t - T_BREAK
        pts, vel = CUP_PTS
        z, dx, dy = cam
        out = []
        for (x, y), (vx, vy, r, ph) in zip(pts, vel):
            drag = (1 - math.exp(-dt * 2.6)) / 2.6
            px = x + vx * drag + 20 * math.sin(dt * 3 + ph * 6)
            py = y + vy * drag + 60 * dt * dt
            px = (px - W / 2) * z + W / 2 + dx; py = (py - H / 2) * z + H / 2 + dy
            a = max(0, 1 - dt / 1.1) * (0.6 + 0.4 * ph)
            out.append((px, py, r, a))
        add_glow_points(img, out, GOLDB)
    add_glow_points(img, dust_pts(t, cam), GOLDB)
    return img

# ---------------- SCENE 2: exile map ----------------
JER = (250, 1290); BAB = (815, 1120)
ROUTE = [JER, (285, 1140), (320, 990), (370, 860), (470, 760), (590, 720), (680, 800), (740, 920), (790, 1030), BAB]
def route_pts(n=300):
    pts = np.array(ROUTE, np.float32)
    # catmull-rom
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for u in np.linspace(0, 1, 30, endpoint=False):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    out.append(pts[-1])
    out = np.array(out)
    seg = np.sqrt(((out[1:] - out[:-1]) ** 2).sum(1)); cum = np.concatenate([[0], np.cumsum(seg)])
    return out, cum / cum[-1]
RP, RS = route_pts()
def route_at(s):
    s = cl(s); i = int(np.searchsorted(RS, s)); i = max(1, min(len(RP) - 1, i))
    u = (s - RS[i - 1]) / max(1e-6, RS[i] - RS[i - 1]); p = RP[i - 1] + (RP[i] - RP[i - 1]) * u
    d = RP[i] - RP[i - 1]; return p, math.atan2(d[1], d[0])

MAP_BOX = (90, 520, 990, 1560)
def draw_map_static():
    l = L()
    x0, y0, x1, y1 = MAP_BOX
    l.rrect(x0, y0, x1, y1, 26, fill=(239, 229, 205, 255), outline=GOLD + (255,), w=4)
    l.rrect(x0 + 16, y0 + 16, x1 - 16, y1 - 16, 18, outline=GOLD + (150,), w=2)
    # sea (left)
    coast = [(x0 + 18, 640), (170, 700), (205, 820), (198, 950), (220, 1080), (205, 1200), (190, 1330), (175, 1450), (x0 + 18, 1530)]
    l.poly(coast, fill=(205, 214, 214, 255))
    l.line(coast[1:-1], (90, 110, 130, 255), 3)
    l.text((135, 1060), 'MAR GRANDE', 'cinzel', 20, 600, (90, 110, 130, 255), spacing=3)
    # rivers
    euph = [(470, 560), (520, 640), (600, 700), (690, 810), (760, 940), (810, 1060), (840, 1180), (880, 1330), (930, 1480)]
    tig = [(700, 560), (760, 660), (830, 780), (880, 900), (910, 1040), (930, 1180), (945, 1330)]
    l.line(euph, (70, 110, 150, 255), 4); l.line(tig, (70, 110, 150, 200), 3)
    l.text((640, 655), 'Éufrates', 'cormi', 30, 500, (70, 110, 150, 255))
    # mountains marks
    for (mx, my) in [(400, 640), (440, 610), (330, 700), (600, 590)]:
        l.line([(mx - 18, my + 12), (mx, my - 10), (mx + 18, my + 12)], GOLD + (180,), 3)
    # Jerusalem walls icon
    jx, jy = JER
    l.rrect(jx - 34, jy - 22, jx + 34, jy + 18, 3, outline=NAVY + (255,), w=3)
    for k in range(-30, 31, 15): l.line([(jx + k, jy - 22), (jx + k, jy - 32)], NAVY + (255,), 4)
    l.text((jx, jy + 52), 'JERUSALÉN', 'cinzel', 30, 800, NAVY + (255,), spacing=2)
    # compass
    l.line([(930, 600), (930, 660)], GOLD + (255,), 3); l.poly([(930, 588), (922, 608), (938, 608)], fill=GOLD + (255,))
    l.text((930, 680), 'N', 'cinzel', 22, 800, GOLD + (255,))
    l.text((540, 1520), 'RUTA DEL EXILIO · SIGLO VI A.C.', 'cinzel', 24, 700, GOLD + (255,), spacing=3)
    return l.im
MAP_STATIC = None

def draw_bab(l, glow):
    bx, by = BAB
    col = mix(NAVY, GOLD, glow) + (255,)
    for i, (w_, h_) in enumerate([(70, 20), (52, 18), (34, 16), (18, 14)]):
        yb = by + 10 - sum(hh for _, hh in [(70, 20), (52, 18), (34, 16), (18, 14)][:i])
        l.rrect(bx - w_, yb - h_, bx + w_, yb, 2, outline=col, w=3)

def walker(l, x, y, ph, sc, col, bundle):
    sw = math.sin(ph) * 0.45
    hx, hy = x, y - 40 * sc
    l.ell(hx, hy, 7 * sc, 7 * sc, fill=col)
    l.poly([(x - 8 * sc, y - 32 * sc), (x + 8 * sc, y - 32 * sc), (x + 10 * sc, y - 8 * sc), (x - 10 * sc, y - 8 * sc)], fill=col)
    for d in (1, -1):
        a = sw * d
        l.line([(x, y - 9 * sc), (x + math.sin(a) * 14 * sc, y + 8 * sc)], col, 4 * sc)
    if bundle:
        l.ell(x - 10 * sc, y - 34 * sc, 8 * sc, 7 * sc, fill=col)
    l.line([(x + 6 * sc, y - 28 * sc), (x + 12 * sc + math.sin(ph + 1) * 3, y - 14 * sc)], col, 3 * sc)

def scene2(t, t0=3.66):
    global MAP_STATIC
    if MAP_STATIC is None: MAP_STATIC = draw_map_static()
    lt = t - t0
    dark = False
    # camera: push toward captives at 4.88, toward Babylon at 5.66
    z = 1.0 + 0.04 * lt + 0.10 * ss(4.8, 5.3, t) + 0.06 * ss(5.6, 6.2, t)
    fx = lerp(0, -(470 - 540), ss(4.8, 5.3, t)); fy = lerp(0, -(760 - 960) * 0.6, ss(4.8, 5.3, t))
    fx = lerp(fx, -(BAB[0] - 540) * 0.7, ss(5.6, 6.3, t)); fy = lerp(fy, -(BAB[1] - 960) * 0.6, ss(5.6, 6.3, t))
    cam = (z, fx * z + 20 * math.sin(t), fy * z - 20 * lt)
    img = back_layer(dark, t, cam, 0.7)
    base = MAP_STATIC.copy()
    l = L(); l.im = base; l.d = ImageDraw.Draw(base)
    # route drawing progress
    prog = eo((t - 3.8) / 1.5)
    n = int(len(RP) * prog)
    if n > 2:
        pts = [tuple(p) for p in RP[:n]]
        # dashed
        for i in range(0, n - 1, 6):
            seg = pts[i:min(i + 4, n)]
            if len(seg) > 1: l.line(seg, GOLD + (255,), 6)
        p, ang = route_at(prog)
        ax, ay = p
        l.poly([(ax + 20 * math.cos(ang), ay + 20 * math.sin(ang)), (ax + 12 * math.cos(ang + 2.4), ay + 12 * math.sin(ang + 2.4)),
                (ax + 12 * math.cos(ang - 2.4), ay + 12 * math.sin(ang - 2.4))], fill=GOLD + (255,))
    glow = ss(5.6, 5.9, t)
    draw_bab(l, glow)
    bx, by = BAB
    lab = L()
    bsc = 1 + 0.25 * eob((t - 5.66) / 0.4) * (t > 5.66) - 0.0
    lab.text((bx - 20, by + 50), 'BABILONIA', 'cinzel', 32 * bsc, 900, mix(NAVY, GOLD, glow) + (255,), spacing=2)
    layers = [base]
    if glow > 0:
        gl = L(); gl.ell(bx, by - 10, 120, 120, fill=GOLDB + (int(150 * glow),))
        layers.append(gl.im.filter(ImageFilter.GaussianBlur(40 * S)))
    layers.append(lab.im)
    # captives walking
    if t > 4.5:
        cl_ = L()
        a = ss(4.5, 4.9, t)
        for k in range(6):
            s = 0.25 + 0.05 * k + 0.045 * (t - 4.5)
            p, _ = route_at(s)
            walker(cl_, p[0] + (k % 2) * 10, p[1] + 6, t * 9 + k * 1.3, 1.25, NAVY + (255,), k % 2 == 0)
        layers.append(opac(cl_.im, a))
    # map entrance (scale in)
    mid = compose_mid(layers, cam)
    ent = eo((t - t0 + 0.1) / 0.45)
    if ent < 1:
        mid = opac(mid, ent)
    img = paste_rgba(img, mid)
    add_glow_points(img, dust_pts(t, cam, 0.8), (200, 160, 80))
    return img

# ---------------- SCENE 3: verse scroll ----------------
VERSE = '«Cuando en Babilonia se cumplan los setenta años, yo os visitaré…»'
def layout_verse(fsz=74):
    f = F('corm', fsz * S, 600)
    words = VERSE.split(' ')
    lines = []; cur = []; maxw = 700
    for w_ in words:
        test = ' '.join(cur + [w_])
        if f.getlength(test) / S > maxw and cur: lines.append(cur); cur = [w_]
        else: cur.append(w_)
    lines.append(cur)
    out = []; y = 830; lh = fsz * 1.22
    for ln in lines:
        lw = f.getlength(' '.join(ln)) / S; x = 540 - lw / 2
        for w_ in ln:
            ww = f.getlength(w_) / S
            out.append((w_, x, y, ww)); x += ww + f.getlength(' ') / S
        y += lh
    return out, y
VL, VEND = layout_verse()

def scene3(t, t0=6.40):
    lt = t - t0; dark = False
    z = 1.02 + 0.035 * lt + 0.06 * ss(10.08, 10.4, t)
    sh = 16 * math.exp(-(t - 10.08) * 8) if t >= 10.08 else 0
    cam = (z, -25 * math.sin(lt * 0.5) + sh * math.sin(t * 80), 40 - 18 * lt + sh * math.cos(t * 70))
    img = back_layer(dark, t, cam, 1.0)
    l = L()
    un = eo((t - t0 + 0.05) / 0.6)
    hh = lerp(30, 470, un)
    cy = 1010
    l.rrect(130, cy - hh, 950, cy + hh, 14, fill=(243, 234, 214, 255), outline=GOLD + (255,), w=3)
    l.rrect(150, cy - hh + 18, 930, cy + hh - 18, 10, outline=GOLD + (110,), w=2)
    for yv in (cy - hh, cy + hh):
        l.rrect(100, yv - 22, 980, yv + 22, 22, fill=(226, 208, 170, 255), outline=GOLD + (255,), w=3)
        l.ell(100, yv, 14, 22, fill=GOLD + (255,)); l.ell(980, yv, 14, 22, fill=GOLD + (255,))
    layers = [l.im]
    lv = L()
    dim = 1 - 0.93 * ss(10.08, 10.3, t)
    # words appear 6.9 -> 8.5
    for i, (w_, x, y, ww) in enumerate(VL):
        ts = 6.95 + i * 0.13
        a = ss(ts, ts + 0.25, t) * dim
        if a <= 0: continue
        key = w_.startswith('setenta') or w_.startswith('años') or w_.startswith('Babilonia')
        col = (GOLD if key else NAVY) + (int(255 * a),)
        lv.text((x, y - 8 * (1 - ss(ts, ts + 0.3, t))), w_, 'corm', 74, 700 if key else 600, col, anchor='lm')
    # underline setenta años
    u = ss(8.6, 9.3, t) * dim
    if u > 0:
        ws = [v for v in VL if v[0].startswith('setenta') or v[0].startswith('años')]
        x0 = ws[0][1]; x1 = ws[-1][1] + ws[-1][3]; yv = ws[0][2] + 38
        if ws[-1][2] != ws[0][2]:
            lv.line([(x0, yv), (x0 + (ws[0][3]) * u, yv)], GOLD + (int(255 * dim),), 5)
            lv.line([(ws[-1][1], ws[-1][2] + 38), (ws[-1][1] + ws[-1][3] * u, ws[-1][2] + 38)], GOLD + (int(255 * dim),), 5)
        else:
            lv.line([(x0, yv), (lerp(x0, x1, u), yv)], GOLD + (int(255 * dim),), 5)
    ca = ss(8.2, 8.6, t) * dim
    if ca > 0:
        lv.text((540, VEND + 40), 'JEREMÍAS 29:10 (RVR1960)', 'cinzel', 34, 800, GOLD + (int(255 * ca),), spacing=2)
    layers.append(lv.im)
    # 70 AÑOS
    if t >= 10.08:
        k = (t - 10.08) / 0.32
        sc = lerp(1.7, 1.0, eob(k)) if k < 1 else 1.0 + 0.02 * (t - 10.4)
        l7 = L()
        l7.text((540, 960), '70', 'cinzel', 360 * sc, 900, GOLD + (int(255 * cl(k * 2)),))
        l7.text((540, 1210), 'AÑOS', 'cinzel', 150 * sc, 900, GOLD + (int(255 * cl(k * 2)),), spacing=14)
        ring = L(); rr = 120 + 900 * eo((t - 10.08) / 0.7); ra = max(0, 1 - (t - 10.08) / 0.7)
        ring.ell(540, 1040, rr, rr, outline=GOLDB + (int(200 * ra),), w=6)
        layers += [ring.im, glow_layer(l7, 22, 1.2, GOLDB), l7.im]
    mid = compose_mid(layers, cam)
    img = paste_rgba(img, mid)
    if t >= 10.08:
        dt = t - 10.08; r = random.Random(9); pts = []
        for _ in range(160):
            a = r.uniform(0, 6.28); v = r.uniform(200, 900); d = (1 - math.exp(-dt * 3)) / 3
            pts.append((540 + math.cos(a) * v * d, 1040 + math.sin(a) * v * d, r.uniform(1, 3.5), max(0, 1 - dt / 1.2)))
        add_glow_points(img, pts, GOLD)
    add_glow_points(img, dust_pts(t, cam, 0.8), (200, 160, 80))
    return img

# ---------------- SCENE 4: the turn ----------------
def light_cone(img, t, amt):
    if amt <= 0: return img
    cone = CONE
    flick = 0.9 + 0.1 * math.sin(t * 2.1)
    return img + (np.array(GOLDB, np.float32) - img * 0.3) * cone * amt * flick
def make_cone():
    lay = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lay)
    d.polygon([(470, -50), (610, -50), (1000, 1500), (80, 1500)], fill=150)
    d.polygon([(510, -50), (570, -50), (760, 1500), (320, 1500)], fill=230)
    lay = lay.filter(ImageFilter.GaussianBlur(70))
    a = np.asarray(lay, np.float32) / 255.
    fade = np.clip(1 - yy / 1700, 0, 1) ** 1.3
    return (a * fade * 0.55)[..., None]
CONE = make_cone()

def scene4(t, t0=11.62):
    lt = t - t0; dark = True
    z = 1.0 + 0.03 * lt
    cam = (z, 22 * math.sin(lt * 0.6), -30 + 14 * lt)
    light = ss(14.45, 15.2, t) * (1 + 0.4 * ss(16.2, 17.5, t))
    img = back_layer(dark, t, cam, 0.5 + 0.6 * ss(14.45, 15.2, t))
    img = light_cone(img, t, light * 0.9)
    layers = []
    if t < 14.6:
        l = L()
        a0 = ss(11.72, 11.95, t)
        l.text((540, 760), 'NO ES', 'cinzel', 44, 800, GREYGOLD_D + (int(255 * a0),), spacing=10)
        q1 = ss(12.24, 12.5, t); q2 = ss(13.14, 13.4, t)
        strike = ss(13.3, 14.05, t)
        out = ss(14.3, 14.55, t)
        l.text((540, 920 - 12 * (1 - q1)), '«Dios cumplirá', 'cormi', 104, 500, WHITE + (int(255 * q1 * (1 - out)),))
        c2 = mix(WHITE, (150, 150, 160), strike)
        l.text((540, 1060 - 12 * (1 - q2)), 'mis planes este año»', 'cormi', 104, 500, c2 + (int(255 * q2 * (1 - out)),))
        if strike > 0:
            wq = l.tlen('mis planes este año»', 'cormi', 104, 500)
            x0 = 540 - wq / 2 - 20; x1 = 540 + wq / 2 + 20
            pts = [(lerp(x0, x1, u), 1068 + 6 * math.sin(u * 9)) for u in np.linspace(0, strike, 24)]
            if len(pts) > 1: l.line(pts, GOLDB + (int(255 * (1 - out)),), 10)
        layers += [l.im]
    else:
        l = L()
        f1 = ss(14.92, 15.25, t)
        ws = ['Dios', 'es', 'fiel']; tsx = [14.92, 15.44, 15.68]
        fsz = 120
        total = l.tlen('Dios es fiel', 'corm', fsz, 300); x = 540 - total / 2
        for w_, ts in zip(ws, tsx):
            a = ss(ts, ts + 0.25, t)
            col = (GOLDB if w_ == 'fiel' else WHITE) + (int(255 * a),)
            l.text((x, 820 - 14 * (1 - a)), w_, 'corm', fsz, 300 if w_ != 'fiel' else 500, col, anchor='lm')
            x += l.tlen(w_ + ' ', 'corm', fsz, 300)
        lg = L()
        l2 = [('aunque la espera', 16.14), ('sea larga', 17.04)]
        for i, (s_, ts) in enumerate(l2):
            k = (t - ts) / 0.3
            if k <= 0: continue
            sc = lerp(1.3, 1, eob(k)) if k < 1 else 1
            lg.text((540, 1010 + i * 120), s_.upper(), 'cinzel', 76 * sc, 900, GOLDB + (int(255 * cl(k * 2)),))
        layers += [l.im, glow_layer(lg, 14, 1.3), lg.im]
    mid = compose_mid([Image.new('RGBA', (W * S, H * S))] + layers, cam)
    img = paste_rgba(img, mid)
    if 14.35 < t < 14.75:
        img = img + (255 - img) * 0.45 * (1 - abs(t - 14.5) / 0.2) * (abs(t - 14.5) < 0.2)
    add_glow_points(img, dust_pts(t, cam, 1.1), GOLDB)
    return img

# ---------------- SCENE 5: question ----------------
def scene5(t, t0=18.1):
    lt = t - t0; dark = True
    z = 1.0 + 0.05 * lt
    cam = (z, 15 * math.sin(lt), 30 - 20 * lt)
    img = back_layer(dark, t, cam, 0.8)
    img = light_cone(img, t, 0.5)
    l = L()
    words = [('¿Qué', 18.3, WHITE), ('promesa', 18.42, GOLDB), ('sigues', 18.84, WHITE), ('esperando?', 19.18, GOLDB)]
    for i, (w_, ts, col) in enumerate(words):
        k = (t - ts) / 0.25
        if k <= 0: continue
        sc = lerp(1.5, 1, eob(k)) if k < 1 else 1
        l.text((540, 700 + i * 175), w_, 'mont', 140 * sc, 900, col + (int(255 * cl(k * 2)),))
    mid = compose_mid([Image.new('RGBA', (W * S, H * S)), glow_layer(l, 12, 0.9), l.im], cam)
    img = paste_rgba(img, mid)
    add_glow_points(img, dust_pts(t, cam, 1.2), GOLDB)
    return img

# ---------------- SCENE 6: signature ----------------
def draw_book(l, cx, cy, a, sc=1.0):
    c = NAVY + (int(255 * a),); g = GOLD + (int(255 * a),)
    w_, h_ = 150 * sc, 95 * sc
    l.line([(cx, cy - h_ + 12), (cx, cy + h_ - 6)], c, 4)
    for d in (1, -1):
        l.line([(cx, cy - h_ + 12), (cx + d * w_ * 0.5, cy - h_), (cx + d * w_, cy - h_ + 10), (cx + d * w_, cy + h_ - 10),
                (cx + d * w_ * 0.5, cy + h_ - 20), (cx, cy + h_ - 6)], c, 4)
        for k in range(3):
            yv = cy - h_ * 0.45 + k * h_ * 0.38
            l.line([(cx + d * 25 * sc, yv + 8), (cx + d * w_ * 0.5, yv - 4), (cx + d * (w_ - 25 * sc), yv + 4)], g, 3)
    l.poly([(cx + 60 * sc, cy - h_ - 2), (cx + 84 * sc, cy - h_ - 2), (cx + 84 * sc, cy - h_ + 55 * sc), (cx + 72 * sc, cy - h_ + 42 * sc), (cx + 60 * sc, cy - h_ + 55 * sc)], fill=g)

def scene6(t, t0=20.0):
    lt = t - t0; dark = False
    z = 1.0 + 0.025 * lt + 0.04 * ss(23.56, 24.3, t)
    cam = (z, 18 * math.sin(lt * 0.7), 30 - 12 * lt)
    img = back_layer(dark, t, cam, 0.9)
    l = L()
    draw_book(l, 540, 620, ss(20.0, 20.4, t), 1.0)
    # line 1
    a = ss(20.16, 20.45, t)
    l.text((540, 830), 'Sígueme en', 'mont', 46, 700, NAVY + (int(255 * a),))
    b = ss(20.7, 21.0, t)
    l.text((540, 925 - 10 * (1 - b)), 'Versículo y Contexto', 'corm', 96, 700, NAVY + (int(255 * b),))
    lt2 = L()
    if b > 0:
        wv = l.tlen('Versículo y Contexto', 'corm', 96, 700)
        l.line([(540 - wv / 2 * b, 990), (540 + wv / 2 * b, 990)], GOLD + (255,), 3)
    # line 2
    seq = [('Porque', 22.0), ('un', 22.18), ('versículo', 22.36), ('sin', 22.8), ('contexto…', 23.0)]
    full = 'Porque un versículo sin contexto…'
    tot = l.tlen(full, 'cormi', 66, 500); x = 540 - tot / 2
    for w_, ts in seq:
        a_ = ss(ts, ts + 0.22, t)
        if a_ > 0: l.text((x, 1130 - 8 * (1 - a_)), w_, 'cormi', 66, 500, NAVY + (int(255 * a_),), anchor='lm')
        x += l.tlen(w_ + ' ', 'cormi', 66, 500)
    seq2 = [('es solo', 23.56, NAVY), ('media historia.', 24.36, GOLD)]
    for i, (s_, ts, col) in enumerate(seq2):
        k = (t - ts) / 0.3
        if k <= 0: continue
        sc = lerp(1.35, 1, eob(k)) if k < 1 else 1
        tgt = lt2 if col == GOLD else l
        tgt.text((540, 1260 + i * 115), s_.upper(), 'cinzel', (70 if i == 0 else 92) * sc, 900, col + (int(255 * cl(k * 2)),))
    mid = compose_mid([l.im, glow_layer(lt2, 12, 1.0, GOLDB), lt2.im], cam)
    img = paste_rgba(img, mid)
    add_glow_points(img, dust_pts(t, cam, 0.8), (200, 160, 80))
    return img

# ---------------- transitions & HUD ----------------
SCENES = [(0.0, 3.66, scene1, True), (3.66, 6.40, scene2, False), (6.40, 11.62, scene3, False),
          (11.62, 18.10, scene4, True), (18.10, 20.0, scene5, True), (20.0, 99, scene6, False)]
TRANS = {1: ('fade', 0.24), 2: ('page', 0.36), 3: ('fade', 0.3), 4: ('fade', 0.24), 5: ('page', 0.4)}

def page_turn(A, B, p):
    p = eo(p) if p < 1 else 1
    bx = int(W * (1 - p))
    out = A.copy()
    out[:, bx:] = B[:, bx:]
    # shadow on old page left of edge
    sw = 90
    x0 = max(0, bx - sw)
    if bx > 0:
        g = np.linspace(1, 0.55, bx - x0, dtype=np.float32)[None, :, None]
        out[:, x0:bx] = out[:, x0:bx] * g
    # curled back strip
    cw = int(70 * math.sin(math.pi * p))
    if cw > 2 and bx + cw < W:
        strip = np.linspace(0.85, 1.0, cw, dtype=np.float32)[None, :, None]
        out[:, bx:bx + cw] = np.array((236, 226, 204), np.float32) * strip
    return out

def scene_at(t):
    for i, (a, b, fn, dk) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def render_scene(i, t): return SCENES[i][2](t)

def is_dark(t):
    i = scene_at(t)
    if i in TRANS:
        typ, d = TRANS[i]
        if t < SCENES[i][0] + d / 2: return SCENES[i - 1][3]
    return SCENES[i][3]

CORNERS = [
    (0.0, ['JEREMÍAS 29\nCARTA\nAL EXILIO', 'VERSÍCULO\nY\nCONTEXTO', 'JUDÁ\nSIGLO VI\nA.C.', 'REINA-VALERA\n1960\nRVR']),
    (3.66, ['BABILONIA\nSIGLO VI\nA.C.', 'JERUSALÉN\nHACIA\nBABILONIA', 'RUTA DEL\nEXILIO\nCAUTIVOS', 'JEREMÍAS 29\nCARTA\nAL EXILIO']),
    (6.40, ['JEREMÍAS\n29:10\nRVR1960', 'LA PROMESA\nTIENE\nFECHA', 'SETENTA\nAÑOS\nDE ESPERA', 'CARTA\nA LOS\nDESTERRADOS']),
    (11.62, ['EL GIRO\nLEER EN\nCONTEXTO', 'PROMESA\nPARA UN\nPUEBLO', 'DIOS\nES\nFIEL', 'LA ESPERA\nPUEDE SER\nLARGA']),
    (18.10, ['TU TURNO\nUNA\nPREGUNTA', 'COMENTA\nTU\nPROMESA', 'ESPERAR\nCON\nFE', 'JEREMÍAS\n29:10-11\nRVR1960']),
    (20.0, ['VERSÍCULO\nY\nCONTEXTO', 'SÍGUEME\nPARA\nMÁS', 'VIDEO\nCOMPLETO\nEN MI PERFIL', 'MEDIA\nHISTORIA\nNO BASTA'])]

def hud(base_rgb, t):
    im = Image.fromarray(np.clip(base_rgb, 0, 255).astype(np.uint8))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    dark = is_dark(t)
    # corners
    ci = max(i for i, (ts, _) in enumerate(CORNERS) if t >= ts)
    ts = CORNERS[ci][0]
    ca = ss(ts, ts + 0.3, t) if ci > 0 else 1.0
    col = (GREYGOLD_D if dark else GREYGOLD_L) + (int(220 * ca),)
    f = F('cinzel', 21, 700); m = 54
    for k, txt in enumerate(CORNERS[ci][1]):
        lines = txt.split('\n')
        right = k in (1, 3); bottom = k in (2, 3)
        y0 = 70 if not bottom else H - 70 - 3 * 27
        for j, ln in enumerate(lines):
            if right: d.text((W - m, y0 + j * 27), ln, font=f, fill=col, anchor='ra')
            else: d.text((m, y0 + j * 27), ln, font=f, fill=col, anchor='la')
        # bracket
        bx = m - 20 if not right else W - m + 20; by = y0 - 14 if not bottom else y0 + 3 * 27 + 4
        dx_ = 26 if not right else -26; dy_ = 26 if not bottom else -26
        d.line([(bx, by + dy_), (bx, by), (bx + dx_, by)], fill=col, width=2)
    # subtitles
    if t < 18.0:
        for (a, b, ids) in CHUNKS:
            if a - 0.02 <= t < b:
                words = [WT[i] for i in ids if WT[i][2]]
                fsz = 66
                fnt = F('mont', fsz, 900)
                sp = fnt.getlength(' ')
                tw = sum(fnt.getlength(w[2]) for w in words) + sp * (len(words) - 1)
                if tw > 980:
                    fsz = int(fsz * 980 / tw); fnt = F('mont', fsz, 900); sp = fnt.getlength(' ')
                    tw = sum(fnt.getlength(w[2]) for w in words) + sp * (len(words) - 1)
                x = W / 2 - tw / 2; y = 330
                out_a = 1 - ss(b - 0.08, b, t) if b - t < 0.08 else 1
                for (ws, we, w_) in words:
                    k = (t - ws + 0.04) / 0.16 if ws > 0 else 1.0
                    if k <= 0: x += fnt.getlength(w_) + sp; continue
                    a_ = cl(k) * out_a
                    key = w_ in KEYS
                    if dark: c = (GOLDB if key else WHITE)
                    else: c = (GOLD if key else NAVY)
                    yo = 10 * (1 - eo(k))
                    shadow = (0, 0, 0, int(150 * a_)) if dark else (255, 252, 244, int(200 * a_))
                    d.text((x + 3, y + yo + 4), w_, font=fnt, fill=shadow, anchor='lm')
                    d.text((x, y + yo), w_, font=fnt, fill=c + (int(255 * a_),), anchor='lm')
                    x += fnt.getlength(w_) + sp
                break
    # footer
    if 3.0 <= t <= 25.4:
        fa = ss(3.0, 3.3, t) * (1 - ss(25.33, 25.45, t))
        fnt = F('mont', 30, 700)
        txt = 'Video completo en mi perfil'
        tw = fnt.getlength(txt)
        x0 = W / 2 - tw / 2 - 30; x1 = W / 2 + tw / 2 + 30; yc = 1700
        d.rounded_rectangle([x0, yc - 30, x1, yc + 30], 30, fill=NAVY + (int(185 * fa),), outline=GOLDB + (int(200 * fa),), width=2)
        d.text((W / 2, yc), txt, font=fnt, fill=CREAM + (int(255 * fa),), anchor='mm')
    im = Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')
    return np.asarray(im, np.float32)

def frame(fi):
    t = fi / FPS
    i = scene_at(t)
    img = render_scene(i, t)
    if i in TRANS:
        typ, d = TRANS[i]
        a = SCENES[i][0]
        if t < a + d / 2 and i > 0:
            # blend from previous scene (previous continues rendering)
            p = (t - (a - d / 2)) / d
            prev = render_scene(i - 1, t)
            img = page_turn(prev, img, p) if typ == 'page' else prev * (1 - ss(0, 1, p)) + img * ss(0, 1, p)
    nxt = i + 1
    if nxt in TRANS:
        typ, d = TRANS[nxt]
        a = SCENES[nxt][0]
        if t >= a - d / 2:
            p = (t - (a - d / 2)) / d
            nx = render_scene(nxt, t)
            img = page_turn(img, nx, p) if typ == 'page' else img * (1 - ss(0, 1, p)) + nx * ss(0, 1, p)
    img = hud(img, t)
    img = img * VIG + GRAIN[fi % 6]
    # fade-in first frames from slight black? (frame 1 must show hook) -> no fade
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()

if __name__ == '__main__':
    import multiprocessing as mp
    mode = sys.argv[1]
    if mode == 'stills':
        for t in [float(x) for x in sys.argv[2:]]:
            fi = int(round(t * FPS))
            Image.frombytes('RGB', (W, H), frame(fi)).save(f'still_{t:05.2f}.png')
    else:
        out = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        with mp.Pool(4) as pool:
            for k, b in enumerate(pool.imap(frame, range(NFR), chunksize=2)):
                p.stdin.write(b)
                if k % 48 == 0: print(k, flush=True)
        p.stdin.close(); p.wait()
