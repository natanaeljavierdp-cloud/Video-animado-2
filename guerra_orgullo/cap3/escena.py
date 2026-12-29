"""Capitulo 3: arma el mundo y aplica cada instante"""
from mundo3 import *; import guion as G
class Escena:
    def __init__(s,publico=True):
        texgen.make(); mundo.textures(); mundo.more_tex(); from cap3tex import extra; extra()
        s.arena=Arena(); s.esc=Escalera(); s.cima=Cima(); s.nub=Nubes(); s.pol=Polvo(); s.pub=Publico(s.arena.tiers) if publico else None
        s.ab={c:Abanderado(c) for c in ORD}; [a.show(False) for a in s.ab.values()]
        s.ma={}
        for c in('mx','ve'): s.ma[c]=(asta(7.0,.07).obj('asta_'+c),Tela(c,3.95),pie().obj('pie_'+c))
        s.planta=planta().obj('planta'); g={c:burbuja(c).obj('gl_'+c) for c in ORD}; s.gl=g; [ver(o,False) for o in g.values()]
        s.lluvia=[copia(g['do'],'ll%d'%i) for i in range(64)]; s.pb=[copia(g['pa'],'pb_%d'%i) for i in range(12)]; s.cin=[copia(g['hn'],'cin%d'%i) for i in range(50)]; s.bt=copia(g['hn'],'bt')
        s.losa=losa_voto().obj('losavoto'); s.tel=telefono().obj('telefono'); q=MB(); w,h=.0375,.0795; q.add([(-w,-.00445,-h),(w,-.00445,-h),(w,-.00445,h),(-w,-.00445,h)],[[0,1,2,3]],'pant',[(0,0),(1,0),(1,1),(0,1)],False); s.pant=q.obj('pantalla')
        s.bal={c:balcon(2.5 if c=='do' else 2.35).obj('bal_'+c) for c in('do','pr','pa','cu')}; s.grada=gradita().obj('gradita')
        s.dz={'do':Baile('do'),'pr':Baile('pr'),'pa':Baile('pa'),'cu':Baile('cu')}
        s.man=Person('mano',g='female',skin=paises.SK['c'],hair='long',top=('#1690c8',.018,1.9,.012,-.06),bottom=paises.pants('#22304e')); s.grav=polvo().obj('polvo'); ver(s.grav,False)
    def aplica(s,t):
        e,a,b=G.esc(t); u=t-a; p,q,fov,giro,foco,fs=G.cam(t); fr=int(round(t*24)); ab={}; fwd=nz(q-p); M=rend.cam(p,q,fov,giro); cd=bpy.context.scene.camera.data; cd.dof.use_dof=True; cd.dof.focus_distance=foco; cd.dof.aperture_fstop=1.; cd.lens=18/tan(radians(fov)/2); ap=foco/1100/fs*24; cd.dof.aperture_fstop=max(cd.lens/1000/ap,.0005); az=G.viento(t)
        so=G.sol(e); a_,h_=radians(so[0]),radians(so[1]); setm(bpy.data.objects['sol'],look((0,0,50),np.array([cos(a_)*cos(h_),sin(a_)*cos(h_),sin(h_)]))); bpy.data.lights['sol'].energy=so[2]
        baja=e in('1','2','3'); s.esc.show(not baja); s.arena.abre(0 if baja else (G.sm(t,G.w(17)+.1,G.TSUBE+.1) if e=='4' else 1)); s.esc.sube(G.TSUBE if e=='4b' else (99 if e=='4' else None),t)
        if e=='4': s.esc.show(False)
        s.nub.update(p,t); 
        s.pol.update(p,t-(G.w(17)+.1),1. if e=='4b' else G.sm(t,G.w(17)+.1,G.TSUBE+.1)) if e in('4','4b') else [ver(x[0],False) for x in s.pol.o]
        lf=G.sm(t,G.w(17)+.1,G.w(17)+.7)*(1-G.sm(t,G.TSUBE+.3,G.TSUBE+1.6)) if e in('4','4b') else 0; ver(s.arena.luz,lf>0); bpy.data.materials['luzfoso'].node_tree.nodes['fuerza'].outputs[0].default_value=2.6*lf
        if s.pub: s.pub.tras=e in('4','4b')
        if s.pub: s.pub.update(fr,None if e in('1','3') else 'do' if e=='2' else 'todos',p,fwd)
        fi=e=='16'; op=G.sm5(t,G.T16+.15,G.T16+1.7) if fi else 0; s.cima.puerta(op,.25+.75*G.sm(t,G.T16,G.T16+.8) if fi else .12)
        # quien se ve en la escalera
        vis=dict.fromkeys(ORD,False); n={c:G.niv(c,t) for c in ORD}
        if e in('8','15','15c','15b','9','9b','10','10b','11','11b'): vis=dict.fromkeys(ORD,True)
        if e=='8': vis['do']=False
        if e in('9','9b','10','10b','11','11b'): 
            for c in('hn','gt','ni'): vis[c]=False
        if e in('6','7'): vis['do']=True
        if e in('12','12b'): vis.update(hn=1,gt=1,ni=1)
        if e in('13','13b','14','14b'): vis.update(hn=1,gt=1,ni=1,cu=1,pr=1,pa=1)
        for c in ORD:
            A=s.ab[c]; A.show(bool(vis[c]))
            if vis[c]:
                st=dict(s=n[c],x=G.XC(c),az=az,lado=1)
                if c=='do': 
                    st['cae']=1-G.sm5(t,G.T6+.05,G.T6+.95) if e=='6' else 0; st['x']=G.XC(c)-.0
                    if e=='15b': st.update(yaw=0.,mira=14,gira=10*sin(t))
                if e in('9','10') : st['mira']=-20
                if e=='12':
                    k=9.4-6.0*G.lin(t,a-.1,b)*1.05; st.update(s=k,yaw=180.,x={'hn':-4.1,'gt':0,'ni':4.1}[c],Y=lambda q:-25.6-(q-9)*.44*-1*-1,Z=lambda q:q*.34,mira=0); st['Y']=lambda q:-21.6-q*.44
                if e=='12b':
                    k=1.*G.lin(t,a-.25,a+.55); st['s']=k; 
                    if k<=0: st['s']=.0
                A.update(t,st)
        for c in ORD:
            v=n[c]; f=1.
            if e=='6': v,f=(n['do']*G.outc(u/.55),1.) if c=='do' else (0,0)
            if e=='7': v,f=(v,1.) if c=='do' else (0,0)
            if e in('4b','5'): v,f=0,0
            if e in('12','12b') or (e=='8' and c in G.TNOM): v=0 if t<G.TNOM.get(c,99) else 2.; f=1+3*exp(-(t-G.TNOM.get(c,99))*4) if v else 0
            if c in('hn','gt','ni') and e in('9','9b','10','10b','11','11b'): v=0
            if e in('12','12b') and c not in G.TNOM: v=n[c]
            if e in('13','13b','14','14b') and c=='hn': f=1+1.5*exp(-max(t-(G.T13b+.75),0)*4)*(t>G.T13b+.75)+1.5*exp(-max(t-(G.T14b+1.1),0)*4)*(t>G.T14b+1.1)
            s.esc.nivel(c,v,f)
        # Mexico y Venezuela
        for c,sg in(('mx',-1),('ve',1)):
            o,te,pi_=s.ma[c]; v=e in('1','2','3','4'); [ver(x,v) for x in(o,te.o,pi_)]
            if v and e=='4': [ver(x,False) for x in(o,te.o,pi_)]
            elif v: M=T(sg*4.4,0 if e!='4' else -12.,0); sh=.06*sin(t*60)*G.lin(t,G.w(17),G.T4b)*(e=='4'); M=M@R('y',sh*20+sg*2*sin(t*1.3)*(e=='4')); setm(o,M@T(0,0,.3)); setm(pi_,M); te.update(M@T(0,0,7.15),0 if sg<0 else 180,t+(sg>0)*1.1,cae=.10,wind=.8)
        # planta rodadora
        v=e in('1','3'); ver(s.planta,v)
        if v: x=-7.5+(t-.35)*3.4 if e=='1' else 2.5+(t-a)*2.0; bz=.55*abs(sin(x*1.15)); setm(s.planta,T(x,-7.5+.5*sin(x*.5) if e=='1' else -9,.62+bz)@R('y',degrees(x/.62))@R('z',30))
        # bailes
        for c,d in s.dz.items():
            v=(c=='do' and e in('6','7','15b')) or (c=='pr' and e=='9b') or (c=='pa' and e=='10b') or (c=='cu' and e in('11','11b')); d.show(v); ver(s.bal[c],v)
            if v: dx,dy,dz=dict(do=(3.3,-7.2,-2.75),pr=(-2.7,-3.6,-1.45),pa=(2.75,-3.6,-1.45),cu=(-3.1,-3.6,-1.45))[c]; n0=87 if c=='do' else G.niv(c,(a+b)/2)-.3; M=T(G.XC(c)+dx,G.YS(n0)+dy,G.ZS(n0)+dz)@S(1.0); setm(s.bal[c],M); d.update(M@R('z',180 if e=='15b' else 0),t)
        # lluvia de comentarios dominicanos
        for i,o in enumerate(s.lluvia):
            v=e=='7'; h1=(i*.618034)%1; h2=(i*.414214+.3)%1; h3=(i*.732051+.1)%1; ta=a-.25+h1*1.9; k=(t-ta)/.95; v=v and 0<k<1; ver(o,v)
            if v: s0=n['do']; tgt=V3(G.XC('do')+(h2-.5)*2.6,G.YS(s0)-1.0-(h3)*1.6,G.ZS(s0)-.6); st_=tgt+V3((h2-.5)*9,-1.5-3*h3,11.); q_=st_+(tgt-st_)*(k**1.5); sc=.95*min(1,k*6)*min(1,(1-k)*7+.05); setm(o,T(*q_)@R('z',-14+20*sin(i+t*2))@R('y',16*sin(i*2+t*3))@S(sc*(1.0+.5*h3)))
        for i,o in enumerate(s.pb):
            v=e in('10','10b'); h1=(i*.618034)%1; h2=(i*.414214+.3)%1; k=((t-a)*.42+h1)%1; ver(o,v)
            if v: s0=n['pa']; rr=2.1+1.0*h2; an=i*2.4+t*.35; ce=V3(G.XC('pa')+(0 if e=='10' else .9),G.YS(s0),G.ZS(s0)+.6+4.6*k); q_=ce+V3(rr*cos(an),rr*.5*sin(an)+(.9 if e=='10b' else -.9),0); setm(o,T(*q_)@R('z',(-8+14*sin(i+t)) if e=='10b' else 180+14*sin(i+t))@R('y',8*sin(i*2+t*2))@S(.62*min(1,k*7)*min(1,(1-k)*7)))
        # telefono: escribir el pais y soltar el comentario
        v=e=='13'; [ver(o,v) for o in(s.tel,s.pant,*s.man.objs)]
        tl=G.TEL
        if v:
            M=T(*tl)@R('x',-36)@S(1.18); setm(s.tel,M); setm(s.pant,M); im=int(G.lin(t,G.w(117)+.05,G.w(121)+.05)*8+.01) if t<G.w(123) else (9 if t>=G.TENV else 8); s.pantalla(im)
            r=lambda x,y,z:(M@np.array([x,y,z,1.]))[:3]; kx,kz=TECLA['HONDURAS'[min(im,7)]] if im<8 else (.024,-.018); nxt=G.lin(t,G.w(117)+.05,G.w(121)+.05)*8%1 if im<8 else 0; tap=.5+.5*cos(nxt*2*pi) if im<8 else (1-G.sm(t,G.TENV-.14,G.TENV-.02)+G.sm(t,G.TENV+.04,G.TENV+.2)); s.kx=getattr(s,'kx',kx); 
            tip=r(kx,-.0060-.016*tap,kz)
            def f(_):
                pos=np.array([tl[0]+.02,tl[1]-.56,0.]); d=dict(pos=pos,yaw=180.,dz=0,pel=(0,0,0),spine=(0,0,0),head=(-30,0,0),hand_l=r(-.030,.030,-.155),curl_l=30,pole_l=(-1,.3,-.7),pole_r=(1,.3,-.7),foot_l=pos+[-.12,0,0],foot_r=pos+[.12,0,0],fyaw_l=180,fyaw_r=180); dr=nz(np.array([-.35,.72,-.38])); d['hdir_r']=dr; d['hand_r']=tip-dr*.172-np.array([.0,.0,-.012]); d['curls_r']=dict(index=9,middle=62,ring=70,pinky=74,thumb=28); d['twist_r']=TWR; d['hdir_l']=nz(M[:3,2]+M[:3,1]*.1); d['curl_l']=16; d['twist_l']=TWL; return d
            s.man.update(f,t)
        # la burbuja se vuelve escalon
        v1=e=='13' and t>=G.TENV; v2=e=='13b' and u<1.0; ver(s.bt,v1 or (v2 and u<.62))
        dst=V3(G.XC('hn'),G.YS(2)+.06,G.ZS(2)-.10)
        if v1: k=G.lin(t,G.TENV,b); k2=k*k; q_=V3(*tl)+V3(0,.05,.06)+V3(.02*k,1.3*k2,.10*k+.95*k2); setm(s.bt,T(*q_)@R('z',8+20*k)@R('x',-20*(1-k))@S(.06+.34*G.outc(k*1.3)))
        lo=False
        if v2:
            k=G.lin(u,0,.62); g=k*k*(3-2*k); st_=V3(-11.6,-15.4,3.4); q_=st_+(dst-st_)*g+V3(0,0,1.5*sin(pi*k)); ver(s.bt,k<.93); setm(s.bt,T(*q_)@R('z',10*sin(t*5))@S(.95*(1-.6*G.sm(k,.75,1)))); lo=k>=.72; kk=G.lin(k,.72,1)
            if lo: setm(s.losa,T(*(q_+V3(0,0,.35*(1-kk))))@S(.25+.75*G.back(kk),1,.4+.6*kk))
        # cincuenta iguales -> uno
        for i,o in enumerate(s.cin):
            v=e in('14','14b'); h1=(i*.618034)%1; h2=(i*.414214+.3)%1; h3=(i*.732051+.1)%1
            if v:
                gx,gy=i%8,i//8; ld=V3(-10.8+gx*1.62+.3*(h2-.5),G.YS(3+gy*2.6)+.1,G.ZS(3+gy*2.6)+.42+.1*h1); ta=G.T14+.10+1.9*(i/50)+.12*h1; k=(t-ta)/.5; v=k>0; k=min(k,1); bo=abs(sin(min((t-ta-.5)*9,pi)))*.35 if t>ta+.5 else 0; q_=ld+V3(0,-.6*(1-k),9*(1-k*k)+bo)
                if e=='14b': g=G.sm5(t,a+.12+.35*h2,a+.72+.35*h2); q_=q_+(V3(G.XC('hn'),G.YS(3)-.1,G.ZS(3)+.35)-q_)*g+V3(0,-.6,1.6)*sin(pi*g); v=g<.985; sc=.92*(1-.55*g)
                else: sc=.92
                if v: setm(o,T(*q_)@R('z',-24+16*(h3-.5)+5*sin(t*3+i))@R('y',10*(h1-.5))@S(sc))
            ver(o,bool(v))
        if e=='14b' and G.T14b+.62<=t:
            kk=G.lin(t,G.T14b+.62,G.T14b+1.05); lo=t<G.T14b+1.5; setm(s.losa,T(G.XC('hn'),G.YS(3)+.06,G.ZS(3)-.10+.5*(1-kk))@S(.2+.8*G.back(kk),1,.4+.6*kk))
        ver(s.losa,lo); ver(s.grada,e in('12','2','12b','4','4b','1','3','15','15c','5','14','13b','13'))
        return e
    def pantalla(s,i):
        m=bpy.data.materials['pant']; n=m.node_tree.nodes['im']; n.image=bpy.data.images.load(f'{GEN}tel{i}.png',check_existing=True)
