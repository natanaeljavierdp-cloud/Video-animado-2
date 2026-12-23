from shots import *
P1=(float(road(np.float64(31.6))),31.6)          # donde se detiene en el gancho
ST=(float(road(np.float64(60.))),60.)            # lugar de la estatua
STYAW=math.pi-.05
def figshade(L,cam,sm,dm,pre,**k):
    d=dict(pre);d.update(rim=1.5,rimc=(1.,.46,.15),wrap=.10,aor=.10,bump=.35,sbias=.10,dbias=.02);d.update(k);return C.shade(L,cam,sm=sm,dm=dm,**d)
def bgshade(L,cam,sm,dm,pre,**k):
    d=dict(pre);d.update(macro=.35,sbias=.12,dbias=.03,aor=.5,bump=.85);d.update(k);return C.shade(L,cam,sm=sm,dm=dm,**d)
def allstat(): return WALL()+HS()+RK()+GR()
def smcity(): return smap('city',allstat(),(0,30,4),SUN,250)
def embers(I,Zb,cam,t,n=160): return motes(I,Zb,cam,t*1.6,n,14.,(1.5,.55,.12),.006,.9,(.5,.3,.7),6.,.03)
# pose de la mirada atras: g 0..1
def lookpose(g,walk=None,breath=0.):
    P=hu.pose_stand() if walk is None else walk;s=-1
    P['spine03']=P.get('spine03',np.eye(3))@R(Z_,s*.16*g);P['spine01']=R(Z_,s*.26*g)@R(X,.01*math.sin(breath));P['neck02']=R(Z_,s*.45*g);P['head']=R(Z_,s*.62*g)@R(X,.05*(1-g));return P
def blend(a,b,u):
    o={}
    for k in set(a)|set(b):
        if k=='offset': o[k]=a.get(k,np.zeros(3))*(1-u)+b.get(k,np.zeros(3))*u;continue
        q=a.get(k,np.eye(3))*(1-u)+b.get(k,np.eye(3))*u;U,_,Vt=np.linalg.svd(q);o[k]=U@Vt
    return o
# ================= 1 GANCHO
def s1(t):
    world();tf=min(t,2.16);step=6.6;ws=ez(u_(tf,.95,1.45));y=29.55+1.62*min(tf,1.0)*1.0+ (.43*ez(u_(tf,1.0,1.42)) if tf>1. else 0);y=min(y,31.6);ph=step*min(tf,1.25)+.5
    g=ez(u_(tf,1.30,2.75));p=blend(hu.pose_walk(ph,.36),lookpose(g,breath=tf*2),ws);x=float(road(np.float64(y)))
    w=put('w',p,x,y,math.pi,tf,wind=.35+.1*math.sin(tf*2),sway=.35*math.sin(ph)*(1-ws))
    e=path([(-.3,(x*0+P1[0]-.75,35.55,1.02)),(1.1,(P1[0]-.42,35.05,1.12)),(2.2,(P1[0]+.10,34.55,1.22)),(2.9,(P1[0]+.42,34.15,1.25))],t);z0=gz(*P1);e[2]+=z0
    c=cam(e,(x+.02,y,z0+1.12),36,t,.010);dm=rk.shadow(w,(x,y,z0+.8),SUN,7,1024,30)
    B=rk.render(allstat()+PB()+GS(),c,near=.05,aa='FXAA');F=rk.render(w,c,near=.05)
    bs=bgshade(B,c,smcity(),dm,NIGHT);fs=figshade(F,c,None,None,NIGHT,rim=2.6,fogd=.004,scol=(3.2,1.3,.4));foc=float(np.linalg.norm(A([x,y,z0+1.2])-c['eye']))
    I,Zb=comp([(bs,B[2]),(fs,F[2])],sky(c,t=t,**SKY),c,foc,.05);I=C.smoke(I,c,(.50,.20,.055),.42,t,y0=500,y1=1850,Z=Zb,z=6.)
    r=np.random.RandomState(4);n=520;q=r.rand(n,3);P=A([x,y,z0+1.0])+(q-.5)*[2.8,4.6,2.4]+A([.10,.06,-.07])*tf*(.5+q[:,:1])+.05*np.sin(tf*2.2+q*30);P=P[np.linalg.norm(P-c['eye'],axis=1)>.35]
    I=motes(I,Zb,c,tf,420);I=embers(I,Zb,c,tf,130);I=saltair(I,Zb,c,P,.0035+.0060*q[:len(P),0]**3,foc,.040,tf,(1.15,1.16,1.18))
    ex=1.30+.9*math.exp(-((t-2.18)/.05)**2);return finish(I,c,ex,SUN,.42,.40)
# ================= 2 ACORDAOS en sal
def pagepts(q,cx,cy,w): x=cx+q[:,0]*w;y=cy+q[:,1]*w;return np.stack([x,y,T.pz(x)+.0012],-1)
def s2(t):
    table();T.settex('pageR','pgA_R');T.settex('pageL','pgA_L');a=u_(t,2.2,5.6);e=path([(2.2,(.10,-.36,.90)),(3.6,(.03,-.42,.70)),(5.6,(-.05,-.44,.56))],t);c=cam(e,lp((.0,.03,.02),(0,.0,.02),a),30,t,.0022,roll=.05*(1-a))
    ob=TB['book']+TB['room'];sm=smap('tb',ob,(0,0,.03),FL,.8,2048,3);L=rk.render(ob,c,near=.01,far=20);S=tshade(L,c,t,sm);foc=float(np.linalg.norm(c['eye']-A([0,0,.02])));I,Zb=comp([(S,L[2])],BLK(),c,foc,.010)
    q,r=glyphs('ACORDAOS',9000);G=pagepts(q,0.,-.005,.300);d=2.35+r[:,0]*1.25+(q[:,0]+.5)*.25;f=np.clip((t-d)/.42,0,1);h=(1-f)**1.0*(.16+.35*r[:,1]);P=G+np.stack([(1-f)*(r[:,2]-.5)*.16,(1-f)*(r[:,3]-.5)*.12,h],-1)
    out=np.clip((t-4.72-r[:,3]*.35)/.7,0,1);P=P+np.stack([out**1.5*(r[:,1]-.2)*.30,out**1.5*(r[:,2]-.5)*.2,out*(.02+.10*r[:,4])],-1);al=np.where(t>d,1.,0.)*(1-out**2)
    k=al>0;I=C.over(I,np.zeros((H,W,4),np.float32)) if 0 else I
    # sombra de contacto de la sal
    sp=C.project(G[(f>=1)&(out<=0)][::3]-[0,.0008,.0008],c) if ((f>=1)&(out<=0)).any() else None
    if sp is not None: C.splat(I,Zb+.01,sp,np.full(len(sp),.0016*c['f']/foc),np.tile(C.f3([.02,.018,.02]),(len(sp),1)),np.full(len(sp),.30),np.full(len(sp),.9))
    if k.any(): saltair(I,Zb+.004,c,P[k],(.00085+.0007*r[k,2]),foc,.006,t*(1),(1.35,1.37,1.40),al[k])
    r2=np.random.RandomState(8).rand(1300,5);z=(r2[:,2]*.55-(t-2.2)*.42*(.7+.6*r2[:,3]))%.55;P=np.stack([(r2[:,0]-.5)*.55,(r2[:,1]-.5)*.55,z+.03],-1);saltair(I,Zb,c,P,.0006+.0016*r2[:,4]**4,foc,.012,t*3,(1.2,1.22,1.25),.95*(1-ez(u_(t,4.6,5.4))))
    I=flames(I,Zb,c,t,foc,.010);I=motes(I,Zb,c,t,160,.9,(1.,.6,.25),.0006,.5,(.02,.01,.015),foc,.008);return finish(I,c,1.45,sat=.80)
# ================= maqueta
DI={}
def dio():
    table()
    if DI: return
    world();DI.update(T.diorama());h=hu.Human('f',1,1.64);P=lookpose(1.);d=h.build(P);y=.80
    import table as TT
    from table import dground,droad
    v=.60;x=droad(v);DI['sp']=A([x,-.105+v*.235,float(dground(np.full((1,1),x/.158),np.full((1,1),v))[0][0,0])]);DI['st']=[]
    for k,(V,F,U) in d.items():
        n=hu.normals(V,F);V=V+n*((nz(V[:,0]*7+V[:,1]*5,V[:,2]*6)-.5)*.02)[:,None];rk.mesh('ds.'+k,V*.036@R(Z_,math.pi).T+DI['sp']-[0,0,.0004],F,U,TX+'salt.png');DI['st'].append('ds.'+k)
_g=[None]
def dioset(grow):
    if _g[0]==round(grow,4): return
    _g[0]=round(grow,4)
    for k,v in DI.items():
        if k in('sp','st'): continue
        V=v[0].copy();b=T.pz(V[:,0]);base=np.where(V[:,2]<b*0+0,V[:,2],V[:,2]);V[:,2]=b-.0012+(base+.0012)*grow-(1-grow)*.012;rk.setv(k,V)
