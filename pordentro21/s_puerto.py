import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *; import colonial
a=sys.argv[sys.argv.index('--')+1:]; A,HU,OUT=a[:3]; opt=dict(x.split('=') for x in a[3:])
start(A,HU,'qwantani_late_afternoon_puresky',.9,rot=190,samples=int(opt.get('spp',40)))
sun((58,0,-48),4.6,(1,.80,.58)); r=random.Random(8)
wm=mat('agua',(.012,.075,.095),.09,coat=.3); wm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.6
nt=wm.node_tree; c_=nt.nodes.new('ShaderNodeTexCoord'); z_=nt.nodes.new('ShaderNodeTexNoise'); z_.noise_dimensions='4D'; z_.inputs['Scale'].default_value=1.1; z_.inputs['Detail'].default_value=5; b_=nt.nodes.new('ShaderNodeBump'); b_.inputs['Strength'].default_value=.35; b_.inputs['Distance'].default_value=.25; nt.links.new(c_.outputs['Object'],z_.inputs[0]); nt.links.new(z_.outputs[0],b_.inputs['Height']); nt.links.new(b_.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
X,Y=np.meshgrid(np.linspace(-1,1,260),np.linspace(0,1,260)); WX=X*(40+420*Y**1.6); WY=-45+420*Y**1.7; nx=260
sea=mesh('mar',np.stack([WX,WY,0*WX],-1).reshape(-1,3),[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(259) for i in range(259)],wm,np.stack([WX,WY],-1).reshape(-1,2),True)
WV=[(.9,.35,.24,14),(.3,1.,.16,8.5),(-.6,.8,.10,5.2),(1.,-.2,.06,3.1),(.5,.9,.035,1.9)]
def wave(x,y,t):
    z=0
    for dx,dy,am,L in WV: k=2*math.pi/L; d=math.hypot(dx,dy); z=z+am*np.sin(k*(dx*x+dy*y)/d-math.sqrt(9.8*k)*t*.8)
    return z
def usea(t):
    z=wave(WX,WY,t)*np.clip(1.3-WY/260,.15,1); sea.data.vertices.foreach_set('co',np.stack([WX,WY,z],-1).astype(np.float32).ravel()); sea.data.update(); z_.inputs['W'].default_value=t*.5
G.upd.append(usea)
# Castillo y faro sobre las rocas (izquierda) y ciudad (derecha)
st=mat('piedra_m',tex='sandstone_blocks_05',scale=.12,box=True,val=1.15); rk,ro=ph('coastal_cliff_01',['coastal_cliff_01_LOD3'],(-52,96,-1.5),(0,0,D(62)),1.25); rk2,ro2=ph('coastal_cliff_01',['coastal_cliff_01_LOD3'],(-30,128,-2),(0,0,D(8)),1.0); 
def muro(x,y,w,d,h,z,rz=0,sl=.12):
    v=[(-w/2-sl*h,-d/2-sl*h,0),(w/2+sl*h,-d/2-sl*h,0),(w/2+sl*h,d/2+sl*h,0),(-w/2-sl*h,d/2+sl*h,0),(-w/2,-d/2,h),(w/2,-d/2,h),(w/2,d/2,h),(-w/2,d/2,h)]; o=mesh('muro',v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],st); o.location=(x,y,z); o.rotation_euler=(0,0,rz)
    for i in range(int(w/2.2)): q=box('alm',(-w/2+1.1+i*2.2,-d/2+.4,h+.5),(1.2,.8,1.1),st); q.parent=o
    for i in range(int(d/2.2)): q=box('alm',(w/2-.4,-d/2+1.1+i*2.2,h+.5),(.8,1.2,1.1),st); q.parent=o
    return o