TWR=float(os.environ.get('TWR','0')); TWL=float(os.environ.get('TWL','0'))
def _tec():
    o={}
    for r_,q in enumerate(('QWERTYUIOP','ASDFGHJKLÑ','ZXCVBNM')):
        for j_,l in enumerate(q): x=(750-len(q)*75)/2+j_*75+37; y=1090+r_*118+51; o[l]=((x/750-.5)*.075,(.5-y/1590)*.159)
    return o
TECLA=_tec()
def V3(*a): return np.array(a,float)
def pie():
    m=MB(); m.lathe([(0,0),(.95,0),(.95,.16),(.78,.20),(.70,.50),(.80,.56),(.80,.66),(0,.66)],'marmol',48); a=np.linspace(0,2*pi,49)[:-1]; m.tube(np.c_[.96*np.cos(a),.96*np.sin(a),np.full(48,.10)],.04,'oro',8,closed=True); return m
def gradita():
    """escalerita por la que bajan de la grada a la arena"""
    m=MB(); n=9
    for j in range(1,n+1): m.box(10.,.44,j*.34,'marmol',T(0,-21.6-j*.44,j*.17)); m.box(10.05,.05,.05,'oro',T(0,-21.6-j*.44+.22,j*.34-.02))
    for sg in(-1,1): m.box(.5,.44*n+.2,1.0,'marmol',T(sg*5.25,-21.6-.44*(n+1)/2,2.2)@R('x',-37.7)@S(1,1.27,1))
    return m
