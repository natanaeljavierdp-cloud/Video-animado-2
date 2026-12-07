"""Música y efectos sintetizados (originales, libres de derechos) + voz. Salida: work/mix.wav (65.0 s)"""
import numpy as np, wave, subprocess, sys, os
from scipy.signal import lfilter, butter, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tl import *
D = '/tmp/claude-0/s/199535344599/scratchpad/sub'
SR = 48000; DUR = NF / FPS; N = int(SR * DUR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def add(sig, start, gain=1.0, pan=0.0, buf=None):
    i = int(start * SR)
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i)
    if n <= 0: return
    l, r = (L, R) if buf is None else buf
    l[i:i + n] += sig[:n] * gain * np.sqrt((1 - pan) / 2) * 1.414
    r[i:i + n] += sig[:n] * gain * np.sqrt((1 + pan) / 2) * 1.414
def lp(x, fc, o=2): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, f1, f2, o=2): return sosfilt(butter(o, [f1, f2], 'band', fs=SR, output='sos'), x)
def norm(x): return x / (np.abs(x).max() + 1e-9)
mf = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------------- música: pad submarino suave + pulso delicado (Am - F - C - G), 72 bpm
ML = np.zeros(N); MR = np.zeros(N)
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
bar = 60 / 72 * 4
nb = int(DUR / bar) + 2
tt_all = np.arange(N) / SR
for b in range(nb):
    ch = chords[b % 4]; st = b * bar
    n = int((bar + 1.5) * SR); tt = np.arange(n) / SR
    e = np.clip(tt / 1.2, 0, 1) * np.clip((bar + 1.5 - tt) / 1.5, 0, 1)
    for m in ch:
        f = mf(m - 12)
        s = sum(np.sin(2 * np.pi * f * (1 + d) * tt + d * 300) for d in (-0.004, 0, 0.004)) / 3
        add(lp(s, 1400) * e * 0.05, st, 1, -0.3, (ML, MR)); add(lp(s, 1400) * e * 0.05, st + 0.01, 1, 0.3, (ML, MR))
    # bajo
    s = np.sin(2 * np.pi * mf(ch[0] - 24) * tt) * np.exp(-tt * 0.8) * np.clip(tt / 0.05, 0, 1)
    add(s * 0.07 * (tt < bar), st, 1, 0, (ML, MR))
    # campanitas (arpegio) suaves
    for j in range(8):
        m = ch[j % 3] + 12 + (12 if j == 7 else 0)
        n2 = int(1.2 * SR); t2 = np.arange(n2) / SR
        s = (np.sin(2 * np.pi * mf(m) * t2) + 0.3 * np.sin(2 * np.pi * mf(m) * 2.01 * t2)) * np.exp(-t2 * 4) * 0.028
        add(s, st + j * bar / 8, 1, (j % 2 - 0.5) * 0.6, (ML, MR))
# "eco" submarino para la música
for buf in (ML, MR):
    d = int(0.37 * SR); tmp = buf.copy()
    for k in range(1, 4):
        tmp[d * k:] += buf[:-d * k] * (0.35 ** k)
    buf[:] = lp(tmp, 3500)
# más suave durante la parte oscura del sonar, se apaga al final
menv = 1 - 0.35 * np.array([win(x, 47.5, 55, 1, 1) for x in tt_all[::480]])
menv = np.interp(tt_all, tt_all[::480], menv)
menv *= np.clip((DUR - tt_all) / 1.0, 0, 1) * np.clip(tt_all / 0.3, 0, 1)
MUS_L = ML * menv; MUS_R = MR * menv

# ---------------- efectos
def boom():
    n = int(1.8 * SR); tt = np.arange(n) / SR
    f = 30 + 75 * np.exp(-tt * 13)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-tt * 2.3) + 0.5 * np.sin(ph * 2) * np.exp(-tt * 6)
    s += lp(rng.standard_normal(n), 800) * np.exp(-tt * 16) * 2.2
    return norm(s)
for ti in (2.62, 38.26, 46.0):
    add(boom(), ti, 0.85)

def whoosh(dur=1.4, up=True):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.standard_normal(n); out = np.zeros(n)
    env = np.sin(np.pi * tt / dur) ** 2
    for k in range(0, n, 2400):
        u = k / n; fc = 300 + 3800 * (np.sin(np.pi * u) ** 2)
        seg = x[k:k + 2400]
        out[k:k + 2400] = bp(seg, max(80, fc * 0.4), min(fc * 1.6, 20000), 1)
    return norm(lp(out, 6000) * env)
add(whoosh(1.5), 8.2, 0.55, -0.3); add(whoosh(1.3), 8.35, 0.3, 0.3)
add(whoosh(1.1), 22.85, 0.3, 0.2)
add(whoosh(1.0), 54.6, 0.3, -0.2)
add(whoosh(1.0), 58.45, 0.3, 0.2)
add(whoosh(2.0), 61.0, 0.25, 0.0)

def click(seed, bright=1.0):
    r = np.random.default_rng(seed); n = int(0.3 * SR); tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f0 * tt + r.random() * 6) * np.exp(-tt * d) for f0, d in
            ((r.uniform(2400, 3300), 36), (r.uniform(4700, 6000), 55), (r.uniform(900, 1400), 28), (r.uniform(7400, 8800) * bright, 80)))
    s += r.standard_normal(n) * np.exp(-tt * 380) * 1.6
    # golpe metálico grave
    s += 0.8 * np.sin(2 * np.pi * 160 * tt) * np.exp(-tt * 30)
    return norm(s)
