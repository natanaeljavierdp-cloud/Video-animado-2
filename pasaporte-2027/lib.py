import bpy,bmesh,math,json,os,random,numpy as np
from mathutils import Vector,Quaternion,Euler,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.environ['DATA']; ART=os.environ['ART']
NAVY=(.0033,.0137,.0423); RED=(.672,.0212,.0212); WHITE=(1,1,1); ICE=(.45,.58,.75)
FPS=30
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
S=lambda:bpy.context.scene
def link(o): S().collection.objects.link(o); return o
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
# ---------- materiales
def mat(name,base=(.5,.5,.5),rough=.5,metal=0,em=None,es=0,coat=0,trans=0,ior=1.45,alpha=1,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; i=b.inputs
    i['Base Color'].default_value=(*base,1); i['Roughness'].default_value=rough; i['Metallic'].default_value=metal
    i['Coat Weight'].default_value=coat; i['Coat Roughness'].default_value=.08; i['Transmission Weight'].default_value=trans; i['IOR'].default_value=ior; i['Alpha'].default_value=alpha; i['Specular IOR Level'].default_value=spec
    if em: i['Emission Color'].default_value=(*em,1); i['Emission Strength'].default_value=es
    return m
def N(m,t,**k):
    n=m.node_tree.nodes.new(t)
    for a,v in k.items(): setattr(n,a,v)
    return n
def L(m,a,b): m.node_tree.links.new(a,b)
def texmat(name,tex,scale=1,rough_mul=1,tint=None,coat=0,bump=1,obj=True,base_mul=1):
    m=mat(name,coat=coat); b=m.node_tree.nodes['Principled BSDF']
    c=N(m,'ShaderNodeTexCoord'); mp=N(m,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; L(m,c.outputs['Object' if obj else 'UV'],mp.inputs[0])
    def T(s,nc): 
        t=N(m,'ShaderNodeTexImage',image=img(f'{DATA}/{tex}_{s}.jpg',nc)); 
        if obj: t.projection='BOX'; t.projection_blend=.2
        L(m,mp.outputs[0],t.inputs[0]); return t
    d=T('diff',False); h=N(m,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); h.inputs[0].default_value=1; h.inputs[7].default_value=(*(tint or (1,1,1)),1)
    L(m,d.outputs[0],h.inputs[6]); L(m,h.outputs[2],b.inputs['Base Color'])
    r=T('rough',True); q=N(m,'ShaderNodeMath',operation='MULTIPLY'); q.inputs[1].default_value=rough_mul; L(m,r.outputs[0],q.inputs[0]); L(m,q.outputs[0],b.inputs['Roughness'])
    n=T('nor',True); k=N(m,'ShaderNodeNormalMap'); k.inputs[0].default_value=bump; L(m,n.outputs[0],k.inputs[1]); L(m,k.outputs[0],b.inputs['Normal'])
    return m
def emat(name,col,s,img_=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); o=N(m,'ShaderNodeOutputMaterial'); e=N(m,'ShaderNodeEmission'); e.name='E'
    e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=s; L(m,e.outputs[0],o.inputs[0])
    if name in('aro','tapa','k','es','ruta','pin','polvo','lz','cdx','cd'): m.cycles.emission_sampling='NONE'
    if img_: 
        x=N(m,'ShaderNodeTexImage',image=img(img_)); L(m,x.outputs[0],e.inputs[0])
        if x.image.depth==32:
            tr=N(m,'ShaderNodeBsdfTransparent'); mx=N(m,'ShaderNodeMixShader'); L(m,x.outputs[1],mx.inputs[0]); L(m,tr.outputs[0],mx.inputs[1]); L(m,e.outputs[0],mx.inputs[2]); L(m,mx.outputs[0],o.inputs[0])
    return m
# ---------- mallas
def mesh(name,v,f,m=None,smooth=False,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],[tuple(x) for x in f]); me.update()
    o=link(bpy.data.objects.new(name,me))
    if m: me.materials.append(m)
    if smooth: me.shade_smooth()
    if uv is not None:
        l=me.uv_layers.new(name='UV'); idx=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    return o
def box(name,s,loc=(0,0,0),m=None,bev=0,seg=3,rot=(0,0,0)):
    x,y,z=[a/2 for a in s]; v=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    o=mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m); o.location=loc; o.rotation_euler=rot
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; o.data.shade_smooth(); w=o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def plane(name,w,h,m,loc=(0,0,0),rot=(0,0,0)):
    o=mesh(name,[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)],m,uv=[(0,0),(1,0),(1,1),(0,1)]); o.location=loc; o.rotation_euler=rot; return o
