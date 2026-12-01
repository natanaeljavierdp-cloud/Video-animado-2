import sys, os, math, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tl
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
T = tl.NFR / tl.FPS
N = int(T * SR)
rng = np.random.default_rng(3)

# voice
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'voz.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                     capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
v = np.zeros(N); v[:min(N, len(voice))] = voice[:N]
v *= 0.89 / max(1e-6, np.abs(v).max())

# ---------------- music (synth, original)
bpm = 108; beat = 60 / bpm
def note(f, dur, amp, kind='pluck'):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == 'pluck':
        s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t)
        env = np.exp(-t * 7.0) * np.minimum(1, t * 400)
    elif kind == 'bass':
        s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t)
        env = np.exp(-t * 3.0) * np.minimum(1, t * 200)
    elif kind == 'pad':
        s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t)
        env = np.minimum(1, t * 3) * np.minimum(1, (dur - t) * 3)
    return s * env * amp
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
mus = np.zeros(N + SR * 4)
prog = [(60, [0, 4, 7]), (55, [0, 4, 7]), (57, [0, 3, 7]), (53, [0, 4, 7])]  # C G Am F
mel_pat = [0, 2, 1, 2, 0, 2, 1, 2]
bar = 4 * beat
nb = int(T / bar) + 2
for b in range(nb):
    root, ch = prog[b % 4]
    t0 = b * bar
    # bass
    for k in (0, 2):
        i = int((t0 + k * beat) * SR); s = note(mtof(root - 24 + (7 if k == 2 else 0)), beat * 1.8, 0.5, 'bass')
        mus[i:i + len(s)] += s[:len(mus) - i]
    # pad
    for iv in ch:
        i = int(t0 * SR); s = note(mtof(root + iv), bar, 0.07, 'pad'); mus[i:i + len(s)] += s[:len(mus) - i]
    # arpeggio plucks (8ths)
    for k in range(8):
        iv = ch[mel_pat[k]] + (12 if (k == 5 and b % 2) else 0)
        i = int((t0 + k * beat / 2) * SR); s = note(mtof(root + 12 + iv), 0.5, 0.22 if k % 2 == 0 else 0.15)
        mus[i:i + len(s)] += s[:len(mus) - i]
    # soft shaker on offbeats
    for k in range(8):
        if k % 2 == 1:
            n = int(0.05 * SR); nz = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 80)
            nz = np.diff(np.concatenate([[0], nz]))  # high-pass-ish
            i = int((t0 + k * beat / 2) * SR); mus[i:i + n] += 0.05 * nz[:len(mus) - i]
mus = mus[:N]
mus /= np.abs(mus).max()
# fades + ducking
tt = np.arange(N) / SR
mus *= np.minimum(1, tt / 0.6) * np.clip((T - 0.15 - tt) / 0.7, 0, 1)
venv = np.convolve(np.abs(v), np.ones(2400) / 2400, mode='same')
duck = 1 - 0.35 * np.clip(venv / 0.08, 0, 1)
mus *= duck

# ---------------- sfx
sfx = np.zeros(N)
def add(sig, t, amp=1.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    m = min(len(sig), N - i); sfx[i:i + m] += sig[:m] * amp
def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for k in range(len(x)):
        acc += a * (x[k] - acc); y[k] = acc
    return y
def whoosh(dur=0.7, up=True):
    n = int(dur * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    # time-varying lowpass via moving cutoff
    a = np.linspace(0.02, 0.35, n) if up else np.linspace(0.35, 0.02, n)
    y = np.zeros(n); acc = 0.0
    for k in range(n):
        acc += a[k] * (nz[k] - acc); y[k] = acc
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return y * env / (np.abs(y).max() + 1e-9)
def popsnd():
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 25) + 220
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 28) * np.minimum(1, t * 2000)
def click(soft=1.0):
    n = int(0.03 * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    nz = np.diff(np.concatenate([[0], nz]))
    s = nz * np.exp(-t * 400) * 0.6 + np.sin(2 * np.pi * (2300 + rng.uniform(-200, 200)) * t) * np.exp(-t * 220)
    s += 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 300)
    return s * soft
def thud():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 110 * t) * np.exp(-t * 22) + 0.4 * click()[:1].sum() * 0) + 0.6 * np.pad(click(), (0, n - int(0.03 * SR)))

for tw, amp, dur in [(3.45, 0.55, 0.8), (50.65, 0.45, 0.6), (16.0, 0.18, 0.6), (19.15, 0.2, 0.7), (24.2, 0.2, 0.8), (42.75, 0.12, 0.6)]:
    add(whoosh(dur), tw, amp)
for tp, amp in [(5.95, 0.35), (8.4, 0.35), (51.3, 0.6), (13.4, 0.2), (20.1, 0.25)]:
    add(popsnd(), tp, amp)

# zipper teeth crossings (lock/unlock) from slider motion
step = 1 / 2000
allteeth = [tl.tooth_s(sg, i) - tl.ULOCK for sg in (-1, 1) for i in range(tl.NT)]
t = 0.0; prev = tl.zs_of(0)
skip = [(20.8, 21.8), (50.8, 51.05)]
while t < T:
    t += step; z = tl.zs_of(t)
    if z != prev and not any(a <= t <= b for a, b in skip):
        speed = abs(z - prev) / step
        for thr in allteeth:
            if min(prev, z) < thr <= max(prev, z):
                slow = speed < 2.0
                if slow:
                    amp = 0.55 if z > prev else 0.35
                    if t < 25.0 or (t > 34.4 and t < 35.0): amp *= 0.6
                else:
                    amp = 0.22
                add(click(), t, amp)
    prev = z
# zipper buzz texture during fast zips
for a, b in [(1.15, 2.0), (40.35, 41.2), (42.75, 43.95), (51.5, 52.25)]:
    n = int((b - a) * SR); tt2 = np.arange(n) / SR
    nz = rng.standard_normal(n); nz = np.diff(np.concatenate([[0], nz]))
    env = np.sin(np.pi * tt2 / (b - a)) ** 0.7 * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * tt2) ** 2)
    add(nz * env * 0.08, a)
add(thud(), 41.2, 0.5); add(thud(), 43.95, 0.5); add(thud(), 2.0, 0.25); add(thud(), 52.25, 0.3)

sfx *= np.clip((T - 0.1 - tt) / 0.6, 0, 1)
mix = v * 1.0 + mus * 0.10 + sfx * 0.55
mix *= 0.97 / max(1.0, np.abs(mix).max())
st = np.stack([mix, mix], 1)
st = (np.clip(st, -1, 1) * 32767).astype(np.int16)
with wave.open(os.path.join(HERE, 'mix.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print('ok', T, np.abs(mix).max())
