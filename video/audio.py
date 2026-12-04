# -*- coding: utf-8 -*-
"""Diseño de sonido generado con numpy/scipy: música tipo tráiler + efectos.
Uso: python3 audio.py <out_dir> <duración_seg>
Genera music.wav y sfx.wav (48 kHz estéreo)."""
import sys, math, os
import numpy as np
from scipy import signal
from scipy.io import wavfile

OUT = sys.argv[1]; DUR = float(sys.argv[2]); SR = 48000
N = int(DUR * SR) + 1
rng = np.random.default_rng(7)
t = np.arange(N) / SR

def lp(x, fc, order=2): b, a = signal.butter(order, fc / (SR / 2), 'low'); return signal.lfilter(b, a, x)
def hp(x, fc, order=2): b, a = signal.butter(order, fc / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def bp(x, f1, f2, order=2): b, a = signal.butter(order, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def env_seg(a, b, fade=0.4):
    e = np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1); return e
def sm(x, s=0.05):
    k = int(s * SR); return np.convolve(x, np.ones(k) / k, 'same')

# ------------------------------------------------------------- MÚSICA
music = np.zeros((N, 2))
# secciones (inicio, fin, intensidad)
TENSE = env_seg(0.0, 10.68, 0.8) + env_seg(11.30, 27.40, 0.3) * 0.75 + env_seg(27.40, 61.9, 0.4) * 1.15 + env_seg(74.6, DUR + 1, 0.5) * 0.9
WARM = env_seg(61.7, 74.8, 0.8)
SILENT = 1 - env_seg(10.68, 11.30, 0.02)   # medio segundo de silencio
TENSE = sm(TENSE, 0.2)
# dron grave (E)
f0 = 41.2
dr = (np.sin(2 * np.pi * f0 * t) * 0.55 + np.sin(2 * np.pi * f0 * 2 * t + 0.3) * 0.35 + np.sin(2 * np.pi * f0 * 3.0 * 1.002 * t) * 0.14
      + np.sin(2 * np.pi * f0 * 1.5 * t) * 0.18)
dr *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)
music[:, 0] += dr * TENSE * 0.32; music[:, 1] += dr * TENSE * 0.32
# pad oscuro (saws filtrados, clúster menor)
def saw(f, ph=0): return 2 * ((f * t + ph) % 1) - 1
pad = np.zeros(N)
for f, a in ((82.41, 1), (98.0, .8), (123.47, .7), (164.8, .45), (174.6, .18)):
    for det in (-0.12, 0.13):
        pad += saw(f + det, rng.random()) * a
