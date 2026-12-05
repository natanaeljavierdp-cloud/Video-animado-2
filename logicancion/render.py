# -*- coding: utf-8 -*-
"""Logicanción · Bichote — video vertical 1080x1920 en motion graphics 2D (Pillow + numpy + ffmpeg)."""
import json, math, os, sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, S = 1080, 1920, 24, 2
AUDIO = os.path.join(HERE, "narracion.mp3")
WORK = os.environ.get("WORK", "/tmp/logi_work")
os.makedirs(WORK, exist_ok=True)

BG = (18, 10, 28)
WHITE = (255, 255, 255)
GRAY = (138, 138, 138)
YEL = (255, 214, 10)
PINK = (255, 77, 141)
DARK = (11, 6, 18)
CARD = (28, 18, 40)

F_ANTON = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-%s.ttf"
_fc = {}


def font(kind, size):
    key = (kind, size)
    if key not in _fc:
        if kind == "anton":
            p = F_ANTON
        elif kind.startswith("mono"):
            p = MONO % kind.split(":")[1]
        else:
            p = INTER % kind
        _fc[key] = ImageFont.truetype(p, size)
    return _fc[key]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def eo(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eio(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x


def ap(t, t0, d=0.45):
    return eo((t - t0) / d)


def lerp(a, b, p):
    return a + (b - a) * p


def col(c, a=1.0):
    return (c[0], c[1], c[2], int(255 * clamp(a)))


def mix(c1, c2, p):
    return tuple(int(lerp(c1[i], c2[i], p)) for i in range(3))


# --------------------------------------------------------------------------- canvas helper (coords in 1080 space)
class Cv:
    def __init__(self, img, scale=S):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")
        self.s = scale

    def P(self, v):
        return v * self.s

    def text(self, xy, s, kind, size, fill, anchor="la", stroke=0, stroke_fill=None, spacing=0):
        f = font(kind, int(size * self.s))
        if not s:
            return
        x, y = xy[0] * self.s, xy[1] * self.s
        sw = int(stroke * self.s) if stroke else 0
        bb = self.d.textbbox((x, y), s, font=f, anchor=anchor, stroke_width=sw)
        x0, y0 = int(math.floor(bb[0])) - 2, int(math.floor(bb[1])) - 2
        wd, ht = int(math.ceil(bb[2])) - x0 + 4, int(math.ceil(bb[3])) - y0 + 4
        if wd <= 0 or ht <= 0:
            return
        layers = []
        if sw:
            m = Image.new("L", (wd, ht), 0)
            ImageDraw.Draw(m).text((x - x0, y - y0), s, font=f, fill=255, anchor=anchor, stroke_width=sw, stroke_fill=255)
            layers.append((m, stroke_fill))
        m = Image.new("L", (wd, ht), 0)
        ImageDraw.Draw(m).text((x - x0, y - y0), s, font=f, fill=255, anchor=anchor)
        layers.append((m, fill))
        for m, c in layers:
            a = c[3] if len(c) > 3 else 255
            if a <= 0:
                continue
            if a < 255:
                m = m.point(lambda v, a=a: v * a // 255)
            if self.img.mode == "RGBA":
                solid = Image.new("RGBA", (wd, ht), tuple(c[:3]) + (255,))
                solid.putalpha(m)
                self.img.alpha_composite(solid, (x0, y0)) if x0 >= 0 and y0 >= 0 else self.img.paste(solid, (x0, y0), solid)
            else:
                self.img.paste(tuple(c[:3]), (x0, y0, x0 + wd, y0 + ht), m)

    def tw(self, s, kind, size):
        f = font(kind, int(size * self.s))
        return f.getlength(s) / self.s

    def line(self, pts, fill, w):
        pts = [(x * self.s, y * self.s) for x, y in pts]
        self.d.line(pts, fill=fill, width=max(1, int(w * self.s)), joint="curve")
        r = w * self.s / 2
        if w >= 2:
            for x, y in (pts[0], pts[-1]):
                self.d.ellipse([x - r + 0.5, y - r + 0.5, x + r - 0.5, y + r - 0.5], fill=fill)

    def rect(self, b, fill=None, outline=None, w=1, r=0):
        b = [v * self.s for v in b]
        if b[2] - b[0] < 1 or b[3] - b[1] < 1:
            return
        r = min(r, (b[2] - b[0]) / 2 / self.s, (b[3] - b[1]) / 2 / self.s) if r else 0
        if r:
            self.d.rounded_rectangle(b, radius=r * self.s, fill=fill, outline=outline, width=int(w * self.s))
        else:
            self.d.rectangle(b, fill=fill, outline=outline, width=int(w * self.s))

    def ellipse(self, b, fill=None, outline=None, w=1):
        b = [v * self.s for v in b]
        self.d.ellipse(b, fill=fill, outline=outline, width=int(w * self.s))

    def circle(self, cx, cy, r, fill=None, outline=None, w=1):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, w)

    def arc(self, cx, cy, r, a0, a1, fill, w):
        b = [(cx - r) * self.s, (cy - r) * self.s, (cx + r) * self.s, (cy + r) * self.s]
        self.d.arc(b, a0, a1, fill=fill, width=int(w * self.s))

    def poly(self, pts, fill=None, outline=None, w=1):
        sp = [(x * self.s, y * self.s) for x, y in pts]
        if fill:
            self.d.polygon(sp, fill=fill)
        if outline:
            self.line(list(pts) + [pts[0], pts[1]], outline, w)


def wrap(cv, s, kind, size, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if cv.tw(t, kind, size) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def partial_line(cv, p0, p1, prog, fill, w):
    if prog <= 0:
        return
    x = lerp(p0[0], p1[0], prog)
    y = lerp(p0[1], p1[1], prog)
    cv.line([p0, (x, y)], fill, w)


def arrow(cv, p0, p1, prog, fill, w, head=18):
    if prog <= 0:
        return
    x = lerp(p0[0], p1[0], prog)
    y = lerp(p0[1], p1[1], prog)
    cv.line([p0, (x, y)], fill, w)
    a = math.atan2(y - p0[1], x - p0[0])
    for da in (2.6, -2.6):
        cv.line([(x, y), (x + head * math.cos(a + da), y + head * math.sin(a + da))], fill, w)


# --------------------------------------------------------------------------- icons (line style)
def ic_car(cv, cx, cy, s, c, w):
    pts = [(-0.52, 0.18), (-0.52, 0.0), (-0.36, -0.04), (-0.2, -0.24), (0.18, -0.24), (0.34, -0.04),
           (0.52, 0.0), (0.52, 0.18)]
    cv.line([(cx + x * s, cy + y * s) for x, y in pts], c, w)
    cv.line([(cx - 0.18 * s, cy + 0.18 * s), (cx + 0.18 * s, cy + 0.18 * s)], c, w)
    cv.line([(cx - 0.52 * s, cy + 0.18 * s), (cx - 0.46 * s, cy + 0.18 * s)], c, w)
    cv.line([(cx + 0.46 * s, cy + 0.18 * s), (cx + 0.52 * s, cy + 0.18 * s)], c, w)
    for wx in (-0.32, 0.32):
        cv.circle(cx + wx * s, cy + 0.2 * s, 0.12 * s, outline=c, w=w)
    cv.line([(cx - 0.02 * s, cy - 0.22 * s), (cx - 0.02 * s, cy - 0.04 * s)], c, w * 0.7)


def ic_person(cv, cx, cy, s, c, w):
    cv.circle(cx, cy - 0.2 * s, 0.13 * s, outline=c, w=w)
    cv.arc(cx, cy + 0.32 * s, 0.26 * s, 180, 360, c, w)


def ic_group(cv, cx, cy, s, c, w):
    ic_person(cv, cx - 0.27 * s, cy + 0.04 * s, s * 0.8, c, w)
    ic_person(cv, cx + 0.27 * s, cy + 0.04 * s, s * 0.8, c, w)
    ic_person(cv, cx, cy, s, c, w)


def ic_shirt(cv, cx, cy, s, c, w):
    p = [(-0.15, -0.32), (-0.42, -0.2), (-0.52, 0.0), (-0.32, 0.08), (-0.3, 0.38), (0.3, 0.38), (0.32, 0.08),
         (0.52, 0.0), (0.42, -0.2), (0.15, -0.32)]
    cv.line([(cx + x * s, cy + y * s) for x, y in p], c, w)
    cv.arc(cx, cy - 0.34 * s, 0.15 * s, 0, 180, c, w)


def ic_check(cv, cx, cy, s, c, w, prog=1.0):
    p = [(cx - 0.35 * s, cy), (cx - 0.1 * s, cy + 0.25 * s), (cx + 0.38 * s, cy - 0.3 * s)]
    if prog <= 0:
        return
    if prog < 0.4:
        partial_line(cv, p[0], p[1], prog / 0.4, c, w)
    else:
        cv.line([p[0], p[1]], c, w)
        partial_line(cv, p[1], p[2], (prog - 0.4) / 0.6, c, w)


def ic_note(cv, cx, cy, s, c, w, fill=None):
    hx, hy = cx - 0.12 * s, cy + 0.28 * s
    cv.ellipse([hx - 0.17 * s, hy - 0.12 * s, hx + 0.17 * s, hy + 0.12 * s], fill=fill, outline=c, w=w)
    cv.line([(hx + 0.16 * s, hy - 0.02 * s), (hx + 0.16 * s, cy - 0.38 * s)], c, w)
    cv.line([(hx + 0.16 * s, cy - 0.38 * s), (hx + 0.4 * s, cy - 0.22 * s), (hx + 0.4 * s, cy - 0.08 * s)], c, w)


def ic_chain(cv, cx, cy, s, c, w):
    n = 5
    for i in range(n):
        x = cx + (i - (n - 1) / 2) * 0.2 * s
        if i % 2 == 0:
            cv.ellipse([x - 0.13 * s, cy - 0.08 * s, x + 0.13 * s, cy + 0.08 * s], outline=c, w=w)
        else:
            cv.ellipse([x - 0.11 * s, cy - 0.035 * s, x + 0.11 * s, cy + 0.035 * s], outline=c, w=w)
    cv.arc(cx, cy - 0.35 * s, 0.6 * s, 50, 130, c, w * 0.7)


def ic_crown(cv, cx, cy, s, c, w):
    p = [(-0.45, 0.25), (-0.5, -0.25), (-0.22, 0.02), (0.0, -0.35), (0.22, 0.02), (0.5, -0.25), (0.45, 0.25)]
    cv.poly([(cx + x * s, cy + y * s) for x, y in p], outline=c, w=w)
    cv.line([(cx - 0.45 * s, cy + 0.36 * s), (cx + 0.45 * s, cy + 0.36 * s)], c, w)
    for x, y in ((-0.5, -0.25), (0.0, -0.35), (0.5, -0.25)):
        cv.circle(cx + x * s, cy + y * s - 0.06 * s, 0.045 * s, outline=c, w=w * 0.8)


def ic_bars(cv, cx, cy, s, c, w, close=1.0):
    x0, x1, y0, y1 = cx - 0.4 * s, cx + 0.4 * s, cy - 0.45 * s, cy + 0.45 * s
    cv.rect([x0, y0, x1, y1], outline=c, w=w)
    # sliding barred door
    off = (1 - close) * 0.8 * s
    dx0 = x0 + off
    for i in range(5):
        x = dx0 + 0.08 * s + i * 0.16 * s
        if x < x1 - 2:
            cv.line([(x, y0 + 4), (x, y1 - 4)], c, w)
    if dx0 < x1:
        cv.line([(dx0, cy - 0.1 * s), (min(x1, dx0 + 0.8 * s), cy - 0.1 * s)], c, w * 0.8)


def ic_candle(cv, cx, cy, s, c, w, t=0.0, flame=(200, 170, 110)):
    cv.rect([cx - 0.13 * s, cy - 0.05 * s, cx + 0.13 * s, cy + 0.45 * s], outline=c, w=w)
    cv.line([(cx, cy - 0.05 * s), (cx, cy - 0.13 * s)], c, w * 0.7)
    fl = 1 + 0.08 * math.sin(t * 9) + 0.05 * math.sin(t * 23)
    sway = 0.02 * s * math.sin(t * 5)
    fy = cy - 0.15 * s
    pts = []
    for i in range(24):
        a = i / 24 * 2 * math.pi
        r = 0.08 * s
        x = math.sin(a) * r
        y = -math.cos(a) * r
        if y < 0:
            y *= 2.6 * fl
            x *= 0.9
        pts.append((cx + x + sway * (-y / (0.3 * s)), fy - 0.09 * s + y))
    cv.poly(pts, fill=col(flame, 0.9))
    cv.line([(cx - 0.35 * s, cy + 0.45 * s), (cx + 0.35 * s, cy + 0.45 * s)], c, w)


def ic_mother(cv, cx, cy, s, c, w):
    # bowed head silhouette, seated, hands covering face — symbolic
    cv.circle(cx + 0.1 * s, cy - 0.22 * s, 0.13 * s, outline=c, w=w)
    body = [(-0.32, 0.45), (-0.3, 0.1), (-0.18, -0.12), (0.0, -0.16), (0.14, -0.06), (0.26, 0.1), (0.32, 0.45)]
    cv.line([(cx + x * s, cy + y * s) for x, y in body], c, w)
    cv.line([(cx - 0.05 * s, cy + 0.02 * s), (cx + 0.12 * s, cy - 0.12 * s)], c, w * 0.8)
    # headscarf hint
    cv.arc(cx + 0.1 * s, cy - 0.22 * s, 0.19 * s, 170, 330, c, w * 0.7)


def ic_bubble(cv, cx, cy, s, c, w, t=0):
    cv.rect([cx - 0.5 * s, cy - 0.35 * s, cx + 0.5 * s, cy + 0.25 * s], outline=c, w=w, r=0.14 * s)
    cv.line([(cx - 0.2 * s, cy + 0.25 * s), (cx - 0.3 * s, cy + 0.46 * s), (cx - 0.02 * s, cy + 0.25 * s)], c, w)
    for i in range(3):
        a = 0.5 + 0.5 * math.sin(t * 4 - i * 0.9)
        cv.circle(cx + (i - 1) * 0.22 * s, cy - 0.05 * s, 0.05 * s, fill=col(c[:3] if len(c) > 3 else c, 0.4 + 0.6 * a))


def ic_flag(cv, x, y, wd, ht, c, w, prog=1.0):
    # Puerto Rico flag in fine lines
    cv.rect([x, y, x + wd, y + ht], outline=col(c, prog), w=w)
    for i in range(1, 5):
        yy = y + ht * i / 5
        if i % 2 == 1:
            partial_line(cv, (x, yy), (x + wd, yy), prog, col(c, 0.9), w)
        else:
            partial_line(cv, (x, yy), (x + wd, yy), prog, col(c, 0.5), w)
    for i in (0, 2, 4):  # light red fill hint stripes
        yy = y + ht * i / 5
        cv.rect([x + 1, yy + 1, x + 1 + (wd - 2) * prog, yy + ht / 5 - 1], fill=(230, 60, 80, 70))
    tri = [(x, y), (x + ht * 0.86, y + ht / 2), (x, y + ht)]
    cv.poly(tri, fill=(20, 60, 160, int(200 * prog)), outline=col(c, prog), w=w)
    # star
    sx, sy, r = x + ht * 0.3, y + ht / 2, ht * 0.15
    st = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        st.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
    cv.poly(st, fill=col(WHITE, prog))


def disco_ball(cv, cx, cy, r, glow, t, line_c=(210, 205, 225)):
    a = clamp(glow)
    cv.circle(cx, cy, r, fill=(40, 26, 58, int(255 * a)))
    lc = col(line_c, 0.55 * a)
    for k in range(-3, 4):
        yy = cy + k * r / 4
        hw = math.sqrt(max(0, r * r - (yy - cy) ** 2))
        cv.line([(cx - hw, yy), (cx + hw, yy)], lc, 2)
    rot = (t * 0.25) % 1.0
    for k in range(8):
        ph = (k / 8 + rot / 8) * math.pi
        rx = abs(math.cos(ph)) * r
        if rx > 3:
            cv.ellipse([cx - rx, cy - r, cx + rx, cy + r], outline=lc, w=2)
    cv.circle(cx, cy, r, outline=col(WHITE, 0.9 * a), w=3)
    # sparkles
    for i, (ox, oy) in enumerate(((-0.45, -0.5), (0.5, -0.2), (-0.15, 0.55))):
        tw = 0.5 + 0.5 * math.sin(t * 3 + i * 2.1)
        sx, sy, ss = cx + ox * r, cy + oy * r, r * 0.12 * (0.6 + 0.4 * tw)
        cc = col(YEL, a * (0.4 + 0.6 * tw))
        cv.poly([(sx, sy - ss), (sx + ss * 0.25, sy - ss * 0.25), (sx + ss, sy), (sx + ss * 0.25, sy + ss * 0.25),
                 (sx, sy + ss), (sx - ss * 0.25, sy + ss * 0.25), (sx - ss, sy), (sx - ss * 0.25, sy - ss * 0.25)],
                fill=cc)


def draw_logo(cv, cx, cy, sz, t, p_ball=1.0, p_ring=1.0, p_handle=1.0, p_note=1.0):
    """Recreated Logicanción mark: magnifying glass whose lens is a disco ball with a music note."""
    rr = sz * 0.5
    if p_ball > 0:
        disco_ball(cv, cx, cy, rr * 0.8, p_ball, t)
    if p_note > 0:
        ic_note(cv, cx, cy, rr * 0.95, col(YEL, p_note), max(2, sz * 0.03), fill=col(YEL, p_note))
    if p_ring > 0:
        cv.arc(cx, cy, rr, -90, -90 + 360 * p_ring, col(WHITE, 1), max(3, sz * 0.05))
    if p_handle > 0:
        a = math.radians(45)
        p0 = (cx + rr * math.cos(a), cy + rr * math.sin(a))
        p1 = (cx + rr * 1.75 * math.cos(a), cy + rr * 1.75 * math.sin(a))
        partial_line(cv, p0, p1, p_handle, col(YEL, 1), max(5, sz * 0.11))


# --------------------------------------------------------------------------- words / subtitles
RAW = json.load(open(os.path.join(HERE, "words_raw.json"), encoding="utf-8"))


def fix_words(raw):
    out = []
    i = 0
    while i < len(raw):
        w, s, e = raw[i]
        if w == "Doble" and i + 1 < len(raw) and raw[i + 1][0].startswith("A"):
            out.append(["AA" + raw[i + 1][0][1:], s, raw[i + 1][2]])
            i += 2
            continue
        if w == "Lohi" and i + 1 < len(raw):
            out.append(["Logicanción" + raw[i + 1][0][len("Canción"):], s, raw[i + 1][2]])
            i += 2
            continue
        w = w.replace("sólo", "solo")
        out.append([w, s, e])
        i += 1
    # punctuation / capitalisation fixes
    for k, (w, s, e) in enumerate(out):
        if w == "te" and out[k - 1][0] == "pero" and k > 0 and s < 7:
            out[k][0] = "¿te"
        if w in ("bichote?",) and s > 26:
            out[k][0] = "«Bichote»?"
        if w == "Bichote," and s < 10:
            out[k][0] = "«Bichote»,"
    return out


WORDS = fix_words(RAW)
KEYS = {"realmente", "bichote", "aa", "contradicciones", "primero", "segundo", "tercero", "cuarto", "quinto",
        "carro", "corillo", "compra", "cirugía", "cartera", "preso", "mensajes", "lealtad", "explicación",
        "suegro", "alejamiento", "amigas", "resumen", "serio", "estudio", "psicología", "agresivos",
        "hostilidad", "broma", "pittsburgh", "siete", "diez", "vicios", "bonito", "consecuencias", "prendas",
        "poder", "cárcel", "velorios", "madre", "influyen", "música", "comentarios", "logicanción", "piensan",
        "discoteca", "vistes", "acepten", "existe", "existe."}


def norm(w):
    return w.lower().strip("¿?¡!,.«»…:;\"'")


def build_chunks():
    chunks, cur = [], []
    for k, (w, s, e) in enumerate(WORDS):
        if cur:
            txt = " ".join(x[0] for x in cur + [[w]])
            gap = s - cur[-1][2]
            if len(txt) > 30 or len(cur) >= 5 or gap > 0.5 or cur[-1][0][-1] in ",.?":
                chunks.append(cur)
                cur = []
        cur.append([w, s, e])
    if cur:
        chunks.append(cur)
    res = []
    for i, c in enumerate(chunks):
        st = c[0][1] - 0.05
        en = c[-1][2] + 0.5
        if i + 1 < len(chunks):
            en = min(en, chunks[i + 1][0][1] - 0.05)
        res.append((st, en, c))
    return res


CHUNKS = build_chunks()

# --------------------------------------------------------------------------- audio envelope
def load_env():
    wav = os.path.join(WORK, "voz16.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-ar", "16000", "-ac", "1", wav], check=True)
    wf = wave.open(wav)
    a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    n = len(a) // hop
    env = np.sqrt(np.mean(a[: n * hop].reshape(n, hop) ** 2, axis=1))
    env = env / (env.max() + 1e-6)
    return env


DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AUDIO],
                           capture_output=True, text=True).stdout.strip())
