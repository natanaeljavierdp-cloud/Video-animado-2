"mapa satelital oscuro con lineas que viajan. Lo usan s5a, s12b y s13"
from deco import *; import plan,json
KX=.97; X0,X1,Y0,Y1=-120,-55,-15,37
C=dict(Mexico=(-101.5,22.6),Colombia=(-73.6,5.2),Republica_Dominicana=(-70.3,18.9),Venezuela=(-65.8,7.6)); IDS=dict(Mexico='484',Colombia='170',Republica_Dominicana='214',Venezuela='862')
NM=dict(Mexico='MÉXICO',Colombia='COLOMBIA',Republica_Dominicana='REP. DOMINICANA',Venezuela='VENEZUELA')
FO=dict(Colombia=(-7.8,1.2,2.4),Venezuela=(.2,.6,2.6))
def P2(lon,lat,z=0.): return np.array(((lon+80)*KX,lat-10,z),float)
def rings(cid):
    w=json.load(open(A('assets','countries-50m.json'))); tr=w['transform']; arcs=[]
    for a in w['arcs']: arcs.append(np.cumsum(np.array(a),0)*np.array(tr['scale'])+np.array(tr['translate']))
    g=[x for x in w['objects']['countries']['geometries'] if str(x.get('id'))==cid][0]; ps=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]; o=[]
    for p in ps:
        r=[]; 
        for i in p[0]: a=arcs[i] if i>=0 else arcs[~i][::-1]; r+=list(a[1:] if r else a)
        o.append(np.array(r))
    return o
