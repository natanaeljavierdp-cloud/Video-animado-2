import sys; sys.path.insert(0,'/tmp/work')
import bpy, bmesh, numpy as np, math, os, time
from mathutils import Matrix, Vector, Euler
from common import *
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=W; s.render.resolution_y=H; s.render.resolution_percentage=100
s.display.render_aa=os.environ.get('AA','8'); sh=s.display.shading
sh.light='STUDIO'; sh.color_type='TEXTURE'; sh.show_shadows=True; sh.shadow_intensity=.55; sh.show_specular_highlight=True
sh.show_cavity=False; s.display.light_direction=(-.45,.35,.82); s.display.shadow_focus=.4
P=bpy.context.preferences.system; P.use_studio_light_edit=True
P.light_ambient=(.30,.33,.40)
for l,(d,c,sp,sm_) in zip(P.solid_lights,[((-.55,.45,.70),(.80,.82,.88),(.8,.85,.95),.25),((.75,.25,.35),(.22,.28,.40),(.5,.6,.8),.3),((-.1,-.75,.4),(.10,.12,.18),(.1,.12,.2),.5),((.3,.85,-.2),(.25,.30,.42),(.9,1,1),.1)]):
    l.use=True; l.direction=Vector(d).normalized(); l.diffuse_color=c; l.specular_color=sp; l.smooth=sm_
s.view_settings.view_transform='Standard'
vl=s.view_layers[0]; vl.use_pass_z=True
im=s.render.image_settings; im.media_type='MULTI_LAYER_IMAGE'; im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='ZIP'
s.render.film_transparent=True
co=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(co); s.camera=co; co.data.sensor_fit='VERTICAL'; co.data.clip_start=.3; co.data.clip_end=600
def lin(h): 
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,h,met=0,ro=.6):
    m=bpy.data.materials.new(n); m.diffuse_color=lin(h) if isinstance(h,str) else h; m.metallic=met; m.roughness=ro; return m
NAVY=mat('navy','0D2342',0,.35); NAVD=mat('navd','0B1F3A',0,.4); RED=mat('red','E02A2A',0,.35); WHT=mat('wht','FFFFFF',0,.7); GRY=mat('gry','9FB2CC',0,.6)
SIL=mat('sil','C9D3E0',.75,.28); STL=mat('stl','7F8EA6',.7,.3); COIN=mat('coin','B9C5D6',.8,.22); COIN2=mat('coin2','8596B0',.8,.3)
def obj(n,d,m=None,par=None,shadow=True):
    o=bpy.data.objects.new(n,d); s.collection.objects.link(o)
    if m and hasattr(d,'materials') and not d.materials: d.materials.append(m)
    o.parent=par; o.display.show_shadows=shadow; return o
def mesh(n,v,f,smooth=False,uv=None):
    d=bpy.data.meshes.new(n); d.from_pydata([tuple(map(float,x)) for x in v],[],f); d.update()
    if smooth: d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    return d
def empty(n,par=None): return obj(n,None,None,par)
def imgmat(n,path):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(path); nt.nodes.active=i; m.roughness=1.; m.specular_intensity=0.; return m
# ---------- mapa en relieve
Z=np.load('data/height16.npy'); R_=8
for ti in range(3):
  for tj in range(4):
    n=32*R_; ii,jj=np.meshgrid(np.arange(n+1),np.arange(n+1))
    x=-126+32*ti+ii/R_; y=62-32*tj-jj/R_
    px=np.clip(((32*ti+ii/R_)*16).astype(int),0,Z.shape[1]-1); py=np.clip(((32*tj+jj/R_)*16).astype(int),0,Z.shape[0]-1)
    v=np.stack([x,y,Z[py,px]],-1).reshape(-1,3).astype(np.float32)
    q=(jj[:-1,:-1]*(n+1)+ii[:-1,:-1]).ravel(); F=np.stack([q,q+n+1,q+n+2,q+1],1).astype(np.int32)
    d=bpy.data.meshes.new('map'); d.vertices.add(len(v)); d.vertices.foreach_set('co',v.ravel()); d.loops.add(F.size); d.loops.foreach_set('vertex_index',F.ravel())
    d.polygons.add(len(F)); d.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); d.update(); d.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    uv=np.stack([ii/n,1-jj/n],-1).reshape(-1,2)[F.ravel()].astype(np.float32); d.uv_layers.new(name='u').data.foreach_set('uv',uv.ravel()); d.update()
    d.materials.append(imgmat(f'm{ti}{tj}',f'/tmp/work/tex/m_{ti}_{tj}.png')); obj('map',d,shadow=False)
