"Mesa de madera, Biblia abierta, velas, pergaminos y el desierto que sale de la pagina. Escala K: 1 m real = 14 m"
from world import *
K=14.; PWm,PHm=.165*K,.233*K; HB=PHm/2
def pz(x): a=np.abs(np.asarray(x,float))/K; return (.012+.0205*ss(-.004,.036,a)-.0075*ss(.05,.17,a))*K
def pagemat(name,emi=True,st=1.15,oro=(.42,.17,.015)):
    "papel con tinta; las letras marcadas se encienden en dorado de izquierda a derecha (lit 0..1)"
    q=M('pag_'+name); uv=q.n('ShaderNodeUVMap').outputs[0]; c=q.img(A('t',name+'.jpg'),uv).outputs[0]; q.lit=q.driver(0.); q.k=q.driver(st); fib=q.noise(uv,180.,4.,.6); wav=q.noise(uv,3.,3.)
    k={}
    if emi and os.path.exists(A('t',name+'_e.jpg')):
        e=q.n('ShaderNodeSeparateColor',ins={0:q.img(A('t',name+'_e.jpg'),uv,cs='Non-Color').outputs[0]}).outputs; g=q.math('MULTIPLY',q.math('SUBTRACT',q.math('MULTIPLY',q.lit,1.5),e[1]),4.); g=q.math('MINIMUM',q.math('MAXIMUM',g,0.),1.); sh=q.math('ADD',.8,q.math('MULTIPLY',q.noise(uv,6.,2.),.45))
        em=q.math('MULTIPLY',g,q.math('ADD',q.math('MULTIPLY',q.math('MULTIPLY',e[0],sh),1.),q.math('MULTIPLY',e[2],.055))); c=q.mix(q.math('MULTIPLY',q.math('MULTIPLY',e[0],g),.95),c,oro); k=dict(Emission_Color=(1.,.46,.075),Emission_Strength=q.math('MULTIPLY',em,q.k))
    b=q.bsdf(Base_Color=c,Roughness=.78,Normal=q.bump(q.math('ADD',q.math('MULTIPLY',fib,.35),wav),.22,.03),Specular_IOR_Level=.25,Subsurface_Weight=.0,**k); q.b=b; return q
