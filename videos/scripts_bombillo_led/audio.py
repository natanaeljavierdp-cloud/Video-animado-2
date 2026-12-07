import numpy as np, wave
SR = 48000; DUR = 10.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)

def env_adsr(n, a, r):
    e = np.ones(n); na = int(a * SR); nr = int(r * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e

def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR); n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * gain * (1 - pan) ** 0.5 if False else sig[:n] * gain * np.sqrt((1 - pan) / 2) * 1.414
    R[i:i + n] += sig[:n] * gain * np.sqrt((1 + pan) / 2) * 1.414

def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y

def onepole_var(x, fcs):
    y = np.zeros_like(x); s = 0.0
    a = np.exp(-2 * np.pi * fcs / SR)
    for i in range(len(x)): s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y

# ---------------- música: pad suave + arpegio delicado (progresión Am - F - C - G)
chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]
mf = lambda m: 440 * 2 ** ((m - 69) / 12)
music = np.zeros(N)
seg = 2.5
for ci in range(4):
    st = ci * seg; n = int((seg + 0.6) * SR); tt = np.arange(n) / SR
    e = env_adsr(n, 0.6, 0.9)
    for m in chords[ci]:
        f = mf(m - 12)
        s = sum(np.sin(2 * np.pi * f * (1 + d) * tt) for d in (-0.003, 0, 0.003)) / 3
        s += 0.25 * np.sin(2 * np.pi * 2 * f * tt)
        i = int(st * SR); k = min(n, N - i); music[i:i + k] += s[:k] * e[:k] * 0.06
    # arpegio
    for j in range(8):
        m = chords[ci][j % 4] + 12
        ts = st + j * seg / 8; n2 = int(0.5 * SR); tt2 = np.arange(n2) / SR
        s = np.sin(2 * np.pi * mf(m) * tt2) * np.exp(-tt2 * 7) * 0.05
        i = int(ts * SR); k = min(n2, N - i); music[i:i + k] += s[:k]
add(music, 0, 0.55)

# ---------------- whoosh (desarme, ~0.5 s)
n = int(1.4 * SR); tt = np.arange(n) / SR
noise = rng.standard_normal(n)
fc = 300 + 3500 * np.sin(np.pi * np.clip(tt / 1.4, 0, 1)) ** 2
w = onepole_var(noise, fc) - onepole_var(onepole_var(noise, fc * 0.25), fc * 0.25) * 0.6
w *= np.sin(np.pi * tt / 1.4) ** 2
add(w / np.abs(w).max(), 0.45, 0.42, -0.3)
add(w[::-1] / np.abs(w).max() * 0.5, 0.55, 0.25, 0.3)

# ---------------- zumbido eléctrico suave (3.8 s a 7 s)
st, en = 3.6, 7.0; n = int((en - st) * SR); tt = np.arange(n) / SR
hum = sum(np.sin(2 * np.pi * 120 * k * tt) / k ** 1.3 for k in range(1, 9))
hum *= (1 + 0.25 * np.sin(2 * np.pi * 7 * tt))
hum += 0.15 * lowpass(rng.standard_normal(n), 3000) * (rng.random(n) > 0.997) * 6
e = np.clip(tt / 0.6, 0, 1) * np.clip((en - st - tt) / 0.4, 0, 1)
add(hum / np.abs(hum).max() * e, st, 0.16)

# ---------------- golpe grave (7 s)
n = int(1.6 * SR); tt = np.arange(n) / SR
f = 32 + 70 * np.exp(-tt * 14)
ph = 2 * np.pi * np.cumsum(f) / SR
boom = np.sin(ph) * np.exp(-tt * 2.6) + 0.5 * np.sin(ph * 2) * np.exp(-tt * 6)
boom += lowpass(rng.standard_normal(n), 900) * np.exp(-tt * 18) * 2.5
add(boom / np.abs(boom).max(), 167 / 24, 0.85)
# brillo/shimmer al encender
n = int(1.5 * SR); tt = np.arange(n) / SR
sh = sum(np.sin(2 * np.pi * f0 * tt) for f0 in (1760, 2217, 2637, 3520)) * np.exp(-tt * 2.5) * np.clip(tt / 0.05, 0, 1)
add(sh / np.abs(sh).max(), 167 / 24, 0.08)

# ---------------- clics metálicos al encajar
def click(seed):
    r = np.random.default_rng(seed); n = int(0.25 * SR); tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f0 * tt + r.random() * 6) * np.exp(-tt * d) for f0, d in
            ((r.uniform(2600, 3400), 38), (r.uniform(4800, 6000), 55), (r.uniform(1100, 1500), 30), (r.uniform(7500, 8800), 80)))
    s += r.standard_normal(n) * np.exp(-tt * 400) * 1.5
    return s / np.abs(s).max()
for k, fr in enumerate([200, 205, 209, 213, 218, 223]):
    add(click(k), fr / 24, 0.42 if k < 5 else 0.55, [-0.3, 0.3, -0.1, 0.2, -0.2, 0][k])

# whoosh corto de rearme (8 s)
add(w[::2] / np.abs(w).max(), 7.85, 0.2, 0.2)

# ---------------- fundido final y normalización
fade = np.clip((DUR - t) / 0.55, 0, 1)
L *= fade; R *= fade
pk = max(np.abs(L).max(), np.abs(R).max())
L, R = L / pk * 0.89, R / pk * 0.89
out = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open('/tmp/claude-0/s/974805068475/scratchpad/work/audio.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(out.tobytes())
print('ok')
