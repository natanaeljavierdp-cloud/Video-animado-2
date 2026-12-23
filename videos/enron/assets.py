from eng import *
import bmesh
from skimage.measure import marching_cubes
def uvbox(me,sc):
    """UV por proyeccion de caja en metros"""
    n=len(me.loops); 
    if not n: return
    uv=me.uv_layers.new(name='uv') if not me.uv_layers else me.uv_layers[0]
    co=np.empty(len(me.vertices)*3,F); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    li=np.empty(n,np.int32); me.loops.foreach_get('vertex_index',li)
    lt=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('loop_total',lt); nn=np.empty(len(me.polygons)*3,F); me.polygons.foreach_get('normal',nn); nn=np.abs(np.repeat(nn.reshape(-1,3),lt,0))
    c=co[li]; ax=nn.argmax(1); u=np.where(ax==0,c[:,1],c[:,0]); v=np.where(ax==2,c[:,1],c[:,2])
    uv.data.foreach_set('uv',(np.stack([u,v],1)/sc).astype(F).ravel())
def mesh(name,v,f,m,uv=1.,smooth=False,mi=None,parent=None,lnk=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update()
    for q in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(q)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv: uvbox(me,uv)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update(); o=bpy.data.objects.new(name,me)
    if lnk: link(o,parent)
    return o
CV=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],F)*.5
CF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def boxes(name,L,m,uv=1.,parent=None,mi=None):
    """L: lista de (cx,cy,cz,sx,sy,sz[,rotz])"""
    V=[];FF=[];MI_=[]
    for k,b in enumerate(L):
        v=CV*np.array(b[3:6],F)
        if len(b)>6: c,s=math.cos(b[6]),math.sin(b[6]); v=v@np.array([[c,s,0],[-s,c,0],[0,0,1]],F)
        n=len(V)*8; V.append(v+np.array(b[:3],F)); FF+=[tuple(i+n for i in f) for f in CF]
        if mi: MI_+=[mi[k]]*6
    return mesh(name,np.concatenate(V),FF,m,uv,mi=MI_ or None,parent=parent)
def rbox(name,sz,m,bev=.01,uv=1.,loc=(0,0,0),parent=None,seg=2):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=sz,verts=bm.verts)
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,affect='EDGES',profile=.5)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); uvbox(me,uv); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); 
    try: me.set_sharp_from_angle(angle=.6)
    except Exception: pass
    o=link(bpy.data.objects.new(name,me),parent); o.location=loc; return o
def lathe(name,prof,m,seg=64,uv=1.,parent=None,loc=(0,0,0),smooth=True):
    p=np.array(prof,F); n=len(p); a=np.arange(seg)/seg*2*math.pi
    v=np.stack([p[:,None,0]*np.cos(a),p[:,None,0]*np.sin(a),np.repeat(p[:,1:2],seg,1)],-1).reshape(-1,3)
    f=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(n-1) for j in range(seg)]
    o=mesh(name,v,f,m,uv,smooth,parent=parent); o.location=loc
    if smooth: o.data.set_sharp_from_angle(angle=.7)
    return o
def plane(name,sx,sy,m,uv=1.,loc=(0,0,0),parent=None,fit=False):
    o=mesh(name,[(-sx/2,-sy/2,0),(sx/2,-sy/2,0),(sx/2,sy/2,0),(-sx/2,sy/2,0)],[(0,1,2,3)],m,uv,parent=parent); o.location=loc
    if fit: 
        for l,u in zip(o.data.uv_layers[0].data,[(0,0),(1,0),(1,1),(0,1)]): l.uv=u
    return o
def inst(o,loc=None,rot=None,sc=None,parent=None,m=None):
    q=bpy.data.objects.new(o.name,o.data)
    link(q,parent)
    if loc is not None:q.location=loc
    if rot is not None:q.rotation_euler=rot
    if sc is not None:q.scale=(sc,)*3 if np.isscalar(sc) else sc
    return q
def empty(loc=(0,0,0),parent=None):
    o=link(bpy.data.objects.new('e',None),parent); o.location=loc; return o
# ---------- SDF ----------
def sdf_mesh(prims,lo,hi,h,k=.03):
    """prims: (tipo,params,grupo) cap:(a,b,ra,rb) ell:(c,r[,R])  -> v,f,grupo por cara"""
    lo=np.array(lo,F);hi=np.array(hi,F); n=np.ceil((hi-lo)/h).astype(int)+1
    G=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*h for i in range(3)],indexing='ij'),-1).astype(F)
    def dist(P,p):
        if p[0]=='cap':
            a,b,ra,rb=p[1]; a=np.array(a,F);b=np.array(b,F); ab=b-a; t=np.clip(((P-a)@ab)/max(1e-9,ab@ab),0,1); sx=p[3] if len(p)>3 else (1,1,1)
            q=(P-(a+t[...,None]*ab))/np.array(sx,F); return np.linalg.norm(q,axis=-1)-(ra+(rb-ra)*t)
        c,r=p[1][:2]; r=np.array(r,F); q=P-np.array(c,F)
        if len(p[1])>2: q=q@np.array(p[1][2],F)
        l=np.linalg.norm(q/r,axis=-1); return (l-1)*l/np.maximum(1e-6,np.linalg.norm(q/(r*r),axis=-1))
    D=None
    for p in prims:
        d=dist(G,p)
        if D is None: D=d
        else: kk=p[4] if len(p)>4 else k; q=np.clip(.5+.5*(D-d)/kk,0,1); D=D*(1-q)+d*q-kk*q*(1-q)
    v,f,_,_=marching_cubes(D,0.); v=v*h+lo; c=v[f].mean(1).astype(F)
    g=np.argmin(np.stack([dist(c,p) for p in prims],0),0); g=np.array([p[2] for p in prims])[g]
    return v,f[:,::-1],g
