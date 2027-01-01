import numpy as np,subprocess,json,re
from scipy.signal import butter,sosfilt,sosfiltfilt
from scipy.ndimage import minimum_filter1d,uniform_filter1d,gaussian_filter1d
SR=48000; DUR=68.5; N=int(SR*DUR); rng=np.random.default_rng(7)
def save(p,x): 
    x=np.asarray(x,np.float32); subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_f32le',p],input=x.tobytes(),check=True)
def lufs(x):
    if x.ndim==1: x=np.stack([x,x],1)
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'],input=np.asarray(x,np.float32).tobytes(),capture_output=True).stderr.decode()
    s=r[r.rfind('Summary'):]; return float(re.search(r'I:\s+(-?[\d.]+|-inf)',s)[1]),float(re.search(r'Peak:\s+(-?[\d.]+|-inf)',s)[1])
db=lambda d:10**(d/20)
# ---------- voz: solo volumen (ganancia fija + bajadas suaves de volumen en los picos)
v=np.fromfile('audio/voz_pausas.f32',np.float32); V=np.zeros(N); o=int(.1*SR); V[o:o+len(v)]=v[:N-o]
g=14.0-20.0+12
g=db(-14-lufs(V)[0]); CE=db(-1.6)
for _ in range(6):
    e=np.abs(V)*g; need=np.minimum(1,CE/np.maximum(e,1e-9)); w=int(.09*SR); a=minimum_filter1d(need,w); a=uniform_filter1d(uniform_filter1d(a,w//2),w//2); Y=V*g*a; L=lufs(Y)[0]; g*=db(-14-L)
Y=V*g*a; print('voz LUFS/pico',lufs(Y),'ganancia dB',20*np.log10(g),'bajada máx dB',20*np.log10(a.min()),'% tiempo con bajada>0.5dB',100*(a<.944).mean())
voz=np.stack([Y,Y],1)
# ---------- música
M=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','music/Impending_Boom.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,2)
mus=np.zeros((N,2)); t=np.arange(N)/SR
def put(t0,t1,src,fi,fo):
    a,b=int(t0*SR),min(N,int(t1*SR)); s=M[int(src*SR):int(src*SR)+b-a].copy(); n=len(s); k=np.ones(n); i=int(fi*SR); k[:i]=np.linspace(0,1,i)**1.5; j=int(fo*SR); k[-j:]*=np.linspace(1,0,j)**1.5; mus[a:a+n]+=s*k[:,None]
put(0,40.35,7.5,.12,.95); put(43.75,DUR,43.75+84.3,.9,.6)
# ---------- efectos (todos sintetizados aquí)
S=np.zeros((N,2))
def add(t0,x,g=1,pan=0):
    i=int(t0*SR); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if x.ndim==1: x=np.stack([x*min(1,1-pan),x*min(1,1+pan)],1)
    S[i:i+n]+=x[:n]*g
T=lambda d:np.arange(int(d*SR))/SR
nz=lambda d:rng.standard_normal(int(d*SR))
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a): return sosfilt(butter(2,a,'low',fs=SR,output='sos'),x)
def hp(x,a): return sosfilt(butter(2,a,'high',fs=SR,output='sos'),x)
def sub(d=1.1,f0=120,f1=42,k=5): x=T(d); f=f1+(f0-f1)*np.exp(-x*22); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*k)
def hit(big=1):
    d=1.2+.9*big; x=T(d); y=sub(d,150,44-8*big,4.2-1.6*big); y=np.tanh(1.8*y); n=lp(nz(d),900)*np.exp(-x*22)*2.2; c=bp(nz(d),1200,5200)*np.exp(-x*70)*.7
    tail=lp(nz(d),260)*np.exp(-x*(3.5-big))*.5; return y+n+c+tail*big
def stamp(): x=T(.5); return hit(.35)*1.0+np.pad(bp(nz(.5),500,2600)*np.exp(-x*55)*1.3,(0,len(hit(.35))-len(x)))
def whoosh(d=.7,lo=300,hi=3800,pk=.6):
    x=np.linspace(0,1,int(d*SR)); n=nz(d); e=np.where(x<pk,(x/pk)**2.2,((1-x)/(1-pk))**1.6); L=bp(n,lo,lo*3); H=bp(n,hi*.5,hi); m=np.clip(e,0,1); y=(L*(1-m)+H*m*.8)*e; p=np.linspace(-.6,.6,len(y)); return np.stack([y*(1-np.clip(p,0,1)),y*(1+np.clip(p,-1,0))],1)
def tick(f=2100): x=T(.045); return (np.sin(2*np.pi*f*x)+.5*np.sin(2*np.pi*f*2.01*x))*np.exp(-x*130)
def ding(f=880,d=1.2): x=T(d); return sum(a*np.sin(2*np.pi*f*r*x)*np.exp(-x*k) for r,a,k in((1,1,4),(2.0,.4,6),(3.01,.2,9),(4.2,.1,13)))
def riser(d): x=np.linspace(0,1,int(d*SR)); return bp(nz(d),500,5000)*x**3+.3*np.sin(2*np.pi*np.cumsum(70+160*x**2)/SR)*x**2
def count(a,b,n=14,pan=0):
    for i in range(n): u=1-(1-i/(n-1))**1/1; tt=a+(b-a)*(1-(1-i/(n-1))**.6); add(tt,tick(1700+600*i/n),.22,pan)
    add(b,ding(990,.9),.20,pan); add(b,sub(.6,110,55,7),.6)
