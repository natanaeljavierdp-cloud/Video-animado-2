"""Escena completa. build('A') = 0-8 s, build('B') = 8-20 s. Fotogramas globales 0..479 a 24 fps."""
import bpy, math, numpy as np, os, sys
from mathutils import Vector, Euler, Matrix
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d, gaussian_filter
import mats, ship
from mats import N, T
FPS=24; IMPACT=264
rng=np.random.RandomState
def sst(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def snoise(t,seed,f):  # ruido suave 1D
    r=rng(seed);return sum(np.sin(2*np.pi*f*k*t+r.uniform(0,6.28))*r.uniform(.5,1)/k for k in(1,1.7,2.9))/2
def key(o,path,vals,frames,idx=-1):
    for v,f in zip(vals,frames):
        if idx>=0: getattr(o,path)[idx]=v
        else: setattr(o,path,v)
        o.keyframe_insert(path,frame=int(f),index=idx)
def keyval(tree,sock,vals,frames):
    for v,f in zip(vals,frames): sock.default_value=float(v);sock.keyframe_insert('default_value',frame=int(f))
def link(o,c='FX'):
    k=bpy.data.collections.get(c) or bpy.data.collections.new(c)
    if k.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(k)
    k.objects.link(o);return o
def gn(name):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree')
    g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    i=g.nodes.new('NodeGroupInput');o=g.nodes.new('NodeGroupOutput');return g,T(g),i,o
def addgn(o,g): m=o.modifiers.new(g.name,'NODES');m.node_group=g;return m

CFG=dict(
 A=dict(f0=0,f1=int(os.environ.get('A_FIN','192')),oc1=dict(spatial_size=110,wave_scale=1.25,wind_velocity=9.,choppiness=1.1,wave_alignment=.35,wave_direction=.35,random_seed=3,wave_scale_min=.02),
        oc2=dict(spatial_size=29,wave_scale=.22,wind_velocity=4.5,choppiness=1.,wave_alignment=.1,random_seed=9,wave_scale_min=.01),
        moon=(-.60,.80,.37)),
 B=dict(f0=192,f1=480,oc1=dict(spatial_size=90,wave_scale=.32,wind_velocity=6.5,choppiness=.9,wave_alignment=.2,wave_direction=.5,random_seed=5,wave_scale_min=.02),
        oc2=dict(spatial_size=23,wave_scale=.10,wind_velocity=3.4,choppiness=.8,wave_alignment=.0,random_seed=12,wave_scale_min=.01),
        moon=(-.52,.85,.34)))

def ocean_mods(o,cfg,res,frames,sp=1.):
    ms=[]
    for k,c in enumerate((cfg['oc1'],cfg['oc2'])):
        m=o.modifiers.new(f'Ocean{k+1}','OCEAN');m.geometry_mode='DISPLACE'
        for a,v in c.items(): setattr(m,a,v)
        m.resolution=m.viewport_resolution=res if k==0 else max(res-4,8);m.depth=200;m.size=1.;m.damping=.4
        if k==0: m.use_foam=True;m.foam_layer_name='foam';m.foam_coverage=.18 if cfg['oc1']['wave_scale']>1 else 0.
        for f in(frames[0]-2,frames[-1]+2): m.time=f/FPS*sp;m.keyframe_insert('time',frame=int(f))
        ms.append(m)
    return ms

# ---------- trayectorias ----------
def paths(take):
    c=CFG[take];F=np.arange(c['f0']-1,c['f1']+1);t=F/FPS;P={}
    if take=='A':
        P['SM']=dict(x=-8+2.6*t,y=0*t,s=1.,kind='nao');P['PI']=dict(x=19+2.9*t,y=36+0*t,s=.80,kind='carabela');P['NI']=dict(x=-62+2.7*t,y=30+0*t,s=.74,kind='carabela')
        for p in P.values(): p.update(speed=np.ones_like(t),kick=0*t,heel=np.radians(2.)+0*t,trim=0*t,lift=0*t,float=1+0*t,yaw=0*t)
    else:
        ti=t-IMPACT/FPS;v=np.where(ti<0,1.9,1.9*(.62*(1-sst(0,2.5,ti))*(1+.55*np.sin(ti*13)*np.exp(-ti*.6))))
        x=np.cumsum(v)/FPS;x-=np.interp(0,ti,x);a=np.clip(ti,0,None)
        kick=-np.radians(1.9)*np.sin(2*np.pi*.85*a)*np.exp(-1.15*a)+np.radians(.35)*np.sin(2*np.pi*4.3*a)*np.exp(-2.2*a)
        steps=.55*sst(.5,3.2,a)+.30*sst(3.0,5.2,a)+.15*sst(5.,8.6,a)
        heel=np.radians(15.5)*steps+np.radians(1.3)*np.sin(2*np.pi*.55*a)*np.exp(-.7*a)
        P['SM']=dict(x=x,y=0*t,s=1.,kind='nao',speed=np.clip(v/1.9,0,1),kick=kick,heel=heel,trim=-np.radians(2.6)*(1-np.exp(-1.6*a)),lift=.42*(1-np.exp(-1.8*a)),float=1-.88*sst(0,1.2,a),yaw=np.radians(-4)*sst(.2,3.5,a))
        P['NI']=dict(x=-27+.9*(t-8),y=57+0*t,s=.74,kind='carabela',speed=.4+0*t,kick=0*t,heel=0*t+.02,trim=0*t,lift=0*t,float=1+0*t,yaw=0*t+.12)
    for p in P.values(): p['F']=F
    return P

def probe(take,P,res):
    """Altura y pendiente del mar bajo cada casco, leidas del modificador Ocean."""
    sc=bpy.context.scene;c=CFG[take];F=next(iter(P.values()))['F']
    gx,gy=np.meshgrid(np.linspace(-10,10,9),np.linspace(-3.4,3.4,5),indexing='ij');g=np.stack([gx.ravel(),gy.ravel()],1);n=len(g)
    names=list(P);me=bpy.data.meshes.new('probe');me.from_pydata([(0,0,0)]*(n*len(names)+4),[],[(0,1,2)]);o=link(bpy.data.objects.new('probe',me));ocean_mods(o,c,12,F)
    H={k:[] for k in names}
    for i,f in enumerate(F):
        V=np.zeros((n*len(names)+4,3))
        for j,k in enumerate(names): V[j*n:(j+1)*n,:2]=g*P[k]['s']+[P[k]['x'][i],P[k]['y'][i]]
        me.vertices.foreach_set('co',V.ravel().astype('f'));me.update();sc.frame_set(int(f))
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;Q=np.empty(len(V)*3,'f');e.vertices.foreach_get('co',Q);Q=Q.reshape(-1,3)
        for j,k in enumerate(names):
            z=Q[j*n:(j+1)*n,2];A=np.c_[np.ones(n),g*P[k]['s']];s,*_=np.linalg.lstsq(A,z,rcond=None);H[k].append(s)
    bpy.data.objects.remove(o)
    for k in names: P[k]['wave']=gaussian_filter1d(np.array(H[k]),5,axis=0)

def pendulum(ax,tilt,l=.9,c=.55):
    """angulo relativo al barco de un farol colgado (rad)"""
    th=np.zeros_like(ax);w=0.;h=-tilt[0];sub=20;dt=1/FPS/sub
    for i in range(1,len(ax)):
        for _ in range(sub):
            w+=(-9.8/l*math.sin(h)-c*w-ax[i]/l)*dt;h+=w*dt
        th[i]=h
    return th-tilt

def animate_ship(S,p,take):
    F=p['F'];w=p['wave'];fl=p['float'];r=S['root'];r.scale=(p['s'],)*3
    hv=w[:,0]*fl+p['lift'];pitch=-np.arctan(w[:,1])*.9*fl+p['kick']+p['trim'];roll=np.arctan(w[:,2])*.9*fl+p['heel']+np.radians(.8)*np.sin(F/FPS*1.1)*fl
    r.rotation_mode='ZYX'
    for i,f in enumerate(F):
        r.location=(p['x'][i],p['y'][i],hv[i]);r.rotation_euler=(roll[i],pitch[i],p['yaw'][i]);r.keyframe_insert('location',frame=int(f));r.keyframe_insert('rotation_euler',frame=int(f))
    p['z'],p['pitch'],p['roll']=hv,pitch,roll
    ax=np.gradient(np.gradient(p['x']))*FPS*FPS;hgt=6.;ax=ax+hgt*np.gradient(np.gradient(pitch))*FPS**2*.6;ay=-hgt*np.gradient(np.gradient(roll))*FPS**2*.6
    for j,l in enumerate(S['lanterns']):
        ry=-pendulum(gaussian_filter1d(ax,.6),-pitch,.8+.12*j);rx=pendulum(ay+.25*snoise(F/FPS,50+j,.4),roll,.8+.12*j)
        for i,f in enumerate(F): l.rotation_euler=(rx[i],ry[i],0);l.keyframe_insert('rotation_euler',frame=int(f))
    for j,l in enumerate(S['lights']):
        e0=l.data.energy;k=1+.16*snoise(F/FPS,80+j,2.3)+.07*snoise(F/FPS,90+j,7.)
        key(l.data,'energy',e0*k,F)

def cloth(S,p,take,name):
    F=p['F'];t=F/FPS
    g,T_,i,o=gn(name+'_cloth');tm=T_.w(T_.node('GeometryNodeInputSceneTime').outputs['Seconds']);pos=T_.w(T_.node('GeometryNodeInputPosition').outputs[0]);nr=T_.node('GeometryNodeInputNormal').outputs[0]
    pin=T_.w(T_.node('GeometryNodeInputNamedAttribute',_props=dict(data_type='FLOAT'),Name='pin').outputs[0])
    va,vb=T_.node('ShaderNodeValue'),T_.node('ShaderNodeValue')
    n1=T_.noise(pos,.22,2.,.5,0.,tm*.55)-.5;n2=T_.noise(pos,.75,3.,.5,.3,tm*2.6)-.5
    d=pin*(n1*1.1*(va.outputs[0].node and T_.w(va.outputs[0]))+n2*T_.w(vb.outputs[0]))
    # normal siempre hacia proa
    nx,ny,nz=T_.xyz(nr);sg=T_.math('SIGN',nx+.0001)
    sc_=T_.node('ShaderNodeVectorMath',_props=dict(operation='SCALE'),i0=nr);T_.set(sc_.inputs['Scale'],d*sg)
    sp=T_.node('GeometryNodeSetPosition',Geometry=i.outputs[0],Offset=sc_.outputs[0]);g.links.new(sp.outputs[0],o.inputs[0])
    if take=='A': A=.55+.15*np.sin(t*1.3);B=.16+0*t
    else:
        a=np.clip(t-IMPACT/FPS,0,None);on=(t>=IMPACT/FPS)*1. if name=='SM' else 0*t
        A=.35+on*1.5*np.exp(-a*.75);B=.09+on*(1.25*np.exp(-a*.62)*(1-np.exp(-a*9)))
        B=B+on*.10
    keyval(g,va.outputs[0],A,F);keyval(g,vb.outputs[0],B,F)
    for s in S['sails']: addgn(s,g)
    g2,U,i,o=gn(name+'_flag');tm=U.w(U.node('GeometryNodeInputSceneTime').outputs['Seconds']);x,y,z=U.xyz(U.node('GeometryNodeInputPosition').outputs[0])
    k=1. if take=='A' else .55
    off=U.vec((x*2.1-tm*6*k).cos()*x*-.03,(x*1.9-tm*6.5*k+z*.8).sin()*(x*.30).min(.5)*k,(x*1.3-tm*4*k).sin()*x*.07*k-(x*x*(.02 if take=='A' else .13)).min(3.))
    sp=U.node('GeometryNodeSetPosition',Geometry=i.outputs[0],Offset=off);g2.links.new(sp.outputs[0],o.inputs[0])
    for s in S['flags']: addgn(s,g2);s.rotation_euler=(0,0,.35)

# ---------- mar ----------
def sea(take,S,P,cam_keys,res,quality):
    n,m=(1150,470) if quality else (620,260)
    a=np.linspace(-math.radians(47),math.radians(47),m);r=np.r_[0.25*np.exp(np.linspace(0,math.log(4200/.25),n))]
    X=r[:,None]*np.sin(a);Y=r[:,None]*np.cos(a);V=np.stack([X,Y,0*X],-1).reshape(-1,3)
    ii=(np.arange(n-1)[:,None]*m+np.arange(m-1)[None]).ravel();Fc=np.stack([ii,ii+1,ii+m+1,ii+m],1)
    me=bpy.data.meshes.new('Sea');me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel().astype('f'));me.loops.add(Fc.size);me.loops.foreach_set('vertex_index',Fc.ravel());me.polygons.add(len(Fc));me.polygons.foreach_set('loop_start',np.arange(0,Fc.size,4));me.update(calc_edges=True);me.validate()
    me.polygons.foreach_set('use_smooth',np.ones(len(Fc),bool))
    o=link(bpy.data.objects.new('Sea',me),'SeaC');rig=link(bpy.data.objects.new('SeaRig',None),'SeaC')
    F,loc,yaw=cam_keys
    for i,f in enumerate(F):
        fw=np.array([-math.sin(yaw[i]),math.cos(yaw[i])]);rig.location=(loc[i,0]-fw[0]*.8,loc[i,1]-fw[1]*.8,0);rig.rotation_euler=(0,0,yaw[i]);rig.keyframe_insert('location',frame=int(f));rig.keyframe_insert('rotation_euler',frame=int(f))
    g,t,i,out=gn('Fan');oi=t.node('GeometryNodeObjectInfo',Object=rig);tr=t.node('GeometryNodeTransform',Geometry=i.outputs[0],Translation=oi.outputs['Location'],Rotation=oi.outputs['Rotation']);g.links.new(tr.outputs[0],out.inputs[0]);addgn(o,g)
    ocean_mods(o,CFG[take],res,F)
    # ola de proa: cresta pegada al casco
    g,t,i,out=gn('BowWave');px,py,pz=t.xyz(t.node('GeometryNodeInputPosition').outputs[0]);tot=0.
    for k,sh in S.items():
        s=P[k]['s'];l=t.xyz(t.node('GeometryNodeObjectInfo',Object=sh['root']).outputs['Location']);sv=t.node('ShaderNodeValue');keyval(g,sv.outputs[0],P[k]['speed'],P[k]['F'])
        lx=(px-l[0])/s;ly=((py-l[1])/s).abs();hb=3.9*(1-(((lx+.3)/10.9).abs().min(1.))**3.)
        d=(ly-hb-.15)/(.35+(10.5-lx).max(0.)*.05);ridge=(-(d*d)).exp()*lx.ss(-4.,9.5)*(1-lx.ss(10.6,12.))
        arm=ly-(1.2+(10.5-lx)*.42);kel=(-(arm*arm)*.7).exp()*(-((10.5-lx).max(0.))*.045).exp()*(1-lx.ss(9.,11.))
        tot=tot+(ridge*.42+kel*.20)*t.w(sv.outputs[0])*s
    sp=t.node('GeometryNodeSetPosition',Geometry=i.outputs[0],Offset=t.vec(0.,0.,tot));g.links.new(sp.outputs[0],out.inputs[0]);addgn(o,g)
    # material
    m_,t,out=mats.new('Water');ge=t.node('ShaderNodeNewGeometry');Pw=N(t,ge.outputs['Position']);px,py,pz=t.xyz(Pw)
    tv=t.node('ShaderNodeValue');keyval(t.t,tv.outputs[0],[F[0]/FPS,F[-1]/FPS],[F[0],F[-1]])
    for fc in _fcurves(t.t):
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    tm=N(t,tv.outputs[0]);D=N(t,t.node('ShaderNodeCameraData').outputs['View Distance'])
    mv=t.vec(px+tm*.35,py-tm*.25,pz);mv2=t.vec(px*1.0-tm*.5,py*1.0+tm*.3,pz)
    calm=1. if take=='A' else .62
    h=t.noise(mv,1.4,3.,.55,.2,tm*.35)*.55+t.noise(mv2,4.6,3.,.55,.2,tm*.7)*.16
    fade=1-D.ss(8.,260.)*.86
    nb=t.bump(h,fade*.85*calm,.16)
    # espuma
    lace=t.noise(mv,1.1,5.,.65,1.6,tm*.12);la=1-((lace-.5).abs()*9).clamp();fine=t.noise(mv2,5.5,5.,.7,.8,tm*.25)
    br=t.noise(Pw,.45,3.,.6,.4,tm*.1)
    at=t.node('ShaderNodeAttribute',_props=dict(attribute_name='foam'));oc=N(t,at.outputs['Fac'])
    foam=(oc*(1. if take=='A' else 0.)*1.3).clamp()*(la*.7+fine.ss(.45,.65)*.5)
    for k,sh in S.items():
        s=P[k]['s'];sv=t.node('ShaderNodeValue');keyval(t.t,sv.outputs[0],P[k]['speed'],P[k]['F']);v=N(t,sv.outputs[0])
        l=t.node('ShaderNodeTexCoord',_props=dict(object=sh['root']));lx,ly,_=t.xyz(l.outputs['Object']);lx=lx+(fine-.5)*.7;al=ly.abs()+(lace-.5)*.5
        hb=3.9*(1-(((lx+.3)/10.9).abs().min(1.))**3.);d=al-hb;inx=lx.ss(-12.,-10.)*(1-lx.ss(10.4,11.8))
        wid=.22+.9*v*(1-lx.ss(2.,11.)*.35)
        ring=(1-(d/wid).ss(.1,1.))*inx*(.35+.65*v)
        b=(-10.5-lx).max(0.);wake=(1-(al/(3.0+b*.10)).ss(.45,1.))*(-(b/34.)).exp()*(1-lx.ss(-11.5,-9.8))
        arm=(al-(1.0+(10.5-lx)*.42)).abs();kel=(1-(arm/.8).ss(.1,1.))*(-((10.5-lx).max(0.)/15.)).exp()*(1-lx.ss(9.5,11.))
        pat=(fine.ss(.36,.60)*.65+la*.6)
        foam=foam+(ring*1.35*fine.ss(.28,.55)+(wake*.9+kel*.7)*v*pat*br.ss(.32,.55))
    if take=='B':
        cv=t.node('ShaderNodeValue');f=np.arange(F[0],F[-1]+1);a=(f-IMPACT)/FPS;keyval(t.t,cv.outputs[0],np.where(a<0,0,np.minimum(a/.35,1)*(1.0+.6*np.exp(-a*.4)+.18*np.sin(a*1.9))),f);c=N(t,cv.outputs[0])
        q=(((px-11.)*(px-11.))/70+((py+.5)*(py+.5))/42).sqrt()+(br-.5)*.7
        foam=foam+(1-q.ss(.30,1.15))*c*(fine.ss(.36,.60)*.75+la*.6)
        q2=reef_node(t,px,py);foam=foam+q2.ss(-.60,-.36)*(fine.ss(.40,.62)*.45+la*.45)*br.ss(.38,.6)
    if take=='B':
        for a_,b_,rr,z_ in ROCKS:
            d=(((px-a_)*(px-a_)+(py-b_)*(py-b_)*1.5).sqrt()+(lace-.5)*2.6+(br-.5)*2.2)/rr
            foam=foam+(1-d.ss(.55,1.9))*(fine.ss(.44,.64)*.55+la*.5)*(.62+(tm*1.7+a_).sin()*.22)
    foam=foam.clamp()
    dense=(foam-.0).ss(.12,.75)
    ramp=t.mix(pz.ss(-.4,.9),(.0022,.0085,.0125,1),(.006,.030,.036,1))
    rough=.175+D.ss(15.,600.)*.16+dense*.6
    col=t.mix(dense,ramp,(.62,.68,.70,1))
    fb=t.bump(fine,.6,.09,nb)
    pr=mats.princ(t,None,Base_Color=col,Roughness=rough,Normal=fb,IOR=1.333);
    last=pr.outputs[0]
    if take=='B':
        tr=t.node('ShaderNodeBsdfTransparent',Color=(.50,.80,.82,1));gl=t.node('ShaderNodeBsdfGlossy',Color=(1,1,1,1),Roughness=rough,Normal=nb)
        fr=N(t,t.node('ShaderNodeFresnel',IOR=1.333,Normal=nb).outputs[0]);ms=t.node('ShaderNodeMixShader',i0=fr,i1=tr.outputs[0],i2=gl.outputs[0])
        q=(((px-15.)*(px-15.))/150+((py+1.)*(py+1.))/150).sqrt();clear=(1-q.ss(.55,1.))*(1-dense)*(1-D.ss(24.,60.))
        mx=t.node('ShaderNodeMixShader',i0=clear*.86,i1=last,i2=ms.outputs[0]);last=mx.outputs[0]
    t.t.links.new(last,out.inputs[0]);o.data.materials.append(m_);o.visible_shadow=False;m_.surface_render_method='DITHERED'
    return o
