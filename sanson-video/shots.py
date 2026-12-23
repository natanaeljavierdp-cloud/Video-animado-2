from assets2 import *
FPS=24
F1=[('Jueces 13:5',150,760,'eb-garamond-700.ttf',.5),('Sansón',430,1090,'crimson-text-700.ttf',.5)]
F2=[('Jueces 16:20',150,520,'eb-garamond-700.ttf',.5),('«No sabía',270,840,'crimson-text-700.ttf',.5),('que Jehová',270,1130,'crimson-text-700.ttf',.5),('ya se había',270,1420,'crimson-text-700.ttf',.5),('apartado',270,1710,'crimson-text-700.ttf',.5),('de él»',270,2000,'crimson-text-700.ttf',.5)]
def boom(t,t0,d):
    """time remap: freeze at t0 for d seconds, then ease back"""
    if t<t0:return t
    if t<t0+d:return t0+(t-t0)*.04
    k=t0+d*.04;r=t-t0-d;return k+r
class Shot:
    t0=t1=0;ss=1.08
    def __init__(s):s.e=Eng(s.ss);s.build(s.e)
    def frame(s,t):
        s.e.sky_t=t;c=s.cfg(t);c.setdefault('t',t);return s.e.frame(c)
# ---------- shared sets ----------
def room(e,win=True,curt=True,seed=0,bed=True):
    st=stonemat(e,'rwall',(1.,.84,.66),1.15,'Concrete012',bump=.007);fl=stonemat(e,'rfloor',(1.,.86,.70),1.35,'Rock030',bump=.012,spec=.10,gloss=18)
    v,f,u=wallblocks(9,8,.85,.62,3,(-4.5,-4.5,0),.2,4,ch=.018,out=.02);e.obj('floor',v,f,u,fl,'MAIN',smooth=False);e.obj('sub',[[-5,-5,-.03],[5,-5,-.03],[5,5,-.03],[-5,5,-.03]],[[0,1,2,3]],[[0,0],[4,0],[4,4],[0,4]],fl,'MAIN')
    v,f,u=wallblocks(9,3.6,.72,.34,-2,(-4.5,2.6,0),.35,5,hole=(5.2,6.5,1.35,2.6),ch=.022,out=.035);e.obj('wall',v,f,u,st,'BG',smooth=False)
    v,f,u=wallblocks(8,3.6,.72,.34,1,(-3.4,-4.5,0),.35,6,ch=.022,out=.035);e.obj('wallL',v,f,u,st,'BG',smooth=False)
    wd=e.mat('beam',T(e,'beam','Wood035',(.8,.65,.5),.85,1.),bump=.006)
    for i in range(5):e.obj('bm',*blocks([[-3.3+i*1.7,0,3.25]],[[.2,7,.24]],-3,.02),wd,'BG',smooth=False)
    occluder(e,'y',2.78,(-9,-1),(9,9),(.62,2.08,1.30,2.66),st)
    v,f,u=blocks([[.68,2.5,1.98],[2.02,2.5,1.98],[1.35,2.45,1.30],[1.35,2.5,2.68]],[[.12,.4,1.4],[.12,.4,1.4],[1.6,.5,.12],[1.6,.4,.14]],-2,.015);e.obj('frame',v,f,u,wd,'BG',smooth=False)
    P=[]
    for i in range(1,4):P.append(tube([[.72+i*.32,2.55,1.35],[.72+i*.32,2.55,2.6]],.022,8)[:3])
    P.append(tube([[.7,2.55,1.95],[2,2.55,1.95]],.022,8)[:3]);e.obj('bars',*join(P),wd,'BG')
    if bed:
        rg=e.mat('rug',T(e,'rug','Fabric030',(.75,.40,.28),1.5,.8,size=384),bump=.002,wrap=.2);uu,vv=uvgrid(120,60);e.obj('rug',np.stack([-1.35+2.7*uu,-.55+1.25*vv,.035+.012*nz(uu*2,vv,1.5,3)+.05*np.exp(-((vv-.97)/.05)**2)*(.5+nz(uu*3,vv,1))],-1).reshape(-1,3),grid(120,60),np.stack([uu*3,vv*1.4],-1).reshape(-1,2),rg)
        cushion(e,(-1.20,.50,.07),(.22,.20,.12),e.mat('cush',T(e,'cu','Fabric030',(.95,.75,.5),1.3,.8,size=400),bump=.002,wrap=.3))
SLEEP={'upperleg01.L':(-26,0,0),'lowerleg01.L':(48,0,0),'upperleg01.R':(-40,9,0),'lowerleg01.R':(62,0,0),'upperarm01.L':(-60,-30,0),'lowerarm01.L':(-70,0,0),'upperarm01.R':(6,-46,0),'lowerarm01.R':(-16,0,0),'spine03':(8,0,0),'neck01':(10,0,0),'head':(8,0,0)}
RS=np.array([[0,0,-1],[0,-1,0],[-1,0,0]],float)  # lying on left side, back to camera (-y)
def dustburst(p,t0,n=260,seed=2,I=1.,sp=1.,ln=0.,yaw=.35):
    r=np.random.default_rng(seed);a=r.uniform(0,6.28,n);v=r.uniform(.15,1.,n)**1.5*.9*sp;up=r.uniform(.05,.75,n)*sp;sz=r.uniform(.002,.007,n);p=np.asarray(p,float)+np.stack([(q_:=r.uniform(-1,1,n)*ln)*math.cos(yaw),q_*math.sin(yaw),0*q_],-1)
    def f(e,im,zc,t):
        dt=t-t0
        if dt<=0 or dt>4:return
        k=(1-math.exp(-dt*2.6))/2.6*2.2;P=p+np.stack([np.cos(a)*v*k,np.sin(a)*v*k,.012+up*k*np.exp(-dt*.25)-.04*dt*dt*.3],-1);P[:,2]=np.maximum(P[:,2],p[:,2]+.003);ra=min(1,dt/.22+.12);x,y,z=e.proj(P)
        # soft smoke puffs
        for i in range(0,n,5):
            if z[i]<.1 or not(-200<x[i]<W+200 and -200<y[i]<H+200):continue
            R=.10*(.4+k*1.6)/(z[i]*2*e.ty)*H;g=puff();e.sprite(im,g*np.array([1.,.70,.42],f32)*(.022*I*ra*math.exp(-dt*1.1)),x[i],y[i],R*2/256)
        for i in range(n):
            if z[i]<.05 or not(0<=x[i]<W and 0<=y[i]<H) or zc[int(y[i]),int(x[i])]<z[i]*.99:continue
            r0=max(sz[i]/(z[i]*2*e.ty)*H,.6);c=min(float(e.coc(z[i])),24);rr=math.hypot(r0,c)+.5;cv2.circle(im,(int(x[i]),int(y[i])),max(1,int(rr)),[float(q*I*.16*ra*math.exp(-dt*.9)*min(1,r0*r0/(rr*rr)*2.2)+im[int(y[i]),int(x[i]),k_]) for k_,q in enumerate((1.,.66,.34))],-1,cv2.LINE_AA)
    return f
_p=[None]
def puff():
    if _p[0] is None:
        y,x=np.mgrid[:256,:256];d=np.hypot(x-127.5,y-127.5)/128;_p[0]=(np.clip(1-d,0,1)**1.6*np.clip(NOI[:256,:256]*2.2-.5,0,1.4))[...,None].astype(f32)*np.ones(3,f32)
    return _p[0]
def leave_wisps(p,t0,t1,n=150,seed=5,I=1.,h=1.6,w=.9,d=.5):
    """golden motes leaving Samson, rising"""
    r=np.random.default_rng(seed);o=r.random((n,3));b=t0+r.random(n)*(t1-t0);sp=r.uniform(.25,.6,n);ph=r.random(n)*6.28;p=np.asarray(p,float)
    def f(e,im,zc,t):
        a=t-b;ok=(a>0)&(a<3.2);P=p+np.stack([(o[:,0]-.5)*2*w+.10*np.sin(a*2+ph),(o[:,1]-.5)*d+.06*np.cos(a*1.7+ph),o[:,2]*.25+sp*a+.12*a*a],-1);x,y,z=e.proj(P)
        for i in np.nonzero(ok&(z>.1)&(x>0)&(x<W)&(y>0)&(y<H))[0]:
            k=math.sin(min(a[i]/3.2,1)*math.pi)**.7*I;r0=.005/(z[i]*2*e.ty)*H;c=min(float(e.coc(z[i])),20);R=math.hypot(r0,c)+.8;e.sprite(im,glow_spr()*GOLD.astype(f32)*(k*2.6*min(1,(r0/R)**2*2+.12)),x[i],y[i],R*9/256)
    return f
MOONW=(1.35,3.6,3.3)
def roomlights(t,lamp_p,I=1.,mo=1.):
    return [point(tuple(lamp_p),FIRE,1.25*I*flick(t),.03,sh=0,vol=.5),point((1.6,6.2,5.2),MOON,62*mo,1.,sh=1,vol=.9)]
def roomsh(e,lamp_p,tgt=(0,0,.3)):
    return [dict(pos=tuple(lamp_p),target=tgt,size=1.5,res=1280,bias=.02,soft=5,nbias=.012),e._moon]
