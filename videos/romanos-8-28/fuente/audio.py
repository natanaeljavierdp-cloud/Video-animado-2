# Mezcla: voz + música original sintetizada + efectos (30% de la voz)
import numpy as np, subprocess, math
from scipy import signal
SR = 48000
D = '/tmp/claude-0/s/129396377116/scratchpad/vyc'
TOTAL = 1962 / 24.0           # 81.75 s
rng = np.random.RandomState(7)

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

voice = load(D + '/voz.mp3')
N = int(TOTAL * SR)
out_voice = np.zeros((N, 2), np.float32); out_voice[:len(voice)] = voice[:N]
# RMS de la voz en zonas activas
v = voice.mean(1)
blk = 2400
rms_b = np.sqrt(np.mean(v[:len(v) // blk * blk].reshape(-1, blk) ** 2, 1))
VR = np.sqrt(np.mean(rms_b[rms_b > 0.02] ** 2))
print('voice rms', VR)

def lp(x, fc, order=2): return signal.sosfilt(signal.butter(order, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, order=2): return signal.sosfilt(signal.butter(order, fc, 'high', fs=SR, output='sos'), x)
def bp(x, f1, f2, order=2): return signal.sosfilt(signal.butter(order, [f1, f2], 'band', fs=SR, output='sos'), x)

def reverb(x, secs=2.6, mix=0.35):
    n = int(secs * SR)
    ir = rng.randn(n, 2).astype(np.float32) * np.exp(-np.linspace(0, 7, n))[:, None]
    ir = np.stack([lp(ir[:, 0], 6000), lp(ir[:, 1], 6000)], 1)
    ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    wet = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return x * (1 - mix) + wet * mix * 1.2

# ---------------- música ----------------
def nf(n): return 440 * 2 ** ((n - 69) / 12)
t = np.arange(N) / SR
music = np.zeros((N, 2), np.float32)
# acordes (MIDI) — re menor, luego luminoso (re mayor)
dark = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64]]   # Dm Bb F C
bright = [[50, 57, 62, 66], [45, 57, 61, 64], [47, 54, 59, 62], [43, 55, 59, 62]]   # D A Bm G
CH = 4.0
def pad_note(f, t0, dur, amp):
    i0, i1 = int(t0 * SR), min(N, int((t0 + dur + 2.0) * SR))
    tt = np.arange(i1 - i0) / SR
    env = np.clip(tt / 1.6, 0, 1) * np.clip((dur + 2.0 - tt) / 2.0, 0, 1)
    s = np.zeros((len(tt), 2), np.float32)
    for k in range(1, 7):
        for c, det in enumerate((-0.12, 0.12)):
            s[:, c] += np.sin(2 * np.pi * f * k * (1 + det / 100 * k) * tt + k) / k ** 1.7
    s *= (env * amp)[:, None]
    music[i0:i1] += s

tt0 = 0.0
k = 0
while tt0 < TOTAL:
    br = tt0 >= 56.0
    ch = (bright if br else dark)[k % 4]
    for n in ch:
        pad_note(nf(n), tt0, CH, 0.06 if n > 52 else 0.08)
    # bajo
    pad_note(nf(ch[0] - 12), tt0, CH, 0.09)
    # arpegio suave (piano-campana)
    step = 0.5
    arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[3] + 12, ch[1] + 24, ch[3] + 12, ch[2] + 12]
    for j, n in enumerate(arp):
        ts_ = tt0 + j * step
        if ts_ < 6.0: continue          # el gancho sin arpegio
        i0 = int(ts_ * SR); i1 = min(N, i0 + int(2.5 * SR))
        if i0 >= N: break
        ttt = np.arange(i1 - i0) / SR
        f = nf(n)
        a = (0.05 if br else 0.032) * np.exp(-ttt * 2.6) * np.clip(ttt / 0.005, 0, 1)
        s = (np.sin(2 * np.pi * f * ttt) + 0.3 * np.sin(4 * np.pi * f * ttt) * np.exp(-ttt * 4)) * a
        pan = 0.5 + 0.3 * math.sin(j)
        music[i0:i1, 0] += s * (1 - pan); music[i0:i1, 1] += s * pan
    tt0 += CH; k += 1
# brillo extra desde la escena 7 (cuerdas agudas)
sh = np.zeros(N, np.float32)
for f in (nf(74), nf(78), nf(81)):
    sh += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t + f))
shim_env = np.clip((t - 56.5) / 3, 0, 1)
music += (sh * shim_env * 0.012)[:, None]
music = np.stack([lp(music[:, 0], 5000), lp(music[:, 1], 5000)], 1)
music = reverb(music, 3.0, 0.4)
# dinámica: entra suave, sube un poco en la parte luminosa, se va con el cierre
menv = np.clip(t / 1.0, 0, 1) * (0.85 + 0.15 * np.clip((t - 56) / 3, 0, 1)) * np.clip((TOTAL - t) / 3.0, 0, 1)
music *= menv[:, None]
mr = np.sqrt(np.mean(music[int(8 * SR):int(50 * SR)] ** 2))
music *= (VR * 0.17) / mr

