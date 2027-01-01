"""Mundo de playa para Cycles: cielo, arena, agua con olas, vegetación instanciada, rótulos."""
import base
from base import *
class W: T=[];   # nodos de valor "tiempo"
def start(A,hdr='kloofendal_48d_partly_cloudy_puresky',strength=1.,rot=0,samples=48,ev=0.):
    G.A=A; bpy.ops.wm.read_factory_settings(use_empty=True); sc=G.sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=1080,1920; r.fps=24; sc.frame_end=3000
    c=sc.cycles; c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.adaptive_min_samples=16; c.use_denoising=True; c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=14; c.sample_clamp_indirect=4; c.sample_clamp_direct=0; c.caustics_reflective=False; c.caustics_refractive=False; c.blur_glossy=.5
    r.use_persistent_data=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=15; r.dither_intensity=1
    try:
        p=bpy.context.preferences.addons['cycles'].preferences
        for ty in ('OPTIX','CUDA'):
            try: p.compute_device_type=ty; p.get_devices(); ds=[d for d in p.devices if d.type==ty]
            except Exception: ds=[]
            if ds:
                for d in p.devices: d.use=d.type==ty
                c.device='GPU'; c.denoiser='OPTIX' if ty=='OPTIX' else 'OPENIMAGEDENOISE'; print('GPU',ty,[d.name for d in ds],flush=True); break
    except Exception as e: print('sin GPU',e)
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'; sc.view_settings.exposure=ev
    w=sc.world=bpy.data.worlds.new('w'); w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; x=n.new('ShaderNodeTexEnvironment'); x.image=bpy.data.images.load(f'{A}/h/{hdr}.hdr'); m=n.new('ShaderNodeMapping'); q=n.new('ShaderNodeTexCoord'); l.new(q.outputs['Generated'],m.inputs[0]); l.new(m.outputs[0],x.inputs[0]); m.inputs['Rotation'].default_value[2]=D(rot); h=n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=1.25; l.new(x.outputs[0],h.inputs['Color']); l.new(h.outputs[0],n['Background'].inputs[0]); n['Background'].inputs[1].default_value=strength
    w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=2048
    cd=bpy.data.cameras.new('cam'); G.cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(G.cam); sc.camera=G.cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=9000; cd.clip_start=.02
    G.upd.append(lambda t:[setattr(v.outputs[0],'default_value',t) for v in W.T])
