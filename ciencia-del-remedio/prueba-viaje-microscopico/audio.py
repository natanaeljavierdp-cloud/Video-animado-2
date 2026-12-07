"""Música y efectos generados con numpy (sin voz). Salida: audio.wav 48 kHz estéreo, 10.000 s."""
import numpy as np, wave, sys
SR = 48000; DUR = 10.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)

def add(sig, start, gain=1.0, pan=0.0):
    i0 = int(start * SR)
    if i0 >= N: return
    sig = sig[: N - i0]
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    L[i0:i0 + len(sig)] += sig * gain * l * 1.414
    R[i0:i0 + len(sig)] += sig * gain * r * 1.414

def onepole(x, cutoff):
    """Lowpass de un polo; cutoff puede ser array (Hz)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, float), x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y

def midi(m): return 440 * 2 ** ((m - 69) / 12)

# ---------- MÚSICA: pad documental + arpegio suave ----------
music = np.zeros(N)
chords = [(0.0, 2.6, [57, 60, 64, 69]),      # Am
          (2.6, 5.5, [53, 57, 60, 65]),      # F
          (5.5, 8.0, [48, 55, 60, 64]),      # C
          (8.0, 10.0, [55, 59, 62, 67])]     # G -> resuelve
for (a, b, notes) in chords:
    i0, i1 = int(a * SR), int(min(b + 0.6, DUR) * SR)
    tt = np.arange(i1 - i0) / SR
    env = np.minimum(1, tt / 0.5) * np.clip((b + 0.6 - a - tt) / 0.6, 0, 1)
    seg = np.zeros(len(tt))
    for k, m in enumerate(notes):
        f = midi(m)
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            seg += np.sin(2 * np.pi * ff * tt + k) * 0.5 + 0.12 * np.sin(4 * np.pi * ff * tt)
    music[i0:i1] += seg * env * 0.06
# arpegio pluck (corcheas, 104 bpm)
step = 60 / 104 / 2
arp = {0: [69, 72, 76, 72], 1: [65, 69, 72, 69], 2: [67, 72, 76, 79], 3: [67, 71, 74, 79]}
k = 0; tm = 0.0
while tm < DUR - 0.1:
    ci = 0 if tm < 2.6 else 1 if tm < 5.5 else 2 if tm < 8.0 else 3
    f = midi(arp[ci][k % 4])
    ln = int(0.5 * SR); tt = np.arange(ln) / SR
    s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 9)
    add(s * 0.035, tm, pan=0.35 * np.sin(k))
    k += 1; tm += step
music = music  # pad centrado
add(onepole(music, 2500), 0, 1.0)
# pulso bajo muy suave
for b in np.arange(0, DUR, 60 / 104):
    ln = int(0.25 * SR); tt = np.arange(ln) / SR
    add(np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 18) * 0.05, b)

# ---------- EFECTOS ----------
def whoosh(dur, f0, f1, gain, start, pan=0.0):
    n = int(dur * SR); tt = np.arange(n) / SR; u = tt / dur
    noise = rng.standard_normal(n)
    cut = f0 * (f1 / f0) ** u
    lp = onepole(noise, cut); hp = lp - onepole(lp, cut * 0.25)
    env = np.sin(np.pi * u) ** 1.5
    add(hp * env * gain, start, pan=pan)

whoosh(0.95, 300, 5000, 0.55, 0.95)          # zoom hacia la miel
whoosh(0.6, 400, 3500, 0.35, 3.3, -0.2)      # viaje a la garganta
whoosh(0.35, 800, 9000, 0.45, 5.32)          # destello -> modo claro
whoosh(0.4, 600, 4000, 0.28, 7.95, 0.3)      # salida tarjeta
# shimmer del destello
n = int(0.5 * SR); tt = np.arange(n) / SR
sh = sum(np.sin(2 * np.pi * f * tt) for f in (2093, 2637, 3136, 4186)) * np.exp(-tt * 6) * np.minimum(1, tt / 0.02)
add(sh * 0.035, 5.5)

# burbujeo microscópico
for _ in range(46):
    st = rng.uniform(1.6, 5.4)
    n = int(0.06 * SR); tt = np.arange(n) / SR
    f0 = rng.uniform(300, 700)
    f = f0 * (1 + 3 * tt / 0.06)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-tt * 55) * np.minimum(1, tt / 0.003)
    add(s * rng.uniform(0.05, 0.11), st, pan=rng.uniform(-0.8, 0.8))

def tick(start, gain=0.12, f=2400):
    n = int(0.03 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 300) + rng.standard_normal(n) * np.exp(-tt * 600) * 0.4
    add(s * gain, start, pan=-0.4)

# tic del medidor (temblor 0–5.5 s)
for tk in np.arange(0.25, 5.4, 0.46):
    tick(tk, 0.07)
for tk in np.arange(6.4, 7.45, 0.07):       # contador
    tick(tk, 0.035, 3200)
tick(7.0, 0.12, 1800)                        # advertencia
for tk in np.arange(8.40, 8.62, 0.035):      # aguja se dispara
    tick(tk, 0.11, 2600)

# pop de la tarjeta
n = int(0.18 * SR); tt = np.arange(n) / SR
f = 900 * np.exp(-tt * 25) + 180
pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 28)
add(pop * 0.45, 6.18)

# golpe grave del veredicto
n = int(1.6 * SR); tt = np.arange(n) / SR
f = 38 + 50 * np.exp(-tt * 9)
boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.6) * np.minimum(1, tt / 0.004)
boom += onepole(rng.standard_normal(n), 300) * np.exp(-tt * 14) * 1.2
add(np.tanh(boom * 1.5) * 0.75, 8.58)
# pequeño "duck" de la música en el golpe no es necesario: música ya baja

mix = np.stack([L, R], 1)
mix /= np.max(np.abs(mix)) / 0.89          # pico ~ -1 dBFS
fade = np.minimum(1, (N - np.arange(N)) / (0.25 * SR))[:, None]
mix *= fade
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'audio.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('ok', N / SR)