add(.30,hit(.1)*.7); add(.33,bp(nz(.2),400,2500)*np.exp(-T(.2)*40),.9)
for h in(4.84,5.84,7.10): add(h-.48,bp(nz(.16),400,2200)*np.exp(-T(.16)*45),.55); add(h-.26,whoosh(.28,300,2500,.8),.35); add(h,stamp(),1.15)
add(7.45,whoosh(1.1,200,3000,.55),.9); add(8.9,whoosh(.9,150,2200,.5),.6); add(10.0,riser(.8),.25); add(10.8,hit(.5),.55)
for i in range(18): add(11.2+i*.15,tick(1300+70*(i%7)),.10,rng.uniform(-.5,.5))
add(15.0,whoosh(.7),.7); count(16.98,18.0); add(20.1,whoosh(.8),.7); count(21.57,22.4)
# avión
d=6.0; x=T(d); env=np.interp(x,[0,1.0,2.0,2.9,4.3,6.0],[.05,.25,.7,1,.35,0]); eng=(lp(nz(d),420)*1.7+bp(nz(d),700,2600)*.5+.12*np.sin(2*np.pi*np.cumsum(np.interp(x,[0,2.5,6],[260,620,520]))/SR))*env; add(22.95,eng,.55)
count(25.95,27.10,22); add(27.2,hit(.6),.8)
# estadio
d=11.3; x=T(d); cr=bp(nz(d),350,1500)*(1+.35*gaussian_filter1d(nz(d),SR*.25)*SR**.5*.25); cr*=np.interp(x,[0,.8,7.3,8.2,10.2,10.35,11.3],[0,.5,.55,1.,1.05,.25,0]); add(29.05,cr,.17)
add(29.05,hit(.5),.7); add(29.3,tick(300),1); count(31.9,33.55,18,-.35); count(34.3,36.25,18,.35); add(36.8,riser(2.4),.35); add(39.28,hit(1),1.9); add(39.30,hit(1)[::1],.7)
add(40.32,bp(nz(.25),150,1200)*np.exp(-T(.25)*30),1.6); add(40.95,bp(nz(.25),250,1800)*np.exp(-T(.25)*35),1.1)
add(44.0,whoosh(1.0,200,2600,.5),.6); add(46.6,riser(.75),.3); add(47.34,hit(.8),1.0); 
for i in range(7): add(47.5+i*.43,lp(nz(.22),700)*np.sin(np.linspace(0,np.pi,int(.22*SR)))**2,.22)
count(48.28,49.35,20); add(50.4,whoosh(.7),.6)
d=2.9; x=T(d); add(50.6,(lp(nz(d),500)+.5*bp(nz(d),700,2400))*np.sin(np.pi*x/d)**1.2,.42)
add(53.05,whoosh(.6),.5); add(53.45,ding(660,.5),.3); add(53.57,ding(990,.8),.3); x=T(.9); add(53.5,bp(nz(.9),200,1300)*np.sin(np.pi*x/.9)**.7,.35); add(54.35,sub(.5,90,50,9),.7)
add(56.2,whoosh(.8),.6); add(59.25,ding(740,.5),.25,-.3); add(59.45,ding(880,.5),.25,.3); add(60.15,tick(900),.5,-.3); add(62.1,tick(1100),.5,.3)
add(64.5,whoosh(.9,200,2600,.55),.8); add(65.15,sub(1.2,80,48,4),.6); add(66.0,ding(660,1.6),.18); add(66.55,ding(990,1.9),.16)
S=sosfilt(butter(2,32,'high',fs=SR,output='sos'),S,axis=0)
# ---------- sidechain
env=np.sqrt(uniform_filter1d(Y**2,int(.03*SR))); act=(env>db(-38)).astype(float)
from scipy.ndimage import maximum_filter1d
act=maximum_filter1d(act,int(.22*SR)); duck=gaussian_filter1d(act,SR*.045)
mg=10**(-9*duck/20); sg=10**(-4*duck/20)
mus*=mg[:,None]; S*=sg[:,None]
for _ in range(2): mus*=db(-30-lufs(mus)[0]); S*=db(-32-lufs(S)[0])
# golpes: techo del bus de efectos
pk=np.abs(S).max(); print('pico SFX dBFS',20*np.log10(pk))
mix=voz+mus+S; ce=db(-1.2); need=np.minimum(1,ce/np.maximum(np.abs(mix).max(1),1e-9)); w=int(.02*SR); a2=uniform_filter1d(minimum_filter1d(need,w),w//2); bed=(mus+S); # solo baja música+efectos si la suma se pasa
room=np.maximum(0,ce-np.abs(voz).max(1)); r=np.minimum(1,room/np.maximum(np.abs(bed).max(1),1e-9)); r=uniform_filter1d(minimum_filter1d(r,w),w//2); mix=voz+bed*r[:,None]
def act_rms(x,m): return 20*np.log10(np.sqrt((x[m]**2).mean())+1e-9)
m=duck>.9; q=duck<.1
print('mús LUFS',lufs(mus),'SFX',lufs(S),'MEZCLA',lufs(mix)); print('RMS con voz: voz %.1f mús %.1f sfx %.1f | huecos: mús %.1f sfx %.1f'%(act_rms(voz,m),act_rms(mus,m),act_rms(S,m),act_rms(mus,q),act_rms(S,q)))
save('comp/mix.wav',mix); save('comp/voz.wav',voz); save('comp/sfx.wav',S); save('comp/mus.wav',mus)
