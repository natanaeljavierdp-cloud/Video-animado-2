# Música (procedural, libre de derechos: generada aquí) + efectos sutiles.
# La voz NO se procesa aquí: sólo se le cambia el volumen en mix.sh.
import numpy as np, wave, sys, os

SR = 48000
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 60.25
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
N = int(SR * DUR)
rng = np.random.default_rng(21)
t = np.arange(N) / SR

def write(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()

def onepole(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x)

try:
    import scipy  # noqa
except ImportError:
    os.system(sys.executable + ' -m pip install -q scipy')
from scipy.signal import lfilter, fftconvolve, butter, sosfilt

def bp(x, lo, hi, order=2):
    sos = butter(order, [lo, hi], btype='band', fs=SR, output='sos')
    return sosfilt(sos, x)
def lp(x, fc, order=2):
    return sosfilt(butter(order, fc, btype='low', fs=SR, output='sos'), x)
def hp(x, fc, order=2):
    return sosfilt(butter(order, fc, btype='high', fs=SR, output='sos'), x)

def midi(n):
    return 440 * 2 ** ((n - 69) / 12)

# ------------------------------------------------------------------ música cálida
BPM = 92
beat = 60 / BPM
bar = 4 * beat
prog = [  # (raíz, notas del acorde) — F maj7, C add9, A m7, G sus
    (41, [53, 57, 60, 64]),
    (48, [55, 60, 62, 64]),
    (45, [57, 60, 64, 67]),
    (43, [55, 59, 62, 67]),
]
L = np.zeros(N); R = np.zeros(N)
nbars = int(DUR / bar) + 2
env_cache = {}
for b in range(nbars):
    root, notes = prog[b % 4]
    s0 = int(b * bar * SR); s1 = min(N, int((b + 1) * bar * SR + 0.6 * SR))
    if s0 >= N:
        break
    n = s1 - s0
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (n / SR - tt) / 0.6))
    pad = np.zeros(n)
    for k, m in enumerate(notes):
        f = midi(m)
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            ph = rng.random() * 6.28
            # onda suave (seno + armónicos tenues)
            pad += (np.sin(2 * np.pi * ff * tt + ph) + 0.25 * np.sin(4 * np.pi * ff * tt + ph) + 0.08 * np.sin(6 * np.pi * ff * tt)) / 3
    pad *= env * 0.11
    bass = np.sin(2 * np.pi * midi(root) * tt) * env * 0.16
    pan = 0.5 + 0.1 * np.sin(b)
    L[s0:s1] += pad * (1.1 - pan) + bass
    R[s0:s1] += pad * (0.9 + pan * 0.2) + bass
    # arpegio pulsado (tipo kalimba)
    arp = notes + [notes[1] + 12, notes[2] + 12]
    for i in range(8):
        st = int((b * bar + i * beat / 2) * SR)
        if st >= N:
            break
        m = arp[(i * 3 + b) % len(arp)] + 12
        ln = int(1.2 * SR); ln = min(ln, N - st)
        tt2 = np.arange(ln) / SR
        f = midi(m)
        note = (np.sin(2 * np.pi * f * tt2) + 0.3 * np.sin(2 * np.pi * 2 * f * tt2) * np.exp(-tt2 * 9)) * np.exp(-tt2 * 4.2)
        note *= np.minimum(1, tt2 / 0.004) * 0.075 * (0.8 + 0.2 * rng.random())
        p = 0.5 + 0.35 * np.sin(i * 1.7 + b)
        L[st:st + ln] += note * (1 - p) * 1.4
        R[st:st + ln] += note * p * 1.4
# cola de reverberación (sólo en la música)
irn = int(2.2 * SR)
ir_t = np.arange(irn) / SR
irL = rng.standard_normal(irn) * np.exp(-ir_t * 2.6); irR = rng.standard_normal(irn) * np.exp(-ir_t * 2.6)
irL = lp(irL, 5000); irR = lp(irR, 5000)
irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
L = L + 0.35 * fftconvolve(L, irL)[:N]
R = R + 0.35 * fftconvolve(R, irR)[:N]
music = np.stack([L, R], 1)
music = lp(music.T, 9000).T
fin = np.minimum(1, t / 1.5) * (1 - np.clip((t - (DUR - 1.4)) / 1.4, 0, 1))
music *= fin[:, None]
music /= np.abs(music).max() * 1.05
write(os.path.join(OUT, 'music.wav'), music)

