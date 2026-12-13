#!/usr/bin/env python3
"""Dinero Sin Filtro - Compra ahora, paga despues. Render 2D (Pillow + numpy) -> ffmpeg."""
import json, math, os, sys, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
DUR = 58.30
NFR = int(round(DUR * FPS))

BG_DARK = (14, 15, 14); BONE = (247, 245, 240)
BLACK = (17, 17, 17); GREEN = (31, 163, 91); GRAY = (138, 138, 138); RED = (217, 59, 48)
WHITE = (255, 255, 255)

F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eo(x): return 1 - (1 - x) ** 3
def ei(x): return x ** 3
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x, s=1.70158):
    x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x
def lerpc(c1, c2, x): return tuple(int(round(lerp(a, b, x))) for a, b in zip(c1, c2))

# ---------------------------------------------------------------- sprite helpers
def safe_comp(dst, src, x, y):
    x, y = int(round(x)), int(round(y))
    sw, sh = src.size; dw, dh = dst.size
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(dw, x + sw), min(dh, y + sh)
    if x1 <= x0 or y1 <= y0: return
    s = src if (x0 - x, y0 - y, x1 - x, y1 - y) == (0, 0, sw, sh) else src.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    dst.alpha_composite(s, (x0, y0))

def with_alpha(im, a):
    if a >= 0.999: return im
    arr = np.array(im); arr[..., 3] = (arr[..., 3].astype(np.float32) * clamp(a)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")

def paste(dst, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    s = spr
    if abs(scale - 1) > 1e-3:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        s = s.convert("RGBa").rotate(rot, Image.BICUBIC, expand=True).convert("RGBA")
    s = with_alpha(s, alpha)
    safe_comp(dst, s, cx - s.width / 2, cy - s.height / 2)

def add_glow(im, radius, color, strength=1.0, passes=1):
    pad = radius * 3
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    a = big.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", big.size, color + (0,)); g.putalpha(a)
    out = Image.new("RGBA", big.size, (0, 0, 0, 0))
    for _ in range(passes): out.alpha_composite(g)
    out.alpha_composite(big)
    return out

def text_img(text, size, fill=WHITE, path=F_BLACK, stroke=0, stroke_fill=(0, 0, 0)):
    f = font(path, size)
    bb = f.getbbox(text, stroke_width=stroke)
    pad = 6 + stroke
    im = Image.new("RGBA", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill)
    return im

def stack(imgs, gap=0):
    w = max(i.width for i in imgs); h = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in imgs:
        out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    return out

def ss(w, h):  # supersampled canvas
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def down(im): return im.resize((im.width // 2, im.height // 2), Image.LANCZOS)

def glass(w, h, r=40, light=False, border=None, fill=None, shadow=True):
    pad = 60
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 24, pad + w, pad + h + 24), r, fill=(0, 0, 0, 70 if light else 150))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    im, d = ss(w, h)
    if fill is None: fill = (255, 255, 255, 150) if light else (255, 255, 255, 20)
    d.rounded_rectangle((0, 0, 2 * w - 1, 2 * h - 1), 2 * r, fill=fill)
    # top highlight
    hl = Image.new("L", (2 * w, 2 * h), 0)
    hd = np.linspace(1, 0, int(2 * h * 0.55)) ** 1.6
    arr = np.zeros((2 * h, 2 * w), np.float32); arr[:len(hd)] = hd[:, None] * (70 if light else 30)
    m = Image.new("L", (2 * w, 2 * h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 2 * w - 1, 2 * h - 1), 2 * r, fill=255)
    hl = Image.fromarray((arr * (np.array(m) / 255.0)).astype(np.uint8))
    white = Image.new("RGBA", im.size, (255, 255, 255, 0)); white.putalpha(hl)
    im.alpha_composite(white)
    if border is None: border = (255, 255, 255, 200) if light else (255, 255, 255, 70)
    d.rounded_rectangle((1, 1, 2 * w - 2, 2 * h - 2), 2 * r, outline=border, width=4)
    out.alpha_composite(down(im), (pad, pad))
    return out

# ---------------------------------------------------------------- icons
def icon_gift(s=160, col=GREEN):
    im, d = ss(s, s); k = 2
    d.rounded_rectangle((30*k, 60*k, 130*k, 150*k), 12*k, fill=col)
    d.arc((55*k, 25*k, 105*k, 85*k), 180, 360, fill=WHITE, width=8*k)
    d.rectangle((74*k, 60*k, 86*k, 150*k), fill=(255, 255, 255, 210))
    d.ellipse((60*k, 50*k, 80*k, 70*k), fill=RED); d.ellipse((80*k, 50*k, 100*k, 70*k), fill=RED)
    return down(im)
def icon_shirt(s=160, col=GREEN):
    im, d = ss(s, s); k = 2
    pts = [(55,30),(105,30),(145,60),(128,88),(112,78),(112,150),(48,150),(48,78),(32,88),(15,60)]
    d.polygon([(x*k, y*k) for x, y in pts], fill=col)
    d.arc((62*k, 14*k, 98*k, 46*k), 0, 180, fill=WHITE, width=6*k)
    return down(im)
def icon_phone(s=160, col=GREEN):
    im, d = ss(s, s); k = 2
    d.rounded_rectangle((45*k, 12*k, 115*k, 150*k), 16*k, fill=col)
    d.rounded_rectangle((53*k, 28*k, 107*k, 128*k), 6*k, fill=(14, 40, 26))
    d.ellipse((74*k, 134*k, 86*k, 146*k), fill=WHITE)
    return down(im)
def icon_store(s=170, col=WHITE):
    im, d = ss(s, s); k = 2
    for i in range(5):
        c = GREEN if i % 2 == 0 else col
        d.rectangle(((20+i*26)*k, 30*k, (46+i*26)*k, 62*k), fill=c)
        d.pieslice(((20+i*26)*k, 48*k, (46+i*26)*k, 76*k), 0, 180, fill=c)
    d.rectangle((28*k, 76*k, 142*k, 150*k), fill=col)
    d.rectangle((70*k, 100*k, 100*k, 150*k), fill=(14, 15, 14))
    return down(im)
def icon_bubble(s=200, col=GREEN):
    im, d = ss(s, s); k = 2
    d.rounded_rectangle((15*k, 20*k, 185*k, 140*k), 34*k, fill=col)
    d.polygon([(50*k, 130*k), (40*k, 185*k), (95*k, 135*k)], fill=col)
    return down(im)
def icon_cursor(s=110):
    im, d = ss(s, s); k = 2
    pts = [(20,10),(20,90),(40,72),(55,102),(68,96),(53,66),(80,66)]
    d.polygon([(x*k, y*k) for x, y in pts], fill=WHITE, outline=BLACK, width=5*k)
    return down(im)
def arrow_img(w, h, col, up=True):
    im, d = ss(w, h); k = 2
    if up:
        pts = [(w/2, 0), (w, h*0.45), (w*0.68, h*0.45), (w*0.68, h), (w*0.32, h), (w*0.32, h*0.45), (0, h*0.45)]
    else:
        pts = [(w/2, h), (w, h*0.55), (w*0.68, h*0.55), (w*0.68, 0), (w*0.32, 0), (w*0.32, h*0.55), (0, h*0.55)]
    d.polygon([(x*k, y*k) for x, y in pts], fill=col)
    return down(im)

def make_logo(size=512):
    im, d = ss(size, size); k = 2; s = size
    m = s * 0.06
    d.ellipse((m*k, m*k, (s-m)*k, (s-m)*k), fill=BLACK)
    f = font(F_BLACK, int(s * 0.62 * k))
    d.text((s/2*k, s/2*k + s*0.02*k), "$", font=f, fill=WHITE, anchor="mm")
    r = s * 0.075; cx, cy = s * 0.84, s * 0.16
    d.ellipse(((cx-r)*k, (cy-r)*k, (cx+r)*k, (cy+r)*k), fill=GREEN)
    return down(im)

# ---------------------------------------------------------------- words / subtitles
WORDS = [w for w in json.load(open(os.path.join(HERE, "words.json")))["words"]
         if w.get("type") == "word" and not w["text"].startswith("[")]
RED_W = {"trampas", "intereses", "peor", "gastar", "truco", "seis", "atraso", "cargo", "comisión", "caro"}
GREEN_W = {"botón", "120", "30", "navidad", "hoy", "comentarios", "sígueme", "pequeña", "entiendes"}

def clean(t): return t.replace("'", "").replace("’", "")
def word_color(i):
    raw = clean(WORDS[i]["text"]).strip(".,:;¿?¡!…").lower()
    if raw in ("dinero", "sin", "filtro") and any(clean(WORDS[j]["text"]).lower().startswith("sígueme") for j in range(max(0, i-3), i)):
        return GREEN
    if raw == "no" and 47 < WORDS[i]["start"] < 49: return GREEN
    if raw == "sin" and i + 1 < len(WORDS) and "intereses" in WORDS[i+1]["text"].lower(): return RED
    if raw in RED_W: return RED
    if raw in GREEN_W: return GREEN
    if raw == "más" and WORDS[i]["start"] > 10 and WORDS[i]["start"] < 11.5: return RED
    return WHITE

def build_groups():
    groups, cur = [], []
    for i, w in enumerate(WORDS):
        cur.append(i)
        txt = clean(w["text"]); chars = sum(len(clean(WORDS[j]["text"])) + 1 for j in cur)
        nxt = WORDS[i+1] if i + 1 < len(WORDS) else None
        brk = txt.endswith((".", ",", "?", ":", "...", "…")) or len(cur) >= 4 or chars > 18 or (len(cur) >= 3 and chars > 13)
        if nxt and nxt["start"] - w["end"] > 0.35: brk = True
        if nxt and (clean(nxt["text"]).startswith("¿")): brk = True
        if brk or nxt is None:
            groups.append(cur); cur = []
    FW = {"el", "la", "los", "las", "de", "en", "a", "una", "un", "y", "que", "le", "se", "te", "tu", "al", "con", "esta"}
    for gi in range(len(groups) - 1):
        g = groups[gi]
        while len(g) > 1 and clean(WORDS[g[-1]]["text"]).lower() in FW and len(groups[gi + 1]) < 4:
            groups[gi + 1].insert(0, g.pop())
    out = []
    for gi, g in enumerate(groups):
        st = WORDS[g[0]]["start"] - 0.04
        en = WORDS[groups[gi+1][0]]["start"] - 0.04 if gi + 1 < len(groups) else DUR - 0.4
        en = min(en, WORDS[g[-1]]["end"] + 0.9)
        out.append((st, en, g))
    return out
GROUPS = build_groups()
_subc = {}
def sub_sprite(gi):
    if gi in _subc: return _subc[gi]
    g = GROUPS[gi][2]
    size = 92
    while True:
        f = font(F_BLACK, size); sp = int(size * 0.28)
        parts = [clean(WORDS[i]["text"]).upper() for i in g]
        widths = [f.getlength(p) for p in parts]
        tot = sum(widths) + sp * (len(parts) - 1)
        if tot <= 960 or size <= 54: break
        size -= 4
    st = 11
    im = Image.new("RGBA", (int(tot) + 60, size + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = 30
    for i, p, wdt in zip(g, parts, widths):
        d.text((x, 30), p, font=f, fill=word_color(i), stroke_width=st, stroke_fill=(8, 8, 8))
        x += wdt + sp
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 0.7))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 0)); out.alpha_composite(im)
    _subc[gi] = out
    return out

