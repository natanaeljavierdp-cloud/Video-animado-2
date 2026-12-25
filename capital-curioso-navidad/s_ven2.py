from eng import *
from human import *
D={}
V0=3.6
def skate(h,side,c,wc):
    """quad skate in rest-pose world coords of foot"""
    i=h.ix['foot.'+side];v=h.full;x0=h.head[i][0];m=(v[:,2]<.09)&(np.sign(v[:,0])==np.sign(x0));y0,y1=v[m,1].min(),v[m,1].max();cx=v[m,0].mean();Ln=y1-y0;b=mat(c);d=mat((.08,.08,.09));o=[]
    o.append(blob([((cx,y1-.06,.055),(cx,y0+.05,.04),.052,.043),((cx,y1-.06,.05),(cx,y1-.055,.165),.056,.069)],b,.012,4))
    o.append(box((.085,Ln+.01,.018),d,(cx,(y0+y1)/2,-.006),bev=.005));o.append(box((.05,Ln*.8,.02),mat((.55,.56,.6)),(cx,(y0+y1)/2,-.028)))
    for k in range(5):o.append(box((.07,.008,.008),mat((.95,.95,.92)),(cx,y1-.115-k*.022,.17-k*.022 if k<4 else .1),rot=(-.6,0,0)))
    o.append(tube([(cx-.055,y1-.055,.168),(cx,y1-.115,.168),(cx+.055,y1-.055,.168),(cx,y1+.002,.168)],.012,mat((.95,.95,.92)),6,True))
    o.append(tube([(cx,y1+.004,.02),(cx,y1+.006,.09),(cx,y1+.012,.17)],.012,mat(wc),6));o.append(tube([(cx+.071*math.cos(q),y1-.055+.071*math.sin(q),.172) for q in np.linspace(0,6.283,17)[:-1]],.011,mat(wc),6,True))
    o.append(cyl(.022,.03,mat((.8,.12,.1)),10,loc=(cx,y0+.012,-.055),rot=(.5,0,0)))
    e=join(o,'skate');wh=[]
    for yy in(y1-.055,y0+.075):
        o2=box((.13,.012,.012),mat((.6,.6,.65)),(cx,yy,-.05));o2.parent=e
        for sx in(-1,1):
            w=lathe([(0,-.018),(.026,-.019),(.031,-.012),(.031,.012),(.026,.019),(0,.018)],mat(wc),36,False);pin=[box((.044,.010,.038),mat((.95,.9,.8)),(0,0,0),parent=w),lathe([(0,-.021),(.011,-.021),(.011,.021),(0,.021)],mat((.7,.7,.75)),10,parent=w)]
            w.parent=e;w.location=(cx+sx*.052,yy,-.058);w.rotation_mode='XYZ';wh.append(w)
    return e,wh
