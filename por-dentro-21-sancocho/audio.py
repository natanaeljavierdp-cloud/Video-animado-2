"""Efectos sintetizados + mezcla. uso: audio.py VOZ.mp3 MUSICA.mp3 CIERRE.mp4 TMPDIR"""
import numpy as np,subprocess,sys,json
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; voz,mus,cie,T=sys.argv[1:5]; D=69.80; N=int(D*SR); rng=np.random.RandomState(1)
def load(p,ch=1): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,'f4').reshape(-1,ch).astype(float)
def save(p,x): x=np.asarray(x,'f4'); subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac',str(x.shape[1]),'-i','-','-c:a','pcm_f32le',p],input=x.tobytes(),check=True)
def lufs(x):
    p=T+'/_l.wav'; save(p,x if x.ndim>1 else x[:,None]); e=subprocess.run(['ffmpeg','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; s=e[e.rindex('Summary'):]; return float(s.split('I:')[1].split()[0]),float(s.split('Peak:')[1].split()[0])
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x); lp=lambda x,a,o=2:sosfilt(butter(o,a,'low',fs=SR,output='sos'),x); hp=lambda x,a,o=2:sosfilt(butter(o,a,'high',fs=SR,output='sos'),x)
t_=lambda d:np.arange(int(d*SR))/SR; nz=lambda d:rng.randn(int(d*SR)); nm=lambda x:x/(np.abs(x).max()+1e-9)
def smooth(x,ms): k=int(ms*SR/1000); return np.convolve(x,np.ones(k)/k,'same')
fx=np.zeros((N+SR*3,2)); bed=np.zeros((N+SR*3,2))
def put(x,t,g=1.,pan=0.,b=None):
    b=fx if b is None else b; i=int(t*SR); x=x*g; n=min(len(x),len(b)-i); b[i:i+n,0]+=x[:n]*np.sqrt((1-pan)/2)*1.414; b[i:i+n,1]+=x[:n]*np.sqrt((1+pan)/2)*1.414
def blub(f=300,d=.09): t=t_(d); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*(t/d)**2))/SR)*np.exp(-t*26)*np.minimum(1,t*400)
def whoosh(d=.45,a=300,b=2600): t=t_(d); n=nz(d); e=np.sin(np.pi*t/d)**2; k=np.linspace(0,1,8); o=sum(bp(n,max(60,lerp*.7),lerp*1.5)*np.exp(-((t/d-q)/.13)**2) for q in k for lerp in [a+(b-a)*np.sin(np.pi*q)]); return nm(o*e)
def pop(f=520): t=t_(.10); return nm(np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*60)))/SR)*np.exp(-t*42))
def splash(): t=t_(.55); s=bp(nz(.55),500,5200)*np.exp(-t*9)*np.minimum(1,t*120); s=nm(s)*.7; th=np.sin(2*np.pi*np.cumsum(95+90*np.exp(-t*30))/SR)*np.exp(-t*16); s+=th*.7; [s.__iadd__(np.pad(blub(rng.uniform(350,900),.07),(int(rng.uniform(.05,.4)*SR),0))[:len(s)].copy()*0.25 if False else np.resize(np.r_[np.zeros(int(rng.uniform(.05,.35)*SR)),blub(rng.uniform(350,900),.07),np.zeros(SR)],len(s))*.28) for _ in range(5)]; return nm(s)
def clang(f0=2100,d=.8): t=t_(d); s=sum(a*np.sin(2*np.pi*f0*r*t+rng.rand()*6)*np.exp(-t*k) for r,a,k in [(1,1,9),(1.51,.8,11),(2.27,.7,14),(2.93,.5,18),(3.88,.35,24),(.52,.4,7)]); return nm(s+bp(nz(d),2500,9000)*np.exp(-t*70)*2)
def wood(f=210): t=t_(.22); return nm(np.sin(2*np.pi*f*t)*np.exp(-t*34)+.6*np.sin(2*np.pi*f*2.4*t)*np.exp(-t*50)+bp(nz(.22),300,2500)*np.exp(-t*90))
def crack(): t=t_(.6); s=np.zeros(len(t)); 
for _ in (0,): pass
def crack():
    s=np.zeros(int(.7*SR))
    for i in range(16): u=int((rng.rand()**2)*.32*SR); w=bp(nz(.05),900,7000)*np.exp(-t_(.05)*110); s[u:u+len(w)]+=w*rng.uniform(.4,1)
    for i in range(12): u=int((.05+rng.rand()*.45)*SR); q=t_(.14); w=np.sin(2*np.pi*rng.uniform(3200,7600)*q)*np.exp(-q*38)*.22; s[u:u+len(w)]+=w[:len(s)-u]
    return nm(s)
