import bpy, bmesh, math, json, sys, os, random, time
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
NFRAMES = 1453
OUT = sys.argv[1]
FRAMES = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
random.seed(7)

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def ramp(t, a, b): return sm((t - a) / (b - a))
def lin(t, a, b): return clamp((t - a) / (b - a))
def lerp(a, b, x): return a + (b - a) * x
def back_out(x, s=1.9):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x): x = clamp(x); return x ** 3
def win(t, a, b, fi=0.2, fo=0.25): return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))
def lcol(a, b, x): return tuple(lerp(a[i], b[i], x) for i in range(3))

sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.display.render_aa = '8'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.studio_light = os.environ.get('SL', 'paint.sl')
sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
sh.curvature_ridge_factor = 0.6; sh.curvature_valley_factor = 0.8
sh.show_object_outline = True; sh.object_outline_color = (0.02, 0.02, 0.02)
sh.show_shadows = True; sh.shadow_intensity = 0.22
sh.show_specular_highlight = False
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 15

O = {}
MATS = []
def mat(name, col, a=1.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*col, a); return m

def ob_from_bm(name, bm, m, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    if smooth:
        try: me.set_sharp_from_angle(angle=radians(40))
        except Exception: pass
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    me.materials.append(m)
    if parent: ob.parent = parent
    O[name] = ob
    return ob

def replace_mesh(ob, bm):
    old = ob.data
    me = bpy.data.meshes.new(ob.name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=radians(40))
    except Exception: pass
    for m in old.materials: me.materials.append(m)
    ob.data = me
    bpy.data.meshes.remove(old)

def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    e.location = loc
    if parent: e.parent = parent
    O[name] = e; return e

def lathe(profile, a0, a1, segs, caps=False, closed=True):
    bm = bmesh.new(); rings = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs; ca, sa = cos(a), sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in profile])
    n = len(profile); m = n if closed else n - 1
    for i in range(segs):
        for j in range(m):
            k = (j + 1) % n
            try: bm.faces.new([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]])
            except ValueError: pass
    if caps:
        for rg in (rings[0], rings[-1]):
            try: bm.faces.new(rg)
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def caps_bm(profile):
    bm = bmesh.new()
    for a in (0.0, pi):
        vs = [bm.verts.new((r * cos(a), -0.0008, z)) for r, z in profile]
        try: bm.faces.new(vs)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    return bm

def cyl_between(bm, p, q, r, segs=12):
    p, q = Vector(p), Vector(q); d = q - p
    M = Matrix.Translation((p + q) / 2) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=d.length, matrix=M)

