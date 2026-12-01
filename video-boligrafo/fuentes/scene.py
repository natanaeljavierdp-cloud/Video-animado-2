import bpy, bmesh, math, json, sys, time, os
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

W = os.path.dirname(os.path.abspath(__file__))
FPS = 24
NFR = 1459  # 60.79 s (audio length)
PI = math.pi

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start = 0
sc.frame_end = NFR - 1

# ---------------------------------------------------------------- helpers
MATS = {}
def mat(name, rgba):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.roughness = 1.0
    m.metallic = 0.0
    m.specular_intensity = 0.0
    MATS[name] = m
    return m

def fillet(prof, rad=0.03, n=3, skip=()):
    out = []
    L = len(prof)
    for i, p in enumerate(prof):
        if i in skip or p[0] < 0.002:
            out.append(p); continue
        a = Vector(prof[i - 1]); b = Vector(p); c = Vector(prof[(i + 1) % L])
        da = (a - b); db = (c - b)
        r = min(rad, da.length * 0.45, db.length * 0.45)
        p0 = b + da.normalized() * r; p2 = b + db.normalized() * r
        for k in range(n + 1):
            t = k / n
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p2
            out.append((q.x, q.y))
    return out

COLL = sc.collection
def link(ob, parent=None):
    COLL.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def finish(me, smooth=True, ang=0.62):
    if smooth:
        me.shade_smooth()
        try: me.set_sharp_from_angle(angle=ang)
        except Exception: pass

def revolve(name, prof, m, a0=0.0, a1=2 * PI, seg=48, parent=None, smooth=True, mcut=None):
    bm = bmesh.new()
    full = abs(a1 - a0 - 2 * PI) < 1e-6
    ns = seg if full else seg + 1
    rings = []
    for i in range(ns):
        a = a0 + (a1 - a0) * i / seg
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    P = len(prof)
    for i in range(seg):
        r0 = rings[i]; r1 = rings[(i + 1) % ns] if full else rings[i + 1]
        for j in range(P):
            k = (j + 1) % P
            try: bm.faces.new((r0[j], r0[k], r1[k], r1[j]))
            except Exception: pass
    if not full:
        f0 = bm.faces.new(list(reversed(rings[0]))); f0.smooth = False
        f1 = bm.faces.new(rings[-1]); f1.smooth = False
        res = bmesh.ops.triangulate(bm, faces=[f0, f1], quad_method='BEAUTY', ngon_method='EAR_CLIP')
        for f in res['faces']:
            f.smooth = False
            if mcut is not None: f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    finish(me, smooth)
    me.materials.append(m)
    if mcut is not None: me.materials.append(mcut)
    ob = bpy.data.objects.new(name, me)
    return link(ob, parent)

def cylprof(r, z0, z1, rin=0.0005, rad=0.0):
    pr = [(rin, z0), (r, z0), (r, z1), (rin, z1)]
    return fillet(pr, rad) if rad > 0 else pr

