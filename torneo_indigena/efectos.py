"""Efectos (muestras CC0 y sintesis propia) y mezcla final. La voz solo cambia de volumen."""
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from math import *
from guion import *
import rotulos as Q
from musica import GN
SR=48000; DUR=TF; N=int(DUR*SR); D='/tmp/w/aud/'; rg=np.random.RandomState(4); X=np.zeros((N,2)); A=np.zeros((N,2)); T=np.arange(N)/SR
def ld(n,rate=1.):
    a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); return a/(np.abs(a).max()+1e-9)
def put(b,a,t,g=1.,pan=0.,fi=.003,fo=.05):
    if t<0: a=a[int(-t*SR):]; t=0
    i=int(t*SR); a=a.copy(); f=int(fi*SR); a[:f]*=np.linspace(0,1,f)[:,None]; f=min(int(fo*SR),len(a)); a[-f:]*=np.linspace(1,0,f)[:,None]; m=min(len(a),N-i)
    if m>0: b[i:i+m]+=a[:m]*g*np.array([1-max(pan,0),1+min(pan,0)])
F_=lambda a,lo,hi: sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),a,axis=0)
noise=lambda d,lo,hi:F_(rg.normal(size=(int(d*SR),2)),lo,hi)
def cama(n,a,b,g,f=.18):
    """ambiente continuo entre a y b"""
    s=ld(n); r=np.sqrt((s**2).mean())+1e-6; s=s/r*.1; t=a
    while t<b: d=min(len(s)/SR,b-t+f); put(A,s[:int(d*SR)],t,g,0,f,f); t+=max(d-f,.2)
def olas(a,b,g,lo=140,hi=2600,per=2.2,fz=1.):
    d=b-a+.3; n=noise(d,lo,hi); t=np.arange(len(n))/SR; e=(.35+.65*np.clip(np.sin(2*pi*t/per+.6),0,1)**1.6*fz); put(A,n*e[:,None],a,g,0,.15,.3)
def viento(a,b,g): d=b-a+.3; n=noise(d,180,1100); t=np.arange(len(n))/SR; put(A,n*(.6+.4*np.sin(t*1.7+.5*np.sin(t*4.1)))[:,None],a,g,0,.2,.3)
def pajaros(a,b,g,sem):
    r=np.random.RandomState(sem)
    for _ in range(int((b-a)*2.6)):
        t0=r.uniform(a+.1,b-.35); f0=r.uniform(1900,3900); n=r.randint(1,4); p=r.uniform(-.7,.7)
        for k in range(n): d=r.uniform(.06,.13); t=np.arange(int(d*SR))/SR; f=f0*(1+r.uniform(-.25,.3)*t/d+.03*np.sin(2*pi*38*t)); s=np.sin(2*pi*np.cumsum(f)/SR)*np.sin(pi*t/d)**1.5; put(A,np.repeat(s[:,None],2,1),t0+k*(d+.04),g*r.uniform(.4,1),p)
def silbo(d=.4,lo=350,hi=3000): n=int(d*SR); t=np.arange(n)/SR; return noise(d,lo,hi)*(np.sin(np.clip(t/d,0,1)*pi)**2)[:,None]
def pasos(n,s,g):
    """un paso cada vez que un pie toca el suelo"""
    r=ld(s); e=np.sqrt(uniform_filter1d((r**2).mean(1),int(.02*SR))); pk=[]; 
    for i in np.argsort(-e): 
        if all(abs(i-j)>.25*SR for j in pk): pk.append(int(i))
        if len(pk)>=6: break
    t1=TN[n]+.62; k=0; t=t1
    while t>T0[n]+.55: c=pk[k%len(pk)]; put(X,r[max(c-int(.03*SR),0):c+int(.22*SR)],t,g,(-1)**k*.15,.004,.12); t-=.5714; k+=1
