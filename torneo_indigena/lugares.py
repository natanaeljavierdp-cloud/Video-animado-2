"""Las ocho tierras: terreno, plantas, casas, gente y fuegos"""
from kit import *
import kit as K, guion as GU
def seg(X,Y,a,b):
    """distancia a un segmento"""
    a,b=np.array(a,float),np.array(b,float); d=b-a; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/(d@d),0,1); return np.hypot(X-a[0]-d[0]*t,Y-a[1]-d[1]*t)
def camino(X,Y,P): return np.min([seg(X,Y,P[i],P[i+1]) for i in range(len(P)-1)],0)
def rect(X,Y,cx,cy,w,d,rot=0,b=.3):
    a=radians(rot); x=(X-cx)*cos(a)+(Y-cy)*sin(a); y=-(X-cx)*sin(a)+(Y-cy)*cos(a); return sm(np.minimum(w/2-np.abs(x),d/2-np.abs(y)),-b,b)
def monte(X,Y,cx,cy,r,h,p=1.,rug=.25,seed=0,cr=.0):
    """montana con crestas y barrancos que bajan desde la cima"""
    dx,dy=X-cx,Y-cy; wx=(K.suave(X,Y,r*.8,seed+5)-.5)*r*min(.30,rug*.7); wy=(K.suave(X,Y,r*.8,seed+8)-.5)*r*min(.30,rug*.7); dx,dy=dx+wx,dy+wy; d=np.hypot(dx,dy)/r; a=np.arctan2(dy,dx); q=np.clip(1-d,0,1)**p; m=np.clip(q*3,0,1)*np.clip(d*5,0,1)
    g=np.abs(2*K.suave(np.cos(a)*r*.9,np.sin(a)*r*.9,r*.62,seed+2)-1); g=np.clip(g*2.2,0,1); o=h*q*(1+rug*.9*(K.suave(X,Y,r*.55,seed+1)-.5)*2*m)-h*(.05+.16*rug)*(1-g)*m*np.clip(1.2-d,0,1); return np.where(d<cr,np.minimum(o,h*(1-cr)**p-(cr-d)*h*.35),o) if cr else o
class Lugar:
    def __init__(s,n): s.n=n; s.o=[]; s.m=MB(); s.v=Veg(); s.fuego=[];s.humo=[];s.vapor=[];s.anim=[];s.aves=[];s.spray=[]
    def pon(s,o,x,y,rot=0,sc=1.,z=None,dz=0.): 
        M=T(x,y,(float(s.h(np.array([x]),np.array([y]))[0]) if z is None else z)+dz)@R('z',rot)@S(sc); s.m.join(o,M); return M
    def planta(s,v,Ms,var=None):
        if len(Ms): s.v.esparce(v,Ms,var)
    def fin(s):
        if s.m.n: s.o.append(s.m.obj(s.n+'_obra'))
        if s.v.V: s.o.append(s.v.obj(s.n+'_veg'))
        return s
    def z(s,x,y): return float(s.h(np.array([x*1.]),np.array([y*1.]))[0])
VAR=[{}, {'rama_a':'rama_b'},{'rama_b':'rama_c'},{'rama_a':'rama_d'}]
def libre(P,r=0.):
    """evita la zona central, casas y caminos. P: [(x,y,radio)]"""
    A_=np.array(P,float).reshape(-1,3); return lambda x,y:np.all(np.hypot(x[:,None]-A_[:,0],y[:,None]-A_[:,1])>A_[:,2]+r,1)
