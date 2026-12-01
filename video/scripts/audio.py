#!/usr/bin/env python3
"""Música de fondo suave + efectos sintetizados (100% propios, libres de derechos) y mezcla con la voz.
Uso: python3 audio.py <narracion.mp3> <salida.wav> <duracion_total_s> <fin_musica_s>
"""
import subprocess, sys
import numpy as np

SR = 48000
rng = np.random.default_rng(7)

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def env(n, a, r):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e *= np.exp(-np.arange(n) / (r * SR)); return e

def tone(f, dur, a=0.005, r=0.3, harm=(1.0,), detune=0.0):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, h in enumerate(harm, 1):
        y += h * np.sin(2 * np.pi * f * k * t * (1 + detune))
    return y * env(n, a, r)

def lp(x, alpha):
    # filtro paso bajo de un polo (simple)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += alpha * (x[i] - acc); y[i] = acc
    return y

def lp_fast(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode="same")

NOTE = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- música
def music(dur, end):
    n0 = int(dur * SR); n = n0 + 10 * SR; L = np.zeros(n); R = np.zeros(n)
    bpm = 96; beat = 60 / bpm; bar = 4 * beat
    # I - V - vi - IV en Do mayor (cálido, positivo)
    prog = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [57, 60, 64, 69]), (41, [57, 60, 65, 69])]
    t0 = 0.0; i = 0
    while t0 < end:
        root, ch = prog[i % 4]
        # pad suave
        for m in ch[:3]:
            d = bar + .3
            y = tone(NOTE(m), d, a=.6, r=3.0, harm=(1, .25, .08)) * .045
            y *= np.minimum(1, (d - np.arange(len(y)) / SR) / .5).clip(0, 1)
            s = int(t0 * SR); e = min(n, s + len(y))
            L[s:e] += y[:e - s] * .9; R[s:e] += y[:e - s]
        # bajo
        for b in (0, 2):
            y = tone(NOTE(root - 12 + 12), beat * 1.8, a=.01, r=.5, harm=(1, .3)) * .07
            s = int((t0 + b * beat) * SR); e = min(n, s + len(y)); L[s:e] += y[:e - s]; R[s:e] += y[:e - s]
        # arpegio tipo marimba (corcheas)
        arp = ch + [ch[2] + 12, ch[1] + 12, ch[3], ch[1]]
        for k in range(8):
            if (i % 2 == 1 and k in (3, 7)): continue
            m = arp[k % len(arp)] + 12
            y = tone(NOTE(m), .5, a=.002, r=.12, harm=(1, 0, .18, 0, .05)) * .05
            s = int((t0 + k * beat / 2) * SR); e = min(n, s + len(y))
            pan = .5 + .3 * np.sin(k)
            L[s:e] += y[:e - s] * (1 - pan) * 1.6; R[s:e] += y[:e - s] * pan * 1.6
        # percusión ligera: bombo suave + shaker
        for b in range(4):
            tb = t0 + b * beat
            if b in (0, 2):
                nn = int(.25 * SR); tt = np.arange(nn) / SR
                f = 50 + 70 * np.exp(-tt * 30)
                y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14) * .09
                s = int(tb * SR); e = min(n, s + nn); L[s:e] += y[:e - s]; R[s:e] += y[:e - s]
            for off in (0, .5):
                nn = int(.06 * SR)
                y = np.diff(rng.standard_normal(nn + 1)) * np.exp(-np.arange(nn) / (.012 * SR)) * (.012 if off else .007)
                s = int((tb + off * beat) * SR); e = min(n, s + nn); L[s:e] += y[:e - s] * .8; R[s:e] += y[:e - s]
        t0 += bar; i += 1
    # entrada y salida (termina antes del cierre)
    L = L[:n0]; R = R[:n0]
    t = np.arange(n0) / SR
    g = np.clip(t / 1.5, 0, 1) * np.clip((end - t) / 3.0, 0, 1)
    return L * g, R * g

# ---------------------------------------------------------------- efectos
def sfx_pop():
    nn = int(.09 * SR); tt = np.arange(nn) / SR
    f = 380 + 900 * (tt / .09)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 45) * .22

def sfx_click(v=.16):
    nn = int(.018 * SR); y = np.diff(rng.standard_normal(nn + 1)) * np.exp(-np.arange(nn) / (.003 * SR))
    y += tone(2200, .018, a=.0005, r=.004) * .5
    return y * v

def sfx_tick():
    return tone(1800, .03, a=.0005, r=.006) * .06

