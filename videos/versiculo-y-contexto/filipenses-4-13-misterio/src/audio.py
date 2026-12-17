"""Procedural mystery score + SFX + mix. Everything synthesized here (no ElevenLabs, no downloads)."""
import os, sys, math
import numpy as np
import scipy.io.wavfile as wf
import scipy.signal as sg
import pyloudnorm as pyln
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import A, MAIN_DUR, CIERRE, W as WD

SR = 48000
TOT = MAIN_DUR + CIERRE
N = int(TOT * SR)
t = np.arange(N) / SR
rng = np.random.RandomState(1)


def env_lin(points):
    xs, ys = zip(*points)
    return np.interp(t, xs, ys)


def lp(x, f, o=2):
    return sg.sosfilt(sg.butter(o, f, "low", fs=SR, output="sos"), x)


def hp(x, f, o=2):
    return sg.sosfilt(sg.butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, f1, f2, o=2):
    return sg.sosfilt(sg.butter(o, [f1, f2], "band", fs=SR, output="sos"), x)


def reverb(x, secs=2.5, wet=0.35, pre=0.02, seed=3):
    r = np.random.RandomState(seed)
    n = int(secs * SR)
    ir = r.randn(n) * np.exp(-np.arange(n) / SR * (6.9 / secs))
    ir = lp(ir, 5000)
    ir[: int(pre * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    y = sg.fftconvolve(x, ir)[: len(x)]
    return x * (1 - wet) + y * wet * 1.0


def add_at(buf, sig, t0, g=1.0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * g


def saw(f, n, ph=0.0):
    tt = np.arange(n) / SR
    return 2 * ((tt * f + ph) % 1.0) - 1


# ------------------------------------------------------------------ MUSIC
def music():
    m = np.zeros(N)
    sil0, sil1 = A["lograr_e"] + 0.05, A["significa2"] - 0.02   # near-total silence window
    res = A["significa2"]                                        # resolution begins
    # 1. drone: D1/D2 long notes with slow swell
    sw = 0.75 + 0.25 * np.sin(2 * np.pi * t / 11.0)
    drone = (np.sin(2 * np.pi * 36.71 * t) * 0.6 + np.sin(2 * np.pi * 73.42 * t + 0.4) * 0.45
             + lp(saw(73.42 * 1.002, N), 260) * 0.25)
    m += drone * sw * 0.55
    # 2. tense low strings: A2, Bb2, D3 cluster, slow tremolo, fades out at the answer
    st = np.zeros(N)
    for f, ph in ((110.0, 0.1), (116.54, 0.37), (146.83, 0.71)):
        vib = 1 + 0.003 * np.sin(2 * np.pi * 5.1 * t + ph * 6)
        ph_acc = np.cumsum(f * vib / SR)
        st += (2 * (ph_acc % 1.0) - 1) + (2 * ((ph_acc * 1.004 + ph) % 1.0) - 1)
    st = lp(st, 650, 4) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * t))
    st_env = env_lin([(0, 0), (3, 0.6), (20, 0.8), (sil0 - 0.3, 1.0), (sil0, 0.0), (TOT, 0.0)])
    m += st * 0.11 * st_env
    # 3. soft distant pulse (heartbeat-like low thump every 1.6 s), stops at the answer
    pulse = np.zeros(N)
    k = int(0.7 * SR)
    th = np.sin(2 * np.pi * 52 * np.arange(k) / SR * (1 - 0.15 * np.arange(k) / k)) * np.exp(-np.arange(k) / SR * 7)
    tp = 1.2
    while tp < sil0 - 0.5:
        add_at(pulse, th, tp, 1.0)
        add_at(pulse, th, tp + 0.32, 0.55)
        tp += 1.6
    pulse = lp(pulse, 180)
    m += pulse * 0.35 * env_lin([(0, 0.4), (8, 1.0), (TOT, 1.0)])
    # 4. warm resolution: D major chord, slow attack, stays soft
    chord = np.zeros(N)
    for f, g in ((146.83, 0.5), (185.0, 0.38), (220.0, 0.42), (293.66, 0.3), (440.0, 0.12)):
        chord += np.sin(2 * np.pi * f * t) * g + np.sin(2 * np.pi * f * 1.003 * t + 1) * g * 0.6
    chord = lp(chord, 1800)
    ch_env = env_lin([(0, 0), (res, 0), (res + 2.0, 1.0), (MAIN_DUR - 1.0, 0.8), (TOT, 0.0)])
    m += chord * 0.16 * ch_env
    # shimmer note on "atravesar"
    sh = np.sin(2 * np.pi * 587.33 * t) * env_lin([(0, 0), (A["atravesar"], 0), (A["atravesar"] + 1.2, 0.05),
                                                   (A["atravesar"] + 7, 0.0), (TOT, 0)])
    m += sh
    m = reverb(m, 3.2, 0.45, seed=5)
    # global music envelope: fade in, near silence before the answer, fade out over the closing clip
    genv = env_lin([(0, 0), (1.5, 1), (sil0 - 0.25, 1), (sil0 + 0.05, 0.02), (sil1, 0.02), (res + 0.25, 1.0),
                    (MAIN_DUR - 0.5, 0.9), (TOT - 0.6, 0.0), (TOT, 0.0)])
    return m * genv


def room_tone():
    n = rng.randn(N)
    r = lp(n, 420, 2) * 0.6 + bp(n, 900, 2400) * 0.05
    r = reverb(r, 1.8, 0.5, seed=8)
    sil0, sil1 = A["lograr_e"] + 0.05, A["significa2"] - 0.02
    return r * env_lin([(0, 0), (1, 1), (sil0, 1), (sil0 + 0.2, 0.15), (sil1, 0.15), (sil1 + 0.4, 1),
                        (TOT - 1, 0.5), (TOT, 0)])


# ------------------------------------------------------------------ SFX
def s_boom():
    n = int(3.5 * SR)
    tt = np.arange(n) / SR
    f = 34 + 40 * np.exp(-tt * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.4)
    s += lp(rng.randn(n), 140) * np.exp(-tt * 10) * 1.5
    return reverb(s, 3.0, 0.4, seed=11)


def s_chain():
    n = int(1.6 * SR)
    out = np.zeros(n)
    for k in range(6):
        t0 = 0.05 + k * 0.09 + rng.uniform(0, 0.05)
        m = int(0.35 * SR)
        tt = np.arange(m) / SR
        s = np.zeros(m)
        for f in (2350, 3120, 4410, 5230):
            s += np.sin(2 * np.pi * f * rng.uniform(0.95, 1.05) * tt) * np.exp(-tt * rng.uniform(14, 24))
        add_at_l(out, s * rng.uniform(0.4, 1.0), t0)
    out = lp(out, 3500)  # distant
    return reverb(out, 2.4, 0.6, seed=12)


def add_at_l(buf, sig, t0):
    i = int(t0 * SR)
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def s_drop():
    m = int(0.12 * SR)
    tt = np.arange(m) / SR
    f = 1400 + 900 * (tt / tt[-1])
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 45)
    s = np.concatenate([s, np.zeros(int(2.5 * SR))])
    return reverb(s, 2.2, 0.65, seed=13)


