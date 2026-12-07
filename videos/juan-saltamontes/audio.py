# Música y efectos sintetizados (originales, libres de derechos) + mezcla
import numpy as np, subprocess, wave
SR = 48000
VOICE_DUR = 25.08
TOTAL = VOICE_DUR + 4.5
rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'voz.mp3', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def lp(x, a):  # one-pole lowpass
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x)

def bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def rms(x):
    return np.sqrt(np.mean(x ** 2) + 1e-12)

# ---------------- música: flauta de desierto + percusión ligera ----------------
def flute(freq, dur, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.25)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    s = np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    breath = bp(rng.standard_normal(n), freq * 0.9, min(freq * 3, 20000)) * 0.08
    e = np.minimum(1, t / 0.08) * np.minimum(1, (dur - t) / 0.15).clip(0)
    return (s + breath) * e * amp

def drum(kind):
    if kind == 'dum':
        n = int(0.5 * SR); t = np.arange(n) / SR
        f = 70 + 60 * np.exp(-t / 0.03)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.16)
    n = int(0.15 * SR)
    return bp(rng.standard_normal(n), 2500, 8000) * env(n, 0.001, 0.03) * 0.5

def music(dur):
    out = np.zeros(int(dur * SR))
    # escala hijaz en Re: D Eb F# G A Bb C
    D = 293.66
    semis = {'D': 0, 'Eb': 1, 'F#': 4, 'G': 5, 'A': 7, 'Bb': 8, 'C': 10, 'D2': 12}
    melody = [('A', 1), ('Bb', .5), ('A', .5), ('G', 1), ('F#', 1), ('G', .5), ('A', .5), ('Bb', 1), ('A', 2),
              ('D2', 1), ('C', .5), ('Bb', .5), ('A', 1), ('G', 1), ('F#', .5), ('G', .5), ('Eb', 1), ('D', 2)]
    beat = 60 / 96
    t = 0.6
    while t < dur - 2:
        for nm, b in melody:
            if t >= dur - 2: break
            f = D * 2 ** (semis[nm] / 12)
            s = flute(f, b * beat * 0.98, 0.5)
            i = int(t * SR); out[i:i + len(s)] += s[:len(out) - i]
            t += b * beat
        t += 2 * beat
    # dron grave
    tt = np.arange(len(out)) / SR
    out += 0.22 * (np.sin(2 * np.pi * 73.4 * tt) + 0.5 * np.sin(2 * np.pi * 110 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.2 * tt))
    # percusión ligera (darbuka suave)
    patt = [(0, 'dum'), (1.5, 'tek'), (2, 'tek'), (3, 'dum'), (3.5, 'tek')]
    bar = 4 * beat
    b0 = 0
    while b0 < dur - 1:
        for off, k in patt:
            s = drum(k) * (0.55 if k == 'dum' else 0.35)
            i = int((b0 + off * beat) * SR)
            if i < len(out): out[i:i + len(s)] += s[:len(out) - i]
        b0 += bar
    fade = np.minimum(1, tt / 1.0) * np.clip((dur - tt) / 2.0, 0, 1)
    return lp(out, 0.3) * fade

# ---------------- efectos ----------------
def sfx_wind(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    w = bp(rng.standard_normal(n), 250, 1400)
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t) * np.sin(2 * np.pi * 0.13 * t + 1)
    return w * mod * np.minimum(1, t / 0.4) * np.clip((dur - t) / 0.6, 0, 1)

def sfx_hop():
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 500 + 900 * (t / 0.22)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.06)
    click = bp(rng.standard_normal(n), 3000, 9000) * env(n, 0.0005, 0.01)
    return s + 0.6 * click

def sfx_boom():
    n = int(1.4 * SR); t = np.arange(n) / SR
    f = 45 + 55 * np.exp(-t / 0.08)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.45)
    return s + 0.3 * lp(rng.standard_normal(n), 0.97) * env(n, 0.002, 0.12)

def sfx_stamp():
    n = int(0.5 * SR); t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * np.cumsum(90 + 80 * np.exp(-t / 0.02)) / SR) * env(n, 0.001, 0.08)
    knock = bp(rng.standard_normal(n), 300, 2500) * env(n, 0.0005, 0.03)
    return thump + 0.8 * knock

def sfx_shimmer():
    n = int(1.6 * SR); out = np.zeros(n); t = np.arange(n) / SR
    for k, f in enumerate([1760, 2217, 2637, 3322, 3520, 4434]):
        d = int(k * 0.07 * SR)
        e = np.zeros(n); e[d:] = env(n - d, 0.002, 0.45)
        out += np.sin(2 * np.pi * f * t) * e * 0.4
    return out

def sfx_page():
    n = int(0.55 * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 1500, 7000)
    e = np.sin(np.pi * np.clip(t / 0.5, 0, 1)) ** 2 * (1 + 0.6 * np.sin(2 * np.pi * 18 * t))
    return x * e

def sfx_whoosh():
    n = int(0.6 * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 400, 3000)
    return x * np.sin(np.pi * t / 0.6) ** 2

if __name__ == '__main__':
    import json
    voice = load_voice()
    N = int(TOTAL * SR)
    v = np.zeros(N); v[:len(voice)] = voice[:N]
    speech = voice[np.abs(voice) > 0.02]
    vr = rms(speech)
    sfx_level = 0.30 * vr       # efectos al 30 % de la voz
    music_level = 0.16 * vr     # música baja
    mix_sfx = np.zeros(N)

    def place(sig, at, rel=1.0):
        sig = sig / rms(sig[np.abs(sig) > 0.05 * np.abs(sig).max()]) * sfx_level * rel
        i = int(at * SR); mix_sfx[i:i + len(sig)] += sig[:N - i]

    ev = json.load(open('events.json'))
    for name, at in ev:
        place({'wind': lambda: sfx_wind(9.0), 'wind2': lambda: sfx_wind(6.0), 'hop': sfx_hop, 'boom': sfx_boom,
               'stamp': sfx_stamp, 'shimmer': sfx_shimmer, 'page': sfx_page, 'whoosh': sfx_whoosh}[name](), at,
              0.6 if name.startswith('wind') else 1.0)
    m = music(VOICE_DUR + 2.0)
    m = m / rms(m) * music_level
    mix = v.copy(); mix[:len(m)] += m[:N]; mix += mix_sfx
    peak = np.abs(mix).max()
    mix = mix / peak * 0.89  # -1 dBFS
    with wave.open('mix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        s = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
        w.writeframes(np.repeat(s, 2).tobytes())
    print('ok', TOTAL, 'peak', peak)
