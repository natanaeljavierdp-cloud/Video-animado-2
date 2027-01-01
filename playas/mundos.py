"""Las tres playas y sus objetos."""
from lib import *
import lib
S_=lambda a,b,x:(lambda k:k*k*(3-2*k))(np.clip((x-a)/(b-a),0,1))
# ---------------- VARADERO: recta, larga y abierta
vxs=lambda y:14*np.sin(y/330)+2.5*np.sin(y/61)
def vf(x,y):
    d=x-vxs(y); u=-d; h=np.where(d>0,-.05*np.minimum(d,150)+.95*np.exp(-((d-50)/11)**2)-.25*np.exp(-((d-14)/8)**2),.07*np.minimum(u,26))+(1+1.5*fbm(x,y,.03))*S_(40,70,u)+.10*(fbm(x,y,.35,3)-.5)*S_(1,6,u); return h,d,S_(46,62,u)
def rpos(f,n,xr,yr,seed,ok):
    """n puntos al azar que cumplen ok(dist,x,y); devuelve (x,y,h)"""
    r=np.random.RandomState(seed); P=np.stack([r.uniform(*xr,n),r.uniform(*yr,n)],1); h,d,v=f(P[:,0][None],P[:,1][None]); k=ok(d[0],P[:,0],P[:,1]); return np.column_stack([P,h[0]])[k]
def varadero(y0,y1,step=.45,casas=True,far=2600,dx=.4):
    W_=Terr(vf,axis((-420,-70,9),(-70,-30,1.2),(-30,32,dx),(32,80,1.5),(80,420,12)),axis((-400,y0,8),(y0,y1,step),(y1,y1+300,2.5),(y1+300,far+500,10)),'varadero',axis((-34,32,dx),(32,90,1.4),(90,400,8),(400,3600,60)),axis((-700,y0,8),(y0,y1,step),(y1,y1+300,2.5),(y1+300,4600,25)),tint=(1.,.955,.875),k_=1.12,veg=(.95,1.45,.55))
    P=rpos(vf,5200,(-60,-10),(-200,far),1,lambda d,x,y:(-d>27)&(-d<44)); P=P[:900]; scatter('palmas',PALMS(),P-[0,0,.15],np.random.RandomState(2).uniform(.8,1.25,len(P)),tilt=.05)
    P=rpos(vf,26000,(-130,-20),(-200,far),3,lambda d,x,y:(-d>42)&(-d<85)); scatter('arbusto',SHRUB(),P[:9000]-[0,0,.1],np.random.RandomState(4).uniform(1.1,2.6,min(9000,len(P))),tilt=.1)
    P=rpos(vf,9000,(-260,-50),(-200,far),5,lambda d,x,y:(-d>62)); scatter('arbol',TREES(),P[:3600]-[0,0,.3],np.random.RandomState(6).uniform(.9,1.7,min(3600,len(P))),tilt=.06)
    if casas:
        ys=np.arange(-150,1500,15.); xs=vxs(ys)-17-3*np.sin(ys*3.3); P=np.column_stack([xs,ys,W_.hs(np.column_stack([xs,ys]))]); P=P[(np.abs(ys-0)>9)&(np.abs(ys-430)>12)]; scatter('palapas',[palapa()],P,np.ones(len(P)),tilt=.03)
    return W_
# ---------------- FLAMENCO: herradura con colinas verdes
def ff(x,y):
    q=np.where(y<150,np.sqrt((x/130)**2+((y-150)/150)**2),np.abs(x)/130+.0026*(y-150)**2/(np.abs(y-150)+70)); u=(q-1)*np.where(y<150,140,130); d=-u; side=S_(-10,120,y); n=fbm(x+900,y+900,.0085,5,3)
    hill=78*S_(0,1,np.clip((u-(34-20*side))/(190-60*side),0,1))*(.35+1.05*n); hill*=1-S_(330,480,y); h=np.where(d>0,-.052*np.minimum(d,170)+.5*np.exp(-((d-60)/16)**2),.07*np.minimum(u,15))+hill+.10*(fbm(x,y,.4,3)-.5)*S_(1,6,u)
    return h,d,S_(20-10*side,30-12*side,u)
def flamenco(detail=None,step=1.3,trees=1.):
    if detail: a,b,c,e,s=detail; ax=axis((-620,-170,9),(-170,a,1.8),(a,b,s),(b,170,1.8),(170,620,9)); ay=axis((-420,-60,8),(-60,c,1.8),(c,e,s),(e,170,1.8),(170,520,7)); wy=axis((min(-8,e-4),e,s),(e,170,1.5),(170,1000,12),(1000,4000,70)); wx=axis((-2500,-300,70),(-300,-136,6),(-136,a,1.5),(a,b,s),(b,136,1.5),(136,300,6),(300,2500,70))
    else: ax=axis((-620,-170,8),(-170,170,step),(170,620,8)); ay=axis((-420,-60,8),(-60,170,step),(170,520,7)); wx=axis((-2500,-300,70),(-300,-136,6),(-136,136,step*.75),(136,300,6),(300,2500,70)); wy=axis((-8,170,step*.75),(170,1000,12),(1000,4000,70))
    W_=Terr(ff,ax,ay,'flamenco',wx,wy,tint=(1.,.945,.86),k_=1.08,veg=(1.05,1.75,.50)); r=np.random.RandomState
    P=rpos(ff,int(52000*trees),(-520,520),(-380,460),11,lambda d,x,y:(-d>27-13*S_(-10,120,y))&(ff(x[None],y[None])[0][0]>1.)); k=int(len(P)*.38); scatter('arbol',TREES(),P[:k]-[0,0,.5],r(1).uniform(.8,1.75,k),tilt=.08); scatter('arbusto',SHRUB(),P[k:]-[0,0,.15],r(2).uniform(1.6,4.,len(P)-k),tilt=.12)
    P=rpos(ff,1500,(-110,110),(-50,90),13,lambda d,x,y:(-d>17)&(-d<27)); P=P[(np.hypot(P[:,0]-14,P[:,1]+10)>9)][:130]; scatter('palmas',PALMS(),P-[0,0,.15],r(3).uniform(.7,1.05,len(P)),tilt=.06); return W_
