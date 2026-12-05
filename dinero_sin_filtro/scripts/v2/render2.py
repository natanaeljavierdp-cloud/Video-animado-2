import math, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter
import render as R
from render import (W, H, FPS, GREEN, RED, WHITE, GRAY, BLACK, DARK, F, col, prog, ease, eout, back, lerp, clamp,
                    tcenter, packet, screen, silhouette, copy_icon, point_on, polyline_partial, arrow_head, stamp_img,
                    new_layers, ARC_R, ARC_L, SL, SR_, PERSON)

# ------------------------------------------------ word fixes (new narration)
FIX2 = {"mando": "manda", "¿Quiénes": "¿Tiene", "responde,": "responde:", "Ojo,": "Ojo:", "sí,": "sí:",
        "DINERO": "Dinero", "SIN": "Sin", "FILTRO": "Filtro.", "Claude": "Claude...", "pedir": "pedir...",
        "diferencia.": "diferencia:", "trabajo": "trabajo,", "mensajero": "mensajero,", "segundo": "segundo,",
        "entiendes": "entiendes...", "porque": "Porque"}
for w in R.WORDS:
    if w[0] in FIX2: w[0] = FIX2[w[0]]
    if w[0] == "mensaje" and abs(w[1] - 41.2) < 0.05: w[0] = "mensaje..."
R.CHUNKS = R.build_chunks()
R.CLOSE_WORDS = [w for w in R.WORDS if w[1] >= 50.6]

# ------------------------------------------------ helpers
def warp(t, anchors):
    for (n0, o0), (n1, o1) in zip(anchors, anchors[1:]):
        if t <= n1 or (n1, o1) == anchors[-1]:
            u = (t - n0) / (n1 - n0)
            return o0 + (o1 - o0) * u
    return anchors[-1][1]

def unwarp(o, anchors):
    for (n0, o0), (n1, o1) in zip(anchors, anchors[1:]):
        if o <= o1 or (n1, o1) == anchors[-1]:
            return n0 + (n1 - n0) * (o - o0) / (o1 - o0)

A3 = [(10.04, 1.8), (12.8, 2.25), (13.64, 3.3), (14.9, 4.6), (16.88, 6.4)]
A4 = [(16.88, 6.44), (18.44, 7.95), (20.5, 10.02), (21.12, 10.75)]
A5 = [(21.12, 11.02), (23.54, 13.5), (25.14, 15.3), (25.6, 15.76)]
A6 = [(25.55, 15.96), (29.8, 20.76), (30.9, 21.62)]
A8 = [(37.92, 36.88), (43.08, 42.3), (43.76, 43.1)]
A9 = [(43.76, 43.12), (46.78, 46.26), (47.18, 46.94), (48.18, 47.7), (49.04, 48.56), (50.38, 49.92), (50.76, 50.3)]

# ------------------------------------------------ copy/paste scenes
def trips_s1():
    ev = [(2.45, 0.9, +1), (4.45, 0.8, -1)]
    tt, dur, dr = 5.3, 0.45, +1
    while tt < 7.08:
        ev.append((tt, dur, dr)); tt += dur * 1.02; dur = max(0.09, dur * 0.74); dr = -dr
    return ev
TR1 = trips_s1()

def counter_s1(t):
    if t < 2.38: return 0
    if t < 3.38: return 1
    if t < 4.72: return 2
    return int(3 + 44 * prog(t, 4.72, 7.0) ** 1.7)

def trips_s7():
    ev = []; tt, dr = 31.9, +1
    while tt < 37.92:
        dur = 0.55 if tt < 34.9 else 0.42
        ev.append((tt, dur, dr)); tt += dur + 0.05; dr = -dr
    return ev
TR7 = trips_s7()

def jump(times, tnow):
    j = 0
    for s in times:
        if 0 <= tnow - s < 0.35: j = max(j, math.sin(math.pi * (tnow - s) / 0.35))
    return j

