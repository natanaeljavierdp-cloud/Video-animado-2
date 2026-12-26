"""Construye en Blender el arca de Noe y todos los decorados. Uso: python construir.py -> arca-de-noe.blend"""
import bpy,numpy as np,os,sys,math
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
from casco import *
T=os.path.join(D,'../texturas/')
rng=np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
COL={}
def col(n):
    if n not in COL:
        c=bpy.data.collections.new(n);sc.collection.children.link(c);COL[n]=c
    return COL[n]
MAT={}
def mat(n):
    if n in MAT:return MAT[n]
    m=bpy.data.materials.new(n);MAT[n]=m
    if isinstance(n,str) and os.path.exists(T+n+'.jpg'):
        m.use_nodes=True;nt=m.node_tree;im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(os.path.abspath(T+n+'.jpg'));nt.nodes.active=im;im.select=True
    return m
def cmat(n,c):
    m=mat(n);m.diffuse_color=(*c,1);return m
def obj(name,V,F,UV,m,c,smooth=False):
    """V (n,3); F lista/array de quads o tris; UV (n,2) por vertice"""
    V=np.asarray(V,np.float32);me=bpy.data.meshes.new(name);F=np.asarray(F,np.int32);k=F.shape[1]
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32));
    if UV is not None:
        u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',np.asarray(UV,np.float32)[F.ravel()].ravel())
    me.materials.append(mat(m) if isinstance(m,str) else m);me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(len(F),smooth));me.update()
    o=bpy.data.objects.new(name,me);col(c).objects.link(o);return o
def grid(nu,nv,wrap=False):
    i,j=np.meshgrid(np.arange(nu-(0 if wrap else 1)),np.arange(nv-1),indexing='ij');a=i*nv+j;b=((i+1)%nu)*nv+j
    return np.stack([a,b,b+1,a+1],-1).reshape(-1,4)
class Acc:
    """acumula cajas/piezas en una sola malla"""
    def __init__(s):s.V=[];s.F=[];s.U=[];s.n=0
    def add(s,V,F,U):
        s.V.append(np.asarray(V,float));s.F.append(np.asarray(F)+s.n);s.U.append(np.asarray(U,float));s.n+=len(V)
    def box(s,c,sz,R=None,tex=4.0,off=None):
        c=np.asarray(c,float);h=np.asarray(sz,float)/2;off=rng.random(2) if off is None else off
        ax=int(np.argmax(h))
        for d in range(3):
            u,v=[(1,2),(2,0),(0,1)][d]
            for sg in(-1,1):
                P=np.zeros((4,3));P[:,d]=sg*h[d];q=np.array([(-1,-1),(1,-1),(1,1),(-1,1)]);P[:,u]=q[:,0]*h[u];P[:,v]=q[:,1]*h[v]
                L=P.copy()
                if d==ax: uv=P[:,[u,v]]
                else:
                    w=v if u==ax else u;uv=P[:,[ax,w]]
                uv=uv/np.array([tex,tex/4])+off
                if R is not None:P=P@np.asarray(R).T
                s.add(P+c,[[0,1,2,3]] if sg>0 else [[3,2,1,0]],uv)
    def beam(s,a,b,w,h,tex=4.0,up=(0,0,1)):
        a,b=np.asarray(a,float),np.asarray(b,float);d=b-a;l=np.linalg.norm(d);d/=l;up=np.asarray(up,float)
        if abs(d@up)>.99:up=np.array([1.,0,0])
        sx=np.cross(up,d);sx/=np.linalg.norm(sx);uz=np.cross(d,sx);s.box((a+b)/2,(l,w,h),np.stack([d,sx,uz],1),tex)
    def out(s,name,m,c,smooth=False): return obj(name,np.concatenate(s.V),np.concatenate(s.F),np.concatenate(s.U),m,c,smooth)
# ================= CASCO =================
zrow=np.linspace(0,ZT,27)                       # 26 tablas de 0,4 m
xs=np.unique(np.round(np.concatenate([-LH*np.sin(np.linspace(0,np.pi/2,60)),LH*np.sin(np.linspace(0,np.pi/2,60)),np.linspace(-60,60,61),[-DX,DX]]),4))/LH
for side in(-1,1):
    V=[];U=[];F=[];n=0
    for k in range(26):
        for q,(z,off) in enumerate([(zrow[k],.10),(zrow[k+1],.0)]):
            x=xs*largo(z)*.999;
            if DZ0-.01<=z<=DZ1+.01 or True:   # las columnas de la puerta quedan rectas
                x=np.where(np.abs(xs*LH)<=DX+.01,xs*LH,x)
            y=ancho(x,z)+off;V.append(np.stack([x,side*y,np.full_like(x,z)],1));U.append(np.stack([x/22.75+.5*(side>0),np.full_like(x,z/ZT)],1))
        m=len(xs);i=np.arange(m-1)
        xm=(xs[1:]+xs[:-1])/2*LH;keep=~((side<0)&(np.abs(xm)<DX)&(zrow[k]>=DZ0-.01)&(zrow[k+1]<=DZ1+.01));i=i[keep]
        F.append(np.stack([n+i,n+i+1,n+m+i+1,n+m+i],1))
        if k<25:
            keep=~((side<0)&(np.abs(xm)<DX)&(zrow[k+1]>=DZ0+.01)&(zrow[k+1]<=DZ1-.01));i=np.arange(m-1)[keep];F.append(np.stack([n+m+i,n+m+i+1,n+2*m+i+1,n+2*m+i],1))
        n+=2*m
    obj('Casco_'+('puerta' if side<0 else 'mar'),np.concatenate(V),np.concatenate(F),np.concatenate(U),'casco','arca',False)
A=Acc()
def strip(side,z,h,th,x0,x1,step=1.6,pegs=False):
    xx=np.arange(x0,x1+.01,step)
    for a,b in zip(xx[:-1],xx[1:]):
        for zz in[z]:
            pa=np.array([a,side*(ancho(a,zz)+th/2),zz]);pb=np.array([b,side*(ancho(b,zz)+th/2),zz]);d=pb-pa;A.beam(pa-d*.01,pb+d*.01,th,h)
