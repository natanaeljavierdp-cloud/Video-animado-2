# Kit de render: Blender Workbench -> albedo / normales / profundidad por capa
import bpy,numpy as np,os,time,OpenEXR
from mathutils import Matrix
W,H=1080,1920;AA='5'
SHM='/dev/shm/vyc%d'%os.getpid();os.makedirs(SHM,exist_ok=True)
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_mc=ROOT+'/normal_matcap.exr'
def _matcap():
    n=1024;y,x=np.mgrid[0:n,0:n];nx=(x+.5)/n*2-1;ny=1-(y+.5)/n*2
    r=np.sqrt(nx*nx+ny*ny);s=np.where(r>.999,.999/np.maximum(r,1e-6),1);nx=nx*s;ny=ny*s
    nz=np.sqrt(np.maximum(0,1-nx*nx-ny*ny));a=np.stack([nx*.5+.5,ny*.5+.5,nz*.5+.5],-1).astype(np.float32)
    OpenEXR.File({"compression":OpenEXR.NO_COMPRESSION,"type":OpenEXR.scanlineimage},{"RGB":a}).write(_mc)
def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=W;s.render.resolution_y=H;s.render.film_transparent=True
    s.view_settings.view_transform='Raw';s.view_settings.look='None'
    s.display.render_aa='8';s.render.dither_intensity=0
    vl=s.view_layers[0];vl.use_pass_z=True
    im=s.render.image_settings;im.media_type='MULTI_LAYER_IMAGE' if hasattr(im,'media_type') else 0
    im.file_format='OPEN_EXR_MULTILAYER';im.color_depth='16';im.exr_codec='NONE'
    if not os.path.exists(_mc): _matcap()
    global MC;MC=bpy.context.preferences.studio_lights.load(_mc,'MATCAP')
    sh=s.display.shading;sh.show_object_outline=False;sh.show_cavity=False;sh.show_shadows=False;sh.show_specular_highlight=False
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o
    c.sensor_fit='VERTICAL';c.sensor_height=24
    return s
_img={}
def image(path_or_arr,name=None,linear=False):
    if isinstance(path_or_arr,str):
        if path_or_arr not in _img: _img[path_or_arr]=bpy.data.images.load(path_or_arr);_img[path_or_arr].colorspace_settings.name='Non-Color' if path_or_arr.endswith('_e.png') else 'sRGB'
        return _img[path_or_arr]
    a=path_or_arr;h,w=a.shape[:2];im=bpy.data.images.new(name or 'im',w,h,float_buffer=False)
    b=np.ones((h,w,4),np.float32);b[...,:a.shape[2]]=a[::-1];im.pixels.foreach_set(b.ravel());im.update();im.pack();return im
_mat={}
def material(img):
    k=img.name
    if k not in _mat:
        m=bpy.data.materials.new(k);m.use_nodes=True;nt=m.node_tree
        t=nt.nodes.new('ShaderNodeTexImage');t.image=img;nt.nodes.active=t;m['tn']=t.name;_mat[k]=m
    return _mat[k]
OBJ={}
def mesh(name,V,F,UV,img,layer='mid',smooth=True):
    """V (n,3); F (m,3|4); UV por vertice (n,2) o por loop (m*k,2)"""
    V=np.asarray(V,np.float32);F=np.asarray(F,np.int32);m,k=F.shape
    me=bpy.data.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel())
    me.loops.add(m*k);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(m);me.polygons.foreach_set('loop_start',np.arange(m,dtype=np.int32)*k)
    me.update(calc_edges=True)
    if UV is not None:
        UV=np.asarray(UV,np.float32);l=me.uv_layers.new(name='u');l.data.foreach_set('uv',(UV if len(UV)==m*k else UV[F.ravel()]).ravel())
    me.polygons.foreach_set('use_smooth',np.full(m,smooth));me.update()
    if img is not None: me.materials.append(material(img if not isinstance(img,str) else image(img)))
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o['layer']=layer;OBJ[name]=o;return o
def setv(name,V):
    me=OBJ[name].data;V=np.asarray(V,np.float32);me.vertices.foreach_set('co',V.ravel());me.update();BB[name]=(V.reshape(-1,3).min(0),V.reshape(-1,3).max(0))
BB={};LOD=13.
def _bb(n):
    me=OBJ[n].data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);BB[n]=(v.min(0),v.max(0))