NF = int(math.ceil(DUR * FPS))
ENV = load_env()


def env_at(t):
    i = int(t * FPS)
    return float(ENV[i]) if 0 <= i < len(ENV) else 0.0


# --------------------------------------------------------------------------- timeline
SCENES = [  # (start, end, name)
    (0.0, 8.95, "hook"), (8.95, 13.05, "ficha"), (13.05, 28.3, "c1"), (28.3, 39.45, "c2"),
    (39.45, 54.4, "c3"), (54.4, 65.45, "c4"), (65.45, 75.3, "c5"), (75.3, 96.95, "studies"),
    (96.95, 104.65, "contrast"), (104.65, 110.55, "ask"), (110.55, 999, "close")]
TR = 0.55  # wipe duration
NEQ = {1: 22.9, 2: 31.44, 3: 43.16, 4: 57.36, 5: 68.96}  # "≠" moments -> counter
COUNTER_ON = 11.86

# --------------------------------------------------------------------------- shared widgets
def header(cv, t, t0, num):
    p = ap(t, t0, 0.5)
    if p <= 0:
        return
    x = 70 - 30 * (1 - p)
    cv.text((x, 400), "CONTRADICCIÓN", "anton", 64, col(WHITE, p))
    wv = cv.tw("CONTRADICCIÓN", "anton", 64)
    cv.text((x + wv + 18, 404), "%02d" % num, "mono:ExtraBold", 58, col(PINK, p))
    cv.text((x + wv + 18 + cv.tw("00", "mono:ExtraBold", 58) + 4, 424), "/05", "mono:Bold", 30, col(GRAY, p))
    # underline drawing
    partial_line(cv, (70, 488), (940, 488), ap(t, t0 + 0.15, 0.8), col(GRAY, 0.35), 2)