E1=64.6
for side in(-1,1):
    for z,h,th in((3.45,.50,.42),(6.75,.50,.42),(10.15,.62,.55)):   # tres cintas: tres pisos
        if side<0 and z<9: strip(side,z,h,th,-E1,-DX-.75);strip(side,z,h,th,DX+.75,E1)
        else: strip(side,z,h,th,-E1,E1)
    for x in np.arange(-61.6,62,5.6):           # cuadernas y tacos
        if side<0 and abs(x)<4:continue
        for za,zb in((.2,3.2),(3.7,6.5),(7.0,9.85)):
            for zz in np.arange(za,zb-.4,.55):
                y0,y1=ancho(x,zz)+.12,ancho(x,zz+.6)+.12;A.beam((x,side*y0,zz),(x,side*y1,zz+.6),.42,.22,up=(0,side,0))
        for z in(3.45,6.75,10.15):A.box((x,side*(ancho(x,z)+.42),z),(.62,.34,.78))
        for z in(3.45,6.75,10.15):
            for dx in(-1.9,1.9):A.box((x+dx,side*(ancho(x+dx,z)+.46),z),(.13,.16,.13))
# marco de la puerta
yd=-(ancho(0,5)+.22)
for sx in(-1,1):A.box((sx*(DX+.34),yd-.05,(DZ0+DZ1)/2+.1),(.68,.75,DZ1-DZ0+1.0))
A.box((0,yd-.08,DZ1+.36),(2*DX+2.1,.85,.72));A.box((0,yd,DZ0-.22),(2*DX+1.6,.9,.44))
# rodas (postes de proa y popa)
for s in(-1,1):
    zz=np.concatenate([np.linspace(-.6,ZT,16),[12.0]])
    for a,b in zip(zz[:-1],zz[1:]):A.beam((s*(largo(max(a,0))+.15),0,a),(s*(largo(max(b,0))+.15),0,b+.05),1.5,1.5,up=(1,0,0))
# postes de la abertura bajo el techo
for side in(-1,1):
    for x in np.arange(-63,63.1,1.5):
        y=ancho(x,ZT)-.05;A.box((x,side*y,(ZT+ZV)/2+.1),(.34 if int(round((x+63)/1.5))%4 else .62,.34,ZV-ZT+.2))
A.out('Vigas','vigas','arca')
# ================= TECHO =================
rows=14;xr=np.unique(np.concatenate([np.linspace(-60,60,41),LH*np.sin(np.linspace(-np.pi/2,np.pi/2,60))]))/LH
V=[];U=[];F=[];n=0;ex=LH+.9
def roofp(s,t):   # t=0 alero,1 cumbrera
    xe=s*ex;ye=np.maximum(0,ancho(s*LH*.9995,ZT)+1.0);xc=np.clip(s*ex,-58,58);return xe*(1-t)+xc*t,ye*(1-t),ZV+.12+(ZR-ZV-.12)*t
for side in(-1,1):
    for k in range(rows):
        for t,dz in((k/rows,.09),((k+1)/rows,0)):
            x,y,z=roofp(xr,t);V.append(np.stack([x,side*y,np.full_like(x,z+dz)],1));U.append(np.stack([x/16+.3*(side>0),np.full_like(x,t*1.5*14/16*1.0)],1))
        m=len(xr);i=np.arange(m-1);F.append(np.stack([n+i,n+i+1,n+m+i+1,n+m+i],1))
        if k<rows-1:F.append(np.stack([n+m+i,n+m+i+1,n+2*m+i+1,n+2*m+i],1))
        n+=2*m
V=np.concatenate(V);U=np.concatenate(U);v=np.concatenate([np.repeat([k/16,(k+.97)/16],len(xr)) for _ in(0,1) for k in range(rows)]);U[:,1]=v
obj('Techo',V,np.concatenate(F),U,'techo','arca')
A=Acc()
for side in(-1,1):                               # alero y viga cumbrera
    x,y,z=roofp(xr,0)
    for i in range(len(xr)-1):A.beam((x[i],side*(y[i]-.05),z-.12),(x[i+1],side*(y[i+1]-.05),z-.12),.28,.34)
for a in np.arange(-58,58,4.):A.beam((a,0,ZR+.06),(a+4.02,0,ZR+.06),.5,.22)
A.out('Aleros','vigas','arca')
# panel tras la abertura: recibe la luz dorada del interior
for side in(-1,1):
    x=np.linspace(-65.3,65.3,90);y=ancho(x,ZT)-.75;P=np.concatenate([np.stack([x,side*y,np.full(90,ZT-.05)],1),np.stack([x,side*y,np.full(90,ZV+.08)],1)]);i=np.arange(89);obj('Panel_luz',P,np.stack([i,i+1,i+91,i+90],1),np.stack([P[:,0]/9,P[:,2]/9],1),'interior','arca')
# ================= INTERIOR =================
A=Acc()
xx=np.linspace(-60,60,61);yy=np.linspace(-1,1,5);X,Y=np.meshgrid(xx,yy,indexing='ij')
def deck(name,z,m,c):
    P=np.stack([X.ravel(),(Y*(ancho(X,z)-.1)).ravel(),np.full(X.size,z)],1);return obj(name,P,grid(61,5),P[:,:2]/6.,m,c)
deck('Piso',DZ0,'piso','interior');deck('Cielo_raso',8.55,'interior','interior');deck('Altillo',ZT+.02,'interior','interior')
for x in np.arange(-56,57,4.):
    A.beam((x,-ancho(x,8)+.1,8.3),(x,ancho(x,8)-.1,8.3),.42,.5)
    if abs(x)<3:continue
    for s in(-1,1):
        A.box((x,s*4.6,5.2),(.44,.44,6.4));A.beam((x,s*4.6,7.0),(x,s*3.0,8.2),.26,.26);A.beam((x,s*4.6,7.0),(x,s*6.2,8.2),.26,.26);A.beam((x,s*4.6,7.0),(x+1.6,s*4.6,8.2),.26,.26);A.beam((x,s*4.6,7.0),(x-1.6,s*4.6,8.2),.26,.26)
        A.beam((x,s*4.7,3.1),(x,s*(ancho(x,3)-.1),3.1),.16,.24);A.beam((x,s*4.7,3.9),(x,s*(ancho(x,4)-.1),3.9),.16,.24);A.beam((x,s*4.7,2.35),(x,s*(ancho(x,2.4)-.1),2.35),.16,.24)
    for s in(-1,1):
        if (int(x/4)%3)and abs(x)>4 and abs(x)<55:A.beam((x,s*4.6,3.0),(x+4,s*4.6,3.0),.14,.22);A.beam((x,s*4.6,3.7),(x+4,s*4.6,3.7),.14,.22)
