"""Mezcla: voz (solo volumen) + música sintetizada (libre de derechos) + SFX sintetizados."""
import numpy as np, pyloudnorm as pyln, json, sys
from scipy import signal

W = sys.argv[1]
SR = 44100
MAIN = 62.0          # duración del tramo animado
TOTAL = MAIN + 4.5   # + cierre
N = int(TOTAL * SR)
rng = np.random.default_rng(7)
meter = pyln.Meter(SR)

def db(x): return 10 ** (x / 20)

# ---------------- VOZ: solo ganancia ----------------
v = np.fromfile(f"{W}/voz.f32", np.float32).astype(np.float64)
from scipy.ndimage import minimum_filter1d
def peak_ride(x, ceil):
    """envolvente de volumen suave solo donde un pico supera el techo (sin colorear el timbre).
    mínimo con ventana 2W y media móvil W -> la ganancia nunca supera la necesaria."""
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x), 1e-9))
    Wn = int(0.03 * SR)
    g = minimum_filter1d(need, size=2 * Wn + 1)
    g = np.convolve(g, np.ones(Wn) / Wn, mode="same")
    return np.minimum(g, need), need
v0 = v.copy(); gain_db = -14.0 - meter.integrated_loudness(v0)
for it in range(4):
    vv = v0 * db(gain_db)
    gs, need = peak_ride(vv, db(-1.5))
    vv = vv * gs
    over = np.abs(vv).max() / db(-1.5)
    if over > 1: vv /= over
    L = meter.integrated_loudness(vv); gain_db += (-14.0 - L)
v = vv
print("voz LUFS:", round(meter.integrated_loudness(v), 2), "pico dBFS:", round(20*np.log10(np.abs(v).max()), 2),
      "max reduccion dB:", round(-20*np.log10(gs.min()), 2), "ganancia dB:", round(gain_db, 2))
voice = np.zeros(N); voice[:len(v)] = v
vpk = np.abs(v).max()

# ---------------- MÚSICA (Re menor, épica/misteriosa) ----------------
t = np.arange(N) / SR
def note(m): return 440 * 2 ** ((m - 69) / 12)
def pad_tone(f, dur, amp=1.0, harm=10, att=1.2, relt=1.5):
    n = int(dur * SR); tt = np.arange(n) / SR
    out = np.zeros(n)
    for det in (-0.12, 0.0, 0.13):
        ff = f * 2 ** (det / 12 / 4)
        ph = rng.uniform(0, 6.28)
        for h in range(1, harm + 1):
            out += np.sin(2 * np.pi * ff * h * tt + ph * h) / h * np.exp(-h * 0.28)
    env = np.minimum(1, tt / att) * np.minimum(1, (dur - tt) / relt).clip(0)
    return out * env * amp
music = np.zeros(N)
prog = [(50, [62, 65, 69]), (46, [62, 65, 70]), (41, [60, 65, 69]), (48, [60, 64, 67]),
        (50, [62, 65, 69]), (43, [62, 67, 70]), (46, [62, 65, 70]), (45, [61, 64, 69])]
CH = 4.0
k = 0; st = 0.0
while st < MAIN + 2.5:
    root, ch = prog[k % len(prog)]
    s = int(st * SR); d = CH + 1.6
    for m in ch:
        x = pad_tone(note(m), d, 0.16); e = min(N, s + len(x)); music[s:e] += x[:e - s]
    x = pad_tone(note(root - 12), d, 0.30, harm=6); e = min(N, s + len(x)); music[s:e] += x[:e - s]
    k += 1; st += CH
# drone
music += 0.18 * np.sin(2 * np.pi * note(38) * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
# pulsos tipo timbal suave cada 2 s, crecen en tramos de tensión
def timp(f0=55):
    n = int(1.6 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f0 * tt * (1 + 0.15 * np.exp(-tt * 8))) * np.exp(-tt * 3.2)
            + 0.3 * rng.standard_normal(n) * np.exp(-tt * 30))