# ---------------- PLAYA RINCÓN: montaña, selva, palmeras a la orilla y río
rys=lambda x:.0009*x*x; rxr=lambda y:12*np.sin(y/38.)+5*np.sin(y/17.+1)
RC=-32.  # poza
def rzr(y): return 1.75*S_(13.2,15.6,-y)+.004*np.maximum(0,-y-17.5)
def rhw(y): return 4.6+5.*S_(12,-2,-y)+1.5*np.exp(-((y-RC)/6.)**2)
def rf(x,y):
    d=y-rys(x); u=-d; n=fbm(x+500,y+2500,.0042,4,7); m=270*S_(150,620,u)*(.25+1.05*n)+16*S_(70,220,u)*n; h=np.where(d>0,-.055*np.minimum(d,150)+.5*np.exp(-((d-50)/14)**2),.085*np.minimum(u,15))+.95*S_(11,20,u)+.5*S_(16,40,u)+m+.12*(fbm(x,y,.4,3)-.5)*S_(1,6,u); veg=S_(13,20,u)
    dx=np.abs(x-rxr(y)); hw=rhw(y); z=rzr(y); dp=.85+.6*np.exp(-((y-RC)/7.)**2); bed=z-dp*np.clip(1-(dx/hw)**2,-.0,1)+.55*S_(0,1,(dx-hw)/3.2); k=S_(hw+2.2,hw+9,dx); k=np.where(d>0,1-(1-k)*S_(10,0,d),k); return bed*(1-k)+h*k,d,veg*S_(.5,3.,dx-hw)
def rio_mesh(y0=-330,y1=6,st=.28,nu=34):
    ys=axis((y0,-70,1.2),(-70,-20,st),(-20,y1,st*.7)); u=np.linspace(-1.25,1.25,nu); Yv,Uv=np.meshgrid(ys,u,indexing='ij'); hw=rhw(Yv); X=rxr(Yv)+Uv*hw; Z=rzr(Yv); o=gmesh('rio',X,Yv,Z,water_mat('rio')); me=o.data; h,d,v=rf(X,Yv); attrf(me,'prof',np.maximum(Z-h,0)); cai=np.maximum(S_(12.6,13.4,-Yv)*S_(17.2,15.4,-Yv)*.74,.72*S_(8.,12.6,-Yv)*S_(14.5,13.2,-Yv)); attrf(me,'cai',cai)
    l=me.uv_layers.new(name='UVMap'); li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li); l.data.foreach_set('uv',np.stack([X,Yv],-1).reshape(-1,2).astype(np.float32)[li].ravel()); W=dict(ob=o,X=X,Y=Yv,Z=Z,cai=cai,co=np.stack([X,Yv,Z],-1).astype(np.float32),spl=None)
    def up(t):
        z=Z+.018*np.sin(X*2.1+Yv*1.7+t*3.1)+.012*np.sin(X*4.3-Yv*3.2+t*4.7)+cai*.07*np.sin(X*3.1+Yv*5+t*11); c=cai
        if W['spl']:
            (x0,y0_,t0,A)=W['spl']; q=t-t0
            if q>0: R=np.hypot(X-x0,Yv-y0_); z=z+A*.22*np.exp(-q*1.1)*np.sin(5*R-13*q)*np.exp(-R*.35)*(R<2.9*q+.3)+(-.5*A*np.exp(-(R/.6)**2)*math.exp(-q*9)); c=np.maximum(cai,A*np.exp(-((R-.5-1.1*min(q,1.6))/.9)**2)*math.exp(-q*.75)); attrf(me,'cai',c)
        W['co'][...,2]=z; me.vertices.foreach_set('co',W['co'].ravel()); me.update()
    G.upd.append(up); return W
