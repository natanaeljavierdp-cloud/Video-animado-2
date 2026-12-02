import numpy as np, wave
SR=48000; D=59.1
rng=np.random.default_rng(7)
def t_(d): return np.arange(int(d*SR))/SR
def lp(x,fc):  # one-pole lowpass (vectorized via filtering)
    from scipy.signal import lfilter
    a=np.exp(-2*np.pi*fc/SR); return lfilter([1-a],[1,-a],x,axis=0)
def bp(x,lo,hi):
    from scipy.signal import butter,sosfilt
    return sosfilt(butter(2,[lo,hi],btype='band',fs=SR,output='sos'),x)
def env_ad(n,a,d):
    e=np.ones(n); na=int(a*SR); e[:na]=np.linspace(0,1,na); e[na:]=np.exp(-np.arange(n-na)/(d*SR)); return e
N=int(D*SR); music=np.zeros((N,2))
# ---- pad: Dm Bb Gm A, cada acorde 6.88s
hz=lambda m:440*2**((m-69)/12)
chords=[[50,57,62,65],[46,53,58,62],[43,55,58,62],[45,52,57,61]]
cd=6.88; tt=t_(D)
for ci in range(int(D/cd)+1):
    ch=chords[ci%4]; s=ci*cd; n=int(min(cd+2.0,D-s)*SR)
    if n<=0: break
    t=np.arange(n)/SR; seg=np.zeros((n,2))
    for m in ch:
        for det,pan in ((-0.09,0.25),(0.09,0.75)):
            f=hz(m)*(1+det/100*7)
            w=sum(np.sin(2*np.pi*f*k*t+rng.random()*6)/k**1.3 for k in range(1,6))
            seg[:,0]+=w*(1-pan); seg[:,1]+=w*pan
    e=np.minimum(1,t/2.2)*np.minimum(1,np.maximum(0,(n/SR-t)/2.0))
    seg*=e[:,None]*(1+0.15*np.sin(2*np.pi*0.2*t))[:,None]
    i0=int(s*SR); music[i0:i0+n]+=seg*0.05
music=lp(music,900)
# drone bass D2
music+=(0.09*np.sin(2*np.pi*hz(38)*tt)*(0.7+0.3*np.sin(2*np.pi*0.1*tt)))[:,None]
# pulse (latido suave) 72 bpm
beat=60/72
for b in np.arange(0.6,D,beat):
    n=int(0.5*SR); t=np.arange(n)/SR; i0=int(b*SR)
    if i0+n>N: break
    k=np.sin(2*np.pi*(52+40*np.exp(-t*30))*t)*np.exp(-t*9)*0.22
    music[i0:i0+n]+=k[:,None]
# tic-tac suave en corcheas
noise=rng.standard_normal(int(0.03*SR))
tick=bp(noise,3500,9000)*np.exp(-np.arange(len(noise))/(0.006*SR))*0.05
for j,b in enumerate(np.arange(0.6,D,beat/2)):
    i0=int(b*SR)
    if i0+len(tick)>N: break
    g=1 if j%2==0 else .55; pan=.35 if j%2 else .65
    music[i0:i0+len(tick),0]+=tick*g*(1-pan); music[i0:i0+len(tick),1]+=tick*g*pan
fade=np.minimum(1,tt/1.5)*np.clip((D-0.1-tt)/2.6,0,1)
music*=fade[:,None]
# ---------- SFX ----------
sfx=np.zeros((N+SR*2,2))
def add(x,at,g=1.0,pan=.5):
    if x.ndim==1: x=np.stack([x*(1-pan)*2**.5,x*pan*2**.5],1)
    i0=int(at*SR); sfx[i0:i0+len(x)]+=x*g
def whoosh(d=0.7):
    n=int(d*SR); t=np.arange(n)/SR; x=rng.standard_normal(n)
    from scipy.signal import butter,sosfilt
    out=np.zeros(n); 
    # barrido de banda: procesar en bloques
    B=1024
    for i in range(0,n,B):
        k=i/n; fc=400+3200*np.sin(np.pi*k)**1.5
        sos=butter(2,[max(80,fc*0.5),min(20000,fc*1.6)],btype='band',fs=SR,output='sos')
        out[i:i+B]=sosfilt(sos,x[max(0,i-2048):i+B])[-len(x[i:i+B]):]
    e=np.sin(np.pi*t/d)**2
    return out*e*0.5
