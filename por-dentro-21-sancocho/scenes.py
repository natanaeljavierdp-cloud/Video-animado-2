from lib import *
G={}
PLANTS=[('shrub_02','shrub_02_b'),('shrub_02','shrub_02_d'),('fern_02','fern_02_b'),('fern_02','fern_02_c'),('calathea_orbifolia_01','calathea_orbifolia_01_a'),('anthurium_botany_01','anthurium_botany_01_a')]
SMALL=[('fern_02','fern_02_a'),('fern_02','fern_02_d'),('calathea_orbifolia_01','calathea_orbifolia_01_b'),('anthurium_botany_01','anthurium_botany_01_c'),('anthurium_botany_01','anthurium_botany_04_d')]
def anch(n,o,off=(0,0,0)): ANCH[n]=lambda:o.matrix_world@Vector(off)
def bunting(p,q,n=14,sag=.35,seed=0):
    P=[Vector(p).lerp(Vector(q),i/40)-Vector((0,0,sag*4*(i/40)*(1-i/40))) for i in range(41)]; v,f=tube([tuple(x) for x in P],.006,6); obj('cuerda',mesh('cuerda',v,f),M.solid((.5,.42,.3),.8)); cs=[(.85,.12,.05),(.95,.62,.04),(.05,.42,.55),(.12,.5,.12),(.85,.25,.45)]
    for i in range(n):
        u=(i+.5)/n; x=Vector(p).lerp(Vector(q),u)-Vector((0,0,sag*4*u*(1-u))); g,f=grid(5,7); V=np.stack([(g[:,0]-.5)*.17*(1-g[:,1]*.92),.015*np.sin(g[:,1]*5+i),-g[:,1]*.23],1); o=obj('banderin',mesh('banderin',V,f),M.solid(cs[i%5],.8),x); anim(lambda t,o=o,i=i:setattr(o,'rotation_euler',(.22*math.sin(t*2.6+i*.8),0,.1*math.sin(t*1.7+i))))
def patio(far=False):
    """patio caribeño: tierra, casa de madera, matas y montañas"""
    ground(46,M.tex('park_dirt',.42,(1.0,.80,.62),1.4,uv=None),.07); hills([(17,5.5,16,60),(36,15,32,130),(85,36,60,270)],3)
    house((-3.6,6.4,0),4.4,3.4,2.5,'blue',.28,(1.0,.62,.5)); house((4.6,9.5,0),4.2,3,2.4,'tint',-.35,(.9,.85,.8),(1.0,.72,.22))
    for p in [((2.9,5.2,0),6.0,.8,1),((-1.0,10.5,0),7.5,1.0,2),((-6.6,8,0),7,.7,3),((6.6,6.5,0),6.5,.9,4),((1.9,14,0),8,.8,5)]: palm(p[0],p[1],p[2],p[3],20)
    for p,s in [((2.0,3.5,0),1),((3.3,3.9,0),2),((-2.2,4.4,0),3),((.7,6.6,0),4),((4.4,5.3,0),5)]: banana(p,1.9+.2*s%.5,s,8,.9)
    scatter(PLANTS,[(1.2,4.2,0),(-1.4,4.9,0),(-.5,5.2,0),(2.6,2.6,0),(-3.0,3.2,0),(.4,4.9,0),(3.4,2.2,0),(-3.8,2.4,0),(1.9,5.4,0),(-1.9,3.5,0)],(.7,1.0),2); scatter(SMALL,[(1.7,2.7,0),(-1.8,2.8,0),(2.3,1.9,0),(-2.5,1.7,0),(.8,3.6,0),(-.7,3.9,0),(2.7,.8,0),(-2.8,.5,0)],(.7,1.1),4)
    tufts(850,3.0,12,1,avoid=lambda x,y:y<.0 and abs(x)<2.2)
    bunting((-3.6,3.0,2.9),(3.7,3.2,3.0)); world('kloofendal_48d_partly_cloudy_puresky',1.05,rad(150),(-.62,-.58,.55),(1,.80,.55),4.2); arealight((1.8,-4.5,3.4),(0,0,.7),3,120,(1,.83,.62))
def photo_scene():
    """retrato de la familia inventada (se renderiza aparte y luego se usa como textura)"""
    patio(); arealight((.3,-3.6,2.3),(0,.2,1.2),2.4,420,(1,.90,.78))
    for n,x,y,r in [('ab_rd',-.40,.18,.12),('ab_cu',.42,.2,-.12),('fam1',-.13,.48,.05),('fam2',.22,.52,-.05),('fam3',.02,-.14,0)]:
        R,h=person(n,(x,y,0),r); n[:2]=='ab' and earrings(n); h(.0,0,.04 if x<0 else -.04)
    shot(0,1,[(0,(0,-3.3,1.42),(0,.2,1.12),26)],f=5.6)
