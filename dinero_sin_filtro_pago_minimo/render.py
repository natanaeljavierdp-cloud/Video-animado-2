# Dinero Sin Filtro – "El pago mínimo"  · render 2D (Pillow + numpy) → ffmpeg
import json, math, os, random, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 24
DUR = 54.0
NFR = int(DUR * FPS)
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- paleta ----------------
BG_DARK = (14, 15, 14)
BONE = (247, 245, 240)
BLACK = (17, 17, 17)
GREEN = (31, 163, 91)
GRAY = (138, 138, 138)
RED = (217, 59, 48)
WHITE = (255, 255, 255)

F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
F_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


@lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x


def back(x):
    x = clamp(x)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def fmt_money(v):
    return "$" + f"{int(round(v)):,}".replace(",", ".")


# ---------------- palabras / subtítulos ----------------
words = [w for w in json.load(open(os.path.join(HERE, "words.json")))["words"]
         if w["type"] == "word" and not w["text"].startswith("[")]

RED_W = {"mínimo", "intereses", "deuda", "banco", "nunca", "años", "22%", "interés",
         "doble", "alquilando", "diez", "ganarte", "termines", "controlándote", "cuesta"}
GREEN_W = {"felicidades", "funciona", "poco", "ojos", "revisa", "sabías", "comentarios",
           "dinero", "sin", "filtro", "cuenta", "sígueme"}


def norm(t):
    return t.lower().strip("¿?¡!.,:;…").replace("...", "")


for i, w in enumerate(words):
    n = norm(w["text"])
    nxt = norm(words[i + 1]["text"]) if i + 1 < len(words) else ""
    if n == "más":
        w["col"] = RED if nxt == "de" else GREEN
    elif n in RED_W:
        w["col"] = RED
    elif n in GREEN_W:
        w["col"] = GREEN
    else:
        w["col"] = WHITE
    w["n"] = n

# agrupar en bloques de máx 3 palabras / ~18 caracteres, cortando en puntuación
chunks = []
cur = []
for i, w in enumerate(words):
    cur.append(w)
    txt = " ".join(x["text"] for x in cur)
    end_p = w["text"][-1] in ".,:?…" or w["text"].endswith("...")
    nxt = words[i + 1] if i + 1 < len(words) else None
    gap = (nxt["start"] - w["end"]) if nxt else 9
    nxt_len = len(txt) + (len(nxt["text"]) + 1 if nxt else 0)
    weak = norm(w["text"]) in {"el", "de", "la", "en", "un", "tu", "te", "se", "que", "a", "los", "y", "con", "por", "lo", "sin", "del", "una", "no", "va"}
    if end_p or gap > 0.35 or ((len(cur) >= 3 or nxt_len > 19) and not (weak and len(cur) < 4 and nxt_len <= 24)):
        chunks.append(cur)
        cur = []
if cur:
    chunks.append(cur)
for k, c in enumerate(chunks):
    c_start = c[0]["start"] - 0.05
    c_end = chunks[k + 1][0]["start"] - 0.05 if k + 1 < len(chunks) else DUR
    c_end = min(c_end, c[-1]["end"] + 0.9)
    chunks[k] = {"words": c, "start": c_start, "end": c_end}


def sub_text(w):
    t = w["text"].upper()
    return t


