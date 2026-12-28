import bpy,numpy as np,math,os,sys
from mathutils import Vector,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); ASSETS=os.environ.get('ASSETS','/root/assets')
rng=np.random.default_rng(21)
# ---------- utilidades ----------
def ease(x): x=min(1,max(0,x)); return x*x*x*(x*(6*x-15)+10)
def seg(t,a,b): return ease((t-a)/(b-a))
def out(t,a,b): x=min(1,max(0,(t-a)/(b-a))); return 1-(1-x)**3
def back(t,a,b,s=1.4): x=min(1,max(0,(t-a)/(b-a))); return 1+(s+1)*(x-1)**3+s*(x-1)**2
def lerp(a,b,k): return np.asarray(a,float)*(1-k)+np.asarray(b,float)*k
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(loc=(0,0,0),parent=None,name='e'):
    o=bpy.data.objects.new(name,None); o.location=loc; return link(o,parent)
def hsv(c,v): return tuple(min(1,x*v) for x in c)
# ---------- materiales ----------
class G:
    def __init__(s,m): s.t=m.node_tree; s.t.nodes.clear()
    def n(s,k,**kw):
        o=s.t.nodes.new('ShaderNode'+k)
        for a,v in kw.items():
            if a.startswith('i_'):
                key=a[2:].replace('_',' '); (o.inputs[int(key)] if key.isdigit() else o.inputs[key]).default_value=v
            else: setattr(o,a,v)
        return o
    def l(s,a,b): s.t.links.new(a,b)
