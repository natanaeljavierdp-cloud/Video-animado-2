"""mezcla: voz -14 LUFS, musica -16 dB y efectos -18 dB respecto a la voz, ducking. efectos sintetizados aqui (sin muestras ajenas)"""
import numpy as np,subprocess,re,sys
from scipy.signal import butter,sosfilt,resample_poly
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
W,DL,out=sys.argv[1:4]; SR=48000; T=65.5; N=int(T*SR); rng=np.random.default_rng(21)
def load(p,ch=2): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,ch).astype(float)
def lufs(y):
    r=subprocess.run('ffmpeg -hide_banner -f f32le -ar 48000 -ac 2 -i - -af ebur128=peak=true -f null -'.split(),input=y.astype(np.float32).tobytes(),capture_output=True).stderr.decode(); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',r)[-1]),float(re.findall(r'Peak:\s+(-?[\d.]+|-inf)',r)[-1])
db=lambda d:10**(d/20)
bp=lambda x,a,b,o=2: sosfilt(butter(o,[a,min(b,23000)],'bandpass',fs=SR,output='sos'),x)
lp=lambda x,a,o=2: sosfilt(butter(o,a,'lowpass',fs=SR,output='sos'),x)
nz=lambda d: rng.normal(size=int(d*SR)); tt=lambda d: np.arange(int(d*SR))/SR
def env(n,a,r): e=np.ones(n); A=int(a*SR);R=int(r*SR); e[:A]=np.sin(np.linspace(0,np.pi/2,A))**2; e[-R:]*=np.cos(np.linspace(0,np.pi/2,R))**2; return e
sfx=np.zeros((N,2))
def add(t,x,lv,pan=0):
    """lv: nivel RMS de la parte activa, relativo al bus"""
    act=np.abs(x)>np.abs(x).max()*.1; x=x/np.sqrt(np.mean(x[act]**2))*db(lv); i=int(t*SR); x=x[:N-i]; sfx[i:i+len(x),0]+=x*np.sqrt((1-pan)/2)*1.414; sfx[i:i+len(x),1]+=x*np.sqrt((1+pan)/2)*1.414
def whoosh(d=.55,lo=300,hi=3500,peak=.55):
    n=int(d*SR); x=nz(d); u=np.linspace(0,1,n); y=np.zeros(n); B=8; f=np.geomspace(lo,hi,B); c=np.where(u<peak,u/peak,(1-u)/(1-peak))
    for k in range(B): y+=bp(x,f[k]*.75,f[k]*1.33)*np.exp(-((c*(B-1)-k)/1.3)**2)
    return y*np.sin(np.pi*np.clip(np.where(u<peak,u/peak*.5,.5+(u-peak)/(1-peak)*.5),0,1))**2
def pop(f=420): t=tt(.12); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t*60)))/SR)*np.exp(-t*38)
def thud(f=70,d=.5): t=tt(d); return np.sin(2*np.pi*np.cumsum(f*(1+1.5*np.exp(-t*30)))/SR)*np.exp(-t*9)+.35*lp(nz(d),900)*np.exp(-t*30)
def clink(f=2400,d=.25): t=tt(d); return sum(a*np.sin(2*np.pi*f*r*t+rng.random()*6)*np.exp(-t*k) for r,a,k in((1,1,22),(2.76,.6,30),(5.4,.3,45),(1.51,.4,26)))
def sizzle(d):
    x=bp(nz(d),2500,11000)*.35; n=len(x); cr=np.zeros(n); i=rng.integers(0,n-1,int(d*140)); cr[i]=rng.exponential(1,len(i))*rng.choice([-1,1],len(i)); x+=bp(cr,1800,9000)*3.2; return x*(1+.25*lp(nz(d),6)/.02*.02)*env(n,.15,.4)
def bubbles(d):
    y=np.zeros(int(d*SR)); 
    for _ in range(int(d*13)):
        t=tt(.09); f=rng.uniform(240,620); b=np.sin(2*np.pi*np.cumsum(f*(1+t*7))/SR)*np.exp(-t*45)*np.sin(np.clip(t*200,0,1.57)); i=rng.integers(0,len(y)-len(b)); y[i:i+len(b)]+=b*rng.uniform(.3,1)
    return y*env(len(y),.2,.3)
