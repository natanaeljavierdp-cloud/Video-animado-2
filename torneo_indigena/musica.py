"""Musica original a 120 ppm: base epica de tambores grandes y un toque propio de cada pueblo. Banco de instrumentos libre + sintesis propia"""
import numpy as np, struct, subprocess, soundfile as sf, os
from scipy.signal import fftconvolve, butter, sosfilt
from math import *
from guion import *
D='/tmp/w/aud/'; os.makedirs(D,exist_ok=True); SR=48000; SF2='/usr/share/sounds/sf2/FluidR3_GM.sf2'; DUR=71
class Mid:
    CH=[0,1,2,3,4,5,6,7,8,10,11,12,13,14,15]
    def __init__(s): s.e={0:[]}; s.pr={}; s.nc=0
    def ch(s,prog,vol=100,pan=64,drum=False,kit=0,rev=50):
        k=('d',kit) if drum else (prog,pan)
        if k in s.pr: return s.pr[k]
        if drum: g,c=0,9
        else: g,c=s.nc//15,s.CH[s.nc%15]; s.nc+=1
        s.pr[k]=(g,c); s.e.setdefault(g,[]); s.e[g]+=[(0,0,bytes([0xC0|c,kit if drum else prog])),(0,1,bytes([0xB0|c,7,vol])),(0,1,bytes([0xB0|c,10,pan])),(0,1,bytes([0xB0|c,91,rev]))]; return s.pr[k]
    def n(s,k,t,p,d,v):
        g,c=k; t=max(t,0); v=int(max(1,min(127,v))); s.e[g].append((int(t*960),3,bytes([0x90|c,int(p),v]))); s.e[g].append((int((t+d)*960),2,bytes([0x80|c,int(p),0])))
    def render(s,name,gain=.6):
        def vl(n):
            o=[n&127]; n>>=7
            while n: o.append((n&127)|128); n>>=7
            return bytes(o[::-1])
        N=int(DUR*SR); out=np.zeros((N,2))
        for g,ev in s.e.items():
            b=b'\x00\xff\x51\x03'+(500000).to_bytes(3,'big'); l=0
            for t,_,m in sorted(ev,key=lambda x:(x[0],x[1])): b+=vl(t-l)+m; l=t
            b+=b'\x00\xff\x2f\x00'; f=f'{D}{name}{g}'; open(f+'.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(b))+b)
            subprocess.run(['fluidsynth','-ni','-g',str(gain),'-r',str(SR),'-o','synth.reverb.room-size=.75','-o','synth.reverb.level=.7','-F',f+'.wav',SF2,f+'.mid'],check=True,capture_output=True); a,_=sf.read(f+'.wav'); m=min(N,len(a)); out[:m]+=a[:m]
        return out
q=lambda t,g=.25: round(t/g)*g
B=Mid(); dr=B.ch(0,120,drum=True,kit=48,rev=80); tk=B.ch(116,122,64,rev=90); st=B.ch(48,102,50,rev=80); cb=B.ch(43,110,70,rev=60); br=B.ch(61,104,80,rev=80); hn=B.ch(60,112,44,rev=90); ch=B.ch(52,110,64,rev=110); tm=B.ch(47,118,60,rev=80); sp=B.ch(45,96,36,rev=60); tre=B.ch(44,96,84,rev=80)
CHD=dict(Dm=(50,57,62,65),Bb=(46,53,58,62),F=(41,53,57,60),C=(48,55,60,64),Gm=(43,55,58,62),A=(45,52,57,61),D=(50,57,62,66))
def golpe(t,v=120): B.n(dr,t,36,.8,v); B.n(tk,t,38,1.,v); B.n(tk,t,33,1.,v); B.n(dr,t,49,2.,v-22); B.n(tm,t,38,1.,v)
def tutti(t,c,d,v=108,coro=True):
    N_=CHD[c]
    for p in N_: B.n(br,t,p,d*.95,v-6); B.n(st,t,p+12,d,v-14); B.n(tre,t,p+24,d,v-36)
    for p in N_[1:]: B.n(ch,t,p+12 if p<60 else p,d,v if coro else v-26)
    B.n(cb,t,N_[0]-12 if N_[0]>38 else N_[0],d,v-6)
def pulso(a,b,v=1.,cu=1):
    for t in np.arange(q(a),b-.01,.25):
        k=int(round(t/.25))%8; w=[118,0,60,76,104,0,74,64][k]*v
        if w: B.n(tk,t,36 if k in(0,4) else 43,.4,w)
        if k==0: B.n(tm,t,38,.4,96*v)
        if k in(3,6): B.n(dr,t,41,.3,70*v)
        if cu: o=[38,50,45,50,38,50,45,48][k]; B.n(cb,t,o if o<50 else 38,.18,66*v); B.n(sp,t,o+12,.18,50*v)
# 1. duelo: pedal grave, latido y tension
for p in (26,38): B.n(cb,0,p,7.7,58)
for t,p in ((0,57),(1.86,62),(3.,65),(5.5,68)): B.n(ch,t,p,7.7-t,40+t*6); B.n(tre,t,p+12,7.7-t,34+t*6)
for i,t in enumerate(np.arange(0,5.4,1.)): B.n(tm,t,38,.6,60+6*i); B.n(tm,t+.5,38,.4,36+6*i)
for i,t in enumerate(np.arange(5.5,7.7,.25)): B.n(tk,t,43,.3,52+7*i); B.n(cb,t,38,.2,56+6*i)
for i,t in enumerate(np.arange(6.75,7.75,.125)): B.n(tm,t,38,.12,54+7*i)
# 2. cristal y vuelo sobre America
golpe(7.75,124); MEL=((0,62,.75),(.75,65,.25),(1,69,1.),(2,67,.5),(2.5,65,.5),(3,72,.75),(3.75,70,.25))
for i,(c,t,d) in enumerate((('Dm',8.,1.),('Bb',9.,1.))): tutti(t,c,d,98)
for t,p,d in MEL[:4]: B.n(hn,8+t*.95,p,d,112)
for i,t in enumerate(np.arange(10.,11.,.125)): B.n(dr,t,38,.1,34+9*i); B.n(tm,t,38,.1,40+9*i)
golpe(11.,127)
for i,(c,d) in enumerate((('Dm',1.),('Bb',1.),('F',1.))): tutti(11+i,c,d,120)
tutti(14.,'C',1.,116); golpe(14.,118); golpe(15.25,124); tutti(15.25,'Bb',1.2,120)
for t,p,d in MEL: B.n(hn,11+t,p,d,124)
pulso(11,16.4,1.); B.n(cb,16.5,38,1.4,60); 
for i,t in enumerate(np.arange(16.75,18.,.125)): B.n(tm,t,38,.12,34+7*i)
# 3. los ocho: golpe en cada nombre y pulso comun
pulso(18.,T_FILA,.74); GN={}
for i,c in enumerate(ORD):
    t=q(TH[c],.0625); GN[c]=t; golpe(t,114+i); k=['Dm','F','Gm','Dm','C','Dm','Bb','Dm'][i]
    for p in CHD[k][:3]: B.n(br,t,p,.7,92+2*i); B.n(ch,t,p+12,1.1,74+2*i)
    for j in range(4): B.n(dr,t-.25+j*.0625,38,.05,34+12*j)
    e=FIN[c]-t
    for p in CHD[k][:3]: B.n(st,t,p+12,e,44)
# 4. la fila y los ejercitos
golpe(45.5,120); pulso(45.5,53.5,.62)
for i,c in enumerate(('Dm','Bb','F','C')):
    for p in CHD[c]: B.n(st,45.5+i*2,p+12,2.,56+4*i); B.n(ch,45.5+i*2,p+12 if p<55 else p,2.,38+5*i)
for i,t in enumerate(np.arange(52.75,53.5,.0625)): B.n(dr,t,38,.06,34+6*i)
golpe(53.5,124); pulso(53.5,57.5,1.)
for i,(c,d) in enumerate((('Dm',1.),('F',1.),('Bb',1.),('C',1.))): tutti(53.5+i,c,d,96+4*i)
for t,p,d in MEL: B.n(hn,53.5+t,p,d,108)
# 5. cuadro: cuatro golpes para los cuatro lugares
golpe(57.625,112); pulso(57.75,60.6,.8)
for i in range(4): B.n(tk,58.62+i*.17,38,.6,112); B.n(tm,58.62+i*.17,38+[0,3,7,12][i],.5,108); B.n(hn,58.62+i*.17,[62,65,69,74][i],2.-i*.17,96)
for p in CHD['Bb']: B.n(st,59.25,p+12,1.2,78); B.n(ch,59.25,p+12,1.2,64)
# 6. pregunta final: un solo tambor lento
for t in (61.0,62.25,63.5,64.75,66.0): B.n(tk,t,33,1.2,122); B.n(tk,t,38,1.2,102); B.n(tm,t,26,1.2,96)
golpe(66.9,120); 
for p in CHD['D']: B.n(st,66.9,p+12,1.7,84); B.n(br,66.9,p,1.5,88); B.n(ch,66.9,p+12,1.7,80)
# ---------------- toques de cada tierra (sintesis propia: caracola, flautas, maracas, madera, kultrun)
N=int(DUR*SR); K=np.zeros((N,2)); rg=np.random.RandomState(8)
def put(a,t,g=1.,pan=0.):
    i=int(t*SR); m=min(len(a),N-i); K[i:i+m]+=a[:m,None]*g*np.array([1-max(pan,0),1+min(pan,0)])
hz=lambda p:440*2**((p-69)/12)
def tono(p,d,arm,at=.03,vib=.006,fv=5.2,aire=.0,gl=0.,rel=.12,dec=0):
    n=int((d+rel)*SR); t=np.arange(n)/SR; f=hz(p)*(1+vib*np.sin(2*pi*fv*t)*np.clip(t/.25-.4,0,1)-gl*np.exp(-t/.05)); ph=2*pi*np.cumsum(f)/SR; a=sum(k*np.sin(ph*(i+1)+i) for i,k in enumerate(arm)); e=np.clip(t/at,0,1)*np.clip((d+rel-t)/rel,0,1)*(np.exp(-t*dec) if dec else 1)
    if aire: b=sosfilt(butter(2,[hz(p)*.9,min(hz(p)*3.2,20000)],'band',fs=SR,output='sos'),rg.normal(size=n)); a=a+b/b.std()*aire*(1+1.5*np.exp(-t/.04))
    return a*e
caracola=lambda p,d:tono(p,d,(1,.75,.5,.32,.2,.13,.08),.09,.004,4.6,.05,.10,.22)*.45
quena=lambda p,d:tono(p,d,(1,.28,.16,.05),.035,.011,5.4,.13,.02,.08)*.6
ocarina=lambda p,d:tono(p,d,(1,.06,.05),.03,.007,5.,.06,.02,.08)*.75
def zampona(p,d): return tono(p,d,(1,.05,.30,.02,.10),.02,.004,5.,.24,.01,.09)*.62
def maraca(v=1.,d=.07): n=int(d*SR); t=np.arange(n)/SR; return sosfilt(butter(2,[3800,11000],'band',fs=SR,output='sos'),rg.normal(size=n))*np.exp(-t*48)*np.clip(t/.008,0,1)*v*1.6
def madera(p,v=1.): n=int(.32*SR); t=np.arange(n)/SR; f=hz(p); return (np.sin(2*pi*f*t)*np.exp(-t*13)+.5*np.sin(2*pi*f*2.71*t)*np.exp(-t*28)+.25*np.sin(2*pi*f*5.1*t)*np.exp(-t*60))*v
def parche(f=95,v=1.,d=.5): n=int(d*SR); t=np.arange(n)/SR; ph=2*pi*np.cumsum(f*(1+.55*np.exp(-t*34)))/SR; b=sosfilt(butter(2,[500,3000],'band',fs=SR,output='sos'),rg.normal(size=n)); return (np.sin(ph)*np.exp(-t*8.5)+b*np.exp(-t*70)*.8)*v
def cascabel(v=1.): n=int(.16*SR); t=np.arange(n)/SR; return sum(np.sin(2*pi*f*t+i)*np.exp(-t*(24+i*4)) for i,f in enumerate((3900,4700,5650,6900)))*v*.28
def ritmo(a,b,pat,f,st_=.125):
    for i,t in enumerate(np.arange(q(a,.125),b-.03,st_)):
        k=pat[i%len(pat)]
        if k!='.': put(f(int(k)/9),t,1.,(-.25 if i%2 else .25))
def melo(a,b,ins,s,g=1.,pan=0.,st_=.125,h=()):
    t=q(a,.125)
    for x in s.split():
        p,d=x.split(':'); d=float(d)*st_
        if t>=b-.05: break
        if p!='r': [put(ins(int(p)+j,min(d*.94,b-t)),t,g*(.55 if j else 1),pan) for j in (0,)+tuple(h)]
        t+=d
A=lambda c:(GN[c]+.12,FIN[c]-.05)
a,b=A('taino'); ritmo(T0['taino']+.3,b,'9.669.6.9.669.66',maraca); ritmo(T0['taino']+.3,b,'9..6..8...9.6...',lambda v:madera(50,v)*.8); ritmo(T0['taino']+.3,b,'...7..6....7..7.',lambda v:madera(57,v)*.7); put(caracola(50,1.3),T0['taino']+.02,.9); put(caracola(57,1.2),GN['taino']+.02,.6); melo(a+.5,b,ocarina,'74:3 77:1 79:4 77:2 74:2 72:2 74:6 r:2 77:2 74:2 72:4',.6,.2)
a,b=A('azteca'); ritmo(T0['azteca']+.3,b,'9..7.98.',lambda v:parche(72,v,.7)); ritmo(T0['azteca']+.3,b,'9.7.8.79',lambda v:madera(55,v)*.75); ritmo(T0['azteca']+.3,b,'.7.7.7.7',lambda v:madera(59,v)*.6); ritmo(T0['azteca']+.3,b,'8.5.8.5.',cascabel); put(caracola(45,1.1),T0['azteca']+.02,.9); put(caracola(52,.8),GN['azteca']+.02,.75)
a,b=A('maya'); ritmo(T0['maya']+.3,b,'9.6.7.9.6.7.',lambda v:madera(48,v)*.8); ritmo(T0['maya']+.3,b,'..7..5',lambda v:madera(55,v)*.7); ritmo(T0['maya']+.3,b,'6.8.',maraca); ritmo(T0['maya']+.3,b,'9.....7.',lambda v:parche(88,v)); melo(a,b,ocarina,'69:3 72:1 74:4 76:2 74:2 72:2 69:4 r:2 74:2 76:2 79:4 76:2 74:4',.75,-.2,h=(-5,)); put(caracola(47,.8),T0['maya']+.02,.6)
a,b=A('inca'); ritmo(T0['inca']+.3,b,'9...7.7.',lambda v:parche(66,v,.8)); ritmo(T0['inca']+.3,b,'7.77',lambda v:cascabel(v)*.7); melo(a,b,zampona,'74:2 77:1 79:1 81:3 79:1 77:2 79:1 77:1 74:4 72:2 74:2 77:2 74:4',.9,.25,h=(-12,)); melo(a+.5,b,quena,'81:3 84:1 86:4 84:2 81:2 79:4 81:4',.45,-.25)
a,b=A('guarani'); ritmo(T0['guarani']+.3,b,'9.779.77',maraca); ritmo(T0['guarani']+.3,b,'9...8...',lambda v:parche(58,v,.45)); ritmo(T0['guarani']+.3,b,'9...7.7.',lambda v:madera(43,v)*.6); melo(a,b,quena,'76:2 74:1 76:1 79:4 76:2 74:2 71:4 74:4',.7,.15)
a,b=A('mapuche'); ritmo(T0['mapuche']+.3,b,'9..79.7.',lambda v:parche(82,v,.6)*1.15); ritmo(T0['mapuche']+.3,b,'8..88.8.',cascabel); melo(GN['mapuche'],b,caracola,'50:6 57:2 50:4 r:2 57:2 50:4',.65,-.15); melo(a+.25,b,ocarina,'81:1 r:1 81:1 r:1 84:2 81:2 r:2 81:1 r:1 84:3',.4,.3)
a,b=A('caribe'); ritmo(T0['caribe']+.3,b,'9.79.79.9.79.799',maraca); ritmo(T0['caribe']+.3,b,'9..8..9.8.9..8..',lambda v:parche(98,v)); ritmo(T0['caribe']+.3,b,'9.....7.',lambda v:madera(45,v)*.8); put(caracola(48,1.0),T0['caribe']+.02,.9); put(caracola(55,1.3),GN['caribe']+.02,.6); melo(a+.4,b,quena,'74:1 77:1 74:2 72:2 69:4 r:2 72:1 74:1 77:2 74:4',.5,.2)
a,b=A('muisca'); ritmo(T0['muisca']+.3,b,'9.....7.',lambda v:parche(70,v,.7)); ritmo(T0['muisca']+.3,b,'6...5.6.',lambda v:cascabel(v)*1.2); ritmo(T0['muisca']+.3,b,'..6...6.',maraca); melo(a,b,ocarina,'74:4 72:1 69:1 72:2 74:4 77:4 74:4',.85,-.1,h=(-12,)); put(caracola(50,.9),T0['muisca']+.02,.55)
# caracolas que abren el torneo y los ejercitos
put(caracola(50,1.6),10.95,.8); put(caracola(57,1.4),11.0,.5); put(caracola(50,1.4),53.5,.6); ritmo(53.5,57.4,'9.7.9.79',lambda v:madera(48,v)*.6); ritmo(45.5,53.4,'7...6.6.',maraca)
if __name__=='__main__':
    b=B.render('base',.55); rms=lambda x,a,b_: np.sqrt((x[int(a*SR):int(b_*SR)]**2).mean())
    def smp(n,t,g,buf,rate=1.):
        a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); i=int(t*SR); m=min(len(a),len(buf)-i); buf[i:i+m]+=a[:m]*g/np.abs(a).max()
    s=np.zeros_like(b)
    for t in (7.8,11.,53.5,66.9): smp('cinematic-boom-01',t,.8,s)
    for c in ORD: smp('war-drum-01',GN[c],.55,s)
    for t in (61.0,62.25,63.5,64.75,66.0): smp('war-drum-01',t,.85,s,.8)
    m=b+s*.55+K*(rms(b,20,40)/rms(K,20,40)*.95)
    n=int(2.2*SR); t=np.arange(n)/SR; ir=rg.normal(size=(n,2))*np.exp(-t*3.3)[:,None]; ir[:int(.012*SR)]=0; ir=sosfilt(butter(2,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(m[:,k],ir[:,k])[:len(m)] for k in(0,1)],1); m=m+w*.22   # sala solo para la musica
    m/=np.abs(m).max()/.8; sf.write(D+'musica.wav',m.astype(np.float32),SR); print('musica',len(m)/SR,[round(20*log10(rms(m,x,x+1)+1e-9),1) for x in (1,5,8,12,19,23,26,30,33,35,38,41,44,51,56,60,64)])
