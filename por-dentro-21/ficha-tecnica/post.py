import numpy as np, cv2, json, sys, os, math, glob
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
S = 2   # overlay supersampling
proj = {}
for pf in glob.glob(f'{D}/proj_*.json'):
    proj.update({int(k): v for k, v in json.load(open(pf)).items()})
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FBo = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FM = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
FMr = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf'
_fc = {}
def font(p, sz):
    k = (p, sz)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, int(sz*S))
    return _fc[k]
def hexc(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
BONE = hexc('#EEEBE6'); RED = hexc('#E0442B'); BLUE = hexc('#2F7DE1'); AMBER = hexc('#D9A21B'); ORANGE = hexc('#F08A24')
INK = (20, 20, 22); GRAY = (125, 122, 118); LGRAY = (205, 201, 194); WHITE = (255, 255, 255)

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def seg(t, a, b): return clamp((t-a)/(b-a))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def eout(x): x = clamp(x); return 1-(1-x)**3
def back_out(x, s=2.0):
    x = clamp(x)-1; return x*x*((s+1)*x+s)+1

# static background: bone + dot grid
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.ones((H, W, 3), np.float32)*np.array(BONE, np.float32)/255
dots = np.zeros((H, W), np.float32)
for y in range(18, H, 36):
    for x in range(18, W, 36):
        cv2.circle(dots, (x, y), 2, 1.0, -1, lineType=cv2.LINE_AA)
bg = bg*(1-dots[..., None]*0.22) + dots[..., None]*0.22*np.array([0.62, 0.6, 0.57], np.float32)
rr = np.sqrt(((xx-W/2)/(W/2))**2 + ((yy-H/2)/(H/2))**2)
VIG = (1 - 0.13*np.clip(rr/1.3, 0, 1)**2.2)[..., None]
EDGE = np.clip((rr-0.75)/0.55, 0, 1)[..., None]**1.5

# ------------- drawing helpers (coords in final px, scaled by S)
def R(v): return [int(round(c*S)) for c in v]
def card(d, x0, y0, x1, y1, a=1.0):
    d.rounded_rectangle(R((x0, y0, x1, y1)), radius=14*S, fill=(255, 255, 255, int(245*a)), outline=(*LGRAY, int(255*a)), width=2*S)
def text(d, xy, s, f, fill, a=1.0, anchor='la'):
    d.text(R(xy), s, font=f, fill=(*fill, int(255*a)), anchor=anchor)
def line(d, pts, fill, w, a=1.0):
    d.line([tuple(R(p)) for p in pts], fill=(*fill, int(255*a)), width=int(w*S), joint='curve')
def circ(d, c, r, fill, a=1.0, outline=None):
    d.ellipse(R((c[0]-r, c[1]-r, c[0]+r, c[1]+r)), fill=(*fill, int(255*a)) if fill else None,
              outline=(*outline, int(255*a)) if outline else None, width=2*S)

def noise1(t, k):
    return 0.5*math.sin(t*3.1+k) + 0.3*math.sin(t*7.3+2*k) + 0.2*math.sin(t*13.7+3*k)
def temp(t):
    v = 0.42 + 0.03*noise1(t, 1)
    v += 0.42*smooth(seg(t, 5.6, 6.7))
    v -= 0.52*smooth(seg(t, 6.9, 7.9))
    return v
def energy(t):
    return 0.5 + 0.08*noise1(t, 4) + 0.15*smooth(seg(t, 5.6, 6.5)) - 0.1*smooth(seg(t, 7.0, 8.0))
def load(t):
    v = 0.62*eout(seg(t, 0.5, 2.2)) + 0.04*noise1(t, 7)*min(1, t)
    v += 0.25*smooth(seg(t, 5.5, 6.6))
    v = v + (1-v)*smooth(seg(t, 8.15, 8.5))
    return clamp(v)

def panels(d, t):
    # exit for final question
    ex = smooth(seg(t, 7.95, 8.35))
    # legend
    la = smooth(seg(t, 0.1, 0.6))
    items = [('DATOS', RED), ('ENERGÍA', AMBER), ('AGUA FRÍA', BLUE), ('CALOR', ORANGE)]
    f = font(FM, 25)
    widths = [36+10+d.textlength(n, font=f)/S for n, _ in items]
    tot = sum(widths) + 34*(len(items)-1)
    x = (W-tot)/2; y = 66
    for (n, c), w in zip(items, widths):
        line(d, [(x, y), (x+36, y)], c, 6, la)
        text(d, (x+46, y), n, f, INK, la, 'lm')
        x += w + 34
    # ---- title card (left)
    u = eout(seg(t, 0.2, 0.8)); off = -680*(1-u) - 700*ex
    if u > 0 and ex < 1:
        x0 = 40+off; y0, x1, y1 = 112, 620+off, 600
        card(d, x0, y0, x1, y1)
        text(d, (x0+28, y0+30), 'MAQUETA TÉCNICA · VISTA EN CORTE', font(FM, 19), GRAY)
        text(d, (x0+26, y0+62), 'Centro de datos · IA', font(FB, 47), INK)
        line(d, [(x0+28, y0+140), (x1-28, y0+140)], LGRAY, 2)
        text(d, (x0+28, y0+168), 'CARGA', font(FM, 24), GRAY)
        lv = load(t)
        circ(d, (x1-44, y0+181), 8, RED, 0.5+0.5*abs(math.sin(t*4)))
        text(d, (x0+22, y0+196), f'{int(round(lv*100))}%', font(FB, 150), RED)
        bx0, bx1, by = x0+28, x1-28, y0+430
        d.rounded_rectangle(R((bx0, by, bx1, by+18)), radius=9*S, fill=(*hexc('#EAE6E0'), 255))
        d.rounded_rectangle(R((bx0, by, bx0+max(18, (bx1-bx0)*lv), by+18)), radius=9*S, fill=(*RED, 255))
    # ---- right cards
    for k, (name, fn, c, y0) in enumerate([('TEMPERATURA', temp, ORANGE, 112), ('ENERGÍA', energy, AMBER, 278)]):
        u = eout(seg(t, 0.35+k*0.15, 0.95+k*0.15)); off = 480*(1-u) + 520*ex
        if u <= 0 or ex >= 1: continue
        x0, x1, y1 = 640+off, 1040+off, y0+156
        card(d, x0, y0, x1, y1)
        text(d, (x0+22, y0+22), name, font(FM, 21), INK)
        circ(d, (x1-30, y0+33), 6, c)
        gx0, gx1, gy0, gy1 = x0+22, x1-22, y0+62, y1-18
        for g in range(4):
            yg = gy0 + (gy1-gy0)*g/3
            line(d, [(gx0, yg), (gx1, yg)], hexc('#ECE8E2'), 1.5)
        T1 = max(0.0, t-0.6)
        n = int(T1*24)
        if n >= 2:
            pts = []
            for i in range(n+1):
                tt = i/24.0
                x = gx0 + (gx1-gx0)*(tt/9.4)
                v = fn(tt+0.6)
                pts.append((x, gy1 - (gy1-gy0)*clamp(v)))
            line(d, pts, c, 4)
            circ(d, pts[-1], 7, c)
    # flow diagram card
    u = eout(seg(t, 0.65, 1.25)); off = 480*(1-u) + 520*ex
    if u > 0 and ex < 1:
        x0, y0, x1, y1 = 640+off, 444, 1040+off, 600
        card(d, x0, y0, x1, y1)
        text(d, (x0+22, y0+22), 'FLUJO DE DATOS', font(FM, 21), INK)
        nodes = ['USUARIO', 'RED', 'RACK', 'GPU']
        fx = font(FM, 15)
        nx = [x0+22 + i*((x1-x0-44-74)/3) for i in range(4)]
        ny = y0+100
        for i in range(3):
            line(d, [(nx[i]+74, ny), (nx[i+1], ny)], LGRAY, 3)
            ax = nx[i+1]-2
            d.polygon([tuple(R((ax, ny))), tuple(R((ax-10, ny-6))), tuple(R((ax-10, ny+6)))], fill=(*LGRAY, 255))
        active = int((t*1.6) % 4) if t < 8.2 else 3
        for i, nm in enumerate(nodes):
            on = (i == active)
            d.rounded_rectangle(R((nx[i], ny-20, nx[i]+74, ny+20)), radius=8*S,
                                fill=(*(RED if on else WHITE), 255), outline=(*(RED if on else LGRAY), 255), width=2*S)
            text(d, (nx[i]+37, ny), nm, fx, WHITE if on else INK, 1, 'mm')
        ph = (t*1.6) % 1.0
        i = int((t*1.6) % 4)
        if i < 3 and t < 8.2:
            px = nx[i]+74 + (nx[i+1]-nx[i]-74)*ph
            circ(d, (px, ny), 6, RED)
    # ---- bottom card: data dots + progress
    u = eout(seg(t, 0.8, 1.35)); off = 300*(1-u)
    x0, y0, x1, y1 = 60, 1555+off, 1020, 1745+off
    card(d, x0, y0, x1, y1)
    text(d, (x0+28, y0+26), 'DATOS EN CAMINO', font(FM, 21), INK)
    st = 'COMPLETO' if t >= 8.2 else 'PROCESANDO'
    text(d, (x1-28, y0+26), st, font(FM, 21), RED if t >= 8.2 else GRAY, 1, 'ra')
    N = 18
    lit = (N-1)*clamp((t-1.0)/7.0) if t < 8.2 else N
    for i in range(N):
        cx = x0+52 + i*(x1-x0-104)/(N-1); cy = y0+100
        if t >= 8.2:
            q = seg(t, 8.2 + i*0.012, 8.45 + i*0.012); r = 13 + 6*math.sin(math.pi*q)
            circ(d, (cx, cy), r, RED)
        elif i < lit:
            circ(d, (cx, cy), 13, RED)
        elif i < lit+1:
            q = lit - math.floor(lit)
            circ(d, (cx, cy), 13*(0.5+0.5*q), RED, q)
            circ(d, (cx, cy), 13, None, 1, LGRAY)
        else:
            circ(d, (cx, cy), 13, None, 1, LGRAY)
    bx0, bx1, by = x0+28, x1-28, y0+150
    pr = clamp(t/9.6)
    d.rounded_rectangle(R((bx0, by, bx1, by+12)), radius=6*S, fill=(*hexc('#EAE6E0'), 255))
    d.rounded_rectangle(R((bx0, by, bx0+max(12, (bx1-bx0)*pr), by+12)), radius=6*S, fill=(*INK, 255))

LABELS = [  # key, name, sub, t_in, t_out, card offset (dx, dy)
    ('rack', 'RACK', 'ARMARIO DE SERVIDORES', 3.3, 5.45, (190, -240)),
    ('server', 'SERVIDOR', 'UNIDAD DE CÓMPUTO', 4.75, 5.55, (150, 230)),
    ('gpu', 'GPU', 'CHIP DE IA', 6.0, 7.95, (-330, -40)),
    ('water', 'AGUA FRÍA', 'REFRIGERACIÓN LÍQUIDA', 6.45, 7.95, (170, -250)),
    ('fan', 'VENTILACIÓN', 'FLUJO DE AIRE', 6.8, 7.95, (160, 180)),
]
def labels(d, t, f):
    if f not in proj: return
    for key, nm, sub, ti, to, (dx, dy) in LABELS:
        a_line = seg(t, ti, ti+0.3); a = smooth(seg(t, ti+0.15, ti+0.4))*(1-smooth(seg(t, to-0.2, to)))
        if a_line <= 0 or a <= 0: continue
        p = proj[f][key]
        ax, ay = p[0]*W, (1-p[1])*H
        fn, fs = font(FM, 27), font(FMr, 16)
        w = max(d.textlength(nm, font=fn)/S + 36, d.textlength(sub, font=fs)/S + 76)
        h = 78
        cx, cy = ax+dx, ay+dy
        left = dx < 0
        bx0 = cx - w if left else cx
        bx0 = min(max(bx0, 30), W-30-w)
        by0 = min(max(cy-h/2, 640), 1520-h)
        ex_ = bx0+w if left else bx0
        ey_ = by0+h/2
        # leader: anchor -> elbow -> card
        mid = (ex_ + (-30 if left else 30), ey_)
        pts = [(ax, ay), mid, (ex_, ey_)]
        L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); s = a_line*(L1+L2)
        if s <= L1:
            q = s/max(1e-6, L1); pl = [pts[0], (ax+(mid[0]-ax)*q, ay+(mid[1]-ay)*q)]
        else:
            q = (s-L1)/max(1e-6, L2); pl = [pts[0], mid, (mid[0]+(ex_-mid[0])*q, ey_)]
        line(d, pl, (120, 118, 114), 2.2, max(a, 0.6*a_line*(1-smooth(seg(t, to-0.2, to)))))
        circ(d, (ax, ay), 6, WHITE, a, (60, 60, 60))
        circ(d, (ax, ay), 3, RED if key == 'gpu' else INK, a)
        if a > 0:
            d.rounded_rectangle(R((bx0, by0, bx0+w, by0+h)), radius=8*S, fill=(255, 255, 255, int(240*a)), outline=(*LGRAY, int(255*a)), width=2*S)
            text(d, (bx0+18, by0+14), nm, fn, RED if key == 'gpu' else INK, a)
            line(d, [(bx0+18, by0+50), (bx0+50, by0+50)], (*GRAY,), 1.5, a)
            text(d, (bx0+58, by0+50), sub, fs, GRAY, a, 'lm')

