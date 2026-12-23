import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2,math,time,subprocess
import rk,comp as C,human as hu
from world import road,ground,ss,TX,sky,nz,Bag
import world as Wd
from PIL import Image,ImageDraw,ImageFont
R=hu.rot;X,Y,Z_=hu.X,hu.Y,hu.Z;W,H=1080,1920
A=np.array
def ez(t): t=np.clip(t,0,1);return t*t*(3-2*t)
def lp(a,b,u): return A(a,float)*(1-u)+A(b,float)*u
def path(ks,t):
    """interpolacion suave entre claves (t, valores)"""
    T=[k[0] for k in ks];V=A([k[1] for k in ks],float)
    if t<=T[0]: return V[0]
    if t>=T[-1]: return V[-1]
    i=np.searchsorted(T,t)-1;u=(t-T[i])/(T[i+1]-T[i]);n=len(T);m=lambda j:(V[min(j+1,n-1)]-V[max(j-1,0)])/(T[min(j+1,n-1)]-T[max(j-1,0)]);d=T[i+1]-T[i]
    return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*d*m(i)+(-2*u**3+3*u*u)*V[i+1]+(u**3-u*u)*d*m(i+1)
def hand(t,a=1.):   # balanceo de camara en mano
    return A([math.sin(t*1.7)+.5*math.sin(t*3.9+1),math.sin(t*1.3+2)+.4*math.sin(t*4.3),math.sin(t*2.1+.7)+.4*math.sin(t*3.3+2)])*a
def cam(e,g,lens,t=0,sh=0.,roll=0.): return rk.cam(A(e,float)+hand(t,sh),A(g,float)+hand(t+5,sh*.6),lens,roll+.004*math.sin(t*1.1))
def gz(x,y): return float(ground(A([[x]],float),A([[y]],float))[0,0])
BLK=lambda:np.zeros((H,W,3),np.float32)
FONT=rk.ROOT+'/fonts/Montserrat%5Bwght%5D.ttf'
def flick(t,k=0): return 1+.10*math.sin(t*11+k*2.1)+.07*math.sin(t*23.7+k)+.05*math.sin(t*6.1+k*4)
# ------------------------------------------------ llama
_yy,_xx=np.mgrid[0:160,0:80].astype(np.float32)
def flame_sprite(t,k,life=1.):
    x=(_xx-40)/40;y=1-(_yy/160);sw=(.10*math.sin(t*7+k*2)+.07*math.sin(t*13.3+k))*y**1.6;x=x-sw-(C.NZ[(_yy*2+t*420).astype(int)%1024,(37*k+11)%1024]-.5)*.5*y**2
    w=.50*np.clip(np.sin(np.pi*np.clip(y,0,1)**.62),0,1)**.9*(1-.25*y);d=np.clip(1-np.abs(x)/np.maximum(w,1e-3),0,1);b=ez(d*1.5)*np.clip(y*7,0,1)*np.clip((1-y)*3,0,1)
    core=ez((d-.25)*1.6)*np.exp(-((y-.36)/.30)**2);I=np.stack([b*1.25+core*1.7,b*.52+core*1.15,b*.10+core*.45+np.exp(-((y-.07)/.07)**2)*d*.45],-1);return (I*life).astype(np.float32),np.clip(b*1.4,0,1)*life
