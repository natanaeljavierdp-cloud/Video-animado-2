"""Rama de café: escena del gancho"""
import numpy as np,geo as G,tex as T
def tex_common(s):
    s.mat('cherry',T.atlas([T.cherry_tex(a,i) for i,a in enumerate([0,.05,.0,.12,0,.22,.03,.08])],4),.40)
    s.mat('leaf',T.atlas([T.leaf_tex(4,(.085,.26,.04),1),T.leaf_tex(5,(.11,.31,.05),2),T.leaf_tex(1,(.075,.22,.045),3),T.leaf_tex(2,(.13,.34,.06),4)],2),.28)
    s.mat('bark',T.bark(),.08)
def make_branch(p0,p1,sag,seed,nn=7,Lf=6.4,cher=True,skip=None,dens=9,cu=40,cv=26,leaf_res=(16,8)):
    """devuelve mallas (corteza, hojas, cerezas, tallos) en cm"""
    r=np.random.default_rng(seed);p0=np.array(p0,float);p1=np.array(p1,float);t=np.linspace(0,1,60);P=p0+(p1-p0)*t[:,None];P[:,2]-=sag*4*t*(1-t)-0;P+=np.c_[np.sin(t*9+seed)*.18,np.cos(t*7+seed)*.15,np.sin(t*11)*.12]
    d=(p1-p0)/np.linalg.norm(p1-p0);rad=.24*(1-.45*t);nod=np.linspace(.06,.97,nn)
    rad=rad+sum(.09*np.exp(-((t-n)/.012)**2) for n in nod);bk=[G.tube(P,rad,14,.3)]
    LT=[];LR=[];LS=[];CT=[];CR=[];CS=[]
    side=np.cross(d,[0,0,1.]);side/=np.linalg.norm(side);up=np.cross(side,d)
    for k,n in enumerate(nod):
        c=np.array([np.interp(n,t,P[:,i]) for i in range(3)])
        for sg in(-1,1):
            a=r.uniform(-.35,.35)+(k%2)*.9;q=side*sg*np.cos(a)+up*np.sin(a)*.8+d*.55+np.array([0,0,.12]);LT.append(c+q/np.linalg.norm(q)*.25);LR.append(G.look_rot(q[None],up=(0,0,1))[0]@G.rot(r.uniform(-.35,.35),r.uniform(.0,.3),0));LS.append(Lf*r.uniform(.8,1.15))
        if cher:
            m=int(dens*r.uniform(.8,1.2));ph=r.uniform(0,6)
            for j in range(m):
                a=ph+j*2*np.pi/m*(1+.0)+r.uniform(-.2,.2);ax=(j%2-.5)*1.15+r.uniform(-.12,.12);q=side*np.cos(a)+up*np.sin(a);q=q*1.+d*ax*.55+np.array([0,0,-.10]);q/=np.linalg.norm(q)
                R=G.look_rot(q[None])[0];R=np.stack([R[:,1],R[:,2],-R[:,0]] ,-1)*1.;R=np.stack([np.cross(R[:,1],R[:,2]),R[:,1],R[:,2]],-1)
                CT.append(c+d*ax*.75+q*1.17);CR.append(R);CS.append(r.uniform(.88,1.08))
    return G.merge(bk),(np.array(LT),np.array(LR),np.array(LS)),(np.array(CT) if CT else np.zeros((0,3)),np.array(CR),np.array(CS))
