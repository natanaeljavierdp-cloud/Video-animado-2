from env import *
Z0=(0,0,0,0)
def PP(t,L,sunc,foc,ap=14,fgr=16,vmax=25,volc=(.3,.25,.18),sh={},**k):
    s=dict(skyT=(.12,.25,.42),skyH=(.75,.62,.45),ambU=(.26,.32,.40),ambD=(.12,.10,.07),rimc=(.5,.38,.2),fogc=(.16,.2,.22),fogs=(.6,.42,.2),fog=(.02,4,6,.5),bump=.8,shs=.06,cloud=.6,sunsz=1,ao=.3,leafT=1.,stars=0,lp0=Z0,lp1=Z0,lc0=(0,0,0),lc1=(0,0,0)); s.update(sh)
    return dict(t=t,L=L,sunc=sunc,foc=foc,ap=ap,fgr=fgr,vmax=vmax,volc=volc,shade=s,**k)
def dist(W,p): return max(.1,W.proj(p)[2])
JUNG=dict(skyT=(.10,.20,.20),skyH=(.50,.58,.42),ambU=(.17,.25,.22),ambD=(.05,.07,.04),fogc=(.10,.17,.155),fogs=(.55,.50,.26),fog=(.055,3,7,.7),cloud=0,sunsz=.5,ao=.35)
GOLD=dict(skyT=(.12,.26,.42),skyH=(1.0,.66,.34),ambU=(.24,.29,.38),ambD=(.13,.10,.06),fogc=(.26,.24,.22),fogs=(.75,.45,.18),fog=(.02,6,8,.5),ao=.35)
class Shot:
    sc=(0,0,0); ssz=20; hide=(); an={}; dyn=0
    def bits(s,b,g,t): pass
    def anchors(s,t): return {}
class A(Shot): # mazorca en la oscuridad
    ssz=9
    def __init__(s,W):
        s.W=W; s.e=W.empty((0,0,0)); s.p=W.ob(W.me('pod',*pod(2,.44,150,100),W.mat('pod_orange',.25)),'main',(0,0,0),(pi,.12,0),parent=s.e)
        W.ob(W.me('st',*tube([(0,0,.95),(.05,0,1.25),(.0,.1,1.9),(-.3,.3,3)],[.05,.06,.075,.09],12,1,3),W.mat('bark')),'main',parent=s.e)
        for i,(l,r,c) in enumerate([((-1.5,1.6,1.7),(0,0,0),1.2),((1.6,1.9,1.1),(.3,0,2),1.3),((-1.8,2.6,-.9),(.2,.4,3),1.4),((1.7,2.8,-1.3),(0,0,1),1.4),((0,3.6,2.2),(0,0,4),1.6),((.4,4.2,-1.8),(0,0,5),1.6)]): W.ob(cl(W,'leaf_cacao',40,.75,.75,.27,60+i%3),'bg',l,r,c)
        for x,y in((-2.2,5),(2.4,6),(.4,8)): W.ob(cached(W,('tk',),lambda:W.me('tk',*tube([(0,0,-14),(.1,0,0),(0,.1,16)],.35,16,2,5),W.mat('bark'))),'bg',(x,y,0))
        fgleaves(W,[((-1.15,-1.9,1.15),(0,0,0),.8),((1.2,-2.2,-1.25),(0,.4,2),.8)])
        s.L=(.75,.75,.5)
    def up(s,t):
        t=min(t,2.94) if t<3.3 else t-.36
        W=s.W; q=1-(1-min(t/2.94,1))**2.1; s.e.rotation_euler=(0,0,-.5+t*.33); d=8.2-5.35*q; W.look((-.9+1.2*q,-d,-.9+1.0*q),(0,0,-.05),35,.10*(1-q),t)
        k=ss(-.6,.7,t)
        return PP(t,s.L,(2.3*k,1.55*k,.8*k),dist(W,(0,-.35,0)),26,16,9,(.16,.11,.06),dict(skyT=(.008,.014,.026),skyH=(.03,.04,.05),ambU=(.035,.05,.085),ambD=(.03,.022,.02),rimc=(1.0,.62,.28),fogc=(.018,.028,.042),fogs=(.10,.06,.03),fog=(.07,3.5,0,.8),cloud=0,sunsz=.0,stars=.9,lp0=(-1.6,-2.8,1.4,2.2),lc0=(2.3*k,1.9*k,1.25*k),ao=.2),lift=.8,vg=.75,bl=.2,flare=.4*k,sp=(1.02,.86))
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,-.6,0),(3.5,4,4.5),90,(1,.72,.38),.010,.55,2.6)
class B(Shot): # selva + vasija + Ecuador
    ssz=34; sc=(0,-4,2)
    def __init__(s,W):
        s.W=W; g=R(4); hf=lambda X,Y:noise2(X,Y,5,.35)*.35*np.clip((X**2+Y**2)/9,.12,1)+.16*np.exp(-((X-.05)**2+(Y-.1)**2)/.5); s.hf=hf
        W.ob(W.me('g',*ground(70,70,200,0,1,1,.35,lambda X,Y,Z:hf(X,Y)),W.mat('ground')),'bg'); litter(W,1500,14,16,.02,1,.22,c=(0,-1),hf=hf); litter(W,260,10,12,.03,2,.18,c=(0,0),hf=hf,tex='leaf_dark')
        for i,(x,y) in enumerate([(-3.2,3.5),(3.6,4.6),(-5.5,-3),(4.6,-5),(-3.4,-9.5),(3.2,-13),(-6,-16),(6.5,1),(-7.5,6),(0.8,9),(7,9),(-3,13),(4,15),(-9,-8),(9,-10)]): bigtree(W,(x,y,0),14,i,.45+.1*(i%3),canopy=5)
        for i in range(46):
            a=g.random()*6.3; q=g.uniform(1.9,9); x,y=q*math.cos(a),q*math.sin(a)
            if abs(x)<1.25 and y<1.6: continue
            fern(W,(x,y,hf(x,y)),g.uniform(.8,1.7),i,'bg','palm' if i%2 else 'palm',8)
        for i in range(12): W.ob(cl(W,'leaf_dark',60,.8,.6,.27,70+i%4),'bg',(g.choice([-1,1])*g.uniform(2,5),g.uniform(-14,5),g.uniform(.4,3.8)),(0,0,g.random()*6),1.2)
        wall(W,11,34,13,75,1); wall(W,17,44,16,60,2,'leaf_green'); wall(W,0,14,8,16,3,x=-11); wall(W,0,14,8,16,4,x=11)
        # vasija
        pr=[(.16,0),(.30,.05),(.42,.18),(.47,.34),(.44,.50),(.33,.63),(.23,.71),(.20,.79),(.235,.88),(.27,.92),(.265,.945),(.235,.93),(.19,.86),(.165,.78),(.18,.70),(.3,.6),(.38,.45)]; q=np.linspace(0,16,90); pr=np.stack([np.interp(q,range(17),[p[i] for p in pr]) for i in(0,1)],1); m=lambda a,v:1+.008*np.sin(a*3+v*7)+.006*np.sin(a*7)
        s.v=W.empty((0,0,-.10),(.30,-.34,.5),1.25); W.ob(W.me('vaso',*lathe(pr,110,mod=m),W.mat('vessel','semi')),'main',parent=s.v)
        for a in(.4,.4+pi): W.ob(W.me('asa',*tube([(.42*math.cos(a),.42*math.sin(a),.44),(.56*math.cos(a),.56*math.sin(a),.52),(.52*math.cos(a),.52*math.sin(a),.66),(.31*math.cos(a),.31*math.sin(a),.65)],.035,10),W.mat('clay','semi')),'main',parent=s.v)
        W.ob(W.me('res',*lathe([(.001,.80),(.1,.81),(.175,.80)],30),W.mat('soilcacao','semi')),'main',parent=s.v); W.ob(W.me('rb',*beanpile(40,.14,.14,.05,.05,3),W.mat('bean_dry','semi')),'main',(0,0,.80),parent=s.v)
        W.ob(W.me('suelo',*lathe([(.02,.30),(.45,.27),(.62,.19),(.95,.05),(1.5,-.1)],60,mod=lambda a,v:1+.08*np.sin(a*3)+.05*np.sin(a*8+v*5),ru=3,rv=1),W.mat('soil')),'main',(.05,.12,-.06)); W.ob(W.me('rb2',*beanpile(46,.42,.22,.03,.075,5,False),W.mat('bean_dry','semi')),'main',(.55,-.62,.13))
        for i in range(5):
            V,F,U=lathe(pr[34:44+i],14,i,i+.5); c=V.mean(0); W.ob(W.me('tiesto',V-c,F,U,W.mat('vessel','semi')),'main',(-.75+.22*i*(1 if i%2 else -1)*.8,-.55-.12*i%.5,.13),(1.2,.3*i,i),1.2)
        for i in range(14):
            a=g.random()*6.3; q=g.uniform(.9,2.2); V,F,U=lathe([(.001,-.5),(.45,-.35),(.55,0),(.35,.4),(.001,.5)],9,mod=lambda a,v:1+.2*np.sin(a*2+i)+.1*np.sin(a*5)); W.ob(W.me('p',V*[1,.8,.6],F,U,W.mat('rock')),'main',(q*math.cos(a),q*math.sin(a),.03),(0,0,a),g.uniform(.1,.28))
        s.f=Flag(W,'ec',(-.80,1.7,3.25),2.0,ph=1,below=1.6)
        s.lv=fgleaves(W,[((-1.0,-15.2,3.0),(0,0,0),1.2),((1.1,-9.6,2.9),(0,.4,2),1.2),((-1.05,-3.6,1.0),(0,0,1),.62),((1.15,-3.4,2.55),(0,.4,3),.55)])
        s.L=(.45,.75,.62)
    def up(s,t):
        W=s.W; u=t-3.3+.0
        c=path([(0,(.6,-19,4.6)),(.8,(-.5,-13,3.2)),(1.6,(.5,-7.5,1.9)),(2.3,(.55,-4.9,1.5)),(3.6,(.15,-4.6,1.65)),(5.6,(-.5,-4.2,1.8))],u); g=path([(0,(-.2,-8,3.4)),(.8,(.1,-3,1.5)),(1.6,(.02,0,.75)),(2.3,(.05,.2,1.25)),(3.6,(.08,.5,1.62)),(5.6,(.1,.5,1.62))],u); W.look(c,g,32,.06*math.sin(u*1.6)*(1-ss(1.4,2.4,u)),t)
        s.f.upd(t,(t-5.15)/1.15); fz=dist(W,(0,0,.6)); ff=dist(W,(0,1.7,2.6)); f=fz+(ff-fz)*ss(5.2,5.7,t)*(1-.75*ss(6.1,6.6,t))
        return PP(t,s.L,(2.0,1.55,.85),f,24 if t>4.7 else 9,15,16,(.60,.52,.30),{**JUNG,'ambU':(.22,.30,.27),'fog':(.035,5,7,.7),'lp0':(-1.7,-3.2,2.1,2.4),'lc0':(1.5,1.15,.7)},flare=.5,sp=(.9,1.0),bl=.16,expo=1.12)
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,-2,1.8),(4,6,4),70,(1,.9,.55),.012,.4,4); b.steam(s.W,(0,3.2,.1),t,12,1.2,2.6,.16,(.62,.68,.58),6,3.,2)
    def anchors(s,t): return dict(vas=(0,0,.8))
