import json, sys, os, math, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = '/tmp/claude-0/s/029444807890/scratchpad/w'
FPS = 24
NF = 1373
WD, HT = 1080, 1920
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
RED = (228, 30, 36)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
_fc = {}
def font(sz):
    sz = int(round(sz))
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT, sz)
    return _fc[sz]

def sm(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def back(x):
    x = max(0.0, min(1.0, x)); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

# ---------- background gradient
yy = np.linspace(0, 1, HT)[:, None]
top = np.array([196, 210, 226]); bot = np.array([122, 140, 165])
g = top * (1 - yy) + bot * yy
xx = np.linspace(-1, 1, WD)[None, :]
vign = 1 - 0.10 * (xx ** 2)
BG = Image.fromarray(np.clip(g[:, None, :].repeat(WD, 1) * vign[..., None], 0, 255).astype(np.uint8), 'RGB').convert('RGBA')

# shadow sprite
sp = Image.new('L', (400, 120), 0)
ImageDraw.Draw(sp).ellipse((40, 20, 360, 100), fill=255)
SHADOW = sp.filter(ImageFilter.GaussianBlur(14))

# ---------- subtitles
words = json.load(open(W + '/words2.json'))
KEY = {'freidora', 'horno', 'fríe', 'nada', 'resistencia', 'ventilador', 'caliente', 'velocidad',
       'dorada', 'crujiente', 'espacio', 'lento', 'rápido', 'gana', 'pollo', 'bizcocho', 'rival',
       'parejo', 'usas', 'chiquito'}
def clean(w):
    return re.sub(r'[.,…]', '', w)
def base(w):
    return re.sub(r'[¿?¡!.,…]', '', w).lower()
FUNC = {'y', 'con', 'a', 'el', 'la', 'lo', 'de', 'que', 'se', 'es', 'no', 'si', 'un', 'una', 'unas', 'o', 'en', 'le', 'para', 'por', 'más', 'tiene', 'hace', 'tarda', 'mueve'}
chunks = []
cur = []
i = 0
for i, w in enumerate(words):
    cur.append(w)
    end_punct = w['w'][-1] in '.,?!…'
    nxt_gap = words[i + 1]['s'] - w['e'] if i + 1 < len(words) else 9
    if end_punct or nxt_gap > 0.35 or len(cur) >= 4:
        if not end_punct and nxt_gap <= 0.35 and len(cur) >= 3 and base(cur[-1]['w']) in FUNC:
            carry = [cur.pop()]
            if len(cur) >= 3 and base(cur[-1]['w']) in FUNC:
                carry.insert(0, cur.pop())
            chunks.append(cur); cur = carry
        else:
            chunks.append(cur); cur = []
if cur: chunks.append(cur)
SUBS = []
for i, c in enumerate(chunks):
    s = c[0]['s']
    e = chunks[i + 1][0]['s'] if i + 1 < len(chunks) else c[-1]['e'] + 0.7
    e = min(e, c[-1]['e'] + 0.6)
    SUBS.append((s, e, [(clean(w['w']).upper(), base(w['w']) in KEY) for w in c]))
json.dump([(s, e, ' '.join(t for t, _ in ws)) for s, e, ws in SUBS], open(W + '/subs_check.json', 'w'), ensure_ascii=False, indent=0)

def text_w(txt, f, stroke):
    b = f.getbbox(txt, stroke_width=stroke)
    return b[2] - b[0]

def draw_rich(d, segs, cx, cy, size, fill_default, stroke, stroke_fill, alpha=255, maxw=1000):
    # segs: list of (text, color or None)
    while True:
        f = font(size)
        sp_w = text_w(' ', f, 0)
        widths = [text_w(t, f, stroke) for t, _ in segs]
        gap = sp_w * 1.15 - stroke
        tot = sum(widths) + gap * (len(segs) - 1)
        if tot <= maxw or size < 30: break
        size *= 0.92
    x = cx - tot / 2
    asc, desc = f.getmetrics()
    y = cy - (asc + desc) / 2 + desc * 0.25
    for (t, colr), wdt in zip(segs, widths):
        c = colr or fill_default
        d.text((x, y), t, font=f, fill=(*c, alpha), stroke_width=stroke, stroke_fill=(*stroke_fill, alpha))
        x += wdt + gap
    return size

def subtitle(d, t):
    for s, e, ws in SUBS:
        if s <= t < e:
            k = (t - s) / 0.16
            sc = 0.78 + 0.22 * back(k) if k < 1 else 1.0
            segs = [(w, RED if key else BLACK) for w, key in ws]
            draw_rich(d, segs, WD / 2, 300, 96 * sc, BLACK, 13, WHITE, maxw=1000)
            return

def label(d, t, t0, t1, segs, tpos, anchor, size=66):
    if not (t0 <= t < t1) or anchor is None:
        return
    a = min(1, (t - t0) / 0.25) * min(1, (t1 - t) / 0.2)
    al = int(255 * max(0, a))
    k = back((t - t0) / 0.3)
    ax, ay = anchor[0], anchor[1]
    tx, ty = tpos
    # line from text edge toward anchor
    lk = sm((t - t0) / 0.3)
    ex, ey = tx + (ax - tx) * lk, ty + (ay - ty) * lk
    sy = ty + (42 if ay > ty else -42)
    d.line((tx, sy, ex, ey), fill=(255, 255, 255, al), width=9)
    d.line((tx, sy, ex, ey), fill=(0, 0, 0, al), width=4)
    if lk > 0.95:
        r = 11
        d.ellipse((ax - r, ay - r, ax + r, ay + r), fill=(255, 255, 255, al), outline=(0, 0, 0, al), width=4)
    lines = segs if isinstance(segs[0], list) else [segs]
    n = len(lines)
    for i, ln in enumerate(lines):
        draw_rich(d, ln, tx, ty + (i - (n - 1) / 2) * size * 1.08, size * (0.85 + 0.15 * k), WHITE, 9, BLACK, al, maxw=980)

def rrect(d, box, r, fill, outline=None, w=0):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=w)

