from lib import *; import plan
def build():
    s=reset(.9); bloom(s,.42,1.3,.6); gradsky(top=(.005,.013,.036),hor=(.050,.075,.125),haze=.25); s.eevee.volumetric_end=2200
    fogbox((0,500,45),(2200,1500,110),.0007,zfall=45,emi=.12)
    light('SUN',(0,0,0),.9,(.6,.74,1.),.02,(.5,.6,-.5)); sea(2200,(0,330,0),12,100,.5,6.,rough=.07)
    R=random.Random(8); ground=pbr('muelle',(.10,.10,.105),.85); st=pbr('acero',(.16,.20,.26),.45,.6); W=glow('foco',(1.,.72,.42),60.); redl=glow('baliza',(1.,.05,.03),40.); Y0=620
    g=Geo(); g.box((0,Y0+300,1.2),(1700,600,4.4)); g.obj('suelo',ground)
    # grúas portuarias
    G=Geo(); Lm=Geo(); Bl=Geo()
    for i,x in enumerate((-250,-150,95,185,290)):
        y=Y0+14; k=1+.1*math.sin(i*2.3)
        for a in(-9,9):
            for b in(0,20): G.box((x+a,y+b,18*k),(1.5,1.5,33*k))
            G.box((x+a,y+10,34*k),(1.4,22,1.6)); G.box((x+a,y+10,14*k),(1.,22,1.))
        G.box((x,y,34*k),(19,1.5,1.6)); G.box((x,y+20,34*k),(19,1.5,1.6)); G.box((x,y-16,37*k),(3.,74,2.2)); G.box((x,y+18,42*k),(10,14,6)); G.tube((x,y,37*k),(x,y+3,62*k),.7,n=6); G.tube((x,y+3,62*k),(x,y-48,38*k),.28,n=5); G.tube((x,y+3,62*k),(x,y+24,38*k),.28,n=5); G.box((x,y-22,33*k),(4,3,2)); 
        for yy in(-40,-20,2): Lm.box((x,y+yy,35.6*k),(1.6,1.2,.5))
        Bl.box((x,y+3,63*k),(.9,.9,.9))
    G.obj('gruas',st); Lm.obj('lum',W); Bl.obj('bal',redl)
    cols=[pbr('ct%d'%i,c,.55,.2) for i,c in enumerate([(.20,.04,.03),(.03,.09,.18),(.20,.20,.19),(.16,.09,.03),(.03,.12,.10)])]; gs=[Geo() for _ in cols]
    for x in np.arange(-340,350,13.5):
        for y in(Y0+46,Y0+54,Y0+62):
            for z in range(R.choice([0,1,2,3,4])): gs[R.randrange(5)].box((x,y,4.7+z*2.7),(12.2,2.5,2.6))
    for q,m in zip(gs,cols): q.obj('cont',m)
    # naves y tanques
    q=M('nave'); P=q.coord('Object'); wv=q.n('ShaderNodeTexWave',ins={'Vector':P,'Scale':.55},bands_direction='X').outputs[1]; z=q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs[2]; q.bsdf(Base_Color=q.mix(q.noise(P,.08,6.),(.22,.24,.27),(.08,.085,.10)),Roughness=.6,Normal=q.bump(wv,.5,.4),Emission_Color=(1.,.6,.3),Emission_Strength=q.math('MULTIPLY',.07,q.math('POWER',2.718,q.math('MULTIPLY',z,-.12)))); g=Geo(); lm=Geo()
    for i in range(11):
        x=-400+i*80+R.uniform(-8,8); y=Y0+105+(i%3)*36; w,d,h=66,46,R.uniform(13,19); g.box((x,y,3+h/2),(w,d,h)); g.prism([(-w/2,h),(0,h+7),(w/2,h)],-d/2,d/2,Matrix.Translation((x,y,3))@Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))))
        for k in(-22,0,22): lm.box((x+k,y-d/2-.6,3+h*.8),(1.6,.6,.7))
    for x in(-520,-480,-445,430,470,512): g.lathe([(16,3),(16,20),(12,23),(0,24)],(x,Y0+75,0),28)
    g.obj('naves',q.m); 
    for i in range(16): x=-560+i*75; g=lm; g.box((x,Y0+4,24),(2.6,.8,1.)); 
    lm.obj('lums',W); p=Geo(); [p.tube((-560+i*75,Y0+5,3),(-560+i*75,Y0+5,24),.3,n=6) for i in range(16)]; p.obj('post',st)
    # ciudad y lomas detras
    import city; C=city.City(11); 
    for r_ in range(7):
        x=-800
        while x<800: w=R.uniform(16,32); h=R.choice([10,14,17,24,30])+(R.uniform(15,45) if R.random()<.12 else 0); C.bld(x,Y0+300+r_*46+R.uniform(-8,8),w,18,h,0,z0=3+r_*4.); x+=w+R.uniform(1,14)
    C.done()
    # buque mercante
    g=Geo(); m=Matrix.Translation((70,Y0-26,0)); hull=[np.array([(x,-b,-2),(x,-b*1.02,9+u),(x,b*1.02,9+u),(x,b,-2)]) for x,b,u in((-78,7,1),(-72,11,.3),(50,11,.3),(70,6,2),(82,.6,4))]; g.loft(hull); g.box((-62,0,19),(15,18,20)); g.box((-64,0,31),(9,20,4)); g.tube((-70,0,28),(-70,0,38),2.4); o=g.obj('buque',pbr('buque',(.12,.045,.04),.5,.2)); o.matrix_world=m; g=Geo(); [g.box((-54.3,y,z_),(.3,1.2,.9)) for y in range(-8,9,3) for z_ in(13,17,21,25)]; o=g.obj('ojo',glow('ojo',(1.,.8,.5),14.)); o.matrix_world=m
    # impactos lejanos: solo luz, bola breve y humo
    t0=plan.S['s2c']; H=[(.10,-215,150),(.36,130,175),(.62,-60,205),(.86,265,165),(1.10,-330,190),(1.32,30,150),(1.55,205,215),(1.80,-140,170)]; X=[]
    for i,(a,x,y) in enumerate(H):
        l=light('POINT',(x,Y0+y,42),0,(1.,.50,.20),14.); l.data.use_shadow=i in(0,2,5); q=M('b%d'%i,True); lw=q.n('ShaderNodeLayerWeight',ins={0:.5}).outputs[1]; G_=q.driver(); nz=q.noise(q.coord(),2.2,5.); q.emit(q.ramp(nz,(.35,(1.,.24,.05)),(.7,(1.,.72,.36))),G_,q.math('POWER',q.math('SUBTRACT',1.,lw),1.8)); g=Geo(); g.lathe([(0,-1),(.5,-.86),(.86,-.5),(1,0),(.86,.5),(.5,.86),(0,1)],(0,0,0),20); o=g.obj('bola',q.m,True,loc=(x,Y0+y,18)); X.append((t0+a,l,o,G_))
        if i in(0,1,2,3,6): smoke((x,Y0+y+6,3),62,185,.085,(.085,.09,.105),seed=i,t0=t0+a-.9,grow=1.5)
    c=camera(62,650,5.6)
    def up(t):
        u=t-t0; k=u/2.36; sh=0
        for a,l,o,G_ in X:
            d=t-a; p=(1-math.exp(-d*40))*math.exp(-d*4.2) if d>0 else 0; fl=.16*math.exp(-d*.7)*(1+.35*math.sin(d*23+a)) if d>0 else 0; l.data.energy=2.6e6*(p*1.7+fl); G_.default_value=46*p+.5*fl; o.scale=[max(.01,17*(1-math.exp(-d*9))) if d>0 else .01]*3; o.hide_render=d<=0 or d>1.4; sh+=p
        look(c,np.array((lerp(-34,16,k),lerp(-35,25,k),lerp(13,17,k)))+shake(u,.10+.28*min(sh,1.5)),(lerp(-24,-6,k),Y0+60,lerp(48,44,k)))
    return up
