# Música de suspenso + efectos, sintetizados (libres de derechos)
import numpy as np, wave
from scipy.signal import butter, sosfilt

SR = 44100
DUR = 74.10
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env(a, b, fi, fo):
    e = np.clip((t - a) / max(fi, 1e-3), 0, 1) * np.clip((b - t) / max(fo, 1e-3), 0, 1)
    return e

# ---------------- music
music = np.zeros(N)
root = np.where(t < 25.65, 55.0, np.where(t < 41.5, 58.27, np.where(t < 66.85, 55.0, 51.91)))
root = lp(root, 0.5, 1)  # glide
phase = 2 * np.pi * np.cumsum(root) / SR
for mult, amp, det in ((1, 0.5, 0.0), (1.5, 0.22, 0.3), (2, 0.25, 0.2), (2.4, 0.08, 0.5), (3, 0.06, 0.1)):
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.07 + det * 0.05) * t + mult)
    music += amp * lfo * (np.sin(phase * mult) + np.sin(phase * mult * 1.003 + 1))
pad = lp(hp(rng.normal(0, 1, N), 200), 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))
music += pad * 0.6
# heartbeat pulse
pulse = np.zeros(N)
bpm_t = 0.0
for k in np.arange(1.0, DUR, 1.25):
    for off, g in ((0, 1.0), (0.22, 0.6)):
        i = int((k + off) * SR); L = int(0.35 * SR)
        if i + L >= N: continue
        tt = np.arange(L) / SR
        pulse[i:i + L] += g * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 14)
music += pulse * 0.9 * np.clip((t - 4) / 3, 0, 1)
# eerie high tone in tense moments
high = np.sin(2 * np.pi * 880 * t + 3 * np.sin(2 * np.pi * 0.3 * t)) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 4 * t))
music += high * (env(4.4, 10.8, 2, 1) + env(41.5, 57, 2, 1) + env(66.8, 73.5, 1, 1))
music *= env(0, 73.6, 2.0, 0.5)
music = music / np.max(np.abs(music)) * 0.16

sfx = np.zeros(N)
def add(sig, at, g=1.0):
    i = int(at * SR); j = min(N, i + len(sig))
    if i < N: sfx[i:j] += g * sig[:j - i]

# ---------------- rain 11 - 25.6
rain = hp(lp(rng.normal(0, 1, N), 6000), 900)
drops = (rng.random(N) > 0.9993) * rng.normal(0, 3, N)
rain += bp(drops, 1500, 5000)
sfx += rain * 0.035 * env(10.9, 25.65, 1.0, 0.8)

# ---------------- rumbles / booms
def rumble(dur, g, sub=45):
    L = int(dur * SR); tt = np.arange(L) / SR
    n = lp(rng.normal(0, 1, L), 120, 4) * 6
    e = (1 - np.exp(-tt * 30)) * np.exp(-tt * 3.0 / dur * 2)
    s = np.sin(2 * np.pi * np.cumsum(sub * (1 - 0.4 * tt / dur)) / SR)
    return g * e * (n + s * 0.8)
add(rumble(3.0, 0.9, 42), 9.66, 1.0)      # "se cumplió"
add(rumble(2.8, 0.75), 29.70)            # 7.2
add(rumble(3.0, 0.85), 30.78)            # 7.5
add(rumble(2.2, 0.45), 51.94)            # sismo (suelo)

# ---------------- tick tock 32.3 - 34.9
for k, at in enumerate(np.arange(32.28, 34.9, 0.27)):
    L = int(0.05 * SR); tt = np.arange(L) / SR
    f = 2100 if k % 2 == 0 else 1600
    add(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 140) + bp(rng.normal(0, 1, L), 2000, 6000) * np.exp(-tt * 250) * 0.5, at, 0.22)

# ---------------- whooshes
def whoosh(dur=0.55):
    L = int(dur * SR); tt = np.arange(L) / SR
    n = rng.normal(0, 1, L)
    lo = bp(n, 300, 1200); hi = bp(n, 1500, 5000)
    x = tt / dur
    mix = lo * (1 - x) + hi * x
    e = np.sin(np.pi * x) ** 2
    return mix * e
for tb in (10.9, 13.75, 17.85, 21.0, 25.65, 41.5, 55.25, 57.0, 66.85, 69.35):
    add(whoosh(), tb - 0.3, 0.2)
# soft glitch blips on glitch transitions
for tb in (10.9, 25.65, 41.5, 57.0, 66.85):
    L = int(0.12 * SR); tt = np.arange(L) / SR
    add(np.sign(np.sin(2 * np.pi * 220 * tt)) * np.exp(-tt * 30) * (rng.random(L) > 0.3), tb - 0.05, 0.03)
# pops for big numbers
for at in (38.25, 40.5, 21.06, 21.6):
    L = int(0.2 * SR); tt = np.arange(L) / SR
    add(np.sin(2 * np.pi * (90 - 40 * tt) * tt * 2) * np.exp(-tt * 18), at, 0.35)

import sys
mix = (music if "--sin-musica" not in sys.argv else 0) + sfx
mix *= np.clip((DUR - t) / 0.15, 0, 1)
mix = np.tanh(mix * 1.1) / 1.1
st = np.stack([mix, mix], 1)
with wave.open(('work/sfx.wav' if '--sin-musica' in sys.argv else 'work/bed.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
print('ok', np.abs(music).max(), np.abs(sfx).max())
