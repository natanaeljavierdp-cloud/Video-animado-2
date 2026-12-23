import bpy, numpy as np, math, os, cv2
from mathutils import Matrix, Vector, Euler, Quaternion
S='/tmp/claude-0/s/730810499583/scratchpad/'
CODE=dict(matte=.05,semi=.2,gloss=.33,wet=.45,cloth=.6,leaf=.75,emit=.95)
pi=math.pi
def R(seed): return np.random.default_rng(seed)
class World:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.sc=sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
        sc.render.resolution_x,sc.render.resolution_y=1080,1920; sc.render.film_transparent=True
        s.lay={}
        vl0=sc.view_layers[0]; vl0.name='main'
        for n in('bg','main','fg'):
            c=bpy.data.collections.new(n); sc.collection.children.link(c); s.lay[n]=c
        for n in('bg','fg'): sc.view_layers.new(n)
        for vl in sc.view_layers:
            vl.use_pass_z=True; vl.use_pass_combined=True
            for lc in vl.layer_collection.children: lc.exclude=lc.name!=vl.name
        s.cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(s.cam); sc.camera=s.cam
        s.cam.data.clip_end=2000; s.cam.data.clip_start=.02
        s.mats={}; s.sun=None
        p=S+'gen/nmat.exr'
        if not os.path.exists(p):
            os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
            import OpenEXR
            y,x=np.mgrid[0:512,0:512].astype(np.float32); u=(x+.5)/512; v=1-(y+.5)/512
            OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'RGB':np.dstack([u,v,np.ones_like(u)]).astype(np.float32)}).write(p)
        s.sl=bpy.context.preferences.studio_lights.load(p,'MATCAP')
        sc.view_settings.view_transform='Standard'
        im=sc.render.image_settings
        try: im.media_type='MULTI_LAYER_IMAGE'
        except Exception as e: pass
        im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='NONE'
        sc.display.render_aa='5'
    def mat(s,tex,code='matte'):
        k=(tex,code)
        if k in s.mats: return s.mats[k]
        m=bpy.data.materials.new(f'{tex}_{code}'); m.use_nodes=True; nt=m.node_tree; n=nt.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(S+f'gen/{tex}.png',check_existing=True); nt.nodes.active=n; n.select=True
        c=CODE[code] if isinstance(code,str) else code; m.diffuse_color=(1,1,c,1); s.mats[k]=m; return m
    def me(s,name,V,F,UV=None,mat=None,smooth=True):
        """V nx3, F mx4 o mx3 (arrays), UV por vértice"""
        me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32); F=np.asarray(F,np.int32)
        me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); k=F.shape[1]
        me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F))
        me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
        if UV is not None:
            l=me.uv_layers.new(name='UV'); l.data.foreach_set('uv',np.asarray(UV,np.float32)[F.ravel()].ravel())
        me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.full(len(F),smooth)); 
        if mat: me.materials.append(mat)
        return me
    def ob(s,me,layer='main',loc=(0,0,0),rot=(0,0,0),sc=1,parent=None):
        o=bpy.data.objects.new(me.name,me); s.lay[layer].objects.link(o); o.location=loc; o.rotation_euler=rot
        o.scale=(sc,)*3 if np.isscalar(sc) else sc
        if parent: o.parent=parent
        return o
    def empty(s,loc=(0,0,0),rot=(0,0,0),sc=1,layer='main'):
        o=bpy.data.objects.new('e',None); s.lay[layer].objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=(sc,)*3; return o
    def look(s,loc,tgt,lens=35,roll=0,t=0,sway=1.):
        loc=Vector(loc); d=(Vector(tgt)-loc).length
        n=lambda f,p: math.sin(t*f+p)*.6+math.sin(t*f*2.3+p*1.7)*.4
        loc=loc+Vector((n(1.1,.3),n(.9,1.9),n(1.3,4.1)))*d*.006*sway; tgt=Vector(tgt)+Vector((n(.8,2.2),n(1.2,.7),n(1.0,3.3)))*d*.006*sway
        q=(tgt-loc).to_track_quat('-Z','Y'); s.cam.matrix_world=Matrix.LocRotScale(loc,q@Quaternion((0,0,1),roll+n(.7,5)*.006*sway),None); s.cam.data.lens=lens
    def P(s):
        d=s.cam.data; a=d.sensor_width/2/d.lens  # sensor_fit AUTO: lado mayor = alto
        return a*1080/1920,a
    def proj(s,p):
        v=s.cam.matrix_world.inverted()@Vector(p); ax,ay=s.P(); z=max(1e-3,-v.z); return (.5+v.x/z/ax*.5)*1080,(.5-v.y/z/ay*.5)*1920,-v.z
    def render(s,tag='/dev/shm/g'):
        import OpenEXR
        sc=s.sc; sh=sc.display.shading; out=[]; bpy.context.view_layer.update()
        for m in(0,1):
            if m==0: sh.light='FLAT'; sh.color_type='TEXTURE'
            else: sh.light='MATCAP'; sh.studio_light=s.sl.name; sh.color_type='MATERIAL'
            for vl in sc.view_layers: vl.use_pass_z=(m==0)
            sc.display.render_aa='5' if m==0 else 'FXAA'
            sh.show_cavity=False; sh.show_shadows=False; sh.show_specular_highlight=False
            fn=f'{tag}{m}.exr'; sc.render.filepath=fn; bpy.ops.render.render(write_still=True)
            ch={}
            for p in OpenEXR.File(fn,separate_channels=False).parts:
                for k,c in p.channels.items(): ch[(p.name() if callable(p.name) else p.name)+'|'+k]=c.pixels
            out.append(ch)
        r={}
        for n in('bg','main','fg'):
            g=lambda ch,suf:[v for k,v in ch.items() if n+'.' in k and suf in k][0]
            z=g(out[0],'Depth'); z=z[...,0] if z.ndim==3 else z
            r[n]=(g(out[0],'Combined'),g(out[1],'Combined'),z)
        return r
    def shadow(s,L,center,size,res=2048,hide=()):
        """mapa de profundidad desde el sol"""
        sc=s.sc; c=bpy.data.objects.get('suncam') or bpy.data.objects.new('suncam',bpy.data.cameras.new('suncam'))
        if c.name not in sc.collection.objects: sc.collection.objects.link(c)
        c.data.type='ORTHO'; c.data.ortho_scale=size; c.data.clip_end=size*6; L=Vector(L).normalized(); D=size*2
        c.matrix_world=Matrix.LocRotScale(Vector(center)+L*D,(-L).to_track_quat('-Z','Y'),None)
        for o in hide: o.hide_render=True
        sc.camera=c; sc.render.resolution_x=sc.render.resolution_y=res; r=s.render('/dev/shm/s'); sc.render.resolution_x,sc.render.resolution_y=1080,1920; sc.camera=s.cam
        for o in hide: o.hide_render=False
        z=np.minimum(np.minimum(r['bg'][2],r['main'][2]),r['fg'][2]); z=np.minimum(z,1e5)
        s.sunm=(z.astype(np.float32),np.array(c.matrix_world.inverted()),size); return s.sunm