# ---------- materiales comunes ----------
def M(n):
    T={
    'glass':dict(rgb=(.10,.17,.24),cls=2,f0=.42),
    'mull':dict(rgb=(.62,.66,.70),gloss=.6,f0=.2),'spand':dict(rgb=(.42,.49,.56),gloss=.6,f0=.2),
    'pave':dict(tex='Concrete034',tint=(.92,.90,.86),gloss=.35),'paveD':dict(tex='Concrete034',tint=(.62,.61,.60),gloss=.35),
    'asph':dict(tex='Asphalt031',tint=(.55,.55,.57),gloss=.2),'conc':dict(tex='Concrete048',gloss=.15),'concD':dict(tex='Concrete034',tint=(.46,.45,.44),gloss=.2),'concW':dict(tex='Concrete034',gloss=.2),
    'pig':dict(rgb=(.96,.60,.66),gloss=1.,f0=.055),'pigD':dict(rgb=(.88,.45,.52),gloss=1.,f0=.055),'barro':dict(rgb=(.87,.79,.71),gloss=.12),'pigin':dict(rgb=(.50,.27,.27),gloss=.1),'black':dict(rgb=(.03,.03,.03),gloss=.9),
    'gold':dict(rgb=(1.,.80,.44),cls=1,gloss=.95,f0=.8,p=(1.6,1.45,0)),'coin':dict(rgb=(.90,.66,.36),cls=1,gloss=.7,f0=.8),
    'woodD':dict(tex='Wood026',tint=(.70,.66,.63,.3),gloss=.75,f0=.045),'woodT':dict(tex='Wood066',tint=(1.0,.95,.92,.35),gloss=.85,f0=.05),'woodL':dict(tex='WoodFloor051',gloss=.4),
    'carpet':dict(tex='Carpet012',tint=(1.6,1.5,1.45,1.),gloss=0.),'wall':dict(rgb=(.80,.78,.74),gloss=.1),'ceil':dict(rgb=(.86,.86,.85),gloss=0.),
    'lamp':dict(rgb=(1,.96,.88),cls=3,emis=3.2),'leather':dict(rgb=(.07,.065,.06),gloss=.6),'chrome':dict(rgb=(.85,.86,.88),cls=1,gloss=.9,f0=.8),
    'card':dict(tex='Cardboard002',tint=(.80,.74,.70,.45),gloss=.05),'cardin':dict(tex='Cardboard002',tint=(.62,.57,.53,.45),gloss=0.),'tape':dict(rgb=(.70,.55,.36),gloss=.6),
    'paper':dict(tex='Paper001',tint=(.97,.96,.93),gloss=.05),'red':dict(rgb=(.70,.085,.06),gloss=.1),
    'soil':dict(tex='Ground048',tint=(.8,.75,.7),gloss=0.),'terra':dict(tex='Clay005',tint=(1.05,.78,.62),gloss=.25),'leaf':dict(rgb=(.27,.50,.13),gloss=.35),'leaf2':dict(rgb=(.24,.55,.14),gloss=.5),'stem':dict(rgb=(.36,.48,.24),gloss=.2),
    'green':dict(rgb=(.08,.52,.25),gloss=.6,emis=.12),'greenE':dict(rgb=(.12,.66,.36),cls=3,emis=1.35),'redE':dict(rgb=(.86,.22,.17),cls=3,emis=1.7),
    'dmetal':dict(rgb=(.40,.42,.43),cls=1,gloss=.9,f0=.6,p=(2.2,0,0)),'dolar':dict(rgb=(.72,.80,.75),cls=1,gloss=.7,f0=.7,p=(3.4,0,0)),'steel':dict(tex='Metal032',gloss=.55,f0=.2),
    'door':dict(rgb=(.33,.35,.37),gloss=.4),'white':dict(rgb=(.92,.92,.90),gloss=.4),'stampw':dict(tex='Wood026',gloss=.9,f0=.06),'rubber':dict(rgb=(.30,.05,.04),gloss=.2),
    'skin':dict(rgb=(.62,.42,.32),gloss=.2),'skin2':dict(rgb=(.36,.22,.15),gloss=.2),'hair':dict(rgb=(.06,.045,.035),gloss=.12),'hair2':dict(rgb=(.17,.11,.07),gloss=.12),'hair3':dict(rgb=(.45,.43,.41),gloss=.3),'shoe':dict(rgb=(.04,.035,.03),gloss=.6),
    'navy':dict(rgb=(.10,.13,.21),gloss=.05),'char':dict(rgb=(.16,.16,.175),gloss=.05),'beige':dict(rgb=(.55,.46,.35),gloss=.05),'wine':dict(rgb=(.33,.09,.11),gloss=.05),'shirt':dict(rgb=(.75,.80,.86),gloss=.05),'grey':dict(rgb=(.36,.37,.39),gloss=.05),
    'trunk':dict(rgb=(.27,.20,.15),gloss=0.),'tree':dict(rgb=(.27,.37,.20),gloss=.1),'dark':dict(rgb=(.03,.03,.035),gloss=.3)}
    return mat(n,**T[n])
# ---------- ciudad ----------
FL=3.8
def rrect(w,d,r,n=10):
    P=[]
    for cx,cy,a0 in((w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)):
        for i in range(n+1): a=math.radians(a0+90*i/n); P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return np.array(P,F)
def ring(P,off):
    d=np.roll(P,-1,0)-np.roll(P,1,0); n=np.stack([d[:,1],-d[:,0]],1); n/=np.linalg.norm(n,axis=1,keepdims=True); return P+n*off
