"arquitectura, plantas, ciudad y avion"
from lib import *; from props import *
def palm(loc,h=6.,lean=(.6,0),seed=1,s=1.,parent=None,fr=22):
    r=np.random.default_rng(seed); q=tx('Wood049',2.,col=(.34,.26,.18),rough=1.3); n=26; rings=[]; a=np.arange(14)*2*np.pi/14
    for i in range(n): u=i/(n-1); c=np.array((lean[0]*u**1.8,lean[1]*u**1.8,h*u)); R=(.17-.075*u+(.10*math.exp(-u*14)))*(1+.09*(i%2)); rings.append(c+np.c_[np.cos(a)*R,np.sin(a)*R,0*a])
    g=Geo(); g.loft(rings); e=empty(loc,parent); e.scale=(s,)*3; g.obj('tronco',q,True,parent=e); top=np.array((lean[0],lean[1],h)); V=[];F_=[]
    for k in range(fr):
        az=k*2.399+r.uniform(-.2,.2); el=lerp(1.15,-.35,(k/fr))+r.uniform(-.1,.1); L=r.uniform(2.1,2.8); d=np.array((math.cos(az),math.sin(az),0)); m=30; p=top.copy(); an=el; P=[]
        for j in range(m): P.append(p.copy()); p=p+(d*math.cos(an)+np.array((0,0,math.sin(an))))*L/m; an-=(.052+.02*k/fr)
        sd=np.cross(d,(0,0,1))
        for j in range(2,m):
            u=j/m; w=.62*math.sin(math.pi*min(1,u*.86+.12))**.7; dr=np.array((0,0,-.45-.3*u))*w; t=(P[j]-P[j-1])/np.linalg.norm(P[j]-P[j-1])
            for sg in(1,-1):
                tip=P[j]+sd*sg*w*.80+dr*r.uniform(.6,1.2)+t*w*.45; b=t*.028; i0=len(V); mid=(P[j]+tip)/2+np.array((0,0,.06*w)); V+=[P[j]-b,P[j]+b,mid+b*.9,mid-b*.9,tip]; F_+=[(i0,i0+1,i0+2,i0+3),(i0+3,i0+2,i0+4)]
    o=mesh('hojas',V,F_,pbr('palma',(.045,.14,.035),.42,Subsurface_Weight=0.,Sheen_Weight=.1),parent=e)
    g=Geo(); [g.lathe([(1e-4,-.11),(.09,-.03),(.10,.03),(1e-4,.11)],tuple(top+np.array((.17*math.cos(x),.17*math.sin(x),-.16))),10) for x in(0,1.3,2.6,4.,5.2)]; g.obj('cocos',pbr('coco',(.16,.13,.04),.5),True,parent=e); return e
def grass(c,w,d,n,h=.18,seed=0,col=(.06,.16,.03),fn=None):
    r=np.random.default_rng(seed); C=np.c_[r.uniform(-w/2,w/2,n),r.uniform(-d/2,d/2,n),0*np.arange(n)]+np.array(c); 
    if fn: C[:,2]+=[fn(x,y) for x,y,_ in C]
    a=r.uniform(0,6.28,n); L=h*r.uniform(.5,1.2,n); u=np.c_[np.cos(a),np.sin(a),0*a]*.006*(h/.18); t=np.c_[-np.sin(a),np.cos(a),0*a]*(L*.45)[:,None]; t[:,2]=L; V=np.stack([C-u,C+u,C+t],1).reshape(-1,3); me=[pbr('cesped%d'%i,tuple(np.array(col)*k),.6) for i,k in enumerate((1.,.7,1.4))]; o=mesh('cesped',V,[(3*i,3*i+1,3*i+2) for i in range(n)],me[0]); [o.data.materials.append(m) for m in me[1:]]; o.data.polygons.foreach_set('material_index',[i%3 for i in range(n)]); return o
