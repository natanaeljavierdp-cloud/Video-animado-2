from lib import *; import plan
def build():
    s=reset(.55); bloom(s,.40,1.2,.6); world(hdr=False,strength=1.,col=(.004,.007,.014))
    fogbox((0,17,6),(27.5,57,12.4),.016,(.6,.72,.95),emi=.03); s.eevee.volumetric_end=80; s.eevee.use_volumetric_shadows=True; s.eevee.volumetric_shadow_samples=16; s.eevee.volumetric_tile_size='4'
    q=M('piso'); P=q.coord('Object'); n=q.noise(P,.45,8.,.62); wet=q.ramp(q.noise(P,.22,4.),(.44,(0,0,0)),(.6,(1,1,1))); q.bsdf(Base_Color=q.mix(n,(.040,.043,.050),(.14,.14,.145)),Roughness=q.math('SUBTRACT',.55,q.math('MULTIPLY',wet,.46)),Normal=q.bump(n,.22,.05)); mesh('piso',[(-14,-12,0),(14,-12,0),(14,46,0),(-14,46,0)],[(0,1,2,3)],q.m)
    q=M('chapa'); P=q.coord('Object'); sp=q.n('ShaderNodeSeparateXYZ',ins={0:P}); w=q.math('SINE',q.math('MULTIPLY',q.math('ADD',sp.outputs[0],sp.outputs[1]),22.)); rs=q.noise(P,.8,8.,.65); q.bsdf(Base_Color=q.mix(q.ramp(rs,(.5,(0,0,0)),(.66,(1,1,1))),(.13,.16,.20),(.13,.06,.035)),Roughness=.55,Metallic=.5,Normal=q.bump(w,.6,.05)); ch=q.m
    g=Geo(); g.box((-14,17,4.5),(.2,58,9)); g.box((14,17,4.5),(.2,58,9)); g.box((0,46,6),(28,.2,12)); g.obj('muros',ch)
    st=pbr('viga',(.10,.12,.15),.45,.7); g=Geo()
    for y in range(-6,47,6):
        for x in(-13.6,13.6): g.box((x,y,4.5),(.35,.35,9))
        for sx in(-1,1): g.tube((sx*14,y,9),(0,y,12.2),.16,n=6); g.tube((sx*14,y,8.8),(0,y,9.6),.13,n=6); [g.tube((sx*a,y,9.6-.8*a/14),(sx*(a-2),y,12.2-3.2*(a-2)/14),.07,n=5) for a in(4,8,12)]
    for sx in(-1,1): g.add([(sx*14.1,-12,9.1),(0,-12,12.4),(0,46,12.4),(sx*14.1,46,9.1)],[(0,1,2,3)])
    g.obj('cerchas',st)
    # ventanales al fondo: contraluz de luna
    wi=glow('vent',(.42,.62,1.),7.); g=Geo(); [g.box((x,45.8,7.2),(3.1,.05,2.6)) for x in(-9.6,-4.8,0,4.8,9.6)]; g.obj('vent',wi); light('AREA',(0,44.5,7.5),4200,(.45,.65,1.),14.,(0,10,0)); 
    for x in(-7,7): light('SPOT',(x,30,11),5200,(.55,.72,1.),.15,(x*.5,17,0),spot_size=.75,spot_blend=.5)
    dk=pbr('sil',(.055,.062,.074),.36,.55); md=pbr('sil2',(.085,.095,.11),.4,.5); wd=pbr('mad',(.10,.065,.035),.7); band=pbr('fr',(.30,.03,.03),.4)
    # torpedos en cunas (derecha)
    g=Geo(); b=Geo(); k=Geo()
    R90=Matrix.Rotation(-math.pi/2,4,'X')
    for yy in(8.,16.,24.):
        for x,z in((3.6,.85),(4.9,.85),(6.2,.85),(4.25,1.98),(5.55,1.98)):
            m=Matrix.Translation((x,yy,z))@Matrix.Rotation(math.pi/2,4,'X'); g.lathe([(0,3.3),(.20,3.24),(.40,3.0),(.50,2.6),(.53,2.2),(.53,-2.3),(.40,-2.9),(.20,-3.3),(0,-3.32)],(0,0,0),24,m); b.lathe([(.536,1.9),(.536,2.05)],(0,0,0),24,m)
            for a in range(4): mm=m@Matrix.Rotation(a*math.pi/2+.78,4,'Z'); g.box((.46,0,-2.95),(.55,.035,.55),m=mm); g.box((0,0,0),(.40,.16,.05),m=mm@Matrix.Translation((.24,0,-3.42))@Matrix.Rotation(.5,4,'X'))
        for dy in(-1.7,1.7): k.box((4.9,yy+dy,.17),(4.2,.35,.34)); k.box((4.9,yy+dy,1.4),(3.,.22,.12)); [k.box((x,yy+dy,.7),(.14,.3,1.3)) for x in(2.95,6.85)]
    g.obj('torp',dk,True); b.obj('banda',band); k.obj('cunas',wd)
    # drones de ala fija sobre rampas (izquierda)
    g=Geo(); k=Geo()
    import jet
    def drone(m):
        g.loft([xf(jet.sec(x,w,a,b_,2.2),m) for x,w,a,b_ in((2.3,.02,.02,.02),(2.15,.22,.22,.16),(1.7,.34,.40,.24),(.9,.34,.36,.26),(-.4,.27,.26,.24),(-1.6,.17,.17,.16),(-2.2,.10,.10,.10))])
        jet.wing(g,[(.75,.15),(.45,3.9),(.05,3.9),(-.35,.15)],.05,m); jet.wing(g,[(.75,-.15),(.45,-3.9),(.05,-3.9),(-.35,-.15)],.05,m)
        for sg in(1,-1): r=m@Matrix.Rotation(math.radians(38)*sg,4,'X'); jet.wing(g,[(-1.45,0),(-1.85,sg*1.25),(-2.25,sg*1.25),(-2.2,0)],.035,r)
        for a in(0,math.pi): g.box((-2.32,0,.42),(.04,.12,.84),m=m@Matrix.Rotation(a+.6,4,'X'))
        g.lathe([(0,-.40),(.14,-.34),(.18,-.2),(.14,-.05)],(0,0,0),14,m@Matrix.Translation((1.55,0,0)))
        for x,y in((1.3,0),(-.2,.75),(-.2,-.75)): g.tube(xf(np.array([(x,y*.3,-.15)]),m)[0],xf(np.array([(x,y,-.95)]),m)[0],.035,n=6); g.tube(xf(np.array([(x,y-.06,-.95)]),m)[0],xf(np.array([(x,y+.06,-.95)]),m)[0],.17,n=14)
    for yy,z in((9.5,1.12),(17.5,1.12),(25.5,1.12)): drone(Matrix.Translation((-4.3,yy,z))@Matrix.Rotation(-math.pi/2+.32,4,'Z'))
    for yy in(13.,21.5): drone(Matrix.Translation((-4.4,yy,4.4))@Matrix.Rotation(-math.pi/2+.32,4,'Z')@Matrix.Rotation(.06,4,'X')); [k.tube((-4.4+dx,yy+dx*.3,4.7),(-4.4+dx,yy+dx*.3,10.4),.018,n=5) for dx in(-1.2,1.2)]
    g.obj('drones',dk,True); k.obj('cables',md)
    g=Geo(); r=random.Random(4)
    for x,y in((9.8,10),(10.6,13),(10.2,19),(-10.8,8),(-11,14),(-10.6,22),(10.4,27),(-11,29)):
        g.box((x,y,.7),(2.,1.6,1.4),r.uniform(-.2,.2)); 
        if r.random()<.6: g.box((x+.1,y,2.),(1.6,1.4,1.2),r.uniform(-.3,.3))
    g.obj('cajas',wd,bevel=.03)
    lamp=glow('lamp',(1.,.76,.48),40.); 
    for y in(12,24): 
        for x in(-5,5): g=Geo(); g.lathe([(.08,.5),(.45,0),(.0,.02)],(x,y,8.4),16); g.obj('l',lamp); light('SPOT',(x,y,8.2),1500,(1.,.72,.44),.12,(x,y,0),spot_size=1.35,spot_blend=.8)
    light('AREA',(0,-6,7),260,(.6,.74,1.),6.,(0,8,1.)); rn=np.random.default_rng(1); mo=Geo(); [mo.box((rn.uniform(-8,8),rn.uniform(0,22),rn.uniform(.3,7)),(.009,)*3) for _ in range(500)]; mo.obj('polvo',glow('polvo',(.8,.88,1.),2.5))
    c=camera(27,13,2.4); t0=plan.S['s4']; L=plan.S['s5']-t0
    def up(t):
        k=(t-t0)/L; e=ss(0,1,k); look(c,np.array((lerp(-1.9,1.5,e),lerp(-3.2,.4,k),lerp(1.75,1.35,e)))+shake(t,.012),(lerp(-1.7,1.5,e),15,lerp(6.3,5.7,e)),math.radians(lerp(-1.5,1.,e))); c.data.dof.focus_distance=lerp(12.5,9.5,e)
    return up
