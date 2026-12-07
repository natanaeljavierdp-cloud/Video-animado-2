"""Capital Curioso - Prueba de estilo 10 s (1080x1920, 30 fps).
Renderiza cuadros PNG a partir de las texturas de build_textures.py.
uso: python3 render.py TEX_DIR GEO_DIR OUT_DIR [frame_inicio frame_fin]
"""
import json, math, sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 10.0
NF = int(FPS * DUR)
RED = (214, 40, 40)          # #D62828
RED_F = np.array(RED, np.float32) / 255
FONT_DIR = "/usr/share/fonts/opentype/inter"
F_BLACK = f"{FONT_DIR}/Inter-Black.otf"
F_XBOLD = f"{FONT_DIR}/Inter-ExtraBold.otf"
F_BOLD = f"{FONT_DIR}/Inter-Bold.otf"
F_SEMI = f"{FONT_DIR}/Inter-SemiBold.otf"
F_SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
F_SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def merc(lat): return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lin(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): return 1 - (1 - x) ** 3
def eoutexpo(x): return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def eback(x, s=1.9): x -= 1; return x * x * ((s + 1) * x + s) + 1
def spring(x, f=3.2, d=5.5):  # 0->1 con rebote
    if x <= 0: return 0.0
    return 1 - math.exp(-d * x) * math.cos(f * 2 * math.pi * x)

# ------------------------------------------------------------------ guion
SUBS = [  # (texto, inicio, fin)
    ("Cada año, millones de latinos en Estados Unidos envían dinero a casa.", 0.15, 2.95),
    ("Y México es el país que más recibe.", 3.10, 5.70),
    ("En 2024 llegaron casi 65 mil millones de dólares.", 6.05, 9.60),
]
SUB_Y = 1475           # centro vertical de los subtitulos
SAFE_CX = 480          # centro horizontal (margen derecho libre)

# camara: (t, lon, lat, ancho_en_grados)
CAM = [
    (0.00, -48.0, 26.0, 175.0),
    (1.55, -98.0, 37.0, 50.0),
    (3.00, -99.0, 34.5, 44.0),
    (3.90, -100.3, 27.6, 33.0),
    (6.00, -100.6, 26.6, 31.0),
    (10.0, -101.2, 24.2, 25.5),
]
CAM_EASE = [eio, lambda x: eout(x) * .6 + x * .4, eio, lambda x: x, lambda x: x * x * 0.3 + x * 0.7]

def camera(t):
    for i in range(len(CAM) - 1):
        t0, *a = CAM[i]; t1, *b = CAM[i + 1]
        if t <= t1 or i == len(CAM) - 2:
            p = CAM_EASE[i](clamp((t - t0) / (t1 - t0)))
            # interpolar ancho en escala logaritmica
            wd = math.exp(math.log(a[2]) * (1 - p) + math.log(b[2]) * p)
            # centro: interpolar ponderado para que el zoom se sienta "hacia" el destino
            lon = a[0] + (b[0] - a[0]) * p
            y = merc(a[1]) + (merc(b[1]) - merc(a[1])) * p
            return lon, y, wd
CAMERA = camera

US_ANCHOR = (-98.5, 39.3)
MX_ANCHOR = (-106.3, 28.2)
CDMX = (-99.13, 19.43)
GDL = (-103.35, 20.67)
ROUTE_FROM = (-95.5, 37.8)

