"""Modelos orgánicos propios (comida, puercos, ají...) por campos de distancia -> marching cubes -> .npz"""
import numpy as np, sys, os
from skimage import measure
from scipy.ndimage import gaussian_filter, map_coordinates
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); ONLY=sys.argv[2:] 
rng=np.random.RandomState(3)
_N=gaussian_filter(rng.randn(64,64,64),1.0,mode='wrap'); _N/=np.abs(_N).max()
def noise(p,f): 
    q=(p*f*8)%64
    return map_coordinates(_N,q.T,order=1,mode='grid-wrap')
def fbm(p,f): return noise(p,f)+.5*noise(p+7.3,f*2)+.25*noise(p+3.1,f*4)
def rot(ax,ang):
    a=np.radians(ang);c,s=np.cos(a),np.sin(a)
    return {'x':np.array([[1,0,0],[0,c,-s],[0,s,c]]),'y':np.array([[c,0,s],[0,1,0],[-s,0,c]]),'z':np.array([[c,-s,0],[s,c,0],[0,0,1]])}[ax]
def L(p,pos,*r):
    q=p-np.array(pos,float)
    for ax,a in r: q=q@rot(ax,a)
    return q
def ell(p,c,r,*rt):
    q=L(p,c,*rt);r=np.array(r,float);k0=np.linalg.norm(q/r,axis=1);k1=np.linalg.norm(q/(r*r),axis=1)
    return k0*(k0-1)/np.maximum(k1,1e-6)
def cap(p,a,b,ra,rb=None):
    a=np.array(a,float);b=np.array(b,float);rb=ra if rb is None else rb
    d=b-a;t=np.clip(((p-a)@d)/(d@d),0,1);return np.linalg.norm(p-a-t[:,None]*d,axis=1)-(ra+(rb-ra)*t)
def chain(p,pts,rs):
    d=None
    for i in range(len(pts)-1):
        e=cap(p,pts[i],pts[i+1],rs[i],rs[i+1]); d=e if d is None else np.minimum(d,e)
    return d
def box(p,c,h,r=.0,*rt):
    q=np.abs(L(p,c,*rt))-np.array(h,float)+r
    return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
def cyl(p,c,h,ra,r=.0,*rt):
    q=L(p,c,*rt);d=np.stack([np.hypot(q[:,0],q[:,1])-ra+r,np.abs(q[:,2])-h+r],1)
    return np.linalg.norm(np.maximum(d,0),axis=1)+np.minimum(d.max(1),0)-r
def tor(p,c,R,r,*rt):
    q=L(p,c,*rt);return np.hypot(np.hypot(q[:,0],q[:,1])-R,q[:,2])-r
C=lambda *c:np.array(c,float)
class S:
    def __init__(s,p): s.p=p;s.d=np.full(len(p),1e3);s.c=np.zeros((len(p),3))
    def add(s,d,col,k=.05):
        col=np.asarray(col,float); col=np.broadcast_to(col,(len(d),3))
        h=np.clip(.5+.5*(s.d-d)/k,0,1); s.d=s.d*(1-h)+d*h-k*h*(1-h)
        h2=np.clip(.5+.5*(s.d*0+ (h-.5)*4),0,1); s.c=s.c*(1-h2[:,None])+col*h2[:,None]; return s
    def sub(s,d,col=None,k=.03):
        h=np.clip(.5-.5*(s.d+d)/k,0,1); s.d=s.d*(1-h)-d*h+k*h*(1-h)
        if col is not None: s.c=s.c*(1-h[:,None])+np.asarray(col,float)*h[:,None]
        return s
    def paint(s,mask,col): m=np.clip(mask,0,1)[:,None]; s.c=s.c*(1-m)+np.asarray(col,float)*m; return s