def uvs(U,F): return np.asarray(U)[np.asarray(F).ravel()]
def qg(nv,nu): i=np.arange(nv-1)[:,None]*nu+np.arange(nu-1); return np.stack([i,i+1,i+nu+1,i+nu],-1).reshape(-1,4)
class Bible:
    def __init__(s,L='base_L',R='base_R',st=1.15):
        s.e=empty(); nu,nv=90,40; t=np.linspace(0,PWm,nu); v=np.linspace(-HB,HB,nv); S,V=np.meshgrid(t,v); s.q={}
        for sg,n in((1,R),(-1,L)):
            z=pz(S)+.010*K*.06*np.sin(V*2.9/K*14+S*2.1)*ss(0,.1*K,S)+.0016*K*(fbm(S*1.3+sg,V*1.3,3,5)-.5); P=np.stack([sg*S,V,z],-1).reshape(-1,3); F=qg(nv,nu); F=F if sg>0 else F[:,::-1]; U=np.stack([S/PWm if sg>0 else 1-S/PWm,(V+HB)/PHm],-1).reshape(-1,2); q=pagemat(n,st=st); s.q[sg]=q; o=mesh('pagina',P,F,q.m,True,uvs(U,F),parent=s.e); setattr(s,'R' if sg>0 else 'L',o)
        q=M('canto'); q.bsdf(Base_Color=q.img(A('t/canto.jpg'),q.n('ShaderNodeUVMap').outputs[0],'REPEAT').outputs[0],Roughness=.32,Metallic=.65); canto=q.m; V_=[];F_=[];U_=[]; n0=0
        def add(P,F,U):
            nonlocal n0; V_.append(P); F_.append(F+n0); U_.append(U); n0+=len(P)
        for sg in(1,-1):
            for y,f in((-HB,1),(HB,-1)):
                top=np.stack([sg*t,0*t+y,pz(t)],-1); bot=np.stack([sg*(t*1.03+.002*K),0*t+y,0*t+.0055*K],-1); F=qg(2,nu); F=F if f*sg>0 else F[:,::-1]; add(np.concatenate([bot,top]),F,np.concatenate([np.stack([t/K*8,0*t],-1),np.stack([t/K*8,0*t+1],-1)]))
            y=np.linspace(-HB,HB,24); a=np.linspace(0,1,8); T_,Y=np.meshgrid(a,y); F=qg(24,8); add(np.stack([sg*(PWm+.007*K*(1-T_)**1.5),Y,.0055*K+(pz(PWm)-.0055*K)*T_],-1).reshape(-1,3),F if sg<0 else F[:,::-1],np.stack([Y/K*8,T_],-1).reshape(-1,2))
        F=np.vstack(F_); mesh('cantos',np.vstack(V_),F,canto,True,uvs(np.vstack(U_),F),parent=s.e)
        g=Geo(); w,h=PWm+.014*K,HB+.010*K
        for sg in(1,-1): g.box((sg*w/2,0,.0030*K),(w,2*h,.0048*K))
        g.tube((0,-h,.0025*K),(0,h,.0025*K),.0075*K,.0075*K,20); s.cover=g.obj('tapa',tx('Leather037',.55,mul=(.42,.28,.20),rough=.75,bump=1.6),True,.0016*K,parent=s.e)
        # cinta marcapaginas
        yy=np.linspace(HB,-HB-.085*K,90); x=(.012+.010*np.sin(yy/K*16+1)+.018*ss(-HB+.05*K,-HB-.075*K,yy))*K; z=np.where(yy>-HB,pz(x)+.0013*K,np.maximum(.0016*K,pz(.02*K)-((-HB-yy)*2.4)+.0013*K)); r=.0045*K; a=np.concatenate([np.stack([x-r,yy,z],-1),np.stack([x+r,yy,z+.0004*K],-1)]); mesh('cinta',a,qg(2,90),pbr('cinta',(.55,.30,.055),.38,.35,Sheen_Weight=.5),True,parent=s.e)
    def lit(s,v,side=1,k=None):
        s.q[side].lit.default_value=float(v)
        if k is not None: s.q[side].k.default_value=k
class Leaf:
    "hoja que pasa de derecha (0) a izquierda (1)"
    def __init__(s,tex='base_R',parent=None,n=44,m=12): S,V=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m)); F=qg(m,n); s.n,s.m=n,m; q=pagemat(tex,False); s.o=mesh('hoja',np.zeros((n*m,3)),F,q.m,True,uvs(np.stack([S,V],-1).reshape(-1,2),F),parent=parent)
    def set(s,t):
        s.o.hide_render=not .002<t<.998; n,m=s.n,s.m; u=np.linspace(0,PWm,n); sg=u/PWm; ang=math.pi*t+1.25*math.sin(math.pi*t)*(.55-sg)-.25*math.sin(2*math.pi*t)*sg; x=np.r_[0,np.cumsum(np.cos(ang[1:])*np.diff(u))]; z=np.r_[0,np.cumsum(np.sin(ang[1:])*np.diff(u))]+.022*K; z=np.maximum(z,pz(np.clip(x,-PWm,PWm))+.0014*K); v=np.linspace(-HB,HB,m); X,Y=np.meshgrid(x,v); Z=np.tile(z,(m,1))+.004*K*math.sin(math.pi*t)*np.sin(v/K*18)[:,None]*sg; s.o.data.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype(np.float32).ravel()); s.o.data.update()