def bosque(L,ok,rng,n,seed,H=(12,18),cr=5.,near=70,mats=('rama_a','rama_b'),dmin=4.,palmas=.2,sub=True,cen=(0,0),sz=2.3,nl=150):
    """selva: arboles con detalle cerca, sencillos lejos"""
    P=puntos(n,*rng,lambda x,y:ok(x,y)&GU.via(L.n,x,y,cr+4.5),seed,dmin); d=np.hypot(P[:,0]-cen[0],P[:,1]-cen[1]); r=rs(seed); pk=r.rand(len(P))<palmas; ce=d<near
    for k in range(3):
        q=P[(~pk)&ce][k::3]; L.planta(arbol(seed+k,H[0]+(H[1]-H[0])*k/2,cr*(.9+.12*k),mats,240,.42,.26,0,sz),dispersa(q,L.h,seed+k,.8,1.25),VAR)
        q=P[(~pk)&~ce][k::3]; L.planta(arbol(seed+k,H[0]+(H[1]-H[0])*k/2,cr*1.1,mats,nl//3,.40,.26,1,sz*1.75,bl=5),dispersa(q,L.h,seed+k,.85,1.3),VAR)
    for k in range(2):
        L.planta(palma(seed+k,H[0]*.72,15,3.0),dispersa(P[pk&ce][k::2],L.h,seed,.8,1.25)); L.planta(palma(seed+k,H[0]*.85,9,3.6,lod=1),dispersa(P[pk&~ce][k::2],L.h,seed,.8,1.25))
def sotobosque(L,ok,rng,n,seed,esc=1.,mats=('helecho','pasto','yuca'),dmin=.5):
    P=puntos(n,*rng,ok,seed,dmin); a=len(P)//4; L.planta(roseta(seed,'helecho',11,1.2,.24,1.2,.4,1.3),dispersa(P[:a],L.h,seed,.7*esc,1.4*esc)); L.planta(roseta(seed+1,'hoja',13,1.7,.17,1.35,.6,1.1),dispersa(P[a:2*a],L.h,seed,.7*esc,1.3*esc)); L.planta(mata(seed+2,'rama_a',7,1.2,1.5,.5,.8),dispersa(P[2*a:3*a],L.h,seed,.7*esc,1.5*esc),[{},{'rama_a':'rama_b'},{'rama_a':'rama_c'}]); L.planta(mata(seed+3,'pasto',6,.8,1.0),dispersa(P[3*a:],L.h,seed,.7*esc,1.3*esc))
def hierba(L,ok,rng,n,seed,mat='pasto',H=.35,W_=.5,dmin=0.,k=5):
    if n>200: n,H,W_=int(n*4.5),H*.72,W_*.72
    elif H<.6: n,H,W_=n*4,H*.45,W_*.55
    P=puntos(n,*rng,ok,seed,dmin); [L.planta(mata(seed+i,mat,k,H,W_),dispersa(P[i::3],L.h,seed+i,.55,1.35)) for i in range(3)]
def rocas(L,P,s0=.3,s1=1.,mat='roca',seed=0):
    r=rs(seed)
    for i,(x,y) in enumerate(P): q=r.uniform(s0,s1); L.m.join(piedra(i%7+seed,(1,r.uniform(.6,.95),r.uniform(.45,.75)),mat),T(x,y,L.z(x,y)+q*.12)@R('z',r.uniform(0,360))@S(q))
# =============================================================== TAINOS
def taino():
    L=Lugar('taino'); xs=lambda y:2.6+.10*y-.0014*y*y+1.1*np.sin(y*.11)*sm(y,8,40)-np.where(y<0,.004*y*y,0)
    def h0(X,Y):
        d=xs(Y)-X; l=np.where(d>0,.062*d-.0*d,.085*d); l=np.where(d>0,1.5*(1-np.exp(-np.maximum(l,0)/1.5)),-7*(1-np.exp(np.minimum(l,0)/7))); return l+.05*(ruido(X,Y,6,1)-.5)*sm(d,1,4)+.45*(ruido(X,Y,45,2)-.4)*sm(d,14,40)+np.clip(d-70,0,400)*.12*ruido(X,Y,200,4)+monte(X,Y,-260,420,260,95,1.3,.3,4)*sm(d,0,60)
    z0=float(h0(np.array([0.]),np.array([0.]))[0]); L.h=lambda X,Y:h0(X,Y)-z0; wl=GU.AMB['taino']['agua']['z']
    casas=[(-5.6,14.5,2.5,-55),(-10.5,23,2.7,-30),(-4.6,31,2.5,-60),(-16.5,13,2.6,-10),(-19,29,2.9,0),(-9,41,2.6,-70),(-2.8,50,2.4,-60)]; bt=(-11.2,33.,9.,15.)
    def paint(X,Y,H,sl,S,i):
        d=xs(Y)-X; n=ruido(X,Y,7,8); im=S('Ground080' if 0 else 'Ground054',2.2,1.05,1.0,'#dcc7a0'); w=sm(d+2.5*(n-.5),.2,1.6); im=im*(.66+.34*w)[...,None]*np.where(w[...,None]<1,[.96,.98,1.0],1.)
        g=mez(S('Grass004',1.8,.95,1.0,'#6f7f3a'),S('Ground037',2.5,1,1,'#7a7a45'),sm(ruido(X,Y,13,9),.4,.65)); gw=sm(d+9*(n-.5)+3*(ruido(X,Y,2.2,6)-.5),9.,13.5); pl=np.maximum(camino(X,Y,[(-1.5,6),(-7,18),(-9,28),(-6,40)]),0); pw=1-sm(pl+1.6*(n-.5),.9,2.); cw=np.max([1-sm(np.hypot(X-c[0],Y-c[1])+1.5*(n-.5),c[2]+.9,c[2]+2.2) for c in casas],0); bw=rect(X,Y,*bt,0,.4); gw=gw*(1-np.maximum(np.maximum(pw,cw),bw)); im=mez(im,g,gw); im=mez(im,S('Ground048',2.4,1.,1.,'#b9966a'),np.maximum(np.maximum(pw,cw)*.75*sm(d,6,12),bw*.95)); 
        co=rect(X,Y,-24,43,15,17,0,.6); im=mez(im,S('Ground068',2.2,1,1,'#7a5636'),co); im=mez(im,S('Rock058',6,1,.8,'#5f6a40'),sm(sl,.35,.6)*sm(d,60,90)); im=mez(im,S('Grass001',9,1,.8,'#4a5c2c'),sm(d,40,80)*.8); u=sm(-d,.0,3.); return im*(1-.12*u)[...,None]
    L.o+=terreno('taino',L.h,paint,24,140,1600)
    for i,(x,y,r,p) in enumerate(casas): L.pon(choza(r,1.8,r*1.12,'cana','paja' if i%2 else 'paja_c',p,7,i),x,y)
    for i in range(16):   # piedras del batey
        a=(i%8)/7; L.pon(piedra(i,(.28,.13,.62),'piedra',.10),bt[0]+(-1 if i<8 else 1)*bt[2]/2,bt[1]-bt[3]/2+bt[3]*a,90,rs(i).uniform(.8,1.2),dz=.35)
    # conucos: montones de tierra con yuca
    r=rs(3); M=[]
    for i in range(6):
        for j in range(6): x,y=-30.5+i*2.5+r.uniform(-.2,.2),35.5+j*2.7; L.m.join(piedra(1,(.95,.95,.38),'monton',.06),T(x,y,L.z(x,y))); M+=[T(x+r.uniform(-.4,.4),y+r.uniform(-.4,.4),L.z(x,y)+.25)@R('z',r.uniform(0,360))@S(r.uniform(.7,1.)) for _ in range(3)]
    L.planta(mata(1,'yuca',6,1.7,1.5),M)
    # canoas y hamacas
    L.pon(canoa(7.5,.85,.55,remos=2),4.4,11.5,16,dz=.02); L.pon(canoa(6,.75,.5),2.3,17.5,24,dz=.0); L.anim.append(dict(mb=canoa(8.5,.95,.6,remos=1),p=(9.5,25,wl-.18),rot=35,tipo='flota')); L.anim.append(dict(mb=canoa(7,.8,.55),p=(16,42,wl-.18),rot=70,tipo='flota'))
    for (x,y,r_) in ((-3.7,8.6,12),(-14,20,60)): L.pon(hamaca(2.8),x,y,r_,dz=1.25); [L.m.tube([(x+cos(radians(r_))*q,y+sin(radians(r_))*q,-.3),(x+cos(radians(r_))*q*1.04,y+sin(radians(r_))*q*1.04,1.9)],.07,'palo',8) for q in (-1.85,1.85)]
    [L.pon(olla(.2+.05*i),-4.0-.55*i,12.0-.3*(i%2),0) for i in range(3)]; L.pon(cesto(.26,.3,f=['#c8b080','#8a5a34']),-3.0,11.6)
    L.pon(fogata(),-2.6,14.6); L.fuego.append((-2.6,14.6,L.z(-2.6,14.6)+.1,.75)); L.humo+= [(-10.5,23,4.9,1.6),(-19,29,5.2,1.6)]
    P=[(-2.2,6.9),(-4.9,10.2),(-7.6,8.5),(1.6,21.5),(-1.2,24),(2.6,33),(-7.4,27),(-13,17),(-20,20),(1.2,44),(-15,46),(4.,58),(-11,6),(-16,4),(-3.9,38)]+[tuple(p) for p in puntos(110,-120,2,8,200,lambda x,y:(xs(y)-x>3)&(xs(y)-x<70)&~((x>-34)&(y<54)),5,4.)]
    for k in range(4): L.planta(palma(k,7.5+k*.9,18,3.1),dispersa(P[k::4],L.h,k,.8,1.2))
    ok=libre([(c[0],c[1],c[2]+1.) for c in casas]+[(bt[0],bt[1],10.5),(-24,43,12),(0,0,7),(-3.7,8.6,2.2)]); on=lambda x,y:ok(x,y)&(xs(y)-x>11)&(camino(x,y,[(-1.5,6),(-7,18),(-9,28),(-6,40)])>1.5)
    sotobosque(L,on,(-60,0,3,80),240,4,.8,dmin=.9); hierba(L,lambda x,y:on(x,y),(-22,0,3,40),900,5,'pasto',.34,.5); hierba(L,lambda x,y:ok(x,y)&(xs(y)-x>7)&(xs(y)-x<12),(-14,2,2,40),70,8,'pasto',.4,.5)
    bosque(L,lambda x,y:(xs(y)-x>45)&(np.hypot(x,y)>40),(-420,0,20,460),520,7,near=60,palmas=.35,dmin=7,cr=6)
    rq=rs(77); PS=[(x,y) for x,y in zip(rq.uniform(-6,4,130),rq.uniform(-6,9,130)) if np.hypot(x,y)>1.5]; rocas(L,PS[:70],.02,.055,'concha',3); rocas(L,PS[70:],.02,.07,'roca',4); rocas(L,[(3.0,6.2),(3.9,8.3),(7.5,60),(9,63),(-1.5,75)],.15,.5,'roca',2); L.aves=[(20,60,16,7),(-10,90,22,5)]; return L.fin()
# =============================================================== AZTECAS
def azteca():
    L=Lugar('azteca'); isla=lambda X,Y:np.hypot((X)/86,(Y-128)/84); wl=GU.AMB['azteca']['agua']['z']; CH=[]
    for sx in (-1,1):
        for i in range(3):
            for j in range(4): CH.append((sx*(12.5+i*9.6),3.5+j*9.8,7.0,8.0))
    can=lambda X,Y:np.min([np.abs(np.abs(X)-31),np.abs(Y-88+0*X)+np.where(np.abs(X)<12,9,0),np.abs(Y-170)],0)
    def h(X,Y):
        X,Y=np.asarray(X,float),np.asarray(Y,float); b=-3.2+.3*ruido(X,Y,20,1); c=rect(X,Y,0,-60,11.6,250,0,.28); m=sm(1-isla(X,Y),-.01,.03)*sm(can(X,Y),2.6,3.1); q=np.zeros_like(X)
        for x,y,w,d in CH: q=np.maximum(q,rect(X,Y,x,y,w,d,0,.35))
        z=np.maximum(np.maximum(b+(0-b)*c,b+(0-b)*m),b+(-.62-b)*q); r=np.hypot(X,Y-60); f=sm(r,430,760); z=z+f*(3.6+26*ruido(X,Y,260,3)**1.5+60*sm(r,900,1500)*ruido(X,Y,420,6)); return z+monte(X,Y,250,1330,560,335,1.12,.16,3,.035)+monte(X,Y,-270,1380,430,250,.95,.30,9)+monte(X,Y,-130,1420,330,215,.95,.3,12)
    L.h=h
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,9,3); c=rect(X,Y,0,-60,11.6,250,0,.3); isl=sm(1-isla(X,Y),-.01,.03); im=S('Ground003' if 0 else 'Ground048',3,1,.75,'#5a4a34'); pis=mez(S('PavingStones138',3.0,.8,1.,'#c4b69a'),S('PaintedPlaster017',4,.8,1,'#cdbd9d'),.35+.5*sm(n,.35,.7)); im=mez(im,pis,np.maximum(c,isl)); im=mez(im,S('Ground068',2,1,1,'#4a3524'),np.max([rect(X,Y,x,y,w,d,0,.3) for x,y,w,d in CH],0)); im=mez(im,S('PaintedPlaster017',2,.9,1,'#a84a34'),c*(np.abs(np.abs(X)-5.1)<.16)*1.)
        far=sm(np.hypot(X,Y-60),400,560); g=mez(S('Grass004',14,.9,.8,'#6a7440'),S('Ground037',22,1,.9,'#7a7048'),sm(ruido(X,Y,180,5),.4,.6)); g=mez(g,S('Rock035',60,.8,.8,'#6c655e'),sm(H+26*(n-.5),70,135)); g=mez(g,S('Snow006',60,.6,1.,'#f2f4f8'),sm(H+50*(ruido(X,Y,90,6)-.5),165,205)); return mez(im,g,far)
    L.o+=terreno('azteca',h,paint,24,170,2000,(4096,4096,4096),(260,340,420),(0,0))
    tm=templo_mayor(); L.pon(tm,0,118,0,1.15,0)
    for x,y,w,hh,c,r in ((-24,84,13,7,'azul',90),(24,80,12,6.5,'ocre',-90),(-46,120,17,10,'rojo',45),(46,116,17,10,'azul',-45),(-20,160,16,10,'ocre',0),(24,158,16,9,'rojo',0),(-52,88,11,5.5,'rojo',90),(54,86,11,6,'ocre',-90)): L.pon(templo_az(w,hh,c),x,y,r,1,0)
    r=rs(2); P=puntos(170,-80,80,48,200,lambda x,y:(isla(x,y)<.95)&(np.abs(x)>8.5)&~((np.abs(x)<34)&(y>92)&(y<150))&(can(x,y)>6.2)&libre([(-24,84,11),(24,80,10),(-46,120,14),(46,116,14),(-20,160,13),(24,158,13),(-52,88,9),(54,86,9)])(x,y),3,7.6)
    for i,(x,y) in enumerate(P): L.pon(casa_az(r.uniform(4.6,7),r.uniform(4,5.6),r.uniform(2.5,3.3),['rojo','azul','ocre','rojo','cal2'][i%5],i,1+(r.rand()<.4)),x,y,r.choice([0,90,-90,180]) if y>70 else (0 if abs(x)>12 else (90 if x<0 else -90)),1,0)
    # pretil de la calzada, braseros y chinampas
    for y in range(-36,46,6): 
        for sx in (-1,1): L.m.box(.55,.55,.62,'cal2',T(sx*5.35,y,.28),.03,.5); L.m.lathe([(0,.0),(.2,0),(.16,.12),(.30,.42),(.26,.40),(0,.26)],'olla_b',16,T(sx*5.35,y,.59))
        L.fuego+= [(sx*5.35,y,.95,.55) for sx in (-1,1)] if y>-12 else []
    for k,(x,y,w,d) in enumerate(CH):
        M=[T(x+a,y+b,-.62)@R('z',r.uniform(0,360))@S(r.uniform(.8,1.1)) for a in np.arange(-w/2+.7,w/2-.4,.95) for b in np.arange(-d/2+.8,d/2-.6,.75)]
        if k%3==0: L.planta(maiz(k%4),M[::1])
        elif k%3==1: L.planta(mata(k,'rama_c',6,.6,.75),M)
        else: L.planta(mata(k,'yuca',5,.75,.8),M)
        for sx in (-1,1): 
            for sy in (-.5,0,.5): L.planta(arbol(k%2,7.5,1.25,('rama_b','rama_d'),70,.35,.10,0,1.0,bl=5),[T(x+sx*(w/2-.15),y+sy*(d-.6),-.7)@S(1,1,r.uniform(.85,1.1))])
        L.m.join(empalizada([(x-w/2,y-d/2,-1.6),(x+w/2,y-d/2,-1.6),(x+w/2,y+d/2,-1.6),(x-w/2,y+d/2,-1.6),(x-w/2,y-d/2,-1.6)],1.12,.055,.42,k))
    hierba(L,lambda x,y:(np.abs(np.abs(x)-6.35)<.35),(-7,7,-6,46),150,3,'pasto',1.0,.6)
    for (x,y,rt,l) in ((7.6,7,6,6),(-7.5,13,-4,6.5),(7.7,24,3,6),(-22,34,80,6),(31,60,0,7),(-40,30,60,6)): L.anim.append(dict(mb=canoa(l,.85,.5,remos=1),p=(x,y,wl-.16),rot=rt,tipo='flota',v=.5))
    L.humo+=[(-6,118+4,40,3.),(6,122,40,3.),(-24,84,11,2),(46,116,15,2.4),(-60,70,4,1.6)]; L.aves=[(10,100,46,9),(-20,60,24,5)]; return L.fin()
# =============================================================== MAYAS
def maya():
    L=Lugar('maya'); 
    def h(X,Y): r=np.hypot(X,Y-30); return .10*(ruido(X,Y,8,1)-.5)*sm(np.hypot(X,Y),3,9)+sm(r,55,140)*7*ruido(X,Y,80,3)+sm(r,300,900)*60*ruido(X,Y,330,5)
    L.h=lambda X,Y:h(X,Y)-0.; pl=lambda X,Y:np.maximum(np.maximum(rect(X,Y,1,22,17,56,0,.6),rect(X,Y,4,46,46,36,0,.8)),rect(X,Y,0,-20,5,60,0,.5))
    casas=[(8.6,11.5,-20),(-9.4,12.5,25),(12.5,20,-60),(-13.5,23,50),(-20,8,30),(19,9,-30)]; edif=[(6,66,17),(-23,92,15),(-17,46,16),(27,50,13),(34,96,14)]
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,5,8); im=mez(S('Ground037',2.4,1,.95,'#5c5a34'),S('Grass001',2,1,.85,'#4c5e28'),sm(ruido(X,Y,11,3),.40,.62)); im=mez(im,S('LeafSet030' if 0 else 'Ground003',2,1,.9,'#54432c'),sm(ruido(X,Y,17,6),.55,.7)*.8); w=pl(X,Y)*sm(n+.35*(ruido(X,Y,1.2,4)-.5),.02,.16); im=mez(im,mez(S('PavingStones128',2.6,.35,1,'#cfc2a2'),S('PaintedPlaster017',3,.6,1,'#dccfb0'),.35+.5*sm(ruido(X,Y,6,9),.40,.62)),w); cw=np.max([1-sm(np.hypot(X-c[0],Y-c[1])+1.6*(n-.5),3.0,4.4) for c in casas],0); return mez(im,S('Ground048',2.2,1,1,'#9c7c54'),cw*(1-w)*.9)
    L.o+=terreno('maya',L.h,paint,24,130,1300)
    L.pon(piramide_maya(27,25,9),6,66,0,1,0); L.pon(piramide_maya(24,30,9),-23,92,12,1,0); L.pon(palacio_maya(20,6),-17,46,55,1,0); L.pon(piramide_maya(20,15,6),27,50,-20,1,0); L.pon(piramide_maya(24,33,10),34,98,-8,1,0)
    for i,(x,y,p) in enumerate(casas): L.pon(nave(6.4,3.9,1.7,2.5,'paja_v' if i%2 else 'paja','cana',True,6,i),x,y,p)
    for i,(x,y) in enumerate(((-3.4,8.5),(3.6,8.5),(-3.4,17),(3.6,17),(-3.4,26),(3.6,26))): L.m.prism([(-.42,-.12),(.42,-.12),(.42,.12),(-.42,.12)],1.75,'estela',T(x,y,0),uv=.5); L.m.box(.62,.03,1.5,'friso_my',T(x,y-.135,.9),0,.42); L.m.cyl(.55,.28,'cal2',24,T(x,y-1.1,0)) 
    L.fuego+=[(-3.4,7.4,.42,.6),(3.6,7.4,.42,.6)]; L.humo+=[(-3.4,7.4,.8,.5),(3.6,7.4,.8,.5),(6,62,29,2.6),(-23,88,34,2.6),(8.6,11.5,4.3,1.2),(-13.5,23,4.3,1.3)]
    ob=[(c[0],c[1],4.) for c in casas]+[(a,b,c) for a,b,c in edif]; ok0=libre(ob); ok=lambda x,y:ok0(x,y)&(pl(x,y)<.05)&(np.hypot(x,y)>6)
    ce=arbol(5,30,10,('rama_a','rama_b'),620,.66,.95,0,3.2,True); L.planta(ce,[T(-10.8,31,0)@S(.92),T(16,33,0)@R('z',120)@S(.95),T(-34,64,0)@S(1.1),T(47,70,0)@S(1.1)])
    bosque(L,lambda x,y:ok(x,y)&((np.abs(x)>12)|(y>95)|(y<-16)),(-150,150,-60,240),900,3,(13,20),5.5,60,dmin=4.6,palmas=.22); bosque(L,lambda x,y:np.hypot(x,y-60)>170,(-420,420,-120,700),1100,9,(16,24),8.,1,dmin=9,palmas=.1)
    sotobosque(L,ok,(-34,34,-12,60),620,4,.9,dmin=.7); hierba(L,lambda x,y:ok(x,y),(-16,16,-4,40),1100,5,'pasto',.32,.5); hierba(L,lambda x,y:(pl(x,y)>.4)&(np.hypot(x,y)>1.2)&(ruido(x,y,5,8)<.36),(-8,8,-6,40),160,6,'pasto',.18,.3)
    [L.pon(maizal,0,0) for maizal in []]; r=rs(1); L.planta(maiz(1),[T(a,b,0)@R('z',r.uniform(0,360))@S(r.uniform(.85,1.1)) for a in np.arange(15,24,1.) for b in np.arange(-6,4,1.)]); [L.pon(olla(.2),x,y) for x,y in ((6.4,9.6),(6.9,9.3),(-7.2,10.4))]; L.pon(cesto(.27,.3,f=['#c8a040','#d8c070']),5.9,9.9); L.aves=[(5,50,30,7),(-20,70,38,6)]; return L.fin()
