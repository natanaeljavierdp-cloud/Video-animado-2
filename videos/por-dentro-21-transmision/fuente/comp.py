# Composicion 2D: fondo, glow, desenfoque suave, etiquetas, subtitulos, graficos -> ffmpeg
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
T_MAIN = 65.5
NFR = int(round(T_MAIN * FPS))
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FXB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
YEL = (255, 214, 10); WHT = (255, 255, 255); CYA = (34, 229, 255); RED = (255, 42, 58)
_fc = {}
def font(sz, f=FB):
    k = (sz, f)
    if k not in _fc: _fc[k] = ImageFont.truetype(f, sz)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def sstep(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease(t, a, b): return sstep((t - a) / (b - a)) if b > a else float(t >= b)
def back_out(x, s=1.7):
    x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def win(t, a, b, fi=0.2, fo=0.2):
    return ease(t, a, a + fi) * (1 - ease(t, b - fo, b))

# ------------------------------------------------------------- fondo
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
g = (yy / H)[..., None]
BG = hx('#0F1724') * (1 - g) + hx('#1E2A3D') * g
r = np.sqrt(((xx - 540) / 620) ** 2 + ((yy - 880) / 760) ** 2)
BACKLIGHT = np.clip(1 - r, 0, 1)[..., None] ** 1.6
BG = BG + BACKLIGHT * hx('#3C6496') * 0.55
rv = np.sqrt(((xx - 540) / 900) ** 2 + ((yy - 980) / 1250) ** 2)
VIG = (1.06 - 0.42 * np.clip(rv, 0, 1.2) ** 2)[..., None]
SPOT = (np.clip(1 - np.sqrt(((xx - 540) / 700) ** 2 + ((yy - 1050) / 900) ** 2), 0, 1) ** 1.5)[..., None]
EDGE = np.clip(np.maximum((300 - yy) / 300, (yy - 1600) / 320), 0, 1)[..., None] ** 1.2

# ------------------------------------------------------------- subtitulos
KEY = {'automático', 'drive', 'motor', 'ruedas', 'aceite', 'redonda', 'ventilador', 'despacio', 'resbala', 'aceleras', 'fuerza',
       'arranca', 'engranajes', 'centro', 'aro', 'sol', 'planetas', 'velocidad', 'cambios', 'computadora', 'acelerador', 'presión',
       'discos', 'frenan', 'dentro', 'vivo', 'pegados', 'raros', 'frenas', 'pieza', 'rápido', 'comentarios', 'síguenos'}

def norm(w):
    return w.lower().strip('¿?¡!.,:;…"\'')

FUNC = {'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'de', 'a', 'en', 'y', 'o', 'que', 'con', 'al', 'del', 'sus', 'mis', 'muy', 'qué', 'se', 'lo', 'no', 'para', 'tan', 'por', 'hay'}

def chunks(words):
    # frases por puntuacion
    phrases = []; cur = []
    for w in words:
        cur.append(w)
        if w['text'][-1] in '.,?:…"':
            phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    out = []
    for ph in phrases:
        groups = []; cur = []
        for w in ph:
            cur.append(w)
            chars = sum(len(x['text']) + 1 for x in cur)
            if len(cur) >= 4 or chars >= 17:
                carry = []
                while len(cur) > 1 and norm(cur[-1]['text']) in FUNC:
                    carry.insert(0, cur.pop())
                groups.append(cur); cur = carry
        if cur:
            if groups and len(cur) == 1 and len(groups[-1]) < 4 and sum(len(x['text']) + 1 for x in groups[-1] + cur) <= 20:
                groups[-1] = groups[-1] + cur
            else:
                if groups and len(cur) == 1 and len(groups[-1]) >= 2:
                    prev = groups[-1]
                    cur.insert(0, prev.pop())
                    while len(prev) > 1 and norm(prev[-1]['text']) in FUNC:
                        cur.insert(0, prev.pop())
                groups.append(cur)
        out += groups
    res = []
    for i, c in enumerate(out):
        a = c[0]['start'] - 0.05
        b = out[i + 1][0]['start'] - 0.05 if i + 1 < len(out) else c[-1]['end'] + 0.4
        b = min(b, c[-1]['end'] + 0.6)
        res.append((a, b, c))
    return res

def draw_rich(dr, cx, cy, parts, fnt, stroke, anchor_center=True, scale=1.0):
    total = sum(fnt.getlength(t) for t, c in parts)
    x = cx - total / 2 if anchor_center else cx
    for t, c in parts:
        dr.text((x, cy), t, font=fnt, fill=c + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255), anchor='lm')
        x += fnt.getlength(t)
    return total

def word_parts(c):
    parts = []
    for j, w in enumerate(c):
        t = w['text'].upper()
        col = YEL if norm(w['text']) in KEY else WHT
        parts.append((t + (' ' if j < len(c) - 1 else ''), col))
    return parts

# ------------------------------------------------------------- etiquetas (ancla, inicio, fin, partes, dx, dy)
N_ = None
LBL = [  # ancla, inicio, fin, partes, x absoluta (None = sobre el ancla), y absoluta
    ('conv', 9.4, 12.35, [('CONVERTIDOR', YEL), (' DE PAR', WHT)], N_, 470),
    ('pump', 9.8, 12.35, [('BOMBA', YEL), (' DE ACEITE', WHT)], N_, 560),
    ('clA', 10.2, 12.35, [('EMBRAGUES', YEL)], N_, 650),
    ('pg1', 10.6, 12.35, [('ENGRANAJES ', WHT), ('PLANETARIOS', YEL)], N_, 740),
    ('tcm', 11.0, 12.35, [('COMPUTADORA', YEL)], N_, 1180),
    ('vb', 11.4, 12.35, [('CUERPO DE ', WHT), ('VÁLVULAS', YEL)], N_, 1290),
    ('imp', 13.3, 18.4, [('IMPULSOR', YEL), (' · MOTOR', WHT)], N_, 480),
    ('tur', 16.4, 18.4, [('TURBINA', YEL), (' · RUEDAS', WHT)], N_, 580),
    ('sta', 14.4, 18.4, [('ESTATOR', YEL)], N_, 1420),
    ('conv', 18.6, 26.5, [('CONVERTIDOR', YEL), (' DE PAR', WHT)], N_, 480),
    ('sun', 31.3, 37.8, [('SOL', YEL)], 'auto', 480),
    ('planet', 32.7, 37.8, [('PLANETAS', YEL)], 'auto', 580),
    ('carrier', 33.6, 37.8, [('PORTA', WHT), ('PLANETAS', YEL)], 'auto', 1330),
    ('ring', 35.0, 37.8, [('ARO ', YEL), ('(CORONA)', WHT)], 'auto', 1430),
    ('sun', 41.9, 44.3, [('SOL ', WHT), ('FRENADO', YEL)], 300, 480),
    ('carrier', 39.8, 47.8, [('SALIDA', YEL), (' → RUEDAS', WHT)], 300, 1380),
    ('ring', 39.35, 41.8, [('ARO ', WHT), ('FRENADO', YEL)], 300, 1490),
    ('tcm', 49.7, 55.8, [('COMPUTADORA', YEL)], N_, 490),
    ('vb', 54.3, 58.1, [('CUERPO DE ', WHT), ('VÁLVULAS', YEL)], N_, 1650),
    ('clB', 55.9, 58.2, [('EMBRAGUE', YEL), (' (DISCOS)', WHT)], N_, 500),
]
SUB_TOP = 430  # las etiquetas no suben de aqui (zona de subtitulos)

def draw_label(ov, glow, a, t, t0, t1, parts, dx, dy, fsz=50):
    k = win(t, t0, t1, 0.25, 0.25)
    if k <= 0.01 or a is None or a[2] <= 0: return
    ax, ay = a[0], a[1]
    if not (-200 < ax < W + 200 and -200 < ay < H + 200): return
    fnt = font(fsz)
    tw = sum(fnt.getlength(p[0]) for p in parts)
    if dx == 'auto': dx = 270 if ax < 540 else 810
    bx = clamp(ax if dx is None else dx, tw / 2 + 40, W - tw / 2 - 40)
    by = clamp(dy, SUB_TOP, H - 140)
    # linea animada (crece)
    grow = ease(t, t0, t0 + 0.35)
    ty_ = by + fsz * 0.62 if ay > by else by - fsz * 0.62
    ex = ax + (bx - ax) * grow; ey = ay + (ty_ - ay) * grow
    gd = ImageDraw.Draw(glow)
    ga = int(255 * k)
    gd.line([(ax, ay), (ex, ey)], fill=CYA + (ga,), width=9)
    gd.ellipse([ax - 13, ay - 13, ax + 13, ay + 13], fill=CYA + (ga,))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(ax, ay), (ex, ey)], fill=(0, 0, 0, 255), width=7)
    d.line([(ax, ay), (ex, ey)], fill=(255, 255, 255, 255), width=3)
    d.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=3)
    if grow > 0.6:
        kt = back_out((t - t0 - 0.2) / 0.3)
        f2 = font(max(10, int(fsz * (0.7 + 0.3 * kt))))
        # subrayado neon
        tw2 = sum(f2.getlength(p[0]) for p in parts)
        uy = by + fsz * 0.62 if ay > by else by - fsz * 0.62
        d.line([(bx - tw2 / 2, uy), (bx + tw2 / 2, uy)], fill=(0, 0, 0, 255), width=7)
        d.line([(bx - tw2 / 2, uy), (bx + tw2 / 2, uy)], fill=YEL + (255,), width=3)
        gd.line([(bx - tw2 / 2, uy), (bx + tw2 / 2, uy)], fill=YEL + (int(ga * 0.7),), width=8)
        draw_rich(d, bx, by, parts, f2, 7)
    if k < 1:
        al = np.array(lay.split()[3], np.float32) * k
        lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

