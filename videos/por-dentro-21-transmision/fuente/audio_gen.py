# Musica y efectos sintetizados (libres de derechos: generados aqui)
import numpy as np, sys, os
from scipy.signal import butter, sosfilt
import wave

SR = 48000
DUR = 65.5
N = int(SR * DUR)
rng = np.random.default_rng(21)

def write_wav(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = np.stack([x, x], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def lp(x, fc, order=2): return sosfilt(butter(order, fc / (SR / 2), 'low', output='sos'), x, axis=0)
def hp(x, fc, order=2): return sosfilt(butter(order, fc / (SR / 2), 'high', output='sos'), x, axis=0)
def bp(x, f1, f2, order=2): return sosfilt(butter(order, [f1 / (SR / 2), f2 / (SR / 2)], 'band', output='sos'), x, axis=0)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

# ------------------------------------------------------------------ musica
def music():
    bpm = 112.0; beat = 60 / bpm; bar = 4 * beat
    L = np.zeros(N); R = np.zeros(N)
    t = np.arange(N) / SR
    prog = [(57, [57, 60, 64, 69]), (53, [53, 57, 60, 65]), (48, [55, 60, 64, 67]), (55, [55, 59, 62, 67])]  # Am F C G
    nbars = int(DUR / bar) + 1
    def env_adsr(n, a, r):
        e = np.ones(n); na = int(a * SR); nr = int(r * SR)
        e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e
    # pad
    pad = np.zeros(N)
    for b in range(nbars):
        root, notes = prog[b % 4]
        s0 = int(b * bar * SR); s1 = min(int((b + 1) * bar * SR) + int(0.3 * SR), N)
        n = s1 - s0
        if n <= 0: continue
        tt = np.arange(n) / SR
        sig = np.zeros(n)
        for m in notes:
            f = mtof(m)
            for det in (-0.12, 0.12):
                ph = 2 * np.pi * f * (1 + det / 100) * tt + rng.random() * 6
                sig += (2 * ((f * (1 + det / 100) * tt + rng.random()) % 1) - 1) * 0.5 + np.sin(ph) * 0.5
        sig *= env_adsr(n, 0.35, 0.35) / (len(notes) * 2)
        pad[s0:s1] += sig
    pad = lp(pad, 1400, 2) * 0.55
    # bajo
    bass = np.zeros(N)
    for b in range(nbars):
        root, _ = prog[b % 4]
        for e in range(8):
            s0 = int((b * bar + e * beat / 2) * SR); n = int(beat / 2 * SR * 0.9)
            if s0 + n > N: continue
            tt = np.arange(n) / SR; f = mtof(root - 24 + (12 if e % 4 == 3 else 0))
            sig = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)
            sig *= np.exp(-tt * 5) * np.minimum(1, tt * 200)
            bass[s0:s0 + n] += sig * 0.35
    bass = lp(bass, 600)
    # arpegio pluck con eco
    arp = np.zeros(N)
    pat = [0, 1, 2, 3, 2, 1, 2, 3]
    for b in range(1, nbars):
        _, notes = prog[b % 4]
        for e in range(16):
            s0 = int((b * bar + e * beat / 4) * SR); n = int(0.28 * SR)
            if s0 + n > N: continue
            m = notes[pat[e % 8]] + 12
            tt = np.arange(n) / SR; f = mtof(m)
            tri = 2 * np.abs(2 * ((f * tt) % 1) - 1) - 1
            sig = (0.7 * tri + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 14) * np.minimum(1, tt * 400)
            arp[s0:s0 + n] += sig * (0.16 if e % 4 == 0 else 0.11)
    d = int(beat * 0.75 * SR)
    arpL = arp.copy(); arpR = arp.copy()
    arpL[d:] += 0.35 * arp[:-d]; arpR[2 * d:] += 0.25 * arp[:-2 * d]
    # bateria
    kick = np.zeros(N); hat = np.zeros(N); clap = np.zeros(N)
    for b in range(2, nbars):
        for e in range(4):
            s0 = int((b * bar + e * beat) * SR); n = int(0.35 * SR)
            if s0 + n > N: continue
            tt = np.arange(n) / SR
            f = 45 + 85 * np.exp(-tt * 28)
            kick[s0:s0 + n] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.6
            if e in (1, 3):
                nn = int(0.2 * SR); tt2 = np.arange(nn) / SR
                clap[s0:s0 + nn] += rng.standard_normal(nn) * np.exp(-tt2 * 22) * 0.22
            s1 = int((b * bar + e * beat + beat / 2) * SR); nh = int(0.06 * SR)
            if s1 + nh < N:
                hat[s1:s1 + nh] += rng.standard_normal(nh) * np.exp(-np.arange(nh) / SR * 70) * 0.12
    clap = bp(clap, 900, 4000); hat = hp(hat, 7000)
    # bombeo ritmico suave sobre pad
    pump = 1 - 0.35 * np.exp(-((t % beat) / 0.12))
    mono_pad = pad * pump
    L = mono_pad * 0.9 + bass + arpL + kick + clap * 0.9 + hat * 1.1
    R = mono_pad * 0.9 + bass + arpR + kick + clap * 1.0 + hat * 0.9
    x = np.stack([L, R], 1)
    # intro suave y final
    fade = np.ones(N); fi = int(1.0 * SR); fade[:fi] = np.linspace(0.3, 1, fi)
    fo0 = int(64.3 * SR); fade[fo0:] = np.linspace(1, 0, N - fo0)
    x *= fade[:, None]
    return x / np.max(np.abs(x)) * 0.8

# ------------------------------------------------------------------ efectos
def place(buf, sig, t0, gain=1.0):
    s0 = int(t0 * SR)
    if s0 >= N: return
    n = min(len(sig), N - s0)
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    buf[s0:s0 + n] += sig[:n] * gain

def whoosh(dur=0.9, up=True):
    n = int(dur * SR); tt = np.arange(n) / SR
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    # filtro barrido por bloques
    blk = 512
    for i in range(0, n, blk):
        u = i / n
        fc = 300 + 3200 * np.sin(np.pi * u) ** 1.5
        seg = noise[max(0, i - 2048):i + blk]
        y = bp(seg, fc * 0.6, min(fc * 1.6, 20000))
        out[i:i + blk] = y[-len(noise[i:i + blk]):]
    env = np.sin(np.pi * tt / dur) ** 2
    s = out * env
    pan = np.linspace(-0.6, 0.6, n) if up else np.linspace(0.6, -0.6, n)
    return np.stack([s * (1 - pan) / 1.5, s * (1 + pan) / 1.5], 1)

def click(f=2200):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) * 0.6 + rng.standard_normal(n) * 0.4) * np.exp(-tt * 120)
    m = np.sin(2 * np.pi * 180 * tt) * np.exp(-tt * 60) * 0.6
    return hp(s, 800) + m