def draw_trips(d, gd, trips, tf, label_r="COPIA", label_l="RESPUESTA", plabel=None):
    for (s, du, dr) in trips:
        if s <= tf < s + du:
            q = ease((tf - s) / du)
            pts = ARC_R if dr > 0 else ARC_L
            pt = point_on(pts, q)
            sc = 0.8 if du > 0.4 else 0.62
            for k in range(1, 6):
                p2 = point_on(pts, max(0, q - k * 0.03))
                d.ellipse((p2[0] - 9, p2[1] - 9, p2[0] + 9, p2[1] + 9), fill=col(GREEN, 180 - k * 30))
            packet(d, pt[0], pt[1], sc, plabel or (label_r if dr > 0 else label_l), glow=gd)
            return pt
    return None

def person_layer(c, g, glow_k=0.0, scale=1.0, alpha=255):
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
    fill = tuple(int(lerp(a, b, glow_k)) for a, b in zip((4, 6, 5), (24, 120, 66)))
    silhouette(pd, PERSON[0], PERSON[1], 1.0, alpha=255, fill=fill)
    rim = pl.getchannel("A").filter(ImageFilter.MaxFilter(9 if glow_k < 0.5 else 17))
    rimimg = Image.new("RGBA", (W, H), col(GREEN, 0)); rimimg.putalpha(ImageChops.subtract(rim, pl.getchannel("A")))
    if scale != 1.0:
        sc = scale
        m = (1 / sc, 0, PERSON[0] - PERSON[0] / sc, 0, 1 / sc, PERSON[1] - PERSON[1] / sc)
        pl = pl.transform((W, H), Image.AFFINE, m, Image.BILINEAR); rimimg = rimimg.transform((W, H), Image.AFFINE, m, Image.BILINEAR)
    if alpha < 255:
        pl.putalpha(ImageChops.multiply(pl.getchannel("A"), Image.new("L", (W, H), alpha)))
        rimimg.putalpha(ImageChops.multiply(rimimg.getchannel("A"), Image.new("L", (W, H), alpha)))
    g.alpha_composite(rimimg); c.alpha_composite(rimimg)
    if glow_k > 0:
        gp = pl.copy(); gp.putalpha(ImageChops.multiply(gp.getchannel("A"), Image.new("L", (W, H), int(200 * glow_k))))
        g.alpha_composite(gp)
    c.alpha_composite(pl)

def s1_draw(t, tf, glow_k=0.0, dim=1.0):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    screen(d, gd, SL[0], SL[1], "ChatGPT", 1.0 + 0.6 * glow_k)
    screen(d, gd, SR_[0], SR_[1], "Claude", 1.0 + 0.6 * glow_k)
    person_layer(c, g, glow_k)
    # request arrow (le pides algo a ChatGPT)
    ua = ease(prog(tf, 0.35, 1.1))
    if ua > 0 and tf < 2.4:
        pts = [(PERSON[0] - 60, PERSON[1] - 200), (SL[0] + 60, SL[1] + 200)]
        polyline_partial(d, pts, col(GREEN), 10, ua); polyline_partial(gd, pts, col(GREEN), 14, ua)
        if ua >= 1: arrow_head(d, pts[0], pts[1], GREEN)
    if tf >= 2.3: d.line(ARC_R, fill=col(GREEN, 90), width=4)
    draw_trips(d, gd, TR1, tf)
    copy_t = [2.38] + [s for (s, du, dr) in TR1[1:]]
    paste_t = [3.38] + [s + du for (s, du, dr) in TR1[1:]]
    ca = eout(prog(tf, 2.3, 2.55)); pa = eout(prog(tf, 3.3, 3.55))
    if ca > 0: copy_icon(d, 300, 1180 - 60 * jump(copy_t, tf), 0.9 * back(prog(tf, 2.3, 2.6)), "COPIAR", "copy", int(255 * ca))
    if pa > 0: copy_icon(d, 780, 1180 - 60 * jump(paste_t, tf), 0.9 * back(prog(tf, 3.3, 3.6)), "PEGAR", "paste", int(255 * pa))
    # counter
    n = counter_s1(tf)
    if tf >= 2.3:
        a = int(255 * eout(prog(tf, 2.3, 2.5)))
        lab = "COPIAR Y PEGAR: "
        f1 = F("mono", 46); f2 = F("mono", 72)
        tw = f1.getlength(lab) + f2.getlength("47")
        x0 = W / 2 - tw / 2
        d.text((x0, 520), lab, font=f1, fill=col(GRAY, a), anchor="ls")
        bump = 1 + 0.15 * (1 - prog(tf, 6.95, 7.2)) * (n >= 47)
        d.text((x0 + f1.getlength(lab), 524), str(n), font=F("mono", int(72 * bump)), fill=col(GREEN, a), anchor="ls")
        gd.text((x0 + f1.getlength(lab), 524), str(n), font=F("mono", int(72 * bump)), fill=col(GREEN, a), anchor="ls")
    return c, g, d, gd

