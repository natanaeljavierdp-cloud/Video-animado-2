import numpy as np,cv2,math
from numba import njit,prange
@njit(parallel=True,fastmath=True,cache=True)
def ssao(Z,fx,cx,cy,rad,strength):
    h,w=Z.shape;out=np.ones((h,w),np.float32)
    for y in prange(h):
        for x in range(w):
            z=Z[y,x]
            if z>300:continue
            r=rad*fx/z
            if r<1.5:continue
            r=min(r,70.)
            a0=((x*12.9898+y*78.233)%6.2831);occ=0.
            # local plane slope
            x1=min(x+1,w-1);y1=min(y+1,h-1);dx=Z[y,x1]-z;dy=Z[y1,x]-z
            if abs(dx)>.05*z:dx=0.
            if abs(dy)>.05*z:dy=0.
            for i in range(10):
                a=a0+i*2.39996;q=r*math.sqrt((i+.5)/10)
                ox=q*math.cos(a);oy=q*math.sin(a);sx=int(x+ox);sy=int(y+oy)
                if sx<0 or sy<0 or sx>=w or sy>=h:continue
                d=(z+dx*ox+dy*oy)-Z[sy,sx]
                if d>.012*z*.3+.004: occ+=1./(1.+(d/rad)**2)
            out[y,x]=max(0.,1.-strength*occ/10)
    return out
@njit(parallel=True,fastmath=True,cache=True)
def shade(A,Z,N,AO,sky,cam,Rm,fx,L,SM,SP,amb_up,amb_dn,fog,fogd,emi_gain,spec,airk):
    """L rows: x y z r g b radius shadow air wrap ; SM shadow depth maps; SP rows: matrix 3x3,pos3,f,bias"""
    h,w=Z.shape;out=np.empty((h,w,3),np.float32);nl=L.shape[0]
    cx=w*.5;cy=h*.5;sn=SM.shape[1]
    for y in prange(h):
        for x in range(w):
            z=Z[y,x];sk=z>390
            dx=(x+.5-cx)/fx;dy=-(y+.5-cy)/fx
            wx=Rm[0,0]*dx+Rm[0,1]*dy-Rm[0,2];wy=Rm[1,0]*dx+Rm[1,1]*dy-Rm[1,2];wz=Rm[2,0]*dx+Rm[2,1]*dy-Rm[2,2]
            ln=math.sqrt(wx*wx+wy*wy+wz*wz)
            D=(60. if sk else min(z,60.))*ln
            ux=wx/ln;uy=wy/ln;uz=wz/ln
            if sk:
                r=sky[y,x,0];g=sky[y,x,1];b=sky[y,x,2]
            else:
                px=cam[0]+wx*z;py=cam[1]+wy*z;pz=cam[2]+wz*z
                ar=A[y,x,0];ag=A[y,x,1];ab=A[y,x,2]
                if min(ar,ag,ab)>=.4995:
                    r=(ar-.5)*2*emi_gain;g=(ag-.5)*2*emi_gain;b=(ab-.5)*2*emi_gain
                else:
                    ar=min(ar*2,1.);ag=min(ag*2,1.);ab=min(ab*2,1.)
                    nx=N[y,x,0]*2-1;ny=N[y,x,1]*2-1;nz=N[y,x,2]*2-1
                    Nx=Rm[0,0]*nx+Rm[0,1]*ny+Rm[0,2]*nz;Ny=Rm[1,0]*nx+Rm[1,1]*ny+Rm[1,2]*nz;Nz=Rm[2,0]*nx+Rm[2,1]*ny+Rm[2,2]*nz
                    q=1./math.sqrt(Nx*Nx+Ny*Ny+Nz*Nz+1e-9);Nx*=q;Ny*=q;Nz*=q
                    ao=AO[y,x];k=.5+.5*Nz
                    sr=(amb_dn[0]*(1-k)+amb_up[0]*k)*ao;sg=(amb_dn[1]*(1-k)+amb_up[1]*k)*ao;sb=(amb_dn[2]*(1-k)+amb_up[2]*k)*ao
                    pr=0.;pg=0.;pb=0.
                    for i in range(nl):
                        lx=L[i,0]-px;ly=L[i,1]-py;lz=L[i,2]-pz
                        d2=lx*lx+ly*ly+lz*lz;R=L[i,6];at=R*R/(R*R+d2)
                        if at<.004:continue
                        if L[i,7]==-2 and py<3.2:continue
                        d=math.sqrt(d2)+1e-6;lx/=d;ly/=d;lz/=d
                        wr=L[i,9];nd=(Nx*lx+Ny*ly+Nz*lz+wr)/(1+wr)
                        if nd<=0:continue
                        s=1.;si=int(L[i,7])
                        if si>=0:
                            qx=px+Nx*.03-SP[si,9];qy=py+Ny*.03-SP[si,10];qz=pz+Nz*.03-SP[si,11]
                            vx=SP[si,0]*qx+SP[si,3]*qy+SP[si,6]*qz;vy=SP[si,1]*qx+SP[si,4]*qy+SP[si,7]*qz;vz=-(SP[si,2]*qx+SP[si,5]*qy+SP[si,8]*qz)
                            if vz>.05:
                                f=SP[si,12]*sn;su=f*vx/vz+sn*.5;sv=-f*vy/vz+sn*.5
                                if su>3 and sv>3 and su<sn-4 and sv<sn-4:
                                    c=0;bi=SP[si,13]*(1+vz*.1)
                                    j0=((x*7+y*13)&3)*.35
                                    for oy in range(-2,3):
                                        for ox in range(-2,3):
                                            if SM[si,int(sv+oy*1.3+j0),int(su+ox*1.3+j0)]>vz-bi:c+=1
                                    s=c/25.
                                elif SP[si,14]>0: s=0.
                            elif SP[si,14]>0: s=0.
                        at*=nd*s*(.35+.65*ao)
                        sr+=L[i,3]*at;sg+=L[i,4]*at;sb+=L[i,5]*at
                        hx=lx-ux;hy=ly-uy;hz=lz-uz;q=1./math.sqrt(hx*hx+hy*hy+hz*hz+1e-9)
                        sp=max(0.,(Nx*hx+Ny*hy+Nz*hz)*q);sp=sp*sp;sp=sp*sp;sp=sp*sp;sp=sp*sp;sp=sp*sp*spec*at*min(1.,.08+1.6*max(ar,ag,ab))
                        pr+=L[i,3]*sp;pg+=L[i,4]*sp;pb+=L[i,5]*sp
                    r=ar*sr+pr;g=ag*sg+pg;b=ab*sb+pb
                f=math.exp(-D*fogd);r=r*f+fog[0]*(1-f);g=g*f+fog[1]*(1-f);b=b*f+fog[2]*(1-f)
            if airk>0:
                for i in range(nl):
                    if L[i,8]<=0:continue
                    ox=L[i,0]-cam[0];oy=L[i,1]-cam[1];oz=L[i,2]-cam[2]
                    t0=ox*ux+oy*uy+oz*uz;h2=ox*ox+oy*oy+oz*oz-t0*t0;H=math.sqrt(max(h2,1e-4)+.012)
                    v=(math.atan((D-t0)/H)+math.atan(t0/H))/H*airk*L[i,8]*L[i,6]*.1
                    v=v*v/(v+.06)
                    r+=L[i,3]*v;g+=L[i,4]*v;b+=L[i,5]*v
            out[y,x,0]=r;out[y,x,1]=g;out[y,x,2]=b
    return out
