import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tl

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.environ.get('FR', os.path.join(HERE, 'frames'))
W, H = 1080, 1920
FONT = '/usr/share/fonts/opentype/montserrat/Montserrat-Black.otf'
RED = (232, 28, 36)

# ---------------- background
yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
top = np.array([205, 216, 230], float); bot = np.array([118, 137, 163], float)
g = top[None, None, :] * (1 - yy[..., None]) + bot[None, None, :] * yy[..., None]
rad = np.exp(-((xx ** 2) * 1.2 + ((yy - 0.45) ** 2) * 3.0))[..., None]
BG = np.clip(g + 22 * rad, 0, 255).astype(np.float32)

# ---------------- subtitles
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
SIZES = [4, 2, 4, 3, 3, 2, 4, 4, 2, 3, 3, 4, 2, 3, 3, 3, 3, 3, 4, 3, 3, 4, 3, 3, 2, 3, 3, 3, 3, 4, 3, 4, 2, 3, 3,
         2, 3, 2, 2, 3, 3, 3, 3, 4, 2, 4, 4, 4, 2, 3, 3, 2, 3, 2, 2]
assert sum(SIZES) == len(WORDS), (sum(SIZES), len(WORDS))
KEYS = {'DIENTES', 'DIENTE', 'DIENTECITOS', 'GANCHITO', 'HUEQUITO', 'CARRO', 'CUÑA', 'TOPE', 'TOPES'}
def fixw(w):
    lw = w.lower()
    if lw.startswith('síper') or lw.startswith('siper'): return 'zíper' + w[5:], False
    if lw in ('ye', 'ye.', 'ye,'): return 'Y' + w[2:], True
    return w, False
CHUNKS = []
k = 0
for n in SIZES:
    ws = WORDS[k:k + n]; k += n
    toks = []
    for w, s, e in ws:
        txt, isy = fixw(w)
        up = txt.upper()
        core = ''.join(ch for ch in up if ch.isalpha() or ch in 'ÑÁÉÍÓÚÜ')
        toks.append((up, isy or core in KEYS))
    CHUNKS.append(dict(t0=ws[0][1] - 0.06, t1=ws[-1][2], toks=toks))
for a, b in zip(CHUNKS, CHUNKS[1:]):
    a['t1'] = min(b['t0'] - 0.01, a['t1'] + 0.5) if b['t0'] - a['t1'] > 0.6 else b['t0'] - 0.01
CHUNKS[-1]['t1'] = tl.DUR

_fcache = {}
def font(sz):
    if sz not in _fcache: _fcache[sz] = ImageFont.truetype(FONT, sz)
    return _fcache[sz]

