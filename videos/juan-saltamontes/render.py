# Versículo y Contexto — "Juan el Bautista comía saltamontes" (corto)
# Motion graphics 2D cuadro por cuadro: Pillow + numpy + ffmpeg
import math, sys, os, json, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
VOICE_END = 24.72
DUR = 25.08
NFRAMES = int(round(DUR * FPS))
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
SS = 2

# ------------------------------------------------------------------ utilidades
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def sstep(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def eback(x):
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def prog(t, a, b): return clamp((t - a) / (b - a))
def hexc(s): s = s.lstrip('#'); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))

@functools.lru_cache(None)
def F(name, size):
    return ImageFont.truetype(os.path.join(FD, name), size)

FREEZES = [(1.55, 1.85), (10.68, 10.98)]
def anim_t(t):
    out = t
    for a, b in FREEZES:
        if t > a: out -= min(t, b) - a
    return out
def in_freeze(t):
    return any(a <= t < b for a, b in FREEZES)

@functools.lru_cache(4000)
def text_img(txt, font, size, color, shadow=0, stroke=0, stroke_col=None, track=0):
    f = F(font, size)
    if track:
        ws = [f.getbbox(c)[2] - f.getbbox(c)[0] if c != ' ' else size * 0.35 for c in txt]
        tw = int(sum(ws) + track * (len(txt) - 1)) + 8
        asc, desc = f.getmetrics(); th = asc + desc + 8
        im = Image.new('RGBA', (tw, th)); d = ImageDraw.Draw(im); x = 4
        for c, w_ in zip(txt, ws):
            d.text((x - f.getbbox(c)[0] if c != ' ' else x, 4), c, font=f, fill=color); x += w_ + track
        return im
    bb = f.getbbox(txt, stroke_width=stroke)
    pad = 6 + shadow * 2
    tw, th = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    im = Image.new('RGBA', (tw, th))
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=color, stroke_width=stroke, stroke_fill=stroke_col)
    if shadow:
        sh = Image.new('RGBA', im.size)
        a = im.getchannel('A').filter(ImageFilter.GaussianBlur(shadow))
        sh.putalpha(a.point(lambda v: int(v * 0.55)))
        sh2 = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh2.paste(sh, (0, shadow // 2))
        im = Image.alpha_composite(sh2, im)
    return im

def put(dst, im, cx, cy, alpha=1.0, scale=1.0, anchor='c'):
    if im is None or alpha <= 0.003: return
    if abs(scale - 1) > 0.002:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        im = im.copy(); a = im.getchannel('A').point(lambda v: int(v * alpha)); im.putalpha(a)
    if anchor == 'c': x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    elif anchor == 'l': x, y = int(cx), int(cy - im.height / 2)
    elif anchor == 'r': x, y = int(cx - im.width), int(cy - im.height / 2)
    elif anchor == 'tl': x, y = int(cx), int(cy)
    dst.paste(im, (x, y), im)

def vgrad(w, h, stops):
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3))
    for c in range(3):
        out[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    return np.repeat(out[:, None, :], w, 1)

def blob_noise(w, h, cell, seed, amp):
    r = np.random.default_rng(seed)
    small = (r.random((h // cell + 2, w // cell + 2)) * 255).astype(np.uint8)
    im = Image.fromarray(small).resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC).crop((cell, cell, cell + w, cell + h))
    return (np.asarray(im, np.float32) / 255 - 0.5) * amp

def ridge(w, base, comps, seed):
    r = np.random.default_rng(seed); xs = np.arange(w)
    y = np.full(w, float(base))
    for amp, per in comps:
        y += amp * np.sin(xs / per * 2 * np.pi + r.random() * 6.28)
    return y

def fill_below(arr_rgba, ys, col_top, col_bot, outline=None, ow=3, alpha=255):
    h, w = arr_rgba.shape[:2]
    Y = np.arange(h)[:, None]
    mask = Y >= ys[None, :]
    frac = np.clip((Y - ys[None, :]) / 500.0, 0, 1)
    for c in range(3):
        arr_rgba[..., c] = np.where(mask, col_top[c] + (col_bot[c] - col_top[c]) * frac, arr_rgba[..., c])
    arr_rgba[..., 3] = np.where(mask, alpha, arr_rgba[..., 3])
    if outline is not None:
        m2 = (Y >= ys[None, :]) & (Y < ys[None, :] + ow)
        for c in range(3): arr_rgba[..., c] = np.where(m2, outline[c], arr_rgba[..., c])

# ------------------------------------------------------------------ capas de fondo (más grandes que el cuadro)
LW, LH = 1400, 2300

@functools.lru_cache(None)
def desert_layers(kind):
    """kind: 'sunset' | 'judea' | 'night' | 'sunset2'"""
    if kind == 'night':
        sky = vgrad(LW, LH, [(0, (8, 16, 30)), (0.45, (20, 34, 60)), (0.62, (52, 52, 78)), (1, (30, 30, 48))])
        r = np.random.default_rng(3)
        for _ in range(260):
            x, y = r.integers(0, LW), r.integers(0, int(LH * 0.6)); b = r.random()
            sky[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = np.maximum(sky[max(0, y - 1):y + 2, max(0, x - 1):x + 2], 120 + 135 * b)
        far = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
        m = np.zeros((LH, LW, 4), np.float32)
        fill_below(m, ridge(LW, LH * 0.62, [(40, 700), (18, 230)], 5), (22, 34, 56), (14, 24, 40), outline=GOLDB, ow=2)
        mid = Image.fromarray(m.astype(np.uint8))
        n = np.zeros((LH, LW, 4), np.float32)
        fill_below(n, ridge(LW, LH * 0.80, [(55, 900), (20, 300)], 9), (12, 20, 34), (6, 12, 22), outline=(120, 100, 60), ow=2)
        near = Image.fromarray(n.astype(np.uint8))
        return far, mid, near
    if kind == 'judea':
        sky = vgrad(LW, LH, [(0, (247, 236, 214)), (0.35, (246, 214, 160)), (0.58, (238, 170, 102)), (1, (200, 130, 80))])
    else:
        sky = vgrad(LW, LH, [(0, (248, 238, 218)), (0.3, (247, 222, 178)), (0.56, (241, 178, 108)), (1, (210, 130, 70))])
    far = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(far)
    sx, sy = (int(LW * 0.66), int(LH * 0.555)) if kind != 'sunset2' else (int(LW * 0.38), int(LH * 0.57))
    glow = Image.new('RGBA', (LW, LH)); gd = ImageDraw.Draw(glow)
    for rr, a in [(420, 40), (300, 60), (200, 90)]:
        gd.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=(255, 226, 160, a))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    far = Image.alpha_composite(far, glow); d = ImageDraw.Draw(far)
    d.ellipse((sx - 110, sy - 110, sx + 110, sy + 110), fill=(255, 236, 190, 255))
    fa = np.asarray(far).astype(np.float32).copy()
    if kind == 'judea':
        ys = ridge(LW, LH * 0.56, [(70, 420), (35, 140), (12, 47)], 21)
        ys = np.round(ys / 18) * 18  # crestas rocosas
        fill_below(fa, ys, (214, 150, 104), (196, 132, 90), outline=GOLD, ow=2)
    else:
        fill_below(fa, ridge(LW, LH * 0.575, [(45, 520), (15, 160)], 2), (222, 160, 112), (205, 140, 95), outline=None)
    far = Image.fromarray(fa.astype(np.uint8)).convert('RGB')
    m = np.zeros((LH, LW, 4), np.float32)
    fill_below(m, ridge(LW, LH * 0.63, [(60, 650), (22, 210)], 7 if kind != 'judea' else 11), (226, 152, 84), (196, 118, 60), outline=(242, 200, 130), ow=4)
    mid = Image.fromarray(m.astype(np.uint8))
    n = np.zeros((LH, LW, 4), np.float32)
    fill_below(n, ridge(LW, LH * 0.79, [(70, 800), (25, 260)], 13 if kind != 'judea' else 17), (190, 112, 56), (132, 72, 36), outline=(236, 186, 112), ow=4)
    near = Image.fromarray(n.astype(np.uint8))
    nd = ImageDraw.Draw(near)
    r = np.random.default_rng(4)
    for _ in range(14):  # matas y piedritas en línea dorada
        x = int(r.integers(60, LW - 60)); y = int(LH * 0.86 + r.integers(0, 260))
        if r.random() < 0.5:
            for k in range(5):
                a = -math.pi / 2 + (k - 2) * 0.35
                nd.line((x, y, x + 34 * math.cos(a), y + 34 * math.sin(a)), fill=(226, 180, 110, 200), width=3)
        else:
            nd.ellipse((x - 16, y - 8, x + 16, y + 8), fill=(160, 92, 46, 255), outline=(226, 180, 110, 200), width=2)
    return far, mid, near

@functools.lru_cache(None)
def parchment_layers(seed=1):
    base = vgrad(LW, LH, [(0, (246, 240, 226)), (0.5, (247, 244, 236)), (1, (238, 228, 205))])
    n = blob_noise(LW, LH, 90, seed, 18)[..., None] + blob_noise(LW, LH, 14, seed + 1, 6)[..., None]
    yy, xx = np.mgrid[0:LH, 0:LW]
    edge = ((xx / LW - 0.5) ** 2 * 1.6 + (yy / LH - 0.5) ** 2) * 60
    arr = np.clip(base + n - edge[..., None] * np.array([0.7, 0.9, 1.4]), 0, 255).astype(np.uint8)
    far = Image.fromarray(arr)
    d = ImageDraw.Draw(far)
    r = np.random.default_rng(seed)
    for _ in range(180):  # fibras
        x, y = r.integers(0, LW), r.integers(0, LH); L = r.integers(10, 40); a = r.random() * 3.14
        d.line((x, y, x + L * math.cos(a), y + L * math.sin(a)), fill=(226, 214, 186), width=1)
    mid = Image.new('RGBA', (LW, LH)); md = ImageDraw.Draw(mid)
    # dunas en línea dorada muy suave (dibujo de fondo)
    for k, (base_y, s) in enumerate([(0.70, 31), (0.76, 33), (0.83, 35)]):
        ys = ridge(LW, LH * base_y, [(40, 600), (14, 200)], s)
        md.line([(x, ys[x]) for x in range(0, LW, 6)], fill=(154, 116, 50, 70 - k * 12), width=3)
    md.ellipse((LW * 0.62 - 90, LH * 0.62 - 90, LW * 0.62 + 90, LH * 0.62 + 90), outline=(154, 116, 50, 60), width=3)
    near = Image.new('RGBA', (LW, LH)); nd = ImageDraw.Draw(near)
    m = 150
    for (x0, y0, sx, sy) in [(m, m, 1, 1), (LW - m, m, -1, 1), (m, LH - m, 1, -1), (LW - m, LH - m, -1, -1)]:
        nd.line((x0, y0, x0 + sx * 160, y0), fill=(154, 116, 50, 150), width=3)
        nd.line((x0, y0, x0, y0 + sy * 160), fill=(154, 116, 50, 150), width=3)
        nd.ellipse((x0 - 7, y0 - 7, x0 + 7, y0 + 7), fill=(154, 116, 50, 170))
    return far, mid, near

def cam_layers(frame, layers, camx, camy, zoom, depths=(0.25, 0.6, 1.0)):
    for lay, dpt in zip(layers, depths):
        z = 1 + (zoom - 1) * dpt
        cw, ch = W / z, H / z
        cx, cy = LW / 2 + camx * dpt, LH / 2 + camy * dpt
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        im = lay.resize((W, H), Image.BILINEAR, box=box)
        if im.mode == 'RGB': frame.paste(im)
        else: frame.paste(im, (0, 0), im)

def cpt(x, y, cam, depth=0.85):
    camx, camy, zoom = cam
    z = 1 + (zoom - 1) * depth
    return (W / 2 + (x - W / 2 - camx * depth) * z, H / 2 + (y - H / 2 - camy * depth) * z, z)

# ------------------------------------------------------------------ palabra gigante "LANGOSTAS"
@functools.lru_cache(None)
def big_word(dark):
    col = GOLDB if dark else GOLD
    im = text_img('LANGOSTAS', 'CinzelXB.ttf', 330, col + (255,), track=10)
    big = Image.new('RGBA', (im.width + 120, im.height + 120)); big.paste(im, (60, 60))
    return big.filter(ImageFilter.GaussianBlur(9))

def draw_big_word(frame, ta, cam, dark=False):
    camx, camy, zoom = cam
    x = W / 2 + 140 * math.sin(ta * 0.25) - camx * 0.45
    put(frame, big_word(dark), x, 1010 - camy * 0.45, alpha=0.11 if not dark else 0.13, scale=0.92 + 0.04 * zoom)

# ------------------------------------------------------------------ personajes
def _ell(cx, cy, rx, ry, rot=0, n=48):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + rx * math.cos(a) * c - ry * math.sin(a) * s, cy + rx * math.cos(a) * s + ry * math.sin(a) * c)
            for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]

def _bez(p0, p1, p2, n=20):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]

