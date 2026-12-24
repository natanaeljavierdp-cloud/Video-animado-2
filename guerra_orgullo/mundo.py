"""Olimpo, publico, banderas, portones, islas, corona y mapa"""
from geo import *
from texgen import *
import texgen, json, cv2
import props as PR
FL='/tmp/w/flags/'
RC=22.; RS=17.4; NAMES=['do','gt','sv','hn','cr','ni','cu','pa','pr','cl','pe','co','ve','ar','uy','mx']; SLOT={c:i for i,c in enumerate(NAMES)}
def ang(c): return SLOT[c]*22.5
def Mstage(th,r=RS):
    """marco local del escenario: -Y local mira al centro. th en grados"""
    return R('z',th-90)@T(0,r,0)
ASP={}
def textures():
    for c in NAMES:
        im=cv2.imread(FL+c+'.png'); h,w=im.shape[:2]; im=im[4:h-4,4:w-4]; ASP[c]=w/h; cv2.imwrite(G+f'fl_{c}.png',cv2.resize(im,(1024,int(1024*h/w)),interpolation=cv2.INTER_AREA)); defmat('fl_'+c,None,G+f'fl_{c}.png',.8)
        cv2.imwrite(G+f'fs_{c}.png',cv2.resize(im,(96,int(96*h/w)),interpolation=cv2.INTER_AREA)); defmat('fs_'+c,None,G+f'fs_{c}.png',.8)
    # piso de la arena
    N=3000; m=cv2.resize(cv2.imread(C+'Marble021/Marble021_1K-JPG_Color.jpg')[...,::-1].astype(np.float32)/255,(600,600)); m=np.tile(m,(5,5,1)); d=cv2.resize(cv2.imread(C+'Marble012/Marble012_1K-JPG_Color.jpg')[...,::-1].astype(np.float32)/255,(600,600)); d=np.tile(d,(5,5,1))*np.array([.50,.56,.86])
    yy,xx=np.mgrid[:N,:N].astype(np.float32); X=(xx-N/2)/(N/2);Y=(yy-N/2)/(N/2); r=np.hypot(X,Y)*25.5; a=np.arctan2(-Y,X)
    im=m*np.array([.92,.90,.88]); k=(a/(2*np.pi)*16)%1; tri=np.abs(k-.5)*2
    def L(mask,src): im[mask]=src[mask] if src.ndim==3 else src
    gold=np.array([.85,.60,.18]); chk=((np.floor(r/1.6)+np.floor((a/(2*np.pi))*64))%2)==0; L((r>10.5)&chk,m*np.array([.70,.69,.72]))
    L((r<10)&(r>4+5.6*(tri)),d); L((r<9.2)&(r>4.6+5.6*tri),m*np.array([.95,.93,.9])); L((r<4),d); k2=(a/(2*np.pi)*16+.5)%1; L((r<3.6*(.35+.65*np.abs(k2-.5)*2)),np.ones_like(m)*gold)
    for q,w in ((4,.09),(10,.10),(10.5,.05),(15.2,.06),(21,.10),(24.6,.14)): L(np.abs(r-q)<w,np.ones_like(m)*gold)
    L((r>10.5)&(r<24)&(np.abs(((a/(2*np.pi)*16+.5)%1)-.5)*r*.39<.035),np.ones_like(m)*gold)
    put('arena',im,.25)
    defmat('colD','#6c7694',rough=.6)
def column(m0,mar='marble',tr='oro',H=13.,r=1.0,MM=None):
    m=MB() if MM is not None else m0
    a=np.linspace(0,2*pi,121)[:-1]; fl=1-.055*np.abs(np.sin(a*10))**.7
    zs=[(1.0,.86*0+1.0),(1.4,.97),(5,.96),(9,.90),(H-1.3,.82)]
    m.grid(np.stack([np.stack([r*k*fl*np.cos(a),r*k*fl*np.sin(a),np.full(120,z)],-1) for z,k in zs],1),mar,cu=True,uvs=(3,5))
    m.box(2.7,2.7,.35,mar,T(0,0,.175),b=.05,uvs=.3); m.lathe([(1.30,.35),(1.34,.50),(1.22,.62),(1.12,.68),(1.20,.80),(1.12,.95),(1.02,1.0)],mar,48,uvs=(3,1)); m.lathe([(1.215,.60),(1.24,.65),(1.19,.70)],tr,48)
    m.lathe([(.82,H-1.3),(.88,H-1.2),(.86,H-1.1),(1.0,H-.75),(1.18,H-.55),(1.2,H-.5)],mar,48,uvs=(3,1)); m.lathe([(.885,H-1.24),(.93,H-1.18),(.885,H-1.12)],tr,48)
    for sg in (1,-1):   # volutas jonicas
        t=np.linspace(0,1,50); th=t*2*pi*2.2; q=.42*(1-t*.8); 
        for y in (-1.02,1.02): m.tube(np.stack([sg*(1.0)+q*np.cos(th)*sg,np.full(50,y),H-.72+q*np.sin(th)],-1),.07,tr,6)
    m.box(2.5,2.5,.30,mar,T(0,0,H-.30),b=.05,uvs=.3)
    if MM is not None: m0.join(m,MM)
