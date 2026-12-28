from lib import *; import plan,city
def build():
    s=reset(1.0); bloom(s,.45,1.2,.6); gradsky(top=(.006,.016,.045),hor=(.05,.10,.19),moon=(.80,.62,.40),haze=.42,msize=.034)
    I=city.havana(); sea(1800,(300,560,0),12,110,.85,8.); light('SUN',(0,0,0),1.7,(.62,.76,1.),.02,(-.80,-.62,-.52)) 
    fogbox((300,300,70),(2600,2600,150),.00055,zfall=60,emi=.10); s.eevee.volumetric_end=2400
    C0=np.array((-395.,float(city.coast(-395))+46,9.)); T0=np.array((150.,40.,24.)); dv=(T0-C0); dv/=np.linalg.norm(dv); rt=np.array((dv[1],-dv[0],0)); rt/=np.linalg.norm(rt)
    pm=pbr('asta',(.8,.83,.88),.22,1.); F=[flag('Estados_Unidos',2.6,C0+dv*15.5+rt*-4.7+(0,0,3.35),math.atan2(rt[1],rt[0])-.22,10.2,0,1.,.05,None,1.,pm),flag('Cuba',2.6,C0+dv*15.5+rt*-.15+(0,0,.35),math.atan2(rt[1],rt[0])-.22,7.6,1.3,1.,.05,None,1.,pm)]
    light('AREA',C0+dv*6+rt*-7+(0,0,7),260,(1.,.82,.62),3.,C0+dv*15.5); light('AREA',C0+dv*20+rt*9+(0,0,8),420,(.5,.68,1.),3.,C0+dv*15.5+(0,0,1))
    c=camera(30,15.5,2.4); px,py=I['puerto']; fl=light('POINT',(px,py,60),0,(1.,.55,.22),30.); fl.data.use_shadow=False
    g=Geo(); g.lathe([(0,-1),(.5,-.86),(.86,-.5),(1,0),(.86,.5),(.5,.86),(0,1)],(0,0,0),20); q=M('bola',True); lw=q.n('ShaderNodeLayerWeight',ins={0:.5}).outputs[1]; G=q.driver(); q.emit((1.,.62,.28),G,q.math('POWER',q.math('SUBTRACT',1.,lw),2.2)); ball=g.obj('bola',q.m,True,loc=(px,py,22)); sm=smoke((px+30,py,2),120,300,.05,t0=4.62,grow=2.)
    def up(t):
        if t<2.45:
            k=t/2.45; p=C0+dv*(1.8*k)+np.array((0,0,.5*k)); look(c,p+shake(t,.012),p+dv*20+np.array((0,0,1.7)),.004*math.sin(t)); c.data.lens=30; c.data.dof.focus_distance=15.5-1.8*k; 
            for f in F: f.location.z=f.location.z
        else:
            k=(t-2.45)/2.6; e=ss(0,1.05,k); x=lerp(120,240,e); y=float(city.coast(x)); look(c,np.array((x,y+lerp(30,20,e),lerp(24,34,e)))+shake(t,.05)+shake(t,.35*max(0,1-abs(t-4.9)*3),3),(px-lerp(210,60,e),lerp(-60,-150,e),lerp(26,46,e)),.0); c.data.lens=lerp(30,40,e); c.data.dof.focus_distance=700; c.data.dof.aperture_fstop=5.6
        a=max(0,t-4.62); pw=(1-math.exp(-a*22))*math.exp(-a*1.5) if a>0 else 0; fl.data.energy=5.5e6*pw; G.default_value=26*pw; ball.scale=[max(.01,26*(1-math.exp(-a*7)))]*3; ball.hide_render=a<=0
        for l in bpy.data.objects:
            if l.name.startswith(('flag_','asta')): l.hide_render=t>=2.45
    return up