def _fcurves(idb):
    a=idb.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]

# ---------- arrecife ----------
RP=[(15.5,-3.4,1.5,-.42),(18.5,1.5,1.9,-.55),(12.5,2.8,1.7,-.50),(20.5,-3.8,1.3,-.35),(10.5,-4.2,1.4,-.55),(16.8,-.6,1.2,-.62),(13.4,-1.0,1.4,-.8),(22.5,.5,1.6,-.8),(17.2,-6.2,1.4,-.7),(13,-7.2,1.6,-.6)]
ROCKS=[(9.6,-6.6,.95,.34),(12.9,-4.6,1.15,.46),(15.6,-2.0,.85,.22),(14.4,3.4,1.0,.36),(17.9,-5.6,.8,.12)]
def reef_node(t,px,py):
    h=None
    for x,y,r,z in RP:
        d=((px-x)*(px-x)+(py-y)*(py-y))/(r*r);e=(-d).exp()*(z+3.)-3.;h=e if h is None else h.max(e)
    return h
def reef():
    nx,ny=460,380;x=np.linspace(0,30,nx);y=np.linspace(-15,13,ny);X,Y=np.meshgrid(x,y,indexing='ij');r=rng(3)
    def nz(s):
        a=gaussian_filter(r.randn(nx,ny),s);return a/a.std()
    H=-3.1+.55*nz(28)+.22*nz(10)-((np.abs(X-15)/13)**4+(np.abs(Y+1)/12)**4)*1.4
    for a,b,rr,z in RP: H=np.maximum(H,-3+(z+3)*np.exp(-((X-a)**2+(Y-b)**2)/(rr*1.25)**2)-.1)
    bumps=np.zeros_like(H)
    for _ in range(620):
        a,b,rr=r.uniform(1,29),r.uniform(-14,12),r.uniform(.22,.75);d=((X-a)**2+(Y-b)**2)/rr**2;bumps=np.maximum(bumps,np.sqrt(np.clip(1-d,0,1))*rr*.75)
    H=np.minimum(H+bumps*.75+.05*nz(3.5)+.028*nz(1.6),-.22+.02*nz(3))
    for a,b,rr,z in ROCKS:
        d2=((X-a)**2+((Y-b)*1.25)**2)/rr**2*np.clip(1+.28*nz(9)+.10*nz(3.5),.35,2.);H=np.maximum(H,-2.6+(z+2.6)*np.exp(-np.clip(d2,0,9)**1.2*.32)+(.075*nz(3)+.035*nz(1.4))*np.exp(-d2*.4))
    b=ship.MB();me=bpy.data.meshes.new('Reef');V=np.stack([X,Y,H],-1).reshape(-1,3);i=(np.arange(nx-1)[:,None]*ny+np.arange(ny-1)[None]).ravel();Fc=np.stack([i,i+ny,i+ny+1,i+1],1)
    me.from_pydata(V.tolist(),[],Fc.tolist());me.polygons.foreach_set('use_smooth',np.ones(len(Fc),bool));o=link(bpy.data.objects.new('Reef',me),'ReefC')
    # corales ramificados
    c=ship.MB();r=rng(8)
    def br(p,d,l,rad,k):
        q=p+d*l;c.tube([p,(p+q)/2+r.randn(3)*l*.06,q],[rad,rad*.85,rad*.65],'coral',5)
        if k>0:
            for _ in range(r.randint(2,4)):
                e=d+r.randn(3)*.55;e[2]=abs(e[2])*.8+.15;br(q,e/np.linalg.norm(e),l*.78,rad*.68,k-1)
    for _ in range(46):
        a,bb=r.uniform(8,24),r.uniform(-9,5);h=H[np.argmin(abs(x-a)),np.argmin(abs(y-bb))]
        if h>-.75: continue
        for _ in range(4): d=r.randn(3)*.5;d[2]=1;br(np.array([a,bb,h-.05])+np.r_[r.randn(2)*.15,0],d/np.linalg.norm(d),r.uniform(.12,.22),.035,2)
    m,t,out=mats.new('ReefM');Pw=N(t,t.node('ShaderNodeNewGeometry').outputs['Position']);px,py,pz=t.xyz(Pw);s=mats.scale(t,Pw,.42,.42,.42)
    co=mats.tex(t,mats.img('Rock030/Rock030_2K-JPG_Color.jpg'),s,True);nm=mats.nmap(t,mats.tex(t,mats.img('Rock030/Rock030_2K-JPG_NormalGL.jpg',False),s,True),1.5)
    n1=t.noise(Pw,.9,4.,.6);n2=t.noise(Pw,3.,4.,.6);co=t.mul(co,t.mix(n1.ss(.4,.6),(1.5,1.2,.8,1),(.8,1.35,1.0,1)));co=t.mul(co,t.mix(n2.ss(.35,.65),(.45,.45,.45,1),(1.9,1.8,1.6,1)))
    tv=t.node('ShaderNodeValue');keyval(t.t,tv.outputs[0],[0,30],[0,720]);
    for fc in _fcurves(t.t):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    tm=N(t,tv.outputs[0]);w=t.noise(Pw,.8,2.,.5,0.,tm*.3,1)
    a=t.noise(Pw,1.5,2.,.5,1.2,tm*.45);ca=(1-((a-.5).abs()*16).clamp());ca=ca*ca
    dep=((-pz)*.62*-1.).exp()
    gy=t.grey(co);dist=N(t,t.node('ShaderNodeCameraData').outputs['View Distance']);veil=(1-(pz.min(0.)*.32-dist*.018).exp()).clamp()
    bc=t.mix(.62,co,t.vec(gy*.62,gy*.95,gy*1.0));pr=mats.princ(t,None,Base_Color=bc,Roughness=.7,Normal=nm,Emission_Color=t.vec(gy*.20,gy*.62,gy*.74),Emission_Strength=dep*(.24+ca*1.05)*(1-pz.ss(-.25,.0)))
    ve=t.node('ShaderNodeEmission',Color=(.0045,.019,.027,1),Strength=1.);mx=t.node('ShaderNodeMixShader',i0=veil,i1=pr.outputs[0],i2=ve.outputs[0]);t.t.links.new(mx.outputs[0],out.inputs[0])
    o.data.materials.append(m);m2=m.copy();m2.name='coral';co_=c.obj('Coral',bpy.data.collections['ReefC'])
    g,t,i,ou=gn('Refr');tm=t.w(t.node('GeometryNodeInputSceneTime').outputs['Seconds']);pp=t.node('GeometryNodeInputPosition').outputs[0];x_,y_,z_=t.xyz(pp)
    of=t.vec((x_*1.7+y_*2.3+tm*1.9).sin()*(z_*-.028),(y_*1.9-x_*1.3+tm*1.6).sin()*(z_*-.028),z_*-.18)
    sp=t.node('GeometryNodeSetPosition',Geometry=i.outputs[0],Offset=of);g.links.new(sp.outputs[0],ou.inputs[0]);addgn(o,g);addgn(co_,g)

