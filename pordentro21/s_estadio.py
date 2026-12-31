import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *; import estadio
a=sys.argv[sys.argv.index('--')+1:]; A,HU,OUT=a[:3]; opt=dict(x.split('=') for x in a[3:])
start(A,HU,'qwantani_night_puresky',.20,rot=20,samples=int(opt.get('spp',40)))
estadio.build(); sc=G.sc
met=mat('mastil',(.6,.62,.65),.3,.9); oro=mat('oro',(1.,.62,.16),.16,1.)
def upd_if(o,fn):
    G.upd.append(lambda t:None if o.hide_render else fn(t))
def mast(x,y,h,base=0): 
    p=lathe('mastil',[(0,0),(.16,0),(.09,h),(0,h)],met,20,None,(x,y,base)); q=lathe('bola',[(.17*math.sin(math.pi*k/12),-.17*math.cos(math.pi*k/12)) for k in range(13)],oro,20,None,(x,y,base+h+.15)); return [p,q]
# ---------- Escena 1: tres banderas
F={k:Flag(k,5.6,i) for i,k in enumerate(('CU','PR','RD'))}; Y=30
S1=[]; S1+=mast(-3.9,Y+.25,20.6)+mast(-1.75,Y+1.15,16.2)
L1={'CU':(-3.8,Y,16.0),'PR':(-1.65,Y+.95,11.5),'RD':(-3.8,Y,7.0)}
cen={k:Vector(p)+Vector((2.7,0,1.8)) for k,p in L1.items()}; SOLO=mast(-2.75,Y+.05,15.4)
s1l=[area((-9,Y-13,20),(0,Y,12),1500,4),area((11,Y-12,9),(0,Y,12),450,6,(.9,.95,1)),area((0,Y+10,22),(0,Y,12),2600,5,(1,.9,.75))]
def set1():
    for k in F: F[k].ob.location=L1[k]; F[k].ob.scale=(1,1,1)
    F['CU'].ag=(1.35,3.2); F['PR'].ag=(3.5,5.3); F['RD'].ag=(6.0,8.3)
for f in F.values(): G.upd.append(lambda t,f=f:None if f.ob.hide_render else f.update(t))
def lab1(): return {'n_'+k:cen[k]+Vector((.1,-.3,-2.30)) for k in F}
def s1(t):
    use('1'); set1()
    if 1.35<=t<8.4:
        k='CU' if t<3.35 else 'PR' if t<5.5 else 'RD'; t0,t1,sg={'CU':(1.35,3.35,-1),'PR':(3.35,5.5,1),'RD':(5.5,8.4,-1)}[k]; q=ss(t0-.4,t1+.4,t)
        for x in F: F[x].ob.hide_render=x!=k
        show(S1,False); show(SOLO,True); F[k].ob.location=(-2.7,Y,11.2)
        cam((sg*lerp(6.5,3.2,q),lerp(18.6,20.2,q),lerp(8.9,11.5,q)),(-.05,Y,lerp(12.6,12.3,q)),30,focus=(0,Y,12.5),fstop=1.1,roll=sg*lerp(3,0,q)); return {'n_'+k:Vector((-.15,Y-.3,10.45))}
    for x in F: F[x].ob.hide_render=False
    show(S1,True); show(SOLO,False)
    if t<1.35: k=t/1.35; cam((lerp(1.0,.15,k),lerp(14.5,15.1,k),lerp(11.9,12.7,k)),(.05,Y,14.05),30,focus=(0,Y,12),fstop=1.2,roll=lerp(1.5,0,k))
    else: k=ss(8.4,9.9,t); d=ss(9.15,9.8,t); cam((lerp(-3.4,1.3,k)+3.2*d,lerp(15.9,14.4,k)+7*d,lerp(9.0,13.0,k)+1.0*d),(.05+1.5*d,Y,lerp(14.1,14.15,k)-.6*d),30,focus=(0,Y,12),fstop=1.2,roll=lerp(-4,2,k))
    return lab1()
# ---------- Escena 2: la bola
BP=Vector((0,16,8)); ball,bo=baseball(1); ball.location=BP
me=bo.data
def split():
    b=bmesh.new(); b.from_mesh(me); uv=b.loops.layers.uv.active; seen=set(); isl=[]
    for f in b.faces:
        if f.index in seen: continue
        st=[f]; seen.add(f.index); I=[]
        while st:
            g=st.pop(); I.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        ok=all(any((l1[uv].uv-l2[uv].uv).length<1e-4 for l2 in h.loops if l2.vert==v for l1 in g.loops if l1.vert==v) for v in e.verts)
                        if ok: seen.add(h.index); st.append(h)
        isl.append(I)
    b.free(); return isl