pad = lp(pad, 520, 2) * 0.05
trem = 0.7 + 0.3 * np.sin(2 * np.pi * 5.5 * t)
tension_hi = env_seg(27.4, 61.9, 1.5)
music[:, 0] += pad * TENSE * (0.7 + 0.5 * tension_hi * trem); music[:, 1] += pad * TENSE * (0.7 + 0.5 * tension_hi * trem[::-1] if False else 0.7 + 0.5 * tension_hi * trem)
# cuerdas agudas en tensión (sine cluster con trémolo)
hi = (np.sin(2 * np.pi * 659.3 * t) + 0.8 * np.sin(2 * np.pi * 698.5 * t + 1) + 0.5 * np.sin(2 * np.pi * 987.8 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
hi = lp(hi, 2500) * 0.012 * sm(tension_hi + env_seg(56.5, 61.9, 1.0) * 0.6, 0.5)
music[:, 0] += hi * 0.9; music[:, 1] += hi * 1.1
# pulsos tipo tráiler (latido)
def boom(dur=0.7, f1=75, f2=36):
    tt = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f2 + (f1 - f2) * np.exp(-tt / 0.08)) / SR
    return np.sin(ph) * np.exp(-tt / 0.22) * (1 - np.exp(-tt / 0.004))
B = boom()
def add(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i < 0: x = x[-i:]; i = 0
    if i >= N: return
    n = min(len(x), N - i)
    if x.ndim == 1:
        l = gain * math.cos((pan + 1) * math.pi / 4) * math.sqrt(2); r = gain * math.sin((pan + 1) * math.pi / 4) * math.sqrt(2)
        buf[i:i + n, 0] += x[:n] * l; buf[i:i + n, 1] += x[:n] * r
    else:
        buf[i:i + n] += x[:n] * gain
beats = []
tb = 0.6
while tb < DUR - 0.5:
    if 10.4 < tb < 11.5: tb = 11.5
    inten = 1.0
    if tb < 10.68: per = 1.3
    elif tb < 27.4: per = 1.5
    elif tb < 56.5: per = 0.95
    elif tb < 61.7: per = 1.6
    elif tb < 74.6: per = 1.5; inten = 0.5
    else: per = 1.4
    beats.append((tb, inten)); tb += per
for bt, inten in beats:
    add(music, B, bt, 0.42 * inten)
    add(music, B * 0.5, bt + 0.28, 0.25 * inten)
# pad cálido (buena noticia) - La mayor
warm = np.zeros(N)
for f, a in ((110.0, 1), (138.59, .8), (164.81, .8), (220.0, .6), (277.18, .35), (329.63, .3)):
    for det in (-0.15, 0.16):
        warm += saw(f + det, rng.random()) * a
warm = lp(warm, 1400, 2) * 0.035 * (0.85 + 0.15 * np.sin(2 * np.pi * 0.3 * t))
music[:, 0] += warm * WARM; music[:, 1] += warm * WARM
# arpegio suave en buena noticia
for k, tb in enumerate(np.arange(62.4, 74.4, 0.375)):
    f = (440.0, 554.37, 659.25, 880.0)[k % 4]
    tt = np.arange(int(0.5 * SR)) / SR
    pl = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.12) * (1 - np.exp(-tt / 0.003))
    add(music, pl, tb, 0.035, pan=0.4 * math.sin(k))
music *= SILENT[:, None]
# final: fundido corto al final
music *= np.clip((DUR - t) / 0.35, 0, 1)[:, None]

# ------------------------------------------------------------- EFECTOS
sfx = np.zeros((N, 2))
def whoosh(dur=0.7, peak=0.5, f_lo=300, f_hi=4500, direction=1):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    env = np.where(tt < peak, (tt / peak) ** 2.2, np.exp(-(tt - peak) / (dur - peak) * 4))
    # barrido de filtro por bloques
    out = np.zeros(n); blk = 512
    zi = None
    for s0 in range(0, n, blk):
        u = s0 / n; fc = f_lo + (f_hi - f_lo) * math.sin(min(1, u / max(peak / dur, 0.01)) * math.pi / 2) if u < peak / dur else f_hi - (f_hi - f_lo) * 0.8 * (u - peak / dur) / (1 - peak / dur)
        b, a = signal.butter(2, [max(80, fc * 0.5) / (SR / 2), min(SR / 2 - 100, fc * 1.6) / (SR / 2)], 'band')
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        out[s0:s0 + blk], zi = signal.lfilter(b, a, x[s0:s0 + blk], zi=zi)
    out *= env
    out /= (np.abs(out).max() + 1e-9)
    st = np.zeros((n, 2)); pan = np.linspace(-direction, direction, n) * 0.7
    st[:, 0] = out * np.cos((pan + 1) * np.pi / 4); st[:, 1] = out * np.sin((pan + 1) * np.pi / 4)
    return st

def impact(big=1.0):
    dur = 3.0; n = int(dur * SR); tt = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(30 + 70 * np.exp(-tt / 0.06)) / SR
    sub = np.sin(ph) * np.exp(-tt / (0.6 * big + 0.2)) * (1 - np.exp(-tt / 0.002))
    nz = lp(rng.normal(0, 1, n), 900) * np.exp(-tt / 0.08) * 0.8
    tail = hp(rng.normal(0, 1, n), 1800) * np.exp(-tt / 0.9) * 0.05 * big
    x = sub * 1.0 + nz * 0.5
    st = np.zeros((n, 2)); st[:, 0] = x + tail; st[:, 1] = x + np.roll(tail, 400)
    return st / np.abs(st).max()

def tick(f=2600, dur=0.06):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) * 0.6 + bp(rng.normal(0, 1, n), 1500, 6000) * 0.5) * np.exp(-tt / 0.008)
    return x / np.abs(x).max()

