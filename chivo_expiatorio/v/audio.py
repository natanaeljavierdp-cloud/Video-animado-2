"mezcla: voz natural (solo volumen) + musica grabada + efectos hechos aqui. python audio.py voz.wav carpeta_musica salida_dir"
import numpy as np,sys,subprocess,soundfile as sf,os; from scipy.signal import butter,sosfilt,fftconvolve; from scipy.ndimage import gaussian_filter1d as g1,maximum_filter1d as mx1,minimum_filter1d as mn1
import pyloudnorm as pyln
VO,MU,OD=sys.argv[1:4]; SR=48000; END=75.0; N=int(END*SR); rng=np.random.default_rng(7); t_=np.arange(N)/SR
def load(p,ch): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac',str(ch),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,ch).astype(float)
v=load(VO,1)[:,0]; v=np.pad(v,(0,N-len(v))); M=pyln.Meter(SR); PK=.93
# volumen por frase (constante dentro de cada frase, cambia solo en los silencios): nada de compresor
_e=g1(mx1(np.abs(v),int(.10*SR)),SR*.01); _q=_e<np.abs(v).max()*.02; _c=[0]; _i=np.flatnonzero(np.diff(_q.astype(int))); _r=[(a,b) for a,b in zip(_i[:-1],_i[1:]) if _q[(a+b)//2] and b-a>.03*SR]; _c+=[(a+b)//2 for a,b in _r]+[N]; pk=[np.abs(v[a:b]).max()+1e-6 for a,b in zip(_c[:-1],_c[1:])]
def ride(G): 
    k=np.ones(N)
    for a,b,p in zip(_c[:-1],_c[1:],pk): k[a:b]=min(G,PK/p) if p>.02 else 1
    return g1(k,SR*.006)
G=1.
for _ in range(12): G*=10**((-14-M.integrated_loudness(np.c_[v,v]*ride(G)[:,None]))/20)
_k=ride(G); v=v*_k; print('frases',len(pk),'volumen dB min/max',round(20*np.log10(min(PK/max(pk),G)),2),round(20*np.log10(G),2),'LUFS',round(M.integrated_loudness(np.c_[v,v]),2),'pico',round(np.abs(v).max(),3))
sos=lambda f,k,o=4: butter(o,f,k,fs=SR,output='sos'); bp=lambda x,a,b,o=2: sosfilt(sos((a,b),'band',o),x); lp=lambda x,a,o=4: sosfilt(sos(a,'low',o),x); hp=lambda x,a,o=2: sosfilt(sos(a,'high',o),x)
S=np.zeros((N,2)); tt=lambda d:np.arange(int(d*SR))/SR; nz=lambda d:rng.normal(0,1,int(d*SR))
def put(x,t,g=1.,pan=0.):
    x=np.asarray(x); x=x if x.ndim==2 else np.c_[x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)]*1.414; i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if n>0: S[i:i+n]+=x[:n]*g
ir=np.c_[nz(2.6),nz(2.6)]*np.exp(-tt(2.6)*2.6)[:,None]; ir=np.c_[lp(ir[:,0],3200),lp(ir[:,1],3200)]; ir/=np.sqrt((ir**2).sum(0))
def rev(x,w=.35): x=np.r_[x,np.zeros(int(1.8*SR))]; return np.c_[x,x]+w*np.c_[fftconvolve(x,ir[:,0])[:len(x)],fftconvolve(x,ir[:,1])[:len(x)]]
def boom(f0=88,f1=33,d=2.2,cl=.35): t=tt(d); f=f1+(f0-f1)*np.exp(-t*8); x=np.tanh(1.6*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.1)); return rev(x+cl*lp(nz(d),700)*np.exp(-t*14),.5)
def whoosh(d=.8,a=250,b=2400): t=tt(d)/d; return np.c_[bp(nz(d),a,b),bp(nz(d),a,b)]*(np.sin(np.pi*t)**2*.8)[:,None]
def slow(d,f,s): r=np.random.default_rng(s); k=int(d*f)+4; return np.interp(tt(d)*f,np.arange(k),r.random(k))
def wind(d,s=0): 
    a=slow(d,.7,s)*.7+.3; x=bp(nz(d),140,620)*1.1+bp(nz(d),500,1500)*.25*slow(d,1.3,s+1); y=bp(nz(d),140,620)*1.1+bp(nz(d),500,1500)*.25*slow(d,1.1,s+2); e=np.clip(np.minimum(tt(d)/.5,(d-tt(d))/.5),0,1); return np.c_[x,y]*(a*e)[:,None]