@functools.lru_cache(512)
def grasshopper(size, ext_q=0, mode='color', look_q=0):
    """Saltamontes simpático. ext_q 0..10 (pata plegada→extendida)."""
    ext = ext_q / 10
    k = size / 400 * SS
    im = Image.new('RGBA', (int(420 * k), int(300 * k))); d = ImageDraw.Draw(im)
    P = lambda x, y: (x * k, y * k)
    lw = max(2, int(size / 110 * SS))
    if mode == 'color':
        body, dark, line, wing = (164, 186, 82, 255), (112, 140, 52, 255), (62, 86, 30, 255), (204, 214, 130, 255)
    else:
        body = dark = wing = None; line = GOLD + (255,)
        lw = max(2, int(size / 90 * SS))
    def poly(pts, fill): d.polygon([P(*p) for p in pts], fill=fill, outline=line, width=lw) if fill else d.line([P(*p) for p in pts + [pts[0]]], fill=line, width=lw, joint='curve')
    def ln(pts, w=1.0): d.line([P(*p) for p in pts], fill=line, width=int(lw * w), joint='curve')
    hip = (180, 165)
    knee = (lerp(118, 70, ext), lerp(78, 150, ext))
    foot = (lerp(160, 10, ext), lerp(255, 262, ext))
    # pata trasera lejana
    ln([(hip[0] + 12, hip[1]), (knee[0] + 18, knee[1] + 6), (foot[0] + 22, foot[1])], 1.2)
    # patas delanteras
    for (a, b, c) in [((262, 192), (272, 238), (290, 252)), ((236, 198), (242, 244), (258, 254)), ((210, 200), (200, 246), (214, 255))]:
        ln([a, b, c], 1.3)
    # cuerpo
    poly(_ell(205, 172, 102, 40, -0.16), body)
    for x in (120, 145, 170):
        ln([(x, 150 + (x - 120) * -0.15), (x + 6, 196 + (x - 120) * -0.1)], 0.8)
    poly(_ell(185, 146, 88, 22, -0.2), wing)
    # pata trasera cercana (fémur grueso + tibia)
    fx, fy = knee[0] - hip[0], knee[1] - hip[1]; L = math.hypot(fx, fy); nx, ny = -fy / L, fx / L
    poly([(hip[0] + nx * 18, hip[1] + ny * 18), (knee[0] + nx * 6, knee[1] + ny * 6), (knee[0] - nx * 6, knee[1] - ny * 6), (hip[0] - nx * 18, hip[1] - ny * 18)], dark)
    ln([knee, foot, (foot[0] - 14, foot[1] + 2)], 1.4)
    # cabeza
    poly(_ell(300, 146, 46, 43, 0), body)
    ex, ey = 313 + look_q, 133
    d.ellipse([*P(ex - 18, ey - 18), *P(ex + 18, ey + 18)], fill=(255, 255, 255, 255) if mode == 'color' else None, outline=line, width=lw)
    d.ellipse([*P(ex + 3 - 8, ey - 8), *P(ex + 3 + 8, ey + 8)], fill=(30, 40, 20, 255) if mode == 'color' else line)
    if mode == 'color':
        d.ellipse([*P(ex + 6 - 3, ey - 6 - 3), *P(ex + 6 + 3, ey - 6 + 3)], fill=(255, 255, 255, 255))
        d.ellipse([*P(318, 160), *P(334, 170)], fill=(236, 150, 120, 150))
    d.arc([*P(300, 150), *P(332, 176)], 25, 115, fill=line, width=lw)
    ln(_bez((306, 108), (322, 40), (372, 26)), 0.9)
    ln(_bez((292, 106), (286, 40), (330, 18)), 0.9)
    return im.resize((int(im.width / SS), int(im.height / SS)), Image.LANCZOS)

