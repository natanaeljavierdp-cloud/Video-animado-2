"""Utilidades de geometria: todo se genera en numpy y se pasa a Blender."""
import numpy as np, bpy
from math import *
def T(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
def S(x,y=None,z=None):
    y=x if y is None else y; z=x if z is None else z
    return np.diag([x,y,z,1.0])
def R(ax,deg):
    a=radians(deg); c,s=cos(a),sin(a); m=np.eye(4)
    i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[ax]
    m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s; return m
def ap(m,v): v=np.asarray(v,float); return v@m[:3,:3].T+m[:3,3]
def nz(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def look(p,d,up=(0,0,1)):
    """matriz con eje Z local -> d"""
    z=nz(d); x=np.cross(up,z)
    if np.linalg.norm(x)<1e-3: x=np.cross((0,1,0),z)
    x=nz(x); y=np.cross(z,x); m=np.eye(4); m[:3,0]=x;m[:3,1]=y;m[:3,2]=z;m[:3,3]=p; return m

class MB:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.m=[];s.sm=[];s.n=0;s.mats=[]
    def mi(s,mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)
    def add(s,v,f,mat,uv=None,smooth=True,M=None):
        v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,int).reshape(-1,4)
        if M is not None: 
            v=ap(M,v)
            if np.linalg.det(M[:3,:3])<0:
                f=np.where(f[:,3:4]<0, np.c_[f[:,0],f[:,2],f[:,1],f[:,3]], f[:,::-1])
        if uv is None: uv=np.zeros((len(v),2))
        s.v.append(v);s.f.append(np.where(f<0,-1,f+s.n));s.uv.append(np.asarray(uv,float).reshape(-1,2))
        s.m.append(np.full(len(f),s.mi(mat)));s.sm.append(np.full(len(f),bool(smooth)))
        k=s.n; s.n+=len(v); return slice(k,s.n)
    def grid(s,P,mat,cu=False,cv=False,smooth=True,M=None,uvs=(1,1),flip=False):
        """P[nu,nv,3]; cu/cv: cerrado"""
        P=np.asarray(P,float); nu,nv=P.shape[:2]
        if cu: P=np.concatenate([P,P[:1]],0); nu+=1
        if cv: P=np.concatenate([P,P[:,:1]],1); nv+=1
        i=np.arange(nu*nv).reshape(nu,nv)
        f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
        if flip: f=f[:,::-1]
        u,v=np.meshgrid(np.linspace(0,uvs[0],nu),np.linspace(0,uvs[1],nv),indexing='ij')
        return s.add(P.reshape(-1,3),f,mat,np.stack([u,v],-1),smooth,M)
    def lathe(s,prof,mat,n=40,M=None,smooth=True,uvs=(1,1),a0=0,a1=360,sq=None):
        pr=np.asarray(prof,float); a=np.radians(np.linspace(a0,a1,n+1))
        P=np.stack([np.outer(np.cos(a),pr[:,0]),np.outer(np.sin(a),pr[:,0]),np.tile(pr[:,1],(n+1,1))],-1)
        if sq: P[...,1]*=sq
        return s.grid(P,mat,smooth=smooth,M=M,uvs=uvs)
    def cyl(s,r,h,mat,n=32,M=None,r2=None,cap=None,uvs=(1,1),smooth=True):
        r2=r if r2 is None else r2
        s.lathe([(r,0),(r2,h)],mat,n,M,smooth,uvs); c=cap or mat
        s.lathe([(r2,h),(0,h)],c,n,M,False,(1,1)); s.lathe([(0,0),(r,0)],c,n,M,False,(1,1))
    def disc(s,r,mat,n=40,M=None,r0=0):
        """disco con uv planar"""
        a=np.linspace(0,2*pi,n+1); rr=np.array([r0,r]) 
        P=np.stack([np.outer(np.cos(a),rr),np.outer(np.sin(a),rr),np.zeros((n+1,2))],-1)
        sl=s.grid(P,mat,smooth=False,M=M); 
        s.uv[-1]=P.reshape(-1,3)[:,:2]/(2*r)+.5; return sl
    def sph(s,r,mat,M=None,n=20,noise=0,seed=0,uvs=(1,1),freq=3):
        r=np.broadcast_to(r,3); a=np.linspace(0,2*pi,2*n+1); b=np.linspace(-pi/2,pi/2,n+1)
        P=np.stack([np.outer(np.cos(a),np.cos(b)),np.outer(np.sin(a),np.cos(b)),np.tile(np.sin(b),(2*n+1,1))],-1)
        if noise: P=P*(1+noise*wob(P*freq,seed))[...,None]
        return s.grid(P*r,mat,M=M,uvs=uvs)
    def tube(s,path,r,mat,n=10,closed=False,M=None,uvs=(1,1),flat=1.0,caps=True):
        p=np.asarray(path,float); L=len(p); r=np.broadcast_to(np.asarray(r,float),L)
        t=nz(np.roll(p,-1,0)-np.roll(p,1,0)) if closed else nz(np.gradient(p,axis=0))
        N=np.zeros_like(p); u=np.array([0,0,1.]) if abs(t[0][2])<.9 else np.array([1.,0,0])
        for i in range(L):
            u=u-t[i]*(u@t[i]); u=nz(u); N[i]=u
        B=np.cross(t,N); a=np.linspace(0,2*pi,n+1)[:-1]
        P=p[:,None]+ (np.cos(a)[None,:,None]*N[:,None]+flat*np.sin(a)[None,:,None]*B[:,None])*r[:,None,None]
        s.grid(P,mat,cu=closed,cv=True,M=M,uvs=uvs,flip=True)
        if caps and not closed:
            for k,fl in ((0,True),(-1,False)):
                c=p[k]; ring=P[k]; v=np.r_[[c],ring]; i=np.arange(n); f=np.c_[np.zeros(n,int),1+i,1+(i+1)%n,np.full(n,-1)]
                if fl: f=np.c_[f[:,0],f[:,2],f[:,1],f[:,3]]
                s.add(v,f,mat,None,True,M)
    def box(s,sx,sy,sz,mat,M=None,b=0.0,uvs=1.0):
        """caja centrada; b=bisel"""
        h=np.array([sx,sy,sz])/2; b=min(b,h.min()*.98)
        V=[];F=[];U=[];k=0
        for ax in range(3):
            i,j=[(1,2),(2,0),(0,1)][ax]
            for sg in (-1,1):
                q=np.zeros((4,3)); q[:,ax]=sg*h[ax]
                for c,(p1,p2) in enumerate([(-1,-1),(1,-1),(1,1),(-1,1)]): q[c,i]=p1*(h[i]-b); q[c,j]=p2*(h[j]-b)
                V.append(q);F.append([k,k+1,k+2,k+3] if sg>0 else [k+3,k+2,k+1,k]);k+=4
                U.append(q[:,[i,j]]*uvs)
        V=np.concatenate(V)
        s.add(V,F,mat,np.concatenate(U),False,M)
        if b>0:
            # aristas y esquinas
            f=[];idx=lambda sgn,ax: None
            C={}
            for n_,p in enumerate(V):
                ax=[a for a in range(3) if abs(abs(p[a])-h[a])<1e-9 and all(abs(p[o])<=h[o]-b+1e-9 for o in range(3) if o!=a)]
                a=n_//8; C[(a,)+tuple(np.sign(p).astype(int))]=n_
            for a,b_ in ((0,1),(1,2),(2,0)):
                o=3-a-b_
                for sa in (-1,1):
                    for sb in (-1,1):
                        g=[1,1,1];g[a]=sa;g[b_]=sb
                        lo=list(g);hi=list(g);lo[o]=-1;hi[o]=1
                        q=[C[(a,)+tuple(lo)],C[(b_,)+tuple(lo)],C[(b_,)+tuple(hi)],C[(a,)+tuple(hi)]]
                        n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); out=np.zeros(3);out[a]=sa;out[b_]=sb
                        f.append(q if n@out>0 else q[::-1])
            for sx_ in (-1,1):
                for sy_ in (-1,1):
                    for sz_ in (-1,1):
                        q=[C[(a,sx_,sy_,sz_)] for a in range(3)]
                        n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]])
                        if n@np.array([sx_,sy_,sz_])<0: q=q[::-1]
                        f.append(q+[-1])
            s.add(V,f,mat,np.concatenate(U),False,M)
    def prism(s,poly,h,mat,M=None,side=None,uv=1.0,smooth=False):
        """extrusion de poligono (n,2) en z [0,h], abanico desde centroide"""
        p=np.asarray(poly,float); n=len(p); c=p.mean(0); i=np.arange(n);j=(i+1)%n
        top=np.c_[np.r_[[c],p],np.full(n+1,h)]; bot=top.copy(); bot[:,2]=0
        s.add(top,np.c_[np.zeros(n,int),1+i,1+j,np.full(n,-1)],mat,top[:,:2]*uv+.5,False,M)
        s.add(bot,np.c_[np.zeros(n,int),1+j,1+i,np.full(n,-1)],mat,bot[:,:2]*uv+.5,False,M)
        P=np.stack([np.c_[p,np.zeros(n)],np.c_[p,np.full(n,h)]],1)
        s.grid(P,side or mat,cu=True,M=M,smooth=smooth)
    def join(s,o,M=None):
        for v,f,uv,m,sm in zip(o.v,o.f,o.uv,o.m,o.sm):
            pass
        V=np.concatenate(o.v);F=np.concatenate(o.f);UV=np.concatenate(o.uv);Mt=np.concatenate(o.m);Sm=np.concatenate(o.sm)
        if M is not None: V=ap(M,V)
        s.v.append(V);s.f.append(np.where(F<0,-1,F+s.n));s.uv.append(UV)
        s.m.append(np.array([s.mi(x) for x in o.mats])[Mt]);s.sm.append(Sm);s.n+=len(V)
    def arrays(s): return [np.concatenate(x) for x in (s.v,s.f,s.uv,s.m,s.sm)]
    def obj(s,name,coll=None):
        V,F,UV,Mi,Sm=s.arrays(); return mkobj(name,V,F,UV,Mi,Sm,s.mats,coll)