def rincon(detail=None,trees=1.,step=1.3,claro=False):
    if detail: a,b,c,e,s=detail; ax=axis((-760,-190,11),(-190,a,1.7),(a,b,s),(b,190,1.7),(190,760,11)); ay=axis((-900,-260,11),(-260,c,1.5),(c,e,s),(e,max(e+1,90),1.5),(max(e+1,90),260,9)); wx=axis((-2600,-260,70),(-260,a,2.),(a,b,s),(b,260,2.),(260,2600,70)); wy=axis((-4,max(e,10),s),(max(e,10),90,1.3),(90,500,9),(500,4200,70))
    else: ax=axis((-760,-190,11),(-190,190,step),(190,760,11)); ay=axis((-900,-260,11),(-260,90,step),(90,260,9)); wx=axis((-2600,-260,70),(-260,260,step),(260,2600,70)); wy=axis((-4,90,step*.6),(90,500,9),(500,4200,70))
    W_=Terr(rf,ax,ay,'rincon',wx,wy,tint=(1.,.915,.79),k_=1.02,veg=(.85,1.55,.42)); R_=rio_mesh(); r=np.random.RandomState; dr=lambda x,y:np.abs(x-rxr(y))-rhw(y)
    P=rpos(rf,int(60000*trees),(-720,720),(-880,10),21,lambda d,x,y:(-d>17)&(dr(x,y)>2.6)); q_=(P[:,0]-rxr(RC))*(claro or 1); P=P[~((q_>0)&(q_<36)&(P[:,1]>RC-16)&(P[:,1]<RC+32))] if claro else P; nr=np.hypot(P[:,0],P[:,1]*.6)<190; A=P[nr][:int(5200*trees)]; B=P[~nr]
    scatter('selva1',TREES(),A-[0,0,.3],r(1).uniform(1.3,2.6,len(A)),tilt=.08); scatter('selva2',TREES(),B-[0,0,1.],r(2).uniform(2.2,3.9,len(B)),tilt=.08)
    P=rpos(rf,9000,(-240,240),(-60,62),23,lambda d,x,y:(-d>3.2)&(-d<30)&(dr(x,y)>1.8)); P=P[:1000]; P=P[np.hypot(P[:,0]-CH[0],P[:,1]-CH[1]+3)>5.]; scatter('palmas',PALMS(),P-[0,0,.15],r(3).uniform(.8,1.3,len(P)),tilt=.10)
    P=rpos(rf,12000,(-90,90),(-280,-16),24,lambda d,x,y:(dr(x,y)>2.)&(dr(x,y)<26)); P=P[:420]; P=P[np.hypot(P[:,0]-rxr(RC)-6,P[:,1]-RC)>5]; q_=(P[:,0]-rxr(RC))*(claro or 1); P=P[~((q_>0)&(q_<22)&(P[:,1]>RC-8)&(P[:,1]<RC+22))] if claro else P; scatter('palmas2',PALMS(),P-[0,0,.15],r(4).uniform(.9,1.5,len(P)),tilt=.12)
    P=rpos(rf,90000,(-50,50),(-270,-14),25,lambda d,x,y:(dr(x,y)>.5)&(dr(x,y)<13)); P=P[np.hypot(P[:,0]-rxr(RC)-6.5,(P[:,1]-RC)*.8)>2.6]; n=len(P); q=n//3; scatter('helecho',src('fern_02',['fern_02_a','fern_02_b','fern_02_c']),P[:q],r(5).uniform(1.1,2.4,q),tilt=.15); scatter('hojas',src('calathea_orbifolia_01',['calathea_orbifolia_01_a','calathea_orbifolia_01_b','calathea_orbifolia_01_c']),P[q:2*q],r(6).uniform(1.6,3.4,q),tilt=.15); scatter('mata',SHRUB(),P[2*q:2*q+2600],r(7).uniform(.8,1.9,len(P[2*q:2*q+2600])),tilt=.15)
    ro=src('rock_moss_set_01',[f'rock_moss_set_01_rock0{i}' for i in range(1,7)]); ra=random.Random(4); P=[];S=[]
    for i in range(46): y=-12.8-ra.random()*3.6; x=float(rxr(y))+ra.uniform(-1,1)*(float(rhw(y))+1.2); P.append((x,y,float(rzr(y))-.30-.3*ra.random())); S.append(ra.uniform(.25,.7))
    for i in range(70):
        y=ra.uniform(-120,-18); sd=ra.choice((-1,1)); 
        if abs(y-RC)<6 and sd>0: continue
        P.append((float(rxr(y))+sd*(float(rhw(y))+ra.uniform(-.5,.8)),y,float(rzr(y))-.35)); S.append(ra.uniform(.3,.9))
    scatter('rocas',ro,np.array(P),np.array(S),seed=3,tilt=.2); return W_,R_
CH=(25.,0.)
# ---------------- objetos
def pix(im,fn):
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4); fn(a,w,h); im.pixels.foreach_set(a.ravel()); im.update()
def sin_nombre(o):
    """borra las letras de la placa de popa del modelo"""
    def f(a,w,h):
        x0,x1=int(540/1400*w),int(943/1400*w); y0,y1=int((1-375/1400)*h),int((1-327/1400)*h); g=a[y0:y1,int(523/1400*w):int(541/1400*w)].mean(1,keepdims=True); rs=np.random.RandomState(3).rand(y1-y0,x1-x0,1).astype(np.float32); a[y0:y1,x0:x1]=g*(.94+.12*rs); a[y0:y1,x0:x1,3]=1
    for m in o.data.materials:
        if not m or not m.name.startswith('ship_pinnace_aft'): continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and not n.image.get('limpia'): n.image['limpia']=1; pix(n.image,f)
