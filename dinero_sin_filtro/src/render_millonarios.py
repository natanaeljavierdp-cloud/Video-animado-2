# Dinero Sin Filtro — "Comprar, pedir prestado y esperar"
# Render 2D: Pillow + numpy, ffmpeg en paralelo. Uso: python3 render_millonarios.py [frame_inicial frame_final salida.mp4]
import json, math, os, sys, subprocess, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 24
DUR = 50.2857
NFRAMES = math.ceil(DUR * FPS)

BLACK = (17, 17, 17); GREEN = (31, 163, 91); GREY = (138, 138, 138); RED = (217, 59, 48)
DARK = (14, 15, 14); BONE = (247, 245, 240); WHITE = (255, 255, 255)

FONTS = {
    "black": "/usr/share/fonts/opentype/inter/Inter-Black.otf",
    "bold": "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf",
}
@lru_cache(None)
def font(name, size): return ImageFont.truetype(FONTS[name], size)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d)
def eo(x): return 1 - (1 - x) ** 3
def eob(x, s=1.7):
    x -= 1; return 1 + x * x * ((s + 1) * x + s)
def eio(x): return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- elementos (cache)
@lru_cache(maxsize=2048)
def txt(text, size, color, fname="black", glow=0, stroke=0, scolor=(0, 0, 0), track=0):
    f = font(fname, size)
    pad = 12 + glow * 3 + stroke
    if track:
        widths = [f.getlength(c) for c in text]
        tw = int(sum(widths) + track * (len(text) - 1))
    else:
        tw = int(f.getlength(text))
    asc, desc = f.getmetrics()
    th = asc + desc
    im = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if track:
        x = pad
        for c, w in zip(text, widths):
            d.text((x, pad), c, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=scolor)
            x += w + track
    else:
        d.text((pad, pad), text, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=scolor)
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(glow))
        a = np.asarray(g).astype(np.float32); a[..., 3] = np.clip(a[..., 3] * 2.2, 0, 255)
        g = Image.fromarray(a.astype(np.uint8)); g.alpha_composite(im); im = g
    return im

def put(dst, el, cx, cy, alpha=1.0, scale=1.0, rot=0.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        el = el.resize((max(1, int(el.width * scale)), max(1, int(el.height * scale))), Image.BICUBIC)
    if rot: el = el.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 0.997:
        el = el.copy(); el.putalpha(el.getchannel("A").point([int(i * alpha) for i in range(256)]))
    x0, y0 = int(round(cx - el.width / 2)), int(round(cy - el.height / 2))
    sx, sy = max(0, -x0), max(0, -y0)
    ex, ey = min(el.width, dst.width - x0), min(el.height, dst.height - y0)
    if ex <= sx or ey <= sy: return
    dst.alpha_composite(el, (x0 + sx, y0 + sy), (sx, sy, ex, ey))

@lru_cache(maxsize=256)
def card(w, h, fill, outline=None, ow=0, r=28, shadow=0, alpha=255):
    pad = shadow * 2 + 4
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + shadow // 2, pad + w, pad + h + shadow // 2], r, fill=(0, 0, 0, 70))
        im = sh.filter(ImageFilter.GaussianBlur(shadow))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + w, pad + h], r, fill=fill + (alpha,) if fill else None,
                        outline=(outline + (255,)) if outline else None, width=ow)
    return im

@lru_cache(maxsize=64)
def icon(kind, size, color):
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = color + (255,); lw = int(S * 0.07)
    if kind == "chart":
        pts = [(0.12, 0.78), (0.35, 0.55), (0.52, 0.66), (0.86, 0.24)]
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=lw, joint="curve")
        d.polygon([(0.88 * S, 0.18 * S), (0.92 * S, 0.40 * S), (0.70 * S, 0.24 * S)], fill=c)
        d.line([(0.1 * S, 0.9 * S), (0.92 * S, 0.9 * S)], fill=c, width=lw // 2)
    elif kind == "building":
        d.rectangle([0.22 * S, 0.12 * S, 0.78 * S, 0.9 * S], outline=c, width=lw)
        for i in range(3):
            for j in range(4):
                x = 0.32 + i * 0.13; y = 0.22 + j * 0.15
                d.rectangle([x * S, y * S, (x + 0.08) * S, (y + 0.08) * S], fill=c)
    elif kind == "house":
        d.polygon([(0.5 * S, 0.12 * S), (0.92 * S, 0.5 * S), (0.08 * S, 0.5 * S)], fill=c)
        d.rectangle([0.2 * S, 0.48 * S, 0.8 * S, 0.9 * S], fill=c)
        d.rectangle([0.43 * S, 0.62 * S, 0.57 * S, 0.9 * S], fill=(0, 0, 0, 0))
    elif kind == "lock":
        d.rounded_rectangle([0.2 * S, 0.45 * S, 0.8 * S, 0.9 * S], int(S * 0.06), fill=c)
        d.arc([0.3 * S, 0.12 * S, 0.7 * S, 0.62 * S], 180, 360, fill=c, width=lw)
        d.line([(0.3 * S, 0.37 * S), (0.3 * S, 0.47 * S)], fill=c, width=lw)
        d.line([(0.7 * S, 0.37 * S), (0.7 * S, 0.47 * S)], fill=c, width=lw)
    elif kind == "bank":
        d.polygon([(0.5 * S, 0.08 * S), (0.92 * S, 0.3 * S), (0.08 * S, 0.3 * S)], fill=c)
        for i in range(4):
            x = 0.17 + i * 0.2
            d.rectangle([x * S, 0.36 * S, (x + 0.1) * S, 0.78 * S], fill=c)
        d.rectangle([0.08 * S, 0.82 * S, 0.92 * S, 0.92 * S], fill=c)
    elif kind == "cycle":
        d.arc([0.12 * S, 0.12 * S, 0.88 * S, 0.88 * S], 200, 340, fill=c, width=lw)
        d.arc([0.12 * S, 0.12 * S, 0.88 * S, 0.88 * S], 20, 160, fill=c, width=lw)
        d.polygon([(0.86 * S, 0.3 * S), (0.98 * S, 0.5 * S), (0.72 * S, 0.5 * S)], fill=c)
        d.polygon([(0.14 * S, 0.7 * S), (0.02 * S, 0.5 * S), (0.28 * S, 0.5 * S)], fill=c)
    elif kind == "person":
        d.ellipse([0.33 * S, 0.06 * S, 0.67 * S, 0.4 * S], fill=c)
        d.pieslice([0.12 * S, 0.46 * S, 0.88 * S, 1.3 * S], 180, 360, fill=c)
    return im.resize((size, size), Image.LANCZOS)

def icon_badge(kind, size, fg, bg):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, size - 1, size - 1], fill=bg + (255,))
    ic = icon(kind, int(size * 0.58), fg)
    im.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
    return im