# ---------- piezas
def rbox(w,h,d,r=.25,bv=.06,m=NAVY):
    """losa redondeada con bisel, frente hacia +Z"""
    def ring(ins,z):
        o=[];rr=max(.01,r-ins)
        for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
            for k in range(7): a=math.radians(a0+15*k); o.append((cx+rr*math.cos(a),cy+rr*math.sin(a),z))
        return o
    L=[ring(bv,-d/2),ring(0,-d/2+bv),ring(0,d/2-bv),ring(bv,d/2)]; n=28; v=sum(L,[]); f=[tuple(range(n-1,-1,-1)),tuple(range(3*n,4*n))]
    for a in range(3):
        for k in range(n): f.append((a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k))
    me=mesh('rb',v,f); me.materials.append(m); return me
def cyl(r,h,n=40,m=SIL,bv=.0,r2=None):
    r2=r if r2 is None else r2; L=[(r-bv,-h/2),(r,-h/2+bv),(r2,h/2-bv),(r2-bv,h/2)] if bv else [(r,-h/2),(r2,h/2)]
    v=[(a*math.cos(2*math.pi*k/n),a*math.sin(2*math.pi*k/n),z) for a,z in L for k in range(n)]; f=[tuple(range(n-1,-1,-1)),tuple(range((len(L)-1)*n,len(L)*n))]
    for a in range(len(L)-1):
        for k in range(n): f.append((a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k))
    me=mesh('cy',v,f); me.materials.append(m); 
    for p in me.polygons[2:]: p.use_smooth=True
    return me
def bm_mesh(fn,m):
    b=bmesh.new(); fn(b); me=bpy.data.meshes.new('b'); b.to_mesh(me); b.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
def torus(R,r,m,n=48,k=12):
    v=[((R+r*math.cos(b))*math.cos(a),(R+r*math.cos(b))*math.sin(a),r*math.sin(b)) for a in np.linspace(0,2*math.pi,n,False) for b in np.linspace(0,2*math.pi,k,False)]
    f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)]
    me=mesh('to',v,f,True); me.materials.append(m); return me
FT={w:bpy.data.fonts.load(f'/tmp/work/fonts/P-{w}.ttf') for w in('Black','ExtraBold','Bold')}
def text(b,size,m=WHT,par=None,loc=(0,0,0),font='ExtraBold',ex=.05,al='CENTER',fit=None):
    c=bpy.data.curves.new('t','FONT'); c.body=b; c.font=FT[font]; c.size=size; c.extrude=ex; c.align_x=al; c.align_y='CENTER'; c.resolution_u=4; c.materials.append(m)
    o=obj('t',c,None,par,False); o.location=loc
    if fit:
        bpy.context.view_layer.update(); w=o.dimensions.x
        if w>fit: c.size=size*fit/w
    return o
def card(w,h,par=None,d=.35):
    e=empty('card',par); obj('fr',rbox(w+.18,h+.18,d*.55,.42,.05,RED),None,e); obj('bd',rbox(w,h,d,.34,.07,NAVY),None,e); return e
def show(o,v):
    o.hide_render=not v
    for c in o.children: show(c,v)
def setm(o,loc,R,sc=1.,ex=None):
    M=Matrix([list(map(float,r)) for r in R]); 
    if ex is not None: M=M@Euler(ex).to_matrix()
    o.matrix_world=Matrix.Translation(Vector(map(float,loc)))@M.to_4x4()@Matrix.Scale(max(sc,1e-4),4)
