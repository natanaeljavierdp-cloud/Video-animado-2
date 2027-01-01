"""Efectos propios (sintetizados), música y mezcla. uso: audio.py voz48.f32 musica.mp3 cierre.mp4 TMP"""
import numpy as np,subprocess,sys
from scipy.signal import butter,sosfilt
SR=48000; voz,mus,cie,T=sys.argv[1:5]; D=64.5; N=int(D*SR); rng=np.random.RandomState(1)
def load(p,ch=1): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,'f4').reshape(-1,ch).astype(float)
def save(p,x): x=np.asarray(x,'f4'); subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac',str(x.shape[1]),'-i','-','-c:a','pcm_f32le',p],input=x.tobytes(),check=True)
def lufs(x):
    p=T+'/_l.wav'; save(p,x if x.ndim>1 else x[:,None]); e=subprocess.run(['ffmpeg','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; s=e[e.rindex('Summary'):]; return float(s.split('I:')[1].split()[0]),float(s.split('Peak:')[1].split()[0])
def flt(x,f,ty,o=2): return sosfilt(butter(o,f,ty,fs=SR,output='sos'),x)
bp=lambda x,a,b,o=2:flt(x,[a,b],'band',o); lp=lambda x,a,o=2:flt(x,a,'low',o); hp=lambda x,a,o=2:flt(x,a,'high',o)
t_=lambda d:np.arange(int(d*SR))/SR; nz=lambda d:rng.randn(int(d*SR)); nm=lambda x:x/(np.abs(x).max()+1e-9)
def smooth(x,ms): k=int(ms*SR/1000); c=np.cumsum(np.r_[np.zeros(k//2+1),x,np.zeros(k-k//2)]); return (c[k:]-c[:-k])[:len(x)]/k
fx=np.zeros((N+SR*4,2)); bed=np.zeros((N+SR*4,2))
def put(x,t,g=1.,pan=0.,b=None):
    b=fx if b is None else b; i=int(t*SR); x=x*g
    if i<0: x=x[-i:]; i=0
    n=min(len(x),len(b)-i); b[i:i+n,0]+=x[:n]*np.sqrt((1-pan)/2)*1.414; b[i:i+n,1]+=x[:n]*np.sqrt((1+pan)/2)*1.414
def blub(f=300,d=.09): t=t_(d); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*(t/d)**2))/SR)*np.exp(-t*26)*np.minimum(1,t*400)
def whoosh(d=.45,a=300,b=2600):
    t=t_(d); n=nz(d); o=0
    for q in np.linspace(0,1,8): f=a+(b-a)*np.sin(np.pi*q); o=o+bp(n,max(60,f*.7),f*1.5)*np.exp(-((t/d-q)/.13)**2)
    return nm(o*np.sin(np.pi*t/d)**2)
def pop(f=520): t=t_(.10); return nm(np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*60)))/SR)*np.exp(-t*42))
def ding(f): t=t_(.9); return nm(sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in[(1,1,5),(2,.4,8),(3.01,.2,12)]))
def slide(a,b,d=.4): t=t_(d); return nm(np.sin(2*np.pi*np.cumsum(a*(b/a)**(t/d))/SR)*np.sin(np.pi*t/d)**.5)
def tamb(f=92,d=.75,borde=False):
    """golpe de tambora"""
    t=t_(d); s=np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*38)))/SR)*np.exp(-t*7)+.5*np.sin(2*np.pi*np.cumsum(f*1.58*(1+.5*np.exp(-t*50)))/SR)*np.exp(-t*13)+.5*bp(nz(d),350,2600)*np.exp(-t*60)
    return nm(np.tanh(s*1.6)) if not borde else nm(bp(nz(d),900,4200)*np.exp(-t*75)+.7*np.sin(2*np.pi*760*t)*np.exp(-t*60))
