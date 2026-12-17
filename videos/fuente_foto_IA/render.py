import json, math, re, sys, unicodedata, difflib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
VO = 0.30                       # la voz entra en t=0.30 s
VOICE_LEN = 73.80
import timewarp as _tw
TOTAL = round(_tw.NEW_END + VO + 0.8, 2)   # luego se pega el cierre
NAVY = (11, 27, 52); NAVY2 = (6, 15, 32)
GOLD = (212, 175, 95); GOLD_L = (240, 210, 140); GOLD_D = (150, 115, 55)
SILVER = (196, 202, 210); WHITE = (255, 255, 255)
IMG = 'in/Sandoval_Legal_foto_IA/'
FD = 'fonts/'

def font(name, size, wght=None):
    f = ImageFont.truetype(FD + name, size)
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f

def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def eout(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3

# ---------------- Subtítulos: texto exacto alineado a los tiempos ----------------
SCRIPT = """¿Crees que una foto hecha con inteligencia artificial es solo un chiste? Dos hombres acaban de ser enviados a prisión por una.
La jueza Karen Casado Minyety, de la Oficina de Atención Permanente de Santo Domingo Este, les impuso tres meses de prisión preventiva. Según el Ministerio Público, manejaban una cuenta de Instagram que publicó una foto alterada del presidente Luis Abinader.
En la foto original, el presidente estaba junto a la alcaldesa Carolina Mejía. Pero con inteligencia artificial, presuntamente la borraron y pusieron en su lugar a Eliezer Salvador, conocido como El Chey.
Ahora, ¿qué dice la ley? El artículo 192 del nuevo Código Penal castiga crear o difundir imágenes falsas o alteradas que dañen el honor de una persona, con dos a cinco años de prisión. Y en los casos más graves, la pena puede subir hasta diez años.
Pero eso no es todo. Los artículos 21 y 22 de la Ley 53-07 castigan la difamación y la injuria por medios electrónicos, con tres meses a un año de prisión.
Y hay algo más: el Ministerio Público ya lo llamó un precedente en los delitos cometidos con inteligencia artificial.
¿Tú crees que esto merece prisión, o es demasiado? Te leo en los comentarios.
Sandoval Legal: donde la ley se entiende."""

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

def build_words():
    sw = SCRIPT.split()
    ww = json.load(open('words.json'))
    a = [norm(x) for x in sw]; b = [norm(x[0]) for x in ww]
    times = [None] * len(sw)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): times[i1 + k] = (ww[j1 + k][1], ww[j1 + k][2])
        elif tag == 'replace' or (tag == 'delete' and j1 < len(ww)):
            s0 = ww[j1][1] if j1 < len(ww) else ww[-1][2]
            s1 = ww[j2 - 1][2] if j2 > j1 else s0 + 0.3 * (i2 - i1)
            n = i2 - i1
            for k in range(n): times[i1 + k] = (s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n)
    for i in range(len(times)):
        if times[i] is None: times[i] = times[i - 1]
    # palabras clave en dorado
    gold = set()
    for i, w in enumerate(sw):
        n = norm(w)
        if n == 'prision' or n == 'precedente': gold.add(i)
        if n == 'inteligencia' and i + 1 < len(sw) and norm(sw[i + 1]) == 'artificial': gold |= {i, i + 1}
        if n == 'articulo' and i + 1 < len(sw) and sw[i + 1].startswith('192'): gold |= {i, i + 1}
        if n == 'ley' and i + 1 < len(sw) and sw[i + 1].startswith('53-07'): gold |= {i, i + 1}
    # grupos de máx. 3 palabras, cortando en puntuación
    groups, cur = [], []
    for i, w in enumerate(sw):
        cur.append(i)
        if len(cur) == 3 or re.search(r'[.,?!:]$', w) or (i + 1 < len(sw) and i + 1 in gold and i not in gold and len(cur) >= 2):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    out = []
    for gi, g in enumerate(groups):
        st = times[g[0]][0]
        nxt = times[groups[gi + 1][0]][0] if gi + 1 < len(groups) else times[g[-1]][1] + 0.8
        en = min(nxt, times[g[-1]][1] + 0.6)
        out.append(dict(start=st + VO, end=en + VO, words=[(sw[i], times[i][0] + VO, i in gold) for i in g]))
    return out