def ramp(g,fac,stops):
    r=g.n('ValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for x,(p,c) in zip(e,stops): x.position=p; x.color=(*c,1)
    g.l(fac,r.inputs[0]); return r.outputs[0]
_m={}
def mat(name,cols,rough=.5,metal=0,coat=0,sss=0,sssr=(1,.4,.2),scale=8,bump=0,bscale=None,stretch=(1,1,1),vary=0,emit=0,trans=0,sheen=0,detail=4,spec=.5,rvar=0):
    """material procedural: rampa de color por ruido + relieve + barniz + variacion por grano"""
    if name in _m: return _m[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; g=G(m); _m[name]=m
    if not isinstance(cols[0],(tuple,list)): cols=[cols]
    p=g.n('BsdfPrincipled'); o=g.n('OutputMaterial'); g.l(p.outputs[0],o.inputs[0])
    tc=g.n('TexCoord'); mp=g.n('Mapping'); mp.inputs['Scale'].default_value=stretch; g.l(tc.outputs['Object'],mp.inputs[0])
    nz=g.n('TexNoise',i_Scale=scale,i_Detail=detail,i_Roughness=.6); g.l(mp.outputs[0],nz.inputs['Vector'])
    if len(cols)>1:
        k=len(cols); c=ramp(g,nz.outputs['Fac'],[(.3+.4*i/(k-1),x) for i,x in enumerate(cols)])
    else:
        r=g.n('RGB'); r.outputs[0].default_value=(*cols[0],1); c=r.outputs[0]
    if vary:
        a=g.n('Attribute',attribute_name='var'); h=g.n('HueSaturation'); 
        mr=g.n('MapRange',i_To_Min=1-vary,i_To_Max=1+vary); g.l(a.outputs['Fac'],mr.inputs[0]); g.l(mr.outputs[0],h.inputs['Value'])
        mr2=g.n('MapRange',i_To_Min=.5-min(vary,.2)*.045,i_To_Max=.5+min(vary,.2)*.045); sw=g.n('Math',operation='FRACT'); mu=g.n('Math',operation='MULTIPLY',i_1=7.31); g.l(a.outputs['Fac'],mu.inputs[0]); g.l(mu.outputs[0],sw.inputs[0]); g.l(sw.outputs[0],mr2.inputs[0]); g.l(mr2.outputs[0],h.inputs['Hue'])
        g.l(c,h.inputs['Color']); c=h.outputs[0]
    g.l(c,p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; p.inputs['Coat Weight'].default_value=coat; p.inputs['Coat Roughness'].default_value=.12
    p.inputs['Specular IOR Level'].default_value=spec
    if rvar:
        mr=g.n('MapRange',i_To_Min=max(.03,rough-rvar),i_To_Max=min(1,rough+rvar)); g.l(nz.outputs['Fac'],mr.inputs[0]); g.l(mr.outputs[0],p.inputs['Roughness'])
    if sss: p.inputs['Subsurface Weight'].default_value=sss; p.inputs['Subsurface Radius'].default_value=sssr; p.inputs['Subsurface Scale'].default_value=.06
    if sheen: p.inputs['Sheen Weight'].default_value=sheen
    if trans: p.inputs['Transmission Weight'].default_value=trans; m.use_raytrace_refraction=True
    if emit: p.inputs['Emission Strength'].default_value=emit; g.l(c,p.inputs['Emission Color'])
    if bump:
        bz=g.n('TexNoise',i_Scale=bscale or scale*4,i_Detail=5); g.l(mp.outputs[0],bz.inputs['Vector'])
        b=g.n('Bump',i_Strength=bump,i_Distance=.03); g.l(bz.outputs['Fac'],b.inputs['Height']); g.l(b.outputs[0],p.inputs['Normal'])
    m['p']=p.name
    return m
def texmat(tex,scale=1,tint=None,rough=1,name=None,coat=0,box=True,nstr=1.0,val=1,rot=0,sat=1):
    k=name or f'{tex}_{scale}_{tint}_{val}_{rot}'
    if k in _m: return _m[k]
    m=bpy.data.materials.new(k); m.use_nodes=True; g=G(m); _m[k]=m
    p=g.n('BsdfPrincipled'); o=g.n('OutputMaterial'); g.l(p.outputs[0],o.inputs[0])
    tc=g.n('TexCoord'); mp=g.n('Mapping'); mp.inputs['Scale'].default_value=(scale,)*3; mp.inputs['Rotation'].default_value=(0,0,rot); g.l(tc.outputs['Object' if box else 'UV'],mp.inputs[0])
    def im(s,nc):
        f=f'{ASSETS}/tex/{tex}_{s}.jpg'
        if not os.path.exists(f): return None
        i=g.n('TexImage'); i.image=bpy.data.images.load(f,check_existing=True)
        if nc: i.image.colorspace_settings.name='Non-Color'
        if box: i.projection='BOX'; i.projection_blend=.2
        g.l(mp.outputs[0],i.inputs[0]); return i.outputs[0]
    c=im('diff',0); h=g.n('HueSaturation',i_Value=val,i_Saturation=sat); g.l(c,h.inputs['Color']); c=h.outputs[0]
    if tint:
        x=g.n('Mix',data_type='RGBA',blend_type='MULTIPLY'); x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); g.l(c,x.inputs[6]); c=x.outputs[2]
    g.l(c,p.inputs['Base Color']); r=im('rough',1)
    if r: mm=g.n('Math',operation='MULTIPLY',i_1=rough); g.l(r,mm.inputs[0]); g.l(mm.outputs[0],p.inputs['Roughness'])
    nn=im('nor',1)
    if nn: nm=g.n('NormalMap',i_Strength=nstr); g.l(nn,nm.inputs['Color']); g.l(nm.outputs[0],p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value=coat; p.inputs['Coat Roughness'].default_value=.2
    return m
def emis(name,col,s):
    if name in _m: return _m[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; g=G(m); e=g.n('Emission',i_Color=(*col,1),i_Strength=s); o=g.n('OutputMaterial'); g.l(e.outputs[0],o.inputs[0]); _m[name]=m; return m
# ---------- mallas ----------
def mesh(name,v,f,mt=None,smooth=True,var=None,parent=None,boom=None,loc=(0,0,0),uv=None,key='boom'):
    v=np.asarray(v,np.float32); f=np.asarray(f,np.int32); k=f.shape[1]
    me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if var is not None: a=me.attributes.new('var','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(var,np.float32))
    if uv is not None: u=me.uv_layers.new(); u.data.foreach_set('uv',np.asarray(uv,np.float32)[f.ravel()].ravel())
    me.update(calc_edges=True); me.validate()
    if mt: me.materials.append(mt)
    o=bpy.data.objects.new(name,me); o.location=loc; link(o,parent)
    if boom is not None:
        o.shape_key_add(name='Basis'); s=o.shape_key_add(name=key); s.data.foreach_set('co',np.asarray(boom,np.float32).ravel()); s.value=0
    return o
def ball(n=3):
    """esfera de cubo, solo cuadrilateros"""
    vs={};V=[];F=[]
    def idx(p):
        k=tuple(np.round(p,5))
        if k not in vs: vs[k]=len(V); V.append(p)
        return vs[k]
    for ax in range(3):
        for s in(-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for a,b in((0,0),(1,0),(1,1),(0,1)):
                        p=[0,0,0]; p[ax]=s; p[(ax+1)%3]=math.tan((-1+2*(i+a)/n)*math.pi/4); p[(ax+2)%3]=math.tan((-1+2*(j+b)/n)*math.pi/4); q.append(idx(np.array(p,float)))
                    F.append(q if s>0 else q[::-1])
    V=np.array(V); return V/np.linalg.norm(V,axis=1)[:,None],np.array(F)
def rotm(n,ang,tilt=None):
    """matrices con eje z=n y giro ang"""
    n=n/np.linalg.norm(n,axis=1)[:,None]; a=np.where(np.abs(n[:,2:3])<.95,[[0,0,1.]],[[1.,0,0]]); x=np.cross(a,n); x/=np.linalg.norm(x,axis=1)[:,None]; y=np.cross(n,x)
    c,s=np.cos(ang)[:,None],np.sin(ang)[:,None]; return np.stack([x*c+y*s,-x*s+y*c,n],2)
def rrot(n):
    q=rng.normal(size=(n,4)); q/=np.linalg.norm(q,axis=1)[:,None]; w,x,y,z=q.T
    return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1)],1)
def inst(name,base,pos,R,sc,mt,parent=None,boom=None,boomrot=True,key='boom'):
    """une N copias en una malla; 'boom' = desplazamiento por copia (clave de forma)"""
    bv,bf=base; N=len(pos); sc=np.broadcast_to(np.asarray(sc,float).reshape(-1,1) if np.ndim(sc)==1 else sc,(N,3)) if np.ndim(sc) else np.full((N,3),sc)
    v=np.einsum('nij,nkj->nki',R,bv[None]*sc[:,None])+pos[:,None]
    f=(bf[None]+(np.arange(N)*len(bv))[:,None,None]).reshape(-1,bf.shape[1]); var=np.repeat(rng.random(N),len(bv)); bb=None
    if boom is not None:
        R2=rrot(N) if boomrot else R; bb=(np.einsum('nij,nkj->nki',R2,bv[None]*sc[:,None])+(pos+boom)[:,None]).reshape(-1,3)
    return mesh(name,v.reshape(-1,3),f,mt,True,var,parent,bb,key=key)
def lathe(name,prof,mt,n=96,a0=0,a1=2*math.pi,parent=None,loc=(0,0,0),flat=False):
    full=abs(a1-a0-2*math.pi)<1e-6; m=n if full else n+1; an=a0+(a1-a0)*np.arange(m)/n; P=np.array(prof,float)
    v=np.stack([np.outer(np.cos(an),P[:,0]),np.outer(np.sin(an),P[:,0]),np.tile(P[:,1],(m,1))],2).reshape(-1,3); k=len(P)
    f=[[i*k+j,((i+1)%m)*k+j,((i+1)%m)*k+j+1,i*k+j+1] for i in range(n) for j in range(k-1)]
    return mesh(name,v,f,mt,not flat,None,parent,loc=loc)
def tubes(name,paths,rad,mt,sides=5,parent=None,boom=None,key='boom',var=None,flat=1.0):
    """paths: (N,K,3)"""
    P=np.asarray(paths,float); N,K,_=P.shape; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9
    up=np.where(np.abs(T[...,2:3])<.9,[0,0,1.],[1.,0,0]); X=np.cross(up,T); X/=np.linalg.norm(X,axis=2)[...,None]+1e-9; Y=np.cross(T,X)
    a=2*np.pi*np.arange(sides)/sides; rad=np.broadcast_to(np.asarray(rad,float).reshape(-1,1) if np.ndim(rad)==1 else rad,(N,K)).copy()
    tp=np.ones(K); tp[0]=tp[-1]=.35; rad=rad*tp
    off=(X[:,:,None]*np.cos(a)[:,None]+Y[:,:,None]*np.sin(a)[:,None]*flat)*rad[:,:,None,None]; v=(P[:,:,None]+off)
    q=np.array([[k*sides+s,k*sides+(s+1)%sides,(k+1)*sides+(s+1)%sides,(k+1)*sides+s] for k in range(K-1) for s in range(sides)]); f=(q[None]+(np.arange(N)*K*sides)[:,None,None]).reshape(-1,4)
    bb=None
    if boom is not None: bb=(v+boom[:,None,None]).reshape(-1,3)
    vr=np.repeat(rng.random(N) if var is None else var,K*sides); return mesh(name,v.reshape(-1,3),f,mt,True,vr,parent,bb,key=key)
def box(name,size,loc,mt,parent=None,bev=.0,rot=(0,0,0)):
    x,y,z=np.array(size)/2; v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]; f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=mesh(name,v,f,mt,bev>0,None,parent,loc=loc); o.rotation_euler=rot
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='NONE'
    return o
def grid(name,nx,ny,fn,mt,parent=None,uv=True):
    u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny),indexing='ij'); P=fn(u,v).reshape(-1,3)
    i=np.arange((nx-1)*ny).reshape(nx-1,ny)[:,:-1].ravel(); f=np.stack([i,i+ny,i+ny+1,i+1],1); return mesh(name,P,f,mt,True,None,parent,uv=np.stack([u.ravel(),v.ravel()],1))
