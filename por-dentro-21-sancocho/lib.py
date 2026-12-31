import bpy,os,math,random,numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
A=os.environ['ASSETS']; REPO=os.path.dirname(os.path.abspath(__file__))
rad=math.radians; TAU=2*math.pi
ANIM=[]; ANCH={}; SHOTS=[]
def anim(f): ANIM.append(f); return f
def ss(a,b,x):
    x=min(1,max(0,(x-a)/(b-a))) if b!=a else float(x>=a); return x*x*(3-2*x)
def lerp(a,b,t): return a+(b-a)*t
def back(a,b,x): # entrada con rebote
    x=min(1,max(0,(x-a)/(b-a))); c=1.70158; return 1+(c+1)*(x-1)**3+c*(x-1)**2 if x>0 else 0
# ------------------------------------------------ mallas
def mesh(name,v,f,col=None,uv=None,smooth=True):
    v=np.asarray(v,'f4').reshape(-1,3); m=bpy.data.meshes.new(name)
    fs=[np.asarray(x,'i4') for x in (f if isinstance(f,list) else [f]) if len(x)]
    m.vertices.add(len(v)); m.vertices.foreach_set('co',v.ravel()); lo=np.concatenate([x.ravel() for x in fs]); tot=np.concatenate([np.full(len(x),x.shape[1],'i4') for x in fs])
    m.loops.add(len(lo)); m.loops.foreach_set('vertex_index',lo); m.polygons.add(len(tot)); m.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(tot)[:-1]]).astype('i4')); m.polygons.foreach_set('loop_total',tot)
    if uv is not None: l=m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.asarray(uv,'f4')[lo].ravel())
    m.update(calc_edges=True); m.validate()
    if col is not None: a=m.color_attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[np.asarray(col,'f4'),np.ones(len(v),'f4')].ravel())
    if smooth: m.shade_smooth()
    return m
def obj(name,data,mat=None,loc=(0,0,0),rot=(0,0,0),sc=1,parent=None):
    o=bpy.data.objects.new(name,data); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=(sc,)*3 if np.isscalar(sc) else sc
    if mat is not None and data is not None and not data.materials: data.materials.append(mat)
    if parent: o.parent=parent
    return o
def empty(name='e',loc=(0,0,0),rot=(0,0,0),sc=1,parent=None): return obj(name,None,None,loc,rot,sc,parent)
_F={}
def fdata(n):
    if n not in _F: z=np.load(f'{A}/npz/{n}.npz'); _F[n]=(z['v'],z['f'],z['c'])
    return _F[n]
_FM={}
def food(n,mat=None):
    if n not in _FM: v,f,c=fdata(n); m=mesh(n,v,f,c); m.materials.append(mat or M.food()); _FM[n]=m
    return _FM[n]
def lathe(prof,n=72,a0=0,a1=TAU):
    prof=np.array(prof,float); full=abs(a1-a0-TAU)<1e-6; k=n if full else n+1; a=a0+(a1-a0)*np.arange(k)/n
    v=np.stack([np.outer(np.cos(a),prof[:,0]),np.outer(np.sin(a),prof[:,0]),np.tile(prof[:,1],(k,1))],-1).reshape(-1,3); m=len(prof); i=np.arange(n)[:,None]; j=np.arange(m-1)[None]
    q=np.stack([i*m+j,((i+1)%k)*m+j,((i+1)%k)*m+j+1,i*m+j+1],-1).reshape(-1,4); return v,q
def tube(pts,r,n=10,cap=True):
    P=np.array(pts,float); r=np.full(len(P),r) if np.isscalar(r) else np.array(r,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9
    u=np.cross(T[0],[0,0,1]) if abs(T[0][2])<.9 else np.cross(T[0],[1,0,0]); V=[]
    for i in range(len(P)):
        u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u); w=np.cross(T[i],u); a=TAU*np.arange(n)/n; V.append(P[i]+r[i]*(np.outer(np.cos(a),u)+np.outer(np.sin(a),w)))
    i=np.arange(len(P)-1)[:,None]; j=np.arange(n)[None]; q=np.stack([i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j],-1).reshape(-1,4); v=np.concatenate(V)
    if cap: v=np.concatenate([v,P[:1],P[-1:]]); c=len(v)-2; b=(len(P)-1)*n; j=np.arange(n); return v,[q,np.concatenate([np.stack([np.full(n,c),(j+1)%n,j],1),np.stack([np.full(n,c+1),b+j,b+(j+1)%n],1)])]
    return v,[q]
def boxm(sx,sy,sz,bev=.0):
    import bmesh; b=bmesh.new(); bmesh.ops.create_cube(b,size=1); 
    for v in b.verts: v.co=Vector((v.co.x*sx,v.co.y*sy,v.co.z*sz))
    if bev: bmesh.ops.bevel(b,geom=list(b.edges),offset=bev,segments=2,affect='EDGES',profile=.5)
    m=bpy.data.meshes.new('box'); b.to_mesh(m); b.free(); return m
def box(sx,sy,sz,loc,mat,rot=(0,0,0),bev=.01,name='box',parent=None): return obj(name,boxm(sx,sy,sz,bev),mat,loc,rot,parent=parent)
def grid(nx,ny): # uv 0..1
    x,y=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny)); i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1)); a=(j*nx+i).ravel(); return np.stack([x.ravel(),y.ravel()],1),np.stack([a,a+1,a+nx+1,a+nx],1)
def merge(parts): # [(v,f(tri/quad array),c or None)]
    V,F3,F4,C,n=[],[],[],[],0
    for v,f,c in parts:
        V.append(v); C.append(c if c is not None else np.ones((len(v),3)))
        for x in (f if isinstance(f,list) else [f]): (F3 if x.shape[1]==3 else F4).append(x+n)
        n+=len(v)
    fs=[np.concatenate(x) for x in (F3,F4) if x]; return np.concatenate(V),fs,np.concatenate(C)
def setco(me,v): me.vertices.foreach_set('co',np.asarray(v,'f4').ravel()); me.update()
def ico(sub):
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1); b.verts.ensure_lookup_table(); v=np.array([x.co for x in b.verts]); f=np.array([[q.index for q in p.verts] for p in b.faces]); b.free(); return v,f
_r=np.random.RandomState(5); _N=_r.rand(256,256)
def vn(x,y): # ruido 2D suave
    x=np.asarray(x,float);y=np.asarray(y,float); i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;w=y-j;u=u*u*(3-2*u);w=w*w*(3-2*w); g=lambda a,b:_N[a%256,b%256]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-w)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*w