def moonmap(e):e._moon=e.shadowmap((1.6,6.2,5.2),(.55,-.2,0),.42,res=1536,bias=.03,soft=4,nbias=.012)
# ---------- S1 hook -------------
class S01(Shot):
    t0,t1=0,5.95
    def build(s,e):
        room(e);s.A=Figure(e,'sam');s.loc=np.array([-.05,.12,.27]);s.A.br=[b for b in s.A.br if b['k']!=3];s.A.pose(SLEEP,rot=RS,loc=s.loc,floor=.04,lay=(-.5,-1,0))
        s.lp=lamp(e,(1.45,.55,.03),s=1.3);s.c=Curtain(e,(.10,2.25,.35),2.2,2.55,mat=e.mat('curt',T(e,'cu2','Fabric030',(.75,.62,.52),1.3,.8,size=512),wrap=.8,bump=.001))
        (v,f,u),(tv,tf,tu)=braid(smoothpath([(-.34,0,.0),(-.2,.02,.01),(0,0,0),(.2,-.02,.01),(.33,.0,0)],14),.026,seg=130,sides=10,cut=True,seed=3);s.b0=v;s.bo=e.obj('cut',v,f,u,hairmat(e,'haircut',rim=0,spec=.05));s.tb=tv;s.to=e.obj('cutt',tv,tf,tu,e.ids['beltsam'][0]);s.land=np.array([.38,-1.42,.03]);s.th=1.92
        cd=candle(e,(.98,-1.95,.0),.30,.05,seed=2,layer='FG');s.cd=cd
        s.du=Dust(260,(-1.8,-2.4,0),(1.8,1.8,2.2),.0035,.55);s.db=dustburst((.38,-1.42,.03),1.92,I=.9,ln=.33);s.lw=leave_wisps((-.1,.1,.35),3.6,6.4,I=1.,w=.85,d=.4);s.sm=None
    def cut(s,t):
        th=s.th;z=.03
        if t<th:
            k=t/th;z=.03+1.15*(1-k**1.7);ang=-1.25+1.25*k**1.2;yaw=.9*(1-k)+.35;bend=.10*math.sin(k*5+.5)
        else:
            d=t-th;z=.03+.085*abs(math.sin(min(d*4.2,math.pi)))*math.exp(-d*2.2);ang=.10*math.sin(min(d*8.4,6.28))*math.exp(-d*3);yaw=.35+.10*(1-math.exp(-d*3));bend=.10*math.sin(5.5)*math.exp(-d*5)
        def g(V):
            V=V.copy();c=bend*((V[:,0]/.34)**2-.4);V[:,2]+=c
            if t>=th:V[:,2]=np.maximum(V[:,2],-.026)
            return V@np.array(Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(ang,3,'Y')@Matrix.Rotation((1-min(t/th,1))*2.2,3,'X')).T+s.land+[0,0,z-.0]
        s.e.co(s.bo,g(s.b0));s.e.co(s.to,g(s.tb))
    def cfg(s,t):
        e=s.e;w=boom(t,4.30,.42);s.cut(w);s.c.upd(w)
        if not hasattr(e,'_moon'):moonmap(e)
        a=ss(0,2.3,t);b=ss(2.35,4.5,t);o=lerp(lerp((1.10,-3.05,.62),(.80,-2.72,.30),a),(-2.55-.25*ss(4.2,6.2,t),-2.05,1.75+.2*ss(4.2,6.2,t)),b);tg=lerp(lerp((.30,-1.35,.52),(.30,-1.3,.20),a),(-.52,.02,.26),b)
        au=1.0*(1-.45*ss(3.9,5.9,w));f=np.linalg.norm(o-(lerp(s.land+[0,0,.12],(-.1,0,.35),ss(2.7,3.9,t))))
        return dict(cam=(o,tg,.05*math.sin(t*.5),lerp(40,51,b)),focus=f,ap=.013*(1-b)+.009*b,lights=roomlights(t,s.lp)+[point((-1.4,-2.0,1.7),MOON,.55),point(tuple(s.cd),FIRE,.22*flick(t,2),.02),point((-.15,-2.0,.75),FIRE,.42*(1-b),.05),point((.7,-.9,.7),GOLD,.30*(1-b),.05)],shadows=roomsh(e,s.lp),up=(.020,.028,.05),dn=(.02,.014,.009),aura=(*GOLD,au),vol=dict(d=.055,zmax=7),flames=[(s.lp,.13,1),(s.cd,.13,1)],parts=[s.du,lambda *q:s.db(*q[:3],w),lambda *q:s.lw(*q[:3],w)],expo=1.35)
# ---------- bible sets ----------
def bibleset(e,L=None,R=None,tag='',candles=True,rolls=True):
    table(e,0,rot=8);b=Bible(e,L,R,loc=(0,0,0),rotz=0,tag=tag);fl=[]
    if candles:
        for i,(p,h,r) in enumerate((((-1.55,1.05,0),.95,.11),((-1.98,.35,0),.55,.12),((1.72,1.30,0),.72,.10),((1.35,1.85,0),1.15,.10),((-.7,2.1,0),.62,.11))):fl.append(candle(e,p,h,r,seed=i))
    if rolls:
        pm=e.mat('roll',T(e,'roll','Paper005',(1.,.92,.78),.9,1.2,relief=1.2),bump=.003,wrap=.25)
        for i,(p,a,l,r) in enumerate((((1.75,.15,.13),70,1.5,.11),((1.98,.30,.10),82,1.3,.09),((-1.9,-1.0,.10),20,1.2,.09))):
            t=np.linspace(0,1,40);v,f,u,_=tube(np.stack([np.linspace(-l/2,l/2,40),0*t,0*t],-1),r*(1+.03*np.sin(t*30))*(1+.02*np.sin(t*7)),28);k=np.tile(np.linspace(0,1,29),40);v[:,1:]*=(1+.16*k)[:,None];v2=v@eul((0,0,a)).T+np.asarray(p);e.obj('roll',v2,f,u*[2,1.2],pm)
            for sg in(-1,1):
                sp=np.linspace(0,1,90);q=np.stack([np.full(90,sg*l/2*.99),np.cos(sp*25)*r*(1-sp*.9),np.sin(sp*25)*r*(1-sp*.9)],-1);v,f,u,_=tube(q,.007,5);e.obj('sp',v@eul((0,0,a)).T+np.asarray(p),f,u*[1,3],pm)
        lea=e.ids['blea'][0]
        for i,(z,s_) in enumerate(((.10,1.),(.30,.92))):
            v,f,u=blocks([[-.15,2.75,z]],[[1.7*s_,1.15*s_,.19]],-2,.03);e.obj('bk',v@eul((0,0,6-14*i)).T,f,u,lea,'BG',smooth=False)
    st=stonemat(e,'bwall',(.9,.8,.7),.9,'Concrete012',bump=.01);v,f,u=wallblocks(12,7,1.3,.7,-2,(-6,5.2,-.5),.4,7,ch=.05,out=.08,uvs=.3);e.obj('bwall',v,f,u,st,'BG',smooth=False);return b,fl
def candlelights(t,fl,I=1.,sh0=True):
    return [point(tuple(p+[0,0,.09]),FIRE,(.95 if i<2 else .6)*I*flick(t,i*2),.06,sh=0 if(i==0 and sh0) else -1,vol=.35) for i,p in enumerate(fl)]
def bcfg(t,cam,fl,I=1.,extra=(),**k):
    sh=[dict(static=k.pop('stat',1),pos=tuple(fl[0]+[0,0,.09]),target=(0,0,0),size=1.6,res=1536,bias=.012,soft=5,nbias=.012)]
    d=dict(cam=cam,ap=.016,lights=candlelights(t,fl,I)+[point((.6,-3.2,3.2),MOON,2.4),point((3,3,4),MOON,6.)]+list(extra),shadows=sh,up=(.022,.030,.055),dn=(.02,.014,.01),vol=dict(d=.04,zmax=8),flames=[(p,.30,1.*I) for p in fl],expo=1.15,aorad=.10);d.update(k);return d
class S03(Shot):
    t0,t1=5.95,8.6
    def build(s,e):
        s.b,s.fl=bibleset(e,None,page_art(21,F1),'a');s.b.glow('R');s.du=Dust(170,(-1.6,-1.6,.05),(1.6,1.6,1.7),.004,.55);s.fg=candle(e,(-.35,-1.55,0),.60,.10,seed=9,layer='FG');s.k=-1
    def cfg(s,t):
        k=ss(5.7,8.7,t);p1=ss(6.35,7.1,t);p2=ss(6.75,7.7,t);s.b.reveal('R',0,rows=[(600,860,p2),(860,1400,p1)],I=1.)
        o=lerp((-1.25,-2.9,1.75),(.42,-1.02,1.42),k)+np.array([.25*math.sin(k*3.1),0,0]);tg=lerp((.1,.15,.1),(.52,.17,.17),ss(5.7,7.6,t));s.du.k=1+1.5*(1-ss(6.,7.2,t))
        return bcfg(t,(o,tg,.10*(1-k),lerp(46,40,k)),s.fl,em=1.15*(1+.06*math.sin(t*5)),flames=[(p,.30,1.) for p in s.fl]+[(s.fg,.30,1.)],parts=[s.du],extra=[point(tuple(s.b.at('R',.5,.62,.25)),GOLD,.10*p1,.05)])
def parchset(e,cite=False):
    table(e,0,rot=-6);P=Parchment(e,1.5,2.25,rough=1.2);b2,fl=None,[]
    for i,(p,h,r) in enumerate((((-1.15,1.02,0),.62,.10),((1.22,1.25,0),.95,.11),((1.35,.55,0),.42,.10),((-.95,1.75,0),1.1,.10))):fl.append(candle(e,p,h,r,seed=i+4))
    P.o.location=(0,0,.075)
    for n,y in(('cup',.17),('tomb',.45),('braid',.775)):P.put(n,cv2.resize(sym(n),(560,560)),.5,y)
    P.text('c149','Jueces 14:9',104,.5,.594)
    st=stonemat(e,'bwall',(.9,.8,.7),.9,'Concrete012',bump=.01);v,f,u=wallblocks(12,7,1.3,.7,-2,(-6,5.2,-.5),.4,7,ch=.05,out=.08,uvs=.3);e.obj('bwall',v,f,u,st,'BG',smooth=False)
    # iron nails + feather-like quill and ink pot
    v,f,u=lathe([(0,0),(.10,0),(.12,.03),(.12,.11),(.07,.15),(.07,.18),(.085,.19),(.06,.19),(.055,.15),(0,.13)],36,uvs=(2,4));e.obj('pot',v+[1.02,-.55,0],f,u,e.mat('clay',T(e,'clay','Ground054',(1.,.62,.42),.95,1.),spec=.2,bump=.004))
    return P,fl