# ---------- geometría ----------
def grid(nu,nv,wrap=False):
    i=np.arange(nv-1)[:,None]*nu+np.arange(nu-1)[None]; i=i.ravel(); return np.stack([i,i+1,i+nu+1,i+nu],1)
def lathe(prof,n=48,a0=0,a1=2*pi,mod=None,ru=1,rv=1):
    p=np.asarray(prof,np.float32); a=np.linspace(a0,a1,n+1); r=p[:,0][:,None]*np.ones(n+1)[None]
    if mod is not None: r=r*mod(a[None],np.linspace(0,1,len(p))[:,None])
    V=np.stack([r*np.cos(a),r*np.sin(a),p[:,1][:,None]*np.ones(n+1)],-1).reshape(-1,3)
    UV=np.stack(np.meshgrid(np.linspace(0,ru,n+1),np.linspace(0,rv,len(p))),-1).reshape(-1,2); return V,grid(n+1,len(p)),UV
def tube(P,r,n=10,ru=1,rv=1):
    P=np.asarray(P,float); r=np.broadcast_to(np.asarray(r,float),(len(P),)); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9
    u=np.cross(T,[.31,.17,.93]); b=np.linalg.norm(u,axis=1)<.05; u[b]=np.cross(T[b],[1,0,0]); u/=np.linalg.norm(u,axis=1)[:,None]; v=np.cross(T,u); a=np.linspace(0,2*pi,n+1)
    V=P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*v[:,None])
    UV=np.stack(np.meshgrid(np.linspace(0,ru,n+1),np.linspace(0,rv,len(P))),-1).reshape(-1,2); return V.reshape(-1,3),grid(n+1,len(P)),UV
