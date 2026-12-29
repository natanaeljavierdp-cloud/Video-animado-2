"mezcla: voz natural (solo volumen) + musica + efectos sintetizados aqui. python v/audio.py voz.mp3 musica.mp3 carpeta_salida"
import numpy as np,sys,subprocess,soundfile as sf,os; from scipy.signal import butter,sosfilt,fftconvolve; from scipy.ndimage import gaussian_filter1d as g1, maximum_filter1d as mx1
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import plan,pyloudnorm as pyln
VO,MU,OD=sys.argv[1:4]; SR=48000; N=int(round((round(plan.END*24)/24+plan.CIERRE)*SR)); rng=np.random.default_rng(7); T=plan.T; P=plan.S
def load(p,ch): r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac',str(ch),'-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,ch).astype(float)
v=load(VO,1)[:,0]; out=[];p=0
for c,d in plan.CUTS:
    k=int(c*SR); w=np.abs(v[k-4800:k+4800]); j=np.convolve(w,np.ones(480)/480,'same')[480:-480].argmin()+480; k=k-4800+j; out+=[v[p:k],np.zeros(int(d*SR))]; p=k; print('pausa en',round(k/SR,3),'nivel dB',round(20*np.log10(np.abs(v[k-200:k+200]).max()+1e-9),1))
out.append(v[p:]); v=np.concatenate(out); v=np.pad(v,(0,max(0,N-len(v))))[:N]
M=pyln.Meter(SR); 
g=10**((-14-M.integrated_loudness(np.c_[v,v]))/20); v=v*g; pk=np.abs(v).max(); print('ganancia voz dB',round(20*np.log10(g),2),'pico',round(pk,3))
sos=lambda f,k,o=4: butter(o,f,k,fs=SR,output='sos'); bp=lambda x,a,b,o=2: sosfilt(sos((a,b),'band',o),x); lp=lambda x,a,o=4: sosfilt(sos(a,'low',o),x); hp=lambda x,a,o=2: sosfilt(sos(a,'high',o),x)
S=np.zeros((N,2)); BUS={}
def put(x,t,g=1.,pan=0.):
    x=np.asarray(x); x=x if x.ndim==2 else np.c_[x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)]*1.414; i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i)
    if n>0: S[i:i+n]+=x[:n]*g
tt=lambda d: np.arange(int(d*SR))/SR; nz=lambda d: rng.normal(0,1,int(d*SR))
ir=np.c_[nz(2.2),nz(2.2)]*np.exp(-tt(2.2)*3.)[:,None]; ir=np.c_[lp(ir[:,0],3800),lp(ir[:,1],3800)]; ir/=np.sqrt((ir**2).sum(0))
def rev(x,w=.35): x=np.r_[x,np.zeros(int(1.6*SR))]; return np.c_[x,x]+w*np.c_[fftconvolve(x,ir[:,0])[:len(x)],fftconvolve(x,ir[:,1])[:len(x)]]
def boom(f0=95,f1=34,d=1.8,cl=.5): t=tt(d); f=f1+(f0-f1)*np.exp(-t*9); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*2.6); x=np.tanh(1.7*x); return rev(x+cl*lp(nz(d),900)*np.exp(-t*16),.35)
def stamp(): t=tt(.6); x=np.sin(2*np.pi*(70+90*np.exp(-t*40))*t)*np.exp(-t*11)*1.2+lp(nz(.6),1800)*np.exp(-t*38)*.9+bp(nz(.6),1800,5200)*np.exp(-t*70)*.35; return rev(x,.18)
def whoosh(d=.6,a=400,b=3400): t=tt(d)/d; return bp(nz(d),a,b)*np.sin(np.pi*t)**2*.8
def bell(f=196.,d=4.): 
    t=tt(d); x=sum(a*np.sin(2*np.pi*f*r*t+ph)*np.exp(-t*k) for r,a,k,ph in((.5,.45,.55,0),(1,.8,.9,1),(1.19,.5,1.2,2),(1.5,.35,1.5,.5),(2,.55,1.7,1.4),(2.52,.28,2.4,.2),(3.01,.2,3.2,2.2),(4.1,.13,4.5,1))); return rev((x+.25*bp(nz(d),1500,5000)*np.exp(-t*60))*.5,.5)