def parchY(c):return (.5-c)*2.25
class S04(Shot):
    t0,t1=8.6,14.85
    def build(s,e):
        s.P,s.fl=parchset(e);s.du=Dust(150,(-1.4,-1.7,.05),(1.4,1.7,1.5),.004,.5);s.fg=candle(e,(-.98,-.62,0),.42,.09,seed=12,layer='FG')
    def cfg(s,t):
        c,b,a=ss(10.55,11.45,t),ss(11.7,12.6,t),ss(12.9,13.9,t);s.P.ink({'cup':(c,0),'tomb':(b,0),'braid':(a,0)})
        ky=[(8.4,(-.9,-1.9,1.75),(.0,.35,.1),50),(10.3,(-.30,-.35,1.28),(.02,.62,.1),44),(11.3,(.05,-.28,1.05),(.0,.72,.1),44),(12.2,(.28,-.85,1.00),(.0,.12,.1),44),(13.4,(-.12,-1.42,1.02),(.0,-.50,.1),44),(14.95,(.15,-1.75,2.05),(.0,.0,.1),52)];o,tg,fv=keys(ky,t)
        return bcfg(t,(o,tg,.05*math.sin(t*.7),fv),s.fl,parts=[s.du],flames=[(p,.30,1.) for p in s.fl]+[(s.fg,.30,1.)],ap=.018,extra=[point((.1,-1.0,1.5),FIRE,.35*flick(t,5),.1)])
def keys(ky,t):
    T_=[k[0] for k in ky];from scipy.interpolate import PchipInterpolator as PI
    t=min(max(t,T_[0]),T_[-1]);A=np.array([[*k[1],*k[2],k[3]] for k in ky],float);q=PI(T_,A)(t);return q[:3],q[3:6],float(q[6])
def hills(X,Y):
    return .9*nz(X*.030,Y*.030,1.,2)*np.clip((Y+2)*.12,0,1)*4+np.clip(Y-9,0,60)**1.25*.055*(1+1.2*nz(X*.02,Y*.012,1.,6))+.05*nz(X*.5,Y*.5,1.,4)
class S05(Shot):
    """page rises and becomes hills and vineyards"""
    t0,t1=14.85,16.05
    def build(s,e):
        s.b,s.fl=bibleset(e,None,None,'c');s.du=Dust(150,(-1.2,-1.,.1),(1.2,1.2,1.4),.004,.5)
        n=150;u,v=uvgrid(n,n);s.u,s.v=u,v;s.X=(u-.5)*1.84;s.Y=(v-.5)*1.36;R=np.sqrt((s.X/.92)**2+(s.Y/.68)**2);s.w=np.clip(1.25-R*1.12,0,1)**.8
        s.hh=(.62*np.clip(nz(s.X*.55,s.Y*.55,1.,12)*2+.42,0,1.2)+.10*nz(s.X*2.5,s.Y*2.5,1,3)+.40*np.clip(s.Y+.15,0,1))*s.w
        q_=lambda a:np.tile(cv2.resize(a,(256,256),interpolation=cv2.INTER_AREA),(4,4,1));g=q_(ctex('Ground054',(1.,.82,.55),.95,1.));g2=q_(ctex('Grass004',(.95,.95,.5),1.15,.9));k=np.clip(fbm(1024,1024,5,6,3)*4-1.6,0,1)[...,None];s.gr=g*(1-k)+g2*k
        L=page_art(12)[0];R_=page_art(11)[0];s.pg=cv2.resize(np.concatenate([L,R_],1),(1024,1024),interpolation=cv2.INTER_AREA)[40:-40,40:-40];s.pg=cv2.resize(s.pg,(1024,1024));s.n=fbm(1024,1024,8,6,9);yy,xx=np.mgrid[0:1024,0:1024]/1023.-.5;s.r=np.sqrt(xx**2+yy**2).astype(f32)
        s.im=e.img('mor',s.pg);s.o=e.obj('mor',np.stack([s.X,s.Y,0*u],-1).reshape(-1,3),grid(n,n),np.stack([u,v],-1).reshape(-1,2),e.mat('mor',s.im,bump=.004,wrap=.3))
        s.vs=[];rr=np.random.default_rng(2);base=vine(e,1,grapes=False)
        for i in range(11):
            for j in range(14):
                x=-.76+j*.115+(i%2)*.03;y=-.50+i*.092
                if abs(x)<.05:continue
                if len(s.vs)==0:o=base
                else:o=[e.inst(q,shadow=False) for q in base]
                s.vs.append((o,x,y,rr.uniform(.8,1.2)))
        s.cy=[];m=e.mat('cyp',e.img('cyp',np.clip(np.array([.10,.19,.07])*(.3+1.4*fbm(128,128,20,3,1)[...,None]),0,1).astype(f32)),bump=.01,wrap=.3)
        for k,(x,y,h) in enumerate(((.30,.12,.34),(.40,.20,.28),(.52,.05,.30),(.18,.30,.25))):
            v_,f,uu=lathe([(0,0),(.05,.05),(.075,.2),(.06,.55),(.03,.85),(0,1.)],24,.5,k,uvs=(6,8));s.cy.append((e.obj('cyp',v_*[h*1.6,h*1.6,h],f,uu,m),x,y))
    def cfg(s,t):
        e=s.e;k=ss(14.95,15.95,t);p=ss(14.9,15.75,t);w=np.clip((p*1.35-s.r*1.2-s.n*.35)*7,0,1)[...,None];ed=np.exp(-((w-.5)/.25)**2)*(p>0)*(p<1);e.setimg(s.im,np.clip(s.pg*(1-w)+s.gr*w+ed*np.array([.5,.3,.05],f32),0,1))
        base=pgz(np.abs(s.X))+.036;Z=base+s.hh*k;e.co(s.o,np.stack([s.X,s.Y,Z],-1).reshape(-1,3))
        f=lambda x,y:Z[int(np.clip((y/1.36+.5)*149,0,149)),int(np.clip((x/1.84+.5)*149,0,149))]
        for i,(o,x,y,q) in enumerate(s.vs):
            g=ss(15.05+.0035*i,15.5+.0035*i,t)
            for ob in o:e.xf(ob,loc=(x,y,f(x,y)-.01),scale=max(.001,.058*q*g),rot=(0,0,i*1.3))
        for i,(o,x,y) in enumerate(s.cy):e.xf(o,loc=(x,y,f(x,y)-.01),scale=max(.001,ss(15.2+.06*i,15.7+.06*i,t)))
        q=ss(14.7,16.2,t);o=lerp((.35,-2.5,1.85),(-.25,-1.45,1.02),q);tg=lerp((0,0,.15),(0.05,.35,.36),q)
        return bcfg(t,(o,tg,-.06*(1-q),lerp(46,50,q)),s.fl,parts=[s.du],extra=[point((.55,1.0,1.15),(1.,.55,.2),1.3*k,.05,vol=.6)],up=tuple(np.array([.022,.03,.055])+k*.05),aorad=.08)
def handpose():
    d={}
    for f in range(2,6):
        for j,a in((1,-28),(2,-40),(3,-30)):d[f'finger{f}-{j}.R']=(a,0,0)
    d['finger1-2.R']=(-20,0,20);return d
class S06(Shot):
    """clean lion skeleton, honeycomb and bees at golden hour"""
    t0,t1=16.05,17.75
    def build(s,e):
        gm=e.mat('gr',T(e,'gr','Ground054',(1.,.80,.52),1.05,.9,size=2048),bump=.02);terrain(e,lambda x,y:.06*nz(x*.25,y*.25,1.,3)+.02*nz(x,y,1.5,5),-5,5,-3,6,160,140,gm,uvs=.45)
        fm=e.mat('far',e.img('farg',np.clip(ctex('Grass004',(1.25,.95,.5),1.15,.8)*.5+ctex('Ground054',(1.,.75,.45),1.)*.5,0,1)),bump=.05);terrain(e,lambda x,y:hills(x,y)-.25,-60,60,5,110,200,200,fm,'BG',uvs=.12)
        lion(e,(0,.25,.0),12);s.hc=np.array([.06,.12,.17]);honeycomb(e,s.hc,s=1.0,rot=(62,8,-6));r=np.random.default_rng(1)
        P=[(x,y,.0) for x,y in zip(r.uniform(-2.6,2.6,170),r.uniform(-.9,3.2,170)) if abs(x-.1)>1.35 or not(-.35<y<.75)]+[(x,y,0) for x,y in zip(r.uniform(-1.2,1.3,26),r.uniform(.8,1.2,26))]+[(x,-.50,0) for x in r.uniform(-1.4,1.4,7)];grass(e,P,1,.24)
        grass(e,[(x,-1.55+.1*i%3,0.02) for i,x in enumerate(np.linspace(-1.1,1.2,5))],3,.24,40,'FG',name='gfg');vb=vine(e,2,'BG')
        for i in range(7):
            for j in range(9):
                p=(-14+j*2.1+(i%2)*.4,8+i*3.2,0);p=(p[0],p[1],float(hills(np.array(p[0]),np.array(p[1])))-.3)
                for q in vb:
                    o=q if i==j==0 else e.inst(q,'BG',False);e.xf(o,loc=p,rot=(0,0,r.uniform(0,.4)),scale=1.5)
        s.A=Figure(e,'sam',rim=1.);s.sk=skyfn((.38,1,.13),1,1.);r=np.random.default_rng(8);s.bee=r.random((26,6))
        s.sm=None
        vb=e.mat('bee',e.img('bee',np.array([[[.10,.06,.03]],[[.75,.50,.10]],[[.10,.06,.03]],[[.75,.50,.10]],[[.08,.05,.03]]],f32)),wrap=.3);u,v=uvgrid(10,9);S=np.stack([np.cos(u*6.283)*np.sin(v*3.1416)*.4,np.sin(u*6.283)*np.sin(v*3.1416)*.4,-np.cos(v*3.1416)],-1).reshape(-1,3)@eul((0,90,0)).T*.0085
        q=e.obj('bee',S,grid(10,9),np.stack([u,v],-1).reshape(-1,2),vb,shadow=False);s.bo=[q]+[e.inst(q,shadow=False) for _ in range(25)]
    def cfg(s,t):
        e=s.e;k=ss(16.35,17.2,t);k2=ss(17.25,17.8,t)
        ps={'upperarm01.R':(-62-6*k,-8,0),'lowerarm01.R':(-18+8*k,0,0),'wrist.R':(-10,0,0),'spine03':(16,0,0),'spine01':(12,0,0),'upperarm01.L':(-10,28,0),**handpose()};R0=eul((22,0,-62));s.A.pose(ps,rot=R0,loc=(0,0,0),blen=.55);w=s.A.bone('finger3-2.R');tgt=s.hc+np.array([-.14,-.05,.12])+np.array([-.34,-.10,.20])*(1-k)+np.array([-.10,-.05,.16])*k2
        s.A.pose(ps,rot=R0,loc=tuple(tgt-w),blen=.55)
        for i,o in enumerate(s.bo):
            b=s.bee[i];a=t*(2.2+b[0]*2.5)+b[1]*6.28;p=s.hc+np.array([math.cos(a)*(.16+.35*b[2]),math.sin(a*1.3)*.22-.05,.12+.26*b[3]+.05*math.sin(a*2.3)]);e.xf(o,loc=p,rot=(0,.3*math.sin(a),a+1.6))
        q=ss(15.9,17.9,t);o=lerp((1.75,-2.0,.85),(-.12,-1.35,.50),q);tg=lerp((.25,.3,.60),(.02,.2,.36),q)
        if not s.sm:s.sm=1
        return dict(cam=(o,tg,.04,lerp(46,38,q)),focus=np.linalg.norm(o-s.hc),ap=.014,sky=s.sk,lights=[sun((.42,1,.22),(1.,.55,.22),3.3,sh=0,vol=.10),sun((-.3,-1,.7),(.35,.45,.85),.16)],shadows=[dict(pos=(2.1,5.,1.35),target=(0,0,.1),size=2.6,ortho=True,res=1536,bias=.02,soft=2.5,nbias=.012)],up=(.16,.15,.20),dn=(.12,.075,.04),fog=dict(d=.016,start=3,col=(.85,.40,.16)),vol=dict(d=.10,zmax=9),aura=(*GOLD,.62),expo=.95,parts=[s.dust()],near=.05,lift=.6)
    def dust(s):
        if not hasattr(s,'d_'):s.d_=Dust(260,(-1.6,-1.2,0),(1.6,1.6,1.1),.004,1.2)
        return s.d_
