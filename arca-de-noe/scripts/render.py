"""python render.py estado t1 t2 ...  |  python render.py video t0 t1 salida.mkv"""
import bpy,sys,os,math,time,json,subprocess,numpy as np,cv2
from mathutils import Vector,Matrix
import OpenEXR
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D)
import luz as X,tomas as K
from casco import ancho,largo
F=np.float32;W,H=1080,1920
bpy.ops.wm.open_mainfile(filepath=os.path.join(D,'../arca-de-noe.blend'))
sc=bpy.context.scene;cam=sc.camera;OB=bpy.data.objects;CO=bpy.data.collections
sc.render.use_persistent_data=True
NOI=X.make_noise();MAR=X.Mar();TZ=np.load(D+'/terreno.npz')['z'];PT=np.load(D+'/puntos.npz');LAMP=PT['lamp'];VEL=PT['velas']
YD=-(float(ancho(0,5))+.22);RA=np.array([YD-.2,1.98]);RB=np.array([-27.5,.96])
def piso(y,x=0.):
    if y>RA[0]:return 2.0
    if y>RB[0]:return RA[1]+(RB[1]-RA[1])*(y-RA[0])/(RB[0]-RA[0])+.08
    return .80
FI=[]
for i in range(20):
    o=bpy.data.objects.new(f'F{i}',OB['hombre_0'].data);CO['figuras'].objects.link(o);FI.append(o)
AVE=[]
for i in range(16):
    o=bpy.data.objects.new(f'V{i}',OB['ave_0'].data);CO['figuras'].objects.link(o);AVE.append(o)
EXR='/dev/shm/arca_%d.exr'%os.getpid()
def render(cols,aa,cav=True):
    for c in CO:c.hide_render=c.name not in cols
    sc.display.render_aa=aa;sc.display.shading.show_cavity=cav;sc.render.filepath=EXR;bpy.ops.render.render(write_still=True)
    e=OpenEXR.File(EXR);ch=e.parts[0].channels if len(e.parts)==1 else {k:v for p in e.parts for k,v in p.channels.items()}
    A=Z=None
    for k,v in ch.items():
        if 'ombined' in k:A=v.pixels.astype(F)
        elif k.endswith('Z') or 'epth' in k:Z=v.pixels.astype(F)
    A=np.ascontiguousarray(A);Z=np.ascontiguousarray(Z)
    m=(A[...,3]>.002)&(Z>1e8)
    if m.any():
        Z2=cv2.erode(Z,np.ones((5,5),np.uint8));Z=np.where(m,Z2,Z)
    return A,np.minimum(Z,F(1e6))
def ponercam(s,t,at):
    p,q,fov,roll,foco,ap=K.camara(s,t,at);p=np.asarray(p,float);q=np.asarray(q,float);d=np.linalg.norm(q-p)
    k=.0016 if s.get('bib') or s['n'][:2] in('07','08') else .0045;p=p+K.temblor(t)*k*min(d,30)*.6;q=q+K.temblor(t*1.13+5)*k*d*.8
    M=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(math.radians(roll),3,'Z');return p,q,np.array(M),fov,(foco or d),ap
def aplica(p,R,fov):
    cam.matrix_world=Matrix.Translation(Vector(p))@Matrix(R.tolist()).to_4x4();cam.data.angle_y=math.radians(fov);cam.data.clip_start=.02;cam.data.clip_end=4000
# --- rayos
def ramas(seed):
    r=np.random.default_rng(seed);out=[]
    def seg(a,b,w,d,am):
        pts=[a,b]
        for k in range(7 if d==0 else 5):
            q=[pts[0]]
            for i in range(len(pts)-1):
                m=(pts[i]+pts[i+1])/2;L=np.linalg.norm(pts[i+1]-pts[i]);m=m+r.normal(size=2)*L*am;q+=[m,pts[i+1]]
            pts=q
        out.append((np.array(pts),w))
        if d<3:
            for k in range([7,3,2][d]):
                i=int(r.uniform(.12,.85)*len(pts));p=pts[i];v=b-a;ang=r.choice([-1,1])*r.uniform(.35,1.0);c,s_=math.cos(ang),math.sin(ang);l=r.uniform(.22,.52)*(.8 if d else 1);seg(p,p+np.array([c*v[0]-s_*v[1],s_*v[0]+c*v[1]])*l,w*.45,d+1,am*1.05)
    seg(np.array([r.uniform(-60,60),1.]),np.array([r.uniform(-45,45),0.]),1.,0,.115);  # x en m, y 0..1
    return out
