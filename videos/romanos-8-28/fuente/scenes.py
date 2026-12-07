# Escenas 1-9
from core import *
import random

DARKSTOPS = [(0, (9, 17, 29)), (0.45, (16, 30, 50)), (1, (8, 14, 24))]
_cache = {}
def C(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def dark_bg(t, c, warm=0.0):
    g = C(('dbg', round(warm, 2)), lambda: Image.fromarray(np.clip(vgrad(W + 120, H + 120, [
        (0, lerpc((9, 17, 29), (30, 24, 30), warm)), (0.45, lerpc((17, 31, 52), (52, 38, 40), warm)),
        (1, lerpc((8, 14, 24), (20, 16, 20), warm))]), 0, 255).astype(np.uint8)))
    z, dx, dy = c
    im = g.crop((int(60 + dx * 0.3), int(60 + dy * 0.3), int(60 + dx * 0.3) + W, int(60 + dy * 0.3) + H))
    # halo central suave
    return im

def halo(im, cx, cy, r, col, strength):
    k = ('halo', r)
    def mk():
        yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
        g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (r / 2.4) ** 2))
        return Image.fromarray((g * 255).astype(np.uint8))
    g = C(k, mk)
    m = g.point(lambda v: int(v * strength))
    im.paste(Image.new('RGB', g.size, col), (int(cx - r), int(cy - r)), m)

# =========================== ESCENA 1: CARTEL ===========================
def mk_sign():
    sw, sh = 880, 340
    rng = np.random.RandomState(5)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    n = Image.fromarray((rng.rand(20, 60) * 255).astype(np.uint8)).resize((sw, sh), Image.BICUBIC)
    n = np.asarray(n, np.float32) / 255
    grain = 0.5 + 0.5 * np.sin(yy * 0.32 + 7 * np.sin(xx * 0.004 + yy * 0.012) + n * 4)
    base = np.array([104, 68, 40], np.float32)
    wood = base[None, None] * (0.72 + 0.32 * grain[..., None]) * (0.9 + 0.15 * n[..., None])
    for py in (sh // 3, 2 * sh // 3):
        wood[py - 2:py + 2] *= 0.45
    wood[:, :] *= np.clip(0.75 + 0.25 * np.minimum(np.minimum(xx, sw - xx), np.minimum(yy, sh - yy))[..., None] / 30, 0, 1)
    img = Image.fromarray(np.clip(wood, 0, 255).astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, sw - 1, sh - 1], outline=(52, 33, 18), width=10)
    for (x, y) in ((40, 34), (sw - 40, 34), (40, sh - 34), (sw - 40, sh - 34)):
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(70, 66, 60), outline=(30, 28, 25), width=2)
    # letras pintadas
    lm = Image.new('L', (sw, sh), 0); ld = ImageDraw.Draw(lm)
    f = F('czb', 104)
    for i, s in enumerate(("Todo va a", "salir bien")):
        ld.text((sw / 2, 140 + i * 125), s, font=f, fill=255, anchor='ms')
    lma = np.asarray(lm, np.float32) / 255
    wear = 0.82 + 0.18 * n
    letters = np.zeros((sh, sw, 4), np.uint8)
    letters[..., :3] = (245, 241, 232); letters[..., 3] = (lma * wear * 255).astype(np.uint8)
    # tiempo de desprendimiento
    n2 = np.asarray(Image.fromarray((rng.rand(8, 24) * 255).astype(np.uint8)).resize((sw, sh), Image.BICUBIC), np.float32) / 255
    rt = 2.15 + 1.75 * (xx / sw) + 0.55 * n2 + 0.25 * (yy / sh) + 0.25 * (sh - yy > sh / 2)
    # partículas
    ys, xs = np.nonzero(lma > 0.5)
    sel = rng.choice(len(xs), 6500, replace=False)
    px, py = xs[sel].astype(np.float32), ys[sel].astype(np.float32)
    parts = dict(x=px, y=py, tr=rt[ys[sel], xs[sel]], vx=rng.normal(0, 30, 6500), vy=rng.uniform(-70, 5, 6500),
                 ph=rng.uniform(0, 6.28, 6500), sz=rng.choice([1, 1, 2], 6500))
    # grietas
    cracks = []
    for k in range(9):
        x, y = rng.uniform(60, sw - 60), rng.uniform(70, sh - 70)
        pts = [(x, y)]; a = rng.uniform(0, 6.28)
        for s in range(9):
            a += rng.normal(0, 0.7); L = rng.uniform(14, 34)
            x += math.cos(a) * L; y += math.sin(a) * L * 0.8
            pts.append((x, y))
        cracks.append((1.2 + k * 0.12, pts))
    return dict(wood=img, letters=Image.fromarray(letters), rt=rt, parts=parts, cracks=cracks, sw=sw, sh=sh)

S1TOK = None
def s1_tokens():
    l1 = [dict(text='Romanos', font='cg', size=78, color=CREAM), dict(text='8:28', font='cg', size=78, color=CREAM),
          dict(text='NO', font='cg', size=78, color=GOLDB, glow=8), dict(text='dice', font='cg', size=78, color=CREAM)]
    s2 = fit_size('«TODO VA A SALIR BIEN»', 'czb', 960, 90)
    l2 = [dict(text='«TODO VA A SALIR BIEN»', font='czb', size=s2, color=GOLDB, glow=12)]
    layout(l1, 980, W / 2, 520); layout(l2, 1000, W / 2, 625)
    return l1, l2

