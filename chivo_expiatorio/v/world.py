"Desierto, cielo, niebla, tiendas, tabernaculo, gente, fuego y humo"
from lib import *
import robe
# ---------- ruido
def _h(i,j,s): 
    n=np.sin(i*127.1+j*311.7+s*74.7)*43758.5453; return n-np.floor(n)
def vn(x,y,s=0):
    x,y=np.asarray(x,float),np.asarray(y,float); i,j=np.floor(x),np.floor(y); u,v=x-i,y-j; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10)
    return (_h(i,j,s)*(1-u)+_h(i+1,j,s)*u)*(1-v)+(_h(i,j+1,s)*(1-u)+_h(i+1,j+1,s)*u)*v
def fbm(x,y,o=4,s=0,g=.5):
    a=1.;t=0;w=0
    for k in range(o): t=t+a*vn(x*2**k+k*17.3,y*2**k+k*9.1,s+k); w+=a; a*=g
    return t/w
def dunes(x,y,amp=9.,s=0,flat=14.,L=70.,c=(0,0)):
    "crestas de duna con cara suave y cara empinada; llano cerca de c"
    wx=x+18*fbm(x/60,y/60,3,s+3); wy=y+14*fbm(x/55+4,y/55,3,s+5); p=(wx*.35+wy)/L+.8*fbm(wx/90,wy/90,2,s+7); f=p-np.floor(p); r=np.where(f<.72,ss(0,1,f/.72),1-ss(0,1,(f-.72)/.28)); m=fbm(wx/80,wy/110,3,s+9)
    d=np.hypot(x-c[0],y-c[1]); k=ss(flat,flat*6,d); return amp*k*(r*(.35+m)+.5*m-.3)+.55*ss(3,20,d)*(fbm(x/9,y/9,3,s+1)-.5)+.10*(fbm(x/1.7,y/1.7,2,s+2)-.5)
def terrain(h,mat,c=(0,0),R=900.,r0=.25,nr=230,na=420,hole=None):
    "malla polar: fina cerca de c, gruesa lejos"
    r=np.r_[0,np.geomspace(r0,R,nr)]; a=np.linspace(0,2*np.pi,na,endpoint=False); X=c[0]+r[:,None]*np.cos(a); Y=c[1]+r[:,None]*np.sin(a); Z=h(X,Y); i=np.arange(nr)[:,None]*na+np.arange(na); j=np.arange(nr)[:,None]*na+(np.arange(na)+1)%na
    F=np.stack([i,j,j+na,i+na],-1).reshape(-1,4); return mesh('suelo',np.stack([X,Y,Z],-1).reshape(-1,3),F,mat,True)
def grid(h,mat,x0,x1,y0,y1,nx,ny):
    X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny)); i=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)); return mesh('suelo',np.stack([X,Y,h(X,Y)],-1).reshape(-1,3),np.stack([i,i+1,i+nx+1,i+nx],-1).reshape(-1,4),mat,True)
def sand(col=(.52,.30,.145),dark=.75,ripple=1.,rough=1.):
    "arena: textura PBR + ondas de viento en relieve + manchas"
    q=M('arena'); P=q.n('ShaderNodeNewGeometry').outputs['Position']; mp=lambda k:q.n('ShaderNodeMapping',ins={'Vector':P,'Scale':(k,)*3}).outputs[0]
    A1=q.img(A('tex/Ground080_Color.jpg'),mp(.55),'REPEAT').outputs[0]; g=q.n('ShaderNodeRGBToBW',ins={0:A1}).outputs[0]; g=q.math('MULTIPLY',g,.75/lum('Ground080')); big=q.noise(P,.35,5.,.6); fine=q.noise(P,9.,3.,.6)
    g=q.math('MULTIPLY',q.math('ADD',g,.25),q.math('ADD',.55,q.math('ADD',q.math('MULTIPLY',big,.6),q.math('MULTIPLY',fine,.3)))); c=q.mix(1.,q.n('ShaderNodeCombineColor',ins={0:g,1:g,2:g}).outputs[0],col,'MULTIPLY')
    wv=q.n('ShaderNodeTexWave',ins={'Vector':q.n('ShaderNodeMapping',ins={'Vector':P,'Rotation':(0,0,.5)}).outputs[0],'Scale':1.6,'Distortion':5.5,'Detail':2.5,'Detail Scale':.55},bands_direction='Y',wave_profile='SIN').outputs[1]
    H=q.math('ADD',q.math('MULTIPLY',wv,.55*ripple),q.math('ADD',q.math('MULTIPLY',q.img(A('tex/Ground080_Displacement.jpg'),mp(.55),'REPEAT','Non-Color').outputs[0],.5),q.math('MULTIPLY',fine,.22)))
    dist=q.n('ShaderNodeCameraData').outputs['View Distance']; st=q.math('DIVIDE',.75,q.math('ADD',1.,q.math('MULTIPLY',dist,.035)))
    c=q.mix(q.math('MULTIPLY',wv,.22),c,q.mix(1.,c,(dark,dark*.93,dark*.88),'MULTIPLY')); b=q.bsdf(Base_Color=c,Roughness=.95*rough,Normal=q.bump(H,st,.045),Specular_IOR_Level=.2); q.b=b; q.c=c; q.P=P; return q
