from deco import *; import plan
def build():
    s=reset(.25); bloom(s,.45,1.6,.55); world(.55,'wooden_lounge',(.30,.38,.62),1.2); F0=plan.F0
    wd=tx('WoodFloor040',1.6,rough=.55,mul=(.75,.62,.5),Coat_Weight=.3,Coat_Roughness=.2); box((0,.10,-.03),(2.4,1.35,.06),wd,.01)
    # pared con ventana a la noche
    W=tx('PaintedPlaster017',1.1,col=(.045,.13,.20)); Y=.86; a,b,c,d=-.62,.20,.30,1.42
    for q,w in(((-1.6,Y,.8),(1.96,.12,3.)),((1.1,Y,.8),(1.8,.12,3.)),(((a+b)/2,Y,-.35),(b-a,.12,1.3)),(((a+b)/2,Y,2.0),(b-a,.12,1.16))): box(q,w,W,0)
    tr=tx('PaintedWood007A',2.,col=(.62,.50,.34),bump=.5)
    for x in(a,b): box((x,Y-.05,(c+d)/2),(.055,.09,d-c+.06),tr,.006)
    for z in(c,d): box(((a+b)/2,Y-.05,z),(b-a+.06,.09,.055),tr,.006)
    box(((a+b)/2,Y-.02,(c+d)/2),(.03,.04,d-c),tr,.004); box(((a+b)/2,Y-.02,(c+d)/2+.12),(b-a,.04,.03),tr,.004)
    q=M('cielo'); z=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs['Position']}).outputs[2]; q.emit(q.ramp(q.math('MULTIPLY',z,1/26.),(0,(.10,.10,.17)),(.3,(.020,.045,.12)),(1,(.004,.010,.035))),1.); plane(90,60,q.m,(0,46,14),(math.pi/2,0,0))
    r=np.random.default_rng(2)
    for i in range(46): w,h=r.uniform(1.6,4),r.uniform(3.,11.); g=Geo(); g.box((r.uniform(-26,26),r.uniform(28,42),h/2-5),(w,w,h)); g.obj('ed',winmat(i,(1.3,1,1.3),5.,.5))
    fireworks([(-3.6,36,9,-.35,1),(1.2,38,11,.25,0),(-6.5,36,7.,.9,2),(-1.6,34,10.5,1.5,3),(3.2,36,8.5,2.1,1),(-4.6,37,11,2.7,4),(-.4,35,8,3.3,2),(-6,36,10.5,3.9,1),(1.8,37,10.5,4.5,3),(-3,35,9.5,5.1,0)],4.2,26.,170)
    # cortinas, bombillos y objetos
    for sx,x in((-1,a-.10),(1,b+.06)):
        n=70; V=[]; 
        for zz in(1.55,.12): V+=[(x+.20*(i/(n-1)-.5),Y-.13-.018*math.sin(i*.72)*(1.3 if zz<1 else .8),zz) for i in range(n)]
        mesh('cort',V,[(i,i+1,n+i+1,n+i) for i in range(n-1)],pbr('ct',(.34,.02,.025),.75,Sheen_Weight=.6),True)
    bulbs((-1.0,Y-.16,1.02),(.95,Y-.16,1.12),.22,17,.017,st=26.)
    ck,set_=clock(.15,roman=False); ck.location=(.47,Y-.10,.78)
    tt,arm=turntable(); vn=vinyl(.15); vn.location=(0,0,.115)
    for k,(x,y,rz) in enumerate(((-.42,.26,.3),(.52,.30,-.2))): gltf('brass_candleholders',(x,y,0),rz,h=.28) if k==0 else gltf('potted_plant_01',(x,y,0),rz,h=.34)
    for i in range(4): box((-.47+.006*i,-.06-.012*i,.004+.0045*i),(.31,.31,.0035),imgmat(label((('FIESTA',0.,.16),),[(20,60,110),(200,140,40),(150,30,35),(30,90,70)][i]),.6),.0006,None,.2+.16*i)
    light('POINT',(-.42,.24,.36),5.,(1.,.48,.16),.02); light('AREA',(.75,-.7,1.15),26,(1.,.70,.42),.35,(0,0,.1)); light('AREA',(-1.1,-.3,.8),9,(.35,.55,1.),.6,(0,0,.15)); light('AREA',(-.2,Y-.2,1.3),12,(.55,.70,1.),.7,(0,0,.1)); fl=light('AREA',(-.2,Y+.5,1.0),0,(1.,.6,.35),.8,(0,0,.1))
    confetti(420,(0,.25,.75),(1.5,1.1,1.5),.0062,3,.22,F0,.5)
    B=[flag(n,.155,(0,0,0),0,.42,i*1.3,.9,.14) for i,n in enumerate(('Mexico','Colombia','Venezuela','Republica_Dominicana'))]
    POS=[(-.292,-.20,.335),(.035,-.20,.335),(-.292,-.20,.085),(.035,-.20,.085)]
    cam=camera(38,.8,4.)
    def up(t):
        k=min(t,F0); jit=(math.sin(k*2*math.pi*.555)*.004); a_=-.33-.018*k+jit; w=k*2*math.pi*.62
        if t>F0-.42: u=min(1,(t-F0+.42)/.42); a_+=.20*u+.05*math.sin(u*34)*(1-u*.4); w+=-.9*math.sin(u*9)*(1-u)
        arm.rotation_euler=(0,0,a_); vn.rotation_euler=(0,0,-w); set_(-3+k/60.,37+k)
        fl.data.energy=38*sum(math.exp(-(k-x)*5) for x in(.25,.9,1.5,2.1,2.7,3.3,3.9,4.5,5.1) if k>x)
        for i,(e,p) in enumerate(zip(B,POS)):
            v=t-F0-.14-.09*i; s_=0 if v<=0 else 1+2.0*math.exp(-v*9)*math.sin(v*16)*.10-(1-min(1,v/.12))**2; e.scale=(max(s_,1e-4),)*3; e.location=(p[0],p[1],p[2]-.18*(1-min(1,max(0,v)/.12)))
        u=out(0,1.55,t); v=ss(1.4,5.6,t); f=out(F0,F0+.55,t); g=max(0,t-F0)
        L=np.array((lerp(.50,.16,u),lerp(-1.95,-.72,u),lerp(1.02,.50,u)))+np.array((-.34,.07,.03))*v; Tg=np.array((lerp(-.03,.02,u),lerp(.4,.0,u),lerp(.50,.14,u)))
        L=lerp(L,np.array((.03-.05*g,-1.36+.05*g,.62)),f); Tg=lerp(Tg,np.array((.0,.02,.285)),f); sh=shake(t,.0022)+shake(t*4,.012*math.exp(-g*6)*(t>F0)); look(cam,L+sh,Tg,.03*math.sin(t*.9)*(1-f)); fd=float(np.linalg.norm(L-np.array((.03,-.03,.12)))); cam.data.dof.focus_distance=fd if f<.5 else 1.17; cam.data.dof.aperture_fstop=lerp(3.2,7.,f)
    return up