def mkobj(name,V,F,UV,Mi,Sm,mats,coll=None,cornerUV=None):
    me=bpy.data.meshes.new(name); tri=F[:,3]<0; cnt=np.where(tri,3,4)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel())
    fl=F.ravel(); keep=fl>=0; loops=fl[keep]
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index',loops.astype(np.int32))
    me.polygons.add(len(F)); st=np.r_[0,np.cumsum(cnt)[:-1]]
    me.polygons.foreach_set('loop_start',st.astype(np.int32))
    me.polygons.foreach_set('material_index',Mi.astype(np.int32)); me.polygons.foreach_set('use_smooth',Sm.astype(bool))
    for m in mats: me.materials.append(getmat(m))
    l=me.uv_layers.new(name='UV'); u=(cornerUV.reshape(-1,2)[keep] if cornerUV is not None else UV[loops])
    l.uv.foreach_set('vector',u.astype(np.float32).ravel())
    me.update(calc_edges=True)
    o=bpy.data.objects.new(name,me); (coll or bpy.context.scene.collection).objects.link(o); return o

MATS={}
def s2l(c): c=np.asarray(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def hexc(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
def defmat(name,color=None,img=None,rough=.6,metal=0.0):
    MATS[name]=dict(color=color,img=img,rough=rough,metal=metal)
def getmat(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    d=MATS.get(name) or dict(color=name if name.startswith('#') else '#ff00ff',img=None,rough=.7,metal=0.)
    m=bpy.data.materials.new(name); c=s2l(hexc(d['color'] or '#ffffff')); m.diffuse_color=(*c,1); m.roughness=d['rough']; m.metallic=d['metal']
    if d['img'] is not None:
        m.use_nodes=True; nt=m.node_tree; n=nt.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(d['img'],check_existing=True); nt.nodes.active=n; n.select=True
    return m
def wob(P,seed=0):
    """ruido suave barato (suma de senos)"""
    rg=np.random.RandomState(seed+11); o=0
    for k in range(6):
        w=rg.normal(size=3)*(1+k*.5); o=o+np.sin(P@w+rg.rand()*6.3)/(1+k*.4)
    return o/2.6
def sm(t,a,b):
    x=np.clip((t-a)/(b-a),0,1); return x*x*(3-2*x)
def back(x,s=1.9):
    x=np.clip(x,0,1)-1; return 1+x*x*((s+1)*x+s)