def scene1(t):
    c = cam(t, 0, push=0.012)
    im = dark_bg(t, c)
    paste_big(im, t, False, c[1], c[2])
    s = C('sign', mk_sign)
    sw, sh = s['sw'], s['sh']
    sx, sy = W / 2 - sw / 2, 1180 + 6 * math.sin(t * 1.3)
    z = c[0]
    # cuerdas
    d = ImageDraw.Draw(im)
    for xr in (120, sw - 120):
        x0, y0 = P(c, sx + xr, sy + 10); x1, y1 = P(c, sx + xr + (xr - sw / 2) * 0.15, -60)
        d.line([x1, y1, x0, y0], fill=(120, 96, 62), width=max(2, int(5 * z)))
    sign = s['wood'].copy()
    sd = ImageDraw.Draw(sign)
    # grietas
    for t0, pts in s['cracks']:
        u = clamp((t - t0) / 0.9)
        if u <= 0: continue
        n = max(2, int(len(pts) * u))
        sd.line(pts[:n], fill=(30, 20, 12, 255), width=3)
        sd.line([(x + 1.5, y + 1.5) for x, y in pts[:n]], fill=(160, 120, 70, 120), width=1)
    mask = np.asarray(s['letters'].getchannel('A'), np.float32) * (s['rt'] > t)
    let = s['letters'].copy(); let.putalpha(Image.fromarray(mask.astype(np.uint8)))
    sign = Image.alpha_composite(sign, let)
    for t0, pts in s['cracks']:
        u = clamp((t - t0) / 0.9)
        if u <= 0: continue
        n = max(2, int(len(pts) * u))
        sd2 = ImageDraw.Draw(sign); sd2.line(pts[:n], fill=(40, 28, 16, 230), width=2)
    sz = (int(sw * z), int(sh * z))
    sign = sign.resize(sz, Image.BILINEAR)
    px, py = P(c, sx, sy)
    im.paste(sign, (int(px), int(py)), sign)
    # partículas de polvo de letras
    p = s['parts']
    dt = t - p['tr']
    on = dt > 0
    if on.any():
        a = np.asarray(im, np.float32)
        dtt = dt[on]
        x = p['x'][on] + p['vx'][on] * dtt + 18 * np.sin(dtt * 3 + p['ph'][on]) * dtt
        y = p['y'][on] + p['vy'][on] * dtt + 0.5 * 330 * dtt ** 2
        al = np.clip(1 - dtt / 1.9, 0, 1)
        X = ((sx + x - 540) * z + 540 + c[1]).astype(np.int32); Y = ((sy + y - 960) * z + 960 + c[2]).astype(np.int32)
        ok = (X >= 0) & (X < W - 2) & (Y >= 0) & (Y < H - 2)
        X, Y, al, dtt = X[ok], Y[ok], al[ok], dtt[ok]
        col = np.stack([lerp(245, 217, np.clip(dtt, 0, 1)), lerp(241, 181, np.clip(dtt, 0, 1)), lerp(232, 106, np.clip(dtt, 0, 1))], 1)
        for oy in (0, 1):
            for ox in (0, 1):
                cur = a[Y + oy, X + ox]
                a[Y + oy, X + ox] = cur * (1 - al[:, None]) + col * al[:, None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    l1, l2 = C('s1tok', s1_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    draw_tokens(im, l1, 100, ox, oy)
    sc = 1.0 + 0.012 * t
    for tk in l2:
        put(im, word_img(tk['text'], tk['font'], tk['size'], tk['color'], glow=tk['glow']), tk['x'] + ox, tk['y'] + oy, 1.0, 1.0)
    return im, 0.0

# =========================== ESCENA 2: VERSÍCULO 8:28 ===========================
V828 = "«Y sabemos que a los que aman a Dios, todas las cosas les ayudan a bien, esto es, a los que conforme a su propósito son llamados.»"
V828T = [6.12, 6.2, 6.56, 6.88, 6.94, 7.08, 7.22, 7.48, 7.66, 7.9, 8.5, 8.76, 9.1, 9.32, 9.76, 9.84, 10.44, 10.78, 11.42, 11.5, 11.6, 11.72, 12.15, 12.3, 12.44, 13.06, 13.36]

def s2_tokens():
    tk = toks(V828, 'cg', 84, (243, 234, 211), gold=(3, 4, 5, 6, 7, 8, 14, 15), goldcol=GOLDB, glow=10,
              times=[x - 0.06 for x in V828T])
    hgt = layout(tk, 900, W / 2, 0, lh=1.18)
    off = 930 - hgt / 2
    for t_ in tk: t_['y'] += off
    cite = [dict(text='Romanos 8:28 (RVR1960)', font='cz', size=40, color=GOLDB, ta=6.4)]
    layout(cite, 900, W / 2, off + hgt + 40)
    return tk, cite, off, hgt

def scene2(t):
    c = cam(t, 6, push=0.008)
    im = dark_bg(t, c)
    paste_big(im, t, False, c[1], c[2])
    tk, cite, off, hgt = C('s2tok', s2_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    # marco dorado que se dibuja
    d = ImageDraw.Draw(im)
    u = eo((t - 6.0) / 1.2)
    x0, y0, x1, y1 = 70 + ox, off - 90 + oy, W - 70 + ox, off + hgt + 140 + oy
    per = 2 * ((x1 - x0) + (y1 - y0))
    L = per * u
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    acc = 0
    for i in range(4):
        a, b = pts[i], pts[i + 1]
        seg = math.dist(a, b)
        if L <= acc: break
        f = min(1, (L - acc) / seg)
        d.line([a, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)], fill=(120, 96, 56), width=2)
        acc += seg
    for (cx_, cy_) in pts[:4]:
        if u > 0.2: d.ellipse([cx_ - 5, cy_ - 5, cx_ + 5, cy_ + 5], fill=GOLDB)
    halo(im, 540 + ox, off + hgt / 2 + oy, 520, (60, 48, 30), 0.5)
    draw_tokens(im, tk, t, ox, oy)
    draw_tokens(im, cite, t, ox, oy)
    return im, 0.0

# =========================== ESCENA 3: PÁGINA DE ROMANOS 8 ===========================
VERSES = [
    (17, "Y si hijos, también herederos; herederos de Dios y coherederos con Cristo, si es que padecemos juntamente con él, para que juntamente con él seamos glorificados.", None),
    (18, "Pues tengo por cierto que las aflicciones del tiempo presente no son comparables con la gloria venidera que en nosotros ha de manifestarse.", [(5, 10)]),
    (19, "Porque el anhelo ardiente de la creación es el aguardar la manifestación de los hijos de Dios.", None),
    (20, "Porque la creación fue sujetada a vanidad, no por su propia voluntad, sino por causa del que la sujetó en esperanza;", None),
    (21, "porque también la creación misma será libertada de la esclavitud de corrupción, a la libertad gloriosa de los hijos de Dios.", None),
    (22, "Porque sabemos que toda la creación gime a una, y a una está con dolores de parto hasta ahora;", [(3, 9)]),
    (23, "y no sólo ella, sino que también nosotros mismos, que tenemos las primicias del Espíritu, nosotros también gemimos dentro de nosotros mismos, esperando la adopción, la redención de nuestro cuerpo.", [(5, 8), (15, 16)]),
    (24, "Porque en esperanza fuimos salvos; pero la esperanza que se ve, no es esperanza; porque lo que alguno ve, ¿a qué esperarlo?", None),
    (25, "Pero si esperamos lo que no vemos, con paciencia lo aguardamos.", None),
    (26, "Y de igual manera el Espíritu nos ayuda en nuestra debilidad; pues qué hemos de pedir como conviene, no lo sabemos, pero el Espíritu mismo intercede por nosotros con gemidos indecibles.", [(20, 29)]),
    (27, "Mas el que escudriña los corazones sabe cuál es la intención del Espíritu, porque conforme a la voluntad de Dios intercede por los santos.", None),
    (28, "Y sabemos que a los que aman a Dios, todas las cosas les ayudan a bien, esto es, a los que conforme a su propósito son llamados.", [(3, 8), (14, 15)]),
    (29, "Porque a los que antes conoció, también los predestinó para que fuesen hechos conformes a la imagen de su Hijo, para que él sea el primogénito entre muchos hermanos.", None),
    (30, "Y a los que predestinó, a éstos también llamó; y a los que llamó, a éstos también justificó; y a los que justificó, a éstos también glorificó.", None),
    (31, "¿Qué, pues, diremos a esto? Si Dios es por nosotros, ¿quién contra nosotros?", None),
    (32, "El que no escatimó ni a su propio Hijo, sino que lo entregó por todos nosotros, ¿cómo no nos dará también con él todas las cosas?", None),
]
PS = 1.5      # resolución del pergamino
PM = 420      # margen lógico alrededor de la página
PFS = 33

def mk_page():
    # maqueta lógica
    y = 230
    blocks = {}
    allt = []
    for num, txt, keys in VERSES:
        tk = [dict(text=str(num), font='czb', size=22, color=GOLD, rise=-12, spf=0.6, num=True)]
        words = txt.split(' ')
        gold = set()
        for a_, b_ in (keys or []):
            gold |= set(range(a_, b_ + 1))
        for i, w in enumerate(words):
            tk.append(dict(text=w, font='cg', size=PFS, color=NAVY, g=(i in gold)))
        h = layout(tk, 840, 120, y, lh=1.36, align='left')
        blocks[num] = (y, y + h, tk)
        allt += tk
        y += h + 16
    PH = y + 140
    PWL = 1080
    TW, TH = int((PWL + 2 * PM) * PS), int((PH + 2 * PM) * PS)
    # fondo escritorio + página
    desk = vgrad(TW, TH, [(0, (226, 216, 194)), (1, (214, 202, 178))])
    base = Image.fromarray(desk.astype(np.uint8))
    sh = Image.new('L', (TW, TH), 0)
    ImageDraw.Draw(sh).rectangle([PM * PS + 20, PM * PS + 30, (PM + PWL) * PS + 20, (PM + PH) * PS + 30], fill=140)
    sh = sh.filter(ImageFilter.GaussianBlur(30))
    base.paste(Image.new('RGB', (TW, TH), (120, 100, 70)), (0, 0), sh)
    rng = np.random.RandomState(2)
    pw, ph = int(PWL * PS), int(PH * PS)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    nn = np.asarray(Image.fromarray((rng.rand(30, 18) * 255).astype(np.uint8)).resize((pw, ph), Image.BICUBIC), np.float32) / 255
    edge = np.minimum(np.minimum(xx, pw - xx), np.minimum(yy, ph - yy)) / (60 * PS)
    paper = np.array(CREAM, np.float32)[None, None] * (0.965 + 0.035 * nn[..., None])
    paper *= (0.9 + 0.1 * np.clip(edge, 0, 1))[..., None]
    paper[..., 2] *= 0.985
    base.paste(Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)), (int(PM * PS), int(PM * PS)))
    d = ImageDraw.Draw(base)
    def X(v): return (v + PM) * PS
    # encabezado
    fh = F('czb', int(58 * PS))
    d.text((X(540), X(120)), "ROMANOS 8", font=fh, fill=NAVY, anchor='ms')
    d.line([X(330), X(155), X(750), X(155)], fill=GOLD, width=int(2 * PS))
    d.ellipse([X(536), X(151), X(544), X(159)], fill=GOLD)
    faint = lerpc(CREAM, NAVY, 0.42)
    faintg = lerpc(CREAM, GOLD, 0.6)
    for tk in allt:
        f = F(tk['font'], int(tk['size'] * PS))
        d.text((X(tk['x']), X(tk['y'])), tk['text'], font=f, fill=faintg if tk.get('num') else faint, anchor='ls')
    # capas iluminadas por versículo
    lit = {}
    for num in (18, 22, 23, 26, 28):
        y0, y1, tk = blocks[num]
        bx0, by0, bx1, by1 = 90, y0 - 18, 990, y1 + 4
        ow, oh = int((bx1 - bx0) * PS), int((by1 - by0) * PS)
        ov = Image.new('RGBA', (ow, oh), (0, 0, 0, 0))
        band = Image.new('L', (ow, oh), 0)
        ImageDraw.Draw(band).rounded_rectangle([10, 10, ow - 10, oh - 10], radius=int(14 * PS), fill=80)
        band = band.filter(ImageFilter.GaussianBlur(10))
        bl = Image.new('RGBA', (ow, oh), (236, 214, 160, 0)); bl.putalpha(band)
        ov = Image.alpha_composite(ov, bl)
        # brillo detrás de las claves
        gl = Image.new('L', (ow, oh), 0); gd = ImageDraw.Draw(gl)
        for t_ in tk:
            if t_.get('g'):
                f = F('cg', int(PFS * PS))
                gd.text(((t_['x'] - bx0) * PS, (t_['y'] - by0) * PS), t_['text'], font=f, fill=255, anchor='ls')
        gl = gl.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.55))
        gli = Image.new('RGBA', (ow, oh), (230, 190, 100, 0)); gli.putalpha(gl)
        ov = Image.alpha_composite(ov, gli)
        od = ImageDraw.Draw(ov)
        for t_ in tk:
            f = F(t_['font'], int(t_['size'] * PS))
            col = GOLD if (t_.get('g') or t_.get('num')) else NAVY
            od.text(((t_['x'] - bx0) * PS, (t_['y'] - by0) * PS), t_['text'], font=f, fill=col + (255,), anchor='ls')
        lit[num] = (ov, bx0, by0)
    centers = {n: (540, (b[0] + b[1]) / 2) for n, b in blocks.items()}
    return dict(base=base, lit=lit, centers=centers, PH=PH)