tp = timp()
for st in np.arange(2.0, MAIN, 2.0):
    inten = 0.35 + 0.35 * (20 < st < 34 or 36 < st < 50)
    s = int(st * SR); e = min(N, s + len(tp)); music[s:e] += inten * 0.5 * tp[:e - s]
# campanitas misteriosas (arpegio lento)
bell_notes = [74, 77, 81, 79, 74, 72, 77, 76]
for i, st in enumerate(np.arange(1.0, MAIN, 1.5)):
    f = note(bell_notes[i % len(bell_notes)]); n = int(2.5 * SR); tt = np.arange(n) / SR
    b = (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*f*2.01*tt)) * np.exp(-tt * 2.2) * 0.07
    s = int(st * SR); e = min(N, s + n); music[s:e] += b[:e - s]
# reverb (solo música)
ir_n = int(2.8 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 2.2)
ir[0] = 0; ir /= np.sqrt((ir ** 2).sum())
wet = signal.fftconvolve(music, ir)[:N]
music = 0.6 * music + 0.55 * wet
music = signal.sosfilt(signal.butter(2, 6000, "lowpass", fs=SR, output="sos"), music)
# fundidos: entrada 1.5 s, salida terminando 2 s dentro del cierre
fade = np.ones(N)
fi = int(1.5 * SR); fade[:fi] = np.linspace(0, 1, fi)
fo_s, fo_e = int((MAIN - 1.0) * SR), int((MAIN + 2.0) * SR)
fade[fo_s:fo_e] = np.linspace(1, 0, fo_e - fo_s); fade[fo_e:] = 0
# medir sonoridad en tramo principal y fijar a voz -9 dB = -23 LUFS
Lm = meter.integrated_loudness(music[:int(MAIN * SR)])
music *= db(-24.0 - Lm)
music *= fade
# ducking: -3 dB extra mientras habla la narradora (envolvente de la voz)
env = np.abs(voice)
env = signal.sosfiltfilt(signal.butter(1, 4, "lowpass", fs=SR, output="sos"), env)
speaking = (env > db(-40)).astype(float)
# suavizar (ataque 60 ms / relajación 350 ms aprox)
sm = signal.sosfiltfilt(signal.butter(1, 1.2, "lowpass", fs=SR, output="sos"), speaking).clip(0, 1)
music *= db(-3.0 * sm)

# ---------------- SFX ----------------
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f): return signal.sosfilt(signal.butter(2, f, "lowpass", fs=SR, output="sos"), x)
def hp(x, f): return signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), x)
def nz(d): return rng.standard_normal(int(d * SR))
def envlin(n, a, r):
    e = np.ones(n); A = max(1, int(a * SR)); R = max(1, int(r * SR))
    e[:A] = np.linspace(0, 1, A); e[-R:] *= np.linspace(1, 0, R); return e
