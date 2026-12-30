import bpy, numpy as np, math, os, random
from mathutils import Vector, Matrix
ROOT=os.environ.get('ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A=lambda *p: os.path.join(ROOT,*p)
FPS=24
NAVY=(.0042,.0137,.042); RED=(.672,.0212,.0212); WHITE=(1,1,1); ICE=(.30,.55,1.0); AMB=(1.0,.48,.10); WARM=(1.0,.55,.20)
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def out(a,b,x): t=np.clip((x-a)/(b-a),0,1); return 1-(1-t)**3
def lerp(a,b,t): return a+(b-a)*t
HAND=[]
def reset(exposure=0.,volume=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); HAND.clear()
    s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT'; s.render.resolution_x=1080; s.render.resolution_y=1920; s.render.fps=FPS
    e=s.eevee; e.taa_render_samples=48; e.use_raytracing=True; e.ray_tracing_method='SCREEN'; e.ray_tracing_options.resolution_scale='2'; e.ray_tracing_options.use_denoise=True
    e.use_shadows=True; e.shadow_pool_size='256' if os.environ.get('FORCE') else '1024'; e.shadow_ray_count=2; e.shadow_step_count=6
    e.volumetric_tile_size='8'; e.volumetric_samples=64; e.volumetric_start=.1; e.volumetric_end=2000; e.use_volume_custom_range=True; e.use_volumetric_shadows=False
    s.view_settings.view_transform=os.environ.get('VT','Khronos PBR Neutral'); s.view_settings.exposure=exposure
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.compression=15
    return s
def bloom(s,strength=.35,threshold=1.,size=.6):
    s.eevee.shadow_pool_size='256' if os.environ.get('FORCE') else '1024'
    s.use_nodes=True; t=s.node_tree; t.nodes.clear(); r=t.nodes.new('CompositorNodeRLayers'); g=t.nodes.new('CompositorNodeGlare'); c=t.nodes.new('CompositorNodeComposite')
    g.glare_type='BLOOM'; g.quality='MEDIUM'
    for k,v in dict(Threshold=threshold,Strength=strength,Size=size).items():
        if k in g.inputs: g.inputs[k].default_value=v
    t.links.new(r.outputs[0],g.inputs[0]); t.links.new(g.outputs[0],c.inputs[0])
# ---- materiales
class M:
    def __init__(s,name='m',blend=False):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.o=s.n('ShaderNodeOutputMaterial')
        if blend: s.m.surface_render_method='BLENDED'
    def n(s,ty,**k):
        x=s.t.nodes.new(ty); ins=k.pop('ins',{})
        for a,b in k.items(): setattr(x,a,b)
        for a,b in ins.items(): s.set(x.inputs[a],b)
        return x
    def set(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        elif isinstance(v,(tuple,list)) and len(v)==3 and sock.type=='RGBA': sock.default_value=(*v,1)
        else: sock.default_value=v
    def math(s,op,a,b=0.,c=None):
        x=s.n('ShaderNodeMath',operation=op); s.set(x.inputs[0],a); s.set(x.inputs[1],b)
        if c is not None: s.set(x.inputs[2],c)
        return x.outputs[0]
    def mix(s,f,a,b,ty='MIX'):
        x=s.n('ShaderNodeMix',data_type='RGBA',blend_type=ty); s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def ramp(s,f,*st):
        x=s.n('ShaderNodeValToRGB'); r=x.color_ramp
        while len(r.elements)<len(st): r.elements.new(.5)
        for e,(p,c) in zip(r.elements,st): e.position=p; e.color=(*c,1) if len(c)==3 else c
        s.set(x.inputs[0],f); return x.outputs[0]
    def noise(s,vec=None,scale=5.,detail=4.,rough=.5,dim='3D',w=0.):
        x=s.n('ShaderNodeTexNoise',noise_dimensions=dim); 
        if vec is not None: s.set(x.inputs['Vector'],vec)
        s.set(x.inputs['Scale'],scale); s.set(x.inputs['Detail'],detail); s.set(x.inputs['Roughness'],rough)
        if dim=='4D': s.set(x.inputs['W'],w)
        return x.outputs[0]
    def bump(s,h,strength=.3,dist=1.): return s.n('ShaderNodeBump',ins={'Strength':strength,'Distance':dist,'Height':h}).outputs[0]
    def coord(s,k='Object'): return s.n('ShaderNodeTexCoord').outputs[k]
    def attr(s,name): return s.n('ShaderNodeAttribute',attribute_name=name)
    def img(s,path,vec=None,ext='EXTEND',cs=None):
        im=bpy.data.images.load(path,check_existing=True)
        if cs: im.colorspace_settings.name=cs
        x=s.n('ShaderNodeTexImage',image=im,extension=ext)
        if vec is not None: s.set(x.inputs[0],vec)
        return x
    def bsdf(s,**k):
        x=s.n('ShaderNodeBsdfPrincipled')
        for a,b in k.items(): s.set(x.inputs[a.replace('_',' ')],b)
        s.t.links.new(x.outputs[0],s.o.inputs[0]); return x
    def emit(s,col,st=1.,alpha=None):
        x=s.n('ShaderNodeEmission',ins={'Color':col,'Strength':st})
        if alpha is not None:
            tr=s.n('ShaderNodeBsdfTransparent'); mx=s.n('ShaderNodeMixShader'); s.set(mx.inputs[0],alpha); s.t.links.new(tr.outputs[0],mx.inputs[1]); s.t.links.new(x.outputs[0],mx.inputs[2]); x=mx
        s.t.links.new(x.outputs[0],s.o.inputs[0]); return x
    def driver(s,v0=0.): x=s.n('ShaderNodeValue'); x.outputs[0].default_value=v0; return x.outputs[0]
def pbr(name,col,rough=.5,metal=0.,**k): q=M(name); q.bsdf(Base_Color=col,Roughness=rough,Metallic=metal,**k); return q.m
def glow(name,col,st): q=M(name); q.emit(col,st); return q.m
# ---- objetos
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(loc=(0,0,0),parent=None): o=bpy.data.objects.new('e',None); o.location=loc; return link(o,parent)
def mesh(name,v,f,mat=None,smooth=False,uv=None,attrs={},parent=None,loc=(0,0,0)):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); 
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    for k,(dom,ty,d) in attrs.items():
        a=me.attributes.new(k,ty,dom); a.data.foreach_set('value' if ty=='FLOAT' else 'vector' if ty=='FLOAT_VECTOR' else 'color',np.asarray(d,np.float32).ravel())
    if smooth: me.shade_smooth()
    me.update(); o=bpy.data.objects.new(name,me); o.location=loc
    if mat: me.materials.append(mat)
    return link(o,parent)
class Geo:
    "acumula cajas, cilindros y perfiles en una sola malla"
    def __init__(s): s.v=[];s.f=[];s.n=0
    def add(s,v,f): v=np.asarray(v,float); s.v.append(v); s.f+= [tuple(i+s.n for i in q) for q in f]; s.n+=len(v)
    def box(s,c,d,rz=0.,m=None):
        x,y,z=np.array(d)/2; v=np.array([[a*x,b*y,e*z] for a in(-1,1) for b in(-1,1) for e in(-1,1)]); 
        if rz: c_,s_=math.cos(rz),math.sin(rz); v=v@np.array([[c_,s_,0],[-s_,c_,0],[0,0,1]])
        v=v+np.array(c); s.add(v if m is None else xf(v,m),[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    def tube(s,p0,p1,r0,r1=None,n=12,cap=True):
        r1=r0 if r1 is None else r1; p0,p1=np.array(p0,float),np.array(p1,float); d=p1-p0; d/=np.linalg.norm(d)+1e-9; u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
        a=np.arange(n)*2*np.pi/n; ring=np.cos(a)[:,None]*u+np.sin(a)[:,None]*w; f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        if cap: f+=[tuple(range(n))[::-1],tuple(range(n,2*n))]
        s.add(np.vstack([p0+ring*r0,p1+ring*r1]),f)
    def lathe(s,prof,c=(0,0,0),n=24,m=None):
        if n>=56:
            from scipy.interpolate import PchipInterpolator as PC
            q=np.array(prof,float); k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; prof=PC(k,q)(np.linspace(0,k[-1],70)); n=96
        a=np.arange(n)*2*np.pi/n; v=np.array([[r*math.cos(t),r*math.sin(t),z] for r,z in prof for t in a]); k=len(prof)
        v=v if m is None else xf(v,m); s.add(v+np.array(c),[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)])
    def loft(s,rings,cap=True):
        n=len(rings[0]); f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(rings)-1) for i in range(n)]
        if cap: f+=[tuple(range(n))[::-1],tuple(range((len(rings)-1)*n,len(rings)*n))]
        s.add(np.vstack(rings),f)
    def prism(s,poly,z0,z1,m=None):
        p=np.asarray(poly,float); n=len(p); v=np.vstack([np.c_[p,np.full(n,z0)],np.c_[p,np.full(n,z1)]]); s.add(v if m is None else xf(v,m),[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
    def obj(s,name,mat,smooth=False,bevel=0,parent=None,loc=(0,0,0)):
        o=mesh(name,np.vstack(s.v),s.f,mat,parent=parent,loc=loc)
        if smooth: o.data.shade_smooth(); 
        if smooth or bevel:
            if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=2; b.limit_method='ANGLE'
            o.data.set_sharp_from_angle(angle=math.radians(38)) if smooth else None
        return o
def xf(v,m): m=np.array(m); return v@m[:3,:3].T+m[:3,3]
def camera(lens=35,dof=None,f=2.8,clip=(.05,6000)):
    c=bpy.data.cameras.new('c'); o=link(bpy.data.objects.new('cam',c)); bpy.context.scene.camera=o; c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_start,c.clip_end=clip
    if dof: c.dof.use_dof=True; c.dof.focus_distance=dof; c.dof.aperture_fstop=f
    return o
def look(o,loc,tgt,roll=0.):
    loc,tgt=Vector(loc),Vector(tgt); q=(tgt-loc).to_track_quat('-Z','Y'); o.location=loc; o.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
def shake(t,a,seed=0): return a*np.array([math.sin(t*7.1+seed)+.5*math.sin(t*13.3+1+seed),math.sin(t*6.3+2+seed)+.5*math.sin(t*11.7+seed),math.sin(t*8.7+4+seed)+.5*math.sin(t*14.1+3+seed)])
def light(kind,loc,energy,col=WHITE,size=1.,tgt=None,**k):
    l=bpy.data.lights.new('l',kind); o=link(bpy.data.objects.new('l',l)); o.location=loc; l.energy=energy; l.color=col
    if kind=='AREA': l.size=size
    elif kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    for a,b in k.items(): setattr(l,a,b)
    if tgt is not None: look(o,loc,tgt)
    return o
def world(strength=.25,hdri='dikhololo_night',tint=(.45,.62,1.),rot=0.,hdr=True,col=(.004,.010,.028),fog=0.,fogcol=(.35,.5,.8),pitch=0.):
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; t=w.node_tree; bg=t.nodes['Background']
    if hdr:
        tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(pitch,0,rot); e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(A('tex/'+hdri+'.hdr'),check_existing=True)
        mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*tint,1)
        t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],mx.inputs[6]); t.links.new(mx.outputs[2],bg.inputs[0])
    else: bg.inputs[0].default_value=(*col,1)
    bg.inputs[1].default_value=strength
    if fog:
        v=t.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value=fog; v.inputs['Color'].default_value=(*fogcol,1); v.inputs['Anisotropy'].default_value=.3; t.links.new(v.outputs[0],t.nodes['World Output'].inputs[1])
    return w