def tower(floors=50,w=42,d=34,r=13):
    P=rrect(w,d,r); n=len(P); H0=2*FL; HT=floors*FL
    def ext(P,z0,z1,name,m,cap=False,smooth=False):
        v=[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P]; f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        if cap: f.append(tuple(range(n,2*n)))
        o=mesh(name,v,f,m,6.,smooth)
        if smooth: o.data.set_sharp_from_angle(angle=1.)
        return o
    ext(P,H0,HT,'torre',M('glass'),smooth=True)
    # vestibulo retranqueado
    ext(ring(P,-3),0,H0,'lobby',M('glass'),smooth=True)
    V=[];FF=[]
    def band(z0,z1,o0,o1):
        A=ring(P,o1);B=ring(P,o0); b=len(V)
        for Q,z in((B,z0),(A,z0),(A,z1),(B,z1)): V.extend((x,y,z) for x,y in Q)
        for s in range(3): FF.extend((b+s*n+i,b+s*n+(i+1)%n,b+(s+1)*n+(i+1)%n,b+(s+1)*n+i) for i in range(n))
    for f in range(2,floors+1): band(f*FL-.38,f*FL+.38,0,.12)
    band(H0-1.2,H0,-3.2,.5)
    band(HT,HT+4,-.6,.35)
    mesh('forjados',V,FF,M('spand'),4.)
    # montantes verticales
    seg=np.roll(P,-1,0)-P; L=np.linalg.norm(seg,axis=1); per=L.sum(); m=int(per/1.9); cs=np.concatenate([[0],np.cumsum(L)]); B=[]
    for k in range(m):
        s=k*per/m; i=min(n-1,np.searchsorted(cs,s,side='right')-1); q=P[i]+seg[i]*(s-cs[i])/max(1e-6,L[i]); B.append((q[0],q[1],(H0+HT)/2,.16,.42,HT-H0,math.atan2(seg[i][1],seg[i][0])))
    boxes('montantes',B,M('mull'),4.)
    for k in range(0,n,4):
        q=ring(P,-.9)[k]; lathe('col',[(.55,0),(.55,H0)],M('concW'),24,3.,loc=(q[0],q[1],0))
    mesh('azotea',[(x,y,HT) for x,y in P],[tuple(range(n))],M('conc'),5.)
    boxes('azo',[(0,0,HT+3,14,10,6),(9,-6,HT+2,5,5,4)],M('steel'),4.)
    return HT
def city(seed=4,r0=75,r1=620,dens=1.,clear=None):
    rng=np.random.default_rng(seed); fac=[('Facade018A',14),('Facade020A',14),('Facade021A',26),('Facade022A',26),('Facade006',24),('Facade001',18),('Facade023A',26),('Facade005',36)]
    tn=[(1.25,1.2,1.15),(1.2,1.15,1.1),(1.5,1.45,1.35),(1.7,1.6,1.5),(1.1,1.1,1.1),(1.5,1.6,1.75),(2.2,2.2,2.3),(1.3,1.5,1.7,.75)]
    G={i:[] for i in range(len(fac))}; roof=[]
    for gx in np.arange(-r1,r1+1,62):
        for gy in np.arange(-r1,r1+1,62):
            r=math.hypot(gx,gy)
            if max(abs(gx),abs(gy))<r0 or r>r1 or rng.random()>dens: continue
            if clear and clear(gx,gy): continue
            for sx,sy in((-1,-1),(1,-1),(-1,1),(1,1)):
                h=rng.choice([22,34,48,66,90,120],p=[.2,.25,.22,.17,.11,.05])*(rng.uniform(.8,1.2)); w,d=rng.uniform(17,23,2); x,y=gx+sx*12.5,gy+sy*12.5; k=rng.integers(len(fac))
                G[k].append((x,y,h/2,w,d,h)); roof+=[(x,y,h+.6,w+.5,d+.5,1.2),(x+2,y+2,h+2.5,w*.35,d*.3,4)]
    for k,L in G.items():
        if L: boxes('ed%d'%k,L,mat('fac%d'%k,tex=fac[k][0],tint=tn[k],gloss=.5,f0=.08),fac[k][1])
    boxes('techos',roof,M('concW'),9.)
    plane('suelo',2600,2600,M('asph'),9.,loc=(0,0,-.12))
    S=[]
    for gx in np.arange(-r1,r1+1,62):
        for gy in np.arange(-r1,r1+1,62):
            if max(abs(gx),abs(gy))>=r0 and math.hypot(gx,gy)<330: S.append((gx,gy,-.06,49,49,.14))
    boxes('aceras',S,M('concW'),5.)
def plaza(sz=130):
    n=int(sz/2.4); A=[];B=[]
    im=ROOT+'work/pave.png'
    if not os.path.exists(im):
        a=cv2.imread(teximg('Concrete034').filepath); a=cv2.resize(a,(1024,1024)); r=np.random.default_rng(1)
        for i in range(4):
            for j in range(4):
                s=slice(i*256,i*256+256),slice(j*256,j*256+256); a[s]=np.clip(a[s]*np.array([.86,.92,.96])*r.uniform(.80,1.0),0,255)
                cv2.rectangle(a,(j*256,i*256),(j*256+256,i*256+256),(92,98,104),5)
        cv2.imwrite(im,a)
    plane('plaza',sz,sz,mat('plaza',tex=im,gloss=.45,f0=.05),4.8,loc=(0,0,.0))
def tree(loc,s=1,seed=0):
    key='arbol%d'%(seed%3)
    if key not in bpy.data.objects:
        r=np.random.default_rng(seed%3); pr=[('ell',((r.normal(0,1.0),r.normal(0,1.0),4.6+r.uniform(-1,1.4)),(r.uniform(.8,1.5),)*3),0) for _ in range(16)]
        v,f,_=sdf_mesh(pr,(-4,-4,2),(4,4,8.5),.16,.2); v=v+r.normal(0,.09,v.shape); o=mesh(key,v,f,M('tree'),1.,False); lathe(key+'t',[(.2,0),(.14,3),(.1,5)],M('trunk'),10,1.,parent=o)
        o.location=loc; o.scale=(s,)*3; return o
    b=bpy.data.objects[key]; o=inst(b,loc,(0,0,seed*1.3),s); inst(bpy.data.objects[key+'t'],parent=o); return o
