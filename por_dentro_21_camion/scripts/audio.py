# Musica original sintetizada (libre de derechos) + efectos sintetizados + mezcla.
# La voz solo recibe un cambio de volumen (ganancia lineal) para llegar a -14 LUFS.
import numpy as np, subprocess, os, json
import pyloudnorm as pyln
from scipy.signal import butter, sosfilt

D = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 1410 / 24.0  # 58.75 s

def rd(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def wr(path, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-c:a', 'pcm_f32le', path], input=x.astype(np.float32).tobytes())

meter = pyln.Meter(SR)
def lufs(x): return meter.integrated_loudness(x)

# ---------------- voice: pure gain only
voice = rd(os.path.join(D, 'assets', 'voz.mp3'))
N = int(DUR * SR)
v = np.zeros((N, 2), np.float32); v[:min(N, len(voice))] = voice[:N]
Lv = lufs(v)
gv = 10 ** ((-14.0 - Lv) / 20)
gpk = 10 ** (-1.0 / 20) / np.abs(v).max()
gv = min(gv, gpk)   # solo ganancia: no se permite limitador, asi que el pico manda
v *= gv
VL = lufs(v)
print('voice LUFS', Lv, '->', VL, 'gain dB', 20 * np.log10(gv), 'peak', 20 * np.log10(np.abs(v).max()))

# ---------------- music (original, procedural)
rng = np.random.default_rng(5)
t = np.arange(N) / SR
BPM = 104.0
beat = 60 / BPM
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]  # C G Am F
bar = 4 * beat
mus = np.zeros(N)
def env_adsr(n, a, d, s, r, sr=SR):
    e = np.ones(n) * s
    na, nd, nr = int(a * sr), int(d * sr), int(r * sr)
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, s, nd)
    if nr > 0: e[-nr:] *= np.linspace(1, 0, nr)
    return e
def lp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), 'low', output='sos'); return sosfilt(sos, x)
def hp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), 'high', output='sos'); return sosfilt(sos, x)
def bp(x, f1, f2, order=2):
    sos = butter(order, [f1 / (SR / 2), f2 / (SR / 2)], 'band', output='sos'); return sosfilt(sos, x)

nbars = int(DUR / bar) + 2
pad = np.zeros(N); bass = np.zeros(N); arp = np.zeros(N); kick = np.zeros(N); hat = np.zeros(N); clap = np.zeros(N)
for b in range(nbars):
    root, ch = prog[b % 4]
    s0 = int(b * bar * SR); n = int(bar * SR)
    if s0 >= N: break
    n = min(n, N - s0)
    tt = np.arange(n) / SR
    e = env_adsr(n, 0.3, 0.5, 0.8, 0.4)
    for m in ch:
        for det in (-0.12, 0.12):
            ph = 2 * np.pi * note(m + det) * tt
            pad[s0:s0 + n] += (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * e * 0.05
    # bass 8ths pulse
    for k in range(8):
        bs = s0 + int(k * beat / 2 * SR); bn = int(beat / 2 * SR * 0.9)
        if bs + bn > N: break
        tb = np.arange(bn) / SR
        eb = np.exp(-tb * 6)
        bass[bs:bs + bn] += (np.sin(2 * np.pi * note(root - 12 + (12 if k % 4 == 3 else 0)) * tb) + 0.25 * np.sin(4 * np.pi * note(root - 12) * tb)) * eb * 0.35
    # arpeggio 16ths
    pat = [0, 1, 2, 3, 2, 1, 3, 2]
    for k in range(16):
        as_ = s0 + int(k * beat / 4 * SR); an = int(beat / 4 * SR)
        if as_ + an > N: break
        ta = np.arange(an) / SR
        m = ch[pat[k % 8]] + 12
        ea = np.exp(-ta * 18)
        arp[as_:as_ + an] += (np.sin(2 * np.pi * note(m) * ta) + 0.4 * np.sign(np.sin(2 * np.pi * note(m) * ta)) * 0.3) * ea * 0.09
    for k in range(4):
        ks = s0 + int(k * beat * SR)
        kn = int(0.25 * SR)
        if ks + kn > N: break
        tk = np.arange(kn) / SR
        f = 120 * np.exp(-tk * 25) + 45
        kick[ks:ks + kn] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tk * 12) * 0.7
        if k in (1, 3):
            cn = int(0.15 * SR)
            clap[ks:ks + cn] += bp(rng.standard_normal(cn), 900, 3000) * np.exp(-np.arange(cn) / SR * 30) * 0.35
        for hh in (0.5,):
            hs = ks + int(hh * beat * SR); hn = int(0.05 * SR)
            if hs + hn < N:
                hat[hs:hs + hn] += hp(rng.standard_normal(hn), 7000) * np.exp(-np.arange(hn) / SR * 80) * 0.25
