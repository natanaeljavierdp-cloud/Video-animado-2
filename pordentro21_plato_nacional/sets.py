from lib import *
TERRA=dict(p=None)
def fit(name,size,loc,rot=0,parent=None,axis=None):
    """importa un modelo CC0 y lo escala a 'size' (dimension mayor o eje) apoyado en loc"""
    e=model(name,(0,0,0),1,0); bpy.context.view_layer.update(); P=np.array([o.matrix_world@Vector(c) for o in e.children_recursive if o.type=='MESH' for c in o.bound_box]); lo,hi=P.min(0),P.max(0); d=hi-lo; s=size/(d.max() if axis is None else d[axis]); c=(lo+hi)/2
    w=empty(loc,parent,name+'_w'); w.rotation_euler=(0,0,rot); e.parent=w; e.scale=(s,)*3; e.location=(-c[0]*s,-c[1]*s,-lo[2]*s); return w
def ridge(x,y,cx,cy,rx,ry,H,seed):
    d=((x-cx)/rx)**2+((y-cy)/ry)**2; n=vnoise(x/45+7,y/45+7,seed,5); r=1-np.abs(vnoise(x/70+3,y/70+3,seed+1,4)*2-1); return H*np.exp(-d*1.6)*(.45+.6*n+.35*r)
def facade(x,y,w,h,col,face,parent=None,seed=0,tex='painted_plaster_wall',lod=0):
    """casa colonial: arcos, puertas de persiana, balcon de hierro, cornisas. face=+1 mira a +x, -1 a -x, 0 a -y"""
    q=np.random.default_rng(seed); e=empty((x,y,0),parent,'casa'); e.rotation_euler=(0,0,{1:math.pi/2,-1:-math.pi/2,0:0}[face])
    wall=texmat(tex,.05,tint=col,name=f'mur{col}',val=1.7,sat=.25); trim=mat('blanco_cal',[(.70,.66,.57),(.82,.79,.70)],.7,scale=.8,bump=.05); dark=mat('hueco',(.012,.010,.009),.8); D=40
    shc=[(.035,.13,.12),(.05,.10,.17),(.16,.07,.035),(.06,.15,.07)][seed%4]; sh=mat(f'persiana{seed%4}',[hsv(shc,.8),shc],.5,scale=.5); iron=mat('reja',(.012,.012,.013),.4,metal=.7); box('muro',(w,D,h),(0,D/2,h/2),wall,e)
    f1=h*.47; n=max(2,int(w/16)); bw=w/n
    for zz,hh,dd in((h-.6,1.6,2.0),(h-2.6,.7,1.2),(f1,1.1,1.4),(.9,1.8,.7)): box('corn',(w+.4,dd,hh),(0,-dd/2+.1,zz),trim,e)
    for i in range(n+1): box('pil',(1.5,.9,h),(-w/2+i*bw*.999,-.3,h/2),trim,e)
    def arch(cx,z0,ww,hh,arc,dep,m,name='arco',y0=-.02):
        a=np.linspace(0,np.pi,13); top=[(cx+ww/2*math.cos(t),z0+hh+ww/2*arc*math.sin(t)) for t in a]; pts=[(cx+ww/2,z0)]+top+[(cx-ww/2,z0)]; c=len(pts); V=[(px,y0-dep,pz) for px,pz in pts]+[(px,y0,pz) for px,pz in pts]; ctr=len(V); V.append((cx,y0-dep,z0+hh*.6)); F=[(i,(i+1)%c,ctr) for i in range(c)]+[(i,i+c,(i+1)%c+c) for i in range(c)]+[(i,(i+1)%c+c,(i+1)%c) for i in range(c)]; return mesh(name,V,F,m,False,None,e)
    slat=[]
    for i in range(n):
        cx=-w/2+(i+.5)*bw; dw=bw*.52
        arch(cx,0,dw+1.7,f1*.55,.95,.35,trim); arch(cx,0,dw,f1*.55,1,.42,dark if q.random()<.35 else sh)
        z=f1+1.2; hh=(h-f1)*.56; arch(cx,z,dw*.8+1.5,hh,.35,.30,trim); arch(cx,z,dw*.8,hh,.35,.36,dark)
        for sg in(-1,1):
            op=q.uniform(.2,1.2); o=box('hoja',(dw*.40,.22,hh),(cx+sg*dw*.4+sg*dw*.2*math.cos(op)*(1 if op>.5 else -1),-.5-dw*.2*abs(math.sin(op)),z+hh/2),sh,e,rot=(0,0,sg*-op if op>.5 else 0))
            if not lod:
                for j in range(9): slat.append((o.location.x,o.location.y-.14,z+hh*(.08+.105*j),o.rotation_euler.z,dw*.33))
    if slat:
        b=np.array([(a,b_,c_) for a in(-.5,.5) for b_ in(-.07,.07) for c_ in(-.13,.13)]); bf=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); s=np.array(slat); c,z_=np.cos(s[:,3]),np.sin(s[:,3]); R=np.zeros((len(s),3,3)); R[:,0,0]=c;R[:,0,1]=-z_;R[:,1,0]=z_;R[:,1,1]=c;R[:,2,2]=1
        inst('tablilla',(b,bf),s[:,:3],R,np.stack([s[:,4],np.ones(len(s)),np.ones(len(s))],1),sh,e)
    bl=w*.86; box('balcon',(bl,3.4,.55),(0,-1.6,f1+.9),trim,e); nb=int(bl/.9); xs=np.linspace(-bl/2+.2,bl/2-.2,nb); P=[[(a,-3.1,f1+1.1),(a,-3.1,f1+2.6),(a,-3.1,f1+4.3)] for a in xs]; tubes('barr',P,.07,iron,5,e)
    tubes('pasam',[[(-bl/2,-.2,z),(-bl/2,-3.1,z),(0,-3.1,z),(bl/2,-3.1,z),(bl/2,-.2,z)] for z in(f1+4.35,f1+1.5)],.13,iron,6,e)
    if q.random()<.7:
        for k in range(3): bush((q.uniform(-bl/2,bl/2),-2.6,f1+1.3),1.0,e,k+seed)
    return e
def bush(loc,s,parent=None,seed=0,col=None,n=60):
    q=np.random.default_rng(seed); e=empty(loc,parent,'mata'); d=q.normal(size=(n,3)); d[:,2]=np.abs(d[:,2]); d/=np.linalg.norm(d,axis=1)[:,None]; P=d*s*q.uniform(.5,1,(n,1)); u=np.linspace(-1,1,4); V=np.array([[a,b*(1-.6*a*a)*.5,.2*(a*a)] for a in u for b in u]); F=np.array([[i*4+j,i*4+4+j,i*4+5+j,i*4+j+1] for i in range(3) for j in range(3)])
    inst('hoja',(V,F),P,rotm(d+q.normal(size=d.shape)*.5,q.random(n)*6.3),s*.42*q.uniform(.7,1.2,n),mat('follaje',[(.02,.09,.012),(.06,.18,.025),(.10,.25,.04)],.45,vary=.3,scale=1,coat=.15),e); return e
def poinsettia(loc,s=1,parent=None,seed=0):
    e=empty(loc,parent,'pascua'); q=np.random.default_rng(seed); lathe('tiesto',[(0,0),(.5*s,0),(.68*s,.9*s),(.75*s,.9*s),(.75*s,1.02*s),(.6*s,1.02*s),(.55*s,.85*s),(0,.85*s)],M()['clay'],32,parent=e); u=np.linspace(-1,1,5); w=[.05,.75,1,.6,.03]; V=np.array([[a,b*.42*w[i],-.18*a*a+.08*b*b] for i,a in enumerate(u) for b in(-1,0,1)]); F=np.array([[i*3+j,i*3+3+j,i*3+4+j,i*3+j+1] for i in range(4) for j in range(2)])
    red=mat('bractea',[(.42,.006,.010),(.62,.02,.02)],.45,vary=.2,scale=2,coat=.1); gr=mat('follaje',[(.02,.09,.012),(.06,.18,.025),(.10,.25,.04)],.45,vary=.3,scale=1,coat=.15)
    for k in range(7):
        a=k*2.4; r=.62*s*math.sqrt(k/7); c=np.array([r*math.cos(a),r*math.sin(a),1.75*s-r*.35]); 
        for m_,n,sz,dz in((gr,7,.52,-.16),(red,8,.44,0),(red,6,.28,.06)):
            an=np.arange(n)*6.283/n+q.random(); P=np.stack([np.cos(an)*sz*s*.85,np.sin(an)*sz*s*.85,np.full(n,dz*s)],1)+c; R=np.zeros((n,3,3)); ca,sa=np.cos(an),np.sin(an); R[:,0,0]=ca;R[:,1,0]=sa;R[:,0,1]=-sa;R[:,1,1]=ca;R[:,2,2]=1; inst('br',(V,F),P,R,sz*s,m_,e)
        inst('ce',(B2[0],B2[1]),c+q.normal(size=(6,3))*.04*s,rrot(6),.03*s,M()['yellow'],e)
    return e
def spoon(D,mt,L=3.6,s=1.0,parent=None):
    """cuchara a lo largo de +x, concha en el origen"""
    e=empty((0,0,0),parent,'cuchara'); 
    def fn(u,v):
        a=v*2*np.pi; r=u; X=.52*s*r*np.cos(a)*(1+.12*np.cos(a)); Y=.36*s*r*np.sin(a); return np.stack([X,Y,-.17*s*(1-r**2.2)],-1)
    o=grid('concha',12,40,fn,mt,e); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.045*s; x=np.linspace(.45*s,L,14); z=.02+.16*np.sin(np.clip((x-.4)/1.4,0,1)*np.pi/2)*s; tubes('mango',[np.stack([x,0*x,z],1)],(np.interp(x,[.45*s,1.0,L-.4,L],[.11,.055,.10,.13])*s)[None],mt,12,e,flat=.45); return e
def beads(P,cols,r,parent=None,e=9):
    for i,c in enumerate(cols):
        q=P[i::len(cols)]; inst('luz',(B2[0],B2[1]),q,rrot(len(q)),r,emis(f'foco{i}{e}',c,e),parent)
def table(D,w=16,d=7.5,y0=-3.6,tex='wood_table_worn',val=1.0,n=6):
    pw=d/n
    for i in range(n): box('tabla',(w,pw*.985,.32),(0,y0+pw*(i+.5),-.16),texmat(tex,.13,val=val,rot=math.pi/2 if tex=='brown_planks_03' else 0,name=f'{tex}{i}m{val}'),None,.03)
    box('faldon',(w-.6,.3,1.1),(0,y0+.4,-.85),texmat(tex,.13,val=val*.8),None,.03)
    for x in(-w/2+.8,w/2-.8):
        for y in(y0+.7,y0+d-.7): box('pata',(.7,.7,8),(x,y,-4.3),texmat(tex,.13,val=val*.8),None,.04)
def garnish(D,items):
    for n,s,l,r in items: fit(n,s,l,r)
