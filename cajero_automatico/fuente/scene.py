# Cajero automático por dentro — escena 3D (Blender Workbench, bpy en modo background)
# Uso: python3 scene.py OUTDIR F0 F1 [step]
import bpy, bmesh, math, sys, os, json, time, random
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
W, H = 1080, 1920

# ---------------------------------------------------------------- utilidades de tiempo
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def sm(x): x = cl(x); return x * x * x * (x * (6 * x - 15) + 10)
def up(t, a, b): return sm((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k
def vlerp(a, b, k): return Vector(a).lerp(Vector(b), k)

# ---------------------------------------------------------------- escena base
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'BLENDER_WORKBENCH'
S.render.resolution_x, S.render.resolution_y = W, H
S.render.resolution_percentage = 100
S.render.fps = FPS
S.render.film_transparent = True
S.view_settings.view_transform = 'Standard'
sh = S.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'studio.sl'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.3
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0
sh.cavity_valley_factor = 1.2
sh.curvature_ridge_factor = 0.6
sh.curvature_valley_factor = 0.6
sh.show_specular_highlight = True
sh.show_object_outline = False
S.display.shadow_focus = 0.6
S.display.light_direction = (0.45, -0.55, 0.75)
S.display.render_aa = 'FXAA'
VL = S.view_layers[0]
VL.use_pass_z = True

COLL = S.collection

MATS = {}
def mat(name, c, a=1.0, rough=0.4, metal=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (c[0], c[1], c[2], a)
    m.roughness = rough
    m.metallic = metal
    MATS[name] = m
    return m

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# materiales
M_METAL = mat('metal', srgb('#c9ced6'), rough=0.25, metal=0.6)
M_METAL2 = mat('metal2', srgb('#9aa2ad'), rough=0.3, metal=0.6)
M_STEEL = mat('steel', srgb('#4c5560'), rough=0.3, metal=0.7)
M_STEEL2 = mat('steel2', srgb('#2a3038'), rough=0.35, metal=0.7)
M_RUB = mat('rubber', srgb('#141518'), rough=0.85)
M_BLK = mat('plblack', srgb('#2a2e35'), rough=0.5)
M_WHT = mat('plwhite', srgb('#eef0f2'), rough=0.45)
M_GLASS = mat('glass', srgb('#7fb4ff'), a=0.28, rough=0.05)
M_SMOKE = mat('smoke', srgb('#8fb8e8'), a=0.30, rough=0.1)
M_PCB = mat('pcb', srgb('#1f8a4c'), rough=0.5)
M_CHIP = mat('chip', srgb('#121316'), rough=0.4)
M_GOLD = mat('gold', srgb('#d8a93a'), rough=0.25, metal=0.8)
M_COPPER = mat('copper', srgb('#c07a3a'), rough=0.3, metal=0.7)
M_SCREEN = mat('screen', srgb('#0d2a4a'), rough=0.2)
M_UI1 = mat('ui1', srgb('#2fd3ff'), rough=0.2)
M_UI2 = mat('ui2', srgb('#ffd23a'), rough=0.2)
M_UI3 = mat('ui3', srgb('#1b5d8f'), rough=0.2)
M_BILL = mat('bill', srgb('#4fbf72'), rough=0.7)
M_BILL2 = mat('bill2', srgb('#b5ecc0'), rough=0.7)
M_BILL3 = mat('bill3', srgb('#1f6b3a'), rough=0.7)
M_BILLSTK = mat('billstack', srgb('#2f6e44'), rough=0.8)
M_CARD = mat('card', srgb('#2b6fd6'), rough=0.35)
M_CARD2 = mat('card2', srgb('#9ec5ff'), rough=0.35)
M_PAPER = mat('paper', srgb('#f6f4ee'), rough=0.8)
M_YEL = mat('yellow', srgb('#ffd21f'), rough=0.3)
M_RED = mat('red', srgb('#e0403a'), rough=0.4)
M_GRN = mat('green', srgb('#2fbf5f'), rough=0.4)
M_CYAN = mat('cyan', srgb('#38e0ff'), rough=0.3)
M_FLOOR = mat('floor', srgb('#0c121b'), a=0.90, rough=0.2)
M_GRID = mat('grid', srgb('#24344a'), a=0.95, rough=0.5)
M_SHAD = mat('shadow', (0, 0, 0), a=0.22, rough=1)
M_BEAM = mat('beam', srgb('#fff27a'), a=0.75, rough=0.1)
M_LENS = mat('lens', srgb('#1a3550'), rough=0.05, metal=0.3)
M_ORANGE = mat('orange', srgb('#f08a24'), rough=0.4)

OBJS = []            # todos los objetos "reales" (para el espejo)
PARTS = {}           # nombre de pieza -> lista de objetos (para resaltar)

def _finish(name, bm, m, parent, part, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if mats:
        for mm in mats: me.materials.append(mm)
    else:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
    if parent is not None: o.parent = parent
    OBJS.append(o)
    if part: PARTS.setdefault(part, []).append(o)
    return o

def box(name, size, loc, m, bevel=0.004, parent=None, part=None, rot=None, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bv = min(bevel, min(size) * 0.45)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bv, segments=seg, affect='EDGES', profile=0.5)
    o = _finish(name, bm, m, parent, part)
    o.location = loc
    if rot: o.rotation_euler = rot
    return o

def cyl(name, r, depth, loc, m, axis='Z', parent=None, part=None, verts=28, bevel=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    if bevel > 0:
        edges = [e for e in bm.edges if not e.smooth or True]
        caps = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=caps, offset=min(bevel, r * 0.4, depth * 0.4), segments=2, affect='EDGES')
    for f in bm.faces: f.smooth = True
    o = _finish(name, bm, m, parent, part)
    o.location = loc
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    elif axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    return o

def sphere(name, r, loc, m, parent=None, part=None, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    for f in bm.faces: f.smooth = True
    o = _finish(name, bm, m, parent, part)
    o.location = loc
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    COLL.objects.link(e)
    e.location = loc
    if parent: e.parent = parent
    return e

def join_boxes(name, items, parent=None, part=None, mats=None):
    """items: list of (size, loc, mat_index, bevel) -> one mesh with several materials"""
    bm = bmesh.new()
    for size, loc, mi, bev in items:
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * size[0] + loc[0], v.co.y * size[1] + loc[1], v.co.z * size[2] + loc[2]))
        if bev > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bev, min(size) * 0.45), segments=1, affect='EDGES')
        for f in tmp.faces: f.material_index = mi
        me = bpy.data.meshes.new('tmp'); tmp.to_mesh(me); tmp.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    return _finish(name, bm, None, parent, part, mats=mats)

# ---------------------------------------------------------------- piso, cuadrícula, sombra
floor = box('floor', (14, 14, 0.02), (0, 0, -0.01), M_FLOOR, bevel=0)
OBJS.remove(floor)
grid_items = []
for i in range(-20, 21):
    grid_items.append(((14, 0.004, 0.002), (0, i * 0.25, 0.001), 0, 0))
    grid_items.append(((0.004, 14, 0.002), (i * 0.25, 0, 0.001), 0, 0))
grid = join_boxes('grid', grid_items, mats=[M_GRID]); OBJS.remove(grid)
shadows = []
for i, (sx, a) in enumerate([(1.25, 0.10), (1.05, 0.14), (0.9, 0.18)]):
    m = mat('shad%d' % i, (0, 0, 0), a=a)
    o = box('shadow%d' % i, (sx, sx * 0.95, 0.001), (0, 0.0, 0.003 + i * 0.001), m, bevel=0)
    OBJS.remove(o); shadows.append(o)

# ---------------------------------------------------------------- grupos (empties)
G = {}
for g in ['fp', 'crm', 'pr', 'pcb', 'top', 'sideL', 'sideR', 'back', 'vwL', 'vwR', 'vtop', 'vback',
          'door', 'rej', 'c0', 'c1', 'c2', 'c3', 'base', 'disp', 'kpm']:
    G[g] = empty('G_' + g)
G['door'].location = (-0.40, -0.33, 0)  # bisagra

# ---------------------------------------------------------------- base y bóveda
box('plinth', (0.82, 0.70, 0.06), (0, 0.01, 0.03), M_STEEL2, bevel=0.01, parent=G['base'])
box('vault_bottom', (0.80, 0.62, 0.07), (0, 0.02, 0.095), M_STEEL, bevel=0.01, parent=G['base'], part='boveda')
box('vault_L', (0.07, 0.62, 0.92), (-0.365, 0.02, 0.52), M_STEEL, bevel=0.012, parent=G['vwL'], part='boveda')
box('vault_R', (0.07, 0.62, 0.92), (0.365, 0.02, 0.52), M_STEEL, bevel=0.012, parent=G['vwR'], part='boveda')
box('vault_back', (0.66, 0.07, 0.92), (0, 0.295, 0.52), M_STEEL, bevel=0.012, parent=G['vback'], part='boveda')
box('vault_top', (0.80, 0.62, 0.07), (0, 0.02, 0.945), M_STEEL, bevel=0.01, parent=G['vtop'], part='boveda')
# refuerzos internos (nervios)
for i, z in enumerate([0.3, 0.6]):
    box('rib_L%d' % i, (0.02, 0.5, 0.03), (-0.322, 0.02, z), M_STEEL2, bevel=0.004, parent=G['vwL'], part='boveda')
    box('rib_R%d' % i, (0.02, 0.5, 0.03), (0.322, 0.02, z), M_STEEL2, bevel=0.004, parent=G['vwR'], part='boveda')
# puerta (local respecto a la bisagra en (-0.40,-0.33))
D = G['door']
box('door_slab', (0.80, 0.075, 0.90), (0.40, -0.0, 0.52), M_STEEL, bevel=0.015, parent=D, part='boveda')
box('door_inner', (0.62, 0.03, 0.72), (0.40, 0.05, 0.52), M_STEEL2, bevel=0.01, parent=D, part='boveda')
for i, z in enumerate([0.22, 0.52, 0.82]):
    cyl('hinge%d' % i, 0.018, 0.12, (0.0, -0.01, z), M_METAL2, parent=D, part='boveda')
# cerradura: dial y volante
cyl('dial_ring', 0.075, 0.02, (0.55, -0.048, 0.62), M_METAL2, axis='Y', parent=D, part='boveda', bevel=0.004, verts=40)
cyl('dial', 0.058, 0.035, (0.55, -0.06, 0.62), M_METAL, axis='Y', parent=D, part='boveda', bevel=0.006, verts=40)
cyl('dial_knob', 0.022, 0.03, (0.55, -0.085, 0.62), M_STEEL2, axis='Y', parent=D, part='boveda', verts=20)
WHEEL = empty('wheel', (0.32, -0.06, 0.42), parent=D)
cyl('wheel_hub', 0.03, 0.04, (0, -0.0, 0), M_METAL, axis='Y', parent=WHEEL, part='boveda', bevel=0.005)
for k in range(3):
    a = k * math.pi / 3
    o = box('spoke%d' % k, (0.20, 0.016, 0.016), (0, -0.01, 0), M_METAL, bevel=0.005, parent=WHEEL, part='boveda')
    o.rotation_euler = (0, a, 0)
    for sgn in (-1, 1):
        sphere('spk_ball%d%d' % (k, sgn), 0.017, (sgn * 0.1 * math.cos(a), -0.01, -sgn * 0.1 * math.sin(a)), M_METAL, parent=WHEEL, part='boveda')
# pernos (bolts) — salen por el canto derecho
BOLTS = []
for i, z in enumerate([0.25, 0.52, 0.79]):
    BOLTS.append(cyl('bolt%d' % i, 0.016, 0.10, (0.80, 0.0, z), M_METAL, axis='X', parent=D, part='boveda'))

# ---------------------------------------------------------------- casetes de billetes
CASS_Z = [0.21, 0.35, 0.49, 0.63]
for i, z in enumerate(CASS_Z):
    g = G['c%d' % i]
    items = [((0.27, 0.46, 0.012), (0, 0, -0.054), 0, 0.003),   # fondo
             ((0.012, 0.46, 0.12), (-0.129, 0, 0), 0, 0.003),   # lado
             ((0.012, 0.46, 0.12), (0.129, 0, 0), 0, 0.003),
             ((0.27, 0.012, 0.12), (0, 0.224, 0), 0, 0.003),    # atrás
             ((0.27, 0.012, 0.05), (0, -0.224, -0.035), 0, 0.003),  # frente bajo
             ((0.27, 0.46, 0.008), (0, 0.04, 0.058), 2, 0.002),  # tapa (semi)
             ((0.05, 0.02, 0.03), (0, 0.236, 0.0), 1, 0.004),   # asa
             ((0.26, 0.004, 0.02), (0, -0.231, -0.03), 3, 0.0)]  # franja amarilla
    join_boxes('cassette%d' % i, items, parent=g, part='cajas', mats=[M_BLK, M_METAL2, M_SMOKE, M_YEL]).location = (-0.165, 0.02, z)
    # fajo de billetes de canto (patrón a rayas)
    st = []
    for j in range(16):
        y = -0.17 + j * 0.019
        st.append(((0.205, 0.016, 0.088), (0, y, 0), 0, 0.002))
        st.append(((0.17, 0.0165, 0.06), (0, y, 0.0), 1, 0.0))
    join_boxes('stack%d' % i, st, parent=g, part='cajas', mats=[M_BILLSTK, M_BILL3]).location = (-0.165, 0.02, z)
    box('pusher%d' % i, (0.22, 0.012, 0.10), (-0.165, 0.18, z), M_METAL2, bevel=0.003, parent=g, part='cajas')
    # rodillo de recogida (pick) de cada casete
    cyl('pick%d' % i, 0.014, 0.21, (-0.165, -0.225, z + 0.03), M_RUB, axis='X', parent=G['disp'], part='rodillos')

# ---------------------------------------------------------------- dispensador: correas, rodillos, sensor, apilador
TX = -0.165   # centro x del camino vertical
TY = -0.245   # plano del billete
TOPZ = 0.80
for sx in (-0.10, 0.10):
    for sy, nm in ((0.027, 'b'),):
        box('belt_v_%s%d' % (nm, int(sx > 0)), (0.026, 0.006, 0.66), (TX + sx, TY + sy, 0.48), M_RUB, bevel=0.002, parent=G['disp'], part='rodillos')
    for z in [0.16, 0.30, 0.44, 0.58, 0.72]:
        for sy in (0.031,):
            cyl('roll_%d_%d_%d' % (int(sx > 0), int(z * 100), int(sy > 0)), 0.02, 0.034, (TX + sx, TY + sy, z), M_RUB, axis='X', parent=G['disp'], part='rodillos', verts=24)
        cyl('axle_%d_%d' % (int(sx > 0), int(z * 100)), 0.005, 0.07, (TX + sx, TY, z), M_METAL, axis='Y', parent=G['disp'], part='rodillos', verts=12)
# correas horizontales superiores
for sz in (-0.045, 0.045):
    box('belt_h_%d' % int(sz > 0), (0.58, 0.006, 0.02), (0.035, TY - 0.027, TOPZ + sz), M_RUB, bevel=0.002, parent=G['disp'], part='rodillos')
    box('belt_hb_%d' % int(sz > 0), (0.58, 0.006, 0.02), (0.035, TY + 0.027, TOPZ + sz), M_RUB, bevel=0.002, parent=G['disp'], part='rodillos')
ROLLERS_SPIN = []
for x in [-0.26, 0.33]:
    for sz in (-0.045, 0.045):
        ROLLERS_SPIN.append(cyl('pul_%d_%d' % (int(x * 100), int(sz > 0)), 0.024, 0.075, (x, TY, TOPZ + sz), M_RUB, axis='Y', parent=G['disp'], part='rodillos', verts=24))
# marco lateral del módulo dispensador
box('disp_frame_L', (0.012, 0.09, 0.72), (TX - 0.125, TY + 0.0, 0.48), M_METAL2, bevel=0.003, parent=G['disp'], part='rodillos')
box('disp_frame_R', (0.012, 0.09, 0.62), (TX + 0.125, TY + 0.0, 0.43), M_METAL2, bevel=0.003, parent=G['disp'], part='rodillos')
# sensor de grosor (puente en U con cabezal)
SZ = 0.72
box('sens_L', (0.035, 0.08, 0.05), (TX - 0.122, TY, SZ), M_METAL, bevel=0.005, parent=G['disp'], part='sensor')
box('sens_R', (0.035, 0.08, 0.05), (TX + 0.122, TY, SZ), M_METAL, bevel=0.005, parent=G['disp'], part='sensor')
box('sens_bridge', (0.28, 0.025, 0.035), (TX, TY + 0.048, SZ), M_METAL2, bevel=0.005, parent=G['disp'], part='sensor')
box('sens_head', (0.24, 0.02, 0.022), (TX, TY - 0.045, SZ + 0.02), M_ORANGE, bevel=0.004, parent=G['disp'], part='sensor')
cyl('sens_roll', 0.012, 0.22, (TX, TY - 0.03, SZ - 0.015), M_METAL, axis='X', parent=G['disp'], part='sensor')
BEAM = box('scan_beam', (0.22, 0.05, 0.004), (TX, TY, SZ), M_BEAM, bevel=0, parent=G['disp'])
# desviador (flap)
FLAP = box('diverter', (0.03, 0.06, 0.07), (0.18, TY, TOPZ - 0.07), M_METAL, bevel=0.004, parent=G['disp'], part='rodillos')
# motor + engranajes + correa de transmisión
cyl('motor', 0.05, 0.12, (0.17, 0.05, 0.22), M_METAL2, axis='Y', parent=G['disp'], part='rodillos', bevel=0.006)
cyl('motor_cap', 0.052, 0.02, (0.17, -0.02, 0.22), M_BLK, axis='Y', parent=G['disp'], part='rodillos')
GEARS = []
for i, (x, z, r) in enumerate([(0.17, 0.22, 0.03), (0.25, 0.30, 0.045)]):
    gg = empty('gear%d' % i, (x, -0.045, z), parent=G['disp'])
    cyl('gear_body%d' % i, r, 0.012, (0, 0, 0), M_METAL, axis='Y', parent=gg, part='rodillos', verts=32)
    nt = 12 if r < 0.04 else 16
    for k in range(nt):
        a = 2 * math.pi * k / nt
        t_ = box('tooth%d_%d' % (i, k), (0.012, 0.012, 0.012), (r * math.cos(a), 0, r * math.sin(a)), M_METAL, bevel=0.002, parent=gg, part='rodillos')
        t_.rotation_euler = (0, -a, 0)
    GEARS.append(gg)
box('drive_belt', (0.012, 0.006, 0.52), (0.28, -0.06, 0.55), M_RUB, bevel=0.002, parent=G['disp'], part='rodillos')
# apilador (ruedas con aletas)
STACKERS = []
for i, x in enumerate([0.10, 0.26]):
    sg = empty('stacker%d' % i, (x, TY + 0.0, 0.875), parent=G['disp'])
    cyl('stk_hub%d' % i, 0.012, 0.03, (0, 0, 0), M_METAL, axis='X', parent=sg, part='apilador')
    for k in range(8):
        a = 2 * math.pi * k / 8
        f = box('stk_fin%d_%d' % (i, k), (0.02, 0.004, 0.036), (0, 0.022 * math.cos(a), 0.022 * math.sin(a)), M_RUB, bevel=0.001, parent=sg, part='apilador')
        f.rotation_euler = (a + 0.5, 0, 0)
    STACKERS.append(sg)
box('presenter_tray', (0.24, 0.10, 0.008), (0.18, -0.19, 0.815), M_METAL2, bevel=0.003, parent=G['disp'], part='apilador')
box('presenter_wall', (0.24, 0.008, 0.09), (0.18, -0.135, 0.86), M_METAL2, bevel=0.002, parent=G['disp'], part='apilador')

# ---------------------------------------------------------------- caja de rechazo
R = G['rej']
items = [((0.25, 0.40, 0.01), (0, 0, -0.125), 0, 0.003), ((0.01, 0.40, 0.25), (-0.12, 0, 0), 0, 0.003),
         ((0.01, 0.40, 0.25), (0.12, 0, 0), 0, 0.003), ((0.25, 0.01, 0.25), (0, 0.195, 0), 0, 0.003),
         ((0.25, 0.01, 0.25), (0, -0.195, 0), 1, 0.003), ((0.25, 0.012, 0.03), (0, -0.2, 0.06), 2, 0.0)]
join_boxes('reject_box', items, parent=R, part='rechazo', mats=[M_BLK, M_SMOKE, M_RED]).location = (0.19, -0.02, 0.52)

# ---------------------------------------------------------------- sección superior: carcasa
box('top_panel', (0.80, 0.66, 0.025), (0, 0.01, 1.70), M_METAL, bevel=0.01, parent=G['top'], part='carcasa')
M_CASE = mat('case_side', srgb('#c9ced6'), a=1.0, rough=0.25, metal=0.6)
M_CASE_B = mat('case_back', srgb('#b5bcc6'), a=1.0, rough=0.25, metal=0.6)
box('side_L', (0.02, 0.66, 0.72), (-0.39, 0.01, 1.34), M_CASE, bevel=0.006, parent=G['sideL'], part='carcasa')
box('side_R', (0.02, 0.66, 0.72), (0.39, 0.01, 1.34), M_CASE, bevel=0.006, parent=G['sideR'], part='carcasa')
box('back_panel', (0.76, 0.02, 0.72), (0, 0.33, 1.34), M_CASE_B, bevel=0.006, parent=G['back'], part='carcasa')
# frente (panel) — grupo fp
FP = G['fp']
box('front_upper', (0.80, 0.03, 0.18), (0, -0.32, 1.61), M_METAL, bevel=0.008, parent=FP, part='frente')
box('front_lower', (0.80, 0.03, 0.30), (0, -0.32, 1.13), M_METAL, bevel=0.008, parent=FP, part='frente')
box('front_strip', (0.80, 0.032, 0.012), (0, -0.322, 1.525), M_STEEL2, bevel=0.0, parent=FP, part='frente')
box('front_sideL', (0.17, 0.03, 0.26), (-0.315, -0.32, 1.40), M_METAL, bevel=0.006, parent=FP, part='frente')
box('front_sideR', (0.17, 0.03, 0.26), (0.315, -0.32, 1.40), M_METAL, bevel=0.006, parent=FP, part='frente')
# pantalla
box('screen_bezel', (0.48, 0.04, 0.30), (0, -0.33, 1.40), M_BLK, bevel=0.01, parent=FP, part='pantalla')
box('screen_disp', (0.42, 0.006, 0.24), (0, -0.352, 1.40), M_SCREEN, bevel=0.0, parent=FP, part='pantalla')
UI = []
UI.append(box('ui_bar', (0.34, 0.004, 0.03), (0, -0.357, 1.48), M_UI3, bevel=0, parent=FP, part='pantalla'))
for i, (x, z) in enumerate([(-0.1, 1.40), (0.1, 1.40), (-0.1, 1.33), (0.1, 1.33)]):
    UI.append(box('ui_btn%d' % i, (0.15, 0.004, 0.045), (x, -0.357, z), M_UI1 if i % 2 == 0 else M_UI3, bevel=0, parent=FP, part='pantalla'))
UI.append(box('ui_dot', (0.03, 0.004, 0.03), (0.15, -0.357, 1.48), M_UI2, bevel=0, parent=FP, part='pantalla'))
box('screen_glass', (0.43, 0.004, 0.25), (0, -0.362, 1.40), M_GLASS, bevel=0.0, parent=FP, part='pantalla')
# cámara pequeña
box('cam_housing', (0.08, 0.035, 0.035), (0, -0.345, 1.62), M_BLK, bevel=0.008, parent=FP, part='camara')
cyl('cam_lens', 0.011, 0.012, (0, -0.366, 1.62), M_LENS, axis='Y', parent=FP, part='camara', verts=20)
cyl('cam_led', 0.004, 0.008, (0.025, -0.364, 1.62), M_RED, axis='Y', parent=FP, part='camara', verts=12)
# repisa del teclado (inclinada)
KP = empty('keypad', (0, -0.40, 1.15), parent=FP)
KP.rotation_euler = (math.radians(28), 0, 0)
box('kp_shelf', (0.52, 0.20, 0.03), (0, 0.02, -0.02), M_METAL2, bevel=0.01, parent=KP, part='teclado')
box('kp_base', (0.30, 0.16, 0.02), (0, 0.01, 0.0), M_STEEL2, bevel=0.006, parent=KP, part='teclado')
KEYS = []
for r_ in range(4):
    for c_ in range(4):
        x = -0.105 + c_ * 0.07 if c_ < 3 else 0.105
        x = [-0.10, -0.045, 0.01, 0.09][c_]
        y = 0.055 - r_ * 0.033
        mk = M_METAL
        if c_ == 3: mk = [M_RED, M_YEL, M_GRN, M_METAL][r_]
        k = box('key_%d_%d' % (r_, c_), (0.046 if c_ < 3 else 0.06, 0.026, 0.014), (x, y, 0.016), mk, bevel=0.005, parent=KP, part='teclado', seg=2)
        KEYS.append(k)
# módulo cifrador del teclado (EPP) detrás del panel
KPM = G['kpm']
box('epp_box', (0.26, 0.10, 0.05), (0, -0.25, 1.10), M_STEEL2, bevel=0.006, parent=KPM, part='teclado')
box('epp_chip', (0.05, 0.03, 0.012), (0.06, -0.25, 1.128), M_CHIP, bevel=0.002, parent=KPM, part='teclado')
box('epp_pcb', (0.22, 0.08, 0.006), (0, -0.25, 1.127), M_PCB, bevel=0.0, parent=KPM, part='teclado')
# ranura de billetes (en el panel)
box('cash_bezel', (0.26, 0.05, 0.06), (0.05, -0.345, 1.21), M_BLK, bevel=0.008, parent=FP, part='ranura')
box('cash_slot', (0.23, 0.052, 0.014), (0.05, -0.346, 1.21), mat('slotdark', (0.003, 0.003, 0.004)), bevel=0.0, parent=FP, part='ranura')
SHUTTER = box('cash_shutter', (0.23, 0.006, 0.014), (0.05, -0.372, 1.21), M_STEEL2, bevel=0.0, parent=FP, part='ranura')
# ranura de recibos
box('rcpt_bezel', (0.12, 0.04, 0.04), (-0.27, -0.34, 1.21), M_BLK, bevel=0.006, parent=FP, part='impresora')
box('rcpt_slot', (0.09, 0.042, 0.006), (-0.27, -0.341, 1.21), mat('slotdark', (0, 0, 0)), bevel=0.0, parent=FP, part='impresora')
# lector de tarjetas: bisel en el panel
box('card_bezel', (0.10, 0.05, 0.08), (0.29, -0.345, 1.21), M_BLK, bevel=0.01, parent=FP, part='lector')
box('card_slot', (0.066, 0.052, 0.006), (0.29, -0.347, 1.215), mat('slotdark', (0, 0, 0)), bevel=0.0, parent=FP, part='lector')
cyl('card_led', 0.004, 0.006, (0.29, -0.371, 1.185), M_GRN, axis='Y', parent=FP, part='lector', verts=12)
# módulo lector (detrás)
CRM = G['crm']
box('cr_body', (0.10, 0.20, 0.035), (0.29, -0.21, 1.195), M_SMOKE, bevel=0.004, parent=CRM, part='lector')
box('cr_top', (0.10, 0.20, 0.008), (0.29, -0.21, 1.238), M_SMOKE, bevel=0.002, parent=CRM, part='lector')
box('cr_rail_L', (0.008, 0.20, 0.05), (0.245, -0.21, 1.215), M_BLK, bevel=0.002, parent=CRM, part='lector')
box('cr_rail_R', (0.008, 0.20, 0.05), (0.335, -0.21, 1.215), M_BLK, bevel=0.002, parent=CRM, part='lector')
CONTACTS = []
for i in range(4):
    for j in range(2):
        CONTACTS.append(box('contact_%d_%d' % (i, j), (0.006, 0.012, 0.012), (0.278 + j * 0.024, -0.17 + i * 0.0, 1.226), M_GOLD, bevel=0.001, parent=CRM, part='lector'))
for i, c in enumerate(CONTACTS):
    c.location.x = 0.276 + (i % 2) * 0.012 + (i // 4) * 0.0
    c.location.y = -0.185 + (i // 2) * 0.011
cyl('cr_roll1', 0.008, 0.08, (0.29, -0.28, 1.226), M_RUB, axis='X', parent=CRM, part='lector')
cyl('cr_roll2', 0.008, 0.08, (0.29, -0.12, 1.226), M_RUB, axis='X', parent=CRM, part='lector')
box('cr_pcb', (0.10, 0.12, 0.005), (0.29, -0.16, 1.172), M_PCB, bevel=0, parent=CRM, part='lector')
# impresora de recibos
PR = G['pr']
box('pr_body', (0.15, 0.24, 0.10), (-0.27, -0.16, 1.12), M_WHT, bevel=0.01, parent=PR, part='impresora')
box('pr_head', (0.13, 0.04, 0.03), (-0.27, -0.29, 1.19), M_BLK, bevel=0.006, parent=PR, part='impresora')
cyl('pr_roll', 0.055, 0.12, (-0.27, -0.10, 1.25), M_PAPER, axis='X', parent=PR, part='impresora', bevel=0.004)
cyl('pr_core', 0.016, 0.125, (-0.27, -0.10, 1.25), M_METAL2, axis='X', parent=PR, part='impresora')
box('pr_paper', (0.09, 0.20, 0.002), (-0.27, -0.21, 1.205), M_PAPER, bevel=0, parent=PR, part='impresora', rot=(math.radians(-14), 0, 0))
cyl('pr_spindle', 0.006, 0.15, (-0.27, -0.10, 1.25), M_METAL, axis='X', parent=PR, part='impresora')
# computadora interna (placa verde con chips)
PCB = G['pcb']
pcb_items = [((0.56, 0.012, 0.36), (0, 0, 0), 0, 0.003)]
rnd = random.Random(7)
chips = [(-0.16, 0.08, 0.11, 0.11), (0.06, 0.09, 0.09, 0.07), (0.19, 0.10, 0.06, 0.06), (-0.17, -0.09, 0.08, 0.05),
         (0.02, -0.07, 0.16, 0.04), (0.19, -0.08, 0.06, 0.09), (-0.04, 0.0, 0.05, 0.05)]
for (x, z, w, h) in chips:
    pcb_items.append(((w, 0.012, h), (x, -0.01, z), 1, 0.003))
for k in range(10):
    pcb_items.append(((0.006, 0.006, 0.05), (-0.24 + k * 0.012, -0.008, -0.15), 2, 0))
for k in range(12):
    x = rnd.uniform(-0.25, 0.25); z = rnd.uniform(-0.16, 0.16)
    pcb_items.append(((0.012, 0.01, 0.006), (x, -0.009, z), 3, 0.001))
for k in range(8):   # pistas de cobre
    z = -0.03 + k * 0.012
    pcb_items.append(((0.18, 0.002, 0.002), (-0.06, -0.0065, z), 2, 0))
join_boxes('pcb_board', pcb_items, parent=PCB, part='computadora', mats=[M_PCB, M_CHIP, M_GOLD, M_WHT]).location = (0, 0.24, 1.33)
cyl('pcb_cap1', 0.012, 0.03, (0.24, 0.215, 1.42), M_STEEL2, axis='Y', parent=PCB, part='computadora')
cyl('pcb_cap2', 0.012, 0.03, (0.24, 0.215, 1.25), M_STEEL2, axis='Y', parent=PCB, part='computadora')
box('pcb_fan', (0.08, 0.02, 0.08), (0.0, 0.225, 1.44), M_BLK, bevel=0.006, parent=PCB, part='computadora')
cyl('antenna', 0.006, 0.12, (0.25, 0.26, 1.56), M_BLK, parent=PCB, part='computadora')

# ---------------------------------------------------------------- objetos animados: billetes, tarjeta, puntos
def make_bill(name, torn=False):
    items = [((0.20, 0.0016, 0.085), (0, 0, 0), 0, 0.0),
             ((0.186, 0.0018, 0.071), (0, 0, 0), 1, 0.0),
             ((0.178, 0.002, 0.063), (0, 0, 0), 0, 0.0),
             ((0.05, 0.0022, 0.05), (0.035, 0, 0), 2, 0.0),
             ((0.03, 0.0022, 0.03), (-0.06, 0, 0.0), 2, 0.0),
             ((0.02, 0.0024, 0.065), (-0.025, 0, 0), 1, 0.0)]
    o = join_boxes(name, items, mats=[M_BILL, M_BILL2, M_BILL3])
    if torn:   # esquina rota: recorta vértices de una esquina con un plano
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.06, 0, 0.0425), plane_no=(0.6, 0, 0.8), clear_outer=True)
        bm.to_mesh(me); bm.free()
    return o

BILLS = [make_bill('bill%02d' % i) for i in range(14)]
TORN = make_bill('bill_torn', torn=True)
STUCK = make_bill('bill_stuck')
ALLBILLS = BILLS + [TORN, STUCK]

CARD = empty('card', (0, 0, 0))
cb = box('card_body', (0.054, 0.0856, 0.0016), (0, 0, 0), M_CARD, bevel=0.0007, parent=CARD, seg=1)
box('card_stripe', (0.040, 0.06, 0.0002), (0.0, 0.0, 0.0009), M_CARD2, bevel=0, parent=CARD)
CHIP = box('card_chip', (0.011, 0.0095, 0.0004), (0.0, -0.025, 0.0010), M_GOLD, bevel=0.0003, parent=CARD)

DOTS = [sphere('dot%02d' % i, 0.011, (0, 0, -5), M_CYAN, seg=10) for i in range(28)]
for d in DOTS: OBJS.remove(d)
CHECK_EMPTY = empty('check_anchor')

# ---------------------------------------------------------------- espejo (reflejo en el piso)
MIRROR = {}
for o in list(OBJS):
    if o.type != 'MESH': continue
    m = bpy.data.objects.new(o.name + '_mir', o.data)
    COLL.objects.link(m)
    MIRROR[o] = m
MZ = Matrix.Scale(-1, 4, (0, 0, 1))

# ---------------------------------------------------------------- cámara
CAM = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
COLL.objects.link(CAM)
S.camera = CAM
CAM.data.sensor_fit = 'VERTICAL'
CAM.data.sensor_height = 36
CAM.data.clip_start = 0.02
CAM.data.clip_end = 60
CAM.data.dof.use_dof = True

# ---------------------------------------------------------------- guion de animación
EXPL = {  # desplazamiento con explosión = 1
    'fp': (0, -0.52, 0.10), 'crm': (0.10, -0.36, 0.10), 'kpm': (0, -0.40, 0.03), 'pr': (-0.42, -0.18, 0.14),
    'pcb': (0, 0.34, 0.24), 'top': (0, 0.02, 0.42), 'sideL': (-0.36, 0, 0.12), 'sideR': (0.36, 0, 0.12),
    'back': (0, 0.36, 0.12), 'vwL': (-0.40, 0, 0), 'vwR': (0.44, 0, 0), 'vtop': (0, 0, 0.17), 'vback': (0, 0.36, 0),
    'rej': (0.40, -0.05, 0.0),
}
for i in range(4):
    EXPL['c%d' % i] = (0.02, -0.66 - 0.0 * i, -0.06 + 0.07 * i)

# tiempos de rearmado final (clic metálico en cada uno) — usados también por el audio
REASM = {'pr': 53.30, 'pcb': 53.70, 'sideL': 54.05, 'sideR': 54.05, 'back': 54.30, 'top': 54.55,
         'vwL': 54.85, 'vwR': 54.85, 'vback': 55.10, 'vtop': 55.30}

def expl_factor(g, t):
    a = up(t, 8.9, 9.9)
    if g in ('fp', 'crm', 'kpm', 'rej'):
        a = up(t, 8.95, 9.9) * (1 - up(t, 33.0, 34.1))
    elif g.startswith('c'):
        i = int(g[1])
        a = up(t, 9.15 + 0.12 * i, 10.15 + 0.12 * i) * (1 - up(t, 32.9 + 0.12 * i, 33.9 + 0.12 * i))
    elif g in REASM:
        st = {'pr': 9.0, 'pcb': 9.1, 'top': 8.9, 'sideL': 8.95, 'sideR': 8.95, 'back': 9.05, 'vwL': 9.1,
              'vwR': 9.1, 'vtop': 9.0, 'vback': 9.2}[g]
        e = REASM[g]
        a = up(t, st, st + 1.0) * (1 - up(t, e - 0.45, e))
    return a

def door_angle(t):
    opn = up(t, 9.0, 9.9)
    cls = up(t, 55.2, 55.95)
    return math.radians(-112) * opn * (1 - cls)

def bolt_out(t):
    # pernos retraídos durante la apertura, extendidos al cerrar
    return 1 - up(t, 8.85, 9.05) + up(t, 55.95, 56.15)

# ----- trayectoria de billete
def bill_path(s, k_cass=1, end='bundle', idx=0):
    """s en [0,1]: posición y rotación de un billete."""
    zc = CASS_Z[k_cass] + 0.0
    pts = [Vector((TX, -0.10, zc)), Vector((TX, TY, zc + 0.0)), Vector((TX, TY, TOPZ)), Vector((0.18, TY, TOPZ))]
    if end == 'bundle':
        pts.append(Vector((0.18, -0.205 + 0.005 * idx, 0.862)))
    else:  # rechazo
        pts.append(Vector((0.19, TY, TOPZ - 0.06)))
        pts.append(Vector((0.19, -0.05 + 0.01 * idx, 0.43 + 0.005 * idx)))
    L = [0]
    for i in range(1, len(pts)): L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    d = cl(s) * L[-1]
    for i in range(1, len(pts)):
        if d <= L[i] or i == len(pts) - 1:
            k = (d - L[i - 1]) / max(1e-6, L[i] - L[i - 1])
            p = pts[i - 1].lerp(pts[i], cl(k))
            break
    rot = (0, 0, 0)
    if end != 'bundle' and d > L[4]:
        rot = (math.radians(90) * cl((d - L[4]) / (L[-1] - L[4])), 0, 0)
    return p, rot

# horario de billetes: (inicio, duración, casete, destino, índice en fajo, objeto)
SCHED = []
def add_bill(o, t0, dur, k, end, idx, t_end=None):
    SCHED.append(dict(o=o, t0=t0, dur=dur, k=k, end=end, idx=idx, t_end=t_end))

# gancho (0–3 s): cámara lenta, billetes uno a uno, luego se reinician
for i in range(5):
    add_bill(BILLS[i], -1.2 + i * 0.85, 4.5, 1 + (i % 3), 'bundle', i, t_end=8.0)
# 3–8 s: un par más a velocidad normal
for i in range(3):
    add_bill(BILLS[5 + i], 4.2 + i * 0.9, 2.2, 2, 'bundle', 5 + i, t_end=8.0)
# "Entonces empieza la magia" 34.4–41: rodillos sacan billetes uno por uno (cámara lenta en 35–37)
mt = [34.6, 35.5, 36.6, 37.5, 38.4, 39.3, 40.2]
for i, t0 in enumerate(mt):
    add_bill(BILLS[i], t0, 3.0 if t0 < 38 else 2.4, i % 4, 'bundle', i, t_end=52.9)
# 41.4–45.3: dos pegados + uno roto -> rechazo
add_bill(BILLS[7], 41.35, 3.6, 2, 'reject', 0, t_end=60)
add_bill(STUCK, 41.35, 3.6, 2, 'reject', 1, t_end=60)
add_bill(TORN, 42.7, 2.6, 1, 'reject', 2, t_end=60)
add_bill(BILLS[8], 43.4, 2.2, 3, 'bundle', 7, t_end=52.9)

def bundle_pose(t):
    """fajo: 45.6 se junta, 47.9 sale por la ranura, 51.9 se lo traga de vuelta."""
    base = Vector((0.18, -0.19, 0.862))
    up_k = up(t, 46.4, 47.5)
    out_k = up(t, 47.6, 48.7)
    back_k = up(t, 51.85, 52.7)
    # recorrido: subir dentro del cajero hasta la ranura (x 0.05, z 1.21), girar a plano y salir hacia -y
    p1 = Vector((0.05, -0.22, 1.21))
    p2 = Vector((0.05, -0.43, 1.21))
    if up_k < 1:
        p = base.lerp(p1, up_k); rx = math.radians(90) * up_k
    else:
        p = p1.lerp(p2, out_k); rx = math.radians(90)
    if back_k > 0:
        p = p2.lerp(Vector((0.05, -0.16, 1.21)), back_k)
    return p, rx

# ---------------------------------------------------------------- cámara (claves)
CK = [  # t, loc, target, lens, fstop
    (0.00, (0.25, -1.75, 0.75), (-0.14, -0.24, 0.68), 26, 4.0),
    (0.55, (0.02, -0.92, 0.74), (-0.15, -0.245, 0.70), 26, 2.8),
    (1.80, (-0.06, -0.84, 0.76), (-0.12, -0.245, 0.72), 26, 2.4),
    (3.00, (0.10, -0.90, 0.82), (-0.08, -0.24, 0.74), 26, 2.8),
    (4.80, (0.90, -1.85, 1.20), (0.0, 0.0, 0.85), 28, 5.6),
    (7.60, (1.30, -1.70, 1.15), (0.0, 0.0, 0.86), 28, 5.6),
    (9.70, (1.75, -2.75, 1.35), (0.0, -0.25, 0.92), 28, 6.0),
    (10.70, (0.35, -2.10, 1.65), (0.0, -0.85, 1.45), 30, 4.0),
    (12.00, (0.95, -1.55, 1.55), (0.36, -0.72, 1.30), 30, 4.0),
    (13.40, (0.20, -1.65, 1.62), (0.0, -0.92, 1.24), 30, 4.0),
    (15.30, (0.35, -0.25, 1.85), (0.0, 0.58, 1.55), 28, 4.0),
    (16.90, (1.55, -2.10, 1.00), (0.0, -0.10, 0.62), 28, 5.6),
    (18.10, (1.45, -2.20, 0.95), (0.0, -0.15, 0.58), 28, 5.6),
    (19.40, (0.55, -1.85, 0.95), (-0.12, -0.62, 0.45), 30, 4.0),
    (20.60, (0.75, -1.95, 1.45), (0.30, -0.78, 1.28), 30, 4.0),
    (21.60, (0.55, -1.20, 1.45), (0.32, -0.75, 1.27), 30, 3.0),
    (22.90, (0.75, -1.05, 1.50), (0.38, -0.58, 1.30), 30, 3.0),
    (23.90, (0.12, -1.45, 1.72), (0.0, -0.95, 1.23), 30, 3.2),
    (27.30, (0.02, -1.50, 1.70), (0.0, -0.95, 1.23), 30, 3.2),
    (28.60, (0.60, -0.70, 1.85), (0.05, 0.50, 1.70), 26, 5.0),
    (30.60, (0.55, -0.75, 2.00), (0.10, 0.55, 2.35), 26, 5.0),
    (32.60, (0.55, -0.75, 1.90), (0.08, 0.55, 2.05), 26, 5.0),
    (34.40, (0.25, -1.00, 0.62), (-0.10, -0.245, 0.55), 26, 3.0),
    (36.60, (0.10, -0.85, 0.62), (-0.14, -0.245, 0.60), 26, 2.8),
    (39.20, (0.02, -0.78, 0.80), (-0.16, -0.245, 0.72), 26, 2.6),
    (41.40, (0.35, -1.15, 0.85), (0.03, -0.22, 0.66), 26, 3.2),
    (44.80, (0.45, -1.10, 0.70), (0.12, -0.18, 0.60), 26, 3.2),
    (46.20, (0.50, -1.05, 1.00), (0.15, -0.22, 0.88), 28, 3.2),
    (48.50, (0.35, -1.05, 1.38), (0.05, -0.40, 1.20), 28, 3.2),
    (52.40, (0.25, -1.00, 1.32), (0.05, -0.32, 1.19), 28, 3.2),
    (53.60, (1.40, -2.60, 1.30), (0.0, 0.0, 0.88), 28, 6.0),
    (56.90, (-0.95, -2.55, 1.20), (0.0, 0.0, 0.85), 29, 6.0),
    (60.60, (-0.55, -2.15, 1.05), (0.0, 0.0, 0.85), 30, 6.0),
]

def cam_at(t):
    if t <= CK[0][0]: a = b = CK[0]; k = 0
    elif t >= CK[-1][0]: a = b = CK[-1]; k = 0
    else:
        for i in range(1, len(CK)):
            if t <= CK[i][0]:
                a, b = CK[i - 1], CK[i]; break
        k = (t - a[0]) / (b[0] - a[0])
    # transición suave con un poco de inercia (mantiene movimiento)
    ke = ss(k) * 0.85 + k * 0.15
    loc = vlerp(a[1], b[1], ke)
    tgt = vlerp(a[2], b[2], ke)
    lens = lerp(a[3], b[3], ke)
    fst = lerp(a[4], b[4], ke)
    # deriva continua (nunca quieto)
    loc += Vector((0.025 * math.sin(t * 0.7), 0.015 * math.sin(t * 0.53 + 1), 0.015 * math.sin(t * 0.61 + 2)))
    return loc, tgt, lens, fst

def set_cam(t):
    loc, tgt, lens, fst = cam_at(t)
    CAM.location = loc
    d = tgt - loc
    CAM.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    CAM.data.lens = lens
    CAM.data.dof.focus_distance = d.length
    CAM.data.dof.aperture_fstop = fst * 1.6
    return loc, tgt

# ---------------------------------------------------------------- resaltado / brillo
# (pieza, inicio, fin)
HL = [('pantalla', 10.80, 11.70), ('lector', 11.70, 13.05), ('teclado', 13.10, 15.00), ('computadora', 15.45, 16.60),
      ('boveda', 17.55, 18.85), ('cajas', 18.85, 20.70), ('lector', 21.20, 22.95), ('teclado', 23.20, 27.95),
      ('computadora', 28.30, 33.60), ('rodillos', 36.10, 38.85), ('sensor', 38.90, 41.30), ('rechazo', 43.55, 45.55),
      ('apilador', 45.60, 47.80), ('ranura', 47.85, 49.10), ('ranura', 51.70, 52.95)]

def hl_at(t):
    for p, a, b in HL:
        if a <= t < b: return p, min(1, (t - a) / 0.25, (b - t) / 0.25)
    return None, 0

# ---------------------------------------------------------------- estado por fotograma
GLOW_Y = {}   # obj -> intensidad (canal amarillo)
GLOW_C = {}   # obj -> intensidad (canal cian)
CAS_ALPHA = {}

def mat_alpha(m, a):
    c = m.diffuse_color
    m.diffuse_color = (c[0], c[1], c[2], a)

def apply(t):
    GLOW_Y.clear(); GLOW_C.clear()
    # grupos
    for g, off in EXPL.items():
        f = expl_factor(g, t)
        G[g].location = Vector(off) * f
    # flotación suave de las piezas explotadas
    for g in EXPL:
        f = expl_factor(g, t)
        h = hash(g) % 7
        G[g].location.z += f * 0.012 * math.sin(t * 1.3 + h)
    # puerta
    D.location = (-0.40, -0.33, 0)
    D.rotation_euler = (0, 0, door_angle(t))
    D.location.y += -0.25 * up(t, 9.4, 10.1) * (1 - up(t, 54.9, 55.5))
    D.location.x += -0.12 * up(t, 9.4, 10.1) * (1 - up(t, 54.9, 55.5))
    WHEEL.rotation_euler = (0, -2.4 * up(t, 8.85, 9.2) + 2.4 * up(t, 55.9, 56.3), 0)
    bo = bolt_out(t)
    for b in BOLTS: b.location.x = 0.80 + 0.03 * cl(bo) - 0.03
    # puerta transparente cuando la cámara la atraviesa (gancho) y luego visible
    da = 1.0 - 0.92 * up(t, 0.15, 0.45) + 0.6 * up(t, 3.2, 5.0) + 0.32 * up(t, 7.6, 8.8)
    mat_alpha(M_STEEL, 1.0)
    # carcasa semitransparente para ver por dentro
    ca = 1.0 - 0.72 * up(t, 3.5, 5.0) + 0.0
    ca = cl(ca, 0.28, 1.0)
    if t > 53.0: ca = lerp(0.28, 1.0, up(t, 55.6, 56.6))
    mat_alpha(M_CASE, ca); mat_alpha(M_CASE_B, ca)
    for o in D.children_recursive:
        pass
    DOOR_ALPHA[0] = cl(da, 0.08, 1.0)
    # rodillos girando
    spin = 0.0
    run = (up(t, -1, 0) * (1 - up(t, 7.8, 8.8))) + up(t, 34.3, 34.7) * (1 - up(t, 49.0, 49.6)) + up(t, 51.6, 51.8) * (1 - up(t, 52.9, 53.2))
    slow = 0.35 if (t < 3.0 or 35.0 < t < 37.4) else 1.0
    ang = t * 9.0 * slow * cl(run)
    for o in ROLLERS_SPIN: o.rotation_euler = (math.pi / 2, ang, 0)
    for gg in GEARS: gg.rotation_euler = (0, ang * (1 if gg.name == 'gear0' else -0.66), 0)
    for sg in STACKERS: sg.rotation_euler = (ang * 1.4 * cl(up(t, 34.3, 35) + up(t, -1, 0)), 0, 0)
    # flap
    FLAP.rotation_euler = (0, math.radians(35) * (up(t, 42.6, 42.9) * (1 - up(t, 45.4, 45.7))), 0)
    # billetes
    for o in ALLBILLS: o.location = (0, 0, -9); o.rotation_euler = (0, 0, 0)
    for b in SCHED:
        o = b['o']
        if t < b['t0'] or (b['t_end'] is not None and t >= b['t_end']): continue
        if o.location.z > -8 and b['t0'] < 30 and t > 30: pass
        s = (t - b['t0']) / b['dur']
        sl = s
        p, rot = bill_path(sl, b['k'], b['end'], b['idx'])
        if b['o'] is STUCK: p = p + Vector((0.012, -0.004, 0.006))
        if b['end'] == 'bundle' and s >= 1.0 and t > 45.6:
            bp, rx = bundle_pose(t)
            p = bp + Vector((0, 0, 0)) + (Vector((0, 0, -0.004 * b['idx'])) if rx > 0.5 else Vector((0, 0.005 * b['idx'], 0)))
            if rx > 0.1:
                off = 0.0045 * b['idx']
                p = bp + Vector((0, off * math.cos(rx), -off * math.sin(rx) * 0 - off))
                o.rotation_euler = (rx, 0, 0)
            else:
                o.rotation_euler = rot
        else:
            o.rotation_euler = rot
        o.location = p
        if abs(p.z - SZ) < 0.06 and abs(p.y - TY) < 0.01:
            GLOW_Y[o] = max(GLOW_Y.get(o, 0), 0.45 * (1 - abs(p.z - SZ) / 0.06))
    # haz del escáner: visible en gancho y en 38.9–41.3 (y siempre tenue cuando corre)
    scan = cl(up(t, -1, 0) * (1 - up(t, 3.3, 3.8)) + up(t, 34.4, 34.8) * (1 - up(t, 45.7, 46.2)))
    BEAM.scale = (1, 1, 1) if scan > 0.02 else (0.001, 0.001, 0.001)
    BEAM.location.z = SZ + 0.012 * math.sin(t * 6.0)
    if scan > 0.02:
        GLOW_Y[BEAM] = scan * (1.0 if (t < 3.3 or 38.9 < t < 41.3) else 0.6)
        # destello rojo/amarillo cuando detecta pegados (43.0)
        if 42.9 < t < 43.5: GLOW_Y[BEAM] = 1.6
    # pantalla: brillo tenue cian
    for o in UI: GLOW_C[o] = 0.35
    # tarjeta: entra 20.96–21.9
    k_in = up(t, 20.95, 21.95) * (1 - up(t, 57.0, 57.1) * 0)
    card_vis = 20.5 < t < 33.0
    if card_vis:
        crm_off = G['crm'].location
        fp_off = G['fp'].location
        p_out = Vector((0.29, -0.52, 1.215)) + fp_off
        p_slot = Vector((0.29, -0.33, 1.215)) + fp_off
        p_in = Vector((0.29, -0.16, 1.215)) + crm_off
        if k_in < 0.5: p = p_out.lerp(p_slot, k_in * 2)
        else: p = p_slot.lerp(p_in, (k_in - 0.5) * 2)
        p += Vector((0, 0, 0.002 * math.sin(t * 3))) * (1 - k_in)
        CARD.location = p
        CARD.rotation_euler = (0, 0, 0)
        chipg = up(t, 22.05, 22.3) * (1 - up(t, 23.2, 23.6))
        if chipg > 0.01:
            GLOW_Y[CHIP] = 1.4 * chipg
            for c in CONTACTS: GLOW_Y[c] = 1.1 * chipg
    else:
        CARD.location = (0, 0, -9)
    # teclado: 4 pulsaciones 23.6–24.4 + cifrado
    presses = [23.60, 23.80, 24.00, 24.20]
    for k in KEYS: k.location.z = 0.016
    for i, tp in enumerate(presses):
        kk = KEYS[[5, 2, 9, 4][i]]
        pr_ = cl(1 - abs(t - tp - 0.06) / 0.09)
        kk.location.z = 0.016 - 0.006 * pr_
        if pr_ > 0: GLOW_Y[kk] = 1.2 * pr_
    # puntitos de datos
    for d in DOTS: d.location = (0, 0, -9)
    kp_w = KP.matrix_world @ Vector((0.0, 0.0, 0.02))
    epp_w = G['kpm'].matrix_world @ Vector((0, -0.25, 1.13)) if False else (Vector((0, -0.25, 1.13)) + G['kpm'].location)
    pcb_w = Vector((0, 0.22, 1.33)) + G['pcb'].location
    ant_w = Vector((0.25, 0.26, 1.64)) + G['pcb'].location
    sky = ant_w + Vector((0.0, 0.10, 1.4))
    def stream(A, B, t0, t1, n, color, lift=0.0):
        if not (t0 <= t <= t1 + 0.8): return
        for i in range(n):
            s = (t - t0) / 0.8 - i * 0.18
            if 0 <= s <= 1 and t <= t1 + 0.8:
                if t > t1 and (t - t1) / 0.8 > s: pass
                d = DOTS[(i + int(t0 * 7)) % len(DOTS)]
                p = A.lerp(B, s)
                p.z += lift * math.sin(math.pi * s)
                d.location = p
                (GLOW_Y if color == 'y' else GLOW_C)[d] = 1.3
    # tarjeta -> computadora (cian) 22.3–23.0
    stream(Vector((0.29, -0.16, 1.22)) + G['crm'].location, pcb_w, 22.35, 23.0, 6, 'c', 0.06)
    # clave cifrada: teclado -> computadora (amarillo) 26.4–27.9
    stream(kp_w, pcb_w, 26.4, 27.6, 10, 'y', 0.10)
    # computadora -> banco (cian, hacia arriba) 28.6–31.4
    stream(pcb_w, ant_w, 28.6, 29.0, 5, 'c', 0.0)
    stream(ant_w, sky, 29.0, 31.4, 12, 'c', 0.0)
    # respuesta (amarillo, hacia abajo) 32.2–33.4
    stream(sky, ant_w, 32.15, 33.0, 8, 'y', 0.0)
    CHECK_EMPTY.location = ant_w + Vector((0, 0, 0.18))
    # destello en la caja de rechazo
    if 44.95 < t < 45.5:
        for o in PARTS['rechazo']: GLOW_Y[o] = 1.4 * (1 - (t - 44.95) / 0.55)

DOOR_ALPHA = [1.0]
DOOR_OBJS = [o for o in D.children_recursive if o.type == 'MESH']
M_DOOR = mat('steel_door', srgb('#4c5560'), rough=0.3, metal=0.7)
M_DOOR2 = mat('steel_door2', srgb('#2a3038'), rough=0.35, metal=0.7)
M_DOORM = mat('metal_door', srgb('#c9ced6'), rough=0.25, metal=0.6)
M_DOORM2 = mat('metal2_door', srgb('#9aa2ad'), rough=0.3, metal=0.6)
for o in DOOR_OBJS:
    m = o.data.materials[0]
    o.data.materials[0] = {M_STEEL: M_DOOR, M_STEEL2: M_DOOR2, M_METAL: M_DOORM, M_METAL2: M_DOORM2}.get(m, m)

def post_apply(t):
    a = DOOR_ALPHA[0]
    for m in (M_DOOR, M_DOOR2, M_DOORM, M_DOORM2): mat_alpha(m, a)
    hide_t = a < 0.12
    for o in DOOR_OBJS:
        o.hide_render = hide_t
        if o in MIRROR: MIRROR[o].hide_render = hide_t

def update_mirror():
    bpy.context.view_layer.update()
    for o, m in MIRROR.items():
        m.matrix_world = MZ @ o.matrix_world

# ---------------------------------------------------------------- pases
HL_COLOR = None
def setup_main():
    S.display.shading.light = 'STUDIO'
    S.display.shading.color_type = 'MATERIAL'
    S.display.shading.show_shadows = True
    S.display.shading.show_cavity = True
    S.display.shading.show_specular_highlight = True
    S.display.render_aa = 'FXAA'
    CAM.data.dof.use_dof = True
    floor.hide_render = False; grid.hide_render = False
    for s_ in shadows: s_.hide_render = False
    for m in MIRROR.values(): m.hide_render = False
    VL.use_pass_z = True
    S.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    S.render.image_settings.color_depth = '16'
    S.render.image_settings.exr_codec = 'ZIP'

def setup_glow(t):
    S.display.shading.light = 'FLAT'
    S.display.shading.color_type = 'OBJECT'
    S.display.shading.show_shadows = False
    S.display.shading.show_cavity = False
    S.display.shading.show_specular_highlight = False
    S.display.render_aa = 'FXAA'
    CAM.data.dof.use_dof = False
    floor.hide_render = True; grid.hide_render = True
    for s_ in shadows: s_.hide_render = True
    for m in MIRROR.values(): m.hide_render = True
    VL.use_pass_z = False
    S.render.image_settings.media_type = 'IMAGE'
    S.render.image_settings.file_format = 'PNG'
    S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.color_depth = '8'
    part, hk = hl_at(t)
    hlset = set(PARTS.get(part, [])) if part else set()
    if part == 'apilador':
        hlset |= set(o for o in ALLBILLS if o.location.z > 0.84)
    for o in OBJS + DOTS:
        if o.type != 'MESH': continue
        r = hk if o in hlset else 0.0
        gy = GLOW_Y.get(o, 0.0); gc = GLOW_C.get(o, 0.0)
        o.color = (cl(r), cl(gy / 1.6), cl(gc / 1.6), 1.0)
    # objetos transparentes: no deben tapar en el pase de brillo
    for o in DOOR_OBJS:
        if DOOR_ALPHA[0] < 0.6: o.hide_render = True
    for nm in ('screen_glass', 'cr_body', 'cr_top', 'side_L', 'side_R', 'back_panel'):
        ob = bpy.data.objects[nm]
        if nm.startswith('side') or nm == 'back_panel':
            ob.hide_render = M_CASE.diffuse_color[3] < 0.9
        else:
            ob.hide_render = True

def restore_after_glow():
    for nm in ('screen_glass', 'cr_body', 'cr_top', 'side_L', 'side_R', 'back_panel'):
        bpy.data.objects[nm].hide_render = False

# ---------------------------------------------------------------- anclas para etiquetas (proyección 2D)
ANCH = {
    'pantalla': lambda: bpy.data.objects['screen_bezel'].matrix_world @ Vector((0.20, 0, 0.12)),
    'lector': lambda: bpy.data.objects['card_bezel'].matrix_world @ Vector((0.04, 0, 0.03)),
    'teclado': lambda: KP.matrix_world @ Vector((-0.12, 0.0, 0.03)),
    'computadora': lambda: bpy.data.objects['pcb_board'].matrix_world @ Vector((0.2, -0.01, 0.12)),
    'boveda': lambda: bpy.data.objects['vault_R'].matrix_world @ Vector((0.03, -0.25, 0.30)),
    'cajas': lambda: bpy.data.objects['cassette3'].matrix_world @ Vector((-0.12, -0.2, 0.05)),
    'rodillos': lambda: bpy.data.objects['belt_v_b0'].matrix_world @ Vector((0, 0, 0.0)),
    'sensor': lambda: bpy.data.objects['sens_L'].matrix_world @ Vector((-0.01, 0, 0.02)),
    'rechazo': lambda: bpy.data.objects['reject_box'].matrix_world @ Vector((0.11, -0.2, 0.0)),
    'apilador': lambda: STACKERS[1].matrix_world @ Vector((0, 0, 0.03)),
    'ranura': lambda: bpy.data.objects['cash_bezel'].matrix_world @ Vector((0.12, -0.02, 0.0)),
    'impresora': lambda: bpy.data.objects['pr_roll'].matrix_world @ Vector((0, 0, 0)),
    'camara': lambda: bpy.data.objects['cam_housing'].matrix_world @ Vector((0.04, 0, 0)),
    'chip': lambda: CHIP.matrix_world @ Vector((0, 0, 0)),
    'check': lambda: CHECK_EMPTY.matrix_world.translation,
    'centro': lambda: Vector((0, 0, 0.85)),
    'kpad': lambda: KP.matrix_world @ Vector((0.0, 0.0, 0.03)),
}

def anchors():
    out = {}
    for k, f in ANCH.items():
        p = f()
        c = world_to_camera_view(S, CAM, p)
        out[k] = [round(c.x * W, 1), round((1 - c.y) * H, 1), round(c.z, 3)]
    return out

# ---------------------------------------------------------------- render
def render_frame(fr, outdir, do_render=True):
    t = fr / FPS
    apply(t)
    post_apply(t)
    set_cam(t)
    update_mirror()
    an = anchors()
    if not do_render: return an
    setup_main()
    post_apply(t)
    S.render.filepath = os.path.join(outdir, 'm_%05d.exr' % fr)
    bpy.ops.render.render(write_still=True)
    setup_glow(t)
    S.render.filepath = os.path.join(outdir, 'g_%05d.png' % fr)
    bpy.ops.render.render(write_still=True)
    restore_after_glow()
    return an

if __name__ == '__main__':
    outdir = sys.argv[1]; f0 = int(sys.argv[2]); f1 = int(sys.argv[3])
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    only_anchors = os.environ.get('ANCHORS_ONLY') == '1'
    os.makedirs(outdir, exist_ok=True)
    allan = {}
    for fr in range(f0, f1, step):
        if not only_anchors and os.path.exists(os.path.join(outdir, 'g_%05d.png' % fr)):
            continue
        t0 = time.time()
        an = render_frame(fr, outdir, not only_anchors)
        allan[fr] = an
        if not only_anchors:
            json.dump(an, open(os.path.join(outdir, 'a_%05d.json' % fr), 'w'))
            print('frame', fr, 'time %.2f' % (time.time() - t0), flush=True)
    if only_anchors:
        json.dump(allan, open(os.path.join(outdir, 'anchors.json'), 'w'))
