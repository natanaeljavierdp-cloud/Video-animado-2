import numpy as np, json, wave, sys
SR=44100
rng=np.random.default_rng(7)
def fftfilt(x,lo=None,hi=None):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); g=np.ones_like(f)
    if hi: g*=1/np.sqrt(1+(f/hi)**4)
    if lo: g*=1/np.sqrt(1+(lo/np.maximum(f,1e-3))**4)
    return np.fft.irfft(X*g,len(x))
def env(n,a,d):
    t=np.arange(n)/SR; e=np.exp(-t/d); na=int(a*SR)
    if na>0: e[:na]*=np.linspace(0,1,na)
    return e
def write(name,x):
    x=np.clip(x,-1,1); 
    if x.ndim==1: x=np.stack([x,x],1)
    with wave.open(name,'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
def m2f(m): return 440*2**((m-69)/12)

# ---------- MUSIC ----------
def music(dur):
    bpm=116; beat=60/bpm; N=int(dur*SR); L=np.zeros(N); R=np.zeros(N)
    # progression C G Am F  (2 beats? -> 4 beats each)
    chords=[[48,52,55,60,64],[43,50,55,59,62],[45,52,57,60,64],[41,48,53,57,60]]
    roots=[36,43,45,41]
    nb=int(dur/beat)+1
    side=np.ones(N)
    def add(buf,sig,t0,gain=1.0):
        i=int(t0*SR)
        if i>=N: return
        n=min(len(sig),N-i); buf[i:i+n]+=sig[:n]*gain
    # kick
    kl=int(0.35*SR); tk=np.arange(kl)/SR
    f=45+90*np.exp(-tk/0.04); kick=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tk/0.12)
    kick+=0.3*np.sin(2*np.pi*np.cumsum(f*2)/SR)*np.exp(-tk/0.02)
    clapn=fftfilt(rng.standard_normal(int(0.25*SR)),900,5000)*env(int(0.25*SR),0.001,0.07); clapn/=np.abs(clapn).max()
    hat=fftfilt(rng.standard_normal(int(0.06*SR)),7000,None)*env(int(0.06*SR),0.0005,0.015); hat/=np.abs(hat).max()
    for b in range(nb):
        t=b*beat
        add(L,kick,t,0.55);add(R,kick,t,0.55)
        d=np.ones(int(beat*SR)); dl=len(d); tt=np.arange(dl)/SR; d=1-0.6*np.exp(-tt/0.12)
        i=int(t*SR); n=min(dl,N-i)
        if n>0: side[i:i+n]=np.minimum(side[i:i+n],d[:n])
        if b%2==1: add(L,clapn,t,0.22);add(R,clapn,t,0.22)
        add(L,hat,t+beat/2,0.10);add(R,hat,t+beat/2,0.13)
        add(L,hat,t+beat*0.75,0.04);add(R,hat,t+beat*0.25,0.04)
    music_l=np.zeros(N); music_r=np.zeros(N)
    for b in range(nb):
        bar=b//4; ch=chords[bar%4]; t=b*beat
        # bass 8ths
        for k in range(2):
            n=int(beat/2*SR*0.9); tt=np.arange(n)/SR; fr=m2f(roots[bar%4])
            s=np.sin(2*np.pi*fr*tt)+0.3*np.sin(4*np.pi*fr*tt); s*=env(n,0.005,0.25)
            add(music_l,s,t+k*beat/2,0.22);add(music_r,s,t+k*beat/2,0.22)
        # pluck arpeggio 16ths
        for k in range(4):
            note=ch[(b*4+k)%len(ch)]+12
            n=int(0.4*SR); tt=np.arange(n)/SR; fr=m2f(note)
            s=(np.sin(2*np.pi*fr*tt)+0.4*np.sin(4*np.pi*fr*tt)*np.exp(-tt/0.05)+0.15*np.sin(6*np.pi*fr*tt)*np.exp(-tt/0.03))*env(n,0.002,0.12)
            pan=0.5+0.3*np.sin(b*1.3+k)
            add(music_l,s,t+k*beat/4,0.10*(1-pan)*2);add(music_r,s,t+k*beat/4,0.10*pan*2)
        # pad per bar
        if b%4==0:
            n=int(4*beat*SR); tt=np.arange(n)/SR; s=np.zeros(n)
            for m in ch[:4]:
                for det in (-0.08,0.08):
                    fr=m2f(m+12)*(1+det/100*3); ph=(fr*tt)%1; s+=(2*ph-1)
            s=fftfilt(s,None,1800)*np.minimum(1,np.minimum(tt/0.3,(tt[-1]-tt+0.01)/0.3))
            s/=np.abs(s).max()
            add(music_l,s,t,0.10);add(music_r,np.roll(s,300),t,0.10)
    L+=music_l*side; R+=music_r*side
    x=np.stack([L,R],1); x/=np.abs(x).max(); return x*0.9