def tomato(loc,r,parent=None,rot=0):
    D=M(); b=ball(10); v=b[0].copy(); a=np.arctan2(v[:,1],v[:,0]); q=np.hypot(v[:,0],v[:,1]); v[:,2]*=.80; v*=(1+.035*np.cos(a*5)*q)[:,None]; v[:,2]-=.22*np.exp(-(q/.28)**2)*(v[:,2]>0); e=empty(loc,parent,'tomate'); e.rotation_euler=(.12,.1,rot); mesh('t',v*r+[0,0,r*.8],b[1],D['tomato'],True,None,e)
    u=np.linspace(0,1,6); tubes('caliz',[np.stack([np.cos(k)*u*.5*r,np.sin(k)*u*.5*r,r*(1.42+.10*np.sin(u*3))],1) for k in np.arange(5)*1.2566],.045*r,D['green'],6,e,flat=.4); tubes('rabo',[np.stack([0*u,0*u,r*(1.38+.28*u)],1)],.05*r,D['green'],6,e); return e
def pepper(loc,r,m,parent=None,rot=0,lay=True):
    b=ball(12); v=b[0].copy(); a=np.arctan2(v[:,1],v[:,0]); q=np.hypot(v[:,0],v[:,1]); v[:,2]=np.sign(v[:,2])*np.abs(v[:,2])**.8*1.25; w=1+.10*np.cos(a*4)*q; v[:,0]*=w*(1+.14*v[:,2]);v[:,1]*=w*(1+.14*v[:,2]); v[:,2]-=.3*np.exp(-(q/.3)**2)*(v[:,2]>0); e=empty((loc[0],loc[1],loc[2]+r*(.95 if lay else 1.2)),parent,'aji'); e.rotation_euler=(math.pi/2*.95 if lay else .1,0,rot); mesh('a',v*r,b[1],m,True,None,e); u=np.linspace(0,1,6); tubes('rabo',[np.stack([.1*r*u**2,0*u,r*(.9+.6*u)],1)],.09*r,M()['green'],8,e); return e
# =====================================================================  TERRAZA (escenas 1, 2 y 6)
CU,PR,DO=-2.85,0.,2.85
def terraza():
    D=M(); setup(); world('qwantani_afternoon',.85,rot=2.2,sky=2.6); sun((.95,-.25,-.55),4.6); area((-7,-9,9),(0,0,0),6,900,(1,.9,.78)); table(D,18,10.4,-6.7,n=8)
    mj=jungle(); sea(loc=(0,900,-62),size=2600)
    def h(x,y):
        z=-58+ridge(x,y,-170,330,150,120,120,1)+ridge(x,y,330,430,170,130,170,4)+ridge(x,y,60,640,200,80,75,8)+ridge(x,y,-40,60,120,80,44,3)-22*np.clip((y-150)/40,0,1)*np.clip((x+10)/50,0,1); return np.where(y<30,np.minimum(z,-9-.6*(30-y)*0),z)
    terrain('isla',-420,420,8,760,h,mj,230)
    for i,(x,y,hh,l) in enumerate([(-13,17,26,3),(15,20,25,-3),(-24,42,33,4),(27,48,36,-4),(-9,70,33,2),(40,80,38,3),(12,95,32,-2)]): palm((x,y,float(h(np.array([x*1.]),np.array([y*1.]))[0])-1),hh,None,(l,1),i)
    cols=[(1,.72,.32),(.45,.80,.85),(1,.52,.45),(.95,.90,.75),(.55,.82,.55),(.98,.62,.40)]
    for i in range(11):
        x=-78+i*15.5; y=118+(i%3)*14; e=facade(x,y,16,26+(i*7%3)*5,cols[i%6],0,None,i,lod=1); e.location.z=-46+(i%4); e.scale=(.85,)*3
        box('techo',(16,30,1.2),(x,y+16,-46+(i%4)+.85*(26+(i*7%3)*5)+1),texmat('clay_roof_tiles_02',.12),rot=(.12,0,0))
    trim=mat('blanco_cal',[(.70,.66,.57),(.82,.79,.70)],.7,scale=.8,bump=.05); box('baranda',(60,1.0,.8),(0,9.0,-3.1),trim,bev=.08); box('zoc',(60,1.2,.7),(0,9.0,-7.4),trim)
    for i in range(38): lathe('bal',[(.30,-7.1),(.30,-6.8),(.18,-6.6),(.42,-5.7),(.36,-5.2),(.15,-4.2),(.28,-3.8),(.28,-3.5)],trim,14,loc=(-28+i*1.5,9.0,0))
    box('piso',(80,40,.4),(0,-10,-8),texmat('floor_tiles_04',.12))
    for x in(-6.6,6.7): bush((x*1.25,7.2,-3.6),2.6,None,int(x*3)+90,n=150)
    garnish(D,[('food_lime_01',.66,(-1.6,-4.3,0),.4),('food_lime_01',.6,(-1.0,-4.75,0),2),('yellow_onion',1.0,(3.7,-4.3,0),1),('wooden_spoon',3.4,(1.0,-5.2,0),1.2),('yellow_onion',.9,(-3.6,-5.3,0),2)]); tomato((-3.6,-3.9,0),.46,rot=.5); tomato((-2.75,-4.5,0),.40,rot=2); pepper((2.5,-4.0,0),.40,D['red'],rot=.8); pepper((.3,-4.15,0),.38,D['green'],rot=2.2); [bush((x,y,.0),.42,None,300+i,n=55) for i,(x,y) in enumerate(((-2.2,-5.6),(3.0,-5.5)))]
    dishes=[ropa_vieja(D,(CU,0,0)),gandules(D,(PR,0,0)),bandera(D,(DO,0,0))]; flags=[Flag(c,(x-1.27,2.35,0),D,2.5,1.667,polez=3.6,ph=i*1.7) for i,(c,x) in enumerate((('cu',CU),('pr',PR),('do',DO)))]
    st=[Steam((x,.1,.35),1.9,2.7,None,.26,ph=i*3.3) for i,x in enumerate((CU,PR,DO))]
    # lupa
    L=empty((0,0,0),None,'lupa'); a=np.linspace(0,2*np.pi,65)[:-1]; R=.62; sec=np.linspace(0,2*np.pi,13)[:-1]; V=np.array([[(R+.055*math.cos(s))*math.cos(t),(R+.055*math.cos(s))*math.sin(t),.075*math.sin(s)] for t in a for s in sec]); F=[[i*12+j,((i+1)%64)*12+j,((i+1)%64)*12+(j+1)%12,i*12+(j+1)%12] for i in range(64) for j in range(12)]; mesh('aro',V,F,D['brass'],True,None,L)
    x=np.linspace(.66,2.0,10); tubes('mango',[np.stack([x*math.cos(-.8),x*math.sin(-.8),0*x],1)],np.interp(x,[.66,.85,.9,1.9,2.0],[.05,.05,.10,.13,.10])[None],D['wood'],16,L)
    gl=bpy.data.materials.new('lente'); gl.use_nodes=True; g=G(gl); b=g.n('BsdfPrincipled',i_Base_Color=(1,1,1,1),i_Roughness=0.0,i_IOR=1.18,i_Transmission_Weight=1.0); o=g.n('OutputMaterial'); g.l(b.outputs[0],o.inputs[0]); gl.use_raytrace_refraction=True; gl.thickness_mode='SLAB'
    u=ball(12); vv=u[0]*[.6,.6,.17]; mesh('vidrio',vv,u[1],gl,True,None,L)
    cam=Cam(32,.45)
    K1=[(-.2,(0,-12.9,5.7),(0,.7,1.05)),(.55,(-.35,-11.9,5.5),(-.35,.7,1.1)),(1.75,(CU-.45,-6.5,3.7),(CU,.7,1.42)),(3.55,(CU+.35,-6.1,3.5),(CU,.7,1.42)),(4.6,(PR-.45,-6.5,3.7),(PR,.7,1.42)),(7.35,(PR+.45,-6.1,3.5),(PR,.7,1.42)),(8.25,(DO-.45,-6.5,3.7),(DO,.7,1.42)),(9.05,(DO-.2,-6.2,3.7),(DO,.7,1.35)),(10.0,(DO-.1,-4.5,4.1),(DO,.15,.78)),(11.55,(DO+.25,-4.3,4.0),(DO,.15,.78)),(12.55,(.15,-13.0,4.6),(0,.8,2.0)),(14.8,(-.55,-11.9,4.3),(0,.8,2.05))]
    K6=[(53.9,(.7,-12.2,4.4),(0,.8,2.0)),(55.9,(.2,-13.0,5.6),(0,.75,1.15)),(58.2,(-.15,-12.4,5.6),(0,.75,1.1)),(62.5,(.3,-11.5,5.45),(0,.75,1.05))]
    KL=[(9.0,(4.9,-2.9,1.6)),(9.65,(DO-.55,-.55,1.05)),(10.2,(DO+.55,-.5,1.02)),(10.75,(DO+.05,.35,1.18)),(11.15,(DO+.1,-.15,1.15)),(11.75,(DO+2.6,-3.6,2.2))]
    def up(t):
        k=path(t,K1 if t<30 else K6); p=k[0]+hand(t,.8)
        ex=[0,0,0]; 
        if t<30:
            for i in range(3): ex[i]=back(t,12.15+.07*i,13.35+.07*i,1.0)
            lift=seg(t,11.9,12.9)
        else:
            for i in range(3): ex[i]=1-out(t,54.45+.28*i,55.2+.28*i)
            lift=1-seg(t,54.7,55.9)
        for i,d in enumerate(dishes):
            bob=ex[i]*(1+.03*math.sin(t*2+i)); d.explode(max(0,bob)*.98,spin=.35*math.sin(t*.6+i)+.25); q=(t-(55.2+.28*i)); d.root.location.z=(.16*math.exp(-q*9)*abs(math.sin(q*17)) if q>0 else 0)
            cu=(0.9,4.0,7.9)[i]; a=.13+.20*(seg(t,cu,cu+.4)*(1-seg(t,cu+1.5,cu+3))) if t<30 else .14
            flags[i].wave(t,a,5.2+0*a); flags[i].o.location.z=3.6-1.667-.05+2.25*lift; bpy.data.objects
        for f,pl in zip(flags,poles): pl.location.z=2.25*lift; [setattr(c.location,'z',2.25*lift) for c in f.e.children if c.name.startswith('bola')]
        z=[a for a in zip(KL,KL[1:]) if a[0][0]<=t<=a[1][0]]; vis=bool(z) and t<30; 
        for c in L.children: c.hide_render=not vis
        if vis: a,b=z[0]; e=ease((t-a[0])/(b[0]-a[0])); L.location=lerp(a[1],b[1],e)+[.10*math.sin(t*30)*(11.12<t<11.5),0,0]; L.rotation_euler=(.62,.10*math.sin(t*3),.12*math.sin(t*2.3))
        cam.look(p,k[1],focus=(k[1][0],-.2,.4),fstop=.42 if t>12 or t<.8 else .33); bpy.context.view_layer.update()
        for i,s in enumerate(st): s.set(t,p,1-.75*max(0,min(1,ex[i])))
    poles=[o for o in bpy.data.objects if o.name.startswith('asta')]
    up.cam=cam; up.labels=[('ROPA|VIEJA',lambda t:(CU,-1.55,.05),58.2,61.5),('ARROZ CON|GANDULES',lambda t:(PR,-1.55,.05),58.92,61.5),('LA|BANDERA',lambda t:(DO,-1.55,.05),60.1,61.5)]
    return up
