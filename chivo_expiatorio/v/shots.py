from table import *
import table,goat,lib,robe
X_,Y_,Z_,rot=robe.X,robe.Y,robe.Z,robe.rot
LINO=(.56,.51,.42)
def cam(c,t,loc,tgt,foc=None,sh=.004,roll=0.,lens=None,fs=None):
    loc=np.array(loc,float); tgt=np.array(tgt,float); d=np.linalg.norm(tgt-loc); s1=np.array([math.sin(t*2.3)+.5*math.sin(t*4.1+1),math.sin(t*1.9+2)+.5*math.sin(t*4.7),math.sin(t*2.7+4)+.4*math.sin(t*5.3+3)]); look(c,loc+s1*sh*.5*d,tgt+s1[::-1]*sh*d,roll+.006*math.sin(t*1.7))
    if foc is not None: c.data.dof.use_dof=True; c.data.dof.focus_distance=float(foc)
    if lens: c.data.lens=lens
    if fs: c.data.dof.aperture_fstop=fs
def L3(a,b,u): return np.array(a,float)*(1-u)+np.array(b,float)*u
def sunset(**k): sk=Sky(**k); lib.SUN=tuple(sk.sun); return sk
def dusk(**k): return sunset(**{**dict(sun=(-.5,1.,.015),top=(.0025,.009,.032),mid=(.014,.030,.078),hor=(.20,.085,.050),glow=(.95,.30,.08),stars=1.2,cloud=.6),**k})
def night_room(): lib.SUN=None
def scat(names,n,rad,h,ground,seed=0,c=(0,0),avoid=None):
    r=np.random.default_rng(seed)
    for nm in names:
        P=[];
        while len(P)<n:
            a=r.uniform(0,6.28); d=rad[0]+(rad[1]-rad[0])*r.random()**.7; p=(c[0]+d*math.cos(a),c[1]+d*math.sin(a))
            if avoid is None or not avoid(*p): P.append(p)
        scatter(nm,P,r.uniform(*h,n),r.uniform(0,6.28,n),ground,.12)
RK=['namaqualand_boulder_02','namaqualand_boulder_05']; SM=['namaqualand_stones_01']
def desert(sk,seed=0,amp=9.,flat=14.,sun=5.,lift=.10,**k):
    h=lambda x,y:dunes(x,y,amp,seed,flat); q=sand(**k); terrain(h,q.m); sk.sunlight(sun,lift=lift); return h,q
def rim(loc,e,tgt,col=(1.,.55,.25),size=1.): return light('AREA',loc,e,col,size,tgt)
def fillsky(e=60,loc=(2,-5,4),tgt=(0,0,.6),col=(.42,.55,.95),size=5.): return light('AREA',loc,e,col,size,tgt)
# ------------------------------------------------------------ 1 gancho
def _s1(fur=120000):
    reset(.25); sk=sunset(sun=(-.32,1.,.085)); h,q=desert(sk,2,sun=5.5,lift=.09); g=goat.Goat('claro',fur); scat(RK,5,(9,45),(.4,1.5),h,1,avoid=lambda x,y:abs(x)<3 and y<0); scat(SM,14,(2.2,16),(.05,.16),h,2,avoid=lambda x,y:abs(x)<.5 and y<0); scat(['dry_branches_medium_01','wild_rooibos_bush'],7,(3.,22),(.25,.55),h,5,avoid=lambda x,y:abs(x)<1. and y<0)
    dust(60,(0,2,.0),(26,30,.9),1.7,(.60,.27,.10),.13,1,(1.2,0,0)); motes(160,(0,-1.5,.9),(4,5,2.2),.0045); fillsky(85); return sk,h,g
def s1a():
    sk,h,g=_s1(90000); c=camera(30,4,2.0); fogify(sk,.007); z0=float(h(0,0))
    def up(t):
        u=out(-.4,2.6,t); k=ss(.75,1.75,t); g.pose((0,0,z0),.0,t=t,head=(lerp(.25,0,k),lerp(.75,.0,k),0),neck=(lerp(.1,0,k),lerp(1.0,.0,k)),ground=lambda x,y:float(h(x,y)),ear=(.3*math.sin(t*5),.2),blink=1. if .5<t<.6 else 0)
        y=lerp(-17,-2.9,u); x=lerp(1.5,.35,u); cam(c,t,(x,y,z0+lerp(.20,.62,u)+.1*float(h(x,y)-z0)),(0.02,-.2,z0+lerp(.55,.66,u)),max(1.2,-y-.5),.006,.03*math.sin(t*2))
    return up
def s1b():
    sk,h,g=_s1(); c=camera(50,3,1.6); fogify(sk,.007); z0=float(h(0,0))
    def up(t):
        u=(t-2.3)/2.1; a=lerp(-1.05,-.42,ss(-.1,1.1,u)); r=lerp(2.5,1.75,u); g.pose((0,0,z0),0,t=t,head=(lerp(-.05,-.55,ss(.15,.7,u)),.02,0),neck=(-.12*ss(.1,.7,u),0),ground=lambda x,y:float(h(x,y)),ear=(.2,.5*max(0,math.sin(t*6))),blink=float(abs(t-3.3)<.07),gaze=(-.15,0))
        P=np.array((r*math.sin(a),-.45-r*math.cos(a),z0+lerp(.45,.85,u))); T=g.at('Head',(0,-.02,.03)); cam(c,t,P,T+np.array((0,.12,-.06)),np.linalg.norm(P-T),.004)
    return up
def s1c():
    sk,h,g=_s1(); c=camera(62,2,1.8); fogify(sk,.007); z0=float(h(0,0)); F0=5.40
    def up(t):
        for f in lib.HAND: pass
        tt=min(t,F0); u=(t-4.3)/1.9; g.pose((0,0,z0),0,t=tt,head=(0,.03,0),ground=lambda x,y:float(h(x,y)),ear=(.1,.1),blink=float(abs(tt-4.75)<.07))
        r=lerp(1.75,1.08,out(0,1.,u)); a=lerp(.20,-.06,u); T=g.at('Head',(0,-.02,.03)); P=T+np.array((r*math.sin(a),-r*math.cos(a),lerp(-.18,-.02,u))); cam(c,t,P,T+np.array((0,0,.03)),r-.08,.003)
    return up
def s1d():
    sk,h,g=_s1(); c=camera(60,2,2.); fogify(sk,.007); z0=float(h(0,0)); p=Person('m',3,1.76,(.10,.065,.042),(.12,.09,.06),k=.55); st={}; LX,LY=.50,.06
    g.pose((0,0,z0),0,t=6.2); H=g.at('Head',(0,.02,.13)); yaw=math.atan2(-LX,LY+.45); d=np.array((math.sin(yaw),-math.cos(yaw),0)); s_=np.array((math.cos(yaw),math.sin(yaw),0))
    def up(t):
        u=ss(6.3,9.35,t); g.pose((0,0,z0),0,t=t,head=(.03*math.sin(t),.02,0),ground=lambda x,y:float(h(x,y)),ear=(.35*u,.35*u),blink=float(abs(t-7.6)<.07),gaze=(0,.05))
        p.set(robe.pose_stand(),loc=(LX,LY,z0),yaw=yaw); P=robe.pose_stand(); P['spine03']=rot(X_,.22); P['spine01']=rot(X_,.18)
        for sd,sg in(('L',1),('R',-1)):
            P,x,e=p.reach(P,sd,H-d*.15+s_*sg*lerp(.17,.10,u)+np.array((0,0,lerp(.62,.17,u))),st.get(sd,(-1.3,.35,-.2,-.35))); st[sd]=x
            for f in range(2,6): P[f'finger{f}-1.{sd}']=rot(X_,.10); P[f'finger{f}-2.{sd}']=rot(X_,.12)
        p.set(P,t); v=(t-6.2)/3; cam(c,t,(lerp(-.55,-.12,v),lerp(-2.55,-2.15,v),z0+lerp(.66,.74,v)),(lerp(.20,.16,v),-.40,z0+lerp(1.02,1.05,v)),lerp(2.0,1.62,v),.004)
    return up
