import os, sys, json, math, time, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
from subs import SUBS
REN = os.environ.get("REN", os.path.dirname(os.path.abspath(__file__)) + "/render")
FONT = "/usr/share/fonts/truetype/montserrat/Montserrat-Black.ttf"
FONTB = "/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf"
_fc = {}
def font(sz, f=FONT):
    k = (sz, f)
    if k not in _fc: _fc[k] = ImageFont.truetype(f, sz)
    return _fc[k]
def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
YEL = hx("FFD23F"); CYA = hx("35D6F5"); WHITE = (255, 255, 255); RED = hx("FF4D4D"); GREEN = hx("3DDC84")

# ---------- fondo ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W/2) / (W*0.62))**2 + ((yy - H*0.52) / (H*0.55))**2)
k = np.clip(r, 0, 1)[..., None]**1.4
BG = (np.array(hx("1E2A3D"), np.float32) * (1-k) + np.array(hx("0F1724"), np.float32) * k)
# luz suave detrás
r2 = np.sqrt(((xx - W/2) / 520)**2 + ((yy - H*0.56) / 640)**2)
BACKL = (np.exp(-r2**2*1.6)[..., None] * np.array([40, 58, 84], np.float32))
VIGN = (1 - 0.25*np.clip(r-0.6, 0, 1)**1.5)[..., None]

# ---------- utilidades ----------
class Cam:
    def __init__(s, meta):
        s.M = np.array(meta["M"], np.float64); s.A = meta["A"]
    def proj(s, p):
        v = s.M @ np.array([p[0], p[1], p[2], 1.0])
        if v[3] < 0.05: return None
        return ((v[0]/v[3]*0.5+0.5)*W, (1-(v[1]/v[3]*0.5+0.5))*H, v[3])
    def a(s, name): return s.A[name]
    def pa(s, name): return s.proj(s.A[name])

def shot_of(t):
    for i, s in enumerate(SHOTS):
        if s[1] <= t < s[2]: return i
    return len(SHOTS)-1

_meta = {}
def meta(shot):
    if shot not in _meta: _meta[shot] = json.load(open(f"{REN}/{shot}/meta.json"))
    return _meta[shot]

# ---------- cuadrícula técnica ----------
FLOORZ = {"lab": -0.25, "barrio": -0.3, "stage": -0.45}
def draw_grid(cam, setn):
    cx, cy, _ = SET_CENTER[setn]; z = FLOORZ[setn]
    lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    R = 16
    for axis in (0, 1):
        for i in range(-R, R+1):
            prev = None
            for j in np.linspace(-R, R, 33):
                p = (cx+i, cy+j, z) if axis == 0 else (cx+j, cy+i, z)
                q = cam.proj(p)
                dist = math.hypot(i, j)
                a = max(0.0, 1 - dist/R)
                if q and prev and q[2] > 0.3 and prev[0][2] > 0.3:
                    d.line([prev[0][:2], q[:2]], fill=int(255*min(a, prev[1])), width=2)
                prev = (q, a) if q else None
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(lay, np.float32)[..., None]/255.0

# ---------- energía ----------
def polyline(cam, names):
    pts = [np.array(cam.a(n)) for n in names]
    seg = [np.linalg.norm(pts[i+1]-pts[i]) for i in range(len(pts)-1)]
    L = sum(seg); return pts, seg, L
def path_point(pts, seg, L, s):
    d = s*L
    for i, l in enumerate(seg):
        if d <= l or i == len(seg)-1:
            u = 0 if l == 0 else min(d/l, 1); return pts[i]*(1-u)+pts[i+1]*u
        d -= l

