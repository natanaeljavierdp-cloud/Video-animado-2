# Dinero Sin Filtro - "Las pruebas gratis" - render 2D (Pillow + numpy)
import json, math, os, random, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 24
AUDIO_LEN = 53.24
TOTAL = 53.9

GREEN = (31, 163, 91); GREEN_HI = (60, 230, 130); RED = (217, 59, 48); RED_HI = (255, 80, 64)
BLACK = (17, 17, 17); GRAY = (138, 138, 138); BONE = (247, 245, 240); DARK = (14, 15, 14); WHITE = (255, 255, 255)

FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc:
        path = {"black": FD + "Inter-Black.otf", "xb": FD + "Inter-ExtraBold.otf", "bold": FD + "Inter-Bold.otf",
                "semi": FD + "Inter-SemiBold.otf",
                "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"}[name]
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------------- words / timing ----------------
WORDS = [w for w in json.load(open(os.path.join(HERE, "words.json")))["words"]
         if w["type"] == "word" and not w["text"].startswith("[")]
def norm(s):
    return "".join(c for c in s.lower() if c.isalnum())
def at(word, n=1, end=False):
    c = 0
    for w in WORDS:
        if norm(w["text"]) == norm(word):
            c += 1
            if c == n:
                return w["end"] if end else w["start"]
    raise KeyError(word)

T = dict(
    strike=at("gratis", 2), apuestan=at("están"), ganan=at("ganan"),
    fijate=at("fíjate"), piden=at("piden"), tarjeta=at("tarjeta"), porque_q=at("por", 2),
    negocio=at("negocio"), dias7=at("7", 2), dia=at("día"), d8=at("8"),
    inscribes=at("te", 6) if False else at("inscribes"), domingo=at("domingo"), usas=at("usas"), veces1=at("veces"),
    olvida=at("olvida"), app=at("app"), avisa=at("avisa"), cobro=at("cobro"), d15=at("15"), mes=at("mes"),
    seis=at("seis"), d90=at("90"), por_algo=at("por", 3), y_mas=at("hay"), inscribirte=at("inscribirte"),
    clic=at("clic"), cancelar2=at("cancelar", 2), laberinto=at("laberinto"), casualidad=at("no", 4),
    truco=at("truco"), mismo=at("mismo"), cancelala=at("cancélala"), mayoria=at("mayoría"),
    si_no=at("si"), alarma=at("alarma"), antes=at("antes"), cuantas=at("cuántas"), leo=at("leo"),
    sigueme=at("sígueme"), porque_fin=at("porque", 2),
)
# scene boundaries
B = [0.0, T["apuestan"] - 0.05, T["fijate"] - 0.05, T["porque_q"] - 0.05 + 0.35, at("inscribes") - 0.1,
     T["seis"] - 0.15, T["y_mas"] - 0.1, T["truco"] - 0.2, T["cuantas"] - 0.1, T["sigueme"] - 0.1, TOTAL]
# B indexes: 0 hook,1 apuesta,2 form,3 calendar,4 phone,5 cifra,6 maze,7 consejo,8 pregunta,9 cierre
LIGHT_SCENES = {7}

# ---------------- helpers ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d) if d > 0 else float(t >= a)
def eo(x): return 1 - (1 - x) ** 3
def eob(x):  # ease out back
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x
def lc(c1, c2, x): return tuple(int(lerp(a, b, x)) for a, b in zip(c1, c2))

def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=int(width))

def tsize(text, font):
    b = font.getbbox(text)
    return b[2] - b[0], b[3] - b[1]

def glow_layer(img, draw_fn, box, radius=18, strength=2):
    """draw_fn(draw, ox, oy) draws on a local layer; layer blurred and composited twice (glow) + once sharp"""
    x0, y0, x1, y1 = [int(v) for v in box]
    pad = radius * 3
    lw, lh = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    lay = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay), pad - x0, pad - y0)
    g = lay.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength):
        img.alpha_composite(g, (x0 - pad, y0 - pad))
    img.alpha_composite(lay, (x0 - pad, y0 - pad))

def text_c(d, cx, cy, text, font, fill, stroke=0, sfill=None):
    d.text((cx, cy), text, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sfill)

def glow_text(img, cx, cy, text, font, fill, glow=None, radius=16, strength=2, alpha=255):
    w, h = tsize(text, font)
    glow = glow or fill
    def fn(d, ox, oy):
        d.text((cx + ox, cy + oy), text, font=font, fill=fill + (alpha,), anchor="mm")
    glow_layer(img, fn, (cx - w / 2 - 10, cy - h / 2 - 20, cx + w / 2 + 10, cy + h / 2 + 20), radius, strength)

