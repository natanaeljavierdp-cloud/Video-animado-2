import numpy as np, subprocess, sys, random, wave
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
DUR = 1730 / 24  # 72.0833
N = int(DUR * SR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'lowpass', fs=SR, output='sos'), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'highpass', fs=SR, output='sos'), x)


def env_ad(n, a, d):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / (d * SR))
    return e


def add(buf, sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[:N - i]
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(sig), 0] += sig * gain * l * 1.414
    buf[i:i + len(sig), 1] += sig * gain * r * 1.414


def reverb(x, secs=2.8, mix=0.35):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (secs * SR / 6.5))
    ir = lp(ir, 5000)
    ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix * 1.6


# ======================= MUSIC =======================
def music():
    out = np.zeros((N, 2))
    # chord progression (Hz), each ~9s, minor suspense
    A1, C2, D2, E2, F2, G2 = 55.0, 65.41, 73.42, 82.41, 87.31, 98.0
    chords = [(A1, 2 * A1, 2 * C2 * 1.0, 2 * E2), (F2 * 0.5 * 2, 2 * F2, 2 * A1 * 2, 2 * C2 * 2),
              (D2, 2 * D2, 2 * F2, 2 * A1 * 2), (E2, 2 * E2, 2 * G2 * 1.0, 2 * 2 * 61.74)]
    seg = 9.0
    pad = np.zeros((N, 2))
    for ci in range(int(DUR / seg) + 2):
        ch = chords[ci % 4]
        st = ci * seg - 1.5
        i0, i1 = max(0, int(st * SR)), min(N, int((st + seg + 3) * SR))
        if i0 >= i1:
            continue
        tt = t[i0:i1]
        loc = tt - st
        e = np.clip(loc / 2.5, 0, 1) * np.clip((seg + 3 - loc) / 2.5, 0, 1)
        for k, f in enumerate(ch):
            for side, det in ((0, -0.6), (1, 0.6)):
                s = np.zeros_like(tt)
                for h in range(1, 6):
                    s += np.sin(2 * np.pi * (f + det * (k + 1) * 0.3) * h * tt + h * k) / h ** 1.6
                pad[i0:i1, side] += s * e * (0.9 if k == 0 else 0.5)
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)
    for c in range(2):
        pad[:, c] = lp(pad[:, c], 900) * lfo
    out += pad * 0.18
    # sub heartbeat pulses
    beat = np.zeros(N)
    tb = 8.4
    while tb < 71.0:
        inten = 1.0 if 43 < tb < 54 else 0.65
        for off, g in ((0, 1.0), (0.28, 0.6)):
            n = int(0.45 * SR)
            tt = np.arange(n) / SR
            s = np.sin(2 * np.pi * (48 + 30 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
            i = int((tb + off) * SR)
            beat[i:i + n] += s[:N - i] * g * inten
        tb += 1.55 if not (43 < tb < 54) else 1.2
    out[:, 0] += beat * 0.32
    out[:, 1] += beat * 0.32
    # sparse bells
    bell = np.zeros((N, 2))
    r = random.Random(3)
    notes = [440, 523.25, 659.25, 783.99, 880, 987.77]
    tb = 2.0
    while tb < 70:
        f = r.choice(notes)
        n = int(3.0 * SR)
        tt = np.arange(n) / SR
        s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 3)) * np.exp(-tt * 1.6)
        s *= np.clip(tt / 0.01, 0, 1)
        i = int(tb * SR)
        p = r.uniform(-0.7, 0.7)
        bell[i:i + n, 0] += s[:N - i] * (1 - p) * 0.5
        bell[i:i + n, 1] += s[:N - i] * (1 + p) * 0.5
        tb += r.uniform(2.5, 5.0)
    out += bell * 0.05
    # airy noise texture
    air = hp(lp(rng.standard_normal(N), 3000), 600) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    out[:, 0] += air * 0.012
    out[:, 1] += np.roll(air, 2400) * 0.012
    for c in range(2):
        out[:, c] = reverb(out[:, c], 3.0, 0.3)
    # fades: in 0-1.5s, out 70.3-71.8 (ends before closing)
    fade = np.clip(t / 1.5, 0, 1) * np.clip((71.8 - t) / 1.5, 0, 1)
    out *= fade[:, None]
    return out


# ======================= SFX =======================
def whoosh(d=0.9, up=True):
    n = int(d * SR)
    x = rng.standard_normal(n)
    tt = np.arange(n) / n
    env = np.sin(np.pi * tt) ** 2 if up else np.exp(-tt * 4)
    lo = lp(x, 900) * env
    hi = bp(x, 1500, 6000) * (np.sin(np.pi * np.clip(tt * 1.3 - 0.15, 0, 1)) ** 3)
    return (lo * 0.9 + hi * 0.5)


def pop():
    n = int(0.09 * SR)
    tt = np.arange(n) / SR
    f = 900 * np.exp(-tt * 18) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 45)