def gradsky(top=(.002,.006,.018),hor=(.03,.07,.16),strength=1.,stars=1.,moon=None,mcol=(.75,.85,1.),msize=.03,haze=.35):
    "cielo nocturno propio: degradado, estrellas, nubes suaves y luna con halo"
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; q=M.__new__(M); q.t=w.node_tree; bg=q.t.nodes['Background']
    d=q.n('ShaderNodeTexCoord').outputs['Generated']; z=q.n('ShaderNodeSeparateXYZ',ins={0:d}).outputs[2]; az=q.math('ABSOLUTE',z)
    c=q.ramp(az,(0,hor),(.12,tuple(lerp(np.array(hor),np.array(top),.55))),(.5,top))
    st=q.n('ShaderNodeTexVoronoi',ins={'Vector':d,'Scale':170.}); sd=q.math('LESS_THAN',st.outputs['Distance'],.055); sb=q.math('MULTIPLY',sd,q.math('POWER',q.n('ShaderNodeSeparateColor',ins={0:st.outputs['Color']}).outputs[0],6.)); sb=q.math('MULTIPLY',sb,q.math('MULTIPLY',q.math('SMOOTH_MIN',az,.4,.1),6*stars))
    mp=q.n('ShaderNodeMapping',ins={'Vector':d,'Scale':(1.2,1.2,5.)}); cl=q.noise(mp.outputs[0],2.4,8.,.58); cm=q.ramp(cl,(.45,(0,0,0)),(.72,(1,1,1)))
    c=q.mix(1.,c,q.n('ShaderNodeCombineColor',ins={0:sb,1:sb,2:sb}).outputs[0],'ADD'); c=q.mix(q.math('MULTIPLY',cm,.7),c,tuple(np.array(hor)*.55+np.array(top)))
    if moon is not None:
        v=Vector(moon).normalized(); dt=q.n('ShaderNodeVectorMath',operation='DOT_PRODUCT',ins={0:d,1:tuple(v)}).outputs['Value']; an=q.math('ARCCOSINE',q.math('MINIMUM',dt,.999999))
        disc=q.math('SUBTRACT',1.,q.math('SMOOTHSTEP' if False else 'GREATER_THAN',an,msize)); crat=q.math('ADD',.55,q.math('MULTIPLY',q.noise(d,38.,4.,.6),.8))
        halo=q.math('MULTIPLY',q.math('POWER',2.718,q.math('MULTIPLY',an,-9.)),haze); h2=q.math('MULTIPLY',halo,q.math('ADD',.4,q.math('MULTIPLY',cl,1.4)))
        c=q.mix(1.,c,q.mix(h2,(0,0,0),mcol),'ADD'); mm=q.math('MULTIPLY',disc,crat); q_=q.n('ShaderNodeVectorMath',operation='SCALE',ins={0:mcol}); q.set(q_.inputs['Scale'],q.math('MULTIPLY',mm,7.)); c=q.mix(1.,c,q_.outputs[0],'ADD')
    q.set(bg.inputs[0],c); bg.inputs[1].default_value=strength; return w
