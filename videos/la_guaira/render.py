# Capital Curioso - "La Guaira: el lugar donde la tragedia volvió"
# Render cuadro por cuadro (PIL + aggdraw + numpy) -> ffmpeg
import json, math, os, sys, random, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import aggdraw

BASE = os.path.dirname(os.path.abspath(__file__))
FOT = os.path.join(BASE, 'in/fotos/la_guaira')
FONTS = os.path.join(BASE, 'fonts')
W, H, FPS = 1080, 1920, 30
DUR = 74.10
NFR = int(round(DUR * FPS))

NAVY = (10, 40, 90)
NAVY_D = (5, 18, 44)
RED = (252, 74, 86)
WHITE = (255, 255, 255)
GBLUE = (143, 163, 196)

# ---------------------------------------------------------------- utils
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, p): return a + (b - a) * p
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eio(p): p = clamp(p); return p * p * (3 - 2 * p)
def eout(p): p = clamp(p); return 1 - (1 - p) ** 3
def eback(p):
    p = clamp(p); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2
def fade(t, a, b, fi=0.25, fo=0.25):
    if t < a or t > b: return 0.0
    return min(clamp((t - a) / fi) if fi > 0 else 1, clamp((b - t) / fo) if fo > 0 else 1)

@lru_cache(None)
def font(w, size):
    return ImageFont.truetype(os.path.join(FONTS, f'P{w}.ttf'), size)

@lru_cache(4096)
def text_img(txt, size, color=WHITE, w=900, stroke=0, scol=(0, 0, 0), shadow=False):
    f = font(w, size)
    bb = f.getbbox(txt, stroke_width=stroke)
    pad = stroke + 16
    im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - bb[0] + 4, pad - bb[1] + 6), txt, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        im = sh.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=scol + (255,))
    return im

@lru_cache(64)
def emoji_img(ch, size):
    f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    r = size / im.height
    return im.resize((max(1, int(im.width * r)), size), Image.LANCZOS)

def with_alpha(im, a):
    if a >= 0.999: return im
    im = im.copy()
    al = im.getchannel('A').point(lambda v: int(v * a))
    im.putalpha(al)
    return im

def paste(fr, im, cx, cy, scale=1.0, alpha=1.0, anchor='c'):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    im = with_alpha(im, alpha)
    if anchor == 'c': x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    elif anchor == 'l': x, y = int(cx), int(cy - im.height / 2)
    else: x, y = int(cx - im.width), int(cy - im.height / 2)
    fr.alpha_composite(im, (x, y)) if fr.mode == 'RGBA' else fr.paste(im, (x, y), im)

def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)

def overlay_rgba(fr, draw_fn):
    """draw semi-transparent stuff with PIL on an RGBA layer and composite"""
    lay = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay), lay)
    fr.paste(lay, (0, 0), lay)

# ---------------------------------------------------------------- photo prep
CS = 1.5  # composite oversampling
CW, CH = int(W * CS), int(H * CS)

def grade(arr, strength=0.72, dark=0.82):
    a = arr.astype(np.float32) / 255.0
    L = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    L = np.clip((L - 0.5) * 1.18 + 0.47, 0, 1)
    stops = np.array([[3, 10, 28], [18, 42, 86], [70, 100, 150], [200, 214, 236]], np.float32) / 255
    pos = np.array([0, 0.35, 0.68, 1.0])
    duo = np.stack([np.interp(L, pos, stops[:, c]) for c in range(3)], -1)
    tint = a * np.array([0.62, 0.74, 0.95], np.float32)
    out = (duo * strength + tint * (1 - strength)) * dark
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

def grade_map(arr):
    a = arr.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = (r * 0.299 + g * 0.587 + b * 0.114) / 255
    land = np.clip((r - b - 4) / 18, 0, 1)[..., None]
    line = np.clip((0.86 - L) / 0.2, 0, 1)[..., None]
    redm = np.clip((r - g - 60) / 40, 0, 1)[..., None]
    sea = np.array([7, 22, 52], np.float32); landc = np.array([26, 56, 104], np.float32)
    linec = np.array([112, 140, 186], np.float32)
    out = sea * (1 - land) + landc * land
    out = out * (1 - line * 0.85) + linec * line * 0.85
    out = out * (1 - redm) + np.array(RED, np.float32) * redm
    return np.clip(out, 0, 255).astype(np.uint8)

class Comp:
    def __init__(self, name, fg_h=None, fit_w=False, cy=960, is_map=False, cx_off=0):
        src = Image.open(os.path.join(FOT, name)).convert('RGB')
        self.src_size = src.size
        sw, sh = src.size
        # scale source->canvas
        s = (W / sw) if fit_w else (fg_h / sh)
        fw, fh = sw * s, sh * s
        compw = max(CW, int(fw * CS) + 2)
        self.w, self.h = compw, CH
        # background: cover-crop blurred
        r = max(compw / sw, CH / sh)
        bg = src.resize((int(sw * r) + 1, int(sh * r) + 1), Image.BILINEAR)
        bx = (bg.width - compw) // 2; by = (bg.height - CH) // 2
        bg = bg.crop((bx, by, bx + compw, by + CH)).filter(ImageFilter.GaussianBlur(45))
        bg = Image.fromarray((np.asarray(bg).astype(np.float32) * 0.55).astype(np.uint8))
        if is_map: bg = Image.new('RGB', (compw, CH), src.getpixel((5, 5)))
        fgw, fgh = int(fw * CS), int(fh * CS)
        fg = src.resize((fgw, fgh), Image.LANCZOS)
        ox = (compw - fgw) // 2 + cx_off; oy = int(cy * CS - fgh / 2)
        mask = Image.new('L', (fgw, fgh), 255)
        md = ImageDraw.Draw(mask)
        fe = 70
        for i in range(fe):
            v = int(255 * (i / fe) ** 1.5)
            md.rectangle((i, i, fgw - 1 - i, fgh - 1 - i), outline=v)
        bg.paste(fg, (ox, oy), mask)
        arr = np.asarray(bg)
        arr = grade_map(arr) if is_map else grade(arr)
        self.img = Image.fromarray(arr)
        self.s = s * CS; self.ox = ox; self.oy = oy

    def sp(self, x, y):  # source px -> comp px
        return self.ox + x * self.s, self.oy + y * self.s

COMPS = {}
def comp(k):
    return COMPS[k]

