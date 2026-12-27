"""Figuras: piel fotografica CC0 con pintura corporal, adornos y utilidades de vestuario"""
from person import *
from human import V0,VT,F0,FT0,grp
SK='/home/user/w/mh/package/public/data/skins/'
UVM='/tmp/w/gen/uvm.npz'
def uvmap(n=2048):
    """para cada texel: triangulo y baricentricas -> permite pintar en funcion de la posicion 3D"""
    if os.path.exists(UVM): z=np.load(UVM); return z['v'],z['b']
    body=grp('body')[F0[:,0]]; f=F0[body]; t=FT0[body]; T3=[];U3=[]
    for a,b in ((f,t),):
        q=a[:,3]>=0; T3=np.r_[a[:,:3],a[q][:,[0,2,3]]]; U3=np.r_[b[:,:3],b[q][:,[0,2,3]]]
    v=np.full((n,n,3),-1,np.int32); bc=np.zeros((n,n,3),np.float32); uv=VT*[n,-n]+[0,n]
    for tv,tu in zip(T3,U3):
        p=uv[tu]; lo=np.floor(p.min(0)-1.5).astype(int); hi=np.ceil(p.max(0)+1.5).astype(int); lo=np.clip(lo,0,n-1); hi=np.clip(hi,0,n-1)
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5); d=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(d)<1e-9: continue
        w1=((x-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(y-p[0,1]))/d; w2=((p[1,0]-p[0,0])*(y-p[0,1])-(x-p[0,0])*(p[1,1]-p[0,1]))/d; w0=1-w1-w2; e=2.0/np.sqrt(abs(d)); m=(w0>-e)&(w1>-e)&(w2>-e); ins=(w0>=0)&(w1>=0)&(w2>=0)
        yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]; k=m&(ins|(v[yy,xx,0]<0)); v[yy[k],xx[k]]=tv; bc[yy[k],xx[k]]=np.stack([w0,w1,w2],-1)[k]
    np.savez(UVM,v=v,b=bc); return v,bc
def attr(a):
    v,b=uvmap(); a=np.asarray(a,np.float32); q=a[v]; b_=b if a.ndim==1 else b[...,None]; return (q*b_).sum(2)
def piel(n,B,src='middleage_asian_male',tono='#a06a48',pinta=None,lab=.8):
    """tono = color medio de la piel. pinta(ctx,im) dibuja la pintura corporal"""
    im=cv2.imread([SK+src+'/textures/'+x for x in sorted(os.listdir(SK+src+'/textures')) if 'suit' not in x][0]); im=cv2.resize(im,(2048,2048),interpolation=cv2.INTER_AREA)[...,::-1].astype(np.float32)/255
    m=np.median(im[600:1000,500:1000].reshape(-1,3),0); r=(im/m); g=r.mean(2,keepdims=True); r=np.clip(g+(r-g)*1.15,0,3)**1.25; im=np.clip(r*hexc(tono),0,1)
    X=attr(B.P); c=dict(x=X[...,0],y=X[...,1],z=X[...,2]); 
    al=lambda a,b:np.where(B.P[:,0]>0,((B.P-B.head[a+'_l'])@(B.head[b+'_l']-B.head[a+'_l']))/np.sum((B.head[b+'_l']-B.head[a+'_l'])**2),((B.P-B.head[a+'_r'])@(B.head[b+'_r']-B.head[a+'_r']))/np.sum((B.head[b+'_r']-B.head[a+'_r'])**2))
    c['ua']=attr(al('upperarm','lowerarm')); c['fa']=attr(al('lowerarm','hand')); 
    for k in ('arm','fore','hand','leg','calf','head','neck','torso','pelvis','foot'): c['w_'+k]=attr(TW[k])
    ez=B.P[grp('helper-l-eye')].mean(0); c['ez']=ez; c['nz']=cv2.resize(np.random.RandomState(5).rand(256,256).astype(np.float32),(2048,2048),interpolation=cv2.INTER_CUBIC)
    # cuero cabelludo oscuro bajo el pelo
    im0=im.copy()
    if pinta: im=pinta(c,im)
    cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.45); return n
