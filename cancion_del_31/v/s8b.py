from deco import *; from gente import *; import plan
def build():
    s=reset(.35); bloom(s,.5,1.5,.6); gradsky(top=(.005,.012,.045),hor=(.05,.06,.12),haze=.3); t0=plan.S['s8b']
    plane(30,30,tx('PavingStones128',.5,rough=.38,mul=(.6,.55,.52)),(0,-4,0)); wl=tx('PaintedPlaster017',.55,col=(.10,.24,.42)); H=4.; wt=1.5; ht=2.45
    for q,w in(((-3.75-.0,0,H/2),(6,.3,H)),((3.75,0,H/2),(6,.3,H)),((0,0,(H+ht)/2),(wt,.3,H-ht))): box(q,w,wl,0)
    tr=tx('PaintedWood007A',1.,col=(.80,.74,.60)); [box((x,-.12,ht/2),(.15,.2,ht),tr,.01) for x in(-wt/2-.05,wt/2+.05)]; box((0,-.12,ht+.07),(wt+.32,.22,.15),tr,.01); box((0,-.2,.05),(2.1,.8,.10),tx('Concrete034',.8),.02)
    for sg in(-1,1): e=empty((sg*wt/2,.10,.1)); e.rotation_euler=(0,0,sg*-1.85 if sg>0 else 1.85); m=tx('PaintedWood007A',1.,col=(.40,.07,.04)); box((-sg*wt/4,0,1.15),(wt/2,.05,2.28),m,.006,e)
    # interior calido con arbolito y reloj
    warm=tx('PaintedPlaster017',.7,col=(.85,.50,.20)); box((0,4.2,1.6),(6,.1,3.4),warm,0); box((0,2.1,3.0),(6,4.2,.05),warm,0); box((-2.6,2.1,1.5),(.05,4.2,3.2),warm,0); box((2.6,2.1,1.5),(.05,4.2,3.2),warm,0); plane(6,4.2,tx('WoodFloor040',.8,rough=.5),(0,2.1,.10)); ck,set_=clock(.27); ck.location=(-.02,4.08,2.16); set_(-5,20)
    r=np.random.default_rng(3); g=Geo(); [g.tube((.0,0,.25+k*.24),(0,0,.62+k*.24),.42*(1-k/7.5),.05*(1-k/8),18) for k in range(7)]; tree=g.obj('arbol',tx('Grass004',2.,mul=(.25,.6,.3)),loc=(1.45,3.3,.1)); 
    for k in range(60): z=r.uniform(.3,2.0); a=r.uniform(0,6.28); rr=.44*(1-(z-.2)/2.0); ball(.022,glow('lz',[(1.,.3,.1),(1.,.8,.3),(.3,.6,1.)][k%3],18.),(1.45+rr*math.cos(a),3.3+rr*math.sin(a),z+.1),None,8)
    light('AREA',(0,2.4,2.8),210,(1.,.62,.28),2.2,(0,2.,0)); light('AREA',(0,3.6,1.5),95,(1.,.60,.26),1.6,(0,-1.,1.)); light('SUN',(0,0,0),.16,(.4,.55,1.),.2,(.3,1,-.7)); light('AREA',(-3.,-4.,3.2),26,(.40,.55,1.),2.,(0,0,1.))
    gltf('potted_plant_01',(-1.32,-.42,0),.4,h=.72); gltf('potted_plant_01',(1.36,-.40,0),1.6,h=.60); bulbs((-3.4,-.25,3.1),(3.4,-.25,3.1),.28,19,.032,st=16.)
    A_=person('female','old',1.56,(.42,.10,.16),(.1,.08,.1),hair=(.16,.15,.15),skirt=(.14,.10,.22)); B_=person('male','young',1.75,(.10,.22,.34),(.04,.05,.09)); sil=[]
    fireworks([(-7,40,17,t0-.2,1),(6,42,20,t0+.8,2),(-4,40,22,t0+1.6,0),(8,41,17,t0+2.4,3)],7,18.,150); confetti(220,(0,-1.4,1.7),(3.,2.2,3.4),.013,9,.35,None,.2); cam=camera(38,5,3.4)
    def hug(d,t,ph):   # d>0 hijo (brazos por encima), d<0 madre (brazos por la cintura)
        b=.02*math.sin(t*2.1+ph); P={}
        for q,g in(('L',1),('R',-1)): 
            P['upperarm01.'+q]=rx((-1.05 if d>0 else -1.00)+b)@ry(g*.66); P['lowerarm01.'+q]=rz(g*-(1.05 if d>0 else .95))@rx(-.30)
        P['spine05']=rx(.10 if d>0 else .02); P['spine03']=rx(.07 if d>0 else .03); P['neck01']=rx(.12)@rz(.18*(1 if d>0 else -1)); P['head']=rx(.24 if d>0 else .10)@ry(.20 if d>0 else -.14); return grip(P,.3,-.3)
    def up(t):
        u=t-t0; sw=.018*math.sin(u*1.5); k=ss(-.2,.55,u); gp=lerp(.27,.145,k); ground(A_,hug(-1,t,0),-gp+sw,.02,.10,math.pi/2+.10); ground(B_,hug(1,t,1),gp+sw,.02,.10,-math.pi/2+.10)
        e=ss(-.3,3.9,u); L=np.array((lerp(-1.15,.42,e),lerp(-6.0,-4.1,e),lerp(1.15,1.50,e)))+shake(t,.008); look(cam,L,(0,0,lerp(1.62,1.52,e)),.015*math.sin(u)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((0,0,1.3)))); cam.data.dof.aperture_fstop=1.8; set_(-5+u/60,20+u)
    return up