def badge(ov, glow, cx, cy, parts, k, fsz=60, col=CYA, pad=34, sc=1.0):
    if k <= 0.01: return
    fnt = font(int(fsz * sc))
    tw = sum(fnt.getlength(p[0]) for p in parts)
    w2 = tw / 2 + pad; h2 = fsz * sc * 0.62 + pad * 0.45
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], radius=int(h2 * 0.6), fill=(10, 18, 32, 215), outline=col + (255,), width=5)
    draw_rich(d, cx, cy, parts, fnt, 7)
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], radius=int(h2 * 0.6), outline=col + (int(255 * k),), width=12)
    if k < 1:
        al = np.array(lay.split()[3], np.float32) * k
        lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

# ------------------------------------------------------------- graficos especiales
def solar_icon(ov, glow, t, cx, cy, k):
    if k <= 0.01: return
    s = 0.6 + 0.4 * back_out(k)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gd = ImageDraw.Draw(glow)
    R = 150 * s
    d.ellipse([cx - R, cy - R * 0.42, cx + R, cy + R * 0.42], outline=(255, 255, 255, 200), width=4)
    gd.ellipse([cx - R, cy - R * 0.42, cx + R, cy + R * 0.42], outline=CYA + (200,), width=10)
    rs = 46 * s
    for i in range(12):
        a = 2 * math.pi * i / 12 + t
        d.line([(cx + math.cos(a) * rs * 1.25, cy + math.sin(a) * rs * 1.25), (cx + math.cos(a) * rs * 1.6, cy + math.sin(a) * rs * 1.6)], fill=YEL + (255,), width=7)
    d.ellipse([cx - rs, cy - rs, cx + rs, cy + rs], fill=YEL + (255,), outline=(0, 0, 0, 255), width=5)
    gd.ellipse([cx - rs * 1.5, cy - rs * 1.5, cx + rs * 1.5, cy + rs * 1.5], fill=YEL + (150,))
    for i in range(3):
        a = 2 * math.pi * i / 3 + t * 1.6
        px, py = cx + math.cos(a) * R, cy + math.sin(a) * R * 0.42
        pr = 22 * s
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(47, 111, 224, 255), outline=(0, 0, 0, 255), width=4)
    if k < 1:
        al = np.array(lay.split()[3], np.float32) * k; lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

