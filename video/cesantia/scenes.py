from gfx import *
from blocks import *
import gfx
CIR = skia.Path(); CIR.addCircle(CX, CY, RR - 22)
def zoom(t, a, b, z0=1., z1=1.05, py=0):
    p = clamp((t - a) / (b - a)); return lerp(z0, z1, p), 10 * math.sin((t - a) * .7), 7 * math.sin((t - a) * .9 + 1) + py
class cam:
    def __init__(s, c, t, a, b, z0=1., z1=1.05, hits=()):
        z, x, y = zoom(t, a, b, z0, z1); sx, sy = shake(t, hits); s.x = xf(c, CX + x + sx, CY + y + sy, z); s.c = c
    def __enter__(s): s.x.__enter__(); s.c.translate(-CX, -CY)
    def __exit__(s, *_): s.x.__exit__()

# ---------- 1. GANCHO ----------
WORD, WS = "CESANTÍA", 190
_pts = None
def letters():
    global _pts
    if _pts: return _pts
    k = 790 / tw(WORD, "P9", WS); sz = WS * k; x = 540 - 395; out = []
    for i, ch in enumerate(WORD):
        w = tw(ch, "P9", sz); W_ = int(w + 40); H_ = int(sz * 1.6)
        s = skia.Surface(W_, H_); cc = s.getCanvas(); cc.clear(0); cc.drawString(ch, 20, sz * 1.2, font("P9", sz), P(WHITE))
        m = s.toarray()[..., 3] > 128; yy, xx = np.nonzero(m); r = np.random.default_rng(i); j = r.choice(len(yy), 420)
        out.append((ch, x, w, xx[j] - 20 + x, yy[j] - sz * 1.2, r.normal(0, 1, 420), r.normal(0, 1, 420), r.random(420))); x += w
    _pts = (sz, out); return _pts
F0, F1, F2 = T["cogelo"], T["cogelo"] + .24, T["cogelo"] + .42
def s1(c, t):
    sz, L = letters(); by = CY + sz * .36; ts = min(t, F0); frozen = F0 <= t < F2
    with cam(c, t, 0, 3.4, 1.0, 1.07, ((F0, 26), (F2, 12))):
        if t < F2:
            col = SILVER if frozen else WHITE; conv = eio(prog(t, F1, F2 - F1))
            for i, (ch, x, w, px, py, vx, vy, rr_) in enumerate(L):
                e = .28 + i * .17; p = prog(ts, e, .30)
                if p < 1:
                    c.save(); c.clipRect(skia.Rect.MakeLTRB(x + (w + 24) * p - 12 if p > 0 else x - 40, 0, x + w + 40, 1920), skia.ClipOp.kIntersect, True)
                    text(c, ch, x, by + 3*math.sin(t*3 + i), "P9", sz, WHITE, align="l", shadow=.8); c.restore()
                    if p > 0: c.drawLine(x + w*p, by - sz*.85, x + w*p, by + sz*.12, P(GOLD, .9, stroke=5, blur=4))
                age = ts - (e + .30 * (px - x) / max(w, 1)); ok = age > 0; ag = np.where(ok, age, 0)
                X = px + (60 + 90*vx) * ag * (1 - conv) + 14*np.sin(ag*4 + rr_*6)*(1-conv); Y = by + py + (-70 + 110*vy) * ag * (1 - conv) + 60*ag*ag*(1-conv)
                al = np.clip(1.15 - ag * .55, .25, 1)
                for lo, hi, a in ((.25, .6, .5), (.6, 1.01, .95)):
                    s = ok & (al >= lo) & (al < hi)
                    if s.any():
                        q = P(GOLD if conv > .1 else col, a, stroke=5 if not conv else 6, cap=True)
                        c.drawPoints(skia.Canvas.PointMode.kPoints_PointMode, [skia.Point(float(a_), float(b_)) for a_, b_ in zip(X[s], Y[s])], q)
            if frozen and t < F1: c.drawRect(R(-100, -100, 1300, 2200), P(0xFF9FC0EA, .10))
        else:
            p = prog(t, F2, .28); s = lerp(1.22, 1, eo5(p)); k = 1 + .012 * math.sin((t - F2) * 3)
            with xf(c, 540, CY, s * k):
                g = P(GOLD, .55 * (1 - .4*math.sin(t*4)**2), blur=26); c.drawString(WORD, -395, sz*.36, font("P9", sz), g)
                text(c, WORD, 0, sz*.36, "P9", sz, shader="gold", shadow=.7)
                sw = prog(t, F2 + .15, .8)
                if 0 < sw < 1:
                    c.saveLayer(); text(c, WORD, 0, sz*.36, "P9", sz, WHITE); q = P(shader=grad(-640 + 1200*sw, 0, -440 + 1200*sw, 60, [rgb(0xFFFFFF, 0), rgb(0xFFFFFF, .95), rgb(0xFFFFFF, 0)]))
                    q.setBlendMode(skia.BlendMode.kDstIn); c.drawRect(R(-700, -300, 1400, 600), q); c.restore()
            lw = eo(prog(t, F2 + .1, .5)) * 380
            for yy in (CY - 150, CY + 150): c.drawLine(540 - lw, yy, 540 + lw, yy, P(shader=grad(540-lw, 0, 541+lw, 0, [rgb(GOLD, 0), GOLD, rgb(GOLD, 0)]), stroke=4))
            c.drawRect(R(-100, -100, 1300, 2200), P(0xFFFFF3C4, .55 * (1 - prog(t, F2, .22))))
        shock(c, t, F0, CX, CY, 120, 560, .5, SILVER); shock(c, t, F2, CX, CY, 200, 700, .7)