def _r(seed):
    """trabaja con y escalada a metros para que los quiebres sean isotropos"""
    r=np.random.default_rng(seed);HH=330.;out=[]
    def seg(a,b,w,d):
        pts=[a,b]
        for k in range(8 if d==0 else 6):
            q=[pts[0]]
            for i in range(len(pts)-1):
                L=np.linalg.norm(pts[i+1]-pts[i]);q+=[(pts[i]+pts[i+1])/2+r.normal(size=2)*L*(.105 if k<5 else .07),pts[i+1]]
            pts=q
        out.append((np.array(pts),w,d))
        if d<3:
            for k in range([8,3,2][d]):
                i=int(r.uniform(.10,.80)*len(pts));p=pts[i];v=b-a;an=r.choice([-1,1])*r.uniform(.35,.95);c,s_=math.cos(an),math.sin(an);seg(p,p+np.array([c*v[0]-s_*v[1],s_*v[0]+c*v[1]])*r.uniform(.2,.5),w*.42,d+1)
    seg(np.array([r.uniform(-50,50),HH]),np.array([r.uniform(-45,45),-5.]),1.,0);return out
RY={};PPC={}
def rayos(t,s,at):
    """rayos activos: direccion de luz, intensidad y geometria"""
    B=[];G=[]
    for (te,gi,di,po,sd) in K.RAYOS:
        dt=t-te
        if dt<0 or dt>1.1 or not(s['a']-.02<=te<s['b']):continue
        if te not in RY:
            p,q,R,f,_,_=ponercam(s,te+.05,at);v=q-p;a=math.atan2(v[0],v[1])+math.radians(gi)*(1.);RY[te]=(p[0]+math.sin(a)*di,p[1]+math.cos(a)*di,_r(sd),math.cos(a),-math.sin(a))
        x,y,g,rx,ry=RY[te];at_=min(1,.35+dt*24*.65);luzv=po*at_*(math.exp(-dt/.20)*.80+.20*math.exp(-dt/.5));v=np.array([x,y,190.])-cam_p[0];v/=np.linalg.norm(v)
        if luzv>.01:B.append((*v,luzv,.24));G.append((x,y,g,rx,ry,po*at_*math.exp(-max(0,dt-.08)/.11),dt))
    return B,G
cam_p=[np.zeros(3)]
def proy(P,p,R,tx,ty):
    q=(np.asarray(P,float)-p)@R;z=-q[...,2];zz=np.where(z>.02,z,np.nan);return (q[...,0]/zz/tx+1)*.5*W,(1-q[...,1]/zz/ty)*.5*H,z
def dibuja_rayo(G,p,R,tx,ty):
    L=np.zeros((H,W),F)
    for x,y,g,rx,ry,po,dt in G:
        if po<.02:continue
        for pts,w,d in g:
            if dt>.22 and d>1:continue
            P=np.stack([x+pts[:,0]*rx,y+pts[:,0]*ry,pts[:,1]],1);u,v,z=proy(P,p,R,tx,ty)
            if np.isnan(u).any():continue
            th=max(1,int(round(5.5*w**.75)));xa,xb,ya,yb=[int(q) for q in(max(0,u.min()-8),min(W,u.max()+9),max(0,v.min()-8),min(H,v.max()+9))]
            if xb<=xa or yb<=ya:continue
            tmp=np.zeros((yb-ya,xb-xa),np.uint8);cv2.polylines(tmp,[np.round(np.stack([u-xa,v-ya],1)*16).astype(np.int32)],False,255,th,cv2.LINE_AA,4);L[ya:yb,xa:xb]=np.maximum(L[ya:yb,xa:xb],tmp.astype(F)/255*po*(.35+.65*w**.5))
    return L
# --- lluvia: tres capas en el espacio, arrastradas por el viento
RL=[]
for n,(q,box,far) in enumerate([(5200,(74.,74.,46.),1),(1500,(24.,24.,20.),0),(230,(6.4,6.4,7.),0)]):RL.append((np.random.default_rng(50+n).random((q,3)),np.array(box),n))
VI=np.array([4.8,1.8,-15.5])
def lluvia(C,Zc,p,R,tx,ty,t,dens,amb,B,pl,s,bib):
    fl=sum(b[3] for b in B)
    for r,box,n in RL:
        m=int(len(r)*min(1,dens/1.5));P=(r[:m]*box+VI*t*(1 if not bib else .55)-p)%box-box/2;P+=p-R[:,2]*box[0]*.42
        d=P-p;dl=.026*(1 if not bib else .6);u0,v0,z=proy(P,p,R,tx,ty);u1,v1,z1=proy(P-VI*dl,p,R,tx,ty)
        k=(z>.35)&(z1>.3)&np.isfinite(u0)&np.isfinite(u1);k&=(u0>-60)&(u0<W+60)&(v0>-300)&(v0<H+300)
        if s.get('mar'):
            hx,hy,hz=P[:,0],P[:,1],P[:,2];k&=~((np.abs(hy)<11.5)&(np.abs(hx)<68)&(hz<13.6))
        P,z,u0,v0,u1,v1=P[k],z[k],u0[k],v0[k],u1[k],v1[k]
        if not len(P):continue
        wd=np.clip(.006*H/2/ty/z,.55,7 if n==2 else 2.4)*(1.0 if n<2 else .8);a=[.20,.30,.20][n]*np.clip(1.6/wd,.35,1)*(.7+.3*dens);g=np.zeros(len(P))
        if pl>0:
            q=P-np.array([0,-13.,5.]);g=pl*np.clip((-P[:,1]-11.6)/4,0,1)*30/((q**2).sum(1)+16)
        base=np.array([amb[0],amb[1],amb[2]])*7+fl*np.array([.16,.24,.36]);S=np.zeros((len(P),10));S[:,0]=u0;S[:,1]=v0;S[:,2]=u1;S[:,3]=v1;S[:,4]=z;S[:,5]=wd;S[:,6]=np.clip(a,0,1);S[:,7]=base[0]+g*.62;S[:,8]=base[1]+g*.32;S[:,9]=base[2]+g*.10;X.trazos(C,Zc,S,len(S))