muro(-50,110,34,26,11,5,.35); muro(-58,118,22,20,8,15,.35); muro(-36,100,14,12,9,3,.1); 
for x,y in ((-33,96),(-40,121)): lathe('garita',[(0,0),(1.3,0),(1.5,1),(1.3,1.2),(1.3,3.4),(1.6,3.6),(0,5)],st,20,None,(x,y,13))
lathe('faro',[(0,0),(3.0,0),(2.5,14),(2.9,14.3),(2.9,15.1),(2.0,15.2),(2.0,15.8),(0,15.8)],mat('faro',(.80,.74,.62),.8,noisec=.8),40,None,(-47,108,16)); lathe('lint',[(1.4,0),(1.4,2.4)],mat('lint',(1,.8,.45),emit=7),24,None,(-47,108,31.8)); lathe('cup',[(1.8,0),(1.5,.9),(0,1.9)],mat('cup',(.12,.05,.03),.4),24,None,(-47,108,34.2))
box('muelle',(48,124,.6),(130,14,2.6),st,.1)
EDI=[]
for i in range(16):
    w=r.uniform(6,9); h=r.choice((7.6,8.2,11.2,11.8)); EDI.append(colonial.fachada(-6+i*7.6,130+r.uniform(-1,1),0,7.5,h,colonial.COLS[(i*3+7)%8],r,10,balc=i%2==0,stone=i%4==1))
for i in range(14): h=r.uniform(12.4,14.2); EDI.append(colonial.fachada(-4+i*9,148+r.uniform(0,6),0,8.4,h,[('cl%d'%(i%3),((.95,.86,.70),(.93,.90,.82),(.86,.74,.60))[i%3])][0],r,9,balc=False))
for x in (38,50):
    box('torre',(x,150,13),(5,5,26),st,.1); lathe('cp',[(3,0),(2.7,2),(1.6,3.6),(.4,4.4),(.12,6.4),(0,6.4)],mat('teja_c',(.42,.16,.09),.8),24,None,(x,150,26))
    for z in (17,22): box('cam',(x,147.45,z),(1.6,.2,2.8),mat('oscuro',(.01,.01,.012),.9))
lathe('domo',[(6,0),(5.7,2.4),(4.3,4.8),(2,6.2),(.8,6.6),(.8,8.4),(0,9)],mat('domo',(.70,.62,.45),.7,noisec=.7),36,None,(72,152,17)); box('dc',(72,152,8.5),(16,14,17),st,.1)
palms([(-2+i*8.7,121+(i%2)*2,1.8,.85+.08*(i%3)) for i in range(14)])
hl=mat('loma_h',(.06,.13,.04),.95,noisec=.05,haze=((.75,.58,.45),120,900,.65)); grid('lomas',-700,700,200,700,120,50,lambda x,y:-3+np.clip((y-200)/220,0,1)*70*fbm(x+500,y+90,.008,4,3)**1.4,hl,.02)
for e in EDI: fuse([e])
# barco
SH_,so=ph('dutch_ship_large_01')
for m in [m for o in so for m in o.data.materials if 'sails' in m.name][:1]:
    n=m.node_tree.nodes; l=m.node_tree.links; b=[x for x in n if x.type=='BSDF_PRINCIPLED'][0]; s_=b.inputs['Base Color'].links[0].from_socket; h=n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=.6; h.inputs['Value'].default_value=4.2; l.new(s_,h.inputs['Color']); x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; l.new(h.outputs[0],x.inputs[6]); x.inputs[7].default_value=(1,.92,.78,1); l.new(x.outputs[2],b.inputs['Base Color']); l.new(x.outputs[2],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.22
    tr=n.new('ShaderNodeBsdfTranslucent'); l.new(x.outputs[2],tr.inputs[0]); mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.35; ou=[q for q in n if q.type=='OUTPUT_MATERIAL'][0]; l.new(b.outputs[0],mx.inputs[1]); l.new(tr.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],ou.inputs[0])
 
