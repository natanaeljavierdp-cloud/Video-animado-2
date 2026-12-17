import numpy as np, json, pickle, math, sys, os, subprocess, re
import cairo
from PIL import Image, ImageFont, ImageDraw
Image.MAX_IMAGE_PIXELS = None
D = "/tmp/claude-0/s/993680144555/scratchpad/w/"
W, H, FPS = 1080, 1920, 30
NAVY = (11/255, 31/255, 58/255); RED = (214/255, 40/255, 40/255); WHITE = (1, 1, 1)
GB = (159/255, 179/255, 200/255); GREEN = (43/255, 182/255, 115/255); BLUE = (30/255, 96/255, 200/255)
VOICE_END = 67.24
MAIN_END = 67.9

# ---------------- timing -----------------
WORDS = json.load(open(D + "words.json"))
def find(seq, after=0.0):
    seq = seq.lower().split()
    for i in range(len(WORDS) - len(seq) + 1):
        if WORDS[i]["s"] < after: continue
        ok = all(re.sub(r"[^\wáéíóúñ]", "", WORDS[i+k]["w"].lower()) == re.sub(r"[^\wáéíóúñ]", "", seq[k]) for k in range(len(seq)))
        if ok: return WORDS[i]["s"]
    raise Exception("nf " + " ".join(seq))
T = dict(
    puede=find("puede"), eso=find("eso dicen"), nueva=find("nueva york"), jueza1=find("una jueza"), escuch=find("escucharlos"),
    este=find("este 17"), d17=find("17"), maduro2=find("maduro y su"), cilia=find("cilia"), corte=find("corte federal"),
    defensa=find("su defensa"), enorme=find("enorme"), anular=find("anular"), inmun=find("inmunidad soberana"), esdecir=find("es decir"),
    jefe=find("jefe de"), pero=find("pero la fiscalía"), fiscalia=find("fiscalía"), narco=find("narcotráfico"), tortura=find("tortura"),
    funciones=find("funciones"), presidente=find("presidente."), algomas=find("y hay algo"), analisa=find("analisa"),
    detalle=find("detalle"), gobierno=find("el gobierno"), delcy=find("delcy"), peronopara=find("pero no para"), maduro4=find("maduro.", 40),
    resultado=find("¿el resultado"), ninguno=find("ninguno"), decidira=find("decidirá"), juicio=find("y el juicio"), junio=find("junio"),
    y2027=find("2027"), esto=find("esto ya"), manuel=find("manuel"), panama=find("panamá"), alego=find("alegó"), eeuu=find("estados unidos lo"),
    miami=find("miami"), condeno=find("condenó"), ahora=find("ahora dime"), unpres=find("¿un presidente"), tener=find("tener inmunidad"),
    onadie=find("¿o nadie"), teleo=find("te leo"),
)
FREEZES = [T["escuch"] + 0.05, T["enorme"] + 0.05, T["maduro4"] + 0.08, T["condeno"] + 0.1]
FREEZE_LEN = 0.3
SC = [0.0, T["este"] - 0.15, T["pero"] - 0.1, T["algomas"] - 0.1, T["resultado"] - 0.1, T["esto"] - 0.15, T["ahora"] - 0.1, MAIN_END]
SCENE_NAMES = [None, "LA AUDIENCIA", "LA FISCALÍA", "EL DETALLE INCÓMODO", "SIN DECISIÓN", "EL PRECEDENTE", "TU OPINIÓN"]

# ---------------- easing -----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, dur): return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)
def eo3(x): return 1 - (1 - x) ** 3
def eio3(x): return 4*x*x*x if x < .5 else 1 - (-2*x + 2) ** 3 / 2
def eoexp(x): return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def eoback(x, s=1.9):
    x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def eio5(x): return 16*x**5 if x < .5 else 1 - (-2*x + 2) ** 5 / 2
def lerp(a, b, x): return a + (b - a) * x

