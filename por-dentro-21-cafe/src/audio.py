"""Mezcla: voz (solo ganancia, -14 LUFS), música -9 dB con ducking, efectos -12 dB. Todo estéreo 48 kHz."""
import numpy as np,soundfile as sf,librosa,pyloudnorm as pyln,subprocess,os,sys,json
from scipy.signal import butter,sosfilt,fftconvolve
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');SR=48000;DUR=58.64;N=int(round(DUR*SR));M=pyln.Meter(SR);rg=np.random.default_rng(11);DB=lambda d:10**(d/20)
def bp(x,lo,hi,o=2):return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x,axis=0)
def lp(x,f,o=2):return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f,o=2):return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
def env(pts,n=N):t=np.arange(n)/SR;return np.interp(t,[p[0] for p in pts],[p[1] for p in pts])
# ---------------- voz
v,sr=sf.read(f'{R}/in/voz.wav');assert sr==SR;v=v if v.ndim==1 else v.mean(1);v=np.pad(v,(0,max(0,N-len(v))))[:N];voz=np.stack([v,v],1);gv=-14-M.integrated_loudness(voz);voz=voz*DB(gv);print('voz ganancia %.2f dB pico %.2f dBFS'%(gv,20*np.log10(abs(voz).max())))
# ---------------- efectos sintetizados
sfx=np.zeros((N+SR*4,2))
def add(x,t,g=1.,pan=0.):
    i=int(t*SR);x=np.asarray(x);x=np.stack([x*np.sqrt(.5*(1-pan)),x*np.sqrt(.5*(1+pan))],1)*1.414 if x.ndim==1 else x
    if i<0:x=x[-i:];i=0
    n=min(len(x),len(sfx)-i);sfx[i:i+n]+=x[:n]*g
def noise(d):return rg.normal(size=int(d*SR))
def pink(d):
    n=int(d*SR);f=np.fft.rfft(rg.normal(size=n));k=np.arange(len(f));k[0]=1;x=np.fft.irfft(f/np.sqrt(k),n);return x/x.std()
def fadeio(x,a=.25,b=.35):
    n=len(x);t=np.arange(n)/SR;return x*np.clip(t/a,0,1)*np.clip((n/SR-t)/b,0,1)
def slow(d,f,s):t=np.arange(int(d*SR))/SR;return .5+.28*np.sin(2*np.pi*f*t+s)+.22*np.sin(2*np.pi*f*2.3*t+s*3)
def bird(s):
    r=np.random.default_rng(s);o=np.zeros(int(1.3*SR));f0=r.uniform(2600,4300);p=0
    for i in range(r.integers(3,8)):
        d=r.uniform(.05,.13);n=int(d*SR);t=np.arange(n)/n;f=f0*(1+r.uniform(-.22,.28)*t+.06*np.sin(2*np.pi*r.uniform(1,4)*t));x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t)**1.4;i0=int(p*SR)
        if i0+n<len(o):o[i0:i0+n]+=x*r.uniform(.5,1)
        p+=d+r.uniform(.03,.10)
    ir=np.exp(-np.arange(int(.7*SR))/SR*7)*rg.normal(size=int(.7*SR))*.018;ir[0]=1;return fftconvolve(o,ir)
def wind(d,s=0):return np.stack([fadeio(bp(pink(d),120,700)*slow(d,.23,s+i*.6),.5,.5) for i in(0,1)],1)*.5
def water(d):
    b=np.stack([bp(pink(d),350,3800)*(.6+.4*slow(d,1.7,i)) for i in(0,1)],1)*.45
    for _ in range(int(d*26)):
        n=int(rg.uniform(.02,.06)*SR);t=np.arange(n)/SR;f=rg.uniform(420,1500);x=np.sin(2*np.pi*(f*t+f*rg.uniform(2,7)*t*t))*np.exp(-t*70)*rg.uniform(.15,.6);i=rg.integers(0,len(b)-n);b[i:i+n,rg.integers(0,2)]+=x
    return b*np.clip(np.arange(len(b))/SR/.2,0,1)[:,None]*np.clip((len(b)-np.arange(len(b)))/SR/.3,0,1)[:,None]
