"""Efectos de sonido sintetizados (originales) + mezcla final."""
import numpy as np, subprocess, json, re, sys, os

W = '/tmp/claude-0/s/594307235610/scratchpad/cc'
SR = 48000
TOTAL = 66.35 + 3.5
rng = np.random.default_rng(3)


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def bandnoise(dur, fc_fn, bw_oct=0.9, seed=0):
    """ruido filtrado con pasa-banda variable (overlap-add en frecuencia)."""
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    x = r.normal(0, 1, n + 2048)
    N, H = 2048, 512
    win = np.hanning(N)
    out = np.zeros(n + 2048)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    for i in range(0, n, H):
        seg = x[i:i + N]
        if len(seg) < N:
            break
        fc = fc_fn(i / n)
        lf = np.log2(np.maximum(freqs, 1) / fc)
        g = np.exp(-0.5 * (lf / (bw_oct / 2)) ** 2)
        y = np.fft.irfft(np.fft.rfft(seg * win) * g)
        out[i:i + N] += y * win
    return out[:n] / 3


def whoosh(dur=0.6, f0=250, f1=3500, f2=500, seed=1):
    peak = 0.62
    def fc(u):
        return f0 * (f1 / f0) ** (u / peak) if u < peak else f1 * (f2 / f1) ** ((u - peak) / (1 - peak))
    x = bandnoise(dur, fc, 1.1, seed)
    n = len(x)
    u = np.arange(n) / n
    e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.6)
    x = x * e
    pan = np.clip(u, 0, 1)
    return np.stack([x * np.cos(pan * np.pi / 2) * 1.2, x * np.sin(pan * np.pi / 2) * 1.2], 1)


def boom(dur=1.8):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 38 + (110 - 38) * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.55)
    harm = 0.35 * np.sin(2 * ph) * np.exp(-t / 0.25)
    tr = bandnoise(0.25, lambda u: 900 * (150 / 900) ** u, 2.0, 9)
    tr = np.pad(tr * env_exp(len(tr), 0.05), (0, n - len(tr)))
    x = np.tanh(1.6 * (body + harm) + 0.8 * tr) * 0.9
    return np.stack([x, x], 1)


def hit(dur=0.6, f=75):
    n = int(dur * SR); t = np.arange(n) / SR
    ff = f + 90 * np.exp(-t / 0.03)
    x = np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t / 0.18)
    cl = bandnoise(0.05, lambda u: 2500, 2.0, 4) * env_exp(int(0.05 * SR), 0.008)
    x[:len(cl)] += 0.5 * cl
    x = np.tanh(1.4 * x)
    return np.stack([x, x], 1)


def thump():
    return hit(0.35, 95) * 0.9


def pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 950 * (430 / 950) ** (t / 0.09)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03)
    return np.stack([x, x], 1)


def tick():
    n = int(0.05 * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 2300 * t) + 0.4 * np.sin(2 * np.pi * 4100 * t)) * np.exp(-t / 0.008)
    return np.stack([x, x], 1)


def click():
    n = int(0.09 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.012) + 0.6 * np.sin(2 * np.pi * 620 * t) * np.exp(-t / 0.03)
    nz = np.random.default_rng(5).normal(0, 1, n) * np.exp(-t / 0.002) * 0.5
    x = x + nz
    return np.stack([x, x], 1)


def riser(dur=0.9):
    x = bandnoise(dur, lambda u: 250 * (6000 / 250) ** u, 0.8, 12)
    u = np.arange(len(x)) / len(x)
    x = x * u ** 2 * (1 - np.clip((u - 0.92) / 0.08, 0, 1))
    return np.stack([x, x], 1)


def active_rms(x):
    m = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
    e = np.convolve(m ** 2, np.ones(480) / 480, 'same') ** 0.5
    sel = e > e.max() * 0.1
    xx = x.mean(axis=1) if x.ndim == 2 else x
    return np.sqrt(np.mean(xx[sel] ** 2))