def puff():
    n = int(0.35 * SR)
    tt = np.arange(n) / SR
    return lp(rng.standard_normal(n), 1800) * np.exp(-tt * 14) * np.clip(tt / 0.008, 0, 1)


def click():
    n = int(0.02 * SR)
    return bp(rng.standard_normal(n), 2000, 6000) * np.exp(-np.arange(n) / SR * 300)


def bubble(f0):
    n = int(0.07 * SR)
    tt = np.arange(n) / SR
    f = f0 * (1 + tt * 14)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 55)


def drip():
    n = int(0.15 * SR)
    tt = np.arange(n) / SR
    f = 1200 * (1 + tt * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 30)


def crackle(d=0.7):
    n = int(d * SR)
    x = np.zeros(n)
    r = random.Random(int(d * 1000))
    i = 0
    while i < n - 2000:
        k = int(r.uniform(0.004, 0.04) * SR)
        m = int(r.uniform(0.002, 0.01) * SR)
        x[i:i + m] += rng.standard_normal(m) * r.uniform(0.3, 1)
        i += k
    return bp(x, 600, 5000)


def creak(d=1.3, f0=70):
    n = int(d * SR)
    x = np.zeros(n)
    r = random.Random(5)
    i = 0
    tt = 0
    while i < n:
        x[i] = r.uniform(0.6, 1)
        rate = f0 * (1 + 0.6 * np.sin(i / SR * 5.0) + r.uniform(-0.2, 0.2))
        i += int(SR / max(rate, 20))
    y = bp(x, 300, 1100, 2) + 0.6 * bp(x, 1300, 2000, 2)
    e = np.sin(np.pi * np.arange(n) / n) ** 0.7
    return y * e * 3


def boom(d=1.6):
    n = int(d * SR)
    tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * (40 + 40 * np.exp(-tt * 8)) * tt) * np.exp(-tt * 2.5)
    s += lp(rng.standard_normal(n), 400) * np.exp(-tt * 3) * 1.2
    return s


def splash(d=1.2):
    n = int(d * SR)
    tt = np.arange(n) / SR
    return bp(rng.standard_normal(n), 400, 7000) * np.exp(-tt * 4) * np.clip(tt / 0.02, 0, 1)


def rumble(d=1.8):
    n = int(d * SR)
    tt = np.arange(n) / SR
    e = np.clip(tt / 0.15, 0, 1) * np.exp(-tt * 1.4)
    return lp(rng.standard_normal(n), 220, 4) * e * 3


def hum(d):
    n = int(d * SR)
    tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * 60 * k * tt) / k for k in (1, 2, 3, 4, 5))
    s = np.tanh(s * 1.5)
    return s


def powerdown(d=1.2):
    n = int(d * SR)
    tt = np.arange(n) / SR
    f = 380 * np.exp(-tt * 2.2) + 40
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    return lp(s, 1500) * np.exp(-tt * 1.5)


def riser(d=1.0):
    n = int(d * SR)
    tt = np.arange(n) / SR
    f = 300 + 1500 * (tt / d) ** 2
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (tt / d) ** 2
    return s * 0.5 + bp(rng.standard_normal(n), 2000, 8000) * (tt / d) ** 3 * 0.6


def beep(f=1250, d=0.12):
    n = int(d * SR)
    tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 25) * np.clip(tt / 0.003, 0, 1)


