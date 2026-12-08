import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy import signal
SR = 48000; DUR = 10.0; N = int(SR*DUR)
t = np.arange(N)/SR
rng = np.random.default_rng(3)
D = '/tmp/claude-0/s/878728572083/scratchpad/pd21b/audio/'
def env(a, d, s, r, length, sus_t):
    e = np.zeros(length); n = np.arange(length)/SR
    e = np.where(n < a, n/a, np.where(n < a+d, 1-(1-s)*(n-a)/d, s))
    rel = n > sus_t
    e[rel] *= np.exp(-(n[rel]-sus_t)/r)
    return e
def midi(m): return 440*2**((m-69)/12)
def lp(x, fc, order=2):
    b, a = signal.butter(order, fc/(SR/2)); return signal.lfilter(b, a, x)
def hp(x, fc, order=2):
    b, a = signal.butter(order, fc/(SR/2), 'high'); return signal.lfilter(b, a, x)
def reverb(x, secs=2.2, mix=0.3):
    L = int(SR*secs); n = np.arange(L)/SR
    irL = rng.normal(0, 1, L)*np.exp(-n*3.2/secs*2); irR = rng.normal(0, 1, L)*np.exp(-n*3.2/secs*2)
    irL = lp(irL, 6000); irR = lp(irR, 6000)
    wl = signal.fftconvolve(x[:, 0], irL)[:len(x)]; wr = signal.fftconvolve(x[:, 1], irR)[:len(x)]
    w = np.stack([wl, wr], 1); w /= np.max(np.abs(w))+1e-9; w *= np.max(np.abs(x))
    return x*(1-mix) + w*mix
def stereo(x, pan=0.0):
    return np.stack([x*np.cos((pan+1)*np.pi/4), x*np.sin((pan+1)*np.pi/4)], 1)

# ---------------- MUSIC (Dm - Bb - F - C , 100 bpm) ----------------
bpm = 100; beat = 60/bpm
music = np.zeros((N, 2))
chords = [[53, 57, 60, 64], [45, 52, 55, 60], [50, 53, 57, 60], [43, 50, 55, 59]]   # Fmaj7 Am7 Dm7 G
bar = beat*4
# pad: detuned saws, lowpassed, slow attack
pad = np.zeros(N)
for ci in range(4):
    st = ci*bar*0.625*2  # chord every 2.5 s
    st = ci*2.5; ln = int(3.2*SR); i0 = int(st*SR); i1 = min(N, i0+ln)
    tt = np.arange(i1-i0)/SR
    sig = np.zeros(i1-i0)
    for m in chords[ci]:
        for det in (-0.08, 0.0, 0.08):
            f = midi(m+det)
            sig += signal.sawtooth(2*np.pi*f*tt + rng.random()*6)
    sig = lp(sig, 1400, 2)
    e = np.minimum(1, tt/0.7) * np.where(tt > 2.5, np.exp(-(tt-2.5)/0.35), 1)
    pad[i0:i1] += sig*e*0.05
music += stereo(pad, -0.15)*0.6 + stereo(np.roll(pad, 300), 0.15)*0.6
# sub bass pulse on 8ths
bass = np.zeros(N)
roots = [41, 33, 38, 31]
step = beat/2
k = 0; tm = 0.0
while tm < DUR:
    ci = min(3, int(tm/2.5)); f = midi(roots[ci])
    i0 = int(tm*SR); ln = int(step*0.9*SR); i1 = min(N, i0+ln); tt = np.arange(i1-i0)/SR
    vel = 0.6 if k % 2 else 1.0
    if 5.5 < tm < 8.0: vel *= 0.5
    bass[i0:i1] += np.sin(2*np.pi*f*tt) * np.exp(-tt*5) * np.minimum(1, tt/0.005)*vel
    tm += step; k += 1
music += stereo(lp(bass, 400)*0.35)
# arpeggio pluck 16ths
arp = np.zeros(N)
tm = 1.2; k = 0
while tm < DUR-0.1:
    ci = min(3, int(tm/2.5)); notes = chords[ci]
    m = notes[[0, 1, 2, 3, 2, 1][k % 6]] + 12
    i0 = int(tm*SR); ln = int(0.35*SR); i1 = min(N, i0+ln); tt = np.arange(i1-i0)/SR
    sq = signal.square(2*np.pi*midi(m)*tt, 0.3)*0.5 + np.sin(2*np.pi*midi(m)*tt)
    sq = lp(sq, 2500)
    g = 0.5 if 6.4 < tm < 7.95 else 1.0   # softer in slow motion
    arp[i0:i1] += sq*np.exp(-tt*9)*0.06*g
    tm += beat/4; k += 1
arpst = np.stack([arp, np.roll(arp, int(SR*beat*0.75))*0.5], 1)
music += arpst
# soft kick + hat from 2.5s
kick = np.zeros(N); hat = np.zeros(N)
tm = 2.4
while tm < DUR:
    if not (6.4 < tm < 8.2):
        i0 = int(tm*SR); ln = int(0.4*SR); i1 = min(N, i0+ln); tt = np.arange(i1-i0)/SR
        f = 45 + 90*np.exp(-tt*28)
        kick[i0:i1] += np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9)*0.5
        ih = int((tm+beat/2)*SR); lh = int(0.06*SR)
        if ih+lh < N:
            hat[ih:ih+lh] += hp(rng.normal(0, 1, lh), 7000)*np.exp(-np.arange(lh)/SR*60)*0.06
    tm += beat