def card(cv, t, t0, y, label, text, c, ref, wmax=870):
    p = ap(t, t0, 0.55)
    if p <= 0:
        return y
    x0 = 70 + 40 * (1 - p)
    lines = wrap(cv, text, "SemiBold", 40, wmax - 70)
    h = 78 + len(lines) * 52 + 26
    x1 = x0 + wmax
    cv.rect([x0, y, x1, y + h], fill=(28, 18, 40, int(235 * p)), r=14)
    # border draws itself
    bp = ap(t, t0 + 0.05, 0.7)
    cv.rect([x0, y, x1, y + h], outline=col(c, 0.25 * p), w=2, r=14)
    partial_line(cv, (x0 + 14, y), (x1 - 14, y), bp, col(c, p), 4)
    cv.line([(x0, y + 14), (x0, y + h - 14)], col(c, p), 6)
    # label tab
    lw = cv.tw(label, "Black", 24) + 32
    cv.rect([x0 + 28, y + 20, x0 + 28 + lw, y + 58], fill=col(c, p), r=6)
    cv.text((x0 + 44, y + 39), label, "Black", 24, col(DARK, p), anchor="lm")
    cv.text((x1 - 26, y + 39), ref, "mono:Medium", 20, col(GRAY, p), anchor="rm")
    for i, ln in enumerate(lines):
        tp = ap(t, t0 + 0.2 + i * 0.12, 0.45)
        cv.text((x0 + 40 + 16 * (1 - tp), y + 82 + i * 52), ln, "SemiBold", 40, col(WHITE, tp))
    return y + h