SUBS = build_words()
F_SUB = font('Montserrat.ttf', 84, 900)

def draw_subs(img, t):
    g = next((g for g in SUBS if g['start'] - 0.02 <= t < g['end']), None)
    if not g: return
    words = [(w, ts, gd) for (w, ts, gd) in g['words'] if ts - 0.03 <= t]
    if not words: return
    f = F_SUB
    full = ' '.join(w.upper() for w, _, _ in g['words'])
    size = 84
    while f.getlength(full) > 940 and size > 52:
        size -= 4; f = font('Montserrat.ttf', size, 900)
    sp = f.getlength(' ') * 1.6
    total = sum(f.getlength(w.upper()) for w,_,_ in g['words']) + sp * (len(g['words']) - 1)
    x = (W - total) / 2; y = 1478
    layer = Image.new('RGBA', (W, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    sh = Image.new('RGBA', (W, 260), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for (w, ts, gd) in g['words']:
        wu = w.upper(); wl = f.getlength(wu)
        if ts - 0.03 <= t:
            p = eout((t - ts + 0.03) / 0.12)
            sc = 1.10 - 0.10 * p
            col = GOLD_L if gd else WHITE
            fs = max(10, int(size * sc)); ff = f if abs(sc - 1) < 0.01 else font('Montserrat.ttf', fs, 900)
            wl2 = ff.getlength(wu)
            xx = x + (wl - wl2) / 2; yy = 120 - fs * 0.62
            ds.text((xx + 5, yy + 7), wu, font=ff, fill=(0, 0, 0, 170), stroke_width=9, stroke_fill=(0, 0, 0, 170))
            d.text((xx, yy), wu, font=ff, fill=col + (255,), stroke_width=8, stroke_fill=(5, 10, 22, 255))
        x += wl + sp
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(sh, (0, y - 120)); img.alpha_composite(layer, (0, y - 120))

# ---------------- Capas fijas: fondo + marco ----------------
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.42) / H) ** 2)
    k = np.clip(1 - r * 1.5, 0, 1)[..., None]
    base = np.array(NAVY2, np.float32) * (1 - k) + np.array((20, 44, 82), np.float32) * k
    noise = np.random.default_rng(3).normal(0, 2.2, (H, W, 1))
    return Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8)).convert('RGBA')

cierre_last = Image.open('cierre_last.png').convert('RGBA')
def logo_circle(d):
    c = cierre_last.crop((540 - 452, 800 - 452, 540 + 452, 800 + 452)).resize((d, d), Image.LANCZOS)
    m = Image.new('L', (d * 4, d * 4), 0); ImageDraw.Draw(m).ellipse((4, 4, d * 4 - 4, d * 4 - 4), fill=255)
    c.putalpha(m.resize((d, d), Image.LANCZOS)); return c

WIN = (60, 290, 1020, 1350)  # ventana de imagen x0,y0,x1,y1
WW, WH = WIN[2] - WIN[0], WIN[3] - WIN[1]