# =====================================================================  MAPA 3D
def mapa():
    D=M(); setup(); world('qwantani_afternoon',.7,rot=1.0); sun((.75,.35,.4),4.2); Z=np.load(HERE+'/assets/geo.npz'); S=.25
    m=bpy.data.materials.new('tierra'); m.use_nodes=True; g=G(m); p=g.n('BsdfPrincipled',i_Roughness=.85,i_Specular_IOR_Level=.2); o=g.n('OutputMaterial'); g.l(p.outputs[0],o.inputs[0]); at=g.n('Attribute',attribute_name='var'); ge=g.n('NewGeometry'); sp=g.n('SeparateXYZ'); g.l(ge.outputs['Position'],sp.inputs[0]); nz=g.n('TexNoise',i_Scale=3.0,i_Detail=9,i_Roughness=.65); g.l(ge.outputs['Position'],nz.inputs['Vector'])
    verde=ramp(g,nz.outputs[0],[(.3,(.025,.085,.012)),(.5,(.07,.17,.025)),(.68,(.16,.23,.05))]); seco=ramp(g,nz.outputs[0],[(.3,(.36,.19,.07)),(.5,(.52,.31,.13)),(.7,(.62,.42,.21))]); mx=g.n('Mix',data_type='RGBA'); g.l(at.outputs['Fac'],mx.inputs[0]); g.l(verde,mx.inputs[6]); g.l(seco,mx.inputs[7]); pl=g.n('MapRange',i_From_Min=.002,i_From_Max=.011); g.l(sp.outputs[2],pl.inputs[0]); m2=g.n('Mix',data_type='RGBA'); g.l(pl.outputs[0],m2.inputs[0]); m2.inputs[6].default_value=(.72,.55,.32,1); g.l(mx.outputs[2],m2.inputs[7]); g.l(m2.outputs[2],p.inputs[0]); bu=g.n('Bump',i_Strength=.7,i_Distance=.03); g.l(nz.outputs[0],bu.inputs['Height']); g.l(bu.outputs[0],p.inputs['Normal'])
    def relief(k,x0,x1,y0,y1,amp,sc,cut=None,dz=0,grow=0):
        s=Z[k].astype(float)+grow; ny,nx=s.shape; X=np.linspace(x0,x1,nx); Y=np.linspace(y0,y1,ny); 
        if cut: # quita la zona que cubre el relieve fino
            for a,b,c,d in cut: s[np.ix_((Y>c)&(Y<d),(X>a)&(X<b))]=-3
        n=vnoise(np.add.outer(np.zeros(ny),X*sc)+50,np.add.outer(Y*sc,np.zeros(nx))+50,5,5); r=1-np.abs(2*vnoise(np.add.outer(np.zeros(ny),X*sc*.7)+20,np.add.outer(Y*sc*.7,np.zeros(nx))+20,9,4)-1); z=np.where(s>0,.012*np.minimum(1,s/.05)+amp*(1-np.exp(-s*sc*.55))*(.25+1.1*n*r),np.maximum(s*.5,-.12))+dz
        XX,YY=np.meshgrid(X,Y); sah=np.clip(1-np.abs(YY-23)/11,0,1)*1.7*((XX>-19)&(XX<62)); ind=np.clip(1-np.hypot((XX-72)/8,(YY-27)/6),0,1)*1.5; dry=np.clip(sah+ind+(.75 if k=='canarias' else 0)+(n-.5)*.7,0,1); dry=np.where((sah+ind<=0)&(k!='canarias'),np.clip((n-.62)*1.4,0,.3),dry)
        i=np.arange((ny-1)*nx).reshape(ny-1,nx)[:,:-1].ravel(); keep=np.maximum.reduce([z.ravel()[i],z.ravel()[i+1],z.ravel()[i+nx],z.ravel()[i+nx+1]])>-.03; i=i[keep]; f=np.stack([i,i+1,i+nx+1,i+nx],1); u,inv=np.unique(f,return_inverse=True); V=np.stack([XX.ravel()*S,YY.ravel()*S,z.ravel()],1)[u]; mesh('tierra_'+k,V,inv.reshape(f.shape),m,True,dry.ravel()[u])
    relief('mundo',-96,96,-38,46,.42,.33,[(-86.3,-59.7,9.2,27.8),(-18.6,-13.0,27.2,29.7)]); relief('caribe',-86.5,-59.5,9,28,.17,1.3); relief('canarias',-18.6,-13,27.3,29.6,.17,4.0,grow=.03)
    m=mat('agua_mapa',[(.002,.032,.075),(.005,.075,.125),(.012,.14,.18)],.12,scale=.35,bump=.3,bscale=14,stretch=(1,1.8,1)); box('mar',(400,400,.1),(0,0,-.05),m)
    ship=fit('dutch_ship_large_01',.62,(0,0,-.03)); wm=mat('espuma',(.8,.9,.92),.6); 
    sl=[o for o in ship.children_recursive if 'sails' in o.name][0]; bpy.context.view_layer.update(); inv=ship.matrix_world.inverted()@sl.matrix_world; vs=np.array([inv@v.co for v in sl.data.vertices]); hu=[o for o in ship.children_recursive if 'hull' in o.name][0]; ri=[o for o in ship.children_recursive if 'rigging' in o.name][0]
    ext=lambda o:np.array([(ship.matrix_world.inverted()@o.matrix_world)@Vector(c) for c in o.bound_box])[:,1]; h_,g_=ext(hu),ext(ri); bow=1 if g_.max()-h_.max()>h_.min()-g_.min() else -1; zt=vs[:,2].max(); up_=vs[:,2]>zt-.17*np.ptp(vs[:,2]); ym=(vs[up_,1].min()+vs[up_,1].max())/2; vela=mat('vela',[(.70,.62,.47),(.84,.78,.64)],.75,scale=30,sheen=.2)
    for sd in(-1,1):
        hi=vs[up_&((vs[:,1]-ym)*sd>0)]; lo=vs[(~up_)&((vs[:,1]-ym)*sd>0)]
        if len(hi) and len(lo): w0=np.ptp(hi[:,0])*.92; w1=np.ptp(lo[:,0])*.92; z0=hi[:,2].mean(); z1=lo[:,2].max()+.01; y0=hi[:,1].mean(); xc=hi[:,0].mean(); grid('gavia',14,12,lambda u,v:np.stack([xc+(u-.5)*(w0+(w1-w0)*v),y0+bow*.30*w0*np.sin(np.pi*v**.8)*(1-(2*u-1)**2*.6),z0+(z1-z0)*v],-1),vela,ship)
    print('BOW',bow)
    # estela
    wk=bpy.data.materials.new('estela'); wk.use_nodes=True; g=G(wk); tc=g.n('TexCoord'); sx=g.n('SeparateXYZ'); g.l(tc.outputs['UV'],sx.inputs[0]); n=g.n('TexNoise',i_Scale=14); g.l(tc.outputs['Object'],n.inputs['Vector']); a=g.n('MapRange',i_From_Min=.42,i_From_Max=.62); g.l(n.outputs[0],a.inputs[0]); b=g.n('ValToRGB'); b.color_ramp.elements[0].color=(.85,)*3+(1,); b.color_ramp.elements[1].color=(0,0,0,1); g.l(sx.outputs[0],b.inputs[0]); pp=g.n('Math',operation='PINGPONG',i_1=.5); g.l(sx.outputs[1],pp.inputs[0]); ed=g.n('MapRange',interpolation_type='SMOOTHSTEP',i_From_Max=.32); g.l(pp.outputs[0],ed.inputs[0]); c2=g.n('Math',operation='MULTIPLY'); g.l(ed.outputs[0],c2.inputs[1]); c=g.n('Math',operation='MULTIPLY'); g.l(a.outputs[0],c.inputs[0]); g.l(b.outputs[0],c.inputs[1]); tr=g.n('BsdfTransparent'); di=g.n('BsdfDiffuse',i_Color=(.85,.93,.95,1)); x=g.n('MixShader'); g.l(c.outputs[0],c2.inputs[0]); g.l(c2.outputs[0],x.inputs[0]); g.l(tr.outputs[0],x.inputs[1]); g.l(di.outputs[0],x.inputs[2]); oo=g.n('OutputMaterial'); g.l(x.outputs[0],oo.inputs[0]); wk.surface_render_method='BLENDED'
    wake=empty(); grid('estela',12,8,lambda u,v:np.stack([u*1.5+.12,(v-.5)*(.10+.32*u),0*u+.006],-1),wk,wake)
    q=np.array
    RT=q([(76.5,18.5),(70,15.5),(58,7),(46,-1),(38.5,-5),(28,-3),(17,1),(8,5),(-2,7.5),(-13,9),(-25,11.5),(-40,14.5),(-55,17),(-66.3,18.3)])*S
    tt=np.linspace(0,len(RT)-1,320); cr=[]
    for u in tt:
        i=min(int(u),len(RT)-2); f=u-i; P=[RT[max(0,i-1)],RT[i],RT[i+1],RT[min(len(RT)-1,i+2)]]; cr.append(.5*((2*P[1])+(-P[0]+P[2])*f+(2*P[0]-5*P[1]+4*P[2]-P[3])*f*f+(-P[0]+3*P[1]-3*P[2]+P[3])*f**3))
    cr=np.array(cr); H=lambda k:.42+.75*np.abs(np.sin(np.pi*np.clip(k/.42,0,1)))*(k<.42)+.95*np.sin(np.pi*np.clip((k-.42)/.58,0,1))*(k>=.42)
    kk=np.linspace(0,1,320); C3=np.concatenate([cr,H(kk)[:,None]],1); line=tubes('ruta',[C3],.045,emis('ruta',(1,.42,.03),2.4),8); base=np.empty(len(line.data.vertices)*3,np.float32); line.data.vertices.foreach_get('co',base); base=base.reshape(320,8,3); dots=tubes('sombra_ruta',[np.concatenate([cr,np.full((320,1),.0)],1)],.0,emis('ruta',(1,.62,.08),7),8)
    pea=mesh('gandul',PEA[0]*0,PEA[1],D['peag']); b=ball(12); bpy.data.objects.remove(pea); pea=mesh('gandul',b[0]*[.36,.33,.29],b[1],D['peag']); hil=mesh('hilio',b[0]*[.09,.04,.05]+[0,.325,0],b[1],D['pea']); hil.parent=pea; pl=point((0,0,0),25,(1,.8,.4),.3)
    cam=Cam(35,.5)
    def up(t):
        a=t<18; ln=29<t<34
        for o in ship.children_recursive: o.hide_render=ln
        for o in(line,pea,hil,dots): o.hide_render=not ln
        for o in wake.children: o.hide_render=ln
        pl.hide_render=not ln
        if a:
            k=(t-14.4)/2.7; s=np.array([-15.7-1.25*k,28.83-.02*k])*S; ang=math.pi+.12; hd=hand(t,.05); c=np.array([-16.0,28.2])*S
            pos=lerp((c[0]-.95,c[1]-1.45,1.30),(c[0]-1.25,c[1]-1.05,.80),ease(k*.9+.05)); tg=lerp((c[0]+.05,c[1]+.12,.05),(s[0]+.05,s[1]-.02,.12),ease(k*.9+.05)); sc=.5; fo=(s[0],s[1],.1); f=.35
        elif not ln:
            k=(t-19.05)/1.8; e=k*(1.6-.6*k); s=lerp((-63,30.2),(-77.6,24.4),e)*S; ang=math.pi+.42; sc=1.25; c=lerp((-64,22.5),(-79.3,22.3),ease(k)*.65+.35*k)*S; pos=(c[0]+1.3-.9*k,c[1]-3.3,2.7-.3*k); tg=(c[0],c[1]+.28,.1); fo=(s[0],s[1],.1); f=.7; hd=hand(t,.05)
        if not ln:
            ship.location=(s[0],s[1],-.03*sc+.008*math.sin(t*3)); ship.rotation_euler=(.05*math.sin(t*2.1),.035*math.sin(t*2.7+1),ang+SHIPROT); ship.scale=(sc,)*3; wake.location=(s[0],s[1],0); wake.scale=(sc*.8,sc*.8,1); wake.rotation_euler=(0,0,ang+math.pi)
        else:
            k=min(1,max(0,(t-29.42)/3.45)); e=.62*k+.38*ease(k); i=int(e*319); P=C3[i]; v=base.copy(); v[i+1:]=C3[i]; line.data.vertices.foreach_set('co',v.ravel()); line.data.update(); pu=1+.05*math.sin(t*9); pea.location=(P[0],P[1],P[2]+.02); pea.scale=(pu*1.0,)*3; pea.rotation_euler=(.4,t*4.5,.3); pl.location=(P[0],P[1]-.3,P[2]+.8); hd=hand(t,.3)
            c=P*[1,1,0]; w=math.sin(math.pi*min(1,max(0,e))); pos=(c[0]+.6-1.2*e,c[1]-7.2-3.2*w,6.8+4.2*w); tg=(c[0]-(.9*w),c[1]+.9,0); fo=(P[0],P[1],.3); f=1.1
            z=seg(t,32.5,33.5); pos=lerp(pos,(c[0]+.4,c[1]-4.6,4.2),z); tg=lerp(tg,(c[0],c[1]+.5,.0),z)
        cam.look(np.array(pos)+hd,tg,focus=fo,fstop=f)
    up.cam=cam; Lp=lambda lon,lat,z=.3:(lambda t:(lon*S,lat*S,z)); up.labels=[('ISLAS CANARIAS',Lp(-16.0,27.45,.0),14.75,17.05),('CUBA',Lp(-79.3,20.6,0),19.5,20.8),('INDIA',Lp(78.5,24,.2),29.5,30.9),('ÁFRICA',Lp(20,8,.4),30.75,32.2),('CARIBE',Lp(-68.5,15.6,0),32.35,33.25)]
    return up