isl=split(); print('islas cuero',[len(i) for i in isl])
side={}
for I in isl:
    u=np.mean([me.uv_layers.active.data[l].uv[0] for i in I for l in me.polygons[i].loop_indices]); 
    for i in I: side[i]=0 if u<.513 else 1
cent=[Vector(np.sum([np.array(me.polygons[i].center)*me.polygons[i].area for i in side if side[i]==s],0)) for s in (0,1)]
print('centros',cent,[sum(1 for i in side if side[i]==s) for s in (0,1)])
ax=(cent[0]-cent[1]).normalized(); RQ=ax.rotation_difference(Vector((0,0,1)))
core=link(bpy.data.objects.new('bola_abierta',None)); core.location=BP
cue_in=mat('cuero_int',(.62,.55,.45),.8); PAN=[]
for s in (0,1):
    d=me.copy(); b=bmesh.new(); b.from_mesh(d); b.faces.ensure_lookup_table(); bmesh.ops.delete(b,geom=[f for f in b.faces if side[f.index]!=s],context='FACES'); d=bpy.data.meshes.new('cuero'); b.transform(RQ.to_matrix().to_4x4()@Matrix.Scale(1/.0375,4)); b.to_mesh(d); d.materials.append(me.materials[0]); d.materials.append(cue_in); d.update(); o=link(bpy.data.objects.new('cuero',d),core)
    mo=o.modifiers.new('s','SOLIDIFY'); mo.thickness=.06; mo.offset=-1; mo.material_offset=1; mo.material_offset_rim=1; PAN.append(o)
hil=mat('hilo',(.78,.74,.66),.85,noisec=30); hil2=mat('hilo2',(.62,.60,.58),.9,noisec=20); gom=mat('goma',(.42,.045,.035),.45,noisec=9); cor=mat('corcho',(.55,.33,.16),.9,noisec=22); gneg=mat('gomaneg',(.03,.03,.03),.5)
def cap_(ro,ri,m,sg):
    pr=[(ro*math.sin(D(a)),ro*math.cos(D(a))) for a in np.linspace(0,90,26)]+[(ri*math.sin(D(a)),ri*math.cos(D(a))) for a in np.linspace(90,0,20)]; o=lathe('capa',pr,m,72,core); o.scale=(1,1,sg); return o
r=random.Random(3); YA=[];GO=[]
for sg in (1,-1):
    e=link(bpy.data.objects.new('hilo',None),core); q=cap_(.90,.50,hil2,1); q.parent=e; v=[];f=[]
    for k in range(150):
        an=r.uniform(0,6.28); be=D(r.uniform(4,176)); av=Vector((math.cos(an),math.sin(an),0)); bv=Vector((-math.sin(an),math.cos(an),0))*math.cos(be)+Vector((0,0,math.sin(be))); R=.905+r.uniform(0,.025); N=36; nn=av.cross(bv)
        for i in range(N+1):
            p=(av*math.cos(math.pi*i/N)+bv*math.sin(math.pi*i/N)); 
            for (c1,c2) in ((-.011,-.008),(0,.013),(.011,-.008)): v.append(p*(R+c2)+nn*c1)
            if i<N:
                b_=len(v)-3
                for j in range(3): f.append((b_+j,b_+(j+1)%3,b_+3+(j+1)%3,b_+3+j))
    o=mesh('hebras',v,f,hil,None,True); o.parent=e; e.scale=(1,1,sg)
    for k in range(5): 
        z=lathe('anillo',[(.54+.075*k,-.004),(.575+.075*k,.006),(.60+.075*k,-.004)],hil,64,e); 
    YA.append(e); GO.append(cap_(.49,.32,gom,sg))
COR=lathe('corcho',[(.31*math.sin(math.pi*k/24),-.31*math.cos(math.pi*k/24)) for k in range(25)],cor,48,core)
# hilo que recorre el estadio
hp=[]
for i in range(260):
    k=i/259; a=k*15; R=.9+k*24; hp.append(BP+Vector((R*math.sin(a)*.9,.4+min(1,k*4)*6+k*46+R*.35*math.cos(a),1.3+1.2*math.sin(a*1.7+1)*min(1,k*5)+k*7)))