def sandg(d): return hp(nz(d),3500)*.10*slow(d,2.,4)*np.clip(np.minimum(tt(d)/.4,(d-tt(d))/.4),0,1)
def fire(d,s=1.):
    x=lp(nz(d),260)*.55*(.6+.4*slow(d,6,3)); r=rng
    for _ in range(int(d*17)): k=r.integers(0,len(x)-900); n=r.integers(90,700); x[k:k+n]+=r.normal(0,1,n)*np.exp(-np.arange(n)/n*6)*r.uniform(.05,.55)**1.6
    return hp(x,90)*np.clip(np.minimum(tt(d)/.3,(d-tt(d))/.3),0,1)*s
def hoof(): d=.20; t=tt(d); return lp(nz(d),520)*np.exp(-t*42)*1.5+bp(nz(d),1500,6000)*np.exp(-t*24)*.30*np.sin(np.pi*np.minimum(t/.06,1)/2)+np.sin(2*np.pi*78*t)*np.exp(-t*34)*.5
def steps(a,b,per,g=.5,pan=0.):
    t=a
    while t<b: put(hoof(),t+rng.uniform(-.015,.015),g*rng.uniform(.6,1.),pan+rng.uniform(-.15,.15)); t+=per/4
def foot(): d=.32; t=tt(d); return (lp(nz(d),380)*np.exp(-t*20)+bp(nz(d),1200,5000)*np.sin(np.pi*t/d)**2*.22)
def paper(d=.75): t=tt(d); return bp(nz(d),900,7500)*np.sin(np.pi*t/d)**1.3*(.5+.5*slow(d,38,8))*.7
def cloth(d=.7): t=tt(d); return bp(nz(d),220,1900)*np.sin(np.pi*t/d)**1.6*(.55+.45*slow(d,16,9))
def rope(d=.35): t=tt(d); return bp(nz(d),500,2600)*np.sin(np.pi*t/d)*(np.sin(2*np.pi*34*t)>0)*.35
def candle(d): return (lp(nz(d),180)*.25*slow(d,9,5)+bp(nz(d),2500,6500)*.012)*np.clip(np.minimum(tt(d)/.4,(d-tt(d))/.4),0,1)
def shimmer(d=1.3,f=1318.):
    t=tt(d); x=sum(a*np.sin(2*np.pi*f*r*t+p)*np.exp(-t*k) for r,a,k,p in((1,.5,3,0),(1.5,.35,3.6,1),(2.01,.25,4.4,2),(2.99,.12,6,.4))); return rev(x*np.minimum(t/.05,1)*.5,.7)
def drone(d,f=55.): t=tt(d); return np.c_[np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*1.5*t+1)+.25*np.sin(2*np.pi*f*2.003*t),np.sin(2*np.pi*f*1.003*t)+.5*np.sin(2*np.pi*f*1.497*t+1)+.25*np.sin(2*np.pi*f*2*t)]*(np.clip(np.minimum(t/.8,(d-t)/.8),0,1)*(.7+.3*np.sin(t*1.9)))[:,None]
def blow(): d=.55; t=tt(d); return np.c_[bp(nz(d),350,3400),bp(nz(d),350,3400)]*(np.minimum(t/.06,1)*np.exp(-np.maximum(t-.16,0)*9))[:,None]*1.1
def clay(): t=tt(.25); return (np.sin(2*np.pi*820*t)*.5+np.sin(2*np.pi*1360*t+1)*.3)*np.exp(-t*34)+hp(nz(.25),3000)*np.exp(-t*120)*.3
# --- efectos en su sitio
put(wind(9.6,1),0,.9); put(sandg(9.),0,1.); put(whoosh(1.4,120,1300),.0,1.); [put(whoosh(.5,200,1600),x-.25,.55) for x in(2.35,4.35)]; put(boom(),5.42,1.9); put(drone(2.7,55),6.4,.20)
put(whoosh(.7,150,1500),8.9,.9); put(wind(10.3,5),9.1,.45); put(fire(10.2),9.3,.55); [put(whoosh(1.,120,900),x,.8,) for x in(13.9,14.9,15.8)]; put(cloth(),11.85,.9); put(whoosh(.7,120,900),16.8,.6)
put(candle(1.6),19.1,1.); put(paper(),18.95,1.3); put(shimmer(),19.55,.22); put(wind(6.4,9),20.4,.45); steps(20.6,21.6,1.6,.35); put(cloth(.5),21.5,.8); put(clay(),22.05,.45,.2); put(clay()*.8,22.32,.4,-.2); steps(22.95,24.2,.62,.55,.35); put(cloth(.95),23.7,1.7,.2); put(whoosh(.5,200,1500),24.4,.5)
put(drone(4.1,41.2),26.1,.33); put(wind(4.2,12),26.1,.22); [put(lp(foot(),900),x,.42,-.1) for x in(27.0,27.75,28.5,29.25)]
put(wind(10.,15),30.,.5); put(whoosh(1.6,110,800),32.6,1.1); put(cloth(.8),30.5,.6); put(paper(),34.25,1.3); put(shimmer(1.4,1174.),35.0,.22); put(candle(2.2),34.6,1.)
put(whoosh(1.7,90,700),36.7,1.5); put(whoosh(1.1,120,900),37.7,.9); put(boom(80,31,1.0,.2)[:int(1.15*SR)]*np.linspace(1,0,int(1.15*SR))[:,None]**1.5,40.17,1.7)
put(wind(6.2,21),40.85,1.); put(sandg(6.),40.9,1.2); steps(40.95,43.1,.70,.55,-.1); [put(foot(),x,.5,.25) for x in(41.2,41.9,42.6)]; put(rope(),41.4,.8,.1); put(rope(.45),43.15,.9,-.3); steps(43.1,45.,.68,.42,.1); steps(45.,46.4,.66,.16); put(shimmer(1.4,1046.),45.4,.2)
put(whoosh(1.4,100,900),46.6,1.); put(paper(1.),46.95,.9); put(shimmer(1.6,1318.),47.5,.26); put(candle(7.),46.8,1.); put(paper(),48.25,1.3); put(shimmer(1.2,1174.),49.5,.16)
put(fire(4.),51.3,.5); put(whoosh(1.2,90,900),54.5,1.6); put(fire(.9),54.6,1.2); [put(cloth(.35),55.2+.1*i,.45,(-.6,.6)[i%2]) for i in range(5)]; put(boom(74,34,1.6,.2),57.45,.55); put(whoosh(.7,120,1000),57.1,.6)
put(paper(),59.1,1.3); put(sandg(3.5),59.4,1.); put(wind(4.2,31),59.4,.45); put(whoosh(1.3,100,900),59.3,.9); put(shimmer(1.6,1318.),60.3,.24); put(candle(6.6),62.4,1.2); put(sandg(1.2),63.5,.9); put(paper(1.05),64.55,1.1); put(blow(),68.42,1.5); put(hp(nz(1.1),2500)*np.exp(-tt(1.1)*4.5)*.05,68.72,1.)
# --- musica
def mus(f,a,b,s0,fi,fo,db=0.):
    x=load(f'{MU}/{f}',2)[int(s0*SR):int((s0+b-a)*SR)]; n=len(x); t=np.arange(n)/SR; e=np.clip(t/fi,0,1)*np.clip((b-a-t)/fo,0,1); e=np.sin(e*np.pi/2); r=np.sqrt((x**2).mean()); y=np.zeros((N,2)); i=int(a*SR); y[i:i+n]=(x*e[:,None])[:N-i]/r*10**(db/20); return y