class Olimpo:
    def __init__(s,seed=1):
        s.static(); s.crowd(); s.flags={}; s.vis={}
    def static(s):
        m=MB(); m.disc(25.5,'arena',160); 
        # muro y escalones de gradas
        n=160; a=np.linspace(0,2*pi,n+1); pr=[(25.5,0),(25.5,3.0),(26.6,3.0)]; s.tiers=[]
        for i in range(15): z=3.0+i*.92; r=26.6+i*1.25; pr+=[(r,z+.0),(r,z+.55),(r+1.25,z+.92)] if 0 else [(r+.0,z+.55),(r+1.25,z+.55)]; s.tiers.append((r+.55,z+.55)); pr[-1]=(r+1.25,z+.55)
        R1=pr[-1][0]; Z1=pr[-1][1]; pr+=[(R1,Z1+2.2),(R1+1.2,Z1+2.2),(R1+1.2,-6)]
        # muro con huecos para portones: se dibuja aparte (0-3 m)
        P=np.array(pr); m.lathe([tuple(p) for p in P[1:]],'marbleD',n,smooth=False,uvs=(40,12))
        gate=[ang('do')+11.25,ang('pr')+11.25]
        for k in range(n):
            c=(k+.5)*360/n; 
            if min(abs((c-g+180)%360-180) for g in gate)<8.0: continue
            m.lathe([(25.5,0),(25.5,3.0)],'marbleD',1,smooth=False,a0=c-180/n,a1=c+180/n,uvs=(.4,1))
        m.tube(np.c_[PR.circ(25.45,160),np.full(160,3.0)],.12,'oro',6,closed=True); m.tube(np.c_[PR.circ(25.40,160),np.full(160,.25)],.08,'oro',6,closed=True)
        # entablamento
        m.lathe([(RC-1.15,13),(RC-1.15,13.5),(RC-1.3,13.6),(RC-1.3,14.3),(RC-1.7,14.7),(RC-1.7,14.95),(RC+1.7,14.95),(RC+1.3,14.3),(RC+1.15,13),(RC-1.15,13)],'marble',192,smooth=False,uvs=(60,3)); m.tube(np.c_[PR.circ(RC-1.32,160),np.full(160,13.62)],.07,'oro',6,closed=True); m.tube(np.c_[PR.circ(RC-1.72,160),np.full(160,14.8)],.09,'oro',6,closed=True)
        for i in range(96): m.box(.34,.2,.42,'oro',R('z',i*3.75)@T(RC-1.34,0,13.95),b=.03)
        # arcos y estatuas en la corona de las gradas: 32 pilares
        for i in range(48): M=R('z',i*7.5)@T(R1+.6,0,Z1+2.2); m.cyl(.35,4.2,'marble',12,M); 
        m.lathe([(R1-.1,Z1+6.4),(R1-.1,Z1+7.3),(R1+1.4,Z1+7.3),(R1+1.4,Z1+6.4),(R1-.1,Z1+6.4)],'marble',n,smooth=False,uvs=(50,1)); m.tube(np.c_[PR.circ(R1-.12,160),np.full(160,Z1+6.45)],.12,'oro',6,closed=True)
        for i in range(0,48,3): m.lathe([(0,.0),(.5,.05),(.8,.5),(.86,.6),(.7,.62),(0,.5)],'oro',20,R('z',i*7.5+3.75)@T(R1+.6,0,Z1+7.3))
        s.R1,s.Z1=R1,Z1
        s.fires=[(R('z',i*7.5+3.75)@np.array([R1+.6,0,Z1+7.8,1]))[:3] for i in range(0,48,3)]
        for i in range(48): M=R('z',i*7.5)@T(R1+1.6,0,0); m.box(1.5,2.0,.8,'marble',M@T(0,0,-5.6),b=.05); m.cyl(.72,Z1+6.2,'marble',14,M@T(0,0,-5.2),r2=.62,uvs=(3,6)); m.box(1.6,2.1,.8,'marble',M@T(0,0,Z1+1.4),b=.05); m.tube(np.c_[.70*np.cos(np.linspace(0,2*pi,17)[:-1]),.70*np.sin(np.linspace(0,2*pi,17)[:-1]),np.full(16,Z1+.6)],.08,'oro',5,closed=True,M=M)
        m.lathe([(R1+1.2,-6),(R1+3.4,-6),(R1+3.4,-6.9),(R1+4.6,-6.9),(R1+4.6,-8),(R1-2,-9)],'marble',n,smooth=False,uvs=(50,1)); m.lathe([(R1+1.0,Z1+1.9),(R1+2.9,Z1+1.9),(R1+2.6,Z1+2.7),(R1+1.0,Z1+2.7)],'marble',n,smooth=False,uvs=(50,1)); m.tube(np.c_[PR.circ(R1+2.8,160),np.full(160,Z1+2.3)],.14,'oro',6,closed=True)
        # gran fronton del templo al fondo
        F=T(0,R1+7,0); m.box(58,13,Z1+8,'marbleD',F@T(0,3,(Z1+8)/2-5),uvs=.12)
        for k,(w,z) in enumerate(((60,Z1+4.0),(58,Z1+4.8),(56,Z1+5.6))): m.box(w,15-k,.8,'marble',F@T(0,1+k*.4,z),b=.06,uvs=.2)
        z0=Z1+6.0
        for x in np.linspace(-25,25,8): column(m,'marble','oro',19.,1.55,F@T(x,-3.0,z0)@S(1.5,1.5,1.))
        m.box(56,7,2.6,'marble',F@T(0,-2.6,z0+20.2),b=.08,uvs=.2); m.box(56.6,7.6,.4,'oro',F@T(0,-2.6,z0+21.6),b=.05); m.box(40,2,19,'marbleD',F@T(0,3,z0+9.5),uvs=.2)
        m.prism([(-29,0),(29,0),(0,11.5)],6.5,'marble',F@T(0,1.0,z0+21.8)@R('x',90)); 
        for a_,b_ in (((-29,0),(0,11.5)),((29,0),(0,11.5)),((-29,0),(29,0))): m.tube([(a_[0],-6.0,z0+22.0+a_[1]),(b_[0],-6.0,z0+22.0+b_[1])],.45,'oro',8,M=F)
        m.lathe([(0,.5),(2.2,.35),(2.4,0)],'oro',32,F@T(0,-5.6,z0+26.2)@R('x',90))
        for i in range(16): m.prism([(-.35,2.7),(.35,2.7),(0,4.3 if i%2 else 3.7)],.3,'oro',F@T(0,-5.7,z0+26.2)@R('x',90)@R('z',i*22.5))
        # roca/nubes base
        m.lathe([(R1+1.2,-6),(R1-6,-14),(18,-24),(4,-34),(0,-36)],'stone',60,uvs=(12,4))
        s.o=m.obj('olimpo')
        s.cols={}; s.torch={}
        cm=[MB(),MB()]; column(cm[0],'marbleC','oro'); column(cm[1],'marbleU','oroU')
        defmat('marbleC',None,G+'marble.png',.25); cc0('marbleU','Marble012','#7484b4',.8,.4); put('oroU',np.ones((8,8,3))*hexc('#5a5470'),.4)
        me=[c.obj('col%d'%i) for i,c in enumerate(cm)]
        from mathutils import Matrix
        for c in NAMES:
            Mx=Mstage(ang(c),RC); s.cols[c]=[]
            for q in me:
                o=bpy.data.objects.new('c_'+c,q.data); bpy.context.scene.collection.objects.link(o); o.matrix_world=Matrix(Mx.tolist()); s.cols[c].append(o)
        for q in me: bpy.data.objects.remove(q)
        # antorchas: dos por columna, sobre tripodes dorados
        t=MB(); t.lathe([(0,2.4),(.12,2.42),(.40,2.62),(.52,2.95),(.56,3.0),(.48,2.98),(.0,2.8)],'oro',24)
        for k in range(3): t.tube([(.22*cos(k*2.094),.22*sin(k*2.094),2.6),(.10*cos(k*2.094),.10*sin(k*2.094),1.3),(.42*cos(k*2.094),.42*sin(k*2.094),0)],.05,'oro',8)
        t.tube(np.c_[PR.circ(.14,20),np.full(20,1.3)],.035,'oro',6,closed=True); to=t.obj('ant')
        s.fire2=[]
        for c in NAMES:
            Mx=Mstage(ang(c)+11.25,RC-.6); o=bpy.data.objects.new('t_'+c,to.data); bpy.context.scene.collection.objects.link(o); o.matrix_world=Matrix(Mx.tolist()); s.fire2.append(Mx[:3,3]+[0,0,2.95])
            if c in('do','pr'): Mx=Mstage(ang(c)+11.25+13.2,RC+1.8); o.matrix_world=Matrix(Mx.tolist()); s.fire2[-1]=Mx[:3,3]+[0,0,2.95]
        bpy.data.objects.remove(to)
        # portones
        s.gates={}
        for c in ('do','pr'):
            g=ang(c)+11.25; M=Mstage(g,25.6); m=MB()
            for x in (-4.0,4.0): m.box(1.3,1.6,9.0,'marble',T(x,.0,4.5),b=.08,uvs=.3); m.box(1.7,2.0,.6,'oro',T(x,0,9.0),b=.08); m.box(1.7,2.0,.5,'oro',T(x,0,.25),b=.08)
            aa=np.linspace(0,pi,40); m.grid(np.stack([np.stack([r*np.cos(aa),np.full(40,y),9.2+r*.62*np.sin(aa)],-1) for r,y in ((3.3,-.9),(4.7,-.9),(4.7,.9),(3.3,.9),(3.3,-.9))],1),'marble',smooth=False,uvs=(4,2)); m.tube(np.c_[4.72*np.cos(aa),np.full(40,-.92),9.2+4.72*.62*np.sin(aa)],.12,'oro',8); m.tube(np.c_[3.3*np.cos(aa),np.full(40,-.92),9.2+3.3*.62*np.sin(aa)],.10,'oro',8)
            m.sph((.5,.3,.5),'oro',T(0,-.95,12.4)); 
            f=PR.circ(3.3,40)[:21]; m.s=None
            m.grid(np.stack([np.stack([3.3*np.cos(aa),np.full(40,.3),9.2+3.3*.62*np.sin(aa)],-1),np.stack([3.3*np.cos(aa),np.full(40,.3),np.full(40,9.1)],-1)],1),'woodD',smooth=False)
            m.grid(np.array([[(-3.4,3.0,0),(-3.4,3.0,9.2)],[(3.4,3.0,0),(3.4,3.0,9.2)]]),'negro',smooth=False)
            for x in (-3.4,3.4): m.grid(np.array([[(x,0,0),(x,0,9.2)],[(x,3.0,0),(x,3.0,9.2)]]),'negro',smooth=False)
            m.grid(np.stack([np.stack([3.3*np.cos(aa),np.full(40,.55),9.2+3.3*.62*np.sin(aa)],-1),np.stack([3.3*np.cos(aa),np.full(40,.55),np.full(40,0.)],-1)],1),'luz',smooth=False)
            ex=np.r_[[[4.7,-.2]],np.c_[4.7*np.cos(aa),9.2+4.7*.62*np.sin(aa)],[[-4.7,-.2]]]; m.grid(np.stack([np.c_[ex[:,0],np.full(42,.85),ex[:,1]],np.c_[ex[:,0],np.full(42,3.6),ex[:,1]]],1),'marbleD',smooth=False,uvs=(6,1)); m.prism(ex,.3,'marbleD',T(0,3.6,0)@R('x',90))
            o=m.obj('marco_'+c); o.matrix_world=Matrix(M.tolist()); L=[]
            for sg in (-1,1):
                d=MB(); d.box(3.3,.28,9.1,'woodD',T(-sg*1.65,0,4.55),uvs=.35)
                for z in (.8,3.0,5.2,7.4): d.box(3.3,.36,.34,'oro',T(-sg*1.65,0,z),b=.05); 
                for z in (.8,3.0,5.2,7.4):
                    for x in np.linspace(.35,2.95,6): d.sph((.09,.08,.09),'oro',T(-sg*x,-.2,z),6)
                d.tube(np.c_[-sg*2.7+.32*np.cos(np.linspace(0,2*pi,25)[:-1]),np.full(24,-.30),4.1+.32*np.sin(np.linspace(0,2*pi,25)[:-1])],.06,'oro',8,closed=True)
                L.append((d.obj(f'hoja_{c}_{sg}'),sg))
            s.gates[c]=(o,L,M)
    def gate(s,c,op):
        from mathutils import Matrix
        o,L,M=s.gates[c]
        for h,sg in L: h.matrix_world=Matrix((M@T(sg*3.3,0,0)@R('z',-sg*op*108)).tolist())
    def crowd(s,dens=.82):
        rg=np.random.RandomState(5); Q=[]
        for i,(r,z) in enumerate(s.tiers):
            n=int(2*pi*r/dens); a=(np.arange(n)+rg.uniform(-.25,.25,n)+(i%2)*.5)/n*2*pi; rr=r+rg.uniform(-.12,.12,n); Q.append(np.c_[rr*np.cos(a),rr*np.sin(a),np.full(n,z),a])
        Q=np.concatenate(Q); 
        gs=[radians(ang(c)+11.25) for c in ('do','pr')]; bad=np.zeros(len(Q),bool)
        for g in gs: bad|=(np.abs((Q[:,3]-g+pi)%(2*pi)-pi)*np.hypot(Q[:,0],Q[:,1])<5.2)&(Q[:,2]<12.5)
        Q=Q[~bad]; n=len(Q); s.Q=Q; s.ph=rg.uniform(0,2*pi,n); s.sp=rg.uniform(.85,1.15,n); s.h=rg.uniform(.92,1.10,n); s.fw=np.abs(rg.normal(size=n)); print('publico',n)
        # figura: torso, cuello-cabeza (icosfera baja), brazos
        V=[];F=[];M_=[]
        def ring(z,rx,ry,k=6): a=np.linspace(0,2*pi,k+1)[:-1]+.5; return np.c_[rx*np.cos(a),ry*np.sin(a),np.full(k,z)]
        def loft(rs,mi):
            b=len(V); k=len(rs[0]); 
            for r_ in rs: V.extend(r_.tolist())
            for i in range(len(rs)-1):
                for j in range(k): F.append([b+i*k+j,b+i*k+(j+1)%k,b+(i+1)*k+(j+1)%k,b+(i+1)*k+j]); M_.append(mi)
            F.append([b+(len(rs)-1)*k+q for q in (0,1,2,3)]); M_.append(mi); F.append([b+(len(rs)-1)*k+q for q in (3,4,5,0)]); M_.append(mi)
        loft([ring(0,.17,.13),ring(.55,.18,.13),ring(1.05,.24,.14),ring(1.38,.20,.11),ring(1.46,.07,.07)],0); s.nb=len(V)
        loft([ring(1.44,.06,.06),ring(1.52,.10,.11),ring(1.64,.115,.125),ring(1.76,.085,.095),ring(1.80,.03,.04)],1); s.nh=len(V)
        # brazos: 2 x (hombro, codo, mano) seccion triangular -> 9 verts c/u, se posan por frame
        for sg in (0,1):
            b=len(V); V.extend([[0,0,0]]*12)
            for i in range(2):
                for j in range(4): F.append([b+i*4+j,b+i*4+(j+1)%4,b+(i+1)*4+(j+1)%4,b+(i+1)*4+j]); M_.append(0 if i==0 else 1)
        V=np.array(V,float); F=np.array(F); M_=np.array(M_); nv=len(V); s.nv=nv; s.V=V
        FF=(F[None]+np.arange(n)[:,None,None]*nv).reshape(-1,4)
        cl=['#c8b8a0','#3a5a9a','#a83a3a','#d8c050','#4a7a5a','#8a5a9a','#e0dcd4','#c87838']; sk=['#a87048','#7a4c30','#c89068','#4e2f20']
        ci=rg.randint(0,8,n); si=rg.randint(0,4,n); MI=np.where(M_[None]==0,ci[:,None],8+si[:,None]).reshape(-1)
        s.co=mkobj('publico',np.zeros((n*nv,3)),FF,np.zeros((n*nv,2)),MI,np.ones(len(FF),bool),cl+sk)
        s.ca,s.sa=np.cos(Q[:,3]+pi/2),np.sin(Q[:,3]+pi/2)   # -Y local -> centro
        # banderitas
        k=np.where(rg.rand(n)<.26)[0]; s.fi=k; nf=len(k); nx=5; fc=rg.randint(0,16,nf); s.fc=fc
        i=np.arange(nx*2).reshape(nx,2); f=np.stack([i[:-1,0],i[1:,0],i[1:,1],i[:-1,1]],-1); FF=(f[None]+np.arange(nf)[:,None,None]*(nx*2+4)).reshape(-1,4); pf=np.array([[nx*2,nx*2+1,nx*2+2,nx*2+3]]); PF=(pf[None]+np.arange(nf)[:,None,None]*(nx*2+4)).reshape(-1,4)
        uv=np.zeros((nx*2+4,2)); uv[:nx*2,0]=np.repeat(np.linspace(0,1,nx),2); uv[:nx*2,1]=np.tile([0,1],nx)
        s.nx=nx; MI=np.r_[np.repeat(fc,nx-1),np.full(nf,16)]; s.fo=mkobj('banderitas',np.zeros((nf*(nx*2+4),3)),np.r_[FF,PF],np.tile(uv,(nf,1)),MI,np.ones(len(FF)+nf,bool),['fs_'+c for c in NAMES]+['#e8e0d0'])
    def crowd_update(s,t,E=.6,wave=0.):
        """E: energia 0 (quietos) .. 1.3 (euforia)"""
        Q=s.Q;n=len(Q);nv=s.nv; q=2*pi*t*1.0*s.sp+s.ph*.6; act=np.clip(E*1.5-s.fw*.42,0,1.2)
        jump=np.abs(np.sin(q))*act*.30; rais=np.clip(act*(.75+.25*np.sin(q*1.0+s.ph)),0,1); sway=.05*np.sin(q*.5+s.ph)*(.3+E)
        P=np.broadcast_to(s.V[None],(n,nv,3)).copy(); P[...,2]*=s.h[:,None]; P[...,0]+=sway[:,None]*P[...,2]
        for sg,b in ((-1,s.nh),(1,s.nh+12)):
            sh=np.c_[np.full(n,sg*.21)+sway*1.3,np.zeros(n),1.33*s.h]; a=(-.95+2.35*rais+.35*np.sin(q*2+sg)*act); 
            d1=np.c_[sg*np.cos(a)*.75,np.full(n,-.25),np.sin(a)]; d1/=np.linalg.norm(d1,axis=1)[:,None]; e=sh+d1*.29; a2=a+.55*rais; d2=np.c_[sg*np.cos(a2)*.6,np.full(n,-.22),np.sin(a2)]; d2/=np.linalg.norm(d2,axis=1)[:,None]; h=e+d2*.30
            if sg==1: s.hand=h
            for i,(p,r) in enumerate(((sh,.055),(e,.045),(h,.035))):
                for j,(ox,oy) in enumerate(((-r,-r),(r,-r),(r,r),(-r,r))): P[:,b+i*4+j]=p+np.array([ox*.9,oy,ox*.4])
        P[...,2]+=jump[:,None]
        s._put(s.co,P,Q,slice(None)); 
        k=s.fi; hd=s.hand[k]+np.c_[0*k,0*k,jump[k]]; nf=len(k); nx=s.nx; asp=np.array([ASP[c] for c in NAMES])[s.fc]; H=.36; u=np.linspace(0,1,nx); W_=np.zeros((nf,nx*2+4,3)); sw=.5*np.sin(q[k]*1.0+1)*act[k]
        base=hd+np.c_[sw*.25,0*k,np.full(nf,.30)]
        for i in range(nx):
            for j in (0,1):
                # vista desde el centro: el asta queda a la izquierda del espectador
                x=u[i]*asp*H; W_[:,i*2+j]=base+np.c_[x*1.0,.07*np.sin(t*9+s.ph[k]-u[i]*5)*u[i],np.full(nf,j*H)+.03*np.sin(t*8+s.ph[k]-u[i]*4)*u[i]]
        top=base+[0,0,H+.02]; lo=hd-[0,0,.05]
        for j,(p,o) in enumerate(((lo,-.012),(lo,.012),(top,.012),(top,-.012))): W_[:,nx*2+j]=p+[o,0,0]
        s._put(s.fo,W_,Q,k)
    def _put(s,o,P,Q,k):
        ca,sa=s.ca[k][:,None],s.sa[k][:,None]; ca=-ca*0+np.cos(Q[k,3]-pi/2)[:,None]; sa=np.sin(Q[k,3]-pi/2)[:,None]
        X=P[...,0]*ca-P[...,1]*sa+Q[k,0][:,None]; Y=P[...,0]*sa+P[...,1]*ca+Q[k,1][:,None]; Z=P[...,2]+Q[k,2][:,None]
        o.data.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype(np.float32).ravel()); o.data.update()
    def light(s,c,on): a,b=s.cols[c]; on=bool(on); a.hide_render=not on; b.hide_render=on