def waves(d): x=lp(nz(d),1400)+.4*bp(nz(d),1500,5000); t=tt(d); return x*(.55+.45*np.sin(2*np.pi*t/2.1-1))*env(len(x),.35,.45)
def creak(d=.5): t=tt(d); f=95+45*np.sin(2*np.pi*t*1.3)+20*np.sin(2*np.pi*t*7); ph=np.cumsum(f)/SR; p=np.maximum(0,np.sin(2*np.pi*ph))**14; return bp(p,300,2600)*env(len(t),.1,.18)
def scrape(d): t=tt(d); return (bp(nz(d),1400,5200)+.35*bp(nz(d),2900,3300))*np.abs(np.sin(2*np.pi*t*1.9))**.6*env(len(t),.05,.12)
def boing(f0=170,d=.75): t=tt(d); f=f0*(1+.9*t/d)*(1+.20*np.sin(2*np.pi*t*(17-8*t/d))*np.exp(-t*2)); ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+.45*np.sin(2*ph)+.2*np.sin(3*ph))*np.exp(-t*4)*np.clip(t*200,0,1)
def slide(a,b,d): t=tt(d); f=np.geomspace(a,b,len(t))*(1+.012*np.sin(2*np.pi*t*7)); ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+.12*np.sin(3*ph))*env(len(t),.03,.1)
def shimmer(d=1.0): t=tt(d); return sum(np.sin(2*np.pi*f*t)*np.exp(-np.clip(t-k*.05,0,9)*5)*(t>k*.05) for k,f in enumerate((1046,1318,1568,2093)))
def sprinkle(d,n): 
    y=np.zeros(int(d*SR))
    for _ in range(n): t=tt(.02); i=rng.integers(0,len(y)-len(t)); y[i:i+len(t)]+=bp(rng.normal(size=len(t)),1500,6000)*np.exp(-t*250)*rng.uniform(.3,1)
    return y
