import cairo, math, json, random, sys, subprocess
import numpy as np

W, H, FPS = 1080, 1920, 30
DUR = 59.30
NAVY = (0x0B/255, 0x1F/255, 0x3A/255)
RED = (0xD6/255, 0x28/255, 0x28/255)
WHITE = (1, 1, 1)
GRAY = (0x8A/255, 0x9B/255, 0xB4/255)
GRAY2 = (0x3A/255, 0x52/255, 0x74/255)
GREEN = (0x2E/255, 0xB8/255, 0x6B/255)
GREEN_D = (0x1C/255, 0x7F/255, 0x48/255)
F_BLACK = "Inter Display Black"
F_XB = "Inter Display ExtraBold"
F_SB = "Inter SemiBold"

# ---------------- words / subtitles ----------------
WORDS = json.load(open("words.json"))
for w in WORDS:
    if w[0] == "compare":
        w[0] = "compara"
    if w[0] == "cuidado,":
        w[0] = "cuidado:"


def T(word, nth=1):
    """start time of nth occurrence of word (prefix match, case-insens.)"""
    k = 0
    for w in WORDS:
        if w[0].lower().strip("¿?¡!,.:").startswith(word.lower()):
            k += 1
            if k == nth:
                return w[1]
    raise KeyError(word)


# chunk subtitles
CHUNKS = []
cur = []
for i, w in enumerate(WORDS):
    cur.append(i)
    txt = w[0]
    nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
    gap = (nxt[1] - w[2]) if nxt else 1
    if txt[-1] in ".,?:!" or len(cur) >= 4 or gap > 0.35 or nxt is None or \
            sum(len(WORDS[j][0]) for j in cur) > 20:
        CHUNKS.append(cur)
        cur = []
for ci, ch in enumerate(CHUNKS):
    pass


def chunk_window(ci):
    s = WORDS[CHUNKS[ci][0]][1]
    e = WORDS[CHUNKS[ci + 1][0]][1] if ci + 1 < len(CHUNKS) else DUR
    last_end = WORDS[CHUNKS[ci][-1]][2]
    e = min(e, last_end + 0.9) if ci + 1 < len(CHUNKS) else DUR
    return s, e

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def p(t, a, d=0.4):
    return clamp((t - a) / d)


def eo(x):  # ease out cubic
    x = clamp(x); return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def back(x, s=1.9):
    x = clamp(x); x -= 1; return max(1e-3, x * x * ((s + 1) * x + s) + 1)


def lerp(a, b, x):
    return a + (b - a) * x


def rgba(c, a=1.0):
    return (c[0], c[1], c[2], a)


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def fill(c, col, a=1.0):
    c.set_source_rgba(*rgba(col, a)); c.fill()


def stroke(c, col, lw, a=1.0):
    c.set_source_rgba(*rgba(col, a)); c.set_line_width(lw); c.stroke()


def text(c, s, x, y, size, col=WHITE, font=F_BLACK, align="c", a=1.0, sc=1.0, track=0):
    if a <= 0.001:
        return 0
    c.save()
    c.select_font_face(font)
    c.set_font_size(size)
    ext = c.text_extents(s)
    wdt = ext.x_advance + track * (len(s) - 1)
    c.translate(x, y)
    c.scale(sc, sc)
    ox = {"c": -wdt / 2, "l": 0, "r": -wdt}[align]
    c.move_to(ox, size * 0.36)
    c.set_source_rgba(*rgba(col, a))
    if track:
        for ch in s:
            c.show_text(ch); c.rel_move_to(track, 0)
    else:
        c.show_text(s)
    c.restore()
    return wdt


def twidth(c, s, size, font=F_BLACK):
    c.save(); c.select_font_face(font); c.set_font_size(size)
    w = c.text_extents(s).x_advance; c.restore(); return w


def shadow_rect(c, x, y, w, h, r, a=0.35):
    for i in range(6, 0, -1):
        rrect(c, x - i * 2, y - i * 2 + 10, w + i * 4, h + i * 4, r + i * 2)
        c.set_source_rgba(0, 0, 0, a / 10); c.fill()


# ---------------- icons ----------------
def bill(c, x, y, w=260, a=1.0, ang=0.0, sc=1.0, label="$"):
    h = w * 0.5
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(sc, sc)
    rrect(c, -w / 2, -h / 2, w, h, w * 0.04); fill(c, GREEN, a)
    rrect(c, -w / 2 + w * .05, -h / 2 + w * .05, w * .9, h - w * .1, w * .03)
    stroke(c, (0.8, 1, 0.88), w * 0.012, a * 0.8)
    c.arc(0, 0, h * 0.32, 0, 2 * math.pi); fill(c, GREEN_D, a)
    text(c, label, 0, 0, h * 0.42, (0.9, 1, 0.93), F_BLACK, a=a)
    for sx in (-1, 1):
        c.arc(sx * w * 0.33, 0, h * 0.09, 0, 2 * math.pi); fill(c, GREEN_D, a)
    c.restore()


def cash_stack(c, x, y, w=260, a=1.0, sc=1.0):
    for i in range(3):
        bill(c, x + (i - 1) * 6, y - i * 14, w, a, (i - 1) * 0.05, sc)


def envelope(c, x, y, w=200, a=1.0, ang=0.0, sc=1.0):
    h = w * 0.66
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(sc, sc)
    rrect(c, -w / 2, -h / 2, w, h, 10); fill(c, WHITE, a)
    c.move_to(-w / 2, -h / 2); c.line_to(0, h * 0.08); c.line_to(w / 2, -h / 2)
    stroke(c, GRAY, w * 0.025, a)
    # ribbon
    c.rectangle(-w * 0.06, -h / 2, w * 0.12, h); fill(c, RED, a)
    c.rectangle(-w / 2, -h * 0.06, w, h * 0.12); fill(c, RED, a * 0.0)
    # bow
    for sx in (-1, 1):
        c.save(); c.translate(0, -h / 2); c.scale(sx, 1)
        c.move_to(0, 0); c.curve_to(w * .25, -h * .45, w * .32, h * .05, 0, 0)
        fill(c, RED, a); c.restore()
    # dollar seal
    c.arc(0, h * 0.12, w * 0.17, 0, 2 * math.pi); fill(c, GREEN, a)
    text(c, "$", 0, h * 0.12, w * 0.22, WHITE, F_BLACK, a=a)
    c.restore()


def card(c, x, y, w=360, a=1.0, ang=0.0, sc=1.0, label="", col=None, chip=True):
    h = w * 0.63
    col = col or GRAY2
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(sc, sc)
    rrect(c, -w / 2, -h / 2, w, h, w * 0.06)
    g = cairo.LinearGradient(-w / 2, -h / 2, w / 2, h / 2)
    g.add_color_stop_rgba(0, *rgba(tuple(min(1, k * 1.35) for k in col), a))
    g.add_color_stop_rgba(1, *rgba(col, a))
    c.set_source(g); c.fill()
    rrect(c, -w / 2, -h / 2, w, h, w * 0.06); stroke(c, WHITE, 3, a * 0.35)
    if chip:
        rrect(c, -w * 0.38, -h * 0.18, w * 0.15, h * 0.22, 6); fill(c, (0.93, 0.8, 0.4), a)
    c.rectangle(-w / 2, h * 0.12, w, h * 0.0);
    for i in range(4):
        rrect(c, -w * 0.38 + i * w * 0.17, h * 0.2, w * 0.13, h * 0.07, 4); fill(c, WHITE, a * 0.55)
    if label:
        text(c, label, w * 0.42, -h * 0.30, w * 0.085, WHITE, F_BLACK, "r", a)
    c.restore()


def bank(c, x, y, s=200, a=1.0, col=WHITE):
    c.save(); c.translate(x, y)
    c.move_to(-s / 2, -s * 0.18); c.line_to(0, -s / 2); c.line_to(s / 2, -s * 0.18); c.close_path(); fill(c, col, a)
    for i in range(4):
        c.rectangle(-s * 0.38 + i * s * 0.22, -s * 0.12, s * 0.1, s * 0.46); fill(c, col, a)
    c.rectangle(-s / 2, s * 0.38, s, s * 0.1); fill(c, col, a)
    c.restore()


