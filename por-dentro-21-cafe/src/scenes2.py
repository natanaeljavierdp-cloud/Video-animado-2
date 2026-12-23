"""Beneficio, patio, tostadora y sacos (metros)."""
import numpy as np,geo as G,tex as T,land as LD,sc_branch as B,comp as C,cv2
from scenes import *
def common(S):
    B.tex_common(S)
    S.mat('conc',T.tint(T.acg('Concrete036'),(.52,.49,.44),.6,1.2),.10);S.mat('concw',T.tint(T.acg('Concrete031'),(.40,.37,.32),.8,1.3),.38)
    S.mat('steel',T.tint(T.acg('Metal063'),(.52,.54,.56),.5,1.8),.60);S.mat('paint',T.tint(T.acg('Metal053B'),(.15,.34,.30),1.5,1.4),.30);S.mat('rust',T.acg('Metal021'),.20);S.mat('copper',T.tint(T.acg('Metal025'),(.72,.40,.22),.8,1.0),.62)
    S.mat('wood',T.tint(T.acg('Planks037A'),(.38,.28,.19),.18,1.5),.10);S.mat('dark',(.05,.045,.045),.15);S.mat('belt',(.09,.07,.055),.2)
    S.mat('wet',T.atlas([T.bean_tex('wet',i) for i in range(4)],2),.36);S.mat('parchm',T.atlas([T.bean_tex('parch',i+5) for i in range(4)],2),.14)
def bolts(P,ax,r=.018,h=.014):
    b=G.lathe([(r,0),(r,h*.7),(r*.75,h),(.001,h)],6);R=G.look_rot(np.array([ax],float))[0];R=np.stack([R[:,1],R[:,2],R[:,0]],-1);return G.merge([G.xf(b,p,R) for p in P])
def shed(S,W=7.,D=7.,H=3.4,wall=True):
    """beneficio abierto: piso, postes de madera, vigas, techo y murete"""
    fl=G.grid(40,40,lambda u,v:((u-.5)*2*W,(v-.5)*2*D,0*u));fl['uv']*=5;S.add('piso',fl,'conc')
    ps=[(-W*.52,D*.5),(W*.52,D*.5),(-W*.52,-D*.1),(W*.62,-D*.1),(0,D*.5)];S.add('postes',G.merge([G.xf(G.box(.18,.18,H,.02,1.3),(x,y,H/2)) for x,y in ps]+[G.xf(G.box(W*1.4,.16,.24,.02,1.3),(0,y,H)) for y in(D*.5,-D*.1)]+[G.xf(G.box(.10,D*1.2,.16,.02,1.3),(x,D*.15,H+.2)) for x in np.linspace(-W*.62,W*.62,8)]),'wood')
    if wall:S.add('murete',G.merge([G.xf(G.box(W*1.1,.22,.75,.02,.7),(0,D*.5,.375))]),'conc')
def garden(S,la_seed=4,y=(9,42),z=-.4,k_=.6,xr=9,seed=4):
    """cafetos reales detrás del beneficio"""
    la=type('L',(),dict(H=lambda s,x,yy:np.full(np.shape(x),z,float)))();g=G.grid(30,30,lambda u,v:((u-.5)*140,3+v*90,0*u+z));g['uv']*=30
    S.mat('tierra',(T.tint(T.acg('Ground037'),(.28,.32,.14),1.,1.2)),.05);S.add('suelo',g,'tierra');LD.plantation(S,la,seed,rows=y,k_=k_,xr=xr,near=7.5,mid=17)
LOOKB=dict(sunc=(2.9,2.1,1.3),amb=(.34,.41,.54),ground=(.20,.16,.11),sky=SKYD)
def carp_seed(n=1024,R=30):
    r=np.random.default_rng(3);im=np.full((n,n,3),(.30,.24,.13),np.float32)
    for _ in range(1500):
        x,y=r.integers(0,n,2);c=np.array([.62,.50,.28])*r.uniform(.6,1.15);an=float(r.uniform(0,180));cv2.ellipse(im,(int(x)+3,int(y)+3),(R,int(R*.68)),an,0,360,(c*.45).tolist(),-1,cv2.LINE_AA);cv2.ellipse(im,(int(x),int(y)),(R-2,int(R*.62)),an,0,360,c.tolist(),-1,cv2.LINE_AA)
    return (np.clip(cv2.GaussianBlur(im,(0,0),1.2),0,1)*255).astype(np.uint8)
