import numpy as np, json
from PIL import Image, ImageDraw, ImageFilter
from common import *
from bibletext import PHIL3, PHIL4, COL1

SW, SH = 3700, 2600          # spread canvas
PW = 1720                    # page width
PT, PB = 110, 2440           # page top/bottom
LP = (110, 1830)             # left page x-range
RP = (1870, 3590)
GUT = 1850
FS = 44
LH = 58
COLW = 690
GAP = 60
TOP = 260                    # first text baseline area (below header)
BOT = 2330
f_body = font(F_SERIF, FS)
f_num = font(F_SERIF_B, 27)
f_chap = font(F_SERIF_B, 64)
f_head = font(F_SERIF_I, 42)
f_title = font(F_SERIF_B, 36)
f_run = font(F_SERIF_B, 34)
INK = (34, 28, 24)


def build_stream():
    items = []
    for bk, ch, vs in (('Filipenses', 3, PHIL3), ('Filipenses', 4, PHIL4), ('Colosenses', 1, COL1)):
        for v, txt in vs:
            if v == 'H':
                items.append(dict(kind='H', text=txt, ref=(bk, ch)))
            elif v == 'T':
                items.append(dict(kind='T', text=txt, ref=(bk, ch)))
            else:
                items.append(dict(kind='V', v=v, ch=ch, bk=bk, text=txt))
    return items


def make_lines(items):
    """returns list of lines; each line: dict(kind, tokens:[(text,fontkey,dx_width,meta)], justify, ref)"""
    lines = []
    for it in items:
        if it['kind'] in ('H', 'T'):
            f = f_head if it['kind'] == 'H' else f_title
            # wrap
            words = it['text'].split()
            cur = []
            for w in words:
                test = ' '.join(cur + [w])
                if f.getlength(test) > COLW and cur:
                    lines.append(dict(kind=it['kind'], text=' '.join(cur), ref=it['ref'], space_before=(len(lines) and not cur)))
                    cur = [w]
                else:
                    cur.append(w)
            lines.append(dict(kind=it['kind'], text=' '.join(cur), ref=it['ref']))
            continue
        vid = (it['bk'], it['ch'], it['v'])
        if it['v'] == 1:
            numtxt, nf = str(it['ch']), 'chap'
        else:
            numtxt, nf = str(it['v']), 'num'
        words = it['text'].split()
        toks = [(numtxt, nf, vid, -1)] + [(w, 'body', vid, i) for i, w in enumerate(words)]
        cur = []
        curw = 0
        space = f_body.getlength(' ')
        for tk in toks:
            fnt = {'body': f_body, 'num': f_num, 'chap': f_chap}[tk[1]]
            tw = fnt.getlength(tk[0])
            add = tw + (space if cur else 0)
            if tk[1] == 'body' and cur and cur[-1][1] in ('num', 'chap'):
                add = tw + 8
            if curw + add > COLW and cur:
                lines.append(dict(kind='V', tokens=cur, justify=True, vid=vid))
                cur, curw = [], 0
                add = tw
            cur.append(tk)
            curw += add
        lines.append(dict(kind='V', tokens=cur, justify=False, vid=vid))
    return lines


def line_height(ln):
    if ln['kind'] == 'H':
        return LH + 26
    if ln['kind'] == 'T':
        return LH + 10
    return LH


def find_line(lines, bk, ch, v):
    for i, ln in enumerate(lines):
        if ln['kind'] == 'V' and ln['vid'] == (bk, ch, v):
            return i
    raise KeyError


def fill_columns(lines, start, ncols, top, bot, reverse_end=None, sc=1.0):
    """assign lines to columns; returns list of (col, y, line) and next index"""
    out = []
    i = start
    for c in range(ncols):
        y = top
        while i < len(lines):
            h = line_height(lines[i]) * sc
            if y + h > bot:
                break
            out.append((c, y, lines[i]))
            y += h
            i += 1
    return out, i


def capacity(lines, start, end, top, bot):
    pl, nxt = fill_columns(lines, start, 2, top, bot)
    return nxt


