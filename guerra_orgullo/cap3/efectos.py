"""Efectos, publico y mezcla del capitulo 3. Voz -14 LUFS intacta (solo volumen); musica 16 dB por debajo; efectos 18 dB por debajo"""
import os,sys; C_=os.path.dirname(os.path.abspath(__file__)); H_=os.path.dirname(C_); sys.path.insert(0,H_); sys.path.insert(0,C_)
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter,sosfilt,resample_poly; from scipy.ndimage import maximum_filter1d,uniform_filter1d
from math import pi
from guion import *; import guion as G
SR=48000; DUR=TF; N=int(round(DUR*SR)); D=os.environ.get('AUD','/tmp/w3/aud/'); rg=np.random.RandomState(4); X=np.zeros((N,2)); PU=np.zeros((N,2)); TL=T16+.55
_s=open(H_+'/efectos.py').read(); exec(_s[_s.index('def ld('):_s.index('# --- publico')]); exec(_s[_s.index('def trueno('):_s.index('for a,_,g in G.REL')])
_c=open(H_+'/cap2/efectos.py').read(); exec(_c[_c.index('def lento('):_c.index('# viento en las telas')]); exec(_c[_c.index("ch=ld('crowd-cheer-43')"):_c.index('E=env(')])
def energia(t):
    e=esc(t)[0]
    if t<T2: return 0.
    if t<T3: return .95
    if t<T4: return .30
    return dict(zip(ESC,(0,1,.3,.30,.55,.40,.95,.80,.5,.62,.62,.62,.62,.62,.62,.7,.65,.22,.45,.35,.45,.55,.55,.7,1.)))[e]
PU+=(bed+hum)*env(energia)[:,None]
for t,g in ((T2+.12,1.),(w(23)+.05,.6),(w(45),1.),(w(65),.6),(w(75),.6),(w(88),.6),(w(104),.6),(w(105),.6),(w(107),.6),(w(137),.5),(TL,1.)):
    for r,p in ((1.,-.2),(.86,.25)): put(PU,ld('crowd-cheer-43',r),t,g*.8,p,.003,.5)
