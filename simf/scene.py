# Si el Mundo Fuera - "¿Que pasaria si los humanos desaparecieran?"
# Blender (bpy) + Workbench. Uso: python3 scene.py START END [STEP] [OUTDIR]
import bpy, bmesh, math, random, sys, os, time
from mathutils import Vector, Matrix, Euler, Quaternion

FPS = 24
MAIN_DUR = 72.5
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
FONT = os.path.join(ASSETS, 'Poppins-Black.ttf')
R = random.Random(11)

# ---------------------------------------------------------------- helpers
def hx(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (c[0], c[1], c[2], a)

def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sstep(a, b, t):
    x = clamp((t - a) / (b - a)) if b != a else (1.0 if t >= b else 0.0)
    return x * x * (3 - 2 * x)
def ease_out_back(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop(t, t0, d=0.45):
    if t < t0: return 0.0
    return ease_out_back((t - t0) / d)

_mats = {}
def mat(h, a=1.0, name=None):
    key = name or (h, a)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name or ('m_' + h.strip('#') + ('_%g' % a)))
    m.diffuse_color = hx(h, a)
    if a < 1.0:
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
    _mats[key] = m
    return m

def uniq_mat(h, a=1.0, name='u'):
    m = bpy.data.materials.new(name)
    m.diffuse_color = hx(h, a)
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

COL = bpy.context.scene.collection
def link(o, parent=None):
    COL.objects.link(o)
    if parent: o.parent = parent
    return o

def mesh_obj(name, bm, m, loc=(0, 0, 0), parent=None, smooth=False, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    if smooth:
        for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc; o.rotation_euler = rot
    if m is not None: me.materials.append(m)
    return link(o, parent)

def bm_box(sx, sy, sz, bevel=0.0, z0=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if z0: v.co.z += sz / 2
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
    return bm

def box(name, loc, size, m, bevel=0.0, parent=None, z0=False, rot=(0, 0, 0)):
    return mesh_obj(name, bm_box(*size, bevel=bevel, z0=z0), m, loc, parent, rot=rot)

def bm_cyl(r, h, seg=24, r2=None, z0=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    if z0:
        for v in bm.verts: v.co.z += h / 2
    return bm

def cyl(name, loc, r, h, m, seg=24, r2=None, parent=None, z0=False, rot=(0, 0, 0), smooth=True):
    return mesh_obj(name, bm_cyl(r, h, seg, r2, z0), m, loc, parent, smooth=smooth, rot=rot)

def sphere(name, loc, r, m, parent=None, seg=(16, 10), scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=r)
    for v in bm.verts: v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return mesh_obj(name, bm, m, loc, parent, smooth=True)

def torus(name, loc, R1, r1, m, parent=None, seg=48, rot=(0, 0, 0)):
    bm = bmesh.new()
    rs = 8
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(rs):
            b = 2 * math.pi * j / rs
            x = (R1 + r1 * math.cos(b)) * math.cos(a)
            y = (R1 + r1 * math.cos(b)) * math.sin(a)
            z = r1 * math.sin(b)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for i in range(seg):
        for j in range(rs):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rs], verts[i][(j + 1) % rs]))
    return mesh_obj(name, bm, m, loc, parent, smooth=True, rot=rot)

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc
    return link(o, parent)

def curve(name, pts, depth, m, parent=None, loc=(0, 0, 0)):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.bevel_depth = depth; cu.bevel_resolution = 2; cu.resolution_u = 8
    cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); o.location = loc
    cu.materials.append(m)
    return link(o, parent)

_font = None
def font():
    global _font
    if _font is None: _font = bpy.data.fonts.load(FONT)
    return _font

def text(name, body, size, m, parent=None, loc=(0, 0, 0), align='CENTER', extrude=0.04, offset=0.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = font()
    cu.size = size; cu.extrude = extrude * size; cu.align_x = align; cu.align_y = 'CENTER'
    cu.offset = offset; cu.resolution_u = 4
    cu.bevel_depth = 0.0
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); o.location = loc
    return link(o, parent)

def text_width(o):
    bpy.context.view_layer.update()
    return o.dimensions.x

# ---------------------------------------------------------------- scene setup
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.fps = FPS
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.0
sc.display.render_aa = '5'
sh = sc.display.shading
sh.light = 'STUDIO'
try: sh.studio_light = 'paint.sl'
except Exception: pass
sh.color_type = 'TEXTURE'
sh.show_shadows = True; sh.shadow_intensity = 0.55
sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.8; sh.cavity_valley_factor = 1.0
sh.curvature_ridge_factor = 0.6; sh.curvature_valley_factor = 0.8
sh.show_object_outline = True; sh.object_outline_color = (0, 0, 0)
sh.show_specular_highlight = False
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.display.shadow_shift = 0.05
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'

# palette (muted night)
NAVY = '#1d1a52'; NAVY2 = '#14123a'; ORANGE = '#ff7a1a'; LBLUE = '#8fa8ff'; WHITE = '#ffffff'
M_WHITE = mat(WHITE); M_OR = mat(ORANGE); M_BLACK = mat('#000000'); M_NAVY = mat(NAVY); M_LB = mat(LBLUE)

# ================================================================= CITY
CITY = empty('CITY')
plat_m = mat('#2c2a5e'); soil_m = mat('#5a4636'); tun_m = mat('#24223f')
pb = bm_cyl(6.0, 1.6, seg=72)
for v in pb.verts: v.co.z -= 0.8
platform = mesh_obj('platform', pb, plat_m, parent=CITY, smooth=False)
platform.data.materials.append(soil_m); platform.data.materials.append(tun_m)
def boolean(target, cutter_bm, mat_index_mat):
    c = mesh_obj('cut', cutter_bm, mat_index_mat)
    md = target.modifiers.new('b', 'BOOLEAN'); md.object = c; md.operation = 'DIFFERENCE'
    md.solver = 'EXACT'; md.material_mode = 'TRANSFER'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    target.modifiers.clear(); old = target.data; target.data = me
    bpy.data.objects.remove(c)
cbm = bm_box(14, 3, 4)
for v in cbm.verts: v.co.y += -4.6 - 1.5
boolean(platform, cbm, soil_m)
tbm = bm_box(3.0, 7.4, 1.0)
for v in tbm.verts: v.co.y += -4.6 + 3.5 - 0.2; v.co.z += -0.85
boolean(platform, tbm, tun_m)
rim = torus('rim', (0, 0, -0.02), 6.0, 0.06, M_OR, parent=CITY, seg=96)

# ground tiles
grass_m = mat('#3d5a4a'); road_m = mat('#33344a'); line_m = mat('#9a9aa8'); side_m = mat('#46476a')
box('roadX', (0, 0, 0.02), (11.6, 0.9, 0.04), road_m, parent=CITY)
box('roadY', (0, -1.0, 0.021), (0.9, 7.4, 0.04), road_m, parent=CITY)
for i in range(-5, 6):
    if i == 0: continue
    box('dashX%d' % i, (i * 1.0, 0, 0.045), (0.35, 0.05, 0.01), line_m, parent=CITY)
for i, y in enumerate([-3.8, -2.6, -1.6, 1.4]):
    box('dashY%d' % i, (0, y, 0.046), (0.05, 0.3, 0.01), line_m, parent=CITY)
