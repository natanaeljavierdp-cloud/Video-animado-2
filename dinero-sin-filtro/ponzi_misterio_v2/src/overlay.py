import json, re, os
from core import *
import assets as A

SHIFT_AT, SHIFT = 39.95, 1.0
def remap(t):
    return t + SHIFT if t >= SHIFT_AT else t

def load_words():
    d = json.load(open(os.path.join(ROOT, 'dl', 'words.json')))['words']
    ws = [w for w in d if w.get('type', 'word') == 'word' and not w['text'].startswith('[')]
    return [(w['text'], remap(w['start']), remap(w['end'])) for w in ws]

MERGE = [(['mil', 'novecientos', 'veinte.'], '1920.'), (['noventa', 'días.'], '90 días.'), (['quince'], '15'),
         (['ciento', 'sesenta'], '160'), (['veintisiete', 'mil.'], '27.000.')]

GREEN_W = {'boston,', '1920.', 'duplicar', '90 días.', 'cumple.', 'cobran,', 'fila', 'ahorros.', '15', 'millones', 'dólares',
           'pista', 'cupones', '160', '27.000.', 'charles', 'ponzi.', 'señal', 'europa.', 'cupones.', 'miles', 'personas.'}
RED_W = {'nuevos', 'nuevos,', 'viejos.', 'cayó', 'truco', 'whatsapp.', 'alta,', 'segura', 'rápida.', 'eres', 'tú.', 'controlándote',
         'ti.', 'después.'}

def build_tokens():
    ws = load_words()
    out = []
    i = 0
    while i < len(ws):
        done = False
        for seq, rep in MERGE:
            n = len(seq)
            if [w[0].lower() for w in ws[i:i + n]] == seq:
                out.append([rep, ws[i][1], ws[i + n - 1][2]]); i += n; done = True; break
        if not done:
            out.append(list(ws[i])); i += 1
    # colors
    toks = []
    for k, (txt, a, b) in enumerate(out):
        lw = txt.lower()
        col = BONE
        if lw in GREEN_W: col = GREEN
        if lw in RED_W: col = RED
        toks.append({'text': txt, 'start': a, 'end': b, 'col': col})
    # special: Dinero Sin Filtro (closing) green, 'dónde salía' green, last 'a ti.' red
    for k, tk in enumerate(toks):
        if tk['text'] in ('Dinero', 'Sin', 'Filtro.'):
            tk['col'] = GREEN
        if tk['text'] in ('¿de', 'dónde', 'salía'):
            tk['col'] = GREEN
    for k in range(len(toks) - 2, len(toks)):
        toks[k]['col'] = RED  # "a ti."
    # "dinero eres tú" -> dinero red too in that phrase
    for k, tk in enumerate(toks):
        if tk['text'] == 'eres':
            toks[k - 1]['col'] = RED
    return toks

def chunks(toks):
    phrases = []; cur = []
    for tk in toks:
        cur.append(tk)
        if re.search(r'[.,?:!]$', tk['text']):
            phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    res = []
    for ph in phrases:
        n = len(ph); chars = sum(len(x['text']) + 1 for x in ph)
        k = max(-(-n // 4), -(-chars // 22))
        base = n // k; extra = n % k; i = 0
        for j in range(k):
            m = base + (1 if j < extra else 0)
            res.append(ph[i:i + m]); i += m
    return [c for c in res if c]

TOKS = build_tokens()
CHUNKS = chunks(TOKS)
HIDE = [(54.15, 55.85)]  # question shown big on screen

def sub_layout(ch, size=82):
    f = font(F_SUB, size)
    sp = f.getlength(' ') + 16
    widths = [f.getlength(tk['text'].upper()) for tk in ch]
    lines = [[]]; lw = 0
    for k, w in enumerate(widths):
        if lines[-1] and lw + sp + w > 940:
            lines.append([]); lw = 0
        lines[-1].append(k); lw += (sp if len(lines[-1]) > 1 else 0) + w
    pos = []
    for li, ln in enumerate(lines):
        tw = sum(widths[k] for k in ln) + sp * (len(ln) - 1)
        x = 540 - tw / 2
        for k in ln:
            pos.append((k, x + widths[k] / 2, 300 + li * (size * 1.12)))
            x += widths[k] + sp
    return sorted(pos)

_wimg = {}
def word_img(text, col, size=82):
    k = (text, col, size)
    if k not in _wimg:
        im = text_img(text.upper(), size, col, F_SUB, stroke=7, stroke_color=(8, 9, 8), pad=30)
        sh, pad = shadow_of(im, 10, 0.85, grow=2)
        out = Image.new('RGBA', sh.size, (0, 0, 0, 0))
        out.alpha_composite(sh, (0, 6))
        out.alpha_composite(im, (pad, pad))
        if col == RED:
            out = neon(out, RED, 12, 0.5)
        elif col == GREEN:
            out = neon(out, GREEN, 10, 0.35)
        _wimg[k] = out
    return _wimg[k]

def draw_subs(canvas, t):
    for (a, b) in HIDE:
        if a <= t < b:
            return
    for ci, ch in enumerate(CHUNKS):
        st = ch[0]['start'] - 0.04
        nxt = CHUNKS[ci + 1][0]['start'] - 0.04 if ci + 1 < len(CHUNKS) else 99
        en = min(nxt, ch[-1]['end'] + 0.6)
        if not (st <= t < en):
            continue
        fade = 1 - smooth(prog(t, en - 0.12, en)) if en < nxt - 0.01 else 1
        for (k, x, y) in sub_layout(ch):
            tk = ch[k]
            if t < tk['start'] - 0.04:
                continue
            u = ease_out(prog(t, tk['start'] - 0.04, tk['start'] + 0.08))
            active = tk['start'] - 0.04 <= t < tk['end'] + 0.05
            sc = (0.82 + 0.18 * back_out(u)) * (1.06 if active else 1.0)
            paste_center(canvas, word_img(tk['text'], tk['col']), x, y + (1 - u) * 14, alpha=u * fade, scale=sc)

def draw_ui(img, t, total):
    canvas = img.convert('RGBA')
    draw_subs(canvas, t)
    d = ImageDraw.Draw(canvas)
    # progress bar
    d.rectangle([0, 0, W, 12], fill=(0, 0, 0, 120))
    p = clamp(t / total)
    d.rectangle([0, 0, int(W * p), 12], fill=GREEN + (255,))
    # logo bottom-left
    lg = C_logo()
    canvas.alpha_composite(lg, (44, H - 44 - lg.height - 120))
    return canvas.convert('RGB')

_lg = None
def C_logo():
    global _lg
    if _lg is None:
        lg = A.logo(600).copy()
        d = ImageDraw.Draw(lg)
        r = 600 * 0.42; cx, cy = 600 * 0.48, 600 * 0.52
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(247, 245, 240, 110), width=10)
        _lg = lg.resize((124, 124), Image.LANCZOS)
    return _lg

if __name__ == '__main__':
    for ch in CHUNKS:
        print(round(ch[0]['start'], 2), ' | '.join(tk['text'] + ('*G' if tk['col'] == GREEN else '*R' if tk['col'] == RED else '') for tk in ch))
