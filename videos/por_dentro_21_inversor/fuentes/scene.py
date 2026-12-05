import bpy, bmesh, math, sys, json, os, time
from mathutils import Vector, Matrix, Euler
DIR=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,DIR)
from timeline import *

LINEAR=bool(int(os.environ.get("LINEAR","0")))
def s2l(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def col(h,a=1.0, _l=False):
    h=h.lstrip("#"); f=(s2l if LINEAR else (lambda x:x)); return (f(int(h[0:2],16)/255),f(int(h[2:4],16)/255),f(int(h[4:6],16)/255),a)
def mixc(a,b,k): return tuple(a[i]*(1-k)+b[i]*k for i in range(4))

# ---------- escena ----------
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.render.image_settings.compression=15
sc.display.render_aa='8'
sc.render.dither_intensity=0.0
sh=sc.display.shading
sh.light='STUDIO'; sh.studio_light='paint.sl'; sh.color_type='OBJECT'
sh.show_cavity=True; sh.cavity_type='WORLD'; sh.cavity_ridge_factor=0.6; sh.cavity_valley_factor=0.8
sh.show_object_outline=True; sh.object_outline_color=(0,0,0)
sh.show_shadows=True; sh.shadow_intensity=0.35
sc.display.light_direction=(0.35,-0.45,0.82)
sc.display.shadow_shift=0.1
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
sc.view_settings.exposure=0; sc.view_settings.gamma=1

coll=sc.collection
def link(ob): coll.objects.link(ob); return ob
def mk(name,bm,color,parent=None,bevel=None,smooth=True,seg=3):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob=link(bpy.data.objects.new(name,me))
    for p in me.polygons: p.use_smooth=smooth
    if bevel:
        m=ob.modifiers.new('bv','BEVEL'); m.width=bevel; m.segments=seg
        m.limit_method='ANGLE'; m.harden_normals=True
    ob.color=col(color) if isinstance(color,str) else color
    if parent: ob.parent=parent
    return ob
def box(name,size,loc,color,parent=None,bevel=0.03,rot=(0,0,0)):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.0)
    bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    bv=min(bevel,min(size)*0.4) if bevel else None
    ob=mk(name,bm,color,parent,bevel=bv,smooth=bool(bv))
    ob.location=loc; ob.rotation_euler=rot; return ob
def cyl(name,r,h,loc,color,parent=None,rot=(0,0,0),seg=32,r2=None,bevel=0.015):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=seg,radius1=r,radius2=(r if r2 is None else r2),depth=h)
    bv=min(bevel,r*0.4,h*0.4) if bevel else None
    ob=mk(name,bm,color,parent,bevel=bv,smooth=True)
    ob.location=loc; ob.rotation_euler=rot; return ob
def sph(name,r,loc,color,parent=None,scale=(1,1,1)):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=16,radius=r)
    ob=mk(name,bm,color,parent,smooth=True); ob.location=loc; ob.scale=scale; return ob
def torus(name,R,r,loc,color,parent=None,rot=(0,0,0),nu=36,nv=12):
    bm=bmesh.new(); vs=[]
    for i in range(nu):
        a=2*math.pi*i/nu; row=[]
        for j in range(nv):
            b=2*math.pi*j/nv
            row.append(bm.verts.new(((R+r*math.cos(b))*math.cos(a),(R+r*math.cos(b))*math.sin(a),r*math.sin(b))))
        vs.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vs[i][j],vs[(i+1)%nu][j],vs[(i+1)%nu][(j+1)%nv],vs[i][(j+1)%nv]))
    ob=mk(name,bm,color,parent,smooth=True); ob.location=loc; ob.rotation_euler=rot; return ob
def prism(name,w,d,h,loc,color,parent=None):
    bm=bmesh.new()
    v=[bm.verts.new(p) for p in [(-w/2,-d/2,0),(w/2,-d/2,0),(0,-d/2,h),(-w/2,d/2,0),(w/2,d/2,0),(0,d/2,h)]]
    for f in [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]: bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    ob=mk(name,bm,color,parent,bevel=0.03,smooth=True); ob.location=loc; return ob
def empty(name,loc,parent=None):
    e=link(bpy.data.objects.new(name,None)); e.location=loc
    if parent: e.parent=parent
    return e
def cable(name,pts,r,color,parent=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=4
    sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts): sp.points[i].co=(p[0],p[1],p[2],1)
    sp.order_u=min(4,len(pts)); sp.use_endpoint_u=True; sp.resolution_u=16
    ob=link(bpy.data.objects.new(name,cu)); ob.color=col(color)
    if parent: ob.parent=parent
    return ob

ANCH={}
def anchor(name,loc,parent=None):
    e=empty("A_"+name,loc,parent); ANCH[name]=e; return e

# ================= LAB =================
C=dict(cover="#EEF2F8",chassis="#AFC0D8",charger="#4C8DFF",relay="#FFC93C",relaybase="#3A4456",
       board="#2FBF71",trans="#2A2F3A",tab="#C9D1DC",core="#8E9AAF",coilA="#FFC93C",coilB="#35D6F5",
       fanf="#EEF2F8",fanb="#FF7A6B",floor="#E3C493",wall="#9CCFBF",batt="#F3F5F9",battop="#39465C",
       bar="#FFC93C",dark="#1B2433",pole="#B07A45",lampoff="#5B6575",lampon="#FFE58A")