class Bandera:
    """tela 3D colgada de barra dorada; marco local con -Y al espectador; origen = centro borde superior"""
    def __init__(s,c,W=3.7,nx=56,bar=True,name='',vert=False):
        s.c=c; s.W=W; s.H=W/ASP[c]; s.nx=nx; s.nz=int(nx/ASP[c]); m=MB(); u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(1,0,s.nz),indexing='ij')
        m.grid(np.stack([u,0*u,v],-1),'fl_'+c); m.uv[-1]=np.stack([u,v],-1).reshape(-1,2); s.o=m.obj('bandera_'+name+c); s.u,s.v=u,1-v; s.b=None
        if bar:
            b=MB(); b.tube([(-W/2-.22,0,.03),(W/2+.22,0,.03)],.055,'oro',10); 
            for x in (-1,1): b.sph(.12,'oro',T(x*(W/2+.26),0,.03),10)
            for x in np.linspace(-W/2+.08,W/2-.08,9): b.tube(np.c_[np.full(12,x),.075*np.cos(np.linspace(0,2*pi,13)[:-1]),.03+.075*np.sin(np.linspace(0,2*pi,13)[:-1])],.012,'oro',5,closed=True)
            s.b=b.obj('barra_'+name+c)
        s.objs=[s.o]+([s.b] if s.b else [])
    def show(s,v):
        for o in s.objs: o.hide_render=not v
    def update(s,M,t,un=1.,amp=1.,wind=1.):
        """un: desplegado 0..1; onda viajera que crece hacia abajo"""
        u,v=s.u,s.v; x=(u-.5)*s.W; k=v**.8; w=amp*(.17*np.sin(u*8.5-t*5.2*wind+v*2.2)+.10*np.sin(u*14+v*4-t*7.3*wind)+.10*np.sin(v*6-t*4.4*wind+u*2))
        y=-(w*k+.10*k*amp*np.sin(t*2.1)); vv=np.minimum(v,un); z=-vv*s.H-.012*np.abs(w)*k
        if un<1: over=np.maximum(v-un,0); y=y-.10*np.sin(over*60)*(over>0)-.08*(over>0)
        x=x*(1-.012*k*amp)+.03*k*np.sin(t*3+v*5)*amp
        P=np.stack([x,y,z],-1); s.o.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); s.o.data.update()
        from mathutils import Matrix
        for o in s.objs: o.matrix_world=Matrix(M.tolist())
