from eng import *
D={}
def santa():
    red=mat((.022,.003,.004));w=mat((.07,.07,.085));bl=mat((.01,.01,.012))
    a=[blob([((0,0,.55),(0,0,1.05),.36,.40),((0,0,1.05),(0,0,1.42),.38,.24),((-.2,0,.1),(-.17,0,.6),.13,.17),((.2,0,.1),(.17,0,.6),.13,.17),((.28,0,1.36),(.52,-.05,1.05),.13,.11),((.52,-.05,1.05),(.44,-.1,1.32),.1,.09),((-.28,0,1.36),(-.5,-.05,1.08),.13,.11),((-.5,-.05,1.08),(-.42,-.25,.92),.1,.09)],red,.035,5),
       blob([((0,-.02,1.62),(0,-.02,1.68),.15,.15)],mat((.05,.03,.025)),.03),
       blob([((0,-.1,1.52),(0,-.17,1.28),.15,.07),((-.1,-.08,1.58),(.1,-.08,1.58),.08,.08)],w,.025,4),
       blob([((0,0,1.74),(.02,0,1.92),.165,.10),((.02,0,1.92),(.16,0,2.0),.095,.06),((.16,0,2.0),(.27,0,1.90),.055,.035)],red,.02,3),
       sph(.065,w,14,loc=(.3,0,1.87)),lathe([(.15,-.04),(.2,-.03),(.21,.01),(.2,.05),(.15,.06)],w,20,loc=(0,0,1.75)),
       lathe([(.36,-.05),(.42,-.04),(.42,.04),(.36,.05)],bl,20,loc=(0,0,.95)),
       blob([((.45,.15,1.25),(.5,.3,1.1),.2,.38),((.5,.3,1.1),(.45,.3,.85),.38,.32)],mat((.04,.025,.015)),.04)]
    return join(a,'santa')
def tree(loc,h=2.3):
    r=np.random.RandomState(1);g=[mat((.03,.13,.05)),mat((.045,.18,.06)),mat((.025,.10,.045))];V=[[],[],[]];F=[[],[],[]];tips=[]
    for lay in range(26):
        u=lay/25;z=.28+(h-.3)*u;R=(.95*(1-u)**.9+.05);n=int(8+22*(1-u))
        for k in range(n):
            a=6.283*k/n+r.rand()*.5+lay;Ln=R*(.8+.3*r.rand());d=Vector((math.cos(a),math.sin(a),0));s=Vector((-d.y,d.x,0))
            for j in range(9):
                q=(j+1)/9;b=d*Ln*q+Vector((0,0,z-.28*Ln*q*q+.05*q));
                for sg in(-1,1,0):
                    t=b+s*sg*.075*(1.25-q)+d*.075+Vector((0,0,.05 if sg==0 else -.015));kk=(k+j)%3;i0=len(V[kk]);wv=s*.012+Vector((0,0,.008))
                    V[kk]+=[b-wv,b+wv,t];F[kk].append((i0,i0+1,i0+2))
            if r.rand()<.55:tips.append(tuple(d*Ln*(.93)+Vector((0,0,z-.24*Ln-.03))+Vector(loc)))
    o=[obj('t',V[k],F[k],g[k],loc=loc) for k in range(3)];o.append(cyl(.06,h*.8,mat((.12,.07,.04)),8,loc=loc))
    bc=[(.7,.05,.05),(.85,.55,.12),(.75,.75,.8),(.1,.2,.6)]
    for i,p in enumerate(tips[::3]):o.append(sph(.045,mat(bc[i%4]),12,loc=(p[0],p[1],p[2]-.05)))
    star=[];f=[]
    for i in range(10):
        a=math.pi*i/5+math.pi/2;q=.17 if i%2==0 else .07;star.append((q*math.cos(a),0,q*math.sin(a)))
    star+=[(0,-.05,0),(0,.05,0)]
    for i in range(10):f+=[(i,(i+1)%10,10),((i+1)%10,i,11)]
    o.append(obj('star',star,f,mat((1,.75,.25),emi=True),loc=(loc[0],loc[1],loc[2]+h+.1)))
    return join(o,'tree'),tips