def fb(x,y,o=4): return sum(vn(x*2**k+k*17,y*2**k+k*31)/2**(k+1) for k in range(o))
# ------------------------------------------------ materiales
class M:
    c={}
    def new(n,met='DITHERED'):
        m=bpy.data.materials.new(n); m.use_nodes=True; m.surface_render_method=met; t=m.node_tree; return m,t.nodes,t.links,t.nodes['Principled BSDF']
    def solid(col,rough=.5,metal=0,name='s',emit=0,coat=0,sss=0,bump=0,bs=60,var=0):
        k=('s',tuple(col),rough,metal,emit,coat,sss,bump,bs,var)
        if k in M.c: return M.c[k]
        m,n,l,b=M.new(name); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
        if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
        if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.4,.25); b.inputs['Subsurface Scale'].default_value=.02
        if bump or var:
            c=n.new('ShaderNodeTexCoord'); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=bs; q.inputs['Detail'].default_value=4; l.new(c.outputs['Object'],q.inputs['Vector'])
            if bump: u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=bump; u.inputs['Distance'].default_value=.01; l.new(q.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
            if var: r=n.new('ShaderNodeMix'); r.data_type='RGBA'; r.inputs[6].default_value=(*[x*(1-var) for x in col],1); r.inputs[7].default_value=(*[min(1,x*(1+var)) for x in col],1); l.new(q.outputs[0],r.inputs[0]); l.new(r.outputs[2],b.inputs['Base Color'])
        M.c[k]=m; return m
    def food(rough=.36,coat=.38,sss=.18,bump=.16,name='comida',gain=1.0):
        k=('f',rough,coat,sss,bump,gain)
        if k in M.c: return M.c[k]
        m,n,l,b=M.new(name); a0=n.new('ShaderNodeVertexColor'); a0.layer_name='Col'; a=n.new('ShaderNodeGamma'); a.inputs[1].default_value=1.4; l.new(a0.outputs[0],a.inputs[0]); c=n.new('ShaderNodeTexCoord'); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=9; q.inputs['Detail'].default_value=6; l.new(c.outputs['Object'],q.inputs['Vector'])
        r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.72; r.inputs[3].default_value=.72*gain; r.inputs[4].default_value=1.18*gain; l.new(q.outputs[0],r.inputs[0])
        x=n.new('ShaderNodeVectorMath'); x.operation='SCALE'; l.new(a.outputs[0],x.inputs[0]); l.new(r.outputs[0],x.inputs['Scale']); l.new(x.outputs[0],b.inputs['Base Color'])
        u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=bump; u.inputs['Distance'].default_value=.03; l.new(q.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
        b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.06; b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.45,.2); b.inputs['Subsurface Scale'].default_value=.02
        M.c[k]=m; return m
    def tex(name,scale=1.,tint=(1,1,1),nor=1.,rough=1.,sat=1,val=1,haze=False,uv=False,rot=0,metal=0):
        k=('t',name,scale,tint,nor,rough,sat,val,haze,uv,rot,metal)
        if k in M.c: return M.c[k]
        m,n,l,b=M.new(name); c=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; mp.inputs['Rotation'].default_value=(0,0,rot)
        if uv: l.new(c.outputs['UV'],mp.inputs[0])
        else:
            g=n.new('ShaderNodeNewGeometry'); l.new(g.outputs['Position'] if uv is None else c.outputs['Object'],mp.inputs[0])
        def im(s,cs):
            i=n.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'{A}/tex/{name}_{s}.jpg',check_existing=True); i.image.colorspace_settings.name=cs
            if not uv: i.projection='BOX'; i.projection_blend=.2
            l.new(mp.outputs[0],i.inputs[0]); return i.outputs[0]
        h=n.new('ShaderNodeHueSaturation'); h.inputs[1].default_value=sat; h.inputs[2].default_value=val; l.new(im('diff','sRGB'),h.inputs['Color']); x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); l.new(h.outputs[0],x.inputs[6]); l.new(x.outputs[2],b.inputs['Base Color'])
        if nor:
            if uv: q=n.new('ShaderNodeNormalMap'); q.inputs[0].default_value=nor; l.new(im('nor','Non-Color'),q.inputs[1])
            else: q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.5*nor; q.inputs['Distance'].default_value=.02; l.new(im('diff','sRGB'),q.inputs['Height'])
            l.new(q.outputs[0],b.inputs['Normal'])
        r=n.new('ShaderNodeMath'); r.operation='MULTIPLY'; r.inputs[1].default_value=rough; l.new(im('rough','Non-Color'),r.inputs[0]); l.new(r.outputs[0],b.inputs['Roughness']); b.inputs['Metallic'].default_value=metal
        M.c[k]=m; return m
    def leaf(col,rough=.45,trans=.35,vc=True,name='hoja',haze=0,hcol=(.36,.52,.66)):
        k=('l',tuple(col),rough,trans,vc,haze)
        if k in M.c: return M.c[k]
        m,n,l,b=M.new(name); o=n['Material Output']; x=n.new('ShaderNodeVectorMath'); x.operation='MULTIPLY'; x.inputs[1].default_value=col
        a=n.new('ShaderNodeVertexColor'); a.layer_name='Col'; l.new(a.outputs[0],x.inputs[0]); l.new(x.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; s=b.outputs[0]
        if trans: t=n.new('ShaderNodeBsdfTranslucent'); y=n.new('ShaderNodeVectorMath'); y.operation='MULTIPLY'; y.inputs[1].default_value=(1.5,1.6,.5); l.new(x.outputs[0],y.inputs[0]); l.new(y.outputs[0],t.inputs[0]); z=n.new('ShaderNodeMixShader'); z.inputs[0].default_value=trans; l.new(s,z.inputs[1]); l.new(t.outputs[0],z.inputs[2]); s=z.outputs[0]
        if haze and not trans:
            tc=n.new('ShaderNodeNewGeometry'); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=2.4; q.inputs['Detail'].default_value=7; q.inputs['Roughness'].default_value=.68; l.new(tc.outputs['Position'],q.inputs['Vector']); mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.35; mr.inputs[2].default_value=.68; mr.inputs[3].default_value=.35; mr.inputs[4].default_value=1.55; l.new(q.outputs[0],mr.inputs[0]); w=n.new('ShaderNodeVectorMath'); w.operation='SCALE'; l.new(x.outputs[0],w.inputs[0]); l.new(mr.outputs[0],w.inputs['Scale']); l.new(w.outputs[0],b.inputs['Base Color']); u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=1; u.inputs['Distance'].default_value=.55; l.new(q.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
        if haze: s=M.hz(n,l,s,haze,hcol)
        l.new(s,o.inputs[0]); M.c[k]=m; return m
    def hz(n,l,s,dist,hcol):
        cd=n.new('ShaderNodeCameraData'); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=dist*.12; r.inputs[2].default_value=dist; r.inputs[3].default_value=0; r.inputs[4].default_value=.72; l.new(cd.outputs['View Distance'],r.inputs[0])
        e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*hcol,1); e.inputs[1].default_value=1; z=n.new('ShaderNodeMixShader'); l.new(r.outputs[0],z.inputs[0]); l.new(s,z.inputs[1]); l.new(e.outputs[0],z.inputs[2]); return z.outputs[0]
    def text(col=(1,1,1),emit=0): return M.solid(col,.35,0,'txt',emit,.4)
FONT={}
def text3d(s,size=.3,ext=.04,mat=None,loc=(0,0,0),rot=(rad(90),0,0),font='anton',parent=None,bev=.008):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=size; c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=2; c.align_x='CENTER'; c.align_y='CENTER'; c.font=bpy.data.fonts.load(f'{A}/fonts/{font}.ttf',check_existing=True); return obj('txt_'+s,c,mat,loc,rot,parent=parent)
def model(name,part=None,dec=None):
    k=('m',name)
    if k not in M.c:
        old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{A}/models/{name}/{name}.gltf'); new=[o for o in bpy.data.objects if o not in old]; M.c[k]={}
        for o in new:
            if o.type=='MESH': d=o.data; d.transform(Matrix.Diagonal((*o.matrix_world.to_scale(),1))); M.c[k][o.name.split('.')[0]]=d; d.use_fake_user=True
        for o in new: bpy.data.objects.remove(o,do_unlink=True)
    d=M.c[k]; return d if part is None else d[part]
# ------------------------------------------------ olla, caldo, fuego, vapor
RIM=.50; RP=.40
def potprof(): # exterior -> borde -> interior
    o=[(0,0),(.20,0),(.29,.015),(.345,.06),(.375,.13),(.392,.24),(.398,.36),(.40,.47),(.425,.485),(.432,.50),(.425,.512),(.385,.505),(.376,.47),(.374,.36),(.368,.24),(.35,.14),(.32,.075),(.27,.035),(.18,.022),(0,.022)]; return o
def metal():
    k='olla'
    if k in M.c: return M.c[k]
    m,n,l,b=M.new('aluminio'); c=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Object'],s.inputs[0]); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=7; q.inputs['Detail'].default_value=6; l.new(c.outputs['Object'],q.inputs['Vector'])
    a=n.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=.28; l.new(q.outputs[0],a.inputs[0]); l.new(s.outputs[2],a.inputs[2]); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.18; r.inputs[2].default_value=.42; l.new(a.outputs[0],r.inputs[0])
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(.035,.030,.027,1); x.inputs[7].default_value=(.74,.72,.69,1); pw=n.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=2.6; l.new(r.outputs[0],pw.inputs[0]); l.new(pw.outputs[0],x.inputs[0]); l.new(x.outputs[2],b.inputs['Base Color']); l.new(pw.outputs[0],b.inputs['Metallic'])
    rr=n.new('ShaderNodeMapRange'); rr.inputs[3].default_value=.75; rr.inputs[4].default_value=.30; l.new(r.outputs[0],rr.inputs[0]); l.new(rr.outputs[0],b.inputs['Roughness'])
    v=n.new('ShaderNodeTexVoronoi'); v.feature='SMOOTH_F1'; v.inputs['Scale'].default_value=16; l.new(c.outputs['Object'],v.inputs['Vector']); u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.16; u.inputs['Distance'].default_value=.012; l.new(v.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal']); M.c[k]=m; return m
def handles(parent,mat,angs=(0,math.pi)):
    for a in angs:
        t=np.linspace(-1,1,17); P=np.stack([.395+.085*np.sqrt(np.clip(1-t**4,0,1)),t*.105,.40+0*t],1); v,f=tube(P,.0135,10); obj('asa',mesh('asa',v,f),mat,rot=(0,0,a),parent=parent)
BROTH={'rd':((.44,.155,.014),(.70,.33,.040)),'pr':((.46,.165,.014),(.72,.345,.040)),'cu':((.45,.15,.013),(.71,.32,.038))}
def broth_mat(k):
    kk='caldo'+k
    if kk in M.c: return M.c[kk]
    m,n,l,b=M.new(kk); c1,c2=BROTH[k]; c=n.new('ShaderNodeTexCoord'); w=n.new('ShaderNodeValue'); w.name='T'
    q=n.new('ShaderNodeTexNoise'); q.noise_dimensions='4D'; q.inputs['Scale'].default_value=5; q.inputs['Detail'].default_value=5; q.inputs['Distortion'].default_value=1.2; l.new(c.outputs['Object'],q.inputs['Vector']); l.new(w.outputs[0],q.inputs['W'])
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(*c1,1); x.inputs[7].default_value=(*c2,1); rm=n.new('ShaderNodeMapRange'); rm.inputs[1].default_value=.32; rm.inputs[2].default_value=.68; l.new(q.outputs[0],rm.inputs[0]); l.new(rm.outputs[0],x.inputs[0])
    # gotas de grasa y cilantro
    v=n.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions='4D'; v.inputs['Scale'].default_value=26; v.inputs['Randomness'].default_value=1; l.new(c.outputs['Object'],v.inputs['Vector']); mw=n.new('ShaderNodeMath'); mw.operation='MULTIPLY'; mw.inputs[1].default_value=.35; l.new(w.outputs[0],mw.inputs[0]); l.new(mw.outputs[0],v.inputs['W'])
    d=n.new('ShaderNodeMapRange'); d.inputs[1].default_value=.22; d.inputs[2].default_value=.30; d.inputs[3].default_value=1; d.inputs[4].default_value=0; l.new(v.outputs[0],d.inputs[0]); y=n.new('ShaderNodeMix'); y.data_type='RGBA'; y.inputs[7].default_value=(.90,.48,.05,1); l.new(d.outputs[0],y.inputs[0]); l.new(x.outputs[2],y.inputs[6])
    g=n.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value=70; g.inputs['Detail'].default_value=1; l.new(c.outputs['Object'],g.inputs['Vector']); gr=n.new('ShaderNodeMapRange'); gr.inputs[1].default_value=.70; gr.inputs[2].default_value=.72; l.new(g.outputs[0],gr.inputs[0]); z=n.new('ShaderNodeMix'); z.data_type='RGBA'; z.inputs[7].default_value=(.06,.20,.02,1); l.new(gr.outputs[0],z.inputs[0]); l.new(y.outputs[2],z.inputs[6]); l.new(z.outputs[2],b.inputs['Base Color'])
    l.new(z.outputs[2],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.10
    u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.35; u.inputs['Distance'].default_value=.012; q2=n.new('ShaderNodeTexNoise'); q2.noise_dimensions='4D'; q2.inputs['Scale'].default_value=16; mw2=n.new('ShaderNodeMath'); mw2.operation='MULTIPLY'; mw2.inputs[1].default_value=3; l.new(w.outputs[0],mw2.inputs[0]); l.new(mw2.outputs[0],q2.inputs['W']); l.new(c.outputs['Object'],q2.inputs['Vector']); ad=n.new('ShaderNodeMath'); l.new(q2.outputs[0],ad.inputs[0]); l.new(d.outputs[0],ad.inputs[1]); l.new(ad.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=.10; b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.03; anim(lambda t:setattr(w.outputs[0],'default_value',t*.55)); M.c[kk]=m; return m
class Soup:
    """superficie hirviendo con piezas flotando"""
    def __init__(s,k,root,items,seed=0,z=.435,boil=1.,half=None):
        s.r=root; s.z=z; s.b=boil; nr,na=26,96; r=np.linspace(0,1,nr)**.8*.372; a=TAU*np.arange(na)/na; s.x=np.outer(r,np.cos(a)).ravel(); s.y=np.outer(r,np.sin(a)).ravel(); i=np.arange(nr-1)[:,None]; j=np.arange(na)[None]
        f=np.stack([i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na],-1).reshape(-1,4); s.me=mesh('caldo',np.stack([s.x,s.y,0*s.x+z],1),f); s.o=obj('caldo',s.me,broth_mat(k),parent=root); s.rim=(s.x**2+s.y**2)/.372**2
        rng=np.random.RandomState(seed); s.p=[]
        for (n,sc,x,y,rot,sink) in items: o=obj(n,food(n),None,(x,y,z),rot,sc*1.22,root); s.p.append((o,x,y,Euler(rot),sink,rng.rand(3)*TAU))
        bm=M.c.get('burb')
        if not bm:
            bm,n,l,b=M.new('burb'); b.inputs['Base Color'].default_value=(.95,.62,.20,1); b.inputs['Roughness'].default_value=.04; b.inputs['Alpha'].default_value=.42; b.inputs['Coat Weight'].default_value=1; b.inputs['Emission Color'].default_value=(.9,.5,.12,1); b.inputs['Emission Strength'].default_value=.12; M.c['burb']=bm
        v,q=lathe([(math.cos(a),math.sin(a)) for a in np.linspace(0,math.pi/2,9)],20); bme=bpy.data.meshes.get('burbuja') or mesh('burbuja',v,q); s.bub=[]
        for i in range(int(46*boil)):
            rr=.36*math.sqrt(rng.rand()); an=rng.rand()*TAU; s.bub.append((obj('b',bme,bm,parent=root),rr*math.cos(an),rr*math.sin(an),.35+.6*rng.rand(),rng.rand(),.008+.022*rng.rand()**2))
        s.spl=[]; anim(s.up)
    def h(s,x,y,t):
        return .0055*np.sin(x*31+t*5.1)*np.cos(y*27-t*4.3)+.004*np.sin(x*17-y*23+t*6.7)+.003*np.sin((x+y)*47+t*9)+sum(-.03*math.exp(-(t-t0)*2.6)*np.sin(np.clip((t-t0)*11-np.hypot(x-cx,y-cy)*46,-40,0)+(t-t0)*3)*np.exp(-np.hypot(x-cx,y-cy)*6) for t0,cx,cy in s.spl if 0<=t-t0<2)
    def up(s,t):
        if s.o.hide_render: return
        w=s.h(s.x,s.y,t)*(1-s.rim**6*.6)+s.rim**14*.006; setco(s.me,np.stack([s.x,s.y,s.z+w],1))
        for o,x,y,r,k,ph in s.p:
            x2=x+.006*math.sin(t*1.3+ph[0]); y2=y+.006*math.cos(t*1.1+ph[1]); o.location=(x2,y2,s.z-k+.8*float(s.h(np.array(x2),np.array(y2),t))+.004*math.sin(t*2.3+ph[2])); o.rotation_euler=(r.x+.05*math.sin(t*1.7+ph[1]),r.y+.05*math.cos(t*1.9+ph[2]),r.z+.03*math.sin(t+ph[0]))
        for o,x,y,T,ph,R in s.bub:
            c=(t/T+ph); f=c%1; k=int(c); q=(k*.618+ph)%1; an=q*TAU*3; xx,yy=x+.05*math.cos(an),y+.05*math.sin(an); m=R*min(1,f*1.5)**.6*(1 if f<.88 else 0); o.location=(xx,yy,s.z+float(s.h(np.array(xx),np.array(yy),t))); o.scale=(m+1e-5,m+1e-5,m*.85+1e-5)
    def splash(s,t0,x,y,n=16,seed=0):
        s.spl.append((t0,x,y)); rng=np.random.RandomState(int(t0*100)+seed); v,f=ico(1); me=bpy.data.meshes.get('gota') or mesh('gota',v,f)
        for i in range(n):
            a=rng.rand()*TAU; vr=.25+.55*rng.rand(); vz=1.1+1.3*rng.rand(); R=.006+.010*rng.rand(); o=obj('gota',me,M.solid((.85,.42,.07),.08,0,'gota',.1,1),parent=s.r)
            def u(t,o=o,a=a,vr=vr,vz=vz,R=R):
                d=t-t0; on=0<d<.62; o.hide_render=not on
                if on: o.location=(x+vr*d*math.cos(a),y+vr*d*math.sin(a),s.z+vz*d-4.9*d*d); o.scale=(R,R,R*1.4) if o.location.z>s.z-.01 else (0,0,0)
            anim(u)
def steam(root,z=.5,h=1.5,w=.9,n=4,dens=.30,vis=None,seed=0,col=(1,.97,.92)):
    """láminas de vapor con ruido animado, siempre de cara a la cámara"""
    out=[]
    for i in range(n):
        m,nn,l,b=M.new('vapor','BLENDED'); nn.remove(b); o=nn['Material Output']; m.use_transparency_overlap=True; c=nn.new('ShaderNodeTexCoord'); w1=nn.new('ShaderNodeValue'); w1.name='T'
        mp=nn.new('ShaderNodeCombineXYZ'); s=nn.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['UV'],s.inputs[0]); a=nn.new('ShaderNodeMath'); a.operation='SUBTRACT'; l.new(s.outputs[1],a.inputs[0]); l.new(w1.outputs[0],a.inputs[1]); l.new(s.outputs[0],mp.inputs[0]); l.new(a.outputs[0],mp.inputs[1]); mp.inputs[2].default_value=i*3.7+seed*1.3
        q=nn.new('ShaderNodeTexNoise'); q.noise_dimensions='4D'; q.inputs['Scale'].default_value=2.6; q.inputs['Detail'].default_value=5; q.inputs['Roughness'].default_value=.52; q.inputs['Distortion'].default_value=1.1; l.new(mp.outputs[0],q.inputs['Vector']); l.new(w1.outputs[0],q.inputs['W'])
        r=nn.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.44; r.inputs[2].default_value=.80; l.new(q.outputs[0],r.inputs[0])
        def mr(src,a0,a1,b0,b1): k=nn.new('ShaderNodeMapRange'); k.interpolation_type='SMOOTHSTEP'; k.inputs[1].default_value=a0; k.inputs[2].default_value=a1; k.inputs[3].default_value=b0; k.inputs[4].default_value=b1; l.new(src,k.inputs[0]); return k.outputs[0]
        def mul(x,y): k=nn.new('ShaderNodeMath'); k.operation='MULTIPLY'; l.new(x,k.inputs[0]); l.new(y,k.inputs[1]) if not np.isscalar(y) else setattr(k.inputs[1],'default_value',y); return k.outputs[0]
        al=mul(mul(mul(mul(r.outputs[0],mr(s.outputs[0],0,.42,0,1)),mr(s.outputs[0],.58,1,1,0)),mr(s.outputs[1],0,.16,0,1)),mr(s.outputs[1],.35,1,1,0)); al=mul(al,dens*2)
        e=nn.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=.85; tr=nn.new('ShaderNodeBsdfTransparent'); mx=nn.new('ShaderNodeMixShader'); l.new(al,mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],o.inputs[0])
        ww=w*(.8+.25*i/n); g,f=grid(2,2); me=mesh('vap',np.stack([(g[:,0]-.5)*ww,0*g[:,0],g[:,1]*h],1),f,uv=g); q2=obj('vapor',me,m,(0,0,z),parent=root); q2.visible_shadow=False; off=(-.22+.44*i/max(1,n-1)); out.append(q2)
        def u(t,q2=q2,w1=w1,i=i,off=off):
            w1.outputs[0].default_value=t*(.26+.05*i)+i*5+seed; cam=bpy.context.scene.camera.matrix_world.translation; p=q2.parent.matrix_world.translation if q2.parent else q2.location; a=math.atan2(cam.y-p.y,cam.x-p.x)+math.pi/2-(q2.parent.matrix_world.to_euler().z if q2.parent else 0); q2.rotation_euler=(0,0,a); d=Vector((math.sin(-a),math.cos(a),0)); q2.location=(-d.x*off,-d.y*off,z)
        anim(u)
    return out
def fire(root,seed=0,power=9):
    rng=np.random.RandomState(seed); lm=M.c.get('lena')
    if not lm:
        lm,n,l,b=M.new('lena'); c=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Object'],s.inputs[0]); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=12; q.inputs['Detail'].default_value=5; l.new(c.outputs['Object'],q.inputs['Vector']); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.02; r.inputs[2].default_value=.20; ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(s.outputs[0],ab.inputs[0]); l.new(ab.outputs[0],r.inputs[0])
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(.018,.014,.012,1); x.inputs[7].default_value=(.20,.115,.06,1); l.new(r.outputs[0],x.inputs[0]); l.new(x.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.9; u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.9; u.inputs['Distance'].default_value=.02; l.new(q.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
        g=n.new('ShaderNodeMapRange'); g.inputs[1].default_value=.52; g.inputs[2].default_value=.62; l.new(q.outputs[0],g.inputs[0]); iv=n.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1; l.new(r.outputs[0],iv.inputs[1]); mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY'; l.new(g.outputs[0],mm.inputs[0]); l.new(iv.outputs[0],mm.inputs[1]); m2=n.new('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=4; l.new(mm.outputs[0],m2.inputs[0]); b.inputs['Emission Color'].default_value=(1,.18,.02,1); l.new(m2.outputs[0],b.inputs['Emission Strength']); M.c['lena']=lm
    for i in range(6):
        a=i*TAU/6+rng.rand()*.4; t=np.linspace(0,1,9); L=.62; P=np.stack([.04+L*t,.02*np.sin(t*5+i),.01*np.cos(t*7)],1); v,f=tube(P,.036+.010*rng.rand()+.004*np.sin(t*9),9); obj('lena',mesh('lena',v,f),M.tex('bark_brown_02',2.6,(.62,.50,.42),1.3),(0,0,.075),(0,rad(4+5*rng.rand()),a),parent=root)
    fm=M.c.get('fuego')
    if not fm:
        fm,n,l,b=M.new('fuego','BLENDED'); n.remove(b); o=n['Material Output']; c=n.new('ShaderNodeTexCoord'); w=n.new('ShaderNodeValue'); oi=n.new('ShaderNodeObjectInfo'); s=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['UV'],s.inputs[0])
        def ma(op,x,y): k=n.new('ShaderNodeMath'); k.operation=op; [l.new(z,k.inputs[i]) if not np.isscalar(z) else setattr(k.inputs[i],'default_value',z) for i,z in enumerate((x,y))]; return k.outputs[0]
        cx=n.new('ShaderNodeCombineXYZ'); l.new(ma('MULTIPLY',s.outputs[0],2.2),cx.inputs[0]); l.new(ma('SUBTRACT',ma('MULTIPLY',s.outputs[1],1.3),ma('MULTIPLY',w.outputs[0],1.9)),cx.inputs[1]); l.new(ma('MULTIPLY',oi.outputs['Random'],50.),cx.inputs[2]); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=2.4; q.inputs['Detail'].default_value=3; q.inputs['Distortion'].default_value=.6; l.new(cx.outputs[0],q.inputs['Vector'])
        dx=ma('ABSOLUTE',ma('SUBTRACT',s.outputs[0],.5),0.); shp=ma('SUBTRACT',ma('SUBTRACT',1.05,ma('MULTIPLY',dx,2.3)),ma('MULTIPLY',s.outputs[1],1.0)); d=ma('ADD',shp,ma('MULTIPLY',ma('SUBTRACT',q.outputs[0],.55),2.3)); cr=n.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.22; e[0].color=(1,.05,.0,1); e[1].position=.80; e[1].color=(1,.62,.16,1); k=e.new(.5); k.color=(1,.24,.02,1); l.new(d,cr.inputs[0])
        em=n.new('ShaderNodeEmission'); l.new(cr.outputs[0],em.inputs[0]); em.inputs[1].default_value=1.45; tr=n.new('ShaderNodeBsdfTransparent'); al=n.new('ShaderNodeMapRange'); al.interpolation_type='SMOOTHSTEP'; al.inputs[1].default_value=.12; al.inputs[2].default_value=.55; al.inputs[4].default_value=.95; l.new(d,al.inputs[0]); fb_=n.new('ShaderNodeMapRange'); fb_.interpolation_type='SMOOTHSTEP'; fb_.inputs[2].default_value=.22; l.new(s.outputs[1],fb_.inputs[0]); mx=n.new('ShaderNodeMixShader'); l.new(ma('MULTIPLY',al.outputs[0],fb_.outputs[0]),mx.inputs[0]); l.new(tr.outputs[0],mx.inputs[1]); l.new(em.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],o.inputs[0]); anim(lambda t:setattr(w.outputs[0],'default_value',t)); M.c['fuego']=fm
    g,f=grid(2,2)
    for i in range(7):
        a=i*TAU/7; r=.26 if i else 0; ww=.30+.12*rng.rand(); hh=.34+.16*rng.rand(); me=mesh('llama',np.stack([(g[:,0]-.5)*ww,0*g[:,0],g[:,1]*hh],1),f,uv=g); o=obj('llama',me,fm,(r*math.cos(a),r*math.sin(a),.06),parent=root); o.visible_shadow=False
        def u(t,o=o): c=bpy.context.scene.camera.matrix_world.translation; p=o.matrix_world.translation; o.rotation_euler=(0,0,math.atan2(c.y-p.y,c.x-p.x)+math.pi/2-root.matrix_world.to_euler().z)
        anim(u)
    L=bpy.data.lights.new('luzfuego','POINT'); L.color=(1,.42,.12); L.shadow_soft_size=.12; o=obj('luzfuego',L,None,(0,-.66,.12),parent=root); L2=bpy.data.lights.new('luzfuego2','POINT'); L2.color=(1,.42,.12); L2.shadow_soft_size=.1; L2.use_shadow=False; obj('luzfuego2',L2,None,(0,.0,.16),parent=root)
    def u(t): k=1+.16*math.sin(t*17+seed)+.12*math.sin(t*29+seed*2)+.08*math.sin(t*43); L.energy=power*.8*k; L2.energy=power*.045*k
    anim(u)
def rock(seed,sc,mat,parent=None,loc=(0,0,0)):
    v,f=ico(3); r=np.random.RandomState(seed); o=r.rand(3)*50; d=1+.55*(fb(v[:,0]*1.4+o[0],v[:,1]*1.4+v[:,2]*1.1+o[1])-.5)+.25*(fb(v[:,2]*3+o[2],v[:,0]*3)-.5); return obj('piedra',mesh('piedra',v*d[:,None]*np.array([1,.85,.7]),f),mat,loc,(r.rand()*6,r.rand()*.4,r.rand()*6),sc,parent)
STONE=lambda:M.tex('stone_wall',2.2,(.60,.57,.54),.55)
POTZ=.30
ITEMS={ # nombre,escala,x,y,rot,hundido  (igual de cargadas las tres)
 'rd':[('yuca',.115,-.20,.10,(1.4,.2,.5),.012),('yuca',.10,.16,.22,(1.5,.1,2.2),.012),('platano',.13,.05,-.22,(1.35,.0,.9),.016),('platano',.12,-.24,-.13,(1.4,.2,2.4),.016),('maiz',.145,.21,-.07,(.5,.3,.2),.018),('maiz',.135,-.05,.25,(1.35,.2,1.2),.022),('auyama',.12,-.02,.02,(.3,.3,.8),.018),('auyama',.10,.29,.10,(.4,.2,.1),.018)],
 'pr':[('yuca',.115,.19,.12,(1.4,.2,-.5),.012),('yuca',.10,-.18,-.18,(1.5,.1,.9),.012),('maiz',.145,-.21,.09,(.45,-.3,.2),.018),('maiz',.135,.10,-.24,(1.35,.2,.2),.022),('auyama',.12,.02,.24,(.3,.3,.8),.018),('auyama',.11,.27,-.10,(.3,.5,.1),.018),('cerdo',.12,-.05,.02,(.3,.2,.6),.02),('platano',.12,-.29,-.05,(1.4,.2,1.4),.016)],
 'cu':[('yuca',.115,-.16,.18,(1.4,.2,1.5),.012),('yuca',.10,.24,-.12,(1.5,.1,.3),.012),('platano',.13,-.22,-.12,(1.35,.0,-.6),.016),('maiz',.145,.03,-.23,(.5,.1,.2),.018),('maiz',.135,.22,.13,(1.35,.2,2.6),.022),('auyama',.12,.01,.05,(.3,.3,.2),.018),('auyama',.10,-.02,.29,(.4,.2,.1),.018),('cerdo',.115,-.31,.06,(.4,.2,1.3),.02)]}
MEAT={'rd':[('res',.105,.10,.07,(.35,.2,.4),.012),('pollo',.12,-.12,-.05,(.2,.1,2.2),.010),('longaniza',.10,-.13,.24,(.2,0,1),.006)],'pr':[('maduro',.10,.06,.08,(.25,.1,.4),.006),('maduro',.095,-.10,-.09,(.2,-.2,1.6),.006),('res',.105,.16,-.02,(.3,.2,2.4),.012)],'cu':[('pollo',.12,.10,.0,(.2,.1,.4),.010),('res',.105,-.10,.02,(.3,.1,1.4),.012),('costilla',.085,-.05,-.12,(.3,0,.5),.008)]}
def pot(k,loc,items=None,seed=0,st=4,dens=.22,fuego=True,boil=1.):
    R=empty('olla_'+k,loc); 
    if fuego:
        fire(R,seed)
        for i in range(9): a=i*TAU/9+.3; rock(seed*20+i,.105+.02*(i%3),STONE(),R,(.47*math.cos(a),.47*math.sin(a),.05))
        for i in range(3): a=i*TAU/3+.52; rock(seed*20+40+i,.13,STONE(),R,(.31*math.cos(a),.31*math.sin(a),.16)).scale=(.10,.10,.21)
    P=empty('cuerpo',(0,0,POTZ),parent=R); v,f=lathe(potprof(),96); obj('olla',bpy.data.meshes.get('olla') or mesh('olla',v,f),metal(),parent=P); handles(P,metal()); s=Soup(k,P,(ITEMS[k]+MEAT[k]) if items is None else items,seed,boil=boil); s.R=R; s.P=P
    s.steam=steam(P,.44,1.35,.95,st,dens,seed=seed) if st else []; ANCH['olla_'+k]=lambda:P.matrix_world@Vector((0,0,.45)); return s
# ------------------------------------------------ banderas
def flag(k,loc,h=.62,pole=2.75,area=.60,wind=1.,z=None,seed=0,vispole=True):
    asp={'rd':1080/716,'pr':1080/716,'cu':1080/536}[k]; H=math.sqrt(area/asp); W_=H*asp; nx,ny=72,40; g,f=grid(nx,ny); top=pole-.05
    kk='tela'+k
    if kk not in M.c:
        m,n,l,b=M.new(kk); i=n.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'{REPO}/banderas/{k}.png',check_existing=True); i.extension='EXTEND'; c=n.new('ShaderNodeTexCoord'); l.new(c.outputs['UV'],i.inputs[0]); h1=n.new('ShaderNodeHueSaturation'); h1.inputs[1].default_value=1.12; h1.inputs[2].default_value=1.05; l.new(i.outputs[0],h1.inputs['Color']); l.new(h1.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.62; b.inputs['Sheen Weight'].default_value=.25
        w=n.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=130; w2=n.new('ShaderNodeTexWave'); w2.bands_direction='Y'; w2.inputs['Scale'].default_value=90; l.new(c.outputs['UV'],w.inputs[0]); l.new(c.outputs['UV'],w2.inputs[0]); ad=n.new('ShaderNodeMath'); l.new(w.outputs[1],ad.inputs[0]); l.new(w2.outputs[1],ad.inputs[1]); u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.10; u.inputs['Distance'].default_value=.002; l.new(ad.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
        t=n.new('ShaderNodeBsdfTranslucent'); l.new(h1.outputs[0],t.inputs[0]); x=n.new('ShaderNodeMixShader'); x.inputs[0].default_value=.30; l.new(b.outputs[0],x.inputs[1]); l.new(t.outputs[0],x.inputs[2]); e=n.new('ShaderNodeEmission'); l.new(h1.outputs[0],e.inputs[0]); e.inputs[1].default_value=.10; ads=n.new('ShaderNodeAddShader'); l.new(x.outputs[0],ads.inputs[0]); l.new(e.outputs[0],ads.inputs[1]); l.new(ads.outputs[0],n['Material Output'].inputs[0]); M.c[kk]=m
    R=empty('bandera_'+k,loc); me=mesh('band',np.c_[g[:,0]*W_,0*g[:,0],g[:,1]*H],f,uv=g); o=obj('bandera',me,M.c[kk],(-W_*.5,0,top-H),parent=R); xx,yy=g[:,0],g[:,1]
    if vispole: v,q=tube([(0,0,0),(0,0,pole*.5),(0,0,pole)],.017,12); obj('asta',mesh('asta',v,q),M.solid((.34,.20,.10),.5,bump=.3,bs=40,var=.3),(-W_*.5-.012,0,0),parent=R); sv,sf=ico(3); obj('bola',mesh('bola',sv,sf),M.solid((.75,.55,.2),.25,1),(-W_*.5-.012,0,pole),sc=.032,parent=R)
    def up(t):
        if o.hide_render: return
        T=t*wind+seed*1.7; a=xx**.8; ph=xx*W_*8.2-T*7.2; d=a*(.075*np.sin(ph+yy*1.3)+.030*np.sin(ph*1.9+yy*3.1+.8)+.012*np.sin(ph*3.7-yy*6)); sl=np.gradient(d.reshape(ny,nx),axis=1)/(W_/(nx-1)); X=np.cumsum(1/np.sqrt(1+sl**2),axis=1)*W_/(nx-1); X=X-X[:,:1]
        Z=yy*H-a*(.045+.02*np.sin(T*2.1))*(1.1-yy*.3)+.010*a*np.sin(ph*.9+1.2); setco(me,np.stack([X.ravel(),d,Z],1))
    anim(up); ANCH['bandera_'+k]=lambda:R.matrix_world@Vector((0,0,top-H/2)); R['w']=W_; return R
# ------------------------------------------------ vegetación y paisaje
def palm(loc,h=6,lean=.6,seed=0,n=20,L=2.5,hz=0):
    rng=np.random.RandomState(seed); la=rng.rand()*TAU; t=np.linspace(0,1,24); P=np.stack([lean*t**2*math.cos(la),lean*t**2*math.sin(la),h*t],1); R=empty('palma',loc); v,f=tube(P,.17-.075*t+.05*np.exp(-t*14)+.006*np.sin(np.arange(24)*3.1),12); obj('tronco',mesh('tronco',v,f),M.tex('palm_tree_bark',1.1),parent=R)
    parts=[]
    for i in range(n):
        az=i*2.399+rng.rand()*.3; up=1.15-1.75*(i/n)+.15*rng.rand(); l=L*(.85+.3*rng.rand()); s=np.linspace(0,1,30); ang=up-s**1.3*(1.35+.35*rng.rand()); dx=np.cumsum(np.cos(ang))*l/30; dz=np.cumsum(np.sin(ang))*l/30; c0=np.array([.12,.27,.045])*(.75+.5*rng.rand())*(np.array([1.7,1.25,.8]) if i>n*.8 else 1)
        V=[];F=[];C=[]
        for sd in(-1,1):
            for j in range(2,30):
                b=np.array([dx[j],0,dz[j]]); ll=.62*l/2.5*math.sin(min(1,(j/29)*1.06+.12)*math.pi)**.6+.06; dr=.45+.35*rng.rand(); wd=.028; tg=np.array([math.cos(ang[j]),0,math.sin(ang[j])]); d1=np.array([.45*tg[0],sd,.45*tg[2]-.10]); d1/=np.linalg.norm(d1); p1=b+d1*ll*.5; p2=p1+(d1+np.array([.1,0,-dr*1.3]))*ll*.5; k=len(V); V+=[b-tg*wd*.6,b+tg*wd*.6,p1-tg*wd,p1+tg*wd,p2]; F+=[[k,k+1,k+3,k+2]]; F.append([k+2,k+3,k+4,k+4]); cc=c0*(.85+.3*rng.rand()); C+=[cc*.8]*2+[cc]*2+[cc*1.25]
        V=np.array(V);F=np.array(F);C=np.array(C); rv,rf=tube(np.stack([dx,0*dx,dz],1),.022*(1-s*.85),5,cap=False); 
        ca,sa=math.cos(az),math.sin(az); Rz=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]]); q4=F[::2]; q3=F[1::2][:,:3]; parts.append((V@Rz.T,[q4,q3],C)); parts.append((rv@Rz.T,rf,np.tile(c0*1.5,(len(rv),1))))
    v,f,c=merge(parts); cr=obj('copa',mesh('copa',v,f,c),M.leaf((1,1,1),.42,.35,haze=hz),tuple(P[-1]),parent=R); m=M.solid((.20,.24,.05),.4); sv,sf=ico(2)
    for i in range(6): obj('coco',bpy.data.meshes.get('coco') or mesh('coco',sv*[1,1,1.2],sf),m,(P[-1][0]+.19*math.cos(i*1.05),P[-1][1]+.19*math.sin(i*1.05),h-.13),sc=.125,parent=R)
    ph=rng.rand()*6; anim(lambda t:setattr(cr,'rotation_euler',(.030*math.sin(t*1.3+ph),.035*math.sin(t*1.05+ph*2),.02*math.sin(t*.8+ph)))); return R
