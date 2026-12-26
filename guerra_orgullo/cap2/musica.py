"""Musica original del capitulo 2 (120 ppm): misma base epica del 1, merengue, bomba y plena, joropo y mariachi. Banco de instrumentos libre"""
import os,sys; H_=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(H_); _s=open(H_+'/musica.py').read(); exec(_s[:_s.index('q=lambda')])
import guion as G; D=os.environ.get('AUD','/tmp/w2/aud/'); os.makedirs(D,exist_ok=True)
q=lambda t,g=.25: round(t/g)*g
B=Mid(); dr=B.ch(0,120,drum=True,kit=48,rev=80); tk=B.ch(116,120,64,rev=90); st=B.ch(48,104,50,rev=80); cb=B.ch(43,110,70,rev=60); br=B.ch(61,104,80,rev=80); hn=B.ch(60,112,44,rev=90); ch=B.ch(52,112,64,rev=110); tr=B.ch(56,92,90,rev=80); tm=B.ch(47,118,60,rev=80); sp=B.ch(45,96,36,rev=60); tre=B.ch(44,100,84,rev=80); fg=B.ch(70,96,58,rev=50); xi=B.ch(13,84,80,rev=50)
CHD=dict(Dm=(50,57,62,65),Bb=(46,53,58,62),F=(41,53,57,60),C=(48,55,60,64),Gm=(43,55,58,62),A=(45,52,57,61),D=(50,57,62,66),G=(43,55,59,62))
i_=_s.index('def golpe('); j_=_s.index("golpe(T0,127)"); exec(_s[i_:j_])
MEL=((0,74,.5),(.5,69,.25),(.75,72,.25),(1,74,.75),(1.75,70,.25),(2,72,.5),(2.5,69,.5),(3,67,.25),(3.25,69,.25),(3.5,72,.25))
def red(a,b,v0=30,v1=110,s=.0625):
    T_=np.arange(a,b-.01,s)
    for i,t in enumerate(T_): v=v0+(v1-v0)*i/max(len(T_)-1,1); B.n(dr,t,38,s*.9,v*.8); (i%2==0) and B.n(tm,t,38,.12,v)
# 0-6: trueno y tension
golpe(0.,118); pulso(.25,7.2,.62)
for t,c in ((0,'Dm'),(1.5,'Bb'),(3.4,'Gm'),(4.5,'A')):
    for p in CHD[c]: B.n(st,t,p+12,1.4,58+t*5); B.n(ch,t,p+12 if p<55 else p,1.4,44+t*5)
