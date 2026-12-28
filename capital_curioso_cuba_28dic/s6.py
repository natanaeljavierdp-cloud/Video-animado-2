from lib import *; import plan,geo
def build():
    s=reset(.75); bloom(s,.45,1.3,.6); gradsky(top=(.005,.014,.040),hor=(.045,.09,.175),moon=(.95,.35,.42),haze=.5,msize=.035); s.eevee.volumetric_end=120
    # mapa: x=este (fondo), y=norte. 1 u = 0.1 grado. Camara mira al este: Florida a la izquierda, Cuba a la derecha
    K=10.; OX,OY=-82.0,23.85; b=(-86,20,-78,28)
    L=geo.polys(A('geo/land10.json'),None,(-85.6,20.4,-78.4,27.6),.012,.0012).get('land',[]); L=[(r-np.array((OX,OY)))*K for r in L]
    q=M('tierra'); P=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs['Position']}); uv=q.n('ShaderNodeCombineXYZ',ins={0:q.math('DIVIDE',q.math('ADD',q.math('DIVIDE',P.outputs[0],K),OX+86),8.),1:q.math('DIVIDE',q.math('ADD',q.math('DIVIDE',P.outputs[1],K),OY-20),8.)}).outputs[0]
    im=q.img(A('tex/bm1.jpg'),uv).outputs[0]; nl=q.img(A('tex/nl1s.jpg'),uv).outputs[0]; li=q.n('ShaderNodeSeparateColor',ins={0:nl}); lv=q.math('MAXIMUM',q.math('SUBTRACT',li.outputs[0],.12),0.); nz=q.noise(q.coord(),2.2,8.,.6); g=q.n('ShaderNodeSeparateColor',ins={0:im}).outputs[1]
    q.bsdf(Base_Color=q.mix(g,(.055,.075,.10),(.30,.36,.42)),Roughness=.75,Normal=q.bump(q.math('ADD',nz,q.math('MULTIPLY',g,2.)),.8,.12),Emission_Color=(1.,.60,.26),Emission_Strength=q.math('MULTIPLY',lv,q.math('MULTIPLY',26.,q.math('POWER',q.math('MAXIMUM',q.math('SUBTRACT',1.,q.math('MULTIPLY',2.6,q.n('ShaderNodeTexVoronoi',ins={'Vector':q.n('ShaderNodeNewGeometry').outputs['Position'],'Scale':7.}).outputs['Distance'])),0.),3.)))); geo.extrude('tierra',L,.22,q.m,pbr('canto',(.10,.14,.19),.6),bev=.03)
    sea(170,(20,0,0),12,34,.16,4.5,rough=.10,bump=.5); fogbox((25,0,4),(110,90,9),.011,zfall=2.4,emi=.08)
    light('SUN',(0,0,0),1.5,(.64,.78,1.),.03,(-.72,-.35,-.50)); 
    y1,y2=(24.56-OY)*K,(23.12-OY)*K; x0=(-82.0-OX)*K; pm=pbr('asta',(.8,.83,.88),.22,1.); H=3.3
    # frente a frente: ambas ondean hacia el centro
    F1=flag('Estados_Unidos',H,(x0,y1+2.5,3.3),-math.pi/2-.10,6.1,0,1.,.06,None,.9,pm); F2=flag('Cuba',H,(x0,y2-2.5,3.3),math.pi/2+.10,6.1,1.9,1.,.06,None,.9,pm)
    for y in(y1+2.5,y2-2.5): g=Geo(); g.lathe([(1.2,-.3),(1.15,.45),(.7,.62),(.6,.95),(0,.95)],(x0,y,0),32); g.obj('base',pbr('base',(.13,.16,.21),.35,.6),True)
    for y,sg in((y1-.5,1),(y2+.5,-1)): light('AREA',(-7,y+sg*2,7.5),620,(1.,.90,.80),3.,(x0,y,5.0)); light('AREA',(7,y+sg*3,7),520,(.45,.66,1.),3.,(x0,y,5.0))
    # puente de luz: hebras y dovelas
    YA,YB=y1+1.8,y2-1.8; N=74; zc=lambda k: 1.05+2.05*np.sin(np.pi*k); tb=plan.T(27.92)
    q=M('puente',True); G=q.driver(1.); fr=q.n('ShaderNodeFresnel',ins={0:1.3}).outputs[0]; q.emit(q.mix(fr,(.35,.62,1.),(1.,1.,1.)),q.math('MULTIPLY',G,6.),.85); seg=[]; r=np.random.default_rng(9)
    for i in range(N):
        k=(i+.5)/N; y=lerp(YA,YB,k); z=float(zc(k)); sl=math.atan2(float(zc(k+.01)-zc(k-.01)),(YB-YA)*.02); g=Geo(); d=abs(YB-YA)/N*.80; g.box((0,0,0),(1.05,d,.055)); [g.box((sx,0,.16),(.05,d,.05)) for sx in(-.52,.52)]; o=g.obj('dov',q.m,loc=(x0-.2,y,z)); o.rotation_euler=(sl if YB<YA else sl,0,0); seg.append((o,k,np.array((x0-.2,y,z)),o.rotation_euler.x,r.normal(0,1,3),r.uniform(0,1)))
    pl=light('AREA',(x0-.2,0,2.9),420,(.45,.70,1.),6.); fl=light('POINT',(x0-1.2,0,3.2),0,(.8,.9,1.),.5)
    sp=[]; em=glow('chispa',(.65,.85,1.),60.)
    for i in range(170): g=Geo(); w=r.uniform(.012,.035); g.box((0,0,0),(w,w*3,w)); o=g.obj('ch',em); sp.append((o,r.normal(0,1,3)*np.array((1.4,2.2,1.6))+np.array((-.6,0,2.2)),r.uniform(.5,1.7)))
    c=camera(30,16,3.2); t0=plan.S['s6']; t1=plan.T(30.62)
    def up(t):
        u=t-t0; d=t-tb; br=ss(0,.12,d); gl=(1+.18*math.sin(t*9)+.1*math.sin(t*23)); G.default_value=float(gl*(1+2.5*math.exp(-max(d,0)*7)*(d>0))*lerp(1,.42,ss(.3,2.2,d)))
        for o,k,p,rx,rn,j in seg:
            s_=abs(k-.5)*2; ap=float(ss(0,1.15,u*1.25-(1-s_)*.5+.35)) if u<2.2 else 1.; dl=.02+s_*1.5+.12*j; e=max(0,d-dl); keep=s_>.80
            if d>0 and not keep and e>0: o.location=p+np.array((rn[0]*.5*e,rn[1]*.55*e+np.sign(k-.5)*(-1.)*.0,-4.4*e*e+.5*e)); o.rotation_euler=(rx+rn[0]*2.2*e,rn[1]*2.4*e,rn[2]*1.6*e); o.hide_render=o.location.z<-.4
            else: o.location=p+np.array((0,0,.02*math.sin(t*3+k*20)-(.10*br*(1-s_)))); o.rotation_euler=(rx,0,0); o.hide_render=False
            o.scale=(ap,)*3
        for o,v,l in sp:
            o.hide_render=not(0<d<l)
            if 0<d<l: q_=np.array((x0-.2,0,3.1))+v*d+np.array((0,0,-3.2*d*d)); o.location=q_; o.rotation_euler=v*d*4; o.scale=(1-d/l,)*3
        pl.data.energy=420*lerp(1,.12,ss(0,.8,d)); fl.data.energy=1500*math.exp(-max(d,0)*6)*(d>0)
        sh=shake(t,.10*math.exp(-max(d,0)*3)*(d>0)+.008,2)
        if t<t1: k=u/(t1-t0); look(c,np.array((lerp(-27.5,-24.6,ss(0,1,k)),lerp(-1.6,1.4,k),lerp(4.6,3.3,k)))+sh,(x0,0,lerp(4.4,4.75,k)),math.radians(lerp(-1.,.8,k))); c.data.lens=22; c.data.dof.focus_distance=lerp(27.5,24.6,k)
        else: k=(t-t1)/(plan.S['s7']-t1); look(c,np.array((lerp(-21.5,-20.3,k),lerp(-7.2,-5.4,k),lerp(2.3,3.4,k)))+sh,(0,lerp(-.9,-.7,k),lerp(4.7,5.0,k)),math.radians(1.5)); c.data.lens=21; c.data.dof.focus_distance=22
    return up
