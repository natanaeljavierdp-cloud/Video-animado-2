"""Pelo hebra a hebra: nace del cuero cabelludo, cae con gravedad, choca con cabeza y hombros y sigue el movimiento"""
from person import *
from scipy.spatial import cKDTree
class Pelo:
    def __init__(s,per,L=.42,n=8000,np_=15,flequillo=.0,cinta=None,col=(.012,.008,.006),barba=False,vol=.016,ancho=.00042,seed=1,rizo=.0012,raya=True,corto=False,tapa=None):
        B=per.B; s.per=per; rg=np.random.RandomState(seed); P,N=B.P,B.N; ez=P[grp('helper-l-eye')].mean(0); body=grp('body'); h=B.head['head']; top=P[body&(TW['head']>.5),2].max(); H=top-ez[2]
        if barba:
            jw=B.tail.get('head',h); my=ez[2]-.062; ax=np.abs(P[:,0]); d=np.minimum(np.minimum(my+.012+.55*np.clip(ax-.018,0,1)-P[:,2],ez[1]+.085-P[:,1]),P[:,2]-(ez[2]-.135)); d[((ax<.027)&(np.abs(P[:,2]-my+.006)<.0085))|(TW['head']<.5)|(~body)|(N[:,2]<-.93)]=-1
        else: d=per.hairmask('x'); d=np.where(body,d,-1); 
        f=F0[(d[F0[:,0]]>0)&(d[F0[:,2]]>0)]; f=f[f[:,3]>=0]; a=np.linalg.norm(np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]),axis=1); i=rg.choice(len(f),n,p=a/a.sum()); u,v=rg.rand(n,1),rg.rand(n,1); q=f[i]; bil=lambda X:(X[q[:,0]]*(1-u)+X[q[:,1]]*u)*(1-v)+(X[q[:,3]]*(1-u)+X[q[:,2]]*u)*v
        p=bil(P); nn=nz(bil(N)); s.n,s.k=n,np_; Ls=(L if not barba else L)*rg.uniform(.82,1.04,n); C=np.array([0,h[1]+.012,ez[2]+.03])
        # mechones: hebras vecinas comparten rumbo
        kd0=cKDTree(p); gi=rg.choice(n,n//28,replace=False); mg=gi[cKDTree(p[gi]).query(p)[1]]; jit=rg.normal(0,1,(n,3))*.35+rg.normal(0,1,(n,3))[mg]*.65
        fr=(p[:,1]<ez[1]+.045)&(np.abs(p[:,0])<.075)
        if flequillo: Ls=np.where(fr,np.maximum(p[:,2]-(ez[2]+.012),.0)*1.18+.012+rg.normal(0,.004,n),Ls)
        ix=np.where(body&(TW['hand']+TW['fore']<.2)&(P[:,2]>1.0))[0]; kd=cKDTree(P[ix]); X=[p-nn*.002]; sg=np.sign(p[:,0]+rg.normal(0,.006,n)); 
        if barba: di=nz(nn*.5+[0,-.15,-.8]+jit*.12)
        elif corto: di=nz(nn*.55+np.c_[np.zeros(n),np.full(n,.2),np.full(n,-.5)]+jit*.15)
        else:
            back=np.c_[sg*.55,np.full(n,.35),np.full(n,-.35)]; fw=np.c_[np.sign(p[:,0])*.05,np.full(n,-.9),np.full(n,-.35)]; di=nz(nn*.42+np.where((fr&bool(flequillo))[:,None],fw,back)+jit*.05)
        lay=vol*(.12+.88*rg.rand(n)**1.3)*(1+.35*jit[:,0].clip(-1,1)); st_=Ls/(np_-1)
        for k in range(1,np_):
            y=X[-1]+di*st_[:,None]; t=k/(np_-1); dd,j=kd.query(y,k=3); w=1/(dd+.004); w/=w.sum(1,keepdims=True); c=(P[ix[j]]*w[...,None]).sum(1); m=nz((N[ix[j]]*w[...,None]).sum(1)); e=((y-c)*m).sum(1)
            la=lay*min(1,t*3.2)+.0015
            if cinta is not None: la=np.minimum(la,.004+np.abs(y[:,2]-cinta)*.42)
            pu=np.maximum(la-e,0); near=dd[:,0]<.10; y=y+m*(pu*near)[:,None]
            if not barba and not corto: pl=np.maximum(e-la*1.25,0)*near*(y[:,2]>h[2]+.02)*.6; y=y-m*pl[:,None]
            if not barba and not corto: qf=(y[:,1]<ez[1]+.055)&(y[:,2]<ez[2]+(.030 if flequillo else .05))&(~(fr&bool(flequillo))); mn=np.interp(y[:,2],[ez[2]-.16,ez[2]-.07,ez[2]+.05],[.080,.077,.060]); y[:,0]=np.where(qf&(np.abs(y[:,0])<mn),sg*mn,y[:,0]); y[:,1]=np.where(qf&(y[:,1]<ez[1]+.012),y[:,1]+.012,y[:,1])
            X.append(y); di=nz(nz(y-X[-2])*.55+np.array([0,0,-.62 if not barba else -.35])+jit*.018)
        X=np.stack(X,1); s.t=np.linspace(0,1,np_); ph=rg.uniform(0,6.28,(n,1)); X+=rizo*np.stack([np.sin(s.t*17+ph),np.cos(s.t*14+ph*1.7),0*s.t+0*ph],-1)*s.t[None,:,None]
        if tapa: X=X[(X[:,0,2]<tapa)|(X[:,-1,2]<tapa-.03)]; s.n=len(X)
        s.X=X; V=X.reshape(-1,3); tt=np.clip((h[2]-V[:,2])/.22,0,1)
        w=np.zeros((len(V),len(BN)),np.float32); w[:,BI['head']]=1-tt*(0 if barba else 1); w[:,BI['spine_03']]=tt*(0 if barba else 1); s.W=w; s.Vh=np.c_[V,np.ones(len(V))].astype(np.float32); s.low=(np.clip((ez[2]-.03-V[:,2])/.3,0,1)**1.2)[:,None]
        cu=bpy.data.hair_curves.new(per.name+'_pelo'); cu.add_curves([np_]*s.n); o=s.obj=bpy.data.objects.new(per.name+'_pelo',cu); bpy.context.scene.collection.objects.link(o)
        r=ancho*np.interp(s.t,[0,.1,.75,1],[.8,1,.85,.15])[None]*rg.uniform(.75,1.25,(s.n,1)); at=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',r.astype(np.float32).ravel())
        m=bpy.data.materials.new(per.name+'_pelo'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); b=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); b.model='CHIANG'; b.parametrization='COLOR'; b.inputs['Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=.32; b.inputs['Radial Roughness'].default_value=.4
        if 'Random Color' in b.inputs: b.inputs['Random Color'].default_value=.3
        ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0],ou.inputs[0]); cu.materials.append(m); s.V0=None; s.tp=None
        cu.position_data.foreach_set('vector',V.astype(np.float32).ravel())
    def update(s,t):
        per=s.per; M=np.zeros((2,12),np.float32); H=per.B.head; Q=[]
        for b in ('head','spine_03'): Rb,X=per.Rb[b],per.X[b]; Q.append(np.c_[Rb,X-Rb@H[b]].reshape(-1))
        A=(s.W[:,[BI['head'],BI['spine_03']]]@np.array(Q,np.float32)).reshape(-1,3,4); v=np.einsum('nij,nj->ni',A,s.Vh)
        # inercia: las puntas llegan tarde
        hx=per.X['head'].copy()
        if s.tp is None or not 0<t-s.tp<.2: s.off=np.zeros(3); s.vel=np.zeros(3); s.hp=hx
        else: dt=t-s.tp; a=(hx-s.hp); s.vel=s.vel*exp(-dt*7)-a*3.2-s.off*dt*38; s.off=np.clip(s.off+s.vel*dt*3,-.16,.16); s.hp=hx
        s.tp=t; wv=np.array([.012*sin(t*2.1),.010*sin(t*1.7+1),0]); v=v+s.low*(s.off*[1,1,.3]+wv+.006*np.sin(v[:,[2,0,1]]*22+t*3.3))
        s.obj.data.position_data.foreach_set('vector',v.astype(np.float32).ravel()); s.obj.data.update_tag()
