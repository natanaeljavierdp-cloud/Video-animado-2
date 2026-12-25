"""Workbench G-buffer renderer + helpers"""
import bpy,bmesh,math,os,numpy as np
from mathutils import Vector,Matrix,Euler
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP='/dev/shm/gb_%d'%os.getpid()
S=None
def init(w=1080,h=1920):
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S=bpy.context.scene
    S.render.engine='BLENDER_WORKBENCH'
    S.render.resolution_x=w;S.render.resolution_y=h;S.render.resolution_percentage=100
    S.display.render_aa='OFF'
    S.view_settings.view_transform='Raw'
    S.render.film_transparent=True
    sh=S.display.shading
    sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False
    cd=bpy.data.cameras.new('cam');c=bpy.data.objects.new('cam',cd);S.collection.objects.link(c)
    S.camera=c;cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.clip_start=.02;cd.clip_end=400
    ld=bpy.data.cameras.new('lcam');l=bpy.data.objects.new('lcam',ld);S.collection.objects.link(l)
    ld.sensor_fit='VERTICAL';ld.sensor_height=24;ld.clip_start=.05;ld.clip_end=200
    vl=S.view_layers[0];vl.use_pass_z=True;vl.use_pass_combined=True
    im=S.render.image_settings
    try: im.media_type='MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format='OPEN_EXR_MULTILAYER';im.color_depth='16';im.exr_codec='NONE'
    return S
# ---------- materials (albedo encoded x0.5 ; emissive .5+.5c)
_m={}
def mat(c,emi=False,tex=None):
    k=(tuple(c) if c is not None else None,emi,tex)
    if k in _m and _m[k][0]==id(S): return _m[k][1]
    m=bpy.data.materials.new('m%d'%len(_m))
    if tex:
        m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
        n=nt.nodes.new('ShaderNodeTexImage');n.image=teximg(tex,c);nt.nodes.active=n
        n.select=True
    else:
        v=[(.5+.5*x) if emi else .499*x for x in c]
        m.diffuse_color=(*v,1)
    _m[k]=(id(S),m);return m
_im={}
def teximg(path,tint=None,emi=False):
    import cv2
    a=cv2.imread(path,cv2.IMREAD_UNCHANGED)
    if a.ndim==2:a=cv2.cvtColor(a,cv2.COLOR_GRAY2BGR)
    a=a[...,:3][...,::-1].astype(np.float32)/255
    a=a**2.2
    if tint is not None:a=a*np.array(tint,np.float32)
    a=np.clip(a,0,1)
    a=(.5+.5*a) if emi else a*.499
    h,w=a.shape[:2]
    im=bpy.data.images.new(os.path.basename(path),w,h,float_buffer=True,alpha=False)
    im.colorspace_settings.name='Non-Color'
    b=np.ones((h,w,4),np.float32);b[...,:3]=a[::-1];im.pixels.foreach_set(b.ravel());im.update()
    im.pack()
    return im
def T(n):
    d=f'{R}/assets/tex/{n}';return d+'/'+[f for f in os.listdir(d) if 'Color' in f and f.endswith('.jpg')][0]
# ---------- mesh
def obj(name,verts,faces,m=None,smooth=False,uv=None,loc=(0,0,0),rot=(0,0,0),sc=(1,1,1),parent=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in verts],[],[tuple(f) for f in faces]);me.update()
    if uv is not None:
        l=me.uv_layers.new(name='UV');idx=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',idx)
        l.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o)
    if m is not None:
        for x in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(x)
    o.location=loc;o.rotation_euler=rot;o.scale=sc
    if parent:o.parent=parent
    return o
def bm_obj(name,bm,m,smooth=False,**k):
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o)
    if m: me.materials.append(m)
    o.location=k.get('loc',(0,0,0));o.rotation_euler=k.get('rot',(0,0,0));o.scale=k.get('sc',(1,1,1))
    if k.get('parent'):o.parent=k['parent']
    return o
def boxuv(me,s=1.0):
    """triplanar-ish uv by dominant normal in object space"""
    l=me.uv_layers.new(name='UV') if not me.uv_layers else me.uv_layers[0]
    for p in me.polygons:
        n=p.normal;a=max(range(3),key=lambda i:abs(n[i]))
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index].co
            l.data[li].uv={0:(v.y/s,v.z/s),1:(v.x/s,v.z/s),2:(v.x/s,v.y/s)}[a]
def box(sz,m,loc=(0,0,0),rot=(0,0,0),bev=0,uvs=None,parent=None,name='box'):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=Vector((v.co.x*sz[0],v.co.y*sz[1],v.co.z*sz[2]))
    if bev:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,profile=.6,affect='EDGES')
    o=bm_obj(name,bm,m,loc=loc,rot=rot,parent=parent)
    if uvs:boxuv(o.data,uvs)
    return o
def lathe(prof,m,n=24,smooth=True,**k):
    """prof list (r,z)"""
    v=[];f=[];N=len(prof)
    for i in range(n):
        a=2*math.pi*i/n
        for r,z in prof:v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n):
        j=(i+1)%n
        for q in range(N-1):f.append((i*N+q,j*N+q,j*N+q+1,i*N+q+1))
    return obj(k.pop('name','lathe'),v,f,m,smooth,**k)