def make_frame_overlay():
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    # marco exterior dorado + línea plateada
    d.rectangle((22, 22, W - 23, H - 23), outline=GOLD + (255,), width=4)
    d.rectangle((34, 34, W - 35, H - 35), outline=SILVER + (150,), width=2)
    # esquinas ornamentales
    for (cx, cy, sx, sy) in [(22, 22, 1, 1), (W - 23, 22, -1, 1), (22, H - 23, 1, -1), (W - 23, H - 23, -1, -1)]:
        d.line((cx, cy + sy * 70, cx + sx * 70, cy), fill=GOLD + (255,), width=3)
    # barra superior
    lg = logo_circle(150); o.alpha_composite(lg, (62, 92))
    d.ellipse((60, 90, 214, 244), outline=SILVER + (255,), width=4)
    d.text((240, 112), 'SANDOVAL LEGAL', font=font('Cinzel.ttf', 54, 700), fill=GOLD + (255,))
    d.text((242, 182), '@sandoval_legal', font=font('Montserrat.ttf', 32, 600), fill=SILVER + (255,))
    # etiqueta "ANÁLISIS LEGAL"
    fb = font('Montserrat.ttf', 26, 800)
    tx = 'ANÁLISIS LEGAL'; tw = fb.getlength(tx)
    d.rounded_rectangle((W - 80 - tw - 40, 188, W - 80, 230), 6, fill=(150, 20, 30, 255))
    d.text((W - 80 - tw - 20, 194), tx, font=fb, fill=WHITE + (255,))
    # marco de la ventana
    x0, y0, x1, y1 = WIN
    d.rectangle((x0 - 8, y0 - 8, x1 + 7, y1 + 7), outline=GOLD + (255,), width=4)
    d.rectangle((x0 - 1, y0 - 1, x1, y1), outline=SILVER + (200,), width=2)
    # línea dorada sobre el ticker
    d.rectangle((36, 1716, W - 37, 1720), fill=GOLD + (255,))
    d.rectangle((36, 1720, W - 37, 1800), fill=NAVY2 + (255,))
    d.rectangle((36, 1800, W - 37, 1803), fill=GOLD_D + (255,))
    return o

BG = make_bg()
OVL = make_frame_overlay()
TICK_F = font('Montserrat.ttf', 34, 700)
TICK_TXT = '   SANDOVAL LEGAL  ◆  DONDE LA LEY SE ENTIENDE  ◆  @sandoval_legal  ◆  DELITOS CON INTELIGENCIA ARTIFICIAL  ◆  CÓDIGO PENAL (LEY 74-25)  ◆  LEY 53-07  ◆'
TICK_W = int(TICK_F.getlength(TICK_TXT))
TICK = Image.new('RGBA', (TICK_W * 2, 60), (0, 0, 0, 0))
ImageDraw.Draw(TICK).text((0, 8), TICK_TXT * 2, font=TICK_F, fill=GOLD_L + (255,))
LIVE_F = font('Montserrat.ttf', 30, 900)

def draw_ticker(img, t):
    off = int((t * 90) % TICK_W)
    strip = TICK.crop((off, 0, off + W - 300, 60))
    img.alpha_composite(strip, (260, 1730))
    d = ImageDraw.Draw(img)
    d.rectangle((36, 1720, 250, 1800), fill=(150, 20, 30, 255))
    d.text((60, 1742), 'JUSTICIA', font=LIVE_F, fill=WHITE + (255,))

# ---------------- Imágenes ----------------
def load(name, up=2.0, blur=0):
    im = Image.open(IMG + name).convert('RGB')
    im = im.resize((int(im.width * up), int(im.height * up)), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(2, 40, 2))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    return im

def kb(src, t, dur, z0, z1, c0, c1, ww=WW, wh=WH):
    """Ken Burns 'cover' en ventana ww x wh. c = centro relativo (0..1)."""
    p = ease(t / dur)
    z = z0 + (z1 - z0) * p
    cx = c0[0] + (c1[0] - c0[0]) * p; cy = c0[1] + (c1[1] - c0[1]) * p
    s = max(ww / src.width, wh / src.height) * z
    vw, vh = ww / s, wh / s
    x0 = min(max(cx * src.width - vw / 2, 0), src.width - vw)
    y0 = min(max(cy * src.height - vh / 2, 0), src.height - vh)
    return src.transform((ww, wh), Image.AFFINE, (1 / s, 0, x0, 0, 1 / s, y0), resample=Image.BICUBIC)