@functools.lru_cache(64)
def john(size, ph_q):
    p = ph_q / 16 * 2 * math.pi
    k = size / 700 * SS
    im = Image.new('RGBA', (int(320 * k), int(720 * k))); d = ImageDraw.Draw(im)
    P = lambda x, y: (x * k, y * k)
    sil, robe, belt = (36, 28, 32, 255), (78, 56, 40, 255), (120, 82, 46, 255)
    bob = -abs(math.sin(p)) * 8
    # bastón
    d.line([P(232, 110 + bob), P(244, 698)], fill=(52, 38, 30, 255), width=int(10 * k))
    # piernas
    for sgn in (1, -1):
        fx = 150 + sgn * 62 * math.sin(p)
        d.line([P(150, 480 + bob), P(fx, 692)], fill=sil, width=int(26 * k))
        d.ellipse([*P(fx - 18, 680), *P(fx + 22, 700)], fill=sil)
    # túnica de pelo de camello (borde peludo)
    r = np.random.default_rng(ph_q)
    pts = []
    def edge(a, b, n):
        for i in range(n):
            t = i / n; x = lerp(a[0], b[0], t); y = lerp(a[1], b[1], t)
            j = 6 if i % 2 else -6
            pts.append((x + j * 0.6, y + j * 0.4 + bob))
    edge((98, 210), (204, 210), 6); edge((204, 210), (236, 566), 14); edge((236, 566), (64, 566), 16); edge((64, 566), (98, 210), 14)
    d.polygon([P(*q) for q in pts], fill=robe)
    # cinturón de cuero
    d.polygon([P(86, 372 + bob), P(216, 372 + bob), P(218, 396 + bob), P(84, 396 + bob)], fill=belt)
    d.line([P(86, 372 + bob), P(216, 372 + bob)], fill=(217, 181, 106, 255), width=max(1, int(2 * k)))
    # brazos
    d.line([P(196, 236 + bob), P(234, 330 + bob)], fill=robe, width=int(30 * k))
    d.line([P(104, 236 + bob), P(92 + 26 * math.sin(p), 400 + bob)], fill=robe, width=int(30 * k))
    # cabeza (silueta, sin rostro), cabello y barba
    d.ellipse([*P(104, 112 + bob), *P(196, 206 + bob)], fill=sil)
    d.polygon([P(*q) for q in [(100, 150), (108, 98), (150, 86), (194, 100), (204, 150), (206, 200), (194, 214), (104, 214)]], fill=sil)
    d.polygon([P(118, 186 + bob), P(186, 186 + bob), P(172, 252 + bob), P(150, 262 + bob), P(128, 252 + bob)], fill=sil)
    a = np.asarray(im.getchannel('A')).astype(np.float32) / 255
    sh = int(5 * k)
    right = np.zeros_like(a); right[:, :-sh] = a[:, sh:]
    up = np.zeros_like(a); up[sh:, :] = a[:-sh, :]
    rim = np.clip(a * (1 - right) + 0.5 * a * (1 - up), 0, 1)
    arr = np.asarray(im).astype(np.float32).copy()
    rc = np.array([246, 206, 128], np.float32)
    arr[..., :3] = arr[..., :3] * (1 - rim[..., None]) + rc * rim[..., None]
    im = Image.fromarray(arr.astype(np.uint8))
    return im.resize((int(im.width / SS), int(im.height / SS)), Image.LANCZOS)

# ------------------------------------------------------------------ objetos
@functools.lru_cache(None)
def honeycomb():
    s = SS; R = 34 * s
    im = Image.new('RGBA', (360 * s, 330 * s)); d = ImageDraw.Draw(im)
    cells = []
    for row in range(3):
        for col in range(4 if row % 2 == 0 else 3):
            cx = (60 + col * 70 + (35 if row % 2 else 0)) * s; cy = (60 + row * 61) * s
            pts = [(cx + R * math.cos(math.pi / 6 + i * math.pi / 3), cy + R * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)]
            d.polygon(pts, fill=(228, 176, 78, 255), outline=GOLD + (255,), width=3 * s)
            d.polygon([(cx + (R * 0.55) * math.cos(math.pi / 6 + i * math.pi / 3), cy + (R * 0.55) * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)], fill=(242, 200, 100, 255))
            d.ellipse((cx - 14 * s, cy - 16 * s, cx - 4 * s, cy - 8 * s), fill=(255, 238, 190, 220))
            cells.append((cx / s, cy / s))
    return im.resize((360, 330), Image.LANCZOS)

def honey_drips(ta, scale=1.0):
    s = SS
    im = Image.new('RGBA', (360 * s, 420 * s)); d = ImageDraw.Draw(im)
    for i, (x, per, off) in enumerate([(95, 1.3, 0.0), (165, 1.6, 0.5), (235, 1.1, 0.8)]):
        ph = ((ta + off) % per) / per
        L = 18 + 40 * sstep(ph / 0.7)
        y0 = 175 + (i % 2) * 10
        d.rounded_rectangle((x * s - 7 * s, y0 * s, x * s + 7 * s, (y0 + L) * s), 7 * s, fill=(236, 180, 70, 255))
        d.ellipse(((x - 10) * s, (y0 + L - 12) * s, (x + 10) * s, (y0 + L + 10) * s), fill=(236, 180, 70, 255))
        if ph > 0.7:
            fy = y0 + L + 10 + 260 * ((ph - 0.7) / 0.3) ** 2
            d.ellipse(((x - 8) * s, (fy - 8) * s, (x + 8) * s, (fy + 12) * s), fill=(236, 180, 70, int(255 * (1 - (ph - 0.7) / 0.3))))
    return im.resize((360, 420), Image.LANCZOS)

