# Figuras: malla CC0 MakeHuman + esqueleto + tunica con pliegues + velo
import numpy as np,json,os,scipy.sparse as sp
import gzip
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/mh/data/'
def conv(p): return np.stack([p[...,0],-p[...,2],p[...,1]],-1)*.1   # Z arriba, mira hacia -Y, metros
def load():
    V=[];VT=[];G={};g=None
    for l in open(R+'3dobjs/base.obj'):
        t=l.split()
        if not t: continue
        if t[0]=='v': V.append([float(x) for x in t[1:4]])
        elif t[0]=='vt': VT.append([float(x) for x in t[1:3]])
        elif t[0]=='g': g=t[1];G.setdefault(g,[])
        elif t[0]=='f': G[g].append([[int(y) for y in x.split('/')[:2]] for x in t[1:]])
    return np.array(V),np.array(VT),{k:np.array(v)-1 for k,v in G.items() if v and all(len(f)==4 for f in v)}
V0,VT,G=load()
def target(V,f,w):
    V=V.copy()
    for l in gzip.open(R+'targets/macrodetails/'+f+'.gz','rt'):
        t=l.split()
        if len(t)==4 and t[0][0]!='#': V[int(t[0])]+=w*np.array([float(x) for x in t[1:]])
    return V
SK=json.load(open(R+'rigs/standard/rig.default.json'));SK=SK if 'bones' in SK else {'bones':SK};WT=json.load(open(R+'rigs/standard/weights.default.json'))['weights']
B=[];
def _order(b):
    if b in B: return
    p=SK['bones'][b]['parent']
    if p: _order(p)
    B.append(b)
for b in SK['bones']: _order(b)
BI={b:i for i,b in enumerate(B)};PAR=[BI.get(SK['bones'][b]['parent'],-1) for b in B]
WM=np.zeros((len(V0),len(B)),np.float32)
for b,l in WT.items():
    if b in BI:
        for i,w in l: WM[int(i),BI[b]]=w
_s=WM.sum(1,keepdims=True);WM=WM/np.where(_s>0,_s,1)
def rot(ax,a):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def catmark(n,F):
    """subdivision Catmull-Clark -> matriz dispersa, caras nuevas"""
    m=len(F);e=np.sort(np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2),1);E,inv,cnt=np.unique(e,axis=0,return_inverse=True,return_counts=True);inv=inv.reshape(m,4);ne=len(E)
    Fp=sp.csr_matrix((np.full(m*4,.25),(np.repeat(np.arange(m),4),F.ravel())),(m,n))
    EF=sp.csr_matrix((np.ones(m*4),(inv.ravel(),np.repeat(np.arange(m),4))),(ne,m))
    Em=sp.csr_matrix((np.full(ne*2,.5),(np.repeat(np.arange(ne),2),E.ravel())),(ne,n))
    bd=cnt==1;Ep=sp.diags(np.where(bd,1,.5))@Em+sp.diags(np.where(bd,0,.25))@(EF@Fp)
    VE=sp.csr_matrix((np.ones(ne*2),(E.ravel(),np.repeat(np.arange(ne),2))),(n,ne))
    VF=sp.csr_matrix((np.ones(m*4),(F.ravel(),np.repeat(np.arange(m),4))),(n,m))
    val=np.maximum(np.asarray(VF.sum(1)).ravel(),1);isb=np.asarray(VE@bd.astype(float)).ravel()>0
    I=sp.identity(n,format='csr');Bd=sp.diags(np.where(bd,.25,0.))
    P_in=sp.diags(1/val**2)@(VF@Fp)+sp.diags(2/val**2)@(VE@Em)+sp.diags((val-3)/val)
    P_b=.5*I+VE@Bd@Em
    P=sp.diags(np.where(isb,0,1.))@P_in+sp.diags(np.where(isb,1.,0))@P_b
    S=sp.vstack([P,Ep,Fp]).tocsr();ei=inv+n;fi=np.arange(m)[:,None]+n+ne
    NF=np.concatenate([np.stack([F[:,k],ei[:,k],fi[:,0],ei[:,k-1]],1) for k in range(4)]);return S,NF
