"""Música de suspenso + efectos sintetizados (numpy) y mezcla con la voz.
Uso: python3 audio.py
"""
import os, sys, subprocess
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *  # noqa

SR = 48000
OUT = os.path.join(WORK, "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)
N = int(TOTAL * SR) + SR
meter = pyln.Meter(SR)


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def lp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "low")
    return signal.lfilter(b, a, x, axis=0)


def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "high")
    return signal.lfilter(b, a, x, axis=0)


def bp(x, f1, f2, order=2):
    b, a = signal.butter(order, [f1 / (SR / 2), f2 / (SR / 2)], "band")
    return signal.lfilter(b, a, x, axis=0)


def saw(freq, n, phase=0.0):
    t = np.arange(n) / SR
    return 2 * ((t * freq + phase) % 1.0) - 1


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def reverb(x, secs=1.8, mix=0.25):
    n = int(secs * SR)
    ir = rng.normal(0, 1, n) * env_exp(n, secs / 5)
    ir = lp(ir, 5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    if x.ndim == 1:
        wet = signal.fftconvolve(x, ir)[: len(x)]
    else:
        ir2 = np.roll(ir, 337)
        wet = np.stack([signal.fftconvolve(x[:, 0], ir)[: len(x)], signal.fftconvolve(x[:, 1], ir2)[: len(x)]], 1)
    return x * (1 - mix) + wet * mix


# ------------------------------------------------------------------ música
def music():
    mus = np.zeros((N, 2))
    bpm = 96
    beat = 60 / bpm
    bar = beat * 4
    # progresión Dm - Bb - Gm - A (2 compases cada uno)
    prog = [[50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52]]
    bass = [38, 34, 31, 33]
    nb = int(TOTAL / bar) + 2
    # pad de cuerdas trémolo
    for b in range(nb):
        ch = prog[(b // 2) % 4]
        t0 = b * bar
        i0 = int(t0 * SR)
        n = int(bar * SR)
        if i0 >= N:
            break
        n = min(n + int(0.3 * SR), N - i0)
        seg = np.zeros((n, 2))
        for k, m in enumerate(ch + [ch[0] + 12]):
            f = note(m)
            for det, pan in [(-0.12, 0.25), (0.11, 0.75)]:
                s = saw(f * 2 ** (det / 12), n, rng.random())
                seg[:, 0] += s * (1 - pan)
                seg[:, 1] += s * pan
        seg = lp(seg, 1400)
        tt = np.arange(n) / SR
        trem = 0.65 + 0.35 * np.sin(2 * np.pi * (bpm / 60 * 4) * tt)
        att = np.clip(tt / 0.25, 0, 1) * np.clip((n / SR - tt) / 0.3, 0, 1)
        seg *= (trem * att)[:, None] * 0.06
        mus[i0:i0 + n] += seg
    # drone grave
    tt = np.arange(N) / SR
    dr = np.sin(2 * np.pi * note(26) * tt) * 0.35 + np.sin(2 * np.pi * note(38) * tt) * 0.15
    dr *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * tt)
    mus += dr[:, None] * 0.25
    # bajo pulsante (corcheas) + bombo tipo latido + toms
    nbeats = int(TOTAL / beat) + 1
    kick_n = int(0.5 * SR)
    kt = np.arange(kick_n) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-kt * 28)) / SR) * env_exp(kick_n, 0.16)
    tom_n = int(0.7 * SR)
    tomt = np.arange(tom_n) / SR
    tom = np.sin(2 * np.pi * np.cumsum(95 + 60 * np.exp(-tomt * 15)) / SR) * env_exp(tom_n, 0.22)
    tom += lp(rng.normal(0, 1, tom_n), 900) * env_exp(tom_n, 0.03) * 0.5
    hat_n = int(0.06 * SR)
    hat = hp(rng.normal(0, 1, hat_n), 7000) * env_exp(hat_n, 0.012)
    for i in range(nbeats * 4):
        t = i * beat / 4
        i0 = int(t * SR)
        if i0 >= N - SR:
            break
        sec = 0 if t < S3 else (1 if t < S9 else 2)
        b16 = i % 16
        # latido: beat 1 y "y" del 1
        if b16 in (0, 3):
            v = 0.55 if b16 == 0 else 0.35
            mus[i0:i0 + kick_n] += (kick * v)[:, None]
        if sec >= 1 and b16 in (8, 14):
            mus[i0:i0 + tom_n, 0] += tom * 0.28
            mus[i0:i0 + tom_n, 1] += tom * 0.22
        if sec >= 1:
            v = 0.05 if i % 2 else 0.09
            mus[i0:i0 + hat_n, 0] += hat * v * 0.8
            mus[i0:i0 + hat_n, 1] += hat * v
        # bajo en corcheas
        if i % 2 == 0:
            bi = int(t / bar)
            f = note(bass[(bi // 2) % 4])
            n = int(beat / 2 * SR)
            s = saw(f, n) * env_exp(n, 0.12)
            s = lp(s, 380)
            mus[i0:i0 + n] += (s * (0.22 if sec else 0.14))[:, None]
    # ostinato de pizzicato agudo en las secciones de tensión
    for i in range(nbeats * 2):
        t = i * beat / 2
        if not (S3 <= t < S4 or S6 <= t < S8 or S9 <= t < END_MAIN):
            continue
        bi = int(t / bar)
        ch = prog[(bi // 2) % 4]
        m = ch[i % 3] + 24
        n = int(0.25 * SR)
        s = np.sin(2 * np.pi * note(m) * np.arange(n) / SR) * env_exp(n, 0.06)
        i0 = int(t * SR)
        pan = 0.3 if i % 2 else 0.7
        mus[i0:i0 + n, 0] += s * 0.05 * (1 - pan)
        mus[i0:i0 + n, 1] += s * 0.05 * pan
    mus = reverb(mus, 2.2, 0.22)
    # silencios dramáticos en los freeze
    g = np.ones(N)
    for f in FREEZES:
        a, b = int(f * SR), int((f + 0.55) * SR)
        g[a:b] = 0.25
    g = np.convolve(g, np.ones(2000) / 2000, mode="same")
    mus *= g[:, None]
    # entrada y salida
    fade_in = np.clip(tt / 0.6, 0, 1)
    fade_out = np.clip((TOTAL - tt) / 2.5, 0, 1)
    mus *= (fade_in * fade_out)[:, None]
    return mus


# ------------------------------------------------------------------ efectos
def sfx_boom():
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    f = 30 + 70 * np.exp(-t * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.55)
    s += lp(rng.normal(0, 1, n), 300) * env_exp(n, 0.08) * 0.8
    s += hp(rng.normal(0, 1, n), 2000) * env_exp(n, 0.01) * 0.3
    s = np.tanh(s * 1.5)
    st = np.stack([s, s], 1)
    return reverb(st, 2.5, 0.3)


def sfx_whoosh():
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    out = np.zeros(n)
    blk = 1200
    for i in range(0, n, blk):
        u = i / n
        fc = 300 + 4200 * np.sin(np.pi * u) ** 2
        seg = x[max(0, i - 400): i + blk]
        y = bp(seg, fc * 0.6, min(fc * 1.6, 20000))
        out[i: i + blk] = y[-len(out[i:i + blk]):]
    e = np.sin(np.pi * np.clip(t / 0.7, 0, 1)) ** 2
    s = out * e
    pan = np.linspace(0.2, 0.8, n)
    return np.stack([s * (1 - pan), s * pan], 1) * 2


def sfx_click():
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1800 * t) * env_exp(n, 0.006) + hp(rng.normal(0, 1, n), 3000) * env_exp(n, 0.003) * 0.6
    return np.stack([s, s], 1)


def sfx_pop():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    f = 500 + 500 * (1 - np.exp(-t * 40))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.05)
    s += np.sin(2 * np.pi * 120 * t) * env_exp(n, 0.04) * 0.6
    return reverb(np.stack([s, s], 1), 0.8, 0.15)


def sfx_stamp():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(60 + 120 * np.exp(-t * 30)) / SR) * env_exp(n, 0.12)
    s += lp(rng.normal(0, 1, n), 2500) * env_exp(n, 0.025) * 0.9
    s = np.tanh(s * 2)
    return reverb(np.stack([s, s], 1), 1.0, 0.2)


def sfx_riser_hit():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t * 9)) / SR) * env_exp(n, 0.4)
    metal = sum(np.sin(2 * np.pi * f * t) for f in [523, 787, 1131, 1559]) * env_exp(n, 0.35) * 0.15
    s = s + metal + hp(rng.normal(0, 1, n), 4000) * env_exp(n, 0.05) * 0.3
    return reverb(np.stack([s, s], 1), 2.0, 0.3)


