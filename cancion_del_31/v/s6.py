from deco import *; from s4 import curtain; import plan
def build():
    s=reset(.35); bloom(s,.45,1.6,.55); world(.16,'wooden_lounge',(.5,.6,.9)); t0=plan.S['s6']; T=plan.T
    plane(14,14,tx('WoodFloor040',.9,rough=.4,mul=(.6,.42,.3),Coat_Weight=.6,Coat_Roughness=.1),(0,0,0)); curtain(2.9,10,6,(.008,.022,.07)); 
    fm=flag('Mexico',.64,(-1.20,.75,1.50),.05,2.2,.5,1.,.05,polemat=gold()); fc=flag('Colombia',.64,(1.20,.75,1.50),math.pi-.05,2.2,1.9,1.,.05,polemat=gold())
    m,h=mic(stand=1.12); m.location=(-.46,-.15,0)
    # atril con cuaderno abierto
    a=empty((.46,-.10,1.04)); a.rotation_euler=(math.radians(58),0,-.12); w=tx('Wood049',2.,col=(.28,.13,.06),Coat_Weight=.4); box((0,0,-.012),(.46,.34,.016),w,.004,a); box((0,-.17,.012),(.46,.02,.05),w,.004,a); g=Geo(); g.tube((.46,-.10,.03),(.46,-.08,1.0),.013,.013,16); [g.tube((.46,-.09,.20),(.46+.24*math.cos(x),-.09+.24*math.sin(x),.01),.010,.010,10) for x in(.5,2.6,4.7)]; g.obj('pie',w,True)
    nb,cv=notebook(a,.17,.24,None,True,(.03,.08,.20)); nb.location=(0,-.035,.0); cv.rotation_euler=(0,-math.pi+.10,0)
    light('SPOT',(-1.4,-1.6,4.),620,(1.,.82,.58),.08,(-.46,0,1.1),spot_size=.42,spot_blend=.5); light('SPOT',(1.4,-1.6,4.),620,(1.,.82,.58),.08,(.46,0,1.05),spot_size=.42,spot_blend=.5); light('AREA',(-1.6,-1.2,2.4),75,(1.,.86,.70),1.,(-.8,.8,1.8)); light('AREA',(1.6,-1.2,2.4),75,(1.,.86,.70),1.,(.8,.8,1.8)); light('AREA',(0,2.,3.6),90,(.40,.58,1.),2.,(0,2.8,1.5)); light('AREA',(0,.6,.35),16,(1.,.6,.3),.8,(0,0,1.2))
    for z,sg,y in((2.85,.35,1.9),(3.2,.45,2.2)): bulbs((-3,y,z),(3,y,z),sg,19,.034,st=7.)
    confetti(420,(0,.5,1.7),(3.4,2.6,3.2),.012,4,.4,None,.25); cam=camera(36,2.,2.6); ta=T(21.0)-t0
    def up(t):
        u=t-t0; k=ss(ta-.15,ta+.65,u); z=ss(2.10,3.05,u); L=lerp(np.array((-.05-.30*ss(0,1.6,u),-1.62,1.32)),np.array((.12+.28*ss(ta,3.3,u),-1.62,1.42)),k); T_=lerp(np.array((-.58,.2,1.42)),np.array((.58,.2,1.40)),k); L=lerp(L,np.array((0,-3.95-.25*max(0,u-2.6),1.60)),z)+shake(t,.004); T_=lerp(T_,np.array((0,.4,1.45)),z); look(cam,L,T_,.02*math.sin(u*1.3)); cam.data.dof.focus_distance=lerp(1.5,4.3,z); cam.data.dof.aperture_fstop=lerp(3.4,6.,z)
    return up
