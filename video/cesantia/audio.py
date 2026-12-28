"""Mezcla: voz (solo volumen) + música y efectos sintetizados aquí mismo con numpy."""
import numpy as np, scipy.io.wavfile as wf, pyloudnorm as pl
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.ndimage import minimum_filter1d, maximum_filter1d
from timing import *
SR = 48000; N = int(round(T["total"] * SR)); rng = np.random.default_rng(7)
def gaussian_filter1d(x, s, truncate=3):               # versión FFT, rápida con sigmas grandes
    r = int(s * truncate); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    return np.maximum(fftconvolve(np.pad(x, r, mode="edge"), k, "same")[r:-r], 0)
db = lambda x: 10 ** (x / 20)
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
def tt(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def st(x): return np.stack([x, x], 1) if x.ndim == 1 else x
METER = pl.Meter(SR)

# ---------- VOZ: solo cortes en silencio y automatización de volumen ----------
sr, v = wf.read(f"{WORK}/voz.wav"); assert sr == SR
v = v / 32768.; v = v[:int(VOICE_END * SR)]; parts, p0 = [], 0
for p, g in GAPS:
    parts += [v[p0:int(p * SR)], np.zeros(int(g * SR))]; p0 = int(p * SR)
v = np.concatenate(parts + [v[p0:]])
fo = int(.08 * SR); v[-fo:] *= np.linspace(1, 0, fo)
v = np.pad(v, (0, max(0, N - len(v))))[:N]
def level(v):
    env = np.sqrt(gaussian_filter1d(v ** 2, .22 * SR, truncate=3) + 1e-9)
    act = env > db(-38); ref = np.exp(np.mean(np.log(env[act])))
    g = np.clip((ref / np.maximum(env, db(-34))) ** .38, db(-2.5), db(3.5))   # sube frases flojas, baja las fuertes
    return v * gaussian_filter1d(g, .12 * SR, truncate=3)
def ride_peaks(v, ceil):
    need = np.minimum(1, ceil / np.maximum(np.abs(v), 1e-9)); w = int(.012 * SR)
    g = gaussian_filter1d(minimum_filter1d(need, 2 * w + 1), w / 3.2, truncate=3)
    return v * np.minimum(g, 1), g
v = level(v)
G = 1
for _ in range(4):
    v = v * db(-14 - METER.integrated_loudness(st(v))); v, g = ride_peaks(v, db(-2.2)); G = G * g
g = G
print("voz LUFS %.2f  pico %.2f  baja máx. en picos %.1f dB" % (METER.integrated_loudness(st(v)), 20*np.log10(abs(v).max()), 20*np.log10(g.min())))

# ---------- MÚSICA ----------
ir_t = tt(2.6); IR = np.stack([rng.standard_normal(len(ir_t)) for _ in "LR"], 1) * np.exp(-ir_t * 2.6)[:, None]
IR = filt(filt(IR, 5200, "low"), 180, "high"); IR /= np.sqrt((IR ** 2).sum(0))
def rev(x, wet): return x + wet * fftconvolve(x, IR, axes=0)[:len(x)]
def put(bus, x, t, g=1.):
    i = int(t * SR); x = st(x)
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(bus) - i)
    if n > 0: bus[i:i + n] += g * x[:n]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
BEAT = 60 / 88; BAR = 4 * BEAT
CHORDS = [(38, [62, 65, 69]), (34, [62, 65, 70]), (41, [60, 65, 69]), (36, [60, 64, 67]),
          (38, [62, 65, 69]), (43, [62, 67, 70]), (34, [62, 65, 70]), (33, [61, 64, 69])]
pad, keys, bass, perc = [np.zeros((N, 2)) for _ in range(4)]
def saw(f, d, det):
    t = tt(d); return sum(np.sin(2*np.pi*f*(1+det)*k*t + k) / k ** 1.5 for k in range(1, 9))
def pianoish(m, d=2.2, vel=1.):
    t = tt(d); f = hz(m)
    x = sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(1.6+.9*k)) for k, a in ((1,1),(2,.42),(3,.18),(4,.09),(5,.04)))
    return x * np.minimum(1, t / .006) * vel
t0 = T["cogelo"] + .10; nb = int((T["total"] - t0) / BAR) + 1
def inten(t):
    if t < T["s2"]: return .35
    if t < T["s4"]: return .6
    if t < T["s5"]: return .8
    if t < T["s6"]: return 1.
    if t < T["s7"]: return .7
    return .6
