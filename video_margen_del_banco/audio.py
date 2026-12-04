import numpy as np, subprocess, wave, os
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24; NFR = 1390
DUR = NFR / FPS
rng = np.random.default_rng(3)

def load(path, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def lp(x, k):
    # one-pole lowpass, k in (0,1)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc); y[i] = acc
    return y

def whoosh(dur=0.55, up=True):
    n = int(dur * SR)
    noise = rng.normal(0, 1, n)
    # sweep filter via FFT-domain moving band
    t = np.linspace(0, 1, n)
    shape = np.sin(np.pi * t) ** 2 * (t ** 0.4)
    spec_parts = []
    out = np.zeros(n)
    seg = 1024
    for s in range(0, n, seg):
        chunk = noise[s:s + seg]
        f = np.fft.rfft(chunk)
        fr = np.fft.rfftfreq(len(chunk), 1 / SR)
        c = 400 + 4000 * (s / n if up else 1 - s / n)
        f *= np.exp(-((np.log(fr + 1) - np.log(c)) ** 2) / 0.9)
        out[s:s + seg] = np.fft.irfft(f, len(chunk))
    out = out / (np.abs(out).max() + 1e-9) * shape
    L = out; R = np.roll(out, 90)
    return np.stack([L, R], 1) * 0.5

def boom(dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 55 * np.exp(-t * 2.2) + 32
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 2.6)
    s += 0.5 * np.sin(ph * 2) * np.exp(-t * 6)
    click = rng.normal(0, 1, n) * np.exp(-t * 60) * 0.35
    click = np.convolve(click, np.ones(12) / 12, 'same')
    x = np.tanh((s + click) * 1.6) * 0.9
    return np.stack([x, x], 1)

def coin(seed=0, n_hits=1, spacing=0.07):
    r = np.random.default_rng(seed)
    total = int((0.6 + spacing * n_hits) * SR)
    out = np.zeros(total)
    for h in range(n_hits):
        st = int(h * spacing * SR * r.uniform(0.7, 1.3))
        n = total - st; t = np.arange(n) / SR
        base = r.uniform(2400, 3600)
        s = np.zeros(n)
        for ratio, amp, dec in ((1, 1, 9), (2.76, .6, 14), (5.4, .35, 22), (8.9, .2, 30)):
            s += amp * np.sin(2 * np.pi * base * ratio * t + r.uniform(0, 6)) * np.exp(-t * dec)
        s *= np.minimum(1, t / 0.001)
        out[st:] += s * r.uniform(0.5, 1.0) * (0.85 ** h)
    out = out / (np.abs(out).max() + 1e-9) * 0.45
    return np.stack([out, np.roll(out, 40)], 1)

def ding():
    n = int(2.0 * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f, a, d in ((1318.5, 1, 1.6), (2637, .35, 2.4), (1975.5, .25, 2.0), (3951, .1, 4)):
        s += a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
    s *= np.minimum(1, t / 0.003)
    s = s / np.abs(s).max() * 0.35
    return np.stack([s, s], 1)

def tick():
    n = int(0.08 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 80) * 0.15
    return np.stack([s, s], 1)

N = int(DUR * SR) + 1
mix = np.zeros((N, 2))
def put(x, at, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(x))
    mix[i:j] += x[:j - i] * gain

# ---- narration (untouched, only resampled to 48k for the final stream)
nar = load(os.path.join(HERE, 'in/narr.mp3'), 2)
narr_track = np.zeros((N, 2)); narr_track[:min(N, len(nar))] = nar[:N]

# ---- music: loop with crossfade, low, with voice ducking
mus = load(os.path.join(HERE, 'in/music.mp3'), 2)
xf = int(2.5 * SR)
music = np.zeros((N + xf, 2))
pos = 0
while pos < N:
    seg = mus.copy()
    if pos > 0:
        ramp = np.linspace(0, 1, xf)[:, None]
        seg[:xf] *= ramp
        music[pos:pos + xf] *= (1 - ramp) if pos + xf <= len(music) else 1
    e = min(len(music), pos + len(seg))
    music[pos:e] += seg[:e - pos]
    pos += len(mus) - xf
music = music[:N]
# fade out at end
fo = int(1.2 * SR)
music[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
music[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))[:, None]
# ducking from narration envelope
venv = np.abs(nar[:, 0])
win = int(0.25 * SR)
k = np.ones(win) / win
ve = np.convolve(np.pad(venv, (0, max(0, N - len(venv))))[:N], k, 'same')
ve = ve / (ve.max() + 1e-9)
duck = 1 - 0.45 * np.clip(ve * 4, 0, 1)
music_gain = 10 ** (-17 / 20)
music = music * music_gain * duck[:, None]

# ---- SFX
W1 = whoosh(0.55, True); W2 = whoosh(0.5, False); W3 = whoosh(0.7, True)
for tt, w in ((4.70, W1), (9.70, W2), (11.30, W3), (16.50, W2), (20.90, W1), (24.45, W3), (28.80, W1),
              (31.70, W2), (40.55, W3), (44.10, W2), (49.85, W1), (52.75, W3)):
    put(w, tt - 0.25, 0.55)
B = boom()
for tt in (8.52, 23.96, 41.36):
    put(B, tt - 0.01, 0.75)
# coins
put(coin(1, 1), 3.15 + 0.42, 0.55)
put(coin(2, 1), 3.15 + 0.72, 0.35)
put(coin(3, 1), 3.15 + 0.92, 0.22)
put(coin(4, 6, 0.09), 16.72, 0.40)          # counter to $1,000
put(coin(5, 1), 19.3, 0.25)                 # tiny gain
put(coin(6, 8, 0.11), 24.5, 0.40)           # money flying
for k_, tc in enumerate((37.6, 38.2, 38.8, 39.4)):
    put(coin(10 + k_, 2, 0.05), tc + 0.42, 0.40)
for lap in range(3):
    put(coin(20 + lap, 2, 0.05), 41.74 + lap * 1.05 + 0.5, 0.25)  # pass through bank
put(ding(), 46.46, 0.6)
put(ding(), 49.05, 0.25)
for i in range(6):
    put(tick(), 50.3 + i * 0.45, 0.6)

out = narr_track + music + mix * 0.9
peak = np.abs(out).max()
print('peak', peak)
if peak > 0.98: out *= 0.98 / peak
pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
with wave.open(os.path.join(HERE, 'main_audio.wav'), 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(pcm.tobytes())
print('len', len(out) / SR)
