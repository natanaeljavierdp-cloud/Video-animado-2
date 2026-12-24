"""Efectos (muestras CC0 y sintesis propia), publico y mezcla final"""
import numpy as np, soundfile as sf, pyloudnorm as pl, json
from scipy.signal import butter, sosfilt, resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from guion import *
import guion as G
SR=48000; DUR=TF; N=int(DUR*SR); D='/tmp/w/aud/'; rg=np.random.RandomState(4); X=np.zeros((N,2)); PU=np.zeros((N,2))
def ld(n,rate=1.):
    a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); return a/(np.abs(a).max()+1e-9)
def put(b,a,t,g=1.,pan=0.,fi=.003,fo=.05):
    i=int(t*SR); a=a.copy(); f=int(fi*SR); a[:f]*=np.linspace(0,1,f)[:,None]; f=min(int(fo*SR),len(a)); a[-f:]*=np.linspace(1,0,f)[:,None]; m=min(len(a),N-i); 
    if m>0: b[i:i+m]+=a[:m]*g*np.array([1-max(pan,0),1+min(pan,0)])
F_=lambda a,lo,hi: sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),a,axis=0)
def noise(d,lo,hi): return F_(rg.normal(size=(int(d*SR),2)),lo,hi)
T=np.arange(N)/SR; env=lambda f: np.interp(T,np.arange(0,DUR,.02),[f(x) for x in np.arange(0,DUR,.02)])
# --- publico: cama de muchas voces solapadas cuyo volumen sigue la energia de la escena
bed=np.zeros((N,2)); ch=ld('crowd-cheer-43'); ap=ld('crowd-applause-01'); 
for k,(s,g) in enumerate(((ch,.8),(ap,.35),(ch,.8),(ch,.7),(ch,.6))):
    r=[1.,1.,.88,.78,1.12][k]; L=int(len(s)/r); a=np.stack([np.interp(np.linspace(0,len(s)-1,L),np.arange(len(s)),s[:,j]) for j in(0,1)],1); a=a[int(.35*SR):-int(.35*SR)]; f=int(.8*SR); w=np.ones(len(a)); w[:f]=np.sin(np.linspace(0,pi/2,f)); w[-f:]=np.cos(np.linspace(0,pi/2,f)); t=5.6-.7*k
    while t<DUR:
        if t>0: put(bed,a*w[:,None],t,g*rg.uniform(.85,1.1),rg.uniform(-.4,.4),.001,.001)
        t+=(len(a)-f)/SR
lev=np.sqrt(uniform_filter1d((bed**2).mean(1),int(.4*SR)))+.02; bed=bed/lev[:,None]*.2   # iguala la cama
hum=noise(DUR,180,900)*.05
E=env(lambda t:0 if t<5.9 else energia(t)**1.25*sm(t,5.9,6.6) if t<TV-.1 else .35+1.0*sm(t,TV-.1,TV+.45)); PU+=(bed+hum)*E[:,None]
for c in ORD: put(PU,ch,NOMT[c]+.02,.30+.018*ORD.index(c),rg.uniform(-.3,.3))
for c,t in (('do',TN7),('pr',TN8)): 
    for r,p in ((1.,-.2),(.86,.25),(1.15,0)): put(PU,ld('crowd-cheer-43',r),t+.02,.62,p)     # misma fuerza para los dos
put(PU,ld('crowd-ooh-01'),T6+.35,.30)
# --- truenos sintetizados
def trueno(d=3.2,g=1.,cerca=False):
    n=int(d*SR); t=np.arange(n)/SR; a=rg.normal(size=(n,2)); low=sosfilt(butter(2,[28,170],'band',fs=SR,output='sos'),a,axis=0); mod=np.interp(t,np.arange(0,d+.1,.09),np.abs(rg.normal(size=len(np.arange(0,d+.1,.09)))+.7)); o=low*(mod*np.exp(-t*1.5)*np.clip(t/.03,0,1))[:,None]*5
    if cerca: cr=sosfilt(butter(2,[300,5500],'band',fs=SR,output='sos'),a,axis=0); q=np.interp(t,np.arange(0,d+.1,.018),(rg.rand(len(np.arange(0,d+.1,.018)))**3)*2); o+=cr*(q*np.exp(-t*8))[:,None]*1.5
    return o/np.abs(o).max()*g
