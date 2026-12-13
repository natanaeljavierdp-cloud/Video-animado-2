# Mezcla: voz (solo ganancia a -14 LUFS), musica sintetizada propia (libre de derechos) -9 dB con ducking,
# efectos sintetizados -12 dB. Salida: mix.wav 48 kHz estereo.
import json, math, os, re, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = '/tmp/claude-0/s/995693761875/scratchpad'
SR = 48000
DUR = 55.954
N = int(DUR * SR)
rng = np.random.default_rng(7)

def wav_write(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    import wave
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()

def mmax(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-v', 'verbose', '-i', path, '-af', 'ebur128=framelog=verbose', '-f', 'null', '-'], capture_output=True, text=True).stderr
    vals = [float(x) for x in re.findall(r' M:\s*(-?[\d.]+)', r)]
    return max(vals)

def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
    pk = re.findall(r'Peak:\s+(-?[\d.inf]+) dBFS', r)
    return I, (float(pk[-1]) if pk else None)

# ---------------- voz ----------------
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'voz.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
wav_write(SCR + '/v_raw.wav', voice)
Iv, pv = lufs(SCR + '/v_raw.wav')
gain_db = -14.0 - Iv
# solo volumen: si -14 LUFS haria pasar la voz de -0.1 dBTP, se limita la ganancia (sin compresor ni limitador)
gain_db = min(gain_db, -0.1 - pv)
voice_g = voice * 10 ** (gain_db / 20)
print('voz LUFS %.2f -> ganancia %+.2f dB, pico original %.2f dBTP' % (Iv, gain_db, pv))
wav_write(SCR + '/v_norm.wav', voice_g)
Ivn, pvn = lufs(SCR + '/v_norm.wav')
print('voz normalizada: %.2f LUFS, pico %.2f dBTP' % (Ivn, pvn))

# actividad de voz a partir de los tiempos por palabra
words = [w for w in json.load(open(os.path.join(HERE, 'words.json')))['words'] if not w['text'].startswith('[')]
act = np.zeros(N)
segs = []
for w in words:
    s, e = w['start'], w['end']
    if segs and s - segs[-1][1] < 0.35:
        segs[-1][1] = e
    else:
        segs.append([s, e])
for s, e in segs:
    act[int(s * SR):int(e * SR)] = 1

def smooth_env(x, att, rel):
    y = np.zeros_like(x); v = 0.0
    a = math.exp(-1 / (att * SR / 64)); r = math.exp(-1 / (rel * SR / 64))
    xs = x[::64]; ys = np.zeros_like(xs)
    for i, xi in enumerate(xs):
        c = a if xi > v else r
        v = c * v + (1 - c) * xi; ys[i] = v
    return np.interp(np.arange(len(x)), np.arange(len(xs)) * 64, ys)
duck = smooth_env(act, 0.08, 0.45)

# ---------------- musica (sintetizada aqui) ----------------
t = np.arange(N) / SR
bpm = 112; beat = 60 / bpm
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]  # C G Am F
bass = [36, 43, 45, 41]
music = np.zeros((N, 2))
def add(sig, start, pan=0.0, g=1.0):
    i0 = int(start * SR); i1 = min(N, i0 + len(sig))
    if i0 >= N or i1 <= i0:
        return
    s = sig[:i1 - i0] * g
    music[i0:i1, 0] += s * (1 - pan) * 0.7071 * 1.0
    music[i0:i1, 1] += s * (1 + pan) * 0.7071 * 1.0
def pluck(freq, dur=0.5, bright=0.35):
    tt = np.arange(int(dur * SR)) / SR
    env = np.exp(-tt * 7) * np.minimum(1, tt * 400)
    return env * (np.sin(2 * np.pi * freq * tt) + bright * np.sin(2 * np.pi * 2 * freq * tt) * np.exp(-tt * 10) + 0.12 * np.sin(2 * np.pi * 4 * freq * tt) * np.exp(-tt * 20))
def pad(freqs, dur):
    tt = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, tt / 0.25) * np.minimum(1, (dur - tt) / 0.3)
    s = sum(np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.004 * tt) for f in freqs)
    return env * s / len(freqs)
