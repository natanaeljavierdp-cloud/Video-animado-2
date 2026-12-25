from eng import *
D={}
def archwall(L_,n,h,m,trim,z0=2.2,th=.35,r=None):
    """wall along +x centred, arches; returns objs in local coords"""
    o=[];p=L_/n;r=r or p*.38
    for i in range(n):
        cx=-L_/2+p*(i+.5);v=[];f=[];K=18
        for k in range(K+1):
            a=math.pi*k/K;x=cx-r*math.cos(a);z=z0+r*math.sin(a);xt=cx-p/2+p*k/K
            v+=[(x,-th/2,z),(xt,-th/2,h),(x,th/2,z),(xt,th/2,h)]
        for k in range(K):a=k*4;f+=[(a,a+4,a+5,a+1),(a+2,a+3,a+7,a+6),(a,a+2,a+6,a+4)]
        j=len(v);
        for sx in(-1,1):
            j=len(v);x0=cx+sx*r;x1=cx+sx*p/2;v+=[(x0,-th/2,z0),(x1,-th/2,z0),(x1,-th/2,h),(x0,th/2,z0),(x1,th/2,z0),(x1,th/2,h)];f+=[(j,j+1,j+2),(j+3,j+5,j+4)]
        a=obj('aw',v,f,m);boxuv(a.data,1.8);o.append(a)
        o.append(tube([(cx-(r+.05)*math.cos(math.pi*k/K),-th/2-.02,z0+(r+.05)*math.sin(math.pi*k/K)) for k in range(K+1)],.055,trim,6))
    for i in range(n+1):
        x=-L_/2+p*i;w=(p-2*r)
        o.append(cyl(w*.36,z0-.35,m,16,loc=(x,0,.25)));o.append(box((w*.95,w*.95,.25),trim,(x,0,.125),bev=.02));o.append(box((w*.95,w*.95,.14),trim,(x,0,z0-.06),bev=.02))
    o.append(box((L_,th+.2,.16),trim,(0,0,h+.05)));return o
