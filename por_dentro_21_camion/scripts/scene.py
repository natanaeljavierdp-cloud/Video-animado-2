# Por Dentro 21 - Camion de basura compactador de carga trasera
# Blender (bpy) Workbench. Construye la escena y renderiza fotogramas por tiempo.
import bpy, bmesh, math, json, sys, os, time
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else '/tmp/out'
F0 = int(sys.argv[sys.argv.index('--f0') + 1]) if '--f0' in sys.argv else 0
F1 = int(sys.argv[sys.argv.index('--f1') + 1]) if '--f1' in sys.argv else 1
STEP = int(sys.argv[sys.argv.index('--step') + 1]) if '--step' in sys.argv else 1
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'BLENDER_WORKBENCH'
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.resolution_percentage = 100
S.render.film_transparent = True
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA'
S.view_settings.view_transform = 'Standard'
sh = S.display.shading
sh.light = 'STUDIO'
sh.color_type = 'OBJECT'
sh.show_shadows = True
sh.shadow_intensity = 0.55
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0
sh.cavity_valley_factor = 1.0
sh.curvature_ridge_factor = 0.6
sh.curvature_valley_factor = 0.8
sh.show_specular_highlight = False
S.display.light_direction = (0.45, -0.35, 0.82)
S.display.shadow_shift = 0.1
S.display.shadow_focus = 0.9
S.display.render_aa = '5'
S.view_settings.exposure = 0.55

def lin(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (c[0], c[1], c[2], a)

C = dict(green='#10A84A', greendk='#0B8A3B', white='#F1F4F6', cab='#EEF2F5', orange='#FF7A12',
         steel='#3F74A8', chrome='#C8D0D8', rod='#EEF3F8', pumpd='#3A4049', amber='#FFB21E',
         bagk='#1C1F25', bagb='#1F6FE0', bagg='#4CC84A', red='#E8282B', yellow='#FFD21A',
         cyan='#22D3EE', tire='#16181C', rim='#9AA4AE', rail='#2C313A', glass='#1D3B5C',
         road='#1C2533', side='#2C3A4E', curb='#3B4C63', floor='#121B29', grid='#1F3B55',
         dirt='#6B5A3C', mound='#86704B', mound2='#7A653F', trunk='#7A5230', leaf='#2FA552',
         hopper='#4A525D', dark='#23272E', lamp='#22D3EE', redl='#E8282B', ambl='#FFB21E')

OBJS = {}
BASE = {}   # name -> (group, local matrix)
COL0 = {}

def link(ob):
    S.collection.objects.link(ob)
    return ob

def mk_obj(name, me, color, group=None, smooth=False, bevel=0.0, segs=2, harden=True):
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    link(ob)
    ob.color = lin(color) if isinstance(color, str) else color
    COL0[name] = tuple(ob.color)
    if bevel > 0:
        m = ob.modifiers.new('bv', 'BEVEL')
        m.width = bevel
        m.segments = segs
        m.limit_method = 'ANGLE'
        if harden:
            for p in me.polygons:
                p.use_smooth = True
            m.harden_normals = True
    OBJS[name] = ob
    BASE[name] = (group, ob.matrix_world.copy())
    return ob

def set_base(name, M):
    g = BASE[name][0]
    BASE[name] = (g, M)
    OBJS[name].matrix_world = M

def box_mesh(sx, sy, sz):
    me = bpy.data.meshes.new('m')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    bm.to_mesh(me); bm.free()
    return me

def box(name, lo, hi, color, group=None, bevel=0.04):
    sx, sy, sz = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
    me = box_mesh(sx, sy, sz)
    ob = mk_obj(name, me, color, group, bevel=min(bevel, 0.45 * min(sx, sy, sz)))
    set_base(name, Matrix.Translation(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)))
    return ob

def prism(name, prof, y0, y1, color, group=None, bevel=0.04):
    # prof: list of (x,z) polygon (ccw seen from -y)
    me = bpy.data.meshes.new('m')
    bm = bmesh.new()
    vs0 = [bm.verts.new((x, y0, z)) for x, z in prof]
    vs1 = [bm.verts.new((x, y1, z)) for x, z in prof]
    bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = mk_obj(name, me, color, group, bevel=bevel)
    return ob

def cyl_mesh(r, h, n=24, z0=0.0, half=False, r2=None):
    me = bpy.data.meshes.new('m')
    bm = bmesh.new()
    r2 = r if r2 is None else r2
    if not half:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r2, depth=h)
        for v in bm.verts:
            v.co.z += h / 2 + z0
    else:
        # open half tube (open toward -y), with thickness
        ri = r * 0.82
        ring_o, ring_i = [], []
        for k in range(n + 1):
            a = math.pi * k / n  # 0..pi -> y >= 0 side
            ring_o.append((r * math.cos(a), r * math.sin(a)))
            ring_i.append((ri * math.cos(a), ri * math.sin(a)))
        prof = ring_o + ring_i[::-1]
        b0 = [bm.verts.new((x, y, z0)) for x, y in prof]
        b1 = [bm.verts.new((x, y, z0 + h)) for x, y in prof]
        m = len(prof)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((b0[i], b0[j], b1[j], b1[i]))
        # end caps (half discs) as rings
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me

def cyl(name, r, h, color, group=None, n=24, half=False, r2=None):
    return mk_obj(name, cyl_mesh(r, h, n, half=half, r2=r2), color, group)

def blob_mesh():
    me = bpy.data.meshes.new('bag')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for _ in range(2):
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
    # push towards rounded cube
    for v in bm.verts:
        p = v.co
        q = Vector((p.x, p.y, p.z))
        s = q.normalized() * 0.5
        v.co = q.lerp(s, 0.55)
        if v.co.z > 0.3:  # knot pinch at top
            v.co.x *= 0.85; v.co.y *= 0.85
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me

BAGME = blob_mesh()
KNOT = bpy.data.meshes.new('knot')
_bm = bmesh.new(); bmesh.ops.create_cone(_bm, cap_ends=True, segments=10, radius1=0.12, radius2=0.03, depth=0.18)
_bm.to_mesh(KNOT); _bm.free()

def look_rot(d):
    d = Vector(d).normalized()
    return Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()