# ---------- cielo + niebla
class Sky:
    def __init__(s,sun=(-.35,1.,.07),top=(.0045,.014,.042),mid=(.035,.055,.11),hor=(.42,.19,.075),glow=(1.5,.62,.19),k=1.,stars=.6,cloud=.7,wide=5.,fogk=.8):
        s.sun=np.array(sun,float)/np.linalg.norm(sun); s.hor=np.array(hor)*k; s.glow=np.array(glow)*k; s.fogk=fogk; s.wide=wide
        w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; q=M.__new__(M); q.t=w.node_tree; bg=q.t.nodes['Background']
        d=q.n('ShaderNodeTexCoord').outputs['Generated']; z=q.n('ShaderNodeSeparateXYZ',ins={0:d}).outputs[2]; za=q.math('MAXIMUM',z,0.)
        c=q.ramp(za,(0,tuple(s.hor)),(.10,tuple(lerp(s.hor,np.array(mid)*k,.55))),(.28,tuple(np.array(mid)*k)),(.75,tuple(np.array(top)*k)))
        dt=q.n('ShaderNodeVectorMath',operation='DOT_PRODUCT',ins={0:d,1:tuple(s.sun)}).outputs['Value']; dp=q.math('MAXIMUM',dt,0.); g1=q.math('POWER',dp,wide*1.); g2=q.math('POWER',dp,60.); fall=q.math('POWER',2.718,q.math('MULTIPLY',za,-3.2))
        gl=q.math('ADD',q.math('MULTIPLY',q.math('MULTIPLY',g1,fall),.45),q.math('MULTIPLY',g2,.55)); c=q.mix(1.,c,q.mix(gl,(0,0,0),tuple(s.glow)),'ADD')
        # nubes finas estiradas, iluminadas desde abajo cerca del sol
        dv=q.n('ShaderNodeVectorMath',operation='SCALE',ins={0:d}); q.set(dv.inputs['Scale'],q.math('DIVIDE',1.,q.math('ADD',za,.09))); mp=q.n('ShaderNodeMapping',ins={'Vector':dv.outputs[0],'Scale':(.42,.95,0.),'Rotation':(0,0,.35)}).outputs[0]; s.cw=q.driver(0.)
        n=q.noise(mp,1.1,7.,.56,'4D',s.cw); cm=q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:n,1:.47,2:.74}).outputs[0]; cm=q.math('MULTIPLY',cm,q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:za,1:.015,2:.10}).outputs[0]); cc=q.mix(q.math('MINIMUM',q.math('ADD',q.math('MULTIPLY',g1,1.0),.06),1.),tuple(np.array(mid)*k*1.5),tuple(s.glow*np.array((.95,.72,.62)))); c=q.mix(q.math('MULTIPLY',cm,cloud),c,cc)
        if stars:
            st=q.n('ShaderNodeTexVoronoi',ins={'Vector':d,'Scale':150.}); sd=q.math('LESS_THAN',st.outputs['Distance'],.05); sb=q.math('MULTIPLY',sd,q.math('POWER',q.n('ShaderNodeSeparateColor',ins={0:st.outputs['Color']}).outputs[0],5.)); sb=q.math('MULTIPLY',sb,q.math('MULTIPLY',q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:za,1:.15,2:.6}).outputs[0],3.*stars)); c=q.mix(1.,c,q.n('ShaderNodeCombineColor',ins={0:sb,1:sb,2:sb}).outputs[0],'ADD')
        q.set(bg.inputs[0],c); HAND.append(lambda t:setattr(s.cw,'default_value',t*.02))
    def sunlight(s,energy=4.,col=(1.,.62,.32),angle=.03,lift=0.):
        d=s.sun+np.array((0,0,lift)); return light('SUN',tuple(d*50),energy,col,angle,(0,0,0))
def fogify(sky,dens=.006,zf=25.,skip=()):
    "mezcla cada material con el color del horizonte segun la distancia (niebla y polvo)"
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith(('nf_',)+tuple(skip)): continue
        q=M.__new__(M); q.m=m; q.t=m.node_tree; o=next((n for n in q.t.nodes if n.type=='OUTPUT_MATERIAL'),None)
        if o is None or not o.inputs[0].links: continue
        src=o.inputs[0].links[0].from_socket; g=q.n('ShaderNodeNewGeometry'); vd=q.n('ShaderNodeVectorMath',operation='SCALE',ins={0:g.outputs['Incoming']}); vd.inputs['Scale'].default_value=-1
        dp=q.math('MAXIMUM',q.n('ShaderNodeVectorMath',operation='DOT_PRODUCT',ins={0:vd.outputs[0],1:tuple(sky.sun)}).outputs['Value'],0.); gl=q.math('MULTIPLY',q.math('POWER',dp,float(sky.wide)),.42); col=q.mix(1.,tuple(sky.hor*sky.fogk),q.mix(gl,(0,0,0),tuple(sky.glow*sky.fogk)),'ADD')
        z=q.math('MAXIMUM',q.n('ShaderNodeSeparateXYZ',ins={0:g.outputs['Position']}).outputs[2],0.); di=q.math('MULTIPLY',q.n('ShaderNodeCameraData').outputs['View Distance'],q.math('MULTIPLY',q.math('POWER',2.718,q.math('MULTIPLY',z,-1./zf)),-dens)); f=q.math('SUBTRACT',1.,q.math('POWER',2.718,di))
        lp=q.n('ShaderNodeLightPath').outputs['Is Camera Ray']; e=q.n('ShaderNodeEmission',ins={'Color':col}); mx=q.n('ShaderNodeMixShader'); q.set(mx.inputs[0],q.math('MULTIPLY',f,1.)); q.t.links.new(src,mx.inputs[1]); q.t.links.new(e.outputs[0],mx.inputs[2]); q.t.links.new(mx.outputs[0],o.inputs[0])
# ---------- repartir modelos
def scatter(name,pts,hs,rots,ground=None,sink=.0):
    "pts: (x,y); hs: alturas. Copias enlazadas de un modelo de Poly Haven"
    e=gltf(name,h=1.); src=[o for o in bpy.data.objects if o.type=='MESH' and _root(o) is e]; bpy.context.view_layer.update()
    for o in src:
        n=sum(len(p.vertices)-2 for p in o.data.polygons); mx=(16000 if max(hs)>.3 else 5000)//max(1,len(src))
        if n>mx*1.3 and 'shrub' not in name and 'bush' not in name:
            m=o.modifiers.new('d','DECIMATE'); m.ratio=mx/n; d=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=d
        for m in o.data.materials:
            if m.surface_render_method=='BLENDED': m.surface_render_method='DITHERED'
    W=[(o.data,(e.matrix_world.inverted()@o.matrix_world).copy()) for o in src]; k=e.scale[0]
    for (x,y),h,r in zip(pts,hs,rots):
        z=ground(x,y) if ground else 0.; m=Matrix.Translation((x,y,float(z)-sink*h))@Matrix.Rotation(r,4,'Z')@Matrix.Scale(k*h,4)
        for d,w in W: o=link(bpy.data.objects.new(name,d)); o.matrix_world=m@w
    for o in src: o.hide_render=True
def _root(o):
    while o.parent: o=o.parent
    return o