def fwork(s=0): 
    r=np.random.default_rng(s); d=1.7; t=tt(d); x=lp(r.normal(0,1,len(t)),420)*np.exp(-t*7)*2.6; c=np.zeros(len(t))
    for i in range(46): k=int((.18+r.uniform(0,1.1)**1.2)*SR); n=int(.012*SR); c[k:k+n]+=r.normal(0,1,n)*np.exp(-np.arange(n)/SR*420)*r.uniform(.1,.5)*np.exp(-k/SR*1.4)
    return rev(x+hp(c,2200),.55)
def whistle(d=.7): t=tt(d); f=900+1500*(t/d)**.7; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/d)**1.5*.16
def scratch():   # aguja que raya el disco
    d=.62; t=tt(d); pos=np.sin(2*np.pi*(2.6*t+1.9*t*t)); sp=np.abs(np.gradient(pos)*SR)/30; x=bp(nz(d),500,5200)*np.clip(sp,0,1.6)*.8; f=280+1300*np.clip(sp,0,2); x+=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.16*np.clip(sp,0,1); x*=np.minimum(1,(d-t)/.05); return np.r_[x,bp(nz(.3),1500,6000)*np.exp(-tt(.3)*22)*.5]
def crackle(d): x=np.zeros(int(d*SR)); [x.__setitem__(slice(k,k+30),x[k:k+30]+rng.normal(0,1,30)*rng.uniform(.05,.4)) for k in rng.integers(0,len(x)-40,int(d*26))]; return hp(lp(x,7000),700)+hp(nz(d),3000)*.006
def crowd(d,lvl=1.):   # publico: muchas voces sin palabras (formantes) + ruido
    t=tt(d); x=np.zeros((len(t),2))
    for i in range(34):
        f=rng.uniform(150,420); vb=1+.03*np.sin(2*np.pi*rng.uniform(3,6)*t+rng.uniform(0,6)); ph=2*np.pi*np.cumsum(f*vb*(1+.12*np.sin(2*np.pi*rng.uniform(.2,.6)*t+rng.uniform(0,6))))/SR; s=((ph/(2*np.pi))%1-.5); a=np.clip(.5+.8*np.sin(2*np.pi*rng.uniform(.25,.9)*t+rng.uniform(0,6)),0,1); q=rng.uniform(-.9,.9); y=bp(s,rng.uniform(500,800),rng.uniform(1200,2600))*a; x+=np.c_[y*(1-q)/2,y*(1+q)/2]
    x=x/np.abs(x).max()+np.c_[bp(nz(d),700,3000),bp(nz(d),700,3000)]*.05; e=np.minimum(1,np.minimum(t/.12,(d-t)/.10)); return x*e[:,None]*lvl
