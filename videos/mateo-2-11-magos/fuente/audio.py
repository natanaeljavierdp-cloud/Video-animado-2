import numpy as np, subprocess, json, wave
D = '/tmp/claude-0/s/690521762323/scratchpad'
SR = 48000
DUR = 72.0
N = int(SR * DUR)
rng = np.random.RandomState(1)

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32) / 32768

def tt(d): return np.arange(int(SR * d)) / SR

def fftconv(x, ir):
    n = len(x) + len(ir)
    nf = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)]

def reverb(x, dur=2.6, wet=0.35, seed=0):
    r = np.random.RandomState(seed)
    t = tt(dur)
    outs = []
    for ch in range(2):
        ir = r.normal(0, 1, len(t)) * np.exp(-t * 3.2 / dur * 2.2)
        ir[:int(0.012 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        outs.append(fftconv(x, ir))
    w = np.stack(outs, 1)
    return np.stack([x, x], 1) * (1 - wet) + w * wet

def onepole(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    # vectorized-ish via scipy-less loop in chunks: use lfilter equivalent with cumulative trick
    y = np.empty_like(x); acc = 0.0
    b = 1 - a
    for i in range(0, len(x), 1):
        pass
    return None

try:
    from scipy.signal import lfilter, butter
    def lp(x, fc, order=2):
        b, a = butter(order, fc / (SR / 2), 'low'); return lfilter(b, a, x)
    def hp(x, fc, order=2):
        b, a = butter(order, fc / (SR / 2), 'high'); return lfilter(b, a, x)
    def bp(x, f1, f2, order=2):
        b, a = butter(order, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)
except ImportError:
    def _fft_filter(x, lo, hi):
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
        m = np.ones_like(f)
        if lo: m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
        if hi: m *= 1 / (1 + (f / hi) ** 4)
        return np.fft.irfft(X * m, len(x))
    def lp(x, fc, order=2): return _fft_filter(x, None, fc)
    def hp(x, fc, order=2): return _fft_filter(x, fc, None)
    def bp(x, f1, f2, order=2): return _fft_filter(x, f1, f2)

def midi(m): return 440 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- music
def music():
    out = np.zeros(N)
    # chord progression (D minor, epic/antique): each 4 s
    prog = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64],
            [50, 57, 62, 65], [43, 55, 58, 62], [46, 53, 58, 65], [45, 52, 57, 61]]
    cl = 4.0
    t_all = np.arange(N) / SR
    for ci in range(int(DUR / cl) + 1):
        ch = prog[ci % len(prog)]
        t0 = ci * cl
        L = cl + 2.0
        a = int(t0 * SR); b = min(N, int((t0 + L) * SR))
        if a >= N: break
        t = np.arange(b - a) / SR
        env = np.clip(t / 1.4, 0, 1) * np.clip((L - t) / 2.0, 0, 1)
        sig = np.zeros(len(t))
        for m in ch:
            f = midi(m)
            for det in (-0.08, 0.0, 0.07):
                ff = f * 2 ** (det / 12)
                ph = rng.uniform(0, 6.28)
                # soft saw-ish (few harmonics)
                for hn, amp in ((1, 1.0), (2, 0.35), (3, 0.18), (4, 0.08)):
                    sig += amp * np.sin(2 * np.pi * ff * hn * t + ph * hn) / 3
        sig *= env * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t + ci))
        out[a:b] += sig * 0.05
        # low drone root
        out[a:b] += np.sin(2 * np.pi * midi(ch[0] - 12) * t) * env * 0.06
    # bells: arpeggio of chord tones, every 1 s, octave up
    pat = [2, 3, 1, 3, 2, 1, 3, 0]
    bell = np.zeros(N)
    step = 1.0
    for k in range(int(DUR / step)):
        t0 = k * step + 0.02
        ch = prog[int(t0 / cl) % len(prog)]
        m = ch[pat[k % len(pat)]] + 24
        if m > 88: m -= 12
        f = midi(m)
        L = 2.5
        a = int(t0 * SR); b = min(N, a + int(L * SR))
        t = np.arange(b - a) / SR
        s = np.zeros(len(t))
        for r_, amp, dec in ((1.0, 1.0, 1.6), (2.0, 0.4, 2.5), (2.76, 0.35, 3.5), (5.4, 0.15, 6), (8.93, 0.06, 9)):
            s += amp * np.sin(2 * np.pi * f * r_ * t) * np.exp(-t * dec)
        s *= np.clip(t / 0.003, 0, 1)
        vel = 0.5 + 0.5 * (k % 4 == 0)
        bell[a:b] += s * 0.035 * vel
    out += bell
    # soft taiko-like swells at scene starts
    for t0 in [7.3, 15.6, 28.62, 36.95, 41.75, 52.2, 60.8, 65.9]:
        a = int(t0 * SR); L = int(1.5 * SR); t = np.arange(min(L, N - a)) / SR
        out[a:a + len(t)] += np.sin(2 * np.pi * (60 * np.exp(-t * 2) + 40) * t) * np.exp(-t * 3.5) * 0.12
    out = lp(out, 5500)
    st = reverb(out, 3.0, 0.45, 2)
    # fade in/out
    env = np.clip(np.arange(N) / (SR * 1.5), 0, 1) * np.clip((DUR - np.arange(N) / SR) / 2.5, 0, 1)
    return st * env[:, None]

