import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from core import *
import assets as A

# ---------------------------------------------------------------- timeline (final seconds)
T_B = 5.62; T_C = 9.40; T_D = 15.80; T_E = 29.15; T_F = 31.70; T_G = 41.00; T_H = 44.65
T_I = 54.15; T_J = 55.85; T_END = 61.0

_cache = {}
def C(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]

# ================================================================= A: BOSTON NIGHT
def scene_city(t, fi):
    lt = t
    p = ease_in(prog(lt, 0.0, 5.6)) * 0.85 + smooth(prog(lt, 0.0, 5.6)) * 0.15
    zb = 1500.0
    s0 = FOCAL / zb
    # window world position
    win_sx, win_sy = 655, 1306
    wx, wy = (win_sx - W / 2) / s0, (win_sy - H / 2) / s0
    camz = lerp(-250, 1330, p)
    hx, hy, hr = handheld(lt, 0.8, 1)
    cam = Cam(x=lerp(-60, wx, smooth(p * 1.1)) + hx, y=lerp(-40, wy, smooth(p * 1.15)) + hy, z=camz,
              roll=lerp(-1.2, 0.6, p) + hr, focus=zb, ap=7)
    L = []
    L.append(place(A.sky(), 9000, 540, 760, 1700, nodof=True))
    L.append(place(A.city_far(), 5200, 560, 1050, 1500, blur_extra=1.5))
    L.append(place(A.fog(1, dens=0.45), 4200, 540 + lt * 14, 1120, 2200, alpha=0.35))
    L.append(place(A.city_mid(), 3000, 480, 1160, 1650))
    L.append(place(A.fog(2, dens=0.5), 2400, 540 - lt * 18, 1250, 2300, alpha=0.38))
    L.append(place(A.office_building(), zb, 600, 1180, 620))
    L.append(place(A.street(), 1200, 540, 1820, 2000))
    lamps = [(1150, 190, 1140, 1080), (800, 960, 1120, 1250), (380, -30, 1000, 1500)]
    for (z, sx, sy, hh) in lamps:
        lp = A.lamp_post()
        L.append(place(lp, z, sx, sy, hh * lp.width / lp.height))
        L.append(place(A.lamp_halo(), z - 5, sx, sy - hh / 2 + hh * 0.105, hh * 0.42, add=True, alpha=0.85))
    ppl = C('ppl', lambda: [A.person(i) for i in range(24)])
    for k, (z, sx0, v) in enumerate([(1100, 120, 40), (1050, 860, -35), (980, 420, 25), (1150, 640, -20)]):
        pim = ppl[(k * 5 + 2) % 24]
        L.append(place(pim, z, sx0 + v * lt, 1650 + (1150 - z) * 0.2 + abs(math.sin(lt * 4 + k)) * -4, 175))
    L.append(place(A.fog(3, dens=0.55), 900, 540 + lt * 26, 1500, 2600, alpha=0.3))
    L.append(place(A.fog(4, dens=0.5), 520, 540 - lt * 30, 1300, 3000, alpha=0.18))
    L += C('dustA', lambda: Dust(60, 2, zr=(300, 1400))).layers(lt, 0.8)
    canvas = compose(L, cam)
    # lamp beams (screen space)
    beams = 0
    for (z, sx, sy, hh) in lamps[:2]:
        s0l = FOCAL / z
        X, Y, _ = screen_pos((sx - W / 2) / s0l, (sy - hh / 2 + hh * 0.11 - H / 2) / s0l, z, cam)
        beams = beams + beam_layer(lt, X, Y, 90, 22, 1100 * (FOCAL / (z - cam.z)) / s0l * 0.8, (210, 235, 210), 0.16, seed=int(z) % 3)
    # typewriter title
    n = int(clamp((lt - 0.12) / 1.65) * 12 + 0.999) if lt > 0.12 else 0
    title_a = 1 - smooth(prog(lt, 4.7, 5.2))
    if n > 0 and title_a > 0:
        im = A_title(n)
        paste_center(canvas, im, 540 + hx * 0.3, 720 + hy * 0.3, alpha=title_a)
        # underline grows
        d = ImageDraw.Draw(canvas)
        u = smooth(prog(lt, 1.6, 2.4))
        if u > 0:
            d.rectangle([540 - 330 * u, 800, 540 + 330 * u, 805], fill=GREEN + (int(230 * title_a),))
    flash = smooth(prog(lt, 5.2, 5.62)) ** 1.5
    return post(canvas, fi, t, beams=beams, leak_amt=0.12 * smooth(prog(lt, 3.5, 5.5)), flash=flash * 0.95,
                flash_color=(200, 255, 220), bloom_amt=0.7)

def A_title(n):
    return C(('title', n), lambda: neon(typed_text('BOSTON, 1920', 96, BONE, nchars=n, seed=4), (200, 255, 220), 10, 0.5))