# ---------- cielo, luna, costa ----------
def sky(take,F):
    c=CFG[take];md=np.array(c['moon']);md/=np.linalg.norm(md);t_=F/FPS
    cov=np.interp(t_,[0,6.5,7.55,8.0,8.12,9.1,20],[0,0,.75,1,1,0,0]) if take=='B' else np.interp(t_,[0,6.5,7.55,8.0],[0,0,.75,1])
    w=bpy.data.worlds.new('Night');bpy.context.scene.world=w
    if w.node_tree is None:w.use_nodes=True
    nt=w.node_tree;nt.nodes.clear();t=T(nt);out=nt.nodes.new('ShaderNodeOutputWorld')
    d=N(t,t.node('ShaderNodeTexCoord').outputs['Generated']);x,y,z=t.xyz(d);dm=(x*md[0]+y*md[1]+z*md[2]).clamp()
    el=z.max(0.)
    base=t.mix(el.ss(0.,.55),(.030,.052,.088,1),(.0045,.0095,.024,1))
    cv=t.node('ShaderNodeValue');keyval(nt,cv.outputs[0],cov,F);k=N(t,cv.outputs[0]);tv=t.node('ShaderNodeValue');keyval(nt,tv.outputs[0],t_,F);tm=N(t,tv.outputs[0])
    pz=(z.max(0.)+.16);pp=t.vec(x/pz+tm*.010,y/pz,tm*.004)
    n=t.noise(pp,.95,7.,.58,.35);n3=t.noise(pp,3.2,5.,.6,.2)
    dens=(n+(n3-.5)*.22).ss(.50,.74)*.9
    # nube que cruza la luna
    ang=(1-dm);near=(-(ang*7.)).exp()
    pq=t.vec(x*3+k*1.1,y*3,z*4.2);nb=t.noise(pq,1.7,7.,.60,.4)
    big=((nb-.5)*3.0+(n3-.5)*.5+k*2.3-1.25+(near-1)*1.1).ss(0.,.8)
    dens=1-(1-dens*(1-near*.6))*(1-big)
    disc=dm.ss(math.cos(math.radians(1.32)),math.cos(math.radians(1.24)))
    mare=t.noise(d,26.,4.,.55,.3).ss(.38,.62);mc=t.mix(mare,(.42,.45,.50,1),(1.,.98,.92,1))
    g1=(dm**900.)*.55;g2=(dm**70.)*.13;g3=(dm**9.)*.035
    star=t.node('ShaderNodeTexVoronoi',Vector=d,Scale=95.);sd=N(t,star.outputs['Distance']);sc=t.grey(N(t,star.outputs['Color']));st=(1-sd.ss(.0,.045))*sc.ss(.62,.9)*el.ss(.05,.35)
    thin=(dens*(1-dens))*4
    def em(col,s): e=t.node('ShaderNodeBackground',Color=col,Strength=s);return e.outputs[0]
    def ad(a,b): return t.node('ShaderNodeAddShader',i0=a,i1=b).outputs[0]
    vis=(1-dens)
    clc=t.mix(n3.ss(.3,.7),(.011,.018,.032,1),(.030,.045,.072,1))
    s=ad(em(base,vis*1.),em(clc,dens));s=ad(s,em(mc,disc*vis**1.5*2.1));lit=1-k*.8
    s=ad(s,em((.62,.76,1.,1),(g1+g2+g3)*(.25+vis*.75)*lit+thin*(dm**24.)*.42*lit+thin*(dm**160.)*.7*lit+big*(1-nb.ss(.28,.60))*(dm**12.)*.05));s=ad(s,em((.8,.9,1.,1),st*vis*1.1))
    nt.links.new(s,out.inputs[0]);w.sun_threshold=0
    # luces
    def sun(name,dr,e,col,ang,spec=1.,dim=.85):
        l=bpy.data.lights.new(name,'SUN');l.color=col;l.angle=math.radians(ang);l.specular_factor=spec;o=link(bpy.data.objects.new(name,l));o.rotation_euler=Vector(dr).to_track_quat('Z','Y').to_euler();key(l,'energy',e*(1-dim*cov),F);return l
    q=sun('MoonSpec',md,2.6,(.60,.76,1.),5.,.42);q.diffuse_factor=0.;q.use_shadow=False;q.volume_factor=0.
    sun('Moon',md,2.6,(.60,.76,1.),1.2,0.);
    side=(-.95,-.10,.62) if take=='A' else (-.55,-.62,.75)
    sun('Key',side,.62,(.52,.68,1.),14.,.25,.6);f=sun('Fill',(.55,-.8,.42),.20,(.42,.58,1.),40.,0.,.5);f.use_shadow=False
    return md