def ding():
    dur = 2.2; n = int(dur * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1318.5 * tt) + 0.45 * np.sin(2 * np.pi * 2637 * tt) * np.exp(-tt / 0.3) + 0.2 * np.sin(2 * np.pi * 1975.5 * tt)) * np.exp(-tt / 0.6) * (1 - np.exp(-tt / 0.004))
    return x / np.abs(x).max()

def riser(dur=1.3):
    n = int(dur * SR); tt = np.arange(n) / SR
    out = np.zeros(n); x = rng.normal(0, 1, n); blk = 1024; zi = None
    for s0 in range(0, n, blk):
        u = s0 / n; fc = 300 + 5000 * u ** 2
        b, a = signal.butter(2, [fc * 0.6 / (SR / 2), min(fc * 1.5, 20000) / (SR / 2)], 'band')
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        out[s0:s0 + blk], zi = signal.lfilter(b, a, x[s0:s0 + blk], zi=zi)
    out = out / np.abs(out).max() * (tt / dur) ** 2
    sw = np.sin(2 * np.pi * np.cumsum(150 + 500 * (tt / dur) ** 2) / SR) * (tt / dur) ** 2 * 0.3
    return out * 0.8 + sw

def pop():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(500 + 900 * np.exp(-tt / 0.02)) / SR) * np.exp(-tt / 0.03)
    return x

# barridos (centrados en el corte)
for tc, dr_ in ((13.50, -1), (16.36, 1), (27.40, 1), (56.50, -1), (71.08, 1)):
    w = whoosh(0.75, 0.42, 250, 5000, dr_); add(sfx, w, tc - 0.42, 0.30)
for tc in (31.55, 47.70):
    w = whoosh(0.8, 0.5, 120, 3500, 1); add(sfx, w, tc - 0.5, 0.30)
for tc in (61.70, 74.60):
    w = whoosh(1.1, 0.6, 150, 2500, -1); add(sfx, w, tc - 0.5, 0.17)
for tc, pn in ((0.05, 0), (4.95, -0.3), (5.80, 0.4), (7.30, -0.4), (13.62, 0), (18.84, 0), (20.15, 0.4), (21.94, 0), (39.25, 0.3), (45.0, 0), (68.0, 0)):
    w = whoosh(0.45, 0.2, 400, 6000, 1 if pn >= 0 else -1); add(sfx, w, tc - 0.15, 0.10)
# subida antes del silencio
add(sfx, riser(1.25), 10.68 - 1.25, 0.16)
# golpes (impact)
for tc, g in ((11.30, 0.95), (42.98, 0.95), (57.72, 0.8), (30.50, 0.45)):
    add(sfx, impact(g), tc, 0.62 * g)
for tc in (25.94, 41.30, 59.36, 37.62):
    add(sfx, impact(0.4), tc, 0.20)
# tic-tac de reloj en la trampa
k = 0; tb = 42.98
while tb < 56.40:
    add(sfx, tick(2600 if k % 2 == 0 else 1900), tb, 0.10 if tb < 47.7 else 0.075, pan=0.25 if k % 2 else -0.25)
    k += 1; tb += 0.5
# ding de buena noticia
add(sfx, ding(), 65.45, 0.16); add(sfx, ding() * 0.0 + ding(), 64.55, 0.05, pan=0.3)
# pop de comentario
add(sfx, pop(), 73.32, 0.12); add(sfx, pop(), 71.3, 0.06); add(sfx, pop(), 71.55, 0.06)
# llegada de la tajada al banco
add(sfx, ding() , 21.25, 0.05, pan=0.4)
# ticks del contador
for k, tb in enumerate(np.arange(25.2, 25.9, 0.06)):
    add(sfx, tick(3200, 0.03), tb, 0.025, pan=0)

for name, buf in (('music', music), ('sfx', sfx)):
    pk = np.abs(buf).max(); print(name, 'peak', pk)
    buf = np.clip(buf, -1, 1)
    wavfile.write(os.path.join(OUT, f'{name}.wav'), SR, (buf * 32767).astype(np.int16))