CAND=[(-.245,.13,.155,.021),(-.30,.045,.095,.019),(.262,.165,.125,.020),(.315,.05,.075,.022),(-.17,.25,.20,.018),(.12,.31,.17,.019)]
def candle(x,y,h,rad,seed=0,power=1.,cera=None,lum_=True):
    x,y,h,rad=x*K,y*K,h*K,rad*K; r=np.random.default_rng(seed); n=56; a=np.linspace(0,2*np.pi,n,endpoint=False); zs=np.r_[.006*K,np.linspace(.012*K,h,24)]; dr=[(r.random()*6.28,r.uniform(.3,.95),r.uniform(.10,.2)) for _ in range(8)]; R=[]
    for z in zs:
        q=np.full(n,rad)*(1+.02*np.sin(3*a+z*2))
        for t0,l,w in dr: d=np.angle(np.exp(1j*(a-t0))); q=q+.0042*K*np.exp(-(d/w)**2)*(z>h*(1-l))*(1+.5*np.exp(-((z-h*(1-l))/(.006*K))**2))
        R.append(np.stack([x+q*np.cos(a),y+q*np.sin(a),0*a+z+(.004*K*np.sin(2*a+seed) if z==zs[-1] else 0)],-1))
    for f,dz in((.80,-.002),(.45,-.0055),(.02,-.006)): R.append(np.stack([x+rad*f*np.cos(a),y+rad*f*np.sin(a),0*a+h+dz*K],-1))
    q=M('cera%d'%seed); z=q.n('ShaderNodeSeparateXYZ',ins={0:q.coord('Object')}).outputs[2]; I=q.driver(1.); tp=q.math('POWER',2.718,q.math('DIVIDE',q.math('SUBTRACT',z,h),.022*K)); q.bsdf(Base_Color=q.mix(q.noise(q.coord('Object'),2.,3.),(.52,.39,.22),(.72,.60,.40)),Roughness=.42,Emission_Color=(1.,.36,.08),Emission_Strength=q.math('MULTIPLY',q.math('MULTIPLY',tp,I),1.0*power),Coat_Weight=.2)
    g=Geo(); g.loft(R); o=g.obj('vela',q.m,True); w=Geo(); w.tube((x,y,h-.006*K),(x+.0012*K,y,h+.0095*K),.0011*K,.0008*K,8); w.obj('mecha',pbr('mecha',(.01,.008,.006),.9)); p=Geo(); p.lathe([(rad*2.3,.0015*K),(rad*2.5,.010*K),(rad*2.35,.011*K),(rad*2.1,.005*K),(.001,.005*K)],(x,y,0),48); p.obj('plato',pbr('laton',(.42,.24,.08),.34,1.),True)
    f=flame((x+.001*K,y,h+.0055*K),.040*K,.021*K,st=6.5,seed=seed,candle=True); L=None; e=0
    if lum_: e=230*power*(K/14)**2; L=light('POINT',(x,y,h+.026*K),e,(1.,.50,.19),.007*K)
    c=dict(f=f,I=I,L=L,e=e,p=np.array((x,y,h+.012*K)),on=1.,seed=seed)
    def up(t):
        k=1+.16*(math.sin(t*11.3+seed*2)*.4+math.sin(t*17.9+seed)*.3+math.sin(t*5.1+seed*3)*.5); on=c['on']; f['I']=on*k; I.default_value=on*k; f.hide_render=on<.02; f.scale=(1,1,(.9+.1*k)*max(on,.05)**.5)
        if L: L.data.energy=e*k*on
    HAND.insert(0,up); return c
def scroll(x,y,yaw,L,rad,z=0.,mat=None):
    x,y,L,rad=x*K,y*K,L*K,rad*K; d=np.array([math.cos(yaw),math.sin(yaw),0]); c=np.array([x,y,z*K+rad]); t=np.linspace(0,2*np.pi*3.2,120); rr=rad*(.45+.55*t/t[-1]); px=np.array([-d[1],d[0],0]); A_=np.cos(t)[:,None]*px*rr[:,None]+np.sin(t)[:,None]*np.array([0,0,1.])*rr[:,None]; F=qg(2,120); mesh('rollo',np.concatenate([c-d*L/2+A_,c+d*L/2+A_]),F,mat or pmat('parch'),True,uvs(np.concatenate([np.stack([t*rad/K*.8,0*t+.05],-1),np.stack([t*rad/K*.8,0*t+.6],-1)]),F)); g=Geo(); g.tube(c-d*.008*K,c+d*.008*K,rad*1.05,None,28,False); g.obj('cinto',pbr('cinto',(.16,.03,.02),.8),True)