# ------------------------------------------------------------ 2 el pueblo
def s2a():
    reset(.35); sk=dusk(); h=lambda x,y:dunes(x,y,13.,0,150.); terrain(h,sand().m,r0=.8); sk.sunlight(1.1,(1.,.5,.28),.05,.10); light('SUN',(0,0,10),.35,(.35,.5,1.),.2,(3,5,0)); tabernacle(glow_=3.); pos=camp(430,31,175,2); tents(pos,h); r=np.random.default_rng(4); c=camera(26,50,5.6)
    fp=[p for p in pos if p[1]<60]; fi=[(p[0]+5.2*math.sin(p[2]),p[1]-5.2*math.cos(p[2])) for p in [q for q in pos if q[1]<-28 and abs(q[0])<42][:11]+[fp[i] for i in r.choice(len(fp),17,replace=False)]]; bpy.context.scene.eevee.shadow_resolution_scale=.35
    for i,(x,y) in enumerate(fi): fire((x,y,float(h(x,y))),2.4,2.6,i,False,False)
    cr=[(x+1.8*math.cos(a),y+1.8*math.sin(a),a-math.pi/2) for x,y in fi for a in r.uniform(0,6.28,4)]; crowd(cr,3,5,h,dark=.6)
    src=[(p[0],p[1],float(h(p[0],p[1]))+2.2) for p in pos[:170]]; R=Rise(src,2600,17.,(.6,3.2),.10,.85,1,(.5,.1),sw=.10,edge=(.022,.018,.024)); fogify(sk,.0026,18.)
    dust(40,(0,-10,0),(180,120,3),9.,(.20,.09,.06),.10,2,(2,0,0))
    def up(t):
        u=(t-9)/3.3; v=ss(-.1,1.25,u); cam(c,t,(lerp(-30,-9,v),lerp(-96,-52,v),lerp(33,15,v)),(lerp(0,2,v),lerp(0,16,v),lerp(-3,5,v)),lerp(95,60,v),.002,lerp(-.05,.03,v)); R.up(t,1.*ss(9.5,10.6,t),4.)
    return up
def _village(fur=0,seed=5,exp=.35):
    reset(exp); sk=dusk(sun=(-.12,1.,.03),top=(.007,.021,.068),mid=(.085,.080,.150),hor=(.52,.24,.105),glow=(1.7,.66,.20),stars=.5); h=lambda x,y:dunes(x,y,6.,1,60.); terrain(h,sand().m); sk.sunlight(1.4,(1.,.5,.26),.05,.07); r=np.random.default_rng(seed)
    P=[(-5.2,6.5,.15),(5.6,8.5,-.25),(-4.6,15.5,.1),(3.2,19,-.1),(-10.5,12,.4),(11.5,16,-.4),(-8,25,.1),(8.,27,-.1),(0,32,0),(-15,30,.2),(16,33,-.2)]+[(x,y,r.normal(0,.3)) for x in range(-45,46,10) for y in(42,52,64)]; tents(P,h,3); return sk,h,r
def s2b():
    sk,h,r=_village(); fire((1.0,4.6,float(h(1,4.6))),1.1,2.6,1); fire((-1.8,13,float(h(-1.8,13))),1.,2.,2); fire((6,22,0.),1.,2.5,3); q=[(.0,5.9,.3),(2.3,5.3,-.9),(-.4,3.9,1.9),(2.1,3.6,-2.2),(-2.6,8.6,1.2),(-3.0,12.4,1.4),(-.7,13.9,-.4),(4.5,13.,-1.)]; crowd(q,11,6,h,[bowed,lambda:bowed(.3),robe.pose_stand],.55)
    R=Rise([(x,y,1.45) for x,y,_ in q],700,4.2,(.07,.55),.24,.55,2,(.35,.05)); W=SmokeWord('CULPAS',(.55,10.5,6.1),1.25,13.95,14.85,3,1900,edge=(.010,.008,.012),src=(0,0,-2.4)); c=camera(27,6,2.); motes(120,(0,2,1.6),(6,6,3),.006,st=1.2); g=Geo(); g.tube((-1.25,-.2,0),(-1.15,-.2,2.6),.05,.045,10); g.obj('palo1',pbr('p1',(.05,.03,.02),.9)); S_,f=folds((-3.4,-.25),(-1.1,-.15),2.5,cloth('lona_f',(.10,.065,.04),1.1,'Fabric026',trans=.2)); fogify(sk,.012)
    def up(t):
        u=(t-12)/3.1; f(t); v=ss(-.1,1.1,u); cam(c,t,(lerp(-1.6,.55,v),lerp(-2.9,.2,v),lerp(1.05,1.35,v)),(lerp(1.4,.55,v),9,lerp(1.5,3.9,ss(.35,.85,u))),lerp(6.8,10,ss(.45,.8,u)),.003,lerp(.03,-.02,v)); R.up(t,1.); W.up(t)
    return up
def s2c():
    sk,h,r=_village(); fire((1.0,4.6,float(h(1,4.6))),1.1,2.6,1); fire((-1.8,13,0.),1.,2.,2); q=[(.0,5.9,.3),(2.3,5.3,-.9),(-.4,3.9,1.9),(2.1,3.6,-2.2),(-2.6,8.6,1.2)]; crowd(q,11,5,h,[bowed,lambda:bowed(.3)],.55); R=Rise([(-2.6,9,1.5),(2.9,9,1.5),(-4.5,13,1.5),(4.6,13,1.5)],520,10.,(.10,1.1),.20,.40,4,(.25,.05))
    W=[SmokeWord('MENTIRAS',(0,12,7.4),1.12,15.02,15.80,5,2000,edge=(.010,.008,.012),src=(-.4,0,-2.6)),SmokeWord('TRAICIONES',(.1,12,5.5),.98,15.86,16.75,7,2300,edge=(.010,.008,.012),src=(.4,0,-2.6))]; c=camera(30,12,2.8); motes(100,(0,5,5),(6,6,5),.008); fogify(sk,.012)
    def up(t):
        u=(t-14.9)/2.3; cam(c,t,(lerp(1.3,-.9,u),lerp(-1.3,.3,u),1.25),(lerp(.35,-.05,u),12,lerp(6.4,5.7,u)),lerp(13,12.4,u),.0025,lerp(-.04,.04,u)); R.up(t); [w.up(t) for w in W]
    return up
def s2d():
    sk,h,r=_village(); fire((.95,1.9,0.),.8,1.6,1); fire((-1.8,13,0.),1.,2.,2); p=Person('m',5,1.72,(.15,.095,.06),(.22,.16,.11)); q=[(-2.6,6.6,.8),(1.7,7.2,-.6),(.3,9.,.2)]; crowd(q,11,3,h,[bowed],.5); R=Rise([(0,.05,1.38),(.05,.1,1.2),(-.1,0,1.3)],420,2.6,(.05,.55),.26,.62,4,(.4,.15)); R2=Rise([(x,y,1.45) for x,y,_ in q],300,4.,(.07,.5),.24,.5,2); c=camera(40,3,1.8); motes(120,(0,0,1.3),(3,3,2),.004); rim((-2.,2.6,2.6),170,(0,0,1.2),(1.,.5,.22),.8); fogify(sk,.012)
    def up(t):
        u=(t-17)/2.4; P=bowed(.55+.08*math.sin(t*1.5)); a=lerp(-.75,.35,ss(-.1,1.1,u)); p.set(P,t,.15,(0,0,0),-.6); rr=lerp(3.1,2.35,u); cam(c,t,(rr*math.sin(a),-rr*math.cos(a),lerp(1.05,1.3,u)),(.05,.1,1.22),rr,.004); R.up(t); R2.up(t)
    return up
