from eng import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.spatial import cKDTree
FT=lambda n,s:ImageFont.truetype(ROOT+n,s)
_tc={}
def ctex(name,tint=(1,1,1),gain=1.,gam=1.,size=1024,sat=1.,relief=.7,rot=False):
    """CC0 texture -> sRGB array with AO and displacement relief multiplied in"""
    d=f'{ROOT}tex/{name}/{name}_2K-JPG_';im=cv2.imread(d+'Color.jpg')[...,::-1].astype(f32)/255
    im=cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA)
    def aux(n):
        q=cv2.imread(d+n+'.jpg',0);return None if q is None else cv2.resize(q,(size,size),interpolation=cv2.INTER_AREA).astype(f32)/255
    ao=aux('AmbientOcclusion');h=aux('Displacement')
    if ao is not None:im=im*(1-relief*.8*(1-ao))[...,None]
    if h is not None:
        h=(h-h.mean())/(h.std()+1e-3);im=im*np.clip(1+.16*relief*h,.35,1.6)[...,None]
    g=im.mean(-1,keepdims=True);im=g+(im-g)*sat;im=np.clip(im,0,1)**gam*gain*np.asarray(tint,f32)
    if rot:im=np.rot90(im).copy()
    return np.clip(im,0,1).astype(f32)
def T(e,key,*a,**k):return e.imgs.get(key) or e.img(key,ctex(*a,**k))
def grid(nu,nv):
    i=np.arange(nu*nv).reshape(nv,nu);return np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
def uvgrid(nu,nv):
    u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv));return u,v
def nz(x,y,s=1.,seed=0):
    """smooth bilinear-sampled fbm in [-.5,.5]"""
    x,y=np.broadcast_arrays((np.asarray(x,float)*s*37+seed*131.7)%512,(np.asarray(y,float)*s*37+seed*77.3)%512)
    xi=x.astype(int)%512;yi=y.astype(int)%512;a=x-np.floor(x);b=y-np.floor(y);x1=(xi+1)%512;y1=(yi+1)%512
    return (NOIB[yi,xi]*(1-a)+NOIB[yi,x1]*a)*(1-b)+(NOIB[y1,xi]*(1-a)+NOIB[y1,x1]*a)*b
def _til():
    from eng import _til as q;b=q(fbm(512,512,5,6,11));return (b-b.mean())*.45
NOIB=_til()*1.6
def tube(path,r,n=10,cap=True,ell=(1,1)):
    P=np.asarray(path,float);m=len(P);r=np.broadcast_to(np.asarray(r,float),(m,));t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
    N=np.zeros_like(P);a=np.array([0,0,1.]) if abs(t[0][2])<.9 else np.array([1.,0,0]);q=np.cross(t[0],a);N[0]=q/np.linalg.norm(q)
    for i in range(1,m):
        q=N[i-1]-t[i]*np.dot(N[i-1],t[i]);N[i]=q/(np.linalg.norm(q)+1e-9)
    B=np.cross(t,N);an=np.linspace(0,2*np.pi,n+1)
    V=P[:,None]+(N[:,None]*np.cos(an)[None,:,None]*ell[0]+B[:,None]*np.sin(an)[None,:,None]*ell[1])*r[:,None,None]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];uv=np.stack(np.broadcast_arrays(np.linspace(0,1,n+1)[None],s[:,None]),-1).reshape(-1,2)
    return V.reshape(-1,3),grid(n+1,m),uv,(P,N,B,s)
def join(parts):
    V=[];F=[];U=[];o=0
    for p in parts:
        V.append(p[0]);F.append(p[1]+o);U.append(p[2]);o+=len(p[0])
    return np.concatenate(V),np.concatenate(F),np.concatenate(U)
def lathe(prof,n=48,jit=0,seed=0,uvs=(1,1)):
    pr=np.asarray(prof,float);a=np.linspace(0,2*np.pi,n+1);r=pr[:,0][:,None]*np.ones(n+1);
    if jit:r=r*(1+jit*nz(np.cos(a)[None]*.5+pr[:,1][:,None]*2,np.sin(a)[None]*.5+pr[:,1][:,None],2,seed))
    V=np.stack([r*np.cos(a),r*np.sin(a),pr[:,1][:,None]*np.ones(n+1)],-1).reshape(-1,3);s=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]
    uv=np.stack(np.broadcast_arrays(a[None]/(2*np.pi)*uvs[0],s[:,None]*uvs[1]),-1).reshape(-1,2);return V,grid(n+1,len(pr)),uv
