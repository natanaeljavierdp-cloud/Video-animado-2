from base import *
C0=Vector((0,45,0)); R0=76
def ring(a,r): return (C0.x+r*math.cos(a),C0.y+r*math.sin(a))
def field():
    from PIL import Image  # noqa
def build(crowd=True,blond=False):
    # campo: mezcla césped/tierra por matemática en atributos de vértice
    n=420; x,y=np.meshgrid(np.linspace(-90,90,n),np.linspace(-45,135,n)); 
    m=mat('campo',tex='leafy_grass',scale=1,box=False,tint=(.40,.85,.30),nor=.7); nt=m.node_tree; N=nt.nodes; l=nt.links; b=N['Principled BSDF']; grass=b.inputs['Base Color'].links[0].from_socket
    c=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); l.new(c.outputs['Object'],sp.inputs[0])
    def M(op,a,b_=None,c_=None):
        k=N.new('ShaderNodeMath'); k.operation=op
        for i,v in enumerate((a,b_,c_)):
            if v is None: continue
            if isinstance(v,(int,float)): k.inputs[i].default_value=v
            else: l.new(v,k.inputs[i])
        return k.outputs[0]
    X,Y=sp.outputs[0],sp.outputs[1]
    def dist(cx,cy): return M('SQRT',M('ADD',M('POWER',M('SUBTRACT',X,cx),2),M('POWER',M('SUBTRACT',Y,cy),2)))
    st=lambda v,e,s=.12: M('MULTIPLY_ADD',v,1/s,.5-e/s)  # v>e
    cl=lambda v: M('MINIMUM',M('MAXIMUM',v,0),1)
    ax=M('ABSOLUTE',X); u=M('SUBTRACT',Y,ax)
    arc=cl(st(M('MULTIPLY',dist(0,18.44),-1),-28.9)); fair=cl(st(u,-1.6)); inq=M('MULTIPLY',cl(st(u,1.3)),cl(st(M('MULTIPLY',M('ADD',Y,ax),-1),-37.2)))
    bd=[cl(st(M('MULTIPLY',dist(cx,cy),-1),-r)) for cx,cy,r in ((0,0,3.96),(19.4,19.4,3.5),(-19.4,19.4,3.5),(0,38.8,3.5),(0,18.44,2.74))]
    dirt=M('MULTIPLY',M('MULTIPLY',arc,fair),M('SUBTRACT',1,inq))
    for d in bd: dirt=M('MAXIMUM',dirt,d)
    rad=dist(0,45); dirt=M('MAXIMUM',dirt,cl(st(rad,R0-4.6)))
    line=M('MULTIPLY',M('MULTIPLY',cl(st(M('MULTIPLY',M('ABSOLUTE',M('SUBTRACT',Y,ax)),-1),-.075,.02)),cl(st(Y,1.2,.02))),cl(st(M('MULTIPLY',rad,-1),-(R0-.3))))
    line=M('MAXIMUM',line,M('MULTIPLY',cl(st(M('MULTIPLY',ax,-1),-.22,.01)),cl(st(M('MULTIPLY',M('ABSOLUTE',M('SUBTRACT',Y,0)),-1),-.22,.01))))
    line=M('MAXIMUM',line,M('MULTIPLY',cl(st(M('MULTIPLY',ax,-1),-.305,.01)),cl(st(M('MULTIPLY',M('ABSOLUTE',M('SUBTRACT',Y,18.44)),-1),-.076,.01))))
    strp=M('MULTIPLY_ADD',M('GREATER_THAN',M('SINE',M('MULTIPLY',M('ADD',X,Y),.52)),0),.42,.78)
    def T(tex,s,nc,sc):
        t=N.new('ShaderNodeTexImage'); t.image=im(f'{G.A}/t/{tex}_{s}.jpg',nc); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sc,)*3; l.new(c.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    def mixc(f,a,b_,mode='MIX'):
        k=N.new('ShaderNodeMix'); k.data_type='RGBA'; k.blend_type=mode
        (l.new(f,k.inputs[0]) if not isinstance(f,(int,float)) else setattr(k.inputs[0],'default_value',f))
        for i,v in ((6,a),(7,b_)):
            if isinstance(v,tuple): k.inputs[i].default_value=v
            else: l.new(v,k.inputs[i])
        return k.outputs[2]
    g2=N.new('ShaderNodeVectorMath'); g2.operation='SCALE'; l.new(grass,g2.inputs[0]); l.new(strp,g2.inputs['Scale'])
    big=T('leafy_grass','d',False,.045); grs=mixc(.35,g2.outputs[0],mixc(1.,big,(.7,1.35,.5,1),'MULTIPLY'),'MIX')
    dt=mixc(1.,T('red_dirt_mud_01','d',False,.35),(1.55,1.05,.78,1),'MULTIPLY'); dt=mixc(.4,dt,(.36,.17,.085,1))
    col=mixc(dirt,grs,dt); col=mixc(line,col,(.85,.85,.83,1)); l.new(col,b.inputs['Base Color'])
    nm=mixc(dirt,T('leafy_grass','n',True,.5),T('red_dirt_mud_01','n',True,.35)); q=[z for z in N if z.type=='NORMAL_MAP'][0]; l.new(nm,q.inputs[1]); 
    for k in list(b.inputs['Roughness'].links): l.remove(k)
    b.inputs['Roughness'].default_value=.85
    def h(x,y): d=np.hypot(x,y-18.44); return .25*np.clip(1-(d-.9)/1.9,0,1)**1.0*(d<2.8)
    f=grid('campo',-90,90,-45,135,n,n,h,m,.5)
    con=mat('grada',tex='concrete_wall_008',scale=.25,sat=.6,val=.9); wall=mat('muro',(.015,.10,.055),.55,noisec=.6); yel=mat('borde',(.9,.62,.03),.5)
    seg=160; SEAT=mat('asiento',(.04,.10,.22),.45)
    def tier(r0,z0,rows,a0,a1,dr=.92,dz=.52,mm=con):
        prof=[]; 
        for k in range(rows): prof+= [(r0+k*dr,z0+k*dz),(r0+(k+1)*dr,z0+k*dz)]
        prof.append((r0+rows*dr,z0+rows*dz+1.2)); v=[];fc=[];uv=[];n=len(prof)
        for i in range(seg+1):
            a=lerp(a0,a1,i/seg)
            for j,(r,z) in enumerate(prof): v.append((*ring(a,r),z)); uv.append((a*r0,j*.5))
        for i in range(seg):
            for j in range(n-1): p=i*n+j; fc.append((p,p+n,p+n+1,p+1))
        return mesh('grada',v,fc,mm,uv)
    A0,A1=0,2*math.pi; tier(R0+.6,3.0,17,A0,A1); up0,up1=D(170),D(370); tier(R0+14,14,12,up0,up1)
    # muro perimetral
    for (r,z0,z1,mm) in ((R0,0,2.9,wall),(R0-.02,2.78,2.98,yel)):
        v=[];fc=[];uv=[]
        for i in range(241):
            a=2*math.pi*i/240; v+=[(*ring(a,r),z0),(*ring(a,r),z1),(*ring(a,r+.6),z1)]; uv+=[(a*r,z0),(a*r,z1),(a*r,z1+.6)]
        for i in range(240):
            for j in range(2): p=i*3+j; fc.append((p,p+3,p+4,p+1))
        mesh('muro',v,fc,mm,uv)
    # techo de la grada alta y columnas
    rf=mat('techo',(.35,.37,.4),.4,.6); v=[];fc=[]
    for i in range(seg+1):
        a=lerp(up0,up1,i/seg); v+=[(*ring(a,R0+15),25.5),(*ring(a,R0+29),23.5),(*ring(a,R0+29),23.2),(*ring(a,R0+15),25.1)]
    for i in range(seg):
        for j in range(4): p=i*4+j; q=i*4+(j+1)%4; fc.append((p,p+4,q+4,q))
    mesh('techo',v,fc,rf)
    for i in range(24): a=lerp(up0,up1,i/23); p=ring(a,R0+25); box('col',(p[0],p[1],12),(.5,.5,24),rf)
    # público
    rs=np.random.RandomState(7)
    if crowd:
        H=hum([f'F{k}_lo' for k in range(6)]); P=[];Rz=[]
        for (r0,z0,rows,a0,a1,dens) in ((R0+.6,3.0,17,A0,A1,.62),(R0+14,14,12,up0,up1,.5)):
            for k in range(rows):
                r=r0+(k+.45)*.92; m_=int((a1-a0)*r/.62)
                for a in a0+(a1-a0)*np.arange(m_)/m_:
                    if rs.rand()<dens and not (abs(((a-D(90)+math.pi)%(2*math.pi))-math.pi)<D(2.1) and k<17 and r0<R0+2 and False): P.append((*ring(a,r),z0+k*.52)); Rz.append(a-math.pi/2)
        n=len(P); print('publico',n); pal=np.array([(.75,.75,.72),(.55,.03,.04),(.03,.09,.42),(.7,.45,.03),(.05,.3,.12),(.08,.08,.09),(.1,.4,.6)]); ropa=pal[rs.randint(0,7,n)]*rs.uniform(.7,1.1,(n,1)); 
        pelo=np.array([(.04,.03,.02),(.10,.06,.035),(.25,.15,.06)])[rs.choice(3,n,p=[.65,.25,.1])]
        cr=Crowd('publico',H.values(),P,np.array(Rz)+rs.uniform(-.25,.25,n),ropa,pelo); ch=rs.randint(0,6,n); phs=rs.rand(n)*4; spd=rs.uniform(1.0,1.9,n); base_=np.array(P)
        amp=rs.uniform(0,.22,n); cr.ob.visible_shadow=False
        def up(t):
            q=phs+spd*4*t*.8; cr.set(idx=ch*4+(np.floor(q).astype(int)%4),pos=base_+np.stack([0*q,0*q,amp*np.abs(np.sin(q*math.pi/4))],-1))
        G.upd.append(up)
    # torres de luz
    lamp=mat('lampara',(1,.95,.85),emit=38); met=mat('metal_t',(.25,.27,.3),.4,.8); T_=[]
    for a in (48,75,105,132,215,325):
        p=ring(D(a),R0+19); aim_=Vector((0,30,0))-Vector((p[0],p[1],0)); rz=math.atan2(aim_.y,aim_.x)-math.pi/2; e=link(bpy.data.objects.new('torre',None)); e.location=(p[0],p[1],0); e.rotation_euler=(0,0,rz)
        H_=38
        for sx in (-1,1):
            for sy in (-1,1): tube('p',[(sx*1.4,sy*1.4,0),(sx*.7,sy*.5,H_)],.16,met,6,e)
        for k in range(12): z=k*H_/12; w=1.4-.7*k/12; tube('d',[(-w,w,z),(w-.05,w,z+H_/12)],.07,met,5,e); tube('d',[(-w,-w,z),(w-.05,-w,z+H_/12)],.07,met,5,e)
        box('panel',(0,.3,H_+2),(9.5,.3,6.2),met,parent=e)
        for i in range(8):
            for j in range(5): 
                o=lathe('foco',[(0,0),(.46,0),(.5,.12),(.52,.3)],lamp,14,e,(-4.1+i*1.17,.5,H_-.5+j*1.22)); o.rotation_euler=(D(-105),0,0)
        T_.append((p[0],p[1],H_+2)); fuse([e])
    # entorno: colinas verdes, palmas, luces de ciudad
    hl=mat('colina_n',(.012,.035,.016),.95,noisec=.06,haze=((.012,.02,.045),150,900,.75))
    def hh(x,y): d=np.hypot(x,y-45); return np.clip((d-150)/260,0,1)**1.3*150*(.35+fbm(x+900,y+900,.006,5,3))-1.5
    grid('colinas',-650,650,-560,760,200,200,hh,hl,.02)
    palms([(*ring(D(a),R0+24+(i%3)*5),0,1.55+.25*(i%4)) for i,a in enumerate(range(36,150,6))])
    r=np.random.RandomState(4); pts=[]
    while len(pts)<420:
        x,y=r.uniform(-500,500),r.uniform(120,650); d=math.hypot(x,y-45)
        if d>170 and r.rand()<math.exp(-(d-170)/160): pts.append((x,y,float(hh(np.array([x]),np.array([y]))[0])+1.5))
    v=[];f=[]
    for p in pts:
        b_=len(v); s=.45+r.rand()*.5; v+=[(p[0]-s,p[1],p[2]-s),(p[0]+s,p[1],p[2]-s),(p[0]+s,p[1],p[2]+s),(p[0]-s,p[1],p[2]+s)]; f.append((b_,b_+1,b_+2,b_+3))
    mesh('ciudad',v,f,mat('luzciudad',(1,.6,.25),emit=5))
    # iluminación
    q=sun((56,0,8),.55,(.92,.95,1)); q.data.use_shadow=False
    for (x,y,z),sh in zip(T_,(1,1,1,1,1,1)): spot((x,y,z+1),(0,32 if y>45 else 40,0),640000,1.6,88,(1,.95,.86),True,.7)
    # haces de luz suaves
    hz=mat('haz',(.7,.8,1),emit=.0,alpha=.99); nt=hz.node_tree; n=nt.nodes; l2=nt.links; e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(.75,.85,1,1); tr=n.new('ShaderNodeBsdfTransparent'); mx=n.new('ShaderNodeMixShader'); tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); l2.new(tc.outputs['UV'],sx.inputs[0]); lw=n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35
    k=n.new('ShaderNodeMath'); k.operation='POWER'; l2.new(sx.outputs[1],k.inputs[0]); k.inputs[1].default_value=2.2; j=n.new('ShaderNodeMath'); j.operation='MULTIPLY'; l2.new(k.outputs[0],j.inputs[0]); inv=n.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1; l2.new(lw.outputs['Facing'],inv.inputs[1]); l2.new(inv.outputs[0],j.inputs[1]); j2=n.new('ShaderNodeMath'); j2.operation='MULTIPLY'; l2.new(j.outputs[0],j2.inputs[0]); j2.inputs[1].default_value=.16
    l2.new(j2.outputs[0],mx.inputs[0]); l2.new(tr.outputs[0],mx.inputs[1]); l2.new(e.outputs[0],mx.inputs[2]); l2.new(mx.outputs[0],n['Material Output'].inputs[0]); hz.surface_render_method='BLENDED'
    for (x,y,z) in T_[:4]:
        a=Vector((x,y,z)); b2=Vector((x*.25,lerp(y,30,.72),0)); d=(b2-a); q=d.to_track_quat('Z','Y'); L=d.length*.75; v=[];f=[];uv=[]
        for i in range(33):
            an=2*math.pi*i/32
            for kk,(rr,zz) in enumerate(((3.2,1),(15,L))): v.append(a+q@Vector((rr*1.3*math.cos(an),rr*.8*math.sin(an),zz))); uv.append((i/32,1-kk))
        for i in range(32): f.append((2*i,2*i+2,2*i+3,2*i+1))
        o=mesh('haz',v,f,hz,uv,True); o.visible_shadow=False
    return T_
