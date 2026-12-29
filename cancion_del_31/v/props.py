"objetos propios: tocadiscos, vinilo, microfono, reloj, cuaderno, sombrero vueltiao, flauta, tambora, guira, acordeon"
from lib import *
from PIL import Image,ImageDraw,ImageFont
RX=lambda a:Matrix.Rotation(a,4,'X'); RY=lambda a:Matrix.Rotation(a,4,'Y'); RZ=lambda a:Matrix.Rotation(a,4,'Z'); TR=lambda *p:Matrix.Translation(p)
def brass(): return pbr('laton',(.72,.45,.16),.24,1.)
def chrome(r=.14): return pbr('cromo',(.78,.79,.82),r,1.)
def gold(): return pbr('oro',(.83,.56,.20),.28,1.)
def canvas(name,w,h,fn):
    p='/tmp/cv_%s_%d.png'%(name,os.getpid()); im=Image.new('RGB',(w,h)); fn(im,ImageDraw.Draw(im)); im.save(p); return p
def imgmat(path,rough=.6,bump=None,em=0,**k):
    q=M('img'); t=q.img(path,q.n('ShaderNodeUVMap').outputs[0]); b=q.bsdf(Base_Color=t.outputs[0],Roughness=rough,**k)
    if em: q.set(b.inputs['Emission Color'],t.outputs[0]); b.inputs['Emission Strength'].default_value=em
    return q.m
F=lambda n,s:ImageFont.truetype(A('fonts',n+'.ttf'),s)
def label(lines,bg=(190,28,30),fg=(250,238,214)):
    def fn(im,d):
        W=im.width; d.rectangle((0,0,W,W),fill=bg); c=W/2
        for r,w in((.97,8),(.90,4),(.30,3)): d.ellipse((c-c*r,c-c*r,c+c*r,c+c*r),outline=fg,width=w)
        for t,y,s in lines: d.text((c,c+y*c),t,font=F('Anton',int(s*W)),fill=fg,anchor='mm')
        d.ellipse((c-20,c-20,c+20,c+20),fill=(20,20,20))
    return canvas('et%d'%abs(hash(str(lines))),1024,1024,fn)
def vinyl(R=.15,lines=(('CAPITAL',-.58,.085),('CURIOSO',.58,.085)),parent=None,bg=(190,28,30)):
    "disco con surcos reales por relieve; gira en su propio Z"
    e=empty(parent=parent); q=M('vinilo'); P=q.coord('Object'); x=q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs; r=q.math('SQRT',q.math('ADD',q.math('MULTIPLY',x[0],x[0]),q.math('MULTIPLY',x[1],x[1]))); s=q.math('SINE',q.math('MULTIPLY',r,5200*.15/R)); band=q.math('GREATER_THAN',q.math('SINE',q.math('MULTIPLY',r,300*.15/R)),-.97)
    an=q.math('ARCTAN2',x[1],x[0]); dust=q.noise(P,60/R*.15,4.,.7)
    q.bsdf(Base_Color=(.008,.008,.009),Roughness=q.math('ADD',.20,q.math('MULTIPLY',dust,.14)),Anisotropic=.8,Specular_IOR_Level=.7,Normal=q.bump(q.math('MULTIPLY',s,band),.35,.0006*R/.15))
    g=Geo(); g.lathe([(1e-4,0),(R*.995,0),(R,R*.006),(R*.995,R*.012),(R*.96,R*.0115),(R*.95,R*.008),(R*.36,R*.008),(R*.345,R*.013),(1e-4,R*.013)],n=128); g.obj('disco',q.m,True,parent=e)
    n=72; a=np.arange(n)*2*np.pi/n; rl=R*.335; v=np.c_[rl*np.cos(a),rl*np.sin(a),np.full(n,R*.0145)]; uv=[(.5+.5*math.cos(t),.5+.5*math.sin(t)) for t in a]; mesh('etiqueta',v,[tuple(range(n))],imgmat(label(lines,bg),.45),uv=uv,parent=e)
    g=Geo(); g.lathe([(R*.03,0),(R*.03,R*.05),(R*.02,R*.06),(1e-4,R*.062)],n=20); g.obj('eje',chrome(),True,parent=e); return e
