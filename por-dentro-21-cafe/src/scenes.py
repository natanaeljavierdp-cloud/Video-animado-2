"""Todas las escenas. Cada una: build(s) y frame(t,k) -> cámara, luz y animación. t = segundos globales, k = 0..1"""
import numpy as np,geo as G,tex as T,land as LD,sc_branch as B,comp as C,os,cv2
from land import ss
R0=T.R
def path(k,*keys):
    """interpolación suave por puntos: (k,(vector))"""
    from scipy.interpolate import PchipInterpolator
    a=np.array([q[0] for q in keys],float);v=np.array([q[1] for q in keys],float);return PchipInterpolator(a,v,axis=0)(np.clip(k,a[0],a[-1]))
def hand(t,a=1.):
    n=lambda s,f:np.sin(t*f*2.1+s)*.5+np.sin(t*f*3.7+s*2.3)*.3+np.sin(t*f*6.1+s*4.1)*.12
    return np.array([n(1,1.),n(2.4,.9),n(4.1,1.1)])*a
ease=lambda a,b,x:ss(a,b,x)
SKYD=C.SKY_DAWN
def sky(h,z,s,cl=.6,zs=1.6):return np.array([*h,*z,*s,cl,zs,1],np.float32)
SKY_CO=sky((.92,.66,.46),(.17,.33,.60),(1.25,.80,.42),.8)
SKY_BR=sky((.95,.78,.55),(.14,.36,.72),(1.3,1.0,.62),.55)
SKY_HN=sky((.86,.72,.60),(.16,.38,.68),(1.2,.86,.52),.75)
SKY_IN=sky((.20,.13,.08),(.10,.10,.13),(1.0,.62,.30),0)
def back(n):
    return np.load(f'{R0}/cache_{n}.npy').astype(np.float32)
