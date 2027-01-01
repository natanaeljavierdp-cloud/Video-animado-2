"""Tomas del video. Uso: blender -b --python tomas.py -- RECURSOS SALIDA TOMA [s=muestras] [step=n] [pct=n] [f=a,b,c]"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from mundos import *
ar=sys.argv[sys.argv.index('--')+1:]; A,OUT,SHOT=ar[:3]; op=dict(a.split('=') for a in ar[3:]); SP=int(op.get('s',48))
NUB='kloofendal_48d_partly_cloudy_puresky'; CLA='kloofendal_43d_clear_puresky'
def sol(az,hdr=NUB,ev=.85,k=1.): start(A,hdr,k,rot=(-34.2 if hdr==NUB else -36.1)-az,samples=SP,ev=ev)
P=lambda ks:[(a,Vector(b)) for a,b in ks]
def ent(t,t0,d=.22):
    """entrada elástica"""
    x=(t-t0)/d
    return 0 if x<=0 else min(1,x)*(1+.18*math.sin(min(x,2.4)/2.4*math.pi*2)*math.exp(-x*.9)) if x<2.4 else 1
def sacude(t,t0,a=.12,d=5.): q=t-t0; return Vector((math.sin(q*61),math.cos(q*47),math.sin(q*53+1)))*a*math.exp(-q*d) if q>0 else Vector()
# ------------------------------------------------ VARADERO
def V1(a=0.,b=.74):
    sol(-110); varadero(150,520,1.); R=Rotulo('CU')
    def fn(t): k=(t-a)/(b-a); y=170+120*k; x=vxs(y); cam((x+15,y,17-6*k),(x+1+3*k,y+60,2),22,roll=-5+6*k); R.set(t,22,ny=680,fy=960,nw=980,fw=520,k=.75+.25*ent(t,a-.1,.16))
    return fn
def V2(a=2.45,b=3.90):
    sol(-35); varadero(670,730,.45); x0=float(vxs(700)); s=barco(.62); s.location=(x0-1,700,1.85); s.rotation_euler=(D(13),D(-3),D(-72)); s.rotation_mode='XYZ'
    def fn(t): k=(t-a)/(b-a); an=D(-62+34*k); r=31-4*k; cam((x0+2+r*math.cos(an),700+r*math.sin(an),2.2+2.6*k),(x0-1,700,7.2),23,roll=2-3*k)
    return fn
def V3(a=15.6,b=18.9):
    sol(-110); varadero(-60,900,1.3,far=3400); R=Rotulo('CU')
    def fn(t): k=(t-a)/(b-a); e=k*k*(3-2*k); y=-60+190*k; x=vxs(y+60); cam((x+34-16*k,y,20+46*e),(x-8,y+150+60*k,-4),21,roll=-4+5*k); q=1-ss(16.95,17.2,t); R.set(t,21,ny=640,fy=930,nw=980,fw=480,k=ent(t,a+.08)*q); R.show(q>.01)
    return fn
def V4(a=18.9,b=22.9):
    sol(-110); W_=varadero(-6,12,.10,dx=.16); x0=float(vxs(0))-7.; z0=W_.h(x0,0); ye=mat('sue1',(.98,.72,.03),.6); az=mat('tir1',(.02,.25,.75),.35,coat=.4)
    for i,(dx,dy,rz) in enumerate(((-.085,0,14),(.085,.05,-9))): c=chancleta(ye,az,None,i==0); c.location=(x0+dx,dy,W_.h(x0+dx,dy)+.045); c.rotation_euler=(D(2),D(3-6*i),D(rz-8)); c.scale=(1.25,)*3
    # puesto de chancletas
    y1=430.; xr=float(vxs(y1))-9.; zr=W_.h(xr,y1); w=mat('madera_p',(.45,.27,.13),.6,noisec=5.); e=link(bpy.data.objects.new('puesto',None)); e.location=(xr,y1,zr); e.rotation_euler=(0,0,D(-14))
    for x in (-1.15,1.15): tube('poste',[(x,0,-.3),(x,0,2.45)],.05,w,10,e)
    for z in (.75,1.3,1.85): box('liston',(0,0,z+.12),(2.4,.05,.09),w,.012,e)
    b_=sombrilla((0,.1,0),[(.95,.12,.15),(1,1,1),(.02,.35,.8),(1,1,1)],R=1.75,H=3.2); b_.parent=e
    cs=[(.95,.10,.25),(.98,.72,.03),(.03,.55,.75),(.10,.65,.25),(.98,.42,.03),(.55,.12,.65),(.02,.25,.75),(.95,.35,.55)]; r=random.Random(2)
    for j,z in enumerate((.75,1.3,1.85)):
        for i in range(6):
            c0=cs[(i+j*3)%8]; c1=cs[(i*3+j+4)%8]; ms=mat('su%d%d'%(i,j),c0,.6),mat('ti%d%d'%(i,j),c1 if c1!=c0 else (1,1,1),.35,coat=.4)
            for q in (0,1): c=chancleta(*ms,e,q==0); c.location=(-.95+.38*i+(.075 if q else -.075),-.06,z-.06); c.rotation_euler=(D(90+r.uniform(-5,5)),0,D(r.uniform(-5,5))); c.scale=(1.25,)*3
    d=mat('tab',(.98,.96,.9),.6); box('precio',(0,-.09,2.28),(.9,.03,.30),mat('tabla',(.98,.75,.05),.5),.03,e)
    def fn(t):
        if t<20.25: k=(t-a)/1.35; an=D(-118+38*k); r=1.05-.22*k; cam((x0+r*math.cos(an),r*math.sin(an),z0+.42+.1*k),(x0,.1,z0+.07),26,focus=r*1.02,fstop=3.5)
        else:
            k=ss(20.25,21.45,t); q=(t-21.45)/1.45; an=D(-80); p0=Vector((x0+.83*math.cos(an),.83*math.sin(an),z0+.52)); y=lerp(p0.y,y1-5.6,k); x=lerp(p0.x,float(vxs(y))-6.2,min(1,k*6)); z=lerp(p0.z,zr+1.45,k)+2.2*math.sin(math.pi*k); la=ss(0,.12,k); c=Vector((x,y,z))
            if q>0: c=c.lerp(Vector((xr+.45,y1-3.9,zr+1.5)),ss(0,1,q)*.95)
            g=Vector((x0,.1,z0+.07)).lerp(Vector((float(vxs(y+30))-7,y+30,1.2)),la).lerp(Vector((xr,y1,zr+1.5)),ss(.80,1.,k)); cam(c,g,26)
    return fn
def V5(a=22.9,b=25.7):
    sol(-110); varadero(660,860,.5)
    for i,(y,s,rx,rz,dx) in enumerate(((700,.60,13,-75,-2),(741,.52,-12,-102,-3),(778,.62,14,-80,-1),(822,.55,-11,-95,-3),(868,.62,12,-84,0),(915,.6,-12,-96,-1))): o=barco(s); o.location=(float(vxs(y))+dx,y,2.9*s); o.rotation_euler=(D(rx),D(-3),D(rz))
    def fn(t): k=(t-a)/(b-a); y=664+30*k; x=float(vxs(y)); cam((x-17-3*k,y,2.2+5.5*k),(x+1,y+46-6*k,7.5-1*k),22,roll=-2+3*k)
    return fn
TV=28.55
def V6(a=25.7,b=30.45):
    sol(-60); W_=varadero(1070,1135,.5); Y=1100.; xs=float(vxs(Y)); s=barco(.62); cx=xs+13.5; m,he=motor(s); m.scale=(4.2,)*3; m.location=(0,MOT[0],MOT[1]); H=Humo(56); xx,yy,dd=W_.X,W_.Y,W_.d
    def X(t): 
        if t>=TV: return cx
        q=TV-t; return cx+ (6.2*q+4.4*q*q*.5 if q<1.2 else 6.2*1.2+4.4*.72+11.5*(q-1.2))
    def fn(t):
        x=X(t); j=t-TV; br=ss(TV-.25,TV+.1,t); o=math.sin(t*1.5)*(1-br); pit=(-5.5*math.exp(-max(j,0)*2.6)*math.cos(max(j,0)*9) if j>0 else 0); s.location=(x,Y,.12*o+.75*br); s.rotation_euler=(D(pit-2.2*br+1.2*o),D(5*br*(1-math.exp(-max(j,0)*4))+2*math.sin(t*1.1)*(1-br)),D(-90)); he.rotation_euler=(0,min(t,29.35)*38,0)
        v=max(0.,min(1.,(X(t-.05)-x)/.05/11.)); ex=xx-x; ey=np.abs(yy-Y); bow=np.exp(-((ex+11)/2.6)**2-(ey/2.6)**2)*1.1; lad=np.exp(-((ey-2.9-.18*np.maximum(ex+10,0))/1.1)**2)*(ex>-11)*np.exp(-np.maximum(ex-8,0)/26)*.85; est=np.exp(-(ey/3)**2)*(ex>9)*np.exp(-np.maximum(ex-9,0)/24)*.9; attrf(W_.w.data,'estela',np.clip((bow+lad+est)*v+ (np.exp(-((ex+9)/5)**2-(ey/5)**2)*.9*math.exp(-j*1.1) if j>0 else 0),0,1))
        c=path(P([(25.7,(cx-12,Y-31,3.0)),(27.2,(cx-9,Y-29,3.2)),(28.5,(cx+1,Y-25,3.2)),(29.35,(cx+19,Y-9.5,3.6)),(30.5,(cx+17.0,Y-5.0,3.2))]),t); st=Vector((x+MOT[0]*.62,Y,MOT[1]*.62+2.6)); g=Vector((lerp(x-3,cx,ss(27.5,28.5,t)),Y,7.0)).lerp(st,ss(28.65,29.3,t)); cam(c+sacude(t,TV,.22),g,lerp(23,27,ss(28.7,29.5,t)))
        H.set(t,29.12,(x+MOT[0]*.62+.1,Y,MOT[1]*.62+2.9),k=1.45,dur=1.3,rate=30)
    return fn
MOT=(17.6,1.0)
# ------------------------------------------------ PRIMERO DE ENERO
def M1(a=9.8,b=15.6):
    sol(-20,ev=.85); W_=varadero(1480,1530,.3,casas=False); Y=1500.; xo=float(vxs(Y))-24; zo=W_.h(xo,Y)+.5; O=Vector((xo,Y,zo)); pa=mat('pared',(.95,.62,.30),.9,tex='painted_plaster_wall',scale=.4,tint=(1.,.78,.45)); pi=mat('piso',tex='wood_floor_worn',scale=.5); az=mat('marco',(.02,.33,.50),.5); e=link(bpy.data.objects.new('cuarto',None)); e.location=O
    box('piso',(-1.5,0,-.05),(6.6,6,.1),pi,0,e); box('techo',(-1.5,0,3.05),(6.6,6,.1),mat('techo',(.9,.86,.78),.9),0,e); [box('lat',(-1.5,s*3.05,1.5),(6.6,.1,3.1),pa,0,e) for s in (-1,1)]; box('fondo',(-4.85,0,1.5),(.1,6,3.1),pa,0,e)
    WY,Z0,Z1=.95,.95,2.55
    for c,s_ in (((1.8,(3+WY)/2,1.5),(.14,3-WY,3.1)),((1.8,-(3+WY)/2,1.5),(.14,3-WY,3.1)),((1.8,0,Z0/2),(.14,2*WY,Z0)),((1.8,0,(Z1+3.05)/2),(.14,2*WY,3.05-Z1))): box('muro',c,s_,pa,0,e)
    for s_ in (-1,1): box('j',(1.8,s_*WY,(Z0+Z1)/2),(.2,.08,Z1-Z0+.1),az,.01,e); q=box('persiana',(2.05,s_*(WY+.50),(Z0+Z1)/2),(.05,.95,Z1-Z0),az,.01,e); [box('tablilla',(2.09,s_*(WY+.50),Z0+.1+.11*i),(.03,.8,.075),az,.005,e) for i in range(14)]
    box('d',(1.8,0,Z1),(.2,2*WY+.1,.08),az,.01,e); box('ant',(1.84,0,Z0),(.34,2*WY+.15,.06),az,.01,e)
    t_,_=ph('round_wooden_table_01'); t_.parent=e; t_.location=(0,0,0); t_.scale=(1.15,1.15,.80); T=.80
    bt,bo=ph('wine_bottles_01'); bt.parent=e; bt.location=(.36,.38,T); bt.rotation_euler=(0,0,D(20))
    bl=mat('loza',(.95,.94,.9),.2,coat=.5); sa=mat('salsa',(.35,.13,.03),.4); hu=mat('hueso',(.93,.86,.70),.5); car=mat('carne',(.42,.17,.05),.45,noisec=30,coat=.3); arr=mat('arroz',(.92,.72,.35),.7,noisec=60); r=random.Random(7)
    def plato(x,y,R=.145): lathe('plato',[(0,.004),(R*.55,.004),(R*.65,.008),(R,.024),(R*1.01,.027),(R*.98,.029),(R*.62,.013),(0,.011)],bl,48,e,(x,y,T)); lathe('s',[(0,.0135),(R*.45,.0125)],sa,20,e,(x+.01,y,T))
    def huesoo(x,y,z,rz,carne=False):
        h=link(bpy.data.objects.new('h',None),e); h.location=(x,y,T+z); h.rotation_euler=(D(4),0,rz); tube('h',[(-.06,0,0),(-.03,0,.003),(.03,0,.003),(.06,0,0)],.007,hu,10,h,rr=[.009,.006,.006,.009]); [ball('n',(s*.064,q*.007,0),.0095,hu,h,12) for s in (-1,1) for q in (-1,1)]; carne and ball('c',(.02,0,.006),.026,car,h,20,(1.6,1,.9))
    plato(-.30,.16); plato(.12,-.34); plato(-.16,-.28,.11); huesoo(-.33,.17,.024,.5); huesoo(-.27,.13,.024,2.1); huesoo(-.29,.19,.040,1.2,True); huesoo(.10,-.33,.024,.2); huesoo(.15,-.37,.024,1.7,True)
    for i in range(60): a_=r.uniform(0,6.28); q=r.random()*.05; o=ball('ar',(-.16+q*math.cos(a_),-.28+q*math.sin(a_),T+.017+.01*(1-q/.05)),.0042,arr,e,8,(1.9,1,1)); o.rotation_euler=(r.random(),r.random(),r.random()*6)
    vi=pina_colada; co=mat('confeti',(1,1,1),.6); cc=[mat('cf%d'%i,c,.5) for i,c in enumerate(((.95,.1,.2),(1,.75,.05),(.05,.55,.85),(.15,.7,.3),(.85,.2,.7),(1,.5,.05)))]
    for i in range(260): a_=r.uniform(0,6.28); q=.77*math.sqrt(r.random()); o=box('cf',(q*math.cos(a_),q*math.sin(a_),T+.0035+.002*r.random()),(.013,.010,.0008),cc[i%6],0,e); o.rotation_euler=(r.uniform(-.25,.25),r.uniform(-.25,.25),r.random()*6)
    for i in range(160): o=box('cf',(r.uniform(-3,1.6),r.uniform(-2.6,2.6),.006),(.03,.022,.001),cc[i%6],0,e); o.rotation_euler=(0,0,r.random()*6)
    def gorro(x,y,z,rx,rz,c1,c2): g=link(bpy.data.objects.new('gorro',None),e); g.location=(x,y,T+z); g.rotation_euler=(rx,0,rz); lathe('cono',[(.062,0),(.041,.06),(.0405,.06),(.021,.12),(.0205,.12),(0,.185)],cc[c1],40,g); lathe('b',[(.0635,0),(.0605,.012)],cc[c2],40,g); lathe('b2',[(.043,.058),(.039,.070)],cc[c2],40,g); [ball('po',(.013*math.cos(k*2.4)*math.sin(k),.013*math.sin(k*2.4),.185+.012*math.cos(k)),.011,cc[c2],g,10) for k in range(9)]
    gorro(-.42,-.18,0,0,0,0,1); gorro(.40,-.05,.052,D(-100),.9,2,1); gorro(.1,.48,0,D(6),0,4,3)
    for i in range(5):
        a0=r.uniform(0,6); x,y=(-.5+.24*i,.05+.25*math.sin(i*2.2)); tube('serp',[(x+.05*k/8+.022*math.cos(k*.9+a0),y+.022*math.sin(k*.9+a0),T+.012+.010*math.sin(k*.45)) for k in range(34)],.0035,cc[i],6,e)
    for (x,y,z,c,s_) in ((-1.2,1.9,2.55,0,1),(-.9,2.25,2.3,1,.9),(-1.6,2.3,2.4,2,1.05),(-.8,-2.2,2.5,3,1),(-1.15,-2.4,2.2,4,.9),(1.2,1.75,2.65,5,.9),(1.25,-1.8,2.6,2,.95)): mb=mat('globo%d'%c,cc[c].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3],.12,coat=1.,trans=.25); ball('globo',(x,y,z),.17*s_,mb,e,32,(1,1,1.2)); tube('hilo',[(x,y,z-.2*s_),(x+.03,y,z-.5),(x-.02,y,z-.9)],.002,bl,5,e)
    for s_ in range(2): tube('guirn',[(1.66,-2.9+5.8*k/20,2.9-.28*math.sin(math.pi*k/10+s_*1.5)**2) for k in range(21)],.006,cc[1],6,e)
    for k in range(20): y=-2.8+5.6*k/19; z=2.9-.28*math.sin(math.pi*(y+2.9)/5.8*2)**2; q=mesh('bander',[(1.65,y-.09,z),(1.65,y+.09,z),(1.65,y,z-.2)],[(0,1,2)],cc[k%6]); q.parent=e
    # copa de vidrio
    vg=None
    for x,y in ((-.02,.30),(.30,-.16)): pc=pina_colada(e); pc.location=(x,y,T); [bpy.data.objects.remove(o) for o in list(pc.children) if o.name.split('.')[0] not in ('vaso',)]; lathe('res',[(0,.047),(.026,.056),(.029,.066),(0,.067)],mat('resto',(.55,.05,.06),.1,coat=1.),24,pc)
    # cartera
    cu=mat('cuero',(.27,.10,.03),.5,noisec=60.,coat=.25); cu2=mat('cuero2',(.48,.25,.10),.6,noisec=70.); ca=link(bpy.data.objects.new('cartera',None),e); ca.location=(-.10,-.02,T+.006); ca.rotation_euler=(0,0,D(-72)); ca.scale=(1.55,)*3; hj=[]
    for s_ in (0,1):
        h=link(bpy.data.objects.new('hoja',None),ca); box('tapa',(.056,0,.0035),(.110,.092,.006),cu,.0028,h,seg=3); box('int',(.056,0,.0075),(.102,.084,.0022),cu2,.0008,h); [box('bol',(.064+.007*k,0,.0095+.0012*k),(.080,.082-.002*k,.0014),cu,.0006,h) for k in range(3)]; hj.append(h)
        for q in range(22): [box('pt',(.006+.0048*q,sg*.0425,.0068),(.0026,.0007,.0006),hu,0,h) for sg in (-1,1)]
    tube('lomo',[(0,-.045,.0045),(0,.045,.0045)],.0045,cu,10,ca)
    # polilla
    pm=mat('pelo_p',(.45,.33,.20),.95,noisec=300); al=bpy.data.materials.new('ala'); al.use_nodes=True; k=N(al); uv=k('TexCoord',out='Object'); al.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9; k.l.new(k.ramp(k.noise(k.sc(uv,(26.,60.,1.)),1.,3.),[(0,(.18,.11,.06)),(.45,(.55,.42,.27)),(.6,(.78,.68,.50)),(1,(.30,.20,.12))]),al.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    mo=link(bpy.data.objects.new('polilla',None),e); mo.scale=(1.7,)*3; ball('cu',(0,0,0),.0065,pm,mo,16,(1,2.3,1)); ball('ca',(0,-.016,.001),.0055,pm,mo,16); [ball('oj',(s*.0042,-.019,.002),.002,mat('ojo_c',(.01,.01,.01),.1),mo,10) for s in (-1,1)]; [tube('an',[(s*.002,-.020,.003),(s*.008,-.029,.008),(s*.013,-.033,.007)],.0005,pm,5,mo) for s in (-1,1)]; wi=[]
    for s in (-1,1):
        w=link(bpy.data.objects.new('w',None),mo); pts=[(0,-.010),(.020,-.020),(.036,-.017),(.040,-.006),(.030,.006),(.027,.016),(.014,.021),(0,.010)]; q=mesh('ala',[(s*x,y,0) for x,y in pts],[tuple(range(8))],al); q.parent=w; mod(q,'SUBSURF',levels=2,render_levels=2); wi.append((s,w))
    area(O+Vector((-3.2,-1.2,2.7)),O+Vector((0,0,.8)),120,2.2,(1,.86,.68)); area(O+Vector((1.2,0,2.8)),O+Vector((-.3,0,.8)),60,1.6,(.9,.96,1.))
    mp=[(11.45,(-.10,-.02,.83)),(11.8,(-.13,.03,.97)),(12.2,(-.02,-.10,1.08)),(12.7,(-.2,.05,1.16)),(13.3,(.15,-.08,1.24)),(14.0,(.9,.12,1.5)),(14.6,(2.3,.0,1.9)),(15.6,(6,1.,3.2))]
    def fn(t):
        op_=ss(10.75,11.5,t); f0=D(4)+op_*D(8+3*math.sin(max(0,t-11.5)*7)*math.exp(-max(0,t-11.5)*3)); hj[0].rotation_euler=(0,-f0*.5,0); hj[1].rotation_euler=(0,-lerp(D(178),D(8),op_)+0,0); hj[1].rotation_euler=(0,-math.pi+ (math.pi-lerp(D(176),D(0),1-op_)) if False else -lerp(D(7),D(174),op_),0)
        on=t>11.3; show([mo],on)
        if on: p=path(P(mp),t); q=path(P(mp),t+.05); mo.location=p+Vector((.012*math.sin(t*19),.014*math.sin(t*23+1),.018*math.sin(t*31))); d=q-p; mo.rotation_euler=(D(28),0,math.atan2(d.y,d.x)+math.pi/2+.4*math.sin(t*6)); [setattr(w,'rotation_euler',(0,-s*(D(18)+D(58)*math.sin(t*2*math.pi*8.3)),0)) for s,w in wi]; mo.scale=(1.6*ss(11.3,11.55,t)+.01,)*3
        c=path(P([(9.8,(-1.25,-.62,1.60)),(11.0,(-.62,-.30,1.33)),(12.0,(-.60,-.14,1.30)),(13.0,(-.98,.10,1.34)),(13.7,(-.9,.06,1.50)),(14.45,(.9,.0,1.68)),(15.1,(6.5,.0,2.6)),(15.65,(18,4,5.5))]),t); g=path(P([(9.8,(.05,.08,.80)),(11.0,(-.08,0,.82)),(12.0,(-.07,.0,.90)),(13.0,(.10,.0,.95)),(13.7,(1.6,.0,1.35)),(14.45,(8,.0,1.4)),(15.1,(26,10,0)),(15.65,(40,40,-3))]),t); cam(O+c,O+g,lerp(27,23,ss(13.2,14.4,t)),focus=(O+g if t<13.1 else None),fstop=6.)
    return fn
# ------------------------------------------------ FLAMENCO
TX,TY=18.,-9.
def ftank(W_,corte=False,zs=-.05): e=tanque(corte); e.location=(TX,TY,W_.h(TX,TY)+zs); return e
def F1(a=.74,b=1.5):
    sol(120); flamenco(step=1.1); R=Rotulo('PR')
    def fn(t): k=(t-a)/(b-a); cam((95-62*k,215-75*k,46-14*k),(-12,10+6*k,14),22,roll=6-8*k); R.set(t,22,ny=680,fy=960,nw=980,fw=520,k=.75+.25*ent(t,a-.1,.16))
    return fn
def F2(a=3.9,b=5.86):
    sol(120); W_=flamenco((2,36,-24,8,.16)); ftank(W_); x,y=24.0,-7.4; s=sombrilla((x,y,W_.h(x,y)),[(.95,.12,.2),(1,.82,.05),(.03,.55,.8),(1,1,1)],R=1.35,H=2.35,tilt=(D(5),D(-8))); T=Toalla([(.03,.5,.8),(1,1,1),(.98,.6,.05),(1,1,1)]); T.set(1,0,.5,lambda X,Y:W_.f(X,Y)[0],(x-.2,y+.5),.5)
    def fn(t): k=(t-a)/(b-a); an=D(64+36*k); r=9.8-1.6*k; cam((TX+1.2+r*math.cos(an),TY+r*math.sin(an),1.7+.9*k),(TX+1.3,TY+.4,2.15),24,roll=-1.5+3*k)
    return fn
def F3(a=30.45,b=32.7):
    sol(120); flamenco(step=.95); R=Rotulo('PR')
    def fn(t): k=(t-a)/(b-a); cam((70-120*k,300-60*k,120-16*k),(-4+8*k,62-8*k,0),23,roll=4-8*k); R.set(t,23,ny=640,fy=930,nw=980,fw=480,k=ent(t,a+.08))
    return fn
TW=(11.5,-6.)
def F4(a=32.7,b=36.45):
    sol(120); W_=flamenco((2,36,-24,8,.10)); ftank(W_); T=Toalla([(.96,.10,.28),(1,1,1),(.03,.55,.75),(1,.80,.05)]); gz=lambda X,Y:W_.f(X,Y)[0]+.01
    def fn(t):
        T.set(t,32.45,34.35,gz,TW,D(52)); u=t if t<35.33 else 35.33+max(0,t-35.85)*1.0
        c=path(P([(32.7,(8.9,-8.9,1.15)),(33.9,(8.3,-7.6,1.05)),(34.6,(8.0,-4.6,1.35)),(35.33,(8.5,-3.2,1.5)),(36.0,(11.6,-3.2,1.55))]),u); g=path(P([(32.7,(11.6,-5.9,1.25)),(33.9,(11.6,-5.9,.75)),(34.6,(15.5,-8.2,1.5)),(35.33,(17.6,-9,1.8)),(36.0,(18.6,-9,1.85))]),u); cam(c,g,lerp(23,29,ss(34,35.3,t)))
    return fn
def F5(a=36.45,b=39.9):
    sol(95); W_=flamenco((8,30,-20,4,.14)); e=ftank(W_,True); cr=cangrejo(e); z0=e.location.z
    area((TX-.6,TY+2.6,z0+3.6),(TX-.2,TY-.3,z0+1.1),160,1.6,(1,.93,.82)); pu=sombrilla((0,0,0),[(1,.15,.35),(1,.9,.2)],tilt=(D(-8),D(6))); pu.parent=e; pu.location=(1.25,-.34,.92); pu.scale=(.27,)*3
    def fn(t):
        k=(t-a)/(b-a); x=-1.9+2.5*ss(37.1,39.5,t)+.03*math.sin(t*20); cr.location=(x,-.20,.68+.42*math.exp(-((x+1.3)/.9)**2)+.30*math.exp(-((x-1.2)/.8)**2)+.012*abs(math.sin(t*26))); cr.scale=(1.7,)*3; cr.rotation_euler=(0,0,math.pi+.2*math.sin(t*5))
        c=path(P([(a,(TX+4.4,TY+7.6,z0+2.6)),(37.6,(TX+1.4,TY+5.6,z0+1.9)),(b,(TX-1.6,TY+4.9,z0+1.75))]),t); cam(c,(TX+.35-.9*k,TY,z0+1.25),27,roll=1-2*k)
    return fn
CHX=(22.9,-10.9)
def F6(a=39.9,b=42.6):
    sol(120); W_=flamenco((10,36,-22,2,.10)); ftank(W_); x,y=CHX; s=silla([(.03,.45,.75),(1,1,1),(.98,.55,.05)]); s.location=(x,y,W_.h(x,y)-.02); s.rotation_euler=(0,0,D(-25)+math.pi); cj,_=ph('wooden_crate_01'); bpy.context.view_layer.update(); dz=max((o.matrix_world@Vector(v)).z for o in _ for v in o.bound_box); dx=max((o.matrix_world@Vector(v)).x for o in _ for v in o.bound_box)*2; k_=.46/dx; cj.scale=(k_,)*3; px,py=x+.15,y+.95; cj.location=(px,py,W_.h(px,py)-.02); cj.rotation_euler=(0,0,.5); pc=pina_colada(); pc.scale=(1.35,)*3; top=Vector((px,py,W_.h(px,py)-.02+dz*k_)); pc.location=top; pc.rotation_euler=(0,0,D(150))
    for i,(u,v,rz) in enumerate(((-.9,1.5,40),(-.72,1.55,65))): c=chancleta(mat('sue1',(.98,.72,.03),.6),mat('tir1',(.02,.25,.75),.35),None,i==0); c.location=(x+.5+u*.4,y+1.5+v*.1,W_.h(x+.5+u*.4,y+1.5+v*.1)+.01); c.rotation_euler=(0,0,D(rz))
    def fn(t): k=(t-a)/(b-a); e_=ss(0,1,k); c=Vector((px+.35,py+1.1,top.z+.28)).lerp(Vector((px+.55,py+4.1,top.z+.95)),e_); g=(top+Vector((-.1,-.1,.15))).lerp(Vector((21.75,-9.7,1.55)),e_); cam(c,g,lerp(30,23,e_),focus=lerp(1.15,4.6,e_),fstop=lerp(5.,9.,e_))
    return fn
# ------------------------------------------------ PLAYA RINCÓN
def R1(a=1.5,b=2.45):
    sol(140); rincon(step=1.2); R=Rotulo('RD')
    def fn(t): k=(t-a)/(b-a); cam((-75+45*k,150-62*k,44-20*k),(8,-40,20),21,roll=-6+8*k); R.set(t,21,ny=620,fy=1120,nw=900,fw=480,k=.75+.25*ent(t,a-.1,.16))
    return fn
def R2(a=5.86,b=8.05):
    sol(140); rincon((-24,30,-44,26,.20))
    def fn(t): k=(t-a)/(b-a); y=-1.5-7.5*k; x=float(rxr(-13)); cam((x+3.4-5.2*k,y,1.15+.75*k),(x-.2,-15.5,1.25+.55*k),22,roll=2-3*k)
    return fn
def R3(a=42.6,b=45.9):
    sol(140); rincon(step=1.0); R=Rotulo('RD')
    def fn(t): k=(t-a)/(b-a); cam((-110+150*k,245-75*k,84-22*k),(4,-30,16),22,roll=-4+7*k); q=1-ss(45.1,45.4,t)*0; R.set(t,22,ny=600,fy=1085,nw=900,fw=460,k=ent(t,a+.08)*q)
    return fn
def R4(a=45.9,b=49.05):
    sol(140); rincon((-26,34,-128,20,.26))
    def fn(t):
        k=(t-a)/(b-a); s=k*.75+.25*k*k; y=-122+121*s; h=1.7+.7*math.sin(k*7)+5.5*ss(.78,1.,k); yl=y+15; x=float(rxr(y)); xl=float(rxr(min(yl,4))); cam((x+.3*(xl-x),y,float(rzr(y))+h),(xl,yl,float(rzr(yl))+1.1-1.5*ss(.8,1,k)),21,roll=max(-4,min(4,(xl-x)*-.4)))
    return fn
PX=float(rxr(RC)); ZR=float(rzr(RC))
def RW(c=-1): return rincon((PX-14,PX+14,RC-14,RC+14,.11),claro=c)
TS=51.42
def R5(a=49.05,b=51.85):
    sol(150); W_,Rr=RW(); g=Gente(); g.par(0,1,0); G_=Gotas(1800); Rr['spl']=(PX+1.5,RC,TS,1.); xe=PX+5.6; x0=PX+8.6; T1=50.62
    sp=(x0-xe)/(T1-a+.25)
    def fn(t):
        if t<T1:
            f=(t-a)*1.55*8/1.0*.62; i=int(f)%8; x=x0-sp*(t-a+.25); g.pose(f'anda{i}',f'anda{(i+1)%8}',f-int(f),(x,RC,W_.h(x,RC)+.01),D(-90)); hz=0
        else:
            q=t-T1; ks=[(0,'anda0'),(.14,'salto0'),(.26,'salto1'),(.44,'salto2'),(.60,'salto3'),(.72,'salto4'),(9,'salto4')]; i=max(j for j in range(len(ks)) if ks[j][0]<=q); k=(q-ks[i][0])/(ks[i+1][0]-ks[i][0]); xj=xe-sp*.25; fl=max(0,q-.24); xx=xj-4.3*fl/(TS-T1-.24)*1.0 if fl else xj; zz=W_.h(xj,RC)+.01; D_=TS-T1-.24; zt=ZR-.15; z=zz+ (fl*((zt-zz)/D_+4.9*D_)-4.9*fl*fl if fl else 0); z=max(z,ZR-2.4); g.pose(ks[i][1],ks[i+1][1],ss(0,1,min(1,k)),(max(xx,PX+1.2),RC,z),D(-90))
        G_.set(t-TS,(PX+1.5,RC,ZR+.05),ZR+.0,k=1.05)
        gx=path(P([(a,(PX+7.2,RC,ZR+1.5)),(50.5,(PX+5.6,RC,ZR+1.5)),(50.95,(PX+4.6,RC,ZR+1.9)),(51.4,(PX+2.2,RC,ZR+.9)),(b,(PX+1.8,RC,ZR+1.2))]),t); c=path(P([(a,(PX+2.6,RC+3.0,ZR+.85)),(50.6,(PX+1.0,RC+3.6,ZR+.75)),(b,(PX-1.6,RC+3.7,ZR+.95))]),t); cam(c,gx,24)
    return fn
def R6(a=51.85,b=54.95):
    sol(150); W_,Rr=RW(); g=Gente(); G_=Gotas(1100,2); zc=ZR-1.08; x,y=PX+1.2,RC
    def fn(t):
        az=ss(52.86,53.1,t); t=t if t<52.84 else max(52.84,t-.36); [q(t) for q in G.upd]; e_=1-ss(a+.05,a+.42,t); fr=ss(52.45,52.75,t)
        f=t*11; k=.5+.5*math.sin(f*2*math.pi/2); z=zc-1.6*e_+.10*math.sin(min(1,max(0,(t-a)/.6))*math.pi)
        g.par(az,0,1); 
        if fr<1: g.pose('salto2','frio0',fr,(x,y,z),D(-90))
        else: g.pose('frio0','frio1',k,(x+.006*math.sin(t*97),y+.006*math.sin(t*83),z),D(-90))
        Rr['spl']=(x,y,a+.12,.55); G_.set(t-a-.1,(x,y,ZR),ZR,k=.62)
        c=path(P([(a,(x-3.5,y+1.5,ZR+1.0)),(52.84,(x-2.3,y+.6,ZR+.62)),(53.2,(x-2.2,y+.5,ZR+.62)),(b,(x-1.95,y-.7,ZR+.72))]),t); cam(c,(x,y,ZR+.42),25,focus=(x-.15,y,ZR+.5),fstop=4.5)
    return fn
def R7(a=54.95,b=57.9):
    sol(35); W_,Rr=RW(1); g=Gente(); y=RC-.2; x0,x1=PX+4.0,PX+6.3
    def fn(t):
        k=(t-a)/(b-a); x=lerp(x0,x1,k); f=t*1.35; i=int(f)%2; q=ss(0,1,f-int(f)); ps=('perdon0','perdon2') if i==0 else ('perdon2','perdon0'); g.par(1-.35*k,0,1); z=min(W_.h(x,y)+.01,ZR+.5); g.pose(*ps,q,(x+.008*math.sin(t*71),y,z+.018*abs(math.sin(t*5.2))),D(90),D(2)*math.sin(t*5.2))
        c=path(P([(a,(x0+3.6,y+1.5,ZR+1.55)),(56.4,(x0+3.9,y+.5,ZR+1.5)),(b,(x1+1.9,y-.25,ZR+1.55))]),t); cam(c,(x,y,z+lerp(1.15,1.42,k)),25,focus=(x+.1,y,z+1.5),fstop=5.)
    return fn
# ------------------------------------------------ LAS TRES, LADO A LADO (360 px de ancho cada una)
def panel(c):
    def sh(a=57.9,b=64.5):
        sol({'CU':-110,'PR':120,'RD':140}[c]); G.sc.render.resolution_x=360
        if c=='CU': varadero(-40,420,.9)
        elif c=='PR': W_=flamenco(step=1.); ftank(W_)
        else: rincon(step=1.1)
        R=Rotulo(c,nombre=False)
        def fn(t):
            k=(t-a)/(b-a)
            if c=='CU': y=30+46*k; x=float(vxs(y+40)); cam((x+20-6*k,y,24-3*k),(x-1,y+75,0),27)
            elif c=='PR': cam((46-40*k,150-26*k,50-10*k),(8,-6,8),27)
            else: cam((-30+48*k,128-30*k,36-8*k),(4,-40,20),27)
            R.set(t,27,fy=760,fw=285,k=1.)
        return fn
    return sh
S_T={'V1':V1,'F1':F1,'R1':R1,'V2':V2,'F2':F2,'R2':R2,'M1':M1,'V3':V3,'V4':V4,'V5':V5,'V6':V6,'F3':F3,'F4':F4,'F5':F5,'F6':F6,'R3':R3,'R4':R4,'R5':R5,'R6':R6,'R7':R7,'PCU':panel('CU'),'PPR':panel('PR'),'PRD':panel('RD')}
f=S_T[SHOT]; a,b=f.__defaults__; fn=f()
[setattr(m.cycles,'emission_sampling','NONE') for m in bpy.data.materials]; G.sc.cycles.adaptive_threshold=float(op.get('th',.03))
fr=[int(x) for x in op['f'].split(',')] if 'f' in op else None
if 'n' in op: n=int(op['n']); F0,F1_=round(a*24),round(b*24); fr=[F0+int((i+.5)*(F1_-F0)/n) for i in range(n)]
if SHOT=='F4' and fr is None: fr=[x for x in range(round(a*24),round(b*24)) if not 848<x<860]
render([(SHOT,a,b,fn)],f'{OUT}/{SHOT}' if SHOT[0]=='P' else OUT,fr,int(op.get('step',1)),int(op.get('pct',100)))
