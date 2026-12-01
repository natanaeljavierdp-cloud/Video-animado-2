import sys, os, math, json, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector, Quaternion, Euler
from bpy_extras.object_utils import world_to_camera_view
import tl
from tl import *

OUT = os.environ.get('OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames'))
os.makedirs(OUT, exist_ok=True)

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda x: x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)

C = dict(blue=srgb('1f6af0'), red=srgb('e8262d'), tooth=srgb('d3d8df'), slider=srgb('8d939d'),
         slider2=srgb('a4aab3'), tab=srgb('767c87'), yellow=srgb('ffd400'), stop=srgb('c4c9d1'),
         jacket=srgb('3fbf6e'), jacket2=srgb('2a9152'), skin=srgb('ffc9a0'), orange=srgb('ff8a00'),
         white=srgb('ffffff'), collar=srgb('34a85e'))

def mix(a, b, w):
    return tuple(a[i] + (b[i] - a[i]) * w for i in range(4))

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'BLENDER_WORKBENCH'
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.resolution_percentage = 100
S.render.film_transparent = True
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA'
S.render.image_settings.compression = 15
S.view_settings.view_transform = 'Standard'
S.view_settings.look = 'None'
SH = S.display.shading
SH.light = 'STUDIO'
SH.color_type = 'OBJECT'
SH.show_specular_highlight = False
SH.show_cavity = True
SH.cavity_type = 'BOTH'
SH.cavity_ridge_factor = 0.6
SH.cavity_valley_factor = 1.0
SH.curvature_ridge_factor = 0.5
SH.curvature_valley_factor = 0.7
SH.show_shadows = True
SH.shadow_intensity = 0.28
S.display.light_direction = (0.35, -0.55, 0.75)
S.display.shadow_shift = 0.1
S.display.shadow_focus = 0.4
S.display.render_aa = '8'
try:
    SH.studio_light = os.environ.get('STUDIO', 'paint.sl')
except Exception as e:
    print('studio', e)

col = S.collection
OBJS = []

def link(name, mesh, color):
    o = bpy.data.objects.new(name, mesh); col.objects.link(o); o.color = color
    OBJS.append(o); return o

def empty(name):
    o = bpy.data.objects.new(name, None); col.objects.link(o); return o

def bm_to_mesh(bm, name='m', smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return me

def rbox(sx, sy, sz, r=0.04, seg=2, loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx + loc[0], v.co.y * sy + loc[1], v.co.z * sz + loc[2]))
    if r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=seg, affect='EDGES', profile=0.5)
    return bm

def ellipsoid(sx, sy, sz, loc=(0, 0, 0), rot=None, seg=20, ring=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    m = Matrix.Translation(loc) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((sx, sy, sz, 1))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm

def cyl(r, h, loc=(0, 0, 0), seg=24, bev=0.0, axis='Z'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=h)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.calc_face_angle(0)) > 1.0],
                        offset=bev, segments=2, affect='EDGES')
    rot = Matrix() if axis == 'Z' else (Matrix.Rotation(math.pi / 2, 4, 'Y') if axis == 'X' else Matrix.Rotation(math.pi / 2, 4, 'X'))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ rot, verts=bm.verts)
    return bm