# =============================================================== INCAS
def inca():
    L=Lugar('inca')
    def esc_(z,st,b=.20): q=z/st; f=np.floor(q); return (f+sm(q-f,1-b,1.))*st
    def h(X,Y):
        X,Y=np.asarray(X,float),np.asarray(Y,float); n=3.*(ruido(X,Y,60,2)-.5); d=X-(7.5+.05*Y); r=np.where(d>0,-.80*d,0); lf=np.clip(-X-(8+.10*np.clip(Y,-40,80)),0,400)*.62; z=np.where(d>0,esc_(r+n*.3*sm(d,0,8),2.1,.22),esc_(lf+0*n,2.1,.22)); fr=sm(np.abs(X-10)+.8*np.abs(Y-20),70,130); suave=np.where(d>0,r*1.15,lf*1.25)+22*(ruido(X,Y,70,5)-.5); z=z*(1-fr)+suave*fr; z=z-sm(Y,60,130)*np.clip(Y-60,0,400)*.55*(np.abs(X)<400)-sm(-Y,20,80)*np.clip(-Y-20,0,300)*.8; z=np.maximum(z,-150+30*ruido(X,Y,120,8))
        r1=ruido(X,Y,150,4); z=np.maximum(z,-170+monte(X,Y,42,330,185,335,.85,.35,3)); z=np.maximum(z,-170+monte(X,Y,-150,420,230,330,.95,.35,7)); z=np.maximum(z,-170+monte(X,Y,240,560,300,370,1.,.4,17)); z=np.maximum(z,-150+monte(X,Y,-420,700,420,430,1.,.4,21))
        for cx,cy,rr,hh,s_ in ((-60,1500,620,560,31),(420,1600,600,520,37),(-560,1500,560,500,41),(160,1750,520,640,43)): z=np.maximum(z,-120+monte(X,Y,cx,cy,rr,hh,1.05,.42,s_))
        return z
    L.h=h
    casas=[(-5.6,11.5,72,6.4),(-6.6,21,80,6.6),(4.7,17.5,-78,5.6),(-1.2,33,0,8),(-15,13,80,6),(-16.5,24,84,6.4),(4.2,27,-84,5.4),(-26,20,84,6)]
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,6,8); im=mez(S('Grass004',2,1,.95,'#76803e'),S('Grass005',2.4,1,.9,'#6a7a3a'),sm(ruido(X,Y,14,3),.40,.62)); d=X-(7.5+.05*Y); pla=sm(-d,-.3,.6)*sm(X+8.2+.10*Y,0,.6)*sm(44-Y,0,3)*sm(Y+18,0,3); im=mez(im,mez(S('PavingStones138',2.8,.7,1,'#a59c8a'),S('Ground048',2.4,.9,1,'#a18a66'),sm(n,.45,.62)),pla*.95); near=1-sm(np.abs(X-10)+.8*np.abs(Y-20),75,120)
        st=S('inca_foto',2.4,1,1.,None) if i<2 else S('Rock035',3,1,.8,'#8a8478'); im=mez(im,st,sm(sl,.75,1.1)*near*sm(np.abs(X)+0,5,7)); far=1-near; g=mez(S('Grass001',16,1,.8,'#56662f'),S('Ground037',30,1,.8,'#6a6a3c'),sm(ruido(X,Y,90,5),.4,.6)); g=mez(g,S('Rock058',45,.9,.85,'#6a675e'),sm(sl+.5*(ruido(X,Y,40,6)-.5),.95,1.35)); im=mez(im,g,far); al=sm(Y,1000,1200); im=mez(im,S('Rock030',90,.6,.9,'#6d6a6a'),al*.9); return mez(im,S('Snow006',70,.5,1,'#f0f3f8'),al*sm(H+120*(ruido(X,Y,120,7)-.5)-60*np.clip(sl-1.4,0,2),130,215))
    import kit; kit._t['inca_foto',1024]=cv2.imread(GEN+'inca_m.png')[...,::-1].astype(np.float32)/255
    L.o+=terreno('inca',h,paint,24,150,2300,(4096,4096,4096),(300,330,440))
    for i,(x,y,rt,l) in enumerate(casas): L.pon(casa_inca(l,4.4,2.5,2.7,i),x,y,rt)
    L.pon(muro_inca(9,1.1),-1,24.5,0); L.pon(muro_inca(7,.9),6.6,10,84); 
    r=rs(5); L.anim+= [dict(mb=llama(),p=(3.1,7.4,0),rot=-50,tipo='llama'),dict(mb=llama('vellon2','#3a241a'),p=(4.4,9.6,0),rot=70,tipo='llama'),dict(mb=llama(),p=(1.2,14.8,0),rot=-20,tipo='llama')]; L.pon(llama(),12.,9,60); L.pon(llama('vellon2','#3a241a'),14.5,13,20); L.pon(llama(),-12,17,20)
    # cultivos en andenes
    M=[];M2=[]
    P=puntos(2600,8,44,-24,66,lambda x,y:np.abs(np.gradient(h(x,y)))*0+1>0,3,.0); z=h(P[:,0],P[:,1]); z2=h(P[:,0]+.5,P[:,1]); k=np.abs(z-z2)<.12; P=P[k]; L.planta(maiz(1,1.7),dispersa(P[:520],h,1,.6,1.)); L.planta(mata(2,'rama_c',5,.55,.7),dispersa(P[520:1300],h,2,.6,1.2)); L.planta(mata(3,'ichu',5,.5,.5),dispersa(P[1300:1700],h,2,.6,1.2))
    P=puntos(900,-46,-8,-16,60,lambda x,y:x<100,4,.0); z=h(P[:,0],P[:,1]); k=np.abs(z-h(P[:,0]-.6,P[:,1]))<.12; P=P[k]; L.planta(mata(2,'rama_a',5,.55,.7),dispersa(P[:400],h,2,.6,1.2)); hierba(L,lambda x,y:(np.abs(x)>4.9)&(np.abs(x)<8),(-8,8,-8,40),240,5,'ichu',.34,.35)
    bosque(L,lambda x,y:(np.abs(x-10)+.8*np.abs(y-20)>85)&(h(x,y)<95),(-300,330,-60,520),1100,9,(7,11),4.5,1,dmin=6,palmas=0.,mats=('rama_b','rama_d'))
    [L.pon(olla(.24,'#a8502c','#e8dcc0'),x,y) for x,y in ((-3.2,7.6),(-3.55,8.1))]; L.pon(cesto(.3,.32,f=['#d8a030','#e8d8a0','#7a2a3a']),-2.7,8.0); L.humo+=[(-6.6,21,5.4,1.4),(4.7,17.5,5.2,1.3),(-16.5,24,9.8,1.4)]; L.aves=[(20,70,24,3)]; return L.fin()
