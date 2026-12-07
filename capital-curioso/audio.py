"""Capital Curioso - musica de suspenso + efectos, sintetizados (10 s, 48 kHz estereo)."""
import sys, numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000; DUR = 10.0; N = int(SR * DUR)
rng = np.random.default_rng(11)
t = np.arange(N) / SR

def env(n, a, d, curve=4):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    nd = n - na; e[na:] = np.exp(-curve * np.linspace(0, 1, nd)) if nd > 0 else 1
    return e

def place(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR); x = x[: max(0, N - i)]
    l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    buf[i:i + len(x), 0] += x * gain * l * 1.414; buf[i:i + len(x), 1] += x * gain * r * 1.414

def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'high', fs=SR, output='sos'), x)

mus = np.zeros((N, 2)); sfx = np.zeros((N, 2))

# ---------------- musica: drone en Re menor, pulso grave, tic de reloj
def saw(f, ph=0): return 2 * ((t * f + ph) % 1) - 1
pad = np.zeros(N)
for f, g in ((36.71, .5), (73.42, .35), (110.0, .22), (87.31, .18), (146.83, .10)):
    for det in (-0.25, 0.25):
        pad += g * saw(f * (1 + det / 100), rng.random())
pad = lp(pad, 420, 2) * (1 - t / DUR * 0.3) + lp(pad, 900, 2) * (t / DUR * 0.3)
pad *= np.clip(t / 1.2, 0, 1) * (0.55 + 0.25 * np.sin(2 * np.pi * 0.25 * t)) * (0.8 + 0.5 * (t > 6))
mus[:, 0] += pad * 0.22; mus[:, 1] += np.roll(pad, 300) * 0.22
# pulso tipo latido 100 bpm
beat = 60 / 100
for k in range(int(DUR / beat) + 1):
    for off, g in ((0, 1.0), (0.18, 0.6)):
        at = k * beat + off
        if at > DUR - 0.2: continue
        n = int(0.35 * SR); tt = np.arange(n) / SR
        x = np.sin(2 * np.pi * (55 - 20 * tt) * tt) * env(n, 0.004, 0.35, 9)
        place(mus, x, at, 0.38 * g * (0.6 if at < 3 else 1.0))
# tic de reloj en corcheas
for k in range(int(DUR / (beat / 2))):
    at = k * beat / 2 + 0.02
    n = int(0.03 * SR); x = hp(rng.normal(0, 1, n), 4000) * env(n, 0.001, 0.03, 12)
    place(mus, x, at, 0.05 * (1.6 if k % 2 == 0 else 1), pan=0.3 if k % 2 else -0.3)
# cuerda tensa aguda creciente
n = N; s = np.sin(2 * np.pi * 587.33 * t + 0.8 * np.sin(2 * np.pi * 5.5 * t)) * 0.4 + np.sin(2 * np.pi * 880 * t) * 0.15
s *= np.clip((t - 4.5) / 4, 0, 1) ** 1.5 * 0.08
mus[:, 0] += s; mus[:, 1] += s
mus[int(9.4 * SR):] *= np.linspace(1, 0.15, N - int(9.4 * SR))[:, None]