# (sets, anchors, tipo, t_in, t_stop, t_out, velocidad(unidades/s), espaciado)
FLOWS = [
 ("lab", ["pole_top", "wire_mid", "wire_low", "inv_in", "relay"], "ac", 10.3, T_POLE_OFF, T_POLE_OFF+0.7, 1.1, 0.42),
 ("lab", ["pole_top", "wire_mid", "wire_low", "inv_in", "relay"], "ac", 65.9, 99, 71.6, 1.1, 0.42),
 ("lab", ["relay", "inv_out", "outlet"], "ac", 14.3, T_POLE_OFF, T_POLE_OFF+0.7, 1.1, 0.42),
 ("lab", ["relay", "inv_out", "outlet"], "ac", 66.95, 99, 71.6, 1.1, 0.42),
 ("lab", ["relay", "charger"], "ac", 16.4, T_POLE_OFF, T_POLE_OFF+0.7, 0.9, 0.3),
 ("lab", ["relay", "charger"], "ac", 67.1, 99, 71.6, 0.9, 0.3),
 ("lab", ["charger", "inv_out", "battop0"], "dc", 17.1, T_POLE_OFF, T_POLE_OFF+0.7, 1.4, 0.32),
 ("lab", ["charger", "inv_out", "battop1"], "dc", 17.25, T_POLE_OFF, T_POLE_OFF+0.7, 1.4, 0.32),
 ("lab", ["charger", "inv_out", "battop0"], "dc", 67.5, 99, 71.6, 1.4, 0.32),
 ("lab", ["charger", "inv_out", "battop1"], "dc", 67.6, 99, 71.6, 1.4, 0.32),
 ("lab", ["battop0", "board"], "dc", 28.9, 99, 64.95, 1.3, 0.3),
 ("lab", ["battop1", "board"], "dc", 29.0, 99, 64.95, 1.3, 0.3),
 ("lab", ["board", "xfmr_in"], "ac", 29.2, 99, 64.95, 0.8, 0.22),
 ("lab", ["xfmr_out", "inv_out", "outlet"], "ac", 29.4, 99, 64.95, 1.1, 0.4),
 ("lab", ["outlet", "tv"], "ac", 15.6, 99, 71.6, 0.9, 0.35),
 ("lab", ["outlet", "lamp"], "ac", 15.7, 99, 71.6, 0.9, 0.35),
]
for i in range(5):
    FLOWS.append(("stage", ["bigbat_side", "item_%s" % ["bombillo","abanico","tele","router","aire"][i]], "dc",
                  ITEMS_T[i]+0.35, 99, 99, 1.6 if i < 4 else 3.2, 0.34 if i < 4 else 0.2))

def draw_flows(cam, setn, t, d, glowd):
    for (sn, names, kind, tin, tstop, tout, v, sp) in FLOWS:
        if sn != setn or t < tin or t > tout: continue
        try: pts, seg, L = polyline(cam, names)
        except KeyError: continue
        prog = ease_out(lin(t, tin, tin+0.7))  # la línea se dibuja sola
        fade = 1 - lin(t, tstop+0.25, tout) if tout > tstop else 1
        if t > tout-0.35 and tout < 99 and tout <= tstop: fade = 1-lin(t, tout-0.35, tout)
        tm = min(t, tstop)
        colr = CYA if kind == "ac" else YEL
        # línea guía tenue
        line = []
        for s in np.linspace(0, prog, 40):
            q = cam.proj(path_point(pts, seg, L, s))
            if q: line.append(q[:2])
        if len(line) > 1:
            d.line(line, fill=colr+(int(70*fade),), width=4)
            glowd.line(line, fill=colr+(int(60*fade),), width=6)
        n = int(L/sp)+1
        for i in range(n):
            base = (i*sp + v*(tm-tin))
            if kind == "ac": base += 0.22*math.sin(2*math.pi*1.6*tm + i*0.9)  # va y viene
            s = (base % L)/L
            if s > prog: continue
            q = cam.proj(path_point(pts, seg, L, s))
            if not q: continue
            rr = max(7, min(17, 60/q[2]))
            a = int(255*fade)
            x, y = q[0], q[1]
            glowd.ellipse([x-rr*1.8, y-rr*1.8, x+rr*1.8, y+rr*1.8], fill=colr+(int(a*0.9),))
            d.ellipse([x-rr, y-rr, x+rr, y+rr], fill=colr+(a,))
            d.ellipse([x-rr*0.5, y-rr*0.5, x+rr*0.5, y+rr*0.5], fill=(255, 255, 240, a))

