"""Efectos, publico y mezcla del capitulo 2. Voz -14 LUFS; musica 16 dB por debajo; efectos y publico 18 dB por debajo"""
import os,sys; H_=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(H_)
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter,sosfilt; from scipy.ndimage import maximum_filter1d,uniform_filter1d
from math import pi
from guion import *; import guion as G
SR=48000; DUR=TF; N=int(round(DUR*SR)); D=os.environ.get('AUD','/tmp/w2/aud/'); rg=np.random.RandomState(4); X=np.zeros((N,2)); PU=np.zeros((N,2))
_s=open(H_+'/efectos.py').read(); exec(_s[_s.index('def ld('):_s.index('# --- publico')]); exec(_s[_s.index('def trueno('):_s.index('for a,_,g in G.REL')])
ch=ld('crowd-cheer-43'); ap=ld('crowd-applause-01'); bed=np.zeros((N,2))
for k,(s,g) in enumerate(((ch,.8),(ap,.35),(ch,.8),(ch,.7),(ch,.6))):
    r=[1.,1.,.88,.78,1.12][k]; L=int(len(s)/r); a=np.stack([np.interp(np.linspace(0,len(s)-1,L),np.arange(len(s)),s[:,j]) for j in(0,1)],1); a=a[int(.35*SR):-int(.35*SR)]; f=int(.8*SR); wn=np.ones(len(a)); wn[:f]=np.sin(np.linspace(0,pi/2,f)); wn[-f:]=np.cos(np.linspace(0,pi/2,f)); t=-.9-.7*k
    while t<DUR:
        if t>0: put(bed,a*wn[:,None],t,g*rg.uniform(.85,1.1),rg.uniform(-.4,.4),.001,.001)
        elif t+len(a)/SR>0: put(bed,(a*wn[:,None])[int(-t*SR):],0,g,0,.001,.001)
        t+=(len(a)-f)/SR
lev=np.sqrt(uniform_filter1d((bed**2).mean(1),int(.4*SR)))+.02; bed=bed/lev[:,None]*.2; hum=noise(DUR,180,900)[:N]*.05
E=env(lambda t:energia(t)**1.25); E*=1-np.clip(np.minimum((T-TFZ)/.02,(TP-T)/.005),0,1); PU+=(bed+hum)*E[:,None]
for t,g in ((TPE-.02,1.1),(TD,.9),(w(132),.6),(TV_,.7),(TM_,.7),(TFR,.55),(T1V,.55)):
    for r,p in ((1.,-.2),(.86,.25),(1.15,0)): put(PU,ld('crowd-cheer-43',r),t+.02,g*.8,p,.003,.5)
put(PU,ld('crowd-ooh-01'),TCENA+.02,.50); put(PU,ld('crowd-groan-01'),TPER+.12,.45); put(PU,ld('crowd-laughter-22')[:int(1.7*SR)],35.55,.30,0,.05,.5); put(PU,ld('crowd-ooh-01'),TNV+.08,.40); put(PU,ld('crowd-laughter-22')[:int(1.2*SR)],w(187)-.35,.26,0,.1,.4)
r_=ld('crowd-cheer-43'); fin=env(lambda t:sm(t,TV-.05,TV+.25)); PU+=bed*(1.5*fin)[:,None]        # rugido final
for a,_,g in REL:
    if g<.45: continue
    put(X,trueno(3.0 if g>1 else 2.2,1.,g>.95),max(a,0),.45*g,rg.uniform(-.4,.4),.001,.6)