def lathe(name,prof,m,n=48,axis='Z',cap=True):
    v=[];f=[]
    for r,z in prof:
        for i in range(n):
            a=2*math.pi*i/n; p=(r*math.cos(a),r*math.sin(a),z); v.append(p if axis=='Z' else (p[0],p[2],p[1]))
    for j in range(len(prof)-1):
        for i in range(n): q=(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i); f.append(q if axis=='Z' else q[::-1])
    if cap: f.append(tuple(range(n))[::-1] if axis=='Z' else tuple(range(n))); k=(len(prof)-1)*n; f.append(tuple(range(k,k+n)) if axis=='Z' else tuple(range(k,k+n))[::-1])
    o=mesh(name,v,f,m,True); e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=math.radians(40); return o
def cyl(name,r,h,loc,m,n=32): o=lathe(name,[(r,0),(r,h)],m,n); o.location=loc; return o
def empty(name,loc=(0,0,0),parent=None): o=link(bpy.data.objects.new(name,None)); o.location=loc; o.parent=parent; return o
def par(c,p): c.parent=p; return c
# ---------- pasaporte (ancho .88, alto 1.25, frente hacia +Z)
PW,PH=.88,1.25
def rr(w,h,r,rs,n=8):
    P=[]
    for cx,cy,a0,q in((w/2,h/2,0,r),(-w/2,h/2,90,rs),(-w/2,-h/2,180,rs),(w/2,-h/2,270,r)):
        sx=1 if cx>0 else -1; sy=1 if cy>0 else -1
        for i in range(n+1): a=math.radians(a0+90*i/n); P.append((cx-sx*q+q*math.cos(a),cy-sy*q+q*math.sin(a)))
    return P
