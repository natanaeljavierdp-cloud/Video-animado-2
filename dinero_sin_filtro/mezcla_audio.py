# Mezcla: voz (primer plano) + música baja + efectos sintetizados en los tiempos de eventos.json
import numpy as np, json, subprocess, wave, sys, os
SR = 48000
voice_path, out = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
def load(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch)
voice = load(voice_path)
TOT = 1134 / 24
n = int(TOT * SR)
mix = np.zeros((n, 2), np.float32)
mix[:len(voice)] += voice[:n] * 1.0
mus = load(os.path.join(HERE, "musica_dinero_sin_filtro.wav"))[:n]
env = np.ones(len(mus), np.float32); fo = int(1.2 * SR); env[-fo:] = np.linspace(1, 0.35, fo)
mix[:len(mus)] += mus * env[:, None] * 0.13
rng = np.random.default_rng(0)
def golpe():
    t = np.arange(int(1.2 * SR)) / SR
    f = 30 + 70 * np.exp(-t * 18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5)
    s = np.tanh(s * 2.2) * 0.55
    s[:300] += rng.standard_normal(300) * np.linspace(0.3, 0, 300)
    return s
def whoosh():
    m = int(0.55 * SR); t = np.arange(m) / SR
    nz = rng.standard_normal(m); out = np.zeros(m); acc = 0
    cut = 0.02 + 0.25 * np.sin(np.pi * t / t[-1]) ** 2
    for i in range(m): acc += cut[i] * (nz[i] - acc); out[i] = acc
    return out * np.sin(np.pi * t / t[-1]) ** 2 * 0.5
def tic():
    t = np.arange(int(0.03 * SR)) / SR
    return (np.sin(2 * np.pi * 2400 * t) * 0.5 + rng.standard_normal(len(t)) * 0.2) * np.exp(-t * 260) * 0.25
def sello():
    t = np.arange(int(0.35 * SR)) / SR
    th = np.sin(2 * np.pi * (140 * np.exp(-t * 20) + 60) * t) * np.exp(-t * 18)
    nz = rng.standard_normal(len(t)) * np.exp(-t * 45)
    return (th * 0.6 + nz * 0.35) * 0.7
def choque():
    t = np.arange(int(0.9 * SR)) / SR
    nz = rng.standard_normal(len(t)); crack = np.sign(nz) * (np.abs(nz) > 2.2)
    return (nz * np.exp(-t * 9) * 0.35 + crack * np.exp(-t * 6) * 0.25 + np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 14) * 0.08)
SFX = {"golpe": golpe(), "whoosh": whoosh(), "tic": tic(), "sello": sello(), "choque": choque()}
GAIN = {"golpe": 0.75, "whoosh": 0.45, "tic": 0.35, "sello": 0.6, "choque": 0.45}
for kind, t0 in json.load(open(os.path.join(HERE, "build", "eventos.json"))):
    s = SFX[kind] * GAIN[kind]; i = int(max(0, t0) * SR); j = min(n, i + len(s))
    mix[i:j] += s[:j - i, None]
peak = np.max(np.abs(mix)); mix *= min(1.0, 0.95 / peak)
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print("peak", peak)