def etiquetas_lisas(obs):
    for o in obs:
        for s in o.material_slots:
            m=s.material
            if not m or not any(k in m.name for k in ('vinea','intertwine','clearwater')) or m.get('lisa'): continue
            m['lisa']=1
            for b in [n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
                for k in ('Base Color','Metallic','Roughness','Normal','Alpha'):
                    for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
                b.inputs['Base Color'].default_value=(.82,.74,.55,1); b.inputs['Metallic'].default_value=0; b.inputs['Roughness'].default_value=.6; b.inputs['Alpha'].default_value=1
def barco(s=.62):
    o=src('ship',['barco'],os.path.dirname(G.A)+'/barco.blend')[0].copy(); link(o); sin_nombre(o); o.scale=(s,)*3; return o
def motor(parent=None):
    """motorcito fuera de borda de caricatura (1 u de alto)"""
    e=link(bpy.data.objects.new('motor',None),parent); R=mat('mot_r',(.85,.05,.03),.25,coat=.8); B=mat('mot_b',(.93,.93,.9),.3,coat=.5); K=mat('mot_k',(.03,.03,.035),.4); M_=mat('mot_m',(.7,.7,.72),.25,1.)
    box('capo',(0,0,.78),(.34,.46,.34),R,.10,e,seg=5); box('franja',(0,0,.66),(.355,.475,.07),B,.03,e,seg=3); box('tapa',(0,0,.97),(.16,.22,.05),K,.02,e); box('cuello',(0,.02,.35),(.13,.24,.6),B,.05,e,seg=3); box('placa',(0,.06,.06),(.24,.36,.025),K,.01,e); box('cuello2',(0,.02,-.02),(.07,.20,.16),K,.02,e,seg=3); lathe('bulbo',[(0,-.22),(.05,-.16),(.075,0),(.06,.14),(0,.24)],K,24,e,(0,.02,-.10)).rotation_euler=(D(90),0,0); box('quilla',(0,.02,-.26),(.02,.16,.22),K,.008,e); h=link(bpy.data.objects.new('helice',None),e); h.location=(0,.30,-.10)
    for k in range(3): q=ball('pala',(0,0,0),.1,M_,h,16,(.55,.12,1.1)); q.rotation_euler=(0,k*2*math.pi/3,0); q.location=(math.sin(k*2*math.pi/3)*.10,0,math.cos(k*2*math.pi/3)*.10)
    box('pinza',(0,-.20,.42),(.22,.16,.22),K,.03,e); tube('palanca',[(0,-.22,.62),(0,-.5,.70),(0,-.72,.72)],.028,K,10,e); return e,h
class Humo:
    def __init__(s,n=42,gris=.42):
        m=bpy.data.materials.get('humo')
        if not m: m,k,b,o=newmat('humo'); T=k.time(); f=k('LayerWeight',.5,out='Facing'); z=k.noise(k('TexCoord',out='Object'),1.9,5.,k.m('MULTIPLY',T,.7)); a=k.m('MULTIPLY',k.m('POWER',k.m('SUBTRACT',1.,f),2.3),k.rng(z,.28,.60,.15,1.,True)); k.l.new(k('MixShader',k.m('MULTIPLY',a,k.at('dens','Fac') if False else .85,cl=True),k('BsdfTransparent'),k('BsdfDiffuse',(gris,gris,gris*1.02))),o.inputs[0])
        r=random.Random(5); s.p=[(ball('bocanada',(0,0,-99),1.,m,None,24),r.uniform(0,1),r.uniform(-1,1),r.uniform(-1,1),r.uniform(.8,1.3)) for _ in range(n)]; s.n=n
    def set(s,t,t0,org,k=1.,dur=1.5,rate=26):
        for i,(o,a,b,c,z) in enumerate(s.p):
            bt=t0+i/rate; q=t-bt
            if q<0 or q>dur*1.6: o.location=(0,0,-99); continue
            o.location=Vector(org)+Vector((b*.25*q+.30*q,c*.28*q,1.25*q-.15*q*q+.05*b))*k; R=k*z*(.10+.34*(1-math.exp(-q*2.2)))*(1-.55*max(0,(q-dur)/(.6*dur))); o.scale=(R,R,R); o.rotation_euler=(b*3+q,c*3,a*6)
def tank_mat():
    m=bpy.data.materials.get('tanque')
    if m: return m
    m,k,b,o=newmat('tanque'); p=k('TexCoord',out='Object'); r=k.mix(1.,k.tex('rusty_metal_02_d',k.sc(p,.6),box=True),(1.25,.95,.8),'MULTIPLY'); n1=k.noise(k('VectorMath',p,(3.1,1.7,9.2),operation='ADD'),.95,3.); n2=k.noise(k('VectorMath',p,(7.1,4.7,1.2),operation='ADD'),1.15,3.); cols=k.ramp(n1,[(0,(.02,.30,.62)),(.40,(.02,.42,.60)),(.44,(.92,.50,.02)),(.50,(.95,.62,.05)),(.535,(.80,.06,.16)),(.585,(.82,.10,.22)),(.62,(.04,.48,.22)),(1,(.06,.5,.26))],'CONSTANT'); cols=k.mix(k.rng(n2,.56,.575,0.,1.),cols,(.90,.86,.76)); v=k('TexVoronoi',p,out=None); v.inputs['Scale'].default_value=1.35; ring=k.m('MULTIPLY',k.rng(v.outputs['Distance'],.20,.215,0.,1.),k.rng(v.outputs['Distance'],.255,.27,1.,0.)); cols=k.mix(ring,cols,(.95,.85,.15)); dis=k.rng(v.outputs['Distance'],.13,.14,1.,0.); cols=k.mix(dis,cols,(.90,.20,.45))
    g=k.noise(p,2.6,10.,ro=.68); z=k('SeparateXYZ',p,out=2); pe=k.rng(k.m('ADD',g,k.m('MULTIPLY',k.rng(z,.55,1.3,.16,0.),1.)),.465,.53,0.,1.); d=k.tex('rusty_painted_metal_r',k.sc(p,.5),True,True); cols=k.mix(k.rng(g,.38,.52,.0,.45),cols,(.42,.33,.22)); c=k.mix(pe,cols,r); k.l.new(c,b.inputs['Base Color']); k.l.new(k.rng(pe,0.,1.,.5,.88),b.inputs['Roughness']); nm=k('NormalMap',.7,k.tex('rusty_metal_02_n',k.sc(p,.6),True,True)); k.l.new(k.bump(k.m('MULTIPLY',pe,-1.),.5,.006,k.bump(g,.35,.02,nm)),b.inputs['Normal']); return m
def prism(name,prof,y0,y1,m):
    b=bmesh.new(); A=[b.verts.new((x,y0,z)) for x,z in prof]; B=[b.verts.new((x,y1,z)) for x,z in prof]; n=len(prof); b.faces.new(A); b.faces.new(B[::-1])
    for i in range(n): b.faces.new((A[(i+1)%n],A[i],B[i],B[(i+1)%n]))
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(name); b.to_mesh(me); me.materials.append(m); return link(bpy.data.objects.new(name,me))
def apply(o):
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me; return o
def mod(o,ty,**k):
    m=o.modifiers.new(ty,ty); [setattr(m,a,b) for a,b in k.items()]; return m
def tanque(corte=False):
    """tanque abandonado: cañón hacia +X; corte quita la mitad y>0"""
    M=tank_mat(); MK=mat('oruga',(.16,.085,.05),.9,noisec=3.); e=link(bpy.data.objects.new('tanque',None)); O=[]
    lo=prism('bajo',[(-2.75,.55),(-2.95,.95),(-2.95,1.15),(2.5,1.15),(2.92,.86),(2.62,.52)],-.80,.80,M); up_=prism('alto',[(-2.98,1.02),(-2.92,1.66),(-2.55,1.86),(1.35,1.86),(2.55,1.10),(2.45,1.02)],-1.31,1.31,M)
    mod(up_,'BOOLEAN',object=lo,operation='UNION',solver='EXACT'); apply(up_); bpy.data.objects.remove(lo); mod(up_,'BEVEL',width=.035,segments=2,limit_method='ANGLE'); apply(up_); IN=mat('interior',(.55,.53,.44),.85,noisec=2.2)
    li=prism('inB',[(-2.67,.62),(-2.87,.97),(-2.87,1.3),(2.2,1.3),(2.80,.88),(2.58,.60)],-.73,.73,IN); ai=prism('inA',[(-2.90,1.09),(-2.84,1.60),(-2.52,1.79),(1.32,1.79),(2.38,1.15),(2.34,1.09)],-1.24,1.24,IN); mod(ai,'BOOLEAN',object=li,operation='UNION',solver='EXACT'); apply(ai); bpy.data.objects.remove(li); mod(up_,'BOOLEAN',object=ai,operation='DIFFERENCE',solver='EXACT',material_mode='TRANSFER'); apply(up_); bpy.data.objects.remove(ai); c=lathe('cil',[(0,1.7),(.80,1.7),(.80,2.1),(0,2.1)],M,48,None,(.05,0,0)); c.modifiers.clear(); mod(up_,'BOOLEAN',object=c,operation='DIFFERENCE',solver='EXACT'); apply(up_); bpy.data.objects.remove(c); O.append(up_)
    # torreta fundida
    b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=64,v_segments=32,radius=1)
    for v in b.verts:
        x,y,z=v.co; n=2.7; r=(abs(x)**n+abs(y)**n+abs(z)**n)**(1/n); x,y,z=x/r,y/r,z/r; v.co=(.05+x*(1.22 if x>0 else 1.38),y*1.06*(1-.10*max(0,x)),2.20+z*.42*(1-.12*max(0,x)))
    bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=(0,0,1.88),plane_no=(0,0,1),clear_inner=True); me=bpy.data.meshes.new('torreta'); b.to_mesh(me); me.materials.append(M); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); T=link(bpy.data.objects.new('torreta',me)); mod(T,'SOLIDIFY',thickness=.08,offset=-1); apply(T); O.append(T)
    O.append(box('mantelete',(1.27,0,2.22),(.26,.92,.52),M,.09,seg=4)); ca=lathe('canon',[(.055,2.9),(.055,0),(.135,0),(.135,.35),(.10,.5),(.085,2.6),(.105,2.62),(.105,2.9),(.055,2.9)],M,40); ca.rotation_euler=(0,D(87.5),0); ca.location=(1.35,0,2.22); O.append(ca)
    O.append(lathe('cupula',[(0,.0),(.34,0),(.34,.13),(.27,.15),(.27,.05),(0,.05)],M,40,None,(-.35,-.35,2.60))); h=lathe('escotilla',[(0,0),(.30,0),(.30,.04),(0,.06)],M,40,None,(-.72,-.35,2.86)); h.rotation_euler=(0,D(-72),0); O.append(h)
    for y in (-1.06,1.06):
        O.append(box('guarda',(-.1,y,1.06),(5.4,.52,.035),M,.01)); P=[]; cx=[(-2.55,.78,.40),(2.52,.82,.40)]
        # recorrido de la oruga
        for a in np.linspace(D(-90),D(90),13): P.append((2.50+.36*math.cos(a),.66+.34*math.sin(a) ))
        for x in np.linspace(2.3,-2.3,24): P.append((x,1.0-.03*math.sin((x+2.3)/4.6*math.pi*3)**2))
        for a in np.linspace(D(90),D(270),13): P.append((-2.50+.36*math.cos(a),.66+.34*math.sin(a)))
        for x in np.linspace(-2.1,2.1,22): P.append((x,.06))
        P=[Vector((x,y,z)) for x,z in P]; L=[0]; 
        for i in range(len(P)): L.append(L[-1]+(P[(i+1)%len(P)]-P[i]).length)
        n=76
        for j in range(n):
            s=L[-1]*j/n; i=max(q for q in range(len(P)) if L[q]<=s); f=(s-L[i])/max(1e-6,L[i+1]-L[i]); a,b_=P[i],P[(i+1)%len(P)]; d=(b_-a).normalized(); q=box('pad',a.lerp(b_,f),(.135,.42,.05),MK,.012); q.rotation_euler=(0,-math.atan2(d.z,d.x),0); g=box('diente',(0,0,-.05),(.04,.06,.07),MK,0,q); O+=[q,g]
        for x in (-2.0,-1.45,-.35,.20,1.30,1.85):
            w=lathe('rueda',[(0,-.11),(.07,-.11),(.09,-.05),(.20,-.04),(.24,-.11),(.26,-.11),(.26,.11),(.24,.11),(.20,.04),(.09,.05),(.07,.11),(0,.11)],M,36,None,(x,y,.34)); w.rotation_euler=(D(90),0,0); O.append(w)
        for x in (-1.72,-.07,1.58): O.append(box('bogie',(x,y*.93,.58),(.50,.16,.36),M,.05,seg=3))
        for x in (-2.50,2.50):
            w=lathe('sprocket',[(0,-.13),(.10,-.13),(.12,-.06),(.28,-.06),(.31,-.09),(.31,.09),(.28,.06),(.12,.06),(.10,.13),(0,.13)],M,30,None,(x,y,.66)); w.rotation_euler=(D(90),0,0); O.append(w)
    for x,z,a in ((-2.2,1.86,0),(-1.7,1.86,0)): O.append(box('rejilla',(x,0,z+.02),(.36,1.5,.05),M,.015))
    for y in (-.5,.5): q=box('visor',(2.0,y,1.49),(.34,.40,.08),M,.03); q.rotation_euler=(0,D(32.5),0); O.append(q)
    bpy.context.view_layer.update()
    if corte:
        CO=mat('corte',(.42,.045,.012),.6)
        cu=box('cortador',(0,5.02,1),(20,10,10),CO); T.data.materials.append(IN)
        for p in T.data.polygons: p.material_index=int((p.center-Vector((.05,0,2.15))).dot(p.normal)<0)
        for o in list(O):
            if o.name.startswith('diente'): continue
            if o.modifiers: apply(o)
            o.data=o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world=Matrix(); ys=[v.co.y for v in o.data.vertices]
            if min(ys)>=.0: bpy.data.objects.remove(o); O.remove(o); continue
            if max(ys)>.02: mod(o,'BOOLEAN',object=cu,operation='DIFFERENCE',solver='EXACT',material_mode='TRANSFER'); apply(o)
        bpy.data.objects.remove(cu)
        for o in [q for q in O if q.name.startswith('diente')]: bpy.data.objects.remove(o); O.remove(o)
        # interior claro por dentro y montón de arena
        sa=grid('arena_in',-2.72,2.35,-.72,.015,110,30,lambda x,y:.64+.42*np.exp(-((x+1.3)/.9)**2)+.30*np.exp(-((x-1.2)/.8)**2)+.10*fbm(x,y,2.2,4)+.10*np.exp(-((y+.7)/.25)**2),sand_mat('arena_int')); O.append(sa); attrf(sa.data,'veg',np.zeros(len(sa.data.vertices)))
        b=bmesh.new(); nx=110; z=[sa.data.vertices[(29)*nx+i].co.copy() for i in range(nx)]; A=[b.verts.new(v) for v in z]; B=[b.verts.new((v.x,v.y,.56)) for v in z]; [b.faces.new((B[i],B[i+1],A[i+1],A[i])) for i in range(nx-1)]; me=bpy.data.meshes.new('borde'); b.to_mesh(me); me.materials.append(mat('arena_corte',(.72,.58,.38),.9,noisec=14)); O.append(link(bpy.data.objects.new('borde',me)))
    bpy.context.view_layer.update()
    for o in O:
        if o.parent is None: mw=o.matrix_world.copy(); o.parent=e; o.matrix_world=mw
    return e