def sphere(bm, c, r, sx=1, sy=1, sz=1, u=16, v=8):
    M = Matrix.Translation(c) @ Matrix.Diagonal((sx, sy, sz, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=M)

# ---------------------------------------------------------------- colours
SIL = (0.74, 0.77, 0.81); SEC = (0.50, 0.53, 0.58)
YEL = (1.0, 0.78, 0.0); YSEC = (0.92, 0.60, 0.0)
BLK = (0.035, 0.035, 0.04); GAS = (0.16, 0.16, 0.18)
WATER = (0.32, 0.68, 1.0); COFFEE = (0.20, 0.085, 0.03)
GROUND = (0.45, 0.25, 0.11); GR_D = (0.30, 0.16, 0.07); GR_L = (0.58, 0.36, 0.17)
WET = (0.24, 0.12, 0.05)
RED = (0.95, 0.10, 0.07)

# ---------------------------------------------------------------- geometry
def ri(z):   # tank inner radius
    return 0.755 - 0.13 * (clamp(z, 0.05, 1.05) - 0.05) / 1.0 if z <= 1.05 else 0.625
def rj(z):   # jug inner radius
    if z <= 1.52: return lerp(0.59, 0.55, (z - 1.30) / 0.22)
    return lerp(0.55, 0.66, (z - 1.52) / 0.76)

P_DEP = [(0, 0), (0.80, 0), (0.67, 1.05), (0.665, 1.20), (0.625, 1.20), (0.625, 1.05), (0.755, 0.05), (0, 0.05)]
P_FUN = [(0.05, 0.95), (0.55, 0.95), (0.55, 1.17), (0.66, 1.17), (0.66, 1.20), (0.51, 1.20), (0.51, 0.98), (0.05, 0.98)]
P_TUBE = [(0.05, 0.08), (0.075, 0.08), (0.075, 0.95), (0.05, 0.95)]
P_GAS = [(0.47, 1.20), (0.62, 1.20), (0.62, 1.23), (0.47, 1.23)]
P_FIL = [(0.0, 1.23), (0.57, 1.23), (0.57, 1.25), (0.0, 1.25)]
P_JAR = [(0.10, 1.25), (0.64, 1.25), (0.59, 1.52), (0.70, 2.28), (0.75, 2.34), (0.75, 2.38), (0.46, 2.44), (0.0, 2.47),
         (0.0, 2.43), (0.45, 2.40), (0.68, 2.33), (0.66, 2.28), (0.55, 1.52), (0.59, 1.30), (0.10, 1.30)]
P_COL = [(0.07, 1.25), (0.10, 1.25), (0.10, 1.92), (0.07, 1.92)]

ROOT = empty('GRECA')
G = {k: empty('G_' + k, ROOT) for k in ('DEP', 'FUN', 'GAS', 'FIL', 'JAR')}
EXPL = {'DEP': 0.0, 'FUN': 1.30, 'GAS': 1.55, 'FIL': 1.72, 'JAR': 1.95}

PARTS = {}
FRONTS = []
def make_part(name, prof, segs, grp, col=SIL, sec=SEC, hl=YEL, hls=YSEC):
    mb, mf, mc = mat(name + 'b', col), mat(name + 'f', col), mat(name + 'c', sec)
    b = ob_from_bm(name + '_B', lathe(prof, 0, pi, segs), mb, grp)
    f = ob_from_bm(name + '_F', lathe(prof, pi, 2 * pi, segs), mf, grp)
    c = ob_from_bm(name + '_C', caps_bm(prof), mc, grp, smooth=False)
    PARTS[name] = dict(objs=[b, f, c], front=f, cap=c, mats=[(mb, col, hl), (mf, col, hl), (mc, sec, hls)])
    FRONTS.append(f)

make_part('DEP', P_DEP, 4, G['DEP'])
make_part('FUN', P_FUN, 16, G['FUN'])
make_part('TUBE', P_TUBE, 12, G['FUN'])
make_part('GAS', P_GAS, 16, G['GAS'], col=GAS, sec=(0.10, 0.10, 0.11))
make_part('FIL', P_FIL, 16, G['FIL'], col=(0.66, 0.69, 0.74))
make_part('JAR', P_JAR, 4, G['JAR'])
make_part('COL', P_COL, 12, G['JAR'])

def single_part(name, bm, grp, col, hl=YEL, smooth=True):
    m = mat(name, col)
    o = ob_from_bm(name, bm, m, grp, smooth=smooth)
    PARTS[name] = dict(objs=[o], front=None, cap=None, mats=[(m, col, hl)])
    return o

# valve on tank at +x (angle 0), z=0.78
bm = bmesh.new()
cyl_between(bm, (0.66, 0, 0.78), (0.755, 0, 0.78), 0.06, 8)
cyl_between(bm, (0.75, 0, 0.78), (0.81, 0, 0.78), 0.038, 12)
cyl_between(bm, (0.80, 0, 0.78), (0.845, 0, 0.78), 0.014, 8)
single_part('VALVE', bm, G['DEP'], SIL)

# spout on jug at +x
bm = bmesh.new()
pts = [(0.66, 2.16), (0.74, 2.30), (0.90, 2.40), (0.74, 2.40)]
vs = [bm.verts.new((x, -0.09, z)) for x, z in pts]; f = bm.faces.new(vs)
r = bmesh.ops.extrude_face_region(bm, geom=[f])
bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0.18, 0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
single_part('SPOUT', bm, G['JAR'], SIL, smooth=False)

# handle (black) at -x
bm = bmesh.new()
hp = [(-0.67, 2.16), (-1.02, 2.18), (-1.06, 1.66), (-0.60, 1.62)]
for i in range(3): cyl_between(bm, (hp[i][0], 0, hp[i][1]), (hp[i + 1][0], 0, hp[i + 1][1]), 0.065, 12)
for x, z in hp[1:3]: sphere(bm, (x, 0, z), 0.065)
single_part('HANDLE', bm, G['JAR'], BLK)
bm = bmesh.new()
cyl_between(bm, (0, 0, 2.44), (0, 0, 2.51), 0.035, 12)
sphere(bm, (0, 0, 2.54), 0.085, 1, 1, 0.7)
single_part('KNOB', bm, G['JAR'], BLK)

# ---------------------------------------------------------------- contents
def liquid_obj(name, col, grp):
    m = mat(name, col)
    bm = lathe([(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], 0, pi, 4, caps=True)
    return ob_from_bm(name, bm, m, grp)

W_TANK = liquid_obj('W_TANK', WATER, G['DEP'])
W_TUBE = liquid_obj('W_TUBE', WATER, G['FUN'])
W_COL = liquid_obj('W_COL', COFFEE, G['JAR'])
JAR_COF = liquid_obj('JAR_COF', COFFEE, G['JAR'])
# coffee bed (unit height 0.18, origin at its bottom)
BED = ob_from_bm('BED', lathe([(0, 0), (0.506, 0), (0.506, 0.18), (0, 0.18)], 0, pi, 16, caps=True), mat('BED', GROUND), G['FUN'])
BED.location.z = 0.98
BEDW = ob_from_bm('BEDW', lathe([(0, 0), (0.507, 0), (0.507, 1.0), (0, 1.0)], 0, pi, 16, caps=True), mat('BEDW', WET), G['FUN'])
BEDW.location = (0, -0.0015, 0.98)
BEDF = ob_from_bm('BEDF', lathe([(0, 0), (0.508, 0), (0.508, 1.0), (0, 1.0)], 0, pi, 16, caps=True), mat('BEDF', (0.30, 0.42, 0.55)), G['FUN'])
BEDF.location = (0, -0.003, 0.98)
# fountain sheet (origin at column top)
fp_top = [(r, 0.05 * cos(r / 0.24 * pi / 2) ** 0.7 - 0.07 * (r / 0.24) ** 2) for r in [i * 0.24 / 8 for i in range(9)]]
fp = [(0, 0.0)] + [(r, z + 0.0) for r, z in fp_top[1:]] + [(r, z - 0.03) for r, z in reversed(fp_top[1:])] + [(0.0, -0.03)]
FOUNT = ob_from_bm('FOUNT', lathe(fp, 0, pi, 16, caps=True), mat('FOUNT', COFFEE), G['JAR'])
FOUNT.location.z = 1.92
STREAMS = []
for i, x in enumerate((-0.225, 0.225)):
    bm = bmesh.new(); cyl_between(bm, (0, 0, 0), (0, 0, -1), 0.013, 8)
    s = ob_from_bm('STREAM%d' % i, bm, mat('ST%d' % i, COFFEE), G['JAR']); s.location = (x, -0.02, 1.80); STREAMS.append(s)

def cloud_bm():
    bm = bmesh.new()
    for c, r in (((0, 0, 0), 1.0), ((0.85, 0, -0.1), 0.72), ((-0.8, 0, -0.12), 0.68), ((0.15, 0, 0.55), 0.62)):
        sphere(bm, c, r, u=14, v=7)
    return bm

def mk_many(prefix, n, bmf, col, a=1.0, parent=None, smooth=True):
    out = []
    for i in range(n):
        o = ob_from_bm('%s%d' % (prefix, i), bmf(), mat('%s%d' % (prefix, i), col, a), parent, smooth)
        out.append(o)
    return out

def ball(): bm = bmesh.new(); sphere(bm, (0, 0, 0), 1.0, u=12, v=6); return bm
def ico(): bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); return bm

GRAINS = mk_many('GRN', 46, ico, GR_D, 1, G['FUN'], smooth=False)
GR_POS = []
for i in range(46):
    if i < 26:
        GR_POS.append(('face', random.uniform(-0.47, 0.47), random.random(), random.uniform(0.016, 0.024), random.random() < 0.5))
    else:
        GR_POS.append(('top', random.uniform(0.05, 0.47), random.uniform(0.15, pi - 0.15), random.uniform(0.016, 0.024), random.random() < 0.5))
FALL = mk_many('FALL', 24, ico, GR_L, 1, None, smooth=False)
DROPS = mk_many('DROP', 12, ball, WATER, 1, G['FUN'])
FDROPS = mk_many('FDROP', 6, ball, COFFEE, 1, ROOT)
BUBS = mk_many('BUB', 14, ball, (0.88, 0.96, 1.0), 0.85, G['DEP'])
CLOUDS = mk_many('CLD', 9, cloud_bm, (0.93, 0.97, 1.0), 0.9, G['DEP'])
CL_P = [(random.uniform(-0.5, 0.5), random.random(), random.random(), random.uniform(0.8, 1.15)) for _ in range(9)]
SBUBS = mk_many('SBUB', 8, ball, (0.95, 0.98, 1.0), 0.8, ROOT)
PUFFS = mk_many('PUFF', 6, cloud_bm, (1, 1, 1), 0.7, ROOT)

def arrow_bm():
    bm = bmesh.new()
    cyl_between(bm, (0, 0, 1.0), (0, 0, 0.42), 0.13, 12)
    M = Matrix.Translation((0, 0, 0.22))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.3, radius2=0.0, depth=0.44, matrix=M @ Matrix.Rotation(pi, 4, 'X'))
    return bm
