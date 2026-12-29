from deco import *; import plan
def build():
    s=reset(.35); bloom(s,.45,1.6,.55); gradsky(top=(.006,.014,.050),hor=(.09,.08,.14),haze=.3); t0=plan.S['s14']; T=plan.T
    st=tx('Bricks076C',.6,mul=(.85,.66,.52)); tr=tx('Concrete034',.5,col=(.66,.56,.44)); Z=9.4; R=1.5; Y=9.
    box((0,Y+2.,Z/2),(4.3,3.6,Z+6.2),st,0); [box((0,Y+2,z),(4.8,4.1,.35),tr,.05) for z in(Z-2.35,Z+2.3,Z+3.)]; [box((x,Y+.16,Z),(.42,.3,4.4),tr,.04) for x in(-1.95,1.95)]; g=Geo(); g.lathe([(3.3,Z+3.15),(2.6,Z+3.9),(1.2,Z+5.4),(.18,Z+7.),(.12,Z+8.6),(1e-4,Z+8.7)],(0,Y+2,0),4,RZ(math.pi/4)); g.obj('chapitel',tx('RoofingTiles013A',.7,col=(.10,.17,.28)))
    ck,set_=clock(R,None,True,face=(242,228,192),em=.60); ck.location=(0,Y+.10,Z); [ball(.055,glow('bm',(1.,.6,.25),22.),(R*1.28*math.cos(i*math.pi/10),Y+.08,Z+R*1.28*math.sin(i*math.pi/10)),None,10) for i in range(20)]
    plane(120,120,tx('PavingStones070',.35,rough=.4,mul=(.7,.6,.52)),(0,30,0)); r=np.random.default_rng(7)
    for i in range(60): w,h=r.uniform(4,8),r.uniform(6,20); x=r.uniform(-60,60); g=Geo(); g.box((x,r.uniform(45,80),h/2),(w,w,h)); g.obj('ed',winmat(i,(.6,1,.6),4.5,.5))
    # cuatro banderas del mismo tamano (misma altura de tela)
    h=1.42; N=('Colombia','Venezuela','Mexico','Republica_Dominicana'); PX=[(-2.42,4.55),(.22,4.55),(-2.42,2.62),(.22,2.62)]; TM=[T(59.54),T(60.34),T(61.44),T(61.82)]; EN=[T(60.30),T(61.40),T(61.80),T(63.28)]; SP=[]
    for i,(n,(x,z)) in enumerate(zip(N,PX)): flag(n,h,(x,0.,z),0,z+h if i>1 else z+h,i*1.1+.3,1.,.04,polemat=gold()); w=h*ASP[n]; SP.append(light('SPOT',(x+w/2,-6.5,z+2.5),330,(1.,.92,.80),.3,(x+w/2,0,z+h/2),spot_size=.36,spot_blend=.6))
    light('AREA',(0,-7,6),420,(1.,.80,.58),4.,(0,0,4)); light('AREA',(0,Y-5,Z-4.),900,(1.,.62,.32),2.,(0,Y,Z)); light('AREA',(5,4,6),500,(.45,.6,1.),3.,(0,0,4)); fl=light('AREA',(0,-8,12),0,(1.,.6,.35),6.,(0,2,5))
    for i,y in enumerate((3.,6.)): bulbs((-7,y,6.9+i),(7,y,6.9+i),.6,25,.06,st=15.)
    FT=[t0-.3+.42*i for i in range(26)]; rr=random.Random(3); spots=[(rr.choice((-1,1))*rr.uniform(5,17),52+rr.uniform(-4,4),rr.uniform(17,33),x,i%5) for i,x in enumerate(FT)]; fireworks(spots,7.5,24.,170,2.2); confetti(1500,(0,1.5,6),(9,11,13),.028,5,.9,None,.25); cam=camera(33,10,5.)
    def up(t):
        u=t-t0; m=min(0,(t-T(57.0))*1.0); set_(-1 if t<T(57.30) else -1+ss(T(57.30),T(57.30)+.22,t),0 if t<T(57.3) else (t-T(57.3))); k=ss(T(58.75),T(59.62),t); e=(t-T(59.6))/8.
        A0=np.array((lerp(-1.6,.8,ss(-.3,3,u)),lerp(-.6,.8,ss(0,2.6,u)),lerp(7.4,8.9,ss(0,2.8,u)))); B0=np.array((lerp(-.75,.75,ss(0,1,e)),-10.6+1.0*max(0,e),lerp(3.6,4.5,ss(0,1,e)))); L=lerp(A0,B0,k)+shake(t,.02); T_=lerp(np.array((0,Y,Z-.35)),np.array((0,.6,5.05)),k); f=np.zeros(3)
        look(cam,L,T_,.03*math.sin(u*.8)*(1-k)); cam.data.dof.focus_distance=lerp(float(np.linalg.norm(L-np.array((0,Y,Z)))),float(abs(L[1])),k); cam.data.dof.aperture_fstop=lerp(3.,8.,k); 
        for l,a,b in zip(SP,TM,EN): l.data.energy=300+1300*ss(a-.08,a+.10,t)*(1-ss(b,b+.25,t))
        fl.data.energy=1500*sum(math.exp(-(t-x)*5) for x in FT if t>x)
    return up