# ================================================================= B: HANDS & BILLS
def scene_hands(t, fi):
    lt = t - T_B
    hx, hy, hr = handheld(t, 0.7, 2)
    cam = Cam(x=lerp(-70, 70, smooth(lt / 3.8)) + hx, y=hy, z=lerp(0, 160, smooth(lt / 3.8)), roll=lerp(1.0, -0.8, lt / 3.8) + hr,
              focus=1000, ap=9)
    L = []
    bg = C('bgB', lambda: A.tex_tinted('Concrete034', (1600, 2600), (16, 20, 18), 1.0, 1.8).convert('RGBA'))
    L.append(place(bg, 2600, 540, 960, 1700, nodof=True))
    L.append(place(C('glowB', lambda: glow_img(900, 900, GREEN, 1.6, 0.75)), 2400, 600, 1150, 1700, add=True))
    L.append(place(C('glowB2', lambda: glow_img(600, 600, (200, 255, 220), 2.2, 0.35)), 2300, 620, 1180, 900, add=True))
    # bokeh lights far
    rng = random.Random(3)
    bok = C('bok', lambda: glow_img(120, 120, (150, 230, 180), 1.2, 1))
    for k in range(9):
        L.append(place(bok, 2200, rng.uniform(0, 1080), rng.uniform(300, 1700), rng.uniform(50, 120), alpha=0.25, add=True,
                       blur_extra=6))
    hand = A.hand(True); hand_r = A.hand(False)
    sc = 0.85; hw = hand.width * sc
    give = ease_io(prog(lt, 0.05, 0.95))
    retract = ease_io(prog(lt, 1.0, 1.7))
    gx = 186 - 120 * (1 - ease_out(prog(lt, 0, 0.5))) - 380 * retract
    L.append(place(hand, 1000, gx, 1080 + 10 * math.sin(lt * 2), hw, rot=-4))
    rx = 994 + 140 * (1 - ease_out(prog(lt, 0, 0.6)))
    L.append(place(hand_r, 1000, rx, 1300 + 8 * math.sin(lt * 1.7 + 1), hw, rot=3))
    # bills
    b = A.bill()
    bx = lerp(540, 690, give); by = lerp(1030, 1250, give); br = lerp(-8, 5, give)
    L.append(place(b, 990, bx, by, 420, rot=br))
    L.append(place(C('bsh', lambda: A.shadow_of(b, 16, 0.6)[0]), 995, bx - 20, by + 28, 420 * 1.1, rot=br))
    # doubled bills appear 7.2 -> stack
    dbl = prog(t, 7.15, 7.55)
    if dbl > 0:
        for k in range(3):
            pk = ease_out(prog(t, 7.15 + k * 0.35, 7.55 + k * 0.35))
            if pk <= 0: continue
            L.append(place(b, 985 - k * 3, 700 + k * 14 + (1 - pk) * 300, 1225 - k * 26 - (1 - pk) * 500, 420, rot=8 - k * 4 + (1 - pk) * 30,
                           alpha=clamp(pk * 2)))
    # coins falling foreground (último centavo)
    coin = A.coin()
    for k in range(7):
        t0 = 8.05 + k * 0.16
        if t > t0:
            u = t - t0
            y = -150 + 1400 * u * u + 300 * u
            x = 200 + k * 120 + math.sin(k * 3) * 60
            z = 700 + (k % 3) * 160
            L.append(place(coin, z, x, y, 110, rot=u * 300 * (1 if k % 2 else -1)))
    canvas = compose(L, cam)
    # counter
    val = 100 if t < 7.2 else int(lerp(100, 200, ease_out(prog(t, 7.2, 7.75))))
    col = BONE if t < 7.2 else GREEN
    cnt = counter_img('$' + fmt(val), 150, col)
    ca = smooth(prog(lt, 0.3, 0.7))
    paste_center(canvas, cnt, 540 + hx * 1.3, 1640 + hy * 1.3, alpha=ca, scale=1 + 0.12 * (1 - ease_out(prog(t, 7.2, 7.5))) * (t > 7.2))
    if t > 7.3:
        x2 = C('x2', lambda: neon(text_img('×2  EN 90 DÍAS', 54, BONE, F_MONO), GREEN, 10, 0.6))
        paste_center(canvas, x2, 540 + hx * 1.3, 1770 + hy * 1.3, alpha=smooth(prog(t, 7.3, 7.6)))
    flash = 1 - smooth(prog(lt, 0, 0.35))
    sweep = prog(t, 9.15, 9.40)
    img = post(canvas, fi, t, flash=flash * 0.9, flash_color=(200, 255, 220), leak_amt=0.18, leak_side=1, bloom_amt=0.6,
               mult=C('poolB', lambda: pool_mask(560, 1150, 900, 0.35)))
    return dark_sweep(img, sweep, horizontal=True)

def fmt(v):
    return '{:,}'.format(int(v)).replace(',', '.')

def counter_img(s, size, col):
    return C(('cnt', s, size, col), lambda: neon(text_img(s, size, col, F_MONO), col if col != BONE else (200, 255, 220), 16, 0.7 if col != BONE else 0.25))

def dark_sweep(img, p, horizontal=True, reverse=False):
    """a black band sweeping across with soft edges; p 0..1 covers, used at scene end (p) or start (1-p)."""
    if p <= 0:
        return img
    arr = np.asarray(img).astype(np.float32)
    n = W if horizontal else H
    pos = lerp(-0.4, 1.4, ease_in(p)) * n
    idx = np.arange(n, dtype=np.float32)
    if reverse:
        idx = n - idx
    m = np.clip((pos - idx) / (n * 0.35), 0, 1)
    m = m[None, :, None] if horizontal else m[:, None, None]
    arr = arr * (1 - m) + np.array(BG, np.float32) * m
    out = Image.fromarray(arr.astype(np.uint8))
    return hblur(out, 6 * math.sin(p * math.pi)) if horizontal else vblur(out, 6 * math.sin(p * math.pi))

