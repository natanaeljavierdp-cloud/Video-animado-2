# Mezcla: voz intacta, música del primer video a -9 dB de la voz (35 %), efectos a -12 dB (25 %).
import subprocess, numpy as np, json
SR = 48000
def load(path, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()
voice = load('audio_gastos_hormiga.mp3')
N = int(np.ceil(1190 / 24 * SR)); DUR = N / SR
voice = np.pad(voice, ((0, max(0, N - len(voice))), (0, 0)))[:N]

# ---- efectos
S = {k: load(f'sfx/{k}.wav') for k in ('golpe_grave', 'golpe_suave', 'whoosh_transicion', 'whoosh_corto', 'whoosh_zoom', 'tic', 'tac', 'ding')}
t = np.arange(int(0.45 * SR)) / SR
rng = np.random.default_rng(3)
thump = np.sin(2 * np.pi * (90 * t - 60 * t ** 2)) * np.exp(-t / 0.05)
slap = rng.normal(0, 1, len(t)) * np.exp(-t / 0.012)
slap = np.convolve(slap, np.ones(6) / 6, 'same')
stamp = 0.9 * thump + 0.5 * slap
S['sello'] = np.stack([stamp, stamp], 1).astype(np.float32) / np.abs(stamp).max()
fx = np.zeros_like(voice)
def add(name, at, g=1.0):
    s = S[name]; i = int(at * SR); j = min(N, i + len(s))
    if i < N: fx[i:j] += s[:j - i] * g
for at in (1.02, 29.18): add('golpe_grave', at, 1.0)
for at in (13.10, 42.16): add('golpe_suave', at, 0.6)
for at in (4.40, 13.70, 21.70, 32.10): add('whoosh_transicion', at, 0.9)
add('whoosh_zoom', 41.80, 0.9)
for at in (2.45, 17.94, 18.48, 18.82, 19.20, 22.98, 26.0, 28.2, 38.48, 44.55): add('whoosh_corto', at, 0.6)
for at in (8.60, 9.32, 10.22, 43.36, 15.08, 15.76, 16.12): add('tac', at, 0.8)
for at in (20.82, 21.02, 21.22, 37.10, 37.36, 37.62): add('sello', at, 0.9)
for a, b in ((23.72, 24.96), (26.12, 26.95), (28.28, 29.18)):
    for at in np.arange(a, b, 0.065): add('tic', at, 0.55)
for at in (34.40, 34.66, 35.00, 35.30, 35.62, 35.96): add('tac', at, 0.6)
add('ding', 38.86, 0.8); add('ding', 3.75, 0.4)

# ---- música (la misma del primer video)
music = load('musica_dinero_sin_filtro.mp3')[:N]
music = np.pad(music, ((0, N - len(music)), (0, 0)))
env = np.ones(N, np.float32)
fi = int(0.3 * SR); env[:fi] = np.linspace(0, 1, fi)
fo = int(1.2 * SR); env[-fo:] *= np.linspace(1, 0, fo)
music *= env[:, None]

def rms_active(x, thr_db=-40):
    m = x.mean(1); w = int(0.4 * SR); n = len(m) // w
    r = np.sqrt((m[:n * w].reshape(n, w) ** 2).mean(1) + 1e-12)
    act = r[20 * np.log10(r) > 20 * np.log10(r.max()) + thr_db]
    return np.sqrt((act ** 2).mean())
v = rms_active(voice, -30)
music *= (v * 10 ** (-9 / 20)) / rms_active(music, -30)
fx *= (v * 10 ** (-12 / 20)) / rms_active(fx, -30)
mix = voice + music + fx
pk = np.abs(mix).max()
if pk > 0.97: mix *= 0.97 / pk  # proteger picos sin cambiar las proporciones
print('voz rms', 20 * np.log10(v), 'pico', pk, 'dur', DUR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', 'build/main_audio.wav'], input=mix.astype(np.float32).tobytes(), check=True)
