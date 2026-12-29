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
    gltf('potted_plant_01',(-1.32,-.42,0),.4,h=.72); gltf('potted_plant_01',(1.36,-.40,0),1.6,h=.60); bulbs((-3.4,-.25,3.1),(3.4,-.25,3.1),.28,19,.032,st=7.)
    A_=person('female','old',1.56,(.42,.10,.16),(.1,.08,.1),hair=(.16,.15,.15),skirt=(.14,.10,.22)); B_=person('male','young',1.75,(.10,.22,.34),(.04,.05,.09)); sil=[]
    fireworks([(-7,40,17,t0-.2,1),(6,42,20,t0+.8,2),(-4,40,22,t0+1.6,0),(8,41,17,t0+2.4,3)],7,18.,150); confetti(220,(0,-1.4,1.7),(3.,2.2,3.4),.013,9,.35,None,.2); cam=camera(38,5,3.4)
    G=.150; ANG={}
    def base(d,t=0.):
        P={}; P['spine05']=rx(.10 if d>0 else .02); P['spine03']=rx(.07 if d>0 else .03); P['neck01']=rx(.12)@rz(.18*(1 if d>0 else -1)); P['head']=rx(.24 if d>0 else .10)@ry(.20 if d>0 else -.14); return grip(P,.10,-.10)
    ground(A_,base(-1),-G,.02,.10,math.pi/2+.10); ground(B_,base(1),G,.02,.10,-math.pi/2+.10); za=A_.Tg[0][2]-A_.head[0][2]; zb=B_.Tg[0][2]-B_.head[0][2]
    for d,H,rt,yw,x,z in((1,B_,(G,.02,zb),-math.pi/2+.10,-G-.035,1.22),(-1,A_,(-G,.02,za),math.pi/2+.10,G+.045,1.17)):
        for q,g in(('L',1),('R',-1)):
            wy=(H.head[H.ix['upperarm01.'+q]]@rz(yw).T)[1]; tg=np.array((x,.02+.115*np.sign(wy),z+(.07 if q=='L' else -.05))); ANG[d,q],er=reach(H,q,rt,yw,base(d),tg,(-1.15 if d>0 else -.95,g*.35,g*1.2,0.)); print('abrazo',d,q,np.round(ANG[d,q],2),'error m',round(er,3))
    def hug(d,t,op):
        P=base(d); b=.012*math.sin(t*2.1+d)
        for q,g in(('L',1),('R',-1)): a=ANG[d,q]; P['upperarm01.'+q]=rx(a[0]+b-.05*op)@ry(a[1]+g*.35*op); P['lowerarm01.'+q]=ry(a[2]*(1-.45*op))@rx(a[3]); P['wrist.'+q]=WR[d,q]
        return P
    WR={}
    for d,H,x0,yw in((1,B_,G,-math.pi/2+.10),(-1,A_,-G,math.pi/2+.10)):
        for q in 'LR':
            best=None
            for a in np.linspace(-1.3,1.3,9):
                for b in np.linspace(-1.3,1.3,9):
                    WR[d,'L']=WR.get((d,'L'),np.eye(3)); WR[d,'R']=WR.get((d,'R'),np.eye(3)); WR[d,q]=ry(a)@rx(b); ground(H,hug(d,t0,0),x0,.02,.10,yw); f=H.at('finger3-3.'+q); w=H.at('wrist.'+q); bx=-d*G; c=(f[0]-(bx-d*.10))**2+((f[1]-.02)*.7)**2+.35*(f[2]-w[2]+.02)**2+.004*(a*a+b*b)
                    if best is None or c<best[0]: best=(c,a,b,f,w)
            WR[d,q]=ry(best[1])@rx(best[2]); print('abrazo mano',d,q,[np.round(z,3).tolist() for z in best])
    def up(t):
        u=t-t0; sw=.018*math.sin(u*1.5); k=ss(-.2,.55,u); gp=lerp(.27,G,k); ground(A_,hug(-1,t,1-k),-gp+sw,.02,.10,math.pi/2+.10); ground(B_,hug(1,t,1-k),gp+sw,.02,.10,-math.pi/2+.10)
        e=ss(-.3,3.9,u); L=np.array((lerp(-1.15,.42,e),lerp(-6.0,-4.1,e),lerp(1.15,1.50,e)))+shake(t,.008); look(cam,L,(0,0,lerp(1.62,1.52,e)),.015*math.sin(u)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((0,0,1.3)))); cam.data.dof.aperture_fstop=1.8; set_(-5+u/60,20+u)
    return up