@functools.lru_cache(None)
def scroll_parts():
    pw, ph = 860, 820
    a = np.asarray(parchment_layers(5)[0].crop((200, 300, 200 + pw, 300 + ph))).astype(np.float32)
    a *= np.array([1.0, 0.985, 0.95])
    paper = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(paper)
    d.rectangle((0, 0, pw - 1, ph - 1), outline=GOLD + (255,), width=3)
    d.rectangle((22, 22, pw - 23, ph - 23), outline=GOLD + (120,), width=1)
    t = text_img('Levítico 11:22', 'CinzelXB.ttf', 64, GOLD + (255,))
    paper.paste(t, (pw // 2 - t.width // 2, 70), t)
    d.line((pw / 2 - 170, 170, pw / 2 + 170, 170), fill=GOLD + (200,), width=2)
    lines = ['«Estos comeréis de ellos:', 'la langosta según su especie,', 'el langostín según su especie,',
             'el argol según su especie,', 'y el hagab según su especie.»']
    for i, L in enumerate(lines):
        t = text_img(L, 'CormorantSB.ttf', 54, NAVY + (255,))
        paper.paste(t, (pw // 2 - t.width // 2, 215 + i * 74), t)
    t = text_img('(RVR1960)', 'CormorantIt.ttf', 40, GOLD + (255,))
    paper.paste(t, (pw // 2 - t.width // 2, 600), t)
    rw, rh = 920, 56
    rg = vgrad(rw, rh, [(0, (150, 110, 60)), (0.35, (236, 214, 170)), (0.6, (210, 178, 120)), (1, (110, 80, 40))])
    roller = Image.fromarray(rg.astype(np.uint8)).convert('RGBA')
    m = Image.new('L', (rw, rh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, rw - 1, rh - 1), 26, fill=255)
    roller.putalpha(m)
    return paper, roller

def draw_scroll(frame, cx, cy, p, scale=1.0):
    paper, roller = scroll_parts()
    h = max(2, int(paper.height * eout(p)))
    top = (paper.height - h) // 2
    vis = paper.crop((0, top, paper.width, top + h))
    sh = Image.new('RGBA', (vis.width + 60, vis.height + 60)); ImageDraw.Draw(sh).rectangle((30, 40, vis.width + 30, vis.height + 40), fill=(60, 30, 10, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    put(frame, sh, cx, cy + 10, scale=scale)
    put(frame, vis, cx, cy, scale=scale)
    put(frame, roller, cx, cy - h * scale / 2, scale=scale)
    put(frame, roller, cx, cy + h * scale / 2, scale=scale)

@functools.lru_cache(None)
def stamp():
    s = SS; R = 150 * s
    im = Image.new('RGBA', (2 * R + 20 * s, 2 * R + 20 * s)); d = ImageDraw.Draw(im)
    c = im.width / 2
    d.ellipse((c - R, c - R, c + R, c + R), fill=(154, 116, 50, 40), outline=GOLD + (255,), width=9 * s)
    d.ellipse((c - R + 22 * s, c - R + 22 * s, c + R - 22 * s, c + R - 22 * s), outline=GOLD + (255,), width=3 * s)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        d.ellipse((c + (R - 11 * s) * math.cos(a) - 3 * s, c + (R - 11 * s) * math.sin(a) - 3 * s, c + (R - 11 * s) * math.cos(a) + 3 * s, c + (R - 11 * s) * math.sin(a) + 3 * s), fill=GOLD + (255,))
    t = text_img('PERMITIDO', 'CinzelXB.ttf', 38 * s, (140, 100, 36, 255))
    im.paste(t, (int(c - t.width / 2), int(c - t.height / 2)), t)
    for dy in (-62, 62):
        st = text_img('✦  ✦  ✦', 'NotoSerifSB.ttf', 24 * s, GOLD + (255,))
        im.paste(st, (int(c - st.width / 2), int(c + dy * s - st.height / 2)), st)
    im = im.rotate(-12, resample=Image.BICUBIC, expand=True)
    return im.resize((im.width // s, im.height // s), Image.LANCZOS)

@functools.lru_cache(None)
def basket():
    s = SS
    im = Image.new('RGBA', (260 * s, 200 * s)); d = ImageDraw.Draw(im)
    d.polygon([(30 * s, 70 * s), (230 * s, 70 * s), (200 * s, 190 * s), (60 * s, 190 * s)], fill=(176, 120, 62, 255), outline=(110, 70, 34, 255))
    for i in range(1, 9):
        y = 70 + i * 13
        d.line((lerp(30, 60, i / 9) * s, y * s, lerp(230, 200, i / 9) * s, y * s), fill=(130, 84, 40, 255), width=2 * s)
    for i in range(10):
        x = 40 + i * 19
        d.line((x * s, 72 * s, (x + 6) * s, 188 * s), fill=(206, 154, 90, 200), width=2 * s)
    d.ellipse((24 * s, 54 * s, 236 * s, 90 * s), fill=(96, 62, 30, 255), outline=(206, 160, 96, 255), width=5 * s)
    g = grasshopper(90, 0, 'color')
    im = im.resize((260, 200), Image.LANCZOS)
    im.paste(g, (40, 24), g); im.paste(g.transpose(Image.FLIP_LEFT_RIGHT), (120, 30), g.transpose(Image.FLIP_LEFT_RIGHT))
    front = Image.new('RGBA', (260 * s, 200 * s)); fd = ImageDraw.Draw(front)
    fd.arc((24 * s, 54 * s, 236 * s, 90 * s), 0, 180, fill=(206, 160, 96, 255), width=6 * s)
    front = front.resize((260, 200), Image.LANCZOS)
    im.paste(front, (0, 0), front)
    return im

@functools.lru_cache(None)
def honey_cake():
    s = SS
    im = Image.new('RGBA', (340 * s, 260 * s)); d = ImageDraw.Draw(im)
    d.ellipse((20 * s, 170 * s, 320 * s, 240 * s), fill=(120, 80, 40, 70))
    for (y, col_side, col_top) in [(120, (176, 112, 48, 255), (226, 164, 84, 255)), (70, (190, 124, 56, 255), (236, 178, 96, 255))]:
        d.rectangle((40 * s, (y + 30) * s, 300 * s, (y + 75) * s), fill=col_side)
        d.ellipse((40 * s, (y + 50) * s, 300 * s, (y + 100) * s), fill=col_side)
        d.ellipse((40 * s, y * s, 300 * s, (y + 60) * s), fill=col_top, outline=GOLD + (255,), width=3 * s)
    d.ellipse((70 * s, 74 * s, 270 * s, 118 * s), fill=(246, 196, 80, 255))
    for x, L in [(78, 40), (130, 62), (210, 50), (262, 34)]:
        d.rounded_rectangle(((x - 8) * s, 100 * s, (x + 8) * s, (100 + L) * s), 8 * s, fill=(246, 196, 80, 255))
    d.ellipse((120 * s, 80 * s, 170 * s, 92 * s), fill=(255, 240, 200, 200))
    for i in range(14):
        a = i * 2.3; d.ellipse(((170 + 80 * math.cos(a)) * s - 3 * s, (96 + 16 * math.sin(a)) * s - 2 * s, (170 + 80 * math.cos(a)) * s + 3 * s, (96 + 16 * math.sin(a)) * s + 2 * s), fill=(255, 236, 190, 255))
    return im.resize((340, 260), Image.LANCZOS)

@functools.lru_cache(None)
def codex():
    s = SS
    im = Image.new('RGBA', (620 * s, 420 * s)); d = ImageDraw.Draw(im)
    gold = GOLDB + (255,)
    d.polygon([(310 * s, 60 * s), (40 * s, 30 * s), (30 * s, 370 * s), (310 * s, 400 * s)], fill=(26, 40, 66, 255), outline=gold, width=3 * s)
    d.polygon([(310 * s, 60 * s), (580 * s, 30 * s), (590 * s, 370 * s), (310 * s, 400 * s)], fill=(26, 40, 66, 255), outline=gold, width=3 * s)
    r = np.random.default_rng(2)
    for side in (-1, 1):
        for i in range(9):
            y = 80 + i * 32; x0 = 310 + side * 40; x1 = 310 + side * (230 - r.integers(0, 60))
            pts = [(x, y + 4 * math.sin(x * 0.2 + i)) for x in np.linspace(x0, x1, 30)]
            d.line([(p[0] * s, p[1] * s) for p in pts], fill=GOLDB + (150,), width=2 * s)
    return im.resize((620, 420), Image.LANCZOS)

@functools.lru_cache(None)
def hooded(scale=1.0):
    s = SS
    im = Image.new('RGBA', (200 * s, 380 * s)); d = ImageDraw.Draw(im)
    gold = GOLDB + (255,)
    d.polygon([(100 * s, 20 * s), (150 * s, 70 * s), (160 * s, 140 * s), (190 * s, 370 * s), (10 * s, 370 * s), (40 * s, 140 * s), (50 * s, 70 * s)], fill=(18, 30, 52, 255), outline=gold, width=3 * s)
    d.ellipse((66 * s, 70 * s, 134 * s, 150 * s), fill=(8, 14, 26, 255))
    return im.resize((200, 380), Image.LANCZOS)

@functools.lru_cache(None)
def open_book():
    s = SS
    im = Image.new('RGBA', (560 * s, 330 * s)); d = ImageDraw.Draw(im)
    g = GOLD + (255,); w = 5 * s
    d.line(_scale_pts([(280, 70), (200, 40), (110, 40), (30, 70), (30, 290), (110, 262), (200, 262), (280, 292), (280, 70)], s), fill=g, width=w, joint='curve')
    d.line(_scale_pts([(280, 70), (360, 40), (450, 40), (530, 70), (530, 290), (450, 262), (360, 262), (280, 292)], s), fill=g, width=w, joint='curve')
    d.polygon(_scale_pts([(400, 44), (440, 44), (440, 150), (420, 128), (400, 150)], s), fill=g)
    for i in range(4):
        y = 100 + i * 36
        d.line(_scale_pts([(70, y), (240, y + 6)], s), fill=GOLD + (110,), width=3 * s)
        d.line(_scale_pts([(320, y + 6), (380, y + 3)], s), fill=GOLD + (110,), width=3 * s)
    return im.resize((560, 330), Image.LANCZOS)

def _scale_pts(pts, s): return [(x * s, y * s) for x, y in pts]

@functools.lru_cache(None)
def spark(size, col):
    s = SS; im = Image.new('RGBA', (size * 2 * s, size * 2 * s)); d = ImageDraw.Draw(im); c = size * s
    d.polygon([(c, 0), (c + size * s * 0.22, c - size * s * 0.22), (2 * c, c), (c + size * s * 0.22, c + size * s * 0.22), (c, 2 * c), (c - size * s * 0.22, c + size * s * 0.22), (0, c), (c - size * s * 0.22, c - size * s * 0.22)], fill=col + (255,))
    im = im.resize((size * 2, size * 2), Image.LANCZOS)
    g = im.filter(ImageFilter.GaussianBlur(size / 3))
    return Image.alpha_composite(g, im)

@functools.lru_cache(None)
def dust_sprite(r, dark):
    s = r * 4; im = Image.new('RGBA', (s, s)); d = ImageDraw.Draw(im)
    col = (255, 226, 150) if not dark else (233, 200, 120)
    d.ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=col + (230,))
    return im.filter(ImageFilter.GaussianBlur(r * 0.6))

_R = np.random.default_rng(11)
DUST = [(_R.random() * W, _R.random() * H, 15 + _R.random() * 45, int(2 + _R.random() * 4), _R.random() * 6.28) for _ in range(80)]
def draw_dust(frame, ta, cam, dark=False):
    camx = cam[0]
    for x0, y0, sp, r, ph in DUST:
        x = (x0 + 25 * math.sin(ta * 0.6 + ph) - camx * 0.3 * (r / 4)) % W
        y = (y0 - sp * ta) % H
        a = 0.35 + 0.35 * math.sin(ta * 2 + ph)
        put(frame, dust_sprite(r, dark), x, y, alpha=a)

# ------------------------------------------------------------------ rayos / viñeta / grano
@functools.lru_cache(None)
def rays(ax, ay, warm=True):
    w, h = W // 4, H // 4
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - ay / 4, xx - ax / 4)
    r = np.random.default_rng(int(ax + ay))
    v = np.zeros_like(ang)
    for _ in range(9):
        f = r.integers(5, 14); v += np.maximum(0, np.cos(ang * f + r.random() * 6.28)) ** 6 * r.random()
    dist = np.hypot(xx - ax / 4, yy - ay / 4) / (h)
    v = v * np.exp(-dist * 1.6) * 0.5
    im = Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
    a = np.asarray(im, np.float32)[..., None] / 255
    col = np.array([255, 214, 140], np.float32) if warm else np.array([217, 181, 106], np.float32)
    return a * col

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.42 * np.clip((((XX / W - 0.5) * 1.25) ** 2 + ((YY / H - 0.5)) ** 2) * 2.0, 0, 1) ** 1.6)[..., None]
GRAIN = [np.random.default_rng(i).normal(0, 5.0, (H, W, 1)).astype(np.float32) for i in range(6)]

# ------------------------------------------------------------------ subtítulos
SUBS = [  # (palabras con tiempo y dorado, fin)
    ([('Marcos', 2.80, 0), ('1:6:', 3.42, 1)], 4.62),
    ([('«comía', 4.68, 0), ('langostas', 5.04, 1)], 5.78),
    ([('y', 5.80, 0), ('miel', 5.98, 1), ('silvestre»', 6.18, 1)], 7.18),
    ([('Y', 7.28, 0), ('la', 7.34, 0), ('ley', 7.46, 0), ('lo', 7.62, 0), ('permitía:', 7.74, 0)], 8.68),
    ([('Levítico', 8.72, 1), ('11:22', 9.22, 1)], 10.62),
    ([('Siglos', 10.68, 0), ('después,', 11.10, 0)], 11.86),
    ([('un', 11.90, 0), ('grupo', 12.02, 0), ('cambió', 12.18, 0)], 12.56),
    ([('la', 12.58, 0), ('palabra', 12.68, 0), ('griega:', 13.00, 0)], 13.88),
    ([('de', 13.92, 0), ('akrides,', 14.00, 1), ('langostas...', 14.84, 1)], 16.02),
    ([('a', 16.06, 0), ('enkrides,', 16.12, 1)], 17.28),
    ([('tortas', 17.32, 1), ('de', 17.62, 1), ('miel.', 17.72, 1)], 18.30),
]

def layout_words(words, font, size, maxw, gap):
    f = F(font, size); sp = size * 0.28
    lines, cur, cw = [], [], 0
    for wd in words:
        if wd[0] == '\n':
            lines.append((cur, cw)); cur, cw = [], 0; continue
        ww = f.getlength(wd[0])
        if cur and cw + sp + ww > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + ww; cur.append((wd, ww))
    if cur: lines.append((cur, cw))
    out = []
    for li, (ln, lw) in enumerate(lines):
        x = W / 2 - lw / 2
        for wd, ww in ln:
            out.append((wd, x + ww / 2, li)); x += ww + sp
    return out, len(lines)

def draw_words(frame, t, words, font, size, y0, dark, maxw=960, lh=None, gold_override=None, end=None, pop=0.14, shadow=6, gstroke=0):
    lh = lh or size * 1.12
    lay, nl = layout_words(words, font, size, maxw, 0)
    fa = 1.0 if end is None else 1 - prog(t, end - 0.12, end)
    for (txt, tw, g), cx, li in lay:
        if txt == '\n' or t < tw - 0.02: continue
        p = prog(t, tw - 0.02, tw - 0.02 + pop)
        base = (255, 255, 255) if dark else NAVY
        col = (GOLDB if dark else GOLD) if g else base
        im = text_img(txt, font, size, col + (255,), shadow=shadow, stroke=gstroke if g else 0, stroke_col=(255, 248, 232) if gstroke else None)
        put(frame, im, cx, y0 + li * lh, alpha=sstep(p) * fa, scale=1 + 0.18 * (1 - eback(p)))

def draw_subs(frame, t, dark):
    for words, end in SUBS:
        if words[0][1] - 0.02 <= t < end:
            draw_words(frame, t, words, 'MontserratBlack.ttf', 70, 300, dark, end=end)

# ------------------------------------------------------------------ esquinas
CORNERS = {
    1: ['MARCOS 1|DESIERTO|DE JUDEA', 'SIGLO I|RÍO|JORDÁN', 'JUAN EL|BAUTISTA|PROFETA', 'PELO DE|CAMELLO|Y CUERO'],
    2: ['MARCOS 1:6|REINA-VALERA|1960', 'LANGOSTA|=|SALTAMONTES', 'MIEL|SILVESTRE|DEL DESIERTO', 'LA DIETA|DEL|PROFETA'],
    3: ['LEVÍTICO 11|LO QUE SE|PODÍA COMER', 'LEVÍTICO|11:22|LEY DE MOISÉS', 'CUATRO|ESPECIES|PERMITIDAS', 'ALIMENTO|LIMPIO|Y PERMITIDO'],
    4: ['GRIEGO|AKRIDES|ENKRIDES', 'EBIONITAS|SIGLOS|DESPUÉS', 'UNA LETRA|LO CAMBIA|TODO', 'EPIFANIO|PANARION|30.13'],
    5: ['PREGUNTA|DEL|DÍA', 'ALTO EN|PROTEÍNA|NATURAL', 'AÚN HOY|SE COMEN|EN ARABIA', 'TÚ|DECIDES|¿SÍ O NO?'],
    6: ['VERSÍCULO|Y|CONTEXTO', 'MARCOS 1:6|VIDEO|COMPLETO', 'LEE LA|BIBLIA|EN CONTEXTO', 'SÍGUEME|PARA|MÁS'],
}
def draw_corners(frame, sc, alpha, dark):
    col = (190, 170, 130) if dark else (128, 108, 74)
    for i, txt in enumerate(CORNERS[sc]):
        lines = txt.split('|')
        right = i in (1, 3); bottom = i >= 2
        y = 64 if not bottom else H - 64 - 3 * 31
        x = 50 if not right else W - 50
        for j, L in enumerate(lines):
            im = text_img(L, 'CinzelSB.ttf', 23, col + (255,), track=3)
            put(frame, im, x, y + j * 31 + 12, alpha=alpha * 0.95, anchor='r' if right else 'l')
        lx = x + (-1 if right else 1) * 0
        d = ImageDraw.Draw(frame)
        yy = y - 12 if not bottom else y + 3 * 31 + 8
        d.line((lx, yy, lx + (-60 if right else 60), yy), fill=col, width=2)

# ------------------------------------------------------------------ transiciones
def page_turn(A, B, p):
    """A sale, B entra; el pliegue avanza de derecha a izquierda."""
    p = sstep(p)
    fold = int(W * (1 - p) + -160 * p)
    out = B.copy()
    if fold > 0: out.paste(A.crop((0, 0, fold, H)), (0, 0))
    bw = int(min(260, (W - fold) * 0.45))
    if bw > 2:
        x0 = max(0, fold - bw)
        g = np.linspace(0.78, 1.0, fold - x0 if fold - x0 > 0 else 1)[None, :, None]
        back = np.ones((H, max(1, fold - x0), 3), np.float32) * np.array([239, 230, 210], np.float32) * g
        if fold - x0 > 0: out.paste(Image.fromarray(back.astype(np.uint8)), (x0, 0))
        arr = np.asarray(out).astype(np.float32)
        sw = 70
        if fold < W:
            xs = slice(max(0, fold), min(W, fold + sw))
            n = xs.stop - xs.start
            if n > 0: arr[:, xs] *= np.linspace(0.6, 1.0, n)[None, :, None]
        if x0 > 0:
            n = min(40, x0)
            arr[:, x0 - n:x0] *= np.linspace(1.0, 0.75, n)[None, :, None]
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return out

# ------------------------------------------------------------------ escenas
def scene1(t):
    ta = anim_t(t)
    u = ta / 2.7
    cam = (-70 + 90 * u, -20 * u, 1.03 + 0.07 * u)
    fr = Image.new('RGB', (W, H))
    far, mid, near = desert_layers('sunset')
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam)
    cam_layers(fr, [mid], *cam, depths=(0.6,))
    # Juan camina sobre la cresta
    jx = lerp(250, 470, ta / 2.7)
    x, y, z = cpt(jx, 1180, cam, 0.7)
    put(fr, john(520, int(ta * 1.4 * 16) % 16), x, y, scale=z)
    cam_layers(fr, [near], *cam, depths=(1.0,))
    # saltamontes: dos saltos hacia la cámara
    if ta < 0.45: gx, gy, gs, ex = 760, 1560, 1.0, 0
    elif ta < 0.9:
        p = prog(ta, 0.45, 0.9); gx = lerp(760, 690, p); gy = lerp(1560, 1540, p) - 150 * math.sin(math.pi * p); gs = lerp(1.0, 1.3, p); ex = 10 * math.sin(math.pi * min(1, p * 1.6))
    elif ta < 1.5:
        p = prog(ta, 0.9, 1.5); gx = lerp(690, 760, p); gy = lerp(1540, 1480, p) - 320 * math.sin(math.pi * p); gs = lerp(1.3, 2.6, eout(p)); ex = 10 * math.sin(math.pi * min(1, p * 1.4))
    else:
        p = ta - 1.5; gx, gy, gs = 760, 1480 - 18 * abs(math.sin(p * 7)) * math.exp(-p * 2), 2.6; ex = 0
    x, y, z = cpt(gx, gy, cam, 1.0)
    put(fr, grasshopper(int(260 * gs), int(round(ex))), x, y, scale=z)
    # texto del gancho
    l1 = [('Juan', 0.0, 0), ('el', 0.36, 0), ('Bautista', 0.52, 0), ('comía', 1.10, 0)]
    draw_words(fr, t, l1, 'MontserratMed.ttf', 64, 330, False, shadow=4)
    if t >= 1.5:
        p = prog(t, 1.5, 1.66)
        im = salt_title()
        put(fr, im, W / 2, 470, alpha=sstep(p * 1.5), scale=1 + 0.6 * (1 - eout(p)))
    return fr, cam, ('sunset', 0)

@functools.lru_cache(None)
def salt_title():
    f = F('MontserratBlack.ttf', 150)
    txt = 'SALTAMONTES'
    bb = f.getbbox(txt); w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    m = Image.new('L', (w, h)); ImageDraw.Draw(m).text((20 - bb[0], 20 - bb[1]), txt, font=f, fill=255)
    g = vgrad(w, h, [(0, (232, 198, 120)), (0.55, (176, 134, 60)), (1, (132, 96, 36))]).astype(np.uint8)
    im = Image.fromarray(g).convert('RGBA'); im.putalpha(m)
    sh = Image.new('RGBA', (w, h), NAVY + (0,)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.45)))
    out = Image.new('RGBA', (w, h + 8)); out.paste(sh, (0, 8), sh); out.paste(im, (0, 0), im)
    if out.width > 1000: out = out.resize((1000, int(out.height * 1000 / out.width)), Image.LANCZOS)
    return out

def scene2(t):
    ta = anim_t(t); u = (ta - 2.6) / 4.6
    cam = (40 * math.sin(ta * 0.5), -30 + 50 * u, 1.0 + 0.06 * u)
    fr = Image.new('RGB', (W, H))
    far, mid, near = parchment_layers()
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam)
    cam_layers(fr, [mid, near], *cam, depths=(0.6, 1.0))
    if t >= 2.8:
        p = prog(t, 2.8, 3.1)
        im = text_img('Marcos 1:6 (RVR1960)', 'CinzelXB.ttf', 58, GOLD + (255,))
        x, y, z = cpt(W / 2, 560, cam, 0.5)
        put(fr, im, x, y, alpha=sstep(p), scale=z * (1 + 0.1 * (1 - eout(p))))
        d = ImageDraw.Draw(fr); wl = 300 * eout(prog(t, 3.0, 3.6))
        d.line((x - wl, y + 52, x + wl, y + 52), fill=GOLD, width=2)
    verse = [('y', 4.60, 0), ('comía', 4.68, 0), ('langostas', 5.04, 1), ('y', 5.80, 0), ('miel', 5.98, 1), ('silvestre', 6.18, 1)]
    draw_words(fr, t, verse, 'CormorantSB.ttf', 104, 720, False, maxw=900, lh=118, shadow=0)
    # saltamontes en línea fina
    if t >= 5.04:
        p = prog(t, 5.04, 5.6)
        g = grasshopper(380, 0, 'line')
        cw = max(1, int(g.width * eout(p))); g = g.crop((0, 0, cw, g.height))
        x, y, z = cpt(320, 1170, cam, 0.9)
        put(fr, g, x - (380 * z) / 2 * 0 - (g.width * z) / 2 * 0, y + 8 * math.sin(ta * 3), scale=z, anchor='c') if False else None
        put(fr, g, x - 205 * z, y - 70 * z + 8 * math.sin(ta * 3), scale=z, anchor='tl')
        lab = text_img('langosta = saltamontes', 'CormorantIt.ttf', 50, NAVY + (255,))
        put(fr, lab, x, y + 235 * z, alpha=sstep(prog(t, 5.3, 5.7)), scale=z)
    if t >= 5.98:
        p = prog(t, 5.98, 6.35)
        x, y, z = cpt(790, 1150, cam, 0.9)
        s = z * (0.6 + 0.4 * eback(p))
        put(fr, honey_drips(ta), x, y + 45 * s, alpha=sstep(p), scale=s)
        put(fr, honeycomb(), x, y, alpha=sstep(p), scale=s)
        lab = text_img('miel silvestre', 'CormorantIt.ttf', 50, GOLD + (255,))
        put(fr, lab, x, y + 300 * z, alpha=sstep(prog(t, 6.2, 6.6)), scale=z)
    return fr, cam, ('parch', 0)

def scene3(t):
    ta = anim_t(t); u = (ta - 7.0) / 3.7
    cam = (-50 + 80 * u, 20 * math.sin(ta * 0.7), 1.10 - 0.07 * u)
    sh = 0
    if 9.6 <= t < 9.9: sh = 14 * (1 - prog(t, 9.6, 9.9)) * math.sin(t * 90)
    cam = (cam[0] + sh, cam[1] + sh * 0.6, cam[2])
    fr = Image.new('RGB', (W, H))
    far, mid, near = desert_layers('judea')
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam)
    cam_layers(fr, [mid, near], *cam, depths=(0.6, 1.0))
    x, y, z = cpt(200, 1420, cam, 1.0)
    put(fr, basket(), x, y, scale=z * 1.1)
    p = prog(t, 7.2, 8.0)
    x, y, z = cpt(W / 2, 930, cam, 0.8)
    draw_scroll(fr, x, y, p, scale=z * 0.98)
    if t >= 8.72:  # brillo sobre la cita
        q = prog(t, 8.72, 9.3)
        d = ImageDraw.Draw(fr); wl = 230 * eout(q) * z
        d.line((x - wl, y - 243 * z, x + wl, y - 243 * z), fill=GOLD, width=4)
    if t >= 9.6:
        q = prog(t, 9.6, 9.78)
        sx, sy, sz = cpt(735, 1230, cam, 0.8)
        put(fr, stamp(), sx, sy, alpha=sstep(q * 2), scale=sz * (1 + 1.2 * (1 - eout(q)) ** 2))
    return fr, cam, ('judea', 0)

def scene4(t):
    ta = anim_t(t); u = (ta - 10.68) / 7.6
    cam = (30 * math.sin(ta * 0.4), -40 + 60 * u, 1.02 + 0.10 * u)
    if 10.68 <= t < 10.98: cam = (cam[0] + 10 * math.sin(t * 80) * (1 - prog(t, 10.68, 10.98)), cam[1], 1.08)
    fr = Image.new('RGB', (W, H))
    far, mid, near = desert_layers('night')
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam, dark=True)
    cam_layers(fr, [mid, near], *cam, depths=(0.6, 1.0))
    # códice antiguo
    a_cod = sstep(prog(t, 10.68, 10.9)) * (1 - sstep(prog(t, 13.7, 14.0)))
    if a_cod > 0:
        zc = 1 + 0.08 * sstep(prog(t, 12.6, 13.4))
        x, y, z = cpt(W / 2, 830, cam, 0.7)
        put(fr, codex(), x, y + 10 * math.sin(ta * 1.5), alpha=a_cod, scale=z * zc * 1.15)
    # grupo (siluetas sin rostro)
    a_grp = sstep(prog(t, 11.9, 12.3)) * (1 - sstep(prog(t, 13.7, 14.0)))
    if a_grp > 0:
        for i, (gx, s) in enumerate([(380, 0.9), (540, 1.0), (700, 0.88)]):
            x, y, z = cpt(gx, 1290 - (1 - s) * 60, cam, 0.85)
            put(fr, hooded(), x, y + 30 * (1 - eout(prog(t, 11.9 + i * 0.1, 12.4 + i * 0.1))), alpha=a_grp, scale=z * s)
    # rótulo
    if t >= 11.9:
        lab = text_img('Ebionitas, siglos después', 'CormorantIt.ttf', 50, GOLDB + (255,))
        ly = 1520 if t < 13.8 else lerp(1520, 1545, sstep(prog(t, 13.8, 14.2)))
        put(fr, lab, W / 2, ly, alpha=sstep(prog(t, 12.0, 12.4)) * (0.75 if t > 14 else 1))
    # palabra griega
    if t >= 13.98:
        A = text_img('ἀκρίδες', 'GFSDidot.ttf', 200, GOLDB + (255,), shadow=10)
        B = text_img('ἐγκρίδες', 'GFSDidot.ttf', 200, GOLDB + (255,), shadow=10)
        fA = F('GFSDidot.ttf', 200)
        sufw = fA.getlength('κρίδες')
        bx = W / 2  # B centrado; A con el sufijo alineado
        b_left = bx - B.width / 2
        pref_b = fA.getlength('ἐγ'); pref_a = fA.getlength('ἀ')
        a_left = b_left + pref_b - pref_a
        k = sstep(prog(t, 16.06, 16.5))
        p = prog(t, 13.98, 14.25)
        yy = 800 + 6 * math.sin(ta * 2)
        if k < 1: put(fr, A, a_left, yy, alpha=sstep(p) * (1 - k), scale=1 + 0.12 * (1 - eout(p)), anchor='l')
        if k > 0:
            put(fr, B, b_left, yy, alpha=k, anchor='l')
            gl = 1 - abs(k - 0.5) * 2
            if gl > 0:
                put(fr, glow_img(), b_left + pref_b / 2 + 6, yy + 10, alpha=gl)
                for i in range(7):
                    ang = i / 7 * 6.28 + t * 2; rr = 60 + 140 * k
                    put(fr, spark(18, (255, 236, 180)), b_left + pref_b / 2 + rr * math.cos(ang), yy + rr * math.sin(ang) * 0.7, alpha=gl)
        cap_a = text_img('akrides = langostas', 'CormorantSB.ttf', 58, (247, 244, 236, 255))
        cap_b = text_img('enkrides = tortas de miel', 'CormorantSB.ttf', 58, (247, 244, 236, 255))
        ka = sstep(prog(t, 14.84, 15.1)) * (1 - sstep(prog(t, 16.06, 16.25)))
        kb = sstep(prog(t, 16.12, 16.45))
        put(fr, cap_a, W / 2, 985, alpha=ka)
        put(fr, cap_b, W / 2, 985, alpha=kb)
        # saltamontes → torta de miel
        m = prog(t, 16.3, 16.9)
        x, y, z = cpt(W / 2, 1250, cam, 0.9)
        ap = sstep(prog(t, 14.0, 14.4))
        if m < 1:
            hop = abs(math.sin(ta * 3.2)) * 26
            put(fr, grasshopper(300, 0, 'color', 0), x, y - hop, alpha=ap * (1 - sstep(m * 1.5)), scale=z * (1 - 0.5 * m))
        if m > 0:
            put(fr, honey_cake(), x, y + 10, alpha=sstep(m), scale=z * (0.5 + 0.5 * eback(m)) * 1.05)
            gl = 1 - abs(m - 0.4) * 2.2
            if gl > 0:
                for i in range(10):
                    ang = i / 10 * 6.28; rr = 40 + 220 * m
                    put(fr, spark(14, (255, 230, 160)), x + rr * math.cos(ang), y + rr * math.sin(ang) * 0.8, alpha=gl)
    return fr, cam, ('night', 1)

@functools.lru_cache(None)
def glow_img():
    im = Image.new('RGBA', (360, 360)); d = ImageDraw.Draw(im)
    d.ellipse((60, 60, 300, 300), fill=(255, 230, 160, 200))
    return im.filter(ImageFilter.GaussianBlur(45))

def scene5(t):
    ta = anim_t(t); u = (ta - 18.2) / 1.4
    cam = (-30 + 60 * u, 10, 1.03 + 0.08 * u)
    fr = Image.new('RGB', (W, H))
    far, mid, near = desert_layers('sunset2')
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam)
    cam_layers(fr, [mid, near], *cam, depths=(0.6, 1.0))
    q = [('¿Te', 18.40, 0), ('comerías', 18.50, 1), ('\n', 0, 0), ('uno?', 18.98, 0)]
    draw_words(fr, t, q, 'MontserratBlack.ttf', 118, 760, False, maxw=1000, lh=150, pop=0.16, shadow=10, gstroke=4)
    # saltamontes asomándose
    pk = eback(prog(t, 18.45, 18.85))
    x, y, z = cpt(800, 1530 - 210 * pk, cam, 1.0)
    tilt = 8 * math.sin(ta * 3)
    g = grasshopper(360, 0, 'color', 0).transpose(Image.FLIP_LEFT_RIGHT).rotate(tilt + 10, resample=Image.BICUBIC, expand=True)
    put(fr, g, x, y, scale=z)
    # borde de duna delante
    d = ImageDraw.Draw(fr)
    ys = [1540 + 30 * math.sin(xx / 180) for xx in range(0, W + 20, 20)]
    d.polygon([(xx, ys[i]) for i, xx in enumerate(range(0, W + 20, 20))] + [(W, H), (0, H)], fill=(150, 84, 42))
    d.line([(xx, ys[i]) for i, xx in enumerate(range(0, W + 20, 20))], fill=(236, 186, 112), width=4)
    return fr, cam, ('sunset2', 0)

