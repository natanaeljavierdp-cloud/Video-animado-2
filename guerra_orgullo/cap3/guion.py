"""Capitulo 3 - guion maestro: tiempos de la voz, alturas de cada pais y camaras. Puro numpy: lo comparten render, composicion y audio"""
import json, os, sys, numpy as np
from math import *
FPS=24; W=json.load(open(os.environ.get('W3','/tmp/w3/w_cut.json'))); w=lambda i:W[i][1]; fin=lambda i:W[i][2]
ORD=['do','pr','pa','cu','hn','gt','ni']; CARRIL=dict(hn=0,pr=1,gt=2,do=3,pa=4,ni=5,cu=6)
BANDAS=dict(do=('#0a3c9a','#f4f0ea','#d8101c'),pr=('#e01424','#f4f0ea','#0f52c8'),pa=('#d8101c','#f4f0ea','#0a4ab0'),cu=('#0a34a0','#f4f0ea','#d0101c'),hn=('#06a6dc','#f4f0ea','#06a6dc'),gt=('#4aa4ea','#f4f0ea','#4aa4ea'),ni=('#0a56c8','#f4f0ea','#0a56c8'))
RISE,RUN,Y0,NP,LW=.34,.44,-10.,100,3.0
ZT=NP*RISE; YT=Y0+NP*RUN; PW,PH=4.6,12.5; HDO,WDO=9.6,8.2; DOLA=.017
NUB=os.environ.get('NUBES','/tmp/w3/nubes/'); NNUB=6; NAS=.5; KNUB=1.0
YS=lambda s:Y0+(s-.42)*RUN; ZS=lambda s:s*RISE; XC=lambda c:(CARRIL[c]-3)*LW
def sm(x,a=0.,b=1.): x=min(max((x-a)/(b-a),0),1); return x*x*(3-2*x)
def sm5(x,a=0.,b=1.): x=min(max((x-a)/(b-a),0),1); return x**3*(x*(6*x-15)+10)
def lin(x,a,b): return min(max((x-a)/(b-a),0),1)
def outc(x): x=min(max(x,0),1); return 1-(1-x)**3
def back(x,c=1.70158): x=min(max(x,0),1); return 1+(c+1)*(x-1)**3+c*(x-1)**2
V=lambda *a:np.array(a,float)
# ---- cortes de escena
T2=w(10)-.10; T3=w(13)-.05; T4=w(15)-.10; T4b=w(23)-.12; TSUBE=w(23)-.05; T5=w(34)-.12; T6=w(45)-.03; T7=w(53)-.05; T8=w(61)-.08; T9=w(65)-.05; T9b=w(69)-.05; T10=w(75)-.05; T10b=w(82)-.05; T11=w(88)-.06; T11b=w(92)-.03; T12=w(101)-.06; T12b=w(104)-.28; T13=w(116)-.12; T13b=w(122)+.55; T14=w(130)-.08; T14b=w(135)-.05; T15=w(140)-.08; T15b=w(145)-.10; T15c=w(155)-.10; TV=fin(161)+.10; T16=TV; TF=round((T16+2.6)*24)/24
CORTES=[0,T2,T3,T4,T4b,T5,T6,T7,T8,T9,T9b,T10,T10b,T11,T11b,T12,T12b,T13,T13b,T14,T14b,T15,T15b,T15c,T16]
ESC=['1','2','3','4','4b','5','6','7','8','9','9b','10','10b','11','11b','12','12b','13','13b','14','14b','15','15b','15c','16']
def esc(t):
    k=int(np.searchsorted(CORTES,t+1e-6,side='right'))-1; return ESC[k],CORTES[k],(CORTES+[TF])[k+1]
# ---- escalones de cada pais: tramos (t0,t1,s0,s1)
BASE=dict(do=86,pr=57,pa=41,cu=28,hn=1,gt=1,ni=1)
SUB_=dict(do=[(T7+.55,T7+1.15,1)],pr=[(T8,T9,2),(T9,T10-.15,7)],pa=[(T8,T9,2),(T10,T11-.1,9)],cu=[(T8,T9,2),(T11,T12,4)],hn=[(T13b+.35,T13b+.95,1),(T14b+.95,T14b+1.5,1),(T15b,TV,2)],gt=[(T15b,TV,2)],ni=[(T15b,TV,2)])
for c,n in(('pr',2),('pa',2),('cu',2)): SUB_[c].append((T15b,TV,n))
def niv(c,t):
    s=BASE[c]
    for a,b,n in SUB_[c]: s+=n*lin(t,a,b)
    return s