def neq(cv, t, t0, cx, cy):
    if t < t0:
        return
    p1 = ap(t, t0, 0.3)
    p2 = ap(t, t0 + 0.15, 0.3)
    p3 = ap(t, t0 + 0.35, 0.35)
    s = 46
    cv.circle(cx, cy, 52, fill=(255, 77, 141, int(28 * p1)))
    partial_line(cv, (cx - s, cy - 14), (cx + s, cy - 14), p1, PINK, 9)
    partial_line(cv, (cx - s, cy + 14), (cx + s, cy + 14), p2, PINK, 9)
    partial_line(cv, (cx + 22, cy - 46), (cx - 22, cy + 46), p3, PINK, 9)


def contradiction_frame(cv, t, num, t_head, t_c1, t_c2, txt1, txt2):
    header(cv, t, t_head, num)
    y1 = 515
    yb = card(cv, t, t_c1, y1, "LO QUE DICE", txt1, YEL, "REF. %02d-A" % num)
    yb = yb if yb != y1 else 515 + 182
    yc = yb + 62
    neq(cv, t, t_c2, 505, yc)
    y2 = yc + 62
    yb2 = card(cv, t, t_c2 + 0.25, y2, "PERO DESPUÉS DICE", txt2, PINK, "REF. %02d-B" % num)
    return max(yb2, y2 + 182)


# --------------------------------------------------------------------------- scenes
def sc_hook(cv, t):
    p = ap(t, 0.05, 0.6)
    cv.text((505, 430), "ANÁLISIS DE LETRA", "mono:Bold", 30, col(GRAY, p), anchor="mm")
    cv.text((505, 480), "EXPEDIENTE  ·  LOGICANCIÓN", "mono:Medium", 22, col(GRAY, 0.6 * p), anchor="mm")
    # waveform
    cy = 900
    freeze_t = 7.46
    tt = min(t, freeze_t)
    flat = eio((t - freeze_t) / 0.6)
    amp_env = 0.25 + 0.75 * max(env_at(tt), env_at(tt - 0.04), env_at(tt + 0.04))
    pts = []
    n = 160
    for i in range(n + 1):
        x = 90 + 820 * i / n
        u = i / n
        win = math.sin(math.pi * u) ** 1.5
        v = (math.sin(u * 23 + tt * 9) * 0.55 + math.sin(u * 51 - tt * 13) * 0.3 + math.sin(u * 97 + tt * 21) * 0.15)
        y = cy + v * 230 * amp_env * win * (1 - flat)
        pts.append((x, y))
    a = p
    cv.line(pts, col(YEL, 0.18 * a), 14)
    cv.line(pts, col(YEL, a), 5)
    # grid ticks
    for i in range(11):
        x = 90 + 82 * i
        cv.line([(x, cy + 280), (x, cy + 296)], col(GRAY, 0.5 * p), 2)
    cv.line([(90, cy + 288), (910, cy + 288)], col(GRAY, 0.3 * p), 2)
    cv.text((90, cy + 316), "00:00", "mono:Medium", 22, col(GRAY, 0.7 * p))
    secs = min(t, freeze_t)
    cv.text((910, cy + 316), "SEÑAL %05.2f s" % secs, "mono:Medium", 22, col(GRAY, 0.7 * p), anchor="ra")
    # flat & question
    if t > freeze_t:
        q = ap(t, 7.6, 0.6)
        cv.text((505 , 1330 - 20 * (1 - q)), "¿QUÉ DICE", "anton", 120, col(WHITE, q), anchor="mm")
        cv.text((505, 1470 - 20 * (1 - q)), "REALMENTE?", "anton", 120, col(YEL, q), anchor="mm")
        # scanning dot on flat line
        if flat > 0.95:
            sx = 90 + 820 * (((t - 8.1) * 0.6) % 1.0)
            cv.circle(sx, cy, 7, fill=col(YEL, 0.9))
    else:
        cv.text((505, 1330), "SEÑAL EN VIVO", "mono:Bold", 26, col(GRAY, 0.55 * p * (0.6 + 0.4 * math.sin(t * 4))), anchor="mm")


def sc_ficha(cv, t):
    t0 = 9.0
    p = ap(t, t0, 0.5)
    x0, y0, x1, y1 = 70, 470, 940, 1330
    cv.rect([x0 + 30 * (1 - p), y0, x1 + 30 * (1 - p), y1], fill=(28, 18, 40, int(230 * p)), r=16)
    cv.rect([x0 + 30 * (1 - p), y0, x1 + 30 * (1 - p), y1], outline=col(GRAY, 0.4 * p), w=2, r=16)
    cv.text((x0 + 40, y0 + 40), "FICHA DE ANÁLISIS", "anton", 56, col(WHITE, p))
    cv.text((x1 - 40, y0 + 56), "EXP. 024", "mono:Bold", 26, col(GRAY, p), anchor="ra")
    partial_line(cv, (x0 + 40, y0 + 130), (x1 - 40, y0 + 130), ap(t, t0 + 0.1, 0.6), col(YEL, 0.9), 3)
    rows = [(9.36, "CANCIÓN", "Bichote", WHITE), (10.08, "ARTISTA", "Anuel AA", WHITE),
            (10.5, "PAÍS", "Puerto Rico", WHITE), (10.9, "GÉNERO", "Trap / urbano", WHITE),
            (11.3, "ESTADO", "EN ANÁLISIS", YEL)]
    for i, (ts, k, v, c) in enumerate(rows):
        q = ap(t, ts, 0.4)
        if q <= 0:
            continue
        y = y0 + 180 + i * 125
        cv.text((x0 + 40, y), k + ":", "mono:Bold", 30, col(GRAY, q))
        a = q
        if k == "ESTADO":
            a = q * (0.35 + 0.65 * (0.5 + 0.5 * math.cos((t - ts) * 2 * math.pi * 1.2)))
            cv.circle(x0 + 330 + 16 * (1 - q) - 26, y + 24, 9, fill=col(YEL, a))
        # typed value
        nch = int(len(v) * clamp((t - ts) / 0.45))
        cv.text((x0 + 330 + 16 * (1 - q), y - 8), v[:nch], "Bold" if k != "ESTADO" else "Black", 48, col(c, a))
        if k == "PAÍS":
            fx = x0 + 330 + cv.tw(v, "Bold", 48) + 30
            ic_flag(cv, fx, y - 2, 84, 54, WHITE, 2, prog=ap(t, ts + 0.2, 0.6))
        partial_line(cv, (x0 + 40, y + 78), (x1 - 40, y + 78), q, col(GRAY, 0.18), 2)


def sc_c1(cv, t):
    yb = contradiction_frame(cv, t, 1, 13.2, 13.82, NEQ[1], "La gente lo juzga solo por las apariencias.",
                             "Él mismo se presenta así, y hasta la canción lleva ese nombre.")
    base = yb + 48
    p = ap(t, 16.4, 0.5)
    icons = [(200, ic_car, "CARRO", 17.14), (505, ic_group, "CORILLO", 17.76), (810, ic_shirt, "ROPA", 23.26)]
    for cx, fn, lab, tc in icons:
        cy = base + 70
        cv.circle(cx, cy, 78, outline=col(GRAY, 0.35 * p), w=2)
        fn(cv, cx, cy, 120, col(WHITE, p), 4)
        cv.text((cx, cy + 108), lab, "mono:Bold", 24, col(GRAY, p), anchor="mm")
        cp = ap(t, tc, 0.4)
        if cp > 0:
            cv.circle(cx + 62, cy - 58, 26, fill=col(YEL, cp))
            ic_check(cv, cx + 62, cy - 58, 30, col(DARK, 1), 5, cp)
    # arrows to title
    ta = 25.76
    ty = base + 300
    for cx, *_ in icons:
        arrow(cv, (cx, base + 200), (505 + (cx - 505) * 0.25, ty - 52), ap(t, ta + (abs(cx - 505) / 3000), 0.45),
              col(YEL, 0.9), 4, 16)
    q = ap(t, 26.5, 0.5)
    if q > 0:
        cv.text((505, ty + 10 + 12 * (1 - q)), "BICHOTE", "anton", 96, col(YEL, q), anchor="mm")