def smoothpath(P,n):
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t/=t[-1]
    from scipy.interpolate import CubicSpline
    return CubicSpline(t,P)(np.linspace(0,1,n))
def braid(path,r=.02,pitch=5.2,seg=110,sides=8,cut=False,seed=0,taper=.55,tuft=True):
    """three-strand plait swept along path; returns hair mesh, tie mesh"""
    C=smoothpath(path,seg);_,_,_,(P,N,B,s)=tube(C,1,4);L=s[-1];out=[];tt=s/(r*pitch)*2*np.pi;k=np.linspace(0,1,seg);rr=r*(1-(1-taper)*k**1.6)
    g=np.random.default_rng(seed)
    for q in range(3):
        a=tt+q*2*np.pi/3;S=P+(N*(np.sin(a)*1.02)[:,None]+B*(np.sin(2*a)*.52)[:,None])*rr[:,None]
        v,f,u,_=tube(S,rr*.74,sides);u=u*[1.,1/(r*9)]+[q*.33,seed*.17];out.append((v,f,u))
    # stray hairs
    for q in range(14):
        i=g.integers(3,seg-12);d=g.normal(size=3)*r*1.5;p=np.array([C[i]+N[i]*r*g.uniform(-1,1),C[i+4]+d,C[i+9]+d*1.4]);v,f,u,_=tube(smoothpath(p,6),r*.035,3);out.append((v,f,u))
    d=(C[-1]-C[-3]);d/=np.linalg.norm(d)+1e-9
    if tuft:
        for q in range(26):
            o=(N[-1]*g.normal()+B[-1]*g.normal())*rr[-1]*.5;l=r*g.uniform(2,4.2);w=(N[-1]*g.normal()+B[-1]*g.normal())*r*.7
            v,f,u,_=tube(smoothpath([C[-1]-d*r*.5+o,C[-1]+d*l*.5+o*1.5+w*.3,C[-1]+d*l+o*1.2+w],6),np.linspace(1,.15,6)*r*.13,4);out.append((v,f,u))
    if cut:
        d0=(C[0]-C[2]);d0/=np.linalg.norm(d0)
        for q in range(60):
            o=(N[0]*g.normal()+B[0]*g.normal())*r*.7;l=r*g.uniform(.8,2.);w=(N[0]*g.normal()+B[0]*g.normal())*r*.45
            v,f,u,_=tube(smoothpath([C[0]-d0*r*.6+o,C[0]+d0*l*.5+o*1.1,C[0]+d0*l+o*1.1+w],5),np.linspace(1,.4,5)*r*.11,4);out.append((v,f,u))
    i=seg-6;tv,tf,tu,_=tube(np.array([C[j] for j in range(i-4,i+1)]),rr[i]*1.45,12);tu=tu*[2,8]
    return join(out),(tv,tf,tu)
def hairtex(e):
    if 'hair' in e.imgs:return e.imgs['hair']
    h=512;n=cv2.GaussianBlur(np.random.default_rng(5).random((h,h)).astype(f32),(0,0),sigmaX=.9,sigmaY=26);n=(n-n.min())/(n.max()-n.min());m=cv2.GaussianBlur(np.random.default_rng(6).random((h,h)).astype(f32),(0,0),sigmaX=3,sigmaY=40);m=(m-m.min())/(m.max()-m.min())
    k=np.clip(n*1.1*.7+m*.6-.25,0,1)[...,None];c=np.array([.075,.052,.04])*(1-k)+np.array([.27,.20,.145])*k;return e.img('hair',c.astype(f32))
