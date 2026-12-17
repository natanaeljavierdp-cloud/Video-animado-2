import math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance
from core import *

def _cached(name, fn):
    p = os.path.join(CACHE, name + '.png')
    if os.path.exists(p):
        return Image.open(p).convert('RGBA')
    im = fn()
    im.save(p)
    return im

# ===================== CITY =====================
def sky():
    def mk():
        w, h = 2400, 3400
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        top = np.array([6, 9, 8], np.float32); bot = np.array([22, 30, 26], np.float32)
        arr = top * (1 - y) + bot * y
        arr = np.repeat(arr, w, axis=1)
        moon = radial(w, h, w * 0.68, h * 0.22, 900, 2.2)[..., None]
        arr = arr + moon * np.array([60, 72, 64], np.float32)
        n = fbm_noise(w // 4, h // 4, 60, 4, 3)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32)[..., None] / 255
        arr = arr + (n - 0.5) * 18
        a = np.full((h, w), 255, np.float32)
        return rgba_from(arr, a)
    return _cached('sky', mk)

def buildings(seed, w, h, base_col, win_prob, lit_col, n_min=160, n_max=420, top_min=0.25, top_max=0.7, target=None, detail=1.0):
    rng = random.Random(seed)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wl)
    x = -20
    conc = tex_tinted('Concrete034', (w, h), base_col, 1.0, detail * 1.6)
    mask = Image.new('L', (w, h), 0); dm = ImageDraw.Draw(mask)
    rects = []
    while x < w:
        bw = rng.randint(n_min, n_max)
        top = int(h * rng.uniform(top_min, top_max))
        dm.rectangle([x, top, x + bw, h], fill=255)
        # cornice
        dm.rectangle([x - 6, top - 10, x + bw + 6, top + 6], fill=255)
        # roof stuff
        if rng.random() < 0.5:
            tx = x + rng.randint(10, max(11, bw - 80))
            dm.rectangle([tx, top - 70, tx + 50, top - 10], fill=255)
            dm.polygon([(tx - 6, top - 70), (tx + 25, top - 100), (tx + 56, top - 70)], fill=255)
            dm.line([(tx + 5, top - 10), (tx + 5, top + 0)], fill=255, width=4)
        if rng.random() < 0.6:
            cx = x + rng.randint(5, max(6, bw - 30))
            dm.rectangle([cx, top - rng.randint(30, 60), cx + 22, top], fill=255)
        rects.append((x, top, bw))
        x += bw + rng.randint(0, 25)
    im.paste(conc, (0, 0), mask)
    # windows
    for (bx, top, bw) in rects:
        cols = max(2, bw // 46)
        ww = int(bw / cols * 0.46)
        for r in range(top + 40, h - 40, 74):
            for c in range(cols):
                wx = bx + int((c + 0.27) * bw / cols)
                lit = rng.random() < win_prob
                col = lit_col if lit else (6, 7, 6)
                a = rng.randint(150, 255) if lit else 255
                d.rectangle([wx, r, wx + ww, r + 44], fill=col + (a,))
                if lit:
                    dw.rectangle([wx - 6, r - 6, wx + ww + 6, r + 50], fill=lit_col + (int(a * 0.6),))
    wl = wl.filter(ImageFilter.GaussianBlur(14))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.alpha_composite(wl); out.alpha_composite(im)
    return out

def city_far():
    return _cached('city_far', lambda: buildings(11, 2600, 1500, (20, 26, 23), 0.10, (190, 205, 180), 120, 300, 0.15, 0.6, detail=0.6))

def city_mid():
    return _cached('city_mid', lambda: buildings(23, 2600, 1700, (24, 28, 26), 0.07, (225, 215, 185), 220, 480, 0.1, 0.45))

def office_building():
    """the building with the target office window (big, detailed). window center returned in pixels."""
    def mk():
        w, h = 1400, 2600
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        brick = tex_tinted('Concrete034', (w, h), (38, 40, 37), 1.0, 1.8)
        mask = Image.new('L', (w, h), 0); dm = ImageDraw.Draw(mask)
        dm.rectangle([60, 200, w - 60, h], fill=255)
        dm.rectangle([30, 170, w - 30, 230], fill=255)
        im.paste(brick, (0, 0), mask)
        d = ImageDraw.Draw(im)
        # floor lines
        for yy in range(420, h, 330):
            d.rectangle([60, yy, w - 60, yy + 14], fill=(18, 20, 18, 255))
        glow = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dg = ImageDraw.Draw(glow)
        rng = random.Random(4)
        for row, yy in enumerate(range(470, h - 200, 330)):
            for col, xx in enumerate(range(150, w - 200, 290)):
                target = (row == 3 and col == 2)
                ww, hh = 190, 250
                if target:
                    # green lit office window with blinds and silhouette
                    dg.rectangle([xx - 60, yy - 60, xx + ww + 60, yy + hh + 60], fill=GREEN + (200,))
                    d.rectangle([xx - 10, yy - 10, xx + ww + 10, yy + hh + 10], fill=(12, 14, 12, 255))
                    inner = Image.new('RGBA', (ww, hh), (0, 0, 0, 255))
                    ia = radial(ww, hh, ww * 0.5, hh * 0.35, 260, 0.8)[..., None]
                    col_ = np.array([150, 235, 180], np.float32) * ia + np.array([20, 90, 50], np.float32) * (1 - ia)
                    inner = rgba_from(col_, np.full((hh, ww), 255))
                    di = ImageDraw.Draw(inner)
                    for by in range(8, hh, 16):
                        di.rectangle([0, by, ww, by + 5], fill=(30, 80, 50, 160))
                    # silhouette of a man at a desk
                    di.ellipse([ww * 0.38, hh * 0.38, ww * 0.6, hh * 0.58], fill=(8, 14, 10, 255))
                    di.polygon([(ww * 0.22, hh), (ww * 0.3, hh * 0.62), (ww * 0.68, hh * 0.62), (ww * 0.78, hh)], fill=(8, 14, 10, 255))
                    di.rectangle([0, hh * 0.82, ww, hh], fill=(6, 10, 8, 255))
                    im.paste(inner, (xx, yy))
                    d.line([(xx + ww / 2, yy), (xx + ww / 2, yy + hh)], fill=(12, 14, 12, 255), width=8)
                    d.line([(xx, yy + hh * 0.45), (xx + ww, yy + hh * 0.45)], fill=(12, 14, 12, 255), width=8)
                else:
                    lit = rng.random() < 0.12
                    c = (150, 142, 118, 255) if lit else (8, 9, 8, 255)
                    d.rectangle([xx - 10, yy - 10, xx + ww + 10, yy + hh + 10], fill=(16, 18, 16, 255))
                    d.rectangle([xx, yy, xx + ww, yy + hh], fill=c)
                    if lit:
                        dg.rectangle([xx - 30, yy - 30, xx + ww + 30, yy + hh + 30], fill=(200, 190, 160, 90))
                        d.rectangle([xx, yy, xx + ww, yy + hh * 0.5], fill=(90, 85, 70, 255))
                    d.line([(xx + ww / 2, yy), (xx + ww / 2, yy + hh)], fill=(16, 18, 16, 255), width=8)
                    d.line([(xx, yy + hh * 0.45), (xx + ww, yy + hh * 0.45)], fill=(16, 18, 16, 255), width=8)
        glow = glow.filter(ImageFilter.GaussianBlur(45))
        out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        out.alpha_composite(glow); out.alpha_composite(im)
        return out
    return _cached('office_bld', mk)
# target window center in office_building pixels: col 2 -> xx=150+580=730 (+95) ; row3 -> yy=470+990=1460 (+125)
OFFICE_WIN = (825, 1585)

def lamp_post():
    def mk():
        w, h = 260, 1700
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = (10, 11, 10, 255)
        d.rectangle([w / 2 - 9, 230, w / 2 + 9, h], fill=c)
        d.rectangle([w / 2 - 22, h - 160, w / 2 + 22, h], fill=c)
        d.rectangle([w / 2 - 15, 300, w / 2 + 15, 340], fill=c)
        # lantern
        d.polygon([(w / 2 - 50, 120), (w / 2 + 50, 120), (w / 2 + 34, 230), (w / 2 - 34, 230)], fill=(235, 240, 220, 255))
        d.polygon([(w / 2 - 66, 120), (w / 2 + 66, 120), (w / 2, 60)], fill=c)
        d.rectangle([w / 2 - 40, 226, w / 2 + 40, 240], fill=c)
        d.line([(w / 2, 120), (w / 2, 230)], fill=c, width=5)
        return im
    return _cached('lamp_post', mk)

def lamp_halo(color=(230, 240, 215)):
    return _cached('lamp_halo', lambda: glow_img(700, 700, color, 2.4, 0.9))

def fog(seed, w=3000, h=1400, col=(150, 170, 160), dens=0.5):
    def mk():
        n = fbm_noise(w // 4, h // 4, 70, 5, seed)
        n = np.clip((n - 0.35) * 2.2, 0, 1)
        y = np.linspace(0, 1, h // 4)[:, None]
        env = np.sin(np.clip(y, 0, 1) * math.pi) ** 1.2
        a = n * env * 255 * dens
        im = rgba_from(np.ones((h // 4, w // 4, 3)) * np.array(col), a).resize((w, h), Image.BICUBIC)
        return im
    return _cached('fog_%d_%d' % (seed, int(dens * 100)), mk)

def street(w=3200, h=900):
    def mk():
        base = tex_tinted('Concrete034', (w, h), (20, 22, 20), 1.0, 1.4)
        arr = np.asarray(base).astype(np.float32)
        y = np.linspace(0, 1, h)[:, None, None]
        arr = arr * (0.6 + 0.6 * y)
        # cobble pattern hints
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
        d = ImageDraw.Draw(im)
        for yy in range(0, h, 38):
            off = (yy // 38) % 2 * 30
            for xx in range(-60 + off, w, 60):
                d.line([(xx, yy), (xx, yy + 36)], fill=(10, 11, 10, 120), width=2)
            d.line([(0, yy), (w, yy)], fill=(10, 11, 10, 120), width=2)
        # wet reflections of lamps
        refl = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(refl)
        for lx in range(200, w, 700):
            dr.rectangle([lx - 18, 0, lx + 18, h], fill=(220, 230, 200, 70))
        refl = refl.filter(ImageFilter.GaussianBlur(20))
        im.alpha_composite(refl)
        return im
    return _cached('street', mk)

# ===================== PEOPLE =====================
def person(seed, h=520, col=(9, 10, 9), rim=(60, 120, 85)):
    rng = random.Random(seed)
    w = int(h * 0.5)
    im = Image.new('RGBA', (w + 40, h + 20), (0, 0, 0, 0))
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    cx = im.width / 2 + rng.uniform(-6, 6)
    woman = rng.random() < 0.35
    hs = h * rng.uniform(0.92, 1.0)
    top = h - hs + 10
    head_r = hs * 0.062
    hy = top + hs * 0.11
    # head
    d.ellipse([cx - head_r * 0.9, hy - head_r, cx + head_r * 0.9, hy + head_r], fill=255)
    # neck
    d.rectangle([cx - head_r * 0.45, hy + head_r * 0.6, cx + head_r * 0.45, hy + head_r * 1.6], fill=255)
    sh_y = hy + head_r * 1.5
    sw = hs * rng.uniform(0.15, 0.18)
    if woman:
        # cloche hat
        d.chord([cx - head_r * 1.15, hy - head_r * 1.35, cx + head_r * 1.15, hy + head_r * 0.6], 180, 360, fill=255)
        d.ellipse([cx - head_r * 1.3, hy - head_r * 0.25, cx + head_r * 1.3, hy + head_r * 0.15], fill=255)
        # coat dress flaring
        hem = top + hs * 0.8
        d.polygon([(cx - sw * 0.85, sh_y), (cx + sw * 0.85, sh_y), (cx + sw * 1.05, hem), (cx - sw * 1.05, hem)], fill=255)
        d.ellipse([cx - sw, sh_y - 8, cx + sw, sh_y + 30], fill=255)
        # legs
        d.rectangle([cx - sw * 0.45, hem - 5, cx - sw * 0.2, h + 5], fill=255)
        d.rectangle([cx + sw * 0.15, hem - 5, cx + sw * 0.4, h + 5], fill=255)
        # handbag
        if rng.random() < 0.6:
            bx = cx + sw * 0.9
            d.rectangle([bx, top + hs * 0.5, bx + sw * 0.4, top + hs * 0.62], fill=255)
    else:
        # fedora
        bw_ = head_r * rng.uniform(1.6, 1.9)
        d.ellipse([cx - bw_, hy - head_r * 0.75, cx + bw_, hy - head_r * 0.35], fill=255)
        d.rounded_rectangle([cx - head_r * 0.95, hy - head_r * 1.65, cx + head_r * 0.95, hy - head_r * 0.45], radius=int(head_r * 0.4), fill=255)
        # coat
        hem = top + hs * rng.uniform(0.66, 0.74)
        d.polygon([(cx - sw, sh_y + 6), (cx + sw, sh_y + 6), (cx + sw * 0.95, hem), (cx - sw * 0.95, hem)], fill=255)
        d.ellipse([cx - sw * 1.05, sh_y - 6, cx + sw * 1.05, sh_y + 36], fill=255)
        # legs (trousers)
        d.polygon([(cx - sw * 0.7, hem - 4), (cx - sw * 0.08, hem - 4), (cx - sw * 0.12, h + 6), (cx - sw * 0.58, h + 6)], fill=255)
        d.polygon([(cx + sw * 0.08, hem - 4), (cx + sw * 0.7, hem - 4), (cx + sw * 0.58, h + 6), (cx + sw * 0.12, h + 6)], fill=255)
        if rng.random() < 0.3:  # briefcase
            bx = cx - sw * 1.4
            d.rectangle([bx, top + hs * 0.55, bx + sw * 0.55, top + hs * 0.68], fill=255)
        if rng.random() < 0.3:  # newspaper under arm
            d.rectangle([cx + sw * 0.7, top + hs * 0.3, cx + sw * 1.1, top + hs * 0.42], fill=255)
    # arms
    d.polygon([(cx - sw * 1.0, sh_y + 10), (cx - sw * 0.72, sh_y + 10), (cx - sw * 0.82, top + hs * 0.55), (cx - sw * 1.08, top + hs * 0.55)], fill=255)
    d.polygon([(cx + sw * 0.72, sh_y + 10), (cx + sw * 1.0, sh_y + 10), (cx + sw * 1.08, top + hs * 0.55), (cx + sw * 0.82, top + hs * 0.55)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(0.8))
    # rim light from the right (green door light)
    rimm = ImageChops.subtract(m, ImageChops.offset(m, 5, 0)).filter(ImageFilter.GaussianBlur(1.5))
    body = Image.new('RGBA', im.size, col + (255,)); body.putalpha(m)
    r = Image.new('RGBA', im.size, rim + (0,)); r.putalpha(rimm.point(lambda v: int(v * 0.85)))
    body.alpha_composite(r)
    return body

from PIL import ImageChops

# ===================== HANDS & BILLS =====================
def hand(right=True, h=700):
    def mk():
        w = int(h * 1.6)
        S = 2
        m = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(m)
        def P(x, y): return (x * S, y * S)
        # sleeve from left edge
        d.polygon([P(0, h * 0.30), P(w * 0.45, h * 0.36), P(w * 0.47, h * 0.72), P(0, h * 0.86)], fill=255)
        # cuff
        d.polygon([P(w * 0.42, h * 0.33), P(w * 0.5, h * 0.35), P(w * 0.52, h * 0.73), P(w * 0.44, h * 0.74)], fill=255)
        # palm
        d.rounded_rectangle([P(w * 0.48, h * 0.38)[0], P(0, h * 0.38)[1], P(w * 0.72, 0)[0], P(0, h * 0.70)[1]], radius=40 * S, fill=255)
        # fingers (pointing right, slightly curled)
        fy = [0.40, 0.47, 0.54, 0.61]
        fl = [0.23, 0.25, 0.24, 0.19]
        for y0, L in zip(fy, fl):
            x0 = w * 0.66; x1 = x0 + w * L
            d.rounded_rectangle([x0 * S, (h * y0) * S, x1 * S, (h * y0 + h * 0.062) * S], radius=int(h * 0.031 * S), fill=255)
        # thumb (up and forward)
        d.polygon([P(w * 0.55, h * 0.40), P(w * 0.66, h * 0.25), P(w * 0.74, h * 0.25), P(w * 0.70, h * 0.36), P(w * 0.62, h * 0.43)], fill=255)
        d.ellipse([P(w * 0.66, h * 0.215)[0], P(0, h * 0.215)[1], P(w * 0.75, 0)[0], P(0, h * 0.285)[1]], fill=255)
        m = m.resize((w, h), Image.LANCZOS)
        rimm = ImageChops.subtract(m, ImageChops.offset(m, 0, 10)).filter(ImageFilter.GaussianBlur(2.5))
        body = Image.new('RGBA', (w, h), (14, 20, 17, 255)); body.putalpha(m)
        rimm = rimm.point(lambda v: min(255, v * 3))
        r = Image.new('RGBA', (w, h), (110, 230, 150, 0)); r.putalpha(rimm)
        body.alpha_composite(r)
        return body
    im = _cached('hand', mk)
    return im if right else im.transpose(Image.FLIP_LEFT_RIGHT)

def bill(seed=0):
    def mk():
        w, h = 900, 400
        base = tex_tinted('Paper004', (w, h), (214, 222, 200), 0.85, 1.2)
        im = base.convert('RGBA')
        d = ImageDraw.Draw(im)
        ink = (40, 82, 58)
        d.rectangle([14, 14, w - 14, h - 14], outline=ink + (255,), width=6)
        d.rectangle([30, 30, w - 30, h - 30], outline=ink + (200,), width=2)
        # guilloche border
        for k in range(0, 360 * 4, 2):
            a = math.radians(k)
            x = w / 2 + (w / 2 - 50) * math.cos(a / 4) * (1 + 0.02 * math.sin(a * 6))
            y = h / 2 + (h / 2 - 50) * math.sin(a / 4) * (1 + 0.04 * math.sin(a * 6))
        # rosette left
        for r in range(12):
            pts = []
            for k in range(0, 361, 4):
                a = math.radians(k)
                rr = 70 + 12 * math.sin(a * 9 + r * 0.5)
                pts.append((175 + rr * math.cos(a) * (0.6 + r * 0.035), h / 2 + rr * math.sin(a) * (0.6 + r * 0.035)))
            d.line(pts, fill=ink + (150,), width=1)
        # oval center
        d.ellipse([w / 2 - 120, h / 2 - 120, w / 2 + 120, h / 2 + 120], outline=ink + (255,), width=4)
        for r in range(0, 110, 7):
            d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], outline=ink + (60,), width=1)
        f1 = font(F_SERIF, 64); f2 = font(F_SERIF, 30); f3 = font(F_SERIF, 22)
        d.text((w / 2, h / 2), '$', font=font(F_SERIF, 150), fill=ink + (255,), anchor='mm')
        for (x, y) in [(70, 70), (w - 70, 70), (70, h - 70), (w - 70, h - 70)]:
            d.text((x, y), '100', font=f2, fill=ink + (255,), anchor='mm')
        d.text((w * 0.78, h * 0.4), 'CIEN', font=f1, fill=ink + (255,), anchor='mm')
        d.text((w * 0.78, h * 0.58), 'DÓLARES', font=f2, fill=ink + (255,), anchor='mm')
        d.text((w / 2, 48), 'CERTIFICADO DE PAGO · SERIE 1920', font=f3, fill=ink + (255,), anchor='mm')
        d.text((w * 0.25, h - 52), 'Nº 0019200', font=f3, fill=(150, 40, 35, 255), anchor='mm')
        # aging
        a = np.asarray(im).astype(np.float32)
        n = fbm_noise(w, h, 80, 4, seed + 3)
        a[..., :3] *= (0.78 + 0.3 * n)[..., None]
        edge = 1 - radial(w, h, w / 2, h / 2, w * 0.62, 0.6)
        a[..., :3] *= (1 - edge * 0.25)[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return _cached('bill', mk)

def coin():
    def mk():
        s = 160
        im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        met = tex_tinted('Metal032', (s, s), (190, 200, 180), 0.9, 2.0).convert('RGBA')
        m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).ellipse([4, 4, s - 4, s - 4], fill=255)
        im.paste(met, (0, 0), m)
        d = ImageDraw.Draw(im)
        d.ellipse([14, 14, s - 14, s - 14], outline=(110, 120, 105, 255), width=4)
        d.text((s / 2, s / 2), '1¢', font=font(F_SERIF, 54), fill=(90, 100, 88, 255), anchor='mm')
        hl = glow_img(s, s, (255, 255, 255), 3, 0.5)
        im.alpha_composite(hl.crop((0, 0, s, s)).resize((s, s)), (-30, -30)) if False else None
        return im
    return _cached('coin', mk)

# ===================== DESK =====================
def desk(w=2400, h=3600):
    def mk():
        wood = tex_tinted('Wood066', (2048, 2048), (60, 44, 32), 0.9, 1.3).rotate(90, expand=True).resize((w, h), Image.BICUBIC)
        a = np.asarray(wood).astype(np.float32)
        a = a * 0.75
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    return _cached('desk', mk)

def folder():
    def mk():
        w, h = 1500, 1950
        im = Image.new('RGBA', (w + 60, h + 120), (0, 0, 0, 0))
        card = tex_tinted('Paper006', (w, h), (176, 146, 102), 0.9, 1.0).convert('RGBA')
        m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w, h], radius=18, fill=255)
        # tab
        tab = tex_tinted('Paper006', (520, 140), (176, 146, 102), 0.9, 1.4).convert('RGBA')
        tm = Image.new('L', (520, 140), 0); ImageDraw.Draw(tm).rounded_rectangle([0, 0, 520, 180], radius=24, fill=255)
        im.paste(tab, (90, 0), tm)
        im.paste(card, (0, 110), m)
        d = ImageDraw.Draw(im)
        f = font(F_TYPE, 56)
        d.text((350, 62), 'EXPEDIENTE', font=f, fill=(40, 30, 22, 255), anchor='mm')
        a = np.asarray(im).astype(np.float32)
        n = fbm_noise(im.width, im.height, 120, 4, 9)
        a[..., :3] *= (0.9 + 0.14 * n)[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return _cached('folder', mk)

def report_paper():
    def mk():
        w, h = 1250, 1650
        im = tex_tinted('Paper002', (w, h), (196, 188, 166), 0.9, 1.2).convert('RGBA')
        d = ImageDraw.Draw(im)
        ft = font(F_TYPE, 44); fr = font(F_TYPE_R, 30)
        d.text((90, 90), 'INFORME CONFIDENCIAL', font=ft, fill=(35, 32, 28, 255))
        d.text((90, 150), 'CASO: "DOBLE EN 90 DÍAS" — BOSTON, 1920', font=fr, fill=(35, 32, 28, 255))
        d.line([(90, 200), (w - 90, 200)], fill=(35, 32, 28, 255), width=3)
        lines = ['Promesa: duplicar el dinero en 90 días.', 'Inversores: miles de personas.',
                 'Origen declarado de la ganancia:', '  cupones de correo comprados en Europa', '  y canjeados en Estados Unidos.', '',
                 'Observaciones:', '  - Los primeros inversores cobraron.', '  - Nadie verificó los cupones.',
                 '  - La fila crece cada día.', '', 'Pendiente: ¿cuántos cupones existen?']
        for i, L in enumerate(lines):
            d.text((90, 250 + i * 52), L, font=fr, fill=(40, 36, 30, 235))
        a = np.asarray(im).astype(np.float32)
        n = fbm_noise(w, h, 100, 4, 21)
        a[..., :3] *= (0.9 + 0.14 * n)[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return _cached('report', mk)

def coupon():
    def mk():
        w, h = 640, 430
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        paper = tex_tinted('Paper001', (w, h), (222, 228, 210), 0.9, 1.5).convert('RGBA')
        # perforated edge mask
        m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
        d.rectangle([10, 10, w - 10, h - 10], fill=255)
        for x in range(10, w - 5, 20):
            d.ellipse([x - 7, 3, x + 7, 17], fill=0); d.ellipse([x - 7, h - 17, x + 7, h - 3], fill=0)
        for y in range(10, h - 5, 20):
            d.ellipse([3, y - 7, 17, y + 7], fill=0); d.ellipse([w - 17, y - 7, w - 3, y + 7], fill=0)
        im.paste(paper, (0, 0), m)
        d = ImageDraw.Draw(im)
        ink = (34, 96, 64, 255)
        d.rectangle([34, 34, w - 34, h - 34], outline=ink, width=4)
        for r in range(10):
            pts = []
            for k in range(0, 361, 3):
                a = math.radians(k)
                rr = 80 + 10 * math.sin(a * 12 + r)
                pts.append((w / 2 + rr * math.cos(a) * (0.5 + r * 0.06), h / 2 + 18 + rr * math.sin(a) * (0.5 + r * 0.06)))
            d.line(pts, fill=(34, 96, 64, 110), width=1)
        f1 = font(F_SERIF, 34); f2 = font(F_SERIF, 22); f3 = font(F_TYPE, 26)
        d.text((w / 2, 78), 'CUPÓN DE RESPUESTA', font=f1, fill=ink, anchor='mm')
        d.text((w / 2, 116), 'CORREO INTERNACIONAL', font=f2, fill=ink, anchor='mm')
        d.text((w / 2, h / 2 + 18), '✉', font=font('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 90), fill=ink, anchor='mm')
        d.text((w / 2, h - 70), 'CANJEABLE POR UN SELLO · 1920', font=f2, fill=ink, anchor='mm')
        return im
    return _cached('coupon', mk)

def pencil():
    def mk():
        w, h = 1100, 70
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([140, 8, w - 90, h - 8], fill=(24, 70, 46, 255))
        d.rectangle([140, 8, w - 90, 24], fill=(40, 110, 72, 255))
        d.rectangle([140, h - 22, w - 90, h - 8], fill=(14, 40, 28, 255))
        d.polygon([(140, 8), (140, h - 8), (20, h / 2)], fill=(200, 170, 130, 255))
        d.polygon([(55, h / 2 - 12), (55, h / 2 + 12), (20, h / 2)], fill=(30, 30, 30, 255))
        met = tex_tinted('Metal032', (60, h - 12), (170, 175, 165), 0.9, 2).convert('RGBA')
        im.paste(met, (w - 90, 6))
        d.rounded_rectangle([w - 32, 8, w - 2, h - 8], radius=10, fill=(150, 70, 70, 255))
        return im
    return _cached('pencil', mk)

def lens_ring(r=230):
    def mk():
        s = r * 2 + 80
        im = Image.new('RGBA', (s + 520, s), (0, 0, 0, 0))
        met = tex_tinted('Metal032', (s, s), (150, 155, 150), 0.9, 2.5).convert('RGBA')
        m = Image.new('L', (s, s), 0); d = ImageDraw.Draw(m)
        d.ellipse([10, 10, s - 10, s - 10], fill=255); d.ellipse([40, 40, s - 40, s - 40], fill=0)
        # handle
        hd = ImageDraw.Draw(im)
        hd.rounded_rectangle([s - 30, s / 2 - 34, s + 500, s / 2 + 34], radius=30, fill=(18, 20, 18, 255))
        hd.rounded_rectangle([s - 30, s / 2 - 34, s + 500, s / 2 - 18], radius=12, fill=(50, 56, 50, 255))
        hd.rectangle([s - 40, s / 2 - 26, s + 20, s / 2 + 26], fill=(120, 125, 118, 255))
        im.paste(met, (0, 0), m)
        # glass highlight
        g = Image.new('RGBA', (s, s), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.arc([70, 70, s - 70, s - 70], 200, 260, fill=(255, 255, 255, 140), width=14)
        gd.arc([90, 90, s - 90, s - 90], 20, 50, fill=(255, 255, 255, 70), width=8)
        g = g.filter(ImageFilter.GaussianBlur(4))
        im.alpha_composite(g)
        return im
    return _cached('lens_ring', mk)

def index_card(big, label, color=INK, w=880, h=520, seed=1, label_col=(80, 72, 60)):
    im = tex_tinted('Paper001', (w, h), (218, 212, 198), 0.92, 1.6).convert('RGBA')
    d = ImageDraw.Draw(im)
    for y in range(140, h - 20, 48):
        d.line([(30, y), (w - 30, y)], fill=(120, 150, 170, 90), width=2)
    d.line([(0, 110), (w, 110)], fill=(190, 80, 70, 140), width=3)
    if big:
        f = font(F_MONO, 118)
        d.text((w / 2, h * 0.47), big, font=f, fill=color + (255,), anchor='mm')
    d.text((w / 2, h * 0.80), label, font=font(F_TYPE, 52), fill=label_col + (255,), anchor='mm')
    a = np.asarray(im).astype(np.float32)
    n = fbm_noise(w, h, 90, 4, seed)
    a[..., :3] *= (0.82 + 0.25 * n)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def stamp(text, color=RED, size=150, rot=-12):
    f = font(F_SUB, size)
    tw = int(f.getlength(text)) + 120; th = int(size * 1.6)
    im = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, tw - 10, th - 10], radius=24, outline=color + (255,), width=14)
    d.text((tw / 2, th / 2), text, font=f, fill=color + (255,), anchor='mm')
    a = np.asarray(im).astype(np.float32)
    n = fbm_noise(tw, th, 10, 3, 5)
    a[..., 3] *= np.clip(0.35 + n * 1.1, 0, 1)
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    im = neon(im, color, 22, 1.2)
    return im.rotate(rot, resample=Image.BICUBIC, expand=True)

# ===================== BOARD =====================
def cork(w=2600, h=3800):
    def mk():
        c = tex_tinted('Cork002', (2048, 2048), (150, 110, 78), 0.95, 1.5)
        c = c.resize((w, h), Image.BICUBIC).convert('RGBA')
        a = np.asarray(c).astype(np.float32)
        a[..., :3] *= 0.8
        d = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
        # wooden frame
        fr = tex_tinted('Wood049', (2048, 2048), (60, 45, 34), 0.9, 1.4).resize((w, h)).convert('RGBA')
        m = Image.new('L', (w, h), 255); ImageDraw.Draw(m).rectangle([70, 70, w - 70, h - 70], fill=0)
        d.paste(fr, (0, 0), m)
        dd = ImageDraw.Draw(d)
        dd.rectangle([70, 70, w - 70, h - 70], outline=(20, 15, 10, 255), width=8)
        return d
    return _cached('cork', mk)

def pin(color=RED):
    def mk():
        s = 70
        im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([10, 14, s - 6, s - 2], fill=(0, 0, 0, 120))
        d.ellipse([6, 6, s - 12, s - 12], fill=color + (255,))
        d.ellipse([16, 12, 30, 24], fill=(255, 220, 210, 200))
        return im.filter(ImageFilter.GaussianBlur(0.6))
    return _cached('pin_%d_%d_%d' % color, mk)

def person_card(seed, w=150, h=190, label=None, dark=False):
    im = tex_tinted('Paper001', (w, h), (232, 228, 214) if not dark else (40, 42, 40), 0.9, 1.6).convert('RGBA')
    d = ImageDraw.Draw(im)
    c = (30, 32, 30, 255) if not dark else (200, 200, 190, 255)
    d.ellipse([w * 0.36, h * 0.16, w * 0.64, h * 0.44], fill=c)
    d.chord([w * 0.18, h * 0.46, w * 0.82, h * 1.05], 180, 360, fill=c)
    d.rectangle([0, h * 0.76, w, h], fill=(236, 232, 218, 255) if not dark else (30, 30, 28, 255))
    if label:
        d.text((w / 2, h * 0.88), label, font=font(F_TYPE, int(h * 0.12)), fill=(30, 30, 28, 255) if not dark else BONE + (255,), anchor='mm')
    a = np.asarray(im).astype(np.float32)
    n = fbm_noise(w, h, 40, 3, seed)
    a[..., :3] *= (0.85 + 0.2 * n)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def photo_print():
    def mk():
        src = Image.open(os.path.join(ROOT, 'assets', 'ponzi.jpg')).convert('L')
        crop = src.crop((470, 0, 1930, 1495))  # 1460x1495
        crop = ImageOps.autocontrast(crop, cutoff=0.5)
        pw = 1000; ph = int(pw * crop.height / crop.width)
        crop = crop.resize((pw, ph), Image.LANCZOS)
        arr = np.asarray(crop).astype(np.float32)[..., None] / 255.0
        tone = np.array([236, 232, 218], np.float32) * arr + np.array([22, 22, 20], np.float32) * (1 - arr)
        border = 46
        W2, H2 = pw + border * 2, ph + border * 2 + 60
        paper = np.asarray(tex_tinted('Paper001', (W2, H2), (232, 228, 214), 0.9, 1.5)).astype(np.float32)
        paper[border:border + ph, border:border + pw] = tone
        n = fbm_noise(W2, H2, 120, 4, 33)
        paper *= (0.84 + 0.22 * n)[..., None]
        # slight scratches
        im = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).convert('RGBA')
        d = ImageDraw.Draw(im)
        rng = random.Random(5)
        for _ in range(14):
            x = rng.randint(border, border + pw); y = rng.randint(border, border + ph)
            d.line([(x, y), (x + rng.randint(-60, 60), y + rng.randint(40, 160))], fill=(240, 238, 230, 50), width=1)
        return im
    return _cached('photo_print', mk)

def paper_clip():
    def mk():
        im = Image.new('RGBA', (90, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = (175, 180, 172, 255)
        d.rounded_rectangle([10, 10, 80, 220], radius=34, outline=c, width=8)
        d.rounded_rectangle([26, 40, 64, 190], radius=18, outline=c, width=8)
        d.rectangle([20, 150, 70, 230], fill=(0, 0, 0, 0))
        d.line([(18, 150), (18, 210)], fill=c, width=8)
        d.line([(30, 120), (30, 180)], fill=c, width=8)
        return im
    return _cached('clip', mk)

# ===================== PHONE =====================
def phone_body(w=760, h=1560):
    def mk():
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        met = tex_tinted('Metal032', (w, h), (70, 74, 72), 0.9, 2.0).convert('RGBA')
        m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=110, fill=255)
        im.paste(met, (0, 0), m)
        d.rounded_rectangle([12, 12, w - 13, h - 13], radius=100, fill=(6, 6, 6, 255))
        return im
    return _cached('phone_body', mk)

def chat_screen(n_bubbles, typing_phase=None, w=700, h=1500, t=0.0, bubble_t=None):
    """bubble_t: list of appearance progress (0..1) per bubble."""
    im = Image.new('RGBA', (w, h), (16, 20, 18, 255))
    d = ImageDraw.Draw(im)
    # subtle pattern
    for y in range(0, h, 60):
        for x in range((y // 60) % 2 * 30, w, 60):
            d.ellipse([x, y, x + 4, y + 4], fill=(28, 34, 30, 255))
    # header
    d.rectangle([0, 0, w, 190], fill=(22, 28, 25, 255))
    d.text((w / 2, 50), '9:41', font=font(F_BOLD, 30), fill=BONE + (255,), anchor='mm')
    d.ellipse([40, 95, 120, 175], fill=GREEN + (255,))
    d.text((80, 135), '$', font=font(F_SUB, 46), fill=BONE + (255,), anchor='mm')
    d.text((145, 112), 'Inversiones VIP', font=font(F_BOLD, 36), fill=BONE + (255,))
    d.text((145, 155), '1.248 miembros', font=font(F_BOLD, 24), fill=GREY + (255,))
    msgs = [('in', '¡Gana 30% SEMANAL!\nGarantizado.', '20:14'),
            ('in', 'Tu dinero se duplica\nen 30 días. Sin riesgo.', '20:14'),
            ('in', 'Solo quedan 5 cupos.\nInvierte HOY.', '20:15'),
            ('in', 'Trae 3 amigos y\ngana todavía más.', '20:15'),
            ('out', '¿Y de dónde sale\nla ganancia?', '20:16')]
    y = 230
    fb = font(F_BOLD, 38)
    for i in range(min(n_bubbles, len(msgs))):
        side, txt, tm = msgs[i]
        p = 1.0 if bubble_t is None else bubble_t[i]
        lines = txt.split('\n')
        bw = max(int(fb.getlength(L)) for L in lines) + 60
        bh = len(lines) * 50 + 60
        if p <= 0:
            continue
        sc = 0.6 + 0.4 * back_out(p)
        b = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        bd = ImageDraw.Draw(b)
        col = (36, 44, 40, 255) if side == 'in' else (24, 110, 64, 255)
        bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=28, fill=col)
        for k, L in enumerate(lines):
            bd.text((30, 22 + k * 50), L, font=fb, fill=BONE + (255,))
        bd.text((bw - 20, bh - 14), tm, font=font(F_BOLD, 20), fill=(170, 180, 175, 255), anchor='rs')
        b = b.resize((max(1, int(bw * sc)), max(1, int(bh * sc))), Image.BICUBIC)
        b.putalpha(b.split()[-1].point(lambda v: int(v * clamp(p * 2))))
        x = 30 if side == 'in' else w - 30 - b.width
        im.alpha_composite(b, (int(x), int(y + (1 - sc) * bh / 2)))
        y += bh + 28
    if typing_phase is not None:
        bw, bh = 150, 80
        bd_im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bd_im)
        bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=28, fill=(36, 44, 40, 255))
        for k in range(3):
            a = 0.35 + 0.65 * max(0, math.sin(typing_phase * 6 - k * 0.9))
            bd.ellipse([30 + k * 34, 30, 50 + k * 34, 50], fill=(200, 210, 205, int(255 * a)))
        im.alpha_composite(bd_im, (30, int(y)))
    # input bar
    d.rounded_rectangle([20, h - 120, w - 120, h - 40], radius=40, fill=(30, 36, 33, 255))
    d.text((60, h - 80), 'Mensaje', font=font(F_BOLD, 30), fill=GREY + (255,), anchor='lm')
    d.ellipse([w - 105, h - 120, w - 25, h - 40], fill=GREEN + (255,))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=92, fill=255)
    im.putalpha(m)
    return im

# ===================== LOGO =====================
def logo(size=600):
    def mk():
        S = size
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = S * 0.42
        cx, cy = S * 0.48, S * 0.52
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(17, 17, 17, 255))
        f = font(F_SUB, int(S * 0.55))
        d.text((cx, cy + S * 0.01), '$', font=f, fill=(255, 255, 255, 255), anchor='mm')
        gr = S * 0.075
        gx, gy = cx + r * 0.78, cy - r * 0.78
        d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=GREEN + (255,))
        return im
    return _cached('logo', mk)