# =============================================================== GUARANIES
def guarani():
    L=Lugar('guarani'); yr=lambda X:30+.12*X+4*np.sin(X*.05); an=44
    def h(X,Y): d=Y-yr(X); v=sm(d,-6,1.5)*sm(an-d,-1.5,9); r=np.hypot(X,Y); return .12*(ruido(X,Y,7,1)-.5)*sm(r,3,8)+1.1*(ruido(X,Y,50,2)-.5)*sm(r,14,40)*(1-v)-4.6*v+sm(d,an+6,an+90)*7*ruido(X,Y,90,4)+sm(np.hypot(X,Y),300,900)*70*ruido(X,Y,380,6)
    L.h=h; casas=[(8.8,17.5,62,13,5.2),(-13.5,21.5,-52,12,5),(20,3,85,12,5)]; mz=(-8.6,8.2,7.,8.)
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,6,8); cl=1-sm(np.hypot(X-0,(Y-9)*1.0)+9*(ruido(X,Y,16,3)-.5),19,25); im=mez(S('Ground067',2.3,1.15,1,'#a4502a'),S('Ground048',3,1,1,'#b0603a'),sm(n,.42,.62)); g=mez(S('Ground037',2.4,1,.9,'#54522c'),S('Grass001',2.2,1,.85,'#4a5a26'),sm(ruido(X,Y,9,4),.4,.62)); im=mez(g,im,np.maximum(cl,sm(sl,.25,.5)*(1-sm(Y-yr(X),20,30)))); im=mez(im,S('LeafSet030' if 0 else 'Ground003',2.2,1,1,'#7a4a2c'),sm(ruido(X,Y,3.2,5),.56,.68)*.55); return im*(1-.35*sm(-H,1.1,2.0))[...,None]
    L.o+=terreno('guarani',h,paint,24,140,1300)
    for i,(x,y,rt,l,w) in enumerate(casas): L.pon(nave(l,w,.7 if i else .9,3.3,'paja_v' if i!=1 else 'paja','cana',True,8,i,puerta=False),x,y,rt); a=radians(rt); q=MB(); q.box(1.2,.5,1.9,'#120d09',T(0,-w/2-.12,.85)); [q.tube([(s_*.68,-w/2-.48,-.2),(s_*.68,-w/2-.42,2.0)],.075,'palo',7) for s_ in (-1,1)]; q.tube([(-.85,-w/2-.46,1.95),(.85,-w/2-.46,1.95)],.07,'palo',7); L.pon(q,x,y,rt)
    r=rs(4); M=[T(x+r.uniform(-.12,.12),y+r.uniform(-.12,.12),L.z(x,y))@R('z',r.uniform(0,360))@S(r.uniform(.85,1.12)) for x in np.arange(-12,-4.7,.85) for y in np.arange(4.6,12.2,.62)]; [L.planta(maiz(k),M[k::4]) for k in range(4)]; M=[T(x,y,L.z(x,y))@R('z',r.uniform(0,360))@S(r.uniform(.8,1.1)) for x in np.arange(6.5,13,1.2) for y in np.arange(3.,9.5,1.1)]; L.planta(mata(1,'yuca',6,1.7,1.5),M)
    wl=GU.AMB['guarani']['agua']['z']; L.pon(canoa(7,.8,.55,remos=1),1.8,24.8,78,dz=.12); L.pon(canoa(6.4,.8,.5),-3.6,25.2,100,dz=.10); L.anim.append(dict(mb=canoa(8,.9,.55,remos=2),p=(-1,42,wl-.18),rot=80,tipo='flota',v=.9,gente=2)); L.anim.append(dict(mb=canoa(7,.8,.5),p=(12,35,wl-.18),rot=100,tipo='flota'))
    L.pon(fogata(.5),2.9,9.6); L.fuego.append((2.9,9.6,.12,.95)); L.pon(fogata(),-4.6,16.5); L.fuego.append((-4.6,16.5,.12,.8)); L.humo+=[(2.9,9.6,1.,.7),(-4.6,16.5,1.,.7),(8.8,17.5,4.2,1.7),(-13.5,21.5,4.2,1.6)]
    [L.pon(olla(.24,'#9a5230','#e2d2b0'),x,y) for x,y in ((3.8,10.3),(4.3,10.0),(4.2,10.7))]; [L.pon(cesto(.27,.32,f=['#d8b040','#c8a030']),x,y) for x,y in ((-3.6,6.6),(-3.9,7.3))]; L.pon(hamaca(2.7,'mimbre'),-1.5,18.3,8,dz=1.2); [L.m.tube([(-1.5+q,18.3+q*.14,-.3),(-1.5+q*1.03,18.3+q*.145,2.)],.075,'palo',8) for q in (-1.8,1.8)]
    ob=libre([(c[0],c[1],7.5) for c in casas]+[(mz[0],mz[1],5.5),(9.7,6.2,5)]); ok=lambda x,y:ob(x,y)&((np.hypot(x,(y-9))>17))&~((y-yr(x)>-3.5)&(y-yr(x)<an+2)); of=lambda x,y:ok(x,y)&((np.hypot(x,y-9)>21))
    ce=arbol(6,27,9,('rama_a','rama_b'),560,.62,.8,0,3.,True); L.planta(ce,[T(-17,33,0)@S(.9),T(19,30,0)@S(.9),T(-9,82,0)@S(1.15),T(24,92,0)@S(1.1)])
    bosque(L,of,(-110,110,-60,150),900,5,(14,22),5.4,64,dmin=4.2,palmas=.28); bosque(L,lambda x,y:(np.hypot(x,y-60)>120)&~((y-yr(x)>-3)&(y-yr(x)<an+2)),(-420,420,-100,640),900,11,(17,24),8.,1,dmin=9,palmas=.15)
    sotobosque(L,ok,(-34,34,-12,96),760,6,1.05,dmin=.7); hierba(L,lambda x,y:ob(x,y)&(np.hypot(x,y-9)>12)&(y-yr(x)<-2),(-20,20,-8,30),500,7,'pasto',.34,.5); hierba(L,lambda x,y:np.abs(y-yr(x)+3.0)<1.,(-30,30,18,36),160,8,'pasto',.9,.7); L.aves=[(0,60,18,7),(-15,48,14,4)]; return L.fin()