def text(body,size=1.,mat=None,font='fonts/Anton.ttf',extrude=.05,loc=(0,0,0),rot=(math.pi/2,0,0),align='CENTER',bevel=.01,parent=None):
    c=bpy.data.curves.new('t','FONT'); c.body=body; c.size=size; c.extrude=extrude; c.bevel_depth=bevel; c.align_x=align; c.align_y='BOTTOM_BASELINE'; c.font=bpy.data.fonts.load(A(font),check_existing=True)
    o=link(bpy.data.objects.new('t',c),parent); o.location=loc; o.rotation_euler=rot
    if mat: c.materials.append(mat)
    return o
# ---- banderas de tela
ASP=dict(Mexico=1080/612,Colombia=1080/716,Venezuela=1080/716,Republica_Dominicana=1080/716)
def flagmat(name,em=.0):
    q=M('fl_'+name); uv=q.n('ShaderNodeUVMap').outputs[0]; im=q.img(A('assets',name+'.png'),uv); weave=q.n('ShaderNodeTexWave',ins={'Vector':uv,'Scale':260.,'Distortion':0.},bands_direction='X').outputs[1]; w2=q.n('ShaderNodeTexWave',ins={'Vector':uv,'Scale':160.},bands_direction='Y').outputs[1]
    b=q.bsdf(Base_Color=im.outputs[0],Roughness=.72,Sheen_Weight=.25,Sheen_Roughness=.4,Normal=q.bump(q.math('ADD',weave,w2),.10,.004)); b.inputs['Specular IOR Level'].default_value=.25
    if em: q.set(b.inputs['Emission Color'],im.outputs[0]); b.inputs['Emission Strength'].default_value=em
    return q.m