def bake(name,f,lo,hi,res=110):
    if ONLY and name not in ONLY: return
    lo=np.array(lo,float);hi=np.array(hi,float);h=(hi-lo).max()/res
    n=np.ceil((hi-lo)/h).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    s=f(S(g)); v,fa,_,_=measure.marching_cubes(s.d.reshape(n),0,spacing=(h,)*3); v+=lo
    c=np.stack([map_coordinates(s.c[:,i].reshape(n),((v-lo)/h).T,order=1) for i in range(3)],1)
    np.savez_compressed(f'{OUT}/{name}.npz',v=v.astype(np.float32),f=fa.astype(np.int32),c=np.clip(c,0,1).astype(np.float32))
    e=v.max(0)-v.min(0); touch=(v.min(0)<lo+h*1.01).any() or (v.max(0)>lo+h*(n-1)-h*1.01).any()
    print(f'{name:14s} v={len(v):6d} dim={np.round(e,2)} {"TOCA BORDE" if touch else ""}',flush=True)

# ---------- verduras ----------
W=C(.93,.88,.70)
def yuca(s):
    p=s.p; q=p.copy(); r=.30-.05*p[:,2]+.03*fbm(p,.9)
    d=cyl(p,(0,0,0),.62,.3,.07)-.045*fbm(p*[1,1,.35],1.1)
    s.add(d,W); rr=np.hypot(p[:,0],p[:,1]); end=np.clip((np.abs(p[:,2])-.5)*8,0,1)
    s.paint(end*np.clip(1-np.abs(rr-.24)*25,0,1)*.5,C(.80,.70,.46)); s.paint(np.clip(1-rr*18,0,1),C(.62,.50,.30))
    s.sub(cap(p,(0,0,-.8),(0,0,.8),.02),C(.6,.48,.3)); s.paint(np.clip(noise(p*[1,1,.2],2.5)*1.2,0,.35),C(.80,.70,.46)); return s
bake('yuca',yuca,(-.45,-.45,-.75),(.45,.45,.75))
def platano(s):  # trozo de plátano verde cocido, con cáscara retirada en los extremos
    p=s.p; a=np.arctan2(p[:,1],p[:,0]); r=np.hypot(p[:,0],p[:,1])
    rad=.27+.018*np.cos(5*a); d=np.maximum(r-rad,np.abs(p[:,2])-.42)
    s.add(d-.03-.015*fbm(p,.8),C(.90,.74,.36)); end=np.clip((np.abs(p[:,2])-.40)*20,0,1)
    s.paint((1-end)*np.clip((r-.25)*20,0,1)*.55,C(.80,.60,.22)); tri=np.clip(np.cos(3*a)*.5+.5,0,1)
    s.paint(end*np.clip(1-r*8,0,1)*tri,C(.55,.36,.14)); s.paint(end*np.clip(1-np.abs(r-.15)*30,0,1)*.5,C(.98,.86,.52)); return s
bake('platano',platano,(-.4,-.4,-.55),(.4,.4,.55),90)
def maduro(s): # rodaja diagonal caramelizada
    p=s.p; e=np.hypot(p[:,0]/.62,p[:,1]/.40); d=np.maximum((e-1)*.40,np.abs(p[:,2])-.09)-.05-.02*fbm(p,1.0)
    s.add(d,C(.98,.66,.12)); s.paint(np.clip((e-.72)*3.2,0,1),C(.62,.27,.05)); s.paint(np.clip(fbm(p,1.3)*1.6,0,.75),C(.72,.33,.05))
    s.paint(np.clip(1-np.abs(p[:,1])*22,0,1)*np.clip(1-np.abs(p[:,0])*2.4,0,1)*.8,C(.45,.2,.05)); return s
bake('maduro',maduro,(-.8,-.6,-.25),(.8,.6,.25),110)
def maiz(s): # rueda de mazorca con granos en hileras
    p=s.p; a=np.arctan2(p[:,1],p[:,0]); r=np.hypot(p[:,0],p[:,1]); n=14
    ta=2*np.pi/n; ia=np.round(a/ta); H=.125
    s.add(cyl(p,(0,0,0),.44,.24,.02),C(.93,.86,.62),.01)
    for sh in (0,):
        iz=np.clip(np.round(p[:,2]/H),-3,3); aa=ia*ta
        cx,cy=.30*np.cos(aa),.30*np.sin(aa); q=np.stack([(p[:,0]-cx)*np.cos(aa)+(p[:,1]-cy)*np.sin(aa),-(p[:,0]-cx)*np.sin(aa)+(p[:,1]-cy)*np.cos(aa),p[:,2]-iz*H],1)
        k=np.array([.11,.076,.070]); kk=np.linalg.norm(q/k,axis=1); d=(kk-1)*.066
        t=noise(np.stack([ia,iz,ia*0],1)*.37,1.3)
        col=C(1,.76,.10)*(1-.0)+t[:,None]*C(.0,.16,.10); s.add(d,np.clip(col,0,1),.012)
    end=np.clip((np.abs(p[:,2])-.40)*30,0,1); s.paint(end*np.clip(1-r/.14,0,1)*2,C(.80,.68,.42)); return s
