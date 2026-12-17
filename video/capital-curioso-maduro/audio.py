import numpy as np, subprocess, sys, json
import pyloudnorm as pyln
from scipy import signal
sys.path.insert(0, "/tmp/claude-0/s/993680144555/scratchpad/src")
import render as R
D = R.D
SR = 48000
MAIN = R.MAIN_END
CIERRE = 3.5
TOT = MAIN + CIERRE
N = int(TOT * SR)
rng = np.random.default_rng(11)
meter = pyln.Meter(SR)

def lufs(x):
    return meter.integrated_loudness(x if x.ndim == 1 else x)
def db(x): return 10 ** (x / 20)

# ---------- voice
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", D + "voz.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).astype(np.float64)
vl = lufs(voice)
voice *= db(-17.01 - vl)
print("voice lufs", vl, "-> -14, peak dBFS", 20*np.log10(np.abs(voice).max()))
# transparent peak safety: per-sample volume ride only on the few peaks above -1 dBFS (no compression/EQ)
from scipy.ndimage import minimum_filter1d
ceil = db(-1.2)
for _ in range(2):
    need = np.minimum(1.0, ceil / np.maximum(np.abs(voice), 1e-9))
    la = int(0.003 * SR)
    gmin = minimum_filter1d(need, size=2*la+1)
    # release smoothing (30 ms) keeping gain <= gmin
    rel = 1 - np.exp(-1 / (0.03 * SR))
    g = np.empty_like(gmin); cur = 1.0
    for i in range(len(gmin)):
        tgt = gmin[i]
        cur = tgt if tgt < cur else cur + (tgt - cur) * rel
        g[i] = cur
    g = np.convolve(g, np.ones(2*la+1)/(2*la+1), "same")
    voice = voice * g
    print("peak-ride: min gain dB", 20*np.log10(g.min()), "samples touched", int((g < 0.999).sum()))
    voice *= db(-17.01 - lufs(voice))
print("voice final lufs", lufs(voice), "peak", 20*np.log10(np.abs(voice).max()))
V = np.zeros(N); V[:len(voice)] = voice

# ---------- helpers
t_all = np.arange(N) / SR
def env_adsr(n, a, d_, s, r):
    e = np.ones(n) * s
    na, nd, nr = int(a*SR), int(d_*SR), int(r*SR)
    e[:na] = np.linspace(0, 1, na) if na else e[:na]
    e[na:na+nd] = np.linspace(1, s, len(e[na:na+nd]))
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e
def lp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR/2), "low"); return signal.lfilter(b, a, x)
def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR/2), "high"); return signal.lfilter(b, a, x)
def bp(x, f1, f2, order=2):
    b, a = signal.butter(order, [f1/(SR/2), f2/(SR/2)], "band"); return signal.lfilter(b, a, x)
def saw(f, t):
    out = np.zeros_like(t)
    for k in range(1, 14):
        if f * k > 9000: break
        out += np.sin(2*np.pi*f*k*t) / k
    return out
def note(m): return 440 * 2 ** ((m - 69) / 12)
def reverb(x, secs=2.5, mix=0.3, seed=0):
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = r.normal(0, 1, n) * np.exp(-np.linspace(0, 7, n))
    ir = lp(ir, 5000)
    ir /= np.sqrt((ir**2).sum())
    wet = signal.fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix

# ---------- music
BPM = 92.0
beat = 60 / BPM
M = np.zeros(N)
# chord progression (MIDI roots), 2 bars each (8 beats)
prog_ = [(50, [50, 53, 57]), (46, [46, 50, 53]), (43, [43, 46, 50]), (45, [45, 49, 52])]  # Dm Bb Gm A
bar_len = 8 * beat
# drone
drone = 0.5*np.sin(2*np.pi*note(26)*t_all) + 0.35*np.sin(2*np.pi*note(38)*t_all + 0.3)
drone *= 0.6 + 0.4*np.sin(2*np.pi*0.07*t_all)
M += lp(drone, 200) * 0.55
# pad
pad = np.zeros(N)
nb = int(np.ceil(TOT / bar_len)) + 1
for i in range(nb):
    root, ch = prog_[i % 4]
    t0 = i * bar_len
    n0 = int(t0 * SR); n1 = min(N, int((t0 + bar_len + 1.2) * SR))
    if n0 >= N: break
    tt = np.arange(n1 - n0) / SR
    seg = np.zeros(n1 - n0)
    for m_ in ch:
        for det in (-0.12, 0.12):
            seg += saw(note(m_ + 12) * 2 ** (det/12), tt) * 0.12
    seg = lp(seg, 900)
    e = np.clip(tt / 1.2, 0, 1) * np.clip((bar_len + 1.2 - tt) / 1.2, 0, 1)
    pad[n0:n1] += seg * e