# ---------------- efectos ----------------
sfx = np.zeros((N, 2), np.float32)
import pyloudnorm as pyln
METER = pyln.Meter(SR)
VOICE_LUFS = METER.integrated_loudness(voice[:, 0].astype(np.float64))
VOICE_PEAK = np.abs(voice).max()
REPORT = []
def place(x, t0, gain_rel=0.30, pan=0.5, name=''):
    """efecto a 30% de la voz (70% por debajo): sonoridad percibida Y pico, lo más estricto"""
    x = np.asarray(x, np.float64)
    pad = np.concatenate([x, np.zeros(max(0, int(0.5 * SR) - len(x)))])
    lx = METER.integrated_loudness(pad)
    g_lufs = 10 ** ((VOICE_LUFS + 20 * np.log10(gain_rel) - lx) / 20)
    g_peak = VOICE_PEAK * gain_rel / np.abs(x).max()
    g = min(g_lufs, g_peak)
    x = (x * g).astype(np.float32)
    REPORT.append((name or round(t0, 2), round(20 * np.log10(np.abs(x).max() / VOICE_PEAK), 1),
                   round(METER.integrated_loudness(np.concatenate([x, np.zeros(max(0, int(0.5 * SR) - len(x)))]).astype(np.float64)) - VOICE_LUFS, 1)))
    i0 = int(t0 * SR); i1 = min(N, i0 + len(x))
    sfx[i0:i1, 0] += x[:i1 - i0] * min(1, 2 * (1 - pan))
    sfx[i0:i1, 1] += x[:i1 - i0] * min(1, 2 * pan)

def boom(d=1.6):
    tt = np.arange(int(d * SR)) / SR
    f = 32 + 45 * np.exp(-tt * 5)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-tt * 2.6) * np.clip(tt / 0.004, 0, 1)
    n = lp(rng.randn(len(tt)), 250) * np.exp(-tt * 14) * 0.8
    return s + n

def crack(d=1.0):
    tt = np.arange(int(d * SR)) / SR
    s = np.zeros(len(tt))
    for k in range(38):
        p = int(rng.uniform(0, 0.75) ** 1.6 * SR)
        L = int(rng.uniform(0.004, 0.03) * SR)
        if p + L >= len(s): continue
        s[p:p + L] += rng.randn(L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1)
    s = bp(s, 300, 4500)
    thump = lp(rng.randn(len(tt)), 180) * np.exp(-tt * 10)
    return s + thump * 0.6

def page(d=0.7):
    tt = np.arange(int(d * SR)) / SR
    n = bp(rng.randn(len(tt)), 900, 6000)
    env = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 1.5 * (0.6 + 0.4 * np.abs(np.sin(tt * 55)))
    return n * env

def whoosh(d=1.3):
    tt = np.arange(int(d * SR)) / SR
    n = rng.randn(len(tt))
    lo = bp(n, 200, 700); hi = bp(n, 1200, 3500)
    u = np.sin(np.pi * tt / d)
    out = lo * (1 - u) + hi * u
    env = np.sin(np.pi * tt / d) ** 2
    return lp(out, 4000) * env

def wind(d):
    tt = np.arange(int(d * SR)) / SR
    n = bp(rng.randn(len(tt)), 150, 1200)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * tt) * np.sin(2 * np.pi * 0.07 * tt + 1)
    env = np.clip(tt / 1.0, 0, 1) * np.clip((d - tt) / 1.0, 0, 1)
    return n * mod * env

def wheel(d):
    tt = np.arange(int(d * SR)) / SR
    n = lp(rng.randn(len(tt)), 220) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.35 * tt))
    hum = np.sin(2 * np.pi * 58 * tt) * 0.3 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.35 * tt))
    env = np.clip(tt / 0.8, 0, 1) * np.clip((d - tt) / 0.8, 0, 1)
    return (n + hum) * env

place(crack(), 1.22, 0.30, 0.45)
place(crack(0.8), 2.2, 0.30, 0.6)
place(boom(), 5.12, 0.30)                 # freeze 1
place(page(), 14.15, 0.30, 0.6)           # paso de página
place(whoosh(), 14.5, 0.30)               # la cámara se aleja
place(wind(7.3), 29.0, 0.30)              # viento en el paisaje seco
for ts in (37.7, 38.9, 39.96, 40.84):     # palabras que caen
    place(boom(1.2), ts + 0.05, 0.30)
place(boom(), 43.45, 0.30)                # freeze 2
place(wheel(6.9), 49.9, 0.30)             # torno
place(whoosh(1.0), 61.3, 0.30)            # amanecer
place(page(), 71.75, 0.30, 0.6)           # paso de página firma

mix = out_voice + music + sfx
print('voz LUFS', round(VOICE_LUFS,1)); [print('efecto', r[0], 'pico vs voz dB', r[1], 'sonoridad vs voz dB', r[2]) for r in REPORT]
peak = np.abs(mix).max()
print('peak', peak, 'music rms', np.sqrt(np.mean(music ** 2)), 'VR', VR)
mix *= 0.93 / peak
mix.astype(np.float32).tofile(D + '/mix.f32')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', D + '/mix.f32', D + '/mix.wav'])
print('ok', len(mix) / SR)