# ---------------- sprites de texto (cache) ----------------
@lru_cache(None)
def text_sprite(text, fpath, size, fill, stroke=0, stroke_fill=(0, 0, 0), glow=None, glow_r=18, tracking=0):
    f = font(fpath, size)
    pad = stroke + (glow_r * 3 if glow else 0) + 8
    if tracking:
        widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else size * 0.3 for ch in text]
        tw = int(sum(f.getlength(ch) for ch in text) + tracking * (len(text) - 1))
    else:
        tw = int(f.getlength(text))
    asc, desc = f.getmetrics()
    th = asc + desc
    img = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if tracking:
        x = pad
        for ch in text:
            d.text((x, pad), ch, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=stroke_fill + (255,))
            x += f.getlength(ch) + tracking
    else:
        d.text((pad, pad), text, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    if glow:
        a = img.split()[3]
        g = Image.new("RGBA", img.size, glow + (0,))
        g.putalpha(a.filter(ImageFilter.GaussianBlur(glow_r * 0.7)).point(lambda v: min(255, int(v * 1.1))))
        g2 = Image.new("RGBA", img.size, glow + (0,))
        g2.putalpha(a.filter(ImageFilter.GaussianBlur(glow_r * 2.2)).point(lambda v: min(255, int(v * 0.7))))
        out = Image.new("RGBA", img.size, (0, 0, 0, 0))
        out.alpha_composite(g2)
        out.alpha_composite(g)
        if fill == glow and stroke == 0:
            # núcleo de neón más claro para que se lea
            core = Image.new("RGBA", img.size, tuple(min(255, c + 70) for c in fill) + (0,))
            core.putalpha(img.split()[3])
            img = core
        out.alpha_composite(img)
        img = out
    return img


def put(layer, spr, cx, cy, alpha=1.0, scale=1.0, angle=0.0):
    if alpha <= 0.003:
        return
    s = spr
    if scale != 1.0:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if angle:
        s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = s.split()[3].point(lambda v: int(v * alpha))
        s = s.copy()
        s.putalpha(a)
    x, y = int(cx - s.width / 2), int(cy - s.height / 2)
    layer.alpha_composite(s, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def text(layer, s, cx, cy, size, fill=WHITE, fpath=F_BLACK, alpha=1, scale=1, glow=None, stroke=0, glow_r=18, angle=0, tracking=0):
    spr = text_sprite(s, fpath, size, fill, stroke, (0, 0, 0), glow, glow_r, tracking)
    put(layer, spr, cx, cy, alpha, scale, angle)


def glow_line(d, pts, col, width, alpha=1.0, glow=True):
    if len(pts) < 2:
        return
    if glow:
        for wd, a in ((width * 5, 22), (width * 3, 45), (width * 2, 80)):
            d.line(pts, fill=col + (int(a * alpha),), width=int(wd), joint="curve")
    d.line(pts, fill=col + (int(255 * alpha),), width=int(width), joint="curve")


def glow_rect(d, box, col, radius=12, alpha=1.0, glow=True, fill=True):
    x0, y0, x1, y1 = box
    if glow:
        for g, a in ((26, 18), (16, 32), (8, 60)):
            d.rounded_rectangle((x0 - g, y0 - g, x1 + g, y1 + g), radius + g, fill=col + (int(a * alpha),))
    d.rounded_rectangle(box, radius, fill=col + (int(255 * alpha),) if fill else None)


# ---------------- sprites estáticos ----------------
def radial(size, center, radius, col, power=2.0, amp=1.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** power * amp
    return a


def make_bg(dark=True):
    BW, BH = 1280, 2200
    if dark:
        base = np.zeros((BH, BW, 3), np.float32) + np.array(BG_DARK, np.float32)
        a = radial((BW, BH), (BW * 0.5, BH * 0.42), 1250, None, 2.0, 0.55)
        base += a[..., None] * np.array([20, 95, 55], np.float32)
        a2 = radial((BW, BH), (BW * 0.15, BH * 0.1), 900, None, 2.2, 0.35)
        base += a2[..., None] * np.array([10, 70, 40], np.float32)
        gridc = (40, 70, 52)
    else:
        base = np.zeros((BH, BW, 3), np.float32) + np.array(BONE, np.float32)
        a = radial((BW, BH), (BW * 0.5, BH * 0.4), 1300, None, 2.0, 1.0)
        base += a[..., None] * np.array([6, 8, 8], np.float32)
        base -= (1 - radial((BW, BH), (BW * 0.5, BH * 0.5), 1500, None, 1.0, 1.0))[..., None] * np.array([22, 24, 20], np.float32)
        gridc = (226, 222, 212)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x in range(0, BW, 80):
        d.line([(x, 0), (x, BH)], fill=gridc, width=2)
    for y in range(0, BH, 80):
        d.line([(0, y), (BW, y)], fill=gridc, width=2)
    # números de fondo tipo terminal (desenfocados = profundidad)
    rnd = random.Random(7 if dark else 8)
    f = font(F_MONO, 34)
    for _ in range(70):
        x, y = rnd.randint(0, BW), rnd.randint(0, BH)
        s = rnd.choice(["+2.4%", "-0.8%", "22.00", "1.024", "$ 80", "APR", "0.018", "-12.5", "4.000", "MIN"])
        c = (50, 110, 75) if dark else (205, 200, 190)
        d.text((x, y), s, font=f, fill=c)
    img = img.filter(ImageFilter.GaussianBlur(5))
    return img


def make_beam():
    a = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # haz diagonal desde arriba-izquierda
    ang = math.radians(28)
    dist = np.abs((xx - 200) * math.cos(ang) - (yy + 300) * math.sin(ang) * 0.0 - (xx * 0) )
    # línea: x' = (x-200) - tan(ang)*(y)
    dist = np.abs((xx - 160) - math.tan(ang) * yy) / (1 + yy / 1400)
    a = np.clip(1 - dist / 260, 0, 1) ** 2 * np.clip(1 - yy / 2000, 0, 1)
    return a


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    return np.clip(1 - 0.62 * np.clip(d - 0.45, 0, 1.2) ** 1.6, 0.25, 1).astype(np.float32)


def make_leak():
    a = radial((900, 900), (450, 450), 450, None, 2.2, 1.0)
    return a


def make_grain(n=8):
    rng = np.random.default_rng(3)
    out = []
    for _ in range(n):
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        g = np.array(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
        out.append(g / 40.0)
    return out


def blurred_dot(r, col, blur):
    s = int(r * 2 + blur * 6)
    im = Image.new("RGBA", (s, s), col + (0,))
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=255)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(blur)))
    return im


def make_logo(size):
    return Image.open(os.path.join(HERE, "logo_dinero_sin_filtro.png")).convert("RGBA").resize((size, size), Image.LANCZOS)


# ---------------- tarjeta de cristal ----------------
CW, CH = 760, 470


def make_card():
    im = Image.new("RGBA", (CW + 60, CH + 60), (0, 0, 0, 0))
    o = 30
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((o, o, o + CW, o + CH), 38, fill=255)
    # cuerpo de cristal con degradado
    yy, xx = np.mgrid[0:im.height, 0:im.width].astype(np.float32)
    g = 0.10 + 0.20 * (1 - (xx + yy) / (im.width + im.height))
    body = np.zeros((im.height, im.width, 4), np.float32)
    body[..., 0:3] = np.array([200, 245, 220], np.float32)
    body[..., 3] = g * 255
    body = Image.fromarray(body.clip(0, 255).astype(np.uint8), "RGBA")
    a = ImageChops.multiply(body.split()[3], m)
    body.putalpha(a)
    im.alpha_composite(body)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((o, o, o + CW, o + CH), 38, outline=(255, 255, 255, 150), width=3)
    d.rounded_rectangle((o + 6, o + 6, o + CW - 6, o + CH - 6), 33, outline=(255, 255, 255, 40), width=2)
    # chip
    cx0, cy0 = o + 70, o + 150
    d.rounded_rectangle((cx0, cy0, cx0 + 118, cy0 + 88), 16, fill=(190, 190, 185, 230), outline=(120, 120, 120, 255), width=3)
    for k in range(1, 3):
        d.line([(cx0 + k * 39, cy0 + 6), (cx0 + k * 39, cy0 + 82)], fill=(120, 120, 120, 255), width=3)
    d.line([(cx0 + 6, cy0 + 44), (cx0 + 112, cy0 + 44)], fill=(120, 120, 120, 255), width=3)
    # sin contacto
    for k in range(3):
        r = 18 + k * 16
        d.arc((o + 230 - r, o + 194 - r, o + 230 + r, o + 194 + r), -50, 50, fill=(255, 255, 255, 200), width=5)
    d.text((o + 70, o + 60), "TARJETA DE CRÉDITO", font=font(F_XB, 34), fill=(255, 255, 255, 235))
    d.text((o + 70, o + 290), "••••  ••••  ••••  2026", font=font(F_MONO, 50), fill=(255, 255, 255, 240))
    d.text((o + 70, o + 375), "TITULAR", font=font(F_BOLD, 26), fill=(255, 255, 255, 170))
    d.text((o + CW - 210, o + 375), "VENCE 12/30", font=font(F_BOLD, 26), fill=(255, 255, 255, 170))
    # punto verde de marca propia (no es un banco)
    d.ellipse((o + CW - 110, o + 50, o + CW - 60, o + 100), fill=GREEN + (230,))
    return im, m


def card_frame(t, redness=0.0, shine=0.0):
    base, mask = CARD
    im = base.copy()
    if redness > 0:
        tint = Image.new("RGBA", im.size, RED + (int(110 * redness),))
        tint.putalpha(ImageChops.multiply(tint.split()[3], mask))
        im.alpha_composite(tint)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((30, 30, 30 + CW, 30 + CH), 38, outline=RED + (int(255 * redness),), width=5)
    # brillo que barre
    x = int(lerp(-500, im.width + 200, (shine % 1.0)))
    band = Image.new("L", im.size, 0)
    ImageDraw.Draw(band).polygon([(x, 0), (x + 120, 0), (x - 160, im.height), (x - 280, im.height)], fill=120)
    band = band.filter(ImageFilter.GaussianBlur(18))
    band = ImageChops.multiply(band, mask)
    wl = Image.new("RGBA", im.size, (255, 255, 255, 0))
    wl.putalpha(band)
    im.alpha_composite(wl)
    return im


# ---------------- sello ----------------
@lru_cache(None)
def stamp_sprite(lines, size=92, col=RED):
    lines = lines.split("|")
    f = font(F_BLACK, size)
    tw = max(int(f.getlength(l)) for l in lines)
    lh = int(size * 1.08)
    pw, ph = tw + 110, lh * len(lines) + 80
    pad = 80
    im = Image.new("RGBA", (pw + pad * 2, ph + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + pw, pad + ph), 22, outline=col + (255,), width=12)
    d.rounded_rectangle((pad + 20, pad + 20, pad + pw - 20, pad + ph - 20), 12, outline=col + (255,), width=4)
    for i, l in enumerate(lines):
        d.text((pad + pw / 2, pad + 40 + lh * i + lh / 2), l, font=f, fill=col + (255,), anchor="mm")
    # textura de sello (huecos)
    rnd = np.random.default_rng(len(lines) * 13 + size)
    a = np.array(im.split()[3], np.float32)
    holes = rnd.random(a.shape) < 0.035
    holes = np.array(Image.fromarray((holes * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    a = a * (1 - holes * 0.85)
    core = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    im.putalpha(core)
    g = Image.new("RGBA", im.size, col + (0,))
    g.putalpha(core.filter(ImageFilter.GaussianBlur(22)).point(lambda v: min(255, int(v * 1.6))))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(im)
    return out


def draw_stamp(layer, txt, cx, cy, t0, t, size=92, angle=-8):
    t = REAL_T[0]
    if t < t0:
        return
    k = clamp((t - t0) / 0.16)
    sc = lerp(1.9, 1.0, ease(k))
    al = clamp(k * 1.6)
    put(layer, stamp_sprite(txt, size), cx, cy, al, sc, angle)


# ---------------- curvas de deuda ----------------
def amort(payment_fn, months_max=150):
    b = 2000.0
    out = [b]
    for m in range(months_max):
        i = b * 0.22 / 12
        p = min(payment_fn(b, i), b + i)
        b = b + i - p
        out.append(max(b, 0))
    return out


CURVE_MIN = amort(lambda b, i: max(i + b * 0.01, 25))
CURVE_MAS = amort(lambda b, i: 100)


# ---------------- partículas ----------------
rnd = random.Random(11)
FG_PARTS = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice([18, 26, 34, 44]), rnd.uniform(-12, 12), rnd.uniform(-30, -8), rnd.uniform(0, 6.28)) for _ in range(16)]
MID_PARTS = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice([4, 6, 8]), rnd.uniform(-6, 6), rnd.uniform(-22, -6)) for _ in range(40)]

