"""Iluminacion y composicion por pixel (numba) a partir de color+profundidad de Workbench."""
import numpy as np,math
from numba import njit,prange
F=np.float32
O=dict(parallel=True,fastmath=True,cache=True)
I=dict(fastmath=True,cache=True,inline='always')
# ---------------- ruido y oceano ----------------
def _spec_noise(N,beta,seed,ridge=False):
    r=np.random.default_rng(seed);k=np.fft.fftfreq(N)*N;kx,ky=np.meshgrid(k,k,indexing='ij');kk=np.sqrt(kx**2+ky**2);kk[0,0]=1
    a=np.fft.ifft2(np.fft.fft2(r.normal(size=(N,N)))*kk**(-beta)*(kk<N*.45)).real;a[...]=(a-a.mean())/a.std()
    return a
def make_noise():
    n1=_spec_noise(1024,1.55,1);n2=_spec_noise(1024,1.35,2)
    b=1-np.abs(_spec_noise(1024,1.7,3))*1.1;b=.6*b+.4*(1-np.abs(_spec_noise(1024,1.3,4)))
    f=lambda a:(np.clip(a/2.6*.5+.5,0,1)).astype(F)
    # espuma: celdas en encaje
    from scipy.spatial import cKDTree
    r=np.random.default_rng(5);N=1024;foam=np.zeros((N,N))
    wx=_spec_noise(N,1.6,6)*9;wy=_spec_noise(N,1.6,7)*9;yy,xx=np.mgrid[:N,:N]
    for n,w in((260,.5),(1100,.32),(4200,.18)):
        p=r.random((n,2))*N;q=np.concatenate([p+np.array([a,b_])*N for a in(-1,0,1) for b_ in(-1,0,1)]);d,_=cKDTree(q).query(np.stack([(yy+wy).ravel(),(xx+wx).ravel()],1),k=2,workers=4)
        e=(d[:,1]-d[:,0]).reshape(N,N)/math.sqrt(N*N/n);foam+=w*np.exp(-(e/.13)**2)
    return np.stack([f(n1),f(n2),np.clip(b,0,1).astype(F),np.clip(foam*1.25,0,1).astype(F)],-1).copy()
class Mar:
    """dos cascadas FFT + detalle; campos: altura, dx, dy, sx, sy, espuma"""
    def __init__(s,wind=23.,dirw=(.55,-.83)):
        s.N=256;s.L=(210.,47.,9.7);s.c=[];d=np.array(dirw)/np.hypot(*dirw)
        for q,(L,std) in enumerate(zip(s.L,(1.75,.27,.030))):
            r=np.random.default_rng(20+q);N=s.N;k=np.fft.fftfreq(N)*N*2*np.pi/L;kx,ky=np.meshgrid(k,k,indexing='ij');K=np.sqrt(kx**2+ky**2);K[0,0]=1
            Lw=wind**2/9.81*(.55 if q==0 else 1);P=np.exp(-1/(K*Lw)**2)/K**4*(.25+((kx*d[0]+ky*d[1])/K)**2)*np.where(kx*d[0]+ky*d[1]<0,.12,1)
            lo=2*np.pi/L*1.5;hi=2*np.pi/L*70;P*=(K>lo)*np.exp(-(K/hi)**2);P[0,0]=0
            h0=(r.normal(size=(N,N))+1j*r.normal(size=(N,N)))*np.sqrt(P);w=np.sqrt(9.81*K);h=np.fft.ifft2(h0+np.conj(np.roll(h0[::-1,::-1],(1,1),(0,1))));h0*=std/h.real.std()
            s.c.append((h0,np.conj(np.roll(h0[::-1,::-1],(1,1),(0,1))),w,kx,ky,K))
    def campos(s,t):
        out=np.zeros((3,s.N,s.N,6),F)
        for q,(h0,hc,w,kx,ky,K) in enumerate(s.c):
            H=h0*np.exp(1j*w*t)+hc*np.exp(-1j*w*t);f=np.fft.ifft2;ch=(1.15,.9,.6)[q]
            a=f(np.stack([H,1j*kx/K*H,1j*ky/K*H,1j*kx*H,1j*ky*H,-kx*kx/K*H,-ky*ky/K*H,-kx*ky/K*H]),axes=(1,2)).real
            J=(1+ch*a[5])*(1+ch*a[6])-(ch*a[7])**2
            out[q]=np.stack([a[0],a[1]*ch,a[2]*ch,a[3],a[4],J],-1)
        return out
@njit(**I)
def tex4(T,u,v):
    N=T.shape[0];u=u*N;v=v*N;i=math.floor(u);j=math.floor(v);fu=u-i;fv=v-j;i0=int(i)%N;j0=int(j)%N;i1=(i0+1)%N;j1=(j0+1)%N
    a=(1-fu)*(1-fv);b=fu*(1-fv);c=(1-fu)*fv;d=fu*fv
    return i0,j0,i1,j1,a,b,c,d
@njit(**I)
def smp(T,u,v,k):
    i0,j0,i1,j1,a,b,c,d=tex4(T,u,v);return T[i0,j0,k]*a+T[i1,j0,k]*b+T[i0,j1,k]*c+T[i1,j1,k]*d
@njit(**I)
def sst(a,b,x):
    t=(x-a)/(b-a);t=min(1.,max(0.,t));return t*t*(3-2*t)
@njit(**I)
def terr(Tz,x,y):
    u=(x+90)*2;v=(y+90)*2
    if u<0 or v<0 or u>=359 or v>=163:return -3.
    i=int(u);j=int(v);a=u-i;b=v-j
    return (Tz[i,j]*(1-a)+Tz[i+1,j]*a)*(1-b)+(Tz[i,j+1]*(1-a)+Tz[i+1,j+1]*a)*b
