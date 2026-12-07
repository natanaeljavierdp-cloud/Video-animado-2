"""Compositor numpy + Pillow (+cv2 para desenfoques rápidos). Uso: comp.py START END"""
import sys, json, math, time
import numpy as np, cv2, OpenEXR
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = '/tmp/claude-0/s/974805068475/scratchpad'
W, H = 1080, 1920
BGW = 1320
FONT_BLACK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
FONT_XB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FONT_SB = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
YEL = (255, 210, 31)
CAM = json.load(open(f'{D}/work/cam.json'))

def hx(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def sm(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s) if s > 0.3 else a

# =============================================================== fondo estático (una vez)
def make_bg():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top, bot = hx('#0F1724'), hx('#1E2A3D')
    bg = top * (1 - y) + bot * y
    bg = np.repeat(bg, BGW, axis=1).copy()
    hor = 1380
    # piso oscuro
    fy = np.clip((np.arange(H) - hor) / 140, 0, 1).astype(np.float32)[:, None, None]
    bg = bg * (1 - 0.45 * fy) + hx('#0A0F18') * 0.45 * fy
    # cuadrícula en perspectiva
    g = Image.new('L', (BGW, H), 0); d = ImageDraw.Draw(g)
    vx = BGW / 2
    for i in range(-30, 31):
        d.line([(vx + i * 12, hor), (vx + i * 260, H + 400)], fill=255, width=2)
    for dd in range(4, 70):
        yy = hor + 2400 / dd
        d.line([(0, yy), (BGW, yy)], fill=255, width=2)
    ga = np.asarray(g, np.float32)[..., None] / 255
    fade = np.clip((np.arange(H) - hor) / 380, 0, 1).astype(np.float32)[:, None, None]
    bg += ga * fade * 0.075 * hx('#7FB6FF')
    # brillo del horizonte
    hz = np.exp(-((np.arange(H) - hor) / 60.0) ** 2).astype(np.float32)[:, None, None]
    bg += hz * 0.05 * hx('#6FA8FF')
    # palabra gigante "LED" desenfocada detrás
    t = Image.new('L', (BGW, H), 0); d = ImageDraw.Draw(t)
    f = ImageFont.truetype(FONT_BLACK, 900)
    bb = d.textbbox((0, 0), 'LED', font=f)
    d.text(((BGW - (bb[2] - bb[0])) / 2 - bb[0], 560 - bb[1]), 'LED', font=f, fill=255)
    ta = blur(np.asarray(t, np.float32) / 255, 16)[..., None]
    bg = bg * (1 - ta * 0.07) + ta * 0.07 * hx('#DDE6F5')
    return np.clip(bg, 0, 1)

def arc_sprite(color, cx, cy, r, a0, a1, width):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=255, width=width)
    core = np.asarray(im, np.float32) / 255
    glow = blur(core, 10) * 1.6 + blur(core, 30) * 1.2 + core * 0.9
    return glow[..., None] * np.array(color, np.float32)

def radial(size, sigma):
    yy, xx = np.mgrid[-size:size, -size:size].astype(np.float32)
    return np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2))

BG = make_bg()
ARC_Y = arc_sprite(hx('#FFC81E') * 0.55, -260, 300, 520, 300, 420, 7)
ARC_C = arc_sprite(hx('#22D3EE') * 0.55, W + 240, H - 420, 560, 120, 240, 7)
BACK = radial(900, 300)[..., None]
SPR_DOT = radial(24, 6)

# =============================================================== textos
def font(p, s):
    return ImageFont.truetype(p, s)

