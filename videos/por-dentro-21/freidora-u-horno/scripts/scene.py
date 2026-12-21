import bpy, math, json, sys, os, time
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

W = '/tmp/claude-0/s/029444807890/scratchpad/w'
FPS = 24
TOTAL = 57.2
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'BLENDER_WORKBENCH'
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.film_transparent = True
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA'
S.view_settings.view_transform = 'Standard'
sh = S.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.35
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.show_object_outline = True
sh.object_outline_color = (0, 0, 0)
sh.show_specular_highlight = True
try:
    S.display.render_aa = '8'
except Exception:
    pass

MATS = {}
def mat(name, rgb, rough=0.55):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = 0.0
    MATS[name] = m
    return m

def setmat(o, m, slot2=None):
    o.data.materials.clear()
    o.data.materials.append(m)
    if slot2:
        o.data.materials.append(slot2)

def finish(o, parent, loc, bevel=0.0, seg=3, smooth=True):
    o.parent = parent
    o.location = loc
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.harden_normals = False
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o

def box(name, size, parent, loc, m, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    setmat(o, m)
    finish(o, parent, loc, bevel, smooth=False)
    if bevel > 0:
        # smooth only the bevels: use auto smooth via modifier-free approach -> flat is fine for toy look
        pass
    return o

def cyl(name, r, h, parent, loc, m, verts=48, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    setmat(o, m)
    finish(o, parent, loc, bevel, smooth=False)
    # smooth sides
    for p in o.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5 if rot == (0, 0, 0) else True
    return o

def sph(name, scale, parent, loc, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    setmat(o, m)
    finish(o, parent, loc, 0, smooth=True)
    return o

def torus(name, R, r, parent, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64, minor_segments=12)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    setmat(o, m)
    finish(o, parent, loc, 0, smooth=True)
    return o

def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    S.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e

def hollow(name, size, parent, loc, m, inner, thick=0.08, open_top=True, open_front=False, bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    dele = []
    for f in bm.faces:
        n = f.normal
        if open_top and n.z > 0.9: dele.append(f)
        if open_front and n.y < -0.9: dele.append(f)
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bm.to_mesh(o.data); bm.free()
    setmat(o, m, inner)
    o.parent = parent
    o.location = loc
    sd = o.modifiers.new('sol', 'SOLIDIFY')
    sd.thickness = thick
    sd.offset = -1
    sd.material_offset = 1
    sd.material_offset_rim = 0
    b = o.modifiers.new('bev', 'BEVEL')
    b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return o

# ---------------- materials
TEAL = mat('teal', (0.05, 0.55, 0.62))
TEALD = mat('teald', (0.03, 0.38, 0.45))
LGRAY = mat('lgray', (0.82, 0.84, 0.86))
DGRAY = mat('dgray', (0.16, 0.17, 0.19))
MGRAY = mat('mgray', (0.45, 0.47, 0.5))
INNER = mat('inner', (0.30, 0.31, 0.34))
CREAM = mat('cream', (0.93, 0.90, 0.84))
GLASS = mat('glass', (0.10, 0.12, 0.16))
SILVER = mat('silver', (0.70, 0.72, 0.75), 0.3)
COIL = mat('coil', (0.35, 0.33, 0.32))
OCOIL = mat('ocoil', (0.35, 0.33, 0.32))
FAN = mat('fan', (0.55, 0.57, 0.6))
FRY = mat('fry', (1.0, 0.92, 0.58))
ARROW = mat('arrow', (1.0, 0.42, 0.03))
YEL = mat('yel', (1.0, 0.85, 0.05))
GOLD = mat('gold', (0.92, 0.55, 0.12))
CHICK = mat('chick', (0.86, 0.50, 0.17))
CAKE = mat('cake', (0.55, 0.30, 0.12))
WHITE = mat('white', (0.97, 0.96, 0.93))
POT = mat('pot', (0.98, 0.80, 0.35))
CARROT = mat('carrot', (1.0, 0.45, 0.08))
GREEN = mat('green', (0.2, 0.65, 0.2))
BONE = mat('bone', (0.98, 0.95, 0.85))

FX = -1.7
OX = 2.1

# ---------------- AIR FRYER
F = empty('F', (FX, 0, 0))
fcut = box('fcut', (4, 2.5, 8), F, (0, -1.25 - 0.0, 2.5), DGRAY, 0)
fcut.hide_render = True; fcut.hide_viewport = False; fcut.display_type = 'WIRE'

f_base = box('f_base', (1.5, 1.5, 0.16), F, (0, 0, 0.08), DGRAY, 0.05)
f_shell = hollow('f_shell', (1.5, 1.5, 1.72), F, (0, 0, 0.16 + 0.86), TEAL, INNER, thick=0.07, open_top=True)
# remove bottom too? keep closed bottom as floor
f_lid = box('f_lid', (1.5, 1.5, 0.36), F, (0, 0, 1.88 + 0.18), LGRAY, 0.12)
f_dial = cyl('f_dial', 0.16, 0.12, f_lid, (0, -0.35, 0.22), DGRAY, bevel=0.02)
f_led = box('f_led', (0.34, 0.06, 0.12), f_lid, (0, -0.76, 0.0), DGRAY, 0.02)
# fan
f_fan = empty('f_fan', (0, 0, 1.70), F)
fan_parts = []
hub = cyl('f_hub', 0.12, 0.1, f_fan, (0, 0, 0), FAN)
fan_parts.append(hub)
for i in range(6):
    a = i * math.pi / 3
    b = box('f_blade%d' % i, (0.46, 0.17, 0.035), f_fan, (0.27 * math.cos(a), 0.27 * math.sin(a), 0), FAN, 0.01)
    b.rotation_euler = (0.35, 0, a)
    fan_parts.append(b)
# coil
f_coil = empty('f_coil', (0, 0, 1.50), F)
coils = []
for i, R in enumerate((0.14, 0.27, 0.40, 0.53)):
    coils.append(torus('f_coilt%d' % i, R, 0.028, f_coil, (0, 0, 0), COIL))
coil_ring = torus('f_coilring', 0.64, 0.022, f_coil, (0, 0, 0), YEL)
# drawer group
f_drawer = empty('f_drawer', (0, 0, 0), F)
f_basket = hollow('f_basket', (1.22, 1.22, 0.78), f_drawer, (0, 0.02, 0.26 + 0.39), DGRAY, MGRAY, thick=0.05, open_top=True, bevel=0.04)
f_front = box('f_front', (1.52, 0.1, 0.98), f_drawer, (0, -0.78, 0.68), TEALD, 0.05)
f_handle = box('f_handle', (0.5, 0.16, 0.16), f_drawer, (0, -0.92, 0.8), DGRAY, 0.06)
fries = []
import random
random.seed(7)
for i in range(16):
    x = random.uniform(-0.38, 0.38); y = random.uniform(-0.38, 0.38)
    o = box('fry%d' % i, (0.09, 0.09, 0.5), f_drawer, (x, y, 0.62), FRY, 0.015)
    o.rotation_euler = (random.uniform(-0.9, 0.9), random.uniform(-0.9, 0.9), random.uniform(0, 3))
    fries.append(o)

F_CUT_OBJS = [f_shell, f_lid, f_dial, f_led, f_basket, f_front, f_handle, f_base]
for o in F_CUT_OBJS:
    m = o.modifiers.new('cut', 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.object = fcut
    try:
        m.solver = 'EXACT'
    except Exception:
        pass

# arrows (shared mesh)
def make_arrow(name, parent, scale=1.0):
    root = empty(name, (0, 0, 0), parent)
    sh_ = cyl(name + 's', 0.035 * scale, 0.22 * scale, root, (-0.05 * scale, 0, 0), ARROW, verts=16, rot=(0, math.pi / 2, 0))
    bpy.ops.mesh.primitive_cone_add(radius1=0.09 * scale, radius2=0, depth=0.18 * scale, vertices=24)
    c = bpy.context.active_object
    c.name = name + 'h'
    c.rotation_euler = (0, math.pi / 2, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    setmat(c, ARROW)
    c.parent = root; c.location = (0.13 * scale, 0, 0)
    return root

f_arrows = [make_arrow('fa%d' % i, F, 1.0) for i in range(12)]

# ---------------- OVEN
O = empty('O', (OX, 0, 0))
ocut = box('ocut', (5, 3, 8), O, (0, -1.5 - 0.05, 2.5), DGRAY, 0)
ocut.hide_render = True; ocut.display_type = 'WIRE'
o_shell = hollow('o_shell', (3.2, 2.2, 2.3), O, (0, 0, 0.12 + 1.15), CREAM, INNER, thick=0.12, open_top=False, open_front=True, bevel=0.06)
o_feet = []
for sx in (-1.4, 1.4):
    for sy in (-0.9, 0.9):
        o_feet.append(cyl('o_foot', 0.08, 0.12, O, (sx, sy, 0.06), DGRAY))
o_panel = box('o_panel', (3.2, 0.14, 0.4), O, (0, -1.17, 2.22), CREAM, 0.05)
o_dials = [cyl('o_dial%d' % i, 0.11, 0.1, o_panel, (x, -0.1, 0), DGRAY, rot=(math.pi / 2, 0, 0), bevel=0.02) for i, x in enumerate((-1.1, -0.75, 1.0))]
o_disp = box('o_disp', (0.6, 0.04, 0.18), o_panel, (0.15, -0.08, 0), GLASS, 0.02)
o_door = box('o_door', (3.2, 0.12, 1.92), O, (0, -1.17, 1.06), CREAM, 0.06)
o_glass = box('o_glass', (2.5, 0.04, 1.2), o_door, (0, -0.07, -0.05), GLASS, 0.03)
o_handle = box('o_handle', (2.4, 0.08, 0.08), o_door, (0, -0.24, 0.78), SILVER, 0.03)
o_hp1 = box('o_hp1', (0.08, 0.18, 0.08), o_door, (-1.1, -0.15, 0.78), SILVER, 0.02)
o_hp2 = box('o_hp2', (0.08, 0.18, 0.08), o_door, (1.1, -0.15, 0.78), SILVER, 0.02)
O_CUT_OBJS = [o_shell, o_panel, o_door, o_glass, o_handle, o_hp1, o_hp2, o_disp] + o_dials + o_feet
for o in O_CUT_OBJS:
    m = o.modifiers.new('cut', 'BOOLEAN')
    m.operation = 'DIFFERENCE'; m.object = ocut
    try:
        m.solver = 'EXACT'
    except Exception:
        pass
o_inner = empty('o_inner', (0, 0, 0), O)
racks = [box('o_rack1', (2.9, 1.8, 0.03), o_inner, (0, 0.05, 0.74), SILVER, 0.01),
         box('o_rack2', (2.9, 1.8, 0.03), o_inner, (0, 0.05, 1.52), SILVER, 0.01)]
oel = []
for z in (2.12, 0.32):
    for yy in (-0.35, 0.35):
        oel.append(cyl('o_el', 0.035, 2.6, o_inner, (0, yy, z), OCOIL, verts=16, rot=(0, math.pi / 2, 0)))
# foods
chick = empty('chick', (-0.78, 0.1, 0.76), o_inner)
sph('ch_dish', (0.55, 0.45, 0.04), chick, (0, 0, 0.03), SILVER)
sph('ch_body', (0.42, 0.32, 0.26), chick, (0, 0, 0.3), CHICK)
sph('ch_leg1', (0.24, 0.12, 0.12), chick, (0.34, -0.16, 0.22), CHICK)
sph('ch_leg2', (0.24, 0.12, 0.12), chick, (0.34, 0.16, 0.22), CHICK)
sph('ch_bone1', (0.06, 0.05, 0.05), chick, (0.58, -0.17, 0.24), BONE)
sph('ch_bone2', (0.06, 0.05, 0.05), chick, (0.58, 0.17, 0.24), BONE)
sph('ch_w1', (0.18, 0.08, 0.1), chick, (-0.1, -0.33, 0.3), CHICK)
sph('ch_w2', (0.18, 0.08, 0.1), chick, (-0.1, 0.33, 0.3), CHICK)
cake = empty('cake', (0.65, 0.1, 1.54), o_inner)
cyl('ck_pan', 0.44, 0.06, cake, (0, 0, 0.03), SILVER)
cyl('ck_body', 0.38, 0.3, cake, (0, 0, 0.21), CAKE, bevel=0.03)
cyl('ck_top', 0.385, 0.05, cake, (0, 0, 0.38), WHITE, bevel=0.02)
sph('ck_cherry', (0.06, 0.06, 0.06), cake, (0, 0, 0.44), CARROT)
tray = empty('tray', (0.72, 0.05, 0.76), o_inner)
box('tr_pan', (1.25, 1.35, 0.07), tray, (0, 0, 0.04), SILVER, 0.02)
random.seed(3)
for i in range(10):
    mm = [POT, CARROT, GREEN, POT][i % 4]
    sph('tr_v%d' % i, (0.11, 0.09, 0.08), tray, (random.uniform(-0.45, 0.45), random.uniform(-0.5, 0.5), 0.15), mm)
o_arrows = [make_arrow('oa%d' % i, O, 1.4) for i in range(10)]

# ---------------- score items above fryer
s_fry = empty('s_fry', (FX - 0.45, 0, 2.95))
box('s_fry_b', (0.14, 0.14, 0.75), s_fry, (0, 0, 0), GOLD, 0.03).rotation_euler = (0, 0.35, 0)
s_wing = empty('s_wing', (FX + 0.42, 0, 2.95))
sph('s_wing_b', (0.32, 0.2, 0.17), s_wing, (0, 0, 0), CHICK).rotation_euler = (0, -0.4, 0)
sph('s_wing_t', (0.16, 0.12, 0.11), s_wing, (0.32, 0, 0.12), CHICK)

# ---------------- question mark
qc = bpy.data.curves.new('q', 'FONT')
qc.body = '?'
qc.font = bpy.data.fonts.load(FONT)
qc.size = 2.6
qc.extrude = 0.12
qc.bevel_depth = 0.03
qc.align_x = 'CENTER'; qc.align_y = 'CENTER'
Q = bpy.data.objects.new('Q', qc)
S.collection.objects.link(Q)
Q.data.materials.append(YEL)
QX = (FX + 0.75 + OX - 1.6) / 2
Q.location = (QX, -0.2, 3.1)
Q.rotation_euler = (math.pi / 2, 0, 0)

# ---------------- camera
cd = bpy.data.cameras.new('cam')
cd.lens = 32
cd.sensor_width = 36
cd.sensor_fit = 'VERTICAL'
cd.sensor_height = 36 * 16 / 9 * 0.5625 * 1.0
CAM = bpy.data.objects.new('cam', cd)
S.collection.objects.link(CAM)
S.camera = CAM
cd.clip_end = 200

WIDEX = (FX - 0.75 + OX + 1.6) / 2
K = [
    (0.0, (WIDEX, 0, 1.35), 12.6, -6, 7),
    (2.3, (WIDEX, 0, 1.35), 11.8, -3, 7),
    (3.2, (FX, -0.5, 2.15), 8.6, 14, 16),
    (6.0, (FX, -0.5, 2.15), 8.2, -8, 16),
    (7.2, (FX, 0, 1.3), 5.6, -16, 16),
    (10.6, (FX, 0, 1.35), 4.8, -10, 26),
    (12.4, (FX, 0, 1.3), 4.8, -6, 26),
    (13.6, (FX, 0, 1.0), 4.6, -14, 22),
    (20.0, (FX, 0, 1.0), 4.8, 6, 20),
    (21.5, (WIDEX, 0, 1.3), 11.8, 0, 8),
    (22.7, (OX, 0, 1.25), 7.6, 10, 9),
    (30.4, (OX, 0, 1.25), 7.2, -6, 9),
    (31.5, (WIDEX, 0, 1.45), 12.2, 0, 8),
    (36.3, (WIDEX, 0, 1.45), 11.8, 3, 8),
    (37.6, (OX, 0, 1.15), 7.0, -4, 11),
    (45.6, (OX, 0, 1.15), 6.8, 6, 11),
    (46.6, (WIDEX, 0, 1.35), 12.4, 0, 7),
    (53.5, (WIDEX, 0, 1.35), 11.8, 0, 7),
    (57.2, (WIDEX, 0, 1.35), 11.2, -8, 8),
]

def sm(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def ease_out_back(x):
    x = max(0.0, min(1.0, x))
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def ramp(t, a, b):
    if b <= a:
        return 1.0 if t >= a else 0.0
    return sm((t - a) / (b - a))

def lerp(a, b, k):
    return a + (b - a) * k

def lerpv(a, b, k):
    return tuple(lerp(x, y, k) for x, y in zip(a, b))

def cam_at(t):
    for i in range(len(K) - 1):
        t0, T0, d0, a0, e0 = K[i]
        t1, T1, d1, a1, e1 = K[i + 1]
        if t0 <= t <= t1:
            k = sm((t - t0) / (t1 - t0))
            return lerpv(T0, T1, k), lerp(d0, d1, k), lerp(a0, a1, k), lerp(e0, e1, k)
    t0, T0, d0, a0, e0 = K[-1]
    return T0, d0, a0, e0

def set_cam(t):
    T, d, az, el = cam_at(t)
    az = math.radians(az); el = math.radians(el)
    T = Vector(T)
    pos = T + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    CAM.location = pos
    CAM.rotation_euler = (T - pos).to_track_quat('-Z', 'Y').to_euler()

def col(m, rgb):
    m.diffuse_color = (*rgb, 1)

# ---------------- per-frame state
F_EXP = {  # name: (obj, delta)
    'shell': (f_shell, (0, 0, 0.55)),
    'coil': (f_coil, (0, 0, 1.3)),
    'fan': (f_fan, (0, 0, 1.85)),
    'lid': (f_lid, (0, 0, 2.45)),
    'drawer': (f_drawer, (0, -1.45, 0.12)),
}
F_BASE = {k: tuple(v[0].location) for k, v in F_EXP.items()}
O_EXP = {
    'panel': (o_panel, (0, -0.3, 0.75)),
    'door': (o_door, (0, -1.0, -0.35)),
    'inner': (o_inner, (0, 0, 0.0)),
}
O_BASE = {k: tuple(v[0].location) for k, v in O_EXP.items()}
FOODS = [(chick, 38.52), (cake, 39.46), (tray, 40.24)]

def pop_scale(t, t0, dur=0.35):
    if t < t0:
        return 0.0
    return max(0.0, ease_out_back((t - t0) / dur))

def state(t):
    # ---- fryer explosion factor
    if t < 2.36:
        fe = 0.0
    elif t < 6.2:
        fe = ease_out_back((t - 2.36) / 0.55)
    elif t < 7.1:
        fe = 1 - sm((t - 6.2) / 0.9)
    elif t < 46.0:
        fe = 0.0
    elif t < 48.4:
        fe = 0.38 * ease_out_back((t - 46.0) / 0.5)
    else:
        fe = 0.38 * (1 - min(1, (t - 48.4) / 0.18))
    bob = 0.04 * math.sin(t * 2.4) if 2.9 < t < 6.2 else 0.0
    for k, (o, dlt) in F_EXP.items():
        b = F_BASE[k]
        extra = bob * (1 + list(F_EXP).index(k) * 0.3)
        o.location = (b[0] + dlt[0] * fe, b[1] + dlt[1] * fe, b[2] + dlt[2] * fe + extra)
    # fryer cut: on 6.2 -> 46.0
    fcut_on = 6.2 <= t < 46.0
    for o in F_CUT_OBJS:
        m = o.modifiers['cut']; m.show_render = fcut_on; m.show_viewport = fcut_on
    # pop overshoot at rearm
    sc = 1.0
    if 48.4 <= t < 48.9:
        x = (t - 48.4) / 0.5
        sc = 1 + 0.08 * math.sin(x * math.pi) * (1 - x)
    F.scale = (sc, sc, sc)
    # ---- coil
    heat = ramp(t, 9.1, 9.7)
    pulse = 0.08 * math.sin(t * 9) if heat > 0 else 0
    col(COIL, lerpv((0.35, 0.33, 0.32), (1.0, min(1, 0.36 + pulse), 0.04), heat))
    ring_on = 8.28 <= t < 11.0
    coil_ring.hide_render = not ring_on
    rs = pop_scale(t, 8.28, 0.3) if ring_on else 0
    coil_ring.scale = (rs, rs, 1)
    # ---- fan
    fan_hl = 10.98 <= t < 12.6
    col(FAN, (1.0, 0.85, 0.05) if fan_hl else (0.55, 0.57, 0.6))
    if t >= 10.98:
        tt = t - 10.98
        ang = 30.0 * tt if tt > 0.5 else 30.0 * tt * tt / 1.0  # accel
        f_fan.rotation_euler = (0, 0, ang)
    else:
        f_fan.rotation_euler = (0, 0, 0)
    # ---- fries color
    g = ramp(t, 14.0, 18.2)
    col(FRY, lerpv((1.0, 0.92, 0.45), (0.95, 0.56, 0.08), g))
    # ---- fryer arrows: 13.3 -> 20.3
    vis = ramp(t, 13.3, 13.7) * (1 - ramp(t, 20.0, 20.4))
    for i, a in enumerate(f_arrows):
        if vis <= 0.001:
            a.hide_render = True; [c.__setattr__('hide_render', True) for c in a.children]; continue
        a.hide_render = False
        for c in a.children: c.hide_render = False
        n = len(f_arrows)
        ring = i % 2
        ph = (i // 2) / (n / 2) * 2 * math.pi + ring * 0.5
        w = 7.5  # rad/s fast
        th = ph + w * (t - 13.3)
        R = 0.62 if ring == 0 else 0.5
        z = (0.62 if ring == 0 else 1.05) + 0.12 * math.sin(th * 2)
        a.location = (R * math.cos(th), R * math.sin(th), z)
        a.rotation_euler = (0, 0, th + math.pi / 2)
        a.scale = (vis, vis, vis)
    # ---- oven explosion & cut
    if t < 46.0:
        oe = 0.0
    elif t < 48.4:
        oe = 0.45 * ease_out_back((t - 46.0) / 0.5)
    else:
        oe = 0.45 * (1 - min(1, (t - 48.4) / 0.18))
    for k, (o, dlt) in O_EXP.items():
        b = O_BASE[k]
        o.location = (b[0] + dlt[0] * oe, b[1] + dlt[1] * oe, b[2] + dlt[2] * oe)
    ocut_on = 21.7 <= t < 46.0
    for o in O_CUT_OBJS:
        m = o.modifiers['cut']; m.show_render = ocut_on; m.show_viewport = ocut_on
    O.scale = (sc, sc, sc)
    oheat = ramp(t, 23.3, 23.9)
    col(OCOIL, lerpv((0.35, 0.33, 0.32), (1.0, 0.38 + (0.06 * math.sin(t * 7) if oheat > 0 else 0), 0.04), oheat))
    # oven arrows: 23.3 -> 31.0, and 41.9 -> 45.9
    v1 = ramp(t, 23.3, 23.8) * (1 - ramp(t, 30.6, 31.0))
    v2 = ramp(t, 41.9, 42.4) * (1 - ramp(t, 45.5, 45.9))
    v = max(v1, v2)
    for i, a in enumerate(o_arrows):
        if v <= 0.001:
            a.hide_render = True; [c.__setattr__('hide_render', True) for c in a.children]; continue
        a.hide_render = False
        for c in a.children: c.hide_render = False
        n = len(o_arrows)
        ph = i / n * 2 * math.pi
        w = 1.6  # slow
        th = ph + w * t
        # vertical loop in XZ plane around cavity (front plane y=-0.2)
        x = 1.15 * math.cos(th)
        z = 1.2 + 0.78 * math.sin(th)
        a.location = (x, -0.25, z)
        # tangent direction
        dx = -1.15 * math.sin(th); dz = 0.78 * math.cos(th)
        a.rotation_euler = (0, -math.atan2(dz, dx), 0)
        a.scale = (v, v, v)
    # foods
    for o, t0 in FOODS:
        s = pop_scale(t, t0) * (1 - ramp(t, 45.6, 46.0))
        o.scale = (s, s, s)
        for c in o.children_recursive:
            c.hide_render = s <= 0.001
    gg = ramp(t, 42.0, 45.0)
    col(CHICK, lerpv((0.86, 0.55, 0.22), (0.80, 0.42, 0.10), gg))
    # score 3D items
    for o, t0 in ((s_fry, 33.38), (s_wing, 33.6)):
        s = pop_scale(t, t0) * (1 - ramp(t, 36.0, 36.4))
        o.scale = (s, s, s)
        o.rotation_euler = (0, 0, t * 1.5)
        for c in o.children_recursive:
            c.hide_render = s <= 0.001
    # question mark
    qs = (1 - ramp(t, 2.3, 2.6)) * pop_scale(t + 0.35, 0.0, 0.5)
    Q.scale = (qs, qs, qs)
    Q.hide_render = qs <= 0.001
    Q.rotation_euler = (math.pi / 2, 0, 0.25 * math.sin(t * 3))
    set_cam(t)

# anchors (local to parents) for 2D overlays
def wpt(obj, local):
    return obj.matrix_world @ Vector(local)

def proj(p):
    v = world_to_camera_view(S, CAM, p)
    return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 3)]

def anchors():
    bpy.context.view_layer.update()
    A = {}
    A['lid'] = proj(wpt(f_lid, (0.0, 0, 0.2)))
    A['fries'] = proj(wpt(f_drawer, (0.25, -0.3, 0.9)))
    A['coil'] = proj(wpt(f_coil, (0.53, -0.0, 0)))
    A['fan'] = proj(wpt(f_fan, (-0.5, 0.0, 0)) if False else (F.matrix_world @ Vector((-0.45, 0, f_fan.location.z))))
    A['cavity'] = proj(wpt(O, (0.0, -0.2, 1.15)))
    for nm, root, hw in (('f', F, 0.75), ('o', O, 1.6)):
        A[nm + '_bc'] = proj(wpt(root, (0, 0, 0)))
        A[nm + '_bl'] = proj(wpt(root, (-hw, 0, 0)))
        A[nm + '_br'] = proj(wpt(root, (hw, 0, 0)))
        A[nm + '_bf'] = proj(wpt(root, (0, -hw * 0.7, 0)))
        A[nm + '_top'] = proj(wpt(root, (0, 0, 2.4)))
    return A

def frame_time(f):
    return f / FPS

if __name__ == '__main__':
    a, b, step = int(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
    outdir = W + '/frames'
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(W + '/anch', exist_ok=True)
    for f in range(a, b, step):
        png = '%s/%05d.png' % (outdir, f)
        if os.path.exists(png) and os.path.exists('%s/anch/%05d.json' % (W, f)):
            continue
        t = frame_time(f)
        state(t)
        A = anchors()
        S.render.filepath = png
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        json.dump(A, open('%s/anch/%05d.json' % (W, f), 'w'))
        print('FRAME', f, round(time.time() - t0, 2), flush=True)