CONF = []
rc = random.Random(5)
for _ in range(150):
    CONF.append(dict(x=rc.uniform(-40, W + 40), y=rc.uniform(-500, -40), vx=rc.uniform(-90, 90), vy=rc.uniform(260, 520),
                     rs=rc.uniform(-7, 7), ph=rc.uniform(0, 6.28), w=rc.uniform(14, 26), h=rc.uniform(8, 14),
                     c=rc.choice([GREEN, (255, 255, 255), (240, 200, 70), (120, 220, 160)])))

# ---------------- escenas (tiempos sincronizados a la voz) ----------------
SCENES = [  # (inicio, fin, nombre, oscuro)
    (0.00, 8.45, "gancho", True),
    (8.45, 15.64, "trampa", True),
    (15.64, 23.72, "ejemplo", True),
    (23.72, 32.60, "cifra", True),
    (32.60, 44.34, "consejo", False),
    (44.34, 48.60, "pregunta", True),
    (48.60, DUR, "cierre", True),
]
FREEZES = [(14.48, 15.55), (30.80, 32.50)]  # congelados con sello
FLASHES = [0.0, 4.56, 14.48, 22.52, 30.80] + [s[0] for s in SCENES[1:]]


REAL_T = [0.0]


def scene_at(t):
    for s in SCENES:
        if s[0] <= t < s[1]:
            return s
    return SCENES[-1]