def sc_c2(cv, t):
    yb = contradiction_frame(cv, t, 2, 28.48, 29.1, NEQ[2], "El amor de ella no se compra.",
                             "Le ofrece comprarle de todo, hasta una cirugía.")
    base = yb + 40
    # price tag
    p = ap(t, 30.3, 0.5)
    if p > 0:
        x0, y0 = 80, base + 40
        sway = math.sin(t * 1.6) * 1.5
        pts = [(x0, y0 + 20), (x0 + 50, y0 - 20), (x0 + 330, y0 - 20), (x0 + 330, y0 + 140), (x0 + 50, y0 + 140),
               (x0, y0 + 100)]
        pts = [(x, y + sway) for x, y in pts]
        cv.poly(pts, fill=(28, 18, 40, int(240 * p)), outline=col(YEL, p), w=4)
        cv.circle(x0 + 40, y0 + 60 + sway, 11, outline=col(YEL, p), w=3)
        cv.text((x0 + 195, y0 + 32 + sway), "NO SE", "anton", 44, col(YEL, p), anchor="mm")
        cv.text((x0 + 195, y0 + 90 + sway), "VENDE", "anton", 44, col(YEL, p), anchor="mm")
        sp = ap(t, 36.6, 0.5)
        if sp > 0:
            partial_line(cv, (x0 + 70, y0 + 120 + sway), (x0 + 310, y0 + sway), sp, PINK, 7)
            cv.text((x0 + 165, y0 + 200), "¿SEGURO?", "mono:ExtraBold", 30, col(PINK, sp), anchor="mm")
    # shopping list
    items = [(32.96, "ROPA DE MARCA", 2500), (33.3, "PRENDAS", 15000), (33.62, "VIAJES", 8000),
             (33.95, "CARRO NUEVO", 60000), (34.74, "CIRUGÍA", 12000)]
    lx0, lx1 = 450, 940
    q = ap(t, 32.5, 0.5)
    if q > 0:
        cv.text((lx0, base), "LISTA DE COMPRAS", "mono:Bold", 24, col(GRAY, q))
        cv.text((lx1, base), "USD*", "mono:Bold", 24, col(GRAY, q), anchor="ra")
        partial_line(cv, (lx0, base + 38), (lx1, base + 38), q, col(GRAY, 0.4), 2)
    total = 0.0
    for i, (ts, name, val) in enumerate(items):
        r = ap(t, ts, 0.35)
        if r <= 0:
            continue
        y = base + 56 + i * 50
        c = PINK if name == "CIRUGÍA" else WHITE
        cv.text((lx0 + 12 * (1 - r), y), name, "SemiBold", 30, col(c, r))
        cv.text((lx1, y + 2), "{:,}".format(val), "mono:Bold", 28, col(c, r), anchor="ra")
        total += val * clamp((t - ts) / 0.6)
    if t > 32.96:
        y = base + 56 + 5 * 50 + 10
        cv.line([(lx0, y), (lx1, y)], col(GRAY, 0.5), 2)
        flash = 0.0
        if t > 37.2:
            flash = 0.5 + 0.5 * math.sin((t - 37.2) * 6)
        cc = mix(YEL, WHITE, flash * 0.5)
        cv.text((lx0, y + 14), "TOTAL", "mono:ExtraBold", 32, col(YEL))
        cv.text((lx1, y + 10), "${:,}".format(int(total)), "mono:ExtraBold", 40, col(cc), anchor="ra")
        cv.text((lx0, y + 64), "*cifras ilustrativas", "Medium", 20, col(GRAY, 0.7))


def sc_c3(cv, t):
    yb = contradiction_frame(cv, t, 3, 39.66, 40.28, NEQ[3], "Le pide lealtad si algún día cae preso.",
                             "No le explica los mensajes de otra mujer.")
    base = yb + 40
    p = ap(t, 41.0, 0.6)
    if p <= 0:
        return
    cx = 505
    top = base + 30
    bottom = base + 390
    tilt = math.radians(13) * eio((t - 48.1) / 1.2) + math.radians(0.6) * math.sin(t * 1.3)
    a = col(WHITE, p)
    cv.line([(cx, top), (cx, bottom)], a, 5)
    cv.line([(cx - 90, bottom), (cx + 90, bottom)], a, 5)
    cv.circle(cx, top, 10, fill=a)
    L = 290
    lx, ly = cx - L * math.cos(tilt), top + L * math.sin(tilt)
    rx, ry = cx + L * math.cos(tilt), top - L * math.sin(tilt)
    cv.line([(lx, ly), (rx, ry)], a, 5)
    for (px, py), c, filled, lab in (((lx, ly), YEL, True, ("LEALTAD", "QUE PIDE")),
                                      ((rx, ry), PINK, False, ("EXPLICACIONES", "QUE DA"))):
        pan_y = py + 140
        cv.line([(px, py), (px - 80, pan_y)], col(c, p), 3)
        cv.line([(px, py), (px + 80, pan_y)], col(c, p), 3)
        cv.arc(px, pan_y - 10, 95, 10, 170, col(c, p), 5)
        if filled:
            fp = ap(t, 48.38, 0.6)
            for k in range(3):
                bx = px - 60 + k * 42
                cv.rect([bx, pan_y - 10 - 46 * fp, bx + 36, pan_y - 10 + 30], fill=col(YEL, 0.85 * fp), r=4)
            cv.rect([px - 39, pan_y - 10 - 46 * fp - 40 * fp, px + 15, pan_y - 10 - 46 * fp - 2], fill=col(YEL, 0.85 * fp), r=4)
        else:
            ep = ap(t, 51.4, 0.5)
            if ep > 0:
                cv.text((px, pan_y - 20), "0", "mono:ExtraBold", 44, col(PINK, ep), anchor="mb")
        cv.text((px, pan_y + 120), lab[0], "Black", 28, col(c, p), anchor="mm")
        cv.text((px, pan_y + 154), lab[1], "Black", 28, col(c, p), anchor="mm")


def sc_c4(cv, t):
    yb = contradiction_frame(cv, t, 4, 54.62, 55.32, NEQ[4], "Quiere que la familia de ella lo acepte.",
                             "Intenta ganarse al suegro intimidándolo.")
    base = yb + 50
    p = ap(t, 56.4, 0.5)
    if p <= 0:
        return
    x0, x1 = 80, 920
    cv.text((x0, base), "APROBACIÓN DEL SUEGRO", "mono:Bold", 30, col(WHITE, p))
    pct = 50 * (1 - eio((t - 58.86) / 1.8))
    drop = clamp((t - 58.86) / 1.8)
    c = mix(YEL, PINK, drop) if t > 58.86 else YEL
    by = base + 60
    cv.rect([x0, by, x1, by + 56], fill=(255, 255, 255, int(18 * p)), outline=col(GRAY, 0.5 * p), w=2, r=8)
    fw = (x1 - x0 - 8) * pct / 100 * p
    if fw > 2:
        cv.rect([x0 + 4, by + 4, x0 + 4 + fw, by + 52], fill=col(c, p), r=6)
    for k in range(5):
        x = x0 + (x1 - x0) * k / 4
        cv.line([(x, by + 66), (x, by + 80)], col(GRAY, 0.6 * p), 2)
        cv.text((x, by + 90), "%d%%" % (k * 25), "mono:Medium", 20, col(GRAY, 0.8 * p), anchor="ma")
    cv.text((x0, by + 140), "%d%%" % round(pct), "mono:ExtraBold", 110, col(c, p))
    if t > 58.86:
        arr = ap(t, 58.86, 0.5)
        ax = x0 + 360
        arrow(cv, (ax, by + 150), (ax, by + 250), arr, col(PINK, arr), 7, 24)
    q = ap(t, 63.7, 0.5)
    if q > 0:
        cv.rect([x0 + 430, by + 168, x1, by + 236], outline=col(PINK, q), w=3, r=8)
        cv.text(((x0 + 430 + x1) / 2, by + 202), "SIN APROBACIÓN", "Black", 34, col(PINK, q), anchor="mm")


