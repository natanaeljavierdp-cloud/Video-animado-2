import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
V3=Vector
def strip_light(loc,size,col,s,rot=(0,0,0)): return box('tira',size,loc,emat('tira',col,s),rot=rot)
# =============== Sala de migración
def hall(sign=True):
    fl=texmat('piso','marble_01',.35,.55,(.16,.2,.27),coat=.5,bump=.15); box('piso',(26,70,.2),(0,18,-.1),fl)
    wall=mat('muro',(.05,.065,.09),.45); steel=mat('inox',(.5,.54,.6),.25,1); navy=mat('navy',(.012,.035,.085),.35,coat=.4)
    for s in(-1,1):
        box('m',(.3,70,7),(s*9,18,3.5),wall)
        for i in range(9): box('col',(.5,.5,7),(s*7.4,3+i*6,3.5),navy,.04); strip_light((s*7.12,3+i*6,3.2),(.03,.06,5.6),ICE,5)
    box('fondo',(18,.3,7),(0,46,3.5),wall); box('techo',(18,70,.2),(0,18,7.1),mat('te',(.02,.026,.036),.7))
    pan=emat('panel',(.72,.84,1),5.5)
    for i in range(11):
        for x in(-4.6,0,4.6): box('p',(3.1,.34,.05),(x,1+i*4.4,6.97),pan)
    sg=emat('sg',(1,1,1),1.5,f'{ART}/sign_control.png')
    for y in((15,) if sign else ()): 
        box('cartel',(7.3,.2,1.3),(0,y,4.9),navy,.03); plane('t',7,1.145,sg,(0,y-.11,4.9),(math.pi/2,0,0))
        for x in(-3,3): cyl('b',.03,1.6,(x,y,5.5),steel,12)
    gl=mat('vidrio',(.75,.88,1),.02,trans=1,ior=1.1); em=emat('sc',(1,1,1),1.4,f'{ART}/screen.png')
    for i,x in enumerate((-5.1,-1.7,1.7,5.1)):
        y=17; box('cab',(1.9,1.5,1.1),(x,y,.55),navy,.05); box('tapa',(2.1,1.7,.06),(x,y,1.13),steel,.02); box('v',(1.8,.03,1.3),(x,y-.6,1.8),gl); strip_light((x,y-.765,.95),(1.7,.02,.05),RED if i%2 else ICE,7); plane('mo',.55,.35,em,(x+.3,y-.2,1.5),(math.pi/2,0,.3))
        box('num',(.7,.08,.4),(x,y-.6,2.75),emat('n',ICE,2),.02)
    belt=mat('cinta',(.18,.01,.012),.6)
    for i in range(7):
        for s in(-1,1):
            x=s*(1.5+(i%2)*.0); y=6+i*1.5; cyl('poste',.035,1,(x,y,0),steel,16); cyl('base',.17,.025,(x,y,0),steel,24)
            if i<6: box('ci',(.012,1.5,.055),(x,y+.75,.93),belt)
    return dict(steel=steel,navy=navy,glass=gl)
# --------------- S1 gancho
def s1(W):
    M=hall(); wood=texmat('mad','black_walnut_veneer_01',.9,.8,(.20,.17,.16),coat=.35,bump=.3)
    # escala: 1u pasaporte=12.5cm → mostrador ampliado en primer plano
    K=.28  # el pasaporte mide .35 m en escala de sala (primer plano estilizado)
    top=1.06; box('mostrador',(5,1.5,.09),(0,0,top-.045),wood,.02); box('fr',(5,1.4,1),(0,.02,.5),M['navy'],.03); box('canto',(5,.03,.05),(0,-.76,top-.045),M['steel'],.008)
    strip_light((0,-.775,top-.13),(4.9,.01,.018),RED,9)
    box('vid',(.02,.9,.75),(.98,.35,top+.38),M['glass'],.004); box('vid2',(.02,.9,.75),(-.98,.35,top+.38),M['glass'],.004)
    mo=box('monitor',(.62,.03,.4),(.62,.62,top+.36),mat('neg',(.01,.01,.012),.3),.012); mo.rotation_euler=(-.1,0,-.35); pl=plane('pt',.58,.3625,emat('scr',(1,1,1),1.6,f'{ART}/screen.png'),(0,-.0165,0),(math.pi/2,0,0)); par(pl,mo); cyl('pie',.02,.2,(.62,.64,top),M['steel'],16); cyl('pie2',.1,.012,(.62,.64,top),M['steel'])
    fu=flag('us',.62,1.25,(-.72,.62,top-.05),.05,1,2)
    lamp=area((.7,-.5,2.5),(0,0,top),.6,40,(1,.95,.88)); area((-1.4,.7,2.1),(0,0,top),.5,20,(.45,.65,1)); area((1.5,.6,1.5),(0,0,top+.05),.3,3.5,(1,.25,.2))
    world('entrance_hall',.18,1.2)
    dk=passport('xx',scale=K); P={c:passport(c,scale=K) for c in('mx','ar','br')}
    rest={'mx':((-.125,.19),.14),'ar':((.135,-.01),-.12),'br':((-.105,-.225),.08)}
    hit={'mx':W[15][0]+.36,'ar':W[19][0]+.36,'br':W[23][0]+.40}
    dec={c:decal(P[c],f'{ART}/stamp.png',.80,.354,(0,.02),.2) for c in P}
    st=empty('sello'); sb=mat('goma',(.35,.01,.012),.5); wd=mat('mango',(.012,.013,.016),.22,coat=.8)
    par(box('bl',(.83*K,.37*K,.03),(0,0,.018),sb,.004),st); par(box('bl2',(.87*K,.41*K,.035),(0,0,.05),M['steel'],.006),st); par(lathe('ma',[(.03,.065),(.019,.09),(.017,.14),(.03,.175),(.036,.2),(.03,.225),(.012,.238)],wd,32),st)
    cam=camera(38,1.1); cam.data.dof.aperture_fstop=2.4
    B=Bake(); B.add(dk,*P.values(),st,cam); B.hid(*dec.values()); h0=top+.0085
    def drop(t,t0,z0,d=.26):
        x=cl((t-t0)/d); z=z0*(1-x*x)
        if t>t0+d: u=(t-t0-d); z=.045*abs(math.sin(u*16))*math.exp(-u*11)
        return z,x
    def upd(t):
        z,x=drop(t,.12,.85,.34); ex=ss(t,W[10][0],W[10][0]+.55); dk.location=(lerp(0,-1.5,ex),lerp(-.02,-.35,ex),h0+z+.02*math.sin(ex*3.1)); wob=(1-x)
        dk.rotation_euler=(.55*wob,-.5*wob,lerp(.9,.10,eo(t,.12,.6))+ex*1.2)
        sp=(.9,.5,top+.7); act=None
        for i,c in enumerate(('mx','ar','br')):
            th=hit[c]; td=th-.78; (rx,ry),r=rest[c]; z,x=drop(t,td,.42,.30); vis=t>=td; P[c].location=(rx,ry+(1-x)*.45,h0+z+.0165*i) if vis else (rx,ry,-9); P[c].rotation_euler=((1-x)*.6,(1-x)*.35,r+(1-x)*.8)
            k=math.exp(-max(0,t-th)*9)*(t>th); P[c].location.z-=.0*k
            dec[c].hide_render=t<th
        # sello: viaja entre golpes
        KK=[]; 
        for c in('mx','ar','br'):
            th=hit[c]; (rx,ry),r=rest[c]; i='mx ar br'.split().index(c); zz=h0+.0085+.0165*i
            KK+=[(th-.13,(rx,ry,zz+.42,r)),(th,(rx,ry,zz,r)),(th+.07,(rx,ry,zz,r)),(th+.24,(rx+.03,ry,zz+.45,r))]
        KK=[(hit['mx']-.5,(.9,.3,top+.9,.4))]+KK+[(hit['br']+.75,(1.2,.5,top+1.0,.5))]
        v=KK[0][1]
        for (ta,a),(tb,b) in zip(KK,KK[1:]):
            if ta<=t<=tb: q=(t-ta)/(tb-ta); q=q*q if abs(b[2]-a[2])>.3 and b[2]<a[2] else q*(2-q); v=lerp(a,b,q)
        if t>KK[-1][0]: v=KK[-1][1]
        st.location=v[:3]; st.rotation_euler=(0,0,v[3]+.0)
        sh=sum(math.exp(-(t-h)*10)*math.sin((t-h)*75) for h in(.46,*hit.values()) if t>=h)*.006
        loc=path(t,[(0,(.34,-.92,top+.62)),(2.0,(.12,-.76,top+.50)),(3.4,(-.03,-.74,top+.52)),(4.5,(-.10,-.72,top+.84)),(5.9,(.10,-.72,top+.88)),(7.6,(.0,-.74,top+1.02))])
        tg=path(t,[(0,(0,.10,top+.06)),(2,(0,.08,top+.045)),(3.4,(-.01,.08,top+.04)),(4.5,(-.03,.09,top+.03)),(5.9,(.03,.05,top+.03)),(7.6,(0,.05,top+.03))])
        look(cam,(loc[0]+sh,loc[1],loc[2]+sh*1.3),(tg[0],tg[1],tg[2]+sh),math.sin(t*.9)*.7,focus=(V3((0,-.02 if t<3.6 else .03,top))-V3(loc)).dot((V3(tg)-V3(loc)).normalized()))
    return B,upd
