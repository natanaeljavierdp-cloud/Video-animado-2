import numpy as np, json, wave, subprocess
SR=44100; DUR=48.0; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(7)
def midi(m): return 440*2**((m-69)/12)
def onepole(x,fc):
    a=np.exp(-2*np.pi*fc/SR); y=np.empty_like(x); s=0.0
    # vectorized via lfilter-like loop in chunks
    from scipy.signal import lfilter
    return lfilter([1-a],[1,-a],x)
def env_adsr(n,a,r):
    e=np.ones(n); A=int(a*SR); R=int(r*SR)
    e[:A]=np.linspace(0,1,A); e[-R:]*=np.linspace(1,0,R); return e
L=np.zeros(N); Rr=np.zeros(N)
# progresión (D mayor): Dmaj9, Bm9, Gmaj7(#11), A6sus -> 3 s por acorde
prog=[[50,57,62,66,69,76],[47,54,62,66,69,73],[43,55,59,62,66,69],[45,52,57,61,64,71]]
bar=3.0
nb=int(np.ceil(44.0/bar))
for b in range(nb+1):
    ch=prog[b%4] if b<nb else [38,50,57,62,66,69,74]
    st=int(b*bar*SR); ln=int((bar+1.2 if b<nb else 4.0)*SR); ln=min(ln,N-st)
    if ln<=0: break
    tt=np.arange(ln)/SR
    e=env_adsr(ln,1.0,1.4)
    for k,m in enumerate(ch):
        f=midi(m)
        for det,pan in [(-0.12,0.25),(0.12,0.75)]:
            ff=f*2**(det/12/8)
            w=sum(np.sin(2*np.pi*ff*h*tt+rng.uniform(0,6))/h**1.6 for h in range(1,6))
            w*=0.045*e*(1 if m>48 else 1.4)
            L[st:st+ln]+=w*(1-pan); Rr[st:st+ln]+=w*pan
    # bajo
    root=ch[0]-12; f=midi(root); w=0.11*np.sin(2*np.pi*f*tt)*env_adsr(ln,0.4,1.2)
    L[st:st+ln]+=w; Rr[st:st+ln]+=w
    # arpegio de piano (corcheas a 80 bpm = 0.375 s)
    if b<nb and b>=1:
        seq=[ch[2]+12,ch[3]+12,ch[4]+12,ch[3]+12,ch[5]+12,ch[4]+12,ch[3]+12,ch[2]+12]
        for i,m in enumerate(seq):
            s0=int((b*bar+i*0.375)*SR); n=int(1.6*SR); n=min(n,N-s0)
            if n<=0: continue
            tt2=np.arange(n)/SR; f=midi(m)
            p=(np.sin(2*np.pi*f*tt2)+0.35*np.sin(4*np.pi*f*tt2)+0.12*np.sin(6*np.pi*f*tt2))*np.exp(-tt2*3.2)*(1-np.exp(-tt2*400))
            p*=0.05*(0.85+0.3*rng.random()); pan=0.3+0.4*(i%2)
            L[s0:s0+n]+=p*(1-pan); Rr[s0:s0+n]+=p*pan
# reverb (ruido con caída exponencial)
ir_n=int(2.2*SR); ir=rng.standard_normal(ir_n)*np.exp(-np.arange(ir_n)/SR*2.6); ir/=np.sqrt((ir**2).sum())
from scipy.signal import fftconvolve
L=onepole(L,5500); Rr=onepole(Rr,5500)
L=L*0.7+0.5*fftconvolve(L,ir)[:N]; Rr=Rr*0.7+0.5*fftconvolve(Rr,ir[::-1].copy() if False else np.roll(ir,37))[:N]
# entrada y salida
fade=np.clip(t/1.5,0,1)*np.clip((DUR-t)/2.5,0,1)
L*=fade; Rr*=fade
mus=np.stack([L,Rr],1); mus/=np.abs(mus).max()
# ---------- SFX ----------
sfx=np.zeros((N,2))
def add(sig,at,gain,pan=.5):
    s0=int(at*SR); n=min(len(sig),N-s0)
    sfx[s0:s0+n,0]+=sig[:n]*gain*(1-pan)*2*.5+sig[:n]*gain*.25; sfx[s0:s0+n,1]+=sig[:n]*gain*pan*2*.5+sig[:n]*gain*.25
def tap():
    n=int(.08*SR); tt=np.arange(n)/SR
    return (np.sin(2*np.pi*1800*tt)*.5+rng.standard_normal(n)*.5)*np.exp(-tt*90)
def tick():
    n=int(.04*SR); tt=np.arange(n)/SR
    return onepole(rng.standard_normal(n),3500)*np.exp(-tt*160)*3
def whoosh(d=0.9):
    n=int(d*SR); tt=np.arange(n)/SR; x=rng.standard_normal(n)
    from scipy.signal import lfilter
    y=np.zeros(n); fc=300+2500*np.sin(np.pi*tt/d)**2
    a=np.exp(-2*np.pi*fc/SR); s=0
    for i in range(n): s=(1-a[i])*x[i]+a[i]*s; y[i]=s
    return y*np.sin(np.pi*tt/d)**2*2.2
def shimmer():
    n=int(2.0*SR); tt=np.arange(n)/SR
    return sum(np.sin(2*np.pi*midi(m)*tt)*np.exp(-tt*(2+k)) for k,m in enumerate([86,90,93,98,102]))*0.25*(1-np.exp(-tt*200))
def boom():
    n=int(1.5*SR); tt=np.arange(n)/SR
    return np.sin(2*np.pi*(55+40*np.exp(-tt*8))*tt)*np.exp(-tt*3.5)
for at in [6.22,19.36,23.02]: add(tap(),at,.35)
txt='sandovallegal.net'
for i in range(len(txt)): add(tick(),6.55+i*(1.8/len(txt)),.18,.4+.2*(i%2))
for at in [8.75,23.55,32.2,36.1,39.85,43.9]: add(whoosh(),at-0.35,.12)
add(shimmer(),17.42,.22); add(boom(),17.42,.35)
add(shimmer(),44.6,.2); add(boom(),44.5,.3); add(shimmer(),24.35,.1)
add(shimmer(),38.35,.12)
np.save('work/mus.npy',mus.astype(np.float32)); np.save('work/sfx.npy',sfx.astype(np.float32))
print('ok',np.abs(sfx).max())
