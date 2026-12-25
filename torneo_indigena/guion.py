"""Tiempos (voz), camaras y ambiente de cada escena. Sin bpy: lo usan el render y la composicion"""
import json, numpy as np
from math import *
W=[(a,b,c) for a,b,c in json.load(open('/home/user/w/words.json'))]
TF=66.0; FPS=24
ORD=['taino','azteca','maya','inca','guarani','mapuche','caribe','muisca']
T0=dict(taino=18.04,azteca=22.24,maya=24.36,inca=28.26,guarani=31.44,mapuche=34.02,caribe=36.62,muisca=39.88)   # entra el lugar
TN=dict(taino=18.52,azteca=22.66,maya=24.86,inca=28.76,guarani=31.82,mapuche=34.40,caribe=37.08,muisca=40.38)   # suena el nombre
T_ROTO=7.84; T_FILA=42.46; T_CUADRO=54.58; T_FINAL=57.92; T_LOGO=63.50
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
CAM=dict(
 taino=_p('taino',(0,(34,-46,30),(-2,26,0),62,-5),(.55,(20,-24,15),(-2,16,1),62,-4),(1.15,(3.4,-5.6,2.1),(0,.6,1.12),60,-1),(2.2,(1.5,-3.7,1.35),(0,0,1.13),58,0),(D('taino')+.2,(-1.0,-3.35,1.22),(0,0,1.16),57,0)),
 azteca=_p('azteca',(0,(-3,-62,46),(0,70,6),64,0),(.50,(-2,-27,18),(0,50,8),64,0),(1.0,(-.5,-6.4,2.2),(0,6,2.4),62,0),(1.5,(-.15,-4.0,1.05),(0,0,1.28),60,0),(D('azteca')+.2,(.35,-3.3,.85),(0,0,1.32),58,0)),
 maya=_p('maya',(0,(-24,-26,50),(4,62,14),60,6),(.55,(-9,-15,20),(3,44,8),62,4),(1.15,(-3.0,-5.6,2.5),(0,2,1.4),61,1),(2.0,(-1.9,-3.6,1.15),(0,0,1.2),59,0),(D('maya')+.2,(1.35,-3.3,1.05),(0,0,1.2),57,0)),
 inca=_p('inca',(0,(58,20,38),(0,40,8),60,-8),(.55,(26,-6,18),(0,20,4),62,-5),(1.15,(4.6,-4.6,3.2),(0,2,1.3),61,-1),(1.9,(2.1,-3.4,1.7),(0,0,1.15),59,0),(D('inca')+.2,(.3,-3.45,1.05),(0,0,1.2),57,0)),
 guarani=_p('guarani',(0,(-20,-22,36),(3,36,0),62,0),(.50,(-13,-13,13),(1,18,1.5),64,5),(1.05,(-4.9,-5.0,2.0),(0,.8,1.3),62,2),(1.7,(-1.6,-3.6,1.25),(0,0,1.18),59,0),(D('guarani')+.2,(-.1,-3.35,1.1),(0,0,1.18),57,0)),
 mapuche=_p('mapuche',(0,(10,-70,16),(2,60,22),60,0),(.50,(6,-30,6),(1,40,10),62,0),(1.0,(1.6,-6.4,1.2),(0,8,2.2),62,0),(1.55,(.7,-4.0,1.0),(0,0,1.26),59,0),(D('mapuche')+.2,(-.5,-3.4,1.1),(0,0,1.26),57,0)),
 caribe=_p('caribe',(0,(-58,-30,7),(4,40,14),62,7),(.55,(-24,-16,3.2),(1,20,6),64,5),(1.15,(-4.4,-4.6,1.4),(0,1,1.4),62,1),(1.9,(-1.9,-3.4,1.0),(0,0,1.22),59,0),(D('caribe')+.2,(.6,-3.35,1.05),(0,0,1.2),57,0)),
 muisca=_p('muisca',(0,(-30,-24,40),(2,62,-6),60,4),(.55,(-9,-20,14),(3,28,1),62,2),(1.2,(-3.4,-5.4,2.3),(0,1,1.3),61,0),(1.9,(1.6,-3.6,1.3),(0,0,1.18),59,0),(D('muisca')+.2,(-.7,-3.35,1.15),(0,0,1.18),57,0)),
)
CAM['duelo']=Pista([(0,(2.9,-5.4,.75),(0,0,1.25),52,-3),(1.7,(.9,-4.3,1.15),(-.15,0,1.35),50,0),(2.35,(.45,-2.2,1.62),(-.55,0,1.54),46,1),(2.95,(-.35,-2.2,1.62),(.50,0,1.56),46,0),(4.2,(-.5,-3.7,1.5),(-.03,0,1.46),52,-1),(6.6,(-.15,-3.45,1.44),(-.02,0,1.46),53,0),(T_ROTO+1.5,(.2,-3.0,1.5),(-.02,0,1.5),54,1.5)])
# plaza: fila de los ocho (x), y final en dos gradas
XF=[(i-3.5)*1.10 for i in range(8)]
CAM['fila']=Pista([(T_FILA,(-6.4,-3.9,1.15),(-3.7,0,1.35),56,-3),(T_FILA+.5,(-5.5,-4.0,1.3),(-3.1,0,1.34),56,-2),(46.1,(3.9,-4.1,1.5),(2.1,0,1.34),56,1),(47.5,(3.4,-8.0,2.6),(.6,1,1.4),58,1),(49.9,(.5,-13.6,4.8),(0,1,1.2),60,0),(52.4,(-.7,-14.6,7.8),(0,4.4,.6),60,0),(T_CUADRO+.2,(-1.4,-13.9,9.6),(0,5.4,.4),60,-1)])
CAM['final']=Pista([(T_FINAL,(3.4,-9.6,1.2),(0,1,2.0),58,2),(59.1,(1.0,-9.8,1.7),(0,.8,2.05),58,0),(62.4,(-.5,-9.0,1.95),(0,.8,2.05),58,0),(T_LOGO,(-.2,-8.7,2.1),(0,.8,2.1),58,0),(TF+.1,(0,-8.2,2.4),(0,1.,2.3),58,0)])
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
    for t in np.linspace(T0[n],T0[n]+1.6,24):
        p=CAM[n](t)[0]
        if p[2]<zm: k&=np.hypot(x-p[0],y-p[1])>r
    return k
def camara(t):
    n,a,b=esc(t); return CAM[n](t) if n in CAM else None
