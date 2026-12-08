import bpy, bmesh, math, sys, json, time, os
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MODE = argv[0] if argv else 'beauty'          # beauty | mask
F0 = int(argv[1]) if len(argv) > 1 else 0
F1 = int(argv[2]) if len(argv) > 2 else 239
STEP = int(argv[3]) if len(argv) > 3 else 1
OUT = os.path.dirname(os.path.abspath(__file__))
FPS = 24

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def smoother(x): x = clamp(x); return x*x*x*(x*(x*6-15)+10)
def seg(t, a, b): return clamp((t-a)/(b-a))
def lerp(a, b, u): return a+(b-a)*u
def lerpv(a, b, u): return tuple(lerp(x, y, u) for x, y in zip(a, b))
def back_out(x, s=2.2):
    x = clamp(x); x -= 1; return x*x*((s+1)*x+s)+1

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene
col = scn.collection

EMISSIVE = {}   # obj -> function(t) returning color (beauty)
ALL = []

def mk_mesh(name, build):
    bm = bmesh.new(); build(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    return me

def add_box(bm, sx, sy, sz, c=(0, 0, 0)):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co.x = v.co.x*sx + c[0]; v.co.y = v.co.y*sy + c[1]; v.co.z = v.co.z*sz + c[2]

def add_cyl(bm, r, h, c=(0, 0, 0), seg_=20, axis='Z'):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg_, radius1=r, radius2=r, depth=h)
    for v in res['verts']:
        x, y, z = v.co
        if axis == 'X': x, y, z = z, y, x
        if axis == 'Y': x, y, z = x, z, y
        v.co = Vector((x+c[0], y+c[1], z+c[2]))

def add_sphere(bm, r, c=(0, 0, 0), sub=2):
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in res['verts']: v.co += Vector(c)

def obj(name, me, loc=(0, 0, 0), color=(0.5, 0.5, 0.5), bevel=0.0, rot=(0, 0, 0), parent=None, bseg=3):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    o.color = (*color, 1.0)
    if parent: o.parent = parent
    if bevel > 0:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = bseg
        m.limit_method = 'ANGLE'; m.harden_normals = False
    o['base'] = list(color)
    ALL.append(o)
    return o

def box(name, sx, sy, sz, loc, color, bevel=0.0, parent=None, rot=(0, 0, 0), bseg=3):
    return obj(name, mk_mesh(name, lambda bm: add_box(bm, sx, sy, sz)), loc, color, bevel, rot, parent, bseg)