def corona():
    m=MB(); m.lathe([(.98,0),(1.04,.02),(1.05,.10),(1.0,.14),(1.0,.42),(1.05,.46),(1.04,.54),(.99,.55)],'oro',64); m.lathe([(.99,.55),(.95,.4),(.95,.1),(.98,0)],'oro',64)
    a=np.linspace(0,2*pi,161)[:-1]; h=.55+.62*np.abs(np.cos(a*4))**1.8; ro=1.0+.16*(h-.55)
    m.grid(np.stack([np.c_[1.0*np.cos(a),1.0*np.sin(a),np.full(160,.54)],np.c_[ro*np.cos(a),ro*np.sin(a),h]],1),'oro',cu=True); m.grid(np.stack([np.c_[ro*np.cos(a),ro*np.sin(a),h],np.c_[(ro-.05)*np.cos(a),(ro-.05)*np.sin(a),h-.01],np.c_[.95*np.cos(a),.95*np.sin(a),np.full(160,.54)]],1),'oro',cu=True)
    m.tube(np.c_[ro*np.cos(a),ro*np.sin(a),h],.022,'oro',6,closed=True)
    for i in range(8):
        t=i*pi/4; m.sph(.085,'#fff6e8',T(1.105*cos(t),1.105*sin(t),1.24),10); m.sph((.05,.10,.12),['#e01830','#1c60e8'][i%2],R('z',degrees(t))@T(1.0,0,.28),10); m.sph((.03,.05,.05),'#ffffff',R('z',degrees(t)+22.5)@T(1.01,0,.28),8); m.sph((.035,.07,.10),'#18a060',R('z',degrees(t))@T(1.04,0,.75),8)
    return m