def confetti(n,cx,cy,w,dp,z0,z1,cols,seed=1,size=.035):
    r=np.random.RandomState(seed); P=r.rand(n,3)*[w,dp,z1-z0]+[cx-w/2,cy-dp/2,0]; vz=r.uniform(.9,1.7,n); ph=r.rand(n)*6.28; out=[]
    for ci,c in enumerate(cols):
        k=np.arange(ci,n,len(cols)); m=len(k); o=mesh('confeti',np.zeros((m*4,3)),[tuple(range(4*i,4*i+4)) for i in range(m)],mat(f'conf{ci}',c,.5)); out.append((o,k))
    def up(t):
        for o,k in out:
            if o.hide_render: continue
            z=z0+(P[k,2]-vz[k]*t)%(z1-z0); a=ph[k]+t*5*vz[k]; x=P[k,0]+.25*np.sin(a*.5); y=P[k,1]+.2*np.cos(a*.4); c=np.stack([x,y,z],-1)[:,None,:]
            e1=np.stack([np.cos(a),np.sin(a),0*a],-1)[:,None,:]*size; e2=np.stack([-np.sin(a)*np.cos(a*1.3),np.cos(a)*np.cos(a*1.3),np.sin(a*1.3)],-1)[:,None,:]*size*1.6
            v=np.concatenate([c-e1-e2,c+e1-e2,c+e1+e2,c-e1+e2],1); o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); o.data.update()
    G.upd.append(up); return [o for o,_ in out]