# ---------- alcancia ----------
def piggy(loc=(0,0,0),rot=0,sc=1.,broken=False,detail=.004):
    """largo ~0.30 m, mira a +X"""
    nm='pigB' if broken else 'pig'
    if nm+'0' in bpy.data.objects: 
        b=bpy.data.objects[nm+'0']; o=inst(b,loc,(0,0,rot),sc)
        for c in b.children: q=inst(c,c.location,c.rotation_euler,c.scale,parent=o)
        return o
    pr=[('ell',((0,0,.115),(.125,.092,.09)),0),('ell',((.095,0,.128),(.062,.062,.058)),0),('cap',((.14,0,.120),(.168,0,.118),.029,.031),0,(1,1,1),.012)]
    for sx in(-.068,.072):
        for sy in(-.045,.045): pr.append(('cap',((sx,sy,.055),(sx,sy*1.06,.012),.025,.022),0,(1,1,1),.018))
    for sy in(-1,1): pr.append(('cap',((.085,sy*.034,.172),(.108,sy*.046,.203),.019,.006),0,(1,1,1),.012))
    tl=[(-.121+-.012*math.cos(a)-.003*a,.014*math.sin(a),.135+.0055*a) for a in np.linspace(0,7.5,12)]
    for a,b in zip(tl,tl[1:]): pr.append(('cap',(a,b,.0055,.0055),0,(1,1,1),.004))
    v,f,g=sdf_mesh(pr,(-.18,-.12,-.015),(.22,.12,.235),detail,.03)
    c=v[f].mean(1); mi=np.where((c[:,0]>.194)&(np.abs(c[:,1])<.04),1,0)
    o=mesh(nm+'0',v,f,[M('pig'),M('pigD'),M('pigin')],1.,True,mi=mi)
    if broken:
        # abre un hueco irregular arriba y deja ver el interior vacio
        r=np.random.default_rng(5); C0=np.array((0,0,.115)); d=np.array((-.02,.035,.075)); d/=np.linalg.norm(d); e1=np.cross((0,1,0),d); e1/=np.linalg.norm(e1); e2=np.cross(d,e1)
        nk=11; an=(np.arange(nk)+r.uniform(-.22,.22,nk))*2*math.pi/nk; rr=np.array([.70 if k%2 else .47 for k in range(nk)])*r.uniform(.86,1.12,nk); PX=np.c_[rr*np.cos(an),rr*np.sin(an)]
        def ins(p):
            q=np.asarray(p)-C0; w=q@d; ok=w>1e-4; w=np.where(ok,w,1); x=q@e1/w; y=q@e2/w; c_=np.zeros(np.shape(x),bool)
            for A,B in zip(PX,np.roll(PX,-1,0)):
                m=(A[1]>y)!=(B[1]>y); c_^=m&(x<(B[0]-A[0])*(y-A[1])/((B[1]-A[1]) or 1e-9)+A[0])
            return c_&ok
        def hueco(ob):
            me=ob.data; bm=bmesh.new(); bm.from_mesh(me)
            for it in range(3):
                bm.verts.ensure_lookup_table(); io=ins(np.array([q.co[:] for q in bm.verts])); bm.verts.index_update()
                ed=[x for x in bm.edges if io[x.verts[0].index]!=io[x.verts[1].index]]; fs={x for q in ed for x in q.link_faces}
                bmesh.ops.subdivide_edges(bm,edges=list({x for q in fs for x in q.edges}),cuts=1,use_grid_fill=True); bmesh.ops.triangulate(bm,faces=[q for q in bm.faces if len(q.verts)>3])
            fl=list(bm.faces); io=ins(np.array([q.calc_center_median()[:] for q in fl])); bmesh.ops.delete(bm,geom=[q for q,k in zip(fl,io) if k],context='FACES'); bm.to_mesh(me); bm.free()
        hueco(o); vi,fi,_=sdf_mesh([('ell',((0,0,.115),(.117,.084,.082)),0)],(-.13,-.1,.02),(.13,.1,.21),.005)
        hueco(mesh(nm+'in',vi,fi,M('barro'),1.,True,parent=o))
        # canto de ceramica entre la cara de fuera y la de dentro
        PT=np.concatenate([A+(B-A)*np.linspace(0,1,8,endpoint=False)[:,None] for A,B in zip(PX,np.roll(PX,-1,0))]); D=d+PT[:,:1]*e1+PT[:,1:]*e2; N=len(D)
        on=lambda R:C0+D/np.linalg.norm(D/np.array(R),axis=1)[:,None]
        mesh(nm+'canto',np.r_[on((.1252,.0922,.0902)),on((.1168,.0838,.0818))],[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]+[(i+N,(i+1)%N+N,(i+1)%N,i) for i in range(N)],M('barro'),1.,parent=o)
    e=[]
    for sy in(-1,1): e.append(lathe(nm+'eye',[(0.0001,.0065),(.004,.0055),(.0065,.002),(.0065,0)],M('black'),20,1.,parent=o,loc=(.142,sy*.036,.150))); e[-1].rotation_euler=(0,1.05,sy*.65)
    for sy in(-1,1): h=lathe('nar',[(.0001,.002),(.005,.002),(.0055,0)],M('pigin'),16,1.,parent=o,loc=(.1985,sy*.011,.119)); h.rotation_euler=(0,1.57,0)
    if not broken: boxes('ranura',[(-.01,0,.2045,.062,.0085,.004)],M('dark'),1.,parent=o)
    o.location=loc;o.rotation_euler=(0,0,rot);o.scale=(sc,)*3; return o