def build_comps():
    COMPS['00'] = Comp('00_costa_la_guaira_portada.jpg', fg_h=1300, cy=960)
    COMPS['01'] = Comp('01_mapa_la_guaira_venezuela.jpg', fit_w=True, cy=960, is_map=True)
    COMPS['02'] = Comp('02_deslave_aereo_usgs_1999.jpg', fit_w=True, cy=960)
    COMPS['03'] = Comp('03_caraballeda_desde_el_aire_1999.jpg', fg_h=1300, cy=980)
    COMPS['04'] = Comp('04_los_corales_despues_1999.jpg', fg_h=1300, cy=980)
    COMPS['05'] = Comp('05_edificio_partido_1999.jpg', fit_w=True, cy=960)
    COMPS['06'] = Comp('06_montana_y_mar_la_guaira.jpg', fg_h=1200, cy=860)

class View:
    """camera into a comp: center (cx,cy) in comp px, zoom z (1 = comp height fills canvas)"""
    def __init__(self, c, z, cx, cy, ow=W, oh=H):
        self.c = c; bh = CH / z; bw = bh * ow / oh
        self.bw, self.bh = bw, bh
        self.x0 = cx - bw / 2; self.y0 = cy - bh / 2
        self.ow, self.oh = ow, oh
    @staticmethod
    def focus(c, z, comp_pt, screen_pt, ow=W, oh=H):
        bh = CH / z; bw = bh * ow / oh
        cx = comp_pt[0] - screen_pt[0] / ow * bw + bw / 2
        cy = comp_pt[1] - screen_pt[1] / oh * bh + bh / 2
        return View(c, z, cx, cy, ow, oh)
    def render(self):
        return self.c.img.transform((self.ow, self.oh), Image.EXTENT,
                                    (self.x0, self.y0, self.x0 + self.bw, self.y0 + self.bh), Image.BILINEAR)
    def to_screen(self, p):
        return ((p[0] - self.x0) * self.ow / self.bw, (p[1] - self.y0) * self.oh / self.bh)
    def src_to_screen(self, x, y):
        return self.to_screen(self.c.sp(x, y))

def kb(key, t, a, b, z0, z1, u0, v0, u1, v1):
    """Ken Burns over [a,b]; u,v = normalized centers in comp"""
    c = comp(key); p = eio(prog(t, a, b)) * 0.85 + prog(t, a, b) * 0.15
    z = lerp(z0, z1, p)
    return View(c, z, lerp(u0, u1, p) * c.w, lerp(v0, v1, p) * c.h)

MAP_CIRCLE = (477, 162)

# ---------------------------------------------------------------- words / subtitles
WORDS = json.load(open(os.path.join(BASE, 'work/words.json')))
def fix_words(ws):
    out = []; i = 0
    while i < len(ws):
        w = dict(ws[i])
        if i + 1 < len(ws) and ws[i + 1]['w'].startswith('.') and w['w'].isdigit():
            nxt = ws[i + 1]['w']
            if w['w'] == '6' and nxt.startswith('.500'):
                w['w'] = '6,500' + nxt[4:]
            else:
                w['w'] = w['w'] + nxt
            w['e'] = ws[i + 1]['e']; i += 1
        if w['w'].lower().startswith('causes'): w['w'] = 'cauces' + w['w'][6:]
        out.append(w); i += 1
    return out
WORDS = fix_words(WORDS)
KEY = {'2000', 'geólogo', 'advertencia', 'muerte', 'anunciada', 'cumplió', '1999', 'lluvias', 'montaña', 'mar',
       'tragedia', 'vargas', 'guaira', 'deslave', 'mortal', 'miles', '2026', 'terremotos', '7.2', '7.5', '39',
       'segundos', 'golpeado', '6,500', 'muertos', 'ahí', 'pies', 'roca', 'sedimentos', 'rellenos',
       'líquido', 'base', 'fallas', 'laderas', 'cauces', 'veces', 'segura', 'comentarios', 'firme', 'sismo'}
def norm(w): return w.lower().strip('.,¿?¡!«»"')
for i, w in enumerate(WORDS):
    n = norm(w['w'])
    w['key'] = n in KEY or (n == 'la' and i + 1 < len(WORDS) and norm(WORDS[i + 1]['w']) == 'guaira')

def make_chunks(ws):
    chunks = []; cur = []
    for i, w in enumerate(ws):
        if cur:
            prev = cur[-1]
            gap = w['s'] - prev['e']
            ln = sum(len(x['w']) for x in cur)
            if len(cur) >= 4 or prev['w'][-1] in '.,?!' or gap > 0.3 or (len(cur) >= 2 and ln + len(w['w']) > 17):
                chunks.append(cur); cur = []
        cur.append(w)
    if cur: chunks.append(cur)
    res = []
    for k, c in enumerate(chunks):
        st = c[0]['s'] - 0.06
        en = c[-1]['e'] + 0.35
        if k + 1 < len(chunks): en = min(en, chunks[k + 1][0]['s'] - 0.06)
        res.append((st, en, c))
    return res
CHUNKS = make_chunks(WORDS)

SUB_Y = 330; SUB_SIZE = 84
def draw_subs(fr, t):
    for st, en, c in CHUNKS:
        if st <= t < en: break
    else: return
    imgs = []
    for w in c:
        txt = w['w'].rstrip('.,')
        if txt.endswith('?') and not txt.startswith('¿'): pass
        imgs.append(text_img(txt, SUB_SIZE, RED if w['key'] else WHITE, 900, 9, (0, 0, 0)))
    sp = 4
    # layout in up to 2 lines max width 1000
    lines = [[]]; lw = [0]
    for i, im in enumerate(imgs):
        wdt = im.width - 2 * (9 + 16)
        if lines[-1] and lw[-1] + wdt + 22 > 980:
            lines.append([]); lw.append(0)
        lines[-1].append(i); lw[-1] += wdt + (22 if len(lines[-1]) > 1 else 0)
    lh = 104
    y0 = SUB_Y - (len(lines) - 1) * lh / 2
    fade_a = clamp((en - t) / 0.08)
    for li, idxs in enumerate(lines):
        x = W / 2 - lw[li] / 2
        for i in idxs:
            im = imgs[i]; w = c[i]
            wdt = im.width - 2 * (9 + 16)
            ta = t - (w['s'] - 0.04)
            if ta >= 0:
                p = clamp(ta / 0.16)
                sc = 0.55 + 0.45 * eback(p) if p < 1 else 1.0
                paste(fr, im, x + wdt / 2, y0 + li * lh, sc, clamp(ta / 0.06) * fade_a)
            x += wdt + 22

# ---------------------------------------------------------------- reusable graphics
def ring(d, cx, cy, r, col, width, op):
    if r <= 0: return
    d.ellipse((cx - r, cy - r, cx + r, cy + r), aggdraw.Pen(col, width, int(255 * clamp(op))))

