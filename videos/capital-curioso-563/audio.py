import json, numpy as np, subprocess, pyloudnorm as pyln
from scipy.signal import butter, sosfilt
S = '/tmp/claude-0/s/503159345244/scratchpad/w'
SR = 48000
DUR = 61.39
N = int(DUR * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(5)

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)

# ---------------- music: dark drone in D minor, slow pulse, sparse piano-like tones
mus = np.zeros((N, 2))
def pad(freq, amp, det=0.15):
    o = np.zeros(N)
    for d in (-det, 0, det):
        ph = rng.uniform(0, 6.28)
        o += np.sin(2 * np.pi * (freq + d) * t + ph) + 0.35 * np.sin(2 * np.pi * 2 * (freq + d) * t + ph)
    return o * amp
chords = [(36.71, 73.42, 87.31, 110.0), (34.65, 69.3, 87.31, 103.83), (29.14, 58.27, 87.31, 116.54), (32.70, 65.41, 98.0, 116.54)]
seg = 8.0
for i in range(int(DUR / seg) + 1):
    f = chords[i % 4]
    env_ = np.clip(1 - np.abs((t - (i * seg + seg / 2)) / (seg * 0.75)), 0, 1) ** 1.2
    if env_.max() == 0: continue
    for k, fr in enumerate(f):
        x = pad(fr, 0.25 if k == 0 else 0.12) * env_
        mus[:, 0] += x * (1 if k % 2 == 0 else 0.8)
        mus[:, 1] += x * (0.8 if k % 2 == 0 else 1)
# filtered noise wind
wind = lp(rng.normal(0, 1, N), 400) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 11)) * 0.25
mus[:, 0] += wind; mus[:, 1] += np.roll(wind, 900)
# heartbeat pulse every ~1.1 s
beat = np.zeros(N)
for bt in np.arange(1.0, DUR, 1.1):
    for off, a in ((0, 1.0), (0.22, 0.6)):
        i0 = int((bt + off) * SR); n = int(0.25 * SR)
        if i0 + n >= N: continue
        tt = np.arange(n) / SR
        beat[i0:i0 + n] += np.sin(2 * np.pi * (55 - 20 * tt / 0.25) * tt) * np.exp(-tt * 18) * a
mus += beat[:, None] * 0.6
# sparse high tones
for k, bt in enumerate(np.arange(3.0, DUR - 2, 4.0)):
    fr = [587.3, 523.25, 440.0, 466.16][k % 4]
    i0 = int(bt * SR); n = int(2.5 * SR)
    tt = np.arange(min(n, N - i0)) / SR
    tone = (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * fr * 2.01 * tt)) * np.exp(-tt * 1.6) * 0.08
    mus[i0:i0 + len(tt), k % 2] += tone; mus[i0:i0 + len(tt), 1 - k % 2] += tone * 0.6
mus = hp(mus.T, 28).T
# fades: in 1s, out ending before closing
fade = np.clip(t / 1.0, 0, 1) * np.clip((DUR - 0.05 - t) / 2.0, 0, 1)
mus *= fade[:, None]

# ---------------- sfx
sfx = np.zeros((N, 2))
def put(sig, at, pan=0.0):
    i0 = int(at * SR); n = min(len(sig), N - i0)
    if n <= 0: return
    sfx[i0:i0 + n, 0] += sig[:n] * (1 - max(0, pan)); sfx[i0:i0 + n, 1] += sig[:n] * (1 + min(0, pan))
def whoosh(d=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    # sweeping band via mixing two filtered versions
    lo = bp(no, 200, 900); hi = bp(no, 900, 4000)
    m = tt / d
    sig = lo * (1 - m) + hi * m
    e = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2
    return sig * e * 0.6
def beep():
    n = int(0.22 * SR); tt = np.arange(n) / SR
    e = np.minimum(1, tt / 0.01) * np.exp(-tt * 14)
    return np.sin(2 * np.pi * 1180 * tt) * e * 0.35
def impact():
    n = int(0.9 * SR); tt = np.arange(n) / SR
    f = 62 * np.exp(-tt * 2.2) + 32
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = np.minimum(1, tt / 0.004) * np.exp(-tt * 4.5)
    click = lp(rng.normal(0, 1, n), 1500) * np.exp(-tt * 60) * 0.5
    sig = np.sin(ph) * e + click
    sig[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))
    return sig
for a in (0.05, 7.6, 34.6, 43.7, 48.9, 57.3):
    put(whoosh(1.3), a)
for a in (10.4, 38.9, 44.3):
    put(beep(), a)
for a in (1.08, 24.35, 30.85, 41.45, 47.9):
    put(impact(), a)

# ---------------- loudness targets
meter = pyln.Meter(SR)
from scipy.io import wavfile
def lufs(x): return meter.integrated_loudness(x)
mus *= 10 ** ((-34 - lufs(mus)) / 20)
sfx *= 10 ** ((-32 - lufs(sfx)) / 20)
# ducking: -6 dB while narrator speaks (from word timings)
W = json.load(open(f'{S}/words.json'))
act = np.zeros(N)
for w, s, e in W:
    act[int(max(0, s - 0.15) * SR):int(min(DUR, e + 0.25) * SR)] = 1
# smooth
k = int(0.12 * SR)
act = np.convolve(act, np.ones(k) / k, mode='same')
g = 10 ** (-6 * np.clip(act, 0, 1) / 20)
mus *= g[:, None]
print('music LUFS (ducked):', lufs(mus), 'sfx LUFS:', lufs(sfx))
wavfile.write(f'{S}/music.wav', SR, mus.astype(np.float32))
wavfile.write(f'{S}/sfx.wav', SR, sfx.astype(np.float32))