bake('maiz',maiz,(-.5,-.5,-.5),(.5,.5,.5),120)
def auyama(s):
    p=s.p; s.add(box(p,(0,0,0),(.33,.30,.26),.09,('z',12),('x',8))-.03*fbm(p,.8),C(.97,.50,.07)); s.paint(np.clip((p[:,2]-.18)*9,0,1),C(.42,.45,.16)); s.paint(np.clip(fbm(p,1.2),0,.4),C(1,.66,.18)); return s
bake('auyama',auyama,(-.55,-.5,-.45),(.55,.5,.45),70)

# ---------- carnes (todas cocidas) ----------
def res(s): # hueso redondo con carne: corte de res con tuétano
    p=s.p; r=np.hypot(p[:,0],p[:,1]*1.15); a=np.arctan2(p[:,1],p[:,0]); rad=.62+.07*np.cos(2*a+.6)+.05*np.cos(3*a)
    d=np.maximum(r-rad,np.abs(p[:,2])-.17)-.06-.05*fbm(p,.8); s.add(d,C(.36,.15,.075))
    s.paint(np.clip(fbm(p*[1,1,.5],1.3)*1.4,0,.6),C(.52,.25,.13)); s.paint(np.clip((r-rad+.05)*14,0,1)*.85,C(.86,.66,.40))
    for an in (.5,2.4,4.3): s.paint(np.clip(1-np.abs(np.sin((a-an)/1.0))*9,0,1)*(np.cos(a-an)>0)*np.clip((r-.2)*5,0,1)*.8,C(.85,.68,.45))
    b=np.maximum(np.hypot(p[:,0]-.05,p[:,1])-.20,np.abs(p[:,2])-.25)-.02; s.add(b,C(.93,.87,.74),.03)
    s.sub(cap(p,(.05,0,-.5),(.05,0,.5),.11),C(.80,.55,.34),.02); s.add(cyl(p,(.05,0,0),.20,.115,.03),C(.84,.62,.40),.02); return s
bake('res',res,(-.95,-.9,-.42),(.95,.9,.42),130)
def chivo(s): # chuleta/costillar de chivo con hueso largo
    p=s.p; s.add(ell(p,(0,0,0),(.42,.34,.20))-.045*fbm(p,.9),C(.42,.19,.09)); s.paint(np.clip(fbm(p,1.4)*1.3,0,.6),C(.58,.30,.15))
    s.paint(np.clip((-p[:,0]-.18)*6,0,1)*.7,C(.84,.62,.36))
    s.add(chain(p,[(.2,.0,.02),(.62,.10,.04),(1.02,.32,.04)],[.075,.06,.055]),C(.92,.85,.70),.05); s.add(chain(p,[(.15,.12,.02),(.5,.34,.04),(.76,.66,.03)],[.07,.055,.05]),C(.92,.85,.70),.05)
    s.add(ell(p,(1.03,.33,.04),(.08,.09,.07)),C(.90,.82,.66),.04); s.add(ell(p,(.77,.67,.03),(.08,.08,.065)),C(.90,.82,.66),.04); return s
