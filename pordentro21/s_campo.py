import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *; import estadio
a=sys.argv[sys.argv.index('--')+1:]; A,HU,OUT=a[:3]; opt=dict(x.split('=') for x in a[3:])
start(A,HU,'kloofendal_48d_partly_cloudy_puresky',.75,rot=100,samples=int(opt.get('spp',40)))
SUN=sun((48,8,-52),4.2)
HZ=((.42,.58,.78),120,1700,.50)
gr=mat('pasto',tex='leafy_grass',scale=.35,tint=(.62,1.0,.42),sat=1.1); di=mat('tierra',tex='red_dirt_mud_01',scale=.28,tint=(1.55,1.05,.78)); mo=mat('monte',(.028,.085,.014),.95,noisec=.05,haze=HZ); 
def base_h(x,y): return -.03+.35*fbm(x+500,y+500,.03,3,2)*np.clip((np.hypot(x,y-28)-52)/30,0,1)
grid('pasto',-170,170,-60,190,150,120,base_h,gr,1.)
# terreno de tierra irregular
v=[(0,28,.02)];uv=[(0,28)];rr=np.random.RandomState(1); n=120
for i in range(n): a_=2*math.pi*i/n; R=47+3*math.sin(a_*5+1)+2*math.sin(a_*9)+rr.uniform(-.8,.8); v.append((R*math.cos(a_),28+R*math.sin(a_),.02)); uv.append(v[-1][:2])
mesh('tierra',v,[(0,1+i,1+(i+1)%n) for i in range(n)],di,uv)
wh=mat('cal',(.82,.81,.77),.9)
for sg in (-1,1): box('linea',(sg*24,24,.032),(.12,68,.01),wh,rot=(0,0,-sg*D(45)))
for x,y in ((19.4,19.4),(-19.4,19.4),(0,38.8),(0,0)): box('base',(x,y,.06),(.42,.42,.09),wh,.02)
lathe('monticulo',[(2.7,0),(1.9,.12),(.9,.25),(0,.26)],di,40,None,(0,18.44,.02))
# montañas verdes
def mh(x,y): d=np.clip((y-150)/420,0,1); r=fbm(x+2000,y+700,.0052,6,11); r=np.sqrt((r-.5)**2+.0016); r=1-np.clip(2.6*r,0,1); return -3+d**.8*(35+185*r**1.3)*(.75+.35*np.sin(x*.004+1))
grid('montes',-1100,1100,140,1250,260,150,mh,mo,.02)
def mh2(x,y): d=np.clip((y-105)/110,0,1); return -2+34*d*fbm(x+300,y+80,.012,4,5)**1.2
grid('lomas',-420,420,100,300,120,60,mh2,mat('loma',(.07,.16,.03),.95,noisec=.12,haze=HZ),.02)
# árboles instanciados en las lomas
bl=[]
for k in range(4):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3 if k<4 else 2,radius=1); 
    for q in b.verts: q.co*=1+.55*noise.noise(q.co*1.7+Vector((k*9,0,0)))+.25*noise.noise(q.co*4.5+Vector((k*9,3,0))); q.co.z=q.co.z*.8+.7
    m_=bpy.data.meshes.new(f'arbol{k}'); b.to_mesh(m_); m_.polygons.foreach_set('use_smooth',[True]*len(m_.polygons)); m_.materials.append(mat('copa',(.045,.115,.02),.9,noisec=2.2,haze=HZ)); bl.append(bpy.data.objects.new(f'arbol{k}',m_))
P=[]; r=np.random.RandomState(3)
while len(P)<3600:
    x,y=r.uniform(-400,400),108+190*r.rand()**1.3
    P.append((x,y,float(mh2(np.array([x]),np.array([y]))[0])-.8))
for i in range(260): 
    a_=r.uniform(D(-10),D(190)); R=r.uniform(68,100); P.append((R*math.cos(a_),30+R*math.sin(a_),-.6))