def turntable(parent=None):
    "tocadiscos de maleta de los anos 50. Centro del plato en (0,0,.115)"
    e=empty(parent=parent); wood=tx('Wood049',3.2,rough=.55,Coat_Weight=.6,Coat_Roughness=.12); lea=tx('Leather026',4.,col=(.30,.022,.018),rough=1.,bump=.35)
    box((.03,0,.045),(.50,.40,.09),lea,.012,e); box((.03,0,.094),(.485,.385,.012),wood,.004,e)
    for y in(-.199,): 
        g=Geo(); [g.box((-.17+i*.0125,y,.045),(.005,.006,.055)) for i in range(20)]; g.obj('rejilla',brass(),True,.001,e)
    for x in(-.215,.275):
        for y in(-.195,.195): box((x,y,.045),(.03,.03,.094),brass(),.006,e)
    box((.03,.215,.24),(.50,.03,.30),lea,.01,e); box((.03,.198,.24),(.46,.006,.26),tx('Fabric030',5.,col=(.60,.42,.22)),.002,e)
    g=Geo(); g.lathe([(1e-4,.100),(.158,.100),(.160,.104),(.160,.112),(.155,.115),(1e-4,.115)],n=96); g.obj('plato',chrome(.22),True,parent=e)
    # brazo
    piv=empty((.205,.125,.10),e); g=Geo(); g.lathe([(.032,0),(.032,.012),(.022,.018),(.016,.045),(.018,.05),(1e-4,.052)],n=32); g.obj('base',chrome(),True,parent=piv)
    arm=empty((0,0,.040),piv); g=Geo(); g.tube((0,.055,.004),(0,-.05,.004),.0055,.0055,16); g.obj('br0',chrome(),True,parent=arm); g=Geo(); g.tube((0,.045,.004),(0,.085,.004),.015,.015,24); g.obj('contrapeso',pbr('neg',(.02,.02,.022),.3,.6),True,.002,arm)
    pts=[(0,-.05,.004),(.004,-.09,.004),(.004,-.13,.003),(-.004,-.165,.0),(-.016,-.195,-.004)]; curve(pts,.0045,chrome(),arm)
    hs=empty((-.022,-.212,-.008),arm); hs.rotation_euler=(0,0,-.38); box((0,0,0),(.018,.042,.012),pbr('crema',(.75,.66,.46),.35),.003,hs); g=Geo(); g.tube((0,-.012,-.006),(0,-.014,-.0155),.0016,.0003,8); g.obj('aguja',chrome(.1),True,parent=hs)
    for i,x in enumerate((.20,.245)): 
        g=Geo(); g.lathe([(.017,.100),(.017,.112),(.013,.116),(1e-4,.117)],(x,-.135,0),28); g.obj('perilla',pbr('cr',(.80,.70,.50),.3),True,parent=e)
    ball(.005,glow('piloto',(1.,.12,.05),30),(.222,-.10,.103),e,12)
    e['arm']=arm.name; return e,arm