def build():
    init()
    grid(9,120,2,2,mat((1.,1.,1.),tex=T('Asphalt026C')),uvs=2.2,loc=(0,45,0))
    st=[]
    for sx in(-1,1):
        st.append(box((4,120,.16),mat((.34,.33,.34)),(sx*6.5,45,.08)))
    for i in range(24):st.append(box((.14,1.6,.006),mat((.75,.68,.4)),(0,-10+i*4,.004)))
    r=np.random.RandomState(3);cols=[(.85,.6,.38),(.45,.55,.62),(.8,.42,.32),(.75,.72,.6),(.42,.55,.42),(.7,.5,.55)]
    for sx in(-1,1):
        y=-8;i=0
        while y<48:
            w=5+3*r.rand();h=4.5+6*r.rand() if y<34 else 4+2*r.rand();c=cols[r.randint(6)];st.append(box((6,w-.15,h),mat(c,tex=T('PaintedPlaster017')),(sx*9.6,y+w/2,h/2),uvs=3));x=sx*6.6
            st.append(box((.25,w-.1,.18),mat((.8,.78,.72)),(x,y+w/2,h)))
            for fl in range(int(h/2.6)):
                for k in range(3):
                    yy=y+w*(k+.5)/3;lit=r.rand()<.55
                    st.append(box((.12,1.05,1.35),mat((.8,.78,.72)),(x+sx*.02,yy,1.6+fl*2.6)));st.append(box((.16,.85,1.15),mat((1,.66,.3) if lit else (.06,.08,.14),emi=lit),(x+sx*.02,yy,1.6+fl*2.6)));st.append(box((.19,.03,1.15),mat((.3,.25,.2)),(x+sx*.02,yy,1.6+fl*2.6)))
            y+=w
    # church
    Y=52;cw=mat((1.,.94,.80),tex=T('PaintedPlaster017'));tr=mat((.75,.62,.42));em=mat((1,.66,.28),emi=True)
    st.append(box((9,6,8.5),cw,(0,Y+3,4.25),uvs=3))
    for sx in(-1,1):
        st.append(box((3,3.4,12),cw,(sx*5.2,Y+1.4,6),uvs=3))
        for z in(4.2,8.3,12):st.append(box((3.4,3.8,.3),tr,(sx*5.2,Y+1.4,z)))
        st.append(box((1.1,.2,2),em,(sx*5.2,Y-.35,10)));st.append(box((.9,.2,1.7),em,(sx*5.2,Y-.35,6.2)))
        st.append(lathe([(1.75,0),(1.6,.8),(1.0,1.7),(.35,2.3),(.12,3.2),(0,3.3)],mat((.62,.26,.15)),16,loc=(sx*5.2,Y+1.4,12.1)))
        for q in((.12,.12,1.3,0),(.7,.12,.12,.25)):st.append(box(q[:3],em,(sx*5.2,Y+1.4,16+q[3])))
        for x in(1.75,3.4):st.append(cyl(.28,6.8,tr,12,loc=(sx*x,Y-.25,.5),r2=.24))
    st.append(obj('ped',[(-4.6,Y-.3,8.5),(4.6,Y-.3,8.5),(0,Y-.3,11.3),(-4.6,Y+1,8.5),(4.6,Y+1,8.5),(0,Y+1,11.3)],[(0,1,2),(3,5,4),(0,2,5,3),(1,4,5,2)],cw))
    st+= [box((9.6,.5,.35),tr,(0,Y-.2,8.5)),box((9.6,.5,.3),tr,(0,Y-.2,7.4)),box((.16,.16,2.),em,(0,Y,12.3)),box((1.1,.16,.16),em,(0,Y,12.6))]
    st.append(lathe([(0,-.1),(1.,-.1),(1.,.1),(0,.1)],em,24,False,loc=(0,Y-.1,6.)));st.append(box((2.3,.2,3.6),em,(0,Y-.1,2.3)));st.append(lathe([(0,-.1),(1.15,-.1),(1.15,.1),(0,.1)],em,24,False,loc=(0,Y-.1,4.1),rot=(math.pi/2,0,0)))
    for k in range(5):st.append(box((8-k*.6,.5,.14),mat((.6,.57,.5)),(0,Y-2.4+k*.45,.07+k*.12)))
    for sx in(-1,1):
        for y in(2,14,26,38):st.append(tube([(sx*4.9,y,0),(sx*4.9,y,4.6),(sx*4.6,y,5.1),(sx*3.7,y,5.2)],.055,mat((.05,.06,.07)),8));st.append(box((.5,.2,.08),mat((1,.72,.4),emi=True),(sx*3.7,y,5.14)))
    join(st,'city');jo=[];D['w']=[]
    for i in range(9):
        y=3+i*5.2;D['w'].append(((-6.4,y,5.4),(6.4,y+1.5*(-1)**i,5.4)));jo.append(wire(*D['w'][-1],1.0,.01))
    join(jo,'wires')
    # Avila
    rr=np.random.RandomState(12);ph=rr.rand(12)*6.28
    def ridge(x):return 44+15*math.exp(-((x-14)/22)**2)+11*math.exp(-((x+30)/14)**2)+sum(3.2/(1+k)*math.sin(x*.05*(1.75**k)+ph[k]) for k in range(8))
    v=[];f=[];nx=170
    for j in range(16):
        for i in range(nx+1):
            x=(i/nx-.5)*260;u=j/15;z=ridge(x)*u**1.15+(1.8*math.sin(x*.28+j*1.1)+1.1*math.sin(x*.61-j*1.7))*u*(1-u)*2.6;v.append((x,95+u*55-7*abs(math.sin(x*.11+u*2))*(1-u),z-1))
    for j in range(15):
        for i in range(nx):a=j*(nx+1)+i;f.append((a,a+1,a+nx+2,a+nx+1))
    obj('avila',v,f,mat((.16,.27,.25)),True)
    # people: (x,y,targets,colors,height,phase,skate col)
    M='caucasian-male-young';Fm='caucasian-female-young'
    spec=[(-.42,0.,Fm,dict(top=(.62,.07,.09),legs=(.07,.10,.2),skin=(.50,.31,.21),hair=(.05,.03,.02)),1.64,0.,(.93,.92,.88),(.95,.45,.1)),
          (.75,1.3,M,dict(top=(.80,.55,.13),legs=(.10,.09,.09),skin=(.36,.21,.13),hair=(.02,.015,.01)),1.76,.45,(.12,.13,.15),(.15,.6,.85)),
          (-1.35,2.4,M,dict(top=(.12,.32,.42),legs=(.22,.18,.13),skin=(.55,.36,.25),hair=(.09,.05,.03)),1.73,.7,(.5,.08,.08),(.9,.85,.3)),
          (.12,3.7,Fm,dict(top=(.75,.72,.66),legs=(.30,.06,.12),skin=(.43,.26,.17),hair=(.03,.02,.015)),1.62,.2,(.1,.35,.5),(.95,.4,.5)),
          (1.75,3.3,M,dict(top=(.20,.42,.2),legs=(.05,.07,.13),skin=(.50,.32,.22),hair=(.03,.02,.015)),1.8,.9,(.85,.85,.85),(.3,.8,.4))]
    D['p']=[]
    for x,y,tg,c,h,p0,sc,wc in spec:
        o={k:mat(v) for k,v in c.items()};o['shoes']=mat(sc);o['noshoe']=1;o['hem']=.525;o['hairz']=.835 if tg==Fm else .87;H=Human([(tg,1.)],o,h,puff=.014);D['p'].append((H,x,y,p0,skate(H,'L',sc,wc),skate(H,'R',sc,wc)))
