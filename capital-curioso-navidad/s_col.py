from eng import *
D={}
# street runs +Y ; destination house front at y=14, door x in[-.75,.75]
def colhouse(x,side,y0,w,h,wall,trim,seed):
    """side -1 left (front faces +x) ; +1 right"""
    r=np.random.RandomState(seed);o=[];fx=x;m=mat(wall,tex=T('PaintedPlaster017'));tm=mat(trim);q=-side
    o.append(box((3,w,h),m,(fx+side*1.5,y0+w/2,h/2),uvs=1.8))
    o.append(box((.06,w,.75),tm,(fx+q*.02,y0+w/2,.375)))
    n=max(2,int(w/1.5))
    dk=r.randint(n);dcol=mat(trim)
    for i in range(n):
        y=y0+w*(i+.5)/n
        for fl in range(2 if h>4 else 1):
            z=fl*2.7
            if i==dk and fl==0:
                o.append(box((.1,1.0,2.15),tm,(fx+q*.03,y,1.07)));o.append(box((.12,.8,2.0),mat((trim[0]*.6,trim[1]*.6,trim[2]*.6)),(fx+q*.04,y,1.0)))
                for zz in(.5,1.0,1.5):o.append(box((.13,.55,.32),tm,(fx+q*.045,y,zz)))
            else:
                lit=r.rand()<.75
                o.append(box((.1,1.0,1.45),tm,(fx+q*.03,y,1.55+z)))
                o.append(box((.11,.78,1.22),mat((1,.62,.25) if lit else (.12,.16,.26),emi=lit),(fx+q*.035,y,1.55+z)))
                for k in(-.2,0.,.2):o.append(box((.13,.025,1.22),tm,(fx+q*.04,y+k,1.55+z)))
                for k in(-.3,.1,.42):o.append(box((.13,.78,.025),tm,(fx+q*.04,y,1.55+z+k)))
                for sg in(-1,1):o.append(box((.04,.42,1.3),tm,(fx+q*.16,y+sg*.68,1.55+z),rot=(0,0,sg*side*.35)))
                if fl==1:
                    o.append(box((.7,1.5,.07),tm,(fx+q*.35,y,.78+z)));o.append(box((.04,1.5,.05),tm,(fx+q*.68,y,1.45+z)))
                    for k in range(11):o.append(box((.03,.03,.66),tm,(fx+q*.68,y-.72+k*.144,1.12+z)))
                    for k in range(5):o.append(sph(.11,mat([(.75,.08,.15),(.8,.35,.05),(.1,.3,.08)][(k+i)%3]),8,loc=(fx+q*.72,y-.6+k*.3,.95+z+.05*math.sin(k*3))))
    # tile roof
    rf=mat((.8,.42,.28),tex=T('RoofingTiles013A'));a=box((2.4,w+.1,.09),rf,(fx+side*.75,y0+w/2,h+.38),rot=(0,-side*.42,0),uvs=1.5);o.append(a)
    for k in range(int(w/.3)):o.append(tube([(fx+q*.42,y0+.15+k*.3,h-.10),(fx+side*.5,y0+.15+k*.3,h+.33)],.075,mat((.42,.17,.09)),6))
    return o
def kneel(loc,yaw,c,veil,s=1.):
    a=[blob([((0,.05,.12),(0,.0,.75),.30,.17),((0,0,.7),(0,.02,1.02),.17,.165),((.16,-.02,.98),(.17,-.24,.74),.075,.06),((-.16,-.02,.98),(-.17,-.24,.74),.075,.06),((.17,-.24,.74),(.03,-.36,.86),.055,.04),((-.17,-.24,.74),(-.03,-.36,.86),.055,.04),((0,.1,.1),(0,.42,.08),.26,.18)],mat(c),.022,5),
       blob([((0,-.03,1.2),(0,-.03,1.24),.115,.12),((0,.04,1.2),(0,.08,.9),.125,.17)],mat(veil),.018,4),blob([((0,-.085,1.17),(0,-.08,1.22),.075,.08)],mat((.45,.27,.17)),.02,3)]
    o=join(a,'kn');o.location=loc;o.rotation_euler=(0,0,yaw);o.scale=(s,)*3;return o