# =============================================================== MAPUCHES
def mapuche():
    L=Lugar('mapuche'); la=lambda X,Y:np.hypot((X-14)/150,(Y-135)/88)
    def h(X,Y):
        r=np.hypot(X,Y); z=.16*(ruido(X,Y,9,1)-.5)*sm(r,3,9)+2.2*(ruido(X,Y,55,2)-.5)*sm(r,12,50)+np.clip(np.abs(X-10)-60,0,900)*.10*ruido(X,Y,160,4)*1.2; q=la(X,Y); z=z-sm(Y,20,52)*2.0; l=sm(q,1.06,.86); z=z*(1-l)-7*l; f=sm(q,1.02,2.2); z=z+f*sm(Y,150,420)*58*ruido(X,Y,210,5)**1.2; d=np.hypot(X-40,Y-1050)/600; a=np.arctan2(Y-1050,X-40); q=np.clip(1-d,0,1); v=400*q**1.75; v=np.where(d<.045,np.minimum(v,400*.955**1.75-(.045-d)*260),v); v=v+(K.suave(np.cos(a)*260,np.sin(a)*260,42,3)-.5)*30*np.clip(d*7,0,1)*q*(1-.5*q); return z+v+monte(X,Y,-430,900,430,95,1.,.30,9)+monte(X,Y,560,900,400,85,1.,.30,12)
    L.h=h; casas=[(-6.4,15.5,35,8,5.4),(7.8,22.5,-40,8.5,5.6),(-15,32,20,8.5,5.6),(16,39,-20,8,5.2),(-27,20,60,8,5.4)]
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,6,8); im=mez(S('Grass004',2,1.1,1.05,'#74883a'),S('Grass005',2.3,1.1,1,'#66803a'),sm(ruido(X,Y,13,3),.40,.62)); im=mez(im,S('Ground003',2,1,1,'#5e5030'),sm(ruido(X,Y,8,6),.60,.72)*.6); p=camino(X,Y,[(.4,-14),(0,4),(-1.2,14),(1.5,24),(2,44)]); w=1-sm(p+1.4*(n-.5),.45,1.2); cw=np.max([1-sm(np.hypot(X-c[0],Y-c[1])+2*(n-.5),3.8,5.2) for c in casas],0); im=mez(im,S('Ground048',2.2,1,1,'#8a6c48'),np.maximum(w*.9,cw*.8)); im=mez(im,S('Gravel022',1.5,.7,1,'#86806f'),sm(-H,1.75,2.3)*(1-sm(np.hypot(X,Y),260,300))); far=sm(np.hypot(X-14,Y-100),200,330); g=mez(S('Grass001',26,1,.7,'#3e5030'),S('Ground037',40,1,.8,'#4a5634'),sm(ruido(X,Y,120,5),.4,.6)); im=mez(im,g,far); v=sm(600-np.hypot(X-40,Y-1050),0,40); im=mez(im,S('Rock035',60,.7,.8,'#5a5658'),v*sm(H+60*(ruido(X,Y,70,6)-.5),70,120)); return mez(im,S('Snow006',60,.5,1,'#f4f6fa'),v*sm(H+80*(ruido(X,Y,60,7)-.5),150,195))
    L.o+=terreno('mapuche',h,paint,24,170,1900,(4096,4096,4096),(240,280,420))
    for i,(x,y,rt,l,w) in enumerate(casas): L.pon(nave(l,w,.22,3.7,'paja_v' if i%2 else 'paja_o','cana',True,8,i,al=.3),x,y,rt,dz=-.05); L.humo+=[(x,y,3.8+L.z(x,y),1.7)]
    for i,(x,y,s_) in enumerate(((-9.5,30,.9),(8.5,41,1.),(-3.6,50,.95),(14,31,.85),(-19,45,1.05),(24,48,1.1),(-31,36,1.),(30,30,.95),(-7,62,.9),(-42,60,1.1),(44,66,1.1))): L.planta(araucaria(i%3,20+i%3*2),[T(x,y,L.z(x,y))@R('z',i*47)@S(s_)])
    P=puntos(420,-420,420,40,480,lambda x,y:(la(x,y)>1.12)&(np.abs(x-10)>26)|(y>250)&(la(x,y)>1.2),4,8.); L.planta(araucaria(1,22,1),dispersa(P[:190],h,1,.7,1.15)); bosque(L,lambda x,y:(la(x,y)>1.12)&((np.abs(x)>34)|(y>240)),(-420,420,0,480),800,5,(10,15),5.4,1,dmin=7,palmas=0,mats=('rama_b','rama_d')); bosque(L,lambda x,y:(np.abs(x)>24)&(la(x,y)>1.12),(-70,75,-20,75),70,6,(9,13),4.6,90,dmin=6,palmas=0,mats=('rama_b','rama_d'))
    ob=libre([(c[0],c[1],4.6) for c in casas]); ok=lambda x,y:ob(x,y)&(camino(x,y,[(.4,-14),(0,4),(-1.2,14),(1.5,24),(2,44)])>.8)&(la(x,y)>1.03); hierba(L,ok,(-20,20,-6,46),2600,7,'pasto',.24,.42); hierba(L,lambda x,y:ok(x,y)&(ruido(x,y,8,6)>.5),(-20,20,-4,50),500,8,'ichu',.42,.4); [hierba(L,lambda x,y:ok(x,y)&(ruido(x,y,7,9)>.52),(-9,9,-1,24),130,12+k,f,.24,.30,k=3) for k,f in enumerate(('flor_a','flor_b'))]; sotobosque(L,lambda x,y:ok(x,y)&(np.abs(x)>8),(-34,36,4,60),160,9,.9,dmin=1.4)
    L.pon(fogata(.45),3.3,9.4); L.fuego.append((3.3,9.4,L.z(3.3,9.4)+.1,.85)); L.humo.append((3.3,9.4,1.,.6)); wl=GU.AMB['mapuche']['agua']['z']; L.pon(canoa(6,.8,.5),3.5,43,70,dz=.1); L.anim.append(dict(mb=canoa(6.5,.8,.5,remos=1),p=(-4,68,wl-.17),rot=60,tipo='flota',v=.5)); [L.pon(olla(.22,'#6a4a38','#a88a68'),x,y) for x,y in ((-3.1,12.1),(-3.5,12.5))]; L.pon(cesto(.28,.3,f=['#8a5a30','#a8703a']),-2.8,12.6); rocas(L,[(-2.6,5.2),(4.6,6.2),(-5,8),(5.5,15),(2.6,30)],.2,.55,'roca',3); M=[T(x,y,L.z(x,y))@S(.8) for x in np.arange(10,17,1.) for y in np.arange(8,15,1.)]; L.planta(maiz(2,1.9),M); L.aves=[(10,90,26,6)]; return L.fin()