def coast():
    r=rng(21);n=1500;col=bpy.data.collections.new('Coast');bpy.context.scene.collection.children.link(col)
    m,t,out=mats.new('Hills');Pw=N(t,t.node('ShaderNodeNewGeometry').outputs['Position']);px,py,pz=t.xyz(Pw);dist=(px*px+py*py).sqrt()
    nn=t.noise(Pw,.02,6.,.65);n2=t.noise(Pw,.16,4.,.7);c=t.mix(nn.ss(.4,.6),(.010,.018,.012,1),(.030,.036,.026,1));beach=(1-pz.ss(1.,5.));c=t.mix(beach*.8,c,(.20,.19,.16,1))
    hz=(1-(-((dist-300)/1500)).exp())*(.62+.38*(1-pz.ss(0.,170.)));pr=mats.princ(t,None,Base_Color=c,Roughness=.95,Normal=t.bump(n2,1.,6.));e=t.node('ShaderNodeEmission',Color=(.030,.050,.082,1),Strength=1.15);mx=t.node('ShaderNodeMixShader',i0=hz.clamp()*.92,i1=pr.outputs[0],i2=e.outputs[0]);t.t.links.new(mx.outputs[0],out.inputs[0])
    for R0,dep,hh,sd in((620,520,95,1),(1300,900,250,2),(2300,1300,470,3)):
        na,nr=1300,90;a=np.linspace(math.radians(8),math.radians(205),na);q=np.linspace(0,1,nr);r=rng(sd)
        def nz(sa,sr):
            z=gaussian_filter(r.randn(na,nr),(sa,sr));return z/z.std()
        rid=1-np.abs(nz(46,16))*.62;rid2=1-np.abs(nz(17,8))*.7;rid3=1-np.abs(nz(6,4))*.7
        en=.62+.38*np.interp(np.arange(na),np.linspace(0,na-1,12),r.uniform(.1,1.35,12));en=gaussian_filter(en,30)
        env=(sst(0,.45,q)*(1-sst(.72,1,q)))[None]*en[:,None]
        H=hh*env*np.clip(.62*rid+.30*rid2+.14*rid3+.2,0,2)
        H*=(1-.75*sst(math.radians(165),math.radians(200),a))[:,None]
        sh=gaussian_filter1d(r.randn(na),60);sh=sh/sh.std()*28+gaussian_filter1d(r.randn(na),12)*18
        Rr=R0+sh[:,None]+dep*q[None];tre=np.abs(r.randn(na,nr))*(3.2 if sd==1 else 5)*(q[None]>.04)*(q[None]<.9);H=H+tre-1.5*(q[None]<.012)
        V=np.stack([Rr*np.cos(a)[:,None],Rr*np.sin(a)[:,None],H],-1);b=bpy.data.meshes.new('Hill');i=(np.arange(na-1)[:,None]*nr+np.arange(nr-1)[None]).ravel()
        b.from_pydata(V.reshape(-1,3).tolist(),[],np.stack([i,i+1,i+nr+1,i+nr],1)[:,::-1].tolist());b.materials.append(m);b.polygons.foreach_set('use_smooth',np.ones(len(i),bool));o=bpy.data.objects.new('Hill',b);col.objects.link(o);o.visible_shadow=False
