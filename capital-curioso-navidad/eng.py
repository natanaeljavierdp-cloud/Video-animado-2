import sys,time,subprocess,importlib,os
import b3d;from b3d import *
import shade as sd,cv2
from numba import njit,prange
@njit(parallel=True,fastmath=True,cache=True)
def _sky(h,w,Rm,fx,hor,zen,moon,mcol,mr,stars,gnd):
    o=np.empty((h,w,3),np.float32)
    for y in prange(h):
        for x in range(w):
            dx=(x+.5-w*.5)/fx;dy=-(y+.5-h*.5)/fx
            a=Rm[0,0]*dx+Rm[0,1]*dy-Rm[0,2];b=Rm[1,0]*dx+Rm[1,1]*dy-Rm[1,2];c=Rm[2,0]*dx+Rm[2,1]*dy-Rm[2,2]
            n=1/math.sqrt(a*a+b*b+c*c);a*=n;b*=n;c*=n
            k=max(0.,c);k=1-(1-min(k,1.))**2.6
            md=a*moon[0]+b*moon[1]+c*moon[2]
            gl=max(md,0.)**40*.35+max(md,0.)**400*.9
            disc=min(max((md-math.cos(mr))/(math.cos(mr*.93)-math.cos(mr)),0.),1.)
            s=0.
            if stars>0 and c>0:
                az=math.atan2(a,b)*170*max(.2,math.sqrt(1-c*c));el=math.asin(c)*170
                ix=math.floor(az);iy=math.floor(el);hh=math.sin(ix*127.1+iy*311.7)*43758.5453;hh-=math.floor(hh)
                if hh>.93:
                    h2=(hh-.93)/.07;ux=az-ix-.5;uy=el-iy-.5;s=stars*h2*h2*math.exp(-(ux*ux+uy*uy)*(150-90*h2))*3.*min(1.,c*5)
            for i in range(3):
                o[y,x,i]=hor[i]*(1-k)+zen[i]*k+mcol[i]*gl+mcol[i]*disc*2.2+s
    return o
def L(p,c,I=1.,r=2.,sh=-1,air=0.,wrap=.15):
    return [p[0],p[1],p[2],c[0]*I,c[1]*I,c[2]*I,r,sh,air,wrap]
WARM=(1.,.55,.2);GOLD=(1.,.68,.28);MOON=(.35,.5,1.);FIRE=(1.,.45,.13)
BULB=[(1,.12,.08),(1,.6,.12),(.15,.9,.25),(.15,.4,1),(1,.25,.7)]
class Pts(list):
    def add(s,p,r,c,I=1.,mn=1.2):s.append((p[0],p[1],p[2],r,c[0]*I,c[1]*I,c[2]*I,mn))