def pill(fr, txt, cx, cy, size, fg=WHITE, bg=RED, a=1.0, sc=1.0, w=800, padx=34, pady=14):
    ti = text_img(txt, size, fg, w)
    bw, bh = ti.width - 32 + 2 * padx, ti.height - 32 + 2 * pady
    im = Image.new('RGBA', (int(bw), int(bh)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, bw - 1, bh - 1), int(bh / 2.6), fill=bg + (255,) if len(bg) == 3 else bg)
    im.alpha_composite(ti, (int(bw / 2 - ti.width / 2), int(bh / 2 - ti.height / 2)))
    paste(fr, im, cx, cy, sc, a)

@lru_cache(8)
def glow_sprite(r, col=RED):
    n = 2 * r
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2.2
    arr = np.zeros((n, n, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')

def jag_path(x0, y0, x1, y1, n, amp, seed):
    rnd = random.Random(seed); pts = []
    for i in range(n + 1):
        p = i / n
        x = lerp(x0, x1, p); y = lerp(y0, y1, p)
        if 0 < i < n: y += rnd.uniform(-amp, amp); x += rnd.uniform(-amp * 0.3, amp * 0.3)
        pts.append((x, y))
    return pts

def partial(pts, p):
    if p <= 0: return []
    L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
    tgt = L[-1] * clamp(p); out = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= tgt: out.append(pts[i])
        else:
            q = (tgt - L[i - 1]) / (L[i] - L[i - 1]); a, b = pts[i - 1], pts[i]
            out.append((lerp(a[0], b[0], q), lerp(a[1], b[1], q))); break
    return out

def poly(d, pts, pen):
    if len(pts) >= 2: d.line([c for p in pts for c in p], pen)

def house_icon(d, cx, cy, s, roof=RED, body=WHITE, op=255):
    b = aggdraw.Brush(body, op); r = aggdraw.Brush(roof, op)
    d.rectangle((cx - s * 0.42, cy - s * 0.1, cx + s * 0.42, cy + s * 0.5), b)
    d.polygon((cx - s * 0.6, cy - s * 0.05, cx, cy - s * 0.55, cx + s * 0.6, cy - s * 0.05), r)
    d.rectangle((cx - s * 0.1, cy + s * 0.18, cx + s * 0.1, cy + s * 0.5), aggdraw.Brush(NAVY, op))

# ---------------------------------------------------------------- timeline widget
TL_Y = 545
def draw_timeline(fr, t):
    a = fade(t, 11.0, 41.45, 0.3, 0.2)
    if a <= 0: return
    x0, x1 = 170, 910
    pl = eout(prog(t, 11.0, 11.6))
    overlay_rgba(fr, lambda d, l: rrect(d, (x0 - 70, TL_Y - 62, x1 + 70, TL_Y + 62), 30, fill=NAVY_D + (int(170 * a),)))
    d = aggdraw.Draw(fr)
    d.line((x0, TL_Y, lerp(x0, x1, pl), TL_Y), aggdraw.Pen(GBLUE, 5, int(255 * a)))
    jump = eio(prog(t, 25.74, 26.45))
    for i, x in enumerate((x0, x1)):
        d.ellipse((x - 11, TL_Y - 11, x + 11, TL_Y + 11), aggdraw.Brush(GBLUE, int(255 * a * pl)))
    mx = lerp(x0, x1, jump)
    on = prog(t, 11.55, 11.8)
    if on > 0:
        r = 22 * eback(on) + 4 * math.sin(t * 6)
        d.ellipse((mx - r - 14, TL_Y - r - 14, mx + r + 14, TL_Y + r + 14), aggdraw.Pen(RED, 4, int(140 * a)))
        d.ellipse((mx - r, TL_Y - r, mx + r, TL_Y + r), aggdraw.Brush(RED, int(255 * a)))
    d.flush()
    # labels
    if jump < 0.5:
        p = prog(t, 11.6, 11.9)
        paste(fr, text_img('1999', 64, WHITE, 900), x0 + 115, TL_Y - 4, 0.6 + 0.4 * eback(p), a * p * (1 - jump * 2))
        paste(fr, text_img('DIC', 30, RED, 800), x0 - 6, TL_Y + 0, 1, 0)
    else:
        p = prog(t, 26.2, 26.5)
        paste(fr, text_img('2026', 64, WHITE, 900), x1 - 115, TL_Y - 4, 0.6 + 0.4 * eback(p), a * p)
    # dim labels of other node
    paste(fr, text_img('1999', 28, GBLUE, 700), x0, TL_Y + 38, 1, a * pl * (jump))
    paste(fr, text_img('2026', 28, GBLUE, 700), x1, TL_Y + 38, 1, a * pl * (1 - jump))

# ---------------------------------------------------------------- rain + arrows
RAIN = [(random.Random(i).uniform(-200, W + 200), random.Random(i * 7 + 1).uniform(0, H),
         random.Random(i * 13 + 2).uniform(1500, 2600), random.Random(i * 17 + 3).uniform(40, 110),
         random.Random(i * 19 + 4).uniform(0.25, 0.8)) for i in range(170)]
def draw_rain(fr, t, a):
    if a <= 0: return
    d = aggdraw.Draw(fr)
    for x, y0, sp, ln, op in RAIN:
        y = (y0 + sp * t) % (H + 300) - 150
        xx = x - (y * 0.18)
        d.line((xx, y, xx - ln * 0.18, y - ln), aggdraw.Pen((200, 215, 240), 2, int(150 * op * a)))
    d.flush()

def draw_flow_arrows(fr, t, a, xs, ytop, ybot, phase=0):
    if a <= 0: return
    d = aggdraw.Draw(fr)
    span = ybot - ytop; step = 120
    for k, xc in enumerate(xs):
        for j in range(int(span / step) + 2):
            y = ytop + ((j * step + (t * 260 + k * 40 + phase)) % (span + step)) - step / 2
            if y < ytop - 30 or y > ybot + 30: continue
            q = clamp(min(y - ytop + 30, ybot + 30 - y) / 140)
            sx = xc + math.sin(y / 180 + k) * 25
            pen = aggdraw.Pen(RED, 14, int(255 * a * q))
            d.line((sx - 38, y - 28, sx, y + 10, sx + 38, y - 28), pen)
    d.flush()

# ---------------------------------------------------------------- scenes
def scene1(t):
    v = kb('00', t, 0, 10.9, 1.0, 1.22, 0.5, 0.5, 0.52, 0.47)
    fr = v.render().convert('RGBA')
    # darken extra
    overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=(2, 8, 22, 70)))
    # title
    ta = fade(t, 0.15, 4.3, 0.4, 0.35)
    if ta > 0:
        p = eout(prog(t, 0.15, 0.9))
        paste(fr, text_img('CAPITAL CURIOSO', 34, GBLUE, 800), W / 2, 1010 - 30 * (1 - p), 1, ta * p)
        paste(fr, text_img('LA GUAIRA', 150, WHITE, 900, shadow=True), W / 2, 1120, 0.85 + 0.15 * eout(prog(t, 0.3, 1.2)), ta * prog(t, 0.3, 0.7))
        p2 = prog(t, 0.9, 1.4)
        l1 = text_img('el lugar donde la tragedia', 52, WHITE, 700)
        l2 = text_img('volvió', 52, RED, 900)
        w1, w2 = l1.width - 32, l2.width - 32
        tw = w1 + w2 + 16
        paste(fr, l1, W / 2 - tw / 2 + w1 / 2, 1250, 1, ta * p2)
        paste(fr, l2, W / 2 + tw / 2 - w2 / 2, 1250, 1, ta * p2)
        dd = aggdraw.Draw(fr); dd.line((W / 2 - 200 * p2, 1325, W / 2 + 200 * p2, 1325), aggdraw.Pen(RED, 6, int(255 * ta))); dd.flush()
    # quote card
    qa = fade(t, 4.4, 10.75, 0.35, 0.2)
    if qa > 0:
        p = eout(prog(t, 4.4, 5.0))
        cy = 1290 + 80 * (1 - p)
        flash = clamp(1 - (t - 9.70) / 0.6) if t >= 9.70 else 0
        def card(d, l):
            rrect(d, (90, cy - 280, 990, cy + 280), 36, fill=NAVY + (int(238 * qa),),
                  outline=(RED if flash > 0 else GBLUE) + (int(255 * qa * (0.35 + 0.65 * flash)),), width=4 + int(6 * flash))
            d.rectangle((90 + 36, cy - 280, 300, cy - 272), fill=RED + (int(255 * qa),))
        overlay_rgba(fr, card)
        paste(fr, text_img('“', 260, RED, 900), 190, cy - 210, 1, qa)
        lines = ['Esto es la crónica', 'de una muerte', 'anunciada']
        for i, ln in enumerate(lines):
            col = RED if i == 2 else WHITE
            pi = prog(t, 4.6 + i * 0.5, 4.9 + i * 0.5)
            paste(fr, text_img(ln, 66, col, 800), W / 2, cy - 110 + i * 88, 1, qa * pi)
        paste(fr, text_img('”', 200, RED, 900), 900, cy + 120, 1, qa * prog(t, 6.4, 6.8))
        paste(fr, text_img('— Jesús Delgado, geólogo (2000)', 32, GBLUE, 600), W / 2, cy + 215, 1, qa * prog(t, 6.6, 7.1))
    return fr

