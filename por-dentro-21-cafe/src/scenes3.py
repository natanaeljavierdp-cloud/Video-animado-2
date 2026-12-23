"""Patio de secado, camas, tostadora, grano, sacos."""
from scenes2 import *
def carpet(stage,n=1024,seed=0):
    """alfombra de cerezas vista desde arriba (mosaico): discos con volumen"""
    r=np.random.default_rng(seed);im=np.zeros((n,n,3),np.float32);C0=[np.array(c,float) for c in([.60,.035,.035],[.36,.045,.035],[.19,.085,.05])]
    a=stage*2;base=C0[0]*(1-a)+C0[1]*a if a<1 else C0[1]*(2-a)+C0[2]*(a-1);R=13
    for _ in range(9000):
        x,y=r.integers(0,n,2);c=base*r.uniform(.6,1.35)+r.uniform(-.02,.04)
        for dx in(-n,0,n):
            for dy in(-n,0,n):
                if -R<x+dx<n+R and -R<y+dy<n+R:
                    cv2.circle(im,(x+dx,y+dy),R,(c*.45).tolist(),-1,cv2.LINE_AA);cv2.circle(im,(x+dx-2,y+dy-2),R-3,c.tolist(),-1,cv2.LINE_AA)
    return (np.clip(cv2.GaussianBlur(im,(0,0),.8),0,1)*255).astype(np.uint8)
