# -*- coding: utf-8 -*-
"""Musica suave y efectos sintetizados (originales, libres de derechos).
Uso: python audio.py salida_dir"""
import sys, os, wave
import numpy as np

SR = 44100
DUR = 67.474
N = int(SR * DUR) + 1
rng = np.random.default_rng(7)

def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1.0) * np.exp(-t / d)

def lp(x, alpha):
    y = np.zeros_like(x); acc = 0.0
    # filtro de un polo (vectorizado por bloques sencillos)
    from scipy.signal import lfilter
    return lfilter([alpha], [1, alpha - 1], x)

# ------------------------------------------------------------------ musica
def music():
    out = np.zeros(N)
    bpm = 104; beat = 60 / bpm
    def note(f, t0, dur, amp, kind='pluck'):
        i0 = int(t0 * SR); n = int(dur * SR)
        if i0 >= N: return
        n = min(n, N - i0)
        t = np.arange(n) / SR
        if kind == 'pluck':   # tipo marimba
            s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
            s *= env(n, 0.004, 0.35)
        elif kind == 'bass':
            s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)
            s *= env(n, 0.01, 0.5)
        else:  # pad
            s = sum(np.sin(2 * np.pi * f * k * t + k) / k for k in (1, 2, 3)) * 0.5
            s *= np.minimum(t / 0.4, 1) * np.minimum((dur - t) / 0.4, 1)
        out[i0:i0 + n] += amp * s
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]  # C G Am F
    roots = [48, 43, 45, 41]
    bar = 4 * beat
    nb = int(DUR / bar) + 1
    melody = [72, 74, 76, 79, 76, 74, 72, 67]
    for b in range(nb):
        t0 = b * bar
        ci = b % 4; ch = chords[ci]
        note(mid(roots[ci]), t0, bar, 0.22, 'bass')
        note(mid(roots[ci] + 7), t0 + 2 * beat, 2 * beat, 0.12, 'bass')
        for k, m in enumerate(ch):
            note(mid(m), t0, bar, 0.05, 'pad')
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12]
        for s in range(8):
            note(mid(arp[s % 4]), t0 + s * beat / 2, beat, 0.10 if s % 2 == 0 else 0.07)
        if b % 2 == 1:
            for s in range(4):
                note(mid(melody[(b * 4 + s) % 8]), t0 + s * beat, beat * 0.9, 0.06)
        # shaker suave
        for s in range(8):
            i0 = int((t0 + s * beat / 2) * SR); n = int(0.06 * SR)
            if i0 + n < N:
                nz = rng.standard_normal(n) * env(n, 0.002, 0.015)
                nz = np.diff(np.concatenate([[0], nz]))
                out[i0:i0 + n] += 0.03 * nz * (1.0 if s % 2 else 0.6)
    out /= np.max(np.abs(out)) + 1e-9
    t = np.arange(N) / SR
    out *= np.minimum(t / 1.5, 1) * np.clip((DUR - t) / 1.5, 0, 1)
    return out * 0.9

# ------------------------------------------------------------------ efectos
def place(buf, t0, s, amp):
    i0 = int(t0 * SR); n = min(len(s), N - i0)
    buf[i0:i0 + n] += amp * s[:n]

def whoosh(d=0.9):
    n = int(d * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    from scipy.signal import butter, sosfilt
    out = np.zeros(n); seg = 512
    for i in range(0, n, seg):
        f = 300 + 2500 * np.sin(np.pi * min(1, i / n)) ** 2
        sos = butter(2, [f * 0.6, f * 1.4], btype='band', fs=SR, output='sos')
        out[i:i + seg] = sosfilt(sos, nz[i:i + seg])
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return out * e / (np.max(np.abs(out * e)) + 1e-9)

def splash(d=0.7, big=False):
    n = int(d * SR); t = np.arange(n) / SR
    from scipy.signal import butter, sosfilt
    nz = sosfilt(butter(2, [200, 1800 if big else 1200], btype='band', fs=SR, output='sos'), rng.standard_normal(n))
    e = np.exp(-t / (0.25 if big else 0.12)) * np.minimum(t / 0.02, 1)
    s = nz * e
    # burbujas
    for k in range(10 if big else 5):
        t0 = rng.uniform(0, d * 0.6); f0 = rng.uniform(400, 1000)
        i0 = int(t0 * SR); m = int(0.06 * SR)
        if i0 + m < n:
            tt = np.arange(m) / SR
            s[i0:i0 + m] += 0.6 * np.sin(2 * np.pi * (f0 + 3000 * tt) * tt) * np.exp(-tt / 0.02)
    return s / (np.max(np.abs(s)) + 1e-9)

def click():
    n = int(0.06 * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 2400 * t) * 0.6 + rng.standard_normal(n) * 0.5) * np.exp(-t / 0.006)
    s += 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.012)
    return s / np.max(np.abs(s))

def pop():
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t / 0.04) + 180
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07) * np.minimum(t / 0.003, 1)
    return s / np.max(np.abs(s))

def zap():
    n = int(0.12 * SR); t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * (1800 - 6000 * t) * t)) * 0.3 + rng.standard_normal(n) * 0.3
    s *= np.exp(-t / 0.03)
    return s / np.max(np.abs(s))

def sfx():
    b = np.zeros(N)
    place(b, 4.40, whoosh(1.0), 0.55)
    place(b, 64.70, whoosh(0.6), 0.25)
    for t in (27.40, 28.15): place(b, t, splash(0.6), 0.22)
    place(b, 34.20, splash(0.6), 0.16)
    place(b, 37.90, splash(1.2, True), 0.30)
    place(b, 39.10, splash(0.9, True), 0.30)
    place(b, 49.70, click(), 0.45)
    place(b, 56.40, click(), 0.45); place(b, 56.43, click(), 0.3)
    place(b, 60.92, click(), 0.4)
    place(b, 64.86, pop(), 0.5)
    place(b, 8.15, pop(), 0.18)
    for i in range(6): place(b, 62.35 + i * 0.32, zap(), 0.07)
    return b

if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    write(os.path.join(od, 'music.wav'), music())
    write(os.path.join(od, 'sfx.wav'), sfx())
    print('ok')
