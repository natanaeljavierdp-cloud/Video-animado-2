# efectos sintéticos (sin derechos): golpe grave, whoosh, tic, sello, pop
import numpy as np, wave
SR = 48000; DUR = 54.0
rng = np.random.default_rng(1)
out = np.zeros(int(SR * DUR), np.float32)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)
def boom():
    n = int(SR * 1.6); t = np.arange(n) / SR
    f = 40 + 70 * np.exp(-t * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.45)
    s += rng.normal(0, 1, n) * env(n, 0.001, 0.03) * 0.25
    return s
def whoosh():
    n = int(SR * 0.6); x = rng.normal(0, 1, n)
    t = np.arange(n) / SR
    # filtro paso banda deslizante simple (one-pole variable)
    y = np.zeros(n); lp = 0; hp_prev = 0
    cut = 0.02 + 0.25 * np.sin(np.pi * t / t[-1]) ** 2
    for i in range(n):
        lp += cut[i] * (x[i] - lp); y[i] = lp
    y -= np.convolve(y, np.ones(40) / 40, "same")
    return y * np.sin(np.pi * t / t[-1]) ** 2 * 3
def tick():
    n = int(SR * 0.03); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 2400 * t) * env(n, 0.0005, 0.006) * 0.6
def stamp():
    n = int(SR * 0.5); t = np.arange(n) / SR
    s = rng.normal(0, 1, n) * env(n, 0.001, 0.02)
    s += np.sin(2 * np.pi * (90 + 60 * np.exp(-t * 30)) * t) * env(n, 0.001, 0.12) * 1.2
    return s
def pop():
    n = int(SR * 0.4); t = np.arange(n) / SR
    s = rng.normal(0, 1, n) * env(n, 0.001, 0.05) * 0.6
    s += np.sin(2 * np.pi * 600 * t * (1 + t * 3)) * env(n, 0.001, 0.08) * 0.4
    return s
def add(sig, t, g=1.0):
    i = int(t * SR); sig = sig[: len(out) - i]
    out[i:i + len(sig)] += sig * g
for t in (0.0, 14.48, 30.80): add(boom(), t, 1.0)
add(boom(), 22.52, 0.7)
for t in (4.56, 14.50, 22.52, 30.82): add(stamp(), t, 0.8)
for t in (8.45, 15.64, 23.72, 32.60, 44.34, 48.60): add(whoosh(), t - 0.2, 0.7)
add(whoosh(), 8.6, 0.5)
add(pop(), 2.38, 0.8)
# tics de contadores
for a, b, step in ((16.4, 17.0, 0.06), (18.25, 18.8, 0.06), (24.75, 25.2, 0.06), (26.0, 27.3, 0.07)):
    t = a
    while t < b: add(tick(), t, 0.8); t += step
for k in range(10): add(tick(), 20.24 + k * 0.226, 1.0)
out = out / np.max(np.abs(out)) * 0.9
st = np.stack([out, out], 1)
with wave.open("sfx.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