class Patio(Scene):
    """mode fly: vuelo de dron; low: a ras con cambio de color y sombras; wide: plano abierto"""
    def __init__(s,mode):s.mode=mode
    def build(s,S):
        s.S=S;common(S);A=S.add;s.la=la=LD.Land(9,300);S.mat('land9',la.texture(),.05);m=la.mesh();m['v'][:,2]-=2.2;A('land',m,'land9')
        fl=G.grid(20,40,lambda u,v:((u-.5)*60,-12+v*92,0*u));fl['uv']*=[14,21];A('patio',fl,'conc')
        mur=[G.xf(G.box(.35,92,.55,.03,.6),(x,34,.25)) for x in(-30,30)]+[G.xf(G.box(60,.35,.55,.03,.6),(0,80,.25))];A('mur',G.merge(mur),'conc')
        s.stg=[carpet(q) for q in(0,.5,1.)];S.mat('carpet',s.stg[0],.30)
        # hileras rastrilladas
        beds=[];s.beds=[(-10.5,8.6),(0,8.6),(10.5,8.6)] if s.mode!='low' else [(0,12)]
        for cx,w in s.beds:
            def fn(u,v,cx=cx,w=w):
                y=-9+v*85;e=np.clip(np.minimum(u,1-u)*22,0,1)**.5*np.clip(np.minimum(v,1-v)*90,0,1)**.5;x=cx+(u-.5)*w+.25*np.sin(y*.4+cx);return x,y,.012+e*(.05+.05*np.sin(u*w*2*np.pi/.62+.4*np.sin(y*.7)))
            m=G.grid(170,260,fn);m['uv']=m['uv']*[w/1.15,85/1.15];beds.append(m)
        A('camas',G.merge(beds),'carpet')
        r=np.random.default_rng(8)
        if s.mode=='low':
            n=7600;y=-2.6+7.5*r.uniform(0,1,n)**1.7;x=r.uniform(-1,1,n)*(.75+.40*(y+3));q=.027
        else:
            n=12000;y=-9+26*r.uniform(0,1,n)**1.9;x=np.array([-10.5,0,10.5])[r.integers(0,3,n)]+r.uniform(-4.25,4.25,n);q=.030
        cx=0 if s.mode=='low' else np.round(x/10.5)*10.5;W_=12 if s.mode=='low' else 8.6;u_=(x-cx-.25*np.sin(y*.4+cx))/W_+.5;z=.062+.05*np.sin(u_*W_*2*np.pi/.62+.4*np.sin(y*.7));s.cb=G.cherry(10,6) if s.mode=='low' else G.lathe([(.001,-.85),(.5,-.6),(.72,0),(.5,.6),(.001,.85)],7)
        for i in range(3):S.mat(f'cs{i}',T.atlas([T.cherry_tex([0,.5,1.][i],j,256,256) for j in range(8)],4),[.40,.28,.14][i])
        s.at=[T.atlas([T.cherry_tex(q_,j,256,256) for j in range(8)],4).astype(np.float32) for q_ in(0,.5,1.)];S.mat('cseca',s.at[0].astype(np.uint8),.34)
        A('cer',G.inst(s.cb,np.c_[x,y,z+q*(.45+.5*r.uniform(0,1,n)**3)],G.rand_rot(n,r),q*r.uniform(.85,1.1,n),uvtile=(4,2,r.integers(0,8,n))),'cseca')
        def rake(p,yw,tl):
            h=[G.tube([[0,0,.03],[0,1.7*np.cos(tl),.03+1.7*np.sin(tl)]],.019,10),G.xf(G.box(.62,.05,.10,.01,1),(0,0,.08))]+[G.xf(G.box(.03,.03,.12,.006,1),(q,0,.0+.03)) for q in np.linspace(-.27,.27,9)];return G.xf(G.merge(h),p,G.rot(0,0,yw))
        A('rastr',G.merge([rake((1.1,1.6,.10),-.5,.42),rake((-6.2,12,.10),.4,.05),rake((5.4,20,.1),-1,.05)] if s.mode=='low' else [rake((-5.2,6,.1),.4,.08),rake((5.3,13,.1),-.8,.08)]),'wood')
        # bodega al fondo, carretilla y árboles que dan sombra
        A('bod',G.merge([G.xf(G.box(16,7,4.2,.05,.4),(-16,88,2.1))]),'conc');A('techo',G.merge([G.xf(G.box(17.5,4.6,.18,.03,.5),(-16,86,5.0),G.rot(.42,0,0)),G.xf(G.box(17.5,4.6,.18,.03,.5),(-16,90,5.0),G.rot(-.42,0,0))]),'rust')
        b,l=LD.tree(3,h=10,nl=600,L=1.25);X=np.array([(-24,84,-.5),(6,90,-.5),(16,86,-.5),(27,92,-.5),(-34,60,-1),(35,46,-1),(-35,26,-1),(36,16,-1)],float);Q=np.stack([G.rot(0,0,i) for i in range(8)]);A('tb',G.inst(b,X,Q),'bark');A('tl',G.inst(l,X,Q),'leaf')
        s.fp=(1.2,46.,0) if s.mode=='fly' else (.4,15.5,0) if s.mode=='wide' else (2.6,30,0);s.up=LD.flagpole(S,'f','br',h=16 if s.mode=='fly' else 6.6 if s.mode=='low' else 9,L=8.5 if s.mode=='fly' else 4.5)
        s.sun0=(-.55,.62,.42);s.stage=-1
    def setstage(s,q):
        if abs(q-s.stage)<.012:return
        s.stage=q;a=q*2;i=0 if a<1 else 1;f=a-i;S=s.S;S.image('carpet',(s.stg[i]*(1-f)+s.stg[i+1]*f).astype(np.uint8));S.image('cseca',(s.at[i]*(1-f)+s.at[i+1]*f).astype(np.uint8))
    def frame(s,t,k):
        sun=np.array(s.sun0);x,y,z=s.fp;H=16 if s.mode=='fly' else 9
        if s.mode=='fly':
            s.setstage(.03);eye=path(k,(0,(-3.5,-14,3.6)),(.5,(-1.2,-4,6.2)),(1,(.6,6,8.4)));tg=path(k,(0,(.2,14,3.8)),(.5,(.8,28,6.0)),(1,(1.6,46,9.0)));fov=52;fd=path(k,(0,12.),(1,38.));sm=((0,18,1),46);ap=5
        elif s.mode=='low':
            q=ss(27.25,30.1,t);s.setstage(float(q));a=-1.15+2.3*ss(27.1,30.5,t);sun=np.array([np.sin(a)*.95,.42,.22+.42*np.cos(a)]);eye=path(k,(0,(-1.05,-3.0,.62)),(1,(.55,-2.35,.46)));tg=path(k,(0,(-.55,1.2,.46)),(1,(.25,1.8,.50)));fov=46;fd=2.4;sm=((0,1.5,.2),5.2);ap=11
        else:
            s.setstage(.86);eye=path(k,(0,(2.8,2.6,4.6)),(1,(-1.4,-1.6,7.6)));tg=path(k,(0,(.8,15,6.6)),(1,(.5,16,6.4)));fov=48;fd=14.5;sm=((0,14,3),24);ap=6
        s.up(t,(x-(4.2 if s.mode=='fly' else 2.25),y,0),yaw=.18,unf=1.,seed=2.)
        return dict(s.cam(eye+hand(t,.06 if s.mode!='low' else .010),tg,fov,.012*np.sin(t),near=.1),dynsm=sm if s.mode!='fly' else None,statsm=sm,anchors=dict(fruta=(.10,-.2,.10) ,sol=(-1.5,20,.3),primero=(x+2.,y,5.6 if s.mode=='low' else 8.)),
            look=dict(sun=tuple(sun),sunc=(3.0,2.35,1.55),amb=(.36,.46,.62),ground=(.24,.18,.12),sky=SKY_BR,ao=.10 if s.mode=='low' else .5,focus=float(fd),apert=ap,maxc=18,rays=.55,bump=.32,fog=[.0011 if s.mode!='low' else .003,0,16,.42,.52,.66,1.2,.95,.65,1.1,.006,14]))