def shards(loc,parent=None,n=9,seed=2):
    r=np.random.default_rng(seed); L=[]
    for k in range(n):
        m=int(r.integers(3,6)); a=(np.arange(m)+r.uniform(-.25,.25,m))*2*math.pi/m; q=r.uniform(.012,.034); rr=q*r.uniform(.6,1.1,m); t=.006
        v=[(x*math.cos(b),x*math.sin(b),-(x*x)*6) for x,b in zip(rr,a)]; v=v+[(x,y,z+t) for x,y,z in v]
        f=[tuple(range(m))[::-1],tuple(range(m,2*m))]+[(i,(i+1)%m,(i+1)%m+m,i+m) for i in range(m)]
        o=mesh('casco',v,f,[M('pig'),M('barro')],1.,mi=[1,0]+[1]*m); d=r.uniform(.21,.40);b=r.uniform(0,6.28)
        o.location=(loc[0]+d*math.cos(b),loc[1]+d*math.sin(b),loc[2]+.012); o.rotation_euler=(r.uniform(-.3,.3),r.uniform(-.3,.3),r.uniform(0,6)); L.append(o)
    return L
# ---------- moneda ----------
def coin(m,R=.0135,th=.0026,name='mon',sym=True,seg=96):
    if name in bpy.data.objects: return inst(bpy.data.objects[name])
    a=R*.88; e=th*.14
    prof=[(.00001,-th/2+e),(a,-th/2+e),(a*1.02,-th/2),(R*.985,-th/2),(R,-th/2+e*.6),(R,th/2-e*.6),(R*.985,th/2),(a*1.02,th/2),(a,th/2-e),(.00001,th/2-e)]
    o=lathe(name,prof,m,seg,.05,smooth=True); o.data.set_sharp_from_angle(angle=.35)
    if sym:
        for s in(1,-1):
            t=text3d('$',R*1.45,m if name!='mond' else M('dolar'),e*1.0,parent=o,name=name+'$%d'%s); t.location=(0,0,s*(th/2-e*.9)); t.rotation_euler=(0 if s>0 else math.pi,0,0)
    return o
def text3d(s,size,m,ext=.05,parent=None,name='txt',font='Poppins900',bev=0.,spacing=1.):
    c=bpy.data.curves.new(name,'FONT'); c.body=s; c.font=bpy.data.fonts.load(ROOT+f'fonts/{font}.ttf',check_existing=True); c.size=size; c.extrude=ext; c.bevel_depth=bev; c.align_x='CENTER'; c.align_y='CENTER'; c.resolution_u=6; c.space_character=spacing
    o=bpy.data.objects.new(name+'_c',c); link(o); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    me.materials.clear(); me.materials.append(m)
    if me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    uvbox(me,1.); return link(bpy.data.objects.new(name,me),parent)
# ---------- personas ----------
def cutmesh(v,f,g,PL):
    import bmesh
    b=bmesh.new(); L=b.faces.layers.int.new('g'); vs=[b.verts.new(q) for q in v.tolist()]
    for a,k in zip(f.tolist(),g.tolist()):
        try: q=b.faces.new([vs[i] for i in a]); q[L]=int(k)
        except ValueError: pass
    for co,no,near in PL:
        fs=[q for q in b.faces if near(np.array(q.calc_center_median(),F))]; ge=set(fs)
        for q in fs: ge.update(q.edges); ge.update(q.verts)
        bmesh.ops.bisect_plane(b,geom=list(ge),plane_co=co.tolist(),plane_no=no.tolist(),dist=1e-5)
    bmesh.ops.triangulate(b,faces=list(b.faces)); b.verts.index_update()
    v=np.array([q.co[:] for q in b.verts],v.dtype); f=np.array([[x.index for x in q.verts] for q in b.faces],np.int64); g=np.array([q[L] for q in b.faces],np.int64); b.free(); return v,f,g
