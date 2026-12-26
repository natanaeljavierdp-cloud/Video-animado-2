"""Efectos sintetizados + musica + voz -> mezcla.wav (48 kHz)"""
import numpy as np,json,subprocess,soundfile as sf,scipy.signal as ss,sys
sys.path.insert(0,__file__.rsplit('/',1)[0]);import tomas as K
WK='/home/user/work/';SR=48000;T0=K.T0;FIN=K.FIN;N=int(FIN*SR);tt=np.arange(N)/SR;r=np.random.default_rng(9)
def flt(x,lo=None,hi=None,o=2):
    if lo and hi:s=ss.butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo:s=ss.butter(o,lo,'high',fs=SR,output='sos')
    else:s=ss.butter(o,hi,'low',fs=SR,output='sos')
    return ss.sosfilt(s,x,axis=0)
def wn(n):return r.normal(size=(n,2))
def nz(x):return x/(np.abs(x).max()+1e-9)
def lufs(x):
    sf.write('/dev/shm/l.wav',x,SR,subtype='FLOAT');e=subprocess.run(['ffmpeg','-hide_banner','-i','/dev/shm/l.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1];g=lambda k:float(e.split(k)[1].split()[0]);return g('I:'),g('Peak:')
def put(b,x,t,g=1.):
    i=int(t*SR);j=0
    if i<0:j=-i;i=0
    n=min(len(b)-i,len(x)-j)
    if n>0:b[i:i+n]+=x[j:j+n]*g
db=lambda d:10**(d/20)
# ---------- voz: solo ganancia
v,fs=sf.read(WK+'voz.wav');assert fs==SR;I,P=lufs(np.stack([v,v],1));# voz: UNA ganancia fija para toda la toma (sin compresor, limitador ni automatizacion)
gv=min(-14.-I,-1.0-P);v=v*db(gv)
print('voz',I,P,'ganancia fija dB',round(gv,2),'->',lufs(np.stack([v,v],1)))
V=np.zeros((N,2));put(V,np.stack([v,v],1),T0)
e=np.sqrt(ss.fftconvolve(V[:,0]**2,np.ones(2400)/2400,'same').clip(0));habla=(e>db(-36)).astype(float)
# mantener el duck en micro pausas de menos de 0,16 s
from scipy.ndimage import binary_closing
habla=binary_closing(np.pad(habla[::48]>0,200),np.ones(160))[200:-200].astype(float)
def suave(x,at,re):
    y=np.zeros_like(x);a=1-np.exp(-1/(1000*at));b=1-np.exp(-1/(1000*re));s=1.
    for i,q in enumerate(x):s+=(q-s)*(a if q>s else b);y[i]=s
    return y
mira=np.concatenate([habla[70:],np.zeros(70)]);env=np.interp(tt,np.arange(len(habla))/1000,suave(np.maximum(habla,mira),.03,.16))   # se adelanta 70 ms
# ---------- efectos
def trueno(d=4.,cerca=1.,seed=0):
    q=np.random.default_rng(seed);n=int(d*SR);t=np.arange(n)/SR;x=np.zeros((n,2))
    if cerca>.3:
        for k in range(int(26*cerca)):
            a=q.gamma(1.6,.11);L=int(q.uniform(.02,.11)*SR);b=wn(L)*np.exp(-np.arange(L)/SR/q.uniform(.006,.03))[:,None];put(x,flt(b,q.uniform(90,500),q.uniform(2500,8000)),a,q.uniform(.3,1.)*np.exp(-a*1.7)*cerca*np.array([q.uniform(.6,1),q.uniform(.6,1)]))
    ru=np.cumsum(wn(n),0);ru=flt(flt(ru,28),None,150 if cerca<.6 else 230);ru=nz(ru);m=np.interp(t,np.linspace(0,d,int(d*7)),q.random(int(d*7)))**1.4*.9+.25;x=nz(x)*.8*(cerca>.3)+ru*(m*np.minimum(1,t/.03)*np.exp(-t/(d*.30)))[:,None]*1.1
    k=np.exp(-np.arange(int(1.6*SR))/SR/.42)[:,None]*wn(int(1.6*SR));k=flt(k,None,1400);x=x+.22*nz(ss.fftconvolve(x,k,axes=0)[:n]);return nz(np.tanh(x*1.6))*np.minimum(1,(d-t)/.4)[:,None]
def golpe(d=2.2):
    t=np.arange(int(d*SR))/SR;f=30+48*np.exp(-t*9);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.4)*np.minimum(1,t/.004);x+=.35*np.sin(2*np.pi*np.cumsum(f*2.02)/SR)*np.exp(-t*7);c=flt(wn(len(t)),None,900)[:,0]*np.exp(-t*38)*.8;return nz(np.stack([x+c]*2,1))
def cruje(d=1.2,f=(180,420,760,1350),seed=0,acel=1.):
    q=np.random.default_rng(seed);n=int(d*SR);p=np.zeros(n);t=0.
    while t<d-.03:
        p[int(t*SR)]=q.uniform(.4,1)*np.sin(np.pi*min(1,t/d))**.6;t+=q.uniform(.008,.017)*(1.4-acel*.7*t/d)
    x=np.zeros(n)
    for k,a in zip(f,(1,.8,.5,.35)):b,a_=ss.iirpeak(k*q.uniform(.9,1.1),9,fs=SR);x+=a*ss.lfilter(b,a_,p)*8
    x+=flt(p,1500,5000)*.3;return nz(np.stack([x,np.roll(x,90)],1))
def paso(peso=1.,seed=0):
    q=np.random.default_rng(seed);n=int(.35*SR);t=np.arange(n)/SR;x=np.sin(2*np.pi*(62/peso**.5+50*np.exp(-t*50))*t)*np.exp(-t*22)*peso+flt(q.normal(size=n),200,1100)*np.exp(-t*45)*.5+ss.lfilter(*ss.iirpeak(190*q.uniform(.8,1.2),6,fs=SR),q.normal(size=n)*np.exp(-t*70))*3;return np.stack([x*q.uniform(.6,1),x*q.uniform(.6,1)],1)*.5
def pagina(d=.6):
    n=int(d*SR);t=np.arange(n)/SR/d;x=wn(n);y=flt(x,1400,7500)*(np.sin(np.pi*t)**1.5*(.5+.5*np.interp(t,np.linspace(0,1,40),r.random(40)))) [:,None]+flt(x,300,1200)*(np.exp(-((t-.8)/.08)**2)*.7)[:,None];return nz(y)
def soplo(d=.75):
    n=int(d*SR);t=np.arange(n)/SR/d;x=flt(wn(n),350,3200);return nz(x*(np.minimum(1,t/.18)*np.exp(-np.maximum(0,t-.25)*4.5))[:,None])
def silbido(d=.7,a=500,b=3500):
    n=int(d*SR);t=np.arange(n)/SR/d;x=wn(n);return nz(flt(x,a,b)*(np.sin(np.pi*t**1.3)**2)[:,None])
E=lambda pts:np.interp(tt,*zip(*pts))
out_=E([(0,1),(9.6,1),(9.95,.35),(12.7,.35),(13,1),(18.35,1.15),(18.8,0),(29.2,0),(29.5,1),(36.1,1.15),(36.6,.6),(37.5,.22),(39.9,.18),(40.1,.05),(45.0,.03),(45.3,1.2),(50.4,1.25),(50.9,.0),(57.2,0)])
den=E([(0,0),(9.6,0),(9.95,.14),(12.8,.14),(13,0),(18.35,0),(18.8,1),(21,.75),(29.2,.75),(29.5,0),(50.4,0),(50.9,.12),(54,.05),(57.2,0)])
llu=flt(wn(N),900,9000)*.55+flt(wn(N),250,900)*.35;g=np.zeros((N,2));k=r.integers(0,N,9000);g[k,r.integers(0,2,9000)]=r.gamma(1.,.6,9000);g=flt(g,1800,6500)*2.2;llu=nz(llu*(1+.15*np.sin(tt*.9))[:,None]+g)*.55
vi=np.zeros((N,2))
for f0,sd in((330,1),(620,2),(180,3)):
    m=np.interp(tt,np.arange(0,FIN+1,.7),np.random.default_rng(sd).random(len(np.arange(0,FIN+1,.7))));vi+=flt(wn(N),f0*.8,f0*1.25,2)*(m**2)[:,None]
vi=nz(vi)*.8
ol=np.zeros((N,2));q=np.random.default_rng(4);t=0.
while t<FIN:
    d=q.uniform(2.6,4.4);n=int(d*SR);u=np.arange(n)/SR/d;x=flt(wn(n),60,700)+.35*flt(wn(n),700,4500)*(u**.5)[:,None];put(ol,x*(np.sin(np.pi*u**.55)**2)[:,None],t,q.uniform(.5,1));t+=q.uniform(1.2,2.4)
ol=nz(ol)*.9
am=llu*.75+vi*.6+ol*.85;dentro=flt(am,None,360,4)*1.5;AMB=am*out_[:,None]+dentro*den[:,None]*.55
# cama de lamparas y vigas dentro del arca / vela junto a la Biblia
FX=np.zeros((N,2))   # efectos puntuales
gaps=[];h=habla;i=0
while i<len(h):
    if h[i]<.5:
        j=i
        while j<len(h) and h[j]<.5:j+=1
        if j-i>90:gaps.append((i/1000,j/1000))
        i=j
    else:i+=1
print('pausas',[(round(a,2),round(b,2)) for a,b in gaps])
TR=[]
def pausa(t,mx=1.1):
    c=[g for g in gaps if g[1]>t-.05 and g[0]<t+mx];return max(t,c[0][0]+.01) if c else None
for k,(te,gi,di,po,sd) in enumerate(K.RAYOS):
    ins=18.8<te<29.2;t2=.12 if k==0 else pausa(te+.06);near=min(1,po) if not ins else .2
    if t2 is None or any(abs(t2-q)<.6 for q in TR):put(FX,trueno(3.,.15,sd),te+.25,.22 if not ins else .10);continue
    TR.append(t2);put(FX,trueno(4.2,near,sd),t2,(.95*near+.1) if not ins else .28)
print('truenos fuertes',[round(x,2) for x in TR])
for t,g in((4.96,1.),(36.09,1.),(9.72,.35),(45.2,.5),(50.55,.45)):put(FX,golpe(),t,g)
for t,g in((0.,.35),(5.2,.4),(12.72,.45),(17.8,.45),(29.25,.4),(45.0,.45)):put(FX,silbido(.8),t-.25,g*.5)
for t in(9.72,11.72,11.95,39.9,42.72):put(FX,pagina(.55),t,.30)
put(FX,silbido(1.1,90,1200),17.0,.8);x=flt(wn(int(1.5*SR)),80,6000)*(np.exp(-np.arange(int(1.5*SR))/SR*2.6))[:,None];put(FX,nz(x),17.28,.75)   # ola que rompe
for i in range(12):put(FX,paso(1.5 if i%3 else 1.1,i),12.95+i*.215+r.normal()*.02,.34)
for i in range(22):put(FX,paso(.45,i+40),29.6+i*.235+r.normal()*.03,.16)
for i,(t,g) in enumerate(((2.6,.25),(8.2,.25),(18.9,.30),(21.0,.12),(24.6,.10),(31.2,.18),(46.4,.22))):put(FX,cruje(1.1,seed=i),t,g)
put(FX,cruje(1.25,(95,210,390,820),seed=50,acel=1.2),34.85,.75);put(FX,cruje(.9,(120,260,520,1100),seed=51),35.25,.45)
for t,d,g in((26.0,.5,.10),(27.0,.4,.07)):put(FX,silbido(d,1200,6000),t,g)
put(FX,flt(wn(int(.10*SR)),2500,7000)*np.exp(-np.arange(int(.10*SR))/SR*40)[:,None],28.75,.05)
def brillo(f,d):
    t=np.arange(int(d*SR))/SR;x=sum(np.sin(2*np.pi*f*m*t+m)*np.exp(-t*(1.3+m*.5))/m**1.4 for m in(1,2.01,3.02,4.2));return nz(np.stack([x,np.roll(x,300)],1))*np.minimum(1,t/.02)[:,None]
put(FX,brillo(660,2.2),26.7,.10);put(FX,brillo(523,3.2),42.75,.14);put(FX,brillo(440,2.2),10.1,.10);put(FX,brillo(392,2.5),12.0,.12)
put(FX,soplo(),55.72,.55)
# ---------- musica
def mus(n,a,d,fi=.4,fo=.6):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(d),'-i',f'{WK}mus/{n}.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2).astype(float).copy();m=len(x);u=np.arange(m)/SR;return x*(np.minimum(1,u/fi)*np.clip((m/SR-u)/fo,0,1))[:,None]
M=np.zeros((N,2));IB='Ibn Al-Noor';SL='Tenebrous Brothers Carnival - Snake Lady';MB='Mystery Bazaar'
def norm(x,L):return x*db(L-lufs(x)[0])
put(M,norm(mus(IB,40.,18.6,.05,1.),-20),.0,1.);put(M,norm(mus(SL,75.5,11.6,1.2,1.2),-26),18.3,1.)
put(M,norm(mus(IB,64.,7.0,.5,.35),-20),29.3,1.);put(M,norm(mus(MB,80.,9.2,1.,.8),-23.5),36.7,1.)
put(M,norm(mus(IB,96.,5.6,.08,.7),-19),45.15,1.);put(M,norm(mus(MB,60.,6.9,.6,1.8),-23),50.3,1.)
M*=E([(0,1),(9.6,1),(10,.72),(12.7,.72),(13,.95),(15.4,1.05),(17.9,1.35),(18.4,.6),(57.2,1)])[:,None]
# ---------- niveles bajo la voz: musica -16 dB, efectos -18 dB; suben en las pausas
on=habla_s=np.interp(tt,np.arange(len(habla))/1000,habla)>.5
rms=lambda x:10*np.log10((x[on]**2).mean()+1e-12);rv=rms(V)
Lg=(1-env)[:,None]
M*=db(rv-16-rms(M));M=M*(1+Lg*.95)
S=AMB*.5+FX;S0=flt(S,None,16000);dk=db(-9.)
S1=AMB*db(rv-20-rms(AMB));k=np.abs(FX).max();FXg=FX/k*.62;fd=env[:,None]*(1-db(-15))
S=S1*(1+Lg*.9)+FXg*(1-fd);ex=rms(S)-(rv-18)
if ex>0:S=S1*db(-ex*.6)*(1+Lg*.9)+FXg*(1-env[:,None]*(1-db(-15-ex)))
print('bajo la voz: musica',round(rms(M)-rv,1),'dB, efectos',round(rms(S)-rv,1),'dB')
B=M+S;B*=np.minimum(1,np.clip((FIN-tt)/.9,0,1))[:,None]
# limitador SOLO en musica+efectos para que la suma no sature; la voz queda intacta
tope=db(-1.2);pk=np.abs(B).max(1);sala=np.maximum(tope-np.abs(V).max(1),.05);need=np.minimum(1,sala/(pk+1e-9));w=480;from scipy.ndimage import minimum_filter1d,uniform_filter1d
gl=uniform_filter1d(minimum_filter1d(need,w*2+1),w);B*=gl[:,None]
MX=V+B;print('mezcla',lufs(MX));sf.write(WK+'mezcla.wav',MX,SR,subtype='PCM_24');sf.write(WK+'fondo.wav',B,SR,subtype='PCM_24')