def box(name, size, m, parent=None, bevel=0.02, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    ob.location = loc
    if bevel > 0:
        md = ob.modifiers.new("bev", 'BEVEL'); md.width = bevel; md.segments = 3
        md.limit_method = 'NONE'
    return ob

def sphere(name, r, m, parent=None, loc=(0, 0, 0), seg=32, ring=16):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    link(ob, parent); ob.location = loc
    return ob

def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    link(e, parent); e.location = loc
    return e

def F(t):
    return t * FPS

def anim(ob, path, keys, interp='BEZIER', idx=None):
    """keys: list of (time_seconds, value)"""
    for t, v in keys:
        if idx is None:
            setattr(ob, path, v) if not isinstance(v, (int, float)) else None
            if isinstance(v, (int, float)):
                setattr(ob, path, v)
            ob.keyframe_insert(path, frame=F(t))
        else:
            getattr(ob, path)[idx] = v
            ob.keyframe_insert(path, index=idx, frame=F(t))
    ad = ob.animation_data if hasattr(ob, 'animation_data') else None
    if ad and ad.action:
        for fc in iter_fcurves(ad.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if F(keys[0][0]) - 0.01 <= kp.co.x <= F(keys[-1][0]) + 0.01:
                        kp.interpolation = interp
                        if interp == 'BEZIER':
                            kp.handle_left_type = 'AUTO_CLAMPED'
                            kp.handle_right_type = 'AUTO_CLAMPED'

def iter_fcurves(action):
    try:
        for fc in action.fcurves: yield fc
        return
    except Exception:
        pass
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves: yield fc

def pop_in(ob, t, s=1.0, dur=0.35):
    anim(ob, 'scale', [(t - 0.01, (0, 0, 0)), (t, (0.01, 0.01, 0.01)), (t + dur * 0.6, (s * 1.18,) * 3), (t + dur, (s,) * 3)])

def pop_out(ob, t, s=1.0, dur=0.3):
    anim(ob, 'scale', [(t, (s,) * 3), (t + dur * 0.4, (s * 1.12,) * 3), (t + dur, (0, 0, 0))])

def colkeys(m, keys):
    for t, c in keys:
        m.diffuse_color = c
        m.keyframe_insert('diffuse_color', frame=F(t))

# ---------------------------------------------------------------- materials
M_BODY = mat('body', (0.92, 0.95, 1.0, 0.33))
M_BLUE = mat('blue', (0.02, 0.22, 0.85, 1))
M_CAPBLUE = mat('capblue', (0.02, 0.22, 0.85, 1))
M_TUBE = mat('tube', (0.70, 0.82, 0.95, 0.16))
M_INK = mat('ink', (0.006, 0.03, 0.30, 1))
M_SIL = mat('silver', (0.50, 0.53, 0.58, 1))
M_CUT = mat('cut', (0.78, 0.80, 0.86, 1))
M_BALLA = mat('ballA', (0.62, 0.65, 0.70, 1))
M_BALLB = mat('ballB', (0.40, 0.42, 0.47, 1))
M_PAPER = mat('paper', (0.92, 0.92, 0.90, 1))
M_WHITE = mat('white', (1, 1, 1, 1))
M_RED = mat('red', (0.85, 0.05, 0.04, 1))
M_ORANGE = mat('orange', (1.0, 0.42, 0.05, 1))
M_GREEN = mat('green', (0.05, 0.62, 0.15, 1))
M_GRAY = mat('gray', (0.35, 0.37, 0.40, 1))
M_WALL = mat('wall', (1.0, 0.75, 0.50, 1))
M_ROLL = mat('roll', (0.85, 0.87, 0.9, 1))
YEL = (1.0, 0.78, 0.0, 1)
YEL2 = (1.0, 0.62, 0.0, 1)

# ---------------------------------------------------------------- pen
PEN = empty('PEN')
PENS = empty('PENSPIN', PEN)  # spin / pop helper
BODY = revolve('BODY', fillet([(0.19, 0.55), (0.6, 2.2), (0.6, 12.2), (0.55, 12.2), (0.55, 2.25), (0.145, 0.6)], 0.04), M_BODY, parent=PENS, seg=64)
TAPON = revolve('TAPON', fillet([(0.0005, 12.15), (0.58, 12.15), (0.6, 12.2), (0.6, 12.5), (0.0005, 12.62)], 0.08, 3), M_BLUE, parent=BODY, seg=64)
# cap with clip
CAP = empty('CAP', PENS)
CAPM = revolve('CAPMESH', fillet([(0.0005, -0.18), (0.68, -0.1), (0.68, 3.4), (0.61, 3.4), (0.61, -0.04), (0.0005, -0.1)], 0.07, 3), M_CAPBLUE, parent=CAP, seg=64)
CLIP = box('CLIP', (0.06, 0.16, 2.6), M_CAPBLUE, parent=CAP, bevel=0.025, loc=(0.0, -0.74, 2.0))
CLIPB = box('CLIPBUMP', (0.1, 0.12, 0.25), M_CAPBLUE, parent=CAP, bevel=0.04, loc=(0.0, -0.80, 0.75))
CLIPA = box('CLIPARM', (0.12, 0.12, 0.2), M_CAPBLUE, parent=CAP, bevel=0.03, loc=(0.0, -0.69, 3.25))

REFILL = empty('REFILL', PENS)
TUBE = revolve('TUBE', [(0.17, 1.47), (0.2, 1.47), (0.2, 11.0), (0.17, 11.0)], M_TUBE, parent=REFILL, seg=48)
TPLUG = revolve('TPLUG', fillet([(0.06, 10.98), (0.205, 10.98), (0.205, 11.14), (0.06, 11.14)], 0.02, 2), M_BLUE, parent=REFILL, seg=48)
INKT = revolve('INKTUBE', fillet([(0.0005, 0.0), (0.15, 0.0), (0.15, 1.0), (0.0005, 1.0)], 0.0), M_INK, parent=TUBE, seg=48)
INK_BOT = 1.5
INKT.location = (0, 0, INK_BOT)

TIP = empty('TIP', REFILL)
R_B = 0.1; RS = 0.102; BZ = 0.1
arc = []
phi0 = math.asin(0.075 / RS); phi1 = PI - math.asin(0.045 / RS)
for i in range(13):
    ph = phi0 + (phi1 - phi0) * i / 12
    arc.append((RS * math.sin(ph), BZ - RS * math.cos(ph)))
tip_prof = [(0.2, 1.5), (0.12, 0.2), (0.112, 0.07), (0.09, 0.028)] + arc + [(0.045, 1.5)]
TIP_BACK = revolve('TIPBACK', tip_prof, M_SIL, a0=0, a1=PI, seg=40, parent=TIP, mcut=M_CUT)
TIPF = empty('TIPF', TIP)
TIP_FRONT = revolve('TIPFRONT', tip_prof, M_SIL, a0=PI, a1=2 * PI, seg=40, parent=TIPF, mcut=M_CUT)
# ink in bore: half capsule (back half), sliding
cap_prof = [(0.0005, 0.0)]
for i in range(1, 7):
    a = (PI / 2) * i / 6
    cap_prof.append((0.0445 * math.sin(a), 0.0445 * (1 - math.cos(a))))
cap_prof += [(0.0445, 1.45), (0.0005, 1.45)]
INKB = revolve('INKBORE', cap_prof, M_INK, a0=0, a1=PI, seg=20, parent=TIP)
BORE_UP = 1.55; BORE_DN = 0.096
INKB.location = (0, 0, BORE_UP)
INKB.scale = (1, 1, 1)

BALLG = empty('BALLG', TIP, loc=(0, 0, BZ))
# checker ball
me = bpy.data.meshes.new('BALL')
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R_B)
bm.to_mesh(me); bm.free()
me.materials.append(M_BALLA); me.materials.append(M_BALLB)
for p in me.polygons:
    c = p.center
    lon = math.atan2(c.y, c.x); lat = math.asin(max(-1, min(1, c.z / R_B)))
    i = int((lon + PI) / (2 * PI) * 8) ; j = int((lat + PI / 2) / PI * 4)
    p.material_index = (i + j) % 2
me.shade_smooth()
BALL = link(bpy.data.objects.new('BALL', me), BALLG)
FILM = revolve('FILM', [(0.0005, R_B * 1.035)] + [(R_B * 1.035 * math.sin(a), R_B * 1.035 * math.cos(a)) for a in [PI / 3 * i / 8 for i in range(1, 9)]] + [(R_B * 0.9 * math.sin(PI / 3), R_B * 0.9 * math.cos(PI / 3))], M_INK, parent=BALLG, seg=32)
FILM.scale = (0, 0, 0)
BLOB = sphere('BLOB', 1.0, M_INK, parent=BALLG, loc=(0, 0, -R_B + 0.002))
BLOB.scale = (0, 0, 0)

# anchors (for 2D labels)
A_TUBE = empty('A_TUBE', REFILL, loc=(0.2, 0, 6.0))
A_BALL = empty('A_BALL', BALLG, loc=(R_B * 0.7, 0, -R_B * 0.3))
A_LIP = empty('A_LIP', TIP, loc=(0.1, 0, 0.04))
A_HOLE = empty('A_HOLE', REFILL, loc=(0.0, 0, 11.14))
A_TIP = empty('A_TIP', PENS, loc=(0, 0, 0))

# ---------------------------------------------------------------- props
PAPER = box('PAPER', (7, 6, 0.04), M_PAPER, bevel=0.01, loc=(0, 0.6, -0.02))
# line 1 on paper (curve)
pts = []
N1 = 160
raw = []
for i in range(2000):
    x = -1.5 + 2.6 * i / 1999
    raw.append(Vector((x, 0.35 * math.sin(2.4 * x + 0.6) - 0.1, 0.004)))
acc = [0.0]
for i in range(1, len(raw)): acc.append(acc[-1] + (raw[i] - raw[i - 1]).length)
for k in range(N1):
    s = acc[-1] * k / (N1 - 1)
    j = min(range(len(acc)), key=lambda q: abs(acc[q] - s)) if False else None
    lo = 0
    while lo < len(acc) - 2 and acc[lo + 1] < s: lo += 1
    f = (s - acc[lo]) / max(1e-9, acc[lo + 1] - acc[lo])
    pts.append(raw[lo].lerp(raw[lo + 1], min(1, f)))

def mkline(name, P, depth, m, parent=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1)
    for i, p in enumerate(P): sp.points[i].co = (p.x, p.y, p.z, 1)
    cu.bevel_depth = depth; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = 'SEGMENTS'
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    link(ob, parent)
    return ob
LINE1 = mkline('LINE1', pts, 0.035, M_INK)

# paper strip for section writing
PAPER2 = box('PAPER2', (2.4, 0.7, 0.03), M_PAPER, bevel=0.008)
LINE2 = box('LINE2', (1.0, 0.07, 0.006), M_INK, parent=PAPER2, bevel=0.0)
LINE2.data.transform(__import__('mathutils').Matrix.Translation((0.5, 0, 0)))

# cartoon ball in hole
CART = empty('CART')
CUP = revolve('CUP', fillet([(0.0005, -0.05), (0.1, -0.05), (0.1, 0.03), (0.062, 0.03)] + [(0.06 * math.sin(a), 0.03 + 0.0 - 0.06 * math.cos(a) * 0.0 - 0.06 * math.cos(a) + 0.0) for a in []] + [(0.045, 0.0), (0.0005, -0.015)], 0.012, 2), M_ORANGE, parent=CART, seg=40)
CBALL = sphere('CBALL', 0.055, M_RED, parent=CART, loc=(0, 0, 0.035))
CART.scale = (0, 0, 0)

# paint roller + wall
ROLLG = empty('ROLLG')
WALLP = box('WALLP', (0.2, 0.012, 0.3), M_WALL, parent=ROLLG, bevel=0.004, loc=(0, 0.0, 0.0))
PAINT = box('PAINT', (0.11, 0.004, 1.0), M_INK, parent=ROLLG, bevel=0.0, loc=(0, -0.008, 0.14))
PAINT.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -0.5)))
PAINT.scale = (1, 1, 0)
ROLLER = empty('ROLLER', ROLLG, loc=(0, -0.034, 0.12))
SLEEVE = revolve('SLEEVE', fillet([(0.0005, -0.055), (0.026, -0.055), (0.026, 0.055), (0.0005, 0.055)], 0.008, 2), M_ROLL, parent=ROLLER, seg=24)
SLEEVE.rotation_euler = (0, PI / 2, 0)
STRIPE = box('STRIPE', (0.1, 0.008, 0.012), M_INK, parent=SLEEVE, bevel=0.0, loc=(0.0, 0.0, 0.0))
STRIPE.rotation_euler = (0, -PI / 2, 0); STRIPE.location = (0.0, -0.023, 0)
ARM1 = box('ARM1', (0.012, 0.012, 0.012), M_GRAY, parent=ROLLER, bevel=0.0, loc=(0.065, 0, 0))
HANDLE_ROD = revolve('ROD', cylprof(0.006, 0, 0.11), M_GRAY, parent=ROLLER, seg=12)
HANDLE_ROD.location = (0.07, 0, 0); HANDLE_ROD.rotation_euler = (math.radians(35), 0, 0)
GRIP = revolve('GRIP', cylprof(0.014, 0.0, 0.08, rad=0.006), M_RED, parent=ROLLER, seg=16)
GRIP.location = (0.07, -0.063, 0.09); GRIP.rotation_euler = (math.radians(35), 0, 0)
ROLLG.scale = (0, 0, 0)

