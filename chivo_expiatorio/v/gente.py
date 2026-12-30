from lib import *; from human import *
def cm(c,r=.85): return tx('Fabric030',6.,col=tuple(c),rough=r)
def person(sex='female',age='young',h=1.65,top=(.6,.1,.1),legs=(.05,.08,.18),skin=(.36,.20,.12),hair=(.02,.014,.01),shoes=(.05,.04,.04),skirt=None,race='caucasian',puff=.012,**k):
    T=[(f'{race}-{sex}-{age}',1.),(f'universal-{sex}-{age}-averagemuscle-averageweight',1.)]; o=dict(top=cm(top),legs=cm(legs),skin=pbr('piel',skin,.5,Subsurface_Weight=.08),shoes=pbr('zap',shoes,.45),hair=pbr('pelo',hair,.7),hem=.52,hairz=.925 if sex=='male' else .85,eye=pbr('ojo',(.7,.68,.64),.2),iris=pbr('iris',(.03,.015,.01),.1))
    if skirt: o['skirt']=cm(skirt)
    o.update(k); H=Human(T,o,h,puff=puff); d=H.v[:,2]<.12*h; H.foot=np.where(d)[0]; return H
def longhair(H,L=.30,col=(.02,.014,.010)):
    "melena: mechones que caen por la espalda, siguen a la cabeza"
    top=H.V[:,2].max(); hd=H.V[H.V[:,2]>top-.20]; cy=(hd[:,1].min()+hd[:,1].max())/2; g=Geo(); r=np.random.default_rng(3); R=.088
    for i in range(170):
        a=r.uniform(-.15,math.pi+.15); th=r.uniform(.15,1.); z0=top-.03-.10*th; p=[]
        rr=R*(.80+.28*th)
        for k in range(8): u=k/7; p.append((rr*1.0*math.cos(a)*(1+.10*u),cy+.01+rr*1.12*math.sin(a)*(1-.10*u)+.035*u*max(0,math.sin(a)),z0-L*u*(1-.15*abs(math.cos(a)))+.006*math.sin(9*u+i)))
        for u,v in zip(p[:-1],p[1:]): g.tube(u,v,.0095,.0085,6,False)
    return g.obj('melena',pbr('melena',col,.62),True)
def attach(o,H,b='head'):
    i=H.ix[b];R_=H.Rg[i];T_=H.Tg[i]-R_@H.head[i];m=Matrix.Identity(4)
    for a in range(3):
        for c in range(3):m[a][c]=R_[a,c]
        m[a][3]=T_[a]
    o.matrix_world=m
def reach(H,side,root,yaw,base,target,x0):
    "cinematica inversa del brazo: angulos (hombro rx, hombro ry, codo ry, codo rx) para llevar la muneca a un punto"
    from scipy.optimize import minimize
    names=H.names; chain=[]; i=H.ix['wrist.'+side]
    while i>=0: chain.append(i); i=H.par[i]
    chain=chain[::-1]
    def fk(a):
        P=dict(base); P['upperarm01.'+side]=rx(a[0])@ry(a[1]); P['lowerarm01.'+side]=ry(a[2])@rx(a[3]); R=T=None
        for i in chain:
            L=P.get(names[i],np.eye(3)); p=H.par[i]
            if p<0: R=rz(yaw)@L; T=np.array(root,float)+rz(yaw)@H.head[i]
            else: T=T+R@(H.head[i]-H.head[p]); R=R@L
        return T
    x0=np.array(x0,float); r=minimize(lambda a:np.sum((fk(a)-target)**2)*60+.02*np.sum((a-x0)**2),x0,method='Nelder-Mead',options=dict(maxiter=500)); return r.x,float(np.linalg.norm(fk(r.x)-target))
def cheer(ph,t,amp=1.):
    "celebra con los brazos arriba, saltando un poco"
    P={}; b=math.sin(t*7.5+ph)
    for d,g in(('L',1),('R',-1)):
        up=-2.35+.22*math.sin(t*7.5+ph+g*.8); P['upperarm01.'+d]=rx(up*amp)@ry(g*.62); P['lowerarm01.'+d]=rx(-.35-.25*math.sin(t*7.5+ph+g))
        P['upperleg01.'+d]=rx(-.12-.10*b)@ry(-g*.05); P['lowerleg01.'+d]=rx(.24+.20*b); P['foot.'+d]=rx(-.12-.10*b)
    P['spine03']=rz(.10*math.sin(t*3.7+ph)); P['head']=rx(-.10)@rz(.12*math.sin(t*3.1+ph)); return grip(P,.7,-.7)