def grave(): t=t_(1.9); return nm(np.tanh(2.2*np.sin(2*np.pi*np.cumsum(41+75*np.exp(-t*16))/SR)*np.exp(-t*2.1))+.35*lp(nz(1.9),500)*np.exp(-t*14))
def chap(g=1.):
    """chapuzón"""
    d=1.5; t=t_(d); s=bp(nz(d),450,6000)*np.exp(-t*4.2)*np.minimum(1,t*150)+.8*bp(nz(d),180,900)*np.exp(-t*7); s=nm(s)*.8+np.sin(2*np.pi*np.cumsum(70+110*np.exp(-t*22))/SR)*np.exp(-t*9)*.8
    for _ in range(26): q=blub(rng.uniform(300,1100),.08)*rng.uniform(.08,.3); i=int(rng.uniform(.15,1.2)*SR); s[i:i+len(q)]+=q[:len(s)-i]
    return nm(s)*g
def motor():
    """motorcito que tose y se apaga"""
    d=1.35; t=t_(d); f=np.interp(t,[0,.35,.5,.7,.85,1.0,1.35],[34,31,20,26,13,9,3]); ph=np.cumsum(f)/SR; p=np.exp(-(ph%1)*5.); s=bp(nz(d),120,1500)*p*1.2+p*np.sin(2*np.pi*(ph%1)*3)*.9; return nm(np.tanh(s*1.5)*np.interp(t,[0,.03,.95,1.3,1.35],[0,1,.9,.5,0]))
