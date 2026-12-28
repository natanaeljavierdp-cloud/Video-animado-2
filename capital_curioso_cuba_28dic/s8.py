from lib import *; import plan
def build():
    s=reset(.55); bloom(s,.42,1.2,.6); gradsky(top=(.004,.011,.032),hor=(.030,.065,.13),haze=.2); s.eevee.volumetric_end=120; fogbox((0,20,4),(70,70,8.4),.010,zfall=3.2,emi=.08)
    q=M('piso8'); n=q.noise(q.coord('Object'),.8,7.,.6); q.bsdf(Base_Color=(.012,.018,.030),Roughness=q.math('ADD',.07,q.math('MULTIPLY',n,.18)),Normal=q.bump(n,.10,.04)); mesh('piso',[(-60,-30,0),(60,-30,0),(60,90,0),(-60,90,0)],[(0,1,2,3)],q.m)
    pm=pbr('asta',(.8,.83,.88),.22,1.); bs=pbr('base',(.12,.15,.20),.35,.6); D=[('Mexico',-4.75,9.6,5.5,ICE),('Brasil',-4.35,6.2,2.05,ICE),('Argentina',1.45,9.6,5.5,AMB),('Colombia',1.25,6.2,2.05,AMB)]
    for i,(k,x,y,z,col) in enumerate(D):
        h=2.05 if y>8 else 1.95; flag(k,h,(x,y,z),-.06 if x<0 else .06,z+h,i*1.37,1.,.07,None,.85,pm); g=Geo(); g.lathe([(.55,0),(.52,.2),(.3,.3),(0,.3)],(x,y,0),28); g.obj('b',bs,True); w=h*ASP[k]
        light('AREA',(x+w/2+(-3 if x<0 else 3),y-4,z+2.4),260,WHITE,2.,(x+w/2,y,z+h/2)); light('AREA',(x+w/2+(-2.5 if x<0 else 2.5),y+3,z+1.5),620,col,2.,(x+w/2,y,z+h/2))
    for sx,col in((-1,ICE),(1,AMB)): 
        light('SPOT',(sx*7.5,13,11),5200,col,.4,(sx*2.8,6,0),spot_size=.9,spot_blend=.7)
        g=Geo(); [g.box((sx*(1.2+j*.0)+sx*3.,2.2+a*1.0,.012),(5.2,.03,.012)) for j in(0,) for a in range(16)]; g.obj('lin',glow('lin%d'%sx,col,1.3))
    # Cuba al centro, sobre un disco
    g=Geo(); g.lathe([(1.35,0),(1.35,.16),(1.22,.24),(0,.24)],(0,4.4,0),48); g.obj('disco',bs,True); g=Geo(); g.lathe([(1.37,.05),(1.39,.08),(1.37,.11)],(0,4.4,0),64); g.obj('aro',glow('aro',(1,1,1),7.)); F=flag('Cuba',1.75,(-1.62,4.4,.95),0.,2.72-.02,2.2,.9,.08,None,.9,pm); light('AREA',(-2,0,3.4),170,WHITE,2.,(0,4.4,1.7)); light('AREA',(0,7,3.4),260,(.8,.88,1.),2.,(0,4.4,1.8))
    # grieta de luz que llega hasta Cuba y sigue
    r=np.random.default_rng(6); y=np.r_[np.linspace(-6,3.0,26),np.linspace(5.8,40,60)]; x=r.normal(0,.13,len(y)); x[25]=x[26]=0; w=.05+.05*r.random(len(y)); n=len(y); mesh('grieta',np.vstack([np.c_[x-w,y,0*y+.012],np.c_[x+w,y,0*y+.012]]),[(i,i+1,n+i+1,n+i) for i in range(n-1) if i!=25],glow('gr',(.95,.97,1.),9.))
    mo=Geo(); [mo.box((r.uniform(-7,7),r.uniform(-1,16),r.uniform(.2,9)),(.010,)*3) for _ in range(700)]; mo.obj('polvo',glow('polvo',(.8,.88,1.),2.5))
    c=camera(27,9,2.8); t0=plan.S['s8']; L=plan.END-t0
    def up(t):
        k=(t-t0)/L; e=out(0,1,k); look(c,np.array((lerp(-1.0,.7,k),lerp(-9.6,-7.7,e),lerp(2.1,2.9,k)))+shake(t,.012),(0,6,lerp(2.95,2.75,k)),math.radians(lerp(-1,1,k))); c.data.dof.focus_distance=lerp(15.,13.2,e)
    return up