def scene_map_zoom(t):  # 10.9 - 13.75
    c = comp('01'); cp = c.sp(*MAP_CIRCLE)
    p = eio(prog(t, 11.0, 13.6))
    z = lerp(1.0, 3.0, p)
    nat = (cp[0] / CS, cp[1] / CS)
    v = View.focus(c, z, cp, (lerp(nat[0], 540, p), lerp(nat[1], 1050, p)))
    fr = v.render().convert('RGBA')
    sx, sy = v.to_screen(cp)
    d = aggdraw.Draw(fr)
    r = 54 * c.s / CS * z / 1.0 * (W / (v.bw)) * (CH / z) / CH * z / z
    r = 54 * c.s * W / v.bw
    pul = (t * 1.2) % 1
    ring(d, sx, sy, r * (1 + pul * 0.8), RED, 6, (1 - pul) * 0.9)
    ring(d, sx, sy, r, RED, 8, 1)
    d.flush()
    la = prog(t, 12.3, 12.7)
    if la > 0:
        pill(fr, 'LA GUAIRA', sx, sy + r + 80, 44, sc=0.7 + 0.3 * eback(la), a=la)
        paste(fr, text_img('Venezuela', 34, GBLUE, 700), sx, sy + r + 150, 1, la)
    draw_rain(fr, t, prog(t, 12.0, 13.0) * 0.6)
    return fr

def scene_02(t):  # 13.75 - 17.85
    v = kb('02', t, 13.6, 17.9, 1.08, 1.2, 0.5, 0.42, 0.5, 0.56)
    fr = v.render().convert('RGBA')
    draw_rain(fr, t, 1.0)
    aa = fade(t, 14.4, 17.85, 0.4, 0.15)
    draw_flow_arrows(fr, t, aa, [560], 760, 1500)
    pill(fr, 'MONTAÑA', 560, 690, 36, bg=NAVY, a=aa * prog(t, 15.4, 15.7))
    pill(fr, 'MAR', 560, 1580, 36, bg=NAVY, a=aa * prog(t, 17.3, 17.5))
    return fr

def scene_03(t):  # 17.85 - 21.0
    v = kb('03', t, 17.7, 21.1, 1.05, 1.12, 0.42, 0.52, 0.58, 0.5)
    fr = v.render().convert('RGBA')
    draw_rain(fr, t, 1.0)
    draw_flow_arrows(fr, t, fade(t, 17.85, 21.0, 0.3, 0.2) * 0.6, [260, 820], 760, 1150)
    a = fade(t, 18.1, 21.0, 0.01, 0.15)
    if a > 0:
        p = eout(prog(t, 18.1, 18.55))
        x = -700 + 790 * p
        def lt(d, l):
            d.rectangle((x, 1330, x + 900, 1490), fill=NAVY + (240,))
            d.rectangle((x, 1330, x + 16, 1490), fill=RED + (255,))
        overlay_rgba(fr, lt)
        paste(fr, text_img('Tragedia de Vargas', 62, WHITE, 900), x + 50, 1385, 1, a, 'l')
        paste(fr, text_img('(hoy La Guaira)', 44, RED, 800), x + 50, 1452, 1, a * prog(t, 19.9, 20.2), 'l')
    return fr

def scene_04(t):  # 21.0 - 25.65
    v = kb('04', t, 20.9, 25.7, 1.04, 1.2, 0.5, 0.5, 0.47, 0.55)
    fr = v.render().convert('RGBA')
    draw_rain(fr, t, 1.0 - prog(t, 25.0, 25.6))
    overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=(2, 8, 22, int(110 * prog(t, 21.0, 21.4)))))
    rows = [('EL DESLAVE', WHITE, 21.06), ('MÁS MORTAL', RED, 21.6), ('DE LA HISTORIA', WHITE, 22.5)]
    for i, (s, col, ts) in enumerate(rows):
        p = prog(t, ts, ts + 0.25)
        paste(fr, text_img(s, 112 if i < 2 else 86, col, 900, shadow=True), W / 2, 1000 + i * 135, 0.5 + 0.5 * eback(p), clamp(p * 3))
    if t > 23.4:
        p = prog(t, 23.46, 23.8)
        pill(fr, 'Miles de víctimas', W / 2, 1430, 44, bg=NAVY, a=p * prog(25.65 - t + 0.3, 0, 0.3), sc=0.8 + 0.2 * eback(p))
    return fr