# grass blocks
for (x, y, sx, sy) in [(-2.9, -2.4, 4.6, 3.6), (2.9, -2.4, 4.6, 3.6), (-2.9, 1.45, 4.8, 1.9), (2.9, 1.45, 4.8, 1.9), (0, 4.8, 9.0, 1.9)]:
    box('blk%g_%g' % (x, y), (x, y, 0.015), (sx, sy, 0.03), side_m, parent=CITY)
# river
riv_bed = box('riverbed', (0, 3.2, 0.0), (11.8, 1.25, 0.03), mat('#1c2a55'), parent=CITY)
river = box('river', (0, 3.2, 0.05), (11.6, 1.2, 0.06), mat('#4f86d8', 0.55), parent=CITY)

# buildings
win_on = mat('#ffd27a', name='win_on'); win_off = mat('#1b1c38', name='win_off'); win_dim = mat('#c79a52', name='win_dim')
bcols = ['#4b4f7d', '#5a5d8c', '#3f4a6b', '#66698f', '#525e80', '#6f6488', '#495a78']
BUILD = []
spots = [(-1.45, -1.45, 6), (-3.1, -1.35, 8), (-1.5, -3.15, 4), (-3.3, -3.0, 5), (-4.6, -1.6, 3),
         (1.5, -1.45, 7), (3.15, -1.4, 5), (1.55, -3.15, 5), (3.35, -3.0, 6), (4.6, -1.7, 3),
         (-1.5, 1.45, 5), (-3.2, 1.5, 4), (1.6, 1.45, 4), (3.3, 1.5, 6), (-4.6, 1.2, 3), (4.6, 1.2, 3)]
FH = 0.34
for bi, (x, y, nf) in enumerate(spots):
    w = R.uniform(0.85, 1.1); d = R.uniform(0.85, 1.05)
    col = mat(bcols[bi % len(bcols)])
    root = empty('b%d' % bi, (x, y, 0.04), CITY)
    floors = []
    for f in range(nf):
        fl = empty('b%d_f%d' % (bi, f), (0, 0, f * FH + FH / 2), root)
        box('b%d_fb%d' % (bi, f), (0, 0, 0), (w, d, FH * 0.98), col, bevel=0.025, parent=fl)
        # windows (one object per floor)
        wb = bmesh.new()
        for side in range(4):
            for k in (-0.22, 0.22):
                cb = bm_box(0.16, 0.02, 0.17)
                ang = side * math.pi / 2
                ext = (d if side % 2 == 0 else w) / 2 + 0.005
                lat = k * (w if side % 2 == 0 else d) / 0.9
                M = Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((lat, -ext, 0))
                bmesh.ops.transform(cb, matrix=M, verts=cb.verts)
                tmp = bpy.data.meshes.new('tmp'); cb.to_mesh(tmp); cb.free(); wb.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        wo = mesh_obj('b%d_w%d' % (bi, f), wb, win_on, parent=fl)
        wo.material_slots[0].link = 'OBJECT'; wo.material_slots[0].material = win_on
        floors.append(dict(e=fl, win=wo, z=f * FH + FH / 2))
    roof = box('b%d_roof' % bi, (0, 0, 0.06 + FH / 2), (w * 1.04, d * 1.04, 0.1), mat('#2f3150'), bevel=0.02, parent=floors[-1]['e'])
    if bi % 3 == 0:
        cyl('b%d_ant' % bi, (0.2, 0.1, 0.35 + FH / 2), 0.02, 0.5, M_LB, seg=6, parent=floors[-1]['e'])
    BUILD.append(dict(root=root, floors=floors, w=w, d=d, x=x, y=y, nf=nf))

# window off order & flicker
ALLWIN = [(bi, fi) for bi, b in enumerate(BUILD) for fi in range(len(b['floors']))]
R.shuffle(ALLWIN)
OFF_T = {}
n = len(ALLWIN)
for i, k in enumerate(ALLWIN):
    OFF_T[k] = 16.2 + 3.9 * (i / (n - 1)) + R.uniform(-0.08, 0.08)
FLICK = {k: R.random() < 0.25 for k in ALLWIN}

# trees
tree_m = mat('#3f7a4c'); tree_m2 = mat('#4d8a52'); trunk_m = mat('#6b4a33')
TREES = []
tree_spots = [(-0.8, 4.6), (-2.2, 5.0), (-3.6, 4.5), (0.9, 4.9), (2.4, 4.5), (3.7, 4.8), (-0.75, 2.3), (0.75, 2.3),
              (-4.9, -0.75), (4.9, -0.7), (-2.3, -0.75), (2.3, -0.7), (-0.75, -4.2), (0.75, -4.2)]
for i, (x, y) in enumerate(tree_spots):
    t = empty('tree%d' % i, (x, y, 0.03), CITY)
    cyl('trk%d' % i, (0, 0, 0.1), 0.04, 0.2, trunk_m, seg=8, parent=t)
    cyl('fol%d' % i, (0, 0, 0.36), 0.2, 0.42, tree_m if i % 2 else tree_m2, seg=12, r2=0.0, parent=t)
    TREES.append(t)

# BRIDGE over river at x=0 (y 2.4 .. 4.0)
steel = mat('#8fa0d8', name='steel')
BR = []
for side, (y0, sgn) in enumerate([(2.35, 1), (4.05, -1)]):
    piv = empty('brp%d' % side, (0, y0, 0.32), CITY)
    L = 0.85
    box('deck%d' % side, (0, sgn * L / 2, 0), (0.95, L, 0.08), steel, parent=piv)
    for xs in (-0.45, 0.45):
        pts = [(xs, 0, 0.04), (xs, sgn * L * 0.5, 0.45), (xs, sgn * L, 0.62)]
        curve('arch%d%g' % (side, xs), pts, 0.035, steel, parent=piv)
        for k in (0.3, 0.6):
            hz = 0.04 + 0.5 * math.sin(k * math.pi / 2) * 1.1
            cyl('hng%d%g%g' % (side, xs, k), (xs, sgn * L * k, hz / 2), 0.012, hz, steel, seg=6, parent=piv)
        box('rail%d%g' % (side, xs), (xs, sgn * L / 2, 0.07), (0.04, L, 0.06), steel, parent=piv)
    BR.append(dict(piv=piv, y0=y0, sgn=sgn))
for side, y0 in enumerate([2.35, 4.05]):
    box('pier%d' % side, (0, y0, 0.15), (1.05, 0.22, 0.3), mat('#4a4b66'), parent=CITY)

# METRO (inside tunnel)
rail_m = mat('#7c7f9a')
for xs in (-0.35, 0.35):
    box('trail%g' % xs, (xs, -1.6, -1.31), (0.05, 6.5, 0.05), rail_m, parent=CITY)
train = empty('train', (0, -2.6, -1.0), CITY)
box('tbody', (0, 0, 0), (1.15, 3.6, 0.55), mat('#c9cde0'), bevel=0.08, parent=train)
box('tstripe', (0, 0, -0.08), (1.17, 3.62, 0.08), M_OR, parent=train)
box('tfront', (0, -1.81, 0.08), (0.8, 0.02, 0.22), mat('#2b3a66'), parent=train)
for i in range(4):
    box('twinL%d' % i, (-0.585, -1.2 + i * 0.8, 0.1), (0.02, 0.45, 0.18), mat('#2b3a66'), parent=train)