put(pad, np.stack([saw(hz(50), t0, d) for d in (-.002, .002)], 1) * np.linspace(.3, 1, int(t0*SR))[:, None], 0, .5)
for b in range(nb):
    tb = t0 + b * BAR; root, ch = CHORDS[b % 8]
    if tb > T["s8"] - BAR / 2: root, ch = [(34, [62,65,70]), (41, [60,65,69]), (38, [62,65,69]), (38, [62,66,69])][min(3, int(round((tb - T["s8"]) / BAR)))] if tb >= T["s8"] - BAR/2 else (root, ch)
    I = inten(tb); d = BAR + 1.0
    env = np.minimum(1, tt(d) / .7) * np.minimum(1, (d - tt(d)) / 1.0)
    for m in [root + 12] + ch:
        put(pad, np.stack([saw(hz(m), d, x) for x in (-.0025, .0025)], 1) * env[:, None], tb, .16)
    arp = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[2], ch[0] + 12]
    if tb < T["end"]:
        for i, m in enumerate(arp):
            if I < .5 and i % 2: continue
            x = st(pianoish(m, 2.2, .75 + .25 * (i % 4 == 0))) * np.array([1 - .25*(i%2), .75 + .25*(i%2)])
            put(keys, x, tb + i * BEAT / 2 + rng.normal(0, .004), .42 * (.5 + .5 * I))
        for i in range(8):
            t = tt(.42); f = hz(root); x = (np.sin(2*np.pi*f*t) + .35*np.sin(4*np.pi*f*t)) * np.exp(-t*5) * np.minimum(1, t/.008)
            if I >= .6 and tb + i*BEAT/2 < T["s8"]: put(bass, x, tb + i * BEAT / 2, .55 * I * (1 if i in (0, 3, 6) else .45))
        for i in range(8):
            if T["s2"] < tb and tb + i*BEAT/2 < T["s8"]:
                n = filt(noise(.06), 6500, "high") * np.exp(-tt(.06) * 70); put(perc, n, tb + i*BEAT/2, (.05 if i % 2 else .02) * I)
        for q in (0, 2.5):
            if I >= .8:
                t = tt(.35); put(perc, np.sin(2*np.pi*(48*t + 26*(1-np.exp(-t*30))/30)) * np.exp(-t*9), tb + q*BEAT, .55)
mus = rev(filt(pad, 1500, "low"), .5) * .9 + rev(filt(keys, 4200, "low"), .45) + bass + rev(perc, .12)
mus = filt(mus, 38, "high"); n = np.arange(N) / SR
hole = 1 - .85 * np.exp(-((n - (T["cogelo"] - .12)) / .10) ** 2)              # respiro antes del golpe
mus *= (hole * np.minimum(1, n / .25) * np.clip((T["total"] - .05 - n) / 1.8, 0, 1) ** 1.2)[:, None]

# ---------- EFECTOS ----------
def thud(f=44, d=1.0, click=.25):
    t = tt(d); ph = 2*np.pi*(f*t + 75*(1-np.exp(-t*28))/28)
    x = np.tanh(1.8*np.sin(ph)*np.exp(-t*5)); x[:int(.03*SR)] += click*noise(.03)*np.exp(-tt(.03)*150)
    x += .5*filt(noise(d), 260, "low")*np.exp(-t*9); return x
def whoosh(d=.5, up=True):
    t = tt(d); n = noise(d); lo, hi = filt(n, 700, "low"), filt(n, [900, 4200], "band"); m = t / d if up else 1 - t / d
    return (lo*(1-m) + 1.3*hi*m) * np.sin(np.pi*np.clip(t/d,0,1)) ** 1.6