def s3_cam(t, pg):
    cen = pg['centers']
    pc = (540, pg['PH'] / 2 + 60)
    keys = [(14.3, cen[28], 2.05), (14.55, cen[28], 2.0), (16.9, (540, cen[28][1] - 260), 0.70), (17.95, (540, cen[28][1] - 300), 0.74),
            (18.75, cen[18], 1.22), (21.5, cen[18], 1.27), (22.3, cen[22], 1.22), (24.8, cen[22], 1.27),
            (25.55, cen[23], 1.2), (27.9, cen[23], 1.25), (28.65, cen[26], 1.2), (30.0, cen[26], 1.25)]
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if a[0] <= t <= b[0]:
            u = ss((t - a[0]) / (b[0] - a[0]))
            # el zoom se interpola en log para un movimiento natural
            z = math.exp(lerp(math.log(a[2]), math.log(b[2]), u))
            return lerp(a[1][0], b[1][0], u), lerp(a[1][1], b[1][1], u), z
    a = keys[0] if t < keys[0][0] else keys[-1]
    return a[1][0], a[1][1], a[2]

LIT_T = {28: 14.3, 18: 19.3, 22: 22.95, 23: 26.2, 26: 28.6}

def scene3(t):
    pg = C('page', mk_page)
    cx, cy, z = s3_cam(t, pg)
    cx += 10 * math.sin(t * 0.5); cy += 8 * math.sin(t * 0.4)
    # región lógica visible
    hw, hh = 540 / z, 960 / z
    bx0, by0 = (cx - hw + PM) * PS, (cy - hh + PM) * PS
    bx1, by1 = (cx + hw + PM) * PS, (cy + hh + PM) * PS
    ix0, iy0, ix1, iy1 = int(bx0) - 2, int(by0) - 2, int(bx1) + 3, int(by1) + 3
    reg = pg['base'].crop((ix0, iy0, ix1, iy1))
    for num, tl in LIT_T.items():
        a = ramp(t, tl, 0.5)
        if num == 28: a = 1.0 - 0.45 * ramp(t, 17.0, 1.0)
        if a <= 0.01: continue
        ov, ox, oy = pg['lit'][num]
        px, py = int((ox + PM) * PS) - ix0, int((oy + PM) * PS) - iy0
        if px > reg.width or py > reg.height or px + ov.width < 0 or py + ov.height < 0: continue
        m = ov.getchannel('A')
        if a < 0.99: m = m.point(lambda v, a=a: int(v * a))
        reg.paste(ov, (px, py), m)
    im = reg.resize((W, H), Image.BICUBIC, box=(bx0 - ix0, by0 - iy0, bx1 - ix0, by1 - iy0))
    return im, 1.0