@njit(**I)
def largo(z):return 67.5*(.925+.075*min(1.2,max(0.,z/10.4))**.6)
@njit(**I)
def ancho(x,z):
    t=min(1.05,max(0.,z/10.4));s=min(1.,abs(x)/largo(z));s2=s*s;return 11.25*(1-s2*s2*s2*s)**.62*(.70+.30*t**.42)
@njit(**I)
def amp(x,y):
    r=math.sqrt((x/46)**2+((y+34)/27)**2);a=.16+.84*sst(.8,2.0,r);dh=max(abs(x)-67.5,abs(y)-11.25);a*=.34+.66*sst(0.,26.,dh)
    return a*(1+.40*sst(0.,60.,y))
NIV=.30
@njit(**I)
def ola(x,y,W):
    """oleada solitaria para el choque: W=(x0,y0,dirx,diry,altura,ancho,avance)"""
    if W[4]<=0:return 0.
    s=(x-W[0])*W[2]+(y-W[1])*W[3]-W[6];l=(x-W[0])*-W[3]+(y-W[1])*W[2];g=(s/W[5]) ;return W[4]*math.exp(-(l/26)**2)*(math.exp(-g*g*(3.2 if s>0 else .8)))
@njit(**O)
def mar_malla(V,cam,az,half,CF,Ls,W,NA,NR,rmax,ola2=1.):
    for i in prange(NA):
        a=az+(i/(NA-1)*2-1)*half;ca=math.cos(a);sa=math.sin(a)
        for j in range(NR):
            r=.4*(rmax/.4)**(j/(NR-1));x=cam[0]+ca*r;y=cam[1]+sa*r;A=amp(x,y);h=0.;dx=0.;dy=0.
            for q in range(2):
                f=1. if q==0 else max(0.,1-r/500);u=x/Ls[q];v=y/Ls[q];h+=smp(CF[q],u,v,0)*f;dx+=smp(CF[q],u,v,1)*f;dy+=smp(CF[q],u,v,2)*f
            z=NIV+A*h*ola2+ola(x,y,W)
            if abs(y)<ancho(x,max(z,0.))-.3 and abs(x)<66.5:z=-3.
            k=i*NR+j;V[k,0]=x+dx*A*ola2;V[k,1]=y+dy*A*ola2;V[k,2]=z
# ---------------- cielo ----------------
@njit(**I)
def env(dx,dy,dz,amb,B,nb):
    """cielo suave de baja frecuencia para reflejos"""
    h=max(dz,0.);g=math.exp(-h*3.);r=amb[0]*(.35+1.1*g);gg=amb[1]*(.35+1.1*g);b=amb[2]*(.35+1.1*g)
    for k in range(nb):
        c=dx*B[k,0]+dy*B[k,1]+dz*B[k,2];w=B[k,3]*(math.exp((c-1)*9.)*.13+math.exp((c-1)*90.)*.5);r+=w*.30;gg+=w*.56;b+=w*1.
    return r,gg,b
@njit(**O)
def cielo(out,R,tx,ty,cam,t,N,amb,B,nb,calma,giro):
    H,W=out.shape[:2]
    for i in prange(H):
        yv=(1-2*(i+.5)/H)*ty
        for j in range(W):
            xv=(2*(j+.5)/W-1)*tx;dx=R[0,0]*xv+R[0,1]*yv-R[0,2];dy=R[1,0]*xv+R[1,1]*yv-R[1,2];dz=R[2,0]*xv+R[2,1]*yv-R[2,2];il=1/math.sqrt(dx*dx+dy*dy+dz*dz);dx*=il;dy*=il;dz*=il
            h=max(dz,0.);p=1/(h+.13);u=dx*p*.42+cam[0]*.0009;v=dy*p*.42+cam[1]*.0009
            qx=u-.1;qy=v-1.0;rr=math.sqrt(qx*qx+qy*qy);an=giro*.62/(.30+rr)+t*.045*giro;ca=math.cos(an);sa=math.sin(an);u2=.1+ca*qx-sa*qy+t*.006;v2=1.0+sa*qx+ca*qy
            w1=smp(N,u2*.17+.3,v2*.17,0)-.5;w2=smp(N,u2*.17,v2*.17+.4,1)-.5;a=u2+w1*.55;b=v2+w2*.55
            d1=smp(N,a*.13,b*.13,0);d2=smp(N,a*.31+.2,b*.31,1);d3=smp(N,a*.9,b*.9+.1,0);D=.46*d1+.34*d2+.20*d3
            # relieve: densidad desplazada hacia arriba/luz
            o=.085;e1=smp(N,(a+o)*.13,(b+o*1.4)*.13,0);e2=smp(N,(a+o)*.31+.2,(b+o*1.4)*.31,1);e3=smp(N,(a+o*.5)*.9,(b+o*.7)*.9+.1,0);rel=(.46*e1+.34*e2+.20*e3)-D
            cov=sst(.36,.60,D);lit=max(0.,.22+rel*5.5);lit=min(lit,1.6);hz=math.exp(-h*5.)
            thin=(1-cov);base=.05+1.05*thin*thin*(.4+1.2*d3)+.50*hz+lit*.62*(.35+.65*cov);base=base**1.45*1.15
            r=amb[0]*base;g=amb[1]*base;bl=amb[2]*base
            for k in range(nb):
                # el rayo es casi vertical: distancia angular en acimut y algo en altura
                n=math.sqrt(dx*dx+dy*dy)+1e-6;c=(dx*B[k,0]+dy*B[k,1])/(n*math.sqrt(B[k,0]**2+B[k,1]**2)+1e-6);az=math.acos(min(1.,max(-1.,c)));eh=(h-B[k,4])
                gl=B[k,3]*(math.exp(-(az/.17)**2-(eh/.30)**2)*1.25+.42*math.exp(-(az/.62)**2)*math.exp(-h*.8)+.075);m=(.03+.95*thin*thin+lit*.85)*(.15+1.25*d3)
                r+=gl*m*.070;g+=gl*m*.140;bl+=gl*m*.265
            if calma>0:
                # claro con estrellas
                hole=calma*sst(.15,.95,1.30-math.sqrt((qx*1.5)**2+(qy*.62)**2)*1.75+(.5-D)*3.2);r=r*(1-hole)+hole*.0055;g=g*(1-hole)+hole*.0120;bl=bl*(1-hole)+hole*.0300
                sx=math.atan2(dx,dy)*190;sy=math.asin(dz)*190;ix=math.floor(sx);iy=math.floor(sy);hs=math.sin(ix*127.1+iy*311.7)*43758.5453;hs-=math.floor(hs);hu=math.sin(ix*269.5+iy*183.3)*43758.5453;hu-=math.floor(hu);hv=math.sin(ix*113.5+iy*271.9)*43758.5453;hv-=math.floor(hv)
                if hs>.93:
                    dd=(sx-ix-.2-.6*hu)**2+(sy-iy-.2-.6*hv)**2;st=math.exp(-dd*(110-70*(hs-.9)*10))*((hs-.93)*14.3)**5*(.75+.25*math.sin(t*5+hu*40))*hole*2.6;r+=st*.9;g+=st*.95;bl+=st
            out[i,j,0]=r;out[i,j,1]=g;out[i,j,2]=bl