bar = 4 * beat
nbars = int(DUR / bar) + 2
arp_pat = [0, 1, 2, 1, 2, 0, 1, 2]
for b in range(nbars):
    ch = prog[b % 4]
    t0 = b * bar
    add(pad([note(m) for m in ch], bar + 0.05), t0, 0.0, 0.10)
    tb = np.arange(int(bar * SR)) / SR
    bs = np.sin(2 * np.pi * note(bass[b % 4]) * tb) * np.exp(-((tb % (2 * beat))) * 2.5) * np.minimum(1, tb * 200)
    add(bs, t0, 0.0, 0.22)
    for k in range(8):
        m = ch[arp_pat[k]] + 12
        add(pluck(note(m), 0.45), t0 + k * beat / 2, -0.35 if k % 2 else 0.35, 0.16)
    # percusion suave: bombo y shaker
    for k in range(4):
        tk = np.arange(int(0.25 * SR)) / SR
        kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 14)
        add(kick, t0 + k * beat, 0, 0.22)
        nz = rng.standard_normal(int(0.06 * SR)) * np.exp(-np.arange(int(0.06 * SR)) / SR * 70)
        nz = np.diff(nz, prepend=0)
        add(nz, t0 + k * beat + beat / 2, 0.2, 0.05)
# fade de la musica al final
fade_m = np.clip((DUR - 0.05 - t) / 0.75, 0, 1)
music *= fade_m[:, None] * np.clip(t / 0.4, 0, 1)[:, None]
wav_write(SCR + '/m_raw.wav', music / (np.abs(music).max() + 1e-9) * 0.5)
Im, _ = lufs(SCR + '/m_raw.wav'); print('musica I', Im)
music = music / (np.abs(music).max() + 1e-9) * 0.5 * 10 ** (((Ivn - 9) - Im) / 20)
# ducking (sidechain con la voz): -7 dB mientras habla
music *= (10 ** (-7 * duck / 20))[:, None]

# ---------------- efectos (sintetizados) ----------------
fx = np.zeros(N)
def addfx(sig, start, g=1.0):
    i0 = int(start * SR); i1 = min(N, i0 + len(sig))
    if 0 <= i0 < N:
        fx[i0:i1] += sig[:i1 - i0] * g
def tlen(d): return np.arange(int(d * SR)) / SR
def bandnoise(d, lo, hi):
    n = rng.standard_normal(int(d * SR))
    F = np.fft.rfft(n); fr = np.fft.rfftfreq(len(n), 1 / SR)
    F[(fr < lo) | (fr > hi)] = 0
    x = np.fft.irfft(F, len(n)); return x / (np.abs(x).max() + 1e-9)
def clink(seed):
    tt = tlen(0.35); r = np.random.default_rng(seed)
    s = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * r.uniform(18, 30)) for f in r.uniform(1800, 5200, 4))
    return s / 4 + bandnoise(0.35, 3000, 9000) * np.exp(-tt * 60) * 0.5
# hielo cayendo (golpes contra el fondo del vaso)
for i in range(5):
    addfx(clink(i), 0.15 + i * 0.42 + 0.75, 0.8)
    addfx(clink(i + 10), 0.15 + i * 0.42 + 0.95, 0.35)
# crujido del hielo (camara lenta)
tt = tlen(1.1)
crk = bandnoise(1.1, 900, 7000) * np.exp(-tt * 3.5)
imp = np.zeros(len(tt)); idx = rng.integers(0, int(0.7 * SR), 40); imp[idx] = rng.uniform(0.4, 1, 40)
crk = crk * 0.5 + np.convolve(imp, bandnoise(0.02, 1500, 6000), 'same') * 0.8
addfx(crk + bandnoise(1.1, 60, 300) * np.exp(-tt * 9) * 0.6, 3.33, 1.0)
# whoosh al desarmarse (y suaves en los otros movimientos)
def whoosh(d, lo=300, hi=3500):
    tt = tlen(d); n = rng.standard_normal(len(tt)); out = np.zeros(len(tt)); seg = 2048
    for i in range(0, len(tt), seg):
        u = i / len(tt); fc = lo + (hi - lo) * math.sin(math.pi * u)
        blk = n[i:i + seg]; F = np.fft.rfft(blk); fr = np.fft.rfftfreq(len(blk), 1 / SR)
        F *= np.exp(-((fr - fc) / (fc * 0.6)) ** 2); out[i:i + seg] = np.fft.irfft(F, len(blk))
    return out / (np.abs(out).max() + 1e-9) * np.sin(np.pi * tt / d) ** 2
