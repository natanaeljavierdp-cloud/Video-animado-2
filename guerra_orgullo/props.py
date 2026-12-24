from geo import *
import numpy as np
rnd=np.random.RandomState
def slab(m,poly,h,mat,M=None,side=None): m.prism(poly,h,mat,M,side)
def circ(r,n=40,sy=1): a=np.linspace(0,2*pi,n+1)[:-1]; return np.c_[r*np.cos(a),r*sy*np.sin(a)]
def plate(m,r=1.0,mat='#f4efe4',rim='#1f3f9a',M=None):
    M=np.eye(4) if M is None else M
    m.lathe([(0,.0),(.55*r,.0),(.62*r,.02*r),(.72*r,.07*r),(.93*r,.13*r)],mat,56,M); m.lathe([(.93*r,.13*r),(r,.145*r),(r,.12*r)],rim,56,M); m.lathe([(r,.12*r),(.7*r,.01*r),(.5*r,-.05*r),(0,-.05*r)],mat,56,M)
def clay(m,r=1.0,h=.42,M=None,mat='#8a4022'):
    m.lathe([(0,.04),(.6*r,.05),(.88*r,h*.7),(.96*r,h)],mat,56,M); m.lathe([(.96*r,h),(1.03*r,h+.02),(1.05*r,h-.03),(.98*r,h*.6),(.66*r,0),(0,0)],mat,56,M)
def egg(m,M,s=1.0,seed=0):
    a=np.linspace(0,2*pi,61)[:-1]; w=1+.10*np.sin(3*a+seed)+.07*np.sin(5*a+2*seed)+.04*np.sin(9*a)
    G=[]
    for k,h in [(0,.050),(.25,.052),(.45,.040),(.75,.026),(.92,.020),(1.0,.006)]: G.append(np.stack([.36*k*w*np.cos(a),.32*k*w*np.sin(a),np.full(60,h)+(.012*np.sin(7*a+seed)*k)],-1))
    G=np.array(G)*s; m.grid(G[:5],'clara',cv=True,M=M,flip=True); m.grid(G[4:],'claraB',cv=True,M=M,flip=True)
    m.sph((.135*s,.135*s,.085*s),'yema',M@T(.02*s,.01*s,.055*s),16)
def mangu():
    m=MB(); plate(m,1.0,'#fbf7ee','#1c4aa8'); rg=rnd(3)
    # pure: loma cremosa con surcos en espiral
    a=np.linspace(0,2*pi,97)[:-1]; k=np.linspace(0,1,26); A,K=np.meshgrid(a,k,indexing='ij')
    r=.50*K*(1+.05*np.sin(3*A+1)+.03*np.sin(7*A)); z=.36*(1-K**2.4)**.8+.020*np.sin(2*A+K*22)*(1-K**6)+.03; z=np.maximum(z,.02)
    m.grid(np.stack([r*np.cos(A)-.10,r*np.sin(A)+.14,z],-1),'mangu',cu=True)
    # cebolla roja salteada (aros)
    for i in range(24):
        th=rg.uniform(0,2*pi); rr=.27*sqrt(rg.rand()); R0=rg.uniform(.075,.13); b=np.linspace(0,2*pi*rg.uniform(.7,1),30)
        x,y=rr*cos(th),rr*sin(th); h=.36*(1-(rr/.50)**2.4)**.8+.055+rg.uniform(0,.05)
        p=np.c_[R0*np.cos(b),R0*.8*np.sin(b),.02*np.sin(2*b+i)]; m.tube(p,.0145,'cebolla',7,M=T(x-.10,y+.14,h)@R('x',rg.uniform(-38,38))@R('y',rg.uniform(-38,38))@R('z',rg.uniform(0,360)),flat=1.7)
    # salami frito en rodajas (apiladas, a la derecha)
    for i in range(4):
        Mx=T(.52+.045*(i%2),.42-.25*i,.13+.02*i)@R('z',20)@R('y',-26)@R('x',10-4*i)
        q=circ(.19,36); m.prism(q,.045,'salami',Mx,'salamib',uv=2.4)
    # queso frito dorado (tajadas)
    for i in range(3): m.box(.40,.25,.115,'queso',T(-.56+.05*i,-.34,.15+.105*i)@R('z',24+26*i)@R('x',7),b=.035,uvs=1.6)
    m.box(.36,.23,.11,'queso',T(-.72,.06,.17)@R('z',78)@R('y',12),b=.035,uvs=1.6)
    egg(m,T(.08,-.47,.10)@R('x',9)@R('z',30),1.12,2)
    return m