def sc_c5(cv, t):
    yb = contradiction_frame(cv, t, 5, 65.7, 66.5, NEQ[5], "Las amigas de ella hablan mal de él.",
                             "Lo que él mismo cuenta en la canción les da la razón.")
    base = yb + 36
    p = ap(t, 70.6, 0.5)
    if p <= 0:
        return
    x0, x1 = 70, 940
    y1 = min(base + 400, 1530)
    cv.rect([x0, base, x1, y1], fill=(28, 18, 40, int(230 * p)), outline=col(GRAY, 0.4 * p), w=2, r=14)
    cv.text((x0 + 36, base + 24), "RESUMEN", "anton", 50, col(WHITE, p))
    cv.text((x1 - 36, base + 40), "EXP. 024 · 4 PUNTOS", "mono:Medium", 20, col(GRAY, p), anchor="ra")
    lines = [("01", "Niega la etiqueta, pero la usa."), ("02", "Su amor no se compra, pero paga."),
             ("03", "Pide lealtad, no da explicaciones."), ("04", "Busca aceptación intimidando.")]
    for i, (n, s) in enumerate(lines):
        ts = 71.1 + i * 0.85
        q = ap(t, ts, 0.4)
        if q <= 0:
            continue
        y = base + 110 + i * 64
        cv.text((x0 + 36, y), n, "mono:ExtraBold", 30, col(PINK, q))
        nch = int(len(s) * clamp((t - ts) / 0.55))
        cv.text((x0 + 100, y - 2), s[:nch], "SemiBold", 32, col(WHITE, q))
        partial_line(cv, (x0 + 36, y + 50), (x1 - 36, y + 50), q, col(GRAY, 0.2), 2)


def sc_studies(cv, t):
    p = ap(t, 75.66, 0.5)
    cv.text((70 - 30 * (1 - p), 400), "LO QUE DICEN", "anton", 64, col(WHITE, p))
    cv.text((70 - 30 * (1 - p) + cv.tw("LO QUE DICEN ", "anton", 64), 400), "LOS ESTUDIOS", "anton", 64, col(YEL, p))
    partial_line(cv, (70, 488), (940, 488), ap(t, 75.8, 0.8), col(GRAY, 0.35), 2)
    # APA card
    q = ap(t, 77.22, 0.55)
    if q > 0:
        x0, y0, x1, y1 = 70 + 40 * (1 - q), 510, 940 + 40 * (1 - q), 910
        cv.rect([x0, y0, x1, y1], fill=(28, 18, 40, int(235 * q)), outline=col(YEL, 0.3 * q), w=2, r=14)
        cv.line([(x0, y0 + 14), (x0, y1 - 14)], col(YEL, q), 6)
        cv.rect([x0 + 28, y0 + 22, x0 + 28 + cv.tw("ESTUDIO", "Black", 24) + 32, y0 + 60], fill=col(YEL, q), r=6)
        cv.text((x0 + 44, y0 + 41), "ESTUDIO", "Black", 24, col(DARK, q), anchor="lm")
        cv.text((x0 + 28 + cv.tw("ESTUDIO", "Black", 24) + 50, y0 + 41), "·  Asociación Americana de Psicología",
                "Bold", 27, col(WHITE, q), anchor="lm")
        sl = ap(t, 80.98, 0.5)
        if sl > 0:
            cv.text((x0 + 36, y0 + 84), "CANCIONES CON LETRAS VIOLENTAS", "mono:Bold", 24, col(GRAY, sl))
            arrow(cv, (x0 + 36 + cv.tw("CANCIONES CON LETRAS VIOLENTAS", "mono:Bold", 24) + 16, y0 + 98),
                  (x1 - 40, y0 + 98), ap(t, 82.58, 0.6), col(GRAY, 0.8 * sl), 3, 12)
        rows = [(83.36, "PENSAMIENTOS AGRESIVOS"), (84.76, "HOSTILIDAD")]
        for i, (ts, lab) in enumerate(rows):
            r = ap(t, ts, 0.5)
            if r <= 0:
                continue
            y = y0 + 128 + i * 80
            ax = x0 + 64
            bob = math.sin(t * 2.4 + i) * 3
            arrow(cv, (ax, y + 62 + bob), (ax, y + 6 + bob), r, col(YEL, 1), 7, 20)
            cv.text((ax + 50, y + 10), lab, "Black", 42, col(WHITE, r))
            cv.text((x1 - 36, y + 34), "+", "mono:ExtraBold", 44, col(YEL, r), anchor="rm")
        b = ap(t, 85.5, 0.5)
        if b > 0:
            cv.rect([x0 + 36, y0 + 296, x0 + 36 + cv.tw("INCLUSO CUANDO LA CANCIÓN ES EN BROMA", "Bold", 26) + 40, y0 + 340],
                    outline=col(YEL, b), w=2, r=22)
            cv.text((x0 + 56, y0 + 318), "INCLUSO CUANDO LA CANCIÓN ES EN BROMA", "Bold", 26, col(YEL, b), anchor="lm")
        cv.text((x1 - 30, y1 - 22), "Anderson, Carnagey y Eubanks · 2003", "mono:Medium", 18, col(GRAY, 0.8 * q),
                anchor="rb")
    # Pittsburgh card
    q = ap(t, 87.9, 0.55)
    if q > 0:
        x0, y0, x1, y1 = 70 + 40 * (1 - q), 935, 940 + 40 * (1 - q), 1525
        cv.rect([x0, y0, x1, y1], fill=(28, 18, 40, int(235 * q)), outline=col(PINK, 0.3 * q), w=2, r=14)
        cv.line([(x0, y0 + 14), (x0, y1 - 14)], col(PINK, q), 6)
        cv.rect([x0 + 28, y0 + 22, x0 + 28 + cv.tw("ESTUDIO", "Black", 24) + 32, y0 + 60], fill=col(PINK, q), r=6)
        cv.text((x0 + 44, y0 + 41), "ESTUDIO", "Black", 24, col(DARK, q), anchor="lm")
        cv.text((x0 + 28 + cv.tw("ESTUDIO", "Black", 24) + 50, y0 + 41), "·  Universidad de Pittsburgh", "Bold", 27,
                col(WHITE, q), anchor="lm")
        lit_times = [90.18 + k * 0.11 for k in range(7)]
        for k in range(10):
            nx = x0 + 90 + k * 77
            ny = y0 + 145
            lp = ap(t, lit_times[k], 0.3) if k < 7 else 0
            c = mix(GRAY, PINK, lp)
            ic_note(cv, nx, ny, 72, col(c, q * (0.5 + 0.5 * lp) if lp else 0.55 * q), 4,
                    fill=col(PINK, 0.85 * lp) if lp > 0 else None)
        cnt = 7 * eio((t - 90.18) / 0.9)
        cv.text((x0 + 40, y0 + 230), "+%d" % int(round(cnt)) if t > 90.0 else "+0", "mono:ExtraBold", 110,
                col(PINK, q))
        cv.text((x0 + 230, y0 + 250), "DE CADA 10", "anton", 64, col(WHITE, q))
        r = ap(t, 92.04, 0.5)
        cv.text((x0 + 40, y0 + 380), "canciones de rap hablan de vicios", "SemiBold", 34, col(GRAY, r))
        r1 = ap(t, 94.04, 0.5)
        if r1 > 0:
            cv.text((x0 + 40, y0 + 440), "MUESTRAN LO BONITO", "Black", 32, col(YEL, r1))
            cv.text((x1 - 36, y0 + 444), "CASI SIEMPRE", "mono:ExtraBold", 26, col(YEL, r1), anchor="ra")
        r2 = ap(t, 95.74, 0.5)
        if r2 > 0:
            cv.text((x0 + 40, y0 + 490), "MUESTRAN CONSECUENCIAS", "Black", 32, col(GRAY, r2))
            cv.text((x1 - 36, y0 + 494), "CASI NUNCA", "mono:ExtraBold", 26, col(PINK, r2), anchor="ra")
        cv.text((x1 - 30, y1 - 14), "Primack et al. · 2008", "mono:Medium", 18, col(GRAY, 0.8 * q), anchor="rb")


def glow_icon(cv, fn, cx, cy, s, c, a, *extra):
    fn(cv, cx, cy, s, col(c, 0.10 * a), 18, *extra)
    fn(cv, cx, cy, s, col(c, 0.18 * a), 10, *extra)
    fn(cv, cx, cy, s, col(c, a), 5, *extra)


