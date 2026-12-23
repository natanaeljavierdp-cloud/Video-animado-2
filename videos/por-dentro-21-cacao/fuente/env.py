from bl import *
def cl(W,tex,n,rad,L,wd,seed,flat=.6,code='leaf'):
    k=('cl',tex,n,rad,L,seed); 
    if not hasattr(W,'cache'): W.cache={}
    if k not in W.cache: W.cache[k]=W.me('cl',*cluster(n,rad,L,wd,seed,flat),W.mat(tex,code))
    return W.cache[k]
def cached(W,k,fn):
    if not hasattr(W,'cache'): W.cache={}
    if k not in W.cache: W.cache[k]=fn()
    return W.cache[k]
def podlo(W,c): return cached(W,('podlo',c),lambda:W.me('pod_'+c,*pod(2,.42,40,18),W.mat('pod_'+c,.24)))
def podme(W,c): return cached(W,('pod',c),lambda:W.me('pod_'+c,*pod(2,.42,80,48),W.mat('pod_'+c,.24)))
def bigtree(W,loc,h=14,seed=0,r=.55,layer='bg',canopy=6,tex='leaf_dark'):
    g=R(seed)
    def tr():
        n=16; z=np.linspace(0,h,n); p=np.stack([np.cumsum(g.normal(size=n))*.10,np.cumsum(g.normal(size=n))*.10,z-.3],1); V,F,U=tube(p,r*(1-.45*z/h)+r*1.0*np.exp(-z/.7),20,3,h/3); return W.me('trunk',V,F,U,W.mat('bark' if seed%2 else 'bark2'))
    W.ob(cached(W,('bt',seed%4,h),tr),layer,loc,(0,0,g.random()*6))
    for i in range(canopy):
        a=g.random()*6.3; q=g.uniform(.6,3.2); W.ob(cl(W,tex,110,1.7,.75,.34,i%4),layer,(loc[0]+q*math.cos(a),loc[1]+q*math.sin(a),loc[2]+h*g.uniform(.72,1.02)),(g.normal()*.2,g.normal()*.2,g.random()*6),g.uniform(.9,1.5))
    for i in range(2): # lianas
        a=g.random()*6.3; q=np.linspace(0,1,14); x=np.array(loc)+[math.cos(a)*1.2,math.sin(a)*1.2,0]; P=np.stack([x[0]+q*.8*math.cos(a+1),x[1]+q*.8*math.sin(a+1),loc[2]+h*(.8-2.6*q*(1-q))],1); W.ob(W.me('liana',*tube(P,.025,6,1,9),W.mat('bark')),layer)
def cacaotree(W,loc,seed=0,h=3.2,pods=('orange','red'),layer='bg',npods=7,podL=.42,leaf='leaf_cacao',big=1.):
    g=R(seed); p0=np.array(loc,float); n=12; z=np.linspace(0,1,n)
    bend=np.stack([np.sin(z*2+seed)*.12*h*.4,np.cos(z*1.7+seed)*.10*h*.4,z*h*.55-.1],1); bend[:,:2]-=bend[0,:2]
    P=[tube(bend,.10*big*(1-.3*z)+.06*np.exp(-z*9),14,2,4)]; tops=[]
    for i in range(5):
        a=i*2*pi/5+g.normal()*.3; q=np.linspace(0,1,9); L=h*g.uniform(.45,.6); b=np.stack([q*L*.7*math.cos(a),q*L*.7*math.sin(a),q*L*.75-.12*L*q*q],1)+bend[-1]; P.append(tube(b,.055*big*(1-.7*q)+.01,9,1,4)); tops+=[b[-1],b[5],b[7]]
    W.ob(W.me('ctrunk',*join(P),W.mat('bark')),layer,loc)
    for i,q in enumerate(tops): W.ob(cl(W,leaf,46,.62,.58,.2,20+i%5,.55),layer,tuple(p0+q),(0,0,g.random()*6),g.uniform(.85,1.25)*h/3.2)
    out=[]
    for i in range(npods):
        a=g.random()*2*pi if i else -pi/2; v=g.uniform(.3,.98); j=v*(n-1); c=np.array([np.interp(j,range(n),bend[:,m]) for m in range(3)]); d=np.array([math.cos(a),math.sin(a),0]); rr=.10*big+.5*podL*.42*2*.55
        col=pods[i%len(pods)]; o=W.ob((podlo if layer=='bg' else podme)(W,col),layer,tuple(p0+c+d*rr+[0,0,-podL*.35]),(pi+.22*math.sin(a),.22*math.cos(a),g.random()*6),podL/2*g.uniform(.85,1.1)); out.append(o)
        st=p0+c+d*rr+[0,0,podL*.14]; W.ob(W.me('stem',*tube([p0+c+d*.07,(p0+c+d*rr+st)/2+[0,0,.1*podL],st],.012*big,6),W.mat('bark')),layer)
    return out
