import numpy as np,soundfile as sf,pyloudnorm as pl,re
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly
from common import FREEZE,COL,ORDER,tw
sr=48000; T=63.5; N=int(T*sr); M=pl.Meter(sr); rng=np.random.default_rng(3); db=lambda x:10**(x/20)
v,_=sf.read('in/voz.wav')
# --- voz: solo volumen, constante dentro de cada frase; cambia unicamente en las pausas
src=open('an2.py').read().split("print('\\nLUFS")[0].replace('print(',"(lambda *a,**k:None)("); ns={}; exec(src.replace('-1.2/20','-1.7/20').replace('5.96/20','3.15/20'),ns); g=ns['g']
V=np.zeros(N); V[:len(v)]=v*g; lv=M.integrated_loudness(np.stack([v*g]*2,1))
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=sr,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,'low',fs=sr,output='sos'),x)
S=np.zeros((N,2))
def add(x,t,g=1.,pan=0.):
    i=int(t*sr); 
    if i<0: x=x[-i:]; i=0
    x=x[:max(0,N-i)]; S[i:i+len(x),0]+=x*g*np.sqrt((1-pan)/2)*1.414; S[i:i+len(x),1]+=x*g*np.sqrt((1+pan)/2)*1.414
tt=lambda d: np.arange(int(d*sr))/sr
def tick(hi): t=tt(.05); return (np.sin(2*np.pi*hi*t)*np.exp(-t*190)+.6*bp(rng.normal(size=len(t)),2500,7000)*np.exp(-t*320))*.5
def coin_():
    t=tt(.55); f=rng.uniform(3000,4100); return sum(a*np.sin(2*np.pi*f*r*t+rng.uniform(0,6))*np.exp(-t*d) for r,a,d in((1,.5,9),(1.52,.35,13),(2.13,.25,18),(2.9,.15,26)))*.5+bp(rng.normal(size=len(t)),3000,9000)*np.exp(-t*160)*.3
def whoosh(d,f0=300,f1=2600):
    n=int(d*sr); x=rng.normal(size=n); u=np.linspace(0,1,n); e=np.sin(np.pi*u**.8)**2; lo=bp(x,120,f0*2); hi=bp(x,f0*2,f1); w=np.sin(np.pi*u)**3; return (lo*(1-w*.5)+hi*w*.8)*e
def impact():
    t=tt(2.0); f=38+70*np.exp(-t*22); return np.tanh(1.7*np.sin(2*np.pi*np.cumsum(f)/sr)*np.exp(-t*2.6))+.35*lp(rng.normal(size=len(t)),900)*np.exp(-t*26)+.10*bp(rng.normal(size=len(t)),200,1500)*np.exp(-t*5)
def cloth(d):
    n=int(d*sr); x=bp(rng.normal(size=n),250,2600); u=np.arange(n)/sr; e=np.clip(np.sin(2*np.pi*3.1*u+.8*np.sin(2*np.pi*.7*u)),0,1)**4*.8+.12; f=np.minimum(1,np.minimum(u/.08,(d-u)/.3)); return x*e*f
def rise(d):
    t=tt(d+.3); u=np.minimum(1,t/d); f=55+75*u**1.4; x=np.sin(2*np.pi*np.cumsum(f)/sr)*.6+lp(rng.normal(size=len(t)),420)*1.2; return x*np.minimum(1,t/.05)*np.where(t<d,1,np.exp(-(t-d)*22))+np.where(t>=d,1,0)*np.sin(2*np.pi*95*t)*np.exp(-(np.maximum(t-d,0))*24)*.9
k=0; t=.1
while t<3.1: add(tick(1900 if k%2 else 1500),t,.55,-.5); t+=.105; k+=1
for i in range(6): add(tick(1200 if i%2 else 1000),.25+i*.5,.6,.5)
for i,q in enumerate(np.arange(3.6,6.8,.5)): add(tick(1700 if i%2 else 1350),q,.35)
for nc,p in((17,-.45),(18,.45)):
    for i in range(nc):
        q=.15+2.75*(i/nc)**.9+.55
        if q<3.12: add(coin_(),q,.30,p)
        else: add(coin_(),3.5+(q-3.12)*.7,.30,p)
wind=lp(rng.normal(size=(N)),520)*(.6+.4*np.sin(2*np.pi*.13*np.arange(N)/sr))*(.75+.25*np.sin(2*np.pi*.37*np.arange(N)/sr)); tim=np.arange(N)/sr
wg=np.interp(tim,[0,6.6,7.4,8.8,10,30,31.5,33,34,46,47,52.4,54,59.5,60],[.10,.12,.6,.5,.14,.12,.4,.35,.14,.15,.10,.10,.35,.22,0]); add(wind*wg*1.1,0,.8)
for q,d,g_ in[(5.25,.8,.5),(6.6,1.1,.9),(9.05,.7,.5),(11.6,.9,.4),(16.0,1.5,.7),(17.8,.6,.45),(21.15,.7,.5),(22.45,1.,.8),(30.1,1.5,.7),(33.65,1.1,.8),(36.15,.9,.7),(37.25,.9,.7),(39.1,.8,.6),(39.95,1.1,.7),(41.95,.8,.65),(45.75,.9,.85),(48.2,.9,.8),(52.4,1.4,.8),(53.25,.6,.4),(55.45,.6,.4),(57.5,.6,.4)]: add(whoosh(d),q,g_*.9,rng.uniform(-.3,.3))
for q,d,g_ in[(8.3,2.2,.55),(12,3.5,.18),(16.85,2.2,.55),(23.4,3,.16)]+[(COL[k][2]+.2,1.4,.42) for k in ORDER]+[(52.8,2.5,.4),(55.5,4,.2)]: add(cloth(d),q,g_*1.3,.2)
for q,d in[(24.65,1.35),(27.85,1.35)]+[(COL[k][2],.75) for k in ORDER[:-1]]+[(42.4,1.5)]: add(rise(d),q,.42)
for i in range(6): add(rise(.35),45.98+i*.09,.16,-.5+i*.2)
for a,b in[(9.55,10.7),(12.3,13.3),(18.1,19.1),(24.65,25.6),(27.85,28.9),(43.0,44.7)]:
    for q in np.arange(a,b,.055): add(tick(2600),q,.13)
