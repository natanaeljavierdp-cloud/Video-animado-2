import numpy as np, subprocess, sys
from scipy import signal
SR = 48000
D = sys.argv[1]
TOTAL = 78.625
rng = np.random.default_rng(7)
def load(p):
    r = subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac','1','-f','f32le','-'],capture_output=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)
voice = load(f'{D}/voz.mp3')
vpk = np.max(np.abs(voice))
vr = np.sqrt(np.mean(voice[voice**2>1e-4]**2))
N = int(TOTAL*SR); t = np.arange(N)/SR
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o,[lo,hi],'band',fs=SR,output='sos'), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o,f,'low',fs=SR,output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o,f,'high',fs=SR,output='sos'), x)
def reverb(x, sec=3.5, mix=0.45):
    n = int(sec*SR); ir = rng.standard_normal(n)*np.exp(-np.arange(n)/SR*3.2/ (sec/3.5)); ir = lp(ir, 5000)
    ir /= np.sqrt(np.sum(ir**2))
    w = signal.fftconvolve(x, ir)[:len(x)]
    return (1-mix)*x + mix*w*0.6
# ---------------- MUSIC ----------------
def note(n): return 440*2**((n-69)/12)
def saw_pad(freq, dur, att=1.5, rel=2.0):
    n = int(dur*SR); tt = np.arange(n)/SR; y = np.zeros(n)
    for det in (-0.12, 0, 0.11):
        f = freq*2**(det/12)
        ph = rng.random()
        for k in range(1, 9): y += np.sin(2*np.pi*(f*k*tt+ph*k))/k
    env = np.minimum(1, tt/att)*np.minimum(1, (dur-tt)/rel).clip(0)
    return y*env/3
music = np.zeros(N)
# chord progression D minor, 6s per chord
prog = [[50,57,62,65],[46,53,58,62],[48,55,60,64],[45,52,57,61],[50,57,62,65],[43,50,55,58],[46,53,58,62],[45,52,57,64]]
cd = 6.0; i = 0; s0 = 0.0
while s0 < TOTAL:
    ch = prog[i % len(prog)]; dur = min(cd+2.0, TOTAL-s0+0.01)
    st = int(s0*SR)
    for n_ in ch:
        y = saw_pad(note(n_), dur); e = min(N, st+len(y)); music[st:e] += y[:e-st]*0.25
    s0 += cd; i += 1
music = lp(music, 1400, 4)
# drone D1/D2
music += 0.35*np.sin(2*np.pi*note(38)*t)*(0.7+0.3*np.sin(2*np.pi*0.07*t)) + 0.2*np.sin(2*np.pi*note(26)*t)
# soft taiko pulses (epic) every 2 beats at 72bpm in some sections
def drum(d=1.2):
    n=int(d*SR); tt=np.arange(n)/SR; f=70*np.exp(-tt*3)+42
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*4.5) + 0.3*lp(rng.standard_normal(n),300)*np.exp(-tt*20)
dr = drum()
beat = 60/72
for k in np.arange(0, TOTAL, beat*2):
    if 22 < k < 41 or 48.5 < k < 63.5:
        st = int(k*SR); e = min(N, st+len(dr)); music[st:e] += dr[:e-st]*0.5
# high shimmer
sh = bp(rng.standard_normal(N), 3000, 7000)*0.05*(0.5+0.5*np.sin(2*np.pi*0.11*t))
music += sh
music = reverb(music, 4.0, 0.5)
# envelope: base, swell timeline, duck question, fade end
def seg(x, pts):
    xs, ys = zip(*pts); return np.interp(x, xs, ys)
menv = seg(t, [(0,0.0),(0.4,0.85),(48,0.9),(50,1.35),(55,1.35),(57,1.0),(64,1.0),(65,0.55),(68.8,0.55),(69.5,0.9),(74.1,0.9),(78.6,0.0)])
music *= menv
vr = np.sqrt(np.mean(voice[voice**2>1e-4]**2))
mr = np.sqrt(np.mean(music[int(5*SR):int(45*SR)]**2))
music *= (0.13*vr)/mr   # music ~ -18 dB under voice
# ---------------- SFX ----------------
def env_ad(n, a, d):
    tt=np.arange(n)/SR; return np.minimum(1,tt/a)*np.exp(-np.maximum(0,tt-a)/d)