def scoreboard(d, t):
    if not (33.94 <= t < 46.1):
        return
    a = min(1, (t - 33.94) / 0.2) * min(1, (46.1 - t) / 0.25)
    al = int(255 * a)
    cy = 505
    rrect(d, (90, cy - 62, 990, cy + 62), 34, (255, 255, 255, al), (0, 0, 0, al), 7)
    o = 1 if t >= 42.14 else 0
    f_pts = 1
    # names
    draw_rich(d, [('FREIDORA', None)], 270, cy, 54, (10, 120, 135), 0, WHITE, al)
    draw_rich(d, [('HORNO', None)], 815, cy, 54, RED, 0, WHITE, al)
    # score with bump
    def bump(t0):
        x = (t - t0) / 0.35
        return 1 + 0.35 * math.sin(math.pi * min(1, max(0, x))) if 0 <= x < 1 else 1
    rrect(d, (445, cy - 52, 635, cy + 52), 22, (20, 20, 24, al))
    draw_rich(d, [(str(f_pts), None)], 490, cy, 70 * bump(33.94), (255, 210, 0), 0, BLACK, al)
    draw_rich(d, [('-', None)], 540, cy, 56, WHITE, 0, BLACK, al)
    draw_rich(d, [(str(o), None)], 590, cy, 70 * bump(42.14), (255, 210, 0), 0, BLACK, al)

def pill_text(d, cx, cy, txt, size, bg, al, fg=WHITE):
    f = font(size)
    w = text_w(txt, f, 0)
    h = size * 1.25
    rrect(d, (cx - w / 2 - 28, cy - h / 2, cx + w / 2 + 28, cy + h / 2), int(h / 2), (*bg, al), (0, 0, 0, al), 6)
    draw_rich(d, [(txt, None)], cx, cy, size, fg, 0, BLACK, al)

