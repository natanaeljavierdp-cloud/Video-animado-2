import numpy as np, wave
SR=44100; TOT=1852/30
n=int(TOT*SR)+SR//10
voice=np.fromfile('voice.raw',dtype=np.float32)
rng=np.random.default_rng(3)
def env(L,a,d):
    t=np.arange(L)/SR; e=np.exp(-t/d); A=int(a*SR); e[:A]*=np.linspace(0,1,A); return e
def piano(f,dur,amp):
    L=int(dur*SR);t=np.arange(L)/SR;s=np.zeros(L)
    for k,(h,a) in enumerate([(1,1),(2,.45),(3,.22),(4,.1),(5,.05)]):
        s+=a*np.sin(2*np.pi*f*h*(1+0.0004*k)*t)*np.exp(-t*(1.2+k*.9))
    return amp*s*env(L,.006,dur)
def bell(f,dur,amp):
    L=int(dur*SR);t=np.arange(L)/SR
    s=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*dk) for r,a,dk in [(1,1,1.6),(2.0,.4,2.4),(2.76,.3,3),(5.4,.12,5),(8.93,.05,7)])
    return amp*s*env(L,.002,dur)
def add(buf,x,t0):
    i=int(t0*SR); j=min(len(buf),i+len(x)); 
    if i<len(buf): buf[i:j]+=x[:j-i]
mid=lambda m:440*2**((m-69)/12)
music=np.zeros(n)
bpm=76;beat=60/bpm
# F major: F - Dm - Bb - C
prog=[[53,57,60,65],[50,57,62,65],[46,58,62,65],[48,55,60,64]]
mel=[[72,69,72,74],[74,72,69,67],[70,69,67,65],[67,69,72,72]]
t=0.0;bar=0
while t<TOT:
    ch=prog[bar%4]
    # bass + pad
    add(music,piano(mid(ch[0]-12),beat*4.2,.35),t)
    pad_L=int(beat*4*SR);tt=np.arange(pad_L)/SR
    pad=sum(np.sin(2*np.pi*mid(m)*tt) for m in ch[1:])*.05*np.minimum(1,tt/.8)*np.minimum(1,(beat*4-tt)/.8)
    add(music,pad,t)
    # arpeggio eighths
    arp=[ch[0],ch[1],ch[2],ch[3],ch[2],ch[1],ch[2],ch[3]]
    for i,m in enumerate(arp): add(music,piano(mid(m),1.6,.16),t+i*beat/2)
    # bell melody every other bar
    if bar%2==1:
        for i,m in enumerate(mel[(bar//2)%4]): add(music,bell(mid(m+12),2.2,.09),t+i*beat)
    t+=beat*4;bar+=1
# simple reverb
ir_L=int(1.8*SR);ir=rng.standard_normal(ir_L)*np.exp(-np.arange(ir_L)/SR*3.2);ir[0]=0
from numpy.fft import rfft,irfft
N2=1<<int(np.ceil(np.log2(n+ir_L)))
wet=irfft(rfft(music,N2)*rfft(ir,N2),N2)[:n]
music=music+wet*.035/np.sqrt(np.mean(ir**2))/50
# fade in/out
fi=int(1.2*SR);music[:fi]*=np.linspace(0,1,fi)
fo_s=int((TOT-3.5)*SR);music[fo_s:]*=np.linspace(1,0,n-fo_s)
music/=np.max(np.abs(music))
# --- SFX ---
sfx=np.zeros(n)
def bp_noise(L,lo,hi):
    x=rng.standard_normal(L);X=np.fft.rfft(x);f=np.fft.rfftfreq(L,1/SR);X[(f<lo)|(f>hi)]=0;return np.fft.irfft(X,L)
def whoosh(dur=.7,amp=.25):
    L=int(dur*SR);t=np.arange(L)/SR;x=rng.standard_normal(L)
    # sweeping one-pole lowpass
    y=np.zeros(L);a=0;fc=300+3500*np.sin(np.pi*t/dur)**2
    alpha=1-np.exp(-2*np.pi*fc/SR)
    for i in range(L): a+=alpha[i]*(x[i]-a); y[i]=a
    return amp*y*np.sin(np.pi*t/dur)**2/np.max(np.abs(y))
def page(amp=.22):
    L=int(.45*SR);t=np.arange(L)/SR;x=bp_noise(L,1500,7000)
    e=np.exp(-((t-.12)/.07)**2)+.5*np.exp(-((t-.28)/.05)**2)
    return amp*x*e/np.max(np.abs(x))
def flip(amp=.18):
    L=int(.12*SR);t=np.arange(L)/SR;x=bp_noise(L,2000,9000)
    return amp*x*np.exp(-t/.025)/np.max(np.abs(x))
def baa(amp=.07,f0=330):
    L=int(.75*SR);t=np.arange(L)/SR
    f=f0*(1+.03*np.sin(2*np.pi*7*t))*(1-.08*t)
    ph=2*np.pi*np.cumsum(f)/SR
    src=sum(np.sin(k*ph)/k for k in range(1,14))
    trem=1+.35*np.sin(2*np.pi*11*t)
    X=np.fft.rfft(src*trem);fr=np.fft.rfftfreq(L,1/SR)
    X*=np.exp(-((fr-750)/220)**2)+.7*np.exp(-((fr-1250)/260)**2)+.2*np.exp(-((fr-2600)/400)**2)
    y=np.fft.irfft(X,L);e=np.minimum(1,t/.06)*np.minimum(1,(.75-t)/.25)
    return amp*y*e/np.max(np.abs(y))
def chime(amp=.12):
    out=np.zeros(int(2.5*SR))
    for i,m in enumerate([84,88,91,96]):
        b=bell(mid(m),2.2,1);s=int(i*.08*SR);out[s:s+len(b)]+=b
    return amp*out/np.max(np.abs(out))
for tt in [4.5,7.62,15.05,24.6,32.25,45.62,57.0]: add(sfx,whoosh(),tt-.35)
for tt in [0.05,7.45,24.4,45.45]: add(sfx,page(),tt)
for tt in [3.24,6.3,7.08,41.46]+[42.9+i*1.3/9 for i in range(9)]+[47.7]: add(sfx,flip(),tt)
for tt,f in [(12.0,330),(14.0,380),(22.0,350),(23.3,300)]: add(sfx,baa(.06,f),tt)
for tt in [26.42,44.26,50.56]: add(sfx,chime(.1),tt)
for tt in [3.24,8.94,20.4,30.64,33.74,37.42]: add(sfx,bell(mid(81),1.2,.06),tt)
v=np.zeros(n);v[:len(voice)]=voice[:n]
# duck music under voice (envelope of voice)
k=int(.3*SR);venv=np.convolve(np.abs(v),np.ones(k)/k,'same');duck=1-.35*np.clip(venv/0.05,0,1)
mix=v*1.0+music*0.07*duck+sfx*0.9
mix/=max(1,np.max(np.abs(mix))/0.95)
pcm=(mix*32767).astype(np.int16)
with wave.open('mix.wav','wb') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())
print(len(pcm)/SR)