def poly_extrude(pts, y0, y1, bev=0.0):
    """pts in (x,z); extrude along y from y0 to y1"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv: v.co.y = y1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm

def bool_diff(me_a, me_b):
    oa = bpy.data.objects.new('tmpA', me_a); ob = bpy.data.objects.new('tmpB', me_b)
    col.objects.link(oa); col.objects.link(ob)
    md = oa.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = ob; md.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(oa.evaluated_get(dg))
    bpy.data.objects.remove(oa); bpy.data.objects.remove(ob)
    return me

# ---------------------------------------------------------------- tooth meshes
HOOK_X = 0.52
def make_tooth_mesh(name):
    bm = rbox(0.90, 0.30, 0.22, r=0.05, seg=2, loc=(0.27, 0, 0))
    # jaw shaping: shrink z near pivot a bit
    body = bm_to_mesh(bm, name + 'b')
    hol = bm_to_mesh(cyl(0.092, 0.16, loc=(HOOK_X, 0, -0.11), seg=28), name + 'h')
    me = bool_diff(body, hol); me.name = name
    for p in me.polygons: p.use_smooth = False
    return me

TOOTH_ME = make_tooth_mesh('tooth')
HOOK_ME = bm_to_mesh(cyl(0.075, 0.09, loc=(HOOK_X, 0, 0.11 + 0.035), seg=24, bev=0.025), 'hook')
LINER_BM = bmesh.new()
bmesh.ops.create_cone(LINER_BM, cap_ends=False, segments=28, radius1=0.089, radius2=0.089, depth=0.075)
bmesh.ops.transform(LINER_BM, matrix=Matrix.Translation((HOOK_X, 0, -0.11 + 0.0375)), verts=LINER_BM.verts)
cap = bmesh.ops.create_circle(LINER_BM, cap_ends=True, segments=28, radius=0.089)
bmesh.ops.transform(LINER_BM, matrix=Matrix.Translation((HOOK_X, 0, -0.11 + 0.074)), verts=cap['verts'])
LINER_ME = bm_to_mesh(LINER_BM, 'liner')

random.seed(7)
TEETH = {}
for sg in (-1, 1):
    for i in range(NT):
        o = link('T%d_%d' % (sg, i), TOOTH_ME, C['tooth'])
        h = link('H%d_%d' % (sg, i), HOOK_ME, C['tooth']); h.parent = o
        q = Quaternion(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized(),
                       random.uniform(1.2, 2.8))
        sc = Vector((random.uniform(-3.2, 3.2), random.uniform(-4.0, -1.4), 0.0))
        TEETH[(sg, i)] = dict(o=o, h=h, q=q, sc=sc, s=tooth_s(sg, i), rz=random.uniform(-0.7, 0.7))

HERO = link('hero', TOOTH_ME, C['tooth'])
HERO_H = link('heroH', HOOK_ME, C['tooth']); HERO_H.parent = HERO
HERO_L = link('heroL', LINER_ME, C['tooth']); HERO_L.parent = HERO

# ---------------------------------------------------------------- tapes
TS = [TAPE_S0 + k * 0.1 for k in range(int(round((TAPE_S1 - TAPE_S0) / 0.1)) + 1)]
TH = 0.04
def make_tape(name, color):
    me = bpy.data.meshes.new(name)
    n = len(TS)
    verts = [(0, 0, 0)] * (n * 4)
    faces = []
    for k in range(n - 1):
        a, b = k * 4, (k + 1) * 4
        for j in range(4):
            j2 = (j + 1) % 4
            faces.append((a + j, a + j2, b + j2, b + j))
    faces.append((0, 3, 2, 1)); faces.append(((n - 1) * 4, (n - 1) * 4 + 1, (n - 1) * 4 + 2, (n - 1) * 4 + 3))
    me.from_pydata(verts, [], faces)
    return link(name, me, color)

TAPE = {-1: make_tape('tapeL', C['blue']), 1: make_tape('tapeR', C['red'])}

def update_tape(sg, zs, wpar, gap, ten):
    o = TAPE[sg]; co = []
    W = TAPE_W * (1 + 0.12 * ten)
    for s in TS:
        x, z, tx, tz, nx, nz = edge(sg, s, zs, wpar, gap)
        ox, oz = x - nx * W, z - nz * W
        co += [x, -TH, z, ox, -TH, oz, ox, TH, oz, x, TH, z]
    o.data.vertices.foreach_set('co', co); o.data.update()
    # normals consistency
    return o

# ---------------------------------------------------------------- slider
def hw(u): return 0.80 + OFF(u)[0]
US = [LS * k / 14 for k in range(15)]
outline = [(-hw(0), 0.0), (hw(0), 0.0)] + [(hw(u), u) for u in US[1:]] + [(-hw(u), u) for u in reversed(US[1:])]
SL = empty('slider')
def child(o, parent):
    o.parent = parent; return o
SL_TOP = child(link('slTop', bm_to_mesh(poly_extrude(outline, -0.31, -0.18, bev=0.035)), C['slider2']), SL)
SL_BOT = child(link('slBot', bm_to_mesh(poly_extrude(outline, 0.18, 0.31, bev=0.035)), C['slider']), SL)
FL = 0.10
def flange(sg, y0, y1):
    outer = [(sg * hw(u), u) for u in US]
    inner = [(sg * (hw(u) - FL), u) for u in reversed(US)]
    pts = outer + inner
    if sg < 0: pts = list(reversed(pts))
    return bm_to_mesh(poly_extrude(pts, y0, y1, bev=0.02))
SL_FT = [child(link('flT%d' % sg, flange(sg, -0.185, -0.075), C['slider2']), SL) for sg in (-1, 1)]
SL_FB = [child(link('flB%d' % sg, flange(sg, 0.075, 0.185), C['slider']), SL) for sg in (-1, 1)]
U_TIP, W_TOP = 1.15, 0.36
wedge_pts = [(0, U_TIP)] + [(W_TOP * math.sin(a), LS - 0.0 + 0.0 * a) for a in []] + [(W_TOP, LS), (-W_TOP, LS)]
wedge_pts = [(0.0, U_TIP), (W_TOP * 0.55, U_TIP + (LS - U_TIP) * 0.55), (W_TOP, LS), (-W_TOP, LS), (-W_TOP * 0.55, U_TIP + (LS - U_TIP) * 0.55)]
wedge_pts = list(reversed(wedge_pts))
SL_W = child(link('wedge', bm_to_mesh(poly_extrude(wedge_pts, -0.19, 0.19, bev=0.03)), C['slider']), SL)
ypts = [(-(hw(0) - FL), 0.0), ((hw(0) - FL), 0.0)] + [((hw(u) - FL), u) for u in US[1:]] + \
       [(W_TOP, LS), (0.0, U_TIP), (-W_TOP, LS)] + [(-(hw(u) - FL), u) for u in reversed(US[1:])]
SL_Y = child(link('yfloor', bm_to_mesh(poly_extrude(ypts, 0.172, 0.181)), C['slider']), SL)
SL_LUG = child(link('lug', bm_to_mesh(rbox(0.34, 0.16, 0.62, r=0.05, loc=(0, -0.38, 1.55))), C['slider2']), SL)
TABE = empty('tab')
tab_body = bm_to_mesh(rbox(0.62, 0.09, 1.55, r=0.04, seg=3, loc=(0, 0, -0.78)))
tab_hole = bm_to_mesh(rbox(0.26, 0.4, 0.55, r=0.1, seg=3, loc=(0, 0, -1.08)))
TAB = child(link('tabBody', bool_diff(tab_body, tab_hole), C['tab']), TABE)
TAB_RING = child(link('tabRing', bm_to_mesh(cyl(0.1, 0.5, loc=(0, 0, 0), seg=20, axis='X')), C['tab']), TABE)
HINGE = Matrix.Translation((0, -0.47, 1.62))

# ---------------------------------------------------------------- stops
BSTOP = link('bstop', bm_to_mesh(rbox(1.75, 0.44, 0.34, r=0.08, seg=3)), C['stop'])
TSTOP_ME = bm_to_mesh(rbox(0.62, 0.40, 0.30, r=0.08, seg=3, loc=(0.12, 0, 0)))
TSTOP = {sg: link('tstop%d' % sg, TSTOP_ME, C['stop']) for sg in (-1, 1)}

# ---------------------------------------------------------------- jacket
def make_jacket(sg):
    e = empty('jk%d' % sg)
    W, H = 4.0, 13.9
    p = child(link('jp%d' % sg, bm_to_mesh(rbox(W, 0.36, H, r=0.3, seg=3, loc=(sg * W / 2, 0, H / 2 - 0.9))), C['jacket']), e)
    sl = child(link('js%d' % sg, bm_to_mesh(ellipsoid(0.95, 0.95, 4.6, loc=(sg * (W + 0.35), 0.15, 8.4),
                                                      rot=Euler((0, sg * 0.18, 0)).to_matrix())), C['jacket']), e)
    cuff = child(link('jc%d' % sg, bm_to_mesh(cyl(0.8, 0.5, loc=(sg * (W + 1.15), 0.15, 4.0), seg=24, bev=0.1)), C['jacket2']), e)
    pk = child(link('jpk%d' % sg, bm_to_mesh(rbox(1.8, 0.16, 1.4, r=0.12, loc=(sg * 2.6, -0.22, 3.2))), C['jacket2']), e)
    co = child(link('jco%d' % sg, bm_to_mesh(poly_extrude([(0.0, 12.2), (sg * 2.6, 13.0), (sg * 1.2, 14.2), (0.0, 13.6)][::(1 if sg < 0 else -1)],
                                                         -0.45, -0.2, bev=0.08)), C['collar']), e)
    hem = child(link('jh%d' % sg, bm_to_mesh(rbox(W, 0.5, 0.6, r=0.2, loc=(sg * W / 2, 0.0, -0.75))), C['jacket2']), e)
    return e
JACKET = {sg: make_jacket(sg) for sg in (-1, 1)}
JK_PARTS = [o for o in OBJS if o.name.startswith('j')]

# ---------------------------------------------------------------- question mark
cu = bpy.data.curves.new('q', 'FONT'); cu.body = '?'; cu.size = 5.5; cu.extrude = 0.28; cu.bevel_depth = 0.06
cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
QM = bpy.data.objects.new('qmark', cu); col.objects.link(QM); QM.color = C['yellow']; OBJS.append(QM)

# ---------------------------------------------------------------- arrows
def arrow_mesh():
    bm = cyl(0.17, 1.3, loc=(0.65, 0, 0), seg=20, axis='X')
    me1 = bm
    bm2 = bmesh.new()
    bmesh.ops.create_cone(bm2, cap_ends=True, segments=20, radius1=0.42, radius2=0.0, depth=0.7)
    bmesh.ops.transform(bm2, matrix=Matrix.Translation((1.6, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), verts=bm2.verts)
    me = bpy.data.meshes.new('arrow'); me1.to_mesh(me); me1.free()
    me2 = bm_to_mesh(bm2, 'ah')
    bm3 = bmesh.new(); bm3.from_mesh(me); bm3.from_mesh(me2); bm3.to_mesh(me); bm3.free()
    return me
AR_ME = arrow_mesh()
ARROW = {sg: link('arrow%d' % sg, AR_ME, C['orange']) for sg in (-1, 1)}

# ---------------------------------------------------------------- hands
def make_hand(sg, cuffc):
    e = empty('hand%d' % sg)
    child(link('palm%d' % sg, bm_to_mesh(rbox(1.2, 0.55, 2.55, r=0.25, seg=3)), C['skin']), e)
    for k, z in enumerate((-1.17, -0.39, 0.39, 1.17)):
        ln = 0.72 if k in (1, 2) else 0.64
        child(link('fg%d_%d' % (sg, k), bm_to_mesh(rbox(2 * ln, 0.4, 0.37, r=0.18, seg=4, loc=(0.4 + ln, 0, z))), C['skin']), e)
    child(link('th%d' % sg, bm_to_mesh(ellipsoid(0.55, 0.2, 0.19, loc=(0.42, -0.2, -1.45),
                                               rot=Euler((0, 0.7, 0.35)).to_matrix())), C['skin']), e)
    child(link('cf%d' % sg, bm_to_mesh(cyl(0.85, 0.55, loc=(-0.8, 0, 0), seg=24, bev=0.12, axis='X')), cuffc), e)
    return e
HAND = {-1: make_hand(-1, C['blue']), 1: make_hand(1, C['red'])}
HAND_PARTS = {sg: [o for o in OBJS if o.parent == HAND[sg]] for sg in (-1, 1)}

# ---------------------------------------------------------------- camera
CAMD = bpy.data.cameras.new('cam'); CAMD.lens = 50; CAMD.sensor_fit = 'VERTICAL'; CAMD.sensor_height = 36
CAMD.shift_y = 0.075; CAMD.clip_start = 0.1; CAMD.clip_end = 400
CAM = bpy.data.objects.new('cam', CAMD); col.objects.link(CAM); S.camera = CAM

# ---------------------------------------------------------------- ID colors
for k, o in enumerate(OBJS):
    o['base'] = list(o.color)
    o['idc'] = [((k * 7) % 6) / 5, ((k // 6) % 6) / 5, ((k // 36) % 6) / 5, 1.0]

# ================================================================ per-frame update
def lerpM(A, B, w):
    la, ra, sa = A.decompose(); lb, rb, sb = B.decompose()
    return Matrix.LocRotScale(la.lerp(lb, w), ra.slerp(rb, w), sa.lerp(sb, w))

def frameM(sg, s, zs, wpar, gap):
    x, z, tx, tz, nx, nz = edge(sg, s, zs, wpar, gap)
    X = Vector((nx, 0, nz)); Z = Vector((tx, 0, tz)); Y = Z.cross(X)
    m = Matrix((X, Y, Z)).transposed().to_4x4(); m.translation = (x, 0, z)
    return m

ROOT_C = Vector((0, 0, 6.0))
def rootM(t):
    return Matrix.Translation(ROOT_C) @ Matrix.Rotation(root_rot(t), 4, 'Z') @ Matrix.Translation(-ROOT_C)

def setcol(o, c, a=1.0):
    o.color = (c[0], c[1], c[2], a)

ANCH = {}
def update(t):
    R = rootM(t)
    zs = zs_of(t); wp = wpar_of(t); gp = gap_of(t); ten = tension(t)
    et = e_tape(t); ee = e_teeth(t)
    ANCH.clear()
    # tapes
    TM = {}
    for sg in (-1, 1):
        update_tape(sg, zs, wp, gp, ten)
        TM[sg] = Matrix.Translation(Vector((sg * 2.0, 1.0, 0.3)) * et) @ Matrix.Rotation(sg * -0.1 * et, 4, 'Y')
        TAPE[sg].matrix_world = R @ TM[sg]
    # teeth
    hw_ = hero_w(t)
    wave = chain_wave(t)
    for (sg, i), d in TEETH.items():
        A = TM[sg] @ frameM(sg, d['s'], zs, wp, gp)
        if ee > 0:
            la, ra, _ = A.decompose()
            ls = Vector((d['sc'].x, d['sc'].y, 1.8 + d['s'] * 0.72))
            Bm = Matrix.LocRotScale(ls, d['q'], Vector((1, 1, 1)))
            A = lerpM(A, Bm, ee)
        d['o'].matrix_world = R @ A
        d['o'].hide_render = (sg == HERO_SIDE and i == HERO_I and 0.0 < hw_)
        c = C['tooth']; hc = C['tooth']
        if wave is not None and d['s'] < zs:
            w = max(0.0, 1 - abs(d['s'] - wave) / 1.4)
            c = mix(C['tooth'], C['yellow'], w); hc = c
        lt = LOCK.get((sg, i))
        if lt is not None and lt <= t < lt + 0.9:
            w = 1 - (t - lt) / 0.9
            hc = mix(C['tooth'], C['yellow'], min(1, 1.6 * w)); c = mix(C['tooth'], C['yellow'], 0.45 * w)
        setcol(d['o'], c); setcol(d['h'], hc)
    # dientes anchor
    ANCH['dientes'] = TEETH[(1, 12)]['o'].matrix_world @ Vector((0.45, -0.15, 0))
    m = R @ TM[-1] @ frameM(-1, 8.0, zs, wp, gp)
    ANCH['cinta'] = m @ Vector((-0.75, -0.05, 0))
    # hero tooth
    if hw_ > 0:
        src = TEETH[(HERO_SIDE, HERO_I)]['o'].matrix_world
        show = Matrix.Translation((6.5, -3.0, 11.0)) @ Matrix.Rotation(hero_spin(t), 4, 'Z') @ \
            Matrix.Rotation(hero_tumble(t), 4, 'X') @ Matrix.Scale(2.3, 4) @ Matrix.Translation((-0.27, 0, 0))
        HERO.matrix_world = lerpM(src, show, hw_)
        HERO.hide_render = False; HERO_H.hide_render = False; HERO_L.hide_render = False
        setcol(HERO_H, mix(C['tooth'], C['yellow'], hook_hi(t)))
        setcol(HERO_L, mix(C['tooth'], C['yellow'], hollow_hi(t)))
        ANCH['ganchito'] = HERO.matrix_world @ Vector((HOOK_X, 0, 0.2))
        ANCH['huequito'] = HERO.matrix_world @ Vector((HOOK_X, 0, -0.11))
        ANCH['hero_c'] = HERO.matrix_world @ Vector((0.27, 0, 0))
    else:
        HERO.hide_render = True; HERO_H.hide_render = True; HERO_L.hide_render = True
    # slider
    a, b, w = KS(t, SLIDER_KEYS)
    def spose(n):
        if n == 'on': return Matrix.Translation((0, 0, zs))
        if n == 'float': return Matrix.Translation((2.5, -2.6, 5.4)) @ Matrix.Rotation(-0.45, 4, 'Z') @ Matrix.Rotation(0.25, 4, 'X')
        if n == 'park': return Matrix.Translation((12.5, -3.0, 15.5))
        if n == 'show': return Matrix.Translation((6.5, -3.0, 9.85)) @ Matrix.Rotation(-0.12 + 0.06 * math.sin(t * 0.9), 4, 'Z')
        if n == 'pop': return Matrix.Translation((0, -1.6, zs + 0.3)) @ Matrix.Rotation(0.3, 4, 'Z')
    PP = lambda n: (R @ spose(n)) if n in ('on', 'pop') else spose(n)
    SM = lerpM(PP(a), PP(b), w)
    SL.matrix_world = SM
    sh = slider_hi(t)
    ta = top_alpha(t)
    for o in [SL_TOP] + SL_FT + [SL_LUG]:
        setcol(o, mix(o['base'], C['yellow'], 0.8 * sh), ta)
    for o in [SL_BOT] + SL_FB:
        setcol(o, mix(o['base'], C['yellow'], 0.8 * sh))
    setcol(SL_W, mix(C['slider'], C['yellow'], max(wedge_hi(t), 0.8 * sh)))
    setcol(SL_Y, mix(C['slider'], C['yellow'], max(yfloor_hi(t), 0.8 * sh)))
    ANCH['carro'] = SM @ Vector((0.55, -0.31, 1.7))
    ANCH['cuna'] = SM @ Vector((0, -0.19, (U_TIP + LS) / 2 + 0.25))
    ANCH['yfloor'] = SM @ Vector((0, 0.17, 0.5))
    # tab
    a, b, w = KS(t, TAB_KEYS)
    sw = 0.06 * math.sin(t * 2.3)
    def tpose(n):
        if n == 'att': return SM @ HINGE @ Matrix.Rotation(-0.22 + sw, 4, 'X')
        if n == 'float': return Matrix.Translation((3.6, -3.4, 3.6)) @ Matrix.Rotation(0.5, 4, 'Z') @ Matrix.Rotation(-0.6, 4, 'X')
        if n == 'park': return Matrix.Translation((40.0, -3.0, 40.0))
        if n == 'side': return SM @ Matrix.Translation((1.75, -0.7, 2.0)) @ Matrix.Rotation(-0.45, 4, 'Z') @ Matrix.Rotation(-0.2, 4, 'Y')
        if n == 'pop': return SM @ HINGE @ Matrix.Translation((0, -0.8, 0)) @ Matrix.Rotation(-0.8, 4, 'X')
    TABE.matrix_world = lerpM(tpose(a), tpose(b), w)
    # stops
    a, b, w = KS(t, STOP_KEYS)
    def stpose(n, which):
        if n == 'att':
            if which == 0: return R @ Matrix.Translation((0, 0, 0.22))
            return R @ TM[which] @ frameM(which, TOPSTOP_S, zs, wp, gp) @ Matrix.Translation((-0.1, 0, 0))
        if n == 'float':
            return {0: Matrix.Translation((-2.4, -2.2, 1.6)) @ Matrix.Rotation(0.5, 4, 'Z'),
                    -1: Matrix.Translation((-2.7, -2.4, 10.6)) @ Matrix.Rotation(0.8, 4, 'Y'),
                    1: Matrix.Translation((2.9, -2.0, 10.9)) @ Matrix.Rotation(-0.6, 4, 'X')}[which]
        if n == 'park':
            return Matrix.Translation((-40.0 if which <= 0 else 40.0, -3.0, 40.0))
        if n == 'pop':
            return stpose('att', which) @ Matrix.Translation((0.0 if which == 0 else which * 0.6, -1.4, 0))
    bhi = bstop_hi(t); thi = tstop_hi(t)
    BSTOP.matrix_world = lerpM(stpose(a, 0), stpose(b, 0), w)
    setcol(BSTOP, mix(C['stop'], C['yellow'], bhi))
    for sg in (-1, 1):
        TSTOP[sg].matrix_world = lerpM(stpose(a, sg), stpose(b, sg), w)
        setcol(TSTOP[sg], mix(C['stop'], C['yellow'], thi))
    ANCH['tope_b'] = BSTOP.matrix_world @ Vector((0, -0.22, 0))
    ANCH['tope_tl'] = TSTOP[-1].matrix_world @ Vector((0.1, -0.2, 0.0))
    ANCH['tope_tr'] = TSTOP[1].matrix_world @ Vector((0.1, -0.2, 0.0))
    # jacket
    jo = jacket_out(t)
    for sg in (-1, 1):
        e = JACKET[sg]
        x0, z0, *_ = edge(sg, 0.62, zs, 0, 0); x1, z1, *_ = edge(sg, 11.6, zs, 0, 0)
        ang = math.atan2(x1 - x0, z1 - z0)
        base = Matrix.Translation((x0 + sg * 0.62, 0.27, 0.0)) @ Matrix.Rotation(ang - sg * 0.0, 4, 'Y')
        e.matrix_world = Matrix.Translation((sg * 9 * jo, 1.0 * jo, -2.0 * jo)) @ base @ Matrix.Scale(max(0.001, 1 - jo), 4)
    for o in JK_PARTS: o.hide_render = jo >= 0.999
    # question mark
    qs = qmark_scale(t)
    QM.hide_render = qs <= 0.001
    QM.matrix_world = Matrix.Translation((4.4, -6.0, 9.6 + 0.3 * math.sin(t * 2.6))) @ \
        Matrix.Rotation(0.35 * math.sin(t * 1.7), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(max(qs, 0.001), 4)
    # arrows
    ar = arrows_on(t)
    for sg in (-1, 1):
        ARROW[sg].hide_render = ar <= 0.001
        ARROW[sg].matrix_world = R @ Matrix.Translation((sg * (0.95 + 0.35 * ten), -0.55, 6.0)) @ \
            Matrix.Rotation(0 if sg > 0 else math.pi, 4, 'Z') @ Matrix.Scale(max(ar * 1.15, 0.001), 4)
    # hands
    hs = hands_scale(t); hi = hands_in(t)
    for sg in (-1, 1):
        x = sg * lerp(2.9, 0.62, hi) * 0.62
        HAND[sg].matrix_world = Matrix.Translation((x, -1.6, 13.15 + (0.39 * 0.62 if sg > 0 else 0))) @ \
            Matrix.Rotation(0 if sg < 0 else math.pi, 4, 'Z') @ Matrix.Rotation(0.25 * (1 - hi) * -sg, 4, 'Y') @ Matrix.Scale(max(hs * 0.62, 0.001), 4)
        for o in HAND_PARTS[sg]: o.hide_render = hs <= 0.001
    # camera
    loc, tgt = camera(t)
    CAM.location = loc
    d = Vector(tgt) - Vector(loc)
    CAM.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

LOCK = {}
for (tt, sg, i) in lock_times():
    LOCK[(sg, i)] = tt

def project(t):
    out = {}
    for k, p in ANCH.items():
        v = world_to_camera_view(S, CAM, p)
        out[k] = [v.x * 1080, (1 - v.y) * 1920, v.z]
    return out

def render_frame(f, idpass=True):
    t = f / FPS
    update(t)
    bpy.context.view_layer.update()
    anch = project(t)
    S.render.filepath = os.path.join(OUT, 'b_%04d.png' % f)
    SH.light = 'STUDIO'; SH.color_type = 'OBJECT'; SH.show_cavity = True; SH.show_shadows = True
    S.display.render_aa = os.environ.get('AA', '8')
    bpy.ops.render.render(write_still=True)
    if idpass:
        saved = {}
        for o in OBJS:
            saved[o.name] = (tuple(o.color), o.hide_render)
            if o.color[3] < 0.95: o.hide_render = True
            o.color = o['idc']
        SH.light = 'FLAT'; SH.show_cavity = False; SH.show_shadows = False
        S.display.render_aa = 'OFF'
        S.render.dither_intensity = 0.0
        S.render.filepath = os.path.join(OUT, 'i_%04d.png' % f)
        bpy.ops.render.render(write_still=True)
        for o in OBJS:
            o.color, o.hide_render = saved[o.name]
        S.render.dither_intensity = 1.0
    json.dump(anch, open(os.path.join(OUT, 'a_%04d.json' % f), 'w'))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    frames = []
    for a in args:
        if '-' in a:
            x, y = a.split('-'); frames += list(range(int(x), int(y) + 1))
        else:
            frames.append(int(a))
    skip = os.environ.get('SKIP') == '1'
    for f in frames:
        if skip and os.path.exists(os.path.join(OUT, 'a_%04d.json' % f)): continue
        t0 = time.time()
        render_frame(f)
        print('FRAME', f, '%.2fs' % (time.time() - t0), flush=True)