GEN = {"boom": sfx_boom, "whoosh": sfx_whoosh, "click": sfx_click, "pop": sfx_pop, "stamp": sfx_stamp, "riser_hit": sfx_riser_hit}
# compensación por tipo (los clics se oyen bien con menos nivel)
TRIM = {"boom": 0, "whoosh": -2, "click": -4, "pop": -2, "stamp": 0, "riser_hit": 0}


def loud(x):
    if len(x) < int(0.45 * SR):
        x = np.concatenate([x, np.zeros((int(0.45 * SR) - len(x), 2))])
    return meter.integrated_loudness(x)


def main():
    # voz: solo ganancia a -14 LUFS (sin efectos)
    os.system(f'ffmpeg -v error -y -i "{WORK}/assets/voz.mp3" -ar {SR} -ac 2 "{OUT}/voz_raw.wav"')
    v, _ = sf.read(f"{OUT}/voz_raw.wav")
    lv = meter.integrated_loudness(v)
    gv = 10 ** ((-14.0 - lv) / 20)
    v = v * gv
    voice = np.zeros((N, 2))
    voice[: len(v)] = v[:N]
    print("voz LUFS", lv, "-> -14, ganancia dB", 20 * np.log10(gv), "pico", 20 * np.log10(np.abs(v).max()))
    sf.write(f"{OUT}/voz.wav", voice, SR, subtype="PCM_24")

    m = music()
    lm = meter.integrated_loudness(m[: int(END_MAIN * SR)])
    m *= 10 ** ((-14.0 - 9.0 - lm) / 20)
    print("música LUFS", lm, "-> -23")
    sf.write(f"{OUT}/musica.wav", m, SR, subtype="PCM_24")

    fx = np.zeros((N, 2))
    for t, kind in SFX:
        s = GEN[kind]()
        ls = loud(s)
        s *= 10 ** ((-14.0 - 12.0 + TRIM[kind] - ls) / 20)
        i0 = int(t * SR)
        n = min(len(s), N - i0)
        fx[i0:i0 + n] += s[:n]
    sf.write(f"{OUT}/efectos.wav", fx, SR, subtype="PCM_24")

    # ducking (sidechain) de música y efectos con la voz como llave; mezcla sin normalizar
    cmd = (
        f'ffmpeg -v error -y -i "{OUT}/voz.wav" -i "{OUT}/musica.wav" -i "{OUT}/efectos.wav" -filter_complex '
        '"[0:a]asplit=3[vk][vk2][vout];'
        '[1:a][vk]sidechaincompress=threshold=0.015:ratio=8:attack=25:release=400:makeup=1[mduck];'
        '[2:a][vk2]sidechaincompress=threshold=0.03:ratio=3:attack=5:release=200:makeup=1[fduck];'
        '[vout][mduck][fduck]amix=inputs=3:normalize=0:duration=longest[out]" '
        f'-map "[out]" -c:a pcm_s24le "{OUT}/mezcla.wav"'
    )
    subprocess.run(cmd, shell=True, check=True)
    mx, _ = sf.read(f"{OUT}/mezcla.wav")
    print("mezcla LUFS", meter.integrated_loudness(mx), "pico dBFS", 20 * np.log10(np.abs(mx).max()))


if __name__ == "__main__":
    main()