def anim_time(t):
    """tiempo de animación con congelados."""
    for a, b in FREEZES:
        if a <= t < b:
            return a
    return t


# ---------- dibujo de cada escena (capa media) ----------
def sc_gancho(L, t):
    d = ImageDraw.Draw(L)
    red = ease((t - 3.0) / 1.2)
    # tarjeta
    ci = ease(t / 0.5)
    card = card_frame(t, redness=red, shine=t * 0.45)
    ang = math.sin(t * 1.3) * 3.0
    put(L, card, W / 2, lerp(1150, 930, ci), alpha=ci, scale=lerp(0.7, 1.0, back(t / 0.6)), angle=ang)
    # PAGO MÍNIMO
    if t >= 0.45:
        k = back((t - 0.45) / 0.35)
        col = lerpc(WHITE, RED, red)
        text(L, "PAGO MÍNIMO", W / 2, 1330, 124, fill=col, glow=RED if red > 0.5 else GREEN, scale=k, alpha=clamp((t - 0.45) * 5), glow_r=16)
    # confeti
    if t >= 2.38:
        tc = t - 2.38
        cc = ease((tc - 0.6) / 1.0)
        for p in CONF:
            y = p["y"] + p["vy"] * tc + 40 * tc * tc
            if y > H + 50:
                continue
            x = p["x"] + p["vx"] * tc + 30 * math.sin(tc * 3 + p["ph"])
            a = p["rs"] * tc + p["ph"]
            ww, hh = p["w"] / 2, p["h"] / 2 * abs(math.cos(tc * 4 + p["ph"]))
            pts = [(x + ww * math.cos(a) - hh * math.sin(a), y + ww * math.sin(a) + hh * math.cos(a)) for ww, hh in ((ww, hh), (-ww, hh), (-ww, -hh), (ww, -hh))]
            col = lerpc(p["c"], RED, cc)
            d.polygon(pts, fill=col + (235,))
    # sello
    draw_stamp(L, "EL BANCO GANA", W / 2, 640, 4.56, t, size=100, angle=-9)
    # contador de meses: "y lo vas a seguir pagando por años"
    if t >= 6.15:
        k = clamp((t - 6.15) / 2.1)
        mes = 1 + int(ease_io(k) * 59)
        al = clamp((t - 6.15) * 4) * (1 - clamp((t - 8.25) * 6))
        text(L, "PAGANDO…", W / 2, 1500, 52, fill=GRAY, fpath=F_XB, alpha=al)
        text(L, f"MES {mes:02d}", W / 2, 1590, 96, fill=RED, fpath=F_MONO, glow=RED, alpha=al, glow_r=12)


def sc_trampa(L, t):
    d = ImageDraw.Draw(L)
    lt = t - 8.45
    ci = ease(lt / 0.5)
    card = card_frame(t, redness=0.35, shine=t * 0.45)
    put(L, card, W / 2, lerp(1100, 760, ci), alpha=ci, scale=0.82, angle=math.sin(t) * 2)
    # pago (moneda) entra a la tarjeta
    if 8.6 <= t < 9.9:
        k = ease_io((t - 8.6) / 1.1)
        y = lerp(1750, 790, k)
        sc = lerp(1.0, 0.35, clamp((k - 0.7) / 0.3))
        r = 88 * sc
        for g, a in ((30, 30), (16, 60)):
            d.ellipse((W / 2 - r - g, y - r - g, W / 2 + r + g, y + r + g), fill=GREEN + (a,))
        d.ellipse((W / 2 - r, y - r, W / 2 + r, y + r), fill=GREEN + (255,))
        text(L, "$", W / 2, y - 4, int(110 * sc) + 1, fill=WHITE)
        text(L, "TU PAGO", W / 2, y + r + 40, 44, fill=WHITE, fpath=F_XB, alpha=1 - clamp((k - 0.6) * 3))
    # "nunca termines" → símbolo de bucle
    if 10.35 <= t < 11.5:
        al = clamp((t - 10.35) * 5) * (1 - clamp((t - 11.2) * 4))
        text(L, "∞", W / 2, 1180, 190, fill=RED, fpath=F_MONO, glow=RED, alpha=al, glow_r=14)
    # barra dividida
    if t >= 11.45:
        bx0, bx1, by, bh = 100, W - 100, 1180, 130
        fill_k = ease((t - 11.45) / 1.6)
        d.rounded_rectangle((bx0, by, bx1, by + bh), 24, fill=(30, 32, 30, 230), outline=(80, 90, 85, 255), width=3)
        total = (bx1 - bx0 - 12) * fill_k
        redw = total * 0.93
        x0 = bx0 + 6
        if redw > 4:
            glow_rect(d, (x0, by + 6, x0 + redw, by + bh - 6), RED, 18)
        if total - redw > 2:
            d.rounded_rectangle((x0 + redw + 4, by + 6, x0 + total, by + bh - 6), 10, fill=GREEN + (255,))
        if t >= 13.05:
            k = back((t - 13.05) / 0.3)
            text(L, "INTERESES", bx0 + (bx1 - bx0) * 0.44, by + bh / 2, 72, fill=WHITE, scale=k)
        if t >= 13.95:
            k = ease((t - 13.95) / 0.3)
            gx = x0 + total - 18
            d.line([(gx, by + bh + 10), (gx, by + bh + 120 * k)], fill=GREEN + (255,), width=6)
            d.polygon([(gx, by + bh + 8), (gx - 16, by + bh + 34), (gx + 16, by + bh + 34)], fill=GREEN + (255,))
            text(L, "TU DEUDA", gx - 120, by + bh + 170, 64, fill=GREEN, alpha=k, glow=GREEN, glow_r=10)
    # freeze
    if t >= 14.48:
        draw_stamp(L, "TU DEUDA|APENAS SE MUEVE", W / 2, 1650, 14.48, t, size=82, angle=-6)


