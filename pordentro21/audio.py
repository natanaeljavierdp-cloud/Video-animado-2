"""Mezcla: voz -14 LUFS, música -16 dB y efectos -18 dB respecto a la voz, con ducking. audio.py CARPETA_S"""
import sys,numpy as np,soundfile as sf,subprocess,pyloudnorm as pyln
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import minimum_filter1d,uniform_filter1d
S=sys.argv[1]; SR=48000; T=79.5; N=int(T*SR); rs=np.random.RandomState(1); meter=pyln.Meter(SR); db=lambda d:10**(d/20)
v,_=sf.read(S+'/audio/v48.wav'); v=np.pad(v,(0,max(0,N-len(v))))[:N]; 
for _ in range(4):
    v=v*db(-17.01-meter.integrated_loudness(v)); a=np.abs(v); g=np.minimum(1,db(-1.5)/np.maximum(a,1e-6)); w=int(.006*SR); g=uniform_filter1d(minimum_filter1d(g,2*w+1),w); v=v*g   # solo volumen: baja un instante los picos
print('voz estéreo',meter.integrated_loudness(np.stack([v,v],1)),20*np.log10(np.abs(v).max()))
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
nz=lambda d:rs.randn(int(d*SR)); tt=lambda d:np.arange(int(d*SR))/SR
fx=np.zeros((N+SR*4,2))
def put(x,t,g=1,pan=0):
    i=int(t*SR); x=x*g; f=min(len(x)//4,240); x=x.copy(); x[:f]*=np.linspace(0,1,f)**.5 if f else 1; x[-f:]*=np.linspace(1,0,f); fx[i:i+len(x),0]+=x*np.cos((pan+1)*np.pi/4)*1.2; fx[i:i+len(x),1]+=x*np.sin((pan+1)*np.pi/4)*1.2
def bat(): t=tt(.35); return (np.sin(2*np.pi*(430*t))*np.exp(-t*55)+.8*np.sin(2*np.pi*1180*t)*np.exp(-t*70)+.5*np.sin(2*np.pi*2350*t)*np.exp(-t*100)+.9*bp(nz(.35),900,6000)*np.exp(-t*110))*.9
def whoosh(d=.7,lo=300,hi=3500,up=True):
    x=nz(d);n=len(x);k=np.linspace(0,1,n); env=np.sin(np.pi*k**(.7 if up else 1.4))**2; o=np.zeros(n)
    for a in range(6): c=lo*(hi/lo)**((a+.5)/6); o+=bp(x,c*.75,c*1.3)*np.exp(-((k if up else 1-k)-(a+.5)/6)**2*28)
    return o*env*1.6
def pop(f=420): t=tt(.16); return np.sin(2*np.pi*(f*t+900*t*t*3))*np.exp(-t*32)
def thud(f=70,d=.45): t=tt(d); return np.sin(2*np.pi*(f*t-18*t*t))*np.exp(-t*11)+.35*lp(nz(d),700)*np.exp(-t*32)
def boing(): t=tt(.6); return .6*np.sin(2*np.pi*(190*t+9*np.sin(2*np.pi*13*t)*np.exp(-t*4)))*np.exp(-t*6)
def tick(f=2100): t=tt(.03); return np.sin(2*np.pi*f*t)*np.exp(-t*180)
def ding(f=1250,d=1.1): t=tt(d); return sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for a,m,k in ((.6,1,4),(.35,2.76,6),(.2,5.4,9)))
def tamb(f=105,slap=False):
    t=tt(.55); return (np.sin(2*np.pi*(f*t+14*(1-np.exp(-t*30))*.4))*np.exp(-t*8.5)+.5*np.sin(2*np.pi*f*1.59*t)*np.exp(-t*14)+.35*bp(nz(.55),300,2500)*np.exp(-t*70)) if not slap else (bp(nz(.55),700,3800)*np.exp(-t*42)*1.2+.4*np.sin(2*np.pi*330*t)*np.exp(-t*24))
