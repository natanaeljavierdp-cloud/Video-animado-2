# -*- coding: utf-8 -*-
"""Musica suave y efectos sintetizados (originales, sin derechos de terceros) + mezcla con la voz.
Uso: python3 audio.py voz.mp3 OUT.wav
"""
import sys, subprocess, wave
import numpy as np

SR = 44100
DUR = 1511 / 24.0
N = int(SR * DUR)
rng = np.random.default_rng(3)


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def t_(n):
    return np.arange(n) / SR


def env_exp(n, tau):
    return np.exp(-t_(n) / tau)


def add(buf, sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i] * gain


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def note(f):
    return 440.0 * 2 ** ((f - 69) / 12)


# ------------------------------------------------------------------ musica
bpm = 104
beat = 60 / bpm
L = np.zeros(N)
R = np.zeros(N)
chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]  # C G Am F
bars = int(DUR / (4 * beat)) + 1


def pluck(f, dur=0.45):
    n = int(dur * SR)
    tt = t_(n)
    ph = 2 * np.pi * f * tt
    tri = 2 / np.pi * np.arcsin(np.sin(ph))
    s = (0.7 * tri + 0.3 * np.sin(2 * ph)) * env_exp(n, 0.16)
    s[:200] *= np.linspace(0, 1, 200)
    return s


def pad(fs, dur):
    n = int(dur * SR)
    tt = t_(n)
    s = sum(np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.003 * tt) for f in fs) / len(fs)
    e = np.minimum(1, tt / 0.4) * np.minimum(1, (dur - tt) / 0.4)
    return s * e


for b in range(bars):
    t0 = b * 4 * beat
    ch = chords[b % 4]
    p = pad([note(m) for m in ch], 4 * beat)
    add(L, p, t0, 0.05)
    add(R, p, t0, 0.05)
    bass = note(ch[0] - 24)
    for k in (0, 2):
        n = int(beat * 1.6 * SR)
        s = np.sin(2 * np.pi * bass * t_(n)) * env_exp(n, 0.35)
        s[:300] *= np.linspace(0, 1, 300)
        add(L, s, t0 + k * beat, 0.16)
        add(R, s, t0 + k * beat, 0.16)
    arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[2] + 12]
    for k, m in enumerate(arp):
        s = pluck(note(m))
        pan = 0.35 if k % 2 else -0.35
        add(L, s, t0 + k * beat / 2, 0.07 * (1 - pan))
        add(R, s, t0 + k * beat / 2, 0.07 * (1 + pan))
    for k in range(8):
        n = int(0.05 * SR)
        s = rng.standard_normal(n) * env_exp(n, 0.012)
        s = s - lowpass(s, 4000)
        add(L, s, t0 + k * beat / 2 + beat / 4, 0.025)
        add(R, s, t0 + k * beat / 2 + beat / 4, 0.025)
fade = np.ones(N)
fi = int(0.8 * SR)
fade[:fi] = np.linspace(0, 1, fi)
fo0 = int(61.6 * SR)
fade[fo0:] = np.linspace(1, 0, N - fo0)
music = np.stack([L * fade, R * fade]) * 0.4

# ------------------------------------------------------------------ efectos
fx = np.zeros(N)


def whoosh(dur=0.7, f0=300, f1=2500):
    n = int(dur * SR)
    tt = t_(n)
    noise = rng.standard_normal(n)
    fc = f0 + (f1 - f0) * np.sin(np.pi * tt / dur) ** 2
    y = np.zeros(n)
    acc = 0.0
    for i in range(n):
        a = np.exp(-2 * np.pi * fc[i] / SR)
        acc = (1 - a) * noise[i] + a * acc
        y[i] = acc
    e = np.sin(np.pi * tt / dur) ** 2
    return y * e / (np.abs(y).max() + 1e-9)


def pop(f0=900, f1=250, dur=0.13):
    n = int(dur * SR)
    tt = t_(n)
    f = f1 + (f0 - f1) * np.exp(-tt / 0.025)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env_exp(n, 0.04)