def flag(name,h=1.,loc=(0,0,0),rz=0.,pole=None,seed=0.,amp=1.,em=0.,parent=None,freq=1.,polemat=None,sag=.08):
    "bandera ondeando; el asta queda en x=0 y la tela va hacia +x. loc = esquina inferior del asta"
    w=h*ASP[name]; nx,ny=110,60; u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny)); V=np.c_[(u*w).ravel(),0*u.ravel(),(v*h).ravel()]; F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    uv=[(u.ravel()[k],v.ravel()[k]) for f in F for k in f]; e=empty(loc,parent); e.rotation_euler=(0,0,rz); o=mesh('flag_'+name,V,F,flagmat(name,em),True,uv,parent=e)
    def up(t):
        t=t*freq+seed*3.7; k=u*w/h; a=amp*h*(.02+.13*u**.8)
        ph=5.2*k-6.4*t; y=a*(np.sin(ph+.9*v)+.45*np.sin(2.1*ph*.8-1.3*v+1.7+seed)+.22*np.sin(8.3*k+3.1*v-9.2*t+seed)); 
        x=u*w*(.955-.02*np.sin(t*1.3+seed))-.35*a*np.cos(ph+.9*v)*u; z=v*h-sag*h*u**1.6*(1+.35*np.sin(1.7*t+seed))+.03*h*u*np.sin(ph*.7+2*v)
        o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); o.data.update()
    HAND.append(up)
    if pole:
        g=Geo(); r=h*.022; g.tube((-r,0,h*1.06-pole),(-r,0,h*1.06),r,r*.8,16); g.lathe([(0,h*1.06),(r*1.8,h*1.075),(r*2.1,h*1.10),(r*1.4,h*1.13),(0,h*1.14)],(-r,0,0),16)
        g.obj('asta',polemat or pbr('asta',(.75,.78,.82),.25,1.),True,parent=e)
    e['w']=w; return e