def person_mesh(name,pose='walk',ph=0.,cl=('navy','char'),hair='hair',skin='skin',female=False,h=.013,hand=None):
    """mira a +Y; origen en el suelo. pose: walk, box(camina con caja), sit, raise"""
    if name in bpy.data.meshes: return bpy.data.meshes[name]
    V=lambda *a:np.array(a,F); P=[]; AR=[]
    sw=math.sin(ph) if pose in('walk','box') else 0.; hipz=.93+(.018*math.cos(2*ph) if pose in('walk','box') else 0.); lean=.03
    sit=pose in('sit','raise')
    if sit: hipz=.50; lean=.02
    hip=V(0,0,hipz); ch=hip+V(0,lean,.44); nk=ch+V(0,.01,.13); hd=nk+V(0,.025,.155)
    J,Tn,Sk,Hr,Sh,St=0,1,2,3,4,5
    wsh=.165 if female else .19
    P+= [('ell',(hip+V(0,0,.05),(.165,.115,.14)),6),('ell',(hip+V(0,.01,.24),(.155 if female else .17,.108,.20)),6),('ell',(ch+V(0,-.005,.0),(.185,.112,.17)),J)]
    for s in(-1,1): P.append(('cap',(nk+V(s*.05,-.01,-.035),nk+V(s*(wsh-.01),-.005,-.075),.055,.06),J,(1,1,1),.05))
    P.append(('cap',(nk+V(0,0,-.05),nk+V(0,.012,.05),.058,.052),Sk,(1,1,1),.015)); P.append(('cap',(nk+V(0,-.008,-.02),nk+V(0,-.004,.012),.069,.064),St,(1,1,1),.003))
    P.append(('ell',(hd,(.074,.093,.112)),Sk,(1,1,1),.015)); P.append(('ell',(hd+V(0,-.016,.022),(.083,.094,.108)),Hr,(1,1,1),.008))
    for s in(-1,1): P.append(('ell',(hd+V(s*.079,-.004,-.012),(.012,.02,.032)),Sk,(1,1,1),.006))
    if female: P+= [('ell',(hd+V(0,-.05,-.08),(.085,.055,.13)),Hr,(1,1,1),.02)]
    for s in(-1,1):
        a=hip+V(s*.088,0,.0)
        if sit: kn=a+V(s*.02,.43,-.01); an=kn+V(0,-.02,-.42)
        else:
            t=s*sw; th=.50*t+.05; kb=max(0.,-math.cos(ph)*s)*.95+.08 if pose in('walk','box') else .04
            if pose=='stand': th=0.02;kb=.03
            kn=a+V(0,math.sin(th)*.43,-math.cos(th)*.43); an=kn+V(0,-math.sin(kb-th)*.42,-math.cos(kb-th)*.42)
        P.append(('cap',(a,kn,.088,.062),7,(1,1,1),.03)); P.append(('cap',(kn,an,.063,.050),Tn,(1,1,1),.02))
        P.append(('cap',(an+V(0,-.02,-.035),an+V(0,.13,-.052),.042,.034),Sh,(1,1,1),.01))
        sh=nk+V(s*wsh,-.005,-.085)
        if pose=='box': el=sh+V(s*.045,.03,-.27); wr=el+V(-s*.02,.25,.02)
        elif pose=='raise' and s==1:
            el=sh+V(.05,.10,-.26)*(1-ph)+V(.07,.05,.25)*ph+V(.13,.1,0)*4*ph*(1-ph)*.6; wr=el+V(-.10,.24,.03)*(1-ph)+V(-.02,.03,.27)*ph
        elif sit: el=sh+V(s*.05,.10,-.26); wr=el+V(-s*.10,.24,.03)
        elif pose=='stand': el=sh+V(s*.04,-.01,-.28); wr=el+V(-s*.01,.05,-.25)
        else: aa=-s*sw*.55; el=sh+V(s*.035,math.sin(aa)*.28,-math.cos(aa)*.28); a2=aa+.35; wr=el+V(0,math.sin(a2)*.25,-math.cos(a2)*.25)
        AR.append((wr.copy(),(wr-el)/np.linalg.norm(wr-el)))
        P.append(('cap',(sh,el,.058,.047),J,(1,1,1),.03)); P.append(('cap',(el,wr,.047,.037),J,(1,1,1),.012)); u=(wr-el)/np.linalg.norm(wr-el)
        P.append(('cap',(wr,wr+u*.03,.031,.031),St,(1,1,1),.004)); P.append(('ell',(wr+u*.085,(.030,.045,.055) if not(pose=='raise' and s==1) else (.040,.020,.07)),Sk,(1,1,1),.01))
        if pose=='raise' and s==1:
            for q in range(4): P.append(('cap',(wr+u*.12+V(-.027+q*.018,0,0),wr+u*(.185+.012*(q in(1,2)))+V(-.032+q*.021,0,0),.0095,.008),Sk,(1,1,1),.006))
    v,f,g=sdf_mesh(P,(-.42,-.62,-.03),(.42,.75,2.35 if pose=='raise' else 1.95),h,.05)
    n_=V(0,.25,1); n_=n_/np.linalg.norm(n_); PL=[(nk+V(0,0,z),n_,lambda x:np.hypot(x[0],x[1]-nk[1])<.13 and abs(x[2]-nk[2])<.11) for z in(-.018,.012)]
    for w_,u_ in AR:
        for t_ in(-.012,.018): PL.append((w_+u_*t_,u_,lambda x,w_=w_:np.linalg.norm(x-w_)<.085))
    DK=[V(math.cos(a),math.sin(a),0) for a in np.arange(16)*math.pi/8]
    for d in DK: PL.append((nk+d*.082,d,lambda x,d=d:abs((x-nk)@d-.082)<.02 and abs((x-nk)[2]+(x-nk)[1]*.25)<.03 and np.hypot(*(x-nk)[:2])<.11))
    v,f,g=cutmesh(v,f,g,PL)
    c=v[f].mean(1); lo_=(c[:,2]<hipz+.05)|(c[:,1]>.15) if sit else c[:,2]<hipz-.085; g=np.where((g==6)|(g==7),np.where(lo_,Tn,J),g)
    rn=np.hypot(c[:,0],(c[:,1]-nk[1])*1.0); zc=c[:,2]-nk[2]+(c[:,1]-nk[1])*.25; nb=(rn<.098)&(g!=Hr)&(np.abs(zc)<.09)
    g=np.where(nb&(zc<-.018),J,g); g=np.where(nb&(zc>=-.018)&(zc<.012),np.where(np.max([(c-nk)@d for d in DK],0)<.082,St,J),g); g=np.where(nb&(zc>=.012),Sk,g)
    for w_,u_ in AR:
        d_=c-w_; t_=d_@u_; r_=np.linalg.norm(d_-t_[:,None]*u_,axis=1); m_=(r_<.062)&(np.abs(t_)<.06)&(g!=Tn); g=np.where(m_&(t_<-.012),J,g); g=np.where(m_&(t_>=-.012)&(t_<.018),St,g); g=np.where(m_&(t_>=.018),Sk,g)
    o=mesh(name,v,f,[M(cl[0]),M(cl[1]),M(skin),M(hair),M('shoe'),M('shirt')],1.,True,mi=g,lnk=False); me=o.data; me.name=name; bpy.data.objects.remove(o); return me
