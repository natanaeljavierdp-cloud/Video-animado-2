import bpy,bmesh,math,random,os,sys,json
import numpy as np
from mathutils import Vector,Matrix,Quaternion,noise
from bpy_extras.object_utils import world_to_camera_view
D=math.radians
HERE=os.path.dirname(os.path.abspath(__file__))
class G: A='';HUM='';upd=[];sc=None;cam=None
def ss(a,b,x):
    x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def lerp(a,b,k): return a+(b-a)*k
def path(keys,t):
    """interpolación suave (Catmull-Rom) de [(t,vec),...]"""
    if t<=keys[0][0]: return Vector(keys[0][1])
    if t>=keys[-1][0]: return Vector(keys[-1][1])
    for i in range(len(keys)-1):
        if keys[i][0]<=t<=keys[i+1][0]: break
    p1,p2=Vector(keys[i][1]),Vector(keys[i+1][1]); t1,t2=keys[i][0],keys[i+1][0]; h=t2-t1
    def tan(j):
        if j<=0 or j>=len(keys)-1: return Vector(keys[0][1])*0
        return (Vector(keys[j+1][1])-Vector(keys[j-1][1]))/(keys[j+1][0]-keys[j-1][0])
    m1,m2=tan(i),tan(i+1); 
    if i==0: m1=(p2-p1)/h
    if i==len(keys)-2: m2=(p2-p1)/h
    k=(t-t1)/h
    return p1*(2*k**3-3*k*k+1)+m1*h*(k**3-2*k*k+k)+p2*(-2*k**3+3*k*k)+m2*h*(k**3-k*k)
def start(assets,hum,hdr,strength=1,rot=0,samples=40):
    G.A=assets; G.HUM=hum
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=G.sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE_NEXT'; sc.render.resolution_x=1080; sc.render.resolution_y=1920; sc.render.fps=24; sc.frame_end=2000
    e=sc.eevee; e.taa_render_samples=samples; e.use_shadows=True; e.use_raytracing=True; e.ray_tracing_options.resolution_scale='2'; e.shadow_pool_size='1024'; e.shadow_ray_count=1; e.shadow_step_count=6
    e.volumetric_tile_size='16'; sc.render.use_high_quality_normals=False
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.compression=15
    sc.render.hair_type='STRIP'; sc.render.use_persistent_data=True
    w=sc.world=bpy.data.worlds.new('w'); w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links
    x=n.new('ShaderNodeTexEnvironment'); x.image=bpy.data.images.load(f'{assets}/h/{hdr}.hdr'); m=n.new('ShaderNodeMapping'); c=n.new('ShaderNodeTexCoord')
    l.new(c.outputs['Generated'],m.inputs[0]); l.new(m.outputs[0],x.inputs[0]); m.inputs['Rotation'].default_value[2]=D(rot); l.new(x.outputs[0],n['Background'].inputs[0]) if 'night' not in hdr else None; n['Background'].inputs[1].default_value=strength
    if 'night' in hdr:
        q=n.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type='MULTIPLY'; q.inputs[0].default_value=1; l.new(x.outputs[0],q.inputs[6]); q.inputs[7].default_value=(.42,.62,1.25,1); l.new(q.outputs[2],n['Background'].inputs[0])
    cd=bpy.data.cameras.new('cam'); G.cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(G.cam); sc.camera=G.cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=3000; cd.clip_start=.02
def cam(loc,tgt,lens=30,focus=None,fstop=2.8,roll=0):
    c=G.cam; loc=Vector(loc); c.location=loc; q=(Vector(tgt)-loc).to_track_quat('-Z','Y'); c.rotation_mode='QUATERNION'; c.rotation_quaternion=q@Quaternion((0,0,1),D(roll)); c.data.lens=lens
    d=c.data.dof; d.use_dof=focus is not None
    if focus is not None: d.focus_distance=focus if isinstance(focus,(int,float)) else (Vector(focus)-loc).length; d.aperture_fstop=fstop
