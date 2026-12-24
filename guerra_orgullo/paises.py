from person import *
from dance import *
import props as PR
ORD=['do','pr','cl','pe','co','ve','ar','uy','mx','gt','sv','hn','cr','ni','cu','pa']
NOM=dict(do='REPÚBLICA DOMINICANA',pr='PUERTO RICO',cl='CHILE',pe='PERÚ',co='COLOMBIA',ve='VENEZUELA',ar='ARGENTINA',uy='URUGUAY',mx='MÉXICO',gt='GUATEMALA',sv='EL SALVADOR',hn='HONDURAS',cr='COSTA RICA',ni='NICARAGUA',cu='CUBA',pa='PANAMÁ')
COL=dict(do=('#1c4fb0','#e0182c'),pr=('#2060ff','#f01818'),cl=('#1850c0','#e82c20'),pe=('#e81428','#ffffff'),co=('#ffd000','#1c50c8'),ve=('#ffd000','#d81830'),ar=('#78b4f0','#ffe08a'),uy=('#2c60d8','#ffe08a'),mx=('#109050','#e01830'),gt=('#5ab0f0','#ffffff'),sv=('#1c60d8','#ffffff'),hn=('#18c0f0','#ffffff'),cr=('#1c30c0','#e83020'),ni=('#2080f0','#ffffff'),cu=('#1c40c0','#e02020'),pa=('#e01820','#2050b0'))
# ---------- accesorios
def topz(p): return p.B.P[grp('body'),2].max()
def ahat(kind,c,b='#17100c',tilt=-6,up=0.,s=1.07):
    def f(p): h=p.B.head['head']; p.rigid_at=0; m=MB(); m.join(PR.hat(kind,c,b),T(0,h[1]+.022,topz(p)-.062+up)@R('x',tilt)@S(1.0*s)); p.rigid(m,'head')
    return f
def belt(z=.10,h=.05,mat='#c8102e',off=.026,tail=None):
    def f(p):
        B=p.B; zz=B.head['pelvis'][2]+z; q=B.P[grp('helper-tights')&(abs(B.P[:,2]-zz)<.025)&(TW['arm']+TW['hand']<.1)]; rx=abs(q[:,0]).max()+off; y0,y1=q[:,1].min()-off,q[:,1].max()+off
        a=np.linspace(0,2*pi,49)[:-1]; m=MB(); m.grid(np.stack([np.stack([rx*np.cos(a),(y0+y1)/2+(y1-y0)/2*np.sin(a),np.full(48,zz+k)],-1) for k in (-h/2,-h/4,h/4,h/2)],1),mat,cu=True)
        if tail: 
            for sg in (0,.03): m.box(.055,.012,.34,mat,T(tail*rx*.86+sg,(y0)*.86-.035-sg*.3,zz-.16)@R('y',6*sg/.03))
            m.sph((.035,.025,.03),mat,T(tail*rx*.86,y0*.86-.045,zz))
        p.near(m)
    return f
def neck(mat='#c8102e',knot=True,r=.066,drop=.0):
    def f(p):
        n=p.B.head['neck_01']; m=MB(); a=np.linspace(0,2*pi,33)[:-1]; m.tube(np.c_[(r+.006)*np.cos(a),n[1]+.004+(r)*np.sin(a),n[2]+.018+.018*np.sin(a)],.017,mat,8,closed=True)
        if knot: y=n[1]-r-.012; m.prism([(-.05,0),(.05,0),(0,-.13)],.01,mat,T(0,y-.012,n[2]-.002)@R('x',68)); m.sph((.02,.016,.018),mat,T(0,y-.006,n[2]-.004))
        p.near(m)
    return f
def flores(cs,k=5,r=.022,side=1,back=False):
    def f(p):
        h=p.B.head['head']; m=MB(); z=topz(p)
        for i in range(k):
            t=(i/(max(k-1,1))-.5)
            c=(side*(.078-.01*abs(t)),h[1]+.0+.05*t,z-.085+.05*(1-4*t*t)) if side else (.085*sin(t*2.7),h[1]+.015,z-.10+.115*cos(t*2.7))
            for j in range(6): m.sph((r*.62,)*3,cs[i%len(cs)],T(*c)@R('z',0)@T(r*.8*cos(j*1.05)*(0.4 if side else 1),r*.8*cos(j*1.05)*(1 if side else .3),r*.8*sin(j*1.05)),6)
            m.sph(r*.5,'#ffd24a',T(c[0]+(side*.012 if side else 0),c[1]-.012*(side==0),c[2]),6)
        p.rigid(m,'head')
    return f
def panuelo(c,c2=None):   # tocado de tela
    def f(p):
        h=p.B.head['head']; z=topz(p); m=MB(); a=np.linspace(0,2*pi,49)[:-1]; G=[]
        for k in np.linspace(0,1,12): b=k*1.45; G.append(np.stack([.098*np.cos(b)*np.cos(a),.112*np.cos(b)*np.sin(a),.115*np.sin(b)+.012*np.sin(a*2+k*9)*k-.034*np.sin(a)*(1-k)],-1))
        m.grid(np.array(G),c,cv=True,M=T(0,h[1]+.030,z-.088),flip=True); m.tube(np.c_[.10*np.cos(a),.114*np.sin(a),-.034*np.sin(a)+.006*np.sin(3*a)],.015,c2 or c,8,closed=True,M=T(0,h[1]+.030,z-.080)); m.sph((.05,.035,.04),c2 or c,T(.05,h[1]-.055,z-.03)); p.rigid(m,'head')
    return f
def aretes(c='oro',r=.016,L=.03):
    def f(p):
        m=MB(); h=p.B.head['head']; a=np.linspace(0,2*pi,17)[:-1]
        for sg in (1,-1): m.tube(np.c_[0*a+sg*.078,h[1]+.022+r*np.cos(a),h[2]+.018-L+r*np.sin(a)],.0035,c,5,closed=True)
        p.rigid(m,'head')
    return f