def glow_at(glowd, q, rad, colr, a=200):
    if not q: return
    rr = rad/max(q[2], 0.5)*6
    rr = max(10, min(rr, 160))
    glowd.ellipse([q[0]-rr, q[1]-rr, q[0]+rr, q[1]+rr], fill=colr+(int(a),))

# ---------- texto ----------
def parse_kw(text):
    out = []; on = False
    for i, part in enumerate(text.split("*")):
        if part: out.append((part, i % 2 == 1))
    return out
def text_img(text, size, base=WHITE, kw=YEL, stroke=None, f=FONT):
    fn = font(size, f); stroke = stroke or max(4, size//9)
    segs = parse_kw(text)
    wsum = sum(fn.getlength(s) for s, _ in segs)
    asc, desc = fn.getmetrics()
    im = Image.new("RGBA", (int(wsum+stroke*2+8), asc+desc+stroke*2+8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = stroke+4
    for s, k_ in segs:
        d.text((x, stroke+4), s, font=fn, fill=(kw if k_ else base)+(255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += fn.getlength(s)
    return im
_tc = {}
def text_cached(text, size, base=WHITE, kw=YEL):
    k = (text, size, base, kw)
    if k not in _tc: _tc[k] = text_img(text, size, base, kw)
    return _tc[k]
def paste_center(canvas, im, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale-1) > 0.01:
        im = im.resize((max(1, int(im.width*scale)), max(1, int(im.height*scale))), Image.BICUBIC)
    if alpha < 0.99:
        a = im.getchannel("A").point(lambda v: int(v*alpha)); im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx-im.width/2), int(cy-im.height/2)))

# etiquetas: (shot o set, anchor, texto, t_in, t_out, dx, dy, tamaño, color base, color kw)
LABELS = [
 ("lab", "cover", "TAPA", 8.0, 9.95, 230, -40, 46),
 ("lab", "cables", "CABLES", 8.4, 9.95, -170, -150, 42),
 ("lab", "fan", "VENTILADOR", 8.5, 9.95, 150, -150, 42),
 ("lab", "relay", "*RELÉ* (INTERRUPTOR)", 8.6, 9.95, 0, -210, 42),
 ("lab", "charger", "CARGADOR", 8.75, 9.95, -120, 190, 42),
 ("lab", "board", "TRANSISTORES", 8.85, 9.95, 0, 230, 42),
 ("lab", "xfmr", "TRANSFORMADOR", 8.95, 9.95, 120, 180, 42),
 ("lab", "pole_top", "CORRIENTE DE LA *CALLE*", 10.9, 13.0, 230, -150, 44, WHITE, CYA),
 ("lab", "outlet", "A TU *CASA*", 15.0, 16.9, -60, -230, 52, WHITE, CYA),
 ("lab", "charger", "*CARGADOR*", 16.6, 18.2, -60, 200, 46),
 ("lab", "battop0", "CORRIENTE *DIRECTA*", 18.3, 20.4, 0, -260, 48),
 ("lab", "pole_lamp", "SIN *LUZ*", 25.3, 26.3, 160, -60, 52, WHITE, RED),
 ("lab", "relay", "*RELÉ*", 26.4, 30.9, -220, -260, 56),
 ("lab", "tv", "¡SIGUE *ENCENDIDA*!", 31.4, 33.3, 0, -330, 50, WHITE, GREEN),
 ("lab", "board", "*TRANSISTORES*", 42.3, 45.4, 0, -330, 56),
 ("lab", "xfmr", "*TRANSFORMADOR*", 49.3, 52.4, 0, -380, 56),
 ("lab", "relay", "*RELÉ*", 66.5, 67.9, -220, -240, 56),
]
BIG = [  # etiquetas grandes 12 V / 120 V
 ("lab", "battop0", "12 V", "DIRECTA", YEL, 35.3, 40.8, 270, 640),
 ("lab", "tv", "120 V", "ALTERNA", CYA, 38.5, 40.8, 810, 640),
]
def draw_label(ov, cam, anchor, text, tin, tout, dx, dy, size, base=WHITE, kw=YEL, t=0):
    if t < tin or t > tout+0.3: return
    q = cam.pa(anchor)
    if not q: return
    a_out = 1-lin(t, tout, tout+0.3)
    lp = ease_out(lin(t, tin, tin+0.25))
    sp = back_out(lin(t, tin+0.12, tin+0.45))
    tx = min(max(q[0]+dx, 140), W-140); ty = min(max(q[1]+dy, 470), H-160)
    d = ImageDraw.Draw(ov)
    ex, ey = q[0]+(tx-q[0])*lp, q[1]+(ty-q[1])*lp
    al = int(255*a_out)
    d.line([(q[0], q[1]), (ex, ey)], fill=(0, 0, 0, al), width=7)
    d.line([(q[0], q[1]), (ex, ey)], fill=(255, 255, 255, al), width=3)
    d.ellipse([q[0]-8, q[1]-8, q[0]+8, q[1]+8], fill=(255, 255, 255, al), outline=(0, 0, 0, al), width=3)
    im = text_cached(text, size, base, kw)
    oy = -im.height/2+6 if dy < 0 else im.height/2-6
    tx = min(max(tx, im.width/2+20), W-im.width/2-20)
    paste_center(ov, im, tx, ty+oy, sp, a_out)

def draw_big(ov, cam, anchor, big, word, colr, tin, tout, dx, dy, t):
    if t < tin or t > tout+0.3: return None
    q = cam.pa(anchor)
    if not q: return None
    a_out = 1-lin(t, tout, tout+0.3)
    sp = back_out(lin(t, tin, tin+0.4))
    x, y = dx, dy
    # conteo del número
    num = int(big.split()[0]); shown = int(round(num*ease_out(lin(t, tin, tin+0.6))))
    i1 = text_img(f"{shown} V", 120, base=colr); i2 = text_cached(word, 64, base=colr)
    paste_center(ov, i1, x, y-50, sp, a_out); paste_center(ov, i2, x, y+55, sp, a_out)
    return (x, y)

def check_icon(size, colr=GREEN, mark="check"):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([3, 3, size-3, size-3], fill=(0, 0, 0, 255))
    d.ellipse([9, 9, size-9, size-9], fill=colr+(255,))
    if mark == "check":
        d.line([(size*0.28, size*0.52), (size*0.44, size*0.68), (size*0.73, size*0.34)], fill=(255, 255, 255, 255), width=int(size*0.11), joint="curve")
    else:
        d.line([(size*0.5, size*0.25), (size*0.5, size*0.75)], fill=(255, 255, 255, 255), width=int(size*0.11))
        d.polygon([(size*0.3, size*0.55), (size*0.7, size*0.55), (size*0.5, size*0.8)], fill=(255, 255, 255, 255))
    return im
CHECK = check_icon(110); DOWN = check_icon(110, RED, "down")

def stopwatch(ov, t, t0, cx, cy):
    a = ease_out(lin(t, t0, t0+0.3))*(1-lin(t, 30.8, 31.1))
    if a <= 0: return
    s = back_out(lin(t, t0, t0+0.35))
    im = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([160, 8, 200, 40], 8, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=5)
    d.ellipse([30, 40, 330, 340], fill=(0, 0, 0, 255)); d.ellipse([42, 52, 318, 328], fill=(255, 255, 255, 255))
    d.ellipse([60, 70, 300, 310], fill=hx("1B2433")+(255,))
    ang = -math.pi/2 + 2*math.pi*ease_out(lin(t, t0+0.1, t0+1.0))
    d.pieslice([60, 70, 300, 310], -90, math.degrees(ang), fill=YEL+(255,))
    d.line([(180, 190), (180+110*math.cos(ang), 190+110*math.sin(ang))], fill=(255, 255, 255, 255), width=8)
    d.ellipse([170, 180, 190, 200], fill=(255, 255, 255, 255))
    paste_center(ov, im, cx, cy-120, s, a)
    val = 0.01*ease_out(lin(t, t0+0.1, t0+1.0))
    paste_center(ov, text_img(f"{val:.2f} s", 110, base=YEL), cx, cy+150, s, a)

def wave_panel(ov, glowd, t, t0, t1):
    if t < t0 or t > t1+0.25: return
    a = ease_out(lin(t, t0, t0+0.3))*(1-lin(t, t1, t1+0.25))
    x0, y0, x1, y1 = 70, 1330, 1010, 1740
    yo = (1-back_out(lin(t, t0, t0+0.45)))*120
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([x0, y0+yo, x1, y1+yo], 34, fill=(10, 16, 28, int(215*a)), outline=(255, 255, 255, int(200*a)), width=4)
    m = ease_io(lin(t, t0+0.6, t0+2.0))  # morfología: recta -> onda
    draw = lin(t, t0+0.1, t0+0.7)
    pts = []; cy = (y0+y1)/2+yo+20; n = 160
    for i in range(n+1):
        u = i/n
        if u > draw: break
        x = x0+60+u*(x1-x0-120)
        ph = 2*math.pi*(u*3.0) - t*6
        yv = cy-55*(1-m) - m*110*math.sin(ph)
        pts.append((x, yv))
    colr = tuple(int(YEL[k]*(1-m)+CYA[k]*m) for k in range(3))
    if len(pts) > 1:
        d.line(pts, fill=(0, 0, 0, int(255*a)), width=16, joint="curve")
        d.line(pts, fill=colr+(int(255*a),), width=9, joint="curve")
        glowd.line(pts, fill=colr+(int(220*a),), width=22)
    d.line([(x0+60, cy), (x1-60, cy)], fill=(255, 255, 255, int(70*a)), width=2)
    lab = "*DIRECTA*" if m < 0.5 else "*ALTERNA*"
    paste_center(ov, text_img(lab, 52, kw=colr), (x0+x1)/2, y0+yo+48, 1, a)

def counter_v(ov, t, t0, t1, cx, cy):
    if t < t0-0.3 or t > t1+0.3: return
    a = ease_out(lin(t, t0-0.3, t0))*(1-lin(t, t1, t1+0.3))
    m = ease_io(lin(t, t0+0.25, t0+1.3))
    v = int(round(12+108*m))
    colr = tuple(int(YEL[k]*(1-m)+CYA[k]*m) for k in range(3))
    s = 1+0.08*math.sin(lin(t, t0+1.3, t0+1.6)*math.pi)
    paste_center(ov, text_img(f"{v} V", 150, base=colr), cx, cy, s, a)
    paste_center(ov, text_cached("*12 V* → *120 V*" if False else "SUBE EL VOLTAJE", 44), cx, cy+120, 1, a)

def percent(ov, t, lvl, t0, t1, cx, cy, size=120, th=(0.5, 0.25)):
    if t < t0 or t > t1+0.3: return
    cx = min(max(cx, 200), W-200)
    a = ease_out(lin(t, t0, t0+0.3))*(1-lin(t, t1, t1+0.3))
    colr = YEL if lvl > th[0] else (hx("FF8C42") if lvl > th[1] else RED)
    paste_center(ov, text_img(f"{int(round(lvl*100))}%", size, base=colr), cx, cy, back_out(lin(t, t0, t0+0.35)), a)

def pop_ring(ov, q, t, t0, colr=WHITE):
    if not q or t < t0 or t > t0+0.45: return
    u = lin(t, t0, t0+0.45); rr = 30+140*ease_out(u)
    d = ImageDraw.Draw(ov)
    d.ellipse([q[0]-rr, q[1]-rr, q[0]+rr, q[1]+rr], outline=colr+(int(255*(1-u)),), width=int(10*(1-u))+2)

# ---------- composición de una toma ----------
def compose_shot(si, f):
    name, t0, t1, setn = SHOTS[si]
    t = f/FPS
    m = meta(name).get(str(f))
    fn = f"{REN}/{name}/{f:05d}.png"
    if m is None or not os.path.exists(fn): return None
    cam = Cam(m)
    img = BG.copy()
    img += BACKL*(0.85+0.15*math.sin(t*1.3))
    g = draw_grid(cam, setn)
    img = img*(1-g*0.30) + np.array([120, 160, 210], np.float32)*g*0.30
    rgba = np.asarray(Image.open(fn), np.float32)
    rgb = rgba[..., :3]; al = rgba[..., 3:4]/255.0
    # realce de color (saturación y brillo)
    lum = rgb.mean(axis=2, keepdims=True)
    rgb = np.clip(lum+(rgb-lum)*1.32, 0, 255)*1.06
    # contorno negro fino desde el pase de IDs
    idim = np.asarray(Image.open(fn.replace(".png", "_id.png")), np.int32)
    key = idim[..., :3].copy(); key[idim[..., 3] < 128] = -400
    e = np.zeros((H, W), bool)
    dx = np.abs(key[:, 1:]-key[:, :-1]).sum(-1) > 24; e[:, 1:] |= dx; e[:, :-1] |= dx
    dy = np.abs(key[1:, :]-key[:-1, :]).sum(-1) > 24; e[1:, :] |= dy; e[:-1, :] |= dy
    img = img*(1-al)+np.clip(rgb, 0, 255)*al
    em = e[..., None].astype(np.float32)
    em = np.asarray(Image.fromarray((em[..., 0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None]/255.0
    img = img*(1-np.clip(em*1.6, 0, 0.92))
    # capas 2D
    fx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(fx)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    A = cam.A
    if setn == "barrio":
        for hi in range(8):
            off = HOUSE_OFF0+HOUSE_DT*hi; on = HOUSE_ON0+HOUSE_ON_DT*hi
            if t < off or t >= on:
                for k_ in range(2): glow_at(gd, cam.pa("win%d_%d" % (hi, k_)), 4, hx("FFD27A"), 150)
        for si_ in range(4):
            off = HOUSE_OFF0+HOUSE_DT*(8+si_)*0.5+0.3; on = HOUSE_ON0+0.05*si_
            if t < off or t >= on: glow_at(gd, cam.pa("sl%d" % si_), 5, hx("FFD27A"), 170)
        glow_at(gd, cam.pa("hero_win"), 9, hx("FFD27A"), 170)
    if setn == "lab":
        if pole_on(t): glow_at(gd, cam.pa("pole_lamp"), 6, hx("FFE08A"), 210)
        pulse = 1+0.6*math.exp(-((t-52.6)/0.5)**2)
        glow_at(gd, cam.pa("lamp"), 7*pulse, hx("FFD27A"), min(255, 170*pulse))
        glow_at(gd, cam.pa("tv"), 8*pulse, hx("7FD3FF"), min(255, 110*pulse))
        if TRANSISTOR_ON[0] <= t <= TRANSISTOR_ON[1]:
            for i in range(6):
                if (f+i) % 2 == 0: glow_at(gd, cam.pa("tr%d" % i), 1.3, hx("FFF2A0"), 255)
        for (ta, tb) in ((26.3, 30.9), (66.3, 67.9)):
            if ta <= t <= tb:
                a = 120+80*math.sin(t*9)
                glow_at(gd, cam.pa("relay"), 5.5, YEL, a*lin(t, ta, ta+0.3))
    draw_flows(cam, setn, t, d, gd)
    # etiquetas
    for L in LABELS:
        if L[0] != setn: continue
        base = L[8] if len(L) > 8 else WHITE; kw = L[9] if len(L) > 9 else YEL
        draw_label(ov, cam, L[1], L[2], L[3], L[4], L[5], L[6], L[7], base, kw, t)
    posb = []
    for B in BIG:
        if B[0] != setn: continue
        p = draw_big(ov, cam, B[1], B[2], B[3], B[4], B[5], B[6], B[7], B[8], t)
        if p: posb.append(p)
    if len(posb) == 2 and t > 39.7:
        a = ease_out(lin(t, 39.7, 40.0))
        paste_center(ov, text_img("≠", 140), (posb[0][0]+posb[1][0])/2, (posb[0][1]+posb[1][1])/2, back_out(lin(t, 39.7, 40.1)), a)
    if name == "s04_bateria":
        lv = lab_battery(t); percent(ov, t, lv, 20.6, 23.95, W/2, 1560, 150, (0.3, 0.15))
        paste_center(ov, text_cached("CARGA", 52), W/2, 1690, back_out(lin(t, 20.7, 21.1)), ease_out(lin(t, 20.6, 20.9)))
    if name == "s06_rele": stopwatch(ov, t, 29.35, W/2, 1430)
    if name == "s07_tele":
        q = cam.pa("tv")
        if q and t > 31.6: paste_center(ov, CHECK, q[0]+250, q[1]-120, back_out(lin(t, 31.6, 32.0)), 1)
    if name == "s09_placa": wave_panel(ov, gd, t, 45.6, 48.8)
    if name == "s10_trafo": counter_v(ov, t, 50.4, 52.3, W/2, 1500)
    if name == "s11_luces":
        q = cam.pa("lamp")
        if q and t > 52.9: paste_center(ov, CHECK, q[0]-40, q[1]-170, back_out(lin(t, 52.9, 53.3)), 1-lin(t, 54.7, 55.0))
    if name == "s12_limite":
        for i, nm in enumerate(["bombillo", "abanico", "tele", "router"]):
            q = cam.pa("item_"+nm); tc = ITEMS_T[i]+0.4
            if q and t > tc: paste_center(ov, CHECK, q[0], q[1]-30, back_out(lin(t, tc, tc+0.35))*0.8, 1)
        q = cam.pa("item_aire")
        if q and t > 63.0: paste_center(ov, DOWN, q[0], q[1]-20, back_out(lin(t, 63.0, 63.35))*0.8, 1)
        qb = cam.pa("bigbat")
        if qb: percent(ov, t, stage_battery(t), 55.3, 64.95, qb[0], max(qb[1]-120, 520), 110)
    if name == "s13_vuelve":
        q = cam.pa("battop0")
        if q: percent(ov, t, lab_battery(t), 67.9, 69.6, q[0]+60, max(q[1]-200, 520), 110, (0.3, 0.15))
    if name == "s14_rearma":
        for nm in REARM_ORDER:
            anc = {"cover": "cover", "cables": "cables", "fan": "fan", "xfmr": "xfmr", "board": "board", "charger": "charger", "relay": "relay"}[nm]
            pop_ring(ov, cam.pa(anc), t, rearm_land(nm), YEL)
    # glow (después del render, en 2D)
    small = gl.resize((W//4, H//4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9))
    gw = np.asarray(small.resize((W, H), Image.BILINEAR), np.float32)
    small2 = gl.resize((W//2, H//2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    gw2 = np.asarray(small2.resize((W, H), Image.BILINEAR), np.float32)
    img += gw[..., :3]*(gw[..., 3:4]/255.0)*1.4 + gw2[..., :3]*(gw2[..., 3:4]/255.0)*0.8
    fxa = np.asarray(fx, np.float32); fa = fxa[..., 3:4]/255.0
    img = img*(1-fa)+fxa[..., :3]*fa
    img = np.clip(img*VIGN, 0, 255)
    o = np.asarray(ov, np.float32); oa = o[..., 3:4]/255.0
    img = img*(1-oa)+o[..., :3]*oa
    return img

# ---------- transiciones ----------
def zoom_img(img, s, cx=W/2, cy=H/2):
    im = Image.fromarray(img.astype(np.uint8))
    nw, nh = int(W*s), int(H*s)
    im2 = im.resize((nw, nh), Image.BILINEAR)
    out = Image.new("RGB", (W, H), hx("0F1724"))
    out.paste(im2, (int(cx-nw/2+0*(1)), int(cy-nh/2)))
    return np.asarray(out, np.float32)
def blur_dir(img, amt):
    if amt < 1: return img
    k = int(amt)
    acc = np.zeros_like(img)
    for i in range(-2, 3): acc += np.roll(img, i*k//2, axis=1)
    return acc/5
TRANS_KIND = ["zoom", "orbit", "zoom", "whip", "zoom", "whip", "orbit", "zoom", "zoom", "whip", "orbit", "whip", "zoom", "zoom"]

def frame(f):
    t = f/FPS
    si = shot_of(t)
    # ¿estamos cerca de una frontera?
    for b in range(len(SHOTS)-1):
        tb = SHOTS[b][2]
        if tb-HANDLE <= t < tb+HANDLE:
            k = ease_io((t-(tb-HANDLE))/(2*HANDLE))
            A = compose_shot(b, f); B = compose_shot(b+1, f)
            if A is None: return B
            if B is None: return A
            kind = TRANS_KIND[b]
            if kind == "zoom":
                A2 = zoom_img(A, 1+0.45*k); B2 = zoom_img(B, 1.25-0.25*k)
                return A2*(1-k)+B2*k
            if kind == "whip":
                sh = int(W*0.5*k); A2 = np.roll(A, -sh, axis=1); B2 = np.roll(B, int(W*0.5*(1-k)), axis=1)
                bl = 60*math.sin(math.pi*k)
                return blur_dir(A2, bl)*(1-k)+blur_dir(B2, bl)*k
            # orbit: barrido suave con pequeño zoom
            A2 = zoom_img(A, 1+0.15*k); B2 = zoom_img(B, 1.1-0.1*k)
            bl = 30*math.sin(math.pi*k)
            return blur_dir(A2, bl)*(1-k)+blur_dir(B2, bl)*k
    return compose_shot(si, f)

def subtitle_layer(t):
    cur = None
    for (a, b, txt) in SUBS:
        if a <= t < b: cur = (a, b, txt)
    if not cur: return None
    a, b, txt = cur
    im = text_cached(txt, 86)
    if im.width > W-60:
        words = txt.split(" "); h = len(words)//2+len(words) % 2
        im1 = text_cached(" ".join(words[:h]), 86); im2 = text_cached(" ".join(words[h:]), 86)
        im = Image.new("RGBA", (max(im1.width, im2.width), im1.height+im2.height-30), (0, 0, 0, 0))
        im.alpha_composite(im1, ((im.width-im1.width)//2, 0)); im.alpha_composite(im2, ((im.width-im2.width)//2, im1.height-30))
        if im.width > W-40: im = im.resize((W-40, int(im.height*(W-40)/im.width)), Image.BICUBIC)
    s = back_out(lin(t, a, a+0.18), 2.2)*0.15+0.85
    dyy = 24*(1-ease_out(lin(t, a, a+0.18)))
    return im, s, dyy

def finalize(img, t):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    st = subtitle_layer(t)
    if st:
        im, s, dyy = st
        paste_center(ov, im, W/2, 300+dyy, s, min(1, lin(t, 0, 0.001)+1))
    o = np.asarray(ov, np.float32); oa = o[..., 3:4]/255.0
    img = img*(1-oa)+o[..., :3]*oa
    fade = 1-ease_io(lin(t, VOICE_END-0.05, END-0.05))
    fade *= ease_out(lin(t, 0, 0.25))
    return np.clip(img*fade, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "frames":
        out = sys.argv[2]; os.makedirs(out, exist_ok=True)
        for tt in sys.argv[3:]:
            f = int(round(float(tt)*FPS)); t0 = time.time()
            im = frame(f)
            if im is None: print("missing", tt); continue
            Image.fromarray(finalize(im, f/FPS)).save(f"{out}/c_{float(tt):06.2f}.jpg", quality=88)
            print("comp", tt, "%.2fs" % (time.time()-t0), flush=True)
    elif mode == "video":
        outp = sys.argv[2]
        fa = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        fb = int(sys.argv[4]) if len(sys.argv) > 4 else int(math.ceil(END*FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
        t0 = time.time()
        last = None
        for f in range(fa, fb):
            im = frame(f)
            if im is None: im = last
            last = im
            p.stdin.write(finalize(im, f/FPS).tobytes())
            if f % 48 == 0: print("f", f, "%.1fs" % (time.time()-t0), flush=True)
        p.stdin.close(); p.wait()
