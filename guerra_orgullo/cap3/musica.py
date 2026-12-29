"""Musica original del capitulo 3 (120 ppm): epica con percusion caribena; cada pais entra con su aire. Banco de instrumentos libre FluidR3"""
import os,sys; C_=os.path.dirname(os.path.abspath(__file__)); H_=os.path.dirname(C_); sys.path.insert(0,H_); sys.path.insert(0,C_); _s=open(H_+'/musica.py').read(); exec(_s[:_s.index('q=lambda')])
import guion as G; D=os.environ.get('AUD','/tmp/w3/aud/'); os.makedirs(D,exist_ok=True); w=G.w
q=lambda t,g=.25: round(t/g)*g
B=Mid(); dr=B.ch(0,120,drum=True,kit=48,rev=80); tk=B.ch(116,120,64,rev=90); st=B.ch(48,104,50,rev=80); cb=B.ch(43,110,70,rev=60); br=B.ch(61,104,80,rev=80); hn=B.ch(60,112,44,rev=90); ch=B.ch(52,112,64,rev=110); tr=B.ch(56,92,90,rev=80); tm=B.ch(47,118,60,rev=80); sp=B.ch(45,96,36,rev=60); tre=B.ch(44,100,84,rev=80); fg=B.ch(70,96,58,rev=50); xi=B.ch(13,84,80,rev=50)
CHD=dict(Dm=(50,57,62,65),Bb=(46,53,58,62),F=(41,53,57,60),C=(48,55,60,64),Gm=(43,55,58,62),A=(45,52,57,61),D=(50,57,62,66),G=(43,55,59,62))
i_=_s.index('def golpe('); j_=_s.index("golpe(T0,127)"); exec(_s[i_:j_])
MEL=((0,74,.5),(.5,69,.25),(.75,72,.25),(1,74,.75),(1.75,70,.25),(2,72,.5),(2.5,69,.5),(3,67,.25),(3.25,69,.25),(3.5,72,.25))
def red(a,b,v0=30,v1=110,s=.0625):
    T_=np.arange(a,b-.01,s)
    for i,t in enumerate(T_): v=v0+(v1-v0)*i/max(len(T_)-1,1); B.n(dr,t,38,s*.9,v*.8); (i%2==0) and B.n(tm,t,38,.12,v)
def cuerdas(L,v=62,coro=.8):
    for c,t,d in L:
        for p in CHD[c]: B.n(st,t,p+12,d,v); coro and B.n(ch,t,p+12 if p<55 else p,d,v*coro)
def carib(a,b,v=.7):
    """motor caribeno sobre los timbales epicos: tumbao de congas y clave"""
    for i,t in enumerate(np.arange(q(a),b-.02,.125)):
        k=i%16; 
        for p,x in ((64,'9...6.899...6.89'),(63,'..6...6...6...6.'),(75,'9..9..9...9.9...'),(70,'7575757575757575')):
            if x[k]!='.': B.n(dc,t,p,.12,(28+int(x[k])*9)*v)
dc=B.ch(0,118,drum=True,kit=0,rev=40)
# 1: grada vacia, fagot burlon y viento
for i,t in enumerate(np.arange(0,4.4,.5)): B.n(cb,t,[38,45,37,45][i%4],.3,80); B.n(sp,t+.25,[57,62][i%2],.16,64)
for t,p,d in ((.25,62,.2),(.5,65,.2),(.75,64,.2),(1.25,62,.2),(1.5,61,.35),(2.25,57,.2),(2.5,58,.2),(2.75,57,.2),(3.25,55,.2),(3.5,53,.2),(3.75,52,.4)): B.n(fg,t,p-12,d,96)
for t in (1.,2.,3.,4.): B.n(xi,t,[74,70,73,69][int(t)-1],.12,72)
# 2: votaron los dominicanos
golpe(G.T2+.1,104); red(G.T2+.1,G.T3-.05,40,118)
for p in CHD['A']: B.n(tre,G.T2+.2,p+12,G.T3-G.T2-.25,88)
# 3: sello
golpe(G.w(13)+.02,124); cuerdas((('Gm',6.5,1.4),),70)
for t,p in ((6.9,55),(7.15,54),(7.4,53),(7.65,50)): B.n(br,t,p,.25,96); B.n(fg,t,p-12,.25,96)
# 4: terremoto y titulo
pulso(8.,10.25,.7); red(9.3,G.T4b-.03,30,124)
for i,t in enumerate(np.arange(8.,10.2,.125)): B.n(st,t,50+i,.12,60+3*i)
golpe(G.w(23),127)
for i,(c,t,d) in enumerate((('Dm',10.5,1.),('Bb',11.5,1.),('F',12.5,.5),('C',13.,.75))): tutti(t,c,d,120)
for t,p,d in MEL:
    if t<3.2: B.n(hn,10.5+t,p-12,d,120); B.n(tr,10.5+t,p,d,94)
