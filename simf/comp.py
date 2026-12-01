# Compone: fondo degradado + estrellas + render 3D + vineta + subtitulos + barra + pops -> ffmpeg
import json, math, os, sys, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS = 24; W, H = 1080, 1920
MAIN_DUR = 72.5; NF = int(MAIN_DUR * FPS)
D = "/home/user/Video-animado-2/simf"
FONT = os.path.join(D, 'assets', 'Poppins-Black.ttf')
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
ORANGE = (255, 122, 26); WHITE = (255, 255, 255)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out_back(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

# ---------------------------------------------------------------- background
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
c0 = np.array([0x14, 0x12, 0x3a], np.float32); c1 = np.array([0x1d, 0x1a, 0x52], np.float32)
r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
g = np.clip(1 - r / 0.75, 0, 1)[..., None]
BG = c0 * (1 - g) + c1 * g
rng = random.Random(5)
STARS = [(rng.uniform(0, W), rng.uniform(0, H * 1.2), rng.uniform(0.8, 2.2), rng.uniform(0.25, 0.7), rng.uniform(0, 6.28), rng.uniform(0.5, 2)) for _ in range(260)]
# vignette
vr = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG = (1 - np.clip((vr - 0.55) / 0.6, 0, 1) ** 1.6 * 0.78)[..., None].astype(np.float32)

def stars_layer(t):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    dy = (t * 4.0) % (H * 1.2)
    for (x, y, s, a, ph, sp) in STARS:
        yy_ = (y + dy) % (H * 1.2) - H * 0.1
        al = a * (0.65 + 0.35 * math.sin(t * sp + ph))
        d.ellipse((x - s, yy_ - s, x + s, yy_ + s), fill=int(255 * al))
    return np.asarray(im, np.float32)[..., None] / 255.0

# ---------------------------------------------------------------- subtitles
words = json.load(open(os.path.join(D, 'words.json')))
KEY = set('''humanos desapareciéramos tierra luces encendidas apagarse oscuras nueva york metro agua túneles inundan
naturaleza raíces asfalto plantas animales chernóbil 40 lobos caballos salvajes osos científicos 100 puentes acero
siglos edificios abajo pirámides miles plástico señales radio espacio tú duraría más mundo fuera imaginar entender'''.split())
def norm(w): return w.lower().strip('¿?¡!.,;:')
chunks = []
chunks_new = []
cur = []
for i, w in enumerate(words):
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    txt = ' '.join(x['w'] for x in cur)
    brk = (w['w'][-1] in '.,?!' or nxt is None or len(cur) >= 3 or len(txt) > 15
           or (nxt and nxt['s'] - w['e'] > 0.3) or (nxt and nxt['w'].startswith('¿')))
    if len(cur) < 4 and nxt and not (w['w'][-1] in '.,?!') and len(txt) + len(nxt['w']) <= 12 and nxt['s'] - w['e'] < 0.3:
        brk = False
    if brk:
        chunks.append(cur); cur = []
# reagrupar la marca: SIGUEME EN / SI EL MUNDO FUERA
flat = []
for c in chunks:
    if any(x['w'] in ('Sígueme', 'Si', 'Mundo', 'Fuera.') and x['s'] > 66 for x in c) or (c and c[0]['s'] > 66.8 and c[0]['s'] < 68.5):
        flat.extend(c)
    else:
        if flat:
            ix = [k for k, x in enumerate(flat) if x['w'] == 'Sígueme'][0]
            if ix > 0: chunks_new.append(flat[:ix])
            chunks_new.append(flat[ix:ix + 2]); chunks_new.append(flat[ix + 2:ix + 6])
            if flat[ix + 6:]: chunks_new.append(flat[ix + 6:])
            flat = []
        chunks_new.append(c)
    if c is chunks[-1] and flat:
        pass
chunks = chunks_new
SUBS = []
for i, c in enumerate(chunks):
    s = c[0]['s'] - 0.05
    e = c[-1]['e'] + 0.25
    if i + 1 < len(chunks): e = min(e if chunks[i + 1][0]['s'] - c[-1]['e'] > 0.3 else chunks[i + 1][0]['s'] - 0.05, chunks[i + 1][0]['s'] - 0.05)
    toks = []
    for x in c:
        w = x['w'].strip('.,;:')
        toks.append((w.upper(), norm(x['w']) in KEY or (x['s'] > 67.4 and x['s'] < 68.5)))
    SUBS.append((s, e, toks))

FS = {}
def fnt(sz):
    if sz not in FS: FS[sz] = ImageFont.truetype(FONT, sz)
    return FS[sz]
SUB_CACHE = {}
def render_sub(toks):
    key = tuple(toks)
    if key in SUB_CACHE: return SUB_CACHE[key]
    sz = 84
    while True:
        f = fnt(sz); sp = sz * 0.28
        ws = [f.getlength(t) for t, _ in toks]
        tot = sum(ws) + sp * (len(ws) - 1)
        if tot < 960 or sz <= 50: break
        sz -= 4
    stroke = max(6, sz // 9)
    pad = 30
    im = Image.new('RGBA', (int(tot) + pad * 2, sz + pad * 2 + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = pad
    for (t, k), w in zip(toks, ws):
        d.text((x, pad), t, font=f, fill=ORANGE if k else WHITE, stroke_width=stroke, stroke_fill=(0, 0, 0))
        x += w + sp
    # soft shadow
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 0.6))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 6)); out.alpha_composite(im)
    SUB_CACHE[key] = out
    return out

SUB_Y = 330  # centro vertical de subtitulos