def cloth(name,col,scale=2.,tex='Fabric030',rough=.95,trans=0.,**k):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=tx(tex,scale,col=tuple(col),rough=rough,**k); m.name=name
    if trans:
        q=M.__new__(M); q.m=m; q.t=m.node_tree; o=next(n for n in q.t.nodes if n.type=='OUTPUT_MATERIAL'); src=o.inputs[0].links[0].from_socket; tr=q.n('ShaderNodeBsdfTranslucent',ins={0:tuple(col)}); mx=q.n('ShaderNodeMixShader',ins={0:trans}); q.t.links.new(src,mx.inputs[1]); q.t.links.new(tr.outputs[0],mx.inputs[2]); q.t.links.new(mx.outputs[0],o.inputs[0])
    return m
# ---------- tiendas
TC=[(.085,.055,.036),(.24,.165,.10),(.05,.036,.028),(.34,.25,.16),(.15,.075,.045)]
def tentmesh(seed=0,L=6.4,W=4.2,H=2.35,E=1.35,lit=True,nu=61,nv=33):
    "tienda beduina: cumbrera sobre tres palos, faldones con comba, frente abierto con luz dentro"
    r=np.random.default_rng(seed); L*=r.uniform(.85,1.2); W*=r.uniform(.9,1.15); u=np.linspace(-1,1,nu); v=np.linspace(-1,1,nv); U,V=np.meshgrid(u,v); poles=np.array((-.86,0,.86))*1.; dp=np.min([np.abs(U-p) for p in poles],0)
    ridge=H-(.55*dp)**1.1*.62; ed=np.abs(V); z=ridge*(1-ed)+E*ed-.42*np.sin(np.pi*ed)*(.55+.5*dp); z-=.35*ss(.86,1.,np.abs(U)); z+=.05*np.sin(U*9+seed)*np.sin(V*5+seed)+.03*np.sin(U*23+V*7); X=U*L/2*(1+.04*np.cos(V*2)); Y=V*W/2*(1+.05*np.sin(U*4+seed))
    g=lambda a:a.reshape(-1); P=np.stack([g(X),g(Y),g(z)],-1); i=(np.arange(nv-1)[:,None]*nu+np.arange(nu-1)); F=np.stack([i,i+1,i+nu+1,i+nu],-1).reshape(-1,4).tolist(); mi=[0]*len(F); G_=Geo(); G_.add(P,F); fd=lambda s:.05*np.sin(s*19+seed)+.03*np.sin(s*41)
    def wall(xs,ys,zt,nx_,ny_,m=0,open_=None):
        n=len(xs); k=7; t=np.linspace(0,1,k)[:,None]; f=fd(np.linspace(0,3,n)); Pw=np.stack([(xs+nx_*(f*t*1.6+.18*t)),(ys+ny_*(f*t*1.6+.18*t)),zt*(1-t)+0*t],-1); j=(np.arange(k-1)[:,None]*n+np.arange(n-1)); Fw=np.stack([j,j+1,j+n+1,j+n],-1)
        if open_ is not None: Fw=Fw[:,open_]
        Fw=Fw.reshape(-1,4); G_.add(Pw.reshape(-1,3),Fw.tolist()); mi.extend([m]*len(Fw))
    wall(X[-1],Y[-1],z[-1],0,1); wall(X[:,0],Y[:,0],z[:,0],-1,0); wall(X[:,-1],Y[:,-1],z[:,-1],1,0); us=(u[:-1]+u[1:])/2; wall(X[0],Y[0],z[0],0,-1,0,np.abs(us-.1)>.42)
    n0=len(G_.f); 
    for p in poles:
        for y,h in((0,H*.99),(-W*.5,E),(W*.5,E)): G_.tube((p*L/2,y,0),(p*L/2,y,h+.12),.045,.035,6)
    for p in(-.95,-.3,.35,.95):
        for s in(-1,1): G_.tube((p*L/2,s*W/2,E*.93),(p*L/2*1.25,s*(W/2+1.5),0.02),.012,.012,4,False)
    mi+=[1]*(len(G_.f)-n0); n0=len(G_.f); G_.add([(-L*.44,W*.3,.05),(L*.44,W*.3,.05),(L*.44,W*.3,1.3),(-L*.44,W*.3,1.3)],[(0,1,2,3)]); mi+=[2]
    return np.vstack(G_.v),G_.f,mi
def tents(pos,ground=None,seed=0,lit=.6,k=6):
    "pos: lista (x,y,giro). Mallas enlazadas"
    r=np.random.default_rng(seed); V=[]; wood=bpy.data.materials.get('palo') or pbr('palo',(.09,.055,.03),.9)
    for i in range(k):
        v,f,mi=tentmesh(seed+i); c=TC[i%len(TC)]; q=M('luz_t%d'%i); g=q.coord('Generated') ; q.emit((1.,.42,.12),q.math('MULTIPLY',q.noise(q.coord('Object'),1.6,2.),(1.6 if i%k<k*lit else .10)))
        o=mesh('tienda',v,f,cloth('lona%d'%(i%len(TC)),c,1.1,'Fabric026',trans=.12),True); o.data.materials.append(wood); o.data.materials.append(q.m); o.data.polygons.foreach_set('material_index',mi); o.hide_render=True; V.append(o.data)
    for x,y,a in pos: o=link(bpy.data.objects.new('tienda',V[r.integers(k)])); o.location=(x,y,float(ground(x,y)) if ground else 0); o.rotation_euler=(0,0,a); o.scale=(r.uniform(.85,1.15),)*3
def camp(n=320,r0=34,r1=170,seed=1,face=(0,0)):
    "tiendas en grupos alrededor del santuario"
    r=np.random.default_rng(seed); P=[]
    while len(P)<n:
        a=r.uniform(0,2*np.pi); d=r0+(r1-r0)*r.random()**.75; x,y=d*math.cos(a)*1.0,d*math.sin(a)
        if abs(x)<r0*1.05 and abs(y)<r0*1.0: continue
        if fbm(x/16,y/16,2,seed)<.36 or any((x-p[0])**2+(y-p[1])**2<7.6**2 for p in P): continue
        P.append((x,y,math.atan2(y,x)+math.pi/2+r.normal(0,.35)+math.pi))
    return P