bbx=[o.matrix_world@Vector(c) for o in so for c in o.bound_box]; print('barco z',min(v.z for v in bbx),max(v.z for v in bbx),'y',min(v.y for v in bbx),max(v.y for v in bbx))
fo=[]; fm=suave(mat('espuma',(.8,.86,.88),.8,alpha=.55),.42,1.6)
for i in range(70):
    o=lathe('esp',[(math.sin(math.pi*k/6),-.5*math.cos(math.pi*k/6)) for k in range(7)],fm,10); o.visible_shadow=False; fo.append(o)
def ship(t):
    k=t-18.7; s=Vector((12-3.3*k,60+3.2*k,0)); hd=Vector((-3.3,3.6,0)).normalized(); rz=math.atan2(hd.y,hd.x)+(math.pi/2 if BOWNEG else -math.pi/2); SH_.location=s+Vector((0,0,-.1+.22*math.sin(t*1.5))); SH_.rotation_euler=(D(1.2)*math.sin(t*1.3+1),D(2.4)*math.sin(t*1.1),rz); nn=Vector((-hd.y,hd.x,0))
    for i,o in enumerate(fo):
        q=(i*.618+t*.35)%1; sg=1 if i%2 else -1; p=s+hd*(14-34*q)+nn*sg*(1.0+3.6*min(1,q*2.4)**.7+1.6*q); o.location=(p.x,p.y,float(wave(p.x,p.y,t))+.05); o.scale=((.25+.8*q)*(1-q*.7),)*2+(.22*(1-q),)
hull=[o for o in so if 'hull' in o.name][0]; vy=np.empty(len(hull.data.vertices)*3); hull.data.vertices.foreach_get('co',vy); vy=vy.reshape(-1,3); hi=vy[vy[:,2]>vy[:,2].max()-1.5][:,1].mean(); BOWNEG=hi>0; print('popa y',hi)
def s3a(t):
    use('a'); ship(t); k=ss(18.7,20.8,t); cam((lerp(-5,-1.5,k),lerp(4,9,k),lerp(2.1,4.4,k)),(lerp(5.5,1.0,k),60,lerp(12.5,11.5,k)),30,focus=(9,60,6),fstop=5.6)
# cubierta: bate y bola en primer plano
E0=link(bpy.data.objects.new('cubierta',None)); E0.location=(6,40,3.2); E0.rotation_euler=(0,0,.12)
tb=mat('cubierta',tex='weathered_brown_planks',scale=.9,val=1.25); box('piso',(0,0,-.06),(9,5,.12),tb,parent=E0); CR,_c=ph('wooden_crate_01',['wooden_crate_01','wooden_crate_01_lid','wooden_crate_01_latch'],(0,-.5,0),(0,0,.2),1.35); CR.parent=E0; BR,_b=ph('wooden_barrels_01',None,(0,0,0)); 
for o in _b:
    if 'barrel' in o.name.replace('wooden_barrels_01','') : pass
print('barriles',[(o.name,[round(x,2) for x in o.location],[round(x,2) for x in o.dimensions]) for o in _b if o.dimensions.z>.5])
keep=[o for o in _b if o.dimensions.z>.6][:1]
for o in _b:
    if o not in keep: bpy.data.objects.remove(o)
