from lib import *
def coast(x):   # linea del Malecon (y del muro) ; tierra hacia -y
    x=np.asarray(x,float); return 95*np.cos((x+60)/330)-70*np.exp(-((x-820)/260)**2)+.03*x
def bmat():
    "fachadas habaneras: ventanas por celdas a partir de UV en metros, algunas encendidas"
    q=M('fachada'); uv=q.n('ShaderNodeUVMap').outputs[0]; sp=q.n('ShaderNodeSeparateXYZ',ins={0:uv}); u,v=sp.outputs[0],sp.outputs[1]; rnd=q.attr('rnd').outputs['Fac']; col=q.attr('fcol').outputs['Color']
    cu=q.math('DIVIDE',u,q.math('ADD',2.5,q.math('MULTIPLY',rnd,1.3))); cv=q.math('DIVIDE',v,3.4); fu,fv=q.math('FRACT',cu),q.math('FRACT',cv); iu,iv=q.math('FLOOR',cu),q.math('FLOOR',cv)
    band=lambda f,a,b: q.math('MULTIPLY',q.math('GREATER_THAN',f,a),q.math('LESS_THAN',f,b))
    win=q.math('MULTIPLY',q.math('MULTIPLY',band(fu,.27,.73),band(fv,.16,.80)),q.math('GREATER_THAN',v,.0)); frame=q.math('MULTIPLY',band(fu,.20,.80),band(fv,.10,.87)); mull=q.math('MULTIPLY',win,q.math('GREATER_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',fu,.5)),.022))
    wn=q.n('ShaderNodeTexWhiteNoise',noise_dimensions='4D',ins={'Vector':q.n('ShaderNodeCombineXYZ',ins={0:iu,1:iv,2:0.}).outputs[0],'W':q.math('MULTIPLY',rnd,991.)}); r=wn.outputs['Value']; rc=q.n('ShaderNodeSeparateColor',ins={0:wn.outputs['Color']}); lit=q.math('LESS_THAN',r,q.math('ADD',.13,q.math('MULTIPLY',rnd,.24)))
    grime=q.noise(q.n('ShaderNodeCombineXYZ',ins={0:u,1:q.math('MULTIPLY',v,.25),2:q.math('MULTIPLY',rnd,50.)}).outputs[0],.5,6.,.65); wall=q.mix(q.math('MULTIPLY',grime,.75),col,(.05,.05,.055)); wall=q.mix(q.math('MULTIPLY',frame,.5),wall,(.42,.41,.38)); wall=q.mix(q.math('MULTIPLY',band(fv,.94,1.),.5),wall,(.4,.39,.36))
    base=q.mix(win,wall,(.012,.016,.022)); lc=q.ramp(rc.outputs[1],(0,(1.,.42,.12)),(.6,(1.,.62,.28)),(.86,(1.,.85,.62)),(1.,(.6,.8,1.)))
    inter=q.math('ADD',.35,q.math('MULTIPLY',q.math('SUBTRACT',1.,fv),1.1)); es=q.math('MULTIPLY',q.math('MULTIPLY',q.math('MULTIPLY',lit,mull),inter),q.math('ADD',.5,q.math('MULTIPLY',rc.outputs[2],2.6)))
    street=q.math('MULTIPLY',q.math('POWER',2.718,q.math('MULTIPLY',v,-.17)),q.math('MULTIPLY',q.math('SUBTRACT',1.,win),.30)); em=q.mix(q.math('MINIMUM',es,1.),q.mix(1.,wall,(1.,.50,.18),'MULTIPLY'),lc)
    q.bsdf(Base_Color=base,Roughness=q.math('SUBTRACT',.85,q.math('MULTIPLY',win,.72)),Emission_Color=em,Emission_Strength=q.math('ADD',es,street),Normal=q.bump(q.math('SUBTRACT',frame,win),.6,.2)); return q.m