def gavel():
    n=int(1.2*SR); t=np.arange(n)/SR
    body=np.sin(2*np.pi*(90+120*np.exp(-t*40))*t)*np.exp(-t*12)*0.9
    knock=bp(rng.standard_normal(n),600,3000)*np.exp(-t*60)*1.2
    wood=sum(np.sin(2*np.pi*f*t)*np.exp(-t*d) for f,d in ((420,35),(780,45),(1250,60)))*0.35
    x=body+knock+wood; return np.tanh(x*1.3)*0.8
def click():
    n=int(0.08*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*1800*t)*np.exp(-t*90)*0.35+bp(rng.standard_normal(n),2000,8000)*np.exp(-t*200)*0.4)
def pop():
    n=int(0.25*SR); t=np.arange(n)/SR
    return np.sin(2*np.pi*(300+500*np.exp(-t*25))*t)*np.exp(-t*18)*0.5
def notif():
    n=int(0.7*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for f,st in ((1318.5,0),(1760,0.11)):
        tt2=np.clip(t-st,0,None); x+= (t>=st)*np.sin(2*np.pi*f*tt2)*np.exp(-tt2*9)*0.3 + (t>=st)*np.sin(2*np.pi*2*f*tt2)*np.exp(-tt2*14)*0.06
    return x
def ding():
    n=int(1.0*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*1046.5*t)+0.4*np.sin(2*np.pi*1568*t)+0.2*np.sin(2*np.pi*2093*t))*np.exp(-t*5)*0.22
def type_():
    n=int(0.06*SR); t=np.arange(n)/SR
    return bp(rng.standard_normal(n),1500,7000)*np.exp(-t*120)*0.7+np.sin(2*np.pi*190*t)*np.exp(-t*80)*0.3
def thud():
    n=int(0.8*SR); t=np.arange(n)/SR
    return np.tanh((np.sin(2*np.pi*(60+80*np.exp(-t*30))*t)*np.exp(-t*8)+lp(rng.standard_normal(n),900)*np.exp(-t*30)*2))*0.7
def boom():
    n=int(2.5*SR); t=np.arange(n)/SR
    return np.sin(2*np.pi*(45+60*np.exp(-t*12))*t)*np.exp(-t*2.2)*0.7 + lp(rng.standard_normal(n),2500)*np.exp(-t*5)*0.15
W=lambda: whoosh(0.75)
add(whoosh(0.9),0.25,0.8)
for tr in [6.0,16.0,21.0,25.2,30.28,33.1,37.12,40.68,46.0,50.18]: add(W(),tr-0.4,0.85)
add(whoosh(0.6),54.75,0.8)
add(gavel(),3.79,1.0)
for i,a in enumerate([1.05,1.75,2.3]): add(notif(),a,0.8,[.35,.65,.4][i])
for a in [6.3,7.52,8.56]: add(pop(),a,0.9); add(click(),a,0.5)
add(pop(),11.5,0.8); add(thud(),15.15,0.9); add(click(),17.4,.5); add(pop(),17.85,.6)
for i in range(9): add(type_(),19.36+i*0.5/9,0.6,.45+0.1*(i%2))
for i in range(7): add(type_(),19.92+i*0.62/7,0.75,.45+0.1*(i%2))
add(boom(),19.95,0.55)
for i,a in enumerate([25.22,26.2,26.84,27.48]): add(pop(),a,0.8,[.35,.65,.35,.65][i]); add(click(),a,.4)
add(click(),28.3,.7); add(pop(),28.3,.5)
add(thud(),37.8,0.5); add(pop(),39.86,0.8); add(click(),39.86,.6)
for a in [42.15,43.05,45.0]: add(ding(),a,0.7); add(click(),a,.4)
add(pop(),40.7,.5)
add(boom(),49.22,0.45); add(boom(),52.0,0.6); add(boom(),55.1,0.7)
def wav(name,x):
    x=np.clip(x,-1,1); d=(x*32767).astype('<i2')
    with wave.open(name,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
wav('build/music.wav',music/np.abs(music).max()*0.8)
wav('build/sfx.wav',sfx[:N+SR]/max(1,np.abs(sfx).max())*0.9)
print('ok')
