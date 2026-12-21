import numpy as np, math, json, subprocess
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
TOT = 70.0
N = int(TOT * SR)
rng = np.random.RandomState(7)
ROOT = "/home/user/vyc"


def lp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), "low", output="sos"), x, axis=0)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), "high", output="sos"), x, axis=0)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1 / (SR / 2), f2 / (SR / 2)], "band", output="sos"), x, axis=0)


def env_adsr(n, a, r, sustain=1.0):
    e = np.ones(n) * sustain
    na, nr = int(a * SR), int(r * SR)
    na = min(na, n)
    e[:na] = np.linspace(0, sustain, na) ** 1.5 if na > 0 else e[:na]
    if nr > 0:
        nr = min(nr, n)
        e[-nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


def note_freq(name):
    names = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    n, o = name[:-1], int(name[-1])
    m = 12 * (o + 1) + names[n]
    return 440 * 2 ** ((m - 69) / 12)


def saw_pad(f, dur, detune=0.12, voices=5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for v in range(voices):
        d = (v - (voices - 1) / 2) * detune
        ff = f * 2 ** (d / 12)
        ph = rng.uniform(0, 1)
        vib = 0.0025 * np.sin(2 * np.pi * (4.5 + v * 0.3) * t + v)
        x = 2 * ((ff * t * (1 + vib) + ph) % 1) - 1
        out += x
    return out / voices


def place(buf, x, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    x = x[: len(buf) - i]
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    if x.ndim == 1:
        buf[i:i + len(x), 0] += x * gain * l * 1.41
        buf[i:i + len(x), 1] += x * gain * r * 1.41
    else:
        buf[i:i + len(x)] += x * gain


def reverb(x, rt=2.5, mix=0.3):
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir_l = rng.randn(n) * np.exp(-6.9 * t / rt)
    ir_r = rng.randn(n) * np.exp(-6.9 * t / rt)
    ir_l = lp(ir_l, 5000)
    ir_r = lp(ir_r, 5000)
    ir_l /= np.sqrt((ir_l ** 2).sum())
    ir_r /= np.sqrt((ir_r ** 2).sum())
    wl = fftconvolve(x[:, 0], ir_l)[: len(x)]
    wr = fftconvolve(x[:, 1], ir_r)[: len(x)]
    return x * (1 - mix) + np.stack([wl, wr], 1) * mix * 1.5


# ------------------------------------------------------------------ MUSIC
def music():
    buf = np.zeros((N, 2))
    t = np.arange(N) / SR
    # drone D1/D2 with slow filter movement
    d = 0.6 * np.sin(2 * np.pi * 36.71 * t) + 0.35 * np.sin(2 * np.pi * 73.42 * t + 0.4) + 0.12 * saw_pad(73.42, TOT, 0.05, 3)
    d = lp(d, 400)
    d *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.05 * t)
    buf += np.stack([d, d], 1) * 0.35
    # chord pads (strings)
    prog = [
        (0.0, 8.0, ["D3", "F3", "A3", "D4"]),
        (7.0, 8.0, ["Bb2", "D3", "F3", "A3"]),
        (14.0, 6.0, ["G2", "D3", "G3", "Bb3"]),
        (19.6, 1.2, []),
        (20.7, 8.0, ["D3", "F3", "A3", "E4"]),
        (27.5, 7.5, ["Bb2", "F3", "Bb3", "D4"]),
        (34.0, 8.0, ["C3", "G3", "C4", "Eb4"]),
        (41.0, 7.5, ["F2", "C3", "F3", "A3"]),
        (47.5, 7.6, ["G2", "D3", "G3", "Bb3", "D4"]),
        (54.9, 8.5, ["D3", "F#3", "A3", "D4", "F#4"]),  # warm major
        (62.4, 7.6, ["G2", "D3", "G3", "B3", "D4"]),
    ]
    for (t0, dur, notes) in prog:
        if not notes:
            continue
        ch = np.zeros(int((dur + 2.5) * SR))
        for nn in notes:
            x = saw_pad(note_freq(nn), dur + 2.5, 0.10, 5)
            ch += x
        ch = lp(ch, 1100 if t0 < 54 else 1600, 2)
        warm = t0 >= 54.8
        e = env_adsr(len(ch), 2.0 if not warm else 1.2, 3.0)
        ch *= e / len(notes)
        g = 0.45 if not warm else 0.62
        place(buf, ch, t0, g, pan=-0.2)
        place(buf, np.roll(ch, 900), t0, g * 0.8, pan=0.25)
    # sparse low bell / piano notes
    bells = [(1.0, "D2"), (5.0, "A2"), (9.2, "F2"), (12.0, "D2"), (16.0, "G2"), (23.0, "D2"), (26.5, "A2"), (30.0, "F2"),
             (33.5, "E2"), (37.0, "C2"), (40.5, "G2"), (44.0, "F2"), (48.0, "D2"), (51.5, "A2"), (58.0, "D3"), (61.5, "A2"),
             (65.0, "D2")]
    for (t0, nn) in bells:
        f = note_freq(nn)
        n = int(5 * SR)
        tt = np.arange(n) / SR
        x = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 2) + 0.15 * np.sin(2 * np.pi * 3.01 * f * tt) * np.exp(-tt * 3))
        x *= np.exp(-tt * 0.9) * (1 - np.exp(-tt * 200))
        place(buf, x, t0, 0.35, pan=rng.uniform(-0.3, 0.3))
    # high shimmer for warm moment
    n = int(9 * SR)
    tt = np.arange(n) / SR
    sh = sum(np.sin(2 * np.pi * note_freq(nn) * tt) for nn in ("A5", "D6", "F#6"))
    sh *= env_adsr(n, 1.5, 4.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * tt))
    place(buf, sh, 55.0, 0.06, 0.1)
    # near-silence before "El amor al dinero": duck everything 19.6-20.76
    g = np.ones(N)
    a, b = int(19.45 * SR), int(19.8 * SR)
    g[a:b] = np.linspace(1, 0.05, b - a)
    g[b:int(20.72 * SR)] = 0.05
    c = int(20.72 * SR)
    g[c:c + int(0.05 * SR)] = np.linspace(0.05, 1, int(0.05 * SR))
    buf *= g[:, None]
    # end fade during cierre
    fe = np.ones(N)
    s0, s1 = int(66.0 * SR), int(69.9 * SR)
    fe[s0:s1] = np.linspace(1, 0, s1 - s0) ** 1.5
    fe[s1:] = 0
    buf *= fe[:, None]
    # fade in
    fi = int(0.4 * SR)
    buf[:fi] *= np.linspace(0, 1, fi)[:, None]
    buf = reverb(buf, 3.5, 0.35)
    return buf