lab=empty("LAB",(0,0,0))
box("floor",(8.4,5.0,0.25),(1.2,0.4,-0.125),C['floor'],lab,bevel=0.08)
box("wall",(8.4,0.2,3.3),(1.2,3.0,1.65),C['wall'],lab,bevel=0.05)
box("baseboard",(8.4,0.06,0.15),(1.2,2.88,0.075),"#7F9CC4",lab,bevel=0.02)
# ventana decorativa (noche)
box("win_fr",(1.3,0.08,1.0),(4.3,2.88,2.2),"#EEF2F8",lab,bevel=0.03)
box("win_gl",(1.1,0.06,0.8),(4.3,2.85,2.2),"#24365A",lab,bevel=0.0)
box("win_bar",(0.05,0.03,0.8),(4.3,2.81,2.2),"#EEF2F8",lab,bevel=0.0)
# enchufe
box("outlet",(0.32,0.05,0.42),(3.0,2.86,0.7),"#FFFFFF",lab,bevel=0.02)
for dz in (0.08,-0.08):
    box("hole",(0.06,0.02,0.035),(2.96+0.0,2.83,0.7+dz),"#39465C",lab,bevel=0)
    box("hole",(0.06,0.02,0.035),(3.04,2.83,0.7+dz),"#39465C",lab,bevel=0)
anchor("outlet",(3.0,2.8,0.7),lab)
# tele
tv=empty("TV",(3.35,1.3,0),lab)
box("tvstand",(1.3,0.5,0.5),(0,0,0.25),"#C98B5B",tv,bevel=0.04)
box("tvneck",(0.12,0.1,0.25),(0,0,0.62),C['trans'],tv,bevel=0.02)
box("tvframe",(1.35,0.1,0.82),(0,0,1.15),C['trans'],tv,bevel=0.04)
box("tvscreen",(1.2,0.02,0.68),(0,-0.055,1.15),"#7FD3FF",tv,bevel=0.0)
cyl("tvsun",0.11,0.01,(0.35,-0.07,1.32),"#FFE066",tv,rot=(math.pi/2,0,0),bevel=0)
box("tvhill",(1.18,0.012,0.2),(0,-0.07,0.9),"#57CC99",tv,bevel=0)
sph("tvhill2",0.35,(-0.25,-0.07,0.9),"#57CC99",tv,scale=(1,0.03,0.6))
anchor("tv",(0,-0.1,1.15),tv)
# abanico de pie
pf=empty("PFAN",(4.55,0.6,0),lab)
cyl("pfbase",0.3,0.06,(0,0,0.03),"#EEF2F8",pf)
cyl("pfpole",0.04,1.1,(0,0,0.6),"#EEF2F8",pf,bevel=0.01)
pfh=empty("pfhead",(0,0,1.2),pf)
torus("pfring",0.38,0.025,(0,-0.05,0),"#EEF2F8",pfh,rot=(math.pi/2,0,0))
pfr=empty("pfrot",(0,-0.06,0),pfh)
cyl("pfhub",0.07,0.1,(0,0,0),"#FFC93C",pfr,rot=(math.pi/2,0,0))
for i in range(4):
    a=i*math.pi/2; e=empty("pfb%d"%i,(0,0,0),pfr); e.rotation_euler=(0,a,0)
    box("pfblade",(0.3,0.02,0.12),(0.2,0,0),"#4CC9F0",e,bevel=0.01,rot=(0.3,0,0))
# lampara de pie
lp=empty("LAMP",(4.55,2.0,0),lab)
cyl("lpbase",0.22,0.05,(0,0,0.025),"#39465C",lp)
cyl("lppole",0.03,1.6,(0,0,0.85),"#39465C",lp,bevel=0.01)
lampshade=cyl("lpshade",0.32,0.35,(0,0,1.75),C['lampon'],lp,r2=0.2)
anchor("lamp",(0,0,1.65),lp)
# poste
pole=empty("POLE",(-4.6,0.4,0),lab)
cyl("pbase",0.7,0.25,(0,0,-0.125),"#6CC08B",pole,bevel=0.06)
cyl("ppole",0.1,5.0,(0,0,2.5),C['pole'],pole,bevel=0.02)
box("parm",(1.2,0.1,0.1),(0,0,4.55),C['pole'],pole,bevel=0.02)
for dx in (-0.45,0.45): cyl("pins",0.05,0.15,(dx,0,4.68),"#EEF2F8",pole)
box("plarm",(0.08,0.8,0.08),(0,-0.4,4.95),"#5B6575",pole,bevel=0.02)
cyl("plhead",0.26,0.12,(0,-0.8,4.9),"#5B6575",pole,r2=0.12)
polebulb=sph("pbulb",0.14,(0,-0.8,4.8),C['lampon'],pole)
anchor("pole_lamp",(0,-0.8,4.78),pole)
anchor("pole_top",(0.45,0,4.75),pole)
cable("wire1",[(-4.15,0.4,4.75),(-3.6,0.4,3.0),(-3.0,0.4,1.0),(-2.5,0.4,0.55),(-2.06,0.4,0.55)],0.035,"#2A2F3A",lab)
anchor("wire_mid",(-3.45,0.4,2.6),lab)
anchor("wire_low",(-2.6,0.4,0.62),lab)
anchor("inv_in",(-2.05,0.4,0.55),lab)

# ---- inversor ----
INV=empty("INV",(-1.0,0.4,0),lab)
INV_ROOT_Z=0.0
box("ch_bottom",(2.0,1.0,0.08),(0,0,0.04),C['chassis'],INV,bevel=0.03)
box("ch_back",(2.0,0.08,1.4),(0,0.46,0.7),C['chassis'],INV,bevel=0.03)
cyl("ch_plug",0.07,0.12,(-1.02,0,0.55),"#39465C",INV,rot=(0,math.pi/2,0))
cyl("ch_out",0.07,0.12,(1.02,0,0.55),"#39465C",INV,rot=(0,math.pi/2,0))
anchor("inv_out",(1.05,0,0.55),INV)
PARTS={}
def part(name,asm,exp,exp_rot=(0,0,0)):
    p=empty("P_"+name,asm,INV); PARTS[name]=dict(obj=p,asm=Vector(asm),exp=Vector(exp),rot=Vector(exp_rot)); return p