def text_rgba(words, fpath, size, stroke, keys=(), gradient=False, maxw=980, spacing=0.28):
    """devuelve imagen RGBA de una línea con palabras clave en amarillo"""
    f = font(fpath, size)
    while True:
        sp = size * spacing
        ws = [ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), w, font=f, stroke_width=stroke) for w in words]
        tw = sum(b[2] - b[0] for b in ws) + sp * (len(words) - 1)
        if tw <= maxw or size < 30: break
        size = int(size * 0.94); f = font(fpath, size); stroke = max(2, int(stroke * 0.94))
    hh = int(size * 1.45 + stroke * 2)
    im = Image.new('RGBA', (int(tw) + 4 * stroke, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 2 * stroke
    for w, b in zip(words, ws):
        col = YEL if w.strip('¡!.,') in keys else (255, 255, 255)
        d.text((x - b[0], stroke + size * 0.12), w, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += b[2] - b[0] + sp
    if gradient:
        a = np.asarray(im, np.float32).copy()
        g = np.linspace(0, 1, a.shape[0])[:, None]
        for c, (c0, c1) in enumerate(zip((255, 255, 255), (255, 205, 40))):
            a[..., c] = c0 * (1 - g) + c1 * g
        im = Image.fromarray(a.astype(np.uint8))
    return im

def paste(canvas, im, cx, cy, alpha=1.0, scale=1.0, blur_r=0.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if blur_r > 0.3:
        pad = int(blur_r * 3)
        big = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); big.paste(im, (pad, pad)); im = big.filter(ImageFilter.GaussianBlur(blur_r))
    if alpha < 1:
        a = im.getchannel('A').point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    canvas.alpha_composite(layer)

# título (palabra por palabra, desde el desenfoque, degradado blanco→amarillo)
T_BOMB = text_rgba(['BOMBILLO'], FONT_BLACK, 150, 0, gradient=True)
T_LED = text_rgba(['LED'], FONT_BLACK, 250, 0, gradient=True)
def title_shadow(im):
    a = np.asarray(im.getchannel('A'))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(Image.fromarray((a * 0.7).astype(np.uint8)))
    return sh.filter(ImageFilter.GaussianBlur(14))
TS_BOMB, TS_LED = title_shadow(T_BOMB), title_shadow(T_LED)

SUBS = [  # (inicio, fin, palabras, claves)
    (6, 70, ['VAMOS', 'A', 'DESARMARLO'], ['DESARMARLO']),
    (74, 118, ['EL', 'DRIVER'], ['DRIVER']),
    (120, 166, ['DE', 'ALTERNA', 'A', 'DIRECTA'], ['ALTERNA', 'DIRECTA']),
    (168, 192, ['¡SE', 'ENCIENDE!'], ['ENCIENDE']),
    (194, 230, ['TODO', 'ENCAJA'], ['ENCAJA']),
]
SUB_IM = [text_rgba(w, FONT_BLACK, 96, 8, keys=k) for _, _, w, k in SUBS]
_l1 = text_rgba(['Convierte', 'la'], FONT_XB, 60, 6, maxw=700)
_l2 = text_rgba(['corriente'], FONT_XB, 60, 6, keys=['corriente'], maxw=700)
LABEL = Image.new('RGBA', (max(_l1.width, _l2.width), _l1.height + _l2.height - 14), (0, 0, 0, 0))
LABEL.alpha_composite(_l1, (0, 0)); LABEL.alpha_composite(_l2, (0, _l1.height - 14))

def corner_texts():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(FONT_SB, 21)
    lines = ['CÓMO', 'FUNCIONA', 'POR DENTRO']
    col = (138, 147, 163, 210)
    for (x, y, al) in [(44, 44, 'l'), (W - 44, 44, 'r'), (44, H - 44 - 3 * 27, 'l'), (W - 44, H - 44 - 3 * 27, 'r')]:
        for i, l in enumerate(lines):
            b = d.textbbox((0, 0), l, font=f)
            xx = x if al == 'l' else x - (b[2] - b[0])
            d.text((xx, y + i * 27), l, font=f, fill=col)
    return im
CORNERS = corner_texts()

# =============================================================== utilidades de frame
def load_A(f):
    ex = OpenEXR.File(f'{D}/frames_a/a_{f:04d}.exr')
    c = z = None
    for p in ex.parts:
        for k, v in p.channels.items():
            if 'Combined' in k: c = v.pixels.astype(np.float32)
            if k.endswith('.Z') or k.endswith('Depth.Z'): z = v.pixels.astype(np.float32)
    a = np.clip(c[..., 3:4], 0, 1)
    rgb = np.clip(c[..., :3] / np.maximum(a, 1e-4), 0, None)
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    rgb = np.clip(rgb, 0, 1) * a  # premultiplicado sRGB
    return rgb, a, z

def depth_blur(rgb, a, z, zf, strength):
    zz = np.where(a[..., 0] > 0.01, z, np.nan)
    zz = np.nan_to_num(zz, nan=zf * 1.6)
    coc = np.clip(np.abs(zz - zf) / zz * strength, 0, 1)
    coc = blur(coc, 6)[..., None]
    pm = np.concatenate([rgb, a], -1)
    b1 = blur(pm, 2.5); b2 = blur(pm, 7)
    w1 = np.clip(coc * 2, 0, 1); w2 = np.clip(coc * 2 - 1, 0, 1)
    out = pm * (1 - w1) + b1 * w1
    out = out * (1 - w2) + b2 * w2
    return out[..., :3], out[..., 3:4]

def shift(img, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderValue=0)

def add_sprite(dst, spr, cx, cy, color, k):
    h, w = spr.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xa >= xb or ya >= yb: return
    s = spr[ya - y0:yb - y0, xa - x0:xb - x0]
    if s.ndim == 2: s = s[..., None]
    dst[ya:yb, xa:xb] += s * np.array(color, np.float32) * k

def beam(angle_deg, cx, cy, width, length=2600):
    im = np.zeros((H, W), np.float32)
    a = math.radians(angle_deg)
    dx, dy = math.sin(a) * length / 2, -math.cos(a) * length / 2
    cv2.line(im, (int(cx - dx), int(cy - dy)), (int(cx + dx), int(cy + dy)), 1.0, int(width), cv2.LINE_AA)
    return blur(im, width * 0.9) * 1.3 + blur(im, width * 3) * 0.8

VIG = None
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    return np.clip(1 - 0.55 * np.clip(r - 0.45, 0, 1) ** 1.4 * 1.6, 0.35, 1)[..., None].astype(np.float32)
VIG = vignette()

# =============================================================== frame
def comp(f):
    info = CAM[str(f)]
    t = f / 24.0
    P = lambda k: (info[k][0] * W, info[k][1] * H)
    lit = info['lit']
    focus = sm((f - 78) / 16) * (1 - sm((f - 160) / 12))
    # ---- fondo con paralaje
    off = int(np.clip((-18 - math.degrees(info['az'])) / 90 * (BGW - W), 0, BGW - W))
    img = BG[:, off:off + W].copy()
    # ---- arcos de neón lentos
    ang = 6 * math.sin(t * 0.55)
    M = cv2.getRotationMatrix2D((-260, 300), ang, 1.0)
    img += cv2.warpAffine(ARC_Y, M, (W, H)) * (0.8 + 0.2 * math.sin(t * 2.1))
    M = cv2.getRotationMatrix2D((W + 240, H - 420), -ang * 1.2, 1.0)
    img += cv2.warpAffine(ARC_C, M, (W, H)) * (0.8 + 0.2 * math.cos(t * 1.7))
    # ---- luz de borde detrás del objeto
    cx, cy = P('center')
    add_sprite(img, BACK, cx, cy, hx('#5B8CFF') * (1 - lit) + hx('#FFC84A') * lit, 0.20 + 0.06 * lit)
    # ---- haces en X (impacto)
    imp = sm((f - 167) / 2) * (1 - sm((f - 178) / 18))
    if imp > 0.01:
        lx, ly = P('leds')
        bx = beam(32, lx, ly, 26) + beam(-32, lx, ly, 26)
        img += bx[..., None] * hx('#FFE27A') * 0.75 * imp
    # ---- objeto
    rgb, a, z = load_A(f)
    zf = info['dist']
    rgb, a = depth_blur(rgb, a, z, zf, 1.6 if zf < 4 else 0.9)
    # pase B (luces), media resolución
    B = cv2.imread(f'{D}/frames_b/b_{f:04d}.png')[..., ::-1].astype(np.float32) / 255
    B = cv2.resize(B, (W, H), interpolation=cv2.INTER_LINEAR)
    dmask = ((B[..., 2] > 0.5) & (B[..., 0] < 0.15)).astype(np.float32)
    glow = B.copy(); glow[dmask > 0.5] = 0
    # oscurecer todo menos el driver
    if focus > 0.01:
        m = blur(cv2.dilate(dmask, np.ones((15, 15), np.uint8)), 10)[..., None]
        dark = 1 - 0.68 * focus * (1 - m)
        rgb = rgb * dark
    # reflejo suave en el piso + sombra de contacto
    fy = info['floor_c'][1] * H
    if fy < H + 600:
        refl = np.concatenate([rgb, a], -1)[::-1].copy()
        refl = shift(refl, 0, 2 * fy - H + 1)
        rows = np.arange(H, dtype=np.float32)
        fall = (np.clip(1 - (rows - fy) / 520, 0, 1) * (rows > fy))[:, None, None]
        refl = blur(refl, 5) * fall * 0.22
        img = img * (1 - refl[..., 3:4]) + refl[..., :3]
        fx = info['floor_c'][0] * W
        sw = 260 / max(zf, 1.5) * 5
        sh = np.zeros((H, W), np.float32)
        cv2.ellipse(sh, (int(fx), int(fy)), (int(sw), int(sw * 0.16)), 0, 0, 360, 1.0, -1)
        sh = blur(sh, 18)[..., None]
        img = img * (1 - 0.45 * sh)
    # luz de borde (rim) en el objeto
    a2 = a[..., 0]
    rim = blur(np.clip(a2 - shift(a2, 7, 9), 0, 1), 1.5)[..., None]
    rimc = hx('#9CC8FF') * (1 - lit) + hx('#FFE3A0') * lit
    rgb = rgb + rim * a * rimc * 0.55
    img = img * (1 - a) + rgb
    # borde amarillo del driver
    if focus > 0.01:
        edge = np.clip(cv2.dilate(dmask, np.ones((9, 9), np.uint8)) - dmask, 0, 1)
        glow += edge[..., None] * hx('#FFC81E') * focus * 1.2
    # ---- corriente: puntitos cian (alterna, van y vienen) y amarillos (directa, en línea recta)
    flow = sm((f - 92) / 8) * (1 - sm((f - 164) / 6))
    dots = np.zeros((H, W, 3), np.float32)
    if flow > 0.01:
        c0, c1 = np.array(P('contact')), np.array(P('drv_bot'))
        for i in range(8):
            u = (i / 8 + 0.05 * t) % 1 + 0.07 * math.sin(2 * math.pi * 2.2 * t + i * 0.3)
            u = min(max(u, 0), 1)
            p = c0 + (c1 - c0) * u
            add_sprite(dots, SPR_DOT, p[0], p[1], hx('#22E6FF'), 1.6 * flow)
        d0, d1 = np.array(P('drv_top')), np.array(P('leds'))
        for i in range(8):
            u = (i / 8 + 0.55 * t) % 1
            p = d0 + (d1 - d0) * u
            add_sprite(dots, SPR_DOT, p[0], p[1], hx('#FFD21F'), 1.6 * flow * sm(u * 6) * sm((1 - u) * 6))
    img += dots * 0.9
    glow += dots
    # ---- bloom y destellos
    g4 = cv2.resize(glow, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bloom = blur(g4, 2) * 0.9 + blur(g4, 7) * 0.8 + blur(g4, 18) * 0.7
    bloom = cv2.resize(bloom, (W, H), interpolation=cv2.INTER_LINEAR)
    streak = cv2.resize(cv2.blur(g4, (121, 1)), (W, H), interpolation=cv2.INTER_LINEAR)
    img += glow * 0.6 + bloom * 0.9 + streak * 0.35 * (0.4 + lit)
    if lit > 0.01:
        lx, ly = P('leds')
        add_sprite(img, radial(260, 70), lx, ly, hx('#FFE9A8'), 0.22 * lit)
        flash = sm((f - 167) / 1.5) * (1 - sm((f - 169) / 7))
        img += flash * 0.18
    # ---- viñeta
    img = img * VIG
    img = np.clip(img, 0, 1)
    out = Image.fromarray((img * 255 + 0.5).astype(np.uint8)).convert('RGBA')
    # ---- título
    if f < 72:
        out_a = 1 - sm((f - 58) / 12)
        for im, sh, cy0, t0 in ((T_BOMB, TS_BOMB, 1150, 6), (T_LED, TS_LED, 1330, 16)):
            k = sm((f - t0) / 12)
            if k <= 0: continue
            sc = 1.12 - 0.12 * k
            paste(out, sh, W / 2, cy0 + 10, alpha=k * out_a, scale=sc, blur_r=(1 - k) * 18)
            paste(out, im, W / 2, cy0, alpha=k * out_a, scale=sc, blur_r=(1 - k) * 18)
    # ---- etiqueta flotante con línea fina
    lab = sm((f - 100) / 8) * (1 - sm((f - 160) / 6))
    if lab > 0.01:
        ax, ay = P('drv_side')
        lx, ly = 250, 520
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        k = sm((f - 100) / 10)
        sx0, sy0 = lx + LABEL.width / 2 - 20, ly + 20
        ex, ey = sx0 + (ax - sx0) * k, sy0 + (ay - sy0) * k
        d.line([(lx + LABEL.width / 2 - 20, ly + 20), (ex, ey)], fill=(255, 255, 255, int(230 * lab)), width=3)
        r = 9
        d.ellipse([ex - r, ey - r, ex + r, ey + r], outline=(255, 210, 31, int(255 * lab)), width=3)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(255, 210, 31, int(255 * lab)))
        out.alpha_composite(ov)
        paste(out, LABEL, lx, ly, alpha=lab, scale=0.92 + 0.08 * sm((f - 100) / 6))
    # ---- subtítulos arriba al centro
    for (s0, s1, _, _), im in zip(SUBS, SUB_IM):
        if s0 <= f < s1:
            k = sm((f - s0) / 4) * (1 - sm((f - (s1 - 4)) / 4))
            pop = 0.82 + 0.18 * sm((f - s0) / 4) + 0.05 * math.sin(min((f - s0) / 4, 1) * math.pi)
            paste(out, im, W / 2, 255, alpha=k, scale=pop)
    out.alpha_composite(CORNERS)
    o = np.asarray(out.convert('RGB'), np.float32)
    fade = 1 - sm((f - 226) / 13)
    o = o * fade
    return Image.fromarray(o.astype(np.uint8))

if __name__ == '__main__':
    s, e = int(sys.argv[1]), int(sys.argv[2])
    times = []
    for f in range(s, e):
        t0 = time.time()
        comp(f).save(f'{D}/comp/c_{f:04d}.png', compress_level=1)
        times.append(time.time() - t0)
        print('COMP', f, round(times[-1], 2), flush=True)
    json.dump(times, open(f'{D}/work/comp_times_{s}_{e}.json', 'w'))