def paste_scaled(img, lay, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01: return
    w, h = lay.size
    nw, nh = max(1, int(w * s)), max(1, int(h * s))
    l2 = lay.resize((nw, nh), Image.BICUBIC) if (nw, nh) != (w, h) else lay
    if alpha < 1:
        a = l2.getchannel("A").point(lambda v: int(v * alpha)); l2 = l2.copy(); l2.putalpha(a)
    img.alpha_composite(l2, (int(cx - nw / 2), int(cy - nh / 2))) if 0 <= int(cx - nw / 2) and 0 <= int(cy - nh / 2) and int(cx - nw / 2) + nw <= img.size[0] and int(cy - nh / 2) + nh <= img.size[1] else _safe_paste(img, l2, int(cx - nw / 2), int(cy - nh / 2))

def _safe_paste(img, lay, x, y):
    tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tmp.paste(lay, (x, y), lay); img.alpha_composite(tmp)

def stamp(img, cx, cy, text, t0, t, size=86, angle=-8, color=RED):
    p = prog(t, t0, 0.22)
    if p <= 0: return
    s = lerp(2.2, 1.0, eo(p))
    f = F("black", size)
    tw, th = tsize(text, f)
    lw, lh = tw + 90, th + 80
    lay = Image.new("RGBA", (lw + 80, lh + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rrect(d, (40, 40, 40 + lw, 40 + lh), 18, outline=color + (255,), width=12)
    rrect(d, (56, 56, 24 + lw, 24 + lh), 10, outline=color + (200,), width=4)
    d.text((40 + lw / 2, 40 + lh / 2), text, font=f, fill=color + (255,), anchor="mm")
    # rough stamp texture
    rnd = random.Random(hash(text) & 0xffff)
    for _ in range(140):
        x, y = rnd.randint(40, 40 + lw), rnd.randint(40, 40 + lh)
        d.ellipse([x, y, x + rnd.randint(2, 6), y + rnd.randint(2, 6)], fill=(0, 0, 0, 0))
    g = lay.filter(ImageFilter.GaussianBlur(14))
    comp = Image.new("RGBA", lay.size, (0, 0, 0, 0)); comp.alpha_composite(g); comp.alpha_composite(lay)
    comp = comp.rotate(angle, resample=Image.BICUBIC, expand=True)
    paste_scaled(img, comp, cx, cy, s, alpha=min(1, p * 2))

# ---------------- precomputed layers ----------------
rng = np.random.default_rng(7)
PAD = 70
def make_bg(light):
    w, h = W + 2 * PAD, H + 2 * PAD
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if light:
        base = np.array(BONE, np.float32)
        img = np.ones((h, w, 3), np.float32) * base
        r = np.sqrt(((xx - w * 0.5) / w) ** 2 + ((yy - h * 0.35) / h) ** 2)
        img *= (1.0 - 0.06 * np.clip(r * 1.6, 0, 1))[..., None]
        # subtle grid
        grid = ((xx % 90 < 2) | (yy % 90 < 2)).astype(np.float32)
        img -= grid[..., None] * 9
    else:
        img = np.ones((h, w, 3), np.float32) * np.array(DARK, np.float32)
        r = np.sqrt(((xx - w * 0.5) / w) ** 2 + ((yy - h * 0.42) / (h * 0.8)) ** 2)
        glow = np.exp(-(r ** 2) / 0.09)
        img += glow[..., None] * np.array([10, 52, 28], np.float32)
        grid = ((xx % 90 < 2) | (yy % 90 < 2)).astype(np.float32) * (0.4 + 0.6 * glow)
        img += grid[..., None] * np.array([6, 22, 12], np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    # bokeh (depth of field)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rr = random.Random(3 if light else 5)
    for _ in range(26):
        x, y, s = rr.randint(0, w), rr.randint(0, h), rr.randint(30, 120)
        col = (GREEN if rr.random() < 0.7 else (200, 200, 200)) + ((26 if light else 40),)
        d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    lay = lay.filter(ImageFilter.GaussianBlur(18))
    im.alpha_composite(lay)
    return im
BG_DARK = make_bg(False)
BG_LIGHT = make_bg(True)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIGN_D = np.clip(1.0 - 0.75 * np.clip(_r - 0.35, 0, 1) ** 1.4, 0, 1)[..., None].astype(np.float32)
VIGN_L = np.clip(1.0 - 0.35 * np.clip(_r - 0.45, 0, 1) ** 1.4, 0, 1)[..., None].astype(np.float32)
GRAIN = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
GRAIN = [np.kron(g, np.ones((2, 2), np.float32))[..., None] for g in GRAIN]
# light beam (diagonal)
_beam = np.clip(1 - np.abs((xx - W * 0.25) * 0.8 + (yy - H * 0.1) * -0.45) / 260, 0, 1) ** 2
_beam *= np.clip(1 - yy / (H * 1.1), 0, 1)
BEAM = (_beam[..., None] * np.array([40, 90, 55], np.float32)).astype(np.float32)
del _beam
def leak(t):
    cx = W * (0.5 + 0.55 * math.sin(t * 0.31 + 1.2)); cy = H * (0.5 + 0.45 * math.cos(t * 0.23))
    small = np.exp(-(((xx[::8, ::8] - cx) / 520) ** 2 + ((yy[::8, ::8] - cy) / 700) ** 2))
    a = 0.5 + 0.5 * math.sin(t * 0.9)
    up = np.kron(small, np.ones((8, 8), np.float32))[:H, :W]
    return up[..., None] * np.array([20, 70, 38], np.float32) * (0.35 + 0.65 * a)

LOGO = Image.open(os.path.join(ROOT, "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_S = LOGO.resize((120, 120), Image.LANCZOS)
# thin light ring so the black logo reads on dark backgrounds
_ring = Image.new("RGBA", (132, 132), (0, 0, 0, 0)); ImageDraw.Draw(_ring).ellipse([2, 4, 126, 128], outline=(255, 255, 255, 70), width=3)

# dust particles (foreground parallax)
DUST = [(random.random() * W, random.random() * H, random.uniform(1.5, 4.5), random.uniform(0.2, 1.0)) for _ in range(70)]

# ---------------- subtitles ----------------
RED_W = {"CANCELAR", "OLVIDE", "OLVIDA", "TARJETA", "NEGOCIO", "8", "COBRO", "15", "DÓLARES", "90", "LABERINTO",
         "CASUALIDAD", "COBROS", "GANAN", "GRATIS", "APOSTANDO"}
GREEN_W = {"CANCÉLALA", "ALARMA", "TRUCO", "SENCILLO", "COMENTARIOS", "DINERO", "SIN", "FILTRO", "ENTIENDES", "7",
           "MISMO", "CUÁNTAS", "CLIC", "INSCRIBIRTE"}
def disp(txt):
    s = txt.upper().replace("'", "")
    while s and s[-1] in ",.:" and not s.endswith("..."):
        s = s[:-1]
    return s
def build_chunks():
    FUNC = {"a","y","el","la","en","un","que","se","te","lo","los","tu","por","para","de","no","sea","una","han","ya","es","pero","hay","si","pon","está","están"}
    chunks, cur = [], []
    for i, w in enumerate(WORDS):
        cur.append(i)
        t = w["text"]
        if t[-1] in ".,:?" or t.endswith("..."):
            brk = True
        elif len(cur) >= 4:
            brk = True
        elif len(cur) >= 2 and norm(t) not in FUNC:
            brk = True
        else:
            brk = False
        if brk:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []
    for k, c in enumerate(chunks):
        s = WORDS[c[0]]["start"]
        e = WORDS[chunks[k + 1][0]]["start"] if k + 1 < len(chunks) else WORDS[c[-1]]["end"] + 0.6
        e = min(e, WORDS[c[-1]]["end"] + 0.7)
        out.append((s, e, c))
    return out
CHUNKS = build_chunks()
FIRST_GRATIS = next(i for i, w in enumerate(WORDS) if norm(w["text"]) == "gratis")
def word_color(i, light):
    s = disp(WORDS[i]["text"]).strip("¿?.")
    if i == FIRST_GRATIS: return GREEN_HI
    if s in RED_W and not light: return RED_HI
    if s in RED_W and light: return RED
    if s in GREEN_W: return GREEN_HI if not light else GREEN
    return BLACK if light else WHITE

def draw_subs(img, t, light):
    for (s, e, c) in CHUNKS:
        if s - 0.02 <= t < e:
            break
    else:
        return
    f = F("black", 92)
    items = [(disp(WORDS[i]["text"]), i) for i in c]
    space = 26
    widths = [f.getlength(tx) for tx, _ in items]
    # wrap
    lines, cur, cw = [], [], 0
    for (tx, i), wd in zip(items, widths):
        if cur and cw + space + wd > 960:
            lines.append(cur); cur, cw = [], 0
        cur.append((tx, i, wd)); cw += wd + (space if len(cur) > 1 else 0)
    lines.append(cur)
    y = 330 - (len(lines) - 1) * 55
    d = ImageDraw.Draw(img)
    for ln in lines:
        tot = sum(wd for _, _, wd in ln) + space * (len(ln) - 1)
        x = W / 2 - tot / 2
        for tx, i, wd in ln:
            ws = WORDS[i]["start"]
            p = prog(t, ws - 0.04, 0.14)
            if p > 0:
                col = word_color(i, light)
                sc = lerp(1.25, 1.0, eo(p))
                cx, cy = x + wd / 2, y
                fs = F("black", int(92 * sc)) if sc > 1.01 else f
                if light:
                    d.text((cx + 3, cy + 6), tx, font=fs, fill=(0, 0, 0, 45), anchor="mm")
                    d.text((cx, cy), tx, font=fs, fill=col, anchor="mm", stroke_width=7, stroke_fill=BONE)
                else:
                    d.text((cx + 4, cy + 7), tx, font=fs, fill=(0, 0, 0, 150), anchor="mm")
                    d.text((cx, cy), tx, font=fs, fill=col, anchor="mm", stroke_width=9, stroke_fill=BLACK)
            x += wd + space
        y += 110

# ---------------- scenes ----------------
def glass_card(img, box, light=False, r=46):
    x0, y0, x1, y1 = box
    lay = Image.new("RGBA", (int(x1 - x0) + 2, int(y1 - y0) + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if light:
        rrect(d, (0, 0, x1 - x0, y1 - y0), r, fill=(255, 255, 255, 255), outline=(225, 222, 215, 255), width=3)
    else:
        rrect(d, (0, 0, x1 - x0, y1 - y0), r, fill=(255, 255, 255, 26), outline=(255, 255, 255, 80), width=3)
        # diagonal sheen
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        sd.polygon([(0, 0), (lay.size[0] * 0.45, 0), (lay.size[0] * 0.2, lay.size[1]), (0, lay.size[1])], fill=(255, 255, 255, 18))
        m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, x1 - x0, y1 - y0), r, fill=255)
        sh.putalpha(Image.fromarray(np.minimum(np.array(sh.getchannel("A")), np.array(m))))
        lay.alpha_composite(sh)
    if light:
        sh = Image.new("RGBA", (lay.size[0] + 80, lay.size[1] + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((40, 52, 40 + x1 - x0, 52 + y1 - y0), r, fill=(0, 0, 0, 40))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(sh, (int(x0 - 40), int(y0 - 40)))
    img.alpha_composite(lay, (int(x0), int(y0)))

def scene_hook(img, t, lt):
    d = ImageDraw.Draw(img)
    p = prog(t, 0.0, 0.45)
    s = lerp(0.82, 1.0, eob(p))
    cx, cy = W / 2, 1060 + math.sin(t * 2.0) * 10
    card = Image.new("RGBA", (900, 620), (0, 0, 0, 0))
    glass_card(card, (20, 20, 880, 600))
    cd = ImageDraw.Draw(card)
    # sparkles
    for k in range(6):
        a = (t * 1.5 + k * 1.1)
        sx, sy = 120 + k * 130, 90 + 30 * math.sin(a)
        r = 6 + 4 * (0.5 + 0.5 * math.sin(a * 3))
        cd.polygon([(sx, sy - r * 2), (sx + r * 0.5, sy), (sx, sy + r * 2), (sx - r * 0.5, sy)], fill=(255, 255, 255, 160))
        cd.polygon([(sx - r * 2, sy), (sx, sy + r * 0.5), (sx + r * 2, sy), (sx, sy - r * 0.5)], fill=(255, 255, 255, 160))
    ps = prog(t, T["strike"], 0.28)
    gcol = lc(GREEN_HI, GRAY, ps)
    glow_text(card, 450, 270, "GRATIS", F("black", 200), gcol, radius=22, strength=2 if ps < 1 else 1)
    cd = ImageDraw.Draw(card)
    cd.text((450, 455), "7 DÍAS", font=F("black", 118), fill=WHITE, anchor="mm")
    if ps > 0:
        wgr = tsize("GRATIS", F("black", 200))[0] + 60
        x0 = 450 - wgr / 2
        x1 = x0 + wgr * eo(ps)
        def fn(dd, ox, oy):
            dd.line([(x0 + ox, 300 + oy), (x1 + ox, 240 + oy)], fill=RED_HI + (255,), width=26)
        glow_layer(card, fn, (x0, 220, x0 + wgr, 320), radius=16, strength=3)
    paste_scaled(img, card, cx, cy, s)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 700), "OFERTA", font=F("mono", 46), fill=GRAY, anchor="mm")

def scene_apuesta(img, t, lt):
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, 1150
    d.text((cx, 650), "LA APUESTA", font=F("mono", 58), fill=GRAY, anchor="mm")
    tilt = lerp(0, 16, eo(prog(t, T["apuestan"] + 0.4, 2.6)))
    if t > T["ganan"]:
        tilt = 16 + 6 * math.exp(-(t - T["ganan"]) * 6) * math.cos((t - T["ganan"]) * 30)
    a = math.radians(tilt)
    L = 360
    # stand
    d.polygon([(cx - 120, 1580), (cx + 120, 1580), (cx + 20, 1050), (cx - 20, 1050)], fill=(40, 44, 42))
    d.ellipse([cx - 28, 1022, cx + 28, 1078], fill=(70, 75, 72))
    lx, ly = cx - L * math.cos(a), 1050 - L * math.sin(a)
    rx, ry = cx + L * math.cos(a), 1050 + L * math.sin(a)
    d.line([(lx, ly), (rx, ry)], fill=(150, 155, 152), width=14)
    for (px, py, label, col, big) in ((lx, ly, "CANCELAS", GREEN, False), (rx, ry, "SE TE OLVIDA", RED, True)):
        d.line([(px, py), (px - 120, py + 200)], fill=(110, 110, 110), width=4)
        d.line([(px, py), (px + 120, py + 200)], fill=(110, 110, 110), width=4)
        d.chord([px - 170, py + 130, px + 170, py + 290], 0, 180, fill=(55, 58, 56))
        f = F("black", 50 if not big else 54)
        if big:
            glow_text(img, int(px), int(py + 160), label, f, RED_HI, radius=14, strength=2 if t > T["ganan"] else 1)
            d = ImageDraw.Draw(img)
        else:
            d.text((px, py + 160), label, font=f, fill=GREEN_HI, anchor="mm")
    if t > T["ganan"]:
        stamp(img, W / 2 + 40, 1640, "CASI SIEMPRE GANAN", T["ganan"], t, size=60, angle=-4)

def scene_form(img, t, lt):
    t0 = B[2]
    p = eo(prog(t, t0, 0.4))
    off = (1 - p) * 300
    x0, y0, x1, y1 = 120, 640 + off, 960, 1640 + off
    glass_card(img, (x0, y0, x1, y1))
    d = ImageDraw.Draw(img)
    d.text((x0 + 60, y0 + 80), "PRUEBA GRATIS", font=F("black", 64), fill=WHITE, anchor="lm")
    d.text((x0 + 60, y0 + 140), "COMPLETA TUS DATOS", font=F("mono", 32), fill=GRAY, anchor="lm")
    # field nombre
    d.text((x0 + 60, y0 + 240), "NOMBRE", font=F("bold", 34), fill=(200, 200, 200), anchor="lm")
    rrect(d, (x0 + 60, y0 + 270, x1 - 60, y0 + 370), 18, fill=(255, 255, 255, 20), outline=(255, 255, 255, 90), width=3)
    d.text((x0 + 90, y0 + 320), "••••••••", font=F("bold", 44), fill=WHITE, anchor="lm")
    # field tarjeta
    pf = prog(t, T["piden"] - 0.15, 0.3)
    pulse = 0.5 + 0.5 * math.sin(t * 9)
    col = lc((255, 255, 255), RED_HI, pf)
    d.text((x0 + 60, y0 + 450), "NÚMERO DE TARJETA", font=F("black", 40), fill=col, anchor="lm")
    def fbox(dd, ox, oy):
        dd.rounded_rectangle((x0 + 60 + ox, y0 + 480 + oy, x1 - 60 + ox, y0 + 600 + oy), 18,
                             outline=RED_HI + (int(255 * pf * (0.6 + 0.4 * pulse)),), width=6)
    rrect(d, (x0 + 60, y0 + 480, x1 - 60, y0 + 600), 18, fill=(255, 255, 255, 20), outline=(255, 255, 255, 90), width=3)
    if pf > 0:
        glow_layer(img, fbox, (x0 + 50, y0 + 470, x1 - 50, y0 + 610), radius=14, strength=2)
    d = ImageDraw.Draw(img)
    nd = int(16 * prog(t, T["piden"], max(0.4, T["tarjeta"] + 0.5 - T["piden"])))
    s = ""
    for i in range(nd):
        s += "•"
        if i % 4 == 3 and i < 15: s += " "
    caret = "|" if int(t * 3) % 2 == 0 and nd < 16 else ""
    d.text((x0 + 95, y0 + 540), s + caret, font=F("mono", 52), fill=WHITE, anchor="lm")
    # card icon
    ix, iy = x1 - 160, y0 + 512
    rrect(d, (ix, iy, ix + 80, iy + 56), 8, outline=(200, 200, 200), width=4)
    d.rectangle([ix + 4, iy + 14, ix + 76, iy + 24], fill=(200, 200, 200))
    # button
    rrect(d, (x0 + 60, y0 + 720, x1 - 60, y0 + 840), 60, fill=GREEN)
    d.text((W / 2, y0 + 780), "COMENZAR PRUEBA", font=F("black", 48), fill=WHITE, anchor="mm")
    d.text((W / 2, y0 + 905), "GRATIS POR 7 DÍAS", font=F("mono", 30), fill=GRAY, anchor="mm")
    if t > T["porque_q"]:
        pq = eob(prog(t, T["porque_q"], 0.3))
        glow_text(img, int(x1 - 30), int(y0 - 10), "?", F("black", int(160 * max(0.05, pq))), RED_HI, radius=14)

def scene_calendar(img, t, lt):
    d = ImageDraw.Draw(img)
    t0 = B[3]
    d.text((W / 2, 640), "TU PRUEBA", font=F("mono", 54), fill=GRAY, anchor="mm")
    tw, th, gap = 220, 230, 26
    gx = W / 2 - (4 * tw + 3 * gap) / 2
    lit_t0, lit_t1 = t0 + 0.1, T["dias7"] + 0.35
    for i in range(8):
        r, c = divmod(i, 4)
        x, y = gx + c * (tw + gap), 760 + r * (th + gap)
        pin = eob(prog(t, t0 + i * 0.06, 0.35))
        if i < 7:
            lit = prog(t, lit_t0 + i * (lit_t1 - lit_t0) / 7, 0.18)
            fill = lc((40, 44, 42), GREEN, lit)
            lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            rrect(ld, (0, 0, tw - 1, th - 1), 26, fill=fill + (255,), outline=(255, 255, 255, 60), width=2)
            ld.text((tw / 2, 60), "DÍA", font=F("bold", 34), fill=(235, 235, 235), anchor="mm")
            ld.text((tw / 2, 145), str(i + 1), font=F("mono", 96), fill=WHITE, anchor="mm")
            if lit > 0.5:
                ld.text((tw / 2, 205), "GRATIS", font=F("bold", 26), fill=(220, 255, 230), anchor="mm")
            paste_scaled(img, lay, x + tw / 2, y + th / 2, max(0.01, pin))
        else:
            p8 = prog(t, T["dia"] - 0.1, 0.4)
            if p8 > 0:
                s = eob(p8) * 1.0
                lay = Image.new("RGBA", (tw + 80, th + 80), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                pulse = 0.5 + 0.5 * math.sin(t * 8)
                rrect(ld, (40, 40, 40 + tw - 1, 40 + th - 1), 26, fill=(80, 16, 14, 255), outline=RED_HI + (255,), width=6)
                g = lay.filter(ImageFilter.GaussianBlur(16))
                comp = Image.new("RGBA", lay.size, (0, 0, 0, 0))
                for _ in range(2 if pulse > 0.3 else 1): comp.alpha_composite(g)
                comp.alpha_composite(lay)
                cd = ImageDraw.Draw(comp)
                cd.text((40 + tw / 2, 100), "DÍA", font=F("bold", 34), fill=(255, 200, 195), anchor="mm")
                cd.text((40 + tw / 2, 185), "8", font=F("mono", 96), fill=RED_HI, anchor="mm")
                cd.text((40 + tw / 2, 245), "COBRO", font=F("black", 28), fill=RED_HI, anchor="mm")
                paste_scaled(img, comp, x + tw / 2, y + th / 2, s * (1.0 + 0.04 * pulse))
    if t > T["d8"]:
        stamp(img, W / 2, 1470, "AQUÍ ESTÁ EL NEGOCIO", T["d8"], t, size=70, angle=-7)

def scene_phone(img, t, lt):
    t0 = B[4]
    p = eo(prog(t, t0, 0.45))
    cx = W / 2; top = 600 + (1 - p) * 400
    pw, ph = 600, 1060
    x0, y0 = cx - pw / 2, top
    d = ImageDraw.Draw(img)
    rrect(d, (x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6), 82, fill=(60, 64, 62))
    rrect(d, (x0, y0, x0 + pw, y0 + ph), 76, fill=(8, 9, 9))
    sx0, sy0, sx1, sy1 = x0 + 22, y0 + 22, x0 + pw - 22, y0 + ph - 22
    rrect(d, (sx0, sy0, sx1, sy1), 60, fill=(24, 27, 26))
    rrect(d, (cx - 70, sy0 + 14, cx + 70, sy0 + 44), 15, fill=(8, 9, 9))
    # status line / day
    pd = prog(t, T["domingo"], 0.3)
    if pd > 0:
        d.text((sx0 + 50, sy0 + 100), "DOMINGO", font=F("mono", 36), fill=lc((24, 27, 26), (200, 200, 200), pd), anchor="lm")
    # app icon
    forgot = prog(t, T["olvida"], 1.0)
    icx, icy, isz = cx, sy0 + 330, 230
    icol = lc(GREEN, (70, 74, 72), forgot)
    ilay = Image.new("RGBA", (isz + 60, isz + 60), (0, 0, 0, 0)); idr = ImageDraw.Draw(ilay)
    rrect(idr, (30, 30, 30 + isz, 30 + isz), 56, fill=icol + (255,))
    # generic glyph: play triangle in circle
    gc = lc(WHITE, (120, 120, 120), forgot)
    idr.ellipse([30 + 55, 30 + 55, 30 + isz - 55, 30 + isz - 55], outline=gc + (255,), width=12)
    idr.polygon([(30 + 100, 30 + 85), (30 + 100, 30 + isz - 85), (30 + 160, 30 + isz / 2)], fill=gc + (255,))
    if forgot > 0:
        rr = random.Random(11)
        nd = int(220 * forgot)
        for k in range(nd):
            px, py = rr.randint(34, 26 + isz), rr.randint(34, 26 + isz)
            s = rr.uniform(1.5, 4.5)
            idr.ellipse([px, py, px + s, py + s], fill=(185, 175, 160, rr.randint(110, 220)))
    if forgot < 0.5 and t > t0:
        g = ilay.filter(ImageFilter.GaussianBlur(20))
        img.alpha_composite(g, (int(icx - isz / 2 - 30), int(icy - isz / 2 - 30)))
    img.alpha_composite(ilay, (int(icx - isz / 2 - 30), int(icy - isz / 2 - 30)))
    d = ImageDraw.Draw(img)
    d.text((icx, icy + 165), "MI APP", font=F("bold", 34), fill=lc((230, 230, 230), (110, 110, 110), forgot), anchor="mm")
    # usage counter
    uses = (1 if t >= T["usas"] else 0) + (1 if t >= T["veces1"] else 0)
    d.text((cx, icy + 250), f"USOS: {uses}", font=F("mono", 48), fill=lc(WHITE, (140, 140, 140), forgot), anchor="mm")
    for k in range(2):
        on = uses > k
        bx = cx - 50 + k * 70
        d.rounded_rectangle([bx, icy + 290, bx + 40, icy + 320], 8, fill=(GREEN if on and forgot < 0.5 else (60, 64, 62)))
    # bell muted
    pb = prog(t, T["app"], 0.3)
    if pb > 0:
        by = icy + 400
        bc = lc((24, 27, 26), (150, 150, 150), pb)
        d.pieslice([cx - 150 - 40, by - 40, cx - 150 + 40, by + 50], 180, 360, fill=bc)
        d.rectangle([cx - 190, by + 5, cx - 110, by + 30], fill=bc)
        d.ellipse([cx - 160, by + 30, cx - 140, by + 50], fill=bc)
        d.line([(cx - 200, by - 45), (cx - 100, by + 55)], fill=lc((24, 27, 26), RED_HI, pb), width=8)
        d.text((cx - 70, by + 5), "SIN AVISOS", font=F("black", 44), fill=bc, anchor="lm")
    # silent charge notifications
    if t > T["cobro"]:
        n = 1 + int(max(0, t - T["d15"]) / 0.32)
        n = min(n, 6)
        for k in range(n):
            tk = T["cobro"] + 0.1 if k == 0 else T["d15"] + k * 0.32
            pk = eo(prog(t, tk, 0.5))
            ny = sy0 + 160 + k * 0 + (n - 1 - k) * 0
            # newest on top, stack downward
            idx = n - 1 - k
            yy0 = sy0 + 70 + idx * 140 + (1 - pk) * -120
            alpha = int(255 * pk)
            lay = Image.new("RGBA", (int(sx1 - sx0 - 40), 130), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            rrect(ld, (0, 0, lay.size[0] - 1, 129), 30, fill=(44, 18, 17, 245), outline=RED_HI + (200,), width=3)
            ld.text((34, 42), f"COBRO · MES {k + 1}", font=F("bold", 30), fill=(230, 200, 196), anchor="lm")
            ld.text((34, 92), "SUSCRIPCIÓN", font=F("mono", 26), fill=(170, 150, 148), anchor="lm")
            ld.text((lay.size[0] - 34, 66), "–$15", font=F("mono", 60), fill=RED_HI, anchor="rm")
            if alpha < 255:
                a = lay.getchannel("A").point(lambda v: v * alpha // 255); lay.putalpha(a)
            img.alpha_composite(lay, (int(sx0 + 20), int(yy0)))
        if t > T["mes"]:
            glow_text(img, int(cx), int(y0 + ph + 50 if y0 + ph + 50 < 1820 else 1800), "CADA MES", F("black", 60), RED_HI, radius=12, strength=1)
    # mute icon next to phone
    if t > T["cobro"]:
        pm = prog(t, T["cobro"], 0.3)
        mx, my = x0 + pw + 60, y0 + 160
        col = lc(DARK, (150, 150, 150), pm)
        d = ImageDraw.Draw(img)
        d.polygon([(mx - 30, my - 14), (mx - 12, my - 14), (mx + 10, my - 34), (mx + 10, my + 34), (mx - 12, my + 14), (mx - 30, my + 14)], fill=col)
        d.line([(mx + 22, my - 18), (mx + 50, my + 18)], fill=col, width=6)
        d.line([(mx + 50, my - 18), (mx + 22, my + 18)], fill=col, width=6)

FREEZE_T = None
def scene_cifra(img, t, lt):
    d = ImageDraw.Draw(img)
    fz = t >= T["por_algo"]
    tt = min(t, T["por_algo"])
    pm = prog(tt, T["seis"], 0.6)
    months = max(1, int(round(1 + 5 * pm))) if tt >= T["seis"] else 0
    p90 = prog(tt, T["d90"] - 0.05, 0.55)
    val = int(round(90 * eo(p90)))
    fm = F("mono", 104)
    d.text((W / 2, 660), "TOTAL PAGADO", font=F("mono", 46), fill=GRAY, anchor="mm")
    d.text((W / 2, 790), f"{months if months else 0} MESES", font=fm, fill=WHITE, anchor="mm")
    if tt > T["seis"] + 0.3:
        d.text((W / 2, 910), "× $15", font=fm, fill=(235, 235, 235), anchor="mm")
    if tt >= T["d90"] - 0.05:
        glow_text(img, int(W / 2), 1060, f"= ${val}", F("mono", 150), RED_HI, radius=20, strength=2)
        # arrow up
        pa = eo(prog(tt, T["d90"], 0.6))
        d = ImageDraw.Draw(img)
        def arr(dd, ox, oy):
            ax = W / 2 + 330 + ox; ay1 = 1130 + oy; ay0 = ay1 - 180 * pa
            dd.line([(ax, ay1), (ax, ay0 + 20)], fill=RED_HI + (255,), width=16)
            dd.polygon([(ax - 34, ay0 + 36), (ax + 34, ay0 + 36), (ax, ay0 - 14)], fill=RED_HI + (255,))
        glow_layer(img, arr, (W / 2 + 280, 920, W / 2 + 380, 1140), radius=12, strength=2)
    # bars cumulative
    d = ImageDraw.Draw(img)
    bx0, base = 200, 1560
    for k in range(6):
        on = months > k
        hgt = 40 + k * 42
        col = RED if on else (40, 44, 42)
        x = bx0 + k * 120
        d.rectangle([x, base - hgt, x + 80, base], fill=col)
        d.text((x + 40, base + 36), f"M{k + 1}", font=F("mono", 28), fill=GRAY, anchor="mm")
    if fz:
        pf = prog(t, T["por_algo"], 0.2)
        ov = Image.new("RGBA", img.size, (0, 0, 0, int(205 * pf)))
        img.alpha_composite(ov)
        s = lerp(1.3, 1.0, eo(pf))
        lay = Image.new("RGBA", (1000, 440), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text((500, 90), "POR ALGO QUE", font=F("black", 96), fill=WHITE, anchor="mm")
        ld.text((500, 210), "USASTE", font=F("black", 96), fill=WHITE, anchor="mm")
        g = Image.new("RGBA", lay.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.text((500, 345), "DOS VECES", font=F("black", 130), fill=RED_HI, anchor="mm")
        gg = g.filter(ImageFilter.GaussianBlur(18)); lay.alpha_composite(gg); lay.alpha_composite(gg); lay.alpha_composite(g)
        paste_scaled(img, lay, W / 2, 1150, s)

# maze
def gen_maze(cw, ch, seed=4):
    rr = random.Random(seed)
    walls = {(x, y): {"N", "S", "E", "W"} for x in range(cw) for y in range(ch)}
    seen = {(0, 0)}; st = [(0, 0)]
    D = {"N": (0, -1, "S"), "S": (0, 1, "N"), "E": (1, 0, "W"), "W": (-1, 0, "E")}
    while st:
        x, y = st[-1]
        nb = [(k, x + dx, y + dy, o) for k, (dx, dy, o) in D.items() if (x + dx, y + dy) in walls and (x + dx, y + dy) not in seen]
        if not nb: st.pop(); continue
        k, nx, ny, o = rr.choice(nb)
        walls[(x, y)].discard(k); walls[(nx, ny)].discard(o); seen.add((nx, ny)); st.append((nx, ny))
    # solve BFS
    from collections import deque
    prev = {(0, 0): None}; q = deque([(0, 0)])
    goal = (cw - 1, ch - 1)
    while q:
        c = q.popleft()
        if c == goal: break
        for k, (dx, dy, o) in D.items():
            if k not in walls[c]:
                n = (c[0] + dx, c[1] + dy)
                if n not in prev: prev[n] = c; q.append(n)
    path = []; c = goal
    while c: path.append(c); c = prev[c]
    return walls, path[::-1]
MW, MH = 11, 8
MAZE, MPATH = gen_maze(MW, MH)
def scene_maze(img, t, lt):
    d = ImageDraw.Draw(img)
    t0 = B[6]
    # top: inscribete button
    pin = eob(prog(t, T["inscribirte"] - 0.2, 0.4))
    if pin > 0:
        press = 1.0
        if t > T["clic"]:
            press = 1 - 0.08 * math.exp(-(t - T["clic"]) * 10) * (1 if t - T["clic"] < 0.4 else 0)
        lay = Image.new("RGBA", (720, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        rrect(ld, (20, 20, 700, 180), 80, fill=GREEN + (255,))
        ld.text((360, 100), "INSCRÍBETE", font=F("black", 76), fill=WHITE, anchor="mm")
        g = lay.filter(ImageFilter.GaussianBlur(16)); comp = Image.new("RGBA", lay.size, (0, 0, 0, 0)); comp.alpha_composite(g); comp.alpha_composite(lay)
        paste_scaled(img, comp, W / 2, 720, pin * press)
        d = ImageDraw.Draw(img)
        # cursor
        pc = eo(prog(t, T["inscribirte"] + 0.1, T["clic"] - T["inscribirte"] - 0.1))
        cxp, cyp = lerp(W - 120, W / 2 + 150, pc), lerp(980, 760, pc)
        d.polygon([(cxp, cyp), (cxp, cyp + 70), (cxp + 18, cyp + 54), (cxp + 32, cyp + 84), (cxp + 44, cyp + 78), (cxp + 30, cyp + 49), (cxp + 52, cyp + 49)], fill=WHITE, outline=BLACK)
        if t > T["clic"]:
            pr = prog(t, T["clic"], 0.4)
            r = 20 + 70 * pr
            d.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], outline=GREEN_HI + (int(255 * (1 - pr)),), width=6)
            d.text((W / 2, 880), "1 CLIC", font=F("mono", 44), fill=GREEN_HI, anchor="mm")
    # maze
    pmz = eo(prog(t, T["cancelar2"] - 0.5, 0.5))
    if pmz > 0:
        cs = 72
        mx0 = W / 2 - MW * cs / 2; my0 = 1010 + (1 - pmz) * 200
        col = (150, 155, 152)
        rrect(d, (mx0 - 30, my0 - 30, mx0 + MW * cs + 30, my0 + MH * cs + 30), 30, fill=(255, 255, 255, 12))
        for (x, y), ws in MAZE.items():
            X, Y = mx0 + x * cs, my0 + y * cs
            if "N" in ws and not (x == 0 and y == 0): d.line([(X, Y), (X + cs, Y)], fill=col, width=6)
            if "W" in ws and not (x == 0 and y == 0): d.line([(X, Y), (X, Y + cs)], fill=col, width=6)
            if "S" in ws and not (x == MW - 1 and y == MH - 1): d.line([(X, Y + cs), (X + cs, Y + cs)], fill=col, width=6)
            if "E" in ws and not (x == MW - 1 and y == MH - 1): d.line([(X + cs, Y), (X + cs, Y + cs)], fill=col, width=6)
        # path progress
        pp = prog(t, T["cancelar2"], (T["casualidad"] - 0.05) - T["cancelar2"])
        n = len(MPATH)
        fpos = pp * (n - 1)
        pts = [(mx0 + c[0] * cs + cs / 2, my0 + c[1] * cs + cs / 2) for c in MPATH[: int(fpos) + 1]]
        if int(fpos) < n - 1:
            a, b = MPATH[int(fpos)], MPATH[int(fpos) + 1]; fr = fpos - int(fpos)
            pts.append((mx0 + lerp(a[0], b[0], fr) * cs + cs / 2, my0 + lerp(a[1], b[1], fr) * cs + cs / 2))
        if len(pts) > 1:
            def fn(dd, ox, oy):
                dd.line([(x + ox, y + oy) for x, y in pts], fill=RED_HI + (255,), width=12, joint="curve")
                x, y = pts[-1]; dd.ellipse([x - 16 + ox, y - 16 + oy, x + 16 + ox, y + 16 + oy], fill=RED_HI + (255,))
            glow_layer(img, fn, (mx0 - 20, my0 - 20, mx0 + MW * cs + 20, my0 + MH * cs + 20), radius=10, strength=1)
        d = ImageDraw.Draw(img)
        d.text((mx0 - 10, my0 - 52), "ENTRADA", font=F("mono", 30), fill=GRAY, anchor="lm")
        ex, ey = mx0 + MW * cs, my0 + MH * cs
        reached = pp >= 1
        rrect(d, (ex - 260, ey + 40, ex + 10, ey + 110), 20, fill=(RED if reached else (60, 64, 62)))
        d.text((ex - 125, ey + 75), "CANCELAR", font=F("black", 38), fill=WHITE, anchor="mm")
    if t > T["casualidad"]:
        stamp(img, W / 2, 1300, "NO ES CASUALIDAD", T["casualidad"], t, size=80, angle=-8)

def alarm_clock(img, cx, cy, r, t, ring):
    sh = math.sin(t * 60) * 7 * ring
    lay = Image.new("RGBA", (int(r * 3), int(r * 3)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = r * 1.5
    d.ellipse([c - r * 1.02 - r * 0.55, c - r * 1.05, c - r * 0.25, c - r * 0.35], fill=GREEN)
    d.ellipse([c + r * 0.25, c - r * 1.05, c + r * 1.02 + r * 0.55 - r * 0.0, c - r * 0.35], fill=GREEN)
    d.line([(c - r * 0.6, c + r * 0.75), (c - r * 0.85, c + r * 1.15)], fill=BLACK, width=int(r * 0.12))
    d.line([(c + r * 0.6, c + r * 0.75), (c + r * 0.85, c + r * 1.15)], fill=BLACK, width=int(r * 0.12))
    d.ellipse([c - r, c - r, c + r, c + r], fill=GREEN)
    d.ellipse([c - r * 0.8, c - r * 0.8, c + r * 0.8, c + r * 0.8], fill=(255, 255, 255))
    d.line([(c, c), (c, c - r * 0.55)], fill=BLACK, width=int(r * 0.1))
    d.line([(c, c), (c + r * 0.4, c + r * 0.12)], fill=BLACK, width=int(r * 0.08))
    d.ellipse([c - r * 0.1, c - r * 0.1, c + r * 0.1, c + r * 0.1], fill=GREEN)
    lay = lay.rotate(sh, resample=Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - c), int(cy - c)))
    if ring > 0:
        d = ImageDraw.Draw(img)
        for k in (1, 2):
            a = 0.5 + 0.5 * math.sin(t * 12 + k)
            for sgn in (-1, 1):
                d.arc([cx - r * (1.3 + 0.25 * k), cy - r * (1.3 + 0.25 * k), cx + r * (1.3 + 0.25 * k), cy + r * (1.3 + 0.25 * k)],
                      (-60 if sgn > 0 else 200), (-20 if sgn > 0 else 240), fill=GREEN + (int(255 * a * ring),), width=8)

def wrap_card_text(d, x, y, lines, size, colors):
    for ln, col in zip(lines, colors):
        d.text((x, y), ln, font=F("black", size), fill=col, anchor="lm"); y += size * 1.12

def scene_consejo(img, t, lt):
    d = ImageDraw.Draw(img)
    pt = eo(prog(t, T["truco"] - 0.1, 0.4))
    d.text((W / 2, 640), "EL TRUCO", font=F("mono", 56), fill=lc(BONE, GREEN, pt), anchor="mm")
    # card 1
    p1 = eo(prog(t, T["mismo"] - 0.2, 0.45))
    if p1 > 0:
        off = (1 - p1) * 160
        y0 = 720 + off
        glass_card(img, (80, y0, 1000, y0 + 360), light=True)
        d = ImageDraw.Draw(img)
        rrect(d, (80, y0, 100, y0 + 360), 8, fill=GREEN)
        wrap_card_text(d, 140, y0 + 85, ["ACTÍVALA Y", "CANCÉLALA", "EL MISMO DÍA"], 74, [BLACK, GREEN, BLACK])
        pc = eob(prog(t, T["cancelala"], 0.35))
        if pc > 0:
            r = 70 * pc
            cx, cy = 880, y0 + 180
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN)
            if pc > 0.5:
                d.line([(cx - 32, cy + 2), (cx - 8, cy + 28), (cx + 36, cy - 26)], fill=WHITE, width=14, joint="curve")
    pm = prog(t, T["mayoria"] - 0.1, 0.4)
    if pm > 0:
        d.text((W / 2, 1150), "LA SIGUES USANDO HASTA QUE TERMINE", font=F("bold", 38), fill=lc(BONE, (90, 90, 90), pm), anchor="mm")
    # card 2
    p2 = eo(prog(t, T["si_no"] - 0.1, 0.45))
    if p2 > 0:
        off = (1 - p2) * 160
        y0 = 1240 + off
        glass_card(img, (80, y0, 1000, y0 + 330), light=True)
        d = ImageDraw.Draw(img)
        rrect(d, (80, y0, 100, y0 + 330), 8, fill=GREEN)
        wrap_card_text(d, 140, y0 + 105, ["ALARMA", "UN DÍA ANTES"], 80, [GREEN, BLACK])
        ring = prog(t, T["alarma"], 0.15) * (1 - prog(t, T["alarma"] + 1.6, 0.4))
        alarm_clock(img, 830, y0 + 170, 95, t, ring)

def comment_icon(img, cx, cy, s, t):
    lay = Image.new("RGBA", (420, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rrect(d, (20, 20, 400, 290), 70, fill=GREEN + (255,))
    d.polygon([(90, 270), (170, 270), (80, 360)], fill=GREEN + (255,))
    for k in range(3):
        bounce = max(0, math.sin(t * 8 - k * 0.9)) * 22
        x = 130 + k * 80
        d.ellipse([x - 24, 155 - 24 - bounce, x + 24, 155 + 24 - bounce], fill=WHITE)
    g = lay.filter(ImageFilter.GaussianBlur(20)); comp = Image.new("RGBA", lay.size, (0, 0, 0, 0)); comp.alpha_composite(g); comp.alpha_composite(lay)
    paste_scaled(img, comp, cx, cy, s)

def scene_pregunta(img, t, lt):
    t0 = B[8]
    p = prog(t, t0, 0.5)
    for k, ln in enumerate(["¿CUÁNTAS", "PRUEBAS TE", "COBRARON?"]):
        pk = eo(prog(t, t0 + k * 0.15, 0.4))
        if pk > 0:
            glow_text(img, int(W / 2), int(720 + k * 135 + (1 - pk) * 60), ln, F("black", 118), GREEN_HI, radius=16, strength=1)
    ps = eob(prog(t, t0 + 0.4, 0.5)) * (1 + 0.05 * math.sin(t * 5))
    if t > T["leo"]:
        ps *= 1 + 0.12 * math.exp(-(t - T["leo"]) * 5)
    comment_icon(img, W / 2, 1340, max(0.01, ps), t)
    if t > T["leo"]:
        d = ImageDraw.Draw(img)
        pa = prog(t, T["leo"], 0.3)
        by = 1590 + 18 * math.sin(t * 6)
        d.text((W / 2, by), "COMENTA ABAJO", font=F("black", 52), fill=lc(DARK, WHITE, pa), anchor="mm")
        d.polygon([(W / 2 - 30, by + 50), (W / 2 + 30, by + 50), (W / 2, by + 90)], fill=lc(DARK, GREEN_HI, pa))

def scene_cierre(img, t, lt):
    t0 = B[9]
    p = eob(prog(t, t0, 0.6))
    # halo behind logo
    d = ImageDraw.Draw(img)
    halo = Image.new("RGBA", (700, 700), (0, 0, 0, 0)); ImageDraw.Draw(halo).ellipse([120, 120, 580, 580], fill=(235, 235, 230, 255))
    halo = halo.filter(ImageFilter.GaussianBlur(40))
    paste_scaled(img, halo, W / 2, 1000, max(0.01, p), alpha=0.18)
    lg = LOGO.resize((420, 420), Image.LANCZOS)
    paste_scaled(img, lg, W / 2, 1000, max(0.01, p))
    pt = eo(prog(t, t0 + 0.4, 0.5))
    if pt > 0:
        d = ImageDraw.Draw(img)
        d.text((W / 2, 1300 + (1 - pt) * 40), "DINERO", font=F("black", 120), fill=lc(DARK, WHITE, pt), anchor="mm")
        d.text((W / 2, 1420 + (1 - pt) * 40), "SIN FILTRO", font=F("black", 70), fill=lc(DARK, GREEN_HI, pt), anchor="mm")

SCENES = [scene_hook, scene_apuesta, scene_form, scene_calendar, scene_phone, scene_cifra, scene_maze, scene_consejo, scene_pregunta, scene_cierre]

def scene_index(t):
    for i in range(len(B) - 1):
        if B[i] <= t < B[i + 1]: return i
    return len(B) - 2

FREEZES = [(T["por_algo"], T["por_algo"] + 1.9)]

def render_frame(fi):
    t = fi / FPS
    si = scene_index(t)
    lt = t - B[si]
    light = si in LIGHT_SCENES
    frozen = any(a <= t < b for a, b in FREEZES)
    tc = t if not frozen else next(a for a, b in FREEZES if a <= t < b)  # camera time
    # camera
    zoom = 1.0 + 0.035 * prog(tc, B[si], B[si + 1] - B[si]) + 0.006 * math.sin(tc * 1.3)
    if frozen:
        zoom += 0.04 * eo(prog(t, tc, 0.25))
    camx = 22 * math.sin(tc * 0.55 + si) ; camy = 18 * math.cos(tc * 0.45 + si * 0.7)
    # punch on hit
    hit = 0
    for ht in HITS:
        if 0 <= t - ht < 0.4: hit = max(hit, math.exp(-(t - ht) * 9))
    zoom += 0.05 * hit
    shake = (math.sin(t * 90) * 10 * hit, math.cos(t * 77) * 10 * hit)
    # layer 1: background (slow parallax)
    bg = BG_LIGHT if light else BG_DARK
    bx, by = PAD + camx * 0.35, PAD + camy * 0.35
    frame = bg.crop((int(bx), int(by), int(bx) + W, int(by) + H)).copy()
    # layer 2: scene (main)
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENES[si](mid, t, lt)
    if abs(zoom - 1) > 0.002 or camx or camy:
        nw, nh = int(W * zoom), int(H * zoom)
        m2 = mid.resize((nw, nh), Image.BILINEAR)
        ox = int((nw - W) / 2 - camx + shake[0]); oy = int((nh - H) / 2 - camy + shake[1])
        mid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); mid.paste(m2, (-ox, -oy))
    frame.alpha_composite(mid)
    # layer 3: foreground dust (fast parallax)
    d = ImageDraw.Draw(frame)
    for (x, y, s, a) in DUST:
        px = (x - camx * 1.8 + t * 9 * a) % W; py = (y - camy * 1.8 - t * 14 * a) % H
        col = (255, 255, 255, int(70 * a)) if not light else (90, 90, 80, int(50 * a))
        d.ellipse([px, py, px + s, py + s], fill=col)
    # transitions: swipe panel
    for k in range(1, len(B) - 1):
        tb = B[k]
        if tb - 0.18 <= t < tb + 0.18:
            pp = (t - (tb - 0.18)) / 0.36
            x = lerp(-W * 1.4, W * 1.4, eo(pp) if pp < 0.5 else pp)
            pts = [(x - 300, 0), (x + 700, 0), (x + 300, H), (x - 700, H)]
            d.polygon(pts, fill=(17, 17, 17, 255))
            d.line([pts[1], pts[2]], fill=GREEN + (255,), width=14)
    # HUD: progress bar, subtitles, logo
    d.rectangle([0, 0, W, 12], fill=(0, 0, 0, 120) if not light else (210, 208, 200, 255))
    d.rectangle([0, 0, int(W * clamp(t / AUDIO_LEN)), 12], fill=GREEN)
    draw_subs(frame, t, light)
    frame.alpha_composite(_ring, (34, H - 34 - 132 - 70))
    frame.alpha_composite(LOGO_S, (40, H - 40 - 120 - 70))
    # post (numpy): beam, leaks, flash, vignette, grain
    a = np.asarray(frame.convert("RGB"), dtype=np.float32)
    if not light:
        a += BEAM * (0.6 + 0.4 * math.sin(t * 0.8))
        a += leak(t)
    else:
        a += leak(t) * 0.25
    fl = 0
    for ft in FLASHES:
        if 0 <= t - ft < 0.25: fl = max(fl, math.exp(-(t - ft) * 14))
    for k in range(1, len(B) - 1):
        if 0 <= t - B[k] < 0.15: fl = max(fl, 0.45 * math.exp(-(t - B[k]) * 20))
    if fl > 0: a += fl * 200
    a *= (VIGN_L if light else VIGN_D)
    a += GRAIN[fi % len(GRAIN)] * (7 if not light else 5)
    # fade out tail
    if t > TOTAL - 0.35:
        a *= clamp((TOTAL - t) / 0.35)
    return np.clip(a, 0, 255).astype(np.uint8)

HITS = [0.0, T["strike"], T["d8"], T["por_algo"], T["casualidad"], T["ganan"]]
FLASHES = [0.0, T["strike"], T["por_algo"]]

def sfx_events():
    ev = [("boom", 0.0), ("boom", T["strike"]), ("stamp", T["ganan"]), ("stamp", T["d8"]), ("boom", T["d8"] + 0.02),
          ("boom", T["por_algo"]), ("stamp", T["casualidad"]), ("click", T["clic"]), ("pop", B[8] + 0.4), ("boom", B[9])]
    for k in range(1, len(B) - 1):
        ev.append(("whoosh", B[k] - 0.2))
    # typing ticks
    t0, t1 = T["piden"], T["tarjeta"] + 0.5
    for i in range(16): ev.append(("tick", t0 + i * (t1 - t0) / 16))
    lit_t0, lit_t1 = B[3] + 0.1, T["dias7"] + 0.35
    for i in range(7): ev.append(("tick", lit_t0 + i * (lit_t1 - lit_t0) / 7))
    for i in range(6): ev.append(("tick", T["seis"] + i * 0.12))
    for i in range(10): ev.append(("tick", T["d90"] + i * 0.055))
    ev.append(("ring", T["alarma"]))
    return ev

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "frame":
        for fi in map(int, sys.argv[2:]):
            Image.fromarray(render_frame(fi)).save(f"/tmp/claude-0/s/520494932583/scratchpad/f_{fi:05d}.png")
    elif cmd == "seg":
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(render_frame(fi).tobytes())
        p.stdin.close(); p.wait()
    elif cmd == "events":
        print(json.dumps(sfx_events()))
    elif cmd == "info":
        print(json.dumps(T, indent=0)); print(B)
        for s, e, c in CHUNKS: print(f"{s:6.2f}-{e:6.2f}", " ".join(disp(WORDS[i]["text"]) for i in c))