# tapa
pc=part("cover",(0,0,0.72),(0,0.35,4.35),(0.25,0,0))
box("cv_top",(2.06,1.06,0.08),(0,0,0.72),C['cover'],pc,bevel=0.035)
box("cv_front",(2.06,0.08,1.44),(0,-0.5,0),C['cover'],pc,bevel=0.035)
box("cv_l",(0.08,1.06,1.44),(-1.0,0,0),C['cover'],pc,bevel=0.03)
box("cv_r",(0.08,1.06,1.44),(1.0,0,0),C['cover'],pc,bevel=0.03)
box("cv_stripe",(2.0,0.02,0.09),(0,-0.545,-0.55),"#FFC93C",pc,bevel=0.0)
box("cv_disp",(0.62,0.02,0.3),(-0.45,-0.545,0.3),C['dark'],pc,bevel=0.0)
box("cv_disp2",(0.5,0.01,0.06),(-0.45,-0.556,0.33),"#35D6F5",pc,bevel=0.0)
sph("cv_led",0.045,(0.0,-0.55,0.35),"#57E389",pc)
for i in range(5): box("cv_vent",(0.5,0.02,0.04),(0.5,-0.545,0.42-0.11*i),"#7F8BA0",pc,bevel=0.0)
anchor("cover",(0.7,-0.5,0.5),pc)
# cargador
pch=part("charger",(-0.55,0.05,0.42),(-1.25,-0.25,1.95),(0,0,0.35))
box("chg_body",(0.62,0.6,0.5),(0,0,0),C['charger'],pch,bevel=0.05)
for i in range(6): box("chg_fin",(0.04,0.5,0.16),(-0.22+0.088*i,0,0.32),"#C9D1DC",pch,bevel=0.01)
torus("chg_coil",0.1,0.035,(0.0,-0.31,0.0),"#FFC93C",pch,rot=(math.pi/2,0,0))
anchor("charger",(0,-0.3,0),pch)
# rele
prl=part("relay",(0.05,0.1,1.0),(0.0,-0.3,3.05),(0,0,0))
prl.scale=(1.5,1.5,1.5)
box("rl_base",(0.55,0.36,0.08),(0,0,0),C['relaybase'],prl,bevel=0.02)
cyl("rl_coil",0.1,0.26,(-0.14,0,0.17),C['relay'],prl,bevel=0.02)
cyl("rl_core",0.05,0.04,(-0.14,0,0.31),"#C9D1DC",prl)
box("rl_post",(0.06,0.1,0.34),(-0.0,0,0.17),C['relaybase'],prl,bevel=0.01)
lever=empty("rl_pivot",(0.0,0,0.32),prl)
box("rl_arm",(0.36,0.08,0.035),(0.17,0,0),"#FFD84D",lever,bevel=0.01)
sph("rl_tip",0.035,(0.34,0,0),"#FFFFFF",lever)
box("rl_cA",(0.06,0.1,0.06),(0.34,0,0.42-0.32+0.32),"#35D6F5",prl,bevel=0.01)  # calle (arriba)
box("rl_cA_post",(0.04,0.06,0.42),(0.40,0,0.21),"#35D6F5",prl,bevel=0.01)
box("rl_cB",(0.06,0.1,0.06),(0.34,0,0.22),"#FFC93C",prl,bevel=0.01)   # bateria (abajo)
box("rl_cB_post",(0.04,0.06,0.2),(0.30,0,0.1),"#FFC93C",prl,bevel=0.01)
anchor("relay",(0.0,-0.2,0.2),prl)
anchor("relay_tip",(0.34,0,0.32),prl)
# placa
pbd=part("board",(0.1,0.0,0.12),(0.0,-0.35,1.95),(math.radians(78),0,0))
box("bd_pcb",(1.0,0.66,0.04),(0,0,0),C['board'],pbd,bevel=0.015)
TGLOW=[]
for i in range(6):
    x=-0.38+0.152*i
    box("tr_body",(0.11,0.06,0.15),(x,0.12,0.095),C['trans'],pbd,bevel=0.01)
    box("tr_tab",(0.11,0.015,0.13),(x,0.165,0.2),C['tab'],pbd,bevel=0.005)
    g=box("tr_glow",(0.06,0.065,0.04),(x,0.12,0.18),C['dark'],pbd,bevel=0.008); TGLOW.append(g)
    anchor("tr%d"%i,(x,0.12,0.19),pbd)
    for k in (-0.03,0,0.03): box("tr_leg",(0.012,0.012,0.06),(x+k,0.12,0.03),C['tab'],pbd,bevel=0)
for i in range(3): cyl("bd_cap",0.06,0.16,(-0.3+0.3*i,-0.15,0.1),"#4C8DFF",pbd)
for i in range(4): box("bd_res",(0.12,0.04,0.04),(-0.36+0.24*i,-0.02,0.04),"#F4A261",pbd,bevel=0.01)
anchor("board",(0,0,0.15),pbd)
# transformador
pxf=part("xfmr",(0.58,0.0,0.33),(1.25,-0.25,1.95),(0,0,-0.35))
pxf.scale=(1.25,1.25,1.25)
for dx in (-0.2,0.2): box("xf_leg",(0.1,0.12,0.5),(dx,0,0),C['core'],pxf,bevel=0.01)
for dz in (-0.3,0.3): box("xf_yoke",(0.52,0.12,0.1),(0,0,dz),C['core'],pxf,bevel=0.01)
for i in range(5): torus("xf_cA",0.095,0.028,(-0.2,0,-0.2+0.1*i),C['coilA'],pxf,nu=28,nv=10)
for i in range(9): torus("xf_cB",0.095,0.02,(0.2,0,-0.21+0.0525*i),C['coilB'],pxf,nu=28,nv=10)
anchor("xfmr_in",(-0.2,-0.13,0),pxf)
anchor("xfmr_out",(0.2,-0.13,0),pxf)
anchor("xfmr",(0,-0.1,0.0),pxf)
# ventilador
pfn=part("fan",(0.62,0.38,0.95),(1.15,0.3,3.1),(0,0,0))
for (sx,sz,x,z) in [(0.46,0.06,0,0.2),(0.46,0.06,0,-0.2),(0.06,0.46,0.2,0),(0.06,0.46,-0.2,0)]:
    box("fn_fr",(sx,0.08,sz),(x,0,z),C['fanf'],pfn,bevel=0.015)
