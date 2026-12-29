from deco import *; from gente import *; import plan
def build():
    s=reset(.35); bloom(s,.45,1.6,.55); gradsky(top=(.006,.014,.045),hor=(.08,.07,.12),haze=.3); t0=plan.S['s7']; F=plan.F7
    plane(60,80,tx('PavingStones128',.45,rough=.42,mul=(.7,.6,.52)),(0,25,0)); cs=[(.72,.38,.02),(.04,.26,.50),(.68,.10,.06),(.08,.38,.28),(.70,.18,.34),(.80,.62,.36)]
    for i in range(6):
        for sg in(-1,1): e=facade(0,5.6,5.8+.5*((i*7+sg)%3),0,cs[(i+(sg>0)*3)%6],seed=20+i*2+(sg>0)); e.location=(sg*3.7,1.+i*5.7,0); e.rotation_euler=(0,0,-sg*math.pi/2)
    for i in range(8): y=.5+i*3.2; bulbs((-3.3,y,4.5),(3.3,y+.6,4.6),.5,13,.05,st=15.,col=[(1.,.55,.2),(1.,.75,.35),(1.,.35,.15)][i%3])
    for i in range(3): # guirnaldas de banderines amarillo, azul y rojo
        y=2.+i*4.5; p=catenary((-3.3,y,4.0),(3.3,y,4.0),.45,21); curve(p,.006,pbr('h',(.6,.6,.6),.8))
        for k in range(20): 
            m=(p[k]+p[k+1])/2; mesh('bd',[p[k]+[.03,0,0],p[k+1]-[.03,0,0],m-[0,0,.34]],[(0,1,2)],pbr('b',[(.90,.62,.01),(.01,.05,.32),(.65,.02,.04)][k%3],.7,Emission_Color=[(.90,.62,.01),(.01,.05,.32),(.65,.02,.04)][k%3],Emission_Strength=.12))
    light('AREA',(0,3,5.6),520,(1.,.66,.36),4.,(0,4,0)); light('AREA',(0,14,6),900,(1.,.60,.30),6.,(0,14,0)); light('AREA',(-2.2,-3.,3.4),240,(1.,.80,.58),1.5,(0,3.,2.6)); light('AREA',(2.2,6.5,3.),190,(.5,.62,1.),2.,(0,2.,1.6))
    fg=flag('Colombia',1.55,(-1.15,4.3,2.05),0,4.6,.6,1.2,.05,freq=1.35)
    kinds=[('male',1.76,(.80,.78,.70),(.05,.07,.14)),('female',1.62,(.75,.10,.12),(.05,.06,.12)),('male',1.72,(.10,.24,.42),(.14,.10,.07)),('female',1.60,(.85,.55,.05),(.04,.05,.10)),('male',1.78,(.10,.30,.18),(.05,.05,.07)),('female',1.65,(.55,.10,.36),(.08,.07,.10)),('male',1.70,(.7,.32,.06),(.05,.06,.12)),('female',1.58,(.75,.72,.66),(.10,.05,.06))]
    XY=[(-.85,2.1),(-.1,2.6),(.80,2.2),(-1.6,3.4),(1.6,3.5),(.35,5.6),(-.75,5.9),(1.35,6.3)]; H=[]
    for i,(sx,h,tp,lg) in enumerate(kinds):
        p=person(sx,'young',h,tp,lg); q=None
        if sx=='female': q=longhair(p,.28)
        if i in(0,4): e=empty(); vh=vueltiao(e,.185); vh.location=(0,p.V[p.V[:,2]>p.h-.2][:,1].mean(),p.h-.115); q=e
        H.append((p,q))
    confetti(1500,(0,3.5,2.6),(6,9,5.4),.017,5,.7,F,.3); fireworks([(-2.,60,30,t0-.3,1),(3,62,34,t0+.5,0),(-3,60,36,t0+1.1,3),(2,60,30,F-.35,1)],10,20.,180,2.6,None,F)
    for h_ in HAND[:]: pass
    cam=camera(32,6,3.2); fl=HAND  # la bandera sigue viva mientras todo se congela
    def up(t):
        k=min(t,F)
        for i,((p,q),(x,y)) in enumerate(zip(H,XY)):
            b=abs(math.sin(k*3.75+i*1.1)); ground(p,cheer(i*1.3,k),x,y,.05*b,math.pi+.25*math.sin(i*2.1)); 
            if q: attach(q,p)
        u=t-t0; g=max(0,t-F); e=ss(0,1.9,u); L=np.array((lerp(-.75,.35,e),lerp(-3.7,-2.5,e),lerp(1.35,2.0,e)))+shake(min(t,F),.018); L=L+np.array((.10,.55,.04))*out(0,.9,g); look(cam,L,(lerp(.0,.05,e),4.,lerp(2.55,2.35,e)),.03*math.sin(u*1.5)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((0,3.6,2.4)))); 
    return up