# ---------------- efectos
def whoosh(dur, f0, f1, g=1.0):
    n = int(dur * SR); x = rng.normal(0, 1, n); out = np.zeros(n)
    blk = 512; fc = np.geomspace(f0, f1, n // blk + 1); zi = None
    for i in range(0, n, blk):
        c = fc[i // blk]
        sos = signal.butter(2, [c * 0.6, min(c * 1.6, SR / 2 - 100)], 'band', fs=SR, output='sos')
        if zi is None: zi = np.zeros((sos.shape[0], 2))
        out[i:i + blk], zi = signal.sosfilt(sos, x[i:i + blk], zi=zi)
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return out * e * g

def boom(dur=1.6, g=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 30 + 90 * np.exp(-tt * 14)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.6)
    x = np.tanh(x * 2.2) * 0.8
    x += lp(rng.normal(0, 1, n), 900) * np.exp(-tt * 30) * 0.8
    return x * g

def beep(f=1320, dur=0.16):
    n = int(dur * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * env(n, 0.003, dur, 6)

def click(g=1, f=2500):
    n = int(0.05 * SR); return bp(rng.normal(0, 1, n), f * .6, f * 1.4) * env(n, 0.001, 0.05, 14) * g

def glitch(dur=0.35):
    n = int(dur * SR); x = rng.normal(0, 1, n)
    seg = int(SR * 0.025)
    for i in range(0, n, seg):
        if rng.random() < 0.45: x[i:i + seg] = 0
        else:
            q = rng.choice([4, 8, 16]); x[i:i + seg] = np.round(x[i:i + seg] * q / 3) / q * 3
            x[i:i + seg] += np.sign(np.sin(2 * np.pi * rng.uniform(200, 1800) * np.arange(len(x[i:i + seg])) / SR))
    return bp(x, 300, 7000) * 0.5

place(sfx, whoosh(1.55, 120, 4500, 1.4), 0.0)             # vuelo inicial
place(sfx, boom(1.2, 0.35), 1.45)                          # llegada a Norteamerica
place(sfx, click(0.9, 1800), 1.32); place(sfx, beep(990, 0.1), 1.34, 0.18)   # pin EE. UU.
place(sfx, whoosh(0.8, 300, 3000, 0.9), 3.0, pan=-0.2)     # Mexico se pinta
place(sfx, boom(1.0, 0.45), 3.08)
place(sfx, click(0.8, 1800), 3.58); place(sfx, beep(990, 0.1), 3.6, 0.15)
place(sfx, whoosh(0.95, 600, 5000, 0.6), 3.85, pan=0.25)   # ruta / cometa
place(sfx, beep(1320), 4.72, 0.42, pan=0.1)                # beep CDMX
place(sfx, beep(1320), 5.12, 0.42, pan=-0.25)              # beep Guadalajara
place(sfx, beep(1760, 0.08), 5.3, 0.15)
place(sfx, glitch(0.35), 6.0, 0.7)                          # glitch tarjeta
place(sfx, whoosh(0.45, 200, 2000, 0.6), 6.0)
tc = 6.35                                                   # tics del contador
while tc < 7.55:
    p = (tc - 6.35) / 1.25
    place(sfx, click(0.55, 3200), tc, 0.5, pan=0.15); tc += 0.035 + 0.09 * p ** 2
place(sfx, boom(1.8, 1.25), 7.6)                            # golpe grave
place(sfx, glitch(0.08), 7.6, 0.4)
place(sfx, whoosh(0.75, 400, 4000, 0.8), 7.85, pan=0.3)     # recorte girando
n = int(0.12 * SR); place(sfx, lp(rng.normal(0, 1, n), 2500) * env(n, 0.002, 0.12, 10), 8.55, 0.5)  # papel
n = int(0.5 * SR); mk = bp(rng.normal(0, 1, n), 2500, 6000) * np.sin(np.pi * np.linspace(0, 1, n)) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * np.arange(n) / SR))
place(sfx, mk, 8.78, 0.12)                                  # marcador amarillo

# reverb simple
ir_n = int(1.4 * SR); ir = rng.normal(0, 1, ir_n) * np.exp(-np.linspace(0, 6, ir_n)); ir /= np.sqrt((ir ** 2).sum())
wet = np.stack([signal.fftconvolve(sfx[:, c] + mus[:, c] * 0.3, ir)[:N] for c in range(2)], 1)
mix = mus * 0.9 + sfx + wet * 0.16
mix[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
mix[-int(0.25 * SR):] *= np.linspace(1, 0, int(0.25 * SR))[:, None]
# normalizar (aprox -14 LUFS) y limitar
rms = np.sqrt((mix ** 2).mean()); mix *= 0.2 / rms
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
mix *= 0.93 / np.abs(mix).max()
wavfile.write(sys.argv[1], SR, (mix * 32767).astype(np.int16))
print("ok", np.abs(mix).max())