def vnoise(x,y,s=0,oct=4):
    r=0;a=1;q=np.random.default_rng(int(s)); T=0
    for o in range(oct):
        L=q.random((64,64)); X=x*2**o+31.7*s;Y=y*2**o+17.3*s; xi=np.floor(X).astype(int);yi=np.floor(Y).astype(int);fx=X-xi;fy=Y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
        g=lambda a_,b_:L[(xi+a_)%64,(yi+b_)%64]; r=r+a*((g(0,0)*(1-fx)+g(1,0)*fx)*(1-fy)+(g(0,1)*(1-fx)+g(1,1)*fx)*fy); T+=a;a*=.5
    return r/T
def model(name,loc=(0,0,0),scale=10,rot=0,parent=None,only=None):
    f=f'{ASSETS}/models/{name}/{name}.blend'
    with bpy.data.libraries.load(f) as (a,b): b.objects=[x for x in a.objects if (only is None or only in x)]
    e=empty(loc,parent,name); e.scale=(scale,)*3; e.rotation_euler=(0,0,rot); obs=[o for o in b.objects if o]
    for o in obs:
        if o.type not in('MESH','EMPTY','CURVE') or '_LOD' in o.name and not o.name.endswith('LOD0'): continue
        link(o); 
        if o.parent is None: o.parent=e
    return e
# ---------- comida ----------
B2,B3,B5=ball(2),ball(3),ball(5)
def bend(b,k):
    v=b[0].copy(); v[:,1]+=k*v[:,0]**2-k*.4; return v,b[1]
RICE=(B3[0]*[1,.3,.28],B3[1]); BEAN=bend((B5[0]*[1,.58,.5],B5[1]),.38); PEA=(B5[0]*[1,.92,.8],B5[1])
def surf(h,x,y,e=.01):
    z=h(x,y); n=np.stack([-(h(x+e,y)-z)/e,-(h(x,y+e)-z)/e,np.ones_like(z)],1); return np.stack([x,y,z],1),n
def disk(n,r,c=(0,0),r0=0):
    a=rng.random(n)*2*np.pi; q=np.sqrt(rng.random(n)*(1-(r0/r)**2)+(r0/r)**2)*r; return c[0]+q*np.cos(a),c[1]+q*np.sin(a)
def mound(cx,cy,rx,ry,H,seed=1,p=.75,lump=.16):
    def h(x,y):
        d=((x-cx)/rx)**2+((y-cy)/ry)**2; return H*np.clip(1-d,0,1)**p*(1-lump+2*lump*vnoise(x*4+9,y*4+9,seed,2))
    return h
def boomv(n,amp=.5,up=.35): 
    d=rng.normal(size=(n,3))*[amp*.45,amp*.45,up*.5]; return d
def cover(name,h,x,y,base,size,mt,parent,tilt=.35,lift=0,sj=.12,boom=(.35,.3),layers=.02,zoff=0):
    n=len(x); P,N=surf(h,x,y); N=N+rng.normal(size=(n,3))*tilt; P[:,2]+=lift+rng.random(n)*layers+zoff
    return inst(name,base,P,rotm(N,rng.random(n)*6.283),size*(1+rng.normal(size=n)*sj),mt,parent,boomv(n,*boom))
def solid(name,h,cx,cy,rx,ry,mt,parent,shrink=.96,dz=-.02):
    def fn(u,v):
        a=v*2*np.pi; X=cx+rx*shrink*u*np.cos(a); Y=cy+ry*shrink*u*np.sin(a); return np.stack([X,Y,h(X,Y)+dz],-1)
    return grid(name,24,64,fn,mt,parent)
platez=lambda x,y: np.interp(np.hypot(x,y),[0,.75,.86,.95,1.22,1.33],[.03,.03,.045,.10,.17,.195])
def pool(name,cx,cy,rx,ry,z,mt,parent,seed=3,th=.035):
    def fn(u,v):
        a=v*2*np.pi; w=1+.16*(vnoise(np.cos(a)*1.5+5,np.sin(a)*1.5+5,seed,3)-.5)*2; X=cx+rx*u*w*np.cos(a); Y=cy+ry*u*w*np.sin(a); Z=z+th*np.sqrt(np.clip(1-u**6,0,1)); return np.stack([X,Y,np.maximum(Z,platez(X,Y)+.004+.02*np.sqrt(np.clip(1-u**6,0,1))) if name.startswith('salsa') else Z],-1)
    return grid(name,16,96,fn,mt,parent)