# ---------- 2. ESCRITORIO DEL CONGRESO ----------
def hall(c, t):
    c.save(); c.clipPath(CIR, skia.ClipOp.kIntersect, True)
    c.drawRect(R(80, 560, 920, 920), P(shader=grad(0, 580, 0, 1300, [0xFF1E4577, 0xFF0D2443])))
    pa = skia.Path(); pa.addArc(R(250, 640, 580, 460), 180, 180); pa.close(); c.drawPath(pa, P(0xFF2A5590, .8)); c.drawPath(pa, P(SILVER, .5, stroke=4))
    for k in range(9): a = math.pi * k / 8; c.drawLine(540, 870, 540 - 290*math.cos(a), 870 - 230*math.sin(a), P(SILVER, .16, stroke=3))
    c.drawRect(R(120, 868, 840, 26), P(shader=grad(0, 868, 0, 894, [0xFFB9C3D0, 0xFF5E7594]))); off = 8 * math.sin(t * .5)
    for i in range(7):
        x = 158 + i * 127 + off
        c.drawRect(R(x - 34, 894, 68, 22), P(0xFF7F93AE)); c.drawRect(R(x - 25, 916, 50, 320), P(shader=grad(x-25, 0, x+25, 0, [0xFF3A5A85, 0xFFA8B8CC, 0xFF6880A2, 0xFF27446C])))
        for j in (-9, 3): c.drawLine(x + j, 916, x + j, 1236, P(0xFF1B355B, .5, stroke=2.5))
    for k in range(2): 
        x = 340 + 300*k + 40*math.sin(t*.6 + k); pa = skia.Path(); pa.moveTo(x, 560); pa.lineTo(x + 60, 560); pa.lineTo(x + 230, 1300); pa.lineTo(x - 60, 1300); pa.close(); c.drawPath(pa, P(WHITE, .07, blur=16))
    pa = skia.Path(); pa.moveTo(170, 1130); pa.lineTo(910, 1130); pa.lineTo(1040, 1265); pa.lineTo(40, 1265); pa.close()
    c.drawPath(pa, P(shader=grad(0, 1130, 0, 1265, [0xFF1B2F4C, 0xFF2D4A75]))); c.drawRect(R(40, 1265, 1000, 14), P(shader=grad(0, 1265, 0, 1279, GOLDS, POS)))
    c.drawRect(R(40, 1279, 1000, 260), P(shader=grad(0, 1279, 0, 1460, [0xFF142A49, 0xFF081528])))
    c.restore()
def nameplate(c, y=1322):
    plate(c, 540, y, 330, 58, edge="gold", r=6); text(c, "CONGRESO", 540, y + 13, "P8", 36, shader="gold", ls=6)
def folder(c, x, y, s, rot, stamp=0., t=0):
    with xf(c, x, y, s, rot):
        w, h = 700, 440
        shadow_rr(c, -w/2, -h/2, w, h, 18, .65, 26, 24)
        rr(c, -w/2, -h/2 - 38, 260, 80, 16, P(0xFF15345C)); rr(c, -w/2, -h/2, w, h, 16, P(0xFF15345C))
        for k in (0, 1): rr(c, -w/2 + 22 + 10*k, -h/2 - 14 + 9*k, w - 50, h - 20, 4, P([0xFFD5DAE0, WHITE][k]))
        rr(c, -w/2, -h/2 + 22, w, h - 22, 16, P(shader=grad(0, -h/2, 60, h/2, [0xFF33629F, 0xFF22497D, 0xFF17365F])))
        rr(c, -w/2 + 9, -h/2 + 31, w - 18, h - 40, 11, P(shader=grad(-w/2, 0, w/2, 0, GOLDS, POS), stroke=3))
        rr(c, -290, -152, 580, 156, 8, P(0xFF00060F, .35, blur=8)); rr(c, -290, -158, 580, 156, 8, P(0xFFF7F8FA)); rr(c, -280, -148, 560, 136, 5, P(GOLD, stroke=2.5))
        text(c, "Reforma al", 0, -96, "P8", 50, NAVY); text(c, "Código de Trabajo", 0, -34, "P8", 58, NAVY)
        if stamp > 0:
            with xf(c, 20, 108, 1, -8, a=stamp): stamp_mark(c)
def stamp_mark(c, dy=0):
    q = P(shader=grad(-250, -70, 250, 70, SILVERS, POS), stroke=9); rr(c, -262, -72 + dy, 524, 144, 14, P(0xFF061226, .45)); rr(c, -262, -72 + dy, 524, 144, 14, q)
    rr(c, -247, -57 + dy, 494, 114, 8, P(SILVER, .9, stroke=3)); text(c, "PERIMIÓ", 0, 37 + dy, "M9", 102, shader="silver", ls=3, shadow=.6)
def stamper(c):
    rr(c, -270, -34, 540, 64, 12, P(0xFF00060F, .5, blur=14)); rr(c, -270, -44, 540, 62, 12, P(shader=grad(-270, 0, 270, 0, SILVERS, POS)))
    rr(c, -250, -78, 500, 38, 10, P(shader=grad(-250, 0, 250, 0, [0xFF6F7680, 0xFFE9EBEE, 0xFF7C838D])))
    rr(c, -44, -250, 88, 180, 20, P(shader=grad(-44, 0, 44, 0, [0xFF7C5F0E, 0xFFF0D877, 0xFFC9A227, 0xFF7C5F0E])))
    c.drawOval(R(-84, -340, 168, 120), P(shader=skia.GradientShader.MakeRadial(skia.Point(-20, -300), 110, [0xFFF7E7A1, 0xFFC9A227, 0xFF7C5F0E])))