# ---------- tabernaculo
def folds(p0,p1,h,mat,n=None,amp=.07,z0=0.,seed=0,freq=9.,name='cortina',nz=9,parent=None):
    "cortina con pliegues entre dos puntos; devuelve objeto y funcion de onda"
    p0,p1=np.array(p0,float),np.array(p1,float); L=np.linalg.norm(p1-p0); n=n or max(8,int(L*22)); u=np.linspace(0,1,n); w=np.linspace(0,1,nz); U,W_=np.meshgrid(u,w); d=(p1-p0)/L; nn=np.array((-d[1],d[0]))
    def P(t=0.,wind=0.,cl=1.):
        x=U*L*cl; f=amp*(np.sin(x/cl*freq+seed)+.5*np.sin(x/cl*freq*2.3+1.3+seed))*(.55+.6*(1-W_))/max(cl,.35)**.5+wind*(1-W_)*np.sin(x*1.1-t*2.2+seed)*.12; zz=z0+W_*h-.05*(W_>.99)*np.abs(np.sin(x/cl*2.2)); return np.stack([p0[0]+d[0]*x+nn[0]*f,p0[1]+d[1]*x+nn[1]*f,zz],-1).reshape(-1,3)
    i=(np.arange(nz-1)[:,None]*n+np.arange(n-1)); o=mesh(name,P(),np.stack([i,i+1,i+n+1,i+n],-1).reshape(-1,4),mat,True,parent=parent)
    def set_(t=0.,wind=1.,cl=1.): o.data.vertices.foreach_set('co',P(t,wind,cl).astype(np.float32).ravel()); o.data.update()
    return o,set_
def tabernacle(ground=None,X=11.5,Y=23.,h=2.35,glow_=1.,entrance=True,lightin=True):
    "atrio de cortinas de lino (entrada en -Y) y la tienda del santuario al fondo"
    lin=cloth('lino',(.62,.55,.43),8.,'Fabric030',trans=.35); g=Geo(); g2=Geo(); S_=[]
    def side(a,b,gap=None):
        a,b=np.array(a,float),np.array(b,float); n=int(round(np.linalg.norm(b-a)/2.3)); 
        for i in range(n+1):
            p=a+(b-a)*i/n
            if gap and gap[0]<p[0]<gap[1] and abs(p[0])<gap[1]-.5: continue
            g.tube((*p,0),(*p,h+.12),.07,.06,10); g2.lathe([(.001,h+.12),(.10,h+.13),(.11,h+.18),(.07,h+.23),(.001,h+.24)],(*p,0),10); g2.lathe([(.16,0),(.16,.10),(.08,.16)],(*p,0),10)
        for i in range(n):
            p,r=a+(b-a)*i/n,a+(b-a)*(i+1)/n
            if gap and gap[0]<(p[0]+r[0])/2<gap[1]: continue
            S_.append(folds(p,r,h,lin,seed=i*1.7+a[0],n=44,nz=6)[1])
    side((-X,-Y),(X,-Y),(-4.7,4.7) if entrance else None); side((X,-Y),(X,Y)); side((X,Y),(-X,Y)); side((-X,Y),(-X,-Y)); g.obj('postes',pbr('bronce_p',(.23,.13,.06),.45,.6),True); g2.obj('capiteles',pbr('plata',(.62,.56,.45),.35,.9),True)
    if entrance:
        for i,c in enumerate(((.05,.07,.26),(.20,.035,.16),(.34,.03,.03),(.55,.47,.35))):
            for sg in(-1,1): folds((sg*(1.35+i*.85),-Y),(sg*(1.35+(i+1)*.85),-Y),h,cloth('velo%d'%i,c,2.,'Fabric030',trans=.25),n=30,seed=i)
    # tienda del santuario: cubiertas sobre armazon
    sx,sy0,sy1,H=2.6,3.5,17.5,4.7; ny,na=60,44; prof=[]
    a=np.linspace(-1,1,na); xx=np.where(np.abs(a)<.42,a/.42*sx,np.sign(a)*(sx+(np.abs(a)-.42)/.58*1.15)); zz=np.where(np.abs(a)<.42,H-.10*np.cos(a*7),H*(1-((np.abs(a)-.42)/.58))**.92); yy=np.linspace(sy0,sy1,ny); X_,Yy=np.meshgrid(xx,yy); Z_=np.tile(zz,(ny,1))+.06*np.sin(Yy*2.1)*np.cos(X_*2)-.07*np.abs(np.sin(Yy*np.pi/2.0)); X_=X_+.05*np.sin(Yy*7+X_)*(np.abs(X_)>sx)
    i=(np.arange(ny-1)[:,None]*na+np.arange(na-1)); mesh('cubierta',np.stack([X_,Yy,np.maximum(Z_,0.02)],-1).reshape(-1,3),np.stack([i,i+1,i+na+1,i+na],-1).reshape(-1,4),cloth('pieles',(.115,.060,.036),.7,'Leather037'),True)
    folds((-sx,sy1),(sx,sy1),H,cloth('lona2',TC[2],1.1,'Fabric026'),n=80); k=5; gd=pbr('oro',(.75,.48,.16),.28,1.); gg=Geo()
    for j in range(k): gg.tube((-sx+j*2*sx/(k-1),sy0-.15,0),(-sx+j*2*sx/(k-1),sy0-.15,H-.1),.11,.10,14)
    gg.obj('columnas',gd,True); cl=[(.05,.07,.26),(.20,.035,.16),(.34,.03,.03)]
    for j in range(12): folds((-sx+j*2*sx/12,sy0),(-sx+(j+1)*2*sx/12,sy0),H-.15,cloth('velo%d'%(j%3),cl[j%3],2.,'Fabric030',trans=.35),n=16,seed=j)
    # altar y fuente de bronce
    b=Geo(); b.box((0,-9,.75),(2.3,2.3,1.5)); [b.box((sx_*1.1,-9+sy_*1.1,1.6),(.22,.22,.3)) for sx_ in(-1,1) for sy_ in(-1,1)]; b.lathe([(.5,0),(.18,.3),(.18,.7),(.75,1.0),(.8,1.12),(.7,1.1),(.1,1.0)],(0,-1.5,0),24); b.obj('altar',pbr('bronce',(.28,.15,.06),.42,.8),True,.02)
    if lightin: light('POINT',(0,6.5,2.2),500*glow_,(1,.55,.2),.4); light('POINT',(0,2.2,2.4),380*glow_,(1,.52,.2),.4)
    return S_
# ---------- gente
_H={}
def _robe(sex,seed,h,k,veil,lod): 
    key=(sex,seed,h,k,veil,lod)
    if key not in _H: _H[key]=robe.Human(sex,seed,h,k,veil,lod=lod)
    return _H[key]