def crib(loc,rot=0,baby=True,s=1.):
    x,y,z=loc;wd=mat((.40,.24,.12));o=[]
    e=[]
    for sx in(-1,1):
        for sg in(-1,1):o.append(box((.05,.05,.72),wd,(sx*.36,sg*.13,.33),rot=(sg*.62,0,0),bev=.006))
        o.append(box((.05,.05,.05),wd,(sx*.36,0,.33)))
    for sg in(-1,1):
        for k in range(3):o.append(box((.92,.022,.095),wd,(0,sg*(.10+.075*k),.36+.085*k),rot=(-sg*.72,0,.01*(k-1)),bev=.004))
    o.append(box((.9,.2,.03),wd,(0,0,.33)))
    st=[(.75,.52,.18),(.85,.62,.25),(.6,.40,.12)]
    r=np.random.RandomState(9);V=[[],[],[]];F=[[],[],[]]
    for i in range(1500):
        k=i%3;a=r.rand()*6.28;p=Vector(((r.rand()-.5)*.9,(r.rand()-.5)*.44,.45+.07*r.rand()));d=Vector((math.cos(a),math.sin(a)*.6,(r.rand()-.45)*.7)).normalized()*(.07+.09*r.rand());w=Vector((-d.y,d.x,.02)).normalized()*.0035;i0=len(V[k]);V[k]+=[p-d-w,p-d+w,p+d+w*.5,p+d-w*.5];F[k].append((i0,i0+1,i0+2,i0+3))
    for i in range(500):
        k=i%3;a=r.rand()*6.28;q=r.rand()**.6*.9;p=Vector((math.cos(a)*q,math.sin(a)*q*.7,.01+.05*r.rand()));b=r.rand()*6.28;d=Vector((math.cos(b),math.sin(b),(r.rand()-.4)*.35))*(.09);w=Vector((-d.y,d.x,0)).normalized()*.004;i0=len(V[k]);V[k]+=[p-d-w,p-d+w,p+d+w*.5,p+d-w*.5];F[k].append((i0,i0+1,i0+2,i0+3))
    for k in range(3):o.append(obj('st',V[k],F[k],mat(st[k])))
    if baby:
        v=[];f=[];n=30
        for j in range(n+1):
            for i in range(n+1):
                x=(i/n-.5)*.86;y_=(j/n-.5)*.62;q=math.exp(-((x-.02)/.2)**2-(y_/.12)**2);v.append((x,y_,.505+.05*q+.012*math.sin(x*42+y_*18)*math.cos(y_*31)+(-.42*max(0,abs(y_)-.23) if 1 else 0)))
        for j in range(n):
            for i in range(n):q=j*(n+1)+i;f.append((q,q+1,q+n+2,q+n+1))
        o.append(obj('bl',v,f,mat((.95,.88,.72)),True))
    a=join(o,'crib');a.location=loc;a.rotation_euler=(0,0,rot);a.scale=(s,)*3;return a