def flap(d):
    o=np.zeros(int(d*SR));p=.02
    while p<d-.2:
        n=int(rg.uniform(.07,.16)*SR);t=np.arange(n)/n;x=lp(rg.normal(size=n),rg.uniform(380,900))*np.sin(np.pi*t**.6)**2;i=int(p*SR);n=min(n,len(o)-i);o[i:i+n]+=x[:n]*rg.uniform(.5,1.2);p+=rg.uniform(.13,.30)
    return fadeio(o*3,.1,.2)
def ticks(d,rate,lo=1800,hi=5200,dec=420):
    o=np.zeros((int(d*SR),2))
    for _ in range(int(d*rate)):
        n=int(.02*SR);t=np.arange(n)/SR;x=np.sin(2*np.pi*rg.uniform(lo,hi)*t+rg.uniform(0,6))*np.exp(-t*dec)*rg.uniform(.1,1)**2;i=rg.integers(0,len(o)-n);p=rg.uniform(.2,.8);o[i:i+n]+=np.stack([x*(1-p),x*p],1)
    return o*np.clip(np.arange(len(o))/SR/.15,0,1)[:,None]*np.clip((len(o)-np.arange(len(o)))/SR/.25,0,1)[:,None]
def drum(d):
    t=np.arange(int(d*SR))/SR;x=lp(pink(d),190)*1.1+.22*np.sin(2*np.pi*58*t)*(1+.4*np.sin(2*np.pi*1.05*t))+.15*bp(pink(d),700,2200)*(.4+.6*np.clip(np.sin(2*np.pi*1.05*t),0,1));return fadeio(x*.5,.4,.4)
def whoosh(d=.7,lo=250,hi=2600):
    n=int(d*SR);x=rg.normal(size=n);t=np.arange(n)/n;o=np.zeros(n);k=16
    for i in range(k):
        c=lo*(hi/lo)**(i/(k-1));o+=bp(x,c*.8,c*1.25,1)*np.exp(-((t-(.25+.5*i/k))/.16)**2)
    return o*np.sin(np.pi*t)**1.5*.8
def hit():
    t=np.arange(int(1.6*SR))/SR;f=36+70*np.exp(-t*16);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*3.2)*1.0+lp(rg.normal(size=len(t)),260)*np.exp(-t*22)*1.2
def crack():
    n=int(.35*SR);t=np.arange(n)/SR;x=hp(rg.normal(size=n),900)*np.exp(-t*85)*.9+bp(rg.normal(size=n),1500,4500)*np.exp(-t*24)*.25
    for q in(.012,.031,.058,.09):i=int(q*SR);m=n-i;x[i:]+=hp(rg.normal(size=m),1800)*np.exp(-t[:m]*160)*rg.uniform(.3,.7)
    return x