# ------------------------------------------------------------------ 5c camas de secado (Honduras)
class Beds(Scene):
    def build(s,S):
        s.S=S;common(S);s.la=la=LD.Land(11,400);S.mat('land11',la.texture(),.05);m=la.mesh();m['v'][:,2]-=float(la.H(0,3))+0;S.add('land',m,'land11');s.gz=float(la.H(0,3))
        A=S.add;S.mat('malla',np.clip(carp_seed().astype(np.float32)*[1.18,1.25,1.35],0,255).astype(np.uint8),.1);W=[];n=10000;r=np.random.default_rng(3);xs=(-1.75,0.35)
        for x in xs:
            W+=[G.xf(G.box(.07,16,.14,.01,1),(x+sg*.72,6.5,.92)) for sg in(-1,1)]+[G.xf(G.box(.08,.08,1.2,.01,1),(x+sg*.72,y,.32)) for sg in(-1,1) for y in np.arange(-1,14,1.9)]+[G.xf(G.box(1.5,.06,.08,.01,1),(x,y,.80)) for y in np.arange(-1.4,14,.95)]
        A('cama',G.merge(W),'wood');A('malla',G.merge([G.grid(2,30,lambda u,v,x=x:(x+(u-.5)*1.38,-1.4+v*15.8,0*u+.875)) for x in xs]),'malla')
        y=-1.4+11*r.uniform(0,1,n)**1.7;x=np.array(xs)[r.integers(0,2,n)]+r.uniform(-.67,.67,n);s.b=G.bean(9,6);A('perg',G.inst(s.b,np.c_[x,y,.895+.018*np.sin(x*18)+r.uniform(0,.02,n)],G.rand_rot(n,r),.033,uvtile=(2,2,r.integers(0,4,n))),'parchm')
        LD.plantation(S,type('L',(),dict(H=lambda q,a,b:la.H(a,b)-s.gz))(),11,rows=(15,70),near=8,mid=18);A('piso',G.grid(8,8,lambda u,v:((u-.5)*14,-4+v*19,0*u-.05+0*v)),'land11');S.objs['piso'].hide_render=True
        s.sun=(-.66,-.22,.62)
    def frame(s,t,k):
        eye=path(k,(0,(1.25,-2.1,1.55)),(1,(.55,-1.35,1.42)));tg=path(k,(0,(.1,3.2,.95)),(1,(-.1,3.4,1.0)))
        return dict(s.cam(eye+hand(t,.01),tg,46),dynsm=((0,3,.8),7),anchors=dict(secado=(.35,.9,.95)),look=dict(sun=s.sun,sunc=(3.0,2.25,1.45),amb=(.34,.44,.60),ground=(.24,.18,.12),sky=SKY_HN,ao=.09,focus=2.7,apert=10,maxc=16,rays=.6,bump=.3,fog=FOG_HN))