# ------------------------------------------------------------ 3 dos chivos
def _page(R='v21',cands=(0,1,2,5),st=.62,L='base_L',**k): reset(.35); night_room(); b=Bible(L,R,st); C=room(cands,**k); motes(130,(0,0,1.8),(6,6,3.4),.011); return b,C
def _cite(R,a,b,l0,l1,flip=1,turn=None):
    bb,C=_page(R); c=camera(42,4,4.); lf=Leaf('base_R',bb.e) if turn else None
    def up(t):
        u=(t-a)/(b-a); v=ss(-.15,1.15,u); bb.lit(ss(l0,l1,t),1,1.9+.35*math.sin(t*9)*.4)
        if lf: lf.set(ss(turn[0],turn[1],t))
        T=np.array((1.17,.27,.40)); P=L3((1.17-flip*1.75,-3.5,3.3),(1.17+flip*.55,-2.0,3.05),v); d=np.linalg.norm(P-T); cam(c,t,P,T+np.array((0,.03,0)),d*lerp(1.25,1.,ss(0,.35,u)),.003,flip*lerp(.09,-.03,v))
    return up
def s3p(): return _cite('v8',19.1,20.7,19.5,20.15,1,(18.9,19.65))
def _taber(t2=60000,fur=100000,exp=.3):
    reset(exp); sk=sunset(sun=(-.55,1.,.10),stars=.5); h=lambda x,y:dunes(x,y,10.,0,110.); q=sand(); terrain(h,q.m); sk.sunlight(4.6,lift=.40); S_=tabernacle(glow_=1.4); tents([p for p in camp(300,32,120,2) if not(abs(p[0])<9 and p[1]<0)],h); g=goat.Goat('claro',fur); g2=goat.Goat('pardo',t2,3); return sk,h,g,g2,S_
def s3a():
    sk,h,g,g2,S_=_taber(); z=0.; c=camera(38,4,2.2); scat(SM,8,(2.4,7),(.04,.12),h,2,(0,-30),lambda x,y:abs(x)<1.8 and y<-30); fillsky(230,(3,-36,4),(0,-30,.6),(.80,.78,.95)); motes(130,(0,-31.5,1.),(4,4,2),.0045); dust(40,(0,-26,0),(24,20,.8),1.6,(.60,.27,.10),.05,1,(1,0,0)); pr=[Person('m',i,1.74,(.30,.21,.13),(.36,.27,.18),lod=1) for i in(1,2)]; [p.set(robe.pose_stand(),loc=(sx,-28.9,0),yaw=sx*.2) for p,sx in zip(pr,(-1.5,1.55))]; fogify(sk,.006)
    def up(t):
        u=(t-20.4)/1.5; g.pose((-.42,-30,0),.12,t=t,head=(-.10+.2*math.sin(t*1.1),.0,0),ear=(.3,.0)); g2.pose((.46,-30,0),-.10,t=t+2,head=(.25*math.sin(t*1.5),.06,0),ear=(0,.4)); [f(t,.6) for f in S_[:14]]
        cam(c,t,(lerp(-1.3,.7,u),lerp(-34.0,-33.0,u),lerp(.42,.75,u)),(0,-29.6,lerp(.80,.84,u)),lerp(3.75,2.6,u),.004)
    return up
def s3b():
    sk,h,g,g2,S_=_taber(20000,20000,.45); c=camera(58,2,2.); p=Person('m',7,1.76,LINO,None,turban=LINO); Yb=-31.6
    ped=Geo(); ped.box((0,Yb-.62,.43),(.62,.5,.86)); ped.obj('piedra_b',tx('Rock061',1.2,mul=(.75,.6,.45),bump=2.),False,.03); v=Geo(); v.lathe([(.001,0),(.055,0),(.095,.045),(.118,.105),(.108,.165),(.080,.200),(.076,.215),(.092,.232),(.088,.236),(.070,.215),(.070,.19)],n=56); v.obj('vasija',tx('Clay002',2.5,col=(.34,.15,.075),bump=1.6),True,loc=(0,Yb-.62,.86))
    lt=[]; 
    for i in(0,1): q=Geo(); q.lathe([(.001,-.007),(.026,-.007),(.030,-.002),(.030,.004),(.026,.008),(.001,.008)],n=20); o=q.obj('suerte',tx('Rock061',7.,mul=((1.3,1.15,.95) if i else (.62,.42,.30)),bump=1.),True); o.scale=(1,.78,1); lt.append(o)
    rim((-1.6,Yb+1.2,2.2),70,(0,Yb-.6,1.1),(1.,.58,.26),.5); fillsky(38,(1.4,Yb-2.6,2.2),(0,Yb-.6,1.1),(.95,.72,.5),1.2); motes(110,(0,Yb-.9,1.2),(1.6,1.6,1.),.0022); fogify(sk,.006); st={}
    g.pose((-1.35,Yb+1.9,0),.3); g2.pose((1.35,Yb+2.0,0),-.35)
    def up(t):
        k=ss(21.75,22.65,t); p.set(robe.pose_stand(),loc=(0,Yb,0),yaw=0); P=robe.pose_stand(); P['spine03']=rot(X_,.16); P['head']=rot(X_,.35)
        for sd,sg in(('L',1),('R',-1)):
            P,x,e=p.reach(P,sd,(sg*lerp(.075,.13,k),Yb-.50-.03*k,lerp(1.185,1.36,k)),st.get(sd,(-.9,.5,-.3,-.9))); st[sd]=x
            for f in range(2,6): P[f'finger{f}-1.{sd}']=rot(X_,.35); P[f'finger{f}-2.{sd}']=rot(X_,.55)
            P['finger1-1.'+sd]=rot(X_,.2)
        p.set(P,t)
        for o,sd in zip(lt,('L','R')): a=p.bone('finger2-3.'+sd); b=p.bone('finger1-3.'+sd); o.location=(a+b)/2+np.array((0,-.012,-.018)); o.rotation_euler=(1.15,.2*(1 if sd=='L' else -1),t*.4)
        u=(t-21.6)/1.5; cam(c,t,(lerp(-.75,.35,u),Yb-lerp(2.05,1.72,u),lerp(1.55,1.38,u)),(0,Yb-.55,lerp(1.12,1.20,k)),lerp(1.65,1.22,ss(0,.6,u)),.004)
    return up
def _s3c():
    sk,h,g,g2,S_=_taber(70000,110000); c=camera(40,4,1.6); lin=cloth('lino2',(.66,.58,.45),8.,'Fabric030',trans=.35); Y=-29.; A_=folds((.35,Y),(1.95,Y),2.5,lin,n=90,amp=.06,freq=13.,nz=26); B=folds((3.35,Y),(1.95,Y),2.5,lin,n=70,amp=.06,freq=13.,seed=2,nz=20); D=folds((-6.,Y+.15),(.35,Y),2.5,lin,n=150,amp=.07,seed=4); q=Geo(); [q.tube((x,Y,0),(x,Y,2.62),.06,.055,12) for x in(-5.9,-3.8,-1.7,.35,3.4)]; q.tube((-6,Y,2.55),(3.4,Y,2.55),.03,.03,10); q.obj('postes2',pbr('bronce_q',(.23,.13,.06),.45,.6),True); fillsky(230,(-2,-35.5,4),(0,-30,.7),(.80,.78,.95)); motes(130,(0,-31.5,1.),(4,4,2),.0045); dust(36,(0,-29,0),(14,10,.6),1.2,(.60,.27,.10),.04,1,(.8,0,0)); fogify(sk,.006); lib.SUN=None
    def st(t):
        d=(t-22.9)*.92; y=-30.6+d; k=1.; g2.pose((1.15,y,0),math.pi+.02,d/.62,1.,t); cl=ss(23.75,24.55,t); A_[1](t,.6,lerp(.24,1.,cl)); B[1](t,.6,lerp(.30,1.,cl)); D[1](t,.5)
        g.pose((-.55,-31.35,0),-.25,t=t,head=(lerp(.55,.12,ss(24.4,25.3,t)),.02,0),neck=(.12*(1-ss(24.4,25.3,t)),0),ear=(.3,.1),blink=float(abs(t-25.5)<.07))
    return c,g,g2,st
