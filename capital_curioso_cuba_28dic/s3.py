from lib import *; import plan
def build():
    s=reset(.35); bloom(s,.42,1.2,.55); gradsky(top=(.004,.012,.034),hor=(.035,.075,.15),moon=(.25,.95,.22),haze=.35,msize=.05)
    fogbox((60,30,8),(400,200,20),.006,zfall=5,emi=.10); s.eevee.volumetric_end=300
    sea(420,(120,60,-1.6),12,60,.45,5.,rough=.06); light('SUN',(0,0,0),.5,(.6,.74,1.),.03,(-.2,-.7,-.5))
    # riel de luz: 1 unidad de x por medio año aprox.
    X=lambda y:(y-1961)*2.0; rail=pbr('riel',(.10,.13,.18),.22,.9); g=Geo(); g.box((65,0,-.12),(150,1.5,.22)); g.obj('riel',rail,bevel=.04)
    q=M('linea'); T=q.driver(); x=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs[0]}).outputs[0]; q.emit(q.mix(q.math('LESS_THAN',x,T),(.10,.20,.42),(1.,.10,.07)),q.math('ADD',.35,q.math('MULTIPLY',q.math('LESS_THAN',x,T),6.))); g=Geo(); g.box((65,-.66,.03),(150,.07,.05)); g.box((65,.66,.03),(150,.07,.05)); g.obj('linea',q.m)
    wh=pbr('num',(.80,.84,.90),.28,.15,Emission_Color=(.75,.85,1.),Emission_Strength=.10); rd=pbr('numr',(.62,.025,.025),.3,.1,Emission_Color=(1.,.05,.04),Emission_Strength=.35); st=pbr('acero',(.22,.26,.32),.3,.85); tick=glow('tick',(.45,.65,1.),2.6)
    g=Geo(); gt=Geo()
    for y in range(1961,2027): h=.55 if y%5==0 or y==1961 else .26; gt.box((X(y),.42,h/2),(.05,.05,h))
    gt.obj('ticks',tick)
    f=math.radians(90); face=math.radians(-34)
    text('1961',3.1,rd,extrude=.28,loc=(0,2.3,.0),rot=(f,0,face*.55),bevel=.03); text('2026',3.3,rd,extrude=.28,loc=(X(2026),2.3,0),rot=(f,0,face*.35),bevel=.03)
    for i,y in enumerate(range(1970,2025,10)): text(str(y),1.7,wh,extrude=.14,loc=(X(y),2.5 if i%2==0 else 2.0,0),rot=(f,0,face),bevel=.02)
    for x in(0,130): light('AREA',(x-4,-5,6),420,(1.,.80,.62),2.5,(x,2,1)); light('AREA',(x+5,6,5),520,(.45,.65,1.),2.5,(x,2,1.4))
    for x in range(18,125,18): light('AREA',(x-3,-4,5),180,(.7,.82,1.),2.,(x,2,1))
    # siluetas de 1961: costa, lanchas de desembarco lejanas (sin personas)
    dk=pbr('sil',(.02,.025,.035),.7); g=Geo()
    for x,y,sc in((-9,26,1.),(3,34,1.25),(14,29,.9)): 
        m=Matrix.Translation((x,y,-1.7))@Matrix.Scale(sc,4)@Matrix.Rotation(.3,4,'Z'); g.loft([xf(np.array([(a,-1.2*b,0),(a,-1.3*b,1.3),(a,1.3*b,1.3),(a,1.2*b,0)]),m) for a,b in((-4.5,1),(3.,1),(4.4,.85))]); g.box((-3.1,0,2.),(1.8,1.6,1.7),m=m); g.tube(xf(np.array([(-3.1,0,2.8)]),m)[0],xf(np.array([(-3.1,0,4.6)]),m)[0],.05,n=6)
    g.obj('lanchas',dk)
    r=np.random.default_rng(1); mo=Geo(); [mo.box((r.uniform(-6,140),r.uniform(-4,9),r.uniform(.2,6)),(.010,.010,.010)) for _ in range(1400)]; mo.obj('polvo',glow('polvo',(.7,.82,1.),3.))
    c=camera(30,8,2.2); t0=plan.S['s3']
    def up(t):
        u=t-t0; e=ss(1.55,5.15,u); x=lerp(0,130,e); d=lerp(9.4,8.2,ss(0,1.5,u)) if u<1.6 else lerp(8.2,9.6,ss(4.4,5.6,u)); mid=math.sin(math.pi*e); T.default_value=x if u>1.2 else x+ -1.
        look(c,np.array((x-2.2-3.8*mid,-d+1.4*mid,2.5+.7*mid))+shake(t,.010),(x+1.1*mid+.0,2.2,1.55+.1*mid),math.radians(2.5*mid)); c.data.dof.focus_distance=math.hypot(d+2,2); c.data.lens=lerp(30,25,mid)
    return up
