import numpy as np,sys,subprocess,soundfile as sf,os; from scipy.signal import butter,sosfilt,fftconvolve; from scipy.ndimage import gaussian_filter1d as g1, maximum_filter1d as mx1
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import plan,pyloudnorm as pyln
SR=48000; N=(int(round(plan.END*30))+105)*1600; rng=np.random.default_rng(7); T=plan.T
def load(p,ch): r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac',str(ch),'-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,ch).astype(float)
v=load('assets/voz.mp3',1)[:,0]; out=[];p=0
for c,d in plan.CUTS: k=int(c*SR); out+=[v[p:k],np.zeros(int(d*SR))]; p=k; print('corte',c,'nivel dB',20*np.log10(np.abs(v[k-400:k+400]).max()+1e-9))
out.append(v[p:]); v=np.concatenate(out); v=np.pad(v,(0,max(0,N-len(v))))[:N]
M=pyln.Meter(SR); g=10**((-14-M.integrated_loudness(np.c_[v,v]))/20); v*=g; print('ganancia voz dB',20*np.log10(g),'pico',np.abs(v).max())
sos=lambda f,k,o=4: butter(o,f,k,fs=SR,output='sos'); bp=lambda x,a,b,o=2: sosfilt(sos((a,b),'band',o),x); lp=lambda x,a,o=4: sosfilt(sos(a,'low',o),x); hp=lambda x,a,o=2: sosfilt(sos(a,'high',o),x)
S=np.zeros((N,2))
def put(x,t,g=1.,pan=0.):
    x=np.asarray(x); x=x if x.ndim==2 else np.c_[x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)]*1.414; i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i); 
    if n>0: S[i:i+n]+=x[:n]*g
