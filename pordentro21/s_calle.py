import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *; import colonial
a=sys.argv[sys.argv.index('--')+1:]; A,HU,OUT=a[:3]; opt=dict(x.split('=') for x in a[3:])
start(A,HU,'kloofendal_48d_partly_cloudy_puresky',.85,rot=40,samples=int(opt.get('spp',40)))
sun((50,0,-150),4.4); r=random.Random(5)
SL=-.045  # la calle baja hacia el mar
ado=mat('adoquin',tex='cobblestone_floor_08',scale=.45,tint=(.50,.62,.85),sat=.5,val=1.1); ace=mat('acera',tex='concrete_wall_008',scale=.5,val=1.1)
CA=link(bpy.data.objects.new('calle',None)); 
grid('ado',-2.7,2.7,-14,90,20,120,lambda x,y:0*x-.03*(x/2.7)**2*-1,ado,1.).parent=CA
for sg in (-1,1): box('acera',(sg*3.35,38,.06),(1.3,104,.18),ace,.02,CA)
y=-12; i=0; EDI=[]
while y<84:
    w=[6.2,7.4,5.4,6.8][i%4]
    for sg in (-1,1):
        o=colonial.fachada(sg*4.0,y+w/2,D(90)*(1 if sg>0 else -1),w,[7.7,8.1,11.4,7.9][(i+(sg>0)*2)%4],colonial.COLS[(i*2+(3 if sg>0 else 0))%8],r); o.parent=CA; o.rotation_euler=(0,0,-D(90) if sg>0 else D(90)); EDI.append(o)
    y+=w; i+=1
for o in EDI: fuse([o])
colonial.plantas()
CA.rotation_euler=(math.atan(SL),0,0)
wat=mat('mar',(.02,.20,.27),.12,noisec=.4); grid('mar',-600,600,96,1400,3,3,lambda x,y:0*x-6,wat)
hz=((.60,.72,.85),100,1000,.6); grid('costa',-500,-20,300,560,60,40,lambda x,y:-8+60*fbm(x+900,y,.011,4,3)*np.clip((560-y)/120,0,1)*np.clip((y-300)/60,0,1),mat('costa',(.06,.15,.04),.95,noisec=.06,haze=hz))
palms([(-3.4,91,-4,.7),(3.6,93,-4,.8),(-7,96,-5,.9),(8,97,-5,.85)])
for k,(sg,yy) in enumerate(((-1,6),(1,17),(-1,29),(1,42))): ph('street_lamp_01',None,(sg*2.95,yy,SL*yy+.12),(0,0,D(90 if sg<0 else -90)),1.0)
met=mat('mastil',(.6,.62,.65),.3,.8); fg=Flag('PR',3.3,1); FE=link(bpy.data.objects.new('fe',None)); FE.location=(-3.5,13.6,3.55); FE.rotation_euler=(0,D(0),D(0)); fg.ob.parent=FE; fg.ob.location=(.5,0,.35); G.upd.append(lambda t:None if fg.ob.hide_render else fg.update(t)); as_=tube('asta',[(-.3,0,-.4),(.5,0,.2),(.5,0,2.75)],.035,met,10,FE)
# papelillo de fiesta entre balcones
pc=[mat('pp%d'%i,c,.7,trans=.4) for i,c in enumerate(((.8,.05,.05),(.85,.85,.82),(.05,.22,.75),(.95,.65,.05)))]
PP=[]
for q in range(7):
    yy=14+q*7; z0=6.4+SL*yy
    v={c:[] for c in range(4)}; tube('cu',[(-3.9+7.8*k/16,yy,z0-1.0*math.sin(math.pi*k/16)) for k in range(17)],.01,met,5)
    for k in range(17): x=-3.6+7.2*k/16; z=z0-1.0*math.sin(math.pi*(k+.6)/17.2); o=mesh('pp',[(-.17,0,0),(.17,0,0),(0,0,-.42)],[(0,1,2)],pc[(k+q)%4],[(0,0),(1,0),(.5,1)]); o.location=(x,yy,z); PP.append((o,k*.7+q))