for s in(-1,1):A.beam((-58,s*4.6,8.15),(58,s*4.6,8.15),.4,.4)
A.out('Vigas_interior','interior','interior')
for x in np.arange(-54,55,4.):                    # costillas interiores
    pass
# paja
def blob(name,c,r,h,m,cc,seed,sub=24,tex=1.6,rough=.16,smooth=True):
    q=np.random.default_rng(seed);u=np.linspace(0,2*np.pi,sub+1);w=np.linspace(0,np.pi/2,10);UU,WW=np.meshgrid(u,w,indexing='ij');f=1+rough*sum(q.normal()*np.sin(k*UU+q.random()*6)*np.sin(k*WW+q.random()*6) for k in range(1,5))
    P=np.stack([c[0]+r[0]*np.cos(UU)*np.sin(WW)*f,c[1]+r[1]*np.sin(UU)*np.sin(WW)*f,c[2]+h*np.cos(WW)*f],-1).reshape(-1,3)
    return obj(name,P,grid(sub+1,10),np.stack([P[:,0]+P[:,2]*.5,P[:,1]+P[:,2]],1)/(tex*.62),m,cc,smooth)
k=0
for x in np.arange(-54,55,4.):
    for s in(-1,1):
        if abs(x)<4 and s<0:continue
        k+=1;blob(f'Paja{k}',(x+rng.normal()*.4,s*min(6.9,ancho(abs(x)+2,2)-2.4),DZ0),(1.6,1.6+.4*rng.random()),.5+.7*rng.random(),'paja','interior',k)
P=[];F0=[];n=0                                   # hebras de paja: sueltas y sobre los montones
for o in [q for q in bpy.data.objects if q.name.startswith('Paja')]:
    vv=np.array([v.co for v in o.data.vertices])
    if abs(vv[:,0].mean())>34:continue
    for i in range(420):
        c=vv[rng.integers(len(vv))]+rng.normal(size=3)*[.10,.10,.015];a=rng.random()*np.pi*2;l=rng.uniform(.16,.42);d=np.array([np.cos(a),np.sin(a),rng.uniform(-.35,.55)])*l;w=np.array([-np.sin(a),np.cos(a),0])*.008;c=c-d*.4
        P+=[c-w,c+w,c+d+w,c+d-w];F0.append([n,n+1,n+2,n+3]);n+=4
for i in range(9000):
    x=rng.uniform(-40,40);s=rng.choice([-1,1]);y=s*rng.gamma(3,1.6) if rng.random()<.5 else s*rng.uniform(4,9.5)
    if abs(y)>9:continue
    a=rng.random()*np.pi;l=rng.uniform(.12,.32);d=np.array([np.cos(a),np.sin(a),rng.uniform(-.1,.35)])*l;w=np.array([-np.sin(a),np.cos(a),0])*.009;c=np.array([x,y,DZ0+.02]);P+= [c-w,c+w,c+d+w,c+d-w];F0.append([n,n+1,n+2,n+3]);n+=4
P=np.array(P);obj('Hebras',P,F0,P[:,:2],'paja','interior')
def lathe(name,prof,c,m,cc,n=28,uv=(2,1),smooth=True):
    prof=np.asarray(prof,float);u=np.linspace(0,2*np.pi,n+1);V=np.stack([np.outer(np.cos(u),prof[:,0])+c[0],np.outer(np.sin(u),prof[:,0])+c[1],np.tile(prof[:,1]+c[2],(n+1,1))],-1).reshape(-1,3)
    U=np.stack([np.repeat(u/(2*np.pi)*uv[0],len(prof)),np.tile(np.linspace(0,uv[1],len(prof)),n+1)],1);return obj(name,V,grid(n+1,len(prof)),U,m,cc,smooth)
clay=cmat('barro',(.30,.13,.06));bron=cmat('bronce',(.42,.24,.09))
amph=[(0,0),(.16,.02),(.30,.25),(.36,.55),(.30,.85),(.14,1.02),(.12,1.15),(.18,1.22),(.15,1.22),(.10,1.12)]
for i,(x,y) in enumerate([(-3.6,-8.7),(-4.4,-8.3),(-3.9,-7.6),(6,5.3),(6.8,5.6),(9,-5.3),(-9,5.4),(-9.8,5.6),(14,5.4),(17,-5.4)]):lathe(f'Anfora{i}',np.array(amph)*(.9+.4*rng.random()),(x,y,DZ0),clay,'interior')
LAMP=[]
lampp=[(0,-.17),(.10,-.16),(.17,-.09),(.18,-.03),(.13,.02),(.05,.03)]
A=Acc()
for x in np.arange(-52,53,8.):
    for s in(-1,1):
        p=(x+.0,s*4.05,6.1);LAMP.append(p);lathe(f'Lampara_{len(LAMP)}',np.array(lampp)*1.3,p,bron,'interior',18)
        for a in(0,2.1,4.2):A.beam((p[0]+.2*np.cos(a),p[1]+.2*np.sin(a),p[2]),(p[0],p[1],p[2]+.75),.015,.015)
        A.beam((p[0],p[1],p[2]+.75),(p[0],p[1],8.2),.02,.02)
A.out('Cadenas','cuerda','interior')
# ================= PUERTA (hoja que gira) Y RAMPA =================
A=Acc();w=2*DX;h=DZ1-DZ0
for i in range(7):A.box((w/7*(i+.5),0,h/2),(w/7-.02,.18,h-.04),off=(rng.random(),i*.25))
for z in(.45,h/2,h-.45):A.box((w/2,-.15,z),(w-.1,.14,.46))
for a,b in((.6,h/2-.2),(h/2+.2,h-.6)):A.beam((.3,-.15,a),(w-.3,-.15,b),.12,.36,up=(0,1,0));A.beam((.3,-.16,b),(w-.3,-.16,a),.12,.36,up=(0,1,0))
for z in(.45,h/2,h-.45):
    for x in np.arange(.35,w,.62):A.box((x,-.24,z+.1),(.09,.06,.09))