def tube(name, pts, r, color, parent=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.resolution_u = 10
    o = bpy.data.objects.new(name, cu); col.objects.link(o)
    o.color = (*color, 1); o['base'] = list(color)
    if parent: o.parent = parent
    ALL.append(o)
    return o

def emissive(o, fn): EMISSIVE[o.name] = (o, fn)

def const(c): return lambda t: c

# ---------------------------------------------------------------- palette
NAVY = (0.012, 0.022, 0.045)
STEEL = (0.05, 0.075, 0.12)
STEEL2 = (0.085, 0.12, 0.18)
CYAN = (0.05, 1.0, 1.0)
CYAN_D = (0.01, 0.10, 0.12)
YEL = (1.0, 0.78, 0.02)
YEL_D = (0.12, 0.09, 0.005)
METAL = (0.33, 0.37, 0.43)

T_LIGHTS = (8.25, 8.65)  # all corridor lights on
def lights_on(t): return smooth(seg(t, *T_LIGHTS))

# ---------------------------------------------------------------- ground + grid
box('ground', 240, 240, 0.1, (0, 40, -0.05), (0.012, 0.02, 0.038))
def grid_build(bm):
    for i in range(-30, 31):
        add_box(bm, 0.025, 120, 0.004, (i*2.0, 40, 0.003))
    for j in range(-10, 51):
        add_box(bm, 120, 0.025, 0.004, (0, j*2.0, 0.003))
grid = obj('grid', mk_mesh('grid', grid_build), color=(0.03, 0.16, 0.2))
emissive(grid, const((0.012, 0.06, 0.075)))

# ---------------------------------------------------------------- phone
PH = Vector((0.0, -8.0, 1.05))
phone = bpy.data.objects.new('phone', None); col.objects.link(phone)
phone.location = PH; phone.rotation_euler = (math.radians(35), 0, math.radians(-8))
box('ph_body', 0.92, 1.84, 0.09, (0, 0, 0), (0.10, 0.13, 0.19), bevel=0.04, parent=phone, bseg=4)
box('ph_bezel', 0.86, 1.76, 0.012, (0, 0, 0.046), (0.01, 0.015, 0.03), bevel=0.004, parent=phone)
scr = box('ph_screen', 0.80, 1.66, 0.01, (0, 0, 0.052), (0.04, 0.32, 0.42), parent=phone)
emissive(scr, const((0.008, 0.07, 0.1)))
for i, (x, y, w, c) in enumerate([(-0.12, 0.45, 0.46, (0.85, 0.92, 0.98)), (0.12, 0.18, 0.46, (0.05, 0.85, 0.95)),
                                   (-0.1, -0.1, 0.5, (0.85, 0.92, 0.98)), (0.14, -0.36, 0.4, (0.05, 0.85, 0.95))]):
    b = box(f'ph_ui{i}', w, 0.16, 0.008, (x, y, 0.059), c, bevel=0.03, parent=phone, bseg=4)
    emissive(b, const(tuple(v*0.2 for v in c)))
bb = box('ph_input', 0.62, 0.1, 0.008, (-0.04, -0.68, 0.059), (0.2, 0.28, 0.36), bevel=0.04, parent=phone, bseg=4)
snd = obj('ph_send', mk_mesh('snd', lambda bm: add_cyl(bm, 0.055, 0.01, seg_=24)), (0.33, -0.68, 0.06), YEL, parent=phone)
emissive(snd, const((0.6, 0.45, 0.0)))
obj('ph_cam', mk_mesh('pc', lambda bm: add_cyl(bm, 0.022, 0.01, seg_=16)), (0, 0.80, 0.058), (0.0, 0.0, 0.0), parent=phone)
for i, y in enumerate([0.45, 0.25, 0.08]):
    box(f'ph_btn{i}', 0.02, 0.14 if i else 0.08, 0.03, (-0.47 if i else 0.47, y, 0), (0.16, 0.2, 0.27), bevel=0.008, parent=phone)
box('ph_bump', 0.3, 0.3, 0.03, (-0.24, 0.62, -0.055), (0.13, 0.17, 0.24), bevel=0.06, parent=phone, bseg=4)
for i, (x, y) in enumerate([(-0.3, 0.68), (-0.18, 0.56)]):
    obj(f'ph_lens{i}', mk_mesh(f'pl{i}', lambda bm: add_cyl(bm, 0.05, 0.03, seg_=20)), (x, y, -0.072), (0.02, 0.02, 0.03), parent=phone)

# ---------------------------------------------------------------- building
BY = 14.0
BX0, BX1, BY1, BH = -9.0, 9.0, 36.4, 10.0
WALL = (0.07, 0.10, 0.16)
box('w_back', 18, 0.4, BH, (0, BY1-0.2, BH/2), WALL)
box('w_left', 0.4, BY1-BY, BH, (BX0+0.2, (BY+BY1)/2, BH/2), WALL)
box('w_right', 0.4, BY1-BY, BH, (BX1-0.2, (BY+BY1)/2, BH/2), WALL)
box('roof', 18.6, BY1-BY+0.6, 0.5, (0, (BY+BY1)/2, BH+0.25), (0.09, 0.13, 0.2), bevel=0.15)
DW, DH = 3.6, 4.2
box('w_frontL', (18-DW)/2, 0.4, BH, (-(DW/2+(18-DW)/4), BY+0.2, BH/2), WALL)
box('w_frontR', (18-DW)/2, 0.4, BH, ((DW/2+(18-DW)/4), BY+0.2, BH/2), WALL)
box('w_frontT', DW, 0.4, BH-DH, (0, BY+0.2, DH+(BH-DH)/2), WALL)
# facade panels (relief) and neon strips
def facade(bm):
    for k in range(-4, 5):
        if k == 0: continue
        add_box(bm, 1.7, 0.08, 7.6, (k*1.95, BY-0.04, 4.6))
fac = obj('facade', mk_mesh('fac', facade), color=(0.10, 0.14, 0.22), bevel=0.05)
def strips(bm):
    for z in (6.2, 8.4):
        add_box(bm, 17.6, 0.06, 0.07, (0, BY-0.11, z))
    # door frame
    add_box(bm, 0.08, 0.08, DH, (-DW/2-0.06, BY-0.06, DH/2)); add_box(bm, 0.08, 0.08, DH, (DW/2+0.06, BY-0.06, DH/2))
    add_box(bm, DW+0.2, 0.08, 0.08, (0, BY-0.06, DH+0.05))
    for x in (BX0+0.02, BX1-0.02):
        add_box(bm, 0.06, BY1-BY, 0.07, (x, (BY+BY1)/2, 6.2))
fstr = obj('f_strips', mk_mesh('fs', strips), color=CYAN)
emissive(fstr, const((0.05, 0.9, 0.95)))
def windows(bm):
    for k in range(-4, 5):
        if k == 0: continue
        for z in (5.2, 7.3):
            add_box(bm, 1.2, 0.04, 0.22, (k*1.95, BY-0.1, z))
win = obj('windows', mk_mesh('win', windows), color=(0.6, 0.48, 0.05))
emissive(win, const((0.35, 0.27, 0.0)))
for i, x in enumerate((-6, -2.2, 2.2, 6)):
    u = box(f'chiller{i}', 3.0, 4.0, 1.2, (x, 27, BH+1.1), (0.12, 0.16, 0.23), bevel=0.12)
    for j, yy in enumerate((-0.95, 0.95)):
        obj(f'fan{i}{j}', mk_mesh(f'fan{i}{j}', lambda bm: add_cyl(bm, 0.75, 0.08, seg_=32)), (x, 27+yy, BH+1.72), (0.03, 0.05, 0.08))
        obj(f'hub{i}{j}', mk_mesh(f'hub{i}{j}', lambda bm: add_cyl(bm, 0.18, 0.1, seg_=16)), (x, 27+yy, BH+1.75), (0.3, 0.35, 0.42))

# ---------------------------------------------------------------- interior corridor
CW = 2.2   # rack front faces at x=+-CW
CEIL = 4.6
box('ceil', 7.2, BY1-BY-0.8, 0.12, (0, (BY+BY1)/2, CEIL+0.06), (0.02, 0.03, 0.055))
box('inwallL', 0.1, BY1-BY-0.8, CEIL, (-3.55, (BY+BY1)/2, CEIL/2), (0.02, 0.03, 0.055))
box('inwallR', 0.1, BY1-BY-0.8, CEIL, (3.55, (BY+BY1)/2, CEIL/2), (0.02, 0.03, 0.055))
def cstrips(bm):
    for x in (-0.9, 0.9):
        add_box(bm, 0.09, 19.5, 0.04, (x, 25.4, CEIL-0.02))
    for y in range(16, 36, 2):
        add_box(bm, 1.6, 0.05, 0.03, (0, y+0.15, CEIL-0.02))
cs = obj('ceil_strips', mk_mesh('cs', cstrips), color=CYAN)
emissive(cs, lambda t: lerpv((0.03, 0.4, 0.45), (0.1, 1.0, 1.0), lights_on(t)))
cs['dyn'] = 1
box('backwallin', 7.0, 0.05, CEIL, (0, BY1-0.42, CEIL/2), (0.025, 0.04, 0.07))
def slats(bm):
    for x in (-1.6, -0.8, 0.0, 0.8, 1.6):
        add_box(bm, 0.12, 0.04, 3.4, (x, BY1-0.46, 2.0))
bp = obj('backpanel', mk_mesh('slats', slats), color=(0.2, 0.75, 0.85))
emissive(bp, lambda t: lerpv((0.04, 0.3, 0.36), (0.1, 0.8, 0.9), lights_on(t)))
bp['dyn'] = 1
def floorlines(bm):
    for x in (-1.6, 1.6):
        add_box(bm, 0.05, 19.6, 0.006, (x, 25.6, 0.008))
fl = obj('floorlines', mk_mesh('fl', floorlines), color=YEL)
emissive(fl, lambda t: lerpv((0.25, 0.19, 0.0), (0.6, 0.45, 0.0), lights_on(t)))
fl['dyn'] = 1

RH, RD, RW = 3.6, 1.2, 1.2
rack_me = mk_mesh('rack', lambda bm: add_box(bm, RD, RW, RH))
units_me = None
def units_build(bm):
    for k in range(10):
        add_box(bm, 0.03, RW-0.14, 0.26, (0, 0, 0.32+k*0.32 - RH/2))
units_me = mk_mesh('units', units_build)

YS = [16.1 + i*1.25 for i in range(15)]
HERO_Y = YS[7]   # 24.85
NG = 6
led_bms = [bmesh.new() for _ in range(NG)]
topstrip_bm = bmesh.new()
import random
rnd = random.Random(7)
for side in (-1, 1):
    for i, y in enumerate(YS):
        hero = (side == 1 and i == 7)
        xc = side*(CW+RD/2)
        if not hero:
            r = obj(f'rack{side}_{i}', rack_me, (xc, y, RH/2), (0.03, 0.045, 0.075), bevel=0.04)
            obj(f'units{side}_{i}', units_me, (side*CW, y, RH/2), (0.06, 0.085, 0.13), bevel=0.01)
            for k in range(10):
                zc = 0.32+k*0.32
                for m in range(3):
                    g = rnd.randrange(NG)
                    add_box(led_bms[g], 0.03, 0.05, 0.035, (side*(CW-0.03), y-0.42+m*0.09, zc))
                add_box(led_bms[rnd.randrange(NG)], 0.03, 0.22, 0.02, (side*(CW-0.03), y+0.3, zc-0.06))
        add_box(topstrip_bm, 0.05, RW-0.1, 0.05, (side*(CW-0.02), y, RH-0.08))
LED_ON = [CYAN, CYAN, CYAN, CYAN, YEL, YEL]
leds = []
for g in range(NG):
    me = bpy.data.meshes.new(f'leds{g}'); led_bms[g].to_mesh(me); led_bms[g].free()
    o = obj(f'leds{g}', me, color=LED_ON[g]); leds.append(o)
    def fn(t, g=g):
        on = LED_ON[g]
        slot = int(t*7 + g*1.7)
        h = ((slot*2654435761 + g*97) % 1000)/1000.0
        b = 1.0 if h > 0.45 else 0.25
        b = lerp(b, 1.0, lights_on(t))
        return tuple(c*b for c in on)
    emissive(o, fn); o['dyn'] = 1; o['blink'] = 1
me = bpy.data.meshes.new('topstrip'); topstrip_bm.to_mesh(me); topstrip_bm.free()
ts = obj('topstrips', me, color=CYAN)
emissive(ts, lambda t: lerpv((0.01, 0.12, 0.13), (0.1, 1.0, 1.0), lights_on(t))); ts['dyn'] = 1

# ---------------------------------------------------------------- hero rack (cutaway)
HX = CW+RD/2
box('hr_back', 0.06, RW, RH, (HX+RD/2-0.03, HERO_Y, RH/2), (0.03, 0.045, 0.075))
box('hr_sideF', RD, 0.05, RH, (HX, HERO_Y+RW/2-0.025, RH/2), (0.03, 0.045, 0.075))
box('hr_sideN', RD, 0.05, RH, (HX, HERO_Y-RW/2+0.025, RH/2), (0.03, 0.045, 0.075))
box('hr_top', RD, RW, 0.06, (HX, HERO_Y, RH-0.03), (0.03, 0.045, 0.075))
box('hr_inner', 0.02, RW-0.1, RH-0.1, (HX+RD/2-0.07, HERO_Y, RH/2), (0.015, 0.025, 0.045))
# manifold pipes (cold water) inside
for i, yy in enumerate((-0.45, 0.45)):
    t_ = tube(f'manifold{i}', [(HX+0.45, HERO_Y+yy, 0.1), (HX+0.45, HERO_Y+yy, RH-0.15)], 0.035, CYAN)
    emissive(t_, const((0.03, 0.6, 0.65)))
# door pivot at far edge
door_piv = bpy.data.objects.new('door_piv', None); col.objects.link(door_piv)
door_piv.location = (CW, HERO_Y+RW/2, 0)
door = box('door', 0.05, RW, RH, (-0.025, -RW/2, RH/2), (0.04, 0.06, 0.1), bevel=0.02, parent=door_piv)
def door_det(bm):
    for k in range(10):
        add_box(bm, 0.02, RW-0.2, 0.18, (-0.06, -RW/2, 0.32+k*0.32))
obj('door_det', mk_mesh('dd', door_det), color=(0.07, 0.1, 0.15), parent=door_piv)
def door_led(bm):
    for k in range(10):
        add_box(bm, 0.02, 0.05, 0.035, (-0.07, -RW/2-0.4, 0.32+k*0.32))
dl = obj('door_leds', mk_mesh('dl', door_led), color=CYAN, parent=door_piv)
emissive(dl, lambda t: lerpv((0.03, 0.5, 0.55), CYAN, lights_on(t)))
add_box_obj = None
box('door_handle', 0.05, 0.06, 0.5, (-0.08, -RW+0.12, 1.9), METAL, bevel=0.015, parent=door_piv)

# sleds inside
SLED_Z = [0.35+k*0.5 for k in range(7)]
HERO_SLED = 3   # z = 1.85
small_chip_bm = bmesh.new(); small_tube_bm = bmesh.new()
for k, z in enumerate(SLED_Z):
    if k == HERO_SLED: continue
    box(f'sled{k}', 1.0, RW-0.16, 0.04, (HX-0.05, HERO_Y, z), (0.06, 0.08, 0.12), bevel=0.01)
    box(f'board{k}', 0.84, 0.9, 0.03, (HX-0.05, HERO_Y, z+0.035), (0.03, 0.17, 0.17))
    for m, yy in enumerate((-0.22, 0.22)):
        add_box(small_chip_bm, 0.3, 0.3, 0.06, (HX-0.15, HERO_Y+yy, z+0.08))
        add_box(small_tube_bm, 0.5, 0.05, 0.05, (HX+0.15, HERO_Y+yy+0.08, z+0.13))
        add_box(small_tube_bm, 0.5, 0.05, 0.05, (HX+0.15, HERO_Y+yy-0.08, z+0.13))
me = bpy.data.meshes.new('schips'); small_chip_bm.to_mesh(me); small_chip_bm.free()
obj('small_chips', me, color=(0.55, 0.6, 0.66), bevel=0.01)
me = bpy.data.meshes.new('stubes'); small_tube_bm.to_mesh(me); small_tube_bm.free()
st = obj('small_tubes', me, color=CYAN, bevel=0.015)
emissive(st, const((0.03, 0.7, 0.75)))

# hero sled + GPU module
sled = bpy.data.objects.new('hero_sled', None); col.objects.link(sled)
SZ = SLED_Z[HERO_SLED]
sled.location = (HX-0.05, HERO_Y, SZ)
box('hs_tray', 1.0, RW-0.16, 0.04, (0, 0, 0), (0.06, 0.08, 0.12), bevel=0.01, parent=sled)
box('hs_rail', 1.0, 0.04, 0.1, (0, -(RW-0.16)/2, 0.03), METAL, parent=sled)
box('hs_rail2', 1.0, 0.04, 0.1, (0, (RW-0.16)/2, 0.03), METAL, parent=sled)
mod = bpy.data.objects.new('module', None); col.objects.link(mod)
mod.parent = sled; mod.location = (0, 0, 0.02)
L = {}
def layer(name):
    e = bpy.data.objects.new(name, None); col.objects.link(e); e.parent = mod; L[name] = e; return e
lb = layer('l_board')
box('board', 0.8, 0.95, 0.05, (0, 0, 0.025), (0.03, 0.17, 0.17), bevel=0.01, parent=lb)
def board_parts(bm):
    for i in range(6):
        add_box(bm, 0.07, 0.09, 0.05, (-0.33, -0.3+i*0.12, 0.075))   # VRM blocks
    for i in range(8):
        add_cyl(bm, 0.018, 0.04, (0.32, -0.35+i*0.1, 0.07), 12)      # caps
    add_box(bm, 0.05, 0.7, 0.03, (0.37, 0, 0.065))                   # edge connector
obj('board_parts', mk_mesh('bparts', board_parts), color=(0.12, 0.15, 0.2), bevel=0.006, parent=lb)
ls = layer('l_sub')
box('substrate', 0.52, 0.52, 0.04, (0, 0, 0.07), (0.16, 0.2, 0.26), bevel=0.008, parent=ls)
ld = layer('l_die')
die = box('die', 0.22, 0.26, 0.03, (0, 0, 0.105), YEL, bevel=0.006, parent=ld)
def hbm(bm):
    for x in (-0.18, 0.18):
        for y in (-0.1, 0.1):
            add_box(bm, 0.09, 0.15, 0.035, (x, y, 0.107))
obj('hbm', mk_mesh('hbm', hbm), color=(0.42, 0.47, 0.55), bevel=0.006, parent=ld)
lt = layer('l_tim')
box('tim', 0.46, 0.46, 0.012, (0, 0, 0.13), (0.7, 0.72, 0.76), bevel=0.003, parent=lt)
lc = layer('l_cold')
box('cold_base', 0.52, 0.58, 0.05, (0, 0, 0.165), (0.45, 0.5, 0.57), bevel=0.01, parent=lc)
serp = []
for i in range(7):
    x = -0.18 + i*0.06
    serp += [(x, -0.22 if i % 2 == 0 else 0.22, 0.195), (x, 0.22 if i % 2 == 0 else -0.22, 0.195)]
ch = tube('channels', serp, 0.014, CYAN, parent=lc)
ch.data.splines[0].type = 'BEZIER'
emissive(ch, const((0.05, 0.85, 0.9)))
ll = layer('l_lid')
box('cold_lid', 0.52, 0.58, 0.04, (0, 0, 0.215), (0.36, 0.41, 0.48), bevel=0.01, parent=ll)
for i, y in enumerate((-0.14, 0.14)):
    obj(f'barb{i}', mk_mesh(f'barb{i}', lambda bm: add_cyl(bm, 0.035, 0.1, seg_=16)), (0.12, y, 0.28), METAL, parent=ll)
TUBEPTS = []
for i, y in enumerate((-0.14, 0.14)):
    pts = [(0.12, y, 0.32), (0.16, y, 0.42), (0.36, y, 0.42), (0.62, y, 0.3), (0.85, y*1.6, 0.18)]
    tb = tube(f'tube{i}', pts, 0.03, CYAN, parent=ll)
    emissive(tb, const((0.04, 0.8, 0.85)))
    obj(f'qd{i}', mk_mesh(f'qd{i}', lambda bm: add_cyl(bm, 0.045, 0.1, seg_=16, axis='X')), (0.88, y*1.6, 0.18), METAL, parent=ll)
    TUBEPTS.append(pts)
lbk = layer('l_bracket')
def bracket(bm):
    add_box(bm, 0.66, 0.06, 0.03, (0, -0.33, 0.26)); add_box(bm, 0.66, 0.06, 0.03, (0, 0.33, 0.26))
    add_box(bm, 0.06, 0.66, 0.03, (-0.3, 0, 0.26)); add_box(bm, 0.06, 0.66, 0.03, (0.3, 0, 0.26))
obj('bracket', mk_mesh('brk', bracket), color=(0.1, 0.13, 0.18), bevel=0.008, parent=lbk)
lsc = layer('l_screws')
for i, (x, y) in enumerate([(-0.3, -0.33), (0.3, -0.33), (-0.3, 0.33), (0.3, 0.33)]):
    obj(f'screw{i}', mk_mesh(f'sc{i}', lambda bm: (add_cyl(bm, 0.035, 0.025, (0, 0, 0.3), 16), add_cyl(bm, 0.014, 0.12, (0, 0, 0.23), 10))),
        (x, y, 0), METAL, parent=lsc)
# heat glow aura over die
heat = box('heat', 0.24, 0.28, 0.005, (0, 0, 0.122), (1.0, 0.35, 0.03), parent=ld)

# flow dots (cold water) along tubes and channels
def poly_sample(pts, n):
    import itertools
    P = [Vector(p) for p in pts]
    d = [0]
    for a, b in zip(P, P[1:]): d.append(d[-1]+(b-a).length)
    out = []
    for k in range(n):
        s = d[-1]*k/n
        for i in range(len(P)-1):
            if d[i+1] >= s:
                u = (s-d[i])/max(1e-9, d[i+1]-d[i]); out.append(P[i].lerp(P[i+1], u)); break
    return out, d[-1]
flow = []
dot_me = mk_mesh('fdot', lambda bm: add_sphere(bm, 0.022, sub=1))
for path, parent in ((serp, lc), (TUBEPTS[0], ll), (TUBEPTS[1][::-1], ll)):
    for k in range(10):
        o = obj(f'flow{len(flow)}', dot_me, (0, 0, -50), (0.7, 1.0, 1.0), parent=parent)
        flow.append((o, path, k/10.0))
        emissive(o, const((0.7, 1.0, 1.0)))

# ---------------------------------------------------------------- data dots streams
def catmull(pts, n=400):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P)-2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        for k in range(n):
            u = k/n
            out.append(0.5*((2*p1) + (-p0+p2)*u + (2*p0-5*p1+4*p2-p3)*u*u + (-p0+3*p1-3*p2+p3)*u*u*u))
    out.append(P[-2])
    cum = [0]
    for a, b in zip(out, out[1:]): cum.append(cum[-1]+(b-a).length)
    return out, cum