def fern(W,loc,s=1,seed=0,layer='bg',tex='palm',n=9):
    m=cached(W,('fr',tex,seed%3),lambda:W.me('frond',*frond(1.,22,.06,.32,1.2,seed%3),W.mat(tex,'leaf'))); g=R(seed)
    for i in range(n): W.ob(m,layer,loc,(g.uniform(.35,1.0),0,i*2*pi/n+g.normal()*.2),s*g.uniform(.75,1.15))
def palmtree(W,loc,h=7,seed=0,layer='bg'):
    g=R(seed); q=np.linspace(0,1,18); b=np.stack([q*q*g.normal()*1.2,q*q*g.normal()*.8,q*h],1); W.ob(W.me('ptr',*tube(b,.16*(1-.35*q)+.012*np.sin(q*90)+.1*np.exp(-q*12),12,1,8),W.mat('bark2')),layer,loc)
    m=cached(W,('pf',),lambda:W.me('pf',*frond(2.6,30,.035,.28,1.5,1),W.mat('palm','leaf'))); top=np.array(loc)+b[-1]
    for i in range(15): W.ob(m,layer,tuple(top),(g.uniform(.0,1.15),0,i*2.399),g.uniform(.85,1.1))
    P=[xf(lathe([(.001,-.13),(.11,-.05),(.12,.03),(.001,.13)],10),(math.cos(a)*.2,math.sin(a)*.2,-.18)) for a in np.arange(6)*1.05]; W.ob(W.me('coco',*join(P),W.mat('palm')),layer,tuple(top))
def bananaplant(W,loc,s=1,seed=0,layer='bg'):
    m=cached(W,('bl',),lambda:W.me('bl',*bananaleaf(),W.mat('banana','leaf'))); g=R(seed)
    W.ob(cached(W,('bs',),lambda:W.me('bs',*lathe([(.13,-.2),(.11,.6),(.07,1.3)],12),W.mat('palm'))),layer,loc,sc=s)
    for i in range(8): W.ob(m,layer,(loc[0],loc[1],loc[2]+1.2*s),(g.uniform(.5,1.25),g.normal()*.15,i*2.4+g.normal()*.2),s*g.uniform(.75,1.05))
def litter(W,n,sx,sy,z=0.03,seed=0,L=.22,layer='bg',c=(0,0),tex='leaf_dry',hf=None):
    g=R(seed); P=[]
    for i in range(n):
        x,y=(g.random()-.5)*sx+c[0],(g.random()-.5)*sy+c[1]; _l=leaf(L*g.uniform(.6,1.3),L*.45,g.uniform(.2,1.),g.integers(8),nv=5,nu=3); P.append(xf((_l[0]*[1,1,-1],_l[1],_l[2]),(x,y,(hf(x,y) if hf else 0)+z+g.random()*.05),(g.normal()*.25,g.normal()*.25,g.random()*6.3)))
    W.ob(W.me('litter',*join(P),W.mat(tex,'leaf')),layer)
def fgleaves(W,cam_items,tex='leaf_dark'):
    """[(loc,rot,scale)] racimos en primer plano"""
    return [W.ob(cl(W,tex,26,.5,.62,.24,50+i%3),'fg',l,r,s) for i,(l,r,s) in enumerate(cam_items)]