class S07(Shot):
    t0,t1=17.75,18.95
    def build(s,e):s.P,s.fl=parchset(e);s.du=Dust(150,(-1.4,-1.7,.05),(1.4,1.7,1.5),.004,.5)
    def cfg(s,t):
        s.P.ink({'cup':(1,0),'tomb':(1,ss(17.95,18.8,t)),'braid':(1,0),'c149':(ss(17.6,18.05,t),0)});k=ss(17.5,19.1,t);o=lerp((.42,-1.15,1.32),(-.15,-.80,1.12),k)
        return bcfg(t,(o,lerp((0,.05,.1),(0,.0,.1),k),-.05+.08*k,42),s.fl,parts=[s.du],extra=[point((.1,-1.0,1.5),FIRE,.35*flick(t,5),.1)])
class S08(Shot):
    """cords snapping in slow motion in front of Samson's silhouette"""
    t0,t1=18.95,21.2
    TS=(19.35,20.0,20.62)
    def build(s,e):
        room(e,bed=False);s.A=Figure(e,'sam');s.m=ropemat(e);s.R=[];s.lp=np.array([-1.75,1.6,1.35]);lamp(e,s.lp-[.2,0,.1],s=1.3);v,f,u=blocks([[-1.95,1.6,.62]],[[.7,.5,1.24]],-2,.02);e.obj('ped',v,f,u,stonemat(e,'rwall'),smooth=False)
        for i,(z,tl) in enumerate(((1.18,.10),(.94,-.14),(1.36,-.05))):
            X=np.linspace(-.02,-1.35,40)
            for sd in(-1,1):
                x=np.linspace(0,1.3*sd,46);p=np.stack([x,np.full(46,-1.02+.05*i),z+tl*x],-1);v,f,u=rope(p,.026,9,150,8);o=e.obj('rp',v,f,u,s.m);fr=[];g=np.random.default_rng(i*2+(sd>0))
                for q in range(26):
                    d=g.normal(size=3)*[.4,1,1]*.02;fr.append(tube(smoothpath([(0,0,0),(-sd*.03,*d[1:]*.8),(-sd*g.uniform(.05,.10),*(d[1:]*2.4))],5),np.linspace(.0035,.001,5),4)[:3])
                a,b,c=join(fr);fo=e.obj('fr',a,b,c,s.m);s.R.append((i,sd,o,v,p,z,tl,fo,a))
        s.du=Dust(300,(-1.6,-2.2,.3),(1.6,1.6,2.4),.0035,.7);s.rb=[dustburst((0,-1.02+.05*i,z),s.TS[i],70,seed=i+3,I=.16,sp=.7,ln=.30,yaw=0) for i,z in enumerate((1.18,.94,1.36))]
        s.c=Curtain(e,(.10,2.25,.35),2.2,2.55,mat=e.mat('curt',T(e,'cu2','Fabric030',(.75,.62,.52),1.3,.8,size=512),wrap=.8,bump=.001))
    def cfg(s,t):
        e=s.e;s.c.upd(t)
        if not hasattr(e,'_moon'):moonmap(e)
        j=max([math.exp(-(t-a)*5) if t>a else 0 for a in s.TS]);op=sum(ss(a-.25,a+.15,t) for a in s.TS)/3
        s.A.pose({'upperarm01.L':(-20,8-16*op,-10),'upperarm01.R':(-20,-8+16*op,10),'lowerarm01.L':(-70+10*op,0,0),'lowerarm01.R':(-70+10*op,0,0),'spine03':(4-8*op,0,0),'head':(-6*op,0,0),'upperleg01.L':(0,-5,0),'upperleg01.R':(0,5,0)},rot=eul((0,0,180)),loc=(0,.05,-s.A.h.foot),sway=j*2)
        for i,sd,o,v,p,z,tl,fo,fa in s.R:
            a=t-s.TS[i];tight=.004*math.sin(t*60)*ss(s.TS[i]-.4,s.TS[i],t)*(a<0)
            if a<0:V=v.copy();V[:,2]+=tight*(1-np.abs(v[:,0])/1.3);d0=np.zeros(3);fo.hide_render=True
            else:
                k=1-math.exp(-a*3.2);s_=np.abs(v[:,0])/1.3;L=1-s_;V=v.copy();c=k*2.2;ph=L*c*1.6;cx=1.3*sd;r=L*1.3
                V[:,0]=cx-sd*r*np.cos(ph*(.8+.3*np.sin(a*3+L*4)));V[:,2]=z+tl*V[:,0]+(v[:,2]-z-tl*v[:,0])+r*np.sin(ph)*(-.55 if (i+sd)%2 else .45)+.10*np.sin(L*9-a*9)*L*math.exp(-a*1.2);V[:,1]=v[:,1]-L*k*.22*math.sin(1+i+sd)+(-.12*L*k);fo.hide_render=False
            e.co(o,V)
            if a>=0:
                n=9*3;tip=V[np.abs(v[:,0])<.02].mean(0);nx=V[(np.abs(v[:,0])<.10)&(np.abs(v[:,0])>.06)].mean(0);dr=tip-nx;an=math.atan2(dr[2],dr[0]*(-sd));Q=fa@eul((0,math.degrees(an)*sd,0)).T;e.co(fo,Q+tip)
        au=1.-.18*sum(ss(a,a+.35,t) for a in s.TS)-.40*0;q=ss(18.8,21.3,t);o=lerp((-.66,-2.80,1.05),(.50,-2.55,1.32),q);tg=(0,-.7,1.40)
        i=sum(t>a+.35 for a in s.TS[:2]);f=np.linalg.norm(o-np.array([0,-1.02+.05*i,1.15]))
        return dict(cam=(o,tg,.10*math.sin(q*3),42),focus=f,ap=.013,lights=[point(tuple(s.lp),FIRE,2.2*flick(t),.03,sh=0,vol=.6),point((1.6,6.2,5.2),MOON,62,1.,sh=1,vol=.9),point((.9,-2.4,2.2),FIRE,1.1,.05),point((0,.9,2.4),GOLD,1.2*au,.1)],shadows=roomsh(e,s.lp,(0,0,1)),up=(.02,.028,.05),dn=(.02,.014,.009),aura=(*GOLD,.62*au+.1),vol=dict(d=.05,zmax=7),flames=[(s.lp,.13,1)],parts=[s.du]+s.rb,expo=1.3)
class S09(Shot):
    """Samson and Delilah, two separate dressed silhouettes talking"""
    t0,t1=21.2,23.65
    def build(s,e):
        room(e,bed=False);s.A=Figure(e,'sam');s.D=Figure(e,'dal',rim=.0);s.c=Curtain(e,(.10,2.25,.35),2.2,2.55,mat=e.mat('curt',T(e,'cu2','Fabric030',(.75,.62,.52),1.3,.8,size=512),wrap=.8,bump=.001))
        v,f,u=lathe([(0,0),(.26,0),(.27,.03),(.09,.09),(.07,.35),(.10,.58),(.34,.64),(.35,.68),(0,.68)],48,.02,uvs=(3,2));e.obj('tb',v+[.05,1.25,0],f,u,e.mat('beam',T(e,'beam','Wood035',(.8,.65,.5),.85,1.),bump=.006));s.lp=lamp(e,(-.05,1.25,.68),s=1.5)
        cm=e.mat('curtF',T(e,'cu3','Fabric030',(.55,.34,.26),1.2,.9,size=512),wrap=.6,bump=.001);s.f=Curtain(e,(-1.45,-1.75,-.2),.85,3.2,mat=cm,layer='FG',folds=5,amp=.05,seed=2);s.f2=Curtain(e,(.72,-1.9,-.2),.9,3.2,mat=cm,layer='FG',folds=5,amp=.05,seed=4);s.du=Dust(240,(-1.6,-1.6,.1),(1.6,2,2.6),.0035,.7)
        rg=e.mat('rug',T(e,'rug','Fabric030',(.75,.40,.28),1.5,.8,size=384),bump=.002,wrap=.2);uu,vv=uvgrid(90,60);e.obj('rug',np.stack([-1.3+2.6*uu,.1+1.9*vv,.03+.010*nz(uu*2,vv,1.5,3)],-1).reshape(-1,3),grid(90,60),np.stack([uu*3,vv*2],-1).reshape(-1,2),rg)
    def cfg(s,t):
        e=s.e;s.c.upd(t);s.f.upd(t,wind=.8);s.f2.upd(t+3,wind=.8)
        if not hasattr(e,'_moon'):moonmap(e)
        g=.5+.5*math.sin(t*2.3)
        s.A.pose({'upperarm01.L':(-6,30,0),'upperarm01.R':(-12-14*g,-28,0),'lowerarm01.R':(-38-24*g,0,0),'head':(4+3*g,0,-6),'spine03':(3,0,0),'upperleg01.L':(-4,-3,0),'upperleg01.R':(4,3,0)},rot=eul((0,0,112)),loc=(-.72,.95,-s.A.h.foot),sway=.3)
        s.D.pose({'upperarm01.L':(-22-6*(1-g),28,0),'lowerarm01.L':(-58,0,0),'upperarm01.R':(-24,-26,0),'lowerarm01.R':(-66,0,0),'head':(3*(1-g),0,5)},rot=eul((0,0,-112)),loc=(.78,1.0,-s.D.h.foot))
        q=ss(20.9,23.9,t);o=lerp((-.55,-3.55,1.35),(.30,-2.95,1.22),q)
        return dict(cam=(o,(0.02,1.,1.18),.03*math.sin(t),42),focus=np.linalg.norm(o-np.array([0,.95,1.1])),ap=.016,lights=[point(tuple(s.lp+[0,0,.06]),FIRE,1.25*flick(t),.03,sh=0,vol=.42),point((1.6,6.2,5.2),MOON,62,1.,sh=1,vol=.9)],shadows=[dict(pos=tuple(s.lp+[0,0,.06]),target=(0,-1,1.),size=2.6,res=1536,bias=.02,soft=5,nbias=.012),e._moon],up=(.008,.013,.028),dn=(.008,.006,.005),aura=(*GOLD,.40),vol=dict(d=.055,zmax=8),flames=[(s.lp,.15,1)],parts=[s.du],expo=1.35)