class City:
    def __init__(s,seed=3): s.g=Geo(); s.uv=[]; s.r=[]; s.c=[]; s.rng=random.Random(seed); s.roof=Geo()
    PAL=[(.50,.42,.30),(.32,.44,.47),(.52,.33,.27),(.50,.49,.44),(.27,.38,.42),(.55,.47,.24),(.40,.42,.45),(.46,.28,.30)]
    def bld(s,x,y,w,d,h,rz=0.,r=None,c=None,det=False,z0=0.):
        r=s.rng.random() if r is None else r; c=c or s.rng.choice(s.PAL); a,b=w/2,d/2; co,si=math.cos(rz),math.sin(rz); P=[(x+px*co-py*si,y+px*si+py*co) for px,py in((-a,-b),(a,-b),(a,b),(-a,b))]
        v=[(*p,z0) for p in P]+[(*p,z0+h) for p in P]; s.g.add(v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]); o=0.
        for L in(w,d,w,d): s.uv+=[(o,0),(o+L,0),(o+L,h),(o,h)]; o+=L+7.3
        s.uv+=[(0,-9)]*4; s.r+=[r]*5; s.c+=[(*c,1)]*5
        R=lambda lx,ly: (x+lx*co-ly*si,y+lx*si+ly*co)
        for lx,ly,ww,dd in((0,b,w+.6,.5),(0,-b,w+.6,.5),(a,0,.5,d),(-a,0,.5,d)): s.roof.box((*R(lx,ly),z0+h+.3),(ww,dd,1.),rz)
        if s.rng.random()<.8: s.roof.box((*R(s.rng.uniform(-a*.5,a*.5),s.rng.uniform(-b*.5,b*.5)),z0+h+1.4),(3.2,3.,2.8),rz)
        for _ in range(s.rng.randint(0,2)): px,py=R(s.rng.uniform(-a*.7,a*.7),s.rng.uniform(-b*.7,b*.7)); s.roof.tube((px,py,z0+h),(px,py,z0+h+2.2),.9,n=10)
        if det:
            for k in range(1,int(h/3.4)):
                for lx in np.arange(-a+2.2,a-1.2,4.4): s.roof.box((*R(lx,b+.55),z0+k*3.4+.05),(2.7,1.1,.14),rz); s.roof.box((*R(lx,b+1.05),z0+k*3.4+.5),(2.7,.06,.8),rz)
            for lx in np.arange(-a+.5,a,3.6): s.roof.tube((*R(lx,b+2.2),z0),(*R(lx,b+2.2),z0+3.6),.24,n=8)
            s.roof.box((*R(0,b+1.2),z0+3.7),(w,2.6,.3),rz)
    def done(s):
        me=mesh('ciudad',np.vstack(s.g.v),s.g.f,bmat(),uv=s.uv,attrs=dict(rnd=('FACE','FLOAT',s.r),fcol=('FACE','FLOAT_COLOR',s.c))); s.roof.obj('azoteas',pbr('azotea',(.20,.19,.18),.9)); return me
