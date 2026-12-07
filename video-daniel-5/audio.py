import numpy as np, subprocess, wave
SR=48000; VDUR=88.08; TOT=VDUR+4.5; N=int(TOT*SR)
rng=np.random.default_rng(7)
def load(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).copy()
voice=load('in/voz.mp3'); V=np.zeros(N,np.float32); V[:len(voice)]=voice
act=voice[np.abs(voice)>0.02]; VPK=np.percentile(np.abs(voice),99.9); vrms=np.sqrt(np.mean(act**2)); print('voice rms',vrms)
t=np.arange(N)/SR
def lp(x,a):  # one-pole lowpass, a in (0,1)
    from scipy.signal import lfilter
    return lfilter([a],[1,a-1],x)
try:
    from scipy.signal import butter, sosfilt
except ImportError:
    subprocess.run(['pip','install','-q','scipy']); from scipy.signal import butter, sosfilt
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lpf(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hpf(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def env(x0,x1,a=0.05,r=0.3,dur=None):
    e=np.zeros(N,np.float32); i0=int(x0*SR); i1=int(x1*SR)
    seg=np.ones(i1-i0,np.float32); na=int(a*SR); nr=int(r*SR)
    seg[:na]*=np.linspace(0,1,na); seg[-nr:]*=np.linspace(1,0,nr); e[i0:i1]=seg; return e
# ---------- MUSIC: D minor mysterious epic pad ----------
def saw(f,ph=0): return 2*((t*f+ph)%1)-1
M=np.zeros(N)
# chord progression every 8s: Dm, Bb, Gm, A
chords=[[38,50,53,57],[34,46,50,53],[31,43,46,50],[33,45,49,52]]
def mf(m): return 440*2**((m-69)/12)
for ci in range(int(TOT/8)+2):
    ch=chords[ci%4]; s=ci*8; e=s+8.6
    w=np.clip((t-s)/1.5,0,1)*np.clip((e-t)/1.5,0,1)
    if w.max()==0: continue
    idx=np.nonzero(w)[0]
    for m in ch:
        f=mf(m)
        for d in (-0.08,0.0,0.07):
            M[idx]+=w[idx]*saw(f*2**(d/12),rng.random())[idx]*0.08
M=lpf(M,900,2)
# low drone + slow pulse
M+=0.25*np.sin(2*np.pi*mf(26)*t)*(0.6+0.4*np.sin(2*np.pi*t/8))
# choir-ish high pad (filtered noise around vowel formants on chord root)
ch=bp(rng.standard_normal(N),600,1100,2)*0.08*(0.5+0.5*np.sin(2*np.pi*t/11))
M+=ch
# soft timpani every 4 s
for k in np.arange(0.5,TOT,4.0):
    i=int(k*SR); L=int(1.5*SR); tt=np.arange(L)/SR
    hit=np.sin(2*np.pi*(55*np.exp(-tt*0.6))*tt)*np.exp(-tt*3)*0.5
    M[i:i+L]+=hit[:max(0,min(L,N-i))]
M/=np.sqrt(np.mean(M**2))
# music level envelope: low; duck almost off 21.2-44.2
lev=np.full(N,1.0)
def ramp(a,b,v0,v1):
    i0,i1=int(a*SR),int(b*SR); lev[i0:i1]=np.linspace(v0,v1,i1-i0)
ramp(20.6,21.6,1,0.12); lev[int(21.6*SR):int(43.6*SR)]=0.12; ramp(43.6,45.0,0.12,1)
ramp(VDUR,TOT,1,0); lev[int(TOT*SR)-1:]=0
lev[:int(0.5*SR)]=np.linspace(0.3,1,int(0.5*SR))
M=M*lev*vrms*0.17
# ---------- SFX ----------
S=np.zeros(N)
def place(sig,at,level):
    sig=np.asarray(sig,float); a=sig[np.abs(sig)>1e-4]
    r=np.sqrt(np.mean(a**2)) if len(a) else 1
    sig=sig/r*vrms*level
    pk=np.max(np.abs(sig)); cap=0.30*VPK
    if pk>cap: sig=sig*cap/pk
    i=int(at*SR); L=min(len(sig),N-i); S[i:i+L]+=sig[:L]
FX=0.30  # SFX at 30% of voice
def boom():
    L=int(2.2*SR); tt=np.arange(L)/SR
    s=np.sin(2*np.pi*np.cumsum(30+50*np.exp(-tt*4))/SR)*np.exp(-tt*2.2)
    s+=lpf(rng.standard_normal(L),150)*np.exp(-tt*6)*0.6; return s
def pageturn():
    L=int(0.55*SR); tt=np.arange(L)/SR
    n_=bp(rng.standard_normal(L),900,6000)*np.sin(np.pi*tt/0.55)**2
    n_*= (0.6+0.4*np.abs(np.sin(2*np.pi*tt*14))); return n_
def shimmer(f0=1800):
    L=int(1.4*SR); tt=np.arange(L)/SR; s=np.zeros(L)
    for k,fr in enumerate([1,1.5,2.01,2.76,3.5]):
        s+=np.sin(2*np.pi*f0*fr*tt+k)*np.exp(-tt*(3+k))/(k+1)
    return s*np.minimum(1,tt*200)
def clang():
    L=int(2.5*SR); tt=np.arange(L)/SR; s=np.zeros(L)
    for fr,d in [(410,1.8),(1043,2.5),(1690,3.5),(2533,5),(3311,6)]:
        s+=np.sin(2*np.pi*fr*tt)*np.exp(-tt*d)
    return s*np.minimum(1,tt*400)
def scrape(dur):
    L=int(dur*SR); tt=np.arange(L)/SR
    n_=bp(rng.standard_normal(L),1500,5000)
    m=0.5+0.5*np.sin(2*np.pi*tt*3.1)*np.sin(2*np.pi*tt*0.7)
    gr=(rng.random(L)<0.002).astype(float); gr=lpf(gr,800)*20
    return (n_*m+gr*n_)*np.minimum(1,tt*4)*np.minimum(1,(dur-tt)*4)
def murmur(dur):
    L=int(dur*SR); tt=np.arange(L)/SR; s=np.zeros(L)
    for k in range(10):
        f=bp(rng.standard_normal(L),250+k*60,900+k*90)
        am=np.clip(np.sin(2*np.pi*tt*rng.uniform(2,5)+rng.random()*6),0,1)**2
        s+=f*am
    s=lpf(s,1800)
    return s*np.minimum(1,tt/1.0)*np.minimum(1,(dur-tt)/1.0)
def clink():
    L=int(1.6*SR); tt=np.arange(L)/SR; s=np.zeros(L)
    for at in [0,0.35,0.6,0.8,0.95,1.05]:
        i=int(at*SR); l=L-i; x=np.arange(l)/SR
        s[i:]+=(np.sin(2*np.pi*2300*x)+0.6*np.sin(2*np.pi*3700*x))*np.exp(-x*25)*(1-at*0.5)
    return s
place(scrape(8.2),0.1,FX)
place(boom(),8.42,FX)
place(pageturn(),9.2,FX)
place(murmur(11.6),9.4,FX)
place(shimmer(1500),14.8,FX)
place(pageturn(),21.0,FX)
place(scrape(6.0),21.3,FX)
place(pageturn(),27.2,FX)
place(clink(),29.1,FX)
place(pageturn(),37.0,FX)
place(boom(),37.62,FX)
_L=int((15*0.11+1.4)*SR); _sh=np.zeros(_L)
for k in range(15):
    _i=int(k*0.11*SR); _s=shimmer(1400+k*60); _sh[_i:_i+len(_s)]+=_s[:_L-_i]
place(_sh,37.9,FX)
for at in [39.58,40.08,40.76,41.26]: place(shimmer(2200),at,FX)
place(pageturn(),44.0,FX)
place(clang(),44.6,FX)
for at in [47.24,51.5,56.32]: place(pageturn(),at-0.1,FX)
place(clang(),54.1,FX)
place(clang()*np.linspace(1,1,int(2.5*SR)),58.84,FX)
place(shimmer(1700),64.3,FX)
place(pageturn(),65.0,FX)
place(pageturn(),71.4,FX)
place(clang(),71.8,FX)
place(pageturn(),76.3,FX)
place(pageturn(),82.0,FX)
place(pageturn(),84.3,FX)
MIX=V+S+M
def rms(x):
    x=x[np.abs(x)>1e-4]; return np.sqrt(np.mean(x**2))
print('voice rms',rms(V),'sfx rms',rms(S),'ratio',rms(S)/rms(V),'voice pk',np.max(np.abs(V)),'sfx pk',np.max(np.abs(S)))
pk=np.max(np.abs(MIX)); MIX=MIX/pk*0.89
with wave.open('mix.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((MIX*32767).astype(np.int16).tobytes())
print('ok',TOT)
