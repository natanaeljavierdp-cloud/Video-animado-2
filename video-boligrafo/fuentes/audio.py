import numpy as np, wave
from scipy.signal import butter, sosfilt
SR = 44100
DUR = 60.79
N = int(DUR * SR)
rng = np.random.default_rng(3)
def env_adsr(n, a, d):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
    return e
def note(f, dur, amp, decay=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t/0.1) + 0.12*np.sin(2*np.pi*4*f*t)*np.exp(-t/0.05)
    return amp * s * env_adsr(n, 0.004, decay)
def add(buf, sig, t):
    i = int(t * SR); j = min(len(buf), i + len(sig))
    if i < len(buf): buf[i:j] += sig[:j-i]
mus = np.zeros(N)
bpm = 100; beat = 60 / bpm
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
prog = [(60, [60, 64, 67]), (55, [55, 59, 62]), (57, [57, 60, 64]), (53, [53, 57, 60])]
mel_pat = [0, 2, 1, 2, 0, 1, 2, 1]
t = 0.0; bar = 0
while t < DUR:
    root, ch = prog[bar % 4]
    add(mus, note(mid(root - 12), beat * 4, 0.22, 0.9), t)
    add(mus, note(mid(root - 12), beat * 2, 0.15, 0.5), t + beat * 2)
    for k in range(8):
        tt = t + k * beat / 2
        m = ch[mel_pat[k]] + 12
        add(mus, note(mid(m), beat, 0.10 if k % 2 else 0.14, 0.22), tt)
    for k in range(8):
        n = int(0.04 * SR)
        hh = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / 0.012) * (0.05 if k % 2 else 0.025)
        add(mus, hh, t + k * beat / 2)
    if bar % 2 == 1:
        add(mus, note(mid(ch[2] + 24), beat * 1.5, 0.05, 0.5), t + beat * 3)
    t += beat * 4; bar += 1
sos = butter(2, 6000, 'low', fs=SR, output='sos'); mus = sosfilt(sos, mus)
tt = np.arange(N) / SR
mus *= np.clip(tt / 0.8, 0, 1) * np.clip((DUR - tt) / 1.2, 0, 1)
mus = mus / np.abs(mus).max() * 0.12   # quiet bed

fx = np.zeros(N)
def bandnoise(dur, f0, f1, q=2.0):
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n)
    blk = 512
    for i in range(0, n, blk):
        f = f0 + (f1 - f0) * i / n
        lo, hi = max(40, f / q), min(SR/2 - 100, f * q)
        sos = butter(2, [lo, hi], 'band', fs=SR, output='sos')
        out[i:i+blk] = sosfilt(sos, x[max(0, i-2048):i+blk])[-len(x[i:i+blk]):]
    return out
def whoosh(t, dur, amp, f0=300, f1=2500):
    s = bandnoise(dur, f0, f1); n = len(s); e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    add(fx, s / np.abs(s).max() * e * amp, t)
def pop(t, amp, f0=900, f1=220, dur=0.13):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (tt / dur); ph = 2 * np.pi * np.cumsum(f) / SR
    add(fx, amp * np.sin(ph) * np.exp(-tt / 0.04) * np.minimum(1, tt / 0.002), t)
def click(t, amp):
    n = int(0.05 * SR); tt = np.arange(n) / SR
    s = rng.standard_normal(n) * np.exp(-tt / 0.003) + 0.8 * np.sin(2*np.pi*2400*tt) * np.exp(-tt / 0.008)
    sos = butter(2, 1500, 'high', fs=SR, output='sos'); s = sosfilt(sos, s)
    add(fx, amp * s / np.abs(s).max(), t)
    add(fx, 0.6 * amp * s / np.abs(s).max(), t + 0.035)
def scribble(t0, t1, amp, rate=7.0):
    n = int((t1 - t0) * SR); x = rng.standard_normal(n)
    sos = butter(2, [2500, 9000], 'band', fs=SR, output='sos'); x = sosfilt(sos, x)
    tt = np.arange(n) / SR
    m = 0.55 + 0.45 * np.abs(np.sin(np.pi * rate * tt + 0.7 * np.sin(2 * np.pi * 1.3 * tt)))
    e = np.clip(tt / 0.08, 0, 1) * np.clip((t1 - t0 - tt) / 0.1, 0, 1)
    add(fx, amp * x / np.abs(x).max() * m * e, t0)
whoosh(3.05, 1.1, 0.45)
whoosh(40.85, 0.9, 0.18, 400, 1800)
whoosh(48.15, 0.9, 0.18, 300, 1500)
whoosh(49.4, 0.8, 0.15, 250, 1200)
for tp in (16.55, 33.25, 37.6, 51.6):
    pop(tp, 0.22, 1200, 500, 0.09)
pop(57.72, 0.5)
click(58.30, 0.55)
scribble(0.12, 2.35, 0.16, 6)
scribble(27.6, 35.2, 0.08, 2.5)
scribble(50.3, 55.45, 0.12, 5)
mix = mus + fx
w = wave.open('bed.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print('ok', np.abs(mix).max())