def gear_indicator(ov, glow, t, cx, cy):
    k = win(t, 40.25, 48.0, 0.25, 0.4)
    if k <= 0.01: return
    g = '1' if t < 42.8 else '2' if t < 45.0 else '3'
    tchange = 40.25 if g == '1' else 42.8 if g == '2' else 45.0
    pk = back_out((t - tchange) / 0.35, 2.4)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gd = ImageDraw.Draw(glow)
    R = 105
    d.rounded_rectangle([cx - R, cy - R, cx + R, cy + R], radius=34, fill=(10, 18, 32, 225), outline=CYA + (255,), width=6)
    gd.rounded_rectangle([cx - R, cy - R, cx + R, cy + R], radius=34, outline=CYA + (255,), width=16)
    fs = int(150 * (0.6 + 0.4 * pk))
    d.text((cx, cy + 6), g, font=font(fs), fill=YEL + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255), anchor='mm')
    d.text((cx, cy + R + 44), 'VELOCIDAD', font=font(40), fill=WHT + (255,), stroke_width=6, stroke_fill=(0, 0, 0, 255), anchor='mm')
    # puntos de cambios 1 2 3
    for i, s_ in enumerate('123'):
        x = cx - 60 + i * 60; y = cy - R - 40
        on = s_ == g
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(YEL if on else (60, 72, 92)) + (255,), outline=(0, 0, 0, 255), width=3)
    if k < 1:
        al = np.array(lay.split()[3], np.float32) * k; lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

