from lib import *; import plan
def build():
    s=reset(.35); bloom(s,.35,1.3,.55); gradsky(top=(.005,.014,.040),hor=(.040,.085,.17),moon=(.42,.9,.42),haze=.55,msize=.04)
    fogbox((0,200,6),(700,500,30),.0035,zfall=10,emi=.10); s.eevee.volumetric_end=400
    sea(700,(0,300,-9),12,70,.7,7.,rough=.07)
    import city; C=city.City(6); R=random.Random(2)
    for r_ in range(5):
        x=-130
        while x<130: w=R.uniform(12,24); h=R.choice([8,10,14,17,24])+(R.uniform(10,30) if R.random()<.12 else 0); C.bld(x,215+r_*26,w,16,h,0,z0=-7.); x+=w+R.uniform(.5,6)
    C.done(); g=Geo(); g.box((0,330,-8.2),(420,250,3)); g.obj('tierra',pbr('t',(.03,.03,.035),.9)); g=glow('f',(1.,.6,.28),50.); h=Geo(); [h.box((x,202,-2.6),(.5,.5,.4)) for x in range(-130,131,9)]; h.obj('farolas',g)
    pm=pbr('asta',(.8,.83,.88),.22,1.); F=flag('Cuba',4.6,(-4.3,10,-3.3),.10,9.,.6,1.15,.05,None,.9,pm)
    light('AREA',(-6,3,3.5),950,(1.,.88,.74),3.,(0,10,-.6)); light('AREA',(8,15,4),1700,(.45,.66,1.),4.,(0,10,-.6)); light('SUN',(0,0,0),.4,(.6,.74,1.),.02,(-.4,-.8,-.4))
    c=camera(31,10,2.); t0=plan.S['s5']; L=plan.S['s6']-t0
    def up(t):
        k=(t-t0)/L; look(c,np.array((lerp(-1.1,1.1,k),lerp(-1.6,.0,k),lerp(-1.9,-1.2,k)))+shake(t,.012),(lerp(.2,.5,k),10,lerp(1.35,1.1,k))); c.data.dof.focus_distance=lerp(11.7,10.1,k)
    return up