def grunt(f=95,d=.28): # puerco suave
    t=t_(d); ph=np.cumsum(f*(1+.25*np.sin(np.pi*t/d))+6*smooth(rng.randn(len(t)),6)*8)/SR; src=(ph%1<.25).astype(float)-.25+.5*rng.randn(len(t))*(ph%1<.4); o=bp(src,280,620)+.7*bp(src,900,1500)+.25*bp(src,2000,2900); return nm(o*np.sin(np.pi*np.clip(t/d,0,1))**.6)
def boing(): t=t_(.5); return nm(np.sin(2*np.pi*np.cumsum(170+120*np.sin(2*np.pi*9*t)*np.exp(-t*5)+90*t)/SR)*np.exp(-t*6))
def ding(f): t=t_(.9); return nm(sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in[(1,1,5),(2,.4,8),(3.01,.2,12)]))
def slide(a,b,d=.4): t=t_(d); return nm(np.sin(2*np.pi*np.cumsum(a*(b/a)**(t/d))/SR)*np.sin(np.pi*t/d)**.5)
def step(): t=t_(.06); return nm(np.sin(2*np.pi*(240+300*np.exp(-t*80))*t)*np.exp(-t*70))
# cama: caldo hirviendo y leña
L=N+SR*2; b=np.zeros(L); tt=0
while tt<D: f=rng.uniform(170,620); q=blub(f,rng.uniform(.05,.12))*rng.uniform(.25,1); i=int(tt*SR); b[i:i+len(q)]+=q; tt+=rng.exponential(.045)
sim=lp(hp(rng.randn(L),120),700)*.05; boil=b*.35+sim
c=np.zeros(L); tt=0
while tt<D: q=bp(nz(.02),1200,8000)*np.exp(-t_(.02)*rng.uniform(150,500))*rng.uniform(.1,1)**2; i=int(tt*SR); c[i:i+len(q)]+=q; tt+=rng.exponential(.11)
fire=c*1.1+lp(rng.randn(L),260)*(.22+.10*smooth(rng.randn(L),300)*17)*.5
tl=np.arange(L)/SR; near=lambda segs:smooth(sum(((tl>a)&(tl<b_))*g for a,b_,g in segs)+0.,250)
g=near([(0,9.4,.8),(10.5,18.8,1.1),(18.8,28.7,.8),(28.7,39.3,.85),(39.3,47.8,.55),(47.9,54.4,.12),(57.9,69.8,.8)]); put(boil*g,0,.9,-.1,bed); put(fire*g,0,.7,.15,bed)
P=lambda x,t,g=1.,pan=0:put(x,t,g,pan)
for t,p in((.40,-.5),(1.40,0),(2.55,.5),(4.75,0),(5.5,0)): P(whoosh(.42),t,.40,p)
for t,p in((8.45,-.5),(8.55,.5)): P(whoosh(.3,500,3500),t,.4,p)
for t,f in((8.74,2100),(9.04,2500),(9.30,1850)): P(clang(f),t,.62)
P(crack(),9.76,.8); P(wood(140),9.82,.6)
P(slide(500,240,.5),11.0,.10); P(whoosh(.7,200,1500),11.0,.45); P(clang(900,.6),12.0,.18)
for t in(13.16,13.68,14.40,15.06): P(pop(),t,.55)
P(whoosh(1.3,180,1200),16.4,.5); P(slide(320,760,1.1),16.5,.13); 
for i in range(7): t0=19.75+.6*i; P(pop(430+30*i),t0-.5,.32); P(splash(),t0,.75,rng.uniform(-.3,.3))
P(whoosh(.35),23.6,.3)
for i in range(4): P(pop(500+90*i),24.02+.17*i,.55,(-.4,.4)[i%2])
for i,t in enumerate((25.35,26.45,27.60)):
    P(grunt(92+8*i,.26),t+.32,.55,-.2); P(grunt(104+8*i,.18),t+.62,.4,.2); P(boing(),t+.40,.12)
    for j in range(8): P(step(),t+.05+j*.13,.16,-.7+j*.2)
