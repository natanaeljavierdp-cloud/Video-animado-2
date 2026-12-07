# Núcleo: fuentes, texto, efectos globales
import numpy as np, math, json, unicodedata, re, difflib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
D = '/tmp/claude-0/s/129396377116/scratchpad/vyc'
FD = D + '/fonts2/'
CREAM = (247, 244, 236); NAVY = (14, 26, 43); GOLD = (154, 116, 50); GOLDB = (217, 181, 106)
ENDCREAM = (247, 243, 235)
FONTS = {'cg': 'CG-SemiBold.ttf', 'cgi': 'CG-SemiBoldItalic.ttf', 'cz': 'Cinzel-SemiBold.ttf',
         'czb': 'Cinzel-ExtraBold.ttf', 'mb': 'Montserrat-Black.ttf', 'mr': 'Montserrat-Regular.ttf'}
_fc = {}
def F(name, size):
    k = (name, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + FONTS[name], int(size))
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ss(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def eo(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, u): return a + (b - a) * u
def lerpc(c1, c2, u): return tuple(int(round(lerp(a, b, u))) for a, b in zip(c1, c2))
def ramp(t, t0, d): return ss((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)

# ---------------- imágenes de palabras (cache) ----------------
_wc = {}
def word_img(text, font, size, color, glow=0, shadow=0, glowcol=None):
    key = (text, font, int(size), color, glow, shadow, glowcol)
    if key in _wc: return _wc[key]
    f = F(font, size)
    asc, desc = f.getmetrics()
    pad = int(max(glow * 2.5, shadow * 2.5, 6)) + 6
    w = int(math.ceil(f.getlength(text))) + 2 * pad + 4
    h = asc + desc + 2 * pad
    txt = Image.new('L', (w, h), 0)
    ImageDraw.Draw(txt).text((pad, pad + asc), text, font=f, fill=255, anchor='ls')
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow:
        sh = txt.filter(ImageFilter.GaussianBlur(shadow))
        sa = sh.point(lambda v: int(v * 0.75))
        out = Image.composite(Image.new('RGBA', (w, h), (0, 0, 0, 255)), out, sa)
        out.putalpha(sa)
    if glow:
        g = txt.filter(ImageFilter.GaussianBlur(glow)).point(lambda v: int(min(255, v * 1.3)))
        gl = Image.new('RGBA', (w, h), (glowcol or color) + (0,)); gl.putalpha(g)
        out = Image.alpha_composite(out, gl)
    col = Image.new('RGBA', (w, h), color + (0,)); col.putalpha(txt)
    out = Image.alpha_composite(out, col)
    res = (out, pad, asc)
    _wc[key] = res
    return res

def put(canvas, wi, x, ybase, alpha=1.0, scale=1.0, cx=None):
    """pega imagen de palabra; (x, ybase) = inicio de la palabra en la línea base"""
    if alpha <= 0.003: return
    img, pad, asc = wi
    ox, oy = x - pad, ybase - asc - pad
    if abs(scale - 1) > 0.002:
        w0, h0 = img.size
        nw, nh = max(1, int(w0 * scale)), max(1, int(h0 * scale))
        ccx, ccy = ox + w0 / 2, oy + h0 / 2
        img = img.resize((nw, nh), Image.BILINEAR)
        ox, oy = ccx - nw / 2, ccy - nh / 2
    m = img.getchannel('A')
    if alpha < 0.997: m = m.point(lambda v, a=alpha: int(v * a))
    canvas.paste(img, (int(round(ox)), int(round(oy))), m)

# ---------------- maquetación de texto ----------------
def layout(tokens, maxw, cx, ytop, lh=1.25, align='center'):
    """tokens: dicts con text,font,size (+ estilo). '\\n' en text = salto forzado.
    Asigna x, y (línea base). Devuelve altura total."""
    lines, cur, cw = [], [], 0.0
    for tk in tokens:
        if tk['text'] == '\n':
            lines.append((cur, cw)); cur, cw = [], 0.0; continue
        f = F(tk['font'], tk['size'])
        w = f.getlength(tk['text']); sp = f.getlength(' ') * tk.get('spf', 1.0)
        if cur and cw + sp + w > maxw:
            lines.append((cur, cw)); cur, cw = [], 0.0
        if cur: cw += sp
        tk['dx'] = cw; tk['w'] = w; cur.append(tk); cw += w
    if cur: lines.append((cur, cw))
    y = ytop
    for ln, lw in lines:
        size = max(t['size'] for t in ln) if ln else 40
        asc = max(F(t['font'], t['size']).getmetrics()[0] for t in ln) if ln else 40
        base = y + asc * 0.92
        x0 = cx - lw / 2 if align == 'center' else cx
        for t in ln:
            t['x'] = x0 + t['dx']; t['y'] = base + t.get('rise', 0)
        y += size * lh
    return y - ytop

def fit_size(text, font, maxw, start):
    s = start
    while s > 10 and F(font, s).getlength(text) > maxw: s -= 2
    return s

def toks(text, font, size, color, gold=(), goldcol=None, glow=0, t0=None, times=None, **kw):
    """crea tokens desde un texto; gold = índices dorados"""
    out = []
    for i, w in enumerate(text.split(' ')):
        d = dict(text=w, font=font, size=size, color=color, glow=0)
        if i in gold:
            d['color'] = goldcol or GOLDB; d['glow'] = glow
        if times is not None: d['ta'] = times[i]
        d.update(kw)
        out.append(d)
    return out

def draw_tokens(canvas, tk_list, t, ox=0, oy=0, fade=0.28, rise=22, alpha=1.0, pop=0.0):
    for tk in tk_list:
        ta = tk.get('ta', -1e9)
        u = (t - ta) / fade
        if u <= 0: continue
        a = ss(u) * alpha * tk.get('alpha', 1.0)
        dy = rise * (1 - eo(u))
        sc = 1.0
        if pop and 0 < u < 3: sc = 1 + pop * math.sin(math.pi * clamp(u / 2.2)) * (1 - clamp(u / 3))
        wi = word_img(tk['text'], tk['font'], tk['size'], tk['color'], glow=tk.get('glow', 0),
                      shadow=tk.get('shadow', 0))
        put(canvas, wi, tk['x'] + ox, tk['y'] + dy + oy, a, sc)

# ---------------- efectos globales (precalculados por proceso) ----------------
_fx = {}
def fx():
    if _fx: return _fx
    rng = np.random.RandomState(11)
    # rayos diagonales (desde arriba-derecha hacia abajo-izquierda)
    RW, RH = 1500, 2100
    yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
    ang = math.radians(28)
    u = xx * math.cos(ang) + yy * math.sin(ang)   # perpendicular a los rayos
    v = -xx * math.sin(ang) + yy * math.cos(ang) + RW * math.sin(ang)
    m = np.zeros_like(u)
    for k in range(9):
        c = rng.uniform(-200, 1900); w = rng.uniform(25, 110); a = rng.uniform(0.35, 1.0)
        m += a * np.exp(-((u - c) / w) ** 2)
    fall = np.clip(1.25 - v / 2000.0, 0, 1) ** 1.6
    m = (m * fall)
    m = np.array(Image.fromarray((np.clip(m, 0, 1.5) / 1.5 * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255.0
    _fx['rays'] = m
    # viñeta
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
    _fx['vig'] = np.clip(r - 0.45, 0, 1) ** 1.6
    # grano
    _fx['grain'] = [rng.normal(0, 4.2, (H, W)).astype(np.float32) for _ in range(6)]
    # polvo
    N = 120
    _fx['dust'] = dict(x=rng.uniform(0, W, N), y=rng.uniform(0, H, N), vx=rng.uniform(-8, 8, N),
                       vy=rng.uniform(10, 38, N), s=rng.choice([0, 0, 0, 1, 1, 2, 3], N),
                       ph=rng.uniform(0, 6.28, N), fr=rng.uniform(0.6, 2.0, N), z=rng.uniform(0.6, 1.6, N))
    spr = []
    for rad in (2.2, 3.5, 6.0, 10.0):
        n = int(rad * 3) + 1
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32)
        g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (rad / 2) ** 2))
        spr.append(g)
    _fx['spr'] = spr
    # luz desde arriba
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    _fx['toplight'] = (np.exp(-((xx - W / 2) / 360) ** 2) * np.clip(1 - yy / 1500, 0, 1) ** 1.5)[..., None]
    return _fx

def apply_fx(arr, t, L, rays=0.3, dust=1.0, vig=1.0, camdx=0, camdy=0):
    """arr float32 HxWx3 0..255. L = claridad de escena (0 oscuro, 1 crema)"""
    e = fx()
    # rayos: screen
    rm = e['rays']
    ox = int(200 + 120 * math.sin(t * 0.11) + camdx * 0.3); oy = int(90 + 60 * math.sin(t * 0.07 + 1) + camdy * 0.3)
    m = rm[oy:oy + H, ox:ox + W]
    breath = 0.8 + 0.2 * math.sin(t * 0.9)
    s = rays * breath
    col = np.array(lerpc(GOLDB, (255, 236, 190), L), np.float32) / 255.0
    a = (m * s)[..., None] * col[None, None, :]
    arr[:] = 255 - (255 - arr) * (1 - a)
    # polvo
    if dust > 0:
        dd = e['dust']; spr = e['spr']
        dc = np.array(GOLDB if L < 0.5 else GOLD, np.float32)
        xs = (dd['x'] + dd['vx'] * t + 25 * np.sin(t * 0.5 * dd['fr'] + dd['ph']) + camdx * dd['z']) % (W + 40) - 20
        ys = (dd['y'] - dd['vy'] * t + camdy * dd['z']) % (H + 40) - 20
        tw = 0.45 + 0.55 * (0.5 + 0.5 * np.sin(t * dd['fr'] * 2 + dd['ph']))
        for i in range(len(xs)):
            g = spr[dd['s'][i]]; n = g.shape[0] // 2
            x, y = int(xs[i]), int(ys[i])
            x0, y0, x1, y1 = x - n, y - n, x + n + 1, y + n + 1
            if x0 < 0 or y0 < 0 or x1 > W or y1 > H: continue
            al = (g * (tw[i] * dust * (0.85 if L < 0.5 else 0.55)))[..., None]
            sub = arr[y0:y1, x0:x1]
            sub[:] = sub * (1 - al) + dc * al if L >= 0.5 else 255 - (255 - sub) * (1 - al * dc / 255.0)
    # viñeta
    if vig > 0:
        v = e['vig'] * vig * lerp(0.62, 0.22, L)
        arr *= (1 - v)[..., None]
    return arr

def finish(img, t):
    e = fx()
    a = np.asarray(img, np.float32)
    a = a + e['grain'][int(t * FPS) % 6][..., None]
    return np.clip(a, 0, 255).astype(np.uint8)

# ---------------- gradientes ----------------
def vgrad(w, h, stops):
    """stops: lista (pos 0..1, color)"""
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3), np.float32)
    for c in range(3):
        out[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    return np.repeat(out[:, None, :], w, axis=1)

_big = {}
def bigword(word, light):
    k = (word, light)
    if k in _big: return _big[k]
    f = F('czb', 380)
    w = int(f.getlength(word)) + 200
    im = Image.new('L', (w, 600), 0)
    ImageDraw.Draw(im).text((100, 450), word, font=f, fill=255, anchor='ls')
    im = im.filter(ImageFilter.GaussianBlur(26))
    if w > W * 1.25:
        im = im.resize((int(W * 1.25), int(600 * W * 1.25 / w)), Image.BILINEAR)
    col = NAVY if light else (240, 228, 200)
    rgba = Image.new('RGBA', im.size, col + (0,))
    rgba.putalpha(im.point(lambda v: int(v * (0.10 if light else 0.085))))
    _big[k] = rgba
    return rgba

def paste_big(canvas, t, light, dx=0, dy=0, ycenter=960):
    # BIEN hasta 43.8, luego IMAGEN
    for word, a in (('BIEN', 1 - ramp(t, 43.9, 0.8)), ('IMAGEN', ramp(t, 43.9, 0.8))):
        if a <= 0.01: continue
        im = bigword(word, light)
        x = W / 2 - im.width / 2 + 40 * math.sin(t * 0.13) + dx * 0.25
        y = ycenter - im.height / 2 + 30 * math.sin(t * 0.17 + 2) + dy * 0.25
        m = im.getchannel('A')
        if a < 0.99: m = m.point(lambda v: int(v * a))
        canvas.paste(im, (int(x), int(y)), m)

def cam(t, t0, amp=1.0, push=0.010):
    z = 1.0 + push * (t - t0) + 0.012 * math.sin(t * 0.6)
    dx = amp * (22 * math.sin(t * 0.37 + t0) + 8 * math.sin(t * 1.1))
    dy = amp * (16 * math.sin(t * 0.29 + 1 + t0) + 6 * math.sin(t * 0.9))
    return z, dx, dy

def P(c, x, y, k=1.0):
    z, dx, dy = c
    zz = 1 + (z - 1) * k
    return ((x - 540) * zz + 540 + dx * k, (y - 960) * zz + 960 + dy * k)