def link(o,parent=None):
    G.sc.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def mesh(name,v,f,m=None,uv=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],f); me.update()
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li); l.data.foreach_set('uv',np.asarray(uv,dtype=np.float32)[li].ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me)
    if m:
        for x in (m if isinstance(m,list) else [m]): me.materials.append(x)
    return link(o)
def im(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
def mat(name,col=(.8,.8,.8),rough=.6,metal=0,tex=None,scale=1,tint=None,emit=0,nor=1,box=False,trans=0,coat=0,noisec=0,haze=None,alpha=1,uvs=None,sat=1,val=1):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; out=n['Material Output']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    src=None
    if tex:
        c=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3 if not uvs else uvs; l.new(c.outputs['Object' if box else 'UV'],mp.inputs[0])
        def T(s,nc):
            t=n.new('ShaderNodeTexImage'); t.image=im(f'{G.A}/t/{tex}_{s}.jpg',nc); l.new(mp.outputs[0],t.inputs[0])
            if box: t.projection='BOX'; t.projection_blend=.25
            return t.outputs[0]
        src=T('d',False); l.new(T('r',True),b.inputs['Roughness']); q=n.new('ShaderNodeNormalMap'); q.inputs[0].default_value=nor; l.new(T('n',True),q.inputs[1]); l.new(q.outputs[0],b.inputs['Normal'])
        if sat!=1 or val!=1:
            h=n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; l.new(src,h.inputs['Color']); src=h.outputs[0]
        if tint:
            x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; l.new(src,x.inputs[6]); x.inputs[7].default_value=(*tint,1); src=x.outputs[2]
    if noisec:
        c=n.new('ShaderNodeTexCoord'); z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=noisec; z.inputs['Detail'].default_value=6; l.new(c.outputs['Object'],z.inputs[0]); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=.45; r.inputs[4].default_value=1.45; l.new(z.outputs[0],r.inputs[0])
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[6].default_value=(*col,1); l.new(r.outputs[0],x.inputs[7])
        if src: l.new(src,x.inputs[6])
        src=x.outputs[2]
        bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.3/noisec; l.new(z.outputs[0],bp.inputs['Height'])
        if not tex: l.new(bp.outputs[0],b.inputs['Normal'])
    if src: l.new(src,b.inputs['Base Color'])
    last=b.outputs[0]
    if trans:
        t=n.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(*col,1)
        if src: l.new(src,t.inputs[0])
        x=n.new('ShaderNodeMixShader'); x.inputs[0].default_value=trans; l.new(last,x.inputs[1]); l.new(t.outputs[0],x.inputs[2]); last=x.outputs[0]
    if haze:
        g=n.new('ShaderNodeCameraData'); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=haze[1]; r.inputs[2].default_value=haze[2]; r.inputs[4].default_value=haze[3]; l.new(g.outputs['View Distance'],r.inputs[0])
        e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*haze[0],1); x=n.new('ShaderNodeMixShader'); l.new(r.outputs[0],x.inputs[0]); l.new(last,x.inputs[1]); l.new(e.outputs[0],x.inputs[2]); last=x.outputs[0]
    if alpha<1: b.inputs['Alpha'].default_value=alpha; m.surface_render_method='BLENDED'
    l.new(last,out.inputs[0]); return m
