# Música electrónica suave (sintetizada, sin derechos) + efectos para la prueba de estilo.
import numpy as np, wave
SR = 48000
rng = np.random.default_rng(7)
def note(n): return 440.0 * 2 ** ((n - 69) / 12)
def fftconv(x, h):
    n = len(x) + len(h) - 1; N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[:n]
def lowpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))
def highpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / np.sqrt(1 + (f / fc) ** 4)), len(x))

def music(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    bpm = 96; beat = 60 / bpm; bar = 4 * beat
    chords = [[50, 57, 60, 64, 69], [46, 53, 57, 62, 65], [53, 60, 64, 67, 72], [48, 55, 59, 64, 67]]  # Dm9 Bbmaj7 Fmaj7 Cmaj7
    nb = int(np.ceil(dur / bar))
    for b in range(nb):
        ch = chords[b % 4]; s = int(b * bar * SR); e = min(n, int((b + 1) * bar * SR) + int(0.6 * SR))
        if s >= n: break
        tt = np.arange(e - s) / SR
        env = np.minimum(1, tt / 0.8) * np.minimum(1, np.maximum(0, (bar + 0.6 - tt) / 0.9))
        for i, m in enumerate(ch[1:]):
            for det, side in ((-0.12, 0), (0.12, 1)):
                f = note(m) * 2 ** (det / 12 / 8)
                w = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) + 0.12 * np.sin(6 * np.pi * f * tt)) * env * 0.035
                (L if side == 0 else R)[s:e] += w
        # bajo
        fb = note(ch[0] - 12)
        for k in range(8):
            ks = s + int(k * beat / 2 * SR); ke = min(n, ks + int(0.42 * SR))
            if ks >= n: break
            tk = np.arange(ke - ks) / SR
            bv = np.sin(2 * np.pi * fb * tk) * np.exp(-tk * 5) * np.minimum(1, tk / 0.01) * 0.16
            L[ks:ke] += bv; R[ks:ke] += bv
        # arpegio pluck
        arp = ch[1:] + ch[2:4][::-1]
        for k in range(8):
            ks = s + int((k + 0.5) * beat / 2 * SR); ke = min(n, ks + int(0.6 * SR))
            if ks >= n: break
            tk = np.arange(ke - ks) / SR
            f = note(arp[k % len(arp)] + 12)
            pv = (np.sin(2 * np.pi * f * tk) + 0.2 * np.sin(4 * np.pi * f * tk)) * np.exp(-tk * 7) * 0.045
            pan = 0.5 + 0.35 * np.sin(k)
            L[ks:ke] += pv * (1 - pan); R[ks:ke] += pv * pan
        # hi-hat suave y kick suave
        for k in range(8):
            ks = s + int((k + 0.5) * beat / 2 * SR) if False else s + int(k * beat / 2 * SR)
            ke = min(n, ks + int(0.05 * SR))
            if ks >= n: break
            if k % 2 == 1:
                hh = highpass(rng.standard_normal(ke - ks), 7000) * np.exp(-np.arange(ke - ks) / SR * 70) * 0.03
                L[ks:ke] += hh * 0.8; R[ks:ke] += hh
            if k % 4 == 0:
                ke2 = min(n, ks + int(0.3 * SR)); tk = np.arange(ke2 - ks) / SR
                kk = np.sin(2 * np.pi * (45 + 60 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9) * 0.18
                L[ks:ke2] += kk; R[ks:ke2] += kk
    # reverb
    ir_n = int(2.2 * SR); tir = np.arange(ir_n) / SR
    for ch_ in (0, 1):
        ir = rng.standard_normal(ir_n) * np.exp(-tir * 3.2); ir = lowpass(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
        x = L if ch_ == 0 else R
        wet = fftconv(x, ir)[:n] * 0.35
        if ch_ == 0: L = x + wet
        else: R = x + wet
    return np.stack([L, R], 1)

def whoosh(dur=0.7, peak=0.5):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.standard_normal(n)
    env = np.where(tt < peak, (tt / peak) ** 2, np.exp(-(tt - peak) * 9))
    # barrido de filtro por bloques
    out = np.zeros(n); blk = 2048
    for i in range(0, n, blk):
        seg = x[i:i + blk]; c = (i + blk / 2) / SR
        fc = 300 + 4000 * (min(c, peak) / peak) ** 2 if c < peak else 4300 * np.exp(-(c - peak) * 4) + 300
        out[i:i + blk] = lowpass(seg, fc)
    out *= env; out /= np.abs(out).max() + 1e-9
    return np.stack([out * 0.9, out], 1) * 0.35
def click(amp=0.25):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 120) + 0.4 * highpass(rng.standard_normal(n), 3000) * np.exp(-tt * 200)
    x /= np.abs(x).max(); return np.stack([x, x], 1) * amp
def tick(amp=0.12):
    n = int(0.025 * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * 4200 * tt) * np.exp(-tt * 300)
    return np.stack([x, x], 1) * amp
def key(amp=0.06):
    n = int(0.03 * SR); tt = np.arange(n) / SR
    x = highpass(rng.standard_normal(n), 2500) * np.exp(-tt * 250)
    x /= np.abs(x).max(); return np.stack([x, x], 1) * amp
def boom():
    n = int(1.8 * SR); tt = np.arange(n) / SR
    f = 32 + 70 * np.exp(-tt * 7)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 2.2)
    x += 0.5 * lowpass(rng.standard_normal(n), 600) * np.exp(-tt * 14)
    x /= np.abs(x).max(); return np.stack([x, x], 1) * 0.8

def add(buf, s, t0):
    i = int(t0 * SR); j = min(len(buf), i + len(s)); buf[i:j] += s[:j - i]

def write(path, x):
    x = np.clip(x, -1, 1); d = (x * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())

if __name__ == "__main__":
    import json
    m = music(40.0); m /= np.abs(m).max(); m *= 0.8
    write("musica_dinero_sin_filtro.wav", m)   # pista reutilizable
    D = 10.0; n = int(D * SR)
    mus = m[:n].copy() * 0.42
    fade = np.ones(n); fo = int(1.2 * SR); fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
    fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
    # pequeño "duck" en el impacto
    tt = np.arange(n) / SR
    duck = 1 - 0.5 * np.exp(-((tt - 6.9) / 0.35) ** 2)
    mus *= (fade * duck)[:, None]
    fx = np.zeros((n, 2))
    ev = json.load(open("eventos.json"))
    for t in ev["whoosh"]: add(fx, whoosh(), t - 0.5)
    for t in ev["click"]: add(fx, click(), t)
    for t in ev["tick"]: add(fx, tick(), t)
    for t in ev["key"]: add(fx, key(), t)
    for t in ev["boom"]: add(fx, boom(), t)
    mix = mus + fx
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    write("audio_prueba.wav", mix)
    print("ok")
