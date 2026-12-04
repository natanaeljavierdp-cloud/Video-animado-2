# Mezcla: voz + música baja + efectos sintetizados (golpes, whoosh, tic, sello)
import sys, os, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_millonarios as R

SR = 48000
voice_path, out_path = sys.argv[1], sys.argv[2]
ROOT = R.ROOT
def load(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()

N = int(round(R.NFRAMES / R.FPS * SR))
voice = load(voice_path)[:N]; voice = np.pad(voice, ((0, N - len(voice)), (0, 0)))
music = load(os.path.join(ROOT, "musica_dinero_sin_filtro.mp3"))[:N]
music = np.pad(music, ((0, N - len(music)), (0, 0)))
rms = lambda x: np.sqrt(np.mean(x ** 2) + 1e-12)
vr = rms(voice[np.abs(voice).max(axis=1) > 0.02])
music *= (vr * 0.16) / rms(music)
fo = int(1.2 * SR); music[-fo:] *= np.linspace(1, 0, fo)[:, None]

rng = np.random.default_rng(1)
def lp(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, -(1 - a)], x)
def hit(gain=1.0):
    n = int(1.3 * SR); t = np.arange(n) / SR
    f = 32 + 70 * np.exp(-t * 14)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    s += lp(rng.standard_normal(n), 0.05) * np.exp(-t * 9) * 0.5
    return s * 0.75 * gain
def whoosh(d=0.45, gain=1.0):
    n = int(d * SR); t = np.linspace(0, 1, n)
    nz = rng.standard_normal(n); out = np.zeros(n); y = 0.0
    a = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    from scipy.signal import lfilter
    for i0 in range(0, n, 480):
        seg = nz[i0:i0 + 480]; aa = a[i0]
        o, _ = lfilter([aa], [1, -(1 - aa)], seg, zi=[y * (1 - aa)]); out[i0:i0 + 480] = o; y = o[-1]
    return out * np.sin(np.pi * t) ** 1.5 * 0.9 * gain
def tick(gain=1.0):
    n = int(0.025 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 260) + rng.standard_normal(n) * np.exp(-t * 500) * 0.3
    return s * 0.22 * gain
def stamp(gain=1.0):
    n = int(0.6 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (60 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 12)
    s += lp(rng.standard_normal(n), 0.25) * np.exp(-t * 28) * 0.9
    return s * 0.7 * gain

fx = np.zeros(N)
def add(s, t0):
    i = int(t0 * SR)
    if i < 0: s = s[-i:]; i = 0
    j = min(N, i + len(s)); fx[i:j] += s[:j - i]
T = R.T
for tb, kind in R.TRANS.items():
    add(whoosh(0.45, 1.0 if kind == "wipe" else 0.6), tb - 0.24)
for tf in R.FREEZES: add(hit(1.0), tf)
for (t0, *_rest) in R.STAMPS: add(stamp(1.0), t0 + 0.06)
for k in ("comprar", "pedir"): add(hit(0.55), T[k])
add(hit(0.7), T["esperar"] - 0.25)
add(hit(0.5), T["alto"]); add(hit(0.5), T["millones"]); add(hit(0.4), T["sigueme"])
t = 0.3
while t < T["millones"]: add(tick(1.0), t); t += 0.085
t = T["millones2"]
while t < T["millones2"] + 0.35: add(tick(1.0), t); t += 0.07
for k in ("acciones", "empresas", "propiedades", "banco", "garantia", "prestamo", "ingreso", "pagan3", "piden2", "gente"):
    add(whoosh(0.25, 0.35), T[k] - 0.12); add(tick(0.6), T[k])

mix = voice + music + (fx * 0.32)[:, None]
peak = np.abs(mix).max(); mix *= 0.93 / peak
with wave.open(out_path, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("audio ok", N / SR, "peak", peak)
