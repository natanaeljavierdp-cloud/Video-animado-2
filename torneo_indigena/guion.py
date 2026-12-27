"""Tiempos (voz), camaras y ambiente de cada escena. Sin bpy: lo usan el render y la composicion"""
import json, numpy as np
from math import *
# version 2: pausas de medio segundo antes del pueblo siguiente cuando la presentacion es corta (tiempos de la voz original)
PAUSA=[(24.36,.5),(31.44,.5),(34.02,.5),(36.62,.5),(39.88,.5),(42.38,.5)]
def nt(t): return round(t+sum(p for a,p in PAUSA if t>=a-1e-6),4)
W=[(a,nt(b),nt(c-1e-3)+1e-3) for a,b,c in json.load(open('/home/user/w/words.json'))]
TF=69.0; FPS=24
ORD=['taino','azteca','maya','inca','guarani','mapuche','caribe','muisca']
T0=dict(taino=18.04,azteca=22.24,maya=24.36,inca=28.26,guarani=31.44,mapuche=34.02,caribe=36.62,muisca=39.88); T0={k:nt(v) for k,v in T0.items()}   # entra el lugar
TN=dict(taino=18.52,azteca=22.66,maya=24.86,inca=28.76,guarani=31.82,mapuche=34.40,caribe=37.08,muisca=40.38); TN={k:nt(v) for k,v in TN.items()}   # suena el nombre
T_ROTO=7.84; T_FILA=45.46; T_CUADRO=57.58; T_FINAL=60.92; T_LOGO=66.50; T_EJ=53.62; T_ALZA=62.25   # T_ALZA: los ocho levantan las armas
FIN={k:v for k,v in zip(ORD,[T0[k] for k in ORD[1:]]+[T_FILA])}
ESC=[('duelo',0.,T_ROTO),('america',T_ROTO,T0['taino'])]+[(k,T0[k],FIN[k]) for k in ORD]+[('fila',T_FILA,T_CUADRO),('cuadro',T_CUADRO,T_FINAL),('final',T_FINAL,TF)]
def sm(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def back(x,s=1.9): x=min(max(x,0),1)-1; return 1+x*x*((s+1)*x+s)
def outc(x): x=min(max(x,0),1); return 1-(1-x)**3
def esc(t):
    for n,a,b in ESC:
        if a<=t<b: return n,a,b
    return ESC[-1]
class Pista:
    """camara por puntos clave con velocidad continua (Hermite, tangentes tipo pchip)"""
    def __init__(s,K):
        s.t=np.array([k[0] for k in K],float); s.v=np.array([[*k[1],*k[2],k[3],k[4] if len(k)>4 else 0] for k in K],float); h=np.diff(s.t); d=np.diff(s.v,axis=0)/h[:,None]; m=np.zeros_like(s.v)
        for i in range(1,len(s.t)-1): 
            a,b=d[i-1],d[i]; w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; ok=a*b>0; m[i][ok]=(w1+w2)/(w1/a[ok]+w2/b[ok])
        m[0]=d[0]*1.0; m[-1]=d[-1]*.55 if len(d)>1 else d[-1]; s.m=m
    def __call__(s,t):
        t=float(np.clip(t,s.t[0]-.2,s.t[-1])); i=int(np.clip(np.searchsorted(s.t,t)-1,0,len(s.t)-2)); h=s.t[i+1]-s.t[i]; u=(t-s.t[i])/h
        if u<0: v=s.v[0]+s.m[0]*(t-s.t[0])
        else: v=(2*u**3-3*u*u+1)*s.v[i]+(u**3-2*u*u+u)*h*s.m[i]+(-2*u**3+3*u*u)*s.v[i+1]+(u**3-u*u)*h*s.m[i+1]
        return v[:3],v[3:6],float(v[6]),float(v[7])
def _p(n,*K): t0=T0[n]; return Pista([(t0+k[0],)+tuple(k[1:]) for k in K])
D=lambda n:FIN[n]-T0[n]
# (tiempo, posicion, mira, campo de vision, alabeo)
COMB=json.load(open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/combate.json')) if __import__('os').path.exists(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/combate.json') else {}
TH={n:T0[n]+COMB[n]['HV'] for n in ORD} if COMB else {n:TN[n]+1.4 for n in ORD}   # golpe final: aparece el nombre grande
class Sigue:
    """acompana al guerrero, empuja y vibra un instante en el golpe final"""
    def __init__(s,n,*K):
        s.n=n; s.b=_p(n,*K); q=COMB.get(n)
        if q: s.tt=np.array(q['t']); P=np.array(q['p']); s.P=P-P[-1]*[1,1,0]; s.P[:,2]=np.maximum(P[:,2]-.05,0)
    def __call__(s,t):
        p,g,f,r=s.b(t); n=s.n; v=t-T0[n]
        if hasattr(s,'tt'): o=np.array([np.interp(v,s.tt,s.P[:,k]) for k in range(3)]); k_=1-.12*float(sm(v,.2,.6)); p=np.array([g[0]+(p[0]-g[0])*k_,g[1]+(p[1]-g[1])*k_,p[2]]); p=p+o*[.72,.80,.10]; g=g+o*[.90,.85,.42]
        for th,k in ((TH[n]-T0[n],1.),)+tuple((a,b) for a,b in COMB.get(n,{}).get('golpes',[])):
            d=v-th
            if 0<=d<.5: e=k*exp(-d*9)*min(1,d*40); p=p+e*np.array([.016*sin(d*52),0,.020*sin(d*45+1)]); g=g+e*np.array([.022*sin(d*48+2),0,.034*sin(d*43)]); r+=e*.7*sin(d*41)
        c=1+.075*float(sm(v,.3,1.)); p=g+(p-g)*[c,c,1.]
        return p,g,f,r
S_=Sigue
CAM=dict(
 taino=S_('taino',(0,(12,-15,9),(-1,9,1.4),60,-4),(.26,(6,-9.4,4.0),(-.4,3,1.2),56,-2),(.58,(2.7,-5.7,1.5),(0,0,1.10),50,-1),(1.5,(1.7,-5.1,1.15),(0,0,1.08),50,0),(2.35,(.5,-4.85,1.0),(.02,0,1.03),50,0),(D('taino')+.2,(-.9,-4.5,1.12),(.02,0,1.02),50,0)),
 azteca=S_('azteca',(0,(-1.2,-19,10),(0,40,7),62,0),(.22,(-.9,-10,4),(0,14,3.6),58,0),(.48,(-.9,-5.7,1.4),(0,0,1.18),51,0),(1.1,(-.2,-5.1,1.0),(0,0,1.10),51,0),(1.62,(.3,-4.75,.86),(0,0,1.10),51,0),(D('azteca')+.2,(.55,-4.85,.90),(0,0,1.10),51,0)),
 maya=S_('maya',(0,(-7,-12,13),(2,30,6),62,4),(.26,(-4.4,-8.2,5),(.5,8,2.4),58,2),(.56,(-2.5,-5.6,1.7),(0,0,1.18),52,0),(1.4,(-1.3,-5.2,1.2),(.05,0,1.12),52,0),(2.0,(.0,-5.1,1.05),(.25,0,1.02),52,0),(2.6,(.5,-4.75,.95),(0,0,.98),50,0),(D('maya')+.2,(1.1,-4.55,.95),(-.05,0,.96),49,0)),
 inca=S_('inca',(0,(16,-9,11),(0,16,3),62,-5),(.26,(7.5,-7.6,5),(0,5,1.8),58,-2),(.58,(3.3,-5.2,1.9),(0,0,1.10),51,-1),(1.2,(2.0,-5.1,1.4),(0,0,1.10),51,0),(2.05,(.5,-4.9,.95),(0,0,1.06),51,0),(D('inca')+.2,(-.7,-4.45,1.0),(0,0,1.05),50,0)),
 guarani=S_('guarani',(0,(-7,-10,7),(1,14,1.6),62,4),(.22,(-3.4,-7.2,2.8),(.1,3,1.1),56,2),(.46,(-1.4,-5.4,1.1),(.1,0,.92),50,0),(1.0,(-.5,-5.0,.92),(.14,0,.98),50,0),(1.75,(-.2,-4.7,.90),(.20,0,.96),50,0),(2.1,(-.1,-4.45,.95),(.06,0,.92),49,0),(D('guarani')+.2,(.25,-4.15,1.0),(.04,0,.92),48,0)),
 mapuche=S_('mapuche',(0,(4.5,-22,4.5),(1,34,9),62,0),(.22,(3.2,-11.5,2.6),(.5,12,3.6),58,0),(.46,(2.3,-6.2,1.35),(0,0,1.22),52,0),(1.1,(1.5,-5.3,1.05),(0,0,1.16),52,0),(1.72,(.6,-4.9,.90),(0,0,1.14),52,0),(D('mapuche')+.2,(-.4,-4.5,.95),(0,0,1.10),51,0)),
 caribe=S_('caribe',(0,(-12,-11,2.4),(.5,14,3.6),62,4),(.22,(-6.4,-8.4,1.7),(0,4,1.9),58,2),(.46,(-3.0,-5.8,1.15),(-.05,0,1.24),53,0),(1.1,(-1.6,-5.2,.95),(0,0,1.12),52,0),(2.0,(.3,-5.0,.88),(0,0,1.08),51,0),(D('caribe')+.2,(1.0,-4.85,.95),(0,0,1.06),50,0)),
 muisca=S_('muisca',(0,(-6.5,-14,9.5),(2,20,1.4),62,3),(.26,(-3.8,-8.4,3.8),(.4,7,1.4),57,1),(.56,(-1.6,-5.6,1.5),(0,0,1.14),51,0),(1.15,(.2,-5.2,1.15),(-.12,0,1.10),51,0),(1.95,(1.0,-4.85,1.0),(0,0,1.08),51,0),(D('muisca')+.2,(.2,-4.4,1.05),(0,0,1.06),50,0)),
)
CAM['duelo']=Pista([(0,(2.9,-5.4,.75),(0,0,1.25),52,-3),(1.7,(.9,-4.3,1.15),(-.15,0,1.35),50,0),(2.35,(.45,-2.2,1.62),(-.55,0,1.54),46,1),(2.95,(-.35,-2.2,1.62),(.50,0,1.56),46,0),(4.2,(-.5,-3.7,1.5),(-.03,0,1.46),52,-1),(6.6,(-.15,-3.45,1.44),(-.02,0,1.46),53,0),(T_ROTO+1.5,(.2,-3.0,1.5),(-.02,0,1.5),54,1.5)])
# plaza: fila de los ocho (x), y final en dos gradas
XF=[(i-3.5)*1.10 for i in range(8)]
CAM['fila']=Pista([(T_FILA,(-6.4,-3.9,1.15),(-3.7,0,1.35),56,-3),(T_FILA+.5,(-5.5,-4.0,1.3),(-3.1,0,1.34),56,-2),(49.1,(3.9,-4.1,1.5),(2.1,0,1.34),56,1),(50.5,(3.4,-8.0,2.6),(.6,1,1.4),58,1),(52.9,(.5,-13.6,4.8),(0,1,1.2),60,0),(55.4,(-.7,-14.6,7.8),(0,4.4,.6),60,0),(T_CUADRO+.2,(-1.4,-13.9,9.6),(0,5.4,.4),60,-1)])
CAM['final']=Pista([(T_FINAL,(3.4,-9.6,1.2),(0,1,2.0),58,2),(62.1,(1.2,-10.3,1.6),(0,.8,1.62),58,0),(65.4,(-.7,-9.8,1.85),(0,.8,1.60),58,0),(T_LOGO,(-.3,-9.6,2.0),(0,.8,1.62),58,0),(TF+.1,(0,-9.8,2.4),(0,1.,2.3),58,0)])
def FILAF(i): k=i%4; return ((k-1.5)*1.36 if i<4 else (k-1.5)*1.36, 0. if i<4 else 2.1, 0. if i<4 else .95)
# America: (lat, lon, altura) en unidades de la esfera de radio 100
def dirs(az,el): a,e=radians(az),radians(el); return np.array([sin(a)*cos(e),cos(a)*cos(e),sin(e)])   # az desde +Y hacia +X
# ambiente: sol, luces, cielo, agua, niebla
def A(**k):
    d=dict(sol=(35,34),sc=(1.5,1.32,1.05),amb=(.17,.19,.22),cielo=(.24,.29,.36),rel=(.62,.59,.54),relaz=205,hdri='DaySkyHDRI026A',hexp=1.,fog=(.62,.72,.84),dens=.0016,hf=90.,niebla0=0.,agua=None,exp=1.,sat=1.06,bruma=0.,god=.45,suelo=(.10,.08,.06),sombra=(.40,.47,.60)); d.update(k); return d
AG=lambda **k:dict(dict(z=-.3,abs=(.55,.13,.085),col=(.03,.36,.38),amp=.05,esc=5.,esp=1.,orilla=.35,olas=0.,vel=1.),**k)
AMB=dict(
 taino=A(hdri='DaySkyHDRI026A',sol=(38,42),agua=AG(z=-.24,abs=(.50,.055,.045),col=(.0,.56,.60),amp=.045,olas=1.),fog=(.58,.76,.90),dens=.0010,sc=(1.7,1.52,1.25),god=.30,sat=1.12),
 azteca=A(hdri='DaySkyHDRI063A',hexp=.72,exp=.93,sat=1.14,sol=(-32,30),sc=(1.6,1.32,.98),agua=AG(z=-1.1,abs=(.55,.24,.20),col=(.05,.20,.20),amp=.028,esc=4.),fog=(.70,.74,.80),dens=.0011),
 maya=A(hdri='DaySkyHDRI070A',sol=(-62,50),sc=(1.72,1.45,1.05),sat=1.12,sombra=(.46,.50,.54),fog=(.70,.76,.74),dens=.0036,hf=26.,bruma=.55,god=.8),
 inca=A(hdri='DaySkyHDRI057A',exp=1.12,sat=1.12,sol=(-40,42),sc=(1.75,1.52,1.18),fog=(.66,.74,.84),dens=.0006,hf=160.,bruma=.35),
 guarani=A(hdri='DaySkyHDRI046A',sol=(-58,42),sc=(1.9,1.5,1.0),amb=(.21,.21,.20),exp=1.08,sat=1.08,fog=(.76,.78,.72),dens=.0028,hf=34.,bruma=.40,god=.7,agua=AG(z=-1.3,abs=(.9,1.1,1.6),col=(.20,.125,.06),amp=.03,esc=4.)),
 mapuche=A(hdri='DaySkyHDRI048A',hexp=.80,sat=1.10,sol=(-46,38),sc=(1.42,1.32,1.12),fog=(.64,.74,.84),dens=.0009,agua=AG(z=-2.2,abs=(.6,.20,.12),col=(.03,.16,.24),amp=.03,esc=5.)),
 caribe=A(hdri='DaySkyHDRI009A',hexp=.78,sat=1.10,sol=(44,40),sc=(1.5,1.36,1.10),fog=(.58,.72,.82),dens=.0014,agua=AG(z=-1.5,abs=(.45,.12,.085),col=(.02,.26,.32),amp=.20,esc=11.,olas=1.6,orilla=.8)),
 muisca=A(hdri='DaySkyHDRI068A',sol=(24,38),sc=(1.55,1.38,1.12),amb=(.21,.22,.24),exp=1.12,fog=(.74,.80,.84),dens=.0026,hf=40.,bruma=.6,agua=AG(z=-3.,abs=(.7,.35,.28),col=(.04,.13,.14),amp=.012,esc=3.),sat=1.10,god=.5),
)
AMB['fila']=A(hdri='MorningSkyHDRI007A',sol=(16,15),sc=(1.75,1.28,.82),amb=(.20,.19,.22),rel=(.80,.66,.52),relaz=200,fog=(.80,.70,.68),dens=.0011,hf=60.,bruma=.75,god=.45,hexp=.42,sat=1.08,sombra=(.44,.44,.58))
AMB['final']=dict(AMB['fila'],sol=(8,15))

def via(n,x,y,r=8.,zm=42):
    """libre del paso de la camara"""
    k=np.ones(np.shape(x),bool)
    if n not in T0: return k
    for t in np.linspace(T0[n],T0[n]+1.6,24):
        p=CAM[n](t)[0]
        if p[2]<zm: k&=np.hypot(x-p[0],y-p[1])>r
    return k
def camara(t):
    n,a,b=esc(t); return CAM[n](t) if n in CAM else None