hoja=A.out('Hoja_puerta','rampa','puerta');hoja.location=(DX,yd-.40,DZ0)   # bisagra a la derecha
RA=np.array([0,yd-.2,DZ0-.02]);RB=np.array([0,-27.5,.92])
A=Acc();N=36;rw=5.2
for i in range(N):
    t=(i+.5)/N;c=RA*(1-t)+RB*t;dy=(RB-RA);ang=math.atan2(dy[2],-dy[1]);R=np.array([[1,0,0],[0,math.cos(-ang),-math.sin(-ang)],[0,math.sin(-ang),math.cos(-ang)]])
    A.box(c+np.array([rng.normal()*.05,0,rng.normal()*.012]),(rw+rng.normal()*.08,.40,.13),R,off=(rng.random(),rng.integers(0,4)*.25))
    if i%4==1:A.box(c+np.array([0,0,.09]),(rw-.3,.10,.08),R)
for s in(-1,0,1):A.beam(RA+[s*2.2,0,-.25],RB+[s*2.2,0,-.25],.3,.34)
A.out('Rampa','rampa','rampa')
# ================= ORILLA =================
def vnoise(x,y,s,seed):
    q=np.random.default_rng(seed);G=q.random((64,64));x=x/s;y=y/s;i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);g=lambda a,b:G[a%64,b%64]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-v)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*v
def terr(x,y):
    r=np.sqrt((x/46)**2+((y+34)/27)**2)+.28*(vnoise(x,y,14,1)-.5)+.12*(vnoise(x,y,5,2)-.5)
    base=1.45-2.9*np.clip(r-.45,0,3)**1.25
    path=np.exp(-((x/5.5)**2))
    h=base+(1.9*(vnoise(x,y,8,3)-.45)+.8*(vnoise(x,y,3,4)-.5))*(1-.93*path)+.22*(vnoise(x,y,1.1,5)-.5)+.10*(vnoise(x,y,.45,6)-.5)
    h=h*(1-path)+(np.minimum(base,.82)+.10*(vnoise(x,y,1.3,9)-.5)+.06*(vnoise(x,y,.4,8)-.5))*path
    k=np.clip((y+13.5)/2.5,0,1);return h*(1-k)+(-1.2)*k
gx=np.concatenate([np.linspace(-85,-16,100)[:-1],np.linspace(-16,16,300),np.linspace(16,85,100)[1:]]);gy=np.concatenate([np.linspace(-85,-52,60)[:-1],np.linspace(-52,-10,330)])
X,Y=np.meshgrid(gx,gy,indexing='ij');Z=terr(X,Y);P=np.stack([X,Y,Z],-1).reshape(-1,3);obj('Orilla',P,grid(len(gx),len(gy)),P[:,:2]/5.,'grava','tierra',True)
np.savez(D+'/terreno.npz',gx=np.linspace(-90,90,361),gy=np.linspace(-90,-8,165),z=terr(*np.meshgrid(np.linspace(-90,90,361),np.linspace(-90,-8,165),indexing='ij')).astype(np.float32))
import bmesh
def rock(seed,sub=4):
    q=np.random.default_rng(seed);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);V=np.array([v.co for v in bm.verts]);F=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free()
    # facetas: recorte por planos al azar + ruido
    for _ in range(9):
        nn=q.normal(size=3);nn/=np.linalg.norm(nn);d=q.uniform(.55,.88);s=V@nn-d;V=V-np.where(s>0,s*.92,0)[:,None]*nn
    f=1+.055*sum(np.sin(V@(q.normal(size=3)*k*2.2)+q.random()*6+1.5*np.sin(V@(q.normal(size=3)*3)))/k**.55 for k in range(1,11));return V*f[:,None],F
RK=[rock(i) for i in range(8)]
def rocks(name,pos,cc,m='roca'):
    VV=[];FF=[];UU=[];n=0
    for (x,y,z,r,sd) in pos:
        q=np.random.default_rng(int(sd));V,F=RK[int(sd)%8];a=q.random()*6.28;R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);W=(V*np.array([1,.8+.4*q.random(),.55+.35*q.random()])@R.T)*r+np.array([x,y,z])
        # proyeccion de caja por cara
        nf=np.cross(W[F[:,1]]-W[F[:,0]],W[F[:,2]]-W[F[:,0]]);ax=np.abs(nf).argmax(1);W3=W[F].reshape(-1,3);ax3=np.repeat(ax,3);uv=np.where((ax3==0)[:,None],W3[:,[1,2]],np.where((ax3==1)[:,None],W3[:,[0,2]],W3[:,[0,1]]))/max(1.2,2.6*min(r,1.6))
        VV.append(W3);UU.append(uv);FF.append(np.arange(len(W3)).reshape(-1,3)+n);n+=len(W3)
    return obj(name,np.concatenate(VV),np.concatenate(FF),np.concatenate(UU),m,cc)
import tomas as _K
CAMP=[]                                          # las rocas no invaden el recorrido de la camara
for s_ in _K.TOMAS:
    if s_.get('mar') and s_['n'][:2] not in('06','07','08'):
        for q in np.linspace(s_['a'],s_['b']-.01,9):
            r_=_K.camara(s_,q,None);p_=np.array(r_[0]);d_=np.array(r_[1])-p_;d_/=np.linalg.norm(d_[:2])
            if p_[2]<9:CAMP+=[(*(p_[:2]+d_[:2]*k),1.3 if k<3 else .5) for k in(0,1.5,3,5,8)]
CAMP=np.array(CAMP)
libre=lambda x,y,r:(np.hypot(CAMP[:,0]-x,CAMP[:,1]-y)>r*1.15+CAMP[:,2]).all()
rng=np.random.default_rng(33);pos=[]
while len(pos)<95:
    x=rng.uniform(-52,52);y=rng.uniform(-60,-14.5);r=rng.gamma(2.4,.42)+.25;z=terr(np.array([x]),np.array([y]))[0]
    if abs(x)<4.2+r*1.1+ (0 if y>-32 else 1.5) or z<-1.4 or not libre(x,y,r):continue
    pos.append((x,y,z+.12*r,min(r,3.1),len(pos)+10))