class N:
    """atajo para armar nodos"""
    def __init__(s,m): s.n=m.node_tree.nodes; s.l=m.node_tree.links
    def __call__(s,ty,*ins,out=0,**kw):
        q=s.n.new('ShaderNode'+ty)
        for k,v in kw.items(): setattr(q,k,v)
        for i,v in enumerate(ins):
            if v is not None: s.put(q,i,v)
        return q.outputs[out] if out is not None else q
    def put(s,q,i,v):
        if hasattr(v,'is_output'): s.l.new(v,q.inputs[i])
        else:
            d=q.inputs[i]
            if isinstance(v,tuple) and len(v)==3 and d.type=='RGBA': v=(*v,1)
            d.default_value=v
    def m(s,op,a,b=None,c=None,cl=False): return s('Math',a,b,c,operation=op,use_clamp=cl)
    def rng(s,v,a,b,c=0.,d=1.,smooth=False): q=s('MapRange',v,out=None,interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'); [s.put(q,i,x) for i,x in ((1,a),(2,b),(3,c),(4,d))]; return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'): q=s('Mix',out=None,data_type='RGBA',blend_type=mode); s.put(q,0,f); s.put(q,6,a); s.put(q,7,b); return q.outputs[2]
    def at(s,k,o='Fac'): q=s('Attribute',out=None); q.attribute_name=k; return q.outputs[o]
    def time(s): v=s.n.new('ShaderNodeValue'); W.T.append(v); return v.outputs[0]
    def pos(s): return s('NewGeometry',out='Position')
    def sc(s,v,k): q=s('Mapping',v,out=None); q.inputs['Scale'].default_value=k if isinstance(k,tuple) else (k,)*3; return q.outputs[0]
    def noise(s,v,sc,det=3.,w=None,ro=.5): q=s('TexNoise',v,out=None,noise_dimensions='4D' if w else '3D'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=ro; w and s.l.new(w,q.inputs['W']); return q.outputs[0]
    def tex(s,nm,v,nc=False,box=False): q=s('TexImage',v,out=None); q.image=im(f'{G.A}/t/{nm}.jpg',nc); q.projection='BOX' if box else 'FLAT'; q.projection_blend=.3 if box else 0; return q.outputs[0]
    def ramp(s,f,els,inter='LINEAR'):
        q=s('ValToRGB',f,out=None); e=q.color_ramp; e.interpolation=inter
        while len(e.elements)<len(els): e.elements.new(.5)
        for a,(p,c) in zip(e.elements,els): a.position=p; a.color=(*c,1)
        return q.outputs[0]
    def bump(s,h,st,dist,nrm=None): q=s('Bump',st,out=None); q.inputs['Distance'].default_value=dist; s.l.new(h,q.inputs['Height']); nrm and s.l.new(nrm,q.inputs['Normal']); return q.outputs[0]
def newmat(name): m=bpy.data.materials.new(name); m.use_nodes=True; return m,N(m),m.node_tree.nodes['Principled BSDF'],m.node_tree.nodes['Material Output']
def haze(k,sh,col=(.50,.68,.86),d=4200.,mx=.75):
    f=k.rng(k('CameraData',out='View Distance'),150.,d,0.,mx); return k('MixShader',f,sh,k('Emission',(*col,1),.75))
def sand_mat(name='arena',tint=(1.,.93,.82),veg=(.55,.75,.35),k_=1.):
    m,k,b,o=newmat(name); p=k.pos(); c1=k.tex('coast_sand_01_d',k.sc(p,.45)); c2=k.tex('aerial_beach_01_d',k.sc(p,.021)); bw=k('RGBToBW',c1); v=k.rng(bw,.15,.62,.80,1.08); b2=k.rng(k('RGBToBW',c2),.2,.7,.90,1.06)
    base_=(.80*tint[0]*k_,.745*tint[1]*k_,.655*tint[2]*k_); c=k.mix(1.,base_,k('CombineColor',v,v,v),'MULTIPLY'); c=k.mix(1.,c,k('CombineColor',b2,b2,b2),'MULTIPLY')
    z=k('SeparateXYZ',p,out=2); z=k.m('ADD',z,k.m('MULTIPLY',k.noise(p,.35,3.),.22)); wet=k.rng(z,.20,.42,1.,0.,True); c=k.mix(wet,c,k.mix(1.,c,(.60,.55,.48),'MULTIPLY'))
    g=k.tex('forest_leaves_03_d',k.sc(p,.25)); g=k.mix(1.,g,veg,'MULTIPLY'); vg=k.at('veg'); vg=k.rng(k.m('ADD',vg,k.m('MULTIPLY',k.m('SUBTRACT',k.noise(p,.5,5.),.5),.9)),.35,.65,0.,1.,True); c=k.mix(vg,c,g); k.l.new(c,b.inputs['Base Color']); k.l.new(k.rng(wet,0.,1.,.85,.22),b.inputs['Roughness'])
    nm=k('NormalMap',.8,k.tex('coast_sand_01_n',k.sc(p,.45),True)); cam=k('CameraData',out='View Distance'); k.l.new(k.bump(k.noise(p,1.3,6.),k.rng(cam,4.,120.,.55,.1),.10,nm),b.inputs['Normal']); k.l.new(haze(k,b.outputs[0]),o.inputs[0]); return m
RAMPS={'varadero':[(0,(.55,.82,.74)),(.07,(.22,.72,.68)),(.25,(.03,.55,.60)),(.55,(.006,.33,.49)),(1,(.003,.12,.30))],
 'flamenco':[(0,(.52,.80,.74)),(.07,(.16,.68,.68)),(.22,(.015,.46,.58)),(.5,(.004,.24,.44)),(1,(.002,.08,.24))],
 'rincon':[(0,(.50,.78,.68)),(.07,(.16,.64,.58)),(.22,(.015,.42,.46)),(.5,(.004,.21,.34)),(1,(.002,.075,.19))],
 'rio':[(0,(.42,.62,.38)),(.05,(.24,.62,.40)),(.12,(.09,.50,.34)),(.3,(.02,.28,.21)),(1,(.005,.08,.07))]}
def water_mat(kind):
    rio=kind=='rio'; m,k,b,o=newmat('agua_'+kind); T=k.time(); p=k.pos(); pr=k.at('prof'); cam=k('CameraData',out='View Distance')
    if rio: uv=k('TexCoord',out='UV'); q=k('Mapping',uv,out=None); k.l.new(k('CombineXYZ',0.,k.m('MULTIPLY',T,1.15),0.),q.inputs['Location']); fl=q.outputs[0]; n1=k.noise(fl,1.1,3.,k.m('MULTIPLY',T,.5)); n2=k.noise(fl,4.5,2.,k.m('MULTIPLY',T,.9)); st=k.rng(cam,3.,60.,.55,.18)
    else: n1=k.noise(k.sc(p,(1.,1.,1.)),.55,4.,k.m('MULTIPLY',T,.45)); n2=k.noise(p,2.8,2.,k.m('MULTIPLY',T,1.1)); st=k.rng(cam,5.,260.,.62,.24)
    h=k.m('ADD',n1,k.m('MULTIPLY',n2,.28)); nr=k.bump(h,st,.16 if rio else .34)
    c=k.ramp(k.m('DIVIDE',pr,8.),RAMPS[kind]); pat=k.noise(k.sc(p,.02),1.,5.); c=k.mix(k.rng(pat,.50,.72,0.,.38,True) if not rio else 0.,c,k.mix(1.,c,(.35,.55,.62),'MULTIPLY'))   # manchas de fondo
    # red de luz del sol sobre el fondo
    vq=k('TexVoronoi',k('VectorMath',k.sc(p,.9),k('CombineXYZ',k.m('MULTIPLY',n1,1.6),k.m('MULTIPLY',n2,1.2),k.m('MULTIPLY',T,.25)),operation='ADD'),out=None,feature='DISTANCE_TO_EDGE'); ca=k.m('MULTIPLY',k.rng(vq.outputs[0],0.,.16,1.,0.,True),k.rng(pr,.15,2.6,.55 if not rio else .16,0.)); ca=k.m('MULTIPLY',ca,k.rng(cam,4.,90.,1.,0.)); c=k.mix(ca,c,(.85,1.,.92),'SCREEN')
    dif=k('BsdfDiffuse',c); tr=k('BsdfTransparent',k.ramp(k.m('DIVIDE',pr,1.6),[(0,(.98,1.,.99)),(1,(.50,.88,.82))] if not rio else [(0,(.97,1.,.97)),(1,(.42,.74,.56))])); f=k.m('SUBTRACT',1.,k.m('EXPONENT',k.m('MULTIPLY',pr,-1.05 if not rio else -1.5)),cl=True); body=k('MixShader',f,tr,dif)
    fr=k('Fresnel',1.33,nr); gl=k('BsdfGlossy',(1.,1.,1.),k.rng(cam,5.,400.,.05,.16)); k.l.new(nr,k.n[-1].inputs['Normal']); sh=k('MixShader',k.m('MINIMUM',fr,.62),body,gl)
    # espuma
    la=k('TexVoronoi',k('VectorMath',(fl if rio else p),k('CombineXYZ',k.m('MULTIPLY',n1,1.2),k.m('MULTIPLY',n2,.8),0.),operation='ADD'),out=None,feature='DISTANCE_TO_EDGE'); la.inputs['Scale'].default_value=2.6 if not rio else 3.5; lb=k('TexVoronoi',k('VectorMath',(fl if rio else p),k('CombineXYZ',k.m('MULTIPLY',n2,2.2),k.m('MULTIPLY',n1,2.6),0.),operation='ADD'),out=None,feature='DISTANCE_TO_EDGE'); lb.inputs['Scale'].default_value=7.5 if not rio else 9.; la.inputs['Scale'].default_value=3.4 if not rio else 4.5; fin=k.noise(fl if rio else p,9.,6.,ro=.7); lace=k.m('MULTIPLY',k.m('ADD',k.m('MULTIPLY',k.rng(la.outputs[0],.0,.26,1.,0.,True),.55),k.m('MULTIPLY',k.rng(lb.outputs[0],.0,.34,1.,0.,True),.50)),k.rng(fin,.3,.62,.55,1.25)); big=k.noise(k.sc(fl,(1.7,.38,1.)) if rio else p,.9 if not rio else 2.2,5.,k.m('MULTIPLY',T,.3))
    if rio: fo=k.at('cai'); fo=k.m('MULTIPLY',fo,k.rng(k.m('ADD',big,k.m('MULTIPLY',lace,.35)),.42,.72,0.,1.,True))
    else:
        d=k.at('dist'); s_=k.m('FRACT',k.m('ADD',k.m('ADD',k.m('DIVIDE',d,14.),k.m('DIVIDE',T,5.)),k.m('ADD',k.at('fase'),k.m('MULTIPLY',big,.05)))); tail=k.m('POWER',k.rng(s_,.0,.42,1.,0.),1.3); bd=k.m('MULTIPLY',k.rng(d,15.,26.,1.,0.,True),k.rng(d,0.,2.,.25,1.)); a=k.m('MULTIPLY',k.m('MULTIPLY',tail,bd),k.rng(k.m('ADD',k.m('MULTIPLY',big,1.1),k.m('MULTIPLY',lace,.55)),.50,.95,0.,1.,True)); cr=k.m('MULTIPLY',k.m('MULTIPLY',k.rng(s_,.0,.05,1.,0.,True),bd),k.rng(big,.38,.55,0.,1.,True))
        e=k.m('MULTIPLY',k.rng(k.m('SUBTRACT',d,k.m('MULTIPLY',big,2.6)),-.9,.5,1.,0.,True),k.rng(k.m('ADD',big,k.m('MULTIPLY',lace,.5)),.45,.75,.25,1.,True)); fo=k.m('MAXIMUM',k.m('MAXIMUM',a,cr),e); fo=k.m('MAXIMUM',fo,k.m('MULTIPLY',k.at('estela'),k.rng(k.m('ADD',big,k.m('MULTIPLY',lace,.4)),.45,.8,0.,1.,True)))
    wh=k('BsdfDiffuse',(.93,.96,.97)); sh=k('MixShader',k.m('MULTIPLY',fo,.95,cl=True),sh,wh); k.l.new(haze(k,sh),o.inputs[0]); return m
def attrf(me,k,v):
    a=me.attributes.get(k) or me.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(v,np.float32).ravel())