def clock(R=.3,parent=None,roman=False,face=(236,224,196),rim=None,hands=(18,20,28),depth=.12,em=.0):
    "reloj de pared mirando a -Y. devuelve (raiz, set(minutos_desde_las_12))"
    e=empty(parent=parent)
    def fn(im,d):
        W=im.width; c=W/2; d.rectangle((0,0,W,W),fill=face); f=F('Anton' if not roman else 'Montserrat',int(W*.090 if not roman else W*.072))
        d.ellipse((c*.05,c*.05,W-c*.05,W-c*.05),outline=hands,width=8); d.ellipse((c*.13,c*.13,W-c*.13,W-c*.13),outline=hands,width=4)
        for i in range(60):
            a=i*math.pi/30; r0,r1=.95,(.87 if i%5 else .84); d.line((c+c*r0*math.sin(a),c-c*r0*math.cos(a),c+c*r1*math.sin(a),c-c*r1*math.cos(a)),fill=hands,width=5 if i%5 else 16)
        N='XII I II III IV V VI VII VIII IX X XI'.split() if roman else [12]+list(range(1,12))
        for i,t in enumerate(N): a=i*math.pi/6; d.text((c+c*.69*math.sin(a),c-c*.69*math.cos(a)),str(t),font=f,fill=(150,20,22) if i==0 else hands,anchor='mm')
    n=96; a=np.arange(n)*2*np.pi/n; m=imgmat(canvas('reloj%d'%roman,2048,2048,fn),.5,em=em,Coat_Weight=.0); mesh('esfera',np.c_[R*np.cos(a),0*a,R*np.sin(a)],[tuple(range(n))[::1]],m,uv=[(.5+.5*math.cos(t),.5+.5*math.sin(t)) for t in a],parent=e)
    g=Geo(); g.lathe([(R*.985,-.01*R),(R*.99,R*.07),(R*1.03,R*.11),(R*1.10,R*.12),(R*1.16,R*.07),(R*1.17,0),(R*1.15,-depth*R),(1e-4,-depth*R)],n=96,m=RX(math.pi/2)); g.obj('aro',rim or brass(),True,parent=e)
    hm=pbr('manec',tuple(np.array(hands)/900.),.3,.5); H=[]
    for L,w,y in((.50,.055,-.018),(.80,.036,-.028),(.86,.012,-.038)):
        p=empty((0,y*R*1.4,0),e); g=Geo(); W_=w*R; k=L*R; g.prism([(-W_*.5,-k*.18),(W_*.5,-k*.18),(W_*.75,k*.55),(0,k),(-W_*.75,k*.55)],-R*.004,R*.004,RX(math.pi/2)); g.obj('man',hm if len(H)<2 else pbr('seg',(.55,.02,.02),.3),True,parent=p); H.append(p)
    g=Geo(); g.lathe([(R*.045,0),(R*.045,R*.06),(R*.03,R*.075),(1e-4,R*.078)],n=24,m=RX(math.pi/2)); g.obj('tapa',rim or brass(),True,parent=e)
    def st(mn,sec=0.): H[0].rotation_euler=(0,mn*math.pi/360,0); H[1].rotation_euler=(0,mn*math.pi/30,0); H[2].rotation_euler=(0,sec*math.pi/30,0)
    return e,st
def mic(parent=None,stand=1.25,body=None,mesa=False):
    "microfono clasico de los 50 (tipo '55'). La capsula queda centrada en z=stand"
    e=empty(parent=parent); c=body or chrome(.16); dk=pbr('rej',(.03,.03,.035),.5,.6); z=stand; h=empty((0,0,z),e); h.rotation_euler=(-.18,0,0)
    def sec(z_,w,d,k=36,n=2.6): a=np.arange(k)*2*np.pi/k; x=np.sign(np.cos(a))*np.abs(np.cos(a))**(2/n)*w; y=np.sign(np.sin(a))*np.abs(np.sin(a))**(2/n)*d; return np.c_[x,y,np.full(k,z_)]
    prof=[(-.072,.022,.020),(-.066,.031,.028),(-.045,.036,.033),(0,.0385,.036),(.04,.0365,.034),(.064,.029,.027),(.076,.016,.015),(.079,.004,.004)]
    g=Geo(); g.loft([sec(z_,w*.90,d*.90) for z_,w,d in prof]); g.obj('alma',dk,True,parent=h)
    g=Geo()
    for i in range(-4,5):   # costillas verticales
        x=i*.0078; pts=[]
        for z_,w,d in prof:
            if abs(x)<w*.97: pts.append((x,-d*(1-abs(x/w)**2.6)**(1/2.6),z_))
        for s in(1,-1):
            for p,q in zip(pts[:-1],pts[1:]): g.tube((p[0],p[1]*s,p[2]),(q[0],q[1]*s,q[2]),.0016,.0016,8)
    for z_,w,d in((-.066,.031,.028),(-.022,.0378,.0350),(.0,.0390,.0366),(.022,.0380,.0352)):
        r=sec(z_,w*1.02,d*1.02); [g.tube(r[i],r[(i+1)%36],.0024,.0024,8) for i in range(36)]
    for s in(1,-1):
        for i in range(-3,4): 
            y=i*.0085; pts=[(s*w*(1-min(1,abs(y/d))**2.6)**(1/2.6),y,z_) for z_,w,d in prof if abs(y)<d*.97]; [g.tube(p,q,.0015,.0015,8) for p,q in zip(pts[:-1],pts[1:])]
    g.obj('jaula',c,True,parent=h); box((0,-.0385,0),(.034,.004,.013),pbr('placa',(.45,.02,.02),.3,.3),.002,h)
    g=Geo(); g.loft([sec(-.092,.012,.012),sec(-.080,.020,.018),sec(-.070,.026,.022)]); g.obj('cuello',c,True,parent=h)
    g=Geo(); g.tube((0,0,z-.13),(0,0,z-.085),.013,.013,24); g.tube((0,0,.03),(0,0,z-.12),.0085,.0085,24); g.lathe([(1e-4,0),(.14,0),(.142,.008),(.12,.016),(.04,.028),(.016,.045),(.0085,.06)],n=64); g.lathe([(.0085,-.04),(.017,-.035),(.017,.0),(.0085,.006)],(0,0,z*.62),24); g.obj('pie',c,True,parent=e); return e,h