def polvo(): m=MB(); m.sph(.01,'oro'); return m
# ------------------------------------------------------------ bailes y musicos (danzas de los capitulos anteriores con instrumentos a tamano real)
class Baile:
    def __init__(s,c):
        s.g=[]; s.fij=[]; s.c=c; K=paises.SK; WHt=paises.shirt('#f4f0e6'); wp=paises.pants('#f0ece0')
        class Q(paises.Pais):
            def O(q,*a,**k): pass
            def H(q,*a,**k): pass
        def fijo(m,M,n): o=m.obj('fx_'+c+n); s.fij.append((o,M))
        if c=='do':
            q=Q('do'); s.q=q; s.dx=T(.55,-.55,0); dr=drummer(lambda t:(-1.05,.55,16),.90,0,-.40,2,0,.24,sp=.20); p=Person('tambo',g='male',race='african',skin=K['d'],hair='short',top=WHt,bottom=paises.pants('#1a3a86'),lip='#7a4038',acc=paises.A(paises.ahat('panama','#f3e6c0','#c8102e'),paises.neck('#c8102e')),gorro=True); s.g.append((p,dr)); st=MB(); [st.box(.07,.42,.40,'woodD',T(-1.14+x,.12,.20)@R('z',16)) for x in(-.22,.22)]; fijo(st,T(0,0,0),'st'); fijo(PR.tambora(),T(-1.14,.12,.36)@R('z',16)@S(1.05),'tb')
        if c=='pr':
            f=dance.skirt_dance(lambda t:(.62+.10*sin(t*1.5),-.55,22*sin(t*1.9)),dance.BEAT/2,9,.34,1.12,.66,fr=2.0,lift=.05)
            p=Person('bomba',skin=K['c'],hair='bun',top=('#f6f2e8',.012,.35,-.05,.10),skirt=dict(r=.62,length=.93,folds=18,amp=.04,bands=[(0,.42,'#f6f2e8'),(.42,.46,'#e01020'),(.46,.70,'#f6f2e8'),(.70,.74,'#1c50c8'),(.74,.93,'#f6f2e8'),(.93,1,'#e01020')],ruf=.02,hold=dict(l=(90,.80),r=(270,.80))),shoe='#f6f2e8',acc=paises.A(paises.ruf(-.06,-.18,'#f6f2e8',out=.075),paises.panuelo('#e01020','#f6f2e8'),paises.aretes('oro',.022),paises.collar('#e01020',2))); s.g.append((p,f))
            for i,(x,y,sk) in enumerate(((-1.35,.65,'e'),(-.45,1.05,'d'))):
                dr=drummer(lambda t,x=x,y=y:(x,y,8),.90,0,-.40,2,i*.9,.12); p=Person('barril%d'%i,g='male',race='african',skin=K[sk],hair='short',top=WHt,bottom=wp,lip='#7a4038',acc=paises.A(paises.ahat('pava','#ecd9a4','#e01020'),paises.belt(.105,.06,'#e01020')),gorro=True); s.g.append((p,dr)); fijo(PR.tambor(.31,.86,'woodL',.24,None,'cuero',.05,'acero',8,((.12,'#2a2a30'),(.5,'#2a2a30'),(.86,'#2a2a30'))),T(x+.06,y-.42,0),'b%d'%i)
        if c=='pa':
            f=dance.skirt_dance(lambda t:(.1+.07*sin(t*1.3),-.35,20*sin(t*1.3)),dance.BEAT,6,.22,1.12,.68,alt=True,fr=.5,lift=.03)
            p=Person('pollera',skin=K['b'],hair='braids',top=('#f8f5ee',.012,.30,-.06,.10),skirt=dict(r=.80,length=.92,folds=22,amp=.05,bands=[(0,.44,'pollera'),(.44,.50,'#f8f5ee'),(.50,.52,'#1746a8'),(.52,.90,'pollera'),(.90,1,'#f8f5ee')],ruf=.028,hold=dict(l=(90,.82),r=(270,.82)),uvs=(6,1.2)),shoe='#1746a8',acc=paises.A(paises.ruf(-.06,-.15,'pollera',out=.06),paises.ruf(-.10,-.24,'#f8f5ee',rx=.215,ry=.14,out=.07),paises.tembleques,paises.peinetas,paises.collar('oro',4),paises.aretes('oro',.016))); s.g.append((p,f))
        if c=='cu':
            def mus(n,sk,race,path,pose,acc,ph=0): p=Person('son_'+n,g='male',race=race,skin=K[sk],hair='short',top=('#f4f0e4',.020,1.88,.012,-.14),bottom=paises.pants('#ece6d6'),shoe='#f0ece4',lip='#8a4a40',acc=paises.A(paises.ahat('canotier','#f0dfae','#1c40c0',-5),paises.neck('#d01828'),paises.botones('#e8e4d8',5,0,-.06,-.42,.007),*acc),gorro=True); s.g.append((p,pose))
            def tres(p): m=MB(); m.join(PR.guitar(.92,'woodL','woodR',6,(.16,.125,.20),.10,.042,.04,'t'),T(-.20,-.225,.985)@R('y',62)@T(0,0,-.15)@S(.95)); p.rigid(m,'spine_02')
            def mano(q):
                def f(p): m=MB(); h=p.B.head['middle_01_'+q]; d=nz(h-p.B.head['hand_'+q]); e=nz(np.cross(d,[0,0,1]))*(1 if q=='r' else -1); m.tube([h-e*.05,h+e*.13],[.012,.010],'woodL',8); c_=h+e*.20; m.sph((.062,.062,.078),'#a02818',T(*c_)@look((0,0,0),e),16); m.tube([c_-e*.02+x for x in np.c_[.062*np.cos(np.linspace(0,6.28,24)),0*np.linspace(0,1,24),.062*np.sin(np.linspace(0,6.28,24))]],.006,'#f2c21c',6); p.rigid(m,'hand_'+q)
                return f
            def bongo(p): m=MB(); m.join(PR.bongo(),T(0,-.42,.80)@S(.80)); p.rigid(m,'pelvis')
            mus('tres','c','caucasian',None,dance.strum(lambda t:(-1.25,.15,22),0),[tres])
            def mar(t,b=dance.drummer(lambda t:(.05,.55,0),1.28,0,-.34,2,0,.20,sp=.14)): p=b(t); p['curl_l']=p['curl_r']=80; p['hdir_l']=np.array([-.15,-.75,.65]); p['hdir_r']=np.array([.15,-.75,.65]); return p
            mus('mar','d','african',None,mar,[mano('l'),mano('r')]); mus('bon','b','caucasian',None,dance.drummer(lambda t:(1.30,.15,-22),.98,0,-.42,2,.4,.12,sp=.14),[bongo])
        s.o=[o for p,_ in s.g for o in p.objs]+[o for o,_ in s.fij]+(s.q.objs if c=='do' else [])
    def show(s,v): [ver(o,v) for o in s.o]
    def update(s,M,t):
        for p,f in s.g: p.update(f,t); [setm(o,M) for o in p.objs]
        for o,m in s.fij: setm(o,M@m)
        if s.c=='do': s.q.setM(M@s.dx); s.q.update(t,99)
from dance import drummer
import rend
