# Musica de suspenso y efectos sintetizados (originales, libres de derechos)
import numpy as np, json, os
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
DUR = 72.5
N = int(SR * DUR)
rng = np.random.default_rng(3)
t = np.arange(N) / SR

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def env_adsr(n, a, r):
    e = np.ones(n); na = min(n, max(1, int(a * SR))); nr = min(n, max(1, int(r * SR)))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr)
    return e

# ------------------------------------------------------------------ MUSIC
def saw(f, tt):
    return 2 * ((f * tt) % 1.0) - 1
music = np.zeros(N)
# drone
music += 0.35 * np.sin(2 * np.pi * 55 * t) + 0.18 * np.sin(2 * np.pi * 82.41 * t + 0.4)
music += 0.08 * np.sin(2 * np.pi * 110.3 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t))
# pads: Am - F - Dm - E  (8 s each)
chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [146.83, 174.61, 220], [164.81, 207.65, 246.94]]
pad = np.zeros(N)
seg = 8.0
for k in range(int(DUR / seg) + 1):
    ch = chords[k % 4]
    s0 = int(k * seg * SR); s1 = min(N, int((k + 1) * seg * SR + SR * 1.5))
    if s0 >= N: break
    tt = t[s0:s1]
    x = np.zeros(len(tt))
    for f in ch:
        for d in (-0.6, 0.0, 0.7):
            x += saw(f * (1 + d / 1200 * 8) / 2, tt)
    e = env_adsr(len(tt), 2.0, 2.5)
    pad[s0:s1] += x * e
pad = lp(pad, 700, 4) * 0.06
music += pad
# heartbeat-like low pulse every 2.0s (subtle)
pulse = np.zeros(N)
for st in np.arange(1.0, DUR, 2.0):
    for off, amp in ((0, 1.0), (0.28, 0.6)):
        i0 = int((st + off) * SR); n = int(0.25 * SR)
        if i0 + n >= N: continue
        tt = np.arange(n) / SR
        pulse[i0:i0 + n] += amp * np.sin(2 * np.pi * (60 - 20 * tt) * tt) * np.exp(-tt * 18)
music += 0.35 * pulse
# high shimmer
sh = bp(rng.standard_normal(N), 3000, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t)) * 0.015
music += sh
# fades: in, and full stop before the closing video
fade = np.clip(t / 2.5, 0, 1) * np.clip((72.2 - t) / 1.8, 0, 1)
music *= fade
music = music / np.max(np.abs(music)) * 0.9

# ------------------------------------------------------------------ SFX
sfx = np.zeros(N)
def add(x, at, g=1.0):
    i0 = int(at * SR)
    if i0 >= N: return
    n = min(len(x), N - i0)
    sfx[i0:i0 + n] += g * x[:n]
def noise(d): return rng.standard_normal(int(d * SR))
def whoosh(d=0.9):
    n = int(d * SR); x = rng.standard_normal(n); tt = np.arange(n) / n
    out = np.zeros(n)
    # sweep band pass via blocks
    blk = 1024
    for i in range(0, n, blk):
        c = 300 + 2500 * np.sin(np.pi * tt[i]) ** 2
        out[i:i + blk] = x[i:i + blk]
    out = bp(out, 250, 3500)
    e = np.sin(np.pi * tt) ** 2
    return out * e * 0.5
def blip(f0=600, f1=950, d=0.09):
    n = int(d * SR); tt = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 35)
def puff():
    x = lp(noise(0.25), 1800) * np.exp(-np.arange(int(0.25 * SR)) / SR * 18)
    y = 0.6 * x / np.max(np.abs(x)); b = blip(500, 1100, 0.12); y[:len(b)] += 0.35 * b
    return y
def creak(d, f=420):
    n = int(d * SR); x = np.zeros(n)
    pos = 0.0
    while pos < d:
        i = int(pos * SR)
        if i < n: x[i] = rng.uniform(0.5, 1.0)
        pos += rng.uniform(0.006, 0.03)
    y = bp(x, f * 0.8, f * 1.3, 2) * 6
    return y * env_adsr(n, 0.08, 0.2)
