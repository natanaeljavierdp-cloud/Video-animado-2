"""Render cuadro a cuadro: escenas + transiciones + freeze + polvo/haces/viñeta/grano + subtítulos."""
import sys, json, math, subprocess, unicodedata, numpy as np
from gfx import *
from art import make_soft_dot
import scenes as S

W = sys.argv[1]
MAIN = 62.0
NFR = int(MAIN * FPS)

SCRIPT = ("¿Jesús maldijo una higuera por no tener higos… cuando ni siquiera era tiempo de higos? Parece injusto, pero hay un detalle clave. "
          "Jesús va camino a Jerusalén, tiene hambre y ve de lejos una higuera llena de hojas. Se acerca y no encuentra nada. "
          "Y Marcos dice: porque no era tiempo de higos. "
          "Aquí está la clave. En esa época del año, cuando una higuera ya tenía hojas, solía tener también unos frutitos tempranos que la gente comía. "
          "Si había hojas y no había ni uno, esa higuera no iba a dar fruto. "
          "Y fíjate qué hace Jesús justo después: entra al templo y echa a los que lo habían convertido en un mercado. "
          "La higuera era una lección: mucha apariencia por fuera, pero sin fruto por dentro. "
          "Al día siguiente, los discípulos la ven seca desde la raíz. "
          "¿Y tú, crees que hoy hay mucha religión de hojas y poco fruto? Cuéntamelo en los comentarios. "
          "Sígueme en Versículo y Contexto. Porque un versículo sin contexto... es solo media historia.")

def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return "".join(c for c in w if c.isalnum() and unicodedata.category(c) != "Mn")

toks = SCRIPT.split()
words = json.load(open(f"{W}/words.json"))
assert len(toks) == len(words), (len(toks), len(words))
for a, b in zip(toks, words): assert norm(a) == norm(b[0]), (a, b)
GOLDW = {"higuera", "templo", "fruto", "raiz", "marcos", "frutitos", "tempranos"}
gold = [norm(x) in GOLDW for x in toks]
for i in range(len(toks) - 2):
    if [norm(x) for x in toks[i:i + 3]] == ["tiempo", "de", "higos"]: gold[i] = gold[i + 1] = gold[i + 2] = True

# ---- bloques de subtítulos ----
chunks, cur = [], []
for i, tk in enumerate(toks):
    cur.append(i)
    txt = " ".join(toks[j] for j in cur)
    nxt = toks[i + 1] if i + 1 < len(toks) else ""
    if tk[-1] in ".,?:…!" or len(cur) >= 4 or len(txt + " " + nxt) > 27 or not nxt:
        chunks.append(cur); cur = []
CH = []
for k, c in enumerate(chunks):
    t0 = words[c[0]][1] - 0.06; end = words[c[-1]][2]
    t1 = (words[chunks[k + 1][0]][1] - 0.06) if k + 1 < len(chunks) else end + 0.6
    if t1 - end > 0.9: t1 = end + 0.6
    CH.append((t0, t1, c))

def sub_layout(c, big):
    f = font("black", 100 if big else 84); sp = f.getlength(" ") * 1.7; maxw = 960
    lines, line, lw = [], [], 0
    for i in c:
        w = f.getlength(toks[i])
        if line and lw + sp + w > maxw: lines.append((line, lw)); line, lw = [], 0
        lw = lw + (sp if line else 0) + w; line.append((i, w))
    lines.append((line, lw))
    return f, sp, lines