n0=len(P); fx=r.uniform(-640,640,13000); fy=172+530*r.rand(13000)**1.1; fz=mh(fx,fy); P+=[tuple(q) for q in np.stack([fx,fy,fz-1.5],-1)]
n=len(P); sc_=r.uniform(2.2,5.2,n); sc_[n0:]=r.uniform(3.8,6.8,n-n0); T=Crowd('arboles',bl,P,r.rand(n)*6,np.ones((n,3)),scale=sc_); T.set(idx=r.randint(0,4,n))
palms([(x,y,0,s) for x,y,s in ((-30,62,1.1),(-22,70,1.25),(-13,66,1.0),(-5,72,1.3),(6,68,1.1),(14,71,1.2),(23,66,1.05),(31,60,1.2),(-39,50,1.1),(40,48,1.15),(-45,36,1.0),(46,34,1.1),(-12,82,1.4),(18,86,1.45),(-52,20,1.1),(53,18,1.2),(2,90,1.5))])
# casitas de madera de colores con techo de zinc
zn=mat('zinc',(.5,.5,.5),.45,.7,noisec=2)
def casa(x,y,rz,c,s=1):
    e=link(bpy.data.objects.new('casa',None)); e.location=(x,y,0); e.rotation_euler=(0,0,rz); e.scale=(s,)*3; w=mat('mad_%d'%int(c[0]*99+c[1]*9999),tex='weathered_brown_planks',scale=.5,tint=c,sat=.15,val=2.6); tr=mat('blanco',(.75,.74,.7),.7)
    box('c',(0,0,1.7),(6,4.4,3.0),w,parent=e); box('zoc',(0,0,.1),(6.2,4.6,.3),mat('cem',tex='concrete_wall_008',scale=.4),parent=e)
    for sg in (-1,1): box('t',(0,sg*1.35,3.85),(6.9,3.1,.06),zn,parent=e,rot=(-sg*D(26),0,0))
    for sx in (-3,3): mesh('tim',[(sx,-2.2,3.2),(sx,2.2,3.2),(sx,0,4.35)],[(0,1,2)],w,[(0,0),(2,0),(1,1)]).parent=e
    box('p',(0,-2.22,1.25),(1,.08,2.1),mat('puerta',(.10,.2,.28),.6),.02,e)
    for sx in (-1.9,1.9): box('v',(sx,-2.22,1.9),(1.1,.08,1.1),tr,.02,e); box('v2',(sx,-2.26,1.9),(.9,.06,.9),mat('persiana',tex='wood_shutter',scale=.6,tint=(.5,.8,.8)),0,e)
    return e
CS=[casa(-37,57,.35,(.2,.75,.8)),casa(34,63,-.35,(.95,.55,.3)),casa(-26,78,.1,(.95,.85,.35)),casa(48,58,-.7,(.85,.45,.55))]
# gradas de madera y cerca
md=mat('tabla',tex='weathered_brown_planks',scale=.8,val=1.3); GRD=[]
for sg in (-1,1):
    e=link(bpy.data.objects.new('gradas',None)); e.location=(sg*30,6,0); e.rotation_euler=(0,0,sg*D(45)+D(90)*0); GRD.append(e)
    for k in range(5): box('t',(0,sg*0-0+k*-.8,.5+.45*k),(13,.36,.07),md,parent=e); box('t2',(0,k*-.8+.38,.2+.45*k),(13,.3,.06),md,parent=e)
    for x in (-6,-2,2,6): box('v',(x,-1.6,.9),(.12,4.4,.12),md,parent=e,rot=(-D(29),0,0)); box('q',(x,-3.2,1.1),(.12,.12,2.3),md,parent=e)
for i in range(46):
    a_=D(18+i*3.2); x,y=52*math.cos(a_),28+52*math.sin(a_); box('poste',(x,y,.55),(.12,.12,1.25),md); b_=a_+D(3.2); x2,y2=52*math.cos(b_),28+52*math.sin(b_)
    for z in (.45,.95): box('tr',((x+x2)/2,(y+y2)/2,z),(2.95,.05,.13),md,rot=(0,0,math.atan2(y2-y,x2-x)))