# =========================== ESCENA 4a: PAISAJE SECO ===========================
def mk_land():
    sky = vgrad(W + 200, H + 200, [(0, (12, 20, 36)), (0.35, (40, 36, 56)), (0.58, (120, 74, 58)), (0.66, (196, 126, 66)), (0.7, (60, 40, 34)), (1, (24, 18, 16))])
    sky = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    rng = np.random.RandomState(4)
    def hill(base, amp, seed):
        r = np.random.RandomState(seed)
        xs = np.arange(-100, W + 300, 10)
        ys = base + sum(amp / (k + 1) * np.sin(xs * 0.004 * (k + 1) + r.uniform(0, 6)) for k in range(4))
        return list(zip(xs, ys))
    h1, h2 = hill(1290, 60, 1), hill(1350, 40, 2)
    # árbol
    def branch(depth, L, ang):
        n = dict(L=L, a=ang, ch=[])
        if depth > 0:
            k = 2 if depth < 6 else 3
            for i in range(k):
                n['ch'].append(branch(depth - 1, L * rng.uniform(0.62, 0.8), rng.uniform(-0.65, 0.65)))
        return n
    tree = branch(7, 170, 0)
    cracks = []
    for k in range(26):
        x, y = rng.uniform(-50, W + 50), rng.uniform(1420, 1900)
        pts = [(x, y)]
        a = rng.uniform(0, 6.28)
        for s in range(6):
            a += rng.normal(0, 0.8); x += math.cos(a) * 40; y += math.sin(a) * 14; pts.append((x, y))
        cracks.append(pts)
    return dict(sky=sky, h1=h1, h2=h2, tree=tree, cracks=cracks)

def draw_tree(d, node, x, y, ang, w, t, c, depth=0):
    sway = 0.035 * (depth + 1) * math.sin(t * 1.4 + depth * 0.7) + 0.015 * math.sin(t * 3.1 + depth)
    a = ang + node['a'] + sway
    x2 = x + node['L'] * math.sin(a); y2 = y - node['L'] * math.cos(a)
    p1 = P(c, x, y); p2 = P(c, x2, y2)
    d.line([p1, p2], fill=(10, 9, 12), width=max(1, int(w * c[0])))
    for ch in node['ch']:
        draw_tree(d, ch, x2, y2, a, w * 0.68, t, c, depth + 1)

def figure(d, c, x, yb, h, phase, col=(9, 10, 14)):
    sw_ = math.sin(phase)
    hip = (x, yb - 0.47 * h); sh_ = (x + 0.07 * h, yb - 0.80 * h)
    head = (x + 0.15 * h, yb - 0.86 * h)
    lw = 0.085 * h
    for s in (1, -1):
        foot = (x + s * sw_ * 0.16 * h, yb)
        knee = (x + s * sw_ * 0.06 * h + 0.03 * h, yb - 0.24 * h)
        d.line([P(c, *hip), P(c, *knee), P(c, *foot)], fill=col, width=int(lw * c[0]), joint='curve')
        hand = (x + 0.06 * h - s * sw_ * 0.06 * h, yb - 0.45 * h)
        d.line([P(c, *sh_), P(c, *hand)], fill=col, width=int(lw * 0.75 * c[0]))
    d.line([P(c, *hip), P(c, *sh_)], fill=col, width=int(0.17 * h * c[0]))
    r = 0.075 * h * c[0]
    hx, hy = P(c, *head)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)

V826 = "«…el Espíritu mismo intercede por nosotros con gemidos indecibles»"
V826T = [29.5, 29.6, 29.95, 30.12, 30.62, 30.88, 31.26, 31.62, 32.1]
def s4_tokens():
    tk = toks(V826, 'cg', 70, (243, 234, 211), gold=(3,), glow=10, times=[x - 0.06 for x in V826T])
    h = layout(tk, 900, W / 2, 560, lh=1.18)
    cite = [dict(text='Romanos 8:26', font='cz', size=38, color=GOLDB, ta=29.6)]
    layout(cite, 900, W / 2, 560 + h + 24)
    return tk, cite

def mk_beam():
    bw, bh = 1300, 2200
    m = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(m).polygon([(760, -50), (960, -50), (760, bh), (240, bh)], fill=255)
    return m.filter(ImageFilter.GaussianBlur(50))

