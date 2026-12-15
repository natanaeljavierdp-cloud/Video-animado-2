import numpy as np, subprocess, json, re, sys
from scipy.signal import butter, sosfilt
sys.path.insert(0, '/tmp/claude-0/s/091492115504/scratchpad/src')
S = '/tmp/claude-0/s/091492115504/scratchpad'
SR = 44100
END = 59.6; CIERRE = 3.5; TOT = END + CIERRE
N = int(TOT * SR)
rng = np.random.default_rng(11)
T = dict(hook=0.85, f1=4.36, s2=5.6, s3=9.55, delcy=11.0, maduro=14.24, decree=16.85, ind=17.75,
         s4=19.75, c0=19.94, c1=20.9, f2=22.56, s5=27.5, rodeo=28.3, fifty=29.86, romero=32.54, c182=33.66,
         s6=35.5, ramdin=36.84, clap=37.82, quote=38.55, urna=39.5, s7=41.0, lista=43.98, qsale=47.7, qqueda=48.62,
         s8=49.6, left=51.3, right=52.6, cta=55.3)

def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def tt(d): return np.arange(int(d * SR)) / SR

# ------------------------------------------------------------- music
t = np.arange(N) / SR
def saw(f, t, nh=12):
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, nh + 1))
L = np.zeros(N); Rr = np.zeros(N)
# drone D minor
lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t)
dr = 0.5 * saw(36.71, t, 10) + 0.35 * saw(36.9, t, 10) + 0.25 * saw(55.0, t, 8)
dr = lp(dr, 380) * (0.6 + 0.4 * lfo)
L += dr * 0.5; Rr += dr * 0.5
# pad high cluster (tension), fades in/out by section
pad_env = np.interp(t, [0, 4, 9, 19, 22, 27, 35, 41, 49, 55, 59.6, TOT], [0, .5, .3, .5, .8, .4, .6, .7, .9, 1, .8, 0])
pad = (np.sin(2 * np.pi * 587.3 * t) + np.sin(2 * np.pi * 622.3 * t + 1) + 0.6 * np.sin(2 * np.pi * 440 * t))
trem = 0.6 + 0.4 * np.sin(2 * np.pi * 6.5 * t)
pad = lp(pad * trem, 2500) * pad_env * 0.12
L += pad; Rr += np.roll(pad, 600)
# heartbeat pulse
bpm = 84; beat = 60 / bpm
kick = np.zeros(N)
kd = tt(0.35); k1 = np.sin(2 * np.pi * (48 * kd + 60 * (1 - np.exp(-kd * 30)) / 30)) * np.exp(-kd * 9)
for b in np.arange(1.75, END, beat * 2):
    for off, g in ((0, 1.0), (0.24, 0.6)):
        i = int((b + off) * SR)
        if i + len(k1) < N: kick[i:i + len(k1)] += k1 * g
kick_env = np.interp(t, [0, 1.7, 1.8, 5.6, 9.5, 19.7, 27.4, 49.5, 50.5, 59.6, TOT], [0, 0, .8, .8, .7, 1, .8, .9, 1.1, 1.1, 0])
L += kick * kick_env * 0.9; Rr += kick * kick_env * 0.9
# ticking clock (16ths at bpm*2)
tick = np.zeros(N); td = tt(0.03); tk = hp(rng.standard_normal(len(td)), 3000) * np.exp(-td * 200)
step = beat / 2
for k, b in enumerate(np.arange(9.5, END, step)):
    i = int(b * SR)
    if i + len(tk) < N: tick[i:i + len(tk)] += tk * (1.0 if k % 2 == 0 else 0.55)