for i in range(3):
    box('tlamp%d' % i, (-0.9 + i * 0.9, -4.3, -0.4), (0.25, 0.08, 0.05), mat('#ffd27a'), parent=CITY)
water = box('water', (0, -1.0, -1.35), (2.98, 7.15, 1.0), mat('#4f86d8', 0.6), parent=CITY, z0=True)
BUBBLES = []
bub_m = mat('#cfe3ff', 0.85)
for i in range(22):
    b = sphere('bub%d' % i, (R.uniform(-1.3, 1.3), R.uniform(-4.55, -4.2), -1.3), R.uniform(0.035, 0.08), bub_m, parent=CITY, seg=(10, 6))
    BUBBLES.append(dict(o=b, x=b.location.x, y=b.location.y, ph=R.random(), sp=R.uniform(0.35, 0.7)))

# NATURE: roots and vines
root_m = mat('#7a5537'); vine_m = mat('#4f9a55'); leaf_m = mat('#62b062')
ROOTS = []
root_paths = [
    [(-2.3, -0.75, 0.05), (-1.7, -0.45, 0.12), (-1.2, -0.1, 0.06), (-0.4, 0.15, 0.1), (0.3, 0.05, 0.05)],
    [(2.3, -0.7, 0.05), (1.8, -0.2, 0.1), (1.2, 0.25, 0.06), (0.6, 0.35, 0.1)],
    [(-0.75, -4.2, 0.05), (-0.3, -3.6, 0.1), (0.15, -3.0, 0.05), (0.05, -2.3, 0.1)],
    [(0.75, 2.3, 0.05), (0.3, 1.7, 0.1), (-0.1, 1.0, 0.06), (0.25, 0.4, 0.09)],
    [(-4.9, -0.75, 0.05), (-4.3, -0.2, 0.1), (-3.6, 0.2, 0.06), (-3.0, -0.1, 0.1)],
    [(4.9, -0.7, 0.05), (4.3, -0.1, 0.1), (3.7, 0.25, 0.06)],
]
for i, p in enumerate(root_paths):
    c = curve('root%d' % i, p, 0.045, root_m, parent=CITY)
    c.data.bevel_factor_end = 0.0
    ROOTS.append(c)
CRACKS = []
crack_m = mat('#27283a')
for i, (x, y) in enumerate([(-1.0, 0.0), (-0.3, 0.15), (1.4, 0.2), (0.0, -3.1), (0.0, 1.0), (-3.7, 0.15), (3.8, 0.1), (0.2, -2.2)]):
    c = box('crack%d' % i, (x, y, 0.045), (0.32, 0.26, 0.05), crack_m, parent=CITY, rot=(0, 0, R.uniform(0, 3)))
    CRACKS.append(dict(o=c, rx=R.uniform(-0.5, 0.5), ry=R.uniform(-0.5, 0.5), rz=c.rotation_euler.z))
VINES = []
for bi in [0, 1, 3, 5, 7, 8, 10, 13, 11, 6]:
    b = BUILD[bi]
    h = b['nf'] * FH
    for k, side in enumerate([(0, -1), (1, 0)]):
        if k == 1 and bi % 2: continue
        sx, sy = side
        off = (b['w'] / 2 + 0.03) if sx else (b['d'] / 2 + 0.03)
        pts = []
        nseg = max(3, b['nf'])
        lat0 = R.uniform(-0.25, 0.25)
        for j in range(nseg + 1):
            z = 0.05 + h * 0.95 * j / nseg
            lat = lat0 + 0.18 * math.sin(j * 1.7 + bi)
            if sx: pts.append((b['x'] + off, b['y'] + lat, z))
            else: pts.append((b['x'] + lat, b['y'] - off, z))
        c = curve('vine%d_%d' % (bi, k), pts, 0.03, vine_m, parent=CITY)
        c.data.bevel_factor_end = 0.0
        leaves = []
        for j in range(1, nseg + 1):
            p = Vector(pts[j]); p2 = Vector(pts[j - 1]); pm = (p + p2) / 2
            lf = sphere('leaf%d_%d_%d' % (bi, k, j), pm + Vector((0.04 * sx, -0.04 * (1 - abs(sx)), 0)), 0.075, leaf_m, parent=CITY, seg=(8, 5), scale=(1, 1, 0.6))
            lf.scale = (0, 0, 0)
            leaves.append((lf, j / nseg))
        VINES.append(dict(c=c, leaves=leaves, bi=bi, t0=29.0 + R.uniform(0, 2.5) + (0 if k == 0 else 0.6)))

# animals in city (birds) on rooftops (small)
# ================================================================= EARTH
E_POS = Vector((0, 2, 15))
EARTH = empty('EARTH', E_POS)
ESPIN = empty('ESPIN', (0, 0, 0), EARTH)
sphere('ocean', (0, 0, 0), 1.6, mat('#3d66c4'), parent=ESPIN, seg=(40, 24))
land_m = mat('#5aa060'); land2 = mat('#7fb36a'); ice_m = mat('#e8eefc')
def surf(lat, lon, r=1.6):
    la, lo = math.radians(lat), math.radians(lon)
    return Vector((r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la)))
for i, (la, lo, s) in enumerate([(40, 0, 0.55), (15, 20, 0.6), (-10, 25, 0.5), (50, 60, 0.6), (30, 90, 0.55),
                                 (45, -100, 0.55), (20, -90, 0.4), (-15, -60, 0.55), (-30, 135, 0.45), (60, 120, 0.5),
                                 (5, -20, 0.35), (-35, -65, 0.35), (55, -40, 0.3)]):
    p = surf(la, lo, 1.52)
    o = sphere('land%d' % i, p, s, land_m if i % 3 else land2, parent=ESPIN, seg=(14, 8), scale=(1, 1.25, 0.32))
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(p.normalized()) @ Quaternion((0, 0, 1), R.uniform(0, 3))
sphere('icen', (0, 0, 1.5), 0.55, ice_m, parent=ESPIN, seg=(14, 8), scale=(1, 1, 0.3))
sphere('ices', (0, 0, -1.5), 0.55, ice_m, parent=ESPIN, seg=(14, 8), scale=(1, 1, 0.3))
# little people
PEOPLE = []
pcols = ['#ff7a1a', '#8fa8ff', '#f2c14e', '#e86a92', '#6fd3b0', '#ffffff', '#b38cff', '#ff9f5a', '#7ad0ff', '#f5e0a0']
skin_m = mat('#f1c9a5')
ppos = [(35, -95), (10, -70), (-20, -110), (50, -75), (25, -125), (-5, -90), (40, -55), (-30, -80), (15, -105), (55, -110), (0, -50), (-15, -130)]
PUFF_T = [1.42, 1.84, 2.10, 2.36, 3.24, 3.58, 4.26, 4.48, 5.24, 5.46, 6.78, 7.52]
for i, (la, lo) in enumerate(ppos):
    p = surf(la, lo, 1.6)
    e = empty('pp%d' % i, p, ESPIN)
    e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(p.normalized())
    body = empty('ppb%d' % i, (0, 0, 0), e)
    cm = mat(pcols[i % len(pcols)])
    cyl('ppbody%d' % i, (0, 0, 0.11), 0.06, 0.2, cm, seg=12, r2=0.045, parent=body)
    sphere('pphead%d' % i, (0, 0, 0.26), 0.055, skin_m, parent=body, seg=(10, 6))
    puffs = []
    for k in range(5):
        a = k * 2 * math.pi / 5
        pf = sphere('puff%d_%d' % (i, k), (0.09 * math.cos(a), 0.09 * math.sin(a), 0.14 + 0.05 * (k % 2)), 0.07, mat('#f4f4ff'), parent=e, seg=(10, 6))
        pf.scale = (0, 0, 0)
        puffs.append((pf, Vector(pf.location)))
    PEOPLE.append(dict(body=body, puffs=puffs, t=PUFF_T[i]))