def stride(H,ph,x,y,wheel,sl,sr,z0=.09):
    """ph in cycles"""
    P={};s=math.sin(2*math.pi*ph);c=math.cos(2*math.pi*ph)
    for sd_,k in(('L',s),('R',-s)):
        sg=1 if sd_=='L' else -1;push=max(0,k);st=max(0,-k)
        hip=-.42-.14*st+.62*push;knee=.60+.10*st-.18*push;ab=-sg*(.05+.34*push)  # abduct
        P['upperleg01.'+sd_]=ry(ab)@rx(hip);P['lowerleg01.'+sd_]=rx(knee);P['foot.'+sd_]=rx(-(hip+knee)-.32+.35*push)@ry(-ab*.8)
        P['upperarm01.'+sd_]=rx(.55*k-.1)@ry(sg*.62);P['lowerarm01.'+sd_]=rx(-.5-.3*max(0,-k))
        P['foot.'+sd_]=ry(-ab*.9)@rx(-(hip+knee)+.30*push)
    P['spine05']=rx(.20);P['spine03']=rx(.14)@rz(.10*s);P['spine01']=rx(.06);P['neck01']=rx(-.22);P['root']=ry(.05*s)
    H.pose(P,(x,y,0),math.pi)
    lo=min((H.Tg[H.ix['foot.'+q]]+H.Rg[H.ix['foot.'+q]]@np.array([0,yo,-H.head[H.ix['foot.'+q]][2]]))[2] for q in 'LR' for yo in(-.14,.05))
    dz=z0-lo;H.pose(P,(x,y,dz),math.pi)
    for q,(e,wh) in(('L',sl),('R',sr)):
        i=H.ix['foot.'+q];R_=H.Rg[i];T_=H.Tg[i]-R_@H.head[i];m=Matrix.Identity(4)
        for a in range(3):
            for b in range(3):m[a][b]=R_[a,b]
            m[a][3]=T_[a]
        e.matrix_world=m
        for w in wh:w.rotation_euler=(wheel,0,0);
