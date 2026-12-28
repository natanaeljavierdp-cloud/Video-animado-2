from lib import *; import plan,geo
LAT=['Mexico','Guatemala','Belize','Honduras','El Salvador','Nicaragua','Costa Rica','Panama','Colombia','Venezuela','Ecuador','Peru','Brazil','Bolivia','Paraguay','Chile','Argentina','Uruguay','Cuba','Haiti','Dominican Republic','Puerto Rico','Jamaica','Guyana','Suriname','The Bahamas','Trinidad and Tobago']
A_=dict(Mexico=('Mexico',ICE),Brazil=('Brasil',ICE)); B_=dict(Argentina=('Argentina',AMB),Colombia=('Colombia',AMB))
def crack():
    "grieta entre los dos bandos: Pacifico, Centroamerica, Caribe, oeste de Brasil, Atlantico sur"
    P=np.array([(-104,5),(-97,8.5),(-91,11.5),(-84.5,13.2),(-79,13.4),(-73,14.2),(-67.2,12.6),(-65.6,8),(-66.4,3.2),(-68.6,.2),(-71.8,-2.6),(-74.4,-6.4),(-71.4,-11.4),(-66.4,-12.4),(-61.6,-15.4),(-58.9,-19.6),(-56.4,-24.2),(-54.6,-28.2),(-51,-33.6),(-45,-39),(-38,-43)],float)
    r=np.random.default_rng(12); Q=[P[0]]
    for a,b in zip(P,P[1:]):
        n=max(2,int(np.hypot(*(b-a))/.9)); d=(b-a)/np.hypot(*(b-a)); nn=np.array((-d[1],d[0]))
        for i in range(1,n+1): Q.append(a+(b-a)*i/n+(nn*r.normal(0,.42) if i<n else 0))
    return np.array(Q)