def M():
    d={}
    d['rice']=mat('arroz',[(.80,.74,.60),(.90,.86,.75)],.38,sss=.35,sssr=(1,.8,.5),vary=.1,scale=3,coat=.15)
    d['ricey']=mat('arroz_ach',[(.62,.27,.035),(.78,.40,.07)],.33,sss=.25,sssr=(1,.5,.15),vary=.22,scale=3,coat=.35)
    d['ricep']=mat('arroz_peg',[(.40,.13,.018),(.70,.31,.045)],.35,vary=.4,scale=3,coat=.55)
    d['beef']=mat('res',[(.19,.052,.022),(.35,.125,.052),(.46,.20,.095)],.42,vary=.35,scale=7,coat=.3,sss=.12,sssr=(1,.3,.15),bump=.08,bscale=60)
    d['beefraw']=mat('res_c',[(.20,.072,.036),(.33,.145,.078),(.45,.23,.135)],.45,vary=.25,scale=4,stretch=(1,3,3),coat=.25,sss=.12,sssr=(1,.35,.2),bump=.35,bscale=9)
    d['fibra']=mat('res_f',[(.135,.040,.017),(.225,.078,.034),(.31,.125,.06)],.42,vary=.35,scale=3,coat=.25,sss=.15,sssr=(1,.35,.2))
    d['stew']=mat('guisada',[(.085,.022,.009),(.20,.062,.022),(.31,.11,.04)],.33,vary=.35,scale=5,stretch=(1,1,3),coat=.7,bump=.7,bscale=13)
    d['pork']=mat('cerdo',[(.085,.022,.008),(.30,.10,.03),(.50,.21,.075),(.66,.38,.19)],.36,vary=.3,scale=5,stretch=(1,1,2.2),coat=.5,bump=.9,bscale=11)
    d['sauce']=mat('salsa',[(.20,.022,.006),(.33,.05,.011)],.13,coat=1,scale=4,bump=.18,bscale=9)
    d['bsauce']=mat('salsa_h',[(.13,.02,.012),(.21,.042,.022)],.13,coat=1,scale=4,bump=.15,bscale=9)
    d['bean']=mat('habichuela',[(.115,.008,.009),(.20,.018,.016)],.2,vary=.35,scale=3,coat=.8)
    d['pea']=mat('gandul',[(.12,.10,.025),(.19,.19,.045),(.24,.17,.055)],.38,vary=.4,scale=9,coat=.3,sss=.12,sssr=(.5,.6,.2))
    d['peag']=mat('gandul_v',[(.10,.30,.03),(.22,.50,.06)],.3,scale=3,coat=.6,sss=.2,sssr=(.4,.8,.2),bump=.08)
    d['red']=mat('aji_rojo',[(.30,.012,.006),(.46,.035,.010)],.3,vary=.3,scale=3,coat=.35,bump=.15,bscale=14,sss=.15,sssr=(1,.1,.05))
    d['green']=mat('aji_verde',[(.055,.12,.012),(.13,.22,.028)],.32,vary=.3,scale=3,coat=.35,bump=.15,bscale=14,sss=.1,sssr=(.4,.8,.1))
    d['yellow']=mat('aji_ama',[(.80,.40,.02),(.88,.52,.05)],.22,vary=.15,scale=3,coat=.6)
    d['onion']=mat('cebolla',[(.72,.60,.40),(.83,.74,.58)],.22,vary=.12,scale=3,coat=.5,sss=.4,sssr=(1,.8,.5))
    d['tomato']=mat('tomate',[(.56,.018,.008),(.70,.05,.018)],.14,scale=2,coat=.8,sss=.2,sssr=(1,.1,.05))
    d['tomin']=mat('tomate_in',[(.50,.03,.012),(.66,.09,.03),(.74,.30,.10)],.18,scale=7,coat=.8,sss=.3,sssr=(1,.2,.1),bump=.3)
    d['herb']=mat('cilantro',[(.03,.13,.012),(.07,.24,.025)],.45,vary=.3,scale=5)
    d['lett']=mat('lechuga',[(.16,.38,.05),(.35,.56,.13)],.4,scale=4,coat=.2,sss=.3,sssr=(.4,.8,.2),bump=.5,bscale=9)
    d['avo']=mat('aguacate',[(.62,.62,.18),(.50,.60,.13)],.38,scale=2,coat=.3,sss=.3,sssr=(.8,.8,.2))
    d['avos']=mat('aguacate_b',[(.16,.30,.03),(.10,.2,.02)],.4,scale=6,coat=.3)
    d['madu']=mat('maduro',[(.24,.06,.008),(.64,.27,.03),(.80,.42,.06)],.24,vary=.2,scale=3.2,coat=.8,bump=.3,bscale=10)
    d['tost']=mat('toston',[(.60,.32,.06),(.80,.53,.15),(.66,.38,.08)],.4,vary=.15,scale=7,coat=.25,bump=.9,bscale=12)
    d['olive']=mat('aceituna',[(.17,.20,.03),(.26,.28,.05)],.2,vary=.1,scale=3,coat=.8)
    d['plate']=mat('loza',(.86,.84,.79),.12,coat=.6)
    d['rim']=mat('loza_borde',(.045,.12,.22),.15,coat=.6)
    d['wood']=mat('madera',[(.16,.07,.03),(.30,.15,.06)],.45,scale=3,stretch=(1,1,8),bump=.15,coat=.2)
    d['brass']=mat('laton',(.75,.5,.18),.25,metal=1)
    d['alu']=mat('aluminio',[(.55,.55,.56),(.70,.70,.70)],.3,metal=1,scale=5,rvar=.12,bump=.04)
    d['iron']=mat('hierro',[(.025,.022,.02),(.06,.052,.047)],.42,metal=.6,scale=6,rvar=.15,bump=.12)
    d['clay']=mat('barro',[(.33,.115,.05),(.46,.19,.085)],.55,scale=4,bump=.12,coat=.25)
    return d
def plate(D,parent,r=1.35):
    s=r/1.35
    pr=[(0,.03),(.75,.03),(.86,.045),(.95,.10),(1.22,.17),(1.33,.195),(1.35,.185),(1.34,.165),(1.2,.13),(.95,.05),(.82,0),(.8,-.02),(.74,-.02),(.72,0),(0,0)]
    o=lathe('plato',[(a*s,b*s) for a,b in pr],D['plate'],128,parent=parent)
    lathe('borde',[(1.255*s,.1815*s),(1.27*s,.186*s),(1.295*s,.1915*s),(1.305*s,.1895*s)],D['rim'],128,parent=parent); return o
def strips(name,h,x,y,mt,parent,L=.42,w=.05,curl=.35,boom=(.4,.35),lift=.04):
    n=len(x); K=9; s=np.linspace(-.5,.5,K); a=rng.random(n)*6.28; c=curl*rng.normal(1,.3,n)*rng.choice([-1,1],n); l=L*rng.uniform(.7,1.2,n)
    dx=s[None]*l[:,None]; dy=c[:,None]*(s[None]**2)*l[:,None]*2; X=x[:,None]+dx*np.cos(a)[:,None]-dy*np.sin(a)[:,None]; Y=y[:,None]+dx*np.sin(a)[:,None]+dy*np.cos(a)[:,None]
    Z=np.maximum(h(X.ravel(),Y.ravel()).reshape(X.shape),(h(x,y)*.9)[:,None]-.1)+lift+(rng.random(n)*.05)[:,None]+(rng.normal(size=n)*.12)[:,None]*s
    return tubes(name,np.stack([X,Y,Z],2),w*rng.uniform(.8,1.2,n),mt,8,parent,boomv(n,*boom),flat=.38)
def shreds(name,h,n,R,c,mt,parent,L=.72,r=.0105,strands=6,boom=(.55,.4),K=10,zl=.09):
    x,y=disk(n,R,c); a0=rng.random(n)*6.28; cur=rng.normal(0,1.6,n); l=L*rng.uniform(.5,1.35,n); s=np.linspace(-.5,.5,K)
    ang=a0[:,None]+cur[:,None]*s; dx=np.cumsum(np.cos(ang),1)*(l/K)[:,None]; dy=np.cumsum(np.sin(ang),1)*(l/K)[:,None]; dx-=dx.mean(1)[:,None]; dy-=dy.mean(1)[:,None]
    X=x[:,None]+dx; Y=y[:,None]+dy; q=np.sqrt((X-c[0])**2+(Y-c[1])**2); f=np.minimum(1,R*1.12/np.maximum(q,1e-6)); X=c[0]+(X-c[0])*f; Y=c[1]+(Y-c[1])*f
    Z=h(X.ravel(),Y.ravel()).reshape(X.shape)+(rng.random(n)*zl)[:,None]+(rng.normal(size=n)*.10)[:,None]*s+.03*np.sin(s*7+a0[:,None])
    P=[];bo=[];vr=[]; bb=boomv(n,*boom); vv=rng.random(n)
    nx,ny=-np.sin(ang),np.cos(ang)
    for k in range(strands):
        o=(k-(strands-1)/2)*r*1.7; w=o*(1+.9*np.abs(s)*rng.uniform(.2,2.2,n)[:,None])+rng.normal(0,r*.3,(n,1)); zz=rng.normal(0,r*.8,(n,1))+rng.normal(0,.03,(n,1))*np.abs(s)
        P.append(np.stack([X+nx*w,Y+ny*w,Z+zz],2)); bo.append(bb+rng.normal(size=(n,3))*.03); vr.append(np.clip(vv+rng.normal(0,.14,n),0,1))
    return tubes(name,np.concatenate(P),r*rng.uniform(.7,1.25,n*strands),mt,5,parent,np.concatenate(bo),var=np.concatenate(vr))