# ---------------- solidos ----------------
@njit(**I)
def dispersa(cx,cy,cz,dx,dy,dz,L,px,py,pz,core):
    """dispersion de una luz puntual en la niebla (formula cerrada)"""
    qx=px-cx;qy=py-cy;qz=pz-cz;b=qx*dx+qy*dy+qz*dz;c=qx*qx+qy*qy+qz*qz;d=math.sqrt(max(c-b*b,0.)+core);return (math.atan((L-b)/d)+math.atan(b/d))/d
# parametros P (vector): ver 'PAR'
PAR={k:i for i,k in enumerate(['mundo','puerta','niebla','humedo','mar_z','osx','osy','osz','oss','resalte','lin0','lin1','bx','by','bz','borde','frente','tiempo','golpe','bump','pescena','rampaluz','vela_amb'])}
@njit(**O)
def solidos(out,A,Z,R,tx,ty,cam,amb,key,B,nb,LP,nl,CAP,nc,P,N,DOOR):
    H,W=Z.shape
    mundo=P[0]>0;camd=mundo and abs(cam[1])<11.3 and abs(cam[0])<66 and cam[2]>1.8 and cam[2]<12;mg0=.16 if camd else -.22;pl=P[1];wet0=P[3];oss=P[8];K=P[19]
    for i in prange(H):
        for j in range(W):
            al=A[i,j,3]
            if al<=.002:
                out[i,j,0]=0;out[i,j,1]=0;out[i,j,2]=0;continue
            z=Z[i,j]
            xv=(2*(j+.5)/W-1)*tx;yv=(1-2*(i+.5)/H)*ty
            rx=R[0,0]*xv+R[0,1]*yv-R[0,2];ry=R[1,0]*xv+R[1,1]*yv-R[1,2];rz=R[2,0]*xv+R[2,1]*yv-R[2,2]
            X=cam[0]+rx*z;Y=cam[1]+ry*z;Q=cam[2]+rz*z
            # normal por diferencias, lado con menor salto
            j2=j+1 if (j+1<W and (j==0 or abs(Z[i,min(j+1,W-1)]-z)<=abs(Z[i,j-1]-z))) else j-1
            i2=i+1 if (i+1<H and (i==0 or abs(Z[min(i+1,H-1),j]-z)<=abs(Z[i-1,j]-z))) else i-1
            x2=(2*(j2+.5)/W-1)*tx;za=Z[i,j2];y2=(1-2*(i2+.5)/H)*ty;zb=Z[i2,j]
            # en espacio de camara (x dcha, y arriba, z hacia camara)
            ax=x2*za-xv*z;ay=yv*za-yv*z;az=-(za-z);bx=xv*zb-xv*z;by=y2*zb-yv*z;bz=-(zb-z)
            if j2<j:ax=-ax;ay=-ay;az=-az
            if i2>i:bx=-bx;by=-by;bz=-bz
            nx=ay*bz-az*by;ny=az*bx-ax*bz;nz=ax*by-ay*bx;il=1/(math.sqrt(nx*nx+ny*ny+nz*nz)+1e-20);nx*=il;ny*=il;nz*=il
            if nx*xv+ny*yv-nz>0:nx=-nx;ny=-ny;nz=-nz
            ia=1/max(al,.05);r0=max(0.,A[i,j,0]*ia);g0=max(0.,A[i,j,1]*ia);b0=max(0.,A[i,j,2]*ia);lum=(r0+g0+b0)/3
            hm=0.;hon=0.;hs_=0.
            if not mundo:
                px=(X-P[12])/.30;py=(Y-P[13])/.425+.5;pq=Q-P[14]
                if px>.03 and px<.99 and py>.02 and py<.98 and pq>.028 and pq<.12:
                    sat=(r0-b0)/(r0+.03);hm=sst(.45,.80,sat)*sst(.05,.12,r0);yy=(1-py)*2900;hs_=(math.floor((yy-740)/174.)-P[10]+px)/(P[11]-P[10]);hon=1-sst(P[9]-.10,P[9]+.01,hs_)
                    g0=g0*(1-hm)+r0*.95*hm;b0=b0*(1-hm)+r0*.86*hm
            if K>0:
                jm=max(j-1,0);jp=min(j+1,W-1);im=max(i-1,0);ip=min(i+1,H-1)
                gx=(A[i,jp,0]+A[i,jp,1]+A[i,jp,2]-A[i,jm,0]-A[i,jm,1]-A[i,jm,2])/3;gy=(A[im,j,0]+A[im,j,1]+A[im,j,2]-A[ip,j,0]-A[ip,j,1]-A[ip,j,2])/3
                q=K/(lum+.02);gx=max(-.8,min(.8,gx*q));gy=max(-.8,min(.8,gy*q));nx-=gx;ny-=gy;il=1/math.sqrt(nx*nx+ny*ny+nz*nz);nx*=il;ny*=il;nz*=il
            wx=R[0,0]*nx+R[0,1]*ny+R[0,2]*nz;wy=R[1,0]*nx+R[1,1]*ny+R[1,2]*nz;wz=R[2,0]*nx+R[2,1]*ny+R[2,2]*nz
            dl=math.sqrt(rx*rx+ry*ry+rz*rz);dist=dl*z;vx=rx/dl;vy=ry/dl;vz=rz/dl
            nv=wx*vx+wy*vy+wz*vz;fx=vx-2*nv*wx;fy=vy-2*nv*wy;fz=vz-2*nv*wz;fre=.04+.96*(1-min(1.,abs(nv)))**5
            # coordenadas del arca (puede estar en miniatura sobre la Biblia)
            hx=(X-P[5])/oss;hy=(Y-P[6])/oss;hz=(Q-P[7])/oss
            mg=mg0 if hy*cam[1]>0 else .16
            if not mundo:mg=-.22
            if camd and abs(hx)>50 and abs(hy)<11.6:mg=9.
            dentro=hz>1.5 and hz<13.3 and (abs(hx)<66 or camd) and abs(hy)<(ancho(hx,hz)+mg if hz<10.35 else ancho(hx,10.4)-.12)
            if hz>11.45:dentro=dentro and hz<11.6
            r=0.;g=0.;b=0.;fig=False
            for k in range(nc):
                if hz>CAP[k,2]+.10 and hz<CAP[k,2]+CAP[k,4]*1.08 and (hx-CAP[k,0])**2+((hy-CAP[k,1])*.62)**2<(CAP[k,3]*1.35)**2:fig=True
            if mundo and not dentro and not fig and hy<-12.0 and dist<90 and not(abs(hx)<2.9 and hy>-28.2):
                q=.95*math.exp(-dist/38.)+.12;a1=smp(N,X*.19+Q*.23,Y*.19-Q*.17,1)-.5;a2=smp(N,X*.19+Q*.31+.4,Y*.19+Q*.11+.3,1)-.5;a3=smp(N,X*.8+Q*.7,Y*.8-Q*.6,1)-.5;a4=smp(N,X*.8-Q*.6+.5,Y*.8+Q*.7+.2,1)-.5
                wx+=q*(a1*1.5+a3*1.2);wy+=q*(a2*1.5+a4*1.2);wz+=q*(a1-a2)*.8;il=1/math.sqrt(wx*wx+wy*wy+wz*wz);wx*=il;wy*=il;wz*=il
                if wx*vx+wy*vy+wz*vz>0:
                    c=wx*vx+wy*vy+wz*vz+.02;wx-=c*vx;wy-=c*vy;wz-=c*vz
                nv=wx*vx+wy*vy+wz*vz;fx=vx-2*nv*wx;fy=vy-2*nv*wy;fz=vz-2*nv*wz
            if dentro:
                e0=.30 if mundo else .9
                hw=.55+.45*wz;r=r0*e0*1.0*hw;g=g0*e0*.50*hw;b=b0*e0*.20*hw
                if hz>9.3: # luz bajo el techo: se ve por la abertura
                    q=.35+1.25*smp(N,hx*.031,hy*.05+P[17]*.012,1);r+=q*1.0*(.25+1.6*r0);g+=q*.29*(.25+1.6*g0);b+=q*.04*(.25+1.6*b0)
            else:
                hw=.5+.5*wz;ao=1.
                r=r0*amb[0]*(.30+1.1*hw)*2.6;g=g0*amb[1]*(.30+1.1*hw)*2.6;b=b0*amb[2]*(.30+1.1*hw)*2.6
                kd=wx*key[0]+wy*key[1]+wz*key[2];kd=max(0.,kd*.85+.15);r+=r0*kd*key[3];g+=g0*kd*key[4];b+=b0*kd*key[5]
                wet=wet0*(.5+.5*min(1.,max(0.,wz+.6)))*(.12 if fig else 1.)
                er,eg,eb=env(fx,fy,fz,amb,B,nb);w=fre*wet*(1. if fz>-.1 else .25);r+=er*w*1.1;g+=eg*w*1.1;b+=eb*w*1.1
                sp=max(0.,fx*key[0]+fy*key[1]+fz*key[2])**26*wet*.22;r+=sp*key[3];g+=sp*key[4];b+=sp*key[5]
                for k in range(nb):
                    c=wx*B[k,0]+wy*B[k,1]+wz*B[k,2];c=max(0.,c*.8+.2);s=max(0.,fx*B[k,0]+fy*B[k,1]+fz*B[k,2]);s=s**26*wet*.9+(1-abs(nv))**3*wet*.10
                    e=B[k,3]*1.05;fl=B[k,3]*.30*hw   # relleno del destello en las nubes
                    r+=(r0*(c*e+fl)+s*e*.35)*.55;g+=(g0*(c*e+fl)+s*e*.35)*.78;b+=(b0*(c*e+fl)+s*e*.35)*1.1
            if pl>0 and not dentro:
                # luz dorada de la puerta: rectangulo emisor
                x0=-DOOR[0];x1=DOOR[1];px=min(x1-.4,max(x0+.4,hx));pz=min(7.2,max(2.6,hz));lx=px-hx;ly=-11.55-hy;lz=pz-hz;d2=lx*lx+ly*ly+lz*lz;dd=math.sqrt(d2)+1e-6;lx/=dd;ly/=dd;lz/=dd
                if ly>0:
                    s=1.
                    for k in range(nc):
                        # sombra de cada figura: capsula vertical
                        cx=CAP[k,0];cy=CAP[k,1];
                        if cy>hy+.05:
                            m=(cy-hy)/(-11.5-hy+1e-6)
                            if m<1:
                                sx=hx+(0.-hx)*m;szz=hz+(4.6-hz)*m
                                if szz<CAP[k,2]+CAP[k,4] and szz>CAP[k,2]-.3:s*=1-.80*(1-sst(CAP[k,3]*.75,CAP[k,3]*1.25+.35*m+.03*(cy-hy),abs(sx-cx)))
                    c=max(0.,(wx*lx+wy*ly+wz*lz)*.86+.14);e=min(2.1,pl*s*ly**1.15*c*46/(d2+11.));r+=(r0+.004)*e;g+=(g0+.003)*e*.42;b+=(b0+.002)*e*.10
                    # reflejo mojado del vano
                    if fy>.02 and wet0>0:
                        m=(-11.55-hy)/fy
                        if m>0:
                            ux=hx+fx*m;uz=hz+fz*m;bl=.35+m*.10;w=sst(x0-bl,x0+bl*.4,ux)*(1-sst(x1-bl*.4,x1+bl,ux))*sst(2.-bl,2.+bl,uz)*(1-sst(8-bl,8+bl*2.,uz));e=pl*s*w*(fre*2.2+.10)*wet0*2.1*1.3/(1+.02*m*m*.3);r+=e;g+=e*.42;b+=e*.09
            for k in range(nl):
                lx=LP[k,0]-X;ly=LP[k,1]-Y;lz=LP[k,2]-Q
                if mundo and not dentro:continue
                d2=lx*lx+ly*ly+lz*lz;id=1/math.sqrt(d2+1e-9);c=(wx*lx+wy*ly+wz*lz)*id;c=max(0.,c*.82+.18);e=LP[k,3]*c/(d2+LP[k,4]);r+=r0*e*LP[k,5];g+=g0*e*LP[k,6];b+=b0*e*LP[k,7]
                s=max(0.,(fx*lx+fy*ly+fz*lz)*id)**30*.05*(1 if not dentro else 2.2)*LP[k,3]/(d2+LP[k,4]);r+=s*LP[k,5];g+=s*LP[k,6];b+=s*LP[k,7]
            if not mundo:
                r+=r0*P[22]*.9;g+=g0*P[22]*.72;b+=b0*P[22]*.62
                if hm>0:
                    ed=math.exp(-((hs_-P[9])/.05)**2)*hm;r*=1+hm*hon*.12+ed*.7;g*=1-hm*hon*.36+ed*.35;b*=1-hm*hon*.80
                if P[15]>0 and not dentro and lum>.22 and Q-P[14]<.09:  # borde encendido donde el arca atraviesa la pagina
                    if abs(hx)<80 and abs(hy)<24:
                        dh=max(abs(hy)-ancho(hx,max(.3,(P[14]+.055-P[7])/oss)),abs(hx)-66);e=P[15]*math.exp(-max(dh,0.)/3.2)*1.6;r+=e*(r0+.1);g+=e*.50*(g0+.1);b+=e*.13*(b0+.1)
            # niebla
            if mundo and not dentro and P[2]>0:
                T=math.exp(-P[2]*dist*(1+1.3*math.exp(-max(Q,0.)*.12)));er,eg,eb=env(vx,vy,.03,amb,B,nb);r=r*T+er*(1-T)*.62;g=g*T+eg*(1-T)*.62;b=b*T+eb*(1-T)*.62
            elif mundo and dentro:
                T=math.exp(-.0055*dist);r=r*T+.24*(1-T);g=g*T+.085*(1-T);b=b*T+.020*(1-T)
            out[i,j,0]=r;out[i,j,1]=g;out[i,j,2]=b