# =============================================================== CARIBES
def caribe():
    L=Lugar('caribe'); xs=lambda y:-3.6-.13*y+.0011*y*y+1.3*np.sin(y*.17)*sm(y,5,25)-np.where(y<0,-.006*y*y,0); wl=GU.AMB['caribe']['agua']['z']
    def h(X,Y):
        d=X-xs(Y); rg=1.7*(ruido(X,Y,5,3)-.42)*sm(d,-12,-1)*sm(-d,-3.6,.5); z=np.where(d>0,0*d,.42*d); z=-9*(1-np.exp(np.minimum(z,0)/9))+rg*1.; z=np.where(d>0,np.minimum(0,-1.5+.55*d)*(1-sm(d,2.4,3.8)),z-1.5*sm(-d,-.01,.5)+0); z=np.where((d>0)&(d<3.8),np.maximum(z,np.minimum(0,-1.5+.42*d)),z); r=np.hypot(X,Y); z=z+.10*(ruido(X,Y,6,1)-.5)*sm(r,3,8)*sm(d,3,6)+sm(d,26,120)*16*ruido(X,Y,70,2); return z+monte(X,Y,95,430,330,245,1.05,.30,3,.05)*sm(d,10,80)+monte(X,Y,300,330,260,150,1.,.35,7)*sm(d,20,90)
    pla=lambda X,Y:sm(X-xs(Y),-1.5,.6)*sm(4.6-(X-xs(Y)),0,1.6)*sm(Y,12,18)*sm(46-Y,0,8)
    m=piedra(3,(.86,.70,.95),'roca',.13); m.v=[np.c_[v[:,:2]*(1+.10*(v[:,2:]<.2)),np.minimum(v[:,2],.62+.012*np.sin(v[:,0]*9)*np.cos(v[:,1]*7))] for v in m.v]; L.m.join(m,T(-.30,1.17,.105)@R('z',20)); L.h=h; casas=[(8.4,20,72,16,5.4),(17.5,38,40,12,5),(22,17,85,11,5)]
    def paint(X,Y,H,sl,S,i):
        d=X-xs(Y); n=ruido(X,Y,6,8); im=mez(S('Grass004',2,1.1,1,'#68803a'),S('Grass001',2.2,1.1,.95,'#527030'),sm(ruido(X,Y,12,3),.4,.62)); p=camino(X,Y,[(0,-12),(.4,4),(3.2,13),(1.4,24),(4,40)]); im=mez(im,S('Ground048',2.2,1,1,'#7c5c40'),1-sm(p+1.4*(n-.5),.8,1.7)); cw=np.max([1-sm(np.hypot(X-c[0],Y-c[1])+2*(n-.5),4.8,6.4) for c in casas],0); im=mez(im,S('Ground048',2.2,1,1,'#83624a'),cw*.85); k=np.maximum(sm(sl,.35,.65),sm(-d,-3.2,-1.8)); im=mez(im,S('Rock030',3.2,.9,.95,'#575350'),k*(1-sm(d,60,90))); im=mez(im,S('Ground054',2.2,.5,1,'#6e6358'),pla(X,Y)); g=mez(S('Grass001',18,1.1,.8,'#3f5c28'),S('Ground037',26,1.1,.8,'#4c6430'),sm(ruido(X,Y,70,5),.4,.6)); im=mez(im,g,sm(d,40,90)); return mez(im,S('Rock058',40,.9,.7,'#5a5446'),sm(sl+.6*(ruido(X,Y,30,6)-.5),1.05,1.4)*sm(d,60,90))
    L.o+=terreno('caribe',h,paint,24,140,1500,(4096,4096,3072),(260,300,360))
    for i,(x,y,rt,l,w) in enumerate(casas): L.pon(nave(l,w,1.35,3.2,'paja' if i%2 else 'paja_v','cana',True,8,i),x,y,rt)
    L.pon(canoa(11,1.15,.8,remos=2,pr=.7,deco='rojo'),.0,20.5,12,dz=.02); L.pon(canoa(9,1.,.7,pr=.65,deco='rojo'),-2.6,29,20,dz=.0); L.anim.append(dict(mb=canoa(12,1.2,.8,remos=2,pr=.75,deco='rojo'),p=(-14,40,wl-.2),rot=-30,tipo='flota',v=1.1,olas=3)); L.anim.append(dict(mb=canoa(11,1.1,.75,pr=.7,deco='rojo'),p=(-25,72,wl-.2),rot=-40,tipo='flota',v=.9,olas=3))
    r=rs(7); P=[(xs(y)+r.uniform(-4.2,1.2),y) for y in np.r_[np.arange(-9,14,.9),np.arange(48,90,2.5)]]; rocas(L,P,.5,1.7,'roca',4); rocas(L,[(-2.4,4.4),(3.4,6.6),(-1.9,8.6),(4.6,9.5)],.2,.5,'roca',2); L.spray=[(xs(y)-1.6,y,wl+.1,1.6+r.rand()) for y in (-6,-1,4,9,13,52,60)]
    ob=libre([(c[0],c[1],7.2) for c in casas]); ok=lambda x,y:ob(x,y)&(x-xs(y)>4.6)&(camino(x,y,[(0,-12),(.4,4),(3.2,13),(1.4,24),(4,40)])>1.4)
    P=[(3.3,11),(-.9,14.6),(6.4,9),(2.6,30),(5,34),(-1.2,37),(12,12),(9,31),(3,46),(14,28),(-2,52)]+[tuple(p) for p in puntos(80,-10,70,24,170,lambda x,y:ok(x,y)&(x-xs(y)<40)&(y>40),5,4.)]; [L.planta(palma(10+k,8+k,18,3.1),dispersa(P[k::3],h,k,.8,1.15)) for k in range(3)]
    bosque(L,lambda x,y:ok(x,y)&(x-xs(y)>16)&(np.hypot(x,y)>26),(0,130,-60,170),520,5,(10,16),5.,70,dmin=4.8,palmas=.25); bosque(L,lambda x,y:(x-xs(y)>50)&(np.hypot(x,y-60)>110),(-60,480,60,620),1500,11,(11,16),7.5,1,dmin=8,palmas=.08)
    sotobosque(L,lambda x,y:ok(x,y)&(np.hypot(x,y)>7),(-6,36,2,70),380,6,1.,dmin=.8); hierba(L,ok,(-6,16,-6,40),1500,7,'pasto',.28,.44); L.pon(fogata(.45),2.6,16); L.fuego.append((2.6,16,.12,.85)); L.humo+=[(2.6,16,1.,.7),(8.4,20,4.6,1.6),(17.5,38,4.5,1.6)]; [L.pon(olla(.24,'#7a3a24','#e0c8a0'),x,y) for x,y in ((3.6,12.3),(4.,12.0))]; L.aves=[(-15,45,14,7),(-6,70,20,6)]; return L.fin()