# las tres nuevas: bajan la gradita, cruzan y pisan el primer escalon
TNOM=dict(hn=w(104),gt=w(105),ni=w(107))
def nubes():
    """(centro, ancho, sprite, espejo)"""
    rg=np.random.RandomState(12); o=[]
    for i in range(46):   # mar de nubes alrededor
        a=rg.uniform(0,2*pi); r=rg.uniform(72,190); o.append(((r*cos(a),r*sin(a)+10,rg.uniform(-26,-4)+r*.03),rg.uniform(46,90),rg.randint(NNUB),rg.choice([-1,1])))
    for i in range(26):   # banco bajo la cima
        a=rg.uniform(0,2*pi); o.append(((36*cos(a)*rg.uniform(.75,1.35),YT+22+26*sin(a)*rg.uniform(.8,1.3),ZT-rg.uniform(7,15)),rg.uniform(20,38),rg.randint(NNUB),rg.choice([-1,1])))
    for i in range(18):   # a los lados de la escalera
        s=rg.uniform(46,98); sg=rg.choice([-1,1]); o.append(((sg*rg.uniform(19,30),YS(s)+rg.uniform(-4,4),ZS(s)-rg.uniform(1,7)),rg.uniform(12,24),rg.randint(NNUB),sg))
    for i in range(10): a=radians(rg.uniform(20,160)); o.append(((230*cos(a),230*sin(a),rg.uniform(30,95)),rg.uniform(90,150),rg.randint(NNUB),rg.choice([-1,1])))
    return o
ADO=46.; DDO=15.; AZP=0.
CIELO=-110.; SOLES=dict(arena=(-118,50,5.2),alto=(-133,22,3.6),bajo=(-128,46,4.4)); SOL=SOLES['alto'][:2]; KSOL=3.6; KCIELO=.80; EXPO=-.05
def zona(x):
    for a,c in((-118,'hn'),(-90,'gt'),(-62,'ni')):
        if abs((x-a+180)%360-180)<14: return c