for t,p,d in ((.5,62,.75),(1.5,65,.75),(2.5,62,.75),(3.5,67,.5),(4.0,65,.5),(4.5,64,.5),(5.0,61,.75)): B.n(hn,t,p-12+0,d,84)
red(5.3,G.TPE-.03,22,120)          # redoble que une las dos frases y acaba en PELA
# PELA
for p in CHD['A']: B.n(st,5.9,p+12,1.33,92); B.n(ch,5.9,p+12 if p<55 else p,1.33,78); B.n(tre,5.9,p+12,1.33,84)
for i,t in enumerate(np.arange(6.0,G.TPE-.05,.125)): B.n(st,t,57+i,.12,84+3*i); B.n(cb,t,33+i//3,.12,80+2*i)
golpe(G.TPE,127); tutti(G.TPE,'D',.5,126)
# platos: pizzicato travieso
for i,t in enumerate(np.arange(8.,11.7,.25)): B.n(sp,t,[50,57,62,57,50,57,63,57][i%8],.18,86); (i%2==0) and B.n(cb,t,[38,45][(i//2)%2],.2,78); (i%4==2) and B.n(tm,t,33,.3,50)
for t,p in ((8.25,74),(8.5,78),(9.0,81),(9.25,79),(9.75,78),(10.5,69),(10.75,72),(11.25,74),(11.5,70)): B.n(xi,t,p,.15,84)
for i,t in enumerate((11.8,12.15,12.5,12.87)): B.n(fg,t,[50,49,48,45][i],.33,88)
B.n(tk,G.TCENA,33,1.2,112); B.n(tm,G.TCENA,26,1.2,100)
# conteo y suspenso
n_=np.linspace(0,1,int((G.TC1-G.TC0)/.0625))
for i,k in enumerate(n_): t=G.TC0+.0625*i; B.n(tre,t,50+int(k*24),.1,50+60*k); B.n(sp,t,50+int(k*24),.06,44+60*k)
red(G.TC0,G.TC1,24,112); golpe(G.TC1,120)
for p in (45,57,61,64): B.n(tre,G.TC1,p+12,1.7,74); B.n(ch,G.TC1,p+12,1.7,60)
for t in (15.35,15.5,15.85,16.0,16.35,16.5): B.n(tk,t,33,.4,104 if int(t*100)%2 else 86); B.n(tm,t,28,.4,88)
# Republica Dominicana
golpe(G.TD,127); tutti(G.TD,'D',.8,124); golpe(18.0,110)
for c,t,d in (('D',18.0,1.),('A',19.,1.),('D',20.,1.),('G',21.,.6)): tutti(t,c,d,84,False)
B.n(dr,G.TD,57,2.5,112)
# playa: cuerdas suaves
for c,t,d in (('D',21.75,1.75),('G',23.5,1.5),('D',25.,1.),('A',26.,1.),('G',27.,1.),('D',28.,1.),('G',29.,.5),('A',29.5,.5)):
    for p in CHD[c]: B.n(st,t,p+12,d,52)
# perdieron
golpe(G.TPER,127); B.n(cb,G.TPER,26,.8,110); B.n(br,G.TPER,38,.6,112); B.n(br,G.TPER,45,.6,100)
for c,t,d in (('G',31.5,1.),('D',32.5,1.25)):
    for p in CHD[c]: B.n(st,t,p+12,d,56)
# cajita y primo
for i,t in enumerate(np.arange(33.75,35.3,.25)): B.n(sp,t,[50,57,54,57][i%4]+(0 if i<4 else 2),.16,84); (i%2==0) and B.n(cb,t,38,.18,72)
B.n(fg,35.45,50,.16,96); B.n(fg,35.65,45,.16,96); B.n(xi,35.45,74,.12,90)
for i,t in enumerate(np.arange(36.5,39.35,.25)): B.n(sp,t,[50,0,53,0,57,0,56,0][i%8] or 45,.15,78 if i%2==0 else 44); (i%4==0) and B.n(cb,t,38,.2,74)
for t,p in ((36.75,62),(37.25,65),(37.5,64),(38.0,62),(38.25,61),(38.75,57),(39.0,58)): B.n(fg,t,p-12,.2,90)
for p in (62,63,68,69): B.n(tre,G.TNV,p+12,.55,112)
B.n(tk,G.TNV,33,1.,110)
# de pie y portones
for i,t in enumerate(np.arange(40.25,42.7,.25)): B.n(tk,t,36 if i%4==0 else 43,.3,88+3*i); B.n(cb,t,38,.18,80); B.n(sp,t,50+[0,0,3,5][i%4],.15,76)
golpe(G.w(132),112); golpe(42.25,96); red(42.0,42.75,40,112)
for p in CHD['A']: B.n(br,42.25,p,.45,96); B.n(st,42.25,p+12,.45,90)
# Venezuela y Mexico: misma fuerza exacta
for t0,tn,te in ((G.T11+.05,G.TV_,G.T12-.05),(G.T12,G.TM_,G.T13-.05)): pulso(t0,te,.42); red(tn-.75,tn-.05,26,92); golpe(tn,124); tutti(tn,'D',te-tn-.05,108)
# reloj y urnas
pulso(51.25,56.2,.72); golpe(G.TDOCE,112)
for c,t,d in (('Dm',51.25,1.),('Bb',52.25,.8),('F',53.09,1.1),('C',54.25,1.),('Dm',55.25,1.)):
    for p in CHD[c]: B.n(st,t,p+12,d,72); B.n(ch,t,p+12 if p<55 else p,d,54)
for t,p,d in MEL: B.n(hn,51.25+t,p-12,d,84)
for i,t in enumerate(np.arange(56.5,57.65,.25)): B.n(sp,t,[50,51,50,49,50][i],.15,84); B.n(fg,t,[38,39,38,37,38][i],.15,80)
golpe(G.TFR,127); tutti(G.TFR,'Bb',.55,112)
# comentarios: sube y se une en uno
pulso(58.5,62.7,.55)
SC=[62,65,69,74,77,81]
for i,t in enumerate(np.arange(58.5,62.75,.125)): B.n(xi,t,SC[i%6]+(0 if i<17 else 2 if i%6 in(2,) else 0),.1,52+i)
for c,t,d in (('Bb',58.5,1.),('C',59.5,1.),('Dm',60.5,1.),('Bb',61.5,.6),('C',62.1,.6)):
    for p in CHD[c]: B.n(st,t,p+12,d,64+int(t-58)*4)
red(62.3,63.12,30,108); golpe(G.T1V,122); tutti(G.T1V,'D',.6,116)
# pregunta: un solo tambor lento
for t in (64.0,65.25,66.5,67.72): B.n(tk,t,33,1.2,122); B.n(tk,t,38,1.2,100); B.n(tm,t,26,1.2,96)
golpe(G.T_LOGO+.03,120); tutti(G.T_LOGO+.03,'D',1.05,112)
# ---------------- toques tipicos (partes separadas para igualar su fuerza)
i_=_s.index('def dru('); j_=_s.index('def lim('); P_=None; E_=None
src=_s[i_:j_].replace('M=E_','M=None')
exec(src)
i_=_s.index("MERD={"); j_=_s.index("a,b=lim('do')"); exec(_s[i_:j_])
def bloque(nom):
    M=Mid(); return nom,M,M.ch(0,118,drum=True,kit=0,rev=40)
BL=[]
n1,M1,c1=bloque('merengue'); a,b=G.TD,G.T6-.04; dru(a+.0,b,MERD,M=M1,c=c1); mel(a,b,21,MERM,v=112,M=M1); mel(a,b,32,'38:4 45:2 45:2 45:4 40:2 45:2',v=110,M=M1); mel(a,b,66,'74:2 78:1 81:1 r:2 79:1 76:1 r:1 73:2 76:1 74:4',v=88,M=M1,pan=84); BL.append((M1,n1,a,b,1.25))
n2,M2,c2=bloque('playa'); a,b=21.75,G.TX; dru(a,b,BOMB,M=M2,c=c2,v=.72); mel(a,b,24,'50:1 62+66:2 62+66:1 57:1 62+66:2 62+66:1 43:1 59+62:2 59+62:1 45:1 61+64:2 61+64:1',v=84,M=M2); mel(a,b,73,'78:3 81:1 79:2 78:2 76:3 74:1 76:2 78:2 74:4 r:2 73:1 74:1 76:2 78:2 81:4',v=92,M=M2,pan=80); mel(a,b,32,'38:3 38:3 45:2 43:3 45:3 33:2',v=92,M=M2); BL.append((M2,n2,a,b,.95))
n3,M3,c3=bloque('adios'); a,b=31.5,33.7; mel(a,b,24,'50:1 62+66:2 62+66:1 57:1 62+66:2 62+66:1',v=80,M=M3); mel(a,b,73,'81:3 79:1 78:2 76:2 74:6 r:2',v=84,M=M3); dru(a,b,{64:'6...4..6',70:'4.4.4.4.'},M=M3,c=c3,v=.6); BL.append((M3,n3,a,b,.8))
i4=_s.index("a,b=lim('ve')"); n4,M4,c4=bloque('joropo'); a,b=G.T11+.05,G.T12-.05
l=_s[i4:].split('\n')[0].replace("a,b=lim('ve'); ",'').replace("},.0833)","},.0833,M=M4,c=c4)").replace(",.0833,118)",",.0833,118,M=M4)").replace("pan=88)","pan=88,M=M4)"); exec(l); BL.append((M4,n4,a,b,1.25))
i5=_s.index("a,b=lim('mx')"); n5,M5,c5=bloque('mariachi'); a,b=G.T12,G.T13-.05
l=_s[i5:].split('\n')[0].replace("a,b=lim('mx'); ",'').replace(",v=116)",",v=116,M=M5)").replace("leg=.5)","leg=.5,M=M5)").replace("pan=30)","pan=30,M=M5)"); exec(l); BL.append((M5,n5,a,b,1.25))
if __name__=='__main__':
    b=B.render('base',.55); rms=lambda x,a,b_: np.sqrt((x[int(a*SR):int(b_*SR)]**2).mean())+1e-9; R0=rms(b,51.5,55.5); m=b.copy()
    def smp(n,t,g,buf,rate=1.):
        a,sr=sf.read(f'/tmp/w/sfx/sample/{n}.mp3',always_2d=True); a=a if a.shape[1]==2 else np.repeat(a,2,1); L=int(len(a)*SR/sr/rate); a=np.stack([np.interp(np.linspace(0,len(a)-1,L),np.arange(len(a)),a[:,k]) for k in(0,1)],1); i=int(t*SR); k=min(len(a),len(buf)-i); buf[i:i+k]+=a[:k]*g/np.abs(a).max()
    for M,n,x0,x1,g in BL: e=M.render(n,.55); r=rms(e,x0+.3,x1); print(n,round(20*np.log10(r),1)); f=np.clip((x1-np.arange(len(e))/SR)/.03+1,0,1)[:,None]; m+=e*f*(R0/r*g)
    s=np.zeros_like(b)
    for t in (G.TPE,G.TD,G.TPER,G.TV_,G.TM_,G.TFR,G.T_LOGO): smp('cinematic-boom-01',t,.8,s)
    for t in (64.0,65.25,66.5,67.72): smp('war-drum-01',t,.75,s,.8)
    m+=s*.55
    from scipy.signal import fftconvolve,butter,sosfilt
    rg=np.random.RandomState(0); n=int(2.4*SR); t=np.arange(n)/SR; ir=rg.normal(size=(n,2))*np.exp(-t*3.1)[:,None]; ir[:int(.012*SR)]=0; ir=sosfilt(butter(2,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); m+=np.stack([fftconvolve(m[:,k],ir[:,k])[:len(m)] for k in(0,1)],1)*.22
    # cortes secos: congelado, antes del resultado, "y perdieron", mirada al primo
    T=np.arange(len(m))/SR; g=np.ones(len(m))
    for a_,b_ in ((G.TFZ,G.TP-.005),(16.72,G.TD-.005),(G.TX,G.TPER-.005),(G.TNV+.62,40.2)): g*=1-np.clip(np.minimum((T-a_)/.025,(b_-T)/.004),0,1)
    m*=g[:,None]; m/=np.abs(m).max()/.8; sf.write(D+'musica.wav',m.astype(np.float32),SR); print('ok',[(x,round(float(20*np.log10(rms(m,x,x+1))),1)) for x in (1,4,6.3,9,12,14,15.5,18,20,23,27,29,30.1,30.7,32,34,37,41,43.5,45.8,48,50.2,53,55,57.8,60,63.2,65.3,68.4)])