def s3c():
    c,g,g2,st=_s3c()
    def up(t): st(t); u=(t-22.8)/1.9; cam(c,t,(lerp(-1.35,-.55,u),lerp(-34.1,-33.4,u),lerp(.75,1.,u)),(lerp(.65,.75,u),-29.6,lerp(.85,1.0,u)),lerp(3.6,4.4,u),.004)
    return up
def s3d():
    c,g,g2,st=_s3c()
    def up(t): st(t); u=(t-24.45)/1.85; T=g.at('Head'); P=np.array((lerp(-1.75,-.95,u),lerp(-33.75,-33.0,u),lerp(.85,.80,u))); f=ss(.12,.55,u); cam(c,t,P,(lerp(.1,-.42,ss(0,.7,u)),-31.6,.80),lerp(5.2,np.linalg.norm(P-T)-.05,f),.004,lens=lerp(42,50,u))
    return up
# ------------------------------------------------------------ 4 el ojo
def s4():
    reset(.35); sk=sunset(sun=(-.45,1.,.10)); h,q=desert(sk,2,sun=2.2,lift=.12); g=goat.Goat('claro',230000,strand=.9,near=True); c=camera(85,1,2.8,clip=(.005,6000)); z0=float(h(0,0)); fillsky(55,(2.4,-2.2,1.8),(0.1,-.5,.85),(1.,.68,.42),1.2); fillsky(26,(-1,-3,2.5),(0,-.5,.85)); rim((.6,1.6,1.9),60,(.05,-.45,.85),(1.,.55,.25),.7); I=[]
    for q,e in g.eyeq:
        P=q.attr('el').outputs['Vector']; s_=q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs; T=q.driver(1.); r2=q.math('ADD',q.math('POWER',s_[0],2.),q.math('POWER',s_[2],2.)); k=q.math('MULTIPLY',T,q.math('ADD',.72,q.math('MULTIPLY',r2,.9))); u=q.math('ADD',.5,q.math('MULTIPLY',s_[0],q.math('MULTIPLY',k,1.78))); v=q.math('ADD',.42,q.math('MULTIPLY',s_[2],k)); im=q.img(A('t/reflejo.png'),q.n('ShaderNodeCombineXYZ',ins={0:u,1:v}).outputs[0],'CLIP'); m=q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:q.math('SQRT',r2),1:.66,2:.44}).outputs[0]; q.set(e.inputs['Emission Color'],im.outputs[0]); q.set(e.inputs['Emission Strength'],q.math('MULTIPLY',m,.55)); e.inputs['Roughness'].default_value=.3; I.append((T,q.pw,q.ph))
    motes(60,(.25,-.6,.86),(.5,.5,.4),.0009); fogify(sk,.007)
    def up(t):
        u=(t-26.1)/4.1; g.pose((0,0,z0),0,t=t,head=(-.10,.02,0),blink=max(0,1-abs(t-28.15)/.10),ear=(.15,0),gaze=(.0,0)); E=g.eyec0; f=g.eyef0; f=f*np.array((1,1,0)); f/=np.linalg.norm(f); s_=np.cross((0,0,1.),f); v=out(-.05,1.05,u); r=lerp(.95,.215,v); a=lerp(-.55,.02,v); d=f*math.cos(a)+s_*math.sin(a); P=E+d*r+np.array((0,0,lerp(.05,.012,v))); cam(c,t,P,E+np.array((0,0,.0))+s_*lerp(-.05,0,v),r-.024,.0022,lerp(.05,-.03,v),fs=lerp(2.8,7.,v))
        for T,pw,ph in I: T.default_value=lerp(2.4,.85,ss(27.0,30.0,t)); d_=ss(27.6,29.6,t); pw.default_value=lerp(.30,.46,d_); ph.default_value=lerp(.10,.34,d_)
    return up
def srefl():
    "genera el reflejo: sacerdote a contraluz en el atardecer"
    reset(.2); sk=sunset(sun=(.12,1.,.09),stars=0.,cloud=.8); h,q=desert(sk,5,sun=4.); p=Person('m',7,1.76,(.10,.09,.08),None,turban=(.10,.09,.08)); p.set(robe.pose_stand(),loc=(0,0,float(h(0,0))),yaw=0); c=camera(40,None); fogify(sk,.008)
    def up(t): look(c,(0,-4.2,1.1),(0,0,1.05))
    return up
# ------------------------------------------------------------ 5 las dos manos
def _rite(fur=110000,camp_=True,exp=.3):
    reset(exp); sk=sunset(sun=(-.5,1.,.09)); h=lambda x,y:dunes(x,y,9.,1,95.); terrain(h,sand().m); sk.sunlight(4.6,lift=.10); g=goat.Goat('claro',fur); p=Person('m',7,1.76,LINO,None,turban=LINO); 
    if camp_: tents([(x,y+45,a) for x,y,a in camp(170,20,85,3) if y+45>12],h)
    HX=(.54,0); st={}
    def ritual(t,k=1.):
        g.pose((0,0,0),math.pi/2,t=t,head=(-.12,.10+.10*k,0),neck=(0,.10*k),ear=(.35,.35),blink=float(abs(t-31.8)<.08 or abs(t-33.6)<.08)); H=g.at('Head',(0,0,.0)); top=H+np.array((-.02,0,.135)); yaw=math.atan2(top[0]-.98,-(top[1]+.24))
        p.set(robe.pose_stand(),loc=(.98,-.24,0),yaw=yaw); P=robe.pose_stand(); P['spine03']=rot(X_,.27); P['spine01']=rot(X_,.25); P['neck01']=rot(X_,.12); P['head']=rot(X_,.26); d=np.array((math.sin(yaw),-math.cos(yaw),0)); s_=np.array((math.cos(yaw),math.sin(yaw),0))
        for sd,sg in(('L',1),('R',-1)):
            P,x,e=p.reach(P,sd,top-d*.115+s_*sg*.075+np.array((0,0,lerp(.30,.075,k))),st.get(sd,(-1.0,.45,-.3,-.5))); st[sd]=x
            for f in range(2,6): P[f'finger{f}-1.{sd}']=rot(X_,.22); P[f'finger{f}-2.{sd}']=rot(X_,.22)
        p.set(P,t,.12,sway=.0); return H,top
    return sk,h,g,p,ritual
def s5a():
    sk,h,g,p,rit=_rite(); c=camera(40,3,2.); crowd([(x,y,r_) for x,y,r_ in [(-3.2,6.2,.4),(-1.6,7.2,.2),(.2,6.6,0),(1.9,7.4,-.2),(3.6,6.4,-.4),(5.2,7.5,-.5),(-5,7.6,.5)]],21,5,h,[bowed,lambda:bowed(.35)],.8); S=Stream([(-6,9,1.4),(6,9,1.4),(0,12,1.5),(-10,14,1.5),(10,14,1.5)],lambda t:(.52,0,1.0),520,(.10,.30),.32,1.6,.40,3,.28); fillsky(70,(3,-4.5,3),(.5,0,.8),(.80,.75,.85),3.); motes(140,(.5,-.8,1.1),(3,3,2),.0045); dust(40,(0,4,0),(16,10,.7),1.3,(.60,.27,.10),.10,1,(.8,0,0)); fogify(sk,.007)
    def up(t):
        H,top=rit(t,ss(30.0,31.6,t)); u=(t-30)/3.05; a=lerp(.95,-.72,ss(-.15,1.15,u)); r=lerp(3.7,2.2,ss(0,1,u)); T=np.array((.70,-.08,lerp(1.08,1.02,u))); P=T+np.array((r*math.sin(a),-r*math.cos(a),lerp(.35,.18,u))); cam(c,t,P,T,np.linalg.norm(P-H)-.05,.004); S.up(t,ss(30.8,32,t),30.2)
    return up