hc=bpy.data.curves.new('hilo_l','CURVE'); hc.dimensions='3D'; sp=hc.splines.new('POLY'); sp.points.add(len(hp)-1); [setattr(sp.points[i],'co',(*p,1)) for i,p in enumerate(hp)]; hc.bevel_depth=.042; hc.bevel_resolution=2; hc.materials.append(hil); HL=link(bpy.data.objects.new('hilo_l',hc))
s2l=[area(BP+Vector((-5,-6,5)),BP,900,3),area(BP+Vector((6,-3,-1)),BP,420,3,(.8,.9,1)),area(BP+Vector((0,6,5)),BP,800,2.5,(1,.85,.6))]
EXP=[3.0,1.85,.95]
def pieces(k):
    # k: 0 cerrada, 1 abierta (con escalonado por capas)
    a,b,c=[ss(x,x+.6,k) for x in (0,.18,.36)]
    for s,(p,sg) in enumerate(zip(PAN,(1,-1))): p.location=(0,0,sg*EXP[0]*a); p.rotation_euler=(sg*.25*a,0,sg*.5*a)
    for e,g,sg in zip(YA,GO,(1,-1)): e.location=(0,0,sg*EXP[1]*b); g.location=(0,0,sg*EXP[2]*c); e.rotation_euler=(sg*-.28*b,0,sg*1.2*b); g.rotation_euler=(sg*-.28*c,0,0)
    COR.scale=(1+.25*c,)*3
def s2a(t):
    use('2'); k=ss(9.75,11.0,t); far=(1-k)**2; p=BP+Vector((1.6*far,17*far,1.6*far)); show([core],False); show([ball],True); HL.hide_render=True; ball.location=p; ball.rotation_mode='XYZ'; ball.rotation_euler=(t*9*(1-k)+.4,.3+(1-k)*5,.9+.25*(t-11))
    cam(BP+Vector((.5-.3*k,-5.6,-.2)),BP+Vector((0,0,.15)),30,focus=5.4,fstop=.25)
def s2b(t):
    use('2'); show([core],True); show([ball],False); ball.rotation_mode='XYZ'; k=ss(11.3,12.45,t); pieces(k); core.rotation_euler=(.12*k,.05,.5+.35*(t-11.3)); HL.hide_render=t<12.75; hc.bevel_factor_end=max(.001,ss(12.7,14.6,t)); 
    cam(BP+Vector((1.6*math.sin((t-11.3)*.45)+.25*k,-5.4-5.2*k,.3*k)),BP+Vector((.55*k,0,.15+.5*k)),30,focus=5.5+5.0*k,fstop=.35)
    M=core.matrix_basis; R=core.rotation_euler.to_matrix(); P=lambda x,y,z:BP+R@Vector((0,0,z))+Vector((x,-.5,0))
    return {'CORCHO':P(.36,0,0),'GOMA':P(.45,0,EXP[2]*k+.1),'HILO':P(.85,0,EXP[1]*k+.3),'CUERO':P(.8,0,EXP[0]*k+.55)}
def s2c(t):
    use('2'); show([core],True); show([ball],False); pieces(1); core.rotation_euler=(.12,.05,.5+.35*(t-11.3)); HL.hide_render=False; hc.bevel_factor_end=1
    k=ss(14.35,16.4,t); c=BP+Vector((0,0,3.35)); cam(c+Vector((1.9-1.9*k,-3.3+.5*k,.75-.2*k)),c+Vector((.1,-.2,.15)),36,focus=2.75,fstop=.7,roll=-6+10*k); return {'CUERO':c+Vector((.1,-.7,.35))}
def s2e(t):
    use('2'); k=1-ss(18.0,18.42,t)**2; j=t>=18.42; show([core],not j); show([ball],j); pieces(k); core.rotation_euler=(.12*k,.05,1.2); HL.hide_render=t>18.2; hc.bevel_factor_end=max(.001,1-ss(17.9,18.2,t)); q=max(0,t-18.42); s=1/.0375; w=.16*math.exp(-q*9)*math.cos(q*42); ball.location=BP; ball.scale=(s*(1+w),s*(1+w),s*(1-w)); ball.rotation_euler=(.4+q,.3,.9+q*2.5)
    z=.06*math.exp(-q*8)*math.sin(q*70) if j else 0; cam(BP+Vector((-1.0+z,-9.4+3.4*ss(18.0,18.5,t)-2.0*q,.3+z)),BP+Vector((0,0,lerp(1.35,.4,ss(18.0,18.45,t)))),30,focus=7,fstop=.35)
