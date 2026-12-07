# Subtítulos sincronizados + esquinas
import json, re, unicodedata, difflib, math
from core import *

SCRIPT = """Romanos 8:28 | no dice que | *todo va a salir bien.* | Dice algo todavía | más fuerte. |
«Y sabemos que | a los que aman a Dios, | todas las cosas | les ayudan a *bien,* | esto es, | a los que conforme | a su propósito | son llamados.» |
Este versículo está | en medio de un capítulo | sobre el *sufrimiento.* | Versículo 18: | las aflicciones | del tiempo presente. |
Versículo 22: | toda la creación *gime.* | Versículo 23: | nosotros también *gemimos.* | Y en el 26, | el Espíritu intercede | por nosotros | con *gemidos* indecibles. |
Pablo no promete | que nada malo | va a pasar. | Unos versículos después | nombra la tribulación, | la angustia, | el hambre... | el peligro. |
Entonces, | ¿qué es ese *"bien"?* | El versículo 29 | lo define: | ser hechos conformes | a la *imagen de su Hijo.* |
El *bien* no es | que todo salga | como tú quieres. | Es que Dios usa | incluso lo que duele... | para hacerte | más parecido a Jesús. |
No es | "todo es bueno". | Es "Dios *no | desperdicia nada".* | Y el capítulo | termina así: | *nada nos podrá separar* | del amor de Dios. |
Y tú, ¿qué momento | difícil terminó | acercándote más a Dios? | Cuéntamelo | en los comentarios. |
Sígueme en | Versículo y Contexto. | Porque un versículo | sin contexto... | es solo | media historia."""

NUMW = {'8:28': ['8', '28'], '18:': ['18'], '22:': ['22'], '23:': ['23'], '26,': ['26'], '29': ['29']}

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

def build():
    wh = json.load(open(D + '/words.json'))
    wnorm = []
    for w, s, e in wh:
        n = norm(w)
        wnorm.append((n, s, e))
    # tokens del guion
    chunks, toks_ = [], []
    gold = False
    for ci, ch in enumerate(SCRIPT.replace('\n', ' ').split('|')):
        words = ch.split()
        if not words: continue
        idxs = []
        for w in words:
            disp = w.replace('*', '')
            letters = [i for i, c in enumerate(w) if c.isalnum()]
            if '*' in w[:letters[0]]: gold = True
            isg = gold
            if '*' in w[letters[-1]:]: gold = False
            idxs.append(len(toks_))
            toks_.append(dict(text=disp, gold=isg, chunk=len(chunks)))
        chunks.append(idxs)
    # normalizados para alinear (con divisiones numéricas)
    a, amap = [], []
    for i, tk in enumerate(toks_):
        parts = NUMW.get(tk['text'], [tk['text']])
        for p in parts:
            a.append(norm(p)); amap.append(i)
    b = [n for n, s, e in wnorm]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    st = [None] * len(toks_); en = [None] * len(toks_)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            i = amap[blk.a + k]; j = blk.b + k
            if st[i] is None: st[i] = wnorm[j][1]
            en[i] = wnorm[j][2]
    # interpolar huecos
    n = len(toks_)
    for i in range(n):
        if st[i] is None:
            p = i - 1
            while p >= 0 and st[p] is None: p -= 1
            q = i + 1
            while q < n and st[q] is None: q += 1
            t0 = en[p] if p >= 0 else 0.0
            t1 = st[q] if q < n else t0 + 0.5
            k = (i - p) / (q - p)
            st[i] = t0 + (t1 - t0) * k; en[i] = st[i] + 0.2
    for i, tk in enumerate(toks_):
        tk['s'] = st[i]; tk['e'] = en[i]
    out = []
    for ci, idxs in enumerate(chunks):
        s = toks_[idxs[0]]['s'] - 0.06
        e = toks_[idxs[-1]]['e'] + 0.35
        out.append(dict(words=[toks_[i] for i in idxs], s=s, e=e))
    for ci in range(len(out) - 1):
        out[ci]['e'] = min(out[ci]['e'] + 0.5, out[ci + 1]['s'])
    return out

SUBS = build()
SUBSIZE = 66
SUBY = 300

