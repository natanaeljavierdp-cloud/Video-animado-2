import bpy,os,math,time,numpy as np,cv2,OpenEXR,numba as nb
from mathutils import Vector,Matrix
cv2.setNumThreads(4)
W,H=1080,1920
f32=np.float32
ROOT='/home/user/w/'
# ---------- numba kernels ----------
@nb.njit(fastmath=True,parallel=True,cache=True)
def shade(alb,mc,z,R,O,tx,ty,L,SM,SP,M,amb_up,amb_dn,ao,aura,seed,out,mask):
    h,w=z.shape;nl=L.shape[0];S=SM.shape[1] if SM.shape[0]>0 else 1
    for j in nb.prange(h):
        for i in range(w):
            zz=z[j,i]
            if zz>1e5 or zz<=0:
                out[j,i,0]=0;out[j,i,1]=0;out[j,i,2]=0;mask[j,i]=0;continue
            rx=((i+.5)/w*2-1)*tx;ry=(1-(j+.5)/h*2)*ty
            ln=1/math.sqrt(rx*rx+ry*ry+1);Ix=-rx*ln;Iy=-ry*ln;Iz=ln
            u=(mc[j,i,0]-.5)/.496;v=(mc[j,i,1]-.5)/.496
            k=u*u+v*v
            if k>.998: k2=math.sqrt(.998/k);u*=k2;v*=k2;k=.998
            nn=math.sqrt(1-k)
            a=1/(1+Iz);b=-Ix*Iy*a
            if i>0 and j>0 and i<w-1 and j<h-1 and k>.01:
                zl=z[j,i-1];zr=z[j,i+1];zu=z[j-1,i];zd=z[j+1,i]
                if abs(zr-zz)<zz*.03 and abs(zu-zz)<zz*.03 and abs(zl-zz)<zz*.03 and abs(zd-zz)<zz*.03:
                    dx_=2*tx/w;dy_=2*ty/h
                    ax=(rx+dx_)*zr-(rx-dx_)*zl;ay=ry*(zr-zl);az=-(zr-zl)
                    bx=rx*(zu-zd);by=(ry+dy_)*zu-(ry-dy_)*zd;bz=-(zu-zd)
                    gx_=ay*bz-az*by;gy_=az*bx-ax*bz;gz_=ax*by-ay*bx
                    tu=gx_*(1-Ix*Ix*a)+gy_*b-gz_*Ix;tv=gx_*b+gy_*(1-Iy*Iy*a)-gz_*Iy
                    if u*tu+v*tv<0: u=-u;v=-v
            nx=u*(1-Ix*Ix*a)+v*b+nn*Ix;ny=u*b+v*(1-Iy*Iy*a)+nn*Iy;nz=-u*Ix-v*Iy+nn*Iz
            mid=int(mc[j,i,2]*255+.5)
            if mid>255:mid=255
            m=M[mid];spec=m[0];gl=m[1];bump=m[2];wr=m[3];rim=m[4];emi=m[5]
            Px=rx*zz;Py=ry*zz;Pz=-zz
            ar=alb[j,i,0];ag=alb[j,i,1];ab=alb[j,i,2]
            if bump>0 and i<w-1 and j<h-1 and abs(z[j,i+1]-zz)<zz*.02 and abs(z[j+1,i]-zz)<zz*.02:
                l0=math.sqrt(max(ar*.3+ag*.6+ab*.1,0.));hx=math.sqrt(max(alb[j,i+1,0]*.3+alb[j,i+1,1]*.6+alb[j,i+1,2]*.1,0.))-l0;hy=l0-math.sqrt(max(alb[j+1,i,0]*.3+alb[j+1,i,1]*.6+alb[j+1,i,2]*.1,0.))
                hx*=bump;hy*=bump
                px=2*tx/w*zz
                # gradient in screen plane, facing-corrected
                f=max(nz,.35);gx=hx/px;gy=hy/px
                g=math.sqrt(gx*gx+gy*gy)
                if g>1.2: gx*=1.2/g;gy*=1.2/g
                nx-=gx*f;ny-=gy*f
                q=1/math.sqrt(nx*nx+ny*ny+nz*nz);nx*=q;ny*=q;nz*=q
            # to world
            Nx=R[0,0]*nx+R[0,1]*ny+R[0,2]*nz;Ny=R[1,0]*nx+R[1,1]*ny+R[1,2]*nz;Nz=R[2,0]*nx+R[2,1]*ny+R[2,2]*nz
            X=O[0]+R[0,0]*Px+R[0,1]*Py+R[0,2]*Pz;Y=O[1]+R[1,0]*Px+R[1,1]*Py+R[1,2]*Pz;Z=O[2]+R[2,0]*Px+R[2,1]*Py+R[2,2]*Pz
            Vx=R[0,0]*Ix+R[0,1]*Iy+R[0,2]*Iz;Vy=R[1,0]*Ix+R[1,1]*Iy+R[1,2]*Iz;Vz=R[2,0]*Ix+R[2,1]*Iy+R[2,2]*Iz
            t=Nz*.5+.5;o=ao[j,i]
            cr=(amb_dn[0]+(amb_up[0]-amb_dn[0])*t)*o;cg=(amb_dn[1]+(amb_up[1]-amb_dn[1])*t)*o;cb=(amb_dn[2]+(amb_up[2]-amb_dn[2])*t)*o
            sr=0.;sg=0.;sb=0.
            rnd=(math.sin((i*12.9898+j*78.233+seed))*43758.5453)%1.0
            for q in range(nl):
                l=L[q]
                if l[0]<.5:
                    dx=l[1]-X;dy=l[2]-Y;dz=l[3]-Z;d2=dx*dx+dy*dy+dz*dz;d=1/math.sqrt(d2+1e-9);dx*=d;dy*=d;dz*=d;att=1/(d2+l[7])
                else:
                    dx=l[1];dy=l[2];dz=l[3];att=1.
                nd=Nx*dx+Ny*dy+Nz*dz
                df=(nd+wr)/(1+wr)
                if df<=0: continue
                s=1.
                si=int(l[8])
                if si>=0:
                    sp=SP[si]
                    ex=X+Nx*sp[16]-sp[0];ey=Y+Ny*sp[16]-sp[1];ez=Z+Nz*sp[16]-sp[2]
                    lx=sp[3]*ex+sp[4]*ey+sp[5]*ez;ly=sp[6]*ex+sp[7]*ey+sp[8]*ez;lz=-(sp[9]*ex+sp[10]*ey+sp[11]*ez)
                    if lz>0:
                        if sp[12]>.5: uu=lx/sp[13];vv=ly/sp[13]
                        else: uu=lx/(lz*sp[13]);vv=ly/(lz*sp[13])
                        if abs(uu)<.98 and abs(vv)<.98:
                            s=0.;an=rnd*6.2832
                            for e in range(8):
                                rr=math.sqrt((e+.5)/8)*sp[15];aa=an+e*2.39996
                                su=int((uu*.5+.5)*S+math.cos(aa)*rr);sv=int((.5-vv*.5)*S+math.sin(aa)*rr)
                                su=min(max(su,0),S-1);sv=min(max(sv,0),S-1)
                                if SM[si,sv,su]>lz-sp[14]: s+=.125
                            s=1-(1-s)*min(1.,(1-max(abs(uu),abs(vv)))*5)
                if s<=0: continue
                att*=s
                cr+=l[4]*att*df;cg+=l[5]*att*df;cb+=l[6]*att*df
                if spec>0 and nd>0:
                    hx=dx+Vx;hy=dy+Vy;hz=dz+Vz;q2=1/math.sqrt(hx*hx+hy*hy+hz*hz+1e-9)
                    sp_=max(0.,(Nx*hx+Ny*hy+Nz*hz)*q2)**gl*spec*(gl+8)*.04
                    sr+=l[4]*att*sp_;sg+=l[5]*att*sp_;sb+=l[6]*att*sp_
            fr=(1-max(0.,nx*Ix+ny*Iy+nz*Iz))
            r_=rim*aura[3]*.40*fr**3.
            out[j,i,0]=ar*(cr+emi)+sr+r_*aura[0];out[j,i,1]=ag*(cg+emi)+sg+r_*aura[1];out[j,i,2]=ab*(cb+emi)+sb+r_*aura[2]
            mask[j,i]=rim