# radio rings
RINGS = []
for i in range(5):
    m = uniq_mat(ORANGE, 1.0, 'ring%d' % i)
    o = torus('ring%d' % i, E_POS, 1.0, 0.035, m, seg=72)
    o.scale = (0, 0, 0)
    RINGS.append(dict(o=o, m=m, t0=60.75 + i * 0.7))

# ================================================================= CHERNOBYL MAP
M_POS = Vector((16, 0, 0))
MAP = empty('MAP', M_POS)
mb = bm_cyl(4.2, 0.6, seg=64)
for v in mb.verts: v.co.z -= 0.3
mesh_obj('mapplat', mb, plat_m, parent=MAP)
torus('maprim', (0, 0, -0.02), 4.2, 0.05, M_OR, parent=MAP, seg=96)
cyl('mapsea', (0, 0, 0.03), 4.0, 0.05, mat('#2f4f8f'), seg=64, parent=MAP)
land_cols = ['#7d8f62', '#8a9a6a', '#6f8458', '#94a072', '#7a8a5c']
for i, (x, y, sx, sy) in enumerate([(-0.5, 0.3, 2.6, 2.0), (1.2, 1.0, 1.6, 1.4), (-1.6, -1.0, 1.6, 1.3), (1.0, -1.2, 1.9, 1.3), (-0.2, 2.0, 2.0, 0.9), (-2.2, 1.0, 1.2, 1.4)]):
    sphere('cty%d' % i, (x, y, 0.08), 1.0, mat(land_cols[i % 5]), parent=MAP, seg=(18, 8), scale=(sx, sy, 0.06))
curve('mapriver', [(-1.6, 2.6, 0.15), (-0.6, 1.2, 0.15), (0.3, 0.4, 0.15), (0.2, -0.8, 0.15), (0.9, -2.4, 0.15)], 0.04, mat('#5a8fe0'), parent=MAP)
for i in range(16):
    a = R.uniform(0, 6.28); r = R.uniform(0.9, 2.6)
    t = empty('mtree%d' % i, (r * math.cos(a), r * math.sin(a), 0.12), MAP)
    cyl('mtf%d' % i, (0, 0, 0.14), 0.11, 0.26, tree_m2 if i % 2 else tree_m, seg=10, r2=0, parent=t)
CH_DOT = Vector((0.3, 0.4, 0.15))
dot = cyl('chdot', CH_DOT, 0.16, 0.08, M_OR, seg=24, parent=MAP)
dot_ring = torus('chring', CH_DOT, 0.3, 0.03, uniq_mat(ORANGE, 1, 'chring'), parent=MAP)
pin = empty('pin', CH_DOT, MAP)
cyl('pinstick', (0, 0, 0.3), 0.025, 0.6, M_WHITE, seg=8, parent=pin)
sphere('pinhead', (0, 0, 0.65), 0.13, M_OR, parent=pin, seg=(14, 8))
pin.scale = (0, 0, 0)
# toy animals
def animal(name, kind, loc, rotz, parent):
    root = empty(name, loc, parent); root.rotation_euler = (0, 0, rotz)
    a = empty(name + 'a', (0, 0, 0), root)
    if kind == 'wolf':
        c = mat('#8b8fa0'); c2 = mat('#c9ccd8')
        sphere(name + 'b', (0, 0, 0.32), 0.3, c, a, scale=(1.3, 0.62, 0.6))
        sphere(name + 'h', (0.42, 0, 0.48), 0.16, c, a, scale=(1.05, 0.9, 0.9))
        sphere(name + 'sn', (0.58, 0, 0.44), 0.08, c2, a, scale=(1.3, 0.8, 0.7))
        sphere(name + 'nose', (0.68, 0, 0.46), 0.03, M_BLACK, a, seg=(8, 5))
        for s in (-1, 1):
            cyl(name + 'e%d' % s, (0.4, s * 0.08, 0.66), 0.05, 0.12, c, seg=8, r2=0, parent=a)
            sphere(name + 'eye%d' % s, (0.54, s * 0.07, 0.53), 0.022, M_BLACK, a, seg=(8, 5))
        for lx in (-0.22, 0.22):
            for s in (-1, 1):
                cyl(name + 'l%g%d' % (lx, s), (lx, s * 0.1, 0.11), 0.05, 0.22, c, seg=8, parent=a)
        curve(name + 't', [(-0.35, 0, 0.38), (-0.55, 0, 0.3), (-0.68, 0, 0.2)], 0.05, c, a)
    elif kind == 'horse':
        c = mat('#9a6a45'); c2 = mat('#4a3426')
        sphere(name + 'b', (0, 0, 0.55), 0.32, c, a, scale=(1.45, 0.62, 0.62))
        cyl(name + 'n', (0.42, 0, 0.78), 0.1, 0.4, c, seg=10, parent=a, rot=(0, 0.55, 0))
        sphere(name + 'h', (0.6, 0, 0.96), 0.13, c, a, scale=(1.5, 0.75, 0.8))
        box(name + 'mane', (0.44, 0, 0.88), (0.08, 0.06, 0.34), c2, parent=a, rot=(0, 0.55, 0))
        for s in (-1, 1):
            sphere(name + 'eye%d' % s, (0.66, s * 0.08, 1.0), 0.022, M_BLACK, a, seg=(8, 5))
            cyl(name + 'ear%d' % s, (0.55, s * 0.06, 1.1), 0.035, 0.1, c, seg=8, r2=0, parent=a)
        for lx in (-0.3, 0.3):
            for s in (-1, 1):
                cyl(name + 'l%g%d' % (lx, s), (lx, s * 0.11, 0.2), 0.05, 0.42, c, seg=8, parent=a)
        curve(name + 't', [(-0.45, 0, 0.62), (-0.6, 0, 0.45), (-0.62, 0, 0.3)], 0.05, c2, a)
    else:  # bear
        c = mat('#5e4330'); c2 = mat('#a07a5a')
        sphere(name + 'b', (0, 0, 0.42), 0.4, c, a, scale=(1.3, 0.85, 0.85))
        sphere(name + 'h', (0.5, 0, 0.62), 0.22, c, a)
        sphere(name + 'sn', (0.7, 0, 0.58), 0.09, c2, a, scale=(1.1, 0.9, 0.8))
        sphere(name + 'nose', (0.79, 0, 0.6), 0.035, M_BLACK, a, seg=(8, 5))
        for s in (-1, 1):
            sphere(name + 'ear%d' % s, (0.45, s * 0.16, 0.82), 0.07, c, a, seg=(10, 6))
            sphere(name + 'eye%d' % s, (0.66, s * 0.09, 0.69), 0.025, M_BLACK, a, seg=(8, 5))
        for lx in (-0.28, 0.28):
            for s in (-1, 1):
                cyl(name + 'l%g%d' % (lx, s), (lx, s * 0.18, 0.12), 0.1, 0.24, c, seg=10, parent=a)
    root.scale = (0, 0, 0)
    return root
