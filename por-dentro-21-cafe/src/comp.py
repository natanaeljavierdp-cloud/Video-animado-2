"""Composición 2D sobre las capas de Workbench: luz diferida, sombras suaves, AO, niebla, rayos, DoF, bloom, color."""
import numpy as np,cv2,math
from numba import njit,prange
from geo import fbm
cv2.setNumThreads(4)
_n=None
def tile_noise():
    global _n
    if _n is None:
        r=np.random.default_rng(3);o=np.zeros((1024,1024),np.float32);t=0
        for k in range(1,8):
            m=2**k*2;a=r.random((m,m)).astype(np.float32);a=np.pad(a,2,mode='wrap');q=cv2.resize(a,None,fx=1024//m,fy=1024//m,interpolation=cv2.INTER_CUBIC);p=2*(1024//m)
            o+=q[p:p+1024,p:p+1024]*.55**k;t+=.55**k
        o/=t;_n=np.clip((o-o.mean())/o.std()*.19+.5,0,1).astype(np.float32)
    return _n
@njit(fastmath=True,cache=True)
def smp(T,x,y):
    h,w=T.shape;x=x-math.floor(x);y=y-math.floor(y);fx=x*w;fy=y*h;i=int(fx)%w;j=int(fy)%h;u=fx-int(fx);v=fy-int(fy);i1=(i+1)%w;j1=(j+1)%h
    return (T[j,i]*(1-u)+T[j,i1]*u)*(1-v)+(T[j1,i]*(1-u)+T[j1,i1]*u)*v
@njit(fastmath=True,cache=True)
def sky(dx,dy,dz,s,T,L,t):
    """L: [horizonte3, cenit3, sol3, nubes, exp, brillo]"""
    c=dx*s[0]+dy*s[1]+dz*s[2];c=max(c,0.);e=max(dz,0.);k=min(1.,e*L[10])**.55
    g1=c**6*.30;g2=c**40*.55;g3=c**420*3.2
    cl=0.
    if L[9]>0 and dz>.015:
        q=.11/(dz+.12);n=smp(T,dx*q+t*.0012,dy*q)*.65+smp(T,dx*q*3.1-t*.002,dy*q*3.1)*.35
        cl=min(1.,max(0.,(n-.47)*4.2))*L[9]*min(1.,dz*7)
    o0=L[0]*(1-k)+L[3]*k+L[6]*(g1+g2+g3);o1=L[1]*(1-k)+L[4]*k+L[7]*(g1+g2+g3);o2=L[2]*(1-k)+L[5]*k+L[8]*(g1+g2+g3)
    lit=.35+.65*c**3+.2*(1-k)
    return o0*(1-cl)+cl*(L[6]*lit*.80+.10),o1*(1-cl)+cl*(L[7]*lit*.80+.10),o2*(1-cl)+cl*(L[8]*lit*.80+.13)
@njit(parallel=True,fastmath=True,cache=True)
def fixz(Z,al):
    """rellena la profundidad en bordes suavizados"""
    h,w=Z.shape;o=Z.copy()
    for y in prange(h):
        for x in range(w):
            if al[y,x]>.004 and Z[y,x]>=9e5:
                m=1e6
                for j in range(max(0,y-2),min(h,y+3)):
                    for i in range(max(0,x-2),min(w,x+3)):
                        if Z[j,i]<m:m=Z[j,i]
                o[y,x]=m
    return o
@njit(parallel=True,fastmath=True,cache=True)
def decode(NR,Z,f,cx,cy,A,bump):
    """normales matcap (relativas al rayo) -> vista; g material; relieve a partir del color"""
    h,w=Z.shape;N=np.zeros((h,w,3),np.float32);G=np.zeros((h,w),np.float32)
    def_=0.
    for y in prange(h):
        for x in range(w):
            if A[y,x,3]<.004:continue
            a=max(NR[y,x,0],0.);b=max(NR[y,x,1],0.)
            a=a*2-1;b=b*2-1;r=a*a+b*b
            if r>.998:
                q=math.sqrt(.998/r);a*=q;b*=q;r=.998
            c=math.sqrt(1-r)
            e=c*.5+.5;G[y,x]=min(1.,max(0.,NR[y,x,2]/e))
            ix=-(x+.5-cx)/f;iy=(y+.5-cy)/f;iz=1/math.sqrt(1+ix*ix+iy*iy);ix*=iz;iy*=iz
            k=1/(1+iz);m=-ix*iy*k
            nx=a*(1-ix*ix*k)+b*m+c*ix;ny=a*m+b*(1-iy*iy*k)+c*iy;nz=-a*ix-b*iy+c*iz
            if bump>0 and 0<x<w-1 and 0<y<h-1 and A[y,x-1,3]>.99 and A[y,x+1,3]>.99 and A[y-1,x,3]>.99 and A[y+1,x,3]>.99:
                l=A[y,x,0]+A[y,x,1]+A[y,x,2]+.05
                gx=(A[y,x+1,0]+A[y,x+1,1]+A[y,x+1,2]-A[y,x-1,0]-A[y,x-1,1]-A[y,x-1,2])/l;gy=(A[y+1,x,0]+A[y+1,x,1]+A[y+1,x,2]-A[y-1,x,0]-A[y-1,x,1]-A[y-1,x,2])/l
                dz=abs(Z[y,x+1]-Z[y,x-1])+abs(Z[y+1,x]-Z[y-1,x])
                if dz<Z[y,x]*.02:
                    gx=max(-.8,min(.8,gx));gy=max(-.8,min(.8,gy));nx-=gx*bump;ny+=gy*bump
            q=1/math.sqrt(nx*nx+ny*ny+nz*nz);N[y,x,0]=nx*q;N[y,x,1]=ny*q;N[y,x,2]=nz*q
    o=G.copy()
    for y in prange(1,h-1):
        for x in range(1,w-1):
            if .45<G[y,x]<.965 and max(G[y,x-1],G[y,x+1],G[y-1,x],G[y+1,x])>=.965:o[y,x]=.99
    return N,o
@njit(parallel=True,fastmath=True,cache=True)
def ssao(Z,N,f,rad,ns):
    h,w=Z.shape;o=np.ones((h,w),np.float32);cx=w/2;cy=h/2
    for y in prange(h):
        for x in range(w):
            z=Z[y,x]
            if z>9e5:continue
            pr=min(rad*f/z,70.)
            if pr<1.2:continue
            nx,ny,nz=N[y,x,0],N[y,x,1],N[y,x,2];ph=(((x&3)*4+(y&3))*7%16)/16*6.2832;s=0.;R2=(pr*z/f)**2
            px=(x+.5-cx)*z/f;py=-(y+.5-cy)*z/f
            for i in range(ns):
                r=pr*math.sqrt((i+.6)/ns);a=ph+i*2.39996;X=int(x+r*math.cos(a));Y=int(y+r*math.sin(a))
                if X<0 or Y<0 or X>=w or Y>=h:continue
                q=Z[Y,X]
                if q>9e5:continue
                vx=(X+.5-cx)*q/f-px;vy=-(Y+.5-cy)*q/f-py;vz=z-q;d=vx*vx+vy*vy+vz*vz+1e-9
                s+=max(0.,(vx*nx+vy*ny+vz*nz)/math.sqrt(d)-.10)/(1+d/R2*1.5)
            o[y,x]=max(0.,1-2.1*s/ns)
    return o
@njit(parallel=True,fastmath=True,cache=True)
def shade(A,N,G,Z,AO,R,e,f,s,sc,amb,ground,L,T,t,SM,SR,se,sr,soft,fog,flagk,wet):
    """fog: [dens, h0, H, r,g,b(sombra), r,g,b(sol), ruido, escala, z0]"""
    h,w=Z.shape;o=np.zeros((h,w,4),np.float32);cx=w/2;cy=h/2;sh,sw=SM.shape;SV=np.ones((h,w),np.float32)
    for y in prange(h):
        for x in range(w):
            vx=(x+.5-cx)/f;vy=-(y+.5-cy)/f;il=1/math.sqrt(vx*vx+vy*vy+1)
            dx=(R[0,0]*vx+R[0,1]*vy-R[0,2])*il;dy=(R[1,0]*vx+R[1,1]*vy-R[1,2])*il;dz=(R[2,0]*vx+R[2,1]*vy-R[2,2])*il
            al=A[y,x,3]
            s0,s1,s2=0.,0.,0.
            if al<.997:s0,s1,s2=sky(dx,dy,dz,s,T,L,t)
            if al<.004:
                o[y,x,0]=s0;o[y,x,1]=s1;o[y,x,2]=s2;continue
            z=Z[y,x];D=z/il;px=e[0]+dx*D;py=e[1]+dy*D;pz=e[2]+dz*D
            a,b,c=N[y,x,0],N[y,x,1],N[y,x,2]
            nx=R[0,0]*a+R[0,1]*b+R[0,2]*c;ny=R[1,0]*a+R[1,1]*b+R[1,2]*c;nz=R[2,0]*a+R[2,1]*b+R[2,2]*c
            sv=1.
            if sh>1:
                qx=px+nx*sr*.0022-se[0];qy=py+ny*sr*.0022-se[1];qz=pz+nz*sr*.0022-se[2]
                u=SR[0,0]*qx+SR[1,0]*qy+SR[2,0]*qz;v=SR[0,1]*qx+SR[1,1]*qy+SR[2,1]*qz;d=-(SR[0,2]*qx+SR[1,2]*qy+SR[2,2]*qz)
                U=(u/sr*.5+.5)*sw;V=(.5-v/sr*.5)*sh
                if 4<U<sw-5 and 4<V<sh-5:
                    k=0.;ph=(((x&3)*4+(y&3))*7%16)/16*6.2832;bi=sr*.0016
                    for i in range(12):
                        r=soft*math.sqrt((i+.5)/12);an=ph+i*2.39996;I=int(U+r*math.cos(an));J=int(V+r*math.sin(an))
                        I=min(max(I,0),sw-1);J=min(max(J,0),sh-1)
                        if SM[J,I]>d-bi:k+=1
                    sv=k/12
            SV[y,x]=sv
            ar,ag,ab=A[y,x,0],A[y,x,1],A[y,x,2];g=G[y,x];nl=nx*s[0]+ny*s[1]+nz*s[2];nv=max(1e-3,-(nx*dx+ny*dy+nz*dz));ao=AO[y,x]
            fl=1. if g>=.965 else 0.
            metal=1. if .565<=g<.765 else 0.;honey=1. if g>=.765 and fl==0 else 0.
            gl=min(1.,g*2.35) if g<.565 else (.72 if metal>0 else .95)
            S0,S1,S2=sc[0],sc[1],sc[2];M0,M1,M2=amb[0],amb[1],amb[2]
            if fl>0:   # tela de bandera: luz casi neutra para conservar sus colores reales
                gl=.12;q=(S0+S1+S2)/3;S0=S0*.22+q*.78;S1=S1*.22+q*.78;S2=S2*.22+q*.78;q=(M0+M1+M2)/3;M0=M0*.3+q*.7;M1=M1*.3+q*.7;M2=M2*.3+q*.7
            gl=min(1.,gl+wet*(1-gl))
            mx=max(ar,ag,ab);mn=min(ar,ag,ab);sat=(mx-mn)/(mx+1e-4)
            red=1. if(ar>ag*2.2 and ar>ab*2.2 and gl>.5 and fl==0) else 0.
            green=min(1.,max(0.,(ag-max(ar,ab))/(ag+1e-4)*2.2)) if fl==0 else 0.
            wr=.32*red+.45*honey+.12;df=max(0.,(nl+wr)/(1+wr));df=df*(sv*(1-.35*honey)+.35*honey)
            tr=max(0.,-nl)*(.75*green+fl*.55+honey*.6)*(.35+.65*sv)+green*.10*sv+fl*.12
            up=nz*.5+.5;a0=(M0*up+ground[0]*(1-up))*ao;a1=(M1*up+ground[1]*(1-up))*ao;a2=(M2*up+ground[2]*(1-up))*ao
            if fl>0:
                kk=.62+.62*max(-.3,-.62*a+.35*b+.30*c)-.10;df*=kk;tr*=kk;ao=.6+.4*ao
                q=(M0+M1+M2)/3*.9*kk;a0=q;a1=q;a2=q
            dk=1-metal*.72
            c0=ar*(S0*(df+tr)+a0)*dk;c1=ag*(S1*(df+tr*1.05)+a1)*dk;c2=ab*(S2*(df+tr*(.8+.2*fl))+a2)*dk
            if red>0:
                q=(1-nv)**2*.10*sv;c0+=q*sc[0]*ar;  # sangrado de luz
            # especular
            hx=s[0]-dx;hy=s[1]-dy;hz=s[2]-dz;ih=1/math.sqrt(hx*hx+hy*hy+hz*hz+1e-9);nh=max(0.,(nx*hx+ny*hy+nz*hz)*ih)
            ro=1-.80*gl;a4=ro**4+1e-5;q=nh*nh*(a4-1)+1;Dg=a4/(3.1416*q*q);fr=.04+.96*(1-nv)**5;F=metal*.75+(1-metal)*(.035+.25*(1-nv)**4)
            sp=min(Dg*F*.25/max(.25,max(nl,.0)+.15),9.)*max(0.,min(1.,nl*4+.15))*sv*(.12+gl)
            rx=dx+2*nv*nx;ry=dy+2*nv*ny;rz=dz+2*nv*nz
            q0,q1,q2=sky(rx,ry,max(rz,.02),s,T,L,t);gk=min(1.,max(0.,.5+rz*2.2));q0=q0*gk+ground[0]*.5*(1-gk);q1=q1*gk+ground[1]*.5*(1-gk);q2=q2*gk+ground[2]*.5*(1-gk)
            q=min(1.,2.2/(max(q0,q1,q2)+1e-4));q0*=q;q1*=q;q2*=q
            ev=(fr*(1-metal)*.85+metal*.62)*gl*gl*(.35+.65*ao)
            m0=ar*metal*1.3+(1-metal);m1=ag*metal*1.3+(1-metal);m2=ab*metal*1.3+(1-metal)
            c0+=(sp*sc[0]+ev*q0)*m0;c1+=(sp*sc[1]+ev*q1)*m1;c2+=(sp*sc[2]+ev*q2)*m2
            # contraluz de borde
            ri=(1-nv)**3*math.exp(-D/60.)*max(0.,.35+.65*(dx*s[0]+dy*s[1]+dz*s[2]))*(.25+.75*sv)*.55*(.3+gl)*(1-fl*.8);c0+=ri*sc[0]*(ar*.6+.10);c1+=ri*sc[1]*(ag*.6+.10);c2+=ri*sc[2]*(ab*.6+.10)
            # niebla con altura
            if fog[0]>0:
                D2=max(0.,D-fog[11]);H=fog[2];h0=(e[2]-fog[1])/H;kz=dz*D2/H
                it=D2 if abs(kz)<1e-3 else D2*(1-math.exp(-max(-40.,min(40.,kz))))/kz
                n=1.
                if fog[9]>0:n=1+fog[9]*(smp(T,px*fog[10]+t*.004,(py+pz*1.7)*fog[10])*.6+smp(T,px*fog[10]*2.7-t*.006,(py-pz*2.)*fog[10]*2.7)*.4-.5)*2.6
                k=1-math.exp(-fog[0]*it*math.exp(-max(-6.,min(30.,h0)))*max(n,.05));k=min(k,.985)*(1-.55*fl)
                q=max(0.,dx*s[0]+dy*s[1]+dz*s[2]);q=.05*q+.75*q**9
                c0=c0*(1-k)+k*(fog[3]*(1-q)+fog[6]*q);c1=c1*(1-k)+k*(fog[4]*(1-q)+fog[7]*q);c2=c2*(1-k)+k*(fog[5]*(1-q)+fog[8]*q)
            o[y,x,0]=c0*al+s0*(1-al);o[y,x,1]=c1*al+s1*(1-al);o[y,x,2]=c2*al+s2*(1-al);o[y,x,3]=al
    return o,SV
def ground_shadow(*a):pass
@njit(parallel=True,fastmath=True,cache=True)
def bokeh(I,C,Z,mr,ns):
    """desenfoque de lente por recolección en disco; C=radio en px"""
    h,w=C.shape;o=np.zeros((h,w,3),np.float32)
    for y in prange(h):
        for x in range(w):
            c=C[y,x];zz=Z[y,x];s0,s1,s2=I[y,x,0],I[y,x,1],I[y,x,2];W=1.;ph=(((x&3)*4+(y&3))*7%16)/16*.39*2
            s0*=W;s1*=W;s2*=W
            for i in range(1,ns):
                r=mr*math.sqrt(i/ns);a=ph+i*2.39996;X=int(x+r*math.cos(a)+.5);Y=int(y+r*math.sin(a)+.5)
                X=min(max(X,0),w-1);Y=min(max(Y,0),h-1);q=C[Y,X]
                if Z[Y,X]>zz*1.01:q=min(q,c*1.6)
                k=min(1.,max(0.,q-r+1.))
                if k>0:
                    k*=1/(q*q*.03+1) if False else 1.
                    s0+=I[Y,X,0]*k;s1+=I[Y,X,1]*k;s2+=I[Y,X,2]*k;W+=k
            o[y,x,0]=s0/W;o[y,x,1]=s1/W;o[y,x,2]=s2/W
    return o
@njit(parallel=True,fastmath=True,cache=True)
def radial(I,sx,sy,ln,ns):
    h,w=I.shape;o=np.zeros((h,w),np.float32)
    for y in prange(h):
        for x in range(w):
            s=0.;k=1.;W=0.
            for i in range(ns):
                q=ln*i/ns;X=int(x+(sx-x)*q);Y=int(y+(sy-y)*q);X=min(max(X,0),w-1);Y=min(max(Y,0),h-1);s+=I[Y,X]*k;W+=k;k*=.965
            o[y,x]=s/W
    return o
def disc(r):
    r=max(1,int(r));y,x=np.mgrid[-r:r+1,-r:r+1];k=np.clip(r+.5-np.hypot(x,y),0,1).astype(np.float32);return k/k.sum()
def lens_blur(img,r):
    """desenfoque uniforme de disco para láminas (r en px a resolución completa)"""
    if r<1.5:return img
    s=1 if r<7 else 2 if r<16 else 4;h,w=img.shape[:2]
    a=cv2.resize(img,(w//s,h//s),interpolation=cv2.INTER_AREA) if s>1 else img
    a=cv2.filter2D(a,-1,disc(r/s),borderType=cv2.BORDER_REPLICATE)
    return cv2.resize(a,(w,h),interpolation=cv2.INTER_CUBIC) if s>1 else a
SKY_DAWN=np.array([.98,.60,.32, .20,.36,.62, 1.25,.72,.32, .75,1.9,1],np.float32)
def default_look(**k):
    d=dict(sun=(.5,.6,.35),sunc=(2.5,1.75,1.0),amb=(.34,.42,.60),ground=(.16,.12,.08),sky=SKY_DAWN,fog=[0,0,1,.40,.46,.58,1.25,.80,.45,.8,.004,0],ao=.5,soft=3.,bump=.35,flag=0.,wet=0.,
           focus=5.,apert=0.,maxc=26.,rays=.5,expo=1.,bloom=.12,vig=.38,sat=1.08,back=None)
    d.update(k);return d
def render(g,L,t=0.):
    """devuelve HDR lineal HxWx3, info"""
    A=g['A'];h,w=A.shape[:2];f=h/2/math.tan(math.radians(g['fov'])/2);Z=fixz(np.minimum(g['Z'],1e6),A[...,3]);T=tile_noise()
    N,G=decode(g['N'],Z,f,w/2,h/2,A,L['bump'])
    Zh=Z[::2,::2];ao=np.ones_like(Z)
    if L['ao']>0:
        ao=ssao(Zh,N[::2,::2],f/2,L['ao'],14);ao=cv2.resize(cv2.GaussianBlur(cv2.blur(ao,(4,4)),(0,0),1.2),(w,h))
    s=np.array(L['sun'],np.float32);s/=np.linalg.norm(s);sm=g.get('sm');F=lambda a:np.asarray(a,np.float32)
    if sm is None:SM=np.zeros((1,1),np.float32);SR=np.eye(3,dtype=np.float32);se=np.zeros(3,np.float32);sr=1.
    else:SM,SR,se,sr=sm['Z'],F(sm['R']),F(sm['e']),float(sm['r'])
    o,SV=shade(A,N,G,Z,ao,F(g['R']),F(g['e']),f,s,F(L['sunc']),F(L['amb']),F(L['ground']),F(L['sky']),T,float(t),SM,SR,se,sr,L['soft'],F(L['fog']),float(L['flag']),float(L['wet']))
    al=o[...,3];I=o[...,:3]
    # posición del sol en pantalla
    v=np.asarray(g['R']).T@s;info=dict(f=f,Z=Z,al=al,sun=None,SV=SV,N=N,G=G)
    zz=min(v[2],-.12);info['sun']=(w/2+f*v[0]/-zz,h/2-f*v[1]/-zz,max(0,-v[2]))
    if L['back'] is not None:
        sk=(1-al)[...,None];I=I-sk*info_sky(g,L,t,f)+sk*L['back']
    for (g2,ov) in g.get('over',[]):
        L2=dict(L,back=None,ao=0,**ov.get('look',{}));g2=dict(g2,sm=g.get('sm') if ov.get('sh',1) else None);g2.pop('over',None)
        C2,i2=render(g2,L2,t);a2=i2['al']*(i2['Z']<np.where(al>.5,Z,1e9)+ov.get('bias',0));N2=i2['N'];k=ov.get('refr',18.)
        yy,xx=np.mgrid[0:h,0:w].astype(np.float32);B=cv2.remap(I.astype(np.float32),xx+N2[...,0]*k*a2,yy-N2[...,1]*k*a2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        fr=(1-np.clip(N2[...,2],0,1))**3;e=np.clip(ov.get('a',.35)+fr*ov.get('fr',.6),0,1)[...,None];tn=np.array(ov.get('tint',(1,1,1)),np.float32)
        out=B*tn*(1-e)+C2*e+np.maximum(C2-ov.get('hl',.9),0)*.8;m=a2[...,None];I=I*(1-m)+out*m
        Z=np.where((a2>.5)&(ov.get('z',1)>0),np.minimum(Z,i2['Z']),Z);al=np.maximum(al,a2);info['Z']=Z;info['al']=al
    return I,info
@njit(parallel=True,fastmath=True,cache=True)
def _skyimg(h,w,f,R,s,T,L,t):
    o=np.zeros((h,w,3),np.float32)
    for y in prange(h):
        for x in range(w):
            vx=(x+.5-w/2)/f;vy=-(y+.5-h/2)/f;il=1/math.sqrt(vx*vx+vy*vy+1)
            a,b,c=sky((R[0,0]*vx+R[0,1]*vy-R[0,2])*il,(R[1,0]*vx+R[1,1]*vy-R[1,2])*il,(R[2,0]*vx+R[2,1]*vy-R[2,2])*il,s,T,L,t);o[y,x,0]=a;o[y,x,1]=b;o[y,x,2]=c
    return o
def info_sky(g,L,t,f):
    h,w=g['A'].shape[:2];s=np.array(L['sun'],np.float32);s/=np.linalg.norm(s)
    return _skyimg(h,w,f,np.asarray(g['R'],np.float32),s,tile_noise(),np.asarray(L['sky'],np.float32),float(t))
def dof(I,info,L):
    if L['apert']<=0:return I
    Z=np.minimum(info['Z'],L.get('zmax',1e5));c=np.abs(1/L['focus']-1/Z)*L['focus']*L['apert'];c=np.clip(c-.35,0,L['maxc']).astype(np.float32);h,w=c.shape
    if L.get('mainsharp'):pass
    Is=cv2.resize(I,(w//2,h//2),interpolation=cv2.INTER_AREA);Zs=Z[::2,::2].astype(np.float32);cs=c[::2,::2]*.5;mr=float(min(L['maxc']*.5,cs.max()+.5))
    if mr<1:return I
    cs=np.maximum(cs,0);B=bokeh(Is,cs,Zs,mr,int(min(90,16+mr*mr*.45)))
    B=cv2.GaussianBlur(B,(0,0),.9)
    # el desenfoque cercano se derrama sobre lo enfocado
    near=np.where(Zs<L['focus'],cs,0);near=cv2.GaussianBlur(cv2.dilate(near,disc_u(mr*.5)),(0,0),max(1.,mr*.35));k=cv2.resize(near,(w,h))*2
    k=np.clip((np.maximum(c,k)-1.)/2.2,0,1)[...,None]
    return I*(1-k)+cv2.resize(B,(w,h),interpolation=cv2.INTER_LINEAR)*k
def disc_u(r):
    r=max(1,int(r));y,x=np.mgrid[-r:r+1,-r:r+1];return (np.hypot(x,y)<=r+.3).astype(np.uint8)
def rays(I,info,L,t):
    if L['rays']<=0:return I
    h,w=I.shape[:2];sx,sy,fr=info['sun'];q=8;lum=np.clip(I.max(-1),0,3)*(1-info['al']*.92);s=cv2.resize(lum,(w//q,h//q),interpolation=cv2.INTER_AREA)
    sx=np.clip(sx,-1.5*w,2.5*w);sy=np.clip(sy,-1.2*h,1.6*h)
    r=radial(np.ascontiguousarray(s.astype(np.float32)),sx/q,sy/q,.85,48)
    y,x=np.mgrid[0:h//q,0:w//q].astype(np.float32);an=np.arctan2(y-sy/q,x-sx/q);T=tile_noise();ds=np.hypot(y-sy/q,x-sx/q)/(h/q)
    m=lambda a,b:cv2.remap(T,((a%1)*1024).astype(np.float32),((b%1)*1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    sh=np.clip((m(an*.55,np.full_like(an,t*.010))-.42)*3.2,0,1)*.6+np.clip((m(an*1.7+.3,np.full_like(an,.4+t*.014))-.45)*3,0,1)*.4
    r=(np.maximum(r-.45,0)*(.12+.95*sh)*np.exp(-ds*.9)+sh*.11*np.exp(-ds*1.6))*fr**.5;r=cv2.GaussianBlur(r,(0,0),1.5);r=cv2.resize(r,(w,h),interpolation=cv2.INTER_CUBIC)[...,None]
    c=np.array(L.get('rayc',(1.,.70,.38)),np.float32);return I+np.maximum(r,0)*c*L['rays']*.55
_g=None
def finish(I,L,fr=0,fade=1.):
    """bloom, viñeta, curva, etalonaje, grano -> uint8 RGB"""
    global _g
    h,w=I.shape[:2];b=np.clip(I-.92,0,5)
    if L['bloom']>0:
        s=cv2.resize(b,(w//4,h//4),interpolation=cv2.INTER_AREA);s=cv2.GaussianBlur(s,(0,0),4)*.6+cv2.resize(cv2.GaussianBlur(cv2.resize(s,(w//16,h//16),interpolation=cv2.INTER_AREA),(0,0),6),(w//4,h//4))*.9
        I=I+cv2.resize(s,(w,h),interpolation=cv2.INTER_LINEAR)*L['bloom']*3
    I=I*L['expo']*_vig(h,w,L['vig'])
    return _grade(I.astype(np.float32),float(L['sat']),float(fade),_grain(h,w),int(fr))
_vc={}
def _vig(h,w,k):
    if (h,w,k) not in _vc:
        y,x=np.mgrid[0:h,0:w].astype(np.float32);r=np.hypot((x/w-.5)*1.15,(y/h-.5)*1.25);_vc[h,w,k]=(1-k*np.clip((r-.28)/.55,0,1)**1.7)[...,None].astype(np.float32)
    return _vc[h,w,k]
def _grain(h,w):
    global _g
    if _g is None:
        r=np.random.default_rng(1);n=r.normal(size=(h+256,w+256)).astype(np.float32);_g=(cv2.GaussianBlur(n,(0,0),.75));_g/=_g.std()
    return _g
@njit(parallel=True,fastmath=True,cache=True)
def _grade(I,sat,fade,gr,fr):
    h,w=I.shape[:2];o=np.zeros((h,w,3),np.uint8);ox=(fr*97)%256;oy=(fr*61)%256
    for y in prange(h):
        for x in range(w):
            c=[0.,0.,0.]
            for k in range(3):
                v=max(I[y,x,k],0.);v=v if v<.60 else .60+.40*(1-math.exp(-(v-.60)/.40));c[k]=v**(1/2.2)
            l=.3*c[0]+.59*c[1]+.11*c[2]
            for k in range(3):c[k]=l+(c[k]-l)*sat
            s=(1-l)**3;hi=l*l
            c[0]+=-.010*s+.012*hi;c[1]+=.002*s+.004*hi;c[2]+=.026*s-.016*hi
            g=gr[y+oy,x+ox]*(.0070-.003*l)
            for k in range(3):
                v=c[k];q=min(1.,max(0.,v));v=v+.30*(q*q*(3-2*q)-q);v=(v*fade+g*fade);o[y,x,k]=int(min(255.,max(0.,v*255+.5)))
    return o