def collar(c='oro',n=2):
    def f(p):
        m=MB(); k=p.B.head['neck_01']; a=np.linspace(0,2*pi,41)[:-1]
        for i in range(n): m.tube(np.c_[(.070+.018*i)*np.cos(a),k[1]+.0+(.072+.022*i)*np.sin(a)-.008*i,k[2]-.012-.022*i+(.030+.022*i)*np.sin(a)],.006,c,6,closed=True)
        p.near(m)
    return f
def ruf(z0,z1,mat,rx=.185,ry=.115,out=.06,**k):
    return lambda p: p.ruffle(p.B.head['neck_01'][2]+z0,p.B.head['neck_01'][2]+z1,rx,ry,mat,out,yo=.0,**k)
def manta(mat,z0=-.01,z1=-.40,rx=.085,ry=.085,out=.27,n=8,folds=6,amp=.012):
    def f(p):
        p.ruffle(p.B.head['neck_01'][2]+z0,p.B.head['neck_01'][2]+z1,rx,ry,mat,out,yo=.01,folds=folds,amp=amp,nh=n); w=p.wt[-1]; k=.72
        a=w[:,[BI[b] for b in BN if b.startswith(('upperarm','lowerarm','hand'))]].sum(1,keepdims=True)*k; w=w*1.
        for b in BN:
            if b.startswith(('upperarm','lowerarm','hand')): w[:,BI[b]]*=1-k
        w[:,BI['spine_03']]+=a[:,0]; p.wt[-1]=w
    return f
def tembleques(p):
    h=p.B.head['head']; z=topz(p); m=MB(); rg=np.random.RandomState(2)
    for i in range(54):
        t=rg.uniform(-1.9,1.9); e=rg.uniform(.12,1.35); d=np.array([sin(t)*cos(e),cos(t)*cos(e)*.8-.02,sin(e)]); b=np.array([0,h[1]+.03,z-.095]); q=b+d*[.10,.11,.11]; r=q+d*rg.uniform(.02,.07); m.tube([q,r],.0018,'#f0ead8',4,caps=False)
        c=['#ffffff','#fff4d8','#ffffff','#f6d36a'][i%4]
        for j in range(5): m.sph(.0088,c,T(*(r+np.array([.012*cos(j*1.257),0,.012*sin(j*1.257)]))),5)
        m.sph(.006,'oro',T(*r),5)
    p.rigid(m,'head')
def peinetas(p):
    h=p.B.head['head']; m=MB(); 
    for sg in (1,-1): m.prism(PR.circ(.035,20),.008,'oro',T(sg*.09,h[1]+.0,h[2]+.075)@R('y',90)@T(0,0,-.004))
    p.rigid(m,'head')
def mascara(p):
    B=p.B; P=B.P; ez=P[grp('helper-l-eye')].mean(0); H=topz(p)-ez[2]; d=np.minimum(np.minimum(P[:,2]-(ez[2]-.092),ez[2]+.066-P[:,2]),(ez[1]+.075)-P[:,1])
    d[TW['head']<.5]=-1; f=F0[grp('body')[F0[:,0]]]; va,vb,vt,g=clip(f,d); Q=P+B.N*.011; Q[:,1]-=.002; p.mb.add(Q[va]*(1-vt)+Q[vb]*vt,g,'#f0b496',None,True); p.wt.append(W[va]*(1-vt)+W[vb]*vt); m=MB()
    for sg in (1,-1):
        m.sph((.017,.010,.013),'#ffffff',T(sg*ez[0],ez[1]-.026,ez[2])); m.sph((.0085,.006,.0085),'#1c50b0',T(sg*ez[0],ez[1]-.034,ez[2])); m.tube([(sg*(ez[0]-.018),ez[1]-.034,ez[2]+.024),(sg*ez[0],ez[1]-.036,ez[2]+.033),(sg*(ez[0]+.022),ez[1]-.022,ez[2]+.022)],.0045,'#5a3416',6)
        m.sph((.015,.006,.013),'#e8604a',T(sg*.040,ez[1]-.030,ez[2]-.034)); m.tube([(0,ez[1]-.052,ez[2]-.047),(sg*.020,ez[1]-.048,ez[2]-.049),(sg*.040,ez[1]-.034,ez[2]-.040),(sg*.050,ez[1]-.026,ez[2]-.030)],[.007,.008,.006,.002],'#5a3416',7)
    m.sph((.020,.007,.007),'#c8202c',T(0,ez[1]-.044,ez[2]-.062)); p.rigid(m,'head')
def hat_nica(p):
    h=p.B.head['head']; z=topz(p); m=MB(); m.join(PR.hat('chupalla','#f4ead0','#c8102e'),T(0,h[1]+.02,z-.065)@R('x',-6)); cs=['#e02a3c','#f6c21c','#1c8ae0','#1ea05a','#ffffff','#e85a9a']
    for i in range(13): t=(i-6)/6*1.25; b=np.linspace(0,1,9); c=cs[i%6]; q=np.c_[(.09+.30*b)*np.sin(t),.06-.05*b+.05*b*b,.04+(.09+.30*b)*np.cos(t)*1.0-.05*b*b]; m.tube(q,.026*np.sin(pi*np.clip(b*.85+.12,0,1)),c,8,M=T(0,h[1]+.02,z-.03),flat=.3)
    for i in range(16): m.sph(.017,cs[i%6],T(.21*cos(i*.3927),h[1]+.02+.21*sin(i*.3927),z-.062),6)
    for i in range(10): t=pi*.15+i*pi*.7/9; m.tube([(.20*cos(t),h[1]+.02+.20*sin(t),z-.06),(.21*cos(t),h[1]+.04+.21*sin(t),z-.40)],[.008,.006],cs[i%6],5)
    p.rigid(m,'head')
def botones(c='plata',n=6,x=0.0,z0=-.08,z1=-.42,r=.008,y=-.028):
    def f(p):
        m=MB()
        for i in range(n):
            z=p.B.head['neck_01'][2]+z0+(z1-z0)*i/(n-1)
            for sx in ((x,-x) if x else (0,)): j=p.surf(np.array([sx,-.2,z])); m.sph(r,c,T(sx,p.B.P[j,1]+y,z),6)
        p.near(m)
    return f