def imgmat(name,path,rough=.7,trans=0,emit=0,fabric=False,crop=None,alpha=False):
    m=mat(name,rough=rough); n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; t=n.new('ShaderNodeTexImage'); t.image=im(path); t.extension='EXTEND'
    if crop:
        c=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(crop,1,1); l.new(c.outputs['UV'],mp.inputs[0]); l.new(mp.outputs[0],t.inputs[0])
    l.new(t.outputs[0],b.inputs['Base Color'])
    if alpha: l.new(t.outputs[1],b.inputs['Alpha']); m.surface_render_method='DITHERED'
    if emit: l.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if fabric:
        c=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(24,16,1); l.new(c.outputs['UV'],mp.inputs[0]); q=n.new('ShaderNodeTexImage'); q.image=im(f'{G.A}/t/waffle_pique_cotton_n.jpg',True); l.new(mp.outputs[0],q.inputs[0]); k=n.new('ShaderNodeNormalMap'); k.inputs[0].default_value=.5; l.new(q.outputs[0],k.inputs[1]); l.new(k.outputs[0],b.inputs['Normal']); b.inputs['Sheen Weight'].default_value=.15
    if trans:
        z=n.new('ShaderNodeBsdfTranslucent'); l.new(t.outputs[0],z.inputs[0]); x=n.new('ShaderNodeMixShader'); x.inputs[0].default_value=trans; l.new(b.outputs[0],x.inputs[1]); l.new(z.outputs[0],x.inputs[2]); l.new(x.outputs[0],n['Material Output'].inputs[0])
    return m
def box(name,c,s,m,bev=0,parent=None,rot=None,seg=2):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); bmesh.ops.scale(b,vec=s,verts=b.verts)
    if bev: bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=seg,affect='EDGES',profile=.5)
    uv=b.loops.layers.uv.new('UVMap')
    for f in b.faces:
        a=max(range(3),key=lambda i:abs(f.normal[i])); i,j=[(1,2),(0,2),(0,1)][a]
        for l in f.loops: l[uv].uv=(l.vert.co[i],l.vert.co[j])
        f.smooth=bool(bev)
    me=bpy.data.meshes.new(name); b.to_mesh(me); me.materials.append(m); o=link(bpy.data.objects.new(name,me),parent); o.location=c
    if rot: o.rotation_euler=rot
    return o
def lathe(name,prof,m,seg=48,parent=None,loc=(0,0,0)):
    v=[];f=[];uv=[];n=len(prof)
    for i in range(seg+1):
        a=2*math.pi*i/seg
        for j,(r,z) in enumerate(prof): v.append((r*math.cos(a),r*math.sin(a),z)); uv.append((i/seg*4,j/n*2))
    for i in range(seg):
        for j in range(n-1): a=i*n+j; f.append((a,a+n,a+n+1,a+1))
    o=mesh(name,v,f,m,uv,True); o.location=loc
    if parent: o.parent=parent
    b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data)
    e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=D(40); return o
def tube(name,pts,r,m,seg=8,parent=None,rr=None,cyc=False):
    pts=[Vector(p) for p in pts]; v=[];f=[];uv=[]; n=len(pts); up=Vector((0,0,1)); L=0
    for i,p in enumerate(pts):
        d=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized(); a=d.cross(up if abs(d.z)<.95 else Vector((1,0,0))).normalized(); b=a.cross(d); R=(rr[i] if rr else r); L+=(p-pts[i-1]).length if i else 0
        for k in range(seg): an=2*math.pi*k/seg; v.append(p+(a*math.cos(an)+b*math.sin(an))*R); uv.append((k/seg,L))
    for i in range(n-1):
        for k in range(seg): f.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    f.append(tuple(range(seg))[::-1]); f.append(tuple(range((n-1)*seg,n*seg)))
    o=mesh(name,v,f,m,uv,True)
    if parent: o.parent=parent
    return o
_ph={}
def ph(asset,names=None,loc=(0,0,0),rot=(0,0,0),s=1):
    """agrega un modelo de Poly Haven; devuelve un vacío padre"""
    p=f'{G.A}/m/{asset}/{asset}.blend'
    with bpy.data.libraries.load(p) as (a,b): b.objects=[x for x in a.objects if (names is None or x in names)]
    e=link(bpy.data.objects.new(asset,None)); out=[]
    for o in b.objects:
        if o and o.type=='MESH': G.sc.collection.objects.link(o); o.parent=e; out.append(o)
    e.location=loc; e.rotation_euler=rot; e.scale=(s,)*3; return e,out
