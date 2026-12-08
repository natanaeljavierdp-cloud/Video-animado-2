import json, re, difflib, sys
D = sys.argv[1]
SCRIPT = """Jesús convirtió el agua en vino. La Biblia lo cuenta en Juan, capítulo dos. Pero… ¿podríamos nosotros, los humanos, hacerlo?
Para la fe, fue un milagro. Hoy vamos a verlo desde el punto de vista humano.
El agua solo tiene hidrógeno y oxígeno. El vino tiene agua, sí… pero también alcohol, azúcares, ácidos y cientos de compuestos de sabor. Y todos necesitan algo que el agua no tiene: carbono.
O sea, primero habría que fabricar carbono. ¿Y un reactor nuclear? No sirve: un reactor parte átomos, no los crea. Para fabricar carbono hay que fundir átomos, como pasa dentro de las estrellas, a más de cien millones de grados.
Y en Caná eran seis tinajas: entre quinientos y setecientos litros. Eso es unos treinta kilos de carbono. Hoy, ni las máquinas más potentes del mundo pueden fabricar ni un gramo así.
Y aunque lo lográramos, faltaría lo más difícil: armar el alcohol, los azúcares y cada aroma, molécula por molécula.
Nosotros necesitaríamos el poder de una estrella. Según el relato, en Caná solo hubo agua, unas tinajas y una orden de Jesús. Y el encargado de la fiesta dijo que era el mejor vino.
Lo que para la ciencia es imposible, para Él tomó unos minutos.
Y tú, dime la verdad… ¿realmente crees en el Dios que convirtió el agua en vino? Escríbelo en los comentarios.
Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia."""
toks = SCRIPT.replace('...', '…').split()
NUM = {'100': 'cien', '500': 'quinientos', '700': 'setecientos', '30': 'treinta'}
def norm(w):
    w = re.sub(r'[¿?¡!.,:;…]', '', w.lower())
    return NUM.get(w, w)
W = json.load(open(f'{D}/words.json'))
# palabra que Whisper omitio en la pasada completa (verificada en una segunda pasada)
for i, w in enumerate(W):
    if w[0] == 'más' and W[i + 1][0] == 'armar':
        W.insert(i + 1, ['difícil', 54.94, 55.4]); break
a = [norm(t) for t in toks]; b = [norm(w[0]) for w in W]
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
tim = [None] * len(toks)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
        for k in range(i2 - i1): tim[i1 + k] = (W[j1 + k][1], W[j1 + k][2])
    else:
        print('MISMATCH', op, toks[i1:i2], [w[0] for w in W[j1:j2]])
for i in range(len(tim)):
    if tim[i] is None:
        p = tim[i - 1][1] if i else 0
        n = next(t[0] for t in tim[i:] if t)
        tim[i] = (p, n)
# chunks
FUNC = {'de','el','la','los','las','que','y','en','un','una','a','lo','del','ni','es','sin','por','para','unos','unas','más','hay'}
chunks = []; cur = []
for i, tk in enumerate(toks):
    cur.append(i)
    if tk[-1] in '.,?:…':
        chunks.append(cur); cur = []; continue
    if len(cur) >= 5 or sum(len(toks[k]) + 1 for k in cur) > 24:
        carry = []
        while len(cur) > 1 and norm(toks[cur[-1]]) in FUNC:
            carry.insert(0, cur.pop())
        chunks.append(cur); cur = carry
if cur: chunks.append(cur)
# fusiona trozos de una sola palabra corta con el siguiente si no hay pausa
out = []
for ci, ch in enumerate(chunks):
    words = [{'w': toks[k], 's': tim[k][0], 'e': tim[k][1]} for k in ch]
    out.append(words)
for ci, ch in enumerate(out):
    nxt = out[ci + 1][0]['s'] if ci + 1 < len(out) else ch[-1]['e'] + 0.8
    for w in ch: pass
    ch_end = min(nxt, ch[-1]['e'] + 0.9)
    out[ci] = {'start': ch[0]['s'] - 0.08, 'end': ch_end, 'words': ch}
json.dump(out, open(f'{D}/subs.json', 'w'), ensure_ascii=False, indent=0)
for c in out:
    print(f"{c['start']:6.2f}-{c['end']:6.2f}  " + ' '.join(w['w'] for w in c['words']))
