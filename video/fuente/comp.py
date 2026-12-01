import sys, os, json, glob, math, subprocess, re, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RD = sys.argv[1]            # render dir
MODE = sys.argv[2]          # 'video' or 'test'
OUTP = sys.argv[3]          # output mp4 or test dir
FR = sys.argv[4] if len(sys.argv) > 4 else None
W, H, FPS, NF = 1080, 1920, 24, 1453
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
RED = (232, 28, 22)

def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def win(t, a, b, fi=0.2, fo=0.25): return min(sm((t - a) / fi), 1 - sm((t - (b - fo)) / fo))
def back_out(x, s=1.9):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

ANC = {}
for f in glob.glob(os.path.join(RD, 'anchors_*.json')):
    for k, v in json.load(open(f)).items(): ANC[int(k)] = v

# ---------------------------------------------------------------- background
yy = np.linspace(0, 1, H)[:, None]
top = np.array([206, 218, 232], float); bot = np.array([138, 158, 184], float)
BG = (top * (1 - yy) + bot * yy)[:, None, :].repeat(W, 1)[:, :, :] if False else None
g = (top[None, :] * (1 - yy) + bot[None, :] * yy)          # H x 3
xx = np.linspace(-1, 1, W)[None, :]
vign = 1 - 0.10 * (xx ** 2)
BG = (g[:, None, :] * vign[:, :, None]).astype(np.float32)

# ---------------------------------------------------------------- subtitles
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
KEYS = {'VAPOR', 'PRESIÓN', 'CAFÉ', 'VÁLVULA', 'EMBUDO', 'COLUMNA'}
fsub = ImageFont.truetype(FONT, 84)
def clean(w): return re.sub(r'[,\.]', '', w).upper()
def wtxt(ws): return ' '.join(clean(x[0]) for x in ws)
COUNTS = [4,4,2,3,2,3,3,1,4,3,2,4,2,2,2,3,4,3,3,3,3,3,4,3,2,4,3,2,2,3,3,2,4,2,3,2,3,3,3,3,3,3,3,2,3,2,2,2,3,3,2,4,3,3,3,2,4,3,2,3,2,4,3,2,4,2,1,4,2]
assert sum(COUNTS) == len(WORDS), (sum(COUNTS), len(WORDS))
chunks = []; p = 0
for n in COUNTS:
    x = WORDS[p:p + n]; p += n
    chunks.append([x[0][1], x[-1][2], [(clean(w), a_, b_) for w, a_, b_ in x]])
for i, c in enumerate(chunks):
    end = chunks[i + 1][0] if i + 1 < len(chunks) else c[1] + 0.4
    if end - c[1] > 0.45: end = c[1] + 0.45
    c[1] = end