ANIMALS = [
    dict(o=animal('wolf', 'wolf', (-1.3, -0.6, 0.12), -0.5, MAP), t=41.26),
    dict(o=animal('horse', 'horse', (1.6, -0.9, 0.12), 2.6, MAP), t=41.80),
    dict(o=animal('bear', 'bear', (-0.2, -1.9, 0.12), 1.2, MAP), t=42.96),
]

# ================================================================= PYRAMIDS + BOTTLE
P_POS = Vector((-16, 0, 0))
PYR = empty('PYR', P_POS)
pbm = bm_cyl(4.2, 0.6, seg=64)
for v in pbm.verts: v.co.z -= 0.3
mesh_obj('pyrplat', pbm, plat_m, parent=PYR)
torus('pyrrim', (0, 0, -0.02), 4.2, 0.05, M_OR, parent=PYR, seg=96)
cyl('sand', (0, 0, 0.03), 4.0, 0.06, mat('#b8955e'), seg=64, parent=PYR)
for i, (x, y, s) in enumerate([(-0.6, 0.8, 1.6), (1.3, 1.6, 1.25), (-2.2, 2.0, 0.9)]):
    cyl('pyr%d' % i, (x, y, 0.06 + s * 0.7 / 2), s, s * 0.7 * 1.0, mat('#d9b878') if i != 1 else mat('#cfa968'), seg=4, r2=0.0, parent=PYR, rot=(0, 0, math.pi / 4), smooth=False)
for i in range(6):
    a = R.uniform(0, 6.28); r = R.uniform(2.4, 3.6)
    sphere('dune%d' % i, (r * math.cos(a), r * math.sin(a), 0.06), 0.5, mat('#c4a068'), parent=PYR, seg=(12, 6), scale=(1.4, 0.9, 0.18))
BOT_POS = Vector((1.7, -1.7, 0.06))
BOTTLE = empty('bottle', BOT_POS, PYR)
bot_m = mat('#9fd6ff', 0.6)
cyl('bbody', (0, 0, 0.45), 0.28, 0.9, bot_m, seg=24, parent=BOTTLE)
cyl('bshoulder', (0, 0, 1.0), 0.28, 0.22, bot_m, seg=24, r2=0.1, parent=BOTTLE)
cyl('bneck', (0, 0, 1.18), 0.1, 0.16, bot_m, seg=16, parent=BOTTLE)
cyl('bcap', (0, 0, 1.3), 0.12, 0.12, M_OR, seg=16, parent=BOTTLE)
cyl('blabel', (0, 0, 0.5), 0.29, 0.3, M_WHITE, seg=24, parent=BOTTLE)
cyl('blabel2', (0, 0, 0.5), 0.295, 0.1, M_LB, seg=24, parent=BOTTLE)
BOTTLE.scale = (0, 0, 0)

# ================================================================= LOGO (final)
LOGO = empty('LOGO', E_POS + Vector((0, -3.0, 0.4)))
limg = bpy.data.images.load(os.path.join(ASSETS, 'logo.png'))
lm = bpy.data.materials.new('logo_m'); lm.use_nodes = True
nt = lm.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = limg
tx.interpolation = 'Cubic'
nt.links.new(tx.outputs[0], nt.nodes['Principled BSDF'].inputs[0]); nt.nodes.active = tx
lbm = bmesh.new()
LR = 1.35
bmesh.ops.create_circle(lbm, cap_ends=True, cap_tris=False, segments=96, radius=LR)
uvl = lbm.loops.layers.uv.new('UVMap')
for f in lbm.faces:
    for l in f.loops:
        l[uvl].uv = (0.5 + l.vert.co.x / LR * 0.482, 0.5 + l.vert.co.y / LR * 0.482)
logo_face = mesh_obj('logoface', lbm, lm, (0, 0, 0.061), LOGO)
cyl('logoback', (0, 0, 0), LR + 0.01, 0.12, mat('#1d1a52'), seg=96, parent=LOGO)
torus('logorim', (0, 0, 0.02), LR + 0.02, 0.06, M_OR, parent=LOGO, seg=96)
LOGO.scale = (0, 0, 0)

# ================================================================= CAMERA
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 30; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 30
cam_d.clip_start = 0.05; cam_d.clip_end = 200
CAM = bpy.data.objects.new('cam', cam_d); link(CAM); sc.camera = CAM
DCN = 4.0
hh = DCN * (cam_d.sensor_height / 2) / cam_d.lens
hw = hh * 1080 / 1920
PXU = 960 / hh
SF = 0.15
# ================================================================= SIGNS (billboards)
SIGNS = []
def make_sign(name, lines, size, anchor, parent_world=True, panel=True, leader=None, badge=None, cam_y=None, cam_x=540):
    root = empty(name, anchor)
    inner = empty(name + '_in', (0, 0, 0), root)
    rows = []
    maxw = 0
    lh = size * 1.25
    for li, segs in enumerate(lines):
        objs = []
        for si, (txt, col, sz) in enumerate(segs):
            m = M_OR if col == 'o' else M_WHITE
            o = text('%s_t%d_%d' % (name, li, si), txt, size * sz, m, inner, align='LEFT')
            ob = text('%s_o%d_%d' % (name, li, si), txt, size * sz, M_BLACK, inner, align='LEFT', offset=0.07 * size * sz, extrude=0.02)
            objs.append((o, ob, text_width(o)))
        w = sum(x[2] for x in objs) + size * 0.25 * (len(objs) - 1)
        rows.append((objs, w)); maxw = max(maxw, w)
    n = len(rows)
    bx0 = 0
    if badge:
        bx0 = size * 0.9
    for li, (objs, w) in enumerate(rows):
        y = (n - 1) * lh / 2 - li * lh
        x = -w / 2 + bx0 / 2
        for (o, ob, ww) in objs:
            o.location = (x, y, 0.06); ob.location = (x, y, 0.01)
            x += ww + size * 0.25
    W = maxw + size * 0.9 + bx0; H = n * lh + size * 0.55
    if panel:
        box(name + '_panel', (0, 0, -0.06), (W, H, 0.1), mat(NAVY), bevel=min(0.12, H * 0.2), parent=inner)
        box(name + '_bar', (0, -H / 2 + 0.02, -0.0), (W * 0.6, 0.05 * size / 0.4, 0.05), M_OR, parent=inner)
    if badge:
        bx = -W / 2 + size * 0.75
        cyl(name + '_badge', (bx, 0, 0.0), size * 0.55, 0.08, M_OR, seg=32, parent=inner)
        bt = text(name + '_bt', badge, size * 0.85, M_WHITE, inner, loc=(bx, -size * 0.02, 0.07), align='CENTER')
    ldr = None
    if leader is not None:
        ldr = cyl(name + '_ldr', (0, 0, 0), 0.025, 1.0, M_WHITE, seg=8)
        ldr.rotation_mode = 'QUATERNION'
        tip = sphere(name + '_tip', leader, 0.07, M_OR, seg=(10, 6))
        ldr['tip'] = tip.name
    root.scale = (0, 0, 0)
    if cam_y is not None:
        root.parent = CAM
        root.location = ((cam_x - 540) / PXU * SF, (960 - cam_y) / PXU * SF, -DCN * SF)
    s = dict(sf=SF if cam_y is not None else 1.0, cam=cam_y is not None, root=root, inner=inner, W=W, H=H, leader=leader, ldr=ldr, tip=None if leader is None else bpy.data.objects[name + '_tip'])
    SIGNS.append(s)
    return s