FY = 965
def s2(c, t):
    a, h = T["s2"], T["perimio"]; land = a + .55
    hall(c, t)
    with cam(c, t, a, T["s3"], 1.0, 1.07, ((land, 9), (h, 24))):
        nameplate(c) if t < T["tocaba"] - .05 else None
        p = prog(t, a + .08, .47); y = lerp(420, FY, ein(p) if p < 1 else 1); fr = lerp(-16, -3, eo(p)); sq = 1 - .03*math.exp(-max(0, t-land)*12)*(t > land)
        ap = eo(prog(t, a + .08, .15)); hit = t >= h
        with xf(c, 0, 0, 1, a=ap): folder(c, 540, y, (1.12 - .12*p) * sq * (1 - .025*math.exp(-(t-h)*10) if hit else 1), fr + .8*math.sin(t*1.1), 1. if hit else 0, t)
        q = prog(t, h - .34, .34); o = prog(t, h + .10, .38)
        if 0 < q and o < 1:
            yy = lerp(-700, 0, ein(q)) if not hit else lerp(0, -850, ein(o))
            with xf(c, 566, FY + 108 + yy, lerp(1.25, 1, q), -11): stamper(c)
        debris(c, t, h, 560, FY + 110, 34, 5, 420, 480, (SILVER, WHITE)); shock(c, t, h, 560, FY + 108, 180, 560, .5, SILVER, 10)
        if hit:
            sw = ((t - h - .6) % 2.2) / .7
            if 0 < sw < 1:
                c.save(); c.clipRect(R(300, FY + 20, 520, 180)); x = lerp(200, 900, sw); c.drawLine(x + 50, FY, x - 50, FY + 220, P(WHITE, .35, stroke=40, blur=14)); c.restore()
        p = prog(t, T["tocaba"] - .08, .35)
        if p > 0:
            with xf(c, 540, lerp(1480, 1345, back(p, 1.2)), 1 + .012*math.sin((t - a)*3), a=eo(p)):
                plate(c, 0, 0, 800, 124); w1 = tw("No tocaba la ", "M8", 56); w2 = tw("cesantía", "M8", 56); x = -(w1 + w2)/2
                text(c, "No tocaba la ", x, 20, "M8", 56, WHITE, align="l"); text(c, "cesantía", x + w1, 20, "M8", 56, align="l", shader="gold")
                lw = eo(prog(t, T["tocaba"] + .35, .4)); c.drawLine(x + w1, 40, x + w1 + w2*lw, 40, P(GOLD, stroke=5, cap=True)) if lw else None

# ---------- 3. ARTÍCULO 80 ----------
def s3(c, t):
    a = T["s3"]; p = eo5(prog(t, a - .05, .6))
    with cam(c, t, a, T["s4"], .98, 1.045, ((T["b21"] + .92, 5), (T["b23"] + .92, 5))):
        with xf(c, 540, lerp(1900, CY, p), 1, lerp(9, -.8, p) + .5*math.sin(t*.8)):
            for k in (2, 1): 
                with xf(c, 10*k, 9*k, 1, 1.3*k): shadow_rr(c, -410, -430, 820, 860, 8, .35, 18, 8); rr(c, -410, -430, 820, 860, 8, P([0, 0xFFE4E8ED, 0xFFC6CDD6][k]))
            rr(c, -410, -430, 820, 860, 8, P(shader=grad(-410, -430, 410, 430, [WHITE, 0xFFF3F5F8, 0xFFE3E8EE])))
            text(c, "§", 250, 390, "P9", 560, NAVY, .045); c.drawRect(R(-410, -430, 820, 14), P(shader=grad(-410, 0, 410, 0, GOLDS, POS)))
            s = "Código de Trabajo · Artículo 80"; sz = 49; w = tw(s, "P8", sz); w0 = tw("Código de Trabajo · ", "P8", sz); hp = eio(prog(t, T["art80"] - .5, .55))
            if hp: rr(c, -w/2 + w0 - 8, -392, (w - w0 + 16)*hp, 62, 6, P(0xFFEBCB55, .75))
            text(c, s, 0, -346, "P8", sz, NAVY)
            c.drawLine(-350, -312, 350, -312, P(NAVY, .35, stroke=2))
            ig = prog(t, T["igual"] - .05, .5)
            if ig: c.drawLine(-350, -312, -350 + 700*eio(ig), -312, P(GOLD, stroke=7, cap=True))
            for lab, n, key, y in (("1 a 5 años:", 21, "b21", -278), ("Más de 5 años:", 23, "b23", 66)):
                r = eo(prog(t, T[key] - .30, .35)); pre = 1 - eo(prog(t, T[key] - .32, .25))
                if pre > 0:                                  # renglones del documento antes de que entre el dato
                    for j in range(5):
                        lw = [690, 640, 700, 600, 420][j] * eo(prog(t, a + .35 + j*.09 + (.2 if y > 0 else 0), .5)); rr(c, -350, y + 24 + j*50, max(lw, 1), 13, 6, P(NAVY, (.17 + .05*math.sin(t*3 + j)) * pre))
                if r <= 0: continue
                g = eo(prog(t, T[key] - .1, 1.0)); v = round(n * g); pop = 1 + .10*math.exp(-max(0, t - T[key] - .9)*7)*(t > T[key] + .9)
                with xf(c, -30*(1 - r), 0, 1, a=r):
                    text(c, lab, -350, y + 44, "M8", 50, 0xFF23456F, align="l")
                    with xf(c, -245, y + 140, pop): text(c, str(v), 0, 62, "M9", 176, NAVY)
                    text(c, "días de salario", -115, y + 128, "M8", 56, NAVY, align="l"); text(c, "por año", -115, y + 192, "M8", 56, 0xFF8A6A0C, align="l")
                    full = 700 * n / 23; rr(c, -350, y + 232, 700, 54, 10, P(0xFFC9D2DD)); L = full * g
                    if L > 12:
                        rr(c, -350, y + 232, L, 54, 10, P(shader=grad(0, y+232, 0, y+286, GOLDS, POS)))
                        for j in range(1, n):
                            x = -350 + 700*j/23
                            if x < -350 + L - 4: c.drawLine(x, y + 236, x, y + 282, P(NAVY, .28, stroke=2))
                        sh = ((t*.45 + (y > 0)*.4) % 1) * (full + 200) - 100; c.save(); c.clipRect(R(-350, y + 232, L, 54)); c.drawLine(-350 + sh + 20, y + 225, -350 + sh - 20, y + 290, P(WHITE, .6, stroke=26, blur=9)); c.restore()