def scene6(t, page):
    ta = anim_t(t); u = (ta - 19.4) / 5.7
    cam = (30 * math.sin(ta * 0.45), -20 + 40 * u, 1.02 + 0.06 * u)
    fr = Image.new('RGB', (W, H))
    far, mid, near = parchment_layers(2 + page)
    cam_layers(fr, [far], *cam, depths=(0.25,))
    draw_big_word(fr, ta, cam)
    cam_layers(fr, [mid, near], *cam, depths=(0.6, 1.0))
    x, y, z = cpt(W / 2, 1270, cam, 0.8)
    put(fr, open_book(), x, y + 10 * math.sin(ta * 1.6), scale=z)
    if page == 1:
        l1 = [('Sígueme', 19.64, 0), ('en', 20.10, 0), ('Versículo', 20.28, 1), ('y', 20.72, 1), ('Contexto.', 20.84, 1)]
        draw_words(fr, t, l1, 'MontserratBlack.ttf', 96, 720, False, maxw=900, lh=112, pop=0.16)
    else:
        l2 = [('Porque', 21.68, 0), ('un', 21.84, 0), ('versículo', 22.02, 0), ('\n', 0, 0), ('sin', 22.44, 0), ('contexto...', 22.68, 0), ('\n', 0, 0),
              ('es', 23.22, 0), ('solo', 23.72, 0), ('media', 24.00, 1), ('historia.', 24.34, 1)]
        draw_words(fr, t, l2, 'MontserratBlack.ttf', 84, 640, False, maxw=980, lh=104, pop=0.14)
    return fr, cam, ('parch', 0)