def mono(c='#c8102e'):   # corbatin charro
    def f(p):
        n=p.B.head['neck_01']; m=MB(); y=n[1]-.095
        for sg in (1,-1): m.sph((.045,.012,.028),c,T(sg*.042,y,n[2]-.03)@R('y',sg*18)); m.box(.032,.008,.12,c,T(sg*.022,y+.004,n[2]-.10)@R('y',-sg*12))
        m.sph((.014,.014,.014),'oro',T(0,y-.006,n[2]-.03)); p.near(m)
    return f
def inst(fn,M,bone='spine_03',**k):
    def f(p): m=MB(); m.join(fn(**k),M(p) if callable(M) else M); p.rigid(m,bone)
    return f
def A(*fs):
    def g(p):
        for f in fs: f(p)
    return g
WHITE='#f6f3ea'
def shirt(c=WHITE,sl=1.9,off=.016,bot=-.04): return (c,off,sl,.012,bot)
def pants(c,off=.02,fl=.022,ln=.045): return (c,off,ln,fl)
SK=dict(a='#c08a64',b='#a87048',c='#8c5a38',d='#6e432a',e='#4e2f20',f='#d6a07c')
class Hanky:
    def __init__(s,per,q,c='#ffffff',n=12,L=.30):
        s.p=per;s.q=q;s.n=n;s.L=L; m=MB(); m.grid(np.zeros((n,n,3)),c); s.obj=m.obj(per.name+'_panuelo')
    def update(s,fn,t):
        n=s.n; H=[]; ks=np.linspace(0,1,6)
        for k in ks: H.append(np.asarray(fn(t-.22*k)['hand_'+s.q],float))
        H=np.array(H); u,v=np.meshgrid(np.linspace(-1,1,n),np.linspace(0,1,n),indexing='ij'); hh=v.ravel(); P=np.stack([np.interp(hh,ks,H[:,i]) for i in range(3)],-1).reshape(n,n,3)
        now=s.p.X['hand_'+s.q]+s.p.Rb['hand_'+s.q]@(s.p.B.head['middle_01_'+s.q]-s.p.B.head['hand_'+s.q])*1.05; P=P+(now-H[0]); w=.15*np.sqrt(v)
        ya=t*3.; P[...,0]+=u*w*cos(ya)+.03*np.sin(u*4+t*9)*v; P[...,1]+=u*w*sin(ya)+.035*np.cos(u*5+v*4+t*8)*v; P[...,2]+=-s.L*v+.05*np.abs(u)*v+.02*np.sin(t*10+u*3)*v
        s.obj.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); s.obj.data.update()