fl={'CU':Flag('CU',6.2,1),'RD':Flag('RD',6.2,2)}; met=mat('mastil',(.6,.62,.65),.3,.8); 
MA=lathe('mastil',[(0,0),(.11,0),(.07,11),(0,11)],met,16)
for f in fl.values(): f.ob.location=(-6.4,47,6.75); G.upd.append(lambda t,f=f:None if f.ob.hide_render else f.update(t))
MA.location=(-6.45,47.03,0)
HB=hum(['J0_','J1_','J2_','PANTALON','F0_hi','F1_hi','F2_hi','F3_hi'])
# ----- Cuba: juego antiguo
cr=(.80,.76,.66); CUB=[]; OG=(.10,.05,.03)
def pl(k,x,y,rz,c=cr,g=OG): o=person(HB[k],(x,y,.03),rz,c,gorra=g); CUB.append(o); return o
bt=pl('J0_std2',-.62,.35,D(-90)+math.pi*0,cr); bt.rotation_euler=(0,0,D(118)); pl('J1_std1',.25,-1.5,D(180)); pl('J2_std0',.9,-2.9,D(180),(.05,.05,.055),(.02,.02,.02))
pit=pl('J1_std0',0,18.4,0); pit.location.z=.28
for k,x,y,rz in (('J0_std1',17,22,-.7),('J2_std1',8,34,-.25),('J1_std1',-9,33,.3),('J0_std1',-17,22,.8),('J2_std3',-22,49,.4),('J1_std3',3,56,0),('J0_std3',22,50,-.4)): pl(k,x,y,rz)
bate,_b=ph('baseball_bat'); _b=_b[0]; h_=Vector(HB['J0_std2']['mano']); bate.parent=bt; bate.location=h_+Vector((0,0,-.05)); bate.rotation_mode='QUATERNION'; ymin=min(c[1] for c in _b.bound_box); ymax=max(c[1] for c in _b.bound_box)
nar=[_b.data.vertices[i].co for i in range(len(_b.data.vertices))]; wid=lambda y0,y1:max((abs(c.x) for c in nar if y0<=c.y<=y1),default=0); thin_min=wid(ymin,ymin+.3)<wid(ymax-.3,ymax); _b.rotation_mode='XYZ'; _b.rotation_euler=(0,0,0); d=Vector((-.15,.55,.85)).normalized(); bate.rotation_quaternion=(d if thin_min else -d).to_track_quat('Y','Z'); _b.location=(0,-(ymin+.06) if thin_min else -(ymax-.06),0); CUB.append(bate)
RUN=[(person(HB['J2_run00'],(0,0,0),0,cr,gorra=OG),(-19.4,19.4),(1,17),22.2),(person(HB['J0_run00'],(0,0,0),0,cr,gorra=OG),(19.4,19.4),(0,38.8),23.2)]; CUB+=[x[0] for x in RUN]
bola,_bo=baseball(.05); CUB.append(bola)
def runners(t):
    for i,(o,p,q,t0) in enumerate(RUN):
        k=(t-t0)*5.6/math.dist(p,q); o.location=(lerp(p[0],q[0],k),lerp(p[1],q[1],k),.03); o.rotation_euler=(0,0,math.atan2(q[1]-p[1],q[0]-p[0])+math.pi/2); o.data=HB[('J2','J0')[i]+f'_run{int(t*24*.74)%12:02d}'].data
    k=min(1,max(0,(t-23.0)/.62)); bola.location=(.05*k,lerp(18.2,-.9,k),2.0+.35*math.sin(math.pi*k)-1.1*k)