class Ctx:
    def __init__(self, tex, geo):
        self.tex = {}
        for n in ("world", "region"):
            m = json.load(open(f"{tex}/{n}.json"))
            m["color"] = cv2.cvtColor(cv2.imread(f"{tex}/{n}_color.png"), cv2.COLOR_BGR2RGB)
            m["shade"] = cv2.imread(f"{tex}/{n}_shade.png", 0)
            m["us"] = cv2.imread(f"{tex}/{n}_us.png", 0)
            m["mx"] = cv2.imread(f"{tex}/{n}_mx.png", 0)
            self.tex[n] = m
        b = json.load(open(f"{geo}/usmx.json"))["coordinates"][0]
        self.border = np.array(b, np.float64)
        rng = np.random.default_rng(7)
        self.grain = [np.clip(rng.normal(0, 7.5, (H, W)), -30, 30).astype(np.float32) for _ in range(6)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
        self.vign = np.clip(1.08 - 0.62 * r ** 2.2, 0.28, 1)[..., None].astype(np.float32)
        self.yy, self.xx = yy, xx
        top = np.clip(1 - yy / 430, 0, 1) ** 1.6 * 0.72
        bot = np.clip((yy - 1250) / 520, 0, 1) ** 1.4 * 0.55
        self.grad = (1 - np.maximum(top, bot))[..., None].astype(np.float32)
        self.title = make_title()

# ------------------------------------------------------------------ mapa
def to_screen(cam, lon, lat):
    cx, cy, wd = cam; s = W / wd
    return ((lon - cx) * s + W / 2, (cy - merc(lat)) * s + H / 2)

def to_screen_arr(cam, ll):
    cx, cy, wd = cam; s = W / wd
    lat = np.clip(ll[:, 1], -85, 85)
    y = np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))
    return np.stack([(ll[:, 0] - cx) * s + W / 2, (cy - y) * s + H / 2], 1)

def warp_layers(ctx, cam, name, dy=0.0):
    m = ctx.tex[name]; cx, cy, wd = cam; s = W / wd; k = s / m["ppd"]
    M = np.float32([[k, 0, (m["lon0"] - cx) * s + W / 2], [0, k, (cy - m["y1"]) * s + H / 2 + dy]])
    fl = cv2.INTER_LINEAR if k > 0.6 else cv2.INTER_AREA
    out = {}
    for key, bv in (("color", (5, 15, 18)), ("shade", 0), ("us", 0), ("mx", 0)):
        out[key] = cv2.warpAffine(m[key], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=bv)
    return out, M, m

def map_layers(ctx, cam):
    wd = cam[2]
    if wd >= 78: return warp_layers(ctx, cam, "world")[0]
    if wd <= 64: return warp_layers(ctx, cam, "region")[0]
    a = (wd - 64) / 14
    A = warp_layers(ctx, cam, "world")[0]; B = warp_layers(ctx, cam, "region")[0]
    return {k: cv2.addWeighted(A[k], a, B[k], 1 - a, 0) for k in A}

def render_map(ctx, t):
    """Devuelve imagen float32 RGB [0,1] con motion blur en el zoom rapido."""
    if 0.05 < t < 1.6: n, sh = 9, 1.15
    elif 3.0 < t < 3.9: n, sh = 3, 0.7
    else: n, sh = 1, 0
    acc = None
    for i in range(n):
        tt = t + ((i / (n - 1) - 0.5) * sh / FPS if n > 1 else 0)
        L = map_layers(ctx, CAMERA(tt))
        img = map_paint(ctx, L, tt, CAMERA(tt))
        acc = img if acc is None else acc + img
    return acc / n

def map_paint(ctx, L, t, cam):
    col = L["color"].astype(np.float32) / 255
    shade = L["shade"].astype(np.float32)[..., None] / 255
    # Estados Unidos en azul apagado
    a_us = 0.78 * eout(lin(t, 0.95, 1.65)) * (1 - 0.35 * lin(t, 6.0, 6.6))
    if a_us > 0:
        us = L["us"].astype(np.float32)[..., None] / 255
        blue = np.array([0.22, 0.34, 0.48], np.float32) * (0.5 + 0.85 * shade)
        col = col * (1 - us * a_us) + blue * us * a_us
        edge = cv2.morphologyEx(L["us"], cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)[..., None] / 255
        col = col + edge * 0.18 * a_us
    return col