# ------------------------------------------------------------------ composición por cuadro
RAYS = {}
def get_rays(kind):
    if kind not in RAYS:
        RAYS[kind] = {'sunset': rays(W * 0.66, 1010), 'judea': rays(W * 0.70, 960), 'night': rays(W * 0.5, -200, False),
                      'sunset2': rays(W * 0.36, 1040), 'parch': rays(W * 0.8, -150)}[kind]
    return RAYS[kind]

def base_frame(t):
    def sc(i, tt): return {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5}[i](tt)
    if t < 2.62: return scene1(t), 1
    if t < 3.06:
        A = scene1(t); B = scene2(t)
        return (page_turn(A[0], B[0], prog(t, 2.62, 3.06)), B[1], B[2]), 2
    if t < 7.05: return scene2(t), 2
    if t < 7.35:
        A = scene2(t); B = scene3(t); k = sstep(prog(t, 7.05, 7.35))
        return (Image.blend(A[0], B[0], k), B[1], B[2]), 3
    if t < 10.68: return scene3(t), 3
    if t < 18.2: return scene4(t), 4
    if t < 18.45:
        A = scene4(t); B = scene5(t); k = sstep(prog(t, 18.2, 18.45))
        return (Image.blend(A[0], B[0], k), B[1], B[2] if k > 0.5 else A[2]), 5
    if t < 19.42: return scene5(t), 5
    if t < 19.86:
        A = scene5(t); B = scene6(t, 1)
        return (page_turn(A[0], B[0], prog(t, 19.42, 19.86)), B[1], B[2]), 6
    if t < 21.5: return scene6(t, 1), 6
    if t < 21.9:
        A = scene6(t, 1); B = scene6(t, 2)
        return (page_turn(A[0], B[0], prog(t, 21.5, 21.9)), B[1], B[2]), 6
    return scene6(t, 2), 6