def s_parchment(d=0.7):
    n = int(d * SR)
    x = bp(rng.randn(n), 1200, 7000)
    e = np.abs(sg.sosfilt(sg.butter(1, 18, "low", fs=SR, output="sos"), rng.randn(n))) * 6
    e *= np.sin(np.pi * np.arange(n) / n) ** 0.7
    return reverb(x * e, 1.2, 0.25, seed=14)


def s_rise(d=1.6):
    n = int(d * SR)
    tt = np.arange(n) / SR
    f = 55 * (1 + 0.5 * (tt / d) ** 1.5)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR)
    s *= (tt / d) ** 2 * np.minimum(1, (d - tt) / 0.08)
    return s


def s_air(d=2.4):
    n = int(d * SR)
    x = bp(rng.randn(n), 500, 4000)
    e = np.sin(np.pi * np.arange(n) / n) ** 1.5
    return reverb(x * e, 2.0, 0.5, seed=15)


def s_candle(d):
    n = int(d * SR)
    x = lp(rng.randn(n), 300) * 0.4  # soft flame rumble
    for _ in range(int(d * 2.5)):   # occasional tiny crackles
        c = int(0.01 * SR)
        cr = hp(rng.randn(c), 2000) * np.exp(-np.arange(c) / SR * 400)
        add_at_l(x, cr * rng.uniform(0.2, 0.6), rng.uniform(0, d - 0.02))
    x *= np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.3 * SR))
    return x


def sfx():
    s = np.zeros(N)
    add_at(s, s_candle(A["dos"]), 0.0, 0.8)
    add_at(s, s_candle(A["mira"] - A["fil"]), A["fil"], 0.6)
    add_at(s, s_candle(MAIN_DUR - A["sigueme"]), A["sigueme"], 0.7)
    add_at(s, s_chain(), 0.75, 0.8)             # "encadenado"
    add_at(s, s_boom(), A["pero"], 1.6)         # freeze 1
    add_at(s, s_parchment(0.9), A["fil"] - 0.1, 1.0)
    add_at(s, s_chain(), A["mira"] + 0.6, 0.7)
    add_at(s, s_drop(), A["mira"] + 1.6, 0.6)
    add_at(s, s_rise(1.6), A["preso"] - 1.6, 0.9)
    add_at(s, s_parchment(0.6), A["preso"], 1.0)  # PISTA 1
    add_at(s, s_chain(), A["preso"] + 0.9, 0.5)
    add_at(s, s_drop(), A["yhay"] - 0.4, 0.5)
    add_at(s, s_parchment(1.6), A["yhay"] + 0.2, 0.7)  # scroll pan
    add_at(s, s_rise(1.4), A["unvers"] - 1.2, 0.8)
    add_at(s, s_air(2.6), A["palabra"] - 0.4, 0.9)   # Greek word lights up
    add_at(s, s_rise(1.4), A["aparece"] - 1.1, 0.9)
    add_at(s, s_parchment(0.6), A["aparece"] + 0.25, 1.0)  # PISTA 2
    add_at(s, s_parchment(0.5), A["era"] + 0.1, 0.7)
    add_at(s, s_drop(), A["ycual"] + 0.3, 0.4)
    add_at(s, s_parchment(0.6), A["estar"], 0.5)
    add_at(s, s_boom(), A["atravesar"], 1.7)    # freeze 2
    # near-total silence window: no sfx there
    sil0, sil1 = A["lograr_e"] + 0.05, A["significa2"] - 0.02
    s *= env_lin([(0, 1), (sil0, 1), (sil0 + 0.05, 0.02), (sil1, 0.02), (sil1 + 0.05, 1), (TOT, 1)])
    return s