def paper(name,fn,w=1024,h=1400): return imgmat(canvas(name,w,h,fn),.8)
def _pauta(im,d,seed=0,notes=True,title=None):
    W,H=im.size; r=random.Random(seed); d.rectangle((0,0,W,H),fill=(236,224,196))
    for i in range(1200): x,y=r.random()*W,r.random()*H; c=r.randint(-14,6); d.ellipse((x,y,x+r.random()*22,y+r.random()*16),fill=(232+c,219+c,190+c))
    y=170 if title is None else 240
    if title: d.text((W/2,120),title,font=F('Montserrat',64),fill=(60,40,34),anchor='mm')
    while y<H-150:
        for k in range(5): d.line((80,y+k*17,W-80,y+k*17),fill=(96,80,70),width=3)
        if notes:   # garabatos sin melodia: figuras al azar, sin clave
            x=130
            while x<W-150:
                q=y+r.randint(0,8)*8.5; up=r.random()<.5; d.ellipse((x-12,q-9,x+12,q+9),fill=(26,24,34)); d.line((x+10,q,x+10,q-58),fill=(26,24,34),width=4); x+=r.randint(46,96)
        y+=165
def notebook(parent=None,W=.17,H=.24,title=None,notes=True,cover=(.20,.05,.035),seed=0):
    "cuaderno de musica; bisagra en x=0, tapa hacia +x. devuelve raiz, tapa (rot Y 0 cerrado, -pi abierto)"
    e=empty(parent=parent); lea=tx('Leather026',4.,col=cover,rough=1.1,bump=.25); pg=paper('pag%d'%seed,lambda i,d:_pauta(i,d,seed,notes)); pg2=paper('pagb%d'%seed,lambda i,d:_pauta(i,d,seed+9,notes)); ed=pbr('canto',(.72,.64,.48),.85)
    box((W/2,0,.0025),(W,H,.005),lea,.002,e); box((W/2-.001,0,.0135),(W-.012,H-.010,.017),ed,.0015,e); plane(W-.014,H-.012,pg,(W/2-.001,0,.0224),parent=e)
    g=Geo(); g.tube((0,-H/2,.0135),(0,H/2,.0135),.0135,.0135,24); g.obj('lomo',lea,True,parent=e)
    c=empty((0,0,.0245),e); box((W/2,0,.0025),(W,H,.005),lea,.002,c); 
    for x in(W*.10,W*.955): box((x,0,.0052),(.0025,H*.92,.0008),gold(),0,c)
    for y in(-H*.46,H*.46): box((W*.5275,y,.0052),(W*.855,.0025,.0008),gold(),0,c)
    pl=plane(W-.014,H-.012,pg2,(W/2-.001,0,-.0006),(math.pi,0,0),c)
    if title:
        for i,(t,s) in enumerate(title): text(t,s,gold(),'fonts/Montserrat.ttf',.0004,(W*.53,.020-i*.030,.0052),(0,0,0),bevel=0,parent=c)
    g=Geo(); g.tube((W+.004,-H*.5+.02,.012),(W+.004,H*.10,.012),.0038,.0038,6); g.obj('lapiz',pbr('lap',(.75,.42,.05),.4),True,parent=e); g=Geo(); g.tube((W+.004,H*.10,.012),(W+.004,H*.10+.016,.012),.0038,.0004,6); g.obj('punta',pbr('mad',(.70,.5,.3),.7),parent=e)
    return e,c