SKIN=(.20,.105,.06)
class Person:
    "tunica y manto; mira a -Y. pose=diccionario de robe"
    def __init__(s,sex='m',seed=0,h=1.72,robe_=(.35,.24,.15),veil=(.45,.36,.25),lod=0,k=1.,turban=None,skin=SKIN,mats=None):
        s.H=_robe(sex,seed,h,k,veil is not None,lod); s.o={}; s.seed=seed; m=mats or {}
        s.m={'body':m.get('body') or (bpy.data.materials.get('piel%s'%(skin,)) or pbr('piel%s'%(skin,),skin,.55,Subsurface_Weight=.05)),'robe':m.get('robe') or cloth('tun%s'%(robe_,),robe_,5.,'Fabric030' if min(robe_)>.5 else 'Fabric030'),'veil':m.get('veil') or (cloth('vel%s'%(veil,),veil,5.) if veil is not None else None)}
        s.e=empty(); s.tb=None
        if turban is not None:
            g=Geo()
            for i in range(5):
                a=np.linspace(0,2*np.pi,40); r=.098-.012*i+.004*np.sin(3*a+i); p=np.c_[r*np.cos(a),r*1.16*np.sin(a),.030*i+.018*np.sin(a+i*1.3)]
                for u,v in zip(p[:-1],p[1:]): g.tube(u,v,.024,.024,8,False)
            g.lathe([(1e-4,.165),(.05,.155),(.085,.12),(.10,.05)],n=24); s.tb=g.obj('turbante',cloth('turb%s'%(turban,),turban,6.,'Fabric030'),True,parent=s.e)
        s.set(robe.pose_stand())
    def set(s,pose,t=0.,wind=0.,loc=None,yaw=None,sway=0.):
        for k,(v,f,uv) in s.H.build(pose,t,wind,sway=sway).items():
            if k not in s.o: s.o[k]=mesh('g_'+k,v,f,s.m[k],True,np.asarray(uv)[np.asarray(f).ravel()],parent=s.e)
            else: s.o[k].data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o[k].data.update()
        M_=s.H.mats(pose); s.M=M_
        if s.tb: 
            m=M_[robe.BI['head']]; H=s.H; R=m[:3,:3]; p=R@np.array((0,H.hd[1]-.002,H.top-.082))+m[:3,3]; p=(p-np.array((0,0,H.zmin)))*H.sc*H.sl; X=Matrix.Identity(4)
            for a in range(3):
                for c in range(3): X[a][c]=R[a,c]
                X[a][3]=p[a]
            s.tb.matrix_local=X
        if loc is not None: s.e.location=loc
        if yaw is not None: s.e.rotation_euler=(0,0,yaw)
    def bone(s,b):
        i=robe.BI[b]; H=s.H; p=s.M[i][:3,:3]@H.head[i]+s.M[i][:3,3]; p=(p-np.array((0,0,H.zmin)))*H.sc*H.sl; a=s.e.rotation_euler[2]; return np.array((p[0]*math.cos(a)-p[1]*math.sin(a),p[0]*math.sin(a)+p[1]*math.cos(a),p[2]))+np.array(s.e.location)
    def reach(s,pose,side,target,x0=(-1.,.3,-.4),spread=0.):
        "lleva la muneca a un punto del mundo (IK numerica); devuelve pose"
        from scipy.optimize import minimize
        H=s.H; a=-s.e.rotation_euler[2]; q=np.array(target,float)-np.array(s.e.location); q=np.array((q[0]*math.cos(a)-q[1]*math.sin(a),q[0]*math.sin(a)+q[1]*math.cos(a),q[2]))/H.sc/H.sl+np.array((0,0,H.zmin)); BI,PAR=robe.BI,robe.PAR; ch=[]; i=BI['wrist.'+side]
        while i>=0: ch.append(i); i=PAR[i]
        ch=ch[::-1]; X,Y,Z,rot=robe.X,robe.Y,robe.Z,robe.rot; sg=1 if side=='L' else -1
        def ps(x): return {'upperarm01.'+side:rot(X,x[0])@rot(Y,sg*x[1]),'lowerarm01.'+side:rot(Y,sg*x[2])@rot(X,x[3])}
        def fk(x):
            P=dict(pose); P.update(ps(x)); m=None
            for i in ch:
                R=P.get(robe.B[i],np.eye(3)); h=H.head[i]; l=np.eye(4); l[:3,:3]=R; l[:3,3]=h-R@h
                if robe.B[i]=='root' and 'offset' in P: l[:3,3]+=P['offset']
                m=l if m is None else m@l
            return m[:3,:3]@H.head[ch[-1]]+m[:3,3]
        x0=np.array((*x0,-.3)[:4] if len(x0)<4 else x0,float); f_=lambda x:np.sum((fk(x)-q)**2)*60+.004*np.sum((x-x0)**2)+.4*np.sum(np.maximum(np.array((x[3]-.05,x[0]-.6,-2.6-x[0],abs(x[1])-1.2,-2.4-x[3])),0)**2); r=minimize(f_,x0,method='Nelder-Mead',options=dict(maxiter=500))
        if np.linalg.norm(fk(r.x)-q)>.02:
            for x_ in((-.6,.3,-.2,-.4),(-1.,.1,.3,-1.),(-.5,.6,-.6,-1.4),(-1.4,.2,0,-.3),(-.8,-.2,.5,-.7)):
                r_=minimize(f_,np.array(x_),method='Nelder-Mead',options=dict(maxiter=500)); r=r_ if r_.fun<r.fun-1e-3 else r
        P=dict(pose); P.update(ps(r.x)); return P,r.x,float(np.linalg.norm(fk(r.x)-q))
def crowd(pos,seed=0,k=6,ground=None,poses=None,dark=1.):
    "figuras enlazadas de fondo: (x,y,giro)"
    r=np.random.default_rng(seed); L=[]; RC=[(.20,.12,.07),(.34,.25,.15),(.12,.08,.06),(.28,.12,.07),(.10,.12,.17),(.40,.33,.24)]
    for i in range(k):
        p=(poses or [robe.pose_stand])[i%len(poses or [0])](); q=Person('mf'[i%2],seed+i,1.58+.05*(i%4),tuple(np.array(RC[i%6])*dark),tuple(np.array(RC[(i+3)%6])*dark),lod=1); q.set(p); L.append([o.data for o in q.o.values()])
        for o in q.o.values(): o.hide_render=True
    out=[]
    for x,y,a in pos:
        e=empty((x,y,float(ground(x,y)) if ground else 0)); e.rotation_euler=(0,0,a); e.scale=(r.uniform(.92,1.06),)*3; out.append(e)
        for d in L[r.integers(k)]: link(bpy.data.objects.new('gente',d),e)
    return out