def normals(V,F):
    a=V[F[:,2]]-V[F[:,0]];b=V[F[:,3]]-V[F[:,1]];n=np.cross(a,b);N=np.zeros_like(V)
    for k in range(4): np.add.at(N,F[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def _ji(h): return np.unique(G[h['cube_name']][...,0]) if h['strategy']=='CUBE' else [h['vertex_index']] if h['strategy']=='VERTEX' else list(h['vertex_indices'])
class Human:
    def __init__(s,sex='f',seed=0,height=1.64,robe=1.,veil=True,beard=False,mantle=False,lod=0):
        rng=np.random.RandomState(seed);s.ph=rng.rand(16)*6.28;s.veil=veil;s.robe=robe;s.sl=np.array([.87,.93,1.]) if sex=='f' else np.array([.95,1.,1.]);s.mantle=mantle
        V=target(V0,'caucasian-female-young.target' if sex=='f' else 'caucasian-male-young.target',1.)
        s.V=conv(V);bf=G['body'][...,0];z=s.V[np.unique(bf)][:,2];s.sc=height/(z.max()-z.min());s.zmin=z.min()
        s.top=z.max()
        s.head=[conv(V[_ji(SK['bones'][b]['head'])].mean(0)) for b in B]
        # cuerpo
        u,i=np.unique(bf,return_inverse=True);s.bi=u;s.bF=i.reshape(bf.shape);
        # cabeza lisa sin rasgos: se cambia la del cuerpo por un ovoide
        hb=s.head[BI['head']];hw=WM[u][:,BI['head']];q=s.V[u];hdv=(q[:,2]>s.top-.232)&(np.abs(q[:,0])<.12)&((q[:,2]>s.top-.150)|(q[:,1]<hb[1]-.028));s.bF=s.bF[~hdv[s.bF].any(1)]
        us=np.unique(s.bF);mp=np.full(len(u),-1);mp[us]=np.arange(len(us));s.bF=mp[s.bF];s.bi=u=u[us]
        n1,n2=48,36;a_=np.linspace(0,2*np.pi,n1);b_=np.linspace(-np.pi/2,np.pi/2,n2);AA,BB=np.meshgrid(a_,b_);zz=np.sin(BB);rr=np.cos(BB)*np.where(zz<0,1-.26*zz**2,1.);fr=np.clip(-np.cos(AA),0,1)
        xo=.072*rr*np.sin(AA);yo=np.cos(AA)*rr*np.where(np.cos(AA)<0,.090,.098)-.006*np.exp(-((zz+.18)/.30)**2)*np.clip(fr,0,1)**6;ctop=s.top-.118
        s.hV=np.stack([xo,yo+hb[1]-.008,ctop+zz*.118],-1).reshape(-1,3);i_=np.arange((n2-1)*n1).reshape(n2-1,n1)[:,:-1].ravel();s.hF=np.stack([i_,i_+n1,i_+n1+1,i_+1],-1)[:,::-1]
        s.bS,s.bF2=catmark(len(u),s.bF) if not lod else (sp.identity(len(u),format='csr'),s.bF)
        # ropa: mallas auxiliares piernas/torso/falda
        cf=np.concatenate([G['helper-tights'][...,0],G['helper-skirt'][...,0]]);sk=np.concatenate([np.zeros(len(G['helper-tights']),bool),np.ones(len(G['helper-skirt']),bool)])
        c=s.V[cf].mean(1);zc=(c[:,2]-s.zmin)/(s.top-s.zmin);hip=.52
        keep=np.where(sk,True,zc>hip);cf=cf[keep];s.isk=sk[keep]
        u,i=np.unique(cf,return_inverse=True);s.ci=u;F=i.reshape(cf.shape);s.cS1,F1=catmark(len(u),F);S2,F2=catmark(s.cS1.shape[0],F1) if not lod else (sp.identity(s.cS1.shape[0],format='csr'),F1);s.cS=(S2@s.cS1).tocsr();s.cF=F2
        Rst=s.cS@s.V[u];s.cR=Rst;s.cN=normals(Rst,F2);h=(Rst[:,2]-s.zmin)/(s.top-s.zmin);s.ch=h
        ax=np.abs(Rst[:,0]);s.ang=np.arctan2(Rst[:,0],-Rst[:,1]);
        aw=WM[u][:,[BI[b] for b in B if b.startswith(('upperarm','lowerarm'))]].sum(1);s.aw=np.clip(s.cS@aw,0,1)
        # torso holgado: se suaviza la forma del cuerpo bajo la tela
        m=len(Rst);e=np.unique(np.sort(np.stack([F2,np.roll(F2,-1,1)],-1).reshape(-1,2),1),axis=0);Am=sp.csr_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(m,m));Am=sp.diags(1/np.maximum(np.asarray(Am.sum(1)).ravel(),1))@Am
        o=Rst.copy();fm=((1-s.aw)*sm(.50,.60,h)*(1-sm(.80,.84,h)))[:,None]
        for _ in range(90 if not lod else 60): o=o*(1-fm)+(.3*o+.7*(Am@o))*fm
        s.lv=o-Rst;s.loose=.006*fm[:,0]
        lw=WM[u][:,[BI[b] for b in B if b.startswith('lowerarm')]].sum(1);s.lw=np.clip(s.cS@lw,0,1)
        s.cuv=np.stack([np.where(s.aw>.5,Rst[:,1]*4.,s.ang/(2*np.pi)*3),np.where(s.aw>.5,Rst[:,0]*2.6,h*4.)],-1)
        # velo: rejilla
        nu,nv=120,90;s.nu,s.nv=nu,nv;uu=np.linspace(0,1,nu);vv=np.linspace(0,1,nv);s.UU,s.VV=np.meshgrid(uu,vv)
        i=np.arange((nv-1)*nu).reshape(nv-1,nu)[:,:-1].ravel();s.vF=np.stack([i,i+1,i+nu+1,i+nu],-1);s.vuv=np.stack([s.UU*2.,s.VV*2.],-1).reshape(-1,2)
        s.neck=s.head[BI['neck01']] if 'neck01' in BI else s.head[BI['head']];s.hd=s.head[BI['head']]
        s.cl=(s.hd+np.array([0,0,0]))
    def mats(s,pose):
        M=[]
        for i,b in enumerate(B):
            R_=pose.get(b,np.eye(3));h=s.head[i];m=np.eye(4);m[:3,:3]=R_;m[:3,3]=h-R_@h
            if b=='root' and 'offset' in pose: m[:3,3]+=pose['offset']
            M.append(m if PAR[i]<0 else M[PAR[i]]@m)
        return np.array(M)
    def skin(s,idx,M):
        W=WM[idx];T=np.einsum('vb,bij->vij',W,M[:,:3]);v=s.V[idx];return np.einsum('vij,vj->vi',T[:,:,:3],v)+T[:,:,3]
    def build(s,pose,t=0.,wind=0.,crust=0.,sway=0.):
        """-> dict de partes {nombre:(V,F,UV)} en metros, pies en z=0"""
        M=s.mats(pose);out={}
        def fin(v): return (v-np.array([0,0,s.zmin]))*s.sc*s.sl
        b=s.bS@s.skin(s.bi,M);Hm=M[BI['head']][:3];hv=np.c_[s.hV,np.ones(len(s.hV))]@Hm.T;out['body']=(fin(np.r_[b,hv]),np.r_[s.bF2,s.hF+len(b)],np.r_[(s.bS@s.V[s.bi]),s.hV][:,[0,2]]*1.5)
        c0=s.cS@s.skin(s.ci,M)+s.lv@M[BI['spine01']][:3,:3].T;n=normals(c0,s.cF);h=s.ch;a=s.ang;p=s.ph;aw=s.aw
        low=sm(.62,.05,h)*(1-aw);k=s.robe
        # pliegues verticales con borde afilado
        def ridge(x): return 1-np.abs(np.sin(x))
        fold=(ridge(5*a+p[0]+1.1*np.sin(4*h+p[1])+.5*sway)*.6+ridge(8.5*a+p[2]+1.6*np.sin(3*h+p[3])-.4*sway)*.45+np.sin(21*a+p[4]+5*h)*.10)
        inf=.018+.012*(1-aw)+.030*low*k+.05*low*fold*k
        drape=(ridge(26*h+2*np.sin(2*a+p[5]))*.012+ridge(40*h+3*a+p[6])*.006)*(1-low)*(1-aw)     # arrugas torso
        waist=np.exp(-((h-.605)/.018)**2)*(1-aw);inf=inf+drape-.014*waist
        sleeve=s.lw*aw;tor=sm(.60,.70,h)*(1-aw);xe=np.abs(s.cR[:,0]);x0=abs(s.head[BI['lowerarm01.L']][0]);x1=abs(s.head[BI['wrist.L']][0]);bell=sm(x0-.02,x1,xe)*aw;inf=inf-.004*aw+.004*sleeve+.026*bell+(ridge(34*s.cR[:,0]+p[7])*.006)*aw+.002*tor+s.loose
        c=c0+n*inf[:,None]
        c[:,2]-=bell*.085*np.clip(-n[:,2]+.1,0,1.1)*k
        c[:,2]-=low*.055*k;c[:,:2]=c[:,:2]
        hem=low**2;c[:,0]+=hem*wind*(.10+.05*np.sin(3*a+t*5));c[:,1]+=hem*.03*np.sin(2.3*t+2*a)*(1+abs(wind))
        # ruedo irregular
        c[:,2]=np.maximum(c[:,2],s.zmin+.012+.02*(np.sin(6*a+p[8])*.5+.5))
        out['robe']=(fin(c),s.cF,s.cuv)
        if s.veil:
            out['veil']=(fin(s._veil(M,t,wind)),s.vF,s.vuv)
        return out
    def _veil(s,M,t,wind):
        U,Vv=s.UU,s.VV;p=s.ph;hd=s.hd;zt=s.top+.022;zc=hd[2]+.065;yc=hd[1]+.0
        # v 0..1: coronilla -> media espalda
        zend=s.zmin+(s.top-s.zmin)*.50;L=Vv
        def lerp(xs,ys,x): return np.interp(x,xs,ys)
        op=lerp([0,.150,.175,.30,.42,.55,1],[0.0,0,.72,.95,.50,.30,.50],L);th=np.pi+(U*2-1)*(np.pi-op)     # 0 = frente(-Y)
        z=lerp([0,.05,.12,.22,.33,.42,.50,1],[zt,zt-.012,zt-.055,zc+.005,hd[2]-.035,hd[2]-.105,hd[2]-.165,zend],L)
        rx=lerp([0,.05,.12,.22,.33,.42,.50,.62,1],[0,.060,.093,.104,.098,.130,.232,.285,.330],L);ry=lerp([0,.05,.12,.22,.33,.42,.50,.62,1],[0,.072,.118,.126,.114,.118,.158,.190,.235],L)
        cy=lerp([0,.22,.42,1],[yc-.005,yc-.005,yc+.045,yc+.035],L)
        back=np.clip(-np.cos(th),0,1);side=np.abs(np.sin(th))
        def ridge(x): return 1-np.abs(np.sin(x))
        fa=sm(.18,.75,L);f=(ridge(6*th+p[9]+1.2*L)*.6+ridge(10*th+p[10]-2*L)*.4-.35)*.055*fa+np.sin(23*th+p[11]+6*L)*.005*fa+ridge(17*L+2.5*np.cos(th)+p[12])*.008*sm(.1,.3,L)*(1-sm(.5,.8,L))
        x=np.sin(th)*(rx+f);y=-np.cos(th)*(ry+f)+cy
        z=z-.05*sm(.38,.55,L)*(side**2)*(1-sm(.7,1,L))+ .012*np.sin(5*th+p[13])*L
        P=np.stack([x,y,z],-1).reshape(-1,3);LL=L.ravel()
        P[:,0]+=wind*sm(.45,1,LL)*(.10+.04*np.sin(4*t+th.ravel()*2));P[:,1]+=abs(wind)*sm(.45,1,LL)*.04*np.sin(5*t+2*th.ravel())
        w=(1-sm(.30,.50,LL))[:,None];Ph=np.c_[P,np.ones(len(P))]
        Hm=M[BI['head']][:3];Cm=M[BI['spine01']][:3];return (Ph@Hm.T)*w+(Ph@Cm.T)*(1-w)
def pose_stand(arm=.0,**k):
    """brazos abajo"""
    P={}
    for s,sg in(('L',1),('R',-1)):
        P['upperarm01.'+s]=rot(Y,sg*.62);P['lowerarm01.'+s]=rot(X,-.25)
    P.update(k);return P
def pose_walk(ph,amp=.42,armL=None,armR=None,lean=.05,head=None):
    """ph: fase 0..2pi"""
    P={'offset':np.array([0,0,-.012+.018*np.cos(2*ph)])}
    for s,sg,q in(('L',1,0),('R',-1,np.pi)):
        a=np.sin(ph+q);P['upperleg01.'+s]=rot(X,-(amp*a)+.0);kn=.10+.75*np.clip(np.sin(ph+q+1.9-np.pi*0),0,1)**1.5*amp/.42
        P['lowerleg01.'+s]=rot(X,kn);P['foot.'+s]=rot(X,-.22*np.sin(ph+q-.3)*amp/.42-kn*.25)
        P['upperarm01.'+s]=rot(X,.38*a*amp/.42)@rot(Y,sg*.60);P['lowerarm01.'+s]=rot(X,-.35-.15*a)
    P['spine03']=rot(X,lean)@rot(Z,.06*np.sin(ph))
    if head is not None: P['head']=head
    if armL is not None: P['upperarm01.L'],P['lowerarm01.L']=armL
    if armR is not None: P['upperarm01.R'],P['lowerarm01.R']=armR
    return P