fanrot=empty("fan_rot",(0,-0.02,0),pfn)
cyl("fn_hub",0.06,0.08,(0,0,0),"#FFC93C",fanrot,rot=(math.pi/2,0,0))
for i in range(5):
    e=empty("fnb",(0,0,0),fanrot); e.rotation_euler=(0,i*2*math.pi/5,0)
    box("fn_blade",(0.15,0.015,0.07),(0.1,0,0),C['fanb'],e,bevel=0.005,rot=(0.35,0,0))
anchor("fan",(0,-0.1,0),pfn)
# cables
pcb=part("cables",(-0.15,0.0,0.55),(-1.2,-0.15,3.15),(0,0,0.2))
cable("cb1",[(-0.4,0,0),(-0.15,0,0.15),(0.1,0,-0.1),(0.4,0,0.05)],0.03,"#F4F4F4",pcb)
cable("cb2",[(-0.4,0.08,-0.08),(-0.1,0.08,0.05),(0.15,0.08,-0.18),(0.4,0.08,-0.05)],0.03,"#4C8DFF",pcb)
for x in (-0.42,0.42):
    for y in (0,0.08): box("cb_end",(0.06,0.06,0.06),(x,y,(0 if y==0 else -0.08) if x<0 else (0.05 if y==0 else -0.05)),"#FFC93C",pcb,bevel=0.01)
anchor("cables",(0,0,0),pcb)
# cables piso
cable("wire_out",[(0.06,0.4,0.55),(0.5,0.4,0.05),(2.4,1.0,0.03),(2.9,2.6,0.05),(3.0,2.78,0.55)],0.03,"#2A2F3A",lab)
# ---- baterias ----
BATS=[]; BATFRONT=[]; BATBAR=[]
for bi,bx in enumerate((0.85,1.6)):
    b=empty("BAT%d"%bi,(bx,0.35,0),lab); BATS.append(b)
    box("bt_back",(0.62,0.06,0.85),(0,0.25,0.425),C['batt'],b,bevel=0.02)
    box("bt_l",(0.06,0.56,0.85),(-0.28,0,0.425),C['batt'],b,bevel=0.02)
    box("bt_r",(0.06,0.56,0.85),(0.28,0,0.425),C['batt'],b,bevel=0.02)
    box("bt_bot",(0.62,0.56,0.06),(0,0,0.03),C['batt'],b,bevel=0.02)
    box("bt_in",(0.5,0.02,0.72),(0,0.21,0.43),C['dark'],b,bevel=0)
    box("bt_top",(0.66,0.6,0.1),(0,0,0.9),C['battop'],b,bevel=0.03)
    cyl("bt_tp",0.05,0.1,(-0.16,0,1.0),"#FF5A5A",b)
    cyl("bt_tn",0.05,0.1,(0.16,0,1.0),"#C9D1DC",b)
    bar=box("bt_bar",(0.46,0.36,1.0),(0,0.0,0.07),C['bar'],b,bevel=0.0); BATBAR.append(bar)
    fr=empty("bt_front",(0,-0.28,0.425),b)
    box("bt_frontp",(0.62,0.05,0.85),(0,0,0),C['batt'],fr,bevel=0.02)
    box("bt_frontl",(0.4,0.01,0.08),(0,-0.03,0.2),"#FFC93C",fr,bevel=0)
    BATFRONT.append(fr)
    anchor("bat%d"%bi,(0,-0.1,0.55),b)
    anchor("battop%d"%bi,(0,0,1.05),b)
cable("wire_bat",[(-0.3,0.35,0.3),(0.0,0.0,0.03),(0.6,0.0,0.03),(0.85,0.1,0.3)],0.025,"#2A2F3A",lab)

# ================= BARRIO =================
BX=SET_CENTER['barrio'][0]
bar0=empty("BARRIO",(BX,0,0))
box("ground",(17,17,0.3),(0,0,-0.15),"#6CC08B",bar0,bevel=0.12)
box("road1",(17,1.6,0.02),(0,-2.2,0.01),"#4A5872",bar0,bevel=0)
box("road2",(1.6,17,0.02),(-2.4,0,0.01),"#4A5872",bar0,bevel=0)
box("road3",(1.6,17,0.02),(2.4,0,0.01),"#4A5872",bar0,bevel=0)
for i in range(-7,8,2):
    box("dash",(0.5,0.12,0.01),(i*1.0+0.2,-2.2,0.025),"#F4F4F4",bar0,bevel=0)
