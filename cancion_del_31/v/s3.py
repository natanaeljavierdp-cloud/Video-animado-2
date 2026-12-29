from deco import *; from gente import *; import plan
def church(e):
    st=tx('PaintedPlaster017',.35,col=(.66,.42,.24)); tr=tx('Concrete034',.5,col=(.62,.50,.36)); gl=glow('vit',(1.,.55,.18),7.)
    box((0,2,4.6),(7.5,4,9.2),st,0,e); box((0,-.1,8.2),(7.7,.3,.35),tr,.03,e); box((0,-.1,5.),(7.7,.25,.25),tr,.03,e)
    for x in(-2.9,-1.35,1.35,2.9): g=Geo(); g.lathe([(.26,0),(.26,.3),(.2,.4),(.18,4.4),(.26,4.6),(.26,4.8)],(x,-.22,0),20); g.lathe([(.22,5.1),(.16,5.2),(.15,7.6),(.22,7.8),(.22,8.0)],(x,-.2,0),20); g.obj('col',tr,True,parent=e)
    a=np.linspace(0,math.pi,20); arch=lambda w,h:[(w,0)]+[(w*math.cos(t),h+w*math.sin(t)) for t in a]+[(-w,0)]
    g=Geo(); g.prism(arch(1.1,2.3),-.06,.06,TR(0,-.02,0)@RX(math.pi/2)); g.obj('portal',tr,parent=e); g=Geo(); g.prism(arch(.92,2.25),-.05,.05,TR(0,-.08,0)@RX(math.pi/2)); g.obj('puerta',gl,parent=e); g=Geo(); g.prism(arch(.5,.9),-.05,.05,TR(0,-.12,5.9)@RX(math.pi/2)); g.obj('rosa',gl,parent=e)
    g=Geo(); g.prism([(3.7,0),(2.2,.5),(1.4,1.7),(0,2.3),(-1.4,1.7),(-2.2,.5),(-3.7,0)],-.2,.2,TR(0,.1,9.2)@RX(math.pi/2)); g.obj('fronton',st,parent=e)
    for s in(-1,1):
        box((s*5.,1.6,6.),(2.8,3.2,12.),st,0,e)
        for z in(5.,8.4,12.): box((s*5.,1.6,z),(3.1,3.5,.3),tr,.03,e)
        for k,z in enumerate((9.0,)):
            g=Geo(); g.prism(arch(.55,1.5),-.06,.06,TR(s*5.,-.03,z)@RX(math.pi/2)); g.obj('camp',gl,parent=e); g=Geo(); g.lathe([(.42,0),(.34,.12),(.24,.5),(.10,.62),(1e-4,.64)],(s*5.,-.25,z+.9),20); g.obj('campana',brass(),True,parent=e)
        g=Geo(); b=np.linspace(0,math.pi/2,12); g.lathe([(1.35*math.cos(t),12.1+1.5*math.sin(t)) for t in b][:-1]+[(.18,13.62),(.18,14.2),(.25,14.3),(1e-4,14.7)],(s*5.,1.6,0),28); g.obj('cupula',tx('RoofingTiles013A',.8,col=(.10,.22,.36)),True,parent=e); g=Geo(); g.box((s*5.,1.6,15.1),(.08,.08,1.)); g.box((s*5.,1.6,15.25),(.5,.08,.08)); g.obj('cruz',brass(),parent=e)
