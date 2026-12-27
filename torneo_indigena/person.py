from human import *
import json
from scipy.spatial import cKDTree
BASES={}
def base(g,race,**kw): 
    k=(g,str(race),str(kw))
    if k not in BASES: BASES[k]=Base(g,race,height={'female':1.62,'male':1.76}[g],**kw)
    return BASES[k]
TEX='/tmp/w/gen/'; os.makedirs(TEX,exist_ok=True)
def skinmat(col,lip):
    if col in MATS: return col
    n=f'skin_{col[1:]}_{lip[1:]}'
    if n not in MATS:
        L=cv2.resize(cv2.imread(D+'textures/mpfb_lips.jpg',0),(1024,1024)).astype(float)/255
        c=hexc(col); im=np.ones((1024,1024,3))*c
        rg=np.random.RandomState(1); im*=1+.025*cv2.GaussianBlur(rg.randn(1024,1024),(0,0),6)[...,None]*4
        im=im*(1-L[...,None]*.85)+hexc(lip)*L[...,None]*.85
        cv2.imwrite(TEX+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,TEX+n+'.png',.55)
    return n
def rotax(ax,a):
    ax=nz(ax); c,s=np.cos(a),np.sin(a); x,y,z=ax
    return np.array([[c+x*x*(1-c),x*y*(1-c)-z*s,x*z*(1-c)+y*s],[y*x*(1-c)+z*s,c+y*y*(1-c),y*z*(1-c)-x*s],[z*x*(1-c)-y*s,z*y*(1-c)+x*s,c+z*z*(1-c)]])