UP=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)   # texto vertical mirando al sur
U=[]                                             # actualizadores por escena: (t0,t1,raiz,fn)
def reg(a,b,root,fn): U.append((a,b,root,fn))
def cnt(o,v,f): 
    n=f(v)
    if o.data.body!=n: o.data.body=n
# ---------- monedas
def coin_mesh():
    b=cyl(.62,.13,36,COIN,.025); return b
CM=coin_mesh(); CR_=torus(.5,.035,COIN2,36,8); CT=None
def coin(par=None,sc=1.):
    e=empty('coin',par); obj('c',CM,None,e); 
    for z in(.06,-.06): obj('cr',CR_,None,e,False).location=(0,0,z)
    e.scale=(sc,)*3; return e
rng=np.random.default_rng(4)
# ---------- ESCENA 1: relojes
E1=empty('E1'); clocks=[]
for sd,(lab,nc) in zip((-1,1),(('1  DÍA',17),('1  HORA',18))):
    cx=CLK[0]+sd*3.45; e=empty('clk',E1); setm(e,(cx,CLK[1],8.0),UP@np.array([[math.cos(-sd*.3),0,math.sin(-sd*.3)],[0,1,0],[-math.sin(-sd*.3),0,math.cos(-sd*.3)]]))
    obj('rim',cyl(2.95,.9,72,NAVY,.12),None,e); obj('rr',torus(2.86,.13,RED,72,12),None,e).location=(0,0,.42); obj('dial',cyl(2.62,.1,72,mat('dial','E8EEF6',0,.5)),None,e).location=(0,0,.45)
    marks=[]
    for k in range(12):
        a=math.pi/2-k*math.pi/6; mk=obj('mk',rbox(.42,.17 if k%3 else .26,.1,.05,.02,NAVD),None,e,False); mk.location=(2.18*math.cos(a),2.18*math.sin(a),.53); mk.rotation_euler=(0,0,a); marks.append(mk)
        mr=obj('mr',rbox(.5,.24 if k%3 else .32,.12,.05,.02,RED),None,e,False); mr.location=(2.18*math.cos(a),2.18*math.sin(a),.55); mr.rotation_euler=(0,0,a); marks.append(mr)
    hh=empty('hh',e); obj('h',rbox(.26,1.5,.1,.1,.03,NAVD),None,hh,False).location=(0,.62,.64); mh=empty('mh',e); obj('m',rbox(.17,2.15,.1,.07,.03,RED),None,mh,False).location=(0,.9,.76)
    obj('pin',cyl(.2,.3,24,SIL,.04),None,e,False).location=(0,0,.75)
    pl=empty('pl',E1); setm(pl,(cx,CLK[1],.95),UP); obj('pf',rbox(5.1,1.75,3.5,.3,.05,RED),None,pl).location=(0,0,-.08); obj('pb',rbox(4.95,1.6,3.6,.26,.07,NAVY),None,pl); text(lab,1.22,WHT,pl,(0,-.02,1.84),'Black',.06)
    cs=[]
    for i in range(nc):
        st=i%4; c=coin(E1); ox=[-1.5,-.5,.52,1.5][st]*1.02+rng.uniform(-.05,.05); oy=[.25,-.3,.3,-.2][st]+rng.uniform(-.05,.05); lv=i//4
        cs.append((c,cx+ox,CLK[1]+oy-.2,1.86+.14*lv,.15+2.75*(i/nc)**.9,rng.uniform(0,6.3),rng.uniform(-1,1)*6))
    clocks.append((hh,mh,marks,cs,sd))
def up1(t):
    u=tw(t)
    for hh,mh,marks,cs,sd in clocks:
        p=sm(.1,3.05,u); hrs=8+(8*p if sd<0 else p)+max(0,u-3.1)*.015
        hh.rotation_euler=(0,0,-hrs*math.pi/6); mh.rotation_euler=(0,0,-hrs*2*math.pi)
        for k in range(12):
            on=any(abs(k+12*q-8)<1e-6 or 8<k+12*q<=hrs+1e-3 for q in(0,1)); marks[2*k].hide_render=on; marks[2*k+1].hide_render=not on
        for c,x,y,z,t0,ph,w in cs:
            q=(u-t0)/.55; vis=q>0
            for o in c.children: o.hide_render=not vis
            if vis:
                h=max(0,3.1*(1-q*q)) if q<1 else (.22*max(0,math.sin((q-1)*9))*math.exp(-(q-1)*7))
                k=max(0,1-q); c.location=(x,y,z+h); c.rotation_euler=(w*k*.7,w*k,ph+k*3)