def xmark(c, x, y, s, a=1.0, k=1.0):
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(k, k)
    c.arc(0, 0, s * 0.5, 0, 2 * math.pi); fill(c, RED, a)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    d = s * 0.2
    c.move_to(-d, -d); c.line_to(d, d); c.move_to(d, -d); c.line_to(-d, d)
    stroke(c, WHITE, s * 0.1, a)
    c.restore()


def check(c, x, y, s, a=1.0, k=1.0):
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(k, k)
    c.arc(0, 0, s * 0.5, 0, 2 * math.pi); fill(c, GREEN, a)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(-s * .22, 0); c.line_to(-s * .05, s * .17); c.line_to(s * .24, -s * .17)
    stroke(c, WHITE, s * 0.1, a); c.restore()


def gift(c, x, y, s=200, a=1.0, sc=1.0, lid=0.0):
    c.save(); c.translate(x, y); c.scale(sc, sc)
    rrect(c, -s * .45, -s * .15, s * .9, s * .6, 10); fill(c, RED, a)
    c.rectangle(-s * .07, -s * .15, s * .14, s * .6); fill(c, WHITE, a)
    c.save(); c.translate(0, -lid * s * 0.25); c.rotate(-lid * 0.2)
    rrect(c, -s * .5, -s * .32, s, s * .2, 8); fill(c, (0.75, 0.13, 0.13), a)
    c.rectangle(-s * .07, -s * .32, s * .14, s * .2); fill(c, WHITE, a)
    for sx in (-1, 1):
        c.save(); c.translate(0, -s * .32); c.scale(sx, 1)
        c.move_to(0, 0); c.curve_to(s * .28, -s * .32, s * .34, s * .02, 0, 0); stroke(c, WHITE, s * 0.05, a)
        c.restore()
    c.restore(); c.restore()


def doc_icon(c, x, y, s, kind, a=1.0):
    # kind: 'giro' (money order) or 'cheque'
    c.save(); c.translate(x, y)
    if kind == "giro":
        w, h = s * 0.8, s * 1.0
        rrect(c, -w / 2, -h / 2, w, h, 12); fill(c, WHITE, a)
        c.rectangle(-w / 2, -h / 2, w, h * 0.22); c.set_source_rgba(*rgba(GRAY2, a)); c.fill()
        rrect(c, -w / 2, -h / 2, w, h, 12); stroke(c, GRAY, 3, a)
        text(c, "MONEY ORDER", 0, -h * 0.39, s * 0.075, WHITE, F_BLACK, a=a)
        for i in range(4):
            c.rectangle(-w * 0.38, -h * 0.12 + i * h * 0.14, w * (0.76 if i % 2 == 0 else 0.5), 6)
            c.set_source_rgba(*rgba(GRAY, a)); c.fill()
        rrect(c, w * 0.02, h * 0.3, w * 0.36, h * 0.13, 6); fill(c, GREEN, a)
        text(c, "$", w * 0.2, h * 0.365, s * 0.09, WHITE, a=a)
    else:
        w, h = s * 1.25, s * 0.62
        rrect(c, -w / 2, -h / 2, w, h, 10); fill(c, (0.93, 0.95, 0.98), a)
        rrect(c, -w / 2, -h / 2, w, h, 10); stroke(c, GRAY, 3, a)
        c.rectangle(-w * 0.42, -h * 0.25, w * 0.45, 7); c.set_source_rgba(*rgba(GRAY2, a)); c.fill()
        rrect(c, w * 0.12, -h * 0.3, w * 0.3, h * 0.2, 5); stroke(c, GRAY2, 3, a)
        text(c, "$", w * 0.17, -h * 0.2, s * 0.09, GREEN, a=a)
        c.rectangle(-w * 0.42, h * 0.02, w * 0.84, 5); c.set_source_rgba(*rgba(GRAY, a)); c.fill()
        c.move_to(w * 0.05, h * 0.3)
        c.curve_to(w * 0.12, h * 0.1, w * 0.18, h * 0.38, w * 0.25, h * 0.22)
        c.curve_to(w * 0.3, h * 0.12, w * 0.33, h * 0.33, w * 0.42, h * 0.24)
        stroke(c, GRAY2, 4, a)
    c.restore()


def calendar(c, x, y, s, day, mon, year, a=1.0, flip=0.0):
    w, h = s, s * 1.05
    c.save(); c.translate(x, y)
    shadow_rect(c, -w / 2, -h / 2, w, h, 26)
    rrect(c, -w / 2, -h / 2, w, h, 26); fill(c, WHITE, a)
    c.save(); rrect(c, -w / 2, -h / 2, w, h, 26); c.clip()
    c.rectangle(-w / 2, -h / 2, w, h * 0.26); fill(c, RED, a); c.restore()
    for sx in (-1, 1):
        rrect(c, sx * w * 0.25 - 10, -h / 2 - 22, 20, 50, 10); fill(c, GRAY2, a)
    text(c, mon, 0, -h * 0.37, s * 0.15, WHITE, F_BLACK, a=a, track=4)
    c.save()
    c.translate(0, h * 0.1)
    c.scale(1, max(0.02, abs(math.cos(flip * math.pi))))
    text(c, day, 0, -h * 0.02, s * 0.48, NAVY, F_BLACK, a=a)
    c.restore()
    text(c, year, 0, h * 0.37, s * 0.12, GRAY2, F_BLACK, a=a, track=3)
    c.restore()


def magnifier(c, x, y, r, a=1.0):
    c.save(); c.translate(x, y)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.12 * a); c.fill()
    c.arc(0, 0, r, 0, 2 * math.pi); stroke(c, WHITE, r * 0.16, a)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(r * 0.75, r * 0.75); c.line_to(r * 1.6, r * 1.6); stroke(c, WHITE, r * 0.26, a)
    c.arc(-r * 0.35, -r * 0.35, r * 0.28, math.pi, 1.5 * math.pi); stroke(c, WHITE, r * 0.07, a * 0.6)
    c.restore()


def mexico_flag(c, x, y, w, a=1.0, sc=1.0):
    h = w * 0.62
    c.save(); c.translate(x, y); c.scale(sc, sc)
    c.save(); rrect(c, -w / 2, -h / 2, w, h, 14); c.clip()
    c.rectangle(-w / 2, -h / 2, w / 3 + 1, h); c.set_source_rgba(0, 0.41, 0.28, a); c.fill()
    c.rectangle(-w / 6, -h / 2, w / 3, h); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.rectangle(w / 6, -h / 2, w / 3, h); c.set_source_rgba(0.81, 0.07, 0.15, a); c.fill()
    # simplified emblem
    c.arc(0, 0, h * 0.17, 0, 2 * math.pi); c.set_source_rgba(0.55, 0.35, 0.15, a); c.fill()
    c.arc(0, h * 0.03, h * 0.22, 0.15 * math.pi, 0.85 * math.pi); c.set_source_rgba(0, 0.41, 0.28, a)
    c.set_line_width(h * 0.035); c.stroke()
    c.restore()
    rrect(c, -w / 2, -h / 2, w, h, 14); stroke(c, WHITE, 4, a * 0.5)
    c.restore()


def bubble(c, x, y, s, a=1.0, col=RED):
    c.save(); c.translate(x, y)
    rrect(c, -s / 2, -s * 0.4, s, s * 0.7, s * 0.2); fill(c, col, a)
    c.move_to(-s * 0.2, s * 0.28); c.line_to(-s * 0.32, s * 0.5); c.line_to(0, s * 0.28); fill(c, col, a)
    for i in (-1, 0, 1):
        c.arc(i * s * 0.2, -s * 0.05, s * 0.065, 0, 2 * math.pi); fill(c, WHITE, a)
    c.restore()


def stamp(c, x, y, txt, size, t0, t, col=RED, ang=-0.15, boxed=True, plate=False):
    """slam-in stamp"""
    k = t - t0
    if k < 0: return
    sc = 1.0 + 1.6 * (1 - eo(k / 0.16)) if k < 0.16 else 1.0 + 0.06 * math.exp(-(k - .16) * 9) * math.cos((k - .16) * 40)
    a = clamp(k / 0.08)
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(sc, sc)
    tw = twidth(c, txt, size)
    if plate:
        rrect(c, -tw / 2 - size * 0.35, -size * 0.72, tw + size * 0.7, size * 1.44, size * 0.18)
        fill(c, WHITE, a * 0.95)
    if boxed:
        rrect(c, -tw / 2 - size * 0.35, -size * 0.72, tw + size * 0.7, size * 1.44, size * 0.18)
        stroke(c, col, size * 0.11, a)
    text(c, txt, 0, 0, size, col, F_BLACK, a=a)
    c.restore()