def sc_contrast(cv, t):
    p = ap(t, 97.1, 0.5)
    # top panel
    cv.rect([70, 400, 940, 935], fill=(255, 214, 10, int(14 * p)), outline=col(YEL, 0.35 * p), w=2, r=16)
    cv.text((100, 430), "LO QUE TE ENSEÑA", "mono:ExtraBold", 30, col(YEL, p))
    tops = [(220, ic_car, "CARRO", 98.44), (505, ic_chain, "PRENDAS", 99.2), (790, ic_crown, "PODER", 99.94)]
    for cx, fn, lab, ts in tops:
        q = ap(t, ts - 0.1, 0.5)
        if q <= 0:
            continue
        cy = 680 - 20 * (1 - q) + math.sin(t * 1.5 + cx) * 4
        glow_icon(cv, fn, cx, cy, 180, YEL, q)
        cv.text((cx, 850), lab, "Black", 34, col(YEL, q), anchor="mm")
    # bottom panel
    p2 = ap(t, 100.5, 0.6)
    cv.rect([70, 975, 940, 1510], fill=(255, 255, 255, int(6 * p2)), outline=col(GRAY, 0.35 * p2), w=2, r=16)
    cv.text((100, 1005), "LO QUE NO TE ENSEÑA", "mono:ExtraBold", 30, col(GRAY, p2))
    dim = (120, 116, 128)
    q = ap(t, 101.98, 0.5)
    if q > 0:
        ic_bars(cv, 220, 1250, 200, col(dim, q), 5, close=eio((t - 101.98) / 1.0))
        cv.text((220, 1430), "CÁRCEL", "Black", 34, col(GRAY, q), anchor="mm")
    q = ap(t, 102.76, 0.5)
    if q > 0:
        ic_candle(cv, 505, 1250, 220, col(dim, q), 5, t, flame=(170, 150, 120))
        cv.text((505, 1430), "VELORIOS", "Black", 34, col(GRAY, q), anchor="mm")
    q = ap(t, 103.88, 0.6)
    if q > 0:
        ic_mother(cv, 790, 1250, 230, col(dim, q), 5)
        cv.text((790, 1430), "LA MADRE", "Black", 34, col(GRAY, q), anchor="mm")


def sc_ask(cv, t):
    p = ap(t, 104.86, 0.5)
    cv.text((505, 470 + 15 * (1 - p)), "TÚ DECIDES", "anton", 130, col(YEL, p), anchor="mm")
    q = ap(t, 105.78, 0.5)
    lines = ["¿Estas canciones influyen", "en los jóvenes…", "o es solo música?"]
    for i, ln in enumerate(lines):
        r = ap(t, 105.78 + i * 0.5 + (0.6 if i == 2 else 0), 0.45)
        cv.text((505, 640 + i * 66), ln, "Bold", 50, col(WHITE, r), anchor="mm")
    for k, (ts, lab, c, y) in enumerate(((106.68, "SÍ INFLUYEN", PINK, 900), (108.36, "ES SOLO MÚSICA", YEL, 1040))):
        r = ap(t, ts, 0.5)
        if r <= 0:
            continue
        x0, x1 = 170 + 20 * (1 - r), 840 + 20 * (1 - r)
        cv.rect([x0, y, x1, y + 108], fill=col(c, 0.14 * r), outline=col(c, r), w=4, r=54)
        cv.circle(x0 + 62, y + 54, 20, outline=col(c, r), w=4)
        cv.text(((x0 + x1) / 2 + 24, y + 56), lab, "Black", 46, col(c, r), anchor="mm")
        # soft glint
        gx = x0 + ((t - ts) * 260) % 1400 - 200
        if x0 + 20 < gx < x1 - 20:
            cv.line([(gx, y + 14), (gx - 30, y + 94)], col(WHITE, 0.07 * r), 24)
    r = ap(t, 109.24, 0.5)
    if r > 0:
        ic_bubble(cv, 505, 1260, 150, col(WHITE, r), 5, t)
        cv.text((505, 1375), "TE LEO EN LOS COMENTARIOS", "mono:ExtraBold", 28, col(GRAY, r), anchor="mm")
        b = math.sin(t * 3.2) * 10
        arrow(cv, (505, 1420 + b), (505, 1500 + b), r, col(YEL, r), 6, 22)


def sc_close(cv, t):
    t0 = 110.6
    cx, cy = 505, 680
    pb = ap(t, t0, 0.7)
    # soft halo
    for k, rad in enumerate((260, 210, 170)):
        cv.circle(cx, cy, rad, fill=(170, 90, 255, int(10 * pb)))
    draw_logo(cv, cx, cy, 340, t, p_ball=pb, p_ring=eio((t - 110.9) / 0.7), p_handle=ap(t, 111.4, 0.4),
              p_note=ap(t, 110.8, 0.5))
    q = ap(t, 111.3, 0.6)
    if q > 0:
        txt = "LOGICANCIÓN"
        cv.text((cx - 30 * (1 - q) , 1030), txt, "anton", 128, col(WHITE, q), anchor="mm")
    lema = "Hay canciones que se bailan… pero no se piensan."
    if t > 112.26:
        nch = int(len(lema) * clamp((t - 112.26) / 2.3))
        lines = ["Hay canciones que se bailan…", "pero no se piensan."]
        done = 0
        for i, ln in enumerate(lines):
            k = max(0, min(len(ln), nch - done))
            cv.text((cx - cv.tw(ln, "Medium", 40) / 2, 1125 + i * 54), ln[:k], "Medium", 40,
                    col(YEL if i == 1 else GRAY, 1))
            done += len(ln) + 1
    r = ap(t, 112.7, 0.6)
    if r > 0:
        cv.text((cx, 1300 + 15 * (1 - r)), "@logicancion", "Black", 76, col(WHITE, r), anchor="mm")
    r = ap(t, 113.1, 0.6)
    if r > 0:
        sc = 0.96 + 0.04 * r + 0.012 * math.sin((t - 113.1) * 3)
        bw, bh = 330 * sc, 96 * sc
        y = 1405
        cv.rect([cx - bw / 2, y, cx + bw / 2, y + bh], fill=col(YEL, r), r=bh / 2)
        cv.text((cx, y + bh / 2 + 2), "SÍGUEME", "Black", 44 * sc, col(DARK, r), anchor="mm")
        gx = cx - bw / 2 + ((t - 113.2) * 300) % (bw + 300) - 100
        if cx - bw / 2 + 20 < gx < cx + bw / 2 - 20:
            cv.line([(gx, y + 10), (gx - 26, y + bh - 10)], col(WHITE, 0.35 * r), 16)


SCENE_FN = {"hook": sc_hook, "ficha": sc_ficha, "c1": sc_c1, "c2": sc_c2, "c3": sc_c3, "c4": sc_c4, "c5": sc_c5,
            "studies": sc_studies, "contrast": sc_contrast, "ask": sc_ask, "close": sc_close}

# --------------------------------------------------------------------------- background / post
_BG2 = None
_VIG = None
_GRAIN = None
_LOGO_SMALL = None


