import numpy as np, json, pyloudnorm as pl
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR = 48000
W = '/tmp/claude-0/s/611935390629/scratchpad/work/'
sr, voice = wavfile.read(W + 'voz48.wav')
voice = voice.astype(np.float64)
VD = len(voice) / SR
MAIN = 59.5          # duración de la parte animada
CIERRE = 4.5
TOT = MAIN + CIERRE
N = int(TOT * SR)
rng = np.random.default_rng(7)
meter = pl.Meter(SR)

def db(x): return 10 ** (x / 20)

# ---------------- VOZ: solo ganancia (+ limitador de picos transparente) -------------
def peak_limit(x, ceil=db(-1.0), look=0.008, rel=0.15):
    a = np.abs(x)
    need = np.minimum(1.0, ceil / np.maximum(a, 1e-9))
    L = int(look * SR)
    g = -maximum_filter1d(-need, size=2 * L + 1)  # mínimo en ventana (lookahead)
    # suavizado: ataque instantáneo dentro de ventana, release exponencial
    out = np.empty_like(g); cur = 1.0; k = np.exp(-1 / (rel * SR))
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else g[i] + (cur - g[i]) * k
        out[i] = cur
    out = uniform_filter1d(out, L)  # pequeño suavizado
    out = np.minimum(out, g * 1.0 + 0) if False else out
    return x * np.minimum(out, 1.0)

gain = -14.0 - meter.integrated_loudness(voice)
v = voice * db(gain)
for _ in range(6):
    vl = peak_limit(v)
    L = meter.integrated_loudness(vl)
    v = v * db(-14.0 - L)
vl = peak_limit(v)
vl = np.clip(vl, -db(-1.0), db(-1.0))
print('voz LUFS', meter.integrated_loudness(vl), 'pico dB', 20 * np.log10(np.abs(vl).max()))
VOICE = np.zeros(N); VOICE[:len(vl)] = vl

# envolvente de habla (para ducking)
env = uniform_filter1d(np.abs(VOICE), int(0.05 * SR))
speech = (env > db(-40)).astype(float)
speech = maximum_filter1d(speech, int(0.35 * SR))
duck = uniform_filter1d(speech, int(0.25 * SR))  # 0..1 suave

# ---------------- MÚSICA original (sintetizada, libre de derechos) -------------------
t = np.arange(N) / SR
def note(f): return 440 * 2 ** ((f - 69) / 12)
chords = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 48, 57, 60], [48, 55, 60, 64],
          [50, 57, 62, 65], [43, 50, 58, 62], [45, 52, 57, 61], [50, 57, 62, 65]]
CH = 4.0
music = np.zeros(N)
for ci in range(int(TOT / CH) + 2):
    ch = chords[ci % len(chords)]
    s0 = ci * CH - 0.6; s1 = s0 + CH + 1.6
    i0 = max(0, int(s0 * SR)); i1 = min(N, int(s1 * SR))
    if i0 >= i1: continue
    tt = t[i0:i1] - s0
    envc = np.minimum(1, tt / 1.2) * np.minimum(1, np.maximum(0, (s1 - s0 - tt)) / 1.2)
    seg = np.zeros(i1 - i0)
    for k, m in enumerate(ch):
        f = note(m)
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            ph = rng.uniform(0, 6.28)
            seg += (np.sin(2 * np.pi * ff * tt + ph) + 0.35 * np.sin(4 * np.pi * ff * tt + ph)
                    + 0.12 * np.sin(6 * np.pi * ff * tt)) * (0.7 if k == 0 else 0.45)
    music[i0:i1] += seg * envc
# bajo profundo
bass = np.zeros(N)
for ci in range(int(TOT / CH) + 1):
    f = note(chords[ci % len(chords)][0] - 12)
    i0 = int(ci * CH * SR); i1 = min(N, int((ci + 1) * CH * SR))
    tt = t[i0:i1] - ci * CH
    bass[i0:i1] = np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / 0.4) * np.exp(-tt / 5)
music += bass * 0.9
# campanitas (arpegio suave, misterioso)
bell = np.zeros(N)
pent = [74, 77, 81, 79, 86, 84, 77, 81]
for k, bt in enumerate(np.arange(0.5, TOT, 1.33)):
    ch = chords[int(bt / CH) % len(chords)]
    m = ch[(k * 3) % 4] + 24 if k % 3 else pent[k % len(pent)]
    f = note(m); i0 = int(bt * SR); L = int(2.5 * SR); i1 = min(N, i0 + L)
    tt = t[:i1 - i0]
    bell[i0:i1] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 3)) * np.exp(-tt * 1.6) * 0.2