def chunk_base(seed,sq=.62,n=7,amp=.16):
    b=ball(n); v=b[0]; v=np.sign(v)*np.abs(v)**sq; q=v*1.7+seed*3.1; d=vnoise(q[:,0]+q[:,2],q[:,1]-q[:,2]*.7,seed,3)-.5; return v*(1+amp*2*d)[:,None]*.8,b[1]
def chunks(name,h,x,y,size,mt,parent,shape=(1,.8,.7),boom=(.4,.3),lift=.1,vs=3,seed=5):
    os_=[]; n=len(x)
    for k in range(vs):
        i=np.arange(k,n,vs)
        if not len(i): continue
        P,N=surf(h,x[i],y[i]); P[:,2]+=lift; R=rotm(N+rng.normal(size=N.shape)*.35,rng.random(len(i))*6.28)
        os_.append(inst(name+str(k),chunk_base(seed+k),P,R,np.array(shape)[None]*(size*rng.uniform(.8,1.2,len(i)))[:,None],mt,parent,boomv(len(i),*boom)))
    return os_
def slices(name,pts,rx,ry,th,mt,parent,tilt=.25,seed=0,boom=(.3,.3)):
    b=ball(6); v=b[0].copy(); v=np.stack([v[:,0]*rx,v[:,1]*ry,np.sign(v[:,2])*np.abs(v[:,2])**.4*th],1); P=np.array(pts,float); n=len(P)
    return inst(name,(v,b[1]),P,rotm(np.tile([0,0,1.],(n,1))+rng.normal(size=(n,3))*tilt,rng.random(n)*6.28),rng.uniform(.9,1.1,n),mt,parent,boomv(n,*boom))
def leaves(name,h,x,y,size,mt,parent,lift=.05,boom=(.5,.4)):
    u=np.linspace(-1,1,4); V=np.array([[a,b*(1-.5*a*a)*.6,.25*(a*a+b*b)-.1] for a in u for b in u]); F=np.array([[i*4+j,i*4+4+j,i*4+5+j,i*4+j+1] for i in range(3) for j in range(3)])
    return cover(name,h,x,y,(V,F),size,mt,parent,.5,lift,.3,boom)
class Dish:
    """plato con capas; explode(k) lo desarma"""
    def __init__(s,root,layers): s.root=root; s.layers=layers   # (obj,altura,fuerza)
    def explode(s,k,spin=0,spread=1.0):
        for o,z,b in s.layers:
            o.location.z=z*k
            o.rotation_euler.z=spin*k*(.5+z*.25)
            if o.data.shape_keys: o.data.shape_keys.key_blocks['boom'].value=b*k*spread
def ropa_vieja(D,loc=(0,0,0),parent=None,q=1.0):
    r=empty(loc,parent,'ropa_vieja'); plate(D,r); L=[]; add=lambda o,z,b=1:[L.append((x,z,b)) for x in(o if isinstance(o,list) else [o])]
    hr=mound(.12,.50,.80,.50,.42,2); add(solid('rb',hr,.12,.50,.80,.50,D['rice'],r),.55,0); x,y=disk(int(3000*q),1); add(cover('arroz',hr,.12+x*.82,.50+y*.52,RICE,.052,D['rice'],r),.55,1)
    c=(-.08,-.32); hb=mound(*c,.82,.66,.46,4,.7,.25); hb2=lambda x,y:np.maximum(hb(x,y),platez(x,y)+.02)
    add(pool('salsa',*c,.90,.70,.045,D['sauce'],r),.12,0); add(solid('cb',hb,*c,.78,.62,D['beef'],r,dz=-.05),1.35,0)
    add(shreds('carne',hb2,int(520*q),.70,c,D['beef'],r),1.35,1)
    x,y=disk(15,.62,c); add(strips('ajir',hb2,x,y,D['red'],r,lift=.10),2.05); x,y=disk(12,.62,c); add(strips('ajiv',hb2,x,y,D['green'],r,lift=.10),2.3); x,y=disk(12,.62,c); add(strips('ceb',hb2,x,y,D['onion'],r,w=.026,lift=.10,L=.5),2.55)
    add(slices('maduros',[(.80,-.18,.17),(.94,.08,.2),(.70,-.46,.15),(.92,-.38,.24)],.27,.17,.055,D['madu'],r,.3),.95)
    x,y=disk(26,.6,c); add(leaves('cil',hb2,x,y,.035,D['herb'],r,.13),2.75); return Dish(r,L)
def gandules(D,loc=(0,0,0),parent=None,q=1.0):
    r=empty(loc,parent,'gandules'); plate(D,r); L=[]; add=lambda o,z,b=1:[L.append((x,z,b)) for x in(o if isinstance(o,list) else [o])]
    h=mound(0,0,1.0,.95,.62,3,.7,.14); add(solid('gb',h,0,0,1.0,.95,D['ricey'],r),.45,0); x,y=disk(int(6200*q),1.0); add(cover('arrozg',h,x,y*.96,RICE,.052,D['ricey'],r),.45,1)
    x,y=disk(int(190*q),.94); add(cover('gand',h,x,y,PEA,.050,D['pea'],r,.4,.028,.12,(.45,.3)),1.25)
    x,y=disk(15,.70); add(chunks('cerdo',h,x,y,.155,D['pork'],r,(1,.85,.75),lift=.07,seed=8),1.85)
    x,y=disk(14,.75); add(strips('pim',h,x,y,D['red'],r,L=.34,w=.04,lift=.05),2.35); x,y=disk(8,.75); add(cover('aceit',h,x,y,(B5[0]*[1.15,.85,.85],B5[1]),.075,D['olive'],r,.3,.05,.08,(.45,.3)),2.6)
    x,y=disk(40,.85); add(leaves('cil2',h,x,y,.033,D['herb'],r,.05),2.75); return Dish(r,L)