def scene3(t):  # 25.65 - 41.5
    c = comp('01'); cp = c.sp(*MAP_CIRCLE)
    z = lerp(1.55, 1.75, prog(t, 25.6, 41.5))
    v = View.focus(c, z, cp, (540, 900))
    fr = v.render().convert('RGBA')
    sx, sy = v.to_screen(cp)
    dark = 0.25 + 0.35 * prog(t, 38.0, 38.5)
    overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=(2, 8, 22, int(255 * dark))))
    d = aggdraw.Draw(fr)
    r0 = 54 * c.s * W / v.bw
    ring(d, sx, sy, r0, RED, 7, 0.9)
    for qi, tq in enumerate((29.72, 30.80)):
        for k in range(4):
            tt = t - tq - k * 0.35
            if 0 <= tt <= 2.2:
                pp = tt / 2.2
                ring(d, sx, sy, r0 + 760 * eout(pp), RED, 12 - 2 * k, (1 - pp) * 0.95)
    d.flush()
    # glow 35-41.5
    ga = fade(t, 34.9, 41.5, 0.4, 0.1)
    if ga > 0:
        g = glow_sprite(220)
        paste(fr, g, sx, sy, 1 + 0.12 * math.sin(t * 5), ga * (0.75 + 0.25 * math.sin(t * 5)))
        dd = aggdraw.Draw(fr); dd.ellipse((sx - r0, sy - r0, sx + r0, sy + r0), aggdraw.Brush(RED, int(200 * ga))); dd.flush()
        pi = prog(t, 35.6, 35.9)
        la = ga * (1 - prog(t, 38.0, 38.3) * 0.0)
        pill(fr, 'LA GUAIRA', sx, sy + r0 + 75, 48, sc=0.6 + 0.4 * eback(pi), a=la * pi)
        paste(fr, text_img('el lugar más golpeado', 36, WHITE, 700), sx, sy + r0 + 145, 1, la * prog(t, 36.4, 36.8) * (1 - prog(t, 38.0, 38.3)))
    # magnitude pills
    ma = fade(t, 29.7, 35.0, 0.01, 0.3)
    for i, (tq, mag, x) in enumerate(((29.72, '7.2', 290), (30.80, '7.5', 790))):
        p = prog(t, tq, tq + 0.3)
        if p > 0 and ma > 0:
            pill(fr, mag, x, 1190, 96, sc=0.4 + 0.6 * eback(p), a=ma * clamp(p * 4), w=900, padx=44)
            paste(fr, text_img(f'Sismo {i + 1} · magnitud', 30, GBLUE, 700), x, 1290, 1, ma * p)
    # dos terremotos label
    pill(fr, '2 TERREMOTOS', 540, 700, 40, bg=NAVY, a=fade(t, 28.0, 35.0, 0.3, 0.3) * 1, sc=0.8 + 0.2 * eback(prog(t, 28.0, 28.3)))
    # counter 39
    ca = fade(t, 32.2, 35.0, 0.15, 0.3)
    if ca > 0:
        n = int(round(39 * eout(prog(t, 32.3, 33.35))))
        cy = 1490
        dd = aggdraw.Draw(fr)
        ring(dd, 300, cy, 58, WHITE, 8, ca)
        ang = -math.pi / 2 + 2 * math.pi * prog(t, 32.3, 33.35) * 1
        dd.line((300, cy, 300 + 44 * math.cos(ang), cy + 44 * math.sin(ang)), aggdraw.Pen(RED, 8, int(255 * ca)))
        dd.rectangle((290, cy - 82, 310, cy - 64), aggdraw.Brush(WHITE, int(255 * ca)))
        dd.flush()
        paste(fr, text_img(str(n), 190, RED, 900, shadow=True), 560, cy - 10, 1, ca)
        paste(fr, text_img('segundos de diferencia', 46, WHITE, 800), 540, cy + 120, 1, ca)
    # counter 6500
    ka = fade(t, 38.15, 41.5, 0.2, 0.1)
    if ka > 0:
        p = prog(t, 38.25, 40.5)
        n = int(round(6500 * eout(p) / 10) * 10)
        txt = f'+{n:,}'
        def panel(d, l):
            rrect(d, (80, 1170, 1000, 1640), 40, fill=NAVY + (int(235 * ka),), outline=RED + (int(255 * ka),), width=4)
        overlay_rgba(fr, panel)
        paste(fr, text_img(txt, 200, WHITE if p < 1 else RED, 900), W / 2, 1360, 1 + 0.06 * (1 - prog(t, 40.5, 40.8)) * (p >= 1), ka)
        paste(fr, text_img('muertos (cifra oficial)', 50, GBLUE, 800), W / 2, 1530, 1, ka * prog(t, 38.6, 39.0))
    return fr

# --- scene 4: cross section
SURF = 1130
LAYERS = [  # name, top offset, color
    ('Rellenos', 0, (120, 108, 86)),
    ('Sedimentos de los ríos', 150, (92, 74, 54)),
    ('Roca firme', 420, (40, 52, 78)),
]
GROUND_BOT = 1780
BUILD = [(130, 150, 230), (300, 130, 310), (450, 160, 260), (640, 140, 340), (810, 150, 250)]

