import numpy as np, soundfile as sf, pyloudnorm as pyln, os
from scipy import signal

SR = 48000
DUR = 61.0
N = int(DUR * SR)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.RandomState(42)

def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype='band', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def lp(x, f, order=2):
    sos = signal.butter(order, f, btype='low', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def hp(x, f, order=2):
    sos = signal.butter(order, f, btype='high', fs=SR, output='sos'); return signal.sosfilt(sos, x)
def tarr(d): return np.arange(int(d * SR)) / SR
def env_ad(d, a, dec):
    t = tarr(d); e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / dec); return e

def reverb_ir(dur=2.6, seed=0, damp=4000):
    r = np.random.RandomState(seed)
    t = tarr(dur)
    ir = r.randn(len(t)) * np.exp(-t * 6.9 / dur)
    ir = lp(ir, damp)
    ir[0] = 1.0
    return ir / np.sqrt((ir ** 2).sum())

def add(track, x, t0, g=1.0):
    i = int(t0 * SR)
    if i < 0:
        x = x[-i:]; i = 0
    if i >= len(track): return
    n = min(len(x), len(track) - i)
    track[i:i + n] += x[:n] * g

def note_hz(n):  # midi
    return 440 * 2 ** ((n - 69) / 12)

def saw(f, t, phase=0):
    return 2 * ((f * t + phase) % 1.0) - 1

