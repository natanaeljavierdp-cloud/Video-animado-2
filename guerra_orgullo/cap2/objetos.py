"""Objetos nuevos del capitulo 2: maleta, marcador de barras, cajita, sofa, reloj, burbujas, playa..."""
import sys,os; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from geo import *; from texgen import *; from mundo import *; import props as PR; from mathutils import Matrix
C48=np.linspace(0,2*pi,49)[:-1]
def aro(m,r,t,mat,M=None,n=8,k=C48): m.tube(np.c_[r*np.cos(k),0*k,r*np.sin(k)],t,mat,n,closed=True,M=M)
def rbox(m,w,d,h,r,mat,M=None,uvs=.8):
    """caja de esquinas redondas en XZ, espesor d en Y"""
    q=[]; 
    for cx,cz,a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for a in np.radians(np.linspace(a0,a0+90,9)): q.append((cx+r*cos(a),cz+r*sin(a)))
    q=np.array(q); b=min(.05,d*.3); 
    P=np.stack([np.c_[q[:,0]*(1-2*b/w*k),np.full(len(q),y),q[:,1]*(1-2*b/h*k)] for y,k in ((-d/2,1),(-d/2+b*.3,.3),(-d/2+b,0),(d/2-b,0),(d/2-b*.3,.3),(d/2,1))],1)
    m.grid(P,mat,cu=True,M=M,uvs=(4,1))
    for y,fl in ((-d/2,False),(d/2,True)):
        e=q*[1-2*b/w,1-2*b/h]; n=len(e); v=np.c_[e[:,0],np.full(n,y),e[:,1]]; v=np.r_[[[0,y,0]],v]; i=np.arange(n); f=np.c_[np.zeros(n,int),1+i,1+(i+1)%n,np.full(n,-1)]
        if fl: f=np.c_[f[:,0],f[:,2],f[:,1],f[:,3]]
        m.add(v,f,mat,v[:,[0,2]]*uvs+.5,False,M)
def maleta():
    """maleta de viaje de cuero, cerrada, con correas y cantoneras"""
    m=MB(); cc0('cueroM','Leather026','#ff9a50',4.6,.4); m_=T(0,0,.62)
    rbox(m,1.55,.52,1.08,.13,'cueroM',m_)
    for y in (-.10,.10): rbox(m,1.575,.035,1.105,.14,'#7a3c1c',m_@T(0,y,0))
    for x in (-.45,.45):
        m.box(.13,.57,1.13,'#7a3c1c',m_@T(x,0,0),b=.02); m.box(.19,.06,.15,'oro',m_@T(x,-.285,.10),b=.02); m.box(.09,.07,.06,'#7a3c1c',m_@T(x,-.29,.10))
    for x in (-1,1):
        for z in (-1,1): m.box(.24,.56,.24,'#8a4a24',m_@T(x*.675,0,z*.44),b=.06); m.sph(.022,'oro',m_@T(x*.68,-.285,z*.45),6)
    k=np.linspace(0,pi,20); m.tube(np.c_[.23*np.cos(k),0*k,.54+.17*np.sin(k)],.042,'#6a3418',10,M=m_); 
    for x in (-.23,.23): m.box(.10,.12,.07,'oro',m_@T(x,0,.56),b=.02)
    m.box(.22,.05,.13,'oro',m_@T(0,-.275,.36),b=.02); m.sph(.03,'#2a1408',m_@T(0,-.30,.36),8)
    for x in (-.6,.6):
        for y in (-.17,.17): m.sph(.06,'negro',T(x,y,.05),8)
    # etiqueta de viaje sin texto
    m.tube([(.18,-.05,1.18),(.30,-.30,1.02)],.010,'#e8d8b0',5); m.box(.17,.02,.26,'#f0e2b8',T(.33,-.32,.88)@R('y',-14),b=.008); m.sph(.018,'oro',T(.31,-.335,.98),6)
    return m
def asta(W=3.3,H=4.65):
    m=MB(); w=W/2+.35
    for x in (-w,w):
        m.tube([(x,0,0),(x,0,H+.07)],.075,'oro',12); m.sph(.15,'oro',T(x,0,H+.16),12); m.lathe([(0,.32),(.12,.30),(.16,.22),(.34,.14),(.36,.0)],'marble',24,T(x,0,0)); m.tube(np.c_[.345*np.cos(C48),.345*np.sin(C48),np.full(48,.12)],.02,'oro',6,closed=True,M=T(x,0,0))
    m.tube([(-w,0,H),(w,0,H)],.05,'oro',10); return m