def banana(loc,h=2.2,seed=0,n=9,sc=1.):
    rng=np.random.RandomState(seed); R=empty('matas',loc,sc=sc); parts=[]; v,f=tube([(0,0,0),(.03,0,h*.5),(.0,.02,h)],[.13,.105,.07],12); parts.append((v,f,np.tile([.30,.36,.10],(len(v),1))))
    for i in range(n):
        az=i*2.399+rng.rand()*.4; up=1.35-.95*(i/n)+.1*rng.rand(); l=1.9*(.8+.35*rng.rand()); nx,ny=9,34; g,q=grid(nx,ny); s=g[:,1]; u=(g[:,0]-.5)*2; sv=np.linspace(0,1,ny); ang=up-sv**1.4*(1.5+.5*rng.rand()); X=np.cumsum(np.cos(ang))*l/ny; Z=np.cumsum(np.sin(ang))*l/ny; k=np.repeat(np.arange(ny),nx); st=.12; w=.27*np.clip((s-st)/(1-st),0,1)**.45*np.sqrt(np.clip(1-((s-st)/(1-st))**3.2,0,1))+.012; tear=np.repeat(rng.rand(ny)<.16,nx)*(np.abs(u)>.5)*.09
        zz=Z[k]-np.abs(u)**1.5*w*(.35+.25*np.sin(s*9+i))-tear+.02*np.sin(s*46)*np.abs(u); V=np.stack([X[k],u*w,zz],1); c=np.array([.13,.33,.045])*(.8+.4*rng.rand()); C=np.tile(c,(len(V),1))*(1+.9*np.exp(-(u*7)**2))[:,None]*(1+.12*np.sin(s*46))[:,None]; ca,sa=math.cos(az),math.sin(az); parts.append((V@np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]]).T+[0,0,h-.05],q,C))
    v,f,c=merge(parts); o=obj('matas',mesh('matas',v,f,c),M.leaf((1,1,1),.33,.4),parent=R); ph=rng.rand()*6; anim(lambda t:setattr(o,'rotation_euler',(.012*math.sin(t*1.6+ph),.014*math.sin(t*1.2+ph),0))); return R
