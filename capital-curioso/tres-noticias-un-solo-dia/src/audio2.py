import json, math, sys, os
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
WORK = f'{ROOT}/work/v2'
T = json.load(open(f'{WORK}/tokens.json'))
S = lambda i: T[i]['s']; E = lambda i: T[i]['e']
VOICE_LEN = 2446 / 30
CLOSE = 3.5
TOTAL = VOICE_LEN + CLOSE
N = int(TOTAL * SR)
rng = np.random.default_rng(11)
meter = pyln.Meter(SR)

def db(x): return 20 * np.log10(max(x, 1e-12))
def g(dbv): return 10 ** (dbv / 20)
def tp(x):
    up = signal.resample_poly(x, 4, 1)
    return db(np.max(np.abs(up)))
def lufs(x):
    if len(x) < int(0.5 * SR): x = np.concatenate([x, np.zeros(int(0.5 * SR) - len(x))])
    return meter.integrated_loudness(x)

def limiter(x, ceiling_db=-1.2, release=0.08, look=0.004):
    up = signal.resample_poly(x, 4, 1)
    pk = np.abs(up).reshape(-1, 4).max(1)[:len(x)]
    if len(pk) < len(x): pk = np.pad(pk, (0, len(x) - len(pk)))
    thr = g(ceiling_db)
    need = np.minimum(1.0, thr / np.maximum(pk, 1e-9))
    L = int(look * SR)
    # lookahead: min over window
    from scipy.ndimage import minimum_filter1d
    need = minimum_filter1d(need, size=2 * L + 1)
    # release smoothing (one pole, only upward)
    out = np.empty_like(need); a = math.exp(-1 / (release * SR)); cur = 1.0
    for i in range(len(need)):
        v = need[i]
        cur = v if v < cur else a * cur + (1 - a) * v
        out[i] = cur
    return x * out

# ---------------------------------------------------------------- voice
# Original ElevenLabs take, decoded once and resampled once (soxr, 48 kHz). ONLY a fixed linear gain is applied.
v0, sr = sf.read(f'{WORK}/voz48.wav', dtype='float64')
assert sr == SR and v0.ndim == 1
VOICE_ORIG = v0.copy()
v = np.pad(v0, (0, N - len(v0)))
def lufs_st(x):  # loudness of the delivered dual-mono stereo file
    return meter.integrated_loudness(np.stack([x, x], 1))
GAIN_DB = -14.0 - lufs_st(v)                     # target -14 LUFS
GAIN_DB = min(GAIN_DB, -1.0 - tp(v))             # but never above -1 dBTP (no limiter allowed)
v = v * g(GAIN_DB)
VL = lufs(v); VTP = tp(v)
print(f'voice gain {GAIN_DB:+.2f} dB -> {lufs_st(v):.2f} LUFS (stereo), TP {VTP:.2f} dBTP')

# ---------------------------------------------------------------- music (original synth, royalty-free)
t = np.arange(N) / SR
BPM = 96; beat = 60 / BPM; bar = 4 * beat
def note(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, fc):
    b, a = signal.butter(2, fc / (SR / 2)); return signal.lfilter(b, a, x)
