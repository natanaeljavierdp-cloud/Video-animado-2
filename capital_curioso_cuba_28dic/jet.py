from lib import *
def sec(x,w,zt,zb,n=2.4,cz=0.,k=28):
    a=np.arange(k)*2*np.pi/k; c,s=np.cos(a),np.sin(a); y=np.sign(c)*np.abs(c)**(2/n)*w; z=np.where(s>0,np.abs(s)**(2/n)*zt,-np.abs(s)**(2/n)*zb)+cz; return np.c_[np.full(k,x),y,z]
def wing(g,pts,th,m=None):
    "perfil alar: contorno (x,y) con espesor que baja a cero en los bordes"
    p=np.array(pts,float); c=p.mean(0); q=c+(p-c)*.86; n=len(p)
    v=np.vstack([np.c_[p,np.zeros(n)],np.c_[q,np.full(n,th)],np.c_[q,np.full(n,-th)]]); f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[(2*n+i,2*n+(i+1)%n,(i+1)%n,i) for i in range(n)]+[tuple(range(n,2*n)),tuple(range(2*n,3*n))[::-1]]
    g.add(v if m is None else xf(v,m),f)
def f35(parent=None,ab=1.):
    "F-35A a escala real, morro hacia +x, origen en el centro de gravedad"
    e=empty((0,0,0),parent); q=M('ram'); P=q.coord('Object'); nz=q.noise(P,1.1,3.); pan=q.n('ShaderNodeTexBrick',ins={'Vector':q.n('ShaderNodeMapping',ins={'Vector':P,'Scale':(.42,.55,.42)}).outputs[0],'Mortar Size':.006,'Scale':1.,'Color1':(1,1,1),'Color2':(.8,.8,.8),'Mortar':(.35,.35,.35)}).outputs[0]
    q.bsdf(Base_Color=q.mix(1.,q.ramp(nz,(.3,(.16,.18,.205)),(.7,(.22,.24,.27))),pan,'MULTIPLY'),Roughness=q.math('ADD',.34,q.math('MULTIPLY',nz,.16)),Metallic=.45); ram=q.m
    g=Geo(); g.loft([sec(8.2,.02,.02,.02),sec(7.9,.16,.13,.12),sec(7.2,.42,.34,.30),sec(6.2,.72,.56,.48),sec(5.0,.98,.72,.62),sec(3.9,1.22,.84,.74,2.8),sec(2.6,1.62,.98,.86,3.2),sec(1.0,1.86,1.10,.98,3.4),sec(-1.0,1.90,1.08,1.0,3.4),sec(-3.0,1.72,.96,.94,3.0),sec(-4.8,1.34,.82,.82,2.5),sec(-6.0,.92,.72,.72,2.1)])
    o=g.obj('fus',ram,True,parent=e); 
    g=Geo()
    for s in(1,-1):
        wing(g,[(3.1,s*1.5),(-1.35,s*5.35),(-3.05,s*5.35),(-3.75,s*1.3)],.13); wing(g,[(-4.4,s*1.25),(-6.75,s*3.42),(-7.75,s*3.42),(-7.5,s*1.05)],.07)
        r=Matrix.Translation((0,s*1.35,.55))@Matrix.Rotation(math.radians(-24)*s,4,'X')@Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))); wing(g,[(-2.9,0),(-5.0,2.75),(-6.35,2.75),(-6.7,0)],.07,r)
        rr=[sec(4.35,.02,.50,.50,3.5),sec(3.5,.34,.60,.56,3.5),sec(1.6,.40,.62,.6,3.5),sec(-1.,.2,.5,.5,3.)]; [x.__setitem__((slice(None),1),x[:,1]+s*y) for x,y in zip(rr,(1.62,1.52,1.62,1.75))]; g.loft(rr)
    g.obj('alas',ram,True,parent=e)
    g=Geo(); g.loft([sec(5.7,.03,.03,.03,2.,.52),sec(5.2,.36,.34,.2,2.,.56),sec(4.4,.50,.60,.2,2.,.58),sec(3.6,.50,.60,.2,2.,.64),sec(2.7,.36,.40,.2,2.,.76),sec(2.0,.05,.1,.1,2.,.92)]); g.obj('cabina',pbr('cab',(.05,.035,.015),.06,.85),True,parent=e)
    g=Geo(); g.lathe([(.72,0),(.70,.5),(.60,1.05),(.55,1.05),(.62,.4),(.45,-.2)],(0,0,0),30,Matrix.Translation((-6.0,0,0))@Matrix.Rotation(-math.pi/2,4,'Y')); g.obj('tobera',pbr('tob',(.12,.11,.10),.35,.9),True,parent=e)
    gl=M('fuego',True); z=gl.n('ShaderNodeSeparateXYZ',ins={0:gl.coord('Object')}).outputs[0]; k=gl.math('MULTIPLY',gl.math('SUBTRACT',-6.6,z),.22); al=gl.math('POWER',gl.math('SUBTRACT',1.,gl.math('MINIMUM',gl.math('MAXIMUM',k,0.),1.)),2.2); dm=gl.math('ADD',.55,gl.math('MULTIPLY',.45,gl.math('SINE',gl.math('MULTIPLY',z,7.)))); gl.emit(gl.ramp(k,(0,(1.,.62,.32)),(.35,(.9,.3,.5)),(1,(.25,.3,1.))),gl.math('MULTIPLY',dm,9.*ab),gl.math('MULTIPLY',al,.75))
    g=Geo(); g.tube((-6.7,0,0),(-11.0,0,0),.50,.10,20,False); g.obj('llama',gl.m,True,parent=e)
    g=Geo(); g.tube((-6.62,0,0),(-6.60,0,0),.55,.55,24); g.obj('disco',glow('disco',(1.,.50,.22),14*ab),parent=e)
    for y,c in((5.4,(.1,1,.3)),(-5.4,(1,.06,.04))): 
        g=Geo(); g.lathe([(0,-.06),(.06,0),(0,.06)],(-2.1,y,0),8); g.obj('nav',glow('nav',c,30),parent=e)
    l=light('POINT',(-8.2,0,0),900*ab,(1.,.45,.2),.4); l.parent=e
    return e