music += stereo(kick) + stereo(hat, 0.3)
# riser into the pop (7.2 -> 8.25) and impact at 8.25
i0, i1 = int(7.0*SR), int(8.2*SR); tt = np.arange(i1-i0)/SR
rs = rng.normal(0, 1, i1-i0); fc = 300 + 5000*(tt/tt[-1])**2
y = np.zeros_like(rs); zi = None
for j in range(0, len(rs), 1024):
    b, a = signal.butter(2, min(0.95, fc[j]/(SR/2)), 'low')
    y[j:j+1024], zi = signal.lfilter(b, a, rs[j:j+1024], zi=zi if zi is not None else signal.lfilter_zi(b, a)*0)
music[i0:i1] += stereo(y*(tt/tt[-1])**2*0.08)
i0 = int(8.2*SR); tt = np.arange(N-i0)/SR
music[i0:] += stereo(np.sin(2*np.pi*midi(41)*tt)*np.exp(-tt*2.2)*0.4 + lp(rng.normal(0, 1, N-i0), 3000)*np.exp(-tt*6)*0.05)
music = reverb(music, 2.0, 0.25)
# fades
fi = np.minimum(1, t/0.4); fo = np.clip((DUR-t)/0.6, 0, 1)
music *= (fi*fo)[:, None]

# ---------------- SFX ----------------
def whoosh(start, dur, f0, f1, pan0=-0.5, pan1=0.5, amp=1.0):
    i0 = int(start*SR); n = int(dur*SR); i1 = min(N, i0+n); n = i1-i0
    x = rng.normal(0, 1, n); tt = np.arange(n)/n
    fc = f0*(f1/f0)**tt
    y = np.zeros(n); zi = None
    for j in range(0, n, 512):
        f = fc[j]; bw = f*0.6
        b, a = signal.butter(2, [max(30, f-bw/2)/(SR/2), min(0.95*SR/2, f+bw/2)/(SR/2)], 'band')
        if zi is None: zi = np.zeros(max(len(a), len(b))-1)
        y[j:j+512], zi = signal.lfilter(b, a, x[j:j+512], zi=zi)
    e = np.sin(np.pi*tt)**1.5
    out = np.zeros((N, 2)); pan = pan0+(pan1-pan0)*tt
    out[i0:i1, 0] = y*e*np.cos((pan+1)*np.pi/4)*amp; out[i0:i1, 1] = y*e*np.sin((pan+1)*np.pi/4)*amp
    return out
sfx = np.zeros((N, 2))
def click(tc, amp=1.0, fq=2500, pan=0.0):
    i0 = int(tc*SR); n = int(0.03*SR); tt = np.arange(n)/SR
    x = hp(rng.normal(0, 1, n), fq)*np.exp(-tt*260) + np.sin(2*np.pi*1800*tt)*np.exp(-tt*300)*0.6
    sfx[i0:i0+n] += stereo(x*amp, pan)
for tc, pan in ((0.2, -0.5), (0.35, 0.5), (0.5, 0.5), (0.65, 0.5), (0.8, 0.0)):   # panels slide in
    click(tc, 0.9, 2500, pan)
for tc in (3.3, 4.75, 6.0, 6.45, 6.8):                                          # labels
    click(tc, 0.6, 3500, 0.2)
click(2.9, 0.8, 1200, -0.3); click(3.1, 0.6, 1500, -0.4)                        # rack door / panel
sfx += whoosh(0.15, 1.0, 800, 2500, -0.6, 0.6, 0.35)                            # panels entering
sfx += whoosh(4.5, 0.9, 500, 1400, -0.2, 0.2, 0.4)                              # server slides out
sfx += whoosh(5.5, 1.9, 2400, 300, -0.3, 0.4, 1.0)                              # explode (slow)
sfx += whoosh(7.9, 0.35, 400, 2200, 0.3, -0.3, 0.6)                             # snap back
hum = np.zeros(N)
for f, a in ((60, 1.0), (120, 0.6), (180, 0.25), (240, 0.15)):
    hum += np.sin(2*np.pi*f*t)*a
fan = lp(hp(rng.normal(0, 1, N), 200), 1800)*0.6
humenv = np.clip(t/1.0, 0, 1)*np.clip((DUR-t)/0.6, 0, 1)*(0.7+0.5*np.clip((t-2.5)/2.0, 0, 1))
sfx += stereo((hum*0.08 + fan*0.25)*humenv)
i0 = int(8.2*SR); n = int(0.25*SR); tt = np.arange(n)/SR
f = 900*np.exp(-tt*25) + 160
pop = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*28)*1.6 + hp(rng.normal(0, 1, n), 3000)*np.exp(-tt*200)*0.5
sfx[i0:i0+n] += stereo(pop)
for k in range(18):                                                             # dots lighting up
    ts = 8.2 + k*0.012; i0 = int(ts*SR); n = int(0.12*SR); tt = np.arange(n)/SR
    sfx[i0:i0+n] += stereo(np.sin(2*np.pi*midi(84+[0, 4, 7, 12][k % 4])*tt)*np.exp(-tt*30)*0.08, (k/17)*2-1)
sfx = reverb(sfx, 1.2, 0.18)

# ---------------- loudness ----------------
meter = pyln.Meter(SR)
lm = meter.integrated_loudness(music); music *= 10**((-16 - lm)/20)
ls = meter.integrated_loudness(sfx); sfx *= 10**((-26 - ls)/20)
print('music', meter.integrated_loudness(music), 'sfx', meter.integrated_loudness(sfx))
mix = music + sfx
pk = np.max(np.abs(mix))
lim = 10**(-1.5/20)
if pk > lim:   # soft limiter
    mix = np.tanh(mix/lim)*lim
print('mix', meter.integrated_loudness(mix), 'peak dB', 20*np.log10(np.max(np.abs(mix))))
sf.write(D+'mix.wav', mix.astype(np.float32), SR, subtype='FLOAT')
sf.write(D+'music.wav', music.astype(np.float32), SR, subtype='FLOAT')