SCENE_START = {1: 0, 2: 2.84, 3: 7.2, 4: 10.68, 5: 18.3, 6: 19.64}

def render(fi):
    t = fi / FPS
    ta = anim_t(t)
    (fr, cam, (rk, dark)), sc = base_frame(t)
    dark = bool(dark)
    draw_dust(fr, ta, cam, dark)
    if sc in (2, 3, 4): draw_subs(fr, t, dark)
    ca = sstep(prog(t, SCENE_START[sc], SCENE_START[sc] + 0.3))
    draw_corners(fr, sc, ca, dark)
    if 3.0 <= t < VOICE_END + 0.1:
        a = sstep(prog(t, 3.0, 3.35)) * (1 - sstep(prog(t, VOICE_END - 0.05, VOICE_END + 0.1)))
        col = (247, 244, 236) if dark else NAVY
        im = text_img('Video completo en mi perfil', 'MontserratMed.ttf', 38, col + (235,), shadow=3)
        put(fr, im, W / 2, 1640, alpha=a)
        d = ImageDraw.Draw(fr)
    arr = np.asarray(fr).astype(np.float32)
    ra = get_rays(rk)
    pulse = 0.75 + 0.25 * math.sin(ta * 1.3)
    arr += ra * {'parch': 0.22, 'night': 0.40}.get(rk, 0.30) * pulse
    arr *= VIG
    arr += GRAIN[fi % 6]
    # freeze: destello
    for a_, b_ in FREEZES:
        if a_ <= t < a_ + 0.18:
            k = 1 - prog(t, a_, a_ + 0.18)
            arr = arr * (1 - 0.45 * k) + 255 * 0.45 * k
    return np.clip(arr, 0, 255).astype(np.uint8)

def worker(args):
    i0, i1, out = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(i0, i1):
        p.stdin.write(render(fi).tobytes())
    p.stdin.close(); p.wait()
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for tt in sys.argv[2:]:
            Image.fromarray(render(int(round(float(tt) * FPS)))).save(f'st2/s_{float(tt):05.2f}.png')
    elif sys.argv[1] == 'all':
        from multiprocessing import Pool
        n = 4; step = math.ceil(NFRAMES / n)
        jobs = [(k * step, min(NFRAMES, (k + 1) * step), f'seg{k}.mp4') for k in range(n)]
        with Pool(n) as pool: pool.map(worker, jobs)
        with open('segs.txt', 'w') as f:
            for j in jobs: f.write(f"file '{j[2]}'\n")
        print('frames', NFRAMES)