def s1(t):
    c, g, d, gd = s1_draw(t, t)
    return c, g, (6 * math.sin(t * 0.9), -10 * t, 1.0 + 0.012 * t)

def s2(t):
    gk = ease(prog(t, 7.3, 8.6))
    c, g, d, gd = s1_draw(t, 7.08, glow_k=gk)
    if t >= 9.32:
        p = back(prog(t, 9.32, 9.55))
        f = F("mono", int(330 * (0.6 + 0.4 * p) * (1 + 0.2 * (1 - prog(t, 9.32, 9.7)))))
        tcenter(d, (540, 1130), "API", f, col(GREEN), stroke=6, sfill=(0, 0, 0, 255))
        tcenter(gd, (540, 1130), "API", f, col(GREEN))
    if t >= 9.6:
        sc = lerp(2.6, 1.0, eout(prog(t, 9.6, 9.75)))
        st = stamp_img("TÚ", sc)
        c.alpha_composite(st, (int(540 - st.width / 2), int(1560 - st.height / 2)))
        g.alpha_composite(st, (int(540 - st.width / 2), int(1560 - st.height / 2)))
    T0 = 7.08
    k = math.exp(-(t - 7.08) * 6); sh = 22 * k * math.sin((t - 7.08) * 70)
    if t >= 9.32: k2 = math.exp(-(t - 9.32) * 6); sh += 16 * k2 * math.sin((t - 9.32) * 80)
    if t >= 9.6: k3 = math.exp(-(t - 9.6) * 7); sh += 12 * k3 * math.sin((t - 9.6) * 75)
    drift = max(0, t - 7.6) * 8
    return c, g, (6 * math.sin(T0 * 0.9) + sh, -10 * T0 + sh * 0.5, 1.0 + 0.012 * T0 + 0.012 * drift / 8)

