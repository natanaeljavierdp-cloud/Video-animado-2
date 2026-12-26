"""Terrenos, plantas y construcciones de los ocho pueblos (texturas fotograficas CC0)"""
from geo import *
import cv2, glob, hashlib, inspect
TX='/tmp/w/tex/'; GEN='/tmp/w/gen/'; os_=__import__('os'); os_.makedirs(GEN,exist_ok=True); rs=np.random.RandomState; cv2.setNumThreads(1)
_t={}
def foto(n,sz=1024):
    if (n,sz) not in _t:
        f=[g for g in sorted(glob.glob(TX+n+'/*Color*')) if '2K' in g or '1K' in g]; im=cv2.imread(f[-1])[...,::-1]; _t[n,sz]=cv2.resize(im,(sz,sz),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    return _t[n,sz]
def guarda(n,im,rough=.8,a=None):
    im=(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)
    if a is not None: im=np.dstack([im,(np.clip(a,0,1)*255).astype(np.uint8)])
    cv2.imwrite(GEN+n+'.png',im,[cv2.IMWRITE_PNG_COMPRESSION,2]); defmat(n,None,GEN+n+'.png',rough); return n
def foto_mat(n,src,tinte=None,sat=1.,gain=1.,rough=.85):
    im=foto(src).copy(); g=im.mean(2,keepdims=True); im=(g+(im-g)*sat)*gain
    if tinte: im=im/np.median(im.reshape(-1,3),0)*hexc(tinte)
    return guarda(n,im,rough)
def suave(X,Y,sc,seed=0):
    """ruido de laderas: formas grandes y suaves con algo de detalle"""
    global _ns
    try: _ns
    except NameError:
        r=rs(11); n=1024; f=np.fft.rfft2(r.normal(size=(n,n))); k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.rfftfreq(n)[None]*n); k[0,0]=1; a=np.where(k<5,(k/5)**2,(5/k)**2.25); a[0,0]=0; x=np.fft.irfft2(f*a,(n,n)); _ns=np.clip((x-x.mean())/x.std()*.21+.5,.001,.999).astype(np.float32)
    u=((np.asarray(X)/sc*220+seed*137.3)%1024).astype(np.float32); v=((np.asarray(Y)/sc*220+seed*71.9)%1024).astype(np.float32); s_=u.shape
    if u.ndim==1:
        q=int(np.ceil(np.sqrt(u.size))); p=q*q-u.size; U=np.r_[u,np.zeros(p,np.float32)].reshape(q,q); V=np.r_[v,np.zeros(p,np.float32)].reshape(q,q); return cv2.remap(_ns,U,V,1,borderMode=3).ravel()[:u.size]
    return cv2.remap(_ns,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).reshape(s_)
def ruido(X,Y,sc,seed=0,o=5):
    """fbm con senos deformados -> 0..1 aprox"""
    global _nz
    try: _nz
    except NameError:
        r=rs(7); n=1024; f=np.fft.rfft2(r.normal(size=(n,n))); k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.rfftfreq(n)[None]*n); k[0,0]=1; a=np.where(k<5,(k/5)**2,(5/k)**1.55); a[0,0]=0; x=np.fft.irfft2(f*a,(n,n)); _nz=np.clip((x-x.mean())/x.std()*.21+.5,.001,.999).astype(np.float32)
    u=((np.asarray(X)/sc*220+seed*137.3)%1024).astype(np.float32); v=((np.asarray(Y)/sc*220+seed*71.9)%1024).astype(np.float32); s_=u.shape
    if u.ndim==1: u=u[:,None];v=v[:,None]
    if u.shape[0]>32000: 
        q=int(np.ceil(np.sqrt(u.size))); p=q*q-u.size; U=np.r_[u.ravel(),np.zeros(p,np.float32)].reshape(q,q); V=np.r_[v.ravel(),np.zeros(p,np.float32)].reshape(q,q); return cv2.remap(_nz,U,V,1,borderMode=3).ravel()[:u.size].reshape(s_)
    return cv2.remap(_nz,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).reshape(s_)