# padlock
LOCK = empty('LOCK')
LBODY = box('LBODY', (0.07, 0.035, 0.055), M_GREEN, parent=LOCK, bevel=0.01)
LSH = revolve('LSHACKLE', fillet([(0.019, 0.0), (0.03, 0.0), (0.03, 0.008), (0.019, 0.008)], 0.002, 1), M_GRAY, parent=LOCK, seg=24, a0=0, a1=PI)
LSH.rotation_euler = (PI / 2, 0, 0); LSH.location = (0, 0.004, 0.03)
LLEG1 = revolve('LLEG1', cylprof(0.0055, 0, 0.03), M_GRAY, parent=LOCK, seg=12, ); LLEG1.location = (0.0245, 0, 0.0)
LLEG2 = revolve('LLEG2', cylprof(0.0055, 0, 0.03), M_GRAY, parent=LOCK, seg=12); LLEG2.location = (-0.0245, 0, 0.0)
LKEY = revolve('LKEYHOLE', cylprof(0.008, 0, 0.01), M_INK, parent=LOCK, seg=16); LKEY.rotation_euler = (PI / 2, 0, 0); LKEY.location = (0, -0.017, -0.004)
LOCK.scale = (0, 0, 0)

# bubbles
BUBS = []
for i in range(8):
    b = sphere('BUB%d' % i, 0.032, M_WHITE, parent=REFILL, loc=(0, 0, 11.4), seg=16, ring=8)
    b.scale = (0, 0, 0)
    BUBS.append(b)