def axis(*seg):
    """eje no uniforme: (desde,hasta,paso)"""
    o=[seg[0][0]]
    for a,b,s in seg:
        n=max(1,round((b-a)/s)); o+=list(np.linspace(a,b,n+1)[1:])
    return np.array(o)
def gmesh(name,X,Y,Z,m):
    ny,nx=X.shape; i=np.arange(nx*ny).reshape(ny,nx); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); me=bpy.data.meshes.new(name); nv=nx*ny; nf=len(f)
    me.vertices.add(nv); me.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype(np.float32).ravel()); me.loops.add(nf*4); me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32)); me.polygons.add(nf); me.polygons.foreach_set('loop_start',np.arange(0,nf*4,4,dtype=np.int32)); me.polygons.foreach_set('use_smooth',np.ones(nf,bool)); me.update(calc_edges=True); me.materials.append(m); return link(bpy.data.objects.new(name,me))
class Terr:
    """terreno: f(x,y)->(h,dist,veg); dist>0 hacia el mar"""
    def __init__(s,f,xs,ys,kind,wx,wy,tint=(1,.93,.82),k_=1.,veg=(.55,.75,.35)):
        s.f=f; X,Y=np.meshgrid(xs,ys); h,d,v=f(X,Y); s.ob=gmesh('arena',X,Y,h,sand_mat('arena',tint,veg,k_)); attrf(s.ob.data,'veg',v)
        X,Y=np.meshgrid(wx,wy); h,d,v=f(X,Y); s.X,s.Y,s.d=X,Y,d; ph=.16*np.sin((X*.7+Y)/19.)+.10*np.sin((X-Y*.8)/7.5+1.3); s.ph=ph; s.w=gmesh('agua',X,Y,0*X,water_mat(kind)); me=s.w.data; attrf(me,'prof',np.maximum(-h,0.)); attrf(me,'dist',d); attrf(me,'fase',ph); attrf(me,'estela',0*d); s.env=np.clip((d-1)/8,0,1)*np.clip((40-d)/20,0,1); s.far=np.clip(d/40,0,1); s.co=np.stack([X,Y,0*X],-1).astype(np.float32); s.amp=.34; G.upd.append(s.update)
    def update(s,t):
        q=np.mod(s.d/14+t/5+s.ph,1.); r=np.minimum(q,1-q)*14; ridge=np.exp(-(r/(1.3))**2)+.25*np.exp(-(r/3.5)**2); X,Y=s.X,s.Y
        sw=.07*np.sin(X*.21+Y*.13+t*1.1)+.05*np.sin(X*.37-Y*.29+t*1.6)+.03*np.sin(X*.8+Y*.7+t*2.3); s.co[...,2]=s.amp*ridge*s.env+sw*s.far+.045*np.sin(t*1.25)+.01; s.w.data.vertices.foreach_set('co',s.co.ravel()); s.w.data.update()
    def h(s,x,y): r=s.f(np.array([[float(x)]]),np.array([[float(y)]])); return float(r[0][0,0])
    def hs(s,P): r=s.f(P[:,0][None],P[:,1][None]); return r[0][0]