def label_pill(c, x, y, txt, size, bg=RED, fg=WHITE, a=1.0, sc=1.0, font=F_BLACK, pad=0.45):
    if a <= 0: return
    c.save(); c.translate(x, y); c.scale(sc, sc)
    tw = twidth(c, txt, size, font)
    rrect(c, -tw / 2 - size * pad, -size * 0.75, tw + size * pad * 2, size * 1.5, size * 0.3)
    fill(c, bg, a)
    text(c, txt, 0, 0, size, fg, font, a=a)
    c.restore()


def pop_in(t, t0, d=0.35):
    return back(p(t, t0, d)), clamp((t - t0) / 0.12)


# ---------------- map ----------------
VIEW = (-126, -30, 52, -57)  # lon0 lon1 lat0 lat1
MAPBOX = (80, 560, 920, 1040)  # x y w h


def proj(lon, lat):
    x = MAPBOX[0] + (lon - VIEW[0]) / (VIEW[1] - VIEW[0]) * MAPBOX[2]
    y = MAPBOX[1] + (lat - VIEW[2]) / (VIEW[3] - VIEW[2]) * MAPBOX[3]
    return x, y


USA = [(-124.7, 48.4), (-123, 46), (-124, 42), (-122.4, 37.8), (-120.5, 34.5), (-117.1, 32.5), (-114.8, 32.5), (-111, 31.3), (-108.2, 31.3), (-106.5, 31.8), (-103, 29), (-101.4, 29.8), (-99.5, 27.5), (-97.1, 25.9), (-97.4, 27.8), (-94.7, 29.4), (-90, 29.2), (-89.2, 30.3), (-85.2, 29.7), (-83, 29), (-82.7, 27.5), (-81.2, 25.2), (-80.1, 25.8), (-80.6, 28.5), (-81.4, 30.7), (-79, 33.6), (-75.5, 35.3), (-76, 37), (-74, 40.5), (-70, 41.6), (-70.7, 43), (-67, 44.8), (-67.8, 47.1), (-69.2, 47.4), (-71.5, 45), (-75, 45), (-79.2, 43.3), (-82.5, 41.7), (-83, 42.4), (-82.4, 45.3), (-84.5, 46.5), (-88, 48.2), (-95.2, 49), (-124.7, 49)]
CANADA = [(-130, 55), (-130, 60), (-110, 60), (-95, 60), (-94, 58.8), (-92, 57), (-82, 52.5), (-79, 51.5), (-79, 55), (-77, 60), (-70, 58.5), (-64, 60), (-61, 56), (-56, 52), (-60, 48), (-64, 48.7), (-67, 47.5), (-67.8, 47.1), (-69.2, 47.4), (-71.5, 45), (-75, 45), (-79.2, 43.3), (-82.5, 41.7), (-82.4, 45.3), (-84.5, 46.5), (-88, 48.2), (-95.2, 49), (-124.7, 49), (-127, 50.5), (-130, 54.5)]
MEX = [(-117.1, 32.5), (-114.8, 32.5), (-111, 31.3), (-108.2, 31.3), (-106.5, 31.8), (-103, 29), (-101.4, 29.8), (-99.5, 27.5), (-97.1, 25.9), (-97.7, 22), (-96, 19), (-94.5, 18.2), (-91, 18.7), (-90.5, 21), (-87, 21.5), (-87.5, 18.5), (-88.3, 16), (-86, 15.9), (-83.3, 15), (-83.5, 11), (-82, 9), (-79.5, 9.5), (-77.4, 8.7), (-78, 7.2), (-80.4, 7.3), (-81.7, 8.2), (-85.7, 9.9), (-85.7, 11), (-87.6, 13), (-91.4, 13.9), (-94, 16), (-96.5, 15.7), (-100, 16.9), (-105.5, 20), (-105.2, 21.8), (-106.4, 23.2), (-108.9, 25.7), (-112, 29), (-114.7, 31.6), (-113, 29), (-112, 26), (-110, 24), (-109.5, 23.2), (-110.3, 23.5), (-112, 25), (-114, 28), (-115.5, 29.8)]
SAM = [(-77.4, 8.7), (-75.5, 10.6), (-72, 11.9), (-71.3, 11), (-68, 10.6), (-63, 10.7), (-61, 10), (-58, 6.8), (-55, 6), (-52, 5), (-50, 1.8), (-48.5, -1.3), (-44, -2.5), (-40, -2.8), (-35, -5.4), (-34.8, -7.5), (-35.3, -9.5), (-38.5, -13), (-39, -17.5), (-40.8, -22), (-43, -23), (-48.5, -26), (-48.6, -28.5), (-52, -32), (-53.4, -33.8), (-55, -35), (-57.5, -35.5), (-56.7, -36.5), (-58, -38.5), (-62, -39), (-62.3, -40.6), (-65, -42), (-63.8, -42.8), (-65.3, -45), (-67.5, -46.5), (-66, -48), (-69, -51), (-68.5, -52.4), (-69.5, -52.5), (-70.5, -53.5), (-72, -54), (-74.5, -52.5), (-75.5, -48), (-74, -44), (-73.6, -37), (-71.5, -30), (-70.5, -25), (-70.2, -18.5), (-75.5, -14.8), (-78, -10), (-81.3, -6), (-80.9, -2.4), (-80.1, 0), (-78.9, 1.4), (-77.2, 3.9), (-77.4, 6.5), (-77.9, 7.2)]
CUBA = [(-84.9, 21.9), (-82, 23.1), (-79, 22.4), (-77, 21), (-74.2, 20.2), (-77.7, 19.9), (-80, 21.8), (-82.5, 22.2)]
HISP = [(-74.4, 18.4), (-72.8, 19.9), (-70, 19.7), (-68.3, 18.6), (-71, 18)]
PR = [(-67.2, 18.5), (-65.6, 18.4), (-65.7, 18.0), (-67.2, 18.0)]
JAM = [(-78.3, 18.4), (-76.3, 18.2), (-76.8, 17.9), (-78.2, 18.2)]


def poly(c, pts):
    x, y = proj(*pts[0]); c.move_to(x, y)
    for q in pts[1:]:
        c.line_to(*proj(*q))
    c.close_path()


def draw_map(c, t, hl_us=1.0, hl_lat=0.0, a=1.0):
    # land
    for pts, col, al in [(CANADA, GRAY2, 0.5), (USA, GRAY2, 1.0)]:
        poly(c, pts); fill(c, col, al * a)
    poly(c, USA); fill(c, (0.27, 0.42, 0.62), 0.6 * hl_us * a)
    for pts in (MEX, SAM, CUBA, HISP, PR, JAM):
        poly(c, pts); fill(c, GRAY2, a)
        poly(c, pts); fill(c, RED, 0.55 * hl_lat * a)
    for pts in (USA, CANADA, MEX, SAM, CUBA, HISP):
        poly(c, pts); stroke(c, (0.55, 0.65, 0.8), 2, 0.6 * a)
    # dotted graticule shimmer over land is skipped for clarity


def bezier_pt(p0, p1, p2, s):
    x = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0]
    y = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]
    return x, y


def arc_route(c, a_ll, b_ll, prog, col=RED, lw=5, a=1.0, bend=-0.35):
    p0 = proj(*a_ll); p2 = proj(*b_ll)
    mx, my = (p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    p1 = (mx - dy * bend, my + dx * bend)
    n = 40
    c.set_dash([14, 10])
    for i in range(int(n * prog) + 1):
        s = min(prog, i / n)
        x, y = bezier_pt(p0, p1, p2, s)
        if i == 0: c.move_to(x, y)
        else: c.line_to(x, y)
    if prog > 0:
        stroke(c, col, lw, a)
    c.set_dash([])
    return bezier_pt(p0, p1, p2, prog), (p0, p1, p2)


# ---------------- precomputed layers ----------------
def make_bg():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*NAVY); c.paint()
    g = cairo.RadialGradient(W / 2, H * 0.45, 100, W / 2, H * 0.45, 1100)
    g.add_color_stop_rgba(0, 0.13, 0.25, 0.42, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()
    return s


def make_grid():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W + 240, H + 240)
    c = cairo.Context(s)
    for i in range(0, W + 240, 60):
        c.move_to(i + .5, 0); c.line_to(i + .5, H + 240)
    for j in range(0, H + 240, 60):
        c.move_to(0, j + .5); c.line_to(W + 240, j + .5)
    c.set_source_rgba(0.6, 0.72, 0.9, 0.06); c.set_line_width(1.5); c.stroke()
    for i in range(0, W + 240, 60):
        for j in range(0, H + 240, 60):
            c.new_sub_path(); c.arc(i + .5, j + .5, 2.2, 0, 2 * math.pi)
    c.set_source_rgba(0.7, 0.8, 1, 0.12); c.fill()
    return s


