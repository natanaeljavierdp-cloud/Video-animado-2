"""Línea de tiempo: palabras de Whisper + pausas entre párrafos -> subtítulos y claves de escena."""
import json, os
WORK = os.environ.get("WORK", "/tmp/claude-0/s/886543919834/scratchpad/work")
FPS = 30
# (segundo de la toma original en pleno silencio, pausa añadida)
GAPS = [(3.00, .30), (8.28, .50), (17.95, .50), (30.24, .50), (42.30, .50), (48.62, .50), (54.05, .55)]
VOICE_END = 56.55
def shift(t): return t + sum(g for p, g in GAPS if t >= p)
# silencios reales (fin): si Whisper adelanta el inicio de una palabra, se pega al ataque real
SIL = [1.84,3.17,6.93,8.44,11.72,15.62,18.08,19.20,21.31,23.05,24.34,26.99,30.42,31.59,32.84,34.65,35.93,39.58,42.42,45.07,48.82,49.66,54.20,55.29]
SILD = [.40,.31,.33,.30,.30,.20,.27,.21,.23,.27,.24,.20,.35,.36,.25,.25,.22,.23,.25,.28,.38,.27,.30,.27]

# "/" separa los bloques de subtítulo
TEXT = """¿Que van a quitar / la cesantía? / Cógelo suave. / El proyecto que tenía / a todo el mundo / asustado / ya perimió / en el Congreso. /
Y ni siquiera / la tocaba. / Hoy el artículo 80 / del Código de Trabajo / sigue igualito: / 21 días de salario / por año, / si tienes entre / 1 y 5 años. /
Y 23 por año, / si ya pasaste de 5. / Pero no te duermas. / Los empresarios / no piden eliminarla: / lo que quieren es / ponerle un tope. /
Uno de los que / se planteó: / 6 años, y solo / para contratos nuevos. / Y el Ministerio / de Trabajo ya dijo / que la reforma / vuelve al Congreso. /
¿Y eso se puede? / El Código es una ley, / y una ley se cambia / con otra ley. / Pero hay dos muros. / El artículo 110 / de la Constitución, / que prohíbe la / retroactividad. /
Y el 62, / que protege / los derechos / del trabajador. / Así que el pleito / de verdad / no es si desaparece. / Es si el muchacho / que entre a trabajar / mañana va a tener / menos derecho que tú. /
Dime la verdad: / ponerle tope / a la cesantía, / ¿es modernizar / o es quitarle lo suyo / al trabajador? / Sandoval Legal: / donde la ley / se entiende."""

raw = json.load(open(f"{WORK}/words.json"))
raw = raw[:[i for i, w in enumerate(raw) if w[0].startswith("entiende")][0] + 1]
# sinalefa "tenía a": Whisper oye una sola "a"; se repone la del guion
_i = [w[0] for w in raw].index("tenía")
if raw[_i + 1][0] != "a": raw.insert(_i + 1, ["a", 3.88, 3.97, 1]); raw[_i][2] = 3.88
chunks_txt = [c.split() for c in TEXT.split("/")]
flat = [w for c in chunks_txt for w in c]
assert len(flat) == len(raw), (len(flat), len(raw))
def norm(s): return "".join(ch for ch in s.lower() if ch.isalnum())
for a, b in zip(flat, raw): assert norm(a) == norm(b[0]), (a, b)

def snap(s, e):
    """si más de la mitad inicial de la palabra cae en silencio, empieza donde acaba el silencio"""
    for se, d in zip(SIL, SILD):
        if s < se - .02 and e > se - d + .02 and (min(e, se) - max(s, se - d)) > .45 * (e - s): return se - .03
        if se - d - .02 <= s < se - .02 and e > se + .05: return se - .03
    return s
W, _p = [], -1
for f, r in zip(flat, raw):
    a = max(snap(r[1], r[2]), _p + .07); _p = a
    W.append(dict(w=f, s=shift(a), e=shift(max(r[2] - .001, a + .08)), s0=a, r0=r[1]))
CH, i = [], 0
for c in chunks_txt:
    CH.append(W[i:i + len(c)]); i += len(c)

def at(word, n=0, after=0.):
    k = [w for w in W if norm(w["w"]) == norm(word) and w["s"] >= after]
    return k[n]["s"]
T = {}
T["cogelo"] = at("Cógelo")
T["s2"] = at("proyecto") - .45
T["perimio"] = at("perimió") + .10
T["tocaba"] = at("siquiera")
T["s3"] = at("Hoy") - .30
T["art80"] = at("80"); T["igual"] = at("igualito")
T["b21"] = at("21"); T["b23"] = at("23")
T["s4"] = at("Pero") - .28
T["ponerle"] = at("ponerle"); T["tope"] = at("tope") + .05
T["seis"] = at("6"); T["vuelve"] = at("reforma") + .1; T["folder2"] = at("vuelve") + .28
T["s5"] = at("Y", after=T["vuelve"]) - .30
T["codigo"] = at("Código", after=T["s5"]); T["otra"] = at("otra", after=T["s5"])
T["muros"] = at("muros"); T["w1"] = at("110") + .05; T["w2"] = at("62") + .05
T["s6"] = at("Así") - .30
T["muchacho"] = at("muchacho"); T["menos"] = at("menos")
T["s7"] = at("Dime") - .30
T["modern"] = at("modernizar"); T["quitarle"] = at("quitarle")
T["s8"] = at("Sandoval") - .32
T["donde"] = at("Donde")
T["end"] = round((shift(VOICE_END) + .45) * FPS) / FPS     # aquí entra el cierre
T["total"] = T["end"] + 4.0
if __name__ == "__main__":
    for k, v in T.items(): print(f"{k:9s}{v:6.2f}")
