import numpy as np,json,os,bpy,gzip,lib
from scipy.sparse import csr_matrix
R=lib.A('mh','data')+'/'
_c={}
def _load():
    if _c:return
    V=[];F=[];G=[];g=''
    for l in open(R+'3dobjs/base.obj'):
        if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '):g=l.split()[1]
        elif l.startswith('f '):F.append([int(x.split('/')[0])-1 for x in l.split()[1:]]);G.append(g)
    _c['V']=np.array(V);_c['F']=F;_c['G']=np.array(G)
    b=json.load(open(R+'rigs/standard/rig.default.json'));b=b.get('bones',b);J={}
    for i,g in enumerate(G):
        if g.startswith('joint-'):J.setdefault(g,set()).update(F[i])
    _c['par']={k:(v['parent'] or None) for k,v in b.items()};_c['jo']={}
    for k,v in b.items():
        h=v['head'];_c['jo'][k]=sorted(J[h['cube_name']]) if h['strategy']=='CUBE' else [h['vertex_index']] if h['strategy']=='VERTEX' else list(h['vertex_indices'])
    _c['w']=json.load(open(R+'rigs/standard/weights.default.json'))['weights']
def tgt(n):
    d=np.zeros_like(_c['V'])
    for l in gzip.open(R+'targets/macrodetails/'+n+'.target.gz','rt'):
        if l[0]=='#' or not l.strip():continue
        a=l.split();d[int(a[0])]=[float(x) for x in a[1:4]]
    return d