def fog(take):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name='Fog';o.scale=(700,700,46);o.location=(0,120,21)
    m,t,out=mats.new('FogM');Pw=N(t,t.node('ShaderNodeNewGeometry').outputs['Position']);px,py,pz=t.xyz(Pw)
    n=t.noise(t.vec(px,py,pz*2.5),.028,3.,.6);d=(.0011+.0042*n.ss(.42,.72))*(-(pz.max(0.)/9.)).exp()+.0007
    v=t.node('ShaderNodeVolumePrincipled',Color=(.72,.84,1.,1),Density=d*(1. if take=='A' else .9),Anisotropy=.45);t.t.links.new(v.outputs[0],out.inputs['Volume']);o.data.materials.append(m);o.visible_shadow=False

# ---------- salpicaduras y astillas ----------
def ballistic(name,p0,v0,t0,life,size,kind,mat,g_=9.8,drag=.35):
    n=len(p0);me=bpy.data.meshes.new(name);me.from_pydata(p0.tolist(),[],[]);o=link(bpy.data.objects.new(name,me))
    for a,v,ty in(('v0',v0,'FLOAT_VECTOR'),('t0',t0,'FLOAT'),('life',life,'FLOAT'),('size',size,'FLOAT')):
        at=me.attributes.new(a,ty,'POINT');at.data.foreach_set('vector' if ty!='FLOAT' else 'value',np.asarray(v,'f').ravel())
    g,t,i,out=gn(name);at=lambda a,ty='FLOAT':t.w(t.node('GeometryNodeInputNamedAttribute',_props=dict(data_type=ty),Name=a).outputs[0])
    tm=t.w(t.node('GeometryNodeInputSceneTime').outputs['Seconds']);u=tm-at('t0');vx,vy,vz=t.xyz(at('v0','FLOAT_VECTOR'));x,y,z=t.xyz(t.node('GeometryNodeInputPosition').outputs[0])
    k=(1-((u*-drag).exp()))/drag;nz=z+vz*k-u*u*(.5*g_);np_=t.vec(x+vx*k,y+vy*k,nz)
    life=at('life');bad=(u*-1).max(u-life).max(-.12-nz) if kind!='sprite' else (u*-1).max(u-life)
    cmp=t.math('GREATER_THAN',bad,0.);dl=t.node('GeometryNodeDeleteGeometry',Geometry=i.outputs[0],Selection=cmp)
    st=t.node('GeometryNodeStoreNamedAttribute',_props=dict(data_type='FLOAT',domain='POINT'),Geometry=dl.outputs[0],Name='age',Value=(u/life).clamp())
    sp=t.node('GeometryNodeSetPosition',Geometry=st.outputs[0],Position=np_);s=at('size')
    idx=t.w(t.node('GeometryNodeInputIndex').outputs[0])
    if kind=='drop':
        src=t.node('GeometryNodeMeshIcoSphere',Radius=1.,Subdivisions=1).outputs[0];al=t.node('FunctionNodeAlignRotationToVector',_props=dict(axis='Z'),Vector=t.vec(vx,vy,vz-u*g_));rot=al.outputs[0]
        sp_=((vx*vx+vy*vy+(vz-u*g_)*(vz-u*g_)).sqrt()*.22).min(2.6);sc=t.vec(s,s,s*(1+sp_))
    elif kind=='chip':
        src=t.node('GeometryNodeMeshCube',Size=(1.,.17,.07)).outputs[0];rot=t.vec(idx*1.3+u*(at('size')*9+3),idx*2.1+u*5,idx*.7+u*3);sc=t.vec(s,s,s)
    else:
        src=t.node('GeometryNodeMeshGrid',**{'Size_X':1.,'Size_Y':1.,'Vertices_X':2,'Vertices_Y':2}).outputs[0];cam=t.node('GeometryNodeObjectInfo',Object=bpy.context.scene.camera).outputs['Rotation'];rot=cam;s2=s*(.35+(u*1.6).min(2.2));sc=t.vec(s2,s2,s2)
    ins=t.node('GeometryNodeInstanceOnPoints',Points=sp.outputs[0],Instance=src,Rotation=rot,Scale=sc)
    s2=ins.outputs[0]
    if kind=='sprite':
        q=t.node('GeometryNodeStoreNamedAttribute',_props=dict(data_type='FLOAT',domain='INSTANCE'),Geometry=s2,Name='sid',Value=idx*.137);s2=q.outputs[0]
    rl=t.node('GeometryNodeRealizeInstances',Geometry=s2) if kind!='x' else None
    if kind=='sprite':
        # uv de la rejilla antes de instanciar
        pn=t.xyz(t.node('GeometryNodeInputPosition').outputs[0]);pre=t.node('GeometryNodeStoreNamedAttribute',_props=dict(data_type='FLOAT_VECTOR',domain='POINT'),Geometry=src,Name='uvs',Value=t.vec(pn[0],pn[1],0.));g.links.new(pre.outputs[0],ins.inputs['Instance'])
    sm=t.node('GeometryNodeSetMaterial',Geometry=rl.outputs[0],Material=bpy.data.materials[mat]);g.links.new(sm.outputs[0],out.inputs[0]);addgn(o,g);o.visible_shadow=False;return o