def scene4(t):
    fr = Image.new('RGBA', (W, H), NAVY_D + (255,))
    d = aggdraw.Draw(fr)
    # grid
    gp = aggdraw.Pen((30, 60, 110), 1, 120)
    for x in range(0, W, 60): d.line((x, 0, x, H), gp)
    for y in range(0, H, 60): d.line((0, y, W, y), gp)
    d.flush()
    reveal = eio(prog(t, 42.8, 43.7))
    liq = eio(prog(t, 53.75, 54.6))
    quake = math.exp(-max(0, t - 51.96) * 2.5) if t >= 51.96 else 0
    amp_t = lambda k: (22 - k * 5) * liq
    def edge(y, k, x):
        return y + amp_t(k) * math.sin(x / 95 + t * 5.0 + k * 1.3) + 4 * quake * math.sin(x / 40 + t * 40)
    X0, X1 = 60, 1020
    xs = list(range(X0, X1 + 1, 12))
    clipy = SURF + (GROUND_BOT - SURF) * reveal
    d = aggdraw.Draw(fr)
    for k, (name, off, col) in enumerate(LAYERS):
        top = SURF + off
        bot = SURF + LAYERS[k + 1][1] if k + 1 < len(LAYERS) else GROUND_BOT
        if top >= clipy: continue
        botc = min(bot, clipy)
        tops = [(x, min(edge(top, k, x) if k > 0 else edge(top, 0, x), clipy)) for x in xs]
        if k + 1 < len(LAYERS) and bot <= clipy:
            bots = [(x, edge(bot, k + 1, x)) for x in reversed(xs)]
        else:
            bots = [(x, botc) for x in reversed(xs)]
        pts = [c for p in tops + bots for c in p]
        d.polygon(pts, aggdraw.Brush(col, 255))
        # texture dots
        rnd = random.Random(k)
        for i in range(90):
            x = rnd.uniform(X0 + 10, X1 - 10); y = rnd.uniform(top + 10, bot - 10)
            if y > clipy: continue
            y += amp_t(k) * 0.7 * math.sin(x / 95 + t * 5 + k)
            rr = rnd.uniform(2, 5) if k < 2 else rnd.uniform(1, 2)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), aggdraw.Brush((0, 0, 0) if k < 2 else GBLUE, 60))
    # cut-edge outline
    if reveal > 0:
        d.rectangle((X0, SURF, X1, clipy), aggdraw.Pen(GBLUE, 3, 200))
    # buildings
    ba = prog(t, 42.0, 42.6)
    for i, (bx, bw, bh) in enumerate(BUILD):
        base_y = edge(SURF, 0, bx + bw / 2)
        tilt = (math.radians(7) * math.sin(t * 3.2 + i) * liq) + math.radians(1.5) * quake * math.sin(t * 30 + i)
        if t > 55.0: tilt += math.radians(10) * prog(t, 55.0, 55.3) * (1 if i % 2 else -1)
        cx = bx + bw / 2
        def rot(px, py):
            dx, dy = px - cx, py - base_y
            return (cx + dx * math.cos(tilt) - dy * math.sin(tilt), base_y + dx * math.sin(tilt) + dy * math.cos(tilt))
        hh = bh * eout(prog(t, 41.6 + i * 0.08, 42.2 + i * 0.08))
        if hh < 2: continue
        corners = [rot(bx, base_y), rot(bx + bw, base_y), rot(bx + bw, base_y - hh), rot(bx, base_y - hh)]
        d.polygon([c for p in corners for c in p], aggdraw.Brush((150, 170, 200), int(255 * ba)))
        # windows
        wb = aggdraw.Brush(NAVY_D, int(255 * ba))
        for wy in range(int(base_y - hh + 22), int(base_y - 30), 46):
            for wx in range(int(bx + 18), int(bx + bw - 30), 38):
                q = [rot(wx, wy), rot(wx + 20, wy), rot(wx + 20, wy + 24), rot(wx, wy + 24)]
                d.polygon([c for p in q for c in p], wb)
    d.flush()
    # header
    hp = prog(t, 41.66, 41.95)
    hdr_a = fade(t, 41.6, 55.25, 0.01, 0.2)
    i1 = text_img('¿POR QUÉ', 104, WHITE, 900); i2 = text_img('AHÍ?', 104, RED, 900)
    w1, w2 = i1.width - 32, i2.width - 32; tw = w1 + w2 + 28
    paste(fr, i1, W / 2 - tw / 2 + w1 / 2, 600, 0.5 + 0.5 * eback(hp), hdr_a * clamp(hp * 3))
    hp2 = prog(t, 42.18, 42.45)
    paste(fr, i2, W / 2 + tw / 2 - w2 / 2, 600, 0.5 + 0.5 * eback(hp2), hdr_a * clamp(hp2 * 3))
    # labels
    labs = [(0, 'Rellenos', 50.68, SURF + 75), (1, 'Sedimentos de los ríos', 48.38, SURF + 285), (2, 'Roca firme', 46.88, SURF + 540)]
    for k, name, ts, ly in labs:
        p = prog(t, ts, ts + 0.3)
        if p <= 0 or clipy < ly: continue
        ly2 = ly + amp_t(k) * math.sin(300 / 95 + t * 5 + k)
        pill(fr, name, 90, ly2, 44, bg=NAVY_D, a=p, sc=1, w=800) if False else None
        im = text_img(name, 46, WHITE, 800)
        overlay_rgba(fr, lambda dd, l: rrect(dd, (84, ly2 - 42, 84 + im.width + 4, ly2 + 42), 22, fill=(0, 0, 0, int(150 * p))))
        paste(fr, im, 100 - 14, ly2, 1, p, 'l')
    # "no está sobre roca firme" X mark
    xp = prog(t, 46.0, 46.4)
    if xp > 0 and clipy > SURF + 540:
        dd = aggdraw.Draw(fr); pen = aggdraw.Pen(RED, 12, int(255 * xp))
        cx, cy = 900, SURF + 540
        dd.line((cx - 40, cy - 40, cx + 40, cy + 40), pen); dd.line((cx + 40, cy - 40, cx - 40, cy + 40), pen); dd.flush()
    lp = prog(t, 54.2, 54.5)
    if lp > 0: pill(fr, 'SUELO COMO LÍQUIDO', W / 2, 1850, 46, a=lp * fade(t, 54.2, 55.25, 0.01, 0.15), sc=0.7 + 0.3 * eback(lp))
    if quake > 0.01:
        pill(fr, 'SISMO', W / 2, 720, 40, a=quake, sc=1)
    return fr

def scene_05(t):  # 55.25 - 57.0
    c = comp('05')
    base = c.sp(495, 1120)
    p = eio(prog(t, 55.1, 57.1))
    z = lerp(1.05, 1.55, p)
    nat = (base[0] / CS, base[1] / CS)
    v = View.focus(c, z, base, (lerp(nat[0], 540, p), lerp(nat[1], 1150, p)))
    fr = v.render().convert('RGBA')
    bx, by = v.src_to_screen(495, 1150)
    a = prog(t, 55.75, 56.05)
    if a > 0:
        dd = aggdraw.Draw(fr); pen = aggdraw.Pen(RED, 8, int(255 * a))
        poly(dd, [(150, by - 90), (150, by + 60), (930, by + 60), (930, by - 90)], pen) if False else None
        dd.line((180, by + 110, 180, by + 150, 900, by + 150, 900, by + 110), pen); dd.flush()
        pill(fr, 'PERDIERON SU BASE', W / 2, by + 220, 44, a=a, sc=0.7 + 0.3 * eback(a))
    return fr