tick_env = np.interp(t, [0, 9.4, 9.6, 19.6, 20, 27.3, 27.6, 59.6, TOT], [0, 0, .5, .5, .9, .9, .7, .9, 0])
L += tick * tick_env * 0.12; Rr += np.roll(tick, 300) * tick_env * 0.12
# plucked arp D minor
notes = [146.83, 174.61, 220.0, 233.08, 220.0, 174.61]
arp = np.zeros(N); ad = tt(0.5)
for k, b in enumerate(np.arange(9.5, END, step)):
    f = notes[k % len(notes)] * (2 if (k // 24) % 2 else 1)
    pl = (np.sin(2 * np.pi * f * ad) + 0.4 * np.sin(2 * np.pi * 2 * f * ad)) * np.exp(-ad * 7)
    i = int(b * SR)
    if i + len(pl) < N: arp[i:i + len(pl)] += pl
arp = lp(arp, 1800)
arp_env = np.interp(t, [0, 9.4, 10.5, 41, 49.5, 50, 59.6, TOT], [0, 0, .5, .55, .45, .7, .8, 0])
L += arp * arp_env * 0.18; Rr += np.roll(arp, 900) * arp_env * 0.18
# simple reverb on music (comb)
def verb(x):
    y = x.copy()
    for d, g in ((1557, .35), (2203, .3), (3307, .25), (4801, .2)):
        y[d:] += x[:-d] * g
    return y
L, Rr = verb(L), verb(Rr)
fade = np.interp(t, [0, 0.3, TOT - 2.5, TOT], [0, 1, 1, 0])
music = np.stack([L * fade, Rr * fade], 1)

# ------------------------------------------------------------- sfx
sfx = np.zeros((N, 2))
def add(sig, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if sig.ndim == 1: sig = np.stack([sig * (1 - pan) , sig * (1 + pan)], 1) * 0.7
    e = min(N, i + len(sig))
    sfx[i:e] += sig[:e - i] * g
def whoosh(d=0.7):
    x = rng.standard_normal(int(d * SR)); tx = tt(d)
    env = np.sin(np.pi * np.clip(tx / d, 0, 1)) ** 2
    lo_ = bp(x, 300, 1200); hi_ = bp(x, 1500, 6000)
    m = tx / d
    y = (lo_ * (1 - m) + hi_ * m) * env
    return np.stack([y * (0.6 + 0.4 * m), y * (1 - 0.4 * m)], 1)
def boom(d=1.6):
    tx = tt(d)
    f = 30 + 70 * np.exp(-tx * 6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-tx * 2.2) + 0.4 * lp(rng.standard_normal(len(tx)), 200) * np.exp(-tx * 8)
    y[:200] += rng.standard_normal(200) * np.linspace(1, 0, 200) * 0.6
    return y
def pop():
    tx = tt(0.12); f = 500 + 900 * (tx / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tx * 35)
def tick_():
    tx = tt(0.02); return np.sin(2 * np.pi * 2400 * tx) * np.exp(-tx * 250)
def stampsnd():
    tx = tt(0.35)
    return np.sin(2 * np.pi * 110 * tx) * np.exp(-tx * 18) + lp(rng.standard_normal(len(tx)), 2500) * np.exp(-tx * 30) * 0.8
def blip():
    tx = tt(0.35); return (np.sin(2 * np.pi * 1320 * tx) + 0.5 * np.sin(2 * np.pi * 1980 * tx)) * np.exp(-tx * 12) * 0.6
def paper():
    tx = tt(0.45); return bp(rng.standard_normal(len(tx)), 2000, 7000) * np.sin(np.pi * tx / 0.45) ** 2 * 0.8
def hit():
    b = boom(0.7); st = np.concatenate([stampsnd(), np.zeros(len(b))])[:len(b)]
    return b * 0.8 + st * 0.5

add(whoosh(1.6), 0.05, 1.0)
add(hit(), T['hook'], 0.8)
add(boom(), T['f1'], 1.4); add(stampsnd(), T['f1'] + .05, 1.0)
add(whoosh(0.9), T['s2'] - .1)
for k, tt0 in enumerate([6.0, 6.45, 6.9, 7.35]): add(blip(), tt0 + .7, 0.8, pan=(-.3 + .2 * k))
add(whoosh(0.9), T['s3'] - .1)
add(pop(), T['delcy'], 1.0); add(pop(), T['maduro'], 1.0)
add(paper(), T['decree']); add(stampsnd(), T['ind'] + .05, 1.2)
add(whoosh(0.8), T['s4'] - .1)
for x in np.arange(T['c0'], T['c1'], 0.045): add(tick_(), x, 0.7)
add(hit(), T['c1'], 0.6)
add(boom(), T['f2'], 1.4)
add(whoosh(0.6), T['f2'] + .85, 0.7)
add(whoosh(0.9), T['s5'] - .1); add(blip(), T['rodeo'], 0.8)
for x in np.arange(T['fifty'] - .1, T['fifty'] + .4, 0.04): add(tick_(), x, 0.7)
add(pop(), T['romero'], 1.0)
for x in np.arange(T['c182'], T['c182'] + 1.0, 0.04): add(tick_(), x, 0.7)
add(hit(), T['c182'] + 1.0, 0.6)
add(whoosh(0.8), T['s6'] - .1)
add(pop(), T['ramdin'], 1.0); add(pop(), T['clap'], 0.9); add(paper(), T['quote'], 0.8); add(pop(), T['urna'], 0.9)
add(whoosh(0.8), T['s7'] - .1); add(paper(), T['s7'] + .3)
add(hit(), T['qsale'], 0.6); add(hit(), T['qqueda'], 0.7)
add(whoosh(0.8), T['s8'] - .1); add(pop(), T['s8'] + .5, .8)
add(hit(), T['cta'], 0.8); add(pop(), T['cta'] + .35, .8)
add(whoosh(1.0), END - .3, 0.9)

def wav(path, x):
    x = np.asarray(x, np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', path],
                   input=x.tobytes(), check=True)
def loud(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]); P = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
    return I, P

music /= np.abs(music).max(); sfx /= np.abs(sfx).max()
wav(S + '/audio/music_raw.wav', music); wav(S + '/audio/sfx_raw.wav', sfx)
# voice: pure gain to -14 LUFS, padded to END
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + '/assets/voz.mp3', '-ar', str(SR), '-ac', '1', S + '/audio/voice_raw.wav'], check=True)
vI, vP = loud(S + '/audio/voice_raw.wav')
gv = -14 - vI
print('voice', vI, vP, 'gain', gv)
mI, _ = loud(S + '/audio/music_raw.wav'); sI, _ = loud(S + '/audio/sfx_raw.wav')
gm = (-14 - 9) - mI; gs = (-14 - 12) - sI
print('music', mI, gm, 'sfx', sI, gs)
json.dump(dict(gv=gv, gm=gm, gs=gs, vP=vP), open(S + '/audio/gains.json', 'w'))