def mountains(W,y,h,w,seed,layer='bg',tex='mount',x=0,z=-1,n=90,uv=.05,depth=None,gap=0):
    d=depth or w*.45
    def fn(X,Y,Z):
        k=np.clip((Y/d+.5)*1.7,0,1)*np.clip((.5-Y/d)*2.2,0,1); k=k**.8; N=noise2(X,Y,seed,6/w); r=1-np.abs(noise2(X,Y,seed+9,11/w)); H=h*k*(.55+.45*N+.32*r)
        if gap: H*=np.clip((np.abs(X)-gap)/(gap*1.6)+.15,.15,1)
        return H
    x_=np.linspace(-w/2,w/2,n*2); y_=np.linspace(-d/2,d/2,n); X,Y=np.meshgrid(x_,y_); Z=fn(X,Y,0); W.ob(W.me('mt',np.stack([X,Y,Z],-1).reshape(-1,3),grid(n*2,n),np.stack([X*uv,Y*uv+Z*uv],-1).reshape(-1,2),W.mat(tex)),layer,(x,y,z))
def crate(W,loc,sx=1.6,sy=1.2,sz=1.,layer='main',tex='wood',nb=4,open_front=False,rot=0):
    """cajón con tablas, postes, listones y clavos"""
    P=[];th=.05; bh=sz/nb; g=R(int(sx*100)); N=[]
    for i in range(nb):
        z=bh*(i+.5)
        for sg in(-1,1):
            P.append(xf(box(sx,th,bh*.93,.6),(0,sg*sy/2,z),(g.normal()*.006,0,0))); P.append(xf(box(th,sy-.02,bh*.93,.6),(sg*sx/2,0,z)))
            for x in(-sx/2+.1,sx/2-.1):
                for q in(-.25,.25): N.append(xf(lathe([(.001,.012),(.014,.008),(.016,0)],8),(x,-sy/2-th*.5-.055,z+q*bh),(pi/2,0,0)))
    for x in(-1,1):
        for y in(-1,1): P.append(xf(box(.09,.09,sz*1.12,.6),(x*(sx/2-.08),y*(sy/2+.045),sz*.5)))
    for i in range(6): P.append(xf(box(sx/6*.95,sy,.04,.6),(-sx/2+sx/6*(i+.5),0,.03)))
    e=W.empty(loc,(0,0,rot),layer=layer); W.ob(W.me('crate',*join(P),W.mat(tex)),layer,parent=e); W.ob(W.me('nails',*join(N),W.mat('iron','wet')),layer,parent=e); return e
def tray(W,loc,sx,sy,layer='main',legs=.0,rot=0):
    P=[box(sx,.07,.12,.6),]; P=[xf(box(sx,.06,.12,.6),(0,s*sy/2,.06)) for s in(-1,1)]+[xf(box(.06,sy,.12,.6),(s*sx/2,0,.06)) for s in(-1,1)]
    n=int(sy/.09); P+=[xf(tube([(-sx/2,0,0),(0,0,.004),(sx/2,0,0)],.022,7,.2,3),(0,-sy/2+sy*(i+.5)/n,.03)) for i in range(n)]
    P+=[xf(box(.05,sy,.05,.6),(x*sx*.3,0,-.02)) for x in(-1,1)]
    if legs: P+=[xf(box(.07,.07,legs,.6),(x*(sx/2-.05),y*(sy/2-.05),-legs/2)) for x in(-1,1) for y in(-1,1)]
    e=W.empty(loc,(0,0,rot),layer=layer); W.ob(W.me('tray',*join(P),W.mat('wood_lt')),layer,parent=e); return e
def rake(W,loc,rot,layer='main'):
    P=[tube([(0,0,0),(0,-1.1,.55),(0,-2.2,1.1)],.022,8,1,6),box(.7,.05,.09,.6)]+[xf(box(.03,.03,.1,.6),(x,0,-.08)) for x in np.linspace(-.32,.32,9)]; return W.ob(W.me('rake',*join(P),W.mat('wood_lt')),layer,loc,rot)