M += pad * 0.55
# ostinato pulse (eighths) on chord root, enters at scene 2
ost = np.zeros(N)
eighth = beat / 2
k = 0
pattern = [0, 0, 12, 0, 0, 7, 0, 12]
while k * eighth < TOT:
    t0 = k * eighth
    i = int(t0 // bar_len); root = prog_[i % 4][0]
    m_ = root - 12 + pattern[k % 8]
    n0 = int(t0 * SR); ln = int(0.32 * SR)
    if n0 + ln < N:
        tt = np.arange(ln) / SR
        s_ = saw(note(m_), tt) * np.exp(-tt * 11)
        s_ = lp(s_, 850)
        ost[n0:n0+ln] += s_ * (1.0 if k % 2 == 0 else 0.7)
    k += 1
ost_gain = np.clip((t_all - (R.SC[1] - 0.5)) / 1.5, 0, 1) * 0.5 + 0.18
M += ost * ost_gain * 0.9
# percussion: soft kick each beat from scene 2, ticks 16ths from scene 4 (clock), stronger at end
perc = np.zeros(N)
kick_len = int(0.4 * SR); tk = np.arange(kick_len) / SR
kick = np.sin(2*np.pi*(45 + 90*np.exp(-tk*30)) * tk) * np.exp(-tk * 9)
tick_len = int(0.04 * SR)
tick = hp(rng.normal(0, 1, tick_len), 5000) * np.exp(-np.arange(tick_len) / SR * 120)
b = 0
while b * beat < TOT:
    t0 = b * beat; n0 = int(t0 * SR)
    if t0 > R.SC[1] - 0.2 and n0 + kick_len < N and b % 2 == 0:
        perc[n0:n0+kick_len] += kick * 0.8
    for q in range(4):
        tq = t0 + q * beat / 4; nq = int(tq * SR)
        if tq > R.SC[3] and nq + tick_len < N:
            perc[nq:nq+tick_len] += tick * (0.22 if q == 0 else 0.1) * (1.6 if R.SC[4] < tq < R.SC[5] else 1.0)
    b += 1
M += perc * 0.8
# eerie bells
bell = np.zeros(N)
for i, t0 in enumerate(np.arange(1.0, TOT, bar_len / 2)):
    m_ = [74, 81, 77, 76][i % 4]
    n0 = int(t0 * SR); ln = int(3.0 * SR)
    if n0 + ln >= N: break
    tt = np.arange(ln) / SR
    bell[n0:n0+ln] += (np.sin(2*np.pi*note(m_)*tt) + 0.3*np.sin(2*np.pi*note(m_)*2.01*tt)) * np.exp(-tt * 1.6) * 0.12
M += bell
M = reverb(M, 2.8, 0.28, 1)
M = hp(M, 30)
# intro build: music fade in fast, dip at freezes, end resolution
fade = np.clip(t_all / 0.4, 0, 1)
for f in R.FREEZES:
    d_ = np.exp(-((t_all - (f + 0.15)) / 0.18) ** 2)
    fade *= 1 - 0.75 * d_
# end: fade over cierre
fade *= np.clip((TOT - 0.2 - t_all) / (CIERRE - 0.4), 0, 1) ** 1.5 if True else 1
M *= fade
# set music level: unducked -20 LUFS (measured on the main part)
ml = lufs(M[:int(MAIN*SR)])
M *= db(-23.01 - ml)
# ducking from voice envelope (sidechain): -3 dB while voice is active
venv = np.abs(V)
win = int(0.02 * SR)
venv = np.convolve(venv, np.ones(win) / win, "same")
active = (venv > db(-45)).astype(float)
# attack 40ms / release 350ms smoothing
g = np.zeros(N); cur = 0.0
aa = 1 - np.exp(-1 / (0.04 * SR)); ra = 1 - np.exp(-1 / (0.35 * SR))
act_ds = active[::48]
gd = np.zeros(len(act_ds))
aa_ = 1 - np.exp(-1 / (0.04 * 1000)); ra_ = 1 - np.exp(-1 / (0.35 * 1000))
for i, a in enumerate(act_ds):
    cur += (a - cur) * (aa_ if a > cur else ra_); gd[i] = cur
g = np.interp(np.arange(N), np.arange(len(gd)) * 48, gd)
M *= db(-3.0 * g)

# ---------- SFX
S = np.zeros(N)
def place(x, t0, target_lufs=-26.0):
    x = np.asarray(x, float)
    # momentary-ish loudness on the clip
    pad_ = np.concatenate([x, np.zeros(max(0, int(0.45*SR) - len(x)))])
    try:
        l = meter.integrated_loudness(pad_)
    except Exception:
        l = -40
    if not np.isfinite(l): l = -40
    x = x * db(target_lufs - 3.01 - l)
    n0 = int(t0 * SR)
    if n0 < 0: x = x[-n0:]; n0 = 0
    n1 = min(N, n0 + len(x))
    S[n0:n1] += x[:n1 - n0]
def whoosh(dur=0.7, up=True):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    # sweeping bandpass via short-time segments
    out = np.zeros(n); seg = 512
    for i in range(0, n, seg):
        u = i / n
        fc = 300 + 3500 * (u if up else 1 - u) ** 1.5
        out[i:i+seg] = bp(x[i:i+seg+0], fc * 0.6, min(fc * 1.6, 20000))[:len(out[i:i+seg])]
    out = lp(out, 6000)
    e = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2
    return out * e
def boom(dur=1.8):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 30 + 70 * np.exp(-tt * 12)
    x = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt * 2.2)
    x += 0.5 * lp(rng.normal(0, 1, n), 180) * np.exp(-tt * 6)
    x += 0.25 * lp(rng.normal(0, 1, n), 2000) * np.exp(-tt * 40)
    return reverb(x, 2.0, 0.25, 3)