def frame(F,W=1080,H=1920,ss=1.5,alpha=False,fast=False):
    """F: dict cam,tgt,lens,roll,lights,amb_up,amb_dn,fog,fogd,sky,shadows[(pos,tgt,fovdeg,bias,spot)],pts,focus.."""
    s=bpy.context.scene;c=bpy.data.objects['cam'];lc=bpy.data.objects['lcam']
    look(c,F['cam'],F['tgt'],F.get('roll',0),F.get('lens',28))
    bpy.context.view_layer.update()
    w,h=int(W*ss),int(H*ss);A,Z,N=passes(c,w,h)
    Rm=np.array(c.matrix_world.to_3x3(),np.float32);cp=np.array(c.matrix_world.translation,np.float32);fx=F.get('lens',28)/24*h
    SM=[];SP=[]
    q=F.get('smres',1024)
    for (p,t,fov,bias,spot) in F.get('shadows',[]):
        look(lc,p,t);lc.data.lens=12/math.tan(math.radians(fov)/2);bpy.context.view_layer.update()
        hid=[o for o in F.get('noshadow',[]) if not o.hide_render]
        for o in hid:o.hide_render=True
        _,z,_=passes(lc,q,q,color=False,normal=False)
        for o in hid:o.hide_render=False
        m=np.array(lc.matrix_world.to_3x3(),np.float32);SM.append(z.astype(np.float32));SP.append([*m.ravel(),*p,lc.data.lens/24,bias,spot])
    if not SM:SM=[np.zeros((8,8),np.float32)];SP=[[0]*15]
    Z=Z.astype(np.float32);A=A[...,:3].astype(np.float32);N=N[...,:3].astype(np.float32)
    zs=Z[::2,::2];ao=sd.ssao(np.ascontiguousarray(zs),fx/2,w/4,h/4,F.get('aor',.35),F.get('aos',1.5));ao=cv2.blur(ao,(5,5));ao=cv2.resize(ao,(w,h),interpolation=cv2.INTER_LINEAR)
    k=F.get('sky',{});g=lambda n,d:np.array(k.get(n,d),np.float32)
    mo=g('moon',(0,0,-1));mo=mo/np.linalg.norm(mo)
    sky=_sky(h,w,Rm,fx,g('hor',(.02,.03,.08)),g('zen',(.004,.006,.02)),mo,g('mcol',(0,0,0)),k.get('mr',.03),k.get('stars',0.),0.)
    f3=lambda n,d:np.array(F.get(n,d),np.float32)
    img=sd.shade(A,Z,N,ao,sky,cp,Rm,fx,np.array(F['lights'],np.float32),np.stack(SM),np.array(SP,np.float32),f3('amb_up',(.02,.03,.06)),f3('amb_dn',(.02,.015,.01)),f3('fog',(.01,.015,.03)),F.get('fogd',.02),F.get('emi',2.2),F.get('spec',.25),F.get('air',.05))
    if alpha:
        al=(Z<390).astype(np.float32);img=sd.post(img,F.get('expo',1),0,F.get('sat',1.08),False).astype(np.float32)
        o=np.dstack([img*al[...,None],al]);return cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA)
    img=cv2.resize(np.minimum(img,5),(W,H),interpolation=cv2.INTER_AREA)
    zz=cv2.resize(Z,(W,H),interpolation=cv2.INTER_NEAREST);fx/=ss
    pts=F.get('pts')
    fc=F.get('focus',5.)
    img=sd.dof(img,zz,fc,F.get('dnear',fc*.7),F.get('dfar',fc*2.5),F.get('dofpx',9))
    if pts:
        P=np.array(pts,np.float32);x,y,d,ok=sd.project(P[:,:3],cp,Rm,fx,W,H)
        coc=np.clip(np.abs(d-fc)/fc*F.get('bok',10),0,34);r0=P[:,3]*fx/np.maximum(d,.05)
        r=np.sqrt(np.maximum(r0,P[:,7])**2+coc**2);kk=np.minimum(1,(np.maximum(r0,P[:,7])/r)**1.25)
        ok&=(x>-60)&(x<W+60)&(y>-60)&(y<H+60)&(r<90)
        Q=np.stack([x,y,d,r,P[:,4]*kk,P[:,5]*kk,P[:,6]*kk],1)[ok].astype(np.float32)
        img=np.ascontiguousarray(img);sd.splat(img,zz,Q)
    return sd.post(img,F.get('expo',1.),F.get('bloom',.6),F.get('sat',1.1))
def dust(pts,t,ctr,ext,n=130,c=(1,.75,.4),I=.35,seed=3,sz=.006):
    r=np.random.RandomState(seed);b=r.rand(n,3);v=(r.rand(n,3)-.5)*[.12,.12,.1]+[0,0,.03];ph=r.rand(n)*6.28
    p=((b+v*t/np.array(ext)*1.2)%1-.5)*ext+np.array(ctr)
    for i in range(n):pts.add(p[i],sz*(.5+r.rand()),c,I*(.6+.4*math.sin(t*2+ph[i])))
def smooth(a,b,x):
    x=min(max((x-a)/(b-a),0),1);return x*x*(3-2*x)
def mix(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
def path(keys,t):
    """catmull-rom through (t,(vals))"""
    if t<=keys[0][0]:
        i=0
    i=max(0,min(len(keys)-2,sum(1 for k in keys if k[0]<=t)-1))
    t0,p1=keys[i];t1,p2=keys[i+1];p0=keys[max(i-1,0)][1];p3=keys[min(i+2,len(keys)-1)][1];u=(t-t0)/(t1-t0)
    return tuple(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3) for a,b,c,d in zip(p0,p1,p2,p3))
def frozen(t,f0,f1):
    """action time with freeze between f0,f1"""
    return t if t<f0 else (f0 if t<f1 else f0+(t-f1))
# -------- props
def bulbs(pts,p0,p1,n,sag,t,cols=BULB,I=1.6,r=.028,seed=0,wire=False):
    out=[]
    for i in range(n):
        u=(i+.5)/n;p=[a+(b-a)*u for a,b in zip(p0,p1)];p[2]-=sag*4*u*(1-u)
        tw=.62+.38*math.sin(t*3.1+i*2.4+seed);c=cols[(i+seed)%len(cols)]
        pts.add(p,r,c,I*tw,2.);pts.add(p,r*.45,(1,.95,.8),I*tw,1.);out.append((p,c,tw))
    return out
