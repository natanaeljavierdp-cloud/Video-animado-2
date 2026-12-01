"""Música de suspenso + efectos de sonido sintetizados (sin samples externos)."""
import numpy as np, sys
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DUR = 49.6
N = int(SR * DUR)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR

def lp(x, f, o=2):  return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2):  return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)

def add(buf, sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    sig = sig[: N - i]
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(sig), 0] += sig * gain * l * 1.414
    buf[i:i + len(sig), 1] += sig * gain * r * 1.414

def env(n, a, d):  # attack/decay exponential
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-np.maximum(t - a, 0) / d)
    return e

# ------------------------------------------------------------------ MÚSICA
music = np.zeros((N, 2))
def note(f): return 440 * 2 ** ((f - 69) / 12)
# Progresión menor oscura: Am - F - Dm - E  (2 compases de 2.5 s cada acorde)
chords = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]]
CH = 2.6
pad = np.zeros(N)
for k in range(int(DUR / CH) + 2):
    ch = chords[k % 4]
    t0 = k * CH
    n = int((CH + 1.2) * SR)
    tt = np.arange(n) / SR
    e = np.minimum(tt / 0.9, 1) * np.clip((CH + 1.2 - tt) / 1.2, 0, 1)
    s = np.zeros(n)
    for m in ch:
        for det in (-0.12, 0.0, 0.11):
            f = note(m - 12) * 2 ** (det / 12)
            s += np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) * 0.5 + 0.25 * np.sin(4 * np.pi * f * tt)
    i = int(t0 * SR)
    seg = s * e
    pad[i:i + n] += seg[: max(0, min(n, N - i))]
pad = lp(pad, 1400) * 0.05
# drone grave
drone = (np.sin(2 * np.pi * 55 * t_all) + 0.5 * np.sin(2 * np.pi * 82.4 * t_all)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.15 * t_all))
drone = lp(drone, 300) * 0.10
# latido (lub-dub) a 76 bpm
beat = np.zeros(N)
def thump(f0=58, d=0.18):
    n = int(0.35 * SR); tt = np.arange(n) / SR
    f = f0 * (1 + 1.2 * np.exp(-tt / 0.03))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / d)
bp_ = 60 / 76
tb = 0.0
while tb < 45.5:
    add_i = int(tb * SR)
    for off, g in ((0, 1.0), (0.22, 0.6)):
        th = thump(); j = int((tb + off) * SR)
        beat[j:j + len(th)] += th[: max(0, N - j)] * g
    tb += bp_
beat *= 0.33
# tic-tac de reloj (corcheas) — tensión periodística
tick = np.zeros(N)
clk = hp(rng.standard_normal(int(0.03 * SR)), 3500) * env(int(0.03 * SR), 0.001, 0.006)
tt_ = 0.0; k = 0
while tt_ < 45.5:
    j = int(tt_ * SR)
    tick[j:j + len(clk)] += clk[: max(0, N - j)] * (1.0 if k % 2 == 0 else 0.55)
    tt_ += bp_ / 2; k += 1
tick *= 0.05
# tensión: cuerdas altas que suben en la escena del aeropuerto (23–38 s)
hi = np.sin(2 * np.pi * note(76) * t_all * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * t_all)))
hi_env = np.clip((t_all - 23) / 6, 0, 1) * np.clip((38.5 - t_all) / 1.0, 0, 1)
hi = lp(hi, 3000) * hi_env * 0.022
mono = pad + drone + beat + tick + hi
# fade general y salida bajo el cierre
fade = np.clip(t_all / 1.5, 0, 1) * np.clip((49.5 - t_all) / 1.2, 0, 1)
mono *= fade
music[:, 0] = mono; music[:, 1] = mono
# estéreo ligero en el pad
music[:, 0] += np.roll(pad, 480) * 0.3 * fade
music[:, 1] += np.roll(pad, -480) * 0.3 * fade

# ------------------------------------------------------------------ EFECTOS
sfx = np.zeros((N, 2))
def whoosh(d=0.6, f0=300, f1=3500, rev=False):
    n = int(d * SR); x = rng.standard_normal(n)
    out = np.zeros(n); blk = 1024
    for i in range(0, n, blk):
        p = i / n
        if rev: p = 1 - p
        fc = f0 * (f1 / f0) ** p
        out[i:i + blk] = bp(x[max(0, i - 4096):i + blk], fc * 0.6, min(fc * 1.6, 20000))[-len(out[i:i + blk]):]
    tt = np.linspace(0, 1, n)
    e = np.sin(np.pi * tt) ** 2
    return out * e * 0.9