HOUSES=[]  # (window objects list, glow anchor names)
hcols=["#F7A072","#8ED1C6","#F6D365","#C3A6FF","#FF9AA2","#A0E7A0","#F7A072","#8ED1C6","#C3A6FF","#F6D365"]
rcols=["#E2574C","#5B6BBF","#E2574C","#3D8B7D","#5B6BBF","#E2574C","#3D8B7D","#5B6BBF","#E2574C","#3D8B7D"]
hpos=[(-5.6,1.0),(0.0,1.2),(5.6,1.0),(-5.6,5.6),(0.0,5.8),(5.6,5.6),(-5.6,-5.4),(5.6,-5.4)]
WIN_ON=col("#FFE08A"); WIN_OFF=col("#26324A")
for hi,(hx,hy) in enumerate(hpos):
    w=2.4+0.3*(hi%3); d=2.2; hh=1.7+0.35*(hi%2)
    h=empty("H%d"%hi,(hx,hy,0),bar0)
    box("hb",(w,d,hh),(0,0,hh/2),hcols[hi],h,bevel=0.06)
    pr=prism("hr",w+0.3,d+0.3,1.0,(0,0,hh),rcols[hi],h); pr.rotation_euler=(0,0,math.pi/2) if False else (0,0,0)
    wins=[]
    for k,wx in enumerate((-w*0.25,w*0.25)):
        wo=box("hw",(0.5,0.05,0.5),(wx,-d/2-0.01,hh*0.55),WIN_ON,h,bevel=0.0); wins.append(wo)
        anchor("win%d_%d"%(hi,k),(wx,-d/2-0.05,hh*0.55),h)
    box("hd",(0.4,0.05,0.8),(0,-d/2-0.01,0.4),"#8B5A3C",h,bevel=0.0)
    HOUSES.append(wins)
# arboles
for (tx,ty) in [(-3.6,-6.8),(3.6,-6.8),(-7.4,-1.0),(7.4,-1.0),(-3.4,3.0),(3.4,3.0),(-7.4,7.4),(7.4,7.4)]:
    t=empty("tree",(tx,ty,0),bar0)
    cyl("trunk",0.12,0.6,(0,0,0.3),"#8B5A3C",t)
    sph("crown",0.6,(0,0,1.0),"#3DAA6A",t)
# farolas
STREETL=[]
for si,(sx,sy) in enumerate([(-3.4,-3.2),(3.4,-3.2),(-3.4,1.0),(3.4,1.0)]):
    s=empty("SL%d"%si,(sx,sy,0),bar0)
    cyl("slp",0.06,2.4,(0,0,1.2),"#5B6575",s,bevel=0.01)
    b=sph("slb",0.16,(0,0,2.45),WIN_ON,s); STREETL.append(b)
    anchor("sl%d"%si,(0,0,2.45),s)
# casa heroe (hueca con ventana)
hero=empty("HERO",(0,-5.6,0),bar0)
HW,HD,HH=3.0,2.6,2.4; t=0.14
hc="#FFB4A2"
box("hw_back",(HW,t,HH),(0,HD/2,HH/2),hc,hero,bevel=0.04)
box("hw_l",(t,HD,HH),(-HW/2,0,HH/2),hc,hero,bevel=0.04)
box("hw_r",(t,HD,HH),(HW/2,0,HH/2),hc,hero,bevel=0.04)
box("hw_floor",(HW,HD,0.1),(0,0,0.05),"#E3C493",hero,bevel=0.02)
box("hw_ceil",(HW,HD,0.12),(0,0,HH),hc,hero,bevel=0.04)
prism("hw_roof",HW+0.35,HD+0.35,1.1,(0,0,HH+0.06),"#E2574C",hero)
# pared frontal con hueco (x -0.75..0.75, z 0.75..1.85)
fy=-HD/2
box("hf_l",(0.75,t,HH),(-1.125,fy,HH/2),hc,hero,bevel=0.03)
box("hf_r",(0.75,t,HH),(1.125,fy,HH/2),hc,hero,bevel=0.03)
box("hf_b",(1.5,t,0.75),(0,fy,0.375),hc,hero,bevel=0.03)
box("hf_t",(1.5,t,0.55),(0,fy,2.125),hc,hero,bevel=0.03)
box("hf_sill",(1.7,0.3,0.08),(0,fy-0.08,0.75),"#FFFFFF",hero,bevel=0.02)
box("hf_door",(0.5,0.05,1.0),(1.0,fy-0.08,0.5),"#8B5A3C",hero,bevel=0.0)
# interior iluminado
box("hi_back",(HW-0.3,0.02,HH-0.2),(0,HD/2-0.09,HH/2),"#FFE7A8",hero,bevel=0)
box("hi_l",(0.02,HD-0.3,HH-0.2),(-HW/2+0.09,0,HH/2),"#FFD98A",hero,bevel=0)
box("hi_r",(0.02,HD-0.3,HH-0.2),(HW/2-0.09,0,HH/2),"#FFD98A",hero,bevel=0)
box("hi_ceil",(HW-0.3,HD-0.3,0.02),(0,0,HH-0.08),"#FFF1C9",hero,bevel=0)
cyl("hfan_rod",0.025,0.3,(0,0.1,HH-0.2),"#5B6575",hero,bevel=0)
hfan=empty("hfan_rot",(0,0.1,HH-0.38),hero)
cyl("hfan_hub",0.12,0.1,(0,0,0),"#FFC93C",hfan)
for i in range(4):
    e=empty("hfb",(0,0,0),hfan); e.rotation_euler=(0,0,i*math.pi/2)
    box("hfan_blade",(0.62,0.16,0.025),(0.38,0,0),"#FFFFFF",e,bevel=0.01,rot=(0.12,0,0))
box("hi_sofa",(1.2,0.5,0.45),(-0.5,0.6,0.32),"#4C8DFF",hero,bevel=0.08)
sph("hi_lamp",0.12,(0,0.1,HH-0.55),"#FFF6D0",hero)
anchor("hero_win",(0,fy,1.3),hero)
anchor("hero_in",(0,0.3,1.5),hero)