def hp(x, fc):
    b, a = signal.butter(2, fc / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def saw(f, ph=0):
    return 2 * ((t * f + ph) % 1.0) - 1

chords = [[50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52]]  # Dm Bb Gm A
pad = np.zeros(N)
for ci in range(int(TOTAL / (2 * bar)) + 2):
    ch = chords[ci % 4]
    t0 = ci * 2 * bar; t1 = t0 + 2 * bar
    i0, i1 = int(t0 * SR), min(N, int((t1 + 0.6) * SR))
    if i0 >= N: break
    seg_t = t[i0:i1] - t0
    env = np.clip(seg_t / 0.5, 0, 1) * np.clip((2 * bar + 0.6 - seg_t) / 0.6, 0, 1)
    s = np.zeros(i1 - i0)
    for m in ch:
        for det in (-0.12, 0.12):
            f = note(m + 12) * 2 ** (det / 12)
            s += 2 * ((seg_t * f + rng.random()) % 1.0) - 1
    pad[i0:i1] += s * env
pad = lp(pad, 1400) * 0.08
# sub drone
drone = (np.sin(2 * np.pi * note(38) * t) + 0.5 * np.sin(2 * np.pi * note(26) * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 7))
# pulse: 8th notes on root, plucky
pulse = np.zeros(N)
roots = [38, 34, 31, 33]
step = beat / 2
k = 0
while k * step < TOTAL:
    st = k * step; ci = int(st / (2 * bar)) % 4
    f = note(roots[ci] + 12)
    i0 = int(st * SR); L = int(0.22 * SR)
    tt = np.arange(L) / SR
    w = (np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sin(2 * np.pi * 2 * f * tt) * 0.5) * np.exp(-tt * 18)
    i1 = min(N, i0 + L); pulse[i0:i1] += w[:i1 - i0] * (1.0 if k % 2 == 0 else 0.6)
    k += 1
pulse = lp(pulse, 1800)
# ticking hats (16ths, very soft)
hats = np.zeros(N)
k = 0
while k * beat / 4 < TOTAL:
    i0 = int(k * beat / 4 * SR); L = int(0.04 * SR)
    w = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR * 90) * (1.0 if k % 4 == 2 else 0.45)
    i1 = min(N, i0 + L); hats[i0:i1] += w[:i1 - i0]
    k += 1
hats = hp(hats, 7000)
# soft kick on beats 1 and 3
kick = np.zeros(N)
k = 0
while k * 2 * beat < TOTAL:
    i0 = int(k * 2 * beat * SR); L = int(0.35 * SR); tt = np.arange(L) / SR
    f = 50 + 70 * np.exp(-tt * 30)
    w = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
    i1 = min(N, i0 + L); kick[i0:i1] += w[:i1 - i0]
    k += 1
music = pad * 1.0 + drone * 0.10 + pulse * 0.12 + hats * 0.05 + kick * 0.22
# intro swell & outro fade (fade during the closing clip)
music *= np.clip(t / 1.0, 0, 1)
fade_start = VOICE_LEN - 0.3
music *= np.where(t > fade_start, np.clip(1 - (t - fade_start) / (TOTAL - fade_start), 0, 1) ** 1.5, 1)
# level: voice - 9 dB (measured over the voiced section)
ML0 = lufs(music[:int(VOICE_LEN * SR)])
music *= g(VL - 9.0 - ML0)
ML = lufs(music[:int(VOICE_LEN * SR)])

# sidechain duck: -3 dB while narrator speaks (fast attack, smooth release)
env = np.abs(v)
win = int(0.03 * SR)
env = np.sqrt(np.convolve(env ** 2, np.ones(win) / win, 'same'))
speaking = (env > g(-38)).astype(float)
target = np.where(speaking > 0, g(-3.0), 1.0)
att, rel = math.exp(-1 / (0.015 * SR)), math.exp(-1 / (0.45 * SR))
gain = np.empty(N); cur = 1.0
for i in range(N):
    tg = target[i]
    a = att if tg < cur else rel
    cur = a * cur + (1 - a) * tg
    gain[i] = cur
music_d = music * gain
print(f'music: {ML:.2f} LUFS before duck (voice-9 = {VL-9:.2f}), {lufs(music_d[:int(VOICE_LEN*SR)]):.2f} after duck')

# ---------------------------------------------------------------- SFX (original synthesis)
def env_exp(L, k): return np.exp(-np.arange(L) / SR * k)
def s_boom():
    L = int(1.6 * SR); tt = np.arange(L) / SR
    f = 32 + 55 * np.exp(-tt * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.6)
    x += lp(rng.normal(0, 1, L), 900) * np.exp(-tt * 18) * 0.5
    return x
def s_stamp():
    L = int(0.45 * SR); tt = np.arange(L) / SR
    x = np.sin(2 * np.pi * (80 + 60 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 14)
    x += lp(rng.normal(0, 1, L), 2500) * np.exp(-tt * 45) * 0.8
    return x
def s_tick():
    L = int(0.05 * SR); tt = np.arange(L) / SR
    return (np.sin(2 * np.pi * 3200 * tt) + 0.5 * np.sin(2 * np.pi * 5100 * tt)) * np.exp(-tt * 160)
def s_gavel():
    L = int(0.6 * SR); tt = np.arange(L) / SR
    x = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, a, d in [(420, 1, 22), (760, 0.6, 30), (1350, 0.35, 45), (95, 0.8, 16)])
    x += hp(rng.normal(0, 1, L), 1500) * np.exp(-tt * 120) * 0.6
    return x