dv=[o for o in bpy.data.objects if o.name.startswith('casa')]
def s3c(t):
    use('3c'); runners(t); k=ss(22.4,25.0,t)
    if t<25.0: cam((lerp(-2.7,-1.9,k),lerp(-5.9,-5.0,k),lerp(1.15,1.7,k)),(lerp(.9,1.1,k),8,lerp(1.9,2.0,k)),32,focus=(-.4,.3,1.3),fstop=2.4)
    else: k=ss(24.9,27.1,t); cam((lerp(7.5,3.5,k),lerp(-9,-6.5,k),lerp(4.6,3.4,k)),(lerp(-1,-1.6,k),22,lerp(2.8,3.4,k)),32,focus=(0,12,1),fstop=5.6)
CUL=[area((-3,-4,4),(-.4,.3,1.2),160,3,(1,.95,.85))]
# ----- pantalón remendado
PZ=Vector((60,-20,0)); pt=link(HB['PANTALON']); pt.location=PZ; PA=[pt]; dn=mat('mez',tex='denim_fabric',scale=1,uvs=(9,9,9),tint=(.42,.55,.8),val=1.2); 
for i in range(len(pt.data.materials)): pt.data.materials[i]=dn
base_v=np.empty(len(pt.data.vertices)*3,np.float32); pt.data.vertices.foreach_get('co',base_v); base_v=base_v.reshape(-1,3); zt=base_v[:,2].max(); zb=base_v[:,2].min(); print('pantalon',base_v.min(0),base_v.max(0))
RC=[('roja','cotton_jersey',(.95,.10,.08)),('ama','cotton_jersey',(1.,.68,.08)),('verde','waffle_pique_cotton',(.1,.6,.25)),('cuad','denim_fabric',(.9,.9,.95)),('nar','cotton_jersey',(1.,.38,.06)),('mor','waffle_pique_cotton',(.5,.2,.65)),('cel','cotton_jersey',(.2,.65,.9))]
from mathutils.bvhtree import BVHTree
bv=BVHTree.FromPolygons([Vector(v) for v in base_v],[tuple(p.vertices) for p in pt.data.polygons]); th=mat('puntada',(.92,.88,.75),.9); DEF=[(pt,base_v)]
def remiendo(cx,cz,w,h,rot,ci,back=False):
    N=12; c=RC[ci]; m=mat('rem_'+c[0],tex=c[1],scale=6,tint=c[2],sat=.3,val=1.7); y0,dy=(1.,-1) if back else (-1.,1)
    def hit(u,v_,o): 
        x=cx+(u*math.cos(rot)-v_*math.sin(rot)); z=cz+(u*math.sin(rot)+v_*math.cos(rot)); q=bv.ray_cast(Vector((x,y0,z)),Vector((0,dy,0)))
        return (q[0]+q[1]*(o if q[1].y*dy<0 else -o)) if q[0] else None
    V=[hit((i/N-.5)*w,(j/N-.5)*h,.004) for j in range(N+1) for i in range(N+1)]; ok=[p is not None for p in V]; F=[(j*(N+1)+i,j*(N+1)+i+1,(j+1)*(N+1)+i+1,(j+1)*(N+1)+i) for j in range(N) for i in range(N)]; F=[f for f in F if all(ok[k] for k in f)]
    if not F: print('remiendo vacío',cx,cz); return
    o=mesh('remiendo',[p or Vector() for p in V],F,m,[((k%(N+1))/N*w,(k//(N+1))/N*h) for k in range(len(V))],True); o.location=PZ; PA.append(o); DEF.append((o,np.array([(p or Vector())[:] for p in V],np.float32)))
    sv=[];sf=[]
    for s_ in range(4):
        n_=int((w if s_%2==0 else h)/.022)
        for i in range(n_):
            k=(i+.5)/n_-.5; e_=[(k*w,-h/2),(w/2,k*h),(k*w,h/2),(-w/2,k*h)][s_]; dd=[(.002,.013),(-.013,.002),(.002,-.013),(.013,.002)][s_]; a1=hit(e_[0]-dd[0]*.6,e_[1]-dd[1]*.6,.007); a2=hit(e_[0]+dd[0],e_[1]+dd[1],.009)
            if a1 and a2:
                sd=(a2-a1).cross(Vector((0,1,0))).normalized()*.0022; b_=len(sv); sv+=[a1-sd,a1+sd,a2+sd,a2-sd,(a1+a2)/2+Vector((0,-dy*.003,0))]; sf+=[(b_,b_+1,b_+4),(b_+1,b_+2,b_+4),(b_+2,b_+3,b_+4),(b_+3,b_,b_+4)]
    q=mesh('hilo_r',sv,sf,th); q.location=PZ; PA.append(q); DEF.append((q,np.array([p[:] for p in sv],np.float32)))
H=zt-zb; lx=base_v[base_v[:,2]<zb+.3*H][:,0]; L=abs(lx).mean()
for cx,cz,w,h,ro,ci in ((L,zb+.52*H,.13,.15,.12,0),(-L*.95,zb+.40*H,.12,.17,-.15,1),(-L*.8,zb+.66*H,.12,.12,.3,2),(L*.75,zb+.75*H,.11,.11,-.2,4),(L*1.0,zb+.24*H,.11,.14,-.1,3),(-L*1.02,zb+.17*H,.10,.12,.2,6),(-L*.45,zb+.86*H,.09,.09,.1,5)): remiendo(cx,cz,w,h,ro,ci)
WZ=2.35-zt; cu=mat('soga',(.6,.5,.35),.9)
for x in (-3.2,3.2): PA.append(box('palo',(PZ.x+x,PZ.y+.1,1.25),(.1,.1,2.6),md))
PA.append(tube('soga',[(PZ.x-3.2+6.4*k/24,PZ.y+.02,2.48-.12*math.sin(math.pi*k/24)) for k in range(25)],.008,cu,6))
for sx in (-.13,.13): PA.append(box('pinza',(PZ.x+sx,PZ.y-.10,2.36),(.018,.03,.09),mat('pinza',(.75,.5,.25),.6),.004)); 
CP=casa(PZ.x-5.5,PZ.y+11,.25,(.2,.8,.75)); CP2=casa(PZ.x+6.5,PZ.y+14,-.3,(.95,.5,.35))
def s2d(t):
    use('2d'); 
    for o,b_ in DEF:
        k=np.clip((zt-b_[:,2])/H,0,1); v_=b_.copy(); v_[:,1]+=.16*k**1.3*np.sin(t*3.2-1.6*k)+.03*k*np.sin(t*8-5*k+b_[:,0]*6); v_[:,0]+=.05*k*np.sin(t*2.3-1.2*k); v_[:,2]+=WZ; o.data.vertices.foreach_set('co',v_.ravel()); o.data.update()
    k=ss(16.3,18.05,t); cam(PZ+Vector((lerp(-1.1,.75,k),lerp(-2.6,-2.0,k),lerp(1.25,1.6,k))),PZ+Vector((0,0,lerp(1.72,1.80,k))),30,focus=PZ+Vector((0,-.1,1.7)),fstop=1.6,roll=lerp(-3,2,k))
PAL=[area(PZ+Vector((-2.2,-3,3)),PZ+Vector((0,0,1.6)),70,2)]
# ----- RD: ejército (30 x 30 = 900 jugadores)
nx,ny=30,30; gx,gy=np.meshgrid((np.arange(nx)-14.5)*1.35,8+np.arange(ny)*1.62); tgt=np.stack([gx.ravel()+rr.uniform(-.1,.1,900),gy.ravel()+rr.uniform(-.1,.1,900),np.full(900,.03)],-1); ROW=np.repeat(np.arange(30),30)
pc=np.array([(.78,.78,.76),(.03,.09,.42),(.62,.03,.04)])[(np.arange(900)%30//10+ROW//10)%3]; gc=np.array([(.03,.08,.4),(.6,.03,.04),(.03,.08,.4)])[(np.arange(900)%30//10+ROW//10)%3]
AR=Crowd('ejercito',[o for k,o in HB.items() if '_run' in k],tgt,np.zeros(900),pc,gorra=gc); ch=rr.randint(0,3,900); ph_=rr.randint(0,12,900); lead=np.where(rr.rand(900)<.02,1,0)
st=tgt+np.stack([rr.uniform(-6,6,900)+tgt[:,0]*.3,58+rr.uniform(0,10,900)-ROW*.4,0*ch],-1)
front=np.argsort(np.abs(tgt[:,0])+ROW*1.35)[:9]; st2=st.copy()
arr=49.6+rr.uniform(0,.8,900)+ROW*.05; arr[front]=48.9+np.arange(9)*.06; dur=2.6+rr.rand(900)*.6; dur[front]=2.6
st2[front]=tgt[front]+np.stack([rr.uniform(-3,3,9),np.full(9,24.),np.zeros(9)],-1)
DU=[]
for i in range(60):
    o=lathe('polvo',[(math.sin(math.pi*k/8),-math.cos(math.pi*k/8)) for k in range(9)],suave(mat('polvo',(.62,.40,.26),1,alpha=.07),.055),12); o.visible_shadow=False; DU.append(o)
def s5a(t):
    use('5'); k=np.clip((t-(arr-dur))/dur,0,1.); pos=st2+(tgt-st2)*k[:,None]; late=(t<arr-dur); pos[late,2]=-60
    d=tgt-st2; rot=np.where(k<1,np.arctan2(d[:,1],d[:,0])+math.pi/2,0); cad=np.where(k<1,.80,.56); AR.set(idx=ch*12+(np.floor(ph_+t*24*cad).astype(int)%12),pos=pos,rot=rot)
    for i,o in enumerate(DU): 
        q=(t*.8+i*.137)%1; o.location=((i*7.3%40)-20,10+(i*11.7%46),.2+q*1.2); o.scale=(.5+1.8*q)*Vector((1,1,.6)) if t>48.2 else Vector((.001,)*3)
    if t<49.7: q=ss(47.1,49.7,t); cam((lerp(3.2,1.4,q),lerp(-2.0,1.0,q),lerp(1.0,1.5,q)),(lerp(-1,0,q),30,lerp(5.2,3.6,q)),28,focus=(0,14,1),fstop=4)
    elif t<52.75: q=ss(49.7,52.75,t); cam((lerp(-7,1.5,q),lerp(-6,-13,q),lerp(4,19,q)),(0,lerp(22,24,q),lerp(2.5,2.2,q)),30)
    else: q=ss(52.75,55.75,t); cam((lerp(-15,-4.5,q),lerp(4.2,3.4,q),lerp(1.5,2.0,q)),(lerp(-4,2,q),lerp(16,18,q),lerp(1.9,2.6,q)),30,focus=8.5,fstop=2.0)
def m3(t):
    s5a(54.0+(t-68.583)); k=(t-68.583)/.75; cam((lerp(9,6.5,k),lerp(-7,-5,k),lerp(7.5,6.5,k)),(-1,26,lerp(5.2,4.8,k)),28,focus=(0,16,1),fstop=5.6)
GR={'2d':PA+PAL,'3c':CUB+CUL+[fl['CU'].ob,MA],'5':[AR.ob,fl['RD'].ob,MA]+DU}
ALL=[]; [ALL.append(o) for v in GR.values() for o in v if o not in ALL]; cur=[None]
def use(k):
    if cur[0]!=k: cur[0]=k; show(ALL,False); show(GR[k],True)
SH=[('2d',16.375,18.0,s2d),('3c',22.375,27.0,s3c),('5a',47.083,55.708,s5a),('m3',68.583,69.333,m3)]; KEY={'m3':'5','2d':'2d','3c':'3c','5a':'5'}
G.upd.insert(0,lambda t:[use(KEY[n]) for n,a_,b_,_ in SH if a_-.001<=t<b_-.001])
if opt.get('shots'): SH=[s for s in SH if s[0] in opt['shots'].split(',')]
fr=[int(x) for x in opt['f'].split(',')] if 'f' in opt else None
render(SH,OUT,fr,int(opt.get('step',1)),int(opt.get('pct',100)))