# =============================================================== MUISCAS
def muisca():
    L=Lugar('muisca'); lc=(5,82,36); rl=lambda X,Y:np.hypot(X-lc[0],(Y-lc[1]))
    def h(X,Y):
        r=np.hypot(X,Y); q=rl(X,Y); a=np.arctan2(Y-lc[1],X-lc[0]); q=q*(1+.05*np.sin(a*3+1)); z=.14*(ruido(X,Y,8,1)-.5)*sm(r,3,9)+2.4*(ruido(X,Y,50,2)-.5)*sm(r,12,46)-sm(Y,18,46)*1.9; l=sm(q,43,33); z=z*(1-l)-9*l; ani=sm(q,44,110)*sm(Y,60,130)*13*(.5+ruido(X,Y,80,4)); lad=np.clip(np.abs(X)-40,0,900)*.27*(.5+ruido(X,Y,90,6))*sm(np.abs(X),34,80); z=z+np.maximum(ani,np.minimum(lad,42)); return z+monte(X,Y,-230,520,330,92,1.2,.30,3)+monte(X,Y,270,560,360,112,1.2,.30,8)+monte(X,Y,20,900,420,165,1.2,.3,14)
    L.h=h; casas=[(-7.2,18.5,2.9,-60),(-13.5,25,3.3,-45),(-6.4,29.5,2.7,-90),(-20,17,2.7,-20),(8.6,23,3.0,-120),(16,31,2.8,-120),(12.5,14,2.5,-150)]; cer=[(-3.2,14.2),(-3.0,24),(-3.6,35),(-16,37),(-26,30),(-26.5,14),(-17,10.5),(-7,12.0)]
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,6,8); im=mez(S('Grass005',2.2,.85,.95,'#7a7c48'),S('Grass004',2,.9,.95,'#6a7040'),sm(ruido(X,Y,12,3),.4,.62)); im=mez(im,S('Ground037',2.,1,.9,'#5c5a38'),sm(ruido(X,Y,5,6),.52,.68)*.8); p=camino(X,Y,[(0,-12),(.2,5),(.4,16),(1.6,30),(4,46)]); im=mez(im,S('Ground048',2.2,.9,1,'#7d6648'),1-sm(p+1.4*(n-.5),.55,1.3)); cw=np.max([1-sm(np.hypot(X-c[0],Y-c[1])+2*(n-.5),c[2]+.8,c[2]+2.) for c in casas],0); im=mez(im,S('Ground048',2.2,.9,1,'#86704f'),cw*.85); im=mez(im,S('Gravel022',1.6,.7,.9,'#6f6c60'),sm(-H,2.55,3.1)*(rl(X,Y)<60)); far=sm(np.hypot(X,Y-30),110,190); g=mez(S('Grass001',18,.8,.8,'#56643a'),S('Ground037',30,.8,.85,'#66683f'),sm(ruido(X,Y,80,5),.4,.6)); g=mez(g,S('Rock058',36,.7,.8,'#5f5f58'),sm(sl+.5*(ruido(X,Y,36,6)-.5),.95,1.4)); return mez(im,g,far)
    L.o+=terreno('muisca',h,paint,24,150,1300)
    for i,(x,y,r,p) in enumerate(casas): L.pon(choza(r,1.9,r*1.25,'adobe' if i%3 else 'cana','paja_v' if i%2 else 'paja_o',p,8,i),x,y); L.humo.append((x,y,1.9+r*1.25+L.z(x,y),1.2)) if i in (0,1,4) else None
    P=[(x,y,L.z(x,y)) for x,y in np.array([[np.interp(d,range(len(cer)),[c[k] for c in cer]) for k in (0,1)] for d in np.linspace(0,len(cer)-1,90)])]; L.m.join(empalizada(P,2.1,.075,.19,3)); 
    for x,y in ((-3.2,14.2),(-7,12.)): L.m.tube([(x,y,L.z(x,y)-.3),(x,y,L.z(x,y)+4.2)],.13,'rojo',10); L.m.lathe([(0,.05),(.26,.02),(.28,-.02),(0,-.05)],'oro_l',24,T(x,y-.0,L.z(x,y)+3.7)@R('x',90)); L.m.tube([(x,y,L.z(x,y)+4.2),(x+.5,y,L.z(x,y)+4.35)],.03,'algodon',5)
    ob=libre([(c[0],c[1],c[2]+.9) for c in casas]); ok=lambda x,y:ob(x,y)&(camino(x,y,[(0,-12),(.2,5),(.4,16),(1.6,30),(4,46)])>.9)&(rl(x,y)>40); r=rs(8)
    fr=Veg(); m=MB(); m.tube([(0,0,-.2),(.03,0,.55),(0,0,1.15)],[.10,.115,.10],'corteza_fr',9,uvs=(2,2)); fr.mb(m); fr.join(roseta(3,'hoja_fr',34,.62,.055,1.45,-.35,.35,4),T(0,0,1.12)); P=puntos(210,-46,46,3,120,lambda x,y:ok(x,y)&(np.abs(x)>3.)&~((x<-3)&(x>-27)&(y>10)&(y<38)),5,1.7); L.planta(fr,[T(-2.6,6.4,L.z(-2.6,6.4))@S(1.05),T(2.9,7.2,L.z(2.9,7.2))@S(.9),T(4.3,9.8,L.z(4.3,9.8))@S(1.2),T(-4.6,8.6,L.z(-4.6,8.6))@S(1.2)]+dispersa(P,h,2,.7,1.5))
    hierba(L,ok,(-18,18,-6,46),1500,7,'ichu_m',.36,.42); hierba(L,ok,(-16,16,-5,30),1200,9,'ichu_m',.20,.38); hierba(L,lambda x,y:np.abs(rl(x,y)-39.5)<1.6,(-40,50,38,60),260,8,'ichu_m',1.,.7); sotobosque(L,lambda x,y:ok(x,y)&(np.abs(x)>9),(-40,40,4,80),150,6,.8,dmin=1.6); bosque(L,lambda x,y:(np.abs(x)>38)&(rl(x,y)>52),(-200,210,0,240),420,5,(6,9),3.6,1,dmin=6,palmas=0,mats=('rama_m','rama_m'))
    M=[T(x,y,L.z(x,y))@R('z',r.uniform(0,360))@S(r.uniform(.7,.95)) for x in np.arange(18,27,1.) for y in np.arange(6,18,1.)]; L.planta(maiz(1,1.8),M); L.pon(fogata(.45),4.2,13.2); L.fuego.append((4.2,13.2,L.z(4.2,13.2)+.1,.85)); L.humo.append((4.2,13.2,1.,.6)); [L.pon(olla(.24,'#a86a44','#e8d8b8'),x,y) for x,y in ((6.2,18.8),(5.8,19.3))]; rocas(L,[(-1.9,3.9),(3.4,4.6),(-3.4,9.9),(6,9)],.18,.5,'roca_m',3); L.aves=[(5,70,22,5)]; return L.fin()
def mats2():
    K.mats(); foto_mat('monton','Ground068','#7a5636'); foto_mat('estela','Plaster001','#a39d8c'); foto_mat('olla_b','PaintedPlaster017','#8a4a2c'); defmat('oro_l','#d29a30',rough=.25); foto_mat('corteza_fr','ThatchedRoof001A','#6a5a40')
    im=cv2.imread(GEN+'hoja.png',-1).astype(np.float32); im[...,:3]=np.clip(im[...,:3].mean(2,keepdims=True)*np.array([.86,1.06,1.0])*1.75,0,255); cv2.imwrite(GEN+'hoja_fr.png',im.astype(np.uint8)); defmat('hoja_fr',None,GEN+'hoja_fr.png',.7)
    for a,b,c in (('ichu','ichu_m',(.78,.88,.80)),('rama_b','rama_m',(.60,.62,.60))):
        im=cv2.imread(GEN+a+'.png',-1).astype(np.float32); g=im[...,:3].mean(2,keepdims=True); im[...,:3]=(im[...,:3]*.6+g*.4)*np.array(c,np.float32); cv2.imwrite(GEN+b+'.png',im.astype(np.uint8)); defmat(b,None,GEN+b+'.png',.7)
    for n,c in (('flor_a','#e8c020'),('flor_b','#d8d4ec')):
        s=Sello(512,512); F=hojas('Foliage001'); r=rs(3); [s.pega(F[r.randint(len(F))],(256+r.uniform(-60,60),508),r.uniform(-35,35),r.uniform(200,420),.7,1.,(1,1.2,.7)) for _ in range(14)]
        for _ in range(16): p=(int(r.uniform(60,450)),int(r.uniform(20,300))); [cv2.circle(q,p,int(r.uniform(12,20)),v,-1,cv2.LINE_AA) for q,v in ((s.c,tuple(float(x) for x in hexc(c)*r.uniform(.8,1.1))),(s.a,1.))]; cv2.circle(s.c,p,5,(.6,.35,.05),-1,cv2.LINE_AA)
        s.fin(n)
