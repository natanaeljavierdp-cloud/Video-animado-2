#!/usr/bin/env python3
"""La Ciencia del Remedio — "¿La miel con limón sirve para la tos?"
Animación 2D vectorial (pycairo) 1080x1920 @24fps, sincronizada con la narración.

Uso:
  python3 render_miel_limon.py frame <t> <out.png>        # un fotograma de prueba
  python3 render_miel_limon.py render <outdir> [workers]  # todos los fotogramas -> segmentos lossless
"""
import json, math, os, subprocess, sys
import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
W, H, FPS = 1080, 1920, 24
AUDIO_DUR = 90.358
MAIN_DUR = 91.0          # audio + cola con fundido a negro
NFRAMES = int(round(MAIN_DUR * FPS))

# ---------------------------------------------------------------- colores (del logo)
def hx(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

BG = hx("#f3f8ef"); GREEN = hx("#3fa34d"); DARK = hx("#1f4d3a"); TURQ = hx("#7fd3c4")
RED = hx("#e5482f"); WHITE = hx("#ffffff"); BLACK = hx("#111111")
LIGHTG = hx("#d9eddb"); LIGHTT = hx("#d9f2ed")
HONEY = hx("#f2b134"); HONEY_D = hx("#d98a1c"); HONEY_L = hx("#ffd77a")
LEMON = hx("#f7d83a"); LEMON_D = hx("#e3b51f")
SKIN = hx("#f1c8a4"); TISSUE = hx("#f3b6a6"); TISSUE_D = hx("#e08f80")
GREY = hx("#9fb3a8")

def wa(c, a):
    return (c[0], c[1], c[2], c[3] * a)

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lin(t, t0, t1): return clamp((t - t0) / (t1 - t0)) if t1 != t0 else float(t >= t0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eback(x, s=1.70158):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def ebounce(x):
    x = clamp(x); n, d = 7.5625, 2.75
    if x < 1 / d: return n * x * x
    if x < 2 / d: x -= 1.5 / d; return n * x * x + .75
    if x < 2.5 / d: x -= 2.25 / d; return n * x * x + .9375
    x -= 2.625 / d; return n * x * x + .984375
def pop(t, t0, d=0.45): return eback(lin(t, t0, t0 + d), 2.2)
def fade(t, t0, d=0.3): return eo(lin(t, t0, t0 + d))
def mix(a, b, k): return a + (b - a) * k

# ---------------------------------------------------------------- transcript / subtítulos
WORDS = json.load(open(os.path.join(ROOT, "words.json")))
FIX = {"resultado?": "resultado?", "El": "El"}
GREEN_KEYS = {"MIEL", "LIMÓN", "VERDAD", "CIENCIA", "COCHRANE", "SEIS", "900", "ESTUDIOS", "ALIVIA",
              "DORMIR", "MEJOR", "IGUAL", "CUBRE", "CALMA", "GARGANTA", "FRENAR", "VITAMINA", "C",
              "TIBIO", "AYUDA", "ACOMPAÑA", "REMEDIO", "COMENTA", "CASA", "MEDIAS", "MITO", "RESULTADO",
              "ABUELA", "NIÑOS", "SABOR", "BIEN", "ORGANIZACIONES"}
RED_KEYS = {"NUNCA", "BEBÉ", "MENOR", "AÑO", "BACTERIA", "PELIGROSA", "MÉDICO", "FIEBRE", "ALTA",
            "RESPIRAR", "SEMANAS", "TRES", "IMPORTANTE", "CURA", "PRUEBAS", "FUERTES", "COMBATIR", "CUESTA"}
RED_ZONE = (51.0, 72.0)  # en esta zona las palabras clave rojas se pintan rojas

def build_chunks():
    ws = [dict(w) for w in WORDS]
    for w in ws:
        t = w["w"]
        if t == "resultado?": w["w"] = "resultado?"
        if t == "El" and abs(w["s"] - 18.5) < .1: w["w"] = "¿El"
        if t == "la" and abs(w["s"] - 85.2) < .1: w["w"] = "La"
        if t == "ciencia" and abs(w["s"] - 85.44) < .1: w["w"] = "Ciencia"
        if t == "remedio," and abs(w["s"] - 86.0) < .1: w["w"] = "Remedio,"
    PHR = """¿La miel con limón|de verdad sirve|para la tos?|Tu abuela decía|que sí.|Vamos a ver|qué dice la ciencia.|Empecemos por la miel.|Cochrane,|una de las organizaciones|que más analiza|estudios médicos|en el mundo,|revisó seis estudios|con casi 900 niños.|¿El resultado?|La miel probablemente|alivia la tos|mejor que no tomar nada,|y ayuda a dormir mejor|por la noche.|En algunos casos,|funcionó igual o mejor|que ciertos jarabes comunes.|¿Por qué?|Se cree que|cubre y calma|la garganta irritada,|y que puede ayudar|a frenar|algunos gérmenes.|¿Y el limón?|Aporta vitamina C|y sabor,|y tomarlo tibio|con miel|se siente bien|en la garganta.|Pero no hay|pruebas fuertes|de que el limón|por sí solo|quite la tos.|Ahora,|lo más importante.|Nunca le des miel|a un bebé|menor de un año.|Puede traer|una bacteria|que su cuerpo|todavía no puede|combatir,|y es peligrosa.|Y si la tos|dura más de|tres semanas,|viene con fiebre alta|o te cuesta respirar,|ve al médico.|La miel alivia,|pero no cura.|Entonces,|¿mito o verdad?|Verdad a medias.|La miel ayuda.|El limón,|más que nada, acompaña.|¿Y en tu casa|qué se usaba|para la tos?|Te leo.|Sígueme en|La Ciencia del Remedio,|porque un remedio|sin ciencia|es solo una creencia."""
    sizes = [len(x.split()) for x in PHR.split("|")]
    assert sum(sizes) == len(ws), (sum(sizes), len(ws))
    chunks, i = [], 0
    for n in sizes:
        chunks.append(ws[i:i + n]); i += n
    out = []
    for i, c in enumerate(chunks):
        s = c[0]["s"]
        nxt = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else 999
        e = min(nxt, c[-1]["e"] + 0.6)
        out.append({"s": s, "e": e, "words": [x["w"] for x in c], "ws": [x["s"] for x in c]})
    return out

CHUNKS = build_chunks()

# ---------------------------------------------------------------- tiempos de escenas (s)
SC = [  # (nombre, inicio, fin)
    ("pregunta", 0.0, 3.30),
    ("abuela", 3.30, 7.60),
    ("estudio", 7.60, 18.40),
    ("resultado", 18.40, 31.75),
    ("porque", 31.75, 38.95),
    ("limon", 38.95, 51.05),
    ("advertencia", 51.05, 62.30),
    ("medico", 62.30, 72.00),
    ("veredicto", 72.00, 80.25),
    ("comenta", 80.25, 84.45),
    ("final", 84.45, MAIN_DUR),
]
XF = 0.40  # duración del fundido entre escenas

# medidor: 0 = MITO, 1 = VERDAD
NEEDLE = [(0.0, 0.5), (4.62, 0.58), (21.32, 0.76), (24.86, 0.80), (29.30, 0.84),
          (47.30, 0.66), (71.12, 0.64), (74.90, 0.75)]

# ---------------------------------------------------------------- utilidades de dibujo
FONT = {"black": "Montserrat Black", "xb": "Montserrat ExtraBold", "b": "Montserrat Bold", "sb": "Montserrat SemiBold"}
_fo = cairo.FontOptions(); _fo.set_hint_metrics(cairo.HINT_METRICS_OFF); _fo.set_hint_style(cairo.HINT_STYLE_NONE)
_fo.set_antialias(cairo.ANTIALIAS_GRAY)

def setc(c, col): c.set_source_rgba(*col)

def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()

def fill_rrect(c, x, y, w, h, r, col, shadow=True):
    if shadow:
        for i, a in ((14, .05), (8, .06), (4, .07)):
            rrect(c, x - i * .2, y + i, w + i * .4, h, r + i * .3); setc(c, wa(DARK, a)); c.fill()
    rrect(c, x, y, w, h, r); setc(c, col); c.fill()

def circle(c, x, y, r, col):
    c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); setc(c, col); c.fill()

def font(c, f, size):
    c.select_font_face(FONT[f], cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_options(_fo); c.set_font_size(size)

def tw(c, s, f, size):
    font(c, f, size); return c.text_extents(s).x_advance

def text(c, s, x, y, size, col, f="black", align="c", halo=None, halo_col=WHITE, maxw=None):
    """y = línea base aproximada al centro óptico (centrado vertical en cap-height)."""
    font(c, f, size)
    w = c.text_extents(s).x_advance
    if maxw and w > maxw:
        size *= maxw / w; font(c, f, size); w = c.text_extents(s).x_advance
    xx = x - w / 2 if align == "c" else (x - w if align == "r" else x)
    yy = y + size * 0.36
    c.move_to(xx, yy); c.text_path(s)
    if halo:
        setc(c, halo_col); c.set_line_width(halo); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    setc(c, col); c.fill()
    return w, size

def check(c, x, y, s, col, k=1.0, lw=None):
    """palomita de s px, dibujada progresivamente (k 0..1)."""
    pts = [(x - s * .45, y), (x - s * .12, y + s * .32), (x + s * .5, y - s * .38)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); L = (L1 + L2) * clamp(k)
    if L <= 0: return
    c.set_line_width(lw or s * .2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    if L <= L1:
        f = L / L1; c.line_to(mix(pts[0][0], pts[1][0], f), mix(pts[0][1], pts[1][1], f))
    else:
        c.line_to(*pts[1]); f = (L - L1) / L2; c.line_to(mix(pts[1][0], pts[2][0], f), mix(pts[1][1], pts[2][1], f))
    setc(c, col); c.stroke()

def cross(c, x, y, s, col, lw=None):
    c.set_line_width(lw or s * .2); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x - s / 2, y - s / 2); c.line_to(x + s / 2, y + s / 2)
    c.move_to(x + s / 2, y - s / 2); c.line_to(x - s / 2, y + s / 2); setc(c, col); c.stroke()

def arrow_r(c, x, y, L, col, lw=12):
    c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x, y); c.line_to(x + L, y); c.move_to(x + L - lw * 1.8, y - lw * 1.8); c.line_to(x + L, y)
    c.line_to(x + L - lw * 1.8, y + lw * 1.8); setc(c, col); c.stroke()

class at:
    """contexto: traslada/escala/rota/alfa alrededor de (x,y)."""
    def __init__(self, c, x, y, s=1.0, rot=0.0, alpha=1.0):
        self.c, self.x, self.y, self.s, self.r, self.a = c, x, y, s, rot, alpha
    def __enter__(self):
        c = self.c; c.save(); c.translate(self.x, self.y); c.rotate(self.r)
        c.scale(max(self.s, 1e-4), max(self.s, 1e-4))
        if self.a < 1: c.push_group()
        return c
    def __exit__(self, *a):
        c = self.c
        if self.a < 1: c.pop_group_to_source(); c.paint_with_alpha(max(0, self.a))
        c.restore()

# ---------------------------------------------------------------- ilustraciones (centradas en 0,0)
def honey_jar(c, s=1.0, label=True, fill=1.0):
    c.save(); c.scale(s, s)
    # cuerpo
    rrect(c, -110, -80, 220, 230, 46); setc(c, wa(TURQ, .35)); c.fill()
    c.save(); rrect(c, -110, -80, 220, 230, 46); c.clip()
    top = 150 - 220 * fill
    c.rectangle(-120, top, 240, 300); setc(c, HONEY); c.fill()
    c.rectangle(-120, top, 240, 18); setc(c, HONEY_L); c.fill()
    c.rectangle(52, -80, 30, 240); setc(c, wa(WHITE, .25)); c.fill()
    c.restore()
    rrect(c, -110, -80, 220, 230, 46); setc(c, DARK); c.set_line_width(10); c.stroke()
    # cuello y tapa
    rrect(c, -88, -112, 176, 40, 12); setc(c, DARK); c.fill()
    rrect(c, -100, -150, 200, 52, 16); setc(c, GREEN); c.fill()
    for i in range(-80, 90, 32):
        c.rectangle(i, -146, 8, 44); setc(c, wa(DARK, .25)); c.fill()
    if label:
        rrect(c, -78, -10, 156, 88, 18); setc(c, WHITE); c.fill()
        text(c, "MIEL", 0, 34, 44, DARK, "black")
    c.restore()

def lemon(c, s=1.0, rot=-0.25):
    c.save(); c.scale(s, s); c.rotate(rot)
    # hoja
    c.save(); c.translate(70, -95); c.rotate(-0.6)
    c.move_to(0, 0); c.curve_to(30, -50, 90, -50, 110, -10); c.curve_to(70, 20, 30, 20, 0, 0)
    setc(c, GREEN); c.fill()
    c.move_to(6, -2); c.line_to(100, -12); c.set_line_width(4); setc(c, wa(WHITE, .6)); c.stroke(); c.restore()
    # fruta
    c.move_to(-150, 0)
    c.curve_to(-140, -95, -60, -112, 0, -112); c.curve_to(60, -112, 140, -95, 150, 0)
    c.curve_to(140, 95, 60, 112, 0, 112); c.curve_to(-60, 112, -140, 95, -150, 0); c.close_path()
    setc(c, LEMON); c.fill_preserve(); setc(c, LEMON_D); c.set_line_width(8); c.stroke()
    for xx in (-150, 150):
        circle(c, xx * 1.07, 0, 16, LEMON)
    c.move_to(-160, 0); c.line_to(-150, 0)
    c.save(); c.scale(1, .55); circle(c, -45, -110, 42, wa(WHITE, .45)); c.restore()
    for (px, py) in ((40, 30), (80, -20), (-20, 60), (10, -50), (-70, 20)):
        circle(c, px, py, 4, wa(LEMON_D, .6))
    c.restore()

def lemon_slice(c, s=1.0):
    c.save(); c.scale(s, s)
    circle(c, 0, 0, 90, LEMON_D); circle(c, 0, 0, 78, hx("#fff3c4")); circle(c, 0, 0, 70, LEMON)
    for i in range(8):
        a0 = i * math.pi / 4 + .08; a1 = (i + 1) * math.pi / 4 - .08
        c.move_to(math.cos((a0 + a1) / 2) * 10, math.sin((a0 + a1) / 2) * 10)
        c.arc(0, 0, 62, a0, a1); c.close_path(); setc(c, hx("#fbe56f")); c.fill()
    c.restore()

def grandma(c, s=1.0, t=0.0):
    c.save(); c.scale(s, s)
    sway = math.sin(t * 2.2) * 0.03; c.rotate(sway)
    # cuerpo (chaqueta)
    c.move_to(-170, 260); c.curve_to(-170, 120, -110, 60, 0, 60); c.curve_to(110, 60, 170, 120, 170, 260)
    c.close_path(); setc(c, TURQ); c.fill()
    c.move_to(-40, 66); c.line_to(0, 150); c.line_to(40, 66); c.close_path(); setc(c, WHITE); c.fill()
    for yy in (170, 215): circle(c, 0, yy, 9, DARK)
    # cuello
    rrect(c, -30, 20, 60, 50, 20); setc(c, SKIN); c.fill()
    # pelo trasero + moño
    circle(c, 0, -150, 52, hx("#e6e9ea")); circle(c, 0, -60, 118, hx("#e6e9ea"))
    # cara
    circle(c, 0, -50, 100, SKIN)
    # flequillo
    c.move_to(-104, -60); c.curve_to(-100, -160, 100, -160, 104, -60); c.curve_to(60, -120, -60, -120, -104, -60)
    setc(c, hx("#f7f8f8")); c.fill()
    # gafas
    blink = 1.0 if (t % 3.1) > .12 else .15
    for xx in (-40, 40):
        c.new_sub_path(); c.arc(xx, -45, 28, 0, 2 * math.pi); setc(c, wa(WHITE, .5)); c.fill_preserve()
        setc(c, DARK); c.set_line_width(7); c.stroke()
        c.save(); c.translate(xx, -45); c.scale(1, blink); circle(c, 0, 0, 8, DARK); c.restore()
    c.move_to(-12, -45); c.line_to(12, -45); c.set_line_width(6); c.stroke()
    # mejillas y sonrisa
    circle(c, -62, 0, 15, wa(hx("#f29a8a"), .55)); circle(c, 62, 0, 15, wa(hx("#f29a8a"), .55))
    c.new_sub_path(); c.arc(0, 0, 32, 0.25, math.pi - .25); setc(c, DARK); c.set_line_width(7); c.stroke()
    c.restore()

def speech_bubble(c, w, h, tail_left=True):
    rrect(c, -w / 2, -h / 2, w, h, 40)
    setc(c, WHITE); c.fill_preserve(); setc(c, DARK); c.set_line_width(8); c.stroke()
    tx = -w / 2 + 70 if tail_left else w / 2 - 70
    c.move_to(tx - 20, h / 2 - 4); c.line_to(tx - 50 if tail_left else tx + 50, h / 2 + 60); c.line_to(tx + 30, h / 2 - 4)
    setc(c, WHITE); c.fill_preserve(); setc(c, DARK); c.stroke()
    c.rectangle(tx - 16, h / 2 - 14, 42, 12); setc(c, WHITE); c.fill()

def flask(c, s=1.0, t=0.0, liquid=TURQ):
    c.save(); c.scale(s, s)
    c.move_to(-40, -150); c.line_to(-40, -40); c.line_to(-130, 120); c.curve_to(-140, 140, -130, 150, -105, 150)
    c.line_to(105, 150); c.curve_to(130, 150, 140, 140, 130, 120); c.line_to(40, -40); c.line_to(40, -150)
    path = c.copy_path()
    setc(c, wa(WHITE, .7)); c.fill()
    c.save(); c.append_path(path); c.clip()
    yy = 40 + math.sin(t * 3) * 4
    c.move_to(-200, yy)
    for i in range(0, 401, 20):
        c.line_to(-200 + i, yy + math.sin(i * .05 + t * 4) * 5)
    c.line_to(200, 200); c.line_to(-200, 200); c.close_path(); setc(c, liquid); c.fill()
    for k in range(4):
        ph = (t * .6 + k * .27) % 1
        circle(c, -50 + k * 32, 140 - ph * 100, 8 + k % 2 * 4, wa(WHITE, .7 * (1 - ph)))
    c.restore()
    c.append_path(path); setc(c, DARK); c.set_line_width(10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    rrect(c, -60, -165, 120, 18, 9); setc(c, DARK); c.fill()
    c.restore()

def leaf(c, s=1.0, col=GREEN):
    c.save(); c.scale(s, s)
    c.move_to(0, 60); c.curve_to(-60, 20, -50, -50, 0, -70); c.curve_to(50, -50, 60, 20, 0, 60)
    setc(c, col); c.fill()
    c.move_to(0, 58); c.line_to(0, -60); c.set_line_width(4); setc(c, wa(WHITE, .6)); c.stroke()
    c.restore()

def mug(c, s=1.0, t=0.0, steam=True, col=TURQ, teabag=False):
    c.save(); c.scale(s, s)
    c.new_sub_path(); c.arc(95, 0, 42, -math.pi / 2, math.pi / 2); setc(c, DARK); c.set_line_width(18); c.stroke()
    rrect(c, -90, -70, 190, 170, 34); setc(c, col); c.fill()
    rrect(c, -90, -70, 190, 30, 14); setc(c, wa(DARK, .15)); c.fill()
    if teabag:
        c.move_to(40, -70); c.line_to(60, -10); setc(c, DARK); c.set_line_width(4); c.stroke()
        rrect(c, 44, -14, 34, 40, 6); setc(c, GREEN); c.fill()
    if steam:
        c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for k, xx in enumerate((-40, 0, 40)):
            ph = (t * .7 + k * .33) % 1
            c.move_to(xx, -90 - ph * 30)
            for i in range(1, 9):
                c.line_to(xx + math.sin(i * .8 + t * 3 + k) * 10, -90 - ph * 30 - i * 11)
            setc(c, wa(GREY, .8 * (1 - ph))); c.stroke()
    c.restore()

def syrup(c, s=1.0):
    c.save(); c.scale(s, s)
    rrect(c, -26, -150, 52, 40, 8); setc(c, DARK); c.fill()
    rrect(c, -36, -118, 72, 30, 6); setc(c, DARK); c.fill()
    c.move_to(-36, -92); c.curve_to(-80, -70, -80, -50, -80, -30); c.line_to(-80, 110)
    c.curve_to(-80, 130, -70, 140, -50, 140); c.line_to(50, 140); c.curve_to(70, 140, 80, 130, 80, 110)
    c.line_to(80, -30); c.curve_to(80, -50, 80, -70, 36, -92); c.close_path()
    setc(c, hx("#b3542f")); c.fill()
    rrect(c, -60, -10, 120, 90, 12); setc(c, WHITE); c.fill()
    c.rectangle(-12, 8, 24, 54); c.rectangle(-27, 23, 54, 24); setc(c, GREEN); c.fill()
    c.restore()

def ginger(c, s=1.0):
    c.save(); c.scale(s, s)
    col = hx("#d9b27c"); dk = hx("#b08850")
    for (x, y, rx, ry, r) in ((-50, 20, 70, 42, .2), (40, 0, 75, 46, -.3), (-10, -40, 40, 55, .1), (90, -50, 32, 45, .5), (-100, -20, 30, 40, -.4)):
        c.save(); c.translate(x, y); c.rotate(r); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        setc(c, col); c.fill_preserve(); setc(c, dk); c.set_line_width(5); c.stroke()
    for (x, y) in ((-60, 30), (30, 10), (60, -10), (-20, -30)):
        c.move_to(x - 12, y); c.line_to(x + 12, y + 4); setc(c, dk); c.set_line_width(4); c.stroke()
    c.restore()

def baby(c, s=1.0, col=WHITE, bg=RED):
    c.save(); c.scale(s, s)
    # manta
    c.move_to(-95, 150); c.curve_to(-110, 60, -70, 20, 0, 20); c.curve_to(70, 20, 110, 60, 95, 150); c.close_path()
    setc(c, col); c.fill()
    # cabeza
    circle(c, 0, -50, 78, col)
    c.move_to(-6, -128); c.curve_to(-30, -150, 10, -170, 18, -146); setc(c, col); c.set_line_width(9); c.stroke()
    for xx in (-28, 28): circle(c, xx, -55, 9, bg)
    circle(c, 0, -14, 16, bg); circle(c, 0, -14, 7, col)
    c.restore()

def germ(c, s=1.0, t=0.0, mood=0.0, col=hx("#6bbf59")):
    """mood 0 = enfadado, 1 = mareado / frenado"""
    c.save(); c.scale(s, s)
    n = 9
    for i in range(n):
        a = i * 2 * math.pi / n + t * .8
        x0, y0 = math.cos(a) * 40, math.sin(a) * 40
        x1, y1 = math.cos(a) * 62, math.sin(a) * 62
        c.move_to(x0, y0); c.line_to(x1, y1); setc(c, DARK); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
        circle(c, x1, y1, 9, col)
    wob = 1 + math.sin(t * 6) * .04
    c.save(); c.scale(wob, 1 / wob); circle(c, 0, 0, 48, col); c.restore()
    circle(c, -16, 18, 7, wa(DARK, .25)); circle(c, 20, -22, 5, wa(DARK, .25))
    for xx in (-16, 16):
        circle(c, xx, -6, 11, WHITE)
        if mood < .5:
            circle(c, xx + 2, -4, 6, DARK)
        else:
            c.save(); c.translate(xx, -6)
            c.move_to(-6, -6); c.line_to(6, 6); c.move_to(6, -6); c.line_to(-6, 6)
            setc(c, DARK); c.set_line_width(4); c.stroke(); c.restore()
    # cejas / boca
    if mood < .5:
        c.move_to(-28, -24); c.line_to(-6, -16); c.move_to(28, -24); c.line_to(6, -16)
        setc(c, DARK); c.set_line_width(6); c.stroke()
        c.new_sub_path(); c.arc(0, 28, 12, math.pi + .3, 2 * math.pi - .3); c.stroke()
    else:
        c.move_to(-14, 24)
        for i in range(1, 8): c.line_to(-14 + i * 4, 24 + (4 if i % 2 else -4))
        setc(c, DARK); c.set_line_width(4); c.stroke()
    c.restore()

def moon(c, s=1.0, t=0.0):
    c.save(); c.scale(s, s)
    circle(c, 0, 0, 110, DARK)
    c.save(); c.new_sub_path(); c.arc(0, 0, 80, 0, 2 * math.pi); c.new_sub_path(); c.arc(-38, -26, 72, 0, 2 * math.pi)
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.clip()
    circle(c, 0, 0, 80, hx("#fff0b8")); c.restore()
    for k, (x, y) in enumerate(((-55, 40), (-20, 70), (45, -60))):
        a = .5 + .5 * math.sin(t * 4 + k * 2)
        star(c, x, y, 12, wa(HONEY_L, .4 + .6 * a))
    c.restore()

def star(c, x, y, r, col):
    c.move_to(x, y - r)
    for i in range(1, 10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * .45
        c.line_to(x + math.cos(a) * rr, y + math.sin(a) * rr)
    c.close_path(); setc(c, col); c.fill()

def clipboard(c, w=640, h=760):
    rrect(c, -w / 2, -h / 2, w, h, 36); setc(c, DARK); c.fill()
    rrect(c, -w / 2 + 30, -h / 2 + 50, w - 60, h - 80, 18); setc(c, WHITE); c.fill()
    rrect(c, -110, -h / 2 - 30, 220, 90, 22); setc(c, TURQ); c.fill()
    rrect(c, -40, -h / 2 - 50, 80, 50, 20); setc(c, TURQ); c.fill()
    circle(c, 0, -h / 2 - 28, 12, DARK)

def stethoscope(c, s=1.0, col=WHITE):
    c.save(); c.scale(s, s); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(-50, -70); c.line_to(-50, -20); c.curve_to(-50, 40, 50, 40, 50, -20); c.line_to(50, -70)
    setc(c, col); c.stroke()
    c.move_to(0, 28); c.curve_to(0, 90, 80, 90, 80, 40); c.stroke()
    circle(c, 80, 30, 22, col); circle(c, 80, 30, 9, wa(DARK, .0))
    for xx in (-50, 50): circle(c, xx, -74, 9, col)
    c.restore()

def plus_sign(c, x, y, s, col):
    c.rectangle(x - s * .18, y - s / 2, s * .36, s); c.rectangle(x - s / 2, y - s * .18, s, s * .36); setc(c, col); c.fill()

# ---------------------------------------------------------------- fondo de laboratorio
def background(c, t):
    setc(c, BG); c.paint()
    # cuadrícula suave
    c.set_line_width(2); setc(c, wa(TURQ, .13))
    off = (t * 6) % 60
    for x in range(-60, W + 60, 60):
        c.move_to(x + off, 0); c.line_to(x + off, H)
    for y in range(0, H + 60, 60):
        c.move_to(0, y + off * .5); c.line_to(W, y + off * .5)
    c.stroke()
    # estantería con frascos (decoración)
    sy = 1700
    c.rectangle(0, sy, W, 16); setc(c, wa(DARK, .08)); c.fill()
    for i, x in enumerate((90, 230, 840, 990)):
        hh = (120, 80, 100, 140)[i]
        rrect(c, x - 40, sy - hh, 80, hh, 18); setc(c, wa(TURQ if i % 2 else GREEN, .12)); c.fill()
        rrect(c, x - 26, sy - hh - 22, 52, 26, 6); setc(c, wa(DARK, .08)); c.fill()
    # hojas y burbujas flotando
    for k in range(9):
        ph = ((t * .03 + k * .113) % 1)
        x = (k * 137) % W + math.sin(t * .5 + k) * 30
        y = H + 80 - ph * (H + 200)
        if k % 3 == 0:
            with at(c, x, y, .45, math.sin(t * .6 + k) * .6, .10): leaf(c, 1, GREEN)
        else:
            c.new_sub_path(); c.arc(x, y, 14 + k % 4 * 6, 0, 2 * math.pi)
            setc(c, wa(TURQ, .22)); c.set_line_width(4); c.stroke()

# ---------------------------------------------------------------- elementos fijos
METER = dict(x=36, y=1350, w=330, h=230)

def needle_val(t):
    v = NEEDLE[0][1]
    for i in range(1, len(NEEDLE)):
        t0, p = NEEDLE[i]
        k = lin(t, t0, t0 + 0.9)
        if k > 0:
            prev = v
            v = mix(prev, p, eback(k, 2.0))
    # en la pregunta inicial la aguja "busca" de lado a lado
    if 1.3 <= t < 3.3:
        v = 0.5 + 0.38 * math.sin((t - 1.3) * 5.0) * (1 - lin(t, 2.6, 3.3))
    if 72.14 <= t < 74.9:
        v = v + 0.10 * math.sin((t - 72.14) * 9) * (1 - lin(t, 74.3, 74.9))
    return v + 0.006 * math.sin(t * 7.3)

def meter(c, t):
    a = fade(t, 1.25, .35) * (1 - fade(t, 84.4, .4))
    if a <= 0: return
    s = pop(t, 1.25, .5)
    m = METER
    cx, cy = m["x"] + m["w"] / 2, m["y"] + m["h"] / 2
    # en el veredicto el medidor se resalta
    hl = fade(t, 72.1, .4) * (1 - fade(t, 80.0, .4))
    s *= 1 + .06 * hl
    with at(c, cx, cy, s, 0, a):
        x, y, w, h = -m["w"] / 2, -m["h"] / 2, m["w"], m["h"]
        fill_rrect(c, x, y, w, h, 30, WHITE)
        if hl > 0:
            rrect(c, x, y, w, h, 30); setc(c, wa(GREEN, hl)); c.set_line_width(6); c.stroke()
        text(c, "MEDIDOR DE VERDAD", 0, y + 30, 22, DARK, "xb")
        gx, gy, R = 0, y + 175, 112
        segs = [(GREY, 0, .33), (TURQ, .33, .66), (GREEN, .66, 1.0)]
        c.set_line_width(30); c.set_line_cap(cairo.LINE_CAP_BUTT)
        for col, a0, a1 in segs:
            c.new_sub_path(); c.arc(gx, gy, R, math.pi + a0 * math.pi + .01, math.pi + a1 * math.pi - .01)
            setc(c, col); c.stroke()
        for i in range(11):
            ang = math.pi + i / 10 * math.pi
            c.move_to(gx + math.cos(ang) * (R - 26), gy + math.sin(ang) * (R - 26))
            c.line_to(gx + math.cos(ang) * (R - 18 - (6 if i % 5 == 0 else 0)), gy + math.sin(ang) * (R - 18 - (6 if i % 5 == 0 else 0)))
        c.set_line_width(3); setc(c, wa(DARK, .5)); c.stroke()
        text(c, "MITO", gx - R + 4, gy + 30, 22, DARK, "black")
        text(c, "VERDAD", gx + R - 10, gy + 30, 22, GREEN, "black")
        v = clamp(needle_val(t), 0, 1)
        ang = math.pi + v * math.pi
        c.save(); c.translate(gx, gy); c.rotate(ang)
        c.move_to(0, -9); c.line_to(R - 22, 0); c.line_to(0, 9); c.close_path(); setc(c, DARK); c.fill()
        c.restore()
        circle(c, gx, gy, 16, DARK); circle(c, gx, gy, 7, TURQ)

def progress(c, t):
    k = clamp(t / AUDIO_DUR)
    c.rectangle(0, 0, W, 12); setc(c, wa(TURQ, .45)); c.fill()
    c.rectangle(0, 0, W * k, 12); setc(c, GREEN); c.fill()
    circle(c, W * k, 6, 9, DARK)

SUB_Y = 255
def subtitles(c, t):
    for ch in CHUNKS:
        if ch["s"] - 0.02 <= t < ch["e"]:
            break
    else:
        return
    words = [w.upper() for w in ch["words"]]
    size = 92
    sp = size * .28
    def wid(sz): return sum(tw(c, w, "black", sz) for w in words) + sp * (len(words) - 1) * sz / size
    tot = wid(size)
    if tot > 980:
        size *= 980 / tot; sp = size * .28; tot = wid(size)
    k = lin(t, ch["s"] - .02, ch["s"] + .16)
    sc = mix(.75, 1.0, eback(k, 2.5)); al = clamp(k * 2.5)
    out = 1 - lin(t, ch["e"] - .08, ch["e"])
    with at(c, W / 2, SUB_Y, sc, 0, al * out):
        x = -tot / 2
        for w, ws in zip(words, ch["ws"]):
            core = w.strip("¿?¡!.,")
            col = BLACK
            if core in RED_KEYS and RED_ZONE[0] <= t <= RED_ZONE[1]: col = RED
            elif core in GREEN_KEYS: col = GREEN
            if "MITO" == core and 72 < t < 75: col = BLACK
            # palabra aún no dicha: un poco más tenue
            said = t >= ws - .03
            ww = tw(c, w, "black", size)
            lift = -8 * (1 - eo(lin(t, ws - .03, ws + .12))) if said else 0
            # sombra
            text(c, w, x + 4, 7 + lift, size, wa(DARK, .18), "black", "l", halo=22, halo_col=wa(DARK, .18))
            text(c, w, x, lift, size, col if said else wa(col, .45), "black", "l", halo=20, halo_col=WHITE)
            x += ww + sp

# ---------------------------------------------------------------- escenas
# zona de escena: y 430..1330 (centro 880) a todo lo ancho, + franja inferior derecha (x 400..1040, y 1350..1600)
CY = 880

def sc_pregunta(c, t, lt):
    # frasco de miel izquierda, limón derecha
    k1 = pop(t, 0.10, .6); k2 = pop(t, 0.55, .6)
    bob = math.sin(t * 2) * 8
    with at(c, 270, CY + 150 + bob, k1 * 1.05, -.08): honey_jar(c)
    with at(c, 810, CY + 150 - bob, k2 * .95, .1): lemon(c)
    # VS central
    kv = pop(t, 0.9, .4)
    with at(c, W / 2, CY + 150, kv):
        circle(c, 0, 0, 56, DARK); text(c, "+", 0, -4, 80, WHITE, "black")
    # título
    kt = pop(t, 1.3, .55)
    with at(c, W / 2, CY - 230, kt, math.sin(t * 3) * .015):
        fill_rrect(c, -440, -95, 880, 190, 40, DARK)
        text(c, "¿MITO O VERDAD?", 0, 0, 92, WHITE, "black", maxw=820)
    # destellos
    for i in range(6):
        a = i * math.pi / 3 + t
        r = 470 + 15 * math.sin(t * 4 + i)
        star(c, W / 2 + math.cos(a) * r * .95, CY - 230 + math.sin(a) * r * .32, 14, wa(HONEY, kt * .8))

def sc_abuela(c, t, lt):
    k = pop(t, 3.35, .6)
    with at(c, 330, CY + 200, k * 1.15): grandma(c, 1, t)
    kb = pop(t, 3.9, .5)
    with at(c, 680, CY - 140, kb):
        speech_bubble(c, 560, 220, True)
        text(c, "¡Miel con limón!", 0, -6, 62, DARK, "black", maxw=500)
    # pequeños íconos miel + limón en el globo
    kk = pop(t, 4.3, .4)
    with at(c, 560, CY + 90, kk * .45, -.2): honey_jar(c, label=False)
    with at(c, 800, CY + 90, kk * .40, .2): lemon(c)
    # "¿qué dice la ciencia?" -> matraz
    kf = pop(t, 6.3, .5)
    with at(c, 800, CY + 300, kf * .85): flask(c, 1, t)
    with at(c, 800, CY + 480, kf):
        fill_rrect(c, -200, -40, 400, 80, 40, GREEN, False)
        text(c, "¿QUÉ DICE LA CIENCIA?", 0, 0, 30, WHITE, "black", maxw=370)

def counter_val(t):
    k = eo(lin(t, 16.30, 17.70))
    return int(round(899 * k))

def sc_estudio(c, t, lt):
    # "Empecemos por la miel": frasco al centro que luego se aparta
    kj = pop(t, 7.70, .55)
    away = eio(lin(t, 9.3, 10.0))
    jx = mix(W / 2, 170, away); jy = mix(CY + 40, CY - 300, away); js = mix(1.5, .55, away)
    with at(c, jx, jy, kj * js, math.sin(t * 2) * .05, 1 - fade(t, 9.4, .4)):
        honey_jar(c, fill=0.55 + .45 * eo(lin(t, 7.9, 9.0)))
    if t < 9.3:
        with at(c, W / 2, CY + 330, pop(t, 8.6, .4)):
            text(c, "EMPECEMOS POR LA MIEL", 0, 0, 44, DARK, "black", maxw=900)
    # ficha de estudio
    ks = lin(t, 9.50, 10.15)
    if ks <= 0: return
    y0 = mix(1500, CY + 20, eback(ks, 1.4))
    rot = mix(.25, -.02, eo(ks))
    with at(c, W / 2 + 30, y0, 1, rot):
        fill_rrect(c, -400, -390, 800, 780, 40, WHITE)
        rrect(c, -400, -390, 800, 150, 40); setc(c, DARK); c.fill()
        c.rectangle(-400, -280, 800, 40); setc(c, DARK); c.fill()
        text(c, "FICHA DE ESTUDIO", -350, -345, 26, TURQ, "xb", "l")
        text(c, "COCHRANE", -350, -290, 66, WHITE, "black", "l")
        # ícono documento
        rrect(c, 240, -360, 110, 130, 14); setc(c, WHITE); c.fill()
        for i in range(4):
            rrect(c, 258, -330 + i * 24, 74 - (i == 3) * 30, 9, 4); setc(c, TURQ); c.fill()
        # línea 1: Revisión de 6 estudios
        k6 = pop(t, 15.00, .45)
        with at(c, 0, -150, k6):
            text(c, "REVISIÓN DE", -75, 0, 48, DARK, "black", "r")
            circle(c, 15, 0, 58, GREEN); text(c, "6", 15, 0, 78, WHITE, "black")
            text(c, "ESTUDIOS", 92, 0, 48, DARK, "black", "l")
        # mini fichas apiladas (6)
        for i in range(6):
            kk = pop(t, 15.15 + i * .08, .35)
            with at(c, -250 + i * 100, -45, kk * .9, (i - 2.5) * .05):
                rrect(c, -36, -40, 72, 84, 10); setc(c, LIGHTT); c.fill()
                for j in range(3):
                    rrect(c, -24, -26 + j * 20, 48 - (j == 2) * 18, 7, 3); setc(c, TURQ); c.fill()
        # organización que analiza estudios en el mundo
        kg = pop(t, 10.70, .5) * (1 - fade(t, 14.6, .35))
        if kg > 0:
            with at(c, 0, -60, kg):
                circle(c, 0, -40, 120, TURQ)
                c.save(); c.new_sub_path(); c.arc(0, -40, 120, 0, 2 * math.pi); c.clip()
                for (ex, ey, er) in ((-50, -80, 55), (40, -20, 45), (-20, 40, 40), (80, -100, 30)):
                    circle(c, ex + math.sin(t) * 6, ey, er, GREEN)
                c.restore()
                c.new_sub_path(); c.arc(0, -40, 120, 0, 2 * math.pi); setc(c, DARK); c.set_line_width(8); c.stroke()
                # lupa
                with at(c, 110, 40, 1, math.sin(t * 2) * .1):
                    circle(c, 0, 0, 52, wa(WHITE, .6))
                    c.new_sub_path(); c.arc(0, 0, 52, 0, 2 * math.pi); setc(c, DARK); c.set_line_width(14); c.stroke()
                    c.move_to(36, 36); c.line_to(90, 90); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            k2 = pop(t, 12.62, .45) * (1 - fade(t, 14.6, .35))
            with at(c, 0, 250, k2):
                text(c, "ANALIZA ESTUDIOS MÉDICOS", 0, -30, 44, DARK, "black", maxw=700)
                text(c, "EN TODO EL MUNDO", 0, 30, 44, GREEN, "black", maxw=700)
        if t < 14.9: return
        # separador
        c.rectangle(-340, 30, 680, 4); setc(c, wa(TURQ, .7)); c.fill()
        # contador
        kc = fade(t, 16.0, .3)
        if kc > 0:
            n = counter_val(t)
            punch = 1 + .12 * (1 - eo(lin(t, 17.7, 18.1))) * (t >= 17.7)
            with at(c, 0, 180, punch, 0, kc):
                text(c, f"{n}", 0, 0, 200, GREEN, "black")
            with at(c, 0, 320, pop(t, 17.40, .4)):
                # íconos de niños
                for xx in (-330, -240, 240, 330):
                    circle(c, xx, -10, 22, TURQ)
                    c.move_to(xx - 30, 40); c.curve_to(xx - 30, 10, xx + 30, 10, xx + 30, 40); c.close_path(); setc(c, TURQ); c.fill()
                text(c, "NIÑOS", 0, 6, 62, DARK, "black")

def sc_resultado(c, t, lt):
    kt = pop(t, 18.45, .45)
    with at(c, W / 2, 500, kt):
        fill_rrect(c, -330, -55, 660, 110, 55, DARK, False)
        text(c, "EL RESULTADO", 0, 0, 52, WHITE, "black")
    # gráfico de barras
    gone = 1 - fade(t, 26.6, .5)
    kg = fade(t, 19.6, .4) * gone
    gx, gy, gh = 140, 1240, 560  # eje
    if kg > 0:
        with at(c, 0, 0, 1, 0, kg):
            fill_rrect(c, 70, 600, 940, 720, 40, WHITE)
            text(c, "ALIVIO DE LA TOS", W / 2, 655, 38, DARK, "black")
            c.move_to(gx, 700); c.line_to(gx, gy); c.line_to(980, gy); setc(c, DARK); c.set_line_width(6); c.stroke()
            for i in range(1, 5):
                c.move_to(gx, gy - i * 110); c.line_to(980, gy - i * 110)
            setc(c, wa(TURQ, .35)); c.set_line_width(2); c.stroke()
            # barras
            bars = [("NADA", 0.32, GREY, 22.90), ("MIEL", 0.86, GREEN, 21.30)]
            for i, (lab, val, col, t0) in enumerate(bars):
                bx = 260 + i * 330
                k = eback(lin(t, t0, t0 + .9), 1.2)
                hh = 480 * val * k
                if hh > 0:
                    rrect(c, bx, gy - hh, 220, hh + 14, 20); setc(c, col); c.fill()
                    c.rectangle(bx, gy - 4, 220, 18); setc(c, col); c.fill()
                    if lab == "MIEL" and k > .6:
                        with at(c, bx + 110, gy - hh - 80, pop(t, t0 + .5, .4) * .42): honey_jar(c, label=False)
                text(c, lab, bx + 110, gy + 40, 40, DARK if lab == "MIEL" else wa(DARK, .7), "black")
            # flecha "mejor"
            ka = pop(t, 22.12, .4)
            if ka > 0:
                with at(c, 920, 820, ka):
                    c.move_to(0, 70); c.line_to(0, -40); setc(c, GREEN); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
                    c.move_to(-30, -10); c.line_to(0, -50); c.line_to(30, -10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
                    text(c, "ALIVIA", 0, 110, 28, GREEN, "black")
                    text(c, "MÁS", 0, 142, 28, GREEN, "black")
    # luna: duermen mejor
    km = pop(t, 24.80, .5)
    if km > 0:
        with at(c, 720, 1470, km, 0, gone):
            fill_rrect(c, -300, -100, 600, 200, 100, DARK)
            with at(c, -195, 0, .72): moon(c, 1, t)
            text(c, "DUERMEN", 60, -32, 50, WHITE, "black")
            text(c, "MEJOR", 60, 30, 50, TURQ, "black")
    # en algunos casos, igual o mejor que ciertos jarabes
    kj = lin(t, 26.6, 27.2)
    if kj > 0:
        kk = pop(t, 28.10, .5)
        with at(c, W / 2, 760, kk):
            fill_rrect(c, -380, -90, 760, 180, 40, WHITE)
            text(c, "EN ALGUNOS CASOS", 0, 0, 52, DARK, "black", maxw=700)
        # miel = / ≥ jarabe
        k1 = pop(t, 28.50, .45); k2 = pop(t, 30.40, .45); k3 = pop(t, 28.94, .45)
        with at(c, 280, 1080, k1 * .95, -.05): honey_jar(c)
        with at(c, W / 2, 1080, k3):
            circle(c, 0, 0, 80, GREEN)
            text(c, "=", 0, -6, 90, WHITE, "black")
        with at(c, 800, 1080, k2 * 1.05, .06): syrup(c)
        kl = pop(t, 30.90, .45)
        with at(c, W / 2, 1290, kl):
            fill_rrect(c, -460, -55, 920, 110, 55, GREEN, False)
            text(c, "IGUAL O MEJOR QUE CIERTOS JARABES", 0, 0, 34, WHITE, "black", maxw=860)

def sc_porque(c, t, lt):
    kt = pop(t, 31.85, .45)
    with at(c, W / 2, 500, kt):
        fill_rrect(c, -230, -60, 460, 120, 60, DARK, False)
        text(c, "¿POR QUÉ?", 0, 0, 60, WHITE, "black")
    # corte de garganta (tubo vertical)
    kg = fade(t, 32.2, .5)
    cx, top, bot = W / 2, 620, 1320
    with at(c, 0, 0, 1, 0, kg):
        # cuello
        rrect(c, cx - 300, top, 600, bot - top + 60, 90); setc(c, LIGHTT); c.fill()
        rrect(c, cx - 300, top, 600, bot - top + 60, 90); setc(c, TURQ); c.set_line_width(6); c.stroke()
        # pared de la garganta (tejido)
        calm = eio(lin(t, 34.4, 35.6))
        wall = (mix(TISSUE_D[0], TISSUE[0], calm), mix(TISSUE_D[1], TISSUE[1], calm), mix(TISSUE_D[2], TISSUE[2], calm), 1)
        c.move_to(cx - 200, top + 20)
        for i in range(0, 41):
            y = top + 20 + i * (bot - top) / 40
            c.line_to(cx - 200 + math.sin(i * .5) * 10, y)
        c.line_to(cx + 200, bot + 20)
        for i in range(40, -1, -1):
            y = top + 20 + i * (bot - top) / 40
            c.line_to(cx + 200 + math.sin(i * .5 + 1) * 10, y)
        c.close_path(); setc(c, wall); c.fill()
        # canal interior
        rrect(c, cx - 120, top, 240, bot - top + 40, 60); setc(c, hx("#fbe3dc")); c.fill()
        # irritación (rayitas) que se calman
        irr = 1 - calm
        if irr > 0:
            for i in range(7):
                y = top + 90 + i * 95
                for side in (-1, 1):
                    xx = cx + side * 150
                    jit = math.sin(t * 20 + i) * 4 * irr
                    c.move_to(xx - 18 + jit, y - 14); c.line_to(xx + 4, y); c.line_to(xx - 14, y + 6); c.line_to(xx + 14, y + 20)
                    setc(c, wa(hx("#c8463a"), .8 * irr)); c.set_line_width(5); c.stroke()
        # capa de miel que baja y cubre las paredes
        kh = eio(lin(t, 33.70, 35.20))
        if kh > 0:
            yb = top + (bot - top + 20) * kh
            for side in (-1, 1):
                c.move_to(cx + side * 118, top)
                for i in range(0, 21):
                    y = top + (yb - top) * i / 20
                    c.line_to(cx + side * (118 - 6 * math.sin(i * .9 + t * 2)), y)
                c.curve_to(cx + side * 118, yb + 40, cx + side * 150, yb + 40, cx + side * 155, yb)
                c.line_to(cx + side * 165, top)
                c.close_path(); setc(c, wa(HONEY, .95)); c.fill()
                c.move_to(cx + side * 132, top + 10); c.line_to(cx + side * 132, max(top + 10, yb - 20))
                setc(c, wa(HONEY_L, .8)); c.set_line_width(5); c.stroke()
        # cuchara con miel que vierte
        ksp = fade(t, 33.2, .4) * (1 - fade(t, 35.6, .4))
        if ksp > 0:
            with at(c, cx + 190, top + 10, 1, -.35, ksp):
                c.move_to(-220, -30); c.line_to(-40, 0); setc(c, DARK); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
                c.save(); c.translate(10, 4); c.scale(70, 34); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
                setc(c, DARK); c.fill()
                c.save(); c.translate(10, 0); c.scale(58, 24); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
                setc(c, HONEY); c.fill()
            if 33.5 < t < 35.4:
                c.move_to(cx + 165, top + 25)
                c.curve_to(cx + 150, top + 60, cx + 128, top + 40, cx + 128, top + 110)
                setc(c, HONEY); c.set_line_width(14); c.stroke()
        # rótulo garganta
        with at(c, cx, bot - 10, 1, 0, fade(t, 32.6, .4)):
            fill_rrect(c, -110, -32, 220, 64, 32, WHITE, False)
            text(c, "GARGANTA", 0, 0, 30, DARK, "black")
    # etiquetas
    k1 = pop(t, 33.78, .45)
    with at(c, 190, 830, k1, -.06):
        fill_rrect(c, -150, -70, 300, 140, 30, WHITE)
        text(c, "CUBRE", 0, -24, 42, HONEY_D, "black"); text(c, "Y CALMA", 0, 26, 42, DARK, "black")
    k0 = pop(t, 32.96, .45)
    with at(c, 190, 660, k0, -.04):
        fill_rrect(c, -150, -45, 300, 90, 45, GREEN, False)
        text(c, "SE CREE QUE...", 0, 0, 30, WHITE, "black")
    # gérmenes que llegan y se frenan
    if t > 35.9:
        stopx = 820
        for i, (y0, d) in enumerate(((1000, 0), (1150, .25), (860, .45))):
            k = lin(t, 36.0 + d, 37.3 + d)
            x = mix(1180, stopx + i * 30, eo(k))
            stopped = t > 37.12 + d * .3
            mood = eo(lin(t, 37.12 + d * .3, 37.5 + d * .3))
            bounce = -abs(math.sin((t - 37.12) * 9)) * 18 * (1 - lin(t, 37.2, 38.2)) if stopped else 0
            with at(c, x + bounce, y0 + math.sin(t * 5 + i) * 10, .9 - i * .1, math.sin(t * 3 + i) * .2):
                germ(c, 1, t + i, mood)
        k2 = pop(t, 37.12, .45)
        with at(c, 860, 1440, k2):
            fill_rrect(c, -190, -80, 380, 160, 30, WHITE)
            # señal de alto
            text(c, "FRENA", 0, -28, 46, DARK, "black"); text(c, "ALGUNOS GÉRMENES", 0, 28, 28, GREEN, "black")

def sc_limon(c, t, lt):
    k = pop(t, 39.30, .6)
    # limón grande
    lx = mix(W / 2, 300, eio(lin(t, 40.5, 41.2)))
    ls = mix(1.6, 1.05, eio(lin(t, 40.5, 41.2)))
    late = eio(lin(t, 46.2, 46.9))
    lx = mix(lx, W / 2, late); ls = mix(ls, .9, late); ly = mix(CY, 640, late)
    with at(c, lx, ly + math.sin(t * 2) * 8, k * ls, math.sin(t * 1.5) * .06): lemon(c)
    # vitamina C ✓
    kv = pop(t, 40.80, .5) * (1 - fade(t, 46.0, .3))
    if kv > 0:
        with at(c, 760, 700, kv, .04):
            fill_rrect(c, -230, -80, 460, 160, 40, GREEN)
            text(c, "VITAMINA C", -40, 0, 50, WHITE, "black")
            circle(c, 175, 0, 40, WHITE); check(c, 175, 2, 48, GREEN, lin(t, 41.0, 41.5))
        ks = pop(t, 41.94, .45) * (1 - fade(t, 46.0, .3))
        with at(c, 760, 880, ks, -.03):
            fill_rrect(c, -150, -50, 300, 100, 50, WHITE)
            text(c, "+ SABOR", 0, 0, 44, DARK, "black")
        km = pop(t, 42.80, .5) * (1 - fade(t, 46.0, .3))
        with at(c, W / 2, 1180, km):
            fill_rrect(c, -440, -150, 880, 300, 40, WHITE)
            with at(c, -280, 20, .9): mug(c, 1, t, True, TURQ)
            with at(c, -250, -30, .35 * pop(t, 43.6, .4)): lemon_slice(c)
            text(c, "TIBIO CON MIEL:", 90, -40, 40, DARK, "black", maxw=500)
            text(c, "SE SIENTE BIEN", 90, 20, 40, GREEN, "black", maxw=500)
            text(c, "EN LA GARGANTA", 90, 74, 30, wa(DARK, .75), "xb", maxw=500)
    # ¿quita la tos? -> poca evidencia
    kq = pop(t, 46.50, .5)
    if kq > 0:
        with at(c, W / 2, 960, kq):
            fill_rrect(c, -400, -80, 800, 160, 40, DARK)
            text(c, "¿QUITA LA TOS?", 0, 0, 64, WHITE, "black", maxw=740)
        ka = fade(t, 47.6, .4)
        with at(c, W / 2, 1100, 1, 0, ka):
            c.move_to(0, -20); c.line_to(0, 40); setc(c, DARK); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            c.move_to(-26, 18); c.line_to(0, 46); c.line_to(26, 18); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        kp = pop(t, 47.60, .55)
        with at(c, W / 2, 1240, kp, -.02):
            fill_rrect(c, -400, -85, 800, 170, 40, WHITE)
            rrect(c, -400, -85, 800, 170, 40); setc(c, GREY); c.set_line_width(6); c.stroke()
            text(c, "POCA EVIDENCIA", 0, 0, 70, DARK, "black", maxw=740)
        # mini barra de evidencia
        ke = fade(t, 48.4, .3)
        if ke > 0:
            with at(c, 700, 1460, 1, 0, ke):
                fill_rrect(c, -300, -70, 600, 140, 30, WHITE)
                text(c, "EVIDENCIA", -270, -28, 26, DARK, "black", "l")
                rrect(c, -270, 10, 540, 34, 17); setc(c, LIGHTG); c.fill()
                w = 540 * .18 * eo(lin(t, 48.5, 49.4))
                rrect(c, -270, 10, max(w, 34), 34, 17); setc(c, GREY); c.fill()

def warn_tri(c, s, col=WHITE, bg=RED):
    c.save(); c.scale(s, s)
    c.move_to(0, -60); c.line_to(66, 54); c.line_to(-66, 54); c.close_path()
    setc(c, col); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(16); c.stroke_preserve(); c.fill()
    rrect(c, -7, -26, 14, 50, 7); setc(c, bg); c.fill(); circle(c, 0, 38, 8, bg)
    c.restore()

def sc_advertencia(c, t, lt):
    # "Ahora, lo más importante"
    ki = pop(t, 51.20, .5) * (1 - fade(t, 53.5, .3))
    if ki > 0:
        pulse = 1 + .05 * math.sin(t * 10)
        with at(c, W / 2, CY, ki * pulse):
            circle(c, 0, -60, 150, RED); warn_tri(c, 1.5)
            c.translate(0, -60)
        with at(c, W / 2, CY + 200, ki):
            text(c, "LO MÁS IMPORTANTE", 0, 0, 58, RED, "black", maxw=900)
    kc = lin(t, 53.70, 54.25)
    if kc <= 0: return
    y = mix(1700, CY + 20, eback(kc, 1.3))
    shake = math.sin(t * 40) * 6 * (1 - lin(t, 54.2, 54.7)) * (t > 54.2)
    with at(c, W / 2 + shake, y, 1):
        fill_rrect(c, -480, -440, 960, 880, 50, RED)
        rrect(c, -455, -415, 910, 830, 36); setc(c, wa(WHITE, .85)); c.set_line_width(6); c.stroke()
        # ícono: bebé + frasco tachado
        with at(c, -170, -210, pop(t, 54.30, .45) * .95): circle(c, 0, 0, 150, wa(WHITE, .18)); baby(c, .82)
        with at(c, 190, -210, pop(t, 54.55, .45)):
            circle(c, 0, 0, 150, WHITE)
            with at(c, 0, 10, .62): honey_jar(c)
            c.new_sub_path(); c.arc(0, 0, 130, 0, 2 * math.pi); setc(c, RED); c.set_line_width(22); c.stroke()
            c.move_to(-92, -92); c.line_to(92, 92); c.stroke()
        k1 = pop(t, 53.85, .45)
        with at(c, 0, 50, k1): text(c, "NUNCA MIEL", 0, 0, 104, WHITE, "black", maxw=880)
        k2 = pop(t, 55.40, .45)
        with at(c, 0, 175, k2): text(c, "A MENORES DE 1 AÑO", 0, 0, 70, WHITE, "black", maxw=880)
        k3 = pop(t, 57.70, .45)
        with at(c, 0, 330, k3):
            fill_rrect(c, -400, -62, 800, 124, 30, WHITE, False)
            text(c, "PUEDE TRAER UNA BACTERIA", 0, -20, 36, RED, "black", maxw=740)
            text(c, "PELIGROSA PARA EL BEBÉ", 0, 26, 36, RED, "black", maxw=740)

def sc_medico(c, t, lt):
    k = lin(t, 62.30, 62.85)
    y = mix(1700, 900, eback(k, 1.2))
    items = [("Tos más de 3 semanas", 63.84), ("Fiebre alta", 65.30), ("Te cuesta respirar", 66.48)]
    up = eio(lin(t, 67.6, 68.2))
    with at(c, W / 2, y - 60 * up, mix(1, .92, up), 0, 1 - fade(t, 69.05, .4)):
        clipboard(c, 860, 760)
        text(c, "¿CUÁNDO IR AL MÉDICO?", 0, -270, 44, DARK, "black", maxw=760)
        c.rectangle(-360, -225, 720, 4); setc(c, wa(TURQ, .8)); c.fill()
        for i, (lab, t0) in enumerate(items):
            yy = -120 + i * 150
            ka = fade(t, t0 - .35, .3)
            with at(c, 0, yy, 1, 0, .35 + .65 * ka):
                rrect(c, -360, -45, 90, 90, 18); setc(c, WHITE); c.fill_preserve()
                setc(c, DARK); c.set_line_width(7); c.stroke()
                if t >= t0:
                    check(c, -315, 2, 70, RED, lin(t, t0, t0 + .3), 14)
                text(c, lab, -240, 0, 50, DARK if t >= t0 - .35 else GREY, "black", "l", maxw=600)
    kr = pop(t, 67.90, .55)
    if kr > 0 and t < 69.0 + 99:
        hide = fade(t, 68.95, .35)
        with at(c, 712, 1462, kr, 0, 1 - hide):
            fill_rrect(c, -310, -110, 620, 220, 50, RED)
            with at(c, -205, 0, .85): stethoscope(c, 1, WHITE)
            text(c, "VE AL", 70, -40, 62, WHITE, "black")
            text(c, "MÉDICO", 70, 32, 72, WHITE, "black", maxw=380)
    # "La miel alivia, pero no cura."
    ka = lin(t, 69.05, 69.5)
    if ka > 0:
        with at(c, W / 2, 760, pop(t, 69.30, .5)):
            honey_jar(c, fill=1.0)
        with at(c, W / 2, 1060, pop(t, 69.60, .45)):
            fill_rrect(c, -330, -70, 660, 140, 70, GREEN)
            text(c, "ALIVIA", -40, 0, 72, WHITE, "black")
            circle(c, 210, 0, 44, WHITE); check(c, 210, 2, 52, GREEN, lin(t, 69.8, 70.2))
        with at(c, W / 2, 1240, pop(t, 70.84, .45)):
            fill_rrect(c, -330, -70, 660, 140, 70, RED)
            text(c, "NO CURA", -40, 0, 72, WHITE, "black")
            circle(c, 230, 0, 44, WHITE); cross(c, 230, 0, 40, RED, 12)

def sc_veredicto(c, t, lt):
    kt = pop(t, 72.14, .5)
    with at(c, W / 2, 560, kt):
        fill_rrect(c, -330, -70, 660, 140, 40, DARK)
        text(c, "VEREDICTO", 0, 0, 72, WHITE, "black")
    # frasco + limón pequeños a los lados
    k1 = pop(t, 72.4, .5); g1 = 1 - fade(t, 74.75, .25)
    with at(c, 230, 900, k1 * .8, -.1, g1): honey_jar(c)
    with at(c, 850, 900, k1 * .75, .15, g1): lemon(c)
    # sello que cae con rebote
    ks = lin(t, 74.80, 75.45)
    if ks > 0:
        s = mix(3.2, 1.0, ebounce(ks))
        a = clamp(ks * 4)
        with at(c, W / 2, 900, s, -.12, a):
            # sombra de impacto
            rrect(c, -330, -140, 660, 280, 36); setc(c, wa(WHITE, .92)); c.fill()
            rrect(c, -330, -140, 660, 280, 36); setc(c, DARK); c.set_line_width(16); c.stroke()
            rrect(c, -305, -115, 610, 230, 26); setc(c, DARK); c.set_line_width(5); c.stroke()
            text(c, "VERDAD", 0, -42, 104, GREEN, "black")
            text(c, "A MEDIAS", 0, 62, 84, DARK, "black")
            for i in range(5):
                star(c, -260 + i * 130, -132, 10, wa(HONEY, .9))
        # ondas de impacto
        kw = lin(t, 75.2, 75.9)
        if 0 < kw < 1:
            rrect(c, W / 2 - 330 - 80 * kw, 900 - 140 - 60 * kw, 660 + 160 * kw, 280 + 120 * kw, 50)
            setc(c, wa(GREEN, .6 * (1 - kw))); c.set_line_width(8); c.stroke()
    # La miel ayuda · El limón acompaña
    km = pop(t, 76.70, .5)
    if km > 0:
        with at(c, W / 2, 1190, km):
            fill_rrect(c, -420, -60, 840, 120, 60, GREEN)
            text(c, "LA MIEL AYUDA", 0, 0, 58, WHITE, "black", maxw=780)
    kl = pop(t, 78.10, .5)
    if kl > 0:
        with at(c, 720, 1400, kl):
            fill_rrect(c, -290, -60, 580, 120, 60, WHITE)
            rrect(c, -290, -60, 580, 120, 60); setc(c, TURQ); c.set_line_width(6); c.stroke()
            text(c, "EL LIMÓN ACOMPAÑA", 0, 0, 40, DARK, "black", maxw=520)

def hand_down(c, s, col=DARK):
    """mano/flecha señalando hacia abajo (👇) en vector."""
    c.save(); c.scale(s, -s)
    rrect(c, -14, -70, 28, 90, 14); setc(c, col); c.fill()        # dedo índice
    rrect(c, -40, -10, 84, 80, 26); setc(c, col); c.fill()        # palma
    for i, xx in enumerate((-30, 30)):
        rrect(c, xx - 10, -34, 22, 40, 11); setc(c, col); c.fill()
    c.restore()

def sc_comenta(c, t, lt):
    k = pop(t, 80.30, .5)
    with at(c, W / 2, 590, k):
        fill_rrect(c, -470, -140, 940, 280, 50, WHITE)
        text(c, "¿QUÉ SE USABA EN TU", 0, -50, 54, DARK, "black", maxw=860)
        text(c, "CASA PARA LA TOS?", 0, 30, 54, DARK, "black", maxw=860)
        # cola de globo
        c.move_to(-60, 136); c.line_to(-100, 200); c.line_to(20, 136); c.close_path(); setc(c, WHITE); c.fill()
    icons = [("TÉ", 81.10), ("MIEL", 81.66), ("JENGIBRE", 82.10), ("JARABE", 82.64)]
    for i, (lab, t0) in enumerate(icons):
        col, row = i % 2, i // 2
        x = 300 + col * 480; y = 925 + row * 285
        kk = pop(t, t0, .45)
        bob = math.sin(t * 3 + i) * 6
        with at(c, x, y + bob, kk):
            fill_rrect(c, -190, -125, 380, 250, 40, WHITE)
            with at(c, 0, -22, .62):
                if lab == "TÉ": mug(c, 1, t, True, GREEN, teabag=True)
                elif lab == "MIEL": honey_jar(c, label=False)
                elif lab == "JENGIBRE": ginger(c, 1.1)
                else: syrup(c, .95)
            text(c, lab, 0, 90, 36, DARK, "black")
    kc = pop(t, 82.90, .5)
    if kc > 0:
        bounce = abs(math.sin(t * 5)) * 14
        with at(c, 700, 1490, kc):
            fill_rrect(c, -290, -80, 580, 160, 80, GREEN)
            text(c, "COMENTA", -50, 0, 70, WHITE, "black")
            with at(c, 200, -8 + bounce, .62): hand_down(c, 1, WHITE)

_LOGO = None
def logo_surface():
    global _LOGO
    if _LOGO is None:
        _LOGO = cairo.ImageSurface.create_from_png(os.path.join(A, "logo_transparente.png"))
    return _LOGO

def sc_final(c, t, lt):
    k = eo(lin(t, 84.55, 85.6))
    s = mix(.82, 1.0, eback(lin(t, 84.55, 85.6), 1.3)) + .015 * math.sin(t * 1.5) * k
    ka = pop(t, 84.50, .5)
    with at(c, W / 2, 545, ka):
        fill_rrect(c, -260, -60, 520, 120, 60, GREEN)
        text(c, "SÍGUEME EN", 0, 0, 62, WHITE, "black")
    lg = logo_surface()
    with at(c, W / 2, 1040, s * 1.12, 0, k):
        c.set_source_surface(lg, -lg.get_width() / 2, -lg.get_height() / 2)
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
    # frase final
    kf = pop(t, 86.90, .5)
    if kf > 0:
        with at(c, W / 2, 1560, kf):
            fill_rrect(c, -480, -80, 960, 160, 40, WHITE)
            text(c, "Un remedio sin ciencia", 0, -28, 44, DARK, "black", maxw=880)
            text(c, "es solo una creencia", 0, 30, 44, GREEN, "black", maxw=880)

SCENES = {"pregunta": sc_pregunta, "abuela": sc_abuela, "estudio": sc_estudio, "resultado": sc_resultado,
          "porque": sc_porque, "limon": sc_limon, "advertencia": sc_advertencia, "medico": sc_medico,
          "veredicto": sc_veredicto, "comenta": sc_comenta, "final": sc_final}

def camera(c, t, i, s0, s1):
    """zoom lento y paneo suave dentro de cada escena."""
    d = s1 - s0
    k = eio((t - s0) / d)
    z = 1.0 + 0.035 * k
    px = math.sin(i * 1.7) * 14 * (k - .5)
    py = -10 * (k - .5)
    c.translate(W / 2 + px, CY + py); c.scale(z, z); c.translate(-W / 2, -CY)

def render_frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    c.set_font_options(_fo)
    background(c, t)
    for i, (name, s0, s1) in enumerate(SC):
        if t < s0 - XF / 2 or t >= s1 + XF / 2:
            continue
        a = 1.0
        if i > 0: a *= clamp((t - (s0 - XF / 2)) / XF)
        if i < len(SC) - 1: a *= clamp(((s1 + XF / 2) - t) / XF)
        if a <= 0: continue
        c.save()
        # deslizamiento suave en las transiciones
        slide = 0
        if i > 0 and t < s0 + XF / 2: slide = 60 * (1 - eo(a))
        c.translate(0, slide)
        camera(c, t, i, s0, s1)
        if a < 1: c.push_group()
        SCENES[name](c, t, t - s0)
        if a < 1: c.pop_group_to_source(); c.paint_with_alpha(a)
        c.restore()
    meter(c, t)
    subtitles(c, t)
    progress(c, t)
    # fundido a negro final
    fb = lin(t, 90.15, MAIN_DUR - 1 / FPS)
    if fb > 0:
        c.set_source_rgba(0, 0, 0, eio(fb)); c.paint()
    return surf

# ---------------------------------------------------------------- render
def worker(args):
    wi, f0, f1, outdir = args
    path = os.path.join(outdir, f"seg_{wi:02d}.mkv")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264rgb", "-qp", "0", "-preset", "ultrafast",
                          "-threads", "1", "-pix_fmt", "rgb24", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        s = render_frame(f / FPS)
        p.stdin.write(bytes(s.get_data()))
        if (f - f0) % 120 == 0:
            print(f"[w{wi}] {f - f0}/{f1 - f0}", flush=True)
    p.stdin.close(); p.wait()
    return path

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "frame":
        render_frame(float(sys.argv[2])).write_to_png(sys.argv[3])
    elif mode == "chunks":
        for ch in CHUNKS: print(f"{ch['s']:6.2f}-{ch['e']:6.2f}  {' '.join(ch['words'])}")
    elif mode == "render":
        from multiprocessing import Pool
        outdir = sys.argv[2]; nw = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()
        os.makedirs(outdir, exist_ok=True)
        step = math.ceil(NFRAMES / nw)
        jobs = [(i, i * step, min(NFRAMES, (i + 1) * step), outdir) for i in range(nw)]
        with Pool(nw) as pool:
            segs = pool.map(worker, jobs)
        with open(os.path.join(outdir, "list.txt"), "w") as f:
            for s in segs: f.write(f"file '{os.path.abspath(s)}'\n")
        print("ok", NFRAMES, "frames")