for x,y,r,s in((-8.5,-17,2.2,5),(-12,-20,2.8,6),(-17,-16.5,3.1,7),(9.5,-18,1.9,8),(13,-22,2.4,9),(20,-17,3.0,3),(-24,-18,3.4,2),(30,-19,3.2,4),(-33,-21,3.0,12)):
    if libre(x,y,r*.8):pos.append((x,y,.4,r,s))
rocks('Rocas',pos,'tierra')
pos=[]
while len(pos)<700:
    x=rng.normal()*13;y=rng.uniform(-50,-14);z=terr(np.array([x]),np.array([y]))[0];r=rng.gamma(1.6,.09)+.05
    if (abs(x)<2.9 and y>-28.5) or z<-.4:continue
    pos.append((x,y,z+.3*r,min(r,.6),len(pos)))
RK=[rock(i+20,2) for i in range(8)];rocks('Piedritas',pos,'tierra')
# poste de amarre con cuerda en la orilla
lathe('Poste_amarre',[(0,-1),(.24,-1),(.25,0),(.23,1.5),(.27,1.6),(.27,1.75),(.2,1.85),(0,1.87)],(4.6,-31,.4),'vigas','tierra',20,(1,.5))
tt=np.linspace(0,2*np.pi*5,220);RP=[np.stack([4.6+.30*np.cos(tt),-31+.30*np.sin(tt),1.45+tt/tt[-1]*.42],1)]
s=np.linspace(0,1,120);RP.append(np.stack([4.6+(3.2-4.6)*s,-31+(-11.9+31)*s,1.7+(9.0-1.7)*s-2.6*4*s*(1-s)*.5],1))
def tube(name,pts,r,m,cc,ns=10,uvs=.25):
    pts=np.asarray(pts,float);t=np.gradient(pts,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;up=np.where(np.abs(t[:,2:3])>.9,np.array([[1.,0,0]]),np.array([[0,0,1.]]));a=np.cross(up,t);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(t,a);u=np.linspace(0,2*np.pi,ns+1);r=np.broadcast_to(r,(len(pts),))
    V=pts[:,None]+r[:,None,None]*(np.cos(u)[None,:,None]*a[:,None]+np.sin(u)[None,:,None]*b[:,None]);L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))])
    UU=np.stack([np.repeat(L/uvs*.5,ns+1),np.tile(u/(2*np.pi)*.25,len(pts))],1);return obj(name,V.reshape(-1,3),grid(len(pts),ns+1),UU,m,cc,True)
tube('Cuerda1',RP[0],.045,'cuerda','tierra')
# ================= ATRIL CON EL LIBRO DE LA LISTA (origen local: centro del libro) =================
def openbook(name,W,H,thick,texL,texR,cc,sag=.16,cover='cuero',edge='canto',n=40):
    """libro abierto plano en XY; lomo en x=0; paginas curvas. devuelve objetos"""
    R=[]
    t=np.linspace(0,1,n)
    prof=lambda t:thick*(.35+ .95*np.sin(np.clip(t*2.3,0,np.pi/2))**.8*(1-.42*t**1.6))
    for s,tx in((-1,texL),(1,texR)):
        x=s*W*(t+.012);z=prof(t);y=np.linspace(-H/2,H/2,12);XX,YY=np.meshgrid(x,y,indexing='ij');ZZ=np.repeat(z[:,None],12,1)
        U=np.stack([np.repeat((t if s>0 else 1-t),12),np.tile(np.linspace(0,1,12),n)],1);R.append(obj(name+('_pagD' if s>0 else '_pagI'),np.stack([XX,YY,ZZ],-1).reshape(-1,3),grid(n,12),U,tx,cc,True))
        # canto de las hojas
        for yy in(-H/2,H/2):
            V=np.concatenate([np.stack([x,np.full(n,yy),z],1),np.stack([x,np.full(n,yy),np.full(n,.0)],1)]);i=np.arange(n-1);R.append(obj(name+'_canto',V,np.stack([i,i+1,i+1+n,i+n],1),np.stack([np.tile(t,2),np.repeat([1,0],n)*.6],1),edge,cc))
        V=np.array([(x[-1],-H/2,z[-1]),(x[-1],H/2,z[-1]),(x[-1],H/2,0),(x[-1],-H/2,0)]);R.append(obj(name+'_cantoL',V,[[0,1,2,3]],[(0,.6),(1,.6),(1,0),(0,0)],edge,cc))
    A=Acc();m=.035*W/.3
    for s in(-1,1):A.box((s*(W/2+m*.4),0,-thick*.14),(W+m,H+2*m,thick*.26),tex=W*3)
    A.box((0,0,-thick*.2),(m*1.3,H+2*m,thick*.4),tex=W*3);R.append(A.out(name+'_tapa',cover,cc));return R
def parent(objs,name,loc,rot=(0,0,0),c='x'):
    e=bpy.data.objects.new(name,None);col(c).objects.link(e);e.location=loc;e.rotation_euler=rot
    for o in objs:o.parent=e
    return e
def newobjs(f):
    a=set(bpy.data.objects);f();return [o for o in bpy.data.objects if o not in a]
def lectern():
    openbook('Lista',.42,.60,.075,'pergamino','pergamino','atril')
    A=Acc();A.box((0,.0,-.055),(1.02,.74,.05));A.box((0,-.37,-.0),(1.02,.04,.09));A.out('Atril_tabla','vigas','atril')
O=newobjs(lectern);atr=parent(O,'ATRIL',(-1.5,-8.2,3.32),(math.radians(24),0,math.pi),'atril')
def lect2():
    A=Acc();A.box((-1.5,-8.05,2.62),(.20,.20,1.25));A.box((-1.5,-8.05,2.06),(.95,.75,.12));A.beam((-1.5,-8.05,2.5),(-1.05,-8.05,2.1),.1,.1);A.beam((-1.5,-8.05,2.5),(-1.95,-8.05,2.1),.1,.1);A.out('Atril_pie','vigas','atril')
    # mesita con lampara junto al libro
    A=Acc();A.box((-2.46,-8.05,3.18),(.62,.6,.06));[A.box((-2.46+a,-8.05+b,2.6),(.06,.06,1.15)) for a in(-.26,.26) for b in(-.25,.25)];A.out('Mesita','vigas','atril')
    lathe('Lampara_libro',np.array(lampp)*.75+np.array([0,.0]),(-2.40,-8.02,3.345),bron,'atril',26)
    lathe('Tintero',[(0,0),(.045,0),(.055,.03),(.045,.06),(.025,.07),(.03,.085),(.02,.085),(0,.06)],(-2.26,-8.22,3.21),clay,'atril',20)
