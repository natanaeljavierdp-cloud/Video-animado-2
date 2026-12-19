"""Línea de tiempo común (video + audio), derivada de los tiempos de Whisper."""
import json, os

WORK = os.environ.get("CC_WORK", "/tmp/claude-0/s/851534907998/scratchpad")
WORDS = json.load(open(os.path.join(WORK, "work", "words.json")))

# correcciones de texto (solo para subtítulos; los tiempos quedan iguales)
FIX = {"infantinos": "Infantino"}
for w in WORDS:
    k = w["w"].lower().strip(".,")
    if k in FIX:
        w["w"] = FIX[k] + w["w"][len(w["w"].rstrip(".,")):]


def T(word, n=1):
    """Inicio de la n-ésima aparición de `word` (sin puntuación, minúsculas)."""
    c = 0
    for w in WORDS:
        if w["w"].lower().strip("¿?.,!¡") == word.lower():
            c += 1
            if c == n:
                return w["s"]
    raise KeyError(word)


VOICE_END = WORDS[-1]["e"]
FPS = 30
W, H = 1080, 1920

# escenas
S1 = 0.0
S2 = T("las") - 0.05     # "las redes dijeron que sí"
S3 = T("argentina", 2)   # "Argentina ha derrotado a México"
S3_CARDS = T("1930")
YEARS = [T("1930"), T("2006"), T("2010"), T("2022")]
S4 = T("ninguna")
S5 = T("2010", 2) - 0.16  # "En 2010, un gol de Tévez"
S6 = T("pero")
S7 = T("egipto")
S8 = T("hay") - 0.05     # "Y hay algo más"
S9 = T("ahora", 2)
END_MAIN = VOICE_END + 1.35
CIERRE_DUR = 3.5
TOTAL = END_MAIN + CIERRE_DUR

FREEZES = [T("más"), S4, T("sacados")]
FREEZE_DUR = 0.5

SCENES = [S1, S2, S3, S4, S5, S6, S7, S8, S9, END_MAIN]

# eventos de efectos de sonido: (tiempo, tipo)
SFX = []
for t in FREEZES:
    SFX.append((t, "boom"))
for t in [S2, S3, S5, S6, S7, S8, S9]:
    SFX.append((t - 0.12, "whoosh"))
for t in YEARS:
    SFX.append((t, "click"))
SFX += [
    (0.25, "riser_hit"),
    (T("tévez") + 0.1, "click"),
    (T("valió"), "stamp"),
    (T("fuera"), "click"),
    (T("vargentina"), "pop"),
    (T("argenfifa"), "pop"),
    (S7 + 0.4, "pop"),
    (T("suiza") + 0.1, "pop"),
    (T("circularon"), "click"),
    (T("fifa") - 0.2, "pop"),
    (T("mejor"), "click"),
    (T("ayudan"), "click"),
    (T("te", 2), "pop"),
    (END_MAIN - 0.15, "whoosh"),
]

if __name__ == "__main__":
    for k in ["S2", "S3", "S3_CARDS", "S4", "S5", "S6", "S7", "S8", "S9", "END_MAIN", "TOTAL"]:
        print(k, round(globals()[k], 2))
    print("YEARS", YEARS, "FREEZES", FREEZES)
    print(sorted(SFX))