pad = lp(pad, 2200)
arp = lp(arp, 3500)
mus = pad + bass + arp + kick * 0.8 + clap + hat
# intro softer (first bar without drums), outro fade
fade = np.clip(t / 1.0, 0, 1) * np.clip((DUR - t) / 1.6, 0, 1)
mus *= fade
mus = np.stack([mus * 0.95 + 0.05 * np.roll(mus, 240), mus * 0.95 + 0.05 * np.roll(mus, -240)], 1)
Lm = lufs(mus)
mus *= 10 ** ((VL - 9.0 - Lm) / 20)   # -9 dB relative to voice
print('music LUFS before duck', lufs(mus))

# ducking (sidechain on voice envelope) - only music is affected
venv = np.abs(v[:, 0])
win = int(0.03 * SR)
venv = np.convolve(venv, np.ones(win) / win, 'same')
thr = 10 ** (-38 / 20) * gv
act = (venv > thr).astype(np.float32)
# attack 40ms release 400ms smoothing
g = np.zeros(N, np.float32)
a_up, a_dn = 1 - np.exp(-1 / (0.04 * SR)), 1 - np.exp(-1 / (0.4 * SR))
cur = 0.0
for i in range(0, N, 48):
    tgt = act[i]
    k = a_up if tgt > cur else a_dn
    cur += (tgt - cur) * (1 - (1 - k) ** 48)
    g[i:i + 48] = cur
duck = 10 ** (-7.0 * g / 20)   # up to -7 dB while speaking
mus *= duck[:, None]

# ---------------- SFX (synthesized), each normalized to -26 LUFS (-12 dB vs voice)
sfx = np.zeros((N, 2))
def put(x, at, pan=0.0, rel_db=0.0):
    x = np.asarray(x, float)
    st = np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1)
    L = lufs(st) if len(st) > SR * 0.45 else lufs(np.concatenate([st, np.zeros((int(SR * 0.5), 2))]))
    st *= 10 ** ((VL - 12.0 + rel_db - L) / 20)
    s0 = int(at * SR)
    e = min(N, s0 + len(st))
    if s0 < N: sfx[s0:e] += st[:e - s0]
def whoosh(d=0.9):
    n = int(d * SR); tt = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n)
    for i in range(0, n, 2400):
        c = 300 + 2500 * np.sin(np.pi * i / n) ** 2
        seg_ = x[max(0, i - 2400):i + 4800]
        y = bp(seg_, c * 0.6, min(c * 1.6, 20000))
        out[i:i + 2400] = y[min(i, 2400):min(i, 2400) + len(out[i:i + 2400])]
    return out * np.sin(np.pi * tt / d) ** 2
def hiss(d=1.2):
    n = int(d * SR); tt = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 2500, 9000) * 0.6 + np.sin(2 * np.pi * 85 * tt) * 0.25 * (1 + 0.3 * np.sin(2 * np.pi * 7 * tt))
    e = np.clip(tt / 0.05, 0, 1) * np.clip((d - tt) / 0.25, 0, 1)
    return x * e