# ---------------- mar ----------------
@njit(**O)
def mar(out,Al,Z,R,tx,ty,cam,amb,key,B,nb,CF,Ls,W_,Tz,N,P,DOOR,t,sc):
    H,W=Z.shape;pl=P[1]
    for i in prange(H):
        yv=(1-2*(i+.5)/H)*ty
        for j in range(W):
            if Al[i,j]<=.002:continue
            z=Z[i,j];xv=(2*(j+.5)/W-1)*tx;rx=R[0,0]*xv+R[0,1]*yv-R[0,2];ry=R[1,0]*xv+R[1,1]*yv-R[1,2];rz=R[2,0]*xv+R[2,1]*yv-R[2,2]
            X=cam[0]+rx*z;Y=cam[1]+ry*z;Q=cam[2]+rz*z;dl=math.sqrt(rx*rx+ry*ry+rz*rz);dist=dl*z;vx=rx/dl;vy=ry/dl;vz=rz/dl
            A=amp(X,Y)*sc;x=X;y=Y;f1=max(0.,1-dist/500)
            for _ in range(2):
                dx=smp(CF[0],x/Ls[0],y/Ls[0],1)+f1*smp(CF[1],x/Ls[1],y/Ls[1],1);dy=smp(CF[0],x/Ls[0],y/Ls[0],2)+f1*smp(CF[1],x/Ls[1],y/Ls[1],2);x=X-dx*A;y=Y-dy*A
            f2=math.exp(-dist/70);sx=0.;sy=0.;h=smp(CF[0],x/Ls[0],y/Ls[0],0)
            J0=smp(CF[0],x/Ls[0],y/Ls[0],5);J1=smp(CF[1],x/Ls[1],y/Ls[1],5)
            sx=A*smp(CF[0],x/Ls[0],y/Ls[0],3)+math.exp(-dist/260)*(.35+.65*A)*smp(CF[1],x/Ls[1],y/Ls[1],3)+f2*1.2*smp(CF[2],x/Ls[2],y/Ls[2],3)
            sy=A*smp(CF[0],x/Ls[0],y/Ls[0],4)+math.exp(-dist/260)*(.35+.65*A)*smp(CF[1],x/Ls[1],y/Ls[1],4)+f2*1.2*smp(CF[2],x/Ls[2],y/Ls[2],4)
            oz=ola(X,Y,W_)
            if W_[4]>0:
                e=.4;sx+=(ola(X+e,Y,W_)-ola(X-e,Y,W_))/(2*e);sy+=(ola(X,Y+e,W_)-ola(X,Y-e,W_))/(2*e)
            il=1/math.sqrt(sx*sx+sy*sy+1);wx=-sx*il;wy=-sy*il;wz=il
            nv=wx*vx+wy*vy+wz*vz
            if nv>-.03:
                k=nv+.03;wx-=k*vx;wy-=k*vy;wz-=k*vz;il=1/math.sqrt(wx*wx+wy*wy+wz*wz);wx*=il;wy*=il;wz*=il;nv=-.03
            fx=vx-2*nv*wx;fy=vy-2*nv*wy;fz=abs(vz-2*nv*wz);fre=.02+.98*(1+nv)**5;fre=min(fre,.75)
            er,eg,eb=env(fx,fy,fz,amb,B,nb)
            # espuma: crestas que rompen + orilla + casco + encaje
            lace=max(smp(N,x/11.,y/11.,3),.75*smp(N,x/4.1+.3,y/4.1,3)) if dist<220 else .5
            brk=sst(.62,-.05,J0*min(1.,.35+A)+(1-min(1.,.35+A)))*1.3+sst(.45,-.35,J1)*.45*min(1.,A*1.4);drift=sst(.52,.80,smp(N,x/70+t*.004,y/70,0))*.55*min(1.,A*1.2)
            tz=terr(Tz,X,Y);dep=Q-tz;sh=(1-sst(.0,1.1,dep)) if tz>-2.6 else 0.;sh=sh*.9+(.55*sst(.35,.9,math.sin(dep*3.2-t*1.6+smp(N,X/20,Y/20,0)*9)*.5+.5)*(1-sst(.5,2.6,dep)) if tz>-2.8 else 0.)
            dh=max(abs(X)-largo(1.),abs(Y)-ancho(X,1.)) if abs(X)<67 else math.sqrt((abs(X)-64)**2+Y*Y)-3.;hl=math.exp(-max(dh,0.)/3.2)*1.1 if dh<20 else 0.
            if W_[4]>0:brk+=sst(.45,.95,oz/W_[4])*1.5*sst(1.5,3.5,W_[4])
            fo=min(1.6,brk+drift+sh+hl);mask=sst(1.02-fo*.95,1.30-fo*.62,lace*.75+.25+ (smp(N,x/2.1,y/2.1,1)-.5)*.35) if fo>.02 else 0.
            crest=max(0.,h*A+oz*.5);sss=.10+.45*sst(.2,3.2,crest)
            r=er*fre*1.15;g=eg*fre*1.15;b=eb*fre*1.15
            fl=0.;dr=amb[1]*2.6*(.6+.4*wz)
            for k in range(nb):
                c=wx*B[k,0]+wy*B[k,1]+wz*B[k,2];s=max(0.,fx*B[k,0]+fy*B[k,1]+fz*B[k,2])**70*B[k,3]*.9*fre*4;r+=s*.6;g+=s*.82;b+=s;fl+=B[k,3]*(.16+.34*max(0.,c))
            kd=max(0.,wx*key[0]+wy*key[1]+wz*key[2])
            L=dr*3.4+fl*.8+kd*key[4]*1.5
            r+=.006*L*(1+sss*1.5);g+=.022*L*(1+sss*5.);b+=.036*L*(1+sss*4.)
            fr=.50*amb[0]*3.2*(.55+.45*wz)+.62*(fl*.60+kd*key[3]*1.2);fg=.50*amb[1]*3.2*(.55+.45*wz)+.66*(fl*.82+kd*key[4]*1.2);fb=.50*amb[2]*3.0*(.55+.45*wz)+.70*(fl*1.08+kd*key[5]*1.2)
            if pl>0 and Y<-11.6:
                lx=0.-X;ly=-11.55-Y;lz=5.-Q;d2=lx*lx+ly*ly+lz*lz;dd=math.sqrt(d2);c=max(0.,(wx*lx+wy*ly+wz*lz)/dd*.8+.2);e=pl*(ly/dd)**1.15*c*46/(d2+9.);fr+=e*.7;fg+=e*.33;fb+=e*.09
                if fy>.02:
                    m=(-11.55-Y)/fy;ux=X+fx*m;uz=Q+fz*m;bl=.6+m*.16;w=sst(-DOOR[0]-bl,-DOOR[0]+bl*.4,ux)*(1-sst(DOOR[1]-bl*.4,DOOR[1]+bl,ux))*sst(1.-bl,2.+bl,uz)*(1-sst(8-bl,9+bl*2,uz));e=pl*w*(fre*1.5+.015)*1.15/(1+.004*m*m*.05);r+=e;g+=e*.46;b+=e*.11
            m=min(1.,mask);tex=.62+.38*lace;r=r*(1-m)+fr*m*tex;g=g*(1-m)+fg*m*tex;b=b*(1-m)+fb*m*tex
            T=math.exp(-P[2]*dist*(1+1.3*math.exp(-max(Q,0.)*.12)));er,eg,eb=env(vx,vy,.03,amb,B,nb);out[i,j,0]=r*T+er*(1-T)*.62;out[i,j,1]=g*T+eg*(1-T)*.62;out[i,j,2]=b*T+eb*(1-T)*.62