def speedo_icon(d, gd, cx, cy, s, t):
    R = 78 * s
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(10, 18, 32, 230), outline=CYA + (255,), width=6)
    gd.ellipse([cx - R, cy - R, cx + R, cy + R], outline=CYA + (255,), width=14)
    for i in range(9):
        a = math.radians(150 + i * 30)
        d.line([(cx + math.cos(a) * R * 0.72, cy + math.sin(a) * R * 0.72), (cx + math.cos(a) * R * 0.88, cy + math.sin(a) * R * 0.88)], fill=WHT + (255,), width=5)
    a = math.radians(160 + 200 * (0.5 + 0.45 * math.sin(t * 2.3)))
    d.line([(cx, cy), (cx + math.cos(a) * R * 0.7, cy + math.sin(a) * R * 0.7)], fill=RED + (255,), width=8)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=WHT + (255,))

def pedal_icon(d, gd, cx, cy, s, t):
    press = 0.5 + 0.5 * math.sin(t * 3.0)
    ang = math.radians(-25 + 15 * press)
    w, h = 62 * s, 120 * s
    pts = []
    for (px, py) in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x = px * math.cos(ang) - py * math.sin(ang); y = px * math.sin(ang) + py * math.cos(ang)
        pts.append((cx + x, cy + y))
    d.rounded_rectangle([cx - 85 * s, cy - 85 * s, cx + 85 * s, cy + 85 * s], radius=int(30 * s), fill=(10, 18, 32, 230), outline=CYA + (255,), width=6)
    gd.rounded_rectangle([cx - 85 * s, cy - 85 * s, cx + 85 * s, cy + 85 * s], radius=int(30 * s), outline=CYA + (255,), width=14)
    d.polygon(pts, fill=(200, 208, 220, 255), outline=(0, 0, 0, 255))
    for i in range(4):
        f = -0.3 + i * 0.2
        x0 = -w * 0.35; x1 = w * 0.35; y = h * f
        p0 = (cx + x0 * math.cos(ang) - y * math.sin(ang), cy + x0 * math.sin(ang) + y * math.cos(ang))
        p1 = (cx + x1 * math.cos(ang) - y * math.sin(ang), cy + x1 * math.sin(ang) + y * math.cos(ang))
        d.line([p0, p1], fill=(60, 66, 76, 255), width=5)

