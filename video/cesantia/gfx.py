"""Motor 2D: skia por CPU. Estilo, texto, fondo, marco y subtítulos."""
import math, os, numpy as np, skia
from timing import *
from PIL import Image
Wd, Ht = 1080, 1920
FD = os.environ.get("FONTS", "/tmp/claude-0/s/886543919834/scratchpad/fonts")
NAVY, GOLD, SILVER, WHITE = 0xFF0B1F3A, 0xFFC9A227, 0xFFC0C0C0, 0xFFFFFFFF
def rgb(h, a=1.): return skia.Color((h >> 16) & 255, (h >> 8) & 255, h & 255, int(255 * max(0, min(1, a))))
TF = {k: skia.Typeface.MakeFromFile(f"{FD}/{v}.ttf") for k, v in dict(
    M9="montserrat-latin-900-normal", M8="montserrat-latin-800-normal", M7="montserrat-latin-700-normal", M6="montserrat-latin-600-normal",
    P9="playfair-display-latin-900-normal", P8="playfair-display-latin-800-normal", P7="playfair-display-latin-700-normal", PI="playfair-display-latin-800-italic").items()}
_f = {}
def font(k, s):
    s = round(s, 1)
    if (k, s) not in _f:
        f = skia.Font(TF[k], s); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); f.setHinting(skia.FontHinting.kNone); _f[k, s] = f
    return _f[k, s]
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
lerp = lambda a, b, p: a + (b - a) * p
def prog(t, a, d): return clamp((t - a) / d)
def eo(p): return 1 - (1 - p) ** 3
def eo5(p): return 1 - (1 - p) ** 5
def eio(p): return 4*p**3 if p < .5 else 1 - (-2*p + 2) ** 3 / 2
def back(p, s=1.6): return 1 + (s + 1) * (p - 1) ** 3 + s * (p - 1) ** 2
def ein(p): return p ** 3
GOLDS = [0xFFF7E7A1, 0xFFE0BE4A, 0xFFC9A227, 0xFF9A7714, 0xFFE3C458]
SILVERS = [0xFFFFFFFF, 0xFFDDE0E4, 0xFFC0C0C0, 0xFF8B9099, 0xFFD9DCE0]
POS = [0, .3, .52, .78, 1]
def grad(x0, y0, x1, y1, cols, pos=None): return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], cols, pos)
def P(color=None, a=1., shader=None, stroke=0, blur=0, dash=None, cap=False):
    p = skia.Paint(AntiAlias=True)
    if color is not None: p.setColor(rgb(color, a))
    if shader is not None: p.setShader(shader); p.setAlphaf(clamp(a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
    if cap: p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if dash: p.setPathEffect(skia.DashPathEffect.Make(dash, 0))
    return p
def tw(s, k, sz, ls=0): return font(k, sz).measureText(s) + ls * (len(s) - 1)
def text(c, s, x, y, k, sz, color=WHITE, a=1., align="c", ls=0, shader=None, shadow=0., stroke=None):
    """y = línea base. shader: 'gold' | 'silver'"""
    f = font(k, sz); w = tw(s, k, sz, ls)
    x = x - w / 2 if align == "c" else x - w if align == "r" else x
    if shader == "gold": pt = P(shader=grad(0, y - sz*.78, 0, y + sz*.12, GOLDS, POS), a=a)
    elif shader == "silver": pt = P(shader=grad(0, y - sz*.78, 0, y + sz*.12, SILVERS, POS), a=a)
    else: pt = P(color, a)
    def go(dx, dy, paint):
        if not ls: c.drawString(s, x + dx, y + dy, f, paint); return
        xx = x
        for ch in s: c.drawString(ch, xx + dx, y + dy, f, paint); xx += f.measureText(ch) + ls
    if shadow: go(0, sz * .05, P(0xFF000814, a * shadow, blur=max(2, sz * .09)))
    if stroke:
        q = P(stroke[0], a * .95, stroke=stroke[1]); q.setStrokeJoin(skia.Paint.kRound_Join); go(0, 0, q)
    go(0, 0, pt); return w
R = skia.Rect.MakeXYWH
def rr(c, x, y, w, h, r, p): c.drawRoundRect(R(x, y, w, h), r, r, p)
def shadow_rr(c, x, y, w, h, r, a=.55, blur=22, dy=16): rr(c, x, y + dy, w, h, r, P(0xFF00060F, a, blur=blur))
class xf:
    """with xf(c, x, y, escala, rot): dibuja alrededor de (0,0)"""
    def __init__(s, c, x=0, y=0, sc=1., rot=0., sy=None, a=1.): s.c, s.v, s.a = c, (x, y, sc, rot, sy), a
    def __enter__(s):
        x, y, sc, rot, sy = s.v
        if s.a < .995: s.c.saveLayerAlpha(None, int(255 * clamp(s.a)))
        else: s.c.save()
        s.c.translate(x, y); s.c.rotate(rot); s.c.scale(sc, sy if sy is not None else sc)
    def __exit__(s, *_): s.c.restore()
def plate(c, x, y, w, h, a=1., edge="gold", fill=0xFF0A1A31, r=14):
    """placa informativa centrada en (x,y)"""
    shadow_rr(c, x - w/2, y - h/2, w, h, r, .5*a, 16, 10)
    rr(c, x - w/2, y - h/2, w, h, r, P(shader=grad(0, y-h/2, 0, y+h/2, [0xFF17365F, fill]), a=.97*a))
    rr(c, x - w/2, y - h/2, w, h, r, P(shader=grad(x-w/2, y-h/2, x+w/2, y+h/2, GOLDS if edge == "gold" else SILVERS, POS), a=a, stroke=3.5))

# ---------- fondo ----------
def make_bg():
    rng = np.random.default_rng(3); w, h = 1300, 2300; acc = np.zeros((h, w), np.float32)
    for n, amp in ((5, 1.), (11, .6), (26, .35), (70, .16)):
        im = Image.fromarray(rng.random((int(n * 1.8), n)).astype(np.float32)).resize((w, h), Image.BICUBIC); acc += amp * (np.asarray(im) - .5)
    fib = np.asarray(Image.fromarray(rng.random((h // 2, 40)).astype(np.float32)).resize((w, h), Image.BICUBIC)) - .5   # fibra de papel sutil
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot((x - w/2) / 760, (y - h*.46) / 1150)
    lum = 1.32 - .72 * np.clip(d, 0, 1.3) + .30 * acc + .05 * fib + .035 * rng.standard_normal((h, w))
    out = np.zeros((h, w, 4), np.uint8); out[..., 3] = 255
    for i, v in enumerate((0x0B, 0x1F, 0x3A)): out[..., i] = np.clip(v * lum + (lum > 1) * (lum - 1) * 14, 0, 255)
    return skia.Image.fromarray(out, colorType=skia.kRGBA_8888_ColorType)
_c = f"{WORK}/bg.npy"
BG = None
LOGO = None
def assets():
    global BG, LOGO
    BG = make_bg()
    im = Image.open(f"{WORK}/logo_frame.png").convert("RGBA"); LOGO = skia.Image.fromarray(np.asarray(im).copy(), colorType=skia.kRGBA_8888_ColorType)
SMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())
SMPM = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
VIG = skia.GradientShader.MakeRadial(skia.Point(540, 930), 1180, [rgb(0, 0), rgb(0, 0), rgb(0x00040C, .78)], [0, .48, 1])
_r = np.random.default_rng(11); DUST = [(_r.random()*1080, _r.random()*1920, .6+_r.random()*2.2, _r.random()*6.28, .3+_r.random()) for _ in range(46)]
def background(c, t):
    z = 1.0 + .045 * math.sin(t * .16) ; px, py = 45 * math.sin(t * .13), 55 * math.sin(t * .10 + 1)
    with xf(c, 540 + px, 960 + py, z + .02): c.drawImage(BG, -650, -1150, SMPM)
    for k in range(3):                                      # haces de luz lentos
        x = ((t * (26 + 9*k) + k * 520) % 1900) - 400; w = 120 + 70*k
        pa = skia.Path(); pa.moveTo(x + 420, -20); pa.lineTo(x + 420 + w, -20); pa.lineTo(x - 420 + w, 1940); pa.lineTo(x - 420, 1940); pa.close()
        c.drawPath(pa, P(0xFF7FA6DA, .035, blur=30))
    for x, y, r, ph, sp in DUST:
        yy = (y - t * 14 * sp) % 1960 - 20; xx = x + 22 * math.sin(t * .5 * sp + ph)
        c.drawCircle(xx, yy, r, P(0xFFE8CC6A, .16 + .22 * math.sin(t * 1.3 * sp + ph) ** 2))
CX, CY, RR = 540, 1020, 440
def ring(c, t, x=CX, y=CY, r=RR, fill=.55, a=1.):
    c.drawCircle(x, y + 14, r, P(0xFF00040C, .5*a, blur=34))
    c.drawCircle(x, y, r, P(shader=skia.GradientShader.MakeRadial(skia.Point(x, y - r*.2), r*1.15, [0xFF16365F, 0xFF0A1B33, 0xFF050E1C]), a=fill*a))
    m = skia.Matrix(); m.setRotate(t * 24, x, y)
    sil = skia.GradientShader.MakeSweep(x, y, [0xFFF4F5F7, 0xFF8A9099, 0xFFC0C0C0, 0xFFFFFFFF, 0xFF747A84, 0xFFC0C0C0, 0xFFF4F5F7], [0, .16, .34, .5, .68, .84, 1], skia.TileMode.kClamp, 0, 360, 0, m)
    c.drawCircle(x, y, r, P(shader=sil, stroke=15, a=a)); c.drawCircle(x, y, r + 8, P(0xFF2A3038, .7*a, stroke=1.5)); c.drawCircle(x, y, r - 8, P(0xFF10151C, .8*a, stroke=2))
    c.drawCircle(x, y, r - 20, P(GOLD, .55*a, stroke=2))
def header(c, t, a=1.):
    if a <= 0: return
    y, r = 186, 64
    for sgn, s in ((-1, "SANDOVAL"), (1, "LEGAL")):
        w = tw(s, "P8", 34, 5); x0 = 540 + sgn * (r + 26); x = x0 if sgn > 0 else x0 - w
        text(c, s, x, y + 12, "P8", 34, align="l", ls=5, shader="gold", a=a, shadow=.6)
        xa, xb = x0 + sgn * (w + 22), 540 + sgn * 420
        c.drawLine(xa, y, xb, y, P(shader=grad(xa, 0, xb, 0, [rgb(SILVER, .95), rgb(SILVER, 0)]), stroke=3, a=a))
        q = (t * .45 + (sgn > 0) * .5) % 1.6
        if q < 1: c.drawCircle(lerp(xa, xb, q), y, 4, P(WHITE, .8 * math.sin(q*math.pi) * a, blur=3))
    c.drawCircle(540, y + 6, r, P(0xFF00040C, .6*a, blur=12)); c.save()
    pa = skia.Path(); pa.addCircle(540, y, r); c.clipPath(pa, skia.ClipOp.kIntersect, True)
    k = r / 441.; c.translate(540, y); c.scale(k, k); c.drawImage(LOGO, -540, -LOGO_Y, SMPM, P(WHITE, a)); c.restore()
    c.drawCircle(540, y, r, P(shader=grad(480, y-r, 600, y+r, SILVERS, POS), stroke=5, a=a))
    q = (t % 5) / .8
    if q < 1:
        c.save(); c.clipPath(pa, skia.ClipOp.kIntersect, True); x = lerp(440, 640, q)
        c.drawLine(x + 30, y - 80, x - 30, y + 80, P(WHITE, .35*a, stroke=22, blur=9)); c.restore()
LOGO_Y = 800
def corners(c, t, a=1.):                                    # marco informativo: esquinas plateadas dentro de la zona segura
    L, Rr, Tt, B = 62, 1018, 104, 1500; n = 70 + 10 * math.sin(t * 1.4)
    for x, y, sx, sy in ((L, Tt, 1, 1), (Rr, Tt, -1, 1), (L, B, 1, -1), (Rr, B, -1, -1)):
        pa = skia.Path(); pa.moveTo(x + sx*n, y); pa.lineTo(x, y); pa.lineTo(x, y + sy*n)
        c.drawPath(pa, P(SILVER, .75*a, stroke=4)); c.drawCircle(x + sx*14, y + sy*14, 4, P(GOLD, a))
SUBS = []
def build_subs():
    for i, ch in enumerate(CH):
        a = ch[0]["s"] - .04; nx = CH[i+1][0]["s"] - .04 if i + 1 < len(CH) else ch[-1]["e"] + .3
        b = min(nx, ch[-1]["e"] + .55)
        sz = 86; lines = [ch]; sp = .27
        wid = lambda l: sum(tw(w["w"], "M9", sz) for w in l) + sz*sp*(len(l) - 1)
        if wid(ch) > 850:
            k = min(range(1, len(ch)), key=lambda k: max(wid(ch[:k]), wid(ch[k:]))); lines = [ch[:k], ch[k:]]
        while max(map(wid, lines)) > 850: sz -= 2
        SUBS.append((a, b, sz, [(l, wid(l)) for l in lines]))
def subtitles(c, t):
    for a, b, sz, lines in SUBS:
        if not a <= t < b: continue
        y = 392 + sz*.36 - (len(lines) - 1) * sz * .54
        for l, w in lines:
            x = 540 - w / 2
            for d in l:
                ww = tw(d["w"], "M9", sz); p = prog(t, d["s"] - .05, .13)
                if p > 0:
                    nxt = min([q["s"] for li, _ in lines for q in li if q["s"] > d["s"]], default=1e9)
                    act = t < nxt - .05
                    with xf(c, x + ww/2, y - sz*.35 + 14*(1 - eo(p)), lerp(.72, 1, back(p)), a=eo(p)):
                        text(c, d["w"], 0, sz*.35, "M9", sz, WHITE, shader="gold" if act else None, shadow=.9, stroke=(0xFF040D1B, sz*.13))
                x += ww + sz * .27
            y += sz * 1.08
def shake(t, hits):
    x = y = 0
    for h, amp in hits:
        d = t - h
        if 0 <= d < .5: k = amp * math.exp(-d * 9); x += k * math.sin(d * 95); y += k * math.cos(d * 78)
    return x, y
def shock(c, t, h, x, y, r0, r1, d=.6, col=GOLD, w=14):
    p = prog(t, h, d)
    if 0 < p < 1: c.drawCircle(x, y, lerp(r0, r1, eo(p)), P(col, .8 * (1-p), stroke=w * (1-p) + 1, blur=2))
def debris(c, t, h, x, y, n, seed, spread=420, w=0, col=(SILVER, GOLD), up=1., size=5, d=.8):
    p = t - h
    if not 0 <= p < d: return
    r = np.random.default_rng(seed)
    for i in range(n):
        vx, vy = r.normal(0, spread), -abs(r.normal(0, spread*.8)) * up; xx = x + (r.random()-.5)*w; s = size*(.4 + r.random())
        c.drawCircle(xx + vx*p, y + vy*p + 700*p*p, s, P(col[i % len(col)], (1 - p/d) * .9))