def sea(size=900,center=(0,0,0),res=13,span=90,scale=1.,wind=9.,col=(.004,.014,.03),rough=.09,chop=.9,bump=.35,seed=1):
    "mar con modificador de oceano + ondas finas en el sombreador"
    n=max(1,int(round(size/span))); me=bpy.data.meshes.new('mar'); o=link(bpy.data.objects.new('mar',me)); m=o.modifiers.new('o','OCEAN'); m.geometry_mode='GENERATE'; m.repeat_x=m.repeat_y=n; m.resolution=m.viewport_resolution=res; m.spatial_size=span; m.size=1.; m.wave_scale=scale; m.wind_velocity=wind; m.choppiness=chop; m.random_seed=seed; m.wave_scale_min=.02
    o.location=(center[0]-n*span/2+span/2,center[1]-n*span/2+span/2,center[2])
    q=M('mar'); g=q.n('ShaderNodeNewGeometry').outputs['Position']; T=q.driver(); n1=q.noise(g,.55,5.,.6,'4D',T); n2=q.noise(g,.06,3.,.5,'4D',T); h=q.math('ADD',q.math('MULTIPLY',n1,.5),n2)
    q.bsdf(Base_Color=col,Roughness=rough,IOR=1.33,Specular_IOR_Level=.7,Normal=q.bump(h,bump,1.2)); o.data.materials.append(q.m)
    HAND.append(lambda t: (setattr(m,'time',t*1.1),setattr(T,'default_value',t*.35))); return o