# ---------------- mezcla y volumen ----------------
@njit(**O)
def mezcla(C,Zc,sky,S,Sa,Zs,M,Ma,Zm):
    H,W=Zs.shape
    for i in prange(H):
        for j in range(W):
            a=Sa[i,j];m=Ma[i,j];zs=Zs[i,j];zm=Zm[i,j]
            for c in range(3):
                v=sky[i,j,c]
                if zs<=zm:v=v*(1-m)+M[i,j,c]*m;v=v*(1-a)+S[i,j,c]*a
                else:v=v*(1-a)+S[i,j,c]*a;v=v*(1-m)+M[i,j,c]*m
                C[i,j,c]=v
            z=1e6
            if a>.5:z=min(z,zs)
            if m>.5:z=min(z,zm)
            Zc[i,j]=z
@njit(**O)
def volumen(C,Zc,R,tx,ty,cam,VL,nv):
    """halos volumetricos de luces puntuales: VL=(x,y,z,int,nucleo,r,g,b,ymax)"""
    H,W=Zc.shape
    for i in prange(H):
        yv=(1-2*(i+.5)/H)*ty
        for j in range(W):
            xv=(2*(j+.5)/W-1)*tx;rx=R[0,0]*xv+R[0,1]*yv-R[0,2];ry=R[1,0]*xv+R[1,1]*yv-R[1,2];rz=R[2,0]*xv+R[2,1]*yv-R[2,2];dl=math.sqrt(rx*rx+ry*ry+rz*rz);L=min(Zc[i,j]*dl,900.);rx/=dl;ry/=dl;rz/=dl
            for k in range(nv):
                e=VL[k,3]*max(0.,dispersa(cam[0],cam[1],cam[2],rx,ry,rz,L,VL[k,0],VL[k,1],VL[k,2],VL[k,4]));C[i,j,0]+=e*VL[k,5];C[i,j,1]+=e*VL[k,6];C[i,j,2]+=e*VL[k,7]