def cyl(r,h,m,n=16,r2=None,smooth=True,**k):
    r2=r if r2 is None else r2
    return lathe([(0,0),(r,0),(r,0),(r2,h),(r2,h),(0,h)],m,n,smooth,**k)
def sph(r,m,n=16,**k):
    return lathe([(r*math.sin(math.pi*i/(n//2+2)),-r*math.cos(math.pi*i/(n//2+2))) for i in range(n//2+3)],m,n,**k)
def tube(pts,r,m,n=8,closed=False,**k):
    pts=[Vector(p) for p in pts];v=[];f=[];N=len(pts);u=Vector((0,0,1))
    rs=r if hasattr(r,'__len__') else [r]*N
    for i,p in enumerate(pts):
        d=(pts[(i+1)%N if closed else min(i+1,N-1)]-pts[i-1 if (closed or i) else 0]).normalized()
        a=d.cross(u);a=a.normalized() if a.length>1e-4 else Vector((1,0,0));b=d.cross(a).normalized()
        for j in range(n):
            t=2*math.pi*j/n;v.append(p+(a*math.cos(t)+b*math.sin(t))*rs[i])
    for i in range(N if closed else N-1):
        for j in range(n):
            i2=(i+1)%N;f.append((i*n+j,i*n+(j+1)%n,i2*n+(j+1)%n,i2*n+j))
    return obj(k.pop('name','tube'),v,f,m,True,**k)
def grid(w,h,nx,ny,m,uvs=1.0,fn=None,**k):
    v=[];uv=[];f=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=(i/nx-.5)*w;y=(j/ny-.5)*h;z=fn(x,y) if fn else 0
            v.append((x,y,z));uv.append((x/uvs,y/uvs) if uvs else (i/nx,j/ny))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i;f.append((a,a+1,a+nx+2,a+nx+1))
    return obj(k.pop('name','grid'),v,f,m,True,uv,**k)
def blob(caps,m,vox=.03,smooth=6,name='blob',**k):
    """caps: (p0,p1,r0,r1) merged with voxel remesh -> organic body"""
    bm=bmesh.new()
    for p0,p1,r0,r1 in caps:
        p0=Vector(p0);p1=Vector(p1);L=(p1-p0).length;n=max(2,int(L/(max(min(r0,r1),.02)*.35)))
        for i in range(n+1):
            t=i/n;c=p0.lerp(p1,t);r=r0+(r1-r0)*t
            bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r,matrix=Matrix.Translation(c))
    o=bm_obj(name,bm,m,True,**k)
    a=o.modifiers.new('r','REMESH');a.mode='VOXEL';a.voxel_size=vox;a.use_smooth_shade=True
    b=o.modifiers.new('s','SMOOTH');b.iterations=smooth;b.factor=.5
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear();o.data=me
    if m and not me.materials:me.materials.append(m)
    return o
def empty(loc=(0,0,0),parent=None,rot=(0,0,0)):
    o=bpy.data.objects.new('e',None);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rot
    if parent:o.parent=parent
    return o
def dup(o,loc=None,rot=None,sc=None,parent=None):
    n=o.copy();S.collection.objects.link(n)
    if loc is not None:n.location=loc
    if rot is not None:n.rotation_euler=rot
    if sc is not None:n.scale=sc if hasattr(sc,'__len__') else (sc,)*3
    if parent:n.parent=parent
    return n
def join(objs,name='j'):
    """fast static merge in world space (keeps materials & uv)"""
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    # make data single user
    for o in objs:
        if o.data.users>1:o.data=o.data.copy()
        if not o.data.uv_layers:o.data.uv_layers.new(name='UV')
        o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0];bpy.ops.object.join();a=objs[0]
    a.data.transform(a.matrix_world);a.parent=None;a.matrix_world=Matrix();a.data.update();return a
# ---------- camera
def look(o,pos,tgt,roll=0,lens=None):
    p=Vector(pos);d=Vector(tgt)-p;q=d.to_track_quat('-Z','Y');m=q.to_matrix().to_4x4()
    if roll:m=m@Matrix.Rotation(roll,4,'Z')
    o.matrix_world=Matrix.Translation(p)@m
    if lens:o.data.lens=lens
def _rexr(fn):
    import OpenEXR
    with OpenEXR.File(fn) as f:
        out={}
        for p in f.parts:
            for k,c in p.channels.items(): out[k]=c.pixels
        return out
def passes(cam,w,h,color=True,normal=True):
    """returns albedo(h,w,3) lin, z(h,w), nrm(h,w,3) view"""
    sh=S.display.shading;S.camera=cam;S.render.resolution_x=w;S.render.resolution_y=h
    res=[]
    def ren(tag):
        S.render.filepath=TMP+tag+'.exr';bpy.ops.render.render(write_still=True);d=_rexr(TMP+tag+'.exr')
        rgb=[k for k in d if 'ombined' in k][0];z=[k for k in d if 'epth' in k or k.endswith('.Z')or k.endswith('.V')]
        a=d[rgb];return a,(d[z[0]] if z else None)
    A=N=None;Z=None
    if color or not normal:
        sh.light='FLAT';sh.color_type='TEXTURE' if color else 'SINGLE'
        A,Z=ren('a')
    if normal:
        sh.light='MATCAP';sh.studio_light='check_normal+y.exr';sh.color_type='SINGLE';sh.single_color=(1,1,1)
        N,Z2=ren('n')
        if Z is None:Z=Z2
    return A,Z,N