# ---------- marcador
SB=link(bpy.data.objects.new('marcador',None)); SB.location=(0,108,9.6); pan=mat('panel',(.008,.03,.02),.9); mar=mat('marco',(.45,.47,.5),.3,.9); led=mat('led',(1,.72,.16),emit=5); ledb=mat('ledb',(1,.96,.88),emit=3.2)
box('p',(0,0,0),(11.6,.8,11.4),pan,.08,SB); 
for z in (-5.7,5.7): box('m',(0,-.1,z),(12.2,1.1,.4),mar,.08,SB)
for x in (-5.9,5.9): box('m',(x,-.1,0),(.4,1.1,11.8),mar,.08,SB)
for x in (-4,4): box('pata',(x,.3,-9),(.6,.6,8),mar,.05,SB)
text('2026',(0,-.45,3.95),2.3,led,parent=SB)
box('l',(0,-.42,2.35),(10.8,.05,.07),mar,0,SB); box('l',(0,-.42,-1.65),(10.8,.05,.07),mar,0,SB)
DIG={}
for k,z,nm in (('PR',.35,('PUERTO','RICO')),('CU',-3.65,('CUBA',))):
    fl=mesh('bm',[(-5.3,-.45,z-.62),(-3.4,-.45,z-.62),(-3.4,-.45,z+.65),(-5.3,-.45,z+.65)],[(0,1,2,3)],F[k].m,[(0,0),(1,0),(1,1),(0,1)]); fl.parent=SB
    for i,w in enumerate(nm): text(w,(-3.1,-.45,z+(.58-i*1.16 if len(nm)>1 else 0)),1.12,ledb,al='LEFT',parent=SB)
    for v in ('-',{'PR':'4','CU':'1'}[k]): DIG[k,v]=text(v,(4.15,-.45,z),3.0,led,parent=SB)
sbl=[area((-6,96,15),(0,108,10),900,5),area((7,97,3),(0,108,9),500,4)]
def s3e(t):
    use('3e'); a=t>=29.6; b=t>=30.1
    for k,on,v in (('PR',a,'4'),('CU',b,'1')): DIG[k,'-'].hide_render=on; DIG[k,v].hide_render=not on; tt=29.6 if k=='PR' else 30.1; DIG[k,v].scale=(1+.45*math.exp(-max(0,t-tt)*9),)*3
    k=ss(27.0,30.8,t); cam((lerp(-5.5,2.2,k),lerp(80,89.5,k),lerp(3.2,8.0,k)),(0,108,lerp(10.4,10.6,k)),30,focus=(0,108,9),fstop=2,roll=lerp(-3,1,k))
# ---------- pupitre
desk,_=ph('SchoolDesk_01',loc=(0,18.44,.25),s=1.35); CAPS=hum(['J0_std0']); 
def solo_gorra(col,nm):
    o=CAPS['J0_std0'].copy(); o.data=o.data.copy(); b=bmesh.new(); b.from_mesh(o.data); gi=[m.name for m in o.data.materials].index('gorra'); bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index!=gi],context='FACES'); c=sum((v.co for v in b.verts),Vector())/len(b.verts); zz=min(v.co.z for v in b.verts); bmesh.ops.translate(b,verts=b.verts,vec=(-c.x,-c.y,-zz)); b.to_mesh(o.data); o.data.materials.clear(); o.data.materials.append(mat(nm,col,.8,noisec=60)); 
    for p in o.data.polygons: p.material_index=0
    return link(o)
cap1=solo_gorra((.62,.03,.03),'gorra_roja'); cap1.scale=(1.5,)*3
dust=[]
for i in range(26):
    o=lathe('polvo',[(math.sin(math.pi*k/8),-math.cos(math.pi*k/8)) for k in range(9)],suave(mat('polvo',(.55,.33,.2),1,alpha=.10),.17),12); o.visible_shadow=False; dust.append(o)
s3l=[area((-3,13,4),(0,18.4,1),420,2.5),area((4,20,3),(0,18.4,1),260,2,(1,.8,.55)),area((0,24,5),(0,18.4,1),350,2,(.8,.9,1))]
def puff(c,t0,t,s=1):
    q=t-t0
    for i,o in enumerate(dust):
        o.hide_render=not(0<=q<1.4); a=i*2.4; R=(.35+1.5*(1-math.exp(-max(q,0)*3))*(.6+.4*math.sin(i*5)))*s; o.location=Vector(c)+Vector((math.cos(a)*R,math.sin(a)*R,.1+.35*max(q,0)*(.5+.5*math.sin(i*3)))); o.scale=(max(.001,(.16+.45*max(q,0))*(1-ss(.5,1.4,q))*s),)*3