S_Q = make_sign('signQ', [[('¿Y SI LOS', 'w', 1.0), ('HUMANOS', 'o', 1.0)], [('DESAPARECIERAN?', 'w', 1.0)]], 0.2, (0, 0, 0), cam_y=1440)
S_LUZ = make_sign('signLuz', [[('LAS LUCES', 'w', 1.0), ('SE APAGAN', 'o', 1.0)]], 0.2, (0, 0, 0), cam_y=1480)
S_METRO = make_sign('signMetro', [[('METRO DE', 'w', 1.0), ('NUEVA YORK', 'o', 1.0)]], 0.18, (0, 0, 0), cam_y=1400, leader=Vector((0.9, -4.6, -0.75)))
S_INUN = make_sign('signInun', [[('TÚNELES', 'o', 1.0), ('INUNDADOS', 'w', 1.0)]], 0.2, (0, 0, 0), cam_y=1480)
S_NAT = make_sign('signNat', [[('LA NATURALEZA', 'w', 1.0), ('VUELVE', 'o', 1.0)]], 0.2, (0, 0, 0), cam_y=1480)
S_CH = make_sign('signCh', [[('CHERNÓBIL', 'o', 1.25)], [('40 AÑOS SIN PERSONAS', 'w', 0.8)]], 0.2, (0, 0, 0), cam_y=600, leader=M_POS + CH_DOT + Vector((0, 0, 0.75)))
S_100 = make_sign('sign100', [[('PUENTES DE', 'w', 1.0), ('ACERO', 'o', 1.0)]], 0.2, (0, 0, 0), cam_y=1480, leader=Vector((0, 3.2, 0.5)))
S_SIG = make_sign('signSig', [[('LOS EDIFICIOS', 'w', 1.0), ('SE VIENEN ABAJO', 'o', 1.0)]], 0.18, (0, 0, 0), cam_y=1480)
S_PYR = make_sign('signPyr', [[('PIRÁMIDES', 'o', 1.0)], [('MILES DE AÑOS', 'w', 0.85)]], 0.2, (0, 0, 0), cam_y=1450)
S_BOT = make_sign('signBot', [[('TARDA', 'w', 1.0), ('SIGLOS', 'o', 1.0)], [('EN DESAPARECER', 'w', 1.0)]], 0.2, (0, 0, 0), cam_y=1450, leader=P_POS + BOT_POS + Vector((0.0, 0.0, 0.5)))
S_RAD = make_sign('signRad', [[('SEÑALES DE', 'w', 1.0), ('RADIO', 'o', 1.0)]], 0.2, (0, 0, 0), cam_y=1480)
S_A = make_sign('signA', [[('LAS PIRÁMIDES', 'w', 1.0)]], 0.18, (0, 0, 0), cam_y=1150, badge='A')
S_B = make_sign('signB', [[('EL PLÁSTICO', 'w', 1.0)]], 0.18, (0, 0, 0), cam_y=1310, badge='B')
S_C = make_sign('signC', [[('LAS SEÑALES DE RADIO', 'w', 1.0)]], 0.18, (0, 0, 0), cam_y=1470, badge='C')
S_FOL = make_sign('signFol', [[('SÍGUEME EN', 'w', 0.8)], [('SI EL MUNDO FUERA', 'o', 1.0)]], 0.2, (0, 0, 0), cam_y=1430)

# sign timings: (sign, t_in, t_out)
SIGN_T = [(S_Q, 0.35, 8.2), (S_LUZ, 16.1, 20.6), (S_METRO, 21.0, 24.2), (S_INUN, 25.6, 28.2), (S_NAT, 28.2, 34.6),
          (S_CH, 37.2, 43.4), (S_100, 46.0, 48.6), (S_SIG, 51.0, 53.4), (S_PYR, 55.4, 57.6), (S_BOT, 58.85, 60.4),
          (S_RAD, 61.0, 63.95), (S_A, 64.25, 66.7), (S_B, 64.55, 66.7), (S_C, 64.85, 66.7), (S_FOL, 67.0, 80)]

V = Vector
# keys: time, position, target
KEYS = [
    (0.0, E_POS + V((0.8, -7.6, 0.6)), E_POS + V((0, 0, 0.2))),
    (4.0, E_POS + V((-0.4, -7.9, 0.8)), E_POS + V((0, 0, 0.2))),
    (7.9, E_POS + V((0.3, -8.3, 0.4)), E_POS + V((0, 0, 0.0))),
    (10.8, V((0.0, -16.5, 8.5)), V((0, 0, 0.6))),
    (14.0, V((-6.0, -14.0, 6.8)), V((0, -0.5, 0.9))),
    (17.5, V((-3.5, -11.5, 4.6)), V((0, -0.5, 1.4))),
    (20.4, V((1.2, -11.0, 3.6)), V((0, -1.0, 0.8))),
    (22.6, V((0.6, -10.2, -0.1)), V((0, -3.0, -0.8))),
    (26.2, V((-0.3, -8.8, -0.45)), V((0, -3.0, -0.9))),
    (28.6, V((5.0, -10.0, 4.2)), V((0, -0.6, 0.8))),
    (31.6, V((2.0, -8.4, 3.2)), V((0, -0.8, 0.6))),
    (34.4, V((-4.5, -9.0, 4.6)), V((0, -0.5, 0.9))),
    (36.4, M_POS + V((-1.6, -11.0, 6.5)), M_POS + V((0, -0.2, 2.0))),
    (40.0, M_POS + V((1.2, -10.0, 5.6)), M_POS + V((0.1, -0.3, 2.0))),
    (43.0, M_POS + V((0.2, -8.2, 4.4)), M_POS + V((0, -0.8, 1.8))),
    (45.2, V((6.2, 2.6, 2.6)), V((0, 3.2, 0.4))),
    (48.2, V((4.8, 3.3, 1.7)), V((0, 3.2, 0.3))),
    (50.3, V((4.3, 3.45, 1.5)), V((0, 3.2, 0.15))),
    (51.6, V((-2.0, -14.5, 6.6)), V((0, 0, 1.0))),
    (53.4, V((-5.0, -14.0, 6.6)), V((0, 0, 0.9))),
    (55.4, P_POS + V((-1.4, -9.6, 3.9)), P_POS + V((-0.2, 0.4, 1.3))),
    (57.8, P_POS + V((1.9, -7.8, 2.8)), P_POS + V((1.5, -1.5, 1.1))),
    (59.8, P_POS + V((2.2, -6.6, 2.4)), P_POS + V((1.7, -1.7, 1.0))),
    (61.6, E_POS + V((1.0, -9.5, 0.0)), E_POS + V((0, 0, -0.8))),
    (63.9, E_POS + V((-0.5, -9.8, 0.2)), E_POS + V((0, 0, -0.8))),
    (66.6, E_POS + V((0.2, -9.6, -0.4)), E_POS + V((0, 0, -1.0))),
    (69.0, E_POS + V((0.3, -9.4, -0.2)), E_POS + V((0, 0, -0.8))),
    (73.0, E_POS + V((-0.2, -8.8, -0.2)), E_POS + V((0, 0, -0.8))),
]
def hermite(t, idx):
    ts = [k[0] for k in KEYS]
    if t <= ts[0]: return KEYS[0][idx]
    if t >= ts[-1]: return KEYS[-1][idx]
    i = max(j for j in range(len(ts)) if ts[j] <= t)
    t0, t1 = ts[i], ts[i + 1]; p0, p1 = KEYS[i][idx], KEYS[i + 1][idx]
    def tang(j):
        if j == 0 or j == len(ts) - 1: return V((0, 0, 0))
        return (KEYS[j + 1][idx] - KEYS[j - 1][idx]) / (ts[j + 1] - ts[j - 1]) * 0.85
    m0, m1 = tang(i) * (t1 - t0), tang(i + 1) * (t1 - t0)
    u = (t - t0) / (t1 - t0)
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
    return p0 * h00 + m0 * h10 + p1 * h01 + m1 * h11