def flowers(c,w,d,n,h=.4,cols=((.8,.05,.12),(.9,.35,.02),(.85,.1,.4)),seed=0):
    grass(c,w,d,n*9,h,seed,(.05,.15,.03)); r=np.random.default_rng(seed); 
    for k,cc in enumerate(cols):
        g=Geo()
        for i in range(n//len(cols)): 
            p=np.array(c)+np.array((r.uniform(-w/2,w/2),r.uniform(-d/2,d/2),h*r.uniform(.75,1.15)))
            for j in range(5): a=j*1.2566+i; s=h*.085; g.lathe([(1e-4,-s*.3),(s*.75,0),(1e-4,s*.3)],tuple(p+np.array((math.cos(a)*s*.8,-.3*s,math.sin(a)*s*.8))),7)
        g.obj('flor',pbr('pet%d'%k,cc,.55),True)
def facade(x0,w,h,y,col,parent=None,seed=0,side=0,lit=True,floors=2,balc=True,trimc=(.85,.82,.74),d=.5):
    "fachada colonial: portada, ventanas con marco y luz, balcon de madera, zocalo y tejas. mira a -Y"
    e=empty((x0,y,0),parent); r=random.Random(seed); wall=tx('PaintedPlaster017',.6,col=col,rough=1.); tr=tx('PaintedPlaster017',.8,col=trimc); wd=tx('PaintedWood007A',1.,col=r.choice([(.10,.22,.16),(.24,.09,.04),(.05,.14,.24),(.35,.04,.04)])); gl=[glow('v%d'%i,c,s) for i,(c,s) in enumerate((((1.,.50,.16),2.2),((1.,.62,.28),1.5),((.08,.07,.06),.6)))]
    box((0,d/2,h/2),(w,d,h),wall,0,e); box((0,-.03,.45),(w,.06,.9),tx('PaintedPlaster017',.8,col=tuple(np.array(col)*.35)),.01,e); box((0,-.08,h-.05),(w+.1,.20,.16),tr,.02,e); fh=h/floors; n=max(2,int(w/1.5)); st=w/n; door=r.randrange(n)
    for f in range(floors):
        for i in range(n):
            x=-w/2+st*(i+.5); dr=f==0 and i==door; hh=2.15 if dr else 1.55; z=(.0 if dr else (.85 if f==0 else fh*f+.35))+hh/2; ww=.95 if dr else .85
            box((x,-.035,z+.05),(ww+.26,.09,hh+.24),tr,.015,e); g=gl[2] if not lit and r.random()<.5 else gl[r.choice((0,0,1,2))]; box((x,-.065,z),(ww,.05,hh),g if not dr else wd,0,e)
            if dr: 
                for a in(-1,1): 
                    for zz in(.35,1.05,1.7): box((x+a*ww*.24,-.095,zz),(ww*.36,.02,.5),wd,.008,e)
            else:
                for a in(-.5,0,.5): box((x+a*ww,-.10,z),(.045,.03,hh),wd,0,e)
                for a in(-.5,-.15,.2,.5): box((x,-.10,z+a*hh),(ww,.03,.045),wd,0,e)
                if f==0: 
                    g=Geo(); [g.tube((x-ww/2+.1+k*ww*.133,-.17,z-hh/2-.05),(x-ww/2+.1+k*ww*.133,-.17,z+hh/2),.010,.010,6) for k in range(6)]; g.obj('reja',pbr('hierro',(.02,.02,.02),.5,.7),parent=e)
                else:
                    for a in(-1,1): o=box((x+a*(ww/2+.20),-.13,z),(.40,.04,hh),wd,.006,e)
        if f and balc:
            z=fh*f+.05; box((0,-.42,z),(w*.92,.84,.09),wd,.01,e); g=Geo(); [g.tube((-w*.45+k*.13,-.80,z),(-w*.45+k*.13,-.80,z+.85),.018,.018,8) for k in range(int(w*.9/.13)+1)]; g.box((0,-.80,z+.88),(w*.92,.08,.06)); [g.box((-w*.42+k*w*.21,-.40,z-.12),(.08,.8,.12)) for k in range(5)]; g.obj('balcon',wd,parent=e)
            for k in range(4): x=-w*.36+k*w*.24; g=Geo(); g.lathe([(.05,0),(.09,.16),(.075,.17)],(x,-.90,z+.62),12); g.obj('tiesto',pbr('barro',(.42,.15,.07),.8),True,parent=e)
    t=tx('RoofingTiles013A',1.2,col=(.50,.17,.08)); g=Geo(); m=int(w/.22)
    for k in range(m): x=-w/2+.11+k*.22; g.tube((x,-.55,h+.02),(x,.5,h+.42),.115,.115,10,True)
    g.obj('tejas',t,True,parent=e); return e
def winmat(seed=0,sc=(.30,.30,.30),st=3.2,lit=.42,base=(.035,.045,.065)):
    "edificio nocturno: rejilla de ventanas encendidas al azar"
    q=M('edif%d'%seed); P=q.n('ShaderNodeNewGeometry').outputs['Position']; N=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs; x,y,z=[q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs[i] for i in range(3)]; ax=q.math('GREATER_THAN',q.math('ABSOLUTE',N[0]),.5); h=q.n('ShaderNodeMix',ins={0:ax,2:x,3:y}).outputs[0]
    a=q.math('MULTIPLY',h,sc[0]); b=q.math('MULTIPLY',z,sc[2]); ia,ib=q.math('FLOOR',a),q.math('FLOOR',b); fa,fb=q.math('FRACT',a),q.math('FRACT',b); w=q.math('MULTIPLY',q.math('LESS_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',fa,.5)),.33),q.math('LESS_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',fb,.5)),.27)); w=q.math('MULTIPLY',w,q.math('LESS_THAN',q.math('ABSOLUTE',N[2]),.5))
    wn=q.n('ShaderNodeTexWhiteNoise',noise_dimensions='3D',ins={'Vector':q.n('ShaderNodeCombineXYZ',ins={0:ia,1:ib,2:q.math('ADD',ax,float(seed))}).outputs[0]}); on=q.math('LESS_THAN',wn.outputs['Value'],lit); cr=q.n('ShaderNodeSeparateColor',ins={0:wn.outputs['Color']}).outputs; c=q.ramp(cr[1],(0,(1.,.50,.18)),(.6,(1.,.72,.42)),(1,(.75,.88,1.))); e=q.math('MULTIPLY',q.math('MULTIPLY',w,on),q.math('MULTIPLY',st,q.math('ADD',.3,cr[2]))); q.bsdf(Base_Color=q.mix(w,base,(.01,.014,.022)),Roughness=.5,Emission_Color=c,Emission_Strength=e); return q.m
