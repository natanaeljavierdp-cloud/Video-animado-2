"""Guardia viva de cada pueblo para la fila de los ocho, y armas en alto para la pregunta final"""
from combate import *
import guion as G
# base de cada uno: mano del arma R/D, mano izquierda L, escudo N/DL, giro, altura, pies (l,r), periodo, gesto propio (dR,dD,dL)
B=dict(
 taino=dict(R=(-.30,-.40,1.12),D=(.42,-.55,.72),L=(.34,-.36,1.08),DL=(0,-.4,1),yaw=16,h=-.13,l=(.17,-.20,24),r=(-.20,.16,-22),P=1.55,g=.12,dR=(-.10,.10,.24),dD=(-.7,.3,.3),dL=(.04,-.06,.10)),
 azteca=dict(R=(-.46,-.10,1.34),D=(-.22,.10,1),L=(.22,-.42,1.20),N=(.10,-1,.05),DL=(-.7,0,.7),yaw=-12,h=-.12,l=(.20,-.14,12),r=(-.20,.14,-28),P=1.9,g=.12,dR=(.0,-.12,.10),dD=(.1,-.5,0),dL=(-.06,-.06,.12)),
 maya=dict(R=(-.40,-.22,1.22),D=(-.06,-.16,1),L=(.16,-.48,1.20),N=(-.05,-1,.08),DL=(-.8,0,.6),yaw=10,h=-.15,l=(.18,-.20,20),r=(-.22,.16,-24),P=1.75,g=.78,dR=(.02,-.14,.10),dD=(.05,-.30,0),dL=(-.04,-.02,.10)),
 inca=dict(R=(-.44,-.26,1.22),D=(-.25,-.25,1),L=(.28,-.42,1.16),N=(.15,-1,0),DL=(-.5,0,.85),yaw=-8,h=-.11,l=(.19,-.08,14),r=(-.21,.12,-18),P=2.05,g=.12,dR=(-.02,.10,.26),dD=(.1,.45,0),dL=(0,-.05,.06)),
 guarani=dict(R=(-.30,-.34,1.06),D=(.3,-.6,.6),L=(.40,-.36,1.20),DL=(.14,-.12,1),yaw=-14,h=-.12,l=(.17,-.18,18),r=(-.19,.14,-26),P=1.65,g=.1,dR=(.30,-.02,.16),dD=(0,0,0),dL=(.0,-.10,.14)),
 mapuche=dict(R=(-.40,-.36,1.42),D=(-.03,-.03,1),L=(.36,-.26,1.06),DL=(-.2,-.6,.7),yaw=-10,h=-.09,l=(.18,-.04,16),r=(-.20,.08,-18),P=2.2,g=1.28,dR=(.0,.0,.12),dD=(0,0,0),dL=(.03,-.08,.10)),
 caribe=dict(R=(-.44,-.24,1.16),D=(-.36,-.36,.86),L=(.42,-.12,1.02),DL=(0,-.3,1),yaw=14,h=-.12,l=(.20,-.16,22),r=(-.20,.14,-20),P=1.45,g=.12,dR=(.22,-.22,.14),dD=(.8,-.4,0),dL=(.06,.06,.04)),
 vikingo=dict(R=(-.42,-.04,1.62),D=(-.10,.30,.95),L=(.14,-.52,1.18),N=(-.05,-1,.06),DL=(-.8,0,.6),yaw=14,h=-.17,l=(.17,-.34,16),r=(-.20,.30,-42),P=1.35,g=.16,F=(0,-1,0),dR=(.0,-.05,.07),dD=(.0,-.22,0),dL=(-.02,-.05,.05)),
 samurai=dict(R=(-.06,-.44,1.03),D=(.10,-.74,.60),L=(.02,-.30,.86),yaw=-6,h=-.17,l=(.17,.24,38),r=(-.17,-.34,-6),P=1.6,g=.27,F=(0,-.6,-.75),lg=1,ls=-.17,dR=(.01,-.03,.05),dD=(-.02,.06,.10),dL=(0,0,0)),
 muisca=dict(R=(-.40,-.30,1.14),D=(-.08,-.26,1),L=(.24,-.46,1.20),N=(.10,-1,.03),DL=(-.6,0,.8),yaw=8,h=-.12,l=(.18,-.18,18),r=(-.20,.14,-22),P=1.85,g=.85,dR=(-.04,-.04,.14),dD=(-.10,.25,0),dL=(-.02,-.04,.08)))
