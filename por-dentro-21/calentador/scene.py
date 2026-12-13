# Por Dentro 21 — Calentador de agua eléctrico de tanque
# Escena 3D tipo maqueta, render con Blender Workbench (sin GPU).
# Uso: python scene.py OUTDIR START END [STEP]
import bpy, bmesh, math, sys, json, os, time, random
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
AA = os.environ.get('PD_AA', '5')
W, H = 1080, 1920
D2R = math.pi / 180

# ------------------------------------------------------------------ util
def hexc(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # Workbench toma el color en espacio lineal
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)

def lerp(a, b, k):
    return a + (b - a) * k

def lerpc(c1, c2, k):
    return tuple(lerp(c1[i], c2[i], k) for i in range(4))

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def ease(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return smooth((t - t0) / (t1 - t0))

def back_out(x):
    x = clamp(x)
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

MATS = {}
def mat(name, hexcol):
    m = bpy.data.materials.new(name)
    m.diffuse_color = hexc(hexcol)
    m.roughness = 1.0
    m.metallic = 0.0
    MATS[name] = (m, hexc(hexcol))
    return m

def set_col(name, col):
    MATS[name][0].diffuse_color = col

def base_col(name):
    return MATS[name][1]

YELLOW = hexc('#FFD21F')

def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob

def bevel(ob, w=0.006, seg=2):
    m = ob.modifiers.new('bev', 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'ANGLE'
    m.angle_limit = 50 * D2R
    m.harden_normals = False
    return ob

def shell(name, r_in, r_out, z0, z1, a0=0.0, a1=360.0, segs=None, material=None, caps=True):
    """Cilindro hueco (o sector) con paredes gruesas. Ángulos en grados."""
    full = abs((a1 - a0) - 360) < 1e-6
    if segs is None:
        segs = max(8, int(abs(a1 - a0) / 4))
    bm = bmesh.new()
    n = segs if full else segs + 1
    rings = []
    for (r, z) in ((r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)):
        ring = []
        for i in range(n):
            a = (a0 + (a1 - a0) * i / segs) * D2R
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    smooth_faces = []
    for k in range(4):
        A, B = rings[k], rings[(k + 1) % 4]
        for i in range(segs):
            j = (i + 1) % n if full else i + 1
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            if k in (0, 2):
                smooth_faces.append(f)
    if not full and caps:
        for idx in (0, n - 1):
            q = [rings[k][idx] for k in range(4)]
            bm.faces.new(q if idx == 0 else q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in smooth_faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    if material:
        me.materials.append(material)
    link(ob)
    bevel(ob, min(0.008, (r_out - r_in) * 0.3, (z1 - z0) * 0.3))
    return ob

def cyl(name, r, z0, z1, material, segs=40, loc=(0, 0, 0), bev=0.006):
    ob = shell(name, 0.0005, r, z0, z1, 0, 360, segs, material)
    ob.location = loc
    if bev:
        ob.modifiers['bev'].width = min(bev, r * 0.3)
    return ob

def tube_curve(name, pts, radius, material, res=6):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(material)
    link(ob)
    return ob

def bent_path(pts, r=0.08, steps=5):
    """Esquinas redondeadas para tuberías."""
    out = [Vector(pts[0])]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[i + 1])
        d0 = (p1 - p0); d1 = (p2 - p1)
        rr = min(r, d0.length * 0.45, d1.length * 0.45)
        a = p1 - d0.normalized() * rr
        b = p1 + d1.normalized() * rr
        for s in range(steps + 1):
            u = s / steps
            q = (1 - u) ** 2 * a + 2 * (1 - u) * u * p1 + u * u * b
            out.append(q)
    out.append(Vector(pts[-1]))
    return [tuple(v) for v in out]

def box(name, size, loc, material, rot=(0, 0, 0), bev=0.008):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.scale = size
    ob.location = loc
    ob.rotation_euler = rot
    me.materials.append(material)
    link(ob)
    m = ob.modifiers.new('bev', 'BEVEL'); m.width = bev; m.segments = 3
    return ob

def sphere(name, r, loc, material, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    me.materials.append(material)
    link(ob)
    return ob

def parent_keep(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()

def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    link(e)
    return e

# ------------------------------------------------------------------ escena
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = W
sc.render.resolution_y = H
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 15
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = float(os.environ.get('PD_EXP', '0.55'))
sc.display.render_aa = AA
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.45
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.6
sh.cavity_valley_factor = 1.0
sh.curvature_ridge_factor = 0.6
sh.curvature_valley_factor = 0.8
sh.show_specular_highlight = False
sh.show_object_outline = False
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.display.shadow_shift = 0.05
sc.display.shadow_focus = 0.6

# ---- materiales (paleta del tema)
M = {}
M['casing'] = mat('casing', '#F1E6C8')        # carcasa blanco crema
M['casing_cap'] = mat('casing_cap', '#F1E6C8')
M['panel'] = mat('panel', '#E6D7B0')
M['insul'] = mat('insul', '#F5C531')         # aislante amarillo espuma
M['insul_cap'] = mat('insul_cap', '#F5C531')
M['tank'] = mat('tank', '#4F78A6')           # tanque azul acero
M['tank_in'] = mat('tank_in', '#3B5F88')
M['rod1'] = mat('rod1', '#8E949C')           # resistencias (gris -> rojo)
M['rod2'] = mat('rod2', '#8E949C')
M['flange'] = mat('flange', '#9AA1AA')
M['thermo1'] = mat('thermo1', '#2FBF71')     # termostato verde
M['thermo2'] = mat('thermo2', '#2FBF71')
M['led1'] = mat('led1', '#145C33')
M['led2'] = mat('led2', '#145C33')
M['dip'] = mat('dip', '#2E86DE')             # tubo de agua fría azul
M['cold_pipe'] = mat('cold_pipe', '#2E86DE')
M['hot_pipe'] = mat('hot_pipe', '#E03A2F')    # salida agua caliente roja
M['anode'] = mat('anode', '#C9D1DA')          # ánodo plateado
M['anode_head'] = mat('anode_head', '#AEB7C2')
M['rust'] = mat('rust', '#B5532A')
M['tpv'] = mat('tpv', '#FFC21A')              # válvula de seguridad amarilla
M['tpv_pipe'] = mat('tpv_pipe', '#9AA1AA')
M['drain'] = mat('drain', '#C98A3A')
M['floor'] = mat('floor', '#18243A')
M['grid'] = mat('grid', '#2A3E60')
M['shower'] = mat('shower', '#D9DEE6')
M['handle'] = mat('handle', '#E03A2F')
M['tray'] = mat('tray', '#F1E6C8')
M['drop'] = mat('drop', '#5FB8FF')
M['hotp'] = mat('hotp', '#FF7A1F')
M['coldp'] = mat('coldp', '#4FB3FF')
M['th_body'] = mat('th_body', '#21C7D9')      # termo (comparación) cian
M['th_cap'] = mat('th_cap', '#FFD21F')
M['th_in'] = mat('th_in', '#C9D1DA')
M['th_liq'] = mat('th_liq', '#FF8A2A')
M['base'] = mat('base', '#2C3A52')

# ---- piso con cuadrícula técnica tenue
floor = box('floor', (40, 40, 0.02), (0, 0, -0.01), M['floor'], bev=0)
floor.modifiers.clear()
def make_grid():
    bm = bmesh.new()
    for i in range(-24, 25):
        for (sx, sy, x, y) in ((0.012, 24, i * 0.5, 0), (24, 0.012, 0, i * 0.5)):
            vv = [bm.verts.new((x + dx * sx / 2, y + dy * sy / 2, 0.002)) for (dx, dy) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            bm.faces.new(vv)
    me = bpy.data.meshes.new('grid'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('grid', me); me.materials.append(M['grid']); link(ob)
make_grid()

# ---- geometría del calentador (z=0 piso)
CUT_C = (-20, 200)     # carcasa: sector visible en vista de corte (falta el frente)
CUT_I = (-30, 210)
CUT_T = (-40, 220)
RC_O, RC_I = 0.64, 0.605
RI_O, RI_I = 0.60, 0.505
RT_O, RT_I = 0.50, 0.465
Z_T0, Z_T1 = 0.20, 1.80
ELEM_A = -35.0          # ángulo de entrada de las resistencias
ELEM_Z = (0.48, 1.30)

parts = {}   # nombre -> (lista de objetos, centro de pivote)

def half_pair(prefix, r_in, r_out, z0, z1, matl, cut):
    """Devuelve dict con mitades izq/der en versión completa y en corte."""
    d = {}
    d['R_full'] = shell(prefix + '_R_full', r_in, r_out, z0, z1, -90, 90, material=matl)
    d['L_full'] = shell(prefix + '_L_full', r_in, r_out, z0, z1, 90, 270, material=matl)
    d['R_cut'] = shell(prefix + '_R_cut', r_in, r_out, z0, z1, cut[0], 90, material=matl)
    d['L_cut'] = shell(prefix + '_L_cut', r_in, r_out, z0, z1, 90, cut[1], material=matl)
    return d

casing = half_pair('casing', RC_I, RC_O, 0.08, 1.90, M['casing'], CUT_C)
insul = half_pair('insul', RI_I, RI_O, 0.12, 1.86, M['insul'], CUT_I)
# tanque: una pieza (no se mueve en el despiece)
tank_full = shell('tank_full', RT_I, RT_O, Z_T0, Z_T1, 0, 360, material=M['tank'])
tank_cut = shell('tank_cut', RT_I, RT_O, Z_T0, Z_T1, CUT_T[0], CUT_T[1], material=M['tank'])
tank_top = shell('tank_top', 0.0005, RT_O, Z_T1, Z_T1 + 0.04, CUT_T[0], CUT_T[1], material=M['tank'])
tank_top_full = shell('tank_top_full', 0.0005, RT_O, Z_T1, Z_T1 + 0.04, 0, 360, material=M['tank'])
tank_bot = shell('tank_bot', 0.0005, RT_O, Z_T0 - 0.04, Z_T0, 0, 360, material=M['tank'])
# tapas de la carcasa y del aislante
casing_cap_full = shell('casing_cap_full', 0.0005, RC_O, 1.90, 1.95, 0, 360, material=M['casing_cap'])
casing_cap_cut = shell('casing_cap_cut', 0.0005, RC_O, 1.90, 1.95, CUT_C[0], CUT_C[1], material=M['casing_cap'])
insul_top_full = shell('insul_top_full', 0.0005, RI_I, 1.84, 1.86, 0, 360, material=M['insul_cap'])
insul_top_cut = shell('insul_top_cut', 0.0005, RI_I, 1.84, 1.86, CUT_I[0], CUT_I[1], material=M['insul_cap'])
casing_base = shell('casing_base', 0.0005, RC_O, 0.0, 0.08, 0, 360, material=M['base'])
insul_bot = shell('insul_bot', 0.0005, RI_I, 0.08, 0.16, 0, 360, material=M['insul_cap'])

# paneles de acceso (sólo en carcasa completa)
panels = []
for i, z in enumerate(ELEM_Z):
    a = ELEM_A * D2R
    p = box('panel%d' % i, (0.2, 0.02, 0.24), (RC_O * math.cos(a) + 0.006 * math.cos(a), RC_O * math.sin(a) + 0.006 * math.sin(a), z + 0.06),
            M['panel'], rot=(0, 0, a + math.pi / 2), bev=0.008)
    panels.append(p)

# agua: rebanadas (sección en mitad trasera y>=0)
N_SL = 28
WZ0, WZ1 = Z_T0 + 0.005, Z_T1 - 0.005
water = []
for i in range(N_SL):
    z0 = WZ0 + (WZ1 - WZ0) * i / N_SL
    z1 = WZ0 + (WZ1 - WZ0) * (i + 1) / N_SL
    m = mat('w%d' % i, '#2E86DE')
    ob = shell('water%d' % i, 0.0005, RT_I - 0.002, z0, z1, 0, 180, segs=40, material=m)
    ob.modifiers['bev'].width = 0.0
    water.append(ob)

# resistencias (varillas en U, entran por el costado)
def element(idx, z):
    a = ELEM_A * D2R
    out = Vector((math.cos(a), math.sin(a), 0))
    din = -out
    P = out * RT_O
    root = empty('elem%d' % idx, (P.x, P.y, z))
    L = 0.40
    sep = 0.035
    up = Vector((0, 0, 1))
    pts = []
    rr = []
    # pierna superior -> curva U -> pierna inferior (coordenadas locales)
    pts.append(Vector((0, 0, sep)) + din * 0.02)
    pts.append(Vector((0, 0, sep)) + din * L)
    for s in range(1, 8):
        ang = math.pi * s / 8
        c = din * L + din * (sep * math.sin(ang)) + Vector((0, 0, sep * math.cos(ang)))
        pts.append(c)
    pts.append(Vector((0, 0, -sep)) + din * L)
    pts.append(Vector((0, 0, -sep)) + din * 0.02)
    rod = tube_curve('rod%d' % idx, [tuple(p) for p in pts], 0.011, M['rod%d' % (idx + 1)])
    rod.parent = root
    fl = cyl('flange%d' % idx, 0.055, -0.02, 0.025, M['flange'], segs=6)
    fl.parent = root
    fl.rotation_euler = (0, math.pi / 2, a)
    # el cilindro está a lo largo de z local -> girarlo para que salga radialmente
    fl.rotation_euler = (0, 0, 0)
    fl.matrix_basis = Matrix.Translation((0, 0, 0)) @ (Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    # termostato encima de la brida (pegado al tanque por fuera)
    th = empty('thermo%d' % idx, (P.x, P.y, z + 0.17))
    body = box('thermo_body%d' % idx, (0.06, 0.13, 0.15), (0.03, 0, 0), M['thermo%d' % (idx + 1)], bev=0.012)
    body.parent = th
    led = sphere('led%d' % idx, 0.018, (0.064, 0.03, 0.04), M['led%d' % (idx + 1)])
    led.parent = th
    knob = cyl('knob%d' % idx, 0.022, 0.0, 0.02, M['flange'], segs=16, bev=0.004)
    knob.parent = th
    knob.matrix_basis = Matrix.Translation((0.06, -0.03, -0.03)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    th.rotation_euler = (0, 0, a)
    wire = tube_curve('wire%d' % idx, [(0.0, 0, 0.0), (0.03, 0, -0.04), (0.02, 0, -0.12)], 0.006, M['flange'])
    wire.parent = th
    return root, rod, th, P

elem_root = []; elem_rod = []; thermo_root = []; elem_P = []
for i, z in enumerate(ELEM_Z):
    r, rod, th, P = element(i, z)
    elem_root.append(r); elem_rod.append(rod); thermo_root.append(th); elem_P.append(P)

# tubo de inmersión (agua fría) — media caña abierta al frente en el corte para ver el agua
DIP_XY = (-0.17, -0.12)
dip_root = empty('dip_root', (DIP_XY[0], DIP_XY[1], 0))
dip_full = shell('dip_full', 0.020, 0.028, 0.32, 1.98, 0, 360, segs=24, material=M['dip'])
dip_cut = shell('dip_cut', 0.020, 0.028, 0.32, 1.98, -60, 240, segs=24, material=M['dip'])
dip_cut.rotation_euler = (0, 0, 0)
for o in (dip_full, dip_cut):
    o.parent = dip_root
cold_nip = cyl('cold_nip', 0.04, 1.84, 2.06, M['cold_pipe'], segs=6, loc=(0, 0, 0))
cold_nip.parent = dip_root
# salida de agua caliente
HOT_XY = (0.22, -0.08)
hot_root = empty('hot_root', (HOT_XY[0], HOT_XY[1], 0))
hot_nip = cyl('hot_nip', 0.04, 1.80, 2.06, M['hot_pipe'], segs=6)
hot_nip.parent = hot_root
hot_in = shell('hot_in', 0.018, 0.026, 1.66, 1.82, 0, 360, segs=20, material=M['hot_pipe'])
hot_in.parent = hot_root

# ánodo (barra protectora) — segmentos para que se "gaste"
AN_XY = (0.03, -0.13)
an_root = empty('anode_root', (AN_XY[0], AN_XY[1], 0))
an_head = cyl('anode_head', 0.038, 1.84, 1.98, M['anode_head'], segs=6)
an_head.parent = an_root
AN_SEG = 14
an_segs = []
AZ0, AZ1 = 0.38, 1.84
for i in range(AN_SEG):
    z0 = AZ0 + (AZ1 - AZ0) * i / AN_SEG
    z1 = AZ0 + (AZ1 - AZ0) * (i + 1) / AN_SEG
    s = cyl('anode%d' % i, 0.022, z0, z1 + 0.002, M['anode'], segs=20, bev=0.0)
    s.parent = an_root
    an_segs.append(s)
an_tip = sphere('anode_tip', 0.022, (0, 0, AZ0), M['anode'])
an_tip.parent = an_root
random.seed(7)
rust_spots = []
for i in range(26):
    zz = random.uniform(AZ0 + 0.05, AZ1 - 0.15)
    aa = random.uniform(-160, -20) * D2R
    sp = sphere('rspot%d' % i, 0.012, (0.021 * math.cos(aa), 0.021 * math.sin(aa), zz), M['rust'], seg=10)
    sp.scale = (0, 0, 0)
    sp.parent = an_root
    rust_spots.append(sp)
rust_flakes = []
for i in range(40):
    f = sphere('rflake%d' % i, 0.008, (0, 0, -5), M['rust'], seg=8)
    rust_flakes.append(f)

# válvula de seguridad (T&P) en el costado izquierdo-frente
TPV_A = 200 * D2R
tpv_root = empty('tpv_root', (RT_O * math.cos(TPV_A), RT_O * math.sin(TPV_A), 1.62))
tpv_root.rotation_euler = (0, 0, TPV_A)
tp_stem = cyl('tpv_stem', 0.03, 0, 0.24, M['tpv'], segs=16)
tp_stem.matrix_basis = Matrix.Rotation(math.pi / 2, 4, 'Y')
tp_stem.parent = tpv_root
tp_body = box('tpv_body', (0.09, 0.09, 0.12), (0.26, 0, 0), M['tpv'], bev=0.015)
tp_body.parent = tpv_root
tp_lever = box('tpv_lever', (0.02, 0.10, 0.025), (0.26, 0, 0.08), M['tpv'], bev=0.006)
tp_lever.parent = tpv_root
tp_pipe = tube_curve('tpv_pipe', bent_path([(0.26, 0, -0.06), (0.26, 0, -0.25), (0.26, 0, -1.25)], 0.06), 0.018, M['tpv_pipe'])
tp_pipe.parent = tpv_root

# válvula de drenaje abajo
DR_A = -8 * D2R
dr_root = empty('drain_root', (RT_O * math.cos(DR_A), RT_O * math.sin(DR_A), 0.30))
dr_root.rotation_euler = (0, 0, DR_A)
dr_stem = cyl('drain_stem', 0.025, 0, 0.22, M['drain'], segs=12)
dr_stem.matrix_basis = Matrix.Rotation(math.pi / 2, 4, 'Y')
dr_stem.parent = dr_root
dr_body = cyl('drain_body', 0.045, -0.03, 0.03, M['drain'], segs=16)
dr_body.location = (0.2, 0, 0)
dr_body.parent = dr_root

# ---- tuberías externas y ducha
SH_X = 2.25
hot_line = tube_curve('hot_line', bent_path([(HOT_XY[0], HOT_XY[1], 2.05), (HOT_XY[0], HOT_XY[1], 2.52),
                                              (SH_X, HOT_XY[1], 2.52), (SH_X, HOT_XY[1], 1.55)], 0.1), 0.032, M['hot_pipe'])
cold_line = tube_curve('cold_line', bent_path([(DIP_XY[0], DIP_XY[1], 2.05), (DIP_XY[0], DIP_XY[1], 2.40),
                                               (-3.5, DIP_XY[1], 2.40)], 0.1), 0.032, M['cold_pipe'])
shower_root = empty('shower_root', (SH_X, HOT_XY[1], 0))
valve_body = cyl('valve_body', 0.07, 1.47, 1.63, M['shower'], segs=24)
valve_body.parent = shower_root
handle = empty('handle', (0, -0.08, 1.55))
handle.parent = shower_root
h_hub = cyl('h_hub', 0.035, -0.02, 0.04, M['handle'], segs=16)
h_hub.matrix_basis = Matrix.Rotation(-math.pi / 2, 4, 'X')
h_hub.parent = handle
for k in range(4):
    arm = box('h_arm%d' % k, (0.11, 0.026, 0.026), (0, -0.02, 0), M['handle'], bev=0.01)
    arm.rotation_euler = (0, k * math.pi / 2, 0)
    arm.location = (0.055 * math.cos(k * math.pi / 2), -0.02, 0.055 * math.sin(k * math.pi / 2))
    arm.rotation_euler = (0, -k * math.pi / 2, 0)
    arm.parent = handle
riser = tube_curve('riser', bent_path([(0, 0, 1.62), (0, 0, 2.70), (0.32, 0, 2.70), (0.32, 0, 2.62)], 0.07), 0.028, M['shower'])
riser.parent = shower_root
head = cyl('shower_head', 0.13, 2.52, 2.60, M['shower'], segs=32, loc=(0.32, 0, 0))
head.parent = shower_root
head_c = cyl('shower_neck', 0.05, 2.58, 2.64, M['shower'], segs=16, loc=(0.32, 0, 0))
head_c.parent = shower_root
tray = box('tray', (0.9, 0.7, 0.06), (0.32, 0.05, 0.03), M['tray'], bev=0.02)
tray.parent = shower_root
random.seed(3)
drops = []
for i in range(46):
    d = sphere('drop%d' % i, 0.014, (0, 0, -5), M['drop'], seg=10)
    d.scale = (1, 1, 2.2)
    drops.append((d, random.random(), random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1)))

# ---- partículas de agua caliente / fría
conv = []
random.seed(11)
for i in range(46):
    p = sphere('conv%d' % i, 0.016, (0, 0, -5), M['hotp'], seg=10)
    conv.append((p, random.random(), random.uniform(-0.25, 0.25), random.choice([0, 1]), random.uniform(0.7, 1.2)))
flowhot = []
for i in range(26):
    p = sphere('fhot%d' % i, 0.02, (0, 0, -5), M['hotp'], seg=10)
    flowhot.append((p, i / 26))
cold_ps = []
for i in range(34):
    p = sphere('cold%d' % i, 0.015, (0, 0, -5), M['coldp'], seg=10)
    cold_ps.append((p, random.random(), random.uniform(-1, 1)))

PARKABLE = [d[0] for d in drops] + [c[0] for c in conv] + [f[0] for f in flowhot] + [c[0] for c in cold_ps] + rust_flakes + rust_spots

# ---- termo (comparación)
thermos_root = empty('thermos', (-1.35, 0.1, 0))
tb = shell('th_body', 0.15, 0.2, 0.02, 0.95, -20, 200, material=M['th_body']); tb.parent = thermos_root
tbase = shell('th_base', 0.0005, 0.2, 0.0, 0.03, 0, 360, material=M['th_body']); tbase.parent = thermos_root
ti = shell('th_inner', 0.13, 0.15, 0.05, 0.95, -20, 200, material=M['th_in']); ti.parent = thermos_root
tl = shell('th_liq', 0.0005, 0.129, 0.06, 0.75, 0, 180, material=M['th_liq']); tl.parent = thermos_root
tc = cyl('th_cap', 0.16, 0.95, 1.12, M['th_cap'], segs=32); tc.parent = thermos_root
tc2 = cyl('th_cap2', 0.1, 1.12, 1.18, M['th_cap'], segs=24); tc2.parent = thermos_root

# ---- cámara
cam_data = bpy.data.cameras.new('cam')
cam_data.sensor_fit = 'VERTICAL'
cam_data.sensor_height = 36
cam_data.clip_start = 0.05
cam_data.clip_end = 100
cam = bpy.data.objects.new('cam', cam_data)
link(cam)
sc.camera = cam

# ------------------------------------------------------------------ guion de tiempos (s)
T_EXPLODE = 7.95     # "El calentador..."
T_CUTSW = 8.0
T_REASM = 12.9       # vuelve a vista de corte armada
T_TERMO = 13.55
T_ROD_ON = 17.2      # "se ponen rojas"
T_OFF = 43.42        # "apaga las varillas"
T_ON2 = 45.95        # "las vuelve a prender"
T_EXP2 = 53.45       # pregunta: se abre de nuevo
T_POP = 57.1         # "Síguenos": se rearma con pop

def cam_keys():
    # (t, loc, target, lens)
    return [
        (0.0,  (SH_X + 0.85, -1.75, 2.05), (SH_X + 0.28, -0.08, 2.30), 32),
        (1.8,  (SH_X + 1.05, -2.05, 1.90), (SH_X + 0.22, -0.08, 1.98), 32),
        (3.4,  (SH_X + 0.30, -3.30, 2.30), (SH_X - 0.55, -0.08, 2.15), 32),
        (5.3,  (1.15, -3.45, 2.35), (0.55, -0.08, 1.90), 32),
        (7.4,  (1.05, -3.75, 1.85), (0.05, 0.0, 1.30), 32),
        (9.0,  (1.25, -5.25, 2.30), (0.0, 0.0, 1.62), 32),
        (11.0, (0.85, -5.35, 2.10), (0.0, 0.0, 1.55), 32),
        (12.8, (0.30, -4.80, 1.90), (-0.35, 0.0, 1.30), 32),
        (14.8, (-0.55, -4.40, 1.80), (-0.55, 0.0, 1.20), 32),
        (16.4, (1.10, -2.65, 1.35), (0.15, -0.05, 1.05), 32),
        (19.0, (1.35, -2.15, 1.10), (0.12, -0.05, 0.95), 32),
        (22.0, (0.85, -2.70, 1.30), (0.05, 0.0, 1.10), 32),
        (25.5, (-0.30, -3.20, 1.45), (0.0, 0.0, 1.22), 32),
        (28.3, (0.10, -3.10, 2.10), (0.15, 0.0, 1.55), 32),
        (30.6, (1.45, -3.40, 2.55), (0.95, -0.05, 2.05), 32),
        (32.2, (-0.25, -2.95, 1.95), (-0.15, 0.0, 1.40), 32),
        (35.0, (-0.85, -2.45, 1.10), (-0.12, -0.05, 0.80), 32),
        (37.5, (-0.30, -2.85, 1.25), (0.0, 0.0, 1.00), 32),
        (39.6, (1.30, -2.30, 1.70), (0.50, -0.30, 1.40), 32),
        (42.0, (1.75, -1.75, 1.65), (0.55, -0.32, 1.40), 32),
        (44.5, (1.55, -2.05, 1.15), (0.50, -0.30, 1.08), 32),
        (46.6, (0.80, -2.00, 1.55), (0.05, -0.12, 1.32), 32),
        (49.0, (0.60, -1.75, 1.25), (0.03, -0.13, 1.08), 32),
        (51.5, (0.70, -1.80, 0.90), (0.03, -0.13, 0.85), 32),
        (53.3, (0.95, -2.80, 1.35), (0.0, 0.0, 1.22), 32),
        (55.2, (1.35, -5.20, 2.30), (0.0, 0.0, 1.58), 32),
        (57.0, (0.60, -5.30, 2.25), (0.0, 0.0, 1.50), 32),
        (58.3, (0.10, -4.30, 1.85), (0.0, 0.0, 1.22), 32),
        (60.5, (-0.55, -4.10, 1.85), (0.0, 0.0, 1.22), 32),
    ]

KEYS = cam_keys()

def catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)

def cam_at(t):
    ks = KEYS
    if t <= ks[0][0]:
        i = 0
    else:
        i = 0
        while i < len(ks) - 2 and t > ks[i + 1][0]:
            i += 1
    k1, k2 = ks[i], ks[i + 1]
    u = clamp((t - k1[0]) / (k2[0] - k1[0]))
    # suavizado (ease in-out ligero) para movimientos fluidos
    u = 0.5 * u + 0.5 * smooth(u)
    k0 = ks[max(0, i - 1)]
    k3 = ks[min(len(ks) - 1, i + 2)]
    out = []
    for idx in (1, 2):
        v = [catmull(k0[idx][c], k1[idx][c], k2[idx][c], k3[idx][c], u) for c in range(3)]
        out.append(Vector(v))
    lens = lerp(k1[3], k2[3], u)
    return out[0], out[1], lens

def look_at(ob, loc, target):
    ob.location = loc
    d = (target - loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ estado por fotograma
def temp_color(T):
    stops = [(0.0, hexc('#2E86DE')), (0.35, hexc('#5FA8E8')), (0.55, hexc('#F2A33A')), (0.78, hexc('#F26A2A')), (1.0, hexc('#E0302A'))]
    T = clamp(T)
    for j in range(len(stops) - 1):
        a, ca = stops[j]; b, cb = stops[j + 1]
        if T <= b:
            return lerpc(ca, cb, (T - a) / (b - a))
    return stops[-1][1]

def strat(zn):
    return 0.08 + 0.92 * clamp(zn) ** 0.85

def rod_level(t):
    on = ease(t, T_ROD_ON - 0.3, T_ROD_ON + 0.6)
    on *= 1 - ease(t, T_OFF, T_OFF + 0.35)
    on2 = ease(t, T_ON2, T_ON2 + 0.4) * (1 - ease(t, 52.8, 53.6))
    return max(on, on2) if t < T_OFF + 0.35 or t > T_ON2 else on

def water_T(zn, t):
    zc = [(ELEM_Z[0] - WZ0) / (WZ1 - WZ0), (ELEM_Z[1] - WZ0) / (WZ1 - WZ0)]
    # 1) antes: agua tibia-fría uniforme (se ve al cortar)
    T = 0.1
    # 2) resistencias calientan el agua alrededor
    k = ease(t, T_ROD_ON, 21.5)
    local = max(math.exp(-((zn - c) / 0.12) ** 2) for c in zc)
    T = T + 0.55 * k * local
    # 3) estratificación: lo caliente sube
    s = ease(t, 22.6, 28.0)
    T = lerp(T, strat(zn), s)
    # 4) entra agua fría abajo
    c = ease(t, 34.4, 37.5)
    cold_h = 0.30 * c
    if zn < cold_h + 0.08:
        T = lerp(T, 0.0, clamp((cold_h + 0.08 - zn) / 0.10) * c)
    # 5) termostato: sube al punto, apaga, baja un poco, prende
    if t > 39.4:
        heat = ease(t, 40.0, 43.4) * 0.08 - ease(t, 43.8, 45.9) * 0.06 + ease(t, 46.0, 48.0) * 0.06
        T = clamp(T + heat * clamp(zn * 1.4))
    return T

def set_vis(ob, v):
    ob.hide_render = not v
    ob.hide_viewport = not v

def tint(name, h):
    set_col(name, lerpc(base_col(name), YELLOW, clamp(h)))

def pulse(t, t0, hold=1.2):
    # resaltado amarillo: sube rápido, se mantiene, baja
    return ease(t, t0 - 0.15, t0 + 0.2) * (1 - ease(t, t0 + hold, t0 + hold + 0.5))

def explode_amount(t):
    e1 = ease(t, T_EXPLODE, T_EXPLODE + 2.4)
    r1 = ease(t, T_REASM, T_REASM + 0.9)
    e2 = ease(t, T_EXP2 + 0.2, T_EXP2 + 1.6)
    r2 = back_out(clamp((t - T_POP) / 0.45))
    if t < T_EXP2:
        return e1 * (1 - r1)
    return e2 * (1 - r2) if t >= T_POP else e2

def stag(E, a, b):
    # despiece escalonado (cada pieza arranca a su tiempo)
    return smooth((E - a) / (b - a))

ANCH = {}

def state(t):
    E = explode_amount(t)
    cut = (T_CUTSW <= t < T_EXP2 + 0.25)
    # mitades de carcasa/aislante
    eC = stag(E, 0.0, 0.55); eI = stag(E, 0.12, 0.7); eCap = stag(E, 0.05, 0.6)
    eTop = stag(E, 0.3, 0.85); eEl = stag(E, 0.45, 1.0); eV = stag(E, 0.5, 1.0)
    for d, dx in ((casing, 1.25), (insul, 0.72)):
        e = eC if d is casing else eI
        for key, ob in d.items():
            side = 1 if key.startswith('R') else -1
            ob.location = (side * dx * e, 0, 0)
            set_vis(ob, key.endswith('cut') == cut)
    set_vis(casing_cap_full, not cut); set_vis(casing_cap_cut, cut)
    set_vis(insul_top_full, not cut); set_vis(insul_top_cut, cut)
    casing_cap_full.location = casing_cap_cut.location = (0, 0, 1.75 * eCap)
    insul_top_full.location = insul_top_cut.location = (0, 0, 1.35 * eCap)
    set_vis(tank_full, not cut); set_vis(tank_cut, cut)
    set_vis(tank_top_full, not cut); set_vis(tank_top, cut)
    for p in panels:
        set_vis(p, not cut)
        p.location.z = p.location.z  # fijo con la carcasa der.
    for i, p in enumerate(panels):
        a = ELEM_A * D2R
        p.location.x = (RC_O + 0.006) * math.cos(a) + 1.25 * eC
    # piezas superiores suben
    dip_root.location.z = 0.95 * eTop
    hot_root.location.z = 0.55 * eTop
    an_root.location.z = 1.05 * eTop
    set_vis(dip_full, not cut); set_vis(dip_cut, cut)
    hot_line.location.z = 0.55 * eTop
    cold_line.location.z = 0.95 * eTop
    shower_root.location.z = 0.55 * eTop
    # resistencias salen en dirección radial, termostatos también
    a = ELEM_A * D2R
    out = Vector((math.cos(a), math.sin(a), 0))
    for i in range(2):
        P = elem_P[i]
        elem_root[i].location = Vector((P.x, P.y, ELEM_Z[i])) + out * (0.85 * eEl)
        thermo_root[i].location = Vector((P.x, P.y, ELEM_Z[i] + 0.17)) + out * (0.55 * eEl) + Vector((0, 0, 0.12 * eEl))
    tpv_root.location = Vector((RT_O * math.cos(TPV_A), RT_O * math.sin(TPV_A), 1.62)) + Vector((math.cos(TPV_A), math.sin(TPV_A), 0)) * (0.75 * eV)
    drn = Vector((math.cos(DR_A), math.sin(DR_A), 0))
    dr_root.location = Vector((RT_O * math.cos(DR_A), RT_O * math.sin(DR_A), 0.30)) + drn * (0.75 * eV)

    # ---- agua
    for i, ob in enumerate(water):
        zn = (i + 0.5) / N_SL
        set_col('w%d' % i, temp_color(water_T(zn, t)))
        set_vis(ob, cut)

    # ---- resistencias
    lv = rod_level(t) if cut or t < T_EXP2 else 0.0
    rod_on = lv
    for i in range(2):
        c = lerpc(hexc('#8E949C'), hexc('#FF4A1C'), lv)
        h = pulse(t, 15.92, 1.0)
        c = lerpc(c, YELLOW, h * (1 - lv))
        set_col('rod%d' % (i + 1), c)
    # ---- termostatos / led
    th_h = pulse(t, 39.84, 1.4)
    for i in range(2):
        tint('thermo%d' % (i + 1), th_h * 0.85)
        set_col('led%d' % (i + 1), lerpc(hexc('#145C33'), hexc('#7CFFB0'), rod_on))
    # ---- otros resaltados en amarillo
    tint('insul', pulse(t, 11.2, 2.2) * 0.0)  # ya es amarillo: se resalta con brillo en 2D
    tint('dip', pulse(t, 33.9, 1.6) * 0.9)
    tint('hot_pipe', pulse(t, 29.4, 1.0) * 0.6)
    tint('anode', pulse(t, 47.76, 1.2) * 0.9)
    tint('tank', pulse(t, 8.96, 0.7) * 0.6)
    tint('tpv', 0.0)

    # ---- ánodo que se gasta
    wear = ease(t, 48.9, 53.2)
    random.seed(5)
    for i, s in enumerate(an_segs):
        w = wear * random.uniform(0.25, 0.75)
        k = 1 - w
        s.scale = (k, k, 1)
    an_tip.scale = (1 - wear * 0.5,) * 3
    for i, sp in enumerate(rust_spots):
        on = ease(t, 48.9 + i * 0.12, 49.3 + i * 0.12) * (1 - ease(t, 53.4, 53.8))
        sp.scale = (on, on, on * 1.4)
    for i, f in enumerate(rust_flakes):
        ph = ((t - 49.0) * 0.45 + i / len(rust_flakes)) % 1.0
        vis = 49.0 < t < 53.6
        if vis:
            zz = lerp(AZ1 - 0.2, AZ0, (i * 0.37) % 1.0) - ph * 0.45
            ang = (i * 137.5) * D2R
            rr = 0.03 + ph * 0.09
            f.location = (AN_XY[0] + rr * math.cos(ang), AN_XY[1] - 0.03 - abs(rr * math.sin(ang)) * 0.5, max(0.25, zz))
            sc_ = math.sin(ph * math.pi)
            f.scale = (sc_, sc_, sc_)
        else:
            f.location = (0, 0, -5)

    # ---- ducha: llave y gotas
    hrot = ease(t, 0.25, 1.1) * (math.pi * 0.5)
    handle.rotation_euler = (0, hrot, 0)
    water_on = ease(t, 0.9, 1.3) * (1 - ease(t, 7.4, 7.9))
    water_on = max(water_on, ease(t, 29.6, 30.2) * (1 - ease(t, 32.8, 33.3)))
    hx = SH_X + 0.32; hy = HOT_XY[1]
    for (d, ph, ox, oy) in drops:
        p = (t * 1.6 + ph) % 1.0
        if water_on > 0.02 and not cut or (water_on > 0.02 and t > 29):
            z = 2.50 - p * 2.42
            d.location = (hx + ox * (1 + p), hy + oy * (1 + p), z + 0.0 * shower_root.location.z + shower_root.location.z * (1 - p))
            s_ = water_on
            d.scale = (s_, s_, 2.2 * s_)
        else:
            d.location = (0, 0, -5)

    # ---- corrientes de convección (agua caliente sube)
    cv = ease(t, 18.0, 19.0) * (1 - ease(t, 31.2, 32.0))
    cv = max(cv, ease(t, 46.2, 46.8) * (1 - ease(t, 47.2, 47.6)) * 0.0)
    for (p, ph, ox, which, sp) in conv:
        if cv < 0.02 or not cut:
            p.location = (0, 0, -5); continue
        u = (t * 0.22 * sp + ph) % 1.0
        z0 = ELEM_Z[which]
        z = lerp(z0, WZ1 - 0.06, u)
        spread = 0.15 + 0.6 * u
        x = 0.02 + ox * spread + 0.04 * math.sin(t * 2.0 + ph * 9)
        y = -0.06 - 0.10 * abs(math.sin(ph * 20))
        p.location = (x, y, z)
        s_ = cv * math.sin(u * math.pi) ** 0.5
        p.scale = (s_, s_, s_)
        set_col('hotp', hexc('#FF8A2A'))
    # agua caliente saliendo hacia la ducha
    fh = ease(t, 28.6, 29.2) * (1 - ease(t, 31.0, 31.6))
    path = bent_path([(HOT_XY[0], HOT_XY[1], 1.70), (HOT_XY[0], HOT_XY[1], 2.52), (SH_X, HOT_XY[1], 2.52), (SH_X, HOT_XY[1], 1.62)], 0.1)
    plen = [0.0]
    for j in range(1, len(path)):
        plen.append(plen[-1] + (Vector(path[j]) - Vector(path[j - 1])).length)
    for (p, ph) in flowhot:
        if fh < 0.02:
            p.location = (0, 0, -5); continue
        u = (t * 0.35 + ph) % 1.0
        s = u * plen[-1]
        j = 1
        while j < len(plen) - 1 and plen[j] < s:
            j += 1
        k = (s - plen[j - 1]) / max(1e-6, plen[j] - plen[j - 1])
        q = Vector(path[j - 1]).lerp(Vector(path[j]), k)
        q.y -= 0.045
        p.location = q
        p.scale = (fh, fh, fh)
    # agua fría entrando por el tubo largo y saliendo abajo
    cf = ease(t, 32.6, 33.3) * (1 - ease(t, 38.9, 39.6))
    for (p, ph, side) in cold_ps:
        if cf < 0.02 or not cut:
            p.location = (0, 0, -5); continue
        u = (t * 0.42 + ph) % 1.0
        if u < 0.62:
            z = lerp(1.95, 0.34, u / 0.62)
            p.location = (DIP_XY[0], DIP_XY[1] - 0.008, z)
        else:
            v = (u - 0.62) / 0.38
            p.location = (DIP_XY[0] + side * 0.32 * v, DIP_XY[1] - 0.02 - 0.05 * v, 0.30 - 0.04 * math.sin(v * math.pi))
        p.scale = (cf, cf, cf)

    # ---- termo
    tk = back_out(clamp((t - T_TERMO + 0.1) / 0.5)) * (1 - ease(t, 15.0, 15.5))
    thermos_root.scale = (tk, tk, tk) if tk > 0.001 else (0.0001,) * 3
    set_vis(thermos_root, tk > 0.001)
    for ob in thermos_root.children:
        set_vis(ob, tk > 0.001)

    for ob in PARKABLE:
        hid = ob.location.z < -4 or ob.scale.x < 0.01
        ob.hide_render = hid
    return dict(E=E, cut=cut, rod=rod_on)

# ------------------------------------------------------------------ anclas 2D (para etiquetas, brillo, vapor)
def proj(p):
    co = world_to_camera_view(sc, cam, Vector(p))
    return [co.x * W, (1 - co.y) * H, co.z]

def anchors(t, st):
    A = {}
    bpy.context.view_layer.update()
    def wp(ob, local=(0, 0, 0)):
        return ob.matrix_world @ Vector(local)
    # etiquetas del despiece
    A['casing'] = proj(wp(casing['R_full'], (RC_O, -0.25, 1.35)))
    A['insul'] = proj(wp(insul['L_full'], (-RI_O + 0.02, -0.25, 1.1)))
    A['tank'] = proj((-0.32, -0.36, 0.95))
    A['rods'] = proj(wp(elem_root[0]) + Vector((0, 0, 0)))
    A['rods_tip'] = proj(elem_rod[1].matrix_world @ Vector((-0.30, 0.2, 0.0)))
    A['thermo'] = proj(wp(thermo_root[1], (0.07, 0.0, 0.0)))
    A['dip'] = proj(wp(dip_root, (0, -0.02, 1.05)))
    A['dip_low'] = proj(wp(dip_root, (0, -0.02, 0.45)))
    A['hot'] = proj(wp(hot_root, (0, 0, 2.06)))
    A['anode'] = proj(wp(an_root, (0, -0.02, 1.25)))
    A['anode_low'] = proj(wp(an_root, (0, -0.02, 0.8)))
    A['tpv'] = proj(wp(tpv_root, (0.26, 0, 0.0)))
    A['heater_c'] = proj((0, 0, 1.0 + 0.6 * st['E']))
    A['heater_top'] = proj((0, 0, 2.0))
    A['shower_head'] = proj((SH_X + 0.32, HOT_XY[1], 2.50 + shower_root.location.z))
    A['shower_valve'] = proj((SH_X, HOT_XY[1] - 0.1, 1.55 + shower_root.location.z))
    A['thermos'] = proj((-1.35, 0.1, 0.6))
    A['water_top'] = proj((0.0, -0.05, 1.6))
    A['water_bot'] = proj((0.0, -0.05, 0.35))
    A['insul_cut'] = proj((RI_O * math.cos(-30 * D2R) * 0.97, RI_O * math.sin(-30 * D2R) * 0.97, 1.0))
    # silueta del aislante (para brillo amarillo)
    pts = []
    for key in ('L_full', 'R_full', 'L_cut', 'R_cut'):
        ob = insul[key]
        if ob.hide_render:
            continue
        vs = ob.data.vertices
        for vi in range(0, len(vs), 3):
            co = vs[vi].co
            if (co.x * co.x + co.y * co.y) > (RI_O - 0.01) ** 2:
                pts.append(proj(ob.matrix_world @ co))
    A['insul_pts'] = pts
    # resistencias: puntos a lo largo de la U
    rp = []
    for i in range(2):
        rod = elem_rod[i]
        for sp in rod.data.splines:
            for q in sp.points:
                rp.append(proj(rod.matrix_world @ Vector(q.co[:3])))
    A['rod_pts'] = rp
    A['rod_level'] = st['rod']
    A['E'] = st['E']
    A['cut'] = st['cut']
    return A

# ------------------------------------------------------------------ render
def render_range(outdir, f0, f1, step=1):
    os.makedirs(outdir, exist_ok=True)
    allA = {}
    ap = os.path.join(outdir, 'anchors_%05d_%05d.json' % (f0, f1))
    for f in range(f0, f1, step):
        t = f / FPS
        st = state(t)
        loc, tgt, lens = cam_at(t)
        look_at(cam, loc, tgt)
        cam_data.lens = lens
        cam_data.shift_y = 0.0
        A = anchors(t, st)
        allA[f] = A
        sc.render.filepath = os.path.join(outdir, 'f%05d.png' % f)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, '%.2fs' % (time.time() - t0), flush=True)
        if f % 24 == 0:
            json.dump(allA, open(ap, 'w'))
    json.dump(allA, open(ap, 'w'))

if __name__ == '__main__':
    argv = sys.argv[1:]
    outdir = argv[0]
    f0 = int(argv[1]); f1 = int(argv[2])
    step = int(argv[3]) if len(argv) > 3 else 1
    if len(argv) > 4 and argv[4] == 'list':
        frames = [int(x) for x in argv[5].split(',')]
        os.makedirs(outdir, exist_ok=True)
        allA = {}
        for f in frames:
            t = f / FPS
            st = state(t)
            loc, tgt, lens = cam_at(t)
            look_at(cam, loc, tgt)
            cam_data.lens = lens
            allA[f] = anchors(t, st)
            sc.render.filepath = os.path.join(outdir, 'f%05d.png' % f)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print('FRAME', f, '%.2fs' % (time.time() - t0), flush=True)
        json.dump(allA, open(os.path.join(outdir, 'anchors_list.json'), 'w'))
    else:
        render_range(outdir, f0, f1, step)