# ================= ESCENARIO =================
SX=SET_CENTER['stage'][0]
st=empty("STAGE",(SX,0,0))
cyl("st_disc",4.3,0.3,(0,0,-0.15),"#C9D6E8",st,bevel=0.08,seg=64)
cyl("st_disc2",4.45,0.12,(0,0,-0.33),"#FFC93C",st,bevel=0.04,seg=64)
BB=empty("BIGBAT",(0,1.4,0),st); BB.scale=(2.3,2.3,2.3)
box("bb_back",(0.62,0.06,0.85),(0,0.25,0.425),C['batt'],BB,bevel=0.02)
box("bb_l",(0.06,0.56,0.85),(-0.28,0,0.425),C['batt'],BB,bevel=0.02)
box("bb_r",(0.06,0.56,0.85),(0.28,0,0.425),C['batt'],BB,bevel=0.02)
box("bb_bot",(0.62,0.56,0.06),(0,0,0.03),C['batt'],BB,bevel=0.02)
box("bb_in",(0.5,0.02,0.72),(0,0.21,0.43),C['dark'],BB,bevel=0)
box("bb_top",(0.66,0.6,0.1),(0,0,0.9),C['battop'],BB,bevel=0.03)
cyl("bb_tp",0.05,0.1,(-0.16,0,1.0),"#FF5A5A",BB)
cyl("bb_tn",0.05,0.1,(0.16,0,1.0),"#C9D1DC",BB)
BIGBAR=box("bb_bar",(0.46,0.36,1.0),(0,0,0.07),C['bar'],BB,bevel=0)
anchor("bigbat",(0.0,-0.3,1.1),BB)
anchor("bigbat_side",(0.32,-0.3,0.45),BB)
ITEMS=[]
def item(name,x):
    e=empty("IT_"+name,(x,-1.7,0),st); ITEMS.append(e); anchor("item_"+name,(0,0,1.25),e); return e
xs=[-3.0,-1.5,0.0,1.5,3.0]
i0=item("bombillo",xs[0])
cyl("bl_ped",0.32,0.3,(0,0,0.15),"#EEF2F8",i0)
cyl("bl_base",0.13,0.22,(0,0,0.42),"#9AA6B8",i0)
for k in range(3): torus("bl_thr",0.135,0.02,(0,0,0.36+0.06*k),"#C9D1DC",i0,nu=24,nv=8)
sph("bl_glass",0.27,(0,0,0.74),"#FFE58A",i0,scale=(1,1,1.1))
i1=item("abanico",xs[1])
cyl("af_base",0.3,0.06,(0,0,0.03),"#EEF2F8",i1)
cyl("af_pole",0.04,0.6,(0,0,0.35),"#EEF2F8",i1,bevel=0.01)
afh=empty("afh",(0,0,0.78),i1)
torus("af_ring",0.3,0.025,(0,-0.04,0),"#EEF2F8",afh,rot=(math.pi/2,0,0))
afr=empty("af_rot",(0,-0.05,0),afh)
cyl("af_hub",0.06,0.08,(0,0,0),"#FFC93C",afr,rot=(math.pi/2,0,0))
for k in range(4):
    e=empty("afb",(0,0,0),afr); e.rotation_euler=(0,k*math.pi/2,0)
    box("af_blade",(0.24,0.02,0.1),(0.16,0,0),"#4CC9F0",e,bevel=0.01,rot=(0.3,0,0))
i2=item("tele",xs[2])
box("it_tvn",(0.1,0.1,0.2),(0,0,0.1),C['trans'],i2,bevel=0.02)
box("it_tvb",(0.5,0.25,0.04),(0,0,0.02),C['trans'],i2,bevel=0.01)
box("it_tvf",(1.0,0.08,0.62),(0,0,0.52),C['trans'],i2,bevel=0.03)
box("it_tvs",(0.9,0.02,0.52),(0,-0.045,0.52),"#7FD3FF",i2,bevel=0)
cyl("it_tvsun",0.08,0.01,(0.25,-0.06,0.65),"#FFE066",i2,rot=(math.pi/2,0,0),bevel=0)
box("it_tvh",(0.88,0.012,0.14),(0,-0.06,0.33),"#57CC99",i2,bevel=0)
i3=item("router",xs[3])
cyl("rt_ped",0.32,0.3,(0,0,0.15),"#EEF2F8",i3)
box("rt_body",(0.6,0.4,0.14),(0,0,0.37),"#39465C",i3,bevel=0.04)
for dx in (-0.22,0.22): cyl("rt_ant",0.025,0.45,(dx,0.15,0.62),"#39465C",i3,bevel=0.01)
RTLED=[]
for k in range(4): RTLED.append(sph("rt_led",0.025,(-0.15+0.1*k,-0.2,0.38),"#57E389",i3))
i4=item("aire",xs[4])
box("ac_stand",(0.08,0.3,0.6),(0,0.2,0.3),"#9AA6B8",i4,bevel=0.02)
box("ac_body",(1.05,0.34,0.4),(0,0,0.78),"#F5F7FA",i4,bevel=0.08)
box("ac_vent",(0.9,0.02,0.07),(0,-0.17,0.64),"#7F8BA0",i4,bevel=0.0)
for k in range(4): box("ac_l",(0.9,0.015,0.015),(0,-0.175,0.64+0.02*(k-1.5)),"#C9D1DC",i4,bevel=0)
sph("ac_led",0.02,(0.4,-0.18,0.88),"#35D6F5",i4)

# ================= CÁMARAS =================
camd=bpy.data.cameras.new("cam"); camd.lens=35; camd.sensor_width=36; camd.sensor_fit='VERTICAL'; camd.sensor_height=36
camd.clip_start=0.05; camd.clip_end=80
CAM=link(bpy.data.objects.new("CAM",camd)); sc.camera=CAM

def V(*a): return Vector(a)
def cr(p0,p1,p2,p3,u):
    u2=u*u;u3=u2*u
    return 0.5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u2+(-p0+3*p1-3*p2+p3)*u3)