reg(-1,7.1,E1,up1)
SM=empty('SM'); text('SALARIO',2.5,WHT,SM,(0,1.15,0),'Black',.22); text('MÍNIMO',2.5,RED,SM,(0,-1.25,0),'Black',.22)
pS,RS=place(540,1290,17.5,6.3)
def upsm(t): setm(SM,pS-np.array([0,0,4*(1-out(5.35,6.0,t))]),RS,back(5.35,5.95,t)*1.0,(-.25*(1-out(5.4,6.2,t)),.12*math.sin((t-5.4)*1.3),0))
reg(5.35,7.1,SM,upsm)
# monedas en primer plano (desenfocadas)
FG=[]
for a,b,sx,sy,d,sp in[(0,4.2,120,1800,7,.35),(0,7.1,990,1690,6.5,-.5),(4.2,7.1,40,1180,8,.5),(48.6,53,70,1640,7,.7),(23,26.5,1000,1700,8,.5)]:
    c=coin(None,.95); 
    def f(t,c=c,sx=sx,sy=sy,d=d,sp=sp,a=a):
        p,R,_,_=cam(t); F=fpx(VF); u=tw(t); v=np.array([(sx-W/2)/F,(H/2-(sy-60*(u-a)*sp))/F,-1])*d; setm(c,p+R@v,R,.95,(u*sp+1,u*.8*sp,0))
    reg(a,b,c,f)
# ---------- tarjetas de cifras
def flipcard(t0,tf,t1,tc,w=9.8,h=4.3): pass
Q=empty('Q'); cardA=card(9.8,4.1,Q); n1=text('0.00',2.45,WHT,cardA,(0,.55,.24),'Black',.07); l1=text('PESOS AL DÍA',.95,RED,cardA,(0,-1.25,.24),'ExtraBold',.05)
back_=empty('bk',cardA); back_.rotation_euler=(math.pi,0,0); n2=text('US$17.63',2.45,WHT,back_,(0,.5,.24),'Black',.07,fit=9.0); l2=text('POR EL DÍA COMPLETO',.72,RED,back_,(0,-1.3,.24),'ExtraBold',.05)
pA,RA=place(540,1215,26,11.5)
def upA(t):
    k=back(9.25,9.85,t)*(1-sm(16.0,16.4,t)); cnt(n1,348.12*out(9.55,10.95,t),lambda v:f'{v:.2f}'); cnt(n2,17.63*out(12.3,13.6,t),lambda v:f'US${v:.2f}')
    fl=math.pi*sm(11.75,12.45,t); setm(Q,pA+(place(540,1215,26,t)[0]-pA)*.85*sm(12.3,14.6,t),RA,k,(-fl+.05*math.sin(t*1.1),.09*math.sin(t*.8+1)+.5*(1-out(9.25,10,t)),0))
reg(9.25,16.4,Q,upA)
Q3=card(9.8,4.1); n3=text('US$18.40',2.45,WHT,Q3,(0,.55,.24),'Black',.07,fit=9.0); text('LA HORA',1.0,RED,Q3,(0,-1.25,.24),'ExtraBold',.05); p3,R3=place(540,1215,25,19.4)
def up3(t): cnt(n3,18.40*out(18.1,19.3,t),lambda v:f'US${v:.2f}'); setm(Q3,p3,R3,back(17.95,18.5,t)*(1-sm(21.2,21.5,t)),(.05*math.sin(t*1.1),.08*math.sin(t*.9)-.5*(1-out(17.95,18.7,t)),0))
reg(17.95,21.5,Q3,up3)
for i,(a,b,c,sx) in enumerate([('MÉXICO','1  DÍA','US$17.63',287),('WASHINGTON, D. C.','1  HORA','US$18.40',773)]):
    q=card(5.05,5.2); text(a,.62,GRY,q,(0,1.75,.24),'ExtraBold',.04,fit=4.55); text(b,1.3,WHT,q,(0,.5,.24),'Black',.06,fit=4.5); text(c,1.12,RED,q,(0,-1.25,.24),'Black',.06,fit=4.6); pp,RR=place(sx,1255,22,22.0)
    def fpair(t,q=q,pp=pp,RR=RR,i=i): k=out(21.3+i*.12,21.8+i*.12,t); setm(q,pp-np.array([0,0,5*(1-k)]),RR,max(.01,k),(.04*math.sin(t+i),(-1 if i else 1)*(.16+.9*(1-k)),0))
    reg(21.3+i*.12,22.95,q,fpair)