for a,_,g in G.REL:
    if abs(a-T6)<.2: put(X,trueno(3.4,1.,True),a,1.0,0,.001,.4)
    elif a>T6 and a<T6+1: put(X,trueno(2.6,.8,True),a+.05,.6,.3,.001,.4)
    else: put(X,trueno(2.8,.6),a+.35,.42*g,rg.uniform(-.6,.6),.02,.5)
# --- viento, mar, banderas, fuego
def lento(v,f): x=np.interp(T,np.arange(0,DUR+1,f),rg.uniform(.5,1,len(np.arange(0,DUR+1,f)))); return x*v
X+=noise(DUR,150,900)[:N]*(lento(.075,.6)*env(lambda t:1.25*(1-sm(t,5.5,7))+.28))[:,None]
X+=noise(DUR,90,500)[:N]*(.11*(1+.6*np.sin(T*2*pi*.55))*env(lambda t:1-sm(t,1.5,3.2)))[:,None]
put(X,noise(3.6,400,3200)*(np.linspace(0,1,int(3.6*SR))**2.2)[:,None],2.7,.16); put(X,ld('transition-riser-01'),max(6.25-len(ld('transition-riser-01'))/SR,2.4),.30)
fu=ld('gentle-fire-crackling-01'); t=6.
while t<DUR: put(X,fu,t,.075,0,.3,.3); t+=max(len(fu)/SR-.35,1)
def tela(d=.55): n=int(d*SR); t=np.arange(n)/SR; return noise(d,250,2600)*(np.exp(-t*5)*(.45+.55*np.abs(np.sin(t*2*pi*8.5))))[:,None]
def silbo(d=.4): n=int(d*SR); t=np.arange(n)/SR; return noise(d,350,3000)*(np.sin(np.clip(t/d,0,1)*pi)**2)[:,None]
sl=ld('impact-slam-35'); bo=ld('cinematic-boom-01'); wh=ld('short-video-whoosh-01')
for i in range(16): put(X,silbo(.35),2.74+.05*i,.10,(-1)**i*.5)
for c in ORD:
    put(X,wh,CON[c]-.30,.26,rg.uniform(-.4,.4)); put(X,silbo(.42),LAND[c]-.42,.26); put(X,sl,LAND[c],.42); put(X,bo[:int(1.2*SR)],LAND[c],.55,0,.002,.6); put(X,tela(),LAND[c]+.02,.30)
put(X,ld('reveal-impact-01'),6.25,.6); put(X,ld('owner-2026-09-22-short-magic-sparkle'),W[21][1],.22); put(X,ld('owner-2026-09-22-short-magic-sparkle'),TCOR-.2,.25); put(X,ld('short-video-impact-01'),TCOR,.5)
# columnas que se apagan y portones
for i,c in enumerate(NAMES):
    if c not in('do','pr'): put(X,bo[:int(.5*SR)],T6+.2+.045*i,.10,(-1)**i*.6,.001,.3)
sg=ld('stone-door-grind-02'); mg=ld('stone-mill-grinding-01'); put(X,sg[:int(1.4*SR)],T6+1.3,.55,.3,.05,.3); put(X,sg[:int(1.4*SR)],T6+1.85,.55,-.3,.05,.3); put(X,mg[:int(2.2*SR)],T6+1.3,.30,0,.1,.5); put(X,ld('iron-gate-01'),T6+1.32,.30); put(X,sl,T7-.05,.45)
for t in FLT: put(X,mg[:int(1.6*SR)],t,.20,0,.1,.8); put(X,silbo(1.2),t,.20)
put(X,bo,T9+2.6,.5); put(X,ld('temple-bell-01'),T9+2.05,.22)
def beds(m,v):
    L=pl.Meter(SR).integrated_loudness(m); return m*10**((v-L)/20)