def calendar(L, cx, cy, label, big, t_flip, t, red=False):
    d = ImageDraw.Draw(L)
    w, h = 300, 300
    k = clamp((t - t_flip) / 0.12)
    sy = abs(math.cos(k * math.pi)) if k < 1 else 1
    sy = max(sy, 0.08)
    x0, y0 = cx - w / 2, cy - h / 2
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 26, fill=(245, 245, 240, 255))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 78), 26, fill=RED + (255,))
    d.rectangle((x0, y0 + 50, x0 + w, y0 + 78), fill=RED + (255,))
    for rx in (x0 + 80, x0 + w - 80):
        d.rounded_rectangle((rx - 9, y0 - 24, rx + 9, y0 + 26), 8, fill=(60, 60, 60, 255))
    text(L, label, cx, y0 + 40, 40, fill=WHITE, fpath=F_XB)
    spr = text_sprite(big, F_MONO, 130 if len(big) < 3 else 110, RED if red else BLACK)
    spr = spr.resize((spr.width, max(1, int(spr.height * sy))), Image.BICUBIC)
    put(L, spr, cx, y0 + 78 + (h - 78) / 2)


def debt_chart(L, box, curves, t0, t1, t, light=False, labels=None, months=139):
    d = ImageDraw.Draw(L)
    x0, y0, x1, y1 = box
    axc = (60, 60, 60, 255) if light else (120, 135, 125, 255)
    d.line([(x0, y0), (x0, y1), (x1, y1)], fill=axc, width=4)
    for gy in range(1, 4):
        yy = y1 - (y1 - y0) * gy / 4
        d.line([(x0 + 4, yy), (x1, yy)], fill=(axc[0], axc[1], axc[2], 60), width=2)
    k = ease_io((t - t0) / (t1 - t0))
    for ci, (curve, col) in enumerate(curves):
        n = max(2, int(months * k))
        pts = []
        for m in range(0, n + 1):
            v = curve[m] if m < len(curve) else 0
            px = x0 + (x1 - x0) * m / months
            py = y1 - (y1 - y0) * (v / 2000.0) * 0.92
            pts.append((px, py))
        glow_line(d, pts, col, 9, glow=not light)
        if light:
            d.line(pts, fill=col + (255,), width=11, joint="curve")
        hx, hy = pts[-1]
        d.ellipse((hx - 14, hy - 14, hx + 14, hy + 14), fill=col + (255,))
        if labels and k > 0.15:
            lab, ly_off = labels[ci]
            lx, ly = labels_pos(pts, ly_off)
            text(L, lab, lx, ly, 48, fill=col, alpha=clamp((k - 0.15) * 4), fpath=F_BLACK)


def labels_pos(pts, off):
    i = min(len(pts) - 1, int(len(pts) * 0.55))
    return min(max(pts[i][0], 260), W - 260), pts[i][1] + off


def sc_ejemplo(L, t):
    d = ImageDraw.Draw(L)
    # contador deuda
    if t >= 16.4:
        k = ease((t - 16.4) / 0.6)
        al = clamp((t - 16.4) * 5)
        text(L, "DEUDA", 290, 600, 46, fill=GRAY, fpath=F_XB, alpha=al)
        text(L, fmt_money(2000 * k), 290, 700, 124, fill=WHITE, fpath=F_MONO, alpha=al, glow=RED, glow_r=10)
    if t >= 18.25:
        k = ease((t - 18.25) / 0.55)
        al = clamp((t - 18.25) * 5)
        text(L, "INTERÉS", 800, 600, 46, fill=GRAY, fpath=F_XB, alpha=al)
        text(L, f"{int(round(22 * k))}%", 800, 700, 124, fill=RED, fpath=F_MONO, alpha=al, glow=RED, glow_r=12)
    # calendario
    if t >= 19.9:
        ci = back((t - 19.9) / 0.35)
        if t < 20.24:
            calendar(L, W / 2, 1010, "AÑO", "1", 99, t)
        elif t < 22.5:
            yr = 1 + int((t - 20.24) / (22.5 - 20.24) * 9.999)
            tf = 20.24 + (yr - 1) * (22.5 - 20.24) / 10
            calendar(L, W / 2, 1010, "AÑO", str(yr), tf, t)
        elif t < 22.52:
            calendar(L, W / 2, 1010, "AÑOS", "10+", 22.5, t, red=True)
    if t >= 22.52:
        draw_stamp(L, "10+ AÑOS", W / 2, 1010, 22.52, t, size=120, angle=-7)
    # línea de deuda
    if t >= 19.4:
        text(L, "SALDO DE TU DEUDA", 330, 1260, 40, fill=GRAY, fpath=F_XB, alpha=clamp((t - 19.4) * 4))
        debt_chart(L, (110, 1310, W - 90, 1690), [(CURVE_MIN, RED)], 19.5, 23.6, t, months=139)
        text(L, "AÑOS →", W - 170, 1730, 36, fill=GRAY, fpath=F_XB, alpha=clamp((t - 19.4) * 4))


