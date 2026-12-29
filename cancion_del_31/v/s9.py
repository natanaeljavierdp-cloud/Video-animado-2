from deco import *; import plan
def build():
    s=reset(.40); bloom(s,.42,1.5,.55); gradsky(top=(.010,.022,.075),hor=(.22,.15,.17),haze=.3,stars=.7); t0=plan.S['s9']
    # El Avila: cresta larga detras de Caracas
    q=M('avila'); P=q.coord('Object'); nz=q.noise(P,.06,9.,.65); q.bsdf(Base_Color=q.ramp(nz,(.3,(.012,.036,.028)),(.7,(0.07,.15,.08))),Roughness=.95,Normal=q.bump(nz,1.,3.)); hills(430,1500,215,190,7,q.m,-45,[(-420,170,.70),(-150,130,.98),(60,120,1.18),(270,150,.92),(520,170,.74)],420,44)
    r=np.random.default_rng(11); mats=[winmat(i,(.30,.30,.30),3.,.50,b) for i,b in enumerate(((.05,.055,.07),(.075,.065,.06),(.04,.05,.075),(.085,.08,.08)))]; G=[Geo() for _ in mats]
    for i in range(900):
        y=r.uniform(120,425); x=r.uniform(-.55,.55)*(y+110); h=r.uniform(10,28)+(r.random()<.16)*r.uniform(14,38)*(y>200); w=r.uniform(9,17); d=r.uniform(9,16); G[i%4].box((x,y,h/2-45),(w,d,h)); 
        if r.random()<.4: G[i%4].box((x,y,h-45+1.5),(w*.4,d*.4,3))
    for x in(-52,-20): G[2].box((x,330,4),(20,20,98)); G[2].box((x,330,55),(14,14,6))   # torres gemelas de Parque Central
    [g.obj('ciudad',m) for g,m in zip(G,mats)]; plane(1600,900,pbr('suelo',(.012,.014,.02),.9),(0,300,-45)); cityglow(r,3800,(-260,260),(165,425),(-44,-38),(.35,.8),st=6.); cityglow(r,340,(-300,300),(428,450),(-40,-5),(.5,1.),st=5.); cityglow(r,26,(55,66),(560,566),(205,214),(.9,1.3),((1.,.3,.15),),8.)
    fogbox((0,280,-10),(1500,420,70),.0009,(.75,.55,.45),.2,16.,.30); s.eevee.volumetric_end=700
    light('SUN',(0,0,0),1.7,(1.,.66,.48),.1,(.8,.45,-.35)); light('SUN',(0,0,0),.35,(.45,.6,1.),.2,(-.4,.8,-.5)); light('AREA',(-6,-16,10),5200,(1.,.86,.68),6.,(6,4,8)); light('AREA',(16,12,3),2200,(.5,.65,1.),5.,(6,2,8))
    h=8.4; w=h*ASP['Venezuela']; e=empty((-6.1,4.,4.1)); nx,ny=170,96; U,V=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny)); F_=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]; uv=[(U.ravel()[k],V.ravel()[k]) for f in F_ for k in f]; o=mesh('ven',np.zeros((nx*ny,3)),F_,flagmat('Venezuela',.06),True,uv,parent=e); o.data.materials[0].node_tree.nodes
    g=Geo(); g.tube((-.16,0,-14),(-.16,0,h*1.06),.17,.14,24); g.lathe([(1e-4,h*1.06),(.3,h*1.075),(.34,h*1.10),(.2,h*1.13),(1e-4,h*1.14)],(-.16,0,0),24); g.obj('asta',gold(),True,parent=e)
    confetti(900,(0,6,8),(16,16,20),.055,4,1.5,None,.2); fireworks([(-75,300,120,t0+.2,1),(60,300,135,t0+1.,0),(-20,300,150,t0+1.9,3),(80,300,115,t0+2.8,2),(-70,300,140,t0+3.6,4),(20,300,140,t0+4.4,1)],34,24.,190,2.6)
    cam=camera(30,20,6.,(.1,3000))
    def up(t):
        u=t-t0; k=1-math.exp(-max(0,u+.05)*3.4)*math.cos(max(0,u)*5.5)*1.0; k=float(np.clip(k,.03,1.05)); tt=t*1.0; K=U*w/h; a=h*(.02+.115*U**.8); ph=4.6*K-5.2*tt; ro=(1-min(k,1))
        y=a*(np.sin(ph+.8*V)+.42*np.sin(1.7*ph-1.3*V+1.7)+.18*np.sin(7.7*K+3.1*V-8*tt)); x=U*w*.965*k-.33*a*np.cos(ph+.8*V)*U; y+=ro*1.6*np.sin(U*34)*U**.3; z=V*h-.055*h*U**1.6*(1+.3*np.sin(1.4*tt))-ro*h*.35*U+.02*h*U*np.sin(ph*.7+2*V)
        o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); o.data.update()
        e_=ss(-.3,5.8,u); q_=out(0,1.1,u); L=np.array((lerp(-7.,3.4,e_),lerp(-15,-21.,q_)+2.6*e_,lerp(5.2,9.4,e_)))+shake(t,.05); look(cam,L,(lerp(-1.,.3,e_),4.,lerp(7.2,8.0,q_)),lerp(-.06,.03,e_)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((0,4,8))))
    return up