put(PU,ld('crowd-ooh-01'),w(23)+.5,.5); put(PU,ld('crowd-ooh-01'),w(145),.4); put(PU,ld('crowd-groan-01'),w(13)+.1,.35)
# 1 viento de grada vacia, planta rodadora
bl=ld('blizzard-wind-01'); put(X,bl[:int((T2+.1)*SR)],0,.75,0,.15,.15); X+=noise(DUR,220,1100)[:N]*(lento(.10,.7)*env(lambda t:1. if t<T2 else .25))[:,None]
for t in np.arange(.5,4.4,.42): put(X,noise(.16,900,5200)*np.exp(-np.arange(int(.16*SR))/SR*22)[:,None],t,.30,-.7+1.4*t/4.4)
for t in np.r_[np.arange(.4,4.4,.8),np.arange(T6+.1,T8,.75),np.arange(T9,T12b,.95),np.arange(T13b,T14,.8),np.arange(T15,T16,1.1)]: put(X,tela(.5),t,.13,rg.uniform(-.5,.5))
# cortes
for t in (T2+.05,T3,T4,T5,T7,T8,T9b,T10,T10b,T11,T11b,T12,T13,T14,T15,T15b,T15c): put(X,wh,t-.12,.22,rg.uniform(-.4,.4))
# 3 sello
put(X,sl,w(13),1.,0,.001,.3); put(X,bo,w(13),.6,0,.001,.4); put(X,noise(.12,200,3000)*np.exp(-np.arange(int(.12*SR))/SR*40)[:,None],w(13),1.)
# 4 terremoto, losas, escalera
sg=ld('stone-door-grind-02'); mg=ld('stone-mill-grinding-01'); rk=ld('rock-crumbling-01')
put(X,trueno(3.,1.,False),T4,.9); put(X,rk[:int(2.6*SR)],T4+.1,.7,.2,.05,.4); put(X,sg[:int(2.2*SR)],T4+.4,.6,-.3,.05,.3); put(X,mg[:int(3.3*SR)],T4b-.1,.65,0,.1,.5); put(X,rk[:int(2.8*SR)],T4b+.2,.6,-.3,.05,.6); put(X,trueno(3.4,1.,False),T4b,.9)
for i in range(14): put(X,sl,T4b+.15+.2*i,.16+.01*i,(-1)**i*.4,.001,.2)
for t,g in ((w(23),1.),(w(45),1.),(TL,1.),(w(145),.6),(w(137),.7),(w(65),.35),(w(75),.35),(w(88),.35),(w(104),.4),(w(105),.4),(w(107),.4)): put(X,bo,t,.7*g,0,.001,.4)
# 5 vuelo
put(X,silbo(3.6),T5+.3,.55); ri=ld('transition-riser-01'); L_=min(1.7,len(ri)/SR); put(X,ri[-int(L_*SR):],w(45)-L_,.5,0,.25,.02)
put(X,re_,w(45),.5); put(X,tela(.8),w(45)+.02,.7); put(X,tela(.7),w(45)+.4,.5)
# 7 y 10 burbujas
for i,t in enumerate(np.arange(T7+.05,T8,.075)): put(X,pop(420+45*(i%6),900+60*(i%6)),t,.24,rg.uniform(-.7,.7))
for i,t in enumerate(np.arange(T10+.2,T11-.1,.14)): put(X,pop(440+45*(i%6),940+60*(i%6)),t,.20,rg.uniform(-.7,.7))
put(X,mg[:int(.8*SR)],T7+.5,.3,0,.05,.3)
put(X,silbo(1.7),T8,.7)
# pasos en el marmol
for t in np.r_[np.arange(T9,T12,.26),np.arange(T12,w(104),.24),np.arange(T13b+.3,T14,.3),np.arange(T15b,T16,.28)]: put(X,noise(.06,180,1500)*np.exp(-np.arange(int(.06*SR))/SR*70)[:,None],t,.35,rg.uniform(-.3,.3))
for c in (104,105,107): put(X,mag,w(c),.30); put(X,sl,w(c),.3,0,.001,.2)
# 13 telefono
for i in range(8): put(X,tic(1500+90*(i%3),.03),w(117)+.05+(w(121)-w(117))*i/8,.45,.1)
put(X,pop(500,1300,.12),TENV,.8); put(X,silbo(.5),TENV+.02,.5); put(X,mg[:int(.8*SR)],T13b+.2,.35,0,.05,.3); put(X,sl,T13b+.45,.45)
# 14 cincuenta burbujas y una sola losa
r5=np.random.RandomState(9)
for i,t in enumerate(np.sort(T14+.15+(w(137)-T14-.5)*r5.rand(50))): put(X,pop(420+45*(i%6),900+60*(i%6)),t,.24,r5.uniform(-.7,.7))
put(X,silbo(.6),w(137)-.45,.5); put(X,sl,w(137),.7); put(X,mag,w(137),.4)
# 16 puertas
ig=ld('iron-gate-01'); be=ld('temple-bell-01'); put(X,sg[:int(1.6*SR)],T16-.05,.6,0,.05,.5); put(X,ig[:int(1.2*SR)],T16,.3,0,.02,.3); put(X,mag,TL,.5); put(X,be,TL,.45,0,.001,.8); put(X,re_,TL,.5)
for n_,x_ in(('PU',PU),('X',X)): print(n_,np.isnan(x_).sum())
def beds(m,v): return m*10**((v-pl.Meter(SR).integrated_loudness(m))/20)
v,sr=sf.read('/tmp/w3/voz.wav'); v=v if v.ndim==1 else v.mean(1); g_=np.gcd(SR,sr); v=resample_poly(v,SR//g_,sr//g_)[:N] if sr!=SR else v[:N]; v=np.r_[v,np.zeros(N)][:N]
es=lambda x:np.repeat(x[:,None],2,1); g=-14-pl.Meter(SR).integrated_loudness(es(v[:int(TV*SR)])); v=v*10**(g/20); print('ganancia voz %.2f dB, pico %.2f'%(g,20*np.log10(np.abs(v).max())))
mu,_=sf.read(D+'musica.wav'); mu=np.r_[mu,np.zeros((N,2))][:N]; fx=PU*.8+X
e=np.sqrt(np.maximum(uniform_filter1d(v**2,int(.03*SR)),0)); s=np.clip(e/.036,0,1); s=maximum_filter1d(s,int(.12*SR)); s=uniform_filter1d(s,int(.14*SR)); d=10**(-8.*s/20)
dip=lambda m,k: m-sosfilt(butter(1,[900,3800],'band',fs=SR,output='sos'),m,axis=0)*(k*s)[:,None]
def nivel(m,d,k,obj,ex=.45):
    m=dip(m,k); pk=np.maximum(uniform_filter1d(np.sqrt((m**2).mean(1)),int(.3*SR)),1e-4); th=np.percentile(pk,55); m=m*np.where(pk>th,(th/pk)**ex,np.minimum((th/pk)**.45,3.))[:,None]*d[:,None]; return beds(m,obj)
mu=nivel(mu,d,.35,-30.); fx=nivel(fx,d,.45,-32.,.35)
up=env(lambda t:1+1.1*sm(t,TV-.02,TV+.15)); fade=env(lambda t:1-sm(t,TF-.55,TF-.02)); bed=(mu+fx)*(fade*up)[:,None]
ve=maximum_filter1d(np.sqrt(np.maximum(uniform_filter1d(v**2,int(.12*SR)),0)),int(.45*SR)); be_=np.sqrt(np.maximum(uniform_filter1d((bed**2).mean(1),int(.12*SR)),0))+1e-6; cap=np.where(ve>.03,np.minimum(1,ve*10**(-9/20)/be_),1.); cap=uniform_filter1d(-maximum_filter1d(-cap,int(.10*SR)),int(.10*SR)); bed*=cap[:,None]
tot=np.abs(v[:,None]+bed).max(1); lim=.85; need=np.where(tot>lim,np.clip((lim-np.abs(v))/np.maximum(np.abs(bed).max(1),1e-6),0,1),1.); need=-maximum_filter1d(-need,int(.006*SR)); need=uniform_filter1d(need,int(.006*SR)); bed*=need[:,None]
mixt=v[:,None]+bed; M=pl.Meter(SR); print('LUFS voz %.1f musica %.1f efectos %.1f mezcla %.1f pico %.2f'%(M.integrated_loudness(es(v)),M.integrated_loudness(mu),M.integrated_loudness(fx),M.integrated_loudness(mixt),20*np.log10(np.abs(mixt).max())))
r=lambda x:np.sqrt(np.maximum(uniform_filter1d((x if x.ndim==1 else x.mean(1))**2,int(.25*SR)),0))[::SR//4]; a,b=r(v),r(bed); k=a>.03; q=20*np.log10(a[k]/np.maximum(b[k],1e-6)); print('voz sobre fondo dB: min %.1f p5 %.1f mediana %.1f'%(q.min(),np.percentile(q,5),np.median(q)))
al=20*np.log10(np.sqrt(np.maximum(uniform_filter1d((mixt**2).mean(1),int(.2*SR)),1e-12))[::SR//20]); print('punto mas callado',round(al[2:-8].min(),1),'dB en',round((al[2:-8].argmin()+2)/20,2),'s')
sf.write(D+'mezcla.wav',mixt.astype(np.float32),SR,subtype='FLOAT'); sf.write(D+'fondo.wav',bed.astype(np.float32),SR)