# ---------- ESCENA 4: columnas 2018 / 2027
def column(w,hmax,m1=RED,par=None):
    e=empty('colr',par); b=obj('cb',rbox(w,w,1,.14,.03,m1),None,e); cap=obj('cap',rbox(w+.14,w+.14,.16,.16,.04,WHT),None,e); base=obj('bs',rbox(w+.7,w+.7,.22,.2,.05,NAVY),None,e); return e,b,cap
def setcol(c,x,y,h,z0=0):
    e,b,cap=c; e.location=(x,y,z0); b.scale=(1,1,max(h,.01)); b.location=(0,0,h/2); cap.location=(0,0,h)
GH=2.2
for x,a,b,hh_,t0,v in[(-106,'2018','88.36 PESOS',GH,24.65,88.36),(-100,'2027','348.12 PESOS',GH*3.94,27.85,348.12)]:
    c=column(2.6,1,RED if x>-103 else mat('c18','5F7391',0,.4)); z0=float(Z[int((62-20)*16),int((x+126)*16)]); L=empty('lb',c[0]); q=card(5.3,2.35,L); ty=text(a,1.15,WHT,q,(0,.45,.24),'Black',.05); tv=text(b,.86,RED if x>-103 else WHT,q,(0,-.65,.24),'ExtraBold',.04,fit=4.9)
    def f4(t,c=c,x=x,hh_=hh_,t0=t0,v=v,L=L,tv=tv,z0=z0):
        g=out(t0,t0+1.35,t)*(1-sm(30.9,31.5,t)); setcol(c,x,20,hh_*g,z0*.5); cnt(tv,v*out(t0,t0+1.2,t),lambda q:f'{q:.2f} PESOS')
        L.matrix_local=Matrix.Translation((0,-6.6,1.5))@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Scale(max(1e-3,back(t0-.15,t0+.35,t)*(1-sm(30.6,31.0,t))),4)
    reg(t0-.15,31.5,c[0],f4)
# ---------- ESCENA 5: NO
NO=text('NO',8,RED,None,(0,0,0),'Black',.8); pn,Rn=place(540,1010,30,33.2)
reg(33.02,33.9,NO,lambda t: setm(NO,pn,Rn,(1+.9*(1-out(33.02,33.16,t)))*(1-sm(33.65,33.9,t)),(0,.15*math.sin((t-33)*2),0)))
# ---------- ESCENA 6: columnas por pais
for k in ORDER:
    (x,y),v,t0=COL[k]; c=column(1.9,1,RED); L=empty('lb',c[0]); q=card(5.0,2.35,L); text(NAME[k],.72,GRY,q,(0,.68,.24),'ExtraBold',.04,fit=4.4); tv=text(f'US${v}',1.45,WHT,q,(0,-.38,.24),'Black',.06,fit=4.6)
    top=v*KH
    def f6(t,c=c,x=x,y=y,v=v,t0=t0,L=L,tv=tv,top=top,k=k):
        ts={'MX':34.3,'CO':36.7,'CL':37.3,'UY':39.45,'PA':40.5,'CR':43.0}[k]; te={'MX':35.5,'CO':37.5,'CL':38.5,'UY':40.1,'PA':41.4,'CR':45.0}[k]
        g=out(t0,t0+.75,t) if k!='CR' else out(t0,t0+1.5,t)*.92+.08*out(43.9,44.8,t); setcol(c,x,y,top*out(t0,t0+.75,t),.05)
        cnt(tv,v*out(ts-.2,te-.3,t),lambda q:f'US${q:.0f}'); L.matrix_local=Matrix.Translation((0,-1.15,top-1.75))@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Rotation(.06*math.sin(t*1.2+x),4,'Y')@Matrix.Scale(max(1e-3,back(t0+.3,t0+.8,t)*(1-(sm(42.9,43.3,t) if k=='PA' else 0))),4)
    reg(t0,46.15,c[0],f6)