# --------------- S2a exterior del aeropuerto
def s2a(W):
    asp=texmat('asf','asphalt_02',.05,.8,(.10,.12,.16),bump=.6); box('suelo',(900,900,.2),(0,0,-.1),asp); world(None,col=(.006,.013,.032))
    navy=mat('tn',(.05,.065,.09),.4); gl=emat('fach',(1,.78,.48),2.1); cool=emat('fc',(.55,.75,1),2.6); roof=mat('roof',(.16,.19,.24),.35,.6)
    n=40
    v=[];f=[]
    for i in range(n+1):
        x=-60+120*i/n
        for y,z in((-9,0),(-9,7+2.2*math.cos(x/60*math.pi*2.5)),(9,10+2.2*math.cos(x/60*math.pi*2.5)),(9,0)): v.append((x,y,z))
    for i in range(n):
        for k in range(3): a=i*4+k; f.append((a,a+1,a+5,a+4))
    mesh('terminal',v,f,roof,False)
    for i in range(58):
        x=-58+i*2.04; z=6.4+2.2*math.cos(x/60*math.pi*2.5); box('ven',(1.8,.1,z-1),(x,-9.1,.6+(z-1)/2),gl if (i*7)%5 else cool); box('mul',(.12,.5,z+.5),(x+1.02,-9.2,(z+.5)/2),navy)
    for i in range(15): box('claraboya',(1.1,9,.15),(-56+i*8,0,9.0+2.2*math.cos((-56+i*8)/60*math.pi*2.5)),cool,rot=(.165,0,0))
    cyl('torre',2.1,30,(44,18,0),navy); lathe('cab',[(2.5,30),(4.6,33),(4.6,35.5)],emat('cab',(.55,.75,1),1.0),24,cap=False).location=(44,18,0); cyl('tech',5,.6,(44,18,35.5),navy); cyl('ant',.12,8,(44,18,36),navy); ball('r',.35,(44,18,44),emat('rr',(1,.05,.03),90))
    for i in range(6):
        x=-50+i*20; a=airplane((x,-25,2.6),6.2,True); a.rotation_euler=(0,0,0); box('puente',(2.2,9,2.4),(x+3.6,-13.4,3.6),navy,.1); strip_light((x+3.6,-13.4,4.9),(.3,8.6,.08),ICE,5)
        for s in(-9,9): cyl('mast',.14,11,(x+s,-38,0),navy,10); box('foco',(1.5,.5,.3),(x+s,-38,11),emat('fo',(1,.87,.66),60)); 
        sp=spot((x+9,-38,11),(x+2,-24,0),95,9000,(1,.85,.62),.8,.4)
    w=emat('lw',(1,.9,.75),45); bl=emat('lb',(.12,.3,1),60); yl=mat('am',(.6,.42,.03),.6,em=(.6,.4,.03),es=.25); wh=mat('bl',(.7,.7,.7),.6,em=(1,1,1),es=.12)
    V=[];F=[];V2=[];F2=[]
    def q(V,F,x,y,s,z=.35):
        k=len(V); V+=[(x-s,y-s,z),(x+s,y-s,z),(x+s,y+s,z),(x-s,y+s,z)]; F.append((k,k+1,k+2,k+3))
    for i in range(130):
        for y in(-96,-74): q(V,F,-260+i*4,y,.24)
        for y in(-55,-46): q(V2,F2,-260+i*4,y,.2)
    mesh('luces',V,F,w); mesh('luces2',V2,F2,bl)
    for i in range(50): box('eje',(6,.5,.02),(-250+i*10,-85,.02),wh)
    for i in range(6): box('guia',(.35,26,.02),(-50+i*20,-38,.02),yl)
    box('guia2',(500,.35,.02),(0,-50.5,.02),yl)
    rng=random.Random(4); V=[];F=[]   # ciudad lejana
    for i in range(5200):
        a=rng.uniform(0,2*math.pi); r=120+430*rng.random()**.7; x,y=r*math.cos(a),r*math.sin(a)
        if -110<y<30 and abs(x)<270: continue
        x=round(x/7)*7 if rng.random()<.7 else x; q(V,F,x,y,rng.uniform(.15,.42),.5)
    mesh('ciudad',V,F,emat('cd',(1,.66,.32),26))
    # nubes
    cm=bpy.data.materials.new('nube'); cm.use_nodes=True; cm.node_tree.nodes.clear(); o=N(cm,'ShaderNodeOutputMaterial'); e=N(cm,'ShaderNodeEmission'); e.inputs[0].default_value=(.10,.19,.36,1); e.inputs[1].default_value=.55; tr=N(cm,'ShaderNodeBsdfTransparent'); mx=N(cm,'ShaderNodeMixShader'); nz=N(cm,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.018; nz.inputs['Detail'].default_value=9; nz.inputs['Roughness'].default_value=.62; co=N(cm,'ShaderNodeTexCoord'); L(cm,co.outputs['Object'],nz.inputs[0]); r=N(cm,'ShaderNodeMapRange'); r.inputs[1].default_value=.46; r.inputs[2].default_value=.72; r.inputs[4].default_value=.85; L(cm,nz.outputs[0],r.inputs[0]); L(cm,r.outputs[0],mx.inputs[0]); L(cm,tr.outputs[0],mx.inputs[1]); L(cm,e.outputs[0],mx.inputs[2]); L(cm,mx.outputs[0],o.inputs[0])
    for z in(190,225,262): plane('n',1400,1400,cm,(z*3.1%170,z*1.7%130,z))
    fly=airplane((0,0,0),6.2); cam=camera(30); B=Bake(); B.add(fly,cam); a=W[24][0]-.45
    def upd(t):
        k=t-a; fly.location=(-60+k*34,-85,2.4+max(0,k-.5)**1.6*7); fly.rotation_euler=(.0,-.0,-math.pi/2); fly.rotation_euler=Euler((min(.24,max(0,k-.35)*.4),0,-math.pi/2)); 
        h=lerp(16,300,ei(t,a,a+1.85,2.3)); look(cam,(lerp(4,-4,k/1.8),lerp(-74,-40,ss(t,a,a+1.8)),h),(0,lerp(4,-34,ss(t,a+.1,a+1.3)),lerp(10,0,k)),lerp(-4,9,ss(t,a,a+1.9)))
    return B,upd
# =============== Mapa
def my(a): return math.degrees(math.log(math.tan(math.pi/4+math.radians(a)/2)))
MC=(my(-60)+my(55))/2
def xy(lon,lat): return ((lon+80)*.1,(my(lat)-MC)*.1)
class Map:
    def __init__(s,only=None):
        h=(my(55)-my(-60))*.1; m=bpy.data.materials.new('sat'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; t=N(m,'ShaderNodeTexImage',image=img(f'{DATA}/map.jpg')); b.inputs['Roughness'].default_value=.8; b.inputs['Specular IOR Level'].default_value=.15
        L(m,t.outputs[0],b.inputs['Base Color']); L(m,t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.62; hh=N(m,'ShaderNodeTexImage',image=img(f'{DATA}/map_h.png',True)); bu=N(m,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.5; bu.inputs['Distance'].default_value=.03; L(m,hh.outputs[0],bu.inputs['Height']); L(m,bu.outputs[0],b.inputs['Normal'])
        plane('mapa',10,h,m); sea=(.0018,.0052,.0144); mr=mat('mar',sea,.8,em=sea,es=.62,spec=.15); cd=N(mr,'ShaderNodeNewGeometry'); vl=N(mr,'ShaderNodeVectorMath',operation='LENGTH'); L(mr,cd.outputs['Position'],vl.inputs[0]); rg=N(mr,'ShaderNodeMapRange'); rg.inputs[1].default_value=7; rg.inputs[2].default_value=26; L(mr,vl.outputs['Value'],rg.inputs[0]); ev=N(mr,'ShaderNodeEmission'); ev.inputs[0].default_value=(.0020,.0060,.0170,1); ms=N(mr,'ShaderNodeMixShader'); L(mr,rg.outputs[0],ms.inputs[0]); L(mr,mr.node_tree.nodes['Principled BSDF'].outputs[0],ms.inputs[1]); L(mr,ev.outputs[0],ms.inputs[2]); L(mr,ms.outputs[0],mr.node_tree.nodes['Material Output'].inputs[0]); plane('bajo',400,400,mr,(0,0,-.02))
        s.C={}; D=json.load(open(f'{HERE}/countries.json'))
        for c,R in D.items():
            if only and c not in only: continue
            cu=bpy.data.curves.new('f'+c,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=.006; ed=bpy.data.curves.new('e'+c,'CURVE'); ed.dimensions='3D'; ed.bevel_depth=.0045 if c not in('DOM','HTI','PRI','SLV','BLZ','CUB','CRI') else .0025; ed.bevel_resolution=1
            for r in R:
                P=[xy(*p) for p in r]
                for q in(cu,ed): sp=q.splines.new('POLY'); sp.points.add(len(P)-1); sp.points.foreach_set('co',[v for x,y in P for v in(x,y,0,1)]); sp.use_cyclic_u=True
            fm=bpy.data.materials.new('mf'+c); fm.use_nodes=True; fm.node_tree.nodes.clear(); o=N(fm,'ShaderNodeOutputMaterial'); e=N(fm,'ShaderNodeEmission'); tr=N(fm,'ShaderNodeBsdfTransparent'); mx=N(fm,'ShaderNodeMixShader'); mx.inputs[0].default_value=0; e.inputs[0].default_value=(*ICE,1); L(fm,tr.outputs[0],mx.inputs[1]); L(fm,e.outputs[0],mx.inputs[2]); L(fm,mx.outputs[0],o.inputs[0])
            em=emat('me'+c,ICE,0); tr2=N(em,'ShaderNodeBsdfTransparent'); m2=N(em,'ShaderNodeMixShader'); m2.inputs[0].default_value=0; eo_=em.node_tree.nodes['E']; L(em,tr2.outputs[0],m2.inputs[1]); L(em,eo_.outputs[0],m2.inputs[2]); L(em,m2.outputs[0],em.node_tree.nodes['Material Output'].inputs[0]); eo_.inputs[1].default_value=1
            cu.materials.append(fm); ed.materials.append(em); a=link(bpy.data.objects.new('F'+c,cu)); a.location=(0,0,.012); g=link(bpy.data.objects.new('E'+c,ed)); g.location=(0,0,.021)
            s.C[c]=dict(f=mx.inputs[0],fe=e.inputs[1],fc=e.inputs[0],e=m2.inputs[0],es=eo_.inputs[1],ec=eo_.inputs[0],o=a)
    def bake(s,B,cs=None):
        for c,d in s.C.items():
            if cs and c not in cs: continue
            for k in('f','fe','e','es'): B.val(d[k],'default_value')
    def set(s,c,v,fill=.34,flash=0,es=5):
        d=s.C[c]; d['f'].default_value=cl(v*fill+flash*.6); d['fe'].default_value=.8+flash*6; d['e'].default_value=cl(v*1.0); d['es'].default_value=es*.55*(.55+.45*v)+flash*9
    def color(s,c,col):
        for k in('fc','ec'): s.C[c][k].default_value=(*col,1)
def arc(p0,p1,h,col,es,bev=.006,n=64):
    cu=bpy.data.curves.new('ruta','CURVE'); cu.dimensions='3D'; cu.bevel_depth=bev; cu.bevel_resolution=2; cu.bevel_factor_mapping_end='SPLINE'; sp=cu.splines.new('POLY'); sp.points.add(n-1)
    f=lambda u:V3((lerp(p0[0],p1[0],u),lerp(p0[1],p1[1],u),lerp(p0[2],p1[2],u)+h*4*u*(1-u)))
    for i in range(n): sp.points[i].co=(*f(i/(n-1)),1)
    cu.materials.append(emat('ruta',col,es)); return link(bpy.data.objects.new('ruta',cu)),f
def orient(o,d,bank=0): o.rotation_mode='QUATERNION'; q=V3(d).to_track_quat('Y','Z')@Quaternion((0,1,0),bank); o.rotation_quaternion=q if o.rotation_quaternion.dot(q)>=0 else -q
def maplight(k=1): area((-6,-6,9),(0,0,0),5,900*k,(.6,.75,1)); area((7,4,7),(0,0,0),4,500*k,(1,.75,.55)); world('studio_small_09',.12,0); skycam([(0,(.0020,.0060,.0170)),(.16,(.0020,.0060,.0170)),(.5,(.0035,.012,.036)),(1,(.001,.003,.010))])
def s2b(W):
    mp=Map(); maplight(); B=Bake(); mp.bake(B); cam=B.add(camera(40)); t0=W[24][0]+1.15
    order='MEX GTM BLZ HND SLV NIC CRI PAN CUB HTI DOM PRI COL VEN ECU PER BOL BRA PRY URY ARG CHL'.split()
    pal=[(.10,.30,.95),(.30,.55,1),(.16,.40,1)]
    for i,c in enumerate(order): mp.color(c,pal[i%3])
    mp.color('USA',ICE)
    def upd(t):
        for i,c in enumerate(order):
            a=t0+.45+i*.115; v=eo(t,a,a+.35); fl=math.exp(-max(0,t-a)*5)*(t>=a); mp.set(c,v*(.82+.18*math.sin(t*2.2+i)),.20,fl*.45,3.4)
        mp.set('USA',.0)
        look(cam,path(t,[(t0-.5,(.2,-3.2,23)),(t0+1.6,(.35,-4.6,15.6)),(15.3,(.95,-3.2,12.6))]),path(t,[(t0-.5,(.9,-1.0,0)),(t0+1.6,(1.0,-1.25,0)),(15.3,(1.0,-.55,0))]),path(t,[(t0-.5,14.),(t0+1.6,0.),(15.3,-3.)]))
    return B,upd
# --------------- S3 RD y Bolivia
def s3(W):
    mp=Map(); maplight(.9); B=Bake(); mp.bake(B); cam=B.add(camera(42,None)); WH=(1,1,1)
    for c in mp.C: mp.color(c,ICE)
    mp.color('DOM',(.8,.06,.06)); mp.color('BOL',(.8,.06,.06)); tb=W[54][0]
    sites={}
    for c,cc,(lon,lat),sc,t0 in(('do','DOM',(-70.4,18.8),.34,15.15),('bo','BOL',(-64.6,-16.9),.62,tb-.3)):
        x,y=xy(lon,lat); R=empty('sitio',(x,y,.02)); P=passport(c,(.42,-.22,0),1,True); P.parent=R; Fg=flag(c,1.25,2.05,(-1.02,.05,0),.07,1,1); Fg.parent=R; R.scale=(sc,)*3
        ds=[]; 
        for i,(lo,la) in enumerate(([(-9,39),(-74,45),(-104,34),(-30,23),(-92,46),(-35,45),(-60,48),(-118,27),(-84,48),(-20,31),(-112,22),(-46,46)] if c=='do' else [(-30,10),(-74,41),(-104,20),(-22,-6),(-92,30),(-35,28),(-58,20),(-118,2),(-80,26),(-20,8),(-112,-9),(-46,24)])):
            q=xy(lo,la); d=V3((q[0]-x,q[1]-y)); d=d.normalized()*min(d.length,sc*13); o,f=arc((x,y+sc*.25,.03),(x+d.x,y+d.y,.03),.24*d.length,(1,.10,.07) if i%2 else (.42,.66,1),2.6,sc*.010); a=airplane((0,0,0),sc*.085); ds.append((o,f,a,i)); B.val(o.data,'bevel_factor_end'); B.add(a); a.rotation_mode='QUATERNION'
        l=area((x+sc*1.6,y-sc*3.2,sc*3.4),(x,y,sc*.8),sc*1.4,62*sc*sc*3.0,(1,.95,.88)); area((x-sc*2.6,y+sc*1.5,sc*2.6),(x,y,sc),sc,30*sc*sc*3,(.4,.6,1)); sites[c]=(R,P,Fg,ds,t0,sc,x,y)
        B.add(R,P); 
    def upd(t):
        for c in mp.C: mp.set(c,.34,.10,0,1.4)
        mp.set('DOM',lerp(1,.34,ss(t,tb-.3,tb+.3)),.5,0,5); mp.set('BOL',eo(t,tb-.35,tb+.1),.42,math.exp(-max(0,t-tb+.3)*4)*(t>tb-.3)*.4,5)
        for c,(R,P,Fg,ds,t0,sc,x,y) in sites.items():
            gone=ss(t,tb+.02,tb+.40) if c=='do' else 0; g=back(t,t0+.1,t0+.65,1.2)*(1-gone); R.scale=(sc*max(.001,g),)*3; P.rotation_euler=(0,0,lerp(-2.6,-.16,eo(t,t0+.1,t0+1.1))+.20*math.sin((t-t0)*1.25))
            for o,f,a,i in ds:
                s=t0+.55+i*.085; u=ss(t,s,s+(2.3 if c=='do' else 1.7)); u=cl(u)*(1-gone); o.data.bevel_factor_end=u; p=f(u); q=f(min(1,u+.01)) ; d=(f(u+.01)-f(u)); a.location=p; orient(a,d); k=1 if .02<u<.995 else .0001; a.scale=(sc*.085*k,)*3
        D=sites['do'];Bo=sites['bo']
        def cm(S,dx,dy,dz,tz): x,y,sc=S[6],S[7],S[5]; return (x+dx*sc,y+dy*sc,dz*sc),(x+.0*sc,y,tz*sc)
        a0,b0=(1.0,-3.0,12.4),(1.0,-.7,0); a1,b1=cm(D,.55,-5.2,2.9,1.08); a2,b2=cm(D,-.75,-5.0,2.2,1.10); a3,b3=cm(Bo,.9,-5.4,3.2,1.08); a4,b4=cm(Bo,-.35,-4.9,2.2,1.10)
        mid=(1.6,-3.2,5.2); mt=(1.1,-.3,0)
        look(cam,path(t,[(15.1,a0),(16.45,a1),(tb-.45,a2),(tb+.05,(1.9,-1.9,2.9)),(tb+.65,a3),(23.0,a4)]),path(t,[(15.1,b0),(16.45,b1),(tb-.45,b2),(tb+.05,(1.2,1.0,.3)),(tb+.65,b3),(23.0,b4)]))
    return B,upd
# --------------- S4 el salto
def s4(W):
    asp=texmat('asf','asphalt_02',.35,.55,(.13,.16,.22),coat=.15,bump=.5); box('pista',(300,300,.2),(0,0,-.1),asp); world('qwantani_dusk_2_puresky',.10,2.2,cam=(.0012,.0032,.0085))
    wh=mat('pint',(.75,.77,.8),.6,em=(1,1,1),es=.10)
    for i in range(30): box('eje',(.16,1.6,.004),(1.55,-22+i*3.2,.003),wh)
    for s in(-1,1): box('bor',(.1,120,.004),(1.55+s*2.6,30,.003),wh)
    V=[];F=[]
    for i in range(70):
        for s in(-1,1): b=ball('l',.035,(1.55+s*2.8,-24+i*1.7,.04),None,8); b.data.materials.append(bpy.data.materials.get('lz') or emat('lz',(1,.85,.6),45))
    for i in range(160):
        rng=random.Random(i); b=box('cd',(.12,.12,.12),(rng.uniform(-60,60),rng.uniform(55,110),rng.uniform(.1,1.6)),bpy.data.materials.get('cdx') or emat('cdx',(1,.7,.4),14))
    U=1/24.; bars={}
    def bar(c,n,x,y=1.2):
        h=n*U; o=box('barra'+c,(1.18,1.18,1),(0,0,h/2),mat('b'+c,(.016,.05,.12),.18,coat=.8) if c!='mx' else mat('bmx',(.5,.016,.016),.18,coat=.8),.0); r=empty('B'+c,(x,y,0)); par(o,r); o.scale=(1,1,h)
        for s in(-1,1): par(box('cant',(.03,.03,h),(s*.59,-.59,h/2),emat('k',(.35,.6,1) if c!='mx' else (1,.08,.05),2.6)),r)
        i=img(f'{HERE}/flags/{c}.png'); 
        fm=mat('fl'+c,rough=.35,coat=.5); t=N(fm,'ShaderNodeTexImage',image=i); b=fm.node_tree.nodes['Principled BSDF']; L(fm,t.outputs[0],b.inputs[0]); L(fm,t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.22
        p=plane('ban',1.0,i.size[1]/i.size[0],fm,(0,-.60,h-.55),(math.pi/2,0,0)); par(p,r); q=plane('num',1.0,.514,emat('nn',(1,1,1),2.2,f'{ART}/num_{n}.png'),(0,-.602,h-1.25),(math.pi/2,0,0)); par(q,r); bars[c]=(r,o,h,p,q); return r
    bar('do',72,-1.75); bar('bo',76,-.35); r=bar('mx',155,1.55); H=155*U
    mx_=bars['mx']; can=[c for c in r.children if c.name.startswith('cant')]
    cap=box('tapa',(1.2,1.2,.05),(1.55,1.2,0),emat('tapa',(1,.10,.07),4)); ring=lathe('aro',[(.75,0),(.78,.02),(.75,.04)],emat('aro',(1,.12,.08),4),64,cap=False)
    av=airplane((0,0,0),.62,True); cam=camera(33); B=Bake(); B.add(av,cam,cap,mx_[1],mx_[3],mx_[4],*can,ring); tm=W[60][0]; t9=W[61][1]; t0=22.95
    tr=cyl('estela',.11,1,(1.55,1.2,0),emat('es',(.62,.8,1),2.4)); B.add(tr)
    area((-3,-7,6),(0,1,2.5),3,900,(1,.95,.9)); area((5,-3,8),(1,1,3),2.5,700,(.45,.65,1)); area((1.5,7,5),(0,1,3),4,700,(.5,.7,1)); 
    def upd(t):
        # despegue: rueda, rota y trepa en vertical por el eje de la barra
        k=ss(t,t0,tm+.05); ang=0
        if t<tm-.62: u=cl((t-t0+.35)/(tm-.62-t0+.35)); p=(1.55,-13.5+u*u*12.2,.36); ang=.16*ss(t,tm-1.0,tm-.62)
        else:
            u=cl((t-(tm-.62))/.62); a=u*math.pi/2; p=(1.55,-1.3+2.5*math.sin(a),.36+1.9*(1-math.cos(a))); ang=.16+(math.pi/2-.16)*u
            if t>tm: v=ss(t,tm,t9-.05)*.85+.15*cl((t-tm)/(t9-tm)); p=(1.55,1.2,lerp(2.26,H+1.9,v)+max(0,t-t9)**1.5*5.5)
        av.location=p; av.rotation_euler=(ang,0,max(0,t-tm)*.9*(t<99))
        g=max(.012,(p[2]-1.55)*(t>tm)) if t>tm-.05 else .012; g=min(H,g*lerp(.6,1,cl((t-tm)/.5)))
        kx=1 if t>tm-.02 else .001; mx_[1].scale=(kx,kx,g); mx_[1].location.z=g/2
        for c in can: c.scale=(1,1,g/H); c.location.z=g/2
        cap.location=(1.55,1.2,g+.02); ring.location=(1.55,1.2,g+.03); q=t-t9; ring.scale=((1+max(0,q)*4)*(1 if t>tm else .0001),)*2+(1,); cap.scale=(1 if t>tm else .0001,)*3; s=1 if g>1.05 else .001
        mx_[3].location.z=g-.55; mx_[3].scale=(s,)*3; s=max(.001,back(t,t9-.06,t9+.22,2)); mx_[4].location.z=g-1.25; mx_[4].scale=(s,)*3
        L_=max(.01,p[2]-g-1.05); tr.scale=(1 if t>tm-.1 else .001,)*2+(L_,); tr.location=(1.55,1.2,g+.03)
        look(cam,path(t,[(t0-.1,(3.1,-17.5,1.0)),(t0+1.0,(.9,-13.2,.95)),(tm-.3,(.0,-10.6,1.5)),(tm+.9,(.15,-9.4,2.6)),(t9+.1,(-.6,-11.3,4.2)),(29.1,(.85,-11.9,3.5))]),path(t,[(t0-.1,(1.4,-9,.8)),(t0+1.0,(1.3,-4,.9)),(tm-.3,(.9,.3,1.6)),(tm+.9,(.9,1.2,3.1)),(t9+.1,(.12,1.2,3.55)),(29.1,(.05,1.2,3.5))]),path(t,[(t0,2.),(tm,-3.),(29.1,1.)]))
    return B,upd
# =============== Estadio
def stadium():
    gr=mat('cesped',(.014,.045,.022),.75); n=N(gr,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=60; bu=N(gr,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.6; L(gr,n.outputs[0],bu.inputs['Height']); L(gr,bu.outputs[0],gr.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    st=N(gr,'ShaderNodeTexWave',bands_direction='Y'); st.inputs['Scale'].default_value=.06; co=N(gr,'ShaderNodeTexCoord'); L(gr,co.outputs['Object'],st.inputs[0]); rr_=N(gr,'ShaderNodeMix',data_type='RGBA'); rr_.inputs[6].default_value=(.010,.035,.018,1); rr_.inputs[7].default_value=(.020,.066,.030,1); cr=N(gr,'ShaderNodeMath',operation='GREATER_THAN'); cr.inputs[1].default_value=.5; L(gr,st.outputs[1],cr.inputs[0]); L(gr,cr.outputs[0],rr_.inputs[0]); L(gr,rr_.outputs[2],gr.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    box('campo',(220,260,.2),(0,0,-.1),gr); ln=mat('cal',(.6,.62,.65),.7)
    o=lathe('circ',[(9.0,.01),(9.15,.012)],ln,96,cap=False); o.location=(0,26,0); box('ml',(70,.15,.01),(0,26,.008),ln)
    con=mat('grada',(.018,.026,.042),.7); A,Bb=46,62
    prof=[(0,0),(0,1.6),(13,8.2),(13,10.5),(28,21),(29,24.5),(34,25.5)]; n=96; v=[];f=[]
    for d,z in prof:
        for i in range(n): a=2*math.pi*i/n; c,s=math.cos(a),math.sin(a); e=.62; v.append(((A+d)*math.copysign(abs(c)**e,c),26+(Bb+d)*math.copysign(abs(s)**e,s),z))
    for j in range(len(prof)-1):
        for i in range(n): f.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    mesh('gradas',v,f,con)
    rng=np.random.default_rng(7); M=26000; a=rng.uniform(0,2*np.pi,M); u=rng.random(M); up=rng.random(M)<.55
    row=np.round(u*22)/22; d=np.where(up,13.6+row*14,.6+row*12.2); z=np.where(up,10.9+row*9.9,1.9+row*6.2); c,s=np.cos(a),np.sin(a); e=.62; X=(A+d)*np.sign(c)*abs(c)**e; Y=26+(Bb+d)*np.sign(s)*abs(s)**e
    k=Y>20; X,Y,z=X[k],Y[k],z[k]; M=len(X); w=.27; hh=.95*rng.uniform(.8,1.15,M); tx,ty=-(Y-26),X; q=np.hypot(tx,ty); tx,ty=tx/q*w,ty/q*w
    P=np.stack([np.stack([X-tx,Y-ty,z],1),np.stack([X+tx,Y+ty,z],1),np.stack([X+tx*.8,Y+ty*.8,z+hh],1),np.stack([X-tx*.8,Y-ty*.8,z+hh],1)],1).reshape(-1,3); me=bpy.data.meshes.new('pub'); me.from_pydata(P.tolist(),[],np.arange(M*4).reshape(-1,4).tolist()); 
    ca=me.color_attributes.new('c','FLOAT_COLOR','POINT'); pal=np.array([[.05,.07,.11],[.28,.3,.34],[.25,.02,.02],[.02,.06,.16],[.10,.16,.26]]); cc=pal[rng.integers(0,5,M)]*rng.uniform(.5,1.3,(M,1)); fl=rng.random(M)<.016; cc[fl]=[9,10,12]; ca.data.foreach_set('color',np.repeat(np.c_[cc,np.ones(M)],4,0).ravel())
    cm=mat('pub',rough=.9); at=N(cm,'ShaderNodeVertexColor',layer_name='c'); b=cm.node_tree.nodes['Principled BSDF']; L(cm,at.outputs[0],b.inputs['Base Color']); L(cm,at.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.14; me.materials.append(cm); link(bpy.data.objects.new('publico',me))
    steel=mat('ace',(.2,.22,.26),.4,.8); lm=emat('foco',(.85,.93,1),26); beam=bpy.data.materials.new('haz'); beam.use_nodes=True; beam.node_tree.nodes.clear(); o=N(beam,'ShaderNodeOutputMaterial'); em=N(beam,'ShaderNodeEmission'); em.inputs[0].default_value=(.55,.72,1,1); tr=N(beam,'ShaderNodeBsdfTransparent'); ad=N(beam,'ShaderNodeAddShader'); uv=N(beam,'ShaderNodeTexCoord'); se=N(beam,'ShaderNodeSeparateXYZ'); L(beam,uv.outputs['UV'],se.inputs[0]); lw=N(beam,'ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    mm=N(beam,'ShaderNodeMath',operation='POWER'); mm.inputs[1].default_value=2.2; L(beam,se.outputs[1],mm.inputs[0]); m2=N(beam,'ShaderNodeMath',operation='SUBTRACT'); m2.inputs[0].default_value=1; L(beam,lw.outputs['Facing'],m2.inputs[1]); m3=N(beam,'ShaderNodeMath',operation='POWER'); m3.inputs[1].default_value=2.0; L(beam,m2.outputs[0],m3.inputs[0]); m4=N(beam,'ShaderNodeMath',operation='MULTIPLY'); L(beam,mm.outputs[0],m4.inputs[0]); L(beam,m3.outputs[0],m4.inputs[1]); m5=N(beam,'ShaderNodeMath',operation='MULTIPLY'); m5.inputs[1].default_value=1.0; L(beam,m4.outputs[0],m5.inputs[0]); L(beam,m5.outputs[0],em.inputs[1]); L(beam,em.outputs[0],ad.inputs[0]); L(beam,tr.outputs[0],ad.inputs[1]); L(beam,ad.outputs[0],o.inputs[0])
    tw=[]
    def cone(p,t,r):
        d=V3(t)-V3(p); n=40; v=[(0.35*math.cos(2*math.pi*i/n),.35*math.sin(2*math.pi*i/n),0) for i in range(n)]+[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),-d.length) for i in range(n)]
        o=mesh('haz',v,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],beam,True,uv=[(0,1)]*n+[(0,0)]*n); o.location=p; o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.visible_shadow=False; o.visible_glossy=False; o.visible_diffuse=False; return o
    for x,y in((-30,68),(-11,76),(11,76),(30,68)):
        z=34; cyl('tor',.5,z,(x,y,0),steel,12); box('marco',(9,.4,5.4),(x,y,z),steel,rot=(.25,0,0)); V=[];F=[]
        for i in range(8):
            for j in range(5): k=len(V); px,pz=x-3.85+i*1.1,z-2.1+j*1.05; V+=[(px-.38,y-.35,pz-.36),(px+.38,y-.35,pz-.36),(px+.38,y-.45,pz+.36),(px-.38,y-.45,pz+.36)]; F.append((k,k+1,k+2,k+3))
        mesh('focos',V,F,lm); tw.append(cone((x,y-.6,z),(-x*1.1,30,0),6))
    for x,y,tx in((-34,92,-60),(-16,98,-2),(16,98,2),(34,92,60)): cone((x,y,22),(tx,80,92),8)
    # tarima
    dk=mat('tarima',(.012,.02,.04),.16,coat=.7); lathe('tar',[(7.2,0),(7.2,.38),(7.0,.42)],dk,96); strip=lathe('led',[(7.24,.28),(7.25,.33)],emat('led',(1,.03,.03),3.5),96,cap=False)
    return dict(lm=lm,beam=em,beamk=m5.inputs[1],led=strip,cones=tw)
def s5(W):
    G=stadium(); world(None,col=(.0012,.0028,.007)); k=3.1
    A=passport('ar',(-1.95,0,.42),k,True); R=passport('br',(1.95,0,.42),k,True); fa=flag('ar',4.25,8.5,(-4.95,3.6,.0),.07,.8,0); fb=flag('br',4.25,8.5,(.62,3.6,.0),.07,.8,2.3)
    ka=area((-7,-10,10),(-1.9,0,2.3),3,1500,(1,.97,.93)); kb=area((7,-10,10),(1.9,0,2.3),3,1500,(1,.97,.93)); ra=spot((-11,12,15),(-1.9,0,2),30,9000,(.45,.68,1),.5,.5); rb=spot((11,12,15),(1.9,0,2),30,9000,(1,.35,.28),.5,.5); area((0,-2,16),(0,4,0),5,1800,(.7,.84,1)); area((0,-6,5),(0,5,7.5),3,620,(1,1,1))
    cam=camera(34,None); B=Bake(); B.add(A,R,cam); t0=W[65][0]-.3; ta=W[73][0]; tb=W[75][0]; tc=W[77][0]
    def upd(t):
        e=eo(t,t0+.1,t0+1.5); cr=ss(t,tc,tc+1.6)
        A.location=(lerp(-7.5,-1.95,e)+.22*cr,0,.42); R.location=(lerp(7.5,1.95,e)-.22*cr,0,.42)
        fa_=ss(t,ta-.5,ta+.2)*(1-ss(t,tb-.4,tb+.2)); fb_=ss(t,tb-.4,tb+.3)*(1-ss(t,tc-.2,tc+.6))
        A.rotation_euler=(0,0,lerp(.62,.10,fa_)-.14*cr+.05*math.sin(t*1.6)); R.rotation_euler=(0,0,-lerp(.62,.10,fb_)+.14*cr+.05*math.sin(t*1.5+1))
        jmp=math.exp(-max(0,t-W[76][1]+.25)*5)*(t>W[76][1]-.25)*.35; R.location.z+=abs(jmp*math.sin((t-W[76][1]+.25)*9)) 
        look(cam,path(t,[(t0-.2,(0,-26,1.3)),(t0+1.7,(0,-15.4,1.7)),(ta+.1,(-1.0,-13.6,2.0)),(ta+1.7,(-.75,-13.2,2.2)),(tb+.4,(.95,-13.4,2.0)),(tc-.2,(.75,-13.2,2.3)),(tc+1.3,(0,-14.9,1.7)),(W[85][1]+.1,(0,-13.0,1.6))]),path(t,[(t0-.2,(0,0,5.5)),(t0+1.7,(0,0,4.1)),(ta+.1,(-.5,0,3.9)),(ta+1.7,(-.4,0,3.9)),(tb+.4,(.5,0,3.9)),(tc-.2,(.4,0,3.9)),(tc+1.3,(0,0,4.0)),(W[85][1]+.1,(0,0,3.8))]),1.6*math.sin(t*.8))
    return B,upd
def s6(W):
    G=stadium(); wd=world(None,col=(.0006,.0014,.0035)); k=3.1; P=passport('xx',(0,0,.42),k,True)
    off=[area((-6,-11,9),(-1.9,0,2.3),3,2600),area((6,-11,9),(1.9,0,2.3),3,2600),area((0,-2,16),(0,4,0),5,1800,(.7,.84,1))]
    top=spot((0,2.6,17),(0,.2,.4),23,30000,(.9,.95,1),.35,.25); rim=area((-5,-7,7),(0,0,2.4),.8,150,(.4,.6,1)); rim.visible_glossy=False
    # haz del foco único
    hz=G['cones'][0]; o=bpy.data.objects.new('haz1',hz.data.copy()); link(o); o.data.materials.clear(); m=hz.data.materials[0].copy(); o.data.materials.append(m)
    d=V3((0,.6,.4))-V3((0,2.6,17)); o.location=(0,2.6,17); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.scale=(.48,.48,d.length/V3((hz.location)-V3((-hz.location.x*1.1,30,0))).length); o.visible_shadow=False; o.visible_glossy=False; o.visible_diffuse=False
    k1=[n for n in m.node_tree.nodes if n.type=='MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked][0].inputs[1]
    cam=camera(38); B=Bake(); B.add(cam,P); E=G['lm'].node_tree.nodes['E'].inputs[1]; B.val(E,'default_value'); B.val(G['beamk'],'default_value'); B.val(k1,'default_value'); led=G['led'].data.materials[0].node_tree.nodes['E'].inputs[1]; B.val(led,'default_value')
    for l in off+[top,rim]: B.val(l.data,'energy')
    t0=W[86][0]-.25; t1=t0+.55; base=[2600,2600,1800]
    def upd(t):
        fl=1-cl((t-t0)/.38); fl=fl*(.55+.45*(math.sin(t*95)>0)) if 0<fl<1 else fl
        E.default_value=26*fl+.05; G['beamk'].default_value=1.0*fl; led.default_value=3.5*fl+.35
        for l,b in zip(off,base): l.data.energy=b*fl+.001
        on=ss(t,t1+.1,t1+.28); top.data.energy=24000*on+.001; rim.data.energy=170*ss(t,t1+.3,t1+1.6)+.001; k1.default_value=.8*on
        P.rotation_euler=(0,0,lerp(-.35,.28,cl((t-t0)/3.6)))
        look(cam,path(t,[(t0-.1,(0,-16.5,1.5)),(t0+1.2,(-.9,-14.2,1.7)),(44.3,(.5,-9.6,2.2))]),path(t,[(t0-.1,(0,0,4.4)),(t0+1.2,(0,0,3.6)),(44.3,(0,0,3.0))]))
    return B,upd
# --------------- S7a Andes
def s7a(W):
    A=np.load(f'{DATA}/andes.npy'); st=2; A=A[::st,::st]; ny,nx=A.shape; res=.129*st
    A=(A*.6+(np.roll(A,1,0)+np.roll(A,-1,0)+np.roll(A,1,1)+np.roll(A,-1,1))*.1)/1000
    X=(np.arange(nx)-nx/2)*res; Y=(ny/2-np.arange(ny))*res; gx,gy=np.meshgrid(X,Y); ex=2.5; P=np.stack([gx,gy,A*ex],-1).reshape(-1,3)
    i=np.arange((ny-1)*nx).reshape(ny-1,nx)[:,:-1].ravel(); me=bpy.data.meshes.new('andes'); nf=len(i); me.vertices.add(len(P)); me.vertices.foreach_set('co',P.ravel()); me.loops.add(nf*4); me.loops.foreach_set('vertex_index',np.stack([i+nx,i+nx+1,i+1,i],1).ravel()); me.polygons.add(nf); me.polygons.foreach_set('loop_start',np.arange(nf)*4); me.update(calc_edges=True); me.shade_smooth()
    an=link(bpy.data.objects.new('andes',me)); m=mat('roca',rough=.85); b=m.node_tree.nodes['Principled BSDF']; g=N(m,'ShaderNodeNewGeometry'); s=N(m,'ShaderNodeSeparateXYZ'); L(m,g.outputs['Position'],s.inputs[0]); s2=N(m,'ShaderNodeSeparateXYZ'); L(m,g.outputs['Normal'],s2.inputs[0]); no=N(m,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.55; no.inputs['Detail'].default_value=10; L(m,g.outputs['Position'],no.inputs[0])
    def Mth(op,a,bb): 
        n=N(m,'ShaderNodeMath',operation=op)
        for q,v in zip(n.inputs,(a,bb)):
            if isinstance(v,(int,float)): q.default_value=v
            else: L(m,v,q)
        return n.outputs[0]
    hz=Mth('ADD',Mth('ADD',s.outputs[2],Mth('MULTIPLY',Mth('SUBTRACT',no.outputs[0],.5),4.0)),Mth('MULTIPLY',Mth('SUBTRACT',s2.outputs[2],.72),5.5)); r=N(m,'ShaderNodeMapRange'); r.inputs[1].default_value=8.6; r.inputs[2].default_value=10.6; L(m,hz,r.inputs[0])
    cr=N(m,'ShaderNodeMix',data_type='RGBA'); cr.inputs[6].default_value=(.045,.036,.032,1); cr.inputs[7].default_value=(.15,.115,.09,1); L(m,no.outputs[0],cr.inputs[0]); mx=N(m,'ShaderNodeMix',data_type='RGBA'); L(m,r.outputs[0],mx.inputs[0]); L(m,cr.outputs[2],mx.inputs[6]); mx.inputs[7].default_value=(.82,.87,.95,1); L(m,mx.outputs[2],b.inputs['Base Color'])
    bu=N(m,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.8; bu.inputs['Distance'].default_value=.25; n2=N(m,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=2.2; n2.inputs['Detail'].default_value=12; L(m,g.outputs['Position'],n2.inputs[0]); L(m,n2.outputs[0],bu.inputs['Height']); L(m,bu.outputs[0],b.inputs['Normal'])
    # bruma por distancia
    em=N(m,'ShaderNodeEmission'); em.inputs[0].default_value=(.16,.17,.30,1); em.inputs[1].default_value=.8; cd=N(m,'ShaderNodeCameraData'); r2=N(m,'ShaderNodeMapRange'); r2.inputs[1].default_value=18; r2.inputs[2].default_value=140; r2.inputs[4].default_value=.62; L(m,cd.outputs['View Distance'],r2.inputs[0]); ms=N(m,'ShaderNodeMixShader'); L(m,r2.outputs[0],ms.inputs[0]); L(m,b.outputs[0],ms.inputs[1]); L(m,em.outputs[0],ms.inputs[2]); L(m,ms.outputs[0],m.node_tree.nodes['Material Output'].inputs[0]); me.materials.append(m)
    # Aconcagua: lon -70.011 lat -32.653
    n=1024; tx=lambda lo:(lo+180)/360*n; ty=lambda la:(1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*n
    def pos(lo,la): c=(tx(lo)-309)*256/st; r=(ty(la)-604)*256/st; return ((c-nx/2)*res,(ny/2-r)*res)
    ac=pos(-70.011,-32.653); ca=pos(-70.55,-32.83); zc=10.2
    ws=world('qwantani_dusk_2_puresky',.32,2.6); skycam([(0,(.95,.46,.24)),(.15,(.95,.46,.24)),(.24,(.42,.24,.30)),(.42,(.075,.11,.26)),(.75,(.012,.032,.095)),(1,(.006,.018,.06))],1.0)
    d=(V3(ac)-V3(ca)).normalized(); D=V3((d.x,d.y,0)); Rr=V3((d.y,-d.x,0)); O=V3((ca[0],ca[1],zc)); yaw=math.atan2(-d.x,d.y); sun(tuple(Rr*.86+D*.30+V3((0,0,-.34))),4.0,(1,.66,.40),1.2)
    pt=lambda x,y,z:tuple(O+Rr*x+D*y+V3((0,0,z)))
    P=passport('cl',pt(.62,7,-1.9),2.0,True); P0=passport('xx',pt(.62,7,-1.9),2.0,True); F=flag('cl',5.4,7.0,pt(-2.55,11,-3.55),.075,.8,1,yaw)
    key=area(pt(-2.4,1.2,2.6),pt(.6,7,-.6),1.6,330,(1,.94,.87)); ba=area(pt(3.6,9.6,2.2),pt(.6,7,-.5),1.2,420,(.6,.78,1)); fk=area(pt(-1,3,4),pt(0,11,2.4),2.5,300,(1,.93,.86))
    cam=camera(36); B=Bake(); B.add(cam,P,P0,F); t0=W[96][0]-.3; tr=W[106][0]; bg=S().world.node_tree.nodes['Background'].inputs[1]
    for l in(key,ba,fk): B.val(l.data,'energy')
    def upd(t):
        r=ss(t,tr-.42,tr+.42); an=lerp(.34*math.sin((t-t0)*.9-.9),math.pi*2+.10,r)+.16*math.sin((t-tr)*.9)*(t>tr)*cl(t-tr-.3); q=pt(lerp(.05,.62,r),7,lerp(-1.05,-1.9,r)+.05*math.sin(t*1.7)); far=pt(0,-60,-30)
        new=an>math.pi/2; P.location=q if new else far; P0.location=far if new else q; P.rotation_euler=P0.rotation_euler=(0,0,yaw+an); k=lerp(.34,1,r); key.data.energy=330*k; ba.data.energy=420; fk.data.energy=185
        F.location=pt(-2.55,11,-3.55-13*(1-eo(t,tr-.34,tr+.75,3)))
        look(cam,path(t,[(t0-.1,pt(-3.2,-3.6,.9)),(tr-.4,pt(-1.0,-1.3,.2)),(tr+.9,pt(.0,-.4,-.15)),(50.9,pt(.9,-1.1,.05))]),path(t,[(t0-.1,pt(-.6,9,2.2)),(tr-.4,pt(-.1,8,1.0)),(tr+.9,pt(0,7,.55)),(50.9,pt(-.05,7,.62))]),path(t,[(t0,-4.),(tr,0.),(50.9,1.2)]))
    return B,upd
# --------------- S7b ruta Chile→EE. UU.
def s7b(W):
    mp=Map(); maplight(.9); B=Bake(); mp.bake(B,('CHL','USA')); cam=B.add(camera(36)); t0=W[109][0]-.3; t1=W[121][0]+.05
    for c in mp.C: mp.color(c,ICE); mp.set(c,.34,.08,0,1.3)
    mp.color('CHL',(.85,.06,.06)); mp.color('USA',(.75,.85,1))
    a=(*xy(-70.65,-33.45),.03); b=(*xy(-80.2,25.9),.03); o,f=arc(a,b,1.55,(1,.09,.06),3.2,.015,160); av=airplane((0,0,0),.15); av.rotation_mode='QUATERNION'; B.add(av); B.val(o.data,'bevel_factor_end')
    fc=flag('cl',.95,1.5,(a[0]+.14,a[1]-.1,.02),.07,1,0); fu=flag('us',1.5,1.9,(xy(-99,38.5)[0],xy(-97,38.5)[1],.02),.07,1,1); B.add(fu)
    pin=[lathe('pin',[(.05,0),(.055,.01),(.05,.02)],emat('pin',(1,.10,.07),4),48,cap=False) for _ in range(2)]; pin[0].location=a; pin[1].location=b; B.add(*pin); area((a[0]-1,a[1]-3.5,3),(a[0],a[1],.8),1.2,70); area((fu.location.x+1,fu.location.y-4,4),(fu.location.x,fu.location.y,1),1.5,150)
    def upd(t):
        u=cl(.02+.98*ss(t,t0+.15,t1+.15)); o.data.bevel_factor_end=u; p=f(u); d=f(min(1,u+.01))-f(max(0,u-.01)); av.location=p+V3((0,0,.03)); orient(av,d); mp.set('CHL',1,.45,0,5); e=eo(t,t1-.35,t1+.1); mp.set('USA',.34+.66*e,.10+.34*e,math.exp(-max(0,t-t1+.3)*5)*(t>t1-.3)*.3,lerp(1.3,4.5,e)); fu.scale=(max(.001,back(t,t1-.75,t1-.15,1)),)*3
        for i,q in enumerate(pin): s=1+(t*1.3%1)*2.4; q.scale=(s,s,1)
        q=ss(t,t0+.1,t1+.1); look(cam,tuple(V3(lerp((a[0]+1.1,a[1]-3.6,1.9),(b[0]-.55,b[1]-4.1,3.3),q))+V3((0,0,1.1*math.sin(math.pi*q)))),lerp((a[0]+.1,a[1]+.9,.75),(b[0]-.55,b[1]+1.0,.75),q),lerp(3,-3,q))
    return B,upd
# --------------- S7c puerta
def s7c(W):
    M=hall(False); y0=5.0; gl=mat('hoja',(.7,.9,1),.02,trans=1,ior=1.08); ng=mat('mue',(.014,.03,.065),.22,coat=.6); led=emat('led',(.03,.9,.22),2.4); redm=emat('ledr',RED,9); L1=[];B=Bake()
    for s in(-1,1):
        box('mod',(.34,2.0,1.12),(s*.86,y0,.56),ng,.06); box('tp',(.36,2.02,.05),(s*.86,y0,1.14),M['steel'],.02); L1.append(box('lz',(.02,1.9,.035),(s*.685,y0,1.0),led)); L1.append(box('lz',(.2,.012,.5),(s*.86,y0-1.005,.72),led))
        box('pos',(.12,.16,2.5),(s*.98,y0+.1,1.25),ng,.02)
    box('dint',(2.1,.2,.5),(0,y0+.1,2.62),ng,.03); plane('tx',1.95,.418,emat('sgo',(1,1,1),2.0,f'{ART}/sign_open.png'),(0,y0-.005,2.62),(math.pi/2,0,0))
    hj=[]
    for s in(-1,1):
        h=empty('hoja',(s*.69,y0+.1,0)); g=box('g',(.67,.025,1.75),(-s*.335,0,1.15),gl,.008); par(g,h); par(box('gr',(.02,.03,1.75),(-s*.66,0,1.15),emat('bo',(.5,.85,1),3)),h); hj.append((h,s))
    box('deu',(2.1,.2,.40),(0,y0+.1,3.08),ng,.03); plane('eu',1.95,.325,emat('sgu',(1,1,1),1.5,f'{ART}/sign_eeuu.png'),(0,y0-.005,3.08),(math.pi/2,0,0)); fu=flag('us',2.5,4.2,(.75,11.5,0),.06,.9,1); f2=flag('us',2.5,4.2,(-3.1,11.9,0),.06,.9,3)
    area((0,8.5,5.5),(0,12,2.6),2.5,520); area((0,1.5,4.6),(0,5,1),2,240,(.8,.9,1)); box('carte',(5.7,.2,1.15),(0,15,5.6),M['navy'],.03); world('entrance_hall',.2,1.2)
    P=passport('cl',(0,0,0),.34,True); area((.9,1.0,2.6),(0,2.5,1.4),.6,22,(1,.95,.9)); cam=camera(30); cam.data.dof.use_dof=False; B.add(cam,P,*[h for h,_ in hj]); t0=W[121][0]; t1=W[123][0]
    def upd(t):
        op=ss(t,t0+.25,t0+1.15)
        for h,s in hj: h.rotation_euler=(0,0,-s*1.5*op)
        y=lerp(-.9,1.78,ss(t,t0+.3,56.9)*.85+.15*cl((t-t0)/3)); z=lerp(1.35,1.75,ss(t,t0,56)); look(cam,(lerp(.22,0,ss(t,t0,t0+1)),y,z),(0,y+5,lerp(1.62,1.95,ss(t,t0+.4,56.3))))
        P.location=(lerp(.06,.0,cl(t-t0)),y+1.75,z-.50+.012*math.sin(t*2.4)); P.rotation_euler=(-.12,0,.22*math.sin((t-t0)*1.4+.6))
    return B,upd
# --------------- S8 pregunta final
def s8(W):
    fl=mat('suelo',(.006,.014,.032),.13,coat=.6); box('s',(60,60,.2),(0,0,-.1),fl); bk=mat('bk',(.004,.012,.032),.6); world(None,col=(.0026,.0085,.0235))
    for i,x in enumerate((-4.6,-3.2,3.2,4.6)): strip_light((x,7+(i%2),3),(.05,.05,6),(1,.03,.03) if x>0 else (.4,.62,1),2.6)
    gl=lathe('halo',[(2.3,0),(2.35,.03)],emat('ha',(.4,.62,1),2.2),128,cap=False); gl.rotation_euler=(math.pi/2,0,0); gl.location=(0,5.5,2.2)
    d1=lathe('d1',[(.72,0),(.72,.10),(.70,.12)],mat('pd',(.02,.045,.10),.2,coat=.6),80); d1.location=(-.72,0,0); d2=lathe('d2',[(1.02,0),(1.02,.10),(1.0,.12)],bpy.data.materials['pd'],80); d2.location=(.82,.55,0)
    l1=lathe('l1',[(.735,.05),(.737,.065)],emat('r1',(1,.03,.03),11),80,cap=False); l1.location=d1.location; l2=lathe('l2',[(1.035,.05),(1.037,.065)],emat('r2',(.4,.62,1),8),80,cap=False); l2.location=d2.location
    C=passport('cl',(-.72,0,.14),1,True); ring=empty('carro',(.82,.55,.14)); R=[]
    for i,c in enumerate(('mx','br','ar','do','bo')): a=2*math.pi*i/5; p=passport(c,(0,0,0),.82,True); p.parent=ring; R.append((p,a))
    area((-2.6,-4,4.2),(-.5,0,.9),1.6,270,(1,.96,.9)); area((3.2,-3.4,3.6),(.8,.4,.8),1.6,270,(1,.97,.94)); bl_=area((0,4,4.5),(0,.3,.8),2.5,300,(.45,.65,1)); bl_.visible_glossy=False; rl=area((-3.5,2.5,2),(-.7,0,.8),1,60,(1,.3,.25)); rl.visible_glossy=False
    rng=random.Random(2); dust=[]
    dm=emat('polvo',(1,.80,.5),1.3)
    for i in range(70): b=ball('p',rng.uniform(.002,.0048),(rng.uniform(-2.2,2.2),rng.uniform(-2,2.5),rng.uniform(.1,3.6)),dm,6); dust.append((b,rng.random()*6))
    cam=camera(40,None); B=Bake(); B.add(cam,C,ring,*[p for p,_ in R],*[b for b,_ in dust]); base=[b.location.copy() for b,_ in dust]; E1=l1.data.materials[0].node_tree.nodes['E'].inputs[1]; E2=l2.data.materials[0].node_tree.nodes['E'].inputs[1]; B.val(E1,'default_value'); B.val(E2,'default_value'); t0=W[128][0]-.3; tq=W[136][0]; tc=W[139][0]; to=W[146][0]
    def upd(t):
        s1_=ss(t,tc-.1,tc+.4)*(1-ss(t,to-.1,to+.4)); s2_=ss(t,to-.1,to+.4); k=1+.11*s1_; C.scale=(k,)*3; C.rotation_euler=(0,0,.22+.30*math.sin((t-t0)*1.05)-.1); C.location.z=.14+.05*s1_+.012*math.sin(t*2); E1.default_value=2.6+6*s1_; E2.default_value=2.2+6*s2_
        an=-(t-t0)*1.05-.6*s2_; ring.rotation_euler=(0,0,an); ring.scale=(1+.07*s2_,)*3
        for p,a in R: p.location=(.62*math.sin(a),-.62*math.cos(a),0); p.rotation_euler=(0,0,a)
        for (b,ph),q in zip(dust,base): b.location=q+V3((.10*math.sin(t*.5+ph),.08*math.cos(t*.4+ph),.06*(t-t0)+.03*math.sin(t+ph)))
        look(cam,path(t,[(t0-.1,(-1.9,-3.4,1.5)),(tq-.35,(-.55,-3.7,1.15)),(tq+.75,(.05,-6.5,1.75)),(65.3,(.12,-6.0,1.55))]),path(t,[(t0-.1,(-.66,0,1.02)),(tq-.35,(-.62,0,1.0)),(tq+.75,(.05,.2,1.12)),(65.3,(.05,.2,1.10))]),path(t,[(t0,-2.5),(tq+.7,0.),(65.3,1.)]))
    return B,upd
WD=json.load(open(f'{HERE}/words.json'))
END=65.0
# nombre: (función, inicio, fin, mb, exposición)
SC={'s1':(s1,0,7.60),'s2a':(s2a,7.55,9.45),'s2b':(s2b,9.10,15.20),'s3':(s3,15.15,23.0),'s4':(s4,22.95,29.1),'s5':(s5,29.05,39.44),'s6':(s6,40.25,44.25),'s7a':(s7a,44.2,50.65),'s7b':(s7b,50.55,53.35),'s7c':(s7c,53.25,56.4),'s8':(s8,56.3,65.1)}