def scene5(t):  # 57.0 - 66.85
    v = kb('06', t, 56.9, 66.9, 1.0, 1.08, 0.47, 0.5, 0.5, 0.5)
    fr = v.render().convert('RGBA')
    overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=(2, 8, 22, 95)))
    # header
    ha = fade(t, 57.0, 64.5, 0.3, 0.25)
    pill(fr, 'ENTRE DOS FALLAS', W / 2, 570, 50, bg=NAVY, a=ha * prog(t, 59.0, 59.3), sc=0.7 + 0.3 * eback(prog(t, 59.0, 59.3)))
    # faults
    sea_pts = jag_path(40, 1620, 1040, 1585, 22, 16, 3)
    mnt_pts = jag_path(40, 860, 1040, 780, 22, 22, 9)
    d = aggdraw.Draw(fr)
    for pts, ts, lab, ly in ((sea_pts, 60.6, 'Falla de San Sebastián', 1690), (mnt_pts, 61.55, 'Falla de Macuto', 745)):
        p = eio(prog(t, ts, ts + 0.9))
        part = partial(pts, p)
        poly(d, part, aggdraw.Pen(RED, 22, 70))
        poly(d, part, aggdraw.Pen(RED, 9, 255))
    d.flush()
    for pts, ts, lab, ly, tag in ((sea_pts, 60.6, 'Falla de San Sebastián', 1690, 'en el mar'), (mnt_pts, 61.55, 'Falla de Macuto', 712, '')):
        p = prog(t, ts + 0.3, ts + 0.6)
        if p > 0:
            pill(fr, lab, W / 2, ly, 44, bg=RED, a=p, sc=0.7 + 0.3 * eback(p))
            paste(fr, text_img(tag, 30, WHITE, 700), W / 2, ly + (60 if ly > 1000 else -58), 1, p * (1 - prog(t, 64.5, 64.8)))
    # La Guaira squeezed
    gp = prog(t, 62.1, 62.4)
    if gp > 0:
        pill(fr, 'LA GUAIRA', W / 2, 1450, 46, fg=WHITE, bg=NAVY, a=gp, sc=0.7 + 0.3 * eback(gp))
        dd = aggdraw.Draw(fr); pen = aggdraw.Pen(RED, 10, int(255 * gp))
        off = 10 * math.sin(t * 6)
        for yy, dirn in ((1540 + off, -1), (1360 - off, 1)):
            dd.line((W / 2 - 30, yy - 22 * dirn, W / 2, yy, W / 2 + 30, yy - 22 * dirn), pen)
        dd.flush()
    # houses
    HS = [(150, 1010), (250, 960), (360, 1060), (470, 990), (600, 1080), (700, 975), (820, 1050), (930, 990), (300, 1180), (760, 1190), (520, 1200)]
    dd = aggdraw.Draw(fr)
    for i, (hx, hy) in enumerate(HS):
        p = prog(t, 63.0 + i * 0.12, 63.25 + i * 0.12)
        if p > 0:
            house_icon(dd, hx, hy, 52 * eback(p), op=int(255 * clamp(p * 2)))
    dd.flush()
    ca = prog(t, 64.7, 65.0)
    if ca > 0:
        pill(fr, 'Casas en laderas y cauces de ríos', W / 2, 570, 44, bg=NAVY, a=ca, sc=0.8 + 0.2 * eback(ca))
    return fr

def scene6_split(t):  # 66.85 - 69.35
    fr = Image.new('RGBA', (W, H), NAVY_D + (255,))
    c2 = comp('02'); p = prog(t, 66.8, 69.4)
    vl = View(c2, lerp(1.15, 1.25, p), c2.w * 0.5, c2.h * lerp(0.5, 0.55, p), 540, H)
    fr.paste(vl.render(), (0, 0))
    c1 = comp('01'); cp = c1.sp(*MAP_CIRCLE)
    vr = View.focus(c1, 2.2, cp, (270, 1000), 540, H)
    right = vr.render().convert('RGBA')
    sx, sy = vr.to_screen(cp)
    d = aggdraw.Draw(right)
    r0 = 54 * c1.s * 540 / vr.bw
    ring(d, sx, sy, r0, RED, 7, 1)
    for k in range(3):
        pp = ((t - 66.85) * 0.7 + k / 3) % 1
        ring(d, sx, sy, r0 + 420 * pp, RED, 9, (1 - pp))
    d.flush()
    sl = eout(prog(t, 66.85, 67.3))
    fr.paste(right, (int(540 + 540 * (1 - sl)), 0))
    overlay_rgba(fr, lambda dd, l: dd.rectangle((0, 1180, W, 1480), fill=(2, 8, 22, 150)))
    dd = aggdraw.Draw(fr); dd.line((540, 0, 540, H), aggdraw.Pen(RED, 10, 255)); dd.flush()
    pa = prog(t, 66.9, 67.2); pb = prog(t, 67.75, 68.05)
    paste(fr, text_img('1999', 130, RED, 900, 6, (0, 0, 0)), 270, 1290, 0.5 + 0.5 * eback(pa), clamp(pa * 3))
    paste(fr, text_img('Deslave', 44, WHITE, 800), 270, 1400, 1, pa)
    paste(fr, text_img('2026', 130, RED, 900, 6, (0, 0, 0)), 810, 1290, 0.5 + 0.5 * eback(pb), clamp(pb * 3))
    paste(fr, text_img('Terremotos', 44, WHITE, 800), 810, 1400, 1, pb)
    pill(fr, '2 AVISOS', W / 2, 700, 46, a=prog(t, 68.2, 68.5), sc=0.7 + 0.3 * eback(prog(t, 68.2, 68.5)))
    return fr