def pedestal(h=.9,r=1.0):
    m=MB(); m.lathe([(0,0),(r*1.15,0),(r*1.15,.12),(r*.95,.18),(r*.82,.28),(r*.80,h-.28),(r*.92,h-.18),(r*1.12,h-.10),(r*1.12,h),(0,h)],'marble',56,uvs=(4,1))
    for z,q in ((.21,.90),(h-.22,.88)): m.tube(np.c_[r*q*np.cos(C48),r*q*np.sin(C48),np.full(48,z)],.035,'oro',8,closed=True)
    return m
BX,BH=.98,4.4        # posicion y altura util de las barras
def tablero():
    """marcador dorado de dos barras"""
    m=MB(); m.box(4.5,.30,5.9,'#141c44',T(0,.12,2.95),b=.08)
    for z in (.05,5.9): m.box(4.8,.50,.26,'oro',T(0,.05,z),b=.07)
    for x in (-2.3,2.3): m.box(.24,.50,5.9,'oro',T(x,.05,2.95),b=.07); m.sph(.22,'oro',T(x,.05,6.18),14)
    for x in (-BX,BX):
        m.box(1.30,.10,BH+.14,'#070b20',T(x,-.05,.42+BH/2),b=.03)
        for sx in (-.68,.68): m.box(.07,.20,BH+.2,'oro',T(x+sx,-.08,.42+BH/2),b=.02)
        for z in (.36,.50+BH): m.box(1.43,.22,.09,'oro',T(x,-.08,z),b=.03)
        for i in range(1,10): m.box(.16 if i%5 else .30,.03,.025,'#c8a24a',T(x+.52-(0 if i%5 else .07),-.11,.42+BH*i/10))
    a=np.linspace(0,pi,30); m.tube(np.c_[1.3*np.cos(a),0*a,6.0+.55*np.sin(a)],.08,'oro',10); m.sph((.26,.16,.26),'oro',T(0,-.02,6.58),14); return m
def barra():
    m=MB(); m.box(1.14,.24,1.0,'oroB',T(0,0,.5),b=.012); return m
def barra_tapa(): m=MB(); m.box(1.20,.32,.13,'#fff0b8',b=.05); return m
def cero(m,x,z,s,mat='oro',y=-.17):
    m.tube(np.c_[x+.26*s*np.cos(C48),np.full(48,y),z+.36*s*np.sin(C48)],.085*s,mat,10,closed=True)
def marcador0():
    """0% - 0%"""
    m=MB(); m.box(3.5,.26,1.25,'#1a2452',b=.08)
    for z in (-.60,.60): m.box(3.6,.34,.12,'oro',T(0,0,z),b=.04)
    for x in (-1.76,1.76): m.box(.12,.34,1.3,'oro',T(x,0,0),b=.04); m.sph(.13,'oro',T(x,0,.72),10)
    m.box(.07,.30,1.1,'oro',b=.02)
    for x in (-.88,.88):
        cero(m,x-.33,0,.92)
        for sx,sz in ((-.17,.22),(.17,-.22)): m.tube(np.c_[x+.42+sx*.9+.105*np.cos(C48),np.full(48,-.17),sz+.125*np.sin(C48)],.045,'oro',8,closed=True)
        m.tube([(x+.42-.15,-.17,-.33),(x+.42+.15,-.17,.33)],.045,'oro',8)
    return m