ARROWS = mk_many('ARR', 4, arrow_bm, RED, 1, ROOT)
BARROWS = mk_many('BARR', 2, arrow_bm, RED, 1, ROOT)

# ---------------------------------------------------------------- stove
STOVE = empty('STOVE')
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((3.0, 2.0, 0.24, 1)))
st = ob_from_bm('STOVE_TOP', bm, mat('stove', (0.93, 0.93, 0.95)), STOVE, smooth=False); st.location.z = -0.30
bv = st.modifiers.new('bv', 'BEVEL'); bv.width = 0.06; bv.segments = 3
bm = bmesh.new(); cyl_between(bm, (0, 0, -0.18), (0, 0, -0.12), 0.36, 24)
ob_from_bm('BURNER', bm, mat('burner', (0.10, 0.10, 0.11)), STOVE)
bm = bmesh.new()
for k in range(4):
    a = radians(45 + 90 * k)
    p0 = (0.30 * cos(a), 0.30 * sin(a), -0.03); p1 = (0.98 * cos(a), 0.98 * sin(a), -0.03)
    cyl_between(bm, p0, p1, 0.03, 8)
    cyl_between(bm, (0.95 * cos(a), 0.95 * sin(a), -0.18), (0.95 * cos(a), 0.95 * sin(a), -0.03), 0.03, 8)
ob_from_bm('GRATE', bm, mat('grate', (0.14, 0.14, 0.16)), STOVE)
bm = bmesh.new()
for x in (-0.9, 0.9):
    cyl_between(bm, (x, -1.0, -0.30), (x, -1.09, -0.30), 0.08, 16)
ob_from_bm('SKNOBS', bm, mat('sknob', (0.12, 0.12, 0.13)), STOVE)

def flame_bm(s=1.0):
    bm = bmesh.new(); sphere(bm, (0, 0, 0), 1.0, u=12, v=8)
    for v in bm.verts:
        z = v.co.z
        if z > 0:
            f = (1 - z) ** 0.9
            v.co.x *= f; v.co.y *= f
            v.co.z = z * 2.4
    return bm
FLAMES, FLAMES_IN = [], []
for k in range(10):
    a = radians(90 + 36 * k + 18)
    p = (0.40 * cos(a), 0.40 * sin(a), -0.13)
    fo = ob_from_bm('FL%d' % k, flame_bm(), mat('FL%d' % k, (0.10, 0.38, 1.0)), STOVE); fo.location = p
    fo.rotation_euler = (0.35 * -sin(a) * 0 , 0, 0)
    fi = ob_from_bm('FLI%d' % k, flame_bm(), mat('FLI%d' % k, (0.55, 0.85, 1.0)), STOVE)
    fi.location = (p[0] * 1.0, p[1] - 0.025, p[2] - 0.005)
    FLAMES.append(fo); FLAMES_IN.append(fi)

# ---------------------------------------------------------------- hand + spoon
HAND = empty('HAND')
bm = bmesh.new()
sphere(bm, (0, 0, 0), 0.12, 1, 0.72, 0.38)
ob_from_bm('SP_BOWL', bm, mat('spbowl', SIL), HAND)
bm = bmesh.new(); cyl_between(bm, (0.10, 0, 0.02), (0.56, 0, 0.17), 0.02, 10)
ob_from_bm('SP_HANDLE', bm, mat('sphandle', SIL), HAND)
bm = bmesh.new(); sphere(bm, (0, 0, 0.0), 0.095, 1, 0.68, 0.45)
MOUND = ob_from_bm('MOUND', bm, mat('mound', GROUND), HAND); MOUND.location.z = 0.03
bm = bmesh.new()
sphere(bm, (0.62, 0, 0.21), 0.10, 1.15, 0.95, 1.0)
for i, dz in enumerate((-0.03, 0.02, 0.07, 0.12)):
    sphere(bm, (0.565 + 0.01 * i, -0.075, 0.13 + dz + 0.02), 0.042, 1.3, 0.9, 0.9)
