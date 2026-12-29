from deco import *; import plan
def build():
    s=reset(.35); bloom(s,.42,1.5,.55); world(.55,'the_sky_is_on_fire',(.75,.62,.72),2.2); t0=plan.S['s5b']
    pl=tx('Planks037A',1.5,mul=(.85,.62,.45)); 
    for i in range(6): box((0,-.42+i*.165,-.02),(1.9,.160,.04),pl,.005)
    # rancho: horcones, bahareque y fleco de palma; campo al fondo
    ad=tx('Ground048',.7,mul=(1.,.72,.5)); box((-1.75,2.0,.3),(1.5,.2,3.2),ad,.02); po=tx('Wood049',1.2,rough=1.3,col=(.30,.17,.09)); 
    for x,y in((-.98,1.1),(1.05,1.25)): g=Geo(); g.tube((x,y,-1.),(x+.02,y,2.1),.075,.065,14); g.obj('horcon',po,True)
    g=Geo(); g.tube((-2.,1.15,1.62),(2.2,1.2,1.66),.06,.06,12); g.obj('viga',po,True)
    r=np.random.default_rng(4); n=5200; _,put=cloud('palma_techo',n,None,[pbr('paja%d'%i,c,.8) for i,c in enumerate(((.42,.27,.11),(.30,.18,.07),(.55,.38,.17)))]); C=np.c_[r.uniform(-2.2,2.4,n),r.uniform(.95,1.5,n),r.uniform(1.32,1.85,n)]; a=r.normal(0,.16,n); L=r.uniform(.10,.26,n)[:,None]; put(C,np.c_[np.full(n,.007),0*a,0*a],np.c_[np.sin(a),r.normal(0,.25,n),-np.cos(a)]*L)
    plane(120,120,tx('Grass004',.25,mul=(.75,.8,.5)),(0,50,-1.)); grass((0,7,-1.),12,9,9000,.45,2,(.10,.17,.04)); hills(38,130,11,40,3,tx('Grass004',.12,mul=(.32,.42,.30)),-1.5,nx=160); [palm((x,y,-1.),h,(l,0),i,1.) for i,(x,y,h,l) in enumerate(((-3.2,9.,5.2,.7),(2.7,11.,6.4,-.6),(5.2,14.,6.,.5)))]
    v=vueltiao(R=.235); v.location=(-.13,.17,.0); v.rotation_euler=(.0,0,.35); f=flute(L=.52); f.location=(-.18,-.235,.0135); f.rotation_euler=(0,0,.20)
    ln=gltf('wooden_lantern_01',(.40,.33,0),.4,h=.34); lp=light('POINT',(.40,.33,.17),9,(1.,.50,.16),.04); ball(.018,glow('llama',(1.,.55,.18),90.),(.40,.33,.15),None,12,(.7,.7,1.5))
    for x,y,rz in((-.52,-.05,.5),): gltf('wicker_basket_01',(x,y+.42,0),rz,h=.17)
    g=Geo(); g.lathe([(1e-4,0),(.030,0),(.040,.03),(.043,.075),(.040,.075),(.037,.03),(1e-4,.008)],(.30,-.02,0),28); g.obj('pocillo',pbr('peltre',(.75,.77,.76),.3,Coat_Weight=.6),True)
    light('AREA',(1.3,-.6,1.2),30,(1.,.66,.36),.5,(0,0,.05)); light('AREA',(-1.2,-.7,.9),12,(.5,.6,1.),.7,(0,0,.1)); light('SUN',(0,0,0),1.6,(1.,.52,.28),.05,(-.5,-.9,-.35)); bulbs((-1.3,.95,1.30),(1.4,1.0,1.36),.12,9,.028,st=16.)
    r2=np.random.default_rng(8); _,pf,CF=cityglow(r2,70,(-1.6,1.6),(.6,3.5),(.0,1.3),(.004,.006),((1.,.75,.25),),40.); cam=camera(42,1.,2.8)
    def up(t):
        u=t-t0; k=u/2.3; e=ss(-.15,1.15,k); L=np.array((lerp(.62,-.42,e),lerp(-.86,-1.02,e),lerp(.30,.52,e)))+shake(t,.0025); look(cam,L,(lerp(-.06,-.04,e),.06,lerp(.075,.13,e)),.03*math.sin(u)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((-.10,-.02,.06)))); lp.data.energy=9*(1+.12*math.sin(t*17)+.08*math.sin(t*29)); q=CF+np.c_[.12*np.sin(t+CF[:,1]*9),.1*np.cos(t*.8+CF[:,2]*9),.07*np.sin(t*1.3+CF[:,0]*9)]; sz=np.full((70,1),.0045); pf(q,np.c_[sz,0*sz,0*sz],np.c_[0*sz,0*sz,sz])
    return up