def pilon():
    m=MB(); m.lathe([(.0,0),(.40,0),(.44,.05),(.40,.12),(.24,.24),(.22,.34),(.36,.52),(.52,.78),(.56,1.06),(.53,1.10)],'wood',56,uvs=(3,2)); m.lathe([(.53,1.10),(.47,1.09),(.43,.85),(.1,.8)],'woodD',56,uvs=(3,1))
    a=np.linspace(0,2*pi,81)[:-1]; k=np.linspace(0,1,22); A,K=np.meshgrid(a,k,indexing='ij'); r=.47*K*(1+.03*np.sin(5*A)); z=1.02+.38*(1-K**2.6)**.75
    P=np.stack([r*np.cos(A),r*np.sin(A),z],-1); P[...,2]+=.022*wob(P*16,4)*(1-K**5); m.grid(P,'mofongo',cu=True,uvs=(2,2))
    rg=rnd(5)
    for i in range(22):
        t=rg.uniform(0,6.28); q=.36*sqrt(rg.rand()); h=1.02+.38*(1-(q/.47)**2.6)**.75; m.sph((rg.uniform(.035,.06),.035,.03),'#a2521c' if i%3 else '#e8c060',T(q*cos(t),q*sin(t),h)@R('z',rg.uniform(0,180)),6,.3,i)
    for i in range(7):  # cilantro
        t=rg.uniform(0,6.28); q=.2*rg.rand(); m.sph((.03,.018,.008),'#3f9a34',T(q*cos(t),q*sin(t),1.42-.3*q)@R('z',rg.uniform(0,180)),5)
    M=T(.86,-.05,.10)@R('y',14)@T(0,0,0); m.lathe([(0,0),(.13,.0),(.15,.05),(.14,.22),(.075,.32),(.06,.55),(.055,.85),(.085,.92),(.08,1.0),(0,1.03)],'woodL',28,M,uvs=(2,2))
    return m
def empanadas():
    m=MB(); m.box(2.3,1.3,.09,'woodL',T(0,0,.045),b=.04,uvs=.8)
    def emp(M,s=1):
        u=np.linspace(0,pi,34); v=np.linspace(0,1,12); U,Vv=np.meshgrid(u,v,indexing='ij'); r=.46*Vv
        for sg in (1,-1):
            z=sg*(.17 if sg>0 else .05)*np.sqrt(np.clip(np.sin(U),0,1))*np.clip(1-(2*Vv-1.0)**2,0,1)**.55
            P=np.stack([r*np.cos(U),r*np.sin(U),z],-1); m.grid(P*s,'masa',M=M,flip=sg<0,uvs=(1.5,1))
        a=np.linspace(0,pi,60); p=np.c_[.465*np.cos(a),.465*np.sin(a),.012*np.sin(a*26)]*s; m.tube(p,.034*s*(1+.35*np.abs(np.sin(a*13))),'masa',9,M=M)
    emp(T(-.62,-.42,.17)@R('x',10)@R('z',6),1.25); emp(T(.58,-.40,.17)@R('x',10)@R('z',-14),1.25); emp(T(-.02,-.08,.40)@R('x',22)@R('z',2),1.3)
    m.lathe([(0,0),(.17,0),(.21,.12),(.20,.15),(.17,.13),(0,.10)],'#8a4022',28,T(1.0,.42,.09)); m.disc(.17,'#c8301c',M=T(1.0,.42,.225)); return m
def ceviche():
    m=MB(); plate(m,1.0,'#f7f5ef','#c8102e'); rg=rnd(8)
    a=np.linspace(0,2*pi,61)[:-1]
    for i in range(7):  # lechuga
        t=i*.9; P=np.stack([np.stack([k*.44*np.cos(a),k*.34*np.sin(a),.04*k*np.sin(a*9+i)+.06*k],-1) for k in np.linspace(0,1,6)],0); m.grid(P,'lechuga',cv=True,M=T(.36*cos(t),.36*sin(t),.05)@R('z',degrees(t)),flip=True)
    for i in range(46):
        t=rg.uniform(0,6.28);q=.46*sqrt(rg.rand());h=.14+.22*(1-(q/.46)**2)*rg.uniform(.5,1); s=rg.uniform(.085,.12); m.box(s*1.25,s,s*.9,'pescado',T(q*cos(t),q*sin(t),h)@R('z',rg.uniform(0,90))@R('x',rg.uniform(-30,30)),b=.022,uvs=3)
    for i in range(26):
        b=np.linspace(0,rg.uniform(2,3.6),16); R0=rg.uniform(.10,.17); t=rg.uniform(0,6.28);q=.34*sqrt(rg.rand()); m.tube(np.c_[R0*np.cos(b),R0*np.sin(b),0*b],.012,'cebolla',6,M=T(q*cos(t),q*sin(t),.42-.3*q+rg.uniform(0,.05))@R('x',rg.uniform(-40,40))@R('z',rg.uniform(0,360)),flat=1.7)
    for i in range(3): m.prism(circ(.17,30),.07,'camote',T(-.62+.06*i,.10-.22*i,.13+.02*i)@R('x',18)@R('y',22),'#a04a10')
    for i in range(2):   # choclo
        M=T(.62,.16-.30*i,.20)@R('z',70)@R('y',90)@T(0,0,-.16); m.cyl(.085,.32,'#f7e6a0',20,M)
        for zz in np.linspace(.02,.30,8):
            for k in range(12): m.sph(.026,'#fbe9a2',M@R('z',k*30+15*(int(zz*30)%2))@T(.09,0,zz),4)
    for i in range(3): m.lathe([(0,.0),(.10,.02),(.13,.09),(.128,.10),(0,.10)],'#7cc030',20,T(.18-.26*i,-.66,.12)@R('x',70 if i%2 else 40))
    for i in range(7): m.tube([(0,0,0),(.05,.02,.01),(.11,.0,0)],[.016,.018,.006],'#e02a1c',6,M=T(rg.uniform(-.3,.3),rg.uniform(-.3,.3),.42)@R('z',rg.uniform(0,360)))
    return m
def vueltiao(s=1.0,band=True):
    m=MB(); pr=[(0,.36),(.13,.37),(.24,.345),(.275,.25),(.29,.10),(.30,.02),(.36,.0),(.50,.012),(.62,.045),(.70,.10)]
    pr=[(a*s,b*s) for a,b in pr]; m.lathe(pr,'vueltiao',72,uvs=(1,1)); m.lathe([(x,z-.008*s) for x,z in pr][::-1],'vueltiao',72); 
    if band: m.lathe([(.296*s,.105*s),(.306*s,.03*s)],'#1d120c',48)
    return m