def isla(c):
    m=MB(); a=np.linspace(0,2*pi,73)[:-1]; rg=np.random.RandomState(len(c)+ord(c[0])); G_=[]
    w=1+.05*np.sin(3*a+1)+.04*np.sin(5*a)+.02*np.sin(11*a)
    top=[(0,.0),(1.6,.0),(2.35,-.01),(2.62,-.04),(2.85,-.14)]; g=[np.c_[r*w*np.cos(a),r*w*np.sin(a),np.full(72,z)] for r,z in top]
    m.grid(np.array(g[:3]),'#5a9a3c' if 0 else 'cesped',cv=True,flip=True,uvs=(3,8)); m.grid(np.array(g[2:]),'sand',cv=True,flip=True,uvs=(1,8))
    pr=[(2.85,-.14),(2.80,-.5),(2.35,-1.1),(1.7,-1.9),(1.05,-2.7),(.45,-3.5),(.05,-4.1)]; q=[]
    for r,z in pr:
        z=z*.62; ww=w*(1+.10*np.sin(a*9+z*5)+.08*np.sin(a*17+z*9)); q.append(np.c_[r*ww*np.cos(a),r*ww*np.sin(a),np.full(72,z)+(.12*np.sin(a*13+z*3) if z<-.2 else 0)])
    m.grid(np.array(q),'stone',cv=True,flip=True,uvs=(4,6))
    m.tube(np.c_[2.66*w*np.cos(a),2.66*w*np.sin(a),np.full(72,-.02)],.05,'oro',6,closed=True)
    for x,y,h,b in ((-2.05,1.25,3.0,-.5),(2.10,1.15,2.7,.5)):   # palmeras
        k=np.linspace(0,1,14); p=np.c_[x+b*k**2,y+0*k,h*k]; m.tube(p,.10-.045*k+.012*np.sin(k*60),'woodD',9,uvs=(6,1)); t0=p[-1]
        for i in range(9):
            t=i*.698+.2; kk=np.linspace(0,1,10); L=1.15; ax=np.c_[L*kk*cos(t),L*kk*sin(t),.42*np.sin(kk*2.0)-.55*kk**2]+t0; n_=np.array([-sin(t),cos(t),0]); wd=.17*np.sin(np.clip(kk*.95+.05,0,1)*pi)**.7
            m.grid(np.stack([ax+n_*wd[:,None]-[0,0,.07],ax,ax-n_*wd[:,None]-[0,0,.07]],1),'palma',uvs=(4,1))
        for i in range(4): m.sph(.085,'#6a4020',T(*(t0+[.11*cos(i*1.57),.11*sin(i*1.57),-.10])),8)
    # marco de la bandera
    for x in (-2.0,2.0): m.tube([(x,1.9,0),(x,1.9,4.72)],.07,'oro',10); m.sph(.13,'oro',T(x,1.9,4.8),10)
    m.tube([(-2.0,1.9,4.65),(2.0,1.9,4.65)],.05,'oro',10); return m
