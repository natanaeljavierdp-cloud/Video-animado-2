import numpy as np, subprocess, sys
sys.path.insert(0,'.')
from timing import *
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000
TOT=VOICE_DUR+4.5
N=int(TOT*SR)
rng=np.random.default_rng(7)
def load(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).reshape(-1,2).copy()
voice=load('assets/voz.mp3')
vrms=np.sqrt(np.mean(voice[np.abs(voice).max(1)>0.02]**2))
print('voice rms',vrms)
def bp(x,lo,hi,o=2):
    return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def env(n,a,r):
    t=np.arange(n)/SR; e=np.minimum(1,t/max(a,1e-4))*np.exp(-np.maximum(0,t-a)/r); return e
def win_rms(x,w=int(0.4*48000)):
    x=x if x.ndim==1 else x.mean(1)
    n=len(x)//w
    if n==0: return np.sqrt(np.mean(x**2))
    return np.sqrt(np.mean(x[:n*w].reshape(n,w)**2,1))
def fx_norm(x,target):
    return x*target/max(1e-9,win_rms(x).max())
def norm_rms(x,target):
    r=np.sqrt(np.mean(x[np.abs(x)>1e-4]**2)) if np.any(np.abs(x)>1e-4) else 1
    return x*target/r
# ---------------- SFX (each normalized to 30% of voice rms) -----------
fx=np.zeros((N,2))
_vw=win_rms(voice); VREF=np.median(_vw[_vw>0.02]); FXR=0.30*VREF
print('voice ref',VREF)
def add(sig,t,pan=0.0,gain=1.0):
    sig=fx_norm(sig,FXR*min(gain,1.0)); i=int(t*SR); sig=sig[:max(0,N-i)]
    if sig.ndim==1: sig=np.stack([sig*(1-max(0,pan)),sig*(1+min(0,pan))],1)
    fx[i:i+len(sig)]+=sig*gain
def boom():
    n=int(2.2*SR); t=np.arange(n)/SR
    f=38+40*np.exp(-t*6); ph=2*np.pi*np.cumsum(f)/SR
    s=np.sin(ph)*env(n,0.005,0.6)+0.4*lp(rng.standard_normal(n),120)*env(n,0.002,0.25)
    return norm_rms(s,FXR*1.6)
def wind(d):
    n=int(d*SR); x=rng.standard_normal(n)
    t=np.arange(n)/SR; m=0.6+0.4*np.sin(2*np.pi*0.23*t)*np.sin(2*np.pi*0.11*t+1)
    s=bp(x,250,900)*m; f=np.minimum(1,t/1.0)*np.minimum(1,(d-t)/1.5)
    return norm_rms(s*f,FXR*0.8)
def whoosh(d=1.1):
    n=int(d*SR); t=np.arange(n)/SR; x=rng.standard_normal(n)
    out=np.zeros(n); bands=[(200,500),(400,900),(800,1600),(1500,3000),(2500,5000)]
    for k,(lo,hi) in enumerate(bands):
        c=(k+0.5)/len(bands); w=np.exp(-((t/d-c*0.8-0.1)/0.18)**2); out+=bp(x,lo,hi)*w
    out*=np.sin(np.pi*t/d)
    return norm_rms(out,FXR)
def page():
    n=int(0.75*SR); t=np.arange(n)/SR; x=hp(rng.standard_normal(n),1500)
    crk=(rng.random(n)<0.004).astype(float); crk=lp(crk,3000)*30
    e=np.exp(-((t-0.25)/0.13)**2)+0.5*np.exp(-((t-0.5)/0.06)**2)
    s=(x*(0.6+0.4*np.abs(np.sin(2*np.pi*23*t)))+hp(crk,800))*e
    return norm_rms(s,FXR)
def shimmer(d=2.0):
    n=int(d*SR); t=np.arange(n)/SR; s=np.zeros(n)
    for k in range(26):
        f=rng.uniform(1800,6500); on=rng.uniform(0,0.8)
        e=np.where(t>on,np.exp(-(t-on)/rng.uniform(0.3,0.9)),0)*np.minimum(1,np.maximum(0,t-on)/0.01)
        s+=np.sin(2*np.pi*f*t+rng.uniform(0,6))*e
    return norm_rms(s*np.minimum(1,(d-t)/0.5),FXR*0.8)
def thunder(d=4.0):
    n=int(d*SR); t=np.arange(n)/SR; x=lp(rng.standard_normal(n),220,3)
    e=np.zeros(n)
    for on in [0.0,0.25,0.7,1.3]:
        e+=np.where(t>on,np.exp(-(t-on)/rng.uniform(0.4,1.0)),0)*rng.uniform(0.5,1)
    return norm_rms(x*e*np.minimum(1,t/0.08),FXR*1.1)
