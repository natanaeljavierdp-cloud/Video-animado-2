import json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

# display chunks: tokens; '*' prefix = gold keyword; '+' joins next transcript word (e.g. 4:13)
CHUNKS = [
    "Un hombre *encadenado", "escribió una frase.", "Dos mil años después,", "los *campeones la llevan tatuada.",
    "Pero él no hablaba de *ganar.", "*Filipenses *4:13.", "«Todo lo puedo en *Cristo", "que me *fortalece.»",
    "Mira dónde estaba *Pablo", "cuando lo escribió.", "*Preso.", "Sin saber si saldría vivo.",
    "Y hay una *pista", "que casi nadie lee.", "Un versículo antes,", "Pablo dice que aprendió un *secreto.",
    "En *griego usa una palabra", "que aparece una sola vez", "en todo el Nuevo Testamento.", "Era la palabra para quien era",
    "*iniciado en un *misterio.", "¿Y cuál era ese *secreto?", "Estar en *paz con *hambre", "o con la mesa *llena.",
    "Con mucho o sin nada.", "Entonces «*todo *lo *puedo»", "no significa", "«todo lo voy a *lograr».",
    "Significa", "«todo lo puedo *atravesar».", "No es un versículo", "para cuando ganas.",
    "Es para la *noche", "en que no entiendes nada,", "y aun así sigues en *pie.",
    "Q:¿Y tú, qué estás *atravesando hoy que solo puedes con *Él?",
    "Sígueme en", "*Versículo y *Contexto.", "Porque un versículo sin contexto...", "es solo *media *historia.",
]


def load_words():
    w = json.load(open(f'{ROOT}/assets/words.json'))['words']
    return [x for x in w if x['type'] == 'word' and not x['text'].startswith('[')]


def build():
    words = load_words()
    out = []
    wi = 0
    for ch in CHUNKS:
        q = ch.startswith('Q:')
        if q:
            ch = ch[2:]
        toks = []
        for tok in ch.split():
            gold = '*' in tok
            disp = tok.replace('*', '')
            n = 2 if disp.startswith('4:13') else 1
            ws = words[wi:wi + n]
            wi += n
            toks.append(dict(text=disp, gold=gold, t0=ws[0]['start'], t1=ws[-1]['end']))
        out.append(dict(toks=toks, q=q))
    assert wi == len(words), (wi, len(words))
    for i, c in enumerate(out):
        c['start'] = c['toks'][0]['t0'] - 0.06
        nxt = out[i + 1]['toks'][0]['t0'] - 0.06 if i + 1 < len(out) else 99
        c['end'] = min(nxt, c['toks'][-1]['t1'] + 0.9)
    return out


_chunks = None
CREAM8 = (247, 244, 236)
NAVY8 = (14, 26, 43)
GOLD8 = (214, 166, 72)


def layout(toks, f, maxw):
    lines, cur, cw = [], [], 0
    sp = f.getlength(' ')
    for tk in toks:
        w = f.getlength(tk['text'])
        if cur and cw + sp + w > maxw:
            lines.append(cur); cur, cw = [], 0
        cur.append((tk, w))
        cw += (sp if len(cur) > 1 else 0) + w
    if cur:
        lines.append(cur)
    return lines, sp


def draw(img, t):
    global _chunks
    if _chunks is None:
        _chunks = build()
    for c in _chunks:
        if c['start'] <= t < c['end']:
            if c['q']:
                draw_question(img, c, t)
            else:
                draw_chunk(img, c, t)


def draw_chunk(img, c, t, size=78, yc=360, maxw=930):
    f = font(F_BLACK, size)
    lines, sp = layout(c['toks'], f, maxw)
    lh = size * 1.18
    fade_out = np.clip((c['end'] - t) / 0.12, 0, 1)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = yc - (len(lines) - 1) * lh / 2
    for ln in lines:
        tw = sum(w for _, w in ln) + sp * (len(ln) - 1)
        x = W / 2 - tw / 2
        for tk, w in ln:
            if t >= tk['t0'] - 0.04:
                k = np.clip((t - tk['t0'] + 0.04) / 0.12, 0, 1)
                a = int(255 * k * fade_out)
                pop = 1 + 0.08 * (1 - k)
                col = GOLD8 if tk['gold'] else CREAM8
                fs = int(size * pop)
                ff = font(F_BLACK, fs)
                dy = -(fs - size) * 0.5
                d.text((x - (ff.getlength(tk['text']) - w) / 2, y + dy), tk['text'], font=ff, fill=col + (a,), anchor='lm',
                       stroke_width=9, stroke_fill=NAVY8 + (a,))
            x += w + sp
        y += lh
    sh = layer.split()[3].filter(ImageFilter.GaussianBlur(10))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    base = img.convert('RGBA')
    base.alpha_composite(shadow, (0, 6))
    base.alpha_composite(layer)
    img.paste(base.convert('RGB'))


def draw_question(img, c, t):
    draw_chunk(img, c, t, size=92, yc=H / 2 + 120, maxw=880)