class S10(S01):
    """asleep, a braid drops"""
    t0,t1=23.65,25.55
    def build(s,e):S01.build(s,e);s.land=np.array([-.62,-.92,.03]);s.th=25.12-23.65+.0;s.db=dustburst((-.62,-.92,.03),25.12,I=.7,ln=.33);s.lw=leave_wisps((-.1,.1,.35),23.2,26,n=90,I=.8,w=.85,d=.4)
    def cfg(s,t):
        e=s.e;s.th=1.47;s.cut(max(0.,t-23.65));s.c.upd(t)
        if not hasattr(e,'_moon'):moonmap(e)
        q=ss(23.4,25.8,t);o=lerp((-1.75,-1.35,1.15),(-1.15,-1.95,.42),q);tg=lerp((-.92,.12,.26),(-.72,-.55,.14),q);r=ss(24.5,25.1,t);f=np.linalg.norm(o-lerp((-1.0,.2,.35),s.land,r))
        return dict(cam=(o,tg,-.08+.1*q,44),focus=f,ap=.007,lights=roomlights(t,s.lp)+[point((-2.2,-1.6,1.9),MOON,.9),point((-1.1,-1.5,.55),FIRE,.20,.05),point((-.2,-.5,.6),GOLD,.16,.05)],shadows=roomsh(e,s.lp),up=(.020,.028,.05),dn=(.02,.014,.009),aura=(*GOLD,.36-.10*q),vol=dict(d=.055,zmax=7),flames=[(s.lp,.13,1)],parts=[s.du,s.db,s.lw],expo=1.35)
class S11(Shot):
    t0,t1=25.55,26.6
    def build(s,e):s.P,s.fl=parchset(e);s.du=Dust(150,(-1.4,-1.7,.05),(1.4,1.7,1.5),.004,.5)
    def cfg(s,t):
        s.P.ink({'cup':(1,0),'tomb':(1,1),'braid':(1,.80*ss(25.6,26.7,t)),'c149':(1,0)});k=ss(25.3,26.8,t);o=lerp((-.45,-1.75,1.18),(.18,-1.42,.98),k)
        return bcfg(t,(o,(0,-.50,.1),.08-.1*k,42),s.fl,parts=[s.du],extra=[point((.1,-1.0,1.5),FIRE,.35*flick(t,5),.1)])
def mixp(a,b,k):
    r={}
    for n in set(a)|set(b):r[n]=tuple(np.array(a.get(n,(0,0,0)),float)*(1-k)+np.array(b.get(n,(0,0,0)),float)*k)
    return r
class S12(Shot):
    """wakes, stands up and strains; nothing happens"""
    t0,t1=26.6,30.12
    def build(s,e):
        room(e);s.A=Figure(e,'sam',hair='short');s.lp=lamp(e,(1.45,.55,.03),s=1.3);s.c=Curtain(e,(.10,2.25,.35),2.2,2.55,mat=e.mat('curt',T(e,'cu2','Fabric030',(.75,.62,.52),1.3,.8,size=512),wrap=.8,bump=.001));s.du=Dust(260,(-1.8,-2.4,0),(1.8,1.8,2.4),.0035,.6);cutbraids(e,s.A,[(-1.15,-.75,20),(-.65,-.98,-15),(.35,-.9,40),(.9,-.72,-30)])
        s.lw=leave_wisps((0,.1,.6),26,30.5,n=80,I=.6,w=.5,d=.4);s.fg=candle(e,(-.55,-2.25,0),.42,.06,seed=3,layer='FG')
    def cfg(s,t):
        e=s.e;s.c.upd(t)
        if not hasattr(e,'_moon'):moonmap(e)
        SIT={'upperleg01.L':(-88,-8,0),'lowerleg01.L':(70,0,0),'upperleg01.R':(-96,8,0),'lowerleg01.R':(86,0,0),'upperarm01.L':(18,24,0),'upperarm01.R':(18,-24,0),'spine03':(10,0,0),'head':(-8,0,0)}
        STD={'upperleg01.L':(-6,-8,0),'upperleg01.R':(6,8,0),'upperarm01.L':(0,24,0),'upperarm01.R':(0,-24,0)}
        STR={'upperleg01.L':(-8,-9,0),'upperleg01.R':(4,9,0),'lowerleg01.L':(8,0,0),'upperarm01.L':(-6,-34,0),'upperarm01.R':(-6,34,0),'lowerarm01.L':(0,-72,0),'lowerarm01.R':(0,72,0),'spine03':(-8,0,0),'spine01':(-6,0,0),'head':(-10,0,0)}
        DRP={'upperleg01.L':(-6,-8,0),'upperleg01.R':(6,8,0),'upperarm01.L':(-3,36,0),'upperarm01.R':(-3,-36,0),'spine03':(8,0,0),'neck01':(14,0,0),'head':(14,0,0)}
        a=ss(26.2,26.72,t);b=ss(26.68,27.55,t);c=ss(27.95,28.5,t);d=ss(29.25,30.1,t)
        p=mixp(SLEEP,SIT,a);p=mixp(p,STD,b);p=mixp(p,STR,c);p=mixp(p,DRP,d)
        for k in('upperarm01.L','upperarm01.R','spine03'):
            x=np.array(p[k]);x[1]+=.7*math.sin(t*47+len(k))*c*(1-d);p[k]=tuple(x)
        from mathutils import Quaternion
        q0=Matrix(RS).to_quaternion();q1=Matrix(eul((0,0,180))).to_quaternion();R=np.array(q0.slerp(q1,ss(26.2,26.75,t)).to_matrix());ft=-s.A.h.foot;zz=lerp(lerp((0,.1,.27),(0,.12,.20-(.0)),a),(0,.15,ft),b);s.A.pose(p,rot=R,loc=(0,0,0));low=s.A.body[:,2].min();z=.045-low if a>.5 else zz[2]*(1-a*2)+(.045-low)*a*2;s.A.pose(p,rot=R,loc=(zz[0],zz[1],z))
        k=ss(26.4,28.2,t);k2=ss(28.2,30.3,t);o=lerp(lerp((-1.35,-2.35,.75),(-.75,-2.75,.80),k),(.62,-2.35,1.45),k2);tg=lerp(lerp((-.15,.1,1.0),(0,.15,1.40),k),(0,.15,1.55),k2)
        return dict(cam=(o,tg,.05*math.sin(t*1.2),lerp(46,44,k)),focus=np.linalg.norm(o-np.array([0,.1,1.])),ap=.012,lights=roomlights(t,s.lp,1.3)+[point((-2.2,-1.6,1.9),MOON,.5),point((-1.8,1.6,2.2),FIRE,.8*flick(t,4),.05)],shadows=roomsh(e,s.lp,(0,0,.9)),up=(.018,.026,.05),dn=(.02,.014,.009),aura=(*GOLD,.24+.22*c*(1-d)*math.exp(-max(0,t-28.6)*1.2)-.06*d),vol=dict(d=.055,zmax=7),flames=[(s.lp,.13,1),(s.fg,.15,1)],parts=[s.du,s.lw],expo=1.3)
def cutbraids(e,A,L,mat='haircut2',layer='MAIN',z=.045,r=.024,spec=.10):
    hm=hairmat(e,mat,rim=0,spec=spec)
    for i,(x,y,a) in enumerate(L):
        g=np.random.default_rng(i+20);P=[(q*.36,.07*math.sin(q*3+i*1.7)+g.normal()*.02,0) for q in np.linspace(-1,1,6)];(v,f,u),(tv,tf,tu)=braid(P,r,seg=100,sides=8,cut=True,seed=i);R=eul((0,0,a)).T;v=v@R;v[:,2]=np.maximum(v[:,2],-r)+z;tv=tv@R+[0,0,z];o=np.array([x,y,0]);e.obj('cb',v+o,f,u,hm,layer);e.obj('ct',tv+o,tf,tu,e.ids['belt'+'sam'][0] if 'beltsam' in e.ids else hm,layer)
