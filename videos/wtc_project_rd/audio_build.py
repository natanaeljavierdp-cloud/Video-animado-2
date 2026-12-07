import numpy as np, subprocess, pyloudnorm as pyln, wave, sys
from scipy.signal import butter, sosfilt
D = sys.argv[1]
SR = 48000
TOTAL = 62.4
N = int(TOTAL * SR)
rng = np.random.default_rng(7)

# ---------- voice ----------
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{D}/audio_wtc.mp3", "-ar", str(SR), "-ac", "1", "-f", "f32le", f"{D}/voice.raw"], check=True)
v = np.fromfile(f"{D}/voice.raw", np.float32).astype(np.float64)
voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
meter = pyln.Meter(SR)
def norm(x, target):
    l = meter.integrated_loudness(x)
    return x * 10 ** ((target - l) / 20)
voice = norm(np.stack([voice, voice], 1), -14.0)

def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
t = np.arange(N) / SR

# ---------- music (user-provided track, looped with crossfade) ----------
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{D}/musica.mp3", "-ar", str(SR), "-ac", "2", "-f", "f32le", f"{D}/music.raw"], check=True)
m = np.fromfile(f"{D}/music.raw", np.float32).astype(np.float64).reshape(-1, 2)
XF = int(2.5 * SR); ST = int(28.0 * SR)
music = np.zeros((N, 2))
c1 = m[:ST + XF].copy(); c1[ST:] *= np.linspace(1, 0, XF)[:, None]
music[:len(c1)] += c1
c2 = m.copy(); c2[:XF] *= np.linspace(0, 1, XF)[:, None]
L = min(len(c2), N - ST); music[ST:ST + L] += c2[:L]
music *= (np.clip(t / 1.0, 0, 1) * np.clip((TOTAL - t) / 2.0, 0, 1))[:, None]
music = norm(music, -14.0 - 9.0)

# soft ducking driven by the voice envelope
env = np.abs(voice[:, 0])
env = lp(env, 6, 1)
thr = 10 ** (-40 / 20)
talking = np.clip((env - thr) / (thr * 4), 0, 1)
talking = lp(talking, 3, 1)
music *= (10 ** (-4.5 * np.clip(talking, 0, 1) / 20))[:, None]  # up to -4.5 dB of gentle ducking

# ---------- SFX ----------
sfx = np.zeros(N)
def add(x, at, g=1.0):
    a = int(at * SR)
    if a < 0: x = x[-a:]; a = 0
    x = x[:N - a]; sfx[a:a + len(x)] += g * x
def whoosh(L=0.9):
    n_ = int(L * SR); tt = np.arange(n_) / SR
    w = rng.standard_normal(n_)
    # sweep via chunked band-pass
    out = np.zeros(n_)
    chunks = 24
    for c in range(chunks):
        s0, s1 = c * n_ // chunks, (c + 1) * n_ // chunks
        f = 300 + 3500 * np.sin(np.pi * c / chunks) ** 2
        out[s0:s1] = bp(w, f * 0.6, min(f * 1.6, 20000))[s0:s1]
    e = np.sin(np.pi * tt / L) ** 2
    return out * e
def impact():
    n_ = int(1.6 * SR); tt = np.arange(n_) / SR
    f = 40 + 120 * np.exp(-tt * 18)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3.5)
    crack = hp(rng.standard_normal(n_), 2000) * np.exp(-tt * 40) * 0.4
    tail = lp(rng.standard_normal(n_), 400) * np.exp(-tt * 2.5) * 0.5
    return body + crack + tail
def blip():
    n_ = int(0.15 * SR); tt = np.arange(n_) / SR
    return np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 40) * 0.5
cuts = [6.98, 15.12, 22.36, 33.32, 43.2, 55.22]
W = whoosh()
for c in cuts: add(W, c - 0.55, 1.0)
add(whoosh(1.3), 55.22 - 0.8, 1.2)
I = impact()
for at in [11.68, 14.1, 32.16, 36.1, 50.3, 54.6, 58.2]: add(I, at, 1.0)
B = blip()
for at in [1.0, 24.36, 25.78, 27.78, 37.54, 38.46, 39.6, 41.3, 44.6, 60.4]: add(B, at, 0.6)
# hologram hum (continuous, soft)
hum = (np.sin(2 * np.pi * 110 * t) + 0.5 * np.sin(2 * np.pi * 220.7 * t) + 0.25 * np.sin(2 * np.pi * 331 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.35 * t))
hum *= np.clip(t / 1.0, 0, 1) * np.clip((TOTAL - t) / 1.5, 0, 1)
sfx_events = norm(np.stack([sfx, sfx], 1), -14.0 - 12.0)
hum = norm(np.stack([hum, hum], 1), -14.0 - 22.0)  # hum kept well under the effects level
sfx = sfx_events + hum

mix = voice + music + sfx
print("voice", meter.integrated_loudness(voice), "music", meter.integrated_loudness(music), "sfx", meter.integrated_loudness(sfx_events), "mix", meter.integrated_loudness(mix))
st = mix.astype(np.float32)
st.tofile(f"{D}/mix.raw")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{D}/mix.raw",
                "-af", "alimiter=limit=0.89:attack=5:release=50:level=false", "-c:a", "pcm_s24le", f"{D}/mix.wav"], check=True)
