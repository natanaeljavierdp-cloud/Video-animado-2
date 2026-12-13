# -*- coding: utf-8 -*-
"""Efectos sintetizados + mezcla: voz -14 LUFS (solo ganancia), musica -9 dB y efectos -12 dB respecto a la voz,
con ducking (sidechain) de la musica bajo la voz."""
import os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 55.0
TMP = sys.argv[1]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def lufs(path):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
    return i


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def boom(dur=1.4):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 32 + 60 * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * env(n, 0.004, 0.45)
    click = np.random.default_rng(1).normal(0, 1, n) * env(n, 0.0005, 0.012) * 0.5
    return x + click


def whoosh(dur=0.55, rev=False):
    n = int(SR * dur)
    rng = np.random.default_rng(2)
    x = rng.normal(0, 1, n)
    # filtro paso banda movil (simple: suavizado variable)
    out = np.zeros(n)
    y = 0
    for i in range(n):
        p = i / n
        a = 0.02 + 0.35 * np.sin(np.pi * p)
        y = y + a * (x[i] - y)
        out[i] = y
    out = out - np.convolve(out, np.ones(40) / 40, "same")
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    out = out * e
    return out[::-1] if rev else out


def tick():
    n = int(SR * 0.04)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 2400 * t) * env(n, 0.0005, 0.006) + np.sin(2 * np.pi * 5200 * t) * env(n, 0.0002, 0.003) * 0.4


def stamp_sfx():
    n = int(SR * 0.5)
    rng = np.random.default_rng(4)
    thump = boom(0.5)[:n] * 0.9
    crack = rng.normal(0, 1, n) * env(n, 0.0005, 0.03)
    crack = crack - np.convolve(crack, np.ones(12) / 12, "same")
    return thump + crack * 0.8


def lock_click():
    n = int(SR * 0.35)
    t = np.arange(n) / SR
    a = np.sin(2 * np.pi * 3100 * t) * env(n, 0.0003, 0.01)
    b = np.zeros(n)
    k = int(0.07 * SR)
    b[k:] = (np.sin(2 * np.pi * 1900 * t[:n - k]) + 0.5 * np.sin(2 * np.pi * 4300 * t[:n - k])) * env(n - k, 0.0003, 0.03)
    return a + b + boom(0.35)[:n] * 0.4


def ching():
    n = int(SR * 1.0)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * env(n, 0.001, d) * g for f, d, g in ((2637, 0.35, 1), (3951, 0.25, 0.6), (5274, 0.15, 0.3)))
    return x + tick()[:n].sum() * 0


def pop():
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    f = 300 + 900 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.03)


def thud():
    return boom(0.5) * 0.6


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


EVENTS = []  # (tiempo, sonido, ganancia)
EVENTS += [(0.0, norm(boom(1.8)), 1.0), (0.0, norm(whoosh(0.4)), 0.4)]
EVENTS += [(6.3, norm(whoosh(0.5)), 0.5), (7.2, norm(lock_click()), 0.9), (7.22, norm(boom(1.0)), 0.6)]
EVENTS += [(8.42, norm(whoosh(0.4)), 0.7), (8.68, norm(boom(1.4)), 0.9)]
for i in range(0, 14, 3):
    EVENTS.append((9.75 + i * 0.17, norm(whoosh(0.35)), 0.25))
EVENTS += [(11.16, norm(ching()), 0.5), (14.4, norm(stamp_sfx()), 1.0), (14.42, norm(boom(1.2)), 0.8)]
EVENTS += [(15.36, norm(whoosh(0.4)), 0.7), (15.7, norm(whoosh(0.5)), 0.35)]
for st in (17.38, 19.26, 20.54):
    for k in range(7):
        EVENTS.append((st + k * 0.06, norm(tick()), 0.35))
EVENTS += [(22.7, norm(thud()), 0.6), (23.4, norm(thud()), 0.9), (23.45, norm(whoosh(0.8, rev=False)), 0.25)]
EVENTS += [(24.28, norm(whoosh(0.4)), 0.7)]
for k in range(14):
    EVENTS.append((24.65 + k * 0.3, norm(pop()), 0.18))