def s3f(t):
    use('3f'); q=t-30.75; T0=.62; h=14*(1-(q/T0)**2) if q<T0 else .55*abs(math.sin((q-T0)*9))*math.exp(-(q-T0)*5); desk.location=(0,18.44,.25+max(0,h)); w=math.exp(-max(0,q-T0)*4); desk.rotation_euler=(.10*w*math.sin(q*17),.12*w*math.sin(q*14+1),D(200)+.0*q)
    g=t-31.45; hg=5*(1-(g/.55)) if g<.55 else .18*abs(math.sin((g-.55)*10))*math.exp(-(g-.55)*6); top=.25+.878*1.35; cap1.location=(.02,18.35,top+max(0,hg)+max(0,h)); cap1.rotation_euler=(0,.5*math.sin(g*8)*math.exp(-max(0,g-.3)*4),D(52)+(5*max(0,.55-g))); puff((0,18.44,.2),30.75+T0,t)
    k=ss(30.7,33.1,t); sh=.05*math.exp(-max(0,q-T0)*7)*math.sin(q*60) if q>T0 else 0; cam((lerp(2.6,.9,k),lerp(13.6,15.3,k),lerp(1.0,1.75,k)+sh),(0,18.44,lerp(1.5,.95,k)+sh),32,focus=(0,18.2,1.1),fstop=1.6)
# ---------- PR: público rubio
HH=hum([f'F{k}_hi' for k in range(6)]); rs=np.random.RandomState(5); P=[]
for k in range(17):
    for x in np.arange(-13,13,.72): 
        a=D(90)+(x+rs.uniform(-.1,.1))/(estadio.R0+.6+k*.92); P.append((*estadio.ring(a,estadio.R0+.6+(k+.45)*.92),3+k*.52))
P=np.array(P); n=len(P); BL=Crowd('rubios',HH.values(),P,np.zeros(n)+rs.uniform(-.3,.3,n),np.array([(.80,.80,.78),(.62,.03,.04),(.03,.12,.5),(.80,.80,.78)])[rs.randint(0,4,n)],np.array([(1.,.74,.30),(1.,.82,.42),(.95,.64,.22)])[rs.randint(0,3,n)]); cb=rs.randint(0,6,n); pb=rs.rand(n)*8; sb=rs.uniform(11,15,n)
def upb(t):
    if BL.ob.hide_render: return
    q=pb+sb*t; BL.set(idx=cb*8+(np.floor(q).astype(int)%8),pos=P+np.stack([0*q,0*q,.16*np.abs(np.sin(q*math.pi/8))],-1))
G.upd.append(upb); CF=estadio.confetti(900,0,119,20,16,3,15,[(.8,.8,.78),(.7,.03,.04),(.04,.15,.6),(.95,.7,.15)])
s4l=[area((-7,111,13),(0,124,7),1500,4,(1,.9,.72)),area((9,112,7),(0,124,7),260,4,(.7,.82,1))]
pub=bpy.data.objects['publico']; pub_n=None
def s4b(t):
    use('4b'); k=(t-35.25)/3.0; F['PR'].ob.location=(-1.5,124.6,7.85); F['PR'].ob.scale=(.5,)*3; F['PR'].ag=None
    cam((lerp(-2.6,1.8,k),lerp(116.2,117.0,k),lerp(5.3,5.9,k)),(lerp(-1.0,.7,k),124,lerp(6.5,7.0,k)),30,focus=6.6,fstop=1.6,roll=2*math.sin(t*3))
s4bm=mast(-1.57,124.65,4.6,5.8)
# ---------- trofeo en pedestal
ped=lathe('pedestal',[(0,0),(.62,0),(.62,.08),(.5,.14),(.46,.95),(.58,1.02),(.58,1.1),(0,1.1)],mat('marmol',(.75,.74,.72),.25,noisec=2.5),64,None,(0,18.44,.25)); TR=trophy((0,18.44,1.35),1.05)
s4t=[spot((-2.5,15,6),(0,18.4,1.6),1500,.4,38,(1,.92,.8)),area((2.5,16,2),(0,18.4,1.6),110,1.5,(.8,.9,1)),area((0,22,4),(0,18.4,1.6),300,2,(1,.8,.5))]; s5l=[area((-3.5,20.5,7.5),(-.2,25,4.6),700,3)]
def s4d(t):
    use('4d'); q=t-41.75; s=1.05*(1 if q<0 else max(.0001,1+.25*math.sin(min(q/.1,1)*math.pi/2)-1.25*ss(.08,.32,q))); TR.scale=(s,)*3; TR.location=(0,18.44,1.35+max(0,q)*1.5); TR.rotation_euler=(0,0,t*1.6); [setattr(n.inputs[1],'default_value',.042) for n in bpy.data.materials['polvo'].node_tree.nodes if n.type=='MATH' and n.operation=='MULTIPLY']; bpy.data.materials['polvo'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.95,.86,.66,1); puff((0,18.3,1.55),42.0,t,.6)
    k=ss(40.4,42.9,t); cam((lerp(-1.9,1.1,k),lerp(14.9,14.5,k),lerp(1.3,2.5,k)),(0,18.44,lerp(1.85,1.75,k)),34,focus=(0,18.2,1.8),fstop=1.2)