STY=[(('navy','char'),'hair','skin',0),(('char','char'),'hair2','skin',1),(('beige','navy'),'hair','skin2',0),(('wine','char'),'hair2','skin',1),(('grey','grey'),'hair3','skin',0),(('shirt','navy'),'hair','skin2',1)]
class Walker:
    N=12
    def __init__(s,k,loc,rot=0,box=True,speed=1.15,off=0.,sc=1.):
        c,hr,sk,fm=STY[k%len(STY)]; s.me=[person_mesh(f'p{k%len(STY)}{"b" if box else "w"}{i}','box' if box else 'walk',i/s.N*2*math.pi,c,hr,sk,fm,.0145) for i in range(s.N)]
        s.o=link(bpy.data.objects.new('per',s.me[0])); s.loc=np.array(loc,F); s.rot=rot; s.sp=speed; s.off=off; s.o.scale=(sc,)*3
        if box: 
            b=cbox('cajita',(.40,.30,.27),parent=s.o); b.location=(0,.40,1.0); 
    def at(s,t):
        d=s.sp*t; s.o.location=(s.loc[0]-math.sin(s.rot)*d,s.loc[1]+math.cos(s.rot)*d,s.loc[2]); s.o.rotation_euler=(0,0,s.rot); i=int((d/1.5+s.off)*s.N)%s.N; s.o.data=s.me[i]
# ---------- cajas / papeles ----------
def cbox(name,sz=(.4,.3,.3),open_=True,parent=None,flap=1.9,front=True):
    w,d,h=sz; t=.006; e=empty(parent=parent)
    boxes(name,[(0,0,t/2,w,d,t),(-w/2,0,h/2,t,d,h),(w/2,0,h/2,t,d,h),(0,-d/2,h/2,w,t,h),(0,d/2,h/2,w,t,h)],M('card'),.7,parent=e)
    boxes(name+'i',[(0,0,t*1.3,w-t,d-t,t),(-w/2+t,0,h/2,t*.5,d-t,h-.002),(w/2-t,0,h/2,t*.5,d-t,h-.002),(0,-d/2+t,h/2,w-t,t*.5,h-.002),(0,d/2-t,h/2,w-t,t*.5,h-.002)],M('cardin'),.7,parent=e)
    if open_:
        for (px,py,rz,ln,dp) in((w/2,0,0,d,w*.45),(-w/2,0,math.pi,d,w*.45),(0,d/2,math.pi/2,w,d*.5),(0,-d/2,-math.pi/2,w,d*.5)):
            if not front and py<0: continue
            q=mesh('ala',[(0,-ln/2,0),(dp,-ln/2,0),(dp,ln/2,0),(0,ln/2,0),(0,-ln/2,.005),(dp,-ln/2,.005),(dp,ln/2,.005),(0,ln/2,.005)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],M('card'),.7,parent=e); q.location=(px,py,h); q.rotation_euler=(0,flap-1.2+.15*math.sin(px*9+py*5),rz)
    else: boxes(name+'t',[(0,0,h,w+.004,d+.004,t)],M('card'),.7,parent=e); boxes('cinta',[(0,0,h+t*.6,w+.006,.05,.002),(-w/2-.004,0,h-.05,.002,.05,.1),(w/2+.004,0,h-.05,.002,.05,.1)],M('tape'),1.,parent=e)
    return e
def sheet_tex(kind,seed=0):
    from PIL import Image,ImageDraw,ImageFont
    p=ROOT+f'work/sh_{kind}{seed}.png'
    if os.path.exists(p): return p
    W_,H_=(760,1000); r=np.random.default_rng(seed); col={'w':(246,244,238),'r':(196,40,30)}[kind]; im=Image.new('RGB',(W_,H_),col); d=ImageDraw.Draw(im); ink=(60,62,70) if kind=='w' else (95,12,8)
    d.rectangle((70,70,420,92),fill=ink)
    for y in range(150,930,30):
        x=70
        while x<660:
            w=r.integers(25,110); d.rectangle((x,y,min(690,x+w),y+9),fill=tuple(int(c*.5+k*.5) for c,k in zip(ink,col))); x+=w+14
        if r.random()<.15: continue
    im.save(p); return p
def papermat(kind,seed=0): return mat(f'hoja_{kind}{seed}',tex=sheet_tex(kind,seed),gloss=.05)
def sheet(kind,seed=0,w=.21,h=.297,curl=.03,parent=None):
    n=6; r=np.random.default_rng(seed); a=r.uniform(-1,1); v=[];f=[]
    for j in range(n+1):
        for i in range(n+1): x=i/n-.5;y=j/n-.5; v.append((x*w,y*h,curl*(math.cos(x*3+a)+math.sin(y*4+a*2))*.8))
    for j in range(n):
        for i in range(n): k=j*(n+1)+i; f.append((k,k+1,k+n+2,k+n+1))
    o=mesh('hoja',v,f,papermat(kind,seed%3),0,True,parent=parent); uv=o.data.uv_layers.new(name='uv'); V_=np.array(v)
    li=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',li); uv.data.foreach_set('uv',(np.stack([V_[li,0]/w+.5,V_[li,1]/h+.5],1)).astype(F).ravel()); return o
