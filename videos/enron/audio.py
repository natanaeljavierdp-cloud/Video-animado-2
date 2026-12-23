import numpy as np,subprocess,sys
from scipy.signal import lfilter,butter,sosfilt,fftconvolve
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from scipy.io import wavfile
SR=48000; END=54.25; N=int(END*SR); R='/tmp/claude-0/s/393736306516/scratchpad/'
def load(f,ch=1): 
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ar',str(SR),'-ac',str(ch),'-f','f32le','-'],capture_output=True).stdout,np.float32); return a.reshape(-1,ch).astype(np.float64)
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x,axis=0)
def lufs(x,win=.4,gate=True):
    x=x.reshape(len(x),-1); p=(kw(x)**2).sum(1); n=int(win*SR); 
    if len(p)<n: p=np.pad(p,(0,n-len(p)))
    c=np.concatenate([[0],np.cumsum(p)]); m=(c[n:]-c[:-n])[::n//4]/n; l=-.691+10*np.log10(m+1e-12)
    if not gate: return l
    q=m[l>-70]; g=-.691+10*np.log10(q.mean())-10; return -.691+10*np.log10(q[-.691+10*np.log10(q)>g].mean())
db=lambda d:10**(d/20)
# ---- voz: solo volumen ----
v=load(R+'in/voz.mp3')[:,0]; v=v[:N]
def ride(v,target):
    g=db(target-lufs(np.stack([v,v],1)))
    for _ in range(4):
        x=v*g; up=np.abs(x); need=np.minimum(1,db(-1.3)/np.maximum(up,1e-6)); env=minimum_filter1d(need,int(.11*SR)); env=uniform_filter1d(uniform_filter1d(env,int(.05*SR)),int(.05*SR)); y=x*env
        g*=db(target-lufs(np.stack([y,y],1)))
    return y,env
voz,env=ride(v,-14.0); print('voz LUFS',round(lufs(np.stack([voz,voz],1)),2),'pico',round(20*np.log10(abs(voz).max()),2),'ajuste max dB',round(20*np.log10(env.min()),2),'% tiempo',round((env<.99).mean()*100,1))
V=np.zeros((N,2)); V[:len(voz)]+=voz[:,None]
# ---- musica ----
t=np.arange(N)/SR
def auto(pts): return db(np.interp(t,[p[0] for p in pts],[p[1] for p in pts]))
A=load(R+'mus/Gloom Horizon.mp3',2)[int(11.8*SR):][:N]; B=load(R+'mus/Eternal Hope.mp3',2)[int(80.0*SR):][:int((END-38.9)*SR)]
def lev(x,tg): # nivela suavemente la musica por tramos largos
    e=np.sqrt(uniform_filter1d((kw(x)**2).sum(1),int(3*SR))+1e-9); g=(db(tg)/e)**.6; return x*g[:,None]
A=lev(A,-23); A*=db(-23-lufs(A)); B=lev(B,-23); B*=db(-23-lufs(B))
A=A*auto([(0,-7),(1.5,-4),(3.4,-1),(5.1,-1),(5.6,-7),(6.4,-3),(12,1),(14.2,3),(14.6,-6),(15.3,-15),(18.2,-17),(20.2,-14),(21,-3),(25.4,0),(27.7,1),(28.05,-12),(28.25,.5),(32.3,.5),(33.2,-2),(38,-5),(39.9,-24),(40.6,-80),(54,-80)])[:,None]
M=A.copy(); s0=int(38.9*SR); b=np.zeros((N,2)); b[s0:s0+len(B)]=B; M+=b*auto([(38.9,-60),(39.3,-20),(40.6,-2.5),(48.5,-1),(51.3,-1),(52.2,-5),(53.0,-9),(54.2,-26)])[:,None]
# ducking con la voz
e=np.sqrt(uniform_filter1d(voz**2,int(.03*SR))); on=(e>db(-34)).astype(float); a1=np.exp(-1/(.04*SR)); d=np.zeros(N); 
from numba import njit
@njit
def follow(x,at,re):
    y=np.zeros_like(x); s=0.
    for i in range(len(x)): s=x[i]+(s-x[i])*(at if x[i]>s else re); y[i]=s
    return y
on=np.pad(on,(0,max(0,N-len(on))))[:N]; duck=follow(on,np.exp(-1/(.03*SR)),np.exp(-1/(.35*SR))); M*=db(2.2-3.5*duck)[:,None]
# ---- efectos sintetizados ----
rng=np.random.default_rng(5); X=np.zeros((N,2))
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,'low',fs=SR,output='sos'),x)
def hp(x,a): return sosfilt(butter(2,a,'high',fs=SR,output='sos'),x)
nz=lambda d:rng.normal(0,1,int(d*SR)); T=lambda d:np.arange(int(d*SR))/SR
def room(x,d=.5,w=.25):
    ir=np.stack([nz(d)*np.exp(-T(d)*7/d) for _ in range(2)],1); ir=lfilter([.35],[1,-.65],ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); x=np.pad(x,(0,int(d*SR))); return np.stack([x*(1-w)+fftconvolve(x,ir[:,c])[:len(x)]*w for c in(0,1)],1)