def scene(names,lines,flags=()):
    from mathutils.geometry import tessellate_polygon
    s=reset(.35); bloom(s,.42,1.5,.6); world(.18,'dikhololo_night',(.5,.65,1.))
    q=M('mapa'); im=q.img(A('tex/mapa.jpg'),q.n('ShaderNodeUVMap').outputs[0]); g=q.n('ShaderNodeRGBToBW',ins={0:im.outputs[0]}).outputs[0]; q.bsdf(Base_Color=im.outputs[0],Roughness=.55,Emission_Color=im.outputs[0],Emission_Strength=1.15,Normal=q.bump(g,.35,.25)); a,b=P2(X0,Y0),P2(X1,Y1); mesh('mapa',[(a[0],a[1],0),(b[0],a[1],0),(b[0],b[1],0),(a[0],b[1],0)],[(0,1,2,3)],q.m,uv=[(0,0),(1,0),(1,1),(0,1)]); a,b=P2(-170,-50),P2(-10,70); q2=M('mapa2'); i2=q2.img(A('tex/mapa2.jpg'),q2.n('ShaderNodeUVMap').outputs[0]); q2.bsdf(Base_Color=i2.outputs[0],Roughness=.55,Emission_Color=i2.outputs[0],Emission_Strength=1.15); mesh('mapa2',[(a[0],a[1],-.12),(b[0],a[1],-.12),(b[0],b[1],-.12),(a[0],b[1],-.12)],[(0,1,2,3)],q2.m,uv=[(0,0),(1,0),(1,1),(0,1)]); plane(700,700,pbr('fondo',(.002,.006,.016),.8),(0,0,-.3))
    HL={}
    for n in names:
        fill=M('f'+n,True); al=fill.driver(.16); fill.emit((.10,.30,.75),.9,al); ed=M('e'+n); es=ed.driver(2.); ed.emit((.75,.88,1.),es)
        for r in rings(IDS[n]):
            r=np.array([P2(x,y) for x,y in r]); 
            if np.ptp(r[:,0])<.5 and np.ptp(r[:,1])<.5: continue
            tri=tessellate_polygon([[Vector(p) for p in r]]); mesh('rell',r+[0,0,.03],tri,fill.m); curve(r+[0,0,.06],.045,ed.m,res=1)
        HL[n]=(al,es)
        p=P2(*C[n]); pin=empty(tuple(p)); text(NM[n],1.9 if n!='Republica_Dominicana' else 1.5,glow('tx',(1.,1.,1.),2.2),extrude=.02,bevel=.0,loc=tuple(p+np.array((0,-3.4,.3) if n!='Republica_Dominicana' else (3.2,-3.0,.3))),rot=(math.radians(52),0,0))
    for n,sd in flags: p=P2(*C[n]); e=flag(n,3.0,tuple(p+np.array(FO.get(n,(-.6,.3,2.6)))),0,5.4,sd,1.,.42); light('AREA',tuple(p+np.array((2,-9,9))),900,(1,.95,.88),4.,tuple(p+np.array((1.5,0,4))))
    LN=[]
    for (n0,n1,ta,tb,col) in lines:
        p0,p1=P2(*C[n0]),P2(*C[n1]); L=np.linalg.norm(p1-p0); t=np.linspace(0,1,90)[:,None]; pp=p0+(p1-p0)*t; pp[:,2]=(L*.26*4*t*(1-t))[:,0]+.15
        m=M('linea'); st=m.driver(3.2); m.emit(col,st); o=curve(pp,.13,m.m,res=4); hd=ball(.30,glow('cab',(1.,.80,.7),9.)); rg=[]
        for k in range(3): g=Geo(); g.lathe([(.90,0),(1.,.05),(1.,0)],n=48); rm=M('onda',True); ra=rm.driver(0.); rm.emit(col,6.,ra); rg.append((g.obj('onda',rm.m,loc=tuple(p1+np.array((0,0,.1)))),ra))
        LN.append((o,hd,pp,ta,tb,rg,st))
    fogbox((0,30,4),(200,90,10),.003,(.35,.5,.9),.2); s.eevee.volumetric_end=200
    r=np.random.default_rng(1); _,put,C0=cityglow(r,40,(-22,22),(-16,20),(.5,12),(.02,.05),((1.,.8,.5),(.6,.8,1.)),5.); 
    def up(t):
        q_=C0.copy(); q_[:,2]=(q_[:,2]+t*.6)%12; q_[:,0]+=.4*np.sin(t*.7+q_[:,1]); sz=np.full((len(q_),1),.016); put(q_,np.c_[sz,0*sz,0*sz],np.c_[0*sz,.5*sz,.8*sz])
        for o,hd,pp,ta,tb,rg,st in LN:
            k=float(ss(0,1,(t-ta)/(tb-ta))); o.data.bevel_factor_end=max(k,1e-4); o.hide_render=t<=ta; i=k*89; j=min(88,int(i)); hd.location=tuple(lerp(pp[j],pp[j+1],i-j)); hd.hide_render=t<=ta; st.default_value=3.2+.8*math.sin(t*9)
            for z,(w,a_) in enumerate(rg): v=t-tb-.0-.16*z; s_=max(.01,4.6*(1-math.exp(-max(v,0)*2.6))); w.scale=(s_,s_,1); a_.default_value=0 if v<=0 else .9*math.exp(-v*2.4)
    HAND.append(up); return HL
RED_L=(.95,.022,.018); GOLD_L=(1.,.50,.08)
def cam_(t,a,lens=35): pass
def build():
    t0=plan.S['s5a']; HL=scene(('Mexico','Colombia'),[('Mexico','Colombia',t0+.12,t0+1.12,RED_L)],(('Mexico',.3),('Colombia',1.2))); cam=camera(34,30,5.6,(.1,900))
    def up(t):
        u=t-t0; k=ss(.05,1.25,u); a,b=P2(*C['Mexico']),P2(*C['Colombia']); p=lerp(a,b,k); L=p+np.array((lerp(3.,-2.,k),lerp(-19,-17,k)-4*math.sin(k*math.pi),lerp(17,14.5,k)+5*math.sin(k*math.pi)))+shake(t,.05); look(cam,L,p+np.array((.6,1.6,1.8)),lerp(-.10,.05,k)); cam.data.dof.focus_distance=float(np.linalg.norm(L-p)); HL['Colombia'][1].default_value=1.5+2*ss(.9,1.2,u); HL['Colombia'][0].default_value=.10+.30*ss(.9,1.2,u); HL['Mexico'][0].default_value=.34
    return up
