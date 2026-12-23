import subprocess,numpy as np,mido,wave,json
from scipy import signal
import pyloudnorm as pyln
SR=48000; D=59.42; N=int(D*SR); rng=np.random.default_rng(4); Tm=lambda n:np.arange(n)/SR
def load(f,ss=0,ch=2): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(ss),'-i',f,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,ch).astype(float)
def bp(x,a,b,o=2): return signal.sosfilt(signal.butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2): return signal.sosfilt(signal.butter(o,a,'low',fs=SR,output='sos'),x)
def win(t0,t1,fi=.3,fo=.4):
    t=Tm(N); return np.clip((t-t0)/fi,0,1)*np.clip((t1-t)/fo,0,1)
nz=lambda n=N: rng.normal(size=n)
# ---- música: base + toques con muestras reales (FluidR3) ----
G0=8.74; B=.5
def midi(ev,out):
    """ev: (t,canal,nota,vel,dur)"""
    m=mido.MidiFile(ticks_per_beat=480); tr=mido.MidiTrack(); m.tracks.append(tr); L=[]
    for c,p in {0:12,1:46,2:24}.items(): tr.append(mido.Message('program_change',channel=c,program=p,time=0))
    for t,c,n,v,d in ev: t=max(t,0); L+=[(t,1,mido.Message('note_on',channel=c,note=n,velocity=int(np.clip(v,1,127)))),(t+d,0,mido.Message('note_off',channel=c,note=n,velocity=0))]
    L.sort(key=lambda e:(e[0],e[1])); last=0
    for t,_,ms in L: k=round(t*960); ms.time=k-last; last=k; tr.append(ms)
    m.save('audio/t.mid'); subprocess.run(['fluidsynth','-ni','-q','-g','.7','-r',str(SR),'-R','1','-C','0','-F',out,'/usr/share/sounds/sf2/FluidR3_GM.sf2','audio/t.mid'],check=True,stdout=subprocess.DEVNULL)
    a=load(out); r=np.zeros((N,2)); k=min(N,len(a)); r[:k]=a[:k]; return r