def at_len(curve, s):
    pts, cum = curve
    if s <= 0: return pts[0]
    if s >= cum[-1]: return pts[-1]
    lo, hi = 0, len(cum)-1
    while hi-lo > 1:
        m = (lo+hi)//2
        if cum[m] < s: lo = m
        else: hi = m
    u = (s-cum[lo])/max(1e-9, cum[hi]-cum[lo])
    return pts[lo].lerp(pts[hi], u)

SCREEN = PH + Euler(phone.rotation_euler).to_matrix() @ Vector((0, 0, 0.07))
OUTP = catmull([tuple(SCREEN), (0, -7.3, 1.95), (0.1, -3, 3.6), (0, 4, 3.8), (0, 9, 3.5), (0, BY-0.5, 3.2), (0, 18.5, 3.25),
                (0.3, 22.5, 3.0), (1.3, HERO_Y-0.2, SZ+0.15), (HX, HERO_Y, SZ+0.15)])
RETP = catmull([(HX-1.2, HERO_Y, SZ+0.35), (0.9, HERO_Y-0.8, 2.9), (0.3, 21, 3.3), (0.3, 17.5, 3.4), (0.2, 15, 3.4),
                (0, BY-1, 3.0), (0, 8, 3.6), (0.1, 0, 3.6), (0, -6.8, 2.0), tuple(SCREEN)])