def box(sx,sy,sz,uvs=1.,b=.03):
    """caja con biselado; b = fracción mínima"""
    h=np.array([sx,sy,sz])/2; bb=min(b,min(h)*.4); V=[];F=[];UV=[]
    for ax in range(3):
        for sg in(-1,1):
            a1,a2=(ax+1)%3,(ax+2)%3; g=[-h[a1],-h[a1]+bb,h[a1]-bb,h[a1]]; k=[-h[a2],-h[a2]+bb,h[a2]-bb,h[a2]]; b0=len(V)
            for j in k:
                for i in g:
                    p=np.zeros(3); p[a1]=i;p[a2]=j; e=(abs(i)>h[a1]-bb*.5)+(abs(j)>h[a2]-bb*.5); p[ax]=sg*(h[ax]-(bb*.45 if e else 0))
                    if e: p[a1]*=1-bb*.12/max(h[a1],1e-3); p[a2]*=1-bb*.12/max(h[a2],1e-3)
                    V.append(p); L=max(sx,sy,sz); la=int(np.argmax([sx,sy,sz])); oth=[q for q in(a1,a2) if q!=la]; U=p[la] if la!=ax else p[a1]; W=p[oth[0]] if la!=ax else p[a2]; UV.append((U*uvs+.37*ax,W*uvs+.21*sg))
            f=grid(4,4)+b0; F.append(f if sg>0 else f[:,::-1])
    return np.array(V),np.concatenate(F),np.array(UV)
def join(parts):
    V=[];F=[];U=[];n=0
    for v,f,u in parts: V.append(v);F.append(np.asarray(f)+n);U.append(u);n+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(U)
def rotm(e): return np.array(Euler(e).to_matrix())
def xf(p,loc=(0,0,0),rot=(0,0,0),sc=1): return (np.asarray(p[0])*sc)@rotm(rot).T+np.asarray(loc),p[1],p[2]
def noise2(x,y,seed=0,f=1.):
    r=R(seed); o=np.zeros(np.broadcast(x,y).shape)
    for i in range(7):
        a=r.random()*2*pi; k=f*(1.55**i); o=o+np.sin((x*np.cos(a)+y*np.sin(a))*k+r.random()*9)*(.62**i)
    return o/2.4