def build():
    init();pl=mat((1.,.72,.5),tex=T('PaintedPlaster017'));wd=mat((.32,.17,.09));wh=mat((.75,.68,.58))
    grid(9,8,2,2,mat((.9,.62,.42),tex=T('WoodFloor051')),uvs=1.6,loc=(0,0,0))
    st=[]
    # back wall y=3 with window hole x[-.95,1.05]? centred .35
    X0,X1,Z0,Z1=-.55,1.25,.75,2.65
    def wall(x0,x1,z0,z1):st.append(box((x1-x0,.2,z1-z0),pl,((x0+x1)/2,3.1,(z0+z1)/2),uvs=1.5))
    wall(-4.5,X0,0,3.4);wall(X1,4.5,0,3.4);wall(X0,X1,0,Z0);wall(X0,X1,Z1,3.4)
    st.append(box((.2,8,3.4),pl,(-3.2,0,1.7),uvs=1.5));st.append(box((.2,8,3.4),pl,(3.4,0,1.7),uvs=1.5));st.append(box((9,8,.1),mat((.4,.28,.18)),(0,0,3.45)))
    for i in range(8):st.append(box((.14,8,.16),wd,(-3+i*.9,0,3.33)))
    st.append(box((9,.05,.14),wd,(0,2.98,.07)))
    for x in(X0,X1,X0+.32,X1-.32):st.append(box((.07,.14,Z1-Z0+.1),wh,(x,3.0,(Z0+Z1)/2),bev=.01))
    for z in(Z0,Z1,Z0+(Z1-Z0)*.86):st.append(box((X1-X0+.14,.14,.07),wh,((X0+X1)/2,3.0,z),bev=.01))
    st.append(box((X1-X0+.4,.3,.05),wh,((X0+X1)/2,2.9,Z0-.05),bev=.01))
    # curtains
    for sx,x0 in((-1,X0-.35),(1,X1-.1)):
        v=[];f=[];n=40
        for i in range(n+1):
            for j in range(13):
                u=i/n;w=j/12;gx=x0+.45*(u-.5)*(1-.45*math.exp(-((w-.42)/.16)**2))+.22;v.append((gx,2.86+.05*math.sin(u*38)*(1-.3*w),.35+2.45*w))
        for i in range(n):
            for j in range(12):a=i*13+j;f.append((a,a+13,a+14,a+1))
        st.append(obj('cur',v,f,mat((.55,.08,.08)),True))
    st.append(tube([(X0-.6,2.86,2.83),(X1+.6,2.86,2.83)],.02,mat((.4,.25,.1)),8))
    # sofa, table, pictures
    sf=mat((.16,.26,.3));
    for s,l in(((1.7,.8,.35),(2.35,1.5,.3)),((1.7,.22,.8),(2.35,1.95,.55)),((.2,.85,.55),(1.45,1.5,.42)),((.2,.85,.55),(3.25,1.5,.42))):st.append(box(s,sf,l,bev=.07))
    st.append(box((.42,.14,.4),mat((.7,.2,.12)),(1.85,1.72,.68),rot=(-.25,0,.1),bev=.05));st.append(box((.42,.14,.4),mat((.8,.6,.2)),(2.6,1.72,.68),rot=(-.25,0,-.1),bev=.05))
    for x,z,w,h,c in((2.0,2.0,.45,.6,(.2,.4,.35)),(2.6,2.15,.4,.32,(.6,.35,.15)),(2.6,1.72,.4,.32,(.25,.2,.45))):st+= [box((w,.05,h),mat((.25,.14,.07)),(x,2.97,z)),box((w-.08,.06,h-.08),mat(c),(x,2.96,z))]
    st.append(lathe([(0,.0),(1.35,0),(1.35,.012),(0,.012)],mat((.45,.1,.08)),48,False,loc=(-.6,.9,0)));st.append(lathe([(0,.0),(1.1,0),(1.1,.014),(0,.014)],mat((.75,.55,.3)),48,False,loc=(-.6,.9,0)));st.append(lathe([(0,.0),(1.0,0),(1.,.016),(0,.016)],mat((.45,.1,.08)),48,False,loc=(-.6,.9,0)))
    join(st,'room')
    D['tree'],D['tips']=tree((-1.55,1.75,0),2.45)
    for a in(((.42,.42,.36),(.6,.05,.06),(.95,.75,.3),(-1.0,1.0,0),.3),((.34,.34,.5),(.05,.25,.12),(.8,.1,.1),(-1.75,.75,0),-.2),((.5,.34,.22),(.9,.85,.75),(.7,.05,.05),(-.45,1.5,0),.5),((.26,.26,.26),(.1,.2,.5),(.9,.85,.7),(-.62,.72,0),.8),((.36,.36,.3),(.8,.5,.1),(.6,.05,.05),(-2.3,1.0,0),.1),((.5,.5,.42),(.55,.05,.05),(.95,.8,.4),(-1.0,-1.35,0),.35),((.3,.3,.3),(.08,.3,.15),(.95,.8,.4),(-.52,-1.2,0),-.3)):gift(*a)
    palm((2.2,7,-1),5,(-.5,0),2,1.1);palm((-1.6,8.5,-1),5.5,(.4,0),5,1.2)
    grid(20,14,2,2,mat((.05,.09,.05)),loc=(0,10.5,-.3))
    s=santa();s.location=(.32,3.85,.42);s.rotation_euler=(0,0,-.35);s.scale=(.95,)*3
    bpy.context.view_layer.update();D['s']=s
    # explode faces
    me=s.data;tri=[];mi=[]
    for p in me.polygons:
        tri.append([tuple(s.matrix_world@me.vertices[i].co) for i in p.vertices]);mi.append(p.material_index)
    V=[];F=[];own=[];M=len(tri)
    for i,q in enumerate(tri):
        F.append(tuple(range(len(V),len(V)+len(q))));V+=q;own+=[i]*len(q)
    ex=obj('ex',V,F,list(me.materials),False);ex.data.polygons.foreach_set('material_index',mi)
    D['V']=np.array(V);D['own']=np.array(own);D['ctr']=np.array([np.mean(q,0) for q in tri]);D['ex']=ex;ex.hide_render=True
    r=np.random.RandomState(4);c=D['ctr'];D['td']=.1+.55*(1-(c[:,2]-c[:,2].min())/np.ptp(c[:,2]))*.8+.2*r.rand(M);D['rv']=r.randn(M,3)*[.35,.25,.35]+[.25,-.35,.45]