class S13(Shot):
    """the golden light goes out completely"""
    t0,t1=30.12,34.45
    def build(s,e):
        room(e,bed=False);s.A=Figure(e,'sam',hair='short');s.c=Curtain(e,(.10,2.25,.35),2.2,2.55,mat=e.mat('curt',T(e,'cu2','Fabric030',(.75,.62,.52),1.3,.8,size=512),wrap=.8,bump=.001));s.lp=np.array([-1.35,1.5,.95]);lamp(e,s.lp-[.2,0,.1],s=1.3);v,f,u=blocks([[-1.55,1.5,.42]],[[.6,.5,.84]],-2,.02);e.obj('ped',v,f,u,stonemat(e,'rwall'),smooth=False)
        s.du=Dust(260,(-1.8,-2.4,0),(1.8,1.8,2.6),.0035,.7);s.lw=leave_wisps((0,.1,.7),30,33.6,n=230,I=1.2,w=.40,d=.4);cutbraids(e,s.A,[(-.75,-.35,20),(.55,-.55,-25),(.0,-.95,60)]);s.f=Curtain(e,(-1.75,-1.7,-.2),.7,3.4,mat=e.mat('curtF',T(e,'cu3','Fabric030',(.55,.34,.26),1.2,.9,size=512),wrap=.6),layer='FG',folds=4,seed=2)
    def cfg(s,t):
        e=s.e;s.c.upd(t);s.f.upd(t,wind=.7)
        if not hasattr(e,'_moon'):moonmap(e)
        k=ss(30,33.9,t);br=math.sin(t*1.8)*.8;h=ss(31.6,33.8,t);s.A.pose({'upperarm01.L':(-4-10*h,33,0),'upperarm01.R':(-4-10*h,-33,0),'lowerarm01.L':(-10-18*h,0,0),'lowerarm01.R':(-10-18*h,0,0),'spine03':(4+br,0,0),'neck01':(8+8*h,0,0),'head':(8+10*h,0,0),'upperleg01.L':(-3,-4,0),'upperleg01.R':(3,4,0)},rot=eul((0,0,168)),loc=(0,.1,-s.A.h.foot))
        au=.55*(1-ss(31.2,33.7,t))*(1+.12*math.sin(t*13)*ss(31.5,32.5,t));li=1-ss(31.8,33.8,t)*.97;q=ss(29.9,34.6,t);o=lerp((-.85,-3.3,.75),(.40,-2.15,1.75),q)
        return dict(cam=(o,lerp((0,.1,1.15),(0,.1,1.50),q),.06*(q-.5),44),ap=.012,focus=np.linalg.norm(o-np.array([0,.1,1.1])),lights=[point(tuple(s.lp),FIRE,2.*flick(t)*li,.03,sh=0,vol=.6),point((1.6,6.2,5.2),MOON,75,1.,sh=1,vol=1.),point((0,.7,2.5),GOLD,2.*au,.1),point((-1.6,-2,2.4),MOON,.5),point((1.2,2.1,2.4),MOON,2.4*(1-li),.1),point((-1.4,2.0,1.6),MOON,1.5*(1-li),.1)],shadows=roomsh(e,s.lp,(0,0,1)),up=(.016,.026,.055),dn=(.012,.012,.018),aura=(*GOLD,au),vol=dict(d=.055,zmax=7),flames=[(s.lp,.13,li)],parts=[s.du,s.lw],expo=1.3)
class S14(Shot):
    t0,t1=34.45,38.5
    def build(s,e):
        s.b,s.fl=bibleset(e,None,page_art(33,F2),'k');s.b.glow('R');s.du=Dust(150,(-1.6,-1.6,.05),(1.6,1.6,1.7),.004,.5)
    def cfg(s,t):
        w=boom(t,37.95,.45);R=[(400,640,ss(34.6,35.1,t)),(690,985,ss(34.95,35.65,t)),(985,1275,ss(35.6,36.3,t)),(1275,1565,ss(36.25,37.0,t)),(1565,1855,ss(36.95,37.6,t)),(1855,2150,ss(37.55,38.0,t))];s.b.reveal('R',0,rows=R)
        k=ss(34.2,37.6,t);k2=ss(37.6,38.8,t);o=lerp((1.15,-1.75,1.6),(.30,-1.05,1.62),k)+np.array([.1,.12,-.12])*k2;tg=lerp((.55,.1,.15),(.52,.10,.17),k);p=sum(r[2] for r in R)/6
        d=bcfg(w,(o,tg,.09-.12*k,lerp(42,41,k)),s.fl,I=.10,parts=[s.du],em=1.5*(1+.05*math.sin(w*4))+1.4*math.exp(-abs(t-38.0)*5)*(t>37.95),extra=[point(tuple(s.b.at('R',.5,.55,.35)),GOLD,.16*p,.08),point((-1.4,1.6,2.6),MOON,5.5,.2)],up=(.018,.03,.065),dn=(.012,.014,.02));d['cam']=(o,tg,.09-.12*k,41);return d
class S15(Shot):
    """dull braids on stone, then up to the shaft of light"""
    t0,t1=38.5,41.85
    def build(s,e):
        fl=stonemat(e,'rfloor',(1.,.86,.70),1.35,'Rock030',bump=.012,spec=.10,gloss=18);v,f,u=wallblocks(10,10,.85,.62,3,(-5,-5,0),.2,4,ch=.018,out=.02);e.obj('floor',v,f,u,fl,smooth=False);e.obj('sub',[[-5,-5,-.03],[5,-5,-.03],[5,5,-.03],[-5,5,-.03]],[[0,1,2,3]],[[0,0],[4,0],[4,4],[0,4]],fl)
        st=stonemat(e,'rwall',(1.,.84,.66),1.15,'Concrete012',bump=.007)
        for ax,org,sd in((-2,(-5,3.2,0),5),(1,(-3.2,-5,0),6),(-1,(3.2,-5,0),7)):
            v,f,u=wallblocks(10,11,.9,.45,ax,org,.4,sd,ch=.025,out=.05);e.obj('w',v,f,u,st,'BG',smooth=False)
        cutbraids(e,None,[(-.55,-.25,25),(-.15,.12,-20),(.35,-.18,70),(.62,.30,10),(-.35,.52,-60),(.10,-.55,-5),(.15,.72,35)],spec=.04)
        # roof with an opening
        v,f,u=wallblocks(10,10,1.2,1.2,-3,(-5,-5,7.2),.4,9,hole=(4.0,6.4,4.6,7.2),ch=.04);e.obj('roof',v,f,u,st,'BG',smooth=False);s.du=Dust(700,(-2.4,-2.4,0),(2.4,2.6,6.5),.006,1.1,vel=(.02,.01,-.03));s.sm=None
        for q in range(3):column(e,(-2.5+q*2.5,2.55,0),.30,7.1,stonemat(e,'colst',(1.,.86,.64),1.1,'Concrete012',bump=.008),'BG',q)
    def cfg(s,t):
        e=s.e;sp=(1.3,3.4,13.);tg0=(.0,.35,0)
        if s.sm is None:s.sm=e.shadowmap(sp,tg0,.34,res=1536,bias=.05,soft=3,nbias=.02)
        k=ss(39.6,41.6,t);k0=ss(38.3,39.9,t);o=lerp(lerp((-.75,-1.35,.32),(.15,-1.55,.55),k0),(.10,-2.3,1.0),k);tg=lerp(lerp((-.1,.05,.05),(0,.1,.05),k0),(.22,1.6,4.3),k);g=ss(39.9,41.2,t)
        return dict(cam=(o,tg,.08*math.sin(t*.8),lerp(42,58,k)),focus=lerp(np.linalg.norm(o-np.array([-.1,.0,.05])),5.5,k),ap=.010,lights=[point(sp,GOLD,(45+85*g),1.,sh=0,vol=.55,),point((-.9,-.9,.8),FIRE,.38*(1-k),.05),point((.6,.9,.7),MOON,.6*(1-k),.05),point((-2.4,-2.2,3.2),MOON,4.5,.2),point((2.6,2.,4),MOON,2.5,.2)],shadows=[s.sm],up=(.020,.030,.06),dn=(.014,.014,.018),vol=dict(d=.050,zmax=14,n=40),parts=[s.du],expo=1.15)