# ---------- trofeo ----------
def trophy(loc=(0,0,0),sc=1.):
    if 'trofeo' in bpy.data.objects:
        b=bpy.data.objects['trofeo']; o=inst(b,loc,sc=sc); [inst(c,c.location,c.rotation_euler,c.scale,parent=o) for c in b.children]; return o
    cup=[(.0001,.20),(.05,.205),(.09,.235),(.115,.29),(.125,.36),(.128,.42),(.134,.425),(.134,.435),(.122,.435),(.115,.36),(.10,.29),(.07,.245),(.0001,.23)]
    st=[(.0001,.0),(.075,.0),(.078,.012),(.062,.022),(.03,.04),(.018,.075),(.016,.11),(.028,.125),(.028,.14),(.016,.155),(.018,.18),(.05,.205)]
    o=lathe('trofeo',st+cup[1:],M('gold'),72,1.)
    b=lathe('peana',[(.0001,-.10),(.105,-.10),(.108,-.09),(.095,-.012),(.09,0),(.0001,0)],M('woodD'),48,.3,parent=o)
    for s in(-1,1):
        pr=[]; pts=[(s*(.118+.075*math.sin(a)*1.0),0,.33+.075*math.cos(a)) for a in np.linspace(.15,2.9,12)]
        for a,c in zip(pts,pts[1:]): pr.append(('cap',(a,c,.010,.010),0))
        v,f,_=sdf_mesh(pr,(min(p[0] for p in pts)-.03,-.03,.22),(max(p[0] for p in pts)+.03,.03,.45),.004,.01); mesh('asa',v,f,M('gold'),1.,True,parent=o)
    pl=boxes('placa',[(0,-.1035,-.05,.09,.006,.045)],M('gold'),1.,parent=o)
    st5=[(.05*math.cos(a)*(1 if i%2==0 else .42),.05*math.sin(a)*(1 if i%2==0 else .42)) for i,a in enumerate(np.arange(10)*math.pi/5+math.pi/2)]
    q=mesh('estrella',[(x,0,y) for x,y in st5]+[(0,-.012,0)],[(i,(i+1)%10,10) for i in range(10)],M('gold'),1.,parent=o); q.location=(0,-.122,.35)
    o.location=loc;o.scale=(sc,)*3; return o
# ---------- oficina ----------
def chair(loc,rot=0,parent=None):
    if 'silla' in bpy.data.objects:
        b=bpy.data.objects['silla']; o=inst(b,loc,(0,0,rot),parent=parent); [inst(c,c.location,c.rotation_euler,c.scale,parent=o) for c in b.children]; return o
    o=rbox('silla',(.52,.50,.10),M('leather'),.04,1.,seg=3); b=rbox('resp',(.50,.09,.70),M('leather'),.04,1.,parent=o,seg=3); b.location=(0,-.25,.42); b.rotation_euler=(.14,0,0)
    boxes('brz',[(-.28,0,.2,.05,.34,.035),(.28,0,.2,.05,.34,.035),(-.28,-.1,.1,.03,.03,.2),(.28,-.1,.1,.03,.03,.2)],M('chrome'),1.,parent=o)
    lathe('pata',[(.03,-.36),(.03,-.04)],M('chrome'),16,1.,parent=o); boxes('base',[(0,0,-.37,.58,.05,.04,a) for a in(0,1.257,2.513)],M('chrome'),1.,parent=o)
    o.location=loc;o.rotation_euler=(0,0,rot); return o
# ---------- plantas ----------
def leafmesh():
    if 'hojap' in bpy.data.meshes: return bpy.data.meshes['hojap']
    v=[];f=[]; n=8
    for i in range(n+1):
        t=i/n; w=.42*math.sin(math.pi*t**.8)*(1-t*.25); z=.22*math.sin(t*2.6)-.12*t*t
        v+=[(-w/1,t,z+.10*w),(0,t,z),(w/1,t,z+.10*w)]
    for i in range(n): k=i*3; f+=[(k,k+1,k+4,k+3),(k+1,k+2,k+5,k+4)]
    o=mesh('hojap',v,f,M('leaf'),1.,True,lnk=False); me=o.data; me.name='hojap'; bpy.data.objects.remove(o); return me
def pot(loc,sc=1.,seed=0,leaves=9,ht=.30):
    e=empty(loc); e.scale=(sc,)*3
    if 'maceta' in bpy.data.objects: p=inst(bpy.data.objects['maceta'],(0,0,0),parent=e); s=inst(bpy.data.objects['tierra'],(0,0,0),parent=e)
    else:
        p=lathe('maceta',[(.0001,0),(.072,0),(.075,.004),(.102,.135),(.114,.137),(.117,.142),(.119,.178),(.115,.182),(.106,.181),(.103,.150),(.0001,.148)],M('terra'),72,.25,parent=e); s=lathe('tierra',[(.103,.158),(.07,.166),(.0001,.170)],M('soil'),40,.25,parent=e)
    r=np.random.default_rng(seed); pl=empty((0,0,.165),e)
    st=lathe('tallo',[(.0055,0),(.0045,ht*.6),(.003,ht)],M('stem'),10,1.,parent=pl); L=[]
    for k in range(leaves):
        t=(k+1)/leaves; q=bpy.data.objects.new('h',leafmesh()); link(q,pl); q.location=(0,0,ht*(.18+.80*t)); s_=.135*(1.05-.55*t)*r.uniform(.85,1.1); q.scale=(s_,)*3; q.rotation_euler=(.25+.75*t,r.uniform(-.2,.2),k*2.4+seed); L.append(q)
    e['pl']=pl.name; return e,pl

def join(objs,name='fijo'):
    """une objetos fijos en uno solo para renderizar mas rapido"""
    objs=[o for o in objs if o.type=='MESH' and not o.hide_render]
    if len(objs)<2: return
    bpy.context.view_layer.update()
    for o in objs:
        w=o.matrix_world.copy(); 
        if o.data.users>1 or o.parent: o.data=o.data.copy()
        o.parent=None; o.matrix_world=w
        for u in o.data.uv_layers: u.name='uv'
    with bpy.context.temp_override(active_object=objs[0],object=objs[0],selected_objects=objs,selected_editable_objects=objs): bpy.ops.object.join()
    objs[0].name=name; return objs[0]
def tree_of(o): 
    r=[o]
    for c in o.children: r+=tree_of(c)
    return r