def hills(ridges,seed=0,hcol=(.36,.52,.68),dist=230,trees=4200,mat=(1,1,1)):
    """ridges: [(y, altura, ancho_y, base)] montañas verdes con copas de árboles"""
    rng=np.random.RandomState(seed); bv,bf=ico(2); parts=[]; tp=[]
    for y0,H,wy,xs in ridges:
        nx,ny=130,36; g,q=grid(nx,ny); X=(g[:,0]-.5)*xs; Y=y0+(g[:,1])*wy; hh=lambda x,y:H*np.clip((y-y0)/wy,0,1)**.8*(.45+1.1*fb(x/xs*7+seed*3+y0,y/wy*1.3+seed,4))-.4; Z=hh(X,Y); C=np.stack([.085+.07*vn(X*.6,Y*.6),.19+.10*vn(X*.5+9,Y*.5),.035+0*X],1); parts.append((np.stack([X,Y,Z],1),q,C)); k=int(trees/len(ridges)); x=(rng.rand(k)-.5)*xs; y=y0+rng.rand(k)**.8*wy; tp+=[(a,b,c,y0) for a,b,c in zip(x,y,hh(x,y))]
    for x,y,z,y0 in tp:
        s=min(3.2,.040*y0+.12)*(.55+.8*rng.rand()); d=1+.95*(vn(bv[:,0]*2.6+x*7,bv[:,1]*2.6+bv[:,2]*2.3+y*5)-.5); v=bv*d[:,None]*np.array([s,s,s*(.75+.4*rng.rand())]); c=np.array([.075,.185,.03])*(.65+.8*rng.rand())*np.array([1+.7*rng.rand(),1,1]); parts.append((v+[x,y,z+s*.35],bf,np.tile(c,(len(bv),1))*(.72+.45*(bv[:,2:3]*.5+.5))))
    v,f,c=merge(parts); return obj('montanas',mesh('montanas',v,f,c),M.leaf(mat,.75,0,haze=dist,hcol=hcol))