def s_whoosh(d=0.7, up=True):
    L = int(d * SR); tt = np.arange(L) / SR
    n = rng.normal(0, 1, L); out = np.zeros(L)
    blocks = 40
    for b in range(blocks):
        i0, i1 = b * L // blocks, (b + 1) * L // blocks
        u = b / blocks
        fc = 300 + 3500 * (u if up else 1 - u)
        bb, aa = signal.butter(2, [fc * 0.6 / (SR / 2), min(0.95, fc * 1.6 / (SR / 2))], 'band')
        out[i0:i1] = signal.lfilter(bb, aa, n[max(0, i0 - 400):i1])[-(i1 - i0):]
    return out * np.sin(np.pi * tt / d) ** 2
def s_coin():
    L = int(0.5 * SR); tt = np.arange(L) / SR
    base = rng.uniform(2200, 3200)
    return sum(a * np.sin(2 * np.pi * base * r * tt) * np.exp(-tt * d) for r, a, d in [(1, 1, 9), (1.48, 0.6, 12), (2.21, 0.4, 16), (2.9, 0.25, 20)])
def s_pop():
    L = int(0.12 * SR); tt = np.arange(L) / SR
    return np.sin(2 * np.pi * (500 + 900 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 35)
def s_swish():
    L = int(0.25 * SR); tt = np.arange(L) / SR
    return hp(rng.normal(0, 1, L), 2500) * np.sin(np.pi * tt / 0.25) ** 2
def s_paper():
    L = int(0.4 * SR); tt = np.arange(L) / SR
    return lp(hp(rng.normal(0, 1, L), 900), 6000) * np.sin(np.pi * tt / 0.4) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * tt))
def s_snap():
    L = int(0.15 * SR); tt = np.arange(L) / SR
    return hp(rng.normal(0, 1, L), 1200) * np.exp(-tt * 60) + np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 40) * 0.5