sphere(bm, (0.56, 0.06, 0.25), 0.04, 1.5, 0.9, 0.9)
ob_from_bm('GLOVE', bm, mat('glove', (0.98, 0.98, 0.98)), HAND)
bm = bmesh.new(); cyl_between(bm, (0.70, 0, 0.27), (0.80, 0, 0.32), 0.10, 20)
ob_from_bm('CUFF', bm, mat('cuff', (0.95, 0.35, 0.25)), HAND)
bm = bmesh.new(); cyl_between(bm, (0.79, 0, 0.315), (1.6, 0, 0.62), 0.075, 16)
ob_from_bm('ARM', bm, mat('arm', (0.98, 0.98, 0.98)), HAND)

# ---------------------------------------------------------------- question mark, check, cup
cu = bpy.data.curves.new('QM', type='FONT'); cu.body = '?'
cu.extrude = 0.07; cu.bevel_depth = 0.025; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 1.25
cu.materials.append(mat('qm', (1.0, 0.25, 0.12)))
QM = bpy.data.objects.new('QM', cu); sc.collection.objects.link(QM); O['QM'] = QM

bm = bmesh.new()
pts = [(-0.5, 0.05), (-0.32, 0.23), (-0.12, 0.03), (0.38, 0.55), (0.56, 0.37), (-0.12, -0.33)]
vs = [bm.verts.new((x, -0.07, z)) for x, z in pts]; f = bm.faces.new(vs)
r = bmesh.ops.extrude_face_region(bm, geom=[f])
bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0.14, 0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
CHECK = ob_from_bm('CHECK', bm, mat('check', (0.10, 0.78, 0.25)), None, smooth=False)

CUP = empty('CUP')
ob_from_bm('SAUCER', lathe([(0, 0), (0.36, 0), (0.40, 0.045), (0.36, 0.05), (0, 0.025)], 0, 2 * pi, 32), mat('saucer', (0.97, 0.97, 0.97)), CUP)
ob_from_bm('CUPB', lathe([(0, 0.025), (0.15, 0.025), (0.235, 0.30), (0.215, 0.30), (0.14, 0.055), (0, 0.055)], 0, 2 * pi, 32), mat('cupb', (0.97, 0.97, 0.97)), CUP)
ob_from_bm('CUPC', lathe([(0, 0.25), (0.205, 0.25), (0.205, 0.265), (0, 0.265)], 0, 2 * pi, 32), mat('cupc', COFFEE), CUP)
bm = bmesh.new()
for i in range(13):
    a0 = -pi / 2 + pi * i / 12; a1 = -pi / 2 + pi * (i + 1) / 12
    cyl_between(bm, (0.23 + 0.09 * cos(a0), 0, 0.17 + 0.07 * sin(a0)), (0.23 + 0.09 * cos(a1), 0, 0.17 + 0.07 * sin(a1)), 0.022, 10)
ob_from_bm('CUPH', bm, mat('cuph', (0.97, 0.97, 0.97)), CUP)
CUPSTEAM = mk_many('CST', 3, cloud_bm, (1, 1, 1), 0.7, CUP)

cam_data = bpy.data.cameras.new('cam'); cam_data.sensor_fit = 'VERTICAL'; cam_data.sensor_height = 36; cam_data.lens = 50
cam_data.shift_y = 0.05
cam_data.clip_start = 0.1; cam_data.clip_end = 100
CAM = bpy.data.objects.new('CAM', cam_data); sc.collection.objects.link(CAM); sc.camera = CAM

# ---------------------------------------------------------------- camera path
CK = [  # t, tx, ty, tz, az, el, d
    (0.0, 0, 0, 1.45, 28, 10, 7.6), (1.6, 0, 0, 1.5, 12, 9, 7.0), (4.4, 0, 0, 1.5, -8, 9, 6.9),
    (5.6, 0, 0, 2.45, 2, 8, 10.2), (10.0, 0, 0, 2.45, 8, 8, 10.2), (14.4, 0, 0, 2.45, -2, 8, 10.2),
    (15.4, 0.05, 0, 0.85, 0, 10, 5.4), (17.9, 0.05, 0, 0.85, 4, 10, 5.2),
    (18.7, 0.15, 0, 2.35, 0, 14, 5.2), (20.7, 0.15, 0, 2.35, -4, 14, 5.2),
    (21.9, 0, 0, 1.15, 0, 8, 7.0), (23.6, 0, 0, 1.0, 4, 8, 6.6),
    (25.2, 0, 0, 0.70, 3, 8, 5.1), (29.4, 0, 0, 0.70, 0, 8, 4.9),
    (30.4, 0, 0, 0.80, -3, 7, 5.3), (32.8, 0, 0, 0.95, 0, 8, 4.9), (35.6, 0, 0, 1.0, 3, 8, 4.5),
    (37.6, 0, 0, 1.25, 0, 7, 5.1), (39.2, 0, 0, 1.62, -3, 7, 5.1), (41.8, 0, 0, 1.60, 3, 7, 5.3),
    (42.8, 0, 0, 1.22, 0, 6, 3.9), (47.0, 0, 0, 1.22, 3, 6, 3.8),
    (48.2, 0.2, 0, 0.85, 8, 8, 4.6), (51.0, 0.2, 0, 0.85, 10, 8, 4.6),
    (52.2, 0, 0, 1.20, 0, 7, 6.2), (55.5, 0, 0, 1.15, 0, 8, 6.6),
    (57.4, 0, 0, 1.05, 0, 8, 7.2), (58.6, 0.35, 0, 1.20, 0, 9, 7.4), (60.6, 0.35, 0, 1.20, 0, 9, 7.1),
]
def cr(p0, p1, p2, p3, u):
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
def cam_at(t):
    n = len(CK)
    if t <= CK[0][0]: v = CK[0][1:]
    elif t >= CK[-1][0]: v = CK[-1][1:]
    else:
        i = max(k for k in range(n - 1) if CK[k][0] <= t)
        u = (t - CK[i][0]) / (CK[i + 1][0] - CK[i][0]); u = u * u * (3 - 2 * u) * 0.5 + u * 0.5
        P = [CK[max(0, i - 1)], CK[i], CK[i + 1], CK[min(n - 1, i + 2)]]
        v = [cr(P[0][j], P[1][j], P[2][j], P[3][j], u) for j in range(1, 7)]
    tx, ty, tz, az, el, d = v
    az, el = radians(az), radians(el)
    tgt = Vector((tx, ty, tz))
    loc = tgt + d * Vector((sin(az) * cos(el), -cos(az) * cos(el), sin(el)))
    CAM.location = loc
    CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- animation state