music += bell
music = sosfilt(butter(2, 2200, 'low', fs=SR, output='sos'), music)
# reverb sencilla para la música (no se aplica a la voz)
def simple_reverb(x, mix=0.35):
    ir_len = int(2.2 * SR); ir = rng.standard_normal(ir_len) * np.exp(-np.arange(ir_len) / (0.55 * SR))
    ir = sosfilt(butter(2, 3000, 'low', fs=SR, output='sos'), ir); ir /= np.abs(ir).sum() ** 0.5 * 30
    from scipy.signal import fftconvolve
    w = fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + w * mix * (np.std(x) / (np.std(w) + 1e-9))
music = simple_reverb(music)
# envolvente global: fade in, momento suave en ¿Dónde estás tú?, fade out en el cierre
genv = np.ones(N)
genv *= np.clip(t / 1.5, 0, 1)
genv *= np.interp(t, [0, 44.0, 45.0, 48.4, 49.5, TOT], [1, 1, 0.8, 0.8, 1, 1])
genv *= np.interp(t, [0, MAIN + 0.5, TOT - 0.3, TOT], [1, 1, 0, 0])
music *= genv

# ---------------- EFECTOS (sintetizados) -----------------------------------------
sfx = np.zeros(N)
def add(sig, at, g=1.0):
    i0 = int(at * SR); i1 = min(N, i0 + len(sig)); sfx[i0:i1] += sig[:i1 - i0] * g
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def whoosh(d=0.9, lo=300, hi=2500):
    n = int(d * SR); x = rng.standard_normal(n); out = np.zeros(n); B = 8
    for b in range(B):
        sl = slice(b * n // B, (b + 1) * n // B)
        fc = lo + (hi - lo) * np.sin(np.pi * (b + .5) / B)
        out[sl] = bp(x, fc * 0.7, fc * 1.3)[sl]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return out * e
def boom(d=1.8):
    n = int(d * SR); tt = np.arange(n) / SR
    f = 55 * np.exp(-tt * 1.5) + 32
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-tt * 2.6) + lp(rng.standard_normal(n), 180) * np.exp(-tt * 9) * 0.6
    return x * np.minimum(1, tt / 0.004)
def page(d=0.55):
    n = int(d * SR); x = rng.standard_normal(n)
    e = np.exp(-((np.linspace(0, 1, n) - 0.35) ** 2) / 0.03) + 0.3 * np.exp(-np.linspace(0, 1, n) * 8)
    crackle = (rng.random(n) > 0.997) * rng.standard_normal(n) * 3
    return bp(x + crackle, 1200, 7000) * e
def rustle(d):
    n = int(d * SR); x = bp(rng.standard_normal(n), 1500, 6000)
    mod = uniform_filter1d(np.abs(rng.standard_normal(n)), int(0.04 * SR)) ** 2
    e = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.3 * SR))
    return x * mod * e
def river(d):
    n = int(d * SR); x = bp(rng.standard_normal(n), 400, 3500)
    mod = 0.6 + 0.4 * uniform_filter1d(rng.standard_normal(n), int(0.08 * SR)) * 8
    e = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.6 * SR))
    return x * np.clip(mod, 0.2, 1.4) * e
def bird(at, total):
    out = np.zeros(int(total * SR))
    for k in range(int(total * 2.2)):
        st = rng.uniform(0, total - 0.4); n = int(rng.uniform(0.06, 0.14) * SR); tt = np.arange(n) / SR
        f0 = rng.uniform(2800, 4200); f = f0 + 900 * np.sin(2 * np.pi * rng.uniform(8, 18) * tt)
        ch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2
        i0 = int(st * SR); out[i0:i0 + n] += ch * rng.uniform(0.3, 1)
    return out
def shimmer(d=2.0):
    n = int(d * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for m in [86, 89, 93, 98, 101]:
        x += np.sin(2 * np.pi * note(m) * tt + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(3, 7) * tt))
    return x * np.sin(np.pi * tt / d) ** 2 * 0.3