def whoosh(d=0.7):
    x = nz(d); n = len(x); out = np.zeros(n); seg = 512
    fc = np.geomspace(300, 3000, n // seg + 1)
    for i in range(0, n, seg):
        sos = signal.butter(2, [fc[i // seg] * 0.6, fc[i // seg] * 1.4], "bandpass", fs=SR, output="sos")
        out[i:i + seg] = signal.sosfilt(sos, x[i:i + seg])
    return out * np.sin(np.linspace(0, np.pi, n)) ** 1.5
def page():
    x = hp(nz(0.55), 1500); n = len(x); tt = np.arange(n) / SR
    e = np.exp(-((tt - 0.18) / 0.09) ** 2) + 0.5 * np.exp(-((tt - 0.36) / 0.05) ** 2)
    return x * e * (1 + 0.5 * rng.standard_normal(n).cumsum() / np.sqrt(n))
def boom():
    n = int(2.2 * SR); tt = np.arange(n) / SR
    f = 48 + 40 * np.exp(-tt * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.8)
    x += 0.25 * lp(nz(2.2), 200) * np.exp(-tt * 6)
    return x * envlin(n, 0.004, 0.3)
def rustle(d=1.2):
    x = bp(nz(d), 2000, 7000); n = len(x)
    am = np.abs(lp(rng.standard_normal(n), 18)); am /= am.max()
    return x * am * np.sin(np.linspace(0, np.pi, n))
def wind(d):
    x = lp(nz(d), 700); n = len(x)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * np.arange(n) / SR + 1)
    return x * am * envlin(n, 1.0, 1.0)
def thud():
    n = int(0.6 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 14) + 0.5 * bp(nz(0.6), 400, 1800) * np.exp(-tt * 25)
    return x
def wings(d=1.6):
    n = int(d * SR); tt = np.arange(n) / SR; x = bp(nz(d), 500, 3500)
    flap = (0.5 + 0.5 * np.sin(2 * np.pi * 9 * tt)) ** 3
    return x * flap * np.sin(np.linspace(0, np.pi, n))
def pop():
    n = int(0.25 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * (600 + 900 * tt) * tt) * np.exp(-tt * 18)

sfx = np.zeros(N)
def place(x, at, rel_db=-12.0):
    """coloca el efecto con pico = pico de la voz + rel_db (−12 dB por defecto)."""
    x = x / np.abs(x).max() * vpk * db(rel_db)
    s = int(at * SR); e = min(N, s + len(x)); sfx[s:e] += x[:e - s]

TL = json.load(open(f"{W}/timeline.json"))
for kind, at in TL["sfx"]:
    {"whoosh": lambda a: place(whoosh(), a - 0.35, -14),
     "page": lambda a: place(page(), a - 0.15, -14),
     "boom": lambda a: place(boom(), a, -12),
     "rustle": lambda a: place(rustle(), a, -16),
     "wind": lambda a: place(wind(4.5), a, -18),
     "thud": lambda a: place(thud(), a, -14),
     "wings": lambda a: place(wings(), a, -15),
     "pop": lambda a: place(pop(), a, -18)}[kind](at)
# limitar efectos para que ningún pico supere voz -12 dB
pk = np.abs(sfx).max()
if pk > vpk * db(-12): sfx *= vpk * db(-12) / pk

bed = music + sfx
# techo del mix: si voz+fondo pasa de -1 dBFS, se baja SOLO el fondo en ese instante
ceil = db(-1.0)
gb = np.clip((ceil - np.abs(voice)) / np.maximum(np.abs(bed), 1e-9), 0, 1)
gb = minimum_filter1d(gb, size=int(0.02 * SR))
gb = np.minimum(gb, signal.sosfiltfilt(signal.butter(1, 8, "lowpass", fs=SR, output="sos"), gb))
gb = minimum_filter1d(gb, size=int(0.01 * SR))
music *= gb; sfx *= gb
mix = voice + music + sfx
Lmd = meter.integrated_loudness(music[:int(MAIN*SR)])
print("música LUFS (tras ducking):", round(Lmd, 2), "-> diferencia con voz:", round(-14 - Lmd, 1), "dB")
print("pico música dB rel voz:", round(20*np.log10(np.abs(music).max()/vpk), 1),
      "pico sfx rel voz:", round(20*np.log10(np.abs(sfx).max()/vpk), 1))
sp = sm[:int(MAIN*SR)] > 0.5
def rms_db(x): return 10*np.log10(np.mean(x**2)+1e-12)
print("durante voz: voz %.1f dB, música %.1f dB (dif %.1f)" % (rms_db(voice[:int(MAIN*SR)][sp]), rms_db(music[:int(MAIN*SR)][sp]),
      rms_db(voice[:int(MAIN*SR)][sp]) - rms_db(music[:int(MAIN*SR)][sp])))
print("mix LUFS:", round(meter.integrated_loudness(mix), 2), "pico:", round(20*np.log10(np.abs(mix).max()), 2))
mx = np.abs(mix).max()
print("pico final dBFS:", round(20*np.log10(mx), 2))
st = np.stack([mix, mix], 1).astype(np.float32)
st.tofile(f"{W}/mix.f32")
np.stack([music + sfx] * 2, 1).astype(np.float32).tofile(f"{W}/bed.f32")