def seedrand(n,s=0):return np.random.default_rng(s)
# ------------------------------------------------------------------ 3b despulpadora
class Depulper(Scene):
    def build(s,S):
        s.S=S;common(S);shed(S);garden(S)
        z=1.02;A=S.add;Rx=G.rot(0,np.pi/2,0)   # eje del tambor = X
        legs=[G.tube([[x*.42,y*.38,0],[x*.36,y*.27,.72]],.028,10) for x in(-1,1) for y in(-1,1)]+[G.xf(G.box(.86,.06,.06,.01),(0,y*.27,.72)) for y in(-1,1)]+[G.xf(G.box(.06,.60,.06,.01),(x*.36,0,.72)) for x in(-1,1)]+[G.xf(G.box(.80,.035,.035,.01),(0,y*.34,.22)) for y in(-1,1)]
        A('patas',G.merge(legs),'rust')
        # carcasa lateral + arco trasero
        side=[G.xf(G.cyl(.335,.03,48),(x,0,z),Rx) for x in(-.33,.30)];arc=G.grid(6,30,lambda u,v:((u-.5)*.60,.335*np.cos(np.pi*(.22+v*.95)),z+.335*np.sin(np.pi*(.22+v*.95))))
        A('carcasa',G.merge(side+[arc]),'paint')
        a=np.linspace(0,2*np.pi,11)[:-1];A('pernos',G.merge([bolts([(sx,.285*np.cos(q),z+.285*np.sin(q)) for q in a],(sg,0,0)) for sx,sg in((-.33,-1),(.33,1))]+[bolts([(x,-.31,.76) for x in(-.3,-.1,.1,.3)],(0,-1,0))]),'steel')
        # tambor de cobre con botones
        dr=[G.xf(G.cyl(.262,.58,48),(-.29,0,0),Rx)];kn=G.lathe([(.013,0),(.010,.010),(.001,.014)],6);P=[];Q=[]
        for i in range(18):
            for j in range(34):
                th=2*np.pi*(j+.5*(i%2))/34;P.append((-.27+.54*i/17,.262*np.cos(th),.262*np.sin(th)));Q.append((0,np.cos(th),np.sin(th)))
        R=G.look_rot(np.array(Q));R=np.stack([R[:,:,1],R[:,:,2],R[:,:,0]],-1);A('tambor',G.merge(dr+[G.inst(kn,np.array(P),R)]),'copper')
        A('eje',G.xf(G.cyl(.028,1.10,16),(-.62,0,z),Rx),'steel')
        # volante con radios y manija
        rim=G.tube([[0,.42*np.cos(q),.42*np.sin(q)] for q in np.linspace(0,2*np.pi,49)],.028,12);sp=[G.tube([[0,.05*np.cos(q),.05*np.sin(q)],[0,.41*np.cos(q),.41*np.sin(q)]],[.022,.015],10) for q in np.linspace(0,2*np.pi,7)[:-1]]
        A('volante',G.merge([rim]+sp+[G.xf(G.cyl(.065,.09,24),(-.045,0,0),Rx),G.xf(G.cyl(.016,.20,12),(0,.30,0),Rx)]),'rust');A('manija',G.xf(G.cyl(.026,.13,16),(.08,.30,0),Rx),'wood')
        # polea y correa
        A('polea',G.xf(G.lathe([(.001,0),(.12,0),(.12,.012),(.10,.03),(.12,.048),(.12,.06),(.001,.06)],32),(-.58,0,z),Rx),'steel')
        p=[[-.55,.108*np.cos(q),z+.108*np.sin(q)] for q in np.linspace(0,np.pi,14)]+[[-.55,-.07+.04*np.cos(q)*-1*-1,.30+.05*np.sin(q)] for q in np.linspace(np.pi,2*np.pi,10)];p.append(p[0]);A('correa',G.tube(p,.012,8),'belt');A('polea2',G.xf(G.cyl(.052,.05,24),(-.575,-.07,.31),Rx),'steel')
        # tolva
        def hop(u,v):
            q=u*4;c=np.array([[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]],float);x=np.interp(q,range(5),c[:,0]);y=np.interp(q,range(5),c[:,1]);w=.27+.20*v;d=.10+.30*v;return x*w,y*d+.02,z+.30+.44*v
        h=G.grid(48,8,hop);A('tolva',h,'steel');zt=z+.74;A('tolvab',G.merge([G.tube([[-.47,-.38,zt],[.47,-.38,zt],[.47,.42,zt],[-.47,.42,zt],[-.47,-.38,zt]],.016,8),bolts([(x,-.17,z+.44) for x in(-.25,-.08,.08,.25)],(0,-1,.4))]),'rust')
        # placa de pecho y canaletas de salida
        def ch(y0,z0,dy,dz,w):return G.merge([G.grid(8,10,lambda u,v:((u-.5)*w,y0+dy*v,z0+dz*v)),G.grid(2,10,lambda u,v:(-w/2+0*u,y0+dy*v,z0+dz*v+.09*u)),G.grid(2,10,lambda u,v:(w/2+0*u,y0+dy*v,z0+dz*v+.09*u))])
        A('canal1',ch(-.25,.80,-.55,-.34,.56),'steel');A('canal2',ch(.25,.80,.55,-.28,.56),'rust')
        A('balde',G.merge([G.xf(G.lathe([(.001,0),(.24,0),(.30,.40),(.315,.40),(.315,.42),(.285,.42),(.23,.02),(.001,.02)],36),(0,-1.02,0))]),'paint');
        r=np.random.default_rng(2);s.r=r;s.z=z
        n=420;s.hc=np.c_[r.uniform(-.345,.345,n),r.uniform(-.225,.255,n),z+.62+r.uniform(0,.11,n)+.05*r.normal(size=n)*0];s.hR=G.rand_rot(n,r);s.cb=G.cherry(14,9);S.add('ctolva',G.inst(s.cb,s.hc,s.hR,.027,uvtile=(4,2,r.integers(0,8,n))),'cherry')
        s.nf=130;s.fp=r.uniform(0,1,s.nf);s.fx_=r.uniform(-.22,.22,s.nf);s.fy_=r.uniform(-.16,.14,s.nf);s.fR=G.rand_rot(s.nf,r);S.add('ccae',G.inst(s.cb,np.zeros((s.nf,3)),s.fR,.027,uvtile=(4,2,r.integers(0,8,s.nf))),'cherry')
        s.ns=330;s.sp=r.uniform(0,1,s.ns);s.sx=r.uniform(-.25,.25,s.ns);s.sR=G.rand_rot(s.ns,r);s.bb=G.bean(12,8);S.add('sem',G.inst(s.bb,np.zeros((s.ns,3)),s.sR,.026,uvtile=(2,2,r.integers(0,4,s.ns))),'wet')
        n=300;q=r.uniform(0,6.28,n);d=.26*np.sqrt(r.uniform(0,1,n));S.add('sbal',G.inst(s.bb,np.c_[d*np.cos(q),-1.02+d*np.sin(q),.33+.07*(1-d/.26)+r.uniform(-.02,.02,n)],G.rand_rot(n,r),.028,uvtile=(2,2,r.integers(0,4,n))),'wet')
        s.nk=110;s.kp=r.uniform(0,1,s.nk);s.kx=r.uniform(-.25,.25,s.nk);s.kR=G.rand_rot(s.nk,r);a_,b_=shell(ell(.76,.73,.86),ell(.70,.67,.80),14,5);s.kb=G.merge([a_,b_]);S.add('casc',G.inst(s.kb,np.zeros((s.nk,3)),s.kR,.027,uvtile=(4,2,r.integers(0,8,s.nk))),'cherry')
        s.sun=(-.62,-.42,.66)
    def frame(s,t,k):
        S=s.S;w=t*5.2;R=G.rot(-w,0,0);S.pose('tambor',(0,0,s.z),R);S.pose('volante',(.47,0,s.z),R);S.pose('manija',(.47,0,s.z),R)
        j=np.sin(t*40+np.arange(len(s.hc)))*.0025;c=s.hc.copy();c[:,2]+=j-.03*k;S.verts('ctolva',G.inst_v(s.cb,c,s.hR,.027))
        p=(s.fp+t*.9)%1;z=s.z+1.55-1.0*p-.0*p;S.verts('ccae',G.inst_v(s.cb,np.c_[s.fx_*(1-.3*p),s.fy_,s.z+1.75-1.12*p**1.6],s.fR@G.rot(t*3,t*2,0),.027))
        p=(s.sp+t*.75)%1;a=np.clip(p/.7,0,1);b=np.clip((p-.7)/.3,0,1);y=-.27-.55*a-.18*b;zz=.835-.34*a-.16*b*b+.012*np.abs(np.sin(p*25+s.sx*30));S.verts('sem',G.inst_v(s.bb,np.c_[s.sx*(1-.35*b),y,zz],s.sR@G.rot(t*5,0,t*2),.026))
        p=(s.kp+t*.7)%1;a=np.clip(p/.7,0,1);b=np.clip((p-.7)/.3,0,1);S.verts('casc',G.inst_v(s.kb,np.c_[s.kx,.27+.55*a+.2*b,.83-.28*a-.5*b*b],s.kR@G.rot(t*4,0,t),.027))
        eye=path(k,(0,(1.75,-2.0,2.35)),(.55,(1.05,-2.15,1.75)),(1,(.15,-2.35,1.10)));tg=path(k,(0,(0,0,1.45)),(.55,(0,-.05,1.20)),(1,(0,-.45,.75)))
        return dict(s.cam(eye+hand(t,.012),tg,46,.02),dynsm=((0,.6,.9),2.6),anchors=dict(despulpado=(-.33,-.15,1.25)),look=dict(LOOKB,sun=s.sun,ao=.16,focus=float(np.linalg.norm(eye-np.array([0,-.3,1.1]))),apert=9,maxc=20,rays=.7,bump=.3,fog=[.03,0,3,.36,.42,.52,1.1,.8,.5,1.,.10,2.5],bk=('plant',0,60,1.0)))