class Mill(Shot):
    def build(s,e):
        st=stonemat(e,'rwall',(1.,.84,.66),1.05,'Concrete012',bump=.008);fl=stonemat(e,'rfloor',(1.,.80,.60),1.2,'Ground054',bump=.02,spec=.02);terrain(e,lambda x,y:.03*nz(x*.5,y*.5,1,3),-5,5,-5,5,120,120,fl,uvs=.5)
        v,f,u=wallblocks(10,4.6,.95,.46,-2,(-5,3.1,0),.5,5,hole=(5.6,6.8,2.55,3.7),ch=.03,out=.06);e.obj('w',v,f,u,st,'BG',smooth=False);v,f,u=wallblocks(10,4.6,.95,.46,1,(-3.6,-5,0),.5,6,ch=.03,out=.06);e.obj('w2',v,f,u,st,'BG',smooth=False);v,f,u=wallblocks(10,10,1.4,1.2,-3,(-5,-5,4.5),.4,9,ch=.04);e.obj('roof',v,f,u,st,'BG',smooth=False)
        occluder(e,'y',3.32,(-9,-1),(9,9),(.55,1.85,2.5,3.72),st);ms=stonemat(e,'mill',(1.,.90,.76),1.35,'Rock030',bump=.014);v,f,u=lathe([(0,.62),(.95,.62),(1.0,.60),(1.02,.55),(1.0,.05),(1.05,0),(1.3,0)][::-1],80,.02,1,uvs=(5,1));e.obj('base',v,f,u,ms);v,f,u=lathe([(1.28,.0),(1.30,.10),(1.26,.16),(1.02,.18)],80,.02,2,uvs=(6,1));e.obj('base2',v,f,u,ms)
        s.up=[];v,f,u=lathe([(.0,1.36),(.30,1.36),(.42,1.30),(.44,1.22),(.52,1.16),(.80,.80),(.86,.72),(.86,.645),(.2,.64)][::-1],80,.03,3,uvs=(5,1));s.up.append((e.obj('run',v,f,u,ms),v))
        wd=e.mat('beam',T(e,'beam','Wood035',(.95,.75,.55),1.0,.9),bump=.008);q=np.linspace(-.7,1.95,40);v,f,u,_=tube(np.stack([q,0*q,1.06+.01*np.sin(q*5)],-1),.062*(1+.08*np.sin(q*9)),14);s.up.append((e.obj('bar',v,f,u,wd),v));r=ropemat(e);a=np.linspace(0,6.283*5,120);v,f,u=rope(np.stack([.60+.025*a/6.283,np.cos(a)*.085,1.06+np.sin(a)*.085],-1),.014,9,200,6);s.up.append((e.obj('rp',v,f,u,r),v))
        s.A=Figure(e,'sam',hair='grow');im=ironmat(e);s.im=im;s.ch=[];s.du=Dust(500,(-2.6,-2.6,0),(2.6,2.8,3.6),.004,1.)
        for n in range(3):v,f,u=chain(np.stack([np.linspace(0,1,40)*1.0,0*np.linspace(0,1,40),0*np.linspace(0,1,40)],-1),.040,.0105);s.ch.append((e.obj('ch',v,f,u,im),None))
        s.cu=[]
        for n in range(4):v,f,u=lathe([(.040,-.028),(.050,-.028),(.052,0),(.050,.028),(.040,.028)],24);s.cu.append((e.obj('cuff',v,f,u,im),v))
        g=np.random.default_rng(2);v,f,u=lathe([(1.02,.625),(1.1,.63),(1.22,.60)],60,.05);s.lp=np.array([-2.9,2.0,2.0]);lamp(e,s.lp-[.2,0,.1],s=1.4);v,f,u=blocks([[-3.15,2.,1.80]],[[.7,.4,.2]],-2,.02);e.obj('sh',v,f,u,st,'BG',smooth=False)
        P=[]
        for i in range(500):
            a=g.uniform(0,6.28);rr=g.uniform(.88,1.24);z=.625 if rr<1. else .17;P.append((np.array([[-1,-1,0],[1,-1,0],[1,1,1],[-1,1,1]])*g.uniform(.004,.008)@eul((0,0,g.uniform(0,360))).T+[rr*math.cos(a),rr*math.sin(a),z+.004],np.array([[0,1,2,3]]),np.zeros((4,2))))
        e.obj('grain',*join(P),e.mat('grain',e.img('grain',np.full((8,8,3),(.80,.62,.30),f32)),wrap=.3));s.lo=None;s.sm=None
    def sim(s,t):
        e=s.e;th=-.95+.42*(t-41.85);Rz=eul((0,0,math.degrees(th)));s.th=th
        for o,v in s.up:e.co(o,v@Rz.T)
        # Samson pushes the bar tangentially (counter-clockwise)
        rad=1.55;w=(t*1.15)%1*2*math.pi;st=math.sin(w);tan=np.array([-math.sin(th),math.cos(th),0]);rd=np.array([math.cos(th),math.sin(th),0]);pos=rd*rad-tan*.60
        p={'spine05':(12,0,0),'spine03':(14,0,0),'spine01':(6,0,0),'neck01':(12,0,0),'head':(14,0,0),'upperleg01.L':(-22-24*st,-3,0),'upperleg01.R':(-22+24*st,3,0),'lowerleg01.L':(26+20*max(0,math.sin(w+1.2)),0,0),'lowerleg01.R':(26+20*max(0,math.sin(w+1.2+math.pi)),0,0),'foot.L':(-4+18*st,0,0),'foot.R':(-4-18*st,0,0),'upperarm01.L':(-52,26,0),'upperarm01.R':(-52,-26,0),'lowerarm01.L':(-26,0,-6),'lowerarm01.R':(-26,0,6),'wrist.L':(20,0,0),'wrist.R':(20,0,0)}
        for sd in 'LR':
            for f in range(2,6):
                for j in(1,2,3):p[f'finger{f}-{j}.{sd}']=(-38,0,0)
        yaw=math.degrees(math.atan2(tan[1],tan[0]))+90;s.A.pose(p,rot=eul((0,0,yaw)),loc=(0,0,0));z=.01-s.A.body[:,2].min();loc=np.array([*pos[:2],z]);s.A.pose(p,rot=eul((0,0,yaw)),loc=tuple(loc));s.loc=loc
        W_=[s.A.bone('wrist.'+q,loc=loc) for q in 'LR'];F_=[s.A.bone('foot.'+q,loc=loc) for q in 'LR'];bar=rd*(rad-.55)+[0,0,1.06]
        def sag(a,b,d):q=np.linspace(0,1,40)[:,None];c=a+(b-a)*q;c[:,2]-=d*4*(q[:,0]*(1-q[:,0]));c[:,2]=np.maximum(c[:,2],.03);return c
        for (o,_),c,L in zip(s.ch,(sag(W_[0],W_[1],.26+.02*math.sin(w*2)),sag(W_[0 if np.dot(W_[0]-W_[1],rd)<0 else 1],bar,.18+.03*math.sin(w*2)),sag(F_[0],F_[1],.12)),(1,)*3):
            v,f,u=chain(c,.040,.0105);me=o.data
            n=len(me.vertices);cur=len(v)
            if cur!=n:
                m2=bpy.data.meshes.new('ch');m2.from_pydata([],[],[]);k=e.obj('tmp',v,f,u,s.im,'MAIN',shadow=False);o.data=k.data;[c_.objects.unlink(k) for c_ in list(k.users_collection)];bpy.data.objects.remove(k);bpy.data.meshes.remove(me)
            else:e.co(o,v)
        for i,(o,v) in enumerate(s.cu):
            n=('wrist.L','wrist.R','foot.L','foot.R')[i];b=s.A.h.ix[n];q=Matrix(s.A.Gm[0][b]).to_quaternion()
            if i<2:
                d=s.A.h.h[b]-s.A.h.h[s.A.h.ix['lowerarm02.'+n[-1]]];q=(Vector(s.A.Gm[0][s.A.h.ix['lowerarm02.'+n[-1]]]@d)).to_track_quat('Z','Y')
            e.co(o,(v*(1.0 if i<2 else 1.35))@np.array(q.to_matrix()).T+(W_+F_)[i]+(np.array([0,0,.05]) if i>1 else 0))
    def base(s,t,cam,focus,ap,**k):
        e=s.e
        if s.sm is None:s.sm=e.shadowmap((2.6,7.6,6.1),(.1,.2,.4),.36,res=1536,bias=.03,soft=3,nbias=.015)
        d=dict(cam=cam,focus=focus,ap=ap,lights=[point((2.6,7.6,6.1),(1.,.66,.34),250,1.,sh=0,vol=.55),point(tuple(s.lp),FIRE,2.4*flick(t),.03,vol=.6),point((-1.5,-3.2,2.8),MOON,1.8,.1)],shadows=[dict(pos=(2.6,7.6,6.1),target=(.1,.2,.4),size=.36,res=1280,bias=.03,soft=3,nbias=.015)],up=(.020,.028,.05),dn=(.03,.02,.012),vol=dict(d=.06,zmax=9),flames=[(s.lp,.14,1)],parts=[s.du],expo=1.25);d.update(k);return d
class S16(Mill):
    t0,t1=41.85,44.4
    def cfg(s,t):
        s.sim(t);k=ss(41.6,44.6,t);o=lerp((2.9,-3.1,1.15),(1.4,-3.3,1.75),k);tg=np.array([s.loc[0]*.8+.05,s.loc[1]*.8+.15,lerp(1.02,1.2,k)]);return s.base(t,(o,tg,.04*math.sin(t),49),np.linalg.norm(o-s.loc-[0,0,.2]),.010)
class S16b(Mill):
    t0,t1=44.4,46.55
    def cfg(s,t):
        s.sim(t);h=s.A.bone('head',(0,0,.08),s.loc);k=ss(44.2,46.8,t);fw=np.array([-math.sin(s.th),math.cos(s.th),0]);rd=np.array([math.cos(s.th),math.sin(s.th),0]);o=h-fw*lerp(1.45,.85,k)+rd*lerp(.55,.15,k)+np.array([0,0,lerp(.15,.42,k)]);return s.base(t,(o,h+fw*.05-[0,0,.07],-.05+.08*k,40),np.linalg.norm(o-h)-.05,.012,lights=[point((2.6,7.6,6.1),(1.,.66,.34),250,1.,sh=0,vol=.55),point(tuple(s.lp),FIRE,2.4*flick(t),.03,vol=.6),point(tuple(h+[-.9,-.5,.9]),(1.,.7,.42),.75,.1),point((-1.5,-3.2,2.8),MOON,1.8,.1)])
def temple(e,layer='MAIN',far=True):
    st=stonemat(e,'colst',(1.,.86,.64),1.1,'Concrete012',bump=.008);fl=stonemat(e,'tfloor',(1.,.88,.72),1.3,'Rock030',bump=.012,spec=.16,gloss=22);v,f,u=wallblocks(16,16,1.15,1.15,3,(-8,-6,0),.3,4,ch=.02,out=.012,uvs=.4);e.obj('floor',v,f,u,fl,layer,smooth=False);e.obj('sub',[[-8,-6,-.03],[8,-6,-.03],[8,10,-.03],[-8,10,-.03]],[[0,1,2,3]],[[0,0],[4,0],[4,4],[0,4]],fl,layer)
    for i,x in enumerate((-1.18,1.18)):column(e,(x,0,0),.46,6.6,st,layer,i)
    for i,(x,y) in enumerate(((-3.9,2.4),(3.9,2.4),(-3.9,5.6),(3.9,5.6),(-1.6,6.2),(1.6,6.2),(-3.9,-1.4),(3.9,-1.4))):column(e,(x,y,0),.42,6.6,st,'BG' if y>1 else layer,i+2)
    v,f,u=blocks([[0,0,7.05],[0,2.6,7.05],[-3.9,2,7.05],[3.9,2,7.05]],[[12,1.0,.7],[12,1.,.7],[1.,10,.7],[1.,10,.7]],-2,.04);e.obj('lint',v,f,u,st,'BG',smooth=False);v,f,u=blocks([[0,0,7.05],[0,2.6,7.05],[-3.9,2,7.05],[3.9,2,7.05]],[[12,1.0,.7],[12,1.,.7],[1.,10,.7],[1.,10,.7]],-3,.04);e.obj('lint2',v,f,u,st,'BG',smooth=False)
    v,f,u=wallblocks(16,8,1.2,.6,-2,(-8,9.5,0),.5,5,hole=(6.6,9.4,3.6,6.6),ch=.03,out=.06);e.obj('w',v,f,u,st,'BG',smooth=False);occluder(e,'y',9.72,(-12,-1),(12,12),(-1.45,1.45,3.55,6.65),st);return st