lect2()
def quill():
    t=np.linspace(0,1,40);sp=np.stack([.05*np.sin(t*1.6)*t,np.zeros(40),t*.46],1);tube('Pluma_cana',sp,np.interp(t,[0,.03,.3,1],[.0008,.0034,.0036,.001]),cmat('cana',(.72,.60,.42)),'pluma',8)
    V=[];F=[];n=0;q=np.random.default_rng(1)
    for i in range(150):
        k=.26+.74*i/150;c=np.array([np.interp(k,t,sp[:,0]),0,np.interp(k,t,sp[:,2])]);w=.052*np.sin(np.clip((k-.24)/.76,0,1)**.6*np.pi)**.7*(1+.1*q.normal())+.003
        for s in(-1,1):
            d=np.array([s*w*.9,s*.006*q.normal(),w*1.0]);p=np.array([0,0,.0042]);V+=[c-p,c+p,c+d+p*.3,c+d-p*.6];F.append([n,n+1,n+2,n+3]);n+=4
    obj('Pluma_barbas',V,F,None,cmat('barbas',(.42,.37,.30)),'pluma')
parent(newobjs(quill),'PLUMA',(-2.26,-8.22,3.24),(0,0,0),'pluma')
# ================= MESA CON LA BIBLIA (lejos del arca) =================
BX,BY,BZ=0.,500.,1.
def bible():
    for nm,tr in(('BibliaG','pagina_genesis'),('BibliaL','pagina_lucas')):
        o=openbook(nm,.30,.425,.058,'pagina_texto',tr,nm)
        for a in o:a.location=(BX,BY,BZ+.012)
    tt=np.linspace(0,1,40);w=.009                       # cinta dorada
    zz=.036+.046*np.sin(np.minimum(1,tt*1.6)*np.pi/2);kk=np.clip((tt-.86)/.12,0,1);zz=zz*(1-kk*kk*(3-2*kk))-.004*kk;P=np.stack([-.022-.035*tt**2-.008*np.sin(tt*6),.2-.49*tt,zz],1)
    V=np.concatenate([P-[w,0,0],P+[w,0,0]])+[BX,BY,BZ];i=np.arange(39);obj('Cinta',V,np.stack([i,i+1,i+41,i+40],1),None,cmat('cinta',(.55,.33,.07)),'mesa',True)
    X,Y=np.meshgrid(np.linspace(-1.6,1.6,3),np.linspace(-1.2,1.6,3),indexing='ij');P=np.stack([X.ravel()+BX,Y.ravel()+BY,np.full(9,BZ-.016)],1);obj('Mesa',P,grid(3,3),(P[:,:2]-[BX,BY])/np.array([3.2,1.6]),'mesa','mesa')
    cera=cmat('cera',(.80,.66,.42))
    global VEL;VEL=[(-.46,.26,.20,.036),(.47,.29,.27,.040),(.56,.12,.12,.034),(-.56,.06,.11,.032),(.15,.46,.24,.034)]
    for i,(x,y,h,r) in enumerate(VEL):
        u=np.linspace(0,2*np.pi,33);q=np.random.default_rng(i);z=np.linspace(0,1,26);UU,ZZ=np.meshgrid(u,z,indexing='ij');dr=1+.10*np.maximum(0,sum(np.sin(k*UU+q.random()*6) for k in(3,5,7)))*ZZ**.5+.05*np.sin(ZZ*9+UU)
        V=np.stack([r*dr*np.cos(UU),r*dr*np.sin(UU),h*ZZ+.006*np.sin(3*UU+i)*ZZ],-1).reshape(-1,3);top=np.array([[r*.1*np.cos(a),r*.1*np.sin(a),h-.014] for a in u]);V=np.concatenate([V,top])+[BX+x,BY+y,BZ-.014];F=grid(33,26).tolist();a=26*33
        for j in range(32):F.append([j*26+25,(j+1)*26+25,a+j+1,a+j])
        obj(f'Vela{i}',V,F,None,cera,'mesa',True);tube(f'Mecha{i}',[(BX+x,BY+y,BZ+h-.03),(BX+x+.001,BY+y,BZ+h-.012),(BX+x+.004,BY+y,BZ+h-.002)],.0016,cmat('mecha',(.02,.015,.01)),'mesa',6)
        lathe(f'Platillo{i}',[(0,-.012),(r*1.7,-.012),(r*2.0,.004),(r*1.9,.004),(r*1.6,-.006),(0,-.006)],(BX+x,BY+y,BZ-.002),bron,'mesa',30)
    # rollos de pergamino al fondo
    for i,(x,y,a,l) in enumerate([(-.72,.50,.3,.5),(-.66,.60,.5,.46),(.80,.55,-.4,.5)]):
        d=np.array([np.cos(a),np.sin(a),0])*l/2;tube(f'Rollo{i}',np.linspace(np.array([BX+x,BY+y,BZ+.03])-d,np.array([BX+x,BY+y,BZ+.03])+d,8),.042,'pergamino','mesa',20,1.)