# --- rocio
EM=[(-69,0,1,1.,3.1,0),(69,2,1,1.1,2.7,.4),(-60,-12,.8,.7,2.3,1.1),(58,-13,.8,.7,2.6,.7),(-40,-24,.6,.8,2.9,1.9),(41,-28,.6,.8,2.4,.2),(-30,-56,.4,.6,2.6,.9),(24,-60,.4,.6,3.0,1.5),(8,-62,.3,.5,2.2,.3),(-46,-34,.5,.7,2.7,2.2),(33,-17,.6,.8,2.5,1.4),(-28,-15,.7,.7,2.8,.6)]
def rocio(C,Zc,p,R,tx,ty,t,amb,B,pl,s):
    fl=sum(b[3] for b in B);L=np.array([amb[0],amb[1],amb[2]])*8+fl*np.array([.20,.28,.40]);calm=s.get('calma',0);DR=[];PU=[];E=[(x,y,z,k*(1-.8*calm),per,ph,0) for x,y,z,k,per,ph in EM]
    if s.get('ola'):E+=[(40.5,-29,1.2,3.1,50,-(17.12),1),(42,-36,1.2,2.7,50,-(17.22),1),(38.5,-23,1.,2.7,50,-(17.30),1),(37,-40,1.,2.3,50,-(17.36),1),(33,-31,1.,1.9,50,-(17.42),1)]
    f=H/2/ty
    for i,(x,y,z,k,per,ph,big) in enumerate(E):
        c=(t+ph)/per;n=math.floor(c);tt=(t+ph)-n*per
        for back in((0,) if big else (0,1)):
            a=tt+back*per
            if big and (t+ph)<0:continue
            if a>3.2:continue
            r=np.random.default_rng(int(i*1000+(n-back)%997));m=int(1100*k) if not big else 4200;b=r.random(m)*.45;q=a-b;ok=q>0
            sp=r.gamma(4,1.35,m)*k**.5*(1 if not big else 1.15);an=r.normal(size=m)*.55;dirx=np.array([x-0,y+20]);dirx=-dirx/np.linalg.norm(dirx) if big else np.array([.35,-.4]);V=np.stack([sp*(dirx[0]*.55+an*.5)+1.5,sp*(dirx[1]*.55+r.normal(size=m)*.35),sp*(1.25+.3*r.random(m))],1);O=np.array([x,y,z])+np.stack([r.normal(size=m)*2.6*k**.5,r.normal(size=m)*2.6*k**.5,r.random(m)*.5],1)
            dr=.55;g9=lambda q:O+V*((1-np.exp(-dr*q))/dr)[:,None]+np.array([0,0,-1.])*(9.81/dr*(q-(1-np.exp(-dr*q))/dr))[:,None]
            P=g9(np.maximum(q,0));P0=g9(np.maximum(q-.014,0));ok&=P[:,2]>-.2
            u,v,zz=proy(P,p,R,tx,ty);u1,v1,_=proy(P0,p,R,tx,ty);ok&=(zz>.5)&np.isfinite(u1)&np.isfinite(u)&(u>-20)&(u<W+20)&(v>-20)&(v<H+20)
            if ok.any():
                wd=np.clip(r.gamma(2,.0065,m)*f/np.nan_to_num(zz,nan=9e9),.45,5);S=np.stack([u,v,u1,v1,zz,wd,np.clip(.75*np.exp(-q*.7)*np.minimum(1,wd/.9),0,1),np.full(m,L[0]),np.full(m,L[1]),np.full(m,L[2])],1)[ok];DR.append(S)
            m2=int(34*k) if not big else 95;b=r.random(m2)*.35;q=a-b;V=np.stack([r.normal(size=m2)*2.0+1.6,r.normal(size=m2)*2.0,r.gamma(4,1.05,m2)*k**.5],1)*(1 if not big else 1.25);O=np.array([x,y,z-.3])+r.normal(size=(m2,3))*np.array([2.8,2.8,.3])*k**.5;qq=np.maximum(q,0);P=O+V*((1-np.exp(-1.3*qq))/1.3)[:,None]*1.5;P[:,2]-=qq**2*1.5;rad=(.7+2.0*qq)*k**.4;u,v,zz=proy(P,p,R,tx,ty);ok=(q>0)&(zz>1.2)&np.isfinite(u)&(P[:,2]>-1.5)
            if ok.any():PU.append(np.stack([u,v,zz,np.clip(rad*f/np.nan_to_num(zz,nan=9e9),0,520),np.clip(.46*np.exp(-qq*.95)*np.minimum(1,qq*6),0,1),*[np.full(m2,L[c]*.85) for c in range(3)],r.random(m2)*9],1)[ok])
    if PU:
        S=np.concatenate(PU);S=S[np.argsort(-S[:,2])].astype(np.float64);X.bruma(C,Zc,S,len(S),NOI)
    if DR:S=np.concatenate(DR);X.trazos(C,Zc,S,len(S))