def hum(names):
    """carga mallas de personajes"""
    with bpy.data.libraries.load(G.HUM) as (a,b): nm=[x for x in a.objects if any(x.startswith(n) for n in names)]; b.objects=list(nm)
    return dict(zip(nm,b.objects))
def person(ob,loc,rz=0,ropa=(.8,.8,.8),pelo=(.05,.035,.025),gorra=(.05,.08,.3)):
    o=link(ob.copy()); o.location=loc; o.rotation_euler=(0,0,rz); o['ropa']=list(ropa)+[1.]; o['pelo']=list(pelo)+[1.]; o['gorra']=list(gorra)+[1.]; return o
class Crowd:
    """copias instanciadas; index y posición se actualizan por fotograma"""
    def __init__(s,name,objs,pos,rot,ropa,pelo=None,gorra=None,scale=None):
        s.objs=sorted(objs,key=lambda o:o.name); s.n=len(pos); s.pos=np.asarray(pos,np.float32).copy()
        c=bpy.data.collections.new(name+'_src')
        for o in s.objs: c.objects.link(o)
        me=s.me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,p)) for p in pos],[],[]); s.ob=link(bpy.data.objects.new(name,me))
        def at(k,t,v,key='value'):
            a=me.attributes.new(k,t,'POINT'); a.data.foreach_set(key,np.asarray(v,dtype=np.int32 if t=='INT' else np.float32).ravel())
        z=np.ones((s.n,1),np.float32)
        at('ropa','FLOAT_COLOR',np.hstack([ropa,z]),'color'); at('pelo','FLOAT_COLOR',np.hstack([pelo if pelo is not None else np.tile([.05,.035,.025],(s.n,1)),z]),'color'); at('gorra','FLOAT_COLOR',np.hstack([gorra if gorra is not None else np.tile([.05,.08,.3],(s.n,1)),z]),'color')
        r=np.zeros((s.n,3),np.float32); r[:,2]=rot; at('rotv','FLOAT_VECTOR',r,'vector'); at('esc','FLOAT',scale if scale is not None else np.ones(s.n)); at('idx','INT',np.zeros(s.n))
        t=bpy.data.node_groups.new(name,'GeometryNodeTree'); t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=t.nodes; l=t.links
        i=n.new('NodeGroupInput'); o=n.new('NodeGroupOutput'); q=n.new('GeometryNodeInstanceOnPoints'); ci=n.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=c; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
        def na(k,t):
            a=n.new('GeometryNodeInputNamedAttribute'); a.data_type=t; a.inputs[0].default_value=k; return a.outputs[0]
        e=n.new('FunctionNodeEulerToRotation'); l.new(na('rotv','FLOAT_VECTOR'),e.inputs[0]); l.new(i.outputs[0],q.inputs['Points']); l.new(ci.outputs[0],q.inputs['Instance']); q.inputs['Pick Instance'].default_value=True; l.new(na('idx','INT'),q.inputs['Instance Index']); l.new(e.outputs[0],q.inputs['Rotation']); l.new(na('esc','FLOAT'),q.inputs['Scale']); l.new(q.outputs[0],o.inputs[0])
        s.ob.modifiers.new('gn','NODES').node_group=t
    def set(s,idx=None,pos=None,rot=None):
        if idx is not None: s.me.attributes['idx'].data.foreach_set('value',np.asarray(idx,np.int32))
        if pos is not None: s.me.vertices.foreach_set('co',np.asarray(pos,np.float32).ravel())
        if rot is not None:
            r=np.zeros((s.n,3),np.float32); r[:,2]=rot; s.me.attributes['rotv'].data.foreach_set('vector',r.ravel())
        s.me.update()