bake('chivo',chivo,(-.6,-.5,-.35),(1.25,.9,.35),130)
def pollo(s): # muslo de pollo
    p=s.p; s.add(ell(p,(0,0,0),(.42,.34,.32)),C(.86,.50,.17)); s.add(cap(p,(.15,0,0),(.75,.02,0),.24,.09),C(.88,.55,.20),.16)
    s.d-=.02*fbm(p,1.1); s.paint(np.clip(fbm(p,.9)*1.5+.1,0,.75),C(.66,.29,.08)); s.paint(np.clip((p[:,2]-.1)*2,0,.4),C(.72,.33,.09))
    s.add(cap(p,(.72,.02,0),(1.05,.03,0),.055),C(.94,.88,.76),.02); s.add(ell(p,(1.10,.09,0),(.085,.075,.075)),C(.95,.90,.80),.03); s.add(ell(p,(1.10,-.03,0),(.085,.075,.075)),C(.95,.90,.80),.03); return s
bake('pollo',pollo,(-.55,-.5,-.45),(1.3,.5,.45),120)
def gallina(s): # gallina entera cocida
    p=s.p; g=C(.93,.70,.36); s.add(ell(p,(0,0,0),(.70,.50,.44)),g); s.add(ell(p,(.28,0,.12),(.42,.38,.36)),g,.12); s.add(cap(p,(.55,0,.16),(.82,0,.28),.14,.09),g,.10)
    m=p.copy(); m[:,1]=np.abs(m[:,1])
    s.add(ell(m,(-.32,.36,.04),(.34,.20,.24),('z',-14)),C(.90,.62,.28),.06); s.add(cap(m,(-.50,.36,.08),(-.90,.20,.22),.13,.065),C(.88,.60,.26),.06); s.add(ell(m,(-.95,.19,.23),(.075,.06,.06)),C(.94,.88,.74),.02)
    s.add(chain(m,[(.32,.42,.10),(.06,.60,.06),(.30,.66,.0)],[.12,.085,.05]),C(.88,.60,.26),.05); s.add(ell(p,(-.72,0,.12),(.12,.10,.09)),g,.08)
    s.d-=.012*fbm(p,1.6)+.006*np.clip(noise(p,5)*3,0,1); s.paint(np.clip(fbm(p,.8)*1.2,0,.6),C(.76,.42,.13)); return s
bake('gallina',gallina,(-1.15,-.85,-.6),(1.05,.85,.65),140)
def cerdo(s): # cubo de panceta: piel, grasa y carne en capas
    p=s.p; w=p[:,2]+.03*noise(p,.8); s.add(box(p,(0,0,0),(.48,.36,.34),.07)-.035*fbm(p,.9),C(.62,.33,.20))
    f=np.clip(1-np.abs(w-.17)*13,0,1); s.paint(f*1.5,C(.96,.85,.68)); s.paint(np.clip(1-np.abs(w+.06)*24,0,1),C(.94,.80,.62)); s.paint(np.clip((w-.27)*22,0,1),C(.78,.40,.13)); s.paint(np.clip(noise(p*[.4,.4,2],1.6)*1.1,0,.4)*(w<.08),C(.46,.21,.12)); return s
bake('cerdo',cerdo,(-.7,-.55,-.5),(.7,.55,.5),110)
def costilla(s): # costillar ahumado
    p=s.p; bend=p.copy(); bend[:,2]-=.22*p[:,1]**2
    s.add(box(bend,(0,0,0),(.78,.46,.10),.08)-.03*fbm(p,.9),C(.40,.10,.04)); s.d+=.035*np.cos(bend[:,0]*2*np.pi/.36)*np.clip(1-np.abs(bend[:,1])*1.2,0,1)
    s.paint(np.clip(fbm(p,1.2)*1.5,0,.8),C(.20,.045,.02)); s.paint(np.clip(noise(p,2.2)*1.3-.2,0,.7),C(.72,.30,.08))
    for x in (-.54,-.18,.18,.54): s.add(cap(bend,(x,-.72,.0),(x,.70,.0),.075),C(.93,.86,.72),.03)
    return s