def scene6_poll(t):  # 69.35 - end
    v = kb('06', t, 69.0, 74.2, 1.12, 1.2, 0.5, 0.5, 0.5, 0.48)
    fr = v.render().filter(ImageFilter.BoxBlur(10)).convert('RGBA')
    overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=(2, 8, 22, 120)))
    p = eout(prog(t, 69.4, 69.85))
    cy = 1000 + 120 * (1 - p)
    def card(d, l):
        rrect(d, (80, cy - 360, 1000, cy + 330), 40, fill=NAVY + (int(245 * p),), outline=GBLUE + (int(120 * p),), width=3)
        d.rounded_rectangle((80, cy - 360, 1000, cy - 340), 10, fill=RED + (int(255 * p),))
    overlay_rgba(fr, card)
    pill(fr, 'ENCUESTA', W / 2, cy - 280, 34, a=p)
    for i, ln in enumerate(['¿La reconstruirán', 'de forma segura?']):
        q = prog(t, 69.6 + i * 0.25, 69.9 + i * 0.25)
        paste(fr, text_img(ln, 66, WHITE if i == 0 else RED, 900), W / 2, cy - 170 + i * 84, 1, q)
    for i, opt in enumerate(['Sí', 'No']):
        q = eback(prog(t, 70.3 + i * 0.25, 70.65 + i * 0.25))
        if q <= 0: continue
        yy = cy + 60 + i * 140
        x0 = 140 + (1 - q) * 300
        sel = 0.5 + 0.5 * math.sin((t - 71.0) * 4 + i * math.pi)
        fill_w = 800 * clamp((t - 70.9 - i * 0.3) / 1.2) * 0.0
        def opt_box(d, l, yy=yy, x0=x0, sel=sel):
            rrect(d, (x0, yy - 52, x0 + 800, yy + 52), 52, fill=(20, 52, 108, 255),
                  outline=(RED if t > 71.0 else GBLUE) + (int(255 * (0.4 + 0.6 * sel)) if t > 71 else 200,), width=5)
        overlay_rgba(fr, opt_box)
        dd = aggdraw.Draw(fr)
        ring(dd, x0 + 60, yy, 20, WHITE, 5, 1)
        if t > 71.0: dd.ellipse((x0 + 50, yy - 10, x0 + 70, yy + 10), aggdraw.Brush(RED, int(255 * sel)))
        dd.flush()
        paste(fr, text_img(opt, 54, WHITE, 900), x0 + 110, yy, 1, 1, 'l')
    cp = prog(t, 72.6, 72.9)
    if cp > 0:
        paste(fr, text_img('Te leo en los comentarios', 54, WHITE, 900, shadow=True), W / 2, 1520, 0.6 + 0.4 * eback(cp), clamp(cp * 3))
        e = emoji_img('👇', 130)
        paste(fr, e, W / 2, 1680 + 18 * abs(math.sin(t * 6)), 0.6 + 0.4 * eback(cp), clamp(cp * 3))
    return fr

SCENES = [
    (0.0, 10.9, scene1),
    (10.9, 13.75, scene_map_zoom),
    (13.75, 17.85, scene_02),
    (17.85, 21.0, scene_03),
    (21.0, 25.65, scene_04),
    (25.65, 41.5, scene3),
    (41.5, 55.25, scene4),
    (55.25, 57.0, scene_05),
    (57.0, 66.85, scene5),
    (66.85, 69.35, scene6_split),
    (69.35, 99, scene6_poll),
]
TRANS = {10.9: 'glitch', 13.75: 'wipe', 17.85: 'wipe', 21.0: 'wipe', 25.65: 'glitch', 41.5: 'glitch',
         55.25: 'wipe', 57.0: 'glitch', 66.85: 'glitch', 69.35: 'wipe'}
SHAKES = [(9.70, 34, 0.7), (29.72, 22, 0.9), (30.80, 26, 0.9), (51.96, 14, 0.8)]

# ---------------------------------------------------------------- post
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 * 0.9 + ((yy - H / 2) / (H / 2)) ** 2 * 0.75)
VIG = (1 - 0.62 * np.clip((rr - 0.45) / 0.75, 0, 1) ** 1.5)[..., None].astype(np.float32)
del yy, xx, rr
GRAIN = [np.asarray(Image.fromarray(np.random.default_rng(i).normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.int16)[..., None] - 128 for i in range(6)]
FLK_RND = np.random.default_rng(42)
FLICK = 1 + FLK_RND.normal(0, 0.018, NFR + 10)
for i in FLK_RND.integers(0, NFR, 14):
    FLICK[i:i + 3] -= FLK_RND.uniform(0.08, 0.18)

def post(fr, t, fi):
    arr = np.asarray(fr.convert('RGB')).astype(np.float32)
    arr *= VIG * FLICK[fi]
    arr += GRAIN[fi % 6] * 0.09 * 1.0
    # transitions
    for tb, kind in TRANS.items():
        if kind == 'glitch' and abs(t - tb) < 0.2:
            inten = 1 - abs(t - tb) / 0.2
            rnd = random.Random(fi)
            dx = int(26 * inten)
            arr[..., 0] = np.roll(arr[..., 0], dx, 1); arr[..., 2] = np.roll(arr[..., 2], -dx, 1)
            for _ in range(int(8 * inten) + 2):
                y = rnd.randint(0, H - 80); h = rnd.randint(10, 90)
                arr[y:y + h] = np.roll(arr[y:y + h], rnd.randint(-90, 90), 1)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    out = Image.fromarray(arr)
    # shake
    sx = sy = 0
    for ts, amp, du in SHAKES:
        if ts <= t < ts + du:
            k = math.exp(-(t - ts) * 5)
            sx += amp * k * math.sin(fi * 2.7); sy += amp * k * math.cos(fi * 3.3)
    if sx or sy:
        sc = 1.05
        out = out.transform((W, H), Image.AFFINE, (1 / sc, 0, (W - W / sc) / 2 - sx, 0, 1 / sc, (H - H / sc) / 2 - sy), Image.BILINEAR)
    return out

def frame(fi):
    t = fi / FPS
    for a, b, fn in SCENES:
        if a <= t < b: break
    fr = fn(t)
    if 11.0 <= t < 41.5: draw_timeline(fr, t)
    # impact flash "se cumplió"
    if 9.70 <= t < 10.1:
        k = 1 - (t - 9.70) / 0.4
        overlay_rgba(fr, lambda d, l: d.rectangle((0, 0, W, H), fill=RED + (int(70 * k),)))
    out = post(fr, t, fi).convert('RGBA')
    # wipes on top
    for tb, kind in TRANS.items():
        if kind == 'wipe' and abs(t - tb) < 0.2:
            p = (t - (tb - 0.2)) / 0.4
            if p < 0.5: xa, xb = 0, W * eio(p / 0.5); ex = xb
            else: xa, xb = W * eio((p - 0.5) / 0.5), W; ex = xa
            def wp(d, l): d.rectangle((xa, 0, xb, H), fill=NAVY + (255,)); d.rectangle((ex - 12, 0, ex + 12, H), fill=RED + (255,))
            overlay_rgba(out, wp)
    draw_subs(out, t)
    # final fade to navy (continuity with cierre)
    if t > DUR - 0.35:
        k = clamp((t - (DUR - 0.35)) / 0.35)
        overlay_rgba(out, lambda d, l: d.rectangle((0, 0, W, H), fill=NAVY + (int(255 * k),)))
    return out.convert('RGB')

def run(start, end, outpath):
    build_comps()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', outpath],
                         stdin=subprocess.PIPE)
    for fi in range(start, end):
        p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        build_comps()
        for ts in sys.argv[3:]:
            frame(int(float(ts) * FPS)).save(os.path.join(sys.argv[2], f'f_{float(ts):05.1f}.jpg'), quality=85)
    else:
        run(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
