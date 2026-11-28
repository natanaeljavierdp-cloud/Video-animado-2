# Música de suspenso + efectos sintetizados (100% originales, sin derechos de terceros) y mezcla final.
import numpy as np, subprocess, sys, wave
SR = 48000
VOICE = sys.argv[1]; OUT = sys.argv[2]
VDUR = 78.03; TAIL = 3.5; TOTAL = VDUR + TAIL
N = int(TOTAL * SR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR

def db(x): return 10 ** (x / 20)
def lp(x, a):  # one-pole lowpass, a in (0,1)
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)
try:
    from scipy.signal import lfilter, butter, sosfilt
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "scipy"]); from scipy.signal import lfilter, butter, sosfilt
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lpf(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hpf(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def env(a, d, n): # attack/decay exp envelope
    e = np.exp(-np.arange(n) / (d * SR)); k = int(a * SR)
    if k > 0: e[:k] *= np.linspace(0, 1, k)
    return e
def saw(f, tt, ph=0): return 2 * ((f * tt + ph) % 1) - 1
def midi(m): return 440 * 2 ** ((m - 69) / 12)
def ramp(points):  # piecewise linear automation in dB -> gain
    xs, ys = zip(*points); return db(np.interp(t, xs, ys))

GIRO = 56.18
# ---------------- MÚSICA ----------------
L = np.zeros(N); R = np.zeros(N)
# 1) Drone grave D (D1 + D2) con sierra desafinada filtrada
dr = np.zeros(N)
for f, a in [(midi(26), 1), (midi(26) * 1.004, .8), (midi(38), .6), (midi(38) * .997, .5), (midi(45), .25)]:
    dr += a * saw(f, t, rng.random())
dr = lpf(dr, 260, 4) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))
dr *= ramp([(0, -14), (2, -6), (GIRO, -6), (GIRO + 2, -2), (VDUR, -2), (TOTAL, -40)])
# 2) Pad tenso (Dm(add9) / Bb) con trémolo
pad = np.zeros(N)
chord_a = [62, 65, 69, 76]; chord_b = [58, 62, 65, 72]
sec = (t // 8).astype(int) % 2
for i in range(4):
    fa, fb = midi(chord_a[i]), midi(chord_b[i])
    pa = saw(fa, t, .1 * i) + saw(fa * 1.003, t, .3 * i)
    pb = saw(fb, t, .2 * i) + saw(fb * 1.003, t, .4 * i)
    pad += np.where(sec == 0, pa, pb)
pad = lpf(pad, 1400, 2) * (0.7 + 0.3 * np.sin(2 * np.pi * 5.5 * t))
pad *= ramp([(0, -60), (8, -60), (12, -20), (GIRO, -18), (GIRO + 3, -12), (VDUR, -12), (TOTAL, -50)])
# 3) Pulso tipo latido (70 bpm) desde la reforma
pulse = np.zeros(N); beat = 60 / 70
for k, bt in enumerate(np.arange(8.2, VDUR + 1.5, beat)):
    for off, amp in [(0, 1), (0.22, .6)]:
        s0 = int((bt + off) * SR); n = int(.35 * SR)
        if s0 + n >= N: continue
        tt = np.arange(n) / SR
        f = 55 * np.exp(-tt * 6) + 38
        pulse[s0:s0 + n] += amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(.004, .12, n)
pulse *= ramp([(0, -60), (8, -60), (9, -4), (GIRO, -4), (GIRO + 1, 0), (VDUR, 0), (TOTAL, -40)])
# 4) Ostinato agudo (pluck) que entra en el giro final
ost = np.zeros(N); notes = [74, 77, 81, 82, 81, 77]; step = beat / 4
for k, st in enumerate(np.arange(GIRO, VDUR + 1, step)):
    s0 = int(st * SR); n = int(.4 * SR)
    if s0 + n >= N: break
    tt = np.arange(n) / SR; f = midi(notes[k % 6])
    ost[s0:s0 + n] += (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * env(.002, .09, n)
ost *= ramp([(0, -80), (GIRO - .1, -80), (GIRO, -16), (VDUR, -10), (TOTAL, -50)])
mus_m = dr * .5 + pad * .18 + pulse * .55
L = mus_m + ost * .6; R = mus_m + np.roll(ost, int(.012 * SR)) * .6
music = np.stack([L, R], 1)

# ---------------- EFECTOS ----------------
def whoosh(d=.7):
    n = int(d * SR); x = rng.standard_normal(n); tt = np.linspace(0, 1, n)
    out = np.zeros(n); seg = 256
    for i in range(0, n, seg):  # barrido de banda
        fc = 300 + 4200 * np.sin(np.pi * tt[i]) ** 2
        out[i:i + seg] = bp(x[max(0, i - 2048):i + seg], fc * .6, min(fc * 1.6, 20000), 2)[-len(x[i:i + seg]):]
    return out * np.sin(np.pi * tt) ** 1.5 * 1.8
def boom():
    n = int(2.2 * SR); tt = np.arange(n) / SR
    f = 32 + 70 * np.exp(-tt * 9)
    b = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(.003, .7, n)
    hit = lpf(rng.standard_normal(n), 900) * env(.001, .06, n) * .8
    tail = lpf(rng.standard_normal(n), 180) * env(.05, .9, n) * .5
    return np.tanh((b + hit + tail) * 1.6) * .9
def tick(hi=True):
    n = int(.05 * SR); x = rng.standard_normal(n) * env(.0005, .006, n)
    return bp(x, 2500 if hi else 1700, 6000 if hi else 4200) * 3
def key():
    n = int(.09 * SR); x = rng.standard_normal(n) * env(.0005, .01, n)
    return (bp(x, 1200, 5000) * 2.4 + lpf(rng.standard_normal(n), 300) * env(.0005, .02, n) * .8)
def ding():
    n = int(.8 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2200 * tt) + .4 * np.sin(2 * np.pi * 3300 * tt)) * env(.001, .25, n) * .35
def riser(d):
    n = int(d * SR); tt = np.linspace(0, 1, n)
    nz = hpf(rng.standard_normal(n), 800) * tt ** 3
    tone = np.sin(2 * np.pi * np.cumsum(200 + 600 * tt ** 2) / SR) * tt ** 2 * .4
    return (nz * .5 + tone)

fx = np.zeros((N, 2))
def put(sig, at, gain_db=0, pan=0):
    s0 = int(at * SR); s1 = min(N, s0 + len(sig)); sig = sig[:s1 - s0] * db(gain_db)
    fx[s0:s1, 0] += sig * (1 - max(0, pan)); fx[s0:s1, 1] += sig * (1 + min(0, pan))

import json
cues = json.load(open(sys.argv[3]))
for w in cues["whoosh"]: put(whoosh(), w - .35, -9)
for b in cues["boom"]: put(boom(), b, -5)
for a, b in cues["tick"]:
    for k, tt_ in enumerate(np.arange(a, b, .5)): put(tick(k % 2 == 0), tt_, -14, .3 if k % 2 else -.3)
for a, b, nk in cues["type"]:
    for tt_ in np.sort(a + rng.random(nk) * (b - a)): put(key(), tt_, -15)
for d in cues.get("ding", []): put(ding(), d, -16)
for a, d in cues.get("riser", []): put(riser(d), a, -16)

# ---------------- MEZCLA ----------------
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOICE, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
v = np.zeros(N); v[:len(voice)] = voice[:N]
def rms_db(x):
    blk = 4800; x = x[:len(x) // blk * blk].reshape(-1, blk) if x.ndim == 1 else x
    r = np.sqrt((x ** 2).mean(1)); r = r[r > 1e-3]; return 20 * np.log10(np.sqrt((r ** 2).mean()))
vdb = rms_db(v[:int(VDUR * SR)])
# Música medida en la parte "normal" (antes del giro): -20 dB bajo la voz
mdb = rms_db(music[int(10 * SR):int(GIRO * SR)].mean(1))
music *= db(vdb - 20 - mdb)
print("voice rms dB", round(vdb, 1), "music pre-giro dB", round(rms_db(music[int(10*SR):int(GIRO*SR)].mean(1)), 1),
      "music giro dB", round(rms_db(music[int(GIRO*SR)+SR:int(VDUR*SR)].mean(1)), 1))
fx *= (np.abs(v).max() * 0.85) / np.abs(fx).max()
mix = music + fx + np.stack([v, v], 1)
peak = np.abs(mix).max(); mix *= 0.97 / peak if peak > .97 else 1
mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2')
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("peak", peak, "dur", N / SR)
