"""Blender Workbench -> G-buffer (albedo por textura, normales+brillo, profundidad)."""
import bpy,numpy as np,OpenEXR,os,math
from mathutils import Matrix
class Stage:
    def __init__(s,res=(1080,1920),aa='8'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=s.sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';r=sc.render
        r.resolution_x,r.resolution_y=res;r.resolution_percentage=100;r.film_transparent=True;r.use_persistent_data=True;s.res=res
        sc.view_layers[0].use_pass_z=True;im=r.image_settings;im.media_type='MULTI_LAYER_IMAGE';im.file_format='OPEN_EXR_MULTILAYER';im.exr_codec='NONE';im.color_depth='16'
        d=sc.display;d.render_aa=aa;s.aa=aa;sh=d.shading;sh.show_shadows=sh.show_cavity=sh.show_object_outline=sh.show_specular_highlight=False;sh.show_backface_culling=False
        sc.view_settings.view_transform='Standard'
        c=bpy.data.cameras.new('c');s.cam=bpy.data.objects.new('c',c);sc.collection.objects.link(s.cam);c.sensor_fit='VERTICAL'
        q=bpy.data.cameras.new('q');s.sun=bpy.data.objects.new('q',q);sc.collection.objects.link(s.sun);q.type='ORTHO'
        import tempfile
        n=1024;y,x=np.mgrid[0:n,0:n];a=((x+.5)/n-.5)/.496;b=-(((y+.5)/n)-.5)/.496;r=np.hypot(a,b);q=np.where(r>.9995,.9995/np.maximum(r,1e-6),1);a,b=a*q,b*q
        im=np.stack([a*.5+.5,b*.5+.5,np.sqrt(np.maximum(0,1-a*a-b*b))*.5+.5],0).astype(np.float32);pth=os.path.join(tempfile.mkdtemp(),'nrm_pd.exr')
        with OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'R':im[0],'G':im[1],'B':im[2]}) as f:f.write(pth)
        s.mc=bpy.context.preferences.studio_lights.load(pth,'MATCAP').name
        s.objs={};s.img={};s.mats={};s.tmp=f'/dev/shm/g{os.getpid()}.exr'
    def image(s,n,a):
        h,w=a.shape[:2];i=s.img.get(n)
        if i is None: i=s.img[n]=bpy.data.images.new(n,w,h,alpha=False,float_buffer=False);i.colorspace_settings.name='sRGB'
        p=np.ones((h,w,4),np.float32);p[...,:3]=a[::-1,:,:3].astype(np.float32)/255;i.pixels.foreach_set(p.ravel());i.update();return i
    def mat(s,n,a,g=.1):
        """g: 0-.5 dieléctrico (brillo), .5-.75 metal, .75-1 translúcido miel"""
        if n in s.mats:return n
        if not isinstance(a,np.ndarray):a=np.full((4,4,3),np.array(a)*255 if max(a)<=1 else a,np.uint8)
        m=s.mats[n]=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=s.image(n,a);m.node_tree.nodes.active=t
        m.diffuse_color=(1,1,max(g,.02),1);return n
    def add(s,n,m,mat,smooth=True,shadow=True):
        me=bpy.data.meshes.new(n);v,f,uv=m['v'],m['f'],m['uv'];nv=len(v)
        if f.shape[1]==4:
            k=f>=0;cnt=k.sum(1);lo=f[k]
        else:cnt=np.full(len(f),3);lo=f.ravel()
        me.vertices.add(nv);me.vertices.foreach_set('co',v.ravel());me.loops.add(len(lo));me.loops.foreach_set('vertex_index',lo.astype(np.int32))
        me.polygons.add(len(cnt));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32))
        u=me.uv_layers.new(name='uv');u.data.foreach_set('uv',uv[lo].ravel().astype(np.float32))
        me.update(calc_edges=True)
        if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(cnt),bool))
        me.materials.append(s.mats[mat]);o=bpy.data.objects.new(n,me);s.sc.collection.objects.link(o);s.objs[n]=o;o['sh']=shadow;o['lo']=0;s._lo=getattr(s,'_lo',{});s._lo[n]=lo;return o
    def verts(s,n,v): me=s.objs[n].data;me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel());me.update()
    def uvs(s,n,uv): me=s.objs[n].data;me.uv_layers[0].data.foreach_set('uv',np.asarray(uv,np.float32)[s._lo[n]].ravel());me.update()
    def pose(s,n,t=(0,0,0),R=None,sc=1.):
        m=np.eye(4);m[:3,:3]=(np.eye(3) if R is None else R)*sc;m[:3,3]=t;s.objs[n].matrix_world=Matrix(m.tolist())
    def show(s,n,v): s.objs[n].hide_render=not v
    @staticmethod
    def look(eye,tgt,roll=0.):
        e=np.array(eye,float);f=np.array(tgt,float)-e;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f)
        c,q=math.cos(roll),math.sin(roll);r,u=c*r+q*u,-q*r+c*u;return np.stack([r,u,-f],-1),e
    def _go(s,cam,res,near,far):
        r=s.sc.render;r.resolution_x,r.resolution_y=res;s.sc.camera=cam;cam.data.clip_start=near;cam.data.clip_end=far;r.filepath=s.tmp
        bpy.ops.render.render(write_still=True)
        with OpenEXR.File(s.tmp,separate_channels=True) as f:
            ch={c:v for q in f.parts for c,v in q.channels.items()};D=[c for c in ch if 'Depth' in c];C=[c for c in ch if 'Depth' not in c]
            if s.__dict__.setdefault('dbg',1):print(list(ch));s.dbg=0
            z=ch[D[0]].pixels;rgb=np.stack([ch[next(c for c in C if c.split('.')[-1]==q)].pixels for q in 'RGBA'],-1)
        return rgb.astype(np.float32),z.astype(np.float32)
    def gbuffer(s,eye,tgt,fov,roll=0.,near=.1,far=1e4,R=None,only=None):
        """fov vertical en grados. devuelve dict"""
        if only is not None:
            sv={k:o.hide_render for k,o in s.objs.items()}
            for k,o in s.objs.items():o.hide_render=k not in only
        if R is None:R,e=s.look(eye,tgt,roll)
        else:e=np.array(eye,float)
        m=np.eye(4);m[:3,:3]=R;m[:3,3]=e;s.cam.matrix_world=Matrix(m.tolist());s.cam.data.angle=math.radians(fov);sh=s.sc.display.shading;s.sc.display.render_aa=s.aa
        sh.light='FLAT';sh.color_type='TEXTURE';A,Z=s._go(s.cam,s.res,near,far)
        sh.light='MATCAP';sh.studio_light=s.mc;sh.color_type='MATERIAL';N,_=s._go(s.cam,s.res,near,far)
        al=A[...,3:4];iv=1/np.maximum(al,1e-3);A[...,:3]*=iv;N=N[...,:3]*iv
        if only is not None:
            for k,o in s.objs.items():o.hide_render=sv[k]
        return dict(A=np.clip(A,0,1),N=N,Z=Z,R=R,e=e,fov=fov,res=s.res)
    def shadow(s,sund,c,r,res=2048,depth=None):
        """mapa de sombra ortográfico: sund = hacia el sol, c centro, r radio"""
        d=np.array(sund,float);d/=np.linalg.norm(d);D=depth or r*4;R,e=s.look(np.array(c)+d*D,c)
        m=np.eye(4);m[:3,:3]=R;m[:3,3]=e;s.sun.matrix_world=Matrix(m.tolist());s.sun.data.ortho_scale=2*r;s.sc.display.render_aa='OFF';sh=s.sc.display.shading;sh.light='FLAT';sh.color_type='TEXTURE'
        hid=[o for o in s.objs.values() if not o['sh'] and not o.hide_render]
        for o in hid:o.hide_render=True
        _,Z=s._go(s.sun,(res,res),.01*D,3*D)
        for o in hid:o.hide_render=False
        return dict(Z=np.minimum(Z,1e6),R=R,e=e,r=r)