def s7(t):
    c, g = new_layers(); d = ImageDraw.Draw(c); gd = ImageDraw.Draw(g)
    T = t - 30.9
    work = t >= 34.9
    dots = "." * (1 + int((t - 34.9) * 3) % 3) if work else ""
    gk = 1.0 + (0.6 + 0.4 * math.sin(t * 8)) * (1 if work else 0)
    screen(d, gd, SL[0], SL[1], "ChatGPT", gk, sub=("TRABAJANDO" + dots) if work else "")
    screen(d, gd, SR_[0], SR_[1], "Claude", gk, sub=("TRABAJANDO" + dots) if work else "")
    m = ease(prog(t, 31.0, 31.7))
    if m < 1:
        person_layer(c, g, 0.0, scale=1 - 0.7 * m, alpha=int(255 * (1 - m)))
    d.line(ARC_R, fill=col(GREEN, 90), width=4)
    pt = None
    if t < 31.9:
        if m > 0:
            sc = 0.4 + 0.5 * back(prog(t, 31.1, 31.7))
            packet(d, PERSON[0], PERSON[1] - 60 - 100 * ease(prog(t, 31.5, 31.9)), sc, "TÚ", glow=gd)
    else:
        draw_trips(d, gd, TR7, t, plabel="TÚ")
    copy_t = [s for (s, du, dr) in TR7]
    paste_t = [s + du for (s, du, dr) in TR7]
    copy_icon(d, 300, 1180 - 60 * jump(copy_t, t), 0.9, "COPIAR", "copy", int(255 * eout(prog(t, 30.95, 31.3))))
    copy_icon(d, 780, 1180 - 60 * jump(paste_t, t), 0.9, "PEGAR", "paste", int(255 * eout(prog(t, 30.95, 31.3))))
    if t >= 31.82:
        p = back(prog(t, 31.82, 32.05))
        f = F("black", int(150 * (0.5 + 0.5 * p) * (1 + 0.3 * (1 - prog(t, 31.82, 32.2)))))
        s1_, s2_ = "TÚ = ", "LA API"
        tw = f.getlength(s1_ + s2_); x0 = W / 2 - tw / 2
        d.text((x0, 1700), s1_, font=f, fill=col(WHITE), anchor="ls", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        d.text((x0 + f.getlength(s1_), 1700), s2_, font=f, fill=col(GREEN), anchor="ls", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        gd.text((x0 + f.getlength(s1_), 1700), s2_, font=f, fill=col(GREEN), anchor="ls")
    cam = (6 * math.sin(T * 0.9), -9 * T, 1.0 + 0.01 * T)
    if t >= 31.82:
        k = math.exp(-(t - 31.82) * 6); cam = (cam[0] + 14 * k * math.sin((t - 31.82) * 80), cam[1], cam[2])
    return c, g, cam

# ------------------------------------------------ warped reuse of the bank scenes
def s3(t):
    c, g, cam = R.s2(warp(t, A3))
    a = 1 - prog(t, 12.55, 12.85)
    if t < 12.85:
        d = ImageDraw.Draw(c)
        a1 = int(255 * eout(prog(t, 10.1, 10.4)) * a)
        tcenter(d, (540, 560), "¿QUÉ ES UNA API?", F("black", 88), col(BLACK, a1))
        a2 = int(255 * eout(prog(t, 11.5, 11.8)) * a)
        tcenter(d, (540, 660), "MÍRALO CON TU DINERO", F("mono", 46), col(GREEN, a2))
    return c, g, cam

def s4(t): return R.s3(warp(t, A4))
def s5(t): return R.s4(warp(t, A5))
def s6(t): return R.s5(warp(t, A6))
def s8(t): return R.s8(warp(t, A8))
def s9(t): return R.s9(warp(t, A9))

R.SC = [(0.0, 7.08, "dark"), (7.08, 10.04, "dark"), (10.04, 16.88, "bone"), (16.88, 21.12, "bone"),
        (21.12, 25.55, "dark"), (25.55, 30.9, "bone"), (30.9, 37.92, "dark"), (37.92, 43.76, "dark"),
        (43.76, 50.76, "bone"), (50.76, R.MAIN, "dark")]
R.WIPES = [10.04, 16.88, 21.12, 25.55, 30.9, 37.92, 43.76, 50.76]
R.SCENES = [s1, s2, s3, s4, s5, s6, s7, s8, s9, R.s10]
R.FLASHES = ((7.08, 0.9), (9.32, 0.5), (9.6, 0.3), (25.14, 0.35), (29.8, 0.3), (31.82, 0.4), (43.08, 0.45))
R.FREEZE = 7.08

if __name__ == "__main__":
    DIR = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1] == "still":
        os.makedirs(os.path.join(DIR, "stills"), exist_ok=True)
        for tt in sys.argv[2:]:
            Image.fromarray(R.frame(int(round(float(tt) * FPS)))).save(os.path.join(DIR, "stills", f"s_{float(tt):05.2f}.png"))
    else:
        a, b, outp = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(R.frame(fi).tobytes())
        p.stdin.close(); p.wait()