@njit(fastmath=True,cache=True)
def trazos(C,Zc,S,n):
    """S=(x0,y0,x1,y1,z,ancho,alfa,r,g,b): segmentos suaves en pantalla"""
    H,W=Zc.shape
    for k in range(n):
        x0,y0,x1,y1,z,w,a,r,g,b=S[k,0],S[k,1],S[k,2],S[k,3],S[k,4],S[k,5],S[k,6],S[k,7],S[k,8],S[k,9]
        m=w+1.;xa=int(max(0,min(x0,x1)-m));xb=int(min(W-1,max(x0,x1)+m+1));ya=int(max(0,min(y0,y1)-m));yb=int(min(H-1,max(y0,y1)+m+1))
        if xb<xa or yb<ya:continue
        dx=x1-x0;dy=y1-y0;l2=dx*dx+dy*dy+1e-6
        for i in range(ya,yb+1):
            for j in range(xa,xb+1):
                if Zc[i,j]<z:continue
                px=j+.5-x0;py=i+.5-y0;t=min(1.,max(0.,(px*dx+py*dy)/l2));ex=px-t*dx;ey=py-t*dy;d=math.sqrt(ex*ex+ey*ey);f=1-d/m
                if f<=0:continue
                f=a*f*f*(3-2*f)*(.35+.65*min(1.,4*t*(1-t)+.2));C[i,j,0]=C[i,j,0]*(1-f)+r*f;C[i,j,1]=C[i,j,1]*(1-f)+g*f;C[i,j,2]=C[i,j,2]*(1-f)+b*f
