from deco import *; from gente import *; import plan
def build():
    s=reset(.35); bloom(s,.45,1.6,.55); world(.55,'the_sky_is_on_fire',(.55,.52,.80),math.radians(120)); t0=plan.S['s11a']; e,z0=casa_rd(col2=(.55,.05,.035))
    plane(60,60,tx('Grass004',.45,mul=(.62,.72,.42)),(0,8,-.02)); g=Geo(); g.box((0,-7.2,-.0),(1.9,10,.03)); g.obj('camino',tx('PavingStones070',.6,rough=.7,mul=(1.,.72,.55)),bevel=.01)
    for sx in(-1,1): grass((sx*3.1,-4.2,0),4.2,5.,5200,.16,3+sx,(.07,.17,.04)); flowers((sx*2.0,-2.35,0),1.7,.55,90,.42,seed=5+sx); flowers((sx*1.45,-5.4,0),.5,2.2,60,.34,seed=9+sx)
    # cerca
    tr=tx('PaintedWood007A',1.,col=(.85,.84,.80)); g=Geo()
    for sx in(-1,1):
        for k in range(17): x=sx*(1.25+k*.2); g.prism([(-.05,0),(.05,0),(.05,.70),(0,.78),(-.05,.70)],-.012,.012,TR(x,-4.3,0)@RX(math.pi/2))
        for z in(.22,.56): g.box((sx*2.9,-4.27,z),(3.4,.03,.06))
    g.obj('cerca',tr); [palm((x,y,0),h,(l,0),i+2) for i,(x,y,h,l) in enumerate(((-4.3,1.5,6.8,-.7),(4.6,2.5,7.6,.8),(-6.,7,8.4,.6),(6.5,9,8.8,-.5),(2.4,9.5,9.,.5)))]
    bulbs((-3.1,-2.12,2.55),(3.1,-2.12,2.55),.16,23,.036,st=7.); bulbs((-3.4,-4.3,2.2),(0,-2.15,2.95),.25,12,.034,st=7.); bulbs((3.4,-4.3,2.2),(0,-2.15,2.95),.25,12,.034,st=7.)
    light('AREA',(0,1.4,z0+2.3),190,(1.,.60,.27),1.6,(0,1.2,0)); light('AREA',(0,2.4,z0+1.3),130,(1.,.62,.28),1.2,(0,-3,.8)); light('AREA',(0,-1.0,z0+2.2),60,(1.,.66,.34),2.5,(0,-1.6,0)); light('AREA',(-3.4,-8.5,3.6),50,(1.,.74,.50),1.6,(0,-2.,1.2)); light('AREA',(4.,-6.,3.),80,(.5,.6,1.),2.,(0,-2.,1.))
    W=person('female','young',1.64,(.72,.10,.08),(.04,.08,.20),(.30,.16,.09),shoes=(.6,.55,.5)); hr=longhair(W,.27); su=gltf('vintage_suitcase',(0,0,0),0,h=.48); 
    dk=lambda c:tuple(.16*x for x in c); per=lambda a,b,h,top,legs,skin,hair=(.02,.014,.01),skirt=None:person(a,b,h,dk(top),dk(legs),dk(skin),hair=dk(hair),skirt=dk(skirt) if skirt else None)
    fam=[(per('female','old',1.55,(.82,.62,.20),(.1,.1,.1),(.27,.14,.08),hair=(.22,.21,.20),skirt=(.12,.16,.34)),-.30,.0,1.),(per('male','child',1.18,(.10,.35,.60),(.10,.08,.06),(.27,.14,.08)),-.50,.45,1.35),(per('female','child',1.10,(.85,.30,.42),(.7,.7,.7),(.30,.16,.09),skirt=(.80,.24,.38)),.48,.62,1.3),(per('male','young',1.74,(.80,.80,.76),(.06,.08,.14),(.27,.14,.08)),.32,-.55,.95)]
    fireworks([(-10,60,22,t0+.4,1),(9,62,26,t0+1.4,0),(-6,60,28,t0+2.4,3)],8,16.,150); confetti(300,(0,-3.,2.),(4.5,4.,4.),.013,6,.4,None,.2); fd=flag('Republica_Dominicana',.50,(.70,-1.95,2.02),-.0,None,.9,1.,.04); cam=camera(35,5,1.4)
    def up(t):
        u=t-t0; yw=-6.1+1.45*ss(-.2,2.6,u); k=1-ss(1.9,2.6,u); P=walk(u*1.0,k*.85); P['upperarm01.R']=rx(.03)@ry(-.80); P['lowerarm01.R']=rx(-.06); lift=ss(1.8,2.5,u)
        if lift>0:
            for d,g_ in(('L',1),): P['upperarm01.'+d]=rx(-1.25*lift)@ry(g_*(.66-.25*lift)); P['lowerarm01.'+d]=rx(-.30)
        ground(W,P,.02,yw,.015,math.pi); attach(hr,W); hd=W.at('finger3-1.R'); su.location=(hd[0]+.07,hd[1]+.02,max(.02,hd[2]-.55)); su.rotation_euler=(.05*math.sin(u*6.28)*k,0,math.pi/2)
        for i,(H,x,dl,sp) in enumerate(fam):
            v=max(0,u-.15-.0*dl); y=.55-dl*-.6-sp*1.55*v; ye=[-3.70,-3.45,-3.35,-2.05][i]; run=1-ss(ye+.5,ye-.02,y) if False else 1.; y=max(y,ye); mv=ss(ye,ye+.45,y); z=z0 if y>-1.75 else lerp(z0,.015,min(1,(-1.75-y)/.62)); P=walk(u*1.75*(1.25 if i in(1,2) else 1.)+i*.31,.25+.95*mv,lean=.10*mv+.02); a=ss(.25,1.4,u)*(1.05 if i!=3 else .8)
            for d,g_ in(('L',1),('R',-1)): sw=.12*math.sin(u*11+i+g_); P['upperarm01.'+d]=rx((-1.35 if i!=3 else -2.2)*a+sw)@ry(g_*(.62-.38*a)); P['lowerarm01.'+d]=rx(-.35)
            ground(H,P,x*lerp(.6,1.35,ss(.5,-2.5,y)) if y<.5 else x*.6,y,z,0)
        q=ss(-.3,4.1,u); L=np.array((lerp(-.75,.62,q),lerp(-10.1,-8.0,q),lerp(1.05,1.62,q)))+shake(t,.010); look(cam,L,(0,-2.,lerp(1.55,1.42,q)),.012*math.sin(u)); cam.data.dof.focus_distance=float(abs(L[1]-yw-.6)); 
    return up