# ---------------------------------------------------------------- timeline
SCENES = [(0.0, 11.62, "hook"), (11.62, 18.44, "trap"), (18.44, 32.52, "example"),
          (32.52, 41.15, "figure"), (41.15, 49.15, "advice"), (49.15, 52.42, "question"), (52.42, DUR, "close")]
BOUNDS = [s[0] for s in SCENES[1:]]
HITS = [(0.0, 1.0), (9.2, 1.0), (17.84, 1.0), (26.28, 0.6), (31.48, 1.0), (40.32, 0.5), (47.76, 0.4), (52.6, 0.5)]
FREEZES = [(9.2, 9.55), (17.84, 18.44), (31.48, 32.2)]

def anim_t(t):
    for a, b in FREEZES:
        if a <= t < b: return a
    return t

def scene_at(t):
    for a, b, n in SCENES:
        if a <= t < b: return n, a, b
    return SCENES[-1][2], SCENES[-1][0], SCENES[-1][1]

def shake(t):
    dx = dy = 0.0
    for h, amp in HITS:
        if 0 <= t - h < 0.6:
            e = math.exp(-(t - h) / 0.12) * amp * 26
            dx += e * math.sin((t - h) * 93); dy += e * math.cos((t - h) * 71)
    return dx, dy

def camera(t):
    n, a, b = scene_at(t); p = prog(t, a, b)
    z = 1.02 + 0.05 * eio(p)
    dx = 16 * math.sin(t * 0.55) + 10 * math.sin(t * 1.3 + 1)
    dy = 12 * math.sin(t * 0.41 + 2)
    rot = 0.5 * math.sin(t * 0.33)
    for h, amp in HITS:
        if 0 <= t - h < 0.5: z += 0.05 * amp * math.exp(-(t - h) / 0.1)
    sx, sy = shake(t)
    return z, dx + sx, dy + sy, rot