def puff(): d=.5; t=t_(d); return nm(bp(nz(d),150,1400)*np.exp(-t*8)*np.minimum(1,t*60))
def gaviota(f=1500,n=3):
    o=np.zeros(int(.34*n*SR)+SR//2)
    for i in range(n): d=rng.uniform(.20,.30); t=t_(d); q=f*(1+.35*np.sin(np.pi*(t/d)**.6)-.25*t/d)*rng.uniform(.95,1.05); ph=2*np.pi*np.cumsum(q*(1+.012*np.sin(2*np.pi*38*t)))/SR; s=(np.sin(ph)+.55*np.sin(2*ph)+.35*np.sin(3*ph))*np.sin(np.pi*t/d)**.7; k=int(i*.33*SR); o[k:k+len(s)]+=s*(1-.18*i)
    return nm(o)
def crujido(d=.6):
    s=np.zeros(int(d*SR)); tt=0
    while tt<d-.06: i=int(tt*SR); q=t_(.05); w=np.sin(2*np.pi*rng.uniform(260,520)*q)*np.exp(-q*90)+.5*bp(nz(.05),300,1800)*np.exp(-q*120); s[i:i+len(w)]+=w[:len(s)-i]*rng.uniform(.4,1); tt+=rng.uniform(.012,.05)
    return nm(s)
def arrastre(d=.9): t=t_(d); return nm(bp(nz(d),200,2600)*np.exp(-t*3.4)*np.minimum(1,t*40)+.7*lp(nz(d),160)*np.exp(-t*4))
def tela(d=.6): t=t_(d); return nm(bp(nz(d),500,3800)*(np.sin(np.pi*t/d)**1.2)*(.5+.5*np.sin(2*np.pi*9*t)**2))
def paso(): t=t_(.10); return nm(bp(nz(.10),350,3000)*np.exp(-t*42)*np.minimum(1,t*200))
def tirit(d=.9): t=t_(d); s=np.zeros(len(t)); [s.__setitem__(slice(i,i+480),s[i:i+480]+(hp(nz(.01),1800)*np.exp(-t_(.01)*420))[:max(0,len(s)-i)]) for i in range(0,len(s)-480,int(SR/15))]; return nm(s)
def aleteo(d=1.6): t=t_(d); return nm(lp(nz(d),900)*(.5+.5*np.sin(2*np.pi*17*t))**3*np.sin(np.pi*t/d)**.5)
def boing(): t=t_(.5); return nm(np.sin(2*np.pi*np.cumsum(170+120*np.sin(2*np.pi*9*t)*np.exp(-t*5)+90*t)/SR)*np.exp(-t*6))
# --- cama de mar: olas que rompen, y río
L=N+SR*2; tl=np.arange(L)/SR; o1=bp(rng.randn(L),140,1500); o2=hp(rng.randn(L),1400); ol=np.zeros((L,2))
for ch in (0,1):
    e=sum(np.clip(np.sin(2*np.pi*tl/p+f+ch*.5),0,1)**2.2 for p,f in((5.1,.3),(7.3,2.1),(3.9,4.)))/1.5; ol[:,ch]=o1*(.25+e)*.55+lp(o2,7000)*(.04+.5*e**1.6)*.16
rio=bp(rng.randn(L),500,4200)*(.7+.3*np.sin(tl*7.3)*np.sin(tl*3.1))*.35
for _ in range(1100): q=blub(rng.uniform(380,1500),.06)*rng.uniform(.05,.35); i=int(rng.rand()*(L-9000)); rio[i:i+len(q)]+=q
def near(segs): return smooth(sum(((tl>a)&(tl<b))*g for a,b,g in segs)+0.,160)
mar=near([(0,5.86,1.),(5.86,8.05,.3),(8.05,9.8,.8),(9.8,13.9,.10),(13.9,45.9,1.),(45.9,57.9,.14),(57.9,66,.9)]); agua=near([(5.86,8.05,1.2),(8.05,9.8,.2),(45.9,57.9,.9)])
bed[:L]+=ol*mar[:,None]+(rio*agua)[:,None]*.9
P=lambda x,t,g=1.,pan=0:put(x,t,g,pan)
for t,f in((0.02,96),(.74,88),(1.50,80),(2.45,96),(3.90,88),(5.86,80)): P(tamb(f),t,1.); P(tamb(borde=True),t+.16,.22,.2)
for i in range(3): P(tamb(borde=True),8.14+.14*i,.25)
P(tamb(84),9.18,.7); P(tamb(74),9.45,.9)
for t in(.52,1.28,2.24,3.68,5.64,7.83): P(whoosh(.42),t,.40,rng.uniform(-.4,.4))
for t,p in((.9,-.5),(3.0,.5),(16.2,.5),(19.3,-.6),(23.6,.4),(31.0,-.4),(34.1,.6),(40.6,-.5),(43.2,.5),(58.5,-.5),(61.5,.5)): P(gaviota(rng.uniform(1250,1700),rng.randint(2,5)),t,.17,p)
P(crujido(.5),10.85,.4); P(aleteo(2.2),11.4,.28,.1); P(slide(700,1500,.35),11.5,.07); P(boing(),12.95,.16); P(whoosh(.9,200,1800),14.0,.6)
P(whoosh(.5),15.5,.3)
for i in range(22): P(pop(700+22*i),16.35+.9*i/22,.11)
P(ding(1047),17.30,.25); P(whoosh(1.25,220,2600),20.2,.85); P(pop(480),21.45,.35); [P(pop(600+120*i),22.13+.13*i,.22) for i in range(3)]
P(crujido(1.2),23.6,.3,-.3); P(crujido(1.),24.9,.25,.4); P(whoosh(.4),25.5,.3); P(chap(.35),26.0,.35)
P(arrastre(1.1),28.5,.95); P(grave(),28.55,.45); P(crujido(.7),28.7,.5); P(motor(),29.05,.95); P(puff(),30.0,.5); P(puff(),30.22,.35)
P(whoosh(.5),30.3,.3); P(tela(.9),33.0,.5,-.2); P(tela(.5),33.8,.45); P(whoosh(.5,200,2200),34.25,.55); P(grave(),35.33,1.15); P(tamb(70),35.33,.6)
P(whoosh(.4),36.3,.3); t=t_(.7); P(nm(sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,k in((410,6),(655,8),(1120,12),(1730,16)))),36.5,.28)
for i in range(20): P(paso(),37.1+.12*i,.10,-.3+.03*i)
P(whoosh(.4),39.7,.3); P(ding(1568),40.2,.14); P(ding(2093),40.32,.12); P(ding(880),42.02,.22)
P(whoosh(.5),42.45,.3); P(tamb(80),42.62,.5); P(tamb(96),15.70,.5); P(tamb(88),30.52,.5); P(whoosh(1.3,200,1400),45.9,.45); P(whoosh(1.1,200,1700),47.6,.4)
for i in range(6): P(paso(),49.1+.26*i,.42,.3-.05*i)
P(slide(260,620,.35),50.8,.16); P(chap(1.),51.40,1.15); P(grave(),52.84,.6); P(tirit(.5),53.25,.5); P(tirit(1.1),53.9,.45); 
for i,f in enumerate((2093,2637,3136)): P(ding(f),52.86+.05*i,.12)
P(chap(.4),54.95,.4); P(tirit(.8),56.6,.25); P(whoosh(.5),57.65,.35)
for i,t in enumerate((57.98,58.12,58.26)): P(pop(520+90*i),t,.3,(-.5,0,.5)[i])
for i,(t,f) in enumerate(((61.07,96),(62.07,88),(62.97,80))): P(tamb(f),t,.75,(-.4,0,.4)[i])
P(ding(1047),63.7,.2); P(whoosh(.5),64.1,.4)
# --- voz: solo volumen
v=np.fromfile(voz,'f4').astype(float); v=np.r_[v,np.zeros(max(0,N-len(v)))][:N]; tv=np.arange(N)/SR; l,p=lufs(np.c_[v,v]); v*=10**((-14-l)/20); print('voz',lufs(np.c_[v,v]))
# --- música con pausas cortas antes de cada chiste
m=load(mus,2)[:N]; PA=[(8.02,8.16),(11.24,11.36),(12.34,12.5),(21.02,21.28),(28.36,28.58),(29.32,29.44),(34.24,34.48),(35.20,35.86),(41.66,41.92),(51.16,51.42),(52.70,53.24),(55.14,55.5),(59.46,59.62)]
ga=np.ones(N)
for a,b in PA: ga=np.minimum(ga,np.interp(tv,[a-.05,a,b,b+.06],[1,0,0,1]))
ga=np.minimum(ga,np.interp(tv,[0,.01,64.0,64.45,D],[0,1,1,0,0])); m=m*ga[:,None]
f_=(fx+bed*.30)[:N]
env=np.sqrt(smooth(v**2,60)+1e-12); act=np.clip((20*np.log10(env)+44)/14,0,1); a_=act[::48]; o=np.zeros(len(a_)); y=0
for i,x in enumerate(a_): y+=(x-y)*(.12 if x>y else .0035); o[i]=y
duck=np.interp(np.arange(N),np.arange(len(o))*48,o); gm=10**(-8*duck/20); gf=10**(-6*duck/20); on=act>.6
def lev(x): return 10*np.log10((x[on]**2).mean()+1e-12)
vl=lev(np.c_[v,v]); m=m*gm[:,None]; m*=10**((vl-16-lev(m))/20); f_=f_*gf[:,None]; f_*=10**((vl-18-lev(f_))/20)
pk=np.abs(f_).max(1); q=np.maximum.reduceat(pk,np.arange(0,N,240)).repeat(240)[:N]; f_*=np.minimum(1,.20/np.maximum(smooth(q,12),1e-6))[:,None]; f_*=10**((vl-18-lev(f_))/20)
print('rel música %.1f dB, efectos %.1f dB'%(lev(m)-vl,lev(f_)-vl)); fade=np.interp(tv,[0,.01,64.1,64.48,D],[0,1,1,0,0])[:,None]; mix=np.c_[v,v]+(m+f_)*fade
c=load(cie,2)[:4*SR]; c=np.r_[c,np.zeros((4*SR-len(c),2))]; lc,pc=lufs(c); c*=10**((-14-lc)/20); n=int(.01*SR); c[:n]*=np.linspace(0,1,n)[:,None]; x=np.r_[mix,c]; print('cierre original',lc,pc)
pk=np.abs(x).max(1); blk=np.maximum.reduceat(pk,np.arange(0,len(x),48)); w=np.array([blk[max(0,i-6):i+7].max() for i in range(len(blk))]); g=np.minimum(1,.84/np.maximum(w,1e-6)); g=np.convolve(np.pad(g,6,'edge'),np.ones(13)/13,'valid'); x*=np.interp(np.arange(len(x)),np.arange(len(g))*48+24,g)[:,None]
save(T+'/mezcla.wav',x); save(T+'/fx.wav',f_); print('final',lufs(x),len(x)/SR)
