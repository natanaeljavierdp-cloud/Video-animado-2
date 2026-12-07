import numpy as np, subprocess
SR=48000; T=25.45
def load(p):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2).copy()
v=load('voz.mp3')[:int(T*SR)]
n=len(v); fo=int(0.08*SR); v[-fo:]*=np.linspace(1,0,fo)[:,None]
vpk=np.abs(v).max(); vrms=np.sqrt((v**2).mean())
t=np.arange(n)/SR; rng=np.random.default_rng(1)
def lp(x,a):  # one-pole lowpass, a in (0,1)
    from scipy.signal import lfilter
    return lfilter([a],[1,-(1-a)],x)
from scipy.signal import butter, sosfilt
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def lpf(x,f): return sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
# --- music: D minor drone pad + low pulse + soft bells
mus=np.zeros(n)
chords=[(0,[73.42,110.0,146.83,174.61]),(6.4,[58.27,116.54,146.83,174.61]),(11.62,[65.41,98.0,130.81,155.56]),(18.1,[73.42,110.0,146.83,185.0]),(20.0,[73.42,110.0,146.83,220.0])]
for i,(st,fr) in enumerate(chords):
    en=chords[i+1][0] if i+1<len(chords) else T
    env=np.clip((t-st+0.6)/0.6,0,1)*np.clip((en+0.6-t)/0.6,0,1)
    for f in fr:
        for d in (-0.6,0.6):
            ph=2*np.pi*f*(1+d/400)*t
            mus+=env*(np.sin(ph)+0.35*np.sin(2*ph)+0.15*np.sin(3*ph))*0.05
mus=lpf(mus,900)
# low pulse (heartbeat-like drum) every ~1.0s
for bt in np.arange(0.0,T-0.5,1.0):
    i0=int(bt*SR); L=int(0.5*SR); tt=np.arange(L)/SR
    k=np.sin(2*np.pi*(50+30*np.exp(-tt*20))*tt)*np.exp(-tt*7)*0.25
    mus[i0:i0+L]+=k[:max(0,min(L,n-i0))]
# bells (high shimmer)
for bt,f in [(0.0,587.3),(3.66,880),(6.4,698.5),(11.62,587.3),(14.6,880),(18.1,1046.5),(20.0,880),(22.0,698.5)]:
    i0=int(bt*SR); L=int(2.5*SR); tt=np.arange(L)/SR
    b=(np.sin(2*np.pi*f*tt)+0.4*np.sin(2*np.pi*f*2.76*tt))*np.exp(-tt*2.2)*0.06
    mus[i0:i0+L]+=b[:max(0,min(L,n-i0))]
mus*=np.clip(t/0.3,0,1)*np.clip((T-t)/1.0,0,1)
mus=mus/np.sqrt((mus**2).mean())*vrms*0.16   # ~ -16 dB below voice
# --- sfx
def place(buf,x,at,peak):
    x=x/np.abs(x).max()*peak; i0=int(at*SR); m=min(len(x),n-i0); buf[i0:i0+m]+=x[:m]
sfx=np.zeros(n); P=vpk*0.30
def boom(L=1.4):
    tt=np.arange(int(L*SR))/SR
    return np.sin(2*np.pi*np.cumsum(38+60*np.exp(-tt*9))/SR)*np.exp(-tt*3.2)+lpf(rng.normal(0,1,len(tt)),180)*np.exp(-tt*12)*0.6
def ceramic():
    L=int(1.0*SR); tt=np.arange(L)/SR; x=np.zeros(L)
    for k in range(14):
        o=int(rng.uniform(0,0.35)*SR); f=rng.uniform(2200,6500); d=rng.uniform(25,60); m=L-o
        x[o:]+=np.sin(2*np.pi*f*tt[:m])*np.exp(-tt[:m]*d)*rng.uniform(0.3,1)
    x+=bp(rng.normal(0,1,L),1500,9000)*np.exp(-tt*9)*0.6
    return x
def whoosh(L=0.9):
    N=int(L*SR); tt=np.arange(N)/SR; x=rng.normal(0,1,N); env=np.sin(np.pi*tt/L)**2
    lo=lpf(bp(x,300,5000),600); hi=bp(x,1500,5000)
    return (lo*(1-env)+hi*env)*env
def page():
    N=int(0.6*SR); tt=np.arange(N)/SR; x=bp(rng.normal(0,1,N),900,7000)
    env=np.exp(-((tt-0.18)/0.09)**2)+0.4*np.exp(-((tt-0.38)/0.04)**2)
    return x*env*(1+0.5*np.sign(np.sin(2*np.pi*35*tt)))
place(sfx,boom(),2.96,P); place(sfx,ceramic(),3.26,P*0.8)
place(sfx,whoosh(),3.4,P*0.8); place(sfx,page(),6.2,P*0.8)
place(sfx,boom(),10.08,P); place(sfx,whoosh(0.6),11.4,P*0.5); place(sfx,whoosh(0.7),14.3,P*0.6)
place(sfx,boom(1.0),16.14,P*0.6); place(sfx,whoosh(0.6),17.85,P*0.5); place(sfx,page(),19.75,P*0.8); place(sfx,page(),21.85,P*0.5)
mixd=v+(mus+sfx)[:,None]
pk=np.abs(mixd).max(); mixd*=0.95/pk if pk>0.95 else 1
mixd.astype(np.float32).tofile('mix.f32')
print('voz pico',vpk,'sfx pico',np.abs(sfx).max(),'ratio',np.abs(sfx).max()/vpk)