def cam_time(t):
    # slow motion around bridge collapse: map time to camera time (slower)
    return t

def set_camera(t):
    ct = cam_time(t)
    p = hermite(ct, 1); tg = hermite(ct, 2)
    CAM.location = p
    d = (tg - p)
    CAM.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ================================================================= COUNTER (parented to camera)
CNT = empty('CNT', (0, 0, 0), CAM)
CNT.location = ((hw - 0.1) * SF, (hh - 125 / PXU) * SF, -DCN * SF)
CNT_SC = 0.72 * SF
CNT_IN = empty('CNT_in', (0, 0, 0), CNT)
cnt_panel = box('cntpanel', (0, 0, -0.03), (1.0, 0.36, 0.05), mat(NAVY), bevel=0.06, parent=CNT_IN)
cnt_edge = box('cntedge', (0, 0, -0.06), (1.0, 0.36, 0.03), M_OR, bevel=0.06, parent=CNT_IN)
clock = empty('clock', (0, 0, 0), CNT_IN)
cyl('clkface', (0, 0, 0), 0.13, 0.03, M_WHITE, seg=32, parent=clock)
torus('clkrim', (0, 0, 0.0), 0.13, 0.018, M_OR, parent=clock, seg=32)
hand1 = empty('hand1', (0, 0, 0.03), clock); box('h1', (0, 0.045, 0), (0.018, 0.09, 0.01), mat('#14123a'), parent=hand1)
hand2 = empty('hand2', (0, 0, 0.035), clock); box('h2', (0, 0.035, 0), (0.022, 0.07, 0.01), M_OR, parent=hand2)
CNT_LABELS = [(8.6, '+1 HORA'), (17.06, '+1 DÍA'), (17.72, '+2 DÍAS'), (24.5, '+POCOS DÍAS'), (27.3, '+UNOS AÑOS'),
              (46.04, '+100 AÑOS'), (50.46, '+500 AÑOS'), (56.88, '+MILES DE AÑOS')]
CNT_W = {}; CNT_T = {}
for i, (_, lab) in enumerate(CNT_LABELS):
    g = empty('cntg%d' % i, (0, 0, 0), CNT_IN)
    t1 = text('cnttxt%d' % i, lab, 0.17, M_WHITE, g, loc=(0, -0.005, 0.0), align='RIGHT', extrude=0.05)
    t2 = text('cnttxto%d' % i, lab, 0.17, M_BLACK, g, loc=(0, -0.005, -0.012), align='RIGHT', extrude=0.02, offset=0.012)
    CNT_W[lab] = text_width(t1); CNT_T[lab] = g
CNT.scale = (0, 0, 0)

# ================================================================= UPDATE
_last = {}
def setvis(o, v):
    o.hide_render = not v
    for c in o.children_recursive: c.hide_render = not v

def billboard(s):
    if s['cam']: return
    s['root'].rotation_euler = CAM.rotation_euler

