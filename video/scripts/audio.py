"""Musica original sintetizada (libre de derechos) + efectos + mezcla.
Musica a -9 dB (35%) respecto a la voz, efectos a -12 dB (25%)."""
import numpy as np, subprocess, sys
SR = 48000
D = sys.argv[1]  # work dir
MAIN = float(sys.argv[2])
TOTAL = MAIN + 4.5
N = int(TOTAL * SR)
rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/voz.mp3', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'],
                         capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    out = np.zeros(N); out[:min(N, len(v))] = v[:N]
    return out

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
t_all = np.arange(N) / SR

def fftconv(x, ir):
    n = len(x) + len(ir) - 1
    nf = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:len(x)]

def lowpass(x, k):
    k = max(1, int(k)); c = np.cumsum(np.concatenate([[0], x]))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k - 1, y[0]), y])

# ---------------- MUSIC ----------------
# secciones: (inicio, fin, acordes, brillo)
Dm, Bb, Gm, A, F, C, Am = [50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52], [41, 45, 48], [48, 52, 55], [45, 48, 52]
plan = []
def sec(s, e, chords, step, bright):
    t = s; i = 0
    while t < e - 1e-6:
        plan.append((t, min(e, t + step), chords[i % len(chords)], bright)); t += step; i += 1
sec(0, 14.4, [Dm, Bb, Gm, A], 3.6, 0.35)          # misterio
sec(14.4, 41.2, [Dm, Bb, F, C, Gm, A, Dm, A], 3.35, 0.6)  # asombro
sec(41.2, 60.6, [Dm, Bb, F, C, Gm, Bb, A, A], 2.425, 0.7)
sec(60.6, TOTAL, [Bb, F, C, Dm, Bb, F, Gm, C], 3.1, 0.55)  # calido y fe

pad = np.zeros((2, N))
for (s, e, ch, br) in plan:
    i0 = max(0, int((s - 0.9) * SR)); i1 = min(N, int((e + 1.2) * SR))
    tt = t_all[i0:i1]
    env = np.clip((tt - (s - 0.9)) / 1.4, 0, 1) * np.clip(((e + 1.2) - tt) / 1.4, 0, 1)
    env = np.sin(env * np.pi / 2) ** 2
    notes = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[2] + 24]
    for ci, ph in enumerate((0.0, 1.3)):
        acc = np.zeros_like(tt)
        for k, m in enumerate(notes):
            f = mtof(m) * (1 + (0.0025 if ci else -0.0025) * (k % 2 * 2 - 1))
            nh = int(3 + 6 * br)
            for h in range(1, nh + 1):
                acc += (1.0 / h ** 1.6) * np.sin(2 * np.pi * f * h * tt + ph * h + k)
        trem = 1 + 0.08 * np.sin(2 * np.pi * 0.23 * tt + ci)
        pad[ci, i0:i1] += acc * env * trem * 0.06
    # bajo
    fb = mtof(ch[0] - 12)
    bass = (np.sin(2 * np.pi * fb * tt) + 0.3 * np.sin(4 * np.pi * fb * tt)) * env * 0.16
    pad[:, i0:i1] += bass

# percusion grave tipo tambor (seccion cientifica)
def drum(at, amp):
    L = int(1.2 * SR); tt = np.arange(L) / SR
    f = 48 + 60 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-tt * 4.5) + 0.25 * lowpass(rng.standard_normal(L), 30) * np.exp(-tt * 25)
    i = int(at * SR); j = min(N, i + L)
    pad[:, i:j] += y[:j - i] * amp
t = 14.4
while t < 60.0:
    beat = round((t - 14.4) / 0.8375)
    amp = 0.55 if beat % 4 == 0 else (0.25 if beat % 4 == 2 else 0)
    if t > 41.2: amp *= 1.2
    if amp: drum(t, amp)
    t += 0.8375

# campanitas calidas (final)
def bell(at, m, amp):
    L = int(2.5 * SR); tt = np.arange(L) / SR; f = mtof(m)
    y = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2) + 0.35 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt * 4)
         + 0.12 * np.sin(2 * np.pi * f * 3.98 * tt) * np.exp(-tt * 7))
    y *= np.clip(tt / 0.004, 0, 1)
    i = int(at * SR); j = min(N, i + L)
    pan = 0.5 + 0.35 * np.sin(at * 1.7)
    pad[0, i:j] += y[:j - i] * amp * (1 - pan); pad[1, i:j] += y[:j - i] * amp * pan
for (s, e, ch, br) in plan:
    if s < 60.6: continue
    seq = [ch[0] + 24, ch[1] + 24, ch[2] + 24, ch[1] + 36 - 12, ch[0] + 36, ch[2] + 24]
    k = 0; tt = s
    while tt < e - 0.05 and tt < MAIN:
        bell(tt, seq[k % len(seq)], 0.10 if s < 72.4 else 0.14); tt += 0.39; k += 1
# brillo misterioso al inicio (campanas lejanas)
for i, tt in enumerate(np.arange(0.4, 14.0, 1.8)):
    bell(tt, [74, 77, 81, 79][i % 4], 0.05)