for q in(49.2,50.7,52.0): t=tt(1.1); add(sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f,a,d in((720,.4,4),(1130,.25,5),(1890,.15,8))),q,.10,.3)
for a,_ in FREEZE: add(impact(),a,.72 if a>44 else 1.05)
add(impact(),5.75,.45); add(impact(),59.6,.5)
# --- musica: Hot Pursuit (Kevin MacLeod) reeditada sobre su pulso (0,4918 s)
h,_=sf.read('in/hp.wav'); B=.4918
Mu=np.zeros((N,2))
def seg(a,b,src_,f0=.05,f1=.05):
    n=int((b-a)*sr); i=int(src_*sr); x=h[i:i+n].copy(); n=len(x); e=np.ones(n); p=int(f0*sr); q=int(f1*sr); e[:p]=np.linspace(0,1,p); e[-q:]*=np.linspace(1,0,q); Mu[int(a*sr):int(a*sr)+n]+=x*e[:,None]
seg(0,33.14,0.,.02,.05); seg(33.76,46.75,239*B+.02,.03,.12); seg(46.65,63.5,94.3,.10,2.6)
low=np.stack([lp(Mu[:,c],900) for c in(0,1)],1); mx_=np.interp(tim,[0,3.5,8,20,22.55,22.7,46.6,46.8,52,54,63.5],[.75,.65,.45,.35,.30,0,0,.35,.3,0,0])[:,None]; Mu=Mu*(1-mx_)+low*mx_
au=np.interp(tim,[0,7,8.5,22.5,22.7,30,33.1,33.8,40,44.7,46.6,46.8,50.5,52.6,54,58,60,60.6,63.5],[2,1,-2,-1.5,.5,1,2,-1.5,-.3,.6,.4,8,10,8,1.5,2,2,-3,-12]); Mu*=db(au)[:,None]
Mu*=db(lv-8.2-M.integrated_loudness(Mu[:60*sr]))
env=np.sqrt(np.maximum(sosfiltfilt(butter(1,6,'low',fs=sr,output='sos'),V**2),0)); act=np.clip(env/db(-27),0,1); 
at=np.exp(-1/(.03*sr)); re_=np.exp(-1/(.30*sr)); step=48; a2=act[::step]; o=np.zeros(len(a2)); y=0
for i,x in enumerate(a2): c=(at if x>y else re_)**step; y=c*y+(1-c)*x; o[i]=y
duck=np.interp(np.arange(N),np.arange(len(o))*step,o); Mu*=db(-4.0*duck)[:,None]
S=np.stack([sosfilt(butter(2,28,'high',fs=sr,output='sos'),S[:,c]) for c in(0,1)],1); S*=db(lv-12-M.integrated_loudness(S[:60*sr])); S*=db(-1.5*duck)[:,None]
S=np.where(abs(S)>.30,np.sign(S)*(.30+.12*np.tanh((abs(S)-.30)/.12)),S)
bed=Mu+S; tot=bed+V[:,None]
# si la suma pasa de -1 dBTP se baja SOLO la cama (musica+efectos), nunca la voz
from scipy.ndimage import minimum_filter1d,gaussian_filter1d
lim=db(-1.0)
for _ in range(4):
    over=np.abs(resample_poly(bed+V[:,None],4,1,axis=0)).reshape(-1,4,2).max((1,2)) if True else 0
    room=np.clip(1-np.maximum(0,over-lim)/np.maximum(abs(bed).max(1),1e-3),0,1); r=gaussian_filter1d(minimum_filter1d(room,1200),200); bed*=r[:,None]
tot=bed+V[:,None]
print('voz LUFS',round(lv,2),'| mezcla',round(M.integrated_loudness(tot[:60*sr]),2),'| musica',round(M.integrated_loudness(Mu[:60*sr]),2),'| efectos',round(M.integrated_loudness(S[:60*sr]),2),'| pico dBTP',round(20*np.log10(abs(resample_poly(tot,4,1,axis=0)).max()),2))
def seg_(x,a,b): return 20*np.log10(np.sqrt((x[int(a*sr):int(b*sr)]**2).mean())+1e-9)
for a,b in[(0,3),(4,7),(9,15),(18,21),(23,30),(34,39),(39,44),(44.7,46.6),(47.6,52),(53.4,59.7)]: print(a,b,'voz-cama dB',round(seg_(V,a,b)-seg_(bed.mean(1),a,b),1),end=' | ')
sf.write('mix.wav',tot.astype(np.float32),sr,subtype='FLOAT'); sf.write('bed.wav',bed.astype(np.float32),sr,subtype='FLOAT')