def make_noise(seed):
    rng = np.random.default_rng(seed)
    n = rng.integers(0, 255, (H // 2, W // 2), dtype=np.uint8)
    a = np.full((H // 2, W // 2), 14, np.uint8)
    arr = np.zeros((H // 2, W // 2, 4), np.uint8)
    pm = (n.astype(np.uint16) * a // 255).astype(np.uint8)
    arr[..., 0] = pm; arr[..., 1] = pm; arr[..., 2] = pm; arr[..., 3] = a
    return cairo.ImageSurface.create_for_data(bytearray(arr.tobytes()), cairo.FORMAT_ARGB32, W // 2, H // 2)


def make_vignette():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    g = cairo.RadialGradient(W / 2, H / 2, 520, W / 2, H / 2, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0.02, 0.78)
    c.set_source(g); c.paint()
    return s


BG = make_bg(); GRID = make_grid(); NOISES = [make_noise(i) for i in range(4)]; VIG = make_vignette()
rnd = random.Random(7)
FLAKES = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(2, 7), rnd.uniform(30, 90), rnd.uniform(0, 6.28)) for _ in range(70)]


def snow(c, t, a=1.0):
    for (x0, y0, r, sp, ph) in FLAKES:
        y = (y0 + t * sp) % (H + 40) - 20
        x = x0 + math.sin(t * 0.8 + ph) * 22
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, a * (0.12 + r / 7 * 0.35)); c.fill()


def flake_icon(c, x, y, s, a, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(6):
        c.save(); c.rotate(i * math.pi / 3)
        c.move_to(0, 0); c.line_to(0, -s)
        c.move_to(0, -s * 0.55); c.line_to(-s * 0.25, -s * 0.8)
        c.move_to(0, -s * 0.55); c.line_to(s * 0.25, -s * 0.8)
        c.restore()
    stroke(c, WHITE, s * 0.12, a); c.restore()


def lights(c, t):
    # string of lights along the very top (decorative, above subtitles)
    y0 = 150
    c.move_to(-20, y0)
    pts = []
    for i in range(13):
        x = -20 + i * 95
        pts.append((x + 47, y0 + 26))
    c.move_to(-20, y0)
    for i in range(12):
        x = -20 + i * 95
        c.curve_to(x + 25, y0 + 34, x + 70, y0 + 34, x + 95, y0)
    stroke(c, GRAY2, 3, 0.9)
    for i, (x, y) in enumerate(pts[:12]):
        on = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
        col = RED if i % 2 == 0 else WHITE
        g = cairo.RadialGradient(x, y + 10, 2, x, y + 10, 34)
        g.add_color_stop_rgba(0, *rgba(col, 0.45 * on)); g.add_color_stop_rgba(1, *rgba(col, 0))
        c.set_source(g); c.arc(x, y + 10, 34, 0, 2 * math.pi); c.fill()
        c.save(); c.translate(x, y + 10); c.scale(0.75, 1)
        c.arc(0, 0, 11, 0, 2 * math.pi); c.restore(); fill(c, col, 0.55 + 0.45 * on)
        c.rectangle(x - 5, y - 4, 10, 7); fill(c, GRAY, 1)


# ---------------- scenes ----------------
S2, S3, S4, S5, S6, S7 = T("Desde"), WORDS[[w[0] for w in WORDS].index("Si", 60)][1] if False else None, None, None, None, None
# compute boundaries robustly
idx = {i: w for i, w in enumerate(WORDS)}
def find_seq(seq, start=0):
    for i in range(start, len(WORDS) - len(seq) + 1):
        if all(WORDS[i + k][0].lower().strip("¿?¡!,.:") == s for k, s in enumerate(seq)):
            return i
    raise KeyError(seq)

S2 = WORDS[find_seq(["desde", "el"])][1]
S3 = WORDS[find_seq(["si", "mandas", "300"])][1]
S4 = WORDS[find_seq(["ojo"])][1]
S5 = WORDS[find_seq(["si", "mandas", "a", "méxico"])][1]
S6 = WORDS[find_seq(["y", "antes"])][1]
S7 = WORDS[find_seq(["y", "tú"])][1]
SCENES = [0.0, S2, S3, S4, S5, S6, S7, DUR]
print("scenes", SCENES, file=sys.stderr)


def wt(seq, start=0, k=0):
    i = find_seq(seq, start)
    return WORDS[i + k][1]


# key times
K = dict(
    millones=wt(["millones"]), familia1=wt(["su", "familia"], 0, 1), cuidado=wt(["cuidado"]),
    regla=wt(["regla"]), costar=wt(["costar"]),
    enero=wt(["enero"]), y2026=wt(["2026"]), impuesto1=wt(["impuesto", "del"]), uno=wt(["uno", "por"]),
    envios=wt(["envíos"]), extranjero=wt(["extranjero"]), solo=wt(["pero", "solo"]),
    efectivo1=wt(["en", "efectivo"], 0, 1), giro=wt(["giro"]), cheque=wt(["cheque"]),
    m300=wt(["300"]), pagas3=wt(["pagas", "3"]), imp3=wt(["dólares", "de", "impuesto"], 0, 2),
    silo=wt(["si", "lo"]), banco1=wt(["banco"]), tarjeta1=wt(["tarjeta", "de"]), cero=wt(["cero"]),
    familia2=wt(["tu", "familia", "recibe"]), mismo=wt(["mismo"]),
    dividir=wt(["dividir"]), partes=wt(["partes"]), pequenas=wt(["pequeñas"]), nosalva=wt(["no", "te", "salva"]), imp4=wt(["salva", "del", "impuesto"], 0, 2),
    mexico=wt(["méxico"]), efectivo2=wt(["manejas", "efectivo"], 0, 1), tarjeta2=wt(["tarjeta", "finabien"]),
    finabien=wt(["finabien"]), cargarlo=wt(["cargarlo"]), enviarlo=wt(["enviarlo"]), transf=wt(["transferencia"]), sin=wt(["sin", "ese"]),
    compara=wt(["compara"]), tipo=wt(["tipo"]), comision=wt(["comisión"]), ahi=wt(["ahí"]), pierde=wt(["pierde"]),
    como=wt(["cómo"]), ef3=wt(["efectivo", "banco"]), banco3=wt(["efectivo", "banco"], 0, 1), app=wt(["aplicación"]), teleo=wt(["te", "leo"]),
)
print(K, file=sys.stderr)


def camera(c, t):
    """per-scene slow zoom/pan + punch-ins"""
    si = max(i for i in range(len(SCENES) - 1) if SCENES[i] <= t)
    s0, s1 = SCENES[si], SCENES[si + 1]
    u = (t - s0) / (s1 - s0)
    z = 1.0 + 0.05 * eio(u)
    px = math.sin(si * 1.7) * 18 * (u - 0.5)
    py = 0
    # punch-ins on key beats
    for kt in (K["cuidado"], K["uno"], K["imp3"], K["cero"], K["nosalva"], K["sin"], K["ahi"]):
        d = t - kt
        if 0 <= d < 0.6:
            z += 0.045 * math.exp(-d * 6) * (1 - math.exp(-d * 40))
    if si == 0:  # map scene: zoom from USA down to LatAm
        z = lerp(1.22, 1.0, eio(p(t, 0.0, 3.6))) + 0.03 * eio(p(t, 4, 6))
        cx, cy = lerp(proj(-97, 38)[0], W / 2, eio(p(t, 0.2, 3.4))), lerp(proj(-97, 38)[1], 1080, eio(p(t, 0.2, 3.4)))
        c.translate(W / 2, 1080); c.scale(z, z); c.translate(-cx, -cy)
        return
    c.translate(W / 2 + px, 1080 + py); c.scale(z, z); c.translate(-W / 2, -1080)


def scene1(c, t):
    # map + envelopes
    fade_map = 1 - eo(p(t, K["cuidado"] - 0.1, 0.4)) * 0.75
    draw_map(c, t, 1.0, eo(p(t, 1.4, 0.8)), fade_map)
    us = (-97, 38)
    dests = [(-102, 22), (-89.5, 14.6), (-70.5, 19), (-74, 4.6), (-78.5, -1.5), (-66.5, 18.2), (-58, -34.6), (-77, -12), (-84, 10), (-79, 9)]
    if t < K["cuidado"] + 0.6:
        # labels
        ax, ay = proj(*us)
        label_pill(c, ax, ay - 70, "EE. UU.", 38, NAVY, WHITE, eo(p(t, 0.3, .3)) * fade_map, back(p(t, 0.3, .4)))
        lx, ly = proj(-62, -12)
        label_pill(c, lx, ly, "LATINOAMÉRICA", 40, RED, WHITE, eo(p(t, 1.6, .3)) * fade_map, back(p(t, 1.6, .4)))
        # many little routes after "millones"
        for i, d in enumerate(dests):
            st = 0.6 if i == 0 else K["millones"] + i * 0.12
            pr = eio(p(t, st, 1.3))
            if pr > 0:
                (ex, ey), _ = arc_route(c, us, d, pr, RED if i == 0 else WHITE, 5 if i == 0 else 3, (0.95 if i == 0 else 0.55) * fade_map)
                if i > 0 and pr >= 1:
                    q = p(t, st + 1.3, 0.3)
                    c.arc(*proj(*d), 9 + 18 * (1 - q), 0, 2 * math.pi); stroke(c, WHITE, 3, (1 - q) * fade_map)
                    c.arc(*proj(*d), 7, 0, 2 * math.pi); fill(c, WHITE, 0.8 * fade_map)
        # main envelope flying
        pr = eio(p(t, 0.6, 1.3)) if t < 3 else 1
        (ex, ey), (p0, p1, p2) = arc_route(c, us, dests[0], 0, RED, 0, 0)
        x, y = bezier_pt(p0, p1, p2, pr)
        bob = math.sin(t * 5) * 6
        x2, y2 = bezier_pt(p0, p1, p2, min(1, pr + 0.02))
        ang = math.atan2(y2 - y, x2 - x) * 0.25
        envelope(c, x, y - 60 + bob, 150, fade_map * clamp(t / 0.25), ang, 1 + 0.15 * math.sin(pr * math.pi))
        # millones counter
        if t > K["millones"] - 0.1:
            a = eo(p(t, K["millones"] - 0.1, 0.3)) * fade_map
            cy = 1440; cx0 = 330
            sc = back(p(t, K["millones"] - 0.1, 0.4))
            c.save(); c.translate(cx0, cy); c.scale(sc, sc)
            rrect(c, -230, -80, 460, 160, 30); fill(c, NAVY, 0.9 * a)
            rrect(c, -230, -80, 460, 160, 30); stroke(c, RED, 4, 0.8 * a)
            text(c, "MILLONES", 0, -25, 64, WHITE, F_BLACK, a=a)
            text(c, "DE LATINOS ENVÍAN", 0, 34, 30, GRAY, F_XB, a=a, track=2)
            c.restore()
    # CUIDADO stamp
    if t >= K["cuidado"]:
        k = t - K["cuidado"]
        # red flash ring
        c.save()
        a2 = clamp(1 - k / 0.5)
        c.arc(540, 980, 150 + k * 900, 0, 2 * math.pi); stroke(c, RED, 18 * a2 + 1, a2 * 0.7)
        c.restore()
        # warning triangle
        a = eo(p(t, K["cuidado"], .2))
        c.save(); c.translate(540, 760 + 15 * math.sin(t * 4)); sc = back(p(t, K["cuidado"] + 0.05, .4)); c.scale(sc, sc)
        c.move_to(0, -110); c.line_to(125, 105); c.line_to(-125, 105); c.close_path(); fill(c, RED, a)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(0, -110); c.line_to(125, 105); c.line_to(-125, 105); c.close_path(); stroke(c, RED, 26, a)
        text(c, "!", 0, 25, 150, WHITE, F_BLACK, a=a)
        c.restore()
        stamp(c, 540, 1010, "¡CUIDADO!", 130, K["cuidado"] + 0.12, t, RED, -0.08)
        # regla nueva card
        if t > K["regla"] - 0.15:
            a = eo(p(t, K["regla"] - 0.15, .3)); sc = back(p(t, K["regla"] - 0.15, .45))
            label_pill(c, 540, 1225, "REGLA NUEVA", 66, WHITE, NAVY, a, sc)
        if t > K["costar"] - 0.1:
            # money draining: coins falling out of a bill
            a = eo(p(t, K["costar"] - 0.1, .3))
            bill(c, 540, 1420, 250, a, 0.0, back(p(t, K["costar"] - .1, .4)))
            for i in range(7):
                ph = (t - K["costar"]) * 1.2 + i / 7
                ph = ph % 1
                cx = 540 + (i - 3) * 40 + math.sin(i * 3) * 20
                cy = 1490 + ph * 140
                c.arc(cx, cy, 16, 0, 2 * math.pi); fill(c, GREEN, a * (1 - ph))
            text(c, "−$", 700, 1385, 56, RED, F_BLACK, a=a * (0.6 + 0.4 * math.sin(t * 8)))


def scene2(c, t):
    s0 = SCENES[1]
    # calendar
    a = eo(p(t, s0, .3))
    shrink = eio(p(t, K["impuesto1"] - 0.15, 0.5))
    cx = lerp(540, 300, shrink); cy = lerp(940, 760, shrink); sz = lerp(470, 300, shrink)
    ce = max(0, min(1, (t - s0 - 0.1) / (K["y2026"] + 0.4 - s0 - 0.1)))
    # rolling dates
    dates = [("24", "DIC", "2025"), ("25", "DIC", "2025"), ("31", "DIC", "2025"), ("1", "ENE", "2026")]
    fi = min(3, int(eo(ce) * 3.999))
    frac = (eo(ce) * 3.999) % 1 if fi < 3 else 1
    d, m, y = dates[fi]
    flip = 0 if fi == 3 else max(0, (frac - 0.7) / 0.3) * 0.5
    c.save(); c.translate(cx, cy); c.scale(back(p(t, s0, .45)), back(p(t, s0, .45)))
    calendar(c, 0, 0, sz, d, m, y, a, flip)
    c.restore()
    if fi == 3:
        k = t - (K["y2026"] + 0.4)
        if 0 < k < 0.5:
            c.arc(cx, cy, sz * 0.6 + k * 500, 0, 2 * math.pi); stroke(c, RED, 10, 1 - k / 0.5)
    if t < K["impuesto1"] - 0.15:
        label_pill(c, 540, 1300, "DESDE EL 1 DE ENERO DE 2026", 46, RED, WHITE, eo(p(t, K["y2026"], .3)), back(p(t, K["y2026"], .4)))
    # 1% big
    if t > K["impuesto1"] - 0.1:
        a = eo(p(t, K["impuesto1"] - 0.1, .3))
        text(c, "IMPUESTO", 740, 640, 70, WHITE, F_BLACK, a=a * eo(p(t, K["impuesto1"] - 0.1, .3)))
        text(c, "DEL", 740, 710, 40, GRAY, F_XB, a=a, track=6)
        k = p(t, K["uno"] - 0.1, .4)
        sc = back(k)
        if k > 0:
            c.save(); c.translate(740, 850); c.scale(sc, sc)
            text(c, "1%", 0, 0, 230, RED, F_BLACK, a=clamp(k * 4))
            c.restore()
    # to envios al extranjero
    if t > K["envios"] - 0.15:
        a = eo(p(t, K["envios"] - 0.15, .3))
        y = 1075
        rrect(c, 140, y - 62, 800, 124, 26); fill(c, WHITE, 0.08 * a)
        envelope(c, 230, y, 100, a, 0, 1)
        # arrow
        pr = eo(p(t, K["envios"], .6))
        c.move_to(300, y); c.line_to(300 + 120 * pr, y); stroke(c, RED, 8, a)
        if pr > .2:
            c.move_to(300 + 120 * pr + 18, y); c.line_to(300 + 120 * pr - 6, y - 18); c.line_to(300 + 120 * pr - 6, y + 18); fill(c, RED, a)
        text(c, "ENVÍOS AL", 680, y - 22, 40, WHITE, F_BLACK, a=a)
        text(c, "EXTRANJERO", 680, y + 26, 40, WHITE, F_BLACK, a=a)
    # solo si pagas con...
    if t > K["solo"] - 0.1:
        a = eo(p(t, K["solo"] - 0.1, .3))
        label_pill(c, 540, 1225, "SOLO SI PAGAS CON:", 44, RED, WHITE, a, back(p(t, K["solo"] - .1, .4)))
        items = [("EFECTIVO", K["efectivo1"], "cash"), ("GIRO POSTAL", K["giro"], "giro"), ("CHEQUE DE CAJA", K["cheque"], "cheque")]
        for i, (lab, tt, kind) in enumerate(items):
            x = 255 + i * 285
            y = 1410
            k = p(t, tt - 0.12, .4)
            if k <= 0: continue
            sc = back(k); aa = clamp(k * 4)
            c.save(); c.translate(x, y); c.scale(sc, sc)
            rrect(c, -130, -125, 260, 280, 28); fill(c, NAVY, 0.9 * aa)
            rrect(c, -130, -125, 260, 280, 28); stroke(c, WHITE, 3, 0.25 * aa)
            if kind == "cash": cash_stack(c, 0, -20, 180, aa)
            else: doc_icon(c, 0, -25, 165 if kind == "cheque" else 175, kind, aa)
            text(c, lab, 0, 112, 28 if len(lab) > 12 else 32, WHITE, F_BLACK, a=aa)
            c.restore()
            xk = p(t, tt + 0.25, .3)
            xmark(c, x + 100, y - 110, 74, 1, back(xk))


def scene3(c, t):
    s0 = SCENES[2]
    a = eo(p(t, s0, .3))
    # divider
    pr = eo(p(t, s0, .5))
    c.move_to(540, 600); c.line_to(540, 600 + 900 * pr); stroke(c, WHITE, 4, 0.3)
    # LEFT: cash
    la = eo(p(t, s0, .3))
    lx = 300
    text(c, "EFECTIVO", lx, 600, 42, GRAY, F_BLACK, a=la, track=4)
    k = p(t, K["m300"] - 0.15, .5)
    cash_stack(c, lx, 760, 250, clamp(k * 4), back(k))
    if k > 0:
        n = int(eo(p(t, K["m300"] - 0.1, .6)) * 300)
        text(c, f"${n}", lx, 920, 110, WHITE, F_BLACK, a=clamp(k * 4))
        text(c, "EN EFECTIVO", lx, 995, 34, WHITE, F_XB, a=clamp(k * 4), track=2)
    k2 = p(t, K["pagas3"] - 0.1, .4)
    if k2 > 0:
        c.move_to(lx, 1040); c.line_to(lx, 1040 + 50 * eo(k2)); stroke(c, RED, 6, 1)
        n = eo(p(t, K["pagas3"], .5)) * 3
        c.save(); c.translate(lx, 1170); sc = back(k2); c.scale(sc, sc)
        rrect(c, -200, -85, 400, 170, 30); fill(c, RED, clamp(k2 * 4))
        text(c, f"+${n:.0f}" if n >= 2.99 else f"+${n:.2f}", 0, -18, 100, WHITE, F_BLACK, a=clamp(k2 * 4))
        text(c, "DE IMPUESTO", 0, 52, 32, WHITE, F_BLACK, a=clamp(k2 * 4), track=2)
        c.restore()
        xmark(c, lx + 190, 1090, 70, 1, back(p(t, K["imp3"], .3)))
    # RIGHT: bank / debit
    rx = 780
    ra = eo(p(t, K["silo"] - 0.1, .3))
    text(c, "BANCO / DÉBITO", rx, 600, 38, GRAY, F_BLACK, a=ra, track=2)
    kb = p(t, K["banco1"] - 0.15, .45)
    if kb > 0:
        c.save(); c.translate(rx - 60, 760); c.scale(back(kb), back(kb)); bank(c, 0, 0, 170, clamp(kb * 4)); c.restore()
    kc = p(t, K["tarjeta1"] - 0.15, .45)
    if kc > 0:
        card(c, rx + 70, 800, 200, clamp(kc * 4), -0.12, back(kc), "DÉBITO", (0.20, 0.33, 0.55))
    if ra > 0:
        text(c, "$300", rx, 920, 110, WHITE, F_BLACK, a=ra)
        text(c, "DESDE TU BANCO", rx, 990, 30, WHITE, F_XB, a=ra, track=1)
        text(c, "O DÉBITO", rx, 1030, 30, WHITE, F_XB, a=ra, track=1)
    k3 = p(t, K["cero"] - 0.1, .4)
    if k3 > 0:
        c.move_to(rx, 1060); c.line_to(rx, 1060 + 30 * eo(k3)); stroke(c, GREEN, 6, 1)
        c.save(); c.translate(rx, 1170); sc = back(k3); c.scale(sc, sc)
        rrect(c, -200, -85, 400, 170, 30); fill(c, GREEN, clamp(k3 * 4))
        text(c, "$0", 0, -18, 110, WHITE, F_BLACK, a=clamp(k3 * 4))
        text(c, "DE IMPUESTO", 0, 52, 32, WHITE, F_BLACK, a=clamp(k3 * 4), track=2)
        c.restore()
        check(c, rx + 190, 1090, 70, 1, back(p(t, K["cero"] + .15, .3)))
    # bottom gift
    k4 = p(t, K["familia2"] - 0.15, .5)
    if k4 > 0:
        lid = eo(p(t, K["mismo"], .5))
        gift(c, 250, 1420, 190, clamp(k4 * 4), back(k4), lid)
        if lid > 0:
            for i in range(8):
                ang = i / 8 * 2 * math.pi + t
                r = 60 + lid * 90
                flake_icon(c, 250 + math.cos(ang) * r, 1360 + math.sin(ang) * r * 0.6, 12, (1 - lid) * 0.9 + 0.2, t)
        aa = clamp(k4 * 4)
        text(c, "TU FAMILIA", 640, 1385, 58, WHITE, F_BLACK, a=aa)
        text(c, "RECIBE LO MISMO", 640, 1455, 50, GREEN if t > K["mismo"] else WHITE, F_BLACK, a=aa)


def scene4(c, t):
    s0 = SCENES[3]
    a = eo(p(t, s0, .3))
    label_pill(c, 540, 640, "OJO CON LOS TRUCOS", 56, RED, WHITE, a, back(p(t, s0, .4)))
    # eye icon blinking
    # bill splitting
    split = eio(p(t, K["dividir"], 0.9))
    bw, bh = 640, 320
    pieces = 4
    for i in range(pieces):
        cx = 540 + (i - (pieces - 1) / 2) * (bw / pieces) * (1 + split * 0.55)
        cy = 960 + split * (math.sin(i * 2.1) * 40) - split * 20
        ang = split * (i - 1.5) * 0.12
        c.save(); c.translate(cx, cy); c.rotate(ang)
        c.save(); c.rectangle(-bw / pieces / 2 - 0.5, -bh / 2 - 5, bw / pieces + 1, bh + 10); c.clip()
        c.translate(-(i - (pieces - 1) / 2) * (bw / pieces), 0)
        bill(c, 0, 0, bw, a, 0, 1, "$")
        c.restore()
        # torn edges
        if split > 0.05:
            c.set_source_rgba(1, 1, 1, 0.5 * split)
            for e in (-1, 1):
                ex = e * bw / pieces / 2
                c.move_to(ex, -bh / 2)
                for j in range(9):
                    c.line_to(ex + (6 if j % 2 else -6), -bh / 2 + (j + 1) * bh / 9)
                c.set_line_width(3); c.stroke()
        c.restore()
        # each gets 1% stamp
        st = K["nosalva"] + i * 0.22
        stamp(c, cx, cy + 5, "1%", 66, st, t, RED, -0.2 + i * 0.1, plate=True)
    if t > K["partes"]:
        text(c, f"{pieces} ENVÍOS PEQUEÑOS", 540, 1180, 44, GRAY, F_BLACK, a=eo(p(t, K["partes"], .3)), track=2)
    if t > K["nosalva"] - 0.1:
        k = p(t, K["nosalva"] - 0.1, .4)
        c.save(); c.translate(540, 1370); c.scale(back(k), back(k))
        rrect(c, -420, -110, 840, 220, 30); fill(c, WHITE, clamp(k * 4))
        text(c, "DIVIDIR EL ENVÍO", 0, -35, 66, NAVY, F_BLACK, a=clamp(k * 4))
        text(c, "NO FUNCIONA", 0, 45, 76, RED, F_BLACK, a=clamp(k * 4))
        c.restore()


def scene5(c, t):
    s0 = SCENES[4]
    kf = p(t, K["mexico"] - 0.15, .45)
    fl_x = lerp(540, 250, eio(p(t, K["tarjeta2"] - .3, .6)))
    fl_y = lerp(820, 640, eio(p(t, K["tarjeta2"] - .3, .6)))
    fl_s = lerp(1.0, 0.55, eio(p(t, K["tarjeta2"] - .3, .6)))
    if kf > 0:
        mexico_flag(c, fl_x, fl_y, 380 * fl_s, clamp(kf * 4), back(kf))
        if t < K["tarjeta2"] - 0.2:
            text(c, "ENVÍOS A MÉXICO", 540, 1040, 58, WHITE, F_BLACK, a=clamp(kf * 4) * (1 - p(t, K["tarjeta2"] - .5, .3)))
    if t > s0 and t < K["mexico"]:
        text(c, "¿SOLO MANEJAS EFECTIVO?", 540, 800, 50, WHITE, F_BLACK, a=eo(p(t, s0, .3)))
    # cash appears
    ke = p(t, K["efectivo2"] - 0.15, .45)
    if ke > 0 and t < K["tarjeta2"] - 0.2:
        cash_stack(c, 540, 1250, 260, clamp(ke * 4) * (1 - p(t, K["tarjeta2"] - .5, .3)), back(ke))
        text(c, "SOLO EFECTIVO", 540, 1400, 44, GREEN, F_BLACK, a=clamp(ke * 4) * (1 - p(t, K["tarjeta2"] - .5, .3)))
    # card
    kc = p(t, K["tarjeta2"] - 0.15, .5)
    if kc > 0:
        cx, cy = 540, 960
        # bills flying into card on 'cargarlo'
        for i in range(4):
            st = K["cargarlo"] - 0.2 + i * 0.15
            q = eio(p(t, st, 0.5))
            if 0 < q < 1:
                bill(c, lerp(150 + i * 30, cx, q), lerp(1350, cy, q), 170 * (1 - 0.5 * q), 1 - q * 0.6, (1 - q) * 0.6)
        card(c, cx, cy, 480, clamp(kc * 4), -0.06, back(kc), "", (0.30, 0.38, 0.52))
        c.save(); c.translate(cx, cy); c.rotate(-0.06); c.scale(back(kc), back(kc))
        text(c, "FINABIEN", 0, -98, 58, WHITE, F_BLACK, a=clamp(kc * 4), track=4)
        c.restore()
        # load meter
        lm = eo(p(t, K["cargarlo"], 0.8))
        if lm > 0:
            rrect(c, cx - 200, cy + 190, 400, 26, 13); fill(c, WHITE, 0.15)
            rrect(c, cx - 200, cy + 190, 400 * lm, 26, 13); fill(c, GREEN, 1)
            text(c, "CARGADO" if lm >= 1 else "CARGANDO...", cx, cy + 250, 32, GREEN, F_BLACK, track=3)
        # transfer arrow
        ta = eio(p(t, K["enviarlo"], 0.7))
        if ta > 0:
            sx, sy = cx + 230, cy - 60
            ex, ey = 860, 640
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            mx, my = lerp(sx, ex, ta), lerp(sy, ey, ta)
            c.move_to(sx, sy); c.curve_to(sx + 80, sy - 40, ex, ey + 180, ex, ey + 180 - 180 * 1)
            c.new_path()
            # draw as straight dashed swoop
            pts = []
            for j in range(31):
                s = j / 30 * ta
                bx = (1 - s) ** 2 * sx + 2 * (1 - s) * s * (sx + 40) + s * s * ex
                by = (1 - s) ** 2 * sy + 2 * (1 - s) * s * (ey + 60) + s * s * (ey + 40)
                pts.append((bx, by))
            c.move_to(*pts[0])
            for q in pts[1:]: c.line_to(*q)
            stroke(c, GREEN, 12, 1)
            bx, by = pts[-1]; bx0, by0 = pts[-3]
            ang = math.atan2(by - by0, bx - bx0)
            c.save(); c.translate(bx, by); c.rotate(ang)
            c.move_to(26, 0); c.line_to(-14, -22); c.line_to(-14, 22); fill(c, GREEN, 1); c.restore()
            if ta >= 1:
                # house / family destination
                k = p(t, K["enviarlo"] + 0.7, .35)
                c.save(); c.translate(ex, ey - 20); c.scale(back(k), back(k))
                c.move_to(-60, 0); c.line_to(0, -55); c.line_to(60, 0); c.close_path(); fill(c, WHITE, 1)
                c.rectangle(-45, 0, 90, 65); fill(c, WHITE, 1)
                c.rectangle(-14, 22, 28, 43); fill(c, RED, 1)
                c.restore()
        kt = p(t, K["transf"] - 0.1, .4)
        if kt > 0:
            label_pill(c, 540, 1300, "TRANSFERENCIA", 50, GREEN_D, WHITE, clamp(kt * 4), back(kt))
        ks = p(t, K["sin"] - 0.1, .4)
        if ks > 0:
            c.save(); c.translate(540, 1460); c.scale(back(ks), back(ks))
            rrect(c, -430, -70, 860, 140, 30); fill(c, WHITE, clamp(ks * 4))
            text(c, "SIN EL IMPUESTO DEL 1%", 0, 0, 58, NAVY, F_BLACK, a=clamp(ks * 4))
            c.restore()
            check(c, 950, 1400, 70, 1, back(p(t, K["sin"] + 0.2, .3)))


def scene6(c, t):
    s0 = SCENES[5]
    k = p(t, s0, .5)
    # receipt
    rx, ry, rw, rh = 250, 600, 580, 820
    c.save(); c.translate(0, (1 - eo(k)) * 300)
    shadow_rect(c, rx, ry, rw, rh, 10)
    c.move_to(rx, ry); c.line_to(rx + rw, ry); c.line_to(rx + rw, ry + rh)
    n = 14
    for i in range(n):
        x = rx + rw - (i + 0.5) * rw / n; c.line_to(x, ry + rh - 22); c.line_to(x - rw / n / 2, ry + rh)
    c.line_to(rx, ry); c.close_path(); fill(c, (0.96, 0.97, 0.99), clamp(k * 3))
    al = clamp(k * 3)
    text(c, "RECIBO DE ENVÍO", rx + rw / 2, ry + 60, 40, NAVY, F_BLACK, a=al, track=2)
    c.set_dash([8, 8]); c.move_to(rx + 30, ry + 105); c.line_to(rx + rw - 30, ry + 105); stroke(c, GRAY, 3, al); c.set_dash([])
    rows = [("ENVÍO", "$300.00", None), ("TIPO DE CAMBIO", "17.20", "tipo"), ("COMISIÓN", "$9.99", "comision"), ("IMPUESTO", "$0.00", None)]
    hl = {"tipo": K["tipo"], "comision": K["comision"]}
    for i, (l, v, key) in enumerate(rows):
        y = ry + 180 + i * 120
        if key:
            hk = eo(p(t, hl[key] - 0.1, .35))
            if hk > 0:
                rrect(c, rx + 20, y - 45, (rw - 40) * hk, 90, 12); fill(c, RED, 0.95)
            col = WHITE if hk > 0.5 else NAVY
            vcol = WHITE if hk > 0.5 else GRAY2
        else:
            col, vcol = NAVY, GRAY2
        text(c, l, rx + 45, y, 36, col, F_BLACK, "l", al)
        text(c, v, rx + rw - 45, y, 38, vcol, F_BLACK, "r", al)
    c.set_dash([8, 8]); c.move_to(rx + 30, ry + 650); c.line_to(rx + rw - 30, ry + 650); stroke(c, GRAY, 3, al); c.set_dash([])
    text(c, "RECIBEN", rx + 45, ry + 720, 40, NAVY, F_BLACK, "l", al)
    text(c, "¿?", rx + rw - 45, ry + 720, 46, RED, F_BLACK, "r", al)
    c.restore()
    # magnifier path
    if t > s0 + 0.3:
        u = t
        if u < K["tipo"]:
            mx, my = lerp(820, 600, eio(p(u, s0 + .3, K["tipo"] - s0 - .3))), lerp(1400, ry + 300, eio(p(u, s0 + .3, K["tipo"] - s0 - .3)))
        elif u < K["comision"]:
            q = eio(p(u, K["tipo"] + 0.1, K["comision"] - K["tipo"] - 0.1))
            mx, my = lerp(600, 640, q), lerp(ry + 300, ry + 420, q)
        else:
            q = eio(p(u, K["ahi"], 1.0))
            mx, my = lerp(640, 560, q) + math.sin(t * 2) * 15, lerp(ry + 420, ry + 520, q)
        magnifier(c, mx, my, 110, eo(p(t, s0 + .3, .3)))
    if t > K["ahi"] - 0.1:
        kk = p(t, K["ahi"] - 0.1, .4)
        c.save(); c.translate(540, 1500); c.scale(back(kk), back(kk))
        rrect(c, -440, -80, 880, 160, 30); fill(c, RED, clamp(kk * 4))
        text(c, "AHÍ SE PIERDE MÁS DINERO", 0, 0, 54, WHITE, F_BLACK, a=clamp(kk * 4))
        c.restore()
    if t > K["compara"] - 0.1 and t < K["ahi"]:
        text(c, "COMPARA ANTES DE ENVIAR", 540, 1500, 48, WHITE, F_BLACK, a=eo(p(t, K["compara"] - 0.1, .3)) * (1 - p(t, K["ahi"] - .2, .15)))


def scene7(c, t):
    s0 = SCENES[6]
    k = p(t, s0, .45)
    c.save(); c.translate(540, 1000); c.scale(back(k), back(k))
    x0, y0, w, h = -420, -360, 840, 720
    shadow_rect(c, x0, y0, w, h, 40)
    rrect(c, x0, y0, w, h, 40); fill(c, WHITE, clamp(k * 4))
    text(c, "¿CÓMO LE MANDAS", 0, y0 + 85, 52, NAVY, F_BLACK, a=clamp(k * 4))
    text(c, "EL DINERO A TU FAMILIA?", 0, y0 + 150, 48, NAVY, F_BLACK, a=clamp(k * 4))
    opts = [("EFECTIVO", K["ef3"], 34), ("BANCO", K["banco3"], 41), ("APLICACIÓN", K["app"], 25)]
    for i, (lab, tt, pct) in enumerate(opts):
        y = y0 + 270 + i * 140
        ko = p(t, s0 + 0.4 + i * 0.12, .35)
        al = clamp(ko * 4)
        on = clamp((t - tt + 0.1) / 0.2)
        rrect(c, -360, y - 52, 720, 104, 52); fill(c, (0.92, 0.94, 0.97), al)
        if on > 0:
            rrect(c, -360, y - 52, 720 * eo(on), 104, 52); fill(c, RED, al)
        rrect(c, -360, y - 52, 720, 104, 52); stroke(c, RED if on > 0 else GRAY, 4, al)
        tc = WHITE if on > 0.5 else NAVY
        text(c, lab, -310, y, 44, tc, F_BLACK, "l", al)
        if on > 0:
            sc = 1 + 0.25 * math.exp(-(t - tt) * 6) if t > tt else 1
            text(c, "◀", 300, y, 40, WHITE, F_SB, "r", al * on, sc)
    c.restore()
    # comment bubble
    kb = p(t, K["teleo"] - 0.1, .4)
    if kb > 0:
        bounce = abs(math.sin((t - K["teleo"]) * 6)) * 30 * math.exp(-(t - K["teleo"]) * 1.2)
        c.save(); c.translate(540, 1470 - bounce); c.scale(back(kb), back(kb)); bubble(c, 0, 0, 150, clamp(kb * 4)); c.restore()
        label_pill(c, 540, 1600, "TE LEO EN LOS COMENTARIOS", 44, WHITE, NAVY, clamp(kb * 4), back(kb))
        # down arrow
        ay = 1680 + math.sin(t * 8) * 10
        c.move_to(540 - 28, ay); c.line_to(540 + 28, ay); c.line_to(540, ay + 34); fill(c, RED, clamp(kb * 4))


SCENE_FUNCS = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]


def transition(c, t):
    # diagonal red wipe + flash at each scene start
    for b in SCENES[1:-1]:
        d = t - b
        if -0.25 < d < 0.25:
            u = (d + 0.25) / 0.5
            x = lerp(-900, W + 900, eio(u))
            c.save(); c.translate(x, H / 2); c.rotate(0.35)
            c.rectangle(-140, -1400, 280, 2800); fill(c, RED, 1)
            c.rectangle(-190, -1400, 30, 2800); fill(c, WHITE, 0.9)
            c.rectangle(160, -1400, 18, 2800); fill(c, WHITE, 0.6)
            c.restore()
        if 0 <= d < 0.22:
            c.set_source_rgba(1, 1, 1, 0.45 * (1 - d / 0.22)); c.paint()


def subtitles(c, t):
    for ci, ch in enumerate(CHUNKS):
        s, e = chunk_window(ci)
        if not (s - 0.05 <= t < e):
            continue
        words = [WORDS[i][0].upper() for i in ch]
        size = 66
        gap = 22
        ws = [twidth(c, w, size) for w in words]
        total = sum(ws) + gap * (len(ws) - 1)
        if total > 900:
            size = int(size * 900 / total); ws = [twidth(c, w, size) for w in words]; total = sum(ws) + gap * (len(ws) - 1)
        k = eo(p(t, s - 0.05, 0.15))
        y = 330 + (1 - k) * 18
        pad = 34
        rrect(c, 540 - total / 2 - pad, y - 62, total + pad * 2, 124, 26); fill(c, (0.03, 0.08, 0.16), 0.72 * k)
        x = 540 - total / 2
        for j, (wd, ww) in enumerate(zip(words, ws)):
            i = ch[j]
            ws_, we_ = WORDS[i][1], (WORDS[i + 1][1] if i + 1 < len(WORDS) else WORDS[i][2])
            active = ws_ <= t < max(we_, WORDS[i][2])
            spoken = t >= ws_
            col = RED if active else WHITE
            a = k * (1.0 if spoken else 0.55)
            sc = 1.0 + (0.12 * math.exp(-(t - ws_) * 10) if active else 0)
            # outline for legibility
            c.save(); c.select_font_face(F_BLACK); c.set_font_size(size)
            c.translate(x + ww / 2, y); c.scale(sc, sc)
            c.move_to(-ww / 2, size * 0.36); c.text_path(wd)
            c.set_source_rgba(0, 0, 0, 0.6 * a); c.set_line_width(8); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
            c.set_source_rgba(*rgba(col, a)); c.fill()
            c.restore()
            x += ww + gap


def handle(c, t):
    a = 0.85
    text(c, "@capitalcuriosoo", 540, 1795, 30, WHITE, F_SB, a=0.55)


def frame(fi):
    t = fi / FPS
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_surface(BG); c.paint()
    c.save(); c.set_source_surface(GRID, -120 + math.sin(t * 0.3) * 40, -120 - (t * 12) % 60); c.paint(); c.restore()
    snow(c, t, 0.9)
    si = max(i for i in range(len(SCENES) - 1) if SCENES[i] <= t)
    c.save(); camera(c, t)
    SCENE_FUNCS[si](c, t)
    c.restore()
    lights(c, t)
    transition(c, t)
    c.save(); c.scale(2, 2); c.set_source_surface(NOISES[fi % 4]); c.paint(); c.restore()
    c.set_source_surface(VIG); c.paint()
    subtitles(c, t)
    handle(c, t)
    # intro fade from black
    if t < 0.25:
        c.set_source_rgba(0, 0, 0, 1 - t / 0.25); c.paint()
    return bytes(s.get_data())


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        for ts in sys.argv[2:]:
            fi = int(float(ts) * FPS)
            data = frame(fi)
            s = cairo.ImageSurface.create_for_data(bytearray(data), cairo.FORMAT_ARGB32, W, H)
            s.write_to_png(f"still_{float(ts):05.2f}.png")
    elif mode == "chunk":
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fi in range(a, b):
            ff.stdin.write(frame(fi))
        ff.stdin.close(); ff.wait()