def sensors(ov, glow, t, anc):
    k1 = win(t, 51.0, 54.6, 0.3, 0.4); k2 = win(t, 52.6, 54.6, 0.3, 0.4)
    if k1 <= 0.01: return
    tcm = anc.get('tcm')
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); gd = ImageDraw.Draw(glow)
    items = []
    if k1 > 0.01: items.append((230, 1430, k1, 'speed', 'VELOCIDAD'))
    if k2 > 0.01: items.append((850, 1430, k2, 'pedal', 'ACELERADOR'))
    for (cx, cy, k, kind, lab) in items:
        s = 0.5 + 0.5 * back_out(k)
        (speedo_icon if kind == 'speed' else pedal_icon)(d, gd, cx, cy, s, t)
        d.text((cx, cy + 125 * s), lab, font=font(int(38 * s)), fill=WHT + (255,), stroke_width=6, stroke_fill=(0, 0, 0, 255), anchor='mm')
        if tcm and tcm[2] > 0:
            tx, ty = tcm[0], tcm[1]
            for j in range(7):
                u = (j / 7 + t * 0.9) % 1.0
                px = cx + (tx - cx) * u; py = cy - 90 + (ty - (cy - 90)) * u - 120 * math.sin(math.pi * u)
                rr = 9
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=CYA + (255,), outline=(0, 0, 0, 255), width=2)
                gd.ellipse([px - 18, py - 18, px + 18, py + 18], fill=CYA + (int(200 * k),))
    kk = min(k1, 1.0)
    if kk < 1:
        al = np.array(lay.split()[3], np.float32) * kk; lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

def big_text(ov, glow, t, lines, t0, t1, cy, fsz=96, stagger=0.25):
    k = win(t, t0, t1, 0.2, 0.3)
    if k <= 0.01: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, parts in enumerate(lines):
        kp = back_out((t - t0 - i * stagger) / 0.4, 2.0)
        if kp <= 0.01: continue
        f = font(max(8, int(fsz * kp)))
        draw_rich(d, W / 2, cy + i * fsz * 1.12, parts, f, 10)
    if k < 1:
        al = np.array(lay.split()[3], np.float32) * k; lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    ov.alpha_composite(lay)

