from deco import *; import plan
def build():
    s=reset(.30); bloom(s,.5,1.5,.6); gradsky(top=(.006,.014,.05),hor=(.08,.08,.15),haze=.3); t0=plan.S['s8a']
    st=tx('Bricks076C',.5,mul=(.8,.62,.5)); tr=tx('Concrete034',.5,col=(.60,.52,.42)); R=2.; box((0,1.2,-1.),(6.4,1.8,16),st,0); q=Geo(); q.lathe([(R*1.20,0),(R*1.22,.22),(R*1.34,.30),(R*1.45,.22),(R*1.46,0)],(0,.30,0),96,RX(math.pi/2)); q.obj('marco',tr,True)
    ck,set_=clock(R,None,True,face=(240,226,190),em=.55); ck.location=(0,.10,0)
    for z in(3.5,-3.4): box((0,.2,z),(6.9,.6,.35),tr,.05); 
    for x in(-2.9,2.9): box((x,.2,0),(.55,.4,6.6),tr,.05)
    for i in range(16): a=i*math.pi/8; ball(.07,glow('bm',(1.,.6,.25),22.),(R*1.30*math.cos(a),-.06,R*1.30*math.sin(a)),None,12)
    r=np.random.default_rng(5)
    for i in range(50): w,h=r.uniform(3,7),r.uniform(6,20); g=Geo(); g.box((r.uniform(-60,60),r.uniform(40,80),h/2-24),(w,w,h)); g.obj('ed',winmat(i,(.7,1,.7),5.,.5))
    light('AREA',(-3.5,-5,2.5),420,(1.,.72,.42),2.,(0,0,0)); light('AREA',(4,-3.5,-3),240,(.45,.6,1.),2.,(0,0,0)); fl=light('AREA',(-6,-6,5),0,(1.,.5,.3),3.,(0,0,0)); fireworks([(-13,34,8,t0-.3,1),(13,36,4,t0+.4,2),(-14,35,0,t0+.9,0),(12,34,10,t0+1.4,3)],7,24.,160)
    confetti(420,(0,-2.4,0),(6,3.4,9),.035,9,.9,None,.25); cam=camera(34,6,3.)
    def up(t):
        u=t-t0; k=ss(-.2,2.2,u); tk=math.floor(t*2)/2; f=t*2-math.floor(t*2); set_(-5+.0,(tk+min(1,f/.18)*.5)*6-0); L=np.array((lerp(-2.4,.9,k),lerp(-6.4,-5.9,k),lerp(-2.6,-.3,k)))+shake(t,.02); look(cam,L,(lerp(.1,0,k),0,lerp(.5,.35,k)),lerp(-.13,.05,k)); cam.data.dof.focus_distance=float(np.linalg.norm(L)); fl.data.energy=900*sum(math.exp(-(t-x)*5) for x in(t0+.4,t0+.9,t0+1.4) if t>x)
    return up
