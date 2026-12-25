from eng import *
from human import *
D={}
DX,DY=.55,5.35   # door
def build():
    init()
    gz=lambda x,y:.05*math.sin(x*.9)*math.cos(y*.7)
    grid(60,60,60,60,mat((.75,.95,.5),tex=T('Grass004')),uvs=2.2,fn=gz,loc=(0,14,-.05))
    # dirt path
    v=[];uv=[];f=[]
    for i in range(41):
        y=-6+i*.27;c=.55-1.25*max(0,(2.2-y)/8)**1.2*1.6;w=.75+.03*math.sin(i*1.7)
        for k in range(5):x=c+(k/4-.5)*2*w;v.append((x,y,.045+.012*math.sin(k*2+i)-(.05 if k in(0,4) else 0)));uv.append((x/2,y/2))
    for i in range(40):
        for k in range(4):a=i*5+k;f.append((a,a+1,a+6,a+5))
    obj('path',v,f,mat((1.,.72,.48),tex=T('Ground037')),True,uv)
    H=[];wt=mat((.22,.95,.95),tex=T('WoodSiding009'));wp=mat((1.,.52,.62),tex=T('WoodSiding009'));tr=mat((.95,.93,.86));em=mat((1,.62,.25),emi=True);dc=mat((.92,.30,.16));Y=5.5;z0=.35;h=2.35
    def wall(x0,x1,za,zb,m=wt):H.append(box((x1-x0,.12,zb-za),m,((x0+x1)/2,Y,(za+zb)/2),uvs=1.3))
    wall(-2.3,DX-.45,z0,z0+h);wall(DX+.45,2.5,z0,z0+h);wall(DX-.45,DX+.45,z0+2.0,z0+h)
    for x in(-2.3,2.5):H.append(box((.12,3.6,h),wt,(x,Y+1.8,z0+h/2),uvs=1.3))
    H.append(box((5.1,1.5,.1),mat((1,.75,.55),tex=T('Planks012')),(.1,Y-.75,z0-.05),uvs=1.2));H.append(box((5.1,.05,.3),tr,(.1,Y-1.5,z0-.17)))
    for k in range(2):H.append(box((1.3,.3,.12),mat((.75,.72,.66)),(DX,Y-1.68-.28*k,.24-.12*k)))
    H.append(box((5.0,3.6,.1),mat((.4,.3,.2)),(.1,Y+1.8,z0+.0)));H.append(box((4.8,.1,h),mat((.95,.65,.35)),(.1,Y+2.6,z0+h/2)))
    # zinc roof (corrugado) hip front + gable
    zc=mat((.60,.62,.62));zr=mat((.74,.30,.20))
    def zinc(x0,x1,y0,z0_,y1,z1,m,n=120):
        v=[];f=[]
        for i in range(n+1):
            x=x0+(x1-x0)*i/n;o=.022*math.sin(i*2*math.pi/6);v+=[(x,y0,z0_+o),(x,y1,z1+o)]
        for i in range(n):f.append((2*i,2*i+2,2*i+3,2*i+1))
        H.append(obj('zn',v,f,m,True))
    zinc(-2.65,2.85,Y-1.75,z0+h-.22,Y+.1,z0+h+.28,zr);zinc(-2.65,2.85,Y-.15,z0+h+.18,Y+1.85,z0+h+1.45,zr);zinc(-2.65,2.85,Y+3.9,z0+h+.18,Y+1.85,z0+h+1.45,zr)
    H.append(box((5.5,.03,.16),tr,(.1,Y-1.76,z0+h-.27)))
    for i in range(37):H.append(lathe([(0,-.012),(.075,-.012),(.075,.012),(0,.012)],tr,10,False,loc=(-2.62+i*.152,Y-1.77,z0+h-.35),rot=(math.pi/2,0,0)))
    for x in(-2.3,-.75,1.6,2.5):
        H.append(box((.1,.1,h-.3),tr,(x,Y-1.42,z0+(h-.3)/2)))
        for sg in(-1,1):H.append(box((.34,.03,.05),tr,(x+sg*.14,Y-1.42,z0+h-.48),rot=(0,sg*.75,0)))
    for a,b in((-2.3,-.75),(1.6,2.5)):
        n=int((b-a)/.14);H.append(box((b-a,.06,.06),tr,((a+b)/2,Y-1.42,z0+.78)));H.append(box((b-a,.05,.05),tr,((a+b)/2,Y-1.42,z0+.12)))
        for k in range(1,n):H.append(box((.035,.035,.66),tr,(a+k*(b-a)/n,Y-1.42,z0+.45)))
    # door & windows with persianas
    for x in(-.5,.5):H.append(box((.1,.18,2.08),tr,(DX+x,Y-.02,z0+1.04)))
    H.append(box((1.1,.18,.1),tr,(DX,Y-.02,z0+2.06)));H.append(box((.9,.05,2.0),dc,(DX,Y+.0,z0+1.0)))
    for zz in(.45,1.05,1.6):H.append(box((.62,.07,.38),mat((.78,.22,.12)),(DX,Y-.005,z0+zz),bev=.01))
    H.append(sph(.03,mat((.85,.65,.25)),10,loc=(DX+.33,Y-.06,z0+1.0)))
    for x in(-1.45,1.85):
        H.append(box((.95,.16,1.2),tr,(x,Y-.02,z0+1.35)));H.append(box((.78,.18,1.04),em,(x,Y-.02,z0+1.35)))
        for k in range(8):H.append(box((.78,.2,.045),dc,(x,Y-.02,z0+.9+k*.13),rot=(.5,0,0)))
    # wreath on door
    r=np.random.RandomState(2);V=[];F=[]
    for i in range(700):
        a=r.rand()*6.28;p=Vector((DX+.17*math.cos(a),Y-.06,z0+1.52+.17*math.sin(a)))+Vector(r.randn(3)*.02);d=Vector(r.randn(3)).normalized()*.05;w=d.cross(Vector((0,1,.1))).normalized()*.008;j=len(V);V+=[p-w,p+w,p+d];F.append((j,j+1,j+2))
    H.append(obj('wr',V,F,mat((.05,.24,.08))));H.append(sph(.035,mat((.85,.05,.06)),10,loc=(DX,Y-.11,z0+1.35)))
    # pots flowers + croton
    for x,y,s,c in((-2.0,3.55,1.,(.9,.1,.2)),(-1.1,3.6,.85,(.95,.5,.1)),(1.75,3.55,.95,(.9,.15,.45)),(2.45,3.65,.9,(.95,.75,.12)),(-3.1,2.6,1.5,(.9,.1,.2)),(3.3,2.4,1.5,(.95,.35,.5)),(-1.75,-.6,1.1,(.95,.3,.45)),(2.15,-.3,1.2,(.95,.55,.1))):
        if s<1.05:H.append(lathe([(0,0),(.11,0),(.16,.26),(.13,.26),(0,.24)],mat((.68,.32,.18)),18,loc=(x,y,.04)))
        V=[];F=[];V2=[];F2=[]
        for i in range(190):
            q=r.randn(3)*[.15,.15,.12];p=Vector((q[0],q[1],.42+abs(q[2])*1.6));d=(Vector(q)*3+Vector(r.randn(3))*.5+Vector((0,0,.4))).normalized()*.12;w=d.cross(Vector(r.randn(3))).normalized()*.028;j=len(V);V+=[p,p+d*.5-w,p+d,p+d*.5+w];F.append((j,j+1,j+2,j+3))
        for i in range(26):
            q=r.randn(3)*[.17,.17,.14];p=Vector((q[0],q[1]-.04,.55+abs(q[2])*1.7))
            for k in range(6):b=k*1.047;d=Vector((math.cos(b),-.35,math.sin(b)))*.045;w=Vector((-math.sin(b),0,math.cos(b)))*.02;j=len(V2);V2+=[p,p+d*.6-w,p+d,p+d*.6+w];F2.append((j,j+1,j+2,j+3))
        H.append(obj('lv',V,F,mat((.10,.32,.09)),loc=(x,y,.0),sc=(s,)*3));H.append(obj('fw',V2,F2,mat(c),loc=(x,y,0),sc=(s,)*3))
    # picket fence
    for sx in(-1,1):
        for k in range(15):
            x=sx*(1.65+k*.22);H.append(box((.10,.03,.75),tr,(x,1.35,.36)));H.append(lathe([(.06,0),(0,.09)],tr,4,False,loc=(x,1.35,.735),rot=(0,0,.785)))
        for z in(.25,.58):H.append(box((3.3,.03,.06),tr,(sx*3.2,1.38,z)))
    join(H,'casa')
    grass((-3.2,.3,0),4.2,2.4,2600,.2,3,((.12,.3,.06),(.18,.38,.08),(.09,.23,.05)),.007);grass((3.6,.3,0),4.2,2.4,2600,.2,4,((.12,.3,.06),(.18,.38,.08),(.09,.23,.05)),.007);grass((-1.9,-2.4,0),1.7,1.6,900,.17,8,((.12,.3,.06),(.18,.38,.08),(.09,.23,.05)),.006);grass((1.9,-2.6,0),1.9,1.6,900,.17,9,((.12,.3,.06),(.18,.38,.08),(.09,.23,.05)),.006)
    palm((-3.7,6.6,0),6.8,(-.7,0),3);palm((4.0,7.2,0),7.6,(.8,0),6);palm((-5.6,10,0),8,(-.5,0),9);palm((6.3,12,0),8.6,(.4,0),12);palm((1.6,12.5,0),9,(.6,0),14);palm((3.3,.2,0),5.2,(1.1,0),16,.9)
    # hills
    v=[];f=[];n=90
    for j in range(8):
        for i in range(n+1):x=(i/n-.5)*150;v.append((x,45+j*5,(5.5+2.2*math.sin(x*.09+1)+1.2*math.sin(x*.21))*math.sin(j/7*1.57)-.5))
    for j in range(7):
        for i in range(n):a=j*(n+1)+i;f.append((a,a+1,a+n+2,a+n+1))
    obj('hill',v,f,mat((.10,.24,.14)),True)
    # Vieja Belen
    out=dict(top=mat((.93,.90,.82)),legs=mat((.27,.155,.095)),skin=mat((.27,.155,.095)),shoes=mat((.30,.12,.05)),skirt=mat((.24,.20,.50)),eye=mat((.8,.78,.74)),iris=mat((.05,.025,.015)),hem=.55,smooth=40)
    B=Human([('african-female-old',1.)],out,1.56,'belen',puff=.010);D['b']=B
    hp=B.head[B.ix['head']];hd=[]
    top=B.V[:,2].max();fy=B.V[B.V[:,2]>top-.18][:,1];cy=(fy.min()+fy.max())/2+.02
    sc=(.80,.10,.12);c=(0,cy+.012,top-.088)
    # panuelo: casquete ajustado con nudo atras
    vv=[];ff=[];N1,N2=20,40
    for i in range(N1+1):
        for j in range(N2):
            th=1.95*i/N1;ph=2*math.pi*j/N2;fr=max(0,-math.sin(ph))  # front = -y
            tm=th*(1-.40*fr**1.3)
            rr=1+.018*math.sin(ph*9+i*.5);vv.append((c[0]+.087*rr*math.sin(tm)*math.cos(ph),c[1]+.110*rr*math.sin(tm)*math.sin(ph),c[2]+.104*rr*math.cos(tm)+.004))
    for i in range(N1):
        for j in range(N2):ff.append((i*N2+j,(i+1)*N2+j,(i+1)*N2+(j+1)%N2,i*N2+(j+1)%N2))
    hd.append(obj('scarf',vv,ff,mat(sc),True))
    for i in range(46):
        a=r.rand()*6.28;tt=.25+1.05*r.rand();fr=max(0,-math.sin(a));tt=tt*(1-.40*fr**1.3);hd.append(sph(.0052,mat((.97,.9,.75)),8,loc=(c[0]+.0885*math.sin(tt)*math.cos(a),c[1]+.112*math.sin(tt)*math.sin(a),c[2]+.106*math.cos(tt)+.004)))
    hd.append(blob([((-.02,cy+.115,top-.17),(.02,cy+.115,top-.17),.024,.024),((-.015,cy+.12,top-.18),(-.05,cy+.135,top-.27),.02,.011),((.015,cy+.12,top-.18),(.05,cy+.14,top-.26),.02,.011)],mat(sc),.008,3))
    # canas visibles junto a la frente
    D['hd']=join(hd,'hd')
    # chal
    sh=B.head[B.ix['neck01']];D['shawl']=shawl(sh,abs(B.head[B.ix['upperarm01.L']][0]))
    for q in 'LR':
        fv=B.full[(B.full[:,2]<.05)&(np.sign(B.full[:,0])==(1 if q=='L' else -1))&(np.abs(B.full[:,0])<.3)];sb=np.array([v for v in B.V if v[2]<.05 and v[0]*(1 if q=='L' else -1)>0])
        a=np.cov((sb[:,:2]-sb[:,:2].mean(0)).T);w,e=np.linalg.eigh(a);d=e[:,1]*(1 if e[1,1]<0 else -1);c_=sb[:,:2].mean(0);h=(sb[:,:2]-c_)@d;f0,f1=h.min(),h.max();g=lambda k,z:(c_[0]+d[0]*(f0+(f1-f0)*k),c_[1]+d[1]*(f0+(f1-f0)*k),z)
        D['sh'+q]=blob([(g(.13,.034),g(.42,.034),.036,.037),(g(.42,.034),g(.78,.032),.037,.046),(g(.78,.032),g(.90,.027),.046,.036)],mat((.34,.13,.06)),.007,4)
    # saco al hombro: el extremo llega a la mano
    from scipy.optimize import minimize
    def ev(A):
        D['arm']=A;W=walkpose(0);B_=B;Rg={};Tg={}
        for i,b in enumerate(B.names):
            pp=B.par[i];l=W.get(b,np.eye(3))
            if pp<0:Rg[i]=l;Tg[i]=B.head[i]
            else:Tg[i]=Tg[pp]+Rg[pp]@(B.head[i]-B.head[pp]);Rg[i]=Rg[pp]@l
        i=B.ix['spine01'];return np.r_[Rg[i].T@(Tg[B.ix['finger3-1.R']]-Tg[i])+B.head[i],Rg[i].T@(Tg[B.ix['lowerarm01.R']]-Tg[i])+B.head[i]]
    tg=np.array([-.19,-.17,1.24,-.25,-.10,1.0]);rs=minimize(lambda A:((ev(A)-tg)**2).sum()*100+.05*((np.array(A)-[-.6,-.5,-2.2,0])**2).sum(),[-.6,-.5,-2.2,0.],method='Nelder-Mead',options=dict(maxiter=260));D['arm']=tuple(rs.x);print('arm',rs.x,ev(rs.x))
    B.pose(walkpose(0),(0,0,0),0);i=B.ix['spine01'];hw=B.Rg[i].T@(B.at('finger3-1.R')-B.Tg[i])+B.head[i];hw=tuple(hw)
    D['sack']=join([blob([((-.12,.20,1.30),(-.13,.26,1.12),.055,.14),((-.13,.26,1.12),(-.10,.27,.86),.16,.185),((-.12,.20,1.30),(-.15,.05,1.345),.05,.036),((-.15,.05,1.345),hw,.034,.03),(hw,(hw[0]+.01,hw[1]-.05,hw[2]-.04),.03,.045)],mat((.62,.45,.27),tex=None),.014,5),tube([(-.12+.055*math.cos(q),.205+.03*math.sin(q),1.285+.03*math.sin(q)) for q in np.linspace(0,6.283,17)[:-1]],.010,mat((.42,.27,.13)),6,True)],'sack')
    D['gift']=gift((.27,.27,.24),(.82,.07,.09),(.98,.80,.35))
    D['sz']=min((D['sack'].matrix_world@v.co).z for v in D['sack'].data.vertices)
    PP=walkpose(0,0);PP.update(BND);yw=math.pi+.32;B.pose(PP,(DX+.22,DY-.62,.35),yw);lo=B.v[:,2].min();B.pose(PP,(DX+.22,DY-.62,.35-(lo-.35)),yw)
    q=(B.at('wrist.L')+B.at('wrist.R'))/2+rz(yw)@np.array([0,-.10,-.14]);print('gift',q);D['gsf']=(q[0],min(q[1],DY-.16),.35)
    D['g2']=gift((.2,.2,.16),(.08,.30,.45),(.95,.92,.85),loc=(DX-.36,Y-.38,z0),rot=.4)