def scene4a(t):
    lnd = C('land', mk_land)
    c = cam(t, 29.4, push=0.01)
    z, dx, dy = c
    im = lnd['sky'].crop((int(100 + dx * 0.2), int(100 + dy * 0.2 + (t - 29.4) * 3), int(100 + dx * 0.2) + W, int(100 + dy * 0.2 + (t - 29.4) * 3) + H))
    # sol bajo
    sy = 1215 + (t - 29.4) * 6
    halo(im, 540 + dx * 0.2, sy, 420, (230, 150, 70), 0.55)
    d = ImageDraw.Draw(im)
    d.ellipse([540 + dx * 0.2 - 85, sy - 85, 540 + dx * 0.2 + 85, sy + 85], fill=(246, 196, 120))
    paste_big(im, t, False, dx, dy, ycenter=760)
    # colinas
    def poly(pts, k, col, bottom=H + 50):
        q = [P(c, x, y, k) for x, y in pts]
        d.polygon(q + [(q[-1][0], bottom), (q[0][0], bottom)], fill=col)
    poly(lnd['h1'], 0.5, (44, 32, 36))
    poly(lnd['h2'], 0.75, (30, 22, 24))
    # suelo seco
    gp = [(-200, 1390), (W + 300, 1375)]
    poly(gp, 1.0, (34, 25, 21))
    for pts in lnd['cracks']:
        d.line([P(c, x, y) for x, y in pts], fill=(70, 50, 34), width=2)
    # árbol
    draw_tree(d, lnd['tree'], 270, 1395, 0.0, 26, t, c)
    # haz de luz (en «intercede»)
    ba = ramp(t, 30.1, 0.8) * 0.75
    # siluetas caminando
    for i, (x0, hh) in enumerate(((560, 190), (690, 176), (820, 200))):
        x = x0 + (t - 29.4) * 16
        figure(d, c, x, 1400 + i * 6, hh, (t - 29.4) * 2.4 + i * 1.7,
               col=lerpc((9, 10, 14), (40, 30, 18), ba))
    if ba > 0.01:
        bm = C('beam', mk_beam).point(lambda v, a=ba: int(v * a))
        full = Image.new('L', (W, H), 0)
        full.paste(bm, (int(60 + dx), int(dy * 0.5)))
        a = np.asarray(im, np.float32)
        s_ = np.asarray(full, np.float32)[..., None] / 255
        col = np.array((255, 224, 150), np.float32)
        a = 255 - (255 - a) * (1 - s_ * col / 255)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    tk, cite = C('s4tok', s4_tokens)
    fo = 1 - ramp(t, 33.0, 0.6)
    draw_tokens(im, tk, t, dx * 0.5, dy * 0.5, alpha=fo)
    draw_tokens(im, cite, t, dx * 0.5, dy * 0.5, alpha=fo)
    return im, 0.0