h=lambda v,s=7: v+rng.normal()*s; j=lambda:rng.normal()*.004
base=load('audio/Notanico Merengue.mp3',24.02)[:N]
# notas reales de cada compás de la base (croma) para que los toques estén en tono
f,tt,Z=signal.stft(base.mean(1),SR,nperseg=16384,noverlap=14336); m=(f>110)&(f<1800); pc=(np.round(12*np.log2(f[m]/440))+9).astype(int)%12; A=np.abs(Z[m]); C=np.zeros((12,A.shape[1])); np.add.at(C,pc,A)
scale={11,2,4,6,9}
def tones(t):
    k=int((t-G0)//2); s=C[:,(tt>=k*2)&(tt<k*2+2)].sum(1).copy(); s[[i for i in range(12) if i not in scale]]=0; return sorted(np.argsort(-s)[:3])
ev=[]
# misterio 0-8.74: congas suaves, maracas y marimba grave en la misma tonalidad
for i in range(35):
    t=G0-(35-i)*.25; p=i%8; g=.55+.5*i/35; hit=2.88<t<3.25
    if hit: continue
    if p in(0,3,6): ev.append((t+j(),9,64,h(62*g),.2))
    if p in(2,5,7): ev.append((t+j(),9,63 if p!=5 else 62,h(44*g),.2))
    ev.append((t+j(),9,70,h((46 if p%2==0 else 28)*g),.1))
    if i in(1,9,14,19,25,31): ev.append((t,0,{0:47,1:50,2:52}[i%3],58,1.2)); ev.append((t+.25,0,59,40,1))
for i in range(8): ev.append((G0-(8-i)*.0625,9,63+(i%2),50+i*8,.1))
hook=midi(ev,'audio/hook.wav'); ev=[]
k=0
while (t:=G0+k*.25)<58.6: # pulso orgánico continuo de maracas y güira
    ev.append((t+j(),9,70,h(58 if k%2==0 else 38),.1)); 
    if k%4==2: ev.append((t+j(),9,74,h(50),.2))
    k+=1
org=midi(ev,'audio/org.wav'); ev=[]
k=0
while (t:=G0+k*.125)<35.4: # tambora y güira
    if t>24.6:
        p=k%16
        if p in(0,8): ev.append((t+j(),9,74,h(98),.22))
        if p in(4,6,12,14): ev.append((t+j(),9,73,h(80),.1))
        if p in(0,3,8): ev.append((t+j(),9,64,h(80),.2))
        if p in(6,): ev.append((t+j(),9,62,h(84),.1))
        if p in(12,13,14,15): ev.append((t+j(),9,45 if p%2==0 else 64,h(74+3*(p-12)),.15))
    k+=1
rd=midi(ev,'audio/rd.wav'); ev=[]
k=0
while (t:=G0+k*.25)<46.7:
    T3=tones(t)
    if 35.6<t<40.5: # marimba
        q=[0,2,1,2,0,1,2,1][k%8]; n=60+T3[q]+(12 if k%8 in(3,6) else 0); ev.append((t+j(),0,n,h(88 if k%2==0 else 70),.3)); 
        if k%8==0: ev+= [(t,0,48+T3[0],72,.6)]
        if k%8==6: ev.append((t+.125,0,n-0,60,.2))
    if 40.5<=t: # arpa, cuatro y maracas
        q=k%6; n=[48+T3[0],60+T3[1],60+T3[2],72+T3[0],60+T3[2],60+T3[1]][q]; ev.append((t+j(),1,n,h(92 if q==0 else 74),.8)); ev.append((t+j(),9,70,h(84 if k%2==0 else 60),.1)); ev.append((t+.125+j(),9,70,h(52),.1))
        if k%4 in(0,3): up=k%4==3; [ev.append((t+.012*(i if not up else 3-i),2,x,h(74),.22)) for i,x in enumerate((57+(T3[0]-9)%12,57+(T3[1]-9)%12,57+(T3[2]-9)%12,69+(T3[0]-9)%12))]
    k+=1
tc=midi(ev,'audio/tc.wav')
rms=lambda x:np.sqrt((x**2).mean()+1e-12)
mus=np.zeros((N,2)); i0=int(G0*SR); mus[i0:]=base[:N-i0]; b0=rms(base[:40*SR]); mus/=b0
t=Tm(N); en=np.interp(t,[0,49.6,50.2,56,59.4],[1,1,1.26,1.26,1.1])[:,None]; dip=(1-.30*(win(24.6,35.4)+win(35.6,46.7)).clip(0,1))[:,None]
act=lambda x:rms(x[np.abs(x).max(1)>1e-4])
mus=mus*en*dip+org/act(org)*.16+rd/act(rd)*.62+tc/act(tc)*.62+hook/act(hook)*.62
mus*=win(-1,59.42,.1,1.3)[:,None]
# ---- efectos sintetizados ----
fx=np.zeros((N,2))
def add(x,t0,g=1.,pan=0.):
    i=int(t0*SR); 
    if i<0: x=x[-i:]; i=0
    k=min(len(x),N-i); 
    if k>0: fx[i:i+k,0]+=x[:k]*g*(1-max(pan,0)); fx[i:i+k,1]+=x[:k]*g*(1+min(pan,0))
def bird(f0,n=4,sp=.09):
    o=np.zeros(int(SR*(n*sp+.2)))
    for i in range(n): L=int(SR*sp*.75); u=np.arange(L)/L; fr=f0*(1+.25*np.sin(u*np.pi*(1+i%3))+.05*i); s=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.sin(np.pi*u)**1.5; o[int(i*sp*SR):int(i*sp*SR)+L]+=s
    return o
def jungle(a,b,g):
    w=win(a,b); add(bp(nz(),300,2200)*w,0,.035*g); cr=np.sin(2*np.pi*4300*t)*(.5+.5*np.sin(2*np.pi*17*t))**6*(.6+.4*np.sin(2*np.pi*.7*t)); add(cr*w,0,.012*g)
    q=a+.3
    while q<b-.5: add(bird(rng.uniform(1900,3600),rng.integers(2,6),rng.uniform(.06,.12)),q,.05*g,rng.uniform(-.8,.8)); q+=rng.uniform(.45,1.2)
for a,b,g in((0,2.9,.7),(3.2,8.8,1.3),(11.5,20.4,.7),(24.4,31.8,.9),(31.7,40.5,1.)): jungle(a,b,g)
sea=bp(nz(),150,1400)*(.5+.5*np.sin(2*np.pi*.33*t-1))**2+.4*bp(nz(),1500,6000)*(.5+.5*np.sin(2*np.pi*.33*t-1.7))**4; add(sea*win(40.2,45.6,.5,1.8),0,.20)
def cloth(a,b,g): x=bp(nz(),180,1500)*(.35+.65*np.abs(np.sin(2*np.pi*2.6*t+1.5*np.sin(2*np.pi*.9*t)))**3); add(x*win(a,b,.25,.4),0,.13*g)
for a,b,g in((5.1,6.8,1.3),(8.7,11.6,1.4),(24.6,26.9,.6),(33.8,35.5,.7),(35.6,37.4,.7),(44.4,46.8,.6),(47.8,49.6,.5),(49.7,56.9,.7)): cloth(a,b,g)
def whoosh(t0,d=.6,g=.3): n=int(d*SR); u=np.arange(n)/n; x=nz(n); y=bp(x,250,900)*(1-u)+bp(x,900,3800)*u; add(y*np.sin(np.pi*u)**2,t0-d/2,g)
for q in(3.32,8.72,11.5,17.45,20.4,22.6,23.6,24.5,26.88,31.75,35.5,37.4,40.4,46.8,49.7,57.0): whoosh(q,.55,.22)
n=int(1.4*SR); u=Tm(n); add((np.sin(2*np.pi*(46*u+22*(1-np.exp(-u*14))/14*4))*np.exp(-u*3.6)+.25*lp(nz(n),500)*np.exp(-u*24)),2.93,1.25) # golpe grave
def click(f,d=.02,g=1): n=int(SR*d*6); u=Tm(n); return g*(np.sin(2*np.pi*f*u)+.5*nz(n)*np.exp(-u*300))*np.exp(-u/d)
def crack(t0,g=.5):
    for i in range(26): add(bp(nz(1200),700,5200)*np.exp(-Tm(1200)*260),t0+rng.random()**1.6*.5,g*rng.uniform(.3,1),rng.uniform(-.5,.5))
    n=int(.3*SR); add(np.sin(2*np.pi*95*Tm(n))*np.exp(-Tm(n)*22),t0,g*.9)
crack(12.1,.55); add(np.sin(2*np.pi*70*Tm(9600))*np.exp(-Tm(9600)*20),12.1,.3)
for i,q in enumerate((12.5,12.9,13.3,13.7)): add(click(520+i*90,.03),q,.10)
def seeds(a,b,n,f=(500,1500),g=.16):
    for q in np.sort(rng.uniform(a,b,n)): add(click(rng.uniform(*f),.008),q,g*rng.uniform(.3,1),rng.uniform(-.7,.7))
seeds(17.6,20.2,46,(260,700),.22); seeds(28.8,29.7,60); seeds(27.3,28.5,90,(600,1700),.09); seeds(22.8,23.5,40,(700,1700),.09); seeds(23.5,24.6,120,(500,1900),.10); seeds(45,46.7,30,(700,1700),.06)
def wood(q,f=210,g=.35): n=int(.25*SR); u=Tm(n); add((np.sin(2*np.pi*f*u)+.6*np.sin(2*np.pi*f*2.7*u))*np.exp(-u*34)+.2*nz(n)*np.exp(-u*120),q,g)
wood(20.5); wood(20.72,180); wood(29.95,230,.25); wood(30.15,200,.25)
add((lp(nz(),160)*1.6+.3*np.sin(2*np.pi*58*t))*(.7+.3*np.sin(2*np.pi*2.2*t))*win(23.35,24.7,.3,.3),0,.30)
for q in rng.uniform(23.4,24.6,40): add(bp(nz(500),1500,7000)*np.exp(-Tm(500)*700),q,.25*rng.random())
add(lp(bp(nz(),120,900),700)*(.6+.4*np.sin(2*np.pi*3.1*t+np.sin(t*9)))*win(46.7,49.9,.2,.5),0,.30)
for q in np.arange(46.9,49.6,.17): n=int(.12*SR); u=Tm(n); f0=rng.uniform(130,240); add(np.sin(2*np.pi*(f0*u+f0*3.2*u*u))*np.sin(np.pi*u/.12)**2,q+rng.random()*.08,.17*rng.uniform(.4,1),rng.uniform(-.6,.6))
for i,q in enumerate(np.linspace(6.35,7.35,22)): add(click(900+i*28,.006),q,.10)
n=int(.9*SR); u=Tm(n); add(sum(np.sin(2*np.pi*f*u)*np.exp(-u*k) for f,k in((987.8,5),(1975.5,8),(2960,12))),7.42,.09)
for q in(52.8,53.72,54.68): add(click(659,.05),q,.12)
for i,q in enumerate((57.6,57.95,58.1,58.4)): add(click(420+i*70,.03),q,.14); 
wood(58.42,150,.35); fx*=win(-1,59.42,.1,.7)[:,None]
# ---- mezcla ----
M=pyln.Meter(SR); vo=load('audio/voz.mp3',0,1)[:,0]; v=np.zeros(N); k=min(N,len(vo)); v[:k]=vo[:k]
def tpk(x): return 20*np.log10(np.abs(signal.resample_poly(x,4,1,axis=0)).max())
lv=M.integrated_loudness(v); gv=-14-lv; print('voz LUFS',round(lv,2),'ganancia',round(gv,2),'pico tras ganancia',round(tpk(v*10**(gv/20)),2))
V=np.stack([v,v],1)*10**(gv/20)  
lV=M.integrated_loudness(V); V*=10**((-14-lV)/20)  # misma señal en ambos canales: solo volumen
mus*=10**((-23-M.integrated_loudness(mus))/20); fx*=10**((-26-M.integrated_loudness(fx))/20); fx=np.tanh(fx/.35)*.35
e=np.abs(V[:,0]); e=signal.sosfiltfilt(signal.butter(1,5,'low',fs=SR,output='sos'),e); d=np.clip(e/np.percentile(e,70),0,1); duck=10**(-(d*4.5)/20)
mus*=duck[:,None]; fx*=(10**(-(d*2)/20))[:,None]; mix=V+mus+fx
down=-1.0-tpk(mix)
if down<0: V,mus,fx,mix=[q*10**(down/20) for q in(V,mus,fx,mix)]
print('bajada global dB',round(down,2)); print('LUFS voz/mus/fx/mezcla',[round(M.integrated_loudness(q),2) for q in(V,mus,fx,mix)],'pico voz',round(tpk(V),2),'pico mezcla',round(tpk(mix),2))
def sv(n,x): w=wave.open(n,'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); q=(np.clip(x,-1,1)*8388607).astype('<i4'); w.writeframes(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes()); w.close()
np.save('audio/st.npy',np.stack([V,mus,fx]).astype(np.float32)); sv('audio/mix.wav',mix)