# hoja con curvatura (UV en atlas 4x2)
def leaf(L=1,W=.4,droop=.5,k=0,atlas=True,nv=7,nu=5,fold=.15):
    u=np.linspace(-1,1,nu); v=np.linspace(0,1,nv); U,Vv=np.meshgrid(u,v); a=droop*Vv; U=U*np.clip(np.sin(pi*np.clip(Vv*.94+.04,0,1)**.85)**.7,.06,1)
    x=U*W/2; y=L*np.where(droop!=0,np.sin(a)/max(droop,1e-3),Vv); z=-L*(1-np.cos(a))/max(droop,1e-3)+np.abs(U)*W*fold
    uv=np.stack([(U*.48+.5),Vv*.98+.01],-1)
    if atlas: uv=np.stack([(uv[...,0]+k%4)/4,(uv[...,1]+(k//4)%2)/2],-1)
    return np.stack([x,y,z],-1).reshape(-1,3),grid(nu,nv),uv.reshape(-1,2)
def cluster(n,rad,L,W,seed,flat=.6,droop=(.4,1.4)):
    r=R(seed); P=[]
    for i in range(n):
        d=r.normal(size=3); d/=np.linalg.norm(d); d[2]*=flat; p=d*rad*r.random()**.4; az=math.atan2(d[1],d[0])-pi/2+r.normal()*.5
        P.append(xf(leaf(L*r.uniform(.7,1.2),W*r.uniform(.8,1.15),r.uniform(*droop),r.integers(8),nv=5,nu=3),p,(r.uniform(-.7,.35),r.normal()*.3,az)))
    return join(P)
def frond(L=2,n=26,W=.05,lw=.5,droop=1.1,seed=0):
    """hoja de palma/helecho con todos sus foliolos"""
    r=R(seed); t=np.linspace(0,1,14); a=droop*t; C=np.stack([0*t,L*np.sin(a)/droop,-L*(1-np.cos(a))/droop],1); P=[tube(C,.018*L*(1-t*.8)*.6,5)]
    for i in range(n):
        q=.12+.86*i/(n-1); j=q*13; c=np.array([np.interp(q,t,C[:,m]) for m in range(3)]); an=a[int(j)]; ll=lw*L*math.sin(pi*(q*.82+.12))**.7
        for sg in(-1,1): P.append(xf(leaf(ll,W*L,r.uniform(.5,.9),0,False,4,3,.25),c,(-an*.8-r.uniform(.0,.2),0,sg*(-pi/2+.55+q*.35))))
    return join(P)
def bananaleaf(L=2.2,W=.62,droop=.9):
    u=np.linspace(-1,1,13); v=np.linspace(0,1,24); U,V=np.meshgrid(u,v); a=droop*V; w=W/2*np.clip(np.sin(pi*np.clip(V*.93+.05,0,1))**.45,.04,1)
    n=np.sin(V*70+U*4)*.012*np.abs(U); z=-L*(1-np.cos(a))/droop+np.abs(U)*w*.35-(U*U)*w*.25+n
    return np.stack([U*w,L*np.sin(a)/droop,z],-1).reshape(-1,3),grid(13,24),np.stack([U*.49+.5,V],-1).reshape(-1,2)
# mazorca: eje Z, punta abajo opcional
def podprof(n=70,L=2.,Rr=.42):
    u=np.linspace(0,1,n); r=Rr*np.clip(np.sin(pi*np.clip(u,0,1)**.86),0,1)**.62; r*=1-.16*np.exp(-((u-.12)/.05)**2); r[0]=.03; r[-1]=.004; return np.stack([r,(u-.5)*L],1)
def podmod(a,v): return 1+.055*np.cos(a*10)+.012*np.sin(a*23+v*40)+.012*np.sin(v*75+a*7)*np.sin(a*31)
def pod(L=2.,Rr=.42,n=120,m=70):
    V,F,UV=lathe(podprof(m,L,Rr),n,mod=podmod); z=V[:,2]/L; V[:,0]+=.10*Rr*np.clip(z,0,1)**2*4; return V,F,UV
def podhalf(L,Rr,top,th=.13):
    a0=0 if top else pi; pr=podprof(70,L,Rr); o=lathe(pr,60,a0,a0+pi,podmod); o=(o[0],o[1],np.stack([o[2][:,0]*.5,o[2][:,1]],1))
    pi_=pr.copy(); pi_[:,0]=np.clip(pr[:,0]-th*Rr*2.1,0.002,9); pi_[:,1]*=.94; i=lathe(pi_,60,a0,a0+pi); rim=[]
    for a in(0,60):
        A=o[0].reshape(70,61,3)[:,a]; B=i[0].reshape(70,61,3)[:,a]; C=[A+(B-A)*k for k in(0,.33,.66,1)]; rim.append((np.stack(C,1).reshape(-1,3),grid(4,70),np.stack(np.meshgrid(np.linspace(0,.3,4),np.linspace(0,2,70)),-1).reshape(-1,2)))
    return o,(i[0],i[1][:,::-1],i[2]),join(rim)
def bean(n=14,m=9,s=(.19,.115,.075),seed=0):
    a=np.linspace(0,pi,m); V,F,UV=lathe(np.stack([np.sin(a),-np.cos(a)],1),n); x=V[:,2]; k=1-.16*x
    r=R(seed); w=1+.05*np.sin(V[:,0]*6+r.random()*6)+.04*np.sin(V[:,1]*9+x*5)
    return np.stack([x*s[0],V[:,0]*k*w*s[1],V[:,1]*k*w*s[2]],1),F,UV*np.array([.5,.5])+r.random(2)
def beanpile(n,rx,ry,h,s=.1,seed=0,lo=True):
    r=R(seed); B=[bean(8 if lo else 14,5 if lo else 9,seed=i) for i in range(6)]; P=[]
    for i in range(n):
        a=r.random()*2*pi; q=r.random()**.5; x,y=q*math.cos(a),q*math.sin(a); z=h*max(0,(1-q*q))**.8*(1 if r.random()<.8 else r.random()); P.append(xf(B[i%6],(x*rx,y*ry,z+r.random()*s*.12),(r.normal()*.5,r.normal()*.5,r.random()*6.3),s/.19*r.uniform(.85,1.15)))
    return join(P)
def beanbed(n,sx,sy,s=.05,seed=0,lift=.4):
    r=R(seed); B=[bean(6,5,seed=i) for i in range(6)]; return join([xf(B[i%6],((r.random()-.5)*sx,(r.random()-.5)*sy,r.random()*s*lift),(r.normal()*.3,r.normal()*.3,r.random()*6.3),s/.19*r.uniform(.85,1.15)) for i in range(n)])
def ground(sx,sy,n,amp,f,seed,uv=.3,fn=None):
    x=np.linspace(-sx/2,sx/2,n); y=np.linspace(-sy/2,sy/2,n); X,Y=np.meshgrid(x,y); Z=noise2(X,Y,seed,f)*amp
    if fn: Z=fn(X,Y,Z)
    return np.stack([X,Y,Z],-1).reshape(-1,3),grid(n,n),np.stack([X*uv,Y*uv],-1).reshape(-1,2)
class Flag:
    """tela 3D ondeando, asta a la izquierda vista desde -Y"""
    def __init__(s,W,code,loc,w=3.,layer='main',pole=True,ph=0,h=None,rot=0,below=3.):
        s.w=w; s.h=w/1.5; s.nu,s.nv=84,48; s.ph=ph; u=np.linspace(0,1,s.nu); v=np.linspace(0,1,s.nv); s.U,s.V=np.meshgrid(u,v)
        uv=np.stack([s.U*.998+.001,s.V*.998+.001],-1).reshape(-1,2); V=np.stack([s.U*s.w,0*s.U,(s.V-1)*s.h],-1).reshape(-1,3)
        s.root=W.empty(loc,(0,0,rot),layer=layer); s.me=W.me('flag_'+code,V,grid(s.nu,s.nv),uv,W.mat('flag_'+code,'cloth')); s.o=W.ob(s.me,layer,parent=s.root); s.loc=loc
        if pole:
            H=s.h+below; r=.022*w; W.ob(W.me('pole',*lathe([(r*1.2,-H),(r,-H*.5),(r*.9,.12*w)],14,rv=6),W.mat('pole','semi')),layer,(-.03*w,0,.02),parent=s.root)
            a=np.linspace(0,pi,14); W.ob(W.me('ball',*lathe(np.stack([np.sin(a)*r*2.1,-np.cos(a)*r*2.1],1),18),W.mat('brass','wet')),layer,(-.03*w,0,.15*w),parent=s.root)
            for z in(-.03,-.5,-.97): W.ob(W.me('ring',*lathe([(r*1.5,-.02*w),(r*1.7,0),(r*1.5,.02*w)],14),W.mat('brass','wet')),layer,(-.03*w,0,z*s.h),parent=s.root)
    def upd(s,t,p=1.,wind=1.):
        U,V,w=s.U,s.V,s.w; k=2*pi*(1.35+.0*U); e=1-(1-min(max(p,0),1))**2; t=t*1.0+s.ph
        amp=w*(.075*U**.8*wind+(1-e)*.09*U); y=amp*(np.sin(k*U-t*5.2+V*.7)+.45*np.sin(k*2.1*U-t*8.1+V*1.9)+.18*np.sin(k*4.3*U-t*12+V*4))
        y+=(1-e)*w*.05*np.sin(U*40+V*3); x=U*w*(.10+.87*e)*(1-.02*np.sin(k*U-t*5.2)); z=(V-1)*s.h-U*U*w*.05*(1.+.4*np.sin(t*1.7))-(1-e)*U*w*.18+.014*w*U*np.sin(k*1.3*U-t*4.4+1)
        s.me.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); s.me.update()
def ease(x): x=min(max(x,0),1); return x*x*(3-2*x)
def ss(a,b,x): return ease((x-a)/(b-a))
def lerp(a,b,t): return tuple(np.asarray(a,float)*(1-t)+np.asarray(b,float)*t)
def path(keys,t):
    """catmull-rom por claves [(t,vec)]"""
    T=[k[0] for k in keys]; P=[np.asarray(k[1],float) for k in keys]
    if t<=T[0]: return tuple(P[0])
    if t>=T[-1]: return tuple(P[-1])
    i=max(j for j in range(len(T)) if T[j]<=t); u=(t-T[i])/(T[i+1]-T[i]); d=T[i+1]-T[i]
    m=lambda j:(0*P[0] if j in(0,) else (P[min(j+1,len(P)-1)]-P[j-1])/(T[min(j+1,len(T)-1)]-T[j-1]))
    m0,m1=m(i),m(i+1); 
    if i==0: m0=(P[1]-P[0])/d*.8
    return tuple((2*u**3-3*u*u+1)*P[i]+(u**3-2*u*u+u)*d*m0+(-2*u**3+3*u*u)*P[i+1]+(u**3-u*u)*d*m1)