def shawl(sh,sx):
    """manton tejido: superficie que cae del cuello a los brazos, con pliegues, franja y flecos"""
    N1,N2=26,120;v=[];f=[];U=np.linspace(0,1,N1+1)
    R0=np.array([.060,.066]);
    def P(u,th):
        cx,sy=math.cos(th),math.sin(th);fr=max(0,-sy);bk=max(0,sy);L=.235+.10*fr**2+.12*bk**2+.02*abs(cx)
        k=smooth(0,.42,u);rx_=.062+(sx-.012)*k+.045*max(0,u-.42);ry_=.066+(.128-.066)*smooth(0,.36,u)+.030*max(0,u-.36)
        drop=.078*k**1.15+max(0,u-.36)/.64*L
        fold=(.013*math.sin(th*11+1.3*math.sin(th*2))+.006*math.sin(th*23+2))*smooth(.30,1,u)
        n=2.08;q=(abs(cx)**n+abs(sy)**n)**(-1/n)
        return ((rx_+fold)*q*cx,sh[1]+.006+(ry_+fold)*q*sy+.016*bk*k,sh[2]+.030-drop+.012*bk*(1-k))
    for u in U:
        for j in range(N2):v.append(P(u,2*math.pi*j/N2))
    fa=[];fb=[]
    for i in range(N1):
        for j in range(N2):(fb if i in(20,21,23) else fa).append((i*N2+j,(i+1)*N2+j,(i+1)*N2+(j+1)%N2,i*N2+(j+1)%N2))
    o=[obj('ch',v,fa,mat((.86,.52,.13)),True),obj('chb',v,fb,mat((.95,.90,.78)),True)]
    for j in range(0,N2):
        q=2*math.pi*(j+.5)/N2;p=Vector(P(1.,q));o.append(tube([p,p+Vector((.004*math.cos(q),.004*math.sin(q),-.022)),p+Vector((.002*math.cos(q)+.003*math.sin(j*3.),.002*math.sin(q),-.045))],.0032,mat((.93,.66,.25)),4))
    return join(o,'shawl')