_pm={}
def pmat(n):
    if n not in _pm or _pm[n][0]!=id(bpy.context.scene): _pm[n]=(id(bpy.context.scene),pagemat(n))
    return _pm[n][1].m
def parchment(name='parch',w=.29,h=.41,loc=(0,0,0),rz=0.,seed=0,curl=1.):
    nu,nv=150,200; U,V=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv)); e=lambda a,s:(fbm(a*5+s,a*0+.2*s,3)-.5)*.030+(fbm(a*31+s,a*0+.4,2)-.5)*.011; X=(U-.5)*w; Y=(V-.5)*h; X=X+e(V,.1+seed)*np.clip(1-U/.06,0,1)+e(V,3.6+seed)*np.clip(1-(1-U)/.06,0,1); Y=Y+e(U,7.3+seed)*np.clip(1-V/.05,0,1)
    wr=(fbm(X*14,Y*14,3,seed)-.5)*.016+(1-np.abs(2*vn(X*24+.3,Y*20,seed+4)-1))**6*.0050+(fbm(X*90,Y*90,2,seed)-.5)*.0014; ed=np.minimum(U,1-U); Z=.004+wr*.9+.030*curl*np.clip(1-ed/.16,0,1)**2*(.6+.6*vn(V*3+U.round()*5,V*0+.5)); Z=np.maximum(Z,.0012); k=np.clip((V-.90)/.10,0,1); a=k*2*np.pi*1.35; R_=.016-.004*k; Y0=(.90-.5)*h; Y=np.where(V>.9,Y0+np.sin(a)*R_,Y); Z=np.where(V>.9,Z*(1-k)+.002+(1-np.cos(a))*R_,Z); F=qg(nv,nu); q=pagemat(name); o=mesh('pergamino',np.stack([X,Y,Z],-1).reshape(-1,3)*K,F,q.m,True,uvs(np.stack([U,V],-1).reshape(-1,2),F)); o.location=np.array(loc)*K; o.rotation_euler=(0,0,rz); return o,q
def room(cands=(0,1,2,3,4,5),power=1.,wall=True,scrolls=True,fill=1.):
    "mesa, velas, rollos, vasijas y pared al fondo; luz azul noche de relleno"
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.010,.022,.055,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55*fill
    wood=tx('Planks037A',.16,mul=(.62,.44,.32),rough=.85,bump=2.); g=Geo(); r=np.random.default_rng(3); y=-1.0*K
    for k in range(14): d=.155*K; g.box((r.uniform(-.1,.1)*K,y+k*d,-.03*K-r.random()*.001*K),(3.4*K,d*.985,.06*K))
    g.obj('mesa',wood,True,.0025*K)
    if wall: plane(5*K,3*K,tx('PaintedPlaster017',.10,mul=(.30,.24,.20),bump=2.),(0,1.55*K,.9*K),(math.pi/2,0,0))
    C={i:candle(*CAND[i],seed=i,power=power) for i in cands}
    if scrolls:
        for q in((.02,.36,.12,.30,.020),(.07,.405,.05,.27,.018),(-.40,.20,1.2,.24,.018),(.45,.0,1.9,.25,.018)): scroll(*q)
        scroll(.045,.382,.1,.28,.019,.037)
        g=Geo(); g.lathe([(.001,0),(.045,0),(.075,.03),(.092,.09),(.085,.145),(.05,.19),(.036,.215),(.040,.232),(.052,.240),(.048,.243),(.032,.22),(.030,.19)],n=56); o=g.obj('jarra',tx('Clay002',.25,col=(.30,.13,.065),bump=1.5),True,loc=(.40*K,.33*K,0)); o.scale=(K,)*3; gltf('brass_vase_01',(-.45*K,.38*K,0),0,h=.24*K)
    light('AREA',(-1.0*K,-.3*K,1.3*K),1500*fill,(.30,.48,1.),1.2*K,(0,0,0)); light('AREA',(.5*K,-.9*K,.55*K),900*fill,(1.,.62,.32),.5*K,(0,0,0)); return C