dot_me2 = mk_mesh('ddot', lambda bm: add_sphere(bm, 1.0, sub=2))
OUT_DOTS = []; RET_DOTS = []
for i in range(48):
    o = obj(f'odot{i}', dot_me2, (0, 0, -50), (0.55, 1.0, 1.0)); emissive(o, const((0.5, 1.0, 1.0)))
    OUT_DOTS.append((o, 0.15 + i*0.048, rnd.random()*6.28, 0.6+0.4*rnd.random()))
for i in range(44):
    c = (1.0, 0.85, 0.2) if i % 5 == 0 else (0.55, 1.0, 1.0)
    o = obj(f'rdot{i}', dot_me2, (0, 0, -50), c); emissive(o, const(c))
    RET_DOTS.append((o, 8.3 + i*0.03, rnd.random()*6.28, 0.6+0.4*rnd.random()))

def place_stream(dots, curve, t, speed, rad0, rad1, life_end=None):
    total = curve[1][-1]
    for o, t0, ph, sz in dots:
        s = (t-t0)*speed
        if s < 0 or s > total:
            o.location = (0, 0, -50); o.scale = (0.001,)*3; continue
        p = at_len(curve, s)
        w = 0.07*math.sin(ph + s*1.7)*min(1, s*2)
        p = p + Vector((w, 0, 0.06*math.cos(ph*1.3 + s*2.1)*min(1, s*2)))
        u = s/total
        r = lerp(rad0, rad1, u)*sz
        fade = min(1, s*4, (total-s)*3)
        dc = (p - cam.location).length
        fade *= clamp((dc-0.7)/0.8)
        o.location = p; o.scale = (max(1e-4, r*fade),)*3

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); col.objects.link(cam)
cam_d.lens = 26; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36
cam_d.clip_start = 0.05; cam_d.clip_end = 400
tgt = bpy.data.objects.new('tgt', None); col.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
scn.camera = cam
HXO = HX - 0.05 - 1.0   # sled pulled-out center x
KEYS = [
    (0,   (0.3, -10.3, 2.05), (0.05, -6.0, 1.45)),
    (22,  (0.25, -9.3, 2.25), (0.0, -3.0, 2.4)),
    (46,  (0.2, 0.5, 2.9), (0.0, 11.0, 2.7)),
    (64,  (0.0, 8.8, 2.4), (0.0, 18.0, 2.2)),
    (84,  (0.0, 14.8, 1.98), (0.0, 26.0, 1.98)),
    (128, (0.0, 19.2, 1.98), (0.0, 30.0, 1.98)),
    (150, (0.2, 21.8, 2.75), (HXO+0.15, HERO_Y, 2.4)),
    (178, (0.55, 22.75, 3.05), (HXO+0.1, HERO_Y+0.05, 2.75)),
    (194, (0.7, 22.95, 3.0), (HXO+0.1, HERO_Y+0.05, 2.6)),
    (210, (0.2, 21.2, 2.6), (0.9, 27.0, 2.3)),
    (239, (0.0, 17.2, 1.98), (0.0, 30.0, 1.98)),
]
def hermite_track(f, idx):
    fs = [k[0] for k in KEYS]; vs = [Vector(k[idx]) for k in KEYS]
    n = len(KEYS)
    def tan(i):
        if i == 0 or i == n-1: return Vector((0, 0, 0))
        return (vs[i+1]-vs[i-1])/(fs[i+1]-fs[i-1])
    if f <= fs[0]: return vs[0]
    if f >= fs[-1]: return vs[-1]
    for i in range(n-1):
        if fs[i] <= f <= fs[i+1]:
            h = fs[i+1]-fs[i]; u = (f-fs[i])/h
            h00 = 2*u**3-3*u**2+1; h10 = u**3-2*u**2+u; h01 = -2*u**3+3*u**2; h11 = u**3-u**2
            return h00*vs[i] + h10*h*tan(i) + h01*vs[i+1] + h11*h*tan(i+1)