def vueltiao(parent=None,R=.20):
    "sombrero vueltiao: trenzas de cana flecha en espiral, blanco y negro"
    e=empty(parent=parent); q=M('cana'); P=q.coord('Object'); x=q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs; r=q.math('SQRT',q.math('ADD',q.math('MULTIPLY',x[0],x[0]),q.math('MULTIPLY',x[1],x[1]))); an=q.math('DIVIDE',q.math('ARCTAN2',x[1],x[0]),6.28318)
    s=q.math('ADD',r,q.math('MULTIPLY',x[2],1.0)); k=q.math('MULTIPLY',s,62.); fl=q.math('FLOOR',k); fr=q.math('FRACT',k); odd=q.math('GREATER_THAN',q.math('PINGPONG',fl,2.),1.5)
    z=q.math('PINGPONG',q.math('ADD',q.math('MULTIPLY',an,64.),q.math('MULTIPLY',fr,1.)),.5); tri=q.math('LESS_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',fr,.5)),q.math('MULTIPLY',z,.85)); edge=q.math('GREATER_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',fr,.5)),.455); dark=q.math('MULTIPLY',odd,tri); dark=q.math('MAXIMUM',dark,q.math('MULTIPLY',edge,.75))
    w1=q.math('SINE',q.math('MULTIPLY',an,6.28318*420)); w2=q.math('SINE',q.math('MULTIPLY',k,6.28318*3)); wv=q.math('MULTIPLY',w1,w2); c=q.mix(dark,q.ramp(q.noise(P,30.,3.),(.3,(.62,.50,.30)),(.7,(.80,.70,.48))),(.022,.017,.014)); c=q.mix(q.math('MULTIPLY',q.math('LESS_THAN',wv,-.3),.22),c,(.25,.18,.10)); q.bsdf(Base_Color=c,Roughness=.62,Normal=q.bump(q.math('ADD',wv,q.math('MULTIPLY',edge,-2.)),.5,.0012))
    pr=[(R,.026),(R*.99,.021),(R*.90,.012),(R*.72,.004),(R*.56,.004),(R*.505,.012),(R*.49,.03),(R*.475,.065),(R*.455,.098),(R*.42,.112),(R*.36,.116),(R*.28,.108),(R*.15,.100),(1e-4,.098)]
    n=128; a=np.arange(n)*2*np.pi/n; V=[];
    for rr,z_ in pr:
        w=max(0,(rr/R-.56)/.44); V.append(np.c_[rr*np.cos(a)*.96,rr*np.sin(a)*1.06,z_*(1 if rr<R*.8 else .5)+w*w*.030*(1.05+np.cos(2*a))+(0 if rr>R*.44 else -.010*np.exp(-(rr*np.cos(a)/(R*.12))**2)*(rr<R*.40))])
    g=Geo(); g.loft([x[::-1] for x in V],False); o=g.obj('vueltiao',q.m,True,parent=e); m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=1; so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.0035
    g=Geo(); g.lathe([(R*.508,.012),(R*.502,.020),(R*.494,.034),(R*.490,.034)],n=96); b=g.obj('cinta',pbr('cinta',(.015,.012,.012),.6),True,parent=e); b.scale=(.965,1.065,1); return e
def flute(parent=None,L=.42):
    "flauta de cana (tipo gaita/millo): cana natural con nudos y agujeros"
    e=empty(parent=parent); q=M('cana2'); P=q.coord('Object'); nz=q.noise(q.n('ShaderNodeMapping',ins={'Vector':P,'Scale':(6.,160.,160.)}).outputs[0],1.,5.,.6); q.bsdf(Base_Color=q.ramp(nz,(.25,(.36,.20,.07)),(.55,(.66,.43,.17)),(.8,(.78,.58,.28))),Roughness=.36,Coat_Weight=.35,Normal=q.bump(nz,.25,.002)); r=.0125
    p=[]; 
    for x in np.linspace(0,1,60): k=sum(math.exp(-((x-c)/.012)**2) for c in(.12,.42,.74)); p.append((r*(1+.16*k),x*L))
    g=Geo(); g.lathe([(r*.7,0.004)]+p+[(r*.7,L-.004)],n=28,m=RY(math.pi/2)); g.obj('cana',q.m,True,parent=e)
    g=Geo(); [g.tube((L*x,0,r*.80),(L*x,0,r*1.03),.0036,.0040,16) for x in(.26,.33,.50,.57,.64,.81)]; g.obj('hoyos',pbr('hoyo',(.010,.006,.004),.9),parent=e)
    g=Geo(); [g.tube((L*x-.004,0,0),(L*x+.004,0,0),r*1.10,r*1.10,28) for x in(.045,.955)]; g.obj('hilo',pbr('hilo',(.42,.03,.03),.8),True,parent=e); return e