def s5b():
    reset(.3); sk=dusk(hor=(.30,.13,.06)); h=lambda x,y:dunes(x,y,10.,1,120.); terrain(h,sand().m,r0=.4); sk.sunlight(2.4,(1.,.55,.28),.05,.10); g=goat.Goat('claro',25000); p=Person('m',7,1.76,LINO,None,turban=LINO); g.pose((0,0,0),math.pi/2,t=33,head=(-.12,.2,0)); H=g.at('Head'); p.set(robe.pose_stand(),loc=(1.13,-.27,0),yaw=-1.2); P=robe.pose_stand(); P['spine03']=rot(X_,.38); P['head']=rot(X_,.3)
    for sd,sg in(('L',1),('R',-1)): P,_,_=p.reach(P,sd,H+np.array((.10,sg*.07,.21)),(-1.,.45,-.3,-.5))
    p.set(P); pos=[(x,y+38,a) for x,y,a in camp(300,17,95,4)]; pos=[q for q in pos if q[1]>7 or abs(q[0])>10]; tents(pos,h); r=np.random.default_rng(2); fi=[(-9,13),(10,15),(-4,24),(14,28),(-17,27),(3,37)]; [fire((x,y,0.),1.2,2.6,i,False,False) for i,(x,y) in enumerate(fi)]; crowd([(x+1.7*math.cos(a),y+1.7*math.sin(a),a-1.57) for x,y in fi for a in(0.5,2.,3.6,5.2)],5,5,h,[bowed,lambda:bowed(.3)],.6)
    src=[(q[0],q[1],1.8) for q in pos if q[1]<75]; S=Stream(src,(.5,0,.95),3600,(.28,1.35),.30,4.6,.34,5,.9,edge=(.018,.016,.023)); c=camera(26,20,4.); light('SPOT',(2.5,-5,6),620,(1.,.72,.45),1.2,(.5,0,.8),spot_size=.85,spot_blend=1.); motes(120,(0,-4,2),(8,8,4),.012); fogify(sk,.008,14.)
    def up(t): u=(t-32.8)/2.; v=ss(-.1,1.1,u); cam(c,t,(lerp(3.2,-2.4,v),lerp(-7.2,-9.6,v),lerp(1.5,5.2,v)),(lerp(.4,.2,v),lerp(3,9,v),lerp(1.5,2.4,v)),lerp(7.2,10.5,v),.003); S.up(t+20,1.)
    return up
def s5c(): return _cite('v21',34.4,37.1,34.95,35.9,-1,(34.2,35.05))
# ------------------------------------------------------------ 6 todo caia sobre el
class Wrap:
    "humo que envuelve al chivo"
    def __init__(s,n=900,seed=0,R=(.10,.30),col=(.007,.007,.010),edge=(.05,.045,.055)):
        r=np.random.default_rng(seed); s.n=n; s.a=r.uniform(0,6.28,n); s.y=r.uniform(-.62,.50,n); s.r=r.uniform(.22,.62,n); s.w=r.uniform(.6,1.5,n); s.R=r.uniform(*R,n); s.d=r.random(n); s.h=r.uniform(-.2,.35,n); s.P=Puffs(n,col,edge,seed=seed)
    def up(s,t,k=1.,fall=1.,yaw=0.,c=(0,0,.55),al=.30):
        a=s.a+t*s.w; u=np.clip((fall*1.5-s.d*.5),0,1); u=u*u*(3-2*u); r=s.r*(1+1.6*(1-u)); L=np.stack([r*np.cos(a),s.y+.10*np.sin(t+s.a*3),s.h+r*np.sin(a)*.62+(1-u)*2.6],-1); L=L+swirl(L*2.,t,.06); cy,sy=math.cos(yaw),math.sin(yaw); C=np.stack([L[:,0]*cy-L[:,1]*sy,L[:,0]*sy+L[:,1]*cy,L[:,2]],-1)+np.array(c); C[:,2]=np.maximum(C[:,2],.05); s.P.put(C,s.R,al*k*u,t)
def _s6(fur=130000):
    reset(.3); sk=sunset(sun=(-.30,1.,.075),cloud=.85); h,q=desert(sk,2,sun=5.,lift=.09); g=goat.Goat('claro',fur); scat(SM,10,(2.2,14),(.05,.15),h,2,avoid=lambda x,y:abs(x)<.6 and y<0); scat(RK,4,(10,40),(.5,1.5),h,4,avoid=lambda x,y:abs(x)<3 and y<0); fillsky(95); motes(120,(0,-1.4,.9),(3.5,4,2),.0045); return sk,h,g
def s6a():
    sk,h,g=_s6(); c=camera(38,3,2.); z0=float(h(0,0)); W=Wrap(1500,1,(.12,.36)); S=Stream([(-5,6,4.5),(5,6,5),(0,9,6),(-7,2,4),(7,1,4)],(0,-.1,z0+1.0),620,(.14,.38),.55,.6,.26,3,.4); fogify(sk,.007)
    def up(t): u=(t-36.7)/2.; a=lerp(-.95,-.15,u); r=lerp(3.3,2.25,u); g.pose((0,0,z0),0,t=t,head=(-.10,lerp(.05,.32,ss(.1,.9,u)),0),neck=(0,.2*ss(.1,.9,u)),ear=(.5,.5),blink=float(abs(t-37.6)<.09),ground=lambda x,y:float(h(x,y))); cam(c,t,(r*math.sin(a),-.2-r*math.cos(a),z0+lerp(1.15,.70,u)),(0,-.2,z0+.72),r-.3,.004); W.up(t,1.,ss(36.7,38.3,t),0,(0,0,z0+.55),.15); S.up(t,1.)
    return up
def s6b():
    sk,h,g=_s6(); c=camera(56,3,1.7); z0=float(h(0,0)); F0=40.15; W=Wrap(1000,1,(.12,.34)); fogify(sk,.007)
    def up(t):
        tt=min(t,F0); u=(t-38.4)/2.6; k=lerp(1.,.40,ss(38.5,40.1,t)); lift=ss(38.8,39.7,tt); g.pose((0,0,z0),0,t=tt,head=(.0,lerp(.26,.02,lift),0),neck=(0,.2*(1-lift)),ear=(.1,.1),blink=float(abs(tt-39.35)<.08),ground=lambda x,y:float(h(x,y))); T=g.at('Head',(0,0,.0)); a=lerp(.35,-.05,u); r=lerp(2.25,1.55,out(-.1,1.1,u)); P=np.array((r*math.sin(a),T[1]-r*math.cos(a),z0+lerp(.62,.80,u))); W.up(tt,k,1.,0,(0,.18,z0+.55),.30); cam(c,t,P,(0,T[1],z0+.80),r-.08,.003)
    return up
# ------------------------------------------------------------ 7 el desierto
def _walkers(): 
    p=Person('m',4,1.74,(.14,.09,.06),(.18,.13,.09)); R=Rope(); col=Rope(None,.010,40); return p,R,col
def collar(col,g):
    c=(g.T[g.ix['Neck02']]+g.T[g.ix['Neck03']])/2+g.Rg[g.ix['Neck02']]@np.array((0,.045,-.01)); a=np.linspace(0,2*np.pi,40); M_=g.Rg[g.ix['Neck02']]; col.set(np.array([c+M_@np.array((.118*math.cos(x),.10*math.sin(x)*.75,-.128*math.sin(x)*.75)) for x in a])); return c