def scatter(name,objs,P,S,R=None,seed=0,tilt=.0):
    """copias instanciadas de objs en los puntos P"""
    if not len(P): return
    rs=np.random.RandomState(seed); n=len(P); c=bpy.data.collections.new(name+'_src')
    for o in objs: c.objects.link(o)
    me=bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',np.asarray(P,np.float32).ravel()); ob=link(bpy.data.objects.new(name,me)); r=np.zeros((n,3),np.float32); r[:,2]=rs.rand(n)*6.283 if R is None else R; r[:,:2]=rs.normal(0,tilt,(n,2)) if tilt else 0
    for k,ty,v,key in (('rotv','FLOAT_VECTOR',r,'vector'),('esc','FLOAT',S,'value'),('idx','INT',rs.randint(0,len(objs),n),'value')): a=me.attributes.new(k,ty,'POINT'); a.data.foreach_set(key,np.asarray(v,np.int32 if ty=='INT' else np.float32).ravel())
    t=bpy.data.node_groups.new(name,'GeometryNodeTree'); t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); nn=t.nodes; l=t.links
    i=nn.new('NodeGroupInput'); o=nn.new('NodeGroupOutput'); q=nn.new('GeometryNodeInstanceOnPoints'); mp=nn.new('GeometryNodeMeshToPoints'); ci=nn.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=c; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    def na(k,ty): a=nn.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs[0].default_value=k; return a.outputs[0]
    e=nn.new('FunctionNodeEulerToRotation'); l.new(na('rotv','FLOAT_VECTOR'),e.inputs[0]); l.new(i.outputs[0],mp.inputs[0]); l.new(mp.outputs[0],q.inputs['Points']); l.new(ci.outputs[0],q.inputs['Instance']); q.inputs['Pick Instance'].default_value=True; l.new(na('idx','INT'),q.inputs['Instance Index']); l.new(e.outputs[0],q.inputs['Rotation']); l.new(na('esc','FLOAT'),q.inputs['Scale']); l.new(q.outputs[0],o.inputs[0]); ob.modifiers.new('gn','NODES').node_group=t; return ob
