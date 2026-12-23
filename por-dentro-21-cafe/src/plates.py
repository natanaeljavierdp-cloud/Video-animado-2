"""láminas de primer plano desenfocadas (premultiplicadas, con alfa)"""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from stage import *;import comp as C,scenes as A,scenes2 as A2,scenes3 as D,sc_branch as B,geo as G,tex as T,cv2
def go(name,build,eye,tgt,fov,blur,sun=(-.5,-.55,.6),k=1.):
    S=Stage(res=(1500,1500),aa='8');A2.common(S);build(S);g=S.gbuffer(eye,tgt,fov,near=.05)
    L=C.default_look(sun=sun,sunc=(2.9,2.0,1.2),amb=(.34,.41,.54),ao=.6,back=np.zeros((1500,1500,3),np.float32));I,inf=C.render(g,L,0.)
    P=np.dstack([np.clip(I,0,3)*k,inf['al']]).astype(np.float32);P=cv2.copyMakeBorder(P,120,120,120,120,cv2.BORDER_CONSTANT)
    P=np.dstack([C.lens_blur(C.lens_blur(P[...,:3],blur),blur*.4),C.lens_blur(C.lens_blur(np.dstack([P[...,3]]*3),blur),blur*.4)[...,:1]])
    np.save(f'plate_{name}.npy',P.astype(np.float16));v=P[...,:3]+(1-P[...,3:])*.4;cv2.imwrite(f'pl_{name}.png',(np.clip(v,0,1)**(1/2.2)*255).astype(np.uint8)[::3,::3,::-1])
r=np.random.default_rng(2)
def hojas(S):
    bk,L,CH=B.make_branch((-14,0,3),(9,1,-1),1.,21,nn=6,Lf=7.5,dens=9);S.add('b',bk,'bark');S.add('l',G.inst(G.leaf(24,8,wav=.045,curl=.45),*L,uvtile=(2,2,r.integers(0,4,len(L[0])))),'leaf');S.add('c',G.inst(G.cherry(30,20),*CH,uvtile=(4,2,r.integers(0,8,len(CH[0])))),'cherry')
def solohojas(S):
    bk,L,CH=B.make_branch((-14,0,3),(9,1,-1),1.,33,nn=8,Lf=8.5,cher=False);S.add('b',bk,'bark');S.add('l',G.inst(G.leaf(24,8,wav=.045,curl=.45),*L,uvtile=(2,2,r.integers(0,4,len(L[0])))),'leaf')
def cerezas(S):
    n=130;x=r.uniform(-9,9,n);y=r.uniform(-3,3,n);z=-5+2.5*np.exp(-(x+4)**2/14)+r.uniform(-1.6,.8,n);S.add('c',G.inst(G.cherry(30,20),np.c_[x,y,z],G.rand_rot(n,r),1.,uvtile=(4,2,r.integers(0,8,n))),'cherry')
def granos(S):
    S.mat('g2',T.atlas([T.bean_tex('roast',i) for i in range(4)],2),.30);n=150;x=r.uniform(-9,9,n);y=r.uniform(-3,3,n);z=-5+2.5*np.exp(-(x-4)**2/14)+r.uniform(-1.6,.8,n);S.add('c',G.inst(G.bean(30,20),np.c_[x,y,z],G.rand_rot(n,r),1.7,uvtile=(2,2,r.integers(0,4,n))),'g2')
def saco(S):
    S.mat('yute',T.tint(T.acg('Fabric036'),(.58,.46,.30),.3,2.4),.05);S.add('s',G.xf(D.sack(5),(0,0,-6.),None,9.),'yute')
go('hojas',hojas,(0,-22,2),(0,0,0),44,20);go('verde',solohojas,(0,-22,2),(0,0,0),44,22);go('cerezas',cerezas,(0,-20,-1),(0,0,-2),44,22);go('granos',granos,(0,-20,-1),(0,0,-2),44,20);go('saco',saco,(0,-20,4),(0,0,-1),44,24)