bible()
# hoja que se levanta: se deforma en cada fotograma
obj('Hoja_vuela',np.zeros((40*24,3)),grid(40,24),np.stack([np.repeat(np.linspace(0,1,40),24),np.tile(np.linspace(0,1,24),40)],1),'pagina_texto','hoja',True)
# ================= PRIMER PLANO DESENFOCADO =================
RK=[rock(i) for i in range(8)]
rocks('PP_rocas',[(-1.0,0,-.95,.62,3),(.95,.1,-1.05,.6,4),(0,.3,-1.32,.7,6)],'pp_rocas')
A=Acc();A.box((-.62,0,0),(.22,.22,4));A.box((.2,.0,1.02),(3,.2,.2));A.out('PP_viga','interior','pp_viga')
# ================= FIGURAS: SDF suave + marching cubes =================
from skimage.measure import marching_cubes
def sdf(prims,res,k=.06,pad=.12):
    A0=np.min([np.minimum(p[0],p[1])-max(p[2],p[3]) for p in prims],0)-pad;B0=np.max([np.maximum(p[0],p[1])+max(p[2],p[3]) for p in prims],0)+pad
    n=np.ceil((B0-A0)/res).astype(int)+1;g=np.stack(np.meshgrid(*[A0[i]+np.arange(n[i])*res for i in range(3)],indexing='ij'),-1).astype(np.float32);E=np.zeros(n,np.float32)
    for a,b,ra,rb,*sq in prims:
        a=np.asarray(a,np.float32);b=np.asarray(b,np.float32);sq=np.asarray(sq[0] if sq else (1,1,1),np.float32);p=(g-a)/sq;d=(b-a)/sq;h=np.clip((p@d)/max(1e-6,d@d),0,1);r=ra+(rb-ra)*h;E+=np.exp(-(np.sqrt(((p-h[...,None]*d)**2).sum(-1))-r)*sq.min()/k)
    v,f,_,_=marching_cubes(-k*np.log(E+1e-30),0,spacing=(res,)*3);return v+A0,f[:,::-1]
def fig(name,prims,res,k,c,cc='figuras'):
    v,f=sdf(prims,res,k);o=obj(name,v,f,None,cmat(f'fig_{c}',c),cc,True);o.hide_render=True;return o
NP=20
def legs4(ph,L,W,hh,r0,r1,r2,amp,kn):
    P=[]
    for i,(x,y,o) in enumerate([(L,W,0),(L,-W,.5),(-L,W,.25),(-L,-W,.75)]):
        a=(ph+o)*2*np.pi;sw=amp*np.sin(a);lift=max(0,np.cos(a))*amp*.55;H=np.array([x,y,hh]);foot=np.array([x+sw,y,r2*.6+lift]);knee=(H+foot)/2+np.array([kn*(.5+lift*2)*(1 if x>0 else -1),0,.02]);P+=[(H,knee,r0,r1),(knee,foot,r1,r2),(foot,foot+np.array([r2*.7,0,-r2*.1]),r2,r2)]
    return P
V3=lambda *a:np.array(a,float)
for ph in range(NP):                              # todos miran a +x, metros
    p=ph/NP;b=.03*np.sin(p*4*np.pi);s=np.sin(p*2*np.pi)
    e=[(V3(-1.05,0,2.25+b),V3(.85,0,2.35+b),.98,.92,(1,.86,1)),(V3(.9,0,2.6+b),V3(1.65,0,2.95+b),.62,.56),(V3(1.65,0,3.0+b),V3(2.05,0,2.75+b),.55,.34),
       (V3(2.1,0,2.6+b),V3(2.45,.03*s,1.7),.27,.20),(V3(2.45,.03*s,1.7),V3(2.42+.1*s,.06*s,.85),.20,.13),(V3(2.42+.1*s,.06*s,.85),V3(2.7+.15*s,.08*s,.5),.13,.09),
       (V3(1.45,.55,2.9+b),V3(1.15,1.05+.08*s,2.45),.40,.30,(1,.28,1.25)),(V3(1.45,-.55,2.9+b),V3(1.15,-1.05-.08*s,2.45),.40,.30,(1,.28,1.25)),(V3(2.1,.22,2.35),V3(2.75,.30,2.1),.08,.03),(V3(2.1,-.22,2.35),V3(2.75,-.30,2.1),.08,.03),(V3(-2.0,0,2.6),V3(-2.2,.1*s,1.4),.07,.05)]+legs4(p,.85,.45,1.8,.40,.30,.30,.38,.02)
    fig(f'elefante_{ph}',e,.07,.06,(.050,.042,.038))
    n=.10*np.sin(p*4*np.pi)
    e=[(V3(-.75,0,2.35),V3(.65,0,2.62),.52,.58,(1,.8,1)),(V3(.7,0,2.8),V3(1.55+n,0,4.75),.42,.17),(V3(1.55+n,0,4.75),V3(1.62+n,0,4.95),.17,.17),(V3(1.6+n,0,4.95),V3(2.12+n,0,4.72),.17,.085),(V3(1.55+n,.1,5.05),V3(1.5+n,.12,5.27),.035,.045),(V3(1.55+n,-.1,5.05),V3(1.5+n,-.12,5.27),.035,.045),(V3(1.5+n,.15,4.98),V3(1.38+n,.36,5.02),.07,.03),(V3(1.5+n,-.15,4.98),V3(1.38+n,-.36,5.02),.07,.03),(V3(-1.2,0,2.4),V3(-1.35,.06*s,1.5),.04,.06)]+legs4(p,.62,.24,2.25,.20,.105,.10,.48,.05)
    fig(f'jirafa_{ph}',e,.058,.045,(.085,.050,.026))
    e=[(V3(-.62,0,.88+b*.6),V3(.42,0,.92+b*.6),.27,.31,(1,.8,1)),(V3(.5,0,1.02),V3(.78,0,1.20),.38,.33,(1,.85,1.1)),(V3(.9,0,1.22),V3(1.12,0,1.12),.19,.12),(V3(.8,.18,1.45),V3(.8,.2,1.5),.06,.05),(V3(.8,-.18,1.45),V3(.8,-.2,1.5),.06,.05),(V3(-.85,0,.95),V3(-1.25,.06*s,.55),.035,.03),(V3(-1.25,.06*s,.55),V3(-1.42,.1*s,.62),.03,.07)]+legs4(p,.48,.16,.80,.14,.075,.085,.27,.03)
    fig(f'leon_{ph}',e,.035,.03,(.085,.048,.022))
    e=[(V3(-.38,0,.62+b*.4),V3(.30,0,.64+b*.4),.29,.28,(1,.88,1)),(V3(.32,0,.78),V3(.55,0,.92),.17,.13),(V3(.55,0,.94),V3(.76,0,.82),.115,.065),(V3(.52,.1,.96),V3(.46,.24,.90),.045,.03),(V3(.52,-.1,.96),V3(.46,-.24,.90),.045,.03),(V3(-.66,0,.66),V3(-.72,0,.5),.05,.05)]+legs4(p,.27,.13,.45,.075,.045,.045,.15,.02)
    fig(f'oveja_{ph}',e,.028,.024,(.17,.155,.13))
