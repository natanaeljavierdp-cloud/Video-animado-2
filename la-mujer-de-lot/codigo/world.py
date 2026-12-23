# Llanura, Sodoma, camino y montanas. Puerta en (0,0); el camino va hacia +Y (montanas)
import numpy as np,rk,cv2,math
from comp import tnoise,NZ,samp,f3,W,H,srgb
from numba import njit,prange
TX=rk.ROOT+'/t/'
NB=tnoise(512,7,11)
def nz(x,y):
    x=np.asarray(x);y=np.asarray(y);sh=x.shape
    if x.ndim==2 and max(sh)<32000: return cv2.remap(NB,np.float32(np.mod(x,1)*511),np.float32(np.mod(y,1)*511),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    a=np.float32(np.mod(x,1)*511).ravel();b=np.float32(np.mod(y,1)*511).ravel();n=len(a);w=min(max(n,1),8192);h=max(1,-(-n//w));A_=np.zeros(w*h,np.float32);B_=A_.copy();A_[:n]=a;B_[:n]=b
    return cv2.remap(NB,A_.reshape(h,w),B_.reshape(h,w),cv2.INTER_LINEAR)[:].ravel()[:n].reshape(sh)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def road(y): return 5.*np.sin(np.maximum(y-22,0)/46.)*ss(0,80,y)+2.2*np.sin(np.maximum(y-22,0)/17.)*ss(20,120,y)
def ground(x,y):
    r=np.abs(x-road(y));far=ss(3.,14,r)
    h=(nz(x/140,y/140)-.5)*5*ss(10,70,r+np.maximum(-y,0)*0)+(nz(x/31+.3,y/31)-.5)*1.5*far+(nz(x/7,y/7+.2)-.5)*.34*far+(nz(x/1.9,y/1.9)-.5)*.07
    h=h*ss(-6,18,y)+ss(-18,-120,y)*0
    h+=.16*ss(1.55,2.3,r)*ss(5,2.4,r)*ss(-2,8,y)     # borde del camino
    hill=ss(-8,-95,y)*15*ss(95,30,np.abs(x));h=h+hill
    # montanas
    d=ss(210,560,y+.22*np.abs(x))+ss(260,620,np.abs(x))*.7
    rd=1-np.abs(2*nz(x/520+.13,y/520+.4)-1);r2=1-np.abs(2*nz(x/170+.5,y/170)-1);r3=1-np.abs(2*nz(x/55,y/55+.7)-1)
    return h+d*(rd**1.6*150+r2*48*d+r3*13+12)
def gridmesh(xs,ys,f,uvs,lift=0):
    X,Y=np.meshgrid(xs,ys);Zz=f(X,Y)+lift;P=np.stack([X,Y,Zz],-1).reshape(-1,3);n=len(xs);i=np.arange((len(ys)-1)*n).reshape(-1,n)[:,:-1].ravel()
    return P,np.stack([i,i+1,i+n+1,i+n],-1),np.stack([X/uvs,Y/uvs],-1).reshape(-1,2)
class Bag:
    def __init__(s): s.d={}
    def add(s,tex,V,F,UV):
        l=s.d.setdefault(tex,[[],[],[],0]);l[0].append(np.asarray(V,float));l[1].append(np.asarray(F)+l[3]);l[2].append(np.asarray(UV,float));l[3]+=len(V)
    def flush(s,pre,smooth=False,cell=None):
        o=[]
        for k,(V,F,U,n) in s.d.items():
            V,F,U=np.concatenate(V),np.concatenate(F),np.concatenate(U)
            if not cell: rk.mesh(pre+k,V,F,U,TX+k+'.png',smooth=smooth);o.append(pre+k);continue
            c=V[F[:,0]];q=np.floor(c[:,0]/cell[0]).astype(int)*1000+np.floor(c[:,1]/cell[1]).astype(int)
            for j in np.unique(q):
                f=F[q==j];u,i=np.unique(f,return_inverse=True);nm=f'{pre}{k}#{j}';rk.mesh(nm,V[u],i.reshape(f.shape),U[u],TX+k+'.png',smooth=smooth);o.append(nm)
        return o
RS=np.random.RandomState(7)
def quadgrid(bag,tex,o,u,v,nu,nv,uvs=3.4,jit=.0,off=None):
    """rejilla en o+u*s+v*t"""
    o,u,v=map(lambda a:np.asarray(a,float),(o,u,v));s,t=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1));P=o+s[...,None]*u+t[...,None]*v
    if jit:
        n=np.cross(u,v);n/=np.linalg.norm(n);q=(nz(P[...,0]/5+P[...,1]/7,P[...,2]/5+.1)-.5)*2;P=P+n*(q*jit)[...,None]
    off=RS.rand(2) if off is None else off;lu,lv=np.linalg.norm(u),np.linalg.norm(v);U=np.stack([s*lu/uvs+off[0],t*lv/uvs+off[1]],-1).reshape(-1,2);k=nu+1;i=np.arange(nv*k).reshape(nv,k)[:,:-1].ravel()
    bag.add(tex,P.reshape(-1,3),np.stack([i,i+1,i+k+1,i+k],-1),U)
def box(bag,tex,c,sx,sy,z0,z1,yaw=0,seg=1.1,jit=.05,taper=.03,top=True,uvs=3.4):
    ca,sa=math.cos(yaw),math.sin(yaw);R=np.array([[ca,-sa],[sa,ca]]);hz=z1-z0;b=[(-1,-1),(1,-1),(1,1),(-1,1)];off=RS.rand(2)
    B=[np.r_[R@np.array([q[0]*sx/2,q[1]*sy/2])+c[:2],z0] for q in b];T=[np.r_[R@np.array([q[0]*(sx/2-taper*hz),q[1]*(sy/2-taper*hz)])+c[:2],z1] for q in b]
    for i in range(4):
        j=(i+1)%4;L=np.linalg.norm(B[j]-B[i]);nu=max(1,int(L/seg));nv=max(1,int(hz/seg));s,t=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1))
        P=(B[i]*(1-s[...,None])+B[j]*s[...,None])*(1-t[...,None])+(T[i]*(1-s[...,None])+T[j]*s[...,None])*t[...,None]
        n=np.array([ca*b[i][0]+0,0,0]);e=B[j]-B[i];n=np.array([e[1],-e[0],0])/L;q=(nz(P[...,0]/4+P[...,1]/5,P[...,2]/4+.1)-.5)*2*np.minimum(1,np.minimum(s,1-s)*nu*1.) if nu>1 else np.zeros_like(s);P=P+n*(q*jit)[...,None]
        k=nu+1;ii=np.arange(nv*k).reshape(nv,k)[:,:-1].ravel();bag.add(tex,P.reshape(-1,3),np.stack([ii,ii+1,ii+k+1,ii+k],-1),np.stack([s*L/uvs+off[0]+i*.37,t*hz/uvs+off[1]],-1).reshape(-1,2))
    if top: bag.add(tex,np.array(T),[[0,1,2,3]],np.array([q[:2] for q in T])/uvs)
    return B,T