# final question
QL = [['¿Tú', 'cuántas'], ['preguntas'], ['le', 'haces', 'a', 'la', 'IA'], ['al', 'día?']]
QS = 96
def question(img, t):
    T0 = 8.35
    if t < T0: return
    fq = ImageFont.truetype(FB, QS)
    _, top, _, bot = fq.getbbox('ÁÉgj¿?')
    lh = int(QS*1.1); sp = int(QS*0.27)
    y = 128
    k = 0
    for line_ in QL:
        ws = [fq.getbbox(w)[2]-fq.getbbox(w)[0] for w in line_]
        tot = sum(ws)+sp*(len(ws)-1); x = (W-tot)/2
        for w, wd in zip(line_, ws):
            u = seg(t, T0+k*0.075, T0+k*0.075+0.28); k += 1
            if u > 0:
                im = Image.new('RGBA', (wd+40, bot-top+40), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((20-fq.getbbox(w)[0], 20-top), w, font=fq, fill=(*(RED if w == 'IA' else INK), 255))
                s = 0.6+0.4*back_out(u, 2.2); al = smooth(u*2)
                wi = im.resize((max(1, int(im.width*s)), max(1, int(im.height*s))), Image.LANCZOS)
                A = np.array(wi.getchannel('A'), np.float32)*al; wi.putalpha(Image.fromarray(A.astype(np.uint8)))
                cx, cy = x+wd/2, y+(bot-top)/2+(1-al)*24
                img.alpha_composite(wi, (int(cx-wi.width/2), int(cy-wi.height/2)))
            x += wd+sp
        y += lh

def process(f):
    t = f/FPS
    b = cv2.imread(f'{D}/beauty/f{f:04d}.png', cv2.IMREAD_UNCHANGED)[..., [2, 1, 0, 3]].astype(np.float32)/255
    a = b[..., 3:4]; c = b[..., :3]
    # soft shadow under the model
    sh = cv2.GaussianBlur(a[..., 0], (0, 0), 28)
    sh = np.roll(sh, 26, axis=0)[..., None]
    base = bg*(1-0.30*sh)
    # very light blur on frame edges (3D layer only)
    cb = cv2.GaussianBlur(c, (0, 0), 5); ab = cv2.GaussianBlur(a, (0, 0), 5)[..., None]
    c2 = c*(1-EDGE) + cb*EDGE; a2 = a*(1-EDGE) + ab*EDGE
    comp = c2*a2 + base*(1-a2)
    comp = comp*VIG
    rng = np.random.default_rng(f)
    comp = np.clip(comp + rng.normal(0, 0.006, (H, W, 1)).astype(np.float32), 0, 1)
    img = Image.fromarray((comp*255+0.5).astype(np.uint8)).convert('RGBA')
    ov = Image.new('RGBA', (W*S, H*S), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    panels(d, t); labels(d, t, f)
    ov = ov.resize((W, H), Image.LANCZOS)
    img.alpha_composite(ov)
    question(img, t)
    img.convert('RGB').save(f'{D}/post/f{f:04d}.png', compress_level=1)

if __name__ == '__main__':
    a0, a1 = int(sys.argv[1]), int(sys.argv[2]); st = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for f in range(a0, a1+1, st):
        process(f); print('post', f, flush=True)