def put(x,at,l=-26,pan=0.,dyn=True):
    global X
    if x.ndim==1: x=np.stack([x,x],1)
    x=x*np.array([db(-max(0,pan)*8),db(-max(0,-pan)*8)]); x=x*db(l-lufs(x,gate=False).max()); i=int(at*SR); n=min(len(x),N-i); X[i:i+n]+=x[:n]
def whoosh(d,f0,f1,pk=.6):
    x=nz(d); u=T(d)/d; o=np.zeros_like(x); 
    for k in range(6):
        fc=f0*(f1/f0)**((k+.5)/6); w=np.exp(-((u-(k+.5)/6)/.16)**2); o+=bp(x,fc*.7,min(fc*1.5,20000))*w/np.sqrt(fc)
    return o*np.sin(np.pi*u**(np.log(.5)/np.log(pk)))**1.5
def boom(d=2.2,f=46): u=T(d); return np.sin(2*np.pi*(f*u+18*(1-np.exp(-u*14))/14*4))*np.exp(-u*2.4)+lp(nz(d),220)*np.exp(-u*9)*1.6
def bell(f,d=1.2,p=((1,1),(2.76,.5),(5.4,.28),(8.9,.12)),dc=4): u=T(d); return sum(a*np.sin(2*np.pi*f*r*u+k)*np.exp(-u*dc*(1+k*.8)) for k,(r,a) in enumerate(p))
def clink(): return bell(rng.uniform(3300,4600),.35,((1,1),(1.52,.7),(2.31,.5),(3.1,.3)),13)
def thud(f=95,d=.35,c=1500): u=T(d); return np.sin(2*np.pi*f*u*(1+.5*np.exp(-u*40)))*np.exp(-u*17)+lp(nz(d),c)*np.exp(-u*45)*.8
def flutter(d,r=22):
    x=bp(nz(d),1400,9000); g=np.zeros_like(x)
    for q in rng.uniform(0,d,int(r*d)): i=int(q*SR); n=int(rng.uniform(.015,.07)*SR); g[i:i+n]+=np.hanning(n)[:max(0,len(g)-i)]*rng.uniform(.3,1)
    return x*(g+.05)