def tambora(parent=None,R=.15,L=.40):
    "tambora dominicana horizontal (eje X) con aros y cuerdas en V"
    e=empty(parent=parent); w=tx('Wood049',3.,col=(.50,.10,.05),rough=.6,Coat_Weight=.5); sk=M('cuero'); P=sk.coord('Object'); sk.bsdf(Base_Color=sk.ramp(sk.noise(P,14.,6.,.65),(.3,(.50,.36,.22)),(.7,(.80,.69,.50))),Roughness=.55,Normal=sk.bump(sk.noise(P,40.,4.),.2,.004)); rp=pbr('soga',(.72,.62,.42),.85)
    g=Geo(); g.lathe([(R*.93,-L/2),(R*1.02,-L/4),(R*1.05,0),(R*1.02,L/4),(R*.93,L/2)],n=64,m=RY(math.pi/2)); g.obj('casco',w,True,parent=e)
    for s in(1,-1):
        g=Geo(); g.lathe([(1e-4,s*(L/2+.006)),(R*.96,s*(L/2+.006)),(R*.985,s*(L/2+.002)),(R*.99,s*(L/2-.03))],n=64,m=RY(math.pi/2)); g.obj('parche',sk.m,True,parent=e)
        a=np.linspace(0,2*np.pi,65); curve([(s*(L/2-.012),R*1.04*math.cos(t),R*1.04*math.sin(t)) for t in a],.010,tx('Wood049',4.),e); 
    n=14; pts=[]
    for i in range(2*n+1): t=i*math.pi/n; s=1 if i%2 else -1; pts+= [(s*(L/2-.014),R*1.09*math.cos(t),R*1.09*math.sin(t))]
    curve(pts,.0038,rp,e); return e
def guira(parent=None,R=.05,L=.36):
    "guira metalica con relieve punteado y su peine"
    e=empty(parent=parent); q=M('guira'); P=q.coord('Object'); x=q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs; an=q.math('MULTIPLY',q.math('ARCTAN2',x[1],x[0]),30.); d=q.math('MULTIPLY',q.math('SINE',an),q.math('SINE',q.math('MULTIPLY',x[2],560.))); q.bsdf(Base_Color=(.74,.75,.78),Metallic=1.,Roughness=q.math('ADD',.22,q.math('MULTIPLY',q.noise(P,20.),.15)),Normal=q.bump(q.math('MAXIMUM',d,0.),1.,.0035))
    g=Geo(); g.lathe([(R*.55,0),(R*.60,.008),(R,.035),(R,L-.035),(R*.60,L-.008),(R*.55,L)],n=64); g.obj('cuerpo',q.m,True,parent=e); curve([(R*.95,0,L*.72),(R*1.55,0,L*.70),(R*1.6,0,L*.5),(R*1.55,0,L*.30),(R*.95,0,L*.28)],.004,chrome(),e)
    p=empty((-.11,-.05,0),e); g=Geo(); g.tube((0,0,.006),(0,.09,.006),.009,.011,16); g.obj('mango',tx('Wood049',6.,col=(.3,.12,.05)),True,parent=p); g=Geo(); [g.tube((-.008+i*.004,-.0,.006),(-.012+i*.006,-.10,.006),.0009,.0006,6) for i in range(5)]; g.obj('puas',chrome(),True,parent=p); return e