# ---------------- map -----------------
V = pickle.load(open(D + "vec.pkl", "rb"))
META = V["meta"]
def merc(lat): return math.degrees(math.log(math.tan(math.pi/4 + math.radians(lat)/2)))
_base = None; _pyr = None
def load_base():
    global _pyr
    im = np.asarray(Image.open(D + "basemap.png")).astype(np.float32) / 255
    lum = im.mean(2, keepdims=True)
    k = np.clip((lum - 0.22) / 0.5, 0, 1); k = k*k*(3 - 2*k)
    im = im * (1 - 0.6 * k)
    img = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))
    _pyr = [(1.0, img)]
    for f in (2, 4):
        _pyr.append((1.0/f, img.resize((img.width//f, img.height//f), Image.LANCZOS)))

# camera keyframes: t, lon, lat, s
KF = [
    (0.0, -84.0, 17.0, 11.0), (2.25, -73.985, 40.745, 230.0), (SC[1], -73.97, 40.75, 290.0),
    (SC[2], -73.99, 40.73, 350.0), (SC[3], -74.0, 40.72, 370.0), (SC[4], -74.02, 40.70, 300.0),
    (SC[5], -74.0, 40.70, 270.0), (SC[5] + 0.95, -77.5, 25.0, 20.0), (T["manuel"] + 0.2, -79.75, 8.75, 150.0),
    (T["alego"] + 0.4, -79.9, 8.9, 170.0), (T["eeuu"] + 0.1, -80.1, 20.2, 33.0), (SC[6], -80.15, 20.0, 36.0),
    (SC[6] + 1.0, -76.0, 16.0, 14.0), (MAIN_END + 4, -76.5, 15.0, 12.0),
]
OFFY = 200
FAST = {0, 6, 7, 9, 11}   # segments with eased motion
def camera(t):
    for i in range(len(KF) - 1):
        t0, a0, b0, s0 = KF[i]; t1, a1, b1, s1 = KF[i+1]
        if t <= t1 or i == len(KF) - 2:
            p = clamp((t - t0) / (t1 - t0))
            if i in FAST:
                zp = eio5(p) if i == 0 else eio3(p)
                if s1 < s0: pp = eio3(clamp(p * 1.0))      # zooming out
                else: pp = eio3(clamp(p * 1.3))
            else:
                zp = pp = p
            y0, y1 = merc(b0), merc(b1)
            ss = math.exp(lerp(math.log(s0), math.log(s1), zp))
            return lerp(a0, a1, pp), lerp(y0, y1, pp) - OFFY / ss, ss
    return KF[-1][1], merc(KF[-1][2]) - OFFY / KF[-1][3], KF[-1][3]

def map_image(cx, cy, s):
    ppd = META["ppd"]
    lvl = _pyr[0]
    for sc, img in _pyr:
        if ppd * sc / s <= 1.6: lvl = (sc, img); break
        lvl = (sc, img)
    sc, img = lvl
    k = ppd * sc / s
    a = k; c = (cx - META["lon0"]) * ppd * sc - W/2 * k
    e = k; f = (META["ytop"] - cy) * ppd * sc - H/2 * k
    return img.transform((W, H), Image.AFFINE, (a, 0, c, 0, e, f), resample=Image.BICUBIC, fillcolor=(6, 14, 28))

def proj(cam, lon, my):
    cx, cy, s = cam
    return (lon - cx) * s + W/2, (cy - my) * s + H/2

def draw_rings(ctx, cam, rings, close=True):
    cx, cy, s = cam
    hw, hh = W/2/s, H/2/s
    for r in rings:
        if r[:, 0].max() < cx - hw - 1 or r[:, 0].min() > cx + hw + 1 or r[:, 1].max() < cy - hh - 1 or r[:, 1].min() > cy + hh + 1:
            continue
        x = (r[:, 0] - cx) * s + W/2; y = (cy - r[:, 1]) * s + H/2
        step = 1
        if len(x) > 200 and s < 40: step = 2
        ctx.move_to(x[0], y[0])
        for i in range(1, len(x), step): ctx.line_to(x[i], y[i])
        if close: ctx.close_path()

def country_rings(key, cam):
    src = V["c10"] if cam[2] > 60 else V["c50"]
    for k, rr in src:
        if k == key: return rr
    return []

def draw_map_vectors(ctx, t, cam, hl):
    cx, cy, s = cam
    # graticule
    ctx.set_line_width(1.0); ctx.set_source_rgba(0.6, 0.75, 0.95, 0.06)
    stepdeg = 10 if s < 30 else (2 if s < 150 else 0.5)
    g0 = math.floor((cx - W/2/s) / stepdeg) * stepdeg
    g = g0
    while g < cx + W/2/s:
        x = (g - cx) * s + W/2; ctx.move_to(x, 0); ctx.line_to(x, H); g += stepdeg
    g = math.floor((cy - H/2/s) / stepdeg) * stepdeg
    while g < cy + H/2/s:
        y = (cy - g) * s + H/2; ctx.move_to(0, y); ctx.line_to(W, y); g += stepdeg
    ctx.stroke()
    # states
    srcs = V["s10"] if s > 60 else V["s50"]
    ctx.set_source_rgba(0.7, 0.8, 0.95, 0.10 if s < 60 else 0.16); ctx.set_line_width(1.0)
    for k, rr in srcs: draw_rings(ctx, cam, rr, close=False)
    ctx.stroke()
    # countries
    src = V["c10"] if s > 60 else V["c50"]
    ctx.set_source_rgba(0.75, 0.85, 1.0, 0.30); ctx.set_line_width(1.6 if s > 60 else 1.3)
    for k, rr in src: draw_rings(ctx, cam, rr)
    ctx.stroke()
    # highlights
    for key, alpha in hl:
        if alpha <= 0: continue
        rr = country_rings(key, cam)
        draw_rings(ctx, cam, rr)
        ctx.set_source_rgba(*RED, 0.30 * alpha); ctx.fill_preserve()
        ctx.set_source_rgba(1, 0.35, 0.35, 0.95 * alpha); ctx.set_line_width(3.0); ctx.stroke()
    # city lights
    for lon, my, pop, name in V["places"]:
        x, y = (lon - cx) * s + W/2, (cy - my) * s + H/2
        if -20 < x < W + 20 and -20 < y < H + 20:
            r = 1.2 + min(5.0, math.log10(max(pop, 1000)) - 3) * (0.9 if s < 60 else 1.6)
            gr = cairo.RadialGradient(x, y, 0, x, y, r * 3.2)
            gr.add_color_stop_rgba(0, 1, 0.9, 0.7, 0.55); gr.add_color_stop_rgba(0.35, 1, 0.8, 0.5, 0.18); gr.add_color_stop_rgba(1, 1, 0.8, 0.5, 0)
            ctx.set_source(gr); ctx.arc(x, y, r * 3.2, 0, 2*math.pi); ctx.fill()

# ---------------- drawing helpers -----------------
FONTS = {"black": "Poppins Black", "xb": "Poppins ExtraBold", "b": "Poppins", "sb": "Poppins SemiBold", "m": "Poppins Medium"}
def setfont(ctx, f, size):
    ctx.select_font_face(FONTS[f], cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if f == "b" else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
def text_w(ctx, txt, f, size):
    setfont(ctx, f, size); return ctx.text_extents(txt).x_advance
def text(ctx, txt, x, y, f, size, col, a=1.0, align="c", outline=0, shadow=True):
    setfont(ctx, f, size)
    ext = ctx.text_extents(txt)
    w = ext.x_advance
    xx = x - w/2 if align == "c" else (x - w if align == "r" else x)
    if shadow:
        ctx.save(); ctx.move_to(xx + 3, y + 5); ctx.text_path(txt); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill(); ctx.restore()
    ctx.move_to(xx, y); ctx.text_path(txt)
    if outline:
        ctx.set_source_rgba(0.02, 0.05, 0.1, 0.9 * a); ctx.set_line_width(outline); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, a); ctx.fill()
    return w
def fit(ctx, txt, f, size, maxw):
    w = text_w(ctx, txt, f, size)
    return size * min(1.0, maxw / w) if w > 0 else size
def rrect(ctx, x, y, w, h, r):
    r = min(r, w/2, h/2)
    ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi/2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi/2)
    ctx.arc(x + r, y + h - r, r, math.pi/2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5*math.pi); ctx.close_path()
def glow_dot(ctx, x, y, r, col, a=1.0):
    gr = cairo.RadialGradient(x, y, 0, x, y, r)
    gr.add_color_stop_rgba(0, *col, 0.6*a); gr.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(gr); ctx.arc(x, y, r, 0, 2*math.pi); ctx.fill()
def pulse_dot(ctx, t, x, y, a=1.0, size=1.0):
    for k in range(2):
        ph = ((t * 0.9 + k * 0.5) % 1.0)
        ctx.set_source_rgba(*RED, a * (1 - ph) * 0.9); ctx.set_line_width(4 * size)
        ctx.arc(x, y, size * (14 + 70 * ph), 0, 2*math.pi); ctx.stroke()
    glow_dot(ctx, x, y, 46 * size, RED, a)
    ctx.set_source_rgba(*RED, a); ctx.arc(x, y, 13 * size, 0, 2*math.pi); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, a); ctx.arc(x, y, 5 * size, 0, 2*math.pi); ctx.fill()

def panel(ctx, x, y, w, h, a=1.0, r=18, col=NAVY, alpha=0.88, border=True):
    rrect(ctx, x, y, w, h, r); ctx.set_source_rgba(*col, alpha * a); ctx.fill_preserve()
    if border:
        ctx.set_source_rgba(*GB, 0.35 * a); ctx.set_line_width(2); ctx.stroke()
    else: ctx.new_path()

def lower_third(ctx, t, t0, x, y, name, role, maxw=820, out_t=None):
    p = prog(t, t0, 0.45)
    if p <= 0: return
    a = 1.0
    if out_t is not None: a = 1 - prog(t, out_t, 0.3)
    if a <= 0: return
    ns = fit(ctx, name, "xb", 54, maxw - 70)
    nw = text_w(ctx, name, "xb", ns)
    rs = fit(ctx, role, "sb", 34, maxw - 70)
    rw = text_w(ctx, role, "sb", rs)
    bw = max(nw, rw) + 64
    wipe = eo3(p)
    ctx.save()
    ctx.rectangle(x, y - 10, 14 + (bw + 10) * wipe, 200); ctx.clip()
    panel(ctx, x + 14, y, bw, 82, a, r=6, alpha=0.92, border=False)
    ctx.rectangle(x + 14, y + 82, max(rw + 64, 200), 52); ctx.set_source_rgba(*RED, 0.95 * a); ctx.fill()
    tp = eo3(prog(t, t0 + 0.12, 0.4))
    text(ctx, name, x + 44 - 30 * (1 - tp), y + 62, "xb", ns, WHITE, a * tp, align="l", shadow=False)
    text(ctx, role, x + 44 - 30 * (1 - tp), y + 120, "sb", rs, WHITE, a * tp, align="l", shadow=False)
    ctx.restore()
    ctx.rectangle(x, y, 10, 134 * eo3(prog(t, t0, 0.3))); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()

def slam(ctx, t, t0, x, y, txt, f, size, col, a=1.0, bg=None, rot=0.0, pad=28, dur=0.28):
    p = prog(t, t0, dur)
    if p <= 0 or a <= 0: return
    sc = 1 + 1.4 * (1 - eo3(p))
    al = clamp(p * 2.5) * a
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(sc, sc)
    w = text_w(ctx, txt, f, size)
    if bg is not None:
        rrect(ctx, -w/2 - pad, -size * 0.95, w + 2*pad, size * 1.35, 10)
        ctx.set_source_rgba(*bg, 0.95 * al); ctx.fill()
    text(ctx, txt, 0, size * 0.18, f, size, col, al, shadow=(bg is None))
    ctx.restore()

def silhouette(ctx, x, y, sc, a=1.0, kind="m", rim=WHITE, fill=(0.07, 0.12, 0.2)):
    """x,y = bottom center. height ~ 420*sc"""
    if a <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    def body():
        ctx.new_path()
        if kind == "j":  # robe
            ctx.move_to(-175, 0); ctx.curve_to(-170, -150, -150, -235, -60, -262); ctx.line_to(60, -262)
            ctx.curve_to(150, -235, 170, -150, 175, 0); ctx.close_path()
        else:
            ctx.move_to(-160, 0); ctx.curve_to(-160, -150, -140, -220, -55, -245); ctx.line_to(55, -245)
            ctx.curve_to(140, -220, 160, -150, 160, 0); ctx.close_path()
        # neck
        ctx.new_sub_path(); ctx.move_to(-30, -290); ctx.line_to(30, -290); ctx.curve_to(32, -260, 45, -248, 60, -245); ctx.line_to(-60, -245); ctx.curve_to(-45, -248, -32, -260, -30, -290); ctx.close_path()
        # head
        ctx.new_sub_path(); ctx.save(); ctx.translate(0, -345); ctx.scale(0.86, 1.0); ctx.arc(0, 0, 78, 0, 2*math.pi); ctx.restore()
        if kind == "f":
            ctx.new_sub_path(); ctx.move_to(0, -440); ctx.curve_to(90, -440, 105, -360, 100, -300)
            ctx.curve_to(98, -250, 120, -215, 130, -205); ctx.line_to(-130, -205)
            ctx.curve_to(-120, -215, -98, -250, -100, -300); ctx.curve_to(-105, -360, -90, -440, 0, -440); ctx.close_path()
        if kind == "mil":
            ctx.new_sub_path(); ctx.move_to(-95, -392); ctx.curve_to(-80, -470, 80, -470, 95, -392); ctx.line_to(110, -380); ctx.line_to(-110, -380); ctx.close_path()
    body()
    ctx.set_source_rgba(*rim, 0.6 * a); ctx.set_line_width(7.0); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    body()
    gr = cairo.LinearGradient(0, -430, 0, 0)
    gr.add_color_stop_rgba(0, fill[0] + .1, fill[1] + .13, fill[2] + .18, a); gr.add_color_stop_rgba(1, *fill, a)
    ctx.set_source(gr); ctx.set_fill_rule(cairo.FILL_RULE_WINDING); ctx.fill()
    if kind == "j":  # collar
        ctx.move_to(-40, -262); ctx.line_to(0, -200); ctx.line_to(40, -262); ctx.set_source_rgba(1, 1, 1, 0.7*a); ctx.set_line_width(5); ctx.stroke()
    if kind == "mil":
        ctx.set_source_rgba(*RED, 0.9*a); ctx.arc(0, -420, 10, 0, 2*math.pi); ctx.fill()
    ctx.restore()

def gavel(ctx, x, y, sc, ang, a=1.0):
    """pivot at handle end (x,y); handle extends to -x; head at x=-300"""
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(sc, sc)
    rrect(ctx, -300, -13, 300, 26, 12); ctx.set_source_rgba(0, 0, 0, 0.5 * a); ctx.set_line_width(8); ctx.stroke_preserve()
    ctx.set_source_rgba(0.85, 0.88, 0.93, a); ctx.fill()
    rrect(ctx, -350, -110, 100, 220, 24); ctx.set_source_rgba(0, 0, 0, 0.5 * a); ctx.set_line_width(8); ctx.stroke_preserve()
    ctx.set_source_rgba(0.95, 0.96, 0.99, a); ctx.fill()
    ctx.rectangle(-350, -72, 100, 16); ctx.rectangle(-350, 56, 100, 16); ctx.set_source_rgba(*RED, a); ctx.fill()
    ctx.restore()

def courthouse(ctx, x, y, sc, a=1.0, p=1.0):
    """x,y bottom center, width ~ 520*sc ; p = build progress"""
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    col = (0.92, 0.95, 1.0)
    pp = lambda i, n: eo3(clamp(p * n - i))
    # steps
    for i in range(3):
        k = pp(i, 9)
        ctx.rectangle(-260 + i*18, -24*(i+1), (520 - i*36), 20); ctx.set_source_rgba(*col, a*k); ctx.fill()
    # columns
    for i in range(6):
        k = pp(3 + i*0.5, 9)
        cxp = -205 + i * 82
        ctx.rectangle(cxp - 18, -72 - 200*k, 36, 200*k); ctx.set_source_rgba(*col, a*0.9); ctx.fill()
    k = pp(7, 9)
    ctx.rectangle(-240, -300, 480, 26 * k); ctx.set_source_rgba(*col, a*k); ctx.fill()
    k = pp(8, 9)
    ctx.move_to(-250, -306); ctx.line_to(0, -306 - 110*k); ctx.line_to(250, -306); ctx.close_path()
    ctx.set_source_rgba(*col, a*k); ctx.fill()
    ctx.move_to(-190, -316); ctx.line_to(0, -316 - 80*k); ctx.line_to(190, -316); ctx.close_path(); ctx.set_source_rgba(*NAVY, a*k); ctx.fill()
    ctx.restore()

SHIELD = None
def shield_path_pts():
    pts = []
    def bez(p0, p1, p2, p3, n=40):
        for i in range(n):
            u = i / n
            pts.append(tuple((1-u)**3*p0[k] + 3*(1-u)**2*u*p1[k] + 3*(1-u)*u*u*p2[k] + u**3*p3[k] for k in range(2)))
    # start top center, clockwise
    bez((0, -250), (70, -205), (150, -215), (210, -235), 30)
    bez((210, -235), (225, -60), (190, 120), (0, 260), 60)
    bez((0, 260), (-190, 120), (-225, -60), (-210, -235), 60)
    bez((-210, -235), (-150, -215), (-70, -205), (0, -250), 30)
    pts.append((0, -250))
    return np.array(pts)
SHIELD = shield_path_pts()
def shield(ctx, x, y, sc, draw_p, fill_a, a=1.0, crack_p=0.0, col=WHITE, t=0):
    if a <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    n = int(len(SHIELD) * clamp(draw_p))
    if fill_a > 0:
        ctx.move_to(*SHIELD[0])
        for p in SHIELD[1:]: ctx.line_to(*p)
        ctx.close_path()
        gr = cairo.LinearGradient(0, -250, 0, 260)
        gr.add_color_stop_rgba(0, 0.12, 0.25, 0.48, 0.92 * fill_a * a); gr.add_color_stop_rgba(1, 0.04, 0.10, 0.22, 0.92 * fill_a * a)
        ctx.set_source(gr); ctx.fill()
        # inner line
        ctx.save(); ctx.scale(0.86, 0.86)
        ctx.move_to(*SHIELD[0])
        for p in SHIELD[1:]: ctx.line_to(*p)
        ctx.close_path(); ctx.set_source_rgba(*GB, 0.5 * fill_a * a); ctx.set_line_width(4); ctx.stroke(); ctx.restore()
    if n > 1:
        ctx.move_to(*SHIELD[0])
        for p in SHIELD[1:n]: ctx.line_to(*p)
        ctx.set_source_rgba(*col, a); ctx.set_line_width(12); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        if n < len(SHIELD):
            glow_dot(ctx, SHIELD[n-1][0], SHIELD[n-1][1], 40, (1, 1, 1), a)
    if crack_p > 0:
        for path in CRACKS:
            m = max(2, int(len(path) * clamp(crack_p * 1.15)))
            ctx.move_to(*path[0])
            for p in path[1:m]: ctx.line_to(*p)
            ctx.set_source_rgba(1, 0.2, 0.2, 0.35 * a); ctx.set_line_width(16); ctx.stroke_preserve()
            ctx.set_source_rgba(*RED, a); ctx.set_line_width(7); ctx.stroke_preserve()
            ctx.set_source_rgba(1, 0.75, 0.75, a); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
def make_cracks():
    rng = np.random.default_rng(7)
    out = []
    origin = np.array([20.0, -40.0])
    for ang in [-2.6, -1.9, -1.1, -0.3, 0.5, 1.3, 2.1, 2.8]:
        p = origin.copy(); pts = [p.copy()]
        a = ang; L = rng.uniform(170, 260)
        n = 9
        for i in range(n):
            a += rng.uniform(-0.45, 0.45)
            p = p + np.array([math.cos(a), math.sin(a)]) * L / n
            pts.append(p.copy())
        out.append(pts)
    return out
CRACKS = make_cracks()

def checkmark(ctx, x, y, sc, p, col, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.arc(0, 0, 60, 0, 2*math.pi); ctx.set_source_rgba(*col, a * clamp(p*3)); ctx.fill()
    pts = [(-28, 2), (-8, 24), (32, -22)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); L = (L1 + L2) * clamp(p * 1.4 - 0.3)
    if L < 1: ctx.restore(); return
    ctx.move_to(*pts[0])
    if L <= L1:
        u = L / L1; ctx.line_to(lerp(pts[0][0], pts[1][0], u), lerp(pts[0][1], pts[1][1], u))
    else:
        ctx.line_to(*pts[1]); u = (L - L1) / L2; ctx.line_to(lerp(pts[1][0], pts[2][0], u), lerp(pts[1][1], pts[2][1], u))
    ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    ctx.restore()

def redx(ctx, x, y, w, h, p, a=1.0, lw=18):
    for i, (x0, y0, x1, y1) in enumerate([(-w/2, -h/2, w/2, h/2), (w/2, -h/2, -w/2, h/2)]):
        u = eo3(clamp(p * 2 - i))
        if u <= 0: continue
        ctx.move_to(x + x0, y + y0); ctx.line_to(x + lerp(x0, x1, u), y + lerp(y0, y1, u))
        ctx.set_source_rgba(0, 0, 0, 0.5 * a); ctx.set_line_width(lw + 8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgba(*RED, a); ctx.set_line_width(lw); ctx.stroke()

def hourglass(ctx, x, y, sc, ang, sand, a=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(sc, sc)
    # frame
    for yy in (-150, 150):
        rrect(ctx, -105, yy - 14, 210, 28, 8); ctx.set_source_rgba(0.92, 0.95, 1, a); ctx.fill()
    ctx.move_to(-80, -136); ctx.curve_to(-80, -40, -14, -20, -14, 0); ctx.curve_to(-14, 20, -80, 40, -80, 136)
    ctx.line_to(80, 136); ctx.curve_to(80, 40, 14, 20, 14, 0); ctx.curve_to(14, -20, 80, -40, 80, -136); ctx.close_path()
    ctx.set_source_rgba(0.6, 0.75, 0.95, 0.12 * a); ctx.fill_preserve(); ctx.set_source_rgba(0.9, 0.95, 1, 0.85 * a); ctx.set_line_width(5); ctx.stroke()
    # sand top (shrinks) and bottom (grows)
    top = 1 - sand
    if top > 0.02:
        hgt = 110 * top
        ctx.move_to(-70 * top ** 0.5, -14 - hgt); ctx.line_to(70 * top ** 0.5, -14 - hgt); ctx.line_to(10, -14); ctx.line_to(-10, -14); ctx.close_path()
        ctx.set_source_rgba(*RED, a); ctx.fill()
    if sand > 0.02:
        hgt = 100 * sand
        ctx.move_to(-76, 130); ctx.line_to(76, 130); ctx.line_to(20, 130 - hgt); ctx.line_to(-20, 130 - hgt); ctx.close_path()
        ctx.set_source_rgba(*RED, a); ctx.fill()
        ctx.move_to(0, 0); ctx.line_to(0, 130 - hgt); ctx.set_source_rgba(*RED, a); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()

def stamp(ctx, t, t0, x, y, txt, sub, a=1.0):
    p = prog(t, t0, 0.18)
    if p <= 0: return
    sc = lerp(2.6, 1.0, eo3(p)); al = clamp(p * 3) * a
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.16); ctx.scale(sc, sc)
    w = text_w(ctx, txt, "black", 96) + 80
    rrect(ctx, -w/2, -105, w, 210, 16); ctx.set_source_rgba(*RED, al); ctx.set_line_width(12); ctx.stroke()
    rrect(ctx, -w/2 + 16, -89, w - 32, 178, 8); ctx.set_source_rgba(*RED, al * 0.8); ctx.set_line_width(4); ctx.stroke()
    ctx.set_source_rgba(0.04, 0.02, 0.03, 0.6 * al); rrect(ctx, -w/2, -105, w, 210, 16); ctx.fill()
    text(ctx, txt, 0, 22, "black", 96, (1, 0.2, 0.2), al, shadow=False)
    text(ctx, sub, 0, 75, "xb", 36, (1, 0.8, 0.8), al, shadow=False)
    # grunge speckles
    rng = np.random.default_rng(3)
    for i in range(90):
        px, py = rng.uniform(-w/2, w/2), rng.uniform(-100, 100)
        ctx.arc(px, py, rng.uniform(1.5, 5), 0, 2*math.pi)
    ctx.set_source_rgba(0.05, 0.08, 0.14, 0.55 * al); ctx.fill()
    ctx.restore()

def kicker(ctx, t, idx):
    name = SCENE_NAMES[idx]
    if not name: return
    t0 = SC[idx]
    p = eo3(prog(t, t0 + 0.15, 0.5))
    out = prog(t, SC[idx+1] - 0.25, 0.25)
    a = p * (1 - out)
    if a <= 0: return
    y = 455
    w = text_w(ctx, name, "xb", 34)
    ctx.rectangle(70, y - 30, 8, 40); ctx.set_source_rgba(*RED, a); ctx.fill()
    ctx.save(); ctx.rectangle(70, y - 50, 40 + (w + 20) * p, 70); ctx.clip()
    text(ctx, name, 96, y + 2, "xb", 34, WHITE, a, align="l")
    ctx.restore()
    # thin line
    ctx.move_to(96, y + 22); ctx.line_to(96 + (w) * p, y + 22); ctx.set_source_rgba(*GB, 0.5 * a); ctx.set_line_width(2); ctx.stroke()

# ---------------- subtitles -----------------
def clean(w):
    w = w.replace("estado", "Estado")
    w = re.sub(r"[.,:;]", "", w)
    return w.upper()
CHUNKS = []
cur = []
for i, w in enumerate(WORDS):
    cur.append(i)
    txt = " ".join(clean(WORDS[j]["w"]) for j in cur)
    endp = bool(re.search(r"[.,:?…]$", w["w"]))
    nxt_gap = (WORDS[i+1]["s"] - w["e"]) if i + 1 < len(WORDS) else 9
    if endp or len(cur) >= 4 or len(txt) >= 17 or nxt_gap > 0.35:
        CHUNKS.append(cur); cur = []
if cur: CHUNKS.append(cur)
def subtitles(ctx, t):
    for ci, ch in enumerate(CHUNKS):
        s0 = WORDS[ch[0]]["s"] - 0.05
        e0 = WORDS[CHUNKS[ci+1][0]]["s"] - 0.05 if ci + 1 < len(CHUNKS) else VOICE_END + 0.4
        e0 = min(e0, WORDS[ch[-1]]["e"] + 0.7)
        if not (s0 <= t < e0): continue
        words = [clean(WORDS[j]["w"]) for j in ch]
        size = 70
        maxw = 900
        setfont(ctx, "black", size)
        sp = text_w(ctx, " ", "black", size)
        ws = [text_w(ctx, w, "black", size) for w in words]
        # wrap into lines
        lines = [[]]; lw = 0
        for k, w in enumerate(words):
            if lines[-1] and lw + sp + ws[k] > maxw:
                lines.append([]); lw = 0
            lw += (sp if lines[-1] else 0) + ws[k]; lines[-1].append(k)
        y0 = 260 - (len(lines) - 1) * 42
        # active word
        act = None
        for k, j in enumerate(ch):
            if WORDS[j]["s"] - 0.03 <= t: act = k
        for li, ln in enumerate(lines):
            tw = sum(ws[k] for k in ln) + sp * (len(ln) - 1)
            x = 540 - tw/2
            y = y0 + li * 84
            for k in ln:
                j = ch[k]
                ws0 = WORDS[j]["s"] - 0.03
                if t >= ws0:
                    p = prog(t, ws0, 0.12)
                    sc = 1 + 0.25 * (1 - eo3(p)) if k == act else 1.0
                    col = RED if k == act else WHITE
                    ctx.save(); ctx.translate(x + ws[k]/2, y - size*0.35); ctx.scale(sc, sc)
                    if k == act:
                        pass
                    text(ctx, words[k], 0, size*0.35, "black", size, col, clamp(p*3), outline=10)
                    ctx.restore()
                x += ws[k] + sp
        return

# ---------------- emoji -----------------
_emoji = None
def emoji_surface():
    global _emoji
    if _emoji is None:
        f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), "👇", font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        a = np.asarray(im).astype(np.float32)
        al = a[..., 3:4] / 255
        bgra = np.concatenate([a[..., 2:3] * al, a[..., 1:2] * al, a[..., 0:1] * al, a[..., 3:4]], 2).astype(np.uint8)
        bgra = np.ascontiguousarray(bgra)
        _emoji = (cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, bgra.shape[1], bgra.shape[0]), bgra)
    return _emoji[0]

# ---------------- photos -----------------
from crops import CROPS
FOTOS = "/tmp/claude-0/s/993680144555/scratchpad/fotos/"
_ph = {}
def photo_surface(name, d, gray=False):
    key = (name, d, gray)
    if key not in _ph:
        cx, cy, sd = CROPS[name]
        im = Image.open(FOTOS + name + ".jpg").convert("RGB")
        im = im.crop((cx - sd//2, cy - sd//2, cx + sd//2, cy + sd//2)).resize((d, d), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        if gray:
            l = (a * np.array([0.299, 0.587, 0.114])).sum(2, keepdims=True)
            a = np.repeat(l, 3, 2) * 0.72
        else:
            a = a * 0.86
        navy = np.array(NAVY, np.float32)
        a = a * 0.9 + navy * 0.1          # leve filtro oscuro / azul para integrar con el mapa
        a = np.clip(a, 0, 1)
        bgra = np.empty((d, d, 4), np.uint8)
        bgra[..., 0] = (a[..., 2] * 255).astype(np.uint8); bgra[..., 1] = (a[..., 1] * 255).astype(np.uint8)
        bgra[..., 2] = (a[..., 0] * 255).astype(np.uint8); bgra[..., 3] = 255
        bgra = np.ascontiguousarray(bgra)
        _ph[key] = (cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, d, d), bgra)
    return _ph[key][0]

def pop_scale(ft, t0, dur=0.42):
    p = prog(ft, t0, dur)
    if p <= 0: return 0.0
    return max(0.0, eoback(p, 2.2))

def photo(ctx, name, cx, cy, r, sc, a=1.0, gray=False):
    """circular photo, red 6px border, soft shadow; sc = pop scale"""
    if sc <= 0.01 or a <= 0: return
    d = int(round(2 * r))
    surf = photo_surface(name, d, gray)
    ctx.save(); ctx.translate(cx, cy); ctx.scale(sc, sc)
    # soft shadow
    gr = cairo.RadialGradient(0, 14, r * 0.8, 0, 14, r + 34)
    gr.add_color_stop_rgba(0, 0, 0, 0, 0.55 * a); gr.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(gr); ctx.arc(0, 14, r + 34, 0, 2*math.pi); ctx.fill()
    ctx.save(); ctx.arc(0, 0, r, 0, 2*math.pi); ctx.clip()
    ctx.set_source_surface(surf, -d/2, -d/2); ctx.paint_with_alpha(a); ctx.restore()
    ctx.arc(0, 0, r + 3, 0, 2*math.pi); ctx.set_source_rgba(*RED, a); ctx.set_line_width(6); ctx.stroke()
    ctx.restore()

def photo_tag(ctx, cx, y, name, role, a=1.0):
    """navy plate: name white, role blue-gray (for scenes without an existing label)"""
    if a <= 0: return
    ns = fit(ctx, name, "black", 40, 420); rs = 28
    w = max(text_w(ctx, name, "black", ns), text_w(ctx, role, "sb", rs)) + 44
    rrect(ctx, cx - w/2, y, w, 104, 8); ctx.set_source_rgba(*NAVY, 0.95 * a); ctx.fill()
    ctx.rectangle(cx - w/2, y, 8, 104); ctx.set_source_rgba(*RED, a); ctx.fill()
    text(ctx, name, cx + 4, y + 50, "black", ns, WHITE, a, shadow=False)
    text(ctx, role, cx + 4, y + 88, "sb", rs, GB, a, shadow=False)

# ---------------- scenes (UI) -----------------
def scene_ui(ctx, t, ft):
    """t = visual time"""
    # ---------- 1. HOOK
    if t < SC[1] + 0.3:
        cam = camera(t)
        nx, ny = proj(cam, -73.97, merc(40.76))
        a_out = 1 - prog(t, SC[1] - 0.1, 0.35)
        if t > 2.0:
            pa = prog(t, 2.0, 0.3) * a_out
            pulse_dot(ctx, t, nx, ny, pa, 1.2)
            if t > T["nueva"] - 0.1:
                p = eo3(prog(t, T["nueva"] - 0.1, 0.4)) * a_out * (1 - prog(t, FREEZES[0] - 0.9, 0.3))
                ctx.move_to(nx, ny); ctx.line_to(nx + 130*p, ny - 110*p); ctx.line_to(nx + 130*p + 40*p, ny - 110*p)
                ctx.set_source_rgba(1, 1, 1, p); ctx.set_line_width(3); ctx.stroke()
                text(ctx, "NUEVA YORK", nx + 180, ny - 120, "xb", 44, WHITE, p, align="l", outline=5)
                text(ctx, "MANHATTAN · EE. UU.", nx + 180, ny - 80, "sb", 28, GB, p, align="l", outline=4)
        # Maduro photo (pops on "Nicolás")
        psc = pop_scale(ft, WORDS[0]["s"])
        photo(ctx, "maduro", 225, 640, 128, psc, a_out)
        photo_tag(ctx, 225, 795, "NICOLÁS MADURO", "Acusado", eo3(prog(ft, WORDS[0]["s"] + 0.2, 0.35)) * a_out)
        # headline
        p1 = prog(t, T["puede"] - 0.1, 0.3)
        if p1 > 0:
            ah = a_out
            sc = 1 + 0.9 * (1 - eoback(p1))
            ctx.save(); ctx.translate(540, 1300); ctx.scale(sc, sc)
            al = clamp(p1 * 3) * ah
            s1 = 128
            w_q = text_w(ctx, "¿", "black", s1); w_l1 = text_w(ctx, "NO PUEDE", "black", s1)
            x0 = -(w_q + w_l1)/2
            text(ctx, "¿", x0, -30, "black", s1, RED, al, align="l", outline=12)
            text(ctx, "NO PUEDE", x0 + w_q, -30, "black", s1, WHITE, al, align="l", outline=12)
            s2 = fit(ctx, "SER JUZGADO?", "black", 128, 900)
            w_l2 = text_w(ctx, "SER JUZGADO", "black", s2); w_q2 = text_w(ctx, "?", "black", s2)
            x0 = -(w_l2 + w_q2)/2
            text(ctx, "SER JUZGADO", x0, 105, "black", s2, WHITE, al, align="l", outline=12)
            text(ctx, "?", x0 + w_l2, 105, "black", s2, RED, al, align="l", outline=12)
            ctx.restore()
            pc = eo3(prog(t, T["eso"] - 0.05, 0.35)) * ah
            if pc > 0:
                txt = "ASÍ LO ALEGA SU DEFENSA"
                w = text_w(ctx, txt, "xb", 36)
                yy = 1450 + 30*(1-pc)
                rrect(ctx, 540 - w/2 - 26, yy - 31, w + 52, 62, 31); ctx.set_source_rgba(*RED, 0.95*pc); ctx.fill()
                text(ctx, txt, 540, yy + 13, "xb", 36, WHITE, pc, shadow=False)
        # gavel strikes at "escucharlos"
        tg = FREEZES[0]
        if t > tg - 0.8:
            pin = eo3(prog(t, tg - 0.8, 0.35)) * a_out
            p = prog(t, tg - 0.35, 0.35)
            ang = lerp(0.6, 0.0, p ** 2.2) if t < tg else -0.06 * math.exp(-(t - tg) * 12) * math.cos((t - tg) * 40)
            bx, by = 560, 900
            # sound block
            ctx.save(); ctx.translate(bx, by + 128); ctx.scale(1, 0.22)
            ctx.arc(0, 0, 120, 0, 2*math.pi); ctx.restore(); ctx.set_source_rgba(0.85, 0.88, 0.93, pin); ctx.fill()
            ctx.rectangle(bx - 120, by + 128, 240, 22); ctx.set_source_rgba(0.6, 0.65, 0.72, pin); ctx.fill()
            ctx.save(); ctx.translate(bx, by + 150); ctx.scale(1, 0.22); ctx.arc(0, 0, 120, 0, math.pi); ctx.restore(); ctx.set_source_rgba(0.6, 0.65, 0.72, pin); ctx.fill()
            gavel(ctx, bx + 300 * 0.95 + 20, by + 10, 0.95, ang, pin)
            if t >= tg:
                pi_ = prog(t, tg, 0.4)
                for k in range(9):
                    an = -math.pi + k * math.pi / 8
                    r0, r1 = 150 + 150*pi_, 200 + 230*pi_
                    ctx.move_to(bx + math.cos(an)*r0, by + 130 + math.sin(an)*r0 * 0.55); ctx.line_to(bx + math.cos(an)*r1, by + 130 + math.sin(an)*r1*0.55)
                ctx.set_source_rgba(1, 1, 1, (1 - pi_) * a_out); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    # ---------- 2. AUDIENCIA
    if SC[1] - 0.2 < t < SC[2] + 0.3:
        a_out = 1 - prog(t, SC[2] - 0.15, 0.3)
        part1_out = 1 - prog(t, T["anular"] - 0.35, 0.35)
        # date card flip, then shrink to corner
        p = prog(t, T["d17"] - 0.35, 0.55)
        if p > 0 and part1_out > 0:
            flip = math.cos((1 - eo3(p)) * math.pi)
            sy = abs(flip); front = flip > 0
            a = a_out * part1_out
            mv = eio3(prog(t, T["maduro2"] - 0.5, 0.6))
            cxp, cyp, csc = lerp(540, 790, mv), lerp(820, 560, mv), lerp(1.25, 0.55, mv)
            ctx.save(); ctx.translate(cxp, cyp); ctx.scale(csc, csc * max(sy, 0.02))
            panel(ctx, -230, -125, 460, 250, a, r=20, col=NAVY if front else (0.2, 0.25, 0.35), alpha=0.95)
            if front:
                ctx.rectangle(-230, -125, 460, 66); ctx.set_source_rgba(*RED, a); ctx.fill()
                text(ctx, "DICIEMBRE", 0, -75, "xb", 40, WHITE, a, shadow=False)
                text(ctx, "17", -60, 80, "black", 150, WHITE, a, shadow=False)
                text(ctx, "2026", 135, 30, "xb", 52, GB, a, shadow=False)
                text(ctx, "MIÉRCOLES", 135, 82, "sb", 28, GB, a, shadow=False)
            ctx.restore()
        pc = prog(t, T["maduro2"] - 0.3, 1.2)
        if pc > 0 and part1_out > 0:
            courthouse(ctx, 540, 960, 0.66, a_out * part1_out, pc)
            pl = eo3(prog(t, T["corte"] - 0.1, 0.4)) * a_out * part1_out
            if pl > 0:
                txt = "CORTE FEDERAL · MANHATTAN"
                w = text_w(ctx, txt, "xb", 34)
                rrect(ctx, 540 - w/2 - 24, 978, w + 48, 58, 8); ctx.set_source_rgba(*NAVY, 0.92 * pl); ctx.fill()
                ctx.rectangle(540 - w/2 - 24, 978, 8, 58); ctx.set_source_rgba(*RED, pl); ctx.fill()
                text(ctx, txt, 540 + 4, 1019, "xb", 34, WHITE, pl, shadow=False)
        for (tt, kind, xe, name, role, d) in [(T["maduro2"], "m", 290, "NICOLÁS MADURO", "ACUSADO", -1), (T["cilia"], "f", 720, "CILIA FLORES", "ACUSADA", 1)]:
            ps = prog(ft, tt, 0.42)
            if ps > 0 and part1_out > 0:
                a = a_out * part1_out
                photo(ctx, "maduro" if kind == "m" else "cilia", xe, 1162, 122, pop_scale(ft, tt), a)
                pt = eo3(prog(t, tt + 0.2, 0.4)) * a
                if pt > 0:
                    ns = fit(ctx, name, "black", 44, 410)
                    w = text_w(ctx, name, "black", ns)
                    rrect(ctx, xe - w/2 - 20, 1300, w + 40, 66, 6); ctx.set_source_rgba(*NAVY, 0.95 * pt); ctx.fill()
                    ctx.rectangle(xe - w/2 - 20, 1300, 8, 66); ctx.set_source_rgba(1, 1, 1, pt); ctx.fill()
                    text(ctx, name, xe + 4, 1348, "black", ns, WHITE, pt, shadow=False)
                    rw = text_w(ctx, role, "xb", 30)
                    rrect(ctx, xe - rw/2 - 18, 1366, rw + 36, 46, 4); ctx.set_source_rgba(*RED, pt); ctx.fill()
                    text(ctx, role, xe, 1399, "xb", 30, WHITE, pt, shadow=False)
        if part1_out > 0:
            ctx.save(); ctx.translate(540, 1150)
            s_ = fit(ctx, "ALGO ENORME", "black", 104, 860)
            slam(ctx, t, T["enorme"] - 0.05, 0, 0, "ALGO ENORME", "black", s_, WHITE, a_out * part1_out, bg=RED, rot=-0.03)
            ctx.restore()
        # part 2: anular + shield
        pa = prog(t, T["anular"] - 0.1, 0.3)
        if pa > 0:
            slam(ctx, t, T["anular"] - 0.1, 540, 600, "ANULAR TODO EL CASO", "black", 70, WHITE, a_out, bg=RED)
        ps = prog(t, T["inmun"] - 0.15, 0.9)
        if ps > 0:
            fa = prog(t, T["inmun"] + 0.5, 0.4)
            shield(ctx, 540, 930, 0.95, eio3(ps), fa, a_out)
            pt = eo3(prog(t, T["inmun"] + 0.1, 0.45))
            if pt > 0:
                text(ctx, "INMUNIDAD", 540, 915 + 20 * (1-pt), "black", 52, WHITE, pt * a_out)
                text(ctx, "SOBERANA", 540, 980 + 20 * (1-pt), "black", 52, RED, pt * a_out, outline=6)
        pd = eo3(prog(t, T["esdecir"] - 0.05, 0.5))
        if pd > 0:
            y = 1250 + 40 * (1 - pd)
            panel(ctx, 80, y, 860, 200, pd * a_out, r=16, alpha=0.92)
            ctx.rectangle(80, y, 10, 200); ctx.set_source_rgba(*RED, pd * a_out); ctx.fill()
            l1 = "Un jefe de Estado no puede ser"
            l2 = "juzgado por otro país"
            rv = prog(t, T["esdecir"], 2.6)
            n1 = int(len(l1) * clamp(rv * 1.9)); n2 = int(len(l2) * clamp(rv * 1.9 - 0.95))
            text(ctx, l1[:max(0, n1)], 120, y + 85, "xb", 48, WHITE, pd * a_out, align="l", shadow=False)
            text(ctx, l2[:max(0, n2)], 120, y + 150, "xb", 48, GB if n2 < len(l2) else WHITE, pd * a_out, align="l", shadow=False)
    # ---------- 3. FISCALÍA
    if SC[2] - 0.2 < t < SC[3] + 0.3:
        a_out = 1 - prog(t, SC[3] - 0.15, 0.3)
        pin = 1 - prog(t, SC[2] - 0.2, 0.01)
        mv = eio3(prog(t, T["narco"] - 0.6, 0.5))
        sy = lerp(930, 700, mv); ssc = lerp(0.95, 0.62, mv)
        cp = prog(t, T["pero"] + 0.05, 0.6)
        shake = (1 - prog(t, T["pero"] + 0.05, 0.4)) * 10 * math.sin(t * 90)
        shield(ctx, 540 + shake, sy, ssc, 1.0, 1.0, a_out, crack_p=cp)
        tsc = ssc / 0.95
        ctx.save(); ctx.translate(540 + shake, sy); ctx.scale(tsc, tsc)
        text(ctx, "INMUNIDAD", 0, -15, "black", 52, WHITE, a_out * (1 - 0.4*cp))
        text(ctx, "SOBERANA", 0, 50, "black", 52, RED, a_out * (1 - 0.4*cp), outline=6)
        ctx.restore()
        if cp > 0 and cp < 1:
            glow_dot(ctx, 560, sy - 40*ssc, 300 * (1 - cp), RED, (1 - cp))
        lower_third(ctx, t, T["fiscalia"] - 0.05, 60, 1180 if mv < 0.5 else 1180, "FISCALÍA", "DISTRITO SUR DE NUEVA YORK", out_t=T["narco"] - 0.4)
        # labels
        slam(ctx, t, T["narco"] - 0.05, 520, 1000, "NARCOTRÁFICO", "black", 86, WHITE, a_out, bg=(0.55, 0.06, 0.06), rot=-0.04)
        slam(ctx, t, T["tortura"] - 0.02, 520, 1135, "TORTURA", "black", 86, WHITE, a_out, bg=(0.55, 0.06, 0.06), rot=0.035)
        pf = eo3(prog(t, T["funciones"] - 0.1, 0.35))
        if pf > 0:
            y = 1270
            panel(ctx, 110, y, 820, 170, pf * a_out, r=14, alpha=0.92)
            text(ctx, "FUNCIONES DE UN", 520, y + 68, "xb", 50, GB, pf * a_out, shadow=False)
            text(ctx, "PRESIDENTE", 520, y + 138, "black", 64, WHITE, pf * a_out, shadow=False)
            redx(ctx, 520, y + 85, 640, 170, prog(t, T["presidente"] - 0.05, 0.45), a_out, lw=11)
    # ---------- 4. DETALLE INCÓMODO
    if SC[3] - 0.2 < t < SC[4] + 0.3:
        a_out = 1 - prog(t, SC[4] - 0.15, 0.3)
        split = prog(t, T["gobierno"] - 0.2, 0.5)
        ja = (1 - eo3(split))
        pj = prog(t, T["analisa"] - 0.5, 0.6)
        if pj > 0 and ja > 0:
            photo(ctx, "torres", 540, 1075, 185, pop_scale(ft, T["analisa"]), a_out * ja)
            gavel(ctx, 900, 1140, 0.5, -0.5, a_out * ja * clamp(pj*2))
        lower_third(ctx, t, T["analisa"] - 0.05, 60, 1310, "ANALISA TORRES", "JUEZA FEDERAL", out_t=T["gobierno"] - 0.3)
        if t < T["analisa"] - 0.2:
            am = 1 - prog(t, T["analisa"] - 0.55, 0.3)
            slam(ctx, t, T["algomas"] - 0.05, 540, 960, "Y HAY ALGO MÁS…", "black", 88, WHITE, a_out * am, bg=RED, rot=-0.03)
            pq = prog(t, T["algomas"] + 0.3, 0.4)
            if pq > 0:
                sc_ = 1 + 0.06 * math.sin(t * 6)
                ctx.save(); ctx.translate(540, 1200); ctx.scale(sc_, sc_)
                text(ctx, "?", 0, 60, "black", 220, RED, a_out * am * clamp(pq * 2), outline=10)
                ctx.restore()
        slam(ctx, t, T["detalle"] - 0.05, 540, 640, "UN DETALLE INCÓMODO", "black", 70, WHITE, a_out * ja, bg=RED, rot=-0.02)
        if split > 0:
            ph = eo3(prog(t, T["gobierno"] - 0.1, 0.45))
            text(ctx, "VENEZUELA PIDIÓ INMUNIDAD PARA:", 540, 600 + 20*(1-ph), "xb", 42, WHITE, ph * a_out, outline=6)
            for side, (tt, name, kind, ok, l1, l2) in enumerate([
                (T["delcy"] - 1.0, ["DELCY", "RODRÍGUEZ"], "f", True, "Venezuela pidió", "inmunidad"),
                (T["peronopara"] - 0.05, ["NICOLÁS", "MADURO"], "m", False, "No la", "pidió")]):
                pp = prog(t, tt, 0.5)
                if pp <= 0: continue
                x0 = 60 if side == 0 else 520
                pw = 410
                xo = (-460 if side == 0 else 460) * (1 - eo3(pp))
                X = x0 + xo
                panel(ctx, X, 660, pw, 820, a_out, r=22, alpha=0.9)
                ctx.rectangle(X, 660, pw, 12); ctx.set_source_rgba(*(GREEN if ok else RED), a_out); ctx.fill()
                if ok:
                    photo(ctx, "delcy", X + pw/2, 985, 118, pop_scale(ft, T["delcy"]), a_out)
                else:
                    photo(ctx, "maduro", X + pw/2, 985, 118, pop_scale(ft, T["maduro4"]), a_out, gray=True)
                ns = fit(ctx, name[1], "black", 52, pw - 40)
                text(ctx, name[0], X + pw/2, 1185, "black", 46, WHITE, a_out, shadow=False)
                text(ctx, name[1], X + pw/2, 1238, "black", ns, WHITE, a_out, shadow=False)
                role = "PRESIDENTA ENCARGADA" if ok else "ACUSADO"
                rs = fit(ctx, role, "xb", 26, pw - 70)
                rw = text_w(ctx, role, "xb", rs)
                rrect(ctx, X + pw/2 - rw/2 - 16, 1258, rw + 32, 42, 4); ctx.set_source_rgba(*RED, a_out); ctx.fill()
                text(ctx, role, X + pw/2, 1288, "xb", rs, WHITE, a_out, shadow=False)
                text(ctx, l1, X + pw/2, 1360, "sb", 36, GB, a_out, shadow=False)
                text(ctx, l2, X + pw/2, 1405, "sb", 36, GB, a_out, shadow=False)
                pk = prog(t, (T["delcy"] + 0.1) if ok else (tt + 0.35), 0.45)
                if ok:
                    if pk > 0: checkmark(ctx, X + pw/2, 780, 0.95, pk, GREEN, a_out)
                else:
                    if pk > 0:
                        sc = 1 + 1.2 * (1 - eoback(pk)) + 0.05 * math.sin(t * 10)
                        ctx.save(); ctx.translate(X + pw/2, 780); ctx.scale(sc, sc)
                        ctx.arc(0, 0, 60, 0, 2*math.pi); ctx.set_source_rgba(*RED, a_out * clamp(pk*3)); ctx.fill()
                        text(ctx, "?", 0, 36, "black", 100, WHITE, a_out * clamp(pk*3), shadow=False)
                        ctx.restore()
            # VS divider glow on maduro
            if t > T["maduro4"]:
                pm = prog(t, T["maduro4"], 0.3)
                rrect(ctx, 520 - 6, 654, 422, 832, 26); ctx.set_source_rgba(*RED, a_out * (1 - 0.5*pm)); ctx.set_line_width(8); ctx.stroke()
    # ---------- 5. SIN DECISIÓN
    if SC[4] - 0.2 < t < SC[5] + 0.3:
        a_out = 1 - prog(t, SC[5] - 0.15, 0.3)
        ph = eo3(prog(t, SC[4], 0.5))
        up = eio3(prog(t, T["juicio"] - 0.4, 0.6))
        hy = lerp(830, 690, up); hs = lerp(1.15, 0.72, up)
        # rotation every 2.2s
        cyc = (t - SC[4]) / 2.2
        k = math.floor(cyc); fr = cyc - k
        ang = (k + eio3(clamp((fr - 0.7) / 0.3))) * math.pi
        sand = clamp(fr / 0.7) if fr < 0.7 else 1 - eio3(clamp((fr - 0.7) / 0.3)) * 0  # visual sand
        sand_v = clamp(fr / 0.7)
        if fr >= 0.7: sand_v = 1.0
        if ph > 0.001: hourglass(ctx, 540, hy, hs * ph, ang, sand_v, a_out * ph)
        pd = prog(t, T["ninguno"] - 0.1, 0.3)
        if pd > 0:
            yb = lerp(1120, 900, up)
            ctx.save(); ctx.translate(540, yb); s_ = lerp(1.0, 0.8, up); ctx.scale(s_, s_)
            slam(ctx, t, T["ninguno"] - 0.1, 0, 0, "DECISIÓN: PENDIENTE", "black", 70, WHITE, a_out, bg=NAVY)
            ctx.restore()
            if t > T["ninguno"]:
                # blinking cursor dots
                n = int((t * 3) % 4)
                text(ctx, "." * n, 540, lerp(1200, 960, up), "black", 60, RED, a_out * (1 - up))
        # timeline
        pt = prog(t, T["juicio"] - 0.1, 2.4)
        if pt > 0:
            y = 1230
            x0, x1 = 120, 860
            pl = eio3(clamp(pt * 1.25))
            ctx.move_to(x0, y); ctx.line_to(x0, y)
            ctx.line_to(lerp(x0, x1, pl), y)
            ctx.set_source_rgba(*GB, 0.5 * a_out); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
            ctx.move_to(x0, y); ctx.line_to(lerp(x0, x1, pl), y)
            gr = cairo.LinearGradient(x0, 0, x1, 0); gr.add_color_stop_rgba(0, 1, 1, 1, a_out); gr.add_color_stop_rgba(1, *RED, a_out)
            ctx.set_source(gr); ctx.set_line_width(8); ctx.stroke()
            months = ["E", "F", "M", "A", "M"]
            for i in range(19):
                xx = lerp(x0, x1, (i + 1) / 19)
                if xx > lerp(x0, x1, pl): break
                yr = i in (0,)
                ctx.move_to(xx, y - (18 if i == 0 else 10)); ctx.line_to(xx, y + (18 if i == 0 else 10))
                ctx.set_source_rgba(1, 1, 1, 0.6 * a_out); ctx.set_line_width(3); ctx.stroke()
            # start
            ctx.arc(x0, y, 16, 0, 2*math.pi); ctx.set_source_rgba(1, 1, 1, a_out); ctx.fill()
            text(ctx, "DIC 2026", x0 - 20, y - 50, "xb", 40, WHITE, a_out, align="l")
            text(ctx, "Audiencia", x0 - 20, y + 70, "sb", 32, GB, a_out, align="l")
            if pl >= 1:
                pe = prog(t, T["juicio"] - 0.1 + 2.4 / 1.25, 0.4)
                pulse_dot(ctx, t, x1, y, a_out * clamp(pe * 3), 1.0)
                pz = eo3(pe)
                text(ctx, "JUNIO 2027", x1 + 30, y - 60 - 20 * (1 - pz), "black", 58, WHITE, a_out * pz, align="r", outline=6)
                txt = "JUICIO"
                w = text_w(ctx, txt, "black", 44)
                rrect(ctx, x1 + 30 - w - 40, y + 44, w + 40, 64, 8); ctx.set_source_rgba(*RED, a_out * pz); ctx.fill()
                text(ctx, txt, x1 + 30 - w/2 - 20, y + 92, "black", 44, WHITE, a_out * pz, shadow=False)
    # ---------- 6. PRECEDENTE
    if SC[5] - 0.2 < t < SC[6] + 0.3:
        a_out = 1 - prog(t, SC[6] - 0.1, 0.35)
        cam = camera(t)
        px, py = proj(cam, -79.52, merc(8.98))
        mx, my = proj(cam, -80.19, merc(25.76))
        if t > T["manuel"] - 0.3:
            pa = prog(t, T["manuel"] - 0.3, 0.3) * a_out
            pulse_dot(ctx, t, px, py, pa, 0.9)
            text(ctx, "PANAMÁ", px + 50, py + 70, "black", 46, WHITE, pa, align="l", outline=6)
        # Noriega silhouette + lower third
        pn = prog(t, T["manuel"] - 0.1, 0.5)
        n_out = prog(t, T["eeuu"] - 0.5, 0.4)
        if pn > 0:
            mvn = eio3(prog(t, T["eeuu"] - 0.5, 0.6))
            photo(ctx, "noriega", lerp(205, 290, mvn), lerp(1095, 880, mvn), lerp(125, 150, mvn), pop_scale(ft, T["manuel"]), a_out)
        lower_third(ctx, t, T["manuel"] + 0.05, 60, 1260, "MANUEL NORIEGA", "PANAMÁ", out_t=T["eeuu"] - 0.5)
        slam(ctx, t, T["alego"] - 0.05, 540, 640, "ALEGÓ INMUNIDAD", "black", 70, WHITE, a_out * (1 - n_out), bg=RED)
        # route
        pr = prog(t, T["eeuu"] + 0.2, 1.1)
        if pr > 0:
            n = 60
            pts = []
            for i in range(n + 1):
                u = i / n
                x = lerp(px, mx, u) + math.sin(u * math.pi) * 170
                y = lerp(py, my, u)
                pts.append((x, y))
            m = int(n * eio3(pr))
            ctx.set_dash([18, 12], -t * 60)
            ctx.move_to(*pts[0])
            for q in pts[1:m + 1]: ctx.line_to(*q)
            ctx.set_source_rgba(1, 1, 1, a_out); ctx.set_line_width(6); ctx.stroke()
            ctx.set_dash([])
            hx, hy = pts[max(m, 1)]
            glow_dot(ctx, hx, hy, 40, RED, a_out)
            ctx.arc(hx, hy, 9, 0, 2*math.pi); ctx.set_source_rgba(1, 1, 1, a_out); ctx.fill()
            text(ctx, "1990", (px + mx)/2 + 200, (py + my)/2, "xb", 36, GB, a_out * clamp(pr * 3), align="l", outline=5)
        if t > T["miami"] - 0.1:
            pm = prog(t, T["miami"] - 0.1, 0.3) * a_out
            pulse_dot(ctx, t, mx, my, pm, 0.9)
            text(ctx, "MIAMI", mx + 45, my - 30, "black", 46, WHITE, pm, align="l", outline=6)
            text(ctx, "Juicio federal", mx + 45, my + 10, "sb", 30, GB, pm, align="l", outline=4)
        stamp(ctx, t, T["condeno"] - 0.02, 440, 905, "CONDENADO", "MIAMI · 1992", a_out)
    # ---------- 7. ENCUESTA
    if t > SC[6] - 0.2:
        ph = eo3(prog(t, T["unpres"] - 0.25, 0.5))
        if ph > 0:
            text(ctx, "¿UN PRESIDENTE DEBE", 520, 600 + 20 * (1 - ph), "black", 58, WHITE, ph, outline=8)
            text(ctx, "TENER INMUNIDAD?", 520, 668 + 20 * (1 - ph), "black", 58, WHITE, ph, outline=8)
        cards = [(T["tener"] - 0.3, 60, BLUE, ["SÍ, DEBE", "TENER", "INMUNIDAD"], -1), (T["onadie"] - 0.15, 520, RED, ["NADIE ESTÁ", "POR ENCIMA", "DE LA LEY"], 1)]
        for (tt, x0, col, lines, d) in cards:
            pc = prog(t, tt, 0.4)
            if pc <= 0: continue
            e = eoback(pc, 1.4)
            X = x0 + d * 520 * (1 - e)
            # idle debate wobble
            wob = math.sin(t * 3.2 + d) * 6 if t > tt + 0.5 else 0
            Y = 760 + wob
            pw, phh = 400, 560
            ctx.save()
            rrect(ctx, X, Y, pw, phh, 28)
            gr = cairo.LinearGradient(0, Y, 0, Y + phh)
            gr.add_color_stop_rgba(0, min(1, col[0] * 1.25), min(1, col[1] * 1.25), min(1, col[2] * 1.25), 0.97)
            gr.add_color_stop_rgba(1, col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 0.97)
            ctx.set_source(gr); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.65); ctx.set_line_width(4); ctx.stroke()
            # icon: hand/shield or scale
            if d < 0:
                shield(ctx, X + pw/2, Y + 130, 0.27, 1.0, 1.0, 1.0)
            else:
                # balance scale icon
                cx_, cy_ = X + pw/2, Y + 130
                ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                tilt = 0.12 * math.sin(t * 2.2)
                ctx.move_to(cx_, cy_ - 60); ctx.line_to(cx_, cy_ + 55); ctx.stroke()
                ctx.move_to(cx_ - 50, cy_ + 58); ctx.line_to(cx_ + 50, cy_ + 58); ctx.stroke()
                lx, ly = cx_ - 75 * math.cos(tilt), cy_ - 45 - 75 * math.sin(tilt)
                rx, ry = cx_ + 75 * math.cos(tilt), cy_ - 45 + 75 * math.sin(tilt)
                ctx.move_to(lx, ly); ctx.line_to(rx, ry); ctx.stroke()
                for (bx, by) in ((lx, ly), (rx, ry)):
                    ctx.move_to(bx, by); ctx.line_to(bx - 28, by + 50); ctx.move_to(bx, by); ctx.line_to(bx + 28, by + 50); ctx.set_line_width(3); ctx.stroke()
                    ctx.arc(bx, by + 50, 30, 0, math.pi); ctx.close_path(); ctx.fill()
            for i, l in enumerate(lines):
                s_ = fit(ctx, l, "black", 58, pw - 70)
                text(ctx, l, X + pw/2, Y + 290 + i * 74, "black", s_, WHITE, 1.0)
            # tap hint
            ctx.restore()
        # VS
        pv = prog(t, T["onadie"] + 0.15, 0.3)
        if pv > 0:
            sc = 1 + 1.5 * (1 - eoback(pv)) + 0.04 * math.sin(t * 8)
            ctx.save(); ctx.translate(490, 1040); ctx.scale(sc, sc)
            ctx.arc(0, 0, 70, 0, 2*math.pi); ctx.set_source_rgba(0.03, 0.06, 0.12, 1); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(6); ctx.stroke()
            text(ctx, "VS", 0, 24, "black", 64, WHITE, 1.0, shadow=False)
            ctx.restore()
            # sparks
            pk = prog(t, T["onadie"] + 0.15, 0.5)
            for k in range(10):
                an = k * math.pi / 5 + 0.3
                r0, r1 = 80 + 120 * pk, 100 + 190 * pk
                ctx.move_to(490 + math.cos(an) * r0, 1040 + math.sin(an) * r0); ctx.line_to(490 + math.cos(an) * r1, 1040 + math.sin(an) * r1)
            ctx.set_source_rgba(1, 0.85, 0.5, 1 - pk); ctx.set_line_width(5); ctx.stroke()
        pk = eo3(prog(t, T["teleo"] - 0.1, 0.45))
        if pk > 0:
            y = 1400 + 30 * (1 - pk)
            w = text_w(ctx, "COMENTA", "black", 60)
            es = emoji_surface()
            ew = 70
            tot = w + 20 + ew
            x0 = 490 - tot/2
            rrect(ctx, x0 - 34, y - 62, tot + 68, 100, 50); ctx.set_source_rgba(1, 1, 1, 0.95 * pk); ctx.fill()
            text(ctx, "COMENTA", x0, y + 8, "black", 60, NAVY, pk, align="l", shadow=False)
            bounce = abs(math.sin(t * 6)) * 10
            ctx.save(); ctx.translate(x0 + w + 20, y - 52 + bounce); sc = ew / es.get_width(); ctx.scale(sc, sc)
            ctx.set_source_surface(es, 0, 0); ctx.paint_with_alpha(pk); ctx.restore()

# ---------------- frame -----------------
GRAIN = None
VIG = None
def init():
    global GRAIN, VIG
    load_base()
    rng = np.random.default_rng(1)
    GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W/2) / (W * 0.62)) ** 2 + ((yy - H/2) / (H * 0.6)) ** 2)
    VIG = np.clip(1 - 0.75 * np.clip(d - 0.45, 0, 1) ** 1.4, 0.15, 1)[..., None].astype(np.float32)