def page():
    n=int(0.6*SR); tt=np.arange(n)/SR
    x=bp(rng.standard_normal(n),900,6000)*(0.6+0.4*np.sin(2*np.pi*28*tt)**2)
    e=np.sin(np.pi*np.clip(tt/0.5,0,1))**1.5
    return x*e + 0.6*bp(rng.standard_normal(n),200,1200)*env_ad(n,0.005,0.04)*(tt>0.42)
def whoosh(d=0.9):
    n=int(d*SR); tt=np.arange(n)/SR; x=rng.standard_normal(n); y=np.zeros(n)
    for k in range(0,n,2400):
        fc=300+3000*np.sin(np.pi*min(1,k/n))**2; seg_=x[k:k+2400]
        y[k:k+2400]=bp(seg_, max(80,fc*0.5), min(16000,fc*1.6))
    return lp(y,8000)*np.sin(np.pi*tt/d)**2
def boom():
    n=int(2.2*SR); tt=np.arange(n)/SR; f=58*np.exp(-tt*1.2)+32
    y=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*1.6)
    y+=0.5*lp(rng.standard_normal(n),180)*np.exp(-tt*8)
    return reverb(y,2.5,0.3)
def shimmer():
    n=int(1.6*SR); tt=np.arange(n)/SR; y=np.zeros(n)
    for k in range(9):
        f=rng.uniform(2500,7500); st=rng.uniform(0,0.35)
        y+=np.sin(2*np.pi*f*tt)*np.exp(-np.maximum(0,tt-st)*5)*(tt>st)*rng.uniform(.4,1)
    return reverb(y*np.minimum(1,tt/0.02),1.5,0.4)
def crack():
    n=int(1.0*SR); y=np.zeros(n)
    for k in range(40):
        st=int(rng.uniform(0,0.7)**1.5*SR); m=int(0.02*SR)
        if st+m<n: y[st:st+m]+=rng.standard_normal(m)*np.exp(-np.arange(m)/SR*300)*rng.uniform(.3,1)
    y=bp(y,600,9000)+0.4*lp(rng.standard_normal(n),900)*env_ad(n,0.01,0.25)
    return y
def tick():
    n=int(0.5*SR); tt=np.arange(n)/SR
    return np.sin(2*np.pi*2200*tt)*np.exp(-tt*14)*0.7+np.sin(2*np.pi*3300*tt)*np.exp(-tt*20)*0.4
sfx = np.zeros(N)
def put(y, at, g=1.0):
    k = int(0.1*SR); st_rms = np.sqrt(np.convolve(y**2, np.ones(k)/k, 'same'))
    y = y/st_rms.max()*0.30*vr*g     # momento más fuerte del efecto = 30% del volumen de la voz (70% por debajo)
    st=int(at*SR); e=min(N,st+len(y)); sfx[st:e]+=y[:e-st]
for a in (1.55,2.22,2.86): put(tick(), a, 0.55)
put(boom(), 7.06); put(boom(), 47.98)
put(whoosh(1.0), 17.9); put(whoosh(0.9), 22.95); put(whoosh(0.8), 54.6); put(whoosh(0.7), 26.9)
for a in (22.6, 40.9, 68.7, 33.0): put(page(), a, 0.9)
for a in (17.55, 30.6, 40.35, 47.1, 67.45, 20.6): put(shimmer(), a, 0.8)
put(crack(), 31.25, 0.9); put(crack(), 32.05, 1.0)
put(whoosh(0.8), 49.5, 0.7); put(shimmer(), 58.4, 0.7)
np.save(f'{D}/sfx.npy', sfx.astype(np.float32))
mix = music + sfx
mix[:len(voice)] += voice
pk = np.max(np.abs(mix))
if pk > 0.97: mix *= 0.97/pk
st = np.stack([mix, mix],1).astype(np.float32)
open(f'{D}/mix.f32','wb').write(st.tobytes())
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i',f'{D}/mix.f32','-c:a','pcm_s24le',f'{D}/mix.wav'],check=True)
print('ok', pk)