def caja():
    """cajita de carton para llevar, sin marcas: (base, tapa)"""
    k='#d8b27c'; e='#b88a54'; b=MB(); B0,B1,H=.62,.86,.62; t=.03
    def cuadro(w,z): return np.array([(w,-w,z),(w,w,z),(-w,w,z),(-w,-w,z)],float)
    b.grid(np.stack([cuadro(B0,0),cuadro(B1,H)],1),k,cu=True,smooth=False); b.grid(np.stack([cuadro(B1-t,H),cuadro(B0-t,.03)],1),e,cu=True,smooth=False); b.grid(np.stack([cuadro(B1,H),cuadro(B1-t,H)],1),'#e8c898',cu=True,smooth=False)
    b.box(2*B0,2*B0,.03,k,T(0,0,.015)); 
    a=np.linspace(0,2*pi,81)[:-1]; q=np.linspace(0,1,22); A,K=np.meshgrid(a,q,indexing='ij'); r=.66*K*(1+.03*np.sin(5*A)); z=.40+.42*(1-K**2.6)**.75
    P=np.stack([r*np.cos(A),r*np.sin(A),z],-1); P[...,2]+=.022*wob(P*16,4)*(1-K**5); b.grid(P,'mofongo',cu=True,uvs=(2,2)); rg=np.random.RandomState(5)
    for i in range(26): t_=rg.uniform(0,6.28); q_=.5*sqrt(rg.rand()); h=.40+.42*(1-(q_/.66)**2.6)**.75; b.sph((rg.uniform(.04,.07),.04,.035),'#a2521c' if i%3 else '#e8c060',T(q_*cos(t_),q_*sin(t_),h)@R('z',rg.uniform(0,180)),6,.3,i)
    for i in range(9): t_=rg.uniform(0,6.28); q_=.3*rg.rand(); b.sph((.035,.02,.009),'#3f9a34',T(q_*cos(t_),q_*sin(t_),.83-.3*q_)@R('z',rg.uniform(0,180)),5)
    # tapa: bisagra en y=+B1, z=H ; cuerpo hacia -y
    c=MB(); w=B1+.02; hh=.34; g=np.array([(w,0,0),(-w,0,0),(-w,-2*w,0),(w,-2*w,0)],float); i_=np.array([(w*.80,-.17,hh),(-w*.80,-.17,hh),(-w*.80,-2*w+.17,hh),(w*.80,-2*w+.17,hh)])
    c.grid(np.stack([g,i_],1),k,cu=True,smooth=False,flip=True); c.grid(np.stack([g*[.97,1,1]+[0,-.0,0],i_*[.97,1,.93]],1),e,cu=True,smooth=False)
    c.add(i_,[[3,2,1,0]],k,None,False); c.add(i_,[[0,1,2,3]],k,None,False); c.add(i_-[0,0,.02],[[0,1,2,3]],e,None,False); c.add(i_-[0,0,.02],[[3,2,1,0]],e,None,False)
    c.box(.42,.03,.26,'#c89a60',T(0,-2*w-.005,-.02),b=.01); return b,c
def sofa():
    m=MB(); q='#141a38'; put('telaS',mix('#9a3a34','#c0584a',noise(256,60,9)),.9); q='telaS'
    m.box(3.0,1.15,.34,q,T(0,.15,.29),b=.09); m.box(3.0,.38,1.02,q,T(0,.70,.80)@R('x',-9),b=.13)
    for x in (-1.58,1.58): m.box(.38,1.25,.82,q,T(x,.13,.43),b=.14)
    for x in (-.93,0,.93): m.box(.92,1.0,.20,q,T(x,.05,.53),b=.06); m.box(.90,.24,.60,q,T(x,.50,.92)@R('x',-9),b=.08)
    for x in (-1.5,1.5):
        for y in (-.36,.62): m.cyl(.06,.13,'oro',12,T(x,y,0))
    return m
def celular():
    m=MB(); m.box(.085,.012,.17,'#3c4568',b=.004); m.box(.076,.002,.158,'pantalla',T(0,.0072,0)); return m
def reloj():
    """(esfera, horario, minutero); de cara a -Y, r=1.7"""
    m=MB(); M=R('x',90); r=1.7
    m.lathe([(0,.10),(r*.90,.10)],'#f8f0dc',64,M,smooth=False); m.lathe([(r*.90,.10),(r*.91,.20),(r,.24),(r*1.07,.16),(r*1.07,-.12),(r*.9,-.2),(0,-.2)],'oro',72,M,uvs=(6,1)); m.lathe([(r*.30,.105),(r*.33,.12),(r*.36,.105)],'oro',64,M)
    m.lathe([(0,.108),(r*.30,.108)],'#16245c',48,M,smooth=False)
    for i in range(60):
        a=radians(90-i*6); q=i%5==0; m.box(.045 if q else .018,.02,.20 if q and i%15 else .30 if q else .07,'#16245c',R('y',-(90-i*6)+90 if 0 else i*6)@T(0,-.115,r*.76 if q else r*.84))
    m.box(.075,.03,.34,'#c8102e',T(0,-.118,r*.76),b=.01)
    for i in range(12): m.sph(.055,'oro',R('y',i*30)@T(0,-.22,r*.985),8)
    for i in range(12): m.prism([(-.16,0),(.16,0),(0,.42)],.07,'oro',R('y',i*30)@T(0,.0,r*1.06)@R('x',90))
    def mano(L,w): h=MB(); h.prism([(-w,-.22),(w,-.22),(w*1.5,L*.62),(0,L),(-w*1.5,L*.62)],.03,'#0c1230',R('x',90)); h.tube([(0,-.032,-.1),(0,-.034,L*.86)],w*.32,'oro',6); return h
    a,b=mano(.88,.055),mano(1.30,.040); b.lathe([(0,.10),(.10,.08),(.12,.0)],'oro',20,R('x',90)); return m,a,b
