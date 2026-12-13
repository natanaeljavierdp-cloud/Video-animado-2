#!/usr/bin/env python3
# Sintetiza la pista de efectos (golpes graves, whoosh, tics, sellos, pops) a 48 kHz estéreo.
import numpy as np, wave, os
SR = 48000; DUR = 51.21
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1)
out = np.zeros((int(SR * DUR) + SR, 2), np.float32)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def lp(x, k):
    # paso bajo simple (media móvil exponencial)
    y = np.zeros_like(x); acc = 0.0
    a = k
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y

def boom(gain=1.0):
    n = int(SR * 1.4); t = np.arange(n) / SR
    f = 38 + 70 * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * env(n, 0.004, 0.45)
    s += 0.35 * np.tanh(3 * np.sin(ph)) * env(n, 0.002, 0.12)
    nz = rng.normal(0, 1, n) * env(n, 0.001, 0.03) * 0.25
    s = s + lp(nz, 0.08)
    return s * gain

def whoosh(dur=0.5, gain=1.0):
    n = int(SR * dur); t = np.linspace(0, 1, n)
    nz = rng.normal(0, 1, n)
    shape = np.sin(np.pi * t) ** 2
    y = np.zeros(n); acc = 0.0; acc2 = 0.0
    for i in range(n):
        k = 0.02 + 0.25 * shape[i]
        acc += k * (nz[i] - acc); acc2 += k * (acc - acc2); y[i] = acc - acc2 * 0.5
    return y * shape * gain * 2.2

def tick(gain=1.0):
    n = int(SR * 0.05); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) * 0.6 + rng.normal(0, 1, n) * 0.4) * env(n, 0.0005, 0.008) * gain

def stampfx(gain=1.0):
    n = int(SR * 0.6); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (90 + 120 * np.exp(-t * 40)) * t) * env(n, 0.001, 0.09)
    slap = lp(rng.normal(0, 1, n), 0.35) * env(n, 0.0005, 0.035) * 1.4
    return (thump + slap) * gain

def pop(gain=1.0):
    n = int(SR * 0.15); t = np.arange(n) / SR
    f = 500 + 900 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.04) * gain

def ding(gain=1.0):
    n = int(SR * 0.9); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1320, .6), (1980, .3), (2640, .15)))
    return s * env(n, 0.002, 0.25) * gain

def add(t, s, pan=0.0):
    i = int(t * SR); s = s.astype(np.float32)
    if i < 0: s = s[-i:]; i = 0
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    e = min(len(out), i + len(s)); s = s[: e - i]
    out[i:e, 0] += s * l * 1.414; out[i:e, 1] += s * r * 1.414

# golpes graves (freeze / hook)
for t, g in ((0.0, 1.0), (3.44, 0.6), (9.52, 1.0), (21.44, 1.0), (31.36, 1.0), (47.2, 0.5)):
    add(t, boom(g))
# whoosh en barridos y movimientos
for t, d, g in ((0.25, 0.9, .6), (1.55, .35, .4), (6.18, .45, .8), (10.42, .45, .8), (16.2, .5, .6), (18.67, .45, .8),
                (23.65, .45, .8), (28.69, .45, .8), (32.92, .45, .7), (37.7, .3, .35), (38.1, .3, .35), (38.42, .3, .35),
                (42.11, .45, .8), (45.23, .5, .8), (7.15, .35, .35)):
    add(t - d / 2 + 0.14, whoosh(d, g), pan=0.0)
# sellos
for t in (9.95, 32.38, 18.15):
    add(t, stampfx(0.9))
# tics de contador
def ticks(t0, t1, n, g=0.7):
    for k in range(n): add(t0 + (t1 - t0) * k / max(1, n - 1), tick(g), pan=0.2 * ((-1) ** k))
ticks(12.62, 13.05, 7); ticks(15.1, 15.55, 7)
ticks(19.45, 20.05, 9); ticks(20.6, 21.2, 9)
for i in range(12): add(24.0 + i * 0.2, tick(0.9))
ticks(37.9, 38.6, 8, .5); ticks(38.3, 39.0, 8, .5); ticks(38.6, 39.4, 8, .5)
# pops y ding
for t in (1.6, 12.62, 15.1, 29.0, 39.44, 42.3, 45.45): add(t, pop(0.6))
add(41.4, ding(0.5)); add(18.0, pop(0.5))

out /= max(1e-6, np.abs(out).max()) * 1.05
pcm = (out * 32767).astype(np.int16)
with wave.open(os.path.join(HERE, "sfx.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok")
