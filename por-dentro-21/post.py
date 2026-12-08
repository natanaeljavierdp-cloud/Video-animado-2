import numpy as np, cv2, json, sys, os, math, glob
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 24
proj = {}
for pf in glob.glob(f'{D}/proj_*.json'):
    proj.update({int(k): v for k, v in json.load(open(pf)).items()})
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'

def hexc(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], np.float32)/255
NAVY, STEEL = hexc('#0F1724'), hexc('#1E2A3D')
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
gy = (yy/H)[..., None]
BG = NAVY*(1-gy)*1.0 + STEEL*gy
BG = BG*(1-0.35*(gy-0.5)**2)    # subtle
rr = np.sqrt(((xx-W/2)/(W/2))**2 + ((yy-H/2)/(H/2))**2)
VIG = (1 - 0.62*np.clip(rr/1.25, 0, 1)**2.3)[..., None]

def clamp(x, a=0., b=1.): return max(a, min(b, x))
def seg(t, a, b): return clamp((t-a)/(b-a))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def back_out(x, s=2.0):
    x = clamp(x)-1; return x*x*((s+1)*x+s)+1
def screen(a, b): return 1-(1-a)*(1-np.clip(b, 0, 1))

def rays(mask, src, strength):
    small = cv2.resize(mask, (W//4, H//4), interpolation=cv2.INTER_AREA)
    small = np.clip(small*1.4-0.15, 0, 1)
    cx, cy = src[0]*W/4, (1-src[1])*H/4
    acc = np.zeros_like(small)
    N = 22
    for i in range(N):
        s = 1 - 0.45*i/N
        M = np.float32([[s, 0, cx*(1-s)], [0, s, cy*(1-s)]])
        acc += cv2.warpAffine(small, M, (W//4, H//4), flags=cv2.INTER_LINEAR)*(1-i/N)
    acc /= N*0.5
    acc = cv2.GaussianBlur(acc, (0, 0), 3)
    return cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)*strength

def glow(mask):
    small = cv2.resize(mask, (W//2, H//2), interpolation=cv2.INTER_AREA)
    g = 0.9*cv2.GaussianBlur(small, (0, 0), 3) + 0.7*cv2.GaussianBlur(small, (0, 0), 10) + 0.55*cv2.GaussianBlur(small, (0, 0), 32)
    return cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)

# ---------- text
_cache = {}
def word_img(word, size, fill, stroke):
    k = (word, size, fill)
    if k in _cache: return _cache[k]
    f = ImageFont.truetype(FONT, size)
    l, _, r, _ = f.getbbox(word, stroke_width=stroke)
    _, t, _, b = f.getbbox('ÁÉgj¿?', stroke_width=stroke)
    im = Image.new('RGBA', (r-l+stroke*2+8, b-t+stroke*2+8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((-l+stroke+4, -t+stroke+4), word, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    _cache[k] = im
    return im

LINES = [['¿Tú', 'cuántas'], ['preguntas'], ['le', 'haces', 'a', 'la', 'IA'], ['al', 'día?']]
SIZE, STROKE = 108, 12
f_ = ImageFont.truetype(FONT, SIZE)
SP = int(SIZE*0.26)
layout = []
yline = 150
for line in LINES:
    ws = [word_img(w, SIZE, (255, 205, 0, 255) if w == 'IA' else (255, 255, 255, 255), STROKE) for w in line]
    tot = sum(w.width for w in ws) + SP*(len(ws)-1) - 2*(STROKE+4)*(len(ws)-1)
    x = (W - tot)//2
    for w, im in zip(line, ws):
        layout.append((w, x, yline, im))
        x += im.width - 2*(STROKE+4) + SP
    yline += int(SIZE*1.08)
assert max(x for _, x, _, _ in layout) < W

def draw_title(img, t):
    T0 = 8.35
    if t < T0: return
    for i, (w, x, y, im) in enumerate(layout):
        u = seg(t, T0 + i*0.075, T0 + i*0.075 + 0.28)
        if u <= 0: continue
        s = 0.55 + 0.45*back_out(u, 2.4)
        a = smooth(u*2)
        wi = im.resize((max(1, int(im.width*s)), max(1, int(im.height*s))), Image.LANCZOS)
        if a < 1:
            al = np.array(wi.getchannel('A'), np.float32)*a
            wi.putalpha(Image.fromarray(al.astype(np.uint8)))
        cx, cy = x + im.width/2, y + im.height/2 + (1-a)*25
        img.alpha_composite(wi, (int(cx - wi.width/2), int(cy - wi.height/2)))

def draw_label(img, t, f):
    a_line = seg(t, 6.75, 7.05); a_txt = smooth(seg(t, 6.95, 7.2)); out = 1 - smooth(seg(t, 7.9, 8.12))
    if a_line <= 0 or out <= 0 or f not in proj: return
    p = proj[f]['die']
    ax, ay = p[0]*W, (1-p[1])*H
    im0 = word_img('GPU', 104, (255, 205, 0, 255), 11)
    ly = ay + 200
    rx = ax - 230
    if rx - im0.width < 50: rx = 50 + im0.width
    lx = rx + 14
    d = ImageDraw.Draw(img)
    al = int(255*out)
    # line: anchor -> elbow -> label
    ex, ey = lx + 40, ly
    pts = [(ax, ay), (ex, ey), (lx - 10, ly)]
    # progressive draw
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); tot = L1+L2
    s = a_line*tot
    if s <= L1:
        q = s/L1; e = (ax+(ex-ax)*q, ay+(ey-ay)*q); seglist = [pts[0], e]
    else:
        q = (s-L1)/L2; e = (ex+(pts[2][0]-ex)*q, ey); seglist = [pts[0], pts[1], e]
    for wdt, colr in ((7, (0, 0, 0, al)), (3, (255, 255, 255, al))):
        d.line(seglist, fill=colr, width=wdt, joint='curve')
    r = 9
    d.ellipse((ax-r-3, ay-r-3, ax+r+3, ay+r+3), fill=(0, 0, 0, al))
    d.ellipse((ax-r, ay-r, ax+r, ay+r), fill=(255, 205, 0, al))
    if a_txt > 0:
        im = word_img('GPU', 104, (255, 205, 0, 255), 11)
        s_ = 0.7 + 0.3*back_out(a_txt)
        wi = im.resize((int(im.width*s_), int(im.height*s_)), Image.LANCZOS)
        A = np.array(wi.getchannel('A'), np.float32)*a_txt*out
        wi.putalpha(Image.fromarray(A.astype(np.uint8)))
        img.alpha_composite(wi, (int(lx - wi.width - 4), int(ly - wi.height/2)))

def process(f):
    t = f/FPS
    b = cv2.imread(f'{D}/beauty/f{f:04d}.png', cv2.IMREAD_UNCHANGED)[..., [2, 1, 0, 3]].astype(np.float32)/255
    m = cv2.imread(f'{D}/mask/f{f:04d}.png', cv2.IMREAD_UNCHANGED)[..., [2, 1, 0]].astype(np.float32)/255
    src = proj.get(f, {'src': [0.5, 0.55, 1]})['src']
    # background with light behind objects
    sx, sy = src[0]*W, (1-src[1])*H
    if src[2] < 0: sx, sy = W/2, H*0.4
    sx = np.clip(sx, -200, W+200); sy = np.clip(sy, -200, H+200)
    back = np.exp(-(((xx-sx)/700)**2 + ((yy-sy)/620)**2))[..., None]
    bg = BG + back*np.array([0.10, 0.20, 0.27], np.float32)
    a = b[..., 3:4]
    c = b[..., :3]*a + bg*(1-a)
    # neon restore + glow
    c = screen(c, m*0.85)
    c = screen(c, glow(m)*0.75)
    # light rays from the light behind
    rs = 0.55
    c = screen(c, rays(m, src if src[2] > 0 else [0.5, 0.6], rs)*np.array([0.55, 0.85, 1.0], np.float32))
    # vignette + grain
    c = c*VIG
    rng = np.random.default_rng(f)
    g = rng.normal(0, 1, (H//2, W//2)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    c = np.clip(c + g*0.016, 0, 1)
    img = Image.fromarray((c*255+0.5).astype(np.uint8)).convert('RGBA')
    draw_label(img, t, f)
    draw_title(img, t)
    img.convert('RGB').save(f'{D}/post/f{f:04d}.png', compress_level=1)

if __name__ == '__main__':
    a0, a1, st = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for f in range(a0, a1+1, st):
        if os.path.exists(f'{D}/beauty/f{f:04d}.png'):
            process(f); print('post', f, flush=True)