# ---------------------------------------------------------------- static assets (lazy per worker)
A = {}
def init_assets():
    if A: return
    rnd = random.Random(7)
    def bg(light):
        bw, bh = 1260, 2160
        base = Image.new("RGBA", (bw, bh), (BONE if light else BG_DARK) + (255,))
        glow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        if light:
            gd.ellipse((200, 300, 1060, 1300), fill=(255, 255, 255, 160)); gd.ellipse((600, 1300, 1300, 2100), fill=(31, 163, 91, 18))
        else:
            gd.ellipse((150, 350, 1110, 1450), fill=(31, 163, 91, 46)); gd.ellipse((700, -200, 1500, 600), fill=(31, 163, 91, 30))
        base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(180)))
        grid = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); gd = ImageDraw.Draw(grid)
        gc = (0, 0, 0, 14) if light else (255, 255, 255, 13)
        for x in range(0, bw, 90): gd.line((x, 0, x, bh), fill=gc, width=2)
        for y in range(0, bh, 90): gd.line((0, y, bw, y), fill=gc, width=2)
        # bloomberg-like faint ticker chart lines
        for k in range(3):
            pts = []; y0 = rnd.randint(500, 1700); v = 0
            for x in range(0, bw + 40, 40):
                v += rnd.uniform(-22, 22); pts.append((x, y0 + v))
            gd.line(pts, fill=((31, 163, 91, 26) if not light else (31, 163, 91, 30)), width=3)
        base.alpha_composite(grid)
        bok = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bok)
        for _ in range(26):
            x, y, r = rnd.randint(0, bw), rnd.randint(0, bh), rnd.randint(20, 70)
            c = (31, 163, 91, rnd.randint(20, 55)) if not light else (138, 138, 138, rnd.randint(10, 25))
            bd.ellipse((x - r, y - r, x + r, y + r), fill=c)
        base.alpha_composite(bok.filter(ImageFilter.GaussianBlur(10)))
        return base.filter(ImageFilter.GaussianBlur(2.5)).convert("RGB")
    A["bg_dark"], A["bg_light"] = bg(False), bg(True)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    A["vig_dark"] = np.clip(1 - 0.62 * r ** 2.3, 0.15, 1)[..., None].astype(np.float32)
    A["vig_light"] = np.clip(1 - 0.22 * r ** 2.3, 0.5, 1)[..., None].astype(np.float32)
    # light beam from top-right
    ang = math.radians(118); nx, ny = math.cos(ang), math.sin(ang)
    dist = np.abs((xx - W * 0.95) * ny - (yy + 100) * nx)
    along = np.clip(((xx - W * 0.95) * nx + (yy + 100) * ny) / 2200, 0, 1)
    beam = np.exp(-(dist / 170) ** 2) * (1 - along) ** 1.3
    A["beam"] = (beam[..., None] * np.array([0.55, 1.0, 0.72], np.float32) * 46).astype(np.float32)
    rs = np.random.RandomState(3)
    A["grain"] = [rs.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    # particles
    A["parts"] = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice([6, 10, 16, 26]), rnd.uniform(8, 30), rnd.uniform(0, 6.28)) for _ in range(34)]
    dots = {}
    for s in (6, 10, 16, 26):
        im = Image.new("RGBA", (s * 6, s * 6), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((s * 2.5, s * 2.5, s * 3.5, s * 3.5), fill=(190, 255, 215, 120))
        dots[s] = im.filter(ImageFilter.GaussianBlur(s * 0.5))
    A["dots"] = dots
    A["logo512"] = make_logo(512)
    A["logo_small"] = A["logo512"].resize((118, 118), Image.LANCZOS)
    # ---- hook
    A["card_hook"] = glass(880, 520)
    def button(col, glowc):
        im, d = ss(740, 230)
        d.rounded_rectangle((0, 0, 1479, 459), 115, fill=col)
        d.rounded_rectangle((20, 14, 1459, 200), 95, fill=(255, 255, 255, 38))
        b = down(im)
        t1 = text_img("PAGA EN 4 CUOTAS", 66); t2 = text_img("SIN INTERESES", 58, fill=(235, 255, 242))
        txt = stack([t1, t2], -8); b.alpha_composite(txt, ((b.width - txt.width) // 2, (b.height - txt.height) // 2))
        return add_glow(b, 34, glowc, 1.3, 2)
    A["btn_green"] = button(GREEN, GREEN)
    A["btn_red"] = button(RED, (255, 40, 30))
    A["cursor"] = icon_cursor()
    A["hook_label"] = text_img("FINALIZAR COMPRA", 34, fill=GRAY, path=F_MONO)
    A["gasta_mas"] = add_glow(text_img("TE HACEN GASTAR MÁS", 70, fill=RED), 22, (255, 40, 30), 1.2)
    A["arrow_up_red"] = add_glow(arrow_img(110, 150, RED), 18, (255, 40, 30), 1.1)
    # crack rays (relative to button centre)
    cr = random.Random(11); rays = []
    for k in range(9):
        a0 = k / 9 * 6.283 + cr.uniform(-0.3, 0.3); pts = [(0.0, 0.0)]; x = y = 0.0; L = cr.uniform(180, 420)
        n = 7
        for j in range(n):
            a = a0 + cr.uniform(-0.45, 0.45); st = L / n
            x += math.cos(a) * st; y += math.sin(a) * st * 0.6; pts.append((x, y))
        rays.append(pts)
    A["rays"] = rays
    # ---- trap
    A["price_lbl"] = text_img("PRECIO", 40, fill=GRAY, path=F_MONO)
    A["shoe"] = text_img("TENIS", 46, fill=WHITE, path=F_MONO)
    cards = []
    for k in range(4):
        c = glass(250, 230, 30, border=(31, 163, 91, 170), fill=(31, 163, 91, 34))
        tt = text_img("$30", 96, path=F_MONO); c.alpha_composite(tt, ((c.width - tt.width) // 2, 95))
        sm = text_img(f"PAGO {k+1}/4", 28, fill=(170, 220, 190), path=F_MONO); c.alpha_composite(sm, ((c.width - sm.width) // 2, 215))
        cards.append(c)
    A["cards30"] = cards
    A["stamp_truco"] = stamp_img("EL TRUCO", 150)
    # ---- example
    A["cal_card"] = glass(860, 760)
    A["acct_card"] = glass(860, 400)
    A["acct_card_red"] = glass(860, 400, border=(217, 59, 48, 220), fill=(217, 59, 48, 40))
    A["icons"] = [icon_gift(), icon_shirt(), icon_phone()]
    A["stores"] = [pill_img(s, 24, (30, 32, 30), (200, 200, 200)) for s in ("TIENDA 1", "TIENDA 2", "TIENDA 3")]
    A["tag_cuotas"] = pill_img("EN CUOTAS", 26, GREEN, WHITE)
    A["chip"] = add_glow(pill_img("- CUOTA", 34, RED, WHITE, padx=30, pady=16), 14, (255, 40, 30), 1.0)
    A["stamp_atraso"] = stamp_img("CARGO POR ATRASO", 82)
    A["arrow_dn_red"] = add_glow(arrow_img(90, 130, RED, up=False), 16, (255, 40, 30), 1.1)
    # ---- figure
    A["node_store"] = node_img("TIENDA", icon_store())
    A["node_app"] = node_img("APLICACIÓN", icon_phone(150, WHITE))
    A["comision"] = add_glow(pill_img("COMISIÓN", 44, RED, WHITE, padx=36, pady=18), 22, (255, 40, 30), 1.2)
    A["qmark"] = add_glow(text_img("?", 420, fill=GREEN, path=F_MONO), 40, GREEN, 1.0)
    A["lbl_sin"] = text_img("SIN CUOTAS", 38, fill=(200, 200, 200), path=F_MONO)
    A["lbl_con"] = text_img("CON CUOTAS", 38, fill=WHITE, path=F_MONO)
    A["lbl_gasto"] = text_img("LO QUE GASTAS", 30, fill=GRAY, path=F_MONO)
    A["coin"] = add_glow(coin_img(), 10, GREEN, 1.0)
    # ---- advice (light)
    A["card_adv"] = glass(920, 640, light=True)
    A["adv_small"] = text_img("ANTES DE DARLE AL BOTÓN", 34, fill=GRAY, path=F_MONO)
    A["adv_q"] = stack([text_img("¿LO PAGARÍA", 104, fill=BLACK), text_img("TODO HOY?", 104, fill=BLACK)], -4)
    A["opt_si"] = option_img("SÍ", False); A["opt_no"] = option_img("NO", False); A["opt_no_on"] = option_img("NO", True)
    A["btn_mini"] = A["btn_green"].resize((A["btn_green"].width // 2, A["btn_green"].height // 2), Image.LANCZOS)
    # ---- question
    A["q_lines"] = [add_glow(text_img(s, 112, fill=GREEN), 20, GREEN, 0.9) for s in ("¿COMPRASTE", "EN CUOTAS", "ESTA NAVIDAD?")]
    A["bubble"] = add_glow(icon_bubble(220), 24, GREEN, 0.9)
    # ---- close
    A["logo_big"] = add_glow(A["logo512"].resize((400, 400), Image.LANCZOS), 40, GREEN, 0.7)
    A["brand"] = text_img("DINERO SIN FILTRO", 86, fill=WHITE)

def pill_img(txt, size, bg, fg, padx=22, pady=12, path=F_MONO):
    t = text_img(txt, size, fill=fg, path=path)
    w, h = t.width + 2 * padx, t.height + 2 * pady
    im, d = ss(w, h); d.rounded_rectangle((0, 0, 2 * w - 1, 2 * h - 1), h, fill=bg)
    im = down(im); im.alpha_composite(t, (padx, pady)); return im

def stamp_img(txt, size):
    t = text_img(txt, size, fill=RED)
    w, h = t.width + 80, t.height + 50
    im, d = ss(w, h); d.rounded_rectangle((6, 6, 2 * w - 7, 2 * h - 7), 30, outline=RED, width=18)
    im = down(im); im.alpha_composite(t, (40, 25))
    rs = np.random.RandomState(5); arr = np.array(im)
    noise = rs.rand(*arr.shape[:2]); arr[..., 3] = (arr[..., 3] * np.where(noise < 0.10, 0.35, 1.0)).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    return add_glow(im, 26, (255, 40, 30), 1.4, 2)

def node_img(label, icon):
    c = glass(340, 300)
    c.alpha_composite(icon, ((c.width - icon.width) // 2, 75))
    t = text_img(label, 34, path=F_MONO); c.alpha_composite(t, ((c.width - t.width) // 2, 245))
    return c

def coin_img():
    im, d = ss(54, 54); d.ellipse((0, 0, 107, 107), fill=GREEN); d.ellipse((14, 14, 93, 93), outline=(220, 255, 230), width=6)
    im = down(im); t = text_img("$", 30, path=F_BLACK); im.alpha_composite(t, ((54 - t.width) // 2, (54 - t.height) // 2)); return im

def option_img(txt, on):
    w, h = 340, 160
    im, d = ss(w, h)
    if on: d.rounded_rectangle((0, 0, 2 * w - 1, 2 * h - 1), 60, fill=GREEN)
    else: d.rounded_rectangle((4, 4, 2 * w - 5, 2 * h - 5), 60, fill=(255, 255, 255, 230), outline=GRAY, width=8)
    im = down(im); t = text_img(txt, 84, fill=WHITE if on else BLACK)
    im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
    if on: im = add_glow(im, 30, GREEN, 1.2, 2)
    return im

# ---------------------------------------------------------------- scenes  (mid: camera layer, top: overlay)
CX = W / 2
def sc_hook(mid, top, t, ta):
    pin = eback(prog(t, 0.0, 0.55))
    cy = 1080
    paste(mid, A["card_hook"], CX, cy, 0.6 + 0.4 * pin, prog(t, 0, 0.25))
    paste(mid, A["hook_label"], CX, cy - 190, 1, prog(t, 0.2, 0.6))
    red = prog(ta, 9.15, 9.3)
    breathe = 1 + 0.025 * math.sin(t * 4.2)
    bscale = (0.6 + 0.4 * pin) * breathe
    jit = (math.sin(t * 60) * 5 * (1 - prog(t, 9.2, 11)), 0) if t > 9.2 else (0, 0)
    if red < 1: paste(mid, A["btn_green"], CX + jit[0], cy + 20, bscale, prog(t, 0, 0.3) * (1 - red))
    if red > 0: paste(mid, A["btn_red"], CX + jit[0], cy + 20, bscale, red)
    # cracks grow on "algo peor"
    cp = eo(prog(ta, 8.85, 9.25))
    if cp > 0:
        lay, d = ss(1080, 900); ox, oy = 1080 + 2 * jit[0] + 80, 900 + 20
        for ray in A["rays"]:
            n = len(ray) - 1; upto = cp * n
            pts = [ray[0]]
            for j in range(1, n + 1):
                if j <= upto: pts.append(ray[j])
                else:
                    f = upto - (j - 1); a, b = ray[j - 1], ray[j]
                    if f > 0: pts.append((lerp(a[0], b[0], f), lerp(a[1], b[1], f)))
                    break
            if len(pts) > 1:
                d.line([(ox + 2 * x, oy + 2 * y) for x, y in pts], fill=(255, 235, 230, 235), width=7, joint="curve")
        cl = down(lay); cl = add_glow(cl, 10, (255, 60, 40), 1.0)
        paste(mid, cl, CX, cy + 20, bscale)
    # cursor approaches the button
    cpz = eio(prog(t, 1.0, 3.2))
    if t < 9.2:
        cx_ = lerp(900, 640, cpz); cy_ = lerp(1500, 1140, cpz) + 6 * math.sin(t * 3)
        click = 1 - 0.12 * math.exp(-((t - 5.2) / 0.08) ** 2) - 0.12 * math.exp(-((t - 8.0) / 0.08) ** 2)
        paste(mid, A["cursor"], cx_, cy_, click, prog(t, 1.0, 1.4) * (1 - prog(t, 8.9, 9.2)))
    # "te hacen gastar mas"
    gp = prog(t, 9.95, 10.3)
    if gp > 0:
        paste(mid, A["gasta_mas"], CX, 1450, 0.7 + 0.3 * eback(gp), gp)
        paste(mid, A["arrow_up_red"], CX, 1610 - 30 * eo(prog(t, 10.0, 11.0)) - 8 * math.sin(t * 6), 0.8, gp)

def sc_trap(mid, top, t, ta):
    cy = 1050
    show = prog(t, 12.3, 12.5)
    split = prog(ta, 14.5, 14.85)
    if split < 1:
        val = int(round(120 * eo(prog(t, 12.36, 12.85))))
        s = text_img(f"${val}", 300, fill=WHITE, path=F_MONO)
        s = add_glow(s, 26, (255, 255, 255), 0.35)
        jx = math.sin(t * 71) * 7 + math.sin(t * 43) * 4; jy = math.cos(t * 59) * 6
        rot = math.sin(t * 37) * 1.6
        paste(mid, A["price_lbl"], CX, cy - 250, 1, show * (1 - split))
        paste(mid, A["shoe"], CX, cy + 230, 1, show * (1 - split))
        paste(mid, s, CX + jx, cy + jy, (0.75 + 0.25 * eback(prog(t, 12.3, 12.7))) * (1 + 0.5 * split), show * (1 - split), rot)
    if split > 0:
        pos = [(CX - 150, cy - 140), (CX + 150, cy - 140), (CX - 150, cy + 140), (CX + 150, cy + 140)]
        starts = [14.56, 14.88, 15.2, 15.36]
        small = 1 - 0.14 * eio(prog(ta, 16.2, 16.9))
        for k in range(4):
            p = eback(prog(ta, starts[k] - 0.05, starts[k] + 0.3))
            if p <= 0: continue
            x = lerp(CX, pos[k][0], p); y = lerp(cy, pos[k][1], p)
            bob = 8 * math.sin(ta * 2.4 + k) if ta > 16.3 else 0
            paste(mid, A["cards30"][k], x, y + bob, (0.5 + 0.5 * p) * small, clamp(p * 1.5), (k - 1.5) * 2 * (1 - p))
    sp = prog(t, 17.84, 17.98)
    if sp > 0:
        paste(top, A["stamp_truco"], CX, 1090, lerp(2.3, 1.0, eo(sp)), sp, -11)

DEC = (1, 31)  # Dec 2026 starts Tuesday (col 1, Monday first)
def calendar_img(month, start_col, days, marks, hdr_col, prog_marks):
    c = A["cal_card"].copy(); pad = 60
    hdr = text_img(month, 64, fill=hdr_col, path=F_MONO)
    c.alpha_composite(hdr, ((c.width - hdr.width) // 2, pad + 30))
    yr = text_img("2026" if month == "DICIEMBRE" else "2027", 30, fill=GRAY, path=F_MONO)
    c.alpha_composite(yr, (pad + 40, pad + 50))
    names = "LMXJVSD"; cw = 112; x0 = pad + (860 - 7 * cw) // 2
    for k, nm in enumerate(names):
        tn = text_img(nm, 30, fill=GRAY, path=F_MONO); c.alpha_composite(tn, (x0 + k * cw + (cw - tn.width) // 2, pad + 140))
    for dday in range(1, days + 1):
        idx = start_col + dday - 1; col, row = idx % 7, idx // 7
        tx = text_img(str(dday), 34, fill=(205, 205, 205) if dday not in marks else WHITE, path=F_MONO)
        c.alpha_composite(tx, (x0 + col * cw + (cw - tx.width) // 2, pad + 205 + row * 100))
    return c

def cell_pos(dday, start_col, cx, cy, scale):
    idx = start_col + dday - 1; col, row = idx % 7, idx // 7
    cw = 112; x0 = (860 - 7 * cw) // 2
    lx = x0 + col * cw + cw / 2 - 430; ly = 205 + row * 100 + 20 - 380
    return cx + lx * scale, cy + ly * scale

_calc = {}
def sc_example(mid, top, t, ta):
    jan = prog(ta, 26.2, 26.5)
    flip = math.sin(math.pi * jan) if 0 < jan < 1 else 0
    move = eio(prog(ta, 26.5, 27.0))
    ccy = lerp(1040, 830, move); csc = lerp(1.0, 0.62, move)
    appear = eback(prog(t, 18.44, 18.9))
    month = "ENERO" if jan >= 0.5 else "DICIEMBRE"
    if month not in _calc:
        if month == "DICIEMBRE": _calc[month] = calendar_img("DICIEMBRE", 1, 31, {8, 19, 29}, GREEN, 1)
        else: _calc[month] = calendar_img("ENERO", 4, 31, set(), RED, 1)
    cal = _calc[month]
    sy = max(0.02, 1 - flip)
    if sy < 0.999:
        cal = cal.resize((cal.width, max(2, int(cal.height * sy))), Image.BICUBIC)
    paste(mid, cal, CX, ccy, csc * (0.7 + 0.3 * appear), prog(t, 18.44, 18.7))
    # items on december
    items = [(8, 20.56), (19, 22.4), (29, 23.36)]
    if jan < 0.5:
        for k, (dd, st) in enumerate(items):
            p = eback(prog(ta, st - 0.05, st + 0.3))
            if p <= 0: continue
            x, y = cell_pos(dd, 1, CX, ccy, csc)
            bob = 6 * math.sin(t * 3 + k)
            paste(mid, A["icons"][k], x, y - 18 + bob, 0.62 * p, clamp(p * 2))
            paste(mid, A["tag_cuotas"], x, y + 52, 0.8 * p, clamp(p * 2))
            paste(mid, A["stores"][k], x, y - 92 + bob, 0.85, clamp(p * 2) * (1 - prog(t, 25.9, 26.2)))
        # "cada una parece pequena": gentle pulse of tags
    # january: account + 6 charges
    if move > 0:
        acy = 1450
        hits = [27.0, 27.32, 27.64, 27.96, 28.28, 28.6]
        landed = sum(1 for h in hits if ta >= h)
        lowness = landed / 6
        redc = prog(ta, 31.45, 31.6)
        card = A["acct_card_red"] if redc > 0.5 else A["acct_card"]
        cl = card.copy(); pad = 60
        cl.alpha_composite(text_img("TU CUENTA", 40, fill=WHITE, path=F_MONO), (pad + 50, pad + 40))
        cl.alpha_composite(text_img(f"COBROS: {landed}/6", 40, fill=RED if landed else GRAY, path=F_MONO), (pad + 470, pad + 40))
        cl.alpha_composite(text_img("SALDO", 30, fill=GRAY, path=F_MONO), (pad + 50, pad + 150))
        # balance bar (animated drop)
        cur = 1.0
        for h in hits:
            cur -= 0.13 * eo(prog(ta, h, h + 0.25))
        bw = int(620 * cur); bar, bd = ss(640, 70)
        bd.rounded_rectangle((0, 0, 1279, 139), 70, fill=(255, 255, 255, 30))
        bcol = lerpc(GREEN, RED, clamp(lowness * 1.4))
        if bw > 10: bd.rounded_rectangle((0, 0, 2 * bw, 139), 70, fill=bcol)
        bar = down(bar)
        cl.alpha_composite(bar, (pad + 50, pad + 205))
        paste(mid, cl, CX, acy + 60 * (1 - move), 1, move)
        if landed:
            ap = eo(prog(ta, 27.0, 28.8))
            paste(mid, A["arrow_dn_red"], CX + 345, acy + 40 + 30 * math.sin(t * 5) * 0.3, 0.6 + 0.5 * ap, clamp(ap * 3))
        cols = [CX - 260, CX, CX + 260]
        for k, h in enumerate(hits):
            p = prog(ta, h - 0.42, h)
            if p <= 0 or ta > h + 0.18: continue
            y = lerp(930, acy - 30, ei(p)); a = 1 - prog(ta, h + 0.02, h + 0.18)
            paste(mid, A["chip"], cols[k % 3], y, 1 + 0.3 * prog(ta, h, h + 0.18), a)
    sp = prog(t, 31.48, 31.62)
    if sp > 0:
        paste(top, A["stamp_atraso"], CX, 1450, lerp(2.2, 1.0, eo(sp)), sp, -7)

def qbez(p0, p1, p2, u):
    return ((1-u)**2*p0[0] + 2*(1-u)*u*p1[0] + u*u*p2[0], (1-u)**2*p0[1] + 2*(1-u)*u*p1[1] + u*u*p2[1])

def sc_figure(mid, top, t, ta):
    ny = 830
    qa = prog(t, 32.6, 32.9) * (1 - prog(t, 34.8, 35.1))
    if qa > 0:
        paste(mid, A["qmark"], CX, 1050 + 10 * math.sin(t * 3), 0.9 + 0.08 * math.sin(t * 5), qa)
    sa = eback(prog(t, 34.95, 35.3)); aa = eback(prog(t, 36.4, 36.75))
    paste(mid, A["node_store"], 250, ny, 0.6 + 0.4 * sa, clamp(sa * 2))
    paste(mid, A["node_app"], 830, ny, 0.6 + 0.4 * aa, clamp(aa * 2))
    fp = prog(t, 35.85, 36.1)
    if fp > 0:
        p0, p1, p2 = (400, ny - 40), (540, ny - 330), (680, ny - 40)
        for k in range(7):
            u = ((t - 35.85) * 0.75 + k / 7) % 1.0
            x, y = qbez(p0, p1, p2, u)
            paste(mid, A["coin"], x, y, 1, fp * math.sin(math.pi * u) ** 0.5)
        paste(mid, A["comision"], CX, ny - 230 + 6 * math.sin(t * 4), 0.6 + 0.4 * eback(prog(t, 35.92, 36.25)), fp)
    # bar chart
    ch = prog(t, 37.3, 37.6)
    if ch > 0:
        base = 1640
        ax = Image.new("RGBA", (900, 8), (255, 255, 255, 90)); paste(mid, ax, CX, base + 4, 1, ch)
        paste(mid, A["lbl_gasto"], CX, 1090, 1, ch)
        h1 = 200 * eo(prog(t, 37.45, 37.9))
        h2 = 240 * eo(prog(t, 38.9, 39.35)) + 120 * eo(prog(t, 39.6, 40.0)) + 90 * eo(prog(ta, 40.3, 40.6))
        redp = prog(t, 40.25, 40.6)
        for x, h, colr, lab, glow in ((330, h1, (120, 140, 128), A["lbl_sin"], False), (750, h2, lerpc(GREEN, RED, redp), A["lbl_con"], True)):
            if h > 4:
                b, bd = ss(240, int(h) + 1); bd.rounded_rectangle((0, 0, 479, int(2 * h) + 1), 20, fill=colr)
                b = down(b)
                if glow and redp > 0: b = add_glow(b, 22, (255, 40, 30), redp)
                paste(mid, b, x, base - h / 2, 1, ch)
            paste(mid, lab, x, base + 50, 1, ch)
        if redp > 0:
            paste(mid, A["arrow_up_red"], 750, base - h2 - 110 - 10 * math.sin(t * 6), 0.8 * eback(redp), redp)

def sc_advice(mid, top, t, ta):
    cy = 1020
    ap = eback(prog(t, 41.15, 41.6))
    paste(mid, A["card_adv"], CX, cy, 0.75 + 0.25 * ap, prog(t, 41.15, 41.4))
    q = prog(t, 43.3, 43.65)
    paste(mid, A["adv_small"], CX, cy - 230, 1, prog(t, 41.3, 41.6))
    if q < 1:
        paste(mid, A["btn_mini"], CX, cy + 40, 1, prog(t, 41.4, 41.8) * (1 - q) * 0.9)
    if q > 0:
        paste(mid, A["adv_q"], CX, cy + 40, 0.8 + 0.2 * eback(q), q)
    o = prog(t, 46.2, 46.5)
    if o > 0:
        on = prog(t, 47.74, 47.9)
        paste(mid, A["opt_si"], CX - 200, 1510, 0.8 + 0.2 * eback(o), o * (1 - 0.6 * on))
        paste(mid, A["opt_no"], CX + 200, 1510, 0.8 + 0.2 * eback(o), o * (1 - on))
        if on > 0:
            paste(mid, A["opt_no_on"], CX + 200, 1510, 1 + 0.12 * math.exp(-((t - 47.85) / 0.12) ** 2), on)

def sc_question(mid, top, t, ta):
    ys = [880, 1020, 1160]
    for k, (y, st) in enumerate(zip(ys, [49.17, 49.44, 50.24])):
        p = eback(prog(t, st - 0.05, st + 0.25))
        paste(mid, A["q_lines"][k], CX, y, 0.6 + 0.4 * p, clamp(p * 2))
    bp = eback(prog(t, 50.9, 51.25))
    if bp > 0:
        bob = 14 * abs(math.sin(t * 4.5))
        y = 1440 - bob
        b = A["bubble"].copy()
        d = ImageDraw.Draw(b); cx_, cy_ = b.width // 2 - 2, b.height // 2 - 26
        for k in range(3):
            ph = (t * 3 - k * 0.3) % 1.0; up = math.sin(math.pi * clamp(ph * 2)) * 10
            r = 13; x = cx_ + (k - 1) * 46
            d.ellipse((x - r, cy_ - r - up, x + r, cy_ + r - up), fill=WHITE)
        paste(mid, b, CX, y, 0.6 + 0.4 * bp, clamp(bp * 2))

def sc_close(mid, top, t, ta):
    p = eback(prog(t, 52.45, 53.0))
    paste(mid, A["logo_big"], CX, 1000, (0.5 + 0.5 * p) * (1 + 0.015 * math.sin(t * 3)), clamp(p * 2))
    bp = prog(t, 53.05, 53.5)
    paste(mid, A["brand"], CX, 1300, 0.9 + 0.1 * eo(bp), bp)

FN = {"hook": sc_hook, "trap": sc_trap, "example": sc_example, "figure": sc_figure,
      "advice": sc_advice, "question": sc_question, "close": sc_close}
LIGHT = {"advice"}

# ---------------------------------------------------------------- frame
def affine_cam(z, dx, dy, rot):
    th = math.radians(rot); c, s = math.cos(th), math.sin(th); cx, cy = W / 2, H / 2
    a, b = c / z, s / z; d_, e = -s / z, c / z
    return (a, b, cx - a * (cx + dx) - b * (cy + dy), d_, e, cy - d_ * (cx + dx) - e * (cy + dy))

def render_frame(i):
    init_assets()
    t = i / FPS; ta = anim_t(t)
    name, s0, s1 = scene_at(t)
    # transition swipe: outgoing scene slides out before boundary
    xoff = 0.0
    for B in BOUNDS:
        if B - 0.16 <= t < B: xoff = -1150 * ei(prog(t, B - 0.16, B))
        elif B <= t < B + 0.2: xoff = 1150 * (1 - eo(prog(t, B, B + 0.2)))
    light = name in LIGHT
    z, dx, dy, rot = camera(t)
    # background (parallax 0.35)
    bgim = A["bg_light"] if light else A["bg_dark"]
    zb = 1 + (z - 1) * 0.35
    ox, oy = (bgim.width - W) / 2, (bgim.height - H) / 2
    bdx, bdy = dx * 0.35 + 30 * math.sin(t * 0.2), dy * 0.35
    frame = bgim.transform((W, H), Image.AFFINE, (1 / zb, 0, ox + W / 2 - (W / 2 + bdx) / zb, 0, 1 / zb, oy + H / 2 - (H / 2 + bdy) / zb), Image.BILINEAR).convert("RGBA")
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    FN[name](mid, top, t, ta)
    midT = mid.convert("RGBa").transform((W, H), Image.AFFINE, affine_cam(z, dx + xoff, dy, rot), Image.BICUBIC).convert("RGBA")
    frame.alpha_composite(midT)
    # foreground particles (parallax 1.6, blurred = shallow DOF)
    if not light:
        for (px, py, sz, sp, ph) in A["parts"]:
            x = (px + dx * 1.6 + xoff * 1.3 + 20 * math.sin(t * 0.7 + ph)) % (W + 200) - 100
            y = (py - t * sp + dy * 1.6) % (H + 200) - 100
            safe_comp(frame, A["dots"][sz], x - sz * 3, y - sz * 3)
    arr = np.asarray(frame.convert("RGB"), dtype=np.float32)
    frz = any(a <= t < b for a, b in FREEZES[1:])
    if frz:
        g = arr.mean(axis=2, keepdims=True); arr = arr * 0.45 + g * 0.55; arr *= 0.78
    # light beam + green light leaks (additive)
    if not light:
        k = 0.75 + 0.25 * math.sin(t * 0.9)
        sh = int(40 * math.sin(t * 0.3)); beam = A["beam"]
        arr += (np.roll(beam, sh, axis=1) if sh else beam) * k
    lw, lh = 135, 240
    yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
    leak = np.zeros((lh, lw), np.float32)
    for j, (sx, sy, sp) in enumerate(((0.1, 0.15, 0.23), (0.9, 0.8, 0.17), (0.5, 0.05, 0.31))):
        cx_ = lw * (sx + 0.25 * math.sin(t * sp + j)); cy_ = lh * (sy + 0.15 * math.cos(t * sp * 1.3 + j))
        leak += np.exp(-(((xx - cx_) / (lw * 0.32)) ** 2 + ((yy - cy_) / (lh * 0.22)) ** 2)) * (0.6 + 0.4 * math.sin(t * 0.8 + j * 2))
    leakI = np.asarray(Image.fromarray(np.clip(leak * 120, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255.0
    lc = np.array([0.12, 0.64, 0.36], np.float32) * (40 if not light else 18)
    arr += leakI[..., None] * lc
    arr *= A["vig_light"] if light else A["vig_dark"]
    # overlay (stamps) – not desaturated
    tarr = np.asarray(top, dtype=np.float32)
    if tarr[..., 3].max() > 0:
        sx_, sy_ = shake(t)
        if abs(sx_) > 0.5 or abs(sy_) > 0.5:
            top = top.transform((W, H), Image.AFFINE, (1, 0, -sx_ * 0.6, 0, 1, -sy_ * 0.6), Image.BICUBIC)
            tarr = np.asarray(top, dtype=np.float32)
        al = tarr[..., 3:4] / 255.0; arr = arr * (1 - al) + tarr[..., :3] * al
    # swipe band (green barrido)
    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hud)
    for B in BOUNDS:
        p = prog(t, B - 0.16, B + 0.2)
        if 0 < p < 1:
            x = lerp(-700, W + 700, eio(p))
            hd.polygon([(x - 260, 0), (x + 40, 0), (x - 260 + 40 - 300 + 300, H), (x - 560, H)], fill=(31, 163, 91, 150))
            hd.polygon([(x + 60, 0), (x + 120, 0), (x - 180, H), (x - 240, H)], fill=(220, 255, 230, 160))
    # progress bar
    pw = int(W * clamp(t / DUR))
    hd.rectangle((0, 0, W, 12), fill=(255, 255, 255, 40))
    if pw > 0: hd.rectangle((0, 0, pw, 12), fill=GREEN + (255,))
    # logo bottom-left
    safe_comp(hud, A["logo_small"], 44, H - 44 - 118)
    # subtitles (top centre)
    for gi, (st, en, g) in enumerate(GROUPS):
        if st <= t < en:
            sp = sub_sprite(gi); p = prog(t, st, st + 0.09)
            sc = 0.86 + 0.14 * eback(p)
            paste(hud, sp, CX, 330, sc, clamp(p * 1.6) * (1 - prog(t, en - 0.05, en)))
    harr = np.asarray(hud, dtype=np.float32); al = harr[..., 3:4] / 255.0
    arr = arr * (1 - al) + harr[..., :3] * al
    # flash
    fl = 0.0
    for h, amp in HITS:
        if 0 <= t - h < 0.5: fl = max(fl, 0.75 * amp * math.exp(-(t - h) / 0.07))
    for B in BOUNDS:
        if abs(t - B) < 0.3: fl = max(fl, 0.45 * math.exp(-abs(t - B) / 0.06))
    if fl > 0.004: arr = arr * (1 - fl) + 255 * fl
    # fade out at end
    fo = prog(t, DUR - 0.35, DUR)
    if fo > 0: arr *= (1 - fo)
    # film grain
    g = A["grain"][i % 6]
    g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)[..., None]
    arr += g * (6.5 if not light else 4.0)
    return np.clip(arr, 0, 255).astype(np.uint8)

def worker(args):
    k, a, b, out = args
    init_assets()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(render_frame(i).tobytes())
        if (i - a) % 50 == 0: print(f"w{k}: {i - a}/{b - a}", flush=True)
    p.stdin.close(); p.wait()
    return out

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    if mode == "stills":
        init_assets()
        ts = [float(x) for x in sys.argv[2:]]
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for tt in ts:
            Image.fromarray(render_frame(int(round(tt * FPS)))).save(os.path.join(HERE, "stills", f"s_{tt:05.2f}.jpg"), quality=88)
        sys.exit()
    from multiprocessing import Pool
    nw = 4; os.makedirs(os.path.join(HERE, "segs"), exist_ok=True)
    edges = [round(NFR * k / nw) for k in range(nw + 1)]
    jobs = [(k, edges[k], edges[k + 1], os.path.join(HERE, "segs", f"seg{k}.mp4")) for k in range(nw)]
    with Pool(nw) as pool: outs = pool.map(worker, jobs)
    with open(os.path.join(HERE, "segs", "list.txt"), "w") as f:
        for o in outs: f.write(f"file '{o}'\n")
    print("done")