# ---------- SFX ----------
def whoosh():
    n=int(0.45*SR); tt=np.arange(n)/SR; x=rng.standard_normal(n)
    # sweeping bandpass via chunks
    out=np.zeros(n); seg=2048
    for i in range(0,n,seg//2):
        c=x[i:i+seg]; 
        if len(c)<64: break
        p=i/n; fc=400+5000*np.sin(np.pi*p)**2
        y=fftfilt(c*np.hanning(len(c)),fc*0.5,fc*1.5); out[i:i+len(c)]+=y
    e=np.sin(np.pi*np.clip(tt/0.45,0,1))**2; out*=e; return out/np.abs(out).max()*0.8
def tick():
    n=int(0.04*SR); tt=np.arange(n)/SR
    s=np.sin(2*np.pi*2400*tt)*np.exp(-tt/0.006)+0.5*fftfilt(rng.standard_normal(n),3000,None)*np.exp(-tt/0.003)
    return s/np.abs(s).max()*0.6
def pop():
    n=int(0.15*SR); tt=np.arange(n)/SR; f=900*np.exp(-tt/0.03)+300
    s=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/0.05); return s/np.abs(s).max()*0.8
def register():
    n=int(1.2*SR); tt=np.arange(n)/SR; s=np.zeros(n)
    # mechanical "ka" clunk
    c=fftfilt(rng.standard_normal(int(0.08*SR)),200,3000)*env(int(0.08*SR),0.001,0.02); s[:len(c)]+=c/np.abs(c).max()*0.7
    # drawer slide
    i=int(0.05*SR); d=fftfilt(rng.standard_normal(int(0.12*SR)),1500,6000)*env(int(0.12*SR),0.01,0.05); s[i:i+len(d)]+=d/np.abs(d).max()*0.3
    # "ching" bell
    i=int(0.12*SR); m=n-i; tb=np.arange(m)/SR; b=np.zeros(m)
    for fr,a,dc in [(2093,1,0.5),(2637,0.7,0.4),(3136,0.5,0.35),(4186,0.35,0.25),(5274,0.2,0.2)]:
        b+=a*np.sin(2*np.pi*fr*tb)*np.exp(-tb/dc)
    s[i:]+=b/np.abs(b).max()*0.8
    return s/np.abs(s).max()*0.9
def flash():
    n=int(0.6*SR); tt=np.arange(n)/SR
    s=fftfilt(rng.standard_normal(n),80,8000)*np.exp(-tt/0.15)+0.6*np.sin(2*np.pi*55*tt)*np.exp(-tt/0.25)
    return s/np.abs(s).max()*0.8

if __name__=='__main__':
    out=sys.argv[1]
    write(out+'/music.wav',music(62.0))
    for nme,f in [('whoosh',whoosh),('tick',tick),('pop',pop),('register',register),('flash',flash)]:
        write(f'{out}/{nme}.wav',f())