G.upd.append(lambda t:[setattr(o,'rotation_euler',(.35*math.sin(t*3+p),0,.2*math.sin(t*2.2+p))) for o,p in PP])
HB=hum(['F0_hi','F1_hi','F2_hi','F3_hi','F4_hi','F5_hi','MODELO']); BL=[(1.,.74,.30),(1.,.82,.42),(.95,.64,.22)]; GE=[]
for i,(k,x,yy,rz) in enumerate((('F0',-1.5,7.6,.35),('F2',-.2,9.0,0),('F4',1.35,8.0,-.35),('F3',.75,11.5,-.1),('F5',-1.0,12.2,.2),('F1',1.9,12.8,-.3),('F0',-2.0,16,.2),('F2',1.0,17,-.1),('F4',0,19.5,0))): o=person(HB[k+'_hi0'],(x,yy,SL*yy+.02),rz,[(.8,.8,.78),(.7,.04,.05),(.04,.15,.6)][i%3],BL[i%3]); GE.append((o,k,i*1.7))
def gente(t):
    for o,k,p in GE: q=t*12+p; o.data=HB[f'{k}_hi{int(q)%8}'].data; o.location.z=SL*o.location.y+.02+.14*abs(math.sin(q*math.pi/8))
def s4a(t):
    use('a'); gente(t); k=ss(33.0,35.3,t); cam((lerp(1.1,-.5,k),lerp(-3.4,1.6,k),lerp(3.6,1.9,k)),(lerp(-.4,0,k),14,lerp(3.2,2.5,k)),28,focus=(0,10,2),fstop=4)
def m2(t):
    use('a'); gente(t); k=(t-67.833)/.75; cam((lerp(.9,.4,k),lerp(2.0,4.2,k),lerp(4.4,3.8,k)),(-.2,16,lerp(3.4,3.0,k)),28,focus=(0,14,2),fstop=4)
# ----- colmado: estante de tinte
TI=Vector((200,0,0)); T=link(bpy.data.objects.new('colmado',None)); T.location=TI; wa=mat('pared_col',tex='painted_plaster_wall',scale=.4,tint=(.35,.75,.72),sat=.1,val=1.6); ta=mat('estante',tex='weathered_brown_planks',scale=1.1,val=1.5,tint=(1.,.85,.65)); 
box('pf',(0,.45,2.6),(7,.1,5.4),wa,parent=T); box('piso',(0,-2,-.05),(6,6,.1),mat('mosaico',tex='concrete_wall_008',scale=1,tint=(1,.85,.7)),parent=T)
SW,NC,NR=1.9,6,5; ZR=[.35+.46*k for k in range(NR)]
for z in ZR+[ZR[-1]+.46]: box('tab',(0,.18,z-.02),(SW+.1,.40,.04),ta,.006,T)
for sx in (-1,1): box('lat',(sx*(SW/2+.05),.18,1.42),(.05,.42,2.75),ta,.006,T)
box('fon',(0,.385,1.42),(SW+.1,.02,2.7),ta,parent=T)
from pathlib import Path
CJ=[]; TX=[imgmat('caja%d'%i,f'{HERE}/caja{i}.png',rough=.35) for i in range(2)]; lado=[mat('cajal%d'%i,c,.35) for i,c in enumerate(((.55,.04,.16),(.03,.16,.38)))]; rr=random.Random(4)
for j,z in enumerate(ZR):
    for i in range(NC):
        c=(i+j)%2; o=box('caja',(0,0,0),(.21,.10,.34),lado[c],.004,T); fr=mesh('fr',[(-.103,-.0515,-.168),(.103,-.0515,-.168),(.103,-.0515,.168),(-.103,-.0515,.168)],[(0,1,2,3)],TX[c],[(0,0),(1,0),(1,1),(0,1)]); fr.parent=o; p=Vector(((i-(NC-1)/2)*.305,.08+rr.uniform(-.01,.01),z+.172)); CJ.append((o,p,rr.uniform(-.08,.08),39.0+rr.random()*.62+.10*abs(i-2.5)*0,rr))
