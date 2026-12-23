import numpy as np,soundfile as sf,subprocess,math,librosa
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
SR=48000;T=61.0+4.5;N=int(T*SR);g=np.random.default_rng(1)
def load(f,a,d):
    r=subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(d),'-i',f,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,np.float32).reshape(-1,2).astype(float)
def bp(x,lo=None,hi=None,o=2):
    if lo:x=sosfilt(butter(o,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi:x=sosfilt(butter(o,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def db(x):return 10**(x/20)
def lufs(x):
    sf.write('/dev/shm/l.wav',x,SR,subtype='FLOAT');o=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','/dev/shm/l.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[1];return float(o.split('I:')[1].split()[0]),float(o.split('Peak:')[1].split()[0])
t=np.arange(N)/SR
def curve(pts):
    a,b=zip(*pts);return np.interp(t,a,b)
def add(buf,x,at,gain=1.,pan=0.):
    if x.ndim==1:x=np.stack([x*math.cos((pan+1)*math.pi/4),x*math.sin((pan+1)*math.pi/4)],-1)*1.414
    i=int(at*SR);j=max(0,-i);i=max(0,i);n=min(len(x)-j,N-i)
    if n>0:buf[i:i+n]+=x[j:j+n]*gain
# impulse response for music/effects only (never the voice)
ir=g.normal(size=(int(2.6*SR),2))*np.exp(-np.arange(int(2.6*SR))/SR*2.4)[:,None];ir=bp(ir,180,4200);ir/=np.sqrt((ir**2).sum(0))
def rev(x,w):return x+w*np.stack([fftconvolve(x[:,k],ir[:,k])[:len(x)] for k in(0,1)],-1)
# ---------------- voice (volume only) ----------------
v,_=sf.read('/home/user/w/voz_vol.wav');V=np.zeros((N,2));V[:len(v)]=v[:,None];VL,_=lufs(V)
# ---------------- music ------------------
M='/home/user/w/music/';K=M+'837_Variations_On_A_Kurdish_Theme.mp3';mus=np.zeros((N,2))
a=load(K,40,38);e=curve([(0,0),(.25,.8),(3.9,.9),(4.3,.35),(5.5,.9),(26,.95),(30,.75),(33.2,.25),(34.3,0),(66,0)]);tmp=np.zeros((N,2));add(tmp,a,0);mus+=tmp*e[:,None]
b=load(K,100,14);tmp=np.zeros((N,2));add(tmp,b,37.6);mus+=tmp*curve([(37.6,0),(39.5,.55),(44,.7),(46.4,.7),(48.8,0)])[:,None]
c=load(K,311,20);tmp=np.zeros((N,2));add(tmp,c,46.9);mus+=tmp*curve([(46.9,0),(48.7,.55),(49.6,1.1),(53,1.),(56,.8),(59,.45),(61,.28),(64.3,0)])[:,None]
# low strings: sustained note, retuned to the oud's D and time-stretched
s=load(M+'303_The_Endless.mp3',128.05,1.95);L=[]
for st,k in((2,1.),(-10,.9)):
    y=np.stack([librosa.effects.time_stretch(librosa.effects.pitch_shift(s[:,q].astype(np.float32),sr=SR,n_steps=st),rate=.22) for q in(0,1)],-1);n=len(y);f=int(1.6*SR);o=np.zeros((N+n,2));w=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/f)**.5;p=0
    while p<N:o[p:p+n]+=y*w[:,None];p+=n-f
    L.append(o[:N]*k)
dr=bp(sum(L),35,1500);dr/=np.sqrt((dr**2).mean());mr=np.sqrt((a**2).mean())
dc=curve([(0,.35),(4,.5),(4.3,.2),(9,.25),(15,.35),(19,.6),(24,.8),(29.5,1.05),(32,.8),(34.2,.10),(38.5,.07),(42,.35),(46.6,.40),(48.5,.12),(52,.30),(56,.25),(58.9,.18),(61,0),(66,0)]);mus+=dr*mr*dc[:,None]*.85
# real frame/hand drum hits (sliced)
H=[]
for at in(59.68,39.11,54.08,103.02,47.54):
    q=load(M+'837_Drum_Solo.mp3',at-.012,.62);q*=np.minimum(1,(np.arange(len(q))[::-1]/(.25*SR)))[:,None];q[:200]*=np.linspace(0,1,200)[:,None];H.append(bp(q,None,2600)/np.abs(q).max())
D=np.zeros((N,2));hits=[(8.62,.45),(10.7,.5),(11.85,.55),(13.02,.6)];x=14.9;st=1.42
while x<30.2:
    k=(x-14.9)/15.3;hits+= [(x,.5+.45*k),(x+st*.62,(.22+.35*k))]+([(x+st*.31,.18+.22*k)] if k>.35 else [])+([(x+st*.81,.25)] if k>.65 else []);x+=st*(1-.0*k);st=1.42-.42*k
for i,(q,l) in enumerate(hits):add(D,H[i%5],q,l*mr*5.2)
mus+=D;mus=rev(mus,.10);mus=bp(mus,32)
on=(t<34)|(t>39);I,_=lufs(mus[:int(34*SR)]);mus*=db(VL-7-I)
# sidechain ducking driven by the voice
env=np.abs(v);k=int(.02*SR);env=np.convolve(env,np.ones(k)/k,'same');act=(env>.012).astype(float);act=np.pad(act,(0,N-len(act)));o=np.zeros(N//48+1);y=0
for i,z in enumerate(act[::48]):y+=(z-y)*(.045 if z>y else .0045);o[i]=y
duck=np.interp(t,np.arange(len(o))*48/SR,o);mus*=db(-4*duck)[:,None]
# ---------------- effects (all synthesized here) ----------------
FX=np.zeros((N,2));ref=db(VL-12)*.5
def nrm(x,l=0.):
    w=int(.1*SR);r=np.sqrt(np.convolve((x if x.ndim==1 else x.mean(1))**2,np.ones(w)/w,'same').max());return x/(r+1e-9)*ref*2*db(l)
def noise(d):return g.normal(size=int(d*SR))
def T_(d):return np.arange(int(d*SR))/SR
def whoosh(d,f0,f1,pk=.6):
    n=noise(d);u=T_(d)/d;out=np.zeros(len(n))
    for i,f in enumerate(np.geomspace(f0,f1,6)):out+=bp(n,f*.7,f*1.4)*np.exp(-((u-i/5)/.22)**2)
    return out*np.where(u<pk,(u/pk)**2,((1-u)/(1-pk))**1.3)
def thud(f=80,d=.5,nz=.5):
    u=T_(d);return np.sin(2*np.pi*(f*u+f*.5*(1-np.exp(-u*30))/30))*np.exp(-u*13)+nz*bp(noise(d),200,1400)*np.exp(-u*38)
def boom():
    u=T_(3.2);ph=2*np.pi*np.cumsum(34+34*np.exp(-u*7))/SR;return (np.sin(ph)+.35*np.sin(2*ph))*np.exp(-u*1.7)*np.minimum(1,u*200)+.25*bp(noise(3.2),None,260)*np.exp(-u*3)
def page(d=.55):
    u=T_(d)/d;n=bp(noise(d),900,7500);fl=np.interp(u,np.linspace(0,1,40),g.random(40)**2);return n*(np.sin(np.pi*u)**1.5*(.35+fl))+.5*bp(noise(d),300,1200)*np.exp(-((u-.75)/.1)**2)
def cloth(d):
    u=T_(d);m=np.interp(u,np.linspace(0,d,int(d*9)),g.random(int(d*9))**2);return bp(noise(d),350,3200)*m*np.sin(np.pi*u/d)
def snap():
    d=.7;u=T_(d);cr=np.zeros(len(u))
    for q in np.cumsum(g.exponential(.012,9)):
        i=int(q*SR);n=int(.012*SR);cr[i:i+n]+=bp(noise(.012),900,6000)[:n]*np.exp(-np.arange(n)/SR*320)*g.uniform(.3,.8)
    return cr+1.1*np.where(u>.10,np.exp(-(u-.10)*45),0)*bp(noise(d),500,5000)+np.where(u>.10,np.sin(2*np.pi*150*u)*np.exp(-(u-.1)*26),0)*.6
def bees(d):
    u=T_(d);o=np.zeros(len(u))
    for i in range(7):
        f=g.uniform(170,250)*(1+.03*np.sin(u*g.uniform(3,9)+i));ph=2*np.pi*np.cumsum(f)/SR;o+=(np.sin(ph)+.6*np.sin(2*ph)+.35*np.sin(3*ph)+.2*np.sin(4*ph))*(.5+.5*np.sin(u*g.uniform(1.5,4)+i*2))
    return bp(o,150,2600)*np.sin(np.pi*u/d)**.6
def clink():
    u=T_(.5);return sum(np.sin(2*np.pi*f*u+i)*np.exp(-u*r)*a for i,(f,r,a) in enumerate(((1730*g.uniform(.93,1.07),17,1),(2870*g.uniform(.95,1.05),24,.7),(4310,34,.45),(6120,48,.25))))+.3*bp(noise(.5),2000)*np.exp(-u*90)
def mill(d):
    u=T_(d);am=.6+.4*np.sin(2*np.pi*.9*u)+.2*np.sin(2*np.pi*2.3*u+1);gr=np.interp(u,np.linspace(0,d,int(d*70)),g.random(int(d*70))**3);return (bp(noise(d),35,190)*2.4*am+bp(noise(d),300,1500)*gr*.55)*np.minimum(1,np.minimum(u/.8,(d-u)/.8))
def crackle(d,r=5):
    o=np.zeros(int(d*SR))
    for q in g.uniform(0,d-.05,int(d*r)):
        i=int(q*SR);n=int(g.uniform(.002,.008)*SR);o[i:i+n]+=g.normal(size=n)*np.exp(-np.linspace(0,5,n))*g.uniform(.1,1)**2
    return bp(o,700,6500)
def shimmer(d,up=True):
    u=T_(d);o=0
    for i,f in enumerate((587.3,880,1174.7,1760,2349.3)):o=o+np.sin(2*np.pi*f*(1+(.0 if up else -.06*u/d))*u+i)*(.5+.5*np.sin(u*(3+i)))/(i+1)
    return o*np.sin(np.pi*u/d)**1.2
E=[(whoosh(1.75,300,1100,.8),.15,-4),(thud(85,.5),1.92,1),(page(.35),1.94,-10),(cloth(2.2),2.3,-5),(boom(),4.30,3),
 (page(),5.62,0),(crackle(2.6),6.,-6),(shimmer(1.6),6.3,-9),(page(),8.35,-1),(crackle(6),8.7,-7),(page(.3),10.55,-7),(page(.3),11.7,-7),(page(.3),12.9,-7),
 (page(1.0),14.75,-1),(whoosh(1.1,200,700),15.,-5),(bees(2.),15.95,0),(page(),17.55,-1),(shimmer(1.),17.95,-9),(whoosh(.5,300,900),18.75,-5)]
for q in(19.35,20.0,20.62):E+=[(snap(),q-.10,2),(cloth(.6),q+.05,-8)]
E+=[(cloth(.9),20.8,-3),(crackle(2.4),21.2,-7),(whoosh(1.4,300,1000,.8),23.7,-5),(thud(85,.5),25.12,1),(page(),25.35,-3),(cloth(1.2),26.3,-3),(cloth(.8),28.0,-6),
 (shimmer(2.8,False),31.0,-8),(whoosh(1.8,700,180,.3),32.6,-6),(page(),34.2,-1),(boom(),38.12,3),(whoosh(1.4,250,800,.5),39.8,-7),(mill(5.4),41.4,1),(whoosh(.8,200,600),46.2,-5),(shimmer(2.6),49.0,-7),(page(.7),50.45,-1),(crackle(7),51,-7)]
u=T_(1.5);E+=[(mill(1.5)*np.exp(-u*1.2),50.7,-3)]
u=T_(.62);E+=[(bp(noise(.62),250,3800)*np.sin(np.pi*np.minimum(u/.62,1))**1.3,58.50,1),(bp(noise(.35),1200,6000)*np.exp(-T_(.35)*16),58.95,-5),(page(.7),4.5 and 60.75,-9)]
for q in np.arange(41.7,46.5,.55):E.append((clink(),q+g.uniform(-.06,.06),-7+g.uniform(-3,1)))
for i,(x,at,l) in enumerate(E):add(FX,nrm(x,l),at,1.,0 if i%2==0 else g.uniform(-.35,.35))
FX=rev(FX,.16)
B=mus+FX;c=.875;need=np.min(np.clip((c-np.abs(V))/(np.abs(B)+1e-9),0,1),1)  # only music+effects give way; the voice is never touched
from scipy.ndimage import minimum_filter1d,uniform_filter1d
gn=uniform_filter1d(minimum_filter1d(need,961),481);B*=gn[:,None];
import json
wg=np.ones(N);r_=lambda x:np.sqrt((x**2).mean())+1e-9
for a_,b_,_w in json.load(open('/home/user/w/words.json')):
    i,j=int(a_*SR),int(b_*SR);wg[i:j]=np.minimum(wg[i:j],r_(V[i:j].mean(1))/r_(B[i:j].mean(1))*db(-8))   # every word stays at least 8 dB above music+effects
wg=uniform_filter1d(minimum_filter1d(wg,2881),2881);B*=wg[:,None];mix=V+B;I0,P0=lufs(mix);d=min(0,-.8-P0);mix*=db(d);print('nan',np.isnan(mix).sum(),'min bus gain',round(float(gn.min()),2))
print('voice',VL,'music(0-34 ducked)',lufs(mus[:34*SR])[0],'music 34.5-38.4',lufs(mus[int(34.5*SR):int(38.4*SR)])[0],'music 46.6-54',lufs(mus[int(46.6*SR):54*SR])[0],'fx',lufs(FX),'mix',lufs(mix),'trim',d)
sf.write('/home/user/w/mix.wav',mix,SR,subtype='PCM_24');sf.write('/home/user/w/stem_mus.wav',B-FX*0,SR);sf.write('/home/user/w/stem_fx.wav',B*0,SR)