def sc_cifra(L, t):
    d = ImageDraw.Draw(L)
    if t >= 24.75:
        al = clamp((t - 24.75) * 5)
        k = ease((t - 24.75) / 0.45)
        text(L, "PRESTADO", W / 2, 640, 56, fill=GRAY, fpath=F_XB, alpha=al)
        text(L, fmt_money(2000 * k), W / 2, 760, 150, fill=GREEN, fpath=F_MONO, alpha=al, glow=GREEN, glow_r=10)
    if t >= 25.7:
        k = ease((t - 25.7) / 0.3)
        d.line([(W / 2, 860), (W / 2, 860 + 110 * k)], fill=(200, 200, 200, 255), width=8)
        if k >= 1:
            d.polygon([(W / 2 - 26, 960), (W / 2 + 26, 960), (W / 2, 995)], fill=(200, 200, 200, 255))
    if t >= 26.0:
        al = clamp((t - 26.0) * 5)
        k = ease_io((t - 26.0) / 1.3)
        v = 2000 + 1950 * k
        text(L, "PAGADO", W / 2, 1060, 56, fill=GRAY, fpath=F_XB, alpha=al)
        if k < 1:
            text(L, fmt_money(v), W / 2, 1185, 150, fill=RED, fpath=F_MONO, alpha=al, glow=RED, glow_r=14)
        else:
            text(L, "CASI $4.000", W / 2, 1185, 116, fill=RED, fpath=F_MONO, glow=RED, glow_r=16,
                 scale=lerp(1.25, 1.0, ease((t - 27.3) / 0.2)))
    if 29.8 <= t:
        al = clamp((t - 29.8) * 5)
        text(L, "PAGO BAJITO", W / 2, 1360, 78, fill=GREEN, alpha=al)
        if t >= 30.1:
            k = ease((t - 30.1) / 0.25)
            d.line([(W / 2 - 280, 1370), (W / 2 - 280 + 560 * k, 1350)], fill=RED + (255,), width=14)
    draw_stamp(L, "TE ALQUILA|TU PROPIA DEUDA", W / 2, 1620, 30.8, t, size=84, angle=-6)


def statement(L, cx, cy, t):
    d = ImageDraw.Draw(L)
    w, h = 560, 470
    x0, y0 = cx - w / 2, cy - h / 2
    for g, a in ((18, 14), (9, 22)):
        d.rounded_rectangle((x0 - g + 8, y0 - g + 14, x0 + w + g + 8, y0 + h + g + 14), 22 + g, fill=(0, 0, 0, a))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 22, fill=(255, 255, 255, 255), outline=(210, 205, 195, 255), width=3)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 84), 22, fill=BLACK + (255,))
    d.rectangle((x0, y0 + 60, x0 + w, y0 + 84), fill=BLACK + (255,))
    text(L, "ESTADO DE CUENTA", cx, y0 + 44, 40, fill=WHITE, fpath=F_BLACK)
    for i in range(4):
        yy = y0 + 130 + i * 52
        d.rounded_rectangle((x0 + 40, yy, x0 + 40 + [380, 300, 420, 260][i], yy + 20), 10, fill=(215, 212, 205, 255))
    # línea clave
    hl = clamp((t - 39.9) / 0.4)
    yk = y0 + 352
    if hl > 0:
        d.rounded_rectangle((x0 + 24, yk - 34, x0 + 24 + (w - 48) * hl, yk + 34), 12, fill=(255, 226, 120, 255))
    text(L, "PAGANDO SOLO EL MÍNIMO:", cx, yk - 4, 34, fill=BLACK, fpath=F_BLACK)
    text(L, "TIEMPO Y COSTO TOTAL", cx, yk + 58, 30, fill=RED, fpath=F_XB, alpha=clamp((t - 40.5) * 4))
    # lupa
    k = ease_io((t - 38.2) / 1.6)
    lx = lerp(cx + 300, cx + 262, k) + math.sin(t * 2) * 10
    ly = lerp(y0 + 160, yk + 30, k)
    pulse = 1 + 0.08 * math.sin(max(0, t - 42.3) * 9) * clamp(43.6 - t)
    r = 92 * pulse
    d.line([(lx + r * 0.7, ly + r * 0.7), (lx + r * 1.6, ly + r * 1.6)], fill=BLACK + (255,), width=26)
    d.ellipse((lx - r, ly - r, lx + r, ly + r), outline=BLACK + (255,), width=16)
    d.ellipse((lx - r + 10, ly - r + 10, lx + r - 10, ly + r - 10), fill=(180, 230, 205, 60))


def sc_consejo(L, t):
    d = ImageDraw.Draw(L)
    if t >= 33.3:
        k = back((t - 33.3) / 0.35)
        text(L, "LO QUE SÍ FUNCIONA", W / 2, 560, 76, fill=GREEN, scale=k)
    if t >= 34.2:
        text(L, "SALDO DE TU DEUDA", 300, 660, 36, fill=GRAY, fpath=F_XB, alpha=clamp((t - 34.2) * 4))
        debt_chart(L, (110, 700, W - 90, 1140), [(CURVE_MIN, RED), (CURVE_MAS, GREEN)], 34.3, 37.4, t,
                   light=True, labels=[("SOLO EL MÍNIMO", -60), ("UN POCO MÁS", 40)], months=139)
    if t >= 37.6:
        ci = back((t - 37.6) / 0.4)
        statement(L, W / 2, lerp(1700, 1470, ease((t - 37.6) / 0.5)), t)


def comment_icon(L, cx, cy, t, t0):
    d = ImageDraw.Draw(L)
    k = back((t - t0) / 0.4)
    bob = math.sin(t * 5) * 8
    w, h = 300 * k, 210 * k
    if k <= 0.02:
        return
    x0, y0 = cx - w / 2, cy - h / 2 + bob
    for g, a in ((24, 25), (12, 50)):
        d.rounded_rectangle((x0 - g, y0 - g, x0 + w + g, y0 + h + g), 50 + g, fill=GREEN + (a,))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 50, fill=GREEN + (255,))
    d.polygon([(x0 + w * 0.22, y0 + h - 4), (x0 + w * 0.18, y0 + h + 60 * k), (x0 + w * 0.42, y0 + h - 4)], fill=GREEN + (255,))
    for i in range(3):
        ph = (t * 3 - i * 0.35) % 1.0
        r = 20 * k * (1 + 0.35 * math.sin(ph * math.pi))
        dx = cx + (i - 1) * 80 * k
        d.ellipse((dx - r, cy + bob - r, dx + r, cy + bob + r), fill=WHITE + (255,))


