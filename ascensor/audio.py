"""Música de fondo y efectos sintetizados (libres de derechos) + mezcla con la voz.
python3 audio.py voz.mp3 outro.mp4 salida.wav [--no-outro]
"""
import sys, subprocess
import numpy as np

SR = 44100
DUR = 66.5
N = int(SR * DUR)
OUTRO_T = 63.3
rng = np.random.default_rng(7)

def load(path, start=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)

def env_ad(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)

def add(buf, t, sig, g=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i] * g

def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y

def lp_fast(x, fc):
    # filtro de 1 polo vectorizado vía FFT (respuesta equivalente aproximada)
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    Hf = 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X * Hf, n)

def hp_fast(x, fc):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    Hf = (f / fc) ** 2 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X * Hf, n)

def bp(x, lo, hi):
    return hp_fast(lp_fast(x, hi), lo)

# ----------------------------------------------------------------- música
def note_f(m):
    return 440 * 2 ** ((m - 69) / 12)

def pluck(freq, dur, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.35 * bright * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 6) \
        + 0.15 * bright * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 9)
    return s * env_ad(n, 0.004, 0.32)

def pad(freqs, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 0.3 * t) * 0.4) for f in freqs) / len(freqs)
    e = np.minimum(t / 0.4, 1) * np.minimum((dur - t) / 0.4, 1)
    return s * np.clip(e, 0, 1)

def music():
    bpm = 104
    beat = 60 / bpm
    m = np.zeros(N)
    prog = [(60, [0, 4, 7]), (57, [0, 3, 7]), (53, [0, 4, 7]), (55, [0, 4, 7])]  # C Am F G
    pattern = [0, 2, 1, 2, 0, 2, 1, 2]
    melody = [[12, None, 14, 16, None, 14, 12, None], [12, None, 11, 12, None, 7, None, None],
              [9, None, 12, 14, None, 12, 9, None], [11, None, 14, 11, None, 7, None, None]]
    bars = int(DUR / (beat * 4)) + 1
    for b in range(bars):
        root, ch = prog[b % 4]
        t0 = b * beat * 4
        if t0 > DUR:
            break
        add(m, t0, pad([note_f(root - 12 + c) for c in ch], beat * 4) * 0.10)
        add(m, t0, pluck(note_f(root - 24), beat * 1.5, 0.3) * 0.22)
        add(m, t0 + beat * 2, pluck(note_f(root - 24 + 7), beat * 1.5, 0.3) * 0.16)
        for k, p in enumerate(pattern):
            add(m, t0 + k * beat / 2, pluck(note_f(root + ch[p]), 0.5, 0.6) * 0.09)
        if b % 8 >= 4:
            for k, mm in enumerate(melody[b % 4]):
                if mm is not None:
                    add(m, t0 + k * beat / 2, pluck(note_f(root + mm), 0.6, 1.0) * 0.08)
        # percusión suave: shaker
        for k in range(8):
            nz = rng.standard_normal(int(0.05 * SR)) * env_ad(int(0.05 * SR), 0.002, 0.012)
            add(m, t0 + k * beat / 2 + (beat / 4 if k % 2 else 0), nz * (0.05 if k % 2 else 0.03))
        for k in (0, 2):
            n = int(0.18 * SR)
            tt = np.arange(n) / SR
            kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * env_ad(n, 0.002, 0.09)
            add(m, t0 + k * beat, kick * 0.18)
    # ducking en momentos dramáticos y final
    t = np.arange(N) / SR
    g = np.ones(N)
    g *= 1 - 0.55 * np.clip((t - 36.3) / 0.3, 0, 1) * np.clip((38.0 - t) / 0.5, 0, 1)
    g *= 1 - 0.45 * np.clip((t - 48.5) / 0.3, 0, 1) * np.clip((51.2 - t) / 0.5, 0, 1)
    g *= np.clip((DUR - t) / 1.2, 0, 1)
    return m * g

# ------------------------------------------------------------------ efectos
def whoosh(dur, up=True):
    n = int(dur * SR)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    sweep = lp_fast(nz, 2500)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return bp(nz, 300, 4000) * e * 0.5

def click(f=1800, d=0.03):
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * env_ad(n, 0.0005, d) + rng.standard_normal(n) * env_ad(n, 0.0002, 0.004) * 0.6)

