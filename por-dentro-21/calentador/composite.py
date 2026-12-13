# Composición 2D después del render: fondo, luz trasera, glow/neón, vapor, reloj,
# termómetro, etiquetas, subtítulos y fundido. Escribe fotogramas RGB crudos a stdout
# (o PNG sueltos con --png) para ffmpeg.
import sys, os, json, math, glob, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
_fc = {}
def font(sz):
    sz = int(sz)
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

YEL = (255, 210, 31)
CYAN = (53, 208, 255)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))
def smooth(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def ease(t, a, b):
    return smooth((t - a) / (b - a)) if b > a else float(t >= b)
def back_out(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def win(t, a, b, fi=0.25, fo=0.3):
    return ease(t, a, a + fi) * (1 - ease(t, b - fo, b))

# ------------------------------------------------------------ fondo
def hex2(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
top, bot = hex2('#0F1724'), hex2('#1E2A3D')
yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
BG = (top * (1 - yy) + bot * yy) * np.ones((1, W, 1), np.float32)

def radial(r, col, power=2.0):
    s = 2 * r
    y, x = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.sqrt((x - r) ** 2 + (y - r) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power
    return a[..., None] * np.array(col, np.float32)[None, None, :]
BACKLIGHT = radial(760, (58, 96, 150), 1.8)

def add_sprite(img, spr, cx, cy, k=1.0):
    h, w = spr.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb:
        return
    img[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0] * k

# ------------------------------------------------------------ subtítulos
KEY = {'caliente', 'ducha', 'llave', 'horas', 'esperándote', 'calentador', 'tanque', 'capa', 'calor', 'termo', 'gigante',
       'varillas', 'rojas', 'electricidad', 'agua', 'sube', 'sola', 'arriba', 'tubo', 'fría', 'largo', 'fondo', 'mezcla',
       'termostato', 'temperatura', 'apaga', 'prender', 'enfría', 'barra', 'metal', 'gastando', 'óxido', 'propósito',
       'comentarios', 'no', 'electricidad', 'punto', 'menos', 'pesa', 'abajo'}
words = [w for w in json.load(open(os.path.join(os.path.dirname(__file__), 'words.json')))['words']
         if w['type'] == 'word' and not w['text'].startswith('[')]

def chunks():
    phrases = []; cur = []
    for w in words:
        cur.append(w)
        if w['text'][-1] in '.,?:…!':
            phrases.append(cur); cur = []
    if cur:
        phrases.append(cur)
    out = []
    for ph in phrases:
        n = len(ph)
        k = max(1, math.ceil(n / 4))
        if sum(len(x['text']) for x in ph) > 26 * k:
            k += 1
        base = n // k; extra = n % k; i = 0
        for j in range(k):
            m = base + (1 if j < extra else 0)
            out.append(ph[i:i + m]); i += m
    res = []
    for i, c in enumerate(out):
        t0 = c[0]['start'] - 0.05
        t1 = out[i + 1][0]['start'] - 0.05 if i + 1 < len(out) else c[-1]['end'] + 0.4
        t1 = min(t1, c[-1]['end'] + 0.6)
        res.append((t0, t1, c))
    return res
SUBS = chunks()

def norm(w):
    return re.sub(r'[¿?¡!.,:…]', '', w).lower()

def draw_words(dr, items, cx, cy, size, stroke, scale=1.0, alpha=255, glow=None):
    """items: lista de (texto, color). Centrado en cx, cy."""
    f = font(size * scale)
    sp = f.getlength(' ')
    widths = [f.getlength(t) for t, _ in items]
    total = sum(widths) + sp * (len(items) - 1)
    x = cx - total / 2
    asc, desc = f.getmetrics()
    y = cy - (asc + desc) / 2
    for (t, col), wd in zip(items, widths):
        dr.text((x, y), t, font=f, fill=col + (alpha,), stroke_width=int(stroke * scale), stroke_fill=(0, 0, 0, alpha))
        x += wd + sp
    return total

def subtitle_layer(t, dr):
    if t >= 57.05:
        return
    for (t0, t1, c) in SUBS:
        if t0 <= t < t1:
            k = clamp((t - t0) / 0.16)
            sc = 0.72 + 0.28 * back_out(k)
            a = int(255 * min(1, k * 2) * (1 - ease(t, t1 - 0.06, t1)))
            items = []
            for w in c:
                txt = w['text'].upper()
                col = YEL if norm(w['text']) in KEY else WHITE
                items.append((txt, col))
            # si la línea es muy ancha, partir en dos
            f = font(92)
            tw = sum(f.getlength(x[0]) for x in items) + f.getlength(' ') * (len(items) - 1)
            if tw > 980 and len(items) > 1:
                h = (len(items) + 1) // 2
                draw_words(dr, items[:h], W / 2, 215, 92, 11, sc, a)
                draw_words(dr, items[h:], W / 2, 320, 92, 11, sc, a)
            else:
                draw_words(dr, items, W / 2, 255, 92, 11, sc, a)
            return

# ------------------------------------------------------------ etiquetas flotantes
def label(dr, A, key, parts, t, t0, t1, off, size=62, keyp=None, dot=True):
    """parts: lista de (texto, es_clave). off: desplazamiento del texto respecto al ancla."""
    if not (t0 - 0.01 <= t <= t1) or key not in A:
        return
    ax, ay, az = A[key]
    if az <= 0:
        return
    k = clamp((t - t0) / 0.35)
    a = int(255 * min(1, k * 1.5) * (1 - ease(t, t1 - 0.3, t1)))
    if a <= 0:
        return
    tx, ty = ax + off[0], ay + off[1]
    f = font(size)
    items = [(p.upper(), YEL if kk else WHITE) for p, kk in parts]
    sp = f.getlength(' ')
    tw = sum(f.getlength(p) for p, _ in items) + sp * (len(items) - 1)
    # mantener dentro de la zona segura y fuera de los subtítulos
    tx = clamp(tx, 40 + tw / 2, W - 40 - tw / 2)
    ty = clamp(ty, 450, H - 120)
    # línea fina con borde (aparece primero)
    lk = clamp(k * 1.6)
    ex = ax + (tx - ax) * lk
    ey = ay + (ty + (size * 0.62 if ty > ay else -size * 0.62) - ay) * lk
    dr.line([(ax, ay), (ex, ey)], fill=(0, 0, 0, int(a * 0.8)), width=6)
    dr.line([(ax, ay), (ex, ey)], fill=(255, 255, 255, a), width=3)
    if dot:
        r = 9
        dr.ellipse([ax - r - 3, ay - r - 3, ax + r + 3, ay + r + 3], fill=(0, 0, 0, a))
        dr.ellipse([ax - r, ay - r, ax + r, ay + r], fill=YEL + (a,))
    if k > 0.25:
        sc = 0.8 + 0.2 * back_out((k - 0.25) / 0.75)
        draw_words(dr, items, tx, ty, size, max(6, size // 9), sc, a)
    return (ax, ay, ex, ey)

# ------------------------------------------------------------ reloj animado
def clock(dr, t, cx, cy, R):
    k = win(t, 4.25, 7.75, 0.35, 0.35)
    if k <= 0:
        return
    s = back_out(clamp((t - 4.25) / 0.4)) * (1 - ease(t, 7.4, 7.75))
    R = R * max(0.01, s)
    a = 255
    dr.ellipse([cx - R - 8, cy - R - 8, cx + R + 8, cy + R + 8], fill=(0, 0, 0, 230))
    dr.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(241, 230, 200, a), outline=CYAN + (a,), width=max(1, int(R * 0.07)))
    for i in range(12):
        ang = i / 12 * 2 * math.pi
        r0 = R * (0.78 if i % 3 else 0.68)
        dr.line([(cx + r0 * math.sin(ang), cy - r0 * math.cos(ang)), (cx + R * 0.88 * math.sin(ang), cy - R * 0.88 * math.cos(ang))],
                fill=(30, 42, 61, a), width=max(1, int(R * (0.06 if i % 3 == 0 else 0.03))))
    # las horas pasan rápido
    hrs = 2.5 * ease(t, 4.4, 7.6) * 12 + 7
    mang = (hrs % 1) * 2 * math.pi
    hang = (hrs / 12) * 2 * math.pi
    dr.line([(cx, cy), (cx + R * 0.5 * math.sin(hang), cy - R * 0.5 * math.cos(hang))], fill=(30, 42, 61, a), width=max(2, int(R * 0.1)))
    dr.line([(cx, cy), (cx + R * 0.78 * math.sin(mang), cy - R * 0.78 * math.cos(mang))], fill=(224, 58, 47, a), width=max(2, int(R * 0.06)))
    dr.ellipse([cx - R * 0.08, cy - R * 0.08, cx + R * 0.08, cy + R * 0.08], fill=(30, 42, 61, a))
    if s > 0.6:
        draw_words(dr, [('+', WHITE), ('HORAS', YEL)], cx, cy + R + 60, 58, 7, s, int(255 * k))

# ------------------------------------------------------------ termómetro
def temp_at(t):
    T = 38 + 22 * ease(t, 39.8, 43.4)
    T -= 6 * ease(t, 43.8, 45.9)
    T += 6 * ease(t, 46.0, 47.0)
    return T

def thermometer(dr, t, x, y0, y1):
    k = win(t, 39.7, 47.1, 0.35, 0.4)
    if k <= 0:
        return
    s = back_out(clamp((t - 39.7) / 0.45))
    if s < 0.5:
        return
    a = int(255 * k)
    w = 46 * s
    br = 52 * s
    # tubo
    dr.rounded_rectangle([x - w / 2 - 6, y0 - 6, x + w / 2 + 6, y1 + 6], radius=w / 2 + 6, fill=(0, 0, 0, a))
    dr.ellipse([x - br - 6, y1 - br - 6 + 30, x + br + 6, y1 + br + 6 + 30], fill=(0, 0, 0, a))
    dr.rounded_rectangle([x - w / 2, y0, x + w / 2, y1], radius=w / 2, fill=(241, 230, 200, a))
    T = temp_at(t)
    frac = clamp((T - 20) / 50)
    lvl = y1 - (y1 - y0 - 20) * frac
    hot = clamp((T - 40) / 20)
    col = (int(46 + (230 - 46) * hot), int(134 - (134 - 60) * hot), int(222 - (222 - 40) * hot))
    dr.rounded_rectangle([x - w / 2 + 10, lvl, x + w / 2 - 10, y1 + 10], radius=(w - 20) / 2, fill=col + (a,))
    dr.ellipse([x - br, y1 - br + 30, x + br, y1 + br + 30], fill=col + (a,))
    # marca del punto (60 °C)
    ys = y1 - (y1 - y0 - 20) * (40 / 50)
    dr.line([(x + w / 2 + 8, ys), (x + w / 2 + 40, ys)], fill=YEL + (a,), width=5)
    for i in range(6):
        yt = y1 - (y1 - y0 - 20) * (i / 5)
        dr.line([(x - w / 2 - 22, yt), (x - w / 2 - 6, yt)], fill=(255, 255, 255, a), width=3)
    if s > 0.6:
        draw_words(dr, [('%d°C' % round(T), WHITE)], x, y0 - 60, 60, 7, 1.0, a)
        on = not (43.42 <= t < 45.95)
        if on:
            draw_words(dr, [('PRENDIDO', (255, 120, 40))], x + 10, y1 + 140, 46, 6, 1.0, a)
        else:
            draw_words(dr, [('APAGADO', CYAN)], x + 10, y1 + 140, 46, 6, 1.0, a)

# ------------------------------------------------------------ textos grandes
def question(dr, t):
    if not (53.5 <= t < 57.15):
        return
    out = 1 - ease(t, 56.85, 57.1)
    w1 = back_out(clamp((t - 53.55) / 0.35))
    w2 = back_out(clamp((t - 54.45) / 0.35))
    w3 = back_out(clamp((t - 55.15) / 0.35))
    wob = 1 + 0.03 * math.sin(t * 6)
    a = int(255 * out)
    if w1 > 0.01:
        draw_words(dr, [('¿AGUA', WHITE)], W / 2, 640, 120, 13, w1 * wob, a)
    if w2 > 0.01:
        draw_words(dr, [('CALIENTE', (255, 150, 40))], W / 2, 790, 150, 15, w2 * wob, a)
    if w3 > 0.01:
        draw_words(dr, [('O', WHITE), ('FRÍA?', CYAN)], W / 2, 950, 150, 15, w3 * wob, a)

def outro(dr, t):
    if t < 57.12:
        return
    a1 = back_out(clamp((t - 57.15) / 0.35))
    a2 = back_out(clamp((t - 57.75) / 0.35))
    a3 = back_out(clamp((t - 59.15) / 0.35))
    if a1 > 0.01:
        draw_words(dr, [('SÍGUENOS', YEL)], W / 2, 330, 120, 13, a1)
    if a2 > 0.01:
        draw_words(dr, [('PARA', WHITE), ('VER', WHITE), ('MÁS', WHITE), ('COSAS…', WHITE)], W / 2, 470, 84, 10, a2)
    if a3 > 0.01:
        draw_words(dr, [('POR', YEL), ('DENTRO.', YEL)], W / 2, 600, 120, 13, a3)

# ------------------------------------------------------------ vapor
rng = np.random.default_rng(4)
STEAM = [(rng.random(), rng.uniform(-1, 1), rng.uniform(0.6, 1.3)) for _ in range(26)]
def steam(layer_draw, A, t):
    k = ease(t, 1.0, 1.8) * (1 - ease(t, 7.3, 7.9))
    k = max(k, ease(t, 29.8, 30.4) * (1 - ease(t, 32.6, 33.2)))
    if k <= 0 or 'shower_head' not in A:
        return
    hx, hy, hz = A['shower_head']
    vx, vy, _ = A.get('shower_valve', A['shower_head'])
    span = max(200, vy - hy)
    for (ph, side, sz) in STEAM:
        u = (t * 0.18 * sz + ph) % 1.0
        x = hx + side * (60 + 260 * u) + 30 * math.sin(t * 1.3 + ph * 10)
        y = hy + span * (1.1 - 1.25 * u)
        r = 50 + 150 * u * sz
        al = int(110 * k * math.sin(u * math.pi))
        layer_draw.ellipse([x - r, y - r, x + r, y + r], fill=(235, 242, 250, al))

# ------------------------------------------------------------ composición
def compose(f, rgba, A):
    t = f / FPS
    img = BG.copy()
    if A and 'heater_c' in A:
        cx, cy, _ = A['heater_c']
        add_sprite(img, BACKLIGHT, cx, min(cy, 1100), 0.55)
    else:
        add_sprite(img, BACKLIGHT, W / 2, 950, 0.55)
    if rgba is not None:
        r = rgba.astype(np.float32)
        al = r[..., 3:4] / 255.0
        img = img * (1 - al) + r[..., :3] * al
    # ---------- glow / neón (capa a 1/4 de resolución, luego difuminada)
    gw, gh = W // 4, H // 4
    g = Image.new('RGB', (gw, gh), (0, 0, 0))
    gd = ImageDraw.Draw(g)
    lv = A.get('rod_level', 0) if A else 0
    if lv > 0.01 and A.get('rod_pts'):
        pts = A['rod_pts']
        n = len(pts) // 2
        for seg in (pts[:n], pts[n:]):
            q = [(p[0] / 4, p[1] / 4) for p in seg if p[2] > 0]
            if len(q) > 1:
                c = (int(255 * lv), int(80 * lv), int(20 * lv))
                gd.line(q, fill=c, width=6)
    ins = win(t, 11.0, 15.2, 0.4, 0.6)
    if ins > 0 and A and A.get('insul_pts'):
        for p in A['insul_pts']:
            if p[2] > 0:
                r = 5
                c = (int(255 * ins * 0.55), int(200 * ins * 0.55), int(20 * ins * 0.55))
                gd.ellipse([p[0] / 4 - r, p[1] / 4 - r, p[0] / 4 + r, p[1] / 4 + r], fill=c)
    glow = np.asarray(g.filter(ImageFilter.GaussianBlur(7)), np.float32)
    glow2 = np.asarray(g.filter(ImageFilter.GaussianBlur(2)), np.float32)
    # bloom suave general (zonas brillantes)
    small = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((gw, gh), Image.BILINEAR)
    sm = np.asarray(small, np.float32)
    lum = sm.max(axis=2, keepdims=True)
    bright = sm * np.clip((lum - 170) / 85, 0, 1)
    bloom = np.asarray(Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), np.float32)
    G = glow * 1.6 + glow2 * 0.9 + bloom * 0.35
    Gup = np.asarray(Image.fromarray(np.clip(G, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    img = 255 - (255 - img) * (255 - Gup) / 255.0   # mezcla "screen"
    # ---------- ligero desenfoque cinematográfico + viñeta
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    soft = np.asarray(base.filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    img = img * 0.8 + soft * 0.2
    img *= VIG
    # ---------- vapor
    if A:
        st = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        A4 = {k: ([v[0] / 4, v[1] / 4, v[2]] if isinstance(v, list) and len(v) == 3 and not isinstance(v[0], list) else v) for k, v in A.items()}
        steam_small(sd, A4, t)
        st = st.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC)
        sa = np.asarray(st, np.float32)
        al = sa[..., 3:4] / 255.0
        img = img * (1 - al) + sa[..., :3] * al
    # ---------- destello en el cambio a corte y en el "pop"
    fl = max(win(t, 7.95, 8.35, 0.05, 0.3) * 0.45, win(t, 57.05, 57.5, 0.04, 0.35) * 0.5)
    if fl > 0:
        img = img * (1 - fl) + np.array([200, 240, 255], np.float32) * fl
    # ---------- capa de UI (nítida, sin desenfoque)
    ui = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ui)
    if A:
        draw_labels(dr, A, t)
    clock(dr, t, 250, 700, 120)
    thermometer(dr, t, 140, 620, 1120)
    question(dr, t)
    outro(dr, t)
    subtitle_layer(t, dr)
    ua = np.asarray(ui, np.float32)
    al = ua[..., 3:4] / 255.0
    # brillo neón suave detrás de los textos
    img = img * (1 - al) + ua[..., :3] * al
    # ---------- fundido a negro final
    fade = ease(t, 59.55, 60.25)
    img *= (1 - fade)
    return np.clip(img, 0, 255).astype(np.uint8)

def steam_small(sd, A4, t):
    k = ease(t, 1.0, 1.8) * (1 - ease(t, 7.3, 7.9))
    k = max(k, ease(t, 29.8, 30.4) * (1 - ease(t, 32.6, 33.2)))
    if k <= 0 or 'shower_head' not in A4:
        return
    hx, hy, hz = A4['shower_head']
    if hz <= 0:
        return
    vy = A4.get('shower_valve', A4['shower_head'])[1]
    span = max(50, (vy - hy) * 1.6)
    for (ph, side, sz) in STEAM:
        u = (t * 0.2 * sz + ph) % 1.0
        x = hx + side * (12 + 70 * u) + 8 * math.sin(t * 1.3 + ph * 10)
        y = hy + span * (1.0 - 1.15 * u)
        r = 10 + 34 * u * sz
        al = int(120 * k * math.sin(u * math.pi))
        sd.ellipse([x - r, y - r, x + r, y + r], fill=(235, 242, 250, al))

yv, xv = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.28 * (((xv - W / 2) / (W * 0.75)) ** 2 + ((yv - H / 2) / (H * 0.7)) ** 2))[..., None]
VIG = np.clip(VIG, 0.6, 1.0)
del yv, xv

def draw_labels(dr, A, t):
    E = A.get('E', 0)
    # despiece (todas las piezas)
    L = [('casing', [('carcasa', False)], 9.0, (110, 300)),
         ('insul', [('aislante', False)], 9.3, (-150, -260)),
         ('tank', [('tanque', False)], 9.6, (-200, 220)),
         ('rods', [('varillas', False)], 9.9, (170, 150)),
         ('thermo', [('termostato', False)], 10.2, (190, -110)),
         ('dip', [('tubos', False)], 10.5, (-230, -160)),
         ('anode', [('ánodo', False)], 10.8, (170, -230)),
         ('tpv', [('válvula', False)], 11.1, (-120, 190))]
    for key, parts, t0, off in L:
        if key == 'insul' and t > 11.1:
            parts = [('aislante', True)]
        label(dr, A, key, parts, t, t0, 12.85, off, size=46)
    label(dr, A, 'insul_cut', [('capa', False), ('aislante', True)], t, 13.0, 15.3, (-160, -330), size=64)
    label(dr, A, 'thermos', [('como', False), ('un', False), ('termo', True)], t, 13.65, 15.25, (60, -380), size=58)
    label(dr, A, 'rods_tip', [('resistencias', True)], t, 15.92, 22.05, (-120, -330), size=70)
    label(dr, A, 'water_top', [('agua', False), ('caliente', True)], t, 23.55, 28.3, (-120, -300), size=62)
    label(dr, A, 'water_bot', [('agua', False), ('fría', True)], t, 24.9, 28.3, (-110, 260), size=62)
    label(dr, A, 'hot', [('salida', False), ('caliente', True)], t, 29.3, 31.1, (-260, -180), size=60)
    label(dr, A, 'dip', [('tubo', False), ('de', False), ('agua', True), ('fría', True)], t, 33.9, 39.45, (260, -300), size=60)
    label(dr, A, 'thermo', [('termostato', True)], t, 39.84, 46.65, (-60, -330), size=70)
    label(dr, A, 'anode', [('barra', False), ('protectora', True)], t, 47.76, 53.35, (-40, -360), size=66)

# ------------------------------------------------------------ main
def load_anchors(d):
    A = {}
    for p in sorted(glob.glob(os.path.join(d, 'anchors_*.json'))):
        for k, v in json.load(open(p)).items():
            A[int(k)] = v
    return A

if __name__ == '__main__':
    d = sys.argv[1]
    f0, f1 = int(sys.argv[2]), int(sys.argv[3])
    mode = sys.argv[4] if len(sys.argv) > 4 else 'raw'
    frames = None
    if mode == 'png' and len(sys.argv) > 6:
        frames = [int(x) for x in sys.argv[6].split(',')]
    AN = load_anchors(d)
    out = sys.stdout.buffer
    last_rgba, last_A = None, {}
    for f in (frames if frames else range(f0, f1)):
        p = os.path.join(d, 'f%05d.png' % f)
        if os.path.exists(p):
            rgba = np.asarray(Image.open(p).convert('RGBA'))
            last_rgba = rgba
        else:
            rgba = last_rgba
        A = AN.get(f, last_A)
        last_A = A
        fr = compose(f, rgba, A)
        if mode == 'png':
            Image.fromarray(fr).save(os.path.join(sys.argv[5], 'c%05d.png' % f))
        else:
            out.write(fr.tobytes())
