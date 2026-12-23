# Compositor: iluminacion diferida con los pases de Workbench (numba)
import numpy as np,cv2,math
from numba import njit,prange,set_num_threads
W,H=1080,1920
def srgb(h): h=h.lstrip('#');c=np.array([int(h[i:i+2],16)/255 for i in(0,2,4)]);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
NIGHT=srgb('0E1A2B');GOLD=srgb('9A7432');CREAM=srgb('F7F4EC')
# ruido repetible
def tnoise(n,oct=6,seed=0,pers=.55):
    r=np.random.RandomState(seed);o=np.zeros((n,n),np.float32);a=1;t=0
    for k in range(oct):
        m=4*2**k
        if m>n: break
        g=r.rand(m,m).astype(np.float32);g=np.pad(g,2,mode='wrap');b=cv2.resize(g,None,fx=n/m,fy=n/m,interpolation=cv2.INTER_CUBIC);q=2*n//m;o+=a*b[q:q+n,q:q+n];t+=a;a*=pers
    o=(o-o.min())/(o.max()-o.min());return o
NZ=tnoise(1024,8,3)
@njit(fastmath=True)
def samp(T,u,v):
    n=T.shape[0];u=(u-math.floor(u))*n;v=(v-math.floor(v))*n;x=int(u);y=int(v);fx=u-x;fy=v-y;x%=n;y%=n;x1=(x+1)%n;y1=(y+1)%n
    return (T[y,x]*(1-fx)+T[y,x1]*fx)*(1-fy)+(T[y1,x]*(1-fx)+T[y1,x1]*fx)*fy
@njit(fastmath=True)
def smap(S,Rs,e,size,px,py,pz,bias,soft):
    dx=px-e[0];dy=py-e[1];dz=pz-e[2];n=S.shape[0]
    a=Rs[0,0]*dx+Rs[0,1]*dy+Rs[0,2]*dz;b=Rs[1,0]*dx+Rs[1,1]*dy+Rs[1,2]*dz;c=-(Rs[2,0]*dx+Rs[2,1]*dy+Rs[2,2]*dz)
    u=(a/size+.5)*n-.5;v=(.5-b/size)*n-.5;s=0.;k=0
    if u<2 or v<2 or u>n-3 or v>n-3: return 1.
    for i in range(-1,2):
        for j in range(-1,2):
            x=u+i*soft;y=v+j*soft;xi=int(x);yi=int(y);xi=min(max(xi,0),n-2);yi=min(max(yi,0),n-2);fx=x-xi;fy=y-yi
            q00=1. if S[yi,xi]+bias>c else 0.;q01=1. if S[yi,xi+1]+bias>c else 0.;q10=1. if S[yi+1,xi]+bias>c else 0.;q11=1. if S[yi+1,xi+1]+bias>c else 0.
            s+=(q00*(1-fx)+q01*fx)*(1-fy)+(q10*(1-fx)+q11*fx)*fy;k+=1
    return s/k