SHIPROT=math.pi/2
# =====================================================================  PUCHERO
def puchero():
    D=M(); setup(); world('qwantani_afternoon',.28); sun((.9,.25,1.1),3.6); table(D,16,9.5,-5.5,'wood_table_worn',1.1,n=7); box('pared',(60,1,40),(0,10,8),texmat('painted_plaster_wall',.05,tint=(1,.93,.8),val=1.9)); area((-6,-6,8),(0,0,.5),4,420,(1,.82,.6)); area((5,4,5),(0,0,1),2,160,(1,.75,.5))
    lathe('olla',[(0,.06),(1.45,.06),(1.75,.35),(1.92,.95),(1.86,1.5),(1.72,1.72),(1.82,1.80),(1.86,1.76),(1.80,1.66),(1.98,1.45),(2.04,.95),(1.86,.28),(1.5,0),(0,0)],D['clay'],110)
    for s in(-1,1): a=np.linspace(-1.35,1.35,12); tubes('asa',[np.stack([s*(1.9+.42*np.cos(a)),.45*np.sin(a),1.25+0*a],1)],.13,D['clay'],10)
    br=mat('caldo',[(.42,.17,.035),(.55,.26,.07)],.08,coat=1,scale=3,bump=.2,bscale=5); pool('caldo',0,0,1.86,1.86,1.22,br,None,3,.0)
    fl=lambda x,y:np.full_like(x,1.24); x,y=disk(75,1.55); cover('garb',fl,x,y,(B5[0],B5[1]),.115,mat('garbanzo',[(.55,.32,.10),(.70,.46,.19)],.35,vary=.15,scale=5,coat=.5,sss=.2),None,.5,0,.1)
    x,y=disk(9,1.35); chunks('papa',fl,x,y,.30,mat('papa',[(.68,.50,.17),(.80,.64,.29)],.4,scale=4,coat=.45,sss=.25,vary=.1),None,(1,.85,.7),lift=.03); x,y=disk(8,1.4); chunks('carnep',fl,x,y,.34,D['beefraw'],None,(1.1,.8,.6),lift=.06); zc=mat('zanahoria',[(.72,.20,.015),(.85,.32,.04)],.3,scale=5,coat=.6,sss=.2,vary=.1); x,y=disk(12,1.45); slices('zan',np.stack([x,y,x*0+1.29],1),.20,.20,.07,zc,None,.5); x,y=disk(8,1.4); leaves('col',fl,x,y,.34,D['lett'],None,.04); x,y=disk(40,1.6); leaves('cc',fl,x,y,.045,D['herb'],None,.06)
    sh=[(3.1,-1.6,.0),(3.7,-.6,.0)]; fit('yellow_onion',1.0,(-3.2,-1.5,0),.4); fit('wicker_basket_01',3.4,(4.2,3.4,0),.5); fit('yellow_onion',.9,(3.0,-1.9,0),2); lathe('jarro',[(0,0),(.7,0),(.95,.7),(.8,1.6),(.45,2.1),(.6,2.5),(.5,2.5),(.35,2.1),(0,2.0)],D['clay'],48,loc=(-4.0,3.0,0))
    ld=spoon(D,mat('acero',(.86,.86,.86),.28,metal=.75),5.2,1.75); chunk=chunks('cz',lambda x,y:x*0-.18,np.array([-.2,.25,.05]),np.array([.1,-.1,.25]),.27,D['beefraw'],ld,(1,.8,.7),vs=1); st=Steam((0,.2,1.4),3.0,4.2,None,.33,2); cam=Cam(34,.42)
    def up(t):
        k=(t-17)/2.15; p=lerp((2.0,-7.6,5.6),(-.9,-5.7,4.9),ease(k*.85+.08))+hand(t,.6); cam.look(p,(0,0,1.25+.35*k),focus=(0,-.8,1.3)); z=1.2+1.35*seg(t,17.3,18.5); ld.location=(.35+.1*math.sin(t*2),-.35,z); ld.rotation_euler=(.12*math.sin(t*3),-.55,.45); bpy.context.view_layer.update(); st.set(t,p)
    up.cam=cam; up.labels=[('PUCHERO|CANARIO',lambda t:(0,-2.2,.1),17.35,19.1)]; return up
