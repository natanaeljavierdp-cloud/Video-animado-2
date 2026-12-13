import json, subprocess, numpy as np, wave
SR = 48000; DUR = 53.9
ev = json.loads(subprocess.check_output(["python3", "render.py", "events"]))
out = np.zeros(int(SR * DUR) + SR, np.float32)
rng = np.random.default_rng(1)
def env(n, a, d): t = np.arange(n) / SR; return (1 - np.exp(-t / a)) * np.exp(-t / d)
def boom():
    n = int(SR * 1.4); t = np.arange(n) / SR
    f = 32 + 55 * np.exp(-t * 9); ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.003, 0.45)
    s += 0.25 * np.tanh(3 * np.sin(ph * 2)) * env(n, 0.002, 0.08)
    return s
def whoosh():
    n = int(SR * 0.55); x = rng.normal(0, 1, n)
    t = np.arange(n) / n
    # moving one-pole lowpass
    y = np.zeros(n); a_prev = 0
    cut = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    for i in range(n):
        a_prev += cut[i] * (x[i] - a_prev); y[i] = a_prev
    return y * np.sin(np.pi * t) ** 2 * 1.4
def tick():
    n = int(SR * 0.03); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 2600 * t) * np.exp(-t / 0.004) * 0.6
def click():
    n = int(SR * 0.06); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1500 * t) * np.exp(-t / 0.006) + 0.5 * rng.normal(0, 1, n) * np.exp(-t / 0.003)) * 0.8
def stamp():
    n = int(SR * 0.5); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (70 + 80 * np.exp(-t * 30)) * t) * np.exp(-t / 0.09)
    nz = rng.normal(0, 1, n) * np.exp(-t / 0.025)
    return thud * 0.9 + nz * 0.35
def pop():
    n = int(SR * 0.15); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (300 + 900 * t / 0.15) * t) * np.exp(-t / 0.04) * 0.6
def ring():
    n = int(SR * 1.4); t = np.arange(n) / SR
    tr = (np.sin(2 * np.pi * 16 * t) > 0).astype(float)
    return (np.sin(2 * np.pi * 2200 * t) + 0.5 * np.sin(2 * np.pi * 3300 * t)) * tr * np.exp(-t / 0.7) * 0.25
G = {"boom": (boom, 1.0), "whoosh": (whoosh, 0.5), "tick": (tick, 0.35), "click": (click, 0.6), "stamp": (stamp, 0.9), "pop": (pop, 0.5), "ring": (ring, 0.5)}
cache = {}
for k, t in ev:
    fn, g = G[k]
    s = fn() if k == "whoosh" or k not in cache else cache[k]
    cache[k] = s
    i = int(max(0, t) * SR); out[i:i + len(s)] += s * g
out = out[:int(SR * DUR)]
out /= np.max(np.abs(out)) + 1e-9; out *= 0.8
st = np.stack([out, out], 1)
with wave.open("build/sfx.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