# ------------------------------------------------------------------ 6 tostadora
class Roaster(Scene):
    """mode in: la cámara entra por la boca del tambor; mix: dentro, los granos cambian de color"""
    def __init__(s,mode):s.mode=mode
    def build(s,S):
        s.S=S;common(S);A=S.add;R=1.0;s.Rr=R;s.L=2.6;S.mat('chapa',T.tint(T.acg('Metal022'),(.26,.19,.15),.9,1.3),.58);S.mat('fierro',T.tint(T.acg('Metal063'),(.20,.20,.21),.4,1.5),.60);S.mat('laton',T.tint(T.acg('Metal021'),(.62,.44,.20),.4,1.1),.62);S.mat('lad',T.tint(T.acg('Concrete044D'),(.24,.17,.13),.9,1.3),.08)
        cyln=G.grid(96,30,lambda u,v:(R*np.cos(u*2*np.pi),v*s.L,R*np.sin(u*2*np.pi)));cyln['uv']*=[5,2];v_=[]
        for i in range(6):
            q=i*np.pi/3
            def vane(u,v,q=q):
                a=q+v*.85;rr=R*(1-.20*u);return rr*np.cos(a),v*s.L,rr*np.sin(a)
            v_+=[G.grid(5,30,vane)];v_+=[G.xf(G.box(.05,.16,.05,.01),(R*.97*np.cos(q+y/s.L*.85),y,R*.97*np.sin(q+y/s.L*.85))) for y in(.4,1.3,2.2)]
        back_=G.xf(G.cyl(R,.05,64),(0,s.L+.05,0),G.rot(np.pi/2,0,0));bk=[G.xf(G.cyl(.05,.5,20),(0,s.L+.1,0),G.rot(np.pi/2,0,0))]+[G.tube([[0,s.L-.03,0],[R*np.cos(q),s.L-.03,R*np.sin(q)]],.035,8) for q in np.arange(6)*np.pi/3]
        A('tambor',G.merge([cyln,back_]),'chapa');A('paletas',G.merge(v_+bk),'fierro')
        hol=[];
        # frente: placa, aro, pernos, visor, tolva, chimenea, tubería y volante
        A('placa',G.merge([G.lathe([(1.02,-.02),(1.06,-.10),(1.18,-.12),(1.46,-.12),(1.50,-.08),(1.50,.30),(1.02,.30)],96)]),'fierro');S.pose('placa',(0,0,0),G.rot(-np.pi/2,0,0)@G.rot(0,0,0))
        q=np.linspace(0,2*np.pi,25)[:-1];A('pern',bolts([(1.32*np.cos(a),-.12,1.32*np.sin(a)) for a in q],(0,-1,0),.040,.035),'laton');A('aro',G.tube([[1.07*np.cos(a),-.13,1.07*np.sin(a)] for a in np.linspace(0,2*np.pi,65)],.030,12),'laton')
        A('cuerpo',G.merge([G.xf(G.box(3.3,2.6,3.2,.08,.6),(0,1.75,0))]) if False else G.merge([G.xf(G.box(.5,2.6,3.6,.06,.6),(sx*1.75,1.4,-.1)) for sx in(-1,1)]+[G.xf(G.box(4.0,2.6,.4,.06,.6),(0,1.4,1.75)),G.xf(G.box(4.0,2.6,.5,.06,.6),(0,1.4,-1.8))]),'fierro')
        A('tuberia',G.merge([G.tube([[1.85,-.05,-1.4],[1.85,-.05,.6],[1.70,-.05,1.2],[1.70,-.05,3.0]],.06,14),G.xf(G.cyl(.11,.10,20),(1.85,-.05,-.3)),G.xf(G.cyl(.11,.10,20),(1.85,-.05,.5)),G.xf(G.lathe([(.001,0),(.17,0),(.17,.05),(.15,.06),(.001,.06)],36),(-1.62,-.20,1.35),G.rot(np.pi/2,0,0)),G.tube([[-1.75+.16*np.cos(a),-.25,-.2+.16*np.sin(a)] for a in np.linspace(0,6.283,25)],.016,8)]),'laton')
        A('muro',G.xf(G.grid(20,20,lambda u,v:((u-.5)*14,3.2+0*u,(v-.5)*12)),(0,0,0)),'lad');fl=G.grid(20,20,lambda u,v:((u-.5)*14,-8+v*12,0*u-2.05));fl['uv']*=5;A('suelo',fl,'lad')
        s.beanatl=[T.atlas([T.bean_tex(kd,i,256,256) for i in range(4)],2).astype(np.float32) for kd in('green','yellow','cinn','roast')];S.mat('grano',s.beanatl[0].astype(np.uint8),.26)
        r=np.random.default_rng(5);n=1500;s.n=n;s.y=r.uniform(.85,2.5,n);s.ph=r.uniform(0,1,n);s.rr=.93-.16*r.uniform(0,1,n)**1.4;s.sp=r.uniform(.85,1.15,n);s.R0=G.rand_rot(n,r);s.ax=r.normal(size=(n,3));s.b=G.bean(16,11);s.sc=r.uniform(.060,.074,n);s.jx=r.normal(size=(n,2))*.03;s.launch=r.uniform(.42,1.12,n)
        A('granos',G.inst(s.b,np.zeros((n,3)),s.R0,s.sc,uvtile=(2,2,r.integers(0,4,n))),'grano');s.sun=(-.25,-.75,.55);s.stage=-1
    def beans(s,t):
        # arrastre por la pared (theta de -120° a lanzamiento) y caída parabólica
        T1=.62;p=((s.ph+t*.62*s.sp)%1);om=1.0;th0=-np.pi/2-.95;th1=s.launch-.10
        a=np.clip(p/T1,0,1);th=th0+(th1-th0)*a;r=s.rr;x=r*np.cos(th);z=r*np.sin(th)
        q=np.clip((p-T1)/(1-T1),0,1);xl,zl=r*np.cos(th1),r*np.sin(th1);xe,ze=r*np.cos(th0),r*np.sin(th0)
        x=np.where(q>0,xl+(xe-xl)*q,x);z=np.where(q>0,zl+(ze-zl)*q**1.75+.16*np.sin(np.pi*q),z)
        s.S.verts('granos',G.inst_v(s.b,np.c_[x+s.jx[:,0],s.y+.05*np.sin(t+s.ph*9),z+s.jx[:,1]],s.R0@G.axis_rot(s.ax,t*2.+p*7),s.sc))
    def setstage(s,q):
        if abs(q-s.stage)<.004:return
        s.stage=q;a=np.clip(q,0,.9999)*3;i=int(a);f=a-i;s.S.image('grano',(s.beanatl[i]*(1-f)+s.beanatl[i+1]*f).astype(np.uint8))
    def frame(s,t,k):
        S=s.S;RR=G.rot(0,-t*1.1*1.,0)
        for n in('tambor','paletas'):S.pose(n,(0,0,0),RR)
        s.beans(t)
        if s.mode=='in':
            s.setstage(0.);eye=path(k,(0,(-1.1,-5.6,.55)),(.42,(-.35,-2.7,.25)),(.75,(.0,-.55,.12)),(1,(.05,.15,.05)));tg=path(k,(0,(0,0,.05)),(.6,(0,1.5,-.10)),(1,(-.05,2.2,-.32)));fd=path(k,(0,5.),(.45,3.),(1,1.6))
        else:
            s.setstage(float(ss(43.05,44.95,t)));eye=path(k,(0,(.30,.02,.18)),(1,(-.30,.50,.02)));tg=path(k,(0,(-.12,2.2,-.34)),(1,(.10,2.3,-.30)));fd=1.45
        fl=1+.05*np.sin(t*13)+.04*np.sin(t*23)
        an=dict(verde=(-.10,1.45,-.62),tost=(-.1,1.5,-.6))
        return dict(s.cam(eye+hand(t,.012),tg,50 if s.mode=='in' else 54,.05*np.sin(t*.8),near=.03),dynsm=((0,1.0,0),3.4) if False else None,anchors=an,look=dict(sun=(-.30,-.80,.42),sunc=tuple(np.array((2.6,1.95,1.30))*fl),amb=(.34,.30,.28),ground=tuple(np.array((.75,.32,.10))*fl),sky=sky((.55,.30,.14),(.16,.12,.12),(1.1,.6,.25),0),ao=.16,focus=float(fd),apert=9,maxc=18,rays=0.,bump=.35,fog=[.10,-1.,2.2,.20,.13,.10,.9,.5,.24,1.5,.16,.8],vig=.55))