def interp_keys(keys,t):
    """keys: list (t, eye(3), look(3), lens). Catmull-Rom suave."""
    if t<=keys[0][0]: k=keys[0]; return V(*k[1]),V(*k[2]),k[3]
    if t>=keys[-1][0]:
        # extrapola suavemente con la velocidad final
        a,b=keys[-2],keys[-1]; dt=b[0]-a[0]; u=(t-b[0])/dt
        e=V(*b[1])+(V(*b[1])-V(*a[1]))*u*0.5; l=V(*b[2])+(V(*b[2])-V(*a[2]))*u*0.5
        return e,l,b[3]
    for i in range(len(keys)-1):
        if keys[i][0]<=t<=keys[i+1][0]: break
    k0=keys[max(i-1,0)];k1=keys[i];k2=keys[i+1];k3=keys[min(i+2,len(keys)-1)]
    u=(t-k1[0])/(k2[0]-k1[0])
    if i==0:
        a=keys[0]; b=keys[1]; dt=b[0]-a[0]; ua=(t-a[0])/dt
        # salida suave del primer key (sin parar)
    e=cr(V(*k0[1]),V(*k1[1]),V(*k2[1]),V(*k3[1]),u)
    l=cr(V(*k0[2]),V(*k1[2]),V(*k2[2]),V(*k3[2]),u)
    ln=k1[3]+(k2[3]-k1[3])*ease_io(u)
    return e,l,ln
from camkeys import CAMKEYS
def set_cam(shot,t):
    keys=CAMKEYS[shot]; cen=V(*SET_CENTER[[s for s in SHOTS if s[0]==shot][0][3]])
    e,l,ln=interp_keys(keys,t)
    CAM.location=e+cen; d=(l+cen)-(e+cen)
    CAM.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); camd.lens=ln

# ================= POSE =================
def pose(t):
    # --- inversor: desarmar / rearmar ---
    for i,name in enumerate(EXPLODE_ORDER):
        P=PARTS[name]; o=P['obj']
        ts=explode_start(i)
        f=elastic_out(lin(t,ts,ts+1.1)) if t<T_REARM else 1.0
        spin=(1-ease_out(lin(t,ts,ts+0.9)))*2*math.pi if t<T_REARM else 0.0
        sc_=1.0
        if t>=T_REARM:
            rs=rearm_start(name); r=lin(t,rs,rs+REARM_DUR)
            f=1-back_in(r,1.2) if r<1 else 0.0
            spin=-ease_io(r)*math.pi*(1 if name!='cover' else 0)
            land=rearm_land(name)
            if t>=land: sc_=1+0.08*math.sin(lin(t,land,land+0.25)*math.pi)
        bob=0.0
        if f>0.5:
            bob=0.04*math.sin(2*math.pi*(t*0.45+i*0.37))*min(1,(f-0.5)*2)
        o.location=P['asm'].lerp(P['exp'],f)+Vector((0,0,bob))
        rx,ry,rz=P['rot']*min(max(f,0),1.2)
        wob=0.05*math.sin(2*math.pi*(t*0.3+i*0.21))*min(1,max(f,0))
        o.rotation_euler=(rx,ry,rz+spin+wob)
        base=1.5 if name=='relay' else (1.25 if name=='xfmr' else 1.0)
        o.scale=(base*sc_,)*3
    # aparición del inversor y baterías (escena 2)
    dr=lin(t,INVERTER_DROP,INVERTER_DROP+0.75)
    INV.location=(-1.0,0.4,6.0*(1-bounce_out(dr)))
    INV.hide_render = t<INVERTER_DROP
    for bi,b in enumerate(BATS):
        k=lin(t,BAT_POP[bi],BAT_POP[bi]+0.6); s=elastic_out(k)
        b.scale=(max(s,0.001),)*3; b.hide_render= t<BAT_POP[bi]
        b.rotation_euler=(0,0,(1-ease_out(k))*math.pi)
    # rele
    lever.rotation_euler=(0,math.radians(-18+36*(1-relay_pos(t)))*-1,0)
    # ventiladores
    fanrot.rotation_euler=(0,t*14.0,0)
    pfr.rotation_euler=(0,t*11.0,0)
    pfh.rotation_euler=(0,0,0.5*math.sin(t*0.9))
    hfan.rotation_euler=(0,0,t*6.0)
    afr.rotation_euler=(0,t*12.0,0)
    # transistores parpadeando
    on=TRANSISTOR_ON[0]<=t<=TRANSISTOR_ON[1]
    fr=int(round(t*FPS))
    for i,g in enumerate(TGLOW):
        lit= on and ((fr+i)%2==0)
        g.color=col("#FFF4B0") if lit else col(C['dark'])
    # poste
    pon=pole_on(t)
    polebulb.color=col(C['lampon']) if pon else col(C['lampoff'])
    # baterias
    lv=lab_battery(t)
    for bar in BATBAR:
        bar.scale=(1,1,max(0.02,lv*0.74)); bar.location=(0,0.0,0.07+lv*0.74/2)
        bar.color=col(C['bar']) if lv>0.3 else mixc(col("#FF4D4D"),col(C['bar']),lv/0.3)
    for bi,fr_ in enumerate(BATFRONT):
        a=ease_in(lin(t,T_BATFRONT_OFF+0.12*bi,T_BATFRONT_OFF+0.12*bi+0.45))
        b_=back_out(lin(t,T_BATFRONT_ON+0.1*bi,T_BATFRONT_ON+0.1*bi+0.35))
        k=a*(1-b_)
        fr_.location=(0,-0.28-1.2*k,0.425+0.9*math.sin(k*math.pi*0.5))
        fr_.rotation_euler=(-k*1.2,0,0)
        fr_.hide_render= k>0.98
    # escenario: bateria grande
    sl=stage_battery(t)
    BIGBAR.scale=(1,1,max(0.02,sl*0.74)); BIGBAR.location=(0,0,0.07+sl*0.74/2)
    if sl>0.5: BIGBAR.color=col(C['bar'])
    elif sl>0.25: BIGBAR.color=mixc(col("#FF8C42"),col(C['bar']),(sl-0.25)/0.25)
    else: BIGBAR.color=mixc(col("#FF3B3B"),col("#FF8C42"),sl/0.25)
    for k,it in enumerate(ITEMS):
        ti=ITEMS_T[k]; u=lin(t,ti-0.15,ti+0.55)
        z=3.5*(1-bounce_out(u)); it.location=(xs[k],-1.7,z)
        sq=1.0
        if u>=0.35: sq=1+0.12*math.sin(lin(t,ti+0.2,ti+0.6)*math.pi*2)*(1-lin(t,ti+0.2,ti+0.6))
        it.scale=(1.5/math.sqrt(sq),1.5/math.sqrt(sq),1.5*sq) if u>0 else (0.001,)*3
        it.hide_render= t<ti-0.15
        it.rotation_euler=(0,0,(1-ease_out(u))*1.5+0.15*math.sin(t*1.3+k))
    for k,l in enumerate(RTLED):
        l.color=col("#57E389") if (int(t*8)+k)%3 else col("#1E6B3A")
    # barrio: casas
    for hi,wins in enumerate(HOUSES):
        off=HOUSE_OFF0+HOUSE_DT*hi; on_=HOUSE_ON0+HOUSE_ON_DT*hi
        lit= (t<off) or (t>=on_)
        for w in wins: w.color=WIN_ON if lit else WIN_OFF
    for si,b in enumerate(STREETL):
        off=HOUSE_OFF0+HOUSE_DT*(len(HOUSES)+si)*0.5+0.3; on_=HOUSE_ON0+0.05*si
        lit=(t<off) or (t>=on_)
        b.color=WIN_ON if lit else col(C['lampoff'])

