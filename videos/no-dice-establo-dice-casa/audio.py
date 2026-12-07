import numpy as np, subprocess, sys
from scipy import signal
SR = 48000
W = '/tmp/claude-0/s/122980627529/scratchpad/work/'
VOICE_DUR = 24.27
TOTAL = VOICE_DUR + 4.5
N = int(round(TOTAL * SR))
rng = np.random.default_rng(7)

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', W + 'voz.mp3', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'],
                     capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
v = np.zeros(N); v[:len(voice)] = voice[:N]
# active RMS of voice
fr = 2400
blocks = v[:len(voice) // fr * fr].reshape(-1, fr)
br = np.sqrt((blocks ** 2).mean(1))
VRMS = np.sqrt((br[br > 0.01] ** 2).mean())
print('voice active rms', VRMS, 'peak', np.abs(voice).max())

def norm_rms(x, target):
    a = np.abs(x)
    thr = a.max() * 0.05
    act = x[a > thr]
    r = np.sqrt((act ** 2).mean()) if len(act) else 1
    return x * target / r

t_all = np.arange(N) / SR

def note_f(n):  # midi
    return 440 * 2 ** ((n - 69) / 12)

# ---------------- MUSIC ----------------
L = np.zeros(N); R = np.zeros(N)
def add(buf, start, sig):
    i = int(start * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    buf[i:j] += sig[:j - i]

# chords (midi) ~2.05s each : D dorian / minor, ancient carol feel
CH = [
    [50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64],
    [50, 57, 62, 65], [43, 55, 58, 62], [45, 57, 61, 64], [50, 57, 62, 65],
    [46, 53, 58, 62], [48, 55, 60, 64], [41, 53, 57, 60], [43, 55, 58, 62],
    [45, 57, 61, 64], [50, 57, 62, 66], [50, 57, 62, 66]]
CD = 2.05
def pad_note(f, dur, amp):
    n = int((dur + 1.6) * SR)
    tt = np.arange(n) / SR
    s = np.zeros(n)
    for h in range(1, 9):
        det = 1 + rng.uniform(-0.002, 0.002)
        s += np.sin(2 * np.pi * f * h * det * tt + rng.uniform(0, 6.28)) / h ** 1.6
    s += 0.5 * np.sin(2 * np.pi * f * 1.003 * tt)
    env = np.minimum(1, tt / 0.6) * np.where(tt < dur, 1, np.exp(-(tt - dur) / 0.5))
    vib = 1 + 0.15 * np.sin(2 * np.pi * 0.3 * tt)
    return s * env * amp * vib
for i, ch in enumerate(CH):
    st = i * CD
    for k, m in enumerate(ch):
        s = pad_note(note_f(m), CD, 0.05 if k else 0.07)
        pan = 0.5 + (k - 1.5) * 0.15
        add(L, st, s * (1 - pan)); add(R, st, s * pan)
# drone D2/A2
dr = (np.sin(2 * np.pi * note_f(38) * t_all) + 0.5 * np.sin(2 * np.pi * note_f(45) * t_all)
      + 0.2 * np.sin(2 * np.pi * note_f(38) * 2 * t_all)) * 0.05 * np.minimum(1, t_all / 1.5)
L += dr; R += dr
# music box / bells melody
def bell(f, amp, dec=1.6):
    n = int(2.5 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.0 * tt) * np.exp(-tt * 3)
         + 0.18 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 5) + 0.08 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt * 8))
    env = np.exp(-tt / dec) * np.minimum(1, tt / 0.004)
    return s * env * amp
pat = [0, 2, 3, 2, 1, 3, 2, 1]
for i, ch in enumerate(CH):
    tones = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 24]
    for k in range(4):
        if (i + k) % 5 == 4: continue
        m = tones[pat[(i * 3 + k) % 8]]
        b = bell(note_f(m), 0.06 * (1.0 if k == 0 else 0.7))
        pan = 0.3 + 0.4 * ((i + k) % 3) / 2
        add(L, i * CD + k * CD / 4, b * (1 - pan)); add(R, i * CD + k * CD / 4, b * pan)
# soft timpani
def timp(f=55, amp=0.25):
    n = int(1.8 * SR); tt = np.arange(n) / SR
    fr_ = f * (1 + 0.15 * np.exp(-tt * 20))
    ph = 2 * np.pi * np.cumsum(fr_) / SR
    s = np.sin(ph) * np.exp(-tt / 0.6) + 0.3 * np.sin(2 * ph * 1.5) * np.exp(-tt / 0.2)
    nz = signal.lfilter(*signal.butter(2, 300 / (SR / 2)), rng.standard_normal(n)) * np.exp(-tt / 0.05) * 0.5
    return (s + nz) * amp