def s5d(t):
    use('5d'); TR.scale=(1.05,)*3; TR.location=(0,18.44,1.35); TR.rotation_euler=(0,0,t*.7); F['RD'].ob.location=(-2.4,25.0,3.2); F['RD'].ob.scale=(.85,)*3; F['RD'].ag=None
    show([F['RD'].ob]+s5dm,t>=57.9)
    if t<57.9: k=ss(55.7,57.9,t); cam((lerp(1.6,.6,k),lerp(16.9,15.2,k),lerp(2.7,2.1,k)),(0,18.44,lerp(2.25,2.0,k)),36,focus=(0,18.2,2.1),fstop=1.0,roll=lerp(5,0,k))
    else: k=ss(57.9,60.2,t); cam((lerp(-1.4,.5,k),lerp(14.2,13.4,k),lerp(1.0,1.7,k)),(0,18.44,lerp(2.1,2.3,k)),32,focus=(0,18.2,2.0),fstop=1.2)
s5dm=mast(-2.48,25.05,6.9)
# ---------- maleta con tambora
gate=[]; YG=estadio.C0.y+estadio.R0
dkm=mat('oscuro',(.006,.006,.008),.9); wm=mat('luz_salida',(1,.72,.4),emit=6); mr=mat('marco_s',(.55,.55,.55),.5,noisec=2)
gate+=[box('hueco',(0,YG+.2,1.3),(2.6,1.2,2.6),dkm),box('j1',(-1.45,YG-.2,1.4),(.3,.7,2.8),mr,.03),box('j2',(1.45,YG-.2,1.4),(.3,.7,2.8),mr,.03),box('d',(0,YG-.2,2.95),(3.2,.7,.35),mr,.03),box('let',(0,YG-.6,3.55),(2.9,.16,.8),mat('let',(.01,.16,.06),.4),.04),text('SALIDA',(0,YG-.7,3.55),.52,mat('ltx',(.9,1,.9),emit=4))]
gl=[area((0,YG-.9,2.7),(0,YG-3,0),90,1.6,(1,.75,.45)),area((-3,YG-9,3.6),(0,YG-5,.4),260,2),area((3,YG-3.5,3),(0,YG-6,.4),200,2,(.8,.9,1))]
SU=link(bpy.data.objects.new('maleta',None)); S=1.55; e1,p1=ph('vintage_suitcase',['vintage_suitcase_01_bottom']); e2,p2=ph('vintage_suitcase',['vintage_suitcase_01_top','vintage_suitcase_01_handle','vintage_suitcase_01_clasp']);
HG=link(bpy.data.objects.new('bisagra',None),SU)
for e in (e1,e2): e.scale=(S,)*3
xs=[ (o.matrix_world@Vector(c)) for o in p1 for c in o.bound_box]; bb=lambda o:[Vector(c) for c in o.bound_box]
B0=[p1[0].matrix_basis@v.co for v in p1[0].data.vertices]; mn=Vector([min(c[i] for c in B0) for i in range(3)]); mx=Vector([max(c[i] for c in B0) for i in range(3)]); lx=ly=lz=0; print('maleta',mn,mx,p1[0].location,[(o.name,o.location[:]) for o in p2])
off=Vector((lx+(mn.x+mx.x)/2,ly+mn.y,lz+mn.z)); e1.parent=SU; e1.location=-off*S+Vector((0,0,.16)); hx=(mx.x-mn.x)/2*S
HG.location=(-hx,0,.16); e2.parent=HG; e2.location=-off*S+Vector((hx,0,0))
blk=mat('goma_n',(.02,.02,.02),.6); WH=[]
for sx in (-1,1):
    for y in (-.10,.14): 
        w=lathe('rueda',[(0,-.03),(.05,-.03),(.075,-.022),(.075,.022),(.05,.03),(0,.03)],blk,24,SU,(sx*hx*.8,y,.075)); w.rotation_euler=(0,D(90),0); w.rotation_mode='XYZ'; WH.append(w); box('hor',(sx*hx*.8,y,.14),(.09,.08,.05),met,.01,SU)