P(whoosh(.45),28.6,.35)
for i in range(8): P(splash(),30.05+.19*i,.42,rng.uniform(-.4,.4))
P(splash(),31.72,.6); P(pop(300),31.8,.4); P(splash(),33.05,.35,-.4); P(ding(660),33.65,.28,-.3); P(splash(),35.05,.45,.4); P(ding(990),34.75,.28,.3); P(splash(),35.55,.6); P(boing(),35.7,.35)
P(whoosh(.5),36.4,.4); P(wood(120),36.95,.55)
for i in range(4): P(ding((523,659,784,1047)[i]),37.45+.10*i,.20)
P(whoosh(1.0,250,1300),37.4,.5)
P(whoosh(.45),39.2,.35)
for i in range(6): P(wood(260+25*i),40.5+.13*i,.42,-.4+i*.16)
for i in range(3): P(ding(700+120*i),41.60+.12*i,.24)
for i in range(11): P(step(),42.80+i*.112,.30,-.8+i*.08)
P(wood(330),43.95,.5); P(slide(900,1500,.12),44.14,.16); P(boing(),44.2,.35); P(slide(520,230,.5),45.0,.14)
for i in range(15): P(step(),45.78+i*.115,.30*(1-i/18),-i*.06)
P(whoosh(.4),47.75,.3); P(ding(1560),48.3,.12,.2); P(whoosh(.7,200,3200),54.2,.95); P(boing(),54.85,.35)
for t,f,p in((55.15,90,-.6),(55.55,108,.5),(56.0,84,0),(56.45,115,-.3),(56.95,96,.6),(57.4,102,-.1)): P(grunt(f,rng.uniform(.2,.32)),t,.6,p)
P(whoosh(.5),57.8,.4)
for i in range(3): P(whoosh(.35,300,1500),59.45+i*.12,.2,(-.5,0,.5)[i]); P(wood(170-10*i),60.45+.10*i,.35,(-.5,0,.5)[i])
P(pop(620),63.95,.5)
for i,t in enumerate((65.05,66.10,66.95)): P(whoosh(.35),t-.12,.32,(-.5,0,.5)[i]); P(pop(560+60*i),t,.45,(-.5,0,.5)[i])
P(whoosh(.5),67.4,.3); P(ding(880),67.7,.15)
# voz: solo volumen (frase de la familia +4 dB con rampas suaves)
v=load(voz)[:,0]; v=np.r_[v,np.zeros(max(0,N-len(v)))][:N]; tv=np.arange(N)/SR; e=np.interp(tv,[0,7.75,7.95,10.36,10.55,D],[0,0,4,4,0,0]); v=v*10**(e/20); l,p=lufs(np.c_[v,v]); v*=10**((-14-l)/20); print('voz',lufs(np.c_[v,v]))
# música a -16 dB y efectos a -18 dB respecto a la voz, con ducking
m=load(mus,2); m=m[int(8*SR*0):][:N]; m=np.r_[m,np.zeros((max(0,N-len(m)),2))]; m*=10**((-14-16-lufs(m)[0])/20)
f_=(fx+bed*.42)[:N]; f_*=10**((-14-18-lufs(f_)[0])/20)
env=np.sqrt(smooth(v**2,60)+1e-12); act=np.clip((20*np.log10(env)+44)/14,0,1); k=np.exp(-1/(SR*.35)); a_=act[::48]; o=np.zeros(len(a_)); y=0
for i,x in enumerate(a_): y=x if False else (y+(x-y)*(.12 if x>y else .0035)); o[i]=y
duck=np.interp(np.arange(N),np.arange(len(o))*48,o); gm=10**(-7*duck/20); gf=10**(-5*duck/20)
# el nivel -16/-18 se mide con la voz sonando (ya con ducking)
on=act>.6
def lev(x): return 10*np.log10((x[on]**2).mean()+1e-12)
vl=lev(np.c_[v,v]); m=m*gm[:,None]; m*=10**((vl-16-lev(m))/20); f_=f_*gf[:,None]; f_*=10**((vl-18-lev(f_))/20)
pk=np.abs(f_).max(1); lim=.16; f_*=np.minimum(1,lim/np.maximum(smooth(np.maximum.reduceat(pk,np.arange(0,N,240)).repeat(240)[:N],12),1e-6))[:,None]
print('rel música %.1f dB, efectos %.1f dB'%(lev(m)-vl,lev(f_)-vl))
fade=np.interp(tv,[0,.02,68.9,69.75,D],[0,1,1,0,0])[:,None]; mix=np.c_[v,v]+(m+f_)*fade
c=load(cie,2); lc,pc=lufs(c); c*=10**((-14-lc)/20); n=int(.01*SR); c[:n]*=np.linspace(0,1,n)[:,None]; x=np.r_[mix,c]; print('mezcla',lufs(mix),'cierre original',lc,pc)
pk=np.abs(x).max(1); blk=np.maximum.reduceat(pk,np.arange(0,len(x),48)); w=np.array([blk[max(0,i-6):i+7].max() for i in range(len(blk))]); g=np.minimum(1,.84/np.maximum(w,1e-6)); g=np.convolve(np.pad(g,6,'edge'),np.ones(13)/13,'valid'); x*=np.interp(np.arange(len(x)),np.arange(len(g))*48+24,g)[:,None]
save(T+'/mezcla.wav',x); save(T+'/fx.wav',f_); print('final',lufs(x),len(x)/SR)