def wire(p0,p1,sag,r=.006,c=(.03,.03,.03)):
    n=14;q=[]
    for i in range(n+1):
        u=i/n;p=[a+(b-a)*u for a,b in zip(p0,p1)];p[2]-=sag*4*u*(1-u);q.append(p)
    return tube(q,r,mat(c),4)
def gift(sz,c,rib,loc=(0,0,0),rot=0,parent=None):
    e=empty(loc,parent,(0,0,rot));x,y,z=sz;m=mat(c);r=mat(rib)
    box((x,y,z*.8),m,(0,0,z*.4),bev=.008,parent=e);box((x*1.06,y*1.06,z*.2),m,(0,0,z*.86),bev=.008,parent=e)
    w=.16*min(x,y)
    box((w,y*1.075,z*1.0),r,(0,0,z*.485),parent=e);box((x*1.075,w,z*1.0),r,(0,0,z*.485),parent=e)
    for s in(-1,1):
        q=[(s*(.32*x*math.sin(a)),0*a+.05*y*math.sin(2*a),z*.99+.22*x*(1-math.cos(a))*.75) for a in np.linspace(0,math.pi*2,18)]
        q=[(s*(.34*x*(math.sin(a*.5)**1)*abs(math.cos((a-math.pi)*.18))),.13*y*math.sin(a),z*.98+.26*x*math.sin(a*.5)*(.55+.45*math.sin(a))) for a in np.linspace(0,math.pi*2,20)]
        tube(q,w*.33,r,6,parent=e)
        tube([(0,0,z*.99),(s*.18*x,-.16*y,z*1.02),(s*.36*x,-.36*y,z*1.0)],w*.26,r,5,parent=e)
    sph(w*.45,r,10,loc=(0,0,z*1.03),parent=e)
    return e
def candle(h,r,loc,c=(.95,.88,.7)):
    o=cyl(r,h,mat(c),12,loc=loc);cyl(.003,.02,mat((.02,.02,.02)),5,loc=(loc[0],loc[1],loc[2]+h));return (loc[0],loc[1],loc[2]+h+.03)
def flame(pts,p,t,s=1.,seed=0,I=2.4):
    k=1+.12*math.sin(t*13+seed*3)+.08*math.sin(t*23+seed);x=.004*math.sin(t*9+seed)
    for i in range(6):
        u=i/5;pts.add((p[0]+x*u*2,p[1],p[2]+s*(.0+.055*u)*k),s*(.0135-.0095*u),(1,.5+.2*(1-u),.14+.2*(1-u)),I*.8,1.)
    return k
_leaf={}
def palm(loc,h=6,lean=(.8,.2),seed=0,s=1.,dark=False):
    r=np.random.RandomState(seed);tr=mat((.20,.14,.09));q=[];rs=[]
    for i in range(15):
        u=i/14;q.append((loc[0]+lean[0]*u*u,loc[1]+lean[1]*u*u,loc[2]+h*u));rs.append((.17-.07*u+.02*(i%2))*s)
    parts=[tube(q,rs,tr,10)];top=Vector(q[-1])
    g=[mat((.06,.17,.05)),mat((.09,.22,.06)),mat((.05,.13,.05))]
    n=17
    for k in range(n):
        az=2*math.pi*k/n+r.rand()*.3;el=.95-1.35*r.rand();Ln=(2.1+.7*r.rand())*s;v=[];f=[]
        M=13;d=Vector((math.cos(az),math.sin(az),0));sd_=Vector((-math.sin(az),math.cos(az),0));P=top.copy();a=el;st=[]
        for j in range(M):
            st.append((P.copy(),a));P=P+(d*math.cos(a)+Vector((0,0,1))*math.sin(a))*(Ln/M);a-=.17+.03*r.rand()
        for j in range(1,M):
            p,a=st[j];tn=d*math.cos(a)+Vector((0,0,1))*math.sin(a);l=.62*s*math.sin(math.pi*(j/M)**.7*.93+.1)
            for sg in(-1,1):
                for m in range(3):
                    b=p+tn*(m*Ln/M/3);tip=b+sd_*sg*l*.8+tn*l*.55-Vector((0,0,l*(.38+.25*r.rand())));w=tn*.032*s
                    i0=len(v);md=(b+tip)/2+Vector((0,0,l*.09));v+=[b-w,b+w,md+w*.9,tip,md-w*.9];f+=[(i0,i0+1,i0+2,i0+3,i0+4)]
        parts.append(obj('lf',v,f,g[k%3]));parts.append(tube([x[0] for x in st],.018*s,g[1],4))
    for k in range(4):parts.append(sph(.11*s,mat((.16,.22,.06)),10,loc=(top.x+.18*s*math.cos(k*1.7),top.y+.18*s*math.sin(k*1.7),top.z-.16*s)))
    return join(parts,'palm')
