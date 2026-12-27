"""Construye las naves de 1492 (malla procedural) para Blender."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix

def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)

class MB:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.m=[];s.n=0;s.mats=[];s.sm=[]
    def mi(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s,V,F,UV,mat,smooth=False):
        V=np.asarray(V,float).reshape(-1,3); s.v.append(V); k=s.mi(mat)
        for f,u in zip(F,UV):
            s.f.append([i+s.n for i in f]); s.uv.extend(u); s.m.append(k); s.sm.append(smooth)
        s.n+=len(V)
    def grid(s,P,UV,mat,smooth=True,flip=False):
        P=np.asarray(P,float); n,m=P.shape[:2]; UV=np.asarray(UV,float); F=[];U=[]
        for i in range(n-1):
            for j in range(m-1):
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if flip:q=q[::-1]
                F.append([a*m+b for a,b in q]); U.append([tuple(UV[a,b]) for a,b in q])
        s.add(P.reshape(-1,3),F,U,mat,smooth)
    def box(s,c,size,mat,R=None,uvs=.33):
        x,y,z=[d/2 for d in size]
        V=np.array([[a,b,c_] for a in(-x,x) for b in(-y,y) for c_ in(-z,z)])
        F=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
        L=int(np.argmax(size)); U=[]
        for f in F:
            P=V[f]; sp=np.ptp(P,axis=0); ax=[a for a in range(3) if sp[a]>1e-9]
            if len(ax)<2: ax=[0,1]
            if L in ax: ax=[L]+[a for a in ax if a!=L]
            o=(abs(c[0])*1.37+abs(c[1])*.71+abs(c[2])*.37)
            U.append([(p[ax[0]]*uvs+o,p[ax[1]]*uvs+o*.5) for p in P])
        if R is not None: V=V@np.array(R).T
        s.add(V+np.asarray(c),F,U,mat)
    def beam(s,a,b,w,h,mat,up=(0,0,1)):
        a=np.asarray(a,float);b=np.asarray(b,float);d=b-a;L=np.linalg.norm(d)
        if L<1e-6:return
        x=d/L;y=np.cross(up,x)
        if np.linalg.norm(y)<1e-3:y=np.cross((1,0,0),x)
        y/=np.linalg.norm(y);z=np.cross(x,y)
        s.box((a+b)/2,(L,w,h),mat,np.stack([x,y,z],1))
    def tube(s,P,r,mat,k=8,uvs=.4,cap=False):
        P=np.asarray(P,float);n=len(P);r=np.broadcast_to(np.asarray(r,float),(n,))
        T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
        ref=np.array([0,0,1.]) if abs(T[:,2]).mean()<.8 else np.array([1.,0,0])
        A=np.cross(T,ref);A/=np.linalg.norm(A,axis=1)[:,None]+1e-12;B=np.cross(T,A)
        th=np.linspace(0,2*np.pi,k+1)
        Q=P[:,None]+r[:,None,None]*(np.cos(th)[None,:,None]*A[:,None]+np.sin(th)[None,:,None]*B[:,None])
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        UV=np.stack(np.broadcast_arrays(l[:,None]*uvs,(th*r.mean())[None]*uvs),-1)
        s.grid(Q,UV,mat)
        if cap:
            for q in (Q[0,:-1],Q[-1,:-1][::-1]): s.add(q,[list(range(k))],[[(0,0)]*k],mat)
    def lathe(s,prof,c,mat,k=16,R=None):
        prof=np.asarray(prof,float);th=np.linspace(0,2*np.pi,k+1)
        Q=np.stack([prof[:,None,0]*np.cos(th),prof[:,None,0]*np.sin(th),np.broadcast_to(prof[:,None,1],(len(prof),k+1))],-1)
        if R is not None:Q=Q@np.array(R).T
        UV=np.stack(np.broadcast_arrays(prof[:,None,1]*.4,th[None]*prof[:,0].max()*.4),-1)
        s.grid(Q+np.asarray(c),UV,mat)
    def obj(s,name,coll):
        me=bpy.data.meshes.new(name); me.from_pydata(np.concatenate(s.v),[],s.f)
        ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.asarray(s.uv,'f').ravel())
        for m in s.mats: me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set('material_index',s.m); me.polygons.foreach_set('use_smooth',s.sm)
        me.update(); o=bpy.data.objects.new(name,me); coll.objects.link(o); return o

ZK=-2.4; B=3.95
def sheer(u):
    u=np.asarray(u,float)
    return 2.45+2.1*np.clip((.42-u)/.42,0,1)**2+1.7*np.clip((u-.55)/.45,0,1)**2
def hull(u,z):
    u=np.asarray(u,float);z=np.asarray(z,float);t=np.clip((z-ZK)/6.5,0,1.6)
    xb=6.6+5.2*t**.55; xa=-10-1.9*t; x=xa+(xb-xa)*u
    sec=np.clip((z-ZK+.02)/3.1,0,1); sec=np.sqrt(np.clip(1-(1-sec)**2.3,0,1))
    sec=sec*(1-.11*np.clip((z-.7)/3,0,3)**1.3)
    p=np.clip((u-.52)/.48,0,1); a=1.7+1.3*ss(-1.5,2.5,z); fb=(1-p**a)**(.95-.25*ss(-1,3,z))
    q=np.clip((.45-u)/.45,0,1); tw=.03+.63*ss(-1.7,1.6,z); fs=1-(1-tw)*q**1.8
    return x,B*sec*fb*fs+.10*ss(0,.12,1-u)*0+.06,z
def hp(u,z,sy,off=0.):
    x,y,z=hull(u,z); return np.stack(np.broadcast_arrays(x,sy*(y+off),z),-1)
def u_of_x(x,z):
    us=np.linspace(0,1,400);xs=hull(us,z)[0];return float(np.interp(x,xs,us))

def sag(a,b,s,n=14):
    a=np.asarray(a,float);b=np.asarray(b,float);t=np.linspace(0,1,n)[:,None]
    P=a+(b-a)*t; P[:,2]-=(s*4*t*(1-t))[:,0]; return P

def flag_mesh(name,L,H,mat,coll,taper=1.):
    n,m=40,8;b=MB();i,j=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m),indexing='ij')
    h=H*(1-(1-taper)*i)
    P=np.stack([i*L,0*i,(j-.5)*h],-1);b.grid(P,np.stack([i,j],-1),mat);return b.obj(name,coll)

def lantern_mesh(size):
    key=f'lantern{size}'
    if key in bpy.data.meshes: return bpy.data.meshes[key]
    b=MB();s=size
    b.tube([(0,0,0),(0,0,-.35*s)],.02*s,'iron',6)
    b.lathe([(.001,-.33*s),(.10*s,-.36*s),(.26*s,-.52*s),(.28*s,-.55*s),(.22*s,-.56*s)],(0,0,0),'iron',8)
    for k in range(8):
        a=k*math.pi/4;c,d=math.cos(a),math.sin(a)
        b.beam((.215*s*c,.215*s*d,-.55*s),(.18*s*c,.18*s*d,-1.02*s),.025*s,.025*s,'iron')
    b.lathe([(.20*s,-.56*s),(.17*s,-1.0*s)],(0,0,0),'glass',8)
    b.lathe([(.001,-.66*s),(.05*s,-.74*s),(.065*s,-.82*s),(.04*s,-.9*s),(.001,-.93*s)],(0,0,0),'flame',8)
    b.lathe([(.23*s,-1.0*s),(.23*s,-1.05*s),(.12*s,-1.1*s),(.001,-1.12*s)],(0,0,0),'iron',8)
    c=bpy.data.collections.get('Ships');o=b.obj(key,c);me=o.data;me.name=key;bpy.data.objects.remove(o);return me

def build(name,coll,kind='nao',belly=1.,light_mul=1.):
    """kind: 'nao' (Santa Maria) o 'carabela'."""
    nao=kind=='nao'
    root=bpy.data.objects.new(name,None);coll.objects.link(root)
    out=dict(root=root,sails=[],flags=[],lanterns=[],lights=[])
    b=MB()
    nu,nv=90,34
    us=1-(1-np.linspace(0,1,nu))**1.35
    for sy in(1,-1):
        for off,fl in((0,sy>0),(-.13,sy<0)):
            U=us[:,None];vv=np.linspace(0,1,nv)[None]
            top=sheer(U);z0=ZK if off==0 else 1.2
            Z=z0+(top-z0)*vv
            P=hp(U,Z,sy,off)
            if off<0:P[...,1]=sy*np.maximum(np.abs(P[...,1]),.02)
            X=P[...,0];V=vv*7.2
            b.grid(P,np.stack(np.broadcast_arrays(X/3.2+(.37 if sy>0 else 0),V/3.2),-1),'hull',True,fl)
        # regala
        zc=sheer(us);A=hp(us,zc,sy,.10);C=hp(us,zc,sy,-.2);h=np.array([0,0,.11])
        Q=np.stack([A-h,A+h,C+h,C-h],1);b.grid(Q,np.stack(np.broadcast_arrays(us[:,None]*7,np.arange(4)[None]*.05),-1),'trim',False,sy<0)
        # cintones
        for v0,w,d in((.50,.13,.11),(.62,.10,.10),(.74,.12,.12),(.87,.09,.09)):
            zz=ZK+(sheer(us)-ZK)*v0
            Q=np.stack([hp(us,zz-w,sy,-.02),hp(us,zz-w*.8,sy,d),hp(us,zz+w*.8,sy,d),hp(us,zz+w,sy,-.02)],1)
            b.grid(Q,np.stack(np.broadcast_arrays(us[:,None]*7+v0,np.arange(4)[None]*.05+v0),-1),'trim',False,sy<0)
        # bulárcamas
        for u in np.linspace(.2,.74,10):
            z=np.linspace(-.6,float(sheer(u)),9);P=hp(np.full(9,u),z,sy,.0)
            for i in range(8): b.beam(P[i]+[0,sy*.06,0],P[i+1]+[0,sy*.06,0],.2,.17,'trim',up=(1,0,0))
    # popa plana
    z=np.linspace(ZK+.2,float(sheer(0)),24);t=np.linspace(-1,1,14)
    x,y,_=hull(np.zeros(24),z);P=np.stack(np.broadcast_arrays(x[:,None],y[:,None]*t[None],z[:,None]),-1)
    b.grid(P,np.stack([P[...,1]/3.2,P[...,2]/3.2],-1),'hull',False)
    # roda y quilla, timon
    zz=np.linspace(ZK,float(sheer(1))+.5,16);xx=hull(np.ones(16),zz)[0]
    st=np.stack([xx+.05,0*xx,zz],-1)
    for i in range(15): b.beam(st[i],st[i+1]+(st[i+1]-st[i])*.1,.34,.42,'trim',up=(0,1,0))
    b.beam((-10,0,ZK-.1),(6.8,0,ZK-.1),.36,.45,'trim')
    b.beam((-10.45,0,ZK),(-12.2,0,3.3),.22,1.25,'trim',up=(1,0,.2))
    # cubiertas
    def deck(u0,u1,z,inset=.12,mat='deck'):
        u=np.linspace(u0,u1,24);x,y,_=hull(u,np.full(24,float(z)));y=np.maximum(y-inset,.02);t=np.linspace(-1,1,9)
        P=np.stack(np.broadcast_arrays(x[:,None],y[:,None]*t,np.asarray(z+.06*(1-t**2))[None]),-1)
        b.grid(P,np.stack([P[...,0]/2.6,P[...,1]/2.6],-1),mat,False)
    deck(.03,.93,1.35); deck(.0,.36,3.05 if nao else 2.7); 
    def outline(u0,u1,grow=0.,n=22):
        u=np.linspace(u0,u1,n);x,y,_=hull(u,np.minimum(sheer(u),4.2));return x,y*.99+grow
    def castle(x,y,zb,zt,rail=.75,front=True,back=True,close_bow=False,deckz=None):
        """x: popa->proa; zb, zt arrays"""
        n=len(x)
        for sy in(1,-1):
            Q=np.stack([np.stack([x,sy*y,zb],-1),np.stack([x,sy*y,zt],-1)],1)
            b.grid(Q,np.stack([Q[...,0]/3.2,Q[...,2]/3.2],-1),'hull',True,sy>0)
            Q2=Q.copy();Q2[...,1]-=sy*.1;b.grid(Q2,np.stack([Q[...,0]/3.2,Q[...,2]/3.2],-1),'hull',True,sy<0)
            for i in range(n-1):
                b.beam(Q[i,1],Q[i+1,1],.22,.14,'trim'); 
                b.beam(Q[i,1]+[0,0,rail],Q[i+1,1]+[0,0,rail],.16,.10,'trim')
                b.beam((Q[i,0]*.55+Q[i,1]*.45)+[0,sy*.05,0],(Q[i+1,0]*.55+Q[i+1,1]*.45)+[0,sy*.05,0],.12,.14,'trim')
            d=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
            for s_ in np.arange(0,d[-1]+.01,.42):
                xi,yi,zi,zbi=[np.interp(s_,d,a) for a in(x,y,zt,zb)]
                b.beam((xi,sy*yi,zi),(xi,sy*yi,zi+rail),.09,.09,'trim')
            for s_ in np.arange(0,d[-1]+.01,1.26):
                xi,yi,zi,zbi=[np.interp(s_,d,a) for a in(x,y,zt,zb)]
                b.beam((xi,sy*(yi+.05),zbi),(xi,sy*(yi+.05),zi),.14,.12,'trim',up=(1,0,0))
        for on,i in((back,0),(front,-1)):
            if not on:continue
            if y[i]>.15:
                Y=np.linspace(-y[i],y[i],10)
                Q=np.stack([np.stack([np.full(10,x[i]),Y,np.full(10,zb[i])],-1),np.stack([np.full(10,x[i]),Y,np.full(10,zt[i])],-1)],1)
                b.grid(Q,np.stack([Q[...,1]/3.2,Q[...,2]/3.2],-1),'hull',False)
                for h in(0,rail): b.beam((x[i],-y[i],zt[i]+h),(x[i],y[i],zt[i]+h),.18,.12,'trim')
                for yy in np.arange(-y[i],y[i]+.01,.42): b.beam((x[i],yy,zt[i]),(x[i],yy,zt[i]+rail),.09,.09,'trim')
        if deckz is not None:
            t=np.linspace(-1,1,7);P=np.stack(np.broadcast_arrays(x[:,None],y[:,None]*.98*t,np.full((n,7),deckz)),-1)
            b.grid(P,np.stack([P[...,0]/2.6,P[...,1]/2.6],-1),'deck',False)
    # alcazar
    x,y=outline(0,.355);x0,x1=x[0],x[-1];s=(x1-x)/(x1-x0)
    qz=3.05 if nao else 2.7
    ztop=(4.25+.75*s) if nao else (3.35+1.3*s)
    castle(x,y,np.minimum(sheer(np.linspace(0,.355,22)),ztop-.2),ztop,front=False)
    # mamparo del alcazar
    yb=y[-1];Y=np.linspace(-yb,yb,10);Q=np.stack([np.stack([np.full(10,x1),Y,np.full(10,1.3)],-1),np.stack([np.full(10,x1),Y,np.full(10,qz+.1)],-1)],1)
    b.grid(Q,np.stack([Q[...,1]/3.2,Q[...,2]/3.2],-1),'hull',False)
    b.box((x1+.03,1.1,2.1),(.06,.8,1.45),'dark')
    b.beam((x1,-yb,qz+.9),(x1,yb,qz+.9),.14,.12,'trim')
    for yy in np.arange(-yb,yb,.42): b.beam((x1,yy,qz),(x1,yy,qz+.9),.08,.08,'trim')
    for k in range(7): b.box((x1+.15+.17*(6-k),-1.6,1.5+k*.25),(.22,.9,.05),'trim')
    for d in(-.45,.45): b.beam((x1+1.3,-1.6+d,1.35),(x1+.05,-1.6+d,qz+.05),.06,.2,'trim')
    if nao: # toldilla
        x,y=outline(0,.16);y=y*.93;s=(x[-1]-x)/(x[-1]-x[0])
        castle(x,y,4.6+.5*s,5.9+.5*s,deckz=5.35)
        b.box((x[-1]+.03,-.9,4.0),(.06,.75,1.3),'dark')
    # castillo de proa
    if nao:
        x,y=outline(.77,.985);x=np.r_[x,x[-1]+.9,x[-1]+1.6];y=np.r_[y+.22,.95,.35];n=len(x);y[-6:]=np.maximum(y[-6:],np.linspace(1.5,.4,6))
        s=(x-x[0])/(x[-1]-x[0])
        zb=3.35+.75*s;zt=4.75+.75*s
        castle(x,y,zb,zt,deckz=4.1)
        t=np.linspace(-1,1,7);P=np.stack(np.broadcast_arrays(x[:,None],y[:,None]*t,zb[:,None]),-1);b.grid(P,np.stack([P[...,0]/2.6,P[...,1]/2.6],-1),'hull',False)
        b.box((x[0]-.03,0,2.35),(.06,.8,1.5),'dark')
        yb=float(hull(.77,2.4)[1]);b.box((x[0],0,2.35),(.1,2*yb-.2,2.0),'trim')
    else: deck(.78,.97,2.75)
    # ventanas de popa
    xs=float(hull(0,3.4)[0])
    for yy in(-1.5,-.5,.5,1.5):
        zc=3.7 if nao else 3.0
        b.box((xs-.10,yy,zc),(.08,.56,.66),'window')
        b.box((xs-.15,yy,zc),(.06,.06,.7),'trim');b.box((xs-.15,yy,zc),(.06,.6,.06),'trim')
        for d in(-.34,.34): b.box((xs-.14,yy+d,zc),(.12,.09,.85),'trim')
        for d in(-.4,.4): b.box((xs-.14,yy,zc+d),(.14,.78,.09),'trim')
    # escotilla, cabrestante, bote, barriles, anclas
    b.box((-.9,0,1.5),(2.0,1.7,.28),'trim')
    for k in np.linspace(-.8,.8,8): b.box((-.9+k,0,1.66),(.09,1.5,.06),'deck')
    b.lathe([(.45,1.4),(.3,1.6),(.26,2.2),(.42,2.3),(.42,2.45),(.01,2.46)],(4.2,0,0),'trim',12)
    rs=np.random.RandomState(4)
    for (bx,by) in((-2.4,2.5),(-2.4,1.8),(-1.8,2.7),(3.2,-2.6),(5.2,2.2),(5.2,-2.2)):
        b.lathe([(.01,1.38),(.27,1.38),(.35,1.8),(.27,2.22),(.01,2.22)],(bx,by,0),'trim',12)
        for h in(1.55,2.05): b.lathe([(.32,h-.03),(.335,h),(.32,h+.03)],(bx,by,0),'iron',12)
    if nao:
        i,j=np.meshgrid(np.linspace(-1,1,17),np.linspace(-1,1,9),indexing='ij')
        w=(1-np.abs(i)**2.6)*.8;P=np.stack([2.2+i*2.0,1.2+w*j,1.55+.75*np.abs(j)**2.2+.25*i**4],-1);b.grid(P,np.stack([i,j],-1),'trim')
        b.grid(P+[0,0,.03],np.stack([i,j],-1),'deck')
        for k in(-1.,0,1.): b.box((2.2+k,1.2,2.2),(.2,1.45,.05),'deck')
    for sy in(1,-1):
        ax,ay,az=float(hull(.88,3)[0]),sy*(float(hull(.88,3)[1])+.42),2.2
        b.tube([(ax,ay,az+1.1),(ax,ay,az-1.0)],.075,'iron',6)
        th=np.linspace(-1.1,1.1,11);b.tube(np.stack([ax+.85*np.sin(th),np.full(11,ay),az-.45-.6*np.cos(th)],-1),.07,'iron',6)
        b.beam((ax,ay-.7,az+.95),(ax,ay+.7,az+.95),.16,.16,'trim')
        b.tube(sag((ax,ay,az+1.1),(ax+.8,sy*1.2,3.5),.15),.035,'rope',6)
    # arboladura
    def mast(x,z0,z1,r0,r1,rake=0.):
        z=np.linspace(z0,z1,14);P=np.stack([x+rake*(z-z0),0*z,z],-1);r=np.linspace(r0,r1,14);b.tube(P,r,'mast',14)
        for zz in np.arange(z0+1.4,z1-1,1.5):
            rr=np.interp(zz,z,r)+.015;b.lathe([(rr,zz-.06),(rr+.02,zz),(rr,zz+.06)],(x+rake*(zz-z0),0,0),'rope',12)
        return lambda zz:np.array([x+rake*(zz-z0),0,zz])
    k=1. if nao else .82
    zm,zf,zz_=(16.4,13.2,13.6) if nao else (14.0,11.4,11.6)
    M=mast(.4,1.2,zm+1.4,.36,.24,-.012);mast(.4-.012*zm,zm-.4,zm+7.6*k,.17,.07,-.012)
    F=mast(8.0,3.2 if nao else 2.6,zf+2.2,.25,.10,.02)
    Z=mast(-8.2,3.,zz_+1.6,.2,.08,-.045)
    bs0=np.array([8.8,0,4.3 if nao else 3.4]);bs1=bs0+np.array([7.6,0,3.5])*k
    b.tube([bs0,(bs0+bs1)/2,bs1],[.22,.18,.09],'mast',10,cap=True)
    if nao: # cofa
        c=M(zm+.2);b.lathe([(.35,-.5),(.9,0),(1.15,.05),(1.2,1.0),(1.26,1.05),(1.14,1.05),(1.08,.1),(.25,.1)],c,'trim',20)
    def yard(c,half,r,ang):
        d=np.array([math.sin(ang),math.cos(ang),0]);t=np.linspace(-1,1,13);P=c+d*half*t[:,None];P[:,2]+=.12*t**2
        b.tube(P,r*(1-.55*np.abs(t)**1.5),'mast',10,cap=True)
        for q in np.linspace(-.92,.92,15):
            p=c+d*half*q;b.tube([p+[.0,0,.16],p+[.17,0,.0],p+[.05,0,-.2]],.02,'rope',5)
        return c-d*half,c+d*half
    def sail(nm,yl,yr,cl,cr,bel,mat,n=56,arch=.7):
        u=np.linspace(0,1,n)[:,None,None];v=np.linspace(0,1,n)[None,:,None]
        T=yl+(yr-yl)*u;Bm=cl+(cr-cl)*u;P=T+(Bm-T)*v
        d=(yr-yl)/np.linalg.norm(yr-yl);nrm=np.cross(d,(0,0,1.));nrm*=np.sign(nrm[0]) or 1
        su=np.sin(np.pi*u)
        w=(su**.62)*(np.sin(np.pi*np.clip(v,0,1)**.8*.93)**.75)
        P=P+nrm*(bel*w); P[...,2:]+=arch*su*v**3
        P=P-d*(u-.5)*.07*np.sin(np.pi*v)*np.linalg.norm(yr-yl)
        m=MB();m.grid(P,np.stack(np.broadcast_arrays(u[...,0],1-v[...,0]),-1),mat)
        o=m.obj(name+'_'+nm,coll);o.parent=root
        at=o.data.attributes.new('pin','FLOAT','POINT')
        pin=(np.sin(np.pi*np.clip(u,.0,1))**.5*np.clip(v*1.6,0,1)*(1-.35*v))[...,0];at.data.foreach_set('value',pin.astype('f').ravel())
        out['sails'].append(o)
        # relinga
        for e in(P[0],P[-1],P[:,-1]): b.tube(e[::4],.03,'rope',5) if False else None
        return P
    ang=.16
    rop=[]
    def R(a,c,r=.028,s=.0,n=10): rop.append((a,c,r,s,n))
    yl,yr=yard(M(zm-1.5)+[.45,0,0],7.3*k,.18,ang)
    dz=np.array([0,0,-.22])
    foot=4.9 if nao else 4.2
    cl,cr=np.array([yl[0]+.9,yl[1]*1.04,foot]),np.array([yr[0]+.9,yr[1]*1.04,foot])
    sail('course',yl*[.97,.97,1]+dz,yr*[.97,.97,1]+dz,cl,cr,2.5*belly*k,'sail_cross')
    tl,tr=yard(M(zm+6.3*k)*[1,1,1]+[.25,0,0],2.7*k,.10,ang)
    sail('top',tl+dz*.6,tr+dz*.6,yl*[1,.72,1]+[.45,0,.35],yr*[1,.72,1]+[.45,0,.35],max(1.0*belly,1.0)+.75,'sail_plain',36,.5)
    fl,fr=yard(F(zf-.7)+[.35,0,0],4.7*k,.13,ang)
    fcl,fcr=np.array([fl[0]+.8,fl[1]*1.03,6.6 if nao else 5]),np.array([fr[0]+.8,fr[1]*1.03,6.6 if nao else 5])
    sail('fore',fl*[1,.97,1]+dz,fr*[1,.97,1]+dz,fcl,fcr,1.5*belly*k,'sail_cross2' if nao else 'sail_plain',44)
    # mesana latina
    p0=np.array([-5.2,.35,5.6 if nao else 4.4]);p1=np.array([-11.6,.35,zz_+1.9]);cw=np.array([-12.6,.35,7.6 if nao else 5.6])
    t=np.linspace(0,1,12)[:,None];b.tube(p0+(p1-p0)*t,.11*(1-.5*np.abs(2*t[:,0]-1)),'mast',9,cap=True)
    n=36;u=np.linspace(0,1,n)[:,None,None];v=np.linspace(0,1,n)[None,:,None]
    T=p0+(p1-p0)*(.03+.95*u)+[0,0,-.12];P=T*(1-v)+cw*v
    P=P+np.array([.1,1,0])*(1.0*belly*np.sin(np.pi*u)**.8*np.sin(np.pi*v**.9)*.9)
    m=MB();m.grid(P,np.stack(np.broadcast_arrays(u[...,0],1-v[...,0]),-1),'sail_plain');o=m.obj(name+'_lateen',coll);o.parent=root
    at=o.data.attributes.new('pin','FLOAT','POINT');at.data.foreach_set('value',(np.sin(np.pi*u)**.5*np.sin(np.pi*v**.8)**.5)[...,0].astype('f').ravel());out['sails'].append(o)
    # obenques con flechastes
    def shrouds(top,xs,zsh,step=.42,r=.035):
        for sy in(1,-1):
            feet=[]
            for x in xs:
                z=float(np.interp(x,hull(np.linspace(0,1,200),zsh)[0],sheer(np.linspace(0,1,200))))
                z=max(z,zsh);u=u_of_x(x,min(z,4));f=np.array([x,sy*(float(hull(u,min(z,4))[1])+.38),z-.1]);feet.append(f)
                R(f+[0,0,.5],top+[0,sy*.15,0],r);R(f+[0,0,-.9]-[0,sy*.3,0],f,.03)
                b.lathe([(.01,-.06),(.13,-.05),(.13,.05),(.01,.06)],f+[0,0,.08],'iron',8,[[1,0,0],[0,0,1],[0,-1,0]]);b.lathe([(.01,-.06),(.13,-.05),(.13,.05),(.01,.06)],f+[0,0,.52],'iron',8,[[1,0,0],[0,0,1],[0,-1,0]])
                R(f+[0,0,.08],f+[0,0,.52],.025)
            b.beam(feet[0]+[-.3,-sy*.18,-.02],feet[-1]+[.3,-sy*.18,-.02],.42,.12,'trim')
            H=top[2]-feet[0][2]
            for h in np.arange(1.2,H*.93,step):
                q=[f+[0,0,.5]+(top+[0,sy*.15,0]-f-[0,0,.5])*(h/H) for f in feet]
                for a,c in zip(q[:-1],q[1:]): R(a,c,.016,.02,4)
    shrouds(M(zm),np.linspace(-2.3,1.2,7 if nao else 5),2.4);shrouds(F(zf),np.linspace(6.7,8.4,4),3.6 if nao else 2.6);shrouds(Z(zz_),np.linspace(-9.6,-8.2,3),4.6 if nao else 3.6)
    fw=np.array([11.2 if nao else 10.6,0,4.7 if nao else 4.])
    R(M(zm),fw,.05,.15);R(M(zm-.3),fw-[.4,0,0],.04,.25);R(F(zf+.8),bs1,.04,.1);R(Z(zz_),M(4.5),.035,.1);R(M(zm+7*k),F(zf+1.8),.028,.25);R(M(zm+7*k),Z(zz_+1),.024,.4)
    for sy,(a,t_,f_) in((-1,(yl,tl,fl)),(1,(yr,tr,fr))):
        R(a,M(zm+.4),.028);R(a*[1,.5,1]+[0,0,.1],M(zm+.4),.024);R(t_,M(zm+7.2*k),.02);R(f_,F(zf+1.2),.024)
        R(a,np.array([-7.0,sy*2.9,4.9 if nao else 3.9]),.026,.9,18);R(t_,Z(zz_),.02,.4);R(f_,M(zm-3),.022,.4)
    for sy,c1,c2 in((-1,cl,fcl),(1,cr,fcr)):
        R(c1,np.array([-4.2,sy*3.6,3.3]),.035,.35,14);R(c1,np.array([6.9,sy*3.0,3.4]),.03,.2);R(c2,np.array([2.4,sy*3.75,2.7]),.028,.25);R(c2,bs0+(bs1-bs0)*.55,.026,.12)
    R(cw,np.array([-12.0,0,6.6 if nao else 4.9]),.028);R(p1,Z(zz_+1.4),.02);R(p0,np.array([-4.8,1.2,3.2]),.024)
    for sy in(1,-1):
        for xx in(-3.0,-3.6): R(M(zm+.8),np.array([xx,sy*3.8,2.9]),.028)
        R(bs1*[.93,1,.93],np.array([10.8,sy*1.2,2.6]),.03,.1)
    for a,c,r,s_,n_ in rop: b.tube(sag(a,c,s_,n_ if s_ else 2),r,'rope',5)
    o=b.obj(name+'_body',coll);o.parent=root;out['body']=o
    # gallardetes
    for p,L,H,mt,tp in((M(zm+7.6*k),4.6,.55,'pennant',.12),(F(zf+2.2),2.6,.4,'pennant',.12),(Z(zz_+1.6),1.8,1.2,'flag',1.)):
        f=flag_mesh(name+'_flag',L,H,mt,coll,tp);f.parent=root;f.location=Vector(p)+Vector((0,0,-H*.6));out['flags'].append(f)
    # faroles
    Ls=[((-12.75,0,8.35),1.25,1.),((x1+.25,2.2,qz+2.5),.7,.55),((x1+.25,-2.2,qz+2.5),.7,.55),((7.1,0,6.9),.75,.6),((.9,-.55,5.2),.7,.6),((11.9,0,6.6),.7,.55)] if nao else [((-12.5,0,6.9),1.1,1.),((x1+.25,1.6,qz+2.3),.7,.6),((x1+.25,-1.6,qz+2.3),.7,.6),((7.4,-.6,5.2),.7,.6)]
    p=MB()
    for (lx,ly,lz),sz,pw in Ls:
        me=lantern_mesh(sz);l=bpy.data.objects.new(name+'_lantern',me);coll.objects.link(l);l.parent=root;l.location=(lx,ly,lz);l.visible_shadow=False
        d=bpy.data.lights.new(name+'_L','POINT');d.energy=170*pw*light_mul;d.color=(1.,.47,.14);d.shadow_soft_size=.12
        d.use_custom_distance=True;d.cutoff_distance=35
        lo=bpy.data.objects.new(name+'_L',d);coll.objects.link(lo);lo.parent=l;lo.location=(0,0,-.8*sz);out['lanterns'].append(l);out['lights'].append(lo)
        # pescante
        if lx<-12: p.tube([(lx+1.0,0,lz-2.),(lx+.85,0,lz-.3),(lx+.45,0,lz+.12),(lx,0,lz)],.05,'iron',6)
        elif abs(ly)>1.5: p.tube([(lx-.25,ly,qz),(lx-.25,ly,lz-.1),(lx,ly,lz)],.045,'iron',6)
        elif lx>11: p.tube([(lx-.9,0,lz-1.4),(lx-.7,0,lz),(lx,0,lz)],.045,'iron',6)
        elif lx>5: p.tube([(8.05,0,lz+.12),(lx,ly,lz)],.04,'iron',6)
        else: p.tube([(.4,0,lz+.1),(lx,ly,lz)],.04,'iron',6)
    o=p.obj(name+'_brk',coll);o.parent=root
    return out