# ---------------------------------------------------------------- sfx
def sparkle(seed=0, dur=1.2, n=14):
    r = np.random.RandomState(seed); L = int(dur * SR); s = np.zeros(L)
    for i in range(n):
        t0 = r.uniform(0, dur * 0.55); f = r.uniform(2200, 5200)
        a = int(t0 * SR); t = np.arange(L - a) / SR
        s[a:] += np.sin(2 * np.pi * f * t) * np.exp(-t * r.uniform(5, 10)) * r.uniform(0.4, 1)
    return s

def thud():
    t = tt(1.4)
    f = 32 + 48 * np.exp(-t * 7)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 3.2)
    n = lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t * 18) * 0.8
    return np.tanh((s + n) * 1.6)

def page():
    t = tt(0.55)
    n = rng.normal(0, 1, len(t))
    n = bp(n, 900, 6500)
    env = np.exp(-((t - 0.16) / 0.1) ** 2) + 0.5 * np.exp(-((t - 0.34) / 0.06) ** 2)
    flut = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * t))
    return n * env * flut

def whoosh(dur=1.0):
    t = tt(dur); n = rng.normal(0, 1, len(t))
    out = np.zeros(len(t))
    segs = 20
    for i in range(segs):
        a = int(i * len(t) / segs); b = int((i + 1) * len(t) / segs)
        fc = 300 + 2500 * np.sin(np.pi * (i + 0.5) / segs) ** 2
        seg = bp(n, max(80, fc * 0.6), min(15000, fc * 1.6))[a:b]
        out[a:b] = seg
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return lp(out, 6000) * env

def chime(f=1568):
    t = tt(2.2); s = np.zeros(len(t))
    for r_, amp, dec in ((1, 1, 2.2), (2.0, 0.5, 3), (2.76, 0.4, 4), (5.4, 0.2, 7), (8.9, 0.08, 10)):
        s += amp * np.sin(2 * np.pi * f * r_ * t) * np.exp(-t * dec)
    sp = np.zeros(len(t)); x = sparkle(int(f), 1.0, 6); sp[:len(x)] = x
    return s * np.clip(t / 0.002, 0, 1) + 0.4 * sp

def rms_peak(x):
    w = int(0.05 * SR)
    if x.ndim > 1: x = x.mean(1)
    n = len(x) // w
    r = np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(1))
    return np.percentile(r, 95)

if __name__ == '__main__':
    voice = load(D + '/w/voz.mp3')
    voice = voice[:N]
    if len(voice) < N: voice = np.vstack([voice, np.zeros((N - len(voice), 2), np.float32)])
    # normalize voice peak to -1.5 dBFS
    voice = voice / np.abs(voice).max() * 0.84
    Rv = rms_peak(voice)
    sfx_list = [
        (0.10, sparkle(1, 1.4, 18)), (2.4, sparkle(2, 1.0, 8)),
        (6.60, thud()), (28.32, thud()),
        (28.62, page()), (36.95, page()), (41.75, page()), (65.9, page()), (67.82, page()),
        (7.25, whoosh(0.9)), (35.15, whoosh(1.2)), (45.5, whoosh(1.0)), (52.15, whoosh(0.9)), (60.75, whoosh(0.8)),
        (20.33, chime(1568)), (20.93, chime(1760)), (21.73, chime(2093)),
        (8.45, sparkle(5, 1.6, 22)), (38.4, sparkle(6, 1.0, 8)), (41.1, sparkle(7, 1.0, 8)), (58.25, sparkle(8, 1.4, 12)),
    ]
    import re
    def mom_max(x):
        x = np.stack([x, x], 1) if x.ndim == 1 else x
        pad = np.zeros((int(0.5 * SR), 2)); x = np.vstack([pad, x, pad])
        p = D + '/_m.wav'
        with wave.open(p, 'wb') as f:
            f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        o = subprocess.run(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
        return max(float(v) for v in re.findall(r' M:\s*(-?[\d.]+)', o))
    # voice reference: 90th percentile of momentary loudness while speaking
    p = D + '/_v.wav'
    with wave.open(p, 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((voice * 32767).astype(np.int16).tobytes())
    o = subprocess.run(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    M = [float(v) for v in re.findall(r' M:\s*(-?[\d.]+)', o)]
    Lv = float(np.percentile([m for m in M if m > -60], 90))
    target = Lv + 20 * np.log10(0.30)   # 70 % below the voice
    print('voice ref LUFS', Lv, 'sfx target', target)
    sfx_st = np.zeros((N, 2))
    for t0, s in sfx_list:
        s = s / np.abs(s).max() * 0.3
        sr_ = reverb(s, 1.4, 0.25, 5)
        g = 10 ** ((target - mom_max(sr_)) / 20)
        sr_ = sr_ * g
        print(f'  sfx {t0:6.2f}s  -> {mom_max(sr_):.1f} LUFS')
        a = int(t0 * SR); b = min(N, a + len(sr_))
        sfx_st[a:b] += sr_[:b - a]
    mus = music()
    mus = mus / rms_peak(mus) * Rv * 0.16
    # gentle ducking under voice
    vm = np.abs(voice.mean(1))
    w = int(0.2 * SR)
    env = np.convolve(vm, np.ones(w) / w, 'same')
    duck = 1 - 0.35 * np.clip(env / (env.max() * 0.25), 0, 1)
    import sys
    np.save(D + '/stem_voice.npy', voice); np.save(D + '/stem_sfx.npy', sfx_st); np.save(D + '/stem_mus.npy', mus * duck[:, None])
    mix = voice + mus * duck[:, None] + sfx_st
    pk = np.abs(mix).max()
    if pk > 0.97: mix = mix / pk * 0.97
    print('voice rms', Rv, 'peak', pk)
    out = (mix * 32767).astype(np.int16)
    with wave.open(D + '/mix.wav', 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(out.tobytes())