SNAPS = [59.05, 59.2, 59.45, 59.6, 59.85, 60.0, 60.15, 60.3, 60.5, 60.65, 60.8, 60.9]
for k, ts in enumerate(SNAPS):
    add(click(k), ts, 0.5, ((k * 0.37) % 1 - 0.5) * 0.8)
for k, ts in enumerate([23.7, 23.95, 24.2]):
    add(click(20 + k), ts, 0.22, (k - 1) * 0.4)

def bubbles(dur, rate, seed):
    r = np.random.default_rng(seed); n = int(dur * SR); s = np.zeros(n)
    for _ in range(int(dur * rate)):
        i = r.integers(0, n - 4000); f0 = r.uniform(400, 1400); d = r.uniform(0.02, 0.06)
        m = int(d * SR); tt = np.arange(m) / SR
        s[i:i + m] += np.sin(2 * np.pi * f0 * (1 + 2.5 * tt / d) * tt) * np.exp(-tt / d * 4) * r.uniform(0.3, 1)
    return s / (np.abs(s).max() + 1e-9)
add(bubbles(3.4, 22, 1), 0.0, 0.32, -0.2)
add(bubbles(1.9, 18, 2), 3.9, 0.22, 0.2)
add(bubbles(1.3, 15, 3), 6.8, 0.2, 0.0)
add(bubbles(3.6, 26, 4), 24.5, 0.32, 0.2)
add(bubbles(3.8, 24, 5), 31.6, 0.3, -0.2)
add(bubbles(3.2, 14, 6), 55.2, 0.22, 0.1)
# siseo de agua entrando / aire soplando
def hiss(dur, fc1, fc2):
    n = int(dur * SR); tt = np.arange(n) / SR
    return norm(bp(rng.standard_normal(n), fc1, fc2)) * np.sin(np.pi * tt / dur) ** 0.7
add(hiss(3.2, 200, 1200), 25.6, 0.12)
add(hiss(3.6, 1500, 6000), 31.4, 0.1)

def ping():
    n = int(2.4 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1480 * tt) * np.exp(-tt * 2.2) * np.clip(tt / 0.01, 0, 1)
    s += 0.3 * np.sin(2 * np.pi * 2960 * tt) * np.exp(-tt * 4)
    return s
PINGS = [50.0, 51.25, 52.5, 53.75]
for tp in PINGS:
    add(ping(), tp, 0.24, 0.2)
    add(ping() * 0.35, tp + 0.55, 0.16, -0.4)     # eco
    add(ping() * 0.2, tp + 0.95, 0.12, 0.4)

def creak():
    n = int(2.4 * SR); tt = np.arange(n) / SR
    f = 55 + 18 * np.sin(2 * np.pi * 0.7 * tt) + 6 * rng.standard_normal(n).cumsum() / np.sqrt(np.arange(1, n + 1)) * 0
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sign(np.sin(ph)) * 0.4 + np.sin(ph)
    grains = (rng.random(n) < 0.004).astype(float)
    s *= 0.6 + 0.8 * lp(grains, 40) * 30
    s = lp(s, 600) * np.sin(np.pi * tt / 2.4) ** 1.5
    return norm(s)
add(creak(), 44.0, 0.45, 0.0)
add(creak()[::-1], 41.8, 0.2, -0.3)

# zumbido del motor (hélice) suave
n = int(1.4 * SR); tt = np.arange(n) / SR
mot = sum(np.sin(2 * np.pi * 95 * k * tt) / k for k in range(1, 6)) * np.sin(np.pi * tt / 1.4)
add(norm(mot), 18.7, 0.1)

# ---------------- voz
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{D}/in/voz.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', f'{D}/work/voz.raw'], check=True)
v = np.fromfile(f'{D}/work/voz.raw', np.float32).astype(np.float64)
v = v / np.abs(v).max() * 0.92
# realce leve de presencia
v = v + 0.15 * hp(v, 2500)
# efectos: 70 % por debajo de la voz (pico de efectos = 30 % del pico de la voz)
VPK = np.abs(v).max()
fx_peak = max(np.abs(L).max(), np.abs(R).max())
L *= 0.30 * VPK / fx_peak; R *= 0.30 * VPK / fx_peak
# música suave de fondo, aún más baja (pico = 18 % del pico de la voz)
m_peak = max(np.abs(MUS_L).max(), np.abs(MUS_R).max())
L += MUS_L * 0.18 * VPK / m_peak; R += MUS_R * 0.18 * VPK / m_peak
# ducking: bajar música/efectos un poco cuando habla
env = np.abs(v); env = lp(env, 6)
duck = 1 - 0.3 * np.clip(env / 0.08, 0, 1)
duck = np.concatenate([duck, np.ones(max(0, N - len(duck)))])[:N]
L *= duck; R *= duck
vv = np.zeros(N); vv[:min(N, len(v))] = v[:N]
L += vv; R += vv
pk = max(np.abs(L).max(), np.abs(R).max())
L, R = L / pk * 0.93, R / pk * 0.93
print('voz pico', round(VPK,3), 'efectos pico rel.', 0.30)
out = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(f'{D}/work/mix.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(out.tobytes())
print('ok', N / SR)