# ================================================================= C: THE QUEUE
def scene_queue(t, fi):
    lt = t - T_C
    p = ease_io(prog(lt, 0, 6.4))
    hx, hy, hr = handheld(t, 0.6, 3)
    cam = Cam(x=lerp(-300, 4150, p * 0.8 + prog(lt, 0, 6.4) * 0.2) + hx, y=lerp(80, 40, p) + hy, z=lerp(330, 420, p),
              roll=-0.6 + hr, focus=1000, ap=8)
    L = []
    L.append(Layer(A.sky(), 1800, -900, 9000, res=0.22, nodof=True))
    cm = A.city_mid()
    for k in range(3):
        L.append(Layer(cm, -2000 + k * 3800, -600, 3600, res=0.62, blur_extra=2))
    L.append(Layer(A.fog(2, dens=0.5), 1500, -200, 3000, res=0.5, alpha=0.6))
    # doorway (front of line) with green light
    door = C('door', lambda: make_door())
    L.append(Layer(door, 4400, 160, 1050, res=1.45))
    L.append(Layer(C('doorglow', lambda: glow_img(900, 900, GREEN, 1.8, 0.8)), 4400, 230, 1040, res=0.8, add=True))
    st = A.street()
    for k in range(3):
        L.append(Layer(st, -1200 + k * 3150, 900, 1150, res=1.0))
    # back crowd
    rng = random.Random(9)
    ppl = C('ppl', lambda: [A.person(i) for i in range(24)])
    for k in range(30):
        x = -900 + k * 200 + rng.uniform(-40, 40)
        L.append(Layer(ppl[(k * 7) % 24], x, 490 - 260 + math.sin(t * 2 + k) * 2, 1900, res=1.0, alpha=0.75, blur_extra=1))
    # main line
    for k in range(26):
        x = -600 + k * 180 + rng.uniform(-25, 25)
        if x > 4250:
            continue
        bob = math.sin(t * 1.6 + k * 1.3) * 3
        L.append(Layer(ppl[k % 24], x, 490 - 260 + bob, 1000, res=1.0))
    # lamps
    lp = A.lamp_post()
    for k in range(4):
        x = -300 + k * 1500
        L.append(Layer(lp, x, -130, 1060, res=1.25))
        L.append(Layer(A.lamp_halo(), x, -700, 1055, res=1.4, add=True, alpha=0.8))
    L.append(Layer(A.fog(3, dens=0.55), 1500 + t * 40, 300, 800, res=0.6, alpha=0.45))
    # foreground passers / posts (blurred)
    for k in range(4):
        L.append(Layer(ppl[(k * 5 + 3) % 24], 200 + k * 1100, 520, 560, res=0.75, alpha=1))
    L += C('dustC', lambda: Dust(50, 5, area=(-800, -1100, 4500, 1100), zr=(500, 1500))).layers(t, 0.6)
    canvas = compose(L, cam)
    # counter
    if t > 11.9:
        v = 15_000_000 * ease_out(prog(t, 12.0, 14.85))
        v = int(v // 1000 * 1000) if v < 15_000_000 else 15_000_000
        col = GREEN if t >= 14.85 else BONE
        cnt = counter_img('$' + fmt(v), 112, col)
        pop = 1 + 0.1 * (1 - ease_out(prog(t, 14.85, 15.2))) * (t >= 14.85)
        paste_center(canvas, cnt, 540 + hx * 1.4, 1600 + hy * 1.4, alpha=smooth(prog(t, 11.9, 12.2)), scale=pop)
        lab = C('lab15', lambda: text_img('CERCA DE · DÓLARES DE LA ÉPOCA', 38, GREY, F_MONO))
        paste_center(canvas, lab, 540 + hx * 1.4, 1720 + hy * 1.4, alpha=smooth(prog(t, 12.3, 12.7)))
    # door beam
    Xd, Yd, sd = screen_pos(4450, -150, 1050, cam)
    beams = beam_layer(t, Xd, Yd, 200, 22, 1600, (140, 230, 170), 0.18, seed=1)
    img = post(canvas, fi, t, beams=beams, leak_amt=0.1, bloom_amt=0.6, flash=0.0,
               mult=pool_mask(Xd, Yd + 200, 1500, 0.55))
    img = dark_sweep(img, 1 - prog(lt, 0, 0.25), horizontal=True, reverse=True) if lt < 0.25 else img
    return dark_sweep(img, prog(t, 15.58, 15.80), horizontal=False)

def make_door():
    w, h = 700, 1100
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wall = A.tex_tinted('Concrete034', (w, h), (30, 32, 30), 1.0, 1.8).convert('RGBA')
    im.paste(wall, (0, 0))
    gl = np.zeros((h, w, 3), np.float32) + np.array([120, 230, 160], np.float32)
    a = radial(w, h, w / 2, h * 0.6, 500, 0.6)
    door = rgba_from(gl * a[..., None] + np.array([20, 80, 45]) * (1 - a[..., None]), np.full((h, w), 255))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rectangle([180, 330, 520, h], fill=255)
    im.paste(door, (0, 0), m)
    d.rectangle([160, 310, 540, 340], fill=(14, 16, 14, 255))
    d.rectangle([90, 120, 610, 260], fill=(14, 18, 15, 255))
    d.rectangle([100, 130, 600, 250], outline=GREEN + (255,), width=4)
    d.text((w / 2, 190), 'INVERSIONES', font=font(F_TYPE, 64), fill=(200, 250, 215, 255), anchor='mm')
    return im

# ================================================================= D/J: DESK
DESK_Z = 1400
def desk_layers(t, open_doc=True, cover=0.0, cards=None, lens_pos=None):
    L = []
    L.append(Layer(A.desk(), 0, 0, DESK_Z, res=1.0))
    fo = A.folder()
    L.append(Layer(C('fosh', lambda: A.shadow_of(fo, 26, 0.75)[0]), -40, -210, DESK_Z - 4, res=1.0))
    L.append(Layer(fo, 0, -250, DESK_Z - 6, res=1.0))
    rp = A.report_paper()
    if open_doc:
        L.append(Layer(C('rpsh', lambda: A.shadow_of(rp, 14, 0.5)[0]), 40, -160, DESK_Z - 7, res=1.0, rot=3))
        L.append(Layer(rp, 60, -190, DESK_Z - 8, res=1.0, rot=3))
        cp = A.coupon()
        L.append(Layer(C('cpsh', lambda: A.shadow_of(cp, 10, 0.55)[0]), 105, -600, DESK_Z - 9, res=1.0, rot=-6))
        L.append(Layer(cp, 120, -620, DESK_Z - 10, res=1.0, rot=-6))
        L.append(Layer(A.paper_clip(), -150, -790, DESK_Z - 11, res=1.0, rot=-6))
    if cover > 0:
        # folder cover flipping closed from left spine
        cw = max(2, int(fo.width * cover))
        cv = C('cover', lambda: cover_img(fo))
        cvs = cv.resize((cw, cv.height), Image.BICUBIC)
        shade = int(120 * (1 - cover))
        if shade:
            sh = Image.new('RGBA', cvs.size, (0, 0, 0, shade)); cvs = Image.alpha_composite(cvs, sh)
        left = -fo.width / 2
        L.append(Layer(cvs, left + cw / 2, -250, DESK_Z - 14 - 30 * math.sin(cover * math.pi), res=1.0))
    pc = A.pencil()
    L.append(Layer(C('pcsh', lambda: A.shadow_of(pc, 8, 0.6)[0]), -380, 640, DESK_Z - 12, res=1.0, rot=35))
    L.append(Layer(pc, -350, 610, DESK_Z - 13, res=1.0, rot=35))
    if cards:
        for (img, x, y, r, z) in cards:
            L.append(Layer(C(('csh', id(img)), lambda: A.shadow_of(img, 16, 0.6)[0]), x - 24, y + 30, z + 2, res=1.0, rot=r))
            L.append(Layer(img, x, y, z, res=1.0, rot=r))
    return L

def cover_img(fo):
    a = np.asarray(fo).astype(np.float32).copy()
    a[..., :3] *= 0.92
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(im)
    d.text((im.width / 2, im.height / 2 - 60), 'EXPEDIENTE', font=font(F_TYPE, 120), fill=(40, 30, 22, 235), anchor='mm')
    d.text((im.width / 2, im.height / 2 + 70), 'CASO Nº 1920', font=font(F_TYPE, 70), fill=(40, 30, 22, 220), anchor='mm')
    return im

def card_for(num, label, seed):
    return C(('card', num, label), lambda: A.index_card(num, label, seed=seed))

def scene_desk(t, fi):
    freeze_t = 28.75
    tt = min(t, freeze_t)
    lt = tt - T_D
    hx, hy, hr = handheld(tt, 0.6, 4)
    # camera keyframes
    keys = [(15.80, -320, -350, 0, 900), (17.9, 0, -250, 330, 1394), (19.2, 60, -480, 500, 1390), (21.6, 120, -600, 720, 1390),
            (23.0, -40, 360, 520, 1350), (25.6, -60, 380, 600, 1350), (26.9, 70, 900, 560, 1350), (28.0, 80, 920, 620, 1350),
            (28.6, 20, 640, 330, 1350), (29.2, 20, 640, 300, 1350)]
    cx, cy, cz, cf = keyinterp(keys, tt)
    # lateral travelling drift
    cam = Cam(x=cx + hx + 40 * math.sin(tt * 0.4), y=cy + hy, z=cz, roll=lerp(-3, 2, prog(tt, 15.8, 29)) + hr, focus=cf, ap=10)
    cards = []
    p1 = ease_out(prog(tt, 21.9, 22.5))
    if p1 > 0:
        v = 160_000_000 * ease_out(prog(tt, 24.0, 25.3)) if tt >= 24.0 else 0
        v = int(v // 1_000_000 * 1_000_000)
        num = fmt(v) if tt >= 24.0 else '?'
        cards.append((card_for(num, 'NECESARIOS', 1), lerp(-900, -60, p1), lerp(900, 380, p1), lerp(-30, -5, p1), DESK_Z - 20))
    p2 = ease_out(prog(tt, 26.2, 26.8))
    if p2 > 0:
        v = 27_000 * ease_out(prog(tt, 27.75, 28.5)) if tt >= 27.75 else 0
        num = fmt(int(v // 100 * 100)) if tt >= 27.75 else '?'
        cards.append((card_for(num, 'EXISTENTES', 2), lerp(1000, 80, p2), lerp(1400, 930, p2), lerp(30, 4, p2), DESK_Z - 22))
    L = desk_layers(tt, True, 0, cards)
    # lens (above desk)
    lp = ease_io(prog(tt, 18.6, 19.7))
    lx, ly = lerp(820, 110, lp), lerp(-120, -600, lp)
    lz = 1080
    ring = A.lens_ring()
    rot = 28
    off = (ring.width / 2 - (ring.height / 2))
    ox, oy = off * math.cos(math.radians(rot)), off * math.sin(math.radians(rot))
    L.append(Layer(C('lsh', lambda: A.shadow_of(ring, 22, 0.55)[0]), lx + ox - 60, ly + oy + 70, DESK_Z - 25, res=1.0, rot=rot))
    canvas = compose([l for l in L], cam)
    # magnification
    X, Y, s = screen_pos(lx, ly, lz, cam)
    rr = 230 * s
    magnify(canvas, X, Y, rr * 0.92, 1.75)
    render_layer(canvas, Layer(ring, lx + ox, ly + oy, lz, res=1.0, rot=rot), cam)
    # foreground blurred lamp shade corner
    shade = C('shade', lambda: lamp_shade())
    render_layer(canvas, Layer(shade, cam.x + 520, cam.y - 700, cam.z + 420, res=1.0, blur_extra=14), cam)
    for dl in C('dustD', lambda: Dust(70, 7, area=(-900, -1300, 900, 1300), zr=(600, 1300))).layers(tt, 1.0):
        render_layer(canvas, dl, cam)
    # light pool
    Xp, Yp, sp = screen_pos(150, -300, DESK_Z, cam)
    mult = pool_mask(Xp, Yp, 1300 * sp, 0.18, 1.2)
    beams = beam_layer(tt, 1150, -150, 122, 16, 2400, (215, 245, 215), 0.17, seed=2)
    flash = 0; desat = 0
    if t >= freeze_t:
        f = t - freeze_t
        flash = 0.55 * (1 - smooth(f / 0.25))
        desat = 0.6
    img = post(canvas, fi, t, beams=beams, mult=mult, flash=flash, desat=desat, bloom_amt=0.55, leak_amt=0.08)
    if t >= freeze_t:
        f = t - freeze_t
        img = img.convert('RGBA')
        st = C('stampNC', lambda: A.stamp('NO CUADRA', RED, 150, -10))
        sc = lerp(1.7, 1.0, ease_out(f / 0.12))
        X1, Y1, _ = screen_pos(10, 650, DESK_Z, cam)
        sh = (1 - smooth(f / 0.3)) * 14
        paste_center(img, st, X1 + random.Random(fi).uniform(-sh, sh), Y1 + random.Random(fi + 1).uniform(-sh, sh), alpha=clamp(f / 0.06), scale=sc)
        img = img.convert('RGB')
    if t < T_D + 0.25:
        img = dark_sweep(img, 1 - prog(t, T_D, T_D + 0.25), horizontal=False, reverse=True)
    return img

def keyinterp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = ease_io((t - a[0]) / (b[0] - a[0]))
            return tuple(lerp(x, y, u) for x, y in zip(a[1:], b[1:]))
    return keys[-1][1:]

def magnify(canvas, X, Y, r, k):
    r = int(r)
    if r < 10:
        return
    x0, y0 = int(X - r), int(Y - r)
    src_r = int(r / k)
    box = (int(X - src_r), int(Y - src_r), int(X + src_r), int(Y + src_r))
    reg = canvas.crop(box).resize((2 * r, 2 * r), Image.BICUBIC)
    arr = np.asarray(reg).astype(np.float32)
    v = radial(2 * r, 2 * r, r, r, r, 0.5)
    arr[..., :3] *= (0.75 + 0.35 * v)[..., None]
    arr[..., :3] += 18 * v[..., None]
    reg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    m = Image.new('L', (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    canvas.paste(reg, (x0, y0), m)

def lamp_shade():
    w, h = 900, 700
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, w, h], fill=(10, 14, 12, 255))
    d.ellipse([140, 120, w - 140, h - 120], fill=(30, 60, 42, 255))
    d.ellipse([260, 220, w - 260, h - 220], fill=(235, 250, 230, 255))
    return im

# ================================================================= E: RISE (desk -> board)
def scene_rise(t, fi):
    lt = t - T_E
    if lt < 0.75:
        # desk continuing (frozen moment unfrozen), camera rising up = content moving down
        img = scene_desk(min(t, 28.749), fi) if False else _desk_hold(fi, t)
        u = ease_in(prog(lt, 0, 0.75))
        off = int(u * H * 0.9)
        arr = Image.new('RGB', (W, H), BG)
        arr.paste(img, (0, off))
        arr = vblur(arr, 1 + 22 * u)
        return arr
    # board arrives from top
    u = ease_out(prog(lt, 0.75, 1.5))
    img = scene_board(t, fi)
    off = int((1 - u) * -H * 0.8)
    out = Image.new('RGB', (W, H), BG)
    out.paste(img, (0, off))
    return vblur(out, 1 + 20 * (1 - u))

def _desk_hold(fi, t):
    # reuse the frame at the moment just before freeze but with stamp kept
    return scene_desk(28.75 + 0.3 + (t - T_E) * 0, fi)

# ================================================================= F/G/I: BOARD
BOARD_Z = 1500
ROWS = [(0, -330), (1, -40), (2, 250), (3, 540)]
def card_pos(r, i):
    n = 2 ** r
    sp = 1280 / 8 * (8 / n)
    return (i - (n - 1) / 2) * sp, ROWS[r][1]

def row_time(r):
    return [30.35, 32.05, 32.5, 32.95][r]

def fall_state(r, i, t):
    """return dx,dy,rot for falling card"""
    t0 = 38.42 + (3 - r) * 0.07 + random.Random(r * 31 + i).uniform(0, 0.08)
    if t < t0:
        return 0, 0, 0
    u = t - t0
    rng = random.Random(r * 17 + i)
    vx = rng.uniform(-260, 260); vy = rng.uniform(-420, -150); w = rng.uniform(-260, 260)
    return vx * u, vy * u + 2600 * u * u, w * u

def board_cam(t):
    hx, hy, hr = handheld(t, 0.6, 6)
    keys = [(29.9, 0, -380, 250, BOARD_Z), (31.6, 0, -300, 520, BOARD_Z), (33.3, 0, 110, 190, BOARD_Z), (36.2, 0, 160, 230, BOARD_Z),
            (38.4, 0, 250, 260, BOARD_Z), (39.95, 0, 160, 180, BOARD_Z), (41.2, 0, -120, 420, BOARD_Z),
            (42.1, 0, -60, 520, BOARD_Z), (44.2, 0, -40, 760, BOARD_Z), (44.65, 0, -20, 1250, BOARD_Z),
            (54.15, 0, -40, 700, BOARD_Z), (55.85, 0, 120, -150, BOARD_Z)]
    if t >= 54.15:
        keys = keys[-2:]
    cx, cy, cz, cf = keyinterp(keys, t)
    sh = 0
    if 38.42 < t < 39.2:
        sh = (1 - (t - 38.42) / 0.78) * 16
        hx += random.Random(int(t * 48)).uniform(-sh, sh); hy += random.Random(int(t * 48) + 9).uniform(-sh, sh)
    return Cam(x=cx + hx, y=cy + hy, z=cz, roll=lerp(-1.5, 1.5, prog(t, 29.9, 56)) + hr, focus=cf, ap=9)

PHOTO_XY = (0, -170)
def scene_board(t, fi):
    cam = board_cam(t)
    L = [Layer(A.cork(), 0, 0, BOARD_Z + 10, res=1.0)]
    # question card at top early ("?")
    pc_ = C('qcard', lambda: A.person_card(99, label='?', dark=True))
    crow = []
    for r in range(4):
        for i in range(2 ** r):
            ta = row_time(r) + i * 0.04
            if t < ta:
                continue
            x, y = card_pos(r, i)
            dx, dy, dr = fall_state(r, i, t)
            pop = ease_out(prog(t, ta, ta + 0.18))
            if y + dy > 2400:
                continue
            img = pc_ if r == 0 else C(('pc', r, i), lambda r=r, i=i: A.person_card(r * 10 + i, label=('NUEVO' if r == 3 else None)))
            rot0 = random.Random(r * 5 + i).uniform(-4, 4)
            L.append(Layer(img, x + dx, y + dy, BOARD_Z - 6 - (dy > 0) * 40, res=1.0, rot=rot0 + dr, scale=1 + 0.25 * (1 - pop),
                           alpha=clamp(pop * 1.5)))
            crow.append((r, i, x, y, ta, dx, dy))
    # photo (after flash)
    if t >= 42.12:
        ph = A.photo_print()
        L.append(Layer(C('phsh', lambda: A.shadow_of(ph, 20, 0.7)[0]), PHOTO_XY[0] - 25, PHOTO_XY[1] + 35, BOARD_Z - 3, res=1.69, rot=-2))
        L.append(Layer(ph, PHOTO_XY[0], PHOTO_XY[1], BOARD_Z - 4, res=1.69, rot=-2))
        # name strip
        n = int(clamp((t - 42.25) / 0.85) * 13 + 0.999) if t > 42.25 else 0
        strip = C(('strip', n), lambda: name_strip(n))
        L.append(Layer(strip, PHOTO_XY[0] + 20, PHOTO_XY[1] + 470, BOARD_Z - 5, res=1.6, rot=1.5))
        L.append(Layer(A.paper_clip(), PHOTO_XY[0] - 270, PHOTO_XY[1] - 440, BOARD_Z - 7, res=1.6, rot=-4))
    canvas = compose(L, cam)
    # strings + pins + money flow, screen space
    d = ImageDraw.Draw(canvas)
    strings = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(strings)
    collapsed = t >= 38.42
    tension = prog(t, 36.3, 38.4)
    pins = []
    for (r, i, x, y, ta, dx, dy) in crow:
        px, py = x, y - 75
        if not collapsed:
            pins.append((px, py))
        else:
            pins.append((px, py))  # pins stay on board
        if r > 0:
            pr, pi_ = r - 1, i // 2
            qx, qy = card_pos(pr, pi_)
            qy -= 75
            draw_p = ease_out(prog(t, ta + 0.05, ta + 0.4))
            if collapsed:
                # snapped dangling stubs
                cut = 0.22
                a = screen_pos(px, py, BOARD_Z - 8, cam); b = screen_pos(qx, qy, BOARD_Z - 8, cam)
                ds.line([a[:2], (a[0] + (b[0] - a[0]) * cut, a[1] + (b[1] - a[1]) * cut + 40 * prog(t, 38.42, 38.7))], fill=RED + (230,), width=3)
                ds.line([b[:2], (b[0] + (a[0] - b[0]) * cut, b[1] + (a[1] - b[1]) * cut + 40 * prog(t, 38.42, 38.7))], fill=RED + (230,), width=3)
                continue
            pts = []
            vib = math.sin(t * 40 + i) * 6 * tension
            for k in range(13):
                u = k / 12 * draw_p
                wx = lerp(px, qx, u); wy = lerp(py, qy, u) + math.sin(u * math.pi) * (18 + vib)
                X, Y, _ = screen_pos(wx, wy, BOARD_Z - 8, cam)
                pts.append((X, Y))
            ds.line(pts, fill=RED + (255,), width=4)
    # money particles flowing upward (new pay old)
    flow = smooth(prog(t, 33.4, 33.9)) * (1 - smooth(prog(t, 36.6, 37.6)))
    if flow > 0 and not collapsed:
        for (r, i, x, y, ta, dx, dy) in crow:
            if r == 0:
                continue
            qx, qy = card_pos(r - 1, i // 2)
            for k in range(2):
                u = ((t - 33.4) * 0.9 + k * 0.5 + i * 0.13) % 1.0
                wx = lerp(x, qx, u); wy = lerp(y - 75, qy - 75, u) + math.sin(u * math.pi) * 18
                X, Y, s = screen_pos(wx, wy, BOARD_Z - 9, cam)
                rr = 9 * s
                ds.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=GREEN + (int(255 * flow),))
    glow = strings.filter(ImageFilter.GaussianBlur(8))
    canvas.alpha_composite(glow); canvas.alpha_composite(glow); canvas.alpha_composite(strings)
    for (px, py) in pins:
        render_layer(canvas, Layer(A.pin(), px, py, BOARD_Z - 12, res=1.0), cam)
    if t >= 42.12:
        render_layer(canvas, Layer(A.pin(), PHOTO_XY[0] + 10, PHOTO_XY[1] - 450, BOARD_Z - 12, res=0.8), cam)
    # empty slots (no more new people)
    if 36.25 < t < 38.42:
        a = smooth(prog(t, 36.3, 36.7)) * (0.55 + 0.45 * math.sin(t * 18))
        for i in range(16):
            x = (i - 7.5) * 80; y = 830
            X0, Y0, s = screen_pos(x - 38, y - 48, BOARD_Z - 6, cam)
            X1, Y1, _ = screen_pos(x + 38, y + 48, BOARD_Z - 6, cam)
            dashed_rect(d, X0, Y0, X1, Y1, BONE + (int(200 * a),))
            d.text(((X0 + X1) / 2, (Y0 + Y1) / 2), '?', font=font(F_TYPE, int(40 * s)), fill=BONE + (int(220 * a),), anchor='mm')
    # labels
    if 33.5 < t < 38.42:
        la = smooth(prog(t, 33.5, 33.9)) * (1 - smooth(prog(t, 38.2, 38.42)))
        X, Y, s = screen_pos(0, 700, BOARD_Z - 10, cam)
        paste_center(canvas, C('lnuevos', lambda: neon(text_img('NUEVOS', 64, RED, F_MONO), RED, 12, 0.9)), X, Y, alpha=la)
        X, Y, s = screen_pos(0, -470, BOARD_Z - 10, cam)
        paste_center(canvas, C('lviejos', lambda: neon(text_img('VIEJOS', 64, BONE, F_MONO), GREEN, 12, 0.6)), X, Y, alpha=la)
        X, Y, s = screen_pos(-560, 100, BOARD_Z - 10, cam)
        arrow = C('arrowup', lambda: neon(text_img('↑ $', 72, GREEN, F_MONO), GREEN, 12, 0.8))
        paste_center(canvas, arrow, X, Y - 30 * math.sin(t * 3), alpha=la * flow)
    for dl in C('dustF', lambda: Dust(60, 9, area=(-900, -1300, 900, 1300), zr=(500, 1400))).layers(t, 1.0):
        render_layer(canvas, dl, cam)
    # lighting
    dim = 1.0 - 0.55 * smooth(prog(t, 39.9, 40.3)) * (1 - smooth(prog(t, 41.1, 41.6)))
    fx, fy = (0, 150) if t < 41 else PHOTO_XY
    Xp, Yp, sp = screen_pos(fx, fy, BOARD_Z, cam)
    mult = pool_mask(Xp, Yp, 1250 * sp, 0.12, 1.1) * dim
    beams = beam_layer(t, -150, -200, 58, 15, 2500, (215, 245, 215), 0.15 * dim, seed=0)
    red = 0.55 * (1 - smooth(prog(t, 38.42, 39.0))) if 38.42 <= t < 39.0 else 0
    flash = 0
    if 42.0 <= t < 43.0:
        flash = 1.0 * (1 - smooth(prog(t, 42.12, 42.75))) if t >= 42.12 else 0.4 * prog(t, 42.0, 42.12)
    img = post(canvas, fi, t, beams=beams, mult=mult, red_flash=red, flash=flash, flash_color=(250, 250, 240), bloom_amt=0.55,
               desat=0.15 if t > 41 else 0)
    if t > 44.3 and t < T_H:
        # camera enters the document: zoom blur into photo + fade to dark-green
        u = prog(t, 44.3, T_H)
        img = zoom_blur(img, u)
    return img

def zoom_blur(img, u):
    acc = np.zeros((H, W, 3), np.float32)
    n = 5
    for k in range(n):
        s = 1 + u * 0.25 * k / n
        im = img.resize((int(W * s), int(H * s)), Image.BILINEAR)
        x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
        acc += np.asarray(im.crop((x0, y0, x0 + W, y0 + H))).astype(np.float32)
    acc /= n
    acc = acc * (1 - u) + np.array(BG, np.float32) * u
    return Image.fromarray(acc.astype(np.uint8))

def dashed_rect(d, x0, y0, x1, y1, col):
    for (a, b) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L / 12))
        for k in range(0, n, 2):
            u0, u1 = k / n, min(1, (k + 1) / n)
            d.line([(lerp(a[0], b[0], u0), lerp(a[1], b[1], u0)), (lerp(a[0], b[0], u1), lerp(a[1], b[1], u1))], fill=col, width=3)

def name_strip(n):
    w, h = 1000, 160
    im = A.tex_tinted('Paper001', (w, h), (234, 230, 216), 0.9, 1.5).convert('RGBA')
    ty = typed_text('CHARLES PONZI', 92, (25, 24, 22), nchars=n, seed=8)
    im.alpha_composite(ty, (int((w - ty.width) / 2) + 20, int((h - ty.height) / 2)))
    return im

# ================================================================= H: PHONE
def scene_phone(t, fi):
    freeze_t = 52.76
    tt = min(t, freeze_t)
    lt = tt - T_H
    hx, hy, hr = handheld(tt, 0.6, 8)
    words_on = 48.1 <= tt < 50.35
    focus = 1300
    if words_on:
        focus = lerp(1300, 450, smooth(prog(tt, 48.1, 48.4))) if tt < 50.0 else lerp(450, 1300, smooth(prog(tt, 50.0, 50.35)))
    cam = Cam(x=hx + 30 * math.sin(lt * 0.5), y=hy + lerp(60, -20, smooth(lt / 8)), z=lerp(-150, 330, smooth(lt / 8.0)),
              roll=lerp(-2, 1.5, lt / 8) + hr, focus=focus, ap=11)
    L = []
    bg = C('bgH', lambda: A.tex_tinted('Concrete034', (1600, 2600), (12, 15, 13), 1.0, 1.6).convert('RGBA'))
    L.append(Layer(bg, 0, 0, 3200, res=0.5, nodof=True))
    rng = random.Random(12)
    bok = C('bok', lambda: glow_img(120, 120, (150, 230, 180), 1.2, 1))
    for k in range(12):
        L.append(Layer(bok, rng.uniform(-1500, 1500), rng.uniform(-2400, 2400), 2600, res=rng.uniform(0.3, 0.8), alpha=0.3, add=True, blur_extra=8))
    # phone
    nb = sum(1 for x in [44.75, 45.30, 45.85, 46.40, 50.45] if tt >= x)
    bt = [ease_out(prog(tt, x, x + 0.3)) for x in [44.75, 45.30, 45.85, 46.40, 50.45]]
    typing = (tt - 50.9) if tt >= 50.9 else None
    key = ('screen', nb, tuple(round(b, 2) for b in bt), None if typing is None else int(typing * 12))
    scr = A.chat_screen(5, typing_phase=typing, bubble_t=bt)
    ph = A.phone_body().copy()
    ph.alpha_composite(scr, (30, 30))
    prot = lerp(7, -5, smooth(lt / 9)) + math.sin(tt * 0.7) * 1.2
    L.append(Layer(C('phglow', lambda: glow_img(900, 900, (120, 220, 160), 1.6, 0.55)), 0, 0, 1310, res=0.55, add=True))
    L.append(Layer(ph, 0, 10 * math.sin(tt * 1.1), 1300, res=1.0, rot=prot))
    for k in range(5):
        L.append(Layer(bok, rng.uniform(-700, 700), rng.uniform(-1200, 1200), 380, res=0.25, alpha=0.18, add=True, blur_extra=10))
    for dl in C('dustH', lambda: Dust(50, 13, zr=(500, 1400))).layers(tt, 0.7):
        L.append(dl)
    canvas = compose(L, cam)
    flash = 0; desat = 0; red = 0
    if t >= freeze_t:
        f = t - freeze_t
        flash = 0.5 * (1 - smooth(f / 0.25)); desat = 0.6
    beams = beam_layer(tt, 540, 2300, 270, 14, 2000, (150, 230, 180), 0.10, seed=1)
    mult = pool_mask(540, 960, 1000, 0.3)
    img = post(canvas, fi, t, beams=beams, mult=mult, flash=flash, desat=desat, bloom_amt=0.65, leak_amt=0.12, leak_side=fi // 200 % 2)
    img = img.convert('RGBA')
    # three red words
    for k, (w_, ts) in enumerate([('ALTA', 48.2), ('SEGURA', 48.8), ('RÁPIDA', 49.48)]):
        if tt >= ts and tt < 50.4:
            u = ease_out(prog(tt, ts, ts + 0.16))
            a = clamp(u * 2) * (1 - smooth(prog(tt, 50.05, 50.4)))
            im = C(('rw', w_), lambda w_=w_: neon(text_img(w_, 200, RED, F_SUB), RED, 22, 0.9))
            paste_center(img, im, 540 + hx * 1.5, 760 + k * 230 + hy * 1.5, alpha=a, scale=lerp(1.6, 1.0, u))
    img = img.convert('RGB')
    if t >= freeze_t:
        f = t - freeze_t
        img = img.filter(ImageFilter.GaussianBlur(5 * smooth(f / 0.2))).convert('RGBA')
        paste_center(img, C('plate', lambda: glow_img(1300, 900, (0, 0, 0), 0.8, 0.75)), 540, 930, alpha=smooth(f / 0.15))
        i1 = C('edin', lambda: neon(text_img('EL DINERO', 150, BONE, F_SUB), (200, 255, 220), 14, 0.4))
        i2 = C('eres', lambda: neon(text_img('ERES TÚ', 190, RED, F_SUB), RED, 28, 1.5))
        u = ease_out(f / 0.14)
        paste_center(img, i1, 540, 830, alpha=clamp(f / 0.08), scale=lerp(1.4, 1, u))
        u2 = ease_out(prog(f, 0.1, 0.26))
        sh = (1 - smooth(prog(f, 0.1, 0.4))) * 12
        paste_center(img, i2, 540 + random.Random(fi).uniform(-sh, sh), 1030 + random.Random(fi + 3).uniform(-sh, sh), alpha=clamp((f - 0.1) / 0.06), scale=lerp(1.7, 1, u2))
        img = img.convert('RGB')
    if t < T_H + 0.35:
        u = 1 - smooth(prog(t, T_H, T_H + 0.35))
        arr = np.asarray(img).astype(np.float32) * (1 - u) + np.array(BG, np.float32) * u
        img = Image.fromarray(arr.astype(np.uint8))
    return dark_sweep(img, prog(t, 53.95, T_I), horizontal=True)

# ================================================================= I: QUESTION (board wide)
def scene_question(t, fi):
    img = scene_board(t, fi).convert('RGBA')
    u = ease_out(prog(t, T_I + 0.1, T_I + 0.45))
    q1 = C('q1', lambda: text_img('¿A TI YA TE', 108, BONE, F_SUB))
    q2 = C('q2', lambda: text_img('OFRECIERON', 108, BONE, F_SUB))
    q3 = C('q3', lambda: neon(text_img('ALGO ASÍ?', 120, GREEN, F_SUB), GREEN, 20, 1.0))
    # dark plate for readability
    plate = C('plate', lambda: glow_img(1300, 900, (0, 0, 0), 0.8, 0.75))
    paste_center(img, plate, 540, 960, alpha=u)
    for k, q in enumerate([q1, q2, q3]):
        uk = ease_out(prog(t, T_I + 0.1 + k * 0.18, T_I + 0.45 + k * 0.18))
        paste_center(img, q, 540, 830 + k * 135 + (1 - uk) * 40, alpha=uk)
    img = img.convert('RGB')
    if t < T_I + 0.22:
        img = dark_sweep(img, 1 - prog(t, T_I, T_I + 0.22), horizontal=True, reverse=True)
    return dark_sweep(img, prog(t, 55.63, T_J), horizontal=False)

# ================================================================= J: CLOSE FILE
def scene_close(t, fi):
    lt = t - T_J
    hx, hy, hr = handheld(t, 0.5, 14)
    cam = Cam(x=lerp(80, -40, smooth(lt / 5)) + hx, y=lerp(-150, -250, smooth(lt / 5)) + hy, z=lerp(380, -650, smooth(lt / 5.1)),
              roll=lerp(2, -1, lt / 5) + hr, focus=DESK_Z - 15, ap=9)
    cover = ease_io(prog(t, 56.35, 57.15))
    L = desk_layers(t, True, cover, None)
    canvas = compose(L, cam)
    shade = C('shade', lambda: lamp_shade())
    render_layer(canvas, Layer(shade, cam.x + 520, cam.y - 700, cam.z + 420, res=1.0, blur_extra=14), cam)
    for dl in C('dustD', lambda: Dust(70, 7, area=(-900, -1300, 900, 1300), zr=(600, 1300))).layers(t, 1.0):
        render_layer(canvas, dl, cam)
    Xp, Yp, sp = screen_pos(150, -300, DESK_Z, cam)
    mult = pool_mask(Xp, Yp, 1300 * sp, 0.18, 1.2)
    beams = beam_layer(t, 1150, -150, 122, 16, 2400, (215, 245, 215), 0.17, seed=2)
    flash = smooth(prog(t, 60.55, 61.0))
    img = post(canvas, fi, t, beams=beams, mult=mult, bloom_amt=0.55, leak_amt=0.15 + 0.3 * prog(t, 59.8, 61), flash=flash,
               flash_color=(244, 242, 236))
    if t < T_J + 0.25:
        img = dark_sweep(img, 1 - prog(t, T_J, T_J + 0.25), horizontal=False, reverse=True)
    return img

# ================================================================= dispatcher
def frame(t, fi):
    if t < T_B: return scene_city(t, fi)
    if t < T_C: return scene_hands(t, fi)
    if t < T_D: return scene_queue(t, fi)
    if t < T_E: return scene_desk(t, fi)
    if t < 30.65: return scene_rise(t, fi)
    if t < T_H: return scene_board(t, fi)
    if t < T_I: return scene_phone(t, fi)
    if t < T_J: return scene_question(t, fi)
    return scene_close(t, fi)