def smoke(loc,r,h,density=.05,col=(.10,.11,.13),glowcol=(1.,.32,.08),seed=0,t0=0.,grow=2.5,wind=(.35,0)):
    "columna de humo volumetrica que crece desde t0"
    g=Geo(); g.box((0,0,.5),(1,1,1)); q=M('humo'); P=q.coord('Object'); T=q.driver(); G=q.driver(); E=q.driver()
    x,y,z=[q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs[i] for i in range(3)]
    zz=q.math('DIVIDE',z,q.math('MAXIMUM',G,.02)); x2=q.math('SUBTRACT',x,q.math('MULTIPLY',q.math('MULTIPLY',z,z),wind[0])); y2=q.math('SUBTRACT',y,q.math('MULTIPLY',q.math('MULTIPLY',z,z),wind[1]))
    R=q.math('SQRT',q.math('ADD',q.math('MULTIPLY',x2,x2),q.math('MULTIPLY',y2,y2))); wd=q.math('MULTIPLY',q.math('ADD',.07,q.math('MULTIPLY',z,.20)),q.math('MINIMUM',q.math('ADD',G,.4),1.))
    mv=q.n('ShaderNodeCombineXYZ',ins={0:x2,1:y2,2:q.math('SUBTRACT',q.math('MULTIPLY',z,h/r),q.math('MULTIPLY',T,.55))}).outputs[0]; nz=q.noise(mv,5.5,7.,.62,'4D',q.math('ADD',q.math('MULTIPLY',T,.25),float(seed)*7.3))
    body=q.math('SUBTRACT',1.,q.math('DIVIDE',R,wd)); d=q.math('ADD',body,q.math('MULTIPLY',q.math('SUBTRACT',nz,.5),3.4)); top=q.math('SUBTRACT',1.,q.math('POWER',q.math('MINIMUM',zz,1.),3.)); d=q.math('MULTIPLY',q.math('MAXIMUM',d,0.),top); d=q.math('MINIMUM',d,1.2)
    hot=q.math('MULTIPLY',q.math('POWER',2.718,q.math('MULTIPLY',z,-9.)),E)
    v=q.n('ShaderNodeVolumePrincipled',ins={'Color':col,'Density':q.math('MULTIPLY',d,density),'Emission Color':glowcol,'Emission Strength':q.math('MULTIPLY',q.math('MULTIPLY',d,density),hot)}); q.t.links.new(v.outputs[0],q.o.inputs[1])
    o=g.obj('humo',q.m,loc=loc); o.scale=(r*2,r*2,h)
    def up(t):
        k=max(0,t-t0); T.default_value=k; G.default_value=(1-math.exp(-k/grow))*1.0; E.default_value=(9*math.exp(-k*1.7)+1.6*(1+.3*math.sin(k*17))) if k>0 else 0; o.hide_render=k<=0
    HAND.append(up); return o

def fogbox(c,d,density,col=(.55,.67,.93),aniso=.25,zfall=None,emi=0.):
    "neblina en una caja (el volumen del mundo taparia el cielo). zfall: altura a la que se disipa"
    q=M('neblina'); dn=density
    if zfall:
        z=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs['Position']}).outputs[2]; dn=q.math('MULTIPLY',density,q.math('POWER',2.718,q.math('DIVIDE',q.math('MAXIMUM',z,0.),-zfall)))
    v=q.n('ShaderNodeVolumePrincipled',ins={'Color':col,'Density':dn,'Anisotropy':aniso})
    if emi: q.set(v.inputs['Emission Color'],col); q.set(v.inputs['Emission Strength'],q.math('MULTIPLY',dn,emi))
    q.t.links.new(v.outputs[0],q.o.inputs[1]); g=Geo(); g.box(c,d); return g.obj('neblina',q.m)

# ---- anadidos para "La cancion del 31"
_L={}
def lum(name):
    if name not in _L:
        from PIL import Image
        a=np.asarray(Image.open(A('tex',name+'_Color.jpg')).convert('RGB').resize((128,128)),float)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).mean((0,1)); _L[name]=float(a@[.2126,.7152,.0722])
    return _L[name]
def tx(name,scale=1.,col=None,rough=1.,bump=1.,metal=0.,proj='box',mul=None,sat=1.,**k):
    "material PBR de ambientCG (CC0) por proyeccion de caja en coordenadas de objeto"
    q=M(name); P=q.coord('Object' if proj=='box' else 'UV'); mp=q.n('ShaderNodeMapping',ins={'Vector':P,'Scale':(scale,)*3}).outputs[0]
    def im(t,cs=None):
        p=A('tex',f'{name}_{t}.jpg')
        if not os.path.exists(p): return None
        x=q.img(p,mp,'REPEAT',cs)
        if proj=='box': x.projection='BOX'; x.projection_blend=.15
        return x.outputs[0]
    c=im('Color')
    if sat!=1: c=q.n('ShaderNodeHueSaturation',ins={'Saturation':sat,'Color':c}).outputs[0]
    if mul is not None: c=q.mix(1.,c,mul,'MULTIPLY')
    if col is not None: g=q.n('ShaderNodeRGBToBW',ins={0:c}).outputs[0]; g=q.math('MULTIPLY',g,1./lum(name)); c=q.mix(1.,q.n('ShaderNodeCombineColor',ins={0:g,1:g,2:g}).outputs[0],col,'MULTIPLY')
    r=im('Roughness','Non-Color'); h=im('Displacement','Non-Color')
    ins=dict(Base_Color=c,Metallic=metal,**k)
    ins['Roughness']=q.math('MULTIPLY',r,rough) if r is not None else .6*rough
    if h is not None and bump: ins['Normal']=q.bump(h,min(1,.45*bump),.03/scale)
    q.bsdf(**ins); return q.m