def grass(loc,rx_,ry_,n,h,seed=0,cols=((.10,.30,.05),(.16,.40,.07),(.07,.22,.04)),w=.006,bendk=.5):
    r=np.random.RandomState(seed);vs=[[],[],[]];fs=[[],[],[]]
    for i in range(n):
        k=i%3;v=vs[k];f=fs[k];x=loc[0]+(r.rand()-.5)*rx_;y=loc[1]+(r.rand()-.5)*ry_;H=h*(.6+.6*r.rand());a=r.rand()*6.28;b=r.rand()*6.28;q=H*bendk*r.rand()
        cx,cy=math.cos(a)*w,math.sin(a)*w;bx,by=math.cos(b)*q,math.sin(b)*q;z=loc[2];j=len(v)
        v+=[(x-cx,y-cy,z),(x+cx,y+cy,z),(x+bx*.35+cx*.8,y+by*.35+cy*.8,z+H*.55),(x+bx*.35-cx*.8,y+by*.35-cy*.8,z+H*.55),(x+bx,y+by,z+H)]
        f+=[(j,j+1,j+2,j+3),(j+3,j+2,j+4)]
    return join([obj('gr',vs[k],fs[k],mat(cols[k])) for k in range(3)],'grass')
def lantern(loc,s=1.,glass=(1,.62,.22)):
    m=mat((.03,.025,.02));x,y,z=loc;p=[box((.17*s,.17*s,.02*s),m,(x,y,z)),box((.19*s,.19*s,.02*s),m,(x,y,z+.26*s)),lathe([(.14*s,0),(.02*s,.1*s),(.02*s,.14*s),(0,.15*s)],m,4,False,loc=(x,y,z+.27*s),rot=(0,0,math.pi/4))]
    for a in(-1,1):
        for b in(-1,1):p.append(box((.014*s,.014*s,.26*s),m,(x+a*.075*s,y+b*.075*s,z+.13*s)))
    p.append(box((.125*s,.125*s,.23*s),mat(glass,emi=True),(x,y,z+.13*s)));return join(p,'lan')
def run(name,t0,t1,out=None,step=1,ss=1.5,frames=None,part=(0,1)):
    m=importlib.import_module(name);m.build();fr=frames if frames is not None else range(round(t0*30),round(t1*30),step)
    if frames is not None:
        os.makedirs('prev',exist_ok=True)
        for i,t in enumerate(frames):
            a=time.time();im=frame(m.update(t),ss=ss);cv2.imwrite(f'prev/{name}_{i}.png',(im[...,::-1]*255+.5).astype(np.uint8));print('F',t,round(time.time()-a,2),flush=True)
        a=np.hstack([cv2.resize(cv2.imread(f'prev/{name}_{i}.png'),(480,853),interpolation=cv2.INTER_AREA) for i in range(len(frames))]);cv2.imwrite(f'prev/{name}.jpg',a,[1,90]);return
    fr=list(fr);n=len(fr);a,b=n*part[0]//part[1],n*(part[0]+1)//part[1];fr=fr[a:b]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr48le','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-preset','ultrafast','-crf','6','-pix_fmt','yuv444p10le',out+f'.{part[0]}.mkv'],stdin=subprocess.PIPE)
    T=time.time()
    for i,f in enumerate(fr):
        im=frame(m.update(f/30),ss=ss);p.stdin.write((im[...,::-1]*65535).astype(np.uint16).tobytes())
        if i%20==0:print(name,part[0],i,len(fr),round((time.time()-T)/(i+1),2),flush=True)
    p.stdin.close();p.wait();print('DONE',name,part[0],flush=True)
if __name__=='__main__':
    sys.path.insert(0,'src');a=sys.argv
    if a[1]=='prev':run(a[2],0,0,frames=[float(x) for x in a[3].split(',')],ss=float(a[4]) if len(a)>4 else 1.5)
    else:run(a[2],float(a[3]),float(a[4]),out=a[5],part=(int(a[6]),int(a[7])))
    os._exit(0)
