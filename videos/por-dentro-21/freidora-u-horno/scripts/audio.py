import numpy as np, pyloudnorm as pyln, subprocess, scipy.signal as ss, json
W = '/tmp/claude-0/s/029444807890/scratchpad/w'
SR = 48000
TOTAL = 1373 / 24.0
N = int(TOTAL * SR)
rng = np.random.default_rng(5)
meter = pyln.Meter(SR)

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)

def lufs(x):
    return meter.integrated_loudness(x)

def to_lufs(x, target):
    pad = np.zeros((int(0.5 * SR), x.shape[1]))
    l = lufs(np.vstack([x, pad]))
    return x * 10 ** ((target - l) / 20)

def st(m):
    return np.stack([m, m], 1)

# ---------------- VOICE: only gain
v = load(W + '/voz.mp3')
vl = lufs(v)
voice = v * 10 ** ((-14 - vl) / 20)
print('voice lufs before', round(vl, 2), 'gain dB', round(-14 - vl, 2), 'peak after', round(20 * np.log10(np.abs(voice).max()), 2))
V = np.zeros((N, 2)); V[:len(voice)] = voice[:N]

# ---------------- MUSIC (own composition, synthesized)
bpm = 104; beat = 60 / bpm
t = np.arange(N) / SR
mus = np.zeros((N, 2))
def note(f, start, dur, amp, pan=0.0, kind='mallet'):
    i0 = int(start * SR); n = int(dur * SR)
    if i0 >= N: return
    n = min(n, N - i0)
    tt = np.arange(n) / SR
    if kind == 'mallet':
        w = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 18)
        env = np.exp(-tt * 5.5) * (1 - np.exp(-tt * 400))
    elif kind == 'bass':
        w = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
        env = np.exp(-tt * 3) * (1 - np.exp(-tt * 200))
    else:  # pad
        w = sum(np.sin(2 * np.pi * f * k * tt + k) / k for k in (1, 2, 3))
        a = min(0.4, dur / 3)
        env = np.minimum(1, tt / a) * np.minimum(1, (dur - tt) / a).clip(0)
    s = w * env * amp
    mus[i0:i0 + n, 0] += s * (1 - pan) / 1
    mus[i0:i0 + n, 1] += s * (1 + pan) / 1