def bandera(D,loc=(0,0,0),parent=None,q=1.0):
    r=empty(loc,parent,'bandera'); plate(D,r); L=[]; add=lambda o,z,b=1:[L.append((x,z,b)) for x in(o if isinstance(o,list) else [o])]
    hr=mound(-.02,.44,.86,.54,.50,5); add(solid('db',hr,-.02,.44,.86,.54,D['rice'],r),.5,0); x,y=disk(int(3300*q),1); add(cover('arrozd',hr,-.02+x*.87,.44+y*.55,RICE,.052,D['rice'],r),.5,1)
    cb=(-.52,-.36); hb=mound(*cb,.56,.52,.20,6,.5,.2); add(pool('salsah',*cb,.60,.55,.05,D['bsauce'],r,8,.12),1.2,0); x,y=disk(int(120*q),.50,cb); add(cover('hab',hb,x,y*.95,BEAN,.088,D['bean'],r,.45,.045,.1,(.4,.3)),1.2)
    cm=(.50,-.36); hm=mound(*cm,.55,.5,.2,7,.5,.2); add(pool('salsam',*cm,.58,.52,.05,D['sauce'],r,9,.06),1.95,0); x,y=disk(13,.38,cm); add(chunks('guis',hm,x,y,.20,D['stew'],r,(1,.85,.75),lift=.08,seed=12),1.95)
    x,y=disk(7,.4,cm); add(strips('dp',hm,x,y,D['red'],r,L=.3,w=.035,lift=.17),2.35); x,y=disk(6,.4,cm); add(strips('dv',hm,x,y,D['green'],r,L=.3,w=.035,lift=.17),2.35)
    add(avocado(D,r),2.6); x,y=disk(18,.45,cm); add(leaves('cil3',hm,x,y,.033,D['herb'],r,.18),2.75); return Dish(r,L)
def avocado(D,r,c=(.92,.22),n=3):
    """tajadas de aguacate"""
    os_=[]
    for i in range(n):
        K=16; a=np.linspace(-1.25,1.25,K); R=.30; w=.085*np.cos(a*.98)**.6; P=np.stack([R*np.cos(a)-R,R*np.sin(a)*1.15,0*a],1); V=[];s=8
        for k in range(K):
            for j in range(s):
                t=2*np.pi*j/s; V.append(P[k]+[w[k]*np.cos(t)*np.cos(a[k]),w[k]*np.cos(t)*np.sin(a[k]),w[k]*.8*np.sin(t)])
        F=[[k*s+j,k*s+(j+1)%s,(k+1)*s+(j+1)%s,(k+1)*s+j] for k in range(K-1) for j in range(s)]
        V=np.array(V); e=Euler((.5,-.35,2.6+i*.12)).to_matrix(); V=V@np.array(e).T+[c[0]-.02*i,c[1]-.0-i*.13+.15,.24+.02*i]; o=mesh('avo',V,F,D['avo'],True,None,r,V+rng.normal(size=3)*.12); os_.append(o)
    return os_
def wedge(ang=1.15,n=10):
    """gajo de tomate: piel + dos caras de pulpa. devuelve (v,f),indice de material"""
    V=[];F=[];I=[]; m=6; th=np.linspace(-ang/2,ang/2,m+1); ph=np.linspace(-1.35,1.35,n+1)
    for a in th:
        for p in ph: V.append([math.cos(p)*math.cos(a),math.cos(p)*math.sin(a),.82*math.sin(p)])
    W=n+1
    for i in range(m):
        for j in range(n): F.append([i*W+j,(i+1)*W+j,(i+1)*W+j+1,i*W+j+1]); I.append(0)
    for sg,i in((0,0),(1,m)):
        b=len(V); 
        for r in(1,.72,.40,.06):
            for p in ph: a=th[i]; V.append([r*math.cos(p)*math.cos(a),r*math.cos(p)*math.sin(a)-(1 if sg else -1)*.05*math.sin(math.pi*r),.82*r*math.sin(p)])
        for q in range(3):
            for j in range(n): f=[b+q*W+j,b+(q+1)*W+j,b+(q+1)*W+j+1,b+q*W+j+1]; F.append(f[::-1] if sg else f); I.append(1)
    V=np.array(V); V[:,0]-=.5; return (V*.95,np.array(F)),np.array(I)
class Movers:
    """copias que viajan de P0 a P1, cada una con su tiempo; actualiza la malla por cuadro"""
    def __init__(s,name,base,P0,P1,R1,sc,t0,dur,mt,parent=None,arc=0,spin=6,mode='fall',jit=0,mi=None,grow=True):
        s.bv,bf=base; n=len(P1); s.P0=np.asarray(P0,float); s.P1=np.asarray(P1,float); s.R1=R1; s.sc=np.full((n,3),sc) if np.ndim(sc)==0 else np.broadcast_to(np.asarray(sc,float).reshape(n,-1),(n,3)); s.t0=np.broadcast_to(np.asarray(t0,float),(n,)); s.dur=np.broadcast_to(np.asarray(dur,float),(n,)); s.arc=np.broadcast_to(np.asarray(arc,float),(n,)); s.mode=mode
        ax=rng.normal(size=(n,3)); s.ax=ax/np.linalg.norm(ax,axis=1)[:,None]; s.sp=spin*rng.uniform(.4,1,n); s.jit=jit; s.ph=rng.random(n)*6.28; s.lv=np.einsum('nij,nkj->nki',s.R1,s.bv[None]*s.sc[:,None]) if s.bv.ndim==2 else np.einsum('nij,nkj->nki',s.R1,s.bv*s.sc[:,None])
        k=s.lv.shape[1]; f=(bf[None]+(np.arange(n)*k)[:,None,None]).reshape(-1,bf.shape[1]); s.o=mesh(name,(s.lv+s.P1[:,None]).reshape(-1,3),f,mt[0] if mi is not None else mt,True,np.repeat(rng.random(n),k),parent); s.grow=grow and mode=='fall' and spin>0 or (grow and mode=='fall' and jit<0)
        if mi is not None: [s.o.data.materials.append(x) for x in mt[1:]]; s.o.data.polygons.foreach_set('material_index',np.tile(mi,n).astype(np.int32))
    def set(s,t,extra=None):
        k=np.clip((t-s.t0)/s.dur,0,1); e=k**2 if s.mode=='fall' else k*k*k*(k*(6*k-15)+10); xy=k if s.mode=='fall' else e
        p=s.P0+(s.P1-s.P0)*np.stack([xy,xy,e],1); p[:,2]+=s.arc*4*k*(1-k)
        if s.jit: idle=(1-e)*s.jit; p[:,2]+=idle*np.sin(t*2.2+s.ph); p[:,0]+=idle*.5*np.sin(t*1.6+s.ph*2)
        a=(1-e)*s.sp; c,q=np.cos(a),np.sin(a); x,y,z=s.ax.T; C=1-c
        R=np.stack([np.stack([c+x*x*C,x*y*C-z*q,x*z*C+y*q],1),np.stack([y*x*C+z*q,c+y*y*C,y*z*C-x*q],1),np.stack([z*x*C-y*q,z*y*C+x*q,c+z*z*C],1)],1)
        g=np.clip(k/.10,0,1)[:,None,None] if s.grow else 1.0
        v=np.einsum('nij,nkj->nki',R,s.lv)*g+p[:,None]
        if extra is not None: v=extra(v,p,k)
        s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.update()
