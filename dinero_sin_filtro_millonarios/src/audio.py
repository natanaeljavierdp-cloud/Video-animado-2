# -*- coding: utf-8 -*-
"""Pista de efectos + mezcla final con la regla fija de Dinero Sin Filtro."""
import sys, os, subprocess, json, math
import numpy as np, pyloudnorm as pyln
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
SR = 48000
DUR = R.NFR / R.FPS
B = 'build'

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def save(path, a):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', path], input=a.astype(np.float32).tobytes())

S = {n: load(f'assets/sfx/{n}.wav') for n in ['tac', 'tic', 'golpe_grave', 'golpe_suave', 'whoosh_transicion', 'whoosh_corto', 'whoosh_zoom', 'ding']}
for k in S: S[k] /= (np.abs(S[k]).max() + 1e-9)
for k in ('golpe_grave', 'golpe_suave'):   # cola corta para no pisar la frase siguiente
    a = S[k][:int(1.1 * SR)].copy(); n = len(a)
    a *= np.clip((1.1 - np.arange(n) / SR) / 0.6, 0, 1)[:, None] ** 2
    S[k] = a
N = int(math.ceil(DUR * SR))
sfx = np.zeros((N, 2), np.float32)
ev = []
def add(name, t, g):
    if t < 0: t = 0
    i = int(t * SR); a = S[name]; n = min(len(a), N - i)
    if n > 0: sfx[i:i + n] += a[:n] * g; ev.append((round(t, 2), name))

ws, we = R.ws, R.we
for sc in R.SCENES[1:]: add('whoosh_transicion', sc['t0'] - .3, .55)
for c in R.CHUNKS:                       # clic suave en cada palabra grande
    for it in R.chunk_layout(c):
        if it['big']: add('tac', ws(it['i']) - .04, .22)
for t0, d in ((ws(5), we(6) - ws(5) + .5), (ws(61) - .1, .7)):   # tic de contadores
    t = t0
    while t < t0 + d: add('tic', t, .16); t += .075
for ti in R.IMPACTS:
    add('whoosh_zoom', ti - .32, .3); add('golpe_grave', ti, .32)
for ti in R.GOLPES_STACK: add('golpe_grave', ti, .3)
add('golpe_suave', ws(111), .4); add('ding', ws(112), .35)
add('ding', ws(58), .3)
for t in (.55, 1.2, ws(31) + .2, ws(41), ws(53), ws(58), ws(63)): add('whoosh_corto', t, .4)
save(f'{B}/sfx.wav', sfx)

meter = pyln.Meter(SR)
voice = load('assets/voz.mp3')
# música: compresión suave para que no tenga picos que compitan con la voz
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'assets/musica_dinero_sin_filtro.mp3', '-af',
                f'atrim=0:{DUR + 1:.3f},acompressor=threshold=0.05:ratio=6:attack=20:release=400:makeup=1,dynaudnorm=f=500:g=31:m=4',
                '-ar', str(SR), '-ac', '2', f'{B}/musica_comp.wav'], check=True)
music = load(f'{B}/musica_comp.wav')[:N]
def gain_to(a, target=-14.0):
    return 10 ** ((target - meter.integrated_loudness(a)) / 20)
gv, gm = gain_to(voice), gain_to(music)
# efectos: pico del bus = 25% del pico de la voz normalizada
gs = 0.25 * np.abs(voice * gv).max() / np.abs(sfx).max()
json.dump(dict(gv=gv, gm=gm, gs=gs), open(f'{B}/ganancias.json', 'w'))
print('ganancias', gv, gm, gs)
fade_out = DUR - 2.0
fc = (f"[0:a]aresample={SR},volume={gv:.5f},apad=whole_dur={DUR:.3f},asplit=2[v][vsc];"
      f"[1:a]aresample={SR},atrim=0:{DUR:.3f},volume={gm * 0.35:.5f},afade=t=in:d=1.5,afade=t=out:st={fade_out:.3f}:d=2.0[m];"
      f"[m][vsc]sidechaincompress=threshold=0.015:ratio=8:attack=50:release=300:makeup=1[md];"
      f"[2:a]volume={gs:.5f}[s];"
      f"[v][md][s]amix=inputs=3:normalize=0:duration=first,"
      f"alimiter=limit=0.82:attack=5:release=60:level=disabled,atrim=0:{DUR:.3f}[out]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'assets/voz.mp3', '-i', f'{B}/musica_comp.wav', '-i', f'{B}/sfx.wav',
                '-filter_complex', fc, '-map', '[out]', '-c:a', 'pcm_f32le', '-ar', str(SR), f'{B}/mezcla.wav'], check=True)
# control: la voz debe dominar a la música+efectos en todo momento
mix = load(f'{B}/mezcla.wav')
print('LUFS mezcla', meter.integrated_loudness(mix))
json.dump(ev, open(f'{B}/eventos_sfx.json', 'w'))