# DOF
cam_d.dof.use_dof = (MODE == 'beauty')
cam_d.dof.focus_object = tgt
cam_d.dof.aperture_fstop = 2.2

# ---------------------------------------------------------------- per-frame state
EXP_OFF = {'l_board': 0.0, 'l_sub': 0.2, 'l_die': 0.42, 'l_tim': 0.64, 'l_cold': 0.86, 'l_lid': 1.1, 'l_bracket': 1.34, 'l_screws': 1.6}
def state(f):
    t = f/FPS
    cam.location = hermite_track(f, 1); tgt.location = hermite_track(f, 2)
    # door
    door_piv.rotation_euler = (0, 0, -math.radians(165)*smoother(seg(t, 5.45, 6.1)))
    # sled pull out
    pull = smoother(seg(t, 5.85, 6.45))
    sled.location = (HX-0.05 - 1.0*pull, HERO_Y, SZ + 0.3*pull)
    # explode (slow motion) and reassembly
    e = smoother(seg(t, 6.45, 7.95))
    if t >= 7.98:
        r = seg(t, 7.98, 8.25); e = 1 - r*r*r
    for k, o in L.items():
        off = EXP_OFF[k]*e
        spin = 0
        if k == 'l_screws':
            spin = 6.28*2*e
        o.location = (0, 0, off); o.rotation_euler = (0, 0, spin)
    pop = 1.0
    if t >= 8.25:
        q = seg(t, 8.25, 8.5)
        pop = 1 + 0.14*math.sin(math.pi*q)*(1-q*0.3)
    mod.scale = (pop,)*3
    # heat: hot until water flows
    h = 1 - smooth(seg(t, 6.7, 7.75))
    die_col = lerpv((1.0, 0.35, 0.04), YEL, 1-h)
    die.color = (*die_col, 1)
    heat.scale = (1+0.25*h, 1+0.25*h, 1) if h > 0.01 else (0.001, 0.001, 0.001)
    heat.color = (*lerpv(YEL, (1.0, 0.45, 0.05), h), 1)
    # water flow dots
    fl_on = smooth(seg(t, 6.5, 6.9)) * (1 - smooth(seg(t, 8.0, 8.2)))
    for o, path, ph in flow:
        pts, total = poly_sample(path, 1)[0], poly_sample(path, 1)[1]
        s = ((t*0.55 + ph) % 1.0)
        pos = poly_sample(path, 200)[0][int(s*199)]
        o.location = pos
        o.scale = (fl_on,)*3 if fl_on > 0.01 else (0.001,)*3
    # streams
    place_stream(OUT_DOTS, OUTP, t, 7.0, 0.022, 0.03)
    place_stream(RET_DOTS, RETP, t, 9.0, 0.03, 0.02)
    # emissive colours
    for name, (o, fn) in EMISSIVE.items():
        cc = fn(t)
        if MODE == 'beauty':
            if o.get('dyn'):
                o.color = (*cc, 1)
            # static emissives keep their base colour
        else:
            o.color = (*cc, 1)
    if MODE == 'mask':
        die.color = (*tuple(v*h*1.0 for v in (1.0, 0.4, 0.04)), 1)
        heat.color = (*tuple(v*h for v in (1.0, 0.4, 0.04)), 1)