ALTO=dict(taino=((-.30,-.16,1.88),(-.16,-.10,1)),azteca=((-.34,-.12,1.90),(-.20,-.05,1)),maya=((-.34,-.16,1.86),(-.10,-.06,1)),inca=((-.32,-.14,1.90),(-.14,-.08,1)),guarani=((-.36,-.30,1.10),(.3,-.6,.6)),mapuche=((-.36,-.18,1.84),(-.05,-.05,1)),caribe=((-.46,-.14,1.84),(-.75,-.06,.8)),muisca=((-.34,-.16,1.86),(-.09,-.06,1)))
def guardia(n,t0,x,y,cam,dur,alza=None,giro=0.,lim=62):
    """Coreo desde t0 (video). cam: pista de camara para la mirada; alza: instante (video) en que levanta el arma"""
    b=B[n]; i=list(B).index(n); P=b['P']; f=i*1.37; T=np.arange(-.6,dur+1.2,.08); V=lambda q:np.array(q,float); C={}
    s1=np.sin(2*pi*T/P+f); s2=np.sin(2*pi*T/(P*2)+f*1.7); s3=np.sin(2*pi*T/(P*1.31)+f*.6)
    ac=np.zeros_like(T); ta=[.55+.33*i%1.9+k*(2.9+.23*i) for k in range(int(dur/2.9)+1)]
    for a in ta: ac+=np.exp(-((T-a)/.30)**4)
    up=np.zeros_like(T); pre=np.zeros_like(T); bb=np.zeros_like(T)
    if alza is not None:
        d=T-(alza-t0); up=np.array([float(sm(q,-.02,.26)) for q in d]); pre=np.exp(-((d+.17)/.14)**2); bb=np.where(d>.26,np.exp(-np.maximum(d-.26,0)*4)*np.sin(np.maximum(d-.26,0)*11),0); ac*=1-np.array([float(sm(q,-.8,-.4)) for q in d])
        ac+=.0*up; bm=up*np.maximum(0,np.sin(np.maximum(d-.7,0)*2*pi/1.15))**2   # empuje repetido del arma en alto
    else: bm=0*T
    q=1-up; K=lambda A:{float(a):tuple(v) for a,v in zip(T,A)}; o=lambda *c:np.stack(c,1)
    C['pos']=K(o(.030*s2,-.02+.018*s1*q-.05*up)); C['h']={float(a):float(v) for a,v in zip(T,b['h']+.020*s1*(1-.5*up)-.03*ac-.09*pre+.075*up+.025*bb+.018*bm)}
    C['yaw']={float(a):float(v) for a,v in zip(T,(b['yaw']*(1-.55*up)+giro+4.5*s2*q))}; C['pel']=K(o(4+2*s1*q+6*pre-6*up,2.0*s2,0*T)); C['sp']=K(o(6+2.5*s1+3*ac+10*pre-15*up-2*bb,2.5*s2,-5*s3*q-8*ac))
    if b.get('lg'): C['lg']={0.:1.}; C['ls']={0.:b['ls']}
    if b.get('F'): C['F']={0.:b['F']}
    aR,aD=ALTO.get(n,ALTO['taino']); Ru,Du=V(aR),V(aD); m=lambda u:u[:,None]
    R0=V(b['R'])+m(s1)*V((.012,-.02,.022))+m(s3)*V((-.012,.012,.010))+m(ac)*V(b['dR']); D0=V(b['D'])+m(s3)*V((.06,.06,0))+m(ac)*V(b['dD'])
    pt=V((0,.06,-.10)) if n!='guarani' else V((0,0,0)); C['R']=K(R0*m(q)+Ru*m(up)+m(pre)*pt+m(bb)*V((0,0,.05))+m(bm)*V((0,-.02,.045))*(n!='guarani')); C['D']=K(D0*m(q)+(Du+m(s3)*V((.03,.04,0)))*m(up))
    Lb=V(b['L']); Lu=V((.36,-.18,1.86)) if n=='guarani' else Lb+V((.05,.02,.02)); C['L']=K((Lb+m(s2)*V((.012,-.014,.012))+m(s1)*V((0,-.012,.018))+m(ac)*V(b['dL']))*m(q)+Lu*m(up)+(m(bb)*V((0,0,.05))+m(bm)*V((0,-.02,.045)))*(n=='guarani'))
    C['DL']={0.:b.get('DL',(0,0,1))}; C['N']={0.:b.get('N',(0,-1,0))}; C['G']={}
    for a in np.arange(-.6,dur+1.2,.25): p=cam(t0+a)[0]; C['G'][float(a)]=(float(np.clip(degrees(atan2(p[0]-x,-(p[1]-y))),-lim,lim)),0.)
    C['PR']=K(V((-.7,.4,-.5))*m(q)+V((-.8,.1,.1))*m(up)); C['PL']=K(V((.8,.3,-.6))*m(q)+(V((.8,.1,.1)) if n=='guarani' else V((.8,.3,-.6)))*m(up))
    pies={}
    for j,k in enumerate('lr'):   # pasos cortos en el sitio, alternados
        fx,fy,fa=b[k]; cg,sg_=cos(radians(giro)),sin(radians(giro)); vx=lambda e:(fx+(.05 if k=='l' else -.05)*e*.6,fy-.07*e); rg_=lambda e:(vx(e)[0]*cg-vx(e)[1]*sg_,vx(e)[0]*sg_+vx(e)[1]*cg); L=[]; a=-1.; e=0; tn=.5+.9*j+.31*i%1.1; lm_=(alza-t0-.35) if alza is not None else 1e9
        while tn<dur and tn<lm_-.3: L.append((a,tn,*rg_(e),fa+giro)); a=tn+.27; e=1-e; tn+=P*1.5+.2*((i*3+len(L))%3)
        L.append((a,99.,*rg_(e),fa+giro)); pies[k]=L
    return Coreo(C,pies,-.35,dur,(-.4,.2,1.),g=b['g'],vivo=.6)