# =========================================== MUSIC
def music():
    t = np.arange(N) / SR
    L = np.zeros(N); R = np.zeros(N)
    # section intensity automation
    def auto(points):
        xs, ys = zip(*points); return np.interp(t, xs, ys)
    inten = auto([(0, 0.0), (1.5, 0.55), (5.5, 0.7), (9.4, 0.65), (15.8, 0.8), (28.7, 0.95), (29.1, 0.55), (31.7, 0.7), (36.3, 0.85),
                  (38.4, 1.0), (39.0, 0.6), (39.9, 0.06), (41.0, 0.05), (42.1, 0.75), (44.6, 0.8), (46.2, 0.9), (52.7, 1.0), (53.2, 0.6),
                  (55.8, 0.7), (59.5, 0.6), (61.0, 0.0)])
    # chord progression (D minor): Dm, Bb, Gm, A ; 4s each
    chords = [[38, 45, 50, 53, 57], [34, 41, 46, 50, 53], [31, 43, 46, 50, 55], [33, 45, 49, 52, 57]]
    seg = 4.0
    pad = np.zeros(N); pad2 = np.zeros(N)
    for ci in range(int(DUR / seg) + 1):
        ch = chords[ci % 4]
        t0 = ci * seg - 0.8
        d = seg + 1.6
        tt = tarr(d)
        e = np.clip(tt / 1.0, 0, 1) * np.clip((d - tt) / 1.0, 0, 1)
        e = e ** 1.5
        sl = np.zeros(len(tt)); sl2 = np.zeros(len(tt))
        for n in ch:
            f = note_hz(n)
            for k, det in enumerate([-0.11, -0.04, 0.03, 0.09]):
                ph = rng.rand()
                v = saw(f * 2 ** (det / 12), tt, ph) * (0.6 if n < 40 else 0.35)
                if k % 2: sl += v
                else: sl2 += v
        add(pad, sl * e, t0); add(pad2, sl2 * e, t0)
    # string-like filter with slow swells
    pad = lp(lp(pad, 1400), 1800); pad2 = lp(lp(pad2, 1400), 1800)
    sw = 0.75 + 0.25 * np.sin(2 * np.pi * t / 7.3)
    L += pad * sw * 0.16; R += pad2 * sw * 0.16
    # sub drone D1/D2
    drone = np.sin(2 * np.pi * 36.7 * t) * 0.5 + np.sin(2 * np.pi * 73.4 * t + 0.4) * 0.3
    drone = drone * (0.8 + 0.2 * np.sin(2 * np.pi * t / 5))
    L += drone * 0.22; R += drone * 0.22
    # tense high tremolo strings (A5-Bb5 cluster) in investigation sections
    tremmask = auto([(0, 0), (15.8, 0), (16.8, 1), (28.7, 1), (29.2, 0), (35.8, 0), (36.6, 1), (38.4, 1), (38.6, 0), (46.2, 0), (47, 0.8), (52.7, 1), (53.3, 0), (61, 0)])
    hi = np.zeros(N)
    for n, det in [(81, 0), (82, 0.05), (69, -0.03)]:
        hi += saw(note_hz(n) * 2 ** (det / 12), t, rng.rand())
    hi = lp(bp(hi, 300, 5000), 3500)
    trem = 0.55 + 0.45 * np.sin(2 * np.pi * 7.5 * t)
    L += hi * trem * tremmask * 0.05; R += hi * (0.55 + 0.45 * np.sin(2 * np.pi * 7.5 * t + 1.3)) * tremmask * 0.05
    # riser before collapse
    rt = tarr(2.1); f = 200 * 2 ** (rt / 2.1 * 2.5)
    riser = np.sin(2 * np.pi * np.cumsum(f) / SR) * (rt / 2.1) ** 2 * 0.25 + bp(rng.randn(len(rt)), 800, 6000) * (rt / 2.1) ** 3 * 0.25
    add(L, riser, 36.3); add(R, riser, 36.3)
    # heartbeat pulse
    pulse = np.zeros(N)
    def thump(dur=0.5, f0=62, f1=38, g=1.0):
        tt = tarr(dur); ff = f1 + (f0 - f1) * np.exp(-tt * 18)
        return np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-tt * 9) * g
    beat = 1.0; x = 9.4
    while x < 60.4:
        if 39.85 <= x < 42.0:
            x = 42.1; continue
        beat = 0.78 if 46.2 <= x < 52.7 else 1.0
        add(pulse, thump(), x); add(pulse, thump(g=0.6), x + 0.27)
        x += beat
    pulse = lp(pulse, 180)
    pmask = auto([(0, 0), (9.3, 0), (10, 1), (28.7, 1), (29.1, 0.3), (31.7, 1), (61, 1)])
    L += pulse * pmask * 0.55; R += pulse * pmask * 0.55
    # final resolve: Dm high chord bloom at closing
    L *= inten; R *= inten
    # reverb
    irL, irR = reverb_ir(2.8, 1), reverb_ir(2.8, 2)
    wL = signal.fftconvolve(L, irL)[:N]; wR = signal.fftconvolve(R, irR)[:N]
    L = L * 0.7 + wL * 0.5; R = R * 0.7 + wR * 0.5
    # near silence before the name
    hole = auto([(0, 1), (39.8, 1), (40.1, 0.08), (41.0, 0.08), (42.05, 0.9), (61, 1)])
    return np.stack([L * hole, R * hole], 1)

# =========================================== SFX
def s_type():
    d = 0.09; tt = tarr(d)
    click = hp(rng.randn(len(tt)), 2500) * np.exp(-tt * 260)
    thunk = np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 70) * 0.8
    ping = np.sin(2 * np.pi * rng.uniform(2200, 3000) * tt) * np.exp(-tt * 60) * 0.15
    return (click * 0.9 + thunk + ping) * rng.uniform(0.8, 1.0)

def s_paper(d=0.45):
    tt = tarr(d)
    n = bp(rng.randn(len(tt)), 900, 6500)
    am = 0.5 + 0.5 * np.abs(lp(rng.randn(len(tt)), 30) * 6)
    e = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 1.5
    return n * am * e * 0.9

def s_pencil(d=0.7):
    tt = tarr(d)
    n = hp(rng.randn(len(tt)), 3000)
    am = (np.sin(2 * np.pi * 9 * tt) > 0).astype(float) * 0.7 + 0.3
    am = lp(am, 60)
    e = np.sin(np.pi * tt / d)
    return n * am * e * 0.35