def set_vis(o, v): o.hide_render = not v
def set_col(o, col, a=1.0):
    o.active_material.diffuse_color = (*col, a)

def tank_level(t):
    if t < 15.0: return 0.0
    if t < 16.5: return lerp(0.05, 0.72, ease_out(lin(t, 15.0, 16.5)))
    if t < 29.6: return 0.72
    if t < 52.6: return lerp(0.72, 0.10, sm(lin(t, 29.6, 52.6)) * 0.6 + lin(t, 29.6, 52.6) * 0.4)
    return lerp(0.10, 0.085, lin(t, 52.6, 54.0))

def liquid_tank(L, tb):
    prof = [(0, 0.05), (ri(0.05) - 0.006, 0.05)]
    if L > 1.05: prof.append((ri(1.05) - 0.006, 1.05))
    prof.append((ri(L) - 0.006, L))
    if tb < L:
        prof += [(0.076, L), (0.076, max(tb, 0.05)), (0, max(tb, 0.05))]
    else:
        prof.append((0, L))
    return lathe(prof, 0, pi, 4, caps=True)

def liquid_jar(Lj):
    prof = [(0.101, 1.30), (rj(1.30) - 0.006, 1.30)]
    if Lj > 1.52: prof.append((rj(1.52) - 0.006, 1.52))
    prof += [(rj(Lj) - 0.006, Lj), (0.101, Lj)]
    return lathe(prof, 0, pi, 4, caps=True)

def cyl_liquid(r, z0, z1, segs=12):
    return lathe([(0, z0), (r, z0), (r, z1), (0, z1)], 0, pi, segs, caps=True)