def scatter(names,pts,sc=(.8,1.3),seed=0):
    rng=np.random.RandomState(seed); ms=[model(a,b) for a,b in names]
    for p in pts: s=lerp(*sc,rng.rand()); obj('planta',ms[rng.randint(len(ms))],None,p,(0,0,rng.rand()*6.3),s)
def ground(size,mat,amp=.05,sc=.5,loc=(0,0,0),flat=1.8,n=140):
    g,f=grid(n,n); x=(g[:,0]-.5)*size; y=(g[:,1]-.5)*size; d=np.clip((np.hypot(x,y)-flat)/3,0,1); return obj('suelo',mesh('suelo',np.stack([x,y,amp*(fb(x*sc+30,y*sc+30)-.5)*2*(.25+.75*d)],1),f),mat,loc)
def tufts(n,r0,r1,seed=0,center=(0,0),h=.16,col=(.12,.26,.04),avoid=None):
    rng=np.random.RandomState(seed); V=[];F=[];C=[]
    for i in range(n):
        while 1:
            a=rng.rand()*TAU; r=lerp(r0,r1,math.sqrt(rng.rand())); x,y=center[0]+r*math.cos(a),center[1]+r*math.sin(a)
            if avoid is None or not avoid(x,y): break
        for j in range(9):
            b=rng.rand()*TAU; hh=h*(.5+rng.rand()); l=hh*.55*rng.rand(); w=.006+.004*rng.rand(); ox,oy=x+.05*rng.randn(),y+.05*rng.randn(); dx,dy=math.cos(b),math.sin(b); k=len(V); V+=[(ox-dy*w,oy+dx*w,-.01),(ox+dy*w,oy-dx*w,-.01),(ox+dx*l*.4+dy*w*.7,oy+dy*l*.4-dx*w*.7,hh*.6),(ox+dx*l*.4-dy*w*.7,oy+dy*l*.4+dx*w*.7,hh*.6),(ox+dx*l,oy+dy*l,hh)]; F+=[[k,k+1,k+2,k+3]]; c=np.array(col)*(.6+.8*rng.rand())*np.array([1+.6*rng.rand(),1,1]); C+=[c*.5,c*.5,c,c,c*1.4]
    V=np.array(V);F=np.array(F);T=np.stack([F[:,3],F[:,2],F[:,0]+4],1); return obj('hierba',mesh('hierba',V,[F,T],np.array(C)),M.leaf((1,1,1),.55,.35))