# ------------------------------------------------------------------ 3c tanque
def water(nx,ny,x0,x1,y0,y1,z,t,amp=.006,fl=(0,1),sc=1.,uvn=1):
    def fn(u,v):
        x=x0+(x1-x0)*u;y=y0+(y1-y0)*v;h=0
        for i,(a,b,f,q) in enumerate([(7,3,2.1,1.),(-5,9,2.7,.8),(13,-6,3.6,.5),(4,17,4.4,.4),(-21,11,5.2,.25),(29,23,6.6,.14)]):h=h+q*np.sin((a*(x-fl[0]*t)+b*(y-fl[1]*t))*sc+f*t*.6+i)
        return x,y,z+amp*h
    return G.grid(nx,ny,fn)
class Tank(Scene):
    def build(s,S):
        s.S=S;common(S);shed(S);garden(S);A=S.add;L,W,H,th=2.6,2.2,.95,.16;s.H=H
        A('tanque',G.merge([G.xf(G.box(L,th,H,.03,.8),(0,-W/2,H/2)),G.xf(G.box(L,th,H,.03,.8),(0,W/2,H/2)),G.xf(G.box(th,W,H,.03,.8),(-L/2,0,H/2)),G.xf(G.box(th,W,H,.03,.8),(L/2,0,H/2))]),'conc')
        A('tubo',G.merge([G.tube([[-1.9,1.3,1.75],[-1.0,.9,1.70],[-.62,.72,1.62],[-.55,.69,1.50]],.055,16)]),'rust');A('compuerta',G.merge([G.xf(G.box(.40,.05,.55,.01,1),(.6,-W/2-.09,.52)),G.xf(G.box(.05,.07,.8,.01,1),(.38,-W/2-.09,.6)),G.xf(G.box(.05,.07,.8,.01,1),(.82,-W/2-.09,.6))]),'wood');A('volantin',G.merge([G.xf(G.tube([[.13*np.cos(q),.13*np.sin(q),0] for q in np.linspace(0,6.283,25)],.012,8),(.6,-W/2-.09,1.12)),G.xf(G.cyl(.014,.35,10),(.6,-W/2-.09,.78))]),'steel')
        A('pala',G.merge([G.tube([[.9,.3,.75],[1.25,1.0,2.0]],.022,10)]),'wood')
        S.mat('fondo',carp_seed(),.2);r=np.random.default_rng(3);n=3000;s.n=n;s.P=np.c_[r.uniform(-1.18,1.18,n),r.uniform(-.98,.98,n),H-.155+r.uniform(-.045,.02,n)];s.P[:,2]+=.028*(G.fbm(s.P[:,0]*2.4+4,s.P[:,1]*2.4,3,2)*2-1);s.R=G.rand_rot(n,r);s.b=G.bean(10,7);A('sem',G.inst(s.b,s.P,s.R,.040,uvtile=(2,2,r.integers(0,4,n))),'wet');A('fondo',G.grid(2,2,lambda u,v:((u-.5)*2.4,(v-.5)*2,0*u+H-.21)),'fondo')
        s.nb=170;s.bp=r.uniform(0,1,s.nb);s.bx=np.c_[r.uniform(-1.1,1.1,s.nb),r.uniform(-.9,.9,s.nb)];s.bs=r.uniform(.006,.020,s.nb);s.bu=G.lathe([(np.sin(a)*1.,np.cos(a)*-1) for a in np.linspace(.01,3.13,7)],10);S.mat('agua',(.42,.40,.26),.40);A('burb',G.inst(s.bu,np.zeros((s.nb,3)),np.stack([np.eye(3)]*s.nb),s.bs),'agua');A('agua',water(110,90,-1.2,1.2,-1.0,1.0,H-.115,0),'agua')
        s.nd=70;s.dp=r.uniform(0,1,s.nd);s.do=r.normal(size=(s.nd,2))*.022;A('chor',G.inst(s.bu,np.zeros((s.nd,3)),np.stack([np.eye(3)]*s.nd),.02),'agua');s.sun=(.45,.55,.62)
    def frame(s,t,k):
        S=s.S;H=s.H;P=s.P.copy();P[:,2]+=.007*np.sin(t*2+P[:,0]*6+P[:,1]*4);S.verts('sem',G.inst_v(s.b,P,s.R,.040));S.verts('agua',water(110,90,-1.2,1.2,-1.0,1.0,H-.115,t,.0036,(.05,.1),1.5)['v'])
        p=(s.bp+t*.55)%1;S.verts('burb',G.inst_v(s.bu,np.c_[s.bx,np.full(s.nb,H-.112)],np.stack([np.eye(3)]*s.nb),s.bs*np.sin(np.pi*np.clip(p*1.05,0,1))**.5+1e-4))
        p=(s.dp+t*2.1)%1;S.verts('chor',G.inst_v(s.bu,np.c_[-.55+s.do[:,0]+.10*p,.69+s.do[:,1]-.12*p,1.50-.66*p**1.7],np.stack([np.eye(3)]*s.nd),np.c_[np.full(s.nd,.022),np.full(s.nd,.022),.03+.05*p]))
        eye=path(k,(0,(-1.0,-2.5,2.15)),(1,(.55,-1.75,1.68)));tg=path(k,(0,(0,.0,.85)),(1,(.1,.05,.82)))
        return dict(s.cam(eye+hand(t,.012),tg,46),dynsm=((0,0,.7),2.6),over=[(['agua','burb','chor'],dict(a=.10,fr=.75,tint=(.88,.86,.66),refr=14.,hl=.75))],anchors=dict(ferm=(.25,-.35,H-.1)),look=dict(LOOKB,sun=s.sun,ao=.09,focus=float(np.linalg.norm(eye-np.array([.1,-.3,.85]))),apert=9,maxc=18,rays=.75,bump=.3,wet=.25,fog=[.05,0,2.5,.40,.46,.54,1.15,.85,.55,1.2,.12,2.2],bk=('plant',80,40,1.0)))