@nb.njit(fastmath=True,parallel=True,cache=True)
def ssao(z,tx,rad,seed):
    h,w=z.shape;o=np.ones((h,w),np.float32)
    for j in nb.prange(h):
        for i in range(w):
            c=z[j,i]
            if c>1e5: continue
            rp=min(rad/(c*2*tx/w),w*.12)
            if rp<1: continue
            an=((math.sin(i*12.9898+j*78.233+seed)*43758.5453)%1.0)*6.2832;s=0.
            for e in range(6):
                rr=rp*((e+.6)/6);aa=an+e*2.39996
                dx=math.cos(aa)*rr;dy=math.sin(aa)*rr
                a1=z[min(max(int(j+dy),0),h-1),min(max(int(i+dx),0),w-1)];a2=z[min(max(int(j-dy),0),h-1),min(max(int(i-dx),0),w-1)]
                d=(c-a1)+(c-a2) # concavity
                d=d/(2*rad)
                if a1<c-rad*2.5 or a2<c-rad*2.5: d=.15
                s+=min(max(d*1.6,0.),1.)
            o[j,i]=max(0.,1-s/6*1.35)
    return o
@nb.njit(fastmath=True,parallel=True,cache=True)
def march(z,R,O,tx,ty,L,SM,SP,dens,zmax,hb,hf,seed,steps):
    h,w=z.shape;out=np.zeros((h,w,3),np.float32);S=SM.shape[1] if SM.shape[0]>0 else 1
    for j in nb.prange(h):
        for i in range(w):
            rx=((i+.5)/w*2-1)*tx;ry=(1-(j+.5)/h*2)*ty
            Dx=R[0,0]*rx+R[0,1]*ry-R[0,2];Dy=R[1,0]*rx+R[1,1]*ry-R[1,2];Dz=R[2,0]*rx+R[2,1]*ry-R[2,2]
            ze=min(z[j,i],zmax);dt=ze/steps;jj=(math.sin(i*12.9898+j*78.233+seed)*43758.5453)%1.0
            a=0.;b=0.;c=0.
            for k in range(steps):
                t=(k+jj)*dt;X=O[0]+Dx*t;Y=O[1]+Dy*t;Z=O[2]+Dz*t
                den=dens*math.exp(-max(0.,Z-hb)*hf)*dt
                for q in range(L.shape[0]):
                    l=L[q]
                    if l[9]<=0: continue
                    if l[0]<.5:
                        dx=l[1]-X;dy=l[2]-Y;dz=l[3]-Z;att=1/(dx*dx+dy*dy+dz*dz+l[7]*3)
                    else: att=1.
                    si=int(l[8])
                    if si>=0:
                        sp=SP[si];ex=X-sp[0];ey=Y-sp[1];ez=Z-sp[2]
                        lx=sp[3]*ex+sp[4]*ey+sp[5]*ez;ly=sp[6]*ex+sp[7]*ey+sp[8]*ez;lz=-(sp[9]*ex+sp[10]*ey+sp[11]*ez)
                        if lz>0:
                            if sp[12]>.5: uu=lx/sp[13];vv=ly/sp[13]
                            else: uu=lx/(lz*sp[13]);vv=ly/(lz*sp[13])
                            if abs(uu)<.99 and abs(vv)<.99:
                                if SM[si,int((.5-vv*.5)*S),int((uu*.5+.5)*S)]<lz-sp[14]:
                                    ew=1-min(1.,(1-max(abs(uu),abs(vv)))*5)
                                    if ew<=0: continue
                                    att*=ew
                            elif l[10]>0: continue
                    g=att*l[9]*den
                    a+=l[4]*g;b+=l[5]*g;c+=l[6]*g
            out[j,i,0]=a;out[j,i,1]=b;out[j,i,2]=c
    return out