class S17(Shot):
    """between the two pillars; he prays, the light returns"""
    ss=1.0
    t0,t1=46.55,50.75
    def build(s,e):
        temple(e);s.A=Figure(e,'sam',hair='grow');s.fp=[]
        for x,y in((-2.55,.9),(2.55,.9),(-2.6,4.4),(2.6,4.4)):
            m=e.mat('bronze',T(e,'bronze','Metal025',(1.,.8,.55),1.1,.9),spec=.6,gloss=22,bump=.003);v,f,u=lathe([(.28,0),(.26,.03),(.06,.08),(.045,.5),(.06,.55),(.045,.6),(.05,1.15),(.12,1.22),(.30,1.30),(.33,1.38),(.31,1.38),(.26,1.32),(0,1.30)],40,uvs=(2,2));e.obj('bz',v+[x,y,0],f,u,m,'MAIN' if y<1 else 'BG');s.fp.append(np.array([x,y,1.34]))
        # inscription on the paving: Jueces 16:28
        w,h=1500,330;im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((w/2,h/2),'Jueces 16:28',font=FT('eb-garamond-700.ttf',250),fill=255,anchor='mm');s.a=np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)),f32)/255;s.im=e.img('ins',np.dstack([s.a[...,None]*GOLD.astype(f32),s.a]).astype(f32));W2=1.18;e.obj('ins',[[-W2/2,-1.55,.012],[W2/2,-1.55,.012],[W2/2,-1.55+W2*h/w,.012],[-W2/2,-1.55+W2*h/w,.012]],[[0,1,2,3]],[[0,0],[1,0],[1,1],[0,1]],e.mat('ins',s.im),'EM',shadow=False)
        s.im2=e.img('insd',np.dstack([np.full((h,w,3),.05,f32),s.a]).astype(f32));s.du=Dust(700,(-3,-3,0),(3,6,5.5),.006,.9);s.lw=leave_wisps((0,0,.2),49.3,52,n=200,I=1.2,w=.55,d=.5)
        s.f=candle(e,(-.82,-2.95,0),.62,.08,seed=4,layer='FG')
    def cfg(s,t):
        e=s.e;b=ss(48.3,49.9,t);g=ss(49.35,50.35,t);s.A.pose({'upperarm01.L':(0,-30+0*b,0),'upperarm01.R':(0,30,0),'lowerarm01.L':(0,-6,0),'lowerarm01.R':(0,6,0),'wrist.L':(0,-46,0),'wrist.R':(0,46,0),'spine03':(3+8*b,0,0),'neck01':(4+18*b,0,0),'head':(2+22*b,0,0),'upperleg01.L':(0,-6,0),'upperleg01.R':(0,6,0)},rot=eul((0,0,180)),loc=(0,-.02,-s.A.h.foot))
        ky=[(46.2,(-1.7,-5.8,.75),(0,.2,2.3),52),(47.6,(-.42,-4.5,1.55),(-.02,-.35,.72),50),(49.2,(.25,-3.9,.78),(0,0,1.10),46),(50.9,(.12,-3.5,.92),(0,0,1.22),46)];o,tg,fv=keys(ky,t)
        L=[point(tuple(p+[0,0,.15]),FIRE,(2.6 if i<2 else 4.)*flick(t,i*3),.1,vol=.3) for i,p in enumerate(s.fp)]+[point((0,10.6,8.6),MOON,120,1.,sh=0,vol=.55),point((0,1.0,7.0),GOLD,20*g,.5,sh=1,vol=1.1),point((0,-4,3.5),MOON,2.,.3)]
        return dict(cam=(o,tg,.05*math.sin(t*.9),fv),focus=np.linalg.norm(o-np.array([0,0,1.1])),ap=.010,lights=L,shadows=[dict(pos=(0,10.6,8.6),target=(0,0,1.),size=.42,res=1280,bias=.05,soft=3,nbias=.02),dict(pos=(0,1.0,7.0),target=(0,-.1,0),size=.30,res=1024,bias=.04,soft=4,nbias=.015)],up=(.016,.024,.045),dn=(.02,.013,.009),aura=(*GOLD,1.15*g),vol=dict(d=.030,zmax=14,n=32),flames=[(p,.46,1.) for p in s.fp]+[(s.f,.2,1)],parts=[s.du,s.lw],em=1.9*ss(47.0,47.9,t),expo=1.25)
class S18(Shot):
    """bible with two pillars rising from the page, braid across the paper"""
    t0,t1=50.75,54.45
    def build(s,e):
        s.b,s.fl=bibleset(e,None,None,'q');st=stonemat(e,'colst',(1.,.88,.68),1.15,'Concrete012',bump=.003);s.co=[column(e,(0,0,0),.46,6.6,st,sc=.155,seed=i) for i in range(2)];v,f,u=blocks([[0,0,0]],[[4.4*.155*1.18,.2,.11]],-2,.008);w=blocks([[0,0,0]],[[4.4*.155*1.18,.2,.11]],3,.008);s.li=e.obj('li',*join([(v,f,u),w]),st,smooth=False)
        P=[];g=np.random.default_rng(5)
        for i in range(26):
            c=[g.uniform(-.55,.55),g.uniform(.05,.62),0];z=g.uniform(.012,.03);a,b,c_=blocks([[*c[:2],float(pgz(abs(c[0])))+.036+z/2]],[[z*1.6,z*1.3,z]],3,.003);P.append((a,b,c_))
        t=np.linspace(0,1,8);C=np.stack([-.72+1.42*t,-.34+.10*np.sin(t*5.5)-.12*t,0*t],-1);C[:,2]=pgz(np.abs(C[:,0]))+.036+.032;(v,f,u),(tv,tf,tu)=braid(C,.036,seg=170,sides=10,cut=True,seed=8);hm=hairmat(e,'hb',rim=0,spec=.05);e.obj('br',v,f,u,hm);e.obj('brt',tv,tf,tu,e.mat('belt',T(e,'belt','Leather037',(.55,.45,.4),.8,1.1),spec=.12));s.du=Dust(150,(-1.4,-1.4,.05),(1.4,1.4,1.9),.004,.5);s.db=dustburst((0,.33,.18),50.9,120,I=.25,sp=.5)
    def cfg(s,t):
        k=ss(50.6,51.9,t)
        for i,o in enumerate(s.co):x=(-1,1)[i]*.36;s.e.xf(o,loc=(x,.34,float(pgz(.36))+.03-1.05*(1-k)))
        s.e.xf(s.li,loc=(0,.34,float(pgz(.36))+.03+1.07-1.05*(1-k)));q=ss(50.5,54.6,t);a=lerp(-.55,.42,q);d=lerp(2.75,2.45,q);o=np.array([math.sin(a)*d,.1-math.cos(a)*d,lerp(1.75,1.22,q)])
        return bcfg(t,(o,(0,.10,.50),.05*math.sin(t),46),s.fl,parts=[s.du,s.db],focus=np.linalg.norm(o-np.array([0,.05,.4])),ap=.013,extra=[point((0,.75,1.0),GOLD,.7*k,.08,vol=1.),point((.5,-1.6,1.3),FIRE,.5*k,.08)])
class S19(Shot):
    """bible recedes into the dark; the candle goes out"""
    t0,t1=54.45,61.0
    OUT=58.95
    def build(s,e):
        s.b,s.fl=bibleset(e,None,None,'z',candles=False);s.c=candle(e,(-.50,1.02,0),.80,.12,seed=1);s.c2=candle(e,(1.5,1.35,0),.5,.10,seed=2);s.c3=candle(e,(-1.45,1.6,0),.95,.10,seed=5);s.du=Dust(150,(-1.8,-1.8,.05),(1.8,1.8,1.9),.004,.5);g=np.random.default_rng(4);s.r=g.random((90,4))
    def cfg(s,t):
        O=s.OUT;bl=ss(O-.38,O-.02,t);l=(1-ss(O-.05,O+.04,t))*(1-.35*bl*(.5+.5*math.sin(t*60)));l2=1-ss(55.2,57.6,t);q=ss(54.2,61.2,t);q2=(t-54.45)/6.5;o=lerp((.45,-1.75,1.35),(-.25,-4.35,2.05),.35*q+.65*q2);tg=lerp((0,.05,.15),(-.16,.25,.62),.5*q+.5*q2);p=s.c.copy();tip=p+[0,0,.02]
        def smoke(e,im,zc,tt):
            a=tt-O
            if a<=0:return
            x,y,z=e.proj(tip);px=H/(z*2*e.ty);n=110;L=min(a*.62,1.35)
            for i in range(n):
                h=i/n*L;ag=h/.62;w=.004+.030*h;dx=.045*math.sin(h*9-tt*2.6)*min(h*2.2,1)+.05*math.sin(h*4.1-tt*1.3)*h;I=.075*math.exp(-ag*.9)*min(1,(a-ag)*4+.1)*(1-ss(1.0,2.2,a)*.55);e.sprite(im,puff_s()*np.array([.55,.66,.90],f32)*I,x+dx*px,y-h*px,w*px*5/128)
            if a<.9:e.sprite(im,glow_spr()*np.array([1.,.25,.05],f32)*(2.4*(1-a/.9)),x,y,.05*px/256*2)
        fl=[];
        if l>.02:
            fl=[(s.c,.34*(1-.45*bl),l)]
        L=[point(tuple(s.c+[0,0,.1]),FIRE,2.4*flick(t)*l,.06,sh=0,vol=.45),point(tuple(s.c2+[0,0,.1]),FIRE,1.1*flick(t,3)*l2,.06,vol=.3),point(tuple(s.c3+[0,0,.1]),FIRE,1.1*flick(t,6)*l2,.06,vol=.3),point((-3.2,2.6,3.4),MOON,5.0,.3),point((1.5,-3,3),MOON,.6)]
        return dict(cam=(o,tg,.03*math.sin(t*.6),44),ap=.012,lights=L,shadows=[dict(pos=tuple(s.c+[0,0,.1]),target=(.2,0,0),size=1.6,res=1536,bias=.012,soft=5,nbias=.012)],up=tuple(np.array([.016,.024,.045])*(.45+.55*l)),dn=(.012,.01,.008),vol=dict(d=.04,zmax=8),flames=fl+[(s.c2,.3,l2),(s.c3,.3,l2)],parts=[s.du,smoke],expo=1.15,aorad=.10,focus=np.linalg.norm(o-lerp((0,0,.15),p,ss(56.5,58.3,t))))
_ps=[None]
def puff_s():
    if _ps[0] is None:
        y,x=np.mgrid[:128,:128];d=np.hypot(x-63.5,y-63.5)/64;_ps[0]=(np.clip(1-d,0,1)**2)[...,None].astype(f32)*np.ones(3,f32)
    return _ps[0]
ALL=[S01,S03,S04,S05,S06,S07,S08,S09,S10,S11,S12,S13,S14,S15,S16,S16b,S17,S18,S19]