def pop():
    n = int(0.25 * SR); tt = np.arange(n) / SR
    f = 160 + 700 * np.exp(-tt * 30)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 16)
    s[:200] += rng.standard_normal(200) * np.linspace(1, 0, 200) * 0.5
    return s

def engine(t0, t1, rpm_fn, gain=1.0):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR + t0
    f = np.array([rpm_fn(x) for x in tt[::480]])
    f = np.interp(np.arange(n), np.arange(0, n, 480)[:len(f)], f)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.zeros(n)
    for h, a in ((1, 1.0), (2, 0.6), (3, 0.35), (4, 0.25), (6, 0.12)):
        s += a * np.sin(h * ph + h * 0.7)
    # pulsos de combustion
    s *= 0.65 + 0.35 * np.sin(ph * 0.5) ** 2
    rumble = lp(rng.standard_normal(n), 180) * 0.8
    s = lp(s + rumble, 900)
    env = np.minimum(1, (tt - t0) / 0.4) * np.minimum(1, (t1 - tt) / 0.5)
    return s * env * gain

def whir(t0, t1, spd_fn, gain=1.0):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR + t0
    sp = np.array([spd_fn(x) for x in tt[::480]])
    sp = np.interp(np.arange(n), np.arange(0, n, 480)[:len(sp)], sp)
    f = 120 + 520 * sp
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = 0.6 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph)
    tick = (np.sin(ph * 0.25) > 0.97).astype(float) * 0.4
    s = s + lp(tick, 3000)
    s *= np.clip(sp / 0.3, 0, 1) ** 0.7
    env = np.minimum(1, (tt - t0) / 0.5) * np.minimum(1, (t1 - tt) / 0.6)
    return bp(s, 90, 2500) * env * gain

def sfx():
    buf = np.zeros((N, 2))
    # motor en ralenti (gancho) con vibracion
    place(buf, engine(0.0, 9.4, lambda x: 26 + 1.5 * np.sin(x * 3), 1.0), 0.0, 0.9)
    # convertidor: ralenti y acelerada
    def rpm2(x):
        if x < 22.4: return 24
        k = min(1, (x - 22.4) / 1.8) * (1 - min(1, max(0, (x - 26.0) / 1.2)))
        return 24 + 30 * k
    place(buf, engine(12.6, 27.0, rpm2, 0.55), 12.6, 1.0)
    # giro de engranajes
    def sp(x):
        if x < 32.4: return 0
        if x < 37.9: return 0.3
        if x < 48.2: return 0.3 + (0.05 if 44.4 < x else 0)
        return max(0, 0.3 * (1 - (x - 48.2) / 1.3))
    place(buf, whir(32.3, 49.6, sp, 0.55), 32.3)
    # discos girando (embrague) 48-56
    place(buf, whir(48.0, 56.4, lambda x: 0.22, 0.35), 48.0)
    # whooshes
    for t0, up in ((6.2, True), (8.85, True), (12.1, False), (26.85, True), (47.85, False), (58.1, True)):
        place(buf, whoosh(1.0, up), t0, 0.9)
    # clics
    for t0 in (2.95, 39.3, 40.25, 41.85, 42.8, 45.0, 56.05):
        place(buf, click(2400 if t0 != 56.05 else 1500), t0, 0.9)
    # pops (rearmado)
    for i, t0 in enumerate((62.45, 62.7, 62.95, 63.25)):
        place(buf, pop(), t0, 0.8 - 0.1 * i)
    # aparicion del ? (pop chiquito)
    place(buf, pop(), 0.4, 0.5)
    fade = np.ones(N); fo0 = int(64.5 * SR); fade[fo0:] = np.linspace(1, 0, N - fo0)
    buf *= fade[:, None]
    return buf / np.max(np.abs(buf)) * 0.8

if __name__ == '__main__':
    out = sys.argv[1]
    write_wav(os.path.join(out, 'music.wav'), music())
    write_wav(os.path.join(out, 'sfx.wav'), sfx())
    print('ok')