def acordeon(parent=None):
    "acordeon diatonico, fuelle abierto en X"
    e=empty(parent=parent); q=M('nacar'); P=q.coord('Object'); v=q.n('ShaderNodeTexVoronoi',ins={'Vector':P,'Scale':34.,'Randomness':1.}).outputs['Color']; g_=q.n('ShaderNodeSeparateColor',ins={0:v}).outputs[0]; q.bsdf(Base_Color=q.ramp(g_,(0,(.38,.01,.012)),(1,(.75,.04,.04))),Roughness=.16,Coat_Weight=1.,Metallic=.25); body=q.m; W_,D,H=.085,.155,.30
    st=[]
    for s in(-1,1):
        c=empty((0,0,H/2),e); st.append(c); box((0,0,0),(W_,D,H),body,.010,c); 
        for z in(-H*.47,H*.47): box((0,0,z),(W_*1.03,D*1.03,.010),chrome(),.003,c)
        g=Geo(); [g.box((0,-D/2-.001,-.09+k*.018),(W_*.62,.004,.007)) for k in range(11)]; g.obj('rejas',gold(),True,.001,c)
        g=Geo()
        if s>0:
            box((W_/2+.018,-.01,0),(.036,.05,H*.94),pbr('teclado',(.03,.02,.02),.3),.006,c); [g.tube((W_/2+.036,-.026+c_*.018,-.12+k*.024+c_*.012),(W_/2+.043,-.026+c_*.018,-.12+k*.024+c_*.012),.0072,.0065,16) for k in range(11) for c_ in range(2)]
        else: [g.tube((-W_/2-.001,-.03+c_*.022,-.07+k*.028),(-W_/2-.008,-.03+c_*.022,-.07+k*.028),.0075,.007,16) for k in range(6) for c_ in range(2)]
        g.obj('botones',pbr('perla',(.88,.86,.80),.18,Coat_Weight=1.),True,parent=c)
    n=17; b=mesh('fuelle',np.zeros((n*4,3)),[(j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i) for j in range(n-1) for i in range(4)],pbr('fuelle',(.05,.045,.05),.7),parent=e); b2=mesh('ribete',np.zeros((n*4,3)),[(j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i) for j in range(n-1) for i in range(4)],gold(),parent=e); b2.modifiers.new('w','WIREFRAME').thickness=.003
    def op(w,tilt=.0):
        st[1].location=(w/2+W_/2,0,H/2); st[0].location=(-w/2-W_/2,0,H/2); st[1].rotation_euler=(0,tilt,0); st[0].rotation_euler=(0,-tilt,0); V=[]
        for j in range(n): x=-w/2+w*j/(n-1); k=1. if j%2 else .84; z0=-tilt*x*.0; hh=H*.48*k; dd=D*.48*k; V+=[(x-math.sin(tilt)*(-hh)*(2*x/w),-dd,H/2-hh),(x-math.sin(tilt)*(-hh)*(2*x/w),dd,H/2-hh),(x+math.sin(tilt)*hh*(2*x/w),dd,H/2+hh),(x+math.sin(tilt)*hh*(2*x/w),-dd,H/2+hh)]
        for o in(b,b2): o.data.vertices.foreach_set('co',np.array(V,np.float32).ravel()); o.data.update()
    op(.26); return e,op
PAPEL=[(.85,.03,.10),(.95,.45,.02),(.02,.35,.12),(.02,.10,.50),(.60,.03,.35),(.90,.70,.05),(.85,.82,.75)]
def _picado(k):
    def fn(im,d):
        W,H=im.size; d.rectangle((0,0,W,H),fill=(255,)*3)
        r=random.Random(k); c=W/2
        for i in range(6): x=W*(i+.5)/6; d.polygon([(x-26,H),(x+26,H),(x,H-44)],fill=(0,)*3)
        for y in(26,H-92):
            for i in range(11): x=W*(i+.5)/11; d.ellipse((x-9,y-9,x+9,y+9),fill=(0,)*3)
        for i in range(8+2*(k%3)):
            n=8+2*(k%3); a=i*2*math.pi/n; x,y=c+92*math.cos(a),H*.42+92*math.sin(a); u=(math.cos(a),math.sin(a)); p=(-u[1],u[0]); d.polygon([(x-u[0]*42,y-u[1]*42),(x+p[0]*17,y+p[1]*17),(x+u[0]*42,y+u[1]*42),(x-p[0]*17,y-p[1]*17)],fill=(0,)*3)
        d.ellipse((c-26,H*.42-26,c+26,H*.42+26),fill=(0,)*3); d.ellipse((c-14,H*.42-14,c+14,H*.42+14),fill=(255,)*3)
        for sx in(.14,.86):
            for sy in(.18,.66): x,y=W*sx,H*sy; d.polygon([(x,y-26),(x+20,y),(x,y+26),(x-20,y)],fill=(0,)*3)
        for i in range(9): x=W*(i+.5)/9; d.ellipse((x-13,H*.80-20,x+13,H*.80+20),fill=(0,)*3) if i%2 else d.rectangle((x-8,H*.80-16,x+8,H*.80+16),fill=(0,)*3)
    return canvas('pic%d'%k,480,400,fn)