def paint_mexico(ctx, img, t, cam):
    """Mexico en rojo con relieve 3D, brillo y revelado radial."""
    p = lin(t, 3.05, 3.85)
    if p <= 0: return img
    lift = 9.0 * eout(lin(t, 3.2, 4.0)) * (W / cam[2]) / 33
    L, M, m = warp_layers(ctx, cam, "region", dy=-lift)
    top = L["mx"].astype(np.float32) / 255
    sx, sy = to_screen(cam, *CDMX)
    R = eout(p) * 1300
    d = np.sqrt((ctx.xx - sx) ** 2 + (ctx.yy - sy) ** 2)
    rev = np.clip((R - d) / 90, 0, 1)
    top *= rev
    li = max(1, int(round(lift)))
    # cuerpo extruido: union del mascara desplazada hacia abajo
    body = cv2.dilate(top, np.ones((li + 1, 1), np.uint8), anchor=(0, 0))
    body = np.maximum(body, top)
    # sombra proyectada
    shadow = cv2.GaussianBlur(np.roll(np.roll(body, int(li * 1.6) + 4, 0), int(li * 0.8) + 2, 1), (0, 0), 9)
    img = img * (1 - 0.55 * shadow[..., None])
    side = np.array([0.36, 0.05, 0.06], np.float32)
    img = img * (1 - body[..., None]) + side * body[..., None]
    shade = L["shade"].astype(np.float32)[..., None] / 255
    red = RED_F * (0.42 + 0.95 * shade) + np.array([0.25, 0.08, 0.06], np.float32) * np.clip(shade - 0.75, 0, 1) * 2
    # destello de pintura en el frente del revelado
    front = np.clip(1 - np.abs(R - d) / 140, 0, 1)[..., None] * (1 - lin(t, 3.6, 3.95))
    red = red + front * 0.55
    img = img * (1 - top[..., None]) + red * top[..., None]
    # borde iluminado
    tb = (top * 255).astype(np.uint8)
    rim = cv2.morphologyEx(tb, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)[..., None] / 255
    img = img + rim * np.array([1.0, 0.55, 0.5], np.float32) * 0.55
    # brillo exterior (glow) que late
    pulse = 0.75 + 0.25 * math.sin(t * 5.0)
    glow = cv2.GaussianBlur(tb, (0, 0), 28).astype(np.float32)[..., None] / 255
    g = (0.85 * (1 - lin(t, 3.8, 4.6)) + 0.42) * pulse
    img = img + glow * (1 - top[..., None]) * RED_F * g
    return img

# ------------------------------------------------------------------ vectores sobre el mapa
def dashed_border(ctx, cam, t, layer):
    p = eio(lin(t, 3.35, 4.35))
    if p <= 0: return
    pts = to_screen_arr(cam, ctx.border)
    seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1] * p
    dash, gap = 18.0, 12.0; period = dash + gap
    off = (t * 40) % period
    pieces = []
    for i in range(len(pts) - 1):
        a0, a1 = cum[i], min(cum[i + 1], total)
        if a0 >= total: break
        s = a0
        while s < a1:
            ph = (s + off) % period
            if ph < dash:
                e = min(a1, s + (dash - ph))
                f0 = (s - cum[i]) / max(seg[i], 1e-6); f1 = (e - cum[i]) / max(seg[i], 1e-6)
                pieces.append((pts[i] + (pts[i + 1] - pts[i]) * f0, pts[i] + (pts[i + 1] - pts[i]) * f1))
            else:
                e = min(a1, s + (period - ph))
            s = e + 1e-6
    for a, b in pieces:
        cv2.line(layer, tuple(np.round(a * 4).astype(int)), tuple(np.round(b * 4).astype(int)), (255, 255, 255, 255), 4, cv2.LINE_AA, 2)

def bezier(p0, p1, p2, n=160):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2

def route_pts(cam):
    a = np.array(to_screen(cam, *ROUTE_FROM)); b = np.array(to_screen(cam, *CDMX))
    mid = (a + b) / 2; d = b - a; nrm = np.array([d[1], -d[0]]) / (np.hypot(*d) + 1e-9)
    ctrl = mid - nrm * np.hypot(*d) * 0.42
    return bezier(a, ctrl, b)