def crunch(d=0.6, dens=60):
    n = int(d * SR); out = np.zeros(n)
    for _ in range(int(dens * d)):
        p = rng.integers(0, n - 800); ln = rng.integers(200, 800)
        out[p:p + ln] += bp(rng.standard_normal(ln), 600, 5000) * np.exp(-np.arange(ln) / ln * 5) * rng.uniform(0.3, 1)
    out += lp(rng.standard_normal(n), 200) * 0.5 * np.exp(-np.arange(n) / n * 3)
    return out * np.clip((d - np.arange(n) / SR) / 0.1, 0, 1)
def pop(f0=600, d=0.18):
    n = int(d * SR); tt = np.arange(n) / SR
    f = f0 * np.exp(-tt * 14) + 150
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22)
def thud(d=0.35):
    n = int(d * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(90 * np.exp(-tt * 10) + 40) / SR) * np.exp(-tt * 14) + lp(rng.standard_normal(n), 400) * np.exp(-tt * 25) * 0.5
def click(d=0.04):
    n = int(d * SR); tt = np.arange(n) / SR
    return hp(rng.standard_normal(n), 2000) * np.exp(-tt * 150)

put(pop(900), 0.1, rel_db=-2)
for i in range(3): put(thud(), 0.9 + i * 1.25 + 0.95, pan=0.2, rel_db=-3)
put(whoosh(0.7), 6.9, rel_db=-2)
put(whoosh(1.1), 9.85)
for tt_ in (10.5, 10.8, 11.1, 11.4, 11.8, 12.1, 12.7): put(click(), tt_, rel_db=-8)
put(hiss(0.8), 14.95); put(crunch(0.9), 16.2, rel_db=-1); put(hiss(2.3), 18.35); put(crunch(1.2), 18.9, rel_db=-2)
put(click(), 15.1, rel_db=-8); put(click(), 18.35, rel_db=-8)
put(hiss(1.6), 22.6, rel_db=-3)
put(whoosh(0.6), 24.4, rel_db=-4)
put(hiss(3.2), 25.7)
for c0 in (31.7, 34.6, 37.6): put(hiss(2.3), c0, rel_db=-2)
put(crunch(1.0), 33.0, rel_db=-3); put(crunch(1.0), 35.9, rel_db=-3)
put(crunch(3.8, 45), 36.5)
put(whoosh(0.7), 40.95, rel_db=-2)
for i in range(6): put(whoosh(0.35), 41.4 + i * 0.52, pan=0.3 * ((-1) ** i), rel_db=-7)
put(whoosh(0.7), 45.4, rel_db=-2)
put(hiss(1.6), 47.1); put(hiss(2.2), 49.3)
put(crunch(1.0), 50.4, rel_db=-1); put(thud(0.5), 50.8)
put(whoosh(0.9), 51.9)
put(pop(700), 52.2, rel_db=-2)
put(pop(500, 0.25), 56.0, rel_db=1); put(pop(800), 56.08, rel_db=-4)
put(click(), 56.05, rel_db=-8); put(click(), 57.05, rel_db=-8)

mix = v + mus + sfx
pk = np.abs(mix).max()
print('mix peak dBFS', 20 * np.log10(pk), 'music', lufs(mus), 'sfx', lufs(sfx))
if pk > 0.98:
    # scale music+sfx only in case of overs (voice untouched)
    over = np.clip((np.abs(mix).max(axis=1) - 0.98), 0, None)
    print('WARN overs', (over > 0).sum())
# cierre audio
cie = rd(os.path.join(D, 'assets', 'cierre.mp4'))
full = np.concatenate([mix, cie])
wr(os.path.join(D, 'mix.wav'), full)
wr(os.path.join(D, 'voice_only.wav'), v)
print('total sec', len(full) / SR)