_sc = {}
def draw_subs(dst, t):
    for (t0, t1, c) in CH:
        if t0 <= t < t1: break
    else: return
    big = t0 >= 50.3
    key = (c[0], big)
    if key not in _sc:
        f, sp, lines = sub_layout(c, big); lh = f.size * 1.16
        bw = max(l[1] for l in lines) + 80; bh = len(lines) * lh + 46
        pen = Pen(bw + 40, bh + 40, 2)
        pen.rect(20, 20, bw + 20, bh + 20, fill=(250, 247, 240, 246), r=34)
        pen.rect(20, 20, bw + 20, bh + 20, outline=GOLD_P + (255,), width=2, r=34)
        sh = Image.new("RGBA", (int(bw + 120), int(bh + 120)), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([60, 66, bw + 60, bh + 66], 34, fill=(14, 26, 43, 50))
        sh = sh.filter(ImageFilter.GaussianBlur(16)).convert("RGBa")
        spr = {i: text_sprite(toks[i], f, GOLD if gold[i] else NAVY, pad=14) for l in lines for i, _ in l[0]}
        _sc[key] = (f, sp, lines, lh, bw, bh, pen.done(), sh, spr)
    f, sp, lines, lh, bw, bh, bg, sh, spr = _sc[key]
    top = 250
    fa = min(1, (t - t0) / 0.1, (t1 - t) / 0.1)
    draw_sprite(dst, sh, sh.width / 2, 60, 540, top - 20, 1, 0, fa)
    draw_sprite(dst, bg, bg.width / 2, 20, 540, top - 20, 1, 0, fa)
    y = top + 23 + lh / 2 - 6
    for (line, lw) in lines:
        x = 540 - lw / 2
        for i, w in line:
            ws, we = words[i][1], words[i][2]
            a = 1.0 if t >= ws - 0.02 else 0.36
            sc = 1 + 0.06 * max(0, 1 - (t - ws) / 0.2) if t >= ws else 1
            s_ = spr[i]
            asc = f.getbbox(toks[i])[1]
            draw_sprite(dst, s_, s_.width / 2, s_.height / 2, x + w / 2, y, sc, 0, a * fa)
            x += w + sp
        y += lh

# ---- efectos globales ----
yy, xx = np.mgrid[:FH, :FW].astype(np.float32)
d = np.sqrt(((xx - 540) / 540) ** 2 + ((yy - 960) / 960) ** 2)
VIG = (1 - 0.30 * np.clip((d - 0.55) / 0.85, 0, 1) ** 1.6)[..., None].astype(np.float32)
def make_rays():
    n = np.zeros((FH, FW), np.float32)
    ang = np.arctan2(yy + 300, xx + 200); dd = np.sqrt((xx + 200) ** 2 + (yy + 300) ** 2)
    n = (np.cos(ang * 22) * 0.5 + 0.5) ** 8 * np.exp(-dd / 1500)
    out = np.zeros((FH, FW, 4), np.uint8); out[..., 0] = 255; out[..., 1] = 236; out[..., 2] = 190
    out[..., 3] = (n * 95).astype(np.uint8)
    return Image.fromarray(out, "RGBA")
RAYS = make_rays()
rng = np.random.default_rng(5)
DUST = [(rng.uniform(0, FW), rng.uniform(0, FH + 80), rng.uniform(12, 40), rng.uniform(0, 6.3), int(rng.integers(0, 4))) for _ in range(55)]
DOTS = [make_soft_dot(r) for r in (1.6, 2.3, 3.2, 4.4)]

def scene_at(t, idx):
    t0, t1, fn = S.SCENES[idx]
    im = Image.new("RGBA", (FW, FH), CREAM + (255,))
    if idx == 5: S.s_key(im, t, False)
    elif idx == 6: S.s_key(im, t, True)
    else: fn(im, t)
    return im

def scene_frame(t):
    idx = max(i for i, s in enumerate(S.SCENES) if s[0] <= t)
    # ¿transición?
    for b, kind in S.TRANS.items():
        dur = 0.6 if kind == "page" else 0.5
        if b - dur / 2 <= t < b + dur / 2:
            ia = max(i for i, s in enumerate(S.SCENES) if s[0] < b); ib = ia + 1
            p = (t - (b - dur / 2)) / dur
            A = scene_at(t, ia); B = scene_at(t, ib)
            if kind == "fade": return Image.blend(A, B, ease(p))
            a = np.asarray(A.convert("RGB")).astype(np.float32); bb = np.asarray(B.convert("RGB")).astype(np.float32)
            pe = ease(p); edge = FW * (1.25 - 1.6 * pe) + (yy - 960) * 0.22
            dd = xx - edge
            out = np.where((dd > 0)[..., None], bb * (1 - 0.32 * np.clip(1 - dd / 70, 0, 1))[..., None], a)
            strip = (dd <= 0) & (dd > -110 * (1 - abs(pe - 0.5)))
            back = np.array([236, 228, 208], np.float32) * (0.92 + 0.08 * np.clip(-dd / 110, 0, 1))[..., None]
            out = np.where(strip[..., None], back, out)
            out = np.where((strip & (dd > -3))[..., None], np.array(GOLD, np.float32), out)
            return Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert("RGBA")
    return scene_at(t, idx)

def frame(n):
    t = n / FPS
    im = scene_frame(t)
    arr = None
    for fs, bt, fe in S.FREEZES:
        if fs <= t < fe:
            arr = np.asarray(im.convert("RGB")).astype(np.float32)
            g = arr.mean(2, keepdims=True); arr = arr * 0.72 + g * 0.28
            arr = arr * 0.97 + np.array([14, 26, 43], np.float32) * 0.03
            if t >= bt:
                k = math.exp(-(t - bt) / 0.13)
                arr = arr * (1 - 0.45 * k) + 255 * 0.45 * k
                sh = int(round(8 * math.exp(-(t - bt) / 0.09) * math.sin((t - bt) * 95)))
                if sh: arr = np.roll(arr, (sh, -sh // 2), (0, 1))
            im = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    ra = 0.55 + 0.25 * math.sin(t * 0.9)
    r, g, b, a = RAYS.split(); im.alpha_composite(Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * ra)))))
    for (x0, y0, sp, ph, s) in DUST:
        y = (y0 - sp * t) % (FH + 80) - 40; x = x0 + 18 * math.sin(t * 0.5 + ph)
        al = 0.35 + 0.35 * math.sin(t * 1.3 + ph * 2)
        dt = DOTS[s]; r_, g_, b_, a_ = dt.split()
        im.alpha_composite(Image.merge("RGBA", (r_, g_, b_, a_.point(lambda v: int(v * al)))), (int(x), int(y)))
    arr = np.asarray(im.convert("RGB")).astype(np.float32) * VIG
    gr = np.random.default_rng(n).normal(0, 3.2, (FH // 2, FW // 2)).astype(np.float32)
    gr = np.repeat(np.repeat(gr, 2, 0), 2, 1)
    arr += gr[..., None]
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    draw_subs(im, t)
    return im.convert("RGB")

if __name__ == "__main__":
    mode = sys.argv[2]
    if mode == "still":
        for ts in sys.argv[3:]:
            frame(int(round(float(ts) * FPS))).save(f"{W}/still_{float(ts):05.2f}.png")
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4]); out = sys.argv[5]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for n in range(a, b):
            p.stdin.write(frame(n).tobytes())
            if (n - a) % 60 == 0: print(f"[{a}-{b}] {n}", flush=True)
        p.stdin.close(); p.wait()