def draw_page(img, words_out, x0, page_lines, side, header, top):
    d = ImageDraw.Draw(img)
    # inner margins
    if side == 'L':
        tx = x0 + 120
    else:
        tx = x0 + 160
    space = f_body.getlength(' ')
    for (c, y, ln) in page_lines:
        cx = tx + c * (COLW + GAP)
        base = y + 44
        if ln['kind'] in ('H', 'T'):
            f = f_head if ln['kind'] == 'H' else f_title
            tw = f.getlength(ln['text'])
            d.text((cx + (COLW - tw) / 2, base + (20 if ln['kind'] == 'H' else 4)), ln['text'], font=f, fill=INK, anchor='ls')
            continue
        toks = ln['tokens']
        widths = []
        for tk in toks:
            fnt = {'body': f_body, 'num': f_num, 'chap': f_chap}[tk[1]]
            widths.append(fnt.getlength(tk[0]))
        gaps = []
        for k in range(1, len(toks)):
            gaps.append(8 if toks[k - 1][1] in ('num', 'chap') else space)
        natural = sum(widths) + sum(gaps)
        extra = 0
        nbody_gaps = sum(1 for k in range(1, len(toks)) if toks[k - 1][1] == 'body')
        if ln['justify'] and nbody_gaps > 0:
            extra = (COLW - natural) / nbody_gaps
            if extra > 30:
                extra = 0
        x = cx
        for k, tk in enumerate(toks):
            if k > 0:
                x += gaps[k - 1] + (extra if toks[k - 1][1] == 'body' else 0)
            if tk[1] == 'num':
                d.text((x, base - 16), tk[0], font=f_num, fill=INK, anchor='ls')
            elif tk[1] == 'chap':
                d.text((x, base + 6), tk[0], font=f_chap, fill=INK, anchor='ls')
            else:
                d.text((x, base), tk[0], font=f_body, fill=INK, anchor='ls')
                words_out.append(dict(vid=list(tk[2]), i=tk[3], w=tk[0], x=x, y=base))
            x += widths[k]
    # running header
    hx = x0 + PW / 2
    d.text((hx, PT + 95), header, font=f_run, fill=INK, anchor='ms')
    d.line([(x0 + 120, PT + 120), (x0 + PW - 120, PT + 120)], fill=(60, 50, 40), width=2)
    # column rule
    rx = tx + COLW + GAP / 2
    d.line([(rx, top + 10), (rx, BOT)], fill=(90, 80, 70), width=1)


def paper_base(seed):
    lum = tile_tex('Paper001', 'Color', SW, SH, 0.75).mean(-1)
    lum = (lum - lum.mean()) / (lum.std() + 1e-6)
    ag = fbm(SH, SW, seed, octaves=5, base=3)
    col = np.array([0.965, 0.945, 0.885], np.float32)
    rgb = col[None, None, :] * (1 + 0.035 * lum[..., None])
    rgb *= (1 - 0.06 * ag[..., None])
    rgb[..., 2] *= (1 - 0.05 * ag)
    return rgb