# =============================================================== PLAZA neutral sobre las nubes
def plaza(gradas=False):
    L=Lugar('fila'); R_=25.
    def h(X,Y):
        r=np.hypot(X,Y-6); nub=-27+13*(K.suave(X,Y,140,2)-.5)*2+3.*(K.suave(X,Y,48,6)-.5)*2; o=np.where(r<R_,0.,np.where(r<R_+1.2,-.35,np.where(r<R_+2.4,-.7,np.maximum(nub,-.7-(r-R_-2.4)*1.1)))); 
        for a in ((-420,900,300,190,3),(60,1250,520,300,5),(480,980,330,200,8),(-900,1500,600,310,12),(980,1600,560,280,14)): o=np.maximum(o,-60+monte(X,Y,*a[:3],a[3],1.35,.30,a[4]))
        return o
    L.h=h
    def paint(X,Y,H,sl,S,i):
        r=np.hypot(X,Y-6); a=np.arctan2(Y-6,X); im=mez(S('PavingStones138',2.6,.8,1.,'#b09a7c'),S('PavingStones138',2.6,.8,1.,'#94785a'),sm(ruido(X,Y,9,3),.3,.7)); 
        for q,w in ((8.,.16),(8.6,.07),(15.,.2),(24.2,.35)): im=mez(im,S('PaintedPlaster017',2,.9,1,'#7a3c26'),(np.abs(r-q)<w)*.85)
        z=(np.abs(((a/(2*pi)*48)%1)-.5)*2*1.2>(np.abs(r-11.6)/.75))&(np.abs(r-11.6)<1.2); im=mez(im,S('PaintedPlaster017',2,.9,1,'#8a4a2c'),z*.55)
        roca=mez(S('Rock035',26,.9,.9,'#7a6a5c'),S('Rock035',60,.8,.9,'#5f554e'),sm(ruido(X,Y,60,2),.4,.6)); roca=mez(roca,S('Snow006',60,.5,1.,'#fbf3ec'),sm(H+60*(ruido(X,Y,70,4)-.5),95,140)); nube=S('Snow006',90,.12,1.,'#fdf0e6'); k=sm(H,-9,2)*(r>60); far=mez(nube,roca,k); far=np.where((r<R_+30)[...,None]&(H>-14)[...,None]&(r>R_)[...,None],S('Rock035',5,.9,1,'#80684e'),far); return np.where((r<R_+2.4)[...,None],im,far)
    L.o+=terreno('plaza',h,paint,30,200,2200,(4096,2048,4096),(300,240,420),(0,6))
    for k in range(18):
        a=2*pi*k/18+pi/18; x,y=22.6*cos(a),6+22.6*sin(a)
        if y<-9: continue
        L.m.box(.95,.75,3.3+.5*sin(k*2.1),'estela',T(x,y,1.6)@R('z',degrees(a)+90),.06,.6)
        a2=a+pi/18; x,y=20.6*cos(a2),6+20.6*sin(a2)
        if y>-6: L.m.lathe([(0,0),(.34,0),(.22,.2),(.20,.62),(.50,.92),(.44,.92),(0,.72)],'estela',20,T(x,y,0)); L.fuego.append((x,y,.86,1.25)); L.humo.append((x,y,1.5,.9))
    if gradas:
        L.m.box(7.2,1.9,.95,'estela',T(0,2.15,.475),.04,.9); L.m.box(6.4,.5,.48,'estela',T(0,.98,.24),.04,.9)
        for sx in (-1,1): L.m.lathe([(0,0),(.34,0),(.22,.2),(.20,.62),(.50,.92),(.44,.92),(0,.72)],'estela',20,T(sx*3.75,.2,0)); L.fuego.append((sx*3.75,.2,.86,1.2)); L.humo.append((sx*3.75,.2,1.4,.9))
    L.aves=[(0,120,22,7),(-40,200,30,6)]; return L.fin()
# =============================================================== GRAN LLANURA al atardecer (los ocho equipos)
def llanura(gradas=False):
    L=Lugar('fila')
    def h(X,Y):
        r=np.hypot(X,Y); o=.05*(ruido(X,Y,5,1)-.5)*sm(r,8,16)+1.6*(ruido(X,Y,70,2)-.5)*sm(np.abs(X)+np.maximum(Y-40,0)*.4,14,60)+sm(Y,120,420)*26*ruido(X,Y,260,3)
        for a in ((-620,1300,420,230,3),(80,1700,640,340,5),(720,1350,430,240,8),(-1200,1500,560,260,12),(1250,1600,560,280,14)): o=np.maximum(o,-20+monte(X,Y,*a[:3],a[3],1.35,.30,a[4]))
        if gradas: o=o+.95*sm(Y,1.18,1.42)*sm(np.abs(X),6.5,3.6)*(1-sm(Y,4.5,9))
        return o
    L.h=h
    def paint(X,Y,H,sl,S,i):
        n=ruido(X,Y,6,8); tierra=mez(S('Ground048',2.2,1.,1.,'#a07c56'),S('Ground068',2.4,1,1,'#86643f'),sm(ruido(X,Y,11,3),.35,.65)); g=mez(S('Grass005',2.,.8,.9,'#9a8a4a'),S('Ground037',2.6,.9,.9,'#8a7a44'),sm(ruido(X,Y,17,5),.35,.65)); r=np.hypot(X*.55,Y-2)+7*(n-.5)
        im=mez(tierra,g,sm(r,5,9.5)*(1-.8*(1-sm(np.abs(X)+3*(n-.5),6.,9.))*sm(Y,-3,0)*(1-sm(Y,36,44)))); im=mez(im,S('Rock035',26,.8,.9,'#77685c'),sm(sl,.45,.8)*sm(Y,300,600)); im=mez(im,S('Snow006',60,.5,1.,'#f4e6dc'),sm(H+60*(ruido(X,Y,70,4)-.5),120,170)); 
        if gradas: im=mez(im,S('Rock035',1.8,.9,1,'#7a6a58'),sm(sl,.6,1.4)*(Y<3))
        return im
    L.o+=terreno('llanura'+('g' if gradas else ''),h,paint,30,200,2200,(4096,2048,3072),(300,240,420),(0,6))
    fr=lambda x,y:~((np.abs(x)<7.2)&(y>-4.5)&(y<42)); lej=lambda x,y:fr(x,y)&(np.hypot(x-.5,y+13)>3)
    hierba(L,lambda x,y:fr(x,y)&(np.hypot(x*.55,y-2)+7*(ruido(x,y,6,8)-.5)>9.5),(-34,34,-13,60),2600,7,'ichu',.42,.45); hierba(L,lambda x,y:fr(x,y)&(np.hypot(x*.55,y-2)>4.4)&(ruido(x,y,2.5,4)>.5),(-14,14,-13,8),2600,9,'ichu',.15,.26)
    r=rs(5); P=[(x,y) for x,y in zip(r.uniform(-30,30,60),r.uniform(-9,60,60)) if abs(x)>8.5]; rocas(L,P,.12,.55,'roca',3)
    bosque(L,lambda x,y:(np.abs(x)>26+y*.10)&(ruido(x,y,40,6)>.52),(-160,160,18,330),170,7,H=(8,13),cr=5.,near=70,palmas=.0,dmin=9)
    for x,y in ((-10.5,6),(10.8,9),(-13,20),(13,25),(-11,34),(12.5,41),(-17,50),(20,55)): L.pon(fogata(.5),x,y); L.fuego.append((x,y,L.z(x,y)+.1,1.1)); L.humo.append((x,y,1.4+L.z(x,y),1.3))
    if gradas:
        P=[(x,1.22+.10*sin(x*3)) for x in np.arange(-3.9,4.0,.62)]
        for i,(x,y) in enumerate(P): q=.40; L.m.join(piedra(i%7,(1,.55,1.15),'roca'),T(x,y,.42)@R('z',(i*37)%20-10)@S(q))
    L.aves=[(0,120,22,7),(-40,200,30,6)]; return L.fin()
