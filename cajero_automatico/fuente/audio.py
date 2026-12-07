# Mezcla de audio: voz + música sintetizada (propia, libre de derechos) + efectos sintetizados
import numpy as np, subprocess, sys, json
SR = 48000
VOZ = sys.argv[1]; OUT = sys.argv[2]
DUR = 57.917

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

N = int(DUR * SR)
mix = np.zeros((N, 2), np.float32)
rng = np.random.default_rng(3)

def place(sig, t, gain=1.0, pan=0.0):
    if sig.ndim == 1: sig = np.stack([sig * (1 - max(0, pan)), sig * (1 + min(0, pan))], 1)
    i = int(t * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    mix[i:j] += sig[:j - i] * gain

def env(n, a, r):
    e = np.ones(n, np.float32)
    na = min(n, max(1, int(a * SR))); nr = min(n, max(1, int(r * SR)))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def lp(x, k):  # filtro paso bajo simple (media móvil exponencial)
    y = np.empty_like(x); a = k; acc = 0.0
    # vectorizado por bloques con lfilter manual
    from numpy import cumsum
    out = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); out[i] = acc
    return out

def onepole(x, fc):
    # paso bajo de un polo vía scipy si existe
    try:
        from scipy.signal import lfilter
        a = np.exp(-2 * np.pi * fc / SR)
        return lfilter([1 - a], [1, -a], x).astype(np.float32)
    except Exception:
        return lp(x, 1 - np.exp(-2 * np.pi * fc / SR))

def bandnoise(n, f1, f2):
    x = rng.standard_normal(n).astype(np.float32)
    return onepole(x, f2) - onepole(x, f1)

# ---------------- efectos
def whoosh(d=1.0, up=True):
    n = int(d * SR); t = np.linspace(0, 1, n)
    x = rng.standard_normal(n).astype(np.float32)
    try:
        from scipy.signal import butter, sosfilt
        out = np.zeros(n, np.float32)
        seg = 64
        for k in range(seg):
            a, b = k * n // seg, (k + 1) * n // seg
            fc = 300 + 3500 * (np.sin(np.pi * (k + 0.5) / seg))
            sos = butter(2, [fc * 0.5, fc * 1.5], btype='band', fs=SR, output='sos')
            out[a:b] = sosfilt(sos, x[a:b])
    except Exception:
        out = bandnoise(n, 300, 3000)
    e = np.sin(np.pi * t) ** 2
    s = out * e
    return s / (np.abs(s).max() + 1e-9)

def click(heavy=False):
    d = 0.18 if not heavy else 0.45
    n = int(d * SR); t = np.arange(n) / SR
    s = np.zeros(n, np.float32)
    freqs = [2900, 4300, 6100, 1800] if not heavy else [180, 420, 950, 2300]
    for i, f in enumerate(freqs):
        s += np.sin(2 * np.pi * f * t) * np.exp(-t * (60 if not heavy else 14) * (1 + i * 0.4)) / (i + 1)
    s += rng.standard_normal(n) * np.exp(-t * 300) * 0.6
    if heavy:
        s += np.sin(2 * np.pi * 70 * t) * np.exp(-t * 9) * 1.2
    return s / np.abs(s).max()

def boom():
    d = 1.8; n = int(d * SR); t = np.arange(n) / SR
    f = 62 * np.exp(-t * 1.6) + 30
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 2.2)
    s += onepole(rng.standard_normal(n).astype(np.float32), 400) * np.exp(-t * 8) * 2.5
    s = np.tanh(s * 1.6)
    return s / np.abs(s).max()

def beep(f=1320, d=0.16):
    n = int(d * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env(n, 0.005, 0.05)
    return s / np.abs(s).max()

def keyclick():
    n = int(0.06 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 3400 * t) * np.exp(-t * 120) + rng.standard_normal(n) * np.exp(-t * 400) * 0.5
    return s / np.abs(s).max()

def hum(d, f=95):
    n = int(d * SR); t = np.arange(n) / SR
    s = 0.6 * np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t)
    s *= 0.8 + 0.2 * np.sin(2 * np.pi * 7 * t)
    s += bandnoise(n, 1500, 6000) * 0.5   # papel / rodillos
    return (s * env(n, 0.3, 0.4)) / 1.5

def rustle(d=0.35):
    n = int(d * SR)
    s = bandnoise(n, 2000, 9000) * env(n, 0.02, 0.2)
    return s / (np.abs(s).max() + 1e-9)

def shimmer(d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) / (k + 1) for k, f in enumerate([1760, 2637, 3520, 5274]))
    return s * np.exp(-t * 3) * env(n, 0.01, 0.3) / 2

