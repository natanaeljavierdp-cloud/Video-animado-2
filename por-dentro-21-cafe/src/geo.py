"""Geometría procedural (numpy): cada malla es dict(v,f,uv) con caras quad/tri y uv por vértice."""
import numpy as np
rng=np.random.default_rng(21)
def M(v,f,uv): return dict(v=np.asarray(v,np.float32),f=np.asarray(f,np.int32),uv=np.asarray(uv,np.float32))
def grid(nu,nv,fn):
    u,v=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1),indexing='ij')
    p=np.stack(fn(u,v),-1).reshape(-1,3)
    i=np.arange((nu+1)*(nv+1)).reshape(nu+1,nv+1)
    f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    return M(p,f,np.stack([u,v],-1).reshape(-1,2))
def lathe(prof,n=32,cap=False):
    """prof: lista (r,z) de abajo hacia arriba"""
    pr=np.array(prof,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; L/=L[-1]
    a=np.linspace(0,2*np.pi,n+1); k=len(pr)
    v=np.stack([np.outer(np.cos(a),pr[:,0]),np.outer(np.sin(a),pr[:,0]),np.outer(np.ones(n+1),pr[:,1])],-1).reshape(-1,3)
    i=np.arange((n+1)*k).reshape(n+1,k)
    f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    uv=np.stack([np.repeat(a/(2*np.pi),k),np.tile(L,n+1)],-1)
    return M(v,f,uv)
def cyl(r,h,n=24,r2=None,hard=.04):
    r2=r if r2 is None else r2;b=min(hard*max(r,r2),h*.2)
    return lathe([(0,0),(r-b,0),(r-b,0),(r,b),(r,b),(r2,h-b),(r2,h-b),(r2-b,h),(r2-b,h),(0,h)],n)
def box(sx,sy,sz,b=.03,uvs=1.):
    b=min(b,min(sx,sy,sz)*.45);V=[];F=[];U=[]
    s=np.array([sx,sy,sz])/2
    def quad(p):
        k=len(V);V.extend(p);F.append([k,k+1,k+2,k+3])
        p=np.array(p);n=np.abs(np.cross(p[1]-p[0],p[2]-p[0]));ax=int(np.argmax(n));o=[i for i in range(3) if i!=ax]
        U.extend((p[:,o]*uvs).tolist())
    for ax in range(3):
        a1,a2=(ax+1)%3,(ax+2)%3
        for sg in(-1,1):
            q=[]
            for e1,e2 in((-1,-1),(1,-1),(1,1),(-1,1)):
                p=np.zeros(3);p[ax]=sg*s[ax];p[a1]=e1*(s[a1]-b);p[a2]=e2*(s[a2]-b);q.append(p)
            quad(q if sg>0 else q[::-1])
    for ax in range(3):
        a1,a2=(ax+1)%3,(ax+2)%3
        for e1 in(-1,1):
            for e2 in(-1,1):
                def P(x,k):
                    p=np.zeros(3);p[ax]=x*(s[ax]-b)
                    if k==0:p[a1]=e1*s[a1];p[a2]=e2*(s[a2]-b)
                    else:p[a1]=e1*(s[a1]-b);p[a2]=e2*s[a2]
                    return p
                q=[P(-1,0),P(1,0),P(1,1),P(-1,1)]
                quad(q if e1*e2>0 else q[::-1])
    return M(V,F,U)
def tube(path,r,n=8,uvl=1.):
    p=np.asarray(path,float);r=np.broadcast_to(r,len(p));t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
    ref=np.array([0,0,1.]) if abs(t[0,2])<.9 else np.array([1.,0,0]);N=[]
    for ti in t:
        ref=ref-ti*ref.dot(ti);ref/=np.linalg.norm(ref);N.append(ref.copy())
    N=np.array(N);B=np.cross(t,N);a=np.linspace(0,2*np.pi,n+1)
    v=(p[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*N[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3)
    i=np.arange(len(p)*(n+1)).reshape(len(p),n+1)
    f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return M(v,f,np.stack([np.tile(a/(2*np.pi),len(p)),np.repeat(L*uvl,n+1)],-1))
def rot(ax=0,ay=0,az=0):
    c,s=np.cos,np.sin
    X=np.array([[1,0,0],[0,c(ax),-s(ax)],[0,s(ax),c(ax)]]);Y=np.array([[c(ay),0,s(ay)],[0,1,0],[-s(ay),0,c(ay)]]);Z=np.array([[c(az),-s(az),0],[s(az),c(az),0],[0,0,1]])
    return Z@Y@X
def xf(m,t=(0,0,0),R=None,s=1.):
    v=m['v']*np.asarray(s,np.float32)
    if R is not None:v=v@np.asarray(R).T
    return dict(m,v=(v+np.asarray(t)).astype(np.float32))
def merge(ms):
    V=[];F=[];U=[];o=0
    for m in ms:
        f=m['f'];f=np.c_[f,f[:,2]*0-1] if f.shape[1]==3 else f
        V.append(m['v']);U.append(m['uv']);F.append(np.where(f>=0,f+o,-1));o+=len(m['v'])
    return M(np.concatenate(V),np.concatenate(F),np.concatenate(U))
def rand_rot(n,r=rng):
    q=r.normal(size=(n,4));q/=np.linalg.norm(q,axis=1)[:,None];return quat(q)
def quat(q):
    w,x,y,z=q.T
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)
def axis_rot(ax,a):
    ax=np.asarray(ax,float);ax=ax/np.linalg.norm(ax,axis=-1,keepdims=True);a=np.asarray(a)
    return quat(np.concatenate([np.cos(a/2)[...,None],np.sin(a/2)[...,None]*ax],-1))
def look_rot(d,up=(0,0,1)):
    """matrices con eje X local = d"""
    d=np.asarray(d,float);d=d/np.linalg.norm(d,axis=-1,keepdims=True);up=np.broadcast_to(np.asarray(up,float),d.shape)
    y=np.cross(up,d);n=np.linalg.norm(y,axis=-1,keepdims=True);y=np.where(n>1e-4,y/np.maximum(n,1e-6),[0,1.,0]);z=np.cross(d,y)
    return np.stack([d,y,z],-1)
def inst_v(base,T,R,s):
    s=np.asarray(s,np.float32);s=s.reshape(-1,1,1) if s.ndim<=1 else s[:,None,:]
    return (np.einsum('nij,nkj->nki',np.asarray(R,np.float32),base['v'][None]*s)+np.asarray(T,np.float32)[:,None]).reshape(-1,3)
def inst(base,T,R,s=1.,uvtile=None):
    """instancias fusionadas; uvtile=(ncol,nrow,idx) elige mosaico del atlas"""
    n=len(T);k=len(base['v']);s=np.broadcast_to(np.asarray(s,np.float32),(n,)+np.shape(s)[1:]) if np.ndim(s)<2 else s
    v=inst_v(base,T,R,s);f=(base['f'][None]+(np.arange(n)*k)[:,None,None]);f=np.where(base['f'][None]<0,-1,f).reshape(-1,base['f'].shape[1])
    uv=np.tile(base['uv'],(n,1)).reshape(n,k,2)
    if uvtile is not None:
        c,r,i=uvtile;i=np.asarray(i);e=.004
        uv=np.clip(uv%1.0001,e,1-e);uv=(uv+np.stack([i%c,i//c],-1)[:,None])/np.array([c,r])
    return M(v,f,uv.reshape(-1,2))
# ---- ruido
from numba import vectorize
@vectorize(['float64(float64,float64,int64)'],nopython=True,target='parallel')
def _vn(x,y,s):
    xi=np.int64(np.floor(x));yi=np.int64(np.floor(y));a=x-xi;b=y-yi
    u=a*a*a*(a*(a*6-15)+10);v=b*b*b*(b*(b*6-15)+10);r=0.
    for i in range(2):
        for j in range(2):
            n=((xi+i)*374761393+(yi+j)*668265263+s*974711)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;q=((n^(n>>16))&0xffff)/65535.
            r+=q*(u if i else 1-u)*(v if j else 1-v)
    return r
def vnoise(x,y,seed=0): return _vn(np.asarray(x,float),np.asarray(y,float),int(seed))
def _old(x,y,seed=0):
    x=np.asarray(x,float);y=np.asarray(y,float);xi=np.floor(x).astype(np.int64);yi=np.floor(y).astype(np.int64);xf_=x-xi;yf=y-yi
    def h(a,b):
        n=(a*374761393+b*668265263+seed*974711)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffff)/65535.
    u=xf_*xf_*xf_*(xf_*(xf_*6-15)+10);v=yf*yf*yf*(yf*(yf*6-15)+10)
    return (h(xi,yi)*(1-u)+h(xi+1,yi)*u)*(1-v)+(h(xi,yi+1)*(1-u)+h(xi+1,yi+1)*u)*v
def fbm(x,y,o=5,seed=0,g=.5):
    a=1.;s=0;t=0
    for k in range(o):s=s+a*vnoise(x*2**k+k*17.3,y*2**k-k*9.1,seed+k);t+=a;a*=g
    return s/t
def ridged(x,y,o=6,seed=0):
    a=1.;s=0;t=0;w=1.
    for k in range(o):
        n=1-np.abs(2*vnoise(x*2**k+k*31.7,y*2**k+k*11.9,seed+k)-1);n=n*n*w;w=np.clip(n*1.6,0,1);s=s+a*n;t+=a;a*=.5
    return s/t
# ---- café
def cherry(nu=40,nv=26):
    """fruta: eje Z, pedúnculo en z=+, ombligo en z=-; largo ~1.7, diámetro ~1.44"""
    th=np.linspace(0,np.pi,nv+1)
    r=.72*np.sin(th)**.92;z=-.85*np.cos(th)
    # corona del ombligo
    pr=[(0,-.80),(.10,-.80),(.13,-.86),(.17,-.862)]+[(a,b) for a,b in zip(r,z) if a>.19]
    pr=[p for p in pr if not(p[1]>.80 and p[0]<.12)]+[(.10,.80),(0,.77)]
    m=lathe(pr,nu);v=m['v'];a=np.arctan2(v[:,1],v[:,0])
    v[:,0]*=1.04;v*= (1+.012*np.sin(3*a+1)+.012*np.sin(2*a))[:,None];return m
def bean(nu=28,nv=18,groove=1.):
    """semilla: media elipse, cara plana en -Z con surco; largo en X 1.2"""
    def fn(u,v):
        th=u*2*np.pi;ph=v*np.pi
        x=-.62*np.cos(ph);r=np.sin(ph)**.85;y=.43*r*np.cos(th);z=.40*r*np.sin(th)
        flat=z<0;z=np.where(flat,z*.30,z)
        g=np.exp(-(( y-.035*np.sin(x*7))/.045)**2)*flat*np.clip(1.15-(x/.60)**2,0,1);z=z+g*.11*groove
        return x,y,z+.1
    m=grid(nu,nv,fn);return m
def leaf(nl=14,nw=6,wav=.05,curl=.35,fold=.25,L=1.,W=.40):
    def fn(u,v):
        s=v*2-1;w=W*.56*np.sin(np.pi*np.clip(u,0,1)**.80)**1.25
        w=np.maximum(w,.006);x=L*u;y=w*s
        z=fold*np.abs(y)+wav*np.sin(u*24+s*1.3)*np.abs(s)**2*np.sin(np.pi*u)
        a=curl*u;return x*np.cos(a*.6)-z*np.sin(a),y,z*np.cos(a)-x*np.sin(a*u)
    return grid(nl,nw,fn)

def flag(t,L=1.5,H=1.,unf=1.,seed=0.,nu=72,nv=40,wind=1.):
    """tela ondeando; asta en x=0, vuela hacia +X, cara visible hacia -Y. unf 0=recogida..1=desplegada. Conserva longitudes."""
    s=np.linspace(0,1,nu+1);v=np.linspace(0,1,nv+1);S,V=np.meshgrid(s,v,indexing='ij');w=2*np.pi*1.05*wind;ph=(V-.5)*.55+seed
    amp=(.72+.55*(1-unf))*(S**.5)
    th=amp*(np.sin(2*np.pi*1.25*S-w*t+ph)+.35*np.sin(2*np.pi*2.6*S-w*1.63*t+ph*2.1+1.))+.10*np.sin(w*.37*t+seed)
    dr=(.06+.9*(1-unf)**1.2)*(S**1.1)                      # caída por gravedad
    ds=L/nu;cx=np.cos(th)*np.cos(dr);cy=np.sin(th);cz=-np.sin(dr)*np.abs(np.cos(th))
    I=lambda a:np.concatenate([np.zeros((1,nv+1)),np.cumsum((a[1:]+a[:-1])/2,0)],0)*ds
    X,Y,Z=I(cx),I(cy),I(cz);Z=Z+V*H*(1-.12*(1-unf)*S)+.030*H*np.sin(2*np.pi*(1.3*S)-w*1.1*t+seed)*S+.012*H*np.sin(2*np.pi*(2.7*S+V)-w*1.7*t+seed)*S
    p=np.stack([X,Y,Z],-1).reshape(-1,3);i=np.arange((nu+1)*(nv+1)).reshape(nu+1,nv+1)
    f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    return M(p,f,np.stack([S,V],-1).reshape(-1,2))