def sfx_bubbles(d=1.0, cnt=7):
    nn = int(d * SR); y = np.zeros(nn)
    for k in range(cnt):
        s = int(rng.uniform(0, d - .1) * SR); m = int(.07 * SR); tt = np.arange(m) / SR
        f0 = rng.uniform(500, 900); f = f0 * (1 + tt * 14)
        b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / .07) * .09
        y[s:s + m] += b[:len(y[s:s + m])]
    return y

def sfx_ding():
    y = tone(1318.5, 2.2, a=.002, r=.6, harm=(1, .0, .35, 0, .12)) * .22
    y += tone(1975.5, 2.2, a=.002, r=.4) * .08
    return y

def sfx_thud():
    nn = int(.35 * SR); tt = np.arange(nn) / SR
    f = 45 + 90 * np.exp(-tt * 25)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 10) * .35
    y += lp_fast(rng.standard_normal(nn), 30) * np.exp(-tt * 30) * .25
    return y

def sfx_whoosh(d=.45):
    nn = int(d * SR); tt = np.arange(nn) / SR
    y = lp_fast(rng.standard_normal(nn), 12) * np.sin(np.pi * tt / d) ** 2 * .05
    return y

def sfx_alert():
    return np.concatenate([tone(880, .16, a=.005, r=.1) * .09, tone(660, .25, a=.005, r=.15) * .09])

def sfx_check():
    return np.concatenate([sfx_click(.12), tone(1046.5, .25, a=.003, r=.08, harm=(1, .2)) * .08])

POPS = [0.10, 0.55, 0.9, 1.3, 3.35, 3.9, 4.3, 6.3, 7.70, 10.7, 12.62, 15.0, 17.4, 18.45, 21.3, 22.12, 22.9,
        24.8, 28.1, 28.5, 28.94, 30.4, 30.9, 31.85, 32.96, 33.78, 37.12, 39.3, 40.8, 41.94, 42.8, 46.5, 47.6,
        53.85, 54.3, 54.55, 55.4, 57.7, 67.9, 69.3, 69.6, 70.84, 72.14, 76.7, 78.1, 80.3, 81.1, 81.66, 82.1,
        82.64, 82.9, 84.5, 86.9]
CHECKS = [41.0, 63.84, 65.30, 66.48, 69.8]
WHOOSH = [3.1, 7.4, 9.45, 18.2, 31.55, 38.75, 50.85, 62.1, 71.8, 80.05, 84.25]
BUBBLES = [(0.0, 1.0), (5.4, 1.4), (33.6, 1.5), (84.6, 1.2)]

def place(buf, y, t, g=1.0):
    s = int(t * SR); e = min(len(buf), s + len(y))
    if s < len(buf): buf[s:e] += y[:e - s] * g

if __name__ == "__main__":
    voice_p, out, dur, mend = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    n = int(round(dur * SR))
    v = load(voice_p)
    v = v / (np.max(np.abs(v)) + 1e-9) * 0.89
    voice = np.zeros(n); voice[:min(n, len(v))] = v[:n]
    mL, mR = music(dur, mend)
    fx = np.zeros(n)
    for t in POPS: place(fx, sfx_pop(), t, .8)
    for t in CHECKS: place(fx, sfx_check(), t)
    for t in WHOOSH: place(fx, sfx_whoosh(), t)
    for t, d in BUBBLES: place(fx, sfx_bubbles(d), t)
    for k in np.arange(16.30, 17.70, 0.075): place(fx, sfx_tick(), k)
    for k in np.arange(48.5, 49.4, 0.12): place(fx, sfx_tick(), k)
    place(fx, sfx_alert(), 51.2); place(fx, sfx_alert(), 53.82)
    place(fx, sfx_thud(), 75.03); place(fx, sfx_ding(), 74.95)
    # mezcla: voz al frente, música baja (con ligero "ducking" cuando hay voz)
    venv = np.convolve(np.abs(voice), np.ones(int(.25 * SR)) / int(.25 * SR), mode="same")
    duck = 1 - .35 * np.clip(venv / .05, 0, 1)
    mus_g = 0.55
    L = voice + mL * mus_g * duck + fx * .9
    R = voice + mR * mus_g * duck + fx * .9
    # fundido final junto con la imagen
    t = np.arange(n) / SR
    g = np.clip((dur - t) / .8, 0, 1); L *= g; R *= g
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
    if peak > .97: L *= .97 / peak; R *= .97 / peak
    st = np.stack([L, R], 1).astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", out], input=st.tobytes(), check=True)
    print("ok", out, dur, "s  pico", peak)