def s7a():
    reset(.3); sk=sunset(sun=(-.12,1.,.055),glow=(1.9,.78,.24)); h=lambda x,y:dunes(x,y,11.,4,9.,c=(0,0))*ss(-2,18,np.asarray(y))+.05*(fbm(np.asarray(x)/3,np.asarray(y)/3,3,2)-.5); terrain(h,sand().m); sk.sunlight(5.,lift=.08); g=goat.Goat('claro',70000); p,R,col=_walkers(); scat(SM,16,(1.4,12),(.04,.14),h,3,avoid=lambda x,y:-.6<y<.7); scat(['dry_branches_medium_01','wild_rooibos_bush'],6,(2,14),(.2,.5),h,6,avoid=lambda x,y:-.8<y<.9 or y<-3); W=Wrap(700,1,(.10,.30)); dust(60,(0,3,0),(26,14,.8),1.4,(.70,.32,.12),.13,1,(-1.4,0,0)); c=camera(36,4,2.2); motes(120,(0,-1.4,1.),(5,3,2),.0045); fogify(sk,.009); st={}
    def up(t):
        d=(t-40.8)*.95-1.; gx=d-.55; g.pose((gx,0,0),math.pi/2,d/.66,1.,t,head=(0,.12,0),stride=.66,ground=lambda x,y:float(h(x,y))); px=d+1.35; P=robe.pose_walk(2*math.pi*d/1.35,.36); p.set(P,loc=(px,.05,0),yaw=math.pi/2); P,x,e=p.reach(P,'R',(px-.38,-.22,1.0),st.get('R',(.5,.3,-.2,-.4))); st['R']=x; [P.__setitem__(f'finger{f}-{j}.R',rot(X_,.7)) for f in range(2,6) for j in(1,2)]; p.set(P,t,-.25); k=collar(col,g); hd=p.bone('finger2-1.R'); R.set(np.vstack([catenary(hd+np.array((0,0,-.35)),hd,0,6),catenary(hd,k,.10)])); W.up(t,1.,1.,math.pi/2,(gx-.45,.1,.78),.13)
        u=(t-40.7)/2.5; cam(c,t,(d+lerp(1.5,-.1,u),lerp(-5.9,-4.9,u),lerp(.36,.55,u)),(d+lerp(.45,.30,u),0,lerp(1.05,1.0,u)),lerp(5.8,4.9,u),.004)
    return up
def s7b():
    reset(.3); sk=sunset(sun=(.10,1.,.06),glow=(1.9,.78,.24)); h=lambda x,y:dunes(x,y,14.,6,30.)*ss(6,60,np.asarray(y))+.06*(fbm(np.asarray(x)/3,np.asarray(y)/3,3,2)-.5); terrain(h,sand().m); sk.sunlight(5.,lift=.08); g=goat.Goat('claro',50000); p,R,col=_walkers(); scat(SM,14,(2.,18),(.04,.14),h,3,avoid=lambda x,y:abs(x)<1.2); col.o.hide_render=True; W=Wrap(800,1,(.10,.32)); S=Rise([(0,0,.6)],10,1.); S.P.o.hide_render=True; T=Puffs(500,(.008,.007,.010),(.03,.022,.022),seed=4); r=np.random.default_rng(1); ph=r.random(500); jt=r.normal(0,1,(500,3)); dust(60,(0,8,0),(30,24,.8),1.6,(.70,.32,.12),.11,1,(1.1,0,0)); c=camera(32,5,2.4); motes(110,(0,-1.4,1.),(4,4,2),.0045); fogify(sk,.008); st={}
    def up(t):
        d=(t-42.9)*1.0; y=1.3+d; g.pose((.38,y,float(h(.38,y))),math.pi-.02,d/.68,1.,t,stride=.68,head=(0,.05,0),ground=lambda a,b:float(h(a,b))); p.set(robe.pose_stand(),loc=(-.72,.35,0),yaw=math.pi-.35); P=robe.pose_stand(); P['head']=rot(X_,.18); P,x,e=p.reach(P,'R',(-.36,.62,.98),st.get('R',(-.4,.3,-.2,-.4))); st['R']=x; p.set(P,t,.3); hd=p.bone('finger2-1.R'); R.set(np.vstack([hd+np.array((.02*math.sin(t*2+z*3),.02*z,-z)) for z in np.linspace(0,.85,14)]+[np.array((hd[0]+.10*i,hd[1]+.09*i+.05*math.sin(i*2),.03)) for i in range(1,6)]))
        W.up(t,1.,1.,math.pi,(.38,y-.45,.80),.09); u=(ph+t*.35)%1; C=np.stack([.38+jt[:,0]*(.10+.35*u),y-.4-u*3.2+jt[:,1]*.2,.65+u*1.1+jt[:,2]*(.10+.25*u)],-1)+swirl(jt,t,.10); T.put(C,.12+.40*u,.17*(1-u)*ss(0,.1,u),t)
        v=(t-42.9)/2.3; cam(c,t,(lerp(-1.55,-.35,v),lerp(-3.4,-2.5,v),lerp(.95,1.55,v)),(lerp(-.05,.30,v),3.5,lerp(1.0,1.05,v)),lerp(3.9,y+2.6,ss(.1,.6,v)),.004)
    return up
def s7c():
    reset(.35); sk=sunset(sun=(-1.,.35,.22),fogk=.6); lib.SUN=None; h=lambda x,y:dunes(x,y,4.2,8,9.)*1.; q=sand(ripple=1.6); terrain(h,q.m,r0=.35,nr=260); sk.sunlight(6.,(1.,.66,.38),.02,.22); g=goat.Goat('claro',20000); T=Puffs(420,(.012,.010,.013),(.05,.035,.03),seed=4); r=np.random.default_rng(1); ph=r.random(420); jt=r.normal(0,1,(420,3)); c=camera(34,30,8.); dust(40,(0,0,1.5),(60,60,4),6.,(.75,.42,.20),.07,1,(3,0,0))
    # la arena se vuelve pagina: cita que se enciende sobre el suelo
    w,hh=17.*1.,24.; X,Y=np.meshgrid(np.linspace(-w/2,w/2,160),np.linspace(-hh/2,hh/2,220)); oy=-6.2; m=pagemat('v22',st=.42,oro=(.22,.075,.006)); uv=m.n('ShaderNodeUVMap').outputs[0]; s_=m.n('ShaderNodeSeparateXYZ',ins={0:uv}).outputs; e=m.math('MINIMUM',m.math('MINIMUM',s_[0],m.math('SUBTRACT',1.,s_[0])),m.math('MINIMUM',s_[1],m.math('SUBTRACT',1.,s_[1]))); cv=m.driver(0.); al=m.math('ADD',m.math('MULTIPLY',e,2.4),m.math('SUBTRACT',m.math('MULTIPLY',cv,1.7),m.math('ADD',.75,m.math('MULTIPLY',m.noise(uv,5.,6.,.65),1.1)))); a1=m.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:al,1:0.,2:.22,4:.93}).outputs[0]
    im=next(n for n in m.t.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('v22_e')); gl=m.n('ShaderNodeSeparateColor',ins={0:im.outputs[0]}).outputs; m.set(m.b.inputs['Alpha'],m.math('MAXIMUM',a1,m.math('MULTIPLY',gl[0],m.math('MINIMUM',m.math('MULTIPLY',m.lit,2.),1.)))); m.m.surface_render_method='DITHERED'; F=qg(220,160); mesh('pagina_s',np.stack([X,Y+oy,h(X,Y+oy)+.10],-1).reshape(-1,3),F,m.m,True,uvs(np.stack([X/w+.5,Y/hh+.5],-1).reshape(-1,2),F)); fogify(sk,.002)
    def up(t):
        d=(t-44.9)*.95; y=5.2+d; gx=.6+d*.15; g.pose((gx,y,float(h(gx,y))),math.pi-.15,d/.66,1.,t,stride=.66,ground=lambda a,b:float(h(a,b))); u=(ph+t*.3)%1; C=np.stack([gx-u*1.2+jt[:,0]*.35*u,y-.3-u*3.4+jt[:,1]*.2,float(h(gx,y))+.7+u*.7+jt[:,2]*.15],-1)+swirl(jt,t,.12); T.put(C,.14+.5*u,.26*(1-u)*ss(0,.1,u),t); v=ss(44.8,46.95,t); cv.default_value=ss(45.3,46.9,t)*.95; m.lit.default_value=ss(45.35,46.1,t); cam(c,t,(lerp(3.5,-.2,v),lerp(-9.,-7.6,v),lerp(17,33,v)),(0,lerp(2.5,-1.8,v),0),lerp(19,33,v),.002,lerp(-.12,.03,v))
    return up