def burbuja(c=None):
    """globo de comentario con la bandera, o el globo unico con un 1"""
    m=MB(); w,h=1.42,1.0; mat='#ffffff' if c else 'oro'
    rbox(m,w,.16,h,.26,mat); m.prism([(-.42,-.40),(-.10,-.40),(-.50,-.86)],.12,mat,T(0,.06,0)@R('x',90))
    if c:
        W=1.02; H=min(W/ASP[c],.72); W=H*ASP[c]; m.grid(np.array([[(-W/2,-.086,-H/2),(-W/2,-.086,H/2)],[(W/2,-.086,-H/2),(W/2,-.086,H/2)]]),'fl_'+c,smooth=False,flip=True); 
        m.tube([(-W/2,-.086,-H/2),(W/2,-.086,-H/2),(W/2,-.086,H/2),(-W/2,-.086,H/2)],.014,'#c8c8d4',5,closed=True)
    else:
        rbox(m,1.22,.02,.80,.18,'#16245c',T(0,-.082,0)); m.box(.13,.07,.52,'oro',T(.03,-.11,0),b=.02); m.box(.36,.07,.10,'oro',T(.03,-.11,-.24),b=.02); m.box(.20,.07,.10,'oro',T(-.06,-.112,.18)@R('y',-38),b=.02)
    return m
def arepa():
    m=MB(); PR.plate(m,1.0,'#f7f1e4','#ffd000'); put('arepaT',mix(mix('#e8c878','#f6e2a8',noise(512,6,1)),'#7a4416',np.clip((noise(512,9,2)-.60)*3.2,0,1)*.80),.7)
    def disco(z0,h,M): 
        pr=[(0,z0),(.55,z0),(.70,z0+.05),(.76,z0+h*.5),(.70,z0+h-.05),(.55,z0+h),(0,z0+h+.015)]; a=np.linspace(0,2*pi,65); P=np.stack([np.stack([r*np.cos(a),r*np.sin(a),np.full(65,z)],-1) for r,z in pr],1); P[...,:2]*=(1+.02*np.sin(a*5))[:,None,None]; m.add(P.reshape(-1,3),_quads(65,len(pr)),'arepaT',P.reshape(-1,3)[:,:2]*.6+.5,True,M)
    disco(.10,.24,np.eye(4)); disco(.0,.24,T(0,.10,.50)@R('x',13)); rg=np.random.RandomState(6)
    for i in range(90):     # relleno: carne mechada, caraotas y queso
        t=rg.uniform(-pi*.98,-.02); r=rg.uniform(.42,.74); c=('ropav','ropav','frijol','#fff3c8','ropav','#f0b428')[i%6]; m.sph((rg.uniform(.07,.13),.045,.04),c,T(r*cos(t),r*sin(t),.37+rg.uniform(0,.13))@R('z',rg.uniform(0,180)),6,.3,i)
    return m
def _quads(n,k): i=np.arange(n*k).reshape(n,k); return np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
def chiles():
    m=MB(); 
    for i,(x,y,rz,L) in enumerate(((-.30,.0,-14,1.0),(.0,-.06,4,1.12),(.30,.02,18,.96))):
        k=np.linspace(0,1,18); p=np.c_[.16*np.sin(k*2.6),0*k,.95*L*(1-k)]; m.tube(p,.135*np.clip(np.sin(np.clip(k*.92+.10,0,1)*pi),0,1)**.55*(1-.45*k)+.006,'chile',14,M=T(x,y,0)@R('y',rz)); m.lathe([(0,.07),(.09,.05),(.11,-.03)],'#3f8a2c',14,T(x,y,0)@R('y',rz)@T(0,0,.95*L)); m.tube([(0,0,.0),(.02,0,.12),(.08,0,.22)],.024,'#3f8a2c',7,M=T(x,y,0)@R('y',rz)@T(0,0,.95*L+.04))
    return m