# --- gotas en el lente
def lente(I,t,k,a):
    r=np.random.default_rng(int(a*100));mx=np.zeros((H,W),F);my=np.zeros((H,W),F);sh=np.ones((H,W),F);n=int(17*k)
    for i in range(n):
        t0=a+r.uniform(-.3,1.6);x=r.uniform(20,W-20);y=r.uniform(20,H-20);R_=r.gamma(3,7)+8;q=t-t0;vy=r.uniform(4,40)
        if q<0:continue
        R_=min(R_,58)*min(1,q*14);y+=vy*q*(R_/22);el=1.12+.2*r.random();x0,x1,y0,y1=int(max(0,x-R_)),int(min(W,x+R_+1)),int(max(0,y-R_*el)),int(min(H,y+R_*el+1))
        if x1<=x0 or y1<=y0 or R_<3:continue
        yy,xx=np.mgrid[y0:y1,x0:x1];u=(xx-x)/R_;v=(yy-y)/(R_*el);d=u*u+v*v;m=np.clip((1-d)*3,0,1);mx[y0:y1,x0:x1]=np.where(d<1,-u*R_*1.35*m,mx[y0:y1,x0:x1]);my[y0:y1,x0:x1]=np.where(d<1,-v*R_*1.35*m,my[y0:y1,x0:x1]);sh[y0:y1,x0:x1]=np.where(d<1,(.86+.34*np.clip(v*.6-u*.2+.2,0,1))*m+(1-m),sh[y0:y1,x0:x1])
    yy,xx=np.mgrid[:H,:W].astype(F) if False else (np.arange(H,dtype=F)[:,None].repeat(W,1),np.arange(W,dtype=F)[None].repeat(H,0));return cv2.remap(I,xx+mx,yy+my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)*sh[...,None]
def disco(r):
    n=int(math.ceil(r))*2+1;y,x=np.mgrid[:n,:n]-n//2;k=np.clip(r+.5-np.sqrt(x*x+y*y),0,1).astype(F);return k/k.sum()