@njit(fastmath=True,cache=True)
def bruma(C,Zc,S,n,N):
    """S=(x,y,z,radio,alfa,r,g,b,semilla): nubecillas de rocio con textura"""
    H,W=Zc.shape
    for k in range(n):
        x,y,z,R_,a,r,g,b,sd=S[k,0],S[k,1],S[k,2],S[k,3],S[k,4],S[k,5],S[k,6],S[k,7],S[k,8]
        xa=int(max(0,x-R_));xb=int(min(W-1,x+R_+1));ya=int(max(0,y-R_));yb=int(min(H-1,y+R_+1))
        if xb<xa or yb<ya or R_<.5:continue
        for i in range(ya,yb+1):
            for j in range(xa,xb+1):
                zz=Zc[i,j]-z
                if zz<-.5:continue
                u=(j+.5-x)/R_;v=(i+.5-y)/R_;d=u*u+v*v
                if d>=1:continue
                q=1-d;nn=smp(N,u*.09+sd,v*.09+sd*1.7,1);n2=smp(N,u*.35+sd,v*.35+sd*.7,1);f=a*q*q*max(0.,min(1.,(nn*.6+n2*.6-.36)*2.6))*min(1.,(zz+.5)*1.2);C[i,j,0]=C[i,j,0]*(1-f)+r*f;C[i,j,1]=C[i,j,1]*(1-f)+g*f;C[i,j,2]=C[i,j,2]*(1-f)+b*f