class Pais:
    """arma bailarines y elementos; coordenadas locales: camara en -Y, columna en +Y"""
    def __init__(s,c,M=np.eye(4),lite=False):
        s.c=c; s.M=M; s.people=[]; s.extra=[]; s.props=[]; getattr(s,'_'+c)(); s.objs=[o for p,_ in s.people for o in p.objs]+[h.obj for h,_ in s.extra]+[p['o'] for p in s.props]
        from mathutils import Matrix
        s.setM(M)
    def setM(s,M):
        from mathutils import Matrix
        s.M=M
        for p,_ in s.people:
            for o in p.objs: o.matrix_world=Matrix(M.tolist())
        for h,_ in s.extra: h.obj.matrix_world=Matrix(M.tolist())
    def show(s,v):
        for o in s.objs: o.hide_render=not v
    def P(s,fn,name=None,**k): p=Person(s.c+'_'+(name or str(len(s.people))),**k); s.people.append((p,fn)); return p
    def H(s,per,fn,q,c='#ffffff'): s.extra.append((Hanky(per,q,c),fn))
    def O(s,mb,x,y,z,sc=1.,rz=0,rx=0,ry=0,at=0.,fl=.02,spin=0,name=None,ped=0,wheel=None,food=False,sway=2.5):
        """elemento gigante: at = retraso de aparicion"""
        if ped:
            pm=MB(); pm.lathe([(0,0),(.36,0),(.36,.07),(.29,.10),(.27,.14),(.27,ped-.14),(.30,ped-.10),(.38,ped-.05),(.38,ped),(0,ped)],'marble',36,uvs=(2,1)); pm.tube(np.c_[PR.circ(.365,36),np.full(36,ped-.055)],.018,'oro',6,closed=True)
            o=pm.obj(s.c+'_ped'); s.props.append(dict(o=o,x=x,y=y,z=0,sc=1.,rz=0,rx=0,ry=0,at=at-.05,fl=0,spin=0,wheel=None,food=False,sway=0))
        if food and rx: z=z+sin(radians(rx))*sc*(1.0 if ped else .5)*(max(abs(np.concatenate(mb.v)[:,1]).max(),.3))
        o=mb.obj(f'{s.c}_e{len(s.props)}'); s.props.append(dict(o=o,x=x,y=y,z=z+ped,sc=sc,rz=rz,rx=rx,ry=ry,at=at,fl=fl,spin=spin,wheel=wheel,food=food,sway=sway))
    def foods(s): return [(s.M@np.array([p['x'],p['y'],p['z']+.25*p['sc'],1]))[:3] for p in s.props if p['food']]
    def update(s,t,te):
        """t: reloj musical; te: segundos desde la entrada"""
        from mathutils import Matrix
        for p,fn in s.people: p.update(fn,t)
        for h,fn in s.extra: h.update(fn,t)
        for i,q in enumerate(s.props):
            k=back((te-q['at'])/.42) if te<9 else 1.; k=max(k,.0005); b=sin(t*2*pi/1.0+i)*q['fl']
            m=s.M@T(q['x'],q['y'],q['z']+b)@R('z',q['rz']+q['sway']*sin(t*2.2+i*1.7)+q['spin']*t)@R('x',q['rx'])@R('y',q['ry']+(q['wheel']*t if q['wheel'] else 0))@S(q['sc']*k); q['o'].matrix_world=Matrix(m.tolist())
    # ================= PAISES
    def _do(s):
        d=Closed(lambda t:28*sin(t*1.25)+4,BEAT/1.0,.26,12,center=lambda t:(.12+.07*sin(t*1.3),0),cam=22,hold_z=1.24,hold_y=.54)
        s.P(d.pose(-1),'ella',skin=SK['c'],hair='bun',top=(WHITE,.012,.30,-.055,.10),skirt=dict(r=.50,length=.90,folds=16,bands=[(0,.60,'#1746a8'),(.60,.64,'#ffffff'),(.64,.80,'#c8102e'),(.80,.84,'#ffffff'),(.84,1,'#1746a8')],ruf=.012),shoe=WHITE,acc=A(ruf(-.065,-.17,'#ffffff'),flores(['#c8102e','#ffffff'],3),aretes(),collar('#c8102e',1)))
        s.P(d.pose(1),'el',g='male',skin=SK['d'],hair='short',top=shirt('#f8f6ee'),bottom=pants('#1a3a86'),lip='#8a4a40',acc=A(ahat('panama','#f3e6c0','#1746a8'),neck('#c8102e'),belt(.105,.05,'#2a1810',.024)))
        s.O(PR.mangu(),-0.91,-2.15,.0,.62,8,rx=36,ped=.22,at=.35,food=True,sway=3); s.O(PR.tambora(),1.12,-.70,.62,.92,-18,at=.12); s.O(PR.guira(),-1.18,.15,.35,1.25,0,rx=-6,ry=-8,at=.05); s.O(PR.acordeon(),1.05,.55,1.75,1.05,-14,rx=6,at=.25,fl=.05)
    def _pr(s):
        f=skirt_dance(lambda t:(.02+.10*sin(t*1.5),-.15,22*sin(t*1.9)),BEAT/2,9,.34,1.12,.66,fr=2.0,lift=.05)
        s.P(f,'ella',skin=SK['d'],hair='bun',top=('#ffffff',.012,.35,-.05,.10),skirt=dict(r=.62,length=.93,folds=18,amp=.04,bands=[(0,.42,'#ffffff'),(.42,.46,'#e01020'),(.46,.70,'#ffffff'),(.70,.74,'#2060ff'),(.74,.93,'#ffffff'),(.93,1,'#e01020')],ruf=.02,hold=dict(l=(90,.80),r=(270,.80))),shoe=WHITE,acc=A(ruf(-.06,-.18,'#ffffff',out=.075),panuelo('#e01020','#ffffff'),aretes('oro',.022),collar('#e01020',2)))
        dr=drummer(lambda t:(1.02,.75,-22),.86,0,-.40,2,0,.12); s.P(dr,'tambor',g='male',race='african',skin=SK['e'],hair='short',top=shirt('#ffffff'),bottom=pants('#ffffff'),lip='#7a4038',acc=A(ahat('pava','#ecd9a4','#e01020'),belt(.105,.06,'#e01020')))
        s.O(PR.tambor(.33,.84,'woodL',.25,None,'cuero',.05,'acero',8,((.12,'#2a2a30'),(.5,'#2a2a30'),(.86,'#2a2a30'))),.86,.33,0,1.,at=.05,fl=0,sway=0); s.O(PR.tambor(.33,.84,'woodL',.25,None,'cuero',.05,'acero',8,((.12,'#e01020'),(.5,'#ffffff'),(.86,'#2060ff'))),-1.10,.35,0,1.15,at=.12,fl=0,sway=0)
        s.O(PR.pilon(),-0.88,-2.15,0,.66,6,rx=14,ped=.22,at=.35,food=True); s.O(PR.pandero(.30,'#e01020'),1.10,-.95,.75,1.0,0,rx=62,ry=10,at=.18,fl=.05); s.O(PR.pandero(.24,'#2060ff'),1.02,-.60,1.42,1.0,0,rx=70,ry=-14,at=.24,fl=.05); s.O(PR.pandero(.20,'#ffffff'),-1.05,.10,1.62,1.0,0,rx=66,ry=16,at=.28,fl=.05)
    def _cl(s):
        def path(sg):
            def f(t): a=(42*sin(t*1.15)+(0 if sg>0 else 180))+0; r=.50; x,y=r*cos(radians(a)),r*.65*sin(radians(a)); return .02+x,y-.1,(-90+30 if sg>0 else 90-30)+a%360*0+(18*sin(t*1.15))
            return f
        a=hanky(path(-1),BEAT/2,'r','skirt'); b=hanky(path(1),BEAT/2,'r','back',3,1.2,1.76)
        w=s.P(a,'ella',skin=SK['f'],hair='braids',hairc='#24140c',top=('floralB',.013,.55,-.03,.10),skirt=dict(r=.44,length=.74,folds=15,bands=[(0,.80,'floralB'),(.80,.86,'#c8102e'),(.86,1,'#ffffff')],ruf=.015,hold=dict(l=(90,.85)),uvs=(5,1)),shoe='#1c1412',acc=A(belt(.13,.05,'#c8102e',.02,.8),flores(['#c8102e'],2)))
        m=s.P(b,'el',g='male',skin=SK['a'],hair='short',hairc='#24140c',top=shirt('#f4f2ea'),bottom=pants('#1c1c24'),shoe='#120e0c',acc=A(manta('chamanto',.0,-.36,out=.25),ahat('chupalla','#e8d49a','#17100c'),belt(.09,.07,'#c8102e',.028)))
        s.H(w,a,'r'); s.H(m,b,'r')
        s.O(PR.empanadas(),-0.83,-2.15,.02,.46,6,rx=30,ped=.22,at=.35,food=True); s.O(PR.guitar(1.25),1.16,-.15,.12,1.45,-12,ry=9,at=.1); s.O(PR.pandero(.26,'#1850c0'),-1.12,.35,1.35,1.,0,rx=66,at=.2,fl=.05)
    def _pe(s):
        def path(sg):
            def f(t): a=36*sin(t*1.2)+(180 if sg<0 else 0); return .02+.48*cos(radians(a)),-.1+.36*sin(radians(a)),(-62 if sg>0 else 62)+20*sin(t*1.2)
            return f
        a=hanky(path(-1),BEAT,'r','skirt',7,0,1.74); b=hanky(path(1),BEAT,'r','back',4,.8,1.80,.06)
        w=s.P(a,'ella',skin=SK['b'],hair='bun',top=('#ffffff',.012,.45,-.05,.10),shoe=None,skirt=dict(r=.60,length=.90,folds=18,amp=.035,bands=[(0,.30,'#ffffff'),(.30,.34,'#c8102e'),(.34,.62,'#ffffff'),(.62,.66,'#c8102e'),(.66,1,'floralR')],ruf=.02,hold=dict(l=(90,.82)),uvs=(5,1)),acc=A(ruf(-.055,-.15,'#ffffff'),flores(['#c8102e','#ffffff'],4),aretes('oro',.02),collar('oro',2)))
        m=s.P(b,'el',g='male',skin=SK['b'],hair='short',top=shirt('#ffffff'),bottom=pants('#ffffff'),shoe='#1c1412',acc=A(ahat('chupalla','#f0dfae','#17100c'),belt(.10,.08,'#c8102e',.026,.8),neck('#c8102e')))
        s.H(w,a,'r'); s.H(m,b,'r')
        s.O(PR.ceviche(),-0.88,-2.15,0,.60,0,rx=36,ped=.22,at=.35,food=True); s.O(PR.cajon(),1.02,-.70,.12,1.35,-24,at=.08,fl=0); s.O(PR.guitar(1.2),-1.18,.45,.35,1.35,8,ry=-10,at=.16)
    def _co(s):
        f=skirt_dance(lambda t:(-.42+.08*sin(t*1.1),-.15+.06*cos(t*1.1),30+22*sin(t*1.1)),BEAT,10,.24,1.12,.62,alt=False,fr=.5,lift=.03)
        g=hanky(lambda t:(.52+.06*sin(t*1.1),.02,-38+16*sin(t*1.1)),BEAT,'l','back',7,.6,1.72,.04,.5)
        s.P(f,'ella',skin=SK['c'],hair='bun',top=('#ffffff',.012,.35,-.055,.10),shoe=None,skirt=dict(r=.66,length=.93,folds=18,amp=.04,bands=[(0,.52,'madras'),(.52,.56,'#ffffff'),(.56,.70,'#ffd000'),(.70,.84,'#1c50c8'),(.84,1,'#d01830')],ruf=.02,hold=dict(l=(90,.82),r=(270,.82)),uvs=(5,1)),acc=A(ruf(-.06,-.19,'#ffffff',out=.08),flores(['#d01830','#ffd000','#ffffff'],5),aretes('oro',.022),collar('#ffd000',2)))
        s.P(g,'el',g='male',skin=SK['d'],hair='short',top=shirt('#ffffff'),bottom=pants('#ffffff'),lip='#8a4a40',acc=A(ahat('pava','vueltiao'),neck('#d01830'),belt(.10,.05,'#d01830',.026,.7)))
        s.O(PR.vueltiao(1.0),-0.86,-2.15,.05,.88,0,rx=30,ped=.22,at=.35,food=True); s.O(PR.tambor(.28,.80,'woodR',.17,pegs=8),1.12,-.55,.05,1.30,0,at=.08,fl=0); s.O(PR.tambor(.20,.45,'woodR',.13,pegs=7),.80,-1.05,.05,1.2,0,at=.14,fl=0); s.O(PR.gaita(),1.18,.55,.75,1.25,0,ry=6,at=.2)
    def _ve(s):
        d=Closed(lambda t:34*sin(t*1.5),BEAT/2,.36,6,center=lambda t:(-.08+.10*sin(t*1.6),-.1),both=True,cam=28,lift=.07,dz=-.03)
        s.P(d.pose(-1),'ella',skin=SK['b'],hair='long',hairc='#1c100a',top=('#ffffff',.012,.30,-.055,.10),skirt=dict(r=.58,length=.86,folds=16,amp=.035,bands=[(0,.62,'floralY'),(.62,.68,'#ffffff'),(.68,.84,'#1c40b0'),(.84,1,'#d01830')],ruf=.018,uvs=(5,1)),shoe='#f0e4c8',acc=A(ruf(-.06,-.19,'floralY',out=.07),flores(['#d01830','#ffd000'],3)))
        s.P(d.pose(1),'el',g='male',skin=SK['c'],hair='short',top=('#f4f0e0',.017,1.9,.02,-.10),bottom=pants('#f4f0e0'),shoe='#2a1810',lip='#8a4a40',acc=A(ahat('llanero','#d8c090','#2a1810'),botones('oro',5,0,-.05,-.36)))
        s.O(PR.arpa(),1.02,.15,.0,1.30,-10,at=.06,fl=0,sway=1); s.O(PR.guitar(.95,'woodL','woodR',4,(.17,.13,.21),.08,.045,.04,'c'),-1.10,-.45,.62,1.35,14,ry=-14,at=.16,fl=.04); s.O(PR.maracas(),-.62,-1.55,.62,1.05,0,rx=-6,at=.28,fl=.05)
    def _ar(s):
        d=Closed(lambda t:-22+30*sin(t*.9),BEAT*1.0,.235,5,hold_z=1.27,hold_y=.60,center=lambda t:(.04+.14*sin(t*.9),-.05),cam=8,lift=.04,twist=13,lean=1,w=.055,bob=.004,dz=-.03)
        def ella(t,f=d.pose(-1)):
            p=f(t); u=(t%4)/4; k=max(0,sin(pi*min(max((u-.45)/.4,0),1)))
            if k>0: p['foot_l']=np.asarray(p['foot_l'])+np.array([-.16*k,.10*k,.40*k]); p['fpitch_l']=60*k
            p['spine']=(np.array(p['spine'])+[-6,0,0]); p['head']=(-6,0,14); return p
        s.P(ella,'ella',skin=SK['f'],hair='bun',hairc='#1c100c',lip='#c01020',top=('#b0101e',.010,.04,-.09,.10),skirt=dict(r=.30,length=.78,folds=9,amp=.02,mat='#b0101e',bands=[(0,1,'#b0101e')],ruf=.006),shoe='#b0101e',acc=A(flores(['#e01828'],1,.03),aretes('oro',.012)))
        s.P(d.pose(1),'el',g='male',skin=SK['a'],hair='short',hairc='#17100c',top=shirt('#f4f2ea'),bottom=pants('#17171e'),shoe='#0c0c10',extra=[dict(mat='#17171e',off=.026,sl=1.82,neck=-.005,bot=-.13,open=.035,spread=2.2)],acc=A(ahat('fedora','#1c1c24','#b0101e',-4),mono('#101014')))
        s.O(PR.parrilla(),-0.77,-2.15,.0,.43,10,rx=20,ped=.22,at=.35,food=True,fl=0); s.O(PR.acordeon(True),1.02,-.45,1.02,1.30,-16,rx=10,ry=-6,at=.1,fl=.05); s.O(PR.guitar(1.2,'woodR'),-1.15,.45,.40,1.30,8,ry=-10,at=.2)
    def _uy(s):
        cs=[('#2c60d8','#ffffff','#ffd24a'),('#c8102e','#ffd24a','#ffffff'),('#ffd24a','#2c60d8','#c8102e')]
        for i,(x,y,r,h) in enumerate(((-.72,.10,.155,.62),(0,-.35,.175,.66),(.72,.10,.215,.70))):
            c=cs[i]
            def drum(p,c=c,r=r,h=h):
                m=MB(); m.join(PR.tambor(r,h,c[0],r*.62,None,'cuero',.05,'acero',8,((.18,c[1]),(.36,c[2]),(.62,c[1]),(.82,c[2]))),T(.03,-.20-r,.42)@R('x',-6)); m.tube([(-.16,-.13,1.36),(.0,-.18,1.12),(.10,-.20,1.0)],.018,'#2a1810',6); m.tube([(-.16,-.13,1.36),(-.16,.10,1.36),(0,.17,1.18),(.18,.05,1.02)],.018,'#2a1810',6); p.rigid(m,'pelvis')
            f=drummer(lambda t,x=x,y=y:(x+.05*sin(t*1.57),y+.05*cos(t*1.57),-x*22+8*sin(t*1.57)),1.03+.02*i,.03,-.20-r,1.0 if i!=1 else 2.0,i*2.1,.10,sp=.26)
            def st(p): m=MB(); h_=p.B.head['middle_01_r']; d=nz(p.B.head['middle_01_r']-p.B.head['hand_r']); e=nz(np.cross(d,[0,0,1])); m.tube([h_-e*.08,h_+e*.26],[.011,.008],'woodL'); p.rigid(m,'hand_r')
            s.P(f,f't{i}',g='male',race='african',skin=[SK['e'],SK['d'],SK['e']][i],hair='short',lip='#7a4038',top=shirt(['#ffffff','#ffd24a','#ffffff'][i],.75,.02,-.12),bottom=pants(['#2c60d8','#ffffff','#c8102e'][i],.024,.05,.40),shoe='#f0e4c8',acc=A(drum,ahat('chupalla','#f0dfae',c[0])))
        s.O(PR.mate(),-0.88,-2.15,0,.72,14,ped=.22,at=.35,food=True); 
        for x,k in ((1.12,0),): s.O(PR.tambor(.24,.80,'#2c60d8',.15,None,'cuero',.07,'acero',8,((.15,'#ffffff'),(.32,'#ffd24a'),(.5,'#ffffff'),(.68,'#ffd24a'),(.85,'#ffffff'))),1.02,-1.05,.05,1.05,0,at=.1,fl=0)
    def _mx(s):
        def charro(p): botones('plata',6,.075,-.10,-.40,.010)(p); mono('#c8102e')(p)
        def zg(p):
            m=MB(); m.join(PR.guitar(1.0,'woodL','woodD',6,(.19,.15,.25),.14),T(-.20,-.225,.985)@R('y',62)@T(0,0,-.15)@S(.92)); p.rigid(m,'spine_02')
        def tr(p): h=p.B.head['head']; m=MB(); m.join(PR.trompeta(),T(0,h[1]-.095-.44,h[2]+.008)@R('z',-90)@S(.80)); p.rigid(m,'head')
        kw=dict(g='male',hair='short',top=shirt('#ffffff'),bottom=('charro',.020,.045,.045),shoe='#0c0c10',extra=[dict(mat='#101016',off=.027,sl=1.85,neck=.0,bot=.03,open=.05,spread=1.9)])
        s.P(strum(lambda t:(-.88,.62,14),0),'m1',skin=SK['b'],acc=A(charro,ahat('charro','#17171f','#c8102e',-8),zg),**kw)
        s.P(strum(lambda t:(.02,.95,0),1.,tr=True),'m2',skin=SK['a'],acc=A(charro,ahat('charro','#17171f','#c8102e',-10),tr),**kw)
        s.P(strum(lambda t:(.90,.62,-14),2.),'m3',skin=SK['c'],acc=A(charro,ahat('charro','#17171f','#c8102e',-8),zg),**kw)
        f=skirt_dance(lambda t:(.10+.08*sin(t*1.5),-.45,20*sin(t*1.5)),BEAT/2,6,.36,1.16,.70,fr=1.0,lift=.05)
        s.P(f,'ella',skin=SK['b'],hair='braids',top=('#109050',.012,.40,-.03,.10),skirt=dict(r=.70,length=.92,folds=20,amp=.045,bands=[(0,.46,'#109050'),(.46,.50,'#ffffff'),(.50,.54,'#e01830'),(.54,.58,'#ffd24a'),(.58,.78,'#109050'),(.78,.82,'#ffffff'),(.82,.90,'#e01830'),(.90,1,'#ffffff')],ruf=.024,hold=dict(l=(90,.84),r=(270,.84))),shoe='#ffffff',acc=A(ruf(-.05,-.18,'#ffffff',out=.075),flores(['#e01830','#ffffff','#ffd24a'],5,.024,0),aretes('oro',.018)))
        s.O(PR.tacos(),-0.80,-2.15,0,.56,4,rx=26,ped=.22,at=.35,food=True); s.O(PR.trompeta(),.62,-2.0,.62,.95,160,ry=-16,at=.15,fl=.06)
    def _gt(s):
        d=lambda sg:(lambda t:(sg*.46+.05*sin(t*1.5),-.25+.10*sin(t*1.5+sg),-sg*36+20*sin(t*1.5)))
        f=skirt_dance(d(-1),BEAT,7,.10,1.02,.40,alt=True,fr=1.0,lift=.05)
        def g(t,b=hanky(d(1),BEAT,'r','back',5,0,1.58,.05)): return b(t)
        s.P(f,'ella',race='asian',skin=SK['b'],hair='braids',top=('maya',.018,.60,-.02,.08),skirt=dict(r=.30,length=.90,folds=10,amp=.016,bands=[(0,1,'mayaA')],uvs=(4,1.6),hold=dict(l=(90,.62),r=(270,.62))),shoe='#5a3420',acc=A(belt(.13,.08,'#c8102e',.03),panuelo('maya','#c8102e'),collar('#c8102e',3)))
        s.P(g,'el',g='male',race='asian',skin=SK['b'],hair='short',top=('maya',.020,1.6,.012,.0),bottom=('#f6f2e6',.026,.30,.045),shoe='#5a3420',lip='#8a4a40',acc=A(ahat('chupalla','#e6cf94','#c8102e'),belt(.09,.09,'mayaA',.034,.8),neck('#c8102e')))
        s.O(PR.marimba(2.3),.0,.85,0,1.18,0,at=.05,fl=0,sway=0); s.O(PR.pepian(),-0.86,-2.15,0,.58,0,rx=34,ped=.22,at=.35,food=True); s.O(PR.tambor(.24,.62,'woodR',.22,pegs=9),1.08,-1.0,.05,1.15,0,at=.18,fl=0)
    def _sv(s):
        def path(sg): return lambda t:(sg*.46+.05*sin(t*1.5),-.2+.14*sin(t*1.5+(0 if sg>0 else pi)),-sg*48+24*sin(t*1.5))
        f=skirt_dance(path(-1),BEAT,8,.28,1.10,.62,alt=False,fr=1.0,lift=.05); g=hanky(path(1),BEAT,'l','back',5,.4,1.62,.06)
        s.P(f,'ella',skin=SK['b'],hair='braids',top=('#ffffff',.012,.40,-.045,.10),skirt=dict(r=.60,length=.92,folds=17,amp=.035,bands=[(0,.45,'floralA'),(.45,.50,'#ffffff'),(.50,.72,'floralA'),(.72,.77,'#ffffff'),(.77,1,'#1c60d8')],ruf=.02,hold=dict(l=(90,.82),r=(270,.82)),uvs=(5,1)),shoe='#5a3420',acc=A(ruf(-.055,-.18,'#ffffff',out=.075),flores(['#ffffff','#ffd24a','#ff6a8a'],5,.022,0),collar('#1c60d8',2)))
        s.P(g,'el',g='male',skin=SK['c'],hair='short',top=shirt('#ffffff',1.9,.018,-.10),bottom=pants('#ffffff',.024,.03,.10),shoe='#5a3420',lip='#8a4a40',acc=A(ahat('pava','#ecd9a4','#1c60d8'),neck('#1c60d8'),belt(.03,.05,'#1c60d8',.034,.8)))
        s.O(PR.comal(),-0.88,-2.15,0,.56,0,rx=28,ped=.22,at=.35,food=True,fl=0); s.props[-1]['z']=.34; s.O(PR.marimba(1.7),.95,.55,0,1.0,-16,at=.08,fl=0,sway=0); s.O(PR.guitar(1.2),-1.18,.40,.35,1.3,8,ry=-10,at=.16)
    def _hn(s):
        s.P(punta(lambda t:(-.48+.05*sin(t*1.6),-.15,24+14*sin(t*1.6))),'ella',race='african',skin=SK['e'],hair='bun',lip='#8a3038',top=('garif',.012,.45,-.05,.10),skirt=dict(r=.34,length=.74,folds=11,amp=.022,bands=[(0,.86,'garif'),(.86,1,'#f6c21c')],ruf=.012,uvs=(4,1)),shoe=None,acc=A(panuelo('#f6c21c','#15151a'),collar('#f6c21c',4),aretes('oro',.022)))
        s.P(punta(lambda t:(.46+.05*sin(t*1.6),-.10,-26+14*sin(t*1.6)),.5,False),'el',g='male',race='african',skin=SK['e'],hair='short',lip='#7a4038',top=('garif',.036,.70,-.01,-.14),bottom=pants('#15151a',.024,.03),shoe=None,acc=A(ahat('canotier','#f6c21c','#15151a',-4,-.012) if 0 else panuelo('garif','#f6c21c'),collar('#f6c21c',2)))
        s.O(PR.tambor(.30,.62,'woodR',.26,pegs=9),1.06,.30,.0,1.45,0,at=.06,fl=0); s.O(PR.tambor(.22,.50,'woodR',.19,pegs=8),1.02,-.75,.0,1.35,0,at=.1,fl=0); s.O(PR.caracol(),-1.38,.10,1.62,.70,-14,ry=-14,at=.2,fl=.06); s.O(PR.baleadas(),-0.86,-2.15,0,.60,0,rx=36,ped=.22,at=.35,food=True); s.O(PR.maracas(),1.08,-1.05,1.12,.80,0,at=.24,fl=.05)
    def _cr(s):
        def path(sg): return lambda t:(-.12+sg*.44+.05*sin(t*1.5),-.45+.12*sin(t*1.5+(0 if sg>0 else pi)),-sg*46+22*sin(t*1.5))
        f=skirt_dance(path(-1),BEAT,8,.30,1.12,.64,alt=False,fr=1.0,lift=.05); g=hanky(path(1),BEAT,'l','back',5,.4,1.66,.06)
        s.P(f,'ella',skin=SK['f'],hair='braids',hairc='#2a180e',top=('#ffffff',.012,.40,-.045,.10),skirt=dict(r=.66,length=.92,folds=18,amp=.04,bands=[(0,.40,'#e83020'),(.40,.44,'#ffffff'),(.44,.60,'#1c30c0'),(.60,.64,'#ffffff'),(.64,.80,'#e83020'),(.80,.84,'#ffffff'),(.84,1,'#1c30c0')],ruf=.02,hold=dict(l=(90,.82),r=(270,.82))),shoe='#2a1810',acc=A(ruf(-.05,-.19,'#ffffff',out=.08),flores(['#e83020','#ffffff'],5,.022,0),collar('#e83020',1)))
        s.P(g,'el',g='male',skin=SK['a'],hair='short',hairc='#2a180e',top=shirt('#ffffff'),bottom=pants('#f4f0e4'),shoe='#2a1810',acc=A(ahat('pava','#f2e6c4','#1c30c0'),neck('#e83020'),belt(.10,.08,'#e83020',.028,.8)))
        s.O(PR.carreta(),.0,1.35,.36,1.32,180,at=.04,fl=0,sway=0); s.O(PR.rueda(),-.02,.46,.98,1.22,0,at=.10,fl=0,sway=0,wheel=80); s.O(PR.rueda(),-1.06,-2.15,.50,.62,16,at=.32,fl=.0,sway=2,wheel=-70,food=True); s.O(PR.guitar(1.2),1.18,-.75,.10,1.35,-10,ry=9,at=.2)
    def _ni(s):
        for i,(x,y) in enumerate(((-.62,-.02),(.02,-.42),(.66,-.02))):
            c=['#1c60d0','#e02a3c','#1ea05a'][i]
            def f(t,b=hanky(lambda t,x=x,y=y:(x+.06*sin(t*1.57),y,-x*24+26*sin(t*1.57+x)),BEAT/2,'r' if x<.3 else 'l','waist',7,i*1.3,1.56,.08)): return b(t)
            p=s.P(f,f'g{i}',g='male',skin=SK['b'],hair='short',top=('#ffffff',.018,1.9,.0,-.05),bottom=(c,.026,.42,.03),shoe='#1c1412',extra=[dict(mat='nica',off=.030,sl=.16,neck=-.02,bot=-.02,open=.03,spread=1.6)],acc=A(mascara,hat_nica,manta('nica',-.02,-.22,.10,.09,.13,6,8,.01),belt(.05,.07,'#f6c21c',.036,.7)))
            s.H(p,f,'r' if x<.3 else 'l',['#ffd24a','#ffffff','#ffd24a'][i])
        s.O(PR.marimba(1.9,True),.0,1.0,0,1.25,0,at=.05,fl=0,sway=0); s.O(PR.maracas(),-.78,-1.45,.50,1.15,0,at=.3,fl=.05); s.O(PR.tambor(.24,.5,'woodR',.22,pegs=9),.95,-1.10,.05,1.25,0,at=.18,fl=0)
    def _cu(s):
        d=Closed(lambda t:-10+32*sin(t*1.3),BEAT,.27,11,center=lambda t:(.02+.08*sin(t*1.3),-.05),cam=20,hold_z=1.26,hold_y=.54)
        s.P(d.pose(-1),'ella',race='african',skin=SK['d'],hair='bun',top=('#e02020',.012,.25,-.07,.10),skirt=dict(r=.46,length=.84,folds=15,amp=.035,bands=[(0,.34,'#e02020'),(.34,.40,'#ffffff'),(.40,.62,'#1c40c0'),(.62,.68,'#ffffff'),(.68,.92,'#e02020'),(.92,1,'#ffffff')],ruf=.022),shoe='#ffffff',acc=A(ruf(-.065,-.17,'#ffffff',out=.075),flores(['#ffffff','#e02020'],3),aretes('oro',.022),collar('#ffffff',1)))
        s.P(d.pose(1),'el',g='male',skin=SK['c'],hair='short',top=('#ffffff',.020,1.88,.012,-.14),bottom=pants('#f4f0e4'),shoe='#ffffff',lip='#8a4a40',acc=A(ahat('canotier','#f0dfae','#1c40c0',-5),neck('#e02020'),botones('#e8e4d8',5,0,-.06,-.42,.007),botones('#dcd8cc',4,.09,-.18,-.40,.006)))
        s.O(PR.ropavieja(),-0.88,-2.15,0,.60,0,rx=36,ped=.22,at=.35,food=True); s.O(PR.guitar(1.0,'woodL','woodR',6,(.16,.125,.20),.08,.042,.04,'t'),1.16,.05,.20,1.62,-12,ry=10,at=.08); s.O(PR.bongo(),.88,-1.05,.42,1.05,-10,rx=8,at=.16); s.O(PR.tambor(.2,.4,'marble',.2,None,'marble'),.88,-1.05,0,1.,at=.12,fl=0,sway=0); s.O(PR.maracas(),-1.08,.35,1.15,1.25,0,at=.22,fl=.05)
    def _pa(s):
        for i,(x,y,ph,sk) in enumerate(((0,-.40,0,'b'),(-.82,.45,1.2,'d'),(.82,.45,2.4,'c'))):
            f=skirt_dance(lambda t,x=x,y=y,ph=ph:(x+.06*sin(t*1.3+ph),y+.05*cos(t*1.3+ph),-x*14+20*sin(t*1.3+ph)),BEAT,6,.22,1.12,.68,alt=i==0,fr=.5,lift=.03,ph=ph)
            tx='pollera' if i!=2 else 'polleraR'; c='#1746a8' if i!=2 else '#c8102e'
            s.P(f,f'p{i}',skin=SK[sk],hair='braids',top=('#ffffff',.012,.30,-.06,.10),skirt=dict(r=.72,length=.92,folds=20,amp=.045,bands=[(0,.44,tx),(.44,.50,'#ffffff'),(.50,.52,c),(.52,.90,tx),(.90,1,'#ffffff')],ruf=.026,hold=dict(l=(90,.82),r=(270,.82)),uvs=(6,1.2)),shoe=c,acc=A(ruf(-.06,-.15,tx,out=.06),ruf(-.10,-.24,'#ffffff',rx=.215,ry=.14,out=.07),tembleques,peinetas,collar('oro',4),aretes('oro',.016)))
        s.O(PR.tambor(.24,.86,'woodR',.15,pegs=8),1.10,-.95,.05,1.25,0,ry=0,at=.1,fl=0); s.O(PR.tambor(.17,.60,'woodL',.11,pegs=7),.72,-1.45,.05,1.15,0,at=.16,fl=0); s.O(PR.tambor(.30,.34,'woodR',.29,pegs=10),-.86,-1.30,.36,1.25,0,rx=26,at=.3)