D1,D2,D3=disco(3.4),disco(9.5),disco(22)
def brillo(C):
    q=np.maximum(C-.55,0);q=np.minimum(q,14.);a=cv2.GaussianBlur(q,(0,0),2.2);s=cv2.resize(q,(W//4,H//4),interpolation=cv2.INTER_AREA);b=cv2.GaussianBlur(s,(0,0),4);c=cv2.GaussianBlur(s,(0,0),14);d=cv2.GaussianBlur(s,(0,0),46);return a*.16+cv2.resize(b*.17+c*.12+d*.10,(W,H),interpolation=cv2.INTER_CUBIC)
def puerta_ang(s,t):
    if s['n']=='09c_cierra':
        k=min(1,max(0,(t-34.95)/(36.08-34.95)));return math.radians(152-124*k**1.3)
    return math.radians(152)
def pagina(k,ph):
    """hoja que se levanta: k=0 plana a la derecha, 1 a la izquierda"""
    n,m=40,24;u=np.linspace(0,1,n);y=np.linspace(-.2125,.2125,m);a0=math.pi*k;bend=1.35*math.sin(math.pi*min(1,k*1.02));an=a0+bend*(u-.5)*(-1)*1.0;x=np.concatenate([[0],np.cumsum(np.cos(an[1:]))])/n*.30;z=np.concatenate([[0],np.cumsum(np.sin(an[1:]))])/n*.30;XX=np.repeat(x[:,None],m,1);YY=np.repeat(y[None],n,0);ZZ=np.repeat(z[:,None],m,1)+.02*np.sin(YY*9+k*5)*u[:,None]*math.sin(math.pi*k)+.062*(1-u[:,None]*0);return np.stack([XX+K.B[0],YY+K.B[1],ZZ+K.B[2]],-1).reshape(-1,3).astype(F)
AT=np.array(OB['ATRIL'].matrix_world) if False else None
def at(l):
    return np.array(OB['ATRIL'].matrix_world@Vector(l))
bpy.context.view_layer.update()
PLU0=np.array(OB['PLUMA'].location);INFO={}
def pluma_pos(t):
    L=K.linea(0,.135,at);base=PLU0
    if t<25.9:return base,(0,-.12,.4)
    if t<27.6:
        u=K.ez(25.95,27.55,t);P=K.bez([base,base+[0,.02,.42],L+[-.05,.06,.40],L+[0,.0,.10]],u);return P,(.0-.35*u,-.12+.62*u,.4)
    u=K.ez(27.6,28.75,t);P=K.mix(L+[0,.0,.10],L+[0,0,.0075],u);return P+np.array([0,0,.0016*math.sin(t*5)]),(-.35,.5,.4)
def cuadro(t,fi):
    s=[q for q in K.TOMAS if q['a']<=t+1e-6<q['b']][0];ta=K.t_anim(t);bib=s.get('bib');n=s['n']
    # calma: intensidad de la tormenta
    calma=s.get('calma',0)*K.ez(36.55,37.6,t)
    p,q,R,fov,foco,ap=ponercam(s,t if n!='01b_afuera' else t,at);cam_p[0]=p;ty=math.tan(math.radians(fov)/2);tx=ty*W/H
    R=np.ascontiguousarray(R.astype(np.float64))
    fuerza=1.
    amb=np.array([.0108,.0198,.0375])*(1.25 if not bib else .5)*(1+.35*calma)
    B,G=rayos(ta,s,at);nb=len(B);Bn=np.array(B if B else [(0,0,1,0,0)],np.float64)
    key=np.array([-.45,-.62,.64,.098,.142,.215]);key[:3]/=np.linalg.norm(key[:3])
    if calma:key[3:]*=1+1.2*calma
    RAYO=None
    # --- animacion
    ang=puerta_ang(s,ta);h=OB['Hoja_puerta'];h.rotation_euler=(0,0,math.pi+ang);ab=min(1.,max(0,(math.degrees(ang)-4)/80));DOOR=np.array([2.25,2.25-4.5*(1-min(1,ab*1.15))]);pl=1.0*(.10+.90*ab)
    for o in FI+AVE:o.hide_render=True
    CAP=[]
    for i,(kd,x,y,cy,esc) in enumerate(K.figuras(s.get('fig'),ta,s) if s.get('fig') else []):
        o=FI[i];ph=int(((ta+i*.37)/cy%1)*20)%20;o.data=OB[f'{kd}_{ph}'].data;o.hide_render=False;z=piso(y);o.location=(x,y,z);inc=0 if kd in('hombre','mujer','nino') else -math.atan2(piso(y+1)-piso(y-1),2);o.rotation_euler=(0,inc,math.pi/2+.06*math.sin(i*3));o.scale=(esc,)*3
        w_,h_={'elefante':(1.1,3.5),'jirafa':(.45,5.2),'leon':(.35,1.5),'oveja':(.3,1.)}.get(kd,(.28,1.75 if kd!='nino' else 1.1));CAP.append((x,y,z,w_*esc,h_*esc))
    if n in('04a_animales','04b_animales','01a_vuelo'):
        for i,o in enumerate(AVE):
            r=np.random.default_rng(i+3);k=((ta*.33+r.random())%1);P=K.bez([(r.uniform(-14,14),-40+r.uniform(-6,6),9+r.uniform(-1,5)),(r.uniform(-6,6),-26,9.5+r.uniform(-1,2)),(r.uniform(-1.2,1.2),-9.,6.6+r.uniform(-.7,.7))],k);P2=K.bez([(0,-40,9),(0,-26,9),(0,-9,6.6)],k);o.data=OB[f'ave_{int((ta*4.2+r.random())*8)%8}'].data;o.location=P;o.rotation_euler=(0,.15*math.sin(ta*3+i),math.pi/2+r.uniform(-.2,.2));o.scale=(1.15,)*3;o.hide_render=False
    esc=1.;org=np.array([0,0,0.]);borde=0.;raiz=OB['ARCA_RAIZ']
    if s.get('mini'):
        esc=.50/135;alto=13.6*esc
        if n=='03b_emerge':k=K.out(12.0,12.75,t,2.)
        else:k=1-K.ez(50.9,52.75,t)
        org=np.array([0,500.0,1.+.058-alto*1.75*(1-k)-.002]);borde=1.0*min(1,(1-abs(2*k-1))*1.6+.25)*(1 if k>.005 else 0)
        if k<=.003:org[2]-=1
    raiz.location=org;raiz.scale=(esc,)*3
    if n=='03b_emerge':
        kp=K.ez(11.65,12.25,t);me=OB['Hoja_vuela'].data;me.vertices.foreach_set('co',pagina(max(.004,min(.985,kp)),kp).ravel() if False else pagina(max(.004,min(.985,kp)),0).ravel());me.update()
    pp,pr=pluma_pos(ta);OB['PLUMA'].location=pp;OB['PLUMA'].rotation_euler=pr
    CF=None;WV=np.zeros(7)
    aplica(p,R,fov);OB['Cinta'].hide_render=bool(s.get('mini'))
    if s.get('mar'):
        CF=MAR.campos(ta*1.0+40).astype(np.float64).astype(F)
        if s.get('ola'):WV=np.array([44.,-32.,-.94,.05,6.4,6.5,(ta-17.15)*13.5]);WV[4]*=1 if ta<17.25 else max(.0,1-(ta-17.25)*1.5)
        me=OB['Mar'].data;V=np.zeros((len(me.vertices),3),F);half=math.atan(tx*1.0)*1.0+.30+abs(math.asin(max(-1,min(1,-R[2,2]))))*.25;az=math.atan2(-R[1,2],-R[0,2]);
        X.mar_malla(V,p,az,min(half,math.pi),CF,np.array(X.Mar().L if False else MAR.L),WV,360,460,2600.,1-.45*calma);me.vertices.foreach_set('co',V.ravel());me.update()
    bpy.context.view_layer.update()
    # --- capas de Workbench
    cols=list(s['col'])+(['figuras'] if (s.get('fig') or n in('04a_animales','04b_animales','01a_vuelo')) else [])
    if n[:2]=='12' and n=='12b_vela':pass
    A,Z=render(cols,'5',not(s.get('mar') and n[:2] not in('06','07','08')))
    sky=np.zeros((H,W,3),F);S=np.zeros((H,W,3),F);C=np.zeros((H,W,3),F);Zc=np.full((H,W),1e6,F)
    P=np.zeros(23);PR=X.PAR
    LP=np.zeros((1,8));nl=0;VL=[];flick=lambda i:1+.10*math.sin(t*11+i*2.1)+.07*math.sin(t*23.7+i*5)
    if not bib:
        P[PR['mundo']]=1;P[PR['puerta']]=pl*1.0*(1+.05*math.sin(t*9)+.03*math.sin(t*17));P[PR['niebla']]=.0032*(1-.35*calma);P[PR['humedo']]=1.;P[PR['oss']]=1;P[PR['bump']]=.16 if n!='05a_cielo' else .035
        d=np.linalg.norm(LAMP-(p+(-R[:,2])*8),axis=1);ii=np.argsort(d)[:10];LP=np.array([(*(LAMP[i]+[0,0,.12]),4.6*flick(i),.5,1.,.50,.19) for i in ii]);nl=len(LP)
        LP=np.vstack([LP,[(-2.40,-8.02,3.47,.50*flick(77),.06,1.,.60,.30)]]);nl+=1
        if n[:2]=='08':
            g=1.0;LP=np.vstack([LP,[(pp[0],pp[1]+.0,pp[2]+.012,.0050*g*K.ez(26.0,27.2,t),.0011,1.,.58,.20)]]);nl+=1
        X.cielo(sky,R,tx,ty,p,ta,NOI,amb*(1-.0*calma),Bn,nb,calma,1.0+.5*(n=='05a_cielo'))
        if G:
            RAYO=dibuja_rayo(G,p,R,tx,ty)[...,None]*np.array([5.2,6.6,9.],F)
    else:
        fu=1.
        apag=0 if n!='12b_vela' else K.ez(55.86,56.0,t)
        P[PR['oss']]=esc;P[PR['osx']],P[PR['osy']],P[PR['osz']]=org if s.get('mini') else (0,0,-500);P[PR['bump']]=.05;P[PR['vela_amb']]=.050*(1-.75*apag)*(1-.45*K.ez(53,56,t)*(n=='12b_vela'));P[PR['bx']],P[PR['by']],P[PR['bz']]=K.B;P[PR['borde']]=borde;P[PR['humedo']]=.35 if not s.get('mini') else .6;P[PR['puerta']]=0
        li=[]
        for i,v in enumerate(VEL):
            off=apag if i==0 else (1 if n=='12b_vela' and t>[0,54.5,54.9,54.2,55.3][i] else 0)
            if off<1:li.append((*(v+[0,0,.030]),.115*flick(i)*(1-off)*.55,.004,1.,.60,.27))
        LP=np.array(li if li else [(0,0,0,0,1,0,0,0)]);nl=len(LP)
        if bib=='G':P[PR['lin0']],P[PR['lin1']]=1,3;P[PR['resalte']]=(0 if t<10.05 else (t-10.05)/1.35) if n[:2]=='03' else 1.2
        else:P[PR['lin0']],P[PR['lin1']]=2,5;P[PR['resalte']]=0 if t<42.7 else (t-42.7)/2.0
        key[3:]=np.array([.020,.030,.052])*(1-.3*apag);key[:3]=np.array([.4,.75,.52])/np.linalg.norm([.4,.75,.52])
        if n=='03a_genesis' or n=='03b_emerge':key[3:]*=2.2
        sky[:]=np.array([.0016,.0021,.0034],F)
    CAPn=np.array(CAP if CAP else [(0,0,0,1,1)],np.float64)
    X.solidos(S,A,Z,R,tx,ty,p,amb,key,Bn,nb,LP,nl,CAPn,len(CAP),P,NOI,DOOR)
    if s.get('mar') and not(n[:2] in('07','08') and False):
        M=np.zeros((H,W,3),F);Am,Zm=render(['mar'],'FXAA',False);X.mar(M,Am[...,3],Zm,R,tx,ty,p,amb,key,Bn,nb,CF,np.array(MAR.L),WV,TZ,NOI,P,DOOR,ta,1-.45*calma)
        X.mezcla(C,Zc,sky,S,A[...,3],Z,M,Am[...,3],Zm)
    else:X.mezcla(C,Zc,sky,S,A[...,3],Z,S,np.zeros((H,W),F),np.full((H,W),1e6,F))
    # --- volumen, lluvia, rocio, llamas
    f=H/2/ty;fl=sum(b[3] for b in B)
    if not bib:
        dentro=abs(p[1])<11.2
        if not dentro:
            k=pl;VL+=[(DOOR[1]*.5-DOOR[0]*.5,-13.2,4.9,.050*k,1.6,1,.42,.10),(0,-17.5,3.9,.020*k,5.,1,.40,.095)]
        else:VL+=[(*l[:3],.0022*l[3]*2,.05,1,.5,.17) for l in LP[:11]]
        if n[:2]=='08':VL+=[(pp[0],pp[1],pp[2]+.006,.000030*K.ez(26,27.2,t),.00003,1,.66,.26)]
    else:VL+=[(*l[:3],.0040*l[3]/.115*1.1,.004,1,.5,.17) for l in LP[:nl]]
    if VL:VL=np.array(VL,np.float64);X.volumen(C,Zc,R,tx,ty,p,VL,len(VL))
    if n[:2] in('07','08') or bib:
        if s.get('mar') and not n[:2] in('07','08'):rocio(C,Zc,p,R,tx,ty,ta,amb,B,pl,s)
        if s['lluvia']>0:lluvia(C,Zc,p,R,tx,ty,ta,s['lluvia'],amb if not bib else amb*2.5,B,pl if not bib else 0,s,bib)
    if not bib:
        for i,l in enumerate(LAMP):
            u,v,z=proy(l+[0,0,.03],p,R,tx,ty)
            if z>.3 and np.isfinite(u) and z<70:X.llama(C,Zc,float(u),float(v),float(z),max(2.,.26*f/z),t,float(i),1.5,NOI)
        u,v,z=proy(np.array([-2.40,-8.02,3.372]),p,R,tx,ty)
        if z>.2 and np.isfinite(u):X.llama(C,Zc,float(u),float(v),float(z),.115*f/z,t,3.3,1.5,NOI)
    else:
        for i,v0 in enumerate(VEL):
            if i==0:vv=1-apag
            else:vv=0 if (n=='12b_vela' and t>[0,54.5,54.9,54.2,55.3][i]) else 1
            u,v,z=proy(v0+[.004,0,.001],p,R,tx,ty)
            if vv>0 and z>.1 and np.isfinite(u):X.llama(C,Zc,float(u),float(v),float(z),.062*f/z*(1-.55*apag),t+(0 if not apag else apag),float(i),1.35*vv,NOI)
            # hilo de humo
            if n=='12b_vela':
                te=[55.92,54.5,54.9,54.2,55.3][i];q_=t-te
                if q_>0:
                    if i==0:
                        g=max(0,1-q_/.9);C_=proy(v0+[.004,0,-.001],p,R,tx,ty);cv2.circle(C,(int(C_[0]),int(C_[1])),2,(2.4*g,.55*g,.08*g),-1,cv2.LINE_AA)
                    m=80;hh=np.linspace(0,min(.42,q_*.36),m);age=hh/.36;x=.020*np.sin(hh*26-t*3.2+i)*np.minimum(1,hh*9)+.012*np.sin(hh*55-t*5)*np.minimum(1,hh*6);P3=v0+np.stack([.004+x,np.zeros(m),hh+.004],1);u,v,z=proy(P3,p,R,tx,ty);rad=(.0022+.020*hh)*f/z;al=.17*np.exp(-hh*4.2)*np.clip((q_*.36-hh)*22+.1,0,1)*min(1,q_*5)*(1.6 if i==0 else .8);ok=np.isfinite(u);SS=np.stack([u,v,z,np.maximum(rad*1.8,1.6),al,np.full(m,.17),np.full(m,.18),np.full(m,.21),hh*2.+i],1)[ok];X.bruma(C,Zc,SS,len(SS),NOI)
    # --- profundidad de campo
    if ap>0:
        b1=cv2.filter2D(C,-1,D1);b2=cv2.filter2D(np.minimum(C,9.),-1,D2);s2=cv2.resize(np.minimum(C,9.),(W//2,H//2),interpolation=cv2.INTER_AREA);b3=cv2.resize(cv2.filter2D(s2,-1,disco(11)),(W,H),interpolation=cv2.INTER_LINEAR);T=np.empty_like(C);Zs=cv2.min(Zc,cv2.erode(Zc,np.ones((5,5),np.uint8)));X.dof(C,Zs,b1,b2,b3,foco,ap*(1. if s.get('mar') and n[:2] not in('07','08') else (1.6 if n[:2] in('07','08') else 1.35))*(1 if n[:2] in('07','08') or bib else 1),24.,T);C=T
    # --- desenfoque de movimiento
    if not any(a<=t<b for a,b in K.FREEZE):
        t2=min(t+1/24,s['b']-.001);p2,_,R2,f2,_,_=ponercam(s,t2,at)
        if t2>t+.01:
            T=np.empty_like(C);X.desplaza(C,Zc,R,tx,ty,p,np.ascontiguousarray(R2.astype(np.float64)),p2,.5,9,T);C=T
    if n[:2] not in('07','08') and not bib:
        if s.get('mar') and not n[:2] in('07','08'):rocio(C,Zc,p,R,tx,ty,ta,amb,B,pl,s)
        if s['lluvia']>0:lluvia(C,Zc,p,R,tx,ty,ta,s['lluvia'],amb if not bib else amb*2.5,B,pl if not bib else 0,s,bib)
    if RAYO is not None:C+=RAYO*(cv2.GaussianBlur((Zc>1e5).astype(F),(0,0),.8)[...,None])
    # --- primer plano desenfocado (capa aparte)
    if s.get('pp'):
        u=(t-s['a'])/(s['b']-s['a']);d=1.75
        if PPC.get('n')!=n:      # la capa se renderiza una vez por toma; luego solo se ilumina y se desliza
            c=CO['pp_rocas' if s['pp']=='rocas' else 'pp_viga'];e=OB['PP_rocas' if s['pp']=='rocas' else 'PP_viga'];loc=p-R[:,2]*d+R[:,1]*(-.03 if s['pp']=='rocas' else .30)
            M4=Matrix(np.stack([R[:,0],-R[:,2],R[:,1]],1).tolist()).to_4x4();e.matrix_world=Matrix.Translation(Vector(loc))@M4;bpy.context.view_layer.update();PPC['A'],PPC['Z']=render([c.name],'FXAA',False);PPC['n']=n
        Ap,Zp=PPC['A'],PPC['Z'];Pp=P.copy();Pp[PR['niebla']]=0;Pp[PR['puerta']]=P[PR['puerta']]*(1. if s['pp']=='rocas' else 0);Sp=np.zeros((H,W,3),F);Pp[PR['bump']]=.1
        if s['pp']=='viga':
            Sp=Ap[...,:3]*np.array([.030,.016,.008],F)*3
        else:X.solidos(Sp,Ap,Zp,R,tx,ty,p,amb,key*np.array([1,1,1,.8,.8,.8]),Bn,nb,LP,0,CAPn,0,Pp,NOI,DOOR);Sp*=Ap[...,3:]*.8
        q4=np.dstack([Sp,Ap[...,3]]);q4=cv2.resize(cv2.filter2D(cv2.resize(q4,(W//2,H//2),interpolation=cv2.INTER_AREA),-1,disco(10),borderType=cv2.BORDER_REPLICATE),(W,H),interpolation=cv2.INTER_LINEAR);pxm=H/2/ty/d;EP=1.24;q4=cv2.warpAffine(q4,np.float32([[EP,0,W/2*(1-EP)+(u-.5)*(.22 if s['pp']=='rocas' else .08)*pxm],[0,EP,H*(1-EP)+30-.05*(u-.5)*pxm]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT);C=C*(1-q4[...,3:])+q4[...,:3]
    if s.get('lente'):C=lente(np.ascontiguousarray(C.astype(F)),ta,s['lente'],s['a']+(.45 if s.get('ola') else 0))
    C=np.ascontiguousarray(C.astype(F));C=np.nan_to_num(C,nan=0,posinf=20)
    exp=1.75 if not bib else 1.55
    if n[:2] in('07','08'):exp=1.35
    if n=='06_adentro':exp=K.mix(1.7,1.2,K.ez(18.6,19.3,t))
    if n=='12b_vela':exp*=1-.0*u if False else 1
    I=np.empty((H,W,3),np.uint8);X.revela(C,brillo(C),I,float(exp),.42 if not bib else .62,fi,1.06,NOI)
    # puntos para las etiquetas
    if n=='02_medidas':
        a=proy(np.array([[-66,-11.6,11.6],[66,-11.6,11.6],[-14,-11.9,3.45],[-14,-11.9,6.75],[-14,-11.9,10.15],[0,-11.8,8.4],[2.6,-11.8,8.]]),p,R,tx,ty);INFO[fi]=np.nan_to_num(np.stack(a,1),nan=-9999).round(1).tolist()
    return I
def fotos(ts,out):
    for t in ts:
        t0=time.time();I=cuadro(t,int(round(t*24)));cv2.imwrite(f'{out}/e_{t:05.2f}.png',I[...,::-1]);print(f'{t:.2f} {time.time()-t0:.2f}s',flush=True)
if __name__=='__main__' and len(sys.argv)>1:
    if sys.argv[1]=='estado':fotos([float(x) for x in sys.argv[3:]],sys.argv[2])
    else:                       # python render.py todo carpeta [toma ...]
        o=sys.argv[2];sel=sys.argv[3:]
        for q in K.TOMAS:
            f0=math.ceil(q['a']*24-1e-6);f1=math.ceil(min(q['b'],K.FIN)*24-1e-6);dst=f"{o}/{q['n']}.mkv"
            if (sel and q['n'][:3] not in sel) or (not sel and os.path.exists(dst)):continue
            tmp=dst+'.tmp.mkv';ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','7','-pix_fmt','yuv444p',tmp],stdin=subprocess.PIPE);t0=time.time()
            for f in range(f0,f1):ff.stdin.write(cuadro(f/24+1e-4,f).tobytes())
            ff.stdin.close();ff.wait();os.replace(tmp,dst);print(q['n'],f1-f0,'cuadros',round((time.time()-t0)/(f1-f0),2),'s/cuadro',flush=True)
            if INFO:json.dump(INFO,open(o+'/etiquetas.json','w'))