_pm={}
def papelm():
    for k in range(7):
        q=M('papel%d'%k); t=q.img(_picado(k),q.n('ShaderNodeUVMap').outputs[0],cs='Non-Color').outputs[0]; b=q.bsdf(Base_Color=PAPEL[k],Roughness=.7,Emission_Color=PAPEL[k],Emission_Strength=.10); tr=q.n('ShaderNodeBsdfTransparent'); mx=q.n('ShaderNodeMixShader'); q.set(mx.inputs[0],q.math('GREATER_THAN',t,.5)); q.t.links.new(tr.outputs[0],mx.inputs[1]); q.t.links.new(b.outputs[0],mx.inputs[2]); q.t.links.new(mx.outputs[0],q.o.inputs[0]); _pm[k]=q.m
def papel(a,b,sag=.35,n=9,w=.42,h=.34,seed=0,amp=1.):
    "tira de papel picado que ondea con el viento"
    if seed==0 or 0 not in _pm or _pm[0].name not in bpy.data.materials: papelm()
    p=catenary(a,b,sag,n+1); curve(p,.004,pbr('hilo',(.8,.8,.75),.8)); u=np.array(b,float)-np.array(a,float); u/=np.linalg.norm(u); nn=np.cross(u,(0,0,1)); r=np.random.default_rng(seed); nx=9
    for i in range(n):
        q0,q1=p[i],p[i+1]; mid=(q0+q1)/2; L=np.linalg.norm(q1-q0)*.94; d=(q1-q0)/np.linalg.norm(q1-q0); U,V=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,nx)); F_=[(j*nx+k,j*nx+k+1,(j+1)*nx+k+1,(j+1)*nx+k) for j in range(nx-1) for k in range(nx-1)]; uv=[(U.ravel()[k],V.ravel()[k]) for f in F_ for k in f]
        o=mesh('papel',np.zeros((nx*nx,3)),F_,_pm[(i+seed*3)%7],True,uv); ph=r.uniform(0,6.28)
        def up(t,o=o,mid=mid,d=d,L=L,ph=ph):
            dn=1-V; s=(.35*np.sin(t*2.3+ph)+.25)*dn**1.3*h*amp+.03*np.sin(6*dn-6*t+ph+3*U)*dn*amp; P=mid+((U-.5)*L)[...,None]*d+(-dn*h*.97)[...,None]*np.array((0,0,1.))+s[...,None]*nn; o.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); o.data.update()
        HAND.append(up)
def gift(loc,s,c,rb,rz=0.,parent=None):
    e=empty(loc,parent); e.rotation_euler=(0,0,rz); m=tx('Paper001',3.,mul=c,rough=.6); r=pbr('cinta',rb,.28,.2,Sheen_Weight=.5); box((0,0,s[2]/2),s,m,.006,e); box((0,0,s[2]/2),(s[0]*.14,s[1]*1.012,s[2]*1.012),r,.002,e); box((0,0,s[2]/2),(s[0]*1.012,s[1]*.14,s[2]*1.012),r,.002,e)
    for k in range(6):
        a=k*math.pi/3; L=s[0]*.26; q=[(0,0,s[2]),(math.cos(a)*L*.6,math.sin(a)*L*.6,s[2]+L*.55),(math.cos(a)*L*1.1,math.sin(a)*L*1.1,s[2]+L*.35),(math.cos(a)*L*.7,math.sin(a)*L*.7,s[2]+L*.08),(0,0,s[2]+.004)]; w=np.array((-math.sin(a),math.cos(a),0))*s[0]*.055; V=np.vstack([[np.array(x)-w,np.array(x)+w] for x in q]); mesh('lazo',V,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(4)],r,True,parent=e)
    return e