STATE = {}
def update(t):
    cam_at(t)
    # ---- root entrance / final spin
    e = clamp(t / 1.4)
    ROOT.location = (lerp(-2.8, 0, back_out(e, 1.2)), 0, 0)
    sc_ = lerp(0.35, 1.0, ease_out(e))
    ROOT.scale = (sc_, sc_, sc_)
    rz = -2 * pi * 1.25 * (1 - ease_out(e))
    rz += radians(9) * sin(2 * pi * (t - 1.4) / 3.2) * win(t, 1.4, 4.6, 0.6, 0.5)
    rz += radians(75) * sm(lin(t, 58.0, 60.5))
    ROOT.rotation_euler = (0, 0, rz)
    # ---- explode
    if t < 21.0: ex = back_out(lin(t, 4.6, 5.45), 1.4)
    else: ex = 1 - ease_in(lin(t, 21.0, 21.75))
    for k, g in G.items():
        bob = 0.025 * sin(2 * pi * (t * 0.45 + EXPL[k])) * win(t, 5.4, 20.9, 0.4, 0.4) if k != 'DEP' else 0
        land = 0.0
        if 21.75 <= t < 22.05 and k != 'DEP': land = 0.015 * sin(pi * (t - 21.75) / 0.3)
        g.location = (0, 0, EXPL[k] * ex + bob + land)
        g.rotation_euler = (0, 0, radians(25) * sin(pi * clamp(ex)) * (1 if k in ('FUN', 'FIL') else -1) * (t < 6.0))
    assembled = ex < 0.002
    # ---- section (front halves)
    if t < 57.4:
        k = ease_in(lin(t, 14.65, 15.15)); fa = 1 - k; fy = -0.7 * k
    else:
        k = back_out(lin(t, 57.45, 57.85), 1.5); fa = clamp(k * 1.5); fy = -0.7 * (1 - k)
    STATE['fa'] = fa
    cont = fa < 0.999 and t < 57.95
    capvis = fa < 0.999
    # ---- highlights
    hl = {
        'DEP': win(t, 7.24, 9.15), 'FUN': win(t, 9.28, 11.85), 'TUBE': max(win(t, 9.28, 11.85), win(t, 30.0, 32.75)),
        'JAR': win(t, 11.98, 14.6), 'COL': max(win(t, 11.98, 14.6), win(t, 38.7, 41.0)), 'SPOUT': win(t, 11.98, 14.6),
        'VALVE': max(win(t, 16.0, 17.95), win(t, 48.55, 51.1)), 'GAS': win(t, 42.4, 47.2), 'FIL': win(t, 42.9, 47.2),
    }
    for name, P in PARTS.items():
        h = hl.get(name, 0.0)
        if name == 'GAS': pulse = 1.0
        else: pulse = 1.0
        for (m, base, hc) in P['mats']:
            c = lcol(base, hc, h)
            a = fa if (P['front'] is not None and m is P['mats'][1][0]) else 1.0
            m.diffuse_color = (*c, a)
        if P['front'] is not None:
            P['front'].location.y = fy
            set_vis(P['front'], fa > 0.003)
            set_vis(P['cap'], capvis)
    # ---- water tank
    L = tank_level(t)
    tb = 0.08 + G['FUN'].location.z
    if cont and L > 0.06:
        replace_mesh(W_TANK, liquid_tank(L, tb)); set_vis(W_TANK, True)
    else: set_vis(W_TANK, False)
    # tube water
    if cont and assembled and L > 0.06:
        if t < 30.2: Lt = min(L, 0.95)
        elif t < 32.45: Lt = lerp(L, 0.975, sm(lin(t, 30.2, 32.45)))
        else: Lt = 0.975
        replace_mesh(W_TUBE, cyl_liquid(0.049, 0.08, Lt)); set_vis(W_TUBE, True)
    else: set_vis(W_TUBE, False)
    STATE['L'] = L
    # ---- coffee bed
    h = 0.18 * ease_out(lin(t, 18.9, 19.95))
    bedvis = cont and h > 0.003
    set_vis(BED, bedvis); BED.scale.z = max(h / 0.18, 0.01)
    wf = sm(lin(t, 32.9, 35.3))
    wet_h = 0.18 * wf
    set_vis(BEDW, bedvis and wet_h > 0.004); BEDW.scale.z = max(wet_h - 0.02, 0.002)
    band = 0.028 * win(t, 32.9, 35.6, 0.2, 0.4)
    set_vis(BEDF, bedvis and band > 0.002 and wf < 0.999)
    BEDF.location.z = 0.98 + max(wet_h - 0.02, 0); BEDF.scale.z = max(band, 0.001)
    for i, g in enumerate(GRAINS):
        kind, a1, a2, rr, light = GR_POS[i]
        if kind == 'face':
            z = 0.98 + a2 * h; loc = (a1, -0.004, z)
            vis = bedvis and a2 * 0.18 < h - 0.01
        else:
            z = 0.98 + h; loc = (a1 * cos(a2), a1 * sin(a2), z)
            vis = bedvis and h > 0.17
        g.location = loc; g.scale = (rr, rr, rr * 0.85); g.rotation_euler = (i, i * 2, i * 3)
        wet = (z - 0.98) < wet_h - 0.005
        base = GR_L if light else GR_D
        set_col(g, lcol(base, (0.16, 0.07, 0.025), 0.75) if wet else base)
        set_vis(g, vis)
    # droplets through the bed (blue -> brown)
    for i, d in enumerate(DROPS):
        act = win(t, 33.0, 41.0, 0.2, 0.5) if cont else 0
        ph = (t * 0.55 + i / len(DROPS)) % 1.0
        top = 0.98 + max(wet_h, 0.03)
        z = 0.97 + ph * (min(top, 1.17) - 0.97)
        xs = (i - 5.5) / 6.0 * 0.45 * min(1, ph * 2.2)
        d.location = (xs, -0.012, z)
        s = 0.026 * act * (1 - 0.3 * ph)
        d.scale = (s, s, s)
        fr = clamp((z - 0.98) / 0.16)
        set_col(d, lcol(WATER, COFFEE, fr ** 0.8))
        set_vis(d, act > 0.02)
    # drops through filter into column
    for i, d in enumerate(FDROPS):
        act = win(t, 37.3, 54.5, 0.3, 0.5) if cont else 0
        ph = (t * 0.8 + i / len(FDROPS)) % 1.0
        x0 = (i - 2.5) / 2.5 * 0.4
        d.location = (x0 * (1 - ph), -0.012, lerp(1.16, 1.30, ph))
        s = 0.022 * act; d.scale = (s, s, s); set_vis(d, act > 0.02)
    # ---- column + fountain + jug
    if cont and t > 37.4:
        Lc = lerp(1.25, 1.93, sm(lin(t, 37.5, 39.6)))
        replace_mesh(W_COL, cyl_liquid(0.069, 1.25, Lc)); set_vis(W_COL, True)
    else: set_vis(W_COL, False)
    fi = ramp(t, 39.45, 40.05) * (1 - ramp(t, 55.6, 56.6))
    if t > 51.4: fi *= 0.45 + 0.55 * abs(sin(t * 7.3)) * (0.7 + 0.3 * sin(t * 3.1))
    set_vis(FOUNT, cont and fi > 0.02)
    FOUNT.scale = (0.35 + 0.65 * fi, 0.35 + 0.65 * fi, 0.4 + 0.6 * fi)
    Lj = lerp(1.30, 1.70, sm(lin(t, 39.8, 54.0)))
    if cont and Lj > 1.305:
        replace_mesh(JAR_COF, liquid_jar(Lj)); set_vis(JAR_COF, True)
    else: set_vis(JAR_COF, False)
    for i, s in enumerate(STREAMS):
        x = (-0.225, 0.225)[i] * (0.35 + 0.65 * fi)
        top = 1.92 - 0.075 * (0.4 + 0.6 * fi)
        s.location = (x, -0.02, top)
        s.scale = (1, 1, max(top - Lj, 0.01))
        set_vis(s, cont and fi > 0.3 and top > Lj)
    # ---- stove + flame
    if t < 50: sf = sm(lin(t, 21.2, 22.0)); sz = -1.6 * (1 - sf)
    else: sf = 1 - sm(lin(t, 57.6, 58.4)); sz = -1.6 * (1 - sf)
    STOVE.location = (0, 0, sz)
    STATE['stove'] = sf
    for o in STOVE.children:
        set_vis(o, sf > 0.01)
        if o.name.startswith('FL'): continue
        m = o.active_material; c = m.diffuse_color; m.diffuse_color = (c[0], c[1], c[2], 1.0 if sf > 0.999 else sf)
    fo = back_out(lin(t, 23.0, 23.4), 2.0) * (1 - sm(lin(t, 56.2, 56.6)))
    for k, (f1, f2) in enumerate(zip(FLAMES, FLAMES_IN)):
        fl = 1 + 0.10 * sin(t * 9.0 + k * 1.7) + 0.05 * sin(t * 15.3 + k)
        s = 0.05 * fo
        f1.scale = (s, s, s * fl); f2.scale = (s * 0.55, s * 0.55, s * 0.55 * fl)
        set_vis(f1, fo > 0.02 and sf > 0.5); set_vis(f2, fo > 0.02 and sf > 0.5)
    # ---- heating bubbles in tank
    bact = win(t, 23.9, 52.0, 0.8, 0.8) if cont else 0
    for i, b in enumerate(BUBS):
        tau = 0.45 * t - 0.17 * (clamp(t, 25.9, 29.6) - 25.9)   # slow motion moment
        ph = (tau + (i * 0.618) % 1.0) % 1.0
        x = ((i * 0.37) % 1.0 - 0.5) * 1.1
        if abs(x) < 0.13: x = 0.13 * (1 if x >= 0 else -1) + x
        z = 0.08 + ph * max(L - 0.12, 0.01)
        b.location = (x + 0.02 * sin(t * 4 + i), -0.006, z)
        s = (0.018 + 0.014 * ((i * 0.53) % 1)) * bact * (0.6 + 0.6 * ph)
        b.scale = (s, s, s); set_vis(b, bact > 0.02 and L > 0.15 and z < L - 0.02)
    # ---- steam clouds in tank (above water)
    for i, c in enumerate(CLOUDS):
        xx, u, ph, sz_ = CL_P[i]
        appear = ramp(t, 24.9 + i * 0.22, 25.4 + i * 0.22) * (1 - ramp(t, 52.5, 53.5)) if cont else 0
        gap = max(0.93 - L, 0.05)
        cs = min(0.085, gap * 0.28) * sz_ * appear * (1 + 0.06 * sin(t * 2.2 + i))
        z = L + 0.025 + cs * 0.9 + u * max(gap - 2.2 * cs - 0.05, 0)
        x = xx + 0.03 * sin(t * 0.9 + i)
        if abs(x) < 0.12 + cs: x = (0.12 + cs + 0.02) * (1 if x >= 0 else -1)
        if 0.95 > z > 0.0 and abs(x) > 0.5: x = 0.5 * (1 if x > 0 else -1)
        c.location = (x, -0.03, z); c.scale = (cs, cs * 0.6, cs)
        set_vis(c, appear > 0.02)
    # ---- pressure arrows (push water down)
    aa = back_out(lin(t, 26.6, 27.1), 2.0) * (1 - sm(lin(t, 32.6, 33.1))) if cont else 0
    for i, a in enumerate(ARROWS):
        x = (-0.45, -0.24, 0.24, 0.45)[i]
        ph = ((t - 26.6) * 0.55 + i * 0.25) % 1.0
        push = 1.0 + 0.6 * win(t, 28.3, 29.6, 0.2, 0.3)
        a.location = (x, -0.16, L + 0.025 + 0.06 * (1 - ph) * push)
        s = 0.17 * aa
        a.scale = (s * 0.55, s * 0.55, s)
        a.rotation_euler = (0, 0, 0)
        set_vis(a, aa > 0.02)
    # ---- bounce arrows at gasket level
    ba = win(t, 44.9, 47.3, 0.25, 0.3) if cont else 0
    for i, a in enumerate(BARROWS):
        sgn = -1 if i == 0 else 1
        ph = ((t - 44.9) / 0.9) % 1.0
        if ph < 0.5:
            x = lerp(0.08, 0.30, ph / 0.5); rot = -sgn * pi / 2
        else:
            x = lerp(0.30, 0.08, (ph - 0.5) / 0.5); rot = sgn * pi / 2
        a.location = (sgn * x, -0.16, 1.215)
        a.rotation_euler = (0, rot, 0)
        s = 0.16 * ba; a.scale = (s * 0.5, s * 0.5, s)
        set_vis(a, ba > 0.02)
    # ---- steam bubbles in tube / column (end) + puffs from column / valve
    sa = win(t, 52.3, 55.9, 0.3, 0.4) if cont else 0
    for i, b in enumerate(SBUBS):
        ph = (t * 0.5 + i / len(SBUBS)) % 1.0
        if ph < 0.45: z = lerp(0.10, 0.96, ph / 0.45); x = 0
        else: z = lerp(1.25, 1.93, (ph - 0.45) / 0.55); x = 0
        b.location = (x, -0.006, z)
        s = 0.036 * sa if z < 1.0 else 0.05 * sa
        b.scale = (s, s, s); set_vis(b, sa > 0.02)
    for i, p in enumerate(PUFFS):
        if i < 3:   # column puffs
            ph = (t * 0.7 + i / 3) % 1.0
            act = sa
            p.location = (0.04 * sin(i * 2 + t), -0.05, 1.98 + ph * 0.22)
            s = (0.04 + 0.05 * ph) * act * (1 - ph ** 3)
        else:       # valve puff
            j = i - 3
            ph = clamp((t - 49.55 - j * 0.18) / 1.0)
            act = 1.0 if (cont and 49.55 + j * 0.18 < t < 50.55 + j * 0.18) else 0
            p.location = (0.86 + 0.45 * ease_out(ph), -0.02, 0.80 + 0.22 * ph)
            s = (0.03 + 0.11 * ease_out(ph)) * act * (1 - ph ** 4)
        p.scale = (s, s * 0.6, s); set_vis(p, s > 0.003)
        p.active_material.diffuse_color = (1, 1, 1, 0.9 * (1 - ph ** 2))
    # ---- hand + spoon + falling coffee
    hv = 18.0 < t < 20.95
    for o in HAND.children: set_vis(o, hv)
    if hv:
        if t < 18.65: p = Vector((lerp(1.9, 0.05, ease_out(lin(t, 18.0, 18.65))), -0.14, lerp(3.05, 2.86, ease_out(lin(t, 18.0, 18.65)))))
        elif t < 19.95: p = Vector((0.05 + 0.02 * sin(t * 6), -0.14, 2.86))
        else:
            u = lin(t, 19.95, 20.95)
            p = Vector((lerp(0.05, 0.95, ease_out(clamp(u * 2))) + 1.2 * ease_in(clamp(u * 1.6 - 0.6)), -0.20, 2.86 - 0.45 * sm(clamp(u * 1.5)) + 0.0))
        HAND.location = p
        tilt = 1.7 * ramp(t, 18.6, 18.95) * (1 - ramp(t, 19.85, 20.15))
        HAND.rotation_euler = (-tilt, 0, 0)
        ms = 1 - lin(t, 18.85, 19.85)
        MOUND.scale = (max(ms, 0.01),) * 3; set_vis(MOUND, ms > 0.02)
    pour = win(t, 18.85, 19.95, 0.1, 0.15)
    top = 0.98 + 1.30 + h
    for i, g in enumerate(FALL):
        ph = (t * 1.6 + i / len(FALL)) % 1.0
        z0 = 2.80
        g.location = (0.05 + 0.06 * sin(i * 2.3), -0.08 - 0.05 * ((i * 0.7) % 1), lerp(z0, top, ph * ph))
        s = 0.022 * pour; g.scale = (s, s, s); g.rotation_euler = (i, t * 3, i)
        set_vis(g, pour > 0.02 and g.location.z > top + 0.01 and hv)
    # ---- question mark
    qa = back_out(lin(t, 1.25, 1.7), 2.2) * (1 - ease_in(lin(t, 4.2, 4.55)))
    QM.location = (0, 0, 3.15 + 0.06 * sin(t * 3.0))
    QM.rotation_euler = (pi / 2, 0, radians(12) * sin(t * 1.8))
    QM.scale = (qa,) * 3; set_vis(QM, qa > 0.01)
    # ---- check
    ca = back_out(lin(t, 56.55, 56.95), 2.2) * (1 - ease_in(lin(t, 57.9, 58.25)))
    CHECK.location = (1.05, -0.2, 2.15); CHECK.scale = (ca * 0.85,) * 3
    CHECK.rotation_euler = (0, 0, radians(8) * sin(t * 2))
    set_vis(CHECK, ca > 0.01)
    # ---- cup
    cpa = back_out(lin(t, 58.35, 58.8), 2.0)
    CUP.location = (1.40, -0.45, 0.0); CUP.scale = (cpa,) * 3
    CUP.rotation_euler = (0, 0, radians(-30))
    for o in CUP.children: set_vis(o, cpa > 0.01)
    for i, c in enumerate(CUPSTEAM):
        ph = (t * 0.45 + i / 3) % 1.0
        c.location = (0.04 * sin(t * 2 + i * 2), 0, 0.36 + ph * 0.55)
        s = (0.05 + 0.04 * ph) * (1 - ph ** 2) * ramp(t, 58.7, 59.1)
        c.scale = (s, s * 0.6, s)
        c.active_material.diffuse_color = (1, 1, 1, 0.7 * (1 - ph))
        set_vis(c, s > 0.004)

