from assets import *
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def ss(a,b,t): x=cl((t-a)/(b-a)); return x*x*(3-2*x)
def lin(a,b,t): return cl((t-a)/(b-a))
def eo(a,b,t,p=3): return 1-(1-lin(a,b,t))**p
def ei(a,b,t,p=3): return lin(a,b,t)**p
def bounce(a,b,t): x=lin(a,b,t); return 0 if x<=0 else 1-math.exp(-6*x)*math.cos(9*x)*(1-x)
def mix(a,b,k): return tuple(x*(1-k)+y*k for x,y in zip(a,b))
class Scene:
    def cam(s,loc,tgt,lens,roll=0): c=bpy.data.objects['cam']; c.data.lens=lens; look(c,loc,tgt,roll)
class SC(Scene):  # ciudad de dia: escenas 1,2,3
    shots=[('A1',0,1.62),('A2',1.62,3.45),('A3',3.45,6.25),('B1',6.25,8.15),('B2',8.15,10.35),('B3',10.35,12.1),('C1',12.1,13.3),('C2',13.3,14.35)]
    TT=[8.45,9.0,9.55,10.2,10.7,11.1]
    def __init__(s):
        reset(); s.HT=tower(); city(clear=lambda x,y:-150<y<-70 and -90<x<150); plaza()
        for k in range(12): tree((-52 if k%2 else 52,-58+k*9,0),1.15,k)
        for k in range(6): tree((-30+k*3-(20 if k<3 else -30),-56,0),1.,k+20)
        s.arb=[o for o in bpy.data.objects if o.name.startswith('arbol')]
        s.pig=piggy((0,-42,0),rot=-.9)
        # miles de alcancias
        pr=bpy.data.objects.new('tmp',None); b=set(bpy.data.objects)
        v0,f0=None,None
        q=[('ell',((0,0,.115),(.125,.092,.09)),0),('ell',((.095,0,.128),(.062,.062,.058)),0),('cap',((.14,0,.120),(.172,0,.118),.029,.031),0,(1,1,1),.012)]
        for sx in(-.068,.072):
            for sy in(-.045,.045): q.append(('cap',((sx,sy,.055),(sx,sy*1.06,.012),.025,.022),0,(1,1,1),.018))
        for sy in(-1,1): q.append(('cap',((.085,sy*.034,.172),(.108,sy*.046,.203),.019,.008),0,(1,1,1),.012))
        v0,f0,_=sdf_mesh(q,(-.18,-.12,-.015),(.22,.12,.235),.0165,.03); r=np.random.default_rng(2)
        s.chunks=[]; P=[]
        for iy in range(46):
            for ix in range(-13,14): P.append((ix*.46+(iy%2)*.23+r.normal(0,.03),-43.2+iy*.52+r.normal(0,.03),-math.pi/2+r.normal(0,.16)))
        P=[p for p in P if math.hypot(p[0],p[1]+42)>.42]; P.sort(key=lambda p:-p[1])
        for c in np.array_split(np.array(P),16):
            V=[];FF=[]
            for k,(x,y,a) in enumerate(c):
                ca,sa=math.cos(a),math.sin(a); V.append(v0@np.array([[ca,sa,0],[-sa,ca,0],[0,0,1]])+np.array([x,y,0])); FF.append(f0+k*len(v0))
            V=np.concatenate(V).astype(F);FF=np.concatenate(FF).astype(np.int32); me=bpy.data.meshes.new('mil'); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(FF.size); me.loops.foreach_set('vertex_index',FF.ravel()); me.polygons.add(len(FF)); me.polygons.foreach_set('loop_start',np.arange(0,FF.size,3,dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',[True]*len(FF)); me.materials.append(M('pig')); me.uv_layers.new(name='uv')
            o=link(bpy.data.objects.new('mil',me)); s.chunks.append(o)
        # trofeos
        s.ledge=[boxes('pretil',[(0,-47,.5,4.4,.62,1.0)],mat('marm',tex='Marble012',tint=(.72,.72,.72),gloss=.8,f0=.05),1.4),boxes('pretil2',[(0,-47,1.02,4.6,.74,.05)],mat('marm',tex='Marble012'),1.4)]
        s.tro=[trophy((-1.25+k*.5,-47,1.15),1.) for k in range(6)]
        # grafico
        s.bars=[]; hs=[8,14,12,22,30,27,42,58,74,98,130]
        s.hs=hs
        for k,h in enumerate(hs): b=boxes('barra',[(0,0,.5,4.2,4.2,1)],M('green'),1.); b.location=(27+k*5.6,-30-k*1.2,0); s.bars.append(b)
        s.tip=empty(); s.line=None; s.cv=bpy.data.curves.new('lin','CURVE'); s.cv.dimensions='3D'; s.cv.bevel_depth=.75; s.cv.bevel_resolution=4; s.cv.materials.append(M('greenE')); s.lo=link(bpy.data.objects.new('lin',s.cv)); s.arrow=lathe('punta',[(.0001,5),(2.4,0),(.0001,0)],M('greenE'),32,1.)
        s.sun=(-.55,-.62,.56); s.E=Env('DaySkyHDRI063B-4K',s.sun,1.75,ground=(.32,.35,.38)); s.sun=tuple(s.E.sundir)
        # sol mas alto para el relieve de fachadas
    def chart(s,g):
        n=len(s.hs)
        for k,b in enumerate(s.bars): x=cl(g*(n+1.5)-k); x=1-(1-x)**3; b.scale=(1,1,max(.01,s.hs[k]*x)); b.hide_render=x<=.01
        pts=[Vector((27+k*5.6,-33-k*1.2,s.hs[k]+7)) for k in range(n)]; u=cl(g*1.06)*(n-1); i=min(n-2,int(u)); P=pts[:i+1]+[pts[i].lerp(pts[i+1],u-i)]
        s.cv.splines.clear(); sp=s.cv.splines.new('POLY'); sp.points.add(len(P)-1)
        for a,q in zip(sp.points,P): a.co=(*q,1)
        d=(P[-1]-P[-2]) if len(P)>1 and (P[-1]-P[-2]).length>1e-4 else Vector((1,0,1)); s.arrow.location=P[-1]; s.arrow.rotation_euler=d.to_track_quat('Z','Y').to_euler(); s.lo.hide_render=s.arrow.hide_render=g<=.02; return P[-1]
    def at(s,sh,t):
        a=dict(env=s.E,sun=s.sun,sunc=(5.6,5.0,4.2),amb=1.05,fog=(.0010,.004,.22),fogc=(.62,.74,.90),haze=.75,sc=(0,0,60),srad=190,sbias=.4,exp=1.12)
        for o in s.arb: o.hide_render=sh in('C1','C2')
        ch=sh in('C1','C2'); tr=sh in('B2','B3'); mil=sh=='A3'
        for o in s.chunks: o.hide_render=not mil
        for o in s.ledge: o.hide_render=not tr
        if not ch:
            for o in s.bars+[s.lo,s.arrow]: o.hide_render=True
        for o in [s.pig]+list(s.pig.children): o.hide_render=sh not in('A1','A2','A3')
        for k,o in enumerate(s.tro):
            x=bounce(s.TT[k],s.TT[k]+.45,t) if tr else 0
            for q in [o]+list(o.children): q.hide_render=x<=.02
            o.scale=(max(.02,x),)*3; o.location.z=1.15+.35*(1-min(1,x)); o.rotation_euler=(0,0,(1-min(1,x))*3+.25*math.sin(t*1.1+k))
        if sh=='A1':
            u=lin(0,1.62,t); k=ei(.9,1.62,t,3)
            s.cam(mix(mix((.44,-42.72,.075),(.31,-42.50,.11),eo(0,1.5,t,2)),(.5,-42.6,.55),k),mix(mix((.0,-41.6,.50),(-.05,-41.3,.62),u),(.0,-39,3.2),k),18)
            a.update(sc=(0,-42,0),srad=5,sbias=.012,focus=.60,ap=.16,aor=.08,dust=260,dustr=(1.6,1.6,1.1),bloom=.12)
        elif sh=='A2':
            u=lin(1.62,3.45,t); k=u*u*(3-2*u); z=1.2+k*186
            gl=0.
            for c,w in((2.25,.05),(2.42,.09),(2.62,.05),(2.86,.16),(3.12,.07)): 
                if abs(t-c)<w: gl=.92
            s.cam((2+3*math.sin(u*2),-31-5*u,z),(0.,-16,z+13-17*k),20,.10*math.sin(u*3.1)); a.update(win=[0,999,3.8,1.9,gl,t,1.5,1.],mb=.8,fog=(.0006,.004,.2))
        elif sh=='A3':
            u=lin(3.45,6.25,t); k=ss(3.45,6.25,t); n=len(s.chunks); g=(t-5.12)/.62*n
            for i,o in enumerate(s.chunks): o.hide_render=i<g
            s.cam(mix((1.0,-43.9,.42),(-1.0,-46.0,2.5),k),mix((.2,-40,.02),(0,-38.5,-.1),k),24)
            a.update(sc=(0,-36,0),srad=16,sbias=.03,focus=2.2+4*k,ap=.5,aor=.10,dust=200,dustr=(3,4,2),sdyn=t>5.05)
        elif sh=='B1':
            u=.19+.81*lin(6.25,8.15,t); an=-2.35+.62*u; r=165-22*u
            s.cam((r*math.cos(an),r*math.sin(an),84+46*u),(0,0,112+6*u),24,.05-.06*u); a.update(bloom=.16)
        elif tr:
            if sh=='B2': 
                u=ss(8.1,10.4,t); s.cam(mix((-2.35,-48.15,1.40),(-.75,-48.9,1.52),u),mix((-1.0,-47,1.55),(.1,-46.8,1.66),u),28); f=1.95+.5*u
            else:
                u=ss(10.2,12.2,t); s.cam(mix((1.5,-49.5,1.36),(.25,-50.9,1.34),u),mix((.1,-47,1.62),(0,-47,2.05),u),22); f=2.7+.6*u
            a.update(sc=(0,-47,1),srad=5,sbias=.012,focus=f,ap=.9,aor=.10,dust=160,dustr=(2,2,1.4),bloom=.16,ssr=.8)
        else:
            g=ss(12.15,13.55,t); tip=s.chart(g)
            if sh=='C1': u=ss(12.1,13.35,t); s.cam(mix((20,-105,5),(66,-125,46),u),mix((22,-20,44),(44,-24,80),u),20)
            else: u=eo(13.3,14.35,t,2); s.cam(mix((96,-140,118),(76,-150,128),u),(58,-28,108),21)
            a.update(ssr=0,sbias=.4)
        return Look(**a)
class SD(Scene):  # sala de juntas
    shots=[('D1',14.35,16.95),('D2',16.95,18.35),('D3',18.35,20.35)]
    def __init__(s):
        reset(); city(seed=9,r0=60,r1=520)
        for o in list(bpy.context.scene.collection.objects):
            if o.type=='MESH': o.location=(0,300,-118)
        W_,L_,H_=6.4,13.,3.1
        plane('piso',W_,L_+2,M('carpet'),1.2,loc=(0,-.5,0)); s.ce=plane('techo',W_,L_+2,M('ceil'),1.,loc=(0,-.5,H_))
        wp=mat('panel',tex='Wood026',tint=(.66,.61,.58,.35),gloss=.5)
        for x in(-1,1):
            boxes('muro',[(x*(W_/2+.05),-.5,H_/2,.1,L_+2,H_)],wp,1.6); boxes('juntas',[(x*(W_/2-.004),y,H_/2,.012,.014,H_) for y in np.arange(-6.5,6.4,1.1)]+[(x*(W_/2-.015),-.5,.06,.03,L_+2,.12)],M('dark'),1.)
        boxes('fondo',[(0,-7.5,H_/2,W_,.1,H_)],M('wall'),2.)
        boxes('marco',[(x,6.5,H_/2,.07,.12,H_) for x in np.linspace(-W_/2,W_/2,6)]+[(0,6.5,.05,W_,.14,.1),(0,6.5,H_-.05,W_,.14,.1),(0,6.5,.95,W_,.08,.05)],M('leather'),1.)
        s.lam=boxes('luces',[(x,y,H_-.012,.28,1.5,.02) for x in(-1.4,1.4) for y in(-5,-2,1,4)],M('lamp'),1.)
        rbox('mesa',(1.75,8.4,.07),mat('mesaj',tex='Wood026',tint=(.85,.78,.72,.25),gloss=.92,f0=.06),.02,1.8,loc=(0,.4,.745)); boxes('patas',[(0,-2.4,.36,.7,.5,.7),(0,2.9,.36,.7,.5,.7)],M('leather'),1.)
        s.P=[]
        ys=[-2.7,-1.35,0,1.35,2.7]; k=0
        for x in(-1,1):
            for y in ys:
                r=math.pi/2*x; chair((x*1.32,y+.4,.47),r); c,hr,sk,fm=STY[k%6]; me=person_mesh(f'sen{k%6}','sit',0,c,hr,sk,fm); o=link(bpy.data.objects.new('per',me)); o.location=(x*1.30,y+.4,-.0); o.rotation_euler=(0,0,r); s.P.append(o); k+=1
        for x,y,q in[(sg*.62,y+.4,i) for sg in(-1,1) for i,y in enumerate(ys)]:
            for j in range(2): p=sheet('w',q+j,curl=.002); p.location=(x+j*.02,y+j*.03,.784+j*.002); p.rotation_euler=(0,0,math.pi/2+.2*j+q)
            lathe('vaso',[(.028,0),(.032,.11),(.030,.11),(.027,.006),(.0001,.006)],M('white'),24,1.,loc=(x*1.05,y+.75,.782))
        # quien pregunta: cabecera cercana, de espaldas
        q=chair((0,-4.60,.47),0); q.scale=(1,1,.72); c,hr,sk,fm=STY[0]; s.rm=[person_mesh(f'ask{i}','raise',i/8,c,hr,sk,fm,.0095) for i in range(9)]; s.ask=link(bpy.data.objects.new('ask',s.rm[0])); s.ask.location=(0,-4.42,.06); k_=set(s.P)|{s.ask,s.ce}; join([o for o in bpy.data.objects if o not in k_])
        s.sun=(.24,.93,.27); s.E=Env('DaySkyHDRI063B-4K',s.sun,1.75,ground=(.32,.35,.38))
    def at(s,sh,t):
        s.ask.data=s.rm[int(round(8*ss(14.95,15.55,t)))]
        for i,o in enumerate(s.P): o.rotation_euler.z=(math.pi/2 if i>=5 else -math.pi/2)+((-1 if i>=5 else 1)*-.28+.03*math.sin(t+i))*ss(15.4+.05*i,16.3+.05*i,t)*1.
        dim=1-.62*ss(18.5,19.9,t)
        L=[(x,y,2.95,1.05*dim,.95*dim,.80*dim,.5) for x in(-1.4,1.4) for y in(-5,-2,1,4)]
        a=dict(env=s.E,sun=s.sun,sunc=(7*dim,6.0*dim,4.6*dim),amb=.20*dim+.03,lights=L,fog=(.0005,0,.1),fogc=(.62,.72,.86),haze=.6,bgk=.95*dim+.1,sc=(0,0,1.5),srad=8.5,sbias=.03,nosh=[],aor=.35,shaft=.020,shmax=14,dust=260,dustr=(2.4,3,1.5),ssr=1.6,bloom=.16,exp=1.15,sres=2048)
        if sh=='D1': u=ss(14.2,17.1,t); s.cam(mix((1.30,-6.7,1.95),(-.55,-6.15,1.66),u),mix((.1,-1.6,1.0),(.10,-3.0,1.36),u),29); a.update(focus=2.3,ap=.35)
        elif sh=='D2': u=lin(16.95,18.35,t); s.cam(mix((-.75,-5.75,1.50),(-.35,-5.60,1.62),u),mix((.16,-3.6,1.48),(.14,-3.6,1.56),u),30); a.update(focus=1.3+1.8*ss(17.3,18.1,t),ap=.55)
        else: u=ss(18.2,20.6,t); s.cam(mix((-2.7,-5.2,2.35),(-1.5,-5.9,2.62),u),mix((.2,-1.7,.75),(.1,-1.2,.80),u),26); a.update(focus=4.6,ap=.45)
        return Look(**a)
class SE(Scene):  # libro y sello
    shots=[('E1',20.35,22.2),('E2',22.2,25.45)]
    def __init__(s):
        reset(); s.pages()
        rbox('mesa',(2.9,2.7,.06),M('woodT'),.012,.75,loc=(0,.58,-.03)); plane('piso',14,14,M('carpet'),1.2,loc=(0,0,-.78))
        boxes('pared',[(0,2.6,1.2,9,.1,4)],mat('panel',tex='Wood026',tint=(.66,.61,.58,.35),gloss=.4),1.6); boxes('jun',[(x,2.545,1.2,.014,.012,4) for x in np.arange(-4,4.1,.8)],M('dark'),1.)
        # estante de libros al fondo
        r=np.random.default_rng(3); B=[];mi=[]
        for z in(.25,.70,1.15,1.6):
            x=-2.2
            while x<2.2: w=r.uniform(.03,.07);h=r.uniform(.24,.34); B.append((x+w/2,2.36,z+h/2,w*.94,.22,h)); mi.append(int(r.integers(5))); x+=w
        boxes('libros',B,[M('navy'),M('wine'),M('beige'),M('char'),mat('verdeos',rgb=(.10,.20,.14),gloss=.3)],1.,mi=mi); boxes('rep',[(0,2.36,z-.015,4.6,.28,.03) for z in(.25,.70,1.15,1.6,2.05)],M('woodD'),1.2)
        # libro abierto
        n=24
        for sd in(-1,1):
            v=[];f=[]
            for j in range(2):
                for i in range(n+1): u=i/n; v.append((sd*u*.235,(j-.5)*.34,.012+.030*math.sin(min(1,u*2.2)*math.pi/2)*(1-u*.55)))
            for i in range(n): k=(i,i+1,i+n+2,i+n+1); f.append(k if sd>0 else k[::-1])
            o=mesh('pag',v,f,mat('pag%d'%sd,tex=ROOT+'work/pag%d.png'%sd,gloss=.08),0,True); uv=o.data.uv_layers.new(name='uv')
            for l,q in zip(o.data.loops,uv.data): c=v[l.vertex_index]; q.uv=(abs(c[0])/.235 if sd>0 else 1-abs(c[0])/.235,c[1]/.34+.5)
            b=[(sd*.117,0,.010,.236,.342,.018)]; boxes('bloque',b,M('paper'),.3)
        boxes('tapa',[(0,0,.003,.50,.365,.006)],M('wine'),1.)
        s.book=[o for o in bpy.context.scene.collection.objects if o.name.split('.')[0] in('pag','bloque','tapa')]
        # pluma
        s.pen=[lathe('pluma',[(.0001,0),(.0012,.012),(.0045,.03),(.0055,.06),(.0055,.13),(.004,.14),(.0001,.141)],M('leather'),24,1.),lathe('aro',[(.0058,.060),(.0060,.064),(.0058,.068)],M('gold'),24,1.)]
        for o in s.pen: o.location=(.05,-.14,.047); o.rotation_euler=(0,1.45,.7)
        # lampara de escritorio
        lathe('lamp',[(.0001,0),(.085,0),(.085,.012),(.012,.022),(.009,.36)],M('gold'),40,1.,loc=(-.62,.40,0)); lathe('pant',[(.055,.52),(.145,.36),(.142,.36),(.052,.52)],mat('pant',rgb=(.90,.80,.62),gloss=.1,emis=.55),48,1.,loc=(-.62,.40,0))
        # caja
        s.box=empty((.0,-.02,0)); b=cbox('caja',(.40,.32,.28),True,s.box,flap=2.35,front=False)
        s.ink=plane('tinta',.31,.085,mat('tinta',tex=ROOT+'work/tinta.png',gloss=.05),1.,parent=s.box,fit=True); s.ink.rotation_euler=(math.pi/2,-.06,0); s.ink.location=(0,-.1645,.145)
        # sello
        s.st=empty(); lathe('mango',[(.0001,.0),(.030,.0),(.030,.02),(.016,.035),(.013,.06),(.022,.085),(.027,.105),(.022,.128),(.0001,.136)],M('stampw'),48,.2,parent=s.st,loc=(0,0,.045)); rbox('cuerpo',(.33,.10,.030),M('stampw'),.006,.25,loc=(0,0,.030),parent=s.st); boxes('goma',[(0,0,.0075,.32,.092,.015)],mat('goma',rgb=(.05,.27,.12),gloss=.3),1.,parent=s.st)
        s.st.rotation_euler=(math.pi/2,0,0)
        s.sun=(-.55,-.25,.80); s.E=Env('IndoorEnvironmentHDRI013',None,1.2)
    def pages(s):
        from PIL import Image,ImageDraw,ImageFont
        r=np.random.default_rng(7); f=ImageFont.truetype(ROOT+'fonts/Mono.ttf',26); h=ImageFont.truetype(ROOT+'fonts/Poppins700.ttf',40)
        for sd,tt in((-1,'INGRESOS'),(1,'DEUDAS')):
            im=Image.new('RGB',(1100,1590),(243,238,222)); d=ImageDraw.Draw(im); d.text((90,70),tt,font=h,fill=(35,40,60)); d.line((80,140,1020,140),fill=(150,60,55),width=4)
            con=['Ventas','Contrato A','Contrato B','Energía','Gas','Servicios','Proyecto 1','Proyecto 2','Acuerdo','Tuberías','Equipos','Internet'] if sd<0 else ['Banco','Préstamo','Intereses','Pagos','Compañía 1','Compañía 2','Compañía 3','Alquiler','Nómina','Varios','Bonos','Otros']
            for i in range(27):
                y=165+i*50; d.line((80,y+42,1020,y+42),fill=(150,175,200),width=2)
                blank= sd>0 and i%3==1
                if not blank: d.text((95,y+4),con[i%12],font=f,fill=(45,50,75)); q=f'{r.integers(10,999)}.{r.integers(100,999)}'; d.text((880-len(q)*15.6,y+4),q,font=f,fill=(45,50,75))
                else: d.text((95,y+4),con[i%12],font=f,fill=(45,50,75)); d.text((770,y+4),'- - -',font=f,fill=(165,50,45))
            for x in(620,900): d.line((x,150,x,1510),fill=(190,120,115),width=2)
            im.save(ROOT+'work/pag%d.png'%sd)
        c=cv2.imread(glob_card()); c=cv2.resize(c,(1024,1024))[300:300+281,0:1024].astype(F); gg=c.mean(2,keepdims=True); c=(c*(1-CT[3])+gg*CT[3])*np.array(CT[2::-1],F)
        im=Image.new('L',(1024,281),0); d=ImageDraw.Draw(im); g=ImageFont.truetype(ROOT+'fonts/Poppins900.ttf',150); d.text((512,140),'GANANCIA',font=g,fill=255,anchor='mm'); d.rounded_rectangle((14,14,1009,266),24,outline=255,width=13)
        m=np.array(im).astype(F)/255; q=cv2.GaussianBlur(np.random.default_rng(1).random((281,1024)).astype(F),(0,0),3); q=(q-q.min())/(q.max()-q.min()); m=m*np.clip(.72+q*.9-.15,0,1); m=m[...,None]
        cv2.imwrite(ROOT+'work/tinta.png',np.clip(c*(1-m)+np.array([50,120,18],F)*m,0,255).astype(np.uint8))
    def at(s,sh,t):
        e1=sh=='E1'
        def vis(o,v):
            o.hide_render=not v
            for c in o.children: vis(c,v)
        for o in s.book+s.pen: o.hide_render=not e1
        vis(s.box,not e1); hit=22.98
        s.ink.hide_render=e1 or t<hit
        k=ei(22.55,hit,t,3) if t<hit else 1-eo(hit+.12,hit+.62,t,2)
        vis(s.st,not e1 and t<hit+.65); s.st.location=(.0+.34*(1-k),-.182-.42*(1-k),.145+.10*(1-k)); s.st.rotation_euler=(math.pi/2,-.06+.5*(1-k),.35*(1-k))
        shk=math.exp(-(t-hit)*9)*math.sin((t-hit)*70)*.004 if t>hit else 0; s.box.location=(0,-.02+(.012*math.exp(-(t-hit)*6) if t>hit else 0),abs(shk))
        a=dict(env=s.E,sun=s.sun,sunc=(1.75,1.55,1.25) if e1 else (2.3,2.05,1.7),amb=.34,lights=[(-.62,.40,.42,.16,.12,.075,.14),(.9,-.9,1.1,.30,.36,.45,.4),(0,1.9,1.9,.8,.60,.42,.5)],fog=(0,0,0),sc=(0,0,.1),srad=1.6,sbias=.006,aor=.05,sdyn=not e1,sres=1536,dust=240,dustr=(.8,.8,.5),dustc=(1,.86,.62),bloom=.14,exp=1.12,ssr=.35,shaft=.05,shmax=3)
        if e1: u=ss(20.2,22.4,t); s.cam(mix((-.26,-.40,.34),(.22,-.34,.22),u),mix((-.10,.0,.0),(.13,-.01,.01),u),32,.08-.12*u); a.update(focus=.50-.06*u,ap=.05)
        else:
            u=ss(23.15,25.2,t); v=lin(22.2,25.45,t); s.cam(mix(mix((.34,-1.10,.30),(.22,-.98,.30),lin(22.2,23.1,t)),(-.22,-.62,.93),u) if True else 0,mix((0,0,.21),(0,.02,.10),u),29); d=1.0; a.update(focus=.95,ap=.10,aor=.09)
        return Look(**a)
CT=(.80,.74,.70,.45)
def glob_card(): return teximg('Cardboard002').filepath
class SF(Scene): # cuarto escondido y puertas
    shots=[('F1',25.45,26.95),('F2',26.95,28.2),('G1',28.2,30.1)]
    def __init__(s):
        reset(); wp=mat('panel',tex='Wood026',tint=(.74,.68,.64,.35),gloss=.5)
        plane('piso',12,5,M('carpet'),1.2,loc=(0,-2.4,0)); boxes('muroO',[(-3.6,0,1.5,6.0,.16,3),(3.6,0,1.5,6.0,.16,3),(0,0,2.75,1.2,.16,.5)],wp,1.6)
        boxes('jO',[(x,-.085,1.5,.014,.01,3) for x in np.arange(-5.4,5.5,1.2) if abs(x)>.7]+[(0,-.09,.05,12,.02,.10)][:0]+[(-3.6,-.09,.05,6,.02,.10),(3.6,-.09,.05,6,.02,.10)],M('dark'),1.)
        s.ceO=plane('ceO',12,5,M('ceil'),1.,loc=(0,-2.4,3)); s.lam=boxes('luces',[(x,-1.6,2.985,1.3,.28,.02) for x in(-2.4,0,2.4)],M('lamp'),1.)
        s.pan=empty((-.6,0,0)); boxes('panel',[(.6,0,1.25,1.195,.10,2.495)],wp,1.6,parent=s.pan); boxes('cuadro',[(.6,-.07,1.6,.62,.03,.46)],M('leather'),1.,parent=s.pan); q=plane('foto',.54,.38,mat('cu',tex=ROOT+'work/cuadro.png',gloss=.3),1.,parent=s.pan,fit=True); q.rotation_euler=(math.pi/2,0,0); q.location=(.6,-.087,1.6)
        e,_=pot((1.35,-.45,0),2.4,3,11,.34); 
        # cuarto
        plane('pisoC',6.4,9.4,M('concD'),2.,loc=(0,4.7,0)); boxes('muroC',[(-3.2,4.7,1.6,.1,9.4,3.2),(3.2,4.7,1.6,.1,9.4,3.2)],M('concD'),2.2); s.ceC=plane('ceC',6.4,9.4,M('concD'),2.,loc=(0,4.7,3.2))
        r=np.random.default_rng(6); S=[];sh=[]
        for x in(-1,1):
            for y0 in(1.2,3.2,5.2):
                for z in(.12,.92,1.72,2.5): S.append((x*2.72,y0+.9,z,.8,1.9,.04))
                for yy_ in(y0,y0+1.8):
                    for xx_ in(2.36,3.08): S.append((x*xx_,yy_,1.4,.05,.05,2.8))
                for z in(.14,.94,1.74):
                    for j in range(4):
                        if r.random()<.10: continue
                        b=cbox('cj',(.40,.52,.36) if 0 else (.52,.40,.36),r.random()<.72,flap=2.5); b.location=(x*2.70+r.normal(0,.02),y0+.13+j*.47+.06,z); b.rotation_euler=(0,0,r.normal(0,.05)+(0 if x>0 else math.pi))
                        if 'O' or 1:
                            for q_ in range(4): p=sheet('r' if r.random()<.8 else 'w',int(r.integers(3)),curl=.03); p.parent=b; p.location=(r.uniform(-.14,.14),r.uniform(-.1,.1),.33+r.uniform(0,.06)); p.rotation_euler=(1.2+r.normal(0,.25),r.normal(0,.3),r.uniform(0,3))
        boxes('estante',S,M('steel'),1.5)
        for k in range(46): p=sheet('r' if k%4 else 'w',k%3,curl=.02); p.location=(r.uniform(-1.9,1.9),r.uniform(.8,8.4),.012+k*.0004); p.rotation_euler=(0,0,r.uniform(0,6))
        for k,(x,y,z) in enumerate([(1.75,7.6,0),(1.8,7.55,.38),(1.72,7.0,0),(-1.8,7.5,0),(-1.75,7.45,.38),(-1.85,6.9,0),(1.78,6.4,0),(-1.7,7.5,.76)]):
            b=cbox('pila',(.52,.42,.36),z>.3 or k in(2,5,6),flap=2.5); b.location=(x,y,z); b.rotation_euler=(0,0,.12*math.sin(k*4))
            if z>.3 or k in(2,5,6):
                for q_ in range(6): p=sheet('r',q_%3); p.parent=b; p.location=(r.uniform(-.16,.16),r.uniform(-.12,.12),.34+r.uniform(0,.08)); p.rotation_euler=(1.2+r.normal(0,.3),r.normal(0,.3),r.uniform(0,3))
        # puertas pequenas al fondo
        s.doors=[]; FR=[]; nx,nz,sz=5,3,.92; s.dc=[]
        for i in range(nx+1): FR.append(((i-nx/2)*sz,9.0,1.5,.10,.34,3.2))
        for j in range(nz+1): FR.append((0,9.0,.10+j*sz,6.4,.34,.10))
        FR+=[(-2.8,9.0,1.6,.95,.34,3.2),(2.8,9.0,1.6,.95,.34,3.2),(0,9.0,3.05,6.4,.34,.3),(0,9.9,1.6,6.4,.06,3.2)]; boxes('marcoP',FR,M('concD'),2.)
        for i in range(nx):
            for j in range(nz):
                x=(i-nx/2)*sz+.05; e=empty((x,8.82,.10+j*sz+.05)); w=sz-.10; boxes('puerta',[(w/2,0,w/2,w-.01,.04,w-.01)],M('door'),1.,parent=e); boxes('bis',[(w/2,-.025,w/2,w*.78,.012,w*.78)],M('steel'),1.2,parent=e); q=lathe('perilla',[(.0001,.05),(.022,.045),(.026,.03),(.012,.015),(.012,0)],M('gold'),24,1.,parent=e,loc=(w-.10,-.02,w/2)); q.rotation_euler=(math.pi/2,0,0)
                s.doors.append(e); s.dc.append((x+w/2,9.3,.10+j*sz+sz/2)); b=cbox('cp',(.5,.4,.34),True,flap=2.5); b.location=(x+w/2,9.42,.16+j*sz)
                for q_ in range(5): p=sheet('r',q_%3); p.parent=b; p.location=(r.uniform(-.14,.14),r.uniform(-.1,.1),.33+r.uniform(0,.08)); p.rotation_euler=(1.2+r.normal(0,.3),r.normal(0,.3),r.uniform(0,3))
        s.fly=[]; 
        for k in range(210):
            p=sheet('r' if r.random()<.68 else 'w',k%6,curl=.06); c=s.dc[k%len(s.dc)]; s.fly.append((p,np.array(c),np.array((r.normal(0,1.5)+c[0]*.3,-r.uniform(3.2,9.5),r.uniform(-.3,3.0))),r.uniform(0,.45),r.uniform(-7,7,3),r.uniform(0,6,3)))
        s.tx=text3d('2001',1.05,mat('hueso',rgb=(.93,.915,.87),gloss=.5,emis=.55),.12,bev=.012,spacing=1.02); s.tx.rotation_euler=(math.pi/2,0,0)
        k_=set(p[0] for p in s.fly)|{s.tx,s.ceO,s.ceC,s.lam}|set(tree_of(s.pan)); [k_.update(tree_of(d)) for d in s.doors]; join([o for o in bpy.data.objects if o not in k_])
        s.sun=(-.35,-.55,.76); s.E=Env('IndoorEnvironmentHDRI013',None,1.)
    def at(s,sh,t):
        op=ss(25.7,26.35,t); s.pan.rotation_euler=(0,0,1.75*op); g=t-28.24
        for i,e in enumerate(s.doors):
            d=.02*((i*7)%5); x=bounce(0+d,.45+d,g); e.rotation_euler=(0,0,-2.0*x-(.0 if t<28.2 else 0)-(.22+.10*math.sin(i*2.1))*(1 if i%3==0 else 0)*(1-min(1,x)))
        for p,c,v,d,w,a0 in s.fly:
            q=g-d; p.hide_render=q<0
            if q<0: continue
            f=(1-math.exp(-1.15*q))/1.15; p.location=(c[0]+v[0]*f,c[1]-.5+v[1]*f,max(.02,c[2]+v[2]*f-.55*q*q)); y_=p.location; pu=ss(5.2,3.9,y_.y) if 0 else cl((5.4-y_.y)/1.2); zz_=y_.z-1.66; ww=.62*pu*cl((2.3-abs(y_.x))/.5); y_.z=max(.02,1.66+(1 if zz_>=0 else -1)*max(abs(zz_),ww+abs(zz_)*.5)); p.rotation_euler=tuple(a0+w*f)
        s.tx.hide_render=t<28.24; z=eo(28.24,28.62,t,3); s.tx.location=(0,5.6-1.7*z-.35*(t-28.24),1.66); s.tx.scale=(.55+.45*z,)*3
        fl=1+1.6*math.exp(-max(0,g)*5) if g>0 else 1
        red=[(0,8.3,1.6,3.0*fl,.42*fl,.28*fl,.9),(0,6.0,2.9,1.3,.85,.58,.6),(0,2.6,2.9,1.2,.84,.62,.6)]
        off=[(x,-1.7,2.8,1.8,1.62,1.35,.5) for x in(-2.4,0,2.4)]
        a=dict(env=s.E,sun=s.sun,sunc=(.95,.62,.48) if t>26.2 else (.7,.62,.5),amb=.10,lights=red+off,sc=(0,4.4,1.2),srad=7.5,sbias=.03,nosh=[s.ceO,s.ceC,s.lam],aor=.22,sdyn=True,sres=1536,dust=300,dustr=(1.8,2.4,1.3),bloom=.15,exp=1.2,fog=(.012,0,0),fogc=(.16,.085,.07))
        if sh=='F1': u=ei(25.45,26.95,t,2); s.cam(mix((.75,-3.3,1.50),(.05,.75,1.45),u),mix((0,.0,1.45),(0,6,1.40),ss(25.6,26.7,t)),21); a.update(focus=2.+3*u,ap=.35)
        elif sh=='F2': u=ss(26.8,28.3,t); s.cam(mix((-1.3,1.7,1.30),(-1.0,3.9,1.40),u),mix((2.5,4.4,1.10),(1.5,8.6,1.20),u),24); a.update(focus=3.2+2*u,ap=.5)
        else: u=lin(28.2,30.1,t); k=math.exp(-max(0,g)*7)*.05; s.cam((.5*math.sin(u*2.2)-.2+k*math.sin(t*90),1.0-.50*eo(28.2,30.1,t,2),1.40+.12*u+k*math.cos(t*77)),(0,6,1.62),25,.05*math.sin(u*3)); a.update(focus=4.6,ap=.45,mb=.7)
        return Look(**a)
class SG(Scene): # caida al anochecer
    shots=[('G2',30.1,31.95),('G3',31.95,33.2)]
    def __init__(s):
        reset(); s.HT=tower(); city(clear=lambda x,y:-150<y<-70 and -90<x<150); plaza()
        n=12; s.pts=[]; hs=[118,122,112,116,98,101,80,62,66,38,18,3]; s.bars=[]
        for k,h in enumerate(hs): b=boxes('barra',[(0,0,.5,4.2,4.2,1)],mat('redB',rgb=(.80,.20,.15),gloss=.6,emis=.40),1.); b.location=(27+k*5.6,-30-k*1.2,0); s.bars.append((b,h)); s.pts.append(Vector((27+k*5.6,-33-k*1.2,h+7)))
        s.cv=bpy.data.curves.new('lin','CURVE'); s.cv.dimensions='3D'; s.cv.bevel_depth=.8; s.cv.bevel_resolution=4; s.cv.materials.append(M('redE')); s.lo=link(bpy.data.objects.new('lin',s.cv)); s.arrow=lathe('punta',[(.0001,5.5),(2.7,0),(.0001,0)],M('redE'),32,1.)
        s.sun=(-.75,.45,.1); s.E=Env('EveningSkyHDRI049B-4K',s.sun,1.15,ground=(.07,.075,.09)); s.sun=tuple(np.array([*s.E.sundir[:2],max(.10,s.E.sundir[2])]))
    def at(s,sh,t):
        g=ss(30.2,32.0,t); u=g*(len(s.pts)-1); i=min(len(s.pts)-2,int(u)); P=s.pts[:i+1]+[s.pts[i].lerp(s.pts[i+1],u-i)]
        s.cv.splines.clear(); sp=s.cv.splines.new('POLY'); sp.points.add(len(P)-1)
        for a_,q in zip(sp.points,P): a_.co=(*q,1)
        d=(P[-1]-P[-2]) if (P[-1]-P[-2]).length>1e-3 else Vector((1,0,-.5)); s.arrow.location=P[-1]; s.arrow.rotation_euler=d.to_track_quat('Z','Y').to_euler()
        for k,(b,h) in enumerate(s.bars): x=eo(0,1,cl(u-k+1.4)); b.scale=(1,1,max(.02,h*x)); b.hide_render=x<.01
        cut=52-52*lin(31.9,33.0,t) if sh=='G3' else 60
        a=dict(env=s.E,sun=s.sun,sunc=(1.5,.75,.40),amb=.62,fog=(.0013,.004,.5),fogc=(.30,.24,.27),haze=.45,sc=(0,0,60),srad=190,sbias=.45,win=[.50,cut,3.8,1.9,0,t,.62,.62],bloom=.20,exp=1.15,bgk=.72)
        if sh=='G2': u=ss(30.1,31.95,t); s.cam(mix((30,-146,118),(74,-122,40),u),mix((42,-22,122),(56,-28,68),u),20,.04*math.sin(u*3)); 
        else: u=lin(31.95,33.2,t); s.cam(mix((-62,-104,34),(-46,-92,22),u),mix((0,0,104),(0,0,96),u),21,-.03+.05*u); a.update(exp=1.15-.35*u)
        if sh=='G3': s.lo.hide_render=s.arrow.hide_render=True; [setattr(b,'hide_render',True) for b,_ in s.bars]
        else: s.lo.hide_render=s.arrow.hide_render=False
        return Look(**a)
class SH_(Scene): # empleados
    shots=[('H1',33.2,35.4),('H2',35.4,37.35),('H3',37.35,39.75)]
    def __init__(s):
        reset(); s.HT=tower(); city(clear=lambda x,y:y<-60 and abs(x)<70); plaza()
        for k in range(12): tree((-52 if k%2 else 52,-58+k*9,0),1.15,k)
        for k in range(5): tree((-26+k*13,-74,0),1.0,k+7)
        s.sun=(-.18,-.97,.12); s.E=Env('EveningSkyHDRI049B-4K',s.sun,1.45,ground=(.16,.14,.13)); s.sun=tuple(np.array([*s.E.sundir[:2],max(.13,s.E.sundir[2])]))
        boxes('escal',[(0,-19-.35*k,.42-.14*k,26,.72,.14) for k in range(3)],M('concW'),2.)
        s.W=[]
        for k,(x,y) in enumerate([(0,-30),(-1.5,-27.5),(1.6,-26.6),(-3.1,-31.5),(3.2,-32.5),(.5,-23.8),(-2.3,-23.2),(2.7,-22.4),(4.6,-27.4),(-4.7,-26.5)]): s.W.append(Walker(k,(x,y,0),math.pi+.05*math.sin(k*3),k!=8,1.05+.08*math.sin(k*5),k*.31))
        s.pb=piggy((1.1,-44.2,0),rot=-1.9,broken=True); s.pb.rotation_euler=(-.98,.05,.45); s.pb.location=(1.1,-44.2,.036); s.sd=shards((1.1,-44.2,0),n=11)
        for k in range(5): p=sheet('w',k,curl=.03); p.location=(1.1+[-.6,.7,-.9,.45,1.3][k],-44.2+[.5,.45,-.1,.95,-.1][k],.03); p.rotation_euler=(0,0,k*1.3)
    def at(s,sh,t):
        tt=t-33.2 if sh!='H3' else t-37.35
        for k,w in enumerate(s.W):
            if sh=='H3': w.loc=np.array([(.1,-46.3),(1.9,-47.6),(-1.0,-48.2),(3.0,-46.4),(-2.2,-46.6),(.9,-50.5),(-.3,-52),(2.6,-52.5),(4.2,-50),(-3.2,-51)][k]+(0,),F)
            elif sh=='H1': w.loc=np.array([(0,-30),(-1.5,-27.5),(1.6,-26.6),(-3.1,-31.5),(3.2,-32.5),(.5,-23.8),(-2.3,-23.2),(2.7,-22.4),(4.6,-27.4),(-4.7,-26.5)][k]+(0,),F)
            else: w.loc=np.array([(0,-30),(-1.5,-27.5),(1.6,-26.6),(-3.1,-31.5),(3.2,-32.5),(.5,-23.8),(-2.3,-23.2),(2.7,-22.4),(4.6,-27.4),(-4.7,-26.5)][k]+(0,),F)
            w.at(tt+1)
        a=dict(env=s.E,sun=s.sun,sunc=(6.8,3.9,2.2),amb=.66,fog=(.0035,.02,.45),fogc=(.62,.42,.32),haze=.5,sc=(0,-33,2),srad=22,sbias=.03,sdyn=True,sres=2048,aor=.25,bloom=.20,exp=1.05,shaft=.0026,shmax=45,dust=220,dustr=(3,3,1.8),dustc=(1,.7,.42),win=[.12,99,3.8,1.9,0,0,.7,1.],bgk=.62)
        if sh=='H1': u=lin(33.2,35.4,t); s.cam(mix((2.6,-20.8,2.7),(1.2,-24.2,1.95),u),mix((0,-38,1.5),(-.6,-42,2.0),u),25); a.update(focus=7.5,ap=.35)
        elif sh=='H2': u=lin(35.4,37.35,t); s.cam(mix((-.75,-24.6,1.0),(-.35,-26.9,1.15),u),mix((.55,-32,1.05),(.35,-34,1.18),u),30); a.update(focus=2.9,ap=.45)
        else: u=ss(37.2,39.9,t); s.cam(mix((.62,-43.35,.47),(1.02,-43.22,.40),u),mix((1.08,-44.4,.16),(1.08,-44.8,.27),u),27); a.update(lights=[(1.0,-43.0,.9,.75,.70,.68,.35)],focus=.98,ap=.32,sc=(1.,-42,.5),srad=8,sbias=.012,aor=.06,dustr=(1.2,1.2,.8),shaft=.006)
        return Look(**a)
class SI(Scene): # macetas
    shots=[('I1',39.75,42.3),('I2',42.3,45.0),('I3',45.0,46.5),('I4',46.5,48.5)]
    def __init__(s):
        reset(); rbox('mesa',(4.4,2.6,.06),mat('mesac',tex='WoodFloor051',tint=(.74,.64,.55,.1),gloss=.6),.012,1.1,loc=(0,-.80,-.03))
        boxes('ventana',[(x,1.15,.9,.05,.07,2.6) for x in(-1.9,-.95,0,.95,1.9)]+[(0,1.15,z,3.9,.07,.05) for z in(-.35,.75,1.55,2.2)],M('white'),1.); boxes('alf',[(0,1.05,-.36,4.4,.35,.05)],M('white'),1.)
        boxes('muros',[(-3.0,1.2,.6,2.15,.16,4.),(3.0,1.2,.6,2.15,.16,4.),(0,1.2,2.7,8,.16,1.)],M('wall'),2.); plane('piso',9,6,M('woodL'),2.,loc=(0,0,-.8))
        s.x=[-.84,-.42,0,.42,.84]; s.P=[pot((x,0,0),1.,k,10,.27+.03*math.sin(k*2)) for k,x in enumerate(s.x)]
        R_=.030; s.C=[]; base=coin(M('coin'),R_,.0052,'mon'); base.hide_render=True; [setattr(c,'hide_render',True) for c in base.children]
        r=np.random.default_rng(4)
        for k in range(30):
            o=inst(base); o.hide_render=False
            for c in base.children: q=inst(c,c.location,c.rotation_euler,parent=o); q.hide_render=False
            tg=k%5; lay=k//5; s.C.append((o,np.array((r.normal(0,.075),-.05+r.normal(0,.05),.50+r.normal(0,.075))),tg,np.array((s.x[tg]+.055*math.cos(k*2.1),.055*math.sin(k*2.1),.185+.0052*(lay//2))),42.55+.075*k*.95,r.uniform(0,6,3)))
        s.sun=(.42,.62,.42); s.E=Env('DayEnvironmentHDRI043',None,1.25); s.E.rot=2.2; g=s.E.ir.mean(2,keepdims=True); s.E.ir=(g+(s.E.ir-g)*.25)*np.array([1.05,1.,.92],F)
    def at(s,sh,t):
        s.t=t; g=ss(44.4,48.6,t)
        fall=ei(46.75,47.12,t,2)
        for k,(e,pl) in enumerate(s.P):
            gr=.35+.12*ss(39.75,44,t)+1.0*g*(1 if k!=3 else .0)+.15*math.sin(k*1.7)*g; pl.scale=(gr,)*3; pl.rotation_euler=(.03*math.sin(t*1.3+k),.04*math.sin(t*1.1+k*2),.1*k)
            if k==3:
                a=1.52*fall-.07*math.exp(-max(0,t-47.12)*8)*math.sin(max(0,t-47.12)*28)
                # vuelca hacia la derecha-frente sobre el borde de la base
                pv=Vector((s.x[k],-.075,0)); m=Matrix.Translation(pv+Vector((0,-.02*fall,.0+.045*fall)))@Matrix.Rotation(a,4,'X')@Matrix.Translation(Vector((0,.075,0)))
                e.matrix_world=m; s.fm=m
        for k,(o,p0,tg,p1,t0,r0) in enumerate(s.C):
            f=ss(t0,t0+.55,t); w=p0+np.array((.03*math.sin(t*1.4+k),.03*math.cos(t*1.2+k),.02*math.sin(t*1.9+k*2))); p=w*(1-f)+p1*f; p[2]+=.16*math.sin(math.pi*f)
            ro=(r0+t*np.array((1.3,.9,1.1)))*(1-f); q=Vector(p)
            if tg==3 and t>46.75:
                l=Vector(p1-np.array((s.x[3],0,0))); q=s.fm@l; h=lin(46.95,47.35,t); 
                q=q+Vector((.10*math.sin(k)*h*1.6,-.10*h-(k%4)*.035*h,0)); q.z=max(.004,q.z*(1-h)+.004*h); ro=np.array((1.5*(1-h)*fall,0,k)); o.location=q; o.rotation_euler=tuple(ro); continue
            o.location=q; o.rotation_euler=tuple(ro)
        a=dict(env=s.E,sun=s.sun,sunc=(4.6,3.9,2.9),amb=.62,sc=(0,.1,.4),srad=2.6,sbias=.008,sdyn=True,sres=1536,aor=.07,dust=280,dustr=(1.1,1.1,.8),dustc=(1,.88,.6),bloom=.20,exp=1.08,shaft=.020,shmax=4,ssr=.4,tint=(1.04,1.,.94),bgk=.95)
        if sh=='I1': u=ss(39.6,42.5,t); s.cam(mix((-.80,-1.25,.34),(-.25,-1.40,.46),u),mix((-.05,0,.27),(0,0,.30),u),29); a.update(focus=1.5,ap=.45)
        elif sh=='I2': u=ss(42.2,45.1,t); s.cam(mix((.50,-1.75,.52),(-.22,-1.85,.60),u),mix((0,0,.27),(0,0,.28),u),25); a.update(focus=1.85,ap=.5)
        elif sh=='I3': u=lin(45,46.5,t); s.cam(mix((-1.2,-.72,.34),(-.55,-.86,.40),u),mix((-.35,.0,.24),(.10,0,.27),u),25); a.update(focus=.95,ap=.28)
        else: u=ss(46.4,48.6,t); s.cam(mix((.85,-1.15,.42),(.18,-1.85,.62),u),mix((.36,0,.14),(.0,0,.24),u),26); a.update(focus=1.35+.7*u,ap=.45)
        return Look(**a)
class SJ(Scene): # moneda
    coinscr=None
    END=54.25
    shots=[('J1',48.5,50.3),('J2',50.3,54.25)]
    def __init__(s):
        reset(); rbox('mesa',(2.4,1.3,.06),M('woodT'),.012,.62,loc=(0,0,-.03)); boxes('pared',[(0,2.4,1.2,9,.1,4)],mat('panel',tex='Wood026',tint=(.60,.55,.52,.35),gloss=.4),1.6); boxes('jun',[(x,2.345,1.2,.014,.012,4) for x in np.arange(-4,4.1,.8)],M('dark'),1.)
        s.pig=piggy((-.27,.17,0),rot=-.62); s.R=.062; s.th=.0105; s.c=coin(M('dmetal'),s.R,s.th,'mond',True,160); s.c.rotation_mode='XYZ'
        s.rim=lathe('aro',[(s.R*1.012,-.0012),(s.R*1.028,0),(s.R*1.012,.0012)],mat('aro',rgb=(.0138,.366,.105),cls=3,emis=3.2),160,1.)
        for k in range(3): p=sheet('w',k,curl=.003); p.location=(.36+.03*k,.24-.02*k,.003+.002*k); p.rotation_euler=(0,0,.3+.12*k)
        lathe('lamp',[(.0001,0),(.085,0),(.085,.012),(.012,.022),(.009,.36)],M('gold'),40,1.,loc=(.55,.62,0)); lathe('pant',[(.055,.52),(.145,.36),(.142,.36),(.052,.52)],mat('pant',rgb=(.90,.80,.62),gloss=.1,emis=.5),48,1.,loc=(.55,.62,0))
        s.sun=(-.5,-.15,.85); s.E=Env('IndoorEnvironmentHDRI013',None,1.25)
    T0=51.46;T1=52.28
    def at(s,sh,t):
        R=s.R; T0,T1=s.T0,s.T1; spin=t*9.5 if t<T0 else T0*9.5+6.5*(t-T0)
        # inclinacion del disco: 90° = de canto, 0 = plana (disco de Euler)
        x=lin(T0-.25,T1,t); th=math.pi/2*(1-x**2.2)+.03*math.sin(t*5)*(t<T0); th=max(0,min(math.pi/2,th))
        wob=(T0*9.5+ (t-T0)*9.5+ 26*max(0,t-T0)**2) if t>T0 else t*9.5
        if t>=T1: wob=T0*9.5+(T1-T0)*9.5+26*(T1-T0)**2
        # al caer el $ debe quedar derecho frente a la camara
        wT=T0*9.5+(T1-T0)*9.5+26*(T1-T0)**2
        M_=Matrix.Rotation(wob,4,'Z')@Matrix.Rotation(th,4,'X')@Matrix.Rotation((-wob+(wT-wob)*.0)*(x**2) - wT*0 ,4,'Z')
        z=R*math.sin(th)+s.th/2*math.cos(th); s.c.matrix_world=Matrix.Translation((.05,-.12,z))@M_
        s.rim.matrix_world=s.c.matrix_world; s.rim.hide_render=t<T1
        dk=1-.965*ss(T1+.12,T1+.72,t)
        MATS[s.rim_i()][3]=.4+3.4*ss(T1,T1+.6,t)
        gx=.35*math.cos(t*2.2); gy=.35*math.sin(t*2.2)
        a=dict(env=s.E,sun=s.sun,sunc=(3.0*dk,2.45*dk,1.75*dk),amb=.62*dk+.002,lights=[(.55,.62,.42,.40*dk,.28*dk,.15*dk,.14),(.05+gx*.55,-.12+gy*.55,.17,.003*dk,.050*dk,.020*dk,.05),(-.15,-.42,.13,.002*dk,.030*dk,.012*dk,.05),(0,1.8,1.9,.8*dk,.55*dk,.34*dk,.5)],sc=(0,0,.1),srad=1.5,sbias=.004,sdyn=True,sres=1536,aor=.035,dust=int(240),dustr=(.6,.6,.4),dustc=(1*dk,.86*dk,.62*dk),bloom=.18,exp=1.12,ssr=.4,shaft=.05,shmax=3)
        if sh=='J1': u=lin(48.5,50.3,t); an=-1.95+.50*u; r=.34+.04*u; s.cam((.05+r*math.cos(an),-.12+r*math.sin(an),.095+.05*u),(.0,-.06,.080),29); a.update(focus=r,ap=.055)
        else:
            u=ss(50.3,T1,t); k=ss(T1-.35,T1+.55,t); an=-1.30-.30*u; r=.40+.08*u; p=mix((.05+r*math.cos(an),-.12+r*math.sin(an),.17+.08*u),(.05,-.12-.12,.40),k); s.cam(p,mix((-.02,-.05,.080),(.05,-.12+.001,.0),k),28+3*k+.8*max(0,t-T1)); a.update(focus=.46,ap=.035*(1-.7*k)); s.k=k
        return Look(**a)
    def rim_i(s): return bpy.data.materials['aro']['i']
ALL=[SC,SD,SE,SF,SG,SH_,SI,SJ]