def s_door():
    L = int(0.4 * SR); tt = np.arange(L) / SR
    return np.sin(2 * np.pi * (110 + 40 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12) + lp(rng.normal(0, 1, L), 1500) * np.exp(-tt * 50) * 0.4

SFX_REL = -12.0      # dB relative to the voice
sfx = np.zeros(N)
events = []
def add(fn, at, rel=0.0):
    x = fn() if callable(fn) else fn
    # loudness of the sound itself -> voice - 12 dB (+ small per-type trim, never above)
    l = lufs(x)
    x = x * g(VL + SFX_REL + min(rel, 0) - l)
    # never louder (peak) than the voice: cap at voice TP - 10 dB
    pk = np.abs(x).max()
    cap = g(VTP - 10.0)
    if pk > cap: x *= cap / pk
    i0 = int(max(0, at) * SR); i1 = min(N, i0 + len(x))
    sfx[i0:i1] += x[:i1 - i0]
    events.append((round(at, 2), fn.__name__ if callable(fn) else 'x'))

FREEZE = [E(26) + 0.02, E(42) + 0.02, E(87) + 0.02, E(212) + 0.02]
for f in FREEZE: add(s_boom, f - 0.02)
# hook
for k in range(3): add(s_pop, S(11) + 0.35 * k, -4)
for k in range(7): add(s_tick, S(23) - 0.25 + k * 0.22, -3)
# permiso
add(s_paper, S(27) - 0.15, -4)
add(s_stamp, S(40) - 0.05)
# countries
for idx in (56, 57, 58, 59, 61, 62, 64): add(s_pop, S(idx) - 0.05, -5)
add(s_snap, E(64) + 0.02, -2)
# carta
add(lambda: s_whoosh(0.5, False), S(67) - 0.12, -4)
add(s_paper, S(67) + 0.65, -4)
u0, u1 = S(78) + 0.25, E(87) - 0.05
for k in range(12): add(s_tick, u0 + (u1 - u0) * k / 12, -3)
add(s_swish, S(82) + 0.05, -3); add(s_swish, S(87) + 0.05, -3)
# cifras
add(s_pop, S(100) - 0.05, -5)
add(s_gavel, S(103) + 0.1); add(s_gavel, S(110) + 0.1)
# mexico
add(lambda: s_whoosh(0.9, True), S(115) - 0.05)
add(s_pop, S(123) - 0.1, -5)
add(s_pop, S(130) - 0.05, -4)
add(lambda: s_whoosh(0.6, True), S(150) - 0.1, -5)
for k in range(8): add(s_coin, S(153) + 0.25 + k * 0.16, -4)
# petroleo
add(lambda: s_whoosh(0.6, False), S(168) - 0.1, -4)
add(lambda: s_whoosh(1.0, True), S(173) + 0.05)
add(s_pop, S(183) - 0.3, -5)
add(s_pop, S(189) - 0.05, -4)
# resumen
for idx in (192, 197, 202): add(s_pop, S(idx) - 0.1, -4)
add(s_door, S(192) + 0.6, -3)
add(s_pop, S(210) - 0.1, -4)
# pregunta
for idx in (221, 223, 226): add(s_pop, S(idx) - 0.15, -4)
add(s_pop, S(227) - 0.1, -5)

# ---------------------------------------------------------------- mix + checks
mix = v + music_d + sfx
over = tp(mix) - (-1.0)
if over > 0:  # whole-mix fixed gain only (still linear on the voice)
    k = g(-over - 0.05); mix *= k; v = v * k; music_d = music_d * k; sfx = sfx * k
    VL = lufs(v); VTP = tp(v)
out = np.stack([mix, mix], 1)
sf.write(f'{WORK}/mix.wav', out.astype(np.float32), SR, subtype='FLOAT')
sf.write(f'{WORK}/voice_stem.wav', np.stack([v, v], 1).astype(np.float32), SR, subtype='FLOAT')
# proof that the voice stem is the original x constant gain
ratio = v[:len(VOICE_ORIG)] / np.where(np.abs(VOICE_ORIG) > 1e-4, VOICE_ORIG, np.nan)
print('stem/original ratio: min %.6f max %.6f' % (np.nanmin(ratio), np.nanmax(ratio)))
vv = v[:int(VOICE_LEN * SR)]
report = {
    'voice_LUFS_mono': round(VL, 2), 'voice_gain_dB': round(GAIN_DB, 2), 'voice_TP': round(VTP, 2),
    'music_LUFS_preduck': round(ML, 2), 'music_vs_voice_dB': round(ML - VL, 2),
    'music_LUFS_ducked': round(lufs(music_d[:int(VOICE_LEN * SR)]), 2),
    'sfx_peak_dBFS': round(db(np.abs(sfx).max()), 2), 'voice_peak_dBFS': round(db(np.abs(v).max()), 2),
    'sfx_TP': round(tp(sfx), 2),
    'voice_LUFS_stereo': round(lufs_st(v), 2), 'mix_LUFS_stereo': round(lufs_st(mix), 2), 'mix_LUFS_mono': round(lufs(mix), 2), 'mix_TP': round(tp(mix), 2),
    'n_sfx': len(events),
}
# per-event loudness check: sfx momentary loudness vs voice
print(json.dumps(report, indent=1))
json.dump(report, open(f'{WORK}/mix_report.json', 'w'), indent=1)

# momentary (400 ms) check around every SFX event
bad = []
for at, name in events:
    i0 = int(at * SR); i1 = i0 + int(0.4 * SR)
    ls = meter.integrated_loudness(np.pad(sfx[i0:i1], (0, max(0, int(0.4*SR) - (i1-i0))))) if i1 <= N else -99
    lm = meter.integrated_loudness(np.pad(music_d[i0:i1], (0, max(0, int(0.4*SR) - (i1-i0))))) if i1 <= N else -99
    bad.append((at, name, round(ls, 1), round(lm, 1)))
print('sfx momentary max:', max(b[2] for b in bad), ' music momentary max:', max(b[3] for b in bad))
print('voice momentary median:', round(np.median([meter.integrated_loudness(vv[i:i+int(0.4*SR)]) for i in range(0, len(vv)-int(0.4*SR), int(0.4*SR)) if np.abs(vv[i:i+int(0.4*SR)]).max() > 0.05]), 1))
