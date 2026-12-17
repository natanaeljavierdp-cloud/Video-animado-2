"""Música (tensa, noticiero/documental judicial) y efectos, sintetizados desde cero (libres de derechos)."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
rng = np.random.default_rng(7)

def lp(x, f, o=4): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=4): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env_ad(n, a, d):
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-np.maximum(t - a, 0) / d)
    return e
def reverb(x, sec=2.2, mix=0.25, seed=1):
    r = np.random.default_rng(seed)
    n = int(sec * SR)
    ir = r.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / sec)
    ir = lp(ir, 6000)
    ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix * 3
def note(m): return 440 * 2 ** ((m - 69) / 12)

# ---------------- MÚSICA ----------------
DUR = 80.0
N = int(DUR * SR)
t = np.arange(N) / SR
BPM = 84
beat = 60 / BPM
bar = beat * 4
# progresión menor: Dm - Bb - Gm - A  (2 compases cada uno)
prog = [(50, [50, 53, 57]), (46, [46, 50, 53]), (43, [43, 46, 50]), (45, [45, 49, 52])]
music_L = np.zeros(N); music_R = np.zeros(N)

def saw(f, tt, ph=0):
    return 2 * ((f * tt + ph) % 1) - 1

# Pad de cuerdas (sierras desafinadas filtradas), cambia cada 2 compases
seg = bar * 2
nseg = int(np.ceil(DUR / seg))
for i in range(nseg):
    root, chord = prog[i % 4]
    s0 = int(i * seg * SR); s1 = min(N, int((i + 1) * seg * SR) + int(0.6 * SR))
    tt = t[s0:s1] - t[s0]
    padL = np.zeros(len(tt)); padR = np.zeros(len(tt))
    for m in chord:
        for d, pan in [(-0.08, 0.8), (0.0, 0.5), (0.09, 0.2)]:
            f = note(m + 12) * 2 ** (d / 12)
            w = saw(f, tt, rng.random())
            padL += w * pan; padR += w * (1 - pan)
    a = np.minimum(tt / 0.6, 1) * np.minimum(1, np.maximum(0, (tt[-1] - tt) / 0.6))
    padL = lp(padL, 1400) * a; padR = lp(padR, 1400) * a
    music_L[s0:s1] += padL * 0.05; music_R[s0:s1] += padR * 0.05
    # drone grave
    sub = np.sin(2 * np.pi * note(root - 12) * tt) + 0.4 * np.sin(2 * np.pi * note(root) * tt)
    music_L[s0:s1] += sub * a * 0.12; music_R[s0:s1] += sub * a * 0.12

# Pulso tipo latido / bajo sincopado en corcheas (ostinato tenso)
nbeats = int(DUR / beat * 2)
for k in range(nbeats):
    st = k * beat / 2
    i = int(st / seg) % 4
    root = prog[i][0]
    s0 = int(st * SR); n = int(0.32 * SR)
    if s0 + n >= N: break
    tt = np.arange(n) / SR
    accent = 1.0 if k % 2 == 0 else 0.55
    w = saw(note(root - 12), tt) * env_ad(n, 0.005, 0.12)
    w = lp(w, 500) * accent * 0.22
    music_L[s0:s0 + n] += w; music_R[s0:s0 + n] += w

# Golpe de timbal grave en el tiempo 1 de cada compás + reloj (tic) en semicorcheas suaves
for k in range(int(DUR / bar)):
    st = k * bar
    s0 = int(st * SR); n = int(1.2 * SR)
    if s0 + n >= N: break
    tt = np.arange(n) / SR
    f = 55 * np.exp(-tt * 3) + 38
    ph = 2 * np.pi * np.cumsum(f) / SR
    k_ = np.sin(ph) * env_ad(n, 0.003, 0.35) * 0.45
    music_L[s0:s0 + n] += k_; music_R[s0:s0 + n] += k_
for k in range(int(DUR / (beat / 2))):
    st = k * beat / 2
    s0 = int(st * SR); n = int(0.05 * SR)
    if s0 + n >= N: break
    w = hp(rng.standard_normal(n), 7000) * env_ad(n, 0.001, 0.012) * (0.05 if k % 2 else 0.08)
    pan = 0.3 if k % 2 else 0.7
    music_L[s0:s0 + n] += w * pan; music_R[s0:s0 + n] += w * (1 - pan)

# Notas altas de piano tenso (cada 2 compases)
for i in range(nseg):
    st = i * seg + beat * 2
    root, chord = prog[i % 4]
    s0 = int(st * SR); n = int(2.5 * SR)
    if s0 + n >= N: break
    tt = np.arange(n) / SR
    f = note(chord[2] + 24)
    w = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * env_ad(n, 0.004, 0.8) * 0.05
    music_L[s0:s0 + n] += w * 0.6; music_R[s0:s0 + n] += w * 0.4

music = np.stack([reverb(music_L, 2.5, 0.25, 1), reverb(music_R, 2.5, 0.25, 2)], 1)
# fade in / fade out
fi = int(1.0 * SR); music[:fi] *= np.linspace(0, 1, fi)[:, None]
END = 74.9  # el video principal termina aquí (luego entra el cierre)
e0 = int((END - 3.0) * SR); e1 = int(END * SR)
music[e0:e1] *= np.linspace(1, 0, e1 - e0)[:, None]; music[e1:] = 0
music /= np.abs(music).max() * 1.1
sf.write('music.wav', music, SR)

# ---------------- EFECTOS ----------------
def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    if x.ndim == 1: x = np.stack([x, x], 1)
    sf.write(name, x, SR)

# Golpe grave (boom cinematográfico)
n = int(3.0 * SR); tt = np.arange(n) / SR
f = 70 * np.exp(-tt * 2.2) + 30
boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.004, 0.9)
boom += lp(rng.standard_normal(n), 300) * env_ad(n, 0.002, 0.25) * 0.8
boom += hp(rng.standard_normal(n), 2000) * env_ad(n, 0.001, 0.03) * 0.3
save('sfx_boom.wav', reverb(boom, 2.5, 0.3, 3))

# Mazo de juez (madera: transitorio + modos resonantes), con eco de sala
n = int(1.6 * SR); tt = np.arange(n) / SR
g = np.zeros(n)
for f0, a, d in [(180, 1.0, 0.06), (410, 0.7, 0.045), (720, 0.5, 0.03), (1150, 0.35, 0.02), (2300, 0.2, 0.012)]:
    g += a * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt / d)
g += bp(rng.standard_normal(n), 800, 5000) * env_ad(n, 0.0005, 0.008) * 1.5
gav = np.zeros(int(2.4 * SR)); gav[:n] += g
gav = reverb(gav, 1.4, 0.35, 4)
save('sfx_mazo.wav', gav)

# Glitch digital
n = int(0.55 * SR)
gl = np.zeros(n)
pos = 0
while pos < n:
    L = int(rng.uniform(0.01, 0.05) * SR)
    kind = rng.integers(3)
    tt = np.arange(min(L, n - pos)) / SR
    if kind == 0: s = np.sign(np.sin(2 * np.pi * rng.uniform(200, 2500) * tt))
    elif kind == 1: s = rng.standard_normal(len(tt))
    else: s = np.round(np.sin(2 * np.pi * rng.uniform(60, 600) * tt) * 3) / 3
    gl[pos:pos + len(tt)] = s * rng.uniform(0.3, 1.0)
    pos += len(tt) + int(rng.uniform(0, 0.01) * SR)
gl = hp(gl, 150) * np.linspace(1, 0.6, n)
save('sfx_glitch.wav', gl)

# Sello (golpe seco + papel)
n = int(1.0 * SR); tt = np.arange(n) / SR
st = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-tt * 18) + 60) / SR) * env_ad(n, 0.002, 0.07)
st += bp(rng.standard_normal(n), 1500, 7000) * env_ad(n, 0.001, 0.02) * 0.9
st += lp(rng.standard_normal(n), 900) * env_ad(n, 0.001, 0.05) * 0.6
save('sfx_sello.wav', reverb(st, 0.8, 0.2, 5))
print('ok')