def slab(name,P,z0,z1,m,bev=.003,uvwh=None):
    n=len(P); v=[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P]
    f=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=mesh(name,v,f,m,True,uv=[(x/PW+.5,y/PH+.5) for x,y,_ in v])
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'; o.modifiers.new('w','WEIGHTED_NORMAL'); return o
_cov={}
def covermat(c):
    if c in _cov: return _cov[c]
    m=mat('cov_'+c,rough=.5); b=m.node_tree.nodes['Principled BSDF']
    uv=N(m,'ShaderNodeTexCoord'); t=N(m,'ShaderNodeTexImage',image=img(f'{ART}/cover_{c}.png')); k=N(m,'ShaderNodeTexImage',image=img(f'{ART}/cover_{c}_m.png',True))
    for x in(t,k): L(m,uv.outputs['UV'],x.inputs[0])
    L(m,t.outputs[0],b.inputs['Base Color']); mm=N(m,'ShaderNodeMath',operation='MULTIPLY'); mm.inputs[1].default_value=.75; L(m,k.outputs[0],mm.inputs[0]); L(m,mm.outputs[0],b.inputs['Metallic'])
    ge=N(m,'ShaderNodeMath',operation='MULTIPLY'); ge.inputs[1].default_value=.42; L(m,k.outputs[0],ge.inputs[0]); L(m,ge.outputs[0],b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value=(.80,.52,.20,1)
    r=N(m,'ShaderNodeMapRange'); r.inputs['To Min'].default_value=.50; r.inputs['To Max'].default_value=.27; L(m,k.outputs[0],r.inputs[0]); L(m,r.outputs[0],b.inputs['Roughness'])
    mp=N(m,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(2.2,3.1,1); L(m,uv.outputs['UV'],mp.inputs[0])
    nt=N(m,'ShaderNodeTexImage',image=img(f'{DATA}/brown_leather_nor.jpg',True)); L(m,mp.outputs[0],nt.inputs[0])
    nm=N(m,'ShaderNodeNormalMap'); nm.inputs[0].default_value=.38; L(m,nt.outputs[0],nm.inputs[1])
    bp=N(m,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.004; bp.invert=True; L(m,k.outputs[0],bp.inputs['Height']); L(m,nm.outputs[0],bp.inputs['Normal']); L(m,bp.outputs[0],b.inputs['Normal'])
    _cov[c]=m; return m
def passport(c,loc=(0,0,0),scale=1,stand=False):
    """root vacío; stand=True => de pie mirando a -Y, apoyado en z=0"""
    root=empty('P_'+c,loc); body=empty('PB_'+c,parent=root)
    if stand: body.rotation_euler=(math.pi/2,0,0); body.location=(0,0,PH/2)
    cm=covermat(c); pg=bpy.data.materials.get('paginas')
    if not pg:
        pg=mat('paginas',(.78,.74,.66),.8); w=N(pg,'ShaderNodeTexWave',wave_type='BANDS',bands_direction='Z'); w.inputs['Scale'].default_value=95; co=N(pg,'ShaderNodeTexCoord'); L(pg,co.outputs['Object'],w.inputs[0])
        bu=N(pg,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.5; bu.inputs['Distance'].default_value=.002; L(pg,w.outputs[1],bu.inputs['Height']); L(pg,bu.outputs[0],pg.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    back=bpy.data.materials.get('back_'+c)
    if not back:
        r=[(v/255)**2.2 for v in dict(do=(12,32,74),bo=(70,14,24),mx=(8,52,40),ar=(14,36,78),br=(10,34,62),cl=(122,18,28),xx=(16,18,24))[c]]
        back=mat('back_'+c,r,.46)
    T=.056; O=rr(PW,PH,.055,.008); I=rr(PW-.03,PH-.03,.045,.004)
    a=slab('front',O,T/2-.007,T/2,cm); bk=slab('back',O,-T/2,-T/2+.007,back); p=slab('pages',I,-T/2+.006,T/2-.006,pg,.001)
    sp=lathe('spine',[(T/2,-PH/2),(T/2,PH/2)],back,24); sp.rotation_euler=(-math.pi/2,0,0); sp.location=(-PW/2+.004,0,0); sp.scale=(.45,1,1)
    for o in(a,bk,p,sp): par(o,body)
    root.scale=(scale,)*3; root['body']=body.name; return root
def decal(p,im,w,h,loc=(0,0),rot=0,strength=.35):
    m=mat('decal',rough=.55); b=m.node_tree.nodes['Principled BSDF']; t=N(m,'ShaderNodeTexImage',image=img(im)); L(m,t.outputs[0],b.inputs['Base Color']); L(m,t.outputs[1],b.inputs['Alpha']); L(m,t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=strength
    o=plane('decal',w,h,m,(loc[0],loc[1],.0295),(0,0,rot)); return par(o,bpy.data.objects[p['body']])
# ---------- bandera ondeando (geometry nodes)
def _wave():
    g=bpy.data.node_groups.get('Onda')
    if g: return g
    g=bpy.data.node_groups.new('Onda','GeometryNodeTree'); IF=g.interface
    IF.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); 
    for n,d in(('Amp',.08),('Fase',0),('W',1),('Vel',1)): IF.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat').default_value=d
    IF.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nn=g.nodes; lk=g.links.new; gi=nn.new('NodeGroupInput'); go=nn.new('NodeGroupOutput'); po=nn.new('GeometryNodeInputPosition'); sx=nn.new('ShaderNodeSeparateXYZ'); lk(po.outputs[0],sx.inputs[0]); tm=nn.new('GeometryNodeInputSceneTime')
    def M(op,a,b=None,c=None):
        n=nn.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: lk(v,n.inputs[i])
        return n.outputs[0]
    u=M('DIVIDE',sx.outputs[0],gi.outputs['W']); z=M('DIVIDE',sx.outputs[2],gi.outputs['W']); t=M('ADD',M('MULTIPLY',tm.outputs['Seconds'],gi.outputs['Vel']),gi.outputs['Fase'])
    def wv(ku,kz,w,a): return M('MULTIPLY',M('SINE',M('SUBTRACT',M('ADD',M('MULTIPLY',u,ku),M('MULTIPLY',z,kz)),M('MULTIPLY',t,w))),a)
    s=M('ADD',M('ADD',wv(7.5,1.6,5.2,1),wv(12.5,-3.1,7.9,.38)),M('ADD',wv(3.1,4.5,2.9,.5),wv(21,6,11.5,.10)))
    env=M('POWER',M('MAXIMUM',u,0),.75); y=M('MULTIPLY',M('MULTIPLY',s,env),M('MULTIPLY',gi.outputs['Amp'],gi.outputs['W']))
    dz=M('MULTIPLY',M('MULTIPLY',M('POWER',M('MAXIMUM',u,0),1.6),gi.outputs['W']),-.07); dx=M('MULTIPLY',M('MULTIPLY',wv(7.5,1.6,5.2,1),env),M('MULTIPLY',gi.outputs['W'],.018))
    c=nn.new('ShaderNodeCombineXYZ'); lk(dx,c.inputs[0]); lk(y,c.inputs[1]); lk(dz,c.inputs[2]); sp=nn.new('GeometryNodeSetPosition'); lk(gi.outputs[0],sp.inputs[0]); lk(c.outputs[0],sp.inputs['Offset']); lk(sp.outputs[0],go.inputs[0]); return g
def flag(c,w=1.5,pole=None,loc=(0,0,0),amp=.065,vel=1,phase=0,rotz=0,em=.0):
    i=img(f'{HERE}/flags/{c}.png'); h=w*i.size[1]/i.size[0]; nx,ny=110,70
    root=empty('F_'+c,loc); root.rotation_euler=(0,0,rotz)
    v=[(w*a/nx,0,-h*b/ny) for b in range(ny+1) for a in range(nx+1)]; f=[(b*(nx+1)+a,(b+1)*(nx+1)+a,(b+1)*(nx+1)+a+1,b*(nx+1)+a+1) for b in range(ny) for a in range(nx)]
    m=mat('tela_'+c,rough=.72); b=m.node_tree.nodes['Principled BSDF']; t=N(m,'ShaderNodeTexImage',image=img(f'{HERE}/flags/{c}.png')); L(m,t.outputs[0],b.inputs['Base Color']); b.inputs['Sheen Weight'].default_value=.25
    if em: L(m,t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=em
    tl=N(m,'ShaderNodeBsdfTranslucent'); L(m,t.outputs[0],tl.inputs[0]); mx=N(m,'ShaderNodeMixShader'); mx.inputs[0].default_value=.22; L(m,b.outputs[0],mx.inputs[1]); L(m,tl.outputs[0],mx.inputs[2]); L(m,mx.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    o=mesh('tela',v,f,m,True,uv=[(a/nx,1-b/ny) for b in range(ny+1) for a in range(nx+1)]); par(o,root)
    g=o.modifiers.new('o','NODES'); g.node_group=_wave(); ids={s.name:s.identifier for s in g.node_group.interface.items_tree if s.in_out=='INPUT'}
    g[ids['Amp']]=float(amp); g[ids['Fase']]=float(phase); g[ids['W']]=float(w); g[ids['Vel']]=float(vel); o.cycles.use_deform_motion=False
    top=(pole if pole else h*1.5); o.location=(0,0,top-.02*w)
    if pole is not None:
        r=w*.014; s=bpy.data.materials.get('acero') or mat('acero',(.75,.77,.8),.22,1); par(cyl('asta',r,top+w*.02,(-r,0,0),s),root)
        bpy_g=bpy.data.materials.get('oro') or mat('oro',(.83,.6,.26),.22,1); par(ball('bola',r*2.4,(-r,0,top+w*.035),bpy_g),root)
    root['h']=h; return root
def ball(name,r,loc,m,n=24):
    k=12; o=lathe(name,[(max(1e-4,r*math.sin(math.pi*i/k)),-r*math.cos(math.pi*i/k)) for i in range(k+1)],m,n); o.location=loc; return o
# ---------- avión (longitud ~3.9, morro hacia +Y)
def airplane(loc=(0,0,0),scale=1,gear=False):
    root=empty('avion',loc); W=bpy.data.materials.get('av_blanco')
    if not W:
        W=mat('av_blanco',(.82,.85,.9),.22,coat=.6); mat('av_azul',(.006,.022,.07),.25,coat=.6); mat('av_rojo',RED,.25,coat=.6); mat('av_gris',(.35,.38,.42),.35,.7); mat('av_vid',(.01,.014,.02),.08); emat('av_luz',(1,.8,.5),6); emat('av_r',(1,.05,.03),40); emat('av_v',(.05,1,.2),40); emat('av_w',(1,1,1),60)
    G=bpy.data.materials.get
    pr=[(0,1.95),(.055,1.92),(.11,1.84),(.155,1.7),(.185,1.5),(.195,1.25),(.195,-.7),(.185,-1.0),(.15,-1.35),(.1,-1.7),(.05,-1.95),(.012,-2.05)]
    fus=lathe('fus',[(max(r,.001),z) for r,z in pr],G('av_blanco'),40,'Y'); 
    me=fus.data
    for k,v in enumerate(me.vertices):
        if v.co.y<-.7: v.co.z+=(-.7-v.co.y)*.1
        if v.co.y>1.5: v.co.z-=(v.co.y-1.5)*.09
    par(fus,root)
    def wing(pts,th,m,mirror=True,vert=False):
        # pts: [(x,ybordeataque,cuerda,z)]
        for s in((1,-1) if mirror else (1,)):
            n=14; V=[];Fc=[]
            for (x,y,c,z) in pts:
                for i in range(n):
                    a=2*math.pi*i/n; u=.5+.5*math.cos(a); t=th*c*math.sin(a)*(1.15-.75*abs(1-u) if u<.99 else .2)*(.55+.45*(u**.5)); q=(s*x,y-c*(1-u),z+t) if not vert else (t,y-c*(1-u),z); V.append(q)
            for j in range(len(pts)-1):
                for i in range(n): q=(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i); Fc.append(q if s>0 else q[::-1])
            k=(len(pts)-1)*n; Fc.append(tuple(range(k,k+n)))
            par(mesh('ala',V,Fc,m,True),root)
    wing([(.1,.62,.95,-.08),(.6,.3,.62,-.04),(1.75,-.42,.26,.07),(1.84,-.52,.16,.2),(1.86,-.6,.1,.3)],.065,G('av_blanco'))
    wing([(.03,-1.45,.48,.13),(.68,-1.88,.2,.18)],.05,G('av_blanco'))
    wing([(0,-1.12,.78,.12),(0,-1.5,.5,.46),(0,-1.86,.27,.86)],.06,G('av_azul'),False,True)
    wing([(0,-1.66,.386,.66),(0,-1.76,.33,.76)],.068,G('av_rojo'),False,True)
    for s in(1,-1):
        e=lathe('mot',[(.085,.22),(.105,.2),(.112,.05),(.1,-.18),(.06,-.34),(.02,-.4)],G('av_blanco'),28,'Y'); e.location=(s*.62,.38,-.2); par(e,root)
        e=lathe('toma',[(.088,.222),(.08,.17)],G('av_gris'),28,'Y'); e.location=(s*.62,.38,-.2); par(e,root)
        e=cyl('fan',.082,.01,(s*.62,.56,-.2),G('av_vid'),28); e.rotation_euler=(math.pi/2,0,0); par(e,root)
        par(box('pil',(.025,.4,.13),(s*.62,.3,-.1),G('av_blanco'),.01),root)
        for i in range(34):
            if 15<i<18: continue
            par(box('v',(.004,.028,.04),(s*.1945,1.3-i*.066,.045),G('av_luz')),root)
        par(box('linea',(.004,2.25,.018),(s*.194,.2,-.03),G('av_rojo')),root)
        par(ball('nav',.018,(s*1.86,-.6,.3),G('av_v' if s>0 else 'av_r'),10),root)
        par(ball('fl',.022,(s*.24,.58,-.08),G('av_w'),10),root)
    for x,a in((0,0),(.07,-.5),(-.07,.5)): par(box('cab',(.062,.05,.035),(x*1.1,1.72-abs(x)*.5,.095-abs(x)*.25),G('av_vid'),.008,2,(.75,0,a)),root)
    if gear:
        for x,y in((.18,-.05),(-.18,-.05),(0,1.35)): 
            par(cyl('pata',.012,.2,(x,y,-.36),G('av_gris'),10),root); w=cyl('rueda',.05,.05,(x-.025,y,-.37),G('av_vid'),20); w.rotation_euler=(0,math.pi/2,0); par(w,root)
    root.scale=(scale,)*3; return root
# ---------- luces
def area(loc,tgt,size,power,col=(1,1,1),sy=None,spread=180):
    l=bpy.data.lights.new('A','AREA'); l.energy=power; l.color=col; l.size=size; l.spread=math.radians(spread)
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=link(bpy.data.objects.new('A',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def spot(loc,tgt,ang,power,col=(1,1,1),blend=.4,r=.1):
    l=bpy.data.lights.new('S','SPOT'); l.energy=power; l.color=col; l.spot_size=math.radians(ang); l.spot_blend=blend; l.shadow_soft_size=r
    o=link(bpy.data.objects.new('S',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def sun(d,power,col=(1,1,1),ang=1):
    l=bpy.data.lights.new('Sun','SUN'); l.energy=power; l.color=col; l.angle=math.radians(ang); o=link(bpy.data.objects.new('Sun',l)); o.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler(); return o
def world(hdr=None,s=.3,rot=0,col=(.01,.018,.035),cam=None):
    w=bpy.data.worlds.new('W'); S().world=w; w.use_nodes=True; t=w.node_tree; b=t.nodes['Background']; b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=s if hdr else 1
    if hdr:
        e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=img(f'{DATA}/{hdr}.hdr'); m=t.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value=(0,0,rot); c=t.nodes.new('ShaderNodeTexCoord'); t.links.new(c.outputs['Generated'],m.inputs[0]); t.links.new(m.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],b.inputs[0])
        if cam is not None:   # lo que ve la cámara directamente
            b2=t.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value=(*cam,1); lp=t.nodes.new('ShaderNodeLightPath'); mx=t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs[0],mx.inputs[0]); t.links.new(b.outputs[0],mx.inputs[1]); t.links.new(b2.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],t.nodes['World Output'].inputs[0])
    return w
def skycam(stops,s=1):
    """cielo degradado visto por la cámara; stops=[(altura,color)]"""
    t=S().world.node_tree; out=t.nodes['World Output']; prev=out.inputs[0].links[0].from_socket; g=t.nodes.new('ShaderNodeTexCoord'); x=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Generated'],x.inputs[0]); r=t.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(h,c) in zip(e,stops): q.position=h; q.color=(*c,1)
    m=t.nodes.new('ShaderNodeMapRange'); m.inputs[1].default_value=-.1; m.inputs[2].default_value=.6; t.links.new(x.outputs[2],m.inputs[0]); t.links.new(m.outputs[0],r.inputs[0]); b=t.nodes.new('ShaderNodeBackground'); b.inputs[1].default_value=s; t.links.new(r.outputs[0],b.inputs[0]); lp=t.nodes.new('ShaderNodeLightPath'); mx=t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs[0],mx.inputs[0]); t.links.new(prev,mx.inputs[1]); t.links.new(b.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],out.inputs[0])
# ---------- cámara y animación
def camera(lens=50,f=None):
    c=bpy.data.cameras.new('C'); o=link(bpy.data.objects.new('C',c)); S().camera=o; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.lens=lens; c.clip_end=5000; c.clip_start=.01; o.rotation_mode='QUATERNION'
    if f: c.dof.use_dof=True; c.dof.aperture_fstop=f
    return o
def look(o,loc,tgt,roll=0,focus=None):
    o.location=loc; d=Vector(tgt)-Vector(loc); q=d.to_track_quat('-Z','Y')
    if roll: q=q@Quaternion((0,0,1),math.radians(roll))
    if o.rotation_quaternion.dot(q)<0: q.negate()
    o.rotation_quaternion=q; o.data.dof.focus_distance=focus or d.length
def cl(x,a=0,b=1): return max(a,min(b,x))
def ss(t,a,b):
    x=cl((t-a)/(b-a)); return x*x*x*(x*(6*x-15)+10)
def eo(t,a,b,p=3): return 1-(1-cl((t-a)/(b-a)))**p
def ei(t,a,b,p=2): return cl((t-a)/(b-a))**p
def back(t,a,b,s=1.5): x=cl((t-a)/(b-a))-1; return 1+(s+1)*x**3+s*x*x
def lerp(a,b,x): return a+(b-a)*x if isinstance(a,(int,float)) else tuple(p+(q-p)*x for p,q in zip(a,b))
def path(t,K):
    """K=[(t,v)], interpolación cúbica monótona con suavizado"""
    if t<=K[0][0]: return K[0][1]
    if t>=K[-1][0]: return K[-1][1]
    i=max(j for j in range(len(K)) if K[j][0]<=t); (t0,a),(t1,b)=K[i],K[i+1]
    sc=isinstance(a,(int,float)); A=lambda q:np.array([q] if sc else q,float)
    def tan(j):
        if j==0 or j==len(K)-1: return A(K[0][1])*0
        d0=(A(K[j][1])-A(K[j-1][1]))/(K[j][0]-K[j-1][0]); d1=(A(K[j+1][1])-A(K[j][1]))/(K[j+1][0]-K[j][0])
        p=d0*d1; return np.where(p>0,2*p/np.where(np.abs(d0+d1)<1e-9,1,d0+d1),0)   # monótona: sin rebasar
    h=t1-t0; x=(t-t0)/h; r=(2*x**3-3*x*x+1)*A(a)+(x**3-2*x*x+x)*h*tan(i)+(-2*x**3+3*x*x)*A(b)+(x**3-x*x)*h*tan(i+1)
    return float(r[0]) if sc else tuple(r)
class Bake:
    def __init__(s): s.objs=[]; s.sock=[]; s.hide=[]; s.data=[]
    def add(s,*o): s.objs+=o; return o[0]
    def val(s,owner,path): s.sock.append((owner,path))
    def hid(s,*o): s.hide+=o
    def run(s,upd,t0,t1,pad=1):
        f0=round(t0*FPS)-pad; f1=round(t1*FPS)+pad; sc=S()
        for f in range(f0,f1+1):
            upd(f/FPS)
            for o in s.objs:
                o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f); o.keyframe_insert('scale',frame=f)
            for w,p in s.sock: w.keyframe_insert(p,frame=f)
            for o in s.hide: o.keyframe_insert('hide_render',frame=f)
def kids(o): return [o]+[x for c in o.children for x in kids(c)]
def show(o,v):
    for x in kids(o): x.hide_render=not v
# ---------- ajustes de render
def setup(w=1080,h=1920,spp=64,mb=True,exposure=0,look_=None):
    s=S(); s.render.engine='CYCLES'; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.render.fps=FPS
    c=s.cycles; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.max_bounces=7; c.diffuse_bounces=2; c.glossy_bounces=4; c.transmission_bounces=6; c.transparent_max_bounces=12; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.blur_glossy=.5
    s.render.use_persistent_data=False; s.render.use_motion_blur=mb; s.render.motion_blur_shutter=.45
    s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.exposure=exposure
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.compression=10; s.render.dither_intensity=1.5
    p=bpy.context.preferences.addons['cycles'].preferences
    for k in('OPTIX','CUDA'):
        try:
            p.compute_device_type=k; p.get_devices(); d=[x for x in p.devices if x.type==k]
            if d:
                for x in p.devices: x.use=x.type==k
                c.device='GPU'; c.denoiser='OPTIX' if k=='OPTIX' else 'OPENIMAGEDENOISE'; c.denoising_use_gpu=True; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; print('GPU',k); break
        except Exception as e: print(k,e)