# ------------------------------------------------------------ 8 Levitico
def s8a():
    b,C=_page('lev'); d=Diorama(.55,mount=.5,flat=.3,mid=(.9,.1)); g=goat.Goat('claro',12000); mn=Mini(g,.16); c=camera(36,3,2.8); light('AREA',(-3,4,4),90,(1.,.55,.24),2.,(0,0,0))
    def up(t):
        u=(t-46.5)/2.3; k=1-ss(47.0,47.95,t); cv=1-ss(47.1,48.05,t); d.set(k,cv*1.02,2.2*math.sin(math.pi*np.clip(cv,0,1))); s_=.16*max(k,.001); mn.e.scale=(s_,)*3; x,y=.9+.10*u,.1+.1*u; mn.e.location=(x,y,d.z(x,y)); g.pose((0,0,0),2.6,t*1.6,1.,t); b.lit(ss(47.45,48.35,t)); v=ss(-.05,1.1,u); T=L3((.9,.1,.55),(.72,.05,.40),v); P=L3((-.1,-1.9,1.35),(.35,-4.7,4.9),v); cam(c,t,P,T,np.linalg.norm(P-T),.003,lerp(.05,-.02,v),fs=lerp(2.8,5.,v))
    return up
def s8b():
    reset(.35); night_room(); C=room((0,1,2,3)); o,q=parchment('chivo',loc=(0,-.02,0),rz=.06); candle(-.135,-.245,.075,.017,11,.3); scroll(.23,-.04,1.4,.3,.02); c=camera(24,4,3.2); motes(130,(0,0,1.6),(5,5,3),.010)
    def up(t): u=(t-48.4)/3.1; v=ss(-.1,1.1,u); q.lit.default_value=ss(49.3,50.7,t); T=np.array((lerp(-.05,.10,v),lerp(.35,.05,v),.12)); P=L3((-2.3,-3.7,2.0),(1.05,-3.5,3.5),v); cam(c,t,P,T,lerp(np.linalg.norm(P-T)*.55,np.linalg.norm(P-T),ss(.05,.4,u)),.003,lerp(-.10,.05,v))
    return up
# ------------------------------------------------------------ 9 la diferencia
def small_candle(x,y,z,h,seed=0,power=1.):
    table.K=1.0
    try: q=candle(x,y,h,.021,seed,power*2.5)
    finally: table.K=14.
    return q
def s9a():
    sk,h,r=_village(seed=8); fire((0.4,9.2,0.),1.3,3.4,1); q=[(-1.5,3.1,math.pi*.96),(-.55,3.5,math.pi),(.45,3.2,math.pi*1.02),(1.45,3.6,math.pi*1.05),(-2.3,4.4,math.pi*.95),(-1.0,4.9,math.pi),(.1,4.7,math.pi),(1.1,5.1,math.pi),(2.3,4.7,math.pi*1.06),(-3.3,6.,math.pi*.9),(3.4,6.1,math.pi*1.1)]; E=crowd(q,31,6,h,[lambda:bowed(.55),lambda:bowed(.4),lambda:bowed(.65)],.7); R=Rise([(x,y,1.4) for x,y,_ in q],650,3.4,(.06,.45),.24,.50,2,(.3,.05)); fw=Geo(); fw.box((0,.0,.55),(.5,.4,1.1)); fw.obj('pedestal',tx('Rock061',1.2,mul=(.5,.4,.32),bump=2.),False,.03,loc=(0.,0,-.13)); k=small_candle(0.,0,0,.17,2,1.); 
    # la vela esta sobre el pedestal
    for o in bpy.data.objects:
        if o.name.split('.')[0] in('vela','mecha','plato','l') and abs(o.location.x)<.2 and abs(o.location.y)<.2 and o.location.z<.3: o.location.z+=.97
    k['f'].location.z+=.97; c=camera(38,3,1.8,clip=(.01,6000)); motes(120,(0,.4,1.3),(3,3,1.6),.0035); fillsky(30,(2,-3,3),(0,3,1)); fogify(sk,.012); fl=np.array((0,0,1.165))
    def up(t): u=(t-51.1)/4.35; v=ss(.0,1.,u)**1.0; w=ss(.50,1.0,u); P=L3((-1.35,-1.75,1.45),(.22,-.95,1.28),ss(0,.62,u)); P=P*(1-w)+np.array((0.0,-.055,1.165))*w; T=L3((-.1,3.4,1.2),(0,2.,1.165),ss(.3,.8,u)); f=lerp(np.linalg.norm(P-np.array((0,3.4,1.2))),max(.05,np.linalg.norm(P-fl)),ss(.42,.62,u)); cam(c,t,P,T,f,.002); R.up(t)
    return up
def _modern():
    import human as hm,gente
    reset(.35); lib.SUN=None; w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.012,.024,.055,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
    plane(16,16,tx('PaintedPlaster017',.45,mul=(.78,.60,.42),bump=2.),(0,2.6,7.9),(math.pi/2,0,0)); plane(16,16,tx('Planks037A',.55,mul=(.45,.33,.26),bump=1.5),(0,-3,0)); C=gente.person('male','young',1.76,(.05,.06,.09),(.03,.035,.05),(.16,.09,.055)); P=hm.walk(0,.0); P['head']=hm.rx(.42); P['neck01']=hm.rx(.15); P['spine03']=hm.rx(.10); C.pose(P,(0,0,0),.0); C.o.visible_shadow=False; KEEP={o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('Plane','plane','plano','piso'))}
    g=goat.Goat('claro',0); g.pose((0,0,0),math.pi/2,head=(0,-.05,0)); mn=Mini(g,2.0); mn.e.location=(-.12,.6,0.); 
    for o in [g.o]+[e[0] for e in g.eyes]: o.visible_camera=False; o.visible_glossy=False; o.visible_diffuse=False
    HR=[]; A=[(-1.18,-.55,'male'),(-1.02,-1.75,'female'),(1.20,-.50,'female'),(1.04,-1.80,'male'),(-1.75,.30,'male'),(1.80,.35,'female')]; H=[]
    for i,(x,y,sx) in enumerate(A):
        a=gente.person(sx,'young',1.78 if sx=='male' else 1.66,[(.05,.03,.03),(.03,.05,.07),(.06,.05,.03)][i%3],(.025,.03,.045),(.15,.085,.055)); yaw=math.atan2(-(0-x),(0-y)) if False else math.atan2(x*-1.,-(0-y)*1.); d=np.array((-x,-y,0.)); d/=np.linalg.norm(d); yaw=math.atan2(d[0],-d[1]); sd='R' if x>0 else 'L'; B=hm.walk(0,0.); sh=a.h*.82; tg=np.array((x,y,0))+d*.66+np.array((0,0,sh-.05)); xx,e=gente.reach(a,sd,(x,y,0),yaw,B,tg,(-1.4,.1*(1 if sd=='L' else -1),0,-.1)); B['upperarm01.'+sd]=hm.rx(xx[0])@hm.ry(xx[1]); B['lowerarm01.'+sd]=hm.ry(xx[2])@hm.rx(xx[3])
        for f in range(2,6):
            for j in(1,2,3): B[f'finger{f}-{j}.{sd}']=np.eye(3) if f==2 else hm.ry(1.25*(1 if sd=='L' else -1))
        a.pose(B,(x,y,0),yaw); H.append((a,B,x,y,yaw,sd,xx)); a.o.visible_shadow=False
        if sx=='female': hr=gente.longhair(a); gente.attach(hr,a); hr.visible_shadow=False; HR.append(hr)
    q=M('silueta'); q.emit((.0045,.0050,.0075),1.); sil=q.m
    for a,x,y,yaw,sx in [(C,0,0,0,'male')]+[(q_[0],q_[2],q_[3],q_[4],'female' if A[i][2]=='female' else 'male') for i,q_ in enumerate(H)]:
        h_=a.h; lo=.27 if sx=='female' else .40; g_=Geo(); n_=40; w_=np.arange(n_)*2*np.pi/n_; R_=[]
        for v_ in np.linspace(0,1,9): z_=lerp(.66,lo,v_)*h_; k_=h_*(lerp(.082,.118,ss(0,.5,v_))+.022*v_)*(1+.05*v_*np.sin(w_*7+x*9)); R_.append(np.stack([k_*np.cos(w_),k_*.80*np.sin(w_)+.004,np.full(n_,z_)],-1))
        g_.loft(R_,False); o=g_.obj('abrigo',sil,True); o.location=(x,y,0); o.rotation_euler=(0,0,yaw); o.visible_shadow=False
    for a in [C]+[q[0] for q in H]:
        for o in [a.o]+list(a.o.children_recursive):
            if o.type=='MESH':
                for i in range(len(o.data.materials)): o.data.materials[i]=sil
    for o in HR:
        if 1:
            for i in range(len(o.data.materials)): o.data.materials[i]=sil
    s=light('SPOT',(-.35,-5.4,.95),2600,(1.,.60,.28),.05,(0,2.6,1.35),spot_size=1.05,spot_blend=.6); flick(s,2600,1,.05); light('AREA',(-3.6,1.6,2.8),70,(.30,.48,1.),1.2,(0,-.5,1.)).data.specular_factor=.0; light('AREA',(3.6,1.6,2.8),45,(1.,.55,.25),1.2,(0,-.5,1.)).data.specular_factor=.0; motes(150,(0,-1.2,1.5),(5,4,2.6),.0045); return hm,H,C,P
