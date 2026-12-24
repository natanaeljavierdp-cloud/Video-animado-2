"""Musica original (120 ppm) escrita nota a nota y tocada con un banco de instrumentos libre"""
import numpy as np, struct, subprocess, soundfile as sf, os
from guion import *
D='/tmp/w/aud/'; os.makedirs(D,exist_ok=True); SR=48000; SF2='/usr/share/sounds/sf2/FluidR3_GM.sf2'
class Mid:
    """partitura; si hacen falta mas de 15 instrumentos abre otro bloque de canales"""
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
        N=int(76*SR); out=np.zeros((N,2))
        for g,ev in s.e.items():
            b=b'\x00\xff\x51\x03'+(500000).to_bytes(3,'big'); l=0
            for t,_,m in sorted(ev,key=lambda x:(x[0],x[1])): b+=vl(t-l)+m; l=t
            b+=b'\x00\xff\x2f\x00'; f=f'{D}{name}{g}'; open(f+'.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(b))+b)
            subprocess.run(['fluidsynth','-ni','-g',str(gain),'-r',str(SR),'-o','synth.reverb.room-size=.75','-o','synth.reverb.level=.7','-F',f+'.wav',SF2,f+'.mid'],check=True,capture_output=True)
            a,_=sf.read(f+'.wav'); m=min(N,len(a)); out[:m]+=a[:m]
        return out
q=lambda t,g=.25: round(t/g)*g
T0=6.25; TP=q(TCOR); 
# ---------------- base epica
B=Mid(); dr=B.ch(0,120,drum=True,kit=48,rev=80); tk=B.ch(116,120,64,rev=90); st=B.ch(48,104,50,rev=80); cb=B.ch(43,110,70,rev=60); br=B.ch(61,104,80,rev=80); hn=B.ch(60,112,44,rev=90); ch=B.ch(52,112,64,rev=110); tr=B.ch(56,92,90,rev=80); tm=B.ch(47,118,60,rev=80); sp=B.ch(45,96,36,rev=60); tre=B.ch(44,100,84,rev=80)
# mar: pedal grave y latido
for p in (26,38): B.n(cb,0,p,6.2,52)
for p,t,d in ((50,0,2.9),(57,.8,2.1),(50,2.75,1.7),(58,2.75,1.7),(53,4.5,1.7),(60,4.5,1.7)): B.n(ch,t,p,d,44+t*8)
for i,t in enumerate(np.arange(0,2.7,1.)): B.n(tm,t,38,.6,56+6*i); B.n(tm,t+.5,38,.4,34+5*i)
for i,t in enumerate(np.arange(2.75,6.2,.25)): B.n(sp,t,[50,57,62,57][i%4]+(0 if i<7 else [3,3,3,3][i%4]),.2,46+4*i); B.n(cb,t,38,.2,44+3*i)
for i,t in enumerate(np.arange(4.25,6.2,.125)): B.n(tm,t,38,.12,36+5*i)
for i,t in enumerate(np.arange(5.25,6.2,.0625)): B.n(dr,t,38,.06,20+5*i)
B.n(dr,5.2,49,1.0,40)
CHD=dict(Dm=(50,57,62,65),Bb=(46,53,58,62),F=(41,53,57,60),C=(48,55,60,64),Gm=(43,55,58,62),A=(45,52,57,61),D=(50,57,62,66),G=(43,55,59,62))
def golpe(t,v=120): B.n(dr,t,36,.8,v); B.n(tk,t,38,1.,v); B.n(tk,t,33,1.,v); B.n(dr,t,49,2.,v-8); B.n(tm,t,38,1.,v)
def tutti(t,c,d,v=108,coro=True):
    N_=CHD[c]
    for p in N_: B.n(br,t,p,d*.95,v-6); B.n(st,t,p+12,d,v-14); B.n(tre,t,p+24,d,v-34)
    for p in N_[1:]: B.n(ch,t,p+12 if p<60 else p,d,v if coro else v-26)
    B.n(cb,t,N_[0]-12 if N_[0]>38 else N_[0],d,v-6)
def pulso(a,b,v=1.,rel=True):
    """el latido comun que sostiene todas las entradas"""
    for i,t in enumerate(np.arange(q(a),b-.01,.25)):
        k=int(round(t/.25))%8; w=[112,0,58,72,100,0,70,62][k]*v
        if w: B.n(tk,t,36 if k in(0,4) else 43,.4,w)
        if k in(0,): B.n(tm,t,38,.4,92*v)
        if k in(3,6): B.n(dr,t,41,.3,66*v)
        o=[38,50,45,50,38,50,45,48][k]; B.n(cb,t,o if o<50 else 38,.18,68*v); B.n(sp,t,o+12,.18,58*v)
golpe(T0,127)
for i,(c,d) in enumerate((('Dm',1.),('Bb',1.),('F',1.),('C',.75))): tutti(T0+i*1.,c,d,120)
MEL=((0,74,.5),(.5,69,.25),(.75,72,.25),(1,74,.75),(1.75,70,.25),(2,72,.5),(2.5,69,.5),(3,67,.25),(3.25,69,.25),(3.5,72,.25))
for t,p,d in MEL: B.n(hn,T0+t,p-12,d,122); B.n(tr,T0+t,p,d,96)
pulso(T0,10.,1.05)
for t in(T0+1,T0+2,T0+3): B.n(dr,t,57,1.5,88); B.n(tk,t,36,.8,110)
pulso(10,TP-1.5,.80)
AC=['Dm','Bb','F','C','Dm','Gm','Dm','Bb','F','C','Dm','F','Bb','C','Dm','Gm']
for i,c in enumerate(ORD):
    t=q(CON[c]); l=q(LAND[c]); g=1+.012*i; golpe(l,92+i*2 if i<15 else 124); nm=q(NOMT[c],.125)
    N_=CHD['D' if i%2==0 else 'G'] ; N_=CHD['D']
    for p in (N_[0],N_[1],N_[2]): B.n(br,nm,p,.55,(84+2*i)); B.n(ch,nm,p+12,.8,70+3*i)
    B.n(tr,nm,74,.35,70+2*i); B.n(dr,nm,49,1.2,60+2*i); B.n(dr,t,57,.8,40)
    for j in range(4): B.n(dr,t-.25+j*.0625,38,.05,30+12*j)
# una sola corona: punto mas alto
for i,t in enumerate(np.arange(T5,TP-.02,.125)): B.n(tm,t,38,.12,60+5*i); B.n(dr,t,38,.1,40+6*i)
tutti(q(T5),'Bb',TP-q(T5)-.72,106); tutti(TP-.75,'C',.73,114); golpe(q(T5),112); golpe(TP,127); tutti(TP,'D',1.12,127)
for p in (86,90,93): B.n(ch,TP,p-12,1.1,122); B.n(tr,TP,p-12,1.0,112)
for t,p,d in ((0,69,.25),(.25,74,.25),(.5,78,.6)): B.n(hn,TP+t,p-12,d,124)
pulso(TP,T6-.1,1.05)
# trueno y silencio
golpe(T6+.08,127); 
for p in (26,38,33): B.n(cb,T6+.1,p,3.3,58)
for t in (53.5,54.0,54.5,55.0): B.n(tm,t,33,.5,46+int((t-53.5)*20))
for i,t in enumerate(np.arange(55.25,56.65,.125)): B.n(tm,t,38,.12,26+6*i)
def salida(t0,te):
    t=q(t0,.125); golpe(t,124); tutti(t,'D',max(te-t-.05,.6),112); pulso(t,te,.8)
salida(TN7,T8+.1); 
for i,t in enumerate(np.arange(57.75,58.6,.125)): B.n(tm,t,38,.12,40+9*i)
salida(TN8,T9+.35)
pulso(60.,65.2,.62)
for i,(c,t) in enumerate((('Dm',60.),('Bb',61.),('F',62.),('C',63.),('Bb',64.))):
    for p in CHD[c]: B.n(st,t,p+12,1.,60+i*5); B.n(ch,t,p+12 if p<55 else p,1.,38+i*5)
for t,p,d in MEL: B.n(hn,60+t*1.,p-12,d,64)
for p in CHD['C']: B.n(st,64.75,p+12,.5,88); B.n(br,64.75,p,.45,70)
# pregunta final: un solo tambor lento
for t in (65.5,66.75,68.0,69.4): B.n(tk,t,33,1.2,122); B.n(tk,t,38,1.2,100); B.n(tm,t,26,1.2,96)
# ---------------- toques tipicos
E_=Mid(); G_=lambda p,v=104,pan=64: E_.ch(p,v,pan,rev=45); P_=E_.ch(0,118,drum=True,kit=0,rev=40)
E2=Mid(); P2=E2.ch(0,118,drum=True,kit=0,rev=40)
def dru(a,b,pat,step=.125,M=E_,c=None,v=1.):
    """pat: {nota: cadena de 0-9}"""
    a=q(a,.125); n=max(len(x) for x in pat.values()); c=P_ if c is None else c
    for i,t in enumerate(np.arange(a,b-.02,step)):
        for p,s in pat.items():
            k=s[i%len(s)]
            if k!='.': M.n(c,t,p,.12,(30+int(k)*10.5)*v)
def mel(a,b,ins,s,step=.125,v=100,oct=0,harm=(0,),leg=.92,pan=64,M=E_):
    """s: 'nota:dur ...' en pasos; notas midi; r = silencio; + = acorde"""
    c=M.ch(ins,112,pan,rev=45); t=q(a,.125); L=s.split(); i=0
    while t<b-.03:
        x,d=L[i%len(L)].split(':'); d=float(d)*step
        if x!='r':
            for p in x.split('+'):
                for h in harm: M.n(c,t,int(p)+h+oct,min(d*leg,b-t+.05),v)
        t+=d; i+=1
def lim(c): return CON[c]-.02,FIN[c]-.05
MERD={73:'7373737373737373',70:'5.5.5.5.5.5.5.5.',64:'9..69.9.9..69.99',63:'...5.7.6...5.7.6',36:'8...8...8...8...'}
BOMB={64:'9..5..8.9..5..8.',63:'...7..6....7.76.',62:'.6...5.7.6...5.7',77:'8.8.88.88.8.88.8',70:'5...5...5...5...',36:'8.......8.....7.'}
MERM='r:1 74+78:1 74+78:1 78+81:1 r:1 76+79:1 74+78:2 r:1 73+76:1 73+76:1 76+79:1 r:1 78+81:1 76+79:1 74+78:1'
a,b=lim('do'); dru(a,b,MERD); mel(a,b,21,MERM,v=108); mel(a,b,32,'38:4 45:2 45:2 45:4 40:2 45:2',v=108)
a,b=lim('pr'); dru(a,b,BOMB); mel(a,b,24,'62+66:3 r:1 62+66:2 64+67:2 61+67:3 r:1 64+67:2 61+64:2',v=92); mel(a,b,56,'r:4 74:1 76:1 78:2 r:2 81:2 79:1 78:1 76:2',v=74)
s6=.5/3
a,b=lim('cl'); dru(a,b,{54:'8.68.6',64:'9..7..',39:'...6.6',73:'..5..5'},s6); mel(a,b,24,'50+57+62+66:1 62+66+69:1 62+66+69:1 57+62+66:1 62+66+69:1 62+66+69:1 45+57+61+64:1 61+64+67:1 61+64+67:1 57+61+64:1 61+64+67:1 61+64+67:1',s6,104); mel(a,b,46,'74:2 78:1 81:2 78:1 79:2 76:1 73:2 76:1',s6,96,pan=80)
a,b=lim('pe'); dru(a,b,{36:'9..9..',37:'.77.77',64:'..6..7',39:'8..8.8'},s6); mel(a,b,24,'62:1 65:1 69:1 74:1 69:1 65:1 61:1 64:1 69:1 73:1 69:1 64:1',s6,112); mel(a,b,25,'77+81:2 76+79:1 74+77:3 73+76:2 74+77:1 76+79:3',s6,96,pan=84)
a,b=lim('co'); dru(a,b,{70:'..8...8.',69:'6.866.86',64:'9.......',62:'..7..77.',45:'9...6.8.',36:'9...8...'}); mel(a,b,74,'74:1 77:1 81:2 79:1 77:1 76:2 77:1 76:1 74:2 73:1 76:1 74:2',v=112); mel(a,b,32,'38:4 r:2 45:2 41:4 r:2 45:2',v=100)
a,b=lim('ve'); dru(a,b,{70:'9.79.9'*1,82:'6666'},.0833); mel(a,b,46,'50:1 62:1 66:1 69:1 74:1 78:1 81:1 78:1 74:1 69:1 66:1 62:1 45:1 61:1 64:1 67:1 73:1 76:1 79:1 76:1 73:1 67:1 64:1 61:1',.0833,118); mel(a,b,25,'62+66+69:2 62+66+69:1 62+66+69:1 62+66+69:2 61+64+67:2 61+64+67:1 61+64+67:1 61+64+67:2',.0833,88,pan=88)
a,b=lim('ar'); mel(a,b,23,'50+57+62+65:2 50+57+62+65:2 50+57+62+65:2 50+57+62+65:2 49+57+61+64:2 49+57+61+64:2 49+57+61+64:2 49+57+61+64:2',v=116,leg=.42); mel(a,b,40,'81:3 80:1 81:1 77:1 74:2 76:3 74:1 73:1 76:1 69:2',v=108,pan=84); mel(a,b,0,'38:2 45:2 38:2 45:2 33:2 45:2 33:2 45:2',v=100,leg=.5)
a,b=lim('uy'); dru(a,b,{76:'8..8..8...8.8...',62:'.787.787.787.787',63:'7..67.6.7..67.6.',64:'9...6..69...6...',41:'9......79.....7.',43:'...7..6....7..6.'},v=1.05); mel(a,b,32,'38:3 38:3 45:2 41:3 40:3 38:2',v=92)
a,b=lim('mx'); mel(a,b,56,'78+81:1 78+81:1 78+81:2 81+86:2 79+83:1 78+81:1 76+79:2 73+76:2 74+78:4',v=116); mel(a,b,24,'r:2 62+66+69:2 r:2 62+66+69:2 r:2 61+64+67:2 r:2 61+64+67:2',v=108,leg=.5); mel(a,b,32,'38:4 45:4 33:4 45:4',v=116); mel(a,b,40,'86:2 85:1 83:1 81:2 78:2 79:2 76:2 78:4',v=84,pan=30)
a,b=lim('gt'); mel(a,b,12,'74+78:1 74+78:1 74+78:1 78+81:1 78+81:1 78+81:1 76+79:1 76+79:1 76+79:1 73+76:1 73+76:1 73+76:1',s6,122); mel(a,b,12,'50:2 57:1 62:2 57:1 45:2 57:1 61:2 57:1',s6,112); dru(a,b,{64:'8..6..',70:'5.55.5'},s6)
a,b=lim('sv'); mel(a,b,12,'69+74:1 r:1 74+78:1 r:1 78+81:2 76+79:1 74+78:1 73+76:2 76+79:2 74+78:4',v=116); mel(a,b,24,'50:2 62+66+69:1 62+66+69:1 57:2 62+66+69:2 45:2 61+64+67:1 61+64+67:1 52:2 61+64+67:2',v=104); dru(a,b,{70:'7.557.55',64:'9..69.6.',76:'..6...6.'}); mel(a,b,74,'81:2 r:2 86:3 85:1 81:4 r:4',v=76,pan=84)
a,b=lim('hn'); dru(a,b,{64:'9.69.69.9.69.696',63:'.7..7..7.7..7.7.',62:'..5..5....5..5.5',70:'9797979797979797',36:'8...8...8...8...'},v=1.05); mel(a,b,60,'62:4 69:8 r:4',v=112); mel(a,b,53,'r:4 74:1 74:1 76:2 78:2 76:2 74:4',v=90)
a,b=lim('cr'); mel(a,b,12,'78:1 81:1 78:1 74:2 78:1 79:1 76:1 73:1 76:3',s6,118); mel(a,b,24,'50:1 62+66+69:1 62+66+69:1 57:1 62+66+69:1 62+66+69:1 45:1 61+64+67:1 61+64+67:1 52:1 61+64+67:1 61+64+67:1',s6,110); mel(a,b,21,'74+78:3 78+81:3 76+79:3 73+76:3',s6,72,pan=84); dru(a,b,{64:'9..7..',70:'6.66.6',54:'..6..6'},s6)
a,b=lim('ni'); mel(a,b,12,'86:1 85:1 86:1 81:1 78:2 81:2 79:1 78:1 79:1 76:1 73:2 76:2',v=118,harm=(0,-3)); mel(a,b,72,'r:4 90:1 88:1 86:2 85:2 88:2 86:4',v=88,pan=84); dru(a,b,{64:'9..69..6',62:'..7...77',76:'7.7.7.7.'}); mel(a,b,12,'50:2 57:2 50:2 57:2 45:2 57:2 45:2 57:2',v=104)
a,b=lim('cu'); dru(a,b,{75:'9..9..9...9.9...',70:'8686868686868686',60:'7.577.577.577.57',61:'....7..7....7..7',64:'...7..99...7..99'}); mel(a,b,25,'r:1 74:1 78:1 74:1 r:1 81:1 78:1 r:1 73:1 76:1 r:1 79:1 76:1 r:1 73:1 74:1',v=118,harm=(0,12)); mel(a,b,32,'r:3 45:3 38:2 r:3 45:3 33:2',v=116)
a,b=lim('pa'); dru(a,b,{64:'9..7.79.9..7.79.',63:'.6...6...6...6.6',41:'9...7...9...7...',39:'7...7...7...7...',62:'..7..7....7..7..'},v=1.05); mel(a,b,53,'78:2 81:2 79:1 78:1 76:2 73:2 76:2 74:4',v=112); mel(a,b,24,'50+57+62+66:4 50+57+62+66:4 45+57+61+64:4 45+57+61+64:4',v=70)
# duelo: güira y tambora / barriles de bomba con la misma fuerza
def turno(M,c,a,b,do,v=1.):
    if do: dru(a,b,MERD,M=M,c=c,v=v); mel(a,b,21,MERM,v=112*v,M=M); mel(a,b,32,'38:4 45:2 45:2 45:4 40:2 45:2',v=108*v,M=M)
    else: dru(a,b,BOMB,M=M,c=c,v=v); mel(a,b,56,'78+81:2 78+81:1 76+79:1 74+78:2 r:2 73+76:1 76+79:1 74+78:2 r:4',v=104*v,M=M); mel(a,b,32,'38:3 45:3 38:2 33:3 45:3 33:2',v=108*v,M=M)
turno(E2,P2,55.75,57.5,True); turno(E2,P2,57.75,59.7,False); turno(E2,P2,60.,62.,True,.62); turno(E2,P2,62.,64.,False,.62); dru(64.,65.2,MERD,M=E2,c=P2,v=.5); dru(64.,65.2,BOMB,M=E2,c=P2,v=.5)
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor as X
    with X(1) as x: b,e,e2=[f.result() for f in (x.submit(B.render,'base',.55),x.submit(E_.render,'toques',.55),x.submit(E2.render,'duelo',.55))]
    from scipy.signal import fftconvolve
    def smp(n,t,g,buf,rate=1.):
        a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); i=int(t*SR); m=min(len(a),len(buf)-i); buf[i:i+m]+=a[:m]*g/np.abs(a).max()
    s=np.zeros_like(b)
    for t in [T0,TP]+[q(TN7,.125),q(TN8,.125)]: smp('cinematic-boom-01',t,.8,s)
    for c in ORD: smp('war-drum-01',q(LAND[c]),.40,s)
    for t in (65.5,66.75,68.,69.4): smp('war-drum-01',t,.75,s,.8)
    rms=lambda x,a,b_: np.sqrt((x[int(a*SR):int(b_*SR)]**2).mean()); print('rms',rms(b,6.3,10),rms(b,20,40),rms(e,10,50),rms(e2,56,59),rms(b,65.4,69))
    m=b+s*.55+e*(rms(b,20,40)/rms(e,10,50)*1.25)+e2*(rms(b,20,40)/rms(e2,56,59)*1.45)
    # sala grande solo para la musica
    rg=np.random.RandomState(0); n=int(2.4*SR); t=np.arange(n)/SR; ir=rg.normal(size=(n,2))*np.exp(-t*3.1)[:,None]; ir[:int(.012*SR)]=0; from scipy.signal import butter,sosfilt; ir=sosfilt(butter(2,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); w=np.stack([fftconvolve(m[:,k],ir[:,k])[:len(m)] for k in(0,1)],1); m=m+w*.22
    m/=np.abs(m).max()/.8; sf.write(D+'musica.wav',m.astype(np.float32),SR); print('ok',len(m)/SR)