def backview(B_,yaw,pitch,h=1920,w=1080,sc=1.):
    """fondo desenfocado reutilizado: recorte que se desplaza con la cámara"""
    H,W=B_.shape[:2];x=(W-w*sc)/2+yaw;y=(H-h*sc)/2+pitch;M=np.array([[sc,0,np.clip(x,0,W-w*sc-1)],[0,sc,np.clip(y,0,H-h*sc-1)]],np.float32)
    return cv2.warpAffine(B_,M,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
class Scene:
    aa='5'
    def cam(s,eye,tgt,fov,roll=0.,near=.05,far=9e3):return dict(eye=np.array(eye,float),tgt=np.array(tgt,float),fov=float(fov),roll=float(roll),near=near,far=far)
# ------------------------------------------------------------------ 1 rama
class Branch(Scene):
    aa='8'
    def build(s,S):
        s.S=S;B.tex_common(S);lf=G.leaf(34,10,wav=.045,curl=.45);r=np.random.default_rng(1)
        br=[((-12,1.2,2.2),(12,-1.,-.2),1.0,3,8),((-13,9,-3.5),(10,7,-1.5),.8,5,6),((-6,13,8),(14,11,5),1.,8,6),((-14,-6.5,9.2),(3,-7.0,8.),.8,12,5)]
        BK=[];LL=[];CC=[]
        for a,b,sg,sd,nn in br:
            bk,L_,CH=B.make_branch(a,b,sg,sd,nn=nn,Lf=6.8,dens=10,cher=sd!=12);BK.append(bk);LL.append(L_)
            if len(CH[0]):CC.append(CH)
        S.add('bk',G.merge(BK),'bark');L=[np.concatenate([q[i] for q in LL]) for i in range(3)];S.add('lf',G.inst(lf,*L,uvtile=(2,2,r.integers(0,4,len(L[0])))),'leaf')
        H=[np.concatenate([q[i] for q in CC]) for i in range(3)]
        j=np.argmin(np.linalg.norm((H[0]-[.6,-1.6,-.9])*[1,1,1],axis=1));s.p0=H[0][j].copy();s.Rf=H[1][j].copy();k=np.arange(len(H[0]))!=j;H=[h[k] for h in H]
        S.add('ch',G.inst(G.cherry(44,28),*H,uvtile=(4,2,r.integers(0,8,len(H[0])))),'cherry')
        S.add('drop',G.inst(G.cherry(72,44),[(0,0,0)],np.eye(3)[None],1.,uvtile=(4,2,[1])),'cherry')
        s.sun=(-.46,-.74,.44);s.sm=S.shadow(s.sun,(0,2,0),17);s.B=None
    def frame(s,t,k):
        # congelado 1.74-2.20
        T_=t if t<1.74 else 1.74 if t<2.20 else 1.74+(t-2.20)
        q=max(0,T_-1.80);f=.42*q*q+.10*q;f=min(f,.42*1.8**2+.18+1.6*max(0,q-1.8)) # cámara lenta
        p=s.p0+np.array([0.05*q,-.55*ease(0,1.2,q),-f*3.3]);s.S.pose('drop',p,s.Rf@G.rot(q*.8,q*.55,q*.3))
        zf=1-.10*ease(1.72,1.80,t)*(1-ease(2.2,2.7,t))
        eye=path(T_,(0,(4.2,-17,3.2)),(1.6,(1.4,-13.2,1.0)),(2.4,(.9,-12.2,.2)),(4.4,(-.6,-11.2,-2.2)),(5.9,(-1.2,-12.,-6.0)),(6.6,(-1.0,-13,-2.0)))+hand(t,.10)
        tg=path(T_,(0,(0,0,.2)),(1.7,(.3,0,-.4)),(2.6,(.3,0,-1.4)),(5.6,(.2,0,-7.2)),(6.05,(.2,0,-5.5)),(6.6,(.2,0,14)))
        if q>.2 and T_<5.6:tg=tg*(1-.75*ease(.2,1.2,q))+np.array([p[0],0,p[2]+.6])*.75*ease(.2,1.2,q)
        fd=np.linalg.norm(eye-(p if q>.1 else np.array([.4,-1.5,-.6])))
        rk=1-ease(0,.8,t);fd=fd*(1+.45*rk)  # rack focus de entrada
        B_=s.B if s.B is not None else back('plant')
        s.B=B_
        return dict(s.cam(eye,tg,34*zf,.03*np.sin(t*.7)),sm=s.sm,anchors=dict(cereza=p),look=dict(sun=s.sun,sunc=(2.8,2.0,1.25),amb=(.44,.52,.64),ground=(.30,.30,.16),sky=SKYD,ao=1.0,focus=fd,apert=26,maxc=30,rays=.55,bump=.25,bk=('plant',eye[0]*26-60,-eye[2]*26-tg[2]*18+40,1.0)))
# ------------------------------------------------------------------ paisajes
def trees(S,la,pts,seed=1,n=''):
    b,l=LD.tree(seed,nl=520,L=1.15);T0=np.array([(x,y,la.H(x,y)-.1) for x,y in pts]);Q=np.stack([G.rot(0,0,i*1.7) for i in range(len(pts))]);z=np.array([.8+.45*((i*37)%10)/10 for i in range(len(pts))])
    S.add('tb'+n,G.inst(b,T0,Q,z),'bark');S.add('tl'+n,G.inst(l,T0,Q,z),'leaf')
class FlagLand(Scene):
    """bandera entre montañas y cafetal"""
    def __init__(s,cc,seed,sunv,skyv,mode,fog):s.cc,s.seed,s.sun,s.skyv,s.mode,s.fog=cc,seed,sunv,skyv,mode,fog
    def build(s,S):
        s.S=S;B.tex_common(S);s.la=la=LD.Land(s.seed,520 if s.cc=='co' else 400);S.mat('land%d'%s.seed,la.texture(),.05);S.add('land',la.mesh(),'land%d'%s.seed)
        s.fx=.9;s.fy=15.;s.gz=float(la.H(s.fx,s.fy));LD.plantation(S,la,s.seed,avoid=lambda P:(np.hypot(P[:,0]-s.fx+2.2,P[:,1]-s.fy)>1.6))
        trees(S,la,[(-13,36),(16,46),(-22,64),(28,78),(8,96),(-9,110)],s.seed)
        s.up=LD.flagpole(S,'f',s.cc);s.up(0,(s.fx-2.4,s.fy,s.gz));s.sm=S.shadow(s.sun,(0,22,s.gz),34)
    def frame(s,t,k):
        g=s.gz
        if s.mode=='co':     # vuelo entre neblina, la bandera se despliega
            eye=path(k,(0,(5.5,-7,g+3.4)),(1,(-.6,-1.5,g+6.6)));tg=path(k,(0,(.2,14,g+7.3)),(1,(-.1,15,g+7.6)));unf=.15+.85*ease(.05,.75,k);fov=44;fd=17
        elif s.mode=='hn':   # travelling rasante sobre las hileras y sube
            eye=path(k,(0,(-3.6,-8.5,g+2.7)),(.5,(-1.5,-4.,g+3.2)),(1,(.6,-1.0,g+5.6)));tg=path(k,(0,(-.4,14,g+4.6)),(1,(.2,15,g+7.2)));unf=.9;fov=48;fd=path(k,(0,6.),(.45,7.),(.8,16.),(1,16.))
        else:                # héroe: giro suave alrededor de la bandera
            eye=path(k,(0,(4.4,1.,g+6.8)),(1,(-1.8,.2,g+7.6)));tg=(.2,15,g+7.3);unf=1.;fov=43;fd=15
        s.up(t,(s.fx-2.4,s.fy,g),yaw=.22+.08*np.sin(t*.6),unf=unf,seed=s.seed)
        return dict(s.cam(eye+hand(t,.07),tg,fov,.015*np.sin(t),near=.3),sm=s.sm,anchors=dict(bandera=(s.fx+2.2,s.fy,g+7),campo=(2.6,11,s.la.H(2.6,11)+1.8),monte=(60,420,s.la.H(60,420)+20)),
            look=dict(sun=s.sun,sunc=(2.9,2.05,1.2),sky=s.skyv,ao=.8,focus=float(fd),apert=5 if s.mode!='hn' else 7,maxc=16,rays=.55,fog=s.fog,bump=.3))
FOG_CO='co'
FOG_HN='hn'
FOGS=dict(co=[.00085,-18,95,.19,.36,.62,1.25,.90,.58,1.3,.0021,24],hn=[.0007,-20,95,.20,.41,.66,1.2,.95,.68,1.1,.0019,30])
class ThreeFlags(Scene):
    """tres banderas a la misma altura y tamaño frente a las montañas. mode: 'rise' (gancho) o 'vote' (pregunta final)"""
    def __init__(s,mode):s.mode=mode
    def build(s,S):
        s.S=S;B.tex_common(S);s.la=la=LD.Land(6,400);S.mat('land6',la.texture(),.05);S.add('land',la.mesh(),'land6')
        s.X=(-3.05,-.0,3.05);s.y=17.;s.gz=float(max(la.H(x,s.y) for x in s.X));LD.plantation(S,la,6,rows=(3,120),avoid=lambda P:np.abs(P[:,1]-s.y)>1.7)
        trees(S,la,[(-15,40),(18,50),(-24,70),(30,84),(4,100)],6)
        s.up=[LD.flagpole(S,c,c,h=8.6,L=2.72) for c in('co','br','hn')]
        for u,x in zip(s.up,s.X):u(0,(x-1.36,s.y,s.gz))
        s.sun=(-.45,.86,.30) if s.mode=='rise' else (.40,.88,.24);s.sm=S.shadow(s.sun,(0,22,s.gz),34)
    def frame(s,t,k):
        g=s.gz
        if s.mode=='rise':eye=path(k,(0,(.8,-5,g+1.9)),(.45,(.4,-3.4,g+5.6)),(1,(0,-4.3,g+6.6)));tg=path(k,(0,(.2,15,g+3.0)),(.5,(0,17,g+7.0)),(1,(0,17,g+7.6)));fov=47
        else:eye=path(k,(0,(2.4,-5.6,g+6.3)),(.35,(.9,-4.8,g+6.5)),(.8,(-.7,-4.1,g+6.7)),(1,(-1.0,-3.8,g+6.7)));tg=path(k,(0,(0,17,g+6.9)),(1,(0,17,g+7.1)));fov=47
        for i,(u,x) in enumerate(zip(s.up,s.X)):u(t+i*.21,(x-1.36,s.y,g),yaw=.16,unf=1.,seed=i*1.3)
        an={c:(x+.05,s.y,g+6.35) for c,x in zip(('co','br','hn'),s.X)}
        return dict(s.cam(eye+hand(t,.05),tg,fov,.01*np.sin(t),near=.3),sm=s.sm,anchors=an,look=dict(sun=s.sun,sunc=(2.9,2.05,1.2),sky=SKY_CO if s.mode=='rise' else sky((1.0,.60,.36),(.14,.26,.55),(1.35,.78,.38),.85),ao=.8,focus=19.,apert=5,maxc=16,rays=.6,fog=FOG_CO,bump=.3))
class PlantBack(Scene):
    """toma de cafetal que se reutiliza como fondo desenfocado"""
    aa='8'
    def __init__(s,n):s.n=n
    def build(s,S):
        s.S=S;B.tex_common(S);la=LD.Land(4,380);S.mat('land4',la.texture(),.05);S.add('land',la.mesh(),'land4');s.g=float(la.H(0,0))
        LD.plantation(S,la,4,rows=(4,110),k_=.6,xr=20);trees(S,la,[(-11,24),(13,30),(-20,52),(22,60),(3,80)],4);s.sun=(-.5,.8,.34);s.sm=S.shadow(s.sun,(0,22,s.g),38)
# ------------------------------------------------------------------ 2 y 9 cereza por dentro
def shell(outer,inner,nu=64,nv=26):
    """casquete z>=0 con grosor: outer/inner = función(u,v)->xyz"""
    a=G.grid(nu,nv,outer);b=G.grid(nu,nv,inner);n=nu+1;m=nv+1;k=len(a['v'])
    i=np.arange(n)*m;rim=np.stack([i[:-1],i[1:],i[1:]+k,i[:-1]+k],-1);V=np.concatenate([a['v'],b['v'],a['v'],b['v']]);uv=np.concatenate([a['uv'],b['uv'],a['uv'],b['uv']])
    return G.M(a['v'],a['f'],a['uv']),G.M(np.concatenate([b['v'],a['v'],b['v']]),np.concatenate([b['f'],rim%k+np.where(rim>=k,2*k,k)]),np.concatenate([b['uv'],a['uv'],b['uv']]))
def ell(rx,ry,rz,top=True,p=1.):
    def fn(u,v):
        a=u*2*np.pi;h=v*np.pi/2;z=np.sin(h)*rz;q=np.cos(h)**p
        w=1+.012*np.sin(3*a+1)+.012*np.sin(2*a);return rx*q*np.cos(a)*w,ry*q*np.sin(a)*w,(z if top else -z)
    return fn
def drop(l=1.,r=.10):return G.lathe([(.001,-l),(r*.7,-l+r*.35),(r,-l+r*1.1),(r*.75,-l+r*2.2),(r*.33,-l*.55),(r*.22,-l*.25),(r*.5,-.02),(.001,.02)],20)
class Inside(Scene):
    aa='8'
    def __init__(s,mode):s.mode=mode
    def build(s,S):
        s.S=S;B.tex_common(S)
        up=T.cherry_tex(0,3);S.mat('skin',up,.40);pk=T.tint(T.bean_tex('wet',5),(.86,.30,.22),.6,1.6);S.mat('skin_in',pk,.28)
        yy,xx=np.mgrid[0:512,0:512]/512.;fb=.5+.5*np.sin(xx*2*np.pi*46+3*T.noise(512,512,5,8));n_=T.noise(512,512,14,4)
        fl=T.lerp([.86,.30,.20],[.97,.60,.40],np.clip(.15+.35*fb+.6*n_,0,1));S.mat('pulp',(np.clip(fl,0,1)*255).astype(np.uint8),.40)
        S.mat('parch',T.bean_tex('parch',2,512,512),.16);S.mat('seed',T.bean_tex('green',4,512,512),.30);S.mat('honey',(1.,.74,.22),.83)
        for n,top in(('U',True),('D',False)):
            def uvf(m,flip):m['uv']=np.c_[m['uv'][:,0],(.5+.5*m['uv'][:,1]) if flip else (.5-.5*m['uv'][:,1])];return m
            a,b=shell(ell(.76,.73,.86,top),ell(.705,.675,.80,top));S.add('skin'+n,uvf(a,top),'skin');S.add('skini'+n,b,'skin_in')
            a,b=shell(ell(.695,.665,.79,top),ell(.50,.45,.66,top));S.add('pulp'+n,G.merge([a,b]),'pulp')
        # corona del ombligo y pedúnculo
        S.add('omb',G.lathe([(.001,-.80),(.09,-.80),(.12,-.885),(.17,-.875),(.20,-.83)],40),'bark');S.add('ped',G.tube([[0,0,.80],[.02,0,1.0],[.10,.02,1.22],[.22,.05,1.40]],[.06,.045,.045,.06],14,1.),'bark')
        # semillas verticales, caras planas enfrentadas (plano x=0)
        be=G.bean(56,36);Rb=lambda sg:G.rot(0,0,0 if sg>0 else np.pi)@np.array([[0,0,1.],[0,1,0],[-1,0,0]])
        s.sg={'L':-1,'R':1}
        for n,sg in s.sg.items():
            m=G.xf(be,(0,0,0),Rb(sg),.93);S.add('seed'+n,m,'seed')
            o=G.xf(be,(0,0,0),None,1.);v=o['v'].copy();c=np.array([0,0,.12])
            pa=G.xf(dict(o,v=(v-c)*[1.06,1.09,1.13]+c),(0,0,0),Rb(sg));S.add('parch'+n,pa,'parch')
            # pergamino abierto: solo la mitad de atrás/exterior
            u_=pa['uv'][pa['f']].mean(1)[:,0];f=pa['f'][u_<.5];S.objs['parch'+n].hide_render=False
            S.add('parchO'+n,dict(pa,f=f),'parch')
            ho=G.xf(dict(o,v=(v-c)*[1.17,1.24,1.36]+c),(0,0,0),Rb(sg));q=ho['v'];q+= .022*np.stack([np.sin(q[:,2]*9+q[:,1]*7),np.cos(q[:,0]*11+q[:,2]*8),np.sin(q[:,1]*10)*.6],-1);S.add('honey'+n,ho,'honey')
        s.dr=[]
        r=np.random.default_rng(4)
        for i in range(10):
            S.add(f'dr{i}',drop(1.,.10+.03*r.uniform()),'honey');s.dr.append((r.choice([-1,1]),r.uniform(-.32,.32),r.uniform(-.25,.25),r.uniform(0,1),r.uniform(.7,1.25)))
        s.hon=['honeyL','honeyR']+[f'dr{i}' for i in range(10)];s.sun=(-.55,-.50,.66);s.B=None
    def frame(s,t,k):
        S=s.S
        if s.mode=='open':
            e=ease(9.75,10.75,t);e2=ease(10.7,11.5,t);h=ease(12.3,13.0,t);t0=t-9
            zoom=ease(12.4,13.4,t);dr=ease(13.6,14.4,t)
        else:
            q=t;e=1-ease(56.35,57.05,q);e2=1-ease(56.0,56.6,q);h=0;zoom=0;dr=0;t0=t-52
        fl=.05*np.sin(t*1.7);xt=1.7*ease(12.3,13.2,t) if s.mode=='open' else 0.;DD=2.25+xt
        z={'U':1,'D':-1}
        for n,g in z.items():
            a=(DD*e+fl*e)*g;b=((1.33+xt)*e-fl*e)*g
            for m in('skin','skini'):S.pose(m+n,(0,0,a),G.rot(.42*e*(1 if g>0 else -1),.10*e*g,e*.5*g))
            S.pose('pulp'+n,(0,0,b),G.rot(.36*e*(1 if g>0 else -1),-.10*e*g,-e*.4*g))
        Ru=G.rot(.42*e,.10*e,e*.5);S.pose('ped',(0,0,DD*e+fl*e),Ru);S.pose('omb',(0,0,-DD*e-fl*e),G.rot(-.42*e,-.10*e,-e*.5))
        for n,g in s.sg.items():
            x=(.02+.50*e+.12*e2)*g;yw=.75*e*g   # giran para enseñar el surco
            Rz=G.rot(0,0,yw+.10*np.sin(t*.9)*e);S.pose('seed'+n,(x,0,.05*np.sin(t*1.9+g)*e),Rz)
            S.show('parch'+n,e2<.02);S.show('parchO'+n,e2>=.02);S.pose('parch'+n,(x,0,0),Rz);S.pose('parchO'+n,(x+1.05*e2*g,.10*e2,.04*np.sin(t*1.6+g)*e),Rz)
            # la miel cubre las semillas; luego se escurre
            S.pose('honey'+n,(x,0,.05*np.sin(t*1.9+g)*e-.05*dr),Rz)
        an={'cascara':(-.55,-.35,DD*e+.35),'miel':(.88,-.35,.05),'semillas':(-.55,-.45,.1)}
        for i,(g,y,x,ph,sp) in enumerate(s.dr):
            c=((t*.42*sp+ph)%1);l=.25+1.15*c;S.show(f'dr{i}',dr>.02 or h>.3);S.pose(f'dr{i}',(.62*g+x*.8,y*.7-.12,-.50-.10*c),None,1.);S.objs[f'dr{i}'].scale=(1-.35*c,1-.35*c,l*max(h,dr))
        orb=(t0-1)*.21-.35
        D=path(t,(8.4,3.2),(9.2,7.),(9.8,10.6),(10.7,13.6),(12.3,13.0),(13.5,7.4),(15.,6.4),(17.6,5.2)) if s.mode=='open' else path(t,(55.3,13.8),(56.3,13.4),(57.1,10.),(58.8,7.8))
        cz=path(t,(8.4,0),(9.7,.25),(10.6,.55),(12.3,.5),(13.5,-.30),(17.4,-.40)) if s.mode=='open' else path(t,(55.3,.55),(56.3,.5),(57.1,.05),(58.8,0))
        el=path(t,(8.4,.12),(10.8,.20),(12.4,.05),(13.5,.10),(17.4,-.05)) if s.mode=='open' else .10
        orb=orb if s.mode=='open' else .5-(t-55.3)*.24
        eye=np.array([D*np.sin(orb),-D*np.cos(orb),D*el+cz])+hand(t,.02*D/6)
        on=s.hon if s.mode=='open' and (e>.02) else None
        for n in s.hon:S.show(n,False)
        dark=1-.75*ease(57.3,58.4,t) if s.mode!='open' else 1.
        d=dict(s.cam(eye,(0,0,cz),41,.02*np.sin(t*.8)),dynsm=((0,0,0),5.2),anchors=an,look=dict(sun=s.sun,sunc=tuple(np.array((2.9,2.1,1.35))*dark),amb=tuple(np.array((.40,.48,.62))*dark),ground=tuple(np.array((.30,.22,.12))*dark),sky=SKYD,ao=.45,focus=float(D-.35),apert=9 if D>8 else 7,maxc=14,rays=.55*dark,bump=.35,bk=('plant',orb*420,-el*200,1.0),dark=dark))
        if on:d['over']=[(on,dict(a=.10,fr=.42,tint=(1.0,.87,.50),refr=26.,hl=1.5,z=0))]
        return d