def rain(d):
    n=int(d*SR); t=np.arange(n)/SR; x=bp(rng.standard_normal(n),2500,9000)
    dr=(rng.random(n)<0.002)*rng.random(n); dr=hp(dr,2000)*6
    f=np.minimum(1,t/0.8)*np.minimum(1,(d-t)/1.0)
    return norm_rms((x+dr)*f,FXR*0.7)
add(np.stack([wind(6.4),wind(6.4)],1),0.0)
add(boom(),FREEZE1); add(boom(),FREEZE2)
add(whoosh(1.2),S2-0.5)
add(shimmer(2.2),find('La palabra hebrea'))
add(shimmer(1.4),find('nefilim.')-0.1)
add(whoosh(0.9),find('caídos.')-0.4,pan=0.3,gain=0.8)
add(whoosh(1.3),S4)   # camera pulls back
add(page(),S5-0.4)
for w in ['primera:','segunda:','tercera:']: add(shimmer(1.2),find(w)-0.1,gain=0.6)
add(page(),S6MAP-0.35)
add(whoosh(1.0),S7-0.4)
add(whoosh(0.8),find('langostas.')-0.2,gain=0.7)
add(page(),S8B-0.2)
add(thunder(4.0),S8ARK+0.2,gain=0.9)
add(rain(3.4),S8ARK-0.3)
add(whoosh(1.0),S9-0.4)
add(page(),S10-0.3)
# ---------------- MUSIC (synthesized, royalty-free) -------------------
mus=np.zeros(N)
t_all=np.arange(N)/SR
def note(f,start,dur,amp=1.0,harm=6,att=1.5,rel=2.0,vib=0.004):
    i=int(start*SR); n=int((dur+rel)*SR); t=np.arange(n)/SR
    ph=2*np.pi*f*(t+vib/ (2*np.pi*5)*np.sin(2*np.pi*5*t))
    s=sum(np.sin(ph*h*(1+0.0015*(h%2)))/h**1.4 for h in range(1,harm+1))
    e=np.minimum(1,t/att)*np.where(t>dur,np.exp(-(t-dur)/(rel/3)),1)
    seg=s*e*amp; j=min(N,i+n); mus[i:j]+=seg[:j-i]
def hz(m): return 440*2**((m-69)/12)
# Dm  Bb  Gm  A  (minor, mysterious)
prog=[[50,57,62,65],[46,53,58,62],[43,50,58,62],[45,52,57,61]]
t=0.0; k=0
while t<TOT:
    ch=prog[k%4]
    for m in ch: note(hz(m),t,8.0,0.18,att=2.5,rel=3.0)
    note(hz(ch[0]-12),t,8.0,0.35,harm=3,att=2.0,rel=3.0)
    k+=1; t+=8.0
# low drone
mus+=0.25*np.sin(2*np.pi*hz(38)*t_all)*(0.7+0.3*np.sin(2*np.pi*0.05*t_all))
# tension ostinato (scenes 6 & 7)
bpm=96; step=60/bpm/2; tt=S6
while tt<S8+1.0:
    m=38 if int((tt-S6)/step)%8<6 else 39
    note(hz(m+12),tt,step*0.6,0.5,harm=5,att=0.01,rel=0.25,vib=0)
    tt+=step
# sparse high bells
for tb in np.arange(3,TOT-6,5.3):
    note(hz(rng.choice([74,77,81,86])),tb,0.1,0.10,harm=2,att=0.005,rel=3.5,vib=0)
mus=lp(mus,3500)
# reverb
ir_n=int(3.0*SR); ir=rng.standard_normal(ir_n)*np.exp(-np.arange(ir_n)/SR/0.8); ir/=np.sqrt(np.sum(ir**2))
wet=fftconvolve(mus,ir)[:N]
musL=0.6*mus+0.5*wet; musR=0.6*mus+0.5*np.roll(wet,600)
music=np.stack([musL,musR],1)
# level automation: base 12% of voice rms, 16% in scenes 6-7, fades
lvl=np.full(N,0.12)
m67=(t_all>S6)&(t_all<S8); lvl[m67]=0.17
lvl=np.convolve(lvl,np.ones(SR)/SR,'same')
fade=np.minimum(1,t_all/1.5)*np.clip((VOICE_DUR+3.0-t_all)/2.5,0,1)
music=norm_rms(music,vrms)*(lvl*fade)[:,None]
_m=win_rms(fx).max()/VREF
if _m>0.30: fx*=0.30/_m
print('fx max window / voice ref:',round(win_rms(fx).max()/VREF,3))
mix=music+fx
mix[:len(voice)]+=voice[:N]
pk=np.abs(mix).max(); print('peak',pk)
if pk>0.97: mix*=0.97/pk
mix.astype(np.float32).tofile('out/mix.f32')
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','out/mix.f32','-c:a','pcm_s24le','out/mix.wav'],check=True)
print('ok',TOT)