def flags3(W,sep=3.45,w=3.,z=5.2,below=6.,layer='main'): return [Flag(W,c,(-1.5+(i-1)*sep,abs(i-1)*0,z),w,layer,ph=i*1.7,below=below) for i,c in enumerate(('do','ec','ve'))]
class C(Shot): # tres banderas a contraluz
    ssz=40; sc=(0,0,3)
    def __init__(s,W):
        s.W=W; g=R(8); hf=lambda X,Y:noise2(X,Y,3,.12)*.7-.004*(X**2); W.ob(W.me('g',*ground(110,110,170,0,1,1,.25,lambda X,Y,Z:hf(X,Y)),W.mat('grass')),'bg')
        mountains(W,75,22,150,4,z=-3); mountains(W,48,9,120,9,z=-2.5,x=10,tex='moss')
        for i in range(16):
            x=g.choice([-1,1])*g.uniform(7,20); y=g.uniform(3,30); bigtree(W,(x,y,hf(x,y)),9,i,.35,canopy=6,tex='leaf_green')
        for i in range(8): x=g.uniform(-9,9); cacaotree(W,(x,g.uniform(7,14),hf(x,9)),i,3.2)
        m=W.me('gr',*join([xf(leaf(g.uniform(.3,.7),.03,g.uniform(.3,1.1),0,False,4,2),(g.normal()*.35,g.normal()*.35,0),(g.uniform(0,.5),0,g.random()*6.3)) for i in range(60)]),W.mat('palm','leaf'))
        for i in range(230): x,y=g.uniform(-8,8),g.uniform(-9,6); W.ob(m,'bg',(x,y,hf(x,y)),(0,0,g.random()*6),g.uniform(.7,1.5))
        s.F=flags3(W); fgleaves(W,[((-4.6,-7.4,1.55),(0,0,0),.7),((1.9,-11.,2.2),(0,0,2),1.2),((-2.3,-13.3,2.9),(0,.3,3),1.)]); s.L=(.12,.9,.30)
    def up(s,t):
        W=s.W; u=t-8.72; c=path([(-.3,(-5.4,-7.2,2.6)),(.8,(-3.3,-10.5,3.0)),(1.7,(.8,-14.2,3.2)),(3.1,(3.8,-17.2,3.6))],u); g=path([(-.3,(-3.0,0,4.4)),(.8,(-.9,0,4.4)),(1.7,(.1,0,4.3)),(3.1,(0,0,4.3))],u); W.look(c,g,30,0,t)
        for f in s.F: f.upd(t,1,1.25)
        return PP(t,s.L,(2.5,1.6,.75),dist(W,(0,0,4.2)),16,14,45,(.20,.125,.05),{**GOLD,'skyH':(.78,.46,.22),'fogs':(.42,.24,.09),'fog':(.012,9,9,.5),'ambU':(.30,.34,.42),'cloud':.7,'sunsz':.30},flare=.5,sp=(.55,.62),vh=20,bl=.13)
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,-5,4),(9,10,7),60,(1,.75,.35),.025,.45,14)
class D(Shot): # vista explotada
    ssz=16
    def __init__(s,W,back=False):
        s.W=W; s.e=W.empty((0,0,0)); g=R(2); L_,Rr=2.,.45
        def half(top): 
            o,i,rm=podhalf(L_,Rr,top); e=W.empty((0,0,0)); e.parent=s.e; r=W.empty(rot=(0,pi/2,0)); r.parent=e; r.matrix_local=Matrix.Rotation(pi/2,4,'Y')@Matrix.Rotation(pi/2 if 1 else 0,4,'Z')
            for m,c in((o,W.mat('pod_orange',.25)),(i,W.mat('husk_in','semi')),(rm,W.mat('husk_in','semi'))): W.ob(W.me('h',*m),'main',parent=r).data.materials.append(c)
            return e
        s.a=half(True); s.b=half(False); P=[];Q=[];
        for row in range(5):
            for k in range(8):
                a=row*2*pi/5+.3+(k%2)*.28; x=-.70+k*.2; rr=.205*math.sin(pi*(k+1.1)/9.2)**.4; c=(x,rr*math.cos(a),rr*math.sin(a)); ro=(a,.12*g.normal(),.35*g.normal())
                # semilla con eje largo radial
                b=bean(16,11,(.125,.088,.062),row*8+k); r0=np.array(Euler((0,-a+0,0)).to_matrix()); dv=np.array([0,math.cos(a),math.sin(a)]); M=np.stack([dv,np.array([1,0,0]),np.cross(dv,[1,0,0])],1)
                Q.append((b[0]@M.T+c,b[1],b[2])); pl=bean(18,13,(.152,.112,.10),k); w=1+.05*np.sin(pl[0][:,0]*40+k)*np.cos(pl[0][:,1]*37); P.append(((pl[0]*w[:,None])@M.T+c,pl[1],pl[2]))
        def grp(m,t,c): e=W.empty(); e.parent=s.e; W.ob(W.me('x',*m,W.mat(t,c)),'main',parent=e); return e
        s.p=grp(join(P),'pulp',.42); s.s=grp(join(Q),'bean_raw','gloss')
        q=np.linspace(0,1,40); C=[tube(np.stack([-.86+1.72*q,.012*np.sin(q*20),.012*np.cos(q*17)],1),.05*np.sin(pi*(q*.94+.03))**.5+.008*np.sin(q*60),12,1,5)]
        for row in range(5):
            for k in range(8): a=row*2*pi/5+.3+(k%2)*.28; x=-.70+k*.2; C.append(tube([(x,0,0),(x,.07*math.cos(a),.07*math.sin(a)),(x+.01,.12*math.cos(a),.12*math.sin(a))],[.018,.012,.016],6))
        s.c=grp(join(C),'placenta','semi'); W.ob(W.me('tallo',*tube([(-.98,0,0),(-1.1,0,.02),(-1.22,.02,.08)],[.045,.05,.06],12,1,1),W.mat('bark')),'main',parent=s.a)
        # taller abierto al cacaotal
        W.ob(W.me('mesa',*join([xf(box(7,.52,.12,.35),(0,-.4+i*.54,-2.05),(g.normal()*.006,0,0)) for i in range(5)]),W.mat('wood')),'bg')
        for x in(-1,1): W.ob(W.me('viga',*box(.28,.28,8,.4),W.mat('planks')),'bg',(x*2.9,3.4,0))
        W.ob(W.me('viga',*box(8,.3,.3,.4),W.mat('planks')),'bg',(0,3.4,2.75))
        for i in range(9): cacaotree(W,(-5+i*1.25+g.normal()*.3,6.5+(i%3)*2.6,-3.6),i,4.2,('orange','yellow','red'))
        for i in range(5): bigtree(W,(-8+i*4,17,-4),15,i,.6,canopy=6)
        wall(W,15,30,12,55,7,'leaf_green',z=-4)
        W.ob(W.me('g',*ground(60,60,60,.2,.3,1,.3),W.mat('ground')),'bg',(0,20,-3.7))
        for i in range(3): W.ob(podme(W,('red','yellow','green')[i]),'bg',(-1.15+i*1.12,1.05,-1.62),(pi/2+.1,0,.9+i*.6),.8)
        W.ob(W.me('b',*beanpile(260,.62,.34,.18,.12,5),W.mat('bean_dry','semi')),'bg',(1.05,.15,-1.98)); fgleaves(W,[((-1.25,-2.2,-1.35),(0,0,0),.75),((1.3,-2.3,1.55),(0,.4,2),.75)]); s.L=(-.45,.72,.55)
    def ex(s,t): return ss(12.05,13.9,t)
    def up(s,t):
        W=s.W; x=s.ex(t); y=ss(13.9,17.5,t)
        s.a.location=(0,.05*x,1.12*x); s.a.rotation_euler=(-.35*x,0,0); s.p.location=(0,0,.44*x); s.s.location=(0,0,-.20*x); s.c.location=(0,0,-.66*x); s.b.location=(0,0,-1.14*x); s.b.rotation_euler=(.55*x,0,0)
        w=t*1.1; s.p.scale=(.84+.16*min(1,x*3),)*3; s.s.scale=s.p.scale; s.c.scale=s.p.scale
        for o,k in((s.p,.5),(s.s,.8),(s.c,1.1)): o.rotation_euler=(x*.55*math.sin(w*k+k*5)+x*.15,0,0)
        s.e.rotation_euler=(0,-.10*(1-x),-.55+.42*x+.10*math.sin((t-12)*.7)); 
        c=path([(11.3,(-1.2,-2.5,.5)),(12.2,(-.7,-3.9,.45)),(13.9,(-.3,-5.3,.5)),(15.6,(.55,-5.0,.35)),(16.9,(.35,-4.5,.2)),(17.7,(.0,-1.2,-.15))],t); g=path([(11.3,(0,0,0)),(12.2,(0,0,.05)),(13.9,(0,0,.17)),(15.6,(0,0,.17)),(16.9,(0,0,.1)),(17.7,(0,0,-.2))],t); W.look(c,g,35,0,t)
        return PP(t,s.L,(2.1,1.45,.8),dist(W,(0,-.1,-.1)),26,17,16,(.22,.17,.10),{**GOLD,'skyH':(.8,.62,.36),'fog':(.035,6,0,.5),'fogc':(.10,.15,.12),'rimc':(.9,.6,.3),'lp0':(1.8,-3.2,2.2,2.6),'lc0':(1.25,1.08,.86),'ao':.16,'ambU':(.20,.24,.28)},flare=.35,sp=(.06,.93),bl=.13)
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,-.8,0),(3.5,4,4.4),60,(1,.8,.45),.009,.45,4.6)
    def anchors(s,t):
        m=lambda o,p: tuple(o.matrix_world@Vector(p)); return dict(sem=m(s.s,(.72,0,.05)),pul=m(s.p,(-.66,0,.1)))
