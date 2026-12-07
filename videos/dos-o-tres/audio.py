import numpy as np, subprocess, wave
SR = 48000
B = '/tmp/claude-0/s/639547432545/scratchpad/vyc/'
TOT = 610 / 24 + 4.5
N = int(TOT * SR)
rng = np.random.RandomState(1)

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', B + 'in/voz.mp3', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).copy()
v = np.zeros(N, np.float32); v[:len(voice)] = voice
act = np.abs(v) > 0.02
vrms = np.sqrt(np.mean(v[act] ** 2))
print('voice rms', vrms, 'peak', np.abs(v).max())

def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.
    # vectorised one-pole via lfilter-like recursion using scipy if present
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x).astype(np.float32)
    except ImportError:
        for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
        return y
def hp(x, fc): return x - lp(x, fc)

def reverb(x, sec=2.4, wet=0.35, seed=3):
    r = np.random.RandomState(seed)
    n = int(sec * SR); t = np.arange(n) / SR
    ir = r.randn(n).astype(np.float32) * np.exp(-t * 6.9 / sec)
    ir = lp(ir, 5000); ir[0] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    nf = 1 << int(np.ceil(np.log2(L)))
    y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)].astype(np.float32)
    return x * (1 - wet) + y * wet

def env(n, a, r):
    e = np.ones(n, np.float32); na = int(a * SR); nr = int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

# ---------------- music
def note(f): return 440 * 2 ** ((f - 69) / 12)
t = np.arange(N) / SR
mus = np.zeros(N, np.float32)
# chord timeline (start, midi notes)
CH = [(0, [38, 50, 53, 57, 62]), (5.0, [34, 46, 50, 53, 58]), (9.3, [36, 48, 52, 55, 60]), (12.6, [33, 45, 48, 52, 57]),
      (14.4, [41, 53, 57, 60, 65]), (16.3, [34, 46, 53, 58, 62]), (18.9, [36, 48, 55, 60, 64]), (20.0, [41, 53, 57, 60, 65]),
      (22.0, [34, 46, 50, 53, 62]), (23.6, [36, 48, 52, 55, 64]), (25.0, [41, 53, 57, 60, 65, 69])]
for k, (st, notes) in enumerate(CH):
    en = CH[k + 1][0] if k + 1 < len(CH) else TOT
    a, b = int(st * SR), min(N, int((en + 0.6) * SR))
    tt = np.arange(b - a) / SR
    seg = np.zeros(b - a, np.float32)
    for j, m in enumerate(notes):
        f = note(m)
        for det in (-0.12, 0.0, 0.13):
            ff = f * 2 ** (det / 12)
            ph = rng.rand() * 6.28
            # soft saw (few harmonics)
            for h in range(1, 7):
                seg += (np.sin(2 * np.pi * ff * h * tt + ph * h) / h * (0.55 if j == 0 else 0.3)).astype(np.float32)
    e = env(b - a, 0.7, 0.8)
    mus[a:b] += seg * e
warm = np.clip((t - 16.0) / 4, 0, 1)
mus = lp(mus, 900) * (1 - warm) + lp(mus, 2200) * warm
# sub drone + soft choir shimmer at end
mus += 0.6 * np.sin(2 * np.pi * note(26) * t) * np.clip(1 - t / 16, 0.3, 1)
mus += 0.25 * np.sin(2 * np.pi * note(81) * t + 0.3 * np.sin(2 * np.pi * 5 * t)) * warm
# low pulse in stairs (epic drive)
pulse = np.zeros(N, np.float32)
bpm = 96; step = 60 / bpm / 2
for k in range(int(6.0 / step), int(16.2 / step)):
    a = int(k * step * SR); n = int(0.22 * SR)
    if a + n > N: break
    tt = np.arange(n) / SR
    pulse[a:a + n] += np.sin(2 * np.pi * note(38 if (k // 8) % 2 == 0 else 34) * tt) * np.exp(-tt * 14) * (1.0 if k % 2 == 0 else 0.6)
mus += lp(pulse, 400) * 1.2
mus = reverb(mus, 2.8, 0.4)
# fade in/out
mus *= np.clip(t / 0.4, 0, 1) * np.clip((TOT - t) / 3.2, 0, 1)
mus = mus.astype(np.float32)
mrms = np.sqrt(np.mean(mus[: int(25 * SR)] ** 2))
mus *= (0.17 * vrms) / mrms
# a touch louder/warmer at the end
mus *= (1 + 0.35 * np.clip((t - 19.5) / 2, 0, 1)).astype(np.float32)

# ---------------- sfx (each normalized to 30% of the voice level)
sfx = np.zeros(N, np.float32)
def place(x, at):
    x = x.astype(np.float32)
    r = np.sqrt(np.mean(x[np.abs(x) > np.abs(x).max() * 0.05] ** 2))
    x = x * (0.30 * vrms / r)
    a = int(at * SR); b = min(N, a + len(x)); sfx[a:b] += x[:b - a]

def boom(dur=2.2):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 55 * np.exp(-tt * 1.2) + 32
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2)
    s += lp(rng.randn(n), 300) * np.exp(-tt * 18) * 2.5
    return reverb(s, 2.5, 0.35)
def stone(seed):
    r = np.random.RandomState(seed); n = int(0.9 * SR); tt = np.arange(n) / SR
    s = lp(r.randn(n), 900) * np.exp(-tt * 22) * 2
    s += np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 12)
    s += hp(lp(r.randn(n), 3500), 1200) * np.exp(-tt * 35) * 0.4
    return reverb(s, 1.2, 0.25, seed)
def page(seed, dur=0.55):
    r = np.random.RandomState(seed); n = int(dur * SR); tt = np.arange(n) / SR
    e = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.5
    s = hp(lp(r.randn(n), 6000), 900) * e
    cr = (r.rand(n) > 0.9985) * r.randn(n) * 3
    s += hp(lp(cr, 7000), 1500) * e
    return s
def whoosh(dur=0.8):
    n = int(dur * SR); tt = np.arange(n) / SR
    e = np.sin(np.pi * tt / dur) ** 2
    return lp(hp(rng.randn(n), 300), 2500) * e

place(boom(), 4.74)
for k, at in enumerate([9.80, 11.68, 13.56]): place(stone(10 + k), at - 0.01)
place(stone(20) * 0.6, 14.62)
place(page(1), 5.55); place(page(2), 19.6); place(page(3), 21.62)
place(whoosh(), 16.0)

# hall echo on voice in scene 1 (empty room), wet <= 30% of voice
vs1 = v.copy(); vs1[int(5.3 * SR):] = 0
fade = np.clip((5.3 - t) / 0.5, 0, 1).astype(np.float32); vs1 *= fade
echo = np.zeros(N, np.float32)
for d, g in ((0.11, 0.5), (0.23, 0.32), (0.37, 0.2)):
    k = int(d * SR); echo[k:] += vs1[:-k] * g
echo = reverb(echo, 2.2, 0.7) * 1.0
echo = lp(echo, 3000)
er = np.sqrt(np.mean(echo[: int(5 * SR)] ** 2)); echo *= (0.22 * vrms) / max(er, 1e-6)

mix = v + mus + sfx + echo
pk = np.abs(mix).max(); g = 0.89 / pk
mix *= g
print('gain', g, 'final peak', np.abs(mix).max())
st = np.stack([mix, mix], 1)
st = (np.clip(st, -1, 1) * 32767).astype(np.int16)
w = wave.open(B + 'mix.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
print('ok', N / SR)