def sfx():
    import render as R  # for window off times
    import scenes as S
    out = np.zeros((N, 2))
    for i, tw in enumerate([8.25, 20.65, 26.55, 34.75, 43.55, 50.15, 53.4, 57.7, 60.35, 63.85, 67.15]):
        add(out, whoosh(), tw - 0.35, 0.22, pan=-0.4 if i % 2 else 0.4)
    for x, td in zip(S.P_X, S.P_T):
        add(out, puff(), td, 0.35, pan=(x - 540) / 600)
        add(out, pop(), td, 0.12, pan=(x - 540) / 600)
    pops = [0.9, 1.25, 8.55, 11.1, 12.95, 15.1, 20.95, 23.0, 23.6, 26.0, 28.2, 37.0, 38.7, 41.25, 41.8, 42.95, 43.85, 47.1,
            48.3, 50.45, 55.45, 56.5, 58.15, 58.85, 59.25, 61.0, 62.65, 64.0, 64.15, 65.6, 17.3, 17.85, 24.5, 27.35, 46.0, 50.4, 55.4, 56.85]
    for p in pops:
        add(out, pop(), p, 0.16)
    # lights off: hum + clicks
    hd = 20.6 - 15.5
    h = hum(hd)
    tt = np.arange(len(h)) / SR + 15.5
    lf = np.array([S.lit_frac(x) for x in np.arange(15.5, 20.6, 0.05)])
    lf_i = np.interp(tt, np.arange(15.5, 20.6, 0.05)[:len(lf)], lf)
    h *= lf_i * np.clip((tt - 15.5) / 0.3, 0, 1)
    add(out, lp(h, 2000), 15.5, 0.06)
    add(out, lp(hum(4.5), 1500) * np.clip(np.arange(int(4.5 * SR)) / SR / 1.0, 0, 1) * np.clip((4.5 - np.arange(int(4.5 * SR)) / SR) / 0.5, 0, 1), 11.0, 0.03)
    offs = sorted(w[2] for w in S.WIN if w[1])
    for k, o in enumerate(offs[::6]):
        add(out, click(), o, 0.12, pan=random.Random(k).uniform(-0.8, 0.8))
    for lx, toff in S.LAMPS:
        add(out, click(), toff, 0.3, pan=(lx - 540) / 600)
        add(out, beep(180, 0.25), toff, 0.06, pan=(lx - 540) / 600)
    add(out, powerdown(), 15.1, 0.18)
    # subway / water
    add(out, powerdown(1.0), 23.6, 0.14)
    for x, td in S.DRIPS:
        add(out, drip(), td + 0.45, 0.10, pan=(x - 540) / 600)
    r = random.Random(9)
    for k in range(140):
        bt = r.uniform(24.3, 26.9)
        add(out, bubble(r.uniform(250, 700)), bt, 0.10 * r.uniform(0.4, 1), pan=r.uniform(-0.8, 0.8))
    d = 3.0
    n = int(d * SR)
    tt = np.arange(n) / SR
    rush = lp(rng.standard_normal(n), 900, 2) * np.clip(tt / 1.2, 0, 1) * np.clip((d - tt) / 0.6, 0, 1)
    add(out, rush, 24.1, 0.35)
    add(out, rush, 24.1, 0.25, pan=0.5)
    # cracks / roots
    for pts, td in S.CRACKS:
        add(out, crackle(0.7), td, 0.35, pan=(pts[0][0] - 540) / 600)
    add(out, rumble(1.2), 30.5, 0.25)
    # leaves rustle for vines
    n = int(2.2 * SR)
    tt = np.arange(n) / SR
    add(out, bp(rng.standard_normal(n), 2500, 8000) * np.sin(np.pi * tt / 2.2) * (0.5 + 0.5 * np.sin(tt * 23)), 32.4, 0.05)
    # chernobyl geiger-ish ticks
    r = random.Random(4)
    tb = 37.0
    while tb < 40.0:
        add(out, click(), tb, 0.08, pan=r.uniform(-0.5, 0.5))
        tb += r.expovariate(9)
    # bridge
    add(out, creak(1.4, 60), 47.6, 0.18, pan=-0.3)
    add(out, creak(1.0, 90), 48.6, 0.22, pan=0.3)
    for k in range(8):
        add(out, beep(2200 - k * 120, 0.06), 48.9 + k * 0.05, 0.05)  # cables snapping
    add(out, boom(1.8), 49.35, 0.5)
    add(out, splash(1.3), 49.85, 0.35)
    # crumble
    add(out, creak(1.0, 50), 51.0, 0.12)
    add(out, rumble(2.0), 52.25, 0.6)
    for k in range(10):
        add(out, boom(0.5), 52.35 + k * 0.11, 0.12, pan=random.Random(k).uniform(-0.7, 0.7))
    add(out, crackle(1.2), 52.3, 0.25)
    # remains
    add(out, boom(1.2), 55.3, 0.25)  # pyramids rise
    add(out, splash(0.5) * 0.4 + boom(0.5) * 0.6, 58.45, 0.25)  # bottle lands
    for k in range(7):
        add(out, beep(1250, 0.1), 60.8 + k * 0.4, 0.05, pan=0.3)
    # poll
    for k in range(3):
        add(out, click(), 64.35 + k * 0.16 + 0.2, 0.3)
    tb = 65.1
    while tb < 67.3:
        add(out, click(), tb, 0.18)
        tb += 0.45
    add(out, riser(0.9), 66.4, 0.12)
    add(out, boom(1.5), 67.3, 0.25)
    add(out, beep(880, 1.5) * 0.5 + beep(1320, 1.5) * 0.3, 67.55, 0.12)
    out = np.tanh(out * 1.0)
    fade = np.clip((71.95 - t) / 0.4, 0, 1)
    return out * fade[:, None]


def load_voice(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
    out = np.zeros(N)
    out[:min(N, len(v))] = v[:N]
    return out


def rms(x):
    return np.sqrt(np.mean(x ** 2) + 1e-12)


if __name__ == '__main__':
    v = load_voice(sys.argv[1])
    m = music()
    s = sfx()
    vr = rms(v[v != 0])
    m *= (vr * 10 ** (-17 / 20)) / rms(m[int(2 * SR):int(70 * SR)])
    s *= (vr * 10 ** (-12 / 20)) / (rms(s[np.abs(s).sum(1) > 1e-4]) + 1e-9)
    mix = m + s
    mix[:, 0] += v
    mix[:, 1] += v
    pk = np.abs(mix).max()
    g = 10 ** (-1.0 / 20) / pk
    mix *= g
    print('voice rms dB', 20 * np.log10(vr * g), 'peak gain', g)
    pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2')
    with wave.open(sys.argv[2], 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