def draw_route(cam, t, layer, glow):
    p = lin(t, 3.85, 4.75)
    if p <= 0: return
    pts = route_pts(cam); n = len(pts)
    head = eio(p)
    k = max(2, int(head * (n - 1)) + 1)
    sub = np.round(pts[:k] * 4).astype(np.int32)
    cv2.polylines(layer, [sub], False, (*RED, 255), 10, cv2.LINE_AA, 2)
    cv2.polylines(glow, [sub], False, (255, 90, 80, 255), 24, cv2.LINE_AA, 2)
    # cometas: el primero dibuja la ruta, luego viajan en bucle
    comets = []
    if p < 1: comets.append(head)
    for start in (4.85, 5.65, 6.45):
        q = lin(t, start, start + 0.85)
        if 0 < q < 1: comets.append(eio(q))
    for c in comets:
        hi = c * (n - 1); i = int(hi)
        tail0 = max(0, i - 28)
        for j in range(tail0, i):
            a = (j - tail0) / max(1, i - tail0)
            col = (255, int(120 + 135 * a), int(110 + 145 * a), int(255 * a))
            cv2.line(layer, tuple(np.round(pts[j] * 4).astype(int)), tuple(np.round(pts[j + 1] * 4).astype(int)), col, int(3 + 7 * a), cv2.LINE_AA, 2)
        hp = pts[min(i, n - 1)]
        cv2.circle(glow, tuple(np.round(hp * 4).astype(int)), 4 * 26, (255, 120, 100, 255), -1, cv2.LINE_AA, 2)
        cv2.circle(layer, tuple(np.round(hp * 4).astype(int)), 4 * 9, (255, 255, 255, 255), -1, cv2.LINE_AA, 2)

def pulse_dot(layer, glow, xy, t, t0, label, draw, side=1):
    if t < t0: return
    x, y = xy; a = eback(lin(t, t0, t0 + 0.35))
    for k in range(3):
        ph = ((t - t0) * 1.25 - k / 3) % 1.0
        if t - t0 < k / 3 / 1.25: continue
        r = 10 + ph * 58; al = int(220 * (1 - ph) ** 1.5)
        cv2.circle(layer, (int(x * 4), int(y * 4)), int(r * 4), (*RED, al), 3, cv2.LINE_AA, 2)
    cv2.circle(glow, (int(x * 4), int(y * 4)), int(30 * a * 4), (255, 70, 60, 255), -1, cv2.LINE_AA, 2)
    cv2.circle(layer, (int(x * 4), int(y * 4)), int(12 * a * 4), (255, 255, 255, 255), -1, cv2.LINE_AA, 2)
    cv2.circle(layer, (int(x * 4), int(y * 4)), int(8.5 * a * 4), (*RED, 255), -1, cv2.LINE_AA, 2)
    if label:
        al = lin(t, t0 + 0.1, t0 + 0.4)
        f = font(F_XBOLD, 27)
        tw = draw.textlength(label, font=f)
        tx = x + 22 if side > 0 else x - 22 - tw
        ty = y - 17 + (1 - eout(al)) * 10
        draw.text((tx + 2, ty + 3), label, font=f, fill=(0, 0, 0, int(200 * al)))
        draw.text((tx, ty), label, font=f, fill=(255, 255, 255, int(255 * al)))