def cangrejo(parent=None):
    e=link(bpy.data.objects.new('cangrejo',None),parent); m=mat('cangrejo',(.85,.17,.03),.35,coat=.5); k=mat('ojo_c',(.01,.01,.01),.1); ball('cuerpo',(0,0,.07),.08,m,e,24,(1.35,.95,.62)); L=[]
    for s in (-1,1):
        ball('ojo',(s*.03,-.06,.155),.014,k,e,12); tube('ped',[(s*.03,-.055,.10),(s*.03,-.06,.15)],.006,m,8,e)
        for j in range(4): y=-.035+.03*j; L.append(tube('pata',[(s*.08,y,.07),(s*.16,y*1.6,.11),(s*.22,y*2.1,.0)],.010,m,6,e,rr=[.013,.010,.004]))
        tube('brazo',[(s*.09,-.05,.07),(s*.15,-.10,.09),(s*.13,-.16,.11)],.013,m,8,e)
        for g in (-1,1): q=ball('pinza',(s*.125+g*.016,-.195,.125),.03,m,e,12,(.42,1.25,.55)); q.rotation_euler=(0,0,D(-g*14))
    return e
def pina_colada(parent=None):
    """0.26 m de alto"""
    e=link(bpy.data.objects.new('pina_colada',None),parent); m=bpy.data.materials.get('vidrio')
    if not m: m,k,b,o=newmat('vidrio'); k.l.new(k('MixShader',k.rng(k('Fresnel',1.45),0.,1.,.02,.55),k('BsdfTransparent',(.98,.99,.99)),k('BsdfGlossy',(1.,1.,1.),.02)),o.inputs[0])
    cr=mat('crema',(.98,.90,.62),.35,emit=.35); lathe('vaso',[(0,0),(.042,0),(.042,.004),(.008,.010),(.008,.035),(.030,.055),(.036,.09),(.027,.125),(.031,.17),(.045,.205),(.043,.205),(.029,.17),(.025,.125),(.034,.09),(.028,.057),(0,.045)],m,48,e); lathe('liquido',[(0,.047),(.0275,.058),(.0332,.09),(.0242,.125),(.0282,.17),(.040,.197),(.030,.212),(0,.222)],cr,48,e)
    ye=mat('pina',(.98,.68,.05),.45); gr=mat('pina_c',(.42,.33,.06),.7); ho=mat('pina_h',(.05,.28,.05),.5,trans=.2)
    def wedge(r0,r1,mm,w): v=[];f=[];n=10; [v.extend([(math.cos(a)*r1,y,math.sin(a)*r1),(math.cos(a)*r0,y,math.sin(a)*r0)]) for y in (-w,w) for a in [D(20+100*i/n) for i in range(n+1)]]; k=2*(n+1); [f.extend([(2*i,2*i+2,2*i+3,2*i+1),(k+2*i,k+2*i+1,k+2*i+3,k+2*i+2),(2*i,k+2*i,k+2*i+2,2*i+2),(2*i+1,2*i+3,k+2*i+3,k+2*i+1)]) for i in range(n)]; o=mesh('gajo',v,f,mm); o.parent=e; o.location=(.040,0,.195); o.rotation_euler=(0,D(25),D(20)); return o
    wedge(.004,.040,ye,.007); wedge(.040,.046,gr,.0075)
    for i in range(5): a=D(-35+18*i); tube('hj',[(.055,0,.24),(.055+math.sin(a)*.03,.004*i,.24+.05*math.cos(a)),(.055+math.sin(a)*.06,.006*i,.24+.085*math.cos(a))],.005,ho,6,e,rr=[.005,.007,.001])
    ball('cereza',(-.012,-.018,.232),.012,mat('cereza',(.75,.01,.02),.12,coat=1.),e,20); tube('pitillo',[(-.005,.005,.06),(-.022,.012,.235),(-.030,.014,.285),(-.062,.02,.31)],.0035,mat('pitillo',(.95,.12,.2),.4),10,e)
    s=sombrilla((.0,.03,.20),[(.95,.15,.35),(1,.85,.1)],tilt=(D(-18),D(-14))); s.parent=e; s.scale=(.044,)*3; return e