def tambor(r=.3,h=.9,body='wood',r2=None,rope='#f0e6cc',skin='cuero',belly=0,ring=None,pegs=8,bands=()):
    m=MB(); r2=r if r2 is None else r2; k=np.linspace(0,1,12); pr=[(r2+(r-r2)*t+belly*sin(pi*t),h*t) for t in k]; m.lathe(pr,body,44,uvs=(3,1.4))
    m.lathe([(r*1.0,h),(r*.98,h+.012),(0,h+.016)],skin,44); m.lathe([(0,0),(r2,0)],'woodD',40)
    m.tube(np.c_[circ(r*1.035,44),np.full(44,h-.02)],.018*(r/.3)**.5,ring or rope or 'acero',8,closed=True)
    for z0,c in bands: rr=np.interp(z0,k,[p[0] for p in pr]); m.lathe([(rr+.003,h*z0-.03),(rr+.007,h*z0),(rr+.003,h*z0+.03)],c,44)
    if rope:
        p=[]
        for i in range(pegs*2+1): 
            t=i*pi/pegs; up=i%2==0; z=h-.04 if up else h*.55; rr=(np.interp(z/h,k,[q[0] for q in pr])+.012); p.append((rr*cos(t),rr*sin(t),z))
        m.tube(p,.009,rope,5,caps=False)
        zz=h*.55; m.tube(np.c_[circ(np.interp(.55,k,[q[0] for q in pr])+.012,36),np.full(36,zz)],.012,rope,6,closed=True)
    return m
def tambora():
    """tambora dominicana horizontal: dos parches, aros y sogas"""
    m=MB(); k=np.linspace(0,1,14); m.lathe([(.27+.05*sin(pi*t),-.45+.9*t) for t in k],'woodR',48,uvs=(3,1.5))
    for sg in (-1,1): m.lathe([(.285,sg*.45),(.27,sg*.465),(0,sg*.47)],'cuero',44); m.tube(np.c_[circ(.295,44),np.full(44,sg*.43)],.024,'woodL',8,closed=True)
    p=[((.335 if i%2 else .335)*cos(i*pi/9),.335*sin(i*pi/9),(.41 if i%2 else -.41)) for i in range(18)]; m.tube(p,.011,'#f4ead0',5,closed=True)
    m.tube(np.c_[circ(.345,40),np.zeros(40)],.016,'#c8102e',6,closed=True)
    o=MB(); o.join(m,R('y',90)); 
    for x in (-.3,.3): o.tube([(x,-.3,-.34),(x,.3,-.34)],.03,'woodD'); o.tube([(x,-.28,-.62),(x,.18,-.2)],.026,'woodD'); o.tube([(x,.28,-.62),(x,-.18,-.2)],.026,'woodD')
    o.tube([(-.62,-.1,.42),(-.18,-.25,.36)],[.016,.022],'woodL'); return o
def guira():
    m=MB(); m.cyl(.15,.85,'plata',40,uvs=(1,1)); 
    for z in np.linspace(.05,.80,26): m.tube(np.c_[circ(.152,36),np.full(36,z)],.0075,'acero' if int(z*32)%2 else 'plata',5,closed=True)
    m.lathe([(.15,.85),(.06,.95),(0,.96)],'plata',32); m.lathe([(0,-.08),(.06,-.07),(.15,0)],'plata',32); m.tube([(-.15,0,.2),(-.25,0,.28),(-.25,0,.56),(-.15,0,.64)],.02,'acero')
    m.tube([(.30,-.12,.30),(.42,-.16,.55)],.03,'woodL')
    for i in range(6): m.tube([(.30+.008*i,-.12-.005*i,.30),(.17,-.10+.03*i-.07,.24+.012*i)],.004,'acero',4)
    return m
def acordeon(bando=False):
    m=MB(); c='#b01224' if not bando else 'woodD'; n=15; w=.62 if not bando else .75
    for sg in (-1,1):
        m.box(.20,.34,.56 if not bando else .36,c,T(sg*(w/2+.10),0,0)@R('y',sg*4),b=.03)
        for i in range(5 if not bando else 6):
            for j in range(3): m.cyl(.019,.03,'#f7f4ea',10,T(sg*(w/2+.205),-.10+.09*j,-.18+.09*i if not bando else -.13+.052*i)@R('y',90*sg))
        m.box(.205,.02,.40 if not bando else .26,'oro',T(sg*(w/2+.10),-.165,0)@R('y',sg*4),b=.008)
    P=[]
    for i in range(n*2+1):
        x=-w/2+w*i/(n*2); k=1.0 if i%2 else .88; h=(.27 if not bando else .175)*k; d=.165*k; zc=-.03*np.cos((x/w)*pi)*(1 if bando else 0)
        P.append([(x,-d,zc-h),(x,d,zc-h),(x,d,zc+h),(x,-d,zc+h)])
    m.grid(np.array(P),'#d8283a' if not bando else '#2a2430',cv=True,smooth=False); 
    for i in range(1,n*2,2):
        q=np.array(P[i]); m.tube(q*[1,1.01,1.01],.006,'#f0d890',4,closed=True)
    return m