_cl={}
def _clasp(a):
    "angulos de brazos para juntar las manos frente al pecho, con el torso inclinado"
    k=round(a,1)
    if k not in _cl:
        q=Person('m',0,1.7,(.1,.1,.1),(.1,.1,.1),lod=1); P=_bend(a); _cl[k]={}
        for sd,sg in(('L',1),('R',-1)): _,x,_e=q.reach(P,sd,(sg*.045,-.30-.10*a,1.17-.12*a),(-.6,.6,-.5,-1.3)); _cl[k][sd]=x
        for o in list(q.o.values())+[q.e]: bpy.data.objects.remove(o)
    return _cl[k]
def _bend(a):
    X,rot=robe.X,robe.rot; P=robe.pose_stand(); P['spine03']=rot(X,a*.35); P['spine01']=rot(X,a*.35); P['neck01']=rot(X,a*.5); P['head']=rot(X,a*.8); return P
def bowed(a=.5,**k):
    P=_bend(a); c=_clasp(a)
    for sd,sg in(('L',1),('R',-1)): x=c[sd]; P['upperarm01.'+sd]=robe.rot(robe.X,x[0])@robe.rot(robe.Y,sg*x[1]); P['lowerarm01.'+sd]=robe.rot(robe.Y,sg*x[2])@robe.rot(robe.X,x[3])
    P.update(k); return P
# ---------- fuego
def flame(loc,h=1.,w=.5,st=14.,seed=0,candle=False,cam=None,parent=None):
    "llama: placa que mira a la camara, forma y movimiento en el sombreador"
    q=M('nf_llama',True); uv=q.n('ShaderNodeUVMap').outputs[0]; s_=q.n('ShaderNodeSeparateXYZ',ins={0:uv}); u=q.math('SUBTRACT',q.math('MULTIPLY',s_.outputs[0],2.),1.); v=s_.outputs[1]; T=q.driver(); I=q.driver(1.)
    if candle:
        bx=q.math('MULTIPLY',q.math('SINE',q.math('ADD',q.math('MULTIPLY',T,5.1),q.math('MULTIPLY',v,3.))),q.math('MULTIPLY',v,.10)); x=q.math('SUBTRACT',u,bx); wd=q.ramp(v,(0,(.10,)*3),(.13,(.40,)*3),(.30,(.52,)*3),(.62,(.27,)*3),(.97,(0,)*3)); wd.node.color_ramp.interpolation='EASE'
        d=q.math('DIVIDE',q.math('ABSOLUTE',x),q.math('MAXIMUM',wd,.001)); a=q.math('SUBTRACT',1.,q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:d,1:.45,2:1.}).outputs[0]); c=q.ramp(v,(.0,(.05,.16,1.)),(.14,(.45,.24,.25)),(.30,(1.,.50,.14)),(.62,(1.,.72,.34)),(1.,(1.,.42,.08))); lo=q.n('ShaderNodeMapRange',ins={0:v,1:.0,2:.32,3:.12,4:1.}).outputs[0]; al=q.math('MULTIPLY',a,q.math('MULTIPLY',lo,.92)); core=q.math('ADD',.45,q.math('MULTIPLY',a,.9)); q.emit(c,q.math('MULTIPLY',q.math('MULTIPLY',core,st),I),q.math('MULTIPLY',al,q.math('MINIMUM',I,1.)))
    else:
        cv=q.n('ShaderNodeCombineXYZ',ins={0:q.math('MULTIPLY',u,1.25),1:q.math('SUBTRACT',q.math('MULTIPLY',v,1.7),q.math('MULTIPLY',T,2.1)),2:float(seed)}).outputs[0]; n=q.noise(cv,1.9,4.,.6,'4D',q.math('MULTIPLY',T,.7)); x=q.math('ADD',u,q.math('MULTIPLY',q.math('SUBTRACT',n,.5),q.math('MULTIPLY',v,1.6)))
        wd=q.math('MULTIPLY',.80,q.math('POWER',q.math('SUBTRACT',1.,v),.75)); b=q.math('SUBTRACT',1.,q.math('DIVIDE',q.math('ABSOLUTE',x),q.math('MAXIMUM',wd,.01))); f=q.math('ADD',b,q.math('MULTIPLY',q.math('SUBTRACT',n,.52),2.4)); f=q.math('MULTIPLY',f,q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:v,1:0.,2:.10}).outputs[0]); f=q.math('MINIMUM',q.math('MAXIMUM',f,0.),1.)
        c=q.ramp(f,(0,(.5,.03,.0)),(.35,(1.,.20,.025)),(.7,(1.,.50,.10)),(1.,(1.,.66,.20))); q.emit(c,q.math('MULTIPLY',q.math('ADD',.25,f),st),q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:f,1:.02,2:.42}).outputs[0])
    o=mesh('llama',[(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[(0,1,2,3)],q.m,uv=[(0,0),(1,0),(1,1),(0,1)],parent=parent,loc=loc); o.visible_shadow=False; o['I']=1.
    def up(t):
        T.default_value=t+seed*3.1; I.default_value=o['I']; c=bpy.context.scene.camera
        if c is not None: d=c.matrix_world.translation if False else c.location; p=o.location if parent is None else o.matrix_world.translation; o.rotation_euler=(0,0,math.atan2(d.y-p.y,d.x-p.x)+math.pi/2)
    HAND.append(up); return o
def flick(l,e,seed=0,a=.22):
    HAND.append(lambda t: setattr(l.data,'energy',e*(1+a*(math.sin(t*11.3+seed)*.4+math.sin(t*17.9+seed*2)*.3+math.sin(t*5.1+seed)*.5)))); return l
def fire(loc,s=1.,lightk=1.,seed=0,stones=True,shadow=True):
    x,y,z=loc
    for i in range(3 if s>.6 else 2): flame((x+.12*s*math.sin(i*2.1+seed),y+.10*s*math.cos(i*2.1),z+.04),h=s*(1.15-.2*i),w=s*(.75-.1*i),seed=seed*3+i,st=1.35)
    g=Geo(); r=np.random.default_rng(seed)
    for i in range(6): a=i*1.05; g.tube((x+.42*s*math.cos(a),y+.42*s*math.sin(a),z+.03),(x-.05*math.cos(a),y-.05*math.sin(a),z+.34*s),.045*s,.035*s,6)
    g.obj('lena',bpy.data.materials.get('lena') or pbr('lena',(.03,.018,.012),.95),True)
    if stones:
        g=Geo()
        for i in range(10):
            a=i*.628+r.normal(0,.06); u_=np.linspace(-.42*np.pi,.5*np.pi,10); w_=np.arange(18)*2*np.pi/18; U_,W_=np.meshgrid(u_,w_,indexing='ij'); q_=np.stack([np.cos(U_)*np.cos(W_),np.cos(U_)*np.sin(W_),np.sin(U_)],-1); p1,p2=r.uniform(0,9,2); q_=q_*(1+.10*np.sin(q_[...,0]*3.1+p1)+.09*np.sin(q_[...,1]*3.7+p2)+.07*np.sin(q_[...,2]*4.3+p1*2)+.035*np.sin(q_[...,0]*9+q_[...,1]*8+p2))[...,None]*np.array((.15,.12,.095))*s*r.uniform(.8,1.2); th=r.uniform(0,6.28); q_=q_@np.array(((math.cos(th),math.sin(th),0),(-math.sin(th),math.cos(th),0),(0,0,1.))); q_=q_+np.array((x+.62*s*math.cos(a),y+.62*s*math.sin(a),z+.06*s)); g.loft([k for k in q_],True)
        g.obj('piedras',bpy.data.materials.get('piedra') or tx('Rock061',2.2,mul=(.55,.42,.32),bump=2.5),True)
    if lightk: l=light('POINT',(x,y,z+.6*s),240*s*s*lightk,(1.,.42,.13),.25*s); l.data.use_shadow=shadow; flick(l,240*s*s*lightk,seed)
# ---------- humo / polvo
def puffatlas():
    f=A('tex/puff.png')
    if not os.path.exists(f):
        from PIL import Image
        N=256; y,x=np.mgrid[0:N,0:N]/N*2-1; T=[]
        for k in range(4):
            r=np.hypot(x,y); n=fbm(x*2.2+k*7+9,y*2.2+k*3+9,5,k,.6); a=np.clip(1-r-(n-.5)*1.5*np.clip(r*1.4,0,1),0,1); a=a*a*(3-2*a)*np.clip((1-r)*4,0,1)*(.55+.9*(n-.2)); T.append(np.clip(a,0,1))
        I=np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]); Image.fromarray((I*255).astype('u1')).save(f)
    return f