# ------------------------------------------------------------------ efectos
sfx = np.zeros((N, 2))
def place(x, at, gain=1.0, pan=0.5):
    s = int(at * SR)
    if s >= N:
        return
    x = x[:N - s]
    sfx[s:s + len(x), 0] += x * gain * (1 - pan) * 2 * 0.5 ** 0.5
    sfx[s:s + len(x), 1] += x * gain * pan * 2 * 0.5 ** 0.5

def env_ad(n, a, d):
    tt = np.arange(n) / SR
    return np.minimum(1, tt / a) * np.exp(-tt / d)

def shower(a, b):
    n = int((b - a) * SR)
    tt = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 1200, 9000) * 0.6 + bp(rng.standard_normal(n), 300, 1500) * 0.25
    # chapoteo granulado
    x *= 0.8 + 0.2 * lp(np.abs(rng.standard_normal(n)), 30)
    e = np.minimum(1, tt / 0.5) * np.minimum(1, (n / SR - tt) / 0.5)
    return x * e

def bubbles(a, b, rate=7):
    n = int((b - a) * SR)
    x = np.zeros(n)
    k = int((b - a) * rate)
    for i in range(k):
        st = int(rng.random() * (n - SR // 5))
        ln = int(SR * rng.uniform(0.03, 0.08))
        tt = np.arange(ln) / SR
        f0 = rng.uniform(500, 1300)
        f = f0 * (1 + 2.5 * tt / tt[-1])
        x[st:st + ln] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 45) * rng.uniform(0.4, 1)
    tt = np.arange(n) / SR
    e = np.minimum(1, tt / 0.8) * np.minimum(1, (n / SR - tt) / 0.8)
    return x * e

def click():
    n = int(0.06 * SR)
    tt = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 2500) * np.exp(-tt * 180) + np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 90) * 0.5
    x2 = np.zeros(int(0.09 * SR)); x2[:n] += x; x2[int(0.03 * SR):int(0.03 * SR) + n] += x * 0.5
    return x2

def tick():
    n = int(0.03 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 3200 * tt) * np.exp(-tt * 220) + hp(rng.standard_normal(n), 4000) * np.exp(-tt * 300) * 0.4

def whoosh(d=0.9, up=True):
    n = int(d * SR); tt = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n)
    # barrido de filtro por bloques
    blk = 512
    for i in range(0, n, blk):
        u = i / n
        fc = 300 + (2800 if up else 1800) * np.sin(np.pi * u) ** 1.5
        seg = x[max(0, i - 2048):i + blk]
        y = bp(seg, max(80, fc * 0.5), min(20000, fc * 1.6))
        out[i:i + blk] = y[-len(out[i:i + blk]):]
    e = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2
    return out * e

def pop():
    n = int(0.25 * SR); tt = np.arange(n) / SR
    f = 180 + 600 * np.exp(-tt * 30)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 18)
    x += hp(rng.standard_normal(n), 1500) * np.exp(-tt * 120) * 0.4
    return x

def sparkle():
    n = int(0.5 * SR); tt = np.arange(n) / SR
    x = np.zeros(n)
    for f in (2093, 2637, 3136, 4186):
        x += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9)
    return x * 0.25

place(shower(0.9, 7.9), 0.9, 0.55, 0.7)
place(shower(29.7, 33.2), 29.7, 0.45, 0.65)
for k in range(int((7.6 - 4.35) / 0.18)):
    place(tick(), 4.35 + k * 0.18, 0.45, 0.35)
place(whoosh(1.1), 7.85, 1.0)
place(whoosh(0.7, False), 12.85, 0.6)
place(bubbles(17.6, 28.5, 7), 17.6, 0.45, 0.55)
place(bubbles(33.0, 38.5, 5), 33.0, 0.35, 0.4)
place(click(), 39.84, 0.6, 0.6)
place(click(), 43.42, 1.0, 0.6)
place(click(), 45.95, 1.0, 0.6)
place(sparkle(), 51.9, 0.5, 0.5)
place(whoosh(1.0), 53.45, 0.8)
place(pop(), 57.08, 1.2)
sfx /= np.abs(sfx).max() * 1.05
write(os.path.join(OUT, 'sfx.wav'), sfx)
print('ok')