def build():
    s=reset(.35); bloom(s,.42,1.6,.55); gradsky(top=(.006,.014,.045),hor=(.07,.07,.13),haze=.3,stars=1.2); t0=plan.S['s3']
    plane(80,80,tx('PavingStones070',.35,rough=.45,mul=(.75,.62,.52)),(0,20,0)); c=empty((0,25,0)); church(c)
    col=[(.70,.20,.06),(.75,.48,.08),(.60,.08,.10),(.10,.30,.42)]
    for i in range(4):
        for s_ in(-1,1): e=facade(0,6.2,5.6,0,col[(i+(s_>0))%4],seed=i*2+(s_>0)); e.location=(s_*7.2,3+i*6.3,0); e.rotation_euler=(0,0,-s_*math.pi/2)
    for i,y in enumerate((-1.2,1.8,5.,9.,13.5)): papel((-6.2,y,5.0+.2*i),(6.2,y,5.0+.2*i),.75,17,.42,.52,i)
    for i,y in enumerate((0,3.2,7.,11.,16.)): bulbs((-6.4,y,5.7),(6.4,y,5.7),.55,17,.055,st=7.)
    light('AREA',(0,18,1.),1900,(1.,.55,.22),6.,(0,26,7)); light('AREA',(0,3,9),900,(1.,.66,.36),8.,(0,6,0)); light('SUN',(0,0,0),.25,(.4,.55,1.),.2,(.4,.6,-1)); light('AREA',(-3,-5,4),520,(1.,.78,.55),2.,(0,2.4,3.)); light('AREA',(3.5,5,5.),260,(.5,.65,1.),2.,(0,2,3.))
    fb=flag('Mexico',2.05,(-1.75,3.,2.55),.0,6.8,.4,1.15,.05,freq=1.1)
    ks=[person('male','young',1.74,(.7,.68,.6),(.04,.05,.09)),person('female','young',1.60,(.62,.06,.20),(.05,.05,.1),skirt=(.55,.05,.16)),person('male','young',1.70,(.12,.25,.40),(.10,.07,.05)),person('female','young',1.62,(.85,.55,.08),(.1,.1,.1),skirt=(.10,.32,.25)),person('male','child',1.25,(.7,.1,.08),(.05,.06,.1))]
    PP=[(-2.2,11,.2),(-1.3,11.4,-.3),(1.9,12.2,.5),(2.7,11.8,-.2),(-.2,14.5,.1)]
    confetti(900,(0,4,3.2),(8,12,6.5),.022,5,.55); fireworks([(-5,46,20,t0-.4,1),(5,48,22,t0+.5,0),(-1,46,24,t0+1.3,3),(6,46,19,t0+2.0,2),(-6,47,22,t0+2.7,4),(1,46,22,t0+3.4,1)],7.5,22.,180)
    vn=vinyl(.56,(('EL AÑO',-.52,.19),('VIEJO',.52,.19)),bg=(188,28,30)); 
    light('AREA',(1.6,-3.6,3.2),70,(1.,.85,.65),.7,(0,-1.2,1.6)); cam=camera(33,6,2.8)
    def up(t):
        u=t-t0; 
        for H,(x,y,a),i in zip(ks,PP,range(9)): ground(H,cheer(i*1.7,t,.55+.4*(i%2)) if i%2 else walk(t*.9+i*.3,.6),x,y-(u*.5 if i%2==0 else 0),0,math.pi+a)
        k=out(1.30,1.95,u); vn.location=(.03+.02*math.sin(u*1.7),-1.55,lerp(-.4,1.36,k)+.015*math.sin(u*2.2)); vn.location.z+=-9*(k<=.01); tilt=Matrix.Rotation(math.radians(82-5*math.sin(u*1.1)),4,'X'); sw=Matrix.Rotation(lerp(-1.6,.10*math.sin(u*1.4),k),4,'Z'); vn.rotation_euler=(sw@tilt@Matrix.Rotation(-.55*math.sin((u-2.4)*.55),4,'Z')).to_euler()
        L=np.array((lerp(1.5,.0,ss(0,1.9,u)),lerp(-6.8,-4.6,ss(0,4.7,u)),lerp(1.2,1.72,ss(0,1.8,u))))+shake(t,.012); T_=np.array((0,lerp(3.,-1.55,ss(.9,2.,u)),lerp(3.45,1.98,ss(.9,2.,u)))); look(cam,L,T_,.02*math.sin(u)); cam.data.dof.focus_distance=lerp(9.6,float(np.linalg.norm(L-np.array(vn.location)))-.02,ss(1.2,1.9,u)); cam.data.dof.aperture_fstop=lerp(4.,1.4,ss(1.2,1.9,u))
    return up