bake('costilla',costilla,(-1.0,-.9,-.3),(1.0,.9,.5),130)
def longaniza(s): # longaniza en ristra curva con amarres
    p=s.p; t=np.linspace(0,1,40); P=np.stack([1.0*np.cos(2.9*t*np.pi*.62-.3)*.8,.8*np.sin(2.9*t*np.pi*.62-.3),.0*t],1); 
    r=.15*(1-.62*np.exp(-((((t*3)%1)-.0)/.07)**2)-.62*np.exp(-((((t*3)%1)-1)/.07)**2)); r=np.maximum(r,.045)
    s.add(chain(p,P,r)-.012*fbm(p,1.3),C(.56,.13,.05)); s.paint(np.clip(noise(p,2.4)*1.8-.1,0,.85),C(.80,.36,.18)); s.paint(np.clip(fbm(p,.7),0,.5),C(.35,.07,.03)); return s
bake('longaniza',longaniza,(-1.15,-1.1,-.3),(1.15,1.15,.3),150)
def patita(s): # patita de cerdo cocida: pezuña partida y oscura arriba (+z), corte con hueso abajo
    p=s.p; g=C(.74,.44,.20); m=p.copy(); m[:,0]=np.abs(m[:,0])
    s.add(chain(p,[(0,.03,-.62),(0,.02,-.25),(0,0,.05)],[.30,.215,.225]),g); s.add(ell(p,(0,0,.17),(.31,.23,.20)),g,.08)
    s.add(cap(m,(.15,0,.26),(.245,-.02,.54),.155,.128),C(.72,.41,.19),.05)
    for z,w in ((-.36,.9),(-.20,1),(-.06,1),(.06,.8)): s.d+=.020*w*np.exp(-((p[:,2]-z-.06*np.sin(p[:,0]*6)-.12*p[:,1])/.018)**2)
    s.d-=.009*fbm(p,1.5); s.paint(np.clip(fbm(p,.9)*1.3,0,.7),C(.52,.25,.09)); s.paint(np.clip(noise(p,1.7)*1.2-.1,0,.45),C(.88,.62,.34))
    H=C(.13,.075,.05); s.add(cap(m,(.245,-.02,.58),(.285,-.05,.80),.138,.062),H,.012)
    s.add(cap(m,(.17,-.17,-.02),(.27,-.27,.12),.075,.055),g,.04); s.add(cap(m,(.275,-.275,.13),(.32,-.32,.25),.058,.018),H,.01)
    s.sub(p[:,2]+.70,C(.70,.36,.20),.03); s.add(cyl(p,(0,.03,-.70),.05,.115,.03),C(.94,.88,.76),.02); return s
bake('patita',patita,(-.55,-.55,-.95),(.55,.5,1.08),140)

# ---------- puerco simpático (piezas separadas para animarlo) ----------  mira hacia +X
K=C(.93,.58,.52); K2=C(.88,.45,.42)
def pbody(s):
    p=s.p; s.add(ell(p,(0,0,0),(.78,.52,.50)),K); s.add(ell(p,(.42,0,.03),(.42,.46,.44)),K,.15); s.add(ell(p,(-.45,0,.03),(.40,.47,.45)),K,.15); s.paint(np.clip((-p[:,2]-.18)*3,0,.6),C(.97,.70,.63))
    for sx in(-1,1):
        for x in (.42,-.46): s.add(ell(p,(x,.25*sx,-.28),(.22,.19,.26)),K,.12)
    t=np.linspace(0,1,26); T=np.stack([-.82-.26*t,.11*np.cos(t*4*np.pi),.18+.11*np.sin(t*4*np.pi)],1); s.add(chain(p,T,.045-.02*t),K2,.03); return s