# ------------------------------------------------------------------ SFX
def boom():
    n = int(3.0 * SR)
    tt = np.arange(n) / SR
    f = 55 * np.exp(-tt * 1.2) + 28
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-tt * 1.6)
    nz = lp(rng.randn(n), 300) * np.exp(-tt * 6) * 0.5
    hit = hp(rng.randn(n), 2000) * np.exp(-tt * 40) * 0.15
    return (x + nz + hit) * 0.9


def whoosh(dur=0.7):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = rng.randn(n)
    e = np.sin(np.pi * tt / dur) ** 2
    lo = lp(x, 900)
    hi = bp(x, 1200, 4000)
    mixk = tt / dur
    return (lo * (1 - mixk) + hi * mixk * 0.5) * e * 0.7


def page_turn():
    n = int(0.9 * SR)
    tt = np.arange(n) / SR
    x = bp(rng.randn(n), 800, 7000)
    e = np.exp(-((tt - 0.35) / 0.18) ** 2) + 0.5 * np.exp(-((tt - 0.12) / 0.05) ** 2)
    crinkle = (rng.rand(n) < 0.004) * rng.randn(n) * 3
    crinkle = bp(crinkle, 1500, 8000)
    return (x * e + crinkle * e) * 0.5


def rustle(dur=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = bp(rng.randn(n), 600, 6000)
    am = lp(np.abs(rng.randn(n)), 12) * 3
    crinkle = bp((rng.rand(n) < 0.006) * rng.randn(n) * 4, 1000, 9000)
    e = np.sin(np.pi * tt / dur)
    return (x * am * 0.6 + crinkle) * e * 0.45


def clink(f0=None):
    n = int(1.2 * SR)
    tt = np.arange(n) / SR
    f0 = f0 or rng.uniform(2400, 3600)
    x = np.zeros(n)
    for k, (r, a, dcy) in enumerate(((1.0, 1.0, 9), (2.76, 0.6, 14), (5.4, 0.35, 20), (8.9, 0.2, 28), (1.5, 0.3, 11))):
        x += a * np.sin(2 * np.pi * f0 * r * tt + rng.uniform(0, 6)) * np.exp(-tt * dcy)
    x += hp(rng.randn(n), 4000) * np.exp(-tt * 200) * 0.4
    return x * 0.35


def coins_pile(nclinks=6, spread=0.5):
    n = int((spread + 1.3) * SR)
    out = np.zeros(n)
    for i in range(nclinks):
        c = clink()
        s = int(rng.uniform(0, spread) * SR)
        out[s:s + len(c)] += c[: n - s] * rng.uniform(0.4, 1.0)
    return out


def scratch(dur, rate=9.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = bp(rng.randn(n), 2500, 9000)
    strokes = (0.5 + 0.5 * np.sin(2 * np.pi * rate * tt + 2 * np.sin(2 * np.pi * 1.3 * tt))) ** 3
    grit = lp(np.abs(rng.randn(n)), 60) * 2
    return x * strokes * grit * 0.35


def candle_bed(dur):
    n = int(dur * SR)
    x = lp(rng.randn(n), 500) * 0.25
    x *= 0.7 + 0.3 * lp(np.abs(rng.randn(n)), 2) * 3
    cr = np.zeros(n)
    for i in range(int(dur * 2.2)):
        s = int(rng.uniform(0, dur - 0.05) * SR)
        m = int(0.015 * SR)
        cr[s:s + m] += hp(rng.randn(m), 1500) * np.exp(-np.arange(m) / (0.003 * SR)) * rng.uniform(0.3, 1.0)
    e = env_adsr(n, 0.5, 0.5)
    return (x + cr * 0.6) * e * 0.5


def shimmer(dur=2.0, cold=True):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    fs = (2093, 2637, 3136, 4186) if cold else (1175, 1480, 1760)
    x = sum(np.sin(2 * np.pi * f * tt + i) * (0.5 + 0.5 * np.sin(2 * np.pi * (5 + i) * tt)) for i, f in enumerate(fs))
    return x * env_adsr(n, 0.3, 1.2) * 0.12


def sfx():
    buf = np.zeros((N, 2))
    # candle beds (scene ranges)
    for (a, b) in ((0, 4.5), (9.3, 14.6), (14.6, 19.6), (19.6, 24.9), (29.7, 34.3), (34.3, 38.6), (41.7, 52.0), (56.3, 65.5)):
        place(buf, candle_bed(b - a), a, 0.6, pan=-0.3)
    # coins
    place(buf, coins_pile(5, 0.6), 0.25, 0.8, 0.3)
    place(buf, coins_pile(3, 0.4), 1.6, 0.5, -0.3)
    place(buf, clink(3000), 26.4, 0.7, 0.2)
    for i, tt in enumerate((29.9, 30.6, 31.3, 32.0, 32.8, 33.5)):
        place(buf, clink(), tt, 0.55, 0.3 if i % 2 else -0.2)
    place(buf, coins_pile(6, 0.5), 52.2, 0.7, -0.4)
    place(buf, coins_pile(4, 0.3), 54.98, 0.5, -0.4)
    # parchment
    place(buf, rustle(1.0), 0.0, 0.7, 0.0)
    place(buf, rustle(0.8), 14.6, 0.5, 0.2)
    for tt in (45.74, 46.62, 47.10):
        place(buf, rustle(0.9), tt, 0.8, 0.0)
    place(buf, rustle(0.7), 41.8, 0.5, 0.0)
    # page turns
    for tt in (9.25, 34.25, 56.25):
        place(buf, page_turn(), tt, 1.0, 0.0)
    # quill writing
    place(buf, scratch(T1 - T0), T0, 0.8, 0.1)
    place(buf, scratch(1.0, 11), 20.76, 0.8, 0.0)
    place(buf, scratch(2.3, 10), 0.05, 0.4, 0.0)
    # booms
    place(buf, boom(), 2.72, 1.0)
    place(buf, boom(), 20.76, 1.0)
    # whooshes on transitions
    for tt in (4.25, 7.3, 8.25, 19.45, 24.7, 29.5, 38.45, 51.9):
        place(buf, whoosh(0.6), tt, 0.6, 0.0)
    for tt in (14.3, 41.45):
        place(buf, whoosh(0.9), tt, 0.7, 0.0)
    # heart cold shimmer
    place(buf, shimmer(2.0, True), 29.15, 1.0, 0.1)
    place(buf, shimmer(3.0, False), 54.98, 1.0, -0.1)
    # gold title glint
    place(buf, shimmer(1.5, False), 11.35, 0.7, 0.0)
    # near silence: keep sfx quiet 19.6-20.76 except the boom
    g = np.ones(N)
    g[int(19.75 * SR):int(20.74 * SR)] = 0.08
    buf *= g[:, None]
    buf[int(69.8 * SR):] = 0
    return reverb(buf, 1.6, 0.18)


T0, T1 = 16.55, 19.45


def write(name, x):
    x = x / max(1e-9, np.abs(x).max()) * 0.8
    (x.astype(np.float32)).tofile(f"{ROOT}/{name}.f32")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{ROOT}/{name}.f32",
                    "-c:a", "pcm_s24le", f"{ROOT}/{name}.wav"], check=True)


if __name__ == "__main__":
    write("music", music())
    write("sfx", sfx())
    print("ok")