def build_spread(name, left_lines, right_lines, left_header, right_header, ribbon, seed, left_top=TOP, right_top=TOP):
    rng = np.random.default_rng(seed)
    # --- leather cover
    leather = tile_tex('Leather030', 'Color', SW, SH, 0.9)
    lnrm = tile_tex('Leather030', 'NormalGL', SW, SH, 0.9)
    sh = shade_normal(lnrm, (-0.4, -0.6, 0.7), 1.3)
    leather = leather * np.array([0.55, 0.42, 0.36]) * sh[..., None]
    wear = fbm(SH, SW, seed + 3, 6, 4)
    leather *= (0.75 + 0.45 * wear[..., None])
    cover_mask = Image.new('L', (SW, SH), 0)
    ImageDraw.Draw(cover_mask).rounded_rectangle([18, 30, SW - 18, SH - 8], 60, fill=255)
    cm = np.asarray(cover_mask, np.float32) / 255
    # cover edge bevel highlight
    bev = np.asarray(cover_mask.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    leather *= (0.55 + 0.45 * bev[..., None])
    # spine dip at center
    xs = np.arange(SW, dtype=np.float32)
    dip = 1 - 0.5 * np.exp(-((xs - GUT) / 60) ** 2)
    leather *= dip[None, :, None]
    rgb = leather.copy()
    # --- page stacks (gilt edges)
    page_alpha = np.zeros((SH, SW), np.float32)
    stack = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stack)
    for k in range(16, 0, -1):
        off = k * 2.6
        g = 150 + int(60 * rng.random())
        colr = (int(g * 1.0), int(g * 0.78), int(g * 0.38), 255)
        sd.rectangle([LP[0] - off, PT + 4, LP[1], PB + off], fill=colr)
        sd.rectangle([RP[0], PT + 4, RP[1] + off, PB + off], fill=colr)
        if k % 2 == 0:
            sd.rectangle([LP[0] - off, PB + off - 1, LP[1], PB + off], fill=(90, 64, 26, 255))
            sd.rectangle([RP[0], PB + off - 1, RP[1] + off, PB + off], fill=(90, 64, 26, 255))
    st = np.asarray(stack, np.float32) / 255
    # stack shadow on leather
    shmask = Image.fromarray((st[..., 3] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
    shm = np.asarray(shmask, np.float32) / 255
    shm = np.roll(np.roll(shm, 14, 0), 8, 1)
    rgb *= (1 - 0.6 * shm[..., None])
    rgb = rgb * (1 - st[..., 3:4]) + st[..., :3] * st[..., 3:4]
    # --- pages
    paper = paper_base(seed)
    pm = Image.new('L', (SW, SH), 0)
    pd = ImageDraw.Draw(pm)
    pd.rectangle([LP[0], PT, LP[1], PB], fill=255)
    pd.rectangle([RP[0], PT, RP[1], PB], fill=255)
    pm = pm.filter(ImageFilter.GaussianBlur(1.2))
    pma = np.asarray(pm, np.float32) / 255
    # text layers
    text = Image.new('L', (SW, SH), 0)
    tdraw_img = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    words = []
    draw_page(tdraw_img, words, LP[0], left_lines, 'L', left_header, left_top)
    draw_page(tdraw_img, words, RP[0], right_lines, 'R', right_header, right_top)
    ta = np.asarray(tdraw_img, np.float32)[..., 3] / 255
    # show-through (mirror of text, faint)
    ghost = np.asarray(Image.fromarray((ta * 255).astype(np.uint8)).transpose(Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    ghost = np.roll(ghost, 23, 0)
    pg = paper * (1 - 0.07 * ghost[..., None])
    ink = np.array(INK, np.float32) / 255
    inkv = fbm(SH, SW, seed + 7, 4, 40)
    pg = pg * (1 - ta[..., None]) + (ink[None, None] * (0.8 + 0.4 * inkv[..., None])) * ta[..., None]
    # gutter curvature shading
    dx = np.abs(xs - GUT)
    curv = 1 - 0.62 * np.exp(-dx / 70) - 0.12 * np.exp(-dx / 260)
    bump = 0.05 * np.exp(-((dx - 330) / 220) ** 2)
    outer = 1 - 0.10 * np.clip((dx - 1500) / 260, 0, 1)
    pg *= (curv + bump)[None, :, None] * outer[None, :, None]
    ys = np.arange(SH, dtype=np.float32)
    vy = 1 - 0.05 * np.clip((ys - 2200) / 240, 0, 1) - 0.04 * np.clip((300 - ys) / 200, 0, 1)
    pg *= vy[:, None, None]
    rgb = rgb * (1 - pma[..., None]) + pg * pma[..., None]
    alpha = np.maximum(cm, pma)
    # --- ribbon
    if ribbon:
        rib = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
        rmask = Image.new('L', (SW, SH), 0)
        x_top, x_bot = GUT + 40, GUT + 520
        pts = catmull([(x_top, 40), (x_top + 60, 700), (x_bot - 120, 1700), (x_bot, 2460), (x_bot + 30, 2580)], 20, closed=False)
        wR = 30
        poly_l, poly_r = [], []
        for i in range(len(pts)):
            p = np.array(pts[i]); q = np.array(pts[min(i + 1, len(pts) - 1)]); r0 = np.array(pts[max(i - 1, 0)])
            tdir = q - r0; tdir /= (np.linalg.norm(tdir) + 1e-6)
            nrm = np.array([-tdir[1], tdir[0]])
            poly_l.append(tuple(p + nrm * wR)); poly_r.append(tuple(p - nrm * wR))
        end = np.array(pts[-1])
        poly = poly_l + [tuple(end + np.array([0, -40]))] + poly_r[::-1]
        ImageDraw.Draw(rmask).polygon(poly, fill=255)
        rmask = rmask.filter(ImageFilter.GaussianBlur(1.0))
        rma = np.asarray(rmask, np.float32) / 255
        # shading across ribbon width: use distance from centerline via blur trick
        inner = np.asarray(rmask.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
        sheen = fbm(SH, SW, seed + 11, 5, 30)
        base = GOLD_HI * 0.9
        rcol = base[None, None] * (0.55 + 0.6 * inner[..., None]) * (0.85 + 0.3 * sheen[..., None])
        # weave lines
        wv = 0.94 + 0.06 * np.sin((ys[:, None] * 0.9 + xs[None, :] * 0.4))
        rcol *= wv[..., None]
        # ribbon shadow on page
        rs = np.roll(np.roll(np.asarray(rmask.filter(ImageFilter.GaussianBlur(10)), np.float32) / 255, 12, 0), 10, 1)
        rgb *= (1 - 0.45 * rs[..., None] * (1 - rma[..., None]))
        rgb = rgb * (1 - rma[..., None]) + rcol * rma[..., None]
        alpha = np.maximum(alpha, rma)
    img = to_rgba_img(rgb, alpha)
    save(img, name)
    json.dump(words, open(f'{CACHE}/{name}_words.json', 'w'), ensure_ascii=False)
    return words


def highlight_overlay(name, words, sel, glow=True):
    """sel: list of (vid tuple, i_from, i_to) ; returns gold text overlay & glow"""
    ov = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    mask = Image.new('L', (SW, SH), 0)
    md = ImageDraw.Draw(mask)
    for w in words:
        for (vid, a, b) in sel:
            if tuple(w['vid']) == tuple(vid) and a <= w['i'] <= b:
                d.text((w['x'], w['y']), w['w'], font=f_body, fill=(200, 140, 36, 255), anchor='ls', stroke_width=1, stroke_fill=(150, 98, 20, 255))
                bb = f_body.getbbox(w['w'], anchor='ls')
                md.rectangle([w['x'] + bb[0] - 10, w['y'] + bb[1] - 8, w['x'] + bb[2] + 10, w['y'] + bb[3] + 10], fill=255)
    save(ov, name)
    g = mask.filter(ImageFilter.GaussianBlur(26))
    ga = np.asarray(g, np.float32) / 255
    glowimg = to_rgba_img(np.ones((SH, SW, 3)) * np.array([1.0, 0.78, 0.42]), ga * 0.9)
    save(glowimg, name + '_glow')


def build_all():
    items = build_stream()
    lines = make_lines(items)
    i13 = find_line(lines, 'Filipenses', 4, 13)
    # page B-left starts at 4:13 with a title band
    BTOP = 430
    pl3, n3 = fill_columns(lines, i13, 2, BTOP, BOT)
    pl4, n4 = fill_columns(lines, n3, 2, TOP, BOT)
    # page A-right must end right before 4:13 -> find start that fills
    best = i13
    for s in range(i13 - 1, -1, -1):
        pl, nx = fill_columns(lines[:i13], s, 2, TOP, BOT)
        if nx < i13:
            break
        best = s
    # ensure exact end at i13: trim lines after i13 if overfilled
    pl2, nx2 = fill_columns(lines[:i13], best, 2, TOP, BOT)
    pl1, nx1 = None, None
    # page A-left ends right before best
    s1 = best
    for s in range(best - 1, -1, -1):
        pl, nx = fill_columns(lines[:best], s, 2, TOP, BOT)
        if nx < best:
            break
        s1 = s
    pl1, nx1 = fill_columns(lines[:best], s1, 2, TOP, BOT)
    for sc in np.arange(1.0, 1.5, 0.01):
        t, nx = fill_columns(lines[:best], s1, 2, TOP, BOT, sc=sc)
        if nx < best:
            break
        pl1 = t
    wA = build_spread('spreadA', pl1, pl2, 'FILIPENSES 3', 'FILIPENSES 4', False, 21)
    wB = build_spread('spreadB', pl3, pl4, 'FILIPENSES 4', 'COLOSENSES 1', True, 22, left_top=BTOP)
    highlight_overlay('hlB13', wB, [(('Filipenses', 4, 13), 0, 99)])
    # verse 12: "en todo y por todo estoy enseñado," words idx
    v12 = [w for w in wA if tuple(w['vid']) == ('Filipenses', 4, 12)]
    words12 = [w['w'] for w in sorted(v12, key=lambda w: w['i'])]
    i0 = words12.index('en'); i1 = words12.index('enseñado,')
    highlight_overlay('hlA12key', wA, [(('Filipenses', 4, 12), i0, i1)])
    highlight_overlay('hlA12', wA, [(('Filipenses', 4, 12), 0, 99)])
    # positions for camera targets
    def bbox(words, vid, a=0, b=999):
        ws = [w for w in words if tuple(w['vid']) == vid and a <= w['i'] <= b]
        xs = [w['x'] for w in ws]; ys = [w['y'] for w in ws]
        return [min(xs), min(ys) - 40, max(xs) + 120, max(ys) + 14]
    meta = dict(v13=bbox(wB, ('Filipenses', 4, 13)), v12=bbox(wA, ('Filipenses', 4, 12)),
                v12key=bbox(wA, ('Filipenses', 4, 12), i0, i1), btop=BTOP)
    json.dump(meta, open(f'{CACHE}/bible_meta.json', 'w'))
    print(meta)


if __name__ == '__main__':
    build_all()