def fx_mats():
    m,t,o=mats.new('drop');p=mats.princ(t,None,Base_Color=(.70,.80,.86,1),Roughness=.12);tr=t.node('ShaderNodeBsdfTranslucent',Color=(.75,.85,.92,1));mx=t.node('ShaderNodeMixShader',i0=.5,i1=p.outputs[0],i2=tr.outputs[0]);t.t.links.new(mx.outputs[0],o.inputs[0])
    m,t,o=mats.new('spray');at=lambda a:t.node('ShaderNodeAttribute',_props=dict(attribute_name=a));uv=N(t,at('uvs').outputs['Vector']);x,y,_=t.xyz(uv);sid=N(t,at('sid').outputs['Fac']);age=N(t,at('age').outputs['Fac'])
    r=(x*x+y*y).sqrt()*2;n=t.noise(t.vec(x+sid*7.3,y+sid*3.1,age*.6+sid),4.5,6.,.72,.5);al=(1-(r+(n-.5)*1.3).ss(.15,.92))*n.ss(.36,.72)*(1-age)**1.2*age.ss(0.,.05)*.62
    d=t.node('ShaderNodeBsdfDiffuse',Color=(.70,.79,.86,1));tl=t.node('ShaderNodeBsdfTranslucent',Color=(.75,.84,.9,1));mx=t.node('ShaderNodeMixShader',i0=.5,i1=d.outputs[0],i2=tl.outputs[0]);tr=t.node('ShaderNodeBsdfTransparent');m2=t.node('ShaderNodeMixShader',i0=al.clamp(),i1=tr.outputs[0],i2=mx.outputs[0]);t.t.links.new(m2.outputs[0],o.inputs[0]);m.surface_render_method='BLENDED'