def cyl(bag,tex,a,b,r0,r1,n=10,uvs=1.,cap=True):
    a,b=np.asarray(a,float),np.asarray(b,float);d=b-a;L=np.linalg.norm(d);d/=L;x=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]);x/=np.linalg.norm(x);y=np.cross(d,x);t=np.linspace(0,2*np.pi,n+1);c=np.cos(t)[:,None]*x+np.sin(t)[:,None]*y
    V=np.concatenate([a+c*r0,b+c*r1]);i=np.arange(n);bag.add(tex,V,np.stack([i,i+1,i+n+2,i+n+1],-1),np.concatenate([np.stack([t/6.28*max(1,2*np.pi*r0/uvs),0*t],-1),np.stack([t/6.28*max(1,2*np.pi*r0/uvs),0*t+L/uvs],-1)]))
    if cap: V=np.concatenate([b+c[:n]*r1,[b]]);bag.add(tex,V,np.stack([i,(i+1)%n,np.full(n,n),np.full(n,n)],-1)[:, [0,1,2]] if False else np.stack([i,(i+1)%n,np.full(n,n),i],-1)[:,[0,1,2,2]],np.zeros((n+1,2)))
def lathe(bag,tex,c,prof,n=28,uvs=.6):
    prof=np.array(prof,float);t=np.linspace(0,2*np.pi,n+1);V=np.stack([np.stack([c[0]+r*np.cos(t),c[1]+r*np.sin(t),0*t+c[2]+z],-1) for r,z in prof]).reshape(-1,3);k=n+1;i=np.arange((len(prof)-1)*k).reshape(-1,k)[:,:-1].ravel()
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))];U=np.stack([np.stack([t/6.28*2,0*t+l/uvs],-1) for l in L]).reshape(-1,2);bag.add(tex,V,np.stack([i,i+1,i+k+1,i+k],-1),U)
def house(bag,c,w,d,h,yaw,lit,z0,rich=False):
    tex='adobe' if RS.rand()<.6 else 'adobe2';B,T=box(bag,tex,c,w,d,z0-1.5,z0+h,yaw,jit=.10,taper=.022,top=False)
    ca,sa=math.cos(yaw),math.sin(yaw);R=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]]);C=np.array([c[0],c[1],z0])
    f=lambda x,y,z:C+R@np.array([x,y,z],float);ww,dd=w/2-.022*(h+1.5),d/2-.022*(h+1.5)
    bag.add(tex,[f(-ww,-dd,h-.45),f(ww,-dd,h-.45),f(ww,dd,h-.45),f(-ww,dd,h-.45)],[[0,1,2,3]],np.array([[0,0],[w,0],[w,d],[0,d]])/3.4)
    th=.28     # pretil
    for a,b in(((-ww,-dd),(ww,-dd)),((ww,-dd),(ww,dd)),((ww,dd),(-ww,dd)),((-ww,dd),(-ww,-dd))):
        m=(np.array(a)+b)/2;L=np.linalg.norm(np.array(b)-a);q=math.atan2(b[1]-a[1],b[0]-a[0]);p=f(m[0]*(1-th/2/max(abs(m[0]),1)),m[1]*(1-th/2/max(abs(m[1]),1)),0);box(bag,tex,p,L+.05,th,z0+h-.5,z0+h+.12+.1*RS.rand(),yaw+q,seg=.9,jit=.05,taper=0)
    for side in range(4):      # ventanas y vigas en cada fachada
        L=(w if side%2==0 else d);q=side*math.pi/2;nx,ny=math.sin(q),-math.cos(q);D=(dd if side%2==0 else ww);ex,ey=math.cos(q),math.sin(q)
        def g(u,v,o): 
            sl=.022*(h-v);return f(ex*u+nx*(D+sl+o),ey*u+ny*(D+sl+o),v)
        def patch(tx,u,v,wd,hh,o): bag.add(tx,[g(u-wd/2,v,o),g(u+wd/2,v,o),g(u+wd/2,v+hh,o),g(u-wd/2,v+hh,o)],[[0,1,2,3]],np.array([[0,0],[wd,0],[wd,hh],[0,hh]])*.8)
        def frame(u,v,wd,hh):
            for du,dv,a,b in((0,hh+.06,wd+.34,.14),(0,-.07,wd+.24,.12)): 
                p=g(u+du,v+dv,.05);box(bag,'wood',p,a,.16,p[2]-b/2,p[2]+b/2,yaw+q,seg=9,jit=0,taper=0,uvs=.9)
        if side in(0,2) and RS.rand()<.75: u=(RS.rand()-.5)*L*.5;patch('dark',u,0,.95,1.95,.13);frame(u,0.05,.95,1.92)
        for lev in range(int((h-1)//2.6)+1):
            for k in range(max(1,int(L/2.7))):
                if RS.rand()<.52:
                    u=(k+.5)/max(1,int(L/2.7))*L-L/2+RS.rand()*.4-.2;v=1.35+lev*2.6
                    if v+.8<h-.5 and abs(u)<L/2-.6: patch('ember' if RS.rand()<lit else 'dark',u,v,.55,.72,.13);frame(u,v,.55,.72)
        if RS.rand()<.75:
            for k in range(int(L/.8)):
                u=(k+.5)*.8-L/2;
                if abs(u)<L/2-.3: cyl(bag,'wood',g(u,h-.62,-.2),g(u,h-.62,.38+RS.rand()*.12),.075,.07,7,.6)
    if RS.rand()<.35: # toldo
        u=np.linspace(-1.3,1.3,9);v=np.linspace(0,1,6);Uu,Vv=np.meshgrid(u,v);P=np.array([f(a*w/2.8,-dd-.1-b*1.8,min(h-.8,2.75)-b*.6-.10*math.cos(a*3)*b) for a,b in zip(Uu.ravel(),Vv.ravel())]);i=np.arange(5*9).reshape(5,9)[:,:-1].ravel();bag.add(['c_g3','c_cream','c_jesm','c_d1'][RS.randint(4)],P,np.stack([i,i+1,i+10,i+9],-1),np.stack([Uu,Vv*2],-1).reshape(-1,2))
def rocks(bag,n,rng,area,smin,smax,seed,clear=2.4,tex='rock',uvs=1.6):
    r=np.random.RandomState(seed)
    # cubo subdividido -> esfera ruidosa
    g=np.linspace(-1,1,7);fs=[]
    for ax in range(3):
        for sg in(-1,1):
            a,b=np.meshgrid(g,g);p=np.zeros((7,7,3));p[...,ax]=sg;p[...,(ax+1)%3]=a*sg;p[...,(ax+2)%3]=b;fs.append(p.reshape(-1,3))
    P=np.concatenate(fs);P0=P/np.linalg.norm(P,axis=1,keepdims=True)*.55+P*.42;i=np.arange(42).reshape(6,7)[:,:-1].ravel();F=np.concatenate([np.stack([i,i+1,i+8,i+7],-1)+49*k for k in range(6)]);UV0=np.concatenate([np.stack(np.meshgrid(g,g),-1).reshape(-1,2)]*6)
    k=0
    while k<n:
        x=r.uniform(*area[0]);y=r.uniform(*area[1])
        if abs(x-road(np.float64(y)))<clear: continue
        s=smin*(smax/smin)**(r.rand()**2.2);D=np.linalg.qr(r.randn(3,3))[0];q=P0*(1+.32*(nz(P0[:,0]/3+k*.17+P0[:,2]*.21,P0[:,1]/3+k*.31)-.5)[:,None]*2);q=q@D*s*np.array([1.2,.95,.72])*r.uniform(.75,1.25,3)
        z=ground(np.array([[x]]),np.array([[y]]))[0,0];bag.add(tex,q+[x,y,z+s*.12],F,UV0*s/uvs+r.rand(2));k+=1
def grass(bag,n,area,seed,clear=2.0,hh=.32):
    r=np.random.RandomState(seed);V=[];F=[];U=[]
    c=0
    while c<n:
        x=r.uniform(*area[0]);y=r.uniform(*area[1])
        if abs(x-road(np.float64(y)))<clear+r.rand()*1.5: continue
        z=ground(np.array([[x]]),np.array([[y]]))[0,0]
        for b in range(r.randint(16,30)):
            a=r.rand()*6.28;l=hh*(.5+r.rand());o=np.array([x+r.randn()*.05,y+r.randn()*.05,z-.02]);d=np.array([math.cos(a),math.sin(a),0]);w=np.array([-d[1],d[0],0])*.0045;bend=.25+.6*r.rand()
            for t in(0,.45,.8,1.): p=o+d*l*bend*t*t+np.array([0,0,l*t*(1-.25*t*bend)]);V+=[p-w*(1.05-t),p+w*(1.05-t)];U+=[[a,t],[a+.01,t]]
            k=len(V)-8;F+=[[k+j,k+j+1,k+j+3,k+j+2] for j in(0,2,4)]
        c+=1
    bag.add('grass',V,F,U)
def build():
    S={}
    xs=np.concatenate([np.arange(-26,-5,.42),np.arange(-5,5,.13),np.arange(5,26.4,.42)]);ys=np.arange(-9,150,.22)
    P,F,U=gridmesh(xs,ys,ground,3.1);b=Bag();b.add('dirt',P,F,U);GR=b.flush('near_',True,(200,16))
    s=np.linspace(-2.05,2.05,46);yy=np.arange(-9,150,.12);X=s[None]+road(yy)[:,None]+.25*(nz(yy/5,yy*0+.4)-.5)[:,None]*np.sign(s)[None]*(np.abs(s)>1.6)[None];Y=np.repeat(yy[:,None],46,1);Zz=ground(X,Y)
    rut=np.exp(-((np.abs(s)-.72)/.16)**2)[None]*.045*(.4+1.2*nz(yy/9,yy*0+.1))[:,None];ed=.035*(1-ss(1.55,2.05,np.abs(s)))[None]-.05*ss(1.8,2.05,np.abs(s))[None];P=np.stack([X,Y,Zz+.02+ed-rut+(nz(X/.6,Y/.6)-.5)*.035],-1).reshape(-1,3)
    i=np.arange((len(yy)-1)*46).reshape(-1,46)[:,:-1].ravel();b=Bag();b.add('road',P,np.stack([i,i+1,i+47,i+46],-1),np.stack([X/2.3,Y/2.3],-1).reshape(-1,2));GR+=b.flush('road_',True,(200,12));yf=np.arange(149,420,1.);sf=np.linspace(-1.9,1.9,5);X=sf[None]+road(yf)[:,None];Y=np.repeat(yf[:,None],5,1);P=np.stack([X,Y,ground(X,Y)+.35*ss(150,170,Y)*0+.12],-1).reshape(-1,3);i=np.arange((len(yf)-1)*5).reshape(-1,5)[:,:-1].ravel();rk.mesh('roadfar',P,np.stack([i,i+1,i+6,i+5],-1),np.stack([X/2.3,Y/2.3],-1).reshape(-1,2),TX+'road.png')
    P,F,U=gridmesh(np.arange(-150,151,2.5),np.arange(-150,330,2.5),lambda x,y:ground(x,y)-.5*ss(27,24,np.abs(x))*ss(-11,-6,y)*ss(154,148,y),6.5);rk.mesh('midg',P,F,U,TX+'dirt.png')
    P,F,U=gridmesh(np.arange(-1100,1101,9.),np.arange(-620,1400,9.),lambda x,y:ground(x,y)-2.5*ss(150,140,np.abs(x))*ss(-150,-140,y)*ss(330,320,y),42.);rk.mesh('farg',P,F,U,TX+'rock.png')
    b=Bag();rocks(b,420,0,((-24,24),(2,150)),.05,.75,1);rocks(b,70,0,((-110,110),(8,300)),.8,4.5,2,clear=9,uvs=4);S['rocks']=b.flush('rk_',True,(200,25))
    b=Bag();rocks(b,900,0,((-7,7),(2,150)),.015,.07,3,clear=.1);S['peb']=b.flush('pb_',True,(200,12))
    b=Bag();grass(b,420,((-13,13),(3,150)),4);S['grass']=b.flush('gr_',False,(200,25))
    # ---- muro y puerta
    b=Bag();WH=8.6
    for sg in(-1,1):
        x=sg*4.6
        while abs(x)<74:
            L=11.;c=x+sg*L/2;box(b,'adobe',(c,-1.3),L,2.6,1.6,WH,0,seg=.8,jit=.16,taper=.03);box(b,'stone',(c,-1.3),L+.02,3.1,-1.5,1.9,0,seg=.8,jit=.12,taper=.05,uvs=2.6)
            for k in range(7): box(b,'adobe',(x+sg*(k+.5)*L/7,-.42),.95,.5,WH-.1,WH+.85+.12*RS.rand(),0,seg=.5,jit=.05,taper=.02)
            x+=sg*L
            box(b,'adobe',(x,-1.0),4.6,4.6,1.6,WH+2.6,0,seg=.8,jit=.15,taper=.035);box(b,'stone',(x,-1.0),5.1,5.1,-1.5,1.9,0,seg=.8,jit=.12,taper=.05,uvs=2.6)
            for q in range(4):
                for k in(-1,0,1): box(b,'adobe',(x+[k*1.6,2.0,k*1.6,-2.0][q],-1.0+[-2.0,k*1.6,2.0,k*1.6][q]),.9 if q%2==0 else .45,.45 if q%2==0 else .9,WH+2.5,WH+3.4+.1*RS.rand(),0,seg=.6,jit=.04,taper=.01)
            for z in(4.2,8.): quadgrid(b,'dark',(x-.16,1.34-.035*(z-1.6)+.02,z),(.32,0,0),(0,0,.95),1,1)
            x+=sg*2.3
    for sg in(-1,1):          # torres de la puerta
        box(b,'adobe',(sg*4.4,-1.2),4.2,5.8,2.2,WH+4.2,0,seg=.7,jit=.15,taper=.03);box(b,'stone',(sg*4.4,-1.2),4.7,6.3,-1.5,2.5,0,seg=.7,jit=.12,taper=.05,uvs=2.6)
        for q in range(4):
            for k in(-1,0,1): box(b,'adobe',(sg*4.4+[k*1.45,1.75,k*1.45,-1.75][q],-1.2+[-2.5,k*2.,2.5,k*2.][q]),.85 if q%2==0 else .42,.42 if q%2==0 else .85,WH+4.1,WH+5.0+.1*RS.rand(),0,seg=.6,jit=.04,taper=.01)
        for z in(4.6,8.4): quadgrid(b,'dark',(sg*4.4-.18,1.74-.03*(z-2.2),z),(.36,0,0),(0,0,1.0),1,1)
    a=np.linspace(0,np.pi,19);R_,zc=2.28,3.2        # arco
    for k in range(18):
        p=[(-R_*math.cos(a[k+j]),zc+R_*math.sin(a[k+j])) for j in(0,1)];top=7.6
        for y in(.95,-3.4): b.add('stone' if k%1==0 else 'adobe',[(p[0][0],y,p[0][1]),(p[1][0],y,p[1][1]),(p[1][0]*1.17,y,zc+(p[1][1]-zc)*1.17+.02),(p[0][0]*1.17,y,zc+(p[0][1]-zc)*1.17+.02)],[[0,1,2,3]],np.array([[0,0],[.35,0],[.4,.4],[0,.4]])*.5+RS.rand(2))
        for y in(.90,-3.35): b.add('adobe',[(p[0][0]*1.15,y,zc+(p[0][1]-zc)*1.15),(p[1][0]*1.15,y,zc+(p[1][1]-zc)*1.15),(p[1][0]*1.15,y,top+1.2),(p[0][0]*1.15,y,top+1.2)],[[0,1,2,3]],np.array([[p[0][0],p[0][1]],[p[1][0],p[1][1]],[p[1][0],top],[p[0][0],top]])/3.4)
        b.add('adobe',[(p[0][0],.95,p[0][1]),(p[1][0],.95,p[1][1]),(p[1][0],-3.4,p[1][1]),(p[0][0],-3.4,p[0][1])],[[0,1,2,3]],np.array([[k*.4,0],[k*.4+.4,0],[k*.4+.4,4.3],[k*.4,4.3]])/3.4)
    box(b,'adobe',(0,-1.2),4.8,4.2,8.6,9.6,0,seg=.7,jit=.06,taper=0)
    for k in range(5): box(b,'adobe',(-1.9+k*.95,.7),.6,.42,9.5,10.35,0,seg=.6,jit=.04,taper=.01)
    for sg in(-1,1): box(b,'wood',(sg*2.05,-4.3),.16,2.1,0,4.6,sg*.18,seg=3,jit=0,taper=0,uvs=1.6)
    S['wall']=b.flush('wl_',False,(40,200))
    # ---- casas
    b=Bag();pos=[]
    for sg in(-1,1):
        for k in range(5): pos.append((sg*(5.2+RS.rand()*.6),-9.5-k*8.6,6.4,7.2,3.6+2.6*(RS.rand()>.45),RS.randn()*.05))
    for k in range(4000):
        if len(pos)>=165: break
        x=RS.uniform(-72,72);y=RS.uniform(-112,-8);w,d=RS.uniform(4.6,8.5,2)
        if abs(x)<5.6+w/2 or any(abs(x-p[0])<(w+p[2])/2*.93 and abs(y-p[1])<(d+p[3])/2*.93 for p in pos): continue
        pos.append((x,y,w,d,[3.1,3.6,5.6,6.3,8.2][RS.randint(5)],RS.randn()*.10))
    for x,y,w,d,h,q in pos: house(b,(x,y),w,d,h,q,.10,float(ground(np.array([[x]]),np.array([[y]]))[0,0]))
    z=15.
    for k,(w,h) in enumerate(((26,4.6),(19.5,4.2),(13.5,3.8),(7.5,5.2))): box(b,'adobe2' if k%2 else 'adobe',(-20,-104),w,w,z-1,z+h,0,seg=1.1,jit=.14,taper=.06);z+=h
    S['houses']=b.flush('hs_',False,(25,30))
    S['ground']=GR+['roadfar','midg','farg'];return S
# ---- cielo
@njit(parallel=True,fastmath=True)
def _sky(R,f,zen,hor,gd,gc,gw,gh,cl,clc,t,star,out):
    h,w,_=out.shape
    for y in prange(h):
        for x in range(w):
            vx=(x*2+1-W*.5)/f;vy=(H*.5-y*2-1)/f;dx=R[0,0]*vx+R[0,1]*vy-R[0,2];dy=R[1,0]*vx+R[1,1]*vy-R[1,2];dz=R[2,0]*vx+R[2,1]*vy-R[2,2];l=math.sqrt(dx*dx+dy*dy+dz*dz);dx/=l;dy/=l;dz/=l
            e=max(dz,0.);k=math.exp(-e*5.5);b=max(dx*gd[0]+dy*gd[1],0.)/math.sqrt(dx*dx+dy*dy+1e-6);g=b**gw*math.exp(-max(dz,-.02)/gh)
            q=1./(e+.16);u=dx*q*.16+t*.0016;v=dy*q*.16;n=samp(NZ,u,v)*.65+samp(NZ,u*3.1+.4,v*3.1)*.35;c=min(max((n-.47)*4.5,0.),1.)*cl*min(1.,e*9)
            s=0.
            if star>0:
                az=math.atan2(dx,dy)*70;el=dz*130;ii=math.floor(az);jj=math.floor(el);hh=math.sin(ii*12.9898+jj*78.233)*43758.5453;hh-=math.floor(hh)
                if hh>.965: s=star*max(0.,1-6.5*math.sqrt((az-ii-.5)**2+(el-jj-.5)**2))*(hh-.965)*22*min(1.,e*4)
            for i in range(3):
                a=zen[i]+(hor[i]-zen[i])*k+gc[i]*g;a=a*(1-c*.55)+c*(clc[i]*(.25+1.5*b**3*math.exp(-e*3.2))+zen[i]*.35)+s*(1-c);out[y,x,i]=a
def sky(cam,zen=(.012,.024,.055),hor=(.05,.06,.10),gd=(0,-1),gc=(1.3,.42,.10),gw=5.,gh=.16,cl=.8,clc=(.7,.25,.09),t=0.,star=.0):
    o=np.empty((H//2,W//2,3),np.float32);_sky(cam['M'][:3,:3].astype(np.float32),float(cam['f']),f3(zen),f3(hor),f3(gd),f3(gc),gw,gh,cl,f3(clc),t,star,o);return cv2.resize(o,(W,H),interpolation=cv2.INTER_LINEAR)