def isla2(c):
    """isla de Venezuela (palmeras) o de Mexico (nopales y agaves), misma forma y tamano"""
    if c=='ve': return isla('do')
    m=MB(); s0=isla('do'); 
    # quita las palmeras de la isla base y pone nopales
    for v,f,uv,mi,sm_ in zip(s0.v,s0.f,s0.uv,s0.m,s0.sm):
        ce=v.mean(0); ma=s0.mats[mi[0]]
        if ma in('palma','woodD','#6a4020'): continue
        m.v.append(v); m.uv.append(uv); m.f.append(np.where(f<0,-1,f-0)); m.sm.append(sm_); m.m.append(np.full(len(f),m.mi(ma)))
    # reindexa
    off=0; n0=np.cumsum([0]+[len(v) for v in s0.v]); keep=[i for i in range(len(s0.v)) if s0.mats[s0.m[i][0]] not in('palma','woodD','#6a4020')]; k=0
    for j,i in enumerate(keep): m.f[j]=np.where(m.f[j]<0,-1,m.f[j]-n0[i]+k); k+=len(m.v[j])
    m.n=k; put('nopal',mix('#2f7a3c','#5aa850',noise(256,20,4)),.7)
    def pala(M,w,h): 
        m.sph((w,.07,h),'nopal',M@T(0,0,h),14)
        for i in range(10): a=i*.63; m.sph(.014,'#f4ecc0',M@T(w*.6*cos(a),-.07,h+h*.6*sin(a)),4)
    for x,s in ((-2.25,1.),(2.25,.92)):
        M=T(x,1.05,0)@S(s*1.15); pala(M,.30,.42); pala(M@T(-.10,0,.72)@R('y',-26),.26,.36); pala(M@T(.12,0,.74)@R('y',24),.27,.38); pala(M@T(-.42,.02,1.36)@R('y',-34),.20,.28); pala(M@T(.42,.02,1.42)@R('y',14),.22,.30); pala(M@T(.10,0,1.40)@R('y',-8),.20,.28)
        for p in ((-.72,0,1.84),(.52,0,2.05),(.02,0,1.98),(-.34,0,1.45)): m.sph((.055,.055,.08),'#e0245a',M@T(*p),8)
        for i in range(14):
            a=i*.4488; d=np.array([cos(a),sin(a)]); kk=np.linspace(0,1,7); L=.62; ax=np.c_[d[0]*L*kk*.75,d[1]*L*kk*.75,L*kk*.9-.1*kk**2]+[x*.80,.35 if s==1. else .45,.0]; nn=np.array([-d[1],d[0],0]); wd=.055*(1-kk)**.6+.002; m.grid(np.stack([ax+nn*wd[:,None],ax-[0,0,.02],ax-nn*wd[:,None]],1),'#6fa8a0')
    return m
class BanderaAsta:
    """bandera izada en un asta alta, ondeando al viento (asta a la izquierda del espectador)"""
    def __init__(s,c,W=3.2,H=7.2,nx=64):
        s.W=W; s.H=W/ASP[c]; s.top=H; nz_=int(nx/ASP[c]); m=MB(); u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(1,0,nz_),indexing='ij'); m.grid(np.stack([u,0*u,v],-1),'fl_'+c); m.uv[-1]=np.stack([u,v],-1).reshape(-1,2); s.o=m.obj('izada_'+c); s.u,s.v=u,1-v
        b=MB(); b.tube([(0,0,0),(0,0,H+.1)],[.085,.055],'#f4f0e4',12); b.sph(.13,'oro',T(0,0,H+.2),12); b.lathe([(0,.35),(.2,.33),(.26,.2),(.5,.12),(.52,0)],'marble',24); s.b=b.obj('asta_'+c); s.objs=[s.o,s.b]
    def show(s,v):
        for o in s.objs: o.hide_render=not v
    def update(s,M,t,amp=1.):
        u,v=s.u,s.v; k=u**.75; w=.24*np.sin(u*7.5-t*6.0+v*1.3)+.12*np.sin(u*13-t*8.5+v*3); x=.06+u*s.W*(1-.035*k); y=amp*w*k; z=s.top-.08-v*s.H-.16*u**2-.05*np.sin(u*6-t*5.5)*k
        s.o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); s.o.data.update()
        for o in s.objs: o.matrix_world=Matrix(M.tolist())