def crowd(d,ex=1.):
    n=int(d*SR); o=np.zeros(n); k=np.arange(n)/SR
    for f,b in ((420,.5),(700,.45),(1100,.4),(1700,.25),(2600,.12)): m=np.interp(k,np.arange(0,d+1,.23),rs.uniform(.5,1.,len(np.arange(0,d+1,.23)))); o+=bp(rs.randn(n),f*.7,f*1.4)*b*m
    return o*ex
def fade(x,a,b): n=len(x); a=int(a*SR); b=int(b*SR); x=x.copy(); x[:a]*=np.linspace(0,1,a)**2; x[-b:]*=np.linspace(1,0,b)**2; return x
def creak(d=.7): t=tt(d); f=180+60*np.sin(2*np.pi*1.1*t); s=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*(.5+.5*np.sin(2*np.pi*17*t)); return bp(s,350,1800)*np.sin(np.pi*t/d)**2*.6
def cloth(d=.8): t=tt(d); return bp(nz(d),250,1800)*(np.abs(np.sin(2*np.pi*3.4*t))**3)*np.sin(np.pi*t/d)*1.1
# --- montaje
put(fade(crowd(9.9),.05,.9),0,.75)
for t,p in ((1.4,-.4),(3.5,.4),(6.0,-.4)): put(cloth(1.5),t,.9,p)
put(whoosh(1.1),8.5,.7); put(whoosh(1.2,200,2600),9.75,1.0); put(bat(),9.72,.8); put(whoosh(.8),11.3,1.2)
for t,f in ((11.62,380),(12.2,430),(12.8,480),(14.45,520)): put(pop(f),t,.8)
put(whoosh(1.3,500,5000),12.75,.5); put(boing(),16.45,.8); put(whoosh(.45,300,3000,False),17.95,.9); put(pop(300),18.38,1.2); put(bat(),18.4,.7)
sea=lp(nz(4.2),900)*(.55+.45*np.sin(2*np.pi*.42*tt(4.2)+1)); put(fade(sea,.5,.7),18.6,1.1); put(creak(),19.1,.8,.3); put(creak(.9),20.9,.8,-.2); put(thud(60),20.72,.4)
put(whoosh(.5),22.2,.6); put(bat(),23.62,.8); put(fade(crowd(3.2),.3,.9),23.7,.4); put(whoosh(.9,200,4000),25.0,.6)
put(fade(crowd(3.6),.3,.8),27.0,.45); put(ding(980,.7),29.6,.7); put(ding(740,.7),30.1,.7)
put(whoosh(.55,300,2500,False),30.8,.8); put(thud(75),31.37,1.5); put(boing(),31.45,.5); put(pop(360),32.0,.8)
put(whoosh(.6),32.95,.5); put(fade(crowd(3.4,1.),.3,.5),35.1,1.1); 
for i in range(26): put(tick(700+rs.rand()*900)+0,39.0+rs.rand()*.62,.5,rs.uniform(-.7,.7))
put(whoosh(.9,300,4500),38.95,1.1); put(boing(),39.95,.4); put(pop(700),41.85,1.0); put(whoosh(.5),42.05,.7)
put(ding(1500,1.0),43.12,.8,-.2); put(thud(110,.2),43.12,.5); put(ding(1380,1.0),44.18,.8,.2); put(thud(105,.2),44.18,.5)
put(whoosh(1.5,250,1600),45.2,.6); put(sum(np.pad(ding(f,.9)*.35,(int(k*.07*SR),int((5-k)*.07*SR))) for k,f in enumerate((1760,2217,2637,3322,3520,4434))),45.75,.6)
for i in range(60): t=47.2+i*.105+rs.rand()*.03; t<53.2 and put(lp(nz(.06),500)*np.exp(-tt(.06)*60)*1.6,t,.35+.45*min(1,max(0,(t-49)/2)),rs.uniform(-.7,.7))
for i in range(34): put(tick(1500+i*28),49.75+1.15*(i/33)**.8,.6)
put(ding(1320,.9),50.95,.8); 
for i in range(18): put(tick(1700+i*30),53.75+1.2*(i/17)**.8,.5)
put(ding(1320,.9),55.0,.7); put(sum(np.pad(ding(f,1.0)*.5,(int(k*.09*SR),int((4-k)*.09*SR))) for k,f in enumerate((1047,1319,1568,2093))),55.85,.6); put(ding(1568,1.),57.6,.6)
put(whoosh(.5),60.0,.5); put(tamb(),60.95,.7); put(tamb(140),61.3,.5)
for t,s in ((64.0,0),(64.22,1),(64.36,1)): put(tamb(108,bool(s)),t,.7)
put(creak(.5),64.5,.7); put(thud(120,.25),65.02,1.1); put(tick(900),65.04,1.); 
n=int(1.75*SR); k=np.arange(n)/SR; ro=bp(rs.randn(n),180,1500)*(.6+.4*np.sign(np.sin(2*np.pi*np.cumsum(9+16*k)/SR)))*np.linspace(.2,1,n); put(fade(ro,.1,.7),65.4,.8)
for t in (67.05,67.83,68.58,69.33): put(whoosh(.4,400,3500),t-.2,.55)
put(fade(crowd(10.2),.6,.7),69.3,.75); 
for t in (69.6,70.6): put(cloth(1.6),t,.7)
put(bat(),71.45,.7); 
for t in (73.24,73.74,74.56): put(pop(420),t-.03,.8)
fx=fx[:N]
m,_=sf.read(S+'/audio/mus.wav'); m=m[:N]
if m.ndim==1: m=np.stack([m,m],1)
# niveles medidos sobre la voz activa
act=lambda x:meter.integrated_loudness(x)
m*=db(-14-16-act(m)); MD,FD=1.,-2.2
# picos de efectos bajo control
f_=np.abs(fx).max(1); g=np.minimum(1,(np.percentile(f_,99.0))/np.maximum(f_,1e-6)); g=uniform_filter1d(minimum_filter1d(g,2*240+1),240); fx*=g[:,None]; fx*=db(-14-18-act(fx))
# ducking: sigue la envolvente de la voz
e=np.sqrt(np.maximum(uniform_filter1d(v**2,int(.05*SR)),0)); on=(e>db(-37)).astype(float); on=uniform_filter1d(minimum_filter1d(1-on,1),1); on=1-on
k=np.zeros(N); up=1-np.exp(-1/(.03*SR)); dn=1-np.exp(-1/(.35*SR)); s=0
from itertools import islice
step=48; oo=on[::step]; ks=np.zeros(len(oo)); a1=1-np.exp(-step/(.03*SR)); a2=1-np.exp(-step/(.35*SR))
for i,x in enumerate(oo): s+= (x-s)*(a1 if x>s else a2); ks[i]=s
k=np.interp(np.arange(N),np.arange(len(oo))*step,ks)
mg=db(7*(1-k)-MD*k)   # con voz: ~-17.5 dB; en los huecos sube
fg=db(5*(1-k)-FD*k)
end=np.ones(N); q=int(.9*SR); end[-q:]=np.linspace(1,0,q)**1.5
mix=np.stack([v,v],1)*1.0; mm=m*mg[:,None]; ff=fx*fg[:,None]
va=k>.9; r=lambda x:10*np.log10((x[va]**2).mean()); print('con voz: musica',r(mm.mean(1))-r(v),'efectos',r(ff.mean(1))-r(v))
mix=mix+(mm+ff)*end[:,None]; p=np.abs(mix).max(1); g=np.minimum(1,db(-1.2)/np.maximum(p,1e-6)); g=uniform_filter1d(minimum_filter1d(g,2*240+1),240); mix*=g[:,None]
print('mezcla',meter.integrated_loudness(mix),20*np.log10(np.abs(mix).max())); sf.write(S+'/audio/mix.wav',mix,SR,subtype='PCM_24')