def hills(y,w,h,depth=60,seed=0,mat=None,base=-1.,peaks=None,nx=220,ny=26,rough=1.):
    r=np.random.default_rng(seed); ph=r.uniform(0,6.28,12); X,V=np.meshgrid(np.linspace(-w/2,w/2,nx),np.linspace(0,1,ny)); R=np.zeros_like(X)+.45*h
    if peaks is not None: R=sum(a*h*np.exp(-((X-c)/s)**2) for c,s,a in peaks)
    R=R+h*.10*sum(np.sin(X/w*6.28*(1.7**k)*2.2+ph[k])/(1.45**k) for k in range(9)); Z=R*np.sin(V*np.pi/2)**.9; rv=np.abs(np.sin(X/w*88+1.8*np.sin(V*3+X/w*31)+ph[3])); Z-=rv*h*.13*rough*np.sin(V*np.pi)**.8; Y=y+V*depth-rv*depth*.10*(1-V)
    F_=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]; return mesh('cerro',np.c_[X.ravel(),Y.ravel(),Z.ravel()+base],F_,mat,True)
def wing(g,pts,th,m=None):
    p=np.array(pts,float); c=p.mean(0); q=c+(p-c)*.86; n=len(p); v=np.vstack([np.c_[p,np.zeros(n)],np.c_[q,np.full(n,th)],np.c_[q,np.full(n,-th)]]); g.add(v if m is None else xf(v,m),[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[(2*n+i,2*n+(i+1)%n,(i+1)%n,i) for i in range(n)]+[tuple(range(n,2*n)),tuple(range(2*n,3*n))[::-1]])
def airliner(parent=None):
    "avion comercial generico, morro hacia +x, unos 38 m"
    e=empty(parent=parent); wh=pbr('blanco',(.80,.82,.85),.22,.0,Coat_Weight=.8); nv=pbr('azul',(.012,.045,.14),.22,Coat_Weight=.8); rd=pbr('rojo',(.60,.02,.03),.25,Coat_Weight=.8); al=pbr('alum',(.7,.72,.75),.2,1.)
    a=np.arange(36)*2*np.pi/36; sec=lambda x,r,dz=0,k=1.: np.c_[np.full(36,x),np.cos(a)*r*k,np.sin(a)*r+dz]
    g=Geo(); g.loft([sec(19.,.05,-.45),sec(18.7,.45,-.42),sec(17.9,1.0,-.28),sec(16.6,1.5,-.12),sec(15.,1.82,-.02),sec(13.,1.95),sec(-6.,1.95),sec(-10.,1.80,.14),sec(-14.,1.25,.60),sec(-17.5,.62,1.1),sec(-19.4,.18,1.45)]); g.obj('fus',wh,True,parent=e)
    q=glow('vent',(1.,.78,.48),6.); g=Geo(); 
    for s in(1,-1): [g.box((14-i*.62,s*1.925,.42),(.26,.05,.38)) for i in range(38)]
    g.obj('ventanillas',q,parent=e); g=Geo(); g.loft([sec(17.55,1.13,-.10)*[1,.80,.72]+[0,0,.32],sec(16.95,1.42,.0)*[1,.86,.62]+[0,0,.52]]); g.obj('parabrisas',pbr('par',(.01,.012,.016),.08,.5),True,parent=e)
    g=Geo(); 
    for s in(1,-1):
        R_=Matrix.Translation((0,0,-1.1))@Matrix.Rotation(math.radians(5)*s,4,'X'); wing(g,[(4.6,s*1.2),(-1.3,s*8.),(-5.2,s*17.),(-6.7,s*17.),(-4.7,s*6.),(-4.4,s*1.2)],.30,R_); wing(g,[(-14.2,s*.5),(-17.6,s*6.2),(-18.8,s*6.2),(-18.2,s*.4)],.12,TR(0,0,1.0)); wing(g,[(-5.2,s*17.),(-6.4,s*17.),(-7.4,s*17.35),(-6.8,s*17.35)],.1,TR(0,0,.4))
    g.obj('alas',al,True,parent=e); g=Geo(); wing(g,[(-12.6,1.2),(-17.3,7.4),(-19.3,7.4),(-18.6,1.2)],.18,RX(math.pi/2)); g.obj('cola',nv,True,parent=e)
    for s in(1,-1):
        g=Geo(); g.lathe([(.55,-2.0),(.85,-1.2),(1.02,0),(1.0,1.2),(.90,1.5),(.80,1.3),(.78,.6),(1e-4,.7)],n=32,m=TR(1.6,s*5.9,-2.15)@RY(math.pi/2)); g.box((.4,s*5.9,-1.15),(2.6,.22,.9)); g.obj('motor',nv,True,parent=e)
    g=Geo(); 
    for x,y in((13.5,0),(-1.6,2.9),(-1.6,-2.9)):
        g.tube((x,y,-1.6),(x,y,-3.7),.13,.10,10); [g.tube((x,y+d-.14,-3.75),(x,y+d+.14,-3.75),.52,.52,20) for d in(-.32,.32)]
    g.obj('tren',pbr('tren',(.03,.03,.035),.6),True,parent=e)
    for p in((4.2,1.7,-1.),(4.2,-1.7,-1.),(13.7,0,-2.2)): ball(.26,glow('faro',(1.,.95,.82),260.),p,e,12)
    ball(.14,glow('nr',(1,.05,.03),60),(-5.6,16.9,.42),e,8); ball(.14,glow('ng',(.05,1,.2),60),(-5.6,-16.9,.42),e,8); return e
def casa_rd(parent=None,col=(.05,.50,.52),col2=(.80,.16,.28)):
    "casa dominicana de madera pintada con galeria y techo de zinc; puerta en x=0 abierta. frente en y=0"
    e=empty(parent=parent); H=2.55; z0=.36; tr=tx('PaintedWood007A',1.2,col=(.86,.84,.76),bump=.4)
    def siding(x0,x1,za,zb,y=0.,c=col):
        m=tx('PaintedWood007A',.9,col=c,bump=.6); n=max(1,round((zb-za)/.16)); g=Geo()
        for i in range(n): z=za+(zb-za)*(i+.5)/n; g.box((0,-.012*(i%2)*0,z),(x1-x0,.10,.152)); g.box((0,.03,z),(x1-x0,.10,(zb-za)/n))
        g.obj('tablas',m,parent=e,loc=((x0+x1)/2,y,0),bevel=.006)
    siding(-2.9,-.52,z0,z0+H); siding(.52,2.9,z0,z0+H); siding(-.52,.52,z0+2.12,z0+H)
    for x in(-2.9,2.9): box((x,2.,z0+H/2),(.1,4.,H),tx('PaintedWood007A',.9,col=col),0,e); box((x,-.03,z0+H/2),(.13,.16,H),tr,.006,e)
    pl=tx('Planks037A',.8,mul=(.9,.7,.55)); box((0,-.85,z0-.05),(6.,1.8,.10),pl,.01,e); box((0,2,z0-.05),(5.8,4.,.10),pl,0,e); box((0,-1.76,z0-.20),(6.,.05,.32),tr,.005,e)
    for k in range(2): box((0,-1.92-.30*k,.23-.12*k),(1.7,.34,.13),tx('Concrete034',.8),.01,e)
    warm=tx('PaintedPlaster017',.7,col=(.85,.52,.22)); box((0,3.0,z0+H/2),(5.6,.1,H),warm,0,e); box((0,2,z0+H),(5.8,4.,.06),warm,0,e)
    # techo de zinc ondulado
    zn=M('zinc'); P=zn.coord('Object'); nz=zn.noise(P,1.6,6.,.65); zn.bsdf(Base_Color=zn.ramp(nz,(.35,tuple(np.array(col2)*.45)),(.62,col2)),Metallic=.25,Roughness=.42)
    def zinc(ya,za,yb,zb,x0=-3.2,x1=3.2):
        n=260; X=np.linspace(x0,x1,n); o=.020*np.sin(X*2*np.pi/.09); V=np.vstack([np.c_[X,np.full(n,ya),za+o],np.c_[X,np.full(n,yb),zb+o]]); mesh('zinc',V,[(i,i+1,n+i+1,n+i) for i in range(n-1)],zn.m,True,parent=e)
    zinc(-2.05,z0+H-.28,.02,z0+H+.22); zinc(-.25,z0+H+.16,1.9,z0+H+1.35); zinc(4.05,z0+H+.16,1.9,z0+H+1.35)
    # tapajuntas calado
    g=Geo(); [g.prism([(-.07,0),(.07,0),(.07,-.07),(.035,-.13),(0,-.16),(-.035,-.13),(-.07,-.07)],-.012,.012,TR(-3.1+i*.1455,-2.06,z0+H-.27)@RX(math.pi/2)) for i in range(43)]; g.box((0,-2.06,z0+H-.27),(6.3,.05,.07)); g.obj('calado',tr,parent=e)
    for x in(-2.9,-1.05,1.05,2.9):
        box((x,-1.68,z0+(H-.35)/2),(.12,.12,H-.35),tr,.012,e)
        for s in(1,-1): g=Geo(); a=np.linspace(0,math.pi/2,9); g.prism([(0,0)]+[(s*.34*(1-math.sin(t)),-.34*(1-math.cos(t))) for t in a][::1]+[(0,-.34)],-.02,.02,TR(x,-1.68,z0+H-.42)@RX(math.pi/2)); g.obj('pie',tr,parent=e)
    for a,b in((-2.9,-1.05),(1.05,2.9)):
        g=Geo(); g.box(((a+b)/2,-1.68,z0+.82),(b-a,.08,.07)); g.box(((a+b)/2,-1.68,z0+.13),(b-a,.06,.06)); n=int((b-a)/.13)
        for k in range(1,n): x=a+k*(b-a)/n; g.lathe([(.018,.13),(.026,.25),(.017,.36),(.030,.48),(.017,.60),(.026,.70),(.018,.82)],(x,-1.68,z0),8)
        g.obj('baranda',tr,True,parent=e)
    dc=tx('PaintedWood007A',1.,col=(.78,.30,.05))
    for x in(-.58,.58): box((x,-.04,z0+1.06),(.13,.20,2.16),tr,.008,e)
    box((0,-.04,z0+2.16),(1.32,.20,.13),tr,.008,e); d=empty((-.52,.02,z0),e); d.rotation_euler=(0,0,1.95); box((.52,0,1.04),(1.02,.05,2.06),dc,.006,d); [box((.52,-.03,z_),(.70,.02,.46),dc,.01,d) for z_ in(.42,1.05,1.66)]
    for x in(-1.9,1.9):
        box((x,-.05,z0+1.42),(1.12,.18,1.34),tr,.008,e); box((x,-.07,z0+1.42),(.92,.17,1.16),glow('vl',(1.,.50,.16),1.7),0,e)
        for s in(1,-1):
            g=Geo(); [g.box((0,0,-.52+k*.088),(.42,.012,.075)) for k in range(13)]; g.box((-.22,0,0),(.05,.05,1.2)); g.box((.22,0,0),(.05,.05,1.2)); o=g.obj('persiana',dc,parent=e,loc=(x+s*.70,-.13,z0+1.42)); o.rotation_euler=(0,0,-s*.25)
        for k in(-.23,0,.23): box((x+k,-.165,z0+1.42),(.03,.02,1.16),tr,0,e)
    return e,z0