def s_flash():
    d = 0.9; tt = tarr(d)
    click = hp(rng.randn(len(tt)), 3000) * np.exp(-tt * 400) * 1.2
    poof = lp(rng.randn(len(tt)), 1800) * np.minimum(1, tt / 0.02) * np.exp(-tt * 6) * 0.9
    whine = np.sin(2 * np.pi * np.cumsum(3500 - 2500 * tt / d) / SR) * np.exp(-tt * 5) * 0.06
    return click + poof + whine

def s_coin():
    d = 0.6; tt = tarr(d)
    x = np.zeros(len(tt))
    base = rng.uniform(2000, 2800)
    for r, a in [(1, 1), (1.53, 0.7), (2.41, 0.5), (3.37, 0.35), (4.1, 0.2)]:
        x += np.sin(2 * np.pi * base * r * tt + rng.rand() * 6) * a * np.exp(-tt * rng.uniform(7, 14))
    x += hp(rng.randn(len(tt)), 4000) * np.exp(-tt * 300) * 0.5
    return x * 0.4

def s_boom(g=1.0, d=1.8):
    tt = tarr(d)
    f = 34 + 70 * np.exp(-tt * 5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2)
    x += lp(rng.randn(len(tt)), 220) * np.exp(-tt * 14) * 1.2
    x += hp(rng.randn(len(tt)), 2000) * np.exp(-tt * 90) * 0.3
    return x * g

def s_stamp():
    d = 0.35; tt = tarr(d)
    thud = np.sin(2 * np.pi * 120 * tt) * np.exp(-tt * 30)
    slap = bp(rng.randn(len(tt)), 400, 5000) * np.exp(-tt * 45)
    return (thud + slap * 0.8) * 1.1

def s_whoosh(d=0.5, up=True):
    tt = tarr(d)
    n = rng.randn(len(tt))
    out = np.zeros(len(tt))
    seg = 256
    for i in range(0, len(tt), seg):
        u = i / len(tt)
        fc = 300 + 2200 * (np.sin(np.pi * u) if up else u)
        sos = signal.butter(2, [fc * 0.6, min(fc * 1.6, 20000)], btype='band', fs=SR, output='sos')
        out[i:i + seg] = signal.sosfilt(sos, n[i:i + seg])
    e = np.sin(np.pi * tt / d) ** 2
    return lp(out, 6000) * e * 1.2

def s_pop():
    d = 0.08; tt = tarr(d)
    return (np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 60) + hp(rng.randn(len(tt)), 3000) * np.exp(-tt * 300) * 0.4) * 0.8

def s_msg():
    d = 0.25; tt = tarr(d)
    a = np.sin(2 * np.pi * 988 * tt) * np.exp(-tt * 25) * (tt < 0.12)
    b = np.sin(2 * np.pi * 1318 * tt) * np.exp(-np.maximum(0, tt - 0.07) * 18) * (tt >= 0.07)
    return (a + b) * 0.35

def s_tick():
    d = 0.02; tt = tarr(d)
    return np.sin(2 * np.pi * 1700 * tt) * np.exp(-tt * 400) * 0.45

def s_murmur(d):
    tt = tarr(d); out = np.zeros(len(tt))
    for v in range(14):
        n = rng.randn(len(tt))
        f1 = rng.uniform(350, 850); f2 = rng.uniform(1100, 2200)
        voice = bp(n, f1 * 0.8, f1 * 1.25) + bp(n, f2 * 0.85, f2 * 1.2) * 0.5
        syl = lp(np.abs(rng.randn(len(tt))), rng.uniform(3, 6)) * 8
        syl = np.clip(syl - 0.3, 0, None)
        out += voice * syl * rng.uniform(0.5, 1)
    out = lp(out, 1800)
    e = np.clip(tt / 1.0, 0, 1) * np.clip((d - tt) / 0.8, 0, 1)
    return out / np.abs(out).max() * e

