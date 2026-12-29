from deco import *; import plan
def curtain(y,w=9,h=6,col=(.30,.012,.02)):
    n=420; X=np.linspace(-w/2,w/2,n); V=[]
    for z,k in((h,.6),(h*.5,1.),(0,1.25)): V+=[(x,y+k*(.13*math.sin(x*9.5)+.05*math.sin(x*21+1)),z) for x in X]
    return mesh('telon',V,[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(2) for i in range(n-1)],pbr('terciopelo',col,.8,Sheen_Weight=1.,Sheen_Roughness=.35,Sheen_Tint=(1.,.35,.3,1)),True)
def build():
    s=reset(.35); bloom(s,.5,1.5,.6); world(.10,'wooden_lounge',(.5,.55,.8)); t0=plan.S['s4']; plane(12,12,tx('WoodFloor040',.9,rough=.45,mul=(.55,.36,.25),Coat_Weight=.5,Coat_Roughness=.12),(0,0,0)); curtain(2.6)
    m,h=mic(stand=1.36); m.scale=(1.0,)*3
    sp=light('SPOT',(-.9,-.3,4.6),1500,(1.,.80,.55),.10,(0,0,1.1),spot_size=.42,spot_blend=.35); light('SPOT',(1.6,1.8,4.2),700,(1.,.45,.25),.1,(0,.2,1.),spot_size=.3,spot_blend=.5); light('AREA',(1.2,-1.4,1.7),16,(1.,.72,.45),.5,(0,0,1.36)); light('AREA',(-1.3,.7,1.5),14,(.45,.6,1.),.4,(0,0,1.36)); light('AREA',(0,.6,3.),60,(1.,.35,.25),2.,(0,2.6,1.4))
    fogbox((0,.8,2.2),(6,5,4.6),.032,(1.,.85,.65),.35); s.eevee.use_volumetric_shadows=True; s.eevee.volumetric_end=30; s.eevee.volumetric_tile_size='4'
    for y,z,sg in((2.2,2.5,.35),(2.0,3.0,.45)): bulbs((-2.4,y,z),(2.4,y,z),sg,15,.035,st=7.)
    confetti(260,(0,.6,1.6),(2.4,2.6,2.6),.011,8,.25,None,.12); cam=camera(50,1.2,3.2)
    def up(t):
        u=t-t0; k=u/2.95; an=lerp(-.55,.42,ss(-.1,1.1,k)); d=lerp(1.12,.86,k); L=np.array((math.sin(an)*d,-math.cos(an)*d,lerp(1.18,1.42,k)))+shake(t,.003); look(cam,L,(0.02,0,lerp(1.33,1.315,k)),.03*math.sin(u)); cam.data.dof.focus_distance=d-.03; sp.data.energy=1500*(1+.03*math.sin(t*19))*ss(-.05,.18,u)
    return up