def sc_pregunta(L, t):
    lines = ["¿SABÍAS", "CUÁNTO TE", "CUESTA?"]
    for i, l in enumerate(lines):
        t0 = 44.4 + i * 0.25
        if t >= t0:
            text(L, l, W / 2, 760 + i * 150, 140, fill=GREEN, glow=GREEN, glow_r=14, scale=back((t - t0) / 0.35), alpha=clamp((t - t0) * 6))
    if t >= 45.5:
        comment_icon(L, W / 2, 1370, t, 45.5)
    if t >= 47.1:
        al = clamp((t - 47.1) * 4)
        text(L, "CUÉNTAMELO EN LOS COMENTARIOS", W / 2, 1600, 46, fill=WHITE, fpath=F_XB, alpha=al)


def sc_cierre(L, t):
    k = back((t - 48.6) / 0.5)
    lg = LOGO_BIG
    put(L, lg, W / 2, 900, alpha=clamp((t - 48.6) * 4), scale=k * (1 + 0.02 * math.sin(t * 2)))
    if t >= 49.2:
        al = clamp((t - 49.2) * 4)
        text(L, "DINERO", W / 2, 1230, 130, fill=WHITE, alpha=al, scale=back((t - 49.2) / 0.35))
        text(L, "SIN FILTRO", W / 2, 1350, 70, fill=GREEN, fpath=F_XB, alpha=al, tracking=14)
    # fundido a negro en el último medio segundo
    return


SCENE_FN = {"gancho": sc_gancho, "trampa": sc_trampa, "ejemplo": sc_ejemplo, "cifra": sc_cifra,
            "consejo": sc_consejo, "pregunta": sc_pregunta, "cierre": sc_cierre}


# ---------------- subtítulos ----------------
def draw_subs(F, t):
    for c in chunks:
        if c["start"] <= t < c["end"]:
            ws = c["words"]
            f = font(F_BLACK, 92)
            parts = [sub_text(w) for w in ws]
            sp = f.getlength(" ")
            widths = [f.getlength(p) for p in parts]
            total = sum(widths) + sp * (len(parts) - 1)
            scale = min(1.0, 980 / total)
            kin = ease((t - c["start"]) / 0.12)
            x = W / 2 - total * scale / 2
            for w, p, wd in zip(ws, parts, widths):
                active = w["start"] - 0.05 <= t
                col = w["col"]
                if not active:
                    col = (200, 200, 200)
                glow = RED if w["col"] == RED else (GREEN if w["col"] == GREEN else None)
                spr = text_sprite(p, F_BLACK, int(92 * scale), col, 9, (0, 0, 0), glow if active else None, 10)
                pop = 1.0
                if active:
                    pop = lerp(1.10, 1.0, ease((t - w["start"] + 0.05) / 0.14))
                put(F, spr, x + wd * scale / 2, 330 - (1 - kin) * 30, alpha=kin * (1.0 if active else 0.85), scale=pop)
                x += (wd + sp) * scale
            break