def s9b():
    hm,H,C,P=_modern(); c=camera(30,4,2.4)
    def up(t):
        u=(t-55.1)/2.4; k=ss(55.2,56.5,t)
        for i,(a,B,x,y,yaw,sd,xx) in enumerate(H):
            q=dict(B); m=ss(55.1+.10*i,55.9+.10*i,t); q['upperarm01.'+sd]=hm.rx(xx[0]*lerp(.25,1,m)+.015*math.sin(t*3+i))@hm.ry(lerp(.7*(1 if sd=='L' else -1),xx[1],m)); a.pose(q,(x,y,0),yaw)
        v=ss(-.1,1.1,u); cam(c,t,(lerp(.75,-.30,v),lerp(-7.4,-5.9,v),lerp(1.15,1.5,v)),(0,.2,1.45),lerp(7.,6.1,u),.003,lerp(.03,-.02,v))
    return up
def s9c():
    hm,H,C,P=_modern(); c=camera(34,4,2.4)
    def up(t):
        u=(t-57.2)/2.4; v=ss(-.05,1.05,u); 
        for i,(a,B,x,y,yaw,sd,xx) in enumerate(H): q=dict(B); q['upperarm01.'+sd]=hm.rx(xx[0]+.02*math.sin(t*3+i))@hm.ry(xx[1]); a.pose(q,(x,y,0),yaw)
        cam(c,t,(lerp(-1.0,.55,v),lerp(-5.6,-4.1,v),lerp(1.35,1.25,v)),(lerp(-.05,.10,v),2.0,lerp(1.45,1.6,v)),lerp(4.6,6.0,ss(.10,.45,u)),.003,lerp(-.03,.03,v))
    return up
# ------------------------------------------------------------ 10 y 11
def s10():
    b,C=_page('base_R',(0,1,2,5))
    for o in bpy.data.objects:
        if o.name.startswith('cinta'):
            for v_ in o.data.vertices:
                if v_.co.y<-HB+.05: v_.co.y=-HB+.05; v_.co.z=float(pz(v_.co.x))-.02
    d=Diorama(.62,5,mount=.75,flat=.5); g=goat.Goat('claro',60000); mn=Mini(g,1.3); c=camera(41,8,3.6); light('SPOT',(1.6,4.4,5.4),5200,(1.,.62,.28),.25,(0,0,1.),spot_size=.62,spot_blend=.8).data.specular_factor=.2; light('AREA',(-2.6,-4.2,4.2),260,(1.,.80,.58),1.4,(0,0,1.)); mg=M('oro_t'); I=mg.driver(0.); mg.bsdf(Base_Color=(.80,.46,.13),Metallic=.75,Roughness=.38,Emission_Color=(1.,.45,.09),Emission_Strength=I); X=[]
    for i,(s_,z,sz) in enumerate((('¿CUÁNDO TE',.06,.70),('TOCÓ A TI?',.06,.62))): o=text(s_,sz*1.62,mg.m,'fonts/Anton.ttf',.055,(0,-HB-(.95,3.15)[i],z),(math.pi/2-.55,0,0),bevel=.007); o.data.space_character=1.07; X.append((o,z,sz))
    dust(50,(0,0,.6),(5,3.4,.5),.5,(.80,.42,.18),.08,3,(.25,0,0))
    def up(t):
        u=(t-59.3)/4.45; k=ss(59.3,60.5,t); d.set(k,ss(59.2,60.2,t),1.8*(1-ss(59.6,60.8,t))); mn.e.scale=(1.3*max(k,.02),)*3; y=-.25; mn.e.location=(0,y,d.z(0,y)-.02); g.pose((0,0,0),lerp(.35,-.10,ss(0,1,u)),t=t,head=(lerp(-.2,.08,u),.02,0),ear=(.2*math.sin(t*3),.2),blink=float(abs(t-61.6)<.07 or abs(t-63)<.07))
        for i,(o,z,sz) in enumerate(X): a=ss(60.2+.25*i,60.9+.25*i,t); o.location.z=z-(1-a)*1.6*(1); o.scale=(1,1,max(a,.01)); o.hide_render=a<.01
        I.default_value=.42+.75*math.exp(-max(0,t-60.9)*2.2)*ss(60.3,60.9,t); v=ss(-.05,1.08,u); a=lerp(-.42,.12,v); r=lerp(7.6,9.6,ss(0,.55,u)); T=np.array((0,-1.0,lerp(1.0,.95,v))); P=T+np.array((r*math.sin(a),-r*math.cos(a),lerp(3.0,3.5,v))); cam(c,t,P,T,lerp(r-.7,r-1.4,ss(.3,.6,u)),.002)
    return up
def s11():
    b,C=_page('base_R',(0,1,2,5),fill=1.); c=camera(36,6,3.2); d=Diorama(.55,5,mount=.6,flat=.5); T0=68.55; k=C[5]; tip=k['p']; n=260; r=np.random.default_rng(3); ph=r.random(n); W=Puffs(n,(.42,.47,.58),(.42,.47,.58),seed=5,st=.75); lf=Leaf('base_R',b.e); amb=[l for l in bpy.data.objects if l.type=='LIGHT' and l.data.type=='AREA']; e0=[l.data.energy for l in amb]
    for q in(0,1,2): C[q]['on']=1.
    def up(t):
        z=ss(63.5,64.4,t); d.set(1-z,1-z,1.5*math.sin(math.pi*z)); lf.set(ss(64.6,65.8,t))
        for i,q in enumerate((0,2,1)): C[q]['on']=1-ss(66.0+.7*i,66.35+.7*i,t)
        f=1.; 
        if t>T0-.45: f=1-.35*ss(T0-.45,T0-.1,t)*abs(math.sin(t*31))
        k['on']=f*(1-ss(T0,T0+.22,t)); k['f'].rotation_euler.y=0; g_=lerp(1.,.42,ss(T0,T0+.4,t))
        for l,e in zip(amb,e0): l.data.energy=e*g_
        b0=np.clip(t-T0-.05,0,9); u=ph*min(1.,b0/1.55); h=u*3.1; C_=tip+np.stack([.16*u*np.sin(h*2.3-t*2.2)+.10*u*u*np.sin(h*5.1-t*3.1),.10*u*np.cos(h*2.0-t*1.8),h+.02],-1); W.put(C_,(.03+.24*u**1.1)*np.minimum(1,.4+b0),.075*(b0>0)*(1-u)**.8*ss(0,.04,u+.02),t)
        v=ss(63.0,70.8,t); w=ss(65.5,69.,t); T=L3((.25,.5,.65),(1.2,3.,2.05),w); P=L3((-1.1,-3.7,2.6),(.35,-8.4,4.0),v); cam(c,t,P,T,lerp(np.linalg.norm(P-np.array((.2,.3,.4))),np.linalg.norm(P-tip),ss(66.2,67.8,t)),.002)
    return up