# ---------------------------------------------------------------- pops (visual bursts)
POPS = [(8.6, 935, 125), (17.06, 935, 125), (17.72, 935, 125), (24.5, 935, 125), (27.3, 935, 125), (46.04, 935, 125),
        (50.46, 935, 125), (56.88, 935, 125),
        (0.35, 540, 1440), (16.1, 540, 1480), (21.0, 540, 1400), (25.6, 540, 1480), (28.2, 540, 1480), (37.2, 540, 600),
        (46.0, 540, 1480), (51.0, 540, 1480), (55.4, 540, 1450), (58.85, 540, 1450), (61.0, 540, 1480),
        (64.25, 540, 1150), (64.55, 540, 1310), (64.85, 540, 1470), (67.0, 540, 1430)]
def draw_pops(d, t):
    for (t0, x, y) in POPS:
        dt = t - t0
        if 0 <= dt < 0.45:
            k = dt / 0.45
            rr = 40 + 160 * (1 - (1 - k) ** 2)
            a = int(255 * (1 - k))
            wdt = max(2, int(10 * (1 - k)))
            d.ellipse((x - rr, y - rr * 0.55, x + rr, y + rr * 0.55), outline=ORANGE + (a,), width=wdt)
            for j in range(8):
                ang = j * math.pi / 4 + 0.3
                r1 = rr * 0.9; r2 = rr * 1.15
                d.line((x + r1 * math.cos(ang), y + r1 * 0.6 * math.sin(ang), x + r2 * math.cos(ang), y + r2 * 0.6 * math.sin(ang)), fill=(255, 255, 255, a), width=wdt)

# ---------------------------------------------------------------- comment CTA with emoji
def make_cta():
    f = fnt(64)
    txt = 'COMENTA TU RESPUESTA'
    tw = f.getlength(txt)
    em = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    try:
        ef = ImageFont.truetype(EMOJI, 109)
        ImageDraw.Draw(em).text((10, 10), '👇', font=ef, embedded_color=True)
        em = em.crop(em.getbbox()).resize((78, 78), Image.LANCZOS)
    except Exception as ex:
        print('emoji fail', ex); em = None
    Wc = int(tw + (100 if em else 0) + 80); Hc = 130
    im = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 10, Wc - 4, Hc - 10), radius=40, fill=(29, 26, 82, 235), outline=ORANGE + (255,), width=6)
    d.text((40, Hc / 2), txt, font=f, anchor='lm', fill=WHITE, stroke_width=6, stroke_fill=(0, 0, 0))
    if em: im.alpha_composite(em, (int(40 + tw + 14), int(Hc / 2 - 39)))
    return im
CTA = make_cta()

# ---------------------------------------------------------------- main loop
def frame(i):
    t = i / FPS
    p = os.path.join(D, 'frames', 'f%04d.png' % i)
    rnd = Image.open(p).convert('RGBA')
    rnd = np.asarray(rnd, np.float32) / 255.0
    st = stars_layer(t)
    bg = BG / 255.0 + st * 0.75
    a = rnd[..., 3:4]
    img = bg * (1 - a) + rnd[..., :3] * a
    # ligera desaturacion (ambiente apagado)
    lum = (img * np.array([0.299, 0.587, 0.114], np.float32)).sum(-1, keepdims=True)
    img = img * 0.88 + lum * 0.12
    img = img * VIG
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGB').convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    draw_pops(d, t)
    im.alpha_composite(ov)
    # CTA
    if 64.9 <= t < 66.9:
        k = ease_out_back((t - 64.9) / 0.4)
        fade = clamp((66.9 - t) / 0.25)
        c = CTA.resize((max(1, int(CTA.width * k)), max(1, int(CTA.height * k))), Image.BILINEAR)
        if fade < 1:
            c.putalpha(c.getchannel('A').point(lambda v: int(v * fade)))
        im.alpha_composite(c, (int(W / 2 - c.width / 2), int(1640 - c.height / 2)))
    # subtitles
    for (s, e, toks) in SUBS:
        if s <= t < e:
            sub = render_sub(toks)
            k = ease_out_back((t - s) / 0.16)
            k = 0.75 + 0.25 * k
            sw, sh_ = int(sub.width * k), int(sub.height * k)
            s2 = sub.resize((sw, sh_), Image.BILINEAR)
            yo = int(12 * (1 - clamp((t - s) / 0.12)))
            im.alpha_composite(s2, (int(W / 2 - sw / 2), int(SUB_Y - sh_ / 2 + yo)))
            break
    # progress bar
    d2 = ImageDraw.Draw(im)
    d2.rectangle((0, 0, W, 12), fill=(10, 9, 30, 200))
    pw = int(W * clamp(t / MAIN_DUR))
    d2.rectangle((0, 0, pw, 12), fill=ORANGE + (255,))
    d2.ellipse((pw - 9, -3, pw + 9, 15), fill=(255, 210, 160, 255))
    out = np.asarray(im.convert('RGB'), np.float32)
    # fundido a negro final
    fb = clamp((t - 71.7) / 0.75)
    if fb > 0: out = out * (1 - fb)
    return out.astype(np.uint8)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        for tt in sys.argv[2:]:
            i = int(float(tt) * FPS)
            Image.fromarray(frame(i)).save('/tmp/comp_%05d.png' % i)
        sys.exit()
    out = os.path.join(D, 'out', 'main_video.mp4')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', str(FPS), out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NF):
        pr.stdin.write(frame(i).tobytes())
        if i % 100 == 0: print('comp', i, flush=True)
    pr.stdin.close(); pr.wait()
    print('done', out)