# ---------- 4. EL TOPE ----------
PIT, BW, BY = 122, 108, 1075
def yblock(c, x, y, n, s=1., rot=0., a=1., ghost=0.):
    if a <= 0: return
    with xf(c, x, y, s, rot, a=a):
        if ghost < 1:
            with xf(c, a=1 - ghost):
                shadow_rr(c, -BW/2, -75, BW, 150, 12, .5, 12, 10); rr(c, -BW/2, -75, BW, 150, 12, P(shader=grad(-BW/2, -75, BW/2, 75, SILVERS, POS))); rr(c, -BW/2 + 6, -69, BW - 12, 138, 8, P(WHITE, .7, stroke=2))
                text(c, "AÑO", 0, -30, "M8", 25, 0xFF23456F, ls=2); text(c, str(n), 0, 45, "M9", 74 if n < 10 else 62, NAVY)
        if ghost > 0: rr(c, -BW/2, -75, BW, 150, 12, P(SILVER, .6*ghost, stroke=3, dash=[12, 9])); text(c, str(n), 0, 30, "M9", 60, SILVER, .35*ghost)
def desk_return(c, t):
    a = T["vuelve"]; land = T["folder2"] + .12
    hall(c, t)
    with cam(c, t, a, T["s5"] + .3, 1.0, 1.05, ((land, 14),)):
        nameplate(c); p = prog(t, land - .75, .75); e = eio(p) if p < 1 else 1
        if p > 0:
            x = lerp(1350, 540, e); y = lerp(760, FY + 20, e) - 170*math.sin(p*math.pi)
            for k in (3, 2, 1):
                q = eio(clamp(p - .05*k))
                if 0 < p < 1:
                    with xf(c, a=.07): rr(c, lerp(1350, 540, q) - 350, lerp(760, FY + 20, q) - 170*math.sin(clamp(p-.05*k)*math.pi) - 220, 700, 440, 16, P(SILVER))
            folder(c, x, y, lerp(.85, 1, e), lerp(14, -3, e) + .8*math.sin(t*1.1))
        debris(c, t, land, 540, FY + 240, 26, 8, 380, 600, (SILVER, WHITE), .6)
def s4(c, t):
    a, h = T["s4"], T["tope"]
    n = sum(t >= b for b in BLOCK_T); X = lambda i: 190 + PIT*i
    follow = sum(eo(prog(t, b - .05, .30)) for b in BLOCK_T); k = eio(prog(t, T["ponerle"] - .45, .5))
    camx = lerp(max(0, follow - 6) * PIT, 0, k); bx = X(5) + PIT/2
    with cam(c, t, a, T["vuelve"] + .2, 1.0, 1.045, ((h, 22),)):
        text(c, "AÑOS TRABAJADOS", 540, 704, "M7", 32, SILVER, eo(prog(t, a + .1, .4)), ls=3)
        cap = t >= h; six = prog(t, h, .3); v = 6 if cap else n
        if n:
            pop = 1 + .12*math.exp(-(t - (h if cap else BLOCK_T[n-1]))*9)
            with xf(c, 540, 800, pop): text(c, str(v), 0, 62, "M9", 176, WHITE, shader="gold" if cap else None, shadow=.7)
        c.drawLine(60, BY + 92, 1020, BY + 92, P(shader=grad(60, 0, 1020, 0, [rgb(SILVER, 0), SILVER, SILVER, rgb(SILVER, 0)]), stroke=5))
        for j in range(-2, 14):
            x = X(j) + PIT/2 - camx
            if 80 < x < 1000: c.drawLine(x, BY + 94, x, BY + 108, P(SILVER, .6, stroke=3))
        c.save(); c.clipRect(R(56, 400, 968, 1200))
        for i in range(N_BLOCKS):
            p = prog(t, BLOCK_T[i], .28)
            if p <= 0: continue
            x = X(i) - camx; y = BY + 8 + 3*math.sin(t*2.4 + i*.8); s = lerp(.3, 1, back(p)); g = 0; rot = 0
            if i >= 6 and cap: g = eo(prog(t, h + .02, .35)); d = math.exp(-(t-h)*5); x += 26*math.sin((t-h)*16)*d; rot = 7*d*math.sin((t-h)*18 + i)
            elif cap: x -= 9*math.exp(-(t-h)*8)
            yblock(c, x, y, i + 1, s, rot, eo(p), g)
        c.restore()
        q = prog(t, h - .36, .36)
        if q > 0:
            y = lerp(-900, 0, ein(q)) if q < 1 else -10*math.exp(-(t-h)*9)*abs(math.sin((t-h)*22)); x = bx
            with xf(c, x, y, 1):
                rr(c, -20, 905, 48, 268, 8, P(0xFF00060F, .6, blur=14)); rr(c, -18, 890, 36, 276, 8, P(shader=grad(-18, 0, 18, 0, [0xFF8E6E12, 0xFFF7E7A1, 0xFFC9A227, 0xFF7C5F0E])))
                c.save(); c.clipRect(R(-18, 890, 36, 276)); off = (t*30) % 56
                for j in range(-1, 7): yy = 890 + j*56 + off; pa = skia.Path(); pa.moveTo(-18, yy + 26); pa.lineTo(18, yy); pa.lineTo(18, yy + 22); pa.lineTo(-18, yy + 48); pa.close(); c.drawPath(pa, P(NAVY, .75))
                c.restore(); shadow_rr(c, -92, 838, 184, 68, 12, .5, 10, 8); rr(c, -92, 838, 184, 68, 12, P(shader=grad(0, 838, 0, 906, GOLDS, POS))); text(c, "TOPE", 0, 889, "M9", 48, NAVY, ls=3)
        debris(c, t, h, bx, BY + 90, 36, 21, 400, 60); shock(c, t, h, bx, BY, 60, 420, .5)
        p = prog(t, T["seis"] - .12, .35)
        if p > 0:
            with xf(c, 540, lerp(1460, 1318, back(p, 1.2)), 1 + .010*math.sin(t*3), a=eo(p)):
                plate(c, 0, 0, 800, 168); w1 = tw("Propuesta: ", "M8", 50); w2 = tw("tope de 6 años,", "M8", 50); x = -(w1 + w2)/2
                text(c, "Propuesta: ", x, -14, "M8", 50, SILVER, align="l"); text(c, "tope de 6 años,", x + w1, -14, "M8", 50, align="l", shader="gold"); text(c, "solo contratos nuevos", 0, 50, "M8", 50, WHITE)