def silla(cols,parent=None):
    """silla de playa de lona a rayas"""
    e=link(bpy.data.objects.new('silla',None),parent); w=mat('madera_s',(.52,.30,.13),.5,coat=.3); cs=[mat('lona%02x%02x%02x'%tuple(int(x*255) for x in c),c,.85,trans=.18) for c in cols]
    for s in (-.30,.30): tube('a',[(s,-.55,.02),(s,.48,1.02)],.02,w,8,e); tube('b',[(s*.9,.48,.02),(s*.9,-.62,.42)],.02,w,8,e); tube('c',[(s*.95,.05,.36),(s*.95,.72,.02)],.017,w,8,e)
    for y,z in ((.48,1.02),(-.62,.42),(.48,.04),(-.53,.04)): tube('t',[(-.31,y,z),(.31,y,z)],.02,w,8,e)
    v=[];f=[];mi=[]; n=30; c=10
    for i in range(n+1):
        u=i/n; y=lerp(-.62,.48,u); z=lerp(.42,1.02,u)-.34*math.sin(math.pi*u)**.9*(1-.25*u)
        for j in range(c+1): v.append((-.26+.52*j/c,y,z-.02*math.sin(math.pi*j/c)))
    for i in range(n):
        for j in range(c): a=i*(c+1)+j; f.append((a,a+1,a+c+2,a+c+1)); mi.append((j//2)%len(cs))
    o=mesh('lona',v,f,cs,None,True); o.parent=e; o.data.polygons.foreach_set('material_index',mi); mod(o,'SOLIDIFY',thickness=.008); return e
class Toalla:
    def __init__(s,cols,w=1.,l=1.9):
        s.w,s.l=w,l; n,q=46,80; s.u,s.v=np.meshgrid(np.linspace(-.5,.5,n),np.linspace(-.5,.5,q)); m=bpy.data.materials.get('toalla')
        if not m: m,k,b,o=newmat('toalla'); uv=k('TexCoord',out='UV'); y=k('SeparateXYZ',uv,out=1); c=k.ramp(k.m('FRACT',k.m('MULTIPLY',y,3.)),[(i/len(cols),c) for i,c in enumerate(cols)],'CONSTANT'); k.l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.95; b.inputs['Sheen Weight'].default_value=.4; k.l.new(k.bump(k.noise(k.sc(uv,(160.,300.,1.)),1.,2.),.7,.003),b.inputs['Normal'])
        s.ob=gmesh('toalla',s.u*w,s.v*l,0*s.u,m); l_=s.ob.data.uv_layers.new(name='UVMap'); li=np.empty(len(s.ob.data.loops),int); s.ob.data.loops.foreach_get('vertex_index',li); l_.data.foreach_set('uv',np.stack([s.u+.5,s.v+.5],-1).reshape(-1,2).astype(np.float32)[li].ravel()); mod(s.ob,'SOLIDIFY',thickness=.008)
    def set(s,t,t0,t1,gz,org,rz):
        """cae ondeando de t0 a t1 sobre la altura gz(x,y)"""
        k=min(1,max(0,(t-t0)/(t1-t0))); h=1.75*(1-k**1.25); A=(1-k)**.7; u,v=s.u,s.v; z=h+.20*A*np.sin(6.5*v*1.9+t*3.2)+.12*A*np.sin(9*u+4*v-t*4.)+.35*A*(v+.5)*(1-.6*k)-.22*A*(u**2)*4; fl=.02+.018*np.sin(7*u+3*v)*np.sin(5*v+1); c,sn=math.cos(rz),math.sin(rz); x=u*s.w*(1-.10*A); y=v*s.l*(1-.14*A)+.35*A*.5; X=org[0]+x*c-y*sn; Y=org[1]+x*sn+y*c; g=gz(X,Y); Z=np.maximum(g+fl,g+z); s.ob.data.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype(np.float32).ravel()); s.ob.data.update()
class Gente:
    """personaje horneado; mezcla entre poses"""
    def __init__(s):
        with bpy.data.libraries.load(os.path.dirname(G.A)+'/humano.blend') as (a,b): b.objects=list(a.objects)
        s.C={}
        for o in b.objects: c=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',c); s.C[o.name]=c; last=o
        e=np.array([tuple(x.vertices) for x in last.data.edges]); R=s.C['anda0'].reshape(-1,3); L0=np.linalg.norm(R[e[:,0]]-R[e[:,1]],axis=1)
        for k in ('salto2','salto3','salto4'):   # vértices sueltos: se llevan al promedio de sus vecinos
            c=s.C[k].reshape(-1,3); bad=np.zeros(len(c),bool); bad[e[np.linalg.norm(c[e[:,0]]-c[e[:,1]],axis=1)>L0*3+.015].ravel()]=True
            for _ in range(3): bad[e[bad[e[:,0]]|bad[e[:,1]]].ravel()]=True
            for _ in range(200):
                m=np.zeros_like(c); n=np.zeros(len(c)); [np.add.at(m,e[:,a],c[e[:,b]]) for a,b in ((0,1),(1,0))]; [np.add.at(n,e[:,a],1) for a in (0,1)]; c[bad]=(m/np.maximum(n,1)[:,None])[bad]
        s.ob=link(last); s.ob.hide_render=False; s.op=s.ob; s.par(0,0,0)
    def par(s,frio=0.,sal=0.,mojado=0.): s.ob['frio']=float(frio); s.ob['sal']=float(sal); s.ob['mojado']=float(mojado); s.ob.update_tag()
    def pose(s,a,b=None,k=0.,loc=(0,0,0),rz=0.,rx=0.): c=s.C[a] if b is None else s.C[a]*(1-k)+s.C[b]*k; s.ob.data.vertices.foreach_set('co',c); s.ob.data.update(); s.ob.location=loc; s.ob.rotation_euler=(rx,0,rz)
class Gotas:
    """salpicadura balística instanciada"""
    def __init__(s,n,seed=1):
        s.n=n; r=np.random.RandomState(seed); a=r.rand(n)*6.283; el=np.radians(r.uniform(48,86,n)); v=r.uniform(1.6,6.2,n)*(.45+.55*r.rand(n)); s.v=np.stack([np.cos(a)*np.cos(el)*v,np.sin(a)*np.cos(el)*v,np.sin(el)*v],1); s.o=np.stack([np.cos(a),np.sin(a),0*a],1)*r.uniform(.15,.5,n)[:,None]; s.dl=r.rand(n)*.16
        m=bpy.data.materials.get('gota')
        if not m: m,k,b,o=newmat('gota'); k.l.new(k('MixShader',k.rng(k('Fresnel',1.33),0.,1.,.10,1.),k('MixShader',.62,k('BsdfTransparent',(.95,1.,.98)),k('BsdfDiffuse',(.90,.97,.96))),k('BsdfGlossy',(1.,1.,1.),.03)),o.inputs[0])
        b=ball('gota',(0,0,0),1.,m,None,12); G.sc.collection.objects.unlink(b); s.ob=scatter('gotas%d'%seed,[b],np.zeros((n,3)),.004+.017*r.rand(n)**3,seed=seed)
    def set(s,q,org,zs,k=1.):
        t=np.maximum(0,q-s.dl)[:,None]; P=np.asarray(org)+s.o+s.v*k*t+np.array([0,0,-4.9])*t*t; P[(q-s.dl<=0)|(P[:,2]<zs-.02)]=(0,0,-90); s.ob.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); s.ob.data.update()