# ordenadas
for i,k in enumerate(ORDER):
    v=COL[k][1]; c=column(1.95,1,RED if k=='CR' else mat('cs','8E2230',0,.4) if k!='MX' else mat('csm','B02430',0,.4)); L=empty('lb',c[0]); x=SORT0[0]+(i-2.5)*2.35; L.matrix_local=Matrix.Translation((0,-.95,0))@Matrix.Rotation(math.pi/2,4,'X')
    q=text(f'US${v}',.8,WHT,L,(0,v*KH-.6,.15),'Black',.04,fit=1.82)
    nm=empty('nm',L); obj('np',rbox(2.26,.9,.2,.12,.03,NAVY),None,nm); nm.location=(0,.42,.55); text(NAME[k],.52,WHT,nm,(0,0,.13),'ExtraBold',.02,fit=2.06)
    def fs(t,c=c,x=x,v=v,i=i,q=q):
        t0=45.95+i*.09; hh=v*KH*(.25+.75*out(t0,t0+.6,t)); setcol(c,x,SORT0[1],hh,0); q.location=(0,hh-.6,.15)
    reg(46.15,48.6,c[0],fs)
# ---------- ESCENA 7: balanza
B7=empty('B7'); B7.location=(*SCALE0,.45)
for r,h,z,m in[(2.3,.35,.17,NAVY),(2.36,.12,.02,RED),(1.6,.3,.5,STL),(.22,7.6,4.3,SIL)]: obj('b',cyl(r,h,56,m,.05),None,B7).location=(0,0,z)
obj('ball',bm_mesh(lambda b:bmesh.ops.create_uvsphere(b,u_segments=32,v_segments=16,radius=.42),RED),None,B7).location=(0,0,8.35)
beam=empty('beam',B7); beam.location=(0,0,8.0); bb=obj('bm',cyl(.17,7.6,24,SIL,.03),None,beam,False); bb.rotation_euler=(0,math.pi/2,0)
hub=obj('hub',cyl(.55,.7,40,STL,.06),None,beam); hub.rotation_euler=(math.pi/2,0,0)
def pan():
    e=empty('pan',B7); n=40; prof=[(0,-.32),(1.0,-.28),(1.6,-.1),(1.85,.12),(1.92,.12),(1.62,-.18),(1.0,-.38),(0,-.42)]
    v=[(r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z) for r,z in prof for k in range(n)]; f=[(a*n+k,(a+1)*n+k,(a+1)*n+(k+1)%n,a*n+(k+1)%n) for a in range(len(prof)-1) for k in range(n)]
    f=[tuple(reversed(q)) for q in f]; me=mesh('pn',v,f,True); me.materials.append(SIL); obj('pn',me,None,e,False)
    for k in range(3):
        a=math.radians(90+120*k); A=Vector((1.88*math.cos(a),1.88*math.sin(a),.12)); T=Vector((0,0,3.9)); d=T-A; c=obj('ch',cyl(.035,d.length,8,SIL),None,e,False); c.location=(A+T)/2; c.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    obj('hk',torus(.16,.05,SIL,20,8),None,e,False).location=(0,0,3.95); return e