class Flag:
    NX,NY=84,56
    def __init__(s,code,w=5.4,seed=0):
        s.w=w; s.h=w/1.5; s.seed=seed; s.ag=None; X,Y=s.NX,s.NY
        u,v=np.meshgrid(np.linspace(0,1,X+1),np.linspace(0,1,Y+1)); s.u,s.v=u,v
        idx=lambda i,j:j*(X+1)+i
        f=[(idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)) for j in range(Y) for i in range(X)]
        s.m=imgmat('band_'+code,f'{HERE}/flags/{code}.png',rough=.75,trans=.22,fabric=True,crop=(804/1080 if code=='CU' else None))
        s.ob=mesh('bandera_'+code,np.stack([u*s.w,0*u,v*s.h],-1).reshape(-1,3),f,s.m,np.stack([u,v],-1).reshape(-1,2),True); s.update(0)
    def update(s,t):
        # fase y amplitud con agitación (t0,t1)
        a=0;extra=0
        if s.ag:
            t0,t1=s.ag; a=ss(t0-.1,t0+.35,t)*(1-ss(t1-.2,t1+.6,t)); N=60
            extra=sum(ss(t0-.1,t0+.35,x)*(1-ss(t1-.2,t1+.6,x)) for x in np.linspace(0,max(t,1e-3),N))*t/N
        T=t*.85+extra*1.5+s.seed*3.7; u,v=s.u,s.v; P=2*np.pi; amp=(.25+.95*u**.7)*(1+.55*a)
        th=amp*(.62*np.sin(P*(1.25*u-T)+1.1*v+s.seed)+.30*np.sin(P*(2.3*u-1.7*T)-2.1*v+s.seed*2)+.13*np.sin(P*(4.3*u-2.6*T)+3.5*v))
        dx=s.w/s.NX; x=np.cumsum(np.cos(th),1)*dx; y=np.cumsum(np.sin(th),1)*dx; x-=x[:,:1]; y-=y[:,:1]
        z=v*s.h-(.10-.06*a)*s.h*u**1.4*(1+.35*np.sin(P*(.5*T)))+.035*s.h*u*np.sin(P*(1.1*u-T)+1.5)-.02*s.h*u*(v-.5)
        s.ob.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); s.ob.data.update()
def spot(loc,tgt,e,size=1,ang=60,col=(1,1,1),shadow=True,blend=.5):
    d=bpy.data.lights.new('s','SPOT'); d.energy=e; d.spot_size=D(ang); d.shadow_soft_size=size; d.color=col; d.spot_blend=blend; d.use_shadow=shadow; o=link(bpy.data.objects.new('s',d)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def area(loc,tgt,e,size=2,col=(1,1,1),shadow=True):
    d=bpy.data.lights.new('a','AREA'); d.energy=e; d.size=size; d.color=col; d.use_shadow=shadow; o=link(bpy.data.objects.new('a',d)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def sun(rot,e,col=(1,.93,.82),ang=.6):
    d=bpy.data.lights.new('sun','SUN'); d.energy=e; d.color=col; d.angle=D(ang); d.shadow_cascade_count=4 if hasattr(d,'shadow_cascade_count') else 0; o=link(bpy.data.objects.new('sun',d)); o.rotation_euler=[D(x) for x in rot]; return o
def fbm(x,y,s,oc=5,seed=0):
    r=np.random.RandomState(seed); o=np.zeros_like(x,dtype=float); a=1
    for k in range(oc):
        g=r.rand(257,257); px=(x*s*2**k+31.7*k)%256; py=(y*s*2**k+17.3*k)%256; i=px.astype(int); j=py.astype(int); fx=px-i; fy=py-j; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
        o+=a*((g[j,i]*(1-fx)+g[j,i+1]*fx)*(1-fy)+(g[j+1,i]*(1-fx)+g[j+1,i+1]*fx)*fy); a*=.5
    return o/2
def grid(name,x0,x1,y0,y1,nx,ny,hf,m,uvs=.1):
    x,y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny)); z=hf(x,y); f=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    return mesh(name,np.stack([x,y,z],-1).reshape(-1,3),f,m,np.stack([x*uvs,y*uvs],-1).reshape(-1,2),True)