def lento(v,f): x=np.interp(T,np.arange(0,DUR+1,f),rg.uniform(.5,1,len(np.arange(0,DUR+1,f)))); return x*v
bo=ld('cinematic-boom-01'); sl=ld('impact-slam-35'); si=ld('short-video-impact-01'); re_=ld('reveal-impact-01'); wh=ld('short-video-whoosh-01'); mag=ld('owner-2026-09-22-short-magic-sparkle')
def tela(d=.55): n=int(d*SR); t=np.arange(n)/SR; return noise(d,250,2600)*(np.exp(-t*5)*(.45+.55*np.abs(np.sin(t*2*pi*8.5))))[:,None]
def silbo(d=.4): n=int(d*SR); t=np.arange(n)/SR; return noise(d,350,3000)*(np.sin(np.clip(t/d,0,1)*pi)**2)[:,None]
def tic(f,d=.05,g=1.): n=int(d*SR); t=np.arange(n)/SR; return np.repeat((np.sin(2*pi*f*t)*np.exp(-t*90)+.4*rg.normal(size=n)*np.exp(-t*400))[:,None],2,1)*g
def pop(f0,f1,d=.09): n=int(d*SR); t=np.arange(n)/SR; f=f0+(f1-f0)*t/d; return np.repeat((np.sin(2*pi*np.cumsum(f)/SR)*np.exp(-t*38)*np.clip(t/.002,0,1))[:,None],2,1)
def carton(d=.16): n=int(d*SR); t=np.arange(n)/SR; return noise(d,140,1800)*np.exp(-t*34)[:,None]*3+np.repeat((np.sin(2*pi*118*t)*np.exp(-t*30))[:,None],2,1)*.8
# viento en las telas
X+=noise(DUR,150,900)[:N]*(lento(.06,.6)*env(lambda t:1. if t<TFZ else .9 if T5<t<T8c else .35 if T11<t else .25))[:,None]*(1-np.clip(np.minimum((T-TFZ)/.02,(TP-T)/.005),0,1))[:,None]
for t in np.r_[np.arange(.7,5.8,.85),np.arange(LANDD+.4,T6b,.9),np.arange(T8+.2,T8c,.7),np.arange(TV_-1.5,T13,1.1)]: put(X,tela(.5),t,.10,rg.uniform(-.5,.5))
# mar de la playa
sea=noise(DUR,120,2200)[:N]*env(lambda t:(.05+.10*(.5+.5*np.sin((t-T6)*2.1))**2)*sm(t,T6,T6+.2)*(1-sm(t,T7-.15,T7+.1)))[:,None]; X+=sea
# golpes fuertes
for t,g in ((TPE,1.),(TC1,.6),(TD,1.),(LANDD,.7),(TPER,1.),(TV_,.8),(TM_,.8),(TDOCE,.4),(TFR,.8),(T1V,.6),(T_LOGO+.02,.8)): put(X,bo,t,.75*g,0,.001,.4); put(X,sl,t,.45*g,0,.001,.2)
put(X,re_,TD,.5); put(X,tela(.7),LANDD-.12,.5); put(X,silbo(.35),TD-.05,.4); put(X,si,TPER,.5); put(X,sl,TPER+.12,.35)
for t in (T1b,T1c,T3b,T3c,T4,T6b,T6c,T6d,T8b,T10c,T11,T12,T13b): put(X,wh,t-.12,.22,rg.uniform(-.4,.4))
ri=ld('transition-riser-01'); put(X,ri[-int(1.55*SR):],TPE-min(1.55,len(ri)/SR),.55,0,.25,.02); put(X,silbo(.55),TP-.10,.40)
# antorchas que se apagan
for i in range(8): put(X,silbo(.30),TCENA-.05+.05*i,.20,(-1)**i*.6)
# contador que corre y se clava en 88
last=-1
for t in np.arange(TC0,TC1,1/240):
    n=int(cuenta(t)[0]//2)
    if n!=last: last=n; put(X,tic(900+14*n),t,.20+.002*n)
put(X,ld('temple-bell-01'),TC1,.30); put(X,silbo(1.2),T4b,.25)
fu=ld('gentle-fire-crackling-01'); put(X,fu[:int((T6-LANDD)*SR)],LANDD,.16,0,.2,.2)
# panel de resultado
for i in range(14): put(X,tic(1100+30*i),T5b+.05+.055*i,.10)
put(X,sl,T8b+.0,.12)
# cajita, telefono, grada
put(X,silbo(.24),TCJ-.24,.25); put(X,carton(),TCJ+.03,.85); put(X,carton(.09),TCJ+.15,.45)
for i in range(7): put(X,tic(1500+90*(i%3),.03),T9b+.35+.19*i,.10,.1)
put(X,tela(.5),TNV-.02,.55); put(X,wh,TNV-.10,.35); put(X,tela(.7),w(132)-.03,.70); put(X,noise(.5,90,420)*np.exp(-np.arange(int(.5*SR))/SR*7)[:,None],w(132),.9)
sg=ld('stone-door-grind-02'); mg=ld('stone-mill-grinding-01'); ig=ld('iron-gate-01')
for t,p in ((T10b-.1,.3),(T10c-.22,-.3)): put(X,sg[:int(1.1*SR)],t,.60,p,.03,.25); put(X,mg[:int(1.2*SR)],t,.32,p,.05,.3); put(X,ig[:int(1.2*SR)],t,.32,p,.01,.3); put(X,sl,t+.92,.35,p)
for t in (T11,T12): put(X,mg[:int(1.4*SR)],t,.16,0,.1,.6); put(X,silbo(1.0),t,.2)
# reloj: engranaje y campana de las doce
for i,t in enumerate(np.arange(T13+.05,T13c-.1,.25)): put(X,tic(2100 if i%2 else 1600,.04),t,.16,.15 if i%2 else -.15)
be=ld('temple-bell-01')
for t,g in ((TDOCE,.75),(TDOCE+.95,.5),(TDOCE+1.9,.32)): put(X,be,t,g,0,.001,.6)
# burbujas
for i,b in enumerate(G.BUR):
    if b[2]>T14-.1: put(X,pop(420+45*(i%6),900+60*(i%6)),b[2]+.05,.28,(b[0]/4))
put(X,silbo(.6),TUN-.15,.35); put(X,mag,T1V,.30); put(X,mag,T15+.7,.20); put(X,be,T_LOGO+.05,.35,0,.001,.8)
def beds(m,v): return m*10**((v-pl.Meter(SR).integrated_loudness(m))/20)
v,sr=sf.read('/tmp/w2/voz.wav'); n2=int(round(len(v)*SR/sr)); from scipy.signal import resample_poly; v=resample_poly(v,160,147)[:N]; v=np.r_[v,np.zeros(N)][:N]
es=lambda x:np.repeat(x[:,None],2,1); g=-14-pl.Meter(SR).integrated_loudness(es(v[:int(TV*SR)])); v=v*10**(g/20); print('ganancia voz %.2f dB, pico %.2f'%(g,20*np.log10(np.abs(v).max())))
mu,_=sf.read(D+'musica.wav'); mu=mu[:N]; fx=PU+X*.85
e=np.sqrt(uniform_filter1d(v**2,int(.03*SR))); s=np.clip(e/.036,0,1); s=maximum_filter1d(s,int(.12*SR)); s=uniform_filter1d(s,int(.14*SR)); dm,df=10**(-8.*s/20),10**(-8.*s/20)
dip=lambda m,k: m-sosfilt(butter(1,[900,3800],'band',fs=SR,output='sos'),m,axis=0)*(k*s)[:,None]
def nivel(m,d,k,obj,ex=.45):
    m=dip(m,k); pk=np.maximum(uniform_filter1d(np.sqrt((m**2).mean(1)),int(.3*SR)),1e-5); th=np.percentile(pk,55); m=m*np.where(pk>th,(th/pk)**ex,np.minimum((th/pk)**.30,2.))[:,None]*d[:,None]; return beds(m,obj)
mu=nivel(mu,dm,.35,-30.); fx=nivel(fx,df,.45,-32.,.35)
# tras la ultima palabra la grada y el golpe final pueden crecer un poco
up=env(lambda t:1+1.1*sm(t,TV-.02,TV+.15)); fade=env(lambda t:1-sm(t,T_LOGO+.55,TF-.02)); bed=(mu+fx)*(fade*up)[:,None]
ve=maximum_filter1d(np.sqrt(np.maximum(uniform_filter1d(v**2,int(.12*SR)),0)),int(.45*SR)); be_=np.sqrt(np.maximum(uniform_filter1d((bed**2).mean(1),int(.12*SR)),0))+1e-6; cap=np.where(ve>.03,np.minimum(1,ve*10**(-9/20)/be_),1.); cap=uniform_filter1d(-maximum_filter1d(-cap,int(.10*SR)),int(.10*SR)); bed*=cap[:,None]
tot=np.abs(v[:,None]+bed).max(1); lim=.85; need=np.where(tot>lim,np.clip((lim-np.abs(v))/np.maximum(np.abs(bed).max(1),1e-6),0,1),1.); need=-maximum_filter1d(-need,int(.006*SR)); need=uniform_filter1d(need,int(.006*SR)); bed*=need[:,None]
mixt=v[:,None]+bed; M=pl.Meter(SR); print('LUFS voz %.1f musica %.1f efectos %.1f mezcla %.1f pico %.2f'%(M.integrated_loudness(es(v)),M.integrated_loudness(mu),M.integrated_loudness(fx),M.integrated_loudness(mixt),20*np.log10(np.abs(mixt).max())))
r=lambda x:np.sqrt(np.maximum(uniform_filter1d((x if x.ndim==1 else x.mean(1))**2,int(.25*SR)),0))[::SR//4]; a,b=r(v),r(bed); k=a>.03; q=20*np.log10(a[k]/np.maximum(b[k],1e-6)); print('voz sobre fondo dB: min %.1f p5 %.1f mediana %.1f'%(q.min(),np.percentile(q,5),np.median(q)))
sf.write(D+'mezcla.wav',mixt.astype(np.float32),SR,subtype='FLOAT'); sf.write(D+'fondo.wav',bed.astype(np.float32),SR)
for n,x in (('mu',mu),('fx',fx),('pub',PU),('x',X)): print(n,[round(float(20*np.log10(np.sqrt((x[int(p*SR):int((p+.8)*SR)]**2).mean())+1e-6)),1) for p in (0.1,3,5.2,6.2,8,12.9,14.2,16.7,17.2,20,25,29,30.05,30.6,35.4,39.4,40.7,42,45.7,50.2,53,57.7,62,63.2,66,68.35)])