LAST=CJ[2*NC+3]
def s4c(t):
    use('c')
    for n,(o,p,rz,t0,_) in enumerate(CJ):
        q=max(0,t-(t0 if o is not LAST[0] else 39.9)); sg=1 if p.x+.3*math.sin(n*7)>0 else -1
        if o is LAST[0]: o.location=p+Vector((0,-.10*ss(0,.3,q)-.0,-0)); o.rotation_euler=(0,0,rz+q*0) if q<=0 else (0,0,rz+6.283*(1-math.exp(-q*5.5))); 
        else: o.location=p+Vector((sg*(2.2*q*q*3),-(.9*min(q,.25)*2+1.6*q),.7*q-1.2*q*q)); o.rotation_euler=(q*5*sg,q*4,rz+q*7*sg)
        if o is not LAST[0]: show([o],q<.8)
    k=ss(38.2,40.5,t); sh=.012*math.sin(t*47)*ss(38.95,39.1,t)*(1-ss(39.7,40,t)); cam(TI+Vector((lerp(-.9,.35,k)+sh,lerp(-3.05,-2.75,k),lerp(1.35,1.62,k)+sh)),TI+Vector((lerp(-.05,0,k),.2,lerp(1.42,1.5,k))),30,focus=3.0,fstop=2.8,roll=lerp(-2,1,k))
CL=[area(TI+Vector((-2.4,-2.6,3.0)),TI+Vector((0,0,1.3)),170,1.6,(1,.88,.7)),area(TI+Vector((2.4,-2.2,1.6)),TI+Vector((0,0,1.2)),60,1.6,(.75,.88,1)),area(TI+Vector((0,-.6,3.3)),TI+Vector((0,.1,1)),40,1.5)]
# ----- medallas
MP=Vector((0,3.6,SL*3.6)); TB,_t=ph('round_wooden_table_01',None,MP,(0,0,.3),1.0); tz=max((o.location.z+max(c[2] for c in o.bound_box)) for o in _t); print('mesa',tz)
pl=mat('plata',(.78,.80,.83),.20,1.); pl2=mat('plata2',(.55,.57,.60),.38,1.); ci=[mat('cinta%d'%i,c,.6,noisec=0) for i,c in enumerate(((.75,.03,.04),(.85,.85,.83),(.03,.14,.6)))]
ME=[]
for i in range(2):
    e=link(bpy.data.objects.new('medalla',None)); lathe('disco',[(0,-.012),(.118,-.012),(.13,-.006),(.13,.006),(.122,.013),(.112,.013),(.108,.008),(0,.008)],pl,72,e); q,_o=baseball(.062); q.parent=e; q.scale=(.062/.0375,.062/.0375,.012/.0375); q.location=(0,0,.008); _o.data=_o.data.copy(); _o.data.materials[0]=pl
    for k in range(24): a_=k*math.pi/12; box('ray',(.09*math.cos(a_),.09*math.sin(a_),.009),(.022,.004,.004),pl2,0,e,(0,0,a_))
    text('2',(0,0,.022),.075,mat('num',(.16,.17,.19),.3,1.),(0,0,0),.003,parent=e); tube('aro',[(.0+.022*math.cos(b),.145+.022*math.sin(b),0) for b in np.linspace(0,2*math.pi,25)],.0045,pl,8,e)
    rb=[]
    for c in range(3):
        o=mesh('cinta',[(0,0,0)]*(2*2*31),[(s*62+2*j,s*62+2*j+1,s*62+2*j+3,s*62+2*j+2) for s in range(2) for j in range(30)],ci[c],None,True); o.modifiers.new('s','SOLIDIFY').thickness=.0018; rb.append(o); o.parent=e
    ME.append((e,rb))