def clunk(f=110, d=0.12):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * env_ad(n, 0.001, d) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t) * env_ad(n, 0.001, d / 2)
    s += lp_fast(rng.standard_normal(n), 1500) * env_ad(n, 0.0005, 0.02) * 2
    return s

def pop():
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    fr = 500 + 900 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_ad(n, 0.001, 0.03)

def hum(dur, f0=55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 7)) + 0.3 * np.sin(2 * np.pi * 220 * t)
    e = np.clip(t / 0.4, 0, 1) * np.clip((dur - t) / 0.4, 0, 1)
    return lp_fast(s, 900) * e

def snap():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    crack = rng.standard_normal(n) * env_ad(n, 0.0003, 0.03)
    twang = np.sin(2 * np.pi * np.cumsum(420 * np.exp(-t * 1.2) + 90) / SR) * env_ad(n, 0.001, 0.5)
    return hp_fast(crack, 800) * 1.2 + twang * 0.5

def screech(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (2300 + 200 * np.sin(2 * np.pi * 13 * t)) * t) * 0.4 + bp(rng.standard_normal(n), 2000, 6000) * 0.5
    e = np.clip(t / 0.03, 0, 1) * np.exp(-t * 2.2)
    return s * e

def cheer(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 400, 3500)
    claps = np.zeros(n)
    for k in range(60):
        i = rng.integers(0, n - 2000)
        claps[i:i + 1500] += rng.standard_normal(1500) * env_ad(1500, 0.0003, 0.006)
    e = np.clip(t / 0.15, 0, 1) * np.clip((dur - t) / 0.5, 0, 1)
    return (s * 0.35 + hp_fast(claps, 1000)) * e

def sfx():
    x = np.zeros(N)
    add(x, 3.2, whoosh(1.2), 0.5)
    for k, d in enumerate([0, .1, .2, .3, .15, .25, .35, .4]):
        add(x, 3.6 + k * 0.2, pop(), 0.25)                   # etiquetas
        add(x, 6.25 + d * 0.9 - 0.05, click(1500 + k * 120), 0.35)
    add(x, 5.05, whoosh(1.1), 0.4)
    for tt in (6.5, 8.55, 13.1, 18.3, 21.4, 26.5, 30.4, 33.3, 38.4, 42.8, 44.85, 47.6, 53.0, 55.5, 58.15, 59.1):
        add(x, tt, pop(), 0.2)
    add(x, 13.0, hum(2.8, 41) * 0.0, 0)
    add(x, 28.8, hum(7.0, 55), 0.22)                          # motor
    add(x, 36.72, snap(), 0.6)                                 # cable roto
    add(x, 42.6, whoosh(2.4), 0.45)                            # caída rápida
    add(x, 44.85, click(2600, 0.06), 0.4)                      # sensor
    add(x, 44.95, click(2600, 0.06), 0.4)
    add(x, 48.8, clunk(90, 0.25), 0.6)                         # frenos
    add(x, 48.85, screech(1.8), 0.22)
    add(x, 50.6, clunk(70, 0.2), 0.4)
    add(x, 51.85, whoosh(1.5), 0.35)
    add(x, 58.28, click(3800, 0.02), 0.6)                      # tijeretazo
    add(x, 58.32, click(3200, 0.02), 0.5)
    add(x, 58.95, clunk(140, 0.12), 0.6)                       # trinquete
    add(x, 60.3, cheer(1.6), 0.35)
    add(x, 61.65, whoosh(1.2), 0.35)
    for k, d in enumerate([0, .1, .2, .3, .15, .25, .35, .4]):
        add(x, 61.75 + d * 2.6 + 0.62, clunk(120 + k * 15, 0.08), 0.35)
    return x

if __name__ == '__main__':
    voice_p, outro_p, out = sys.argv[1:4]
    no_outro = '--no-outro' in sys.argv
    v = load(voice_p)
    voice = np.zeros(N)
    voice[:min(N, len(v))] = v[:N]
    mus = music()
    mus = mus / (np.abs(mus).max() + 1e-9) * 0.13
    fx = sfx()
    fx = fx / (np.abs(fx).max() + 1e-9) * 0.42
    mix = voice * 1.0 + mus + fx
    if not no_outro:
        o = load(outro_p)
        seg = o[:N - int(OUTRO_T * SR)] * 0.45
        add(mix, OUTRO_T, seg, 1.0)
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix = mix / peak * 0.97
    st = np.stack([mix, mix], 1)
    pcm = (st * 32767).astype(np.int16).tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', out],
                   input=pcm, check=True)