@lru_cache(maxsize=32)
def stamp_el(text, color, size=112):
    t = txt(text, size, color, "black")
    w, h = t.width + 50, t.height + 10
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + w, 30 + h], 18, outline=color + (255,), width=12)
    im.alpha_composite(t, (30 + (w - t.width) // 2, 30 + (h - t.height) // 2))
    a = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(len(text))
    nz = rng.random(a.shape[:2]); nz = np.asarray(Image.fromarray((nz * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255.0
    a[..., 3] *= np.where(nz > 0.62, 0.35, 1.0)
    im = Image.fromarray(a.astype(np.uint8))
    if color != RED: return im
    g = im.filter(ImageFilter.GaussianBlur(14)); ga = np.asarray(g).astype(np.float32); ga[..., 3] *= 1.6
    g = Image.fromarray(np.clip(ga, 0, 255).astype(np.uint8)); g.alpha_composite(im)
    return g

# ---------------------------------------------------------------- subtítulos
WORDS = json.load(open(os.path.join(HERE, "words_millonarios.json"), encoding="utf-8"))
FIX = {"Entonces": "¿Entonces", "¿qué": "qué", "entiendes": "entiendes..."}
CLOSE_IDX = next(i for i, w in enumerate(WORDS) if w[0].startswith("Sígueme"))
GREEN_W = {"millonarios", "millones", "acciones", "empresas", "propiedades", "garantía", "ingreso", "subiendo",
           "comprar", "esperar", "legal", "dinero", "ganancia"}
RED_W = {"molestar", "impuestos", "prestado", "préstamo", "intereses", "controlándote", "venden"}
words = []
for i, (w, a, b) in enumerate(WORDS):
    disp = FIX.get(w, w)
    if i > CLOSE_IDX and w.lower().strip(".,") in ("dinero", "sin", "filtro"):
        disp = {"dinero": "Dinero", "sin": "Sin", "filtro": "Filtro."}[w.lower().strip(".,")]
    key = w.lower().strip("¿?,.…")
    col = GREEN if key in GREEN_W else RED if key in RED_W else WHITE
    if i > CLOSE_IDX and key in ("dinero", "sin", "filtro"): col = GREEN if i < CLOSE_IDX + 5 else (GREEN if key == "dinero" else WHITE)
    show = disp.rstrip(",.").upper() if not disp.endswith("...") else disp.upper()
    words.append(dict(w=show, a=a, b=b, col=col, brk=disp[-1] in ",.?…" or disp.endswith("...")))
# agrupar en frases cortas
WEAK = {"Y","A","EL","LES","TE","LA","DE","O","CON","COMO","UN","SUS","LE","SOBRE","SIN","QUE","SI","EN","LAS"}
chunks, cur = [], []
for i, w in enumerate(words):
    if cur and (w["a"] - cur[-1]["b"] > 0.38 or i == CLOSE_IDX): chunks.append(cur); cur = []
    cur.append(w)
    if w["brk"] or len(cur) >= 3 or sum(len(x["w"]) for x in cur) > 15:
        if len(cur) > 1 and not w["brk"] and w["w"] in WEAK and i + 1 < len(words):
            chunks.append(cur[:-1]); cur = [cur[-1]]
        else:
            chunks.append(cur); cur = []
if cur: chunks.append(cur)
for k, c in enumerate(chunks):
    c_end = chunks[k + 1][0]["a"] if k + 1 < len(chunks) else DUR
    for w in c: w["chunk_end"] = min(c_end, c[-1]["b"] + 0.6) if k + 1 < len(chunks) else DUR
SUB_SIZE = 88; SUB_Y = 330

def draw_subs(img, t):
    for c in chunks:
        if c[0]["a"] - 0.06 <= t < c[0]["chunk_end"]:
            els = [txt(w["w"], SUB_SIZE, w["col"], "black", 0, 10, (0, 0, 0)) for w in c]
            sp = -12
            lines = [[]]; lw = 0
            for e, w in zip(els, c):
                if lines[-1] and lw + e.width + sp > 1000: lines.append([]); lw = 0
                lines[-1].append((e, w)); lw += e.width + sp
            for li, line in enumerate(lines):
                tot = sum(e.width for e, _ in line) + sp * (len(line) - 1)
                x = W / 2 - tot / 2; y = SUB_Y + li * 112 - (len(lines) - 1) * 56
                for e, w in line:
                    if t >= w["a"] - 0.06:
                        p = prog(t, w["a"] - 0.06, 0.14)
                        sc = 1.0 + 0.22 * (1 - eo(p))
                        put(img, e, x + e.width / 2, y, alpha=clamp(p * 2.5), scale=sc)
                    x += e.width + sp
            return

# ---------------------------------------------------------------- escenas
def W_(i): return WORDS[i][1]
def find(word, after=0.0):
    for w, a, b in WORDS:
        if a >= after - 1e-6 and w.lower().strip("¿?,.…") == word: return a
    raise KeyError(word)

T = dict(
    millones=find("millones"), sin=find("sin"), sueldo=find("sueldo"), alto=find("alto"),
    la=find("la", 5), molestar=find("molestar"), muchos=find("muchos"), salario=find("salario"),
    acciones=find("acciones", 9), empresas=find("empresas"), propiedades=find("propiedades"),
    necesitan=find("necesitan"), no_venden=find("no", 14), venden=find("venden"), venden2=find("venden", 15.4),
    pagan=find("pagan"), impuestos=find("impuestos"), ganancia=find("ganancia"),
    entonces=find("entonces"), que=find("qué"), piden=find("piden"), usan=find("usan"),
    acciones2=find("acciones", 21), garantia=find("garantía"), banco=find("banco"), presta=find("presta"),
    millones2=find("millones", 23), intereses=find("intereses"), prestamo=find("préstamo"), no_es=find("no", 26),
    ingreso=find("ingreso"), pagan2=find("pagan", 27.9), impuestos2=find("impuestos", 28), como=find("como", 28.5),
    mientras=find("mientras"), acciones3=find("acciones", 30.6), subiendo=find("subiendo"), pagan3=find("pagan", 32.5),
    prestamo2=find("préstamo", 33), piden2=find("piden", 34), en=find("en", 34.9), estrategia=find("estrategia"),
    comprar=find("comprar"), pedir=find("pedir"), esperar=find("esperar"), es=find("es", 41), legal=find("legal"),
    gente=find("gente"), casi=find("casi"), conoce=find("conoce"), sigueme=find("sígueme"), porque=find("porque", 46),
)

SCENES = [  # (inicio, fin, tema, función)
    (0.0, 5.15, "dark", "s_hook"), (5.15, 7.6, "dark", "s_respuesta"), (7.6, 12.55, "light", "s_activos"),
    (12.55, 18.0, "dark", "s_novenden"), (18.0, 20.8, "dark", "s_quehacen"), (20.8, 25.45, "dark", "s_flujo"),
    (25.45, 29.45, "light", "s_prestamo"), (29.45, 34.9, "dark", "s_grafica"), (34.9, 41.25, "dark", "s_titulo"),
    (41.25, 44.75, "light", "s_legal"), (44.75, DUR + 1, "dark", "s_cierre"),
]
TRANS = {5.15: "flash", 7.6: "wipe", 12.55: "wipe", 18.0: "flash", 20.8: "wipe", 25.45: "wipe",
         29.45: "wipe", 34.9: "flash", 41.25: "wipe", 44.75: "flash"}
FREEZES = [T["molestar"], T["piden"], T["legal"]]
STAMPS = [  # (t, texto, color, y, rot)
    (T["molestar"], "TE VA A MOLESTAR", RED, 1130, -7),
    (T["piden"], "PIDEN PRESTADO", RED, 1180, 6),
    (T["legal"], "ES LEGAL", GREEN, 880, -6),
]

def fade_in(t, t0, d=0.25): return eo(prog(t, t0, d))

def s_hook(img, t):
    # GASTA: contador que no se detiene -> MILLONES ; SUELDO: barra mínima
    a = fade_in(t, 0.05, 0.4)
    put(img, txt("LO QUE GASTA", 40, GREY, "mono", track=8), W / 2, 680, a)
    if t < T["millones"]:
        rnd = random.Random(int(t * 12))
        nd = 1 + int(min(7, (t / T["millones"]) * 8))
        num = "".join(str(rnd.randint(0, 9)) for _ in range(nd))
        num = f"{int(num):,}".replace(",", ".")
        put(img, txt("$ " + num, 118, WHITE, "mono"), W / 2, 800, a)
    else:
        p = prog(t, T["millones"], 0.22)
        put(img, txt("MILLONES", 132, GREEN, "mono", glow=12), W / 2, 800, 1, 1.25 - 0.25 * eob(p))
    # barra grande verde
    p = eo(prog(t, 0.3, T["millones"] + 0.3))
    bw = int(40 + 860 * p)
    put(img, card(bw, 54, GREEN, r=12), 90 + bw / 2, 930, a)
    # sueldo
    a2 = fade_in(t, T["sin"], 0.3)
    put(img, txt("SU SUELDO", 40, GREY, "mono", track=8), W / 2, 1200, a2)
    p2 = eo(prog(t, T["sueldo"], 0.5))
    sw = int(10 + 70 * p2)
    put(img, card(sw, 54, GREY, r=12), 90 + sw / 2, 1290, a2)
    if t >= T["alto"]:
        p3 = prog(t, T["alto"], 0.2)
        put(img, txt("¿ALTO?", 150, WHITE, "black"), W / 2, 1480, clamp(p3 * 2), 1.3 - 0.3 * eob(p3))

def s_respuesta(img, t):
    p = prog(t, T["la"], 0.5)
    put(img, txt("LA RESPUESTA", 120, WHITE, "black"), W / 2, 880 - 40 * (1 - eo(p)), eo(p))
    put(img, txt("TE VA A...", 70, GREY, "black"), W / 2, 1000, fade_in(t, T["la"] + 0.7, 0.4) * (t < T["molestar"]))

def asset_card(label, kind, t0, t, y):
    if t < t0 - 0.02: return None
    p = prog(t, t0, 0.45)
    return (label, kind, p, y)

def s_activos(img, t):
    # salario tachado
    a = fade_in(t, T["muchos"], 0.3)
    yS = 700
    put(img, card(820, 160, WHITE, (200, 200, 195), 3, 30, 18), W / 2, yS, a)
    put(img, txt("SALARIO", 76, BLACK, "black"), W / 2 - 80, yS, a)
    put(img, txt("$/MES", 44, GREY, "mono"), W / 2 + 270, yS, a)
    if t >= T["salario"]:
        p = eo(prog(t, T["salario"] + 0.15, 0.3))
        ln = Image.new("RGBA", (int(860 * p) + 2, 22), (0, 0, 0, 0))
        ImageDraw.Draw(ln).rectangle([0, 0, ln.width, 21], fill=BLACK + (255,))
        put(img, ln, W / 2 - 430 + ln.width / 2, yS, 1, 1, 4)
        put(img, txt("NO VIVEN DE ESTO", 38, GREY, "mono", track=4), W / 2, yS + 125, p)
    for (label, kind, t0, y) in [("ACCIONES", "chart", T["acciones"], 1010), ("EMPRESAS", "building", T["empresas"], 1220),
                                  ("PROPIEDADES", "house", T["propiedades"], 1430)]:
        if t < t0 - 0.05: continue
        p = prog(t, t0 - 0.05, 0.45)
        x = W / 2 + 700 * (1 - eob(p))
        put(img, card(860, 170, WHITE, GREEN, 5, 34, 20), x, y, clamp(p * 3))
        put(img, icon_badge(kind, 120, WHITE, GREEN), x - 330, y, clamp(p * 3))
        put(img, txt(label, 78, BLACK, "black"), x + 60, y, clamp(p * 3))

def s_novenden(img, t):
    a = fade_in(t, T["necesitan"] - 0.05, 0.35)
    put(img, txt("NECESITAN DINERO", 44, GREY, "mono", track=6), W / 2, 640, a)
    put(img, card(700, 170, (24, 30, 26), GREEN, 5, 34), W / 2, 780, a)
    put(img, icon_badge("chart", 110, DARK, GREEN), W / 2 - 250, 780, a)
    put(img, txt("ACCIONES", 82, WHITE, "black"), W / 2 + 50, 780, a)
    # botón vender tachado
    if t >= T["no_venden"] - 0.05:
        p = prog(t, T["no_venden"] - 0.05, 0.35)
        put(img, card(520, 140, (40, 40, 40), GREY, 4, 70), W / 2, 1020, clamp(p * 3), 1.15 - 0.15 * eob(p))
        put(img, txt("VENDER", 76, (190, 190, 190), "black"), W / 2, 1020, clamp(p * 3), 1.15 - 0.15 * eob(p))
        if t >= T["venden"] + 0.12:
            p2 = prog(t, T["venden"] + 0.12, 0.18)
            put(img, txt("✕", 1, RED) if False else txt("X", 230, RED, "black", glow=14), W / 2 + 330, 1020, clamp(p2 * 3), 1.6 - 0.6 * eo(p2))
    # ganancia -> impuestos
    if t >= T["venden2"]:
        p = prog(t, T["venden2"], 0.4)
        put(img, txt("SI VENDEN:", 44, GREY, "mono", track=6), W / 2, 1250, eo(p))
        gw = 860
        g = eo(prog(t, T["pagan"], 0.4))
        put(img, card(int(gw * max(g, 0.02)), 80, GREEN, r=14), 110 + gw * max(g, 0.02) / 2, 1360, eo(p))
        put(img, txt("GANANCIA", 46, DARK, "black"), 110 + 170, 1360, g)
        if t >= T["impuestos"]:
            r = eo(prog(t, T["impuestos"], 0.55)) * 0.38
            rw = int(gw * r)
            if rw > 2:
                put(img, card(rw, 80, RED, r=14), 110 + gw - rw / 2, 1360, 1)
                glow = card(rw + 30, 110, RED, r=20).filter(ImageFilter.GaussianBlur(16))
                put(img, glow, 110 + gw - rw / 2, 1360, 0.7)
            pi = prog(t, T["impuestos"], 0.25)
            put(img, txt("- IMPUESTOS", 70, RED, "black", glow=12), W / 2, 1500, clamp(pi * 3), 1.2 - 0.2 * eob(pi))

def s_quehacen(img, t):
    p = prog(t, T["entonces"], 0.3)
    put(img, txt("¿ENTONCES", 130, WHITE, "black"), W / 2, 820, eo(p), 1.1 - 0.1 * eo(p))
    p2 = prog(t, T["que"], 0.3)
    put(img, txt("QUÉ HACEN?", 130, GREEN, "black", glow=10), W / 2, 970, eo(p2), 1.1 - 0.1 * eo(p2))

def arrow(img, x, y0, y1, p, color, t):
    if p <= 0: return
    L = (y1 - y0) * p
    lay = Image.new("RGBA", (60, int(y1 - y0) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    off = (t * 120) % 40
    yy = -40 + off
    while yy < L - 30:
        d.rectangle([24, max(0, yy), 36, max(0, yy + 22)], fill=color + (255,)); yy += 40
    if L > 30: d.polygon([(6, L - 34), (54, L - 34), (30, L)], fill=color + (255,))
    put(img, lay, x, y0 + lay.height / 2 - 20)

def s_flujo(img, t):
    # acciones (garantía) -> banco -> millones (intereses bajos)
    p = prog(t, T["usan"] - 0.05, 0.4)
    put(img, card(640, 150, (24, 30, 26), GREEN, 5, 32), W / 2, 680, eo(p), 1.1 - 0.1 * eo(p))
    put(img, icon_badge("chart", 96, DARK, GREEN), W / 2 - 220, 680, eo(p))
    put(img, txt("ACCIONES", 72, WHITE, "black"), W / 2 + 50, 680, eo(p))
    if t >= T["garantia"]:
        pg = prog(t, T["garantia"], 0.3)
        put(img, card(420, 70, GREEN, r=35), W / 2, 790, eo(pg), 1.3 - 0.3 * eob(pg))
        put(img, icon("lock", 40, DARK), W / 2 - 150, 790, eo(pg), 1.3 - 0.3 * eob(pg))
        put(img, txt("GARANTÍA", 40, DARK, "black", track=3), W / 2 + 25, 790, eo(pg), 1.3 - 0.3 * eob(pg))
    arrow(img, W / 2, 840, 960, eo(prog(t, T["garantia"] + 0.25, 0.4)), GREEN, t)
    pb = prog(t, T["banco"] - 0.05, 0.35)
    put(img, card(560, 170, (34, 34, 34), (200, 200, 200), 4, 30), W / 2, 1060, eo(pb), 1.15 - 0.15 * eob(pb))
    put(img, icon("bank", 100, (220, 220, 220)), W / 2 - 170, 1060, eo(pb))
    put(img, txt("BANCO", 80, WHITE, "black"), W / 2 + 60, 1060, eo(pb))
    arrow(img, W / 2, 1155, 1260, eo(prog(t, T["presta"], 0.35)), GREEN, t)
    if t >= T["millones2"]:
        pm = prog(t, T["millones2"], 0.25)
        if t < T["millones2"] + 0.35:
            rnd = random.Random(int(t * 14))
            put(img, txt("$ " + f"{rnd.randint(1000000, 9999999):,}".replace(",", "."), 104, GREEN, "mono", glow=10), W / 2, 1340, eo(pm))
        else:
            put(img, txt("$ MILLONES", 112, GREEN, "mono", glow=12), W / 2, 1340, 1, 1.15 - 0.15 * eob(prog(t, T["millones2"] + 0.35, 0.2)))
    if t >= T["intereses"]:
        pi = prog(t, T["intereses"], 0.3)
        put(img, txt("INTERESES BAJOS", 56, RED, "black", glow=12), W / 2, 1510, eo(pi), 1.2 - 0.2 * eob(pi))
        # medidor de interés bajo
        put(img, card(500, 18, (60, 60, 60), r=9), W / 2, 1590, eo(pi))
        bw = int(500 * 0.18 * eo(prog(t, T["intereses"] + 0.1, 0.5)))
        if bw > 2: put(img, card(bw, 18, RED, r=9), W / 2 - 250 + bw / 2, 1590, 1)

def s_prestamo(img, t):
    p = prog(t, T["prestamo"] - 0.05, 0.3)
    put(img, txt("PRÉSTAMO", 130, RED, "black", glow=10), W / 2, 740, eo(p), 1.15 - 0.15 * eob(p))
    p2 = prog(t, T["no_es"], 0.25)
    put(img, txt("≠", 170, BLACK, "bold"), W / 2, 905, eo(p2), 1.6 - 0.6 * eob(p2))
    p3 = prog(t, T["ingreso"], 0.3)
    put(img, txt("INGRESO", 130, GREEN, "black"), W / 2, 1075, eo(p3), 1.15 - 0.15 * eob(p3))
    if t >= T["pagan2"] - 0.1:
        p4 = prog(t, T["pagan2"] - 0.1, 0.3)
        put(img, card(860, 230, WHITE, (210, 208, 200), 3, 30, 18), W / 2, 1390, eo(p4))
        put(img, txt("IMPUESTOS", 84, BLACK, "black"), W / 2, 1355, eo(p4))
        put(img, txt("COMO UN SUELDO", 40, GREY, "mono", track=4), W / 2, 1445, fade_in(t, T["como"], 0.3))
        if t >= T["impuestos2"] + 0.25:
            q = eo(prog(t, T["impuestos2"] + 0.25, 0.25))
            ln = Image.new("RGBA", (int(620 * q) + 2, 18), (0, 0, 0, 0))
            ImageDraw.Draw(ln).rectangle([0, 0, ln.width, 17], fill=BLACK + (255,))
            put(img, ln, W / 2 - 310 + ln.width / 2, 1355, 1, 1, 3)
            put(img, txt("NO", 120, BLACK, "black"), W / 2 + 330, 1260, q, 1.4 - 0.4 * eob(q), 12)

CHART = None
def chart_pts():
    global CHART
    if CHART is None:
        rng = np.random.default_rng(21); y = [0.0]
        for i in range(119): y.append(y[-1] + rng.normal(0.085, 0.5))
        y = np.array(y); y = (y - y.min()) / (y.max() - y.min())
        y = 0.08 + 0.84 * y; y[-1] = max(y[-1], 0.95)
        CHART = y
    return CHART

def s_grafica(img, t):
    x0, y0, cw, ch = 100, 600, 880, 680
    a = fade_in(t, 29.45, 0.4)
    put(img, card(cw + 40, ch + 120, (20, 24, 21), (45, 60, 50), 2, 24), W / 2, y0 + ch / 2 - 20, a)
    put(img, txt("ACCIONES  ▲", 44, GREEN, "mono", track=2), x0 + 170, y0 + 10, a)
    put(img, txt("LIVE", 30, GREY, "mono", track=4), x0 + cw - 60, y0 + 10, a)
    lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(1, 6):
        d.line([(0, ch * i / 6), (cw, ch * i / 6)], fill=(70, 80, 72, 120), width=2)
    for i in range(1, 8):
        d.line([(cw * i / 8, 60), (cw * i / 8, ch)], fill=(70, 80, 72, 70), width=2)
    y = chart_pts()
    p = eio(prog(t, T["mientras"], T["subiendo"] + 0.6 - T["mientras"]))
    n = max(2, int(len(y) * p))
    pts = [(cw * i / (len(y) - 1), ch - y[i] * (ch - 80)) for i in range(n)]
    area = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(area).polygon(pts + [(pts[-1][0], ch), (0, ch)], fill=GREEN + (60,))
    lay.alpha_composite(area)
    ln = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(ln).line(pts, fill=GREEN + (255,), width=8, joint="curve")
    gl = ln.filter(ImageFilter.GaussianBlur(10))
    lay.alpha_composite(gl); lay.alpha_composite(gl); lay.alpha_composite(ln)
    hx, hy = pts[-1]
    r = 14 + 4 * math.sin(t * 10)
    ImageDraw.Draw(lay).ellipse([hx - r, hy - r, hx + r, hy + r], fill=WHITE + (255,))
    put(img, lay, x0 + cw / 2, y0 + 60 + ch / 2 - 40, a)
    if t >= T["subiendo"]:
        ps = prog(t, T["subiendo"], 0.3)
        put(img, txt("▲ SUBIENDO", 64, GREEN, "black", glow=10), W / 2 - 140, y0 + 150, eo(ps), 1.3 - 0.3 * eob(ps))
    # ciclo préstamo
    if t >= T["pagan3"] - 0.05:
        p1 = prog(t, T["pagan3"] - 0.05, 0.3)
        put(img, icon("cycle", 120, GREY), 160, 1500, eo(p1), 1, -((t - T["pagan3"]) * 180) % 360)
        put(img, card(700, 110, (40, 16, 14), RED, 4, 55), W / 2 + 80, 1440, eo(p1), 1.15 - 0.15 * eob(p1))
        put(img, txt("PAGAN EL PRÉSTAMO", 56, WHITE, "black"), W / 2 + 80, 1440, eo(p1), 1.15 - 0.15 * eob(p1))
    if t >= T["piden2"] - 0.05:
        p2 = prog(t, T["piden2"] - 0.05, 0.3)
        put(img, card(700, 110, RED, RED, 4, 55), W / 2 + 80, 1580, eo(p2), 1.15 - 0.15 * eob(p2))
        put(img, txt("O PIDEN OTRO", 56, WHITE, "black"), W / 2 + 80, 1580, eo(p2), 1.15 - 0.15 * eob(p2))

def s_titulo(img, t):
    put(img, txt("EN EL MUNDO DE LAS FINANZAS", 38, GREY, "mono", track=3), W / 2, 640, fade_in(t, T["en"], 0.5))
    put(img, txt("LA ESTRATEGIA SE LLAMA:", 46, WHITE, "mono", track=3), W / 2, 710, fade_in(t, T["estrategia"], 0.5))
    rows = [("COMPRAR,", WHITE, T["comprar"], 900, 0), ("PEDIR PRESTADO", RED, T["pedir"], 1090, 12), ("Y ESPERAR.", GREEN, T["esperar"] - 0.25, 1280, 10)]
    for i, (s, col, t0, y, gl) in enumerate(rows):
        if t < t0 - 0.03: continue
        p = prog(t, t0 - 0.03, 0.28)
        sz = 130 if i != 1 else 112
        put(img, txt(s, sz, col, "black", glow=gl), W / 2, y, clamp(p * 3), 1.5 - 0.5 * eob(p))
        put(img, card(int(160 * eo(p)) + 2, 10, col, r=5), W / 2, y + 85, eo(p))
    if t >= T["esperar"] + 0.6:
        pp = prog(t, T["esperar"] + 0.6, 0.4)
        put(img, txt("1  ·  2  ·  3", 40, GREY, "mono", track=4), W / 2, 1450, eo(pp))

def s_legal(img, t):
    put(img, txt("¿ES LEGAL?", 60, GREY, "black"), W / 2, 720, fade_in(t, T["es"] - 0.1, 0.25) * (t < T["legal"]))
    if t >= T["gente"] - 0.25:
        pa = prog(t, T["gente"] - 0.25, 0.4)
        put(img, txt("LA GENTE NORMAL", 44, GREY, "mono", track=6), W / 2, 1060, eo(pa))
        cols, rows = 9, 4
        lit = {(2, 1), (6, 2)}
        for r in range(rows):
            for c in range(cols):
                k = r * cols + c
                pk = prog(t, T["gente"] - 0.2 + k * 0.012, 0.25)
                on = (c, r) in lit and t >= T["casi"] + 0.25
                col = GREEN if on else (150, 150, 146)
                put(img, icon("person", 82, col), 140 + c * 100, 1180 + r * 108, eo(pk), 0.6 + 0.4 * eob(pk) if not on else 1.18)
        if t >= T["casi"]:
            pc = prog(t, T["casi"], 0.3)
            put(img, txt("CASI NUNCA LA CONOCE", 58, BLACK, "black"), W / 2, 1650, eo(pc), 1.15 - 0.15 * eob(pc))

LOGO = Image.open(os.path.join(ROOT, "logo_dinero_sin_filtro.png")).convert("RGBA")
LOGO_BIG = LOGO.resize((440, 440), Image.LANCZOS)
LOGO_SMALL = LOGO.resize((118, 118), Image.LANCZOS)
_lg = LOGO_BIG.filter(ImageFilter.GaussianBlur(30)); _a = np.asarray(_lg).astype(np.float32)
_a[..., :3] = GREEN; _a[..., 3] *= 0.9
LOGO_GLOW = Image.fromarray(_a.astype(np.uint8))

def s_cierre(img, t):
    p = prog(t, 44.8, 0.55)
    put(img, LOGO_GLOW, W / 2, 860, eo(p) * (0.6 + 0.2 * math.sin(t * 3)), 1.25)
    put(img, LOGO_BIG, W / 2, 860, eo(p), 0.7 + 0.3 * eob(p))
    p2 = prog(t, 45.4, 0.4)
    put(img, txt("DINERO", 120, WHITE, "black"), W / 2, 1170, eo(p2), 1.1 - 0.1 * eo(p2))
    put(img, txt("SIN FILTRO", 120, GREEN, "black", glow=8), W / 2, 1300, eo(prog(t, 45.75, 0.4)))
    if t >= T["sigueme"]:
        ps = prog(t, T["sigueme"], 0.35)
        put(img, card(360, 96, WHITE, r=48), W / 2, 1460, eo(ps), 1.2 - 0.2 * eob(ps))
        put(img, txt("SÍGUEME", 54, BLACK, "black"), W / 2, 1460, eo(ps), 1.2 - 0.2 * eob(ps))
    if False:
        put(img, txt("EL DINERO QUE NO ENTIENDES", 38, GREY, "mono", track=2), W / 2, 1600, fade_in(t, T["porque"] + 0.3, 0.5))
        pc = prog(t, 48.32, 0.4)
        put(img, txt("TERMINA CONTROLÁNDOTE", 60, RED, "black", glow=10), W / 2, 1680, eo(pc), 1.1 - 0.1 * eo(pc))

FUNCS = {n: globals()[n] for _, _, _, n in SCENES}

# ---------------------------------------------------------------- capas y post
def make_bg(theme):
    BW, BH = W + 200, H + 260
    rng = np.random.default_rng(3 if theme == "dark" else 4)
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    if theme == "dark":
        base = np.zeros((BH, BW, 3), np.float32) + DARK
        g = np.exp(-(((xx - BW * 0.5) / (BW * 0.55)) ** 2 + ((yy - BH * 0.38) / (BH * 0.38)) ** 2))
        base += g[..., None] * np.array([2, 18, 9], np.float32)
        im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for x in range(0, BW, 90): d.line([(x, 0), (x, BH)], fill=(60, 120, 80, 26), width=2)
        for y in range(0, BH, 90): d.line([(0, y), (BW, y)], fill=(60, 120, 80, 26), width=2)
        # velas de mercado tenues al fondo
        x = 30; v = BH * 0.62
        while x < BW:
            v += rng.normal(-3, 30); hgt = abs(rng.normal(60, 30)); up = rng.random() > 0.42
            col = (31, 163, 91, 34) if up else (120, 120, 120, 26)
            d.rectangle([x, v - hgt, x + 22, v], fill=col); d.line([(x + 11, v - hgt - 30), (x + 11, v + 30)], fill=col, width=3)
            x += 46
        im.alpha_composite(lay)
        bk = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(bk)
        for _ in range(18):
            cx, cy, r = rng.random() * BW, rng.random() * BH, rng.uniform(30, 110)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(31, 163, 91, int(rng.uniform(8, 22))))
        im.alpha_composite(bk.filter(ImageFilter.GaussianBlur(20)))
        im = im.filter(ImageFilter.GaussianBlur(3.2))
    else:
        base = np.zeros((BH, BW, 3), np.float32) + BONE
        g = np.exp(-(((xx - BW * 0.5) / (BW * 0.6)) ** 2 + ((yy - BH * 0.35) / (BH * 0.45)) ** 2))
        base = base * (0.93 + 0.07 * g[..., None]) + g[..., None] * np.array([4, 6, 4])
        im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for x in range(0, BW, 90): d.line([(x, 0), (x, BH)], fill=(17, 17, 17, 14), width=2)
        for y in range(0, BH, 90): d.line([(0, y), (BW, y)], fill=(17, 17, 17, 14), width=2)
        im.alpha_composite(lay)
        im = im.filter(ImageFilter.GaussianBlur(2.2))
    return np.asarray(im.convert("RGB")).astype(np.float32)

def make_fg():
    FW, FH = W + 400, H + 400
    rng = np.random.default_rng(9)
    im = Image.new("RGBA", (FW, FH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(26):
        cx, cy, r = rng.random() * FW, rng.random() * FH, rng.uniform(14, 60)
        col = (60, 220, 130) if rng.random() < 0.7 else (230, 255, 240)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (int(rng.uniform(40, 90)),))
    im = im.filter(ImageFilter.GaussianBlur(14))
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., :3] * a[..., 3:4] * 255.0

def make_static():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    vig = np.clip(1.0 - 0.62 * np.clip(r - 0.45, 0, 1.2) ** 1.6, 0.25, 1.0)
    # haz de luz diagonal desde arriba-derecha
    u = (xx * 0.55 + yy * 0.83); v = (xx * 0.83 - yy * 0.55)
    beam = np.exp(-((v - 520) / 150) ** 2) * np.clip(1.2 - yy / H, 0, 1)
    beam2 = np.exp(-((v - 760) / 60) ** 2) * np.clip(1.0 - yy / H, 0, 1) * 0.6
    rng = np.random.default_rng(5)
    grains = [(rng.standard_normal((H // 2, W // 2)).astype(np.float32)) for _ in range(6)]
    grains = [np.asarray(Image.fromarray(g).resize((W, H), Image.NEAREST)) for g in grains]
    return vig[..., None], (beam + beam2).astype(np.float32), grains

def leak_mask(t):
    sw, sh = 54, 96
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    m = np.zeros((sh, sw), np.float32)
    for k, (ax, ay, sp, r) in enumerate([(0.9, 0.1, 0.23, 18), (0.05, 0.75, 0.17, 22), (0.6, 0.95, 0.31, 14)]):
        cx = sw * (ax + 0.15 * math.sin(t * sp * 2 + k)); cy = sh * (ay + 0.1 * math.cos(t * sp * 1.6 + k * 2))
        m += np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 1.4)) ** 2)) * (0.6 + 0.4 * math.sin(t * 1.3 + k * 1.7))
    im = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.asarray(im).astype(np.float32)[..., None] / 255.0

def scene_at(t):
    for s in SCENES:
        if s[0] <= t < s[1]: return s
    return SCENES[-1]

def draw_progress(img, t):
    p = clamp(t / DUR)
    bar = Image.new("RGBA", (W, 40), (0, 0, 0, 0)); d = ImageDraw.Draw(bar)
    d.rectangle([0, 0, W, 12], fill=(0, 0, 0, 110))
    d.rectangle([0, 0, int(W * p), 12], fill=GREEN + (255,))
    g = bar.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(g); img.alpha_composite(bar)

def draw_transitions(img, t):
    for tb, kind in TRANS.items():
        dt = t - tb
        if kind == "wipe" and -0.22 <= dt <= 0.22:
            p = (dt + 0.22) / 0.44
            cx = -1500 + p * (W + 3000)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            sk = 420
            d.polygon([(cx - 900, 0), (cx + 900, 0), (cx + 900 - sk, H), (cx - 900 - sk, H)], fill=GREEN + (255,))
            d.polygon([(cx + 900, 0), (cx + 960, 0), (cx + 960 - sk, H), (cx + 900 - sk, H)], fill=(14, 15, 14, 255))
            d.polygon([(cx - 960, 0), (cx - 900, 0), (cx - 900 - sk, H), (cx - 960 - sk, H)], fill=(230, 255, 240, 255))
            img.alpha_composite(lay)

def flash_amount(t):
    a = 0.0
    for tb, kind in TRANS.items():
        dt = t - tb
        if kind == "flash" and -0.04 <= dt <= 0.3: a = max(a, (1 - dt / 0.3) if dt > 0 else 0.8)
    for tf in FREEZES:
        dt = t - tf
        if 0 <= dt <= 0.18: a = max(a, 0.55 * (1 - dt / 0.18))
    return a

def draw_stamps(img, t):
    for (t0, s, col, y, rot) in STAMPS:
        sc = scene_at(t0)
        if t0 <= t < sc[1]:
            p = prog(t, t0, 0.13)
            el = stamp_el(s, col); fit = min(1.0, 900 / el.width)
            put(img, el, W / 2, y, clamp(p * 2), (1.9 - 0.9 * eo(p)) * fit, rot)

class Renderer:
    def __init__(self):
        self.bg = {"dark": make_bg("dark"), "light": make_bg("light")}
        self.fg = make_fg()
        self.vig, self.beam, self.grains = make_static()

    def frame(self, i):
        t = i / FPS
        s0, s1, theme, fn = scene_at(t)
        # freeze: el tiempo de la escena se detiene 0.45 s
        tm = t; frz = 0.0
        for tf in FREEZES:
            if tf <= t < tf + 0.45: tm = tf + 0.001; frz = 1 - (t - tf) / 0.45
        u = (tm - s0) / max(0.1, (s1 - s0))
        zoom = 1.0 + 0.055 * eio(clamp(u)) + 0.07 * frz ** 2
        dx = 22 * math.sin(t * 0.45 + s0) ; dy = 16 * math.cos(t * 0.37 + s0 * 0.7)
        if frz > 0: dx += 14 * frz * math.sin(t * 90); dy += 10 * frz * math.cos(t * 77)
        # capa 1: fondo (lento)
        bg = self.bg[theme]
        ox = int(100 + dx * 0.4 + 60 * (u - 0.5)); oy = int(130 + dy * 0.4 - 50 * (u - 0.5))
        frame = bg[oy:oy + H, ox:ox + W].copy()
        # capa 2: gráficos (cámara)
        mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        FUNCS[fn](mid, tm)
        cx, cy = W / 2, H / 2
        mid = mid.transform((W, H), Image.AFFINE, (1 / zoom, 0, cx - (cx + dx) / zoom, 0, 1 / zoom, cy - (cy + dy) / zoom), Image.BICUBIC)
        m = np.asarray(mid).astype(np.float32); a = m[..., 3:4] / 255.0
        frame = frame * (1 - a) + m[..., :3] * a
        # capa 3: bokeh delantero (rápido, desenfocado)
        fx = int(200 + dx * 2.2 + 140 * (u - 0.5)); fy = int(200 + dy * 2.2 + t * 6) % 200 + 100
        k = 0.3 if theme == "dark" else 0.14
        frame += self.fg[fy:fy + H, fx:fx + W] * k
        # haz de luz y light leaks verdes
        bi = (0.075 + 0.025 * math.sin(t * 0.9)) * (1 if theme == "dark" else 0.15)
        frame += self.beam[..., None] * np.array([150, 255, 190], np.float32) * bi
        lk = leak_mask(t) * (0.15 if theme == "dark" else 0.05)
        frame += lk * np.array([40, 200, 110], np.float32)
        # viñeta
        frame *= self.vig if theme == "dark" else (0.55 + 0.45 * self.vig)
        if frz > 0:
            g = frame.mean(axis=2, keepdims=True); frame = frame * (1 - 0.6 * frz) + g * 0.6 * frz
        fl = flash_amount(t)
        if fl > 0: frame = frame * (1 - fl) + 255 * fl
        frame += self.grains[i % 6][..., None] * (9 if theme == "dark" else 6)
        out = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
        draw_stamps(out, t)
        draw_transitions(out, t)
        draw_progress(out, t)
        draw_subs(out, t)
        out.alpha_composite(LOGO_SMALL, (44, H - 118 - 70))
        return out.convert("RGB")

def render_range(f0, f1, path):
    R = Renderer()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(f0, f1):
        p.stdin.write(R.frame(i).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "still":
        R = Renderer()
        for ts in sys.argv[3:]:
            R.frame(int(float(ts) * FPS)).save(os.path.join(sys.argv[2], f"still_{ts}.png"))
    elif len(sys.argv) == 4:
        render_range(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
    else:
        print(NFRAMES, [[w["w"] for w in c] for c in chunks])