def frame(f):
    t = f / FPS
    im = BG.copy()
    A = json.load(open('%s/anch/%05d.json' % (W, f)))
    # shadows
    sh_layer = Image.new('L', (WD, HT), 0)
    for nm in ('f', 'o'):
        bl, br, bc, bf = A[nm + '_bl'], A[nm + '_br'], A[nm + '_bc'], A[nm + '_bf']
        wdt = (br[0] - bl[0]) * 1.35
        hgt = max(12, abs(bf[1] - bc[1]) * 2.6)
        if wdt < 4 or wdt > 5000: continue
        s = SHADOW.resize((max(1, int(wdt)), max(1, int(hgt))))
        sh_layer.paste(s, (int(bc[0] - wdt / 2), int(bc[1] - hgt / 2 + hgt * 0.05)), s) if False else None
        tmp = Image.new('L', (WD, HT), 0)
        tmp.paste(s, (int(bc[0] - wdt / 2), int(bc[1] - hgt / 2)))
        sh_layer = Image.fromarray(np.maximum(np.array(sh_layer), np.array(tmp)))
    dark = Image.new('RGBA', (WD, HT), (30, 38, 55, 255))
    im = Image.composite(dark, im, sh_layer.point(lambda v: int(v * 0.6)))
    r = Image.open('%s/frames/%05d.png' % (W, f)).convert('RGBA')
    im.alpha_composite(r)
    ov = Image.new('RGBA', (WD, HT), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # title 0-2.36
    if t < 2.5:
        a = min(1, t / 0.2) * min(1, (2.5 - t) / 0.2)
        k = back(t / 0.4)
        draw_rich(d, [('¿FREIDORA', None), ('u', None), ('HORNO?', RED)], WD / 2, 1450, 112 * (0.8 + 0.2 * k), WHITE, 12, BLACK, int(255 * a), maxw=1010)
    # labels
    label(d, t, 2.6, 6.1, [('NO', RED), ('FRÍE', None)], (540, 1600), A['fries'], 92)
    label(d, t, 8.28, 12.5, [('RESISTENCIA', RED)], (540, 1610), A['coil'], 80)
    label(d, t, 10.98, 16.6, [('VENTILADOR', RED)], (540, 480), A['fan'], 80)
    label(d, t, 25.6, 31.0, [[('MÁS', None), ('ESPACIO', None), ('=', None)], [('MÁS', None), ('LENTO', RED)]], (540, 1540), A['cavity'], 78)
    scoreboard(d, t)
    if 43.7 <= t < 46.1:
        a = min(1, (t - 43.7) / 0.15) * min(1, (46.1 - t) / 0.25)
        k = back((t - 43.7) / 0.35)
        pill_text(d, 540, 1560, '¡EMPATE!', 100 * (0.7 + 0.3 * k), RED, int(255 * a))
    # final question
    if 49.78 <= t < 54.0:
        a = min(1, (t - 49.78) / 0.2) * min(1, (54.0 - t) / 0.3)
        al = int(255 * a)
        k = back((t - 49.78) / 0.4)
        draw_rich(d, [('¿Y', None), ('TÚ,', None), ('EN', None), ('CUÁL', RED)], WD / 2, 1450, 104 * (0.8 + 0.2 * k), WHITE, 12, BLACK, al)
        draw_rich(d, [('COCINAS', None), ('MÁS?', RED)], WD / 2, 1572, 104 * (0.8 + 0.2 * k), WHITE, 12, BLACK, al)
        for nm, txt, bg, t0 in (('f', 'FREIDORA', (10, 130, 145), 49.9), ('o', 'HORNO', RED, 50.1)):
            if t >= t0:
                kk = back((t - t0) / 0.35)
                bc = A[nm + '_bc']
                pill_text(d, bc[0], bc[1] + 95, txt, 54 * (0.6 + 0.4 * kk), bg, al)
    else:
        pass
    # closing text
    if t >= 54.0:
        a = min(1, (t - 54.05) / 0.35) if t >= 54.05 else 0
        al = int(255 * a)
        draw_rich(d, [('Síguenos', None), ('para', None), ('ver', None)], WD / 2, 1400, 92, WHITE, 11, BLACK, al)
        draw_rich(d, [('más', None), ('cosas…', None)], WD / 2, 1510, 92, WHITE, 11, BLACK, al)
        draw_rich(d, [('por', None), ('dentro.', RED)], WD / 2, 1640, 120, WHITE, 13, BLACK, al)
    if t < 53.95:
        subtitle(d, t)
    im.alpha_composite(ov)
    # fade to black
    if t > 55.9:
        k = sm((t - 55.9) / 1.25)
        im = Image.blend(im, Image.new('RGBA', (WD, HT), (0, 0, 0, 255)), k)
    return im.convert('RGB')

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'still':
        for f in map(int, sys.argv[2:]):
            frame(f).save('%s/still_%05d.png' % (W, f))
        sys.exit()
    out = sys.argv[2]
    if mode == 'preview':
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '24', '-i', '-',
               '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', W + '/mix.f32',
               '-vf', 'scale=540:960', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-c:a', 'aac', '-b:a', '160k', '-shortest', out]
    else:
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '24', '-i', '-',
               '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', W + '/mix.f32',
               '-i', W + '/cierre.mp4',
               '-filter_complex',
               '[0:v]format=yuv420p,setsar=1[v0];'
               '[2:v]fps=24,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v1];'
               '[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];'
               '[2:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo[a1];'
               '[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
               '-map', '[v]', '-map', '[a]',
               '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-r', '24', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(NF):
        p.stdin.write(frame(f).tobytes())
        if f % 100 == 0: print('post', f, flush=True)
    p.stdin.close(); p.wait()
    print('done', p.returncode)