_L={}
def leafy(o):
    """las hojas dejan pasar un poco de luz y toman un verde vivo"""
    for s in o.material_slots:
        m=s.material
        if not m or m.get('vivo') or not m.use_nodes: continue
        m['vivo']=1
        for b in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
            i=b.inputs['Base Color']
            if i.links:
                h=m.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=1.18; h.inputs['Value'].default_value=2.1; f=i.links[0].from_socket; m.node_tree.links.new(f,h.inputs['Color']); m.node_tree.links.new(h.outputs[0],i)
def src(asset,names,blend=None):
    k=(asset,tuple(names))
    if k in _L: return _L[k]
    p=blend or f'{G.A}/m/{asset}/{asset}.blend'
    with bpy.data.libraries.load(p) as (a,b): b.objects=[x for x in a.objects if x in names]
    for o in b.objects: o.parent=None; o.modifiers.clear() if 'geometry' not in o.name else None; o.hide_render=False; o.hide_viewport=False; leafy(o)
    _L[k]=list(b.objects); return _L[k]
TREES=lambda:src('island_tree_01',['island_tree_01_LOD1'])+src('island_tree_02',['island_tree_02_LOD1'])+src('tree_small_02',['tree_small_02_LOD1'])
SHRUB=lambda:src('shrub_02',[f'shrub_02_{c}_LOD1' for c in 'abcd'])
def palma(seed,h):
    """palma de coco detallada"""
    r=random.Random(seed); tr=bpy.data.materials.get('tronco')
    if not tr:
        tr,k,b,o=newmat('tronco'); uv=k('TexCoord',out='UV'); c=k.tex('palm_tree_bark_d',k.sc(uv,(1.,.5,1.))); k.l.new(k.mix(1.,c,(1.25,1.12,.98),'MULTIPLY'),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.85; w=k('TexWave',k.sc(uv,(0.,1.,1.)),out=None,bands_direction='Y'); w.inputs['Scale'].default_value=1.6; w.inputs['Distortion'].default_value=.6; k.l.new(k.bump(w.outputs[1],.6,.03),b.inputs['Normal'])
        gr,k,b,o=newmat('hoja_palma'); z=k.noise(k('TexCoord',out='Object'),.9,3.); c=k.mix(z,(.055,.17,.022),(.17,.30,.045)); k.l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.38; t=k('BsdfTranslucent',k.mix(1.,c,(1.5,1.6,.9),'MULTIPLY')); k.l.new(haze(k,k('MixShader',.35,b.outputs[0],t)),o.inputs[0])
        mat('coco',(.24,.22,.06),.5); mat('hoja_seca',(.32,.21,.09),.8)
    gr=bpy.data.materials['hoja_palma']; lean=r.uniform(.12,.42)*h; a=r.uniform(0,6.28); ca,sa=math.cos(a),math.sin(a); n=22
    pts=[(lean*ca*(k/n)**1.7,lean*sa*(k/n)**1.7,h*(k/n)) for k in range(n+1)]; t=tube('palma',pts,.2,tr,12,rr=[.15-.055*(k/n)+(.13*math.exp(-k*1.1))+.008*(k%2) for k in range(n+1)]); top=Vector(pts[-1]); V=[];F=[];V2=[];F2=[]
    for i in range(26):
        an=i*2.399+r.uniform(-.2,.2); u=i/25; el=lerp(1.25,-.75,u**.85)+r.uniform(-.12,.12); L=r.uniform(2.9,3.8)*(h/9)**.35; d=Vector((math.cos(an),math.sin(an),0)); side=Vector((-d.y,d.x,0)); p=top+Vector((0,0,.1)); e=el; seg=30; tw=r.uniform(-.35,.35); v,f=(V2,F2) if i>=24 else (V,F); hang=r.uniform(.25,.6)+.35*u
        for k in range(seg):
            q=p+(d*math.cos(e)+Vector((0,0,math.sin(e))))*(L/seg); e-=(.050+.022*k/seg); ax=(q-p).normalized(); up=side.cross(ax)
            if k>2:
                wl=.82*math.sin(math.pi*min(1,(k+2.)/(seg+2.5)))**.55*r.uniform(.9,1.08)
                for sg in (-1,1):
                    for o_ in (0.,.5):
                        b0=p.lerp(q,o_); dr=(side*sg*(1+.15*tw*sg)+ax*.75-up*.02).normalized(); m1=b0+dr*wl*.5+Vector((0,0,-.10*hang*wl)); tp=b0+dr*wl*.96+Vector((0,0,-.75*hang*wl)); wd=ax*.026; j=len(v); v+=[b0-wd*.6,b0+wd*.6,m1+wd,m1-wd,tp]; f+=[(j,j+1,j+2,j+3),(j+3,j+2,j+4)]
            j=len(v); w=.03*(1-k/seg)+.006; v+=[p+side*w,p-side*w,q-side*w*.9,q+side*w*.9]; f.append((j,j+1,j+2,j+3)); p=q
    fr=mesh('fr',V,F,gr); dr_=mesh('fs',V2,F2,bpy.data.materials['hoja_seca']); ob=[fr,dr_]
    for i in range(7):
        an=i*.9; b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=12,v_segments=8,radius=.115); me=bpy.data.meshes.new('coco'); b.to_mesh(me); me.materials.append(bpy.data.materials['coco']); o=link(bpy.data.objects.new('coco',me)); o.location=top+Vector((math.cos(an)*.2,math.sin(an)*.2,-.16-.05*(i%3))); o.scale=(1,1,1.2); ob.append(o)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in ob+[t]]; bpy.context.view_layer.objects.active=t; bpy.ops.object.join(); t.data.polygons.foreach_set('use_smooth',[True]*len(t.data.polygons)); G.sc.collection.objects.unlink(t); return t