HD=link(bpy.data.objects.new('asa',None),SU); ax_=[tube('a',[(sx*.2,0,0),(sx*.2,0,.62)],.014,met,10,HD) for sx in (-1,1)]; tube('a',[(-.23,0,.62),(.23,0,.62)],.026,blk,12,HD); HD.location=(0,.05,.95)
TA=link(bpy.data.objects.new('tambora',None),SU); mad=mat('madera_t',(.42,.10,.04),.35,coat=.5,noisec=5); cue=mat('parche',(.80,.68,.48),.6,noisec=6); cu=mat('cuerda',(.85,.8,.68),.9)
lathe('casco',[(.21,-.3),(.235,-.15),(.245,0),(.235,.15),(.21,.3)],mad,48,TA)
for z in (-1,1): 
    lathe('par',[(0,z*.325),(.215,z*.32),(.225,z*.30),(.222,z*.26)],cue,48,TA); tube('aro',[(.236*math.cos(a),.236*math.sin(a),z*.255) for a in np.linspace(0,2*math.pi,49)],.016,mat('aro',(.6,.42,.2),.5),8,TA)
for k in range(12): a,b=k*math.pi/6,(k+.5)*math.pi/6; tube('c',[(.243*math.cos(a),.243*math.sin(a),-.25),(.258*math.cos((a+b)/2),.258*math.sin((a+b)/2),0),(.243*math.cos(b),.243*math.sin(b),.25)],.007,cu,6,TA); a2=(k+1)*math.pi/6; tube('c',[(.243*math.cos(b),.243*math.sin(b),.25),(.258*math.cos((a2+b)/2),.258*math.sin((a2+b)/2),0),(.243*math.cos(a2),.243*math.sin(a2),-.25)],.007,cu,6,TA)
# calcomanía de viaje: banderita RD en la maleta
def suit(t):
    c=ss(64.45,65.05,t); op=lerp(1,0,c)+(.06*math.sin(t*9)*(1-c)); HG.rotation_euler=(0,0,-D(122)*max(0,op)); g_=ss(64.38,64.8,t); TA.location=(lerp(.05,0,g_),lerp(-.10,.02,g_),lerp(.66,.58,g_)); s=lerp(1.08,.62,g_); TA.scale=(s,)*3; TA.rotation_euler=(D(lerp(8,0,g_)),D(lerp(17,0,g_)),.4+.05*math.sin(t*6)); 
    q=max(0,t-65.35); d=1.1*q*q*1.15; h=.10*math.sin(min(1,max(0,(t-64.98)/.2))*math.pi); SU.location=(0,YG-7.6+d,h); wob=.03*math.sin(t*26)*(q>0); SU.rotation_euler=(-.10*ss(0,.4,q),wob,D(180)*0+.05*math.sin(q*5)); 
    for w in WH: w.rotation_euler=(-d/.075,D(90),0) if False else (0,D(90),0)
    HD.location=(0,.05,.45+.5*ss(65.0,65.3,t)); return d
rdj=[]
J=hum(['J0_std','J1_std','J2_std'])
for i,(x,y,k,rz) in enumerate(((2.5,YG-2.6,'J1_std3',-.5),(3.3,YG-4.4,'J2_std0',-.9))): rdj.append(person(J[k],(x,y,0),rz,(.03,.08,.4) if i%2 else (.8,.8,.8),gorra=(.55,.03,.04) if i%2 else (.03,.07,.35)))
def s5e(t):
    use('5e'); suit(t); F['RD'].ob.location=(-3.75,YG-1.4,.95); F['RD'].ob.scale=(.36,)*3
    if t<62.3: k=ss(60.1,62.3,t); cam((lerp(2.2,1.2,k),lerp(YG-13.2,YG-11.6,k),lerp(1.5,1.3,k)),(0,YG-6,lerp(1.9,1.5,k)),30,focus=(0,YG-7.5,1),fstop=1.8)
    elif t<64.4: k=ss(62.3,64.4,t); cam((lerp(1.5,.5,k),lerp(YG-10.9,YG-10.3,k),lerp(1.75,1.35,k)),(-.12,YG-7.5,.72),34,focus=(0,YG-7.5,.9),fstop=1.2)
    else: k=ss(64.4,67.1,t); d=1.265*max(0,t-65.35)**2; cam((lerp(.9,.35,k),YG-10.9+.45*d,lerp(1.0,1.5,k)),(0,YG-7.2+.8*d,lerp(1.1,1.35,k)),32,focus=max(2,3.4+.55*d),fstop=1.8)