def cinta(rb,q,sd):
    # al caer la cinta va hacia arriba; al posarse se acuesta en la mesa
    k=ss(0,.42,q); 
    for c,o in enumerate(rb):
        V=[]
        for s in (-1,1):
            for j in range(31):
                u=j/30; w=(c-1)*.017; up=Vector((s*(.004+.06*u)+.02*math.sin(u*7+q*9),.145+.02*u,.46*u)); a_=s*.55*u+sd; fl=Vector((s*.02+(.36*u)*math.sin(a_*1.5+s*.25),.15+.33*u*math.cos(a_),-.006+.0025*c*0+.018*abs(math.sin(u*9+s))*(1-u*.4)+(.004 if s>0 else 0))); p=up.lerp(fl,k); d=Vector((math.cos(.6*u*s*k),-math.sin(.6*u*s*k),0))
                for e_ in (-1,1): V.append(p+d*(w+e_*.0085))
        o.data.vertices.foreach_set('co',np.array(V,np.float32).ravel()); o.data.update()
def s4e(t):
    use('e')
    for i,((e,rb),t0,x,yy,rz) in enumerate(zip(ME,(43.12,44.18),(-.17,.20),(-.10,.03),(.35,-.45))):
        q=t-t0; z=1.6*(-q/.28)**1 if q<0 else .10*abs(math.sin(q*10))*math.exp(-q*6.5); w=math.exp(-max(0,q)*4.5)*(.5 if q>0 else .9); e.location=MP+Vector((x,yy,tz+.014+max(0,z)+.05*w*(q<.8))); e.rotation_euler=(w*math.sin(q*16+i),w*math.cos(q*13),rz+.2*w); cinta(rb,max(0,q),.3*(1 if i else -1)); show([e],q>-.29)
    k=ss(42.8,45.25,t); s=sum(.012*math.exp(-max(0,t-u)*9)*math.sin((t-u)*70)*(t>u) for u in (43.12,44.18)); cam(MP+Vector((lerp(-.55,.30,k),lerp(-1.25,-.95,k),tz+lerp(.62,.80,k)+s)),MP+Vector((.01,lerp(.12,.05,k),tz+lerp(.10,.02,k)+s)),32,focus=MP+Vector((0,-.05,tz)),fstop=1.6,roll=lerp(-4,3,k))
ML=[area(MP+Vector((-1.6,-.6,2.6)),MP+Vector((0,0,tz)),45,1.0,(1,.95,.88)),area(MP+Vector((1.4,1.2,2.2)),MP+Vector((0,0,tz)),40,.8,(.85,.92,1))]
# ----- cabellera
HP=Vector((0,2.2,SL*2.2+.15)); MO=link(HB['MODELO']); MO.location=HP; MO['ropa']=[.8,.05,.07,1.]; 
hv=np.empty(len(MO.data.vertices)*3,np.float32); MO.data.vertices.foreach_get('co',hv); hv=hv.reshape(-1,3); top=hv[:,2].max(); hd=hv[hv[:,2]>top-.20]; cx=hd[:,0].mean(); hy0,hy1=hd[:,1].min(),hd[:,1].max(); hc=np.array([cx,(hy0+hy1)/2+.012,top-.105]); print('cabeza',hc,top,hy0,hy1)
rs=np.random.RandomState(2); NS,NP=26000,26; u=rs.normal(size=(NS*3,3)); u/=np.linalg.norm(u,axis=1)[:,None]; ok=(u[:,2]>-.30)&(u[:,1]>-.38+.0*u[:,2]-.55*np.clip(u[:,2],0,1)); u=u[ok][:NS]; NS=len(u); rad=np.array([.083,.103,.112]); root=hc+u*rad
from mathutils.bvhtree import BVHTree
hb=BVHTree.FromPolygons([Vector(v) for v in hv],[tuple(p.vertices) for p in MO.data.polygons])
for i in range(NS):
    q=hb.ray_cast(Vector(hc+u[i]*.25),Vector(-u[i])); 
    if q[0] is not None: root[i]=np.array(q[0])