@njit(fastmath=True,cache=True)
def splat(img,Z,pts):
    """pts: sx sy depth radius r g b ; soft discs, depth tested"""
    h,w,_=img.shape
    for i in range(pts.shape[0]):
        x0=pts[i,0];y0=pts[i,1];d=pts[i,2];R=pts[i,3]
        for y in range(max(0,int(y0-R-1)),min(h,int(y0+R+2))):
            for x in range(max(0,int(x0-R-1)),min(w,int(x0+R+2))):
                if Z[y,x]<d:continue
                q=math.sqrt((x-x0)**2+(y-y0)**2)/R
                if q>=1:continue
                k=(1-q*q);k=k if R>4 else k*k
                if R>4:k=min(1.,k*2.2)
                img[y,x,0]+=pts[i,4]*k;img[y,x,1]+=pts[i,5]*k;img[y,x,2]+=pts[i,6]*k
def blur(a,s):
    if s<=0:return a
    f=max(1,int(s/2.5));h,w=a.shape[:2]
    if f>1:
        b=cv2.resize(a,(max(2,w//f),max(2,h//f)),interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(b,(0,0),s/f),(w,h),interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a,(0,0),s)
def dof(img,Z,focus,near,far,mx):
    """near/far: distance over which blur saturates"""
    z=np.minimum(Z,focus*20)
    cf=np.clip((z-focus*1.08)/far,0,1);cn=np.clip((focus*.92-z)/near,0,1)
    if mx<=0:return img
    s1=blur(img,mx*.35);s2=blur(img,mx)
    cf[Z>390]*=.35;c=cf[...,None].astype(np.float32)
    o=np.where(c<.5,img*(1-2*c)+s1*2*c,s1*(2-2*c)+s2*(2*c-1))
    if cn.max()>.02:
        cb=blur(cn.astype(np.float32),mx*.7);cb=np.clip(np.maximum(cb*1.3,cn),0,1)[...,None]
        o=o*(1-cb)+s2*cb
    return o.astype(np.float32)
_V={}
def vig(h,w):
    if (h,w) not in _V:
        y,x=np.mgrid[0:h,0:w].astype(np.float32);d=((x/w-.5)*1.1)**2+((y/h-.5)*1.15)**2
        _V[h,w]=np.clip(1-1.25*d,0,1)[...,None]
    return _V[h,w]
def post(img,expo=1.,bloom=.55,sat=1.08,vg=True):
    img=np.maximum(img,0)*expo
    br=np.minimum(np.maximum(img-.75,0),6);h,w=img.shape[:2]
    b=cv2.resize(br,(w//4,h//4),interpolation=cv2.INTER_AREA)
    g=.45*cv2.GaussianBlur(b,(0,0),2.2)+.32*cv2.GaussianBlur(b,(0,0),7)+.23*blur(b,24)
    img=img+bloom*cv2.resize(g,(w,h),interpolation=cv2.INTER_LINEAR)
    if vg:img=img*vig(h,w)
    a=img*.72;t=(a*(2.51*a+.03))/(a*(2.43*a+.59)+.14)
    l=t@np.array([.3,.59,.11],np.float32);t=l[...,None]+(t-l[...,None])*sat
    return np.clip(t,0,1)**(1/2.2)
def project(P,cam,Rm,fx,w,h):
    v=(np.asarray(P,np.float32)-cam)@Rm;d=-v[:,2];ok=d>.05;dd=np.where(ok,d,1)
    return w*.5+fx*v[:,0]/dd,h*.5-fx*v[:,1]/dd,d,ok
