# Pista original sintetizada (libre de derechos): tensión cinematográfica / documental financiero
import numpy as np, wave
SR=48000; DUR=96.0; BPM=92; beat=60/BPM
t=np.arange(int(SR*DUR))/SR; out=np.zeros((len(t),2))
rng=np.random.default_rng(7)
def lp(x,a):  # one-pole lowpass
    from scipy.signal import lfilter
    return lfilter([a],[1,-(1-a)],x,axis=0)
try:
    import scipy
except ImportError:
    raise SystemExit("scipy")
def env_adsr(n,a,r):
    e=np.ones(n); na=int(a*SR); nr=int(r*SR)
    e[:na]=np.linspace(0,1,na); e[-nr:]*=np.linspace(1,0,nr); return e
# progresión D menor: Dm - Bb - Gm - A (4 compases c/u, 4 tiempos)
chords=[[38,50,53,57],[34,46,50,53],[31,43,46,50],[33,45,49,52]]
f=lambda m:440*2**((m-69)/12)
bar=beat*4; seg=bar*2
for i in range(int(DUR/seg)+1):
    c=chords[i%4]; s=int(i*seg*SR); n=int(seg*SR*1.15)
    if s>=len(t): break
    n=min(n,len(t)-s); tt=np.arange(n)/SR; e=env_adsr(n,1.2,1.6)
    pad=np.zeros(n)
    for m in c:
        for det in (-0.12,0.0,0.11):
            ph=2*np.pi*f(m+det)*tt
            pad+=np.sin(ph)+0.3*np.sin(2*ph)+0.12*np.sin(3*ph)
    pad=lp(pad,0.08)*e*0.05
    out[s:s+n,0]+=pad; out[s:s+n,1]+=np.roll(pad,240)
    # sub drone
    sub=np.sin(2*np.pi*f(c[0]-12)*tt)*e*0.18
    out[s:s+n]+=sub[:,None]
# pulso tipo latido (kick suave) + reloj
nb=int(DUR/beat)
for k in range(nb):
    s=int(k*beat*SR)
    if k>=8:
        n=int(0.45*SR); tt=np.arange(n)/SR
        fr=55*np.exp(-tt*9)+38; kk=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-tt*7)*0.35
        if s+n<len(t): out[s:s+n]+=kk[:,None]
    # tic de reloj en corcheas
    for h in (0,0.5):
        ss=s+int(h*beat*SR); n=int(0.03*SR)
        if ss+n<len(t) and k>=4:
            nz=rng.standard_normal(n); nz=nz-lp(nz,0.3); tick=nz*np.exp(-np.arange(n)/SR*180)*(0.05 if h==0 else 0.03)
            out[ss:ss+n,0]+=tick*0.8; out[ss:ss+n,1]+=tick
# arpegio de piano tenue (notas de acorde), desde compás 8
for k in range(16,nb,1):
    c=chords[(k//8)%4]; m=c[1+(k%3)]+12; s=int(k*beat*SR); n=int(1.6*SR)
    if s+n>=len(t): break
    tt=np.arange(n)/SR
    p=(np.sin(2*np.pi*f(m)*tt)+0.4*np.sin(4*np.pi*f(m)*tt)+0.15*np.sin(6*np.pi*f(m)*tt))*np.exp(-tt*3.2)*0.045
    pan=0.5+0.3*np.sin(k)
    out[s:s+n,0]+=p*(1-pan); out[s:s+n,1]+=p*pan
# reverb simple (eco difuso)
for d,g in ((0.113,0.25),(0.197,0.2),(0.311,0.15),(0.47,0.1)):
    n=int(d*SR); out[n:,0]+=out[:-n,1]*g; out[n:,1]+=out[:-n,0]*g
# fade y normalizar
fi=int(2*SR); fo=int(4*SR); out[:fi]*=np.linspace(0,1,fi)[:,None]; out[-fo:]*=np.linspace(1,0,fo)[:,None]
out/=np.abs(out).max()/0.85
with wave.open("../musica_dinero_sin_filtro.wav","wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype(np.int16).tobytes())
print("ok")