def pack(g):
    import blosc2
    c=lambda a:blosc2.pack_array2(np.ascontiguousarray(a),cparams=dict(codec=blosc2.Codec.LZ4,clevel=4,nthreads=4))
    A=g['A'];q=np.empty(A.shape,np.uint8);q[...,:3]=np.sqrt(A[...,:3])*255+.5;q[...,3]=A[...,3]*255+.5
    o=dict(A=c(q),N=c((np.clip(g['N'],0,1.5)*40000).astype(np.uint16)),Z=c(np.minimum(g['Z'],1e6).astype(np.float32)))
    return dict(o,**{k:g[k] for k in g if k not in('A','N','Z','sm','over')},**({'over':[(pack(a),b) for a,b in g['over']]} if g.get('over') else {}),**({'smZ':c(g['sm']['Z'].astype(np.float32)),'sm':{k:g['sm'][k] for k in('R','e','r')}} if g.get('sm') else {}))
def unpack(o):
    import blosc2
    u=blosc2.unpack_array2;g=dict(o);q=u(o['A']).astype(np.float32)/255;q[...,:3]**=2;g['A']=q;g['N']=u(o['N']).astype(np.float32)/40000;g['Z']=u(o['Z'])
    if 'over' in o:g['over']=[(unpack(a),b) for a,b in o['over']]
    if 'smZ' in o:g['sm']=dict(o['sm'],Z=u(o.pop('smZ') if False else o['smZ']))
    return g