def broken_photo(loc):
    R=empty('foto',loc); W,H=.60,.75; i=M.new('foto'); m,n,l,b=i; t=n.new('ShaderNodeTexImage'); p=A+'/foto.png'
    if os.path.exists(p): t.image=bpy.data.images.load(p); c=n.new('ShaderNodeTexCoord'); l.new(c.outputs['UV'],t.inputs[0]); h=n.new('ShaderNodeHueSaturation'); h.inputs[1].default_value=.85; l.new(t.outputs[0],h.inputs['Color']); l.new(h.outputs[0],b.inputs['Base Color']); l.new(h.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.35
    b.inputs['Roughness'].default_value=.35; b.inputs['Coat Weight'].default_value=.5; wood=M.tex('wood_table_worn',2.5,(.75,.45,.28),1); gold=M.solid((.80,.55,.18),.32,1,bump=.2,bs=60)
    ys=np.linspace(0,H,9); zz=np.array([.0,.035,-.03,.04,-.035,.03,-.04,.02,.0]); hv=[]
    for sd in(-1,1):
        P=empty('mitad',(sd*W/2,0,0),parent=R); pts=[(z,y) for z,y in zip(zz,ys)]+[(sd*W/2,H),(sd*W/2,0)]; v=np.array([(x-sd*W/2,0,y) for x,y in pts]); q=mesh('fotom',v,np.array([list(range(len(v)))]) if sd>0 else np.array([list(range(len(v)))[::-1]]),uv=np.array([(x/W+.5,y/H) for x,y in pts]),smooth=False); o=obj('fotom',q,m,parent=P); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.012; s.offset=1 if sd>0 else 1
        v2=v.copy(); v2[:,1]=.016; o=obj('dorso',mesh('dorso',v2,np.array([list(range(len(v)))]) if sd>0 else np.array([list(range(len(v)))[::-1]]),smooth=False),wood,parent=P); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.014
        for z in(-.03,H+.03):
            e=boxm(W/2+.06,.05,.07,.008); o=obj('marco',e,wood,(-sd*(W/4-.03),0,z),parent=P); o=obj('filo',boxm(W/2,.056,.012,.003),gold,(-sd*(W/4),0,z+(.034 if z<0 else -.034)),parent=P)
        obj('marco',boxm(.07,.05,H+.13,.008),wood,(sd*.03,0,H/2),parent=P); obj('filo',boxm(.012,.056,H,.003),gold,(-sd*.004,0,H/2),parent=P); hv.append((P,sd))
    v,f=ico(0); rng=np.random.RandomState(2)
    for i in range(26):
        o=obj('astilla',mesh('ast',np.array([(-.5,0,-.4),(.5,0,-.3),(.1,0,.6)]),np.array([[0,1,2]]),smooth=False),M.solid((.75,.88,.92),.04,0,'vidrio',.15,1) if i%2 else wood,parent=R); a=rng.rand(5); z0=H*a[0]
        def u(t,o=o,a=a,z0=z0):
            d=t-9.78; o.hide_render=not(0<d<1); 
            if 0<d<1: o.location=((a[1]-.5)*1.5*d,-.04-.5*d*a[2],max(-.06,z0+(.5+a[3])*d-4.9*d*d)); o.rotation_euler=(d*12*a[1],d*15*a[2],d*9); o.scale=(.014+.025*a[4],)*3
        anim(u)
    def u(t):
        k=back(9.78,10.02,t); j=.010*math.sin(t*90)*(9.55<t<9.8); w=.012*math.sin((t-9.8)*22)*math.exp(-max(0,t-9.8)*5)*(t>9.8)
        for P,sd in hv: P.rotation_euler=(-.10,sd*(.17*k+w),0); P.location=(sd*(W/2+.035*k)+j,0,0)
    anim(u); return R
def world_A():
    patio(); F=[]; X=[-1.1,0,1.1]; K=['rd','pr','cu']
    pots=[pot(k,(x,0,0),seed=i,dens=.17) for i,(k,x) in enumerate(zip(K,X))]; fl=[flag(k,(x,1.45,0),pole=2.62,area=.50,seed=i) for i,(k,x) in enumerate(zip(K,X))]
    for k,x in zip(K,X): e=empty('n'+k,(x,-.62,.10)); anch('nombre_'+k,e); anch('arriba_'+k,empty('n2'+k,(x,.30,1.20)))
    # cucharones como espadas
    L=[]
    for i,(a,wood) in enumerate([(math.radians(148),0),(math.radians(32),1),(math.radians(90),0)]):
        P=empty('esgrima',parent=None); q=ladle(sc=1.55,parent=P,wood=wood); L.append((P,q,a))
    C=Vector((0,-.55,1.62))
    def lu(t):
        hits=[8.74,9.04,9.30]
        for i,(P,q,a) in enumerate(L):
            d=ss(8.3,8.72,t); r=lerp(1.6,.0,d**1.6); b=0
            for h in hits: b+=.17*abs(math.sin(math.pi*min(1,max(0,(t-h)/.29))))*(1 if h<9.2 else .8)
            r+=b; dx,dz=math.cos(a),math.sin(a); an=a-math.pi/2+(.30*b/.17*(1 if i!=1 else -1)); q.location=(0,0,-.40); P.location=C+Vector((dx*r+(-.10,.10,0)[i],(-.035,.0,.04)[i],dz*r+.02)); P.rotation_euler=(0,-an,0)
    anim(lu); show([x[0] for x in L],8.2,9.42)
    v,f=ico(0); sp=[]; rng=np.random.RandomState(4)
    for h in(8.74,9.04,9.30):
        for i in range(26):
            o=obj('chispa',bpy.data.meshes.get('chispa') or mesh('chispa',v,f),M.solid((1,.55,.12),.5,0,'chispa',5)); a=rng.rand(4)
            def u(t,o=o,a=a,h=h):
                d=t-h; on=0<=d<.34; o.hide_render=not on
                if on: an=a[0]*TAU; vv=1.2+2.2*a[1]; o.location=C+Vector((math.cos(an)*vv*d,-.1-.6*a[2]*d,math.sin(an)*vv*d-3*d*d)); s=.010*(1-d/.34)*(.5+a[3]); o.scale=(s,s,s)
            anim(u)
    # foto familiar en una mesa, delante de la casa azul
    fx=(-2.6,2.2,0); T=empty('mesa',fx); m=model('WoodenTable_01','WoodenTable_01'); obj('mesa',m,None,parent=T,sc=(1,1,1.3)); Q=broken_photo((fx[0],fx[1]-.02,.765)); 
    for n,p,s in [(('wooden_bowl_01','wooden_bowl_01'),(-.52,.02,.715),.9),(('potted_plant_02','potted_plant_02_leaves'),(.62,.12,.95),.8),(('potted_plant_02','potted_plant_02_pot'),(.62,.12,.715),.8),(('jug_01','jug_01'),(-.62,-.12,.715),.0)]: 
        if s: obj('deco',model(*n),None,p,sc=s,parent=T)
    show([T,Q],9.3,10.6)
    # abuelas
    H=[]
    for n,x in zip(('ab_rd','ab_pr','ab_cu'),X): R,h=person(n,(x,.82,.10),0,1.04); earrings(n); H.append((R,h,x)); show(R,57.9,99)
    def gu(t):
        if t<57.9: return
        for i,(R,h,x) in enumerate(H):
            k=ss(60.5,60.8,t)*(1-ss(62.5,62.9,t)); a=.02*math.sin(t*1.3+i*2); h(.04+.03*math.sin(t*1.9+i),0,a+k*.36*math.sin((t-60.6)*8.2+i*.5)+(1-k)*(-.22,0,.22)[i]*0); R.rotation_euler=(.008*math.sin(t*1.5+i),.012*math.sin(t*1.1+i*2),-x*.10); 
    anim(gu)
    # cámara
    wide=((0,-4.75,2.75),(0,.35,1.18),39); c=lambda x,s=0:((x*.96+s,-1.78,1.74),(x,.18,1.09),42)
    shot(0,3.62,[(0,(0.05,-4.7,2.7),(0,.35,1.36),38),(.42,(0,-4.5,2.62),(0,.32,1.34),38),(.86,*c(-1.1)),(1.42,*c(-1.1,.07)),(1.84,*c(0,-.05)),(2.52,*c(0,.05)),(2.96,*c(1.1,-.05)),(3.62,*c(1.1,.04))],f=4.5)
    shot(3.62,4.86,[(3.62,(-1.5,-1.6,2.05),(-1.05,1.45,2.18),42),(4.86,(1.45,-1.6,2.05),(1.05,1.45,2.18),42)],f=5,ease=True)
    shot(4.86,5.62,[(4.86,(-1.05,-.62,2.55),(-1.05,-.02,.7),34),(5.62,(1.05,-.62,2.55),(1.05,-.02,.7),34)],f=5.6,ease=False)
    shot(5.62,8.20,[(5.62,(.9,-4.9,1.55),(0,.3,1.22),38),(8.2,(0,-4.0,2.2),(0,.3,1.15),40)],f=5)
    shot(8.20,9.42,[(8.2,(0,-3.0,1.75),(0,0,1.50),40),(9.42,(0,-2.5,1.72),(0,0,1.52),40)],f=4)
    shot(9.42,10.6,[(9.42,(-2.60,.55,1.24),(-2.6,2.2,1.14),36),(10.6,(-2.57,.95,1.18),(-2.6,2.2,1.12),36)],f=4)
    wf=lambda d,z,h=39,x=0:((x,-d,z),(x*.6,.5,1.12),h)
    shot(57.9,60.35,[(57.9,(-.7,-3.1,3.3),(0,.25,.9),42),(59.3,(-.15,-3.9,3.0),(0,.4,1.05),41),(60.35,(.2,-4.35,2.75),(0,.45,1.15),40)],f=5)
    shot(60.35,62.72,[(60.35,(-1.25,-1.75,1.62),(-.95,.8,1.38),40),(62.72,(1.25,-1.75,1.62),(.95,.8,1.38),40)],f=4,ease=False)
    shot(62.72,64.95,[(62.72,(.5,-4.3,1.9),(0,.4,1.15),40),(64.95,(0,-4.55,2.62),(0,.4,1.16),39)],f=5)
    g=lambda x:((x*.80,-2.75,2.15),(x*.93,.35,1.12),38)
    shot(64.95,67.45,[(64.95,(0,-4.55,2.62),(0,.4,1.16),39),(65.35,*g(-1.1)),(65.95,*g(-1.1)),(66.35,*g(0)),(66.75,*g(0)),(67.12,*g(1.1)),(67.45,*g(1.1))],f=5)
    shot(67.45,71,[(67.45,*g(1.1)),(68.1,(0,-4.45,2.6),(0,.4,1.16),39),(71,(0,-4.0,2.5),(0,.4,1.14),39)],f=5)
def cut_pot(loc):
    R=empty('ollacorte',loc); fire(R,7,8); mt=metal(); pr=potprof(); sec=M.solid((.62,.60,.57),.38,1,'canto',bump=.1)
    for i in range(9):
        a=i*TAU/9+.3
        if math.sin(a)>-.75: rock(300+i,.105+.02*(i%3),STONE(),R,(.47*math.cos(a),.47*math.sin(a),.05))
    for i in range(3): a=i*TAU/3+.52+math.pi; rock(340+i,.13,STONE(),R,(.31*math.cos(a),.31*math.sin(a),.16)).scale=(.10,.10,.21)
    P=empty('cuerpo',(0,0,POTZ),parent=R); v,f=lathe(pr,48,0,math.pi); obj('olla',mesh('om',v,f),mt,parent=P); n=len(pr)
    def cap(par,s,off=0,rot=0): v=np.array([(s*r,-.0005,z) for r,z in pr]); o=obj('canto',mesh('canto',v,np.array([list(range(n))]) if s>0 else np.array([list(range(n))[::-1]]),smooth=False),sec,parent=par); o.location.x=off; o.rotation_euler.z=rot; return o
    cap(P,1); cap(P,-1); D=[]
    for sd in(-1,1):
        J=empty('puerta',(sd*.405,-.002,0),parent=P); a0,a1=(1.5*math.pi,TAU) if sd>0 else (math.pi,1.5*math.pi); v,f=lathe(pr,24,a0,a1); v=v-[sd*.405,0,0]; obj('hoja',mesh('hoja',v,f),mt,parent=J); cap(J,sd,-sd*.405); cap(J,1,-sd*.405,-math.pi/2) ; D.append((J,sd))
        handles(J if False else P,mt,(0 if sd>0 else math.pi,))
    anim(lambda t:[setattr(J,'rotation_euler',(0,0,-sd*-1*0+sd*2.15*ss(11.0,12.1,t))) for J,sd in D])
    # caldo en sección: cara frontal plana con volumen
    z1=.432; inn=[(r,z) for r,z in pr[12:]]; prof=[(0,z1)]+[(.3735,z1)]+[(r-.001,z+.001) for r,z in inn if z<z1]; v,f=lathe(prof,48,0,math.pi); m,nn,l,b=M.new('caldocorte'); c=nn.new('ShaderNodeTexCoord'); w=nn.new('ShaderNodeValue'); q=nn.new('ShaderNodeTexNoise'); q.noise_dimensions='4D'; q.inputs['Scale'].default_value=6; q.inputs['Detail'].default_value=5; q.inputs['Distortion'].default_value=1.5; mp=nn.new('ShaderNodeVectorMath'); mp.inputs[1].default_value=(0,0,0); l.new(c.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],q.inputs['Vector']); l.new(w.outputs[0],q.inputs['W'])
    r=nn.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.30; e[0].color=(.42,.15,.018,1); e[1].position=.72; e[1].color=(.95,.55,.12,1); l.new(q.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color']); l.new(r.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.22; b.inputs['Roughness'].default_value=.12; b.inputs['Coat Weight'].default_value=.8; u=nn.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.35; u.inputs['Distance'].default_value=.012; l.new(q.outputs[0],u.inputs['Height']); l.new(u.outputs[0],b.inputs['Normal'])
    anim(lambda t:(setattr(w.outputs[0],'default_value',t*.7),mp.inputs[1].__setattr__('default_value',(0,0,-t*.10)))); obj('caldo',mesh('cc',v,f),m,parent=P); front=np.array([(-r,-.0,z) for r,z in prof[1:]]+[(r,-.0,z) for r,z in prof[1:][::-1]]); obj('cara',mesh('cara',front,np.array([list(range(len(front)))]),smooth=False),m,parent=P); obj('cara2',mesh('cara',front,np.array([list(range(len(front)))[::-1]]),smooth=False),m,parent=P)
    IT=[('yuca','yuca',.155,-.215,.325,(.1,1.25,.2),13.16),('yuca2','yuca',.12,.03,.385,(.2,1.5,.3),0),('platano','platano',.19,.195,.325,(.1,1.1,-.3),13.68),('platano2','platano',.15,-.06,.265,(.2,1.8,.2),0),('maiz','maiz',.17,-.175,.165,(.95,.25,.3),14.40),('maiz2','maiz',.13,.09,.205,(1.2,.4,.2),0),('carne','res',.135,.155,.115,(1.25,.3,.25),15.06),('carne2','cerdo',.125,-.03,.095,(1.1,.2,.8),0),('auy','auyama',.13,.27,.225,(1.2,.2,.8),0)]
    for k,n_,s,x,z,ro,tt in IT:
        o=obj(k,food(n_),None,(x,-.012,z),ro,s,P); anch('corte_'+k,o); ph=hash(k)%7 if False else len(k)+x*9
        def u(t,o=o,s=s,x=x,z=z,ro=ro,tt=tt,ph=ph): g=1+(.20*math.exp(-(t-tt)*3.2)*math.sin(min(1,(t-tt)*7)*math.pi/1.3) if tt and t>tt else 0); o.scale=(s*g,)*3; o.location=(x+.006*math.sin(t*1.7+ph),-.012-(.05*(g-1)/.2),z+.007*math.sin(t*2.3+ph*2)); o.rotation_euler=(ro[0]+.05*math.sin(t*1.5+ph),ro[1]+.06*math.sin(t*1.2+ph),ro[2])
        anim(u)
    sv,sf=ico(2); bm=mesh('bb',sv,sf); mb=M.solid((1,.72,.28),.03,0,'burbint',.35,1); rng=np.random.RandomState(8)
    for i in range(60):
        a=rng.rand(5); o=obj('bint',bm,mb,parent=P); T=.7+.9*a[0]; x0=(a[1]-.5)*.62; R0=.004+.009*a[2]**2
        def u(t,o=o,a=a,T=T,x0=x0,R0=R0): f=(t/T+a[3])%1; z=lerp(.05+abs(x0)*.12,z1-.005,f); o.location=(x0*(.85+.15*f)+.012*math.sin(f*9+a[4]*6),-.004,z); g=R0*(.5+.6*f)*(f<.97); o.scale=(g+1e-5,)*3
        anim(u)
    # superficie: burbujas y ondas en el borde del corte
    for i in range(26):
        a=rng.rand(5); o=obj('bsup',bpy.data.meshes['burbuja'],M.c['burb'],parent=P); T=.35+.5*a[0]; an=a[1]*math.pi; rr=.35*math.sqrt(a[2])
        def u(t,o=o,a=a,T=T,an=an,rr=rr): f=(t/T+a[3])%1; g=(.010+.026*a[4])*min(1,f*1.6)**.6*(f<.9); o.location=(rr*math.cos(an),rr*math.sin(an)*.9,z1); o.scale=(g+1e-5,)*3
        anim(u)
    steam(P,.45,1.4,1.0,4,.30,seed=9); return R
def hammock(loc,man=True):
    R=empty('hamaca',loc); L=2.55; Wd=.95; nx,ny=60,26; g,f=grid(nx,ny); x=(g[:,0]-.5)*L; s=(x/(L/2)); pin=np.clip((1-np.abs(s))/.16,0,1)**.6; y=(g[:,1]-.5)*Wd*(.12+.88*pin); st=np.array([(.80,.14,.05),(.95,.62,.08),(.88,.82,.68),(.04,.38,.48),(.95,.62,.08)]); C=st[(g[:,1]*14.99).astype(int)%5]*(.85+.3*vn(x*40,y*60))[:,None]
    base=lambda k:.62+.62*np.abs(s)**2.1+.55*(y**2)-.10*k*(1-s**2); me=mesh('ham',np.stack([x,y,base(1)],1),f,C); o=obj('ham',me,M.food(.9,0,0,.5,'tela'),parent=R); o.modifiers.new('s','SOLIDIFY').thickness=.008
    for sd in(-1,1):
        for j in range(7): v,q=tube([(sd*L/2,(j-3)*.018,1.23),(sd*(L/2+.38),0,1.60)],.006,6); obj('hico',mesh('hico',v,q),M.solid((.75,.68,.52),.8),parent=R)
        v,q=tube([(sd*(L/2+.5),0,-.1),(sd*(L/2+.46),0,2.9)],.075,14); obj('poste',mesh('poste',v,q),M.tex('bark_brown_02',1.5),parent=R)
    H,h=person('hombre',(0,0,0)); H.parent=R; col=_col('hombre'); parts=[]
    for ob in col.objects:
        if ob.type=='MESH': n=len(ob.data.vertices); c=np.empty(n*3,'f'); ob.data.vertices.foreach_get('co',c); off=np.array(ob.location)+(np.array(ob.parent.location) if ob.parent and '_cabeza' in ob.parent.name else 0); parts.append((ob,c.reshape(-1,3),off))
    H.rotation_mode='QUATERNION'; H.rotation_quaternion=Matrix(((0,0,-1),(1,0,0),(0,-1,0))).to_quaternion()
    def u(t):
        k=ss(16.45,17.7,t); z=lerp(0,.92,k)+.05*math.sin((t-17)*3.2)*k; bend=lerp(.34,-.20,k); arm=lerp(-.10,-.34,k)*1
        for ob,c,off in parts:
            p=c+off; q=p.copy(); q[:,1]-=bend*((p[:,2]-.92)/.92)**2; a=np.clip(np.abs(p[:,0])-.24,0,1); q[:,1]-=arm*a*1.6+0*a; setco(ob.data,q-off)
        H.location=(.92,0,.62+z); H.rotation_quaternion=(Matrix.Rotation(.06*math.sin(t*2.1)*k,3,'X')@Matrix(((0,0,-1),(1,0,0),(0,-1,0)))).to_quaternion(); setco(me,np.stack([x,y,base(1-1.2*k)+.03*k*np.sin(t*9+x*4)*math.exp(-max(0,t-16.8)*1.5)],1)); R.rotation_euler=(.05*math.sin(t*1.6)*(1-k*.6),0,R.rotation_euler.z)
    anim(u); anch('dormido',H); return R
def _col(n):
    import lib; return lib._CH[n]
def world_S2():
    patio(); s=pot('pr',(5,30,0),st=0,fuego=False); cut_pot((0,0,0)); flag('rd',(-1.35,2.6,0),pole=2.5,area=.4); flag('pr',(0,2.75,0),pole=2.55,area=.4,seed=1); flag('cu',(1.35,2.6,0),pole=2.5,area=.4,seed=2)
    hx=(1.2,-6.0,0); B=empty('S'); h=hammock((hx[0],hx[1],0)); h.rotation_euler.z=.0; p=pot('rd',(hx[0]-.15,hx[1]-.85,0),seed=5,st=5,dens=.34); 
    E=empty('v',(hx[0],hx[1]-.12,.1)); st=steam(E,.0,1.7,2.1,5,.42,seed=20); 
    banana((hx[0]+2.1,hx[1]+1.6,0),2,21,8,.9); banana((hx[0]-1.7,hx[1]+2.0,0),2,22,8,.9)
    scatter(SMALL+PLANTS[2:],[(hx[0]+a,hx[1]+b,0) for a,b in((-1.6,.9),(1.7,.8),(.6,1.5),(-.7,1.7),(0,2.2),(1.2,2.0))],(.7,1),6)
    show(st,16.0,99)
    shot(10.4,12.75,[(10.4,(-.75,-2.55,1.72),(0,0,.66),34),(11.0,(-.5,-2.2,1.35),(0,0,.60),33),(12.75,(.05,-1.95,.92),(0,0,.58),31)],f=4)
    shot(12.75,16.15,[(12.75,(.05,-1.90,.82),(0,0,.57),30),(14.4,(.15,-1.78,.72),(0,0,.555),30),(16.15,(-.12,-1.86,.80),(0,0,.60),31)],f=4.5)
    shot(16.15,18.9,[(16.15,(hx[0]-1.3,hx[1]-3.5,1.25),(hx[0],hx[1]-.1,.95),40),(17.4,(hx[0]-.9,hx[1]-3.55,1.35),(hx[0],hx[1]-.05,1.20),40),(18.9,(hx[0]-.35,hx[1]-3.45,1.6),(hx[0],hx[1],1.42),40)],f=5)
MEATS=[('res',.150,'RES',(-.05,-.17),(.35,.2,.4)),('chivo',.150,'CHIVO',(.17,.13),(.3,.1,2.2)),('pollo',.150,'POLLO',(-.20,.05),(.2,.1,.9)),('gallina',.120,'GALLINA',(.02,.16),(.2,.1,.2)),('cerdo',.150,'CERDO',(.20,-.10),(.4,.2,.6)),('costilla',.115,'COSTILLA AHUMADA',(-.03,-.02),(.45,.1,.3)),('longaniza',.120,'LONGANIZA',(-.17,.20),(.3,0,1))]
MT=[19.75+.60*i for i in range(7)]
def world_B():
    ground(46,M.tex('park_dirt',.42,(.95,.74,.55),1.4,uv=None),.08); hills([(15,5,14,55),(32,17,30,120),(80,44,60,260)],8)
    house((2.9,7.0,0),3.8,3,2.1,'tint',-.45,(.62,.50,.34),(.85,.55,.62)); house((-4.6,10,0),4,3,2.2,'green',.4,(1,.7,.55))
    for p in [((-2.5,5.0,0),6.2,.8,11),((1.0,9.5,0),7.8,1.1,12),((5,6.5,0),7,.7,13),((-5.6,6,0),6.6,.9,14),((-1.4,12.5,0),8.6,.8,15),((3.6,13,0),8.4,1,16),((-3.2,16,0),9,1,17)]: palm(*p)
    for p,s in [((-1.6,4.4,0),31),((1.9,4.3,0),32),((-3.2,3.6,0),33),((3.2,3.4,0),34)]: banana(p,2.0,s,8,.92)
    scatter(PLANTS,[(-.7,4.9,0),(.6,4.7,0),(2.6,2.6,0),(-2.6,2.5,0),(1.3,5.3,0),(-3.4,1.6,0),(3.5,1.8,0)],(.7,1),12); scatter(SMALL,[(1.8,2.3,0),(-1.8,2.6,0),(2.4,1.3,0),(-2.5,1.1,0),(.3,3.8,0)],(.7,1),13); tufts(900,2.4,12,5,avoid=lambda x,y:y<.2 and abs(x)<2.0)
    wd=M.tex('weathered_planks',1.0,(.8,.7,.6))
    for i in range(-5,6): box(.09,.05,1.05+.05*(i%3),(i*.62,3.1,.5),wd,(0,rad((i*37%7)-3),0))
    for z in(.42,.82): box(6.9,.04,.08,(0,3.06,z),wd)
    world('kloofendal_48d_partly_cloudy_puresky',.85,rad(60),(-.55,-.6,.72),(1,.86,.64),4.0); arealight((1.6,-3.6,3.2),(0,0,.7),2.5,90)
    P=pot('rd',(0,0,0),[('yuca',.10,.29,.02,(1.4,.2,.5),.02),('auyama',.10,-.30,-.09,(.3,.3,.8),.024),('maiz',.11,.12,-.27,(.5,.3,.2),.028),('auyama',.085,.10,.31,(.4,.2,.1),.022),('yuca',.09,-.30,.12,(1.5,.1,2.2),.02)],seed=3,st=4,dens=.24); flag('rd',(-1.12,1.75,0),pole=2.55,area=.55)
    for i,((n,s,lab,(x,y),ro),t0) in enumerate(zip(MEATS,MT)):
        o=obj('carne_'+n,food(n),None,(0,0,9),ro,s,P.P); anch(f'carne{i+1}',o); P.splash(t0,x,y,22,i); hx,hy,hz=.0,-.12,.98
        def u(t,o=o,s=s,x=x,y=y,ro=ro,t0=t0,i=i):
            a=t0-.50; d=t0-.17
            if t<a: o.hide_render=True; return
            o.hide_render=False; k=back(a,a+.16,t); 
            if t<d: o.location=(hx,hy,hz+.02*math.sin(t*8)); o.scale=(s*1.35*k+1e-5,)*3; o.rotation_euler=(ro[0]+.7,ro[1],ro[2]+(t-a)*2.2)
            elif t<t0: f=(t-d)/(t0-d); o.location=(lerp(hx,x,f),lerp(hy,y,f),lerp(hz,P.z,f*f)); o.scale=(s*lerp(1.35,1.,f),)*3; r0=ro[2]+(d-a)*2.2; o.rotation_euler=(ro[0]+.7*(1-f),ro[1],lerp(r0,ro[2],f))
            else: e=t-t0; o.location=(x+.005*math.sin(t*1.3+i),y+.005*math.cos(t*1.1+i),P.z+.012-.10*math.exp(-e*5)*math.cos(e*13)+.8*float(P.h(np.array(x),np.array(y),t))*.5); o.rotation_euler=(ro[0]+.05*math.sin(t*1.7+i),ro[1]+.05*math.cos(t*1.9+i),ro[2]); o.scale=(s,)*3
        anim(u)
    # cuatro animales
    sm=M.solid((.95,.40,.008),.5,0,'silueta',0,0,bump=.1); pl=[('sil_vaca',-.26,1.55,.225),('sil_chivo',.50,1.55,.225),('sil_ave',-.24,2.06,.215),('sil_puerco',.50,2.04,.215)]
    for i,(n,x,z,s) in enumerate(pl):
        E=empty('sil',(x,.35,z)); v,f,c=fdata(n); obj('sil',mesh(n,v-v.mean(0)*[1,0,1],f),sm,sc=s,parent=E); anch(n,E); t0=24.02+.17*i
        def u(t,E=E,t0=t0,i=i,z=z): k=back(t0,t0+.25,t)*(1-ss(25.18,25.34,t)); E.scale=(k+1e-5,)*3; E.rotation_euler=(0,.09*math.sin(t*7+i),.25*math.sin(t*3+i)); E.location.z=z+.03*abs(math.sin(t*7+i))
        anim(u)
    # el mismo puerco con tres bigotes
    for i,(b,t0,t1) in enumerate([('bigote1',25.30,26.40),('bigote2',26.40,27.55),('bigote3',27.55,28.85)]):
        p=Pig((0,-1.02,0),0,.56,stache=b,seed=i); show(p.R,t0,t1); anch(f'puerco{i+1}',p.H,(.3,0,.75))
        def u(t,p=p,t0=t0,t1=t1):
            if not(t0-.1<t<t1+.1): return
            f=(t-t0)/(t1-t0); g=f+.115*math.sin(TAU*f)*1.0; x=lerp(-1.75,1.55,g); p.R.location.x=x; p.walk(t,11); k=ss(.22,.40,f)*(1-ss(.62,.82,f)); p.H.rotation_euler.z+=-1.15*k; p.H.rotation_euler.y+=-.06*k
        anim(u)
    shot(18.6,19.35,[(18.6,(1.2,-4.6,1.7),(-.1,.5,1.45),42),(19.35,(.65,-3.1,1.85),(-.05,.3,1.2),41)],f=5)
    shot(19.35,23.75,[(19.35,(.5,-2.05,1.92),(0,.04,.98),36),(21.6,(-.15,-1.9,1.98),(0,.03,.98),36),(23.75,(-.55,-1.8,1.95),(0,.02,.96),36)],f=5,ease=False)
    shot(23.75,25.30,[(23.75,(0,-2.9,1.35),(0,.2,1.50),36),(25.3,(.25,-2.7,1.42),(0,.2,1.50),36)],f=5)
    shot(25.30,28.9,[(25.3,(.15,-3.55,.95),(0,-.6,.78),36),(26.4,(0,-3.3,.92),(0,-.6,.76),36),(27.55,(-.1,-3.1,.90),(.02,-.6,.76),35),(28.9,(-.15,-2.95,.9),(.05,-.6,.75),35)],f=5)
def curtain():
    R=empty('telon',(0,.95,0)); m=M.c.get('telon')
    m,n,l,b=M.new('telon'); b.inputs['Base Color'].default_value=(.36,.004,.007,1); b.inputs['Roughness'].default_value=.62; b.inputs['Sheen Weight'].default_value=.15; b.inputs['Sheen Tint'].default_value=(1,.1,.08,1); H=2.55; W=1.25; nx,ny=130,14; g,f=grid(nx,ny); hs=[]
    for sd in(-1,1): me=mesh('tel',np.zeros((nx*ny,3)),f); hs.append((me,sd)); obj('tel',me,m,parent=R)
    gold=M.solid((.85,.55,.12),.35,.8,'dorado',bump=.15); gg,ff=grid(120,12); x=(gg[:,0]-.5)*2.6; sw=.17*np.abs(np.sin(gg[:,0]*math.pi*5)); V=np.stack([x,-.10-.03*np.sin(gg[:,0]*120)*gg[:,1],H-.02-gg[:,1]*(.24+sw)],1); obj('cenefa',mesh('cen',V,ff),m,parent=R); e=gg[:,1]>.999; v,q=tube(V[e]+[0,-.01,0],.016,8); obj('fleco',mesh('fl',v,q),gold,parent=R); box(2.7,.10,.12,(0,-.04,H+.03),gold,parent=R)
    def u(t):
        k=ss(37.45,38.35,t); w=lerp(1.0,.20,k)
        for me,sd in hs:
            uu=g[:,0]; a=.045+.05*k; X=sd*(W+.03-uu*(W+.03)*w); Y=a*np.sin(uu*44)+.02*np.sin(uu*91+1); cinch=k*.16*np.exp(-((g[:,1]-.62)/.22)**2)*uu; Z=H-g[:,1]*(H-.03); setco(me,np.stack([X+sd*cinch,Y+.012*np.sin(t*2+uu*9)*g[:,1],Z],1))
        R.location.z=lerp(3.6,0,ss(36.35,36.95,t))
    anim(u); return R
def world_C():
    """cocina abierta en la montaña con casas de colores"""
    fl=M.tex('terracotta_floor_tiles',.8,(1,.9,.85),1.2,uv=None); box(7,5,.2,(0,.6,-.1),fl,bev=0); hills([(9,6,16,50),(26,20,34,120),(80,52,60,260)],15)
    wd=M.tex('old_planks_02',1.0,(.75,.55,.42),1.2)
    for x in(-1.95,1.95): box(.16,.16,3.4,(x,2.75,1.6),wd,bev=.015)
    box(4.6,.14,.18,(0,2.75,2.95),wd,bev=.015); 
    for x in np.linspace(-2.1,2.1,6): box(.08,2.6,.12,(x,1.7,3.12),wd)
    # casitas de colores en la ladera
    cs=[(.95,.35,.25),(.98,.75,.20),(.25,.70,.75),(.85,.45,.65),(.45,.75,.35),(.98,.60,.30),(.35,.50,.85),(.95,.88,.70),(.9,.4,.45)]; rng=np.random.RandomState(3); k=0
    for row,(y,z,n,sp) in enumerate([(12.5,.9,7,2.4),(16.5,2.6,8,2.6),(21,4.5,9,3.0)]):
        for i in range(n): x=(i-(n-1)/2)*sp+rng.rand()*.6; c=cs[(k*4+row)%9]; k+=1; h=2.1+.7*rng.rand(); R=house((x,y+rng.rand(),z-1.0),2.0,2.0,h+1.0,'tint',rng.rand()*.3-.15,(1,.55,.45) if k%2 else (.85,.85,.85),c,True)
    ct=M.tex('patterned_terracotta_tiling',1.6,(1,1,1),.6); box(1.15,.62,.86,(-1.62,1.75,.43),M.tex('worn_plaster_wall',.6,(.35,.75,.78)),bev=.02); box(1.25,.70,.05,(-1.62,1.75,.885),wd); box(1.15,.62,.86,(1.62,1.75,.43),M.tex('worn_plaster_wall',.6,(.35,.75,.78)),bev=.02); box(1.25,.70,.05,(1.62,1.75,.885),wd)
    for a,p,s in [(('bananas','bananas_bunch'),(-1.35,1.65,.93),1.5),(('wicker_basket_01','wicker_basket_01'),(1.45,1.68,.92),1.2),(('yellow_onion','yellow_onion'),(1.35,1.62,.99),1.1),(('yellow_onion','yellow_onion'),(1.52,1.70,.99),1.1),(('lemon','lemon'),(1.45,1.58,.98),1),(('jug_01','jug_01'),(-1.85,1.75,.92),1.2),(('wooden_bowl_01','wooden_bowl_01'),(1.95,1.75,.92),1.1)]: obj('deco',model(*a),None,p,(0,0,.4),s)
    obj('platanos',food('platano'),None,(-1.62,1.55,.96),(1.5,0,1.2),.20); obj('yucas',food('yuca'),None,(1.72,1.52,.95),(1.5,0,.9),.18)
    scatter([('potted_plant_02','potted_plant_02_leaves')],[(-2.1,2.3,.30)],(1,1)); scatter(PLANTS,[(-2.6,3.6,0),(2.6,3.7,0),(-1.2,4.3,-.3),(1.1,4.4,-.3),(0,4.8,-.4),(3.2,2.8,0),(-3.3,2.7,0)],(.7,1),5); banana((-2.4,4.6,-.3),1.8,41,8,.9); banana((2.5,4.9,-.3),1.9,42,8,.9); palm((-4,8,0),6.5,.8,43); palm((3.6,9,0),7,.9,44)
    world('mpumalanga_veld_puresky',.9,rad(130),(-.5,-.62,.62),(1,.82,.58),4.0); arealight((1.7,-3.6,3.0),(0,0,.7),2.5,110)
    P=pot('pr',(0,0,0),[i for i in ITEMS['pr'] if i[0]!='cerdo'],seed=1,st=4,dens=.24); flag('pr',(1.0,1.45,0),pole=2.55,area=.55,seed=1)
    rng=np.random.RandomState(6); pos=[(-.10,-.16),(.12,.12),(-.16,.10),(.17,-.08),(.0,-.27),(.02,.0),(-.27,-.04),(.10,.25)]
    for i,(x,y) in enumerate(pos):
        t0=30.05+i*.19; o=obj('maduro',food('maduro',M.food(.22,.8,.25,.3,'maduro',1.0)),None,(0,0,9),sc=.118,parent=P.P); P.splash(t0,x,y,9,50+i); ro=(.18*(i%3-1),.15,i*1.3); a=rng.rand(3)
        if i==1: anch('maduro',o)
        def u(t,o=o,x=x,y=y,t0=t0,ro=ro,a=a,i=i):
            d=t0-t; o.hide_render=d>.75
            if d>.75: return
            if d>0: o.location=(x+(a[0]-.5)*.3*d,y-.1*d,P.z+1.25*(1-(1-d/.75)**1.7)); o.rotation_euler=(ro[0]+d*7,ro[1]+d*5*a[1],ro[2]); o.scale=(.118*min(1,(.75-d)*9+.02),)*3
            else: e=-d; dz=.45*ss(31.3,31.8,t)*0; o.location=(x+.006*math.sin(t+i),y+.006*math.cos(t*1.2+i),P.z+.006-.09*math.exp(-e*5)*math.cos(e*13)+.6*float(P.h(np.array(x),np.array(y),t))); o.rotation_euler=(ro[0]+.05*math.sin(t*2+i),ro[1],ro[2]); o.scale=(.118,)*3
        anim(u)
    # patita de cerdo cocida
    pt=obj('patita',food('patita',M.food(.20,.85,.4,.3,'patita',1.05)),None,(0,0,9),sc=.21,parent=P.P); anch('patita',pt,(0,0,.4)); P.splash(31.72,.02,-.10,14,70); P.splash(35.55,.02,-.10,18,71)
    def u(t):
        k=back(31.62,31.95,t)*(1-ss(33.0,33.35,t)); q=back(35.5,35.85,t); z=lerp(-.22,.055,k)+(.33*q if t>35.4 else 0); pt.hide_render=t<31.6; pt.location=(.02,-.10,P.z+z); pt.rotation_euler=(.10*math.sin(t*4),.22+.09*math.sin(t*5.2),.5*math.sin(t*1.3)+(t>35.5)*.25)
    anim(u)
    # cucharas
    for i,(sd,t0,t1,nm) in enumerate([(-1,32.95,35.45,'salada'),(1,34.35,35.75,'dulce')]):
        S=empty('cs',parent=P.P); L=ladle(sc=1.25,parent=S,wood=sd>0); r=.0575; a=np.arange(28)*TAU/28; q=np.stack([np.outer(np.linspace(0,1,6)*.0545,np.cos(a)).ravel(),np.outer(np.linspace(0,1,6)*.0545,np.sin(a)).ravel(),np.zeros(168)-.004],1); ii=np.arange(5)[:,None]; jj=np.arange(28)[None]; ff=np.stack([ii*28+jj,(ii+1)*28+jj,(ii+1)*28+(jj+1)%28,ii*28+(jj+1)%28],-1).reshape(-1,4); obj('cc',mesh('cc',q,ff),broth_mat('pr'),parent=L); obj('tro',food('cerdo' if sd<0 else 'maduro'),None,(0,0,.006),(.2,.1,.5),.042 if sd<0 else .040,L); L.rotation_euler=(0,0,0 if sd>0 else math.pi); S.rotation_euler=(0,rad(18*sd),0); show(S,t0,t1); anch('cuchara_'+nm,S,(0,0,.10))
        def u(t,S=S,sd=sd,i=i): S.location=(-.17,-.16,P.z+lerp(-.12,.52,ss(33.0,33.75,t))-lerp(0,.30,ss(34.4,34.95,t))*0+.015*math.sin(t*3)-lerp(0,.7,ss(35.1,35.45,t))) if sd<0 else (.19,-.16,P.z+lerp(1.15,.16,ss(34.4,35.1,t))-lerp(0,.4,ss(35.4,35.7,t))+.012*math.sin(t*3))
        anim(u)
    show(curtain(),36.3,99); ground(70,M.tex('leafy_grass',.35,(.8,1,.6),1.2,uv=None),.25,.2,(0,6,-.55),flat=0)
    shot(28.6,29.86,[(28.6,(-1.1,-4.3,1.9),(.1,.7,1.45),42),(29.86,(-.5,-3.1,1.75),(.05,.4,1.25),41)],f=5.6)
    shot(29.86,31.55,[(29.86,(.35,-1.75,1.75),(0,0,.90),36),(31.55,(-.15,-1.55,1.62),(0,0,.86),35)],f=4.5)
    shot(31.55,32.95,[(31.55,(.42,-1.45,1.32),(.02,-.08,.84),31),(32.95,(.10,-1.32,1.24),(.02,-.08,.84),31)],f=4)
    shot(32.95,35.45,[(32.95,(-.35,-2.25,1.45),(-.05,-.1,1.06),34),(34.35,(-.05,-2.25,1.38),(0,-.1,1.09),34),(35.45,(.2,-2.2,1.36),(.02,-.1,1.05),34)],f=4.5)
    shot(35.45,36.7,[(35.45,(.05,-1.75,1.32),(.02,-.1,.95),33),(36.7,(0,-1.62,1.26),(.02,-.1,.97),33)],f=4)
    shot(36.7,39.4,[(36.7,(0,-3.2,1.55),(0,.4,1.18),42),(37.5,(0,-3.35,1.55),(0,.4,1.22),42),(39.4,(0,-2.75,1.55),(0,.4,1.20),42)],f=6.3)
def arch_wall(y,x0,n,w,h,mat,trim,z=0,rot=0,parent=None):
    """galería colonial con arcos"""
    R=empty('arcos',(x0,y,z),(0,0,rot)); r=w*.36; hs=h*.52; parts=[]
    for i in range(n):
        cx=(i+.5)*w; a=np.linspace(math.pi,0,17); inn=[(cx-r,0)]+[(cx+r*math.cos(b),hs+r*math.sin(b)) for b in a]+[(cx+r,0)]; top=[(cx-w/2,0),(cx-w/2,h)]+[(lerp(cx-w/2,cx+w/2,(j+1)/16),h) for j in range(15)]+[(cx+w/2,h),(cx+w/2,0)]; k=len(inn); V=[(x,0,zz) for x,zz in inn]+[(x,0,zz) for x,zz in top[:k]]+[(x,.35,zz) for x,zz in inn]; F=[[j,j+1,k+j+1,k+j] for j in range(k-1)]+[[2*k+j,2*k+j+1,j+1,j] for j in range(k-1)]; parts.append((np.array(V),np.array(F),None))
        t=np.array([(cx+(r+.05)*math.cos(b),-.03,hs+(r+.05)*math.sin(b)) for b in a]); v,f=tube(t,.055,8); obj('mold',mesh('mold',v,f),trim,parent=R)
    for i in range(n+1): v,f=lathe([(0,0),(.17,0),(.17,.12),(.12,.18),(.105,hs*.5),(.095,hs-.16),(.14,hs-.10),(.17,hs),(0,hs)],28); obj('col',mesh('col',v,f),trim,(i*w,-.10,0),parent=R)
    v,f,c=merge(parts); obj('muro',mesh('muro',v,f,smooth=False),mat,parent=R); box(n*w+.3,.22,.14,(n*w/2,-.05,h+.04),trim,parent=R); return R
def vitral(cx,y,z,r,parent=None):
    cs=[(.9,.05,.04),(.98,.65,.03),(.03,.22,.75),(.04,.5,.15),(.95,.40,.03)]; n=9
    for ring,(a,b) in enumerate([(0,.45),(.47,.74),(.76,1)]):
        for i in range(n):
            t=np.linspace(math.pi*i/n+.02,math.pi*(i+1)/n-.02,5); V=[(cx+r*a*math.cos(q),y,z+r*a*math.sin(q)) for q in t]+[(cx+r*b*math.cos(q),y,z+r*b*math.sin(q)) for q in t]; F=[[j,j+1,5+j+1,5+j] for j in range(4)]; obj('vit',mesh('vit',np.array(V),np.array(F),smooth=False),M.solid(cs[(i+ring*2)%5],.1,0,'vitral',.9,.5))
def chili():
    R=empty('aji'); B=empty('ajic',parent=R); obj('aji',food('aji',M.food(.12,1,.1,.06,'ajim',1.05)),None,(0,0,.40),sc=.245,parent=B); red=M.solid((.62,.02,.01),.3,0,coat=.6); wh=M.solid((.93,.93,.90),.1,0,'ojoaji',.08,1); bk=M.solid((.015,.01,.01),.05,0,'pup',0,1); shoe=M.solid((.95,.62,.05),.4,0,coat=.4); v,f=ico(3); E=[]
    for s in(-1,1):
        e=empty('ojo',(s*.036,-.074,.49),parent=B); obj('ojo',mesh('oj',v,f),wh,sc=(.034,.022,.042),parent=e); p=obj('pu',mesh('pu',v,f),bk,(0,-.017,0),sc=(.017,.010,.022),parent=e); obj('br',mesh('br',v,f),M.solid((1,1,1),.2,0,'brillo',3),(.005,-.026,.010),sc=.005,parent=e); c=obj('ce',mesh('ce',v,f),bk,(0,-.012,.060),(0,s*.25,0),(.022,.004,.0045),e); E.append((e,p,c,s))
    mo=obj('boca',mesh('bo',v,f),M.solid((.10,.0,.0),.4),(0,-.083,.412),sc=(.024,.010,.010),parent=B); lim=[]
    for s in(-1,1):
        L=empty('pierna',(s*.035,0,.235),parent=B); a,b=tube([(0,0,0),(0,-.004,-.10),(0,0,-.205)],.011,10); obj('pi',mesh('pi',a,b),red,parent=L); obj('za',mesh('za',v,f),shoe,(0,-.022,-.212),sc=(.026,.045,.021),parent=L); W=empty('brazo',(s*.075,0,.455),parent=B); a,b=tube([(0,0,0),(s*.06,-.01,-.055),(s*.07,-.05,-.12)],.009,10); obj('br',mesh('br',a,b),red,parent=W); obj('ma',mesh('ma',v,f),M.solid((.95,.95,.92),.5),(s*.07,-.055,-.13),sc=.022,parent=W); lim.append((L,W,s))
    return R,B,E,mo,lim
def world_D():
    """patio colonial de La Habana"""
    tl=M.tex('patterned_terracotta_tiling',.75,(1.05,1,.95),.7,1,uv=None); box(16,16,.2,(0,2,-.1),tl,bev=0); ye=M.tex('yellow_plaster',.35,(1.05,.86,.55),1.0,uv=None,sat=1.2); wh=M.solid((.80,.77,.69),.7,bump=.25,bs=25,var=.12); bl=M.tex('worn_plaster_wall',.4,(.45,.68,.78),uv=None)
    arch_wall(4.6,-5.4,5,2.16,3.2,ye,wh); box(11.4,.2,3.2,(0,7.0,1.6),bl,bev=0); box(11.4,2.6,.16,(0,5.9,3.3),wh,bev=.02); box(11.4,.25,2.8,(0,6.4,4.7),ye,bev=0)
    for i in range(5):
        cx=-4.32+i*2.16; dg=M.tex('green_rough_planks',.8,(.35,.75,.68),sat=1.4,val=1.2)
        for s in(-1,1): box(.52,.06,1.9,(cx+s*.27,6.86,.95),dg); box(.44,.05,1.55,(cx+s*.23,6.24,4.25),dg)
        vitral(cx,6.84,1.98,.54); vitral(cx,6.25,5.06,.46); box(1.25,.08,.09,(cx,6.85,1.93),wh)
    ir=M.solid((.03,.035,.04),.45,.7)
    for x in np.arange(-5.4,5.41,.14): v,f=tube([(x,4.72,3.36),(x,4.72,4.18)],.011,6); obj('bar',bpy.data.meshes.get('bar') or mesh('bar',np.array(v)-[x,0,0],f),ir,(x,0,0))
    box(10.9,.07,.05,(0,4.72,4.20),M.solid((.25,.12,.05),.4)); box(10.9,.05,.04,(0,4.72,3.42),ir)
    rf=M.tex('clay_roof_tiles_02',.8,(1,.8,.7),1.4); box(11.8,1.5,.1,(0,5.85,6.35),rf,(.35,0,0),bev=0)
    for s in(-1,1): box(.2,12,6,(s*5.6,1,3),ye,bev=0)
    palm((-3.4,3.4,0),4.6,.5,61,16,1.9); banana((3.5,3.5,0),1.6,62,8,.85); 
    for x,y,s in [(-1.75,3.7,1.25),(1.85,3.8,1.2),(-2.9,2.2,1.1),(3.0,2.0,1.15),(-.4,4.1,.9)]:
        for q in('leaves','pot','dirt'): 
            o=obj('maceta',model('potted_plant_02','potted_plant_02_'+q),None,(x,y,0 if q=='pot' else .0),(0,0,x),s); G.setdefault('mac',[]).append((o,q))
    scatter([('pachira_aquatica_01','pachira_aquatica_01_leaves_a')],[(-2.4,3.2,.45),(2.6,3.0,.45)],(1.1,1.4),3); scatter(SMALL,[(-3.4,3.1,.02),(3.4,3.0,.02),(-3.0,3.6,.02),(3.8,2.8,.02)],(1,1.3),7)
    world('kloofendal_48d_partly_cloudy_puresky',.9,rad(20),(-.45,-.62,.85),(1,.85,.62),4.0); arealight((1.8,-3.6,3.0),(0,0,.8),2.5,110)
    P=pot('cu',(0,0,0),seed=2,st=4,dens=.24); flag('cu',(-1.22,1.6,0),pole=2.6,area=.55,seed=2)
    # AJIACO en 3D
    wm=M.solid((.96,.93,.85),.28,0,'letra',.12,.6); reds=[]
    adv=[.165,.120,.105,.165,.160,.165]; xs=np.cumsum([0]+adv[:-1])+np.array(adv)/2-sum(adv)/2; rng=np.random.RandomState(9)
    for i,ch in enumerate('AJIACO'):
        if i<3: m,n,l,b=M.new('letroja'); b.inputs['Roughness'].default_value=.45; b.inputs['Coat Weight'].default_value=.15; reds.append(b)
        else: m=wm
        ch2=ch; E=empty('let',(xs[i]*1.22,-.36,1.52)); text3d(ch2,.42,.035,m,parent=E); t0=40.22+i*.13; a=rng.rand(4)-.5
        if i==2: # tilde que aparece con "ají"
            v,f=tube([(-.012,0,.0),(.032,0,.048)],.014,10); td=obj('tilde',mesh('tilde',v,f),m,(0,0,.158),parent=E)
        def u(t,E=E,t0=t0,a=a,i=i,x=xs[i]*1.22):
            k=back(t0,t0+.38,t); q=ss(41.5,41.8,t)*(1 if i<3 else 0); E.location=(x+a[0]*3*(1-k),-.36-1.2*(1-k),1.52+(1.0+a[1])*(1-k)+.012*math.sin(t*2.2+i*.6)+q*.03*abs(math.sin((t-41.5)*6+i*.6))*math.exp(-(t-41.5)*.9)); E.rotation_euler=(a[2]*5*(1-k),a[3]*5*(1-k),a[0]*8*(1-k)); E.scale=(max(1e-4,min(1,(t-t0)*8))*(1+.10*q),)*3
        anim(u)
    anch('ajiaco',empty('aa',(0,-.36,1.52)))
    def ru(t):
        for i,b in enumerate(reds):
            k=ss(41.56+i*.12,41.72+i*.12,t); c=[lerp(p,q,k) for p,q in zip((.96,.93,.85),(.85,.008,.004))]; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Emission Color'].default_value=(1,.02,.005,1); b.inputs['Emission Strength'].default_value=.0+k*(.30+.08*math.sin(t*9))
        td.scale=(back(41.80,42.0,t)+1e-4,)*3
    anim(ru); L=bpy.data.lights.new('rojo','POINT'); L.color=(1,.06,.02); L.shadow_soft_size=.2; obj('rojo',L,None,(-.3,-.75,1.52)); anim(lambda t:setattr(L,'energy',2.5*ss(41.56,41.8,t)))
    # letrero OPCIONAL
    S=empty('letrero',(.28,-.98,0)); w=M.tex('weathered_planks',2.2,(1,.85,.65)); box(.60,.035,.22,(0,0,.60),w,(0,.03,0),.008,parent=S); box(.045,.03,.70,(0,.028,.33),w,parent=S); text3d('OPCIONAL',.155,.008,M.solid((.35,.02,.01),.5),(0,-.026,.60),(rad(90),-.03,0),parent=S,bev=.001); anch('opcional',S,(0,0,.62)); anim(lambda t:(setattr(S,'scale',(back(43.72,44.02,t)+1e-4,)*3),setattr(S,'rotation_euler',(0,.05*math.sin((t-44)*16)*math.exp(-max(0,t-44)*3)*(t>43.9),0)))); show(S,43.7,99)
    R,B,E,mo,lim=chili(); show(R,42.7,99); R.scale=(1.25,)*3; anch('chili',B,(0,0,.4))
    def cu(t):
        sp=0; x=-.20; 
        if t<44.0: f=ss(42.75,44.0,t)*.35+.65*min(1,max(0,(t-42.75)/1.25)); x=lerp(-2.1,-.24,f); sp=1-ss(43.85,44.02,t); face=1
        elif t<45.75: x=-.24; face=0
        else: f=(t-45.75)/2.0; x=-.24-2.5*max(0,f)**1.25; sp=ss(45.7,45.9,t); face=-1
        yaw={1:1.15,0:0,-1:-1.2}[face]; k=ss(43.9,44.12,t); yaw=lerp(1.15,.35,k) if t<45.45 else lerp(.35,-1.15,ss(45.45,45.75,t)); rn=t*21; hop=.05*math.exp(-max(0,t-44.12)*4)*abs(math.sin((t-44.12)*14))*(t>44.12)
        R.location=(x,-.98,0); R.rotation_euler=(0,0,yaw); B.location=(0,0,.03+.030*abs(math.sin(rn))*sp+hop*2); lean=.24*sp; B.rotation_euler=(lean,.05*math.sin(rn)*sp-.16*ss(44.9,45.1,t)*(1-ss(45.4,45.6,t)),0); st=1+.12*math.sin(rn*2)*sp*.3+.14*math.exp(-max(0,t-44.12)*5)*(t>44.12); B.scale=(1/st**.5,1/st**.5,st)
        su=ss(44.1,44.2,t)*(1-ss(45.2,45.4,t)); sad=ss(45.0,45.3,t)
        for L,W,s in lim: L.rotation_euler=(1.0*s*math.sin(rn)*sp,0,0); W.rotation_euler=(-.9*s*math.sin(rn)*sp+.0,-s*(1.9*su),0)
        bl=1-.9*(abs((t%1.7)-.8)<.05)
        for e,p,c,s in E: g=1+.38*su; e.scale=(g,1,g*bl); p.location=(.012*(.4+su*.8)*(1 if t<45.4 else 0),-.017,.004*su); p.scale=(.017*(1-.25*su),.010,.022*(1-.25*su)); c.location.z=.060+.018*su; c.rotation_euler=(0,s*lerp(-.15,.55,max(sad,su*.4)),0)
        mo.scale=(.024+.004*su,.010,.008+.020*su)
    anim(cu)
    shot(39.2,41.45,[(39.2,(.9,-4.3,1.55),(-.05,.8,1.55),42),(40.3,(.4,-3.5,1.55),(-.02,.4,1.48),41),(41.45,(.05,-2.9,1.5),(0,.2,1.42),40)],f=5.6)
    shot(41.45,42.75,[(41.45,(-.10,-1.95,1.62),(-.06,-.02,1.38),36),(42.75,(-.24,-1.6,1.60),(-.12,-.02,1.42),35)],f=4)
    shot(42.75,44.05,[(42.75,(-1.35,-3.0,.62),(-1.15,-.9,.55),36),(44.05,(-.15,-2.75,.62),(.02,-.9,.58),34)],f=4.5,ease=False)
    shot(44.05,45.55,[(44.05,(.06,-2.85,.74),(.08,-.95,.62),40),(45.55,(.03,-2.62,.72),(.08,-.95,.62),39)],f=4)
    shot(45.55,48,[(45.55,(.1,-3.2,.85),(0,-.7,.76),40),(48,(-.15,-3.6,.95),(-.15,-.5,.85),41)],f=5)
def world_E():
    """el corral"""
    ground(40,M.tex('brown_mud_02',.45,(.95,.80,.66),1.6,.8,uv=None),.10,flat=.6); hills([(18,5,14,60),(38,14,30,130),(85,30,60,260)],21,trees=2200); tufts(900,5.5,13,3,avoid=lambda x,y:abs(x)<3.4 and -4<y<4.4)
    wd=M.tex('weathered_planks',.9,(.80,.66,.52)); rng=np.random.RandomState(1)
    for y,x0,x1 in [(3.5,-3.6,3.6)]:
        for i in range(8): x=lerp(x0,x1,i/7); box(.13,.13,1.45,(x,y,.62),wd,(0,rad(rng.rand()*5-2.5),0),.02)
        for z in(.38,.78,1.16): box(x1-x0+.2,.05,.15,(0,y-.08,z),wd,(0,rad(rng.rand()*1.4-.7),0),.012)
    for x in(-3.6,3.6):
        for i in range(6): box(.13,.13,1.4,(x,3.5-i*1.25,.60),wd,bev=.02)
        for z in(.38,.78,1.16): box(.05,6.4,.15,(x,.4,z),wd,bev=.012)
    house((3.4,6.6,0),4.2,3,2.4,'tint',-.3,(1,.6,.5),(.85,.30,.22)); palm((-3.2,6,0),6.3,.8,71); palm((1.0,9.5,0),7.8,.9,72); palm((-5.6,9,0),7.5,.8,73); banana((-1.4,5.2,0),1.9,74,8,.95); banana((.5,5.6,0),2,75,8,.9); banana((-3.6,4.8,0),2,76,8,.9)
    scatter(PLANTS,[(-2.4,4.3,0),(2.0,4.4,0),(0,4.3,0),(-.9,4.6,0),(3.2,4.4,0)],(.7,1),9)
    # paja
    V=[];F=[];C=[]
    for i in range(1500): a=rng.rand()*TAU; r=1.0+2.0*rng.rand()**.7; x,y=r*math.cos(a),1.2+r*math.sin(a)*.8; b=rng.rand()*TAU; l=.09+.10*rng.rand(); k=len(V); dx,dy=math.cos(b)*l,math.sin(b)*l; z=.025+.05*rng.rand(); V+=[(x-dx,y-dy,z),(x+dx,y+dy,z+.03*rng.rand()),(x+dx,y+dy,z+.012),(x-dx,y-dy,z+.012)]; F.append([k,k+1,k+2,k+3]); C+=[np.array([.62,.44,.15])*(.6+.7*rng.rand())]*4
    obj('paja',mesh('paja',np.array(V),np.array(F),np.array(C)),M.leaf((1,1,1),.6,.2)); 
    # mesa con mantel
    TZ=.66; tw=.62; g,f=grid(90,90); x=(g[:,0]-.5)*2; y=(g[:,1]-.5)*2; r=np.maximum(np.abs(x),np.abs(y)); th=np.arctan2(y,x); drop=np.clip(r-tw/1.02,0,1); X=np.where(r>tw,x*tw/np.maximum(r,1e-6)*(1+.10*drop+.07*drop*np.sin(th*16)),x); Y=np.where(r>tw,y*tw/np.maximum(r,1e-6)*(1+.10*drop+.07*drop*np.sin(th*16+1)),y); Z=TZ+.004-np.clip(r-tw,0,1)*.95; obj('mantel',mesh('mantel',np.stack([X,Y,Z],1),f,uv=g*[3.4,3.4]),M.tex('gingham_check',1.,(1,1,1),.35,uv=True)); box(tw*2-.02,tw*2-.02,.04,(0,0,TZ-.02),wd)
    for a in(-1,1):
        for b in(-1,1): box(.07,.07,TZ-.03,(a*.52,b*.52,(TZ-.03)/2),wd)
    ce=M.solid((.90,.87,.80),.16,0,'loza',0,.9); v,f=lathe([(0,.012),(.075,.010),(.08,0),(.09,.004),(.095,.02),(.13,.055),(.185,.078),(.190,.084),(.183,.086),(.13,.066),(.10,.034),(.0,.026)],80); Pt=empty('plato',(0,-.10,TZ+.006)); obj('plato',mesh('plato',v,f),ce,parent=Pt); v2,f2=lathe([(0,.0),(.12,.0),(.21,.016),(.24,.026),(.236,.032),(.2,.024),(.0,.010)],80); obj('base',mesh('base',v2,f2),ce,(0,0,-.004),parent=Pt); Pt.scale=(1.25,)*3
    # borde pintado
    a=np.linspace(0,TAU,81); v,f=tube(np.stack([.187*np.cos(a),.187*np.sin(a),.0855+0*a],1),.0022,6,False); obj('filo',mesh('filo',v,f),M.solid((.05,.18,.55),.2,coat=.8),parent=Pt); s=Soup('cu',Pt,[],4,z=0,boil=0); s.o.scale=(.366,.366,.22); s.o.location=(0,0,.0715)
    for n,sc,x,y,ro,z in [('maiz',.062,-.055,.045,(.4,.2,.2),.074),('yuca',.050,.06,.05,(1.4,.2,.6),.075),('pollo',.055,-.02,-.045,(.2,.1,.5),.077),('auyama',.052,.075,-.03,(.3,.3,.8),.074),('platano',.055,-.085,-.02,(1.35,.1,1.9),.074),('res',.042,.02,.095,(.3,.2,.4),.076),('longaniza',.034,.03,.005,(.2,0,1),.080)]: obj(n,food(n),None,(x,y,z),ro,sc,Pt)
    rg=np.random.RandomState(3); V=[];F=[]
    for i in range(46): rr=.12*math.sqrt(rg.rand()); a=rg.rand()*TAU; b=rg.rand()*TAU; k=len(V); q=.0045; V+=[(rr*math.cos(a)+q*math.cos(b+j*TAU/5),rr*math.sin(a)+q*math.sin(b+j*TAU/5),.0745+.012*rg.rand()+.002*(j%2)) for j in range(5)]; F.append([k+j for j in range(5)])
    obj('cil',mesh('cil',np.array(V),np.array(F),smooth=False),M.solid((.07,.28,.03),.4),parent=Pt); steam(Pt,.08,.55,.34,3,.20,seed=31)
    stl=M.solid((.80,.79,.76),.16,1,'acero2'); v,f=ico(3); Sp=empty('cuch',(.36,-.12,TZ+.012),(0,0,-.12)); obj('c1',mesh('c1',v,f),stl,(0,.10,.004),sc=(.027,.040,.007),parent=Sp); v,f=tube([(0,.07,.006),(0,.0,.012),(0,-.12,.006)],[.004,.004,.008],10); obj('c2',mesh('c2',v,f),stl,parent=Sp)
    for sd,r0 in((-.36,'tenedor'),): 
        T=empty(r0,(sd,-.12,TZ+.012),(0,0,.12)); v,f=tube([(0,.05,.006),(0,-.02,.012),(0,-.13,.006)],[.004,.004,.008],10); obj('t2',mesh('t2',v,f),stl,parent=T); box(.034,.03,.003,(0,.06,.007),stl,bev=.001,parent=T)
        for j in range(4): box(.0045,.055,.003,(-.0145+j*.0097,.10,.007),stl,bev=.001,parent=T)
    v,f=lathe([(0,0),(.030,0),(.034,.004),(.030,.012),(.034,.10),(.037,.13),(.0345,.13),(.031,.10),(.027,.016),(0,.014)],40); gl=M.new('cristal'); gl[3].inputs['Base Color'].default_value=(.85,.95,.95,1); gl[3].inputs['Roughness'].default_value=.02; gl[3].inputs['Alpha'].default_value=.25; gl[3].inputs['Coat Weight'].default_value=1; obj('vaso',mesh('vaso',v,f),gl[0],(.33,.26,TZ+.005),sc=1.35); v,f=lathe([(0,.018),(.0265,.018),(.030,.095),(0,.095)],32); obj('jugo',mesh('jugo',v,f),M.solid((.95,.45,.04),.15,0,'jugo',.12,.6),(.33,.26,TZ+.005),sc=1.33)
    fv,ff=ico(2); vz=empty('florero',(-.33,.30,TZ+.005)); v,f=lathe([(0,0),(.035,0),(.055,.04),(.045,.09),(.022,.12),(.028,.135),(.02,.135),(.0,.12)],36); obj('fl',mesh('fl',v,f),M.solid((.05,.30,.45),.2,coat=.8),parent=vz)
    for i in range(6):
        a=i*1.05; tip=(.07*math.cos(a),.07*math.sin(a),.25+.03*(i%3)); v,f=tube([(0,0,.12),(.02*math.cos(a),.02*math.sin(a),.2),tip],.003,6); obj('ta',mesh('ta',v,f),M.solid((.10,.30,.05),.5),parent=vz); col=[(.9,.10,.06),(.98,.68,.05),(.95,.35,.5)][i%3]
        for j in range(7): b=j*TAU/7; obj('pet',mesh('pet',fv,ff),M.solid(col,.5),(tip[0]+.020*math.cos(b),tip[1]+.020*math.sin(b),tip[2]),(0,0,b),(.017,.010,.005),vz)
        obj('cen',mesh('cenf',fv,ff),M.solid((.95,.65,.05),.6),tip,sc=.010,parent=vz)
    # puercos con servilleta
    PG=[(-1.35,1.0,-.55,.66,1),(-.52,1.62,-1.25,.70,2),(.50,1.66,-1.85,.70,1),(1.38,1.05,-2.55,.66,2),(-1.75,-.35,.10,.60,2),(1.78,-.30,3.05,.60,1)]; pp=[]
    for i,(x,y,r,s,b) in enumerate(PG): p=Pig((x*1.04,y+.08,0),r,s*1.12,bib=b,seed=i*1.3); pp.append((p,x,y,r,i)); anch(f'cerdo{i}',p.H,(.3,0,.5))
    def u(t):
        for p,x,y,r,i in pp:
            k=ss(55.2+i*.08,55.6+i*.08,t); p.idle(t,look=.10*math.sin(t*.9+i)*k,tilt=.22*math.sin(t*2.0+i*1.7)*k,nod=.02+.10*abs(math.sin(t*4+i))*k,sit=.62 if i<4 else .25); p.B.location.z+=.05*abs(math.sin((t-55.1)*9+i*.7))*math.exp(-max(0,t-55.1)*1.6)*(t>55.1)
    anim(u); show([p.R for p,*_ in pp],54.42,99)
    world('kloofendal_48d_partly_cloudy_puresky',.95,rad(100),(-.5,-.6,.75),(1,.86,.66),3.1); arealight((1.5,-3.2,2.8),(0,0,.7),2.2,70)
    c=(0,-.10,TZ+.08)
    shot(47.7,50.72,[(47.7,(.55,-.95,1.38),(0,-.09,.74),35),(50.72,(.15,-.78,1.16),(0,-.09,.75),32)],f=5.6)
    shot(50.72,52.72,[(50.72,(-.62,-.62,.98),(0,-.09,.76),30),(52.72,(-.30,-.72,1.02),(0,-.09,.76),30)],f=5)
    shot(52.72,54.42,[(52.72,(0,-.42,1.62),(0,-.085,.70),35),(54.42,(.02,-.50,1.40),(0,-.085,.72),34)],f=6.3)
    shot(54.42,56.75,[(54.42,(.02,-.62,1.32),(0,-.085,.73),34),(54.86,(.0,-3.75,1.72),(0,.55,.92),43),(56.75,(-.12,-3.35,1.60),(0,.55,.90),42)],f=6.3)
    shot(56.75,58,[(56.75,(.10,-1.15,1.10),(.02,1.1,.92),40),(58,(-.10,-.95,1.08),(-.02,1.1,.92),40)],f=4)
WORLDS=dict(foto=(photo_scene,[(0,0.04)]),A1=(world_A,[(0,10.5)]),S2=(world_S2,[(10.5,18.8)]),B=(world_B,[(18.8,28.72)]),C=(world_C,[(28.72,39.25)]),D=(world_D,[(39.25,47.85)]),E=(world_E,[(47.85,57.95)]),A2=(world_A,[(57.95,69.85)]))