def house(loc,w=4,d=3,h=2.4,col='blue',rot=0,roofc=(1,1,1),tint=None,detail=True):
    R=empty('casa',loc,(0,0,rot)); wl={'blue':lambda:M.tex('blue_painted_planks',.5,sat=1.5,val=2.4),'green':lambda:M.tex('green_rough_planks',.5,sat=1.5,val=2.2),'plank':lambda:M.tex('weathered_planks',.5,tint or (1,1,1)),'yellow':lambda:M.tex('yellow_plaster',.4,tint or (1,1,1)),'tint':lambda:M.tex('yellow_plaster',.45,tint,sat=.12,val=1.7)}[col](); box(w,d,h,(0,0,h/2),wl,parent=R,bev=.02); rm=M.tex('corrugated_iron_02',.45,roofc,1.2); wh=M.solid((.80,.76,.66),.7,bump=.2,bs=30,var=.12)
    for s in(-1,1): box(w+.7,d*.5/math.cos(.42)+.35,.05,(0,s*d*.26,h+d*.115),rm,(-s*.42,0,0),parent=R,bev=0)
    for s in(-1,1):
        v=np.array([(s*w/2,-d/2,h),(s*w/2,d/2,h),(s*w/2,0,h+d*.225)]); obj('hastial',mesh('h',v,np.array([[0,1,2]]),smooth=False),wl,parent=R)
    if detail:
        box(.95,.06,1.95,(-.2*w,-d/2-.02,.98),M.tex('weathered_planks',.8,(.55,.35,.22)),parent=R)
        for s in(-1,1): box(.08,.09,2.1,(-.2*w+s*.51,-d/2-.02,1.05),wh,parent=R)
        box(1.12,.09,.09,(-.2*w,-d/2-.02,2.05),wh,parent=R); x=.22*w; box(.85,.05,.85,(x,-d/2-.01,1.35),M.solid((.03,.025,.02),.6),parent=R)
        for s in(-1,1): box(.42,.05,.92,(x+s*.60,-d/2-.10,1.35),M.tex('green_rough_planks',.9,sat=1.6,val=1.3),(0,0,s*.55),parent=R)
        for a in((0,.48),(0,-.48)): box(1.0,.09,.08,(x,-d/2-.02,1.35+a[1]),wh,parent=R)
    return R