@nb.njit(fastmath=True,parallel=True,cache=True)
def grade(im,lift,sat):
    h,w,_=im.shape;f=np.empty((h,w,3),np.float32)
    for j in nb.prange(h):
        for i in range(w):
            c0=0.;c1=0.;c2=0.
            v=max(im[j,i,0],0.)*.9;c0=min(max((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.),1.)
            v=max(im[j,i,1],0.)*.9;c1=min(max((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.),1.)
            v=max(im[j,i,2],0.)*.9;c2=min(max((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.),1.)
            l=.25*c0+.65*c1+.1*c2;k=(1-l)**6*lift;c0+=.0016*k;c1+=.0042*k;c2+=.0125*k
            c0=l+(c0-l)*sat;c1=l+(c1-l)*sat;c2=l+(c2-l)*sat
            for q in range(3):
                v=min(max((c0,c1,c2)[q],0.),1.);v=v*12.92 if v<=.0031308 else 1.055*v**(1/2.4)-.055
                f[j,i,2-q]=v
    return f
@nb.njit(fastmath=True,parallel=True,cache=True)
def _lum(im):
    h,w,_=im.shape;l=np.empty((h,w),np.float32)
    for j in nb.prange(h):
        for i in range(w):
            m=(im[j,i,0]+im[j,i,1]+im[j,i,2])/3;l[j,i]=m/(1+m)+im[j,i,3]*.3
    return l
@nb.njit(fastmath=True,parallel=True,cache=True)
def _fx(im,l):
    h,w,_=im.shape;o=np.empty_like(im)
    for j in nb.prange(h):
        for i in range(w):
            if i==0 or j==0 or i==w-1 or j==h-1:
                for q in range(4):o[j,i,q]=im[j,i,q]
                continue
            gx=(l[j-1,i+1]+2*l[j,i+1]+l[j+1,i+1]-l[j-1,i-1]-2*l[j,i-1]-l[j+1,i-1]);gy=(l[j+1,i-1]+2*l[j+1,i]+l[j+1,i+1]-l[j-1,i-1]-2*l[j-1,i]-l[j-1,i+1])
            e=min(max((math.sqrt(gx*gx+gy*gy)-.10)*3,0.),1.)*.78
            for q in range(4):
                v=im[j,i,q]
                if e>0:
                    b=.24*v+.12*(im[j-1,i,q]+im[j+1,i,q]+im[j,i-1,q]+im[j,i+1,q])+.07*(im[j-1,i-1,q]+im[j-1,i+1,q]+im[j+1,i-1,q]+im[j+1,i+1,q])
                    v=v*(1-e)+b*e
                o[j,i,q]=v
    return o
@nb.njit(fastmath=True,parallel=True,cache=True)
def _fin(out,z,fd,fs,fc,mask):
    h,w=z.shape;o=np.empty((h,w,4),np.float32)
    for j in nb.prange(h):
        for i in range(w):
            zz=z[j,i]
            if zz>1e5:
                o[j,i,0]=0;o[j,i,1]=0;o[j,i,2]=0;o[j,i,3]=0;mask[j,i]=0;continue
            k=1-math.exp(-max(zz-fs,0.)*fd) if fd>0 else 0.
            for q in range(3):
                v=out[j,i,q]
                if not (v>=0 and v<60): v=60. if v>=60 else 0.
                o[j,i,q]=v*(1-k)+fc[q]*k
            o[j,i,3]=1
    return o
@nb.njit(fastmath=True,parallel=True,cache=True)
def _comp(im,g,char,mk,zc,z):
    h,w=z.shape
    for j in nb.prange(h):
        for i in range(w):
            k=1-g[j,i,3]
            for q in range(3):im[j,i,q]=im[j,i,q]*k+g[j,i,q]
            char[j,i]=char[j,i]*k+mk[j,i]
            if z[j,i]<zc[j,i]:zc[j,i]=z[j,i]
@nb.njit(fastmath=True,parallel=True,cache=True)
def _mix(o,b,c,l0,l1):
    h,w=c.shape
    for j in nb.prange(h):
        for i in range(w):
            k=min(max((c[j,i]-l0)/(l1-l0),0.),1.)
            if k>0:
                for q in range(4):o[j,i,q]+=(b[j,i,q]-o[j,i,q])*k
@nb.njit(fastmath=True,parallel=True,cache=True)
def _unz(c,z):
    h,w=z.shape;o=np.empty((h,w,3),np.float32);d=np.empty((h,w),np.float32)
    for j in nb.prange(h):
        for i in range(w):
            for q in range(3):o[j,i,q]=c[j,i,q]
            d[j,i]=z[j,i] if c[j,i,3]>=.5 else 1e9
    return o,d
# ---------- helpers ----------
def ss(a,b,x):
    t=min(max((x-a)/(b-a),0),1) if b!=a else float(x>=a);return t*t*(3-2*t)
def lerp(a,b,t):return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
def hexlin(h):
    c=np.array([int(h[i:i+2],16) for i in(1,3,5)])/255.;return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
GOLD=np.array([1.,.55,.17]);FIRE=np.array([1.,.56,.25]);MOON=np.array([.30,.48,.95]);NIGHT=hexlin('#0E1A2B')
def wob(t,s=0):
    return math.sin(t*1.3+s)*.5+math.sin(t*2.17+s*2.3)*.3+math.sin(t*3.71+s*.7)*.2
def flick(t,s=0):
    return 1+.10*math.sin(t*11+s)+.07*math.sin(t*17.3+s*3)+.06*math.sin(t*29.1+s*5)
def point(p,col,I,r=.02,sh=-1,vol=0):return [0,*p,*(np.asarray(col)*I),r,sh,vol,0]
def sun(d,col,I,sh=-1,vol=0,inside=0):
    d=np.asarray(d,float);d=d/np.linalg.norm(d);return [1,*d,*(np.asarray(col)*I),0,sh,vol,inside]
def lookat(o,t,roll=0):
    q=(Vector(t)-Vector(o)).to_track_quat('-Z','Y').to_matrix();return q@Matrix.Rotation(roll,3,'Z')
_disc={}
def disc(r):
    k=round(r*2)
    if k not in _disc:
        n=int(math.ceil(k/2))*2+1;y,x=np.mgrid[:n,:n]-n//2;d=np.sqrt(x*x+y*y);e=np.clip(k/2+.5-d,0,1)*(1+.35*np.clip(d/(k/2+.01),0,1)**3);_disc[k]=(e/e.sum()).astype(f32)
    return _disc[k]
def dblur(im,r):
    """disc (bokeh) blur; big radii at reduced res"""
    if r<.7:return im
    if r>4.5:
        s=.25 if r>13 else .5
        q=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);q=cv2.filter2D(q,-1,disc(r*s),borderType=cv2.BORDER_REPLICATE)
        return cv2.resize(q,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC if s==.5 else cv2.INTER_LINEAR)
    return cv2.filter2D(im,-1,disc(r),borderType=cv2.BORDER_REPLICATE)
def gblur(im,s):
    f=1
    while s/f>6 and f<16:f*=2
    if f>1:
        q=cv2.resize(im,(max(1,im.shape[1]//f),max(1,im.shape[0]//f)),interpolation=cv2.INTER_AREA);q=cv2.GaussianBlur(q,(0,0),s/f)
        return cv2.resize(q,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(im,(0,0),s)
rng0=np.random.default_rng(3)
def fbm(h,w,s0=4,oc=6,seed=0,p=.55):
    r=np.random.default_rng(seed);o=np.zeros((h,w),f32);a=1.;tot=0
    for k in range(oc):
        n=s0*2**k;g=r.random((max(2,int(n*h/w))+3 if h>w else n+3,n+3)).astype(f32)
        q=cv2.resize(g,(w+w//2,h+h//2),interpolation=cv2.INTER_CUBIC)[h//4:h//4+h,w//4:w//4+w]
        o+=q*a;tot+=a;a*=p
    return o/tot
def _til(a):
    r=1-np.abs(np.linspace(-1,1,512,dtype=f32))[None];r=r*r*(3-2*r);a=a*r+np.roll(a,256,1)*(1-r);r=r.T;a=a*r+np.roll(a,256,0)*(1-r)
    return (a-a.min())/(a.max()-a.min())
NOI=_til(fbm(512,512,4,6,7))
def flame_img(t,seed,h=220):
    w=h//2;y,x=np.mgrid[0:h,0:w].astype(f32);v=1-y/h;u=(x-w/2+.5)/(w/2)
    u=u+(.20*np.sin(t*7+seed+v*3.2)+.10*np.sin(t*13+seed*2+v*6))*v**1.6
    wd=.50*np.clip(v*5,0,1)**.55*np.clip(1-v,0,1)**.85*(1+.1*math.sin(t*9+seed))
    d=np.clip(1-np.abs(u)/(wd+1e-3),0,1);core=d**.7*np.clip(1.05-v*.55,0,1)
    base=np.clip((v-.02)*7,0,1)
    r=core*base;im=np.stack([r*1.0,r*(.42+.40*d*(1-v*.35)),r*(.08+.26*d**2)],-1)
    im[...,2]+=np.exp(-((v-.07)/.07)**2)*d*.5
    return (im*5).astype(f32)
def tonemap(x):
    x=np.maximum(x,0)*.9
    return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)
def srgb(x):return np.where(x<=.0031308,x*12.92,1.055*np.power(np.maximum(x,1e-8),1/2.4)-.055)
# ---------- engine ----------
class Eng:
    def __init__(s,ss_main=1.2):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        p=ROOT+'uvcap.exr'
        s.sl=bpy.context.preferences.studio_lights.load(p,'MATCAP').name
        s.SS=ss_main;s.sc={};s.M=np.zeros((256,6),f32);s.nm=1;s.ids={}
        cd=bpy.data.cameras.new('cam');cd.sensor_fit='VERTICAL';cd.clip_start=.01;cd.clip_end=2000;s.cam=bpy.data.objects.new('cam',cd)
        cl=bpy.data.cameras.new('lcam');cl.clip_start=.02;cl.clip_end=500;s.lcam=bpy.data.objects.new('lcam',cl)
        for n in('BG','MAIN','FG','EM','SH'):
            sc=bpy.data.scenes.new(n);r=sc.render;r.engine='BLENDER_WORKBENCH';r.resolution_percentage=100;sc.display.render_aa='OFF';sc.view_settings.view_transform='Raw'
            r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16';r.image_settings.exr_codec='NONE';r.film_transparent=True
            sc.view_layers[0].use_pass_z=True;sc.collection.objects.link(s.lcam if n=='SH' else s.cam);sc.camera=s.lcam if n=='SH' else s.cam
            sh=sc.display.shading;sh.show_specular_highlight=False;sh.show_object_outline=False;sh.show_cavity=False;sh.single_color=(1,1,1);sh.show_backface_culling=False
            s.sc[n]=sc
        s.imgs={};s.t=0;s.fno=0;s.prof={}
    # materials
    def img(s,name,arr=None,path=None,srgbimg=True):
        if name in s.imgs:return s.imgs[name]
        if path:im=bpy.data.images.load(path)
        else:
            h,w=arr.shape[:2];im=bpy.data.images.new(name,w,h,alpha=arr.shape[2]==4)
            s.setimg(im,arr)
        s.imgs[name]=im;return im
    def setimg(s,im,arr):
        h,w=arr.shape[:2];a=np.ones((h,w,4),f32);a[...,:arr.shape[2]]=arr;im.pixels.foreach_set(a[::-1].ravel());im.update();im.pack() if False else None
    def mat(s,name,im,spec=0,gloss=20,bump=0,wrap=0,rim=0,emi=0):
        if name in s.ids:return s.ids[name][0]
        m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n
        i=s.nm;s.nm+=1;assert i<250;m.diffuse_color=(1,1,i/255.,1);s.M[i]=(spec,gloss,bump,wrap,rim,emi);s.ids[name]=(m,i);return m
    def setm(s,name,**k):
        i=s.ids[name][1]
        for a,v in k.items():s.M[i][['spec','gloss','bump','wrap','rim','emi'].index(a)]=v
    # objects
    def obj(s,name,v,f,uv=None,mat=None,layer='MAIN',smooth=True,shadow=True):
        me=bpy.data.meshes.new(name);v=np.asarray(v,f32).reshape(-1,3);f=np.asarray(f,np.int32)
        me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());k=f.shape[1]
        me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
        me.polygons.foreach_set('use_smooth',np.full(len(f),smooth,bool))
        if uv is not None:
            uv=np.asarray(uv,f32);l=me.uv_layers.new(name='UV');q=uv[f.ravel()] if uv.ndim==2 and len(uv)==len(v) else uv.reshape(-1,2);l.data.foreach_set('uv',q.ravel())
        me.update(calc_edges=True);me.validate();
        if mat:me.materials.append(mat)
        o=bpy.data.objects.new(name,me);s.link(o,layer,shadow);return o
    def link(s,o,layer,shadow=True):
        for l in ([layer] if isinstance(layer,str) else layer):
            s.sc[l].collection.objects.link(o)
        if shadow and layer!='FG' and layer!='EM':s.sc['SH'].collection.objects.link(o)
    def inst(s,o,layer='MAIN',shadow=True,**k):
        q=bpy.data.objects.new(o.name+'i',o.data);s.link(q,layer,shadow);s.xf(q,**k);return q
    def xf(s,o,loc=None,rot=None,scale=None):
        if loc is not None:o.location=loc
        if rot is not None:o.rotation_euler=rot
        if scale is not None:o.scale=(scale,)*3 if np.isscalar(scale) else scale
    def co(s,o,v):
        o.data.vertices.foreach_set('co',np.asarray(v,f32).ravel());o.data.update()
    # rendering
    def _render(s,n,w,h,mode):
        t0=time.time();sc=s.sc[n];r=sc.render;r.resolution_x=w;r.resolution_y=h;sh=sc.display.shading
        if mode=='nor':sh.light='MATCAP';sh.studio_light=s.sl;sh.color_type='MATERIAL'
        elif mode=='z':sh.light='FLAT';sh.color_type='SINGLE'
        else:sh.light='FLAT';sh.color_type='TEXTURE'
        r.filepath=f'/dev/shm/g_{os.getpid()}.exr';bpy.ops.render.render(write_still=True,scene=n)
        ch=OpenEXR.File(r.filepath).channels();c=z=None
        for k,v in ch.items():
            if 'Combined' in k:c=v.pixels
            elif 'Depth' in k:z=v.pixels
        c,z=_unz(np.ascontiguousarray(c,f32),np.ascontiguousarray(z,f32))
        s.prof[mode]=s.prof.get(mode,0)+time.time()-t0
        return c,z
    def shadowmap(s,pos,target,size,ortho=False,res=1536,bias=.02,soft=2.,nbias=.01):
        """returns (depth, params). size: ortho half-extent or tan(half fov)"""
        c=s.lcam.data;c.type='ORTHO' if ortho else 'PERSP';c.sensor_fit='AUTO'
        if ortho:c.ortho_scale=size*2
        else:c.angle=2*math.atan(size)
        R=lookat(pos,target);s.lcam.matrix_world=Matrix.Translation(Vector(pos))@R.to_4x4()
        res=1536;_,z=s._render('SH',res,res,'z');A=np.array(R).T
        return z,np.array([*pos,*A.ravel(),1. if ortho else 0.,size,bias,soft,nbias],f32)
    def layer(s,n,scale,cfg):
        w,h=int(W*scale)//2*2,int(H*scale)//2*2
        alb,z=s._render(n,w,h,'col');mc,z2=s._render(n,w,h,'nor')
        t0=time.time()
        if cfg.get('ao',1)>0:
            q=ssao(cv2.resize(z,(w//2,h//2),interpolation=cv2.INTER_NEAREST),s.tx,cfg.get('aorad',.15),float(s.fno%7));q=cv2.GaussianBlur(q,(0,0),1.6);ao=1-(1-cv2.resize(q,(w,h)))*cfg.get('ao',1)
        else:ao=np.ones((h,w),f32)
        out=np.empty((h,w,3),f32);mask=np.empty((h,w),f32);au=np.asarray(cfg.get('aura',(0,0,0,0)),f32)
        shade(np.ascontiguousarray(alb),np.ascontiguousarray(mc),z,s.R,s.O,s.tx,s.ty,s.L,s.SM,s.SP,s.M,np.asarray(cfg['up'],f32),np.asarray(cfg['dn'],f32),ao,au,float(s.fno%5),out,mask)
        s.prof['shade']=s.prof.get('shade',0)+time.time()-t0
        fg=cfg.get('fog') or dict(d=0.,col=(0,0,0));rgba=_fin(out,z,float(fg['d']),float(fg.get('start',0)),np.asarray(fg['col'],f32),mask)
        ip=cv2.INTER_AREA if scale>1 else cv2.INTER_LINEAR
        if (w,h)!=(W,H):rgba=cv2.resize(rgba,(W,H),interpolation=ip);mask=cv2.resize(mask,(W,H),interpolation=ip)
        zz=z if (w,h)==(W,H) else cv2.resize(z,(W,H),interpolation=cv2.INTER_NEAREST)
        if scale<=1.01:rgba=fxaa(rgba)
        return rgba,zz,mask
    def coc(s,z):return np.abs(1/z-1/s.focus)*s.ap*H
    def dof(s,rgba,z,mx=26):
        t0=time.time();c=np.clip(s.coc(np.minimum(z,1e4)),0,mx);c=cv2.blur(c.astype(f32),(5,5));top=float(np.percentile(c[::8,::8],99.5));lv=[r for r in(0,1.6,3.6,7.5,14,26) if r<=top*1.3 or r==0]
        out=rgba
        if len(lv)>1:
            o=rgba.copy()
            for k in range(1,len(lv)):_mix(o,np.ascontiguousarray(dblur(rgba,lv[k]),f32),c,float(lv[k-1]),float(lv[k]))
            out=o
        s.prof['dof']=s.prof.get('dof',0)+time.time()-t0;return out
    def proj(s,P):
        """world points -> px,py,depth"""
        q=(np.asarray(P,float)-s.O)@s.R;d=-q[...,2];dd=np.where(d>1e-3,d,1e-3)
        return (q[...,0]/dd/s.tx*.5+.5)*W,(.5-q[...,1]/dd/s.ty*.5)*H,d
    def sprite(s,im,spr,cx,cy,sc):
        h,w=spr.shape[:2];nw,nh=max(2,int(w*sc)),max(2,int(h*sc))
        if nw>2600 or nh>4000:return
        q=cv2.resize(spr,(nw,nh),interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR);x0=int(cx-nw/2);y0=int(cy-nh/2)
        a,b=max(0,-x0),max(0,-y0);c,d=min(nw,W-x0),min(nh,H-y0)
        if c>a and d>b:im[y0+b:y0+d,x0+a:x0+c]+=q[b:d,a:c]
    def frame(s,cfg):
        """cfg: cam(o,t,roll,fov), focus, ap, lights, shadows, up/dn, fog, vol, flames, dust, aura, expo, sky"""
        T=time.time();s.fno+=1
        o,t,roll,fov=cfg['cam'];hh=cfg.get('hand',1.);tt=cfg['t'];d=np.linalg.norm(np.subtract(t,o))
        t=np.array(t,float)+np.array([wob(tt*.9,1),wob(tt*.9,4),wob(tt*.9,8)])*d*.006*hh;o=np.array(o,float)+np.array([wob(tt*.7,2),wob(tt*.7,5),wob(tt*.7,9)])*d*.005*hh
        R=lookat(o,t,roll+wob(tt*.6,3)*.006*hh);s.cam.matrix_world=Matrix.Translation(Vector(o))@R.to_4x4();s.cam.data.angle=math.radians(fov)
        s.cam.data.clip_start=cfg.get('near',.02);s.cam.data.clip_end=cfg.get('far',800)
        s.R=np.array(R,f32);s.O=np.array(o,f32);s.ty=math.tan(math.radians(fov)/2);s.tx=s.ty*W/H
        s.focus=cfg.get('focus') or d;s.ap=cfg.get('ap',.01)
        sm=[];sp=[]
        for q in cfg.get('shadows',[]):
            if isinstance(q,tuple):z,p=q
            elif q.pop('static',0):
                k=str(q);s.smc=getattr(s,'smc',{})
                if k not in s.smc:s.smc[k]=s.shadowmap(**q)
                z,p=s.smc[k]
            else:z,p=s.shadowmap(**q)
            sm.append(z);sp.append(p)
        s.SM=np.stack(sm) if sm else np.zeros((0,1,1),f32);s.SP=np.stack(sp) if sp else np.zeros((0,17),f32)
        s.L=np.array(cfg['lights'],f32) if cfg['lights'] else np.zeros((0,11),f32)
        sky=cfg.get('sky');im=np.zeros((H,W,3),f32)
        if sky is not None:im[:]=sky if not callable(sky) else sky(s)
        zc=np.full((H,W),1e9,f32);char=np.zeros((H,W),f32);R_=[]
        for n,sc in (('BG',1.),('MAIN',s.SS),('FG',1.)):
            if len(s.sc[n].collection.objects)<2:continue
            g,z,mk=s.layer(n,sc,cfg)
            if n=='FG':R_.append((g,z));continue
            g=s.dof(g,z);_comp(im,np.ascontiguousarray(g,f32),char,mk,zc,z)
        s.z=zc
        # emissive decals (glowing letters)
        if len(s.sc['EM'].collection.objects)>1:
            sh=s.sc['EM'];c,z=s._render('EM',int(W*s.SS)//2*2,int(H*s.SS)//2*2,'col');c[z>1e5]=0
            zq=cv2.resize(zc,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_NEAREST);c[z>zq*1.004+.002]=0
            c=cv2.resize(c,(W,H),interpolation=cv2.INTER_AREA)*cfg.get('em',1.)
            zf=z[z<1e5];r=float(np.clip(s.coc(np.median(zf)),0,20)) if len(zf) else 0;im+=dblur(c,r)*1.0;im+=gblur(c,9)*.45+gblur(c,34)*.5
        # aura halo
        au=cfg.get('aura',(0,0,0,0))
        if au[3]>0 and char.max()>0:
            yy,xx=np.mgrid[0:H:4,0:W:4];n=NOI[(yy*.9+tt*150).astype(int)%512,(xx*.9+40*math.sin(tt)).astype(int)%512];n2=NOI[(yy*.45+tt*70).astype(int)%512,(xx*.5+200).astype(int)%512]
            wis=cv2.resize(np.clip((n*n2)*5-.35,0,1.8).astype(f32),(W,H),interpolation=cv2.INTER_LINEAR)
            cz=zc[char>.5];rc=float(np.clip(s.coc(np.median(cz)),0,20)) if len(cz) else 0;char=gblur(char,1.2+rc*.6)
            up=np.roll(char,-14,0);h1=gblur(char,12);h2=gblur(up,42);h3=gblur(char,130)
            outm=np.clip(1-char,0,1);halo=(h1*.20+h2*.75*wis+h3*.42)*outm+h2*.04
            sp_=cfg.get('spread',1.);im+=halo[...,None]*np.asarray(au[:3],f32)*au[3]*.52*sp_
        # volumetrics
        v=cfg.get('vol')
        if v and len(s.L):
            t0=time.time();zq=cv2.resize(zc,(W//4,H//4),interpolation=cv2.INTER_NEAREST)
            m=march(zq,s.R,s.O,s.tx,s.ty,s.L,s.SM,s.SP,v['d'],v.get('zmax',30.),v.get('hb',100.),v.get('hf',0.),float(s.fno),v.get('n',26))
            m=cv2.GaussianBlur(m,(0,0),1.8);m=cv2.resize(m,(W,H),interpolation=cv2.INTER_CUBIC)
            yy,xx=np.mgrid[0:H:8,0:W:8];n=NOI[(yy*.35+tt*9).astype(int)%512,(xx*.35-tt*14).astype(int)%512];n=cv2.resize(n,(W,H));im+=np.maximum(m,0)*(.45+n*1.1)[...,None];s.prof['vol']=s.prof.get('vol',0)+time.time()-t0
        # flames
        for k,(p,hgt,I) in enumerate(cfg.get('flames',[])):
            if I<=0:continue
            x,y,d=s.proj(p)
            if d<.05 or not(-300<x<W+300 and -400<y<H+400):continue
            px=hgt/(d*2*s.ty)*H;c=float(np.clip(s.coc(d),0,60));xi,yi=int(np.clip(x,0,W-1)),int(np.clip(y,0,H-1))
            if zc[yi,xi]<d*.985 and 0<=x<W and 0<=y<H:continue
            fl=flame_img(tt,k*1.7,220);pad=int(min(90,c/px*220*1.1)+4) if px>0 else 4;fl=cv2.copyMakeBorder(fl,pad,pad,pad,pad,cv2.BORDER_CONSTANT)
            r=c/px*220
            if r>.7:fl=dblur(fl,min(r,80))
            s.sprite(im,fl*I,x,y-px*.42,px/220);g=glow_spr();s.sprite(im,g*I*np.array([1.,.45,.13],f32)*.55,x,y-px*.35,px*9/256)
        # particles
        for P in cfg.get('parts',[]):P(s,im,zc,tt)
        for g,z in R_:
            zf=np.median(z[z<1e5]) if (z<1e5).any() else 1;r=float(np.clip(s.coc(max(zf,.02)),0,46));g=dblur(g,r) if r>14 else s.dof(g,z,40)
            im=np.ascontiguousarray(im,f32);_comp(im,np.ascontiguousarray(g,f32),char,np.zeros((H,W),f32),zc.copy(),z)
        if cfg.get('post'):im=cfg['post'](s,im,tt)
        im=np.nan_to_num(im)*cfg.get('expo',1.)
        # bloom
        b=cv2.resize(np.clip(im-.75,0,6),(W//2,H//2),interpolation=cv2.INTER_AREA);im=im+cv2.resize(gblur(b,3.5)*.35+gblur(b,15)*.30+gblur(b,55)*.28,(W,H),interpolation=cv2.INTER_LINEAR)
        out=grade(im.astype(f32),float(cfg.get('lift',1.)),float(cfg.get('sat',1.06)));s.prof['tot']=s.prof.get('tot',0)+time.time()-T
        out=out+np.random.default_rng(s.fno).random((H,W,1),dtype=f32)/255-.5/255 # dither against banding
        return np.clip(out*255+.5,0,255).astype(np.uint8)
_g=[None]
def glow_spr():
    if _g[0] is None:
        y,x=np.mgrid[:256,:256];d=np.hypot(x-127.5,y-127.5)/128;_g[0]=(np.clip(1-d,0,1)**2*(.25/(d*d*14+.35)))[...,None].astype(f32)*np.ones(3,f32)
    return _g[0]
def fxaa(im):return _fx(im,_lum(im))
class Dust:
    """floating motes in a world-space box"""
    def __init__(s,n,lo,hi,size=.004,I=1.,col=GOLD,vel=(.02,.01,.012),seed=1,tw=1.,glow=0.):
        r=np.random.default_rng(seed);s.lo=np.array(lo,float);s.hi=np.array(hi,float);s.p=r.random((n,3));s.sz=size*(.4+r.random(n)**2*1.6);s.I=I;s.col=np.asarray(col,f32);s.v=np.array(vel);s.ph=r.random((n,3))*6.28;s.n=n;s.tw=tw;s.k=1.
    def __call__(s,e,im,zc,t):
        d=s.hi-s.lo;P=s.lo+((s.p*d+s.v*t+.03*np.sin(t*.8+s.ph)*d*.3)%d);x,y,z=e.proj(P)
        lum=np.zeros(s.n)
        for l in e.L:
            if l[0]<.5:lum+=np.dot(l[4:7],[.3,.6,.1])/(((P-l[1:4])**2).sum(1)+l[7]+.05)
            else:lum+=np.dot(l[4:7],[.3,.6,.1])*.5
        for i in np.nonzero((z>.05)&(x>-40)&(x<W+40)&(y>-40)&(y<H+40))[0]:
            xi,yi=int(np.clip(x[i],0,W-1)),int(np.clip(y[i],0,H-1))
            if zc[yi,xi]<z[i]:continue
            r0=max(s.sz[i]/(z[i]*2*e.ty)*H,.5);c=min(float(e.coc(z[i])),34);r=math.hypot(r0,c)+.6;I=s.I*s.k*min(lum[i],4)*(r0*r0+.35)/(r*r)*(1+.5*s.tw*math.sin(t*2+s.ph[i,0]))
            if I<.002:continue
            n=int(r+2);x0,y0=int(x[i])-n,int(y[i])-n;a,b,c2,d2=max(0,x0),max(0,y0),min(W,x0+2*n+1),min(H,y0+2*n+1)
            if a>=c2 or b>=d2:continue
            yy,xx=np.ogrid[b:d2,a:c2];q=np.clip(r+.5-np.sqrt((xx-x[i])**2+(yy-y[i])**2),0,1);im[b:d2,a:c2]+=(q*I)[...,None].astype(f32)*s.col