# ---------- banderas ----------
def flagmat(code):
    k='flag_'+code
    if k in _m: return _m[k]
    m=bpy.data.materials.new(k); m.use_nodes=True; g=G(m); _m[k]=m; p=g.n('BsdfPrincipled'); o=g.n('OutputMaterial')
    i=g.n('TexImage'); i.image=bpy.data.images.load(f'{HERE}/assets/{k}.png',check_existing=True); g.l(i.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.62; p.inputs['Sheen Weight'].default_value=.25; p.inputs['Specular IOR Level'].default_value=.25
    tc=g.n('TexCoord'); w=g.n('TexNoise',i_Scale=260); g.l(tc.outputs['UV'],w.inputs['Vector']); b=g.n('Bump',i_Strength=.12,i_Distance=.01); g.l(w.outputs[0],b.inputs['Height']); g.l(b.outputs[0],p.inputs['Normal'])
    t=g.n('BsdfTranslucent'); g.l(i.outputs[0],t.inputs[0]); x=g.n('MixShader',i_0=.22); g.l(p.outputs[0],x.inputs[1]); g.l(t.outputs[0],x.inputs[2]); g.l(x.outputs[0],o.inputs[0]); return m
class Flag:
    def __init__(s,code,loc,D,w=2.4,h=1.6,parent=None,pole=True,polez=2.9,ph=0):
        s.w,s.h,s.ph=w,h,ph; s.nx,s.ny=72,40; s.e=empty(loc,parent,'fl'+code); s.top=polez
        s.o=grid('bandera_'+code,s.nx,s.ny,lambda u,v:np.stack([u*w,0*u,v*h],-1),flagmat(code),s.e)
        if pole:
            lathe('asta',[(0,-3.2),(.045,-3.2),(.04,polez),(0,polez)],D['wood'],16,parent=s.e); lathe('bola',[(0,polez-.02),(.07,polez+.03),(.085,polez+.09),(.06,polez+.15),(0,polez+.18)],D['brass'],20,parent=s.e)
            lathe('base',[(0,.12),(.12,.11),(.2,.05),(.22,0)],D['brass'],24,parent=None).location=loc
        s.o.location=(.045,0,polez-h-.05 if pole else 0)
    def wave(s,t,amp=.10,speed=5.0,droop=.10):
        u,v=np.meshgrid(np.linspace(0,1,s.nx),np.linspace(0,1,s.ny),indexing='ij'); p=s.ph
        env=u**.8; a=2*np.pi
        y=amp*env*(np.sin(a*(1.35*u-.18*v)-speed*t+p)+.45*np.sin(a*(2.7*u+.35*v)-speed*1.6*t+p*2)+.22*np.sin(a*(.6*u+1.1*v)-speed*.7*t))*(s.w/2.4)
        dy=np.gradient(y,axis=0)*(s.nx-1)/s.w; x=np.cumsum(np.sqrt(np.clip(1/(1+dy**2),.2,1)),0)/(s.nx-1)*s.w; x-=x[0:1]
        z=v*s.h-droop*s.h*env**1.6*(.8+.2*np.sin(speed*.5*t+p))+.02*np.sin(a*u*1.5-speed*t+p)*env
        s.o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); s.o.data.update()
# ---------- vapor ----------
class Steam:
    def __init__(s,loc,w=1.7,h=2.6,parent=None,strength=.30,ph=0,n=2):
        m=bpy.data.materials.new('vapor'); m.use_nodes=True; g=G(m); tc=g.n('TexCoord'); s.mp=g.n('Mapping'); g.l(tc.outputs['UV'],s.mp.inputs[0]); s.mp.inputs['Scale'].default_value=(2.2,1.6,1)
        n0=g.n('TexNoise',i_Scale=1.6,i_Detail=2.5,i_Distortion=1.3); n0.noise_dimensions='4D'; s.n0=n0; g.l(s.mp.outputs[0],n0.inputs['Vector']); r=g.n('MapRange',i_From_Min=.47,i_From_Max=.78); g.l(n0.outputs['Fac'],r.inputs[0])
        sp=g.n('SeparateXYZ'); g.l(tc.outputs['UV'],sp.inputs[0])
        def f(sock,expr): # mascara a*x^..: parabola
            a=g.n('Math',operation='SUBTRACT',i_0=1.0); g.l(sock,a.inputs[1]); b=g.n('Math',operation='MULTIPLY'); g.l(sock,b.inputs[0]); g.l(a.outputs[0],b.inputs[1]); c=g.n('Math',operation='MULTIPLY',i_1=4.0); g.l(b.outputs[0],c.inputs[0]); q=g.n('Math',operation='POWER',i_1=expr); g.l(c.outputs[0],q.inputs[0]); return q.outputs[0]
        a=f(sp.outputs[0],1.6); b=f(sp.outputs[1],1.0); inv=g.n('Math',operation='SUBTRACT',i_0=1.15); g.l(sp.outputs[1],inv.inputs[1])
        cur=r.outputs[0]
        for q in(a,b,inv.outputs[0]): mu=g.n('Math',operation='MULTIPLY'); g.l(cur,mu.inputs[0]); g.l(q,mu.inputs[1]); cur=mu.outputs[0]
        s.k=g.n('Math',operation='MULTIPLY',i_1=strength); g.l(cur,s.k.inputs[0]); s.st=strength
        e=g.n('Emission',i_Color=(1,.96,.9,1),i_Strength=.9); tr=g.n('BsdfTransparent'); x=g.n('MixShader'); g.l(s.k.outputs[0],x.inputs[0]); g.l(tr.outputs[0],x.inputs[1]); g.l(e.outputs[0],x.inputs[2]); o=g.n('OutputMaterial'); g.l(x.outputs[0],o.inputs[0]); m.surface_render_method='BLENDED'
        s.ph=ph; s.os=[]
        for i in range(n):
            c=grid('vapor',2,2,lambda u,v:np.stack([(u-.5)*w,0*u,v*h],-1),m,parent); c.location=(loc[0],loc[1]-.35*i+.2,loc[2]); c.visible_shadow=False; s.os.append(c)
    def set(s,t,cam=None,k=1.0):
        s.n0.inputs['W'].default_value=s.ph+t*.35; s.mp.inputs['Location'].default_value=(s.ph,-t*.42,0); s.k.inputs[1].default_value=s.st*k
        for i,o in enumerate(s.os):
            if cam is not None: d=cam-np.array(o.matrix_world.translation); o.rotation_euler=(0,0,math.atan2(d[1],d[0])+math.pi/2+.25*i)
