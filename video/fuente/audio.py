import numpy as np, subprocess, wave, sys
SR = 44100
DUR = 1453 / 24
N = int(round(DUR * SR))
rng = np.random.default_rng(3)
VOICE = sys.argv[1]; OUT = sys.argv[2]

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', VOICE, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
vrms = np.sqrt(np.mean(voice[np.abs(voice) > 0.01] ** 2))

def tvec(n): return np.arange(n) / SR
def place(buf, sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i] * gain

def onepole_lp(x, fc):
    fc = np.broadcast_to(fc, x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y

# ---------------------------------------------------------------- music
def ks_pluck(freq, dur, bright=0.5):
    n = int(dur * SR); p = int(SR / freq)
    buf = rng.uniform(-1, 1, p) * 0.5
    buf = onepole_lp(buf, 3000 * bright + 500)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    env = np.minimum(1, tvec(n) / 0.004)
    return out * env

def note(m): return 440.0 * 2 ** ((m - 69) / 12)
music_l = np.zeros(N); music_r = np.zeros(N)
beat = 0.6
chords = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]   # C G Am F
pattern = [0, 1, 2, 3, 2, 1, 2, 3]
cache = {}
t = 0.0; bar = 0
while t < DUR - 0.5:
    ch = chords[bar % 4]
    tones = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24]
    for k in range(8):
        m = tones[pattern[k]]
        if m not in cache: cache[m] = ks_pluck(note(m), 1.2, 0.45)
        pan = 0.35 + 0.3 * (k % 2)
        g = 0.20 if k % 2 == 0 else 0.15
        place(music_l, cache[m], t + k * beat / 2, g * (1 - pan) * 2)
        place(music_r, cache[m], t + k * beat / 2, g * pan * 2)
    # bass (soft sine) on beats 1 and 3
    for k in (0, 2):
        f = note(ch[0] - 12 if ch[0] >= 57 else ch[0])
        f = f / 2
        n = int(1.1 * SR); tt = tvec(n)
        b = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 3.2) * np.minimum(1, tt / 0.01)
        place(music_l, b, t + k * beat, 0.35); place(music_r, b, t + k * beat, 0.35)
    # light bell on bar start every 2 bars
    if bar % 2 == 0:
        n = int(1.5 * SR); tt = tvec(n); f = note(ch[2] + 24)
        bl = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt * 6)) * np.exp(-tt * 2.5)
        place(music_l, bl, t, 0.05); place(music_r, bl, t, 0.07)
    # shaker offbeats
    for k in range(4):
        n = int(0.06 * SR); nz = np.diff(rng.uniform(-1, 1, n + 1)) * np.exp(-tvec(n) * 70)
        place(music_l, nz, t + k * beat + beat / 2, 0.03); place(music_r, nz, t + k * beat + beat / 2, 0.035)
    t += 4 * beat; bar += 1
music = np.stack([music_l, music_r], 1)
tt = tvec(N)
fade = np.minimum(1, tt / 1.0) * np.clip((DUR - 0.15 - tt) / 1.2, 0, 1)
music *= fade[:, None]
mrms = np.sqrt(np.mean(music[int(2 * SR):int(50 * SR)] ** 2))
music *= (vrms * 0.16) / mrms
# gentle ducking under the voice
cs = np.cumsum(np.concatenate([[0], np.abs(voice)])); k = 2205
idx = np.arange(N); env = (cs[np.minimum(idx + k, N)] - cs[np.maximum(idx - k, 0)]) / (2 * k)
duck = 1 - 0.35 * np.clip(env / (vrms * 0.5), 0, 1)
music *= duck[:, None]

# ---------------------------------------------------------------- sfx
fx = np.zeros(N)
def whoosh(dur=0.7, f0=300, f1=3500):
    n = int(dur * SR); tt = tvec(n); u = tt / dur
    nz = rng.normal(0, 1, n)
    fc = f0 + (f1 - f0) * np.sin(np.pi * u) ** 2
    y = onepole_lp(nz, fc) - onepole_lp(nz, fc * 0.35)
    return y * np.sin(np.pi * u) ** 1.5
def pop(f0=900, f1=260, dur=0.12):
    n = int(dur * SR); tt = tvec(n)
    f = f1 + (f0 - f1) * np.exp(-tt * 45)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 35) * np.minimum(1, tt / 0.002)
def blip(f0, dur=0.05, rise=1.6):
    n = int(dur * SR); tt = tvec(n)
    f = f0 * (1 + (rise - 1) * tt / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 60) * np.minimum(1, tt / 0.003)
def norm(x): return x / (np.max(np.abs(x)) + 1e-9)

pk = vrms * 3.0   # reference peak level
place(fx, norm(pop(700, 300)), 1.30, pk * 0.25)                 # question mark
place(fx, norm(whoosh(0.75)), 4.50, pk * 0.55)                  # explode
place(fx, norm(whoosh(0.5, 400, 2500)), 14.6, pk * 0.25)        # cut-away
place(fx, norm(whoosh(0.45, 300, 2000)), 18.0, pk * 0.15)       # hand
place(fx, norm(whoosh(0.7, 2500, 300)), 21.0, pk * 0.45)        # reassemble
place(fx, norm(pop(800, 220)), 21.74, pk * 0.55)                # pop (reassembled)
n = int(0.5 * SR); tt = tvec(n)
fw = onepole_lp(rng.normal(0, 1, n), 500) * np.sin(np.pi * tt / 0.5) ** 2
place(fx, norm(fw), 22.95, pk * 0.18)                           # soft flame
# bubbling 23.9 - 52
t = 23.9
while t < 52.0:
    a = min(1, (t - 23.9) / 1.5) * min(1, (52.0 - t) / 1.0)
    place(fx, blip(rng.uniform(500, 1300), rng.uniform(0.03, 0.06)), t, pk * 0.10 * a * rng.uniform(0.4, 1))
    t += rng.exponential(1 / 7.0)
# psss of the valve
n = int(1.3 * SR); tt = tvec(n)
hs = np.diff(rng.normal(0, 1, n + 1)); hs = hs - onepole_lp(hs, 2500)
env = np.minimum(1, tt / 0.06) * np.clip((1.3 - tt) / 0.5, 0, 1)
place(fx, norm(hs * env), 49.55, pk * 0.30)
# gurgle 53 - 55.9
t = 52.6
while t < 55.9:
    a = min(1, (t - 52.6) / 0.6) * min(1, (55.9 - t) / 0.6)
    burst = rng.random() < 0.3
    place(fx, blip(rng.uniform(140, 380), rng.uniform(0.05, 0.11), rise=rng.uniform(1.3, 2.2)), t, pk * (0.30 if burst else 0.16) * a)
    t += rng.exponential(1 / (14.0 if burst else 6.0))
place(fx, norm(pop(1300, 600, 0.10)), 56.58, pk * 0.30)        # check
place(fx, norm(whoosh(0.35, 500, 3000)), 57.42, pk * 0.25)
place(fx, norm(pop(850, 240)), 57.82, pk * 0.55)                # pop (final rearm)
place(fx, norm(pop(1100, 500, 0.09)), 58.38, pk * 0.30)         # cup

mix = np.stack([voice, voice], 1) + music + np.stack([fx, fx], 1)
peak = np.max(np.abs(mix))
mix *= min(1.0, 0.97 / peak) if peak > 0.97 else 1.0
mix = np.clip(mix, -1, 1)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('voice rms', vrms, 'peak', peak, 'dur', N / SR)