def project(M,p):
    v=M@Vector((p[0],p[1],p[2],1.0))
    if v.w<=1e-4: return None
    return [round((v.x/v.w*0.5+0.5)*W,2),round((1-(v.y/v.w*0.5+0.5))*H,2),round(v.w,3)]

def cam_matrix():
    dg=bpy.context.evaluated_depsgraph_get()
    P=CAM.calc_matrix_camera(dg,x=W,y=H,scale_x=1,scale_y=1)
    return P@CAM.matrix_world.inverted()

def render_frame(shot,f,out):
    t=f/FPS; pose(t); set_cam(shot,t)
    bpy.context.view_layer.update()
    M=cam_matrix()
    meta={"M":[list(r) for r in M],"A":{k:list(e.matrix_world.translation) for k,e in ANCH.items()}}
    sc.render.filepath=out
    bpy.ops.render.render(write_still=True)
    # pase de IDs (para contornos en composición)
    sh.color_type='RANDOM'; sh.light='FLAT'; sh.show_cavity=False; sh.show_shadows=False; sc.display.render_aa='OFF'
    sc.render.filepath=out.replace('.png','_id.png')
    bpy.ops.render.render(write_still=True)
    sh.color_type='OBJECT'; sh.light='STUDIO'; sh.show_cavity=True; sh.show_shadows=True; sc.display.render_aa='8'
    return meta

if __name__=="__main__":
    mode=os.environ.get("MODE","still"); OUT=os.environ.get("OUT",DIR+"/out")
    os.makedirs(OUT,exist_ok=True)
    import contextlib
    if mode=="still":
        res=float(os.environ.get("RES","0.5")); sc.render.resolution_percentage=int(res*100)
        for item_ in os.environ["STILLS"].split(","):
            shot,tt=item_.split("@"); tt=float(tt); f=int(round(tt*FPS))
            t0=time.time()
            m=render_frame(shot,f,f"{OUT}/{shot}_{tt:06.2f}.png")
            json.dump({"f":f,"shot":shot,**m},open(f"{OUT}/{shot}_{tt:06.2f}.json","w"))
            print("STILL",shot,tt,"%.2fs"%(time.time()-t0),flush=True)
    elif mode=="pick":
        for item_ in os.environ["PICK"].split(","):
            shot,tt=item_.split("@"); f=int(round(float(tt)*FPS))
            d=f"{OUT}/{shot}"; os.makedirs(d,exist_ok=True); mp=f"{d}/meta.json"
            meta=json.load(open(mp)) if os.path.exists(mp) else {}
            t0=time.time(); meta[str(f)]=render_frame(shot,f,f"{d}/{f:05d}.png"); json.dump(meta,open(mp,"w"))
            print("PICK",shot,tt,"%.2fs"%(time.time()-t0),flush=True)
    else:
        sel=os.environ.get("SHOTS","all")
        for (name,t0,t1,setn) in SHOTS:
            if sel!="all" and name not in sel.split(","): continue
            d=f"{OUT}/{name}"; os.makedirs(d,exist_ok=True)
            fa=max(0,int(math.floor((t0-HANDLE)*FPS))); fb=min(int(math.ceil(END*FPS)),int(math.ceil((t1+HANDLE)*FPS)))
            meta={}
            mp=f"{d}/meta.json"
            if os.path.exists(mp): meta=json.load(open(mp))
            t_s=time.time()
            for f in range(fa,fb):
                fn=f"{d}/{f:05d}.png"
                if os.path.exists(fn) and str(f) in meta: continue
                meta[str(f)]=render_frame(name,f,fn)
                if f%24==0: json.dump(meta,open(mp,"w"))
            json.dump(meta,open(mp,"w"))
            print("SHOT",name,fb-fa,"frames %.1fs"%(time.time()-t_s),flush=True)