# ---- camaras: cada toma devuelve pos, mira, fov, giro, foco, f
def mz(a,b,k): return V(*a)*(1-k)+V(*b)*k
def cam(t):
    e,a,b=esc(t); k=lin(t,a,b); u=t-a; h=V(.05*sin(t*1.3),.04*sin(t*1.7+1),.04*sin(t*1.1+2)); ks=sm(k)
    if e=='1': k1=sm(t,0,b); p=mz((-.6,-18.5,1.25),(.5,-14.2,1.5),k1); q=mz((0,0,5.2),(0,0,4.6),k1); return p+h,q,50,0,13.,5.6
    if e=='2':
        r=sm5(t,a+.05,a+.62); az=radians(-90+(ADO+90)*r); az0=radians(100); p=mz((0,-8,2.0),(3.0,9.5,3.6),sm5(t,a,a+.9)); d0=V(0,1,.10); A=radians(100-(100-ADO)*r); d=V(cos(A),sin(A),.12+.10*r); push=.9*max(u-.6,0); f=52-12*sm5(t,a+.3,a+1.0); return p+d*push+h,p+d*30,f,3*sin(pi*r),22 if r>.5 else 12.,8
    if e=='3': return mz((0,-19.5,3.0),(0,-18.3,2.8),k)+h*.4,V(0,0,5.4),52,-1.5+1.5*k,18,8
    if e=='4': p=mz((-4.5,-21.5,1.7),(-1.5,-20.0,2.5),ks); return p+h,mz((0,-2,2.6),(0,1,2.4),ks),60,0,17,8
    if e=='4b': k2=sm(k)*.6+k*.4; p=V(-3+8*k2,-22-21*k2**1.6,2.6+30*k2); q=mz((0,-4,4),(0,14,18.5),sm(k)); return p+h,q,54+14*k2,0,40,11
    if e=='5': s=sm(k)*.55+k*.45; n=2+80*s; p=V(-3.2+4.2*s+.8*sin(k*5),YS(n)-7.5+2*s,ZS(n)+1.55+.8*sin(k*4)); q=V(0,p[1]+14,p[2]+8.6-1.0*s); return p+h,q,62-6*s,4*sin(k*6.3),14,8
    if e=='6':
        s=niv('do',t); k1=outc(lin(u,0,1.0)); p=mz((-1.6,YS(s)-10.5,ZS(s)-.6),(1.8,YS(s)-15.5,ZS(s)-1.0),k1)+V(1.4*sm(u,1.0,b-a),0,0); q=V(3.3,YS(s),ZS(s)+3.7); return p+h,q,60,0,15,8
    if e=='7': s=niv('do',t); p=mz((5.8,YS(s)-14.0,ZS(s)+1.6),(4.0,YS(s)-16,ZS(s)-.6),ks); return p+h,V(3.3,YS(s),ZS(s)+3.2),63,0,14,8
    if e=='8': s=80-58*(.45*k+.55*sm(k)); p=V(-4.6+6.2*sm(k),YS(s)+6.5,ZS(s)+10.5-1.5*k); q=V(-2.6+4.0*sm(k),YS(s)-9.5,ZS(s)-2.5); return p+h,q,60,-5+10*k,12,8
    def P(c,dx,dy,dz,qx=0,qz=2.6):
        s=niv(c,t)
        if e in('9b','10b','11b'): s=.35*s+.65*niv(c,(a+b)/2)
        return V(XC(c)+dx,YS(s)+dy,ZS(s)+dz),V(XC(c)+qx,YS(s),ZS(s)+qz)
    if e=='9': p0,q=P('pr',5.0-1.3*ks,4.2-.2*ks,5.5-.4*ks,.35,2.6); return p0+h,q+V(0,.9,0),62,0,6.0,4
    if e=='9b': p0,q=P('pr',-1.5+.6*ks,-10.4-.9*ks,1.1+.3*ks,-.75,2.35); return p0+h,q,60,0,9.6,5.6
    if e=='10': p0,q=P('pa',-5.0+1.3*ks,4.4-.3*ks,5.6-.4*ks,.1,2.6); return p0+h,q+V(0,-.9,0),62,0,6.2,4
    if e=='10b': p0,q=P('pa',2.7-.7*ks,-10.4-.9*ks,1.1+.3*ks,1.65,2.35); return p0+h,q,58,0,9.6,5.6
    if e=='11': p0,q=P('cu',-1.2+1.0*ks,-8.2-.4*ks,1.0+.4*ks,-.2,3.3); return p0+h,q,50,0,8.3,5.6
    if e=='11b': p0,q=P('cu',-4.4+.7*ks,-10.4-.6*ks,1.2+.2*ks,-1.35,2.5); return p0+h,q,62,0,9.2,5.6
    if e=='12': p=mz((3.4,-9.0,3.6),(1.0,-10.0,4.0),ks); return p+h,V(0,-24,4.6),60,0,11.5,5.6
    if e=='12b': x=float(np.interp(t,[a,TNOM['hn']+.18,TNOM['gt']-.02,TNOM['gt']+.18,TNOM['ni']-.02,TNOM['ni']+.30],[-8.6,-8.0,-2.4,-1.9,6.8,7.2])); m=sm5(t,TNOM['ni']+.35,TNOM['ni']+1.5); p=mz((x*.92,-20.5,1.9),(-1.2,-36.5+1.0*k,13.6),m); q=mz((x,-9.4,3.0),(-1.4,-7.5,4.6),m); return p+h,q,54+10*m,0,11.+18*m,5.6
    if e=='13': k1=sm(k); p=mz(TEL+V(.10,-.50,.40),TEL+V(.03,-.40,.27),k1); return p+h*.1,TEL+V(.02,.16,.085+.03*k1),56,0,float(np.linalg.norm(p-TEL)),5.6
    if e=='13b': p=mz((-12.2,-19.0,3.0),(-9.6,-17.6,2.4),ks); return p+h,V(XC('hn')+.5,YS(2),2.9),50,0,11,5.6
    if e=='14': p=mz((-8,-19.5,5.0),(-6.4,-17.6,4.2),ks); return p+h,V(-6.0,-6.5,4.6),58,0,13,8
    if e=='14b': p=mz((-12.4,-16.4,2.7),(-10.6,-15.4,2.3),sm(k)); return p+h,V(XC('hn')+.2,YS(2.5),2.2-.1*k),48,0,8,5.6
    if e=='15': p=mz((7,-35.5,22),(2,-39,26),ks); return p+h,V(0,11.5,13.3),74,0,52,16
    if e=='15b': s=niv('do',t); p=mz((-4.6,YT+1.6,ZT+10.5),(-5.8,YT+2.4,ZT+13.),ks); return p+h,V(-1.4,15,16+1.5*k),64,0,16,11
    if e=='15c': p=mz((-5,-36,23),(0,-40,27),ks); return p+h,V(0,11.5,13.6+.3*k),74,0,52,16
    p=mz((0,YT-15.5,ZT-1.4),(0,YT-3.5,ZT+4.6),sm(lin(t,a,TF-.4))); return p+h*.3,V(0,YT+14,ZT+8.6),58,0,24,11
TEL=V(-8.6,-15.2,1.34)       # centro del telefono (escena 13)
TENV=w(123)+.05
def sol(e): return SOLES['alto' if e in('5','6','7','8','9','9b','10','10b','11','11b','15b','16') else 'arena' if e in('1','2','3','4') else 'bajo']
# viento por toma: rumbo hacia donde vuelan las banderas para que siempre se lean del derecho
def viento(t):
    p,q,*_=cam(t); d=q-p; return degrees(atan2(-d[0],d[1]))*1.+ -14
if __name__=='__main__':
    print('TF',TF,round(TF*24)); [print(e,round(a,2),round(b,2)) for e,a,b in zip(ESC,CORTES,CORTES[1:]+[TF])]