def s_wind(d):
    tt = tarr(d)
    n = lp(bp(rng.randn(len(tt)), 150, 900), 700)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * tt / 3.1) * np.sin(2 * np.pi * tt / 1.7)
    e = np.clip(tt / 0.8, 0, 1) * np.clip((d - tt) / 0.4, 0, 1)
    return n * am * e * 3

def s_rustle(d=1.0):
    tt = tarr(d); out = np.zeros(len(tt))
    for k in range(8):
        add(out, s_paper(rng.uniform(0.15, 0.35)) * rng.uniform(0.4, 1), rng.uniform(0, d - 0.35))
    return out

def s_snap():
    d = 0.3; tt = tarr(d)
    return hp(rng.randn(len(tt)), 1500) * np.exp(-tt * 50) * 0.9 + np.sin(2 * np.pi * 420 * tt) * np.exp(-tt * 30) * 0.3

def sfx():
    S = np.zeros(N)
    add(S, s_wind(5.6), 0.0, 0.35)
    for k in range(12):
        add(S, s_type(), 0.12 + k * 1.65 / 12)
    add(S, s_whoosh(0.55), 5.15, 0.8); add(S, s_flash(), 5.5, 0.55)
    add(S, s_paper(0.5), 5.75)
    for x in np.arange(7.2, 7.75, 0.07): add(S, s_tick(), x)
    for k in range(3): add(S, s_paper(0.3), 7.15 + k * 0.35, 0.6)
    add(S, s_coin(), 7.3, 0.6)
    for k in range(7): add(S, s_coin(), 8.25 + k * 0.17 + rng.uniform(0, 0.05), 0.7)
    add(S, s_whoosh(0.45), 9.1)
    add(S, s_murmur(6.6), 9.3, 0.45)
    for x in np.arange(12.0, 14.85, 0.075): add(S, s_tick(), x, 0.8)
    add(S, s_boom(0.35, 1.2), 14.85)
    add(S, s_whoosh(0.45), 15.5)
    add(S, s_paper(0.6), 16.05); add(S, s_pencil(0.8), 16.9)
    add(S, s_paper(0.5), 18.65, 0.7)
    add(S, s_paper(0.45), 21.95)
    for x in np.arange(24.0, 25.3, 0.07): add(S, s_tick(), x, 0.8)
    add(S, s_paper(0.45), 26.2)
    for x in np.arange(27.75, 28.5, 0.07): add(S, s_tick(), x, 0.8)
    add(S, s_stamp(), 28.75); add(S, s_boom(1.0), 28.75)
    add(S, s_whoosh(0.8), 29.15, 1.0); add(S, s_whoosh(0.5, False), 29.9, 0.6)
    add(S, s_pop(), 30.35)
    for r, t0 in [(1, 32.05), (2, 32.5), (3, 32.95)]:
        for i in range(min(4, 2 ** r)):
            add(S, s_pop(), t0 + i * 0.04 * (2 ** r / min(4, 2 ** r)), 0.6)
    for x in np.arange(33.6, 36.5, 0.42): add(S, s_coin(), x + rng.uniform(0, 0.08), 0.32)
    add(S, s_snap(), 38.42, 0.9); add(S, s_boom(1.0, 2.0), 38.42); add(S, s_rustle(1.0), 38.5, 0.8)
    add(S, s_flash(), 42.02, 1.0)
    for k in range(13): add(S, s_type(), 42.25 + k * 0.85 / 13)
    add(S, s_whoosh(0.45), 44.25, 0.9)
    for x in [44.75, 45.30, 45.85, 46.40]: add(S, s_msg(), x, 0.8)
    for x in [48.2, 48.8, 49.48]: add(S, s_boom(0.55, 0.9), x)
    add(S, s_msg(), 50.45, 0.6)
    add(S, s_boom(1.0), 52.76); add(S, s_flash()[: int(0.2 * SR)], 52.74, 0.5)
    add(S, s_whoosh(0.4), 53.95)
    add(S, s_whoosh(0.4), 55.55)
    add(S, s_paper(0.7), 56.35); add(S, s_stamp(), 57.12, 0.6)
    add(S, s_whoosh(0.6), 60.45, 0.9)
    return S

