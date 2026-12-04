import numpy as np, subprocess, sys
SR = 48000
W = sys.argv[1]
DUR = 1381 / 24
def load(path, extra=[]):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *extra, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
n = int(DUR * SR)
voice = load("../" * 0 + sys.argv[2])[:n]
voice = np.pad(voice, ((0, n - len(voice)), (0, 0)))
music = load("musica_dinero_sin_filtro.mp3", ["-t", str(DUR + 1)])[:n]
rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12)
vact = voice[np.abs(voice).max(1) > 0.02]
g = rms(vact) * 10 ** (-17 / 20) / rms(music)
music *= g
env = np.ones(n, np.float32)
fi, fo = int(1.0 * SR), int(1.8 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
music *= env[:, None]
rng = np.random.default_rng(1)
def tt(d): return np.arange(int(d * SR)) / SR
def boom():
    t = tt(1.4); f = 32 + 45 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    s += rng.normal(0, 1, len(t)) * np.exp(-t * 60) * 0.3
    return s * 0.85
def lowpass(x, cut):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[fr > cut] = 0; return np.fft.irfft(X, len(x))
def bandpass(x, lo, hi):
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); X[(fr < lo) | (fr > hi)] = 0; return np.fft.irfft(X, len(x))
def whoosh():
    t = tt(0.55); x = rng.normal(0, 1, len(t))
    x = bandpass(x, 400, 5000); x /= np.abs(x).max()
    e = np.sin(np.pi * t / t[-1]) ** 2.5
    return x * e * 0.22
def tick():
    t = tt(0.03); return np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 220) * 0.12
def stamp():
    t = tt(0.35); s = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 18) * 0.7
    nz = lowpass(rng.normal(0, 1, len(t)), 3000); nz /= np.abs(nz).max()
    return s + nz * np.exp(-t * 45) * 0.35
fx = np.zeros(n, np.float32)
def add(sig, at, pan=0):
    i = int(at * SR)
    if i < 0: sig = sig[-i:]; i = 0
    j = min(n, i + len(sig)); fx[i:j] += sig[:j - i]
CUTS = [6.80, 9.80, 14.62, 17.35, 23.62, 38.05, 42.42, 47.36, 52.00]
for c in CUTS: add(whoosh(), c - 0.3)
for f in [13.22, 22.92, 31.86, 40.60, 51.42]:
    add(boom(), f); add(stamp(), f + 0.12)
for a, b, step in [(1.34, 2.3, 0.08), (11.9, 13.2, 0.07), (24.0, 31.18, 0.12), (34.1, 37.3, 0.12)]:
    t = a
    while t < b: add(tick(), t); t += step
mix = voice + music + fx[:, None]
pk = np.abs(mix).max()
if pk > 0.97: mix *= 0.97 / pk
mix.astype(np.float32).tofile(W + "/mix.f32")
print("music gain", g, "peak", pk)