def flame(I,Zb,cam,p,t,k,h=.036,life=1.,foc=None,ap=0.):
    if life<=0.02: return I
    q=C.project(p,cam)[0]
    if q[2]<.02: return I
    hp=h*life**.6*(1+.08*math.sin(t*9+k))*cam['f']/q[2];s,a=flame_sprite(t,k,life);sc=hp/160;pad=int(min(60,(ap*cam['f']*abs(q[2]-foc)/(q[2]*foc)*.5) if foc else 0))
    w_,h_=max(3,int(80*sc)),max(4,int(160*sc))
    if w_>1600: return I
    s=cv2.resize(s,(w_,h_),interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_CUBIC);s=cv2.copyMakeBorder(s,pad*2,pad*2,pad*2,pad*2,cv2.BORDER_CONSTANT)
    if pad>1: s=C.cv2.filter2D(s,-1,C.disk(pad),borderType=cv2.BORDER_CONSTANT)
    x0=int(q[0]-w_/2)-pad*2;y0=int(q[1]-h_*.96)-pad*2;H_,W_=s.shape[:2];a0,b0=max(0,-x0),max(0,-y0);a1,b1=min(W_,W-x0),min(H_,H-y0)
    if a1>a0 and b1>b0:
        z=Zb[y0+b0:y0+b1,x0+a0:x0+a1];m=(z>q[2]-.006)[...,None];I[y0+b0:y0+b1,x0+a0:x0+a1]+=np.maximum(s[b0:b1,a0:a1],0)*m*2.0
    # halo
    r=hp*3.2;s4=8;gy,gx=np.mgrid[0:H//s4,0:W//s4].astype(np.float32);d=((gx*s4-q[0])**2+(gy*s4-(q[1]-hp*.45))**2)/(r*r);g=cv2.resize(np.exp(-d*2.2)*.16+np.exp(-d*.35)*.05,(W,H))*life*flick(t,k);return I+g[...,None]*C.f3([1.,.50,.17])
# ------------------------------------------------ figuras
FIG={}
def fig(name,h,tex):
    FIG[name]=(h,tex);d=h.build(hu.pose_stand())
    for k,(V,F,U) in d.items(): rk.mesh(f'{name}.{k}',V,F,U,TX+tex[k]+'.png')
    return [f'{name}.{k}' for k in d]
def put(name,pose,x,y,yaw=0.,t=0.,wind=0.,z=None,sway=0.,scale=1.):
    h,tex=FIG[name];d=h.build(pose,t,wind,sway=sway);M=R(Z_,yaw).T;z=gz(x,y) if z is None else z;o=[]
    for k,(V,F,U) in d.items(): rk.setv(f'{name}.{k}',V*scale@M+[x,y,z]);o.append(f'{name}.{k}')
    return o
WS={}
def world():
    if WS: return
    WS.update(Wd.build());hf=hu.Human
    fig('w',hf('f',1,1.64),dict(body='skin',robe='c_wrobe',veil='c_wveil'));fig('lot',hf('m',2,1.74,lod=1),dict(body='skin',robe='c_lot',veil='c_lotv'));fig('d1',hf('f',3,1.58,lod=1),dict(body='skin',robe='c_d1',veil='c_d1v'));fig('d2',hf('f',4,1.55,lod=1),dict(body='skin',robe='c_d2',veil='c_d2v'))
    fig('a1',hf('m',5,1.86,lod=1),dict(body='c_ang',robe='c_ang',veil='c_angv'));fig('a2',hf('m',6,1.84,lod=1),dict(body='c_ang',robe='c_ang',veil='c_angv'))
WALL=lambda:WS['wall'];HS=lambda:WS['houses'];GR=lambda:WS['ground'];RK=lambda:WS['rocks'];PB=lambda:WS['peb'];GS=lambda:WS['grass']
SUN=A([-.22,-.95,.20]);SUN/=np.linalg.norm(SUN)
NIGHT=dict(amb_up=(.040,.062,.125),amb_dn=(.030,.024,.022),sdir=SUN,scol=(2.7,1.12,.34),fogc=(.018,.027,.050),fogs=(.62,.235,.060),fogd=.0085,fogh=20.,fsun=5.)
SKY=dict(zen=(.0075,.0155,.038),hor=(.030,.040,.070),gd=(SUN[0]/.975,SUN[1]/.975),gc=(1.55,.55,.115),gw=7.,gh=.15,cl=.85,clc=(.62,.22,.065),star=.55)
DAWNS=A([.18,.93,.24]);DAWNS/=np.linalg.norm(DAWNS)
DAWN=dict(amb_up=(.070,.092,.150),amb_dn=(.040,.034,.030),sdir=DAWNS,scol=(2.5,1.42,.62),fogc=(.040,.050,.075),fogs=(.72,.40,.16),fogd=.0070,fogh=26.,fsun=4.)
SKYD=dict(zen=(.020,.036,.075),hor=(.10,.105,.13),gd=(DAWNS[0]/.947,DAWNS[1]/.947),gc=(1.45,.80,.30),gw=5.,gh=.20,cl=.8,clc=(.75,.42,.19),star=.15)
_sm={}
def smap(key,names,c,s,sz,res=4096,dp=500):
    if key not in _sm: _sm[key]=rk.shadow(names,c,s,sz,res,dp)
    return _sm[key]
_dust=np.random.RandomState(9).rand(6000,4)
def motes(I,Zb,cam,t,n=420,box=9.,col=(1.,.62,.28),size=.004,al=.5,drift=(.25,.1,.12),foc=5.,ap=.03):
    """polvo flotante en un cubo que envuelve a la camara"""
    e=cam['eye'];P=(_dust[:n,:3]*box+A(drift)*t*(.4+_dust[:n,3:4])+.10*np.sin(t*1.5+_dust[:n,3:4]*40)-e)%box-box/2+e;p=C.project(P,cam);z=p[:,2];r=size*(.5+_dust[:n,3])*cam['f']/np.maximum(z,.05);b=np.minimum(ap*cam['f']*np.abs(z-foc)/(np.maximum(z,.05)*foc)*.5,22);rr=np.sqrt(r*r+b*b)+.6
    a=al*np.clip(r*r*1.6/(rr*rr),0.012,1)*np.clip(z/.25,0,1)*np.clip((box/2-z)/1.5,0,1)*(.6+.4*np.sin(t*3+_dust[:n,3]*50));C.splat(I,Zb,p,rr,np.tile(C.f3(col),(n,1)),np.maximum(a,0),np.full(n,.8));return I
def saltair(I,Zb,cam,P,size,foc,ap,t,light=(1.05,1.08,1.12),alpha=1.): C.grains(I,Zb,P,size,cam,light=light,alpha=alpha,focus=foc,ap=ap,t=t,spin=1.2);return I
def comp(layers,bg,cam,foc,ap,mx=26.):
    """layers fondo->frente: (rgba sombreado, Z). Cada capa se desenfoca por separado"""
    I=bg;Zt=np.full((H,W),1e9,np.float32)
    for L,Z in layers:
        Zs=np.where(L[...,3]>.35,Z,1e9)
        if L is layers[0][0]: J=C.over(bg,L);J=C.dof(J,np.where(Z>1e6,3000,Z),cam['f'],foc,ap,mx);I=J
        else:
            z=np.where(L[...,3]>.02,Z,1e9);zb=cv2.erode(np.where(z>1e6,1e9,z).astype(np.float32),np.ones((5,5)));k=np.median(z[z<1e6]) if (z<1e6).any() else foc;zf=np.where(zb>1e6,k,zb);I=C.over(I,C.dof(L,zf,cam['f'],foc,ap,mx))
        Zt=np.minimum(Zt,Zs)
    return I,Zt.astype(np.float32)
def sunxy(cam,d,far=2500): return C.project(A(cam['eye'])+A(d)*A([1,1,.45])*far,cam)[0]
def finish(I,cam,exp=1.35,sun=None,ray=.35,thr=.45,sat=.93,vg=.6,bl=.16):
    if sun is not None:
        p=sunxy(cam,sun)
        if p[2]>0: I=C.rays(I,p[:2],ray,thr)
    return C.tone(C.bloom(I,bl)*C.vig(vg),exp,sat)
# ------------------------------------------------ mesa
TB={}
import table as T
def table():
    if TB: return
    TB['book']=T.book();TB['room']=T.room();TB['fg']=T.fgcandle();TB['P']=T.parchment();TB['Q']=T.quill()
    for i in range(6): T.leafmesh(f'leaf{i}')
FL=A([-.235,.13,.155+.03])
def tlight(t,amt=1.,off=None):
    f=[flick(t,i)*amt*(1 if off is None else off[i]) for i in range(5)];c=A([1.42,.76,.32])
    p=[(T.flamepos(i)+[0,0,.012],c*f[i]*.85,.105) for i in range(5)]+[(A([.02,-.42,.05]),A([.95,.60,.27])*f[0],.17)]
    return dict(amb_up=(.020,.033,.070),amb_dn=(.012,.011,.013),sdir=FL-A([0,0,.02]),scol=A([.72,.385,.165])*f[0],ssoft=2.6,sbias=.0022,aor=.016,spec=.12,bump=.75,sheen=.03),p
def tshade(L,cam,t,sm,extra=(),amt=1.,off=None,**k):
    d,p=tlight(t,amt,off);d.update(k);return C.shade(L,cam,sm=sm,pts=p+list(extra),**d)
def flames(I,Zb,cam,t,foc,ap,life=None):
    for i in range(5): I=flame(I,Zb,cam,T.flamepos(i),t,i,.034,1 if life is None else life[i],foc,ap)
    return I
def fgset(cam,right,up,dist,side=1):
    """vela desenfocada en primer plano pegada a la camara"""
    M=cam['M'];p=cam['eye']-M[:3,2]*dist+M[:3,0]*right+M[:3,1]*up;return p
WG={}
def glyphs(word,n,seed=1,w=700):
    k=(word,n,seed)
    if k not in WG:
        f=ImageFont.truetype(FONT,200);f.set_variation_by_axes([w]);l=f.getlength(word);im=Image.new('L',(int(l)+20,280),0);ImageDraw.Draw(im).text((10,20),word,font=f,fill=255);m=np.asarray(im)>128;y,x=np.nonzero(m);r=np.random.RandomState(seed);i=r.randint(0,len(x),n);WG[k]=(A([(x[i]+r.rand(n))/im.width-.5,.5*0-(y[i]+r.rand(n)-150)/im.width]).T,r.rand(n,5))
    return WG[k]
def emis(I,E,Zok,prog,amt=1.,fade=1.):
    """letras doradas encendidas: E.r glifo, E.g orden 0..1, E.b halo"""
    on=np.clip((prog-E[...,1])*9,0,1)*(E[...,1]>.004);g=np.clip(E[...,0]*1.15,0,1)*on*fade;h=np.clip(E[...,2],0,1)*on*fade
    J=I*(1-h[...,None]*.55);J=J*(1-g[...,None])+g[...,None]*C.f3([1.55,.86,.24])*amt;return J+cv2.GaussianBlur(g,(0,0),14)[...,None]*C.f3([.42,.20,.045])*amt
def u_(t,a,b): return float(np.clip((t-a)/(b-a),0,1))