def scene_idx(t):
    for i in range(len(SC) - 1):
        if t < SC[i+1]: return i
    return len(SC) - 2

DIMS = [1.0, 0.8, 0.74, 0.74, 0.78, 1.0, 0.68]
def map_dim(t):
    # how dark the map is behind UI
    i = scene_idx(t)
    base = DIMS[i]
    return base

def hl_list(t):
    a_v = 1 - prog(t, 1.6, 0.5)
    hl = [("VEN", a_v)]
    if t > SC[5]:
        hl.append(("PAN", prog(t, T["manuel"] - 0.4, 0.5)))
        hl.append(("USA", 0.5 * prog(t, T["miami"] - 0.3, 0.5)))
    if t > SC[6]:
        hl.append(("VEN", 0.6 * prog(t, SC[6] + 0.5, 0.6)))
    return hl

def render(ft):
    """ft = real time. returns rgb bytes"""
    vt = ft; fz = None
    for f in FREEZES:
        if f <= ft < f + FREEZE_LEN:
            vt = f; fz = (ft - f) / FREEZE_LEN
    cam = camera(vt)
    # small constant drift: rotation-free parallax
    cx, cy, s = cam
    drift = 1 + 0.004 * math.sin(vt * 0.7)
    cam = (cx + 0.02 * math.sin(vt * 0.31) * 60 / s, cy + 0.02 * math.cos(vt * 0.27) * 60 / s, s * drift)
    mimg = map_image(*cam)
    rgb = np.asarray(mimg, dtype=np.uint8)
    buf = np.empty((H, W, 4), np.uint8)
    buf[..., 0] = rgb[..., 2]; buf[..., 1] = rgb[..., 1]; buf[..., 2] = rgb[..., 0]; buf[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    draw_map_vectors(ctx, vt, cam, hl_list(vt))
    surf.flush()
    # grade map: dim + vignette + navy tint
    f = buf[..., :3].astype(np.float32)
    dim = map_dim(vt)
    # smooth dim transitions
    i = scene_idx(vt)
    if i > 0:
        pd = prog(vt, SC[i], 0.6)
        prev = DIMS[i-1]
        dim = lerp(prev, dim, pd)
    f = f * VIG * dim
    buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    # UI with gentle constant push-in
    ctx = cairo.Context(surf)
    si = scene_idx(vt)
    pz = prog(vt, SC[si], SC[si+1] - SC[si])
    z = 1 + 0.03 * pz
    # top gradient for subtitles
    gr = cairo.LinearGradient(0, 0, 0, 520)
    gr.add_color_stop_rgba(0, 0.02, 0.05, 0.1, 0.75); gr.add_color_stop_rgba(1, 0.02, 0.05, 0.1, 0)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, 520); ctx.fill()
    ctx.save()
    sh = 0.0
    if fz is not None: z *= 1 + 0.035 * eo3(min(1, fz * 3))
    # post-freeze shake
    for fr in FREEZES:
        if fr + FREEZE_LEN <= ft < fr + FREEZE_LEN + 0.25:
            k = 1 - (ft - fr - FREEZE_LEN) / 0.25
            sh = k * 12
    ctx.translate(W/2 + sh * math.sin(ft * 97), H/2 + sh * math.cos(ft * 83)); ctx.scale(z, z); ctx.translate(-W/2, -H/2)
    kicker(ctx, vt, si)
    scene_ui(ctx, vt, ft)
    ctx.restore()
    subtitles(ctx, ft)
    surf.flush()
    out = buf[..., [2, 1, 0]].astype(np.float32)
    # grain
    g = GRAIN[int(ft * FPS) % len(GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    out += g * 5.0
    if fz is not None:
        lum = out.mean(2, keepdims=True)
        k = 0.4
        out = lum * k + out * (1 - k)
        out = (out - 110) * 1.12 + 110
        fl = max(0.0, 1 - fz * 4)
        out = out * (1 - 0.45 * fl) + 255 * 0.45 * fl
    return np.clip(out, 0, 255).astype(np.uint8).tobytes()

_inited = False
def work(fi):
    global _inited
    if not _inited:
        init(); _inited = True
    return render(fi / FPS)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        init()
        for tt in sys.argv[2:]:
            b = render(float(tt))
            Image.frombytes("RGB", (W, H), b).save(D + f"still_{float(tt):06.2f}.png")
            print("saved", tt)
    elif mode == "video":
        from multiprocessing import Pool
        out = sys.argv[2]
        n = int(MAIN_END * FPS)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for k, b in enumerate(pool.imap(work, range(n), chunksize=4)):
                p.stdin.write(b)
                if k % 150 == 0: print(k, n, flush=True)
        p.stdin.close(); p.wait()
    elif mode == "times":
        print(json.dumps({k: round(v, 2) for k, v in T.items()}))
        print("FREEZES", FREEZES); print("SC", SC)
        for c in CHUNKS: print(round(WORDS[c[0]]["s"], 2), " ".join(clean(WORDS[j]["w"]) for j in c))