def update(t):
    set_camera(t)
    bpy.context.view_layer.update()
    # --- earth
    ESPIN.rotation_euler = (0, 0, 0.9 + t * 0.18)
    EARTH.rotation_euler = (0.25, 0, 0)
    for p in PEOPLE:
        dt = t - p['t']
        if dt < 0:
            p['body'].scale = (1, 1, 1 + 0.06 * math.sin(t * 6 + p['t']))
        else:
            k = clamp(dt / 0.12)
            p['body'].scale = (1 + 0.3 * k, 1 + 0.3 * k, max(0.0001, 1 - k)) if dt < 0.12 else (0, 0, 0)
        for pf, base in p['puffs']:
            if 0 <= dt < 0.6:
                s = math.sin(clamp(dt / 0.6) * math.pi) * 1.25
                pf.scale = (s, s, s); pf.location = base * (1 + dt * 2.2)
            else:
                pf.scale = (0, 0, 0)
    # --- windows
    for (bi, fi), toff in OFF_T.items():
        wo = BUILD[bi]['floors'][fi]['win']
        on = t < toff
        if on and FLICK[(bi, fi)] and 10.8 < t:
            ph = math.sin(t * 23.0 + bi * 3.1 + fi * 1.7) + math.sin(t * 7.3 + fi)
            if ph > 1.55: on = False
        if 16.0 < t < toff and toff - t < 0.35:
            on = int(t * 30) % 2 == 0
        m = win_on if on else win_off
        if wo.material_slots[0].material != m: wo.material_slots[0].material = m
    # --- water & bubbles
    lvl = sstep(24.3, 26.9, t)
    water.scale = (1, 1, max(0.001, lvl * 1.0))
    setvis(water, lvl > 0.002)
    for b in BUBBLES:
        if 24.3 < t < 34 and lvl > 0.05:
            top = -1.35 + lvl * 1.0
            h = (-1.3 + ((t * b['sp'] + b['ph']) % 1.0) * (top + 1.3 - (-1.3) - 0.05))
            b['o'].location = (b['x'] + 0.05 * math.sin(t * 5 + b['ph'] * 9), b['y'], h)
            b['o'].hide_render = h > top - 0.05
        else:
            b['o'].hide_render = True
    # --- nature
    for i, c in enumerate(ROOTS):
        c.data.bevel_factor_end = sstep(30.4 + i * 0.25, 32.6 + i * 0.25, t)
    for i, c in enumerate(CRACKS):
        k = sstep(31.0 + i * 0.15, 31.6 + i * 0.15, t)
        c['o'].rotation_euler = (c['rx'] * k, c['ry'] * k, c['rz'])
        c['o'].location.z = 0.045 + 0.05 * k
    for v in VINES:
        g = sstep(v['t0'], v['t0'] + 3.4, t)
        v['c'].data.bevel_factor_end = g
        for lf, f in v['leaves']:
            s = 0.0 if g < f else min(1.0, pop(t, v['t0'] + 3.4 * f, 0.4))
            lf.scale = (s, s, s * 0.6 + 0.0001)
    tg = 1 + 0.7 * sstep(28.0, 33.0, t)
    for tr in TREES: tr.scale = (tg, tg, tg)
    # --- bridge rust & collapse (slow motion)
    rust = sstep(46.0, 48.2, t)
    a = hx('#8fa0d8'); b = hx('#9a4b25')
    steel.diffuse_color = tuple(lerp(a[i], b[i], rust) for i in range(3)) + (1,)
    col = sstep(47.9, 50.6, t)
    for k, br in enumerate(BR):
        ang = col * 0.95 * (1 if k == 0 else 1.05)
        br['piv'].rotation_euler = (br['sgn'] * -ang, (0.06 if k else -0.06) * col, 0)
        br['piv'].location.z = 0.32 - 0.25 * col
        br['piv'].location.y = br['y0'] + br['sgn'] * 0.12 * col
    # --- building crumble
    for bi, b in enumerate(BUILD):
        t0 = 50.5 + (bi % 8) * 0.22 + (bi // 8) * 0.12
        keep = 1 + (bi % 3 == 0)
        nf = len(b['floors'])
        for fi, fl in enumerate(b['floors']):
            e = fl['e']
            if fi < keep:
                e.location = (0, 0, fl['z']); e.rotation_euler = (0, 0, 0); continue
            ts = t0 + (nf - 1 - fi) * 0.12
            dt = t - ts
            if dt <= 0:
                e.location = (0, 0, fl['z']); e.rotation_euler = (0, 0, 0)
            else:
                rr = random.Random(bi * 100 + fi)
                dx, dy = rr.uniform(-0.9, 0.9), rr.uniform(-0.9, 0.9)
                zrest = 0.12 + (fi - keep) * 0.05 + keep * FH * 0.9
                fall = 0.5 * 9.0 * dt * dt
                z = max(zrest, fl['z'] - fall)
                landed = fl['z'] - fall <= zrest
                k = clamp(dt / 0.9)
                e.location = (dx * k, dy * k, z)
                e.rotation_euler = (rr.uniform(-1.3, 1.3) * k, rr.uniform(-1.3, 1.3) * k, rr.uniform(-0.6, 0.6) * k)
        for v in VINES:
            if v['bi'] == bi:
                f = sstep(t0, t0 + 0.6, t)
                v['c'].scale = (1, 1, 1 - 0.85 * f)
                for lf, ff in v['leaves']:
                    if f > 0: lf.scale = (lf.scale[0] * (1 - f),) * 3
    # --- chernobyl
    dot_ring.scale = ((1 + (t * 1.4) % 1.0 * 1.8),) * 3
    dot_ring.active_material.diffuse_color = hx(ORANGE, 1 - (t * 1.4) % 1.0)
    dot.scale = (1 + 0.15 * math.sin(t * 8),) * 3
    ps = pop(t, 37.15)
    pin.scale = (ps, ps, ps)
    for a_ in ANIMALS:
        s = pop(t, a_['t'], 0.5)
        a_['o'].scale = (s, s, s)
        a_['o'].children[0].location.z = 0.05 * abs(math.sin(t * 5 + a_['t'])) if s > 0.99 else 0
    # --- bottle
    bs = pop(t, 57.9, 0.55)
    BOTTLE.scale = (bs, bs, bs)
    BOTTLE.rotation_euler = (0, 0, t * 0.6)
    # --- rings
    for r in RINGS:
        dt = (t - r['t0'])
        if dt < 0 or t > 66.2:
            r['o'].scale = (0, 0, 0); continue
        ph = (dt % 3.5) / 3.5
        s = 1.75 + ph * 5.5
        r['o'].scale = (s, s, s)
        r['o'].location = E_POS
        r['o'].rotation_euler = CAM.rotation_euler
        r['m'].diffuse_color = hx(ORANGE, max(0.0, 1 - ph) * 0.9)
    # --- logo
    ls = pop(t, 66.95, 0.7)
    LOGO.scale = (ls * 0.8,) * 3
    q = CAM.rotation_euler.to_quaternion()
    spin = (1 - sstep(66.95, 68.2, t)) * math.pi * 2
    LOGO.rotation_mode = 'QUATERNION'
    LOGO.rotation_quaternion = q @ Quaternion((0, 1, 0), spin)
    LOGO.location = E_POS + Vector((0, -3.0, -0.35)) + Vector((0, 0, 0.04 * math.sin(t * 2)))
    # earth hides behind logo; dim earth group when logo full
    # --- signs
    for s, t_in, t_out in SIGN_T:
        sc_ = pop(t, t_in, 0.5)
        if t > t_out: sc_ = max(0.0, 1 - (t - t_out) / 0.25)
        sc_ = max(sc_, 0.0)
        s['root'].scale = (sc_ * s['sf'],) * 3
        vis = sc_ > 0.001
        setvis(s['root'], vis)
        billboard(s)
        if s['ldr'] is not None:
            tipo = s['tip']; tipo.hide_render = not vis
            s['ldr'].hide_render = not vis
            if vis:
                bpy.context.view_layer.update()
                a_ = s['root'].matrix_world @ Vector((0, (s['H'] / 2 if s['cam'] and s['root'].location.y < 0 else -s['H'] / 2), 0))
                b_ = Vector(s['leader'])
                if s['cam']:
                    cp = CAM.matrix_world.translation
                    a_ = cp + (a_ - cp).normalized() * (b_ - cp).length * 0.97
                b_ = a_ + (b_ - a_) * clamp(sc_)
                d = b_ - a_
                s['ldr'].location = (a_ + b_) / 2
                s['ldr'].rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
                s['ldr'].scale = (1, 1, max(0.001, d.length))
                tipo.location = b_
                tipo.scale = (sc_,) * 3
    # --- counter
    lab = None; tl = -1
    for tt, l in CNT_LABELS:
        if t >= tt: lab, tl = l, tt
    if lab is None or t > 66.8:
        CNT.scale = (0, 0, 0); setvis(CNT, False)
    else:
        setvis(CNT, True)
        CNT.scale = (CNT_SC,) * 3
        for l2, g in CNT_T.items():
            g.hide_render = (l2 != lab)
            for c in g.children: c.hide_render = (l2 != lab)
        w = CNT_W[lab]
        pw = w + 0.62
        cnt_panel.scale = (pw, 1, 1); cnt_panel.location.x = -pw / 2
        cnt_edge.scale = ((pw + 0.05) / 1.0, 1.15, 1); cnt_edge.location.x = -pw / 2
        g = CNT_T[lab]; g.location.x = -0.18
        clock.location = (-pw + 0.24, 0, 0.0)
        k = pop(t, tl, 0.4)
        CNT_IN.scale = (k if tl == CNT_LABELS[0][0] else 1, ) * 3
        bump = 1 + 0.25 * math.sin(clamp((t - tl) / 0.35) * math.pi)
        g.scale = (bump, bump, 1)
        speed = 6.0 if t > 45 else 3.0
        hand1.rotation_euler = (0, 0, -t * speed)
        hand2.rotation_euler = (0, 0, -t * speed / 12)

# store camera projections of things for the overlay (pop bursts)
def main():
    a = sys.argv[1:]
    f0 = int(a[0]) if a else 0
    f1 = int(a[1]) if len(a) > 1 else f0
    step = int(a[2]) if len(a) > 2 else 1
    out = a[3] if len(a) > 3 else '/tmp/render'
    os.makedirs(out, exist_ok=True)
    for f in range(f0, f1 + 1, step):
        p = os.path.join(out, 'f%05d.png' % f)
        if os.path.exists(p) and os.path.getsize(p) > 0 and '--force' not in a: continue
        t0 = time.time()
        update(f / FPS)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print('FRAME %d %.2fs' % (f, time.time() - t0), flush=True)

if __name__ == '__main__':
    main()