# ---------- 5. LOS DOS MUROS ----------
def book(c, x, y, s, a, glow=0.):
    with xf(c, x, y, s, a=a):
        if glow: rr(c, -230, -125, 460, 250, 18, P(GOLD, .7*glow, blur=30))
        shadow_rr(c, -220, -115, 440, 230, 12, .6, 18, 14); rr(c, -212, -104, 440, 226, 10, P(0xFFE8ECF1))
        for j in range(4): c.drawLine(-205, 113 + j*2.4, 226, 113 + j*2.4, P(0xFF8D98A6, stroke=1))
        rr(c, -220, -115, 440, 222, 12, P(shader=grad(-220, -115, 220, 115, [0xFF2B5790, 0xFF17365F]))); rr(c, -204, -99, 408, 190, 6, P(shader=grad(-200, 0, 200, 0, GOLDS, POS), stroke=3.5))
        text(c, "CÓDIGO", 0, -10, "P9", 66, shader="gold", ls=3); text(c, "DE TRABAJO", 0, 50, "P8", 42, WHITE, ls=3)
def arrow(c, x, tip, t, a=1.):
    pa = skia.Path()
    for i, (dx, dy) in enumerate(((0, 0), (200, 165), (112, 165), (112, 400), (-112, 400), (-112, 165), (-200, 165))): (pa.lineTo if i else pa.moveTo)(x + dx, tip + dy)
    pa.close(); c.save(); c.translate(0, 14); c.drawPath(pa, P(0xFF00060F, .6*a, blur=18)); c.restore()
    c.drawPath(pa, P(shader=grad(x - 200, tip, x + 200, tip + 400, [0xFFF7E7A1, 0xFFDDB942, 0xFFC9A227, 0xFFA17E18]), a=a)); c.save(); c.clipPath(pa, skia.ClipOp.kIntersect, True)
    for j in range(5):
        yy = tip + 470 - ((t*130 + j*110) % 550); q = skia.Path(); q.moveTo(x - 220, yy + 70); q.lineTo(x, yy); q.lineTo(x + 220, yy + 70); c.drawPath(q, P(WHITE, .22*a, stroke=16))
    c.restore(); c.drawPath(pa, P(0xFFFBF0BE, .9*a, stroke=3)); text(c, "NUEVA", x, tip + 230, "M9", 50, NAVY, a); text(c, "LEY", x, tip + 312, "M9", 84, NAVY, a)
def wall(c, t, hit, y0, l1, l2, seed):
    p = prog(t, hit - .5, .5)
    if p <= 0: return
    H, rows, x0, Wi = 216, 4, 110, 860; bh = H / rows; r = np.random.default_rng(seed)
    rr(c, x0, y0 + 18, Wi, H, 8, P(0xFF00060F, .6*p, blur=20))
    for j in range(rows):                                  # se levanta hilada por hilada, de abajo hacia arriba
        q = prog(t, hit - .5 + j*.11, .17)
        if q <= 0: continue
        y = y0 + H - (j+1)*bh + (1 - eo(q))*70; x = x0 - (55 if j % 2 else 0); c.save(); c.clipRect(R(x0, y0 - 60, Wi, H + 200)); 
        while x < x0 + Wi:
            v = r.random(); base = [0xFF3B5F92, 0xFF45699C, 0xFF335585][int(v*3)]; rr(c, x + 2, y + 2, 106, bh - 4, 5, P(shader=grad(0, y, 0, y+bh, [base, 0xFF24436F]), a=eo(q))); c.drawLine(x + 7, y + 5, x + 103, y + 5, P(0xFFC9D6E8, .45*q, stroke=2)); x += 110
        c.restore()
    fl = math.exp(-max(0, t - hit)*5) if t >= hit else 0
    if t >= hit - .05:
        rr(c, x0, y0, Wi, H, 8, P(shader=grad(x0, y0, x0 + Wi, y0 + H, SILVERS, POS), stroke=5)); rr(c, x0, y0, Wi, H, 8, P(WHITE, .5*fl))
        q = eo(prog(t, hit - .05, .25))
        with xf(c, 540, y0 + H/2, lerp(1.15, 1, q), a=q):
            rr(c, -396, -84, 792, 168, 10, P(0xFF081A32, .93)); rr(c, -396, -84, 792, 168, 10, P(shader=grad(-396, 0, 396, 0, GOLDS, POS), stroke=3)); text(c, l1, 0, -20, "P8", 50, shader="gold"); text(c, l2, 0, 48, "M8", 56 if len(l2) < 20 else 47, WHITE)
        sw = ((t - hit - .5) % 2.4) / .8
        if 0 < sw < 1: c.save(); c.clipRect(R(x0, y0, Wi, H)); x = lerp(0, 1080, sw); c.drawLine(x + 50, y0 - 10, x - 50, y0 + H + 10, P(WHITE, .22, stroke=46, blur=16)); c.restore()