def palm_mesh(seed,h=9):
    r=random.Random(seed); tr=mat('tronco',(.23,.17,.12),.9,noisec=3); gr=mat('hoja_palma',(.055,.15,.025),.5,trans=.3,noisec=1.2)
    lean=r.uniform(.08,.28)*h; a=r.uniform(0,6.28); pts=[(lean*math.cos(a)*(k/14)**2,lean*math.sin(a)*(k/14)**2,h*k/14) for k in range(15)]
    t=tube('palma',pts,.2,tr,10,rr=[.24-.12*(k/14)+(.09 if k==0 else 0)+.012*(k%2) for k in range(15)]); top=Vector(pts[-1]); v=[];f=[]
    for i in range(22):
        an=i*2.399+r.uniform(-.2,.2); el=lerp(1.15,-.45,i/21)+r.uniform(-.1,.1); L=r.uniform(2.9,3.7); d=Vector((math.cos(an),math.sin(an),0)); p=top.copy(); e=el; side=Vector((-math.sin(an),math.cos(an),0)); prev=None
        for k in range(22):
            q=p+(d*math.cos(e)+Vector((0,0,math.sin(e))))*(L/22); e-=.085+.03*k/22
            if k>1:
                wl=.75*math.sin(math.pi*min(1,(k+1.5)/23.5))**.6
                for sg in (-1,1):
                    tip=p.lerp(q,.5)+side*sg*wl*.8+Vector((0,0,-wl*.45))+(q-p)*2.2; b=len(v); v+=[p,p.lerp(q,.75),tip]; f.append((b,b+1,b+2))
            b=len(v); v+=[p+side*.02,p-side*.02,q-side*.015,q+side*.015]; f.append((b,b+1,b+2,b+3)); p=q
    fr=mesh('fr',v,f,gr); bpy.ops.object.select_all(action='DESELECT'); fr.select_set(True); t.select_set(True); bpy.context.view_layer.objects.active=t; bpy.ops.object.join(); return t
def fuse(obs):
    """une mallas estáticas en una sola (menos llamadas de dibujo)"""
    ms=[];seen=set()
    for o in obs:
        for x in [o]+list(o.children_recursive):
            if x.type=='MESH' and x.name not in seen: seen.add(x.name); ms.append(x)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); names=set()
    for x in ms:
        if x.data.users>1: x.data=x.data.copy()
        x.modifiers.clear(); x.select_set(True); 
        if x.data.uv_layers: x.data.uv_layers[0].name='UVMap'
    base=ms[0]; mw=base.matrix_world.copy(); bpy.context.view_layer.objects.active=base; bpy.ops.object.join(); return base
def suave(m,k,p=2.0):
    """humo suave: la transparencia se desvanece hacia el borde de la esfera"""
    if m.get('suave'): return m
    m['suave']=1; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; w=n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value=.5; a=n.new('ShaderNodeMath'); a.operation='SUBTRACT'; a.inputs[0].default_value=1; l.new(w.outputs['Facing'],a.inputs[1]); c=n.new('ShaderNodeMath'); c.operation='POWER'; l.new(a.outputs[0],c.inputs[0]); c.inputs[1].default_value=p; d=n.new('ShaderNodeMath'); d.operation='MULTIPLY'; l.new(c.outputs[0],d.inputs[0]); d.inputs[1].default_value=k; l.new(d.outputs[0],b.inputs['Alpha']); return m
_pal=[]
def palms(pl):
    if not _pal:
        for k in range(3): o=palm_mesh(k,[8,10,12][k]); _pal.append(o); o.location=(0,0,-500)
    out=[]
    for i,(x,y,z,s) in enumerate(pl):
        o=link(_pal[i%3].copy()); o.location=(x,y,z); o.scale=(s,)*3; o.rotation_euler=(0,0,i*1.9); out.append(o)
    G.upd.append(lambda t,out=out:[setattr(o,'rotation_euler',(.02*math.sin(t*1.3+i),.025*math.sin(t*1.7+i*2),i*1.9)) for i,o in enumerate(out)])
    return out