bake('pig_body',pbody,(-1.25,-.7,-.65),(1.0,.7,.65),120)
def phead(s): # origen en el cuello
    p=s.p; m=p.copy(); m[:,1]=np.abs(m[:,1]); s.add(ell(p,(.20,0,.05),(.42,.40,.39)),K); s.add(ell(m,(.30,.20,-.10),(.24,.20,.19)),C(.96,.56,.52),.1); s.add(cap(p,(.45,0,-.03),(.66,0,-.03),.21,.19),K,.10); s.add(cyl(p,(.70,0,-.02),.055,.205,.04,('y',90)),K2,.03)
    s.sub(ell(m,(.78,.075,.0),(.07,.034,.055)),C(.40,.14,.14),.02)
    s.add(ell(p,(.42,0,-.27),(.20,.17,.08)),C(.94,.55,.50),.06); mz=-.215-.0*p[:,0]+.9*np.maximum(np.abs(p[:,1])-.10,0)**1.3
    mouth=np.maximum(np.maximum(np.abs(p[:,2]-mz)-.012,.40-p[:,0]),np.abs(p[:,1])-.28); s.sub(np.maximum(mouth,-(s.d+.05)),C(.45,.12,.12),.015)
    q=(m-np.array([.02,.24,.34]))@rot('x',30)@rot('y',-22); q=q*np.array([2.6,1,1]); ear=np.maximum(chain(q,[(0,0,0),(0,.02,.20),(0,.03,.44)],[.17,.17,.025]),-chain(q-np.array([.13,0,0]),[(0,0,.06),(0,.02,.20),(0,.03,.38)],[.11,.12,.02]))/1.7
    s.add(ear,K2,.04); return s
bake('pig_head',phead,(-.35,-.65,-.45),(.9,.65,.85),130)
def pleg(s): # origen en la cadera
    p=s.p; s.add(cap(p,(0,0,.02),(0,0,-.42),.155,.105),K); s.add(cyl(p,(.0,0,-.50),.075,.115,.03),C(.42,.24,.20),.02); s.sub(box(p,(.10,0,-.52),(.06,.014,.09),.005),None,.02); return s
bake('pig_leg',pleg,(-.25,-.25,-.65),(.25,.25,.25),60)
# bigotes postizos (centro en 0, ancho en Y)
def mk(pts,rs,name,col):
    def f(s):
        m=s.p.copy(); m[:,1]=np.abs(m[:,1]); s.add(chain(m,pts,rs),col,.03); s.d-=.012*noise(s.p*[1,.5,2.5],2.5); return s
    bake(name,f,(-.17,-.62,-.42),(.17,.62,.42),110)
t=np.linspace(0,1,18)[:,None]
mk(np.hstack([0*t,.02+.40*t,-.05*np.sin(t*np.pi)-.02+.26*t**3]),(.075*(1-t[:,0])**.7+.012),'bigote1',C(.05,.03,.02))
a=np.linspace(0,1,24)[:,None]; mk(np.hstack([0*a,.03+.30*np.minimum(a*1.6,1)+.09*np.sin(np.clip(a-.6,0,1)*7)*(a>.6),-.03-.06*np.sin(np.minimum(a*1.6,1)*np.pi)+(a>.6)*(.10-.10*np.cos(np.clip(a-.6,0,1)*7))]),(.062*(1-a[:,0])**.6+.016),'bigote2',C(.30,.12,.03))
mk(np.hstack([0*t,.03+.26*t**.8,-.02-.22*t**1.6]),(.10*(1-.35*t[:,0])),'bigote3',C(.42,.40,.38))
# ---------- ají picante personaje ----------
def aji(s):
    p=s.p; t=np.linspace(0,1,24); P=np.stack([.32*t**2.2,0*t,.55-1.35*t],1); r=.30*np.sqrt(np.clip(1-t**2.2,0,1))*(1-.35*t)+.02
    s.add(chain(p,P,r),C(.80,.03,.015)); s.d+=.012*np.cos(np.arctan2(p[:,1],p[:,0])*3)*np.clip(p[:,2]+.2,0,1); s.paint(np.clip(-(p[:,2]+.45)*2,0,.6),C(.95,.20,.03))
    s.add(ell(p,(0,0,.80),(.24,.24,.09)),C(.16,.40,.05),.05); s.add(chain(p,[(0,0,.82),(-.03,0,1.02),(-.13,0,1.17)],[.06,.045,.055]),C(.22,.45,.08),.04); return s
