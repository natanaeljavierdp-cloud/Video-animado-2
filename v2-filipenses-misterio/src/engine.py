import numpy as np, json, math
from PIL import Image, ImageDraw, ImageFilter
from common import *

_img_cache = {}


def get_img(name):
    """returns list of mip levels (PIL RGBa)"""
    if name not in _img_cache:
        im = load(name).convert('RGBA').convert('RGBa')
        levels = [im]
        while min(levels[-1].size) > 256 and len(levels) < 5:
            p = levels[-1]
            levels.append(p.resize((p.size[0] // 2, p.size[1] // 2), Image.BOX))
        _img_cache[name] = levels
    return _img_cache[name]


def mips_of(im):
    if im.mode != 'RGBa':
        im = im.convert('RGBA').convert('RGBa')
    levels = [im]
    while min(levels[-1].size) > 256 and len(levels) < 5:
        p = levels[-1]
        levels.append(p.resize((p.size[0] // 2, p.size[1] // 2), Image.BOX))
    return levels


class Cam:
    def __init__(self, x=0.0, y=0.0, z=0.0, roll=0.0, zoom=1.0, focus=2.0, aperture=1.0, keystone=0.0):
        self.x, self.y, self.z, self.roll, self.zoom = x, y, z, roll, zoom
        self.focus, self.aperture, self.keystone = focus, aperture, keystone


def handheld(t, amp=1.0, seed=0):
    a = seed * 1.7
    dx = (5.0 * math.sin(0.9 * t + a) + 2.5 * math.sin(2.3 * t + 2 * a) + 1.0 * math.sin(5.1 * t + a)) * amp
    dy = (4.0 * math.sin(0.7 * t + 3 * a) + 2.0 * math.sin(1.9 * t + a) + 0.8 * math.sin(4.7 * t)) * amp
    dr = (0.25 * math.sin(0.5 * t + a) + 0.12 * math.sin(1.7 * t + 2 * a)) * amp
    return dx, dy, dr


def layer_matrix(cam, d, sx, sy, k, iw, ih, rot=0.0, squash=1.0, lscale=1.0):
    """3x3 mapping image px -> screen px"""
    f = 1.0 / max(d - cam.z, 0.05)
    s = k * d * f * cam.zoom * lscale
    # image local: center, rotate, squash
    T0 = np.array([[1, 0, -iw / 2], [0, 1, -ih / 2], [0, 0, 1]], np.float64)
    c, si = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    R0 = np.array([[c, -si, 0], [si, c, 0], [0, 0, 1]], np.float64)
    Q = np.diag([1, squash, 1]).astype(np.float64)
    S = np.diag([s, s, 1])
    # world offset (screen px at cam z=0 scaled)
    ox = (sx * d - cam.x) * f * cam.zoom
    oy = (sy * d - cam.y) * f * cam.zoom
    T1 = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]], np.float64)
    cr, sr = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
    R = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]], np.float64)
    K = np.array([[1, 0, 0], [0, 1, 0], [0, cam.keystone, 1]], np.float64)
    C = np.array([[1, 0, W / 2], [0, 1, H / 2], [0, 0, 1]], np.float64)
    M = C @ K @ R @ T1 @ S @ Q @ R0 @ T0
    return M, s


def project(cam, d, sx, sy):
    f = 1.0 / max(d - cam.z, 0.05)
    ox = (sx * d - cam.x) * f * cam.zoom
    oy = (sy * d - cam.y) * f * cam.zoom
    cr, sr = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
    x = cr * ox - sr * oy
    y = sr * ox + cr * oy
    w = cam.keystone * y + 1
    return W / 2 + x / w, H / 2 + y / w, f * cam.zoom * d


def defocus(cam, d):
    f1 = 1.0 / max(d - cam.z, 0.05)
    f2 = 1.0 / max(cam.focus - cam.z, 0.05)
    return min(60.0, 26.0 * cam.aperture * abs(f1 - f2) * 2.0)