def mtof(m): return 440 * 2 ** ((m - 69) / 12)
prog = [(60, [0, 4, 7]), (55, [0, 4, 7]), (57, [0, 3, 7]), (53, [0, 4, 7])]  # C G Am F
bar = 4 * beat
nb = int(TOTAL / bar) + 2
melody = [12, 16, 19, 16, 14, 12, 7, 9]
for b in range(nb):
    root, ch = prog[b % 4]
    t0 = b * bar
    # bass
    for q in (0, 2):
        note(mtof(root - 24), t0 + q * beat, beat * 1.8, 0.35, 0, 'bass')
    # pad
    for c in ch:
        note(mtof(root + c), t0, bar, 0.05, 0, 'pad')
    # arpeggio eighths
    pat = [0, 1, 2, 1, 0, 2, 1, 2]
    for k in range(8):
        c = ch[pat[k]] + (12 if k % 4 == 3 else 0)
        note(mtof(root + 12 + c), t0 + k * beat / 2, beat * 1.2, 0.16 if k % 2 == 0 else 0.11, -0.35 if k % 2 else 0.35)
    # small melodic hook every 2 bars
    if b % 2 == 1:
        for k, mm in enumerate(melody[:4] if (b // 2) % 2 == 0 else melody[4:]):
            note(mtof(root + 12 + mm), t0 + k * beat, beat * 0.9, 0.12, 0.1)
# shaker on offbeats
for k in range(int(TOTAL / (beat / 2))):
    if k % 2 == 1:
        i0 = int(k * beat / 2 * SR); n = int(0.06 * SR)
        if i0 + n < N:
            nz = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 60)
            mus[i0:i0 + n] += st(nz * 0.03)
b, a = ss.butter(2, 9000 / (SR / 2))
mus = ss.lfilter(b, a, mus, axis=0)
# fade in/out
fi = int(0.4 * SR); mus[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(2.6 * SR); mus[-fo:] *= np.linspace(1, 0, fo)[:, None]
mus = to_lufs(mus, -23.0)   # -9 dB relative to voice (-14)

# ducking (sidechain from voice)
env = np.abs(V).max(1)
win = int(0.02 * SR)
env = np.convolve(env, np.ones(win) / win, mode='same')
active = (env > 10 ** (-40 / 20)).astype(float)
g_target = np.where(active > 0, 10 ** (-6 / 20), 1.0)
g = np.empty(N); cur = 1.0
att = np.exp(-1 / (0.05 * SR)); rel = np.exp(-1 / (0.35 * SR))
# hold: keep ducked through short gaps (<250ms)
hold = int(0.25 * SR); last = -10 ** 9
for i in range(N):
    if g_target[i] < 1: last = i
    tgt = 10 ** (-6 / 20) if i - last < hold else 1.0
    c = att if tgt < cur else rel
    cur = tgt + (cur - tgt) * c
    g[i] = cur
mus *= g[:, None]

# ---------------- SFX (own synthesis)
def env_ad(n, a, d):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / a) * np.exp(-np.maximum(0, tt - a) / d)

def whoosh(dur=0.7):
    n = int(dur * SR); tt = np.arange(n) / SR
    nz = rng.standard_normal(n)
    fc = 300 + 3500 * np.sin(np.pi * tt / dur) ** 2
    out = np.zeros(n); y = 0.0
    for i in range(n):
        a = np.exp(-2 * np.pi * fc[i] / SR)
        y = (1 - a) * nz[i] + a * y
        out[i] = y
    out *= np.sin(np.pi * tt / dur) ** 2
    L = out * np.linspace(1.2, 0.6, n); R = out * np.linspace(0.6, 1.2, n)
    return np.stack([L, R], 1)

def fanhum(dur=1.4):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 70 + 60 * np.minimum(1, tt / 0.5)
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = sum(np.sin(k * ph) / k for k in range(1, 8))
    nz = ss.lfilter(*ss.butter(2, [600 / (SR / 2), 3000 / (SR / 2)], 'band'), rng.standard_normal(n))
    s = (0.6 * w + 0.5 * nz) * np.minimum(1, tt / 0.15) * np.minimum(1, (dur - tt) / 0.35)
    return st(s)

def sizzle(dur=1.5):
    n = int(dur * SR); tt = np.arange(n) / SR
    nz = ss.lfilter(*ss.butter(2, 3000 / (SR / 2), 'high'), rng.standard_normal(n)) * 0.25
    cr = np.zeros(n)
    for _ in range(int(dur * 90)):
        i = rng.integers(0, n - 200)
        cr[i:i + 120] += rng.standard_normal(120) * np.exp(-np.arange(120) / 25) * rng.uniform(0.3, 1)
    cr = ss.lfilter(*ss.butter(2, 2000 / (SR / 2), 'high'), cr)
    s = (nz + cr) * np.minimum(1, tt / 0.25) * np.minimum(1, (dur - tt) / 0.4)
    return np.stack([s, np.roll(s, 37)], 1)

def pop(dur=0.18, f0=900, f1=260):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 40)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 28)
    return st(s)

def click(dur=0.05):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 180) + rng.standard_normal(n) * np.exp(-tt * 900) * 0.5
    return st(s)

SFX = {k: f for k, f in (('whoosh', whoosh()), ('fan', fanhum()), ('sizzle', sizzle()), ('sizzle_long', sizzle(4.2)),
                         ('pop', pop()), ('click', click()))}
# each effect at -26 LUFS (-12 dB vs voice)
for k in SFX:
    SFX[k] = to_lufs(SFX[k], -26.0)
events = [(2.36, 'whoosh', 1.0), (6.2, 'whoosh', 0.6), (9.1, 'sizzle', 0.8), (10.98, 'fan', 1.0),
          (14.0, 'sizzle_long', 0.8), (23.3, 'sizzle', 0.7), (33.38, 'pop', 0.8), (33.94, 'click', 1.0),
          (38.52, 'pop', 0.7), (39.46, 'pop', 0.7), (40.24, 'pop', 0.7), (42.14, 'click', 1.0), (43.7, 'click', 1.0),
          (46.0, 'whoosh', 1.0), (48.4, 'pop', 1.0), (49.8, 'pop', 0.7)]
fx = np.zeros((N, 2))
for t0, k, gmul in events:
    s = SFX[k] * gmul; i0 = int(t0 * SR); n = min(len(s), N - i0)
    fx[i0:i0 + n] += s[:n]

mix = V + mus + fx
pk = np.abs(mix).max()
print('mix peak dB', round(20 * np.log10(pk), 2), 'voice lufs', round(lufs(V), 2), 'music lufs(ducked)', round(lufs(mus), 2))
if pk > 0.97:
    # never touch voice: reduce bed only where needed is complex; just scale bed
    print('WARNING peak high')
# no clipping/limiting: voice keeps pure gain only
mix.astype(np.float32).tofile(W + '/mix.f32')
print('ok', mix.shape)