class E(Shot): # semillas frescas
    ssz=9
    def __init__(s,W):
        s.W=W; g=R(6); W.ob(W.me('mesa',*join([xf(box(8,.52,.12,.35),(0,-2+i*.54,-.10),(g.normal()*.006,0,0)) for i in range(9)]),W.mat('wood')),'bg')
        for i in range(4): W.ob(W.me('bl',*bananaleaf(2.6,.9,.35),W.mat('banana','gloss')),'main',(-1.1+i*.7,-1.0+.2*i,.02+.012*i),(0,0,.5-i*.35))
        def pulpy(n,rx,ry,h,seed,sc): 
            r=R(seed); P=[];Q=[]
            for i in range(n):
                a=r.random()*6.3;q=r.random()**.5; z=h*max(0,1-q*q)**.8*(1 if r.random()<.85 else r.random()); l=(q*rx*math.cos(a),q*ry*math.sin(a),z+.05); ro=(r.normal()*.6,r.normal()*.6,r.random()*6.3); b=bean(16,11,(.17,.12,.10),i); w=1+.07*np.sin(b[0][:,0]*38+i)*np.cos(b[0][:,1]*41+i*2); P.append(xf((b[0]*w[:,None],b[1],b[2]),l,ro,sc))
                if i==0: Q.append(xf(bean(12,9,(.155,.105,.1),i),(l[0],l[1]-.012,l[2]+.022),ro,sc))
            return join(P),join(Q)
        p,q=pulpy(170,1.05,.75,.42,3,1.); W.ob(W.me('m',*p,W.mat('pulpf',.42)),'main'); s.fall=[]
        for i in range(13):
            b=bean(20,13,(.17,.12,.10),i+50); w=1+.07*np.sin(b[0][:,0]*38+i)*np.cos(b[0][:,1]*41+i*2); o=W.ob(cached(W,('fb',i),lambda:W.me('fb',b[0]*w[:,None],b[1],b[2],W.mat('pulpf',.42))),'main'); s.fall.append((o,g.normal()*.42,g.normal()*.25,i*.17,g.random(3)*6,g.normal(size=3)*1.2))
        for i,x in enumerate((-1,1)):
            o,n,rm=podhalf(2,.45,i); 
            for m,c in((o,'pod_orange'),(n,'husk_in'),(rm,'husk_in')): W.ob(W.me('h',*m,W.mat(c,'gloss' if c!='husk_in' else 'semi')),'main',(x*1.0,1.25+.2*i,.40),(pi/2 if i else -pi/2,0,.35*x+pi/2),.95)
        for i in range(9): cacaotree(W,(-5+i*1.25,5.5+(i%3)*2.6,-2.),i,4.2,('orange','yellow','red'))
        for i in range(5): bigtree(W,(-8+i*4,17,-3),15,i,.6)
        wall(W,15,30,12,55,7,'leaf_green',z=-3)
        fgleaves(W,[((-.95,-2.1,.35),(0,0,0),.6),((1.0,-2.0,1.75),(0,.4,2),.6)]); s.L=(-.5,.6,.62)
    def up(s,t):
        W=s.W; u=t-17.5
        for o,x,y,d,r,v in s.fall:
            q=(u+.6-d)*.55; z=2.6-q*q*2.4-q*.5; fl=.46-.35*(x*x+y*y); o.location=(x,y,max(z,fl)); k=min(q,.8); o.rotation_euler=tuple(r+v*k*2)
        c=path([(-.3,(.1,-1.6,.75)),(.8,(-.5,-2.9,1.25)),(3.3,(.65,-3.3,1.45))],u); W.look(c,path([(-.3,(0,0,.4)),(.8,(0,0,.62)),(3.3,(0,.1,.72))],u),35,0,t)
        return PP(t,s.L,(2.1,1.5,.9),dist(W,(0,-.35,.45)),26,16,14,(.2,.16,.09),{**GOLD,'fog':(.04,5,0,.5),'fogc':(.10,.15,.12),'ao':.14,'lp0':(1.2,-2.4,2.4,2.2),'lc0':(.8,.72,.62),'ambU':(.2,.25,.3)},flare=.3,sp=(.05,.95),bl=.13)
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,-.6,.9),(3,3,2.4),50,(1,.85,.5),.008,.4,3)
def img(W,name): return bpy.data.images[name+'.png']
class F(Shot): # fermentar, secar, tostar
    ssz=30; sc=(6,1,1)
    def __init__(s,W):
        s.W=W; g=R(5); W.ob(W.me('p',*join([xf(box(9,.42,.1,.3),(0,-5+i*.43,-.05),(g.normal()*.006,0,0)) for i in range(20)]),W.mat('planks')),'bg',(-1.5,0,0)); W.ob(W.me('g',*ground(60,60,60,0,1,1,.3),W.mat('ground')),'bg',(6,5,-.06)); W.ob(W.me('pat',*box(14,7.5,.08,.25),W.mat('cement')),'bg',(9.6,0,-.05))
        # cuarto de madera
        W.ob(W.me('w',*join([xf(box(.36,.07,5,.3),(-6+i*.39,2.7+g.normal()*.01,2.4)) for i in range(24)]),W.mat('planks')),'bg'); W.ob(W.me('w2',*join([xf(box(.2,.2,5.2,.3),(x,2.4,2.5)) for x in(-3,-.0,3.1)]+[xf(box(9.5,.2,.2,.3),(-1.5,2.45,z)) for z in(1.7,4.4)]+[xf(box(.16,8,.2,.3),(x,0,4.7)) for x in(-4,-2.6,-1.2,.2,1.6,3.0)]),W.mat('wood')),'bg')
        for i,(x,y,z) in enumerate([(-2.1,1.5,0),(-2.1,1.5,1.12),(2.1,1.6,0)]): crate(W,(x,y,z),1.6,1.2,1.,'bg'); W.ob(cached(W,('bf',),lambda:W.me('bf',*beanpile(240,.7,.5,.18,.12,5),W.mat('bean_ferm','semi'))),'bg',(x,y,z+.86))
        crate(W,(0,0,0),1.9,1.35,1.05); W.blend=bpy.data.images.new('blend',256,256,float_buffer=True); m=W.mat('bean_raw','gloss').copy(); [n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'][0].image=W.blend; s.bl=m
        a=[]; 
        for n in('bean_raw','bean_ferm'): i=cv2.resize(cv2.imread(S+f'gen/{n}.png'),(256,256))[...,::-1].astype(np.float32)/255; a.append(np.where(i<=.04045,i/12.92,((i+.055)/1.055)**2.4))
        a[0]=a[0]*.55+np.array([.75,.62,.52])*.45; s.ab=a; W.ob(W.me('fb',*beanpile(620,.86,.60,.28,.135,9,False),m),'main',(0,0,.90))
        for i in range(4): W.ob(cached(W,('bl',),lambda:W.me('bl',*bananaleaf(),W.mat('banana','leaf'))),'main',(-1.1+i*.12,.75-.1*i,1.18+.03*i),(-.05,.1,-1.2-i*.3),.62)
        for x in(-1,1): W.ob(cached(W,('bl',),None),'main',(x*.75,.55,1.2),(.1,0,pi+x*.4),.6)
        # secado al sol
        for i in range(2): tray(W,(6+i*2.7-.2,.2+1.9*i,.62),2.4,1.7,legs=.6); 
        s.dry=[W.ob(W.me('d',*beanbed(1100,2.2,1.5,.075,i),W.mat('bean_dry','semi')),'main',(5.8+i*2.7,.2+1.9*i,.70)) for i in range(2)]; s.rk=rake(W,(6,0,.86),(0,0,.4))
        mountains(W,55,16,120,4,z=-2,x=6); mountains(W,34,6,90,9,z=-1.6,x=6,tex='moss')
        for i in range(10): cacaotree(W,(2.5+i*1.5,7+(i%3)*2.2,0),i,3.6)
        for i in range(4): bigtree(W,(1+i*5,18,0),12,i,.5,tex='leaf_green')
        # tostadora
        X=12.2; s.dr=W.empty((X,0,1.35)); cyl=[(.0,-.75),(.62,-.75),(.62,.75),(.0,.75)]; V,Fc,U=lathe([(.62,-.72),(.62,0),(.62,.72)],60,ru=10,rv=4); W.ob(W.me('t',V,Fc,U,W.mat('perf','wet')),'main',rot=(0,pi/2,0),parent=s.dr)
        ring=lambda x,r,w:xf(lathe([(r-.05,-w),(r+.02,-w),(r+.02,w),(r-.05,w)],60),(x,0,0),(0,pi/2,0)); W.ob(W.me('t2',*join([ring(x,.64,.035) for x in(-.74,0,.74)]+[xf(lathe([(.001,0),(.62,0)],60),(x,0,0),(0,pi/2,0)) for x in(.76,)]+[xf(box(1.44,.03,.10),(0,.62*math.cos(a),.62*math.sin(a)),(a,0,0)) for a in np.arange(6)*pi/3]+[tube([(-1.35,0,0),(0,0,0),(1.2,0,0)],.04,12)]+[tube([(-1.3,0,0),(-1.3,.0,-.32),(-1.3,0,-.33),(-1.55,0,-.33)],.03,10)]),W.mat('iron','wet')),'main',parent=s.dr)
        W.ob(W.me('tb',*beanbed(620,1.3,.9,.12,8,1.6),W.mat('bean_roast','gloss')),'main',(X,0,.84)); s.tm=[(W.ob(cached(W,('tb1',),lambda:W.me('b1',*bean(14,9,(.075,.05,.035)),W.mat('bean_roast','gloss'))),'main'),g.random(4)) for i in range(26)]; s.X=X
        W.ob(W.me('fr',*join([xf(box(.10,.10,1.5),(X+x*1.02,y*.5,.72),(y*-.22,0,0)) for x in(-1,1) for y in(-1,1)]+[xf(box(.12,1.0,.1),(X+x*1.02,0,1.32)) for x in(-1,1)]+[xf(box(2.2,1.,.08),(X,0,.22))]),W.mat('iron','wet')),'main')
        W.ob(W.me('br',*join([xf(box(.34,.2,.15,.8,.03),(X-1.0+.36*(i%6)+(.18 if (i//6)%2 else 0),-.62 if i<18 else .62,.07+.16*((i//6)%3))) for i in range(36)]),W.mat('teja')),'main'); W.ob(W.me('em',*beanpile(150,.85,.42,.12,.2,3),W.mat('ember','emit')),'main',(X,0,.27)); W.ob(W.me('ln',*join([xf(tube([(-.6,0,0),(0,.01,.0),(.6,0,0)],.07,10,1,2),(X+g.normal()*.2,-.25+.17*i,.36),(0,0,g.normal()*.3)) for i in range(4)]),W.mat('bark')),'main')
        W.ob(W.me('ch',*lathe([(.16,0),(.16,2),(.15,4)],20),W.mat('iron','wet')),'main',(X+.55,1.0,1.3)); W.ob(W.me('tol',*join([lathe([(.30,1.1),(.36,1.1),(.12,.62),(.10,.62)],30)]),W.mat('copper','wet')),'main',(X-.45,.15,1.3))
        W.ob(W.me('w3',*join([xf(box(.36,.07,5,.3),(X-4+i*.39,2.7,2.4)) for i in range(22)]),W.mat('planks')),'bg',(1.6,0,0)); sack(W,(X+1.7,1.3,0),1.1,2); sack(W,(X-1.7,1.5,0),1.,3)
        W.ob(W.me('ban',*lathe([(.02,.02),(.5,.02),(.56,.12),(.60,.12),(.54,-.01),(.02,-.02)],50),W.mat('copper','wet')),'main',(X-.1,-1.35,.42)); W.ob(W.me('bb',*beanpile(260,.5,.5,.12,.11,8,False),W.mat('bean_roast','gloss')),'main',(X-.1,-1.35,.46)); W.ob(W.me('bt',*lathe([(.30,0),(.32,.2),(.30,.42)],24),W.mat('wood')),'main',(X-.1,-1.35,0))
        fgleaves(W,[((3.2,-2.4,1.5),(0,0,1),1.),((9.4,-2.5,1.2),(0,0,3),1.),((4.6,-2.6,.6),(0,0,2),.9)]); W.ob(cached(W,('fgb',),lambda:W.me('fgb',*join([xf(box(2.4,.08,.2,.5),(0,0,.24*i),(0,.02*i,0)) for i in range(2)]),W.mat('wood'))),'fg',(-1.4,-2.35,.35)); s.L=(.35,.65,.75)
    def up(s,t):
        W=s.W; k=ss(20.9,22.4,t); a=s.ab[0]*(1-k)+s.ab[1]*k; px=np.ones((256,256,4),np.float32); px[...,:3]=a; W.blend.pixels.foreach_set(px[::-1].ravel()); W.blend.update()
        s.rk.location=(5.9+.25*math.sin(t*3),-.05+.3*math.cos(t*3),.86); s.dr.rotation_euler=(t*2.4,0,0)
        for o,r in s.tm: q=(t*1.1+r[0])%1; o.location=(s.X+(r[1]-.5)*1.3,.52-.95*q,1.05+1.5*q*(1-q)+.25*(r[2]-.5)-.05); o.rotation_euler=(t*5+r[3]*6,r[2]*6,t*3)
        c=path([(20.1,(-1.2,-3.0,2.4)),(21.2,(-.35,-3.7,2.25)),(22.3,(.7,-3.7,2.2)),(22.85,(5.3,-4.0,2.4)),(23.3,(6.6,-4.0,2.4)),(23.75,(11.6,-4.4,1.9)),(24.9,(12.7,-3.6,1.7))],t); g=path([(20.1,(-.1,0,1.05)),(21.2,(0,0,1.15)),(22.3,(.3,0,1.2)),(22.85,(5.7,.3,.9)),(23.3,(6.6,.4,.9)),(23.75,(12.0,-.2,1.15)),(24.9,(12.2,-.2,1.1))],t); W.look(c,g,33,0,t)
        q=ss(22.3,22.85,t); r=ss(23.35,23.8,t); inn=1-q+r
        return PP(t,s.L,(2.1,1.5,.85),dist(W,g),18,16,18,(.26,.2,.11),{**GOLD,'ambU':lerp((.30,.34,.42),(.17,.17,.19),min(inn,1)),'fog':(.012,6,0,.5),'lp0':(-1.,-2.2,3.,2.4) if t<22.6 else (s.X,-.55,.55,1.0),'lc0':(1.3,.98,.62) if t<22.6 else (3.6*r,1.5*r,.45*r),'lp1':(s.X-1.2,-2.5,3.2,2.2),'lc1':(1.3*r,.95*r,.6*r),'ao':.25},flare=.3+.4*q*(1-r),sp=(.8,.97),bl=.17)
    def bits(s,b,g,t):
        if t<22.8: b.steam(s.W,(0,.1,1.15),t,18,1.3,.9,.20,(.95,.86,.72),2.6,.6,1)
        if t>23.2: b.steam(s.W,(s.X,-.1,1.9),t,14,1.4,.8,.15,(.8,.62,.45),2.,.5,3)
        b.dust(s.W,g,t,(s.W.cam.location.x,-.8,1.3),(3.5,3.5,3),50,(1,.78,.42),.009,.45,3.8)
    def anchors(s,t): return dict(fer=(.55,-.70,.65),sec=(6.9,-.6,.7),tos=(s.X+.35,-.62,1.45))
def grove(W,seed=0,pods=('orange','red','yellow'),shade=9,mist=0,clear=1.6,n=22,tex='ground'):
    g=R(seed); hf=lambda X,Y:noise2(X,Y,seed+2,.3)*.22; wall(W,24,46,13,70,seed,'leaf_green'); wall(W,14,10,7,14,seed+1,x=-10); wall(W,14,10,7,14,seed+2,x=10); W.ob(W.me('g',*ground(80,80,130,0,1,1,.3,lambda X,Y,Z:hf(X,Y)),W.mat(tex)),'bg',(0,8,0))
    litter(W,1100,14,18,.02,seed,.24,c=(0,1),hf=lambda x,y:hf(x,y-8)); k=0
    for r in range(8):
        for sd in(-1,1):
            x=sd*(clear+1.3+g.uniform(0,.5)+(r%2)*.5); y=-3+r*2.5+g.normal()*.3; cacaotree(W,(x,y,hf(x,y-8)),seed*7+k,g.uniform(3.,3.8),pods,npods=8); k+=1
    for r in range(5):
        for sd in(-1,1): x=sd*(4.8+g.random()*3); y=r*4; cacaotree(W,(x,y,0),seed*5+k,3.6,pods,npods=5); k+=1
    for i in range(shade): a=[(-4.2,4),(4.6,8),(-6,12),(6.5,1),(1.5,19),(-3,22),(7,17),(-9,3),(9,10)][i%9]; bigtree(W,(*a,0),15,i,.55,canopy=6,tex='leaf_green')
    for i in range(16): x=g.choice([-1,1])*g.uniform(1.7,4.5); y=g.uniform(-3,10); fern(W,(x,y,0),g.uniform(.5,.95),i)
    for i in range(3): bananaplant(W,(g.choice([-1,1])*g.uniform(3.2,5),2+i*4,0),1.4,i)
    return hf
class G(Shot): # cacaotal dominicano: g (24.5-26.9) + orgánico (31.75-35.5)
    ssz=34; sc=(0,6,2)
    def __init__(s,W):
        s.W=W; grove(W,1); s.f=Flag(W,'do',(-.95,5.2,4.0),2.5,ph=.5,below=2.6)
        e=W.empty((.1,1.9,0),layer='main'); W.ob(W.me('tar',*join([xf(box(2.7,.3,.09,.4),(0,-.6+.31*i,.36)) for i in range(5)]+[xf(box(.12,1.5,.28,.4),(x,0,.17)) for x in(-1.1,0,1.1)]),W.mat('wood')),'main',parent=e)
        for i,(x,y) in enumerate([(-.88,1.8),(.0,1.7),(.92,1.85)]): sack(W,(x+.1,y,.40),.95,i+1,rot=i)
        s.fp=W.ob(podme(W,'orange'),'fg',(.62,-6.2,2.2),(pi+.1,.1,0),.24); fgleaves(W,[((-.85,-6.4,2.75),(0,0,0),.6),((.75,-3.4,2.7),(0,.3,2),.7),((-.95,-3.1,.9),(0,.3,4),.6)]); s.L=(.5,.6,.72)
    def up(s,t):
        W=s.W; s.f.upd(t,1)
        if t<29: u=t-24.5; c=path([(-.3,(-.7,-9.2,1.5)),(2.8,(.5,-4.6,2.0))],u); g=path([(-.3,(.1,3,2.35)),(2.8,(.2,3,2.35))],u); f=(0,5.2,3)
        else: u=t-31.75; c=path([(-.3,(1.3,-1.6,1.5)),(1.6,(.5,-2.9,1.75)),(4.,(-.6,-4.1,2.1))],u); g=path([(-.3,(.4,1.9,1.1)),(1.6,(.15,2.2,1.75)),(4.,(.1,3,2.2))],u); f=lerp((0,1.9,1),(0,5.2,3),ss(34.3,34.9,t)*.7)
        W.look(c,g,33,0,t); return PP(t,s.L,(2.4,1.8,1.0),dist(W,f),15,15,20,(.62,.5,.26),{**GOLD,'skyH':(.8,.75,.5),'ambU':(.24,.31,.27),'fogc':(.13,.19,.14),'fogs':(.6,.5,.24),'fog':(.026,6,7,.6)},flare=.6,sp=(.85,.99),bl=.16,vh=9)
    def bits(s,b,g,t): b.dust(s.W,g,t,(0,0,2),(5,9,4),80,(1,.85,.45),.014,.45,7)
    def anchors(s,t): return dict(org=(.62,1.75,1.2))
class HH(Shot): # Sánchez / Hispaniola
    ssz=26; sc=(0,2,1)
    def __init__(s,W):
        s.W=W; grove(W,3,clear=2.4); W.ob(W.me('pa',*box(9,7,.12,.3),W.mat('cement')),'bg',(0,.6,0)); s.f=Flag(W,'do',(-1.1,6.2,3.05),2.2,ph=2,below=2.6)
        tray(W,(-1.12,-.1,.32),1.75,2.2,legs=.28); tray(W,(1.12,-1.0,.32),1.75,1.7,legs=.28)
        s.pl=W.ob(W.me('pl',*beanpile(900,.62,.62,.62,.115,1,False),W.mat('bean_raw','semi')),'main',(-1.12,-.1,.40)); s.pl2=W.ob(W.me('pl2',*beanbed(1000,1.6,2.05,.10,2,.7),W.mat('bean_dry','semi')),'main',(-1.12,-.1,.38)); s.rk=rake(W,(-1.1,-.3,.5),(0,0,.3))
        crate(W,(1.12,1.25,.06),1.75,1.25,1.0); s.pr=W.ob(W.me('pr',*beanpile(800,.75,.5,.45,.115,3,False),W.mat('bean_raw','semi')),'main',(1.12,1.25,.95)); s.pd=W.ob(W.me('pd',*beanbed(800,1.6,1.55,.10,4,.7),W.mat('bean_ferm','semi')),'main',(1.12,-1.0,.38))
        s.lv=[W.ob(W.me('hl',*bananaleaf(1.9,.62,.28),W.mat('banana' if i%3 else 'banana_dry','leaf')),'main') for i in range(6)]; s.lvp=[((.35+i*.31,2.15,1.24+.02*(i%2)),(0,0,pi+(-.12+.05*i))) for i in range(6)]
        s.p0=W.ob(W.me('p0',*beanpile(900,.62,.62,.62,.115,1,False),W.mat('bean_raw','semi')),'main',(1.12,-1.0,.40))
        s.fly=[(W.ob(cached(W,('b1',),lambda:W.me('b1',*bean(14,9,(.115,.07,.045)),W.mat('bean_raw','semi'))),'main'),R(i).random(6)) for i in range(40)]
        fgleaves(W,[((-1.7,-4.0,.75),(0,0,0),.7),((-.35,-4.5,3.0),(0,.3,2),.5)]); s.L=(-.45,.55,.8)
    def up(s,t):
        W=s.W; s.f.upd(t,1); k=ss(27.3,28.5,t); s.pl.scale=(1+.35*k,1+.6*k,max(1-1.05*k,.02)); s.pl2.scale=(max(.02,k),max(.02,k),1); s.pl2.location.z=.32+.06*k; s.rk.location=(-1.1+.35*math.sin(t*4),-.3+.5*math.sin(t*2.7),.52); s.rk.hide_render=t<27.2
        q=ss(29.0,29.35,t); c=ss(29.6,30.1,t); s.pr.scale=(1,1,max(.05,q*(1-.8*c))); s.pr.hide_render=q<=0; z0=1-ss(28.75,29.3,t); s.p0.scale=(.4+.6*z0,.4+.6*z0,max(z0,.02)); s.p0.hide_render=z0<=.03; o=ss(31.0,31.5,t)
        for i,(l,(p,r)) in enumerate(zip(s.lv,s.lvp)): e=ease((t-29.65-i*.09)/.45); l.location=(p[0],p[1]+(1-e)*1.0,p[2]+(1-e)*(1.8)); l.rotation_euler=(r[0]-(1-e)*.9,r[1],r[2]); l.hide_render=e<=0
        d=ss(30.75,31.35,t); s.pd.scale=(max(d,.02),max(d,.02),1); s.pd.location.z=.30+.08*d
        for o_,r in s.fly:
            a=(t-28.75-r[0]*.8)/.55; o_.hide_render=not(0<a<1); o_.location=(1.12+(r[1]-.5)*1.0,1.2+(r[2]-.5)*.6-(1-a)*2.2,.6+.45*a+3.2*a*(1-a)); o_.rotation_euler=(t*6+r[3]*6,r[4]*6,t*4)
        cm=path([(26.6,(-.3,-6.6,2.6)),(27.6,(-1.0,-4.9,2.15)),(28.6,(-.6,-4.9,2.2)),(29.5,(.85,-4.3,2.35)),(30.6,(.95,-4.5,2.45)),(32.0,(.1,-6.3,2.8))],t); g=path([(26.6,(-.05,0,1.1)),(27.6,(-.85,0,.9)),(28.6,(-.55,0,.95)),(29.5,(.85,.7,1.05)),(30.6,(.85,.4,1.05)),(32.0,(0,.4,1.1))],t); W.look(cm,g,33,0,t); f=ss(28.7,29.2,t)
        return PP(t,s.L,(2.5,1.85,1.1),dist(W,lerp((-1.1,-.3,.5),(1.1,.6,.9),f)),17,15,18,(.40,.32,.17),{**GOLD,'skyH':(.8,.75,.5),'ambU':(.27,.33,.30),'fogc':(.13,.19,.14),'fogs':(.6,.5,.24),'fog':(.024,6,7,.6),'ao':.22},flare=.5,sp=(.1,.99),bl=.14,vh=9)
    def bits(s,b,g,t):
        a=ss(29.9,30.4,t)
        if a>0: b.steam(s.W,(1.12,1.2,1.4),t,20,1.3,.9,.24*a,(.96,.95,.9),2.4,.7,2)
        b.dust(s.W,g,t,(0,-1,1.6),(4,5,3),50,(1,.85,.45),.011,.4,5)
    def anchors(s,t): return dict(san=(-1.15,-.5,.5),his=(1.15,.6,.95))
class J(Shot): # Ecuador
    ssz=34; sc=(0,5,2)
    def __init__(s,W):
        s.W=W; g=R(12); grove(W,5,('yellow','yellow','green'),clear=2.); cacaotree(W,(-1.75,1.6,0),77,4.6,('yellow',),'main',9,.62,big=1.6); s.f=Flag(W,'ec',(-1.08,1.0,3.35),2.0,ph=1.2,below=2.6)
        s.hero=W.empty((.62,-1.9,1.75)); W.ob(W.me('hp',*pod(2,.44,150,100),W.mat('pod_yellow',.25)),'main',(0,0,0),(pi,.06,0),.42,parent=s.hero); W.ob(W.me('hs',*tube([(0,0,.40),(.02,.02,.52),(.05,.15,.72),(.35,.5,1.0),(1.2,1.0,1.3)],[.02,.024,.03,.045,.07],12,1,4),W.mat('bark')),'main',parent=s.hero)
        for l,r,c in(((.42,.3,.92),4,.5),((.75,.2,.7),5,.45)): W.ob(cl(W,'leaf_cacao',22,.5,.6,.21,90),'main',l,(0,0,r),c,parent=s.hero)
        # flores de cacao sobre la rama (5 pétalos)
        fl=W.me('fl',*join([xf(leaf(.05,.032,.9,0,False,5,4,.1),(0,0,0),(.5,0,i*2*pi/5)) for i in range(5)]),W.mat('petal','leaf'))
        for i in range(12): W.ob(fl,'main',(.04+.045*i+g.normal()*.03,.02+.04*i,.60+.035*i+g.normal()*.03),(g.normal(),g.normal(),g.random()*6),1.1,parent=s.hero)
        pm=W.me('pt',*leaf(.085,.06,1.0,0,False,7,5,.25),W.mat('petal','leaf')); s.pt=[(W.ob(pm,'main'),g.random(8)) for i in range(46)]; s.pf=[(W.ob(pm,'fg'),g.random(8)) for i in range(5)]
        s.fl=fgleaves(W,[((-.7,-6.2,2.7),(0,0,0),.6),((.75,-6.8,1.0),(0,.3,2),.6)]); s.L=(.35,.7,.6)
    def up(s,t):
        W=s.W; s.f.upd(t,1); u=t-35.5; a=-1.0+.0*u; k=ss(1.4,2.5,u); an=-1.95+.36*(u-1.8); r=1.95; h=s.hero.location
        c1=path([(-.3,(.9,-8.4,1.9)),(1.8,(-.1,-6.2,2.2))],u); c2=(h.x+r*math.cos(an),h.y+r*math.sin(an),h.z+.18-.05*(u-2)); g1=(0,1,2.45); g2=(h.x-.20,h.y,h.z+.16); W.look(lerp(c1,c2,k),lerp(g1,g2,k),33,0,t); s.hero.rotation_euler=(0,.05*math.sin(t*1.3),.15*math.sin(t*.8))
        for o,q in s.pt+s.pf:
            fg=(o,q) in s.pf; B=(1.1,1.0,1.5) if not fg else (.5,.4,.8); C_=(h.x,h.y-.1,h.z+.1) if not fg else tuple(W.cam.matrix_world@Vector((0,0,-.8)))
            o.location=[C_[i]+(((q[i]+(.10*t*(q[3]-.3) if i<2 else -.085*t*(.6+q[4])))%1)-.5)*2*B[i]+.06*math.sin(t*1.7+q[5]*9+i) for i in range(3)]; o.rotation_euler=(t*1.3*(q[5]-.3)+q[6]*6,t*.9+q[7]*6,q[3]*6); o.scale=(.9+.5*q[7],)*3; o.hide_render=u<.9
        f=lerp((0,1,3),(h.x,h.y-.15,h.z),ss(1.5,2.2,u)); 
        return PP(t,s.L,(2.3,1.8,1.05),dist(W,f),16+12*k,15,18,(.4,.35,.2),{**GOLD,'skyT':(.2,.3,.3),'skyH':(.8,.8,.58),'cloud':.2,'ambU':(.26,.34,.31),'fogc':(.20,.29,.24),'fogs':(.5,.46,.26),'fog':(.05,5.5,8,.8),'ao':.2,'lp0':(h.x-1.0,h.y-1.8,h.z+.8,2.0),'lc0':(1.7,1.55,1.2)},flare=.6,sp=(.8,.98),bl=.17,vh=9)
    def bits(s,b,g,t): b.dust(s.W,g,t,(.3,-2,1.9),(4,5,3.4),70,(1,.92,.6),.009,.42,2.5); b.steam(s.W,(0,3.5,.2),t,12,1.6,3.4,.15,(.75,.8,.68),7,4,4)
    def anchors(s,t): h=s.hero.location; return dict(nac=(h.x+.15,h.y-.1,h.z-.12),flo=(h.x+.12,h.y+.1,h.z+.70))
class K(Shot): # Chuao
    ssz=78; sc=(0,28,2)
    def __init__(s,W):
        s.W=W; g=R(15); hf=lambda X,Y:np.clip((Y+1.5)*.16,-1.2,1.1)+noise2(X,Y,4,.3)*.05+np.clip(np.abs(X)-22,0,99)*.25*np.clip(Y/8,0,1)
        x=np.linspace(-60,60,120); y=np.linspace(-10,75,140); X,Y=np.meshgrid(x,y); Z=hf(X,Y); m=Y<7.5
        def gr(y0,y1,t,uv): 
            y=np.linspace(y0,y1,70); X,Y=np.meshgrid(x,y); W.ob(W.me('t',np.stack([X,Y,hf(X,Y)],-1).reshape(-1,3),grid(120,70),np.stack([X*uv,Y*uv],-1).reshape(-1,2),W.mat(t)),'bg')
        gr(-10,7.5,'sand',.12); gr(7.5,85,'ground',.18)
        mountains(W,92,34,190,4,z=0,uv=.035); mountains(W,66,15,150,8,z=0,uv=.05,tex='mount',gap=9); 
        for sx in(-1,1): mountains(W,8,17,52,3+sx,z=-1.5,x=sx*46,depth=70,uv=.05)
        # agua
        s.nx,s.ny=190,230; u=np.linspace(-1,1,s.nx); v=np.linspace(0,1,s.ny); s.UX,s.VY=np.meshgrid(u,v); V=np.zeros((s.nx*s.ny,3)); s.w=W.me('mar',V,grid(s.nx,s.ny),np.zeros((s.nx*s.ny,2)),W.mat('water',.36)); W.ob(s.w,'bg')
        for i in range(2): q=np.linspace(-45,45,90); V=np.stack([np.stack([q,-2.2-i*2.2+.7*np.sin(q*.33+i)+.3*np.sin(q*1.1),0*q+.17],1),np.stack([q,-.4-i*2.0+.7*np.sin(q*.3+i)+.3*np.sin(q*1.3),0*q+.19],1)],0); W.ob(W.me('foam',V.reshape(-1,3),grid(90,2),np.stack([np.tile(q*.18,2),np.repeat([0,1],90)],1),W.mat('foam','leaf')),'bg')
        # casas: muros, zócalo, puerta, marcos, ventanas, tejas
        def house(x,y,w,d,h,c,rot=0):
            z=float(hf(np.array(x*1.),np.array(y*1.)))-.05; e=W.empty((x,y,z),(0,0,rot),layer='bg'); add=lambda P,t,cd='matte':W.ob(W.me('c',*join(P),W.mat(t,cd)),'bg',parent=e)
            add([xf(box(w,d,h,.3,.03),(0,0,h/2))],c); add([xf(box(w+.06,d+.06,.35,.3),(0,0,.17))],'cement'); rh=.95; a=math.atan2(rh,d/2+.35); L=math.hypot(rh,d/2+.35)
            for sg in(-1,1): P=ground(1,1,24,0,1,1); V=P[0].copy(); V[:,2]=.035*np.abs(np.sin(V[:,0]*pi*w*2.2)); V[:,0]*=w+.5; V[:,1]*=L; add([xf((V,P[1],np.stack([V[:,0]*.22,V[:,1]*.5],1)),(0,sg*(d/4+.17),h+rh/2),(-sg*a,0,0))],'teja')
            add([(np.array([[sx*w/2,-d/2,h],[sx*w/2,d/2,h],[sx*w/2,0,h+rh*.92],[sx*w/2,0,h+rh*.92]]),np.array([[0,1,2,3]]),np.zeros((4,2))) for sx in(-1,1)],c)
            fr=[];pn=[]
            for sx in(-1,1): # fachada a la calle (cara ±x) y al mar (-y)
                fr+=[xf(box(.10,1.15,2.15),(sx*w/2,-d*.22,1.07)),xf(box(.10,1.2,1.1),(sx*w/2,d*.22,1.45))]; pn+=[xf(box(.14,.92,1.95),(sx*w/2,-d*.22,1.0)),xf(box(.14,.95,.85),(sx*w/2,d*.22,1.45))]
            fr+=[xf(box(1.15,.10,2.1),(-w*.2,-d/2,1.05)),xf(box(1.1,.1,1.1),(w*.25,-d/2,1.45))]; pn+=[xf(box(.92,.14,1.9),(-w*.2,-d/2,1.)),xf(box(.85,.14,.85),(w*.25,-d/2,1.45))]
            add(fr,'white'); add(pn,'planks'); add([xf(box(.04,.18,.9),(w*.25+q,-d/2,1.45)) for q in(-.25,0,.25)],'white')
        cs=['pl_blue','pl_yellow','pl_pink','pl_green','pl_white','pl_sky']
        for i in range(5):
            for sd in(-1,1): house(sd*(5.0+g.random()*.5),9.8+i*5.0,3.8,4.1,2.7+g.random()*.4,cs[(i*2+(sd>0)*3)%6])
        for i in range(7): x=g.choice([-1,1])*g.uniform(12,20); house(x,g.uniform(12,44),4,4.2,2.8,cs[i%6],g.normal()*.2)
        W.ob(W.me('calle',*xf(box(5.2,26,.1,.25),(0,20.5,1.13)),W.mat('paving')),'bg'); W.ob(W.me('plaza',*xf(box(17,18,.12,.2),(0,42,1.14)),W.mat('cement')),'bg')
        # iglesia sencilla
        e=W.empty((0,52.5,1.15),layer='bg'); add=lambda P,t,cd='matte':W.ob(W.me('ig',*join(P),W.mat(t,cd)),'bg',parent=e)
        def gable(w,h,rh,d,y): V=np.array([[-w/2,y,h],[w/2,y,h],[0,y,h+rh],[0,y,h+rh],[-w/2,y+d,h],[w/2,y+d,h],[0,y+d,h+rh],[0,y+d,h+rh]]); return V,np.array([[0,1,2,3],[0,2,6,4],[1,5,6,2]]),V[:,[0,2]]*.2
        add([xf(box(8,11,5.6,.12),(0,5.5,2.8)),gable(8,5.6,2.6,.4,-.02)],'pl_white')
        for sg in(-1,1): P=ground(1,1,30,0,1,1); V=P[0].copy(); V[:,0]*=4.9; V[:,1]*=11.6; V[:,2]=.05*np.abs(np.sin(V[:,1]*5)); add([xf((V,P[1],V[:,[1,0]]*.2),(sg*2.15,5.6,6.85),(0,sg*.575,0))],'teja')
        add([xf(box(8.2,.5,.45,.2),(0,-.12,.22)),xf(box(.45,.4,5.8,.2),(-3.85,-.12,2.9)),xf(box(.45,.4,5.8,.2),(3.85,-.12,2.9)),xf(box(8.3,.45,.28,.2),(0,-.12,5.6))],'pl_sky')
        arch=lambda w,h,y,dp:(lambda a:(np.concatenate([np.array([[-w/2,y,0],[w/2,y,0]]),np.stack([w/2*np.cos(a),0*a+y,h+w/2*np.sin(a)],1)]),np.array([[0,1,2+i,3+i] for i in range(len(a)-1)]),np.zeros((2+len(a),2))))(np.linspace(0,pi,22))
        add([arch(2.5,2.6,-.10,0)],'pl_sky'); add([arch(2.0,2.5,-.16,0)],'planks')
        for x in(-2.6,2.6): add([xf(arch(1.0,1.2,-.10,0),(x,0,2.6))],'pl_sky'); add([xf(arch(.75,1.15,-.15,0),(x,0,2.68))],'dark')
        add([xf(box(2.3,1.3,2.0,.2),(0,.6,8.6)),xf(box(2.6,1.5,.2,.2),(0,.6,9.65))],'pl_white'); add([xf(arch(1.0,.8,-.10,0),(0,0,8.0))],'dark'); add([xf(lathe([(.02,.62),(.12,.6),(.2,.3),(.36,.0),(.30,.0)],24),(0,-.14,8.15))],'brass','wet'); add([xf(box(.12,.12,1.2),(0,.6,10.35)),xf(box(.7,.12,.12),(0,.6,10.5))],'white')
        add([xf(box(4-.4*i,1.4-.4*i,.16,.2),(0,-.6,.08+.16*i)) for i in range(3)],'cement')
        # cacao secándose en el patio
        bd=W.me('bd',*beanbed(1500,4.4,3.2,.12,1,.8),W.mat('bean_dry','semi')); bd2=W.me('bd2',*beanbed(1300,4.4,3.2,.12,2,.8),W.mat('bean_ferm','semi'))
        for i,(x,y) in enumerate([(-3.4,36.5),(3.0,36.8),(-2.9,41.2),(2.8,41.6),(-2.9,45.7),(3.2,46.0)]): W.ob(W.me('bb',*xf(box(4.5,3.3,.05,.45),(x,y,1.215)),W.mat('beanbed','semi')),'bg'); W.ob(bd if i%2 else bd2,'bg',(x,y,1.25),(0,0,.0))
        rake(W,(1.6,38.8,1.45),(0,0,.5),'bg'); s.f=Flag(W,'ve',(-5.0,46.5,9.7),3.5,'main',ph=.4,below=5)
        # peñeros de madera
        def boat(x,y,r,sc,z=.1):
            q=np.linspace(0,1,26); P=[]; hw=.75*np.sin(pi*np.clip(q*.72+.28,0,1))**.6; V=[]
            for i,k in enumerate(q):
                for a in np.linspace(-1,1,13): V.append((hw[i]*a*(1-.15*(1-abs(a))),(k-.5)*5.5,.75*abs(a)**2.4+.55*k**3*1.0-.2))
            o=W.empty((x,y,z),(0,0,r),sc,'bg'); n=26*13; V=np.array(V); W.ob(W.me('cas',V,grid(13,26),V[:,[1,2]]*.4,W.mat(('pl_sky','pl_yellow','pl_white')[int(abs(x))%3],'gloss')),'bg',parent=o); W.ob(W.me('ban',*join([xf(box(1.25,.28,.05),(0,yy,.32)) for yy in(-1.7,-.6,.6)]),W.mat('wood')),'bg',parent=o); V2=V*[.94,.985,1]+[0,0,.035]; W.ob(W.me('int',V2,grid(13,26),V[:,[1,2]]*.4,W.mat('wood')),'bg',parent=o); return o
        s.bt=[boat(-5.2,-20,.35,1.,.1),boat(4.6,-11.5,-.4,1.,.1)]; boat(6.5,2.0,.3,1.,.55); boat(-7,2.6,-.2,1.,.6); boat(9.6,2.6,.1,1.,.6)
        for i in range(15): x=g.choice([-1,1])*(g.uniform(7.5,24) if i>3 else 8.2+i); y=g.uniform(4.2,8.2); palmtree(W,(x,y,float(hf(np.array(x),np.array(y)))),g.uniform(5.5,8.5),i)
        for i in range(5): palmtree(W,((-1)**i*(9.4+i*.4),33+i*3.2,1.),7.5,i+30)
        for i in range(16): x=g.choice([-1,1])*g.uniform(10,26); bigtree(W,(x,g.uniform(20,58),1),10,i,.4,canopy=6,tex='leaf_green')
        W.ob(cached(W,('pf',),None),'fg',(1.8,3.0,5.2),(.4,0,1.2),.6); s.L=(-.5,-.42,.55)
    def up(s,t):
        W=s.W; u=t-40.4; c=path([(-.3,(-2.8,-54,1.15)),(1.0,(-1.6,-37,1.05)),(2.1,(.2,-21,1.6)),(3.0,(.4,-6,4.2)),(3.7,(.2,7.5,5.0)),(4.4,(.1,21,4.1)),(5.1,(.2,30.6,3.9)),(6.8,(-.9,33.4,3.7))],u); g=path([(-.3,(0,0,3.4)),(2.1,(0,20,4)),(3.0,(0,26,3.2)),(3.7,(0,34,3.2)),(4.4,(0,44,3.7)),(5.1,(-.6,48,4.9)),(6.8,(-.8,48,5.0))],u); W.look(c,g,30,.05*math.sin(u*1.4)*(1-ss(3,4,u)),t); s.f.upd(t,1)
        cx,cy=c[0],min(c[1],-12); d=.4+s.VY**2.4*(60 if cy<-20 else 48); X=cx+s.UX*(1.2+d*.95); Y=np.minimum(cy-1.5+d,1.5); fa=np.clip((-Y)/6,.12,1)*np.clip(1-d/70,.25,1); H=0
        for a,k,w,am in((.3,.55,1.2,.16),(-.5,.9,1.6,.10),(1.2,1.7,2.2,.055),(2.2,2.9,2.9,.030),(.9,4.7,3.6,.018),(-1.1,7.1,4.5,.010)): ph=(X*math.cos(a)+Y*math.sin(a))*k-w*t*1.4; H=H+am*(1-np.abs(np.sin(ph*.5)))*2-am
        s.w.vertices.foreach_set('co',np.stack([X,Y,H*fa+.05],-1).astype(np.float32).ravel()); s.w.uv_layers[0].data.foreach_set('uv',np.stack([X*.07,Y*.07],-1).reshape(-1,2)[s.gf].astype(np.float32).ravel()) if hasattr(s,'gf') else setattr(s,'gf',grid(s.nx,s.ny).ravel()); s.w.update()
        for i,b in enumerate(s.bt): b.location.z=.12+.07*math.sin(t*2+i); b.rotation_euler[1]=.07*math.sin(t*1.6+i*2)
        return PP(t,s.L,(2.35,1.95,1.4),dist(W,g) if u<4 else dist(W,(0,46,3)),9,13,60,(.10,.09,.07),dict(skyT=(.10,.32,.62),skyH=(.72,.80,.80),ambU=(.34,.42,.52),ambD=(.16,.15,.11),rimc=(.3,.26,.18),fogc=(.40,.50,.56),fogs=(.35,.28,.16),fog=(.0065,14,30,.4),cloud=.95,sunsz=.6,ao=.7,shs=.12,bump=.5,leafT=.6),flare=0,bl=.12,sat=1.22,vh=40,expo=.95)
    def bits(s,b,g,t): b.dust(s.W,g,t,tuple(s.W.cam.matrix_world@Vector((0,0,-5))),(5,6,5),30,(1,.95,.8),.012,.25,30)
    def anchors(s,t): return dict(mar=(3.2,-13,.9) if 0 else (0,-4,1.2),sol=(2.6,37.0,1.35),chu=(0,52,7))
class M(Shot): # tres moldes
    ssz=14; sc=(0,0,1)
    def __init__(s,W):
        s.W=W; g=R(21); W.ob(W.me('mesa',*join([xf(box(8,.5,.12,.35),(0,-4.8+i*.52,-.07),(g.normal()*.006,0,0)) for i in range(13)]),W.mat('wood','semi')),'bg'); s.ch=[];s.st=[];s.F=[]; sx,sy=.98,1.3
        for i,c in enumerate(('do','ec','ve')):
            x=(i-1)*1.2; P=[xf(box(sx,.06,.16),(0,q*(sy/2-.03),.08)) for q in(-1,1)]+[xf(box(.06,sy,.16),(q*(sx/2-.03),0,.08)) for q in(-1,1)]+[xf(box(sx,sy,.03),(0,0,.015))]+[xf(box(.035,sy-.1,.11),(-sx/2+.03+(sx-.06)*k/3,0,.065)) for k in(1,2)]+[xf(box(sx-.1,.035,.11),(0,-sy/2+.03+(sy-.06)*k/4,.065)) for k in(1,2,3)]
            W.ob(W.me('molde',*join(P),W.mat('steel','wet')),'main',(x,-.3,0)); n=50; q=np.linspace(-.5,.5,n); X,Y=np.meshgrid(q*(sx-.1),q*(sy-.1)); s.XY=(X,Y); me=W.me('choc',np.stack([X,Y,0*X],-1).reshape(-1,3),grid(n,n),np.stack([X,Y],-1).reshape(-1,2),W.mat('choco',.27)); W.ob(me,'main',(x,-.3,0)); s.ch.append(me)
            z=np.linspace(0,1,60); me=W.me('hilo',*tube(np.stack([0*z,0*z,1-z],1),.05,22),W.mat('choco',.27)); W.ob(me,'main',(x,-.3,0)); s.st.append(me)
            W.ob(W.me('pico',*join([tube([(0,.55,1.62),(0,.25,1.62),(0,.06,1.58),(0,0,1.48),(0,0,1.38)],[.085,.085,.085,.08,.075],20),xf(lathe([(.075,-.02),(.10,-.02),(.10,.03),(.075,.03)],22),(0,0,1.40)),xf(box(.05,.05,.20),(0,.25,1.78)),xf(box(.24,.05,.05),(0,.25,1.87))]),W.mat('copper','wet')),'main',(x,-.3,0))
            s.F.append(Flag(W,c,(x-.50,.75,2.95),1.0,ph=i*1.3,below=2.3))
        W.ob(W.me('tubo',*tube([(-2.6,.28,1.62),(0,.28,1.62),(2.6,.28,1.62)],.11,24,1,6),W.mat('copper','wet')),'main'); W.ob(W.me('br',*join([xf(lathe([(.11,-.04),(.15,-.04),(.15,.04),(.11,.04)],24),(x,.28,1.62),(0,pi/2,0)) for x in(-1.8,-.6,.6,1.8)]),W.mat('brass','wet')),'main')
        # taller
        W.ob(W.me('pared',*box(12,.2,9,.25),W.mat('bread')),'bg',(0,4.6,2.5)); W.ob(W.me('lad',*join([xf(box(.62,.12,.24,.5,.03),(-5+.66*(i%16)+(.33 if (i//16)%2 else 0),4.45,-.6+.27*(i//16)),(0,0,g.normal()*.02)) for i in range(16*20)]),W.mat('teja')),'bg')
        W.ob(W.me('est',*join([xf(box(6,.55,.09,.4),(0,4.05,z)) for z in(.9,2.0,3.1,4.2)]+[xf(box(.12,.55,5,.4),(x,4.05,1.8)) for x in(-3,-1,1,3)]),W.mat('planks')),'bg')
        for i in range(26):
            x=-2.8+.43*(i%13)+g.normal()*.03; z=(.95,2.05)[i//13]+(1.1 if i%2 and i>12 else 0); r=g.uniform(.12,.17); k=i%4
            W.ob(W.me('fr',*lathe([(.01,0),(r,0),(r,.34),(r*.7,.42),(r*.72,.5),(.01,.5)],20),W.mat(('copper','bean_dry','clay','pulp')[k],'gloss')),'bg',(x,3.95,z))
        for i in range(3): W.ob(podme(W,('red','yellow','orange')[i]),'bg',(-1.9+i*1.9,3.95,3.35),(pi/2,0,.5*i),.35)
        s.lamp=[(-1.6,2.6,4.1),(1.6,2.6,4.1)]
        for p in s.lamp: W.ob(W.me('pant',*join([lathe([(.06,.32),(.12,.26),(.38,0),(.36,0),(.10,.24)],30),tube([(0,0,.3),(0,0,2),(0,0,4)],.012,6)]),W.mat('iron','wet')),'bg',p); a=np.linspace(0,pi,12); W.ob(W.me('foco',*lathe(np.stack([.1*np.sin(a),-.12*np.cos(a)],1),16),W.mat('ember','emit')),'bg',p)
        for x in(-1,1): sack(W,(x*2.6,1.6,-.02),.9,3+x,'bg')
        W.ob(W.me('bb',*beanpile(200,.5,.35,.14,.12,7),W.mat('bean_roast','gloss')),'main',(-1.3,-1.6,.0)); W.ob(podme(W,'orange'),'fg',(.85,-2.55,.18),(pi/2,0,1.),.35); W.ob(podme(W,'yellow'),'fg',(-1.05,-3.3,.35),(pi/2,0,2.2),.35); s.L=(-.5,.45,.75)
    def up(s,t):
        W=s.W; u=t-46.8; lv=.045+.085*ss(-.3,3.0,u); X,Y=s.XY; z=np.linspace(0,1,60)[:,None]; a=np.linspace(0,2*pi,23)[None]
        for i,(m,h) in enumerate(zip(s.ch,s.st)):
            s.F[i].upd(t,1); r=np.hypot(X,Y); Z=lv+.05*np.exp(-(r/.085)**2)+.010*np.sin(r*46-u*9+i)*np.exp(-r*4.5)+.004*np.sin(X*11+u*2+i)*np.cos(Y*9-u); m.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype(np.float32).ravel()); m.update()
            q=1.40-lv; R_=.062-.030*z**.5+.035*np.exp(-((1-z)/.035)**1.2)+.006*np.sin(z*15-u*7+i*2)*z; wx=.012*np.sin(z*7-u*3+i)*z; wy=.010*np.cos(z*6-u*2.6+i)*z; h.vertices.foreach_set('co',np.stack([wx+R_*np.cos(a),wy+R_*np.sin(a)*(.9),(1.40-z*q+.004)*np.ones_like(a)],-1).astype(np.float32).ravel()); h.update()
        c=path([(-.35,(.75,-2.0,.85)),(.7,(.55,-3.2,1.35)),(1.9,(.1,-5.8,2.2)),(3.3,(-.2,-6.9,2.45))],u); g=path([(-.35,(0,-.3,.35)),(.7,(0,-.3,.75)),(1.9,(0,0,1.72)),(3.3,(0,0,1.85))],u); W.look(c,g,33,0,t); k=[(*p,2.6) for p in s.lamp]
        return PP(t,s.L,(1.25,.95,.62),dist(W,(0,-.4,.6)),20,17,14,(.10,.075,.045),dict(skyT=(.05,.04,.04),skyH=(.16,.10,.06),ambU=(.20,.18,.19),ambD=(.13,.085,.05),rimc=(.9,.55,.25),fogc=(.09,.06,.045),fogs=(.1,.07,.03),fog=(.03,5,0,.5),cloud=0,sunsz=0,ao=.16,lp0=(-1.4,-1.8,3.6,3.),lc0=(1.7,1.2,.72),lp1=(1.6,2.6,3.9,2.6),lc1=(2.4,1.5,.75)),flare=.35,sp=(.2,.9),bl=.2,lift=.6,expo=1.08)
    def bits(s,b,g,t):
        for i in(-1,0,1): b.steam(s.W,(i*1.2,-.3,.2),t,7,.9,.5,.09,(.9,.75,.6),2.6,.3,i+2)
        b.dust(s.W,g,t,(0,-1.4,1.4),(4,4,3),45,(1,.7,.35),.009,.4,5)
class N(Shot): # votación
    ssz=40; sc=(0,0,3)
    def __init__(s,W):
        s.W=W; g=R(31); W.ob(W.me('g',*ground(110,110,150,0,1,1,.25,lambda X,Y,Z:noise2(X,Y,8,.12)*.5-.003*X**2),W.mat('ground')),'bg'); mountains(W,70,20,150,14,z=-3); 
        for i in range(9):
            for sd in(-1,1): x=sd*(6.6+g.uniform(0,2.8)); cacaotree(W,(x,-6+i*2.7,-.2),i*2+(sd>0),g.uniform(3.6,4.6),('yellow','orange','red'))
        for i in range(12): x=g.choice([-1,1])*g.uniform(9,18); bigtree(W,(x,g.uniform(2,30),-.5),13,i,.5,tex='leaf_green')
        litter(W,700,16,16,.05,3,.3,c=(0,-1)); wall(W,24,50,7,60,5,'leaf_green',z=-1); [cacaotree(W,(-11+i*2.0+g.normal()*.3,9+(i%3)*2.2,-.4),i,3.6) for i in range(12)]; s.F=flags3(W,3.45,3.,5.4,6.)
        for i,c in enumerate(('do','ec','ve')): # tres montones idénticos bajo las astas
            x=(i-1)*3.45; W.ob(cached(W,('bask',),lambda:W.me('ces',*join([lathe([(.55,0),(.72,.28),(.80,.52),(.76,.52),(.68,.28)],48,mod=lambda a,v:1+.02*np.sin(a*24+v*30),ru=6,rv=2)]+[xf(lathe([(.77,-.03),(.83,-.03),(.83,.03),(.77,.03)],40),(0,0,.52))]),W.mat('jute'))),'main',(x,-1.6,.05)); 
            for k in range(7): a=k*1.05; q=.42 if k<6 else 0; W.ob(podme(W,('yellow','orange','red')[k%3]),'main',(x+q*math.cos(a),-1.6+q*math.sin(a),.70+(.18 if k==6 else 0)),(pi/2+.2,0,a+1.2),.38)
        s.fl=fgleaves(W,[((-1.8,-11.6,1.6),(0,0,0),1.),((2.4,-13.2,6.0),(0,.4,2),1.1),((-3.3,-14.5,5.6),(0,.2,5),1.1)]); s.L=(-.22,.85,.34)
    def up(s,t):
        W=s.W; [f.upd(t,1,1.1) for f in s.F]
        c=path([(49.4,(-4.2,-14.5,2.0)),(51.0,(-1.2,-16.3,3.0)),(52.4,(-1.6,-12.6,3.7)),(53.05,(-3.0,-8.3,4.3)),(53.95,(.1,-8.2,4.3)),(54.85,(3.2,-8.3,4.3)),(55.7,(1.9,-14.4,3.7)),(57.4,(.4,-17.6,3.4))],t); g=path([(49.4,(0,0,3.4)),(51.0,(0,0,4.25)),(52.4,(-1.4,0,4.5)),(53.05,(-3.45,0,4.45)),(53.95,(0,0,4.45)),(54.85,(3.45,0,4.45)),(55.7,(.8,0,4.3)),(57.4,(0,0,4.1))],t); W.look(c,g,30,0,t)
        return PP(t,s.L,(2.4,1.5,.72),dist(W,(g[0],0,4.4)),16,14,40,(.22,.14,.06),{**GOLD,'sunsz':.3,'fogs':(.42,.24,.09),'skyT':(.13,.2,.38),'skyH':(.8,.43,.20),'fog':(.012,10,9,.5),'cloud':.9,'ambU':(.32,.34,.42)},flare=.5,sp=(.32,.66),bl=.13,vh=16)
    def bits(s,b,g,t): c=s.W.cam.matrix_world@Vector((0,0,-7)); b.dust(s.W,g,t,tuple(c),(6,7,8),70,(1,.72,.32),.02,.5,12)
    def anchors(s,t): return {k:((i-1)*3.45,0,3.05) for i,k in enumerate(('do','ec','ve'))}
class Q(D): # se rearma y se apaga
    def ex(s,t): return 1-ss(56.9,58.35,t)
    def up(s,t):
        W=s.W; P=D.up(s,14.5); x=s.ex(t); o=lambda a,b:1-ease((t-a)/(b-a)); 
        a,b,p,e,c=o(57.75,58.4),o(56.9,57.6),o(57.4,58.1),o(57.2,57.9),o(57.0,57.75)
        s.a.location=(0,.05*a,1.12*a); s.a.rotation_euler=(-.35*a,0,0); s.p.location=(0,0,.44*p); s.s.location=(0,0,-.2*e); s.c.location=(0,0,-.66*c); s.b.location=(0,0,-1.14*b); s.b.rotation_euler=(.55*b,0,0)
        for q,k in((s.p,p),(s.s,e),(s.c,c)): q.rotation_euler=(.4*k,0,0); q.scale=(.84+.16*min(1,max(k,a)*3),)*3
        s.e.rotation_euler=(0,-.10*(1-x),-.35+.5*(t-57)*.35); W.look(path([(56.7,(.8,-5.4,.6)),(59.5,(-.5,-3.9,.35))],t),(0,0,.12*x+.0),35,0,t); k=1-ss(58.2,59.15,t); sh=P['shade']
        P.update(t=t,foc=dist(W,(0,-.2,0)),sunc=tuple(v*(.05+.95*k) for v in P['sunc']),volc=tuple(v*k for v in P['volc']),flare=.35*k,expo=.25+.75*k)
        for n in('ambU','ambD','fogc','fogs','skyT','skyH'): sh[n]=tuple(v*(.06+.94*k) for v in sh[n])
        sh['lc0']=tuple(v*(.45+.55*k) for v in (1.25,1.08,.86)); return P
LIST=[('A',A,0,3.30),('B',B,3.30,8.72),('C',C,8.72,11.52),('D',D,11.52,17.5),('E',E,17.5,20.4),('F',F,20.4,24.5),('G',G,24.5,26.88),('H',HH,26.88,31.75),('G2',G,31.75,35.5),('J',J,35.5,40.4),('K',K,40.4,46.8),('M',M,46.8,49.7),('N',N,49.7,57.0),('Q',Q,57.0,59.42)]