def pin_label(img_rgba, anchor, text, t, t0, txt_col=(18, 22, 28), scale_out=1.0):
    if t < t0: return
    a = lin(t, t0, t0 + 0.45)
    s = eback(a) * scale_out
    if s <= 0.02: return
    f = font(F_BLACK, 34)
    d0 = ImageDraw.Draw(img_rgba)
    tw = d0.textlength(text, font=f)
    bw, bh = int(tw + 44), 64
    pin = Image.new("RGBA", (bw + 40, bh + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(pin)
    ox = 20
    d.rounded_rectangle((ox + 3, 8, ox + bw + 3, 8 + bh), 12, fill=(0, 0, 0, 110))
    d.rounded_rectangle((ox, 4, ox + bw, 4 + bh), 12, fill=(255, 255, 255, 255))
    cx = ox + bw / 2
    d.polygon([(cx - 13, 4 + bh - 1), (cx + 13, 4 + bh - 1), (cx, 4 + bh + 18)], fill=(255, 255, 255, 255))
    d.text((ox + 22, 4 + bh / 2), text, font=f, fill=txt_col, anchor="lm")
    d.ellipse((cx - 8, 4 + bh + 26, cx + 8, 4 + bh + 42), fill=(255, 255, 255, 255))
    pw, ph = pin.size
    pin = pin.resize((max(1, int(pw * s)), max(1, int(ph * s))), Image.BICUBIC)
    # punta (circulo) sobre el ancla
    ax, ay = anchor
    px = int(ax - pin.size[0] / 2); py = int(ay - (4 + bh + 34) * s)
    px = min(px, 900 - pin.size[0])   # respetar margen derecho
    if a < 1:
        alpha = pin.getchannel("A").point(lambda v: int(v * min(1, a * 3)))
        pin.putalpha(alpha)
    img_rgba.alpha_composite(pin, (max(0, px), max(0, py)))

# ------------------------------------------------------------------ titulo fijo
def make_title():
    im = Image.new("RGBA", (W, 360), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0 = 84, 150
    f1 = font(F_BLACK, 52); f2 = font(F_SEMI, 25)
    d.text((x0 + 2, y0 + 3), "EL DINERO QUE CRUZA", font=f1, fill=(0, 0, 0, 160))
    d.text((x0 + 2, y0 + 61), "LA FRONTERA", font=f1, fill=(0, 0, 0, 160))
    d.text((x0, y0), "EL DINERO QUE CRUZA", font=f1, fill=(255, 255, 255, 255))
    d.text((x0, y0 + 58), "LA FRONTERA", font=f1, fill=(255, 255, 255, 255))
    sub = "I N V E S T I G A C I Ó N   G L O B A L"
    d.text((x0 + 2, y0 + 129), sub, font=f2, fill=(0, 0, 0, 160))
    d.text((x0, y0 + 127), sub, font=f2, fill=(158, 164, 170, 255))
    return im

def draw_title(frame, t):
    a = eout(lin(t, 0.0, 0.55))
    d = ImageDraw.Draw(frame)
    bh = 162 * a
    d.rectangle((58, 152, 64, 152 + bh), fill=(*RED, 255))
    if a > 0:
        wv = int(W * eout(lin(t, 0.1, 0.65)))
        if wv > 0:
            frame.alpha_composite(ctx_title_crop(wv), (0, 0))

_title = None
def ctx_title_crop(wv):
    im = _title.crop((0, 0, wv, _title.size[1]))
    return im

# ------------------------------------------------------------------ subtitulos
def word_times():
    out = []
    for txt, t0, t1 in SUBS:
        words = txt.split()
        wts = [len(w.strip(",.")) + 2.5 + (3 if w[-1] in ",." else 0) for w in words]
        tot = sum(wts); acc = t0
        ws = []
        for w, k in zip(words, wts):
            dur = (t1 - t0) * k / tot
            ws.append([w, acc, acc + dur]); acc += dur
        # trozos de hasta 3 palabras / 820 px, cortando tras puntuacion
        f = font(F_BLACK, 74)
        chunks, cur = [], []
        for w in ws:
            test = " ".join(x[0] for x in cur + [w]).upper()
            if cur and (f.getlength(test) > 800 or len(cur) >= 3):
                chunks.append(cur); cur = []
            cur.append(w)
            if w[0][-1] in ",.": chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        out.append((t0, t1, chunks))
    return out
WORDS = word_times()

def draw_subs(frame, t):
    for t0, t1, chunks in WORDS:
        for ci, ch in enumerate(chunks):
            c0 = ch[0][1]; c1 = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else (t1 + 0.25 if t1 < 9 else 10.1)
            if not (c0 - 0.02 <= t < c1): continue
            f = font(F_BLACK, 74)
            words = [w[0].upper() for w in ch]
            sp = f.getlength(" ")
            widths = [f.getlength(w) for w in words]
            total = sum(widths) + sp * (len(words) - 1)
            x = SAFE_CX - total / 2
            ent = eout(lin(t, c0, c0 + 0.12))
            fade = 1 - lin(t, c1 - 0.08, c1) if ci + 1 >= len(chunks) else 1
            layer = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            for (w, ws, we), txt, wd in zip(ch, words, widths):
                cur = ws <= t < we or (t >= we and (w is ch[-1][0] and t < c1))
                active = ws <= t < we
                col = RED if active else (255, 255, 255)
                if active:
                    pop = 1 + 0.10 * (1 - eout(lin(t, ws, ws + 0.12)))
                    fs = int(74 * pop)
                    ff = font(F_BLACK, fs)
                    dy = (fs - 74) / 2
                    d.text((x - (ff.getlength(txt) - wd) / 2, 120 - dy), txt, font=ff, fill=(*col, 255),
                           anchor="lm", stroke_width=7, stroke_fill=(0, 0, 0, 255))
                else:
                    said = t >= we
                    d.text((x, 120), txt, font=f, fill=(*col, 255 if said else 235), anchor="lm",
                           stroke_width=7, stroke_fill=(0, 0, 0, 255))
                x += wd + sp
            sh = layer.getchannel("A").filter(ImageFilter.GaussianBlur(10))
            shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * 0.6)))
            comp = Image.alpha_composite(shadow, layer)
            if ent < 1 or fade < 1:
                comp.putalpha(comp.getchannel("A").point(lambda v: int(v * ent * fade)))
            frame.alpha_composite(comp, (0, int(SUB_Y - 120 + (1 - ent) * 14)))

