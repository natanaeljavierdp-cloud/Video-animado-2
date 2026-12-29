from deco import *; import plan
def build():
    s=reset(.25); bloom(s,.42,1.7,.6); world(.95,'the_sky_is_on_fire',(1.12,.84,.66),math.radians(200)); t0=plan.S['s10']
    sea(900,(0,430,-1.2),11,90,.55,7.,(.010,.045,.06),.10,.8,.35); sd=tx('Ground048',.4,mul=(1.25,.95,.7)); n=80; X,V=np.meshgrid(np.linspace(-90,90,n),np.linspace(0,1,24)); Yb=lerp(7.,34.,V)+2.5*np.sin(X*.05)*V; Zb=.0-2.4*V**1.7; mesh('playa',np.c_[X.ravel(),Yb.ravel(),Zb.ravel()],[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(23) for i in range(n-1)],sd,True)
    plane(200,26,tx('Asphalt026C',.35,rough=.7),(0,-6,.0)); 
    # pista paralela a la costa, mas atras
    box((20,62,-.6),(420,26,1.6),tx('Asphalt026C',.15),0); [box((-160+i*14,62,.215),(7,.6,.02),pbr('raya',(.8,.8,.78),.6),0) for i in range(26)]
    g=Geo(); [g.lathe([(1e-4,-.16),(.16,0),(1e-4,.16)],(-170+i*9,s_,.45),8) for i in range(42) for s_ in(49.5,74.5)]; g.obj('luces',glow('lp',(1.,.75,.35),45.),True)
    hills(330,900,46,160,5,pbr('sierra',(.035,.05,.075),.95),-3,nx=240)
    for i,(x,y,h,l,sc) in enumerate(((-3.6,8.,6.6,1.2,1.),(3.9,9.,7.6,-1.3,1.),(5.6,13.,8.4,.9,1.),(-6.8,15,8.,.9,1.),(-12,24,8.5,1.,1.),(13,25,9,-1.,1.))): palm((x,y,-.05-.03*max(0,y-7)),h,(l,0),i+3,sc)
    av=airliner(); lf=light('SPOT',(0,0,0),60000,(1.,.93,.80),.4,None,spot_size=.5,spot_blend=.8); lf.parent=av; lf.location=(15,0,-2); lf.rotation_euler=(0,-math.radians(80),0)
    fg=flag('Republica_Dominicana',.92,(-1.05,2.3,1.55),0,2.7,.8,1.15,.05)
    gltf('vintage_suitcase',(-.40,-.15,0),.35,h=.50); gltf('vintage_suitcase',(.02,.28,0),-.2,h=.62); gift((.42,-.22,0),(.34,.30,.26),(.75,.05,.06),(.95,.78,.35),.3); gift((.40,-.20,.26),(.22,.22,.17),(.04,.12,.38),(.9,.9,.88),.75); gift((-.06,-.42,0),(.25,.22,.20),(.05,.35,.22),(.85,.06,.08),-.4); gift((-.44,-.12,.50),(.24,.20,.15),(.90,.85,.75),(.70,.03,.05),.1)
    light('AREA',(1.8,-2.6,1.8),100,(1.,.78,.55),1.2,(0,0,.4)); light('AREA',(-2.4,-1.4,1.6),45,(.55,.65,1.),1.4,(0,0,.4)); light('SUN',(0,0,0),1.8,(1.,.50,.24),.04,(.35,-1.,-.22)); confetti(240,(0,1.5,1.7),(4,5,3.6),.014,4,.4,None,.2); cam=camera(33,4,3.5,(.05,3000))
    def up(t):
        u=t-t0; k=u/2.65; td=1.55; x=lerp(-58,34,k**.92); z=4.35+max(0,(td-u))*5.2; pit=-.075*(1-ss(td,td+.9,u)); av.location=(x,62,z-.0); av.rotation_euler=(.02*math.sin(u*3)*(u<td),pit,0); e=ss(-.2,1.15,k); L=np.array((lerp(.95,-.20,e),lerp(-4.0,-3.2,e),lerp(.62,1.02,e)))+shake(t,.008); look(cam,L,(lerp(-.06,.03,e),2.,lerp(1.62,1.42,e)),.02*math.sin(u)); cam.data.dof.focus_distance=lerp(5.6,3.3,ss(.5,.9,k)); cam.data.dof.aperture_fstop=5.
    return up