class Crack(Scene):
    """un grano se abre en cámara lenta"""
    aa='8'
    def build(s,S):
        s.S=S;common(S);s.beanatl=[T.bean_tex(k,7,512,512).astype(np.float32) for k in('cinn','roast')];S.mat('grano',s.beanatl[0].astype(np.uint8),.30);S.mat('g2',T.atlas([T.bean_tex('roast',i) for i in range(4)],2),.30);S.mat('int',(.60,.49,.34),.05)
        s.b0=G.bean(120,80);r=np.random.default_rng(9);n=420;q=r.uniform(-1,1,(n,2))*[7.5,1];y=-2.5+15*r.uniform(0,1,n);S.add('cama',G.inst(G.bean(22,14),np.c_[q[:,0]*(1+.05*y),y,-1.05-r.uniform(0,.5,n)],G.rand_rot(n,r),r.uniform(.95,1.15,n),uvtile=(2,2,r.integers(0,4,n))),'g2')
        n=46;S.add('aire',G.inst(G.bean(22,14),np.c_[r.uniform(-6,6,n),r.uniform(3,13,n),r.uniform(0,11,n)],G.rand_rot(n,r),1.,uvtile=(2,2,r.integers(0,4,n))),'g2')
        S.add('heroe',s.b0,'grano');S.add('hilo',G.grid(60,6,lambda u,v:((u-.5)*1.02,(v-.5)*.062*np.sin(np.pi*u)**.6+.035*np.sin((u-.5)*1.02*7),.16+.006*np.sin(u*26+v*5)*np.sin(v*7+u*9)-.03*np.cos((v-.5)*3))),'int');s.nc=60;s.cd=r.normal(size=(s.nc,3));s.cd/=np.linalg.norm(s.cd,axis=1)[:,None];s.cd[:,1]=-abs(s.cd[:,1]);s.cs=r.uniform(.006,.022,s.nc);s.cx0=np.c_[r.uniform(-.85,.85,s.nc),np.zeros((s.nc,2))];s.cb=G.lathe([(.001,-1),(.8,-.3),(.9,.4),(.001,1)],5);S.add('chisp',G.inst(s.cb,np.zeros((s.nc,3)),G.rand_rot(s.nc,r),s.cs),'int');s.cR=G.rand_rot(s.nc,r);s.stage=-1
    def frame(s,t,k):
        S=s.S;o=ss(45.05,45.55,t);q=max(0,t-45.10);v=s.b0['v'].copy();c=np.array([0,0,.12])
        # surco que se abre + crecimiento
        d_=v[:,1]-.035*np.sin(v[:,0]*7);w=(1-ss(-.02,.20,v[:,2]))*np.clip(1.12-(v[:,0]/.60)**2,0,1)
        v[:,2]+=.17*o*np.exp(-(d_/.055)**2)*w;v[:,1]+=.075*o*np.tanh(d_/.028)*w;v[:,2]+=.010*o*np.sin(v[:,0]*23+v[:,1]*11)*np.sin(v[:,1]*19);v=(v-c)*(1+.20*o)
        jit=.03*np.exp(-q*5)*np.sin(q*60)*(q>0);R=G.rot(0,0,.25+.25*(t-44.8))@G.rot(1.35+.12*np.sin(t),0,0);R=G.rot(-.18+.1*np.sin(t*1.3),.35,.0)@G.rot(-np.pi/2+.0,0,0)@G.rot(0,0,.12*(t-45.5));vv=v@R.T
        S.verts('heroe',vv*2.0+np.array([jit,0,1.25+.10*np.sin(t*1.6)]))
        if not hasattr(s,'h0'):
            s.h0=np.empty(len(S.objs['hilo'].data.vertices)*3,np.float32);S.objs['hilo'].data.vertices.foreach_get('co',s.h0);s.h0=s.h0.reshape(-1,3).copy()
        S.show('hilo',o>.05);S.verts('hilo',((s.h0-c)*(1+.2*o)*[1,.5+1.0*o,1])@R.T*2.0+np.array([jit,0,1.25+.10*np.sin(t*1.6)]))
        a=ss(44.8,45.7,t);i=float(a);
        if abs(i-s.stage)>.01:s.stage=i;S.image('grano',(s.beanatl[0]*(1-i)+s.beanatl[1]*i).astype(np.uint8))
        d=1.9*(1-np.exp(-q*1.5));P=np.array([0,-.42,1.27])+s.cx0*[1,1,1]+np.c_[0*s.cx0[:,:2],-.12*s.cx0[:,0]]+s.cd*d*(.5+.5*np.linspace(0,1,s.nc))[:,None]-np.array([0,0,1])*(.9*q*q);S.verts('chisp',G.inst_v(s.cb,P,s.cR@G.rot(t*3,t*2,0),s.cs*(1. if q>0 else 1e-4)))
        eye=path(k,(0,(1.3,-7.8,2.2)),(1,(-.7,-5.6,1.75)));fl=1+.05*np.sin(t*13)
        return dict(s.cam(eye+hand(t,.03),(0,0,1.15),38),dynsm=((0,1,.8),7),anchors=dict(tost=(.75,-.5,1.7)),puff=float(q),look=dict(sun=(-.55,-.45,.62),sunc=tuple(np.array((3.0,1.9,1.05))*fl),amb=(.34,.29,.28),ground=(.55,.26,.09),sky=sky((.17,.085,.045),(.05,.04,.045),(1.0,.55,.24),0),ao=.8,focus=float(np.linalg.norm(eye-np.array([0,-.6,1.2]))),apert=20,maxc=24,rays=.15,bump=.5,fog=[.055,-2,8,.17,.11,.085,.8,.42,.2,1.4,.05,7],vig=.5))