# ------------------------------------------------------------------ tarjeta de cifra
def card_image(t):
    cw, ch = 840, 460
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 22, fill=(6, 8, 10, 196), outline=(255, 255, 255, 225), width=3)
    d.rectangle((44, 46, 52, 82), fill=(*RED, 255))
    d.text((66, 64), "DATO CLAVE  ·  BANXICO", font=font(F_BOLD, 26), fill=(190, 194, 198, 255), anchor="lm")
    p = eout(lin(t, 6.35, 7.6))
    v = int(round(64700 * p / 10) * 10) if p < 1 else 64700
    txt = f"${v:,}"
    pop = 1 + 0.12 * (1 - eout(lin(t, 7.6, 7.85))) * (t >= 7.6)
    f = font(F_BLACK, int(150 * pop))
    d.text((44, 190), txt, font=f, fill=(*RED, 255), anchor="lm")
    d.text((50, 304), "MILLONES", font=font(F_BLACK, 70), fill=(*RED, 255), anchor="lm")
    a = lin(t, 7.65, 7.95)
    if a > 0:
        d.text((50, 400 + (1 - eout(a)) * 12), "REMESAS A MÉXICO EN 2024", font=font(F_XBOLD, 42),
               fill=(255, 255, 255, int(255 * a)), anchor="lm")
    return im