_b=keep; 
for o in _b: o.location=(0,0,0)
BR.parent=E0; BR.location=(1.25,.35,0)
rail=mat('baranda',tex='weathered_brown_planks',scale=1.5,tint=(.8,.55,.4),val=1.0); box('bar',(0,2.0,1.0),(9,.22,.12),rail,.03,E0); box('bar',(0,2.0,.1),(9,.16,.2),rail,.03,E0)
for i in range(23): lathe('bal',[(.05,0),(.045,.1),(.075,.25),(.05,.42),(.035,.55),(.06,.75),(.05,.85)],rail,14,E0,(-4.4+i*.4,2.0,.15))
so_=mat('soga',(.55,.44,.28),.9,noisec=20); tube('soga',[(-1.25+(.30-.008*(k//24))*math.cos(k*math.pi/12),.4+(.30-.008*(k//24))*math.sin(k*math.pi/12),.04+k*.0026) for k in range(120)],.032,so_,8,E0)
for x0,x1 in ((-3.4,-.6),(3.8,1.6)): 
    for j in range(5): tube('ob',[(x0+j*.32*(1 if x0<0 else -1),2.0,1.0),(x1,2.2,9)],.022,so_,6,E0)
    for z in range(1,14): k=z/16; q=lambda j:lerp(x0+j*.32*(1 if x0<0 else -1),x1,k); tube('fl',[(q(0),2.0,1+8*k),(q(4),2.0,1+8*k)],.012,so_,5,E0)
lid=[o for o in _c if 'lid' in o.name][0]; zz=sorted((lid.matrix_basis@v.co).z for v in lid.data.vertices)
topz=max((o.matrix_world@Vector(c)).z for o in _c for c in o.bound_box); top=.329*1.35; print('tapa',top,zz[0]*1.35,zz[-1]*1.35)
bt,bo=ph('baseball_bat'); bo=bo[0]; bt.parent=E0; bt.location=(-.02,-.47,top+.045); bt.rotation_euler=(0,0,D(63)); ymn=min(c[1] for c in bo.bound_box); ymx=max(c[1] for c in bo.bound_box); bo.rotation_mode='XYZ'; bo.rotation_euler=(0,0,0); bo.location=(0,-(ymn+ymx)/2,0)
bl,_=baseball(.055); bl.parent=E0; 
fuse([o for o in E0.children if o.type=='MESH' and o.name[:3] in ('bal','bar','ob','fl','ob.','fl.','sog') or o.name[:2] in ('ob','fl')]); DK=[E0,BR,CR]
def s3b(t):
    use('b'); k=ss(20.7,22.4,t); R=.055*Vector((1,1,1)); s=.05*math.sin(t*2.2); bl.location=(.30+s,-.62,top+.055); bl.rotation_mode='XYZ'; bl.rotation_euler=(.4,.6+s/.055,.3)
    E0.location=(6-1.5*(t-20.7),40+1.8*(t-20.7),3.2+.12*math.sin(t*1.5)); E0.rotation_euler=(D(1.4)*math.sin(t*1.3),D(2.)*math.sin(t*1.1),.12); L=E0.location
    cam(L+Vector((lerp(.95,.15,k),lerp(-2.35,-2.0,k),lerp(1.5,1.12,k))),L+Vector((lerp(.05,.1,k),0,lerp(.78,.80,k))),30,focus=L+Vector((.1,-.6,top)),fstop=2.2,roll=2*math.sin(t*1.1))
DL=[area((2,33,7),(6,39.5,4),220,3,(1,.85,.65))]; DL[0].parent=None
def m1(t):
    use('a'); ship(t-47.6); k=(t-67.083)/.75; cam((lerp(-9,-7,k),lerp(14,17,k),lerp(3.4,4.2,k)),(lerp(7,5,k),70,lerp(12.5,13,k)),28,focus=(4,50,6),fstop=5.6)
GR={'a':[SH_]+fo,'b':[E0]+DL}; ALL=GR['a']+GR['b']; cur=[None]
def use(k):
    if cur[0]!=k: cur[0]=k; show(ALL,False); show(GR[k],True)
SH=[('3a',18.75,20.708,s3a),('3b',20.708,22.375,s3b),('m1',67.083,67.833,m1)]; KEY={'m1':'a','3a':'a','3b':'b'}
G.upd.insert(0,lambda t:[use(KEY[n]) for n,a_,b_,_ in SH if a_-.001<=t<b_-.001])
if opt.get('shots'): SH=[s for s in SH if s[0] in opt['shots'].split(',')]
fr=[int(x) for x in opt['f'].split(',')] if 'f' in opt else None
render(SH,OUT,fr,int(opt.get('step',1)),int(opt.get('pct',100)))