def havana(near=(-420,900)):
    C=City(); R=C.rng; x=near[0]
    while x<near[1]:
        w=R.uniform(11,24); xc=x+w/2; y=float(coast(xc)); sl=math.atan((coast(xc+2)-coast(xc-2))/4); h=R.choice([10.4,13.8,13.8,17.2,17.2,20.6,24.]); C.bld(xc,y-34-9,w*.985,18,h,sl,det=True); x+=w*math.cos(sl)+(.2 if R.random()<.86 else 9)
    for row in range(1,17):
        x=near[0]-60
        while x<near[1]+(0 if row>3 else 60):
            w=R.uniform(16,34); y=float(coast(x))-34-row*33-R.uniform(0,6); h=R.choice([10,14,14,17,20,24,27])+(R.uniform(10,45) if R.random()<.10 else 0)
            if R.random()<.93: C.bld(x+w/2,y,w*.9,R.uniform(16,23),h,R.uniform(-.05,.05))
            x+=w+(11 if R.random()<.25 else 1.5)
    # torres reconocibles: Focsa, Habana Libre, Hotel Nacional
    c0=lambda x: float(coast(x))
    C.bld(-260,c0(-260)-210,70,16,121,.25,c=(.5,.48,.42)); C.bld(-150,c0(-150)-290,62,20,98,.1,c=(.4,.45,.5)); C.bld(-60,c0(-60)-120,78,18,34,.15,c=(.52,.45,.33)); 
    for s in(-1,1): C.bld(-60+s*22,c0(-60)-120+s*3,9,11,47,.15,c=(.52,.45,.33))
    for x,h in((180,62),(330,74),(520,58),(90,55),(640,48)): C.bld(x,c0(x)-R.uniform(120,260),26,22,h,R.uniform(-.2,.2))
    C.done()
    # Capitolio
    g=Geo(); cx,cy=560,c0(560)-330; g.box((cx,cy,12),(150,36,24)); g.lathe([(17,24),(17,42),(18,42),(18,44),(16,46),(15.5,54),(13,62),(8.5,69),(3.4,73),(3.2,80),(1,83),(0,92)],(cx,cy,0),32)
    for a in np.arange(20)*2*np.pi/20: g.tube((cx+18.6*math.cos(a),cy+18.6*math.sin(a),25),(cx+18.6*math.cos(a),cy+18.6*math.sin(a),42),.8,n=8)
    q=M('capitolio'); z=q.n('ShaderNodeSeparateXYZ',ins={0:q.coord()}).outputs[2]; q.bsdf(Base_Color=(.6,.57,.5),Roughness=.7,Emission_Color=(1.,.78,.5),Emission_Strength=q.math('ADD',.15,q.math('MULTIPLY',.8,q.math('POWER',2.718,q.math('MULTIPLY',q.math('ABSOLUTE',q.math('SUBTRACT',z,46.)),-.05))))); g.obj('capitolio',q.m,True)
    # muro, acera, avenida
    X=np.arange(near[0]-80,near[1]+140,4.); Y=coast(X); D=np.gradient(Y,X); N=np.c_[-D,np.ones_like(D)]/np.hypot(D,1)[:,None]; P=np.c_[X,Y]; arc=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))]
    def strip(o0,z0,o1,z1,mat,name):
        a,b=P+N*o0,P+N*o1; n=len(X); v=np.vstack([np.c_[a,np.full(n,z0)],np.c_[b,np.full(n,z1)]]); f=[(i,i+1,n+i+1,n+i) for i in range(n-1)]; uv=[w for i in range(n-1) for w in((arc[i],o0),(arc[i+1],o0),(arc[i+1],o1),(arc[i],o1))]; return mesh(name,v,f,mat,uv=uv)
    def lit(name,col,k,rough=.8,lane=False):
        q=M(name); sp=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeUVMap').outputs[0]}); u,v=sp.outputs[0],sp.outputs[1]; d=q.math('SUBTRACT',q.math('FRACT',q.math('DIVIDE',u,32.)),.5); d=q.math('MULTIPLY',d,32.); pool=q.math('POWER',2.718,q.math('MULTIPLY',q.math('ADD',q.math('MULTIPLY',d,d),q.math('MULTIPLY',q.math('MULTIPLY',q.math('ADD',v,9.),q.math('ADD',v,9.)),.35)),-.013)); nz=q.noise(q.n('ShaderNodeNewGeometry').outputs[0],.8,6.,.6); c=q.mix(q.math('MULTIPLY',nz,.6),col,tuple(np.array(col)*.35))
        if lane: ln=q.math('MULTIPLY',q.math('LESS_THAN',q.math('ABSOLUTE',q.math('ADD',v,18.)),.12),q.math('GREATER_THAN',q.math('FRACT',q.math('DIVIDE',u,8.)),.45)); c=q.mix(ln,c,(.7,.68,.6))
        q.bsdf(Base_Color=c,Roughness=rough,Emission_Color=q.mix(1.,c,(1.,.55,.22),'MULTIPLY'),Emission_Strength=q.math('MULTIPLY',pool,k),Normal=q.bump(nz,.25,.1)); return q.m
    wm=lit('muro',(.42,.40,.36),1.5); strip(0,-6,0,3.2,wm,'muro1'); strip(0,3.2,-1.2,3.2,wm,'muro2'); strip(-1.2,3.2,-1.2,2.2,wm,'muro3'); strip(-1.2,2.2,-8,2.2,lit('acera',(.34,.33,.31),2.6),'acera'); strip(-8,2.1,-28,2.1,lit('via',(.055,.055,.06),4.2,.32,True),'via'); strip(-28,2.2,-46,2.2,wm,'acera2')
    n=len(X); v=np.vstack([np.c_[P+N*-40,np.full(n,2.)],np.c_[X,np.full(n,-900),np.full(n,2.)]]); mesh('suelo',v,[(i,i+1,n+i+1,n+i) for i in range(n-1)],pbr('suelo',(.03,.03,.033),.95))
    # farolas
    g=Geo(); h=Geo(); A0=np.arange(16,arc[-1],32.)
    for a in A0:
        x,y=np.interp(a,arc,P[:,0]),np.interp(a,arc,P[:,1]); nx,ny=np.interp(a,arc,N[:,0]),np.interp(a,arc,N[:,1]); b=(x-nx*7.4,y-ny*7.4); g.tube((*b,2.),(*b,10.6),.11,.07,8); g.tube((*b,10.6),(b[0]-nx*2.2,b[1]-ny*2.2,11.1),.05,n=6); h.lathe([(0,-.16),(.34,-.08),(.34,.08),(0,.16)],(b[0]-nx*2.3,b[1]-ny*2.3,11.05),10)
    g.obj('postes',pbr('poste',(.10,.11,.12),.4,.7)); h.obj('focos',glow('foco',(1.,.58,.24),42.))
    # rocas al pie del muro
    r=np.random.default_rng(5); g=Geo()
    for i in range(0,n,1):
        for _ in range(2):
            o=r.uniform(.5,6); c=P[i]+N[i]*o+r.normal(0,1.2,2); s=r.uniform(.6,1.9); a=np.arange(7)*2*np.pi/7; g.add(np.vstack([np.c_[c[0]+s*np.cos(a)*r.uniform(.7,1.2,7),c[1]+s*np.sin(a)*r.uniform(.7,1.2,7),np.full(7,-1.2)],np.c_[c[0]+.5*s*np.cos(a),c[1]+.5*s*np.sin(a),np.full(7,s*.55-.1*o)]]),[tuple(range(7,14))]+[(j,(j+1)%7,7+(j+1)%7,7+j) for j in range(7)])
    g.obj('rocas',pbr('roca',(.035,.036,.04),.45))
    # autos: luces que avanzan
    def path(a,o): a=a%arc[-1]; x,y=np.interp(a,arc,P[:,0]),np.interp(a,arc,P[:,1]); nx,ny=np.interp(a,arc,N[:,0]),np.interp(a,arc,N[:,1]); return x+nx*o,y+ny*o,math.atan2(-nx,ny)
    body=[pbr('auto%d'%i,c,.22,.3) for i,c in enumerate([(.30,.03,.03),(.05,.18,.24),(.4,.38,.34),(.03,.035,.05)])]; hl=glow('faro',(1.,.88,.66),60.); tl=glow('cola',(1.,.04,.02),22.); cars=[]
    for i in range(22):
        e=empty(); g=Geo(); g.loft([np.array([(x,y*1.,z) for y,z in((-.85,.35),(.85,.35),(.88,.8),(-.88,.8))]) for x in(-2.3,2.3)]); g.loft([np.array([(-1.3+.35*k,-.75+.1*k,.8+.6*k),(1.0-.5*k,-.75+.1*k,.8+.6*k),(1.0-.5*k,.75-.1*k,.8+.6*k),(-1.3+.35*k,.75-.1*k,.8+.6*k)]) for k in(0,1)]); g.obj('auto',body[i%4],bevel=.12,parent=e)
        for y in(-.6,.6): g=Geo(); g.box((2.33,y,.62),(.06,.34,.2)); g.obj('f',hl,parent=e); g=Geo(); g.box((-2.33,y,.65),(.06,.36,.16)); g.obj('c',tl,parent=e)
        cars.append((e,R.uniform(0,arc[-1]),R.uniform(9,15),i%2))
    def up(t):
        for e,a,v,d in cars:
            x,y,rz=path(a+(v*t if d else -v*t),-22.5 if d else -13.); e.location=(x,y,2.1); e.rotation_euler=(0,0,rz+(0 if d else math.pi))
    HAND.append(up)
    # castillo del Morro y faro
    g=Geo(); mx,my=near[1]+330,150; r=np.random.default_rng(2)
    g.prism([(mx-150,my-40),(mx-110,my+40),(mx-30,my+62),(mx+300,my+40),(mx+300,my-160),(mx-60,my-140)],-3,11); rock=pbr('morro',(.075,.07,.065),.95); g.obj('peña',rock)
    g=Geo(); g.prism([(mx-120,my-20),(mx-86,my+26),(mx-20,my+40),(mx+70,my+22),(mx+70,my-90),(mx-50,my-90)],11,25); g.prism([(mx-70,my-20),(mx-50,my+14),(mx+30,my+14),(mx+30,my-60),(mx-40,my-60)],25,33); q=M('castillo'); z=q.n('ShaderNodeSeparateXYZ',ins={0:q.coord()}).outputs[2]; q.bsdf(Base_Color=(.36,.31,.24),Roughness=.9,Emission_Color=(1.,.55,.22),Emission_Strength=q.math('MULTIPLY',.42,q.math('POWER',2.718,q.math('MULTIPLY',q.math('SUBTRACT',z,11.),-.09))),Normal=q.bump(q.noise(q.coord(),.6,6.),.5,1.)); g.obj('castillo',q.m)
    g=Geo(); fx,fy=mx-84,my+12; g.lathe([(3.4,24),(2.9,48),(3.6,48.4),(3.6,49.4),(2.,49.6),(2.,53.),(2.4,53.2),(.4,55.4),(0,56.4)],(fx,fy,0),20); g.obj('faro',pbr('farom',(.62,.60,.55),.7,Emission_Color=(1.,.7,.42),Emission_Strength=.12),True); g=Geo(); g.lathe([(0,49.8),(1.5,50.2),(1.5,52.6),(0,52.9)],(fx,fy,0),12); g.obj('lampara',glow('lampara',(1.,.86,.6),120.))
    return dict(morro=(mx,my),faro=(fx,fy,51.5),puerto=(near[1]+170,-330))