# ------------------------------------------------------------------ 3d canales de lavado
class Channel(Scene):
    def __init__(s,mode='co'):s.mode=mode
    def build(s,S):
        s.S=S;common(S);garden(S,y=(9,42) if s.mode=='co' else (7,38),seed=4 if s.mode=='co' else 11);A=S.add;fl=G.grid(20,40,lambda u,v:((u-.5)*9,-4+v*12.5,0*u-.02));fl['uv']*=[3,4];A('piso',fl,'conc')
        s.ch=[-.95,0.,.95];s.w=.60;m=[]
        for x in(-1.425,-.475,.475,1.425):m.append(G.xf(G.box(.34 if abs(x)<1 else .30,12.,.34,.03,.8),(x,2.0,.17)))
        A('muros',G.merge(m),'concw');A('compu',G.merge([G.xf(G.box(.62,.035,.18,.008,1),(x,4.3,.24)) for x in s.ch]+[G.xf(G.box(.05,.06,.55,.008,1),(x+sx*.31,4.3,.40)) for x in s.ch for sx in(-1,1)]),'wood')
        A('rast',G.merge([G.tube([[1.52,1.2,.36],[1.9,2.6,1.35]],.017,10),G.xf(G.box(.46,.05,.10,.01,1),(1.50,1.14,.39),G.rot(0,0,.2))]),'wood')
        r=np.random.default_rng(6);n=3600;s.n=n;s.c=r.choice(3,n,p=[.2,.6,.2]);s.u=r.uniform(-.27,.27,n);s.p=r.uniform(0,1,n);s.v=r.uniform(.85,1.15,n)*(1-.6*(s.u/.3)**2);s.d=r.uniform(0,1,n)**2;s.R=G.rand_rot(n,r);s.b=G.bean(10,7);s.sc=r.uniform(.036,.045,n)
        A('sem',G.inst(s.b,np.zeros((n,3)),s.R,s.sc,uvtile=(2,2,r.integers(0,4,n))),'wet');S.mat('agua',(.20,.36,.40),.41)
        A('agua',G.merge([water(30,300,x-.31,x+.31,-3.6,7.6,.215,0) for x in s.ch]),'agua')
        s.nd=260;s.dp=r.uniform(0,1,s.nd);s.dx=r.uniform(-.28,.28,s.nd);s.dc=r.integers(0,3,s.nd);s.dv=r.uniform(.3,1,(s.nd,3));s.bu=G.lathe([(np.sin(a),-np.cos(a)) for a in np.linspace(.01,3.13,6)],8);A('gotas',G.inst(s.bu,np.zeros((s.nd,3)),np.stack([np.eye(3)]*s.nd),.01),'agua')
        s.sun=(-.40,.72,.46) if s.mode=='co' else (.5,.62,.58)
    def frame(s,t,k):
        S=s.S;V=.95;y=7.4-((s.p*11+t*V*s.v)%11);x=np.array(s.ch)[s.c]+s.u+.02*np.sin(t*2+s.p*40);z=.20-.045*s.d+.007*np.sin(t*5+s.p*50)
        S.verts('sem',G.inst_v(s.b,np.c_[x,y,z],s.R@G.axis_rot(np.array([[1.,.3,0]]*s.n),t*1.6*s.v),s.sc))
        S.verts('agua',np.concatenate([water(30,300,x_-.31,x_+.31,-3.6,7.6,.215,t+i*3.,.0042,(0,-V),1.25)['v'] for i,x_ in enumerate(s.ch)]))
        p=(s.dp+t*1.6)%1;S.verts('gotas',G.inst_v(s.bu,np.c_[np.array(s.ch)[s.dc]+s.dx*(1+.1*p),4.24-p*.45*s.dv[:,1],.22+.30*s.dv[:,2]*4*p*(1-p)*.6],np.stack([np.eye(3)]*s.nd),.004+.007*s.dv[:,0]*(1-p)))
        if s.mode=='co':eye=path(k,(0,(.25,2.6,.78)),(.5,(.35,.9,.62)),(1,(.05,-1.0,.95)));tg=path(k,(0,(.0,4.4,.10)),(.5,(0,2.8,.12)),(1,(0,3.2,.30)));fov=50
        else:eye=path(k,(0,(-1.7,-.4,.62)),(1,(-1.25,.4,.55)));tg=(.35,3.2,.18);fov=48
        return dict(s.cam(eye+hand(t,.010),tg,fov,.02*np.sin(t)),dynsm=((0,2.2,.3),3.6),over=[(['agua','gotas'],dict(a=.10,fr=.85,tint=(.80,.93,.95),refr=12.,hl=1.6))],anchors=dict(lavado=(eye[0]*.3,eye[1]+1.75,.22)),look=dict(LOOKB,sun=s.sun,ao=.07,focus=float(np.linalg.norm(eye-np.array([0,eye[1]+1.7,.2]))),apert=11,maxc=13,rays=.7,bump=.3,wet=.22,clip=1.15,fog=[.022,0,2.2,.38,.46,.56,1.15,.85,.55,1.3,.07,2.5],bk=('plant',eye[0]*30,30,1.0)))