def init_static():
    global _BG2, _VIG, _GRAIN, _LOGO_SMALL
    Wb, Hb = W * S, H * S
    yy, xx = np.mgrid[0:Hb:4, 0:Wb:4].astype(np.float32)
    base = np.zeros((Hb // 4, Wb // 4, 3), np.float32) + np.array(BG, np.float32)
    for (gx, gy, rad, strength) in ((0.3, 0.32, 0.55, 46), (0.78, 0.72, 0.5, 34), (0.5, 0.05, 0.4, 18)):
        d = ((xx - gx * Wb) ** 2 + (yy - gy * Hb) ** 2) / (rad * Wb) ** 2
        g = np.exp(-d * 2.2)[..., None]
        base += g * np.array([strength * 0.75, strength * 0.25, strength], np.float32)
    small = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    _BG2 = small.resize((Wb, Hb), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    _VIG = np.clip(1.0 - 0.55 * np.clip(d - 0.45, 0, 1) ** 1.4, 0.35, 1)[..., None].astype(np.float32)
    rng = np.random.default_rng(7)
    _GRAIN = [rng.normal(0, 6.5, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    # small logo
    L = Image.new("RGBA", (160 * 2, 160 * 2), (0, 0, 0, 0))
    lc = Cv(L, 2)
    draw_logo(lc, 66, 66, 92, 0.0)
    _LOGO_SMALL = L


def camera_box(t, scene_t0):
    z = 1.05 + 0.015 * math.sin(2 * math.pi * t / 13.0) + 0.012 * clamp((t - scene_t0) / 12.0)
    px = 16 * math.sin(t / 6.5)
    py = 12 * math.cos(t / 8.3)
    bw, bh = W * S / z, H * S / z
    cx, cy = W * S / 2 + px * S, H * S / 2 + py * S
    cx = min(max(cx, bw / 2), W * S - bw / 2)
    cy = min(max(cy, bh / 2), H * S - bh / 2)
    return (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)


def render_scene(idx, t):
    st, en, name = SCENES[idx]
    img = _BG2.copy()
    cv = Cv(img)
    SCENE_FN[name](cv, t)
    box = camera_box(t, st)
    return img.resize((W, H), Image.LANCZOS, box=box)


def scene_index(t):
    for i, (st, en, _) in enumerate(SCENES):
        if st <= t < en:
            return i
    return len(SCENES) - 1


def content(t):
    i = scene_index(t)
    st = SCENES[i][0]
    # transition at start of scene i (wipe from previous)
    if i > 0 and t < st + TR / 2:
        b = st
        p = (t - (b - TR / 2)) / TR
        return wipe(render_scene(i - 1, t), render_scene(i, t), p)
    if i + 1 < len(SCENES) and t >= SCENES[i][1] - TR / 2:
        b = SCENES[i][1]
        p = (t - (b - TR / 2)) / TR
        return wipe(render_scene(i, t), render_scene(i + 1, t), p)
    return render_scene(i, t)


_XX = None


def wipe(a, b, p):
    global _XX
    p = eio(p)
    if _XX is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        _XX = x + y * 0.28  # slight diagonal
    edge = lerp(-260, W + H * 0.28 + 260, p)
    feather = 220.0
    m = np.clip((edge - _XX) / feather + 0.5, 0, 1)
    A = np.asarray(a, np.float32)
    B = np.asarray(b, np.float32)
    out = A * (1 - m[..., None]) + B * m[..., None]
    # thin soft yellow sheen at the edge
    band = np.exp(-((_XX - edge) / 40.0) ** 2) * 0.10
    out += band[..., None] * np.array(YEL, np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# --------------------------------------------------------------------------- HUD (1x)
def draw_hud(img, t, fi):
    cv = Cv(img, 1)
    # progress bar
    cv.rect([0, 0, W, 8], fill=(255, 255, 255, 22))
    cv.rect([0, 0, W * clamp(t / DUR), 8], fill=YEL + (255,))
    # counter
    if COUNTER_ON <= t < 110.55 + 0.3:
        a = ap(t, COUNTER_ON, 0.5) * (1 - ap(t, 110.55, 0.3))
        n = sum(1 for k, v in NEQ.items() if t >= v)
        last = max([v for v in NEQ.values() if t >= v], default=-10)
        roll = eo((t - last) / 0.45)
        c = PINK if n == 5 else YEL
        x1 = 1040
        cv.text((x1, 34), "CONTRADICCIONES", "mono:Bold", 22, col(GRAY, a), anchor="ra")
        bx0 = x1 - 128
        cv.rect([bx0, 64, x1, 120], fill=(20, 12, 30, int(200 * a)), outline=col(c, 0.6 * a), w=2, r=8)
        cv.text((x1 - 16, 92), "/5", "mono:ExtraBold", 36, col(GRAY, a), anchor="rm")
        dx = x1 - 72
        if roll < 1 and n > 0:
            cv.text((dx, 92 - 30 * roll), str(n - 1), "mono:ExtraBold", 44, col(WHITE, a * (1 - roll)), anchor="rm")
            cv.text((dx, 92 + 30 * (1 - roll)), str(n), "mono:ExtraBold", 44, col(c, a * roll), anchor="rm")
        else:
            cv.text((dx, 92), str(n), "mono:ExtraBold", 44, col(c if n else WHITE, a), anchor="rm")
    # subtitles
    for st, en, words in CHUNKS:
        if st <= t < en:
            draw_sub(cv, t, words, st, en)
            break
    # small logo bottom-left
    L = _LOGO_SMALL.resize((80, 80), Image.LANCZOS)
    img.paste(L, (42, 1716), L)
    cv.text((128, 1756), "@logicancion", "SemiBold", 28, (255, 255, 255, 235), anchor="lm")


def draw_sub(cv, t, words, st, en):
    size = 62
    kind = "Black"
    maxw = 900
    # layout lines
    lines, cur, curw = [], [], 0
    space = cv.tw(" ", kind, size)
    for w in words:
        ww = cv.tw(w[0], kind, size)
        if cur and curw + space + ww > maxw:
            lines.append((cur, curw))
            cur, curw = [], 0
        curw = curw + (space if cur else 0) + ww
        cur.append(w)
    if cur:
        lines.append((cur, curw))
    fade = clamp((en - t) / 0.12)
    y = 168
    for ln, lw in lines:
        x = W / 2 - lw / 2
        for w, ws, we in ln:
            ww = cv.tw(w, kind, size)
            a = clamp((t - ws + 0.06) / 0.1) * fade
            if a > 0:
                key = norm(w) in KEYS
                c = YEL if key else WHITE
                lift = 6 * (1 - clamp((t - ws + 0.06) / 0.14))
                cv.text((x, y + lift), w, kind, size, col(c, a), stroke=7, stroke_fill=(8, 4, 14, int(235 * a)))
            x += ww + space
        y += 80


def post(img, fi):
    a = np.asarray(img, np.float32)
    a *= _VIG
    g = _GRAIN[fi % len(_GRAIN)]
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)
    a += g[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def frame(fi):
    if _BG2 is None:
        init_static()
    t = fi / FPS
    img = content(t)
    img = post(img, fi)
    draw_hud(img, t, fi)
    return img


def render_frame_bytes(fi):
    return frame(fi).tobytes()


# --------------------------------------------------------------------------- sound
def build_audio(out_wav):
    sr = 48000
    raw = os.path.join(WORK, "voz48.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", AUDIO, "-ar", str(sr), "-ac", "1", raw], check=True)
    wf = wave.open(raw)
    v = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    n = max(len(v), int(DUR * sr) + sr // 10)
    fx = np.zeros(n, np.float32)
    rng = np.random.default_rng(3)
    # whoosh: band-limited noise sweep, very soft
    for st, en, name in SCENES[1:]:
        t0 = st - TR / 2 - 0.05
        L = int(0.7 * sr)
        noise = rng.normal(0, 1, L).astype(np.float32)
        # simple one-pole low-pass with sweeping cutoff
        out = np.zeros(L, np.float32)
        y = 0.0
        for k in range(L):
            fc = 300 + 2200 * math.sin(math.pi * k / L)
            al = 1 - math.exp(-2 * math.pi * fc / sr)
            y += al * (noise[k] - y)
            out[k] = y
        envl = np.sin(np.linspace(0, math.pi, L)) ** 2
        out = out * envl
        out = out / (np.abs(out).max() + 1e-6) * 0.035
        i0 = int(t0 * sr)
        fx[i0:i0 + L] += out[: max(0, min(L, n - i0))]
    # soft low thump at each "≠"
    for v_t in NEQ.values():
        L = int(0.6 * sr)
        tt = np.arange(L) / sr
        f = 62 * np.exp(-tt * 3) + 40
        ph = 2 * np.pi * np.cumsum(f) / sr
        th = np.sin(ph) * np.exp(-tt * 7) * (1 - np.exp(-tt * 200))
        i0 = int((v_t + 0.35) * sr)
        fx[i0:i0 + L] += (th * 0.16).astype(np.float32)[: max(0, min(L, n - i0))]
    mixd = fx.copy()
    mixd[: len(v)] += v
    peak = np.abs(mixd).max()
    if peak > 0.98:
        mixd *= 0.98 / peak
    out = (mixd * 32767).astype(np.int16)
    w = wave.open(out_wav, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(out.tobytes())
    w.close()


def main():
    from multiprocessing import Pool
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "logicancion_bichote.mp4")
    f0 = int(os.environ.get("F0", 0))
    f1 = int(os.environ.get("F1", NF))
    vid = os.path.join(WORK, "video_only.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                           "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf",
                           "18", "-profile:v", "high", "-pix_fmt", "yuv420p", "-tune", "film", vid],
                          stdin=subprocess.PIPE)
    with Pool(int(os.environ.get("PROCS", os.cpu_count()))) as pool:
        for k, b in enumerate(pool.imap(render_frame_bytes, range(f0, f1), chunksize=4)):
            ff.stdin.write(b)
            if k % 240 == 0:
                print("frame", f0 + k, "/", f1, flush=True)
    ff.stdin.close()
    ff.wait()
    aw = os.path.join(WORK, "mix.wav")
    build_audio(aw)
    ss = f0 / FPS
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-ss", str(ss), "-i", aw, "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    print("done", out)


if __name__ == "__main__":
    main()