Y0=DY-.42
BND=dict(spine05=rx(.62),spine03=rx(.36),spine01=rx(.22),neck01=rx(.0),head=rx(.0))
for _q,_s in(('L',1),('R',-1)):BND.update({'upperleg01.'+_q:rx(-1.05),'lowerleg01.'+_q:rx(1.55),'foot.'+_q:rx(-.5),'upperarm01.'+_q:rx(-.95)@ry(_s*.68),'lowerarm01.'+_q:rx(-.35)})
HOLD=dict(PLACE=0) 
def walkpose(ph,k=1.):
    s=math.sin(2*math.pi*ph);c=math.cos(2*math.pi*ph);P={}
    for sd_,q,cc in(('L',s,c),('R',-s,-c)):
        P['upperleg01.'+sd_]=rx(-.05+.32*q*k);P['lowerleg01.'+sd_]=rx(.10+.42*max(0,cc)*k);P['foot.'+sd_]=rx(-.05-.2*q*k)
    P['upperarm01.L']=rx(-.30*s*k*.8)@ry(.62);P['lowerarm01.L']=rx(-.30)
    A_=D.get('arm',(-.6,-.5,-2.2,0.));P['upperarm01.R']=rx(A_[0])@ry(A_[1]);P['lowerarm01.R']=rz(A_[3])@rx(A_[2])
    for f in range(2,6):
        for j in(1,2,3):P[f'finger{f}-{j}.L']=ry(.45);P[f'finger{f}-{j}.R']=ry(-.85)
    P['spine05']=rx(.09);P['spine03']=rx(.10)@rz(.05*s*k);P['spine01']=rx(.07);P['neck01']=rx(-.10);P['head']=rx(-.08)
    return P
