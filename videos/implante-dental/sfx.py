"""Genera los efectos de sonido (sintetizados) en una sola pista: audio/sfx.wav"""
import numpy as np, wave, json, sys

SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 39.0
rng = np.random.default_rng(7)
out = np.zeros((int(SR * DUR), 2))


def bandnoise(n, lo, hi):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def add(t0, sig, pan=0.0):
    i = int(t0 * SR)
    sig = sig[: max(0, len(out) - i)]
    if sig.ndim == 1:
        l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
        sig = np.stack([sig * l, sig * r], 1)
    out[i:i + len(sig)] += sig


def whoosh(d=0.9):
    n = int(d * SR)
    t = np.arange(n) / SR
    # barrido de filtro: suma de bandas con envolventes desplazadas
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    lowb = bandnoise(n, 150, 900)
    hib = bandnoise(n, 900, 5000)
    mix = np.clip(t / d, 0, 1)
    y = (lowb * (1 - mix) + hib * mix * 0.7) * env
    l = y * (1 - 0.6 * mix)
    r = y * (0.4 + 0.6 * mix)
    return np.stack([l, r], 1) * 0.9


def hum(d=2.2, f0=110):
    n = int(d * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.4)
    sweep = f0 * (1 + 0.5 * t / d)
    ph = 2 * np.pi * np.cumsum(sweep) / SR
    y = 0.6 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.12 * np.sin(3.01 * ph)
    y *= 0.75 + 0.25 * np.sin(2 * np.pi * 8 * t)  # modulación de escáner
    y += 0.15 * bandnoise(n, 2000, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t))
    return y * env * 0.7


def beep(f=1800, d=0.07):
    n = int(d * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 40) * 0.5


def click():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, a, dec in [(2350, 1, 28), (3710, .6, 35), (5230, .4, 45), (1180, .5, 22), (7900, .25, 60)]:
        y += a * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
    y += bandnoise(n, 3000, 12000) * np.exp(-t * 180) * 1.2  # transitorio
    return y / np.abs(y).max() * 0.9


def tick():
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 120) + bandnoise(n, 4000, 9000) * np.exp(-t * 300) * .3) * 0.35


def riser(d=1.2):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 200 * (6 ** (t / d))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) ** 2 * 0.25 + bandnoise(n, 3000, 9000) * (t / d) ** 3 * 0.2
    return y


ev = json.load(open('build/sfx_events.json'))
for e in ev:
    k, t0 = e['k'], e['t']
    if k == 'whoosh': add(t0 - 0.45, whoosh())
    elif k == 'hum': add(t0, hum(e.get('d', 2.2)))
    elif k == 'beep': add(t0, beep(e.get('f', 1800)), e.get('pan', 0))
    elif k == 'click':
        add(t0, click()); add(t0 + 0.11, click() * 0.55, 0.2)
    elif k == 'tick': add(t0, tick(), e.get('pan', 0))
    elif k == 'riser': add(t0 - 1.2, riser())

out /= max(1e-9, np.abs(out).max())
out *= 0.89
pcm = (out * 32767).astype(np.int16)
with wave.open('audio/sfx.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('sfx ok', len(ev))
