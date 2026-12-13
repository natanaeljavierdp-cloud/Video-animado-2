#!/usr/bin/env python3
"""SFX sintetizados + mezcla: voz -14 LUFS, musica -9 dB (ducking), efectos -12 dB."""
import json, os, re, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = 58.30
rs = np.random.RandomState(1)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def boom(amp=1.0):
    n = int(1.6 * SR); t = np.arange(n) / SR
    f = 30 + 55 * np.exp(-t / 0.12)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.004, 0.45)
    s += 0.25 * rs.randn(n) * env(n, 0.001, 0.025)
    return s * amp

def whoosh(amp=0.6, dur=0.5):
    n = int(dur * SR); x = rs.randn(n)
    # time-varying one-pole lowpass sweep
    y = np.zeros(n); fc = np.linspace(400, 5000, n) ** 1.0; fc = np.concatenate([fc[: n // 2 + 1], fc[n // 2:: -1]])[:n]
    a = np.exp(-2 * np.pi * fc / SR); acc = 0.0
    for i in range(n): acc = a[i] * acc + (1 - a[i]) * x[i]; y[i] = acc
    w = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return y * w * amp * 3

def tick(amp=0.35, f=2600):
    n = int(0.05 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * env(n, 0.0005, 0.008) + 0.3 * rs.randn(n) * env(n, 0.0002, 0.003)) * amp

def stamp(amp=0.9):
    n = int(0.5 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (70 + 60 * np.exp(-t / 0.03)) * t) * env(n, 0.001, 0.09)
    s += 0.6 * rs.randn(n) * env(n, 0.0005, 0.03)
    return s * amp

def crack(amp=0.7):
    n = int(0.7 * SR); s = np.zeros(n)
    for k in range(14):
        st = int(rs.uniform(0, 0.25) * SR); m = int(0.06 * SR)
        hp = np.diff(rs.randn(m + 1)) * env(m, 0.0003, rs.uniform(0.005, 0.02))
        s[st:st + m] += hp[: n - st]
    return s * amp

def ding(amp=0.45):
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 880 * t) + 0.6 * np.sin(2 * np.pi * 1320 * t) + 0.3 * np.sin(2 * np.pi * 1760 * t)) * env(n, 0.003, 0.3) * amp

def pop(amp=0.4):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (300 + 900 * np.exp(-t / 0.02)) * t) * env(n, 0.001, 0.04) * amp

track = np.zeros(int((DUR + 2) * SR))
def put(t, sig):
    i = int(t * SR); j = min(len(track), i + len(sig)); track[i:j] += sig[: j - i]

put(0.0, boom(1.0))
for B in (11.62, 18.44, 32.52, 41.15, 49.15, 52.42): put(B - 0.25, whoosh(0.5))
put(8.9, crack(0.8)); put(9.2, boom(0.9))
for k in range(10): put(12.36 + k * 0.05, tick(0.25, 2200 + k * 60))
for st in (14.56, 14.88, 15.2, 15.36): put(st, pop(0.45))
put(17.84, boom(0.9)); put(17.84, stamp(0.9))
for st in (20.56, 22.4, 23.36): put(st, pop(0.45))
put(26.2, whoosh(0.45, 0.4)); put(26.28, boom(0.5))
for h in (27.0, 27.32, 27.64, 27.96, 28.28, 28.6): put(h, tick(0.5, 1400)); put(h, pop(0.25))
put(31.48, boom(0.9)); put(31.48, stamp(0.9))
for k in range(5): put(35.92 + k * 0.18, tick(0.18, 3200))
put(37.45, pop(0.35)); put(38.9, pop(0.35)); put(39.6, pop(0.35)); put(40.3, boom(0.5))
put(43.3, pop(0.3)); put(46.2, pop(0.3)); put(47.76, ding(0.5))
for st in (49.17, 49.44, 50.24): put(st, pop(0.35))
put(50.9, pop(0.4)); put(52.6, boom(0.6))
track = track[: int(DUR * SR)]
track = track / max(1e-6, np.abs(track).max()) * 0.9
st = (np.stack([track, track], 1) * 32767).astype(np.int16)
with wave.open(os.path.join(HERE, "sfx.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

def lufs(path, extra=""):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", (extra + "," if extra else "") + "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])

def run(cmd): subprocess.run(cmd, check=True)

# 1) voz -> -14 LUFS (dos pasadas, lineal)
voice = os.path.join(HERE, "audio_compra_ahora_paga_despues.mp3")
o = subprocess.run(["ffmpeg", "-hide_banner", "-i", voice, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
m = json.loads(o[o.rindex("{"): o.rindex("}") + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", voice, "-af", ln + ",aresample=48000", "-ac", "2", "-c:a", "pcm_s24le", os.path.join(HERE, "voice_norm.wav")])
VI = lufs(os.path.join(HERE, "voice_norm.wav")); print("voz LUFS", VI)
# 2) musica a VI-9, efectos a VI-12
music = os.path.join(HERE, "assets", "musica_dinero_sin_filtro.mp3")
MI = lufs(music, f"atrim=0:{DUR}"); SI = lufs(os.path.join(HERE, "sfx.wav"))
gv = -14.0 - VI; gm = (-14 - 9) - MI; gs = (-14 - 12) - SI
print("musica", MI, "gain", gm, "| sfx", SI, "gain", gs)
fc = (f"[1:a]atrim=0:{DUR},asetpts=PTS-STARTPTS,aresample=48000,volume={gm:.2f}dB,afade=t=in:d=0.4,afade=t=out:st={DUR-1.2}:d=1.2[mu];"
      f"[0:a]volume={gv:.2f}dB,asplit=2[v][sc];"
      f"[mu][sc]sidechaincompress=threshold=0.04:ratio=5:attack=25:release=350:makeup=1[mud];"
      f"[2:a]volume={gs:.2f}dB[fx];"
      f"[v][mud][fx]amix=inputs=3:normalize=0:duration=first,apad=whole_dur={DUR},alimiter=limit=0.891:level=false[out]")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(HERE, "voice_norm.wav"), "-i", music, "-i", os.path.join(HERE, "sfx.wav"),
     "-filter_complex", fc, "-map", "[out]", "-c:a", "pcm_s24le", "-ar", "48000", os.path.join(HERE, "mix_main.wav")])
print("mezcla LUFS", lufs(os.path.join(HERE, "mix_main.wav")))