# ---------------- composición de un fotograma ----------------
def render_frame(fi):
    t = fi / FPS
    sc = scene_at(t)
    dark = sc[3]
    ta = anim_time(t)
    frozen = ta != t
    # cámara (siempre en movimiento salvo congelado)
    tc = ta
    camx = math.sin(tc * 0.35) * 26 + math.sin(tc * 0.9) * 6
    camy = math.cos(tc * 0.28) * 30
    zoom = 1.035 + 0.025 * math.sin(tc * 0.22)
    for a, b in FREEZES:
        if a <= t < b + 0.4:
            zoom += 0.06 * ease((t - a) / 0.15) * (1 - clamp((t - b) / 0.4))
    for s in SCENES:
        if s[0] <= t < s[0] + 0.5:
            zoom += 0.05 * (1 - ease((t - s[0]) / 0.5))
    # capa 1: fondo (paralaje lento)
    bg = BG_DARK_IMG if dark else BG_LIGHT_IMG
    ox = int((bg.width - W) / 2 - camx * 0.4)
    oy = int((bg.height - H) / 2 - camy * 0.4 + (tc * 6) % 80 * 0)
    frame = bg.crop((ox, oy, ox + W, oy + H)).convert("RGB")
    arr = np.asarray(frame, np.float32).copy()
    # haz de luz
    if dark:
        beam_a = 0.20 + 0.06 * math.sin(t * 0.8)
        arr += BEAM[..., None] * beam_a * np.array([90, 200, 140], np.float32)
    else:
        arr += BEAM[..., None] * 0.10 * np.array([255, 250, 235], np.float32)
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # partículas medias (detrás de los gráficos, ligeramente desenfocadas)
    for (x, y, r, vx, vy) in MID_PARTS:
        px = (x + vx * t - camx * 0.7) % W
        py = (y + vy * t - camy * 0.7) % H
        spr = DOT_MID_D[r] if dark else DOT_MID_L[r]
        frame.alpha_composite(spr, (int(px), int(py)))
    # capa 2: gráficos de la escena (con cámara)
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    REAL_T[0] = t
    SCENE_FN[sc[2]](L, ta)
    cx, cy = W / 2, H / 2
    a = 1 / zoom
    L = L.transform((W, H), Image.AFFINE, (a, 0, cx - a * cx - camx * a, 0, a, cy - a * cy - camy * a), resample=Image.BICUBIC)
    frame.alpha_composite(L)
    # capa 3: primer plano (bokeh desenfocado, paralaje rápido)
    for (x, y, r, vx, vy, ph) in FG_PARTS:
        px = (x + vx * t - camx * 1.8) % (W + 200) - 100
        py = (y + vy * t - camy * 1.8) % (H + 200) - 100
        spr = DOT_FG_D[r] if dark else DOT_FG_L[r]
        frame.alpha_composite(spr, (int(px), int(py)))
    arr = np.asarray(frame.convert("RGB"), np.float32).copy()
    # light leaks verdes
    lk = 0.22 if dark else 0.10
    for j, (sx, sy, sp) in enumerate(((0.1, 0.15, 0.31), (0.9, 0.7, 0.23))):
        lx = int(W * sx + math.sin(t * sp + j) * 260) - 450
        ly = int(H * sy + math.cos(t * sp * 1.3 + j) * 360) - 450
        x0, y0 = max(0, lx), max(0, ly)
        x1, y1 = min(W, lx + 900), min(H, ly + 900)
        if x1 > x0 and y1 > y0:
            a_ = LEAK[y0 - ly:y1 - ly, x0 - lx:x1 - lx] * (lk * (0.7 + 0.3 * math.sin(t * 1.7 + j)))
            arr[y0:y1, x0:x1] += a_[..., None] * np.array([60, 230, 140], np.float32)
    # transiciones: barrido + flash
    for s in SCENES[1:]:
        dt = t - s[0]
        if -0.22 <= dt < 0.22:
            k = (dt + 0.22) / 0.44
            bx = int(lerp(-W * 0.6, W * 1.6, k))
            band = 260
            x0, x1 = max(0, bx - band), min(W, bx + band)
            if x1 > x0:
                xs = np.arange(x0, x1)
                prof = (1 - np.abs(xs - bx) / band) ** 1.5
                arr[:, x0:x1] = arr[:, x0:x1] * (1 - prof[None, :, None] * 0.85) + prof[None, :, None] * 0.85 * np.array(GREEN, np.float32)
    for ft in FLASHES:
        dt = t - ft
        if 0 <= dt < 0.25:
            arr += (1 - dt / 0.25) ** 2 * 170
    # congelado: contraste + ligero desaturado
    if frozen:
        g = arr.mean(axis=2, keepdims=True)
        arr = g + (arr - g) * 0.75
        arr = (arr - 128) * 1.08 + 128
    # viñeta y grano
    arr *= VIGN[..., None] if dark else (0.55 + 0.45 * VIGN[..., None])
    arr += GRAIN[fi % len(GRAIN)][..., None] * (9 if dark else 6)
    # fundido final
    if t > DUR - 0.45:
        arr *= clamp((DUR - t) / 0.45)
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # HUD: barra de progreso, subtítulos, logo
    d = ImageDraw.Draw(frame)
    d.rectangle((0, 0, W, 12), fill=(0, 0, 0, 255) if dark else (225, 222, 214, 255))
    pw = int(W * clamp(t / DUR))
    d.rectangle((0, 0, pw, 12), fill=GREEN + (255,))
    d.ellipse((pw - 9, -3, pw + 9, 15), fill=(120, 240, 170, 255))
    draw_subs(frame, t)
    if sc[2] != "cierre":
        if dark:
            frame.alpha_composite(LOGO_HALO, (44 + LOGO_SMALL.width // 2 - LOGO_HALO.width // 2, H - 44 - LOGO_SMALL.height // 2 - LOGO_HALO.height // 2))
        frame.alpha_composite(LOGO_SMALL, (44, H - 44 - LOGO_SMALL.height))
    return frame.convert("RGB")


def init():
    global LOGO_HALO
    global BG_DARK_IMG, BG_LIGHT_IMG, BEAM, VIGN, LEAK, GRAIN, CARD, LOGO_SMALL, LOGO_BIG
    global DOT_FG_D, DOT_FG_L, DOT_MID_D, DOT_MID_L
    BG_DARK_IMG = make_bg(True)
    BG_LIGHT_IMG = make_bg(False)
    BEAM = make_beam().astype(np.float32)
    VIGN = make_vignette()
    LEAK = make_leak().astype(np.float32)
    GRAIN = make_grain(6)
    CARD = make_card()
    LOGO_SMALL = make_logo(130)
    LOGO_HALO = blurred_dot(62, (230, 240, 235), 10)
    LOGO_HALO.putalpha(LOGO_HALO.split()[3].point(lambda v: int(v * 0.55)))
    LOGO_BIG = make_logo(380)
    DOT_FG_D = {r: blurred_dot(r, (90, 220, 150), r * 0.6) for r in (18, 26, 34, 44)}
    DOT_FG_L = {r: blurred_dot(r, (190, 225, 205), r * 0.6) for r in (18, 26, 34, 44)}
    DOT_MID_D = {r: blurred_dot(r, (140, 230, 180), 2) for r in (4, 6, 8)}
    DOT_MID_L = {r: blurred_dot(r, (170, 200, 185), 2) for r in (4, 6, 8)}
    for d in (DOT_FG_D, DOT_FG_L):
        for r, im in d.items():
            a = im.split()[3].point(lambda v: int(v * 0.45))
            im.putalpha(a)


def render_range(a, b, out):
    init()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(render_frame(fi).tobytes())
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    if sys.argv[1] == "still":
        init()
        for tt in sys.argv[3:]:
            render_frame(int(float(tt) * FPS)).save(os.path.join(sys.argv[2], f"f_{tt}.png"))
    elif sys.argv[1] == "chunk":
        render_range(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif sys.argv[1] == "subs":
        for c in chunks:
            print(f'{c["start"]:6.2f}-{c["end"]:6.2f}  ' + " ".join(w["text"] for w in c["words"]))