for i in range(0, len(CH), 2):
    add(L, i * CD, timp(note_f(38), 0.12)); add(R, i * CD, timp(note_f(38), 0.12))
# reverb
def reverb(x, seed):
    r = np.random.default_rng(seed)
    n = int(2.6 * SR); tt = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-tt / 0.75)
    ir = signal.lfilter(*signal.butter(1, 5000 / (SR / 2)), ir)
    ir /= np.sqrt((ir ** 2).sum())
    return signal.fftconvolve(x, ir)[:len(x)]
Lm = 0.65 * L + 0.55 * reverb(L, 1); Rm = 0.65 * R + 0.55 * reverb(R, 2)
b, a = signal.butter(2, 6500 / (SR / 2)); Lm = signal.lfilter(b, a, Lm); Rm = signal.lfilter(b, a, Rm)
mono = (Lm + Rm) / 2
mr = np.sqrt((mono[:int(VOICE_DUR * SR)] ** 2).mean())
# music env: low under voice, slightly up in the outro, fade at end
menv = np.full(N, 0.11)
ve = int(VOICE_DUR * SR)
ramp = np.clip((t_all - 23.9) / 0.8, 0, 1)
menv = 0.11 + (0.20 - 0.11) * ramp
fade = np.clip((TOTAL - t_all) / 2.2, 0, 1)
menv *= fade * np.minimum(1, t_all / 0.4)
Lm *= menv * VRMS / mr; Rm *= menv * VRMS / mr

# ---------------- SFX (30% of voice) ----------------
FX = np.zeros(N)
T = 0.30 * VRMS
def boom():
    n = int(1.6 * SR); tt = np.arange(n) / SR
    f = 32 + 40 * np.exp(-tt * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.45)
    nz = signal.lfilter(*signal.butter(2, 180 / (SR / 2)), rng.standard_normal(n)) * np.exp(-tt / 0.08) * 2
    return s + nz
def page():
    n = int(0.6 * SR); tt = np.arange(n) / SR
    nz = rng.standard_normal(n)
    nz = signal.lfilter(*signal.butter(2, [900 / (SR / 2), 7000 / (SR / 2)], 'band'), nz)
    env = np.sin(np.pi * np.clip(tt / 0.5, 0, 1)) ** 1.5
    crk = np.zeros(n); idx = rng.integers(0, int(0.45 * SR), 40); crk[idx] = rng.uniform(-1, 1, 40) * 4
    crk = signal.lfilter(*signal.butter(2, 2500 / (SR / 2), 'high'), crk)
    return nz * env + crk * env
def sparkle():
    n = int(1.6 * SR); s = np.zeros(n)
    for k in range(18):
        st = int(rng.uniform(0, 0.7) * SR); f = rng.uniform(2200, 6500)
        m = n - st; tt = np.arange(m) / SR
        s[st:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.12, 0.4)) * rng.uniform(0.4, 1)
    tt = np.arange(n) / SR
    s += 0.6 * np.sin(2 * np.pi * 1568 * tt) * np.exp(-tt / 0.6) + 0.4 * np.sin(2 * np.pi * 2349 * tt) * np.exp(-tt / 0.5)
    return s
def whoosh(dur=0.8):
    n = int(dur * SR); nz = rng.standard_normal(n)
    out = np.zeros(n); hop = 256; win = 1024; w = np.hanning(win)
    F = np.fft.rfftfreq(win, 1 / SR)
    for i in range(0, n - win, hop):
        p = i / n
        fc = 250 + 2200 * np.sin(np.pi * p) ** 2
        spec = np.fft.rfft(nz[i:i + win] * w)
        g = np.exp(-0.5 * (np.log(F + 1) - np.log(fc)) ** 2 / 0.35)
        out[i:i + win] += np.fft.irfft(spec * g) * w
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return out * env
def place(sig, at, gain=1.0):
    add(FX, at, norm_rms(sig, T * gain))
place(boom(), 3.16, 1.0)
place(page(), 3.86, 0.6)    # scroll
place(whoosh(0.7), 13.25, 1.0)
place(whoosh(0.6), 15.15, 0.7)
place(sparkle(), 16.2, 1.0)
place(page(), 18.75, 1.0)
place(page(), 20.6, 1.0)
place(whoosh(0.5), 7.45, 0.55)
place(sparkle(), 9.6, 0.5)

outL = v + Lm + FX; outR = v + Rm + FX
pk = max(np.abs(outL).max(), np.abs(outR).max())
g = min(10 ** (-1 / 20) / pk, 10 ** (-16 / 20) / VRMS)
print('gain', g, 'peak', pk)
out = np.stack([outL, outR], 1) * g
out = np.clip(out, -0.99, 0.99)
import wave
with wave.open(W + 'mix.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((out * 32767).astype('<i2').tobytes())
print('ok', out.shape[0] / SR)