def place(levels, M, s, blur, alpha=1.0):
    blur = float(blur); s = float(s)
    """returns (array premult HxWx4 for bbox region, (x0,y0)) or None"""
    iw, ih = levels[0].size
    corners = np.array([[0, 0, 1], [iw, 0, 1], [iw, ih, 1], [0, ih, 1]], np.float64).T
    pc = M @ corners
    pc = pc[:2] / pc[2]
    pad = int(blur * 2.5) + 2
    x0 = int(max(0, math.floor(pc[0].min()) - pad)); x1 = int(min(W, math.ceil(pc[0].max()) + pad))
    y0 = int(max(0, math.floor(pc[1].min()) - pad)); y1 = int(min(H, math.ceil(pc[1].max()) + pad))
    if x1 <= x0 or y1 <= y0:
        return None
    lvl = 0
    while lvl + 1 < len(levels) and s * (2 ** (lvl + 1)) < 1.15:
        lvl += 1
    im = levels[lvl]
    sc = 2 ** lvl
    Ml = M @ np.diag([sc, sc, 1])
    Ml = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]]) @ Ml
    Mi = np.linalg.inv(Ml)
    Mi = Mi / Mi[2, 2]
    out = im.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, tuple(Mi.flatten()[:8]), Image.BICUBIC)
    if blur > 0.6:
        if blur > 6:
            f = 4 if blur > 16 else 2
            sm = out.resize((max(1, out.size[0] // f), max(1, out.size[1] // f)), Image.BOX)
            sm = sm.filter(ImageFilter.GaussianBlur(blur / f))
            out = sm.resize(out.size, Image.BILINEAR)
        else:
            out = out.filter(ImageFilter.GaussianBlur(blur))
    arr = np.asarray(out, np.float32) * (alpha / 255.0)
    return arr, (x0, y0)


class Frame:
    def __init__(self):
        self.A = np.zeros((H, W, 3), np.float32)      # albedo (premult over black)
        self.E = np.zeros((H, W, 3), np.float32)      # emission
        self.cov = np.zeros((H, W), np.float32)

    def add_layer(self, levels, cam, d, sx=0, sy=0, k=1.0, alpha=1.0, emissive=False, rot=0.0, squash=1.0,
                  blur_extra=0.0, lscale=1.0, gain=1.0, occlude=True):
        if d - cam.z < 0.12:
            return
        iw, ih = levels[0].size
        M, s = layer_matrix(cam, d, sx, sy, k, iw, ih, rot, squash, lscale)
        blur = float(defocus(cam, d) + blur_extra)
        r = place(levels, M, s, blur, alpha)
        if r is None:
            return
        arr, (x0, y0) = r
        h, w = arr.shape[:2]
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        a = arr[..., 3:4]
        if emissive:
            self.E[sl] += arr[..., :3] * gain
        else:
            self.A[sl] = self.A[sl] * (1 - a) + arr[..., :3] * gain
            if occlude:
                self.E[sl] *= (1 - a)
            self.cov[sl] = self.cov[sl] * (1 - a[..., 0]) + a[..., 0]
        return M


# ---------------- lighting ----------------
_grid = None


def light_map(lights, ambient, scale=4):
    global _grid
    h, w = H // scale, W // scale
    if _grid is None:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        _grid = (xx * scale, yy * scale)
    xx, yy = _grid
    Lm = np.ones((h, w, 3), np.float32) * np.array(ambient, np.float32)
    for (lx, ly, R, col, inten) in lights:
        r2 = ((xx - lx) ** 2 + (yy - ly) ** 2) / (R * R)
        fall = 1.0 / (1.0 + 2.2 * r2) ** 1.25
        Lm += fall[..., None] * (np.array(col, np.float32) * inten)
    im = Image.fromarray(np.clip(Lm * 40, 0, 255).astype(np.uint8), 'RGB').resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32) / 40.0


# ---------------- effects ----------------
_smoke = None


def smoke_tex():
    global _smoke
    if _smoke is None:
        _smoke = np.load(f'{CACHE}/smoke.npy').astype(np.float32)
    return _smoke


def smoke_field(t, sx=12, sy=-22, scale=1.0, off=(0, 0)):
    s = smoke_tex()
    n = s.shape[0]
    hh, ww = H // 4, W // 4
    oy = int((t * sy + off[1]) % n); ox = int((t * sx + off[0]) % n)
    ys = (np.arange(hh) * scale + oy).astype(int) % n
    xs = (np.arange(ww) * scale + ox).astype(int) % n
    a = s[np.ix_(ys, xs)]
    ys2 = (np.arange(hh) * scale * 0.6 + oy * 0.5 + 300).astype(int) % n
    xs2 = (np.arange(ww) * scale * 0.6 - ox * 0.7 + 200).astype(int) % n
    b = s[np.ix_(ys2, xs2)]
    f = a * 0.6 + b * 0.4
    im = Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return np.asarray(im, np.float32) / 255


def flicker(t, seed=0):
    a = seed * 3.1
    v = 1.0 + 0.07 * math.sin(11.3 * t + a) + 0.05 * math.sin(17.9 * t + 2 * a) + 0.04 * math.sin(29.7 * t + a) + 0.03 * math.sin(6.1 * t)
    return v


def draw_flame(frame, x, y, size, t, seed=0, intensity=1.0, glow=True):
    """flame tip anchored at wick (x,y) screen; size = flame height px"""
    x, y, size, t = float(x), float(y), float(size), float(t)
    if size < 2:
        return
    S = int(size * 3.2)
    S = max(S, 8)
    cx, cy = S / 2, S * 0.78
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    a = seed * 2.3
    sway = 0.10 * math.sin(3.1 * t + a) + 0.06 * math.sin(7.7 * t + a) + 0.03 * math.sin(13.0 * t)
    stretch = 1 + 0.08 * math.sin(9.3 * t + a) + 0.05 * math.sin(15.1 * t)
    v = (cy - yy) / (size * stretch)            # 0 at wick, 1 at tip
    u = (xx - cx) / size - sway * np.clip(v, 0, 1) ** 2
    width = 0.20 * np.clip(v + 0.15, 0, None) ** 0.5 * np.clip(1.05 - v, 0, None) ** 0.8 * 1.4
    d = np.abs(u) / (width + 1e-4)
    shape = np.clip(1 - d, 0, 1) * (v > -0.12)
    core = np.clip(1 - d * 1.6, 0, 1) * np.clip(1 - np.abs(v - 0.28) * 2.6, 0, 1)
    blue = np.clip(1 - d, 0, 1) * np.exp(-((v + 0.02) / 0.07) ** 2) * 0.6
    col = (shape[..., None] ** 0.7 * np.array([1.0, 0.55, 0.16]) * 1.4 +
           core[..., None] * np.array([1.0, 0.95, 0.8]) * 2.0 +
           blue[..., None] * np.array([0.2, 0.35, 1.0]))
    col *= intensity
    img = Image.fromarray(np.clip(col / 3 * 255, 0, 255).astype(np.uint8), 'RGB').filter(ImageFilter.GaussianBlur(max(0.5, size * 0.03)))
    arr = np.asarray(img, np.float32) / 255 * 3
    x0, y0 = int(x - cx), int(y - cy)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if xb > xa and yb > ya:
        frame.E[ya:yb, xa:xb] += arr[ya - y0:yb - y0, xa - x0:xb - x0]
    if glow:
        add_glow(frame, x, y - size * 0.4, size * 2.2, np.array([1.0, 0.62, 0.25]) * 0.55 * intensity)
        add_glow(frame, x, y - size * 0.4, size * 7, np.array([1.0, 0.55, 0.2]) * 0.16 * intensity)


def add_glow(frame, x, y, R, col):
    x, y, R = float(x), float(y), float(R)
    R = max(R, 2)
    x0, x1 = int(max(0, x - 3 * R)), int(min(W, x + 3 * R))
    y0, y1 = int(max(0, y - 3 * R)), int(min(H, y + 3 * R))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    r2 = ((xx - x) ** 2 + (yy - y) ** 2) / (R * R)
    g = np.exp(-r2 * 1.2) + 0.25 / (1 + r2 * 3)
    frame.E[y0:y1, x0:x1] += g[..., None] * np.array(col, np.float32)


def lens_flare(frame, x, y, strength=1.0):
    if strength <= 0.01:
        return
    # horizontal anamorphic streak
    y0, y1 = int(max(0, y - 40)), int(min(H, y + 40))
    if y1 > y0:
        yy = np.arange(y0, y1, dtype=np.float32)[:, None]
        xx = np.arange(W, dtype=np.float32)[None, :]
        st = np.exp(-((yy - y) / 5) ** 2) * np.exp(-np.abs(xx - x) / 260)
        frame.E[y0:y1] += st[..., None] * np.array([1.0, 0.7, 0.35]) * 0.35 * strength
    # ghosts along axis through center
    cx, cy = W / 2, H / 2
    for k, (p, r, c) in enumerate(((-0.4, 40, (0.6, 0.45, 0.2)), (-0.8, 70, (0.3, 0.35, 0.5)), (0.35, 25, (0.7, 0.5, 0.25)), (-1.2, 110, (0.25, 0.2, 0.12)))):
        gx = cx + (x - cx) * p; gy = cy + (y - cy) * p
        add_glow(frame, gx, gy, r, np.array(c) * 0.12 * strength)


class Dust:
    def __init__(self, n=260, seed=0, spread=(1600, 2400), depth=(0.8, 4.0)):
        rng = np.random.default_rng(seed)
        self.p = np.stack([rng.uniform(-spread[0] / 2, spread[0] / 2, n), rng.uniform(-spread[1] / 2, spread[1] / 2, n),
                           rng.uniform(depth[0], depth[1], n)], 1)
        self.ph = rng.uniform(0, 6.28, (n, 3))
        self.sz = rng.uniform(0.6, 1.6, n)

    def draw(self, frame, cam, t, Lm, gain=1.0, color=(1.0, 0.8, 0.45)):
        img = Image.new('L', (W // 2, H // 2), 0)
        dr = ImageDraw.Draw(img)
        for i, (x, y, d) in enumerate(self.p):
            x2 = x + 30 * math.sin(0.21 * t + self.ph[i, 0]) + 8 * t
            y2 = y + 40 * math.sin(0.17 * t + self.ph[i, 1]) - 6 * t
            if d - cam.z < 0.2:
                continue
            sxp, syp, sc = project(cam, d, x2 / d * 1.0, y2 / d * 1.0)
            if not (-50 < sxp < W + 50 and -50 < syp < H + 50):
                continue
            coc = defocus(cam, d)
            r = (1.2 * self.sz[i] * sc / d + coc * 0.5) / 2
            r = min(r, 18)
            tw = 0.6 + 0.4 * math.sin(2.0 * t + self.ph[i, 2])
            v = int(np.clip(255 * tw / (1 + coc * 0.12), 0, 255))
            dr.ellipse([sxp / 2 - r, syp / 2 - r, sxp / 2 + r, syp / 2 + r], fill=v)
        arr = np.asarray(img.filter(ImageFilter.GaussianBlur(0.8)).resize((W, H), Image.BILINEAR), np.float32) / 255
        lum = Lm.mean(-1, keepdims=True)
        frame.E += arr[..., None] * np.array(color) * np.clip(lum - 0.15, 0, 3) * 0.55 * gain


_grain = None


def grain(idx):
    global _grain
    if _grain is None:
        rng = np.random.default_rng(5)
        _grain = []
        for k in range(6):
            g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
            g = np.asarray(Image.fromarray(g, 'F').resize((W, H), Image.BILINEAR))
            _grain.append(g)
    return _grain[idx % 6]


_vig = None


def vignette():
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
        _vig = np.clip(1 - 0.62 * r ** 2.2, 0.12, 1)[..., None]
    return _vig


def finish(frame, Lm, idx, exposure=1.0, desat=0.0, flash=0.0, vig=1.0):
    img = frame.A * Lm + frame.E
    img = img * exposure * 1.2
    # filmic tonemap
    img = 1 - np.exp(-img * 1.35)
    # grade: shadows to navy, highlights warm
    lum = img.mean(-1, keepdims=True)
    img = img + NAVY * 0.85 * np.clip(1 - lum * 3.0, 0, 1) ** 2
    img = img * (1 + np.array([0.05, 0.0, -0.06]) * np.clip(lum * 2 - 0.4, 0, 1))
    if desat > 0:
        img = img * (1 - desat) + lum * desat
    v = vignette()
    img = img * (1 - (1 - v) * vig)
    img = img + flash * np.array([1.0, 0.9, 0.75])
    img = img + grain(idx)[..., None] * 0.018
    return np.clip(img, 0, 1)


# ---------------- silhouettes ----------------
POSES = {
    'stand': dict(head=(30, -905), neck=(14, -818), sh=(4, -784), el=(14, -592), ha=(24, -410), hip=(0, -480), kn=(10, -250), an=(0, -36), toe=(78, -12)),
    'seat': dict(head=(-44, -548), neck=(-82, -478), sh=(-100, -452), el=(40, -326), ha=(160, -268), hip=(-130, -70), kn=(80, -300), an=(158, -36), toe=(230, -14)),
    'write': dict(head=(132, -874), neck=(76, -816), sh=(54, -790), el=(178, -606), ha=(340, -560), hip=(0, -430), kn=(200, -440), an=(214, -40), toe=(280, -18)),
}


def lerp_pose(a, b, t):
    return {k: (a[k][0] + (b[k][0] - a[k][0]) * t, a[k][1] + (b[k][1] - a[k][1]) * t) for k in a}


def draw_figure(pose, size=1200, quill=False, rim_dir=(1, -0.3), rim2_dir=None, scale=1.0):
    """returns (albedo RGBA, rim emission RGBA, anchor offset) canvas of size x size*1.1; origin (feet) at bottom center"""
    S = 2
    Wc, Hc = int(size * 1.1), int(size * 1.1)
    sc = size / 1000.0 * scale * S
    ox, oy = Wc * S / 2, Hc * S * 0.93
    im = Image.new('L', (Wc * S, Hc * S), 0)
    d = ImageDraw.Draw(im)
    P = {k: (ox + v[0] * sc, oy + v[1] * sc) for k, v in pose.items()}

    def limb(a, b, w):
        d.line([P[a], P[b]], fill=255, width=int(w * sc))
        r = w * sc / 2
        for q in (P[a], P[b]):
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
    # robe body polygon
    nx, ny = P['neck']; hx, hy = P['hip']; kx, ky = P['kn']; ax, ay = P['an']
    tv = np.array([nx - hx, ny - hy]); tl = np.linalg.norm(tv) + 1e-6; tv /= tl
    pn = np.array([-tv[1], tv[0]])
    bw = 120 * sc
    torso = [tuple(np.array(P['sh']) + pn * bw * 0.9), tuple(np.array(P['sh']) - pn * bw * 0.9),
             tuple(np.array(P['hip']) - pn * bw * 1.05), tuple(np.array(P['hip']) + pn * bw * 1.1)]
    d.polygon(torso, fill=255)
    limb('hip', 'kn', 190)
    limb('kn', 'an', 120)
    limb('an', 'toe', 70)
    # robe drape from knee to below
    d.polygon([P['hip'], P['kn'], (kx + 10 * sc, ky + 140 * sc), (hx - 60 * sc, max(hy, ky) + 120 * sc)], fill=255)
    # long tunic when upright
    tun = float(np.clip((pose['kn'][1] - pose['hip'][1]) / 230.0, 0, 1))
    if tun > 0.02:
        hem_y = ky + (ay - ky) * tun * 0.92
        d.polygon([tuple(np.array(P['sh']) + pn * bw * 0.95), tuple(np.array(P['sh']) - pn * bw * 0.95),
                   (hx - 125 * sc * tun - 20 * sc, hem_y), (hx + 150 * sc * tun + 20 * sc, hem_y)], fill=255)
    limb('neck', 'sh', 110)
    limb('sh', 'el', 100)
    limb('el', 'ha', 78)
    # head with beard/hair
    hx2, hy2 = P['head']
    r = 66 * sc
    d.ellipse([hx2 - r, hy2 - r * 1.08, hx2 + r, hy2 + r * 1.02], fill=255)
    hv = np.array([hx2 - nx, hy2 - ny]); hv /= (np.linalg.norm(hv) + 1e-6)
    fwd = np.array([1.0, 0.0])
    bx, by = hx2 + fwd[0] * r * 0.55 - hv[0] * r * 0.5, hy2 - hv[1] * r * 0.6 + r * 0.35
    d.ellipse([bx - r * 0.55, by - r * 0.45, bx + r * 0.55, by + r * 0.6], fill=255)
    # nose bump
    d.ellipse([hx2 + r * 0.75, hy2 - r * 0.15, hx2 + r * 1.08, hy2 + r * 0.2], fill=255)
    # hand
    qx, qy = P['ha']
    d.ellipse([qx - 40 * sc, qy - 30 * sc, qx + 46 * sc, qy + 30 * sc], fill=255)
    if quill:
        d.polygon([(qx + 10 * sc, qy + 30 * sc), (qx - 150 * sc, qy - 330 * sc), (qx - 110 * sc, qy - 350 * sc), (qx - 40 * sc, qy - 200 * sc), (qx + 16 * sc, qy + 28 * sc)], fill=200)
    im = im.resize((Wc, Hc), Image.LANCZOS)
    m = np.asarray(im, np.float32) / 255
    # dark cloth
    tex = 0.8 + 0.4 * np.random.default_rng(1).random((Hc, Wc)).astype(np.float32) * 0.3
    col = np.ones((Hc, Wc, 3), np.float32) * np.array([0.035, 0.034, 0.045]) * tex[..., None]
    alb = to_rgba_img(col, m)
    # rim light
    def rim(dirv, width):
        dx, dy = int(dirv[0] * width), int(dirv[1] * width)
        sh = np.roll(np.roll(m, -dy, 0), -dx, 1)
        rr = np.clip(m - sh, 0, 1)
        rr = np.asarray(Image.fromarray((rr * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(width * 0.35)), np.float32) / 255
        return rr * m
    r1 = rim(rim_dir, max(3, size * 0.008))
    rimc = r1[..., None] * np.array([1.0, 0.7, 0.32])
    if rim2_dir is not None:
        r2 = rim(rim2_dir, max(3, size * 0.006))
        rimc = rimc + r2[..., None] * np.array([0.55, 0.7, 1.0]) * 0.8
    em = to_rgba_img(np.clip(rimc, 0, 1), np.clip(rimc.max(-1), 0, 1))
    return alb, em, (Wc / 2, Hc * 0.93)
