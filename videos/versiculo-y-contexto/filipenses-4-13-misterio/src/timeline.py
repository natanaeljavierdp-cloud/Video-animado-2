import json, re, os
W = os.environ.get("VYC_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORDS = json.load(open(f"{W}/words_new.json"))
VOICE_DUR = 65.34
FPS = 24
MAIN_FRAMES = int(round(VOICE_DUR * FPS)) + 1  # 1569
MAIN_DUR = MAIN_FRAMES / FPS
CIERRE = 4.5


def norm(s):
    return re.sub(r"[^\wáéíóúüñ]", "", s.lower())


NW = [norm(w[0]) for w in WORDS]


def find(phrase, after=0.0):
    p = [norm(x) for x in phrase.split()]
    for i in range(len(NW) - len(p) + 1):
        if WORDS[i][1] + 1e-6 >= after and NW[i:i + len(p)] == p:
            return i
    raise KeyError(phrase)


def ts(phrase, after=0.0):
    return WORDS[find(phrase, after)][1]


def te(phrase, after=0.0):
    i = find(phrase, after)
    return WORDS[i + len(phrase.split()) - 1][2]


A = {}
A["dos"] = ts("dos mil")
A["pero"] = ts("pero él")
A["fil"] = ts("filipenses")
A["mira"] = ts("mira")
A["preso"] = ts("preso")
A["yhay"] = ts("y hay")
A["unvers"] = ts("un versículo antes")
A["secreto"] = ts("secreto")
A["engriego"] = ts("en griego")
A["palabra"] = ts("palabra que aparece")
A["aparece"] = ts("aparece una sola")
A["era"] = ts("era la palabra")
A["iniciado"] = ts("iniciado")
A["ycual"] = ts("y cuál")
A["estar"] = ts("estar en paz")
A["paz"] = ts("paz")
A["hambre"] = ts("hambre")
A["mesa"] = ts("mesa llena")
A["mesa_e"] = te("mesa llena")
A["conmucho"] = ts("con mucho")
A["sinnada"] = ts("sin nada")
A["entonces"] = ts("entonces")
A["todolopuedo1"] = ts("todo lo puedo no")
A["todovoy"] = ts("todo lo voy")
A["lograr_e"] = te("lograr")
A["lograr_e"] = 43.86  # measured on edited audio (whisper end was inflated)
A["significa2"] = 44.80  # measured onset
A["todoatr"] = ts("todo lo puedo atravesar")
A["atravesar"] = ts("atravesar", A["todoatr"])
A["noes"] = ts("no es un")
A["noche"] = ts("noche")
A["aunasi"] = ts("aun así")
A["pie_e"] = te("pie")
A["ytu"] = ts("y tú")
A["que"] = ts("qué estás")
A["sigueme"] = ts("sígueme")

# verse word timings (Filipenses 4:13 text)
VERSE_I = find("todo lo puedo en cristo")
GREEK_TEXT = "μεμύημαι"

if __name__ == "__main__":
    for k, v in A.items():
        print(f"{k:14s} {v:7.2f}")
    print("frames", MAIN_FRAMES, MAIN_DUR)