s5em=mast(-3.83,YG-1.35,2.4)
# ---------- final
W6=3.55; Y6=30; S6=mast(-5.85,Y6+.1,17.2)+mast(-1.88,Y6+.1,17.2)+mast(2.09,Y6+.1,17.2)
def set6():
    for i,k in enumerate(F): F[k].ob.location=(-5.78+3.97*i,Y6,14.6); F[k].ob.scale=(W6/5.6,)*3; F[k].ag=None
s6l=[area((-8,Y6-11,18),(0,Y6,15),1300,5),area((9,Y6-10,12),(0,Y6,15),600,5),area((0,Y6+9,19),(0,Y6,15),1500,4,(1,.9,.75)),area((-3,16,15),(0,22,11),500,2.5),area((3.5,25,13),(0,22,11),500,2,(1,.8,.5))]
def s6(t):
    use('6'); set6(); show([ball],True); ball.scale=(1.35/.0375,)*3; ball.location=(0,22,10.78+.12*math.sin(t*2)); ball.rotation_euler=(.35,.2,t*2.1)
    if t<71.45: k=ss(69.3,71.45,t); c=(lerp(-3.6,0,k),lerp(9.0,10.2,k),lerp(9.4,10.6,k)); q=(0,Y6,lerp(13.6,12.6,k)); r=lerp(-3,0,k)
    else: k=(t-71.45)/8.05; c=(1.5*math.sin(k*5.5),10.2-1.0*math.sin(k*math.pi),10.6+.5*math.sin(k*4)); q=(0.15*math.sin(k*5.5),Y6,12.6); r=.7*math.sin(k*6)
    cam(c,q,33,focus=(0,25,11),fstop=1.6,roll=r); return {'n_'+k:F[k].ob.location+Vector((W6/2-.05,0,-.55)) for k in F}
# ---------- visibilidad
GR={'1':[f.ob for f in F.values()]+S1+SOLO+s1l,'2':[ball,core,HL]+s2l,'3e':[SB]+sbl,'3f':[desk,cap1]+dust+s3l,'4b':[F['PR'].ob,BL.ob]+s4bm+CF+s4l,'4d':[ped,TR]+dust+s4t,'5d':[ped,TR,F['RD'].ob]+s5dm+s4t+s5l,'5e':gate+gl+[SU,F['RD'].ob]+s5em+rdj,'6':[f.ob for f in F.values()]+S6+s6l+[ball]+CF}
ALL=[]; [ALL.append(o) for v in GR.values() for o in v if o not in ALL]; cur=[None]
pmod=pub.modifiers['gn']
def use(k):
    if cur[0]==k: return
    cur[0]=k; show(ALL,False); show(GR[k],True)
    pub.hide_render=False
def wrap(fn,k):
    def f(t): return fn(t)
    return f
SH=[('1',0,9.75,s1),('2a',9.75,11.29,s2a),('2b',11.29,14.375,s2b),('2c',14.375,16.375,s2c),('2e',18.0,18.75,s2e),('3e',27.0,30.708,s3e),('3f',30.708,33.083,s3f),('4b',35.208,38.25,s4b),('4d',40.458,42.875,s4d),('5d',55.708,60.125,s5d),('5e',60.125,67.083,s5e),('6',69.333,79.5,s6)]
# la visibilidad debe fijarse antes de actualizar banderas/público
KEY={'1':'1','2a':'2','2b':'2','2c':'2','2e':'2'}
_up=list(G.upd); curk=['']
def pre(t):
    for nm,t0,t1,_ in SH:
        if t0-.001<=t<t1-.001: use(KEY.get(nm,nm)); set1() if nm=='1' else None; break
G.upd.insert(0,pre)
if 'rubios' and True:
    # en la toma 4b el público común de esa zona se aparta para dejar a los rubios
    a_=np.empty(len(pub.data.vertices)*3,np.float32)
    def hidez(t):
        if cur[0]!='4b': return
        m=pub.data; m.vertices.foreach_get('co',a_); q=a_.reshape(-1,3); k=(np.abs(q[:,0])<13.6)&(q[:,1]>118); q[k,2]-=200; m.vertices.foreach_set('co',q.ravel()); m.update()
    G.upd.append(hidez)
if opt.get('shots'): SH=[s for s in SH if s[0] in opt['shots'].split(',')]
if opt.get('save'): bpy.ops.wm.save_as_mainfile(filepath=opt['save'])
fr=[int(x) for x in opt['f'].split(',')] if 'f' in opt else None
render(SH,OUT,fr,int(opt.get('step',1)),int(opt.get('pct',100)))