addfx(whoosh(1.4), 5.5, 1.0)
addfx(whoosh(0.9, 200, 2000), 9.55, 0.5)
addfx(whoosh(0.8, 200, 1800), 18.2, 0.35)
addfx(whoosh(1.1), 51.65, 0.8)
# clic del acople al encajar
tt = tlen(0.12)
addfx((bandnoise(0.12, 1000, 6000) * np.exp(-tt * 80) + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 60)) * 0.9, 19.9, 1.0)
# frutas cayendo (golpes blandos)
for i in range(8):
    tt = tlen(0.2)
    addfx(np.sin(2 * np.pi * (180 + 80 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 25), 24.9 + i * 0.11, 0.45)
# pop al rearmarse
tt = tlen(0.25)
popf = 900 * np.exp(-tt * 18) + 140
pop = np.sin(2 * np.pi * np.cumsum(popf) / SR) * np.exp(-tt * 16) + bandnoise(0.25, 2000, 8000) * np.exp(-tt * 120) * 0.4
addfx(pop, 53.28, 1.2)
# zumbido del motor (sigue la velocidad del motor), con ducking extra para no tapar la voz
MW = [(0, 0), (9.9, 0), (10.6, 1), (16.1, 1), (17.2, 0), (21.5, 0), (22.0, 1), (24.0, 1), (24.8, 0.25), (32.8, 0.25), (33.6, 1), (48.2, 1), (48.9, 0), (60, 0)]
spd = np.interp(t, [p[0] for p in MW], [p[1] for p in MW])
f0 = 95 + 45 * spd
ph = 2 * np.pi * np.cumsum(f0) / SR
hum = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph) + 0.12 * np.sin(5 * ph))
hum += bandnoise(DUR, 200, 1800)[:N] * 0.35
hum = hum[:N] * spd * (10 ** (-6 * duck / 20))
fx_events = fx.copy()
# nivel: efectos puntuales a -12 dB de la voz; zumbido mas bajo aun (-18 dB) para no tapar la voz
wav_write(SCR + '/fx_raw.wav', fx_events / (np.abs(fx_events).max() + 1e-9) * 0.5)
If = mmax(SCR + '/fx_raw.wav'); Vm = mmax(SCR + '/v_norm.wav')
print('fx M max', If, 'voz M max', Vm)
fx_events = fx_events / (np.abs(fx_events).max() + 1e-9) * 0.5 * 10 ** (((Vm - 12) - If) / 20)
wav_write(SCR + '/hum_raw.wav', hum / (np.abs(hum).max() + 1e-9) * 0.5)
Ih = mmax(SCR + '/hum_raw.wav')
hum = hum / (np.abs(hum).max() + 1e-9) * 0.5 * 10 ** (((Vm - 18) - Ih) / 20)

mix = music + np.stack([voice_g + fx_events + hum] * 2, 1)
# la voz pasa sin efectos; si la suma supera 0 dBFS se baja solo musica/efectos
pk = np.abs(mix).max()
print('pico mezcla', 20 * math.log10(pk))
if pk > 0.98:
    bed = music + np.stack([fx_events + hum] * 2, 1)
    vv = np.stack([voice_g] * 2, 1)
    need = np.ones(N)
    over = np.abs(vv + bed).max(1) > 0.98
    bmax = np.abs(bed).max(1) + 1e-9
    need[over] = np.clip((0.98 - np.abs(voice_g[over])) / bmax[over], 0.05, 1)
    blk = 240
    nb = N // blk + 1
    gb = np.array([need[i * blk:(i + 1) * blk].min() if i * blk < N else 1 for i in range(nb)])
    gb = np.minimum(gb, np.minimum(np.r_[gb[1:], 1], np.r_[1, gb[:-1]]))
    g = np.repeat(gb, blk)[:N]
    k = np.hanning(481); k /= k.sum()
    g = np.minimum(g, np.convolve(g, k, 'same'))
    mix = vv + bed * g[:, None]
    print('caidas locales de la cama: %.2f%% del tiempo' % (100 * (g < 0.99).mean()))
wav_write(os.path.join(SCR, 'mix.wav'), mix)
print('mezcla:', lufs(os.path.join(SCR, 'mix.wav')))