def attach(o,H,b):
    i=H.ix[b];Rr=H.Rg[i];T_=H.Tg[i]-Rr@H.head[i];m=Matrix.Identity(4)
    for a in range(3):
        for c in range(3):m[a][c]=Rr[a,c]
        m[a][3]=T_[a]
    o.matrix_world=m
def lerpR(A,B,k):
    from scipy.spatial.transform import Rotation as Q,Slerp
    return Slerp([0,1],Q.from_matrix([A,B]))(k).as_matrix()
def update(t):
    B=D['b'];P=Pts();G=D['gift'];z0=.35
    # camino: 47.6 lejos camara -> 51.0 frente a la puerta
    W0,W1=47.2,51.0
    s=min(max((t-W0)/(W1-W0),0),1);dist=5.6*(1-s);y=Y0-.12-dist;x=.55-1.25*max(0,(2.2-y)/8)**1.2*1.6
    x1=.55-1.25*max(0,(2.2-(y+.1))/8)**1.2*1.6;yaw=math.pi-math.atan2(x1-x,.1)
    zf=.05+(z0-.05)*smooth(Y0-1.95,Y0-1.15,y);ph=(t-W0)/1.02;k=1-smooth(50.75,51.05,t)
    PP=walkpose(ph,k);bend=smooth(51.0,51.75,t)*(1-smooth(52.55,53.3,t))
    if t>50.75:
        HP={}
        for q,sg in(('L',1),('R',-1)):HP['upperarm01.'+q]=rx(-.45)@ry(sg*.68);HP['lowerarm01.'+q]=rx(-1.15)
        PP=walkpose(0,0);PP.update(HP)
        for f in range(2,6):
            for j in(1,2,3):PP[f'finger{f}-{j}.R']=ry(-.28)
        for b in BND:PP[b]=lerpR(PP.get(b,np.eye(3)),BND[b],bend)
    if t>50.75:x,y,zf,yaw=DX+.22,DY-.62,z0,math.pi-.32*-1
    B.pose(PP,(x,y,zf),yaw)
    lo=B.v[:,2].min();B.pose(PP,(x,y,zf-(lo-zf)+.0),yaw)
    attach(D['hd'],B,'head');attach(D['shawl'],B,'spine01');attach(D['sack'],B,'spine01');attach(D['shL'],B,'foot.L');attach(D['shR'],B,'foot.R')
    if t>50.75:
        gw=(B.at('wrist.L')+B.at('wrist.R'))/2+rz(yaw)@np.array([0,-.10,-.14])
        if t<=51.75:D['gs']=gw
        q=D.get('gs')
        if q is None or t>51.75:q=D['gsf']
        G.location=(q[0],q[1],max(q[2],z0));G.rotation_euler=(0,0,yaw)
        k=D['sack'];k.matrix_world=Matrix.Translation((DX+.98,DY-.34,z0-D['sz']))@Matrix.Rotation(-.5,4,'Z')@Matrix.Translation((.10,-.27,0))
    G.hide_render=t<50.75
    gs=Vector(D['gsf'])
    vis=t>47.9
    for o in(B.o,D['hd'],D['shawl'],D['sack'],D['shL'],D['shR']):o.hide_render=not vis
    D['g2'].hide_render=True
    for c in D['g2'].children:c.hide_render=True
    for c in G.children:c.hide_render=G.hide_render
    SUN=(1.,.60,.30)
    LI=[L((-16,30,10.),SUN,2.7,34,0,0,.22),L((-9,-8,8),(.62,.60,.95),.85,16,-1,0,.4),L((7,-6,4),(1.,.62,.42),.55,11,-1,0,.4),L((DX,3.9,2.35),WARM,1.5,1.3,-1,.3),L((-1.4,4.9,1.7),WARM,.8,.8,-1,.2),L((1.85,4.9,1.7),WARM,.8,.8,-1,.2)]
    for i,(p0,p1) in enumerate((((-2.6,3.7,2.42),(2.8,3.7,2.42)),((-2.3,4.05,1.18),(-.75,4.05,1.18)),((1.6,4.05,1.18),(2.5,4.05,1.18)))):
        for j,(pp,c,tw) in enumerate(bulbs(P,p0,p1,[30,9,6][i],[.09,.08,.06][i],t,seed=i*2,r=.024)):
            if j%7==3:LI.append(L((pp[0],pp[1]-.1,pp[2]),c,.55*tw,.45,-1,.2))
    if t>51.6:
        g=t-51.6;LI.append(L((gs.x,gs.y-.25,gs.z+.45),GOLD,1.5*smooth(0,.6,g),.8,-1,.5))
        for i in range(60):
            ph_=(i*.618+g*.35)%1;an=i*2.4+g+3*math.sin(i*7.);P.add((gs.x+(.16+.18*ph_)*math.cos(an),gs.y-.1+(.16+.1*ph_)*math.sin(an),gs.z+.05+ph_*.75),.006,(1,.78,.4),1.5*math.sin(ph_*3.14)*smooth(0,.5,g),1.4)
    # pajaros
    for i in range(5):
        for w in(-1,1):
            for q in range(5):P.add((-7+t*.55-22+i*.9+w*q*.05,26+i,8.5+.35*math.sin(i*2.)+.05*q*math.sin(t*9+i*2)),.022,(-.35,-.30,-.28),1.)
    if t<48.1:   # A: plano general, amanecer
        a=t-44.7;cam=path([(0,(-2.6,-4.6,.65)),(1.7,(-1.35,-3.9,1.25)),(3.4,(.1,-3.3,1.75))],a);tg=path([(0,(.2,5,2.1)),(1.7,(.2,5,1.95)),(3.4,(.4,5,1.75))],a);fo=7.6;ln=22
    elif t<50.75:  # B: acompana a la anciana 3/4
        a=t-48.1;cam=path([(0,(1.75,2.7,1.30)),(1.4,(2.05,3.25,1.32)),(2.65,(1.85,2.75,1.42))],a);tg=path([(0,(-.10,.4,1.12)),(1.4,(.32,2.55,1.22)),(2.65,(.52,4.35,1.42))],a)
        cam=(x+path([(0,(1.15,)),(1.4,(1.42,)),(2.65,(1.7,))],a)[0],y+path([(0,(2.5,)),(1.4,(1.35,)),(2.65,(-1.35,))],a)[0],zf+path([(0,(1.10,)),(1.4,(1.22,)),(2.65,(1.45,))],a)[0]);tg=(x+.02,y+.05,zf+1.08);fo=(Vector(cam)-Vector((x,y,zf+1.2))).length;ln=24
    else:  # C: puerta
        a=t-50.75;cam=path([(0,(-1.25,3.0,1.45)),(1.3,(-1.0,3.45,1.05)),(2.75,(-.62,3.75,.78))],a);tg=path([(0,(.55,4.8,1.30)),(1.3,(.50,4.9,.95)),(2.75,(.48,5.0,.70))],a);fo=(Vector(cam)-gs).length;ln=23
    dust(P,t,(tg[0],(cam[1]+tg[1])/2,1.3),(4,4,2.6),130,(1,.72,.42),I=.35)
    return dict(cam=cam,tgt=tg,lens=ln,roll=.012*math.sin(t*1.2),lights=LI,pts=P,shadows=[((-16,30,10.),(0,3.5,1),24,.07,0)],amb_up=(.27,.25,.36),amb_dn=(.16,.12,.09),fog=(.62,.36,.26),fogd=.0115,sky=dict(hor=(1.15,.55,.26),zen=(.13,.22,.48),stars=.25,moon=(-16,30,4.2),mcol=(1.,.62,.3),mr=.045),focus=fo,dnear=fo*.6,dfar=fo*2.6,dofpx=8,air=.03,emi=1.9,smres=1536,aos=1.7,spec=.18)