def plane(d=2.9,tc=1.55): t=tt(d); e=np.exp(-((t-tc)/.95)**2); x=(lp(nz(d),340)*2.4+bp(nz(d),500,2200)*.6)*e; w=np.sin(2*np.pi*np.cumsum(820*(1.1-.22/(1+np.exp(-(t-tc)*4))))/SR)*e*.09; sk=bp(nz(d),1500,3600)*np.exp(-((t-1.60)/.09)**2)*.8; p_=np.clip((t-tc)*.7,-1,1); x=(x+w+sk)*np.minimum(1,(d-t)/.3); return np.c_[x*np.cos((p_+1)*np.pi/4),x*np.sin((p_+1)*np.pi/4)]*1.4
def riser(d): t=tt(d)/d; x=bp(nz(d),300,2600)*t**2.6*.45+np.sin(2*np.pi*np.cumsum(80+220*t**2)/SR)*t**2*.2; x[-300:]*=np.linspace(1,0,300); return np.c_[x,np.roll(x,211)]
def paper(): t=tt(.55); return bp(nz(.55),1200,7000)*np.sin(np.pi*t/.55)**1.4*(.6+.4*np.sin(60*t))*.6
def line(d=1.): t=tt(d)/d; f=300+700*t; return (np.sin(2*np.pi*np.cumsum(f)/SR)*.18+bp(nz(d),600,3000)*.3)*np.sin(np.pi*t)**1.2
tick=lambda f=2100: np.sin(2*np.pi*f*tt(.05))*np.exp(-tt(.05)*110)+.5*hp(nz(.05),3000)*np.exp(-tt(.05)*260)
# --- efectos en su sitio
F0,F7=plan.F0,plan.F7
put(crackle(F0),0,1.1); put(whoosh(1.2,250,2600),.1,.9); [put(fwork(i),x,.7,q) for i,(x,q) in enumerate(((.25,-.3),(1.5,.4),(2.7,-.5),(3.9,.3),(4.9,-.2)))]; [put(tick(1700 if i%2 else 2000),.5+i*.5,.35,.4) for i in range(10)]
put(scratch(),F0-.42,1.7); put(boom(),F0+.10,1.5); [put(whoosh(.22,500,4200),F0+.06+.09*i,.8,(-.6,.6)[i%2]) for i in range(4)]
put(whoosh(),P['s3']-.3); put(crowd(4.6,.55),P['s3']); [put(fwork(10+i),P['s3']+x,.55,q) for i,(x,q) in enumerate(((.5,-.5),(2.,.5),(3.4,-.2)))]; put(whoosh(.7,300,2200),P['s3']+1.25,.9)
put(whoosh(),P['s4']-.3); put(np.r_[bp(nz(.03),400,3000)*2.5,np.zeros(100)],P['s4']+.05,.9)
put(whoosh(),P['s5a']-.3); put(line(1.0),P['s5a']+.12,1.4); put(boom(80,40,1.,.3),P['s5a']+1.12,.6); put(whoosh(),P['s5b']-.25); put(stamp(),plan.ST[0],1.6)
put(whoosh(),P['s6']-.3); put(whoosh(.8,250,1800),T(20.85),.9); put(paper(),T(21.3),.5)
put(whoosh(),P['s7']-.3); put(crowd(F7-P['s7'],1.5),P['s7'],1.); put(fwork(21),P['s7']+.5,.6); put(scratch()[:int(.5*SR)],F7-.12,1.1); put(boom(),F7+.05,1.2)
[put(tick(1300 if i%2 else 1650),P['s8a']+.02+i*.5,1.2) for i in range(4)]; put(bell(174.,3.4),P['s8a']+.05,.8); put(whoosh(),P['s8b']-.3,.8); [put(fwork(30+i),P['s8b']+x,.4,q) for i,(x,q) in enumerate(((.8,-.6),(2.3,.6)))]
put(whoosh(1.1,150,1600),P['s9']-.35,1.5); [put(lp(nz(.5),600)*np.sin(np.pi*tt(.5)/.5)**2,P['s9']+.5+i*.95,.9,(-.4,.4)[i%2]) for i in range(5)]; put(stamp(),plan.ST[1],1.6); [put(fwork(40+i),P['s9']+x,.5,q) for i,(x,q) in enumerate(((1.1,.5),(2.9,-.5),(4.5,.3)))]
put(plane(),P['s10']-.1,1.6); put(whoosh(),P['s11a']-.3); put(crowd(2.6,.9),P['s11a']+.9,.9); put(fwork(50),P['s11a']+1.4,.4,-.5)
put(whoosh(),P['s11b']-.3); [put(stamp()[:,0]*.5,P['s11b']+.2+i*.476,.35) for i in range(6)]
put(np.r_[lp(nz(2.),110)*.8*np.minimum(1,tt(2.)/.5)],P['s12a'],.7); put(riser(1.35),P['s12a']-.02,.9); put(paper(),P['s12a']+1.30,1.5); put(line(1.),P['s12b'],1.4); put(boom(80,40,1.,.3),P['s12b']+.84,.7); put(stamp(),plan.ST[2],1.6)
put(whoosh(),P['s13']-.3,.8); a=T(51.55); put(line(1.35),a,1.2,-.5); put(line(1.2),a+.55,1.2,.4); put(line(.95),T(53.82)+.15,1.3,.5); [put(boom(80,42,.9,.2),x,.45) for x in(a+1.35,a+1.75,T(53.82)+1.05)]
put(whoosh(),P['s14']-.3); [put(bell(165.,4.),T(57.3)+.22+i*1.25,1.1) for i in range(9)]; [put(fwork(60+i),P['s14']+.1+i*.62,.55,rng.uniform(-.8,.8)) for i in range(16)]; [put(whistle(),P['s14']+.3+i*1.9,.4,rng.uniform(-.6,.6)) for i in range(5)]; put(crowd(4.,.8),P['s14']+.9,.6); put(whoosh(.9),T(58.75),1.)
put(boom(80,34,2.2,.4),plan.END+.05,.9); put(whoosh(.7),plan.END-.35,.9)
# --- musica: suena entera al inicio, se corta en las dos congelaciones y en el suspenso; vuelve despues
m=load(MU,2); off=float(os.environ.get('OFF','0')); m=m[int(off*SR):int(off*SR)+N].copy(); m=np.pad(m,((0,max(0,N-len(m))),(0,0)))
f=np.ones(N); t=np.arange(N)/SR
def dip(a,b,lo,fa=.05,fb=.35): global f; f*=1-(1-lo)*np.clip((t-a)/fa,0,1)*np.clip((b+fb-t)/fb,0,1)
dip(F0-.05,P['s3']-.25,0.); dip(F7,P['s8b']-.1,0.,.03,.6); dip(P['s12a'],P['s12b']-.1,.0,.25,.3); f*=np.clip(t/.05,0,1); k=int(1.6*SR); f[-k:]*=np.cos(np.linspace(0,np.pi/2,k)); m*=f[:,None]
# --- niveles respecto a la voz mientras habla y ducking fuerte
env=g1(mx1(np.abs(v),int(.09*SR)),SR*.030); act=np.clip(env/(np.abs(v).max()*.14),0,1); act=mx1(act,int(.12*SR)); act=g1(act,SR*.045); R=lambda x,w: 10*np.log10((x[w]**2).mean()+1e-12); w=act>.9; vo=R(v,w)
def fit(x,target,duck):
    y=x*(10**(-(duck*act)/20))[:,None]; a=np.abs(y).max(1); ww=w&(g1(a,2400)>.02*a.max()); y*=10**((vo+target-R(y.mean(1),ww))/20); return y