def guitar(L=1.0,top='woodL',side='woodD',strings=6,body=(.19,.14,.235),deep=.10,hole=.05,neck=.045,kind='g'):
    """de pie, frente a -Y; z de 0 a L"""
    m=MB(); a=np.linspace(0,2*pi,73)[:-1]; b1,wa,b2=body; H=L*.47
    z=.5-.5*np.cos(a); 
    def half(t): return np.interp(t,[0,.04,.12,.26,.38,.52,.62,.76,.90,.97,1],[0,b2*.55,b2*.88,b2,b2*.9,wa,wa*1.02,b1,b1*.86,b1*.5,0])
    t=np.linspace(0,1,40); from scipy.ndimage import gaussian_filter1d as gf
    hw=gf(half(t),1.2); hw[0]=hw[-1]=0; pl=np.r_[np.c_[hw,t*H],np.c_[-hw[::-1],t[::-1]*H][1:-1]]
    m.prism(pl[::-1]*[1,1],deep,top,R('x',90)@T(0,0,-deep/2),side,uv=1.5,smooth=True) if False else None
    Mx=np.eye(4); Mx[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]; m.prism(pl,deep,top,Mx@T(0,0,-deep/2),side,uv=1.5,smooth=True)
    y=-deep/2-.002; Mf=lambda x,z_,o=0: T(x,y-o,z_)@R('x',90)
    m.lathe([(0,.001),(hole,.001)],'#140c08',32,Mf(0,H*.60)); m.lathe([(hole,.002),(hole*1.3,.002)],'#c8102e' if kind!='g' else '#7a2a10',32,Mf(0,H*.60)); m.lathe([(hole*1.3,.0022),(hole*1.42,.0022)],'#f4e0b0',32,Mf(0,H*.60))
    m.box(neck*3.2,.018,.03,'woodD',T(0,y-.008,H*.22),b=.005); m.box(neck,.035,L*.44,'woodD',T(0,y+.012,H+L*.17),b=.008); m.box(neck*.95,.008,L*.52,'#1c120c',T(0,y-.008,H+L*.13),b=.002)
    for i in range(12): m.box(neck*.96,.004,.004,'plata',T(0,y-.0135,H*.80+(L*.88-H*.80)*(1-2**(-(i+1)/9))/(1-2**(-13/9))))
    m.box(neck*1.6,.024,L*.12,'woodD',T(0,y+.012,L*.95)@R('x',-8),b=.008)
    for i in range(strings): x=(i/(strings-1)-.5)*neck*.75; m.tube([(x*1.5,y-.018,H*.22),(x,y-.017,L*.89)],.0016,'#f7f0dc',4,caps=False)
    for i in range(strings): sg=1 if i%2 else -1; m.sph((.014,.012,.018),'#f0ead8',T(sg*neck*1.05,y+.012,L*(.91+.035*(i//2))),6)
    return m
def maracas():
    m=MB()
    for sg,c in ((-1,'#c8102e'),(1,'#f2b21c')):
        M=T(sg*.17,0,0)@R('y',sg*16); m.tube([(0,0,0),(0,0,.42)],[.022,.018],'woodL',M=M); m.sph((.115,.115,.145),c,M@T(0,0,.52),18)
        for k in range(8): m.sph(.017,'#ffffff',M@T(0,0,.52)@R('z',k*45)@T(.114,0,0),6)
        m.tube(np.c_[circ(.108,30),np.full(30,.57)],.007,'#1c3f94',5,closed=True,M=M); m.tube(np.c_[circ(.108,30),np.full(30,.47)],.007,'#1c3f94',5,closed=True,M=M)
    return m
def arpa():
    m=MB(); # arpa llanera, plano XZ
    top=np.array([(-.55,0,1.62),(-.40,0,1.74),(-.18,0,1.70),(.02,0,1.58),(.22,0,1.56),(.42,0,1.66)]); 
    from scipy.interpolate import CubicSpline as CS
    u=np.linspace(0,1,40); tp=CS(np.linspace(0,1,6),top)(u); m.tube(tp,.055,'woodR',12,flat=.7)
    col=CS([0,.5,1],[(-.55,0,1.62),(-.62,0,.9),(-.50,0,.12)])(u); m.tube(col,.042,'woodR',12); m.sph(.06,'oro',T(-.55,0,1.64)); m.sph(.05,'oro',T(.44,0,1.68))
    A=np.array([-.48,0,.10]); B=np.array([.46,0,1.58]); d=nz(B-A); M=look(A,d,(0,1,0)); LL=np.linalg.norm(B-A)
    m.lathe([(0,0),(.22,0),(.21,.1),(.13,LL*.7),(.08,LL)],'woodL',28,M,uvs=(2,3)); m.sph((.23,.23,.07),'woodR',M)
    for i in range(30):
        t=i/29; p=A+(B-A)*(.10+.84*t); q=CS(np.linspace(0,1,6),top)(.06+.88*t); r=.20-.12*t; n=nz(np.cross(d,(0,1,0))); p=p-n*r*.95 if (p-n*r)[2]>(p+n*r)[2] else p+n*r*.95
        m.tube([p,q-[0,0,.03]],.0042,'#fff6d8' if i%7 else '#e02a1c',4,caps=False)
    m.box(.5,.34,.07,'woodD',T(-.42,0,.035),b=.02); return m
def parrilla():
    m=MB(); m.box(2.0,1.15,.10,'#2a2422',T(0,0,.10),b=.02); m.box(1.86,1.0,.06,'brasa',T(0,0,.16),b=.02,uvs=1.2); rg=rnd(2)
    for i in range(46): m.sph(rg.uniform(.05,.09),'brasa' if i%3 else '#2a1814',T(rg.uniform(-.85,.85),rg.uniform(-.42,.42),.21),6,.35,i)
    for x in (-.95,.95):
        for y in (-.5,.5): m.box(.07,.07,.52,'#1c1a1e',T(x,y,.26))
    for y in np.linspace(-.5,.5,17): m.tube([(-1.02,y,.50),(1.02,y,.50)],.013,'acero',6)
    for x in (-1.02,0,1.02): m.tube([(x,-.54,.49),(x,.54,.49)],.022,'acero',8)
    a=np.linspace(0,2*pi,41)[:-1]
    def steak(M,sx,sy,seed):
        w=1+.12*np.sin(2*a+seed)+.08*np.sin(3*a+seed*2); P=np.stack([np.stack([sx*k*w*np.cos(a),sy*k*w*np.sin(a),np.full(40,h)],-1) for k,h in [(0,.13),(.8,.13),(.96,.11),(1.0,.06),(.95,.0),(0,0)]],0); m.grid(P[:4],'carne',cv=True,M=M,flip=True,uvs=(1,2)); m.grid(P[3:],'#5a2412',cv=True,M=M,flip=True); m.tube(P[2]*[1.02,1.02,.7],.026,'#e8c890',7,M=M,closed=True)
    steak(T(-.52,.18,.52)@R('z',20),.36,.24,1); steak(T(.50,.22,.52)@R('z',-24),.34,.23,3); steak(T(-.55,-.30,.52)@R('z',-8),.32,.16,5)
    for i in range(4): b=np.linspace(-1,1,14); m.tube(np.c_[.24*b,.05*b*b,0*b],.062*np.sqrt(1-.88*b**6),'#a8341c',10,M=T(.42+.05*(i%2),-.38+.125*i-.04,.58)@R('z',-10+5*i))
    return m
def mate():
    m=MB(); m.lathe([(0,0),(.20,.01),(.36,.14),(.40,.32),(.34,.52),(.27,.62),(.26,.68)],'woodD',44,uvs=(3,2)); m.lathe([(.25,.60),(.275,.60),(.285,.70),(.255,.72),(.235,.70),(.235,.64)],'plata',44); m.lathe([(.24,.665),(.12,.70),(0,.715)],'#6f9a34',36)
    m.tube([(.05,0,.55),(.10,0,.80),(.17,0,1.06),(.30,0,1.20),(.42,0,1.24)],[.022,.02,.02,.021,.026],'plata',12); m.sph(.034,'oro',T(.125,0,.90)); m.lathe([(.18,0),(.26,.0),(.24,.05),(.2,.06)],'plata',40); return m
def tacos():
    m=MB(); a0=circ(1.0,48,.62); m.prism(a0,.07,'#2a7ab0',None,'#1c5a88'); m.tube(np.c_[a0*.97,np.full(48,.08)],.03,'#f2b21c',8,closed=True); rg=rnd(4)
    for i,y in enumerate((.34,.0,-.34)):
        M=T([.10,-.10,.08][i],y,.10)@R('z',[-5,4,-3][i])@R('x',-10); u=np.linspace(-1,1,31); v=np.linspace(-1,1,25); U,V=np.meshgrid(u,v,indexing='ij'); L=.62; ht=.50*np.sqrt(np.clip(1-V**2,0,1)); a_=U*1.45
        gap=.10; P=np.stack([V*L,np.where(np.abs(U)<.25,np.sin(U/.25*pi/2)*gap,np.sign(U)*(gap+.05*(np.abs(U)-.25))),np.where(np.abs(U)<.25,gap*(1-np.cos(U/.25*pi/2)),gap+(np.abs(U)-.25)/.75*np.maximum(ht-gap,0))],-1); P[...,1]+=.012*np.sin(V*9)*np.abs(U)
        m.grid(P,'maiz',M=M); m.grid(P*[1,.88,1]+[0,0,.012],'maiz',M=M,flip=True)
        for k in range(80):
            px=rg.uniform(-.54,.54); h=.50*np.sqrt(1-(px/.62)**2)+rg.uniform(-.10,.07); c=['ropav','carne','ropav','lechuga','#ffffff','#e0301c','lechuga','#f4d060'][k%8]; sz=.062 if k%8<4 else .036; m.sph((sz*1.3,sz,sz*.8),c,M@T(px,rg.uniform(-.09,.09),h)@R('z',rg.uniform(0,180)),6,.3,k)
    for x in (-.8,.8): m.lathe([(0,0),(.11,.02),(.14,.10),(0,.10)],'#7cc030',20,T(x,-.30,.08)@R('x',35))
    return m
def marimba(L=2.2,arco=False):
    m=MB(); n=17
    for y,h in ((-.26,.86),(.26,.86)): m.box(L*1.04,.06,.10,'woodR',T(0,y,h),b=.015,uvs=.7)
    for i in range(n):
        t=i/(n-1); x=(-.5+t)*L*.98; l=.74-.30*t; m.box(L/n*.82,l,.035,'woodL',T(x,0,.94),b=.010,uvs=1.5)
        h=.62-.44*t; m.cyl(.045,h,'woodD' if not arco else 'woodR',12,T(x,0,.86-h),r2=.052); 
    for x in (-1,1):
        for y in (-.24,.24): m.tube([(x*L*.46,y,.84),(x*L*.44,y*1.15,0)],[.035,.045],'woodR')
    m.box(L*1.0,.02,.16,'mayaA' if not arco else 'nica',T(0,-.295,.78),uvs=.8)
    if arco: b=np.linspace(0,pi,30); m.tube(np.c_[L*.52*np.cos(b),0*b-.0,.90+.42*np.sin(b)],.022,'woodL')
    for x,r in ((-.4,14),(.25,-12)): m.tube([(x,-.45,1.25),(x+.1,-.05,1.0)],.012,'woodL'); m.sph(.045,'#c8102e',T(x+.1,-.05,1.0))
    return m
def pepian():
    m=MB(); clay(m,1.0,.46); m.disc(.90,'salsa',M=T(0,0,.36)); rg=rnd(6)
    for i in range(3):
        M=T([-.34,.34,.02][i],[.10,.16,-.32][i],.42)@R('z',[30,150,265][i])@R('y',78); m.lathe([(0,0),(.12,.02),(.20,.16),(.17,.34),(.07,.48),(.05,.66),(.075,.72),(0,.75)],'#8a4a1c' if i<2 else '#94521f',22,M@T(0,0,-.3)); m.sph((.05,.06,.05),'#f4ead8',M@T(0,0,.45),8)
    for i in range(4): m.sph((.13,.10,.09),'#f0c860',T([-.05,.55,-.60,.30][i],[.45,-.22,-.24,-.55][i],.41)@R('z',i*50),10,.1,i)
    for i in range(6): m.tube([(0,0,0),(.12,.01,.02),(.26,.0,0)],[.03,.032,.02],'#4a8a30',7,M=T(rg.uniform(-.5,.5),rg.uniform(-.5,.5),.41)@R('z',rg.uniform(0,360)))
    for i in range(40): t=rg.uniform(0,6.28);q=.8*sqrt(rg.rand()); m.sph((.022,.014,.008),'#f4ead0',T(q*cos(t),q*sin(t),.375+.02),4)
    return m
def comal():
    m=MB(); m.lathe([(0,.02),(1.05,.05),(1.16,.10),(1.18,.07),(1.05,0),(0,-.02)],'#2c2624',60,T(0,0,.34)); rg=rnd(3)
    for i in range(7): m.tube([(-.75,0,.10),(.75,0,.10)],.075,'woodD',10,M=R('z',i*26)@T(0,0,.03*(i%3)))
    for i in range(24): m.sph(rg.uniform(.05,.09),'brasa',T(rg.uniform(-.7,.7),rg.uniform(-.7,.7),.09),6,.3,i)
    def pup(M,s=1,cut=False): m.lathe([(0,.10),(.22,.098),(.30,.085),(.34,.05),(.32,.015),(0,0)],'pupusa',36,M@S(s),uvs=(1,1)); 
    for i in range(6): t=i*pi/3+.3; pup(T(.70*cos(t),.70*sin(t),.42)@R('z',i*70),1.05)
    pup(T(0,0,.42),1.05); pup(T(.05,-.06,.52)@R('x',6)@R('z',40),1.05)
    for k in range(7): m.sph((.045,.03,.02),'#fff2c0',T(.05+.33*cos(-1.2-.2*k),-.06+.33*sin(-1.2-.2*k),.55),6)
    # curtido
    for i in range(36): b=np.linspace(0,1,5); m.tube(np.c_[.10*b,.02*np.sin(b*5),.02*np.sin(b*4+i)],.010,['#f6f0dc','#e8803a','#c8e09a'][i%3],5,M=T(.05+rg.uniform(-.13,.10),-.06+rg.uniform(-.12,.12),.635+rg.uniform(0,.05))@R('z',rg.uniform(0,360)))
    return m
def baleadas():
    m=MB(); plate(m,1.0,'#f7f5ef','#00a0d0'); rg=rnd(9)
    for i,(x,y,z,rz) in enumerate(((-.30,.18,.10,20),(.26,-.02,.15,-15),(-.08,-.40,.21,5))):
        M=T(x,y,z)@R('z',rz)@S(1.12); a=np.linspace(0,pi,30); 
        def half(z0,tilt,mat,fl):
            P=np.stack([np.stack([k*.55*np.cos(a),-k*.52*np.sin(a),z0+tilt*k*np.sin(a)+.012*np.sin(a*8+i)*k],-1) for k in np.linspace(0,1,8)],0); m.grid(P,mat,M=M,flip=fl,uvs=(1.2,1))
        half(0,.0,'tortilla',False); half(.018,.03,'frijol',False); half(.10,.12,'tortilla',False); half(.092,.11,'tortilla',True)
        b=np.linspace(-1.5,1.5,12); m.tube(np.c_[-0+.53*np.sin(b)*1,-.02*np.ones(12)*0+.0,.05*np.ones(12)],.055,'tortilla',8,M=M,flat=.6)
        for k in range(34):
            t=rg.uniform(.15,pi-.15); q=rg.uniform(.42,.54); c=['#fff6dc','frijol','#fff6dc','#f4d060','#7fb648'][k%5]; m.sph((.05,.035,.026),c,M@T(q*cos(t),-q*sin(t),.07+rg.uniform(0,.05)),6,.2,k)
    return m
def caracol():
    """caracol marino acostado: espira hacia la izquierda, boca rosada al frente"""
    m=MB(); nt=7*48; th=np.linspace(0,2*pi*7,nt); k=th/th[-1]; ax=np.linspace(0,1,2)
    # perfil envolvente: punta -> hombro -> canal
    a=np.linspace(0,2*pi,97); x=np.linspace(0,1,90)
    env=np.interp(x,[0,.10,.22,.34,.42,.50,.70,.88,1],[.01,.07,.14,.23,.34,.33,.21,.09,.045]); A,XX=np.meshgrid(a,x,indexing='ij'); E=np.tile(env,(97,1))
    ph=(XX*7.5-A/(2*pi))%1; step=np.where(XX<.42,.80+.20*np.abs(np.sin(ph*pi))**.6,1); kn=np.where((XX>.36)&(XX<.46),1+.22*np.clip(np.cos(A*9),0,1)**3,1)
    E=E*step*kn; m.grid(np.stack([XX*1.5-.75,E*np.cos(A),E*np.sin(A)],-1),'concha',flip=True)
    u=np.linspace(0,1,40); v=np.linspace(0,1,9); U,V=np.meshgrid(u,v,indexing='ij'); X0=-.16+.86*U; w=np.sin(pi*U)**.55
    m.grid(np.stack([X0,-.20-.20*w*(1-.25*V)-.05*w*np.sin(V*pi),-.10*w+.42*w*V],-1),'#f07f86'); m.grid(np.stack([X0,-.30-.10*w-.07*np.sin(V*pi/2)*w,-.02*w-.34*w*V],-1),'#ffb3a8',flip=True); m.tube(np.stack([X0[:,0],-.415*w[:,0]**.4+.02,.30*w[:,0]],-1),.035*np.sin(pi*np.clip(u,.02,.98))+.008,'#ffd9c4',8)
    return m
def carreta(M0=None):
    m=MB(); # cajon pintado; ruedas aparte
    for y in (-.52,.52): m.box(1.9,.05,.50,'carretaP',T(0,y,1.02),b=.01,uvs=.52)
    for x in (-.95,.95): m.box(.05,1.04,.50,'carretaP',T(x,0,1.02),b=.01,uvs=.52)
    m.box(1.9,1.04,.05,'#e2571c',T(0,0,.78)); m.box(.12,1.6,.12,'#1c50b0',T(0,0,.70)); 
    for x in np.linspace(-.9,.9,6):
        for y in (-.56,.56): m.box(.06,.05,.72,'#ffd24a',T(x,y,1.08),b=.012)
    m.box(1.9,.05,.05,'#c8102e',T(0,-.56,1.44)); m.box(1.9,.05,.05,'#c8102e',T(0,.56,1.44)); m.tube([(.95,0,.72),(2.6,0,.86)],.055,'#1c50b0'); m.box(.10,1.1,.12,'#c8102e',T(2.55,0,.92),b=.03)
    rg=rnd(5)
    for i in range(90): m.sph(rg.uniform(.05,.075),'#b01c1c' if i%4 else '#3f9a34',T(rg.uniform(-.85,.85),rg.uniform(-.45,.45),1.30+rg.uniform(0,.13)),6)
    return m
def rueda():
    m=MB(); r=.80
    for sg in (-1,1): m.disc(r*.97,'rueda',64,T(0,sg*.05,0)@R('x',90 if sg<0 else -90))
    m.lathe([(r*.97,-.05),(r,-.055),(r,.055),(r*.97,.05)],'#3a3a44',64,R('x',90)); m.lathe([(0,-.16),(.08,-.15),(.10,-.05),(.10,.05),(.08,.15),(0,.16)],'#ffd24a',28,R('x',90)); return m
def bongo():
    m=MB()
    for x,r in ((-.24,.20),(.22,.24)):
        m.lathe([(r*.86,0),(r*.98,.2),(r,.40)],'woodR',40,T(x,0,0),uvs=(2,1)); m.lathe([(r,.40),(r*.97,.415),(0,.42)],'cuero',40,T(x,0,0)); m.tube(np.c_[circ(r*1.05,40),np.full(40,.385)],.016,'oro',8,closed=True,M=T(x,0,0)); m.tube(np.c_[circ(r*.90,40),np.full(40,.03)],.013,'oro',8,closed=True,M=T(x,0,0))
        for k in range(5): t=k*1.257+.5; m.tube([(x+r*1.05*cos(t),r*1.05*sin(t),.38),(x+r*.95*cos(t),r*.95*sin(t),.06)],.008,'oro',6)
    m.box(.14,.10,.10,'woodD',T(-.02,0,.2),b=.01); return m
def ropavieja():
    m=MB(); plate(m,1.0,'#fbf7ee','#1c3f94'); rg=rnd(7); a=np.linspace(0,2*pi,61)[:-1]
    for i in range(230):
        t=rg.uniform(0,6.28);q=.47*sqrt(rg.rand()); h=.10+.24*(1-(q/.49)**2)*rg.uniform(.5,1); b=np.linspace(-1,1,7); l=rg.uniform(.10,.18); m.tube(np.c_[l*b,.03*np.sin(b*3+i),.02*np.cos(b*4+i)],rg.uniform(.013,.022),'ropav' if i%5 else '#d8662c',5,M=T(-.18+q*cos(t),-.02+q*sin(t),h)@R('z',rg.uniform(0,360))@R('y',rg.uniform(-25,25)))
    for i in range(12): b=np.linspace(0,2.2,9); m.tube(np.c_[.11*np.cos(b),.11*np.sin(b),0*b],.017,['#d8241c','#3f9a34','#f0b020'][i%3],6,M=T(-.18+rg.uniform(-.28,.28),-.02+rg.uniform(-.28,.28),.33)@R('z',rg.uniform(0,360))@R('x',30),flat=1.5)
    P=np.stack([np.stack([.62+.0+.27*k*np.cos(a),.24+.30*k*np.sin(a),.07+.26*np.sqrt(np.clip(1-k*k,0,1))+.018*np.sin(a*9+k*40)*np.cos(a*23-k*31)],-1) for k in np.linspace(0,1,10)],0); m.grid(P,'arroz',cv=True,flip=True,uvs=(2,3))
    for i in range(6): m.tube([(-.14,0,0),(0,.03,.03),(.15,0,0)],[.03,.05,.03],'#e0a030',8,M=T(.42+.09*(i%3),-.50+.09*(i//3),.13+.04*(i//3))@R('z',35+10*i),flat=1.6)
    return m
def cajon():
    m=MB(); m.box(.42,.42,.62,'woodL',T(0,0,.33),b=.02,uvs=1.1); m.box(.40,.012,.60,'woodR',T(0,-.214,.33),uvs=1.1); m.lathe([(0,.001),(.075,.001)],'#120a08',28,T(0,.212,.36)@R('x',-90))
    m.lathe([(.075,.002),(.09,.002)],'oro',28,T(0,-.222,.36)@R('x',90)); m.lathe([(0,.0021),(.075,.0021)],'#120a08',28,T(0,-.221,.36)@R('x',90)) ; return m
def pandero(r=.30,c='#c8102e'):
    m=MB(); m.lathe([(r,0),(r,.10),(r*.985,.105),(0,.106)],'cuero',40); m.lathe([(r*1.02,-.0),(r*1.03,.09),(r*1.0,.10)],'woodR',40); m.lathe([(r*1.032,.03),(r*1.036,.05),(r*1.032,.07)],c,40)
    for k in range(6): m.cyl(.012,.05,'plata',8,T(1.045*r*cos(k*1.047),1.045*r*sin(k*1.047),.02))
    return m
def gaita():
    m=MB(); 
    for x,l in ((-.07,1.25),(.07,1.15)):
        M=T(x,0,0)@R('y',x*60); m.tube([(0,0,0),(0,0,l)],[.036,.03],'woodL',14,M=M); m.sph((.05,.05,.065),'#17100c',M@T(0,0,l)); m.tube([(0,0,l),(0,-.10,l+.08)],.010,'#f7f4ea',8,M=M)
        for k in range(5 if x<0 else 2): m.sph((.012,.006,.012),'#120a08',M@T(0,-.034,.25+.09*k),6)
    return m
def trompeta():
    m=MB(); a=np.linspace(0,1,40); m.tube([(-.55,0,.0),(.25,0,0)],.016,'oro'); m.lathe([(.016,0),(.022,.10),(.04,.2),(.075,.27),(.125,.31)],'oro',32,T(.25,0,0)@R('y',90)); m.lathe([(.12,.308),(.07,.265),(.03,.18)],'#a87010',32,T(.25,0,0)@R('y',90))
    b=np.linspace(-pi/2,pi/2,14); m.tube(np.r_[[(-.2,.0,.0)],np.c_[.18+.075*np.cos(b),0*b,-.075+.075*np.sin(b)][::-1],[(-.22,0,-.15)],np.c_[-.22-.075*np.cos(b),0*b,-.075+.075*np.sin(b)]],.014,'oro')
    for x in (-.08,0,.08): m.cyl(.024,.20,'oro',14,T(x,-.0,-.17)); m.cyl(.008,.05,'plata',8,T(x,0,.03)); m.cyl(.018,.012,'plata',10,T(x,0,.075))
    m.lathe([(.016,0),(.024,-.03),(.028,-.05),(.012,-.05)],'plata',16,T(-.55,0,0)@R('y',90)); return m
# sombreros (origen = base de la copa; radio interior ~.095)
def hat(kind,c='#efe0b8',b='#17100c'):
    m=MB()
    P={'charro':[(0,.24),(.03,.24),(.075,.19),(.098,.06),(.104,0),(.16,-.01),(.24,.015),(.30,.075),(.315,.12)],'pava':[(0,.12),(.06,.12),(.092,.09),(.10,.02),(.13,0),(.20,-.012),(.27,-.03)],'fedora':[(0,.10),(.05,.115),(.085,.12),(.098,.03),(.102,0),(.14,-.006),(.165,.004)],
       'chupalla':[(0,.10),(.08,.10),(.097,.095),(.102,0),(.15,-.004),(.225,-.004)],'llanero':[(0,.10),(.05,.115),(.088,.115),(.10,.02),(.104,0),(.15,-.004),(.20,.02)],'canotier':[(0,.09),(.09,.09),(.098,.085),(.10,0),(.17,0),(.172,.006)],'panama':[(0,.10),(.05,.118),(.088,.115),(.099,.03),(.103,0),(.15,-.008),(.18,.0)]}[kind]
    m.lathe(P,c,48,uvs=(1,1)); m.lathe([(x,z-.006) for x,z in P][::-1],c,48); r0=[p for p in P if p[1]<=.03][0][0]; m.lathe([(.0985,.055),(.1055,.015)] if kind!='charro' else [(.103,.05),(.11,.005)],b,40)
    if kind=='charro':
        for r,z in ((.315,.123),(.19,-.0),(.265,.045)): m.tube(np.c_[circ(r,60),np.full(60,z)],.0065,'oro' if r>.3 else 'plata',6,closed=True)
        for k in range(12): m.sph(.012,'plata',R('z',k*30)@T(.23,0,.018),6)
    return m