def text(s,loc,size,m,rot=(90,0,0),ext=.02,al='CENTER',parent=None):
    c=bpy.data.curves.new('txt','FONT'); c.body=s; c.font=bpy.data.fonts.load(f'{HERE}/mont900.ttf',check_existing=True); c.size=size; c.extrude=ext; c.align_x=al; c.align_y='CENTER'; c.bevel_depth=ext*.15; c.materials.append(m); o=link(bpy.data.objects.new('txt',c),parent); o.location=loc; o.rotation_euler=[D(x) for x in rot]; return o
def proj(p):
    c=world_to_camera_view(G.sc,G.cam,Vector(p)); return [round(c.x*1080,1),round((1-c.y)*1920,1),round(c.z,2)]
def show(obs,v):
    for o in obs:
        o.hide_render=not v
        for c in o.children_recursive: c.hide_render=not v
def baseball(R=1,parent=None):
    e,o=ph('baseball_01',['baseball_01']); e.scale=(R/.0375,)*3; o[0].data.materials[0].node_tree.nodes; return e,o[0]
def trophy(loc,s=1):
    e=link(bpy.data.objects.new('trofeo',None)); e.location=loc; e.scale=(s,)*3; au=mat('oro',(1.,.62,.16),.16,1.); dk=mat('base_t',(.03,.02,.015),.25,coat=.6)
    lathe('b0',[(0,0),(.26,0),(.26,.09),(.22,.11),(.22,.2),(0,.2)],dk,64,e)
    lathe('b1',[(0,.2),(.17,.2),(.17,.225),(.06,.27),(.04,.34),(.07,.38),(.04,.42),(.05,.5),(.16,.60),(.225,.75),(.24,.93),(.25,.95),(.235,.95),(.2,.80),(0,.66)],au,64,e)
    for sg in (-1,1): tube('asa',[(sg*(.2+.17*math.sin(math.pi*k/14)),0,.66+.25*k/14) for k in range(15)],.017,au,10,e)
    q,_=baseball(.17); q.parent=e; q.location=(0,0,1.03); _.data=_.data.copy(); _.data.materials[0]=au
    for k in range(5): 
        a=k*2*math.pi/5; tube('hoja',[(math.cos(a)*(.05+.0*j),math.sin(a)*.05,.4) if j==0 else (math.cos(a)*(.05+.2*math.sin(j*.35)),math.sin(a)*(.05+.2*math.sin(j*.35)),.42+.06*j) for j in range(5)],.012,au,6,e,rr=[.012,.016,.014,.01,.003])
    return e
def render(shots,out,frames=None,step=1,pct=100):
    """shots: [(nombre,t0,t1,fn(t))]; escribe out/fNNNNN.png y out/pts_*.json"""
    os.makedirs(out,exist_ok=True); import time
    G.sc.render.resolution_percentage=pct
    for nm,t0,t1,fn in shots:
        P={}; f0,f1=round(t0*24),round(t1*24); fs=[f for f in range(f0,f1,step)] if frames is None else [f for f in frames if f0<=f<f1]
        for f in fs:
            p=f'{out}/f{f:05d}.png'; t=f/24; G.sc.frame_set(f)
            for u in G.upd: u(t)
            pt=fn(t) or {}; bpy.context.view_layer.update(); P[f]={k:proj(v) for k,v in pt.items()}
            if os.environ.get('NORENDER') or (os.path.exists(p) and os.path.getsize(p)>1000): continue
            a=time.time(); G.sc.render.filepath=p; bpy.ops.render.render(write_still=True); print(f'FRAME {nm} {f} {time.time()-a:.2f}s',flush=True)
        json.dump(P,open(f'{out}/pts_{nm}.json','w')); print('SHOT',nm,len(fs),flush=True)