EVENTS += [(29.5, norm(whoosh(0.7)), 0.6), (30.2, norm(boom(1.3)), 0.8), (30.9, norm(stamp_sfx()), 1.0), (30.92, norm(boom(1.2)), 0.7)]
EVENTS += [(31.36, norm(whoosh(0.4)), 0.7), (33.06, norm(boom(1.4)), 0.9), (33.06, norm(lock_click()), 0.4), (35.5, norm(whoosh(1.2, rev=True)), 0.45)]
EVENTS += [(37.16, norm(whoosh(0.4)), 0.7), (37.4, norm(whoosh(0.4)), 0.35), (41.4, norm(whoosh(0.4)), 0.35)]
EVENTS += [(43.14, norm(ching()), 0.35)]
for k in range(7):
    EVENTS.append((44.12 + k * 0.1, norm(tick()), 0.3))
EVENTS += [(45.91, norm(whoosh(0.4)), 0.7), (46.15, norm(boom(1.0)), 0.6), (46.9, norm(pop()), 0.5), (48.6, norm(pop()), 0.5)]
EVENTS += [(49.76, norm(whoosh(0.4)), 0.7), (49.95, norm(boom(1.4)), 0.6)]

n = int(SR * (DUR + 2))
fx = np.zeros(n)
for t, s, g in EVENTS:
    i = int(t * SR)
    j = min(n, i + len(s))
    fx[i:j] += s[:j - i] * g
fx = fx / (np.max(np.abs(fx)) + 1e-9) * 0.7
fx = fx[: int(SR * DUR)]
st = np.stack([fx, fx], 1).astype(np.float32)
fx_path = os.path.join(TMP, "sfx_raw.wav")
import wave
with wave.open(fx_path, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())

voice_src = os.path.join(HERE, "audio_tarjetas_regalo.mp3")
music_src = os.path.join(HERE, "assets", "musica_dinero_sin_filtro.mp3")

# 1) Voz: solo ganancia hasta -14 LUFS
v_l = lufs(voice_src)
v_gain = -14.0 - v_l
voice = os.path.join(TMP, "voice.wav")
run(["ffmpeg", "-y", "-v", "error", "-i", voice_src, "-af", "aresample=48000,aformat=channel_layouts=stereo,volume=%.3fdB" % v_gain,
     "-c:a", "pcm_f32le", voice])
# 2) Musica: bucle hasta 55 s, -23 LUFS (= voz -9 dB)
music_loop = os.path.join(TMP, "music_loop.wav")
run(["ffmpeg", "-y", "-v", "error", "-i", music_src, "-i", music_src, "-filter_complex",
     "[0:a][1:a]acrossfade=d=3:c1=tri:c2=tri,aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.2f,afade=t=in:d=0.4,afade=t=out:st=%.2f:d=1.8" % (DUR, DUR - 1.8),
     "-c:a", "pcm_f32le", music_loop])
m_gain = -23.0 - lufs(music_loop)
music = os.path.join(TMP, "music.wav")
run(["ffmpeg", "-y", "-v", "error", "-i", music_loop, "-af", "volume=%.3fdB" % m_gain, "-c:a", "pcm_f32le", music])
# 3) Efectos: -26 LUFS (= voz -12 dB)
f_gain = -26.0 - lufs(fx_path)
sfx = os.path.join(TMP, "sfx.wav")
run(["ffmpeg", "-y", "-v", "error", "-i", fx_path, "-af", "volume=%.3fdB" % f_gain, "-c:a", "pcm_f32le", sfx])
# 4) Ducking + mezcla. Limitador solo de seguridad en el master (-1 dBTP).
out = os.path.join(TMP, "mix_main.wav")
r = run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-i", music, "-i", sfx, "-filter_complex",
         "[0:a]asplit=2[v][vk];"
         "[1:a][vk]sidechaincompress=threshold=0.03:ratio=5:attack=25:release=450:makeup=1[md];"
         "[v][md][2:a]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.89:attack=1:release=60:level=disabled[o]",
         "-map", "[o]", "-c:a", "pcm_f32le", out])
print(r.stderr)
print("voz %.1f LUFS -> gain %.2f dB | musica gain %.2f | sfx gain %.2f" % (v_l, v_gain, m_gain, f_gain))
for p in (voice, music, sfx, out):
    rr = run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"])
    print(os.path.basename(p), re.findall(r"I:\s+(-?[\d.]+) LUFS", rr.stderr)[-1], "LUFS  peak",
          re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", rr.stderr)[-1])
