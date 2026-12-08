#!/usr/bin/env python3
"""SFX synthesis + mix (voz -14 LUFS, música 0.35 con ducking, SFX 0.25, limitador -1 dBTP)."""
import os, sys, json, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

SR = 48000
WORK = R.WORK
TOTAL = float(sys.argv[1]) if len(sys.argv) > 1 else 62.7  # main + cierre
rng = np.random.default_rng(1)


def lp(x, a):
    """one-pole lowpass with per-sample or constant coefficient (vectorised by chunks)."""
    y = np.empty_like(x); s = 0.0
    a = np.broadcast_to(a, x.shape)
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y


def whoosh(d=0.75):
    n = int(SR * d); t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    env *= np.where(t < d * 0.6, (t / (d * 0.6)) ** 1.5, 1)
    noise = rng.standard_normal(n)
    a = 0.02 + 0.25 * np.sin(np.pi * t / d) ** 2
    y = lp(noise, a) - lp(lp(noise, a), 0.01)
    return y * env * 0.9


def boom():
    d = 1.6; n = int(SR * d); t = np.arange(n) / SR
    f = 38 + 50 * np.exp(-t * 7)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t * 2.3)
    y = np.tanh(y * 2.2) * 0.8
    click = rng.standard_normal(n) * np.exp(-t * 60) * 0.5
    y += lp(click, 0.15)
    return y


def click():
    d = 0.05; n = int(SR * d); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160) * 0.5
    y += lp(rng.standard_normal(n), 0.5) * np.exp(-t * 400) * 0.35
    return y


def tick():
    d = 0.03; n = int(SR * d); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 220) * 0.35


def place(track, snd, at, gain=1.0):
    i = int(at * SR)
    if i < 0:
        snd = snd[-i:]; i = 0
    j = min(len(track), i + len(snd))
    track[i:j] += snd[:j - i] * gain


def build_sfx(out_path):
    tr = np.zeros(int(SR * TOTAL))
    W = whoosh(); Wb = whoosh(0.5)
    for s, e, k in R.SCENES[1:]:
        place(tr, W, s - 0.45, 0.8)
    for t0 in (12.3, 38.25):
        place(tr, W, t0 - 0.1, 0.9)
    B = boom()
    for tc in (12.8, R.T0[98]):
        place(tr, B, tc - 0.01, 0.7)
    C = click()
    for k in range(len(R.PHRASES)):
        items, block, mode = R.layout_phrase(k)
        for (i, x, bl, _fp, size, ln) in items:
            if ln == 2:
                place(tr, C, R.T0[i] - 0.02, 0.55)
    for t0 in (R.T0[11], R.T0[17], R.T0[18], R.T0[135]):
        place(tr, C, t0, 0.7)
    place(tr, Wb, R.T0[130] - 0.05, 0.6)
    T = tick()
    for a, b, step in ((12.8, 13.62, 0.07), (24.0, 31.36, 0.16), (34.22, 36.9, 0.12)):
        t = a
        while t < b:
            place(tr, T, t, 0.8); t += step
    write_wav(out_path, tr)


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def loudnorm(inp, out, target=-14.0, extra=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", inp, "-af", f"{extra}loudnorm=I={target}:TP=-2:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"{extra}loudnorm=I={target}:TP=-2:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af", af + ",aresample=48000", "-ac", "2", out], check=True)


def peak(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(r.split("max_volume:")[1].split("dB")[0])


if __name__ == "__main__":
    voice_src, music_src, out = sys.argv[2], sys.argv[3], sys.argv[4]
    tmp = os.path.join(WORK, "atmp"); os.makedirs(tmp, exist_ok=True)
    v = os.path.join(tmp, "voice.wav"); m = os.path.join(tmp, "music.wav"); s = os.path.join(tmp, "sfx.wav")
    loudnorm(voice_src, v, -14)
    loudnorm(music_src, m, -14, extra=f"atrim=0:{TOTAL},")
    build_sfx(s)
    # SFX: peak at 25% of voice peak (-12 dB)
    vp = peak(v); sp = peak(s)
    sfx_gain_db = (vp - 12.04) - sp
    fo = TOTAL - 3.0
    fc = (f"[0:a]apad=whole_dur={TOTAL},asplit=2[vo][sc];"
          f"[1:a]atrim=0:{TOTAL},volume=0.35,afade=t=in:d=2,afade=t=out:st={fo}:d=3[mu];"
          f"[mu][sc]sidechaincompress=threshold=0.012:ratio=6:attack=50:release=300:makeup=1:knee=3[duck];"
          f"[2:a]aresample=48000,pan=stereo|c0=c0|c1=c0,volume={sfx_gain_db:.2f}dB[fx];"
          f"[vo][duck][fx]amix=inputs=3:normalize=0:duration=first,"
          f"alimiter=limit=0.84:attack=5:release=60:level=false,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", m, "-i", s, "-filter_complex", fc, "-map", "[a]",
                    "-t", str(TOTAL), "-c:a", "pcm_s16le", out], check=True)
    print("sfx gain dB", sfx_gain_db, "voice peak", vp)
