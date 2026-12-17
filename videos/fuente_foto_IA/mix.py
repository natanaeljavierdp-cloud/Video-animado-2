import numpy as np, soundfile as sf, pyloudnorm as pyln, subprocess
SR = 48000
VO = 0.30
import timewarp as _tw; TOTAL = round(_tw.NEW_END + VO + 0.8, 2)
from timewarp import warp, NEW_END
def v(x): return warp(x) + VO
meter = pyln.Meter(SR)

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'voz.mp3', '-ar', str(SR), '-ac', '2', 'voz48.wav'], check=True)
voice, _ = sf.read('voz48.wav')
L_v = meter.integrated_loudness(voice)
g_v = 10 ** ((-14 - L_v) / 20)
pk_lim = 10 ** (-1 / 20) / np.abs(voice).max()      # techo -1 dBFS sin procesar la voz
g_v = min(g_v, pk_lim)
VL = L_v + 20 * np.log10(g_v)                      # nivel real de la voz
print('voz objetivo LUFS', round(VL, 2))
voice = voice * g_v                      # SOLO ganancia, sin ningún otro proceso
print('voz LUFS antes', round(L_v, 2), 'ganancia dB', round(20 * np.log10(g_v), 2), 'pico', round(20 * np.log10(np.abs(voice).max()), 2))

N = int(TOTAL * SR)
V = np.zeros((N, 2)); s0 = int(VO * SR); V[s0:s0 + len(voice)] = voice[:N - s0]

# Música a -9 dB respecto a la voz (-23 LUFS)
music, _ = sf.read('music.wav'); music = music[:N]
if len(music) < N: music = np.pad(music, ((0, N - len(music)), (0, 0)))
music *= 10 ** (((VL - 9) - meter.integrated_loudness(music[:int(70 * SR)])) / 20)

# Ducking (sidechain con la voz): envolvente de la voz -> reducción de la música
env = np.abs(V).max(1)
win = int(0.02 * SR)
env = np.convolve(env, np.ones(win) / win, 'same')
thr = 10 ** (-40 / 20)
speaking = (env > thr).astype(float)
# ataque 60 ms, liberación 450 ms
a_att = np.exp(-1 / (0.06 * SR)); a_rel = np.exp(-1 / (0.45 * SR))
from scipy.signal import lfilter
# suavizado asimétrico simple en bloques
g = np.zeros(N); cur = 0.0
blk = 240
for i in range(0, N, blk):
    tgt = speaking[i:i + blk].max()
    coef = a_att if tgt > cur else a_rel
    cur = tgt + (cur - tgt) * coef ** blk
    g[i:i + blk] = cur
DUCK_DB = -6.0
duck = 10 ** (DUCK_DB * g / 20)
music *= duck[:, None]

# Efectos a -12 dB respecto a la voz (-26 LUFS cada uno, medidos individualmente)
def sfx(name, t, extra_db=0):
    x, _ = sf.read(name)
    pad = np.pad(x, ((0, max(0, int(0.5 * SR) - len(x))), (0, 0)))
    L = meter.integrated_loudness(pad)
    x = x * 10 ** (((VL - 12) + extra_db - L) / 20)
    i = int(t * SR); n = min(len(x), N - i)
    return i, x[:n]
FX = np.zeros((N, 2))
for name, t in [('sfx_boom.wav', v(13.00)),
                ('sfx_glitch.wav', v(29.35)),
                ('sfx_sello.wav', v(29.35) + 0.30),
                ('sfx_mazo.wav', v(35.12)),
                ('sfx_mazo.wav', v(50.38))]:
    i, x = sfx(name, t); FX[i:i + len(x)] += x

bed = music + FX
mix = V + bed
pk = np.abs(mix).max()
print('pico mezcla dBFS', round(20 * np.log10(pk), 2))
# Protección: si voz+fondo superaran 0 dBFS, se baja SOLO el fondo en ese instante (la voz queda intacta)
CEIL = 0.99
B = 480
gb = np.ones(N)
for i in range(0, N, B):
    vv = V[i:i + B]; bb = bed[i:i + B]
    if np.abs(vv + bb).max() > CEIL:
        lo, hi = 0.0, 1.0
        for _ in range(20):
            m = (lo + hi) / 2
            if np.abs(vv + m * bb).max() > CEIL: hi = m
            else: lo = m
        gb[i:i + B] = lo
from scipy.ndimage import minimum_filter1d, uniform_filter1d
gb = uniform_filter1d(minimum_filter1d(gb, 4800), 2400)
gb = np.minimum(gb, 1)
mix = V + bed * gb[:, None]
# verificación final
pk = np.abs(mix).max(); print('pico final dBFS', round(20*np.log10(pk),2))
print('LUFS mezcla', round(meter.integrated_loudness(mix), 2), '| voz sola', round(meter.integrated_loudness(V[s0:s0 + len(voice)]), 2),
      '| música (ducked)', round(meter.integrated_loudness(music), 2))
sf.write('main_audio.wav', mix, SR, subtype='PCM_24')