def card(src, t, dur, z0=1.0, z1=1.08, maxw=880):
    """Recorte de periódico sobre fondo azul, con sombra y zoom lento."""
    base = Image.new('RGBA', (WW, WH), (0, 0, 0, 0))
    p = ease(t / dur); z = z0 + (z1 - z0) * p
    w = maxw * z; h = w * src.height / src.width
    if h > WH * 0.8: h = WH * 0.8 * z; w = h * src.width / src.height
    s = w / src.width
    cw, ch = int(math.ceil(w)), int(math.ceil(h))
    im = src.transform((cw, ch), Image.AFFINE, (1 / s, 0, 0, 0, 1 / s, 0), resample=Image.BICUBIC).convert('RGBA')
    x = (WW - w) / 2; y = (WH - h) / 2 - 60
    sh = Image.new('RGBA', (WW, WH), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((x + 10, y + 18, x + w + 10, y + h + 18), fill=(0, 0, 0, 180))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    base.alpha_composite(im, (int(round(x)), int(round(y))))
    ImageDraw.Draw(base).rectangle((int(x) - 1, int(y) - 1, int(x + w), int(y + h)), outline=GOLD + (255,), width=3)
    return base

def window_bg(t):
    """Fondo de la ventana para recortes: azul con aro plateado y líneas suaves."""
    b = Image.new('RGBA', (WW, WH), NAVY + (255,))
    d = ImageDraw.Draw(b)
    r = 380 + 10 * math.sin(t * 0.5)
    d.ellipse((WW / 2 - r, WH / 2 - 60 - r, WW / 2 + r, WH / 2 - 60 + r), outline=SILVER + (40,), width=3)
    for i in range(0, WH, 6): d.line((0, i, WW, i), fill=(255, 255, 255, 6))
    return b

S = {}
def init_sources():
    S['01'] = load('01_titular_envian_a_prision.png', 2)
    S['02'] = load('02_nota_jueza_Karen_Casado_Minyety.png', 2)
    S['03'] = load('03_titular_Ciudad_Judicial_SDE.png', 2)
    S['04'] = load('04_presidente_Abinader_con_la_prensa.png', 2)
    S['05'] = load('05_Abinader_y_Carolina_Mejia_Guibia.png', 2)
    S['06'] = load('06_Abinader_y_Carolina_Mejia_abrazo.png', 2)
    S['07'] = load('07_foto_REAL_que_usaron.png', 3)
    S['08'] = load('08_montaje_FALSO_con_sello.png', 3, blur=3.5)
    S['09'] = load('09_titular_Presidencia_fotomontaje.png', 2)
    S['vig'] = vignette()

def vignette():
    yy, xx = np.mgrid[0:WH, 0:WW].astype(np.float32)
    r = np.sqrt(((xx - WW / 2) / WW) ** 2 + ((yy - WH / 2) / WH) ** 2)
    a = np.clip((r - 0.35) * 2.2, 0, 1) * 150
    v = np.zeros((WH, WW, 4), np.uint8); v[..., 3] = a.astype(np.uint8)
    return Image.fromarray(v)

# --- sello IMAGEN FALSA ---
def stamp(scale=1.0):
    f = font('Montserrat.ttf', 132, 900)
    tw = f.getlength('IMAGEN'); tw2 = f.getlength('FALSA')
    w, h = 820, 420
    s = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    red = (215, 25, 35, 255)
    d.rounded_rectangle((10, 10, w - 10, h - 10), 26, outline=red, width=16)
    d.rounded_rectangle((36, 36, w - 36, h - 36), 16, outline=red, width=6)
    d.text(((w - tw) / 2, 52), 'IMAGEN', font=f, fill=red)
    d.text(((w - tw2) / 2, 210), 'FALSA', font=f, fill=red)
    # textura de tinta gastada
    rng = np.random.default_rng(11)
    a = np.asarray(s).copy()
    mask = rng.random(a.shape[:2]) < 0.10
    a[..., 3] = np.where(mask, (a[..., 3] * 0.35).astype(np.uint8), a[..., 3])
    s = Image.fromarray(a).rotate(14, expand=True, resample=Image.BICUBIC)
    if scale != 1.0: s = s.resize((int(s.width * scale), int(s.height * scale)), Image.BICUBIC)
    return s

STAMP_BASE = None

# ---------------- Rótulos ----------------
def lower_third(img, t, t0, t1, l1, l2=None, y=1150, big=False):
    if not (t0 <= t < t1): return
    a = min(eout((t - t0) / 0.35), 1 - ease((t - (t1 - 0.3)) / 0.3))
    f1 = font('Playfair.ttf', 52 if not big else 64, 800)
    f2 = font('Montserrat.ttf', 34, 600)
    w1 = f1.getlength(l1); w2 = f2.getlength(l2) if l2 else 0
    bw = max(w1, w2) + 80; bh = 100 if not l2 else 150
    if big: bh = 120
    layer = Image.new('RGBA', (W, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0 = (W - bw) / 2
    slide = (1 - eout((t - t0) / 0.35)) * -60
    x0 += slide
    d.rectangle((x0, 20, x0 + bw, 20 + bh), fill=NAVY2 + (235,))
    d.rectangle((x0, 20, x0 + bw, 20 + bh), outline=GOLD + (255,), width=3)
    d.rectangle((x0, 20, x0 + 12, 20 + bh), fill=GOLD + (255,))
    d.text((x0 + 44, 30 if l2 else 30), l1, font=f1, fill=GOLD_L + (255,))
    if l2: d.text((x0 + 44, 106), l2, font=f2, fill=WHITE + (255,))
    if a < 1:
        al = layer.getchannel('A').point(lambda v: int(v * a)); layer.putalpha(al)
    img.alpha_composite(layer, (0, y))

def green_tag(img, t, t0, t1, text):
    if not (t0 <= t < t1): return
    a = min(eout((t - t0) / 0.3), 1 - ease((t - (t1 - 0.25)) / 0.25))
    f = font('Montserrat.ttf', 28, 800)
    tw = f.getlength(text)
    layer = Image.new('RGBA', (int(tw) + 60, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    d.rounded_rectangle((0, 0, tw + 50, 56), 8, fill=(22, 140, 70, 240), outline=(255, 255, 255, 200), width=2)
    d.ellipse((16, 21, 30, 35), fill=WHITE + (255,))
    d.text((40, 12), text, font=f, fill=WHITE + (255,))
    if a < 1: layer.putalpha(layer.getchannel('A').point(lambda v: int(v * a)))
    img.alpha_composite(layer, (WIN[0] + 24, WIN[1] + 24))

# ---------------- Pantallas de ley ----------------
def law_panel(t, ts, kind):
    """Pantalla de texto sin fotos. ts = tiempo local."""
    b = Image.new('RGBA', (WW, WH), NAVY + (255,)); d = ImageDraw.Draw(b)
    # aro plateado y marco dorado
    r = 385
    cy = WH / 2 - 10
    d.ellipse((WW / 2 - r, cy - r, WW / 2 + r, cy + r), outline=SILVER + (55,), width=6)
    d.ellipse((WW / 2 - r + 18, cy - r + 18, WW / 2 + r - 18, cy + r - 18), outline=SILVER + (25,), width=2)
    d.rectangle((26, 26, WW - 27, WH - 27), outline=GOLD + (255,), width=3)
    d.rectangle((40, 40, WW - 41, WH - 41), outline=GOLD_D + (200,), width=1)
    def fade(t0, dur=0.45): return eout((ts - t0) / dur)
    def ctext(y, txt, f, col, t0, wrap=None):
        a = fade(t0)
        if a <= 0: return
        lines = [txt] if not wrap else wrap
        for i, ln in enumerate(lines):
            tw = f.getlength(ln)
            lay = Image.new('RGBA', (WW, f.size + 40), (0, 0, 0, 0))
            ImageDraw.Draw(lay).text(((WW - tw) / 2, 10), ln, font=f, fill=col + (int(255 * a),))
            b.alpha_composite(lay, (0, int(y + i * (f.size * 1.2) + (1 - a) * 25)))
    def count(target, t0, dur=0.9):
        p = eout((ts - t0) / dur)
        return int(round(target * p))
    fh = font('Cinzel.ttf', 40, 700)
    ft = font('Playfair.ttf', 62, 800)
    fsub = font('Playfair.ttf', 40, 500)
    fd = font('Playfair.ttf', 44, 500)
    fbig = font('Playfair.ttf', 150, 900)
    fm = font('Montserrat.ttf', 46, 800)
    ctext(80, '¿QUÉ DICE LA LEY?', fh, SILVER, 0.0)
    if ts > 0.1:
        a = fade(0.1, 0.6)
        d.line((WW / 2 - 180 * a, 150, WW / 2 + 180 * a, 150), fill=GOLD + (255,), width=3)
    if kind == 'A':
        S0 = v(33.0); T = {k: v(x) - S0 for k, x in dict(title=35.05, desc=38.3, num=42.9, grave=45.6).items()}
        ctext(185, 'Art. 192 – Código Penal', ft, GOLD_L, T['title'])
        ctext(268, '(Ley 74-25)', fsub, SILVER, T['title'] + 0.2)
        ctext(380, '', fd, WHITE, T['desc'], wrap=['Imágenes falsas o alteradas', 'que dañen el honor'])
        if ts >= T['num']:
            a = fade(T['num'], 0.3)
            n1 = count(2, T['num']); n2 = count(5, T['num'] + 0.15)
            txt = f'{n1} a {n2} años'
            tw = fbig.getlength(txt)
            lay = Image.new('RGBA', (WW, 200), (0, 0, 0, 0))
            ImageDraw.Draw(lay).text(((WW - tw) / 2, 0), txt, font=fbig, fill=GOLD + (int(255 * a),))
            b.alpha_composite(lay, (0, 540))
            ctext(720, 'DE PRISIÓN', fm, WHITE, T['num'] + 0.2)
        if ts >= T['grave']:
            a = fade(T['grave'], 0.35)
            n = count(10, T['grave'], 2.2)
            txt = f'Casos graves: hasta {n} años'
            f2 = font('Montserrat.ttf', 50, 900)
            tw = f2.getlength(txt)
            lay = Image.new('RGBA', (WW, 130), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.rounded_rectangle(((WW - tw) / 2 - 36, 10, (WW + tw) / 2 + 36, 112), 10, fill=(150, 20, 30, int(240 * a)), outline=GOLD + (int(255 * a),), width=3)
            dl.text(((WW - tw) / 2, 30), txt, font=f2, fill=WHITE + (int(255 * a),))
            b.alpha_composite(lay, (0, int(830 + (1 - a) * 30)))
    else:
        S0 = v(48.9); T = {k: v(x) - S0 for k, x in dict(title=50.3, desc=54.9, num=57.75).items()}
        ctext(185, 'Arts. 21 y 22 – Ley 53-07', ft, GOLD_L, T['title'])
        ctext(268, 'Crímenes y Delitos de Alta Tecnología', fsub, SILVER, T['title'] + 0.2)
        ctext(380, '', fd, WHITE, T['desc'], wrap=['Difamación e injuria', 'por medios electrónicos'])
        if ts >= T['num']:
            a = fade(T['num'], 0.3)
            n1 = count(3, T['num']); n2 = count(1, T['num'] + 0.6, 0.5)
            fb2 = font('Playfair.ttf', 104, 900)
            txt = f'{n1} meses a {n2} año'
            tw = fb2.getlength(txt)
            lay = Image.new('RGBA', (WW, 160), (0, 0, 0, 0))
            ImageDraw.Draw(lay).text(((WW - tw) / 2, 0), txt, font=fb2, fill=GOLD + (int(255 * a),))
            b.alpha_composite(lay, (0, 580))
            ctext(720, 'DE PRISIÓN', fm, WHITE, T['num'] + 0.2)
    # balanza dibujada (icono)
    draw_scales(b, WW / 2, 960, 0.9, fade(0.3))
    return b

def draw_scales(b, cx, cy, s, a):
    if a <= 0: return
    d = ImageDraw.Draw(b); c = GOLD + (int(200 * a),)
    d.line((cx, cy - 70 * s, cx, cy + 40 * s), fill=c, width=5)
    d.line((cx - 90 * s, cy - 55 * s, cx + 90 * s, cy - 55 * s), fill=c, width=5)
    d.polygon([(cx - 40 * s, cy + 50 * s), (cx + 40 * s, cy + 50 * s), (cx, cy + 30 * s)], fill=c)
    for sx in (-1, 1):
        px = cx + sx * 90 * s
        d.line((px, cy - 55 * s, px - 30 * s, cy), fill=c, width=3)
        d.line((px, cy - 55 * s, px + 30 * s, cy), fill=c, width=3)
        d.chord((px - 36 * s, cy - 18 * s, px + 36 * s, cy + 18 * s), 0, 180, fill=c)

def final_panel(t, ts):
    b = Image.new('RGBA', (WW, WH), NAVY + (255,)); d = ImageDraw.Draw(b)
    r = 440 + 8 * math.sin(ts * 1.2); cy = WH / 2 - 40
    d.ellipse((WW / 2 - r, cy - r, WW / 2 + r, cy + r), outline=SILVER + (60,), width=6)
    d.rectangle((26, 26, WW - 27, WH - 27), outline=GOLD + (255,), width=3)
    d.rectangle((40, 40, WW - 41, WH - 41), outline=GOLD_D + (200,), width=1)
    f = font('Playfair.ttf', 104, 900)
    a = eout(ts / 0.5)
    for i, ln in enumerate(['¿Merece prisión,', 'o es demasiado?']):
        tw = f.getlength(ln)
        lay = Image.new('RGBA', (WW, 150), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text(((WW - tw) / 2, 0), ln, font=f, fill=GOLD + (int(255 * a),))
        b.alpha_composite(lay, (0, int(260 + i * 135 + (1 - a) * 30)))
    # ícono de comentarios
    p = eout((ts - 0.5) / 0.5)
    if p > 0:
        pulse = 1 + 0.04 * math.sin(ts * 5)
        s = p * pulse
        cx, cy2 = WW / 2, 720
        bw, bh = 230 * s, 160 * s
        col = WHITE + (int(255 * p),)
        d.rounded_rectangle((cx - bw / 2, cy2 - bh / 2, cx + bw / 2, cy2 + bh / 2), int(40 * s), fill=col)
        d.polygon([(cx - bw / 2 + 40 * s, cy2 + bh / 2 - 6), (cx - bw / 2 + 30 * s, cy2 + bh / 2 + 55 * s), (cx - bw / 2 + 100 * s, cy2 + bh / 2 - 6)], fill=col)
        for k in (-1, 0, 1):
            ph = 0.5 + 0.5 * math.sin(ts * 6 - k * 1.2)
            rr = 17 * s
            d.ellipse((cx + k * 58 * s - rr, cy2 - rr, cx + k * 58 * s + rr, cy2 + rr), fill=NAVY + (int(255 * (0.5 + 0.5 * ph) * p),))
        fm = font('Montserrat.ttf', 40, 700)
        tx = 'Te leo en los comentarios'
        tw = fm.getlength(tx)
        d.text(((WW - tw) / 2, 840), tx, font=fm, fill=SILVER + (int(255 * p),))
    return b

# ---------------- Escenas (tiempos en VIDEO) ----------------
from timewarp import warp, NEW_END
def v(x): return warp(x) + VO if x >= 0 else x + VO
SC = [
    ('card', '01', v(-0.3), v(7.30)),
    ('card', '02', v(7.30), v(11.00)),
    ('card', '03', v(11.00), v(15.15)),
    ('kb', '04', v(15.15), v(21.60), 1.05, 1.15, (0.30, 0.45), (0.36, 0.40)),
    ('kb', '05', v(21.60), v(24.05), 1.05, 1.12, (0.42, 0.45), (0.50, 0.42)),
    ('kb', '06', v(24.05), v(26.60), 1.05, 1.13, (0.62, 0.45), (0.68, 0.42)),
    ('kb', '07', v(26.60), v(29.35), 1.00, 1.08, (0.5, 0.40), (0.5, 0.36)),
    ('fake', '08', v(29.35), v(33.00), 1.00, 1.07, (0.55, 0.45), (0.58, 0.42)),
    ('lawA', None, v(33.00), v(48.90)),
    ('lawB', None, v(48.90), v(60.05)),
    ('card', '09', v(60.05), v(66.40)),
    ('final', None, v(66.40), TOTAL + 0.1),
]
XF = 0.4  # fundido entre escenas

def scene_img(sc, t):
    kind, key, t0, t1 = sc[:4]
    lt = t - t0; dur = t1 - t0
    if kind == 'card':
        b = window_bg(t); b.alpha_composite(card(S[key], lt, dur, 0.98, 1.08, 900 if key != '02' else 940)); return b
    if kind in ('kb', 'fake'):
        z0, z1, c0, c1 = sc[4:]
        im = kb(S[key], lt, dur, z0, z1, c0, c1).convert('RGBA')
        im.alpha_composite(S['vig'])
        if kind == 'fake':
            # sello SIEMPRE presente; "golpe" de escala al aparecer
            p = eout((lt - 0.30) / 0.14) if lt > 0.30 else 0.0
            sc_ = 1.35 - 0.35 * p
            st = STAMP_BASE if abs(sc_ - 1) < 0.005 else STAMP_BASE.resize((int(STAMP_BASE.width * sc_), int(STAMP_BASE.height * sc_)), Image.BICUBIC)
            im.alpha_composite(st, (int((WW - st.width) / 2), int(WH * 0.58 - st.height / 2)))
        return im
    if kind == 'lawA': return law_panel(t, lt, 'A')
    if kind == 'lawB': return law_panel(t, lt, 'B')
    if kind == 'final': return final_panel(t, lt)

def glitch(a, b, p, seed):
    """Transición glitch de a (07) a b (08 con sello)."""
    rng = np.random.default_rng(seed)
    A = np.asarray(a.convert('RGB')).astype(np.int16); B = np.asarray(b.convert('RGB')).astype(np.int16)
    out = A.copy() if p < 0.5 else B.copy()
    # cortes horizontales que intercambian imágenes y se desplazan
    for _ in range(14):
        y = rng.integers(0, WH - 20); h = rng.integers(8, 90); dx = rng.integers(-80, 80)
        src = B if rng.random() < p else A
        out[y:y + h] = np.roll(src[y:y + h], dx, axis=1)
    # separación RGB
    sh = int(18 * math.sin(math.pi * p)) + 4
    out[..., 0] = np.roll(out[..., 0], sh, axis=1); out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    # ruido / scanlines
    out = out + rng.normal(0, 22, out.shape[:2])[..., None].astype(np.int16)
    out[::3] = (out[::3] * 0.75).astype(np.int16)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert('RGBA')

def compose(fi):
    t = fi / FPS
    img = BG.copy()
    # escena(s) activas
    cur = [s for s in SC if s[2] <= t < s[3]]
    sc = cur[0] if cur else SC[-1]
    i = SC.index(sc)
    win = scene_img(sc, t)
    # glitch 07 -> 08
    if sc[1] == '08' and t - sc[2] < 0.45:
        prev = scene_img(SC[i - 1], t)
        win = glitch(prev, win, (t - sc[2]) / 0.45, fi)
    elif i + 1 < len(SC) and t > sc[3] - XF and SC[i + 1][1] != '08':
        nx = scene_img(SC[i + 1], t)
        win = Image.blend(win, nx, ease((t - (sc[3] - XF)) / XF))
    img.alpha_composite(win, (WIN[0], WIN[1]))
    # rótulos
    lower_third(img, t, v(7.55), v(12.95), 'Jueza Karen Casado Minyety', 'Atención Permanente, Santo Domingo Este', y=1100)
    lower_third(img, t, v(13.00), v(15.35), '3 meses de prisión preventiva', None, y=1130, big=True)
    green_tag(img, t, v(21.70), v(29.35), 'FOTO REAL – 15 de marzo de 2026, Güibia')
    img.alpha_composite(OVL)
    draw_ticker(img, t)
    draw_subs(img, t)
    # fundido de entrada
    if t < 0.35:
        k = ease(t / 0.35)
        img = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), img, k)
    return img.convert('RGB').tobytes()

def worker_init():
    global STAMP_BASE
    init_sources(); STAMP_BASE = stamp(0.92)

if __name__ == '__main__':
    nfr = int(round(TOTAL * FPS))
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        worker_init()
        for tt in [float(x) for x in sys.argv[2:]]:
            Image.frombytes('RGB', (W, H), compose(int(tt * FPS))).save(f'still_{tt:05.2f}.png')
        sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', 'main_video.mp4'], stdin=subprocess.PIPE)
    with Pool(4, initializer=worker_init) as pool:
        for k, fr in enumerate(pool.imap(compose, range(nfr), chunksize=8)):
            ff.stdin.write(fr)
            if k % 150 == 0: print(k, '/', nfr, flush=True)
    ff.stdin.close(); ff.wait()
    print('done')