# mechones: agrupa por guías
gd=rs.normal(size=(260,3)); gd/=np.linalg.norm(gd,axis=1)[:,None]; gi=np.argmax(u@gd.T,1); gl=rs.uniform(.50,.62,260); gp=rs.uniform(0,6.28,260); ga=rs.uniform(-1,1,(260,2)); ln=gl[gi]*rs.uniform(.86,1.04,NS); jit=rs.normal(size=(NS,2))*.006
tx=np.tile(np.array([[0,1]]),(NS*NP,1)); V0=np.zeros((NS*NP*2,3)); ii=np.arange(NS)[:,None]*NP*2+np.arange(NP-1)[None,:]*2; FQ=np.stack([ii,ii+1,ii+3,ii+2],-1).reshape(-1,4); hrn=rs.rand(NS)*.75+.25*rs.rand(260)[gi]
hcv=bpy.data.meshes.new('pelo'); hcv.from_pydata(V0,[],FQ); uvl=hcv.uv_layers.new(name='UVMap'); uu=np.stack([np.repeat(hrn,NP*2),np.tile(np.repeat(np.linspace(0,1,NP),2),NS)],-1); uvl.data.foreach_set('uv',uu[FQ.ravel()].astype(np.float32).ravel()); hcv.polygons.foreach_set('use_smooth',[True]*len(FQ)); HO=link(bpy.data.objects.new('pelo',hcv)); HO.location=HP
hm=bpy.data.materials.new('pelo_rubio'); hm.use_nodes=True; n=hm.node_tree.nodes; l=hm.node_tree.links; b=n['Principled BSDF']; tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['UV'],sx.inputs[0]); cr=n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.42,.19,.05,1); cr.color_ramp.elements[1].color=(1.,.72,.34,1); e_=cr.color_ramp.elements.new(.45); e_.color=(.80,.46,.15,1); l.new(sx.outputs[0],cr.inputs[0]); l.new(cr.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.33; b.inputs['Specular IOR Level'].default_value=.8; b.inputs['Coat Weight'].default_value=.2; b.inputs['Coat Roughness'].default_value=.2; hcv.materials.append(hm)
tilt=rs.normal(size=NS)*.45; wd_=np.concatenate([np.full(NP-6,1.),np.linspace(1,.15,6)])*.00085
hor=u.copy(); hor[:,2]=0; hor/=np.maximum(np.linalg.norm(hor,axis=1)[:,None],1e-3)
def pelo(t):
    q=(t-45.2)*1.0; sw=.95*math.sin(q*2.9-.3); S=np.linspace(0,1,NP)[None,:]; s=S*ln[:,None]
    # dirección: sale del cráneo, cae y se balancea
    pos=np.empty((NS,NP,3),np.float32); p=root.copy(); d0=u*[.8,.9,.55]+[0,.22,.15]; d0/=np.linalg.norm(d0,axis=1)[:,None]; pos[:,0]=p; ds=ln/(NP-1)
    for j in range(1,NP):
        k=j/(NP-1); f=1-math.exp(-k*6.5); ph_=q*3.1-k*2.6; swx=(.62*math.sin(ph_)*k**.7)+.16*np.sin(gp[gi]+q*3.5-k*5)*k; swy=.20*math.cos(ph_*.9)*k+.10*np.sin(gp[gi]*2+k*7-q*2)*k
        dn=np.stack([swx+ga[gi,0]*.10*np.sin(k*8+gp[gi]),.05+swy+ga[gi,1]*.10*np.cos(k*7+gp[gi]),np.full(NS,-1.)],-1); d=d0*(1-f)+dn*f; d/=np.linalg.norm(d,axis=1)[:,None]; p=p+d*ds[:,None]
        # no atravesar cabeza ni espalda
        v=(p-hc)/(rad*1.07); m=np.linalg.norm(v,axis=1); ins=m<1; p[ins]=hc+(v[ins]/m[ins][:,None])*(rad*1.07); back=(p[:,2]<hc[2]-.12)&(np.abs(p[:,0]-hc[0])<.24); lim=hc[1]+.075+.10*np.clip((hc[2]-.12-p[:,2])/.15,0,1); fr_=back&(u[:,1]>-.2); p[fr_,1]=np.maximum(p[fr_,1],lim[fr_]+jit[fr_,0])
        pos[:,j]=p
    pos[:,1:,:2]+=jit[:,None,:]*np.linspace(.2,1.8,NP-1)[None,:,None]; tg=np.gradient(pos,axis=1); tg/=np.linalg.norm(tg,axis=2)[:,:,None]+1e-9; nn=pos-hc-np.array([0,0,0]); nn[:,:,2]*=.35; nn/=np.linalg.norm(nn,axis=2)[:,:,None]+1e-9; sd=np.cross(tg,nn); sd/=np.linalg.norm(sd,axis=2)[:,:,None]+1e-9; nn=np.cross(sd,tg); sd=sd*np.cos(tilt)[:,None,None]+nn*np.sin(tilt)[:,None,None]; w_=wd_[None,:,None]; VV=np.stack([pos-sd*w_,pos+sd*w_],2); hcv.vertices.foreach_set('co',VV.astype(np.float32).ravel()); hcv.update(); MO.rotation_euler=(0,0,0)
def s4f(t):
    use('f'); pelo(t); k=ss(45.1,47.1,t); c=HP+Vector(hc)+Vector((0,.05,-.17)); an=lerp(.95,.35,k); cam(c+Vector((1.35*math.sin(an),1.35*math.cos(an),lerp(.10,.22,k))),c+Vector((0,0,.02)),36,focus=1.25,fstop=1.0,roll=lerp(5,-2,k))
FC=HP+Vector(hc); FL=[area(FC+Vector((1.6,1.5,1.4)),FC,34,.9,(1,.93,.82)),area(FC+Vector((-1.5,-.7,1.1)),FC,60,.7,(1,.82,.55)),area(FC+Vector((-1.4,1.8,.0)),FC+Vector((0,0,-.2)),14,1.,(.8,.9,1))]
CST=[CA]+[o for o in bpy.data.objects if o.name.startswith(('street_lamp','pp','cu','costa','mar','edif','cuerpo')) and o.name[:4]!='marc']
GR={'a':[o for o,_,_ in GE]+[FE]+CST,'c':[T]+CL,'e':[TB]+CST+[e for e,_ in ME]+ML,'f':[MO,HO]+FL+CST}; ALL=[]; [ALL.append(o) for v in GR.values() for o in v if o not in ALL]; cur=[None]
def use(k):
    if cur[0]!=k: cur[0]=k; show(ALL,False); show(GR[k],True)
SH=[('4a',33.083,35.208,s4a),('4c',38.25,40.458,s4c),('4e',42.875,45.125,s4e),('4f',45.125,47.083,s4f),('m2',67.833,68.583,m2)]; KEY={'m2':'a','4a':'a','4c':'c','4e':'e','4f':'f'}
G.upd.insert(0,lambda t:[use(KEY[n_]) for n_,a_,b_,_ in SH if a_-.001<=t<b_-.001])
if opt.get('shots'): SH=[s for s in SH if s[0] in opt['shots'].split(',')]
fr=[int(x) for x in opt['f'].split(',')] if 'f' in opt else None
render(SH,OUT,fr,int(opt.get('step',1)),int(opt.get('pct',100)))
