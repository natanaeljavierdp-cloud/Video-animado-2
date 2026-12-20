# Música y efectos sintetizados (numpy) + mezcla: voz -14 LUFS, música -9 dB, efectos -12 dB, ducking.
import json, sys, os, numpy as np, pyloudnorm as pyln
from scipy.signal import fftconvolve, butter, sosfilt
WORK=sys.argv[1]; SR=48000; TOTAL=69.95
rng=np.random.default_rng(1)
Wd=json.load(open(os.path.join(WORK,"words_edit.json"))); w=lambda i: Wd[i]["s"]
N=int(TOTAL*SR); tt=np.arange(N)/SR
def lp(x,f,o=2): return sosfilt(butter(o,f,"low",fs=SR,output="sos"),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,"high",fs=SR,output="sos"),x)
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],"band",fs=SR,output="sos"),x)
def env(n,a,d): 
    e=np.ones(n); na=max(1,int(a*SR)); e[:na]=np.linspace(0,1,na); e*=np.exp(-np.arange(n)/SR/d) if d else 1; return e
def add(buf,x,t0,g=1.0):
    i=int(t0*SR); 
    if i>=len(buf): return
    x=x[:len(buf)-i]; buf[i:i+len(x)]+=x*g
def ir(sec=2.2,decay=0.6):
    n=int(sec*SR); r=rng.normal(0,1,(n,2))*np.exp(-np.arange(n)/SR/decay)[:,None]
    r[:,0]=lp(r[:,0],6000); r[:,1]=lp(r[:,1],6000); return r/np.abs(r).sum(0).max()*6
IR=ir()
def reverb(st,mix):
    out=np.stack([fftconvolve(st[:,c],IR[:,c])[:len(st)] for c in range(2)],1)
    return st*(1-mix)+out*mix

# ---------------- MÚSICA ----------------
bpm=92; beat=60/bpm; bar=4*beat
def hz(m): return 440*2**((m-69)/12)
prog=[[50,53,57],[46,50,53],[43,46,50],[45,49,52]]   # Dm Bb Gm A
mus=np.zeros((N,2))
def chord_at(t): return prog[int(t/(2*bar))%4]
# pad
pad=np.zeros((N,2))
for k in range(int(TOTAL/(2*bar))+1):
    t0=k*2*bar; ch=prog[k%4]; n=int(2*bar*SR)+int(SR*1.0)
    tl=np.arange(n)/SR; e=np.minimum(1,tl/0.9)*np.minimum(1,np.maximum(0,(2*bar+0.9-tl)/0.9))
    for m in ch:
        for c,det in ((0,-0.07),(1,0.07)):
            f=hz(m+12)*(1+det/100*12)
            ph=2*np.pi*f*tl
            saw=sum(np.sin(ph*h)/h for h in range(1,7))
            pad_x=saw*e*0.05
            add(pad[:,c],pad_x,t0)
pad[:,0]=lp(pad[:,0],1400); pad[:,1]=lp(pad[:,1],1400)
mus+=pad
# bajo pulsante en corcheas
bass=np.zeros(N)
nb=int(TOTAL/(beat/2))
for i in range(nb):
    t0=i*beat/2; root=chord_at(t0)[0]-12
    n=int(beat/2*SR); tl=np.arange(n)/SR
    x=(np.sin(2*np.pi*hz(root)*tl)+0.35*np.sin(4*np.pi*hz(root)*tl))*np.exp(-tl/0.16)*np.minimum(1,tl/0.005)
    add(bass,x*(0.32 if i%2==0 else 0.22),t0)
bass=lp(bass,500)
mus+=np.stack([bass,bass],1)
# tic de reloj (semicorcheas) — noticiero
tick=np.zeros(N)
for i in range(int(TOTAL/(beat/4))):
    t0=i*beat/4; n=int(0.03*SR)
    x=hp(rng.normal(0,1,n),6000)*np.exp(-np.arange(n)/SR/0.008)
    add(tick,x,t0,0.05 if i%4 else 0.09)