def persp_place(src, center, scale, yaw, pitch, roll=0.0, f=1700.0):
    """Proyecta una imagen RGBA plana en 3D; devuelve capa RGBA de tamano completo."""
    w, h = src.size
    pts = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]], np.float64) * scale
    cy_, sy_ = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch); cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    P = pts @ (Ry @ Rx @ Rz).T
    z = P[:, 2] + f
    dst = np.stack([P[:, 0] * f / z + center[0], P[:, 1] * f / z + center[1]], 1).astype(np.float32)
    srcp = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    Mx = cv2.getPerspectiveTransform(srcp, dst)
    arr = np.array(src)
    # premultiplicar para bordes limpios
    out = cv2.warpPerspective(arr, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out

def glitch(arr, t, seed, strength):
    if strength <= 0: return arr
    rng = np.random.default_rng(seed)
    out = arr.copy()
    for _ in range(int(6 + 10 * strength)):
        y0 = rng.integers(0, H - 10); hh = rng.integers(6, 60)
        dx = int(rng.integers(-60, 60) * strength)
        out[y0:y0 + hh] = np.roll(arr[y0:y0 + hh], dx, axis=1)
    sh = int(14 * strength)
    res = out.copy()
    res[..., 0] = np.roll(out[..., 0], sh, axis=1)
    res[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    res[..., 3] = np.maximum(np.maximum(np.roll(out[..., 3], sh, axis=1), np.roll(out[..., 3], -sh, axis=1)), out[..., 3])
    return res

def card_layer(t):
    if t < 6.0: return None
    a = lin(t, 6.0, 6.75)
    s = 0.62 + 0.38 * spring(a, f=1.6, d=4.2)
    zoom = 1 + 0.045 * lin(t, 7.0, 10.0)
    shake = 0
    if 7.6 <= t < 8.0:
        k = (t - 7.6) / 0.4; shake = math.sin(k * 40) * 12 * (1 - k)
    yaw = math.radians(-13 + 4 * (1 - spring(a, 1.2, 4)) + 2.0 * lin(t, 7, 10))
    pitch = math.radians(9)
    lay = persp_place(card_image(t), (480 + shake, 790), s * zoom, yaw, pitch, math.radians(-1.5))
    g = (1 - lin(t, 6.0, 6.33)) + (0.6 if 7.6 <= t < 7.67 else 0)
    if g > 0:
        lay = glitch(lay, t, int(t * 1000), g)
    flick = 1.0 if t > 6.25 else (0.35 + 0.65 * ((int(t * 60) % 3) != 0))
    if flick < 1: lay[..., 3] = (lay[..., 3] * flick).astype(np.uint8)
    return lay

# ------------------------------------------------------------------ recorte de periodico
def clip_image(t):
    pw, ph = 700, 330
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fold = 62
    paper = (244, 241, 233, 255)
    d.polygon([(0, 0), (pw - fold, 0), (pw, fold), (pw, ph), (0, ph)], fill=paper)
    # textura de papel
    rng = np.random.default_rng(3)
    arr = np.array(im).astype(np.int16)
    n = rng.normal(0, 5, (ph, pw))
    for c in range(3): arr[..., c] = np.clip(arr[..., c] + n, 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), "RGBA"); d = ImageDraw.Draw(im)
    # esquina doblada
    d.polygon([(pw - fold, 0), (pw - fold, fold), (pw, fold)], fill=(208, 202, 190, 255))
    d.line([(pw - fold, 0), (pw - fold, fold), (pw, fold)], fill=(170, 164, 150, 255), width=2)
    x = 40
    d.rectangle((x, 38, x + 12, 50), fill=(*RED, 255))
    d.text((x + 22, 44), "BANCO DE MÉXICO (BANXICO)", font=font(F_BLACK, 25), fill=(28, 28, 30, 255), anchor="lm")
    d.line([(x, 72), (pw - fold - 20, 72)], fill=(40, 40, 40, 255), width=2)
    head = "Remesas alcanzan récord en 2024"
    fs = 46
    while font(F_SERIF_B, fs).getlength(head) > pw - 2 * x: fs -= 1
    d.text((x, 118), head, font=font(F_SERIF_B, fs), fill=(15, 15, 15, 255), anchor="lm")
    fb = font(F_SERIF, 30)
    l1 = "En 2024 ingresaron al país"
    d.text((x, 180), l1, font=fb, fill=(45, 45, 45, 255), anchor="lm")
    hl = "64,745 millones de dólares"
    fh = font(F_SERIF_B, 32)
    hw = fh.getlength(hl)
    a = eio(lin(t, 8.75, 9.3))
    if a > 0:
        hlay = Image.new("RGBA", im.size, (0, 0, 0, 0)); hd = ImageDraw.Draw(hlay)
        hd.rounded_rectangle((x - 6, 207, x - 6 + (hw + 14) * a, 251), 4, fill=(255, 221, 0, 200))
        im = Image.alpha_composite(im, hlay); d = ImageDraw.Draw(im)
    d.text((x, 230), hl, font=fh, fill=(15, 15, 15, 255), anchor="lm")
    d.text((x + hw + 8, 230), "por remesas.", font=fb, fill=(45, 45, 45, 255), anchor="lm")
    for i, ww in enumerate((560, 470)):
        d.rounded_rectangle((x, 272 + i * 22, x + ww, 280 + i * 22), 4, fill=(200, 197, 190, 255))
    return im

def clip_layer(t):
    if t < 7.85: return None
    a = lin(t, 7.85, 8.6)
    e = eback(a, 1.4)
    ang = math.radians(-5 + (1 - eout(a)) * 330)
    s = 0.18 + 0.82 * e
    zoom = 1 + 0.05 * lin(t, 8.0, 10.0)
    cx = 470 + (1 - eout(a)) * 330; cy = 1185 + (1 - eout(a)) * 260
    yaw = math.radians(8 * (1 - eout(a)) + 5); pitch = math.radians(-6)
    return persp_place(clip_image(t), (cx, cy), s * zoom, yaw, pitch, ang)

def shadow_from(lay, off=(10, 18), blur=18, op=0.55):
    a = lay[..., 3].astype(np.float32) / 255
    a = np.roll(np.roll(a, off[1], 0), off[0], 1)
    return cv2.GaussianBlur(a, (0, 0), blur) * op

def over(img, lay):
    a = lay[..., 3:4].astype(np.float32) / 255
    return img * (1 - a) + lay[..., :3].astype(np.float32) / 255 * a

# ------------------------------------------------------------------ cuadro final
def render_frame(ctx, fi):
    t = fi / FPS
    cam = CAMERA(t)
    img = render_map(ctx, t)
    img = paint_mexico(ctx, img, t, cam)
    # capas vectoriales (supersampling por shift de cv2)
    layer = np.zeros((H, W, 4), np.uint8); glow = np.zeros((H, W, 4), np.uint8)
    dashed_border(ctx, cam, t, layer)
    draw_route(cam, t, layer, glow)
    over_pil = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dp = ImageDraw.Draw(over_pil)
    pulse_dot(layer, glow, to_screen(cam, *CDMX), t, 4.72, "CIUDAD DE MÉXICO", dp, side=1)
    pulse_dot(layer, glow, to_screen(cam, *GDL), t, 5.12, "GUADALAJARA", dp, side=-1)
    if glow.any():
        g = cv2.GaussianBlur(glow, (0, 0), 14).astype(np.float32) / 255
        img = img + g[..., :3] * g[..., 3:4] * 0.9
    lb = cv2.GaussianBlur(layer[..., 3], (0, 0), 6).astype(np.float32)[..., None] / 255
    img = img * (1 - 0.0 * lb)
    img = over(img, layer)
    # etiquetas pin
    out_s = 1 - lin(t, 6.0, 6.3)
    pin_label(over_pil, to_screen(cam, *US_ANCHOR), "ESTADOS UNIDOS", t, 1.3, scale_out=out_s)
    pin_label(over_pil, to_screen(cam, *MX_ANCHOR), "MÉXICO", t, 3.55, txt_col=(190, 28, 28), scale_out=out_s)
    img = over(img, np.array(over_pil))
    # escena 3: oscurecer mapa para la tarjeta
    dim = 1 - 0.5 * eout(lin(t, 5.95, 6.5))
    img = img * dim
    # flash del golpe grave
    if 7.6 <= t < 7.85:
        img = img + (1 - (t - 7.6) / 0.25) * 0.18 * RED_F
    # tarjeta + recorte
    cl = card_layer(t)
    if cl is not None:
        img = img * (1 - shadow_from(cl)[..., None]); img = over(img, cl)
    pl = clip_layer(t)
    if pl is not None:
        img = img * (1 - shadow_from(pl, (14, 22), 16, 0.6)[..., None]); img = over(img, pl)
    # acabado: degradados para legibilidad, vineta, grano
    img = img * ctx.grad * ctx.vign
    img = np.clip(img * 255 + ctx.grain[fi % 6][..., None], 0, 255).astype(np.uint8)
    frame = Image.fromarray(img, "RGB").convert("RGBA")
    draw_title(frame, t)
    draw_subs(frame, t)
    return frame.convert("RGB")

if __name__ == "__main__":
    tex, geo, out = sys.argv[1:4]
    a = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    b = int(sys.argv[5]) if len(sys.argv) > 5 else NF
    step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    os.makedirs(out, exist_ok=True)
    ctx = Ctx(tex, geo); _title = ctx.title
    for fi in range(a, b, step):
        render_frame(ctx, fi).save(f"{out}/f{fi:04d}.png", compress_level=1)
        print(fi, flush=True)