W1Y, W2Y = 862, 612
def s5(c, t):
    a, h1, h2, m, o = T["s5"], T["w1"], T["w2"], T["muros"], T["otra"]; tipw = W1Y + 216 + 8
    if t < m: tip = lerp(1700, 1180, eo(prog(t, a, 1.0))) - 60*eio(prog(t, T["codigo"] - .1, 1.2)) - 262*eio(prog(t, o - .55, .65)); tip += 10*math.sin(t*3)
    elif t < h1: tip = lerp(858 + 10*math.sin(m*3), 1235, eio(prog(t, m, .55))); tip = lerp(tip, tipw, ein(prog(t, h1 - .32, .32)))
    else:
        d = t - h1; tip = tipw + 62*(1 - math.exp(-d*9))*math.exp(-d*.0); push = .5 - .5*math.cos(max(0, d - .4)*3.3); tip -= 44*push**2
        if t >= h2: d2 = t - h2; tip = lerp(tip, tipw + 60 - 48*(.5 - .5*math.cos(d2*3.3))**2, prog(d2, 0, .2))
    with cam(c, t, a, T["s6"], 1.0, 1.045, ((h1, 28), (h2, 28), (o + .12, 8))):
        ba = eo(prog(t, a + .25, .35)) * (1 - eo(prog(t, m, .35)))
        if ba > 0: gl = math.exp(-abs(t - T["codigo"] - .2)*3)*.6 + (math.exp(-(t - o - .1)*2.5) if t > o + .1 else 0); book(c, 540, 722 - 60*prog(t, m, .4) + 5*math.sin(t*1.7), 1.08 + .05*clamp(gl), ba, clamp(gl))
        fp = eo(prog(t, m - .05, .3))
        for y0, hh in ((W1Y, h1), (W2Y, h2)):                 # cimientos marcados: aquí van los muros
            q = fp * (1 - prog(t, hh - .3, .3))
            if q > 0: rr(c, 110, y0, 860, 216, 8, P(SILVER, (.45 + .35*math.sin(t*7)**2)*q, stroke=4, dash=[22, 14])); rr(c, 110, y0, 860, 216, 8, P(SILVER, .07*q))
        arrow(c, 540, tip, t); wall(c, t, h2, W2Y, "Constitución · Art. 62:", "derechos del trabajador", 4); wall(c, t, h1, W1Y, "Constitución · Art. 110:", "no retroactividad", 9)
        for h, y, s in ((h1, W1Y + 216, 31), (h2, W2Y + 216, 32)): debris(c, t, h, 540, y, 44, s, 460, 760, (SILVER, GOLD, 0xFF6F8FBE), .7, 7)
        shock(c, t, h1, 540, tipw, 60, 520, .55); shock(c, t, h2, 540, W2Y + 108, 200, 640, .55, SILVER)

# ---------- 6. EL PLEITO DE VERDAD ----------
def _worker():
    p = skia.Path()                                         # perfil mirando a la derecha; origen = centro de la cabeza
    p.moveTo(-62, -10); p.cubicTo(-66, -70, 50, -76, 58, -18); p.lineTo(60, 2); p.lineTo(78, 30); p.quadTo(80, 38, 64, 38); p.lineTo(65, 52); p.quadTo(70, 60, 62, 64); p.quadTo(66, 92, 42, 92); p.lineTo(18, 88)
    p.lineTo(20, 122); p.cubicTo(70, 136, 104, 160, 112, 220); p.lineTo(120, 330); p.lineTo(-138, 330); p.lineTo(-132, 220); p.cubicTo(-126, 160, -90, 136, -44, 122); p.lineTo(-44, 70); p.cubicTo(-60, 50, -62, 20, -62, -10); p.close(); return p
def _helmet():
    p = skia.Path(); p.moveTo(-74, -14); p.cubicTo(-80, -104, 66, -108, 66, -20); p.lineTo(102, -12); p.quadTo(106, 0, 94, 0); p.lineTo(-70, 0); p.quadTo(-78, -4, -74, -14); p.close(); return p
WK, HM = _worker(), _helmet()
def worker(c, x, y, s, flip, cols, a=1., t=0):
    with xf(c, x, y + 3*math.sin(t*1.8 + flip), s * flip, sy=s, a=a):
        c.save(); c.translate(0, 10); c.drawPath(WK, P(0xFF00060F, .6, blur=14)); c.restore()
        c.drawPath(WK, P(shader=grad(-130, -60, 120, 330, cols))); c.drawPath(WK, P(WHITE, .35, stroke=2.5)); c.drawPath(HM, P(shader=grad(0, -100, 0, 0, [WHITE, cols[0], cols[1]]))); c.drawPath(HM, P(NAVY, .5, stroke=3))
        c.drawLine(-6, -88, -2, -20, P(NAVY, .3, stroke=6, cap=True)); q = skia.Path(); q.moveTo(-60, 150); q.lineTo(-36, 330); q.moveTo(50, 142); q.lineTo(40, 330); c.drawPath(q, P(NAVY, .35, stroke=13))