def picado(p0,p1,n,sag,seed,W=.42,H=.32):
    r=np.random.RandomState(seed);cols=[(.92,.10,.42),(.98,.50,.04),(.12,.62,.28),(.10,.42,.85),(.95,.82,.10),(.50,.12,.62),(.85,.09,.09)];out=[]
    d=Vector(p1)-Vector(p0);ax=d.normalized();NX,NY=20,15
    for i in range(n):
        u=(i+.5)/n;c=Vector(p0).lerp(Vector(p1),u);c.z-=sag*4*u*(1-u);typ=(i+seed)%3;v=[];f=[]
        for y in range(NY+1):
            for x in range(NX+1):v.append((ax*((x/NX-.5)*W))+Vector((0,0,-y/NY*H)))
        for y in range(NY):
            for x in range(NX):
                X=(x+.5)/NX*2-1;Y=(y+.5)/NY*2-1;q=math.hypot(X*1.2,Y);an=math.atan2(Y,X*1.2);hole=False
                if typ==0:hole=(.28<q<.62 and math.cos(8*an)>.15) or q<.12
                elif typ==1:hole=abs(abs(X)+abs(Y)-.55)<.11 or (abs(X)+abs(Y)<.22) or (abs(X)>.72 and abs(Y)>.5 and (x+y)%2)
                else:
                    s=.42+.16*math.cos(5*(an+1.57));hole=q<s and q>s*.45 or (abs(X)>.75 and (y%4)<2)
                if y>=NY-3 and ((x//2)%2) and y>NY-3+0:hole=True
                if y<1 or x<1 or x>=NX-1:hole=False if y<NY-3 else hole
                if not hole:a=y*(NX+1)+x;f.append((a,a+1,a+NX+2,a+NX+1))
        o=obj('pp',v,f,mat(cols[(i*2+seed)%7]));o.location=c;o.rotation_mode='QUATERNION';o.rotation_quaternion=(1,0,0,0);out.append((o,ax.copy(),r.rand()*6.28))
    out.append(None);wire(p0,p1,sag,.006,(.5,.45,.35));return out[:-1]
CN=[(.95,.10,.45),(1.,.55,.05),(.10,.60,.80),(.98,.85,.12),(.55,.12,.68),(.15,.68,.25),(.92,.12,.10)]
def cone(i):
    c=CN[i];wht=(.95,.92,.86);r0,Ln=.155,.56;o=[]
    for k in range(9):
        u=k/9;u2=(k+1.25)/9;o.append(lathe([(r0*(1-u)+.012,.27+Ln*u),(r0*(1-min(u2,1))+.028,.27+Ln*min(u2,1))],mat([c,wht,CN[(i+3)%7]][k%3]),22))
    r=np.random.RandomState(i);v=[];f=[]
    for k in range(16):
        a=k*.39;p=Vector((.012*math.cos(a),.012*math.sin(a),.27+Ln));d=Vector((math.cos(a)*.5,math.sin(a)*.5,1)).normalized()
        for q in range(4):
            z=p+d*.055*q+Vector((math.cos(a),math.sin(a),0))*.012*q*q*.4;w=Vector((-math.sin(a),math.cos(a),0))*.006;v+=[z-w,z+w]
        j=len(v)-8
        for q in range(3):f.append((j+q*2,j+q*2+1,j+q*2+3,j+q*2+2))
    o.append(obj('ts',v,f,mat(CN[(i+1)%7])));return join(o,'cone')
C=(0,1.2,2.55)
def build():
    init();grid(16,16,2,2,mat((.92,.50,.32),tex=T('Tiles101')),uvs=2.2,loc=(0,2,0))
    wl=mat((1.,.60,.26),tex=T('PaintedPlaster017'));tr=mat((.70,.30,.16));bl=mat((.16,.28,.55));st=[]
    for sx,rot,loc,Ln,n in((0,0,(0,6.2,0),9.6,4),(-1,math.pi/2,(-4.4,1.6,0),9.6,4),(1,-math.pi/2,(4.4,1.6,0),9.6,4)):
        g=join(archwall(Ln,n,3.9,wl,tr),'aw');g.location=loc;g.rotation_euler=(0,0,rot);st.append(g)
    st.append(box((14,.2,4),mat((.62,.16,.12),tex=T('PaintedPlaster017')),(0,8.6,2),uvs=2));st.append(box((14,3,.12),mat((.3,.18,.1)),(0,7.6,3.95)))
    for sx in(-1,1):st.append(box((.2,14,4),mat((.62,.16,.12),tex=T('PaintedPlaster017')),(sx*6.8,2,2),uvs=2))
    for x in(-2.4,0,2.4):st.append(box((.95,.1,2.2),mat((.2,.1,.05)),(x,8.45,1.1)));st.append(box((.6,.12,.9),mat((1,.62,.25),emi=True),(x,8.44,1.5)))
    # second floor + balustrade
    st.append(box((9.8,.3,1.9),wl,(0,6.6,4.95),uvs=2))
    for x in(-3.6,-1.2,1.2,3.6):st.append(box((.8,.34,1.2),tr,(x,6.55,4.95)));st.append(box((.62,.36,1.0),mat((1,.62,.25),emi=True),(x,6.55,4.95)))
    st.append(box((10.2,.9,.12),mat((.8,.42,.28),tex=T('RoofingTiles013A')),(0,6.4,6.05),rot=(.35,0,0),uvs=1.5))
    # pots with nochebuena
    r=np.random.RandomState(5);D['pt']=[]
    for x,y,s in((-3.3,4.9,1.),(3.3,4.9,1.),(-3.5,1.2,1.1),(3.5,1.0,1.1),(-1.5,-.9,.8),(1.75,-.7,.85),(-1.2,5.4,.8),(1.2,5.4,.8)):
        st.append(lathe([(.0,0),(.17,0),(.27,.2),(.29,.34),(.24,.42),(.29,.46),(.27,.46),(.22,.42),(0,.40)],mat([(.16,.3,.62),(.70,.30,.16),(.85,.65,.2)][int(abs(x*3))%3]),24,loc=(x,y,0),sc=(s,s,s)))
        V=[];F=[];V2=[];F2=[]
        for k in range(20):
            a=r.rand()*6.28;q=.30*r.rand()**.5;c=Vector((q*math.cos(a),q*math.sin(a),.62+.22*(1-q/.3)+.06*r.rand()))
            for ly,(n,l,vv,ff) in enumerate(((7,.14,V,F),(6,.18,V2,F2))):
                for j in range(n):
                    b=j*6.283/n+a;d=Vector((math.cos(b),math.sin(b),.12-.55*ly)).normalized();w=Vector((-math.sin(b),math.cos(b),0))*.034;i0=len(vv);c2=c-Vector((0,0,.03*ly));vv+=[c2,c2+d*l*.5-w,c2+d*l,c2+d*l*.5+w];ff.append((i0,i0+1,i0+2,i0+3))
        for vv,ff,cc in((V,F,(.85,.04,.05)),(V2,F2,(.07,.26,.08))):st.append(obj('nb',vv,ff,mat(cc),loc=(x,y,0),sc=(s,s,s)))
    join(st,'patio')
    D['pp']=[]
    for i,(y,z) in enumerate(((-.9,3.45),(.35,3.75),(2.3,3.7),(3.6,3.85),(4.9,3.75))):D['pp']+=picado((-4.3,y,z),(4.3,y+(.5 if i%2 else -.4),z),15,.42,i)
    jo=[];D['fl']=[];D['lan']=[]
    for i in range(16):
        a=math.pi*(i+.5)/16;x,y=2.9*math.cos(a),1.6+2.9*math.sin(a);h=.12+.1*r.rand();jo.append(cyl(.035,h,mat((.95,.88,.7)),12,loc=(x,y,0)));D['fl'].append((x,y,h+.01))
    for x,y in((-.95,-1.35),(-.72,-1.15),(.9,-1.3),(1.12,-1.05)):h=.16+.08*r.rand();jo.append(cyl(.03,h,mat((.95,.88,.7)),12,loc=(x,y,0)));D['fl'].append((x,y,h+.01))
    for x in(-2.4,0,2.4):jo.append(lantern((x,5.8,2.6),1.5));D['lan'].append((x,5.7,2.8))
    for sx in(-1,1):
        for y in(.4,2.8):jo.append(lantern((sx*4.0,y,2.6),1.5));D['lan'].append((sx*3.9,y,2.8))
    join(jo,'can')
    # pinata
    D['root']=empty((0,1.2,4.6));D['cones']=[]
    R=empty((0,0,C[2]-4.6),D['root']);D['R']=R
    for i in range(7):
        a=2*math.pi*i/7;q=cone(i);d=Vector((math.sin(a),-.22 if i%2 else .1,math.cos(a))).normalized();q.parent=R;q.rotation_mode='QUATERNION';q.rotation_quaternion=d.to_track_quat('Z','Y');D['cones'].append((q,d))
    # ball fragments
    D['fr']=[];n1,n2=6,9
    for i in range(n1):
        for j in range(n2):
            v=[];f=[];K=5
            for a in range(K+1):
                for b in range(K+1):
                    th=math.pi*(i+a/K)/n1;ph=2*math.pi*(j+b/K)/n2;v.append((.30*math.sin(th)*math.cos(ph),.30*math.sin(th)*math.sin(ph),.30*math.cos(th)))
            c=Vector(np.mean(v,0));v=[Vector(q)-c for q in v]
            for a in range(K):
                for b in range(K):q=a*(K+1)+b;f.append((q,q+1,q+K+2,q+K+1))
            o=obj('fr',v,f,mat(CN[(i*2+j//3)%7] if i%2 else (.95,.92,.86)),True,parent=R);o.location=c;D['fr'].append((o,c.copy(),r.randn(3),r.rand(3)*6))
    D['rope']=cyl(.012,1.8,mat((.7,.6,.42)),6,loc=(0,0,C[2]-4.6+.28),parent=D['root'])
    # candies
    cc=[(.95,.08,.12),(.98,.62,.05),(.12,.65,.3),(.1,.45,.9),(.95,.3,.6),(.98,.9,.3),(.6,.2,.75)]
    pro=[]
    for i,c in enumerate(cc):
        a=sph(.03,mat(c),12);b=sph(.0302,mat((.95,.93,.9)),12);b.scale=(1.01,.36,1.01);t=[a,b]
        for sg in(-1,1):t.append(lathe([(.006,0),(.026,.026),(.02,.03)],mat(c),10,rot=(sg*-math.pi/2,0,0),loc=(0,sg*.026,0)))
        j=join(t,'candy');j.hide_render=True;pro.append(j)
    pn=lathe([(0,-.05),(.016,-.045),(.022,-.025),(.014,0),(.022,.028),(.015,.045),(0,.05)],mat((.68,.45,.2)),10);pn.hide_render=True
    D['cd']=[]
    for i in range(190):
        o=dup(pro[i%7] if i%5 else pn);o.scale=(1.25,)*3
        tow=i%3==0;v=Vector((r.randn()*.75,(-1.9-1.7*r.rand()) if tow else r.randn()*.8-.35,1.2+1.6*r.rand() if tow else r.randn()*.8+.5))
        D['cd'].append((o,Vector(r.randn(3)*.09),v,r.rand(3)*6.28,(r.rand(3)-.5)*11))
    D['stick']=join([cyl(.022,1.5,mat((.45,.28,.13)),10)]+[tube([(0.024*math.cos(k*.5),0.024*math.sin(k*.5),.1+k*.03) for k in range(46)],.012,mat((.9,.1,.35)),5)],'stick')
HIT=32.36
def update(t):
    a=t-29.0;P=Pts();LI=[];hit=t>=HIT;g=(t-HIT)
    sw=.34*math.sin(2*math.pi*(t-29.2)/2.25)*(1 if not hit else math.exp(-g*1.5));sy=.10*math.sin(t*2.1)
    if hit:sw=-.22*math.exp(-g*1.2)*math.cos(g*3)
    D['root'].rotation_euler=(sy*.6,sw,0);D['R'].rotation_euler=(0,0,.35*math.sin(t*1.3))
    gg=max(0,g);gg=gg if gg<.12 else .12+(gg-.12)*.62  # slow motion
    zf=C[2]
    for i,(q,d) in enumerate(D['cones']):
        if not hit:q.location=(0,0,0);q.rotation_quaternion=d.to_track_quat('Z','Y')
        else:
            v=d*2.3+Vector((-.3,-.5 if i%2 else .4,.5));p=v*gg+Vector((0,0,-4.4*gg*gg));p.z=max(p.z,-zf+.1);q.location=p;qq=d.to_track_quat('Z','Y');q.rotation_quaternion=Euler((gg*(3+i),gg*(i-3)*1.6,gg*2)).to_quaternion()@qq
    for o,c,v,w in D['fr']:
        if not hit:o.location=c;o.rotation_euler=(0,0,0)
        else:
            p=c+(c*7+Vector(v)*.5+Vector((-.2,-.5,.4)))*gg+Vector((0,0,-4.0*gg*gg));p.z=max(p.z,-zf+.03);o.location=p;o.rotation_euler=(w[0]*gg*2,w[1]*gg*2,w[2]*gg)
    c0=Vector(C)+Vector((-.45*sw*0,0,0))
    for o,p0,v,r0,w in D['cd']:
        o.hide_render=not hit
        if hit:
            p=c0+p0+v*gg+Vector((0,0,-4.4*gg*gg))
            if p.z<.03:p.z=.03;w=w*0
            o.location=p;o.rotation_euler=tuple(r0+w*gg)
    s=D['stick'];u=(t-HIT)/.34;s.hide_render=not(-1<u<1.2);s.location=(1.75-.25*u,.55+.2*u,1.75);s.rotation_euler=(-.35,-1.15+(-.55*u if u<0 else -.35*u),0)
    for o,ax,ph in D['pp']:
        an=.22*math.sin(t*1.9+ph+o.location.x*.7)+.10*math.sin(t*3.3+ph*2);o.rotation_quaternion=Matrix.Rotation(an,3,ax).to_quaternion()
    for i,p in enumerate(D['fl']):
        k=flame(P,p,t,1.15,i)
        if i%2==0:LI.append(L((p[0],p[1],p[2]+.1),FIRE,.8*k,.5,-1,.4))
    for p in D['lan']:LI.append(L(p,WARM,1.7,1.4,-1,.5))
    LI+=[L((1.6,-2.2,4.4),(1,.78,.5),2.4,3.6,0,0,.05),L((0,7.4,2.6),WARM,2.0,1.9,-1,.1),L((-3,8,9),MOON,.6,8),L((0,2.6,2.9),(1,.5,.25),1.3,1.1,-1,.35)]
    for i,(p0,p1) in enumerate((((-4.3,-.3,3.35),(4.3,.2,3.35)),((-4.3,3,3.5),(4.3,3,3.5)),((-4.3,5.6,3.8),(4.3,5.6,3.8)))):
        for j,(pp,c,tw) in enumerate(bulbs(P,p0,p1,24,.35,t,seed=i,r=.028)):
            if j%6==3:LI.append(L(pp,mix(c,(1,.7,.4),.4),.6,.8))
    if hit:
        LI.append(L(C,(1,.8,.4),5*math.exp(-g*5),1.3,-1,.8))
        r=np.random.RandomState(8)
        for i in range(260):
            v=r.randn(3)*[1.1,1.1,.9]+[0,-.5,.7];p=np.array(C)+v*gg*(1-.25*gg)+[.06*math.sin(i+t*5),0,-1.1*gg*gg-0.1*gg]
            if p[2]>.02:P.add(p,.011,CN[i%7],1.1*max(0,1-gg/1.8),1.2)
    dust(P,t,(0,1.5,1.8),(6,6,3.4),170)
    q=path([(0,(-1.5,-4.6,1.0)),(1.6,(-.55,-3.3,1.25)),(3.2,(.35,-2.45,1.45)),(4.3,(.15,-2.7,1.05)),(5.8,(-.25,-3.3,.75))],a);tg=path([(0,(.2,3,2.2)),(1.6,(0,2,2.3)),(3.2,(0,1.4,2.4)),(4.3,(0,1.3,2.0)),(5.8,(0,1.5,1.75))],a)
    F=dict(cam=q,tgt=tg,lens=21,roll=.03*math.sin(a*1.1),lights=LI,pts=P,shadows=[((1.6,-2.2,4.4),(0,1.6,1.2),75,.04,0)],amb_up=(.045,.04,.085),amb_dn=(.06,.03,.02),fog=(.05,.028,.05),fogd=.018,sky=dict(hor=(.10,.06,.18),zen=(.012,.014,.06),stars=1.5),focus=max(1.6,1.2-q[1]-1.3*smooth(.3,.9,g)),dnear=1.3,dofpx=8,air=.045,emi=1.8,spec=.35)
    if hit:F['expo']=1+.35*math.exp(-g*10)
    return F