def hairmat(e,name='hair',**k):return e.mat(name,hairtex(e),**{**dict(spec=.035,gloss=16,bump=.0010,wrap=.15,rim=1.),**k})
# ---------------- human -------------------
class Human:
    def __init__(s,n):
        d=np.load(ROOT+n+'.npz',allow_pickle=True);s.v=d['v'].astype(float);s.f=d['f'];s.wi=d['wi'];s.ww=d['ww'];s.names=list(d['names']);s.par=d['par'];s.h=d['bp'][:,:3,3].astype(float);s.ix={n:i for i,n in enumerate(s.names)}
        s.W=np.zeros((len(s.v),len(s.names)));np.put_along_axis(s.W,s.wi,s.ww,1) if False else np.add.at(s.W,(np.arange(len(s.v))[:,None],s.wi),s.ww)
        fn=np.cross(s.v[s.f[:,1]]-s.v[s.f[:,0]],s.v[s.f[:,2]]-s.v[s.f[:,0]]);N=np.zeros_like(s.v)
        for k in range(3):np.add.at(N,s.f[:,k],fn)
        s.n=N/(np.linalg.norm(N,axis=1)[:,None]+1e-12);s.foot=s.v[:,2].min()
    def G(s,pose,rot=None,loc=(0,0,0)):
        """bone global transforms. pose: bone->(rx,ry,rz) degrees in rest world axes"""
        n=len(s.names);R=np.zeros((n,3,3));t=np.zeros((n,3));R0=np.eye(3) if rot is None else np.asarray(rot)
        for i,nm in enumerate(s.names):
            q=pose.get(nm);D=eul(q) if q is not None else np.eye(3);p=s.par[i]
            if p<0:R[i]=R0@D;t[i]=np.asarray(loc)+R0@s.h[i]
            else:R[i]=R[p]@D;t[i]=t[p]+R[p]@(s.h[i]-s.h[p])
        return R,t-np.einsum('nij,nj->ni',R,s.h)
    def skin(s,V,W,G):
        R,t=G;return np.einsum('vb,bij,vj->vi',W,R,V,optimize=True)+W@t
def eul(q):return np.array(Matrix.Rotation(math.radians(q[2]),3,'Z')@Matrix.Rotation(math.radians(q[1]),3,'Y')@Matrix.Rotation(math.radians(q[0]),3,'X'))
def sel(h,mask):
    f=h.f[mask[h.f].all(1)];ids=np.unique(f);m=-np.ones(len(h.v),int);m[ids]=np.arange(len(ids));return ids,m[f]