SC, GC = [0xFFE6E9ED, 0xFFC0C0C0, 0xFF7D858F], [0xFFF3DC83, 0xFFC9A227, 0xFF8E6E12]
def s6(c, t):
    a, m, h = T["s6"], T["muchacho"], T["menos"] + .05
    with cam(c, t, a, T["s7"], 1.0, 1.05, ((h, 12),)):
        c.drawLine(540, 620, 540, 940, P(shader=grad(0, 620, 0, 940, [rgb(SILVER, 0), rgb(SILVER, .8), rgb(SILVER, 0)]), stroke=3))
        pl_, pr_ = eo5(prog(t, a + .05, .6)), eo5(prog(t, a + .30, .6)); lit = .45 + .55*eo(prog(t, m - .15, .3))
        c.save(); c.clipRect(R(0, 500, 1080, 462)); worker(c, lerp(-150, 335, pl_), 712, .84, 1, SC, 1, t); worker(c, lerp(1230, 745, pr_), 712, .84, -1, GC, lit, t); c.restore()
        for x, s, pp, e in ((322, "Contrato actual", pl_, "silver"), (758, "Contrato nuevo", pr_, "gold")):
            with xf(c, x, 978, 1, a=pp): plate(c, 0, 0, 390, 74, edge=e); text(c, s, 0, 15, "M8", 43, shader=e)
        P6 = 64; X = lambda i: 162 + P6*i
        def row(y, times, cols, cap):
            for i, tb in enumerate(times):
                p = prog(t, tb, .25)
                if p > 0:
                    with xf(c, X(i) + 28, y + 2.5*math.sin(t*2.6 + i*.7), lerp(.3, 1, back(p)), a=eo(p)): rr(c, -27, -38 + 5, 54, 76, 8, P(0xFF00060F, .5, blur=6)); rr(c, -27, -38, 54, 76, 8, P(shader=grad(-27, -38, 27, 38, cols))); text(c, str(i + 1), 0, 13, "M9", 34 if i < 9 else 29, NAVY)
            if cap:
                q = prog(t, h - .28, .28)
                for i in range(6, 12):
                    g = eo(prog(t, h + (i-6)*.05, .3)); 
                    if g: rr(c, X(i) + 1, y - 38, 54, 76, 8, P(SILVER, (.28 + .2*math.sin(t*4 - i*.6)**2)*g, stroke=2.5, dash=[9, 7]))
                if q > 0: yy = y - (1 - ein(q))*500; rr(c, X(6) - 11, yy - 62, 15, 124, 5, P(0xFF00060F, .5, blur=8)); rr(c, X(6) - 11, yy - 62, 15, 124, 5, P(shader=grad(X(6)-11, 0, X(6)+4, 0, [0xFF8E6E12, 0xFFFFF3C4, 0xFFC9A227])))
        row(1090, ROW_T, SC, False); row(1222, [m + .1 + i*.2 for i in range(6)], GC, True)
        q = (t*1.4) % 1; k = prog(t, ROW_T[-1], .3)
        if k:
            for j in range(2): xx = 938 + 16*j + 6*q; pa = skia.Path(); pa.moveTo(xx, 1074); pa.lineTo(xx + 14, 1090); pa.lineTo(xx, 1106); c.drawPath(pa, P(SILVER, k*(.4 + .6*math.sin(q*3.14)), stroke=6, cap=True))
        debris(c, t, h, X(6), 1262, 20, 44, 260, 20, (GOLD,), .8, 4); p = eo(prog(t, m, .4))
        if p:
            with xf(c, 540, 1342 + 30*(1-p), 1, a=p): plate(c, 0, 0, 480, 66, edge="silver", r=33); text(c, "Si se aprobara el tope", 0, 13, "M7", 37, WHITE)

# ---------- 7. PREGUNTA ----------
def s7(c, t):
    a = T["s7"]; p = eo5(prog(t, a - .02, .6)); u = t - a
    base = 8.5*math.sin(u*2.35)*eo(prog(t, a + .3, .8)); bump = lambda k: math.exp(-((t - T[k] - .30)/.38)**2)
    ang = lerp(base, 0, max(bump("modern"), bump("quitarle"))) - 9.5*bump("modern") + 9.5*bump("quitarle")
    with cam(c, t, a, T["s8"], 1.0, 1.05):
        with xf(c, 0, lerp(300, 0, p), 1, a=p):
            text(c, "?", 540, 1120, "P9", 560, GOLD, .07 + .05*math.sin(t*2)**2)
            rr(c, 528, 760, 24, 560, 8, P(shader=grad(528, 0, 552, 0, [0xFF8E6E12, 0xFFF7E7A1, 0xFFC9A227, 0xFF7C5F0E]))); 
            for w, y, h in ((300, 1372, 30), (220, 1346, 28), (120, 1316, 32)): rr(c, 540 - w/2, y, w, h, 9, P(shader=grad(540-w/2, 0, 540+w/2, 0, GOLDS, POS)))
            A, PY = 252, 740; ra = math.radians(ang)
            with xf(c, 540, PY, 1, ang):
                pa = skia.Path(); pa.moveTo(-A - 14, -6); pa.quadTo(-A/2, -34, 0, -16); pa.quadTo(A/2, -34, A + 14, -6); pa.lineTo(A + 14, 8); pa.quadTo(A/2, -4, 0, 18); pa.quadTo(-A/2, -4, -A - 14, 8); pa.close()
                c.drawPath(pa, P(0xFF00060F, .5, blur=10)); c.drawPath(pa, P(shader=grad(0, -30, 0, 18, GOLDS, POS)))
            c.drawCircle(540, PY, 30, P(shader=skia.GradientShader.MakeRadial(skia.Point(532, PY - 8), 32, [WHITE, SILVER, 0xFF6F7680]))); rr(c, 532, PY - 78, 16, 54, 7, P(GOLD)); c.drawCircle(540, PY - 84, 15, P(0xFFE0BE4A))
            for sg, lines, key in ((-1, ("MODERNIZAR",), "modern"), (1, ("QUITAR UN", "DERECHO"), "quitarle")):
                x = 540 + sg*A*math.cos(ra); y = PY + sg*A*math.sin(ra); sw = -ang*.25
                with xf(c, x, y, 1, sw):
                    for dx in (-128, 0, 128): c.drawLine(0, 0, dx, 292, P(SILVER, .85, stroke=3.5))
                    c.drawCircle(0, 0, 9, P(SILVER)); hl = bump(key); s = 1 + .06*hl
                    pa = skia.Path(); pa.moveTo(-160, 292); pa.quadTo(0, 392, 160, 292); pa.close(); c.drawPath(pa, P(0xFF00060F, .55, blur=12)); c.drawPath(pa, P(shader=grad(-160, 0, 160, 0, SILVERS, POS))); rr(c, -168, 284, 336, 14, 7, P(shader=grad(-168, 0, 168, 0, GOLDS, POS)))
                    with xf(c, 0, 216, s):
                        plate(c, 0, 0, 338, 128, edge="gold")
                        if hl > .05: rr(c, -169, -64, 338, 128, 14, P(0xFFF7E7A1, .8*hl, stroke=6, blur=5))
                        if len(lines) == 1: text(c, lines[0], 0, 14, "M9", 40, WHITE)
                        else: text(c, lines[0], 0, -7, "M9", 43, WHITE); text(c, lines[1], 0, 41, "M9", 43, WHITE)

