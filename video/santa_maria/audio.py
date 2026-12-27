"""Mezcla de sonido: efectos CC0 de Freesound + musica y graves sintetizados aqui. audio.py <carpeta_snd> <salida.wav>"""
import numpy as np, subprocess, sys, re, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SR=48000;D=20.0;Nn=int(SR*D);IM=11.0;SND,OUT=sys.argv[1:3];rs=np.random.RandomState(1)
cache={}
def load(i,rate=1.):
    if (i,rate) not in cache:
        b=subprocess.run(['ffmpeg','-v','error','-i',f'{SND}/{i}.mp3','-t','130','-af',f'asetrate=sr*{rate}' if 0 else 'anull','-ac','2','-ar',str(int(SR/rate)),'-f','f32le','-'],capture_output=True).stdout
        cache[i,rate]=np.frombuffer(b,'f').reshape(-1,2).astype(float)
    return cache[i,rate]
def filt(x,lo=None,hi=None,o=2):
    if lo:x=sosfilt(butter(o,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi:x=sosfilt(butter(o,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
def rmsn(x,db=-20): return x*10**(db/20)/(np.sqrt(np.mean(x**2))+1e-9)
def pkn(x): return x/np.abs(x).max()
M=np.zeros((Nn,2));FX=np.zeros((Nn,2));MU=np.zeros((Nn,2));t=np.arange(Nn)/SR
def env(*p): a,b=zip(*p);return 10**(np.interp(t,a,b)/20)[:,None]
def bed(i,start,db,e,lo=None,hi=None,rate=1.):
    x=load(i,rate)[int(start*SR):int(start*SR)+Nn];x=np.resize(x,(Nn,2)) if len(x)<Nn else x;M[:]+=rmsn(filt(x,lo,hi),-20)*10**(db/20)*env(*e)
def onset(x): a=np.abs(x).max(1);return int(np.argmax(a>.12*a.max()))
def hit(i,at,db,src=None,dur=None,lo=None,hi=None,rate=1.,pan=0.,align=True,fo=.08,B=None,dec=None):
    x=load(i,rate).copy()
    if src is not None:x=x[int(src*SR):]
    if dur:x=x[:int(dur*SR)].copy();k=min(int(fo*SR),len(x));x[-k:]*=np.linspace(1,0,k)[:,None]
    x=pkn(filt(x,lo,hi))
    if align:x=x[max(0,onset(x)-int(.0015*SR)):]
    else:x[:480]*=np.linspace(0,1,480)[:,None]
    if dec:x=pkn(x*np.exp(-np.arange(len(x))/SR/dec)[:,None])
    x=x*10**(db/20)*[min(1,1-pan),min(1,1+pan)];s=int(at*SR);n=min(len(x),Nn-s);(FX if B is None else B)[s:s+n]+=x[:n]
S=[(10.45,0),(10.58,-30),(10.985,-34),(11.0,0)]   # casi silencio de medio segundo
def E(*a):  # envolvente de ambiente con el hueco antes del golpe
    a=[p for p in a if not 10.45<p[0]<11.0];f=lambda x:np.interp(x,*zip(*a));return sorted(a+[(10.40,f(10.40)),(10.56,f(10.4)-27),(10.985,f(10.4)-30),(11.02,f(11.02))])
bed(476886,6,-5,E((0,-14),(.6,-1),(7.4,0),(8.2,-9),(10.4,-10),(11.1,0),(13,-1),(16,-6),(20,-8)),60)
bed(426075,40,-9,E((0,-10),(.5,0),(7.5,-1),(8.3,-24),(10.4,-24),(11.05,1),(12.5,-2),(15,-9),(20,-14)),45,5000)
bed(465435,14,-9,E((0,-30),(7.6,-30),(8.4,-2),(10.4,0),(11.2,-12),(14,-8),(20,-2)),120)
bed(463373,32,-13,E((0,-3),(4,0),(6.5,2),(7.6,3),(8.4,-7),(10.4,-9),(11.2,0),(13,2),(16,0),(20,1)),120,6000)
bed(690162,60,-15,E((0,-24),(3,-10),(4.6,0),(7.4,-2),(8.1,-30),(8.8,-9),(10.4,-3),(11.3,-20),(20,-60)),500,9000)
bed(195193,40,-9,E((0,-20),(3,-9),(4.5,0),(7.3,0),(8.1,-10),(9,-3),(10.4,-1),(11.1,4),(14,5),(17,2),(20,-1)),70)
bed(145721,20,-15,E((0,-20),(4.2,0),(7.6,-3),(8.8,-4),(10.4,-3),(11.2,4),(16,3),(20,0)),90)
bed(57280,2,-15,E((0,-14),(4.2,0),(7.4,0),(8,-20),(10.4,-22),(11.15,-8),(11.35,8),(12.5,6),(14,1),(16.5,-8),(20,-12)),110,7000)
# crujidos sueltos
for at,src,db,p in((4.5,1.2,-19,.3),(6.1,4.2,-19,-.3),(8.75,10.,-22,.2),(9.75,14.2,-20,-.15)): hit(218163,at,db,src,2.0,150,pan=p,align=False,fo=.5)
# CHOQUE: fotograma 264 = 11.000 s
hit(512389,IM,-1.5);hit(856174,IM,-7,.33,3.2,fo=1.2,dec=.55)
k=np.arange(int(2.2*SR))/SR;th=np.sin(2*np.pi*(34*k+26*.09*(1-np.exp(-k/.09))))*np.exp(-k/.42);FX[int(IM*SR):int(IM*SR)+len(k)]+=.72*th[:,None]
nz=filt(rs.randn(len(k)),70,900)*np.exp(-k/.10);FX[int(IM*SR):int(IM*SR)+len(k)]+=.55*pkn(nz)[:,None]
hit(853277,IM,-3,rate=.8);hit(109359,IM,-4,.7,1.2,80,rate=.85,pan=-.2);hit(518791,IM+.015,-7,10.,1.1,80,pan=.25,fo=.3);hit(669457,IM+.05,-9,2.0,pan=-.3)
hit(442773,IM+.07,-5,lo=90,rate=.85);hit(320330,IM+.16,-10,2.6,2.6,90,rate=.8,pan=.2,fo=.8,dec=.6)
# arrastre sobre el arrecife, sincronizado con los tirones
st=[.25,.70,1.20,1.75,2.30,2.95,3.85];am=[1,.9,.8,.62,.5,.36,.28]
gr=filt(rs.randn(Nn,2),60,520);cr=np.abs(filt(rs.randn(Nn),None,22))[:,None];gr=pkn(gr*(cr/cr.max())**1.3);e=np.zeros(Nn)
for a,b in zip(st,am): q=t-(IM+a);e+=b*np.where(q>0,(1-np.exp(-np.clip(q,0,None)/.02))*np.exp(-np.clip(q,0,None)/.30),0)
FX+=gr*e[:,None]*.30
for j,(a,b) in enumerate(zip(st,am)):
    d=20*np.log10(b)-5;hit(218163,IM+a,-9+d,[1.2,4.3,10.,14.2,16.4,6.,1.2][j],1.7,60,rate=.62,pan=(-1)**j*.25,align=False,fo=.6)
    if j<5: hit([109359,853277,518791,109359,518791][j],IM+a,-11+d,[2.9,None,10.,.7,28.][j],1.3,120,rate=[.9,1.,.8,1.1,.9][j],pan=(-1)**j*.35);hit(320330,IM+a+.05,-15+d,[2.6,7.6,2.6,7.6,2.6][j],2.,120,pan=(-1)**j*.3,fo=.7,dec=.5)
# el casco se inclina: quejidos largos
for at,src,r,db in((14.6,10.,.55,-15),(16.2,14.2,.6,-16),(17.7,4.2,.52,-17)): hit(218163,at,db,src,3.,50,1800,rate=r,align=False,fo=1.2)
# musica: cuerdas graves sintetizadas
def st_(f,a0,a1,am_,at=1.2,re=1.5,hi=700):
    e=np.interp(t,[a0,a0+at,max(a1-re,a0+at),a1],[0,1,1,0]);o=np.zeros((Nn,2))
    for ch in(0,1):
        for d in(-.0035,0,.0041):
            v=1+.0022*np.sin(2*np.pi*(4.7+d*90)*t+ch+d*500);ph=np.cumsum(2*np.pi*f*(1+d)*v)/SR+rs.uniform(0,6);o[:,ch]+=sum(np.sin(n*ph)/n**1.25 for n in range(1,9))
    MU[:]+=filt(o,None,hi)*(e**1.4)[:,None]*am_*(1+.18*np.sin(2*np.pi*.31*t+f))[:,None]
for f,a in((36.71,.9),(73.42,.9),(110.,.42)): st_(f,-.5,8.6,a,2.2)
st_(146.83,1.5,8.4,.26,2.5);st_(174.61,3.6,8.4,.26,2.);st_(220.,4.6,8.2,.16,2.)
st_(36.71,7.9,10.5,.9,.6,.06);st_(77.78,8.1,10.5,.6,1.6,.06);st_(155.56,8.6,10.5,.32,1.8,.06);st_(146.83,8.6,10.5,.32,1.8,.06);st_(311.1,9.2,10.5,.16,1.3,.05,1500);st_(293.7,9.2,10.5,.16,1.3,.05,1500)
for f,a0,a in((36.71,11.4,.9),(73.42,12.5,.8),(87.31,14.2,.42),(116.54,14.6,.34),(174.61,15.4,.24),(220.,16.4,.18),(146.83,15.,.28)): st_(f,a0,20.6,a,2.6,.8)
ir=rs.randn(int(3*SR),2)*np.exp(-np.arange(int(3*SR))/SR/.75)[:,None];ir=filt(ir,150,4500);ir/=np.sqrt((ir**2).sum(0))
def rev(x,w): return x+w*np.stack([fftconvolve(x[:,c],ir[:,c])[:Nn] for c in(0,1)],1)
MU=rev(MU,.5);gap=env(*S);MU=MU*gap
MU=rmsn(MU,-29.5);FX=rev(FX,.16);g2=np.where((t>10.5)&(t<11.),10**(-20/20),1)[:,None];FX*=g2
X=M*.72+FX*.85+MU
X=filt(X,24);X*=np.interp(t,[0,.12,19.45,20],[0,1,1,0])[:,None]
def meas(p):
    r=subprocess.run(['ffmpeg','-hide_banner','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1];return float(re.search(r'I:\s+(-?[\d.]+)',r)[1]),float(re.search(r'Peak:\s+(-?[\d.]+)',r)[1])
def limit(x,c):
    u=resample_poly(x,4,1,axis=0);a=np.abs(u).max(1);g=np.minimum(1,c/np.maximum(a,1e-9));from_=int(.004*SR*4)
    from scipy.ndimage import minimum_filter1d,gaussian_filter1d
    g=minimum_filter1d(g,2*from_+1);g=gaussian_filter1d(g,from_/2.6);r=resample_poly(u*g[:,None],1,4,axis=0);return r
gdb=0.
for _ in range(12):
    y=X*10**(gdb/20);y=.0+np.tanh(y*.55)/.55 if 1 else y;y=limit(y,10**(-1.6/20))[:Nn];sf.write(OUT,y,SR,'PCM_24');i,p=meas(OUT);print(f'gain {gdb:.2f} -> {i} LUFS {p} dBTP')
    if abs(i+14)<.08: break
    gdb+=(-14-i)*1.15
a=np.abs(y).max(1);print('pico en',np.argmax(a)/SR,'rms 10.6-10.98',20*np.log10(np.sqrt(np.mean(y[int(10.6*SR):int(10.98*SR)]**2))),'rms 11-11.3',20*np.log10(np.sqrt(np.mean(y[int(11*SR):int(11.3*SR)]**2))))
for s in range(0,20): print(s,round(20*np.log10(np.sqrt(np.mean(y[s*SR:(s+1)*SR]**2))),1),end=' | ')