def paper(d=.35):
    t = tt(d); x = filt(noise(d), [1800, 9000], "band"); am = np.repeat(rng.random(int(d*90)+2), SR//90)[:len(t)]
    return x * (.25 + am ** 2) * np.sin(np.pi*t/d) ** .7
def tick(f=1900): t = tt(.05); return (np.sin(2*np.pi*f*t) + .4*filt(noise(.05), 3000, "high")) * np.exp(-t*130)
def block(k): t = tt(.16); f = 300*2**(min(k,14)/16); return (np.sin(2*np.pi*f*t) + .3*np.sin(2*np.pi*2.7*f*t)) * np.exp(-t*32)
def shimmer(d=1.8): t = tt(d); return sum(np.sin(2*np.pi*f*t)*np.exp(-t*(2+i*.6)) for i, f in enumerate((1174.7,1760,2349.3,3520))) * np.minimum(1, t/.02)
def metal(d=.9): t = tt(d); return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f, k in ((412,7),(1033,9),(1710,12),(2590,16))) * .5 + thud(50, d, .4)
def stone(d=.7): t = tt(d); am = np.repeat(rng.random(int(d*30)+2), SR//30)[:len(t)]; return filt(noise(d), [60, 700], "band") * (.3+am) * np.sin(np.pi*t/d) ** .6 * 3
def scratch(d=.16): t = tt(d); return filt(noise(d), [2500, 7000], "band") * np.sin(np.pi*t/d) ** 2
SFX = []
def S(x, t, rel=0.): SFX.append((x, t, rel))      # rel: dB respecto al nivel de efectos (-18 dB bajo la voz)
for i in range(8): S(scratch(), .28 + i*.17, -5)
S(thud(40, 1.3, .5), T["cogelo"]); S(shimmer(), T["cogelo"] + .42, -6)
S(whoosh(.5), T["s2"] - .15, -3); S(paper(.4), T["s2"] + .30, -2); S(thud(62, .35, .2), T["s2"] + .55, -5)
S(whoosh(.3), T["perimio"] - .28, -5); S(thud(48, .9, 1.), T["perimio"]); S(paper(.2), T["perimio"] + .30, -6)
S(whoosh(.35), T["tocaba"] - .1, -5)
S(whoosh(.5), T["s3"] - .15, -3); S(paper(.45), T["s3"] + .1, -2); S(paper(.25), T["art80"] - .1, -6)
for k, c in (("b21", 21), ("b23", 23)):
    for i in range(c): S(tick(1500 + 30*i), T[k] - .1 + 1.0 * (1 - (1 - i/c) ** .5), -11)
    S(thud(60, .4, .1), T[k] + .92, -5)
S(whoosh(.5), T["s4"] - .15, -3)
from blocks import BLOCK_T
for k, tb in enumerate(BLOCK_T): S(block(k), tb, -7)
S(whoosh(.35, False), T["tope"] - .36, -5); S(metal(), T["tope"]); S(paper(.25), T["seis"] - .1, -6)
S(whoosh(.5), T["vuelve"] - .15, -3); S(paper(.3), T["folder2"] - .15, -3); S(thud(56, .5, .3), T["folder2"] + .12, -3)
S(whoosh(.6), T["s5"] - .15, -3); S(whoosh(.7), T["otra"] - .2, -6)
for k in ("w1", "w2"): S(stone(.55), T[k] - .5, -4); S(thud(38, 1.3, .6), T[k])
S(whoosh(.5), T["s6"] - .15, -3); S(whoosh(.35), T["muchacho"] - .1, -6)
from blocks import ROW_T
for k, tb in enumerate(ROW_T): S(block(k), tb, -10)
S(metal(.6), T["menos"] + .05, -3)
S(whoosh(.5), T["s7"] - .15, -3); S(block(3), T["modern"], -6); S(block(3), T["quitarle"], -6)
S(whoosh(.6), T["s8"] - .15, -3); S(shimmer(2.2), T["donde"], -4); S(whoosh(.6), T["end"] - .1, -5); S(shimmer(2.4), T["end"] + 1.25, -6)
def mom(x):                                       # sonoridad momentánea máxima (400 ms, ponderación K)
    x = np.pad(st(x), ((int(.4*SR), int(.4*SR)), (0, 0))); y = x.copy()
    for f in METER._filters.values(): y = np.stack([f.apply_filter(y[:, c]) for c in (0, 1)], 1)
    c = np.cumsum((y ** 2).sum(1)); w = int(.4*SR); return -.691 + 10*np.log10((c[w:] - c[:-w]).max() / w + 1e-12)
fx = np.zeros((N, 2))
for x, t, rel in SFX: put(fx, st(x) * db(-32 + rel - mom(x)), t)
fx = rev(fx, .16)

# ---------- DUCKING + SUMA ----------
env = np.sqrt(gaussian_filter1d(v ** 2, .06 * SR, truncate=3)); sp = np.clip((20*np.log10(env + 1e-9) + 42) / 14, 0, 1)
sp = gaussian_filter1d(maximum_filter1d(sp, int(.30 * SR)), .07 * SR, truncate=3)
mus *= db(-30 - METER.integrated_loudness(mus[:int(T["end"]*SR)]))            # -16 dB respecto a la voz
mus_d = mus * db(-7 * sp)[:, None]; fx_d = fx * db(-2.5 * sp)[:, None]        # y 7 dB más abajo cuando habla
v2 = st(v); mix = v2 + mus_d + fx_d
pk = np.abs(mix).max(); print("pico mezcla %.2f dBFS" % (20*np.log10(pk)))
assert pk < db(-1.0)
L = METER.integrated_loudness
print("voz %.1f | música (sola) %.1f | música con ducking %.1f | efectos mom. máx %.1f | mezcla %.1f LUFS" % (L(v2), L(mus), L(mus_d[:int(T["end"]*SR)]), mom(fx), L(mix)))
for nme, x in (("mix", mix), ("voz_final", v2), ("musica", mus_d), ("fx", fx_d)):
    wf.write(f"{WORK}/{nme}.wav", SR, x.astype(np.float32))