def dioobs(): return [k for k in DI if k not in('sp','st')]
MSUN=A([.35,.75,.42]);MSUN/=np.linalg.norm(MSUN)
def dioscene(t,c,grow,foc,ap,statue=False,glow=0.,dawn=0.,off=None,amt=1.,mist=.5,key=None):
    dioset(grow);ob=TB['book']+TB['room'];sm=smap('tb',ob,(0,0,.03),FL,.8,2048,3);L=rk.render(ob+(dioobs() if grow>.02 else [])+(DI['st'] if statue else []),c,near=.008,far=20)
    ex=[(A([0,.155,.115]),A([1.5,.86,.36])*dawn,.075),(A([.0,-.085,.035]),A([1.6,.55,.12])*glow,.03)]+([key] if key else []);S=tshade(L,c,t,sm,ex,amt,off);I=S
    return I,L
def s3a(t):
    dio();T.settex('pageR','pgA_R');T.settex('pageL','pgA_L');g=ez(u_(t,5.65,7.1))**.8;e=path([(4.9,(-.06,-.40,.50)),(6.,(-.08,-.33,.30)),(7.,(-.03,-.215,.125)),(7.9,(.0,-.165,.078))],t);tg=path([(4.9,(0,0,.02)),(6.2,(0,.0,.025)),(7.9,(-.008,.03,.030))],t);c=cam(e,tg,30,t,.0012);foc=float(np.linalg.norm(c['eye']-lp((0,0,.02),(-.004,-.01,.02),u_(t,5.,7.))))
    S,L=dioscene(t,c,g,foc,.0,glow=g*1.0,dawn=.45*g);I=C.over(BLK(),S);pr=ez(u_(t,4.95,6.4))*1.3
    if g<.98:
        T.settex('pageR','pgA_R_e');T.settex('pageL','pgA_L_e');keep=TB['book'][:2];E=rk.flat(TB['book']+(dioobs() if g>.02 else []),c,.008,20);T.settex('pageR','pgA_R');T.settex('pageL','pgA_L')
        # solo donde la superficie es pagina: la mascara de la hoja lleva rojo>=azul y poco verde fuera
        m=pagemask(L,c);E=E*m[...,None];I=emis(I,E,None,pr,1.,1-ez(g*1.35))
    I=C.dof(I,np.where(L[2]>1e6,20,L[2]),c['f'],foc,.0055);Zb=np.where(L[2]>1e6,1e9,L[2]).astype(np.float32);I=flames(I,Zb,c,t,foc,.006)
    r=np.random.RandomState(3).rand(900,5);a=(t-5.5)*.09;P=np.stack([(r[:,0]-.5)*.30,-.10+r[:,1]*.22,.03+((r[:,2]*.12+a*(.4+r[:,3]))%.14)],-1);k=np.clip(g*1.5,0,1)*(1-ez(u_(t,7.2,7.8))*.3);p=C.project(P,c);C.splat(I,Zb,p,np.maximum(.0005*c['f']/np.maximum(p[:,2],.02),.7),np.tile(C.f3([1.6,.95,.35]),(900,1)),.75*k*(.4+.6*r[:,4]),np.full(900,.8));saltair(I,Zb,c,P[:260]*[1.,1,1.2],.0006,foc,.005,t,(1.2,1.22,1.25),.9*k)
    I=C.smoke(I,c,(.16,.075,.03),.55*g,t*2,y0=500,y1=1900,Z=Zb,z=.10);return finish(I,c,1.45,sat=.80)
def pagemask(L,c):
    """1 donde el pixel pertenece a la superficie de las paginas"""
    Z=L[2];y,x=np.mgrid[0:H,0:W].astype(np.float32);vx=(x+.5-W/2)/c['f'];vy=(H/2-y-.5)/c['f'];M=c['M'].astype(np.float32);z=np.where(Z>1e6,0,Z);px=c['eye'][0]+(M[0,0]*vx+M[0,1]*vy-M[0,2])*z;py=c['eye'][1]+(M[1,0]*vx+M[1,1]*vy-M[1,2])*z;pz_=c['eye'][2]+(M[2,0]*vx+M[2,1]*vy-M[2,2])*z
    return ((np.abs(px)<T.PWm+.001)&(np.abs(py)<T.PHm/2+.001)&(np.abs(pz_-T.pz(px))<.0022)&(Z<1e6)).astype(np.float32)
# ================= 3 huida
ORD=[('d1',-2.05,-.35,3),('a1',-1.22,0,1),('d2',-.40,-.45,2),('lot',.48,-.25,0),('a2',1.32,.05,4),('w',2.16,-.55,5)]
def group(t,y0,v=1.45,wind=.45,only=None):
    out={}
    for n,dx,dy,k in ORD:
        if only and n not in only: continue
        ph=6.4*t+k*1.3;y=y0+v*t+dy;x=float(road(np.float64(y)))+dx*.86;ang=n in('a1','a2')
        o=lambda sg:(R(X,.10)@R(Y,sg*.20),R(X,-.12));L_=o(1);R_=o(-1)      # manos unidas
        if n=='d1':L_,R_=None,L_
        # mira a +Y => su izquierda queda hacia -x
        kw={}
        if n in('a1','a2'): kw=dict(armL=o(1),armR=o(-1))
        elif n in('d1','lot'): kw=dict(armR=o(-1))
        else: kw=dict(armL=o(1))
        if n=='d2': kw=dict(armL=o(1))
        p=hu.pose_walk(ph,.40,lean=.10 if not ang else .05,**kw)
        if n=='w': p['head']=R(Z_,-.30*ez(math.sin(t*1.2)))
        out[n]=(put(n,p,x,y,math.pi,t+k,wind=wind*(1 if not ang else .5),sway=.4*math.sin(ph)),(x,y,gz(x,y)))
    return out
def puffs(I,Zb,c,t,G,seed,foc,col=(.42,.21,.085),y0=0,v=1.45,am=.10):
    r=np.random.RandomState(seed).rand(260,5);P=[];Rr=[];Al=[]
    names=list(G)
    for i in range(260):
        n=names[i%len(names)];x,y,z=G[n][1];age=(t*1.1+r[i,0])%1.;b=y-v*age*.9+(r[i,1]-.5)*.4;P.append([x+(r[i,2]-.5)*.45,b,z+.03+age*.26*r[i,3]]);Rr.append(.05+.26*age);Al.append(am*(1-age)**1.3*min(1,age*8))
    p=C.project(A(P),c);C.splat(I,Zb+.25,p,A(Rr)*c['f']/np.maximum(p[:,2],.3),np.tile(C.f3(col),(260,1)),A(Al)*np.clip((p[:,2]-.3)/.4,0,1),np.full(260,1.));return I