class Puffs:
    "n bocanadas suaves que miran a la camara; put(C,R,alpha,rot)"
    def __init__(s,n,col=(.006,.006,.009),edge=(.05,.05,.07),lit=False,seed=0,name='nf_humo',st=1.):
        r=np.random.default_rng(seed); s.n=n; s.rot=r.uniform(0,6.28,n); s.w=r.uniform(-.25,.25,n); k=r.integers(0,4,n); q=M(name,True); a=q.img(puffatlas(),q.n('ShaderNodeUVMap').outputs[0],'EXTEND','Non-Color').outputs[0]; at=q.attr('al').outputs['Fac']; al=q.math('MULTIPLY',a,at); c=q.mix(a,edge,col); q.emit(c,st,q.math('MINIMUM',al,1.)); q.m.surface_render_method='BLENDED'; s.q=q
        uv=np.array([(0,0),(.5,0),(.5,.5),(0,.5)])[None]+np.stack([(k%2)*.5,(k//2)*.5],-1)[:,None]; s.o=mesh('humo',np.zeros((4*n,3)),np.arange(4*n).reshape(-1,4),q.m,uv=uv.reshape(-1,2),attrs={'al':('POINT','FLOAT',np.zeros(4*n))}); s.o.visible_shadow=False
    def put(s,C,R,al,t=0.,sx=1.):
        cam=bpy.context.scene.camera; m=np.array(cam.rotation_euler.to_matrix()); X,Y,Z=m[:,0],m[:,1],m[:,2]; a=s.rot+s.w*t*3; R=np.broadcast_to(R,(s.n,)); d=(C-np.array(cam.location))@Z; o=np.argsort(d); c,n=np.cos(a),np.sin(a); U=(c[:,None]*X+n[:,None]*Y)*(R*sx)[:,None]; V=(-n[:,None]*X+c[:,None]*Y)*R[:,None]
        v=np.stack([C-U-V,C+U-V,C+U+V,C-U+V],1); s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.attributes['al'].data.foreach_set('value',np.repeat(np.broadcast_to(al,(s.n,)),4).astype(np.float32)); s.o.data.update()
def swirl(P,t,k=1.,f=1.): return k*np.stack([np.sin(P[:,1]*2.1*f+t*1.1)+.5*np.sin(P[:,2]*4.3*f-t*1.7),np.sin(P[:,2]*2.3*f+t*.9+1)+.5*np.sin(P[:,0]*3.9*f+t*1.3),np.sin(P[:,0]*1.9*f-t*.8+2)*.7],-1)
def glyphs(txt,n,font='fonts/Cinzel.ttf',seed=0):
    "puntos dentro de las letras: x en ancho/alto, z 0..1"
    from PIL import Image,ImageDraw,ImageFont
    f=ImageFont.truetype(A(font),220); b=f.getbbox(txt); im=Image.new('L',(b[2]-b[0]+20,b[3]-b[1]+20)); ImageDraw.Draw(im).text((10-b[0],10-b[1]),txt,font=f,fill=255); a=np.asarray(im)>128; y,x=np.nonzero(a); r=np.random.default_rng(seed); i=r.choice(len(x),n); H=a.shape[0]; return np.stack([(x[i]+r.random(n)-a.shape[1]/2)/H,1-(y[i]+r.random(n))/H],-1)
class SmokeWord:
    "palabra que se forma en el humo y se deshace"
    def __init__(s,txt,c,h,t0,t1,seed=0,n=1500,ux=(1,0,0),src=(0,0,-3),col=(.004,.004,.007),edge=(.012,.012,.018)):
        g=glyphs(txt,n,seed=seed); u=np.array(ux,float); s.T=np.array(c,float)+g[:,:1]*h*u+(g[:,1:]-.5)*h*np.array((0,0,1.)); r=np.random.default_rng(seed); s.P=Puffs(n,col,edge,seed=seed); s.n=n; s.t=(t0,t1); s.h=h; s.r=h*r.uniform(.055,.10,n); s.d=r.uniform(0,.28,n); s.S=np.array(c)+np.array(src)*h+r.normal(0,1,(n,3))*np.array((1.6,.5,.9))*h; s.E=r.normal(0,1,(n,3))
    def up(s,t):
        t0,t1=s.t; a=ss(0,1,(t-t0-s.d)/.42)[:,None]; b=np.maximum(t-t1-s.d*.8,0)[:,None]; P=s.S*(1-a)+s.T*a; P=P+swirl(P/s.h*1.5,t,s.h*.02)+(1-a)*swirl(P/s.h,t,s.h*.35)+b*np.array((.5,0,1.1))*s.h+(b**1.3)*(s.E*.7*s.h)+np.minimum(b,1)*swirl(P/s.h*1.2,t,s.h*.45)
        R=s.r*(1+1.4*(1-a[:,0])+2.2*b[:,0]); al=(.12+.78*a[:,0])*np.clip(1-b[:,0]*1.5,0,1)*ss(t0-.5,t0-.1,t); s.P.o.hide_render=not(t0-.6<t<t1+1.3); s.P.put(P,R,al,t)
def motes(n,c,d,size=.006,col=(1.,.62,.25),st=1.1,seed=0,sp=.15):
    "polvo dorado flotando"
    r=np.random.default_rng(seed); P=r.uniform(-.5,.5,(n,3))*d; ph=r.uniform(0,6.28,(n,3)); z=size*r.uniform(.4,1.5,n); p=Puffs(n,col,col,seed=seed,name='nf_polvo',st=st); c=np.array(c,float); d=np.array(d,float)
    def up(t,c_=None):
        q=P+np.stack([np.sin(t*.5+ph[:,0])*.12+t*sp,np.sin(t*.4+ph[:,1])*.12,np.sin(t*.6+ph[:,2])*.10+t*sp*.2],-1); q=(q+d/2)%d-d/2; p.put((c if c_ is None else c_)+q,z,.55+.4*np.sin(t*2+ph[:,0]),t)
    HAND.append(up); return p
def dust(n,c,d,size,col,al=.10,seed=0,sp=(.6,0,0),st=1.):
    "velos de polvo al ras del suelo"
    r=np.random.default_rng(seed); P=r.uniform(0,1,(n,3))*d; p=Puffs(n,col,col,seed=seed,name='nf_dust',st=st); z=size*r.uniform(.6,1.5,n); a=al*r.uniform(.4,1,n); d=np.array(d,float); c=np.array(c,float)
    def up(t): u=(P+np.array(sp)*t)%d; e=np.prod(np.clip(np.minimum(u/d,1-u/d)[:,:2]*6,0,1),1); p.put(c+u-np.array((d[0]/2,d[1]/2,0)),z,a*e,t)
    HAND.append(up); return p

class Stream:
    "humo que viaja de muchas fuentes a un destino: arco con remolinos"
    def __init__(s,src,dst,n,R=(.25,.6),speed=.25,arch=3.,al=.35,seed=0,sw=.35,col=(.006,.006,.009),edge=(.03,.032,.045),st=1.):
        r=np.random.default_rng(seed); src=np.asarray(src,float); s.src=src[r.integers(0,len(src),n)]+r.normal(0,.12,(n,3)); s.dst=dst; s.ph=r.random(n); s.sp=speed*r.uniform(.8,1.25,n); s.a=arch*r.uniform(.7,1.3,n); s.R=R; s.al=al*r.uniform(.5,1,n); s.sw=sw; s.rr=r.uniform(.7,1.3,n); s.P=Puffs(n,col,edge,seed=seed,st=st)
    def up(s,t,k=1.,t0=-99.,end=True):
        w=s.ph+(t)*s.sp; u=w%1; born=t-(u/s.sp); d=np.array(s.dst(t) if callable(s.dst) else s.dst,float); v=u[:,None]; e=v*v*(3-2*v); C=s.src*(1-e)+d*e; C[:,2]+=s.a*np.sin(np.pi*u)**.8; C=C+swirl(C*.55,t,s.sw)*np.sin(np.pi*u)[:,None]; C+=swirl(C*1.7,t*1.3,s.sw*.35)*np.sin(np.pi*u)[:,None]
        R=(s.R[0]+(s.R[1]-s.R[0])*np.sin(np.pi*np.minimum(u*1.1,1)))*s.rr; al=s.al*ss(0,.12,u)*((1-ss(.82,1.,u)) if end else 1)*k*(born>t0); s.P.put(C,R,al,t)
class Rise:
    "columnas finas que suben de cada fuente"
    def __init__(s,src,n,h=5.,R=(.10,.7),speed=.22,al=.4,seed=0,wind=(.5,.1),col=(.006,.006,.009),edge=(.02,.022,.032),sw=.18,st=1.):
        r=np.random.default_rng(seed); src=np.asarray(src,float); s.src=src[np.arange(n)%len(src)]; s.ph=r.random(n); s.h=h; s.R=R; s.sp=speed; s.al=al; s.w=np.array((*wind,0.)); s.k=r.uniform(.75,1.25,n); s.sw=sw; s.P=Puffs(n,col,edge,seed=seed,st=st)
    def up(s,t,k=1.,t0=-99.):
        u=(s.ph+t*s.sp)%1; born=t-u/s.sp; C=s.src.copy(); C[:,2]+=u*s.h; C+=s.w*(u[:,None]**1.4)*s.h*.35; C+=swirl(C*.9,t,s.sw*s.h*.2)*(u[:,None]**.8); s.P.put(C,(s.R[0]+(s.R[1]-s.R[0])*u)*s.k,s.al*ss(0,.06,u)*(1-u)**1.1*k*(born>t0),t)
class Rope:
    def __init__(s,mat=None,r=.011,n=40): s.n=n; s.r=r; s.o=mesh('soga',np.zeros((n*8,3)),[(i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j) for i in range(n-1) for j in range(8)],mat or tx('Rope001',6.,col=(.36,.24,.13)),True)
    def set(s,pts):
        pts=np.asarray(pts,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; q=np.stack([np.interp(np.linspace(0,L[-1],s.n),L,pts[:,i]) for i in range(3)],-1); d=np.gradient(q,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; u=np.cross(d,(0.3,.2,1.)); u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; w=np.cross(d,u); a=np.arange(8)*np.pi/4; v=q[:,None]+s.r*(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*w[:,None]); s.o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); s.o.data.update()