@njit(parallel=True,fastmath=True)
def _shade(A,N,Z,R,eye,f,amb_up,amb_dn,sdir,scol,SM,SR,Se,Ss,sb,ssoft,DM,DR,De,Ds,db,pts,pcol,prad,spec,bump,rim,rimc,macro,fogc,fogs,fogd,fogh,fogb,fsun,AO,wrap,sheen,out):
    h,w=Z.shape;npt=pts.shape[0]
    for y in prange(h):
        for x in range(w):
            al=A[y,x,3]
            if al<.004:
                out[y,x,0]=0;out[y,x,1]=0;out[y,x,2]=0;out[y,x,3]=0;continue
            z=Z[y,x]
            if z>1e6:
                z=1e9
                for j in range(max(0,y-1),min(h,y+2)):
                    for i in range(max(0,x-1),min(w,x+2)):
                        if Z[j,i]<z: z=Z[j,i]
                if z>1e8:z=100.
            vx=(x+.5-w*.5)/f;vy=(h*.5-y-.5)/f
            dx=R[0,0]*vx+R[0,1]*vy-R[0,2];dy=R[1,0]*vx+R[1,1]*vy-R[1,2];dz=R[2,0]*vx+R[2,1]*vy-R[2,2]
            px=eye[0]+dx*z;py=eye[1]+dy*z;pz=eye[2]+dz*z
            dl=math.sqrt(dx*dx+dy*dy+dz*dz);dx/=dl;dy/=dl;dz/=dl;dist=z*dl
            a0=A[y,x,0]/al;a1=A[y,x,1]/al;a2=A[y,x,2]/al
            nx=N[y,x,0]*2-1;ny=N[y,x,1]*2-1;nz=N[y,x,2]*2-1
            if bump>0 and 0<x<w-1 and 0<y<h-1:
                l0=a0+a1+a2+.03;gx=(A[y,x+1,1]-A[y,x-1,1])/l0;gy=(A[y+1,x,1]-A[y-1,x,1])/l0
                if abs(Z[y,x+1]-Z[y,x-1])<.05*z and abs(Z[y+1,x]-Z[y-1,x])<.05*z:
                    nx-=min(max(gx*bump,-.7),.7);ny+=min(max(gy*bump,-.7),.7)
            ln=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-6;nx/=ln;ny/=ln;nz/=ln
            gxn=R[0,0]*nx+R[0,1]*ny+R[0,2]*nz;gyn=R[1,0]*nx+R[1,1]*ny+R[1,2]*nz;gzn=R[2,0]*nx+R[2,1]*ny+R[2,2]*nz
            if macro>0:
                m=.62+.76*samp(NZ,px*macro*.13+.3,py*macro*.13+pz*macro*.11);a0*=m;a1*=m;a2*=m
            ao=AO[y//2,x//2];t=gzn*.5+.5
            r0=a0*(amb_dn[0]+(amb_up[0]-amb_dn[0])*t)*ao;r1=a1*(amb_dn[1]+(amb_up[1]-amb_dn[1])*t)*ao;r2=a2*(amb_dn[2]+(amb_up[2]-amb_dn[2])*t)*ao
            # luz direccional
            nl=(gxn*sdir[0]+gyn*sdir[1]+gzn*sdir[2]+wrap)/(1+wrap)
            sh=1.
            if nl>0 or rim>0:
                if Ss>0: sh=smap(SM,SR,Se,Ss,px+gxn*sb,py+gyn*sb,pz+gzn*sb,sb,ssoft)
                if Ds>0 and sh>0: sh=min(sh,smap(DM,DR,De,Ds,px+gxn*db,py+gyn*db,pz+gzn*db,db,ssoft))
            if nl>0:
                q=nl*sh*(.4+.6*ao);r0+=a0*scol[0]*q;r1+=a1*scol[1]*q;r2+=a2*scol[2]*q
                hx=sdir[0]-dx;hy=sdir[1]-dy;hz=sdir[2]-dz;hl=math.sqrt(hx*hx+hy*hy+hz*hz)+1e-6
                nh=max((gxn*hx+gyn*hy+gzn*hz)/hl,0.);sp=spec*(nh**24)*sh;r0+=scol[0]*sp;r1+=scol[1]*sp;r2+=scol[2]*sp
            fr=1-abs(gxn*dx+gyn*dy+gzn*dz)
            if rim>0:
                b=max(dx*sdir[0]+dy*sdir[1]+dz*sdir[2],0.);q=rim*(fr**2.6)*(.25+.75*b)*(.3+.7*sh)*max(.0,min(1.,(gxn*sdir[0]+gyn*sdir[1]+gzn*sdir[2])*1.4+.75))
                r0+=rimc[0]*q;r1+=rimc[1]*q;r2+=rimc[2]*q
            for i in range(npt):
                lx=pts[i,0]-px;ly=pts[i,1]-py;lz=pts[i,2]-pz;d2=lx*lx+ly*ly+lz*lz;d=math.sqrt(d2)+1e-6;lx/=d;ly/=d;lz/=d
                nl=(gxn*lx+gyn*ly+gzn*lz+wrap*.6)/(1+wrap*.6)
                if nl>0:
                    at=prad[i]*prad[i]/(d2+prad[i]*prad[i]*.15);q=nl*at*(.35+.65*ao);r0+=a0*pcol[i,0]*q;r1+=a1*pcol[i,1]*q;r2+=a2*pcol[i,2]*q
                    hx=lx-dx;hy=ly-dy;hz=lz-dz;hl=math.sqrt(hx*hx+hy*hy+hz*hz)+1e-6;nh=max((gxn*hx+gyn*hy+gzn*hz)/hl,0.)
                    sp=(spec*nh**36+sheen*fr**3)*at*ao;r0+=pcol[i,0]*sp;r1+=pcol[i,1]*sp;r2+=pcol[i,2]*sp
            # niebla con altura
            if fogd>0:
                hm=math.exp(-max(pz-fogb,0.)/fogh);hm=.35*math.exp(-max(eye[2]-fogb,0.)/fogh)+.65*hm
                n1=.55+.9*samp(NZ,px*.011+pz*.02,py*.011+pz*.013);fg=1-math.exp(-dist*fogd*hm*n1)
                b=max(dx*sdir[0]+dy*sdir[1]+dz*sdir[2],0.)**fsun
                r0=r0*(1-fg)+(fogc[0]+(fogs[0])*b)*fg;r1=r1*(1-fg)+(fogc[1]+(fogs[1])*b)*fg;r2=r2*(1-fg)+(fogc[2]+(fogs[2])*b)*fg
            out[y,x,0]=r0*al;out[y,x,1]=r1*al;out[y,x,2]=r2*al;out[y,x,3]=al
@njit(parallel=True,fastmath=True)
def _ao(Z,f,rad,out,seed):
    h,w=out.shape
    for y in prange(h):
        for x in range(w):
            z=Z[y,x]
            if z>1e6: out[y,x]=1;continue
            r=rad*f/z
            r=min(max(r,2.),70.);s=0.;a=((x*7+y*13+x*y*3)%16)/16*6.283+seed
            for k in range(12):
                q=r*(k+.6)/12;c=a+k*2.4;i=int(x+q*math.cos(c));j=int(y+q*math.sin(c))
                if i<0 or j<0 or i>=w or j>=h: continue
                d=z-Z[j,i];
                if d>.008*z*0+rad*.06: s+=1. if d<rad*1.6 else max(0.,1-(d-rad*1.6)/(rad*3))
            out[y,x]=max(0.,1-s/12*1.25)
def ao(Z,f,rad):
    z=Z[::2,::2];o=np.empty(z.shape,np.float32);_ao(z.copy(),f/2,rad,o,.0);return cv2.blur(o,(5,5))
Z0=np.zeros((4,4),np.float32);I3=np.eye(3,dtype=np.float32);V3=np.zeros(3,np.float32)
def f3(v): return np.asarray(v,np.float32)
def shade(L,cam,amb_up=(.05,.07,.12),amb_dn=(.03,.03,.03),sdir=(0,0,1),scol=(0,0,0),sm=None,dm=None,sbias=.05,dbias=.02,ssoft=1.2,pts=(),spec=.04,bump=.8,rim=0.,rimc=(1,.5,.2),macro=0.,fogc=(0,0,0),fogs=(0,0,0),fogd=0.,fogh=20.,fogb=0.,fsun=6.,aor=.3,wrap=.15,sheen=0.):
    A,N,Z=L;sd=f3(sdir)/np.linalg.norm(sdir);out=np.empty(A.shape,np.float32);AO=ao(Z,cam['f'],aor)
    P=np.array([list(p[0]) for p in pts] or np.zeros((0,3)),np.float32).reshape(-1,3);C=np.array([list(p[1]) for p in pts] or np.zeros((0,3)),np.float32).reshape(-1,3);D=np.array([p[2] for p in pts],np.float32)
    s=sm or dict(Z=Z0,R=I3,e=V3,size=0.);d=dm or dict(Z=Z0,R=I3,e=V3,size=0.)
    _shade(A,N,Z,cam['M'][:3,:3].astype(np.float32),f3(cam['eye']),float(cam['f']),f3(amb_up),f3(amb_dn),sd,f3(scol),s['Z'],s['R'],s['e'],s['size'],sbias,ssoft,d['Z'],d['R'],d['e'],d['size'],dbias,P,C,D,spec,bump,rim,f3(rimc),macro,f3(fogc),f3(fogs),fogd,fogh,fogb,fsun,AO,wrap,sheen,out)
    return out
# ---- desenfoque por profundidad (piramide de discos)
def disk(r):
    n=int(math.ceil(r));y,x=np.mgrid[-n:n+1,-n:n+1];k=np.clip(r+.5-np.sqrt(x*x+y*y),0,1).astype(np.float32);return k/k.sum()
def dblur(I,r):
    if r<.6: return I
    s=1
    while r/s>5 and s<8: s*=2
    if s==1: return cv2.filter2D(I,-1,disk(r),borderType=cv2.BORDER_REPLICATE)
    J=cv2.resize(I,(W//s,H//s),interpolation=cv2.INTER_AREA);J=cv2.filter2D(J,-1,disk(r/s),borderType=cv2.BORDER_REPLICATE);return cv2.resize(J,(I.shape[1],I.shape[0]),interpolation=cv2.INTER_CUBIC if s<4 else cv2.INTER_LINEAR)
@njit(parallel=True,fastmath=True)
def _mix(L,c,rs,out):
    n=L.shape[0];h,w=c.shape
    for y in prange(h):
        for x in range(w):
            q=c[y,x];i=0
            while i<n-2 and q>rs[i+1]: i+=1
            t=min(max((q-rs[i])/(rs[i+1]-rs[i]),0.),1.)
            for k in range(L.shape[3]): out[y,x,k]=L[i,y,x,k]*(1-t)+L[i+1,y,x,k]*t
def dof(I,Z,f,focus,ap,mx=26.):
    """ap: diametro apertura (m)"""
    z=np.where(Z>1e6,1e5,Z);c=np.minimum(ap*f*np.abs(z-focus)/(z*max(focus,.01))*.5,mx).astype(np.float32)
    m=float(np.percentile(c[::8,::8],99.5))
    if m<.7: return I
    c=cv2.blur(cv2.erode(c,np.ones((3,3),np.uint8)),(9,9));rs=[0.]+[r for r in(1.5,4.,9.,18.,30.) if r<m*1.0]+[m];rs=sorted(set(rs))
    if len(rs)<2: return I
    L=np.stack([dblur(I,r) for r in rs]);o=np.empty(I.shape,np.float32);_mix(L,c,np.array(rs,np.float32),o);return np.maximum(o,0)
def over(bg,L): return bg*(1-L[...,3:4])+L[...,:3]
def project(P,cam):
    P=np.atleast_2d(np.asarray(P,float))-cam['eye'];q=P@cam['M'][:3,:3];z=-q[:,2];zz=np.where(z>1e-3,z,1e-3)
    return np.stack([W/2+q[:,0]/zz*cam['f'],H/2-q[:,1]/zz*cam['f'],z],-1)
# ---- granos/particulas con bokeh
@njit(fastmath=True)
def _splat(I,Z,p,rad,col,al,soft):
    h,w=Z.shape
    for i in range(len(p)):
        z=p[i,2];r=rad[i]
        if z<.01 or r<=0: continue
        x0=max(0,int(p[i,0]-r-1));x1=min(w-1,int(p[i,0]+r+2));y0=max(0,int(p[i,1]-r-1));y1=min(h-1,int(p[i,1]+r+2))
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                if Z[y,x]<z: continue
                d=math.sqrt((x-p[i,0])**2+(y-p[i,1])**2);a=min(max((r-d)/max(r*soft[i],.8)+.0,0.),1.)*al[i]
                if a>0:
                    for k in range(3): I[y,x,k]=I[y,x,k]*(1-a)+col[i,k]*a
def splat(I,Z,p,rad,col,al,soft): _splat(I,Z.astype(np.float32),p.astype(np.float32),np.asarray(rad,np.float32),np.asarray(col,np.float32),np.asarray(al,np.float32),np.asarray(soft,np.float32))
def grain_atlas(n=24,s=96,seed=5):
    """cristales de sal: cubos 3D facetados, trazado analitico"""
    r=np.random.RandomState(seed);out=[];y,x=np.mgrid[0:s,0:s];X=((x+.5)/s*2-1)*1.15;Y=-((y+.5)/s*2-1)*1.15
    for k in range(n):
        q=np.linalg.qr(r.randn(3,3))[0];hs=.62*(.72+.4*r.rand(3));pl=[(q[:,i]*g,hs[i]) for i in range(3) for g in(1,-1)]
        for j in range(4): v=r.randn(3);v/=np.linalg.norm(v);pl.append((v,.66+.12*r.rand()))
        zt=np.full((s,s),1e9);zb=np.full((s,s),-1e9);sh=np.zeros((s,s));bad=np.zeros((s,s),bool)
        for nn,d in pl:
            if abs(nn[2])<1e-3: continue
            z=(d-nn[0]*X-nn[1]*Y)/nn[2]
            if nn[2]>0:
                l=.42+.40*max(0,nn@np.array([-.45,.65,.6]))+.22*max(0,nn@np.array([.8,-.2,.5]))**3;m=z<zt;sh=np.where(m,l,sh);zt=np.minimum(zt,z)
            else: zb=np.maximum(zb,z)
        a=(zt>zb).astype(np.float32);c=np.clip(sh,0,1)+.10*(cv2.resize(r.rand(12,12).astype(np.float32),(s,s))-.5);ed=np.abs(cv2.Laplacian(sh.astype(np.float32),-1))>.02;c=np.where(ed,np.minimum(c+.25,1.),c)
        out.append(cv2.GaussianBlur(np.stack([c*a,a],-1).astype(np.float32),(3,3),0))
    return np.stack(out)
ATL=grain_atlas()
@njit(fastmath=True)
def _grains(I,Z,p,rad,idx,ang,light,al,blur):
    h,w=Z.shape;s=ATL.shape[1]
    for i in range(len(p)):
        z=p[i,2];r=rad[i]
        if z<.01 or r<=0: continue
        R=r+blur[i];x0=max(0,int(p[i,0]-R-1));x1=min(w-1,int(p[i,0]+R+2));y0=max(0,int(p[i,1]-R-1));y1=min(h-1,int(p[i,1]+R+2));c=math.cos(ang[i]);sn=math.sin(ang[i])
        area=1. if blur[i]<=0 else max(.10,(r/R)**1.25)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                if Z[y,x]<z: continue
                dx=x-p[i,0];dy=y-p[i,1]
                if blur[i]>r*.5:
                    d=math.sqrt(dx*dx+dy*dy);a=min(max((R-d)/max(R*.40,.8),0.),1.)*al[i]*area;v=.85+.15*min(d/R,1.)
                elif r<2.2:
                    d=math.sqrt(dx*dx+dy*dy);a=min(max(r+.5-d,0.),1.)*al[i];v=.7+.3*((idx[i]*7)%5)/4
                else:
                    u=(( dx*c+dy*sn)/r*.87+1)*.5*s;q=((-dx*sn+dy*c)/r*.87+1)*.5*s;a0=int(u);b0=int(q)
                    if a0<0 or b0<0 or a0>=s-1 or b0>=s-1: continue
                    fu=u-a0;fv=q-b0;T=ATL[idx[i]];va=(T[b0,a0,0]*(1-fu)+T[b0,a0+1,0]*fu)*(1-fv)+(T[b0+1,a0,0]*(1-fu)+T[b0+1,a0+1,0]*fu)*fv
                    aa=(T[b0,a0,1]*(1-fu)+T[b0,a0+1,1]*fu)*(1-fv)+(T[b0+1,a0,1]*(1-fu)+T[b0+1,a0+1,1]*fu)*fv
                    if aa<.02: continue
                    v=va/aa;a=aa*al[i]
                if a>0:
                    for k in range(3): I[y,x,k]=I[y,x,k]*(1-a)+light[i,k]*v*a
def grains(I,Z,P,size,cam,light=(1.,1.,1.),alpha=1.,focus=None,ap=0.,t=0.,spin=1.):
    """P (n,3) mundo; size radio en m"""
    p=project(P,cam);n=len(p);k=np.arange(n);size=np.broadcast_to(size,(n,));z=np.maximum(p[:,2],1e-3);r=size*cam['f']/z
    bl=np.zeros(n) if focus is None else np.minimum(ap*cam['f']*np.abs(z-focus)/(z*focus)*.5,13);bl=np.where(bl<.8,0,bl)
    al=np.broadcast_to(alpha,(n,))*np.clip(r/.55,0,1);r=np.maximum(r,.55);o=np.argsort(-z);l=np.broadcast_to(f3(light),(n,3));an=k*1.7+t*spin*(1+(k%7)*.4)*np.where(k%2,1,-1)
    ok=o[(p[o,2]>.02)&(p[o,0]>-80)&(p[o,0]<W+80)&(p[o,1]>-80)&(p[o,1]<H+80)&(al[o]>.01)]
    if len(ok): _grains(I,Z.astype(np.float32),p[ok].astype(np.float32),np.minimum(r[ok],150).astype(np.float32),(k[ok]*5)%len(ATL),an[ok].astype(np.float32),l[ok].astype(np.float32),al[ok].astype(np.float32),bl[ok].astype(np.float32))
# ---- luz
def rays(I,xy,amt,thr=.6,n=28,dec=.955,ext=.75):
    s=4;J=cv2.resize(I,(W//s,H//s),interpolation=cv2.INTER_AREA);J=np.maximum(J-thr,0);J=np.minimum(J,3.);a=J.copy();x,y=xy[0]/s,xy[1]/s;q=1.;tot=1.
    for k in range(1,n):
        sc=1+ext*k/n*1.6;M=np.float32([[sc,0,x*(1-sc)],[0,sc,y*(1-sc)]]);q*=dec;a+=q*cv2.warpAffine(J,M,(W//s,H//s),flags=cv2.INTER_LINEAR);tot+=q
    a=cv2.GaussianBlur(a/tot,(0,0),2.5);a=(a@f3([.3,.6,.1]))[...,None]*f3([1.35,.92,.52]);return I+amt*cv2.resize(a,(W,H),interpolation=cv2.INTER_LINEAR)
def bloom(I,amt=.18,thr=.8):
    J=cv2.resize(I,(W//4,H//4),interpolation=cv2.INTER_AREA);J=np.minimum(np.maximum(J-thr,0),6);o=0
    for sg,w_ in((3,.5),(10,.3),(32,.2)): 
        if sg<=10:o=o+w_*cv2.GaussianBlur(J,(0,0),sg)
        else: k=cv2.resize(J,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA);o=o+w_*cv2.resize(cv2.GaussianBlur(k,(0,0),sg/4),(J.shape[1],J.shape[0]))
    return I+amt*4*cv2.resize(o,(W,H),interpolation=cv2.INTER_LINEAR)
_yy,_xx=np.mgrid[0:H,0:W].astype(np.float32);_rr=np.sqrt(((_xx-W/2)/(W*.78))**2+((_yy-H/2)/(H*.68))**2)
def vig(a=.55): return (1-a*np.clip((_rr-.35)/.75,0,1)**1.7)[...,None].astype(np.float32)
VG={}
def smoke(I,cam,col,amt,t,z=None,scale=1.,y0=0,y1=H,Z=None):
    """humo/niebla flotante en pantalla con paralaje"""
    s=4;yy,xx=np.mgrid[0:H//s,0:W//s].astype(np.float32);az=math.atan2(-cam['M'][0,2],-cam['M'][1,2]);u0=(xx*s/1024*.8*scale+az*1.2+t*.018)*1024;v0=(yy*s/1024*1.5*scale-t*.010+cam['eye'][2]*.02)*1024
    u=np.float32(u0%1024);v=np.float32(v0%1024);a=cv2.remap(NZ,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP);b=cv2.remap(NZ,np.float32((u0*.5+t*13)%1024),np.float32((v0*.55+200)%1024),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP);m=np.clip(a*b*2.6-.42,0,1)
    g=np.clip((yy*s-y0)/max(1,(y1-y0)),0,1);m=m*np.clip(np.sin(np.pi*np.clip(g,0,1)),0,1)**.7;m=cv2.resize(m.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)[...,None]*amt
    if Z is not None: m=m*np.clip((Z-z)/(z*.5),0,1)[...,None].astype(np.float32)
    return I*(1-m*.7)+f3(col)*m
@njit(parallel=True,fastmath=True)
def _tone(I,out,exp,sat,lift):
    h,w,_=I.shape
    for y in prange(h):
        for x in range(w):
            r=I[y,x,0]*exp;g=I[y,x,1]*exp;b=I[y,x,2]*exp;l=.2126*r+.7152*g+.0722*b;r=max(l+(r-l)*sat,0.);g=max(l+(g-l)*sat,0.);b=max(l+(b-l)*sat,0.)
            for k in range(3):
                v=(r if k==0 else (g if k==1 else b));v=(v*(2.51*v+.03))/(v*(2.43*v+.59)+.14);v=min(max(v,0.),1.);v=1.055*v**(1/2.4)-.055 if v>.0031308 else v*12.92
                out[y,x,k]=lift[k]*(1-v)+v
def tone(I,exp=1.,sat=1.08,lift=(.022,.036,.062)):
    o=np.empty(I.shape,np.float32);_tone(np.ascontiguousarray(I.astype(np.float32)),o,exp,sat,f3(lift));return o
def u8(I): return (np.clip(I,0,1)*255+.5).astype(np.uint8)