# ---------- el desierto que nace de la pagina
class Diorama:
    "relieve de arena sobre las dos paginas. k: altura 0..1; cov: cobertura de arena 0..1"
    def __init__(s,amp=.62,seed=3,res=(330,250),mid=(0,0),flat=.55,mount=1.,sun=None):
        nx,ny=res; x=np.linspace(-PWm*.985,PWm*.985,nx); y=np.linspace(-HB*.985,HB*.985,ny); X,Y=np.meshgrid(x,y); e=np.minimum((PWm-np.abs(X)),(HB-np.abs(Y)))+(fbm(X*2.3,Y*2.3,4,seed)-.5)*1.1; s.rim=ss(.02,.55,e); d=np.hypot(X-mid[0],(Y-mid[1])*1.0); s.H=lambda a,b:amp*(dunes(np.asarray(a)*26,np.asarray(b)*26+40,.62,seed,1.,34.,(mid[0]*26,mid[1]*26+40-999))+.55*np.maximum(fbm(np.asarray(a)*.75+3,np.asarray(b)*.75+1,2,seed)-.42,0)*mount*ss(.5,1.8,np.asarray(b)-mid[1]+.4)*3.2); s.h0=lambda a,b:s.H(a,b)*ss(flat*.35,flat*1.6,np.hypot(np.asarray(a)-mid[0],np.asarray(b)-mid[1]))+.05
        s.X,s.Y=X,Y; s.h=s.h0(X,Y); s.base=pz(X); q=sand(ripple=.6); s.q=q; s.cov=q.driver(1.); F=qg(ny,nx)
        # ondas mas finas: escala de maqueta
        for n in q.t.nodes:
            if n.type=='TEX_WAVE': n.inputs['Scale'].default_value=5.
            if n.type=='MAPPING' and abs(n.inputs['Scale'].default_value[0]-.55)<1e-4: n.inputs['Scale'].default_value=(1.4,)*3
        al=q.math('ADD',q.attr('rim').outputs['Fac'],q.math('MULTIPLY',q.math('SUBTRACT',q.noise(q.P,2.6,5.,.62),.5),.55)); th=q.math('SUBTRACT',1.15,q.math('MULTIPLY',s.cov,1.0)); a=q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:q.math('SUBTRACT',al,th),1:-.03,2:.10}).outputs[0]
        ed=q.math('MULTIPLY',q.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',ins={0:q.math('ABSOLUTE',q.math('SUBTRACT',al,q.math('ADD',th,.02))),1:.05,2:0.}).outputs[0],1.); s.glow=q.driver(0.); q.set(q.b.inputs['Emission Color'],(1.,.45,.10)); q.set(q.b.inputs['Emission Strength'],q.math('MULTIPLY',ed,s.glow)); q.set(q.b.inputs['Alpha'],a); q.m.surface_render_method='DITHERED'
        s.o=mesh('maqueta',np.stack([X,Y,s.base+s.h],-1).reshape(-1,3),F,q.m,True,attrs={'rim':('POINT','FLOAT',s.rim)}); s.amp=1.
    def set(s,k=1.,cov=1.,glow_=0.):
        z=s.base+s.h*s.rim*k+.004-.03*(1-ss(0,.4,cov)); s.o.data.vertices.foreach_set('co',np.stack([s.X,s.Y,z],-1).astype(np.float32).ravel()); s.o.data.update(); s.cov.default_value=cov; s.glow.default_value=glow_; s.o.hide_render=cov<.02; s.k=k
    def z(s,x,y): 
        return float(pz(x)+(s.h0(x,y))*getattr(s,'k',1.)+.004)
class Mini:
    "agrupa el chivo en un empty para verlo a otra escala"
    def __init__(s,g,sc): s.e=empty(); s.g=g; s.sc=sc; [setattr(o,'parent',s.e) for o in [g.o]+[e[0] for e in g.eyes]+([g.fur] if g.fur else [])]; s.e.scale=(sc,)*3