def hit(dur=0.6):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.sin(2*np.pi*(60 + 140*np.exp(-tt*25))*tt) * np.exp(-tt * 7)
    x += 0.6 * bp(rng.normal(0, 1, n), 400, 4000) * np.exp(-tt * 30)
    return reverb(x, 1.2, 0.2, 4)
def click():
    n = int(0.08 * SR); tt = np.arange(n) / SR
    x = np.sin(2*np.pi*1800*tt) * np.exp(-tt * 90) + 0.5 * hp(rng.normal(0, 1, n), 3000) * np.exp(-tt * 200)
    x2 = np.sin(2*np.pi*1200*tt) * np.exp(-tt * 90)
    out = np.concatenate([x, np.zeros(int(0.05*SR)), x2 * 0.7])
    return out
def stamp_sfx():
    n = int(0.9 * SR); tt = np.arange(n) / SR
    x = lp(rng.normal(0, 1, n), 1200) * np.exp(-tt * 25) * 1.2
    x += np.sin(2*np.pi*(80 + 60*np.exp(-tt*30))*tt) * np.exp(-tt * 10)
    x += 0.4 * bp(rng.normal(0, 1, n), 2000, 6000) * np.exp(-tt * 60)
    return reverb(x, 1.0, 0.18, 5)
def crack():
    n = int(0.7 * SR); x = np.zeros(n)
    for i in range(14):
        p = int(rng.uniform(0, 0.4) * SR); L = int(0.03 * SR)
        x[p:p+L] += hp(rng.normal(0, 1, L), 1500) * np.exp(-np.arange(L) / SR * 150) * rng.uniform(0.4, 1)
    return x + 0.5 * hit(0.7)