# =====================================================================  LA HABANA
def habana():
    D=M(); setup(); world('qwantani_afternoon',.9,rot=.4,sky=2.6); sun((.80,-.52,.35),4.8); area((-6,-8,8),(0,0,0),5,520,(1,.88,.74)); table(D,20,9.6,-5.9,n=7); box('calle',(66,600,.4),(0,270,-8.2),texmat('cobblestone_floor_04',.055,val=1.1))
    for s in(-1,1): box('acera',(9,600,.9),(s*29,270,-7.9),texmat('floor_tiles_04',.07),bev=.1)
    cols=[(1,.70,.30),(.42,.78,.85),(1,.50,.44),(.97,.92,.78),(.50,.80,.58),(1,.62,.36),(.60,.70,.95)]; y=10
    for i in range(7):
        w=46+(i%3)*9; 
        for s in(-1,1): e=facade(s*32,y+w/2+(6 if s>0 else 0),w,(58,70,50,64)[(i+(s>0))%4],cols[(i*2+(s>0)*3)%7],-1 if s>0 else 1,None,i*2+(s>0),lod=i>2); e.location.z=-8
        y+=w+1
    trim=mat('blanco_cal',[(.70,.66,.57),(.82,.79,.70)],.7,scale=.8,bump=.05); stone=mat('piedra',[(.42,.34,.24),(.58,.49,.36)],.85,scale=.15,bump=.3) # iglesia al fondo
    box('nave',(52,30,60),(0,430,20),stone); [box('torre',(17,17,96),(sx*24,420,40),stone) for sx in(-1,1)]; [lathe('cupula',[(9,0),(8.6,5),(6,10),(2,13),(.6,14),(.4,20),(0,20)],texmat('clay_roof_tiles_02',.1),32,loc=(sx*24,420,88)) for sx in(-1,1)]
    for sx in(-1,1): [box('camp',(6,1,14),(sx*24,411,72),mat('hueco',(.012,.010,.009),.8)) for _ in(0,)]
    for i in range(5): fit('street_lamp_01',38,((-1)**i*24.5,34+i*46,-7.4),math.pi/2*(1-(-1)**i),axis=2)
    for i,(x,yy) in enumerate(((-23,20),(22.5,30),(-23.5,62))): bush((x,yy,-4),3.6,None,i,n=140); lathe('tiesto',[(0,0),(1.6,0),(2.2,3.2),(2.4,3.2),(2.4,3.7),(0,3.5)],D['clay'],28,loc=(x,yy,-7.4))
    palm((-19,120,-8),34,None,(3,2),4); palm((20,170,-8),38,None,(-3,1),6)
    # cazuela
    C=(-.0,0); lathe('cazuela',[(0,.10),(1.75,.10),(2.0,.28),(2.12,.78),(2.2,.80),(2.2,.72),(2.1,.22),(1.8,0),(0,0)],D['iron'],110); x=np.linspace(2.1,4.4,12); tubes('mango',[np.stack([x*.94,-x*.34,.72+.12*(x-2.1)/2],1)],np.interp(x,[2.1,2.4,4.2,4.4],[.18,.13,.2,.15])[None],D['iron'],12,flat=.5)
    pool('sofr',0,0,1.96,1.96,.36,D['sauce'],None,3,.0); fl=lambda x,y:.40+.16*np.clip(1-(x*x+y*y)/3.4,0,1)
    x,y=disk(130,1.7); bed=shreds('base',fl,230,1.6,(0,0),D['fibra'],None,L=.9,r=.011); 
    # bloque de res que se deshilacha
    G_=6; n=420*G_; q=np.random.default_rng(4); K=15; gr=lambda f:np.repeat(f(n//G_),G_); s=np.linspace(-.5,.5,K); sides=5; a=2*np.pi*np.arange(sides)/sides; bases=[]; r=.0135
    for i in range(n):
        Ln=2.5*q.uniform(.86,1.05); wv=.034*np.sin(s*7+q.random()*6)+.014*np.sin(s*23+q.random()*6); bow=0; X=s*Ln; Y=wv; Zz=.5*wv; tp=np.where(np.abs(s)>.45,.5,1)*r*q.uniform(.7,1.2); bases.append(np.stack([np.repeat(X,sides),(Y[:,None]+np.cos(a)*tp[:,None]).ravel(),(Zz[:,None]+np.sin(a)*tp[:,None]).ravel()],1))
    F=np.array([[k*sides+j,k*sides+(j+1)%sides,(k+1)*sides+(j+1)%sides,(k+1)*sides+j] for k in range(K-1) for j in range(sides)]); th=gr(q.random)*6.283; rr=np.sqrt(gr(q.random)); P0=np.stack([gr(lambda m:q.normal(0,.09,m))+q.normal(0,.06,n),rr*np.cos(th)*.62,rr*np.sin(th)*.40],1); P0[:,1:]+=q.normal(0,.022,(n,2)); P0[:,2]+=3.15; ex,ey=disk(n//G_,1.32); ex=np.repeat(ex,G_)+q.normal(0,.035,n); ey=np.repeat(ey,G_)+q.normal(0,.035,n); P1=np.stack([ex,ey,fl(ex,ey)+.04+gr(q.random)*.15+q.random(n)*.03],1); yaw=np.clip(gr(q.random)*6.28+q.normal(0,.05,n),0,6.28); R=np.zeros((n,3,3)); R[:,0,0]=np.cos(yaw);R[:,0,1]=-np.sin(yaw);R[:,1,0]=np.sin(yaw);R[:,1,1]=np.cos(yaw);R[:,2,2]=1
    order=np.argsort(np.argsort(P0[:,2]+.25*gr(q.random)+.02*q.random(n)-.3*np.abs(P0[:,1]))); t0=20.95+order/n*3.0
    fib=Movers('fibras',(np.array(bases),F),P0,P1,R,1.0,t0,.62,D['fibra'],None,spin=0); curl=gr(lambda m:q.choice([-1,1],m)*q.uniform(.9,3.4,m))*q.uniform(.85,1.15,n); BB=np.array(bases); Ls=s.repeat(sides)
    def fext(v,p,k):
        # orientacion inicial = eje x del bloque; gira y se riza al caer
        c=curl[:,None]*k[:,None]+1e-4; L_=(1-.66*k)[:,None]*2.5; u=Ls[None]; X0=np.sin(c*u)/c*L_; Y0=(1-np.cos(c*u))/c*L_; bx=BB[...,1]*(1+.6*k[:,None]); x=X0-bx*np.sin(c*u); y=Y0+bx*np.cos(c*u); z=BB[...,2]-np.sin(np.pi*k)[:,None]*np.abs(X0)*.30+.045*np.sin(u*9+yaw[:,None])*k[:,None]-.5*k[:,None]*0
        an=yaw2*ease_v(k); c_,s_=np.cos(an)[:,None],np.sin(an)[:,None]; return np.stack([x*c_-y*s_,x*s_+y*c_,z],2)+p[:,None]
    ease_v=lambda k:k*k*(3-2*k); yaw2=np.where(yaw>np.pi,yaw-2*np.pi,yaw)*.8
    def dropper(nm,base,n,sz,mt,ta,tb,z=.12,spin=5,h=7.2,dur=.62,mi=None):
        x,y=disk(n,1.45); Pe=np.stack([x,y,fl(x,y)+z+rng.random(n)*.1],1); Ps=Pe*[.55,.55,0]+np.stack([rng.normal(0,.35,n),rng.normal(0,.3,n),np.full(n,h)+rng.random(n)],1); return Movers(nm,base,Ps,Pe,rotm(np.tile([0,0,1.],(n,1))+rng.normal(size=(n,3))*.35,rng.random(n)*6.28),sz*rng.uniform(.85,1.15,n),rng.uniform(ta,tb,n),dur,mt,spin=spin,mi=mi)
    w=ball(6); wv=w[0].copy(); wv=np.sign(wv)*np.abs(wv)**.75*[1,.62,.55]; wv[:,2]+=.35*wv[:,0]**2; xs=np.linspace(-1,1,9); sb=[]; 
    for k in range(9):
        for j in range(8): t_=2*np.pi*j/8; sb.append([.75*math.sin(xs[k]*1.2),.75*math.cos(xs[k]*1.2)-.5+.03*math.cos(t_)*(1 if abs(xs[k])<1 else .4),.17*math.sin(t_)*(1 if abs(xs[k])<1 else .4)])
    SB=(np.array(sb),np.array([[k*8+j,k*8+(j+1)%8,(k+1)*8+(j+1)%8,(k+1)*8+j] for k in range(8) for j in range(8)]))
    WG,WI=wedge(); dr=[dropper('tom',WG,30,.42,[D['tomato'],D['tomin']],21.4,22.0,.16,mi=WI),dropper('ajr',SB,24,.42,D['red'],22.2,22.75),dropper('ajv',SB,20,.42,D['green'],22.25,22.8),dropper('ce',SB,16,.40,D['onion'],22.3,22.9),dropper('saz',(B2[0],B2[1]),420,.020,mat('especia',[(.55,.16,.02),(.70,.33,.04)],.7,vary=.4),22.95,23.6,.16,.01,6.4,.55),dropper('hoj',(B2[0]*[1,.45,.08],B2[1]),60,.085,D['herb'],23.0,23.8,.2,9,6.6,.7)]
    garnish(D,[('yellow_onion',.95,(-3.3,-1.7,0),1),('food_lime_01',.6,(-2.6,-2.5,0),.4)]); tomato((-3.6,.2,0),.5,rot=.5); tomato((-1.2,-3.4,0),.45,rot=2); tomato((-2.1,-3.1,0),.40,rot=1); pepper((1.5,-3.6,0),.42,D['green'],rot=2.0); fit('food_lime_01',.62,(5.7,-3.3,0),1); pepper((8.4,-3.0,0),.42,D['red'],rot=2.0); tomato((6.6,-3.7,0),.42,rot=1); pepper((3.1,-2.2,0),.40,D['red'],rot=.8)
    st=Steam((0,.2,.8),3.0,4.0,None,.34,1); X2=7.0
    dish=ropa_vieja(D,(X2,-.3,0)); fg=Flag('cu',(X2-1.35,2.1,0),D,2.7,1.8,polez=3.9); st2=Steam((X2,0,.4),1.9,2.8,None,.3,5)
    cam=Cam(33,.42); K=[(20.7,(1.5,-8.0,4.6),(0,.3,2.6)),(21.7,(.7,-7.0,4.2),(0,.2,2.45)),(23.3,(-.7,-6.6,4.5),(0,.1,1.7)),(24.6,(-.2,-5.6,4.9),(.1,0,.9)),(25.55,(X2-.9,-6.7,4.0),(X2,.6,1.5)),(27.6,(X2+.6,-5.4,3.6),(X2,.7,1.5))]
    def up(t):
        p,tg=path(t,K); q=t-25.92; shk=(.10*math.exp(-q*7)*math.sin(q*55) if q>0 else 0); p=p+hand(t,.7)+[0,0,shk]; fib.set(t,fext); [d.set(t) for d in dr]
        kd=min(1,max(0,(t-25.45)/.47)); z=5.6*(1-kd**2.2) if kd<1 else .22*math.exp(-q*8)*abs(math.sin(q*18)); dish.root.location.z=z; dish.root.rotation_euler=(.35*(1-kd),.2*(1-kd),2.2*(1-kd)); dish.explode(.10*math.exp(-q*6)*abs(math.sin(q*13)) if q>0 else .05*(1-kd))
        for o in dish.root.children_recursive: o.hide_render=t<25.3
        fg.wave(t,.13+.16*seg(t,25.8,26.0)*(1-seg(t,26.4,27.4)),5.4); cam.look(p,tg,focus=(tg[0],-.4,.6)); bpy.context.view_layer.update(); st.set(t,p,.35+.65*seg(t,22,23.4)); st2.set(t,p,seg(t,26,26.6))
    up.cam=cam; up.labels=[]; return up
# =====================================================================  PUERTO RICO: casa de campo en Navidad
def campo():
    D=M(); setup(); world('kiara_9_dusk',1.0,rot=2.6,tint=(1,.86,.80),sky=1.3); sun((1.15,.0,-.9),1.5,(1,.62,.38)); table(D,20,9.6,-5.8,'wood_table_worn',1.25,n=7); area((-5,-7,7),(0,0,.8),4,520,(1,.80,.58)); area((6,-5,5),(0,0,1),3,240,(1,.72,.5)); mj=jungle()
    def h(x,y): return -9+np.clip((y-60)/60,0,1)*(ridge(x,y,-150,300,130,130,130,11)+ridge(x,y,130,330,150,140,160,14)+ridge(x,y,0,480,240,90,150,17)+8*vnoise(x/20+5,y/20+5,3,3))
    terrain('monte',-400,400,6,620,h,mj,220); box('patio',(120,60,.3),(0,-10,-8.9),texmat('grass_path_2',.05))
    # casa jibara
    H=empty((-19,46,-8.8),None,'casa'); H.rotation_euler=(0,0,.30); pw=texmat('blue_painted_planks',.07,val=1.35); tr=mat('blanco_cal',[(.70,.66,.57),(.82,.79,.70)],.7,scale=.8,bump=.05); wd=texmat('brown_planks_03',.08,val=.9); zn=texmat('rusty_metal_02',.05,tint=(1,.75,.65),val=1.3)
    box('cuerpo',(34,24,19),(0,14,12.5),pw,H); box('piso',(38,36,1),(0,8,2.6),wd,H); [box('zanco',(1,1,4),(x,y,.6),wd,H) for x in(-17,-6,6,17) for y in(-8,8,24)]; [box('poste',(.8,.8,16),(x,-8.5,11),tr,H) for x in(-18,-6,6,18)]; box('viga',(38,1,1),(0,-8.5,19),tr,H)
    for s in(-1,1): box('techo',(42,20.5,.5),(0,14+s*9.2,26.4),zn,H,rot=(-s*.50,0,0))
    box('alero',(42,14,.5),(0,-3.6,20.4),zn,H,rot=(.2,0,0)); mesh('gablete',[(-17,2,21.8),(-17,26,21.8),(-17,14,29),(17,2,21.8),(17,26,21.8),(17,14,29)],[(0,2,1),(3,4,5)],pw,False,None,H); lit=emis('ventana',(1,.52,.16),1.5)
    for x,w,z0,hh in((-10.5,6,8,8),(10.5,6,8,8),(0,6,3.2,13)): box('luzv',(w,.3,hh),(x,1.9,z0+hh/2),lit,H); [box('marco',(.6,.7,hh+.8),(x+s*w/2,1.7,z0+hh/2),tr,H) for s in(-1,0,1) if s or z0>5]; box('dint',(w+1.2,.8,.7),(x,1.7,z0+hh),tr,H); [box('post',(w*.5,.3,hh),(x+s*w*.86,1.3,z0+hh/2),mat('persiana1',(.05,.10,.17),.5),H) for s in(-1,1)]
    P=[[(x,-8.8,3.2),(x,-8.8,6.5)] for x in np.linspace(-18,18,31) if abs(x)>3]; tubes('bar',P,.2,tr,6,H); [box('pas',(15,.6,.5),(x,-8.8,6.6),tr,H) for x in(-10.5,10.5)]; box('gr',(6,5,1.4),(0,-12.4,1.0),wd,H)
    point((-17,28,6),5200,(1,.65,.3),1.5); cols=[(1,.10,.05),(1,.62,.12),(.10,.85,.20),(.12,.35,1),(1,.72,.30)]
    def strand(a,b,sag,n): u=np.linspace(0,1,n); return np.stack([a[i]+(b[i]-a[i])*u for i in range(3)],1)-np.stack([0*u,0*u,sag*4*u*(1-u)],1)
    ir=mat('cable',(.01,.015,.01),.6); S1=[strand((-15,9,9.6),(1,15,8.8),2.0,40),strand((1,15,8.8),(17,8,10),2.2,40),strand((-13,22,13),(16,26,13.5),3,48)]
    for q_ in S1: tubes('cable',[q_],.035,ir,5); beads(q_-[0,0,.16],cols,.17,None,14)
    E_=np.stack([np.linspace(-18.5,18.5,40),np.full(40,-10.5),np.full(40,19.0)-.5*np.abs(np.sin(np.linspace(0,12,40)))],1); beads(E_,cols,.32,H,14); [box('palo',(.5,.5,20),(x,y,1),wd) for x,y in((-15,9),(1,15.3),(17,8))]
    for i,(x,y,hh,l) in enumerate([(14,34,30,-3),(24,58,38,-4),(-40,64,40,4),(4,78,36,2),(36,90,40,3)]): palm((x,y,-9),hh,None,(l,1),i+20)
    for i in range(14): bush((rng.uniform(-6,34),rng.uniform(24,60),-8),rng.uniform(2.5,4.5),None,i,n=110)
    poinsettia((-4.7,1.5,0),1.05,None,1); poinsettia((4.8,1.7,0),1.05,None,2); poinsettia((-2.75,-3.0,0),.62,None,3); fg=Flag('pr',(-.15,3.0,0),D,2.7,1.8,polez=5.3,ph=2)
    # caldero entero (llega) y cortado
    prof=[(0,.10),(1.70,.10),(1.86,.22),(1.92,.5),(1.95,1.62),(2.12,1.68),(2.12,1.76),(1.98,1.76),(1.90,1.70)]; outp=[(1.90,1.70),(2.05,1.62),(2.02,.45),(1.93,.12),(1.72,0),(0,0)]; W=empty(None or (0,0,0),None,'entero'); lathe('cal',prof[:-1]+[(2.12,1.68),(2.05,1.62),(2.02,.45),(1.93,.12),(1.72,0),(0,0)],D['alu'],120,parent=W)
    def asa(par): [tubes('asa',[np.stack([s*(2.05+.42*np.cos(a)),.5*np.sin(a),1.45+.05*np.cos(a)],1)],.10,D['alu'],10,par) for s in(-1,1) for a in[np.linspace(-1.4,1.4,14)]]
    asa(W); hW=mound(0,0,1.9,1.9,.45,3,.7,.12); hw=lambda x,y:1.32+hW(x,y); solid('gw',hw,0,0,1.86,1.86,D['ricey'],W,1); x,y=disk(4200,1.84); cover('gwa',hw,x,y,RICE,.075,D['ricey'],W,.35); x,y=disk(130,1.7); cover('gwp',hw,x,y,PEA,.075,D['pea'],W,.4,.04); x,y=disk(16,1.4); chunks('gwc',hw,x,y,.22,D['pork'],W,(1,.85,.75),lift=.1); x,y=disk(18,1.5); strips('gws',hw,x,y,D['red'],W,L=.5,w=.06,lift=.08)
    C=empty((0,0,0),None,'corte'); hp=[(r,z) for r,z in prof[:-1]]+[(2.12,1.68),(2.05,1.62),(2.02,.45),(1.93,.12),(1.72,0),(0,0)]; lathe('mitad',hp,D['alu'],80,0,math.pi,C); V=[(r,0,z) for r,z in hp]; nV=len(V); inn=[(0,.10),(1.70,.10),(1.86,.22),(1.92,.5),(1.95,1.62)]; ou=[(0,0),(1.72,0),(1.93,.12),(2.02,.45),(2.05,1.64)]
    for s in(-1,1): mesh('canto',[(s*r,-.004,z) for r,z in inn]+[(s*r,-.004,z) for r,z in ou],[(i,i+1,i+6,i+5) for i in range(4)],mat('canto',(.80,.79,.76),.22,metal=1),False,None,C)
    asa(C); 
    def half(n,z0,z1,R=1.86,yy=(-.03,.05)): x=rng.uniform(-R,R,n); z=rng.uniform(z0,z1,n); lim=np.interp(z,[.1,.22,.5,1.7],[1.66,1.82,1.88,1.9]); return np.stack([x*lim/R,rng.uniform(*yy,n),z],1)
    top=lambda x,y:1.30+.22*np.clip(1-(x*x+y*y)/3.6,0,1)
    def halftop(n,R=1.84): x,y=disk(n*2+50,R); k=y>0; return x[k][:n],y[k][:n]
    def fallers(nm,base,P1,sz,mt,ta,tb,byz=True,spin=4,dur=.5,H0=4.0,N=None):
        n=len(P1); o=(P1[:,2]-P1[:,2].min())/(np.ptp(P1[:,2])+1e-6) if byz else rng.random(n); t0=ta+(tb-ta)*np.clip(o*.85+.15*rng.random(n),0,1); P0=P1*[.5,1,0]+np.stack([rng.normal(0,.2,n),rng.normal(0,.12,n)-.0,np.full(n,H0+2.6)+rng.random(n)*1.2],1); R=rrot(n) if N is None else rotm(N+rng.normal(size=(n,3))*.45,rng.random(n)*6.28); return Movers(nm,base,P0,P1,R,sz*rng.uniform(.88,1.12,n),t0,dur,mt,C,spin=spin)
    cub=chunk_base(3,.4,3,.1); FN=lambda n:np.tile([0,-1.,.15],(n,1)); FR=[]
    def soil(nm,z0,z1,mt,ztop=None):
        ins=[(1.60,.105),(1.80,.22),(1.87,.5),(1.89,1.62)]; rz=lambda z:np.interp(z,[.1,.22,.5,1.62],[1.62,1.80,1.87,1.89]); zs=np.linspace(z0,z1,8); a=np.linspace(0,np.pi,49); V=[];F=[]
        for z in zs: V+=[(rz(z)*math.cos(t),rz(z)*math.sin(t),z) for t in a]
        for i in range(7): F+=[(i*49+j,i*49+j+1,(i+1)*49+j+1,(i+1)*49+j) for j in range(48)]+[(i*49,(i+1)*49,(i+1)*49+48,i*49+48)]
        o=mesh(nm,V,F,mt,False,None,C); u=np.linspace(0,1,14); T=[(rz(z1)*r*math.cos(t),rz(z1)*r*math.sin(t),(top(np.array(rz(z1)*r*math.cos(t)),np.array(rz(z1)*r*math.sin(t))) if ztop else z1)) for r in u for t in a]; mesh(nm+'t',T,[(i*49+j,i*49+j+1,(i+1)*49+j+1,(i+1)*49+j) for i in range(13) for j in range(48)],mt,True,None,o); return o
    oil=soil('aceite',.10,.33,mat('sofr_b',[(.42,.13,.015),(.58,.24,.03)],.12,coat=1,scale=5)); body=soil('arrozb',.10,1.30,D['ricey'],True)
    n=230; 
    for mt,k in((D['red'],0),(D['green'],1),(D['onion'],2)): P=np.concatenate([half(n//3,.32,.46),np.stack([*halftop(n//2,1.7),.34+.08*rng.random(n//2)],1)]); FR.append(('s',fallers('sof'+str(k),cub,P,.075,mt,33.15,33.75,False,5,.4,3.4)))
    P=np.concatenate([half(26,.3,.42),np.stack([*halftop(60,1.6),.36+.05*rng.random(60)],1)]); FR.append(('s',fallers('gan0',PEA,P,.085,D['pea'],33.42,34.2,False,5,.45)))
    P=half(5600,.31,1.53); lim=top(P[:,0],P[:,1]*0); P=P[P[:,2]<lim-.02]; FR.append(('r',fallers('arr',RICE,P,.078,D['ricey'],34.3,35.15,True,3,.42,3.8,FN(len(P))))); x,y=halftop(3400); P=np.stack([x,y,top(x,y)+.02*rng.random(len(x))],1); FR.append(('r',fallers('arrt',RICE,P,.078,D['ricey'],34.85,35.3,False,3,.42,3.8,np.tile([0,0,1.],(len(P),1)))))
    P=half(2100,.10,.31,yy=(-.055,.02)); FR.append(('r',fallers('peg',RICE,P,.080,D['ricep'],34.15,34.45,True,2,.35,3.8,FN(len(P))))); P=half(75,.46,1.32,yy=(-.05,.0)); FR.append(('r',fallers('gan1',PEA,P,.083,D['pea'],34.5,35.25,True,4,.42))); x,y=halftop(70,1.7); P=np.stack([x,y,top(x,y)+.05],1); FR.append(('r',fallers('gan2',PEA,P,.083,D['pea'],35.0,35.4,False,4,.42)))
    P=np.array([(-1.25,.02,.62),(-.55,.03,1.02),(.25,.02,.55),(.95,.03,.98),(1.45,.02,.60),(-.15,.03,1.20),(.6,.02,.82),(-.9,.02,.95)]); FR.append(('c',fallers('cer1',chunk_base(8),P,.23,D['pork'],35.2,35.6,False,3,.42))); x,y=halftop(11,1.4); P=np.stack([x,y,top(x,y)+.12],1); FR.append(('c',fallers('cer2',chunk_base(9),P,.25,D['pork'],35.25,35.75,False,4,.42))); x,y=halftop(16,1.5); P=np.stack([x,y,top(x,y)+.07],1); 
    # pedazo de pegao
    G_=empty((0,0,0),None,'pegao'); f=lambda x,y:.10*np.sin(x*1.6+.5)*np.cos(y*1.3); a=np.linspace(0,2*np.pi,49)[:-1]; ed=lambda t:.78*(1+.16*np.sin(3*t+1)+.09*np.sin(7*t)+.05*np.sin(13*t)); V=[(ed(t)*r*math.cos(t),ed(t)*.72*r*math.sin(t),float(f(ed(t)*r*math.cos(t),ed(t)*r*math.sin(t)))+dz) for dz in(.05,-.07) for r in np.linspace(0,1,8) for t in a]; F=[(k*384+i*48+j,k*384+i*48+(j+1)%48,k*384+(i+1)*48+(j+1)%48,k*384+(i+1)*48+j) for k in(0,1) for i in range(7) for j in range(48)]+[(7*48+j,7*48+(j+1)%48,384+7*48+(j+1)%48,384+7*48+j) for j in range(48)]; crust=mat('costra',[(.16,.05,.01),(.42,.17,.025),(.58,.27,.05)],.3,scale=5,coat=.7,bump=.7,bscale=18); mesh('costra',V,F,crust,True,None,G_)
    for dz,n in((.06,950),(-.08,700)): t=rng.random(n)*6.283; r=np.sqrt(rng.random(n))*1.0; x=ed(t)*r*np.cos(t); y=ed(t)*.72*r*np.sin(t); inst('gp',RICE,np.stack([x,y,f(x,y)+dz+.03*rng.random(n)],1),rotm(np.tile([0,0,1.],(n,1))+rng.normal(size=(n,3))*.4,rng.random(n)*6.28),.080,D['ricep'],G_)
    inst('gpp',PEA,np.array([(.2,.1,.12),(-.3,-.12,.1),(.45,-.15,.11)]),rrot(3),.083,D['pea'],G_)
    sil=mat('acero',(.86,.86,.86),.28,metal=.75); wo=D['wood']; SP=[(sil,-2.75,.30,.0),(wo,-.35,.35,.05),(sil,.62,.42,.10),(wo,2.55,.30,.02),(sil,3.5,.35,-.05)]; sp=[spoon(D,m,3.7,.95) for m,*_ in SP]
    tpS=empty((3.4,-1.9,0)); fit('food_lime_01',.6,(-3.4,-2.3,0),1); garnish(D,[('yellow_onion',.95,(3.7,-1.9,0),1)]); lid=empty((-3.6,.6,0),None,'tapa'); lathe('tapa',[(0,.34),(1.4,.24),(2.0,.05),(2.12,0),(2.12,-.06),(1.98,-.02),(1.35,.16),(0,.26)],D['alu'],96,parent=W); st=Steam((0,.5,1.6),3.2,3.9,None,.34,1); tapa=[o for o in W.children if o.name.startswith('tapa')][0]
    cam=Cam(34,.42); K=[(27.2,(2.6,-9.6,4.6),(.2,1.0,2.0)),(28.2,(1.2,-8.6,4.3),(.1,1.0,1.8)),(29.6,(-.5,-7.9,4.1),(0,1.0,1.75)),(33.1,(.9,-7.9,3.6),(0,.6,1.7)),(34.5,(.3,-7.1,3.3),(0,.4,1.4)),(35.8,(-.5,-7.2,3.2),(0,.5,1.5)),(37.3,(-.2,-7.7,3.3),(0,.8,1.9)),(38.35,(.35,-3.9,1.3),(.1,0,.55)),(38.75,(.3,-3.9,1.4),(.1,0,.65)),(39.55,(.0,-8.0,3.5),(0,.3,2.55)),(41.6,(-.5,-7.1,3.5),(0,.3,2.75))]
    hits=[39.62,40.02,40.42,40.8]
    def up(t):
        p,tg=path(t,K); ent=t<31; shk=sum(.045*math.exp(-(t-h_)*9)*math.sin((t-h_)*60) for h_ in hits if t>h_); p=p+hand(t,.6)+[0,0,shk]
        for o in W.children_recursive: o.hide_render=not ent
        for o in C.children_recursive: o.hide_render=ent
        if ent: q=t-28.15; k=min(1,max(0,(t-27.35)/.8)); W.location=(6*(1-out(t,27.3,28.1)),0,3.2*(1-k*k) if k<1 else .12*math.exp(-q*8)*abs(math.sin(q*16))); W.rotation_euler=(0,.25*(1-k),.8*(1-k)); u=out(t,28.45,29.2); tapa.location=(-3.1*u,.9*u,1.80+2.4*math.sin(u*math.pi*.55)); tapa.rotation_euler=(.15*u,-.75*u,0)
        else:
            oil.hide_render=t<33.3 or t>34.6; [setattr(c,'hide_render',oil.hide_render) for c in oil.children]; g_=min(1,max(.02,(t-34.62)/.72)); body.scale=(1,1,g_); body.location=(0,.012,.10*(1-g_)); body.hide_render=t<34.6; [setattr(c,'hide_render',t<34.6) for c in body.children]
            for tag,m in FR: m.set(t)
        gp=t>38.4 and not ent
        for o in G_.children: o.hide_render=not gp
        for s in sp:
            for o in s.children: o.hide_render=not gp or t<39.0
        if gp:
            u=back(t,38.45,39.35,1.3); wob=sum(.16*math.exp(-(t-h_)*5)*math.sin((t-h_)*20) for h_ in hits if t>h_); G_.location=(.05+wob*.8,-.35*u,.35+3.0*u+.05*math.sin(t*4)); G_.rotation_euler=(1.05*u+.25*wob,.3*math.sin(t*2)+wob*1.5,.5*math.sin(t*1.3)+wob)
            for i,(s,(m,an,el,_)) in enumerate(zip(sp,SP)):
                d=0
                for j,h_ in enumerate(hits): d=max(d,math.exp(-((t-h_-.012*i)/.10)**2)) if t<h_+.8 else d
                rad=lerp(5.5,1.12,out(t,39.05,39.55))-.42*d+.12*math.sin(t*5+i*2)*(1-d); c=np.array(G_.location); ca,sa=math.cos(an),math.sin(an); s.location=(c[0]+rad*ca*1.0,c[1]+rad*sa*.55-.15,c[2]+(-.55+.35*(i%3)+.16*math.sin(t*6+i)*(1-d))); s.rotation_euler=(.5*math.sin(i*2.1)+.25*math.sin(t*7+i)*(1-d),-el+.25*d,an if True else 0)
        a=.11+.20*(seg(t,36.3,36.5)*(1-seg(t,37,38))); fg.wave(t,a,5.2); cam.look(p,tg,focus=(tg[0],-.1 if t<38.5 or t>39.4 else 0,tg[2]) if t<39 else (0,-.4,3.2),fstop=.42 if not 37.6<t<39 else .6); bpy.context.view_layer.update(); st.set(t,p,(seg(t,28.5,29) if ent else .25+.75*seg(t,35.2,36.2))*(1-.8*seg(t,37.6,38.2)*(1-seg(t,38.9,39.6))))
        fl_=1+.35*math.sin(t*7) 
    up.cam=cam; up.labels=[('SOFRITO',lambda t:(-1.0,-.3,-.25),33.8,34.65),('ARROZ',lambda t:(-1.0,-.3,-.25),34.7,35.3),('CERDO',lambda t:(-1.0,-.3,-.25),35.32,36.3),('PEGAO',lambda t:(0.1,-.2,-.35),37.8,38.75)]; return up
# =====================================================================  REPUBLICA DOMINICANA: cocina al mediodia
def cocina():
    D=M(); setup(); world('kiara_5_noon',.55,rot=1.2,sky=1.3); sun((.72,-.62,.2),4.4,(1,.95,.86)); table(D,18,9.8,-6.3,'wood_table_worn',1.15,n=7); area((-6,-8,8),(0,0,1.5),5,430,(1,.95,.88)); area((6,-6,6),(0,1,2),4,200,(1,.9,.8)); pk=texmat('blue_painted_planks',.10,tint=(.75,1.0,.85),val=1.5); tr=mat('blanco_cal',[(.70,.66,.57),(.82,.79,.70)],.7,scale=.8,bump=.05); wd=texmat('brown_planks_03',.1)
    Y=11.5
    for s,(x,w,z,h) in enumerate(((-12.2,15.4,4,30),(12.2,15.4,4,30),(0,9.2,-7,8),(0,9.2,17,8))): box('pared',(w,.6,h),(x,Y,z),pk) # ventana x -8..8 z -3..13
    [box('mar',(.9,1.1,16.8),(x,Y-.2,5),tr) for x in(-4.6,0,4.6)]; [box('marh',(10.1,1.2,.9),(0,Y-.2,z),tr) for z in(-3.2,13.2,5.6)]; box('alf',(11,2.4,.5),(0,Y-1.0,-3.4),tr,bev=.05); box('piso',(80,60,.4),(0,-5,-8.2),texmat('floor_tiles_04',.12)); [box('lat',(.6,40,36),(s*19,-8,8),pk) for s in(-1,1)]
    mj=jungle(); terrain('monte',-300,300,30,500,lambda x,y:-22+ridge(x,y,-110,260,130,110,100,21)+ridge(x,y,120,300,140,120,130,25)+6*vnoise(x/18+4,y/18+4,3,3),mj,180); palm((-11,38,-20),34,None,(3,0),31); palm((12,52,-20),40,None,(-3,0),33); palm((3,80,-18),36,None,(2,0),35); [bush((rng.uniform(-16,16),rng.uniform(17,24),-6),rng.uniform(2,3.4),None,i+50,n=120) for i in range(9)]
    for s in(-1,1):
        x=s*8.4; box('tabl',(7,2.6,.35),(x,Y-1.6,6.0),wd,bev=.04); box('tabl',(7,2.6,.35),(x,Y-1.6,1.0),wd,bev=.04)
    fit('pot_enamel_01',2.6,(-6.6,Y-1.7,6.2),.4); fit('wooden_bowl_01',2.6,(-9.4,Y-1.7,6.2)); fit('wicker_basket_01',3.2,(7.4,Y-1.7,1.2),.3); fit('bananas',4.2,(7.0,Y-1.7,6.2),1.2); fit('yellow_onion',1.1,(-8.0,Y-1.7,1.2)); tomato((-6.6,Y-1.8,1.2),.7); tomato((-5.6,Y-1.8,1.2),.62); lathe('jarro',[(0,0),(.7,0),(.95,.7),(.8,1.6),(.45,2.1),(.6,2.5),(.5,2.5),(.35,2.1),(0,2.0)],D['clay'],40,loc=(9.9,Y-1.7,6.2))
    box('viga',(34,.9,.9),(0,8.2,11.6),wd); 
    for i,(x,rd) in enumerate(((-4.6,.95),(-2.4,.75),(2.2,.85),(4.5,1.0))): e=empty((x,8.0,11.2),None,'colg'); tubes('gan',[np.array([[0,0,0],[0,-.1,-.5],[0,0,-1.0]])],.06,D['iron'],6,e); tubes('mg',[np.array([[0,0,-.9],[0,0,-2.2],[0,0,-3.0]])],.10,D['iron'],8,e); o=lathe('sart',[(0,0),(rd*.85,0),(rd,.35),(rd*1.05,.35),(rd*.9,-.06),(0,-.06)],(D['iron'],D['brass'])[i%2],48,parent=e,loc=(0,0,-3.0-rd)); o.rotation_euler=(math.pi/2,0,0)
    # bandera grande inclinada
    W_,H_=6.3,4.2; F=empty((0,1.9,3.55),None,'panel'); F.rotation_euler=(-.20,0,0); Fz=empty((0,0,0),F); fg=Flag('do',(-W_/2,0,-H_/2),D,W_,H_,F,False); lathe('vara',[(0,-W_/2-.35),(.07,-W_/2-.35),(.07,W_/2+.35),(0,W_/2+.35)],D['wood'],16,parent=F); v=[o for o in F.children if o.name.startswith('vara')][0]; v.rotation_euler=(0,math.pi/2,0); v.location=(0,.02,H_/2+.03)
    bpy.context.view_layer.update(); Mx=np.array(F.matrix_world); R3=Mx[:3,:3]; T3=Mx[:3,3]; nF=R3@np.array([0,-1.,0]); wp=lambda x,z,d:(np.stack([x,-d,z],1)@R3.T)+T3
    # cuencos
    Bx=[(-2.75,-.9),(0,-.35),(2.75,-.9)]; bp=[(0,.05),(.6,.05),(1.0,.35),(1.18,.80),(1.24,.80),(1.22,.72),(1.06,.28),(.66,0),(0,0)]
    for x,y in Bx: lathe('cuenco',bp,D['clay'],72,loc=(x,y,0))
    fill=lambda c,R=1.0:mound(c[0],c[1],R,R,.34,3,.6,.1); def_=lambda n,c,R=.95:(lambda x,y:(x,y,.55+fill(c)(x,y)))(*disk(n,R,c))
    xa=lambda n:rng.random(n); nR=5200; pick=rng.random(nR)<.56; X=np.where(pick,rng.uniform(-W_/2+.05,W_/2-.05,nR),rng.uniform(-.0667*W_+.04,.0667*W_-.04,nR)); Zz=np.where(pick,rng.uniform(-.1*H_+.04,.1*H_-.04,nR),rng.uniform(-H_/2+.05,H_/2-.05,nR)); k=np.hypot(X,Zz*1.0)>.56; X,Zz=X[k],Zz[k]; n=len(X); NF=np.tile(nF,(n,1)); P1=wp(X,Zz,.05+.05*rng.random(n)); P0=np.stack(def_(n,Bx[0]),1); d=np.abs(X)+np.abs(Zz); t0=44.55+1.0*(d/d.max())*.8+.25*rng.random(n); mr=Movers('arrozv',RICE,P0,P1,rotm(NF+rng.normal(size=(n,3))*.3,rng.random(n)*6.28),.075*rng.uniform(.9,1.1,n),t0,.85,D['rice'],arc=1.3,spin=5,mode='s')
    def quad(n,signs,mg=.16):
        s=np.array(signs)[rng.integers(0,2,n)]; x=rng.uniform(.0667*W_+mg,W_/2-mg,n)*s[:,0]; z=rng.uniform(.1*H_+mg,H_/2-mg,n)*s[:,1]; return x,z
    # rojos: arriba-derecha y abajo-izquierda (vista de frente); azules: arriba-izquierda y abajo-derecha
    def poisson(n,signs,r,mg):
        pts=[]; tr_=0
        while len(pts)<n and tr_<n*60:
            x,z=quad(1,signs,mg); tr_+=1
            if all((x[0]-a)**2+(z[0]-b)**2>r*r for a,b in pts): pts.append((x[0],z[0]))
        a=np.array(pts); return a[:,0],a[:,1]
    x,z=poisson(620,[(1,1),(-1,-1)],.125,.14); n=len(x); P1=wp(x,z,.09+.05*rng.random(n)); P0=np.stack(def_(n,Bx[1]),1); P0[:,2]+=.05; t0=46.4+.75*rng.random(n); mb=Movers('habv',BEAN,P0,P1,rotm(np.tile(nF,(n,1))+rng.normal(size=(n,3))*.3,rng.random(n)*6.28),.105*rng.uniform(.9,1.1,n),t0,.8,D['bean'],arc=1.2,spin=5,mode='s')
    stw=mat('guisada_az',[(.085,.022,.009),(.20,.062,.022),(.31,.11,.04)],.33,vary=.35,scale=5,stretch=(1,1,3),coat=.7,bump=.7,bscale=13); nt=stw.node_tree; pb=nt.nodes[stw['p']]; src=pb.inputs['Base Color'].links[0].from_socket; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[0].default_value=0; nt.links.new(src,mx.inputs[6]); bw=nt.nodes.new('ShaderNodeMix'); bw.data_type='RGBA'; bw.blend_type='ADD'; bw.inputs[0].default_value=.35; bw.inputs[6].default_value=(.004,.06,.62,1); nt.links.new(src,bw.inputs[7]); nt.links.new(bw.outputs[2],mx.inputs[7]); nt.links.new(mx.outputs[2],pb.inputs['Base Color'])
    x,z=poisson(64,[(-1,1),(1,-1)],.40,.24); n=len(x); MM=[]
    for j in range(3): xi,zi=x[j::3],z[j::3]; m=len(xi); P1=wp(xi,zi,.17+.05*rng.random(m)); P0=np.stack(def_(m,Bx[2],.7),1); P0[:,2]+=.1; MM.append(Movers('carv'+str(j),chunk_base(30+j),P0,P1,rotm(np.tile(nF,(m,1))+rng.normal(size=(m,3))*.35,rng.random(m)*6.28),np.array([[1,.85,.7]])*(.27*rng.uniform(.85,1.12,m))[:,None],48.25+.75*rng.random(m),.85,stw,arc=1.2,spin=5,mode='s',jit=0))
    # rellenos fijos de cuencos
    for c,mt,base,sz,n in((Bx[0],D['rice'],RICE,.06,2300),(Bx[1],D['bean'],BEAN,.10,190)): hh=(lambda c:(lambda x,y:.50+fill(c)(x,y)))(c); solid('rel',hh,c[0],c[1],1.0,1.0,D['rice'] if mt is D['rice'] else D['bsauce'],None,1); x,y=disk(n,.97,c); cover('relg',hh,x,y,base,sz,mt,None,.35)
    c=Bx[2]; hh=lambda x,y:.48+.6*fill(c)(x,y); pool('rels',c[0],c[1],1.05,1.05,.52,D['sauce'],None,3,0); x,y=disk(12,.72,c); chunks('relc',hh,x,y,.24,D['stew'],None,(1,.85,.75),lift=.05)
    X2=0; dish=bandera(D,(0,-2.35,0)); st=Steam((0,-2.2,.4),2.0,2.9,None,.32,4); st3=[Steam((x,y+.1,.8),1.7,2.2,None,.20,i*2,1) for i,(x,y) in enumerate(Bx)]; sil=mat('acero',(.86,.86,.86),.28,metal=.75); cu=spoon(D,sil,3.4,.8); rc=cover('cuch',lambda x,y:x*0-.05,*disk(90,.27),RICE,.052,D['rice'],cu,.5,.02,layers=.09); hb=cover('cuchb',lambda x,y:x*0+.05,*disk(9,.2),BEAN,.085,D['bean'],cu,.5,.02)
    garnish(D,[('food_lime_01',.6,(-4.4,-2.6,0),.4)]); pepper((4.4,-2.7,0),.38,D['red'],rot=.7); fit('food_avocado_01',1.0,(4.9,-1.5,0),.5)
    cam=Cam(33,.5); K=[(41.1,(2.2,-13.2,5.6),(0,.6,2.0)),(42.6,(.9,-12.2,5.0),(0,.8,2.2)),(44.6,(-1.1,-11.2,4.6),(0,1.0,2.6)),(47.2,(.9,-10.9,4.6),(0,1.0,2.75)),(49.8,(-.6,-10.6,4.5),(0,1.1,2.8)),(50.5,(-.4,-9.4,4.4),(0,1.3,3.1)),(51.45,(.2,-9.2,4.4),(0,1.3,3.1)),(52.6,(.7,-8.6,3.7),(0,-1.2,1.0)),(54.4,(-.4,-6.9,3.3),(0,-1.9,.75))]
    def up(t):
        p,tg=path(t,K); p=p+hand(t,.8); fg.wave(t,.035+.10*(1-seg(t,43.6,44.5)),4,.0); fg.o.location=(-0,0,0)
        for m in[mr,mb]+MM: m.set(t)
        b=seg(t,50.52,50.66)*(1-seg(t,51.35,51.6)); mx.inputs[0].default_value=b; w=math.exp(-max(0,t-50.55)*4.5)*math.sin(max(0,t-50.55)*34) if t>50.55 else 0
        for m in MM: m.o.location=tuple(nF*(.10*abs(w))+np.array([.05*w,0,0]))
        k=seg(t,52.5,53.3); q=seg(t,53.35,54.1); cu.location=lerp(lerp((3.9,-5.2,2.6),(.30,-2.75,.62),k),(.55,-3.5,1.55),q); cu.rotation_euler=(0,-.55+.35*q,-.85); [setattr(o,'hide_render',t<52.4 or (o.name.startswith('cuch') and t<53.32)) for o in cu.children]
        cam.look(p,tg,focus=(0,lerp(.9,-2.6,seg(t,51.6,52.5)),lerp(3,.4,seg(t,51.6,52.5))),fstop=.45); bpy.context.view_layer.update(); st.set(t,p); [s.set(t,p) for s in st3]
    up.cam=cam; up.labels=[('ARROZ',lambda t:(-2.75,-2.3,.05),44.75,46.3),('HABICHUELA',lambda t:(0,-3.7,.05),46.55,47.9),('CARNE',lambda t:(2.75,-2.3,.05),48.95,50.5)]; return up
def test():
    D=M(); setup(12,50); world('qwantani_afternoon',.8); sun((.7,.3,.5),4); cam=Cam(60)
    for i,f in enumerate((ropa_vieja,gandules,bandera)): f(D,(0,i*30,0)); box('m',(8,8,.2),(0,i*30,-.12),texmat('wood_table_worn',.12))
    def up(t): i=int(t); cam.look((0,i*30-4.2,3.9),(0,i*30-.05,.15),fstop=11)
    return up
WORLDS=dict(test=test,terraza=terraza,mapa=mapa,puchero=puchero,habana=habana,campo=campo,cocina=cocina)