def main():
    # voz: ganancia pura a -14 LUFS
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{W}/assets/voz_edit.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])
    vgain = -14.0 - I
    v = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}/assets/voz_edit.wav', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32) * 10 ** (vgain / 20)
    vr = active_rms(v)
    print('voz I', I, 'ganancia', round(vgain, 2), 'rms activa', 20 * np.log10(vr))
    target = vr * 10 ** (-12 / 20)

    ev = [(0.06, 'hit', 0), (3.40, 'tick', -3), (4.92, 'whoosh', 0), (5.66, 'boom', 0), (6.12, 'whoosh_s', -3),
          (9.50, 'thump', -2), (11.10, 'tick', -3), (12.72, 'whoosh_s', -2),
          (12.95, 'pop', -3), (14.72, 'pop', -3), (15.92, 'pop', -3), (16.84, 'pop', -3), (17.86, 'pop', -3),
          (18.62, 'whoosh', 0), (20.70, 'boom', 0), (22.50, 'pop', -3), (25.20, 'thump', -3), (25.78, 'whoosh_s', -3),
          (27.70, 'pop', -3), (28.30, 'hit', -2), (29.55, 'whoosh_s', -3), (30.90, 'riser', -4), (31.95, 'hit', -2),
          (33.12, 'whoosh', 0), (35.28, 'tick', -3), (36.88, 'pop', -3), (39.66, 'pop', -3), (40.70, 'tick', -3),
          (42.0, 'tick', -4), (43.0, 'pop', -3), (47.52, 'boom', 0), (48.12, 'whoosh', 0), (48.70, 'thump', -3),
          (50.85, 'whoosh_s', -2), (53.50, 'tick', -2), (53.80, 'tick', -2), (54.12, 'tick', -2), (54.72, 'pop', -2),
          (54.92, 'whoosh', 0),
          (57.0, 'tick', -6), (57.25, 'tick', -6), (57.5, 'tick', -6), (57.75, 'tick', -6), (58.0, 'tick', -6),
          (59.58, 'click', 0), (61.34, 'click', 0), (62.32, 'click', 0), (63.20, 'click', 0), (64.62, 'click', 0),
          (65.30, 'hit', -1)]
    gens = {'whoosh': lambda: whoosh(0.62, 250, 4200, 400, 1), 'whoosh_s': lambda: whoosh(0.5, 300, 2600, 600, 2),
            'boom': boom, 'hit': hit, 'thump': thump, 'pop': pop, 'tick': tick, 'click': click, 'riser': riser}
    cache = {}
    sfx = np.zeros((int(TOTAL * SR) + SR * 3, 2), np.float32)
    for t, k, db in ev:
        if k not in cache:
            x = gens[k]()
            x = x / active_rms(x) * target
            cache[k] = x
        x = cache[k] * 10 ** (db / 20)
        # los whoosh terminan en el punto de corte: arrancan antes
        i = int(t * SR)
        sfx[i:i + len(x)] += x[:len(sfx) - i]
    sfx = sfx[:int(TOTAL * SR)]
    sfx.astype('<f4').tofile(f'{W}/assets/sfx.f32')

    # música: fragmento estable de "Hitman" (1:20 en adelante), a -23 LUFS (= voz -9 dB)
    mstart = 80.0
    out = subprocess.run(['ffmpeg', '-hide_banner', '-ss', str(mstart), '-t', str(TOTAL), '-i', f'{W}/music/Hitman.mp3', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    MI = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])
    mgain = -23.0 - MI
    print('música I', MI, 'ganancia', round(mgain, 2))
    json.dump({'vgain': vgain, 'mgain': mgain, 'mstart': mstart}, open(f'{W}/assets/mix.json', 'w'))

    fc = (
        f"[0:a]aresample={SR},volume={vgain:.3f}dB,apad=whole_dur={TOTAL},asplit=2[v][vsc];"
        f"[1:a]aresample={SR},volume={mgain:.3f}dB,afade=t=in:d=0.4,afade=t=out:st={TOTAL - 2.8:.2f}:d=2.8[m];"
        f"[m][vsc]sidechaincompress=threshold=0.07:ratio=2.0:attack=20:release=400:knee=6:link=maximum:detection=rms[md];"
        f"[2:a]anull[s];"
        f"[v][md][s]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.86:attack=1:release=40:level=disabled,"
        f"atrim=0:{TOTAL}[out]"
    )
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', f'{W}/assets/voz_edit.wav', '-ss', str(mstart), '-t', str(TOTAL + 0.5), '-i', f'{W}/music/Hitman.mp3',
           '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{W}/assets/sfx.f32',
           '-filter_complex', fc, '-map', '[out]', '-ac', '2', '-ar', str(SR), '-c:a', 'pcm_s24le', f'{W}/assets/mix.wav']
    subprocess.run(cmd, check=True)
    # stems para control
    for name, f2 in (('stem_music', f"[1:a]aresample={SR},volume={mgain:.3f}dB[o]"),):
        pass


if __name__ == '__main__':
    main()