def text_img(tokens, size, fill, keyfill, stroke, sfill, maxw=980):
    """tokens: [(text, iskey)] -> RGBA image, wrapped"""
    f = font(size)
    sp = f.getlength(' ')
    lines = [[]]; lw = 0
    for t, kk in tokens:
        wl = f.getlength(t)
        if lines[-1] and lw + sp + wl > maxw - 2 * stroke:
            lines.append([]); lw = 0
        lines[-1].append((t, kk, wl)); lw += (sp if lw else 0) + wl
    asc, desc = f.getmetrics(); lh = int((asc + desc) * 1.02)
    widths = [sum(x[2] for x in l) + sp * (len(l) - 1) for l in lines]
    iw = int(max(widths) + 2 * stroke + 8); ih = int(lh * len(lines) + 2 * stroke + 8)
    im = Image.new('RGBA', (iw, ih), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for li, l in enumerate(lines):
        x = (iw - widths[li]) / 2; y = stroke + 4 + li * lh
        for t, kk, wl in l:
            d.text((x, y), t, font=f, fill=keyfill if kk else fill, stroke_width=stroke, stroke_fill=sfill)
            x += wl + sp
    return im

SUBIMG = [None] * len(CHUNKS)
def sub_img(i):
    if SUBIMG[i] is None:
        im = text_img(CHUNKS[i]['toks'], 88, (12, 12, 12), RED, 13, (255, 255, 255))
        # soft halo
        a = im.split()[3].filter(ImageFilter.GaussianBlur(6))
        halo = Image.new('RGBA', im.size, (255, 255, 255, 0)); halo.putalpha(a.point(lambda v: min(255, int(v * 0.9))))
        base = Image.new('RGBA', (im.width + 30, im.height + 30), (0, 0, 0, 0))
        base.alpha_composite(halo, (15, 15)); base.alpha_composite(im, (15, 15))
        SUBIMG[i] = base
    return SUBIMG[i]

def pop(x):  # 0..1 progress -> scale
    if x >= 1: return 1.0
    if x < 0.6: return 0.55 + (1.1 - 0.55) * (x / 0.6)
    return 1.1 - 0.1 * ((x - 0.6) / 0.4)

# ---------------- labels
LABELS = [
    # text tokens, t0, t1, anchors, offset
    ([('CINTA', False)], 5.45, 8.0, ['cinta'], (170, -330)),
    ([('DIENTES', True)], 8.25, 12.4, ['dientes'], (-60, -330)),
    ([('GANCHITO', True)], 17.3, 18.45, ['ganchito'], (-120, -330)),
    ([('HUEQUITO', True)], 18.5, 19.55, ['huequito'], (120, 300)),
    ([('CARRO', True)], 20.8, 24.0, ['carro'], (-150, -300)),
    ([('CANAL EN', False), ('Y', True)], 24.1, 26.2, ['yfloor'], (60, 330)),
    ([('CUÑA', True)], 37.25, 40.2, ['cuna'], (-250, -250)),
    ([('TOPE', True)], 41.15, 42.65, ['tope_b'], (-230, -300)),
    ([('TOPES', True)], 44.0, 45.65, ['tope_tl', 'tope_tr'], (0, 520)),
]
LBIMG = {}
def lab_img(i):
    if i not in LBIMG:
        LBIMG[i] = text_img(LABELS[i][0], 74, (255, 255, 255), RED, 9, (0, 0, 0))
    return LBIMG[i]

def draw_line(d, p, q, w):
    d.line([p, q], fill=(0, 0, 0, 255), width=w + 6)
    d.line([p, q], fill=(255, 255, 255, 255), width=w)

def composite(f):
    t = f / tl.FPS
    b = np.asarray(Image.open(os.path.join(FR, 'b_%04d.png' % f)).convert('RGBA')).astype(np.float32)
    idm = np.asarray(Image.open(os.path.join(FR, 'i_%04d.png' % f)).convert('RGBA'))
    an = json.load(open(os.path.join(FR, 'a_%04d.json' % f)))
    al = b[..., 3:4] / 255.0
    # shadow
    sa = Image.fromarray((al[..., 0] * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    sa = sa.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    sh = np.asarray(sa).astype(np.float32)[..., None] / 255.0
    sh = np.roll(np.roll(sh, 34, axis=0), 22, axis=1) * 0.30
    out = BG * (1 - sh) + np.array([40, 50, 70], np.float32) * sh
    out = out * (1 - al) + b[..., :3] * al
    # outlines from id pass
    ida = idm[..., 3] > 127
    q = idm[..., :3].astype(np.int16) // 25
    key = (q[..., 0].astype(np.int32) * 1000 + q[..., 1] * 30 + q[..., 2]).astype(np.int32)
    key = np.where(ida, key, -1)
    e = np.zeros((H, W), bool)
    dx = key[:, 1:] != key[:, :-1]; e[:, 1:] |= dx; e[:, :-1] |= dx
    dy = key[1:, :] != key[:-1, :]; e[1:, :] |= dy; e[:-1, :] |= dy
    em = Image.fromarray((e * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    ea = np.clip(np.asarray(em).astype(np.float32) / 255.0 * 1.6, 0, 1)[..., None] * 0.92
    out = out * (1 - ea) + np.array([14, 14, 18], np.float32) * ea
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert('RGBA')
    # labels
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i, (toks, t0, t1, anchors, off) in enumerate(LABELS):
        if not (t0 <= t <= t1): continue
        pts = [an[a] for a in anchors if a in an]
        if not pts: continue
        prog = (t - t0) / 0.28; sc = pop(prog)
        fo = min(1.0, (t1 - t) / 0.2)
        ax = sum(p[0] for p in pts) / len(pts); ay = sum(p[1] for p in pts) / len(pts)
        li = lab_img(i)
        lx = min(max(ax + off[0], li.width / 2 + 20), W - li.width / 2 - 20)
        ly = min(max(ay + off[1], 560), H - 140)
        lineprog = min(1.0, prog * 1.4)
        for p in pts:
            q = (p[0] + (lx - p[0]) * lineprog, p[1] + (ly - p[1]) * lineprog)
            draw_line(d, (p[0], p[1]), q, 5)
            r = 11
            d.ellipse([p[0] - r - 3, p[1] - r - 3, p[0] + r + 3, p[1] + r + 3], fill=(0, 0, 0, 255))
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(255, 255, 255, 255))
        if prog > 0.15:
            s2 = sc * min(1, (prog - 0.15) / 0.5 + 0.3)
            s2 = max(0.05, min(s2, 1.1))
            im = li.resize((max(1, int(li.width * s2)), max(1, int(li.height * s2))), Image.LANCZOS)
            if fo < 1:
                a = im.split()[3].point(lambda v: int(v * max(fo, 0))); im.putalpha(a)
            ov.alpha_composite(im, (int(lx - im.width / 2), int(ly - im.height / 2)))
    # subtitles
    for i, c in enumerate(CHUNKS):
        if c['t0'] <= t < c['t1']:
            si = sub_img(i); sc = pop((t - c['t0']) / 0.17)
            im = si if sc == 1.0 else si.resize((int(si.width * sc), int(si.height * sc)), Image.LANCZOS)
            ov.alpha_composite(im, (int(W / 2 - im.width / 2), int(290 - im.height / 2)))
    img.alpha_composite(ov)
    fd = tl.fade(t)
    arr = np.asarray(img.convert('RGB')).astype(np.float32)
    if fd > 0: arr = arr * (1 - fd)
    return np.clip(arr, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        od = sys.argv[2]; os.makedirs(od, exist_ok=True)
        for a in sys.argv[3:]:
            f = int(a)
            Image.fromarray(composite(f)).save(os.path.join(od, 'c_%04d.png' % f))
    elif sys.argv[1] == 'pipe':
        a, b = int(sys.argv[2]), int(sys.argv[3])
        out = sys.stdout.buffer
        for f in range(a, b + 1):
            out.write(composite(f).tobytes())
            if f % 48 == 0: print('comp', f, file=sys.stderr, flush=True)