# ---------------------------------------------------------------- anchors
def proj(p):
    v = world_to_camera_view(sc, CAM, Vector(p))
    return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 3)]
def gp(gname, p):
    return proj(G[gname].matrix_world @ Vector(p))
def anchors(t):
    bpy.context.view_layer.update()
    A = {
        'dep': gp('DEP', (-0.62, -0.25, 0.45)), 'fun': gp('FUN', (0.56, -0.15, 1.08)),
        'jar': gp('JAR', (-0.62, -0.25, 1.95)), 'valve': gp('DEP', (0.845, 0, 0.78)),
        'fill_l': gp('DEP', (-ri(0.72) + 0.01, -0.01, 0.725)), 'fill_r': gp('DEP', (ri(0.72) - 0.01, -0.01, 0.725)),
        'bed': gp('FUN', (0.30, -0.01, 1.08)), 'tube': gp('FUN', (0.0, -0.01, 0.55)),
        'column': gp('JAR', (0.10, -0.01, 1.70)), 'gasket': gp('GAS', (0.58, -0.01, 1.215)),
        'filter': gp('FIL', (-0.35, -0.01, 1.24)), 'aroma': gp('FUN', (0.0, -0.01, 1.15)),
        'steam': gp('DEP', (0.3, -0.03, STATE.get('L', 0.7) + 0.08)),
        'water': gp('DEP', (-0.35, -0.01, max(STATE.get('L', 0.4) * 0.5, 0.1))),
    }
    s = STATE.get('stove', 0)
    zg = lerp(0.0, -0.42 + STOVE.location.z, s) if s > 0.01 else 0.0
    rg = lerp(0.88, 1.75, s)
    rxs = ROOT.scale.x
    cx = ROOT.location.x if s < 0.5 else 0
    A['sh_c'] = proj((cx, 0.0 if s < 0.5 else 0.1, zg)); A['sh_x'] = proj((cx + rg * rxs, 0, zg)); A['sh_y'] = proj((cx, -rg * (0.75 if s > 0.5 else 1) * rxs, zg))
    A['sh_o'] = round(min(1.0, ROOT.scale.x), 3)
    cpa = CUP.scale.x
    A['cup_c'] = proj((1.40, -0.45, 0)); A['cup_x'] = proj((1.40 + 0.42, -0.45, 0)); A['cup_y'] = proj((1.40, -0.45 - 0.42, 0)); A['cup_o'] = round(cpa, 3)
    return A

# ---------------------------------------------------------------- main loop
if '-' in FRAMES and ',' not in FRAMES:
    a, b = FRAMES.split('-'); flist = list(range(int(a), int(b) + 1))
else:
    flist = [int(x) for x in FRAMES.split(',')]
anc_path = os.path.join(OUT, 'anchors_%s.json' % FRAMES.replace(',', '_')[:40])
ANC = {}
tt = time.time()
for n, f in enumerate(flist):
    t = f / FPS
    update(t)
    path = os.path.join(OUT, 'f_%04d.png' % f)
    ANC[f] = anchors(t)
    if not os.path.exists(path):
        sc.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, 'render %.2fs' % (time.time() - t0), flush=True)
    if n % 24 == 0:
        json.dump(ANC, open(anc_path, 'w'))
json.dump(ANC, open(anc_path, 'w'))
print('DONE', len(flist), 'frames in %.1fs' % (time.time() - tt))