# wall sheet & gravity arrow
SHEET = box('SHEET', (4.0, 0.04, 4.2), M_PAPER, bevel=0.01, loc=(0, 1.04, 7.2))
SHEET.scale = (0, 0, 0)
ARROW = empty('ARROW', loc=(-2.0, 0.3, 7.2))
ASH = revolve('ARROWSHAFT', cylprof(0.13, 0.0, 2.0, rad=0.03), M_RED, parent=ARROW, seg=24)
AHD = revolve('ARROWHEAD', fillet([(0.0005, -0.75), (0.004, -0.75), (0.38, 0.0), (0.0005, 0.0)], 0.03, 2), M_RED, parent=ARROW, seg=24)
ARROW.scale = (0, 0, 0)
A_ARROW = empty('A_ARROW', ARROW, loc=(0, 0, 0.9))

# ---------------------------------------------------------------- animation
def V(*a): return Vector(a)

# initial (assembled) state
for ob in (BODY, REFILL, TIP, TIPF, CAP, BALLG, INKT, INKB):
    pass

# ---- scene 1 : writing (0 - 3.1)
tilt = (math.radians(-12), math.radians(-22), 0)
w0, w1 = 0.12, 2.35
keys_loc = []
for k in range(0, 23):
    t = w0 + (w1 - w0) * k / 22
    p = pts[int(round((N1 - 1) * k / 22))]
    keys_loc.append((t, V(p.x, p.y, 0.0)))