_P=[]
def PALMS():
    if not _P: _P.extend(palma(k,h) for k,h in enumerate((7.5,9.,10.5,8.2,12.)))
    return _P
def prop(x): G.sc.collection.objects.link(x) if x.name not in G.sc.collection.objects else None; return x
FLG={'CU':('VARADERO',),'PR':('FLAMENCO',),'RD':('PLAYA','RINCÓN')}
SIDE={'CU':(.01,.05,.32),'PR':(.55,.01,.02),'RD':(.01,.06,.30)}
class Rotulo:
    """nombre enorme y bandera ondeando en 3D, sujetos a la cámara"""
    def __init__(s,code,dist=12.,bandera=True,nombre=True):
        s.e=link(bpy.data.objects.new('rot_'+code,None)); s.e.parent=G.cam; s.dist=dist; s.code=code; s.sz=0
        fr=mat('letra',(.98,.98,.98),.35,emit=.55); sd=mat('lado_'+code,SIDE[code],.4,emit=.15); s.L=[]
        if nombre:
            for i,tx in enumerate(FLG[code]):
                o=text(tx,(0,0,0),1.,fr,rot=(0,0,0),ext=.03,parent=s.e); q=text(tx,(0,0,-.10),1.,sd,rot=(0,0,0),ext=.085,parent=o); q.data.offset=.022; s.L.append(o)
        s.f=None
        if bandera: s.f=Flag(code,w=1.,seed=.3); s.r=link(bpy.data.objects.new('asta',None)); s.r.parent=s.e; s.f.ob.parent=s.r; s.p=tube('asta',[(0,0,-.9),(0,0,.86)],.018,mat('metal_asta',(.8,.8,.82),.25,1.),12,s.r); s.b=lathe('bola',[(0,-.03),(.02,-.022),(.03,0),(.02,.022),(0,.03)],mat('oro',(1.,.62,.16),.2,1.),16,s.r,(0,0,.88))
    def set(s,t,lens,ny=640,fy=930,nw=900,fw=430,k=1.,sway=1.,fx=540):
        """ny: altura en píxeles del nombre; fy: de la bandera; k: escala de entrada"""
        px=s.dist*36/lens/1920; s.e.location=(0,0,-s.dist); s.e.scale=(max(k,.001),)*3; sw=math.sin(t*1.7)*sway
        for i,o in enumerate(s.L):
            w=text_w(o.data.body); sz=min(nw*px/w, 190*px/.72) if not s.sz else s.sz*px; o.scale=(sz,)*3; o.location=(0,(960-ny-i*sz/px*.84)*px,0); o.rotation_euler=(D(-7+3*sw),D(11*sw),D(1.2*sw))
        if s.f: s.f.update(t); c=fw*px; s.r.scale=(c,)*3; s.r.location=((fx-540)*px-c*.5,(960-fy)*px-c*.33,.0); s.r.rotation_euler=(D(-90),0,0); [setattr(o,'visible_shadow',False) for o in s.e.children_recursive]
    def show(s,v): show([s.e],v)