# ------------------------------------------------------------------ 7 sacos
def sack(seed,n=72,m=46):
    r=np.random.default_rng(seed);k=seed
    def fn(u,v):
        a=u*2*np.pi;prof=np.interp(v,[0,.03,.10,.30,.55,.75,.86,.92,.955,1.],[.02,.36,.44,.48,.465,.42,.39,.405,.425,.40]);z=np.interp(v,[0,.03,.10,.30,.55,.75,.86,.92,.955,1.],[0,0,.05,.28,.55,.80,.90,.955,.925,.86])
        sq=(np.abs(np.cos(a))**3.2+np.abs(np.sin(a))**3.2)**(-1/3.2);ca,sa=np.cos(a),np.sin(a);w=G.fbm(ca*2.2+k,sa*2.2+z*3.2,4,k)-.5;w2=G.fbm(ca*6+k,sa*6+z*2.5,3,k+5)-.5
        q=prof*(sq*.35+.65)*(1+.16*w+.07*w2)+.012*np.sin(a*9+k)*np.clip((z-.6)*3,0,1);return q*ca*1.02,q*sa*.86,z*(1+.04*w)
    a=G.grid(n,m,fn);a['uv']*=[7,4];return a
class Sacks(Scene):
    def build(s,S):
        s.S=S;common(S);S.mat('tabla',T.tint(T.acg('Planks037A'),(.31,.25,.20),.15,1.4),.12);s.la=la=LD.Land(6,400);S.mat('land6',la.texture(),.05);m=la.mesh();g0=float(la.H(0,3));m['v'][:,2]-=g0+.9;S.add('land',m,'land6');A=S.add
        pl=G.merge([G.xf(G.box(7.5,.30,.07,.01,.8),(0,y,-.035)) for y in np.arange(-6.5,2.1,.31)]);A('tarima',pl,'tabla');S.mat('yute',T.tint(T.acg('Fabric036'),(.58,.46,.30),.3,2.4),.05);S.mat('g2',T.atlas([T.bean_tex('roast',i) for i in range(4)],2),.30)
        s.X=(-1.14,0,1.14);r=np.random.default_rng(1);sk=sack(3)
        for i,x in enumerate(s.X):
            A(f'saco{i}',G.xf(sk,(x,0,0)),'yute');n=420;q=r.uniform(0,6.28,n);d=.37*np.sqrt(r.uniform(0,1,n));A(f'gr{i}',G.inst(G.bean(12,8),np.c_[x+d*np.cos(q),d*np.sin(q)*.86,.905+.10*(1-(d/.37)**2)+r.uniform(-.015,.015,n)],G.rand_rot(n,r),.046,uvtile=(2,2,r.integers(0,4,n))),'g2')
        n=60;A('sueltos',G.inst(G.bean(14,9),np.c_[r.uniform(-2.2,2.2,n),r.uniform(-4.2,-.6,n),np.full(n,.02)],np.stack([G.rot(np.pi*r.integers(0,2),0,q) for q in r.uniform(0,6.28,n)]),.046,uvtile=(2,2,r.integers(0,4,n))),'g2')
        LD.plantation(S,type('L',(),dict(H=lambda q,a,b:la.H(a,b)-g0-.9))(),6,rows=(5,110),near=9,mid=26);trees(S,type('L',(),dict(H=lambda q,a,b:float(la.H(a,b))-g0-.9))(),[(-13,34),(15,42),(-20,60),(24,70)],6)
        s.up=[LD.flagpole(S,c,c,h=2.55,L=.98,k=.30) for c in('co','br','hn')];s.sun=(-.48,-.10,.52)
    def frame(s,t,k):
        for i,(u,x) in enumerate(zip(s.up,s.X)):u(t*1.15+i*.33,(x-.47,.42,.02),yaw=.12,unf=1.,seed=i*1.3)
        eye=path(k,(0,(.95,-6.8,1.30)),(1,(-.40,-8.4,1.75)));tg=path(k,(0,(.06,0,1.62)),(1,(.06,0,1.86)))
        return dict(s.cam(eye+hand(t,.02),tg,45),dynsm=((0,.5,1.2),4.2),anchors={},look=dict(LOOKB,sun=s.sun,sunc=(2.7,2.0,1.3),sky=SKY_CO,ao=.13,focus=float(-eye[1]),apert=8,maxc=16,rays=.5,bump=.4,fog=FOG_CO))