@njit(**O)
def llama(C,Zc,x,y,z,h,t,sd,inten,N):
    """llama de vela/lampara, base en (x,y) px, alto h px"""
    H,W=Zc.shape;ya=int(max(0,y-h*1.35));yb=int(min(H,y+h*.25));xa=int(max(0,x-h*.6));xb=int(min(W,x+h*.6))
    if yb<=ya or xb<=xa:return
    for i in prange(ya,yb):
        for j in range(xa,xb):
            if Zc[i,j]<z-.03:continue
            v=(y-(i+.5))/h;s=(smp(N,.13*sd+t*.45,v*.16-t*.42,0)-.5)*.42*max(0.,v)**1.3+.03*math.sin(t*9+sd)*v;u=(j+.5-x)/h-s
            if v<-.08:continue
            w=.145*max(0.,min(1.,(v+.08)*4.2))**.55*max(0.,1-v)**.72*(1+.35*max(0.,.45-v))+1e-4;d=abs(u)/w;e=max(0.,1-d*d)
            if v>1:e=0.
            e=e**.75;hot=e*(1-.35*v);blu=max(0.,1-(v+.04)*7)*e*.5
            C[i,j,0]+=inten*hot*3.4;C[i,j,1]+=inten*(hot**1.35)*2.05;C[i,j,2]+=inten*((hot**2.4)*.85+blu*.6)
@njit(**O)
def desplaza(C,Z,R,tx,ty,cam,R2,cam2,k,ns,out):
    """desenfoque de movimiento por reproyeccion de camara"""
    H,W=Z.shape
    for i in prange(H):
        for j in range(W):
            xv=(2*(j+.5)/W-1)*tx;yv=(1-2*(i+.5)/H)*ty;z=min(Z[i,j],3000.);X=cam[0]+(R[0,0]*xv+R[0,1]*yv-R[0,2])*z-cam2[0];Y=cam[1]+(R[1,0]*xv+R[1,1]*yv-R[1,2])*z-cam2[1];Q=cam[2]+(R[2,0]*xv+R[2,1]*yv-R[2,2])*z-cam2[2]
            cx=R2[0,0]*X+R2[1,0]*Y+R2[2,0]*Q;cy=R2[0,1]*X+R2[1,1]*Y+R2[2,1]*Q;cz=-(R2[0,2]*X+R2[1,2]*Y+R2[2,2]*Q)
            if cz<.05:vx=0.;vy=0.
            else:vx=((cx/cz/tx+1)*.5*W-j-.5)*k;vy=((1-cy/cz/ty)*.5*H-i-.5)*k
            m=math.sqrt(vx*vx+vy*vy)
            if m>30:vx*=30/m;vy*=30/m
            if m<.6:
                for c in range(3):out[i,j,c]=C[i,j,c]
                continue
            r=0.;g=0.;b=0.
            for s in range(ns):
                f=(s+.5)/ns-.5;a=min(H-1,max(0,int(i+.5+vy*f)));q=min(W-1,max(0,int(j+.5+vx*f)));r+=C[a,q,0];g+=C[a,q,1];b+=C[a,q,2]
            out[i,j,0]=r/ns;out[i,j,1]=g/ns;out[i,j,2]=b/ns
@njit(**O)
def dof(C,Zc,B1,B2,B3,foco,ap,mx,out):
    H,W=Zc.shape
    for i in prange(H):
        for j in range(W):
            q=min(mx,abs(1/max(Zc[i,j],.02)-1/foco)*ap)   # px
            if q<.5:
                for c in range(3):out[i,j,c]=C[i,j,c]
            elif q<4:
                f=(q-.5)/3.5
                for c in range(3):out[i,j,c]=C[i,j,c]*(1-f)+B1[i,j,c]*f
            elif q<11:
                f=(q-4)/7
                for c in range(3):out[i,j,c]=B1[i,j,c]*(1-f)+B2[i,j,c]*f
            else:
                f=min(1.,(q-11)/13)
                for c in range(3):out[i,j,c]=B2[i,j,c]*(1-f)+B3[i,j,c]*f
@njit(**O)
def revela(C,G,out,expo,vin,seed,sat,N):
    """curva filmica, vineta, grano"""
    H,W=C.shape[:2]
    for i in prange(H):
        np.random.seed(seed*7919+i)
        for j in range(W):
            u=(j/W-.5)*1.15;v=(i/H-.5);vg=1-vin*(u*u+v*v)**1.15*2.2;r=(C[i,j,0]+G[i,j,0])*expo*vg;g=(C[i,j,1]+G[i,j,1])*expo*vg;b=(C[i,j,2]+G[i,j,2])*expo*vg
            l=.25*r+.6*g+.15*b;r=l+(r-l)*sat;g=l+(g-l)*sat;b=l+(b-l)*sat
            gn=np.random.normal()*.011
            for c in range(3):
                x=max(0.,(r,g,b)[c]);y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);y=min(1.,max(0.,y))**(1/2.2)
                y+=(.008,.015,.030)[c]*(1-y)**5      # negros azul noche
                y+=gn*(1-.55*y);out[i,j,c]=int(min(255.,max(0.,y*255+np.random.random())))