class Figure:
    """dressed, posable, reusable character: Samson ('sam') or Delilah ('dal')"""
    def __init__(s,e,kind='sam',layer='MAIN',hair='braids',rim=1.,scale=1.,tag='',nbraids=7,shadow=True):
        s.e=e;s.kind=kind;s.h=h=Human(kind);s.parts=[];s.hair=hair;s.layer=layer;v=h.v;s.sc=scale;s.shadow=shadow;t=kind+tag
        skin=e.mat('skin'+t,T(e,'skin','Leather037',(.92,1.02,1.08),1.05,.8,relief=.3,sat=.62),spec=.10,gloss=16,bump=.0006,wrap=.25,rim=rim)
        cl=e.mat('cloth'+t,T(e,'cl'+kind,*(('Fabric030',(1.,.86,.62),1.25,.75) if kind=='sam' else ('Fabric030',(.62,.36,.38),1.1,.8)),size=400),bump=.0012,wrap=.3,rim=rim)
        lea=e.mat('belt'+t,T(e,'belt','Leather037',(.55,.45,.4),.8,1.1),spec=.12,gloss=18,bump=.001,rim=rim);hm=hairmat(e,'hair'+t,rim=rim)
        s.add('body',v,h.f,h.W,skin)
        x,y,z=v.T;hz=h.h[h.ix['head']][2];wz=h.h[h.ix['spine04']][2]+.06 if 'spine04' in h.ix else .3;s.wz=wz
        arm=h.W[:,[i for i,n in enumerate(h.names) if any(k in n for k in('upperarm','lowerarm','wrist','finger','metacarpal'))]].sum(1)
        nk=h.h[h.ix['neck01']][2]
        if kind=='sam':
            m=(z>wz-.02)&(arm<.35)&(z<nk+.0-.35*np.abs(np.abs(x)-.11).clip(0,.2)*0)&~((np.abs(x)<.075)&(z>nk-.06))
            ids,f=sel(h,m);off=.012+.018*np.exp(-((z[ids]-wz-.05)/.07)**2)+.012*(nz(x[ids]*1.5+y[ids],z[ids]*.35,3,2)+.3)
            s.add('top',v[ids]+h.n[ids]*off[:,None],f,h.W[ids],cl,uv=np.stack([np.arctan2(y[ids],x[ids])*1.2,z[ids]*4],-1));hem=-.20
        else:
            m=(z>wz-.02)&(z<nk+.01);ids,f=sel(h,m);hand=h.W[:,[i for i,n in enumerate(h.names) if any(k in n for k in('wrist','finger','metacarpal'))]].sum(1)
            m&=hand<.3;ids,f=sel(h,m);al=arm[ids];off=.014+.03*al*np.clip((.75-z[ids])*2.2,0,1)+.01*(nz(x[ids]*2,z[ids]*.5,3,2)+.3)
            s.add('top',v[ids]+h.n[ids]*off[:,None],f,h.W[ids],cl,uv=np.stack([np.arctan2(y[ids],x[ids])*1.2,z[ids]*4],-1));hem=h.foot+.02
        # skirt lathe with folds
        nr,na=26,129;an=np.linspace(0,2*np.pi,na);tor=(arm<.3);zs=np.linspace(wz+.02,hem,nr);V=np.zeros((nr,na,3));pr=None
        for i,zz in enumerate(zs):
            b=tor&(np.abs(z-zz)<.05);px,py=x[b],y[b];cy=-.02;k=i/(nr-1);d=np.stack([np.cos(an),np.sin(an)],-1)
            sup=np.max(px[None]*d[:,:1]+(py[None]-cy)*d[:,1:],1);
            if pr is not None:sup=np.maximum(sup,pr*.995)
            pr=sup;fold=(np.sin(an*13+1.3*np.sin(an*3))*.5+np.sin(an*22+2)*.3+np.sin(an*7+.5)*.4)*(.004+(.022 if kind=='sam' else .035)*k**.8)
            rr=sup*.97+.012+fold+(.035 if kind=='sam' else .11)*k;V[i]=np.stack([rr*np.cos(an),cy+rr*np.sin(an),np.full(na,zz)+(.006*np.sin(an*13) if i==nr-1 else 0)],-1)
        V=V.reshape(-1,3);W_=np.zeros((len(V),len(h.names)));k=np.repeat(np.linspace(0,1,nr),na)**.8;sd=1/(1+np.exp(-V[:,0]*22));lw=np.clip(k*1.05,0,.9)
        W_[:,h.ix['root']]=1-lw;W_[:,h.ix['upperleg01.L']]=lw*sd;W_[:,h.ix['upperleg01.R']]=lw*(1-sd)
        s.add('skirt',V,grid(na,nr),W_,cl,uv=np.stack([np.tile(np.linspace(0,7,na),nr),V[:,2]*4],-1))
        b=tor&(np.abs(z-wz)<.04);sup=np.max(x[b][None]*np.cos(an)[:,None]+(y[b][None]+.02)*np.sin(an)[:,None],1)*.98+.026;B=[]
        for dz in(-.028,-.028,.028,.028):B.append(np.stack([(sup+(0 if len(B) in(0,3) else .008))*np.cos(an),-.02+(sup+(0 if len(B) in(0,3) else .008))*np.sin(an),np.full(na,wz+dz)],-1))
        V=np.concatenate(B);W_=np.zeros((len(V),len(h.names)));W_[:,h.ix['spine05']]=1;s.add('belt',V,grid(na,4),W_,lea,uv=np.stack([np.tile(np.linspace(0,4,na),4),np.repeat([0,.1,.3,.4],na)],-1))
        hd=h.W[:,h.ix['head']];face=(y<-.10)&(z<hz+.13)
        if kind=='sam':
            cap=(hd>.35)&~((y<h.h[h.ix['head']][1]-.055+.45*(z-hz-.09).clip(-.1,.05))&(z<hz+.155))&(z>hz-.035)&~((np.abs(x)>.066)&(y<-.02)&(z<hz+.09))
            ids,f=sel(h,cap);th=.014 if hair!='grow' else .017;s.add('cap',v[ids]+h.n[ids]*(th+.010*nz(x[ids]*6,z[ids]*6,3,1))[:,None],f,h.W[ids],hm,uv=np.stack([np.arctan2(x[ids],y[ids])*2.2,z[ids]*1.5],-1))
            beard=((hd>.2)|(h.W[:,h.ix['neck03']]>.3))&(z<hz+.028)&(z>hz-.055)&(y<h.h[h.ix['head']][1]-.02)
            ids,f=sel(h,beard);s.add('beard',v[ids]+h.n[ids]*(.012+.012*np.clip((hz+.01-z[ids])*20,0,1))[:,None],f,h.W[ids],hm,uv=np.stack([x[ids]*9,z[ids]*3],-1))
            g=np.random.default_rng(4)
            if hair in('grow','short'):
                sl=1. if hair=='grow' else .5;P=[];c=np.nonzero(cap)[0]
                for q in g.choice(c,900 if hair=='grow' else 500):
                    p=v[q]+h.n[q]*.01;d=h.n[q]*.28+np.array([0,.2,-1.])*g.uniform(.6,1.1)+g.normal(size=3)*.35;l=g.uniform(.025,.06)*sl;a=tube(smoothpath([p,p+h.n[q]*l*.35+d*l*.35,p+h.n[q]*l*.25+d*l],5),np.linspace(1,.15,5)*.006,4);P.append(a[:3])
                V,F,U=join(P);W_=np.zeros((len(V),len(h.names)));W_[:,h.ix['head']]=1;s.add('locks',V,F,W_,hm,uv=U*[1,8])
            # sandals straps + bracers
            for sd,sg in(('L',1),('R',-1)):
                for bn,a0,a1,rr in(('lowerarm02.'+sd,.35,.85,.006),):
                    i=h.ix[bn];j=h.ix['wrist.'+sd];mk=(h.W[:,i]>.55);ids,f=sel(h,mk);s.add('brac'+sd,v[ids]+h.n[ids]*rr,f,h.W[ids],lea,uv=np.stack([y[ids]*8,z[ids]*8],-1))
        else:
            # veil: scalp shell + falling cloth
            nr,na=30,61;an=np.linspace(-.42*np.pi,1.42*np.pi,na);H0=h.h[h.ix['head']];V=np.zeros((nr,na,3));W_=np.zeros((nr*na,len(h.names)))
            for i in range(nr):
                k=i/(nr-1)
                if k<.3:
                    q=k/.3;r=.112*math.sin(q*math.pi/2+.05);zz=hz+.075+.125*math.cos(q*math.pi/2);cy=H0[1]-.012;rx,ry=r*.9,r*1.12
                else:
                    q=(k-.3)/.7;r=.112+.085*ss(0,.45,q)+.05*q;zz=hz+.075-.62*q;cy=H0[1]-.012+.03*q;rx,ry=r*(.92+.35*ss(.1,.5,q)),r*1.05
                fo=(np.sin(an*9+k*3)*.5+np.sin(an*15+1)*.4)*.014*ss(.3,.9,k);V[i]=np.stack([(rx+fo)*np.cos(an),cy+(ry+fo)*np.sin(an),np.full(na,zz)-.02*np.abs(np.cos(an))*k],-1)
                w=ss(.35,.75,k);a=i*na;W_[a:a+na,h.ix['head']]=1-w;W_[a:a+na,h.ix['spine01']]=w
            ve=e.mat('veil'+t,T(e,'veil','Fabric030',(.95,.80,.62),1.2,.7,size=400),bump=.001,wrap=.45,rim=rim);s.add('veil',V.reshape(-1,3),grid(na,nr),W_,ve,uv=np.stack([np.tile(np.linspace(0,4,na),nr),np.repeat(np.linspace(0,4,nr),na)],-1))
        s.br=[]
        if kind=='sam' and hair=='braids':
            H0=h.h[h.ix['head']]
            for k in range(nbraids):
                a=math.radians(-15+ (210)*k/(6) ) # around the back from one ear to the other
                s.br.append(dict(root=np.array([math.cos(a)*.088,H0[1]+.0+math.sin(a)*.098,hz+.085+.02*math.sin(a)]),a=a,k=k,o=None))
    def add(s,n,v,f,W,mat,uv=None):
        s.parts.append(dict(n=n,v=np.asarray(v,float),W=W,o=s.e.obj(s.kind+n,v,f,uv if uv is not None else np.stack([v[:,0]*2+v[:,1],v[:,2]*2],-1),mat,s.layer,shadow=s.shadow)))
    def show(s,n,on):
        for p in s.parts:
            if p['n']==n:p['o'].hide_render=not on
    def pose(s,pose,rot=None,loc=(0,0,0),paths=None,sway=0.,blen=.62,push=True,floor=None,lay=(0,-1,0)):
        h=s.h;loc=np.asarray(loc,float);G=h.G(pose,rot);s.Gm=G;sc=s.sc
        for p in s.parts:
            V=h.skin(p['v'],p['W'],G)*sc+loc;s.e.co(p['o'],V)
            if p['n']=='body':s.body=V
        if s.br:
            hi=h.ix['head'];R,t=G[0][hi],G[1][hi];tree=cKDTree(s.body/sc-loc/sc);bm,tm=[],[]
            nb_=h.skin(h.v+h.n*.01,h.W,G)-h.skin(h.v,h.W,G);nb_/=np.linalg.norm(nb_,axis=1)[:,None]+1e-9
            for b in s.br:
                if paths is not None and b['k'] in paths:P=np.asarray(paths[b['k']],float)
                else:
                    r0=R@b['root']+t;out=R@np.array([math.cos(b['a']),math.sin(b['a']),0.]);n=16;P=[r0];d=out*.55+np.array([0,0,-.35]);st=blen/n
                    for q in range(n):
                        d=d*.62+np.array([out[0]*.05,out[1]*.05,-1.])*.38;p=P[-1]+d/np.linalg.norm(d)*st;p=p+np.array([.35,.8,0])*sway*math.sin(q*.3+b['k'])*.02*q/n
                        for _ in range(3):
                            dd,ii=tree.query(p);bp=s.body[ii]/sc-loc/sc;nn=nb_[ii];g=np.dot(p-bp,nn)
                            if g<.030 and dd<.14:p=p+nn*(.030-g)
                        if floor is not None:
                            fz=(floor-loc[2])/sc+.018
                            if p[2]<fz+.004:p[2]=fz;d=np.array([lay[0]+(b['k']-3)*.16+.5*math.sin(q*.5+b['k']*2),lay[1]+.3*math.cos(q*.45+b['k']),-.05])
                        P.append(p)
                    P=np.array(P)
                    if len(s.br)>1:
                        w=np.linspace(0,1,len(P))[:,None];P=P+np.array([(b['k']-3)*(.055 if floor is not None else .012),(-.02*abs(b['k']-3) if floor is not None else 0),0])*w**.6
                (v,f,u),(tv,tf,tu)=braid(P,.0165,seg=84,sides=7,seed=b['k']);bm.append((v,f,u));tm.append((tv,tf,tu))
            v,f,u=join(bm);tv,tf,tu=join(tm);v=v*sc+loc;tv=tv*sc+loc
            if not hasattr(s,'bo'):
                rim=1.;s.bo=s.e.obj('braids',v,f,u,hairmat(s.e,'hairsam'),s.layer,shadow=s.shadow);s.bt=s.e.obj('ties',tv,tf,tu,s.e.ids['beltsam'][0] if 'beltsam' in s.e.ids else hairmat(s.e),s.layer,shadow=s.shadow)
            else:s.e.co(s.bo,v);s.e.co(s.bt,tv)
    def bone(s,n,off=(0,0,0),loc=(0,0,0)):
        i=s.h.ix[n];return (s.Gm[0][i]@(s.h.h[i]+np.asarray(off))+s.Gm[1][i])*s.sc+np.asarray(loc,float)