bake('aji',aji,(-.45,-.45,-1.0),(.6,.45,1.35),130)
# ---------- siluetas (perfil, extruidas) ---------- miran a +X, en plano XZ
def sil(name,parts,lo,hi):
    def f(s):
        q=s.p.copy(); q[:,1]=0; d=None
        for pr in parts:
            e=pr(q); d=e if d is None else (lambda h:e*h+d*(1-h)-.05*h*(1-h))(np.clip(.5+.5*(d-e)/.05,0,1))
        s.add(np.maximum(d,np.abs(s.p[:,1])-.05)-.015,C(1,1,1)); return s
    bake(name,f,(lo[0],-.12,lo[1]),(hi[0],.12,hi[1]),170)
E=lambda x,z,rx,rz,a=0:(lambda q:ell(q,(x,0,z),(rx,.5,rz),('y',a)))
K_=lambda *a:(lambda q:chain(q,[(x,0,z) for x,z,_ in a],[r for *_,r in a]))
sil('sil_vaca',[E(-.05,.10,.72,.38),E(.45,.20,.36,.33),K_((.6,.35,.22),(.95,.55,.17)),E(1.02,.52,.22,.17,20),E(1.17,.42,.13,.12),K_((.88,.68,.05),(.80,.88,.035),(.88,.98,.02)),K_((1.0,.70,.05),(1.10,.88,.035),(1.04,.99,.02)),K_((.82,.60,.06),(.62,.62,.05)),K_((.50,-.05,.13),(.52,-.72,.085)),K_((.28,-.05,.12),(.24,-.72,.08)),K_((-.42,-.05,.15),(-.40,-.72,.085)),K_((-.62,.0,.14),(-.68,-.72,.08)),E(-.22,-.24,.17,.16),K_((-.74,.30,.05),(-.92,.05,.03),(-.93,-.28,.03)),E(-.93,-.36,.06,.12)],(-1.15,-.95),(1.45,1.15))
sil('sil_chivo',[E(-.05,.05,.60,.30),K_((.40,.15,.22),(.66,.52,.14)),E(.76,.60,.22,.13,18),K_((.66,.70,.06),(.50,.95,.05),(.24,1.0,.035),(.10,.86,.02)),K_((.60,.60,.06),(.42,.55,.03)),K_((.86,.48,.05),(.84,.34,.045),(.88,.22,.015)),K_((.36,-.05,.10),(.40,-.72,.055)),K_((.20,-.05,.10),(.16,-.72,.055)),K_((-.40,-.02,.13),(-.36,-.40,.06),(-.40,-.72,.055)),K_((-.54,.0,.12),(-.58,-.40,.06),(-.62,-.72,.055)),K_((-.60,.20,.06),(-.74,.42,.045),(-.70,.50,.02))],(-.95,-.95),(1.2,1.2))
sil('sil_ave',[E(-.02,-.02,.50,.38,-12),K_((.25,.12,.24),(.42,.50,.13)),E(.45,.60,.16,.15),K_((.58,.60,.06),(.72,.56,.015)),E(.36,.78,.07,.09),E(.46,.81,.07,.10),E(.55,.77,.06,.08),E(.56,.42,.05,.09),K_((-.35,.12,.18),(-.62,.48,.12),(-.60,.70,.05)),K_((-.40,.05,.14),(-.78,.32,.10),(-.86,.52,.04)),K_((-.40,-.02,.12),(-.82,.12,.07),(-.98,.26,.03)),K_((.02,-.30,.06),(.02,-.70,.035),(.18,-.74,.03)),K_((-.14,-.30,.06),(-.14,-.70,.035),(.02,-.74,.03))],(-1.15,-.95),(.95,1.05))
sil('sil_puerco',[E(0,.0,.72,.42),E(.52,.12,.38,.34),K_((.75,.05,.19),(1.0,.0,.16)),K_((.48,.38,.10),(.60,.60,.03)),K_((.64,.36,.09),(.80,.54,.03)),K_((.42,-.1,.15),(.42,-.62,.10)),K_((.20,-.1,.13),(.18,-.62,.095)),K_((-.36,-.1,.16),(-.34,-.62,.10)),K_((-.56,-.05,.14),(-.58,-.62,.095)),K_((-.68,.12,.05),(-.84,.22,.035),(-.90,.10,.03),(-.80,.08,.03),(-.84,.26,.03),(-.98,.32,.02))],(-1.15,-.85),(1.3,.8))