# ------------------------------------------------ utensilios y personajes
def ladle(mat=None,sc=1.,parent=None,loc=(0,0,0),wood=False):
    """cucharón: cazo en el origen, mango hacia +Z"""
    m=mat or (M.solid((.36,.19,.08),.45,bump=.25,bs=25,var=.3) if wood else M.solid((.78,.76,.72),.18,1,'acero',bump=.03,bs=30)); R=empty('cucharon',loc,sc=sc,parent=parent); a=np.linspace(0,math.pi/2,12); pr=[(.055*math.sin(x),-.045*math.cos(x)) for x in a]+[(.058,.002)]+[(.051*math.sin(x),-.041*math.cos(x)) for x in a[::-1]]; v,f=lathe(pr,40); obj('cazo',mesh('cazo',v,f),m,parent=R)
    t=np.linspace(0,1,22); P=np.stack([.054+.035*np.sin(t*math.pi)*(1-t),0*t,.0+.50*t],1); P=np.concatenate([P,[[.050,0,.525],[.028,0,.54],[.008,0,.525],[.012,0,.50]]]); v,f=tube(P,.0075 if not wood else .010,10); obj('mango',mesh('mango',v,f),m,parent=R); return R
class Pig:
    def __init__(s,loc,rot=0,sc=.5,bib=None,stache=None,tone=(1,1,1),seed=0):
        s.R=empty('puerco',loc,(0,0,rot),sc); mt=M.c.get('piel')
        if not mt:
            mt,n,l,b=M.new('pielpuerco'); a0=n.new('ShaderNodeVertexColor'); a0.layer_name='Col'; a=n.new('ShaderNodeGamma'); a.inputs[1].default_value=1.7; l.new(a0.outputs[0],a.inputs[0]); c=n.new('ShaderNodeTexCoord'); q=n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=5; q.inputs['Detail'].default_value=4; l.new(c.outputs['Object'],q.inputs['Vector']); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.35; r.inputs[2].default_value=.7; r.inputs[3].default_value=.86; r.inputs[4].default_value=1.05; l.new(q.outputs[0],r.inputs[0]); x=n.new('ShaderNodeVectorMath'); x.operation='SCALE'; l.new(a.outputs[0],x.inputs[0]); l.new(r.outputs[0],x.inputs['Scale']); l.new(x.outputs[0],b.inputs['Base Color'])
            mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(18,75,75); l.new(c.outputs['Object'],mp.inputs[0]); h=n.new('ShaderNodeTexNoise'); h.inputs['Scale'].default_value=1.6; l.new(mp.outputs[0],h.inputs['Vector']); u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.10; u.inputs['Distance'].default_value=.006; l.new(h.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal']); b.inputs['Roughness'].default_value=.5; b.inputs['Subsurface Weight'].default_value=.35; b.inputs['Subsurface Radius'].default_value=(1,.35,.25); b.inputs['Subsurface Scale'].default_value=.05; b.inputs['Sheen Weight'].default_value=.35; M.c['piel']=mt
        s.B=empty('cuerpo',(0,0,.86),parent=s.R); obj('cuerpo',food('pig_body',mt),parent=s.B); s.H=empty('cabeza',(.62,0,.20),parent=s.B); obj('cabeza',food('pig_head',mt),parent=s.H); s.L=[obj('pata',food('pig_leg',mt),None,(x,y,-.29),parent=s.B) for x in(.42,-.46) for y in(-.25,.25)]; sv,sf=ico(3); e=bpy.data.meshes.get('ojo') or mesh('ojo',sv,sf); s.E=[]
        for sd in(-1,1):
            obj('blanco',e.copy(),M.solid((.92,.90,.86),.12,0,'blanco',.05,.8),(.485,.165*sd,.185),(0,0,.32*sd),(.075,.082,.098),s.H); s.E.append(obj('iris',bpy.data.meshes.get('ojo2') or (lambda q:(setattr(q,'name','ojo2'),q)[1])(e.copy()),M.solid((.035,.014,.006),.04,0,'iris',0,1),(.533,.178*sd,.185),(0,0,.32*sd),(.040,.050,.062),s.H)); obj('brillo',bpy.data.meshes.get('ojo3') or (lambda q:(setattr(q,'name','ojo3'),q)[1])(e.copy()),M.solid((1,1,1),.2,0,'brillo',3),(.572,.170*sd,.213),sc=.012,parent=s.H)
        if stache: s.S=obj('bigote',food(stache,M.food(.55,.1,0,.5)),None,(.735,0,-.145),(0,rad(-6),0),.70,s.H)
        if bib:
            nx,ny=22,20; g,f=grid(nx,ny); u=(g[:,0]-.5)*2; w=g[:,1]; wd=lerp(.52,.30,(1-w)); an=u*wd*2.0; rr=.50+.03*(1-w)+.012*np.sin(u*9+3)*(1-w); V=np.stack([rr*np.cos(an)*.62+.30,rr*np.sin(an)*.98,-.52*(1-w)*(1-.25*np.abs(u)**2)+.02],1); me=mesh('babero',V,f,uv=g*[2.2,2.0]); so=obj('servilleta',me,M.tex('gingham_check',1.6,(1,1,1),.3,uv=True) if bib==1 else M.solid((.86,.84,.80),.85,bump=.3,bs=80),(.30,0,.02),parent=s.B); md=so.modifiers.new('s','SOLIDIFY'); md.thickness=.012; a=np.linspace(-1,1,60)*math.pi; v2,f2=tube(np.stack([.42*np.cos(a)+.0,.475*np.sin(a),.05*np.cos(a)+.0*a],1),.035,8); obj('cuello',mesh('cuello',v2,f2),so.data.materials[0],(.42,0,.05),(0,rad(-14),0),parent=s.B)
        s.ph=seed
    def walk(s,t,sp=9):
        for i,l in enumerate(s.L): l.rotation_euler=(0,.55*math.sin(t*sp+(0,math.pi,math.pi,0)[i]),0)
        s.B.location.z=.86+.035*abs(math.sin(t*sp)); s.B.rotation_euler=(.04*math.sin(t*sp),0,.05*math.sin(t*sp)); s.H.rotation_euler=(0,.06*math.sin(t*sp*2),.05*math.sin(t*sp))
    def idle(s,t,look=0,tilt=0,nod=0,sit=0):
        s.B.location.z=.86+.008*math.sin(t*3+s.ph)+.12*sit; s.B.rotation_euler=(0,-sit,0); s.H.rotation_euler=(tilt+.05*math.sin(t*1.7+s.ph),sit*.95+nod+.05*math.sin(t*2.3+s.ph*2),look+.06*math.sin(t*1.1+s.ph*3))
_CH={}
def person(name,loc,rot=0,sc=1.):
    if name not in _CH:
        with bpy.data.libraries.load(A+'/chars.blend') as (a,b): b.collections=[name]
        _CH[name]=b.collections[0]
    c=_CH[name]; bpy.context.scene.collection.children.link(c); R=[o for o in c.objects if o.name.startswith(name+'_root')][0]; R.location=loc; R.rotation_euler=(0,0,rot); R.scale=(sc,)*3; H=[o for o in c.objects if '_cabeza' in o.name][0]; B=[o for o in c.objects if o.type=='MESH' and o.data.attributes.get('cab')][0]; me=B.data; n=len(me.vertices); co=np.empty(n*3,'f'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); w=np.empty(n,'f'); me.attributes['cab'].data.foreach_get('value',w); p=np.array(H.location)
    def head(rx=0,ry=0,rz=0):
        E=Euler((rx,ry,rz)); H.rotation_euler=E; Rm=np.array(E.to_matrix()); q=(co-p)@Rm.T+p; setco(me,co+(q-co)*w[:,None])
    return R,head
def earrings(name):
    c=_CH[name]; H=[o for o in c.objects if '_cabeza' in o.name][0]; B=[o for o in c.objects if o.type=='MESH' and o.data.attributes.get('cab')][0]; co=np.array([v.co for v in B.data.vertices]); hb=np.array(H.location); k=co[(co[:,2]>hb[2]+.06)&(co[:,2]<hb[2]+.17)]; a=np.linspace(0,TAU,25)
    for s in(-1,1):
        p=k[np.argmax(k[:,0]*s)]; q=p-hb+[0,0,-.045]; v,f=tube(np.stack([0*a,.014*np.cos(a),.014*np.sin(a)-.012],1),.0024,8,False); obj('arete',mesh('arete',v,f),M.solid((.95,.66,.18),.2,1,'oro'),tuple(q),(0,0,.5*s),parent=H)
# ------------------------------------------------ mundo, luz y cámara
def world(hdr,strength=1.,rot=0,sun=None,sunc=(1,.86,.66),sune=4.,ang=1.2):
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(f'{A}/hdri/{hdr}.hdr'); c=n.new('ShaderNodeTexCoord'); m=n.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value=(0,0,rot); l.new(c.outputs['Generated'],m.inputs[0]); l.new(m.outputs[0],e.inputs[0]); b=n['Background']; sx=n.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Generated'],sx.inputs[0]); mr=n.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-.04; mr.inputs[2].default_value=.01; l.new(sx.outputs[2],mr.inputs[0]); mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(.20,.135,.08,1); l.new(mr.outputs[0],mx.inputs[0]); l.new(e.outputs[0],mx.inputs[7]); l.new(mx.outputs[2],b.inputs[0]); b.inputs[1].default_value=strength; w.use_sun_shadow=False if hasattr(w,'use_sun_shadow') else None
    if sun: L=bpy.data.lights.new('sol','SUN'); L.energy=sune*.95; L.color=sunc; L.angle=rad(ang); o=obj('sol',L); o.rotation_euler=Vector(sun).to_track_quat('Z','Y').to_euler()
def arealight(loc,tgt,size,energy,col=(1,.85,.65)):
    L=bpy.data.lights.new('area','AREA'); L.size=size; L.energy=energy*.35; L.color=col; o=obj('area',L,None,loc); o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def camera():
    c=bpy.data.cameras.new('cam'); c.sensor_fit='HORIZONTAL'; c.sensor_width=36; o=obj('cam',c); bpy.context.scene.camera=o; c.dof.use_dof=True; c.clip_end=900; c.clip_start=.03; return o
def shot(t0,t1,keys,f=2.8,ease=True,shake=.004,focus=None): SHOTS.append(dict(t0=t0,t1=t1,k=[(k[0],Vector(k[1]),Vector(k[2]),k[3]) for k in keys],f=f,e=ease,s=shake,focus=focus))
def camset(cam,t):
    s=[x for x in SHOTS if x['t0']<=t+1e-6<x['t1']]; s=s[0] if s else min(SHOTS,key=lambda x:min(abs(t-x['t0']),abs(t-x['t1']))); k=s['k']
    if t<=k[0][0]: p,q,h=k[0][1:]
    elif t>=k[-1][0]: p,q,h=k[-1][1:]
    else:
        i=max(j for j in range(len(k)) if k[j][0]<=t); a,b=k[i],k[i+1]; u=(t-a[0])/(b[0]-a[0]); u=u*u*(3-2*u) if s['e'] else u; p=a[1].lerp(b[1],u); q=a[2].lerp(b[2],u); h=lerp(a[3],b[3],u)
    sh=s['s']; p=p+Vector((sh*math.sin(t*2.1+1),sh*math.sin(t*1.7+2),sh*math.sin(t*2.6))); cam.location=p; cam.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); cam.data.lens=18/math.tan(rad(h)/2); cam.data.dof.focus_distance=((Vector(s['focus'](t)) if s['focus'] else q)-p).length; cam.data.dof.aperture_fstop=s['f']
def show(objs,a,b):
    """visible solo entre a y b (incluye hijos)"""
    L=[]
    def rec(o): L.append(o); [rec(c) for c in o.children]
    for o in (objs if isinstance(objs,(list,tuple)) else [objs]): rec(o)
    def u(t):
        h=not(a<=t<b)
        for o in L: 
            if o.hide_render!=h: o.hide_render=h
    ANIM.insert(0,u); u(-1); return L
def step(t):
    cam=bpy.context.scene.camera; camset(cam,t); bpy.context.view_layer.update()
    for f in ANIM: f(t)
    bpy.context.view_layer.update()