def riser(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = whoosh(dur, True) + 0.3 * np.sin(2*np.pi*(200 + 600*(tt/dur)**2)*tt) * (tt/dur)
    return x * (tt / dur)
def tickclock():
    n = int(0.05 * SR); tt = np.arange(n) / SR
    return hp(rng.normal(0, 1, n), 3000) * np.exp(-tt * 150) + np.sin(2*np.pi*3000*tt) * np.exp(-tt * 200) * 0.5

T = R.T
EV = []
place(riser(2.2), 0.0, -27); EV.append(("riser", 0))
place(click(), 2.05); place(hit(), T["puede"] - 0.1, -27)
place(click(), T["nueva"] - 0.1, -28)
place(whoosh(0.5), R.FREEZES[0] - 0.4, -30)
for f in R.FREEZES: place(boom(), f, -24)
for sc in R.SC[1:7]: place(whoosh(0.7), sc - 0.35, -27)
place(whoosh(0.4, False), T["d17"] - 0.35, -30)
place(click(), T["corte"] - 0.1, -30)
place(whoosh(0.5), T["maduro2"] - 0.3, -31); place(whoosh(0.5), T["cilia"] - 0.3, -31)
place(hit(), T["anular"] - 0.1, -27)
place(riser(0.9), T["inmun"] - 0.3, -30)
place(crack(), T["pero"] + 0.05, -25)
place(hit(), T["narco"] - 0.05, -26); place(hit(), T["tortura"] - 0.02, -26)
place(hit(0.5), T["presidente"] - 0.05, -27)
place(hit(), T["detalle"] - 0.05, -28); place(hit(), T["algomas"] - 0.05, -27)
place(whoosh(0.5), T["delcy"] - 1.0, -30); place(click(), T["delcy"] + 0.1, -30); place(whoosh(0.5), T["peronopara"] - 0.05, -30)
place(hit(), T["ninguno"] - 0.1, -27)
for k in range(8): place(tickclock(), T["juicio"] + k * 0.3, -34)
place(click(), T["y2027"], -29)
place(riser(1.0), R.SC[5] - 0.2, -28)
place(click(), T["manuel"] - 0.3, -28); place(hit(0.5), T["alego"] - 0.05, -29)
place(whoosh(1.1), T["eeuu"] + 0.2, -29); place(click(), T["miami"] - 0.1, -28)
place(stamp_sfx(), T["condeno"] - 0.02, -24)
place(whoosh(0.5), T["tener"] - 0.3, -30); place(whoosh(0.5), T["onadie"] - 0.15, -30)
place(hit(), T["onadie"] + 0.15, -26)
place(click(), T["teleo"] - 0.1, -29)
place(whoosh(0.6), MAIN - 0.3, -27); place(hit(0.9), MAIN, -25)

bed = M + S
need = np.minimum(1.0, np.maximum(0.0, db(-1.0) - np.abs(V)) / np.maximum(np.abs(bed), 1e-9))
la = int(0.005 * SR)
gmin = minimum_filter1d(need, size=2*la+1)
rel = 1 - np.exp(-1 / (0.08 * SR))
gb = np.empty_like(gmin); cur = 1.0
for i in range(len(gmin)):
    tgt = gmin[i]
    cur = tgt if tgt < cur else cur + (tgt - cur) * rel
    gb[i] = cur
gb = np.minimum(gb, np.convolve(np.pad(gb, la, mode="edge"), np.ones(2*la+1)/(2*la+1), "valid"))
print("bed safety min gain dB", 20*np.log10(max(gb.min(), 1e-6)))
M *= gb; S *= gb
mix = V + M + S
pk = np.abs(mix).max()
print("music lufs(main)", lufs(M[:int(MAIN*SR)]), "sfx lufs", lufs(S), "mix lufs", lufs(mix), "peak dBFS", 20*np.log10(pk))
if pk > db(-1.0):
    # reduce bed (music+sfx) where needed? simple: scale beds so peaks fit; voice untouched
    over = np.abs(mix) > db(-1.0)
    print("samples over -1dBFS:", over.sum())
out = np.stack([mix, mix], 1).astype(np.float32)
out.tofile(D + "mix.f32")
np.stack([V, V], 1).astype(np.float32).tofile(D + "voice_only.f32")
print("done", TOT)