# ---------- 8. LEMA ----------
def s8(c, t):
    a, d = T["s8"], T["donde"]
    with cam(c, t, a, T["end"], 1.0, 1.06):
        p = eo(prog(t, a + .15, .4)); text(c, "SANDOVAL LEGAL", 540, 806 - 20*(1-p), "P8", 54, WHITE, p, ls=5, shader="silver", shadow=.6)
        lw = 260*eo(prog(t, a + .4, .5)); c.drawLine(540 - lw, 848, 541 + lw, 848, P(shader=grad(540-lw, 0, 541+lw, 0, [rgb(GOLD, 0), GOLD, rgb(GOLD, 0)]), stroke=4))
        shock(c, t, d, CX, CY + 20, 160, 620, .8)
        q, o = eo5(prog(t, a + .02, .45)), eio(prog(t, d - .22, .24))          # emblema de la S; deja paso al lema
        if q > 0 and o < 1:
            with xf(c, 540, 1070, lerp(1.35, 1, q) * (1 + .4*o) * (1 + .03*prog(t, a, 1.6)), a=q*(1 - o)):
                rr(c, -138, -138, 276, 276, 3, P(shader=grad(-138, -138, 138, 138, GOLDS, POS), stroke=12)); text(c, "S", 0, 88, "P7", 250, shader="gold", shadow=.6)
        c.saveLayer()
        for i, (s, tt_) in enumerate((("Donde la ley", d - .05), ("se entiende", d + .42))):
            q = prog(t, tt_, .35)
            if q > 0:
                with xf(c, 540, 1010 + 140*i, lerp(1.18, 1, eo5(q)), a=eo(q)): text(c, s, 0, 0, "PI", 122, shader="gold", shadow=.7)
        sw = prog(t, d + .75, .7)
        if 0 < sw < 1: q = P(WHITE, .7, stroke=70, blur=22); q.setBlendMode(skia.BlendMode.kSrcATop); x = lerp(0, 1100, sw); c.drawLine(x + 60, 850, x - 60, 1220, q)
        c.restore(); lw = 260*eo(prog(t, d + .6, .5)); c.drawLine(540 - lw, 1230, 541 + lw, 1230, P(shader=grad(540-lw, 0, 541+lw, 0, [rgb(GOLD, 0), GOLD, rgb(GOLD, 0)]), stroke=4))

SC_ = [(-1, s1), (T["s2"], s2), (T["s3"], s3), (T["s4"], s4), (T["vuelve"], desk_return), (T["s5"], s5), (T["s6"], s6), (T["s7"], s7), (T["s8"], s8)]
WD = .42                                                    # barrido diagonal con filo dorado
def frame(c, t):
    ft = min(t, F0) if F0 <= t < F1 else t                   # el fondo también se congela
    background(c, ft); k8 = eio(prog(t, T["s8"], .5)); ring(c, ft)
    i = max(j for j, (s, _) in enumerate(SC_) if t >= s - WD/2); st_, fn = SC_[i]; p = prog(t, st_ - WD/2, WD)
    if i == 0 or p >= 1: fn(c, t)
    else:
        e = eio(p); x = lerp(-330, 1410, e); pa = skia.Path(); pa.moveTo(-3000, -50); pa.lineTo(x + 300, -50); pa.lineTo(x - 300, 1970); pa.lineTo(-3000, 1970); pa.close()
        c.save(); c.clipPath(pa, skia.ClipOp.kDifference, True); SC_[i-1][1](c, t); c.restore()
        c.save(); c.clipPath(pa, skia.ClipOp.kIntersect, True); fn(c, t); c.restore()
        c.drawLine(x + 300, -50, x - 300, 1970, P(0xFFF7E7A1, .55, stroke=34, blur=18)); c.drawLine(x + 300, -50, x - 300, 1970, P(shader=grad(0, 0, 0, 1920, GOLDS, POS), stroke=8))
    c.drawRect(R(0, 0, Wd, Ht), P(shader=VIG)); corners(c, t); header(c, t); subtitles(c, t)
    o = eio(prog(t, T["end"] - .30, .30))
    if o: c.drawRect(R(0, 0, Wd, Ht), P(0xFF020A14, o))