def person(ph,kind):
    p=ph/NP;s=np.sin(p*2*np.pi);b=.018*np.cos(p*4*np.pi);k={'hombre':1.,'mujer':.95,'nino':.62}[kind];st=.17*s;w=.0 if kind!='mujer' else .03
    e=[(V3(.0,0,1.02+b),V3(.02,0,1.38+b),.165,.17,(.72,1.15,1)),(V3(0,0,1.02+b),V3(st*.35,.07,.30),.165+w,.205+w,(.9,1,1)),(V3(0,0,1.02+b),V3(-st*.35,-.07,.30),.165+w,.205+w,(.9,1,1)),(V3(st*.35,.07,.30),V3(st*.7,.08,.12),.20+w,.17+w),(V3(-st*.35,-.07,.30),V3(-st*.7,-.08,.12),.20+w,.17+w),
       (V3(st*1.1,.09,.06+max(0,s)*.03),V3(st*1.1+.14,.09,.05),.055,.045),(V3(-st*1.1,-.09,.06+max(0,-s)*.03),V3(-st*1.1+.14,-.09,.05),.055,.045),
       (V3(.02,0,1.46+b),V3(.03,0,1.56+b),.07,.07),(V3(.04,0,1.66+b),V3(.045,0,1.72+b),.115,.105)]
    if kind=='hombre':e+=[(V3(.0,0,1.74+b),V3(.05,0,1.76+b),.135,.13,(1,1,.7)),(V3(-.16,.13,1.28+b),V3(-.17,-.12,.95+b),.10,.12),(V3(.12,0,1.60+b),V3(.13,0,1.50+b),.06,.045)]
    if kind=='mujer':e+=[(V3(.0,0,1.70+b),V3(-.08,0,1.20+b),.135,.17,(.7,1.2,1))]
    if kind=='nino':e+=[(V3(.03,0,1.70+b),V3(.04,0,1.73+b),.145,.135)]
    for sd in(-1,1):
        a=-sd*s*.16
        if kind=='nino':e+=[(V3(.0,sd*.20,1.38+b),V3(.02,sd*.33,1.22+b),.07,.06),(V3(.02,sd*.33,1.22+b),V3(.03,sd*.43,1.38+b),.055,.045)];continue
        a*=.35;e+=[(V3(.0,sd*.20,1.38+b),V3(a*.5-.02,sd*.28,1.10+b),.075,.075),(V3(a*.5-.02,sd*.28,1.10+b),V3(a+.03,sd*.36,.88+b),.08,.055),(V3(a+.03,sd*.36,.86+b),V3(a+.04,sd*.38,.80+b),.038,.035)]
    if kind=='nino':e=[(q[0]*k,q[1]*k,q[2]*k,q[3]*k,*q[4:]) for q in e]
    else:e=[(q[0]*k,q[1]*k,q[2]*k,q[3]*k,*q[4:]) for q in e]
    return e
for kind,c in(('hombre',(.055,.036,.024)),('mujer',(.065,.032,.026)),('nino',(.08,.058,.036))):
    for ph in range(NP):fig(f'{kind}_{ph}',person(ph,kind),.026 if kind!='nino' else .019,.022,c)
for ph in range(8):                               # aves
    a=np.sin(ph/8*2*np.pi)*.75;V=[(.28,0,0),(-.28,0,.02),(-.42,.07,.02),(-.42,-.07,.02),(0,.05,-.05),(0,-.05,-.05)];F=[(0,4,1,5)]
    V+=[(.12,.03,.02),(-.14,.03,.02),(.10,.33*np.cos(a),.33*np.sin(a)),(-.10,.33*np.cos(a),.33*np.sin(a)),(-.06,.33*np.cos(a)+.32*np.cos(a*.3),.33*np.sin(a)+.32*np.sin(a*.3)),(-.12,.33*np.cos(a)+.30*np.cos(a*.3),.33*np.sin(a)+.3*np.sin(a*.3))];F+=[(6,8,9,7),(8,10,11,9),(1,2,3,1+4)]
    V+=[(x,-y,z) for x,y,z in V[6:12]];F+=[(12,13,15,14),(14,15,17,16)];o=obj(f'ave_{ph}',V,F,None,cmat('ave',(.10,.09,.085)),'figuras');o.hide_render=True
raiz=bpy.data.objects.new('ARCA_RAIZ',None);sc.collection.objects.link(raiz)
for n in('arca','interior','puerta','rampa'):
    for o in COL[n].objects:o.parent=raiz
# mar: malla que se actualiza en cada fotograma
NA,NRR=360,460;obj('Mar',np.zeros((NA*NRR,3)),grid(NA,NRR),None,cmat('mar',(1,1,1)),'mar',True)
np.savez(D+'/puntos.npz',lamp=np.array(LAMP),velas=np.array([(BX+x,BY+y,BZ+h) for x,y,h,r in VEL]),bib=np.array([BX,BY,BZ]))
# camara y motor
cam=bpy.data.objects.new('Camara',bpy.data.cameras.new('Camara'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=24
r=sc.render;r.engine='BLENDER_WORKBENCH';r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=100;r.film_transparent=True;r.fps=24
sh=sc.display.shading;sh.light='FLAT';sh.color_type='TEXTURE';sc.display.render_aa='8'
sh.show_cavity=True;sh.cavity_type='WORLD';sh.cavity_ridge_factor=.3;sh.cavity_valley_factor=1.6
sc.view_settings.view_transform='Raw'
sc.view_layers[0].use_pass_z=True
i=r.image_settings;i.media_type='MULTI_LAYER_IMAGE';i.file_format='OPEN_EXR_MULTILAYER';i.color_depth='16';i.exr_codec='NONE'
bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(D+'/../arca-de-noe.blend'),compress=True,relative_remap=True)
print('OK',len(bpy.data.objects),sum(len(m.polygons) for m in bpy.data.meshes))