def pop(f=500):n=int(.12*SR);t=np.arange(n)/SR;return np.sin(2*np.pi*(f*t+1800*t*t))*np.exp(-t*45)
for a,b in((0,8.9),(16.8,19.0),(24.7,30.4),(33.3,39.8),(46.1,58.0)):add(wind(b-a+.4,a),a-.1,.55)
for i,t in enumerate((.25,3.4,6.7,8.0,17.2,18.1,25.3,29.0,33.7,34.9,37.9,39.0,47.0,48.4,49.9,51.2,53.0,55.0)):add(bird(i+3),t,.16+.05*(i%3),(-.6,.5,.1,-.2,.7)[i%5])
add(hit(),1.72,1.5);add(whoosh(1.4,120,900),2.2,.35)
for a,b in((6.6,8.9),(17.0,18.9),(33.5,35.6),(37.5,39.7),(46.4,49.3),(49.5,55.8)):add(flap(b-a),a,.35,.15)
add(pop(420),9.8,.35);add(whoosh(.9),9.72,.55);add(pop(560),10.75,.28,.3)
add(bp(pink(2.),200,900)*np.sin(np.pi*np.linspace(0,1,2*SR))**2*.12,13.0)
add(drum(1.7),18.8,.45);add(ticks(1.6,120,1400,3600),18.85,.55)
add(water(5.1),20.15,.62);add(water(1.4),35.5,.65)
add(ticks(5.6,38,1500,3800),24.9,.40);add(ticks(1.2,90,1600,4200),36.4,.5)
add(drum(6.9),39.5,.80);add(ticks(4.4,170,1500,4300,380),41.6,.75);add(crack(),45.10,1.5);add(crack(),45.32,.6,.3);add(ticks(1.1,60),45.15,.5)
add(ticks(1.0,140,1200,3000),46.5,.35)
for t in(6.45,8.95,17.,18.95,24.85,27.,30.35,33.4,37.45,39.75,46.25,49.35,55.95):add(whoosh(.65),t-.33,.32)
for i,t in enumerate((56.1,56.55,57.0)):add(pop(430+90*i),t,.30)
sfx=sfx[:N]*env([(0,1),(57.7,1),(58.6,0)])[:,None]
# ---------------- música
SRC=f'{R}/mus/'+[f for f in os.listdir(f'{R}/mus') if f.lower().replace('_',' ').startswith('del rio bravo')][0]
def load(p):
    q=subprocess.run(['ffmpeg','-v','error','-i',p,'-ar',str(SR),'-ac','2','-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(q,np.float32).reshape(-1,2).astype(float)
mu=load(SRC);mono=mu.mean(1);tb,bt=librosa.beat.beat_track(y=mono.astype(np.float32),sr=SR,hop_length=256,units='time',start_bpm=120,tightness=400);tb=float(np.atleast_1d(tb)[0])
k=np.arange(len(bt));P_,off=np.polyfit(k,bt,1);print('tempo',60/P_,'desfase',off%P_,'residuo max',abs(bt-(P_*k+off)).max(),'dur',len(mu)/SR)
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='info':
    r=librosa.feature.rms(y=mono,frame_length=SR,hop_length=SR)[0];print('rms/s',' '.join(f'{20*np.log10(x+1e-6):.0f}' for x in r));c=librosa.feature.chroma_cqt(y=librosa.resample(mono.astype(np.float32),orig_sr=SR,target_sr=22050),sr=22050).mean(1);print('chroma',dict(zip('C C# D D# E F F# G G# A A# B'.split(),c.round(2))))
    o=librosa.onset.onset_strength(y=mono.astype(np.float32),sr=SR,hop_length=256);b_=((bt*SR/256).astype(int)).clip(0,len(o)-1);print('fuerza por tiempo del compás',[round(float(o[b_[i::4]].mean()),2) for i in range(4)]);print('graves por tiempo',[round(float(np.mean([lp(mono[int(x*SR):int((x+.12)*SR)],150).std() for x in bt[i::4][:60]])),4) for i in range(4)],'primer beat',bt[:4]);sys.exit()
CFG=json.load(open(f'{R}/mus/cfg.json'));beat=P_   # inicio en la pista (golpe fuerte) y momento de entrada
ENT=6.30;s0=CFG['start'];a=int((s0-.0)*SR);m=mu[a:a+N-int(ENT*SR)+0];music=np.zeros((N,2));i=int(ENT*SR);music[i:i+len(m)]=m[:N-i]
g=env([(ENT-.01,0),(ENT,1),(50.2,1),(50.6,DB(2.0)),(55.8,DB(2.0)),(57.2,1),(58.55,0)]);lv=M.integrated_loudness(music[i:int(57*SR)]);music*=g[:,None]
# percusión latina con soundfont (FluidR3, MIT) sobre la misma rejilla
def midi(ev,path):
    """ev: (t seg, canal, programa, nota, vel, dur) → MIDI tipo 0 a 1000 ticks/s"""
    q=[]
    for ch,pr in {(e[1],e[2]) for e in ev if e[1]!=9}:q.append((0,bytes([0xC0|ch,pr])))
    for t,ch,pr,n,ve,d in ev:q+=[(int(t*1000),bytes([0x90|ch,n,ve])),(int((t+d)*1000),bytes([0x80|ch,n,0]))]
    q.sort(key=lambda e:(e[0],e[1][0]&0xF0));b=b'\x00\xff\x51\x03'+(500000).to_bytes(3,'big');p=0
    def vl(x):
        o=[x&127];x>>=7
        while x:o.append((x&127)|128);x>>=7
        return bytes(o[::-1])
    for t,e in q:b+=vl(t-p)+e;p=t
    b+=b'\x00\xff\x2f\x00';open(path,'wb').write(b'MThd'+(6).to_bytes(4,'big')+(0).to_bytes(2,'big')+(1).to_bytes(2,'big')+(500).to_bytes(2,'big')+b'MTrk'+len(b).to_bytes(4,'big')+b)
def synth(ev):
    midi(ev,'/tmp/_p.mid');subprocess.run(['fluidsynth','-ni','-g','0.8','-r',str(SR),'-F','/tmp/_p.wav','/usr/share/sounds/sf2/FluidR3_GM.sf2','/tmp/_p.mid'],capture_output=True,check=True);x,_=sf.read('/tmp/_p.wav');x=np.pad(x,((0,max(0,N-len(x))),(0,0)))[:N];return x
B0=lambda n:ENT+n*beat
n0=-int(ENT/beat);ev=[]
for n in range(n0*2,0):   # intro: maracas suaves, congas y bongó con intriga
    t=B0(n/2)
    if 1.45<t<2.3:continue
    p=n%8;ev.append((max(0,t),9,0,70,34+12*(n%2==0),.1))
    if p in(0,3,6):ev.append((max(0,t),9,0,64,58 if p==0 else 46,.2))
    if p in(4,7):ev.append((max(0,t),9,0,63,44,.2))
    if t>4.2 and p in(2,5):ev.append((t,9,0,61,40,.2))
intro=synth(ev);x=[]
def grid(a,b):
    n=int(np.ceil((a-ENT)/beat*4-1e-6))
    while B0(n/4)<b:yield n,B0(n/4);n+=1
for n,t in grid(17.0,24.6):   # Colombia: tambor alegre y maracón de cumbia
    p=n%8
    if p%4==0:x.append((t,9,0,64,70,.2))
    if p in(2,3,6):x.append((t,9,0,63,62 if p!=3 else 42,.15))
    if p%4 in(2,3):x.append((t,9,0,70,60,.1))
for n,t in grid(24.9,33.2):   # Brasil: pandeiro de samba
    p=n%4;x.append((t,9,0,54,[66,34,42,58][p],.1))
    if n%16 in(0,3,6,10,12):x.append((t,9,0,76,34,.1))
for n,t in grid(50.4,55.7):   # pregunta final: más energía
    if n%4==2:x.append((t,9,0,39,58,.1))
    x.append((t,9,0,70,64 if n%2==0 else 44,.1))
    if n%16 in(0,3,6,8,11,14):x.append((t,9,0,63,64,.15))
ext=synth(x)
if CFG.get('marimba',1):        # Honduras: marimba con las notas del acorde detectado en cada compás de la pista
    CH_={}
    for r_,nm in enumerate('C C# D D# E F F# G G# A A# B'.split()):
        for q_,iv in(('',(0,4,7)),('m',(0,3,7))):w_=np.zeros(12);w_[[(r_+z) % 12 for z in iv]]=(1,.8,.8);CH_[nm+q_]=(w_/np.linalg.norm(w_),[60+(r_+z)%12 for z in iv])
    CFG['marimba']={};nb=[]
    for b_ in range(int((33.5-ENT)/(4*beat))-1,int((39.6-ENT)/(4*beat))+2):
        a_=int(B0(b_*4)*SR);y_=librosa.resample(music[a_:a_+int(4*beat*SR)].mean(1).astype(np.float32),orig_sr=SR,target_sr=22050);c_=librosa.feature.chroma_cqt(y=y_,sr=22050).mean(1);c_/=np.linalg.norm(c_);z=max(CH_,key=lambda k:CH_[k][0]@c_);CFG['marimba'][b_]=sorted(CH_[z][1]);nb.append(f'{z}:{CH_[z][0]@c_:.2f}')
    print('acordes Honduras',nb)
    mar=[]
    for n,t in grid(33.5,39.5):
        c=CFG['marimba'][n//16];q=[0,None,1,2,None,1,2,None][n%8]
        if q is not None:mar.append((t,0,12,c[q],62,.2))
    ext=ext+synth(mar)*.8
music*=DB(-23-lv)
def lvl(x,a,b,target):
    q=x[int(a*SR):int(b*SR)];return x*DB(target-M.integrated_loudness(q))
intro=lvl(intro,0,ENT,-25);intro*=env([(ENT+.3,1),(ENT+.8,0)])[:,None];ext=lvl(ext,17,33,-31);music=music+intro+ext
# ---------------- ducking lateral con la voz
e=np.sqrt(lp(v*v,12,1).clip(0));e/=np.percentile(e,95);k=np.clip((e-.04)/.22,0,1);r=np.empty_like(k);y=0.;A,Rl=np.exp(-1/(.03*SR)),np.exp(-1/(.38*SR))
from numba import njit
@njit
def foll(k,A,Rl):
    y=0.;o=np.empty_like(k)
    for i in range(len(k)):c=A if k[i]>y else Rl;y=c*y+(1-c)*k[i];o[i]=y
    return o
d=foll(np.roll(k,-int(.03*SR)),A,Rl);sfx*=DB(-26-M.integrated_loudness(sfx));bal=-23-M.integrated_loudness(music);music*=DB(bal)
print('ANTES del ducking: voz %.1f música %.1f efectos %.1f LUFS'%(M.integrated_loudness(voz),M.integrated_loudness(music),M.integrated_loudness(sfx)))
music*=DB(-4.5*d)[:,None];sfx*=DB(-2.0*d)[:,None]
print('CON ducking: música %.1f efectos %.1f'%(M.integrated_loudness(music),M.integrated_loudness(sfx)))
def pk(x):return 20*np.log10(abs(x).max())
mix=voz+music+sfx;print('mezcla %.1f LUFS, pico %.2f dBFS'%(M.integrated_loudness(mix),pk(mix)))
c=load(f'{R}/in/cierre.mp4');print('cierre %.2fs %.1f LUFS pico %.1f'%(len(c)/SR,M.integrated_loudness(c),pk(c)))
np.savez(f'{R}/mixparts.npz',voz=voz.astype(np.float32),music=music.astype(np.float32),sfx=sfx.astype(np.float32),cierre=c.astype(np.float32))
# ---------------- salida: A = solo ganancia constante; B = a -14 LUFS con limitador de picos
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d,uniform_filter1d
tp=lambda x:20*np.log10(abs(resample_poly(x,4,1,axis=0)).max());NM=int(1407/24*SR);NC=96*SR//24
def out(x,name):
    x=x[:NM].copy();l=M.integrated_loudness(x);q=np.pad(c,((0,max(0,NC-len(c))),(0,0)))[:NC];gc=min(l-M.integrated_loudness(q),-1.2-tp(q));q=q*DB(gc);w=np.concatenate([x,q]);sf.write(f'{R}/{name}.wav',w,SR,subtype='FLOAT');print(name,'video %.2f LUFS, cierre %+.1f dB, total %.2f LUFS, pico real %.2f dBTP, dur %.3f'%(l,gc,M.integrated_loudness(w),tp(w),len(w)/SR))
gA=-1.2-tp(mix);print('A: ganancia global %.2f dB → voz %.2f LUFS'%(gA,M.integrated_loudness(voz)+gA));out(mix*DB(gA),'mixA')
u=abs(resample_poly(mix,4,1,axis=0)).max(1).reshape(-1,4).max(1);g=np.minimum(1,DB(-1.4)/np.maximum(u,1e-9));n=int(.005*SR);g=uniform_filter1d(minimum_filter1d(g,2*n+1),n);out(mix*g[:,None],'mixB');print('B: reducción máxima %.1f dB, activo %.1f%%'%(20*np.log10(g.min()),100*(g<.99).mean()))