# =========================== ESCENA 4b: PALABRAS QUE CAEN ===========================
FALL = [('TRIBULACIÓN', 37.7), ('ANGUSTIA', 38.9), ('HAMBRE', 39.96), ('PELIGRO', 40.84)]
_stone = {}
def stone_word(text):
    if text in _stone: return _stone[text]
    size = fit_size(text, 'czb', 860, 118)
    f = F('czb', size)
    asc, desc = f.getmetrics()
    w, h = int(f.getlength(text)) + 40, asc + desc + 40
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text((20, 20 + asc), text, font=f, fill=255, anchor='ls')
    rng = np.random.RandomState(len(text))
    n = np.asarray(Image.fromarray((rng.rand(h // 6 + 1, w // 6 + 1) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    n2 = rng.rand(h, w).astype(np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    v = 150 + 70 * n + 25 * n2 - 60 * yy
    rgb = np.stack([v * 1.02, v * 0.98, v * 0.9], -1)
    st = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert('RGBA')
    st.putalpha(m)
    edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1))
    ed = Image.new('RGBA', (w, h), GOLDB + (0,)); ed.putalpha(edge.point(lambda v: min(255, v * 2)))
    sh = Image.new('RGBA', (w, h + 20), (0, 0, 0, 0))
    shm = Image.new('L', (w, h + 20), 0); shm.paste(m, (0, 14)); shm = shm.filter(ImageFilter.GaussianBlur(8))
    sh.putalpha(shm.point(lambda v: int(v * 0.8)))
    out = Image.new('RGBA', (w, h + 20), (0, 0, 0, 0))
    out = Image.alpha_composite(out, sh)
    o2 = Image.new('RGBA', (w, h + 20), (0, 0, 0, 0)); o2.paste(st, (0, 0)); out = Image.alpha_composite(out, o2)
    o3 = Image.new('RGBA', (w, h + 20), (0, 0, 0, 0)); o3.paste(ed, (0, 0)); out = Image.alpha_composite(out, o3)
    _stone[text] = (out, asc + 20)
    return _stone[text]

def scene4b(t):
    # sacudida de cámara en cada impacto
    shake = 0
    for _, ts in FALL:
        dtt = t - (ts + 0.05)
        if 0 <= dtt < 0.4: shake += 14 * (1 - dtt / 0.4) * math.sin(dtt * 70)
    c = cam(t, 36, push=0.006)
    c = (c[0], c[1] + shake, c[2] + shake * 0.6)
    im = dark_bg(t, c)
    paste_big(im, t, False, c[1], c[2])
    lnd = C('land', mk_land)
    d = ImageDraw.Draw(im)
    # suelo agrietado tenue
    for pts in lnd['cracks']:
        d.line([P(c, x, y - 80) for x, y in pts], fill=(34, 44, 60), width=2)
    ox, oy = c[1] * 0.6, c[2] * 0.6
    cite = C('s4bcite', lambda: (lambda tk: (layout(tk, 900, W / 2, 1480), tk)[1])([dict(text='Romanos 8:35', font='cz', size=44, color=GOLDB, ta=36.3)]))
    draw_tokens(im, cite, t, ox, oy)
    ys = [740, 935, 1130, 1325]
    for i, (word, ts) in enumerate(FALL):
        t0 = ts - 0.32
        if t < t0: continue
        img, asc = stone_word(word)
        u = clamp((t - t0) / 0.37)
        yt = ys[i]
        y = lerp(-250, yt, u * u)
        sc = 1.0
        if u >= 1:
            dtt = t - (t0 + 0.37)
            y = yt - 18 * math.exp(-dtt * 9) * abs(math.sin(dtt * 22))
        im.paste(img, (int(W / 2 - img.width / 2 + ox), int(y - asc + oy)), img)
        # polvo del impacto
        dtt = t - (t0 + 0.37)
        if 0 <= dtt < 1.0:
            rng = np.random.RandomState(i)
            for k in range(40):
                ang = rng.uniform(math.pi * 1.05, math.pi * 1.95); sp = rng.uniform(80, 340)
                px = W / 2 + rng.uniform(-img.width / 2, img.width / 2) + math.cos(ang) * sp * dtt + ox
                py = yt + 18 + math.sin(ang) * sp * dtt * 0.4 + 120 * dtt * dtt + oy
                r = rng.uniform(2, 5) * (1 - dtt)
                a = int(200 * (1 - dtt))
                col = lerpc((20, 28, 42), (200, 180, 140), (1 - dtt) * 0.8)
                d.ellipse([px - r, py - r, px + r, py + r], fill=col)
    return im, 0.0

# =========================== ESCENA 5: ¿QUÉ ES ESE BIEN? + 8:29 ===========================
def s5_tokens():
    q1 = toks("¿Qué es ese", 'cg', 96, (243, 234, 211), times=[42.6, 42.76, 42.96])
    q2 = [dict(text='«bien»?', font='czb', size=170, color=GOLDB, glow=16, ta=43.12)]
    layout(q1, 900, W / 2, 700); layout(q2, 900, W / 2, 810)
    v = "«…para que fuesen hechos conformes a la imagen de su Hijo…»"
    times = [46.4, 46.55, 46.7, 47.32, 47.62, 48.44, 48.6, 48.68, 49.06, 49.26, 49.44]
    tk = toks(v, 'cg', 84, (243, 234, 211), gold=(7, 8, 9, 10), goldcol=(240, 205, 125), glow=14, times=[x - 0.06 for x in times])
    h = layout(tk, 640, W / 2, 0, lh=1.18)
    for t_ in tk: t_['y'] += 990 - h / 2
    cite = [dict(text='Romanos 8:29', font='cz', size=42, color=GOLDB, ta=45.55)]
    layout(cite, 900, W / 2, 990 + h / 2 + 60)
    return q1, q2, tk, cite

def scene5(t):
    c = cam(t, 41.7, push=0.008)
    im = dark_bg(t, c)
    paste_big(im, t, False, c[1], c[2])
    q1, q2, tk, cite = C('s5tok', s5_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    fo = 1 - ramp(t, 44.0, 0.5)
    lift = -60 * ramp(t, 44.0, 0.5)
    halo(im, 540 + ox, 900 + oy, 520, (70, 55, 30), 0.6 * fo)
    draw_tokens(im, q1, t, ox, oy + lift, alpha=fo)
    draw_tokens(im, q2, t, ox, oy + lift, alpha=fo, pop=0.12)
    # marco ovalado (retrato / «imagen»)
    u = eo((t - 44.3) / 1.4)
    if u > 0:
        d = ImageDraw.Draw(im)
        halo(im, 540 + ox, 990 + oy, 560, (80, 64, 34), 0.75 * u)
        for k, (rx, ry, wdt, col) in enumerate(((380, 560, 3, GOLDB), (400, 582, 1, (150, 122, 70)))):
            bb = [540 - rx + ox, 990 - ry + oy, 540 + rx + ox, 990 + ry + oy]
            d.arc(bb, -90, -90 + 360 * u, fill=col, width=wdt)
        if u > 0.9:
            for ang in (0, 90, 180, 270):
                a = math.radians(ang)
                x = 540 + ox + 390 * math.cos(a); y = 990 + oy + 571 * math.sin(a)
                d.regular_polygon((x, y, 10), 4, rotation=45, fill=GOLDB)
    draw_tokens(im, tk, t, ox, oy)
    draw_tokens(im, cite, t, ox, oy)
    return im, 0.0

# =========================== ESCENA 6: EL ALFARERO ===========================
def mk_hand():
    w, h = 300, 260
    m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    d.ellipse([20, 70, 170, 200], fill=255)
    for i, (fx_, fy_, L) in enumerate(((150, 85, 120), (160, 112, 132), (160, 140, 124), (150, 168, 100))):
        d.line([fx_, fy_, fx_ + L, fy_ - 8 + i * 6], fill=255, width=26)
        d.ellipse([fx_ + L - 13, fy_ - 8 + i * 6 - 13, fx_ + L + 13, fy_ - 8 + i * 6 + 13], fill=255)
    d.line([60, 90, 120, 30], fill=255, width=28)
    d.ellipse([106, 16, 134, 44], fill=255)
    glow = m.filter(ImageFilter.GaussianBlur(18))
    edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    fill = m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.33))
    a = np.maximum(np.maximum(np.asarray(glow, np.float32) * 0.8, np.asarray(fill, np.float32)), np.asarray(edge, np.float32) * 0.9)
    img = Image.new('RGBA', (w, h), (255, 236, 190, 0)); img.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return img

def vase_r(hh, p):
    lump = 40 + 120 * math.sqrt(max(0, 1 - hh ** 2))
    vase = 95 + 95 * math.exp(-((hh - 0.35) / 0.22) ** 2) - 35 * math.exp(-((hh - 0.82) / 0.1) ** 2) + 10 * (hh > 0.93)
    return lerp(lump, vase, p)

def s6_tokens():
    l1 = toks("Dios usa incluso lo que duele", 'cgi', 68, (243, 234, 211), times=[53.0, 53.22, 53.46, 53.86, 54.1, 54.24])
    layout(l1, 960, W / 2, 470)
    sz = 66
    l2 = toks("para hacerte más parecido a Jesús", 'czb', sz, GOLDB, gold=tuple(range(6)), glow=12, times=[54.7, 55.1, 55.48, 55.82, 56.28, 56.42])
    layout(l2, 960, W / 2, 580, lh=1.25)
    return l1, l2

def scene6(t):
    c = cam(t, 50, push=0.010)
    im = dark_bg(t, c, warm=0.25)
    paste_big(im, t, False, c[1], c[2])
    d = ImageDraw.Draw(im)
    p = ss((t - 50.0) / 6.0)
    cx, base = 540, 1420
    VH = lerp(260, 470, p)
    om = t * 2.2
    halo(im, *P(c, cx, base - 200), 560, (70, 52, 28), 0.7)
    # torno
    wx, wy = P(c, cx, base + 18)
    rx, ry = 320 * c[0], 62 * c[0]
    d.ellipse([wx - rx, wy - ry + 26, wx + rx, wy + ry + 26], outline=(120, 96, 56), width=2)
    d.ellipse([wx - rx, wy - ry, wx + rx, wy + ry], outline=GOLDB, width=3)
    for k in range(18):
        a = om + k * 2 * math.pi / 18
        if math.sin(a) > -0.1:
            x1, y1 = wx + rx * 0.78 * math.cos(a), wy + ry * 0.78 * math.sin(a)
            x2, y2 = wx + rx * 0.95 * math.cos(a), wy + ry * 0.95 * math.sin(a)
            d.line([x1, y1, x2, y2], fill=(170, 140, 84), width=2)
    px_, py_ = P(c, cx, base + 120)
    d.line([wx - 40, wy + 30, px_ - 70, py_ + 120], fill=(110, 88, 52), width=2)
    d.line([wx + 40, wy + 30, px_ + 70, py_ + 120], fill=(110, 88, 52), width=2)
    # vasija
    N = 40
    left, right = [], []
    for i in range(N + 1):
        hh = i / N
        r = vase_r(hh, p) * (1 + 0.015 * math.sin(om * 3 + hh * 9))
        y = base - hh * VH
        left.append(P(c, cx - r, y)); right.append(P(c, cx + r, y))
    body = left + right[::-1]
    fillim = Image.new('L', (W, H), 0); ImageDraw.Draw(fillim).polygon(body, fill=70)
    im.paste(Image.new('RGB', (W, H), (92, 62, 40)), (0, 0), fillim)
    d = ImageDraw.Draw(im)
    # anillos girando
    for j in range(1, 9):
        hh = j / 9
        r = vase_r(hh, p)
        y = base - hh * VH
        for k in range(14):
            a = om * 1.0 + k * 2 * math.pi / 14 + j * 0.4
            if math.sin(a) > 0:
                x1, y1 = P(c, cx + r * math.cos(a), y + r * 0.16 * math.sin(a))
                x2, y2 = P(c, cx + r * math.cos(a + 0.12), y + r * 0.16 * math.sin(a + 0.12))
                d.line([x1, y1, x2, y2], fill=(196, 160, 96), width=2)
    d.line(left, fill=GOLDB, width=3, joint='curve'); d.line(right, fill=GOLDB, width=3, joint='curve')
    rt_ = vase_r(1.0, p)
    tx, ty = P(c, cx, base - VH)
    d.ellipse([tx - rt_ * c[0], ty - rt_ * 0.16 * c[0], tx + rt_ * c[0], ty + rt_ * 0.16 * c[0]], outline=GOLDB, width=3)
    # manos de luz
    hand = C('hand', mk_hand)
    hl = hand.transpose(Image.FLIP_LEFT_RIGHT)
    hh = 0.45 + 0.18 * math.sin(t * 1.3)
    r = vase_r(hh, p)
    y = base - hh * VH
    ha = 0.55 + 0.2 * math.sin(t * 2.0)
    for img, sgn in ((hand, -1), (hl, 1)):
        x, yy = P(c, cx + sgn * (r + 10), y)
        hs = img.resize((int(img.width * 0.9 * c[0]), int(img.height * 0.9 * c[0])), Image.BILINEAR)
        m = hs.getchannel('A').point(lambda v, a=ha: int(v * a))
        if sgn < 0: pos = (int(x - hs.width + 20), int(yy - hs.height / 2))
        else: pos = (int(x - 20), int(yy - hs.height / 2))
        im.paste(hs, pos, m)
    l1, l2 = C('s6tok', s6_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    draw_tokens(im, l1, t, ox, oy)
    draw_tokens(im, l2, t, ox, oy)
    return im, 0.0

# =========================== ESCENA 7a: EL GIRO ===========================
def s7a_tokens():
    a = toks("«Todo es bueno»", 'cg', 104, (230, 222, 204), times=[57.7, 58.06, 58.3])
    layout(a, 900, W / 2, 640)
    b = toks("Dios no desperdicia nada", 'czb', 92, GOLDB, gold=(0, 1, 2, 3), glow=16, times=[59.22, 59.8, 60.26, 60.92])
    b.insert(2, dict(text='\n', font='czb', size=92, color=GOLDB))
    layout(b, 960, W / 2, 900, lh=1.2)
    b = [x for x in b if x['text'] != '\n']
    return a, b

def scene7a(t):
    c = cam(t, 56.6, push=0.010)
    im = dark_bg(t, c, warm=0.2 + 0.3 * ramp(t, 59.0, 2.0))
    paste_big(im, t, False, c[1], c[2])
    a, b = C('s7tok', s7a_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    # fragmentos que se reúnen en un anillo
    d = ImageDraw.Draw(im)
    rng = np.random.RandomState(9)
    u = eo((t - 59.1) / 2.0)
    for k in range(48):
        a0 = k * 2 * math.pi / 48; a1 = a0 + 2 * math.pi / 48 * 0.8
        sx, sy = rng.uniform(-200, W + 200), rng.uniform(300, 1800)
        rot = rng.uniform(-3, 3)
        cx_, cy_ = 540 + ox, 1010 + oy
        R = 430
        mx = lerp(sx, cx_ + R * math.cos((a0 + a1) / 2), u); my = lerp(sy, cy_ + R * math.sin((a0 + a1) / 2), u)
        ang = (a0 + a1) / 2 + math.pi / 2 + rot * (1 - u)
        L = R * (a1 - a0) / 2
        al = 0.35 + 0.65 * u
        col = lerpc((50, 52, 60), GOLDB, al)
        d.line([mx - L * math.cos(ang), my - L * math.sin(ang), mx + L * math.cos(ang), my + L * math.sin(ang)], fill=col, width=3)
    dim = 1 - 0.55 * ramp(t, 59.0, 0.4)
    draw_tokens(im, a, t, ox, oy, alpha=dim)
    # tachado dorado
    su = eo((t - 58.65) / 0.35)
    if su > 0:
        x0 = a[0]['x'] - 15 + ox; x1 = a[-1]['x'] + a[-1]['w'] + 15 + ox
        y = a[0]['y'] - 32 + oy
        d.line([x0, y + 6, lerp(x0, x1, su), y - 6 * su + 6], fill=GOLDB, width=7)
    draw_tokens(im, b, t, ox, oy, pop=0.08)
    return im, 0.0

# =========================== ESCENA 7b: AMANECER + 8:39 ===========================
def mk_dawn():
    sky = vgrad(W + 200, H + 200, [(0, (226, 228, 226)), (0.35, (246, 238, 220)), (0.62, (250, 224, 168)), (0.7, (244, 206, 140)), (0.72, (178, 168, 160)), (1, (150, 142, 136))])
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))

V839 = "«ni lo alto, ni lo profundo, ni ninguna otra cosa creada nos podrá separar del amor de Dios, que es en Cristo Jesús Señor nuestro.»"
def s7b_tokens():
    w = V839.split(' ')
    times = [61.9 + 0.12 * i for i in range(11)] + [63.84, 64.06, 64.48, 64.98, 65.12, 65.42, 65.62] + [65.95 + 0.09 * i for i in range(7)]
    tk = toks(V839, 'cg', 74, NAVY, gold=tuple(range(11, 18)), goldcol=GOLD, glow=0, times=[x - 0.06 for x in times])
    h = layout(tk, 920, W / 2, 0, lh=1.17)
    for t_ in tk: t_['y'] += 820 - h / 2
    cite = [dict(text='Romanos 8:39', font='cz', size=42, color=GOLD, ta=61.9)]
    layout(cite, 900, W / 2, 820 + h / 2 + 40)
    return tk, cite

def scene7b(t):
    c = cam(t, 61.6, push=0.010)
    z, dx, dy = c
    sky = C('dawn', mk_dawn)
    im = sky.crop((int(100 + dx * 0.2), int(100 + dy * 0.2), int(100 + dx * 0.2) + W, int(100 + dy * 0.2) + H))
    sy = 1420 - (t - 61.6) * 18
    halo(im, 540 + dx * 0.2, sy, 700, (255, 236, 180), 0.9)
    d = ImageDraw.Draw(im)
    d.ellipse([540 + dx * 0.2 - 95, sy - 95, 540 + dx * 0.2 + 95, sy + 95], fill=(255, 248, 228))
    paste_big(im, t, True, dx, dy, ycenter=800)
    lnd = C('land', mk_land)
    def poly(pts, k, col, off):
        q = [P(c, x, y + off, k) for x, y in pts]
        d.polygon(q + [(q[-1][0], H + 50), (q[0][0], H + 50)], fill=col)
    poly(lnd['h1'], 0.5, (226, 208, 182), 120)
    poly(lnd['h2'], 0.75, (204, 186, 162), 150)
    tk, cite = C('s7btok', s7b_tokens)
    ox, oy = dx * 0.5, dy * 0.5
    halo(im, 540 + ox, 820 + oy, 620, (255, 252, 244), 0.55)
    draw_tokens(im, tk, t, ox, oy)
    draw_tokens(im, cite, t, ox, oy)
    return im, 1.0

# =========================== ESCENA 8: PREGUNTA ===========================
def s8_tokens():
    q = toks("¿Qué momento difícil terminó acercándote más a Dios?", 'cg', 100, (243, 234, 211), gold=(2, 7), glow=12,
             times=[67.18, 67.3, 67.56, 68.14, 68.6, 69.22, 69.58, 69.76])
    h = layout(q, 900, W / 2, 0, lh=1.15)
    for t_ in q: t_['y'] += 900 - h / 2
    b = toks("Cuéntamelo en los comentarios", 'mr', 46, GOLDB, times=[70.34, 70.84, 70.92, 71.02])
    layout(b, 900, W / 2, 900 + h / 2 + 90)
    return q, b, h

def scene8(t):
    c = cam(t, 66.4, push=0.010)
    im = dark_bg(t, c, warm=0.15)
    paste_big(im, t, False, c[1], c[2])
    q, b, h = C('s8tok', s8_tokens)
    ox, oy = c[1] * 0.5, c[2] * 0.5
    d = ImageDraw.Draw(im)
    # camino de luz que sube hacia un punto brillante
    u = eo((t - 66.5) / 3.6)
    pts = []
    for i in range(80):
        s_ = i / 79
        if s_ > u: break
        y = 1820 - s_ * 1380
        x = 540 + 170 * math.sin(s_ * 7 + 0.5) * (1 - s_) + ox
        pts.append(P(c, x, y))
    if len(pts) > 1: d.line(pts, fill=(150, 120, 68), width=3)
    if u > 0.98:
        gx, gy = P(c, 540 + ox, 440)
        halo(im, gx, gy, 200, (255, 220, 150), 0.6 + 0.2 * math.sin(t * 3))
    halo(im, 540 + ox, 900 + oy, 560, (60, 46, 26), 0.5)
    draw_tokens(im, q, t, ox, oy)
    draw_tokens(im, b, t, ox, oy)
    # globo de comentario
    ba = ramp(t, 70.3, 0.3)
    if ba > 0:
        bx = b[0]['x'] - 70 + ox; by = b[0]['y'] - 34 + oy
        col = lerpc((20, 30, 48), GOLDB, ba)
        d.rounded_rectangle([bx - 26, by - 20, bx + 26, by + 16], radius=10, outline=col, width=3)
        d.polygon([(bx - 10, by + 14), (bx - 18, by + 30), (bx + 2, by + 15)], fill=col)
    return im, 0.0

# =========================== ESCENA 9: FIRMA ===========================
def mk_book():
    w, h = 520, 300
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = GOLD + (255,)
    d.arc([10, 40, 260, 140], 200, 340, fill=col, width=5)
    d.line([20, 70, 20, 250], fill=col, width=5)
    d.line([500, 70, 500, 250], fill=col, width=5)
    d.arc([260, 40, 510, 140], 200, 340, fill=col, width=5)
    d.line([260, 60, 260, 270], fill=col, width=5)
    d.arc([20, 210, 260, 290], 200, 330, fill=col, width=5)
    d.arc([260, 210, 500, 290], 210, 340, fill=col, width=5)
    d.polygon([(300, 50), (330, 50), (330, 140), (315, 125), (300, 140)], outline=col, width=4)
    return im

def s9_tokens():
    l1 = [dict(text='Sígueme', font='cg', size=70, color=NAVY, ta=71.98), dict(text='en', font='cg', size=70, color=NAVY, ta=72.36),
          dict(text='\n', font='cg', size=70, color=NAVY),
          dict(text='Versículo', font='czb', size=78, color=NAVY, ta=72.48), dict(text='y', font='czb', size=78, color=GOLD, ta=72.9),
          dict(text='Contexto.', font='czb', size=78, color=GOLD, ta=73.02)]
    layout(l1, 980, W / 2, 900, lh=1.2)
    l1 = [x for x in l1 if x['text'] != '\n']
    l2 = toks("Porque un versículo sin contexto... es solo media historia.", 'cgi', 64, NAVY, gold=(7, 8), goldcol=GOLD,
              times=[73.82, 73.96, 74.2, 74.62, 74.84, 75.36, 75.9, 76.14, 76.44])
    layout(l2, 900, W / 2, 1150, lh=1.2)
    return l1, l2

def scene9(t):
    c = cam(t, 71.9, push=0.008)
    z, dx, dy = c
    g = C('cbg', lambda: Image.fromarray(np.clip(vgrad(W + 120, H + 120, [(0, (240, 235, 222)), (0.5, CREAM), (1, (236, 230, 216))]), 0, 255).astype(np.uint8)))
    im = g.crop((int(60 + dx * 0.3), int(60 + dy * 0.3), int(60 + dx * 0.3) + W, int(60 + dy * 0.3) + H))
    paste_big(im, t, True, dx, dy)
    ox, oy = dx * 0.5, dy * 0.5
    bk = C('book', mk_book)
    ba = ramp(t, 72.0, 0.8)
    sc = 0.9 + 0.1 * eo((t - 72) / 1.0)
    bks = bk.resize((int(bk.width * sc), int(bk.height * sc)), Image.BILINEAR)
    m = bks.getchannel('A').point(lambda v, a=ba: int(v * a))
    im.paste(bks, (int(540 - bks.width / 2 + ox), int(700 - bks.height / 2 + oy)), m)
    l1, l2 = C('s9tok', s9_tokens)
    draw_tokens(im, l1, t, ox, oy)
    draw_tokens(im, l2, t, ox, oy)
    # fundido final al crema del cierre
    fa = ramp(t, 76.95, 0.28)
    if fa > 0:
        im = Image.blend(im, Image.new('RGB', (W, H), ENDCREAM), fa)
    return im, 1.0

SCENES = {'s1': scene1, 's2': scene2, 's3': scene3, 's4a': scene4a, 's4b': scene4b, 's5': scene5,
          's6': scene6, 's7a': scene7a, 's7b': scene7b, 's8': scene8, 's9': scene9}