for_wheel=None
def update(t):
    a=t-23.7;ta=frozen(t,27.26,27.72)-23.7;P=Pts();adv=V0*ta
    for H,x,y,p0,sl,sr in D['p']:
        xx=x+.12*math.sin(2*math.pi*(ta/1.25+p0));stride(H,ta/1.25+p0,xx,y+adv+.12*math.sin(ta*1.7+p0*5),0,sl,sr)
        for e,wh in(sl,sr):
            for w in wh:w.matrix_basis=Matrix.Translation(w.location)@Matrix.Rotation(-adv/.031,4,'X')@Matrix.Rotation(math.pi/2,4,'Y') if False else Matrix.Translation(w.location)@Matrix.Rotation(-adv/.031*.37,4,'X')@Matrix.Rotation(math.pi/2,4,'Y')
    yb=adv
    q=path([(0,(.35,-1.15,.15)),(1.2,(.12,-1.0,.17)),(2.4,(.30,-1.75,.32)),(3.56,(.22,-2.7,.62)),(4.6,(.5,-3.0,.85))],a);g=path([(0,(-.36,.5,.09)),(1.2,(-.05,1.8,.42)),(2.6,(.1,4,1.0)),(3.56,(.1,5,1.35)),(4.6,(.1,5,1.45))],a)
    y=q[1]+yb;LI=[L((0,47.5,5),(1,.62,.28),4,5,-1,.25),L((-5.2,49,9),(1,.62,.28),3.2,3.5,-1,.1),L((5.2,49,9),(1,.62,.28),3.2,3.5,-1,.1),L((-9,-14,20),(.45,.55,1.),.5,30,-1,0,.2)]
    n=0
    for sx in(-1,1):
        for yy in(2,14,26,38):
            if yy>y-4:LI.append(L((sx*3.7,yy,4.95),(1,.6,.28),2.6,2.7,-1,.45))
    ky=y+3.6
    LI.append(L((1.7,ky+3.2,4.0),(1,.66,.34),4.6,3.6,0,0,.05));LI.append(L((-1.4,y-.6,1.2),(.5,.62,1.),.9,2.4))
    for i,(p,b) in enumerate(D['w']):
        if p[1]>y:
            for j,(pp,c,tw) in enumerate(bulbs(P,p,b,22,1.0,t,seed=i,r=.045)):
                if j%11==5:LI.append(L(pp,mix(c,(1,.7,.4),.4),.9,1.5))
    for k in range(3):P.add((0,51.5,12.5),.5+.5*k,(1,.7,.35),.12)
    dust(P,t,(0,y+2.5,1.),(4,5,2),130,I=.3)
    F=dict(cam=(q[0],y,q[2]),tgt=(g[0],g[1]+yb,g[2]),lens=22+7*(1-smooth(0,1.3,a)),roll=.05*math.sin(a*1.4),lights=LI,pts=P,shadows=[((1.7,ky+3.2,4.6),(0,ky-1.2,.2),85,.03,0)],amb_up=(.06,.085,.17),amb_dn=(.03,.03,.045),fog=(.10,.12,.24),fogd=.011,sky=dict(hor=(.55,.34,.36),zen=(.035,.06,.20),stars=.7),focus=1.6+1.3*smooth(1,3,a),dnear=.8,dfar=11,dofpx=8,air=.05,emi=1.8,spec=.4)
    if t>27.26:F['expo']=1+.6*math.exp(-(t-27.26)*9)
    return F