# poly_sample cache
_ps_cache = {}
_orig_ps = poly_sample
def poly_sample(pts, n):
    key = (id(pts), n)
    if key not in _ps_cache: _ps_cache[key] = _orig_ps(pts, n)
    return _ps_cache[key]

# mask mode: everything black except emissives
if MODE == 'mask':
    for o in ALL:
        if o.name not in EMISSIVE and o.name not in ('die', 'heat'):
            o.color = (0, 0, 0, 1)

# ---------------------------------------------------------------- render settings
r = scn.render
r.engine = 'BLENDER_WORKBENCH'
r.resolution_x, r.resolution_y = (1080, 1920)
r.resolution_percentage = 100
r.film_transparent = True
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
scn.view_settings.view_transform = 'Standard'
scn.view_settings.look = 'None'
sh = scn.display.shading
sh.color_type = 'OBJECT'
if MODE == 'beauty':
    sh.light = 'STUDIO'
    try: sh.studio_light = os.environ.get('PD_SL', 'studio.sl')
    except Exception: pass
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor = 0.8; sh.curvature_valley_factor = 0.8
    sh.show_shadows = False
    sh.show_specular_highlight = False
    scn.display.render_aa = os.environ.get('PD_AA', '8')
else:
    sh.light = 'FLAT'; sh.show_cavity = False; sh.show_shadows = False
    scn.display.render_aa = '5'

proj = {}
from bpy_extras.object_utils import world_to_camera_view
for f in range(F0, F1+1, STEP):
    t0 = time.time()
    cam.location = hermite_track(f, 1)
    state(f)
    bpy.context.view_layer.update()
    r.filepath = f'{OUT}/{MODE}/f{f:04d}.png'
    bpy.ops.render.render(write_still=True)
    if MODE == 'beauty':
        dw = die.matrix_world.translation
        p = world_to_camera_view(scn, cam, dw)
        door_c = world_to_camera_view(scn, cam, Vector((0, BY1-0.5, 2.2)))
        proj[f] = {'die': [p.x, p.y, p.z], 'src': [door_c.x, door_c.y, door_c.z]}
    print(f'FRAME {f} {time.time()-t0:.2f}s', flush=True)
if MODE == 'beauty':
    pf = f'{OUT}/proj_{F0}_{F1}_{STEP}.json'
    json.dump(proj, open(pf, 'w'))