# ------------- playa
def hs(x,y): k=np.exp(-(x/3.6)**4-((y-2.0)/3.0)**4); return (.55-.115*(y-1.5)+.10*np.sin(x*.35+1)+.06*np.sin(x*.9+y*.6))*(1-k)+.42*k
class Playa:
    def __init__(s):
        n=170; k=np.linspace(-1,1,n); X,Y=np.meshgrid(k*34,np.linspace(-14,13,120),indexing='ij'); Z=hs(X,Y)+.018*wob(np.stack([X*2,Y*2,0*X],-1),3); m=MB(); cc0('arenaP','Ground054','#fff0cc',1.45,.9); m.grid(np.stack([X,Y,Z],-1),'arenaP',uvs=(26,10))
        rg=np.random.RandomState(4)
        for x,y,h,b in ((-5.2,3.0,6.4,1.5),(-6.6,1.2,5.2,-.6),(5.8,3.4,6.8,-1.7),(7.2,1.6,5.4,.7),(-9.5,5.,6.,1.2),(10.2,5.2,6.3,-1.3)):
            z0=hs(x,y)-.2; q=np.linspace(0,1,20); p=np.c_[x+b*q**1.8,y+0*q,z0+h*q]; m.tube(p,.20-.09*q+.018*np.sin(q*95),'woodD',10,uvs=(10,1)); t0=p[-1]
            for i in range(13):
                a=i*.483+x; kk=np.linspace(0,1,14); L=2.5; ax=np.c_[L*kk*cos(a),L*kk*sin(a),.9*np.sin(kk*2.0)-1.25*kk**2]+t0; nn=np.array([-sin(a),cos(a),0]); wd=.34*np.sin(np.clip(kk*.95+.05,0,1)*pi)**.7*(1-.18*(np.arange(14)%2)); m.grid(np.stack([ax+nn*wd[:,None]-[0,0,.16],ax,ax-nn*wd[:,None]-[0,0,.16]],1),'palma',uvs=(8,1))
            for i in range(5): m.sph(.16,'#6a4020',T(*(t0+[.22*cos(i*1.26),.22*sin(i*1.26),-.20])),8)
        # punta rocosa con garita de piedra
        gx,gy=9.5,30.
        for i in range(26): a=rg.uniform(0,6.28); q=rg.uniform(0,1)**.5; m.sph((rg.uniform(2,4.2),rg.uniform(2,3.6),rg.uniform(1.2,2.6)),'stone',T(gx+3+q*9*cos(a),gy+q*4*sin(a),rg.uniform(-.4,1.0)),9,.22,i)
        cc0('muroG','PavingStones128','#e8c890',1.4,.9); 
        for k_,(w,z) in enumerate(((13,2.2),(11.5,3.6))): m.box(w,4.5,2.0,'muroG',T(gx+5.2+k_*.5,gy+.5,z),b=.1,uvs=.35)
        G=T(gx-.6,gy-1.2,2.4); m.lathe([(.6,0),(1.0,.9),(1.05,1.1),(.95,1.2),(.95,3.0),(1.15,3.1),(1.15,3.3),(1.0,3.35),(.85,3.8),(.5,4.25),(.12,4.45),(.14,4.7),(0,4.85)],'muroG',28,G,uvs=(6,5)); m.box(.34,.2,1.0,'#1c1410',G@T(0,-.9,2.2),b=.03); m.box(.2,.34,1.0,'#1c1410',G@T(-.9,0,2.2),b=.03)
        s.o=m.obj('playa')
        N_=300; k=np.linspace(-1,1,N_); k=np.sign(k)*np.abs(k)**2.1; X,Y=np.meshgrid(k*420,k*420,indexing='ij'); s.X,s.Y=X,Y+30*0; m=MB(); m.grid(np.stack([X,Y,0*X],-1),'marP'); defmat('marP','#1f7f96',rough=.12); s.sea=m.obj('marP'); s.objs=[s.o,s.sea]
    def update(s,t):
        X,Y=s.X,s.Y+8; z=0; f=np.clip((420-np.hypot(X,Y))/300,0,1)
        for a,b,w,h in ((.15,-1.0,1.5,.13),(-.4,-1.3,1.9,.07),(1.1,-1.6,2.4,.04),(-1.9,-2.4,3.0,.025),(3.1,-2.2,3.6,.014)): z=z+h*np.sin(a*X+b*Y-w*t)
        z=z+.10*np.sin(t*1.5); s.sea.data.vertices.foreach_set('co',np.stack([X,Y,z*f],-1).astype(np.float32).ravel()); s.sea.data.update()
def mats2():
    defmat('pantalla','#bfe0ff'); put('oroB',mix('#e8a81c','#ffe78a',np.clip(np.linspace(0,1,256)[:,None]*np.ones((1,256))*.6+.4*noise(256,8,2),0,1)),.15); put('chile',mix('#c01414','#f03a20',noise(256,6,3)),.12)