def amb(d,a,b): x=bp(nz(d),a,b); return x*np.minimum(1,np.minimum(T(d)/.4,(d-T(d))/.4))
put(amb(6.4,150,900),0,-38); put(whoosh(2.1,180,3800,.8),1.35,-25)
for c,w in((2.25,.1),(2.42,.18),(2.62,.1),(2.86,.32),(3.12,.14)): u=T(w); put(np.sign(np.sin(2*np.pi*110*u))*.4*(rng.random(len(u))<.7)+bp(nz(w),2500,8000)*.5,c-w/2,-27)
put(whoosh(.8,900,250,.4),3.35,-28); put(room(np.concatenate([np.pad(clink()*.5,(0,int(.02*SR))) for _ in range(3)]),.8,.4),5.12,-29); put(whoosh(.9,300,1800,.5),5.9,-28)
for k,q in enumerate([8.45,9.0,9.55,10.2,10.7,11.1]): put(room(bell(880*2**([0,2,4,7,9,12][k]/12),1.4,dc=3.5),1.,.35),q+.12,-27,pan=(k-2.5)*.18)
for k in range(26): put(thud(900+k*35,.04,6000),12.2+1.25*(k/26)**.8,-33)
put(whoosh(1.5,200,2600,.85),12.0,-28); put(room(bell(1320,1.3),.8,.3),13.4,-27)
# oficina: aire acondicionado y murmullo lejano que se apaga con la pregunta
hv=lp(nz(6.2),320)*np.minimum(1,np.minimum(T(6.2)/.5,(6.2-T(6.2))/.5)); put(hv,14.2,-37)
mm=np.zeros(int(2.0*SR))
for k in range(7):
    x=nz(2.0); f=rng.uniform(280,620); sy=np.repeat(rng.random(14),len(x)//14+1)[:len(x)]; mm+=bp(x,f,f*1.7)*uniform_filter1d(sy,2400)
put(room(mm*np.linspace(1,0,len(mm))**.6,.6,.5),14.3,-33); put(room(thud(160,.2,900),.5,.3),15.55,-33)
put(flutter(.7,14),20.5,-30); put(flutter(.35,20),21.9,-32)
put(whoosh(.4,300,1500,.85),22.6,-30); put(room(thud(82,.5,2200)+np.pad(thud(210,.2,3500)*.6,(0,int(.3*SR))),.4,.2),22.98,-23.5)
u=T(.75); cr=bp(np.sign(np.sin(2*np.pi*np.cumsum(38+34*np.sin(u*5)+rng.normal(0,3,len(u)))/SR)),500,2600)*np.sin(np.pi*u/.75); put(room(cr,.7,.4),25.68,-31); put(lp(nz(2.8),160)*np.sin(np.pi*T(2.8)/2.8),25.5,-34)
put(boom(2.6,44),28.2,-23.5); 
for k in range(9): put(room(thud(120+k*14,.3,2600),.6,.35),28.27+k*.045,-34,pan=(k%5-2)*.3)
put(flutter(1.9,60)*np.exp(-T(1.9)*.6),28.35,-28.5)
u=T(1.75); f=620*np.exp(-u*1.25); ph=2*np.pi*np.cumsum(f)/SR; put((np.sin(ph)+.4*np.sin(2*ph)+.2*np.sin(3*ph))*np.minimum(1,u/.1)*np.exp(-u*.3),30.2,-31); put(whoosh(1.8,2600,140,.7),30.15,-27); put(boom(1.6,40),32.05,-25)
for k in range(16): put(room(thud(140-k*4,.18,1800)+np.pad(np.sin(2*np.pi*100*T(.05))*.2,(0,int(.13*SR))),.8,.4),31.95+k*1.12/16,-28.5)
put(amb(6.6,120,700),33.1,-36)
for k in range(26): put(bp(thud(130,.12,2400),70,3000),33.3+k*.243+rng.uniform(-.04,.04),-34+rng.uniform(-2,1),pan=rng.uniform(-.7,.7))
# manana: pajaros y monedas
for k in range(16):
    u=T(rng.uniform(.06,.13)); f=rng.uniform(3000,4400); b_=np.sin(2*np.pi*np.cumsum(f+900*np.sin(u*rng.uniform(40,90)))/SR)*np.hanning(len(u)); put(room(np.concatenate([b_,np.zeros(1500),b_*.7]),.9,.6),39.9+rng.uniform(0,8),-37,pan=rng.uniform(-.8,.8))
for k in range(30): put(room(clink(),.3,.2),42.55+.075*k*.95+.5,-29+rng.uniform(-2,0),pan=(k%5-2)*.35)
put(room(thud(170,.3,3200),.4,.25),47.1,-25.5,pan=.3)
for k in range(7): put(room(clink(),.3,.2),47.15+k*.06+rng.uniform(0,.03),-29,pan=.35)
# moneda girando: roce metalico modulado, se acelera al caer
T0,T1=51.46,52.28; a,b=int(48.5*SR),int(T1*SR); u=(np.arange(a,b))/SR; rate=np.where(u<T0,3.0,3.0+16*((u-T0)/(T1-T0))**2*1.6); ph=2*np.pi*np.cumsum(rate)/SR; g=(.45+.55*np.cos(ph)**2)*np.where(u<T0,.35,.35+.65*(u-T0)/(T1-T0)); ring=sum(np.sin(2*np.pi*f_*u+k) for k,f_ in enumerate((2630,3985,6120)))*.3+bp(rng.normal(0,1,len(u)),1800,7000)*.8
sp=ring*g*np.minimum(1,(u-48.5)/.25); put(sp,48.5,-28)
put(room(thud(120,.35,3800)+np.pad(bell(2630,.3,dc=16)*.35,(0,int(.05*SR))),.35,.18),T1,-23); put(boom(1.5,50),T1+.02,-26); u=T(1.1); put(sum(np.sin(2*np.pi*f_*u) for f_ in(587.3,880,1174.7))*np.sin(np.pi*u/1.1)**2,52.75,-31)
for q_ in(0,1): X[:,q_]+=lp(rng.normal(0,1,N),500)*db(-44)
m_=np.sqrt(uniform_filter1d((kw(X)**2).sum(1),int(.4*SR))+1e-12); g_=np.minimum(1,db(-25.3)/m_); g_=uniform_filter1d(minimum_filter1d(g_,int(.1*SR)),int(.1*SR)); X*=g_[:,None]
mix=V+M+X; pk=np.abs(mix).max(); print('pico mezcla',round(20*np.log10(pk),2))
# proteccion: solo baja musica y efectos donde se sumen demasiado; la voz no se toca
o=M+X; lim=db(-1.0); need=np.ones(N)
for c in(0,1): need=np.minimum(need,np.clip((lim-np.abs(V[:,c]))/np.maximum(np.abs(o[:,c]),1e-9),0,1))
gg=minimum_filter1d(need,int(.012*SR)); gg=uniform_filter1d(gg,int(.012*SR)); mix=V+o*gg[:,None]
f=int(.35*SR); mix[-f:]*=np.linspace(1,0,f)[:,None]**.7
sp_=lufs(M[:int(51.4*SR)]); print('musica',round(sp_,1),'efectos max',round(lufs(X,gate=False).max(),1),'mezcla',round(lufs(mix),1),'pico',round(20*np.log10(np.abs(mix).max()),2),'ajuste ambiente min',round(20*np.log10(gg.min()+1e-9),1))
for n,x in(('mezcla',mix),('voz_n',V),('mus_n',M),('fx_n',X)): wavfile.write(R+f'work/{n}.wav',SR,x.astype(np.float32))