carib(10.5,13.8,.9)
# 5: vuelo por la escalera
pulso(13.85,18.1,.85); carib(14.,18.1,.8)
for c,t,d in (('Dm',14.,1.),('F',15.,1.),('Gm',16.,1.),('A',17.,1.1)):
    for p in CHD[c]: B.n(st,t,p+12,d,72+t); B.n(ch,t,p+12 if p<55 else p,d,50+2*(t-13)*3)
for i,t in enumerate(np.arange(14.,18.1,.125)): B.n(sp,t,[50,57,62,65,69,65,62,57][i%8]+(0 if t<16 else 2 if t<17 else -1),.1,66+i)
red(16.8,G.w(45)-.05,20,124)
# 6: Republica Dominicana
TD=G.w(45); golpe(TD,127); tutti(TD,'D',1.4,126); golpe(20.,104)
for c,t,d in (('G',19.75,.75),('A',20.5,1.),('D',21.5,1.),('G',22.5,.75),('A',23.25,.9)): tutti(t,c,d,84,False)
# 8: picado
red(24.15,G.T9-.04,40,112); pulso(24.25,26.,.8)
for i,t in enumerate(np.arange(24.15,26.,.125)): B.n(st,t,81-i,.12,92); B.n(cb,t,50-i//2,.12,88)
golpe(G.w(65),116); golpe(G.w(75),116); golpe(G.w(88),116)
for a,b in ((26.25,29.7),(30.,34.),(34.25,37.3)):
    for i,t in enumerate(np.arange(a,b,.5)): B.n(tk,t,36 if i%2==0 else 43,.4,72); 
cuerdas((('D',26.25,1.),('A',27.25,1.),('D',28.25,.7),('A',29.,.7),('D',30.,1.),('A',31.,1.),('D',32.,1.),('A',33.,1.),('Dm',34.25,1.),('Gm',35.25,1.),('A',36.25,1.)),58,.6)
# 12: llegan las nuevas
red(37.4,38.5,30,100); pulso(37.5,42.9,.6)
for c,t,d in (('Bb',37.5,1.),('C',38.5,.6),('Dm',39.25,1.),('Bb',40.25,1.),('C',41.25,1.6)):
    for p in CHD[c]: B.n(st,t,p+12,d,70); B.n(ch,t,p+12 if p<55 else p,d,58)
for i,c in enumerate((104,105,107)): t=w(c); golpe(t,102+6*i); [B.n(br,t,p+2*i,.6,104) for p in (50,57,62)]
# 13-14: escalones que se construyen
pulso(43.,51.6,.5); carib(43.,51.6,.62)
SC=[62,65,69,74,77,81]
for i,t in enumerate(np.arange(43.,47.5,.25)): B.n(xi,t,SC[i%6],.12,74)
cuerdas((('F',43.,1.),('C',44.,1.),('Dm',45.,1.),('Bb',46.,1.),('F',47.,.6),('Gm',47.75,1.),('A',48.75,1.),('Bb',49.75,.8)),60)
for i,t in enumerate(np.arange(48.,50.,.0625)): B.n(xi,t,SC[(i*5)%6]+12*(i%2)-12,.06,48+i)
red(49.6,w(137)-.05,24,104); golpe(w(137),118); tutti(w(137),'D',.8,110)
# 15: la pregunta
pulso(51.75,58.2,.72); carib(51.75,58.2,.7)
for i,(c,t,d) in enumerate((('Dm',51.75,1.),('Bb',52.75,1.),('F',53.75,1.),('C',54.75,1.),('Gm',55.75,1.),('Bb',56.75,.75),('A',57.5,1.2))):
    for p in CHD[c]: B.n(st,t,p+12,d,72+3*i); B.n(ch,t,p+12 if p<55 else p,d,54+5*i); B.n(cb,t,CHD[c][0]-12 if CHD[c][0]>38 else CHD[c][0],d,70)
for t,p,d in MEL: B.n(hn,51.75+t,p-12,d,92)
golpe(w(145),110); red(57.6,w(161)-.05,24,118)
# 16: puertas y logo
TL=G.T16+.55; tutti(G.T16+.02,'A',.5,112); red(G.T16,TL-.03,60,124); golpe(TL,127); tutti(TL,'D',1.9,126)
# ---------------- aires de cada pais
i_=_s.index('def dru('); j_=_s.index('def lim('); P_=None; E_=None; exec(_s[i_:j_].replace('M=E_','M=None'))
i_=_s.index("MERD={"); j_=_s.index("a,b=lim('do')"); exec(_s[i_:j_])
BL=[]
def bloque(nom,a,b,g=1.2):
    M=Mid(); c=M.ch(0,118,drum=True,kit=0,rev=40); BL.append((M,nom,a,b,g)); return M,c,a,b
M,c,a,b=bloque('merengue',TD,G.T8-.02,1.3); dru(a,b,MERD,M=M,c=c); mel(a,b,21,MERM,v=112,M=M); mel(a,b,32,'38:4 45:2 45:2 45:4 40:2 45:2',v=110,M=M); mel(a,b,66,'74:2 78:1 81:1 r:2 79:1 76:1 r:1 73:2 76:1 74:4',v=84,M=M,pan=84)
M,c,a,b=bloque('plena',G.w(65),G.T10-.04); dru(a,b,BOMB,M=M,c=c); mel(a,b,56,'78+81:2 78+81:1 76+79:1 74+78:2 r:2 73+76:1 76+79:1 74+78:2 r:4',v=100,M=M); mel(a,b,32,'38:3 45:3 38:2 33:3 45:3 33:2',v=108,M=M)
M,c,a,b=bloque('panama',G.w(75),G.T11-.04); dru(a,b,{64:'9..7.79.9..7.79.',63:'.6...6...6...6.6',41:'9...7...9...7...',39:'7...7...7...7...',62:'..7..7....7..7..'},M=M,c=c,v=1.05); mel(a,b,21,'78:2 81:2 79:1 78:1 76:2 73:2 76:2 74:4',v=112,M=M); mel(a,b,40,'86:2 r:2 85:1 86:1 r:2 81:2 r:2 78:4',v=78,M=M,pan=84); mel(a,b,32,'38:4 45:4 33:4 45:4',v=96,M=M)
M,c,a,b=bloque('son',G.w(88),G.T12-.03); dru(a,b,{75:'9..9..9...9.9...',70:'8686868686868686',60:'7.577.577.577.57',61:'....7..7....7..7',64:'...7..99...7..99'},M=M,c=c); mel(a,b,25,'r:1 74:1 77:1 74:1 r:1 81:1 77:1 r:1 73:1 76:1 r:1 79:1 76:1 r:1 73:1 74:1',v=118,harm=(0,12),M=M); mel(a,b,32,'r:3 45:3 38:2 r:3 45:3 33:2',v=116,M=M)
M,c,a,b=bloque('marimba',G.w(104),G.T13-.03); dru(a,b,{64:'9.69.69.9.69.696',63:'.7..7..7.7..7.7.',70:'9797979797979797'},M=M,c=c); mel(a,b,12,'74+78:1 r:1 78+81:1 74+78:1 76+79:2 73+76:1 76+79:1 74+78:2 r:2 81:1 79:1 78:1 76:1',v=120,M=M); mel(a,b,12,'50:2 57:2 50:2 57:2 45:2 57:2 45:2 57:2',v=104,M=M)
if __name__=='__main__':
    b=B.render('base',.55); rms=lambda x,a,b_: np.sqrt((x[int(a*SR):int(b_*SR)]**2).mean())+1e-9; R0=rms(b,52,57); m=b.copy()
    def smp(n,t,g,buf,rate=1.):
        a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); i=int(t*SR); k=min(len(a),len(buf)-i); buf[i:i+k]+=a[:k]*g/np.abs(a).max()
    for M,n,x0,x1,g in BL: e=M.render(n,.55); r=rms(e,x0+.3,x1); f=np.clip((x1-np.arange(len(e))/SR)/.05+1,0,1)[:,None]; m+=e*f*(R0/r*g)
    s=np.zeros_like(b)
    for t in (w(13),w(23),TD,w(145),TL): smp('cinematic-boom-01',t,.8,s)
    m+=s*.55
    from scipy.signal import fftconvolve,butter,sosfilt
    rg=np.random.RandomState(0); n=int(2.4*SR); t=np.arange(n)/SR; ir=rg.normal(size=(n,2))*np.exp(-t*3.1)[:,None]; ir[:int(.012*SR)]=0; ir=sosfilt(butter(2,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); m+=np.stack([fftconvolve(m[:,k],ir[:,k])[:len(m)] for k in(0,1)],1)*.22
    m/=np.abs(m).max()/.8; sf.write(D+'musica.wav',m.astype(np.float32),SR); print('ok',[(x,round(float(20*np.log10(rms(m,x,x+1))),1)) for x in (0,2,4,5,6.5,8,10.4,12,14,17,18.3,21,24.5,26.5,29,31,33,35,37.4,40,43,46,49,51,53,56,58.2,59.5,60.4)])