# ---------- naturaleza ----------
def palm(loc,h=22,parent=None,lean=(3,0),seed=0,s=1.0):
    q=np.random.default_rng(seed); e=empty(loc,parent,'palma'); K=20; u=np.linspace(0,1,K); P=np.stack([lean[0]*u**2,lean[1]*u**2,h*u],1)[None]
    tubes('tronco',P,(.42-.2*u)[None]*s*(1+.08*(np.arange(K)%2))[None],texmat('bark_brown_02',.25,val=1.3),12,e); top=P[0,-1]; V=[];F=[]
    for i in range(17):
        a=i*2.4+q.random()*.4; el=q.uniform(-.2,1.15); L=h*.36*q.uniform(.85,1.15); n=26; t=np.linspace(0,1,n); r=L*t*(1-.12*t); z=L*(np.sin(el)*t-(.55+.5*(1-el/1.2))*t*t); C=np.stack([r*np.cos(a),r*np.sin(a),z],1)+top; side=np.array([-math.sin(a),math.cos(a),0])
        for j in range(1,n-1):
            ll=L*.27*math.sin(math.pi*(.12+.86*t[j]))*q.uniform(.85,1.1); d=(C[j+1]-C[j-1]); d/=np.linalg.norm(d); wd=L/n*.40
            for sg in(-1,1):
                b=len(V); tip=C[j]+side*sg*ll*.86+d*ll*.5-np.array([0,0,ll*q.uniform(.25,.55)]); mid=(C[j]+tip)/2+np.array([0,0,ll*.06]); V+=[C[j]-d*wd*.5,C[j]+d*wd*.5,mid+d*wd*.8,mid-d*wd*.5,tip+d*wd*.1,tip-d*wd*.1]; F+=[[b,b+1,b+2,b+3],[b+3,b+2,b+4,b+5]]
    mesh('hojas',V,F,mat('hoja_palma',[(.035,.12,.015),(.10,.25,.035),(.17,.30,.05)],.42,scale=.35,vary=.2,coat=.15,sss=.0),False,np.repeat(q.random(len(V)//6),6),e); return e
def terrain(name,x0,x1,y0,y1,fn,mt,n=160,parent=None):
    return grid(name,n,n,lambda u,v:np.stack([x0+(x1-x0)*u,y0+(y1-y0)*v,fn(x0+(x1-x0)*u,y0+(y1-y0)*v)],-1),mt,parent)
def jungle():
    return mat('monte',[(.012,.045,.010),(.030,.095,.018),(.07,.16,.03),(.11,.20,.045)],.8,scale=.16,detail=8,bump=1.0,bscale=.9,spec=.15)
def sea(name='mar',size=900,loc=(0,0,0),col=((.004,.055,.085),(.01,.16,.19)),sc=.25):
    m=mat('agua',list(col),.09,scale=.012,bump=.35,bscale=sc,stretch=(1,2.2,1)); return box(name,(size,size,.2),loc,m)
# ---------- mundo, luz, camara ----------
def world(hdr,strength=1.0,rot=0,sky=None,tint=None):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); n=t.nodes.new; tc=n('ShaderNodeTexCoord'); mp=n('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,rot); e=n('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(f'{ASSETS}/hdri/{hdr}.hdr'); b=n('ShaderNodeBackground'); b.inputs[1].default_value=strength; o=n('ShaderNodeOutputWorld'); t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],b.inputs[0]); t.links.new(b.outputs[0],o.inputs[0])
    lp=n('ShaderNodeLightPath'); mr=n('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=strength; mr.inputs['To Max'].default_value=sky or strength; t.links.new(lp.outputs['Is Camera Ray'],mr.inputs[0]); t.links.new(mr.outputs[0],b.inputs[1])
    if tint: x=n('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); t.links.new(e.outputs[0],x.inputs[6]); t.links.new(x.outputs[2],b.inputs[0])
    return b
def sun(rot,e=4,col=(1,.86,.68),ang=.03):
    l=bpy.data.lights.new('sol','SUN'); l.energy=e; l.color=col; l.angle=ang; o=bpy.data.objects.new('sol',l); o.rotation_euler=rot; return link(o)
def area(loc,target,size,e,col=(1,1,1),parent=None):
    l=bpy.data.lights.new('area','AREA'); l.energy=e; l.color=col; l.size=size; o=bpy.data.objects.new('area',l); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return link(o,parent)
def point(loc,e,col,r=.1,parent=None):
    l=bpy.data.lights.new('pt','POINT'); l.energy=e; l.color=col; l.shadow_soft_size=r; o=bpy.data.objects.new('pt',l); o.location=loc; return link(o,parent)
class Cam:
    def __init__(s,lens=50,fstop=2.8):
        c=bpy.data.cameras.new('cam'); s.c=c; s.o=link(bpy.data.objects.new('cam',c)); bpy.context.scene.camera=s.o; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=lens; c.clip_end=3000; c.clip_start=.05; c.dof.use_dof=True; c.dof.aperture_fstop=fstop
    def look(s,pos,tgt,focus=None,roll=0,lens=None,fstop=None):
        p,t=Vector(pos),Vector(tgt); s.o.location=p; q=(t-p).to_track_quat('-Z','Y'); s.o.rotation_mode='QUATERNION'; s.o.rotation_quaternion=q@Euler((0,0,roll)).to_quaternion(); s.c.dof.focus_distance=(Vector(focus if focus is not None else tgt)-p).length
        if lens: s.c.lens=lens
        if fstop: s.c.dof.aperture_fstop=fstop
        s.pos=np.array(p)
def hand(t,a=1.0): # flotacion suave de camara
    return np.array([math.sin(t*.9)*.05+math.sin(t*1.7+1)*.02,math.sin(t*.7+2)*.03,math.sin(t*1.1+.5)*.035])*a
def path(t,keys):
    """keys [(t,pos,tgt)] con interpolacion suave"""
    if t<=keys[0][0]: return np.array(keys[0][1],float),np.array(keys[0][2],float)
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]: k=ease((t-a[0])/(b[0]-a[0])); return lerp(a[1],b[1],k),lerp(a[2],b[2],k)
    return np.array(keys[-1][1],float),np.array(keys[-1][2],float)
def setup(samples=32,scale=100,rt=True):
    s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'; s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.resolution_percentage=scale; s.render.fps=24
    e=s.eevee; e.taa_render_samples=samples; e.use_raytracing=rt; e.use_shadows=True; e.shadow_ray_count=int(os.environ.get('SRC','1')); e.shadow_step_count=6; e.light_threshold=.01
    e.ray_tracing_method='SCREEN'; e.ray_tracing_options.resolution_scale=os.environ.get('RTS','2'); e.fast_gi_method='GLOBAL_ILLUMINATION'; e.fast_gi_resolution=os.environ.get('RTS','2'); e.shadow_pool_size=os.environ.get('SHP','1024'); e.shadow_resolution_scale=1
    s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.exposure=0; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.compression=15; s.render.film_transparent=False