def build():
    S=init()
    grid(5.6,30,2,2,mat((.72,.62,.58),tex=T('Cobble')),uvs=2.2,loc=(0,3,0))
    st=[box((.7,16,.14),mat((.32,.27,.24)),(sx*2.35,6,.07)) for sx in(-1,1)]
    P=[((.95,.72,.32),(.10,.30,.16)),((.85,.86,.82),(.08,.2,.45)),((.32,.58,.68),(.62,.22,.08)),((.9,.42,.32),(.10,.25,.32)),((.95,.9,.75),(.5,.07,.07)),((.55,.72,.42),(.42,.2,.08))]
    y=-3.;
    for sd_,off in((-1,0),(1,3)):
        y=-3.5
        for i,(w,h) in enumerate(((4,5.4),(3.6,3.3),(4.2,5.3),(3.6,5.2))):
            a,b=P[(i+off)%6];st+=colhouse(sd_*2.7,sd_,y,w,h,a,b,i*7+off);y+=w+.05
    # destination house
    hw=mat((.96,.93,.86),tex=T('PaintedPlaster017'));g=mat((.07,.27,.2));Y=12
    for x0,x1,z0,z1 in((-2.8,-.72,0,3.3),(.72,2.8,0,3.3),(-.72,.72,2.3,3.3)):st.append(box((x1-x0,.28,z1-z0),hw,((x0+x1)/2,Y,(z0+z1)/2),uvs=1.6))
    for x in(-.77,.77):st.append(box((.13,.36,2.36),g,(x,Y,1.18),bev=.01))
    st.append(box((1.7,.36,.14),g,(0,Y,2.36),bev=.01))
    for sx in(-1,1):
        st.append(box((.06,.72,2.2),g,(sx*.74,Y-.5,1.12),rot=(0,0,-sx*.18)))
        st.append(box((.95,.32,1.3),g,(sx*1.8,Y,1.5)));st.append(box((.75,.34,1.1),mat((1,.62,.25),emi=True),(sx*1.8,Y,1.5)))
        for k in(-.18,.0,.18):st.append(box((.03,.37,1.1),g,(sx*1.8+k,Y,1.5)))
        st.append(box((1.4,.31,.7),g,(sx*1.85,Y,.35)))
    st.append(box((6.4,2.4,.1),mat((.8,.42,.28),tex=T('RoofingTiles013A')),(0,Y+.7,3.75),rot=(.42,0,0),uvs=1.5))
    for k in range(21):st.append(tube([(-3+k*.3,Y-.42,3.2),(-3+k*.3,Y+.5,3.62)],.075,mat((.42,.17,.09)),6))
    # interior
    w2=mat((.95,.75,.5),tex=T('PaintedPlaster017'))
    st.append(box((6,.2,3.2),w2,(0,Y+5.2,1.6),uvs=1.6))
    for sx in(-1,1):st.append(box((.2,5.2,3.2),w2,(sx*2.5,Y+2.6,1.6),uvs=1.6))
    st.append(box((5.4,5.4,.1),mat((.35,.22,.13)),(0,Y+2.6,3.1)))
    for i in range(7):st.append(box((.12,5.2,.14),mat((.22,.12,.06)),(-2.1+i*.7,Y+2.6,2.98)))
    grid(5.2,5.2,2,2,mat((1,.75,.6),tex=T('WoodFloor051')),uvs=1.5,loc=(0,Y+2.6,.015))
    # niche backing: greenery garland arch & wooden shed
    wd=mat((.33,.19,.09))
    for sx in(-1,1):st.append(box((.12,.12,1.75),wd,(sx*1.15,Y+4.1,.87),bev=.01))
    for sg in(-1,1):st.append(box((1.5,.95,.06),mat((.55,.36,.14)),(sg*.6,Y+4.1,1.98),rot=(0,sg*.5,0)))
    join(st,'st')
    r=np.random.RandomState(2);V=[];F=[]
    for i in range(2600):
        u=r.rand();a=math.pi*u;p=Vector((-1.75*math.cos(a),Y+4.95,.5+2.0*math.sin(a)))+Vector(r.randn(3)*[.07,.05,.07]);d=Vector(r.randn(3)).normalized()*.09;w=d.cross(Vector((0,1,.2))).normalized()*.012;j=len(V);V+=[p-w,p+w,p+d];F.append((j,j+1,j+2))
    obj('gar',V,F,mat((.05,.2,.07)))
    crib((0,Y+3.6,.0),.0,s=1.25);D['c']=(0,Y+3.6,.75)
    # thatch
    V=[];F=[]
    for i in range(2500):
        sg=1 if i%2 else -1;u=r.rand();x=sg*(0+1.3*u);z=2.36-.70*u+.02;p=Vector((x,Y+3.62+r.rand()*.95,z));d=Vector((sg*.86,-.15+.3*r.rand()-.1,-.5+.2*r.rand()))*(.2);w=Vector((0,.008,0));j=len(V);V+=[p-w,p+w,p+d];F.append((j,j+1,j+2))
    obj('th',V,F,mat((.78,.55,.2)))
    for a in(((.42,.42,.36),(.6,.05,.06),(.95,.75,.3),(-1.0,Y+3.0,0),.3),((.34,.34,.45),(.05,.25,.12),(.8,.1,.1),(-1.4,Y+3.5,0),-.2),((.46,.36,.26),(.1,.2,.5),(.95,.85,.6),(1.05,Y+3.0,0),-.4),((.32,.32,.42),(.85,.8,.7),(.7,.05,.05),(1.45,Y+3.55,0),.2),((.26,.26,.24),(.75,.42,.08),(.6,.05,.05),(.72,Y+2.55,0),.6),((.28,.28,.2),(.45,.08,.3),(.95,.8,.4),(-.68,Y+2.5,0),-.5)):gift(*a)
    # velitas with paper faroles
    D['fl']=[];cols=[(1,.35,.12),(1,.75,.2),(.3,.75,.35),(.35,.5,1),(1,.35,.6)];jo=[]
    for sx in(-1,1):
        for i in range(24):
            y=-2.2+i*.58;x=sx*(2.12+.03*math.sin(i*5))
            if i%3==1:
                z=.14;jo.append(lathe([(.10,0),(.13,.30)],mat(cols[(i//3+(sx>0)*2)%5],emi=True),6,False,loc=(x+sx*.12,y,z)));jo.append(lathe([(.132,.30),(.137,.33)],mat((.5,.35,.1)),6,False,loc=(x+sx*.12,y,z)));D['fl'].append((x+sx*.12,y,.33,cols[(i//3+(sx>0)*2)%5]))
            else:
                h=.12+.07*r.rand();jo.append(cyl(.022,h,mat([(.95,.9,.75),(.9,.25,.2),(.95,.8,.3),(.4,.6,.9)][i%4]),10,loc=(x,y,.14)));D['fl'].append((x,y,.14+h+.01,None))
    for x,y in((-.45,Y+2.35),(.42,Y+2.2),(-.95,Y+2.3),(1.0,Y+2.25)):jo.append(cyl(.03,.16,mat((.95,.88,.7)),12,loc=(x,y,0)));D['fl'].append((x,y,.17,None))
    for sx in(-1,1):
        for y in(-1.5,3.2,7.6):jo.append(lantern((sx*2.35,y,2.75),1.25));jo.append(box((.4,.04,.04),mat((.03,.03,.03)),(sx*2.52,y,3.2)))
    jo.append(lantern((0,Y-.35,2.62),1.0))
    for i in range(7):
        y=-1+i*1.9;D.setdefault('w',[]).append(((-2.7,y,4.4),(2.7,y+.8*(-1)**i,4.4)));jo.append(wire(*D['w'][-1],.7))
    join(jo,'can')
def update(t):
    a=t-17.1;P=Pts();u=a/4.6
    q=path([(0,(0,-3.4,1.05)),(1.1,(.15,2.8,1.2)),(2.05,(.0,10.2,1.3)),(2.75,(0,12.9,1.28)),(3.6,(-.12,13.75,1.12)),(4.7,(.10,14.15,1.0))],a);g=path([(0,(0,6,1.5)),(1.1,(0,12,1.45)),(2.05,(0,15.6,1.2)),(3.,(0,15.6,.95)),(4.7,(0,15.6,.92))],a)
    LI=[];y=q[1]
    for i,(x,yy,z,c) in enumerate(D['fl']):
        if yy<y-1.2:continue
        if c is None:
            k=flame(P,(x,yy,z+.01),t,1.,i)
            if yy>y-.8 and i%3==0:LI.append(L((x,yy,z+.12),FIRE,1.0*k,.42,-1,.35))
        else:
            if i%2==1 or yy>11:LI.append(L((x*.93,yy,z+.1),c,.8,.4,-1,.25))
    for sx in(-1,1):
        for yy in(-1.5,3.2,7.6):
            if yy>y-2:LI.append(L((sx*2.2,yy,2.75),WARM,1.7,1.3,-1,.7))
    for n,(p,b) in enumerate(D['w']):
        if p[1]>y-1:
            for j,(pp,c,tw) in enumerate(bulbs(P,p,b,16,.7,t,seed=n,r=.035)):
                if j%8==4:LI.append(L(pp,mix(c,(1,.7,.4),.5),.8,1.1))
    gl=1+.10*math.sin(t*2.3)+.05*math.sin(t*5.1);gl*=1+.7*smooth(3.0,3.9,a)
    c=D['c'];LI+=[L((c[0],c[1]-.02,c[2]+.2),(1,.72,.3),2.9*gl,1.,0,2.2,.35),L((0,14.3,2.4),WARM,.9,1.7,-1,.1),L((0,11.5,2.7),WARM,1.6,1.,-1,.6)]
    [P.add((c[0],c[1]+.02,c[2]+.12),.44*(1-j/9),(1,.72+.02*j,.32+.04*j),.13*gl) for j in range(8)]
    for i in range(46):
        ph=(i*.618+t*.2)%1;an=i*2.4+t*.3+3*math.sin(i*7.);P.add((c[0]+(.12+.5*ph)*math.cos(an),c[1]+.2*math.sin(an),c[2]+.1+ph*(.6+.6*math.sin(i*3.3)**2)),.006,(1,.75,.35),1.3*math.sin(ph*3.14))
    for i in range(26):
        an=math.pi*(i+.5)/26;tw=.6+.4*math.sin(t*3+i*2);P.add((-1.75*math.cos(an),16.82,.5+2*math.sin(an)),.022,BULB[i%5],1.8*tw,1.6)
    dust(P,t,(0,y+2.5,1.5),(4.5,6,3),150,I=.28)
    LI.append(L((-4,-2,12),MOON,.55,14,-1,0,.2))
    return dict(cam=q,tgt=g,lens=20+4*smooth(2.6,4.6,a),roll=.018*math.sin(a*1.3),lights=LI,pts=P,shadows=[((c[0],c[1]-.35,c[2]+1.0),(c[0],c[1]+.1,.3),130,.04,0)],amb_up=(.028,.035,.075),amb_dn=(.045,.03,.02),fog=(.03,.028,.05),fogd=.028,sky=dict(hor=(.10,.075,.19),zen=(.012,.016,.06),stars=1.3,moon=(-.35,1,.62),mcol=(.7,.75,.9),mr=.035),focus=max(2.,min(6.,15.5-y)),dnear=2.,dofpx=7,air=.045,emi=1.7)
