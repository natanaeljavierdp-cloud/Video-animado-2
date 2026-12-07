import json, re, difflib, sys
W = json.load(open(sys.argv[1]))
TEXT = """Este versículo está en tazas, cuadros y tarjetas de graduación... pero Dios se lo dijo a gente que iba a esperar setenta años.
«Porque yo sé los pensamientos que tengo acerca de vosotros, dice Jehová, pensamientos de paz, y no de mal, para daros el fin que esperáis.»
Jeremías veintinueve es una carta. Y el versículo uno dice a quién va: a los judíos que Nabucodonosor se llevó cautivos a Babilonia.
En ese tiempo, el profeta Hananías les prometía volver a casa en dos años. Pero Dios dijo otra cosa.
Edifiquen casas. Planten huertos. Cásense y tengan hijos. Y procuren la paz de la ciudad... de Babilonia.
El versículo diez lo deja claro: cuando en Babilonia se cumplan los setenta años, yo os visitaré.
Setenta años. Muchos de los que escucharon esa carta no vivirían para ver el regreso.
Entonces no significa: Dios va a cumplir mis planes este año. Significa que Dios es fiel... aunque la espera dure más que tu vida. Y eso es todavía más fuerte.
Y tú, ¿qué promesa de Dios sigues esperando? Cuéntamelo en los comentarios.
Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia."""
NUM = {'70':'setenta','29':'veintinueve','1':'uno','10':'diez'}
def norm(s):
    s = re.sub(r'[^\wáéíóúüñ]', '', s.lower())
    return NUM.get(s, s)
toks = TEXT.split()
a = [norm(t) for t in toks]
b = [norm(w[0]) for w in W]
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
times = [None]*len(toks)
for i, j, n in sm.get_matching_blocks():
    for k in range(n):
        times[i+k] = [W[j+k][1], W[j+k][2]]
miss = [toks[i] for i in range(len(toks)) if times[i] is None]
# interpolate
for i in range(len(toks)):
    if times[i] is None:
        p = next((times[k] for k in range(i-1, -1, -1) if times[k]), [0, 0])
        q = next((times[k] for k in range(i+1, len(toks)) if times[k]), [p[1]+0.3]*2)
        times[i] = [p[1], q[0]]
out = [[t, s, e] for t, (s, e) in zip(toks, times)]
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
print('tokens', len(toks), 'missing', miss)