# ------------------------------------------------------------- frame
def compose(fi, rgba, anc, subs):
    t = fi / FPS
    a = rgba[..., 3:4].astype(np.float32) / 255
    rgb = rgba[..., :3].astype(np.float32) / 255
    # ajuste de color (mas vivo y brillante)
    rgb = np.clip(rgb * 1.22 + 0.01, 0, 1)
    lum = (rgb * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    rgb = np.clip(lum + (rgb - lum) * 1.18, 0, 1)
    img = BG * (1 - a) + rgb * a
    img = img * VIG + SPOT * hx('#2B4A78') * 0.10
    # glow (bloom) suave
    small = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    sm = np.asarray(small).astype(np.float32) / 255
    sl = (sm * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    br = sm * np.clip((sl - 0.5) / 0.5, 0, 1)
    bri = Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
    img = img + np.asarray(bri).astype(np.float32) / 255 * 0.55
    # desenfoque ligero en los bordes superior/inferior
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    bl = np.asarray(pil.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    img = img * (1 - EDGE * 0.85) + bl * (EDGE * 0.85)
    base = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # etiquetas
    for (key, t0, t1, parts, dx, dy) in LBL:
        if t0 - 0.1 <= t <= t1 + 0.1:
            draw_label(ov, glow, anc.get(key), t, t0, t1, parts, dx, dy)
    # escena convertidor: despacio / aceleras
    badge(ov, glow, W / 2, 1560, [('DESPACIO: ', WHT), ('EL ACEITE RESBALA', YEL)], win(t, 18.7, 22.35), fsz=48, col=CYA,
          sc=0.8 + 0.2 * back_out((t - 18.7) / 0.35))
    badge(ov, glow, W / 2, 1560, [('ACELERAS: ', WHT), ('EL ACEITE EMPUJA', YEL)], win(t, 22.5, 26.5), fsz=48, col=RED,
          sc=0.8 + 0.2 * back_out((t - 22.5) / 0.35))
    # sol y planetas (comparacion)
    badge(ov, glow, W / 2, 1560, [('ENGRANAJES ', WHT), ('PLANETARIOS', YEL)], win(t, 29.4, 37.8, 0.25, 0.3), fsz=50, col=CYA,
          sc=0.8 + 0.2 * back_out((t - 29.4) / 0.35))
    solar_icon(ov, glow, t, 540, 1720, win(t, 36.0, 37.85, 0.3, 0.3))
    gear_indicator(ov, glow, t, 850, 1470)
    badge(ov, glow, 300, 1600, [('TODO GIRA ', WHT), ('JUNTO', YEL)], win(t, 45.0, 47.8), fsz=44, col=CYA,
          sc=0.8 + 0.2 * back_out((t - 45.0) / 0.35))
    sensors(ov, glow, t, anc)
    # pregunta al publico
    big_text(ov, glow, t, [[('¿AUTOMÁTICO', YEL)], [('O ', WHT), ('DE CAMBIOS?', YEL)]], 58.3, 62.2, 1180, fsz=104)
    # frase final
    big_text(ov, glow, t, [[('SÍGUENOS', YEL), (' PARA VER', WHT)], [('MÁS COSAS…', WHT)], [('POR ', WHT), ('DENTRO.', YEL)]], 62.4, 65.5, 560, fsz=98, stagger=0.3)
    # subtitulos
    if t < 62.3:
        for (s0, s1, c) in subs:
            if s0 <= t < s1:
                kp = back_out((t - s0) / 0.16, 2.0)
                f = font(int(86 * (0.82 + 0.18 * kp)))
                parts = word_parts(c)
                tw = sum(f.getlength(p[0]) for p in parts)
                if tw > W - 80:
                    f = font(int(86 * (W - 80) / tw * (0.82 + 0.18 * kp)))
                d = ImageDraw.Draw(ov)
                draw_rich(d, W / 2, 300 - 14 * (1 - kp), parts, f, 10)
                break
    # glow neon
    gsm = glow.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    ga = np.asarray(gsm).astype(np.float32) / 255
    out = np.asarray(base).astype(np.float32) / 255
    out[..., :3] = np.clip(out[..., :3] + ga[..., :3] * ga[..., 3:4] * 0.9, 0, 1)
    outimg = Image.fromarray((out * 255).astype(np.uint8)).convert('RGBA')
    outimg.alpha_composite(ov)
    res = np.asarray(outimg.convert('RGB')).astype(np.float32)
    # fundido a negro
    fade = 1 - ease(t, 64.7, 65.45)
    if fade < 1: res = res * fade
    return res.astype(np.uint8)

def load_words(p):
    return json.load(open(p))['words']

if __name__ == '__main__':
    mode = sys.argv[1]
    rdir = sys.argv[2]
    words = [w for w in load_words(sys.argv[3]) if w.get('type') == 'word']
    subs = chunks(words)
    anc = {}
    for f in os.listdir(rdir):
        if f.startswith('anchors_'):
            anc.update(json.load(open(os.path.join(rdir, f))))
    if mode == 'test':
        out = sys.argv[4]
        for f in sorted(os.listdir(rdir)):
            if f.startswith('f') and f.endswith('.png'):
                fi = int(f[1:6])
                im = np.asarray(Image.open(os.path.join(rdir, f)).convert('RGBA'))
                res = compose(fi, im, anc.get(str(fi), {}), subs)
                Image.fromarray(res).save(os.path.join(out, 'c%05d.png' % fi))
                print('ok', fi, flush=True)
    else:
        outmp4 = sys.argv[4]; audio = sys.argv[5]; closer = sys.argv[6]
        cmd = ['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
               '-i', audio, '-map', '0:v', '-map', '1:a',
               '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
               '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest', '-movflags', '+faststart', outmp4]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=open(outmp4 + '.log', 'w'))
        for fi in range(NFR):
            fn = os.path.join(rdir, 'f%05d.png' % fi)
            im = np.asarray(Image.open(fn).convert('RGBA'))
            res = compose(fi, im, anc.get(str(fi), {}), subs)
            p.stdin.write(res.tobytes())
            if fi % 96 == 0: print('comp', fi, flush=True)
        # cierre (despues del fundido a negro)
        dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', closer, '-vf', 'fps=24,scale=1080:1920:flags=lanczos,format=rgb24',
                              '-f', 'rawvideo', '-'], capture_output=True).stdout
        fsz = W * H * 3
        nc = len(dec) // fsz
        for i in range(nc):
            p.stdin.write(dec[i * fsz:(i + 1) * fsz])
        print('closer frames', nc, flush=True)
        p.stdin.close(); p.wait()
        print('done')