def groupscene(t,c,G,foc,ap,stat,exp=1.3,mist=.45,n=360,feet=False,pam=.10,pre={}):
    cen=np.mean([g[1] for g in G.values()],0);al=sum([G[k][0] for k in G],[]);dm=rk.shadow(al,cen+A([0,0,.8]),SUN,11,1536,40);hum=sum([G[k][0] for k in G if k[0]!='a'],[]);ang=sum([G[k][0] for k in G if k[0]=='a'],[])
    pts=[(A(G[k][1])+[0,.0,1.0],A([1.0,.72,.36])*.60,1.15) for k in G if k[0]=='a']
    B=rk.render(stat,c,near=.03,aa='FXAA');F=rk.render(hum,c,near=.03);bs=bgshade(B,c,smcity(),dm,NIGHT,pts=pts,**pre);fs=figshade(F,c,smcity(),None,NIGHT,rim=2.0,pts=pts)
    ls=[(bs,B[2]),(fs,F[2])]
    if ang:
        N_=rk.render(ang,c,near=.03);an=figshade(N_,c,None,None,NIGHT,rim=2.2,rimc=(1.5,1.12,.68),bump=0.,amb_up=(.95,.74,.50),amb_dn=(.42,.31,.20),scol=(1.,.66,.34),fogd=.003);ls.append((an,N_[2]))
        # orden por profundidad pixel a pixel
        za=np.where(an[...,3]>.5,N_[2],1e9);fs*=np.where((F[2]>za),1-an[...,3],1)[...,None].astype(np.float32);an*=np.where(N_[2]>np.where(fs[...,3]>.5,F[2],1e9),1-np.clip(fs[...,3]*1.0,0,1),1)[...,None].astype(np.float32)
    I,Zb=comp(ls,sky(c,t=t,**SKY),c,foc,ap)
    if ang:
        a=cv2.resize(an[...,:3],(W//8,H//8),interpolation=cv2.INTER_AREA);I=I+cv2.resize(cv2.GaussianBlur(a,(0,0),9),(W,H))*.42+cv2.resize(cv2.GaussianBlur(a,(0,0),26),(W,H))*.30
    I=puffs(I,Zb,c,t,G,5,foc,am=pam);I=C.smoke(I,c,(.42,.17,.05),mist,t,y0=300,y1=1900,Z=Zb,z=foc*1.2);I=motes(I,Zb,c,t,n);I=embers(I,Zb,c,t);return I,Zb
def s3b(t):
    world();[T.settex(n,'road') for n in rk.OBJ if n.startswith('road')];G=group(t-7.2,1.2,1.5);a=u_(t,7.2,10.1);e=path([(7.2,(-1.9,14.4,1.9)),(8.6,(-.8,12.4,1.05)),(10.1,(.6,10.9,.70))],t);c=cam(e,lp((.1,2.,2.9),(.1,4.6,1.42),ez(a)),32,t,.018);foc=float(np.linalg.norm(A(G['lot'][1])-c['eye']))
    I,Zb=groupscene(t,c,G,foc,.05,allstat()+PB()+GS());I=salt_amb(I,Zb,c,t,foc);return finish(I,c,1.32,SUN,.36,.42)
def salt_amb(I,Zb,c,t,foc,n=150,box=5.,seed=6,s=.0035):
    r=np.random.RandomState(seed).rand(n,4);e=c['eye'];P=(r[:,:3]*box+A([.15,.05,-.12])*t-e)%box-box/2+e;k=np.linalg.norm(P-e,axis=1)>.5;return saltair(I,Zb,c,P[k],(s*(.5+r[:,3]**3*2.4))[k],foc,.03,t,(1.1,1.12,1.15),.95)
def s3c(t):
    world();[T.settex(n,'road') for n in rk.OBJ if n.startswith('road')];G=group(t-9.5,14.2,1.5);a=u_(t,9.5,12.);y=G['lot'][1][1];x0=float(road(np.float64(y)));e=A([x0+lp(1.5,-.55,ez(a)),y+lp(2.35,1.75,a),gz(x0,y+2)+lp(.30,.20,a)]);c=cam(e,(x0+lp(.45,-.05,a),y-.6,gz(x0,y)+lp(.42,.34,a)),30,t,.012);foc=float(np.linalg.norm(A([G['lot'][1][0],y,.25])-c['eye']))
    I,Zb=groupscene(t,c,G,foc,.05,allstat()+PB()+GS(),mist=.35,pam=.20,pre=dict(amb_up=(.085,.095,.14)));I=salt_amb(I,Zb,c,t,foc,150,3.,7,.0026);return finish(I,c,1.4,SUN,.36,.42)
# ================= 4 aerea
def s4(t):
    world();G=group(t-11.5,33.,1.5);a=u_(t,11.4,14.7);e=path([(11.4,(13,-58,40)),(13.,(8.,-20,25)),(14.7,(3.2,15,12.5))],t);c=cam(e,lp((1,52,0),(1.5,66,5),ez(a)),28,t,.10,roll=.03*(1-a))
    [T.settex(n,'road_s') for n in rk.OBJ if n.startswith('road')];al=sum([g[0] for g in G.values()],[]);dm=rk.shadow(al,A(G['lot'][1])+[0,0,.8],SUN,11,1024,40);B=rk.render(allstat()+al,c,near=.5);pr=dict(NIGHT,amb_up=(.065,.092,.165),scol=(2.5,1.12,.38),fogc=(.030,.046,.085),fogs=(.16,.10,.06),fogd=.0042,fogh=30.);pts=[(A(G[k][1])+[0,0,1.2],A([1.3,.9,.45]),2.2) for k in('a1','a2')]
    bs=bgshade(B,c,smcity(),dm,pr,pts=pts,rim=.0);I,Zb=comp([(bs,B[2])],sky(c,t=t,zen=(.012,.025,.06),hor=(.10,.11,.15),gd=(.1,.99),gc=(.9,.5,.2),gw=3.,gh=.12,cl=.8,clc=(.4,.25,.13),star=.4),c,95,.18,14)
    for k in('a1','a2'):
        q=C.project(A(G[k][1])+[0,0,1.],c)[0];yy,xx=np.mgrid[0:H//8,0:W//8].astype(np.float32);d=((xx*8-q[0])**2+(yy*8-q[1])**2)/(48.**2);I=I+cv2.resize(np.exp(-d)*.18,(W,H))[...,None]*C.f3([1.,.70,.32])
    I=C.smoke(I,c,(.075,.085,.12),.55,t*1.5,y0=-200,y1=1100,Z=Zb,z=60.);I=C.smoke(I,c,(.30,.13,.045),.55,t*2,y0=900,y1=2300,Z=Zb,z=20.);I=motes(I,Zb,c,t,300,30.,(1.4,.6,.18),.03,.9,(1.5,1.,1.6),20,.1);I=salt_amb(I,Zb,c,t*2,18,160,16.,6,.018);return finish(I,c,1.45,sat=1.05)
# ================= 5 pero ella miro
def s5a(t):
    world();ts=u_(t,14.05,14.95);y=ST[1]-1.15+1.15*(1-(1-ts)**1.8);ph=5.6*(1-(1-ts)**1.6)+2.2;w=ez(u_(t,14.62,15.0));x=float(road(np.float64(y)));p=blend(hu.pose_walk(ph,.34),lookpose(0.),w);o=put('w',p,x,y,STYAW,t,wind=.30,sway=.35*math.sin(ph)*(1-w));z0=gz(*ST)
    e=path([(14.,(ST[0]+.95,ST[1]+1.55,z0+.20)),(15.3,(ST[0]+.55,ST[1]+1.40,z0+.15))],t);c=cam(e,(x,y+.05,z0+.26),34,t,.006);dm=rk.shadow(o,(x,y,z0+.8),SUN,7,1536,30);B=rk.render(allstat()+PB()+GS(),c,near=.03);F=rk.render(o,c,near=.03);foc=float(np.linalg.norm(A([x,y+.1,z0+.1])-c['eye']))
    bs=bgshade(B,c,smcity(),dm,NIGHT);fs=figshade(F,c,None,None,NIGHT,rim=2.4,scol=(3.,1.25,.38),fogd=.003);I,Zb=comp([(bs,B[2]),(fs,F[2])],sky(c,t=t,**SKY),c,foc,.035);I=puffs(I,Zb,c,t,{'w':(0,(x,y-.1,z0))},4,foc,am=.05*(1-.7*w),v=.5);I=motes(I,Zb,c,t,360,5.,size=.0022);I=salt_amb(I,Zb,c,t*.6,foc,170,2.4,8,.0022);return finish(I,c,1.4,SUN,.40,.40)
def s5b(t):
    world();g=lp(.04,.96,ez(u_(t,14.95,16.15)));o=put('w',lookpose(float(g),breath=t*2),ST[0],ST[1],STYAW,t*.7,wind=.35);z0=gz(*ST);e=path([(14.8,(ST[0]+1.05,ST[1]+1.75,z0+1.50)),(16.3,(ST[0]+.35,ST[1]+1.95,z0+1.56))],t);c=cam(e,(ST[0]+.03,ST[1],z0+1.36),40,t,.006);dm=rk.shadow(o,(ST[0],ST[1],z0+.8),SUN,7,1024,30)
    B=rk.render(allstat(),c,near=.05,aa='FXAA');F=rk.render(o,c,near=.05);bs=bgshade(B,c,smcity(),dm,NIGHT);fs=figshade(F,c,None,None,NIGHT,rim=3.0,scol=(3.1,1.3,.40),fogd=.002,amb_up=(.03,.045,.09));foc=1.95;I,Zb=comp([(bs,B[2]),(fs,F[2])],sky(c,t=t,**SKY),c,foc,.05);I=C.smoke(I,c,(.5,.2,.055),.4,t,y0=600,y1=1900,Z=Zb,z=4.);I=motes(I,Zb,c,t,360,5.);I=embers(I,Zb,c,t,110);I=salt_amb(I,Zb,c,t*.6,foc,200,2.6,8,.0024);return finish(I,c,1.35,SUN,.42,.40)
# ================= estatua de sal (se calcula una vez)
SALT={}
def salt():
    world()
    if SALT: return
    h=FIG['w'][0];d=h.build(lookpose(1.),0.,.25);z0=gz(*ST);M=R(Z_,STYAW).T;r=np.random.RandomState(6);cr=[[],[],[]];cn=0;SALT['n']=[];pts=[]
    cube=A([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float);cf=A([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
    for k,(V,F,U) in d.items():
        n=hu.normals(V,F);b=(nz(V[:,0]*3+V[:,1]*2,V[:,2]*2.4)-.5)*.013+(1-np.abs(2*nz(V[:,0]*9+V[:,2]*3,V[:,1]*9+V[:,2]*7)-1))**2*.007+(nz(V[:,0]*31+V[:,1]*17,V[:,2]*29)-.5)*.006;V2=V+n*b[:,None];W2=V2@M+[ST[0],ST[1],z0];rk.mesh('salt.'+k,W2,F,U*1.6,TX+'salt.png',smooth=True);SALT['n'].append('salt.'+k)
        m=dict(robe=2600,veil=1300,body=60)[k];i=r.choice(len(V),m);nw=n@M
        for j in i:
            if k=='body' and V[j,2]>1.2: continue
            s=.0022+.0085*r.rand()**4*(1.6 if V[j,2]<.35 else 1);q=np.linalg.qr(r.randn(3,3))[0];cr[0].append(cube*s*r.uniform(.7,1.2,3)@q+W2[j]+nw[j]*s*.4);cr[1].append(cf+8*cn);cr[2].append(cube[:,:2]*.1+r.rand(2));cn+=1;pts.append(np.r_[W2[j],nw[j]])
    for j in range(1500):        # monticulo al pie
        a=r.rand()*6.28;q=abs(r.randn())*.30+.06;s=.003+.012*r.rand()**3;x,y=ST[0]+q*math.cos(a),ST[1]+q*math.sin(a);qq=np.linalg.qr(r.randn(3,3))[0];cr[0].append(cube*s@qq+[x,y,gz(x,y)+s*.5+.055*max(0,1-q/.5)**1.4]);cr[1].append(cf+8*cn);cr[2].append(cube[:,:2]*.1+r.rand(2));cn+=1
    rk.mesh('salt.cr',np.concatenate(cr[0]),np.concatenate(cr[1]),np.concatenate(cr[2]),TX+'salt.png',smooth=False);SALT['n'].append('salt.cr')
    ra=np.linspace(0,1,34)**.9;an=np.linspace(0,2*np.pi,97);Q,AN=np.meshgrid(ra,an,indexing='ij');bd=.50*(.80+.55*nz(np.cos(AN)*.35+.5,np.sin(AN)*.35+.5));X_=Q*bd*np.cos(AN);Y_=Q*bd*np.sin(AN);gr=ground((X_+ST[0]).reshape(-1,1),(Y_+ST[1]).reshape(-1,1)).reshape(X_.shape)
    zz=gr+.012+.085*(1-Q)**1.3+(nz(X_*6+.5,Y_*6+.5)-.5)*.022*(1-Q**3)-.05*Q**5;i=np.arange(33*97).reshape(33,97)[:,:-1].ravel();rk.mesh('salt.mo',np.stack([X_+ST[0],Y_+ST[1],zz],-1).reshape(-1,3),np.stack([i,i+97,i+98,i+1],-1),np.stack([X_*2,Y_*2],-1).reshape(-1,2),TX+'salt.png');SALT['n'].append('salt.mo');SALT['p']=A(pts);SALT['z']=z0
def saltshade(L,cam,sm,pre,**k):
    d=dict(pre);d.update(rim=2.2,rimc=(1.2,1.0,.80),wrap=.45,aor=.10,bump=.5,sbias=.10,spec=.30,amb_up=(.20,.25,.36),amb_dn=(.13,.13,.15),scol=(1.32,1.0,.74),fogd=.002);d.update(k);return C.shade(L,cam,sm=sm,**d)
def glint(I,Zb,c,t,top,n=260,am=1.):
    p=SALT['p'];k=p[:,2]<SALT['z']+top;v=c['eye']-p[:,:3];v/=np.linalg.norm(v,axis=1,keepdims=True);i=np.arange(len(p));tw=np.clip(np.sin(t*2.6*(.6+(i%7)*.13)+i*1.7),0,1)**14*k*((v*p[:,3:]).sum(1)>.05);j=np.nonzero(tw>.05)[0]
    if len(j)==0: return I
    q=C.project(p[j,:3]+p[j,3:]*.012,c);s=5.5*tw[j]*np.clip(2.2/q[:,2],.4,1.8)
    C.splat(I,Zb+.05,q,s,np.tile(C.f3([1.8,1.85,1.95]),(len(j),1)),tw[j]*am,np.full(len(j),.95))
    for (x,y,z),a in zip(q,tw[j]):      # estrella fina
        if a>.55 and 30<x<W-30 and 30<y<H-30 and Zb[int(y),int(x)]+.05>z:
            l=int(9+13*a);I[int(y),int(x)-l:int(x)+l+1]+=(a*am*1.1*(1-np.abs(np.linspace(-1,1,2*l+1)))**2)[:,None];I[int(y)-l:int(y)+l+1,int(x)]+=(a*am*1.1*(1-np.abs(np.linspace(-1,1,2*l+1)))**2)[:,None]
    return I
def zworld(Z,c):
    y,x=np.mgrid[0:H,0:W].astype(np.float32);M=c['M'];z=np.where(Z>1e6,0,Z);vx=(x+.5-W/2)/c['f'];vy=(H/2-y-.5)/c['f'];return [c['eye'][i]+(M[i,0]*vx+M[i,1]*vy-M[i,2])*z for i in range(3)]
def s6a(t):
    salt();z0=SALT['z'];pr=path([(15.6,-.10),(16.3,.12),(17.6,1.05),(18.55,1.95),(19.6,2.2)],t);a=path([(15.5,math.pi/2-.30),(17.4,math.pi/2+.55),(19.6,math.pi/2+1.75)],t);r=path([(15.5,3.35),(17.5,3.30),(19.6,3.0)],t);h=path([(15.5,.50),(17.,.88),(18.6,1.30),(19.6,1.42)],t);tz=path([(15.5,.92),(17.,.90),(18.6,.92),(19.6,1.0)],t)
    c=cam((ST[0]+r*math.cos(a),ST[1]+r*math.sin(a),z0+h),(ST[0],ST[1],z0+tz),32,t,.006);dm=smap('sst',SALT['n'],(ST[0],ST[1],z0+.8),SUN,7,2048,30);B=rk.render(allstat()+PB()+GS(),c,near=.05,aa='FXAA');bs=bgshade(B,c,smcity(),dm,NIGHT);ls=[(bs,B[2])];S=rk.render(SALT['n'],c,near=.05);ss_=saltshade(S,c,None,NIGHT,pts=[(A([c['eye'][0],c['eye'][1],z0+1.9]),A([.34,.40,.52]),1.7)])
    band=None
    if pr<1.9:
        o=put('w',lookpose(1.),ST[0],ST[1],STYAW,0.,wind=.25);F=rk.render(o,c,near=.05);fs=figshade(F,c,None,None,NIGHT,rim=2.6,scol=(3.,1.25,.38),fogd=.002)
        def mask(Z):
            x,y,z=zworld(Z,c);n=nz(x*1.1+y*.9,z*1.2)*.26+nz(x*7+y*5,z*7)*.09-.17;q=z-z0+n;return ez((pr-q)/.05).astype(np.float32),q
        mf,qf=mask(F[2]);ms,q=mask(S[2]);fs=fs*(1-mf)[...,None];ss_=ss_*ms[...,None];band=np.exp(-((q-pr)/.035)**2)*ss_[...,3]+np.exp(-((qf-pr)/.05)**2)*fs[...,3];cov=np.clip(fs[...,3:]+0,0,1);ls.append((ss_,S[2]));ls.append((fs,F[2]))
    else: ls.append((ss_,S[2]))
    foc=r;I,Zb=comp(ls,sky(c,t=t,**SKY),c,foc,.045)
    if band is not None: b=band.astype(np.float32);I=I+b[...,None]*C.f3([.65,.70,.80])*.55+cv2.GaussianBlur(b,(0,0),16)[...,None]*C.f3([.5,.6,.8])*.35
    I=glint(I,Zb,c,t,min(pr,1.8));rr=np.random.RandomState(2).rand(620,5);an=rr[:,0]*6.28+t*.35*(1+rr[:,1]);q=.30+.75*rr[:,1];P=np.stack([ST[0]+q*np.cos(an),ST[1]+q*np.sin(an),z0+((rr[:,2]*1.9+(t-15.5)*.22*(.5+rr[:,3]))%1.9)],-1);k=P[:,2]<z0+pr+.25;I=saltair(I,Zb,c,P[k],(.0016+.0045*rr[:,4]**3)[k],foc,.03,t,(1.2,1.22,1.26),.95) if k.any() else I
    I=C.smoke(I,c,(.42,.17,.05),.35,t,y0=500,y1=1900,Z=Zb,z=5.);I=motes(I,Zb,c,t,320);return finish(I,c,1.32,SUN,.36,.45)
# ================= versiculos dentro de la pagina
def verse(t,tex,ks,look_,words,lens=34,seed=1,freeze=None,left='pgA_L'):
    table();T.settex('pageR',tex);T.settex('pageL',left);tt=min(t,freeze) if freeze else t;c=cam(path(ks,t),path(look_,t),lens,t,.0009);ob=TB['book']+TB['room'];sm=smap('tb',ob,(0,0,.03),FL,.8,2048,3);L=rk.render(ob,c,near=.008,far=20)
    T.settex('pageR',tex+'_e');T.settex('pageL',tex+'_e');E=rk.flat(TB['book'],c,.008,20);T.settex('pageR',tex);T.settex('pageL',left);m=pagemask(L,c)*(zworld(L[2],c)[0]>.004);E=E*m[...,None].astype(np.float32);n=len(words);pr=0.
    for i,(a,b) in enumerate(words):
        if t>=a: pr=max(pr,(i+.0+1.25*u_(t,a,b))/n)
    G=dict(pt=(A([.083,.02,.07]),A([1.5,.80,.26])*.35*min(1.,pr),.05));S=tshade(L,c,tt,sm,[G['pt']],.80);foc=float(np.linalg.norm(c['eye']-A([.083,.017,.024])))
    S=C.over(BLK(),S);yy,xx=np.mgrid[0:H,0:W].astype(np.float32);I=emis(S,E,None,pr*n/n*1.0+.02,1.05);I=C.dof(I,np.where(L[2]>1e6,20,L[2]),c['f'],foc,.0045);Zb=np.where(L[2]>1e6,1e9,L[2]).astype(np.float32);I=flames(I,Zb,c,tt,foc,.006)
    r=np.random.RandomState(seed).rand(520,5);x=.004+r[:,0]*.16;y=(r[:,1]-.5)*.23;k=(np.abs(y-.022)>.052)|(r[:,4]>.93);P=np.stack([x,y,T.pz(x)+.0008],-1)[k];saltair(I,Zb+.004,c,P,(.0004+.0011*r[:,2]**3)[k],foc,.0045,0,(1.15,1.17,1.2))
    z=(r[:,2]*.20-(tt-15)*.05*(.6+r[:,3]))%.20;P=np.stack([r[:,0]*.30-.07,(r[:,1]-.5)*.30,z+.03],-1)[:170];saltair(I,Zb,c,P,(.0004+.0010*r[:170,4]**3),foc,.0055,tt*2,(1.2,1.22,1.25),.9);I=motes(I,Zb,c,tt,130,.5,(1.,.6,.25),.0003,.5,(.012,.008,.01),foc,.006)
    I=C.rays(I,(-250,150),.10,.5);return finish(I,c,1.5,vg=.75,sat=.80)
def s6b(t):
    w=[(19.45,19.75),(19.86,20.2),(20.36,20.7),(20.82,20.95),(21.0,21.2),(19.15,19.5)];pr=w[:5]+[(21.16,21.3)]
    I=verse(t,'pg19_R',[(18.8,(.165,-.185,.275)),(20.4,(.108,-.165,.245)),(22.,(.075,-.142,.218))],[(18.8,(.095,.02,.022)),(22.,(.083,.021,.024))],pr,33,2,21.30);return np.clip(I*(1+.55*math.exp(-((t-21.32)/.05)**2)),0,1)
def s9(t):
    w=[(37.18,37.5),(37.82,37.92),(37.96,38.04),(38.08,38.3),(38.36,38.5),(38.56,38.7),(38.80,39.0)]
    return verse(t,'pgL17_R',[(34.7,(-.03,-.23,.36)),(36.6,(.040,-.180,.262)),(39.6,(.095,-.145,.218))],[(34.7,(.05,.02,.02)),(37.,(.083,.020,.022)),(39.6,(.083,.018,.024))],w,33,5,None,'pgL_L')
# ================= 7 pergamino
def words3d(I,Zb,c,word,t,t0,t1,org,width,foc,tilt):
    """palabra de sal que se forma y se deshace"""
    if t<t0 or t>t1+.9: return I
    q,r=glyphs(word,11000,3);u=A([1,0,0.]);v=A([0,math.cos(tilt),math.sin(tilt)]);G=A(org)+q[:,:1]*width*u+q[:,1:]*width*v;f=ez((t-t0-r[:,0]*.22)/.28);d=np.clip((t-t1-(q[:,0]+.5)*.20-r[:,1]*.12)/.40,0,1);P=G+np.stack([(1-f)*(r[:,2]-.5)*.08+d**1.5*(.05+.14*r[:,3]),(1-f)*(r[:,3]-.5)*.05+d*(r[:,2]-.5)*.09,(1-f)*(r[:,1]-.3)*.05-d**2*.05+.02*np.sin(d*5+r[:,4]*6)*d],-1);al=f*(1-d**2.2)
    p=C.project(G[::2]+[.0012,-.0010,-.0035],c);C.splat(I,Zb+.05,p,np.full(len(p),.0017*c['f']/foc),np.tile(C.f3([.012,.010,.012]),(len(p),1)),.33*al[::2]*(d[::2]<=0),np.full(len(p),.95));return saltair(I,Zb+.05,c,P,.00075+.0005*r[:,4],foc,.004,t*.6*(1),(1.42,1.44,1.48),al)
def parchscene(t,c,foc,ap,qp,qtilt,words=()):
    table();P=TB['P'];rk.setv('parch',(P+[0,.0,0]).reshape(-1,3));M=R(Y,qtilt[0])@R(X,qtilt[1]);qn=[]
    for n,V in TB['Q']: rk.setv(n,V@M.T+qp);qn.append(n)
    ob=['parch']+[r for r in TB['room']];sm=smap('pc',ob,(0,0,.03),FL,.8,2048,3);dm=rk.shadow(qn,A(qp)+[.05,0,.08],FL,.5,1024,2);L=rk.render(ob+qn,c,near=.01,far=20);S=tshade(L,c,t,sm,dm=dm,dbias=.002,amt=.92);I,Zb=comp([(S,L[2])],BLK(),c,foc,ap)
    for w in words: I=words3d(I,Zb,c,*w,foc,1.0)
    I=flames(I,Zb,c,t,foc,ap);r=np.random.RandomState(12).rand(520,5);x=(r[:,0]-.5)*.27;y=(r[:,1]-.5)*.36;P2=np.stack([x,y,.012+.010*r[:,2]*0+pz_par(x,y)],-1);saltair(I,Zb+.006,c,P2[:300],(.0004+.0011*r[:300,3]**3),foc,ap*.6,0,(1.15,1.17,1.2));z=(r[:,2]*.3-t*.06*(.6+r[:,3]))%.3;saltair(I,Zb,c,np.stack([x*1.4,y,z+.03],-1)[300:],(.0004+.0011*r[300:,4]**3),foc,ap,t*2,(1.2,1.22,1.25),.9);return motes(I,Zb,c,t,150,.6,(1.,.6,.25),.0004,.5,(.012,.008,.01),foc,.006)
def pz_par(x,y):
    P=TB['P'];i=np.clip(((y/.41+.5)*179).astype(int),0,161);j=np.clip(((x/.29+.5)*129).astype(int),0,129);return P[i,j,2]-.012+.001
def s7a(t):
    tip=path([(21.2,(.085,.02,.085)),(22.6,(.012,-.004,.030)),(23.1,(.010,-.006,.0245)),(24.,(.014,-.005,.0285))],t)+A([.0008*math.sin(t*17),.0006*math.sin(t*13),0]);c=cam(path([(21.2,(.09,-.44,.40)),(22.6,(-.035,-.375,.325)),(24.,(-.060,-.335,.285))],t),path([(21.2,(-.012,.03,.01)),(24.,(-.018,.012,.012))],t),36,t,.0012);foc=float(np.linalg.norm(c['eye']-A([.0,0,.012])));I=parchscene(t,c,foc,.0055,tip,(.55,-.25));return finish(I,c,1.5,vg=.7,sat=.80)
def s7b(t):
    tip=path([(23.2,(.075,.045,.050)),(26.1,(.080,.045,.055)),(27.0,(.040,.0,.034)),(28.,(.12,.06,.12))],t)+A([.0008*math.sin(t*15),.0006*math.sin(t*12),0]);c=cam(path([(23.2,(.09,-.33,.36)),(25.,(-.05,-.34,.335)),(26.3,(-.07,-.33,.30)),(28.,(.0,-.29,.25))],t),path([(23.2,(-.012,.02,.02)),(26.,(-.018,.01,.02)),(28.,(-.018,-.0,.012))],t),32,t,.0012);foc=path([(23.2,.46),(23.9,.40),(26.1,.385),(27.,.33),(28.,.30)],t);w=[('¿CURIOSIDAD?',t,23.70,24.64,(0,.022,.055),.158),('¿TRISTEZA?',t,25.0,26.12,(0,.022,.055),.140)]
    foc=float(np.linalg.norm(c['eye']-A([0,.01,.05]))) if t<26.3 else foc;I=parchscene(t,c,foc,.0055,tip,(.75,-.15),w);return finish(I,c,1.5,vg=.7,sat=.80)
# ================= 8 paginas que pasan
NM=['pgA_R','pf0','pf1','pf2','pf3','pf4','pf5','pf6','pgL17_R'];FT=[27.75,28.25,28.65,28.98,29.28,29.56,29.84,30.14]
def s8a(t):
    table();du=.62;done=sum(1 for f in FT if t>=f);T.settex('pageR',NM[min(done,8)]);T.settex('pageL','pgA_L' if t<FT[0]+du else('pfx' if t<30.6 else 'pgL_L'));act=[]
    for i,f in enumerate(FT):
        q=(t-f)/du
        if 0<=q<1: n=f'leaf{i%6}';T.settex(n,NM[i]);rk.setv(n,T.leaf(ez(q),i));act.append(n)
    for j in range(2):      # hojas sueltas extra para dar volumen
        q=((t-27.9)*2.3+j*.5)
        if 27.9<t<30.1: n=f'leaf{4+j}' ;q=q%1.;
        else: continue
        if n not in act: T.settex(n,'pfx');rk.setv(n,T.leaf(ez(q),j+3));act.append(n)
    c=cam(path([(27.4,(-.24,-.30,.30)),(29.,(.02,-.36,.27)),(30.4,(.10,-.25,.24)),(32.,(.115,-.135,.205))],t),path([(27.4,(.0,.03,.03)),(29.5,(.03,.035,.03)),(32.,(.083,.045,.022))],t),30,t,.0014);ob=TB['book']+TB['room'];sm=smap('tb',ob,(0,0,.03),FL,.8,2048,3);dm=rk.shadow(act,(0,0,.06),FL,.6,1024,2) if act else None;foc=float(np.linalg.norm(c['eye']-lp((.03,.0,.03),(.083,.05,.024),u_(t,29.5,30.8))));L=rk.render(ob+act,c,near=.01,far=20);S=tshade(L,c,t,sm,dm=dm,dbias=.002);I,Zb=comp([(S,L[2])],BLK(),c,foc,.0055);I=flames(I,Zb,c,t,foc,.006)
    r=np.random.RandomState(5).rand(420,5);k=min(1.,.25+done/5)*(1-.6*u_(t,30.4,31.5));P=np.stack([(r[:,0]-.5)*.40-.05*math.sin(t*3),(r[:,1]-.5)*.32,.03+.22*((r[:,2]+(t-27)*.35*(.4+r[:,3]))%1)],-1);saltair(I,Zb,c,P,.0004+.0012*r[:,4]**3,foc,.006,t*3,(1.2,1.22,1.25),.9*k);I=motes(I,Zb,c,t,170,.6,(1.,.6,.25),.0004,.5,(.03,.01,.02),foc,.006);return finish(I,c,1.5,vg=.68,sat=.80)
# ---- colina
HL={}
HX,HY=-46.,120.
def hz(x,y): return ground(x,y)+4.2*np.exp(-(((x-HX)/9)**2+((y-HY)/7)**2))
def hill():
    world()
    if HL: return
    P,F,U=Wd.gridmesh(np.arange(HX-22,HX+22.1,.28),np.arange(HY-14,HY+26,.28),lambda x,y:hz(x,y)+(nz(x/1.3,y/1.3)-.5)*.10,3.1);rk.mesh('hill',P,F,U,TX+'dirt.png');rr=np.random.RandomState(21);b=Bag();n=0
    import world as W_
    og,orr=W_.ground,W_.road;W_.ground=hz;W_.road=lambda y:np.float64(HX);W_.rocks(b,90,0,((HX-14,HX+14),(HY-8,HY+18)),.06,.7,31,clear=1.7);W_.ground,W_.road=og,orr;HL['s']=['hill']+b.flush('hr_',True)
    fig('jes',hu.Human('m',8,1.80),dict(body='skin',robe='c_jes',veil='c_hair'));cols=[('c_g1','c_lotv'),('c_g2','c_d2v'),('c_g3','c_d1v'),('c_d2','c_g1'),('c_lot','c_wveil'),('c_d1','c_g3'),('c_wrobe','c_cream'),('c_g2','c_g1'),('c_g3','c_lotv')]
    gp=[]
    for i in range(9):
        a=(i-4)*.33+rr.randn()*.05;d=2.7+.9*(i%2)+rr.rand()*.4;x=HX+d*math.sin(a)*1.15;y=HY+d*math.cos(a);nm=f'g{i}';fig(nm,hu.Human('f' if i%3==0 else 'm',20+i,1.5+.22*rr.rand(),lod=1),dict(body='skin',robe=cols[i][0],veil=cols[i][1]));z=float(hz(A([[x]]),A([[y]]))[0,0]);sc=.94;p=hu.pose_stand(head=R(X,-.10));put(nm,p,x,y,-a+rr.randn()*.1,0,z=z,scale=sc);HL.setdefault('g',[]).extend([f'{nm}.{k}' for k in('body','robe','veil')])
def s8b(t):
    hill();z0=float(hz(A([[HX]]),A([[HY]]))[0,0]);g=.5+.5*math.sin((t-31.3)*1.9);p=hu.pose_stand();p['upperarm01.R']=R(X,-.75-.18*g)@R(Y,-.05);p['lowerarm01.R']=R(X,-.55-.2*g);p['upperarm01.L']=R(X,-.40)@R(Y,.28);p['lowerarm01.L']=R(X,-.7);p['head']=R(Z_,.12*math.sin(t*.9));o=put('jes',p,HX,HY,math.pi,t,wind=.16,z=z0)
    a=u_(t,31.2,33.7);c=cam(path([(31.2,(HX+1.7,HY-4.6,z0+1.0)),(33.7,(HX-.55,HY-3.7,z0+1.42))],t),(HX+.12,HY+1.4,z0+1.42),32,t,.012);al=HL['g']+o;st=HL['s'];sm=smap('hill',st,(HX,HY,z0),DAWNS,70,2048,600);dm=rk.shadow(al,(HX,HY+1.5,z0+.8),DAWNS,14,1536,60);B=rk.render(st,c,near=.05);F=rk.render(al,c,near=.05);bs=bgshade(B,c,sm,dm,DAWN);fs=figshade(F,c,None,None,DAWN,rim=2.2,rimc=(1.2,.72,.32),aor=.12,fogd=.010);foc=3.9;I,Zb=comp([(bs,B[2]),(fs,F[2])],sky(c,t=t,**dict(SKYD,gc=(.95,.50,.17),gw=9.,gh=.13)),c,foc,.035);I=C.smoke(I,c,(.55,.30,.12),.42,t,y0=700,y1=1500,Z=Zb,z=6.);I=motes(I,Zb,c,t,420,8.,(1.2,.8,.4));I=salt_amb(I,Zb,c,t,foc,110,4.);return finish(I,c,1.02,DAWNS,.13,.6)
# ---- casa con la puerta abierta
HC={}
CX,CY=-30.,75.
def housein():
    world()
    if HC: return
    z=gz(CX,CY);HC['z']=z;b=Bag();q=Wd.quadgrid;w,h,dw,dh=5.6,3.5,1.18,2.15;y=CY;o=lambda x,zz,yy=0:A([CX+x,y+yy,z+zz])
    # fachada mira a -Y (camara); interior hacia +Y
    for yy in(0,.38):
        q(b,'adobe',o(-w/2,-.4,yy),(w/2-dw/2,0,0),(0,0,h+.4),10,14,jit=.05);q(b,'adobe',o(dw/2,-.4,yy),(w/2-dw/2,0,0),(0,0,h+.4),10,14,jit=.05);q(b,'adobe',o(-dw/2,dh,yy),(dw,0,0),(0,0,h-dh),4,6,jit=.03)
    q(b,'adobe',o(-dw/2,0),(0,.38,0),(0,0,dh),2,8);q(b,'adobe',o(dw/2,0),(0,.38,0),(0,0,dh),2,8);q(b,'adobe',o(-w/2,-.4),(0,5,0),(0,0,h+.4),14,12,jit=.08);q(b,'adobe',o(w/2,-.4),(0,5,0),(0,0,h+.4),14,12,jit=.08);q(b,'adobe2',o(-w/2,0,4.4),(w,0,0),(0,0,h),16,12,jit=.08);q(b,'road',o(-w/2,.03),(w,0,0),(0,4.5,0),12,12,uvs=2.);q(b,'wood',o(-w/2,h-.3),(w,0,0),(0,4.5,0),1,1,uvs=1.6)
    Wd.box(b,'wood',o(0,0,.10)[:2],dw+.75,.62,z+dh-.02,z+dh+.24,0,seg=5,jit=0,taper=0,uvs=1.4);Wd.box(b,'stone',o(0,0,-.12)[:2],dw+.5,.6,z-.3,z+.07,0,seg=.4,jit=.03,taper=0)
    for k in range(7): Wd.cyl(b,'wood',o(-w/2+.4+k*.8,h-.5,.1),o(-w/2+.4+k*.8,h-.5,-.42),.075,.07,9,.7)
    # hoja de la puerta abierta hacia afuera
    for k in range(5): a=1.95;d=A([-math.cos(a),-math.sin(a),0]);p0=o(-dw/2,0,-.02);Wd.box(b,'wood',(p0+d*(k+.5)*.232)[:2],.225,.055,z+.03,z+dh-.06,math.atan2(d[1],d[0]),seg=5,jit=0,taper=0,uvs=.9)
    # cosas adentro: cofre, vasijas, mesa, telas, lampara
    ob=Bag();tb=o(.35,0,2.9);Wd.box(ob,'wood',tb[:2],1.5,.8,z+.68,z+.76,.0,seg=5,jit=0,taper=0,uvs=.9)
    for sx in(-.65,.65):
        for sy in(-.3,.3): Wd.box(ob,'wood',(tb+[sx,sy,0])[:2],.09,.09,z,z+.7,0,seg=5,jit=0,taper=0)
    jr=lambda p,s:Wd.lathe(ob,'ceram',p,[(.10*s,0),(.19*s,.12*s),(.23*s,.27*s),(.19*s,.42*s),(.10*s,.53*s),(.085*s,.60*s),(.12*s,.65*s),(.10*s,.65*s),(.07*s,.58*s)],36,.3)
    jr(o(-.62,.03,1.6),1.25);jr(o(-.98,.03,2.2),1.55);jr(o(-.30,.03,2.35),.8);jr(o(.05,.76,2.85),.42);jr(o(.85,.76,2.95),.55);jr(o(.95,.03,1.5),.95);Wd.lathe(ob,'ceram',o(.42,.76,2.75),[(.03,0),(.13,.05),(.15,.085),(.135,.08),(.02,.02)],30,.3);Wd.lathe(ob,'gold',o(.62,.76,2.65),[(.05,0),(.02,.02),(.018,.10),(.055,.13),(.065,.21),(.058,.21),(.04,.14)],30,.2)
    Wd.box(ob,'wood',o(.62,0,2.0)[:2],.95,.5,z+.03,z+.45,-.25,seg=5,jit=0,taper=.02,uvs=.8);Wd.box(ob,'gold',o(.62,0,2.0)[:2],.98,.53,z+.36,z+.40,-.25,seg=5,jit=0,taper=0)
    s=np.linspace(0,1,40);v=np.linspace(0,1,24);S_,V_=np.meshgrid(s,v);i=np.arange(23*40).reshape(23,40)[:,:-1].ravel();FF=np.stack([i,i+1,i+41,i+40],-1)
    for tx,x0,yy,wd in(('c_jesm',-1.5,4.2,1.1),('c_wveil',.95,4.25,1.0)): ob.add(tx,(o(x0,0,yy)+np.stack([S_*wd,.07*np.sin(S_*22+V_*2)*(.4+V_),2.5-V_*1.7],-1)).reshape(-1,3),FF,np.stack([S_*2,V_*3],-1).reshape(-1,2))
    ob.add('c_d1',(o(.28,0,1.72)+np.stack([S_*.62,.05*np.sin(S_*17)-V_*.12*(V_>.4),.475-np.maximum(V_-.4,0)*.62+.012*np.sin(S_*30+V_*9)],-1)).reshape(-1,3),FF,np.stack([S_*2,V_*2],-1).reshape(-1,2))
    HC['s']=b.flush('hc_')+ob.flush('ho_',True);HC['lamp']=o(.33,.76+.15,2.72)
def s8c(t):
    housein();z=HC['z'];c=cam(path([(32.9,(CX+1.5,CY-5.2,z+1.15)),(34.2,(CX+.55,CY-3.3,z+1.32)),(35.6,(CX+.10,CY-1.75,z+1.36))],t),path([(32.9,(CX-.05,CY+.6,z+1.35)),(35.6,(CX+.02,CY+2.4,z+1.12))],t),30,t,.012);st=HC['s']+['midg','farg']+GS()[:0];sd=A([-.75,-.45,.32]);sd/=np.linalg.norm(sd);sm=smap('hc',st,(CX,CY,z),sd,30,2048,200);B=rk.render(st,c,near=.05);f=flick(t,3);bs=bgshade(B,c,sm,None,DAWN,sdir=sd,scol=(1.05,.62,.30),macro=0,aor=.16,sbias=.05,pts=[(HC['lamp']+A([0,-.05,.12]),A([2.2,1.0,.32])*f,1.35),(A([CX-.4,CY+1.6,z+2.2]),A([1.1,.52,.18])*f,1.0)],amb_up=(.050,.070,.125),fogd=.004);foc=path([(32.9,5.),(34.2,4.4),(35.6,4.0)],t);I,Zb=comp([(bs,B[2])],sky(c,t=t,**SKYD),c,foc,.045);I=flame(I,Zb,c,HC['lamp'],t,2,.085,1,foc,.03);I=C.smoke(I,c,(.40,.22,.10),.13,t,y0=400,y1=1800,Z=Zb,z=3.5);I=motes(I,Zb,c,t,420,6.,(1.2,.75,.35));I=salt_amb(I,Zb,c,t,foc,150,3.2,6,.003);I=C.rays(I,tuple(C.project(HC['lamp'],c)[0][:2]),.30,.5);return finish(I,c,1.45,sat=.80)
# ================= 10 la clave
FP={}
def prints():
    """huellas hundidas en el camino hasta la estatua"""
    salt()
    if FP: return
    im=np.zeros((96,48),np.float32);cv2.ellipse(im,(24,30),(13,20),0,0,360,1,-1,cv2.LINE_AA);cv2.ellipse(im,(23,72),(10,14),0,0,360,1,-1,cv2.LINE_AA);cv2.rectangle(im,(16,36),(30,68),1,-1)
    for i,(x,y,r) in enumerate(((13,9,4),(20,6,4),(27,7,4),(33,11,3),(37,16,3))): cv2.circle(im,(x,y),r,1,-1,cv2.LINE_AA)
    FP['m']=cv2.GaussianBlur(im,(0,0),1.6);L=[];y=1.;k=0
    while y<ST[1]-.10: sg=1 if k%2 else -1;L.append((float(road(np.float64(y)))+sg*.105,y,sg));y+=.62;k+=1
    L+=[(ST[0]-.10,ST[1]-.02,-1),(ST[0]+.10,ST[1]-.02,1)];FP['l']=A(L);rr=np.random.RandomState(3);G=[]
    for x,y,sg in L:
        if y<38 or y>=59: continue
        n=46 if y<59 else 0;dx=rr.randn(n)*.045;dy=rr.randn(n)*.11;xx=x+dx;yy=y+dy;G.append(np.stack([xx,yy,ground(xx[None],yy[None])[0]+.028,.0016+.0045*rr.rand(n)**3],-1))
    FP['g']=np.concatenate(G)
def stamp(B,c):
    """altera color y normal del suelo segun la huella (relieve real con la luz)"""
    x,y,z=zworld(B[2],c);Al,N,Zz=B;L=FP['l'];px=x-road(y);m=(np.abs(px)<.35)&(y>.5)&(y<ST[1]+.3)&(B[2]<40);ii=np.nonzero(m)
    if len(ii[0])==0: return B
    X_,Y_=x[ii],y[ii];k=np.clip(((Y_-1.)/.62).round().astype(int),0,len(L)-1);h=np.zeros(len(X_),np.float32);hx=h.copy();hy=h.copy();F=FP['m']
    for dk in(-1,0,1):
        l=L[np.clip(k+dk,0,len(L)-1)];u=(X_-l[:,0])*l[:,2]*-1/.135*48*.95+24;v=48-(Y_-l[:,1])/.30*96
        s=lambda a,b:np.concatenate([cv2.remap(F,a[i:i+30000].astype(np.float32)[None],b[i:i+30000].astype(np.float32)[None],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)[0] for i in range(0,len(a),30000)])
        q=s(u,v);h=np.maximum(h,q);hx+=(s(u+2,v)-s(u-2,v))*(-l[:,2]);hy+=-(s(u,v+2)-s(u,v-2))
    Al=Al.copy();N=N.copy();Al[ii[0],ii[1],:3]*=(1-.52*h)[:,None];M=c['M'][:3,:3];d=np.stack([hx*1.5,hy*1.5,0*hx],-1)@M;N[ii]=N[ii]+d.astype(np.float32)*1.1;return Al,N,Zz
def thread(I,Zb,c,t,on,glow):
    if on<=0: return I
    z0=SALT['z'];a=A([ST[0]-.01,ST[1]-.02,z0+1.20]);b=A([0,-6.,5.]);n=420;s=np.linspace(0,1,n)**2.2;P=a+(b-a)*s[:,None];P[:,2]+=-1.0*np.sin(np.pi*s)*1.3+.03*np.sin(s*28-t*3)*np.sin(np.pi*s)+.004*np.sin(s*90+t*2)*np.minimum(1,s*20);P[:,0]+=(road(P[:,1])-P[:,0])*.55*np.sin(np.pi*np.clip(s,0,1))+.10*np.sin(s*22+t*1.4)*np.sin(np.pi*s);k=s<=on;q=C.project(P,c);ov=np.zeros((H,W),np.float32);S16=16
    for i in range(n-1):
        if not k[i+1] or q[i,2]<.05 or q[i+1,2]<.05: continue
        x0,y0,x1,y1=q[i,0],q[i,1],q[i+1,0],q[i+1,1]
        if max(abs(x0),abs(x1),abs(y0),abs(y1))>4000: continue
        xi,yi=int(np.clip(x0,0,W-1)),int(np.clip(y0,0,H-1))
        if Zb[yi,xi]<q[i,2]-.12: continue
        pul=.65+.35*math.sin(s[i]*30-t*7)*glow;wd=max(1,int(round(.0055*(1+1.2*glow)*c['f']/q[i,2])));cv2.line(ov,(int(x0*S16),int(y0*S16)),(int(x1*S16),int(y1*S16)),float(pul),min(wd,12),cv2.LINE_AA,4)
    core=ov[...,None];I=I+core*C.f3([1.5,.92,.30])*(.55+1.5*glow);J=cv2.resize(ov,(W//4,H//4),interpolation=cv2.INTER_AREA);g=cv2.resize(cv2.GaussianBlur(J,(0,0),3),(W,H))*1.0+cv2.resize(cv2.GaussianBlur(J,(0,0),13),(W,H))*2.4;I=I+g[...,None]*C.f3([1.1,.58,.15])*(.35+1.9*glow)
    h=C.project(a,c)[0];yy,xx=np.mgrid[0:H//8,0:W//8].astype(np.float32);d=((xx*8-h[0])**2+(yy*8-h[1])**2)/((.16*(1+.8*glow)*c['f']/h[2])**2);return I+cv2.resize(np.exp(-d)*.5*(.4+1.3*glow)*min(1,on*30),(W,H))[...,None]*C.f3([1.3,.75,.25])
def s10(t):
    prints();z0=SALT['z'];rx=lambda y:float(road(np.float64(y)));g0=lambda y:gz(rx(y),y)
    e=path([(38.6,(rx(44)+1.3,45.2,g0(44)+1.15)),(39.9,(rx(47)+1.75,47.6,g0(47)+1.0)),(41.4,(rx(52)+1.75,52.4,g0(52)+.95)),(42.7,(rx(56)+2.4,56.4,g0(56)+.95)),(43.9,(ST[0]+2.55,ST[1]+1.7,z0+1.18)),(45.4,(ST[0]+1.25,ST[1]+3.05,z0+1.60)),(47.2,(ST[0]+.55,ST[1]+3.55,z0+1.85))],t);g=path([(38.6,(rx(38)-.3,36.,g0(38)+.75)),(39.9,(rx(46),45.6,g0(46)+.12)),(41.4,(rx(52),52.3,g0(52)+.05)),(42.7,(rx(59),59.6,z0+.55)),(43.9,(ST[0],ST[1]-.2,z0+1.12)),(45.4,(ST[0]-.02,ST[1]-1.5,z0+1.22)),(47.2,(ST[0]-.05,ST[1]-2.,z0+1.28))],t)
    c=cam(e,g,28,t,.014);dm=smap('sst',SALT['n'],(ST[0],ST[1],z0+.8),SUN,7,2048,30);B=rk.render(allstat()+PB()+GS(),c,near=.05);B=stamp(B,c);bs=bgshade(B,c,smcity(),dm,NIGHT,amb_up=(.05,.075,.145));ls=[(bs,B[2])]
    vis=C.project(A([ST[0],ST[1],z0+.8]),c)[0]
    if vis[2]>.3 and -600<vis[0]<W+600: S=rk.render(SALT['n'],c,near=.05);ls.append((saltshade(S,c,None,NIGHT,pts=[(A([ST[0]+1.6,ST[1]+1.8,z0+2.]),A([.34,.40,.52]),1.7)]),S[2]))
    foc=path([(38.6,4.),(39.8,2.4),(41.3,2.0),(42.7,3.6),(43.9,3.0),(47.2,3.7)],t);I,Zb=comp(ls,sky(c,t=t,**SKY),c,foc,.045);I=thread(I,Zb,c,t,u_(t,43.35,44.5)**1.4,ez(u_(t,45.1,45.95)));I=glint(I,Zb,c,t,1.8) if len(ls)>1 else I;I=C.smoke(I,c,(.42,.17,.05),.38,t,y0=350,y1=1800,Z=Zb,z=7.);I=saltair(I,Zb+.14,c,FP['g'][:,:3],FP['g'][:,3],foc,.02,0,(1.2,1.22,1.26));I=motes(I,Zb,c,t,360);I=salt_amb(I,Zb,c,t,foc,170,4.);return finish(I,c,1.36,SUN,.34,.45)
# ================= 11 pregunta final
def s11(t):
    dio();T.settex('pageR','pgA_R');T.settex('pageL','pgA_L');sp=DI['sp'];c=cam(path([(46.1,(.115,-.215,.105)),(48.,(.040,-.178,.100)),(50.7,(-.030,-.150,.104))],t),path([(46.1,(sp[0],.03,.030)),(50.7,(sp[0]+.003,.05,.034))],t),27,t,.0009);foc=float(np.linalg.norm(c['eye']-sp));sink=1.;S,L=dioscene(t,c,sink,foc,0,True,glow=.75,dawn=2.4,amt=.75,key=(sp+[.05,-.055,.085],A([.95,1.0,1.15]),.050));I=C.over(BLK(),S);I=C.dof(I,np.where(L[2]>1e6,20,L[2]),c['f'],foc,.0042);Zb=np.where(L[2]>1e6,1e9,L[2]).astype(np.float32);I=flames(I,Zb,c,t,foc,.006)
    q=C.project(A([0.02,.16,.085]),c)[0];I=C.smoke(I,c,(.30,.19,.09),.75,t*2,y0=250,y1=1300,Z=Zb,z=.17);yy,xx=np.mgrid[0:H//8,0:W//8].astype(np.float32);d=((xx*8-q[0])**2/520**2+(yy*8-q[1])**2/330**2);I=I+cv2.resize(np.exp(-d)*.20,(W,H))[...,None]*C.f3([1.,.62,.26])*np.clip((Zb-.20)/.15,0,1)[...,None]
    h=C.project(sp+A([0,0,.02]),c)[0];d=((xx*8-h[0])**2+(yy*8-h[1])**2)/(130.**2);I=I+cv2.resize(np.exp(-d)*.04,(W,H))[...,None]*C.f3([.8,.9,1.1]);r=np.random.RandomState(3).rand(620,5);P=np.stack([(r[:,0]-.5)*.32,-.12+r[:,1]*.26,.012+((r[:,2]*.12+t*.010*(.4+r[:,3]))%.12)],-1);saltair(I,Zb,c,P,.0002+.0004*r[:,4]**3,foc,.0030,t,(1.2,1.22,1.25),.9);I=motes(I,Zb,c,t,240,.35,(1.4,.85,.32),.00025,.7,(.01,.006,.012),foc,.005);return finish(I,c,1.5,None,sat=.86)
# ================= 12 final
OFF=54.35
def s12(t):
    dio();sk=1-ez(u_(t,49.9,51.3));T.settex('pageR','pgA_R');T.settex('pageL','pgA_L');c=cam(path([(49.7,(-.06,-.26,.17)),(51.5,(-.06,-.52,.36)),(54.,(-.045,-.92,.55)),(57.,(-.045,-1.18,.66))],t),path([(49.7,(0,.03,.03)),(51.5,(-.02,.01,.04)),(54.,(-.030,.06,.075)),(57.,(-.030,.07,.09))],t),32,t,.0016)
    lf=[1-ez(u_(t,OFF,OFF+.22))*(1.0)]+[1-ez(u_(t,a,a+.3)) for a in(52.6,52.0,51.4,53.2)];gut=1-.55*math.exp(-((t-OFF+.10)/.09)**2);lf[0]*=gut;foc=float(np.linalg.norm(c['eye']-A([-.05,.05,.04])));dioset(max(sk,0.0));ob=TB['book']+TB['room']+(dioobs() if sk>.02 else [])+(DI['st'] if sk>.6 else []);sm=smap('tb',TB['book']+TB['room'],(0,0,.03),FL,.8,2048,3);L=rk.render(ob,c,near=.01,far=20);k=lf[0];S=tshade(L,c,t,sm,(),1.12,lf,amb_up=A([.020,.033,.070])*(1.25-.25*k));I=C.over(BLK(),S);yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    I=C.dof(I,np.where(L[2]>1e6,20,L[2]),c['f'],foc,.010);Zb=np.where(L[2]>1e6,1e9,L[2]).astype(np.float32);I=flames(I,Zb,c,t,foc,.008,lf);p0=T.flamepos(0)
    if t>OFF:                       # brasa e hilo de humo
        q=C.project(p0,c)[0];em=math.exp(-(t-OFF)*1.5);C.splat(I,Zb+.02,q[None],[3.4],[[2.2*em,.55*em,.08*em]],[1.],[.9]);n=1500;age=np.linspace(0,min(t-OFF,2.6),n);r=np.random.RandomState(1).rand(n,2);h=.150*age**.85;w_=h*1.0;P=p0+np.stack([.018*np.sin(h*42-t*3.1)*np.minimum(1,h*9)+.010*np.sin(h*95+t*2.)*np.minimum(1,h*7)+.004*(r[:,0]-.5)*(1+age*3)+.012*age,.010*np.cos(h*37-t*2.4)*np.minimum(1,h*8),h],-1);p=C.project(P,c);rad=(.0009+.0040*age)*c['f']/p[:,2];J=np.zeros_like(I);C.splat(J,Zb+.05,p,rad,np.tile(C.f3([.19,.22,.30]),(n,1)),.026*np.clip(1.15-age/2.7,0,1)*np.minimum(1,age*12+.25),np.full(n,1.));I=I+cv2.GaussianBlur(J,(0,0),1.6)*1.25
    r=np.random.RandomState(5).rand(260,5);P=np.stack([(r[:,0]-.5)*.7,(r[:,1]-.5)*.5-.1,.02+.35*((r[:,2]-t*.02*(1+r[:,3]))%1)],-1);saltair(I,Zb,c,P,.0006+.0010*r[:,4]**3,foc,.012,t,A([1.2,1.22,1.25])*(.12+.88*k),.8);x=np.stack([(r[:,0]-.5)*.30,(r[:,1]-.5)*.21],-1);saltair(I,Zb+.004,c,np.stack([x[:,0],x[:,1],T.pz(x[:,0])+.001],-1),.0006+.0008*r[:,4]**2,foc,.01,0,A([1.15,1.17,1.2])*(.08+.92*k),1.-ez(sk*6));I=motes(I,Zb,c,t,160,1.,(1.,.6,.25),.0006,.5*k,(.02,.01,.015),foc,.01);return finish(I,c,1.55,vg=.8,sat=.80)
# nombre: (funcion, entra, sale)
SH=[('s1',s1,0.,2.45),('s2',s2,2.45,5.25),('s3a',s3a,5.25,7.55),('s3b',s3b,7.55,9.8),('s3c',s3c,9.8,11.75),('s4',s4,11.75,14.3),('s5a',s5a,14.3,15.05),('s5b',s5b,15.05,15.85),('s6a',s6a,15.85,19.05),('s6b',s6b,19.05,21.6),('s7a',s7a,21.6,23.55),('s7b',s7b,23.55,27.7),('s8a',s8a,27.7,31.6),('s8b',s8b,31.6,33.3),('s8c',s8c,33.3,35.1),('s9',s9,35.1,39.15),('s10',s10,39.15,46.5),('s11',s11,46.5,50.2),('s12',s12,50.2,56.25)]
HN=5   # cuadros de margen a cada lado para la transicion
if __name__=='__main__':
    rk.init();mode=sys.argv[1]
    if mode=='test':
        D={n:f for n,f,_,_ in SH};out=[]
        for a in sys.argv[3:]:
            n,t=a.split(':');t0=time.time()
            try: I=D[n](float(t))
            except Exception:
                import traceback;traceback.print_exc();continue
            t1=time.time();print(n,t,'%.2f'%(t1-t0),flush=True);out.append(C.u8(I)[...,::-1])
        cv2.imwrite(sys.argv[2],cv2.resize(np.hstack(out),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),[1,88])
    else:
        os.makedirs(rk.ROOT+'/sh',exist_ok=True)
        for n in sys.argv[2:]:
            _,f,a,b=[s for s in SH if s[0]==n][0];f0=max(0,round(a*24)-HN);f1=min(1350,round(b*24)+HN);o=f'{rk.ROOT}/sh/{n}.mkv'
            p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 24 -i - -c:v libx264 -preset veryfast -crf 6 -pix_fmt yuv444p {o}.tmp.mkv'.split(),stdin=subprocess.PIPE);t0=time.time()
            for k in range(f0,f1): p.stdin.write(C.u8(f(k/24)).tobytes())
            p.stdin.close();p.wait();os.replace(o+'.tmp.mkv',o);print(n,f1-f0,'cuadros','%.2f s/c'%((time.time()-t0)/(f1-f0)),flush=True)