def gltf(name,loc=(0,0,0),rz=0.,scale=1.,h=None,parent=None):
    "modelo de Poly Haven (CC0); h = altura deseada en metros"
    pre=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A('models',name,'m.gltf')); new=[o for o in bpy.data.objects if o not in pre]
    bpy.context.view_layer.update(); e=empty((0,0,0),parent); ms=[o for o in new if o.type=='MESH']
    P=np.array([tuple(o.matrix_world@Vector(c)) for o in ms for c in o.bound_box]); lo,hi=P.min(0),P.max(0)
    for o in new:
        if o.parent is None: o.parent=e; o.location=o.location-Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]))
    k=scale if h is None else h/(hi[2]-lo[2]); e.scale=(k,)*3; e.location=loc; e.rotation_euler=(0,0,rz); e['dim']=[float(x*k) for x in hi-lo]; return e
def curve(pts,r,mat,parent=None,res=3,cyc=False):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*[float(x) for x in q],1)
    s.use_cyclic_u=cyc; o=link(bpy.data.objects.new('c',c),parent); c.materials.append(mat); return o
def catenary(a,b,sag,n=24): a,b=np.array(a,float),np.array(b,float); t=np.linspace(0,1,n)[:,None]; p=a+(b-a)*t; p[:,2]-=(sag*4*t*(1-t))[:,0]; return p
def ball(r,mat,loc=(0,0,0),parent=None,n=24,sc=(1,1,1)):
    g=Geo(); a=np.linspace(-np.pi/2,np.pi/2,n//2+1); g.lathe([(max(r*math.cos(x),1e-5)*1.,r*math.sin(x)) for x in a],n=n); o=g.obj('b',mat,True,parent=parent,loc=loc); o.scale=sc; return o
def box(c,d,mat,bevel=.004,parent=None,rz=0.): g=Geo(); g.box((0,0,0),d); o=g.obj('bx',mat,bevel>0,bevel,parent,c); o.rotation_euler=(0,0,rz); return o
def plane(w,h,mat,loc=(0,0,0),rot=(0,0,0),parent=None):
    o=mesh('pl',[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)],mat,uv=[(0,0),(1,0),(1,1),(0,1)],parent=parent,loc=loc); o.rotation_euler=rot; return o
def cloud(name,n,quad,mats):
    "n placas sueltas en una sola malla; devuelve funcion(C,U,W) que las coloca (centro, semieje u, semieje w)"
    F=[(4*i,4*i+1,4*i+2,4*i+3) for i in range(n)]; o=mesh(name,np.zeros((4*n,3)),F,mats[0])
    for m in mats[1:]: o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',[i%len(mats) for i in range(n)])
    def put(C,U,W_):
        v=np.stack([C-U-W_,C+U-W_,C+U+W_,C-U+W_],1); o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); o.data.update()
    return o,put