def click():
    n = int(0.06 * SR)
    tt = t_(n)
    s = rng.standard_normal(n) * env_exp(n, 0.004)
    s += 0.6 * np.sin(2 * np.pi * 2400 * tt) * env_exp(n, 0.008)
    n2 = int(0.05 * SR)
    s2 = np.zeros(n + int(0.045 * SR))
    s2[:n] += s
    s2[int(0.045 * SR):int(0.045 * SR) + n2] += 0.6 * rng.standard_normal(n2)[:len(s2) - int(0.045 * SR)] * env_exp(n2, 0.003)[:len(s2) - int(0.045 * SR)]
    return s2


def ding():
    n = int(2.2 * SR)
    tt = t_(n)
    f = 1318.5
    s = (np.sin(2 * np.pi * f * tt) * env_exp(n, 0.9) + 0.45 * np.sin(2 * np.pi * f * 2.76 * tt) * env_exp(n, 0.35)
         + 0.25 * np.sin(2 * np.pi * f * 5.4 * tt) * env_exp(n, 0.15))
    s[:100] *= np.linspace(0, 1, 100)
    return s


def thud():
    n = int(0.2 * SR)
    tt = t_(n)
    return np.sin(2 * np.pi * (90 + 60 * np.exp(-tt / 0.03)) * tt) * env_exp(n, 0.05) + 0.2 * rng.standard_normal(n) * env_exp(n, 0.01)


def hum(dur):
    n = int(dur * SR)
    tt = t_(n)
    s = (np.sin(2 * np.pi * 120 * tt) + 0.5 * np.sin(2 * np.pi * 240 * tt) + 0.25 * np.sin(2 * np.pi * 360 * tt)) * (
            1 + 0.15 * np.sin(2 * np.pi * 0.7 * tt))
    e = np.minimum(1, tt / 0.5) * np.minimum(1, (dur - tt) / 0.12)
    return s * e / 1.75


add(fx, whoosh(0.5, 400, 3000), 0.0, 0.35)       # entra girando
add(fx, thud(), 1.85, 0.5)                       # puerta se cierra
add(fx, pop(1100, 500), 2.05, 0.3)               # signo de pregunta
add(fx, hum(55.6), 2.0, 0.045)                   # zumbido suave
add(fx, whoosh(0.9, 250, 2800), 3.9, 0.6)        # se desarma
add(fx, whoosh(0.7, 300, 2200), 13.4, 0.35)      # se rearma en corte
add(fx, pop(), 13.75, 0.35)
add(fx, whoosh(0.6, 500, 3500), 25.95, 0.3)      # entra a la sopa
add(fx, whoosh(0.6, 3500, 500), 37.3, 0.3)       # sale de la sopa
add(fx, pop(), 46.25, 0.4)                       # vuelve la puerta
add(fx, pop(1300, 600, 0.1), 49.5, 0.3)          # aparece el ojo
add(fx, click(), 57.46, 0.6)                     # clic del seguro
add(fx, pop(), 59.98, 0.5)                       # se rearma completo
add(fx, ding(), 60.55, 0.32)                     # ding

# ------------------------------------------------------------------ mezcla
voice = load(sys.argv[1])
voice = voice[:N] if len(voice) >= N else np.pad(voice, (0, N - len(voice)))
voice = voice / (np.abs(voice).max() + 1e-9) * 0.89
# la musica baja un poco cuando habla la voz (ducking suave)
env = np.abs(voice)
k = int(0.25 * SR)
env = np.convolve(env, np.ones(k) / k, mode='same')
duck = 1 - 0.35 * np.clip(env / 0.08, 0, 1)
mix = np.stack([voice, voice]) + music * duck[None, :] + np.stack([fx, fx])
peak = np.abs(mix).max()
# limitador suave: solo toca los picos por encima de 0.8
thr = 0.8
over = np.abs(mix) > thr
mix[over] = np.sign(mix[over]) * (thr + (1 - thr) * np.tanh((np.abs(mix[over]) - thr) / (1 - thr)))
vr = np.sqrt(np.mean(voice[np.abs(voice) > 0.02] ** 2))
mr = np.sqrt(np.mean(music ** 2))
print('voz RMS dB %.1f  musica RMS dB %.1f' % (20 * np.log10(vr), 20 * np.log10(mr)))
out = (np.clip(mix.T, -1, 1) * 32767).astype(np.int16)
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(out.tobytes())
print('ok', DUR, peak)