add(0,sizzle(1.6)*env(int(1.6*SR),.05,.9),-8)
for t,p in((.85,-.5),(3.95,0),(7.75,.5)): add(t,whoosh(.55),0,p)
add(10.15,slide(500,900,.45),-6,-.2); add(10.75,slide(900,520,.4),-6,.2)
add(11.85,whoosh(1.1,200,4500,.6),2); add(14.35,whoosh(.45,250,2500),-3)
add(14.5,waves(2.6),-2); add(15.2,creak(.55),-5,-.2); add(16.2,creak(.45),-6,.1)
add(17.0,bubbles(2.1),-3); add(19.0,waves(2.0),-2); add(19.7,creak(.5),-5,.2); add(20.6,whoosh(.45,250,2500),-3)
add(21.1,sizzle(4.0),-4)
for t in(21.95,22.12,22.3): add(t,thud(130,.2),-6,rng.uniform(-.4,.4))
add(23.1,sprinkle(.8,120),-7); add(25.4,whoosh(.5,300,3000,.8),1); add(25.92,thud(62,.6),5); add(25.95,clink(1700,.3),-3); add(26.05,shimmer(1.1),-4)
add(27.3,whoosh(.45),-3); add(29.2,whoosh(.4),-3); add(29.75,pop(520),-2,.4); add(31.6,pop(560),-2); add(32.7,pop(620),-1,-.3); add(29.9,slide(420,760,2.8)*.5,-14)
add(33.2,whoosh(.4),-3); add(33.5,sizzle(4.4),-1); add(34.4,sprinkle(1.0,420),-6)
for t in(35.35,35.5,35.68,35.85): add(t,thud(120,.2),-5,rng.uniform(-.4,.4))
add(38.2,scrape(1.2),0,.1)
for t,f in((39.65,2500),(39.9,2050),(40.1,2900),(40.32,2300),(40.55,2700),(40.8,1900)): add(t,clink(f),-1,rng.uniform(-.6,.6))
add(40.45,thud(150,.2),-4); add(41.1,whoosh(.45,250,2500),-3)
for t0,t1 in((44.6,46.0),(46.4,47.6),(48.3,50.0)): add(t0,whoosh(t1-t0,250,1800,.5),-6); add(t1,pop(480),-3)
add(50.58,boing(),3); add(51.45,slide(900,300,.35),-4); add(51.8,pop(330),-3)
add(54.0,whoosh(.45,250,2500),-3); add(54.7,whoosh(.55,300,3000,.7),-2)
for k,t in enumerate((55.2,55.48,55.76)): add(t,pop(430+90*k),3,(-.5,0,.5)[k]); add(t+.01,thud(110,.2),-3,(-.5,0,.5)[k])
for k,t in enumerate((58.24,58.96,60.14)): add(t,pop(560+70*k),-1,(-.5,0,.5)[k])
v=np.zeros((N,2)); x=np.load(W+'/voz.npy').astype(float); v[:len(x)]=x[:,None]; V0,VP=lufs(v[:len(x)]); print('voz',V0,VP)
# envolvente de la voz: 1 = habla
e=np.sqrt(gaussian_filter1d(maximum_filter1d(np.abs(v[:,0]),int(.05*SR))**2,.03*SR)); talk=np.clip((20*np.log10(e+1e-9)+42)/12,0,1); talk=maximum_filter1d(talk,int(.30*SR)); talk=gaussian_filter1d(talk,.09*SR)
m=load(DL+'/music.mp3')[:N].copy(); m*=db(V0-16-lufs(m[:int(61*SR)])[0]); up=6.0; m*=db(up*(1-talk))[:,None]
f=np.ones(N); a,b=int(60.9*SR),int(61.6*SR); f[a:b]=np.cos(np.linspace(0,np.pi/2,b-a))**2; f[b:]=0; f[:int(.02*SR)]=np.linspace(0,1,int(.02*SR)); m*=f[:,None]
act=np.abs(gaussian_filter1d(np.abs(sfx).sum(1),.02*SR))>1e-4; g=0
for _ in range(3): g+=V0-18-lufs(sfx[act]*db(g))[0]
sfx*=db(g)*db(3*(1-talk))[:,None]; print('efectos: voz -18 dB en activo; pico',20*np.log10(np.abs(sfx).max()))
c=load(DL+'/cierre.mp4'); L,P=lufs(c); g=3.5; y=c*db(g); lim=db(-1.5); pk=maximum_filter1d(np.abs(y).max(1),int(.004*SR)); y*=gaussian_filter1d(np.minimum(1,lim/np.maximum(pk,1e-9)),.002*SR)[:,None]; n=min(len(y),N-int(61.5*SR)); fd=int(.03*SR); y[:fd]*=np.linspace(0,1,fd)[:,None]; y=y[:n]; y[-int(.05*SR):]*=np.linspace(1,0,int(.05*SR))[:,None]
mix=v+m+sfx; i=int(61.5*SR); mix[i:i+n]+=y; pk=np.abs(resample_poly(mix,4,1,axis=0)).max(1).reshape(-1,4).max(1)[:N]; red=np.minimum(1,db(-1.2)/np.maximum(maximum_filter1d(pk,int(.006*SR)),1e-9)); red=np.minimum(gaussian_filter1d(red,.0015*SR),1); print('limitador max dB',20*np.log10(red.min())); mix*=red[:,None]
for nm,z in(('musica con voz',m[talk>.95]),('musica en pausas',m[(talk<.05)&(np.arange(N)<60*SR)]),('cierre',y),('mezcla',mix)): print(nm,lufs(z) if len(z)>SR//2 else 'corto')
subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-c:a','pcm_s24le',out],input=mix.astype(np.float32).tobytes())
for nm,z in(('v',v),('m',m),('s',sfx)): np.save(f'{W}/bus_{nm}.npy',z.astype(np.float32))