def marcador():
    m=MB(); m.box(2.7,.26,1.25,'#1a2452',b=.08); 
    for z in (-.60,.60): m.box(2.8,.34,.12,'oro',T(0,0,z),b=.04)
    for x in (-1.36,1.36): m.box(.12,.34,1.3,'oro',T(x,0,0),b=.04); m.sph(.13,'oro',T(x,0,.72),10)
    a=np.linspace(0,2*pi,49)[:-1]
    for x in (-.80,.80): m.tube(np.c_[x+.26*np.cos(a),np.full(48,-.17),.36*np.sin(a)],.085,'oro',10,closed=True)
    m.box(.42,.12,.13,'oro',T(0,-.17,0),b=.04); return m
class Mapa:
    """America Latina extruida; 1 unidad = 1 grado"""
    ISO={'214':'do','630':'pr','152':'cl','604':'pe','170':'co','862':'ve','032':'ar','858':'uy','484':'mx','320':'gt','222':'sv','340':'hn','188':'cr','558':'ni','192':'cu','591':'pa'}
    def __init__(s,COL):
        import mapbox_earcut as ec
        d=json.load(open('/tmp/w/npm/package/countries-50m.json')); tr=d['transform']; arcs=[]
        for a in d['arcs']: p=np.cumsum(np.array(a),0)*tr['scale']+tr['translate']; arcs.append(p)
        def ring(r):
            o=[]
            for i in r: q=arcs[i] if i>=0 else arcs[~i][::-1]; o.extend((q if not o else q[1:]).tolist())
            return np.array(o)
        oth={'076','068','218','600','328','740','332','388','084','840','124','780','044','254'}; s.o={}; s.on={}; s.cen={}
        for g in d['objects']['countries']['geometries']:
            i=str(g.get('id','')); 
            if i not in s.ISO and i not in oth: continue
            polys=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]; m=[MB(),MB()]; best=0
            c=s.ISO.get(i)
            for P in polys:
                r=ring(P[0])[:-1]; 
                if i in('840','124') and r[:,1].max()>50: r=r[(r[:,1]<50)]
                if len(r)<4 or r[:,0].min()<-125: continue
                x=(r[:,0]+75)*1.0; y=r[:,1]*1.04; r2=np.c_[x,y]; ar=abs(np.sum(x*np.roll(y,-1)-y*np.roll(x,-1)))/2
                if ar<.02: continue
                if ar>best: best=ar; s.cen[c or i]=r2.mean(0)
                t=ec.triangulate_float64(r2,np.array([len(r2)],dtype=np.uint32)).reshape(-1,3)
                if np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))<0: r2=r2[::-1]; t=len(r2)-1-t
                a_,b_,c_=r2[t[:,0]],r2[t[:,1]],r2[t[:,2]]; cr=(b_[:,0]-a_[:,0])*(c_[:,1]-a_[:,1])-(b_[:,1]-a_[:,1])*(c_[:,0]-a_[:,0]); t=np.where(cr[:,None]<0,t[:,::-1],t)
                for k,(h,top,side,line) in enumerate(((.42,'tierra','#26324e','#5a6a94'),(.95,'on_'+(c or 'x'),'on_'+(c or 'x'),'#ffe9a8'))):
                    if k and not c: continue
                    n=len(r2); m[k].add(np.c_[r2,np.full(n,h)],np.c_[t,np.full(len(t),-1)],top,r2/12,False); m[k].grid(np.stack([np.c_[r2,np.full(n,-.3)],np.c_[r2,np.full(n,h)]],1),side,cu=True,smooth=False); m[k].tube(np.c_[r2,np.full(n,h)],.045 if ar>1 else .03,line,4,closed=True)
            if c: defmat('on_'+c,COL[c][0])
            if m[0].n: s.o[c or i]=m[0].obj('mapa_'+(c or i))
            if m[1].n: s.on[c]=m[1].obj('mapaon_'+c)
        # mar
        n=260; s.n=n; k=np.linspace(-1,1,n); k=np.sign(k)*np.abs(k)**1.9; X,Y=np.meshgrid(k*70,k*70,indexing='ij'); s.X,s.Y=X,Y; m=MB(); m.grid(np.stack([X,Y,0*X],-1),'mar'); s.sea=m.obj('mar')
    def sea_up(s,cx,cy,t):
        X,Y=s.X+cx,s.Y+cy; z=0
        for a,b,w,h in ((.9,.5,1.3,.10),(-.6,1.1,1.6,.08),(1.9,-1.2,2.4,.045),(2.8,2.2,3.0,.030),(-3.9,1.7,3.6,.020),(5.5,4.0,4.4,.012)): z=z+h*np.sin(a*X+b*Y+w*t)
        s.H=z; s.sea.data.vertices.foreach_set('co',np.stack([X,Y,z-.12],-1).astype(np.float32).ravel()); s.sea.data.update()
def more_tex():
    defmat('luz','#fff0c8')
    put('cesped',mix('#4c8c34','#8cc050',noise(512,50,3)),.9); put('palma',mix('#2c7a34','#6cb048',np.abs(np.sin(np.linspace(0,40,256)))[:,None]*np.ones((256,256))),.6); put('tierra',mix('#36466e','#5a6c98',noise(512,20,2)),.8); defmat('mar','#1c4a8c',rough=.15)