def build():
    s=reset(.55); bloom(s,.42,1.2,.55); world(hdr=False,strength=1.,col=(.012,.028,.065)); C=(-70.5,-9.5); s.eevee.volumetric_end=400
    q=M('mar7'); P=q.coord('Object'); n=q.noise(P,1.6,6.,.6); gx=[q.math('LESS_THAN',q.math('ABSOLUTE',q.math('SUBTRACT',q.math('FRACT',q.math('DIVIDE',c,10.)),.5)),.006) for c in q.n('ShaderNodeSeparateXYZ',ins={0:P}).outputs[:2]]; q.bsdf(Base_Color=(.006,.018,.045),Roughness=q.math('ADD',.20,q.math('MULTIPLY',n,.2)),Normal=q.bump(n,.25,.1),Emission_Color=(.10,.22,.48),Emission_Strength=q.math('MULTIPLY',q.math('MAXIMUM',*gx),.35)); mesh('mar',[(-90,-90,0),(90,-90,0),(90,90,0),(-90,90,0)],[(0,1,2,3)],q.m)
    G=geo.polys(A('geo/c50.json'),LAT,(-118,-56,-34,33),.10,.05); side=pbr('canto',(.10,.15,.22),.45,.3)
    q=M('gris'); P=q.coord('Object'); n=q.noise(P,.9,8.,.6); q.bsdf(Base_Color=q.mix(n,(.060,.085,.125),(.13,.17,.225)),Roughness=.6,Normal=q.bump(n,.5,.35)); gray=q.m
    O={}
    for k,R in G.items():
        sp=A_.get(k) or B_.get(k)
        if sp:
            al=np.vstack(sorted(R,key=lambda r:-abs(geo.area(r)))[:1]); lo,hi=al.min(0),al.max(0); cc=(lo+hi)/2-np.array(C); w,h=hi-lo; a=ASP[sp[0]]; H=max(h,w/a)*1.0; W=H*a
            q=M('top_'+k); P=q.n('ShaderNodeSeparateXYZ',ins={0:q.coord('Object')}); uv=q.n('ShaderNodeCombineXYZ',ins={0:q.math('ADD',q.math('DIVIDE',q.math('SUBTRACT',P.outputs[0],cc[0]),W),.5),1:q.math('ADD',q.math('DIVIDE',q.math('SUBTRACT',P.outputs[1],cc[1]),H),.5)}).outputs[0]; im=q.img(A('assets',sp[0]+'.png'),uv).outputs[0]; F=q.driver(); n=q.noise(q.coord('Object'),1.2,6.); q.bsdf(Base_Color=q.mix(F,(.11,.15,.21),im),Roughness=.5,Emission_Color=q.mix(F,(0,0,0),im),Emission_Strength=.16,Normal=q.bump(n,.12,.2))
            q2=M('lado_'+k); E=q2.driver(); q2.bsdf(Base_Color=(.10,.14,.2),Roughness=.4,Emission_Color=sp[1],Emission_Strength=E); o=geo.extrude(k,R,.9,q.m,q2.m,c=C,bev=.05); l=light('POINT',(*cc,2),0,sp[1],2.5); l2=light('AREA',(cc[0],cc[1],-1.),0,sp[1],1.); fg=flag(sp[0],4.6 if k in('Mexico','Colombia') else 5.4,(0,0,0),math.radians(-4),7.6 if k in('Mexico','Colombia') else 8.6,hash(k)%7,1.,.10,None,.9); O[k]=(o,F,E,l,cc,fg)
        else: geo.extrude(k,R,.9,gray,side,c=C,bev=.05)
    # grieta
    Q=crack()-np.array(C); nn=np.gradient(Q,axis=0); nn=np.c_[-nn[:,1],nn[:,0]]/np.hypot(*nn.T)[:,None]; n=len(Q); wd=.34+.2*np.random.default_rng(3).random(n); arc=np.linspace(0,1,n)
    q=M('grieta'); T=q.driver(); a=q.attr('arc').outputs['Fac']; on=q.math('LESS_THAN',a,T); hd=q.math('POWER',2.718,q.math('MULTIPLY',q.math('ABSOLUTE',q.math('SUBTRACT',a,T)),-28.)); tr=q.n('ShaderNodeBsdfTransparent'); e=q.n('ShaderNodeEmission',ins={0:(.95,.97,1.),1:q.math('ADD',7.,q.math('MULTIPLY',hd,40.))}); mx=q.n('ShaderNodeMixShader'); q.set(mx.inputs[0],on); q.t.links.new(tr.outputs[0],mx.inputs[1]); q.t.links.new(e.outputs[0],mx.inputs[2]); q.t.links.new(mx.outputs[0],q.o.inputs[0])
    v=np.vstack([np.c_[Q-nn*wd[:,None]*.5,np.full(n,1.04)],np.c_[Q+nn*wd[:,None]*.5,np.full(n,1.04)]]); mesh('grieta',v,[(i,i+1,n+i+1,n+i) for i in range(n-1)],q.m,attrs=dict(arc=('POINT','FLOAT',np.r_[arc,arc])))
    bk=M('borde',True); T2=bk.driver(); bk.emit((.004,.008,.016),1.,bk.math('LESS_THAN',bk.attr('arc').outputs['Fac'],T2)); v=np.vstack([np.c_[Q-nn*(wd[:,None]*1.7),np.full(n,.99)],np.c_[Q+nn*(wd[:,None]*1.7),np.full(n,.99)]]); mesh('borde',v,[(i,i+1,n+i+1,n+i) for i in range(n-1)],bk.m,attrs=dict(arc=('POINT','FLOAT',np.r_[arc,arc])))
    light('SUN',(0,0,0),1.9,(.70,.82,1.),.08,(.45,.55,-.75)); light('AREA',(-45,-20,30),9000,(.4,.6,1.),20.,(0,0,0)); fogbox((0,0,3.2),(170,170,6.),.004,zfall=3.,emi=.08)
    c=camera(35,60,5.6); t0=plan.S['s7']; tc=plan.T(35.50); tA,tB=plan.T(36.95),plan.T(39.24); W={'Mexico':tA,'Brazil':plan.T(37.28),'Argentina':tB,'Colombia':plan.T(39.62)}; L=plan.S['s8']-t0
    def up(t):
        u=t-t0; k=u/L; T.default_value=T2.default_value=float(1.02*out(0,1.05,t-tc))
        for n_,(o,F,E,l,cc,fg) in O.items():
            d=t-W[n_]; e=float(out(0,.55,d)); ov=e+.10*math.sin(min(max(d,0),1)*math.pi)*math.exp(-max(d,0)*2.) if d>0 else 0; z=2.7*ov; o.location.z=z; F.default_value=e; E.default_value=2.1*e+5*math.exp(-max(d,0)*4)*(d>0); l.data.energy=2600*e; l.location.z=z*.45
            fg.location=(cc[0]+(-2.2 if n_!='Argentina' else -1.4)+(1.4 if n_=='Mexico' else 0),cc[1]-(.5 if n_!='Mexico' else -1.),z+.9+2.6); fg.scale=(max(.001,e),)*3; [setattr(x,'hide_render',e<=.01) for x in fg.children]
        e=ss(0,1,k); look(c,np.array((lerp(-7,6.,e),lerp(-66,-58,e),lerp(76,70,e)))+shake(t,.05+.35*math.exp(-max(t-tc,0)*3)*(t>tc)),(lerp(-7.,-5.5,e),lerp(4.5,3.,e),0),math.radians(lerp(-2,2,e))); c.data.lens=lerp(29,31,e); c.data.dof.focus_distance=98
    return up