def rx(a):c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a):c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a):c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
class Human:
    """faces -Y, Z up, metres. outfit: {'top':mat,'legs':mat,'shoes':mat,'skin':mat,'hair':mat|None,'skirt':mat|None}"""
    def __init__(s,targets,outfit,height=1.7,name='hum',puff=.012):
        _load();V=_c['V'].copy()
        for t,k in targets:V+=tgt(t)*k
        V=np.stack([V[:,0],-V[:,2],V[:,1]],1)
        G=_c['G'];body=np.unique(np.concatenate([_c['F'][i] for i in np.where(G=='body')[0]]))
        V[:,2]-=V[body,2].min();V*=height/V[body,2].max();s.h=height
        s.names=[];s.par=[]
        order=[];todo=list(_c['par'])
        while todo:
            for b in list(todo):
                p=_c['par'][b]
                if p is None or p in order:order.append(b);todo.remove(b)
        s.names=order;ix={b:i for i,b in enumerate(order)};s.ix=ix
        s.par=[ix[_c['par'][b]] if _c['par'][b] else -1 for b in order]
        s.head=np.array([V[_c['jo'][b]].mean(0) for b in order])
        r=[];c=[];d=[]
        for b,l in _c['w'].items():
            for vi,w in ([x for x in l if b in ix]):r.append(vi);c.append(ix[b]);d.append(w)
        W=csr_matrix((d,(r,c)),shape=(len(V),len(order)));sm=np.asarray(W.sum(1)).ravel();sm[sm==0]=1
        from scipy.sparse import diags
        W=(diags(1/sm)@W).tocsr()
        dom=np.asarray(W.argmax(1)).ravel()
        def reg(b):
            if b.startswith(('upperleg','lowerleg','pelvis','root')):return 'legs'
            if b.startswith(('foot','toe')):return 'shoes'
            if b.startswith(('spine','clav','should','upperarm','lowerarm','breast')):return 'top'
            return 'skin'
        dr=np.array([reg(b) for b in order])[dom]
        mats=[];mi={};fs=[];fm=[]
        def add(k):
            if k not in mi:mi[k]=len(mats);mats.append(outfit[k])
            return mi[k]
        F=_c['F'];eyf={}
        def snap(zh,regs):
            for i,f in enumerate(F):
                if G[i]!='body':continue
                for a in range(len(f)):
                    p,q=f[a],f[(a+1)%len(f)]
                    if dr[p] in regs and dr[q] in regs and (V[p,2]-zh)*(V[q,2]-zh)<0 and abs(V[p,0])<.13*height:
                        j=p if abs(V[p,2]-zh)<abs(V[q,2]-zh) else q;V[j,2]=zh
        snap(outfit.get('hem',.49)*height,('legs','top'))
        if outfit.get('noshoe'):snap(.095*height,('legs',))
        for g in('helper-l-eye','helper-r-eye'):
            q=np.unique(np.concatenate([F[i] for i in np.where(G==g)[0]]));a,b=V[q,1].min(),V[q,1].max();eyf[g]=a+.13*(b-a)
        for i,f in enumerate(F):
            g=G[i]
            if g=='body':
                rs=dr[f];k='skin' if (rs=='skin').any() else rs[0]
                zc=V[f,2].mean()/height
                if k=='legs' and zc>outfit.get('hem',.49):k='top'
                if k=='top' and outfit.get('noshoe') and zc<outfit['hem'] and abs(V[f,0].mean())<.12*height:k='legs'
                if k in('shoes','legs') and outfit.get('noshoe') and zc<.2:
                    if zc<outfit.get('shoecut',.095):continue
                    k='legs'
                if outfit.get('hood') and k=='skin' and dom[f[0]]!=0:pass
                if outfit.get('skirt') and k in('legs','top') and .10<zc<outfit['hem']:continue
                fs.append(f);fm.append(add(k))
            elif g=='helper-hair' and outfit.get('hair') and V[f,2].min()>outfit.get('hairz',.865)*height:fs.append(f);fm.append(add('hair'))
            elif g in('helper-l-eye','helper-r-eye') and outfit.get('eye'):
                fs.append(f);fm.append(add('iris' if V[f,1].mean()<eyf[g] else 'eye'))
            elif g=='helper-skirt' and outfit.get('skirt'):fs.append(f);fm.append(add('skirt'))
        s.full=V.copy()
        used=np.unique(np.concatenate(fs));re=-np.ones(len(V),int);re[used]=np.arange(len(used))
        s.V=V[used];s.W=W[used];s.F=[[re[j] for j in f] for f in fs]
        nd=dr[used]
        o=lib.mesh(name,s.V,s.F,mats[0],True);[o.data.materials.append(m) for m in mats[1:]];o.data.polygons.foreach_set('material_index',fm)
        s.o=o
        # smooth cloth so anatomy disappears, then puff along normals
        E=np.array([(f[i],f[(i+1)%len(f)]) for f in s.F for i in range(len(f))]);A=csr_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(used),)*2);A.data[:]=1;A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
        q=s.V[:,2]/height;cl=((nd=='top')|(nd=='legs'))&np.isin(used,body);k=(cl*np.where((q>.40)&(q<.80)&(np.abs(s.V[:,0])<.115*height),.9,.35))[:,None]
        bw=np.asarray(W[:,[ix['breast.L'],ix['breast.R']]].sum(1)).ravel()[used];kb=((bw>.02)*.95)[:,None]
        for _ in range(140 if outfit.get('skirt') else 40):s.V=s.V*(1-kb)+(A@s.V)*kb
        for _ in range(outfit.get('smooth',26)):s.V=s.V*(1-k)+(A@s.V)*k
        o.data.vertices.foreach_set('co',s.V.astype(np.float32).ravel());o.data.update()
        n=np.empty(len(used)*3,np.float32);o.data.vertices.foreach_get('normal',n);n=n.reshape(-1,3)
        bodyv=np.isin(used,body)
        p=np.where((nd=='top')|(nd=='legs'),puff,np.where(nd=='shoes',puff*.6,0))*bodyv
        hm=outfit.get('hem',.49);p=np.where(cl,p+puff*1.6*np.exp(-((q-hm)/.09)**2)*(q>=hm-.012)*(nd!='top')+puff*1.2*(q>.4)*(q<.82),p);p=np.where(cl&(nd=='legs')&(q<.12),p+puff*.8,p)
        z=s.V;fold=.5+.5*np.sin(z[:,2]*55+z[:,0]*23+np.sin(z[:,1]*31)*2)
        s.V=s.V+n*(p*(1+.28*fold))[:,None]
        s.pose({})
    def pose(s,P,root=(0,0,0),yaw=0,lean=None):
        """P: bone -> 3x3 local rotation in rest-global axes. root translation, yaw about z"""
        n=len(s.names);Rg=[None]*n;Tg=[None]*n;R0=rz(yaw)
        if lean is not None:R0=R0@lean
        for i,b in enumerate(s.names):
            p=s.par[i];L=P.get(b)
            if p<0:Rg[i]=R0 if L is None else R0@L;Tg[i]=np.array(root,float)+R0@np.array([0,0,s.head[i][2]])*0+np.array([0,0,0]);Tg[i]=np.array(root,float)+rz(yaw)@s.head[i]
            else:
                Tg[i]=Tg[p]+Rg[p]@(s.head[i]-s.head[p]);Rg[i]=Rg[p] if L is None else Rg[p]@L
        s.Rg=Rg;s.Tg=Tg
        M=np.zeros((n,12))
        for i in range(n):
            M[i,:9]=Rg[i].ravel();M[i,9:]=Tg[i]-Rg[i]@s.head[i]
        B=s.W@M
        v=np.einsum('nij,nj->ni',B[:,:9].reshape(-1,3,3),s.V)+B[:,9:]
        s.v=v
        s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel());s.o.data.update()
    def at(s,b,off=(0,0,0)):
        i=s.ix[b];return s.Tg[i]+s.Rg[i]@np.array(off,float)

def grip(P,l=.45,r=-.45):
    for f in range(2,6):
        for j in(1,2,3):P[f'finger{f}-{j}.L']=ry(l);P[f'finger{f}-{j}.R']=ry(r)
    return P
def walk(ph,k=1.,armR=True,lean=.05):
    "ciclo de caminar; ph en ciclos. mira a -Y"
    s=np.sin(2*np.pi*ph);c=np.cos(2*np.pi*ph);P={}
    for d,q,cc,g in(('L',s,c,1),('R',-s,-c,-1)):
        P['upperleg01.'+d]=rx((-.05+.42*q)*k);P['lowerleg01.'+d]=rx(.10+.60*max(0,cc)*k);P['foot.'+d]=rx((-.05-.2*q)*k)
        P['upperarm01.'+d]=rx(-.42*q*k)@ry(g*.72);P['lowerarm01.'+d]=rx(-.30-.15*k)
    P['spine05']=rx(lean);P['spine03']=rx(lean)@rz(.06*s*k);P['head']=rx(-lean);return grip(P)
def ground(H,P,x,y,z,yaw):
    H.pose(P,(x,y,z),yaw);lo=H.v[H.foot,2].min() if hasattr(H,'foot') else H.v[:,2].min();H.pose(P,(x,y,2*z-lo),yaw)