def eul(rx=0,ry=0,rz=0): return (R('z',rz)@R('y',ry)@R('x',rx))[:3,:3]
def frame(d,n):
    d=nz(d); n=nz(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def ik(S_,H,L1,L2,pole):
    d=H-S_; D_=np.linalg.norm(d); m=(L1+L2)*.995
    if D_>m: H=S_+d*m/D_; d=H-S_; D_=m
    D_=max(D_,abs(L1-L2)+.02); u=nz(d); p=nz(pole-u*(pole@u))
    a=(L1*L1-L2*L2+D_*D_)/(2*D_); h=np.sqrt(max(L1*L1-a*a,0)); E_=S_+u*a+p*h
    return E_,S_+u*D_
FACE_B=[b for b in BN]
def wsum(*bs): return sum(W[:,BI[b]] for b in BN if any(b.startswith(q) for q in bs))
TW=dict(arm=wsum('upperarm','lowerarm'),fore=wsum('lowerarm'),hand=wsum('hand','index','middle','ring','pinky','thumb'),leg=wsum('thigh','calf'),calf=wsum('calf'),foot=wsum('foot','ball'),head=wsum('head'),neck=wsum('neck'),torso=wsum('spine','clavicle'),pelvis=wsum('pelvis'))
def clip(f,d):
    """recorta caras por campo d>=0 -> (poligonos como (a,b,t)) ; devuelve verts nuevos (a,b,t) y caras"""
    key={};VA=[];out=[]
    def vid(a,b,t):
        k=(a,b) if a<=b else (b,a); 
        if k not in key: key[k]=len(VA); VA.append((a,b,t))
        return key[k]
    dn=np.where(f>=0,d[f],9); full=(dn>=0).all(1); anyp=((dn>0)&(f>=0)).any(1)
    for q in f[full]: 
        l=[vid(a,a,0) for a in q if a>=0]; out.append(l+[-1]*(4-len(l)))
    for q in f[anyp&~full]:
        q=[a for a in q if a>=0]; p=[]
        for i,a in enumerate(q):
            b=q[(i+1)%len(q)]
            if d[a]>=0: p.append(vid(a,a,0))
            if (d[a]>=0)!=(d[b]>=0): p.append(vid(a,b,d[a]/(d[a]-d[b])))
        if len(p)>=3:
            out.append((p[:4]+[-1]*4)[:4])
            if len(p)==5: out.append([p[0],p[3],p[4],-1])
            if len(p)==6: out.append([p[0],p[3],p[4],p[5]])
    VA=np.array(VA).reshape(-1,3); return VA[:,0].astype(int),VA[:,1].astype(int),VA[:,2:3],np.array(out,int).reshape(-1,4)
MH='/home/user/w/mh/package/public/data/proxies/'; PX={}
def load_proxy(path):
    if path in PX: return PX[path]
    n=path.split('/')[-1]; d=json.load(open(f'{MH}{path}/{n}.json')); f=d['faces']; i=0; Fv=[];Fu=[]; nu=len(d['uvs'])
    while i<len(f):
        t=f[i]; i+=1; k=4 if t&1 else 3; v=f[i:i+k]; i+=k; u=[0]*k
        if t&2: i+=1
        if t&4: i+=nu
        if t&8:
            u=f[i:i+k]; i+=k*nu
        if t&16: i+=1
        if t&32: i+=k
        if t&64: i+=1
        if t&128: i+=k
        Fv.append(list(v)+[-1]*(4-k)); Fu.append(list(u)+[0]*(4-k))
    ri=np.array(d['ref_vIdxs']).reshape(-1,3); w=np.array(d['weights'],float).reshape(-1,3); of=np.array(d['offsets'],float).reshape(-1,3)
    PX[path]=((ri,w,of),None,np.array(Fv),np.array(d['uvs'][0]).reshape(-1,2),np.array(Fu)); return PX[path]
class Person:
    """spec: g, race, skin, lip, hair, hairc, pieces=[(zona,offset,mat)], acc=fn(self)->[(MB,hueso)], skirt=dict"""
    def __init__(s,name,g='female',race='caucasian',skin='#b07850',lip='#a03038',hair='bun',hairc='#17100c',top=None,bottom=None,shoe='#181210',skirt=None,acc=None,extra=None,bare=False,sleeve=1.0,scale=1.0,body=None,brow=True):
        s.B=B=base(g,race,**(body or {})); s.name=name; s.g=g; s.scale=scale
        mb=s.mb=MB(); s.wt=[]; s.kids=[]; P,N=B.P,B.N; body=grp('body'); tight=grp('helper-tights')
        FB=F0[body[F0[:,0]]]; FTB=FT0[body[F0[:,0]]]
        z=P[:,2]
        # --- zonas de ropa por t a lo largo del brazo/pierna
        def along(a,b):
            A=B.head[a];Bq=B.head[b]; d=Bq-A; return ((P-A)@d)/(d@d)
        s.arm_t=np.where(P[:,0]>0,along('upperarm_l','lowerarm_l'),along('upperarm_r','lowerarm_r'))
        s.fore_t=np.where(P[:,0]>0,along('lowerarm_l','hand_l'),along('lowerarm_r','hand_r'))
        reach=np.where(TW['arm']+TW['hand']<.5,0,np.where(s.fore_t>0,1+s.fore_t,np.clip(s.arm_t,0,1)))
        hidden=np.zeros(len(P),bool)
        topz=dict(crew=1.0,scoop=.0)
        if top:
            mat,off,sl,neckz,botz=top  # sl: 0..2 largo de manga; neckz fraccion
            nz_=B.head['neck_01'][2]+neckz; wz=B.head['pelvis'][2]+botz
            d=np.minimum(np.minimum(nz_-z+(.10*np.clip(np.abs(P[:,0])/.12,0,1)**2 if neckz<-.03 and sl>0 else 0),z-wz),(sl-reach)*.24); d[(TW['leg']>.6)&(TW['arm']>.1)]=-1
            s.shell(tight,d,off,mat); 
            hidden|=(z<nz_-.02)&(z>wz-.02)&(reach<=sl-.12)&(TW['leg']<.6)&(TW['head']<.05)
        for e in extra or []:
            d=np.minimum(np.minimum(B.head['neck_01'][2]+e.get('neck',-.02)-z,z-B.head['pelvis'][2]-e.get('bot',0)),(e.get('sl',.12)-reach)*.24); d[(TW['leg']>.6)&(TW['arm']>.1)]=-1
            if e.get('open'): d=np.minimum(d,np.where(N[:,1]<.35,np.abs(P[:,0])-e['open']*np.interp(z,[.9,1.45],[e.get('spread',1.2),.6]),1))
            s.shell(tight,d,e.get('off',.022),e['mat'])
        if bottom:
            mat,off,ln,fl=bottom   # ln: altura del ruedo (m); fl: vuelo
            wz=B.head['pelvis'][2]+.13
            cond=np.minimum(wz-z,z-ln); cond[TW['arm']+TW['hand']>.2]=-1
            t=np.clip((B.head['calf_l'][2]+.1-z)/(B.head['calf_l'][2]),0,1)
            s.shell(tight,cond,off+fl*t,mat,cloth=.004)
            hidden|=(z<wz-.03)&(z>ln+.04)&(TW['arm']+TW['hand']<.1)
        for k_ in ([skirt] if isinstance(skirt,dict) else skirt or []):
            zt=B.head['pelvis'][2]+k_.get('waist',.13); hidden|=(z<zt-.045)&(z>zt-k_.get('length',.92)+.07)&(TW['arm']+TW['hand']<.1)
        # --- cuerpo
        keep=~np.all(np.where(FB>=0,hidden[FB],True),axis=1)
        foot=(TW['foot'][FB[:,0]]>.5)|(z[FB].min(1)<.085)
        hf=s.hairmask(hair)
        s.sk=skinmat(skin,lip)
        s.sub(FB[keep&~foot],P,s.sk,FTB[keep&~foot])
        if shoe: s.shoes(shoe)
        else: s.sub(FB[foot&keep],P,s.sk,FTB[foot&keep])
        # ojos con textura y pestanas
        s.proxy('eyes/Low-Poly',tex='brown_eye.png',mat='ojo')
        for e in ('helper-l-eyelashes-1','helper-r-eyelashes-1'):
            m=grp(e); s.sub(F0[m[F0[:,0]]],P,'#120c0a')
        if brow: s.proxy('eyebrows/eyebrow001',mat='ceja',tint=.35)
        # --- pelo
        if hf is not None:
            va,vb,vt,g=clip(FB[TW['head'][FB[:,0]]+TW['neck'][FB[:,0]]>.5],hf); th=.002+(.022 if s.g=='female' else .014)*sm(s.hd,0,.8)+.0022*np.sin(P[:,0]*260+P[:,1]*90)*s.hd
            Q=P+N*th[:,None]; s.mb.add(Q[va]*(1-vt)+Q[vb]*vt,g,hairc,None,True); s.wt.append(W[va]*(1-vt)+W[vb]*vt)
        s.hairacc(hair,hairc)
        if acc: acc(s)
        s.skirt=None
        s.V=np.concatenate(mb.v); s.W=np.concatenate(s.wt).astype(np.float32); s.Vh=np.c_[s.V,np.ones(len(s.V))].astype(np.float32)
        V,F,UV,Mi,Sm=mb.arrays(); s.obj=mkobj(name,V,F,UV,Mi,Sm,mb.mats)
        s.skirts=[]
        for k_ in ([skirt] if isinstance(skirt,dict) else skirt or []): s.skirts.append(Skirt(s,**k_))
        s.lens(); s.objs=[s.obj]+[k_.obj for k_ in s.skirts]
    def shoes(s,mat):
        B=s.B;P=B.P
        for sg,q in ((1,'l'),(-1,'r')):
            i=np.where(grp('body')&(TW['foot']>.4)&(P[:,0]*sg>0)&(P[:,2]<.10))[0]; p=P[i]; y0,y1=p[:,1].min()-.012,p[:,1].max()+.008
            st=np.linspace(0,1,15); G=[]
            for k in st:
                y=y0+(y1-y0)*k; w=p[np.abs(p[:,1]-y)<.022]; cx=(w[:,0].min()+w[:,0].max())/2; rx=(w[:,0].max()-w[:,0].min())/2+.006; top=np.interp(k,[0,.12,.35,.55,.75,1],[.028,.045,.058,.085,.098,.098])
                e=np.interp(k,[0,.05,.14,.8,.94,1],[.12,.55,.95,1,.8,.35]); a=np.linspace(0,2*pi,21)[:-1]; c,s_=np.cos(a),np.sin(a)
                x=cx+rx*e*np.sign(c)*np.abs(c)**.8; z=.004+top*.5+top*.5*np.sign(s_)*np.abs(s_)**.75*(e**.4); G.append(np.stack([x,np.full(20,y),z],-1))
            m=MB(); G=np.array(G); m.grid(G,mat,cv=True); 
            for k,fl in ((0,False),(-1,True)):
                m.grid(np.stack([G[k],np.repeat(G[k].mean(0)[None],20,0)],0),mat,cv=True,flip=not fl)
            s.mb.join(m); V=np.concatenate(m.v); w=np.zeros((m.n,len(BN))); by=B.head['ball_'+q][1]; t=sm(V[:,1],by+.02,by-.02); w[:,BI['ball_'+q]]=t; w[:,BI['foot_'+q]]=1-t; s.wt.append(w)
    def hairmask(s,hair):
        if hair in (None,'none'): return None
        P=s.B.P; h=s.B.head['head']; ez=P[grp('helper-l-eye')].mean(0); top=P[grp('body'),2].max(); H=top-ez[2]
        u=(P[:,2]-ez[2])/H; v=(P[:,1]-ez[1])/H   # v: 0 ojos -> atras
        # linea del pelo: frente alta, patilla delante de la oreja, nuca
        line=np.interp(v,[-.3,.25,.55,.8,1.05,1.6],[.60,.50,.12,-.02,-.55,-.62] if s.g=='female' else [.62,.55,.16,.02,-.40,-.48])
        d=u-line; m=(d>0)&(TW['head']+TW['neck']>.5)
        ear=(np.abs(P[:,0])>.071*(1 if s.g=='female' else 1.05))&(u>-.55)&(u<.12)&(v>.55)&(v<1.0)
        s.hd=np.clip(d/.45,0,1); d=d.copy(); d[ear]=-.02; d[TW['head']+TW['neck']<.5]=-1; return d
    def hairacc(s,hair,c):
        B=s.B; P=B.P; top=P[grp('body'),2].max(); h=B.head['head']; bz=np.array([0,h[1]+.10,top-.075]); m=MB()
        if hair=='bun': m.sph((.047,.04,.045),c,T(0,bz[1]+.02,bz[2]-.045),12,.05,2)
        if hair=='highbun': m.sph((.045,.045,.04),c,T(0,h[1]+.035,top+.02),12,.05,3)
        if hair in('braid','braids'):
            for x in ((0,) if hair=='braid' else (-.055,.055)):
                L=np.linspace(0,1,40); p=np.c_[x*(1+.35*L)+.004*np.sin(L*40),bz[1]-.005-.03*L+(0 if hair=='braid' else -.10*L),bz[2]-.09-.36*L]
                m.tube(p,.018*(1-.4*L)*(1+.22*np.abs(np.sin(L*32))),c,10); s.rigid_soft(m); m=MB()
        if hair=='long':
            L=np.linspace(0,1,12); a=np.linspace(-1.25,1.25,24)
            G=np.stack([np.stack([.088*np.sin(a)*(1+.18*l)+.004*np.sin(a*14),h[1]+.028+.09*np.cos(a)*(1-.15*l),np.full(24,bz[2]-.02-.30*l)],-1) for l in L],1)
            m.grid(G,c); m.grid(G*[1.0,1,1]-[0,.012,0],c,flip=True); s.rigid_soft(m); m=MB()
        if m.n: s.rigid(m,'head')
    def proxy(s,path,mat=None,tex=None,tint=None,out=0.,gain=1.,cut=None):
        """malla CC0 de MakeHuman (pelo, ojos, cejas) ajustada al cuerpo"""
        V_,w_,F_,U_,FU=load_proxy(path); mat=mat or path.split('/')[-1]
        q=os.path.join(MH,path,'textures'); tx=os.path.join(q,tex or sorted(os.listdir(q))[0])
        if mat not in MATS:
            im=cv2.imread(tx,-1)
            if tint is not None:
                a=im[...,3:] if im.shape[2]==4 else None; g_=im[...,:3].astype(float).mean(2,keepdims=True); g_=g_/max(np.percentile(g_[a[...,0]>128] if a is not None else g_,95),1); c=np.clip(g_*hexc(tint)[::-1]*255 if isinstance(tint,str) else im[...,:3]*tint,0,255); im=np.dstack([c,a]).astype(np.uint8) if a is not None else c.astype(np.uint8)
            cv2.imwrite(TEX+mat+'.png',im); defmat(mat,None,TEX+mat+'.png',.45)
        ri,rw,of=V_; P=s.B.P; X=(P[ri]*rw[...,None]).sum(1)+np.c_[of[:,0],-of[:,2],of[:,1]]*.1
        if out: X=X+nz(X-X.mean(0))*out
        Wv=(W[ri]*rw[...,None]).sum(1); Wv=Wv/(Wv.sum(1,keepdims=True)+1e-9)
        if cut is not None: k=(np.where(F_>=0,X[F_][...,2],9).min(1)>cut); F_=F_[k]; FU=FU[k]
        key=F_.astype(np.int64)*1000000+FU; ok=F_>=0; u,i=np.unique(key[ok],return_inverse=True); g=np.full(F_.shape,-1); g[ok]=i
        s.mb.add(X[u//1000000],g,mat,U_[u%1000000],True); s.wt.append(Wv[u//1000000]); return X
    def sub(s,f,P,mat,ft=None):
        if len(f)==0: return
        if ft is None:
            u,i=np.unique(f[f>=0],return_inverse=True); g=np.full(f.shape,-1); g[f>=0]=i; s.mb.add(P[u],g,mat,None,True); s.wt.append(W[u])
        else:
            key=f.astype(np.int64)*100000+ft; ok=f>=0; u,i=np.unique(key[ok],return_inverse=True); g=np.full(f.shape,-1); g[ok]=i
            s.mb.add(P[u//100000],g,mat,VT[u%100000],True); s.wt.append(W[u//100000])
    def shell(s,src,cond,off,mat,flare=0,cloth=0.0,sl=9,uv=None):
        B=s.B; f=F0[src[F0[:,0]]]; va,vb,vt,g=clip(f,cond)
        o=off if np.ndim(off) else np.full(len(B.P),off)
        P=B.P+B.N*o[:,None]
        if cloth: P=P+B.N*(cloth*np.sin(B.P[:,2]*70+4*np.sin(B.P[:,0]*30)))[:,None]
        q=B.P[va]; a=np.arctan2(q[:,0],-q[:,1]); s.mb.add(P[va]*(1-vt)+P[vb]*vt,g,mat,np.c_[a/pi*1.5,q[:,2]*2.2] if uv is None else uv(q*(1-vt)+B.P[vb]*vt),True); s.wt.append(W[va]*(1-vt)+W[vb]*vt)
    def rigid(s,m,bone):
        s.mb.join(m); w=np.zeros((m.n,len(BN))); w[:,BI[bone]]=1; s.wt.append(w)
    def rigid_soft(s,m):
        """cuelga de cabeza y sigue al pecho hacia abajo"""
        s.mb.join(m); V=np.concatenate(m.v); hz=s.B.head['head'][2]; t=np.clip((hz+.0-V[:,2])/.22,0,1)
        w=np.zeros((m.n,len(BN))); w[:,BI['head']]=1-t; w[:,BI['spine_03']]=t; s.wt.append(w)
    def near(s,m,k=6,src=None):
        """prenda suelta: hereda pesos de la piel cercana"""
        s.mb.join(m); V=np.concatenate(m.v); g=grp('body')&(TW['hand']+TW['head']<.3); ix=np.where(g)[0]; kd=cKDTree(s.B.P[ix]); d,i=kd.query(V,k=k)
        w=1/(d+.01); w/=w.sum(1,keepdims=True); s.wt.append((W[ix[i]]*w[...,None]).sum(1))
    def ruffle(s,z0,z1,rx,ry,mat,out=.05,yo=-.005,folds=22,amp=.012,open_=0,nh=6,top=None):
        """volante de hombros"""
        a=np.linspace(0,2*pi,121)[:-1]; m=MB(); hs=np.linspace(0,1,nh)
        G=np.stack([np.stack([(rx+out*h+amp*h*np.sin(a*folds))*np.sin(a),yo-(ry+out*h+amp*h*np.sin(a*folds))*np.cos(a),np.full(120,z0+(z1-z0)*h)-.03*np.cos(a)*1],-1) for h in hs],1)
        m.grid(G,mat,cu=True,flip=False,uvs=(8,1)); s.near(m,10)
    def lens(s):
        B=s.B; H=B.head; s.L={}
        for q in 'lr':
            s.L['a1'+q]=np.linalg.norm(H['lowerarm_'+q]-H['upperarm_'+q]); s.L['a2'+q]=np.linalg.norm(H['hand_'+q]-H['lowerarm_'+q])
            s.L['l1'+q]=np.linalg.norm(H['calf_'+q]-H['thigh_'+q]); s.L['l2'+q]=np.linalg.norm(H['foot_'+q]-H['calf_'+q])
    def solve(s,p):
        """p: pose -> matrices por hueso (mundo). claves: pos(z=altura pelvis extra), yaw, pel(rx,ry,rz), spine, head, hand_l/r (mundo), pole, foot"""
        B=s.B; H=B.head; Rb={};X={}
        yaw=R('z',p.get('yaw',0))[:3,:3]; Y=yaw
        pr=p.get('pel',(0,0,0)); Rp=Y@eul(*pr); root=np.asarray(p['pos'],float); pz=H['pelvis'][2]
        X['pelvis']=root+[0,0,pz+p.get('dz',0)]; Rb['pelvis']=Rp
        sp=np.array(p.get('spine',(0,0,0)),float)/3
        prev='pelvis'
        for b in ('spine_01','spine_02','spine_03'):
            Rb[b]=Rb[prev]@eul(*sp); X[b]=X[prev]+Rb[prev]@(H[b]-H[prev]); prev=b
        hd=np.array(p.get('head',(0,0,0)),float)
        Rb['neck_01']=Rb['spine_03']@eul(*(hd*.4)); X['neck_01']=X['spine_03']+Rb['spine_03']@(H['neck_01']-H['spine_03'])
        Rb['head']=Rb['neck_01']@eul(*(hd*.6)); X['head']=X['neck_01']+Rb['neck_01']@(H['head']-H['neck_01'])
        chest=lambda q:X['spine_03']+Rb['spine_03']@(np.asarray(q)-H['spine_03'])
        for q,sg in (('l',1),('r',-1)):
            cl='clavicle_'+q; ua='upperarm_'+q; la='lowerarm_'+q; ha='hand_'+q
            tgt_=np.asarray(p['hand_'+q],float) if p.get('hand_'+q) is not None else chest([sg*.30,-.05,.95])
            el=np.clip((tgt_[2]-(X['spine_03']+Rb['spine_03']@(H[ua]-H['spine_03']))[2])/.6,0,1)
            Rb[cl]=Rb['spine_03']@eul(0,-sg*20*el,0); X[cl]=chest(H[cl]); X[ua]=X[cl]+Rb[cl]@(H[ua]-H[cl])
            pole=Rb['spine_03']@np.asarray(p.get('pole_'+q,(sg*.5,.6,-.6)),float)
            gp=p['grip'](s,q,chest,Rb['spine_03'],X) if p.get('grip') is not None else None   # combate: (palma, eje del arma) en mundo
            if gp is not None:
                Pt,da=gp; k0=nz(H['middle_01_'+q]-H[ha]); a0=H['index_01_'+q]-H['pinky_01_'+q]; a0=nz(a0-k0*(a0@k0)); pn0=nz(np.cross(H['index_01_'+q]-H[ha],H['pinky_01_'+q]-H[ha]))*(1 if q=='l' else -1); of=(H['middle_01_'+q]*.55+H['index_01_'+q]*.45-H[ha])*.93+pn0*.030; B0=np.stack([k0,a0,np.cross(k0,a0)],1); tgt_=Pt-nz(Pt-X[ua])*.08
                for _ in range(5):
                    E_,Hn=ik(X[ua],tgt_,s.L['a1'+q],s.L['a2'+q],pole); f_=nz(Hn-E_); a_=nz(da-f_*(da@f_)*.55); k_=f_-a_*(a_@f_); k_=nz(k_); Rh=np.stack([k_,a_,np.cross(k_,a_)],1)@B0.T; tgt_=tgt_*.3+(Pt-Rh@of)*.7
            E_,Hn=ik(X[ua],tgt_,s.L['a1'+q],s.L['a2'+q],pole)
            back=np.array([0,1.,0.]); d1r=H[la]-H[ua]; d2r=H[ha]-H[la]; nr=np.cross(d1r,back)
            d1=E_-X[ua]; d2=Hn-E_; n=np.cross(d1,d2); n=n if np.linalg.norm(n)>1e-5 else np.cross(pole,d1)*-1
            # normal coherente con el codo: el codo apunta a pole
            n=np.cross(d1,pole); 
            Rb[ua]=frame(d1,n)@frame(d1r,nr).T
            n2r=nr; Rb[la]=frame(d2,n)@frame(d2r,n2r).T; X[la]=E_
            tw=p.get('twist_'+q,0); 
            if tw: Rb[la]=rotax(d2,radians(tw)*.45)@Rb[la]
            hr=rotax(d2,radians(tw)*.55)@Rb[la]
            fx=p.get('flex_'+q,0)
            if p.get('hdir_'+q) is not None:
                cur=nz(hr@(H['middle_01_'+q]-H[ha])); want=nz(p['hdir_'+q]); ax=np.cross(cur,want); an=np.arccos(np.clip(cur@want,-1,1)); an=min(an,1.35)
                if an>1e-3: hr=rotax(ax,an)@hr
            if gp is not None:   # hombro: giro repartido para no estrangular la piel
                b0=Rb[cl]@d1r; ax=np.cross(b0,d1); sn=np.linalg.norm(ax); Sw=(rotax(ax,np.arctan2(sn,b0@d1)) if sn>1e-6 else np.eye(3))@Rb[cl]; Rq=Rb[ua]@Sw.T; an=np.arctan2(np.array([Rq[2,1]-Rq[1,2],Rq[0,2]-Rq[2,0],Rq[1,0]-Rq[0,1]])@nz(d1)/2,(np.trace(Rq)-1)/2); Rb[ua]=rotax(d1,np.clip(an,-2.2,2.2)*.45)@Sw; s.ro_=getattr(s,'ro_',{}); s.ro_[q]=an
            if gp is not None:   # el giro de la muneca se reparte con el antebrazo
                v=Rb[la]@a0; v=v-d2*(v@d2)/(d2@d2); w=Rh@a0; w=w-d2*(w@d2)/(d2@d2); an=np.arctan2(np.cross(v,w)@nz(d2),v@w); Rb[la]=rotax(d2,an*.5)@Rb[la]; hr=Rh; s.tw_=getattr(s,'tw_',{}); s.tw_[q]=an
            Rb[ha]=hr; X[ha]=Hn
            pn=np.cross(H['index_01_'+q]-H[ha],H['pinky_01_'+q]-H[ha])*sg   # normal de palma
            cu=p.get('curl_'+q,30)
            for fg in ('index','middle','ring','pinky','thumb'):
                pv=ha
                for k_ in ('01','02','03'):
                    b=f'{fg}_{k_}_{q}'; d=B.tail[b]-H[b]; ax=np.cross(d,pn); an=radians(cu if fg!='thumb' else cu*.35)
                    Rb[b]=Rb[pv]@rotax(ax,-an if False else an*s.csg(q)); X[b]=X[pv]+Rb[pv]@(H[b]-H[pv]); pv=b
            th='thigh_'+q; ca='calf_'+q; fo='foot_'+q; ba='ball_'+q
            X[th]=X['pelvis']+Rb['pelvis']@(H[th]-H['pelvis'])
            ft=np.asarray(p['foot_'+q],float); fy,fp=p.get('fyaw_'+q,p.get('yaw',0)),p.get('fpitch_'+q,0)
            Rf=(R('z',fy)@R('x',fp))[:3,:3]; 
            ank=ft+Rf@(H[fo]*[0,1,1]-[0,H[ba][1],0])+[0,0,0]   # ft = apoyo de la punta
            fwd=(R('z',fy*.5+p.get('yaw',0)*.5 if abs(fy-p.get('yaw',0))<180 else fy)[:3,:3])@np.array([sg*.18,-1,0])
            if p.get('legR') is not None: fwd=p['legR']@np.array([sg*.18,-1,0])
            if p.get('Rf_'+q) is not None: Rf=p['Rf_'+q]; ank=p['ank_'+q]
            K,An=ik(X[th],ank,s.L['l1'+q],s.L['l2'+q],fwd)
            d1r=H[ca]-H[th]; d2r=H[fo]-H[ca]; fr=np.array([0,-1.,0]); nr=np.cross(d1r,fr); n=np.cross(K-X[th],fwd)
            Rb[th]=frame(K-X[th],n)@frame(d1r,nr).T; Rb[ca]=frame(An-K,n)@frame(d2r,nr).T; X[ca]=K; X[fo]=An
            Rb[fo]=Rf; X[ba]=An+Rf@(H[ba]-H[fo]); Rb[ba]=Rf if p.get('Rf_'+q) is not None else (R('z',fy)@R('x',fp*.12))[:3,:3]
        Rb['Root']=Y; X['Root']=root+Y@H['Root']
        M=np.zeros((len(BN),3,4),np.float32)
        for b,i in BI.items(): M[i,:,:3]=Rb[b]; M[i,:,3]=X[b]-Rb[b]@H[b]
        s.Rb,s.X=Rb,X; return M
    def csg(s,q): return s._c.get(q,1) if hasattr(s,'_c') else 1
    def update(s,posefn,t,Mw=None):
        p=posefn(t); M=s.solve(p); s.pose=p
        A=(s.W@M.reshape(len(BN),12)).reshape(-1,3,4); v=np.einsum('nij,nj->ni',A,s.Vh)
        if s.scale!=1: pass
        s.obj.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.obj.data.update()
        for k in s.skirts: k.update(posefn,t,p)
class Skirt:
    """falda con vuelo, pliegues, inercia y manos que la levantan. bands=[(h0,h1,mat)]"""
    def __init__(s,per,r=.45,length=.92,folds=14,amp=.03,bands=None,mat='#ffffff',waist=.13,lag=.16,off=.012,hold=None,nt=144,nh=26,ruf=0.0,bell=1.0,uvs=(6,1)):
        s.p=per; s.r=r; s.len=length; s.folds=folds; s.amp=amp; s.lag=lag; s.hold=hold; s.nt,s.nh=nt,nh; s.wz=waist; s.ruf=ruf; s.bell=bell
        B=per.B; z=B.head['pelvis'][2]+waist; body=grp('helper-tights'); P=B.P[body]; Wt=TW['arm'][body]+TW['hand'][body]
        q=P[(abs(P[:,2]-z)<.025)&(Wt<.1)]; s.rx=abs(q[:,0]).max()+off; s.ry0,s.ry1=q[:,1].min()-off,q[:,1].max()+off
        q=P[(P[:,2]<z-.06)&(P[:,2]>z-.30)&(Wt<.1)]; s.hx=abs(q[:,0]).max()+off+.012; s.hy=max(abs(q[:,1].min()),abs(q[:,1].max()))+off+.012
        s.a=np.linspace(0,2*pi,nt+1)[:-1]; s.h=np.linspace(0,1,nh); s.z0=z
        bands=bands or [(0,1,mat)]; m=MB(); i=np.arange(nt*nh).reshape(nt,nh); j=np.roll(i,-1,0)
        f=np.stack([i[:,:-1],i[:,1:],j[:,1:],j[:,:-1]],-1); hm=(s.h[:-1]+s.h[1:])/2
        u=np.zeros((nt,nh,2)); u[...,0]=(s.a/(2*pi)*uvs[0])[:,None]; u[...,1]=(1-s.h)[None]*uvs[1]
        mats=[];Mi=np.zeros((nt,nh-1),int)
        for h0,h1,mm in bands:
            if mm not in mats: mats.append(mm)
            Mi[:,(hm>=h0)&(hm<h1)]=mats.index(mm)
        cu=u.reshape(-1,2)[f.reshape(-1,4)]; cu[(s.nt-1)*(nh-1):,2:,0]=uvs[0]
        s.obj=mkobj(per.name+'_falda',np.zeros((nt*nh,3)),f.reshape(-1,4),None,Mi.ravel(),np.ones(f.reshape(-1,4).shape[0],bool),mats,cornerUV=cu)
        s.key=None
    def update(s,fn,t,p):
        a,h=s.a,s.h; nt,nh=s.nt,s.nh; per=s.p; B=per.B
        X=per.X['pelvis']; Rp=per.Rb['pelvis']; wc=X+Rp@(np.array([0,0,s.z0])-B.head['pelvis'])
        if p.get('grip') is not None and s.len<.2: Rp=per.Rb['spine_01']; wc=per.X['spine_01']+Rp@(np.array([0,0,s.z0])-B.head['spine_01'])   # el cinturon va con la cintura
        dt=.04; q0=fn(t-dt); w=radians(p.get('yaw',0)-q0.get('yaw',0))/dt; vel=(np.asarray(p['pos'],float)-np.asarray(q0['pos'],float))/dt
        # retraso por altura
        lagt=[fn(t-s.lag*x) for x in (0,.35,.7,1.)]
        yaw=np.interp(h,[0,.35,.7,1],[q.get('yaw',0) for q in lagt]); ps_=np.asarray(p['pos'],float)
        if p.get('grip') is not None:
            for q in lagt: 
                e=np.asarray(q['pos'],float)-ps_; q['pos']=ps_+e*min(1,.13/(np.linalg.norm(e)+1e-6)); q['yaw']=p['yaw']+np.clip(q['yaw']-p['yaw'],-38,38)
            yaw=np.interp(h,[0,.35,.7,1],[q.get('yaw',0) for q in lagt])
        px=np.interp(h,[0,.35,.7,1],[q['pos'][0] for q in lagt]); py=np.interp(h,[0,.35,.7,1],[q['pos'][1] for q in lagt])
        ps=np.asarray(p['pos'],float)
        fl=np.clip(abs(w)/9,0,1)*.085+np.clip(np.linalg.norm(vel)*.03,0,.02)
        fl*=min(1,(s.len/.45)**2); rb=(s.hx+(s.r-s.hx)*.55 if s.len>.2 else s.r)+fl; hh=h**(.72 if s.bell>=1 else 1.0)
        ca,sa=np.sin(a),-np.cos(a)
        hk=.16/s.len; ex=s.rx+(s.hx-s.rx)*sm(h,-.2*hk,hk); ey=np.where(sa[:,None]<0,abs(s.ry0),abs(s.ry1))+(s.hy-np.where(sa[:,None]<0,abs(s.ry0),abs(s.ry1)))*sm(h,-.2*hk,hk)[None]
        ph=t*1.6; A=a[:,None]
        fold=s.amp*(2.7 if s.len>.2 else 1)*(h**.9)[None]*(np.sin(A*s.folds+1.2*np.sin(h*2)[None]+.5*np.sin(ph+3*A))+.35*np.sin(A*(s.folds*2+3)+ph*1.3))
        if s.ruf: fold=fold+s.ruf*sm(h,.72,1)[None]*np.sin(A*46)
        rr=np.clip((rb-s.hx),0,9)*sm(h,.05,1.15)[None]**(.8)
        x=(ex[None]+rr+fold)*ca[:,None]; y=(ey+rr+fold)*sa[:,None]
        drop=np.sqrt(np.maximum(s.len**2-(rb-s.hx)**2*.55,(s.len*.9)**2)); zz=-h*drop+ .02*np.sin(A*3+t*5)*h[None]**2
        zz=np.broadcast_to(zz,(nt,nh))
        cy,sy=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
        loc=np.stack([x*cy-y*sy+px-ps[0],x*sy+y*cy+py-ps[1],zz],-1)
        # cintura sigue la pelvis; abajo cuelga vertical
        Y=R('z',p.get('yaw',0))[:3,:3]; rel=Rp@Y.T; k=(1-sm(h,0,.5))[None,:,None]; ro=float(np.clip(p.get('roll',0),0,1)); k=k*(1-ro)+ro if s.len>.2 else k*0+1
        v=wc+loc@rel.T*k+loc*(1-k)
        if ro>.01 and s.len>.2:   # al rodar la falda envuelve los muslos
            dl=[Rp.T@nz(per.X['calf_'+q]-per.X['thigh_'+q]) for q in 'lr']; dm=nz(dl[0]+dl[1]); th=np.arctan2(-dm[1],-dm[2]); an=th*sm(h,.02,.42); ds=-zz.mean(0); cy_=np.r_[0,np.cumsum(-np.sin((an[1:]+an[:-1])/2)*np.diff(ds))]; cz_=np.r_[0,np.cumsum(-np.cos((an[1:]+an[:-1])/2)*np.diff(ds))]; yy_=y*.80; L_=np.stack([np.broadcast_to(x,(nt,nh)),cy_[None]+yy_*np.cos(an)[None],cz_[None]-yy_*np.sin(an)[None]],-1); v2=wc+L_@Rp.T; v=v*(1-ro)+v2*ro
        # rodillas empujan la tela
        for q in 'lr':
            for J in (per.X['calf_'+q],per.X['calf_'+q]*.5+per.X['thigh_'+q]*.5,per.X['calf_'+q]*.5+per.X['foot_'+q]*.5):
                d=v[...,:2]-J[:2]; dz=(v[...,2]-J[2])/.22; g=np.exp(-dz*dz)*(sm(h,-.02,.13)[None] if s.len>.2 else 0); out=nz(v[...,:2]-wc[:2]); 
                pr=((J[:2]-wc[:2])*out).sum(-1)+(.112 if p.get('grip') is not None else .095); cur=((v[...,:2]-wc[:2])*out).sum(-1); lat=np.exp(-((d-out*(d*out).sum(-1,keepdims=True))**2).sum(-1)/.02)
                v[...,:2]+=out*(np.maximum(pr-cur,0)*g*lat)[...,None]
        if p.get('grip') is not None:   # la tela nunca atraviesa los muslos ni las piernas
            for q in 'lr':
                for A_,B_,r0,r1 in ((per.X['thigh_'+q],per.X['calf_'+q],.112,.088),(per.X['calf_'+q],per.X['foot_'+q],.085,.065)):
                    ab=B_-A_; u_=np.clip(((v-A_)@ab)/(ab@ab),0,1)[...,None]; d=v-A_-ab*u_; n_=np.linalg.norm(d,axis=-1,keepdims=True)+1e-6; rr_=r0+(r1-r0)*u_; v=v+d/n_*np.maximum(rr_+(.034 if per.name=='mapuche' else 0)-n_,0)*(h>.06)[None,:,None]*(s.len>.2)
        if s.hold:
            for q,(ang,hh_) in s.hold.items():
                if p.get('hold_'+q,1)<=0: continue
                H=per.X['hand_'+q]+per.Rb['hand_'+q]@(B.head['middle_01_'+q]-B.head['hand_'+q])*1.1
                ai=int(round(ang/360*nt))%nt; hi=int(hh_*(nh-1)); d=H-v[ai,hi]
                da=np.abs((a-a[ai]+pi)%(2*pi)-pi)[:,None]; 
                g=np.exp(-(da/.62)**2)*np.interp(h,[0,hh_,1],[0,1,.86])[None]**1.25*p.get('hold_'+q,1)
                v=v+d*g[...,None]
        v[...,2]=np.maximum(v[...,2],.015+ps[2])
        s.obj.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.obj.data.update()
defmat('eyew','#e8e4dc',rough=.2); defmat('iris','#1c0f0a',rough=.1)