PL,PR=pan(),pan()
for i in range(15):
    st=i%5; c=coin(PL,.95); a=st*2*math.pi/5; c.location=((.86*math.cos(a)) if st else .0,(.86*math.sin(a)) if st else -.1,-.12+.14*(i//5)+(.06 if st else 0)); c.rotation_euler=(rng.uniform(-.1,.1),rng.uniform(-.1,.1),0)
for i in range(3): c=coin(PL,.95); c.location=(.1,-.05,.3+.13*i)
def sph(sx,sy,sz,m):
    me=bm_mesh(lambda b:bmesh.ops.create_uvsphere(b,u_segments=32,v_segments=20,radius=1),m); o=obj('sp',me,None,PR); o.scale=(sx,sy,sz); return o
BR=mat('pan1','B98352',0,.8); BR2=mat('pan2','E3BE8C',0,.8); APP=mat('apl','C2262B',0,.3); STEM=mat('stem','4A3426'); MILK=mat('milk','EDF2F8',0,.5)
o=sph(.95,.5,.45,BR); o.location=(-.35,.55,.42); o.rotation_euler=(0,0,.25)
for q in(-.45,-.05,.35): c=sph(.07,.36,.1,BR2); c.location=(-.35+q*.97,.55+q*.25,.80); c.rotation_euler=(0,0,-.5)
o=sph(.42,.42,.39,APP); o.location=(-1.0,-.55,.3); o=obj('st',cyl(.03,.28,8,STEM),None,PR); o.location=(-1.0,-.55,.75); o=sph(.38,.38,.36,APP); o.location=(-.25,-.85,.22)
o=obj('mk',rbox(.7,1.15,.7,.05,.02,MILK),None,PR); o.rotation_euler=(math.pi/2,0,.2); o.location=(.72,.62,.72); o=obj('mk2',rbox(.74,.3,.74,.05,.02,RED),None,PR); o.rotation_euler=(math.pi/2,0,.2); o.location=(.72,.62,.72)
KY=empty('key',PR); KY.location=(.75,-.85,1.15); KY.rotation_euler=(math.radians(78),math.radians(-28),0); KY.scale=(1.15,)*3
obj('kr',torus(.42,.12,SIL,40,12),None,KY).location=(0,.75,0); o=obj('ks',cyl(.1,1.35,20,SIL,.02),None,KY); o.rotation_euler=(math.pi/2,0,0); o.location=(0,-.3,0)
for yy,l in((-.62,.36),(-.85,.46)): obj('kt',rbox(l,.14,.13,.03,.02,SIL),None,KY).location=(l/2,yy,0)
LB=[]
for w_,sz,ts in(('RENTA',.0,51.1),('COMIDA',-1.55,51.65)):
    q=card(3.7,1.25,B7,.28); text(w_,.9,WHT,q,(0,0,.2),'Black',.05); LB.append((q,ts,sz))
def up7(t):
    a=math.radians(9)*math.sin((t-48.2)*2.1)*(1-.25*sm(49,52,t))+math.radians(2.5)*math.sin(t*4.3); beam.rotation_euler=(0,a,0)
    for e,sd in((PL,-1),(PR,1)):
        e.location=(sd*3.7*math.cos(a),0,8.0-sd*3.7*math.sin(a)-4.12); e.rotation_euler=(.03*math.sin(t*2.7+sd),.05*math.sin(t*3.1+sd),0)
    k=1-sm(52.7,53.4,t); B7.scale=(max(.01,k),)*3
    for q,ts,z in LB: q.matrix_local=Matrix.Translation((3.55,-2.3,2.55+z*.9))@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Scale(max(1e-3,back(ts,ts+.4,t)),4)
reg(48.6,53.4,B7,up7)
def nosh(o):
    o.display.show_shadows=False
    for c in o.children: nosh(c)
nosh(B7)
for q,_,_ in LB: nosh(q)
for body,a,b,sz in((('¿DÓNDE RINDE','MÁS?'),53.45,55.6,4.6),(('¿Y DÓNDE ES','UNA BURLA?'),55.66,57.6,4.6),(('ESCRIBE TU PAÍS','Y CUÁNTO SE GANA'),57.7,60.1,3.9)):
    e=empty('fin'); text(body[0],sz,WHT,e,(0,sz*.56,0),'Black',.3); text(body[1],sz,RED if a!=57.7 else WHT,e,(0,-sz*.56,0),'Black',.3)
    def fe(t,e=e,a=a,b=b):
        p,R,_,_=cam(t); F=fpx(VF); d=62; v=np.array([0,(H/2-545)/F,-1])*d; setm(e,p+R@v,R,back(a,a+.45,t)*(1-sm(b-.2,b,t))*.98,(.35*(1-out(a,a+.6,t))-.06,.10*math.sin((t-a)*1.4),0))
    reg(a,b,e,fe)
# ---------- banderas: malla 64x44 con ondas viajeras
NU,NV=64,44; FO={}
uu,vv=np.meshgrid(np.linspace(0,1,NU+1),np.linspace(0,1,NV+1))
ff=[(j*(NU+1)+i,j*(NU+1)+i+1,(j+1)*(NU+1)+i+1,(j+1)*(NU+1)+i) for j in range(NV) for i in range(NU)]
for i,k in enumerate(ASP):
    d=mesh('fl',np.stack([uu,uu*0,vv],-1).reshape(-1,3),ff,True); uv=np.stack([uu,vv],-1).reshape(-1,2)[np.array(ff).ravel()].astype(np.float32); d.uv_layers.new(name='u').data.foreach_set('uv',uv.ravel()); d.materials.append(imgmat('f'+k,f'/tmp/work/flags/{k}.png'))
    o=obj('F_'+k,d,shadow=False); pole=obj('pole',cyl(.5,1,20,SIL),None,None,False); tip=obj('tip',bm_mesh(lambda b:bmesh.ops.create_uvsphere(b,u_segments=20,v_segments=12,radius=1),SIL),None,None,False); FO[k]=(o,pole,tip,i)
def upflags(t):
    act={f[0]:f for f in flags(t)}
    for k,(o,pole,tip,i) in FO.items():
        v=k in act and act[k][2]>.05
        for q in(o,pole,tip): q.hide_render=not v
        if not v: continue
        _,(x,y,z),ph,w,p=act[k]; h=w*ASP[k]; r=.011*w+.02; pole.location=(x,y,z+ph/2); pole.scale=(2*r,2*r,ph); tip.location=(x,y,z+ph); tip.scale=(r*1.9,)*3
        o.hide_render=p<=.02
        T=t*(1.0+.07*((i*3)%5-2))*1.25+i*1.7; env=uu**.75
        d=env*(.075*np.sin(2*np.pi*(1.25*uu-.95*T)+.7*vv)+.035*np.sin(2*np.pi*(2.3*uu-1.5*T)+1.9*vv+1)+.016*np.sin(2*np.pi*(3.7*uu-2.2*T)-2.6*vv))
        fold=(1-p); d=d*(.45+.55*p)+fold*.10*np.sin(2*np.pi*(5*uu-T))*uu**.3
        X=x+r+w*(uu*(.10+.875*p))+w*.012*env*np.sin(2*np.pi*(1.25*uu-.95*T)+1); Y=y+w*d
        Zz=z+ph-.12*w*.3-h+h*vv-w*(.035*uu**1.5+.22*fold*uu)*1.0+w*.012*env*np.sin(2*np.pi*(uu-.8*T)+2*vv)
        o.data.vertices.foreach_set('co',np.stack([X,Y,Zz],-1).astype(np.float32).ravel()); o.data.update()
def setframe(t):
    for a,b,root,fn in U:
        v=a<=t<b; show(root,v)
        if v: fn(t)
    upflags(t); p,R,fov,d=cam(t); setm(co,p,R); co.data.angle_y=fov
if __name__=='__main__':
    fr=eval(sys.argv[sys.argv.index('--')+1]); outd=sys.argv[sys.argv.index('--')+2]; os.makedirs(outd,exist_ok=True)
    for f in fr:
        fn=f'{outd}/{f:05d}.exr'
        if os.path.exists(fn): continue
        t0=time.time(); setframe(f/FPS); s.render.filepath='/dev/shm/r.exr'; bpy.ops.render.render(write_still=True); os.replace('/dev/shm/r.exr',fn) if os.stat('/dev/shm').st_dev==os.stat(outd).st_dev else __import__('shutil').move('/dev/shm/r.exr',fn); print(f'F {f} {time.time()-t0:.2f}',flush=True)
