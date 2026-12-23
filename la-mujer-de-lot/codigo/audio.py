# Mezcla: voz solo con volumen; musica pregrabada con licencia; efectos sintetizados aqui
import numpy as np,subprocess,json
from scipy.signal import butter,sosfiltfilt,sosfilt,fftconvolve,resample_poly
import soundfile as sf
SR=48000;DUR=60.75;N=int(DUR*SR);r=np.random.RandomState(7)
def load(f,a=0,d=None,ch=2):
    c=['ffmpeg','-v','error','-ss',str(a)]+(['-t',str(d)] if d else [])+['-i',f,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'];x=np.frombuffer(subprocess.run(c,capture_output=True).stdout,np.float32).reshape(-1,ch);return x.astype(np.float64)
def lufs(x):
    sf.write('_l.wav',x,SR,subtype='FLOAT');o=subprocess.run(['ffmpeg','-hide_banner','-i','_l.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;o=o[o.rindex('Summary'):];return float(o.split('I:')[1].split()[0]),float(o.split('Peak:')[1].split()[0])
def flt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'highpass',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,hi,'lowpass',fs=SR,output='sos'),x,axis=0)
    return x
db=lambda v:10**(v/20)
def add(B,x,t,g=0.,pan=0.):
    i=int(t*SR);j=0
    if i<0: j=-i;i=0
    if x.ndim==1: a=(pan+1)*np.pi/4;x=np.stack([x*np.cos(a),x*np.sin(a)],-1)*1.2
    x=x[j:j+max(0,N-i)];B[i:i+len(x)]+=x*db(g)
noise=lambda d:r.randn(int(d*SR));tt=lambda d:np.arange(int(d*SR))/SR
def env(d,a,rel,p=1.):
    t=tt(d);return np.clip(t/a,0,1)*np.clip((d-t)/rel,0,1)**p
# ---------- voz
V=load('voz.mp3',ch=1)[:,0];V=np.r_[V,np.zeros(N-len(V))];iv,pv=lufs(np.stack([V,V],-1))
# La voz no se comprime: solo un volumen que sube y baja despacio (ventanas de ~0.6 s) para llegar a -14 sin saturar
from scipy.ndimage import minimum_filter1d,gaussian_filter1d,maximum_filter1d
hh=480;pk=np.abs(V[:N//hh*hh]).reshape(-1,hh).max(1);base=7.5
for it in range(14):
    g=np.minimum(db(base),.80/np.maximum(maximum_filter1d(pk,7),1e-6));g=20*np.log10(minimum_filter1d(g,61));g=gaussian_filter1d(g,15);G=db(np.interp(np.arange(N)/hh,np.arange(len(g))+.5,g));Y=V*G;l=lufs(np.stack([Y,Y],-1))
    if abs(l[0]+14)<.06 or base>16: break
    base+=(-14-l[0])*.8
print('voz',iv,pv,'->',l,'volumen dB min/med/max',g.min().round(1),np.median(g).round(1),g.max().round(1));V=Y;V2=np.stack([V,V],-1)
# ---------- musica
M=np.zeros((N,2))
def mus(f,src,t0,t1,fi,fo,g=0.):
    x=load(f'mus/{f}.mp3',src,t1-t0+.02)[:int((t1-t0)*SR)];l=np.sqrt((x**2).mean())+1e-9;x=x/l*.1;t=np.arange(len(x))/SR;d=len(x)/SR;x*=(np.sin(np.clip(t/fi,0,1)*np.pi/2)*np.sin(np.clip((d-t)/fo,0,1)*np.pi/2))[:,None];add(M,x,t0,g)
TM,RI,KU,DR='667_38','667_37','837_54','837_67'
mus(TM,20.,0,6.6,.05,1.6,0);mus(RI,168.,5.0,14.95,.7,.8,1.5);mus(DR,50.,7.3,14.75,.6,.5,-3.5)
mus(TM,64.,15.9,24.,2.2,2.5,-3);mus(KU,129.,21.6,35.8,1.2,1.8,0);mus(TM,72.,27.,37.,2.,2.5,-6)
mus(KU,88.,35.0,47.4,1.4,2.2,1);mus(TM,100.,36.,48.,2.5,2.,-3);mus(TM,136.3,46.3,60.75,1.8,1.2,1)
# ---------- efectos
F=np.zeros((N,2))
def wind(d,c=420,s=1):
    n=int(d*SR);a=np.zeros((n,2));t=np.arange(n)/SR
    for k in range(2):
        for f,g in((c*.6,1.),(c,.6),(c*2.1,.22)): x=flt(r.randn(n),f*.75,f*1.35);a[:,k]+=x*g*(.55+.45*np.sin(2*np.pi*t*(.13+.05*k)+f+s))
    return a/np.abs(a).max()*.5
def boom():
    t=tt(2.6);p=2*np.pi*(46*t+34*(1-np.exp(-t*9))/9);x=np.sin(p)*np.exp(-t*2.1)+.35*np.sin(p*.5)*np.exp(-t*1.4);x+=flt(noise(2.6),None,160)*np.exp(-t*5)*1.2;return np.tanh(x*1.3)*.8*np.clip(t/.004,0,1)
def step():
    d=.26;t=tt(d);x=flt(noise(d),90,900)*np.exp(-t*26)*1.4+flt(noise(d),1800,6500)*np.exp(-((t-.05)/.05)**2)*.30*(r.rand(len(t))>.55)+np.sin(2*np.pi*68*t)*np.exp(-t*32)*.6;return x*.5
def grain(f=None):
    f=f or r.uniform(3200,9800);d=.05;t=tt(d);return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*1.53*t))*np.exp(-t*r.uniform(90,260))*.35+flt(noise(d),5000)*np.exp(-t*400)*.4
def salt(t0,t1,n,g=-14,shape=1.):
    g-=4
    for u in np.sort(r.rand(n))**shape: add(F,grain(),t0+(t1-t0)*u,g+r.uniform(-9,3),r.uniform(-.8,.8))
    d=t1-t0+.2;add(F,flt(noise(d),4500,12000)*env(d,.25,.5)*(.35+.65*r.rand(int(d*SR)))*.06,t0,g+8)
def page(sl=1.):
    d=.42*sl;t=tt(d)/sl;x=flt(noise(d),700,7500);e=np.exp(-((t-.13)/.07)**2)+.55*np.exp(-((t-.27)/.05)**2);m=.5+.5*np.abs(np.interp(t,np.linspace(0,.45,60),r.randn(60)));return x*e*m*.30
def whoosh(d=.9,a=300,b=2600):
    n=int(d*SR);t=np.arange(n)/n;o=np.zeros(n);x=r.randn(n);K=10
    for k in range(K): c=a*(b/a)**(k/(K-1));o+=flt(x,c*.8,c*1.25)*np.exp(-((t-(.15+.6*k/K))/.16)**2)
    return o/np.abs(o).max()*.5*np.sin(np.pi*t)**.8
def thunder():
    d=5.;t=tt(d);x=flt(noise(d),28,120,2);m=np.interp(t,np.linspace(0,d,26),r.rand(26));x*=np.clip(t/.5,0,1)*np.exp(-t*.75)*(.35+m);return x/np.abs(x).max()*.8
def shimmer(f=1318.5,d=1.7):
    t=tt(d);x=sum(np.sin(2*np.pi*f*k*t+k)*a*np.exp(-t*(2.2+k)) for k,a in((1,.5),(2.01,.26),(3.02,.13),(4.98,.06)));return x*np.clip(t/.03,0,1)*.4
def quill(d):
    n=int(d*SR);t=np.arange(n)/SR;x=flt(r.randn(n),1500,6500);m=np.abs(np.sin(2*np.pi*5.2*t))**1.5*(.4+.6*np.interp(t,np.linspace(0,d,int(d*24)+2),r.rand(int(d*24)+2)));return x*m*env(d,.05,.08)*.18
def crackle(t0,t1,g=-20):
    k=int((t1-t0)*5)
    for u in r.rand(k): d=.02;t=tt(d);add(F,flt(noise(d),900,6000)*np.exp(-t*r.uniform(200,600))*.5,t0+(t1-t0)*u,g+r.uniform(-8,4),r.uniform(-.4,.1))
    d=t1-t0;add(F,flt(noise(d),120,500)*env(d,.4,.4)*.02,t0,g+12)
def W(t0,t1,g,c=420):
    d=t1-t0;x=wind(d,c,t0)*np.clip(np.minimum(tt(d)/.5,(d-tt(d))/.5),0,1)[:,None];add(F,x,t0,g)
W(0,2.9,-12);W(6.9,14.6,-11,480);W(14.2,19.4,-7,360);W(31.4,33.6,-15,500);W(38.9,46.8,-12,400);W(46.5,50.4,-19,520)
for k,t in enumerate((.12,.58,1.06)): add(F,step(),t,-3)
add(F,boom(),2.18,1.5);add(F,boom(),21.28,1)
salt(.1,2.4,26,-20);salt(2.45,4.6,300,-13,.9);salt(4.7,5.6,110,-12);salt(16.0,19.0,330,-11,.8);salt(19.1,21.3,40,-19);salt(24.4,25.2,130,-11);salt(26.0,27.0,130,-11);salt(27.8,31.,40,-20);salt(42.8,46.,60,-18);salt(47.,50.,30,-21)
crackle(2.5,6.5);crackle(19.1,31.6,-23);crackle(35.1,39.1,-23);crackle(50.2,54.3,-16)
add(F,thunder(),6.6,-1);add(F,thunder(),11.3,1);add(F,thunder(),44.9,-8);add(F,shimmer(880,2.2),5.25,-13);add(F,shimmer(1318.5),5.6,-15,.3);add(F,whoosh(1.5,180,1200),5.7,-8)
for k in range(17):
    b=7.7+k*.24
    for q in range(3): add(F,step(),b+r.uniform(-.09,.09),(-13 if b<9.7 else -7) if b<11.7 else -30,r.uniform(-.6,.6))
for t in(14.35,14.72): add(F,step(),t,-3)
for k,t in enumerate((19.45,19.86,20.36,20.82,21.02)): add(F,shimmer([659.3,784,880,987.8,1318.5][k],1.1),t,-22)
for k,t in enumerate((37.2,37.82,37.96,38.08,38.36,38.56)): add(F,shimmer([659.3,698.5,784,880,987.8,1318.5][k],1.3),t,-20)
add(F,quill(.55),22.75,-8);add(F,quill(.22),23.4,-12);add(F,quill(.18),26.95,-12)
for t in(27.75,28.25,28.65,28.98,29.28,29.56,29.84,30.14): add(F,page(1.05),t+.05,-7,r.uniform(-.4,.4))
for t,g in((2.42,-8),(7.5,-10),(9.75,-13),(11.7,-10),(19.0,-11),(21.55,-12),(31.55,-11),(33.25,-14),(35.05,-12),(39.05,-10),(46.4,-9),(50.15,-11)): add(F,whoosh(.8),t-.45,g)
add(F,shimmer(440,3.),43.4,-13);add(F,shimmer(880,3.2),45.55,-9);add(F,shimmer(1318.5,2.6),45.75,-13,.3)
t=tt(.75);add(F,flt(noise(.75),250,2200)*np.exp(-((t-.2)/.13)**2)*.45,54.12,0)       # soplo
W(54.6,57.6,-24,300)
# ---------- niveles
act=np.convolve(np.abs(V),np.ones(2400)/2400,'same')>.012
def lev(x,m):  # nivel integrado durante la voz
    y=x[m];return lufs(y)[0]
S=np.abs(V);rel=np.exp(-1/(SR*.30));att=np.exp(-1/(SR*.03));h=SR//200;pk=S[:len(S)//h*h].reshape(-1,h).max(1);e=np.zeros(len(pk));v=0
for i,x in enumerate(pk): c=(np.exp(-1/(200*.03)) if x>v else np.exp(-1/(200*.35)));v=v*c+x*(1-c);e[i]=v
D=np.clip(e/.10,0,1);D=np.interp(np.arange(N)/h,np.arange(len(D)),D)       # 0..1 voz presente
Md=M*(1-.45*D)[:,None];Fd=F*(1-.35*D)[:,None]
gm=(-14-9)-lev(Md,act);gf=(-14-12)-lev(Fd,act);print('gan musica',gm,'fx',gf);Md*=db(gm);Fd*=db(gf)
lim=lambda x,c:x*np.minimum(1,c/np.maximum(np.max(np.abs(x),1),1e-9))[:,None]
# topes suaves de efectos para que nunca pasen la voz
from scipy.ndimage import maximum_filter1d,uniform_filter1d
def soft(x,c): p=maximum_filter1d(np.abs(x).max(1),960);g=uniform_filter1d(np.minimum(1,c/np.maximum(p,1e-9)),960);return x*g[:,None]
Fd=soft(Fd,.30);Md=soft(Md,.30);B=Md+Fd
fo=np.clip((DUR-np.arange(N)/SR)/1.2,0,1);B*=fo[:,None]
X=V2+B;pk_=np.abs(X).max();room=.85-np.abs(V)
B=np.sign(B)*np.minimum(np.abs(B),np.maximum(room,.05)[:,None]) if pk_>.85 else B
X=V2+B;print('pico',np.abs(X).max(),'voz sola pico',np.abs(V).max(),'recortes de fondo',int((np.abs(V2+B)>.89).sum()))
for n,x in(('voz',V2),('mus',Md),('fx',Fd),('mix',X)): sf.write(f'a_{n}.wav',x,SR,subtype='PCM_24');print(n,lufs(x),'con voz',round(lev(x,act),1))