def render_sub(words):
    sw = 14
    parts = [(w, RED if re.sub(r'[¿?]', '', w) in KEYS else (10, 10, 10)) for w, a, b in words]
    sp = fsub.getlength(' ')
    tw = sum(fsub.getlength(w) for w, _ in parts) + sp * (len(parts) - 1)
    im = Image.new('RGBA', (int(tw) + 2 * sw + 20, 84 + 2 * sw + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = sw + 10
    xs = []
    for w, c in parts: xs.append(x); x += fsub.getlength(w) + sp
    for (w, c), x in zip(parts, xs):
        d.text((x, sw + 8), w, font=fsub, fill=(255, 255, 255, 255), stroke_width=sw, stroke_fill=(255, 255, 255, 255))
    for (w, c), x in zip(parts, xs):
        d.text((x, sw + 8), w, font=fsub, fill=c + (255,))
    # soft shadow
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); a = im.split()[3].point(lambda v: int(v * 0.35))
    sh.putalpha(a); sh = sh.filter(ImageFilter.GaussianBlur(6))
    out = Image.new('RGBA', (im.size[0], im.size[1] + 8), (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 8)); out.alpha_composite(im, (0, 0))
    return out
SUBIMG = [render_sub(c[2]) for c in chunks]

# ---------------------------------------------------------------- labels
fl1 = ImageFont.truetype(FONT, 68); fl2 = ImageFont.truetype(FB, 44)
LABELS = [  # t0, t1, anchor, dx, dy, [(text, red?)], sub
    (7.24, 9.3, 'dep', -250, -190, [('DEPÓSITO', 1)], 'del agua'),
    (9.28, 11.95, 'fun', 250, -150, [('EMBUDO', 1)], 'con café molido'),
    (11.98, 14.65, 'jar', -240, -170, [('JARRA', 1)], 'sale el café listo'),
    (16.0, 18.05, 'valve', -160, -330, [('VÁLVULA', 1)], 'límite del agua'),
    (19.85, 21.05, 'bed', -430, 140, [('CAFÉ', 1)], 'suelto, sin apretar'),
    (30.9, 32.85, 'tube', -230, 190, [('TUBO DEL ', 0), ('EMBUDO', 1)], 'la única salida'),
    (38.7, 41.95, 'column', 250, -120, [('COLUMNA', 1)], 'del centro'),
    (42.45, 47.2, 'gasket', -120, -340, [('GOMA', 1)], 'sella'),
    (42.95, 47.2, 'filter', -60, 360, [('FILTRO', 1)], 'sella'),
    (48.6, 51.2, 'valve', -230, -360, [('VÁLVULA', 1), (' DE', 0)], 'DE SEGURIDAD'),
]
def render_label(parts, sub):
    sw = 7
    w1 = sum(fl1.getlength(tx) for tx, _ in parts)
    lines2 = sub
    if parts[-1][0] == ' DE':   # special: two-line big label
        parts = parts[:1]; w1 = fl1.getlength(parts[0][0]); big2 = 'DE SEGURIDAD'
    else: big2 = None
    w2 = (fl1 if big2 else fl2).getlength(big2 or sub)
    tw = max(w1, w2)
    hh = 68 + 14 + (68 if big2 else 44)
    im = Image.new('RGBA', (int(tw) + 2 * sw + 8, hh + 2 * sw + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = (im.size[0] - w1) / 2
    for tx, r in parts:
        d.text((x, sw), tx, font=fl1, fill=(RED if r else (255, 255, 255)) + (255,), stroke_width=sw, stroke_fill=(0, 0, 0, 255))
        x += fl1.getlength(tx)
    f2 = fl1 if big2 else fl2
    d.text(((im.size[0] - w2) / 2, sw + 68 + 14), big2 or sub, font=f2, fill=(255, 255, 255, 255), stroke_width=6 if not big2 else sw, stroke_fill=(0, 0, 0, 255))
    return im
LABIMG = [render_label(L[5], L[6]) for L in LABELS]

def draw_line(d, p, q, w=4):
    d.line([p, q], fill=(0, 0, 0, 255), width=w + 4)
    d.line([p, q], fill=(255, 255, 255, 255), width=w)

# ---------------------------------------------------------------- contours (2D pass on the 3D render)
def contours(rgb, alpha):
    lum = rgb[:, :, 0] * 0.3 + rgb[:, :, 1] * 0.59 + rgb[:, :, 2] * 0.11
    p = np.pad(lum, 1, mode='edge')
    gx = (p[1:-1, 2:] - p[1:-1, :-2]); gy = (p[2:, 1:-1] - p[:-2, 1:-1])
    gcol = np.zeros_like(lum)
    for c in range(3):
        q = np.pad(rgb[:, :, c], 1, mode='edge')
        gcol = np.maximum(gcol, np.abs(q[1:-1, 2:] - q[1:-1, :-2]) + np.abs(q[2:, 1:-1] - q[:-2, 1:-1]))
    gm = np.maximum(np.sqrt(gx * gx + gy * gy), gcol * 0.8)
    e = np.clip((gm - 38) / 40, 0, 1) * (alpha > 0.6)
    return e

def comp_frame(f):
    t = f / FPS
    A = ANC.get(f, {})
    can = np.array(BG, copy=True)
    # shadow
    if 'sh_c' in A:
        sl = Image.new('L', (W // 4, H // 4), 0); d = ImageDraw.Draw(sl)
        cx, cy = A['sh_c'][0] / 4, A['sh_c'][1] / 4
        rx = abs(A['sh_x'][0] - A['sh_c'][0]) / 4; ry = max(abs(A['sh_y'][1] - A['sh_c'][1]) / 4, 2)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(110 * A.get('sh_o', 1)))
        if A.get('cup_o', 0) > 0.01:
            cx, cy = A['cup_c'][0] / 4, A['cup_c'][1] / 4
            rx = abs(A['cup_x'][0] - A['cup_c'][0]) / 4; ry = max(abs(A['cup_y'][1] - A['cup_c'][1]) / 4, 1)
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(90 * min(1, A['cup_o'])))
        sl = sl.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
        s = np.asarray(sl, np.float32)[:, :, None] / 255.0
        can = can * (1 - 0.55 * s) + np.array([40, 50, 70], np.float32) * 0.55 * s
    # render
    im = np.asarray(Image.open(os.path.join(RD, 'f_%04d.png' % f)).convert('RGBA'), np.float32)
    rgb, al = im[:, :, :3], im[:, :, 3:4] / 255.0
    e = contours(rgb, al[:, :, 0])[:, :, None]
    rgb = rgb * (1 - 0.9 * e) + 8 * 0.9 * e
    can = can * (1 - al) + rgb * al
    out = Image.fromarray(np.clip(can, 0, 255).astype(np.uint8)).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # dotted fill line
    a = win(t, 15.6, 18.1, 0.3, 0.3)
    if a > 0.01 and 'fill_l' in A:
        (x0, y0), (x1, y1) = A['fill_l'][:2], A['fill_r'][:2]
        n = 16; L = 0.55
        for i in range(n):
            u0, u1 = i / n, (i + L) / n
            p = (x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0); q = (x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1)
            d.line([p, q], fill=(0, 0, 0, int(255 * a)), width=13)
        for i in range(n):
            u0, u1 = i / n, (i + L) / n
            p = (x0 + (x1 - x0) * u0, y0 + (y1 - y0) * u0); q = (x0 + (x1 - x0) * u1, y0 + (y1 - y0) * u1)
            d.line([p, q], fill=RED + (int(255 * a),), width=7)
    # aroma waves
    a = win(t, 35.2, 37.5, 0.3, 0.5)
    if a > 0.01 and 'aroma' in A:
        ax, ay = A['aroma'][:2]
        for k in range(3):
            ph = ((t - 35.2) * 0.6 + k / 3) % 1.0
            x0 = ax + (k - 1) * 120; y0 = ay - 30 - ph * 260
            al_ = a * (1 - ph) * min(1, ph * 4)
            pts = [(x0 + 28 * math.sin(j * 0.45 + t * 5 + k), y0 - j * 11) for j in range(20)]
            d.line(pts, fill=(80, 45, 20, int(230 * al_)), width=17, joint='curve')
            d.line(pts, fill=(255, 248, 235, int(255 * al_)), width=10, joint='curve')
    out.alpha_composite(ov)
    # labels
    for i, Lb in enumerate(LABELS):
        t0, t1, an, dx, dy = Lb[:5]
        a = win(t, t0, t1, 0.18, 0.25)
        if a <= 0.01 or an not in A: continue
        ax, ay = A[an][:2]
        li = LABIMG[i]
        cx, cy = ax + dx, ay + dy
        cx = clamp(cx, li.size[0] / 2 + 24, W - li.size[0] / 2 - 24); cy = clamp(cy, 470, H - 90)
        s = back_out((t - t0) / 0.3, 2.0) if t < t1 - 0.25 else 1.0
        ld = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(ld)
        # line from anchor to label box edge
        bx = clamp(ax, cx - li.size[0] / 2 + 20, cx + li.size[0] / 2 - 20)
        by = cy + li.size[1] / 2 - 10 if ay > cy else cy - li.size[1] / 2 + 10
        lp = min(1, (t - t0) / 0.3)
        ex, ey = bx + (ax - bx) * lp, by + (ay - by) * lp
        draw_line(dd, (bx, by), (ex, ey), 4)
        if lp >= 1:
            dd.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=4)
        if s > 0.02:
            lw, lh = max(1, int(li.size[0] * s)), max(1, int(li.size[1] * s))
            lr = li.resize((lw, lh), Image.LANCZOS)
            ld.alpha_composite(lr, (int(cx - lw / 2), int(cy - lh / 2)))
        if a < 1: ld.putalpha(ld.split()[3].point(lambda v: int(v * a)))
        out.alpha_composite(ld)
    # subtitles
    for i, c in enumerate(chunks):
        if c[0] - 0.02 <= t < c[1]:
            si = SUBIMG[i]
            u = (t - c[0] + 0.02) / 0.16
            s = 0.72 + 0.28 * back_out(u, 2.6)
            sw_, sh_ = int(si.size[0] * s), int(si.size[1] * s)
            if sw_ > W - 20: s *= (W - 20) / sw_; sw_, sh_ = int(si.size[0] * s), int(si.size[1] * s)
            sr = si.resize((sw_, sh_), Image.LANCZOS)
            out.alpha_composite(sr, (int(W / 2 - sw_ / 2), int(300 - sh_ / 2)))
    # fade to black
    fb = sm((t - 59.95) / 0.55)
    o = np.asarray(out.convert('RGB'), np.float32)
    if fb > 0: o = o * (1 - fb)
    return np.clip(o, 0, 255).astype(np.uint8)

if MODE == 'test':
    os.makedirs(OUTP, exist_ok=True)
    for f in [int(x) for x in FR.split(',')]:
        Image.fromarray(comp_frame(f)).save(os.path.join(OUTP, 'c_%04d.png' % f))
else:
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '10', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', str(FPS), OUTP]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NF):
        p.stdin.write(comp_frame(f).tobytes())
        if f % 100 == 0: print('comp', f, flush=True)
    p.stdin.close(); p.wait()
    print('VIDEO DONE')