# ---------------- terreno
class Lienzo:
    """muestra fotos en coordenadas de mundo, rompiendo la repeticion"""
    def __init__(s,X,Y,px): s.X,s.Y,s.px=X,Y,px; s.v=(.5+ruido(X,Y,23,3)*0)
    def __call__(s,n,m,sat=1.,gain=1.,tinte=None,k=1.):
        im=foto(n); 
        if s.px*1024/m>1.5: q=max(8,int(m/s.px)); im=cv2.resize(cv2.resize(im,(q,q),interpolation=cv2.INTER_AREA),(1024,1024))
        def T_(a,sc,o): c,q=cos(a),sin(a); return cv2.remap(im,(((s.X*c-s.Y*q)/(m*sc)*1024+o)%1024).astype(np.float32),(((s.X*q+s.Y*c)/(m*sc)*1024+o*1.7)%1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        w=sm(ruido(s.X,s.Y,m*9,1),.40,.60)[...,None]; r=T_(.3,1,0)*(1-w)+T_(2.1,1.23,333)*w; md=np.median(im.reshape(-1,3),0); g=r.mean(2,keepdims=True); r=(g+(r-g)*sat)*gain
        if tinte: r=r/md*hexc(tinte)
        return r*(.80+.40*ruido(s.X,s.Y,m*30,5)[...,None])
def mez(a,b,w): return a*(1-w[...,None])+b*w[...,None]
MONV='m3'
def _pinta(tn,L,r,cen,h,paint,i):
    """pinta por franjas en 4 hilos"""
    from multiprocessing.pool import ThreadPool
    t=((np.arange(r)+.5)/r*2-1).astype(np.float32); px=2*L/r; ruido(np.zeros((2,2)),np.zeros((2,2)),1); suave(np.zeros((2,2)),np.zeros((2,2)),1); B=256; out=np.zeros((r,r,3),np.uint8)
    def g(a):
        q=np.arange(a-1,a+B+1); ty=((q+.5)/r*2-1).astype(np.float32); X,Y=np.meshgrid(t*L+cen[0],-ty*L+cen[1],indexing='xy'); X=X.astype(np.float32); Y=Y.astype(np.float32); H=h(X,Y).astype(np.float32); gy,gx=np.gradient(H,px); sl=np.hypot(gx,gy); c=np.s_[1:-1]; X,Y,H,sl=X[c],Y[c],H[c],sl[c]; out[a:a+B]=(np.clip(paint(X,Y,H,sl,Lienzo(X,Y,px),i),0,1)*255)[...,::-1]
    with ThreadPool(4) as p: p.map(g,range(0,r,B),1)
    cv2.imwrite(GEN+tn+'.png',out,[cv2.IMWRITE_PNG_COMPRESSION,1]); defmat(tn,None,GEN+tn+'.png',.9)
def terreno(n,h,paint,near=22,mid=130,far=1500,res=(4096,4096,3072),g=(230,260,300),cen=(0,0)):
    o=[]; prev=None
    for i,(L,r,k) in enumerate(((near,res[0],g[0]),(mid,res[1],g[1]),(far,res[2],g[2]))):
        # malla
        u=np.linspace(-1,1,k); u=u if i<2 else np.sign(u)*np.abs(u)**1.7*1.0; X,Y=np.meshgrid(u*L+cen[0],u*L+cen[1],indexing='xy'); H=h(X,Y); 
        if prev: m=np.maximum(np.abs(X-cen[0]),np.abs(Y-cen[1])); H=H-.06*(i)*(m<prev)*1.
        idx=np.arange(k*k).reshape(k,k); f=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
        if prev: q=np.maximum(np.abs(X-cen[0]),np.abs(Y-cen[1])).ravel(); f=f[~(q[f]<prev*.985).all(1)]
        # textura
        ky=hashlib.md5((inspect.getsource(paint)+inspect.getsource(h)+str((L,r,cen))+inspect.getsource(Lienzo)+MONV).encode()).hexdigest()[:10]; tn=f'{n}_{i}_{ky}'
        if os_.path.exists(GEN+tn+'.png'): defmat(tn,None,GEN+tn+'.png',.9)
        else: _pinta(tn,L,r,cen,h,paint,i)
        uv=np.stack([(X-cen[0])/L*.5+.5,(Y-cen[1])/L*.5+.5],-1).reshape(-1,2)
        o.append(mkobj(f'{n}_t{i}',np.stack([X,Y,H],-1).reshape(-1,3),f,uv,np.zeros(len(f),int),np.ones(len(f),bool),[tn])); prev=L
    return o
# ---------------- hojas -> ramas (estampado de hojas reales)
def hojas(n):
    c=[g for g in glob.glob(f'{TX}{n}/*Color*')][0]; a=[g for g in glob.glob(f'{TX}{n}/*Opacity*')][0]; c=cv2.imread(c)[...,::-1].astype(np.float32)/255; a=cv2.imread(a,0).astype(np.float32)/255; nl,lb,st,_=cv2.connectedComponentsWithStats((a>.4).astype(np.uint8)); o=[]
    for i in range(1,nl):
        x,y,w,h,ar=st[i]
        if ar<c.shape[0]**2*.0015: continue
        m=(lb[y:y+h,x:x+w]==i); m=cv2.dilate(m.astype(np.uint8),np.ones((5,5)))>0; o.append((c[y:y+h,x:x+w],a[y:y+h,x:x+w]*m))
    return o
def orienta(l,ang):
    """gira hoja para que el tallo quede abajo (v=0 abajo)"""
    if ang==0: return l
    k={90:cv2.ROTATE_90_CLOCKWISE,-90:cv2.ROTATE_90_COUNTERCLOCKWISE,180:cv2.ROTATE_180}[ang]; return cv2.rotate(l[0],k),cv2.rotate(l[1],k)
class Sello:
    def __init__(s,w,h): s.c=np.zeros((h,w,3),np.float32); s.a=np.zeros((h,w),np.float32)
    def pega(s,l,p,ang,L,wk=1.,sh=1.,tint=(1,1,1)):
        """p base en pix; ang: 0=arriba, sentido horario"""
        c,a=l; h,w=a.shape; k=L/h; q=radians(ang); 
        r=max(.35/k,0); 
        if r>1.2: c=cv2.GaussianBlur(c,(0,0),r*.5); a=cv2.GaussianBlur(a,(0,0),r*.5)
        M=np.array([[cos(q)*k*wk,-sin(q)*k],[sin(q)*k*wk,cos(q)*k]]); t=np.asarray(p,float)-M@np.array([w/2,h]); A=np.c_[M,t]
        e=(M@np.array([[0,w,w,0],[0,0,h,h]])).T+t; x0,y0=np.maximum(np.floor(e.min(0)).astype(int)-1,0); x1,y1=np.minimum(np.ceil(e.max(0)).astype(int)+1,[s.a.shape[1],s.a.shape[0]])
        if x1-x0<2 or y1-y0<2: return
        A=A.copy(); A[:,2]-=[x0,y0]; cc=cv2.warpAffine(c,A,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); aa=cv2.warpAffine(a,A,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR)[...,None]; b=s.c[y0:y1,x0:x1]; b[:]=b*(1-aa)+cc*sh*np.asarray(tint,np.float32)*aa; q=s.a[y0:y1,x0:x1]; q[:]=np.maximum(q,aa[...,0])
    def fin(s,n,rough=.6,gain=1.):
        a=s.a; m=a[...,None]; bl=cv2.GaussianBlur(s.c*m,(0,0),9)/(cv2.GaussianBlur(a,(0,0),9)[...,None]+1e-3); c=np.where(m>.2,s.c,bl); return guarda(n,c*gain,rough,np.clip((a-.25)*2.2,0,1))
def hacer_hojas():
    if os_.path.exists(GEN+'hojas_ok'):
        for n in HOJ: defmat(n,None,GEN+n+'.png',.6)
        return
    r=rs(5); L9=hojas('LeafSet009'); L20=hojas('LeafSet020'); F8=[orienta(l,-90) for l in hojas('Foliage008')]; F1=hojas('Foliage001'); F5=[orienta(l,-90) for l in hojas('Foliage005')]; F6=[l for l in hojas('Foliage006') if l[1].shape[0]>l[1].shape[1]*3]; L19=[orienta(l,-90) for l in hojas('LeafSet019')]; F2=hojas('Foliage002')
    # ramas de arbol de hoja ancha, tres tonos
    for n,tint,ls,N in (('rama_a',(.62,.92,.42),L9,230),('rama_b',(.42,.72,.36),L9,230),('rama_c',(.78,.98,.42),L20,260),('rama_d',(.55,.74,.55),L9,230)):
        s=Sello(1024,1024)
        for i in range(N):
            k=i/N; a=r.rand()*360; d=(1-k)**.6*440*(.55+.45*r.rand()); q=radians(a); p=(512+sin(q)*d*.92,512-cos(q)*d*.92); s.pega(ls[r.randint(len(ls))],p,a+r.uniform(-50,50),r.uniform(95,150)*(1.25 if ls is L20 else 1),1.,(.38+.72*k)*r.uniform(.85,1.15),np.array(tint)*r.uniform(.9,1.1,3))
        s.fin(n)
    # fronda de palma: 512x2048, tallo en el centro
    for n,tint in (('fronda',(.82,1.0,.62)),('fronda_s',(1.55,1.25,.75))):
        s=Sello(640,2048); N=62
        for i in range(N):
            k=i/(N-1); y=2030-k*1990; l=300*np.interp(k,[0,.12,.5,.85,1],[.45,.85,1,.62,.30]); sh=r.uniform(.72,1.12)
            for sg in (-1,1): s.pega(F8[r.randint(len(F8))],(320+sg*3,y),sg*np.interp(k,[0,1],[72,28])+r.uniform(-5,5),l*r.uniform(.92,1.05),1.25,sh,np.array(tint)*r.uniform(.92,1.08,3))
        cv2.line(s.c,(320,2046),(320,60),(.55,.58,.26) if n=='fronda' else (.6,.45,.25),9,cv2.LINE_AA); cv2.line(s.a,(320,2046),(320,60),1.,9,cv2.LINE_AA); s.fin(n)
    # araucaria: rama con puntas
    s=Sello(512,1024); 
    for i in range(46): k=i/45; s.pega(L19[1+r.randint(2)] if len(L19)>2 else L19[0],(256,1010-k*800),r.choice([-1,1])*r.uniform(18,62),r.uniform(190,260)*(1-.35*k),1.,r.uniform(.5,1.05),(.55,.72,.62))
    s.fin('arau')
    # yuca: hojas palmeadas
    s=Sello(1024,1024)
    for i in range(26):
        k=i/26; a0=r.rand()*360; q=radians(r.rand()*360); d=(1-k)**.6*330; c=(512+sin(q)*d,512-cos(q)*d); sh=.45+.65*k; cv2.line(s.c,(512,1000),(int(c[0]),int(c[1])),(.35,.16,.10),5,cv2.LINE_AA); cv2.line(s.a,(512,1000),(int(c[0]),int(c[1])),1.,5,cv2.LINE_AA)
        for j in range(7): s.pega(F6[j%len(F6)] if 0 else L20[j%len(L20)],c,a0+(j-3)*38,r.uniform(130,165),.62,sh*r.uniform(.85,1.1),(.52,.80,.42))
    s.fin('yuca')
    # hojas anchas colgantes: maiz, platanillo, pasto
    s=Sello(1024,1024)
    for i in range(64): a=r.uniform(-58,58); s.pega((F1+F6)[r.randint(len(F1+F6))],(512+r.uniform(-170,170),1015),a,r.uniform(430,930)*(1-abs(a)/140),2.0,r.uniform(.6,1.15),(.95,1.15,.62))
    s.fin('pasto')
    s=Sello(1024,1024)
    for i in range(90): a=r.uniform(-46,46); s.pega(F1[r.randint(len(F1))],(512+r.uniform(-150,150),1015),a,r.uniform(430,960)*(1-abs(a)/150),1.5,r.uniform(.7,1.2),(2.9,2.0,1.35))
    for i in range(10): s.pega(F2[r.randint(len(F2))],(512+r.uniform(-120,120),1015),r.uniform(-20,20),r.uniform(800,1000),1.,1.2)
    s.fin('ichu')
    s=Sello(256,1024); s.pega(F6[0],(128,1020),0,1000,1,1.,(.9,1.05,.7)); 
    ls=sorted(F6,key=lambda l:-l[1].size)[0]; s=Sello(256,1024); cc=cv2.resize(ls[0],(256,1024)); aa=cv2.resize(ls[1],(256,1024)); s.c[:]=cc*np.array([.95,1.05,.6]); s.a[:]=aa; s.fin('hoja')
    s=Sello(512,1024) # helecho
    for i in range(40):
        k=i/39; y=1010-k*980
        for sg in (-1,1): s.pega(L20[r.randint(len(L20))],(256,y),sg*np.interp(k,[0,1],[78,30]),235*np.interp(k,[0,.2,1],[.7,1,.25]),.75,r.uniform(.7,1.05),(.50,.82,.40))
    s.fin('helecho'); open(GEN+'hojas_ok','w').close()
HOJ=['rama_a','rama_b','rama_c','rama_d','fronda','fronda_s','arau','yuca','pasto','ichu','hoja','helecho']
class Veg:
    """acumula tarjetas de hojas con normales propias"""
    def __init__(s): s.V=[];s.U=[];s.N=[];s.M=[];s.mats=[]
    def card(s,P,uv,N,mat):
        """P[n,4,3], uv[4,2] o [n,4,2], N[n,4,3]"""
        P=np.asarray(P,np.float32); n=len(P); 
        if mat not in s.mats: s.mats.append(mat)
        s.V.append(P); s.U.append(np.broadcast_to(np.asarray(uv,np.float32),(n,4,2))); s.N.append(np.broadcast_to(np.asarray(N,np.float32),(n,4,3))); s.M.append(np.full(n,s.mats.index(mat)))
    def join(s,o,M=None,mats=None):
        for V,U,N,m in zip(o.V,o.U,o.N,o.M):
            if M is not None: V=V@M[:3,:3].T.astype(np.float32)+M[:3,3].astype(np.float32); R_=M[:3,:3]/np.linalg.norm(M[:3,:3],axis=0); N=N@R_.T.astype(np.float32)
            nm=o.mats[m[0]]; nm=(mats or {}).get(nm,nm)
            if nm not in s.mats: s.mats.append(nm)
            s.V.append(V);s.U.append(U);s.N.append(N);s.M.append(np.full(len(m),s.mats.index(nm)))
    def esparce(s,o,Ms,var=None):
        """copias en bloque; var: lista de cambios de material por copia"""
        by=[(np.concatenate([V for V,m in zip(o.V,o.M) if m[0]==k]),np.concatenate([V for V,m in zip(o.U,o.M) if m[0]==k]),np.concatenate([V for V,m in zip(o.N,o.M) if m[0]==k]),nm) for k,nm in enumerate(o.mats)]
        Ms=np.asarray(Ms,np.float32); g=np.zeros(len(Ms),int) if var is None else np.arange(len(Ms))%len(var)
        for j in range(1 if var is None else len(var)):
            Q=Ms[g==j]
            if not len(Q): continue
            for V,U,N,nm in by:
                VV=np.einsum('kij,ncj->knci',Q[:,:3,:3],V)+Q[:,None,None,:3,3]; sc=np.linalg.norm(Q[:,:3,0],axis=1)[:,None,None]; NN=np.einsum('kij,ncj->knci',Q[:,:3,:3]/sc,N); m2=nm if var is None else var[j].get(nm,nm); s.card(VV.reshape(-1,4,3),np.tile(U,(len(Q),1,1)),NN.reshape(-1,4,3),m2)
    def obj(s,name):
        V=np.concatenate(s.V).reshape(-1,3); U=np.concatenate(s.U).reshape(-1,2); N=np.concatenate(s.N).reshape(-1,3); M=np.concatenate(s.M); n=len(M); f=np.arange(4*n).reshape(n,4); A=V.reshape(-1,4,3); g=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); g=np.where((np.abs(g).sum(1)<1e-9)[:,None],np.cross(A[:,2]-A[:,0],A[:,3]-A[:,0]),g); fl=(g*N.reshape(-1,4,3).mean(1)).sum(1)<0; f[fl]=f[fl][:,::-1]; o=mkobj(name,V,f,U,M,np.ones(n,bool),s.mats); o.data.normals_split_custom_set_from_vertices(nz(N).astype(np.float32)); return o
    def mb(s,mb):
        """agrega un MB solido (tronco) convertido a cuadros"""
        V,F,UV,Mi,Sm=mb.arrays(); n=np.zeros_like(V); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; fn=np.cross(b-a,c-a); [np.add.at(n,F[F[:,k]>=0,k],fn[F[:,k]>=0]) for k in range(4)]; n=nz(n); G=np.where(F<0,F[:,2:3],F)
        for k,m in enumerate(mb.mats):
            q=Mi==k
            if q.any(): s.card(V[G[q]],UV[G[q]],np.where(Sm[q][:,None,None],n[G[q]],nz(fn[q])[:,None]),m)
Q4=np.array([[0,0],[1,0],[1,1],[0,1]],np.float32)
def franja(G,W_,sd,mat,vg,nup=.6,cen=None,V_=1.):
    """hoja larga en V: G[n,3] eje, W_[n] semiancho, sd[n,3] lateral, con caida de los lados"""
    n=len(G); t=np.linspace(0,1,n); up=nz(np.cross(sd,np.gradient(G,axis=0))); up*=np.sign(up[:,2:3]+1e-6)
    for sg in (-1,1):
        e=G+sd*sg*W_[:,None]-up*W_[:,None]*.35*V_; P=np.stack([G[:-1],e[:-1],e[1:],G[1:]],1); u=np.stack([np.c_[np.full(n-1,.5),t[:-1]],np.c_[np.full(n-1,.5+.5*sg),t[:-1]],np.c_[np.full(n-1,.5+.5*sg),t[1:]],np.c_[np.full(n-1,.5),t[1:]]],1); N=nz(up*nup+sd*sg*.35+[0,0,.35]); vg.card(P,u,np.stack([N[:-1],N[:-1],N[1:],N[1:]],1),mat)
def tronco(P,r,mat='corteza',n=9,uvs=(1,4)): m=MB(); m.tube(P,r,mat,n,uvs=uvs); m.uv=[u[:,::-1] for u in m.uv]; return m
def palma(seed=0,H=7.,nf=17,Lf=2.9,coco=True,lod=0):
    r=rs(seed); v=Veg(); k=np.linspace(0,1,10 if lod==0 else 4); dx,dy=r.uniform(-1,1,2)*.16*H; P=np.c_[dx*k**1.8,dy*k**1.8,H*k-.1]; v.mb(tronco(P,np.interp(k,[0,.06,.2,1],[.24,.17,.13,.10]),'corteza_palma',8 if lod==0 else 5,uvs=(2,H))); top=P[-1]; ns=9 if lod==0 else 4
    for i in range(nf):
        a=i*2.399+r.uniform(-.2,.2); e=np.interp(i/nf,[0,1],[1.25,-.45])+r.uniform(-.1,.1); L=Lf*r.uniform(.85,1.1); q=np.linspace(0,1,ns); el=e-1.55*q**1.35*(.7+.5*r.rand()); st=np.c_[np.cos(el)*cos(a),np.cos(el)*sin(a),np.sin(el)]; G=top+np.cumsum(np.r_[[[0,0,0]],(st[:-1]+st[1:])/2*L/(ns-1)],0); sd=np.tile([-sin(a),cos(a),0.],(ns,1)); up=np.stack([-np.sin(el)*cos(a),-np.sin(el)*sin(a),np.cos(el)],-1); [franja(G,np.full(ns,Lf*.18),nz(sd*.80+up*.60*q_),'fronda_s' if i>nf-3 else 'fronda',v) for q_ in ((-1,1) if lod==0 else (0,))]
    if coco and lod==0:
        m=MB()
        for i in range(6): a=i*1.1; m.sph((.11,.11,.14),'#5a6a26' if i%2 else '#7a5a2a',T(*(top+[cos(a)*.17,sin(a)*.17,-.18])),6)
        v.mb(m)
    return v
def copa(v,c,R_,n,mats,r,sz=1.5,fl=.75):
    n,sz=(int(n*5.5),sz*.38) if sz<=3 else (int(n*4.6),sz*.44)
    """nube de ramas: normales esfericas -> luz con volumen"""
    d=nz(r.normal(size=(n,3))); d[:,2]=np.abs(d[:,2])*.95-.18; d=nz(d); q=c+d*np.asarray(R_)*r.uniform(.55,1.,(n,1)); N=nz(d*[1,1,1.15]+[0,0,.25]); a=r.uniform(0,2*pi,n); t=nz(np.cross(N+r.normal(size=(n,3))*.75,[0,0,1.])); b=nz(np.cross(t,N+r.normal(size=(n,3))*.45)); ca,sa=np.cos(a)[:,None],np.sin(a)[:,None]; t,b=t*ca+b*sa,b*ca-t*sa; h=sz*.5*r.uniform(.75,1.25,(n,1)); P=np.stack([q-t*h-b*h,q+t*h-b*h,q+t*h+b*h,q-t*h+b*h],1); NN=np.repeat(N[:,None],4,1); g=r.randint(len(mats),size=n)
    for k,m in enumerate(mats):
        if (g==k).any(): v.card(P[g==k],Q4,NN[g==k],m)
def arbol(seed=0,H=14,cr=5.,mats=('rama_a','rama_b'),n=260,base=.5,tr=.35,lod=0,sz=2.2,contra=False,bl=7):
    r=rs(seed); v=Veg(); k=np.linspace(0,1,8 if lod==0 else 3); P=np.c_[np.sin(k*2+seed)*.3,np.cos(k*1.7+seed)*.3-.3,k*H*.8-.3]; v.mb(tronco(P,tr*np.interp(k,[0,.08,1],[1.7,1.,.45]),'corteza',9 if lod==0 else 5,(3,H*.5)))
    if contra:
        m=MB()
        for i in range(6): a=i*pi/3+.3; q=np.linspace(0,1,8); A=np.c_[cos(a)*(tr*.5+q*tr*3.8),sin(a)*(tr*.5+q*tr*3.8),(1-q)**2.2*H*.20]; B=A*[1,1,0]-[0,0,.3]; o=np.array([-sin(a),cos(a),0])*.09; [m.grid(np.stack([A+o*s_,B+o*s_*2.2],1),'corteza',flip=s_>0,uvs=(2,3)) for s_ in (-1,1)]
        v.mb(m)
    bs=[]
    for i in range(bl):
        a=i*2.4+r.rand(); h=np.interp(i/bl,[0,1],[base,.92])*H; R_=cr*(.75-.35*abs(i/bl-.35)); c=np.array([cos(a)*R_*.8,sin(a)*R_*.8,h]); bs.append(c)
        if lod==0: j=P[-1]*[1,1,0]*.6+[0,0,h*.72]; q=np.linspace(0,1,5)[:,None]; v.mb(tronco(j*(1-q)+c*q+[0,0,.5]*np.sin(q*pi),np.linspace(tr*.45,tr*.12,5),'corteza',6,(1,3)))
    bs.append(np.array([0,0,H*.92]))
    for c in bs: copa(v,c,(cr*.50,cr*.50,cr*.34),max(n//len(bs),4),mats,r,sz)
    return v
def araucaria(seed=0,H=22,lod=0):
    r=rs(seed); v=Veg(); k=np.linspace(0,1,6); v.mb(tronco(np.c_[0*k,0*k,k*H-.3],np.interp(k,[0,.05,1],[.62,.48,.16]),'corteza_ar',10 if lod==0 else 5,(3,H*.4))); lv=9 if lod==0 else 6
    for j in range(lv):
        q=j/(lv-1); z=H*(.52+.47*q); R_=np.interp(q,[0,.25,.75,1],[3.9,4.6,3.4,1.1]); m=13 if lod==0 else 8
        for i in range(m):
            a=i/m*2*pi+j*.37+r.uniform(-.12,.12); L=R_*r.uniform(.85,1.12); s_=np.linspace(0,1,5 if lod==0 else 3); G=np.c_[cos(a)*s_*L,sin(a)*s_*L,z+(-.12*np.sin(s_*pi)+.42*s_**2.2-.1)*L*.6+r.uniform(-.15,.15)]; sd=np.tile([-sin(a),cos(a),0.],(len(s_),1)); franja(G,np.full(len(s_),.62 if lod==0 else .9),sd,'arau',v,.9,V_=.5); sd2=np.tile([0,0,1.],(len(s_),1)); franja(G,np.full(len(s_),.34),sd2*.8+sd*.3,'arau',v,.9,V_=0)
    return v
def mata(seed,mat,n=7,H=1.,W_=1.,ab=.35,nup=.8):
    """penacho de tarjetas cruzadas"""
    r=rs(seed); v=Veg(); 
    for i in range(n):
        a=i/n*pi+r.uniform(-.2,.2); t=np.array([cos(a),sin(a),0]); o=np.array([-sin(a),cos(a),0])*r.uniform(-.12,.12)*W_; h=H*r.uniform(.75,1.1); w=W_*.5*r.uniform(.85,1.1); ti=np.array([-sin(a),cos(a),0])*r.uniform(-ab,ab)*h; P=np.array([[o-t*w-[0,0,.03],o+t*w-[0,0,.03],o+t*w+ti+[0,0,h],o-t*w+ti+[0,0,h]]]); v.card(P,Q4,nz([ti[0]*.5,ti[1]*.5,nup]),mat)
    return v
def roseta(seed,mat,n=14,L=1.,w=.10,e0=1.3,e1=.2,dr=.9,ns=6,V_=1.):
    """hojas largas que salen del centro (maguey, helecho, platanillo, frailejon)"""
    r=rs(seed); v=Veg()
    for i in range(n):
        a=i*2.399+r.uniform(-.15,.15); e=np.interp(i/n,[0,1],[e0,e1]); q=np.linspace(0,1,ns); el=e-dr*q**1.5*r.uniform(.8,1.2); st=np.c_[np.cos(el)*cos(a),np.cos(el)*sin(a),np.sin(el)]; l=L*r.uniform(.8,1.1); G=np.cumsum(np.r_[[[0,0,0]],(st[:-1]+st[1:])/2*l/(ns-1)],0); franja(G,np.full(ns,w),np.tile([-sin(a),cos(a),0.],(ns,1)),mat,v,.8,V_=V_)
    return v
def maiz(seed,H=2.3):
    r=rs(seed); v=Veg(); m=MB(); m.tube([(0,0,-.05),(.02,0,H*.5),(0,.02,H)],[.018,.015,.006],'#7a8f3a',5); v.mb(m)
    for i in range(10):
        z=H*(.12+.8*i/10); a=i*pi+r.uniform(-.5,.5)+seed; q=np.linspace(0,1,6); el=1.05-2.1*q**1.2; st=np.c_[np.cos(el)*cos(a),np.cos(el)*sin(a),np.sin(el)]; L=r.uniform(.7,.95); G=[0,0,z]+np.cumsum(np.r_[[[0,0,0]],(st[:-1]+st[1:])/2*L/5],0); franja(G,np.full(6,.062),np.tile([-sin(a),cos(a),0.],(6,1)),'hoja',v,.8)
    c=[0,0,H]; 
    for i in range(6): a=i*1.05; m=MB(); m.tube([c,np.array(c)+[cos(a)*.10,sin(a)*.10,.20],np.array(c)+[cos(a)*.20,sin(a)*.20,.24]],[.006,.008,.003],'#c8a860',4); v.mb(m)
    m=MB(); a=seed*2.; m.tube([(cos(a)*.03,sin(a)*.03,H*.48),(cos(a)*.09,sin(a)*.09,H*.60)],[.028,.014],'#b8b060',7); v.mb(m); return v
def dispersa(pts,h,seed=0,s0=.8,s1=1.25,tilt=0,dz=0.):
    r=rs(seed); o=[]
    pts=np.asarray(pts,float).reshape(-1,2)
    if not len(pts): return []
    z=h(pts[:,0],pts[:,1])
    for (x,y),zz in zip(pts,z): 
        s_=r.uniform(s0,s1); m=T(x,y,zz+dz)@R('z',r.uniform(0,360))@S(s_,s_,s_*r.uniform(.9,1.12)); o.append(m@R('x',r.uniform(-tilt,tilt)) if tilt else m)
    return o
def puntos(n,x0,x1,y0,y1,ok,seed=0,dmin=0.,tries=30):
    """muestreo con condicion y separacion minima"""
    r=rs(seed); P=np.c_[r.uniform(x0,x1,n*tries),r.uniform(y0,y1,n*tries)]; k=ok(P[:,0],P[:,1]); P=P[np.asarray(k,bool)]
    if dmin<=0: return P[:n]
    g={}; o=[]
    for p in P:
        c=tuple((p//dmin).astype(int)); 
        if any((p-q)@(p-q)<dmin*dmin for i in (-1,0,1) for j in (-1,0,1) for q in g.get((c[0]+i,c[1]+j),())): continue
        g.setdefault(c,[]).append(p); o.append(p)
        if len(o)>=n: break
    return np.array(o).reshape(-1,2)
# ---------------- materiales de obra
def mats():
    hacer_hojas()
    foto_mat('corteza','Bark012',gain=1.05); foto_mat('corteza_palma','Bark014','#8f8270'); foto_mat('corteza_ar','Bark007','#6a5a4c')
    foto_mat('paja','ThatchedRoof001A','#b59a66'); foto_mat('paja_v','ThatchedRoof001A','#8d7a58'); foto_mat('paja_o','ThatchedRoof002A','#7c6a4c'); foto_mat('paja_c','ThatchedRoof002A','#c9ab6c')
    foto_mat('palo','Bark014','#7a5c3e'); foto_mat('cana','Bamboo001A','#a8895a'); foto_mat('tabla','Planks037A','#8a6440'); foto_mat('lena','Bark007','#5a4632')
    foto_mat('barro','Ground048','#a57c55'); foto_mat('adobe','Plaster001','#b08a60'); foto_mat('cal','PaintedPlaster017','#e6dcc6'); foto_mat('rojo','PaintedPlaster017','#a53424'); foto_mat('azul','PaintedPlaster017','#2c6f8c'); foto_mat('ocre','PaintedPlaster017','#cf9a3c'); foto_mat('cal2','Plaster001','#d8cdb4')
    foto_mat('piedra','Rock035','#8f897c'); foto_mat('roca','Rock030','#7c766a'); foto_mat('roca_m','Rock058','#6d7058'); foto_mat('losa','PavingStones138','#a39a88'); foto_mat('estera','Wicker007A','#c0a068'); foto_mat('mimbre','Wicker007A','#9a7444'); foto_mat('algodon','Fabric061','#e2d6bc'); foto_mat('lana','Fabric083','#d9cdb8'); foto_mat('vellon','Ground054','#dfd2bc',.5); foto_mat('vellon2','Ground054','#8a5f42',.6)
    # muro inca: piedras encajadas
    r=rs(3); n=1024; im=np.zeros((n,n,3),np.float32); g=foto('Rock035').mean(2); y=0; mort=np.ones((n,n),np.float32)
    while y<n:
        h=int(r.uniform(100,150)); h=h if n-y-h>70 else n-y; x=int(r.uniform(-120,0)); x0=x
        while x<n:
            w=int(r.uniform(110,240)); c=np.array([.56,.53,.48])*r.uniform(.78,1.15)*r.uniform(.97,1.03,3); yy,xx=np.mgrid[y:min(y+h,n),max(x,0):min(x+w,n)]
            if xx.size: d=np.minimum(np.minimum(xx-x,x+w-xx),np.minimum(yy-y,y+h-yy)).astype(np.float32); b=np.clip(d/13,0,1)**.5; q=g[(yy+int(x)*7)%n,(xx+int(y)*3)%n]; lt=1+.22*np.clip(1-(yy-y)/16.,0,1)-.25*np.clip(1-(y+h-yy)/16.,0,1); im[yy,xx]=c*(b*.86+.14)[...,None]*(.72+.6*q[...,None])*lt[...,None]
            x+=w
        y+=h
    guarda('inca_m',im)
    # friso maya / azteca
    def friso(n,fn,base): 
        yy,xx=np.mgrid[:512,:2048].astype(np.float32); im=np.ones((512,2048,3),np.float32)*hexc(base); fn(im,xx,yy); q=cv2.resize(foto('PaintedPlaster017'),(512,512)); q=np.tile(q/q.mean(),(1,4,1)); guarda(n,im*q)
    def f1(im,x,y): u=(x%256)/256; v=y/512; im[(np.hypot(u-.5,(v-.5)*1.)<.30)]=hexc('#e6dcc6'); im[(np.hypot(u-.5,(v-.5))<.19)]=hexc('#1f6a7a'); im[(np.hypot(u-.5,(v-.5))<.09)]=hexc('#a53424'); im[(v<.10)|(v>.90)]=hexc('#cf9a3c')
    friso('friso_az',f1,'#a53424')
    def f2(im,x,y): u=(x%256)/256; v=1-y/512; a=np.floor(np.abs(u-.5)*2*5)/5; im[(a<=.8-np.floor(v*6)/6*.9)&(v>.12)&(v<.9)]=hexc('#e6dcc6'); im[(v<.10)|(v>.92)]=hexc('#2c6f8c')
    friso('friso_my',f2,'#a53424')
# ---------------- techos de paja
def flecar(m,G,rg,cerr=True,filas=4,L=.42):
    """hileras de paja suelta sobre cada capa del techo. G: (n,anillos,3) de arriba abajo"""
    n=len(G); E=np.linalg.norm(np.diff(G,axis=1),axis=-1).mean(0); s=np.r_[0,np.cumsum(E)]; T_=s[-1]; per=np.linalg.norm(np.roll(G[:,-1],-1,0)-G[:,-1],axis=1).sum()
    for k in range(filas):
        z1=T_*(k+1)/filas; z0=max(z1-L,0); f=lambda q:np.stack([np.stack([np.interp(q,s,G[i,:,c]) for c in range(3)],-1) for i in range(n)]); a,b=f(z0),f(z1); d=b-a; d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-6; t=np.roll(a,-1,0)-np.roll(a,1,0); N=np.cross(t,d); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-6; N*=np.sign(N[:,2:]+1e-6); fin=k==filas-1
        e=b+N*(.035+.02*rg.rand(n)[:,None])+(d*.10-np.array([0,0,.05]) if fin else 0); m.grid(np.stack([a+N*.012,(a+e)/2+N*.022,e],1),'fleco',cu=cerr,flip=True,uvs=(max(int(per/1.0),2),1)); m.uv[-1][:,0]+=rg.rand()
def hacer_fleco(W_=1024,H_=512):
    rg=np.random.RandomState(9); im=np.zeros((H_,W_,3),np.float32)+np.array([.46,.36,.20]); a=np.zeros((H_,W_),np.float32)
    for i in range(2600):
        x=rg.uniform(-20,W_+20); l=H_*np.clip(rg.normal(.80,.13),.4,1.); dx=rg.normal(0,14); c=np.array([.62,.49,.28])*rg.uniform(.55,1.35)*np.array([1,rg.uniform(.92,1.05),rg.uniform(.75,1.1)]); p=np.array([[x+dx*(q**1.6)+rg.normal(0,.6),l*q] for q in np.linspace(0,1,7)]); q=[np.round(p*8).astype(np.int32)]; w=int(rg.choice([2,2,3]))
        for o in (0,W_,-W_): Q=[q[0]+[o*8,0]]; cv2.polylines(im,Q,False,tuple(float(v) for v in c),w,cv2.LINE_AA,3); cv2.polylines(a,Q,False,1.,w,cv2.LINE_AA,3)
    v=np.linspace(0,1,H_)[:,None]; a[:30]=np.maximum(a[:30],.9); im*=(.62+.45*np.clip(v*1.4,0,1))[...,None]; guarda('fleco',np.clip(im,0,1),.85,np.clip(a,0,1)[...]); return 'fleco'
def techo_conico(m,r,h,z,mat='paja',n=56,cap=1,capas=7,alero=.10,seed=0,punta=.0):
    """capas de paja superpuestas con flecos"""
    rg=rs(seed); a=np.linspace(0,2*pi,n+1)[:-1]
    for i in range(capas):
        t0,t1=i/capas,min((i+1.35)/capas,1.); q=np.linspace(t1,t0,4); G=[]
        for j,t in enumerate(q): rr=r*(1-t)*(1+.10*sin(pi*t))+.035*(1-j/3)*0+.05*(j==3)+.035*j/3+punta; G.append(np.stack([np.cos(a)*rr*(1+(.012*rg.normal(size=n) if j==3 else 0)),np.sin(a)*rr*(1+(.012*rg.normal(size=n) if j==3 else 0)),np.full(n,z+h*t-(.05*rg.rand(n) if j==3 else 0))],-1))
        G=np.array(G).transpose(1,0,2); m.grid(G,mat,cu=True,uvs=(max(int(2*pi*r/2.2),2),h/capas/1.1),flip=True); m.uv[-1][:,1]+=i*.37
        flecar(m,G,rg,True)
        e=G[:,-1]; m.grid(np.stack([e,e*[.93,.93,1]-[0,0,.02]],1),'paja_o',cu=True,flip=True,uvs=(int(2*pi*r),.1))
    if cap: m.lathe([(0,h+z+.38),(.05,h+z+.36),(.13,h+z+.12),(.20+.04*r,h+z-.18),(.26+.05*r,z+h-.34)],'paja_v',16); [m.tube([(cos(q)*0,0,h+z+.1),(0,0,h+z+.62)],[.03,.012],'palo',6) for q in (0,)]
    b=np.stack([np.stack([np.cos(a)*r*.97,np.sin(a)*r*.97,np.full(n,z-.01)],-1),np.stack([np.cos(a)*.05,np.sin(a)*.05,np.full(n,z+h*.93)],-1)],1); m.grid(b,'paja_o',cu=True,uvs=(8,2))
def choza(r=2.6,hw=1.9,ht=2.6,muro='cana',techo='paja',puerta=-90,capas=7,seed=0,al=.55,postes=True):
    """casa redonda; puerta mira a -Y"""
    m=MB(); pa=degrees(.52/r); a0,a1=puerta+pa,puerta+360-pa; m.lathe([(r,-.2),(r,hw+.1)],muro,44,uvs=(int(2*pi*r/1.1),hw/1.1),a0=a0,a1=a1); m.lathe([(r-.10,hw+.1),(r-.10,-.2)],'paja_o',30,a0=a0,a1=a1,uvs=(8,2)); q=radians(puerta)
    for sg in (-1,1): p=q+sg*radians(pa); m.tube([(cos(p)*(r+.02),sin(p)*(r+.02),-.2),(cos(p)*(r+.02),sin(p)*(r+.02),hw+.05)],.06,'palo',7)
    G=[(cos(q)*(r+.02)-sin(q)*k*.6,sin(q)*(r+.02)+cos(q)*k*.6,hw-.08) for k in (-1,1)]; m.tube(G,.055,'palo',7)
    if postes:
        for i in range(12): p=2*pi*i/12+q+.26; m.tube([(cos(p)*(r+.03),sin(p)*(r+.03),-.2),(cos(p)*(r+.03),sin(p)*(r+.03),hw+.1)],.05,'palo',6)
        a=np.linspace(q+radians(pa),q+2*pi-radians(pa),40); [m.tube(np.c_[np.cos(a)*(r+.04),np.sin(a)*(r+.04),0*a+z_],.022,'paja_v',5) for z_ in (hw*.33,hw*.7)]
    techo_conico(m,r+al,ht,hw-.12,techo,capas=capas,seed=seed); return m
def nave(L=9,W_=4.4,hw=1.5,hr=2.6,techo='paja',muro='cana',redondo=True,capas=6,seed=0,al=.45,puerta=True,plz=0):
    """casa larga con extremos redondeados; eje X, puerta hacia -Y"""
    m=MB(); n=96; w=W_/2; l=L/2
    def cont(s_,rr):   # contorno de estadio a distancia; s_ angulo
        a=np.linspace(0,2*pi,n+1)[:-1]; c,s1=np.cos(a),np.sin(a); e=.55 if redondo else .28
        x=np.sign(c)*np.abs(c)**e*(rr if redondo else rr)+0; y=np.sign(s1)*np.abs(s1)**e*rr; x=np.clip(np.sign(c)*np.abs(c)**.75*(l-w+rr)*1.0,-(l-w+rr),l-w+rr); y=np.sign(s1)*(np.abs(s1)**.42)*rr; k=np.abs(x)-(l-w); y=np.where(k>0,np.sign(s1)*np.sqrt(np.clip(rr**2-np.minimum(k,rr)**2,0,None)),np.sign(s1)*rr); return x,y
    # paramento
    if hw>.3:
        x,y=cont(0,w); P=np.stack([np.c_[x,y,0*x-.25],np.c_[x,y,0*x+hw+.1]],1); m.grid(P,muro,cu=True,uvs=(int(2*(L+W_)/1.1),hw/1.1))
    rg=rs(seed)
    for i in range(capas):
        t0,t1=i/capas,min((i+1.35)/capas,1.); G=[]
        for j,t in enumerate(np.linspace(t1,t0,4)):
            q=(1-t); rr=(w+al)*q*(1+.10*sin(pi*t))+.04*j/3+.05*(j==3); a=np.linspace(0,2*pi,n+1)[:-1]; lx=l-w; c,s1=np.cos(a),np.sin(a)
            # estadio parametrizado de forma uniforme para todas las capas
            u=a/(2*pi)*4; x=np.where(u<1,lx*np.cos(0*u)+rr*np.cos((u)*pi-pi/2),0*u); 
            per_=np.array([2*lx,pi*w,2*lx,pi*w]); cs=np.r_[0,np.cumsum(per_)]/per_.sum(); f=np.linspace(0,1,n+1)[:-1]; X=np.zeros(n);Y=np.zeros(n)
            for k in range(4):
                g=(f>=cs[k])&(f<cs[k+1]); v=(f[g]-cs[k])/(cs[k+1]-cs[k])
                if k==0: X[g]=-lx+2*lx*v; Y[g]=-rr
                elif k==1: X[g]=lx+rr*np.sin(v*pi); Y[g]=-rr*np.cos(v*pi)
                elif k==2: X[g]=lx-2*lx*v; Y[g]=rr
                else: X[g]=-lx-rr*np.sin(v*pi); Y[g]=rr*np.cos(v*pi)
            jt=.05*rg.rand(n) if j==3 else 0; G.append(np.c_[X,Y,np.full(n,hw-.12+hr*t)-jt])
        G=np.array(G).transpose(1,0,2); m.grid(G,techo,cu=True,uvs=(int((2*L+2*W_)/2.2),hr/capas/1.1),flip=True); m.uv[-1][:,1]+=i*.37; flecar(m,G,rg,True); e=G[:,-1]; d=np.c_[nz(e[:,:2])*.12,0*e[:,0]]; m.grid(np.stack([e,e-d-[0,0,.03]],1),'paja_o',cu=True,flip=True,uvs=(20,.1))
    m.tube([(-l+w-.1,0,hw+hr-.10),(0,0,hw+hr-.02),(l-w+.1,0,hw+hr-.10)],[.17,.15,.17],'paja_v',8,uvs=(2,6))
    if puerta:
        zz=min(hw,1.75) if hw>.8 else 1.6; m.box(1.15,.10,zz+.2,'#120d09',T(plz,-w-.03 if hw>.8 else -(w+al)*.96,zz/2-.1)); 
        for sg in (-1,1): m.tube([(plz+sg*.6,-w-.06 if hw>.8 else -(w+al)-.02,-.2),(plz+sg*.6,-w-.06 if hw>.8 else -(w+al)-.02+.3,zz+.1)],.065,'palo',7)
        m.tube([(plz-.7,-w-.08 if hw>.8 else -(w+al)+.26,zz),(plz+.7,-w-.08 if hw>.8 else -(w+al)+.26,zz)],.06,'palo',7)
    if hw>.8:
        k=int(L/1.5)
        for i in range(k+1): x=-l+w+(L-W_)*i/k; [m.tube([(x,sg*(w+.03),-.2),(x,sg*(w+.03),hw)],.055,'palo',6) for sg in (-1,1)]
    return m
def poly4(m,q,mat,uvs=1.):
    """cuadrilatero con uv en metros"""
    q=np.asarray(q,float); a=np.linalg.norm(q[1]-q[0]); b=np.linalg.norm(q[3]-q[0]); m.add(q,[[0,1,2,3]],mat,np.array([[0,0],[a,0],[a,b],[0,b]])*uvs,False)
def tronco_pir(m,w0,d0,w1,d1,z0,z1,mat,uvs=.5,c=(0,0),top=None):
    p=lambda w,d,z:[(c[0]-w/2,c[1]-d/2,z),(c[0]+w/2,c[1]-d/2,z),(c[0]+w/2,c[1]+d/2,z),(c[0]-w/2,c[1]+d/2,z)]; a,b=p(w0,d0,z0),p(w1,d1,z1)
    for i in range(4): j=(i+1)%4; poly4(m,[a[i],a[j],b[j],b[i]],mat,uvs)
    poly4(m,b,top or mat,uvs)
def escalera(m,x0,x1,y0,y1,z0,z1,n,mat='cal',uvs=.5,alf=None,side=1,rot=None):
    """escalinata hacia -Y: sube de y0 (abajo) a y1"""
    o=MB(); dy=(y1-y0)/n; dz=(z1-z0)/n
    for i in range(n): y=y0+i*dy; z=z0+i*dz; zm=z+dz*.45; poly4(o,[(x0,y+.02,z),(x1,y+.02,z),(x1,y+.02,zm),(x0,y+.02,zm)],'cal_s' if mat=='cal' else mat,uvs); poly4(o,[(x0,y,zm),(x1,y,zm),(x1,y,z+dz),(x0,y,z+dz)],mat,uvs); poly4(o,[(x0,y,z+dz),(x1,y,z+dz),(x1,y+dy,z+dz),(x0,y+dy,z+dz)],mat,uvs)
    if alf:
        w=alf[1]
        for a,b in ((x0-w,x0),(x1,x1+w)):
            t=.45; poly4(o,[(a,y0-.5,z0),(b,y0-.5,z0),(b,y1,z1+t),(a,y1,z1+t)],alf[0],uvs); [poly4(o,[(q,y0-.5,z0),(q,y1,z0),(q,y1,z1+t),(q,y0-.5,z0+.0)][::s_],alf[0],uvs) for q,s_ in ((a,-1),(b,1))]
    m.join(o,rot)
def templo_mayor():
    m=MB(); W_,D_,H=44,40,24; lv=4
    for i in range(lv):
        k0=i/lv; k1=(i+1)/lv; q=lambda k:1-.52*k; w,d=W_*q(k0),D_*q(k0); w1,d1=w-1.6,d-1.6; z0,z1=H*k0,H*k1; tronco_pir(m,w,d,w1,d1,z0,z1,'cal2',.35,top='cal'); 
        for sg in (-1,): poly4(m,[(-w/2+.05,-d/2-.02,z1-1.3),(w/2-.05,-d/2-.02,z1-1.3),(w1/2,-d1/2-.12,z1-.1),(-w1/2,-d1/2-.12,z1-.1)],'rojo',.3)
        for sg in (-1,1): poly4(m,[(sg*(w/2+.02),-sg*d/2,z1-1.3),(sg*(w/2+.02),sg*d/2,z1-1.3),(sg*(w1/2+.12),sg*d1/2,z1-.1),(sg*(w1/2+.12),-sg*d1/2,z1-.1)],'rojo',.3)
    y1=-D_*.48/2-.0; 
    for x,c in ((-5.2,'rojo'),(5.2,'azul')): escalera(m,x-3.7,x+3.7,-D_/2-7,y1-.2,0,H,56,'cal',.4,(c,1.0))
    for x,c,c2 in ((-5.2,'rojo','cal'),(5.2,'azul','cal')):
        z=H; m.box(8.4,6.6,4.2,'cal',T(x,y1+5.4,z+2.1),0,.4); m.box(2.6,.3,2.9,'#1a100c',T(x,y1+2.05,z+1.45)); [m.box(.7,.35,3.4,c,T(x+s_*1.75,y1+2.0,z+1.7),0,.5) for s_ in (-1,1)]; tronco_pir(m,8.8,7.0,7.2,5.4,z+4.2,z+8.6,c,.4,(x,y1+5.4)); m.box(8.9,.12,1.0,'friso_az',T(x,y1+1.90,z+4.75),0,.12); 
        for i in range(7): m.box(.55,.5,.9,'cal' if c=='rojo' else 'ocre',T(x-3.2+i*1.07,y1+3.0,z+8.95),.05,.5)
        for i in range(12): 
            if i%2==0: m.sph(.17,'cal',T(x-3.6+i*.66,y1+2.0-.12,z+6.8),6)
    for x in (-10.4,0,10.4): m.lathe([(0,0),(.55,0),(.5,.2),(.42,.8),(.75,1.15),(.62,1.1),(0,.95)],'piedra',14,T(x,-D_/2-7.6,0))
    return m
def templo_az(w=16,h=8,c='rojo',lv=3):
    m=MB()
    for i in range(lv): q=lambda k:1-.5*k; a=w*q(i/lv); tronco_pir(m,a,a,a-1,a-1,h*i/lv,h*(i+1)/lv,'cal2',.4,top='cal'); poly4(m,[(-a/2,-a/2-.02,h*(i+1)/lv-.7),(a/2,-a/2-.02,h*(i+1)/lv-.7),(a/2-.5,-a/2+.4,h*(i+1)/lv-.05),(-a/2+.5,-a/2+.4,h*(i+1)/lv-.05)],c,.3)
    escalera(m,-w*.14,w*.14,-w/2-2,-w*.25,0,h,24,'cal',.4,(c,.6)); m.box(w*.36,w*.28,3,'cal',T(0,w*.02,h+1.5),0,.4); m.box(1.5,.2,2.1,'#1a100c',T(0,-w*.122,h+1.05)); tronco_pir(m,w*.38,w*.3,w*.28,w*.2,h+3,h+5.4,c,.4,(0,w*.02)); return m
def casa_az(w=6,d=5,h=3,c='rojo',seed=0,pisos=1):
    m=MB(); m.box(w,d,h,'cal',T(0,0,h/2-.1),0,.4); m.box(w+.3,d+.3,.28,'cal2',T(0,0,h),0,.4); poly4(m,[(-w/2,-d/2-.02,-.1),(w/2,-d/2-.02,-.1),(w/2,-d/2-.02,.7),(-w/2,-d/2-.02,.7)],c,.4); m.box(1.1,.12,1.9,'#1c120c',T(-w*.18,-d/2-.01,.9)); m.box(1.5,.16,.22,'palo',T(-w*.18,-d/2-.02,1.95)); m.box(.7,.12,.6,'#1c120c',T(w*.25,-d/2-.01,1.6))
    if pisos>1: m.box(w*.55,d*.6,2.4,'cal',T(w*.18,.4,h+1.2),0,.4); m.box(w*.58,d*.63,.2,c,T(w*.18,.4,h+2.4),0,.4); m.box(.8,.12,1.6,'#1c120c',T(w*.18,.4-d*.30-.01,h+.9))
    return m
def piramide_maya(W_=26,H=26,lv=8,c1='rojo'):
    m=MB()
    for i in range(lv):
        q=lambda k:1-.72*k**.9; w=W_*q(i/lv); w1=w-.9; z0,z1=H*i/lv,H*(i+1)/lv; h=z1-z0; tronco_pir(m,w,w,w1,w1,z0,z0+h*.62,c1,.35); tronco_pir(m,w1+.7,w1+.7,w1+.9,w1+.9,z0+h*.62,z1,'cal',.35,top='cal2')
    wt=W_*.28; 
    for a in (0,90,-90,180): escalera(m,-W_*.13,W_*.13,-W_/2-1.2,-wt/2-.2,0,H,36,'cal',.4,('cal',.7),rot=R('z',a))
    m.box(wt+1.2,wt*.8+1,.6,'cal2',T(0,0,H+.3),0,.4); m.box(wt,wt*.8,3.4,'rojo',T(0,0,H+2.3),0,.4); [m.box(.95,.2,2.3,'#160d0a',T(x,-wt*.4-.02,H+1.75)) for x in (-wt*.3,0,wt*.3)]; m.box(wt+.5,wt*.8+.5,.4,'cal',T(0,0,H+4.1),0,.4); tronco_pir(m,wt+.2,wt*.8+.2,wt*.8,wt*.62,H+4.3,H+6.4,'friso_my',.18); m.box(wt*.8,.6,4.6,'friso_my',T(0,wt*.05,H+8.4),0,.16); m.box(wt*.86,.8,.4,'cal',T(0,wt*.05,H+10.8),0,.4)
    [m.box(.5,.7,.9,'ocre',T(x,wt*.05,H+11.4),.05) for x in np.linspace(-wt*.36,wt*.36,5)]; return m
def palacio_maya(L=24,D_=7):
    m=MB(); tronco_pir(m,L+4,D_+5,L+2.4,D_+3.4,-.3,1.8,'cal2',.35,top='cal'); escalera(m,-3,3,-D_/2-4.2,-D_/2-1.7,0,1.8,7,'cal',.4); m.box(L,D_,3.2,'cal',T(0,0,3.4),0,.4); n=int(L/3)
    for i in range(n): m.box(1.1,.2,2.2,'#160d0a',T(-L/2+1.5+i*(L-3)/(n-1),-D_/2-.02,2.9))
    m.box(L+.5,D_+.5,.3,'rojo',T(0,0,5.1),0,.4); tronco_pir(m,L+.2,D_+.2,L-.4,D_-.4,5.25,7.2,'friso_my',.24); m.box(L+.2,D_+.2,.3,'rojo',T(0,0,7.3),0,.4); return m
def casa_inca(L=7,W_=4.6,h=2.6,hr=2.7,seed=0):
    """muros de piedra, puertas trapezoidales y techo de paja a dos aguas; frente -Y"""
    m=MB(); b=.18; w,l=W_/2,L/2
    A=[(-l-b,-w-b,-.6),(l+b,-w-b,-.6),(l+b,w+b,-.6),(-l-b,w+b,-.6)]; B=[(-l,-w,h),(l,-w,h),(l,w,h),(-l,w,h)]
    for i in (0,2): j=(i+1)%4; poly4(m,[A[i],A[j],B[j],B[i]],'inca_m',.42)
    for i in (1,3):
        j=(i+1)%4; poly4(m,[A[i],A[j],B[j],B[i]],'inca_m',.42); q=np.array([B[i],B[j]]); t=q.mean(0)+[0,0,hr-.25]; m.add(np.r_[q,[t]],[[0,1,2,-1]],'inca_m',np.array([[0,0],[W_,0],[W_/2,hr]])*.42,False)
    def trap(x,z0,w0,w1,hh,y): m.add([(x-w0/2,y(z0),z0),(x+w0/2,y(z0),z0),(x+w1/2,y(z0+hh),z0+hh),(x-w1/2,y(z0+hh),z0+hh)],[[0,1,2,3]],'#15100c',None,False); m.box(w1+.5,.16,.24,'inca_m',T(x,y(z0+hh)-.03,z0+hh+.10),.02,.42)
    y=lambda z:-w-b*(1-(z+.6)/(h+.6))-.025; trap(0,-.2,1.05,.82,2.0,y); [trap(sg*l*.58,.75,.55,.42,.75,y) for sg in (-1,1)]
    rg=rs(seed); lc=5; ov=.45
    for sg in (-1,1):
        for i in range(lc):
            t0,t1=i/lc,min((i+1.3)/lc,1.); q=np.linspace(t1,t0,3); x=np.linspace(-l-ov,l+ov,30); G=np.array([[(xx,sg*((w+ov)*(1-t)+.05*(j==2)),h-.42*0+(hr)*t-ov*hr/w*(0)-.35*(1-t)+.10+.06*j*0-.04*(j==2)*rg.rand()) for xx in x] for j,t in enumerate(q)]); m.grid(G,'paja',uvs=(hr/lc/1.0,int(L/1.6)),flip=sg<0); m.uv[-1][:]=m.uv[-1][:,::-1]; flecar(m,G.transpose(1,0,2),rg,False); e=G[-1]; m.grid(np.stack([e,e-[0,sg*.10,.12]],0),'paja_o',uvs=(.1,8))
    m.tube([(-l-ov,0,h+hr+.12),(l+ov,0,h+hr+.12)],.17,'paja_v',8,uvs=(1,4)); return m
def muro_inca(L,h=1.6,th=.5,uvs=.42): m=MB(); tronco_pir(m,L,th*1.3,L,th,-.5,h,'inca_m',uvs); return m
def canoa(L=7.,w=.75,h=.55,mat='tabla',pr=.45,deco=None,remos=0,rot=0):
    """canoa de un solo tronco ahuecado; eje Y"""
    m=MB(); n=26; u=np.linspace(-1,1,n); W_=w/2*np.clip(1-np.abs(u)**2.8,0,1)**.62+.035; zb=pr*np.abs(u)**3.2*.8; zt=h+pr*np.abs(u)**2.8; a=np.linspace(-pi/2,pi/2,13); o=[];i_=[]
    for k in range(n): c=[(np.sin(q)*W_[k],u[k]*L/2,zt[k]-(zt[k]-zb[k])*np.cos(q)**.8) for q in a]; d=[(np.sin(q)*(W_[k]*.86-.0),u[k]*L/2*.965,zt[k]-(zt[k]-zb[k])*.84*np.cos(q)**.8*(1-.55*abs(u[k])**6)) for q in a]; o.append(c); i_.append(d)
    o,i_=np.array(o),np.array(i_); m.grid(o,mat,uvs=(L/2,1),flip=True); m.grid(i_,'lena',uvs=(L/2,1)); m.uv=[q[:,::-1] for q in m.uv]
    for sd in (0,-1): m.tube(np.c_[(o[:,sd]+i_[:,sd])/2],.028 if deco is None else .04,deco or mat,6)
    for y in (-.3,.0,.32): m.box(w*.80,.16,.035,'tabla',T(0,y*L/2*1.4,h*.72))
    for i in range(remos): p=m; o2=MB(); o2.tube([(0,0,0),(0,0,1.25)],.017,'tabla',6); P=[(0,-.0),(.075,.10),(.085,.30),(.0,.48),(-.085,.30),(-.075,.10)]; o2.prism(P,.016,'tabla',T(0,.008,1.2)@R('x',90)); m.join(o2,T(.12*(i*2-1),-.8+i*.8,h*.80)@R('x',-78+6*i)@R('z',20))
    return m
def hamaca(L=2.6,c='algodon'):
    m=MB(); u=np.linspace(-1,1,24); v=np.linspace(-1,1,12); G=np.array([[(a*L/2,b*.42*(1-abs(a)**3*.93),-.52*(1-a*a)+.16*b*b*(1-abs(a)**2)) for b in v] for a in u]); m.grid(G,c,uvs=(3,1)); 
    for sg in (-1,1): [m.tube([(sg*L/2*.93,b*.42*(1-.93**3*.93),-.06),(sg*L/2*1.18,0,.12)],.006,'paja_v',4) for b in np.linspace(-1,1,6)]; m.tube([(sg*L/2*1.15,0,.10),(sg*L/2*1.32,0,.24)],.016,'paja_v',5)
    return m
def fogata(r=.42):
    m=MB(); rg=rs(4)
    for i in range(11): a=i*2*pi/11; m.sph((.11,.09,.075),'piedra',T(cos(a)*r,sin(a)*r,.03)@R('z',degrees(a)),6,.12,i)
    for i in range(7): a=i*2*pi/7+.2; m.tube([(cos(a)*r*1.05,sin(a)*r*1.05,.04),(cos(a+.2)*.05,sin(a+.2)*.05,.20)],[.038,.030],'lena',6)
    m.disc(r*.85,'#1a1310',16,T(0,0,.02)); return m
def olla(r=.22,c='#8a4a2c',b='#d8b888'):
    m=MB(); m.lathe([(0,0),(r*.6,.01),(r,r*.7),(r*.92,r*1.15),(r*.62,r*1.5),(r*.70,r*1.72),(r*.60,r*1.70),(r*.55,r*1.45)],c,24); m.lathe([(r*1.012,r*.78),(r*.97,r*1.08)],b,24); return m
def cesto(r=.24,h=.3,c='mimbre',f=None):
    m=MB(); m.lathe([(0,0),(r*.75,0),(r,h),(r*.93,h),(r*.72,.04)],c,20,uvs=(6,2)); 
    if f: rg=rs(3); [m.sph((.055,.055,.055),f[i%len(f)],T(*(rg.uniform(-.55,.55,2)*r),h*.88+rg.rand()*.05),6) for i in range(16)]
    return m
def empalizada(pts,h=2.,r=.07,gap=.17,seed=0,mat='palo',techo=False):
    m=MB(); rg=rs(seed); P=np.asarray(pts,float); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; n=int(L[-1]/gap)
    for i in range(n): d=i*gap; x,y,z=[np.interp(d,L,P[:,k]) for k in range(3)]; hh=h*rg.uniform(.9,1.08); m.tube([(x,y,z-.2),(x+rg.uniform(-.03,.03),y+rg.uniform(-.03,.03),z+hh)],[r,r*.72],mat,5,uvs=(1,2))
    for q in (.35,.75): m.tube(P+[0,0,h*q],.035,'paja_v',5)
    return m
def llama(c='vellon',c2='#6a4a34'):
    m=MB(); B_=lambda s_,p,mt=c,n=.05,sd=0: m.sph(s_,mt,T(*p),10,n,sd,(2,2)); B_((.25,.48,.27),(0,.0,1.0)); B_((.23,.26,.27),(0,-.28,1.03),c,.05,1); B_((.24,.25,.28),(0,.28,1.02),c,.05,2); m.tube([(0,-.38,1.05),(0,-.52,1.35),(0,-.55,1.66)],[.17,.12,.095],c,10); B_((.085,.17,.095),(0,-.64,1.72),c,.02,3); B_((.05,.06,.05),(0,-.79,1.69),c2,.0)
    for sg in (-1,1): m.tube([(sg*.05,-.55,1.78),(sg*.065,-.53,1.92)],[.028,.008],c,6); m.sph(.016,'#0c0806',T(sg*.075,-.66,1.745),6)
    for x in (-.13,.13):
        for y in (-.32,.30): m.tube([(x,y,.92),(x,y+.02,.5),(x,y,.05)],[.095,.05,.036],c,8); m.box(.07,.10,.06,'#2a1a12',T(x,y-.015,.03),.01)
    m.tube([(0,.46,1.08),(0,.58,1.0)],[.06,.03],c,6); return m
def piedra(seed,s_=(1,.8,.7),mat='roca',n=.16): m=MB(); m.sph(s_,mat,None,12,n,seed,(3,2),2.2); m.sm[-1][:]=True; return m
def bohio_poste(m,x,y,h): m.tube([(x,y,-.2),(x,y,h)],.06,'palo',7)