tt=lambda d: np.arange(int(d*SR))/SR; nz=lambda d: rng.normal(0,1,int(d*SR))
ir=np.c_[nz(2.6),nz(2.6)]*np.exp(-tt(2.6)*2.6)[:,None]; ir=np.c_[lp(ir[:,0],3500),lp(ir[:,1],3500)]; ir/=np.sqrt((ir**2).sum(0))
def rev(x,w=.35): x=np.r_[x,np.zeros(int(1.8*SR))]; return np.c_[x,x]+w*np.c_[fftconvolve(x,ir[:,0])[:len(x)],fftconvolve(x,ir[:,1])[:len(x)]]
def boom(f0=95,f1=32,d=2.2,cl=.5): t=tt(d); f=f1+(f0-f1)*np.exp(-t*9); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.1); x=np.tanh(1.7*x); return rev(x+cl*lp(nz(d),900)*np.exp(-t*16),.4)
def far(d=2.8): t=tt(d); x=lp(nz(d),230)*np.exp(-t*2.2)*(1-np.exp(-t*60))*3; return rev(x,.7)
def riser(d): t=tt(d)/d; x=bp(nz(d),300,2600)*t**2.6*.5+np.sin(2*np.pi*np.cumsum(70+240*t**2)/SR)*t**2*.25; x[-300:]*=np.linspace(1,0,300); return np.c_[x,np.roll(x,211)]
def whoosh(d=.7,a=400,b=3200): t=tt(d)/d; e=np.sin(np.pi*t)**2; return bp(nz(d),a,b)*e*.8
def seafx(d): t=tt(d); a=lp(nz(d),650)*(.5+.5*np.sin(2*np.pi*t/4.1-.6))**1.5+.35*lp(nz(d),280); b=lp(nz(d),650)*(.5+.5*np.sin(2*np.pi*t/4.9+.8))**1.5+.35*lp(nz(d),280); w=np.minimum(1,np.minimum(t/.25,(d-t)/.35)); return np.c_[a,b]*w[:,None]
def jet(d,tc): t=tt(d); e=np.exp(-((t-tc)/.62)**2)*.9+.25*np.exp(-((t-tc-.7)/.8)**2); x=(lp(nz(d),420)*2.2+bp(nz(d),700,2600)*.55+hp(lp(nz(d),7000),3500)*.10)*e; f=np.where(t<tc,1.,.0); w=np.sin(2*np.pi*np.cumsum(1500*(1.12-.24/(1+np.exp(-(t-tc)*7))))/SR)*e*.05; p=np.clip((t-tc)*1.1,-1,1); x=(x+w)*np.minimum(1,(d-t)/.2); return np.c_[x*np.cos((p+1)*np.pi/4),x*np.sin((p+1)*np.pi/4)]*1.4
def crackfx(): t=tt(1.6); x=np.zeros(len(t)); [x.__iadd__(np.roll(np.r_[bp(nz(.09),900,7500)*np.exp(-tt(.09)*70),np.zeros(len(t)-int(.09*SR))],int(k*SR))*a) for k,a in zip(np.r_[0,.03,.07,rng.uniform(.1,.9,16)],np.r_[1.4,1.,.8,rng.uniform(.1,.45,16)])]; return rev(x,.5)
tick=lambda f=2100: np.sin(2*np.pi*f*tt(.05))*np.exp(-tt(.05)*110)
P=plan.S
put(seafx(6.3),0,.55); put(riser(2.0),2.6,.7); put(far(),4.64,1.5,.3); put(boom(),5.02,1.25)
put(seafx(2.6),P['s2a'],.35); [put(tick(1500 if i%2 else 1900),P['s2a']+.12+i*.5,.5) for i in range(3)]; put(jet(3.2,1.25),P['s2a'],1.25); put(whoosh(1.5,250,1900),P['s2b'],1.1); [put(tick(2600),x,.35) for x in(9.55,9.95)]
[put(far(2.4),P['s2c']+a,.75,q) for a,q in((.10,-.4),(.36,.3),(.62,-.1),(.86,.6),(1.10,-.7),(1.32,0),(1.55,.5),(1.80,-.3))]; [put(tick(2300),P['s2c']+.3+1.35*(i/16)**.8,.16) for i in range(16)]
put(whoosh(.8),P['s3']-.35,.9); put(riser(3.6),14.7,.6); [put(tick(900+i*25),14.35+3.5*(i/13),.3) for i in range(14)]; put(boom(),18.40,1.25)
put(whoosh(.7),P['s4']-.3,.9); put(rev(bp(nz(.5),90,500)*np.exp(-tt(.5)*9)*2.,.6),P['s4']+.05,.6); put(lp(nz(3.),120)*.9*np.minimum(1,(3-tt(3.))/.4),P['s4'],.5)
put(whoosh(.7),P['s5']-.3,.9); [put(boom(80,38,1.1,.7),x,.45) for x in(T(23.02),T(24.22))]
put(whoosh(.8),P['s6']-.3,.9); t=tt(3.); hum=(np.sin(2*np.pi*110*t)+.5*np.sin(2*np.pi*220.7*t)+.3*np.sin(2*np.pi*331*t))*.10*np.minimum(1,np.minimum(t/.8,(3-t)/.02)); put(hum,T(27.92)-3.,.9); put(crackfx(),T(27.92),1.1); put(boom(),T(27.92),1.0); put(boom(80,38,1.1,.7),T(32.22),.6); put(riser(1.9),33.1,.6); put(boom(),34.98,1.25)
put(whoosh(.8),P['s7']-.3,.9); put(crackfx(),T(35.5),.9); put(far(2.),T(35.5),.9); [put(rev(np.r_[whoosh(.45,120,900),boom(85,42,.9,.5)[:,0]],.3)[:,0],x-.42,.6,q) for x,q in((T(36.95)+.4,-.4),(T(37.28)+.4,.4),(T(39.24)+.4,-.1),(T(39.62)+.4,-.4))]
put(whoosh(.8),P['s8']-.3,.9); put(boom(80,36,1.8,.4),T(42.0),.6); put(riser(1.0),plan.END-1.0,.4); put(boom(80,34,2.4,.4),plan.END+.35,.7)
# musica: tramo con mas cuerpo, y ducking
m=load('music/ib.mp3',2); e=np.array([np.sqrt((m[i:i+SR]**2).mean()) for i in range(0,len(m)-SR,SR)]); print('musica rms/s',np.round(20*np.log10(e+1e-6)).astype(int)[:160].tolist())
off=float(os.environ.get('OFF','40')); m=m[int(off*SR):int(off*SR)+N].copy(); f=np.ones(N); f[:int(.05*SR)]=np.linspace(0,1,int(.05*SR)); k=int(1.9*SR); f[-k:]=np.cos(np.linspace(0,np.pi/2,k)); m*=f[:,None]
env=g1(mx1(np.abs(v),int(.09*SR)),SR*.035); act=np.clip(env/(np.abs(v).max()*.16),0,1); act=mx1(act,int(.10*SR)); act=g1(act,SR*.045)
R=lambda x,w: 10*np.log10((x[w]**2).mean()+1e-12); w=act>.9; vo=R(v,w)
def fit(x,target,duck):  # nivel fijado respecto a la voz mientras habla; en pausas sube 'duck' dB
    y=x*(10**(-(duck*act)/20))[:,None]; a=np.abs(y).max(1); 
    if target==-18: ww=w&(g1(a,2400)>.02*a.max())
    else: ww=w
    y*=10**((vo+target-R(y.mean(1),ww))/20); return y
m=fit(m,-16,7); S=fit(S,-18,8); print('musica dB vs voz',R(m.mean(1),w)-vo,'efectos',R(S.mean(1),w)-vo)
for nme,x in(('musica',m),('fx',S)): print(nme,'pico',np.abs(x).max(),'pico hablando',np.abs(x[w]).max())
S=np.clip(S,-1,1)*1.; lim=.55; S=np.where(np.abs(S)>lim,np.sign(S)*(lim+.25*np.tanh((np.abs(S)-lim)/.25)),S)
mix=v[:,None]+m+S; print('mezcla LUFS',M.integrated_loudness(mix),'pico',np.abs(mix).max())
sf.write('work/voz.wav',v,SR,'PCM_24'); sf.write('work/mix_raw.wav',mix,SR,'FLOAT')