HIT=15.04
def update(t):
    a=t-10.1;P=Pts();F={}
    k=smooth(0,6.3,a);kk=a/6.3
    F['cam']=path([(0,(-.55,-3.3,.62)),(2.2,(-.05,-1.75,1.0)),(4.6,(.42,-.55,1.42)),(6.4,(.36,.35,1.6))],a);F['tgt']=path([(0,(-.35,3,1.25)),(2.4,(.15,3,1.5)),(6.4,(.34,3.2,1.62))],a);F['lens']=21+5*kk;F['roll']=.02*math.sin(a*.8)
    LI=[L((.35,5.2,2.6),MOON,2.6,2.2,0,.0,.1),L((-.6,4.8,2.3),(.6,.75,1.),3.5,1.1,-2,.9,.0),L((1.4,4.8,2.2),(.6,.75,1.),3.5,1.1,-2,.9,.0),L((.35,4.9,2.6),(.6,.75,1.),2.2,1.1,-2,.6,.0),L((-1.5,.6,1.6),GOLD,1.35,1.5,-1,.12,.3),L((-.9,1.2,.6),WARM,.8,1.0),L((2.5,.9,2.3),WARM,1.0,1.7,1,.25),L((-.5,-1.6,2.4),WARM,.28,2.)]
    for i,p in enumerate(D['tips'][::2]):
        c=BULB[i%5];tw=.55+.45*math.sin(t*2.6+i*1.9);P.add(p,.02,c,2.2*tw,2.2)
        if i%7==0:LI.append(L((p[0],p[1]-.1,p[2]),c,.55*tw,.4,-1,.25))
    P.add((-1.55,1.7,2.55),.12,GOLD,.7)
    for q in((-.62,2.9,2.72,1.32,2.9,2.72),(-.62,2.9,.72,-.62,2.9,2.72),(1.32,2.9,.72,1.32,2.9,2.72)):
        for p,c,tw in bulbs(P,q[:3],q[3:],11,.06 if q[2]==q[5] else 0,t,seed=int(q[0]*3),r=.017)[::4]:LI.append(L((p[0],p[1]-.12,p[2]),c,.5*tw,.3,-1,.15))
    dust(P,t,(.2,1.2,1.4),(3.5,5,2.6),190,I=.3)
    s=D['s'];ex=D['ex'];ta=frozen(t,HIT,HIT+.3)-10.1
    if t<HIT+.3:
        s.hide_render=False;ex.hide_render=True;s.location=(.62-.3*smooth(.3,3.2,ta),3.85,.42+.018*math.sin(ta*2.2));s.rotation_euler=(0,.025*math.sin(ta*1.6),-.55+.35*smooth(.5,3.5,ta))
    else:
        s.hide_render=True;ex.hide_render=False;q=t-HIT-.3;sc=np.clip(1-(q-D['td'])/.16,0,1);C=D['ctr'];o=D['own'];ex.data.vertices.foreach_set('co',(C[o]+(D['V']-C[o])*sc[o][:,None]).astype(np.float32).ravel());ex.data.update()
        ag=q-D['td'];al=np.where(ag>0)[0]
        for i in al[::max(1,len(D['td'])//4500)]:
            g=ag[i];l=1-g/1.3
            if l>0:
                v=D['rv'][i];p=C[i]+v*g*(1.1-.3*g)+[.05*math.sin(i+g*5),0,.1*g*g];P.add(p,.008,(1,.72,.32),1.7*l*l,1.3)
        LI.append(L((.32,3.3,1.5),GOLD,3.2*math.exp(-((q-.35)/.35)**2),1.3,-1,.7))
    if t>HIT:F['expo']=1+.7*math.exp(-(t-HIT)*9)
    F.update(lights=LI,pts=P,shadows=[((.9,8.5,4.6),(.3,1.2,.4),38,.05,0),((2.5,.9,2.6),(-.3,1.4,0),110,.04,0)],amb_up=(.05,.04,.05),amb_dn=(.05,.03,.02),fog=(.012,.014,.03),fogd=.03,sky=dict(hor=(.045,.085,.24),zen=(.012,.022,.08),moon=(-.12,1,.36),mcol=(.8,.9,1.),mr=.05,stars=1.),focus=4.6 if a<1 else max(1.8,3.9-F['cam'][1]),dofpx=8,air=.05,emi=2.4)
    return F