# --- mezcla
v,sr=sf.read('/tmp/w/voz.wav'); v=v if v.ndim==1 else v[:,0]; v=np.r_[v,np.zeros(N)][:N]
es=lambda x:np.repeat(x[:,None],2,1)   # voz identica en ambos canales
g=-14-pl.Meter(SR).integrated_loudness(es(v[:int(TV*SR)])); v=v*10**(g/20); print('ganancia voz %.2f dB, pico %.2f'%(g,20*np.log10(np.abs(v).max())))
mu,_=sf.read(D+'musica.wav'); mu=mu[:N]; fx=PU*1.0+X*.85
# compresion lateral: la voz abre hueco a musica y publico
e=np.sqrt(uniform_filter1d(v**2,int(.03*SR))); s=np.clip(e/.036,0,1); s=maximum_filter1d(s,int(.12*SR)); s=uniform_filter1d(s,int(.16*SR)); dm,df=10**(-5.5*s/20),10**(-6.5*s/20)
# hueco en la zona de la voz
dip=lambda m,k: m-sosfilt(butter(1,[900,3800],'band',fs=SR,output='sos'),m,axis=0)*(k*s)[:,None]
def nivel(m,d,k,obj):
    m=dip(m,k)*d[:,None]; pk=np.maximum(uniform_filter1d(np.sqrt((m**2).mean(1)),int(.3*SR)),1e-5); th=np.percentile(pk,60)*1.5; m=m*np.minimum(1,(th/pk)**.45)[:,None]; return beds(m,obj)
mu=nivel(mu,dm,.35,-23.); fx=nivel(fx,df,.45,-26.)
fade=env(lambda t:1-sm(t,TV+1.0,TF)); bed=(mu+fx)*fade[:,None]
# tope: mientras hay voz, el fondo queda al menos 7 dB por debajo
ve=maximum_filter1d(np.sqrt(np.maximum(uniform_filter1d(v**2,int(.12*SR)),0)),int(.45*SR)); be=np.sqrt(np.maximum(uniform_filter1d((bed**2).mean(1),int(.12*SR)),0))+1e-6; cap=np.where(ve>.03,np.minimum(1,ve*10**(-7/20)/be),1.); cap=uniform_filter1d(-maximum_filter1d(-cap,int(.10*SR)),int(.10*SR)); bed*=cap[:,None]
# limite solo sobre musica/efectos para no tocar la voz
tot=np.abs(v[:,None]+bed).max(1); lim=.85; need=np.where(tot>lim,np.clip((lim-np.abs(v))/np.maximum(np.abs(bed).max(1),1e-6),0,1),1.); need=-maximum_filter1d(-need,int(.006*SR)); need=uniform_filter1d(need,int(.006*SR)); bed*=need[:,None]
mix=v[:,None]+bed; M=pl.Meter(SR); print('LUFS voz %.1f musica %.1f efectos %.1f mezcla %.1f pico %.2f'%(M.integrated_loudness(es(v)),M.integrated_loudness(mu),M.integrated_loudness(fx),M.integrated_loudness(mix),20*np.log10(np.abs(mix).max())))
# claridad: voz frente a fondo por segundo cuando hay voz
r=lambda x:np.sqrt(np.maximum(uniform_filter1d((x if x.ndim==1 else x.mean(1))**2,int(.25*SR)),0))[::SR//4]; a,b=r(v),r(bed); k=a>.03; q=20*np.log10(a[k]/np.maximum(b[k],1e-6)); print('voz sobre fondo dB: min %.1f p5 %.1f mediana %.1f'%(q.min(),np.percentile(q,5),np.median(q)))
sf.write(D+'mezcla.wav',mix.astype(np.float32),SR,subtype='FLOAT')
for n,x in (('mu',mu),('fx',fx)): print(n,[round(float(20*np.log10(np.sqrt((x[int(p*SR):int((p+1)*SR)]**2).mean())+1e-6)),1) for p in (0.5,4,6.5,9,12,20,30,40,48,51.3,53.8,56.8,58.8,62,67,69.6)])