def pon(im,m,col,a=.85,c=None):
    """aplica pigmento con desgaste natural"""
    m=np.clip(m,0,1)*a
    if c is not None: m=m*np.clip(.72+.55*c['nz'],0,1)
    return im*(1-m[...,None])+hexc(col)*m[...,None]*(.62+.38*np.clip(im.mean(2,keepdims=True)/.42,0,1.4))
st=lambda x,a,b,s=.0018: np.clip((x-a)/s+.5,0,1)*np.clip((b-x)/s+.5,0,1)
# ---------- texturas de tela dibujadas
def tela(n,im,base='Fabric061',k=.55,rough=.8,sc=1):
    """dibujo + trama real de tejido"""
    H,W_=im.shape[:2]; t=cv2.imread(f'/tmp/w/tex/{base}/{base}_1K-JPG_Color.jpg',0).astype(np.float32); t=t/t.mean(); t=np.tile(cv2.resize(t,(512,512)),(H//512+1,W_//512+1))[:H,:W_]
    rg=np.random.RandomState(3); l=cv2.resize(rg.rand(9,9).astype(np.float32),(W_,H),interpolation=cv2.INTER_CUBIC); im=im*(1+(t[...,None]-1)*k)*(.86+.22*l[...,None]); cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',rough); return n
def liso(c,n=1024): return np.ones((n,n,3),np.float32)*hexc(c)
def greca(n,W_,H,a,b,cell=64,kind=0):
    """franja escalonada a/b"""
    im=np.ones((H,W_,3),np.float32)*hexc(a); y,x=np.mgrid[:H,:W_]; u=(x%cell)/cell; v=y/H; q=5
    if kind==0: m=(np.floor(np.abs(u-.5)*2*q)/q<=1-np.floor(v*q)/q-.01)
    elif kind==1: m=np.abs(np.abs(u-.5)*2+np.abs(v-.5)*2-.75)<.22
    elif kind==2: m=((np.floor(u*4)+np.floor(v*4))%2==0)
    elif kind==3: m=(np.abs(((u*2)%1)-.5)*2>np.abs(v-.5)*2)
    else: m=(np.abs(u-.5)*2<.5)&(np.abs(v-.5)*2<.55)|(np.abs(v-.5)*2>.85)
    im[m]=hexc(b); return im
def pluma_tex(n,a,b='#f4efe4',tip=None,eye=None):
    h,w=512,128; y,x=np.mgrid[:h,:w].astype(np.float32); u=(x/w-.5)*2; v=1-y/h
    wd=.86*np.clip(v/.16,0,1)**.6*np.sqrt(np.clip(1-((v-.42)/.60)**2,0,1))**.75; bar=np.sin((v*70+np.abs(u)*16))*.5+.5; rg=np.random.RandomState(len(n)); no=np.interp(v[:,0],np.linspace(0,1,40),rg.rand(40))[:,None]
    m=(np.abs(u)<wd*(.93+.1*(no>.86)))|((np.abs(u)<.035)&(v<.9)); c=hexc(a)*np.ones((h,w,3)); 
    if tip: k=np.clip((v-.72)/.06,0,1)[...,None]; c=c*(1-k)+hexc(tip)*k
    if eye: k=(((v-.80)/.10)**2+(u/.42)**2<1)[...,None]; c=np.where(k,hexc(eye),c)
    c=c*(.74+.34*bar[...,None])*(1-.25*(np.abs(u)/(wd+.01))[...,None]**2); c=np.where((np.abs(u)<.04)[...,None],hexc(b)*.9,c)
    cv2.imwrite(TEX+n+'.png',np.dstack([(np.clip(c,0,1)*255)[...,::-1],m*255]).astype(np.uint8)); defmat(n,None,TEX+n+'.png',.5); return n
def pluma(m,p,d,nrm,L,w,mat,curve=.12):
    """una pluma curva desde p hacia d"""
    d=nz(d); r=nz(np.cross(d,nrm)); n=np.cross(r,d); k=np.linspace(0,1,6); G=np.array([[np.asarray(p)+d*L*t+n*curve*L*t*t+r*w*sg for sg in (-.5,0,.5)] for t in k]); G[:,1]-=n*w*.10
    m.grid(G,mat); uv=m.uv[-1]; uv[:]=np.stack(np.meshgrid(k,[0,.5,1],indexing='ij'),-1).reshape(-1,2)[:,::-1]
class Fig(Person):
    """Person con utilidades de adorno; s.arma(...) para objetos en la mano"""
    def torso(s,zf,zb=None,n=72,out=.004,grp_='torso'):
        """contorno cerrado sobre el cuerpo; zf altura delante, zb detras"""
        B=s.B; zb=zf if zb is None else zb; g=grp('body')&(TW['arm']+TW['hand']<.35)&(TW['leg']<.7); P=B.P[g]
        cy=0; an=np.arctan2(P[:,0],-(P[:,1]-cy)); r=np.hypot(P[:,0],P[:,1]-cy); a=np.linspace(-pi,pi,n+1)[:-1]; R_=[];Z=[]
        for q in a:
            z=zb+(zf-zb)*(.5+.5*cos(q)); d=np.abs((an-q+pi)%(2*pi)-pi); 
            for tol in (1,1.8,3,5):
                k=(d<.11*tol)&(np.abs(P[:,2]-z)<.013*tol)
                if k.any(): break
            R_.append(r[k].max() if k.any() else .1); Z.append(z)
        R_=np.array(R_); 
        for _ in range(3): R_=(np.roll(R_,1)+R_*2+np.roll(R_,-1))/4
        return np.c_[np.sin(a)*(R_+out),cy-np.cos(a)*(R_+out),Z]
    def cabeza(s,zf,zb=None,n=64,out=.004):
        B=s.B; g=grp('body')&(TW['head']>.5); P=B.P[g]; ear=(np.abs(P[:,0])>.074); c=B.head['head']; cy=c[1]+.0; a=np.linspace(-pi,pi,n+1)[:-1]; zb=zf if zb is None else zb; an=np.arctan2(P[:,0],-(P[:,1]-cy)); r=np.hypot(P[:,0],P[:,1]-cy); R_=[];Z=[]
        for q in a:
            z=zb+(zf-zb)*(.5+.5*cos(q)); d=np.abs((an-q+pi)%(2*pi)-pi)
            for tol in (1,2,4):
                k=(d<.13*tol)&(np.abs(P[:,2]-z)<.012*tol)
                if k.any(): break
            R_.append(np.percentile(r[k],70) if k.any() else .09); Z.append(z)
        R_=np.array(R_)
        for _ in range(4): R_=(np.roll(R_,1)+R_*2+np.roll(R_,-1))/4
        return np.c_[np.sin(a)*(R_+out),cy-np.cos(a)*(R_+out),Z]
    def miembro(s,a,b,q,t,n=28,out=.003):
        """anillo alrededor de brazo/pierna"""
        B=s.B; A=B.head[a+'_'+q]; D_=B.head[b+'_'+q]-A; L=np.linalg.norm(D_); d=D_/L; c=A+D_*t; w=W[:,BI[a+'_'+q]]; k=(w>.3)&grp('body')&(np.abs((B.P-c)@d)<.018); u=nz(np.cross(d,[0,1,0])); v=np.cross(d,u); X=B.P[k]-c; an=np.arctan2(X@v,X@u); r=np.hypot(X@v,X@u); al=np.linspace(-pi,pi,n+1)[:-1]; R_=[]
        for z in al: e=np.abs((an-z+pi)%(2*pi)-pi); R_.append(r[e<max(.4,e.min()+.01)].max())
        R_=np.array(R_); R_=(np.roll(R_,1)+R_*2+np.roll(R_,-1))/4+out; return c+(np.cos(al)*R_)[:,None]*u+(np.sin(al)*R_)[:,None]*v,d
    def cinta(s,ring,h,mat,bone=None,d=(0,0,1),out=.004,uvs=(6,1),bulge=.002):
        """banda de tela sobre un anillo"""
        m=MB(); c=ring.mean(0); o=nz(ring-c-((ring-c)@nz(d))[:,None]*nz(d)); d=nz(d); hs=np.linspace(-.5,.5,5)
        G=np.stack([ring+o*(out+bulge*(1-4*k*k))+d*h*k for k in hs],1); m.grid(G,mat,cu=True,uvs=uvs); m.grid(G,mat,cu=True,uvs=uvs,flip=True) if 0 else None
        for k in (0,-1): m.grid(np.stack([G[:,k],ring+d*h*hs[k]-o*.003],1),mat,cu=True)
        s.rigid(m,bone) if bone else s.near(m); return G
    def cuentas(s,path,r,mats,bone=None,step=1.,closed=True,flat=1.,m=None):
        """hilo de cuentas/caracoles"""
        P=np.r_[path,path[:1]] if closed else np.asarray(path); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(int(L[-1]/(2*r*step)),3); own=m is None; m=m or MB()
        for i in range(n):
            t=(i+.5)/n*L[-1]; p=[np.interp(t,L,P[:,k]) for k in range(3)]; q=[np.interp(t+r,L,P[:,k]) for k in range(3)]; m.sph((r*flat,r*flat,r*1.02),mats[i%len(mats)],look(p,np.array(q)-p),5)
        if own: s.rigid(m,bone) if bone else s.near(m)
        return m
    def placa(s,p,n_,f,bone=None):
        """agrega un objeto MB local (z=normal) en p"""
        m=MB(); m.join(f,look(p,n_)); s.rigid(m,bone) if bone else s.near(m)
    def sandalias(s,mat='#6a4526',cord='#8a6038',up=.16):
        B=s.B;P=B.P
        for sg,q in ((1,'l'),(-1,'r')):
            i=grp('body')&(TW['foot']>.4)&(P[:,0]*sg>0)&(P[:,2]<.10); p=P[i]; y0,y1=p[:,1].min()-.012,p[:,1].max()+.008; st_=np.linspace(0,1,12); ring=[]
            for k in st_:
                y=y0+(y1-y0)*k; w=p[np.abs(p[:,1]-y)<.03]; e=np.interp(k,[0,.1,.85,1],[.45,.95,1,.55]); cx=(w[:,0].min()+w[:,0].max())/2; rx=(w[:,0].max()-w[:,0].min())/2+.008; ring.append((cx-rx*e,cx+rx*e,y))
            r=np.array(ring); m=MB(); poly=np.r_[np.c_[r[:,0],r[:,2]],np.c_[r[::-1,1],r[::-1,2]]]; m.prism(poly,.014,mat,T(0,0,-.013)); 
            for y in (.22,.62):
                k=int(y*11); w=p[np.abs(p[:,1]-(y0+(y1-y0)*y))<.02]; a=np.linspace(0,pi,12); cx=(r[k,0]+r[k,1])/2; rx=(r[k,1]-r[k,0])/2; m.tube(np.c_[cx-rx*np.cos(a),np.full(12,y0+(y1-y0)*y),.0+(w[:,2].max()+.004)*np.sin(a)**.6],.006,cord,6,flat=.5)
            s.mb.join(m); w=np.zeros((m.n,len(BN))); w[:,BI['foot_'+q]]=1; V=np.concatenate(m.v); t=sm(V[:,1],B.head['ball_'+q][1]+.02,B.head['ball_'+q][1]-.02); w[:,BI['ball_'+q]]=t; w[:,BI['foot_'+q]]=1-t; s.wt.append(w)
            g,d=s.miembro('calf','foot',q,.88); s.cinta(g,.03,cord,'calf_'+q,d)
    def palma(s,q):
        """centro del puno y ejes en mundo"""
        H=s.B.head; h='hand_'+q; Rb=s.Rb[h]; k=(H['middle_01_'+q]*.55+H['index_01_'+q]*.45-H[h]); pn=nz(np.cross(H['index_01_'+q]-H[h],H['pinky_01_'+q]-H[h]))*(1 if q=='l' else -1); c=s.X[h]+Rb@(k*.93+pn*.030*s.PS); return c,nz(Rb@k),nz(Rb@pn)
    PS=1.
class Capa:
    """manta que cuelga de los hombros, con pliegues y viento"""
    def __init__(s,per,mat,w=.42,L=1.05,z=1.44,sp=1.05,folds=7,amp=.028,nu=60,nv=30,knot=None,y=.10,uvs=(1,1),wind=1.,choca=False):
        s.__dict__.update(locals()); i=np.arange(nu*nv).reshape(nu,nv); f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); u,v=np.meshgrid(np.linspace(0,uvs[0],nu),np.linspace(uvs[1],0,nv),indexing='ij')
        s.obj=mkobj(per.name+'_capa',np.zeros((nu*nv,3)),f,np.stack([u,v],-1).reshape(-1,2),np.zeros(len(f),int),np.ones(len(f),bool),[mat])
    def separa(s,V,Y):
        """la capa se apoya por fuera de la falda y de las piernas: nunca la atraviesan"""
        per=s.per; Q=[]
        for k in per.skirts: c=np.empty(len(k.obj.data.vertices)*3,np.float32); k.obj.data.vertices.foreach_get('co',c); Q.append(c.reshape(-1,3))
        for q in 'lr':
            for A,B,r in (('thigh_','calf_',.12),('calf_','foot_',.10)):
                w=np.linspace(0,1,16)[:,None]; e=per.X[A+q]*(1-w)+per.X[B+q]*w; Q+=[e+np.array([dx,0,0])@Y.T+np.array([0,(r*r-dx*dx)**.5,0])@Y.T for dx in (-.7*r,0,.7*r)]
        Q=np.concatenate(Q)@Y; L=V@Y; pu=np.zeros(L.shape[:2],np.float32); q=Q.astype(np.float32); l=L.reshape(-1,3).astype(np.float32); m=(np.abs(l[:,None,0]-q[None,:,0])<.05)&(np.abs(l[:,None,2]-q[None,:,2])<.05); pu=np.maximum(np.where(m,q[None,:,1],-9).max(1)+.035-l[:,1],0).reshape(L.shape[:2])
        e=pu.copy()
        for _ in range(10): z=np.pad(e,1,mode='edge'); e=np.maximum(pu,(z[:-2,1:-1]+z[2:,1:-1]+z[1:-1,:-2]+z[1:-1,2:]+2*e)/6)
        L[...,1]+=e; return L@Y.T
    def update(s,fn,t,p):
        per=s.per; u=np.linspace(-1,1,s.nu)[:,None]; h=np.linspace(0,1,s.nv)[None]; X=per.X['spine_03']; Rs=per.Rb['spine_03']; H=per.B.head['spine_03']
        p0=np.asarray(fn(t-.25)['pos'],float); v=(np.asarray(p['pos'],float)-p0)/.25; Y=R('z',p.get('yaw',0))[:3,:3]; back=float(np.clip(-(Y.T@v)[1],0,2))
        a=u*1.45; rx=.215+.0*h; x=rx*np.sin(a)*(1+.0*h)+s.w*.55*u*h**.8*.62; y=.02+.135*np.cos(a*.92)*(1-.0*h)+.10*h**.7+back*.22*h**1.4*(1+.1*np.sin(t*5+3*h))
        z=s.z-.075*np.abs(u)**2.2-h*s.L*(1-.04*np.abs(u)); fo=s.amp*np.sin(u*pi*s.folds+.8*np.sin(h*3)+.6*np.sin(t*1.7+u*2))*h**.8+s.wind*.045*np.sin(t*2.6-h*4.2+u*1.8)*h**1.3; y=y+fo; x=x+fo*.3+s.wind*.03*np.sin(t*1.9-h*3)*h
        q=np.stack([np.broadcast_to(x,fo.shape),np.broadcast_to(y,fo.shape),np.broadcast_to(z,fo.shape)],-1); top=(q-H)@Rs.T+X; low=(q-H)@Y.T+X; k=sm(h,.0,.45)[...,None]; V=top*(1-k)+low*k; V[...,2]=np.maximum(V[...,2],p['pos'][2]+.03); V=s.separa(V,Y) if s.choca else V; s.obj.data.vertices.foreach_set('co',V.astype(np.float32).ravel()); s.obj.data.update()