CONF=[(.72,.02,.02),(.9,.9,.88),(.01,.05,.20),(.95,.55,.05),(.85,.62,.15)]
def confetti(n,c,d,size=.012,seed=0,speed=.5,stop=None,em=.25):
    "confeti que cae y gira; stop = instante en que se congela"
    r=np.random.default_rng(seed); P=r.uniform(-.5,.5,(n,3))*d; ph=r.uniform(0,6.28,(n,4)); w=r.uniform(2,6,(n,2)); sz=size*r.uniform(.6,1.3,(n,1)); sp=speed*r.uniform(.7,1.3,n)
    ms=[pbr('cf%d'%i,k,.45,.0,Emission_Color=k,Emission_Strength=em) for i,k in enumerate(CONF)]; o,put=cloud('confeti',n,None,ms); o.visible_shadow=n<1500
    def up(t):
        t=t if stop is None else min(t,stop); q=P.copy(); q[:,2]=(q[:,2]-t*sp+d[2]/2)%d[2]-d[2]/2; q[:,0]+=.06*np.sin(t*2+ph[:,2]); q[:,1]+=.06*np.cos(t*1.7+ph[:,3])
        a=ph[:,0]+w[:,0]*t; b=ph[:,1]+w[:,1]*t; U=np.c_[np.cos(a),np.sin(a),.0*a]*sz; V=np.c_[-np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)]*sz*.7; put(q+np.array(c),U,V)
    HAND.append(up); return o
FWC=[(1.,.30,.10),(1.,.72,.25),(.35,.6,1.),(1.,.95,.85),(1.,.12,.12)]
def fireworks(spots,size=6.,st=6.,n=150,dur=2.2,cam=None,stop=None):
    "spots: (x,y,z,t0,color). Chispas con estela que se abren, caen y se apagan"
    for k,(x,y,z,t0,ci) in enumerate(spots):
        r=np.random.default_rng(k+5); d=r.normal(0,1,(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; d*=r.uniform(.80,1.,(n,1))*size; q=M('fw',True); T_=q.driver(); sp=q.n('ShaderNodeObjectInfo'); q.emit(FWC[ci%5],T_); m2=M('fw2',True); T2=m2.driver(); m2.emit((1.,.9,.7),T2)
        m=11; o,put=cloud('fuego',n*m,None,[q.m,m2.m] if ci%2 else [q.m]); o.visible_shadow=False
        def up(t,o=o,put=put,d=d,t0=t0,T_=T_,T2=T2,p=np.array((x,y,z),float),r=np.random.default_rng(k)):
            u=(t if stop is None else min(t,stop))-t0; o.hide_render=not .04<u<dur
            if o.hide_render: return
            C=[];U=[];W_=[]
            for j in range(m):
                v=max(0,u-j*.035); e=1-math.exp(-v*2.6); c=p+d*e+np.array((0,0,-.10*size*v*v)); C.append(c); f=(1-j/m)*(1-u/dur)**.4; s=size*.013*f; U.append(np.tile((s,0,0),(n,1))); W_.append(np.tile((0,0,s),(n,1)))
            C=np.stack(C,1).reshape(-1,3); put(C,np.stack(U,1).reshape(-1,3),np.stack(W_,1).reshape(-1,3)); a=.36*st*math.exp(-u*1.2)*(1.+.25*math.sin(u*47)); T_.default_value=a; T2.default_value=a*1.2
        HAND.append(up)
def bulbs(a,b,sag=.3,n=12,r=.03,col=(1.,.50,.16),st=7.,cable=True,parent=None,sway=0.):
    p=catenary(a,b,sag,n*2+1); m=glow('bomb',col,st)
    if cable: curve(p,.004+r*.1,pbr('cable',(.01,.01,.01),.6),parent)
    g=Geo(); [g.lathe([(1e-4,-r*1.3),(r*.8,-r*.8),(r,0),(r*.6,r*.8),(r*.35,r*1.3)],p[i]-np.array((0,0,r*1.4)),12) for i in range(1,len(p),2)]; return g.obj('bombillos',m,True,parent=parent)
def stringsub(*a,**k): return None
def sprite(col,st,loc,s=1.,parent=None): return ball(s,glow('sp',col,st),loc,parent,16)
def cityglow(rng,n,x,y,z,r=(.05,.15),cols=((1.,.62,.28),(1.,.8,.5),(.8,.9,1.)),st=10.):
    "n lucecitas repartidas: x,y,z son funciones o rangos"
    ms=[glow('cl%d'%i,c,st) for i,c in enumerate(cols)]; F=lambda a:rng.uniform(*a,n); C=np.c_[F(x),F(y),F(z)]; o,put=cloud('luces',n,None,ms); s=rng.uniform(*r,n)[:,None]; put(C,np.c_[s,0*s,0*s],np.c_[0*s,0*s,s]); o.visible_shadow=False; return o,put,C