def fx(take,P):
    fx_mats();p=P['SM'];F=p['F'];ts=F/FPS;xs=lambda t:np.interp(t,ts,p['x']);r=rng(77)
    if take=='A':
        def cont(n,sz,kind,mat,v,life):
            t0=r.uniform(-1.5,8,n);sg=r.choice([-1,1],n);u=r.beta(1.2,3,n)*9;x=xs(np.clip(t0,0,8))+np.minimum(t0,0)*2.6+10.3-u;y=sg*(3.9*(1-np.clip((10.3-u+.3)/10.9,0,1)**3)+.15+r.uniform(0,.3,n))
            pulse=.45+.55*np.clip(np.sin(t0*2.1),0,1);V=np.stack([2.0+r.normal(0,.5,n),sg*(v*.8*r.uniform(.4,1.2,n)),v*pulse*r.uniform(.5,1.4,n)],-1)*np.r_[1,1,1]
            ballistic('bow_'+kind,np.stack([x,y,np.full(n,.15)],-1),V,t0,r.uniform(.6,1.,n)*life,sz*r.lognormal(0,.45,n),kind,mat)
        cont(9000,.014,'drop','drop',2.3,1.3);cont(260,.8,'sprite','spray',1.5,1.1)
    else:
        ti=IMPACT/FPS
        def bur(nm,n,t0,sp,up,sz,kind,mat,life,spread=1.,drag=.35):
            sg=r.choice([-1,1],n,p=[.62,.38]);u=r.beta(1.1,2.4,n)*5.5;x=xs(t0)+10.4-u;y=sg*(3.9*(1-np.clip((10.4-u+.3)/10.9,0,1)**3)+.1+r.uniform(0,.5,n))
            a=r.uniform(.15,1.25,n);m_=np.minimum(r.gamma(2.6,.38,n),1.75);V=np.stack([r.normal(1.2,1.5,n)*spread+m_*.8,sg*sp*np.cos(a)*m_*spread,up*np.sin(a)*m_+.6],-1)
            return ballistic(nm,np.stack([x,y,r.uniform(-.1,.35,n)],-1),V,t0,r.uniform(.55,1.,n)*life,np.minimum(sz*r.lognormal(0,.5,n),.030 if kind=='drop' else 9),kind,mat,drag=drag)
        bur('sp1',22000,ti+np.abs(r.normal(0,.13,22000)),5.0,9.6,.019,'drop','drop',2.3)
        bur('sp1s',700,ti+np.abs(r.normal(0,.14,700)),3.5,7.4,1.35,'sprite','spray',1.5,.8,1.4)
        t2=ti+.25+r.choice([.0,.45,.95,1.5,2.05,2.7,3.6],11000,p=[.24,.22,.18,.14,.10,.07,.05])+np.abs(r.normal(0,.11,11000));bur('sp2',11000,t2,2.7,5.0,.015,'drop','drop',1.8)
        t3=ti+.25+r.choice([.0,.45,.95,1.5,2.05,2.7,3.6],420)+np.abs(r.normal(0,.14,420));bur('sp2s',420,t3,1.9,3.6,.95,'sprite','spray',1.4,.8,1.4)
        t4=ti+r.choice([.0,.03,.47,.97],230,p=[.45,.25,.18,.12])+np.abs(r.normal(0,.05,230));bur('chips',230,t4,4.6,8.2,.26,'chip','trim_dry',2.6,1.1,.2)
        # chapoteo pequeno al avanzar
        n=2200;t0=r.uniform(6.5,ti,n);sg=r.choice([-1,1],n);u=r.beta(1.2,3,n)*7;x=xs(np.maximum(t0,8))+10.3-u;y=sg*(3.9*(1-np.clip((10.3-u+.3)/10.9,0,1)**3)+.2);ballistic('bow',np.stack([x,y,np.full(n,.05)],-1),np.stack([1.4+0*x,sg*r.uniform(.2,1.2,n),r.uniform(.4,1.7,n)],-1),t0,np.full(n,.8),.010*r.lognormal(0,.4,n),'drop','drop')