def pop(f=700):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * (f + 500 * tt / 0.12) * tt) * np.exp(-tt / 0.03)
    return s * 0.6
def ding(f=1318.5):
    n = int(1.2 * SR); tt = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * h * tt) * np.exp(-tt / (0.35 / h)) for h, a in ((1, 1), (2.01, .4), (3.02, .2)))
    return s * 0.35
def buzz(f=120):
    n = int(0.22 * SR); tt = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * f * tt)) + np.sign(np.sin(2 * np.pi * f * 1.06 * tt))
    return lp(s, 1800) * env(n, 0.005, 0.07) * 0.25
def thud():
    n = int(0.7 * SR); tt = np.arange(n) / SR
    f = 65 * (1 + 2 * np.exp(-tt / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.18)
    nz = lp(rng.standard_normal(n), 900) * np.exp(-tt / 0.04)
    return (s + nz * 0.8) * 0.9
def blip(f=1500):
    n = int(0.09 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * env(n, 0.002, 0.03) * 0.3
def scan():
    n = int(2.0 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * (900 + 60 * np.sin(2 * np.pi * 3 * tt)) * tt) * 0.06 * np.sin(np.pi * tt / 2.0)
    return s + lp(rng.standard_normal(n), 2500) * 0.02 * np.sin(np.pi * tt / 2.0)
def alert():
    out = np.zeros(int(0.45 * SR))
    for k in range(2):
        b = blip(1760) * 1.6; j = int(k * 0.16 * SR); out[j:j + len(b)] += b
    return out
def riser(d=1.3):
    n = int(d * SR); tt = np.arange(n) / SR
    f = 200 * (8 ** (tt / d))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15 + hp(rng.standard_normal(n), 1500) * 0.25 * (tt / d) ** 2
    return s * (tt / d) ** 1.5
def impact():
    return thud() * 1.1 + np.pad(whoosh(0.5, 4000, 200), (0, int(0.2 * SR)))[: int(0.7 * SR)] * 0.6

# línea de tiempo de efectos (segundos, sincronizados con video.py)
add(sfx, whoosh(0.7, 200, 4000), 0.0, 0.8)
add(sfx, pop(500), 4.74, 0.6)
for tw in (6.0, 15.6, 23.0, 35.5, 38.1, 42.8):
    add(sfx, whoosh(0.5, 400, 5000), tw - 0.15, 0.55, pan=rng.uniform(-.4, .4))
add(sfx, ding(), 10.1, 0.7)
add(sfx, buzz(), 11.62, 0.8, -0.2)
add(sfx, buzz(105), 13.82, 0.8, 0.2)
add(sfx, thud(), 20.0, 0.9)
for k, tk in enumerate((27.0, 27.3, 28.44)):
    add(sfx, pop(650 + 120 * k), tk, 0.55)
add(sfx, scan(), 32.2, 1.0)
add(sfx, alert(), 34.4, 0.8)
for k in range(14):
    add(sfx, blip(1100 + 90 * (k % 5)), 36.0 + k * 0.11, 0.55, pan=-0.6 + 1.2 * k / 13)
for k, tk in enumerate((39.5, 40.56, 41.78)):
    add(sfx, pop(560 + 140 * k), tk, 0.7)
add(sfx, pop(800), 43.25, 0.5); add(sfx, pop(950), 43.45, 0.5)
add(sfx, riser(1.3), 44.75, 0.7)
add(sfx, impact(), 46.0, 0.8)

# ------------------------------------------------------------------ VOZ
voice = np.zeros((N, 2))
sr_v, v = wavfile.read(sys.argv[1])
v = v.astype(np.float64) / 32768.0
if v.ndim > 1: v = v.mean(1)
v = v[:N]
voice[:len(v), 0] = v; voice[:len(v), 1] = v

# ducking suave de la música bajo la voz
venv = np.abs(voice[:, 0])
k = int(0.25 * SR)
venv = np.convolve(venv, np.ones(k) / k, mode='same')
duck = 1 - 0.45 * np.clip(venv / (venv.max() * 0.25), 0, 1)
music *= duck[:, None]

mix = voice * 1.0 + music * 0.55 + sfx * 0.45
mix /= max(1.0, np.abs(mix).max() / 0.97)
wavfile.write(sys.argv[2], SR, (mix * 32767).astype(np.int16))
print("ok", np.abs(mix).max())