def place_cyl(ob, p0, p1, length=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length if length is None else length
    ob.matrix_world = Matrix.Translation(p0) @ look_rot(d) @ Matrix.Diagonal((1, 1, max(L, 1e-3), 1))

# ---------------------------------------------------------------- TRUCK
HX, HZ = -2.6, 3.95                 # tailgate hinge
HB = Vector((-3.85, 0, 2.2))        # slide lower position (pivot of sweep)
HF = Vector((-3.2, 0, 2.75))        # slide upper position
PL = Vector((0.24, 0, 0.97)).normalized()  # slide plate direction

# chassis
G = 'chassis'
for sy in (-1, 1):
    box(f'rail{sy}', (-3.3, sy * 0.45 - 0.09, 0.72), (4.7, sy * 0.45 + 0.09, 1.02), C['rail'], G, 0.02)
for i, x in enumerate((-3.0, -1.6, 0.0, 1.5, 2.9, 4.4)):
    box(f'xm{i}', (x - 0.08, -0.45, 0.78), (x + 0.08, 0.45, 0.96), C['rail'], G, 0.02)
wheels = [(3.65, 'f'), (-0.95, 'r1'), (-2.15, 'r2')]
for x, tag in wheels:
    for sy in (-1, 1):
        y = sy * 1.02
        w = 0.36 if tag == 'f' else 0.62
        t = cyl(f'tire{tag}{sy}', 0.52, w, C['tire'], G, n=32)
        set_base(t.name, Matrix.Translation((x, y - w / 2, 0.52)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        r = cyl(f'rim{tag}{sy}', 0.3, 0.03, C['rim'], G, n=24)
        yr = y + sy * (w / 2) - (0.0 if sy > 0 else 0.03)
        set_base(r.name, Matrix.Translation((x, yr, 0.52)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        hb = cyl(f'hub{tag}{sy}', 0.11, 0.06, C['dark'], G, n=16)
        yh = y + sy * (w / 2) - (0.0 if sy > 0 else 0.06)
        set_base(hb.name, Matrix.Translation((x, yh, 0.52)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
    ax = cyl(f'axle{tag}', 0.08, 2.0, C['rail'], G, n=12)
    set_base(ax.name, Matrix.Translation((x, -1.0, 0.52)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
# engine, transmission, driveshaft, fuel tank, air tanks, exhaust, steps
box('engine', (3.2, -0.55, 0.85), (4.5, 0.55, 1.75), C['dark'], G, 0.08)
box('engine_top', (3.35, -0.4, 1.75), (4.3, 0.4, 1.9), C['rail'], G, 0.04)
box('transm', (2.4, -0.32, 0.85), (3.2, 0.32, 1.45), C['dark'], G, 0.08)
ds = cyl('driveshaft', 0.07, 4.3, C['rim'], G, n=12)
set_base('driveshaft', Matrix.Translation((2.4, 0, 0.62)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y'))
ft = cyl('fueltank', 0.3, 1.1, C['chrome'], G, n=24)
set_base('fueltank', Matrix.Translation((0.6, 0.95, 1.05)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
at = cyl('airtank', 0.16, 0.9, C['rim'], G, n=16)
set_base('airtank', Matrix.Translation((0.2, -0.85, 0.95)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
for sy in (-1, 1):
    box(f'fender{sy}', (-2.75, sy * 1.02 - 0.36, 1.08), (-0.35, sy * 1.02 + 0.36, 1.16), C['rail'], G, 0.03)
    box(f'mudflap{sy}', (-2.95, sy * 1.02 - 0.3, 0.35), (-2.9, sy * 1.02 + 0.3, 1.08), C['tire'], G, 0.01)
box('bumper', (4.95, -1.2, 0.55), (5.18, 1.2, 0.92), C['rail'], G, 0.06)
# cab
G = 'cab'
prism('cabshell', [(2.65, 0.95), (4.95, 0.95), (4.98, 2.1), (4.85, 3.35), (4.6, 3.55), (2.75, 3.55), (2.65, 3.35)], -1.2, 1.2, C['cab'], G, 0.12)
prism('windshield', [(4.9, 2.25), (4.99, 2.2), (4.87, 3.3), (4.78, 3.33)], -1.08, 1.08, C['glass'], G, 0.02)
for sy in (-1, 1):
    box(f'sidewin{sy}', (3.75, sy * 1.2 - 0.02, 2.3), (4.65, sy * 1.2 + 0.02, 3.25), C['glass'], G, 0.03)
    box(f'door{sy}', (3.0, sy * 1.2 - 0.015, 1.15), (3.7, sy * 1.2 + 0.015, 3.25), C['white'], G, 0.02)
    box(f'mirrorarm{sy}', (4.7, sy * 1.25, 2.7), (4.78, sy * 1.45, 2.76), C['rail'], G, 0.01)
    box(f'mirror{sy}', (4.6, sy * 1.42 - 0.05, 2.3), (4.72, sy * 1.42 + 0.05, 2.95), C['rail'], G, 0.03)
    box(f'headl{sy}', (4.97, sy * 0.85 - 0.2, 1.35), (5.03, sy * 0.85 + 0.2, 1.6), C['yellow'], G, 0.03)
    box(f'cabstep{sy}', (3.05, sy * 1.18 - 0.08, 0.75), (3.6, sy * 1.18 + 0.08, 0.82), C['rim'], G, 0.02)
box('grille', (4.97, -0.6, 1.1), (5.02, 0.6, 1.95), C['dark'], G, 0.03)
for i in range(4):
    box(f'grillebar{i}', (5.0, -0.55, 1.2 + i * 0.2), (5.04, 0.55, 1.26 + i * 0.2), C['rim'], G, 0.01)
box('cabroofstripe', (2.8, -1.15, 3.55), (4.5, 1.15, 3.6), C['green'], G, 0.02)
for sy in (-1, 1):
    box(f'cabstripe{sy}', (2.7, sy * 1.2 - 0.02, 1.95), (4.9, sy * 1.2 + 0.02, 2.1), C['green'], G, 0.01)
ex = cyl('exhaust', 0.08, 2.4, C['chrome'], G, n=12)
set_base('exhaust', Matrix.Translation((2.55, 1.05, 1.2)))
box('beacon_c', (3.6, -0.15, 3.6), (3.9, 0.15, 3.75), C['amber'], G, 0.05)
# body (caja)
G = 'body'
X0, X1, Z0, Z1 = -2.6, 2.3, 1.15, 3.95
box('bfloor', (X0, -1.25, Z0 - 0.1), (X1, 1.25, Z0), C['greendk'], G, 0.02)
box('broof', (X0, -1.28, Z1 - 0.06), (X1, 1.28, Z1 + 0.04), C['green'], G, 0.05)
box('bfront', (X1, -1.25, Z0 - 0.1), (X1 + 0.12, 1.25, Z1 + 0.04), C['green'], G, 0.04)
box('bwallL', (X0, 1.18, Z0 - 0.1), (X1, 1.28, Z1), C['green'], G, 0.04)
box('bwallR', (X0, -1.28, Z0 - 0.1), (X1, -1.18, Z1), C['green'], 'near', 0.04)
for sy, g in ((1, 'body'), (-1, 'near')):
    yo = sy * 1.28
    box(f'stripeA{sy}', (X0 + 0.1, yo - 0.02 if sy > 0 else yo - 0.025, 2.15), (X1 - 0.05, yo + 0.025 if sy > 0 else yo + 0.02, 2.42), C['white'], g, 0.01)
    box(f'stripeB{sy}', (X0 + 0.1, yo - 0.02 if sy > 0 else yo - 0.025, 2.55), (X1 - 0.05, yo + 0.025 if sy > 0 else yo + 0.02, 2.65), C['white'], g, 0.01)
    for i, x in enumerate((-1.6, -0.4, 0.8, 1.9)):
        box(f'rib{sy}_{i}', (x - 0.06, yo - 0.04, Z0), (x + 0.06, yo + 0.04, Z1 - 0.05), C['greendk'], g, 0.02)
    box(f'sill{sy}', (X0, yo - 0.05, Z0 - 0.2), (X1, yo + 0.05, Z0 - 0.02), C['greendk'], g, 0.02)
# hydraulic power: pump, reservoir, valve block
G = 'hyd'
pmp = cyl('pump', 0.2, 0.42, C['pumpd'], G, n=20)
set_base('pump', Matrix.Translation((2.05, -0.38, 1.05)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
box('pumpbody', (2.0, -0.62, 0.86), (2.36, -0.3, 1.24), C['pumpd'], G, 0.05)
pg = cyl('pumpglow', 0.25, 0.08, C['pumpd'], G, n=24)
set_base('pumpglow', Matrix.Translation((2.03, -0.38, 1.05)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
box('tank', (0.95, -1.28, 1.0), (1.9, -0.82, 1.7), C['steel'], G, 0.08)
box('tankcap', (1.3, -1.1, 1.7), (1.45, -0.95, 1.8), C['amber'], G, 0.02)
box('valve', (-2.4, -0.7, 0.98), (-1.9, -0.35, 1.12), C['pumpd'], G, 0.03)
# tailgate
G = 'tail'
arc_o = []
for k in range(9):
    ph = math.radians(-50 + 110 * k / 8)
    arc_o.append((HB.x + 1.2 * math.sin(ph), HB.z - 1.2 * math.cos(ph)))
side_prof = [(-2.6, 3.95), (-3.8, 3.95), (-4.72, 2.62), (-4.72, 1.45)] + arc_o + [(-2.62, 1.35)]
# sanitize order -> ensure polygon non-self-intersecting (arc goes rear->front along bottom)
prism('tsideL', side_prof, 1.18, 1.28, C['green'], G, 0.04)
prism('tsideR', side_prof, -1.28, -1.18, C['green'], 'tailnear', 0.04)
prism('troof', [(-2.6, 3.89), (-3.82, 3.89), (-3.82, 3.99), (-2.6, 3.99)], -1.28, 1.28, C['green'], G, 0.03)
prism('trear', [(-3.82, 3.95), (-4.74, 2.62), (-4.64, 2.58), (-3.74, 3.87)], -1.18, 1.18, C['green'], G, 0.03)
# hopper trough (arc plates)
arc_i = []
for k in range(13):
    ph = math.radians(-50 + 110 * k / 12)
    arc_i.append((HB.x + 1.05 * math.sin(ph), HB.z - 1.05 * math.cos(ph)))
for k in range(12):
    (xa, za), (xb, zb) = arc_i[k], arc_i[k + 1]
    nx, nz = (zb - za), -(xb - xa)
    L = math.hypot(nx, nz); nx, nz = nx / L * 0.06, nz / L * 0.06
    prism(f'trough{k}', [(xa, za), (xb, zb), (xb - nx, zb - nz), (xa - nx, za - nz)], -1.18, 1.18, C['hopper'], G, 0.0)
box('lip', (-4.78, -1.28, 1.3), (-4.6, 1.28, 1.5), C['yellow'], G, 0.03)   # rear lip (sill) - key mouth edge
box('step', (-5.0, -1.1, 0.75), (-4.75, 1.1, 0.83), C['rim'], G, 0.02)
for sy in (-1, 1):
    box(f'handle{sy}', (-4.82, sy * 1.0 - 0.03, 2.75), (-4.78, sy * 1.0 + 0.03, 3.45), C['yellow'], G, 0.01)
    box(f'taill{sy}', (-4.8, sy * 1.15 - 0.08, 2.0), (-4.74, sy * 1.15 + 0.08, 2.35), C['redl'], G, 0.02)
    box(f'beac{sy}', (-3.75, sy * 1.0 - 0.1, 3.99), (-3.55, sy * 1.0 + 0.1, 4.15), C['amber'], G, 0.04)
    box(f'tstripe{sy}', (-3.9, sy * 1.28 - 0.025, 2.15), (-2.65, sy * 1.28 + 0.025, 2.42), C['white'], G if sy > 0 else 'tailnear', 0.01)
    box(f'tstripeb{sy}', (-4.1, sy * 1.28 - 0.025, 2.55), (-2.65, sy * 1.28 + 0.025, 2.65), C['white'], G if sy > 0 else 'tailnear', 0.01)
    # guide rails (inside side walls)
    gL = cyl(f'guide{sy}', 0.05, 1.3, C['rail'], G if sy > 0 else 'tailnear', n=10)
    d = (HF - HB).normalized()
    set_base(f'guide{sy}', Matrix.Translation(HB - d * 0.2 + Vector((0, sy * 1.12, 0.05))) @ look_rot(d))
box('controls', (-4.85, -1.2, 2.45), (-4.75, -0.9, 2.7), C['dark'], G, 0.02)
for k in range(3):
    box(f'lever{k}', (-4.95, -1.15 + k * 0.1, 2.55), (-4.85, -1.12 + k * 0.1, 2.6), C['red'], G, 0.005)
# slide (empujador) - built relative to pivot H at origin
G = 'slide'
pw = 1.08
plate_prof = [(0.0, 0.0), (PL.x * 1.2, PL.z * 1.2), (PL.x * 1.2 - 0.09, PL.z * 1.2 + 0.02), (-0.09, 0.02)]
prism('slideplate', plate_prof, -pw, pw, C['orange'], G, 0.03)
for sy in (-1, 1):
    box(f'slideshoe{sy}', (-0.15, sy * 1.1 - 0.05, 0.1), (0.4, sy * 1.1 + 0.05, 0.55), C['orange'], G, 0.03)
box('slidepivot', (-0.08, -pw, -0.08), (0.08, pw, 0.08), C['rail'], G, 0.03)
# sweep (pala) - built pointing down from pivot
G = 'sweep'
box('sweepplate', (-0.05, -1.05, -0.95), (0.05, 1.05, -0.05), C['orange'], G, 0.03)
box('sweeptip', (-0.08, -1.05, -1.0), (0.08, 1.05, -0.88), C['orange'], G, 0.03)
for sy in (-1, 1):
    box(f'sweeparm{sy}', (-0.08, sy * 0.8 - 0.06, -0.5), (0.3, sy * 0.8 + 0.06, 0.05), C['orange'], G, 0.02)
# ejector (placa eyectora)
G = 'eject'
prism('ejplate', [(0.0, Z0 + 0.03), (0.08, Z0 + 0.03), (0.22, Z1 - 0.12), (0.14, Z1 - 0.12)], -1.12, 1.12, C['steel'], G, 0.03)
for sy in (-1, 1):
    box(f'ejrib{sy}', (0.08, sy * 0.6 - 0.05, Z0 + 0.1), (0.32, sy * 0.6 + 0.05, Z1 - 0.2), C['steel'], G, 0.02)
box('ejshoe', (-0.05, -1.12, Z0), (0.45, 1.12, Z0 + 0.12), C['steel'], G, 0.02)

# cylinders (barrel + rod)
CYL = {}
def mk_cylinder(name, rb, rr, lb, half=False, n=20):
    b = mk_obj(name + '_b', cyl_mesh(rb, 1.0, n), C['chrome'], 'cylw')
    r = mk_obj(name + '_r', cyl_mesh(rr, 1.0, 16), C['rod'], 'cylw')
    e = mk_obj(name + '_e', cyl_mesh(rb * 1.1, 1.0, n), C['rail'], 'cylw')   # end cap/eye
    CYL[name] = dict(b=b, r=r, e=e, rb=rb, rr=rr, lb=lb)
for sy in (-1, 1):
    mk_cylinder(f'lift{sy}', 0.08, 0.045, 0.75)
    mk_cylinder(f'slidec{sy}', 0.085, 0.05, 0.75)
    mk_cylinder(f'sweepc{sy}', 0.07, 0.04, 0.45)
mk_cylinder('ejc1', 0.15, 0.12, 1.0)
mk_cylinder('ejc2', 0.12, 0.09, 1.0)
mk_cylinder('ejc3', 0.09, 0.065, 1.0)
# hero cutaway hydraulic cylinder (standalone showcase, scene 4) local axis Z
HERO_O = Vector((10.0, -8.0, 0.0))
def hero_obj(name, me, color):
    o = mk_obj(name, me, color, 'hero')
    return o
hero_b = hero_obj('hero_b', cyl_mesh(0.34, 2.2, 40, half=True), C['chrome'])
hero_in = hero_obj('hero_in', cyl_mesh(0.275, 2.2, 32, half=True), C['dark'])
hero_cap = hero_obj('hero_cap', cyl_mesh(0.36, 0.14, 32), C['rail'])
hero_gland = hero_obj('hero_gland', cyl_mesh(0.37, 0.16, 32), C['rail'])
hero_oil = hero_obj('hero_oil', cyl_mesh(0.27, 1.0, 32), C['amber'])
hero_head = hero_obj('hero_head', cyl_mesh(0.28, 0.14, 32), C['rail'])
hero_rod = hero_obj('hero_rod', cyl_mesh(0.12, 1.0, 24), C['rod'])
hero_eye = hero_obj('hero_eye', box_mesh(0.5, 0.5, 0.16), C['rail'])
hero_plate = hero_obj('hero_plate', box_mesh(1.5, 1.1, 0.14), C['orange'])
hero_stand = hero_obj('hero_stand', box_mesh(1.2, 1.0, 0.25), C['dark'])
hero_port = hero_obj('hero_port', box_mesh(0.22, 0.3, 0.22), C['rail'])
hero_pump = hero_obj('hero_pump', box_mesh(0.7, 0.6, 0.6), C['pumpd'])
hero_pglow = hero_obj('hero_pglow', cyl_mesh(0.22, 0.08, 24), C['pumpd'])
for o in (hero_b, hero_in, hero_cap, hero_gland, hero_oil, hero_head, hero_rod, hero_eye, hero_plate, hero_stand, hero_port, hero_pump, hero_pglow):
    o.modifiers.clear() if o.name not in ('hero_eye', 'hero_plate', 'hero_stand', 'hero_pump') else None
for o in (hero_eye, hero_plate, hero_stand, hero_pump, hero_port):
    m = o.modifiers.new('bv', 'BEVEL'); m.width = 0.04; m.segments = 2; m.harden_normals = True
    for p in o.data.polygons: p.use_smooth = True
HERO_HOSE = [(-1.6, -0.05, 0.3), (-1.0, -0.05, 0.3), (-0.6, -0.05, 0.45), (-0.45, -0.05, 0.62)]
# hoses (curves) - seg A body-fixed, seg B tail-fixed
def hose(name, pts, r=0.035, color=C['tire']):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    ob.color = lin(color)
    OBJS[name] = ob
    BASE[name] = ('hose', Matrix())
    return ob
HOSE_A = [(2.2, -0.62, 1.05), (1.9, -0.7, 0.98), (-2.2, -0.7, 0.98), (-2.45, -1.0, 1.1), (-2.55, -1.36, 1.6), (-2.58, -1.38, 3.55)]
HOSE_B = [(-2.65, -1.4, 3.62), (-3.4, -1.42, 3.55), (-4.1, -1.42, 3.2), (-4.42, -1.42, 3.02)]
HOSE_C = [(2.2, -0.45, 1.2), (2.2, -0.2, 1.6), (2.28, 0.0, 2.3)]
hose('hoseA', HOSE_A); hose('hoseB', HOSE_B); hose('hoseC', HOSE_C)
hose('hoseH', [tuple(HERO_O + Vector(p)) for p in HERO_HOSE], r=0.07)
BASE['hoseH'] = ('hero', Matrix())
NDOT = 26
for i in range(NDOT):
    o = mk_obj(f'dot{i}', bpy.data.meshes.new('d'), C['amber'], 'dots')
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.05); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True

# force arrows (red)
def arrow(name, color=C['red']):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.07, radius2=0.07, depth=0.7)
    for v in bm.verts: v.co.z += 0.35
    r2 = bmesh.new()
    bm2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.18, radius2=0.0, depth=0.35)
    for v in bm2['verts']: v.co.z += 0.7 + 0.175
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return mk_obj(name, me, color, 'arrows')
for i in range(6):
    arrow(f'arrow{i}')

# bags
BAGS = {}
bagcols = [C['bagk'], C['bagb'], C['bagg']]
def mk_bag(name, ci):
    o = mk_obj(name, BAGME.copy(), bagcols[ci % 3], 'bags')
    k = mk_obj(name + '_k', KNOT, bagcols[ci % 3], 'bags')
    BAGS[name] = (o, k)
for i in range(5): mk_bag(f'hb{i}', i)
for i in range(24): mk_bag(f'bb{i}', (i * 7) % 3)
for i in range(14): mk_bag(f'tb{i}', (i * 5 + 1) % 3)

# ---------------------------------------------------------------- ENVIRONMENTS
# studio floor + grid
box('sfloor', (-60, -60, -0.1), (60, 60, 0.0), C['floor'], 'studio', 0.0)
for i in range(-20, 21):
    box(f'gx{i}', (i * 1.5 - 0.012, -30, 0.0), (i * 1.5 + 0.012, 30, 0.004), C['grid'], 'studio', 0.0)
    box(f'gy{i}', (-30, i * 1.5 - 0.012, 0.0), (30, i * 1.5 + 0.012, 0.004), C['grid'], 'studio', 0.0)
# town
box('road', (-80, -4.2, -0.1), (80, 4.2, 0.0), C['road'], 'town', 0.0)
for sy in (-1, 1):
    box(f'walk{sy}', (-80, sy * 6.2 - 1.0, -0.1), (80, sy * 6.2 + 1.0, 0.14), C['side'], 'town', 0.02)
    box(f'curb{sy}', (-80, sy * 5.0 - 0.18, -0.1), (80, sy * 5.0 + 0.18, 0.18), C['curb'], 'town', 0.03)
    box(f'grass{sy}', (-80, sy * 7.2 if sy > 0 else -30, -0.1), (80, 30 if sy > 0 else -7.2, 0.05), lin('#1E4D35'), 'town', 0.0)
for i in range(-14, 15):
    box(f'dash{i}', (i * 4.0 - 0.9, -0.08, 0.0), (i * 4.0 + 0.9, 0.08, 0.012), C['yellow'], 'town', 0.0)
house_cols = ['#F2A65A', '#5FB7E5', '#E86A5A', '#F4D35E', '#8BD17C', '#C792EA', '#4FD1C5', '#FF8FAB']
roof_cols = ['#B33A3A', '#3D5A80', '#7A4E2D', '#2E6E58']
HOUSES = []
k = 0
for sy in (1, -1):
    for i, x in enumerate(range(-30, 19, 5)):
        g = 'town' if sy > 0 else 'townnear'
        hc = house_cols[k % len(house_cols)]; rc = roof_cols[k % 4]
        w, d, h = 3.2, 3.0, 2.4 + (k % 3) * 0.3
        yc = sy * 10.0
        box(f'house{k}', (x - w / 2, yc - d / 2, 0.0), (x + w / 2, yc + d / 2, h), hc, g, 0.06)
        prism(f'roof{k}', [(x - w / 2 - 0.25, h), (x + w / 2 + 0.25, h), (x, h + 1.3)], yc - d / 2 - 0.25, yc + d / 2 + 0.25, rc, g, 0.04)
        box(f'door{k}', (x - 0.35, yc - sy * d / 2 - 0.03, 0.0), (x + 0.35, yc - sy * d / 2 + 0.03, 1.3), lin('#3B2A20'), g, 0.02)
        for wx in (-1, 1):
            box(f'win{k}{wx}', (x + wx * 0.95 - 0.35, yc - sy * d / 2 - 0.03, 1.2), (x + wx * 0.95 + 0.35, yc - sy * d / 2 + 0.03, 1.9), lin('#9FE7F5'), g, 0.02)
        HOUSES.append((x, sy, g))
        k += 1
for j, x in enumerate(range(-28, 20, 10)):
    for sy in (1, -1):
        g = 'town' if sy > 0 else 'townnear'
        c = cyl(f'trunk{j}{sy}', 0.12, 1.2, C['trunk'], g, n=10)
        set_base(c.name, Matrix.Translation((x, sy * 7.6, 0.0)))
        o = mk_obj(f'leaf{j}{sy}', bpy.data.meshes.new('l'), C['leaf'], g)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.9); bm.to_mesh(o.data); bm.free()
        for p in o.data.polygons: p.use_smooth = True
        set_base(o.name, Matrix.Translation((x, sy * 7.6, 1.9)))
for j, x in enumerate(range(-25, 20, 12)):
    c = cyl(f'lpost{j}', 0.07, 4.2, C['rail'], 'town', n=10)
    set_base(c.name, Matrix.Translation((x, 5.6, 0.0)))
    box(f'lhead{j}', (x - 0.1, 4.9, 4.1), (x + 0.1, 5.7, 4.25), C['lamp'], 'town', 0.03)
# town static bags at house fronts (sidewalk) -> tb bags used
# landfill
box('dirt', (-80, -80, -0.1), (80, 80, 0.0), C['dirt'], 'land', 0.0)
import random
random.seed(7)
for i in range(14):
    o = mk_obj(f'mound{i}', bpy.data.meshes.new('mo'), C['mound'] if i % 2 else C['mound2'], 'land')
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    x = random.uniform(-26, 12); y = random.uniform(5, 22) * (1 if i % 3 else -1)
    if y < 0: y -= 4
    sx, sz = random.uniform(2.5, 5.5), random.uniform(0.8, 2.2)
    set_base(o.name, Matrix.Translation((x, y, 0)) @ Matrix.Diagonal((sx, sx * random.uniform(0.7, 1.2), sz, 1)))
for i in range(40):
    o = mk_obj(f'lbag{i}', BAGME, bagcols[i % 3], 'land')
    x = random.uniform(-24, 10); y = random.uniform(6, 20) * (1 if i % 4 else -1)
    if abs(y) < 7: continue
    if y < 0: y -= 3
    s = random.uniform(0.4, 0.7)
    set_base(o.name, Matrix.Translation((x, y, 0.2)) @ Matrix.Rotation(random.uniform(0, 3), 4, 'Z') @ Matrix.Diagonal((s, s, s * 0.8, 1)))
# pile where block is dumped
for i in range(10):
    o = mk_obj(f'pile{i}', BAGME, bagcols[(i + 1) % 3], 'land')
    s = random.uniform(0.45, 0.7)
    set_base(o.name, Matrix.Translation((-8.5 + random.uniform(-1.5, 1.2), random.uniform(-1.6, 1.6), 0.2)) @ Matrix.Rotation(random.uniform(0, 3), 4, 'Z') @ Matrix.Diagonal((s, s, s * 0.8, 1)))

cam_data = bpy.data.cameras.new('cam')
cam_data.sensor_fit = 'VERTICAL'
cam_data.sensor_height = 36
cam_data.clip_start = 0.05
cam_data.clip_end = 300
CAM = bpy.data.objects.new('cam', cam_data)
link(CAM)
S.camera = CAM

# ---------------------------------------------------------------- ANIMATION HELPERS
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def sm(x): x = cl(x); return x * x * x * (x * (x * 6 - 15) + 10)
def seg(t, a, b): return cl((t - a) / (b - a))
def lerp(a, b, u): return a + (b - a) * u
def vlerp(a, b, u): return Vector(a).lerp(Vector(b), u)
def back_out(u, s=2.2):
    u = cl(u); u -= 1
    return u * u * ((s + 1) * u + s) + 1

# camera keys: (t, loc, target, lens)
CAMK = [
    (0.0, (-15.5, -9.5, 4.8), (-2.0, 0.0, 1.9), 30),
    (2.4, (-13.5, -6.5, 3.8), (-3.0, 0.0, 2.0), 31),
    (4.6, (-10.5, -3.2, 2.9), (-4.0, 0.0, 2.0), 32),
    (6.3, (-7.3, -1.0, 2.25), (-3.8, 0.0, 1.95), 30),
    (7.28, (-4.95, -0.15, 2.05), (-3.2, 0.0, 1.9), 28),
    # studio, exploded view
    (7.32, (-10.5, -10.0, 4.6), (-0.5, 0.0, 2.0), 26),
    (9.8, (-9.0, -11.5, 5.2), (0.0, 0.0, 2.4), 25),
    (12.0, (-11.5, -11.5, 7.2), (-0.8, 0.0, 3.7), 23),
    (13.9, (-9.5, -13.0, 6.8), (-0.8, 0.0, 3.4), 23),
    # section of tailgate
    (14.95, (-3.6, -6.6, 2.7), (-3.55, 0.0, 2.35), 34),
    (18.0, (-3.75, -6.0, 2.55), (-3.55, 0.0, 2.35), 34),
    (20.9, (-3.6, -5.7, 2.6), (-3.4, 0.0, 2.4), 34),
    # pump
    (22.6, (3.9, -4.4, 0.75), (2.15, -0.45, 1.05), 38),
    (24.1, (3.6, -3.7, 0.8), (2.15, -0.45, 1.05), 40),
    # hero piston
    (25.3, (8.6, -13.6, 3.2), (9.8, -8.0, 2.2), 32),
    (27.6, (9.4, -13.0, 2.9), (10.0, -8.0, 2.45), 33),
    (29.9, (10.6, -12.6, 2.9), (10.0, -8.0, 2.5), 33),
    # side section full body
    (31.6, (-0.9, -11.2, 2.75), (-0.9, 0.0, 2.45), 30),
    (35.6, (-0.5, -10.3, 2.6), (-0.6, 0.0, 2.45), 30),
    (38.2, (-0.2, -9.0, 2.5), (-0.5, 0.0, 2.45), 30),
    (41.2, (0.2, -8.4, 2.6), (-0.4, 0.0, 2.4), 30),
    # town aerial
    (41.27, (-11.0, -14.0, 15.0), (-3.0, 0.0, 0.5), 28),
    (43.5, (-6.0, -15.5, 14.0), (-3.0, 0.0, 0.8), 28),
    (45.65, (0.5, -15.5, 12.5), (-2.5, 0.0, 1.0), 28),
    # landfill
    (45.72, (-14.5, -9.0, 4.6), (-3.5, 0.0, 2.0), 28),
    (48.5, (-13.0, -7.5, 4.0), (-4.5, 0.0, 2.2), 28),
    (51.95, (-12.5, -6.0, 3.6), (-5.5, 0.0, 1.8), 28),
    # studio exploded again + rearm
    (52.1, (-12.0, -10.5, 7.0), (-0.8, 0.0, 3.5), 23),
    (55.9, (-7.5, -14.0, 6.6), (-0.6, 0.0, 3.4), 23),
    (57.3, (5.5, -12.5, 4.4), (0.0, 0.0, 2.1), 25),
    (58.8, (6.8, -11.5, 4.0), (0.2, 0.0, 2.0), 25),
]
CUTS = [7.3, 41.25, 45.7, 52.05]   # environment switches (hard by flash)

def catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)

def cam_at(t):
    # split keys at CUTS into independent segments
    segs, cur = [], []
    ci = 0
    for k in CAMK:
        while ci < len(CUTS) and k[0] > CUTS[ci]:
            segs.append(cur); cur = []; ci += 1
        cur.append(k)
    segs.append(cur)
    for sgm in segs:
        if sgm and (t <= sgm[-1][0] or sgm is segs[-1]):
            if t < sgm[0][0] and sgm is not segs[0]:
                continue
            break
    ks = sgm
    if t <= ks[0][0]: k = ks[0]; return Vector(k[1]), Vector(k[2]), k[3]
    if t >= ks[-1][0]: k = ks[-1]; return Vector(k[1]), Vector(k[2]), k[3]
    for i in range(len(ks) - 1):
        if ks[i][0] <= t <= ks[i + 1][0]:
            break
    u = (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])
    u = lerp(u, ss(u), 0.35)
    def g(j, idx):
        j = max(0, min(len(ks) - 1, j))
        v = ks[j][idx]
        return Vector(v) if idx < 3 else Vector((v, 0, 0))
    out = []
    for idx in (1, 2, 3):
        out.append(catmull(g(i - 1, idx), g(i, idx), g(i + 1, idx), g(i + 2, idx), u))
    return out[0], out[1], out[2].x

# explode amount
EXP = dict(cab=Vector((2.9, 0, 1.5)), chassis=Vector((0, 0, 0)), body=Vector((0, 0, 2.7)), near=Vector((0, 0, 2.7)),
           tail=Vector((-2.4, 0, 1.7)), tailnear=Vector((-2.4, 0, 1.7)), slide=Vector((-2.6, -0.2, 2.2)),
           sweep=Vector((-3.5, -0.2, -0.3)), eject=Vector((-0.6, 0, 5.4)), hyd=Vector((0.8, -2.6, 0.0)),
           cylw=Vector((0, -2.3, 0.9)), ejc=Vector((1.2, -2.6, 3.0)))
DELAY = dict(cab=0.0, chassis=0.0, body=0.08, near=0.08, tail=0.12, tailnear=0.12, slide=0.2, sweep=0.24,
             eject=0.16, hyd=0.28, cylw=0.3, ejc=0.3)

def explode_raw(t):
    if t < 9.9: return 0.0
    if t < 11.7: return sm(seg(t, 9.9, 11.7))
    if t < 14.0: return 1.0
    if t < 14.85: return 1 - sm(seg(t, 14.0, 14.85))
    if t < 52.05: return 0.0
    if t < 52.95: return sm(seg(t, 52.05, 52.95))
    if t < 56.0: return 1.0
    u = seg(t, 56.0, 56.45)
    return 1 - back_out(u, 2.6)

def ex_group(t, g):
    e = explode_raw(t)
    if e <= 0 or e >= 1 or 'pop' == 0:
        pass
    d = DELAY.get(g, 0)
    if t >= 56.0:  # pop: all together
        return e
    return cl((e * (1 + 0.32) - d) / 1.0) if e < 1 else 1.0

def drift(t, g):
    # gentle float when exploded
    k = hash(g) % 7
    return Vector((0, 0, 0.08 * math.sin(t * 1.3 + k)))

# packer cycle: returns s (slide pos 0..1), phi (deg)
def packer(t):
    # list of cycles (start, durations: down, sweep, push, reset)
    cycles = [(14.95, 0.8, 2.0, 2.3, 0.6), (31.7, 0.5, 0.9, 1.0, 0.4), (34.6, 0.5, 0.9, 1.0, 0.4),
              (37.6, 0.4, 0.8, 1.9, 0.5), (25.5, 0.0, 0.0, 3.0, 0.8)]
    s, phi = 1.0, -70.0
    st = 'rest'
    for c0, dd, dsw, dp, dr in cycles:
        if c0 <= t <= c0 + dd + dsw + dp + dr:
            u = t - c0
            if c0 == 25.5:   # hero piston: start at bottom, push
                if u < dp: return sm(u / dp), 60.0, 'push', u / dp
                return 1.0, lerp(60, -70, sm((u - dp) / dr)), 'reset', 0
            if u < dd: return 1 - sm(u / dd), -70.0, 'down', u / dd
            u -= dd
            if u < dsw: return 0.0, lerp(-70, 60, sm(u / dsw)), 'sweep', u / dsw
            u -= dsw
            if u < dp: return sm(u / dp), 60.0, 'push', u / dp
            u -= dp
            return 1.0, lerp(60, -70, sm(u / dr)), 'reset', u / dr
    if 24.4 <= t < 25.5:
        return 0.0, 60.0, 'pre', 0
    return s, phi, st, 0

def tail_lift(t):
    if 46.9 <= t: return math.radians(62) * sm(seg(t, 47.1, 48.6))
    return 0.0

def eject_x(t):
    # ejector plate x position (rear face)
    if t < 30.2: return -2.15
    if t < 31.6: return -2.15
    if t < 41.25: return lerp(-2.15, 0.25, ss(seg(t, 31.7, 40.6)))
    if t < 45.7: return 0.25
    # landfill: starts full (forward), pushes out
    return lerp(1.55, -2.55, sm(seg(t, 49.3, 51.4)))

def section(t):
    # 0 = closed, 1 = near walls removed
    if 14.0 <= t < 41.25:
        return sm(seg(t, 14.05, 14.9))
    if 48.55 <= t < 52.05:
        return sm(seg(t, 48.55, 49.3))
    return 0.0

def T(v): return Matrix.Translation(v)

def bag_set(name, pos, scl=(0.62, 0.55, 0.5), rotz=0.0, vis=True, roll=0.0):
    o, k = BAGS[name]
    o.hide_render = not vis
    k.hide_render = not vis
    if not vis: return
    M = T(pos) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Rotation(roll, 4, 'X') @ Matrix.Diagonal((scl[0], scl[1], scl[2], 1))
    o.matrix_world = M
    k.matrix_world = M @ T((0, 0, 0.5)) @ Matrix.Diagonal((1 / max(scl[0], 1e-3) * 0.6, 1 / max(scl[1], 1e-3) * 0.6, 1 / max(scl[2], 1e-3) * 0.6, 1))

def arc_pos(p0, p1, h, u):
    p = vlerp(p0, p1, u)
    p.z += h * 4 * u * (1 - u)
    return p

def set_cyl(name, p0, p1, off, vis=True, col=None):
    c = CYL[name]
    for kk in ('b', 'r', 'e'):
        c[kk].hide_render = not vis
    if not vis: return
    p0 = Vector(p0) + off; p1 = Vector(p1) + off
    d = (p1 - p0)
    L = d.length
    dn = d.normalized()
    lb = min(c['lb'], L * 0.92)
    place_cyl(c['b'], p0, p1, lb)
    place_cyl(c['r'], p0 + dn * lb * 0.5, p1, L - lb * 0.5)
    place_cyl(c['e'], p1 - dn * 0.07, p1, 0.07)
    if col:
        c['b'].color = col; c['r'].color = col

HL = lin(C['yellow'])
def tint(name, base, u):
    o = OBJS[name]
    b = lin(base) if isinstance(base, str) else base
    o.color = tuple(b[i] + (HL[i] - b[i]) * u for i in range(3)) + (1,)

def pulse(t, a, b):
    if t < a or t > b: return 0.0
    u = seg(t, a, a + 0.25) * (1 - seg(t, b - 0.3, b))
    return u * (0.75 + 0.25 * math.sin((t - a) * 7))

# ---------------------------------------------------------------- STATE
def state(t):
    anchors = {}
    env = 'street' if t < 7.3 else ('studio' if t < 41.25 else ('town' if t < 45.7 else ('land' if t < 52.05 else 'studio')))
    for n, (g, M) in BASE.items():
        if g in ('studio', 'town', 'townnear', 'land'):
            vis = (g == 'studio' and env == 'studio') or (g == 'town' and env in ('street', 'town')) or \
                  False or (g == 'land' and env == 'land')
            OBJS[n].hide_render = not vis
    # group matrices
    sec = section(t)
    GM = {}
    for g in ('cab', 'chassis', 'body', 'near', 'tail', 'tailnear', 'slide', 'sweep', 'eject', 'hyd', 'cylw', 'ejc'):
        e = ex_group(t, g)
        GM[g] = T(EXP[g] * e + drift(t, g) * cl(e))
    # section removal of near walls: slide out -y and up, then hide
    nearoff = Vector((0, -3.5 * sec, 1.2 * sec))
    lift = tail_lift(t)
    Mh = T((HX, 0, HZ)) @ Matrix.Rotation(lift, 4, 'Y') @ T((-HX, 0, -HZ))
    Mtail = GM['tail'] @ Mh
    Mtailnear = GM['tailnear'] @ T(nearoff) @ Mh
    s, phi, phase, pu = packer(t)
    H = HB.lerp(HF, s)
    Mslide = GM['slide'] @ Mh @ T(H)
    Msweep = GM['sweep'] @ Mh @ T(H) @ Matrix.Rotation(-math.radians(phi), 4, 'Y')
    ex = eject_x(t)
    Meject = GM['eject'] @ T((ex, 0, 0))
    hide_near = sec > 0.98
    for n, (g, M) in BASE.items():
        ob = OBJS[n]
        if g in ('cab', 'chassis', 'body', 'hyd'):
            ob.matrix_world = GM[g] @ M
        elif g == 'near':
            ob.matrix_world = GM['body'] @ T(nearoff) @ M
            ob.hide_render = hide_near
        elif g == 'tail':
            ob.matrix_world = Mtail @ M
        elif g == 'tailnear':
            ob.matrix_world = Mtailnear @ M
            ob.hide_render = hide_near
        elif g == 'slide':
            ob.matrix_world = Mslide @ M
        elif g == 'sweep':
            ob.matrix_world = Msweep @ M
        elif g == 'eject':
            ob.matrix_world = Meject @ M
    # colors (highlights)
    for n in ('slideplate', 'slideshoe-1', 'slideshoe1'):
        tint(n, C['orange'], max(pulse(t, 12.5, 14.0), pulse(t, 18.2, 20.9)))
    for n in ('sweepplate', 'sweeptip', 'sweeparm-1', 'sweeparm1'):
        tint(n, C['orange'], max(pulse(t, 12.5, 14.0), pulse(t, 14.95, 17.9)))
    for n in ('ejplate', 'ejrib-1', 'ejrib1', 'ejshoe'):
        tint(n, C['steel'], max(pulse(t, 33.1, 35.8), pulse(t, 49.4, 51.4)))
    work = 0.0
    if 22.4 <= t < 30.2: work = 1.0
    if 14.95 <= t < 21.0 and phase in ('push', 'sweep', 'down'): work = 0.8
    if 31.6 <= t < 41.2 and phase in ('push', 'sweep', 'down'): work = 0.8
    if 49.3 <= t < 51.4 or 47.1 <= t < 48.6: work = 0.8
    pumpu = work * (0.75 + 0.25 * math.sin(t * 12)) if work else 0
    tint('pumpglow', C['pumpd'], 0)
    OBJS['pumpglow'].color = tuple(lin(C['pumpd'])[i] + (lin(C['amber'])[i] - lin(C['pumpd'])[i]) * pumpu for i in range(3)) + (1,)
    tint('pump', C['pumpd'], pulse(t, 22.6, 24.5) * 0.9)
    tint('pumpbody', C['pumpd'], pulse(t, 22.6, 24.5) * 0.9)
    # hoses visibility (hide when exploded)
    eall = explode_raw(t)
    hose_vis = eall < 0.02 and (sec < 0.3 or 21.0 <= t < 24.4)
    for n in ('hoseA', 'hoseB', 'hoseC'):
        OBJS[n].hide_render = not hose_vis
    OBJS['hoseB'].matrix_world = Mtail
    # cylinders
    off = GM['cylw'].to_translation()
    Mt0 = Mh
    Ms0 = Mh @ T(H)
    Msw0 = Mh @ T(H) @ Matrix.Rotation(-math.radians(phi), 4, 'Y')
    for sy in (-1, 1):
        yy = sy * 1.36
        nearhide = (sy < 0 and sec > 0.5)
        pb = Vector((-2.05, yy, 1.45))
        pe = Mt0 @ Vector((-3.05, yy, 2.75))
        set_cyl(f'lift{sy}', pb, pe, off, not nearhide)
        base = Mt0 @ Vector((-4.42, yy, 3.02))
        att = Ms0 @ Vector((0.12, yy, 0.82))
        set_cyl(f'slidec{sy}', base, att, off, not nearhide)
        y2 = sy * 0.8
        pa = Ms0 @ (PL * 0.95 + Vector((0.12, y2, 0)))
        pb2 = Msw0 @ Vector((0.3, y2, 0.0))
        set_cyl(f'sweepc{sy}', pa, pb2, off)
    e3 = ex_group(t, 'ejc')
    eo = EXP['ejc'] * e3
    fw = Vector((2.28, 0, 2.35))
    pp = Vector((ex + 0.3, 0, 2.35))
    Lt = (fw - pp).length
    dd = (pp - fw).normalized()
    st = Lt / 3
    set_cyl('ejc1', fw, fw + dd * (st * 1.15), eo)
    set_cyl('ejc2', fw + dd * st * 0.95, fw + dd * (st * 2.1), eo)
    set_cyl('ejc3', fw + dd * st * 1.9, pp, eo)
    # hero showcase
    hero = 23.9 <= t < 30.6
    for n, (g, M) in BASE.items():
        if g == 'hero':
            OBJS[n].hide_render = not hero
    if hero:
        O = HERO_O
        ext = sm(seg(t, 25.7, 28.9))
        if t >= 29.6: ext = 1 - 0.15 * sm(seg(t, 29.6, 30.6))
        z0, zb = 0.5, 2.2
        headz = z0 + 0.25 + ext * 1.6
        hero_stand.matrix_world = T(O + Vector((0, 0, 0.125)))
        hero_cap.matrix_world = T(O + Vector((0, 0, z0 - 0.14)))
        hero_b.matrix_world = T(O + Vector((0, 0, z0)))
        hero_in.matrix_world = T(O + Vector((0, 0, z0)))
        hero_gland.matrix_world = T(O + Vector((0, 0, z0 + zb)))
        hero_oil.matrix_world = T(O + Vector((0, 0, z0 + 0.01))) @ Matrix.Diagonal((1, 1, headz - z0 - 0.01, 1))
        hero_head.matrix_world = T(O + Vector((0, 0, headz)))
        rodL = 2.1
        hero_rod.matrix_world = T(O + Vector((0, 0, headz + 0.1))) @ Matrix.Diagonal((1, 1, rodL, 1))
        tip = O + Vector((0, 0, headz + 0.1 + rodL))
        hero_eye.matrix_world = T(tip + Vector((0, 0, 0.08)))
        hero_plate.matrix_world = T(tip + Vector((0, 0, 0.23)))
        hero_port.matrix_world = T(O + Vector((-0.42, 0.0, z0 + 0.12)))
        hero_pump.matrix_world = T(O + Vector((-1.9, 0.0, 0.3)))
        hero_pglow.matrix_world = T(O + Vector((-1.9, -0.31, 0.3))) @ Matrix.Rotation(math.pi / 2, 4, 'X')
        pu = 0.75 + 0.25 * math.sin(t * 12)
        hero_pglow.color = tuple(lin(C['pumpd'])[i] + (lin(C['amber'])[i] - lin(C['pumpd'])[i]) * pu for i in range(3)) + (1,)
        OBJS['hoseH'].matrix_world = Matrix()
        anchors['hero'] = O + Vector((-0.34, -0.2, z0 + 1.5))
        anchors['oil'] = O + Vector((0.2, -0.3, z0 + 0.5))
        anchors['rod'] = tip
        anchors['heroL'] = O + Vector((0, 0, z0))
    # pistons highlight in explode
    pist = pulse(t, 10.9, 14.0)
    for nme, c in CYL.items():
        b = lin(C['chrome']); r = lin(C['rod'])
        u = pist
        c['b'].color = tuple(b[i] + (HL[i] - b[i]) * u * 0.8 for i in range(3)) + (1,)
        c['r'].color = tuple(r[i] + (HL[i] - r[i]) * u * 0.8 for i in range(3)) + (1,)
    # oil dots along hoses
    flowing = (22.0 <= t < 24.4) or (phase in ('push', 'down', 'sweep') and 14.95 <= t < 41.2 and sec < 0.3) or (47.1 <= t < 48.6) or (49.3 <= t < 51.4)
    if hero:
        pathW = [HERO_O + Vector(p) for p in [(-1.9, -0.3, 0.3)] + HERO_HOSE]
        flowing = 24.0 <= t < 29.0
        vis_ok = True
    else:
        pathW = [Vector(p) for p in HOSE_A] + [Mtail @ Vector(p) for p in HOSE_B]
        vis_ok = hose_vis
    segL = [(pathW[i + 1] - pathW[i]).length for i in range(len(pathW) - 1)]
    tot = sum(segL)
    for i in range(NDOT):
        o = OBJS[f'dot{i}']
        o.hide_render = not (flowing and vis_ok)
        if o.hide_render: continue
        sp = 0.35 if hero else 0.22
        u = ((i / NDOT) + t * sp) % 1.0
        dist = u * tot
        for j, L in enumerate(segL):
            if dist <= L or j == len(segL) - 1:
                p = pathW[j].lerp(pathW[j + 1], cl(dist / max(L, 1e-4)))
                break
            dist -= L
        sc = 1.9 if hero else 0.85
        o.matrix_world = T(p + Vector((0, -0.06 if hero else -0.03, 0.0))) @ Matrix.Diagonal((sc, sc, sc, 1))
    # arrows
    for i in range(6):
        OBJS[f'arrow{i}'].hide_render = True
    def put_arrow(i, p, d, L=1.0, pulse_=0.0):
        a = OBJS[f'arrow{i}']
        a.hide_render = False
        sc = L * (1 + 0.08 * math.sin(t * 14) * pulse_)
        a.matrix_world = T(p) @ look_rot(d) @ Matrix.Diagonal((1.4, 1.4, sc, 1))
    if 15.9 <= t < 17.9:       # sweep scooping upward
        put_arrow(0, Mtail @ (HB + Vector((-0.5, -1.3, -0.75))), (0.6, 0, 0.8), 0.7, 1)
    if 18.3 <= t < 20.9:       # push to front
        put_arrow(0, Mslide @ Vector((0.35, -1.3, 0.75)), (1, 0, 0.35), 0.8, 1)
    if 25.7 <= t < 29.6:       # piston force
        a1 = anchors.get('rod')
        if a1 is not None:
            put_arrow(0, a1 + Vector((0.95, -0.2, -0.9)), (0, 0, 1), 1.0, 1)
            put_arrow(1, a1 + Vector((-0.95, -0.2, -0.9)), (0, 0, 1), 1.0, 1)
            put_arrow(2, anchors['heroL'] + Vector((0.0, -0.5, 0.15)), (0, 0, 1), 0.9, 1)
    if 32.0 <= t < 40.6:       # pressure pushing ejector back + packer
        put_arrow(0, Vector((ex - 1.1, -1.45, 2.9)), (1, 0, 0), 0.9, 1)
        put_arrow(1, Vector((ex - 1.1, -1.45, 1.8)), (1, 0, 0), 0.9, 1)
    if 36.3 <= t < 40.6:
        put_arrow(2, Vector((-2.9, -1.45, 2.4)), (1, 0, 0), 0.9, 1)
    if 49.3 <= t < 51.4:
        put_arrow(0, Vector((ex - 0.2, -1.45, 3.2)), (-1, 0, 0), 1.0, 1)
        put_arrow(1, Vector((ex - 0.2, -1.45, 1.9)), (-1, 0, 0), 1.0, 1)
    # ---------------- bags
    for n in BAGS: bag_set(n, (0, 0, 0), vis=False)
    hopper_rest = [Vector((-4.15, -0.55, 1.42)), Vector((-4.1, 0.45, 1.45)), Vector((-3.75, 0.0, 1.35)),
                   Vector((-4.25, -0.05, 1.75)), Vector((-3.8, -0.75, 1.62))]
    if env == 'street':
        srcs = [Vector((-6.2, -4.6, 0.6)), Vector((-7.0, 5.0, 0.6)), Vector((-6.5, -3.8, 0.6))]
        for i in range(3):
            t0 = 0.9 + i * 1.25
            u = seg(t, t0, t0 + 1.0)
            if t < t0:
                p = srcs[i]
            else:
                p = arc_pos(srcs[i], hopper_rest[i], 3.0, sm(u) if u < 1 else 1)
            bag_set(f'hb{i}', p, rotz=t * (1.5 if t < t0 + 1 and t > t0 else 0) + i, roll=(u * 2.5 if u < 1 else 0))
        anchors['mouth'] = Vector((-4.7, 0, 2.1))
    # section scene: hopper bags cycle
    def bags_in_packer(tt, c0, dd, dsw, dp, k0=0, n=5):
        for i in range(n):
            pr = hopper_rest[i]
            if tt < c0 + dd:
                p = pr
            elif tt < c0 + dd + dsw:
                u = sm((tt - c0 - dd) / dsw)
                tgt = Vector((-3.25 + 0.1 * (i % 2), pr.y, 1.75 + 0.18 * (i % 3)))
                p = pr.lerp(tgt, cl(u * 1.2 - i * 0.04))
            else:
                u = sm((tt - c0 - dd - dsw) / dp)
                tgt = Vector((-3.25 + 0.1 * (i % 2), pr.y, 1.75 + 0.18 * (i % 3)))
                dst = Vector((-2.2 + 0.25 * (i % 3), pr.y * 0.9, 1.65 + 0.3 * (i % 3)))
                p = tgt.lerp(dst, u)
            sq = 1.0
            if tt > c0 + dd + dsw:
                sq = 1 - 0.25 * sm((tt - c0 - dd - dsw) / dp)
            bag_set(f'hb{i}', p, scl=(0.62 * sq, 0.55, 0.5 * (2 - sq) * 0.9), rotz=i * 1.3)
    if 7.3 <= t < 14.05:
        pass
    if 14.05 <= t < 21.1:
        bags_in_packer(t, 14.95, 0.8, 2.0, 2.3)
    if 21.1 <= t < 24.4:
        for i in range(5):
            bag_set(f'hb{i}', hopper_rest[i], rotz=i * 1.3)
    if 24.4 <= t < 30.2:
        # bags in packer being pushed (scene 4: slide already at bottom with sweep closed)
        for i in range(5):
            tgt = Vector((-3.25 + 0.1 * (i % 2), hopper_rest[i].y, 1.75 + 0.18 * (i % 3)))
            dst = Vector((-2.2 + 0.25 * (i % 3), hopper_rest[i].y * 0.9, 1.65 + 0.3 * (i % 3)))
            u = sm(seg(t, 25.5, 28.5))
            bag_set(f'hb{i}', tgt.lerp(dst, u), rotz=i * 1.3)
    # body bags: loose -> compressed block
    nb = 24
    loose = []
    random.seed(3)
    for i in range(nb):
        loose.append((random.uniform(0, 1), random.uniform(-0.75, 0.75), random.uniform(0, 1), random.uniform(0, 6)))
    def block_pos(i, x0, x1):
        # grid 4 (x) x 2 (y) x 3 (z)
        ix, iy, iz = i % 4, (i // 4) % 2, i // 8
        w = (x1 - x0) / 4
        return Vector((x0 + w * (ix + 0.5), -0.55 + 1.1 * iy, Z0 + 0.42 + 0.86 * iz)), (w * 1.02, 1.12, 0.9)
    if 30.2 <= t < 41.25:
        fill = cl(seg(t, 31.0, 36.0) * 1.0)
        nvis = int(8 + 16 * fill)
        comp = sm(seg(t, 36.4, 40.3))
        right = ex - 0.05
        left_loose = -2.45
        for i in range(nb):
            if i >= nvis: continue
            fx, fy, fz, rz = loose[i]
            pl = Vector((lerp(left_loose + 0.35, right - 0.35, fx), fy, Z0 + 0.35 + fz * 2.0))
            bx0 = right - lerp(right - left_loose, 1.35, comp)
            pb, sb = block_pos(i, bx0, right)
            pos = pl.lerp(pb, comp)
            scl = Vector((0.75, 0.75, 0.68)).lerp(Vector(sb), comp)
            appear = seg(t, 31.0 + i * 0.2, 31.4 + i * 0.2) if i >= 8 else 1
            bag_set(f'bb{i}', pos, scl=tuple(scl * max(0.05, appear)), rotz=rz * (1 - comp))
        anchors['pileL'] = Vector((right - lerp(right - left_loose, 1.35, comp), -1.3, Z1 + 0.25))
        anchors['pileR'] = Vector((right, -1.3, Z1 + 0.25))
    if t >= 45.7 and t < 52.05:
        # compressed block inside, pushed out by ejector, falls on ground
        L = 2.2
        for i in range(nb):
            pb, sb = block_pos(i, ex - L, ex)
            # once past body end (x<-2.6) fall
            fallu = cl(((-2.6) - (pb.x)) / 2.0) if lift > 0.5 else 0
            pb = pb.copy()
            over = max(0.0, -2.6 - (ex - L * 0.5))
            if t > 50.3:
                drop = sm(seg(t, 50.3 + (3 - i % 4) * 0.12, 51.3 + (3 - i % 4) * 0.12))
                pb.z -= Z0 * drop * 0.98
                pb.x -= 0.9 * drop
            bag_set(f'bb{i}', pb, scl=sb)
    # town: bags at houses, flying into mouth
    if env in ('street', 'town'):
        fronts = []
        for idx, (x, sy, g) in enumerate(HOUSES):
            if g == 'town':
                fronts.append(Vector((x + 0.9, sy * 7.0, 0.55)))
        if env == 'town':
            fronts += [Vector((xx, -6.0, 0.6)) for xx in (-9.0, -6.5, -1.0, 2.5)]
        fronts.sort(key=lambda v: abs(v.x + 3))
        for i in range(14):
            if i >= len(fronts): break
            src = fronts[i]
            if env == 'street':
                if src.y < 0: continue
                bag_set(f'tb{i}', src, rotz=i)
                continue
            t0 = 41.4 + i * 0.26
            u = seg(t, t0, t0 + 1.15)
            mouth = Vector((-4.2, 0.0, 1.9))
            if u >= 1:
                continue
            p = arc_pos(src, mouth, 3.5 + (i % 3), sm(u))
            sc = 1.0 - 0.3 * u
            bag_set(f'tb{i}', p, scl=(0.62 * sc, 0.55 * sc, 0.5 * sc), rotz=u * 6 + i, roll=u * 3)
    # anchors for labels
    gt = lambda g, v: GM[g] @ Vector(v)
    anchors['cab'] = gt('cab', (4.0, -1.2, 3.3))
    anchors['chassis'] = gt('chassis', (0.8, -0.5, 0.9))
    anchors['body'] = gt('body', (-0.2, -1.28, 3.6))
    anchors['tail'] = Mtail @ Vector((-4.2, -1.28, 3.2))
    anchors['slide'] = Mslide @ (PL * 1.1 + Vector((0, -1.0, 0)))
    anchors['sweep'] = Msweep @ Vector((0, -1.0, -0.85))
    anchors['plates'] = (anchors['slide'] + anchors['sweep']) / 2
    anchors['pistons'] = CYL['lift-1']['b'].matrix_world.to_translation()
    anchors['pump'] = GM['hyd'] @ Vector((2.15, -0.62, 1.15))
    anchors['eject'] = Meject @ Vector((0.18, -1.1, Z1 - 0.3))
    anchors['tailgate'] = Mtail @ Vector((-4.3, -1.28, 2.9))
    anchors['truck'] = Vector((0, 0, 2.0))
    return env, anchors

# ---------------------------------------------------------------- RENDER LOOP
def proj(p):
    co = world_to_camera_view(S, CAM, p)
    return [round(co.x * 1080, 1), round((1 - co.y) * 1920, 1), round(co.z, 2)]

meta = {}
times = []
FLIST = [int(x) for x in sys.argv[sys.argv.index('--list') + 1].split(',')] if '--list' in sys.argv else list(range(F0, F1, STEP))
for f in FLIST:
    t = f / FPS
    loc, tgt, lens = cam_at(t)
    CAM.location = loc
    CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam_data.lens = lens
    env, anchors = state(t)
    S.render.filepath = os.path.join(OUT, f'f{f:05d}.png')
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t1
    times.append(dt)
    meta[f] = dict(env=env, a={k: proj(v) for k, v in anchors.items()})
    print(f'FRAME {f} t={t:.2f} {dt:.2f}s', flush=True)
    with open(os.path.join(OUT, f'm{f:05d}.json'), 'w') as fh:
        json.dump(meta[f], fh)
print('AVG', sum(times) / max(1, len(times)), 'MAX', max(times) if times else 0)