# reverb
ir_len = int(2.8 * SR); ti = np.arange(ir_len) / SR
music = np.zeros((2, N))
for c in range(2):
    ir = rng.standard_normal(ir_len) * np.exp(-ti * 2.3); ir = lowpass(ir, 6); ir /= np.sqrt(np.sum(ir ** 2))
    music[c] = pad[c] * 0.75 + fftconv(pad[c], ir) * 0.45
# fade in / fade out final (sobre el cierre)
fade = np.ones(N)
fi = int(1.0 * SR); fade[:fi] = np.linspace(0, 1, fi)
fo0 = int((MAIN + 0.3) * SR); fade[fo0:] = np.linspace(1, 0, N - fo0) ** 1.5
music *= fade

# ---------------- SFX ----------------
def whoosh(dur=0.8, up=True):
    L = int(dur * SR); tt = np.arange(L) / SR; x = rng.standard_normal(L)
    env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2
    # barrido de filtro: mezcla entre ruido grave y agudo
    lo = lowpass(x, 40); hi = x - lowpass(x, 6)
    mix = np.clip(tt / dur, 0, 1); mix = mix if up else 1 - mix
    y = (lo * 3 * (1 - mix) + hi * 0.6 * mix + lowpass(x, 12) * 1.2) * env
    pan = np.clip(tt / dur, 0, 1)
    return np.stack([y * (1 - pan * 0.7), y * (0.3 + pan * 0.7)])
def pageturn():
    L = int(0.75 * SR); tt = np.arange(L) / SR; x = rng.standard_normal(L)
    hi = x - lowpass(x, 4)
    crinkle = (rng.random(L) < 0.004).astype(float); crinkle = lowpass(crinkle, 60) * 40
    env = np.clip(tt / 0.06, 0, 1) * np.exp(-((tt - 0.28) / 0.22) ** 2)
    y = hi * env * (0.6 + crinkle) + lowpass(x, 25) * env * 1.5
    y += lowpass(rng.standard_normal(L), 3) * np.exp(-((tt - 0.55) / 0.05) ** 2) * 0.8  # golpe de hoja
    return np.stack([y * 0.8, y])
def boom():
    L = int(2.4 * SR); tt = np.arange(L) / SR
    f = 32 + 70 * np.exp(-tt * 6)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.6)
    y += 0.5 * lowpass(rng.standard_normal(L), 80) * np.exp(-tt * 9)
    y *= np.clip(tt / 0.003, 0, 1)
    return np.stack([y, y])
def tick():
    L = int(0.06 * SR); tt = np.arange(L) / SR
    y = np.sin(2 * np.pi * 2600 * tt) * np.exp(-tt * 120) + 0.4 * rng.standard_normal(L) * np.exp(-tt * 300)
    return np.stack([y, y])
def shimmer(dur=1.4):
    L = int(dur * SR); tt = np.arange(L) / SR; y = np.zeros(L)
    for m in [86, 89, 93, 98, 101]:
        y += np.sin(2 * np.pi * mtof(m) * tt + m) * np.exp(-tt * 2.5)
    y *= np.clip(tt / 0.15, 0, 1)
    return np.stack([y, np.roll(y, 300)])

voice = load_voice()
vr = np.sqrt(np.mean(voice[np.abs(voice) > 0.02] ** 2))  # RMS de la voz activa

SFXK = 10 ** (-16 / 20) / 0.25  # efectos a -16 dB (escala todos los niveles)
def place(buf, snd, at, rel):
    rel = rel * SFXK
    """Coloca un efecto con su RMS activo = rel * RMS de voz."""
    act = snd[:, np.abs(snd[0]) > 0.02 * np.max(np.abs(snd[0]))]
    r = np.sqrt(np.mean(act ** 2)) if act.size else 1
    snd = snd / r * vr * rel
    i = int(at * SR); j = min(N, i + snd.shape[1])
    buf[:, i:j] += snd[:, :j - i]

sfx = np.zeros((2, N))
place(sfx, pageturn(), 9.45, 0.25)
place(sfx, pageturn(), 40.95, 0.25)
place(sfx, pageturn(), 60.25, 0.25)
for at in [14.0, 26.6, 29.2, 34.45, 47.95, 52.3, 72.0, 76.0]:
    place(sfx, whoosh(0.8), at, 0.25)
for at in [6.0, 26.3, 78.35]:
    place(sfx, boom(), at, 0.25)
place(sfx, boom(), 32.84, 0.15)       # atomo que se parte (suave)
place(sfx, boom(), 36.55, 0.15)       # fusion (suave)
for at in [1.25, 74.8]:
    place(sfx, shimmer(), at, 0.18)
# clics de piezas (escena 6)
import json
for at in json.load(open(f'{D}/ticks.json')):
    place(sfx, tick(), at, 0.10)

# musica a 35% (-9 dB) de la voz (RMS)
mr = np.sqrt(np.mean(music[:, :int(MAIN * SR)] ** 2))
music = music / mr * vr * 10 ** (-15 / 20)  # musica a -15 dB

mix = music + sfx + voice[None, :]
peak = np.max(np.abs(mix)); mix = mix / peak * 0.89
out = (mix.T * 32767).astype(np.int16)
import wave
with wave.open(f'{D}/mix_raw.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print('voice rms', vr, 'music/voice dB', 20 * np.log10(np.sqrt(np.mean(music[:, :int(MAIN * SR)] ** 2)) / vr), 'peak', peak)