# ------------------------------------------------------------------ MIX
def lufs(x):
    return pyln.Meter(SR).integrated_loudness(x)


def main(vtarget=-14.0):
    sr, v = wf.read(f"{WD}/voz_edit.wav")
    v = v.astype(np.float64) / 32768
    if sr != SR:
        v = sg.resample_poly(v, SR, sr)
    voice = np.zeros(N)
    voice[: len(v)] = v[:N]
    vl = lufs(voice[: int(MAIN_DUR * SR)])
    voice *= 10 ** ((vtarget - vl) / 20)   # voice gain (volume only)
    mus = music()
    room = room_tone()
    ml = lufs(mus[: int(MAIN_DUR * SR)])
    mus *= 10 ** ((-23 - ml) / 20)     # music -9 dB vs voice
    rl = lufs(room[: int(MAIN_DUR * SR)])
    room *= 10 ** ((-35 - rl) / 20)    # stone-cell air, very low
    fx = sfx()
    fl = lufs(fx[: int(MAIN_DUR * SR)])
    fx *= 10 ** ((-26 - fl) / 20)      # effects -12 dB vs voice
    # sidechain ducking from the voice envelope (attack 40 ms, release 450 ms)
    e = np.abs(voice)
    e = sg.sosfilt(sg.butter(1, 12, "low", fs=SR, output="sos"), e)
    act = np.clip((20 * np.log10(e + 1e-9) + 45) / 15, 0, 1)
    g = np.zeros_like(act)
    a_att, a_rel = math.exp(-1 / (0.04 * SR)), math.exp(-1 / (0.45 * SR))
    # vectorised-ish one-pole with different attack/release (done on decimated signal for speed)
    dec = 48
    ad = act[::dec]
    gd = np.zeros_like(ad)
    aa, ar = math.exp(-1 / (0.04 * SR / dec)), math.exp(-1 / (0.45 * SR / dec))
    cur = 0.0
    for i, x in enumerate(ad):
        c = aa if x > cur else ar
        cur = c * cur + (1 - c) * x
        gd[i] = cur
    g = np.interp(np.arange(N), np.arange(len(gd)) * dec, gd)
    duck = 10 ** (-7.0 * g / 20)
    mix = voice + mus * duck + room * (10 ** (-3 * g / 20)) + fx * (10 ** (-3 * g / 20))
    # transparent look-ahead peak limiter on the master (ceiling -1 dBTP); only touches instantaneous peaks
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    ceil = 10 ** (-1.3 / 20)
    pk = np.abs(sg.resample_poly(mix, 4, 1)).reshape(-1, 4).max(1)[:N]
    greq = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    L = int(0.006 * SR)
    gm = minimum_filter1d(greq, 2 * L + 1)
    gs = uniform_filter1d(gm, L + 1)
    gs = np.minimum(gs, gm)
    dec = 1
    out = np.empty_like(gs)
    ar = math.exp(-1 / (0.09 * SR))
    cur = 1.0
    gl = gs.tolist()
    for i, x in enumerate(gl):
        cur = x if x < cur else ar * cur + (1 - ar) * x
        out[i] = cur
    mix = mix * out
    vpost = lufs((voice * out)[: int(MAIN_DUR * SR)])
    print("voice LUFS after master limiter", round(vpost, 2))
    print("limiter max GR dB", round(-20 * np.log10(out.min()), 2), "time >1dB GR s", round((out < 10 ** (-1 / 20)).sum() / SR, 2))
    print("voice LUFS", round(lufs(voice[: int(MAIN_DUR * SR)]), 2), "music", round(lufs(mus[: int(MAIN_DUR * SR)]), 2),
          "fx", round(lufs(fx[: int(MAIN_DUR * SR)]), 2), "mix", round(lufs(mix), 2), "peak", round(20 * np.log10(np.max(np.abs(mix))), 2))
    wf.write(f"{WD}/mix.wav", SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    wf.write(f"{WD}/music_only.wav", SR, (np.clip(mus * duck + fx + room, -1, 1) * 32767).astype(np.int16))


if __name__ == "__main__":
    main()
