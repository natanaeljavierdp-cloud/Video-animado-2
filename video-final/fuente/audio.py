import numpy as np, wave
SR=44100; DUR=59.1+4.5; N=int(SR*DUR)
rng=np.random.default_rng(1)
def wav(name,x):
    x=np.clip(x,-1,1); d=(x*32767).astype(np.int16)
    with wave.open(name,'w') as w: w.setnchannels(2 if x.ndim==2 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
def midi(m): return 440*2**((m-69)/12)
def lowpass(x,fc):  # one-pole via FFT-free recursion (vectorised by blocks not needed for short)
    a=np.exp(-2*np.pi*fc/SR); y=np.zeros_like(x); p=0.0
    for i in range(len(x)): p=(1-a)*x[i]+a*p; y[i]=p
    return y
def fft_band(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); X[(f<lo)|(f>hi)]=0; return np.fft.irfft(X,len(x))
# ---------------- music ----------------
L=np.zeros(N); R=np.zeros(N)
def piano(t0,m,vel,pan=0.0,dur=3.0):
    f=midi(m); n=int(dur*SR); t=np.arange(n)/SR
    s=np.zeros(n)
    for h,amp in [(1,1),(2,.45),(3,.22),(4,.12),(5,.06),(6,.03)]:
        fh=f*h*(1+0.0004*h*h)
        s+=amp*np.sin(2*np.pi*fh*t)*np.exp(-t*(1.2+0.9*h))
    s*=np.minimum(1,t/0.006)*vel
    i=int(t0*SR); j=min(N,i+n)
    if j<=i: return
    L[i:j]+=s[:j-i]*(1-pan)*0.5; R[i:j]+=s[:j-i]*(1+pan)*0.5
bpm=72; beat=60/bpm; bar=4*beat
# I - vi - IV - V  in C, then IV-V-I variants
prog=[[48,[60,64,67,72]],[45,[57,60,64,69]],[41,[57,60,65,69]],[43,[55,59,62,67]],
      [48,[60,64,67,72]],[40,[55,59,64,67]],[41,[57,60,65,69]],[43,[55,59,62,65]]]
nb=int(DUR/bar)+1
pads=[]
for b in range(nb):
    root,ch=prog[b%len(prog)]; t0=b*bar
    piano(t0,root,0.55,-0.2,4.0); piano(t0,root+12,0.25,-0.2,4.0)
    pat=[0,1,2,3,2,1,2,3]
    for k,ix in enumerate(pat):
        piano(t0+k*beat/2,ch[ix]+(12 if (b%2 and k==7) else 0),0.30 if k%2 else 0.38,0.25,2.5)
    if b%2==1: piano(t0+bar-beat/2,ch[3]+12,0.18,0.4,3)  # sparkle
    pads.append((t0,root,ch))
# strings pad
t=np.arange(N)/SR
pad=np.zeros(N)
for t0,root,ch in pads:
    i=int(t0*SR); n=int((bar+0.8)*SR); j=min(N,i+n); tt=np.arange(j-i)/SR
    env=np.minimum(1,tt/1.2)*np.minimum(1,np.maximum(0,(bar+0.8-tt)/1.0))
    s=np.zeros(j-i)
    for m in [root+12]+ch[:3]:
        for det in (-0.12,0.0,0.12):
            f=midi(m)*2**(det/12)
            ph=2*np.pi*f*tt+0.003*f*np.sin(2*np.pi*5*tt)/5
            s+= (np.sin(ph)+0.3*np.sin(2*ph)+0.12*np.sin(3*ph))
    pad[i:j]+=s*env*0.012
pad=lowpass(pad,1800) if False else pad
music=np.stack([L+pad*0.9,R+pad*1.1],1)
# intro swell in, gentle fade out across closing clip
gain=np.minimum(1,t/1.5)*np.clip((DUR-t)/3.5,0,1)
# dip a bit under voice-dense moments? keep constant; boost slightly in closing
gain*=np.where(t>59.1,1.6,1.0)
music*=gain[:,None]
music/=np.abs(music).max()
# ---------------- sfx ----------------
sfx=np.zeros((N,2))
def add(t0,x,g=1.0,pan=0.0):
    i=int(t0*SR); j=min(N,i+len(x))
    if j<=i: return
    sfx[i:j,0]+=x[:j-i]*g*(1-pan); sfx[i:j,1]+=x[:j-i]*g*(1+pan)
def whoosh(d=0.7):
    n=int(d*SR); x=rng.standard_normal(n); tt=np.arange(n)/SR
    # time-varying band: crossfade between bands
    lo=fft_band(x,300,1200); hi=fft_band(x,1200,5000)
    p=tt/d; env=np.sin(np.pi*p)**2
    return (lo*(1-p)+hi*p)*env
def clink():
    n=int(0.25*SR); tt=np.arange(n)/SR; s=np.zeros(n)
    for f,a in [(2150,1),(3420,.7),(5230,.5),(6980,.3)]:
        f*=1+rng.uniform(-.06,.06); s+=a*np.sin(2*np.pi*f*tt)*np.exp(-tt*(28+f/400))
    return s*np.minimum(1,tt/0.001)
def chains(t0,dur=0.7,cnt=6,g=0.18):
    for k in range(cnt): add(t0+rng.uniform(0,dur),clink(),g*rng.uniform(.5,1),rng.uniform(-.4,.4))
def pen(t0,dur,g=0.06):
    n=int(dur*SR); tt=np.arange(n)/SR; x=fft_band(rng.standard_normal(n),2500,9000)
    strokes=np.clip(np.sin(2*np.pi*5.5*tt+np.sin(2*np.pi*1.3*tt)*2),0,1)**1.5
    env=np.minimum(1,tt/0.1)*np.minimum(1,(dur-tt)/0.2)
    add(t0,x*strokes*env/np.abs(x).max(),g,0.3)
def chime(t0,m,g=0.12):
    n=int(2.5*SR); tt=np.arange(n)/SR; s=np.zeros(n)
    for h,a in [(1,1),(2.76,.4),(5.4,.2)]: s+=a*np.sin(2*np.pi*midi(m)*h*tt)*np.exp(-tt*(2.5+h))
    add(t0,s*np.minimum(1,tt/0.003),g)
def thump(t0,g=0.25):
    n=int(0.3*SR); tt=np.arange(n)/SR; s=np.sin(2*np.pi*(90-60*tt)*tt)*np.exp(-tt*18); add(t0,s,g)
for tb in [9.3,15.0,21.55,28.62,37.45,48.7,59.1]: add(tb-0.4,whoosh(0.75),0.10)
chime(9.44,84,0.07); chime(9.44,91,0.04)
chains(15.25,0.6,5,0.10); chains(18.1,0.8,8,0.16); chains(19.3,0.5,4,0.09)
pen(15.7,1.8); pen(19.5,1.9)
thump(31.65,0.22)
chime(31.9,88,0.05); chime(32.1,93,0.035)

# strike-through swish
add(43.4,fft_band(rng.standard_normal(int(0.6*SR)),1500,6000)*np.sin(np.pi*np.arange(int(0.6*SR))/(0.6*SR))**2,0.05)
chime(45.25,84,0.06); chime(45.25,88,0.04)
# rain ambience
n=int((59.1-48.4)*SR); tt=np.arange(n)/SR
rain=fft_band(rng.standard_normal(n),800,7000); rain/=np.abs(rain).max()
rain*=np.minimum(1,tt/1.0)*np.clip((tt[-1]-tt)/1.5,0,1)*(1-0.5*np.minimum(1,np.maximum(0,tt-1.2)/1.5))
add(48.4,rain,0.035)
chime(50.6,79,0.06); chime(50.65,86,0.04)
wav('music.wav',music*0.9); wav('sfx.wav',sfx)
print('ok',np.abs(sfx).max())