mus+=np.stack([tick*0.9,tick*1.1],1)
# pluck arpegio cada 2 tiempos
plk=np.zeros((N,2))
for i in range(int(TOTAL/(beat))):
    if i%2: continue
    t0=i*beat; ch=chord_at(t0); m=ch[(i//2)%3]+24
    n=int(1.2*SR); tl=np.arange(n)/SR
    x=(np.sin(2*np.pi*hz(m)*tl)+0.3*np.sin(4*np.pi*hz(m)*tl)+0.1*np.sin(6*np.pi*hz(m)*tl))*np.exp(-tl/0.35)*np.minimum(1,tl/0.003)
    pan=0.3+0.4*((i//2)%2)
    add(plk[:,0],x*(1-pan)*0.08,t0); add(plk[:,1],x*pan*0.08,t0)
mus+=plk
# golpe de timbal cada 4 compases
for k in range(int(TOTAL/(4*bar))+1):
    n=int(1.5*SR); tl=np.arange(n)/SR; f=55*np.exp(-tl/0.4)+38
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tl/0.45)*0.35
    add(mus[:,0],x,k*4*bar); add(mus[:,1],x,k*4*bar)
mus=reverb(mus,0.25)
# final: cae tras la voz, acorde final en el cierre
fade=np.ones(N); i0=int((TOTAL-2.2)*SR); fade[i0:]=np.linspace(1,0,N-i0)**1.5
mus*=fade[:,None]

# ---------------- EFECTOS ----------------
fx=np.zeros((N,2))
def boom():
    n=int(2.2*SR); tl=np.arange(n)/SR; f=95*np.exp(-tl/0.12)+32
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tl/0.7)
    x+=lp(rng.normal(0,1,n),900)*np.exp(-tl/0.05)*0.6
    x=np.tanh(x*1.6); return np.stack([x,x],1)
def stamp():
    n=int(0.5*SR); tl=np.arange(n)/SR
    x=bp(rng.normal(0,1,n),300,3000)*np.exp(-tl/0.04)+np.sin(2*np.pi*160*tl)*np.exp(-tl/0.08)
    return np.stack([x,x],1)*0.8
def whoosh(d=0.6,up=True):
    n=int(d*SR); tl=np.arange(n)/SR; out=np.zeros((n,2))
    nz=rng.normal(0,1,n); e=np.sin(np.pi*np.clip(tl/d,0,1))**2
    # barrido de filtro por bloques
    y=np.zeros(n); B=512
    for i in range(0,n,B):
        fr=i/n; fc=(400+5000*fr) if up else (5400-5000*fr)
        y[i:i+B]=bp(nz[max(0,i-2048):i+B],fc*0.6,min(fc*1.6,20000))[-len(nz[i:i+B]):]
    y*=e; pan=np.linspace(0.2,0.8,n)
    out[:,0]=y*(1-pan); out[:,1]=y*pan; return out*1.4
def tickc(f=2400):
    n=int(0.025*SR); tl=np.arange(n)/SR
    x=np.sin(2*np.pi*f*tl)*np.exp(-tl/0.004)+hp(rng.normal(0,1,n),4000)*np.exp(-tl/0.003)*0.4
    return np.stack([x,x],1)
def counter(t0,t1,rate0=22,rate1=10,f=2400):
    t=t0
    while t<t1:
        add(fx,tickc(f),t,0.55); k=(t-t0)/max(0.01,t1-t0); t+=1/lerp(rate0,rate1,k)
def lerp(a,b,x): return a+(b-a)*x
def click():
    n=int(0.25*SR); tl=np.arange(n)/SR
    x=bp(rng.normal(0,1,n),1500,7000)*np.exp(-tl/0.01)
    x[int(0.06*SR):]+=bp(rng.normal(0,1,n-int(0.06*SR)),800,5000)*np.exp(-tl[:n-int(0.06*SR)]/0.015)*1.3
    x+=np.sin(2*np.pi*120*tl)*np.exp(-tl/0.05)*0.8
    return np.stack([x,x],1)
def shimmer():
    n=int(2.0*SR); tl=np.arange(n)/SR; x=np.zeros(n)
    for m in (74,77,81,86): x+=np.sin(2*np.pi*hz(m)*tl)*np.exp(-tl/0.9)*np.minimum(1,tl/0.02)
    return reverb(np.stack([x,x],1)*0.25,0.5)

f0,f1=w(22),w(106)
add(fx,boom(),f0,1.0); add(fx,stamp(),f0+0.02,0.6)
add(fx,boom(),f1,1.0)
counter(0.25,f0-0.05,26,30,2300)        # recargos subiendo
counter(w(26)+0.1,w(29),18,9,1800)      # calendario 31->11
counter(w(157),w(158)+0.1,24,8,2600)    # 865 millones
add(fx,click(),w(200)+0.22,1.0)          # candado
scene_starts=[w(26)-0.05,w(33)-0.1,w(53)-0.12,w(93)-0.1,w(109)-0.05,w(139)-0.12,w(151)-0.1,w(165)-0.1,w(185)-0.1,w(196)-0.1,w(205)-0.1,w(228)-0.12]
for i,s in enumerate(scene_starts): add(fx,whoosh(0.55,i%2==0),s-0.3,0.8)
add(fx,whoosh(0.7,True),65.95-0.35,0.9); add(fx,shimmer(),65.95,1.0)
add(fx,boom()*0.5,65.95,0.6)

# ---------------- VOZ ----------------
v=np.fromfile(os.path.join(WORK,"voz_edit.f32"),np.float32).astype(np.float64)
voice=np.zeros(N); voice[:len(v)]=v
meter=pyln.Meter(SR)
L=meter.integrated_loudness(np.stack([v,v],1)); voice*=10**((-14-L)/20)
print("voz LUFS orig",round(L,2))
def norm_to(x,target):
    l=meter.integrated_loudness(x); return x*10**((target-l)/20), l
mus,lm=norm_to(mus,-23.0)   # -9 dB respecto a la voz
fx,lf=norm_to(fx,-26.0)     # -12 dB respecto a la voz
# ducking (sidechain con la voz)
fr=int(0.01*SR); nfr=N//fr
rms=np.sqrt(np.mean(voice[:nfr*fr].reshape(nfr,fr)**2,1)+1e-12)
db=20*np.log10(rms); active=(db>-45).astype(float)
g=np.zeros(nfr); cur=0
for i in range(nfr):
    tgt=active[i]; coef=0.35 if tgt>cur else 0.035   # ataque ~30ms, release ~300ms
    cur+=coef*(tgt-cur); g[i]=cur
duck_db=-5.0*g
gain=np.interp(np.arange(N),np.arange(nfr)*fr+fr/2,10**(duck_db/20))
mus*=gain[:,None]
mix=np.stack([voice,voice],1)+mus+fx
print("musica LUFS",round(meter.integrated_loudness(mus),2),"fx LUFS",round(meter.integrated_loudness(fx),2),"mix",round(meter.integrated_loudness(mix),2))
np.clip(mix,-4,4).astype(np.float32).tofile(os.path.join(WORK,"mix.f32"))
for name,x in (("stem_voz",np.stack([voice,voice],1)),("stem_music",mus),("stem_fx",fx)): x.astype(np.float32).tofile(os.path.join(WORK,name+".f32"))