add(whoosh(0.8), 0.05, 0.7)
add(whoosh(0.45, 1200, 5000), 1.45, 0.8)      # tachado
add(boom(), 3.0, 1.4)                          # freeze 1
add(page(), 4.3)
add(river(4.4), 4.3, 0.35); add(bird(4.4, 4.3), 4.4, 0.25)
add(shimmer(2.2), 8.55, 0.8)
add(whoosh(1.0, 200, 1500), 12.45, 0.8)
add(shimmer(1.6), 14.3, 0.6)
add(page(), 16.7)
add(rustle(1.2), 17.1, 0.8)
add(whoosh(0.5, 600, 3000), 22.2, 0.6); add(whoosh(0.5, 600, 3000), 23.55, 0.6)
add(page(), 26.6)
add(boom(), 29.15, 1.4)                        # freeze 2
add(whoosh(0.7), 29.8, 0.6)
add(rustle(5.2), 30.0, 0.8)
add(shimmer(1.8), 36.0, 0.6)
add(whoosh(0.6, 500, 2500), 38.2, 0.5)
add(whoosh(1.2, 150, 900), 40.1, 0.8)
add(rustle(2.2), 41.4, 0.6)
add(shimmer(3.0), 44.0, 0.9)
add(bird(4.8, 4.5), 49.0, 0.18)
add(page(), 53.8)

# ---------------- MEZCLA por loudness ---------------------------------------------
def lufs_active(x, thr=db(-60)):
    a = x[np.abs(uniform_filter1d(np.abs(x), SR // 10)) > thr]
    return meter.integrated_loudness(a) if len(a) > SR else -70
mL = meter.integrated_loudness(music[: int(MAIN * SR)])
MUS_T = -14.0 - 9.0                       # -9 dB respecto a la voz
music *= db(MUS_T - mL)
music *= db(-3.0 * duck)                  # ducking adicional de 3 dB mientras habla
sL = lufs_active(sfx)
SFX_T = -14.0 - 12.0                      # -12 dB respecto a la voz
sfx *= db(SFX_T - sL)
vpk = np.abs(VOICE).max()
spk = np.abs(sfx).max()
if spk > vpk * db(-6): sfx *= vpk * db(-6) / spk   # ningún efecto con picos sobre la voz
mpk = np.abs(music).max()
if mpk > vpk * db(-8): music *= vpk * db(-8) / mpk

# ---- control local: los fondos nunca se acercan a la voz ----
hp = butter(2, 120, 'high', fs=SR, output='sos')
def wrms(x, win=0.2):
    y = sosfilt(hp, x) ** 2
    return 10 * np.log10(uniform_filter1d(y, int(win * SR)) + 1e-12)
Vd = wrms(VOICE); Vd_s = maximum_filter1d(Vd, int(0.3 * SR))
def local_cap(x, margin):
    Xd = wrms(x)
    lim = np.where(Vd_s > -45, Vd_s - margin, 0)   # sin voz: sin límite extra
    g = np.minimum(0, lim - Xd)
    g = -maximum_filter1d(-g, int(0.3 * SR)); g = uniform_filter1d(g, int(0.15 * SR))
    return x * db(g)
sfx = local_cap(sfx, 14.0)
music = local_cap(music, 14.0)
bed = music + sfx
room = np.clip((db(-1.0) - np.abs(VOICE)) / np.maximum(np.abs(bed), 1e-9), 0, 1)
room = -maximum_filter1d(-room, int(0.02 * SR)); room = uniform_filter1d(room, int(0.02 * SR))
music *= room; sfx *= room
mix = VOICE + music + sfx
pk = np.abs(mix).max()
if pk > db(-1.0): print('AVISO pico mezcla', 20 * np.log10(pk))
mix = np.clip(mix, -0.999, 0.999)
report = dict(
    voz=meter.integrated_loudness(VOICE[:int(VD * SR)]),
    musica=meter.integrated_loudness(music[:int(MAIN * SR)]),
    sfx=lufs_active(sfx),
    mezcla=meter.integrated_loudness(mix[:int(MAIN * SR)]),
    pico_voz=20 * np.log10(vpk), pico_sfx=20 * np.log10(np.abs(sfx).max()),
    pico_musica=20 * np.log10(np.abs(music).max()), pico_mezcla=20 * np.log10(np.abs(mix).max()))
print(json.dumps(report, indent=1))
wavfile.write(W + 'mix.wav', SR, np.stack([mix, mix], 1).astype(np.float32))
wavfile.write(W + 'music_only.wav', SR, music.astype(np.float32))
wavfile.write(W + 'sfx_only.wav', SR, sfx.astype(np.float32))