def sack(W,loc,s=1,seed=0,layer='main',beans=True,rot=0):
    g=R(seed); pr=[(.02,0),(.40,.0),(.49,.09),(.50,.32),(.47,.58),(.37,.80),(.33,.86),(.37,.93),(.35,.95),(.31,.88),(.30,.80)]; t=np.linspace(0,10,44); pr=np.stack([np.interp(t,range(11),[p[i] for p in pr]) for i in(0,1)],1)
    e=W.empty(loc,(0,0,rot),s,layer); W.ob(W.me('sack',*lathe(pr,56,mod=lambda a,v:1+.045*np.sin(a*3+seed+v*5)+.03*np.sin(a*7+v*6+seed)+.03*np.sin(a*19+seed)*v**2,ru=2.4,rv=2),W.mat('jute')),layer,parent=e)
    if beans: W.ob(cached(W,('sb',),lambda:W.me('sb',*beanpile(260,.31,.31,.10,.06,2),W.mat('bean_dry','semi'))),layer,(0,0,.84),parent=e)
    return e
class Bits:
    """polvo, vapor, chispas en 2D con posición 3D"""
    def __init__(s,seed=0):
        s.g=R(seed); yy,xx=np.mgrid[-1:1:128j,-1:1:128j]; r=np.hypot(xx,yy); s.puff=[]
        for k in range(5): 
            n=noise2(xx*3,yy*3,k,1.9)*.5+.5; s.puff.append((np.clip(1-r,0,1)**1.1*np.clip(n*1.4-.1,0,1)).astype(np.float32))
        s.disc=(np.clip((1-r)*7,0,1)*(.65+.35*r)).astype(np.float32); s.d=s.g.random((400,7))
    def new(s): s.b=np.zeros((1920,1080,4),np.float32); return s
    def spr(s,im,x,y,w,h,col,a,add=False):
        w=int(max(w,2));h=int(max(h,2)); x0=int(x-w/2);y0=int(y-h/2); a0,b0=max(x0,0),max(y0,0); a1,b1=min(x0+w,1080),min(y0+h,1920)
        if a1<=a0 or b1<=b0 or w>2400: return
        m=cv2.resize(im,(w,h))[b0-y0:b1-y0,a0-x0:a1-x0,None]*a; q=s.b[b0:b1,a0:a1]
        if add: q[...,:3]+=m*np.array(col,np.float32)
        else: q*=1-m; q[...,:3]+=m*np.array(col,np.float32); q[...,3:]+=m
    def dust(s,W,g,t,c,sz,n=60,col=(1,.8,.5),r=.012,a=.5,foc=None,ap=20):
        zt=np.minimum(g['main'][2],g['bg'][2])
        for i in range(n):
            d=s.d[i]; p=[c[k]+(((d[k]+t*.012*(d[k+3]-.3)*(1+k))%1)-.5)*sz[k]+.05*math.sin(t*(.6+d[k+3])+i) for k in range(3)]
            x,y,z=W.proj(p); 
            if z<.25 or not(0<x<1079 and 0<y<1919) or zt[int(y),int(x)]<z: continue
            f=960/W.P()[1]; rr=r*f/z*(.4+d[6]); co=0 if foc is None else min(ap*abs(z-foc)/z,20); R_=max(rr+co,1.6); s.spr(s.disc,x,y,2*R_,2*R_,col,a*min(1,(rr/R_)**1.2*2+.05)*(.6+.4*math.sin(t*3+i*2)),True)
    def steam(s,W,p,t,n=16,h=1.3,w=.5,a=.25,col=(.9,.88,.85),life=2.4,spread=.4,seed=0):
        for i in range(n):
            q=((t/life+i/n+seed*.13)%1); d=s.d[(i+seed*31)%400]; P=(p[0]+(d[0]-.5)*spread*2+.15*q*math.sin(t+i),p[1]+(d[1]-.5)*spread,p[2]+q*h); x,y,z=W.proj(P)
            if z<.3: continue
            f=960/W.P()[1]; S_=w*(.5+1.3*q)*f/z; s.spr(s.puff[i%5],x,y,S_,S_*1.15,col,a*math.sin(pi*q)**1.2)

def wall(W,y,w=26,h=11,n=60,seed=0,tex='leaf_dark',layer='bg',x=0,z=0,sc=(1.6,2.8)):
    """cortina de follaje al fondo"""
    g=R(seed)
    for i in range(n): W.ob(cl(W,tex,44,1.1,.8,.34,80+i%4),layer,(x+g.uniform(-w/2,w/2),y+g.uniform(-1.5,1.5),z+h*g.random()**1.1),(g.normal()*.3,0,g.random()*6),g.uniform(*sc))