m=fit(m,-16,8); S=fit(S,-18,9)
def soft(x,l,r=.12): a=np.abs(x); return np.where(a>l,np.sign(x)*(l+r*np.tanh((a-l)/r)),x)
# el limitador baja los golpes; se compensa hasta quedar en -18
for _ in range(6): S=soft(S*10**((vo-18-R(S.mean(1),w))/20*.8),.40)
print('musica dB vs voz',round(R(m.mean(1),w)-vo,2),'efectos',round(R(S.mean(1),w)-vo,2)); [print(n,'pico hablando',round(np.abs(x[w]).max(),3),'pico',round(np.abs(x).max(),3)) for n,x in(('musica',m),('fx',S))]
bed=m+S
# picos: la voz no se toca; se agacha solo el fondo donde la suma pasaria de -1 dB
from scipy.ndimage import minimum_filter1d as mn1
LIM=.89; pv=np.abs(v); print('voz pico',pv.max(),'muestras de voz sobre el limite',int((pv>LIM).sum()))
room=np.maximum(LIM-pv,.0); gb=np.minimum(1,room/(np.abs(bed).max(1)+1e-9)); gb=g1(mn1(gb,int(.012*SR)),SR*.002); bed=bed*np.minimum(gb,1)[:,None]
os.makedirs(OD,exist_ok=True); mix=v[:,None]+bed; print('mezcla LUFS',round(M.integrated_loudness(mix),2),'pico',round(np.abs(mix).max(),3)); sf.write(OD+'/voz.wav',v,SR,'FLOAT'); sf.write(OD+'/bed.wav',bed,SR,'FLOAT'); sf.write(OD+'/mix_raw.wav',mix,SR,'FLOAT')
