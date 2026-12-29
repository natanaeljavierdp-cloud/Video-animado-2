from deco import *; import plan
def build():
    s=reset(.30); bloom(s,.45,1.6,.55); world(.40,'the_sky_is_on_fire',(.7,.6,.7),1.); t0=plan.S['s11b']; box((0,.15,-.03),(2.6,1.0,.06),tx('Planks037A',1.2,mul=(.8,.6,.45)),.008)
    g=Geo(); [g.box((0,.90,-.3+i*.16),(4.,.05,.152)) for i in range(17)]; g.obj('pared',tx('PaintedWood007A',.9,col=(.90,.46,.06),bump=.7),bevel=.006); tr=tx('PaintedWood007A',1.,col=(.05,.42,.45)); box((-.62,.84,.95),(.9,.09,1.15),tr,.01); box((-.62,.82,.95),(.72,.09,.97),glow('v',(1.,.55,.20),2.5),0); g=Geo(); [g.box((-.62,.765,.50+k*.082),(.72,.016,.066)) for k in range(12)]; g.obj('pers',tr)
    tb=tambora(R=.155,L=.40); tb.location=(-.23,.22,.155); tb.rotation_euler=(0,0,.42); gu=guira(); gu.location=(.02,-.17,0); ac,op=acordeon(); ac.location=(.33,.13,0); ac.rotation_euler=(0,0,-.30); ac.scale=(.95,)*3
    k1=Geo(); k1.tube((0,0,0),(.32,0,0),.010,.013,12); pz=k1.obj('palo',tx('Wood049',5.,col=(.62,.36,.16)),True,loc=(-.36,-.17,.013)); pz.rotation_euler=(0,0,.35)
    m,h=mic(stand=.62); m.location=(-.36,.60,0); gltf('potted_plant_01',(.80,.62,0),.4,h=.62)
    for z,sg in((1.30,.16),(1.12,.2)): bulbs((-1.4,.74,z),(1.4,.74,z),sg,17,.020,st=22.)
    light('AREA',(1.1,-1.,1.3),30,(1.,.72,.46),.5,(0,.1,.15)); light('AREA',(-1.2,-.6,.9),12,(.5,.62,1.),.6,(0,.1,.15)); light('AREA',(0,.5,1.5),14,(1.,.6,.3),.8,(0,.2,0)); confetti(320,(0,.1,.8),(2.,1.4,1.8),.0085,5,.3,None,.3); cam=camera(38,1.3,3.2)
    def up(t):
        u=t-t0; b=math.sin(u*2*math.pi*2.1); op(.24+.075*math.sin(u*2*math.pi*1.05),.10+.06*math.sin(u*2*math.pi*1.05)); tb.location.z=.155+.003*abs(b); gu.rotation_euler=(0,.025*b,0); k=ss(-.1,1.1,u/3.35); L=np.array((lerp(-.62,.42,k),lerp(-1.18,-1.36,k),lerp(.40,.66,k)))+shake(t,.003); look(cam,L,(lerp(-.05,.05,k),.12,lerp(.27,.30,k)),.03*math.sin(u*1.2)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((.02,-.05,.2))))
    return up