wh=ld('short-video-whoosh-01'); sl=ld('impact-slam-35'); bo=ld('cinematic-boom-01')
if __name__=='__main__':
    # duelo
    viento(0,T_ROTO,.55); cama('gentle-fire-crackling-01',0,T_ROTO,.55); cama('tension-drone-01',0,T_ROTO,.35,.5); hb=ld('horror-heartbeat-34'); put(X,hb[:int(3.5*SR)],4.2,.30,0,.1,.4)
    put(X,ld('transition-riser-01')[-int(2.2*SR):],T_ROTO-2.2,.35,0,.4,.02)
    # cristal
    put(X,ld('glass-crack-41')[:int(.5*SR)],T_ROTO-.16,.7); put(X,ld('glass-shatter-01'),T_ROTO-.01,1.05); put(X,ld('glass-ceramic-43'),T_ROTO+.12,.45,.3); put(X,bo,T_ROTO,.8,0,.002,.6)
    # America
    viento(T_ROTO,18.,.50); put(X,silbo(1.7,150,1400),T_ROTO+.2,.35); put(X,silbo(1.5,150,1400),16.7,.6)
    import america
    for i,(n,z) in enumerate(america.ZON.items()): put(X,ld('owner-2026-09-22-short-magic-sparkle')[:int(.8*SR)],z[0],.13,(-1)**i*.4,.003,.3); t=np.arange(int(.7*SR))/SR; put(X,np.repeat((np.sin(2*pi*[294,349,440,392,523,587,698,880][i]*t)*np.exp(-t*6))[:,None],2,1),z[0],.13)
    put(X,ld('reveal-impact-01'),10.98,.7); put(X,sl,13.92,.5); put(X,sl,15.16,.6)
    # las ocho tierras
    E={n:(T0[n]-.1,FIN[n]+.05) for n in ORD}
    a,b=E['taino']; olas(a,b,.60); pajaros(a,b,.05,1); cama('gentle-fire-crackling-01',a+1,b,.25)
    a,b=E['azteca']; cama('river-ambience-05',a,b,.45); cama('distant-bonfire-fire-crackling-01',a,b,.5); pajaros(a,b,.04,2); viento(a,b,.25)
    a,b=E['maya']; cama('grasshopper-01',a,b,.40); pajaros(a,b,.10,3); cama('animal-bird-03',a,b,.35); cama('gentle-fire-crackling-01',a+1,b,.35)
    a,b=E['inca']; viento(a,b,.95); pajaros(a,b,.03,4); cama('distant-bonfire-fire-crackling-01',a,b,.15)
    a,b=E['guarani']; cama('river-ambience-01',a,b,.55); cama('grasshopper-01',a,b,.35); pajaros(a,b,.11,5); cama('gentle-fire-crackling-01',a+.8,b,.35)
    a,b=E['mapuche']; viento(a,b,.75); cama('gentle-fire-crackling-01',a,b,.35); pajaros(a,b,.05,6)
    a,b=E['caribe']; olas(a,b,1.0,80,2200,1.7,1.4); viento(a,b,.35); pajaros(a,b,.03,7)
    a,b=E['muisca']; viento(a,b,.6); cama('water-stream-39',a,b,.22); cama('gentle-fire-crackling-01',a,b,.3); pajaros(a,b,.04,8)
    for i,n in enumerate(ORD):
        put(X,silbo(.75,200,1900),T0[n]-.22,.55,(-1)**i*.35); put(X,wh,T0[n]-.12,.22,(-1)**i*.3); g=GN[n]; put(X,sl,g,.50); put(X,bo[:int(1.2*SR)],g,.62,0,.002,.6); pasos(n,'footsteps-stone-01' if n in('azteca','maya','inca') else 'footsteps-sand-01',.34)
        for c,_ in Q.BD[n]: d=.32; t=np.arange(int(d*SR))/SR; put(X,noise(d,300,2600)*(np.exp(-t*8)*(.4+.6*np.abs(np.sin(t*2*pi*10))))[:,None],Q.TB[c]-.02,.42,.1)
    # fila, ejercitos y contadores
    viento(T_FILA,T_CUADRO,.45); cama('distant-bonfire-fire-crackling-01',T_FILA,TF,.40); viento(T_FINAL,TF,.35); put(X,silbo(.8,200,1900),T_FILA-.25,.5); put(X,sl,T_FILA+.05,.4)
    ms=ld('marching-footsteps-01'); put(X,ms[:int(3.6*SR)],50.55,.45,0,.1,.6); put(X,bo,50.55,.6); cu=ld('score-count-up-01'); put(X,cu[:int(2.6*SR)],50.62,.22,0,.02,.4)
    for i in range(48): t=50.62+(i/48)**.8*2.6; u=np.arange(int(.05*SR))/SR; put(X,np.repeat((np.sin(2*pi*(700+14*i)*u)*np.exp(-u*90))[:,None],2,1),t,.10,(-1)**i*.5)
    put(X,wh,T_CUADRO-.15,.35); put(X,sl,T_CUADRO+.05,.4)
    for i in range(8): put(X,silbo(.18,500,4000),T_CUADRO+.02+i*.05,.20,(-1)**i*.4)
    for i in range(4): put(X,ld('short-video-impact-01'),55.62+i*.17,.34,[-.5,-.2,.2,.5][i]); put(X,ld('owner-2026-09-22-short-magic-sparkle')[:int(.9*SR)],55.64+i*.17,.18)
    put(X,wh,T_FINAL-.12,.35); put(X,sl,59.10,.5); put(X,bo,59.10,.4); put(X,ld('logo-reveal-01'),T_LOGO+.40,.55); put(X,bo,T_LOGO+.42,.6)
    env=lambda f: np.interp(T,np.arange(0,DUR,.02),[f(x) for x in np.arange(0,DUR,.02)]); beds=lambda m,v:m*10**((v-pl.Meter(SR).integrated_loudness(m))/20); es=lambda x:np.repeat(x[:,None],2,1); M=pl.Meter(SR)
    v,sr=sf.read('/tmp/w/voz.wav'); assert sr==SR; v=v if v.ndim==1 else v[:,0]; v=np.r_[v,np.zeros(N)][:N]; g=-14-M.integrated_loudness(es(v[:int(63.6*SR)])); v=v*10**(g/20); print('ganancia voz %.2f dB pico %.2f'%(g,20*np.log10(np.abs(v).max())))
    mu,_=sf.read(D+'musica.wav'); mu=mu[:N]; fx=X*.85+A*1.15
    e=np.sqrt(uniform_filter1d(v**2,int(.03*SR))); s=np.clip(e/.036,0,1); s=maximum_filter1d(s,int(.12*SR)); s=uniform_filter1d(s,int(.16*SR)); dm,df=10**(-5.5*s/20),10**(-6*s/20)   # la voz abre hueco
    dip=lambda m,k:m-sosfilt(butter(1,[900,3800],'band',fs=SR,output='sos'),m,axis=0)*(k*s)[:,None]
    def nivel(m,d,k,obj):
        m=dip(m,k)*d[:,None]; pk=np.maximum(uniform_filter1d(np.sqrt((m**2).mean(1)),int(.3*SR)),1e-5); th=np.percentile(pk,60)*1.5; m=m*np.minimum(1,(th/pk)**.45)[:,None]; return beds(m,obj)
    mu=nivel(mu,dm,.35,-23.); fx=nivel(fx,df,.45,-26.); fade=env(lambda t:1-sm(t,TF-1.3,TF-.02)); bed=(mu+fx)*fade[:,None]
    ve=maximum_filter1d(np.sqrt(np.maximum(uniform_filter1d(v**2,int(.12*SR)),0)),int(.45*SR)); be=np.sqrt(np.maximum(uniform_filter1d((bed**2).mean(1),int(.12*SR)),0))+1e-6; cap=np.where(ve>.03,np.minimum(1,ve*10**(-7/20)/be),1.); cap=uniform_filter1d(-maximum_filter1d(-cap,int(.10*SR)),int(.10*SR)); bed*=cap[:,None]
    tot=np.abs(v[:,None]+bed).max(1); lim=.85; need=np.where(tot>lim,np.clip((lim-np.abs(v))/np.maximum(np.abs(bed).max(1),1e-6),0,1),1.); need=-maximum_filter1d(-need,int(.006*SR)); need=uniform_filter1d(need,int(.006*SR)); bed*=need[:,None]
    mix=v[:,None]+bed; print('LUFS voz %.1f musica %.1f efectos %.1f mezcla %.1f pico %.2f'%(M.integrated_loudness(es(v)),M.integrated_loudness(mu),M.integrated_loudness(fx),M.integrated_loudness(mix),20*np.log10(np.abs(mix).max())))
    r=lambda x:np.sqrt(np.maximum(uniform_filter1d((x if x.ndim==1 else x.mean(1))**2,int(.25*SR)),0))[::SR//4]; a,b=r(v),r(bed); k=a>.03; q=20*np.log10(a[k]/np.maximum(b[k],1e-6)); print('voz sobre fondo dB: min %.1f p5 %.1f mediana %.1f'%(q.min(),np.percentile(q,5),np.median(q)))
    sf.write(D+'mezcla.wav',mix.astype(np.float32),SR,subtype='FLOAT')
    for n,x in (('mu',mu),('fx',fx)): print(n,[round(float(20*np.log10(np.sqrt((x[int(p*SR):int((p+.8)*SR)]**2).mean())+1e-6)),1) for p in (0.5,5,7.8,9,12,16,19,23,26,30,33,35,38,41,44,51,55.6,59,64)])