def rumble(d, f=160):
    n = int(d * SR)
    return lp(noise(d), f, 3) * env_adsr(n, 0.15, 0.6) * 3
def ping(f=880, d=1.2):
    n = int(d * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 4)

for w in [8.5, 20.5, 28.0, 34.9, 43.7, 50.5, 53.7, 60.2, 66.8]:
    add(whoosh(1.0), w - 0.3, 0.55)
for pt in [1.42, 1.84, 2.10, 2.36, 3.24, 3.58, 4.26, 4.48, 5.24, 5.46, 6.78, 7.52]:
    add(puff(), pt, 0.35)
# sign / data pops
for pt in [0.35, 8.6, 16.1, 17.06, 17.72, 21.0, 24.5, 25.6, 27.3, 28.2, 37.15, 37.2, 41.26, 41.8, 42.96, 46.0, 46.04,
           50.46, 51.0, 55.4, 56.88, 57.9, 58.85, 61.0, 64.25, 64.55, 64.85, 67.0]:
    add(blip(), pt, 0.22)
# lights going off: hum + clicks
hn = int(4.4 * SR); ht = np.arange(hn) / SR
hum = (np.sin(2 * np.pi * 100 * ht) + 0.5 * np.sin(2 * np.pi * 200 * ht) + 0.25 * np.sign(np.sin(2 * np.pi * 100 * ht)) * 0.3)
hum *= np.linspace(1, 0, hn) ** 1.5 * env_adsr(hn, 0.3, 0.3)
hum = lp(hum, 900) * (1 - 0.3 * np.cos(2 * np.pi * 3 * ht))
add(hum, 16.0, 0.12)
for k in range(26):
    c = hp(noise(0.02), 2000) * np.exp(-np.arange(int(0.02 * SR)) / SR * 250)
    add(c, 16.2 + 3.9 * k / 25 + rng.uniform(-0.05, 0.05), 0.12)
# water
wn = 4.5
wat = lp(noise(wn), 700, 3) * env_adsr(int(wn * SR), 0.6, 1.2) * 2.5
add(wat, 24.2, 0.3)
for k in range(30):
    d = 0.06; n = int(d * SR); tt = np.arange(n) / SR
    f0 = rng.uniform(300, 700)
    b = np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f0 * 2.2, n)) / SR) * np.sin(np.pi * tt / d)
    add(b, rng.uniform(24.4, 28.2), 0.12)
# roots creak
add(creak(2.4, 330), 30.4, 0.25); add(creak(1.6, 520), 31.2, 0.18)
add(rumble(1.0, 120), 31.0, 0.25)
# bridge: creak then slow fall + splash
add(creak(1.8, 260), 46.3, 0.3); add(creak(1.6, 380), 47.6, 0.3)
add(rumble(2.6, 140), 48.0, 0.4)
add(lp(noise(1.2), 1500) * env_adsr(int(1.2 * SR), 0.05, 0.9), 50.0, 0.18)
# crumbling buildings
add(rumble(3.0, 180), 50.4, 0.45)
for k in range(40):
    c = bp(noise(0.05), 800, 3000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 60)
    add(c, rng.uniform(50.6, 53.0), 0.2)
# radio pings
for k in range(5): add(ping(880 if k % 2 == 0 else 660), 60.75 + k * 0.7, 0.12)
# logo shimmer
sn = int(1.5 * SR)
add(bp(noise(1.5), 4000, 9000) * env_adsr(sn, 0.3, 1.0) * 2 + ping(1320, 1.5)[:sn] * 0.4, 66.9, 0.2)
sfx = np.clip(sfx, -1, 1)

os.makedirs('out', exist_ok=True)
wavfile.write('out/music.wav', SR, (music * 32767 * 0.9).astype(np.int16))
wavfile.write('out/sfx.wav', SR, (sfx * 32767 * 0.9).astype(np.int16))
print('ok', np.max(np.abs(music)), np.max(np.abs(sfx)))