_tw={}
def text_w(s):
    if s not in _tw:
        o=text(s,(0,0,0),1.,mat('letra')); bpy.context.view_layer.update(); _tw[s]=o.dimensions.x; bpy.data.objects.remove(o)
    return _tw[s]
def ball(name,loc,r,m,parent=None,seg=24,sc=(1,1,1)):
    b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=seg,v_segments=seg//2,radius=r); me=bpy.data.meshes.new(name); b.to_mesh(me); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=link(bpy.data.objects.new(name,me),parent); o.location=loc; o.scale=sc; return o
def sombrilla(loc,cols,R=1.25,H=2.3,tilt=(0,0),rz=0):
    e=link(bpy.data.objects.new('sombrilla',None)); e.location=loc; e.rotation_euler=(tilt[0],tilt[1],rz); tube('palo',[(0,0,-.3),(0,0,H+.12)],.024,mat('palo_b',(.9,.9,.88),.35),12,e); ms=[]
    for c in cols: nm='tela_%02x%02x%02x'%tuple(int(x*255) for x in c); ms.append(mat(nm,c,.8,trans=.3))
    v=[];f=[];mi=[]; n=48; q=9
    for j in range(q):
        r=R*j/(q-1)
        for i in range(n): a=2*math.pi*i/n; sag=.05*abs(math.sin(a*4))*(j/(q-1))**2; v.append((r*math.cos(a)*(1-sag*.6),r*math.sin(a)*(1-sag*.6),H-.50*(r/R)**1.6*R*.8+sag*.35))
    for j in range(q-1):
        for i in range(n): f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)); mi.append((i//6)%len(ms))
    b=len(v); 
    for i in range(n): a=2*math.pi*i/n; x,y,z=v[(q-1)*n+i]; v.append((x*1.005,y*1.005,z-.13-.03*math.cos(a*24)))
    for i in range(n): f.append(((q-1)*n+i,(q-1)*n+(i+1)%n,b+(i+1)%n,b+i)); mi.append((i//6)%len(ms))
    o=mesh('copa',v,f,ms,None,True); o.parent=e; o.data.polygons.foreach_set('material_index',mi); return e
def palapa():
    """sombrilla de paja"""
    paja=bpy.data.materials.get('paja')
    if not paja: paja,k,b,o=newmat('paja'); z=k.noise(k.sc(k('TexCoord',out='Object'),(9.,9.,1.2)),4.,6.); k.l.new(k.mix(z,(.30,.20,.09),(.74,.57,.31)),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.9; k.l.new(k.bump(z,1.,.05),b.inputs['Normal'])
    t=tube('palapa',[(0,0,-.3),(0,0,2.5)],.06,mat('palo_m',(.32,.2,.11),.8),10); v=[];f=[]; r=random.Random(3)
    for lay,(z0,r0,z1,r1) in enumerate(((3.05,.02,2.35,1.0),(2.75,.4,1.95,1.65))):
        for i in range(150):
            a=i/150*6.283+r.uniform(-.03,.03); w=.05+.05*r.random(); l=r.uniform(.94,1.12); j=len(v); c,s=math.cos(a),math.sin(a); px,py=-s*w,c*w; z_=r.uniform(-.03,.03); v+=[(r0*c-px*.3,r0*s-py*.3,z0+z_),(r0*c+px*.3,r0*s+py*.3,z0+z_),(r1*l*c+px,r1*l*s+py,z0+(z1-z0)*l+z_),(r1*l*c-px,r1*l*s-py,z0+(z1-z0)*l-z_)]; f.append((j,j+1,j+2,j+3))
    c=mesh('c',v,f,paja); bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); t.select_set(True); bpy.context.view_layer.objects.active=t; bpy.ops.object.join(); G.sc.collection.objects.unlink(t); return t
def chancleta(m,strap,parent=None,izq=False):
    """chancleta modelada; largo 0.27 m hacia +Y"""
    e=link(bpy.data.objects.new('chancleta',None),parent); n=40; sg=-1 if izq else 1; L=[]
    for i in range(n): a=2*math.pi*i/n; y=math.sin(a)*.135; w=.040+.011*math.sin(a*1.)+.004*math.cos(2*a); L.append((math.cos(a)*w+sg*.008*math.sin(a),y))
    b=bmesh.new(); rows=[]
    for z,k in ((0,.96),(.004,1.),(.016,1.),(.020,.97)): rows.append([b.verts.new((x*k,y*k,z+.010*max(0,(y-.06)/.07)**2)) for x,y in L])
    for q in range(3):
        for i in range(n): b.faces.new((rows[q][i],rows[q][(i+1)%n],rows[q+1][(i+1)%n],rows[q+1][i]))
    b.faces.new(rows[-1]); b.faces.new(rows[0][::-1]); me=bpy.data.meshes.new('suela'); b.to_mesh(me); me.materials.append(m); link(bpy.data.objects.new('suela',me),e)
    top=(sg*-.008,.075,.018)
    for x in (-.044,.044): tube('tira',[(top[0],top[1],top[2]),(top[0]*.6+x*.25,.062,.045),(x*.75,.025,.052),(x*1.02,-.015,.036),(x*.98,-.035,.014)],.0062,strap,8,e)
    ball('boton',(top[0],top[1],.024),.009,strap,e,12); return e