def cull(names,c):
    M=c['M'];o=[]
    for n in names:
        if n not in BB: _bb(n)
        a,b=BB[n]
        if n.startswith(('peb','grass')) and np.linalg.norm(np.maximum(np.maximum(a-c['eye'],c['eye']-b),0))>LOD: continue
        P=np.array([[x,y,z] for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])])-c['eye'];q=P@M[:3,:3];z=-q[:,2];f=c['f']
        if (z<.01).all() or (q[:,0]*f>z*W*.5+1).all() or (-q[:,0]*f>z*W*.5+1).all() or (q[:,1]*f>z*H*.5+1).all() or (-q[:,1]*f>z*H*.5+1).all(): continue
        o.append(n)
    return o
def show(names):
    s=set(names)
    for k,o in OBJ.items(): o.hide_render=k not in s
def cam(eye,target,lens=35,roll=0,up=(0,0,1)):
    e=np.array(eye,float);f=np.array(target,float)-e;f/=np.linalg.norm(f)
    r=np.cross(f,up);r/=np.linalg.norm(r);u=np.cross(r,f)
    if roll: c,s_=np.cos(roll),np.sin(roll);r,u=r*c+u*s_,u*c-r*s_
    M=np.eye(4);M[:3,0]=r;M[:3,1]=u;M[:3,2]=-f;M[:3,3]=e
    return dict(M=M,f=lens/24*H,eye=e,lens=lens)   # f en pixeles (sensor vertical 24mm)
def setcam(c,near=.02,far=4000):
    s=bpy.context.scene;o=s.camera;o.data.type='PERSP';o.data.lens=c['lens'];o.data.clip_start=near;o.data.clip_end=far
    o.matrix_world=Matrix(c['M'].tolist());s.render.resolution_x=W;s.render.resolution_y=H
def _render(tag):
    s=bpy.context.scene;p=f'{SHM}/{tag}.exr';s.render.filepath=p;bpy.ops.render.render(write_still=True)
    f=OpenEXR.File(p,separate_channels=True);ch={}
    for q in f.parts:
        for k,v in q.channels.items(): ch[k if '.' in k else str(q.name())+'.'+k]=v
    return ch
def _z(ch):
    for k in ch:
        if 'Depth' in k or k.endswith('.Z'): return ch[k].pixels
    raise KeyError(list(ch))
def _get(ch,suf): 
    for k in ch:
        if k.endswith(suf): return ch[k].pixels
def render(names,c,normal=True,near=.02,far=4000,aa=None):
    """-> albedo RGBA (lineal, premult), normal mundo, profundidad (distancia eje z)"""
    names=cull(names,c);show(names);setcam(c,near,far);s=bpy.context.scene;sh=s.display.shading
    sh.light='FLAT';sh.color_type='TEXTURE';s.display.render_aa=aa or AA
    ch=_render('a');A=np.stack([_get(ch,'Combined.'+x) for x in 'RGBA'],-1).astype(np.float32)
    Z=_z(ch).astype(np.float32)
    N=None
    if normal:
        sh.light='MATCAP';sh.studio_light=MC.name;sh.color_type='SINGLE';sh.single_color=(1,1,1);s.display.render_aa='FXAA'
        ch=_render('n');n=np.stack([_get(ch,'Combined.'+x) for x in 'RGB'],-1).astype(np.float32);N=n
    return A,N,Z
def flat(names,c,near=.02,far=4000):
    names=cull(names,c);show(names);setcam(c,near,far);s=bpy.context.scene;sh=s.display.shading;sh.light='FLAT';sh.color_type='TEXTURE';s.display.render_aa='5'
    ch=_render('a');return np.stack([_get(ch,'Combined.'+x) for x in 'RGBA'],-1).astype(np.float32)
def shadow(names,center,ldir,size,res=2048,depth=400):
    """mapa de sombras ortografico; ldir = direccion HACIA la luz"""
    show(names);l=np.array(ldir,float);l/=np.linalg.norm(l);e=np.array(center,float)+l*depth/2
    c=cam(e,center,up=(0,0,1) if abs(l[2])<.95 else (0,1,0));s=bpy.context.scene;o=s.camera
    o.data.type='ORTHO';o.data.ortho_scale=size;o.data.clip_start=.01;o.data.clip_end=depth*1.2;o.matrix_world=Matrix(c['M'].tolist())
    s.render.resolution_x=s.render.resolution_y=res;sh=s.display.shading;sh.light='FLAT';sh.color_type='SINGLE';s.display.render_aa='OFF'
    ch=_render('s');Z=_z(ch).astype(np.float32)
    return dict(Z=np.where(Z>1e6,1e9,Z).astype(np.float32),R=c['M'][:3,:3].T.astype(np.float32),e=e.astype(np.float32),size=float(size),res=res)