anim(PEN, 'location', [(0.0, keys_loc[0][1])] + keys_loc, 'LINEAR')
anim(PEN, 'rotation_euler', [(0.0, tilt), (3.1, tilt)])
# cap posted on back end
CAP_POST = (V(0, 0, 12.35 + 3.3), (PI, 0, 0))
anim(CAP, 'location', [(0, CAP_POST[0]), (3.3, CAP_POST[0])])
anim(CAP, 'rotation_euler', [(0, CAP_POST[1]), (3.3, CAP_POST[1])])
LINE1.data.bevel_factor_end = 0.0
LINE1.data.keyframe_insert('bevel_factor_end', frame=F(w0))
LINE1.data.bevel_factor_end = 1.0
LINE1.data.keyframe_insert('bevel_factor_end', frame=F(w1))
for fc in iter_fcurves(LINE1.data.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---- scene 2: explode (3.12)
P0 = V(0, 0, 0.8)
endp = keys_loc[-1][1]
anim(PEN, 'location', [(3.1, endp), (3.25, endp + V(0, 0, 0.5)), (4.3, P0)])
anim(PEN, 'rotation_euler', [(3.25, tilt), (4.3, (0, 0, 0))])
OFF_CAP = V(-2.3, 0, 4.2); OFF_BODY = V(-1.05, 0, 0.35); OFF_REF = V(0.75, 0, 1.0)
OFF_TIP = V(0, 0, -1.0); OFF_BALL = V(0, 0, -0.62)
anim(CAP, 'location', [(3.3, CAP_POST[0]), (4.4, OFF_CAP)])
anim(CAP, 'rotation_euler', [(3.3, CAP_POST[1]), (4.4, (0, 0, 0))])
anim(BODY, 'location', [(3.3, V(0, 0, 0)), (4.3, OFF_BODY)])
anim(REFILL, 'location', [(3.3, V(0, 0, 0)), (4.4, OFF_REF)])
anim(TIP, 'location', [(3.45, V(0, 0, 0)), (4.5, OFF_TIP), (8.55, OFF_TIP), (9.4, V(0, 0, 0))])
anim(BALLG, 'location', [(3.55, V(0, 0, BZ)), (4.6, V(0, 0, BZ) + OFF_BALL), (8.6, V(0, 0, BZ) + OFF_BALL), (9.35, V(0, 0, BZ))])
# paper and line1 go away after explode
anim(PAPER, 'scale', [(4.4, (1, 1, 1)), (4.45, (0, 0, 0))], 'CONSTANT')
anim(LINE1, 'scale', [(4.4, (1, 1, 1)), (4.45, (0, 0, 0))], 'CONSTANT')

anim(INKB, 'scale', [(0, (1, 1, 1)), (3.4, (1, 1, 1)), (3.45, (0, 0, 0)), (9.4, (0, 0, 0)), (9.45, (1, 1, 1))], 'CONSTANT')
# ---- scene 3: deposito highlight
colkeys(M_TUBE, [(5.1, (0.70, 0.82, 0.95, 0.16)), (5.4, (1.0, 0.8, 0.0, 0.4)), (8.3, (1.0, 0.8, 0.0, 0.4)), (8.7, (0.70, 0.82, 0.95, 0.16))])

# ---- scene 4: ball highlight
def ballcol(t0, t1):
    for m, base in ((M_BALLA, (0.62, 0.65, 0.70, 1)), (M_BALLB, (0.40, 0.42, 0.47, 1))):
        hi = YEL if m is M_BALLA else YEL2
        colkeys(m, [(t0 - 0.2, base), (t0 + 0.1, hi), (t0 + 0.45, tuple(min(1, c * 1.0) for c in hi)), (t1, hi), (t1 + 0.35, base)])
ballcol(11.1, 14.2)

# ---- scene 5: section
anim(TIPF, 'location', [(14.45, V(0, 0, 0)), (15.3, V(0.5, -0.9, 0.05)), (47.9, V(0.5, -0.9, 0.05)), (48.9, V(0, 0, 0))])
anim(TIPF, 'scale', [(15.25, (1, 1, 1)), (15.3, (0, 0, 0)), (47.95, (0, 0, 0)), (48.0, (1, 1, 1))], 'CONSTANT')
colkeys(M_CUT, [(15.8, (0.78, 0.80, 0.86, 1)), (16.0, (1.0, 0.9, 0.35, 1)), (17.4, (1.0, 0.9, 0.35, 1)), (17.8, (0.78, 0.80, 0.86, 1)),
                (20.4, (0.78, 0.80, 0.86, 1)), (20.6, (1.0, 0.9, 0.35, 1)), (21.3, (1.0, 0.9, 0.35, 1)), (21.6, (0.78, 0.80, 0.86, 1))])
colkeys(M_SIL, [(15.8, (0.50, 0.53, 0.58, 1)), (16.0, YEL), (17.4, YEL), (17.8, (0.50, 0.53, 0.58, 1)),
                (20.4, (0.50, 0.53, 0.58, 1)), (20.6, YEL), (21.3, YEL), (21.6, (0.50, 0.53, 0.58, 1))])
# cartoon ball in hole
CART.location = (OFF_REF.x + 0.21, 0, 0.8 + OFF_REF.z + BZ - 0.03)
pop_in(CART, 16.55)
anim(CBALL, 'rotation_euler', [(16.9, (0, 0, 0)), (17.9, (0, 2 * PI, 0))])
pop_out(CART, 18.1)
# ball rotations
anim(BALL, 'rotation_euler', [(18.15, (0, 0, 0)), (18.75, (2 * PI, 0, 0))], 'BEZIER')
anim(BALL, 'rotation_euler', [(18.75, (2 * PI, 0, 0)), (19.35, (2 * PI, 2 * PI, 0))], 'BEZIER')
anim(BALL, 'rotation_euler', [(19.35, (2 * PI, 2 * PI, 0)), (19.95, (2 * PI, 2 * PI, 2 * PI))], 'BEZIER')
# try to escape: push down, blocked by lip
anim(BALLG, 'location', [(20.15, V(0, 0, BZ)), (20.35, V(0, 0, BZ - 0.0035)), (20.45, V(0, 0, BZ + 0.0012)), (20.6, V(0, 0, BZ - 0.003)), (20.72, V(0, 0, BZ + 0.0008)), (20.9, V(0, 0, BZ))])

# ---- scene 6: ink descends (paste)
anim(INKB, 'location', [(21.8, V(0, 0, BORE_UP)), (25.3, V(0, 0, BORE_DN + 0.004))], 'BEZIER')
anim(FILM, 'scale', [(25.2, (0, 0, 0)), (26.2, (1, 1, 1))])

# ---- scene 7: writing in section (slow motion)
X_BALL = OFF_REF.x  # world x of ball
Z_TIPW = 0.8 + OFF_REF.z  # world z of tip point (ball bottom)
p2_in = V(X_BALL + 3.2, 0, Z_TIPW - 0.015)
p2_s = V(X_BALL + 0.7, 0, Z_TIPW - 0.015)
v = 0.075
tw0, tw1 = 27.6, 35.2
dist = v * (tw1 - tw0)
p2_e = p2_s - V(dist, 0, 0)
anim(PAPER2, 'location', [(26.55, p2_in), (27.45, p2_s)])
anim(PAPER2, 'location', [(tw0, p2_s), (tw1, p2_e)], 'LINEAR')
anim(PAPER2, 'location', [(tw1 + 0.01, p2_e), (40.6, p2_e), (41.2, p2_e + V(0, 0, -3))])
anim(PAPER2, 'scale', [(26.5, (0, 0, 0)), (26.55, (1, 1, 1)), (41.2, (1, 1, 1)), (41.25, (0, 0, 0))], 'CONSTANT')
LINE2.location = (X_BALL - p2_s.x, 0, 0.018)
anim(LINE2, 'scale', [(tw0, (0.0001, 1, 1)), (tw1, (dist, 1, 1))], 'LINEAR')
anim(BALL, 'rotation_euler', [(tw0, (2 * PI, 2 * PI, 2 * PI)), (tw1, (2 * PI, 2 * PI + dist / R_B, 2 * PI))], 'LINEAR')
BLOB.location = (0, 0, -R_B + 0.003)
anim(BLOB, 'scale', [(tw0 - 0.2, (0, 0, 0)), (tw0 + 0.2, (0.03, 0.035, 0.012))])
anim(BLOB, 'scale', [(40.5, (0.03, 0.035, 0.012)), (41.0, (0, 0, 0))])
# roller cartoon
ROLLG.location = (X_BALL + 0.3, 0.05, Z_TIPW + 0.135)
pop_in(ROLLG, 33.25)
rz0, rz1 = 0.12, -0.09
anim(ROLLER, 'location', [(33.6, V(0, -0.034, rz0)), (35.3, V(0, -0.034, rz1))], 'LINEAR')
anim(ROLLER, 'rotation_euler', [(33.6, (0, 0, 0)), (35.3, (-(rz0 - rz1) / 0.026, 0, 0))], 'LINEAR')
PAINT.location = (0, -0.008, rz0 + 0.025)
anim(PAINT, 'scale', [(33.6, (1, 1, 0.025)), (35.3, (1, 1, (rz0 - rz1) + 0.025))], 'LINEAR')
pop_out(ROLLG, 36.0)

# ---- scene 8: ball as plug + padlock
ballcol(37.45, 40.3)
LOCK.location = (X_BALL + 0.16, -0.12, Z_TIPW + 0.25)
pop_in(LOCK, 37.6, 1.0, 0.4)
anim(LOCK, 'rotation_euler', [(37.6, (0, 0, -0.5)), (38.2, (0, 0, 0.15)), (38.6, (0, 0, 0))])
pop_out(LOCK, 40.6)

# ---- scene 9: air hole & bubbles
LVL0, LVL1 = 9.4, 8.75
anim(INKT, 'scale', [(0, (1, 1, LVL0 - INK_BOT)), (41.6, (1, 1, LVL0 - INK_BOT)), (47.8, (1, 1, LVL1 - INK_BOT))], 'BEZIER')
for i, b in enumerate(BUBS):
    t0 = 41.7 + i * 0.75
    if t0 > 47.2: break
    lvl = LVL0 + (LVL1 - LVL0) * min(1, (t0 + 1.3 - 41.6) / 6.2)
    xo = 0.03 * math.sin(i * 1.7)
    anim(b, 'scale', [(t0 - 0.01, (0, 0, 0)), (t0 + 0.2, (1, 1, 1)), (t0 + 1.2, (1, 1, 1)), (t0 + 1.4, (0, 0, 0))])
    anim(b, 'location', [(t0, V(0, 0, 11.45)), (t0 + 0.4, V(0.0, 0, 11.0)), (t0 + 0.8, V(xo, 0, (11.0 + lvl) / 2)), (t0 + 1.35, V(-xo * 0.5, 0, lvl + 0.02))], 'BEZIER')

# ---- scene 10: reassemble body, upside down writing
anim(CAP, 'location', [(4.4, OFF_CAP), (48.1, OFF_CAP), (48.9, OFF_CAP + V(0, 0, 25)), (57.0, OFF_CAP + V(0, 0, 25))])
anim(CAP, 'location', [(57.05, V(0, 0, -6))], 'CONSTANT')
anim(CAP, 'scale', [(0, (1, 1, 1)), (48.85, (1, 1, 1)), (48.9, (0, 0, 0)), (57.5, (0, 0, 0)), (57.55, (1, 1, 1))], 'CONSTANT')
anim(BODY, 'location', [(4.3, OFF_BODY), (48.2, OFF_BODY), (49.3, V(0, 0, 0))])
anim(REFILL, 'location', [(4.4, OFF_REF), (48.2, OFF_REF), (49.3, V(0, 0, 0))])
dir_back = V(-0.3, -0.25, -0.92).normalized()
EUP = dir_back.to_track_quat('Z', 'Y').to_euler()
theta = tuple(EUP)
TIPZ = 7.0
wx0, wx1, wx2 = -0.7, 0.55, 0.95
def wallpt(x):
    return V(x, 1.04 - 0.02 - 0.0, TIPZ + 0.25 * math.sin(3.0 * x + 0.3))
SHEETY = 1.04 - 0.02
pop_in(SHEET, 48.9, 1.0, 0.4)
anim(PEN, 'location', [(4.3, P0), (49.3, P0), (50.1, wallpt(wx0) + V(0, -0.3, 0)), (50.3, wallpt(wx0))])
anim(PEN, 'rotation_euler', [(4.3, (0, 0, 0)), (49.3, (0, 0, 0)), (50.1, theta)])
tl0, tl1, tl2 = 50.3, 55.45, 56.35
NW = 30
for k in range(NW + 1):
    t = tl0 + (tl1 - tl0) * k / NW
    anim(PEN, 'location', [(t, wallpt(wx0 + (wx1 - wx0) * k / NW))], 'LINEAR')
for k in range(1, 9):
    t = tl1 + (tl2 - tl1) * k / 8
    anim(PEN, 'location', [(t, wallpt(wx1 + (wx2 - wx1) * k / 8))], 'LINEAR')
# wall line
wpts = [wallpt(wx0 + (wx1 - wx0) * k / 120) + V(0, -0.002, 0) for k in range(121)]
LINE3 = mkline('LINE3', wpts, 0.035, M_INK)
LINE3.data.bevel_factor_end = 0.0
LINE3.data.keyframe_insert('bevel_factor_end', frame=F(tl0))
LINE3.data.bevel_factor_end = 1.0
LINE3.data.keyframe_insert('bevel_factor_end', frame=F(tl1))
for fc in iter_fcurves(LINE3.data.animation_data.action):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
anim(LINE3, 'scale', [(0, (0, 0, 0)), (tl0 - 0.05, (0, 0, 0)), (tl0, (1, 1, 1)), (56.9, (1, 1, 1)), (57.0, (0, 0, 0))], 'CONSTANT')
# ink slides away from tip
SL = 1.55
anim(INKT, 'location', [(0, V(0, 0, INK_BOT)), (52.9, V(0, 0, INK_BOT)), (54.9, V(0, 0, INK_BOT + SL)), (56.7, V(0, 0, INK_BOT + SL)), (57.7, V(0, 0, INK_BOT))])
anim(INKB, 'location', [(52.9, V(0, 0, BORE_DN + 0.004)), (54.6, V(0, 0, BORE_UP + 0.2)), (56.8, V(0, 0, BORE_UP + 0.2)), (57.6, V(0, 0, BORE_DN + 0.004))])
anim(FILM, 'scale', [(53.6, (1, 1, 1)), (55.0, (0, 0, 0)), (57.3, (0, 0, 0)), (57.8, (1, 1, 1))])
# gravity arrow
ARROW.location = (1.9, 0.2, 5.6)
ARROW.rotation_euler = (0, 0, 0)
pop_in(ARROW, 51.6, 1.0, 0.4)
anim(ARROW, 'location', [(52.0, V(1.9, 0.2, 5.6)), (53.0, V(1.9, 0.2, 5.25)), (54.0, V(1.9, 0.2, 5.6)), (55.0, V(1.9, 0.2, 5.25)), (56.0, V(1.9, 0.2, 5.6))])
pop_out(ARROW, 56.4)
pop_out(SHEET, 56.6, 1.0, 0.35)

# ---- scene 11/12: back to normal, cap on, spin
PFIN = V(0, 0, 3.6)
anim(PEN, 'location', [(56.45, wallpt(wx2)), (57.6, PFIN)])
anim(PEN, 'rotation_euler', [(56.45, theta), (57.6, (0, 0, 0))])
anim(CAP, 'location', [(57.55, V(0, 0, -6)), (58.3, V(0, 0, 0))])
anim(CAP, 'rotation_euler', [(48.9, (0, 0, 0)), (57.55, (0, 0, -PI)), (58.3, (0, 0, 0))])
anim(PENS, 'scale', [(57.7, (1, 1, 1)), (57.85, (1.07, 1.07, 1.07)), (58.05, (1, 1, 1)), (58.3, (1, 1, 1)), (58.38, (1.03, 1.03, 0.98)), (58.5, (1, 1, 1))])
anim(PENS, 'rotation_euler', [(58.35, (0, 0, 0)), (60.8, (0, 0, math.radians(160)))], 'BEZIER')

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new('CAM'); cam_d.lens = 50; cam_d.sensor_width = 36; cam_d.sensor_fit = 'AUTO'
cam_d.clip_start = 0.01; cam_d.clip_end = 400
CAM = bpy.data.objects.new('CAM', cam_d); link(CAM)
sc.camera = CAM
TGT = empty('CAMTGT')
con = CAM.constraints.new('TRACK_TO'); con.target = TGT; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'

BX = OFF_REF.x  # ball world x
BW = V(BX, 0, Z_TIPW + BZ)  # ball centre world
TOPW = V(BX, 0, Z_TIPW + 11.14)
CK = [
    # t, cam, target
    (0.0, pts[0] + V(0.3, -4.6, 2.3), pts[0] + V(-0.1, 0, 0.9)),
    (1.9, pts[int(N1*0.8)] + V(0.2, -4.2, 2.0), pts[int(N1*0.8)] + V(-0.1, 0, 0.75)),
    (3.05, endp + V(0.55, -1.5, 0.7), endp + V(0.0, 0, 0.25)),
    (3.25, endp + V(0.6, -1.7, 0.85), endp + V(0, 0, 0.4)),
    (4.6, V(-5.0, -24.0, 10.0), V(-0.3, 0, 8.6)),
    (6.0, V(-3.0, -23.5, 9.8), V(-0.3, 0, 8.6)),
    (7.6, V(0.5, -17.0, 9.2), V(0.2, 0, 7.6)),
    (8.7, V(1.0, -13.0, 7.0), V(0.4, 0, 5.8)),
    (10.6, BW + V(0.2, -0.9, -0.3), BW + V(0.03, 0, 0.06)),
    (14.2, BW + V(0.06, -0.85, -0.22), BW + V(0.03, 0, 0.05)),
    (15.4, BW + V(0.0, -0.95, 0.04), BW + V(0.03, 0, -0.01)),
    (16.3, BW + V(0.08, -1.3, 0.06), BW + V(0.12, 0, -0.02)),
    (18.0, BW + V(0.12, -1.35, 0.06), BW + V(0.14, 0, -0.02)),
    (18.6, BW + V(0.02, -0.9, 0.06), BW + V(0.03, 0, 0.0)),
    (21.0, BW + V(-0.06, -0.9, 0.08), BW + V(0.03, 0, 0.0)),
    (22.4, BW + V(-0.12, -2.4, 0.95), BW + V(0.0, 0, 0.62)),
    (24.5, BW + V(0.1, -2.3, 0.75), BW + V(0.0, 0, 0.5)),
    (26.2, BW + V(0.05, -1.0, 0.12), BW + V(0.0, 0, 0.0)),
    (27.4, BW + V(0.0, -0.95, 0.22), BW + V(-0.06, 0, -0.06)),
    (32.6, BW + V(-0.06, -0.9, 0.2), BW + V(-0.06, 0, -0.06)),
    (33.4, BW + V(0.15, -1.32, 0.22), BW + V(0.15, 0, -0.02)),
    (35.4, BW + V(0.15, -1.32, 0.2), BW + V(0.15, 0, -0.02)),
    (36.6, BW + V(0.06, -1.05, 0.12), BW + V(0.06, 0, 0.03)),
    (40.6, BW + V(0.02, -1.0, 0.1), BW + V(0.05, 0, 0.04)),
    (41.0, BW + V(0.3, -2.6, 0.9), BW + V(0, 0, 0.8)),
    (42.0, TOPW + V(0.5, -2.6, 1.2), TOPW + V(0.0, 0, -0.45)),
    (47.6, TOPW + V(0.2, -2.4, 1.1), TOPW + V(0.0, 0, -0.45)),
    (49.4, V(-9.0, -17, 9.5), V(-0.3, 0, 5.4)),
    (50.5, V(0.6, -12.5, 4.6), V(0.25, 0, 5.5)),
    (54.7, V(0.2, -12.0, 4.8), V(0.2, 0, 5.5)),
    (55.6, wallpt(0.65) + V(0.8, -2.5, -0.5), wallpt(0.65) + V(-0.15, -0.2, -0.45)),
    (56.4, wallpt(0.9) + V(0.9, -2.7, -0.55), wallpt(0.9) + V(-0.15, -0.2, -0.5)),
    (57.7, V(0, -25.5, 12.3), V(0, 0, 11.8)),
    (60.8, V(0, -24.5, 12.1), V(0, 0, 11.8)),
]
for t, c, g in CK:
    anim(CAM, 'location', [(t, c)])
    anim(TGT, 'location', [(t, g)])

# ---------------------------------------------------------------- render setup
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.3
sc.render.dither_intensity = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sh = sc.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'paint.sl'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.28
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 0.8
sh.curvature_ridge_factor = 0.5; sh.curvature_valley_factor = 0.6
sh.show_specular_highlight = False
sh.show_object_outline = False
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.display.shadow_shift = 0.05
sc.display.shadow_focus = 0.4
sc.display.render_aa = '8'

# deterministic ID colours
import random
rnd = random.Random(7)
for ob in sc.objects:
    if ob.type in ('MESH', 'CURVE'):
        a = 1.0
        if ob.name in ('BODY',): a = 0.33
        if ob.name in ('TUBE',): a = 0.16
        ob.color = (rnd.random(), rnd.random(), rnd.random(), a)

ANCH = {'tube': A_TUBE, 'ball': A_BALL, 'lip': A_LIP, 'hole': A_HOLE, 'tip': A_TIP, 'arrow': A_ARROW}

def setup_pass(kind):
    if kind == 'main':
        sh.color_type = 'MATERIAL'; sh.light = 'STUDIO'
        sh.studio_light = 'paint.sl'
        sh.show_shadows = True; sh.show_cavity = True
        sc.display.render_aa = '8'
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = 'RGBA'
        sc.view_settings.exposure = 0.3
    else:
        sc.view_settings.exposure = 0.0
        sh.color_type = 'OBJECT'; sh.light = 'FLAT'
        sh.show_shadows = False; sh.show_cavity = False
        sc.display.render_aa = 'OFF'
        sc.render.film_transparent = False
        sh.background_type = 'VIEWPORT'
        sh.background_color = (0, 0, 0)
        sc.render.image_settings.color_mode = 'RGB'

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kind = args[0] if args else 'main'
    frames = args[1] if len(args) > 1 else '0-%d' % (NFR - 1)
    step = int(args[2]) if len(args) > 2 else 1
    outdir = os.path.join(W, kind)
    os.makedirs(outdir, exist_ok=True)
    if ',' in frames:
        FL = [int(x) for x in frames.split(',')]; a, b = FL[0], FL[-1]
    else:
        a, b = [int(x) for x in frames.split('-')]; FL = list(range(a, b + 1, step))
    setup_pass(kind)
    if kind == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, 'pen.blend')); sys.exit()
    anchors = {}
    tt = []
    for f in FL:
        p = os.path.join(outdir, '%05d.png' % f)
        sc.frame_set(f)
        if kind == 'main':
            d = {}
            for k, o in ANCH.items():
                co = world_to_camera_view(sc, CAM, o.matrix_world.translation)
                d[k] = (co.x, 1 - co.y, co.z)
            anchors[f] = d
        if os.path.exists(p):
            continue
        sc.render.filepath = p
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        tt.append(time.time() - t0)
        print('FRAME', f, '%.2f' % tt[-1], flush=True)
    if kind == 'main':
        jp = os.path.join(W, 'anchors_%d_%d.json' % (a, b))
        json.dump(anchors, open(jp, 'w'))
    if tt: print('AVG', sum(tt) / len(tt), 'MAX', max(tt))