# ---------------- música (pad suave + pulso, compuesta aquí)
def music():
    n = N; t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    # progresión Am - F - C - G (2.4 s por acorde)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [130.81, 196.0, 261.63], [196.0, 246.94, 293.66]]
    cd = 2.4
    for ci in range(int(DUR / cd) + 1):
        ch = chords[ci % 4]
        a = int(ci * cd * SR); b = min(n, int((ci + 1) * cd * SR + 0.6 * SR))
        if a >= n: break
        tt = np.arange(b - a) / SR
        e = env(b - a, 0.5, 0.8)
        for f in ch:
            for det in (-0.6, 0.6):
                out[a:b] += (np.sin(2 * np.pi * (f + det) * tt) * 0.5 + 0.18 * np.sin(2 * np.pi * 2 * (f + det) * tt)) * e * 0.12
        # bajo
        out[a:b] += np.sin(2 * np.pi * ch[0] / 2 * tt) * e * 0.18
    # arpegio suave (corcheas)
    step = 0.3
    for k in range(int(DUR / step)):
        ch = chords[int(k * step / cd) % 4]
        f = ch[k % 3] * 2
        a = int(k * step * SR); m = int(0.28 * SR)
        if a + m > n: break
        tt = np.arange(m) / SR
        out[a:a + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9) * 0.08
    # pulso tic (técnico)
    for k in range(int(DUR / 0.6)):
        a = int(k * 0.6 * SR); m = int(0.03 * SR)
        if a + m > n: break
        out[a:a + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 200) * 0.03
    out = onepole(out, 5000)
    return out / np.abs(out).max()

voice = load(VOZ)[:int(57.30 * SR)]
_f = int(0.08 * SR); voice[-_f:] *= np.linspace(1, 0, _f)[:, None]
voice = np.pad(voice, ((0, N - len(voice)), (0, 0)))
mus = music()
mus_env = np.ones(N, np.float32)
mus_env[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))
MUS = np.stack([mus, mus], 1) * mus_env[:, None] * 0.085

# ---------------- colocación de efectos
# (sin whoosh inicial)
# (sin golpe grave inicial: tapaba la voz)
# (sin brillo inicial)
place(hum(8.2, 80), 0.0, 0.05)
for k in range(5): place(rustle(0.5), 0.6 + k * 0.85, 0.08, pan=0.2)
place(whoosh(1.1), 8.85, 0.45)
for tt in (16.6, 28.35): place(whoosh(0.8), tt, 0.22)
place(whoosh(0.7), 20.6, 0.18)
# tarjeta: entra (zumbido mecánico)
place(hum(0.9, 140) * 0.8, 21.1, 0.18)
place(click(), 21.95, 0.25)
place(beep(1760, 0.07), 22.15, 0.10)
for tp in (23.60, 23.80, 24.00, 24.20): place(keyclick(), tp, 0.22)
place(shimmer(0.9), 25.45, 0.10)
# datos: blips
for k in range(8): place(beep(2400 + k * 120, 0.04), 28.6 + k * 0.32, 0.05)
place(beep(1320, 0.18), 33.05, 0.28); place(beep(1760, 0.22), 33.25, 0.25)
# casetes y frente regresan (clics)
for k, tt in enumerate([33.85, 33.97, 34.09, 34.21]): place(click(), tt, 0.22)
# magia: haces en X + golpe grave
place(whoosh(0.8), 34.0, 0.25)
place(boom(), 34.45, 0.6)
place(shimmer(1.2), 34.5, 0.14)
place(hum(15.0, 90), 34.4, 0.13)
for t0 in [34.6, 35.5, 36.6, 37.5, 38.4, 39.3, 40.2, 41.35, 42.7, 43.4]: place(rustle(0.45), t0 + 0.4, 0.10, pan=-0.2)
place(beep(880, 0.25), 42.95, 0.12)      # sensor detecta pegados
place(click(True), 45.05, 0.30)            # caen en rechazo
place(shimmer(0.8), 45.05, 0.12)
for k in range(6): place(rustle(0.3), 45.8 + k * 0.25, 0.08)
place(click(), 47.75, 0.22)                # obturador
place(hum(1.2, 120), 47.6, 0.12)
place(hum(1.3, 120), 51.6, 0.13)
place(whoosh(0.7), 51.75, 0.16)
# rearmado: clic metálico por pieza
for tt in [53.30, 53.70, 54.05, 54.30, 54.55, 54.85, 55.10, 55.30]: place(click(), tt, 0.28)
place(whoosh(1.0), 53.0, 0.25)
place(click(True), 55.95, 0.45)            # puerta de la bóveda
place(click(), 56.12, 0.25)                # pernos

# voz al frente con ducking de lo demás
def _lvl(x):
    m = np.abs(x).max(1); w = int(0.05 * SR); k = len(m) // w
    pk = m[:k * w].reshape(k, w).max(1)
    pk = pk[pk > 1e-4]
    return float(np.percentile(pk, 99)) if pk.size else 1.0
v_lvl = _lvl(voice); s_lvl = _lvl(mix)
mix *= 0.30 * v_lvl / s_lvl          # efectos 70 % por debajo de la voz
print('voz', v_lvl, 'efectos', s_lvl, '->', _lvl(mix))
fx = mix + MUS
venv = np.abs(voice).mean(1)
venv = onepole(venv, 4)
duck = 1 - 0.35 * np.clip(venv / (venv.max() * 0.3 + 1e-9), 0, 1)
final = fx * duck[:, None] + voice * 1.0
# fundido final
fo = int(0.6 * SR)
final[-fo:] *= np.linspace(1, 0, fo)[:, None]
peak = np.abs(final).max()
final = final / peak * 0.93
import wave
pcm = (np.clip(final, -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', len(pcm) / SR)
