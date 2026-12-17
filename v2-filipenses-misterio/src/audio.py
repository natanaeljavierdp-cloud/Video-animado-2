"""Procedural royalty-free music + SFX, and the final mix (voice untouched, volume only)."""
import numpy as np, subprocess, json, os
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(BASE, 'assets'); O = os.path.join(BASE, 'out')
TOTAL = 61.3 + 4.5
N = int(TOTAL * SR)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR


def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
def env(n, a, r):
    e = np.ones(n); a = int(a * SR); r = int(r * SR)
    if a: e[:a] = np.linspace(0, 1, a) ** 2
    if r: e[-r:] *= np.linspace(1, 0, r) ** 2
    return e
def hz(m): return 440 * 2 ** ((m - 69) / 12)


def reverb(x, secs=3.0, wet=0.35, seed=1):
    r = np.random.default_rng(seed)
    n = int(secs * SR); tt = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-tt * 6.9 / secs)
    ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    out = np.zeros((len(x), 2))
    for c in range(2):
        irc = np.roll(ir, c * 37) if c else ir
        out[:, c] = (1 - wet) * x + wet * fftconvolve(x, irc)[:len(x)]
    return out


def string_note(f, dur, amp=1.0, seed=0):
    """Soft ensemble string: detuned saws, filtered, slow vibrato."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); tt = np.arange(n) / SR
    s = np.zeros(n)
    for k in range(5):
        det = f * (1 + r.uniform(-0.004, 0.004))
        vib = 1 + 0.0025 * np.sin(2 * np.pi * (4.8 + r.uniform(-.4, .4)) * tt + r.uniform(0, 6))
        ph = np.cumsum(det * vib) / SR
        s += 2 * (ph % 1) - 1
    s = lp(s, min(f * 4, 3500), 2)
    return s * env(n, min(1.8, dur / 3), min(2.0, dur / 3)) * amp / 5


def place(buf, x, t0):
    i = int(t0 * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(x))
    if buf.ndim == 2 and x.ndim == 1: x = np.stack([x, x], 1)
    buf[i:j] += x[:j - i]


# ---------------- MUSIC ----------------
def music():
    m = np.zeros(N)
    # low drone D1/A1 through whole piece with slow swell
    for f, a in [(hz(38), 0.5), (hz(45), 0.25), (hz(26 + 24), 0.12)]:
        ph = 2 * np.pi * f * t_all
        m += a * (np.sin(ph) + 0.3 * np.sin(2 * ph + 0.4 * np.sin(0.2 * t_all)))
    m *= 0.6 + 0.4 * np.sin(2 * np.pi * t_all / 13.0) ** 2
    # airy noise pad
    air = bp(rng.standard_normal(N), 300, 1400) * 0.05
    m += air * (0.5 + 0.5 * np.sin(2 * np.pi * t_all / 9.0))
    # minor string chords (D minor mystery) -> warm major at answer
    chords = [  # (start, dur, midi notes, amp)
        (0.0, 8.0, [50, 57, 62, 65], .55),
        (8.0, 4.7, [46, 53, 62, 65], .55),
        (12.7, 5.1, [50, 57, 60, 65], .5),
        (17.8, 5.5, [43, 55, 62, 70], .5),
        (23.2, 8.1, [46, 58, 62, 65, 69], .6),
        (31.3, 6.5, [45, 57, 61, 64], .55),
        (37.7, 3.5, [50, 57, 62, 65], .45),
        # near-silence ~41.0-42.0, then warm opening at the answer
        (42.6, 9.0, [50, 57, 62, 66, 69], .75),   # D major
        (51.3, 4.3, [43, 55, 59, 62, 67], .7),    # G major
        (55.4, 10.4, [50, 57, 62, 66, 69, 74], .7),
    ]
    st = np.zeros(N)
    for i, (s0, d, notes, a) in enumerate(chords):
        for k, nn in enumerate(notes):
            place(st, string_note(hz(nn), d + 1.5, a * (0.8 if nn > 60 else 1.0), seed=i * 10 + k), s0)
    m += st * 0.9
    # sparse low piano-like bell motifs
    def bell(f, dur=4.0):
        n = int(dur * SR); tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2.01 * f * tt) * np.exp(-tt * 3)) * np.exp(-tt * 1.4)
    for tt0, nn in [(1.0, 62), (4.5, 65), (13.0, 69), (19.5, 65), (24.4, 74), (27.0, 72), (32.0, 69), (45.0, 74), (47.5, 78), (52.0, 74), (56.0, 81)]:
        place(m, bell(hz(nn)) * 0.18, tt0)
    # near-silence before the answer
    g = np.ones(N)
    def ramp(a, b, v0, v1):
        i0, i1 = int(a * SR), int(b * SR); g[i0:i1] = np.linspace(v0, v1, i1 - i0)
    ramp(40.2, 41.0, 1, 0.06); g[int(41.0 * SR):int(42.0 * SR)] = 0.06; ramp(42.0, 42.8, 0.06, 1.0)
    # end tail fade over closing clip
    ramp(TOTAL - 3.5, TOTAL, 1, 0)
    m *= g
    return reverb(m, 4.0, 0.45, 3)


# ---------------- SFX ----------------
def sfx():
    s = np.zeros((N, 2))
    def hit(t0, a=1.0):
        n = int(3.0 * SR); tt = np.arange(n) / SR
        f = 45 + 50 * np.exp(-tt * 18)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.8)
        x += lp(rng.standard_normal(n), 200) * np.exp(-tt * 10) * 0.6
        place(s, x * a, t0)
    def whoosh(t0, d=0.7, a=0.6):
        n = int(d * SR); tt = np.linspace(0, 1, n)
        x = rng.standard_normal(n)
        lo = bp(x, 200, 900); hi = bp(x, 900, 3500)
        e = np.sin(np.pi * tt) ** 2
        y = (lo * (1 - tt) + hi * tt) * e
        st = np.stack([y * (1 - tt * 0.6), y * (0.4 + tt * 0.6)], 1)
        place(s, st * a, t0)
    def flame(t0, d, a=0.12):
        n = int(d * SR)
        x = bp(rng.standard_normal(n), 80, 600) * (0.7 + 0.3 * lp(rng.standard_normal(n), 3) * 8)
        cr = (rng.random(n) < 4 / SR) * rng.uniform(.3, 1, n)
        cr = hp(fftconvolve(cr, np.exp(-np.arange(200) / 30))[:n] * rng.standard_normal(n), 2000)
        place(s, (x + cr * 0.6) * env(n, 0.8, 0.8) * a, t0)
    def chain(t0, a=0.35):
        out = np.zeros(int(1.6 * SR))
        for k in range(6):
            n = int(0.25 * SR); tt = np.arange(n) / SR
            x = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * dmp) for f, dmp in [(2310, 22), (3180, 30), (4470, 35), (1620, 18)])
            x += hp(rng.standard_normal(n), 3000) * np.exp(-tt * 80)
            i = int((0.05 + k * 0.11 + rng.uniform(0, .04)) * SR)
            out[i:i + n] += x[:len(out) - i] * (0.9 - k * 0.1)
        out = lp(out, 3500)
        place(s, reverb(out, 2.5, 0.7, 5) * a, t0)
    def drop(t0, a=0.3):
        n = int(0.4 * SR); tt = np.arange(n) / SR
        f = 900 + 1400 * tt / 0.4
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 25)
        place(s, reverb(x, 2.0, 0.6, 6) * a, t0)
    def rustle(t0, d=0.8, a=0.25):
        n = int(d * SR)
        x = bp(rng.standard_normal(n), 1500, 7000)
        mod = np.clip(lp(rng.standard_normal(n), 25) * 12, 0, None)
        place(s, x * mod * env(n, 0.1, 0.3) * a, t0)
    def page_turn(t0, a=0.5):
        rustle(t0, 1.0, a)
        n = int(0.25 * SR); tt = np.arange(n) / SR
        flap = lp(rng.standard_normal(n), 900) * np.exp(-tt * 20)
        place(s, flap * a * 1.5, t0 + 0.85)
    def quill(t0, d, a=0.12):
        n = int(d * SR)
        x = bp(rng.standard_normal(n), 2500, 9000)
        strokes = (np.sin(2 * np.pi * 5.5 * np.arange(n) / SR + rng.uniform(0, 6)) > -0.2).astype(float)
        strokes = lp(strokes, 40) * np.clip(1 + lp(rng.standard_normal(n), 8) * 6, .3, 1.6)
        place(s, x * strokes * env(n, 0.05, 0.15) * a, t0)

    flame(0.0, 8.2, 0.10); flame(12.7, 5.2, 0.08); flame(23.2, 8.2, 0.07); flame(44.4, 7.0, 0.07)
    quill(2.0, 4.8)                          # S1 writing
    hit(7.2, 0.9)                            # freeze "no hablaba de ganar"
    for t0 in (7.75, 17.45, 44.15): whoosh(t0, 0.75, 0.5)   # flame transitions
    for t0 in (12.38, 22.98, 31.02, 37.48, 50.98): whoosh(t0, 0.6, 0.4)  # dark sweeps
    rustle(8.2, 1.0, 0.18)
    chain(15.1, 0.45); drop(16.6, 0.25); chain(47.2, 0.25)
    page_turn(19.55, 0.55)
    quill(24.4, 2.3, 0.14)                   # μεμύημαι
    rustle(29.4, 0.6, 0.15)
    hit(42.0, 1.0)                           # freeze lograr
    quill(42.03, 0.4, 0.18)                  # strike-through
    hit(43.72, 0.6)                          # atravesar (warm)
    rustle(51.3, 0.8, 0.15)
    return s


def lufs_gain(x, target):
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    l = meter.integrated_loudness(x)
    return 10 ** ((target - l) / 20), l


def main():
    os.makedirs(O, exist_ok=True)
    wav = os.path.join(O, 'voz48.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(A, 'voz.mp3'), '-ar', str(SR), '-ac', '1', '-f', 'f32le', wav + '.raw'], check=True)
    v = np.fromfile(wav + '.raw', np.float32).astype(np.float64)
    voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
    g, l0 = lufs_gain(voice[:int(61.3 * SR)], -14.0)
    voice *= g
    print('voice LUFS', l0, '-> -14, gain', g)
    mus = music(); fx = sfx()
    # level references: music -9 dB vs voice, SFX -12 dB vs voice (integrated loudness)
    vl = -14.0
    gm, lm = lufs_gain(mus[:int(61.3 * SR)], vl - 9); mus *= gm
    gf, lf = lufs_gain(fx[:int(61.3 * SR)], vl - 12); fx *= gf
    print('music', lm, 'sfx', lf)
    # sidechain ducking of music by voice envelope
    ve = np.abs(voice)
    k = int(0.05 * SR)
    ve = np.convolve(ve, np.ones(k) / k, 'same')
    thr = 0.02
    duck = np.where(ve > thr, 10 ** (-4 / 20), 1.0)
    # smooth attack/release
    sm = lp(duck, 3, 1)
    mus *= sm[:, None]
    mix = np.stack([voice, voice], 1) + mus + fx
    import pyloudnorm as pyln
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    def limit(x, ceil=0.89):
        pk = np.abs(x).max(1)
        g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
        w = int(0.006 * SR)
        g = minimum_filter1d(g, 2 * w + 1)
        g = uniform_filter1d(g, w)
        # slow release
        g = np.minimum(g, uniform_filter1d(minimum_filter1d(g, int(0.05 * SR)), int(0.03 * SR)))
        return x * g[:, None]
    for it in range(4):
        l = pyln.Meter(SR).integrated_loudness(mix[:int(61.3 * SR)])
        mix *= 10 ** ((-14.0 - l) / 20)
        mix = limit(mix)
    mix = np.clip(mix, -0.95, 0.95)
    print('peak', np.abs(mix).max())
    mix.astype(np.float32).tofile(os.path.join(O, 'mix.raw'))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', os.path.join(O, 'mix.raw'),
                    '-c:a', 'pcm_s24le', os.path.join(O, 'mix.wav')], check=True)
    os.remove(os.path.join(O, 'mix.raw')); os.remove(wav + '.raw')
    import pyloudnorm as pyln
    print('mix LUFS', pyln.Meter(SR).integrated_loudness(mix[:int(61.3 * SR)]))


if __name__ == '__main__':
    main()