# ---------- camara ----------
def camera(take,P,md):
    c=CFG[take];F=np.arange(c['f0']-1,c['f1']+1);t=F/FPS;sm=P['SM'];sx=np.interp(t,sm['F']/FPS,sm['x'])
    if take=='A':  # posiciones relativas a la Santa Maria
        K=[(0,(58,-118,1.35),(13,0,-2.),30),(1.2,(48,-90,1.25),(3,6,2.6),30),(2.6,(33,-62,1.5),(-2,8,6.),30),(4.0,(19,-43,3.2),(1,6,8.),30),(5.3,(16,-34,8.5),(1,2,8.6),29),(6.5,(20,-24,12.5),(0,0,9.2),28),(7.15,(21.5,-21.5,12.4),(0,1,10.5),28)]
        ship_rel=1.
        K+=[(7.75,(22.4,-20.6,10.6),(-1.5,3.5,15.2),28),(8.1,(22.6,-20.2,10.2),(-2,4,16.),28)]
        sxr=sx
    else:
        K=[(7.9,(23.5,-25.,8.2),(-6,3.5,14.8),28),(8.3,(23.8,-23.6,7.6),(-5.5,3,14.2),28),(9.2,(25.,-16.5,4.6),(0,-.5,7.0),27),(10.1,(25.2,-10.6,2.7),(6.4,-1.8,2.9),25),(11.0,(24.2,-8.8,2.15),(8.6,-1.6,2.2),24),
           (12.0,(23.4,-13.2,2.4),(7.2,-.8,3.6),25),(13.4,(23.0,-19.5,3.2),(4.8,0,6.0),28),(15.0,(25.,-24.5,4.6),(2.4,.6,8.0),30),(16.6,(29.5,-29.5,7.4),(.6,1.6,8.6),33),(18.2,(33,-33.,10.2),(.5,2.6,7.4),42),(19.4,(34.4,-34.4,11.3),(.8,3.0,6.9),45),(20.2,(34.6,-34.6,11.5),(.8,3.0,6.9),45)]
        sxr=0*sx
    tk=np.array([k[0] for k in K]);pos=PchipInterpolator(tk,np.array([k[1] for k in K]))(np.clip(t,tk[0],tk[-1]));tg=PchipInterpolator(tk,np.array([k[2] for k in K]))(np.clip(t,tk[0],tk[-1]));ln=PchipInterpolator(tk,np.array([k[3] for k in K],float))(np.clip(t,tk[0],tk[-1]))
    pos,tg=gaussian_filter1d(pos,7,axis=0,mode='nearest'),gaussian_filter1d(tg,6 if take=='A' else 5,axis=0,mode='nearest');pos[:,0]+=sxr;tg[:,0]+=sxr
    amp=1. if take=='A' else 1-.85*sst(18.4,19.6,t)
    for a in range(3): pos[:,a]+=.07*snoise(t,a+1,.35)*amp
    cam=bpy.data.cameras.new('Cam');o=link(bpy.data.objects.new('Cam',cam));bpy.context.scene.camera=o;cam.sensor_fit='HORIZONTAL';cam.sensor_width=20.25;cam.clip_end=6000;cam.clip_start=.08
    rot=[];prev=None
    for i in range(len(F)):
        q=(Vector(tg[i])-Vector(pos[i])).to_track_quat('-Z','Y');e=q.to_euler('XYZ',prev) if prev else q.to_euler();prev=e;rot.append(tuple(e))
    rot=np.array(rot);yaw=rot[:,2].copy()
    for a,s in enumerate((.0032,.0024,.0032)): rot[:,a]+=s*snoise(t,a+11,.45)*amp
    if take=='B':
        a=t-IMPACT/FPS;e=np.where(a>=0,np.exp(-np.clip(a,0,None)*1.9),0)+.28*np.where(a>.4,np.exp(-np.clip(a-.45,0,None)*2.5),0)+.22*np.where(a>.95,np.exp(-np.clip(a-.95,0,None)*2.6),0)
        for k,s in enumerate((.021,.012,.017)): rot[:,k]+=s*e*(np.sin(2*np.pi*(6.1+k)*a+k)+.6*np.sin(2*np.pi*(9.7-k)*a+2*k))
        pos[:,2]+=.10*e*np.sin(2*np.pi*5.2*a);pos[:,1]+=.07*e*np.sin(2*np.pi*6.6*a+1)
    o.rotation_mode='XYZ';foc=np.linalg.norm(tg-pos,axis=1)
    if take=='A': foc=np.where(t>7.2,np.interp(t,[7.2,8],[30,60]),foc)
    else: foc=np.interp(t,[7.9,8.4,9.1,10,11,12,13.4,15,16.6,18.2,20],[60,60,22,15.5,13.5,16.5,22,29,38,45,48])
    for i,f in enumerate(F):
        o.location=pos[i];o.rotation_euler=rot[i];cam.lens=ln[i]*.5625*1.02;cam.dof.focus_distance=max(foc[i],3.)
        o.keyframe_insert('location',frame=int(f));o.keyframe_insert('rotation_euler',frame=int(f));cam.keyframe_insert('lens',frame=int(f));cam.dof.keyframe_insert('focus_distance',frame=int(f))
    cam.dof.use_dof=True;cam.dof.aperture_fstop=.26;cam.dof.aperture_blades=7
    return F,pos,yaw

def build(take,quality=True,ocean_res=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    except Exception as e: print(e)
    sc=bpy.context.scene;sc.render.fps=24;sc.frame_start,sc.frame_end=CFG[take]['f0'],CFG[take]['f1']-1
    res=ocean_res or (22 if quality else 16)
    c=bpy.data.collections.new('Ships');sc.collection.children.link(c);mats.build()
    m=bpy.data.materials['trim'].copy();m.name='trim_dry'
    P=paths(take);probe(take,P,12);S={}
    for k,p in P.items():
        S[k]=ship.build(k,c,p['kind'],belly=1. if take=='A' else .55,light_mul=1.)
        animate_ship(S[k],p,take);cloth(S[k],p,take,k)
    F=P['SM']['F'];md=sky(take,F);coast();ck=camera(take,P,md);sea(take,S,P,ck,res,quality)
    if take=='B': reef()
    fx(take,P);fog(take);settings(quality);return S,P
def settings(q,samples=None):
    s=bpy.context.scene;r=s.render;r.engine='BLENDER_EEVEE';r.resolution_x,r.resolution_y=1080,1920;e=s.eevee
    e.taa_render_samples=samples or 64;e.use_raytracing=True;e.ray_tracing_options.resolution_scale='1' if q else '2';e.use_volumetric_shadows=True;e.volumetric_tile_size='4' if q else '8';e.volumetric_samples=96 if q else 48;e.volumetric_start=.5;e.volumetric_end=420.;e.volumetric_sample_distribution=.85
    e.use_shadows=True;e.shadow_ray_count=1;e.shadow_step_count=6;e.use_overscan=True;e.overscan_size=4
    r.use_motion_blur=True;r.motion_blur_shutter=.28 if s.frame_start<192 else .42;e.motion_blur_steps=1;e.clamp_surface_indirect=6.;e.clamp_surface_direct=14.
    r.film_transparent=False;s.view_settings.view_transform='AgX';e.shadow_pool_size='1024'