_pc = {}
def panel(canvas, x0, y0, x1, y1, a):
    w, h = int(x1 - x0) + 80, int(y1 - y0) + 80
    k = (w // 8, h // 8)
    if k not in _pc:
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([40, 40, w - 40, h - 40], radius=30, fill=225)
        _pc[k] = m.filter(ImageFilter.GaussianBlur(18))
    m = _pc[k]
    if a < 0.99: m = m.point(lambda v: int(v * a))
    canvas.paste(Image.new('RGB', m.size, (248, 244, 234)), (int(x0 - 40), int(y0 - 40)), m)

def draw_subs(canvas, t, L, endfade=1.0):
    for c in SUBS:
        if not (c['s'] <= t < c['e']): continue
        a_in = clamp((t - c['s']) / 0.12); a_out = clamp((c['e'] - t) / 0.12)
        a = min(a_in, a_out) * endfade
        light = L >= 0.5
        base = NAVY if light else (255, 255, 255)
        gcol = GOLD if light else GOLDB
        tk = [dict(text=w['text'], font='mb', size=SUBSIZE, color=gcol if w['gold'] else base,
                   s=w['s'], spf=1.25) for w in c['words']]
        hgt = layout(tk, 960, W / 2, SUBY - SUBSIZE * 0.9, lh=1.12)
        if light:
            xs0 = min(w['x'] for w in tk) - 40; xs1 = max(w['x'] + w['w'] for w in tk) + 40
            panel(canvas, xs0, SUBY - SUBSIZE * 0.9 - 26, xs1, SUBY - SUBSIZE * 0.9 + hgt + 10, a)
        for w in tk:
            wi_sh = word_img(w['text'], 'mb', SUBSIZE, (0, 0, 0) if not light else (255, 252, 240), glow=0, shadow=0)
            spoken = t >= w['s'] - 0.03
            aa = a * (1.0 if spoken else 0.38)
            sc = 1.0
            u = (t - w['s']) / 0.22
            if 0 <= u < 1: sc = 1 + 0.045 * math.sin(math.pi * u)
            # sombra / halo para legibilidad
            sh = word_img(w['text'], 'mb', SUBSIZE, (0, 0, 0) if not light else (255, 252, 240), glow=7)
            put(canvas, sh, w['x'] + (3 if not light else 0), w['y'] + (4 if not light else 0), aa * (0.8 if not light else 0.9), sc)
            put(canvas, word_img(w['text'], 'mb', SUBSIZE, w['color']), w['x'], w['y'], aa, sc)

# ---------------- esquinas ----------------
CORNERS = {
    's1': ["ROMANOS 8|CARTA DE|PABLO", "ROMA|AÑO 57|D.C. APROX.", "SERIE|VERSÍCULOS|MAL CITADOS", "GEMIDOS|ESPERANZA|AMOR DE DIOS"],
    's2': ["ROMANOS 8:28|REINA-VALERA|1960", "TODAS|LAS COSAS|AYUDAN A BIEN", "A LOS QUE|AMAN|A DIOS", "CONFORME|A SU|PROPÓSITO"],
    's3': ["CAPÍTULO 8|LEÍDO|COMPLETO", "VV. 18-26|EL|SUFRIMIENTO", "LA CREACIÓN|TAMBIÉN|GIME", "EL ESPÍRITU|INTERCEDE|POR NOSOTROS"],
    's4a': ["ROMANOS 8:26|GEMIDOS|INDECIBLES", "EL DOLOR|NO SE|MINIMIZA", "NO ESTÁS|SOLO EN|LA PRUEBA", "DIOS|ESCUCHA|EL SILENCIO"],
    's4b': ["ROMANOS 8:35|LA LISTA|DE PABLO", "TRIBULACIÓN|ANGUSTIA|HAMBRE", "PABLO NO|PROMETE|UNA VIDA FÁCIL", "PELIGRO|Y AUN|ASÍ AMADOS"],
    's5': ["ROMANOS 8:29|EL BIEN|DEFINIDO", "CONFORMES|A LA|IMAGEN", "EL BIEN|SEGÚN|DIOS", "SER HECHOS|COMO|SU HIJO"],
    's6': ["EL ALFARERO|Y EL|BARRO", "DIOS|USA|LO QUE DUELE", "FORMADOS|CON|PACIENCIA", "MÁS|PARECIDOS|A JESÚS"],
    's7a': ["NO ES|TODO ES|BUENO", "DIOS NO|DESPERDICIA|NADA", "NI UNA|LÁGRIMA|PERDIDA", "PROPÓSITO|EN MEDIO|DEL DOLOR"],
    's7b': ["ROMANOS 8:39|NADA NOS|SEPARARÁ", "NI LO ALTO|NI LO|PROFUNDO", "EN CRISTO|JESÚS|SEÑOR NUESTRO", "GEMIDOS|ESPERANZA|AMOR DE DIOS"],
    's8': ["TU|HISTORIA|IMPORTA", "CUÉNTAMELO|EN LOS|COMENTARIOS", "MOMENTOS|DIFÍCILES|QUE ACERCAN", "DIOS|NO DESPERDICIA|NADA"],
    's9': ["VERSÍCULO|Y|CONTEXTO", "SERIE|VERSÍCULOS|MAL CITADOS", "LEE EL|CAPÍTULO|COMPLETO", "SIN CONTEXTO|MEDIA|HISTORIA"],
}
_cc = {}
def corner_img(text, light):
    k = (text, light)
    if k in _cc: return _cc[k]
    f = F('cz', 21)
    col = (150, 128, 84) if light else (178, 158, 112)
    lines = text.split('|')
    def tracked(s): return sum(f.getlength(ch) + 3.2 for ch in s)
    w = int(max(tracked(s) for s in lines)) + 8
    im = Image.new('RGBA', (w, 3 * 30 + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, s in enumerate(lines):
        x = 2
        for ch in s:
            d.text((x, 4 + li * 30), ch, font=f, fill=col + (235,)); x += f.getlength(ch) + 3.2
    _cc[k] = (im, [tracked(s) for s in lines])
    return _cc[k]

def draw_corners(canvas, scenes_w, L, alpha=1.0):
    """scenes_w: lista (scene, peso)"""
    light = L >= 0.5
    for sc, wgt in scenes_w:
        a = wgt * alpha
        if a < 0.01: continue
        txts = CORNERS[sc]
        for k, txt in enumerate(txts):
            im, lw = corner_img(txt, light)
            m = 58
            x = m if k % 2 == 0 else W - m - im.width
            # índices: 0 sup-izq, 1 sup-der, 2 inf-izq, 3 inf-der
            pos = [(m, 64), (W - m - im.width, 64), (m, H - 64 - im.height), (W - m - im.width, H - 64 - im.height)][k]
            mm = im.getchannel('A').point(lambda v, a=a: int(v * a))
            canvas.paste(im, pos, mm)

if __name__ == '__main__':
    for c in SUBS:
        print(f"{c['s']:6.2f}-{c['e']:6.2f}  " + ' '.join(('[' + w['text'] + ']') if w['gold'] else w['text'] for w in c['words']))
