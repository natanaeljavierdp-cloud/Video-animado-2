"""Paisaje cafetero: montañas, terrazas de cafetos, árboles, banderas en asta (metros)."""
import numpy as np,geo as G,tex as T,cv2
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
class Land:
    def __init__(s,seed=0,amp=620,kind='mont'):s.seed,s.amp,s.kind=seed,amp,kind
    def H(s,x,y):
        x=np.asarray(x,float);y=np.asarray(y,float);d=np.hypot(x*.75,y);k=s.seed
        near=G.fbm(x/70+k,y/70,3,k)*9-4.5;near=near*ss(8,60,d)
        val=-46*ss(45,330,y)
        r=G.ridged(x/1500+k*3.3+.12*G.fbm(x/400,y/400,3,k),y/1500+1.7,5,k+5)**1.15;r=r+.20*(G.ridged(x/260,y/260,5,k+2)-.4);far=r*s.amp*1.05*ss(260,1500,d)*(1+.55*ss(1500,3600,d))
        mid=(G.ridged(x/420+k,y/420,5,k+31)*75)*ss(110,380,d)*(1-.6*ss(1000,2200,d))
        return near+val+far+mid
    def mesh(s,nu=330,nv=330,y0=-14,y1=5200):
        def fn(u,v):
            y=y0+(y1-y0)*(np.exp(v*6.2)-1)/(np.exp(6.2)-1);x=(u-.5)*2*(26+(y-y0)*.62);return x,y,s.H(x,y)
        s.fn=fn;return G.grid(nu,nv,fn)
    def texture(s,n=3072):
        import os
        f=f'{T.R}/cache_landf{s.seed}.npy'
        if not os.path.exists(f):np.save(f,s._tex(n))
        return np.load(f)
    def _tex(s,n):
        u,v=np.meshgrid(np.linspace(0,1,n),np.linspace(1,0,n));y=-14+5214*(np.exp(v*6.2)-1)/(np.exp(6.2)-1);x=(u-.5)*2*(26+(y+14)*.62)
        f=G.fbm(x/55+3,y/55,6,s.seed+3);f2=G.fbm(x/9,y/9,5,s.seed+8);f3=G.fbm(x/2.2,y/2.2,4,s.seed+4)
        g=T.lerp([.05,.17,.045],[.17,.37,.10],np.clip(f2*1.1+f*.6-.45,0,1));g=g*(.55+.9*np.clip(f3,0,1))[...,None]
        # parcelas de café en hileras sobre las lomas medias
        pc=G.fbm(x/170,y/170,3,s.seed+50);st=.5+.5*np.sin((x*np.cos(pc*9)+y*np.sin(pc*9))*2*np.pi/7.)
        mk=ss(.50,.56,pc)*ss(60,160,y)*(1-ss(900,1700,y));g=T.lerp(g,T.lerp([.22,.28,.10],[.07,.19,.045],ss(.35,.6,st)),mk*.75)
        k=ss(.62,.68,G.fbm(x/240+9,y/240,3,s.seed+77))*ss(150,400,y)*(1-ss(1800,3200,y));g=T.lerp(g,np.array([.24,.36,.10])*np.ones_like(g)*(.7+.6*f2[...,None]),k*.6)
        rg=G.ridged(x/330+4,y/330,5,s.seed+31);rk=G.ridged(x/90,y/90,4,s.seed+6);far=ss(200,500,y);g=g*(1-far*(1-np.clip(.55+.9*rg*(.6+.7*rk),.42,1.5)))[...,None];fk=far[...,None];lm=g.mean(-1,keepdims=True);g=g*(1-fk)+fk*(lm+(g-lm)*.80)*np.array([.98,1.0,.98])*1.55
        # suelo cercano
        E=T.acg('Ground067').astype(np.float32)/255;Q=T.acg('Ground037').astype(np.float32)/255
        def sm(I,sc):return cv2.remap(I,((x/sc)%1*1023).astype(np.float32),((y/sc)%1*1023).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        e=sm(E,3.1)*.85;q=sm(Q,4.3)*[.55,.72,.5];e=T.lerp(e,q,ss(.42,.6,f2));g=T.lerp(g,e,(1-ss(30,130,y)))
        return (np.clip(g,0,1)*255).astype(np.uint8)
def bush(nl,L,seed,res=(5,2),h=1.9,r=.95):
    g=np.random.default_rng(seed);z=g.uniform(.08,1,nl)**.8;a=g.uniform(0,2*np.pi,nl);ra=r*(1-.72*z**1.6)*np.sqrt(g.uniform(.30,1,nl))
    P=np.c_[ra*np.cos(a),ra*np.sin(a),z*h*.96+.05];d=np.c_[np.cos(a),np.sin(a),g.uniform(-.10,1.0,nl)];d+=g.normal(size=d.shape)*.28
    lf=G.leaf(*res,wav=.03,curl=.45,W=.46);return G.inst(lf,P,G.look_rot(d),L*g.uniform(.7,1.2,nl),uvtile=(2,2,g.integers(0,4,nl)))
def tree(seed,h=9,nl=900,L=.9):
    g=np.random.default_rng(seed);ms=[];P=[];pts=np.array([[0,0,0],[.12*h*.2,0,h*.3],[.0,.1,h*.6],[.1,0,h*.8]]);tr=G.tube(pts,[.22,.17,.12,.06],8,.3)
    c=[(g.normal()*h*.20,g.normal()*h*.20,h*g.uniform(.62,1.0),h*g.uniform(.15,.26)) for _ in range(9)]
    for x,y,z,r in c:
        n=nl//9;q=g.normal(size=(n,3));q/=np.linalg.norm(q,axis=1)[:,None];P.append(np.c_[np.array([x,y,z])+q*r*g.uniform(.6,1,n)[:,None]*[1.2,1.2,.75],q])
        ms.append(G.tube([[0,0,h*.45],[x*.5,y*.5,h*.6],[x,y,z]],[.10,.07,.03],6,.3))
    P=np.concatenate(P);lf=G.leaf(3,2,wav=.02,curl=.8,W=.5);return G.merge([tr]+ms),G.inst(lf,P[:,:3],G.look_rot(P[:,3:]+g.normal(size=(len(P),3))*.5),L*g.uniform(.6,1.2,len(P)),uvtile=(2,2,g.integers(0,4,len(P))))
def pole(h=9.,r=.07,k=1.):
    r=r*k;a=np.linspace(.02,np.pi-.02,12);return G.merge([G.lathe([(r*1.25,0),(r*1.2,h*.02),(r,h*.05),(r*.8,h)],16),G.xf(G.lathe([(.13*np.sin(q),-.13*np.cos(q)) for q in a],20),(0,0,h+.12*k),None,k),G.xf(G.cyl(.55,.35,24),(0,0,-.12*k),None,k),G.xf(G.cyl(.32,.55,24),(0,0,0),None,k)])
def plantation(s,land,seed=1,rows=(5,150),avoid=None,xr=15,k_=.36,row=3.3,step=1.5,near=13,mid=34,c0=(0,-6)):
    """cafetos en hileras siguiendo la loma; 3 niveles de detalle, con cerezas en los cercanos"""
    g=np.random.default_rng(seed);P=[]
    W=xr+rows[1]*k_
    for x in np.arange(-W,W,row):
        y=np.arange(max(rows[0],(abs(x)-xr)/k_),rows[1],step);y=y[g.uniform(size=len(y))<np.clip(1.25-y/160,.45,1)]
        if len(y):P.append(np.c_[x+1.5*np.sin(y/19+seed)*np.clip(y/30,0,1)+g.normal(size=len(y))*.12,y+g.normal(size=len(y))*.15])
    P=np.concatenate(P)
    if avoid is not None:P=P[avoid(P)]
    z=land.H(P[:,0],P[:,1]);d=np.hypot(P[:,0]-c0[0],P[:,1]-c0[1])-6;sc=g.uniform(.9,1.3,len(P))
    n=len(P);R=G.rot()[None].repeat(n,0)*1.;a=g.uniform(0,6.28,n);R=np.stack([G.rot(0,0,q) for q in a]);X=np.c_[P,z-.05]
    for nm,m,mk in(('bA',[bush(300,.38,k,(4,2)) for k in range(3)],d<near),('bB',[bush(90,.60,k+9,(3,2)) for k in range(3)],(d>=near)&(d<mid)),('bC',[bush(26,1.05,k+20,(2,2)) for k in range(3)],d>=mid)):
        ms=[]
        for k in range(3):
            j=np.where(mk&(np.arange(n)%3==k))[0]
            if len(j):ms.append(G.inst(m[k],X[j],R[j],sc[j]))
        if ms:s.add(nm+str(seed),G.merge(ms),'leaf')
    j=np.where(d<near)[0]
    if len(j):
        m=9;o=np.repeat(j,m);q=len(o);zz=g.uniform(.2,.8,q);a=g.uniform(0,6.28,q);r=.92*(1-.7*zz**1.6)*g.uniform(.75,1.02,q)
        C=X[o]+np.c_[r*np.cos(a),r*np.sin(a),zz*1.8]*sc[o][:,None];C=np.concatenate([C+g.normal(size=C.shape)*.030 for _ in range(4)])
        s.add('chB'+str(seed),G.inst(G.lathe([(.001,-.85),(.55,-.55),(.72,0),(.55,.55),(.001,.85)],7),C,G.rand_rot(len(C),g),.021,uvtile=(4,2,g.integers(0,8,len(C)))),'cherry')
    return X
def flagpole(s,name,cc,h=9.,L=4.5,k=1.):
    """registra asta+bandera; devuelve función de actualización"""
    if 'polem' not in s.mats:s.mat('polem',T.tint(T.acg('Metal063'),(.62,.62,.60),.3),.6)
    if 'fl_'+cc not in s.mats:s.mat('fl_'+cc,T.flag(cc),.99)
    s.add(name+'_p',pole(h,k=k),'polem');f=G.flag(0);s.add(name+'_f',f,'fl_'+cc)
    def up(t,pos,yaw=0.,unf=1.,seed=0.,wind=1.):
        H=L/1.5;m=G.flag(t,L,H,unf,seed,wind=wind);R=G.rot(0,0,yaw);v=m['v']@R.T+np.array(pos)+[0,0,h-H-.15]+R@np.array([.07,0,0]);s.verts(name+'_f',v);s.pose(name+'_p',pos)
    return up