m=mus('Ibn_Al-Noor.mp3',0,27.2,0,.15,1.6)+mus('Ibn_Al-Noor.mp3',29.7,40.17,36.,1.2,.05,1.)+mus('Snake_Lady.mp3',40.9,52.4,76.,.9,1.6,-.5)+mus('Mystery_Bazaar.mp3',50.9,75,8.,1.4,3.2,-.5)
# --- niveles medidos mientras habla, con ducking fuerte
env=g1(mx1(np.abs(v),int(.09*SR)),SR*.030); act=np.clip(env/(np.abs(v).max()*.14),0,1); act=g1(mx1(act,int(.12*SR)),SR*.05); R=lambda x,w:10*np.log10((x[w]**2).mean()+1e-12); w=act>.9; vo=R(v,w)
def fit(x,target,duck):
    y=x*(10**(-(duck*act)/20))[:,None]; a=np.abs(y).max(1); ww=w&(g1(a,2400)>.02*a.max()); return y*10**((vo+target-R(y.mean(1),ww))/20)
m=fit(m,-16,8); S=fit(S,-18,8)
soft=lambda x,l,r=.12:np.where(np.abs(x)>l,np.sign(x)*(l+r*np.tanh((np.abs(x)-l)/r)),x)
for _ in range(6): S=soft(S*10**((vo-18-R(S.mean(1),w))/20*.8),.38)
print('musica dB vs voz',round(R(m.mean(1),w)-vo,2),'efectos',round(R(S.mean(1),w)-vo,2)); bed=m+S; LIM=.94; pv=np.abs(v); print('muestras de voz sobre el limite',int((pv>LIM).sum())); room=np.maximum(LIM-pv,0); gb=np.minimum(1,room/(np.abs(bed).max(1)+1e-9)); gb=g1(mn1(gb,int(.012*SR)),SR*.002); bed*=np.minimum(gb,1)[:,None]; mix=v[:,None]+bed; e=np.clip((END-t_)/.4,0,1); mix*=e[:,None]
os.makedirs(OD,exist_ok=True); print('mezcla LUFS',round(M.integrated_loudness(mix),2),'pico',round(np.abs(mix).max(),3)); sf.write(OD+'/mix.wav',mix,SR,'PCM_24'); sf.write(OD+'/bed.wav',bed,SR,'PCM_24'); sf.write(OD+'/voz.wav',v,SR,'PCM_24')
