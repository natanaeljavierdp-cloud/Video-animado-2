from lib import *; import plan,jet
def build():
    s=reset(.55); bloom(s,.40,1.4,.55); gradsky(top=(.004,.011,.030),hor=(.045,.085,.16),moon=(.70,.55,.27),haze=.6,msize=.045); sea(2400,(0,0,-62),12,120,1.5,13.,rough=.12,col=(.002,.006,.018))
    light('SUN',(0,0,0),1.9,(.66,.79,1.),.02,(-.70,-.55,-.36)); light('SUN',(0,0,0),.28,(.35,.5,.9),.3,(.6,-.5,.5)); light('AREA',(-16,-24,9),3800,(.62,.76,1.),10.,(0,0,0)); light('AREA',(17,-21,-9),2000,(.45,.62,1.),9.,(1,0,0)); light('AREA',(-32,-8,-10),3000,(.62,.76,1.),8.,(-19,17,-4.6))
    fogbox((0,200,-40),(2400,2000,60),.0011,zfall=None,emi=.10)
    J=[]
    for p,r in(((0,0,0),0.),((-19,17,-4.6),1.1)): e=empty(p); jet.f35(e,.55); J.append((e,np.array(p,float),r))
    # jirones de nube que pasan rapido (dan velocidad)
    cm=M('nube',True); P=cm.coord('Generated'); oi=cm.n('ShaderNodeObjectInfo').outputs['Random']; sp=cm.n('ShaderNodeVectorMath',operation='DISTANCE',ins={0:P,1:(.5,.5,0)}).outputs['Value']; nz=cm.noise(cm.n('ShaderNodeVectorMath',operation='ADD',ins={0:cm.n('ShaderNodeMapping',ins={'Vector':P,'Scale':(5.,2.,1.)}).outputs[0],1:cm.n('ShaderNodeCombineXYZ',ins={0:cm.math('MULTIPLY',oi,40.)}).outputs[0]}).outputs[0],1.1,8.,.62); al=cm.math('MULTIPLY',cm.math('MAXIMUM',cm.math('SUBTRACT',1.,cm.math('MULTIPLY',sp,2.1)),0.),cm.math('MAXIMUM',cm.math('MULTIPLY',cm.math('SUBTRACT',nz,.42),2.6),0.)); cm.emit((.16,.24,.40),.55,cm.math('MULTIPLY',al,.55))
    r=np.random.default_rng(3); CL=[]
    for i in range(26):
        w,h=r.uniform(60,150),r.uniform(12,30); o=mesh('nube',[(-w,-h,0),(w,-h,0),(w,h,0),(-w,h,0)],[(0,1,2,3)],cm.m); o.rotation_euler=(math.radians(82),0,0); near=i<6; o.visible_shadow=False; CL.append((o,r.uniform(-300,300),r.uniform(-16,-10) if near else r.uniform(45,190),r.uniform(-24,-12) if near else r.uniform(-34,16)))
    c=camera(31,24,2.8); t0=plan.S['s2a']
    def up(t):
        u=t-t0; k=u/2.4
        for e,p,r in J:
            q=p+np.array((lerp(-2.4,3.2,k)+.5*math.sin(u*1.3+r),.35*math.sin(u*1.7+r),.40*math.sin(u*2.1+r*2))); e.location=q; e.rotation_euler=(math.radians(-13+3.5*math.sin(u*1.5+r)),math.radians(-2.5+1.*math.sin(u*2+r)),.02*math.sin(u+r))
        for o,x,y,z in CL: o.location=((x-u*150+300)%600-300,y,z)
        look(c,np.array((lerp(17,13.5,k),lerp(-26,-24,k),lerp(-4.2,-1.4,k)))+shake(u,.03),(lerp(-4.2,-3.4,k),5,lerp(.6,-.6,k)),math.radians(-3)); c.data.dof.focus_distance=lerp(29,26.5,k)
    return up