def limiter(x, ceil_db=-1.2, look=0.004, rel=0.08):
    c = 10 ** (ceil_db / 20)
    # 4x oversampled peak estimate
    up = signal.resample_poly(np.abs(x).max(axis=1) if x.ndim > 1 else np.abs(x), 4, 1)
    pk = np.abs(up).reshape(-1, 4).max(axis=1)[:len(x)]
    pk = np.maximum(pk, np.abs(x).max(axis=1) if x.ndim > 1 else np.abs(x))
    g = np.minimum(1, c / np.maximum(pk, 1e-9))
    n = int(look * SR)
    # min filter over lookahead window
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(g, size=2 * n + 1)
    # smooth release
    a = np.exp(-1 / (rel * SR))
    out = np.empty_like(g); s = 1.0
    for i in range(len(g)):
        s = g[i] if g[i] < s else a * s + (1 - a) * g[i]
        out[i] = s
    out = signal.sosfiltfilt(signal.butter(1, 400, fs=SR, output='sos'), out)
    out = np.minimum(out, g * 1.0 + (out - g).clip(0))
    return x * (out[:, None] if x.ndim > 1 else out)

if __name__ == '__main__':
    meter = pyln.Meter(SR)
    v, sr = sf.read(os.path.join(ROOT, 'audio', 'voz_final.wav'))
    assert sr == SR
    voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
    print('voice LUFS', meter.integrated_loudness(voice))
    m = music()
    lm = meter.integrated_loudness(m)
    m = m * 10 ** ((-23 - lm) / 20)
    print('music LUFS', meter.integrated_loudness(m))
    s = sfx()
    ls = meter.integrated_loudness(s)
    s = s * 10 ** ((-26 - ls) / 20)
    print('sfx LUFS', meter.integrated_loudness(s))
    # sidechain ducking for music
    envv = np.sqrt(np.maximum(lp(voice ** 2, 8), 0))
    envv = envv / (envv.max() + 1e-9)
    act = np.clip((20 * np.log10(envv + 1e-6) + 40) / 15, 0, 1)  # 0 silence .. 1 talking
    # attack 40ms release 350ms
    g = np.empty(N); st = 0.0
    aa, ar = np.exp(-1 / (0.04 * SR)), np.exp(-1 / (0.35 * SR))
    for i in range(0, N):
        x = act[i]
        st = aa * st + (1 - aa) * x if x > st else ar * st + (1 - ar) * x
        g[i] = st
    duck = 10 ** (-5.0 * g / 20)
    m = m * duck[:, None]
    sfx_duck = 10 ** (-2.0 * g / 20)
    k3 = 10 ** (-3.0103 / 20)
    s2 = np.stack([s * sfx_duck, s * sfx_duck], 1) * k3
    vst = np.stack([voice, voice], 1) * k3
    print('voice stereo LUFS', meter.integrated_loudness(vst), 'sfx stereo', meter.integrated_loudness(s2 / sfx_duck[:, None]))
    mix = vst + m + s2
    print('mix LUFS pre-limit', meter.integrated_loudness(mix), 'peak', 20 * np.log10(np.abs(mix).max()))
    mix = limiter(mix)
    print('mix LUFS', meter.integrated_loudness(mix), 'peak', 20 * np.log10(np.abs(mix).max()))
    sf.write(os.path.join(ROOT, 'audio', 'mix_main.wav'), mix, SR, subtype='FLOAT')
    sf.write(os.path.join(ROOT, 'audio', 'musica_dinero_sin_filtro.wav'), m / np.abs(m).max() * 0.5, SR, subtype='PCM_24')
