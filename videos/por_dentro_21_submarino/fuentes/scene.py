"""Submarino - escena Workbench. Uso: python scene.py START END  |  python scene.py test f1,f2,..."""
import bpy, bmesh, math, sys, json, time, os
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tl import *

D = '/tmp/claude-0/s/199535344599/scratchpad/sub'
TAU = math.tau

def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexcol(h, a=1.0):
    h = h.lstrip('#')
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

MATS = {}
def mat(name, hx, metal=0.0, rough=0.5, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = hexcol(hx, alpha)
    m.metallic = metal; m.roughness = rough
    if alpha < 1:
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
    MATS[name] = m
    return m

mat('steel', '#66707C', 0.8, 0.3)      # acero gris oscuro
mat('steel2', '#8A949F', 0.8, 0.3)
mat('light', '#C3CBD4', 0.8, 0.25)     # gris claro brillante
mat('copper', '#C7743A', 0.9, 0.3)
mat('black', '#15171A', 0.0, 0.45)
mat('glass', '#9CCCF0', 0.0, 0.1, 0.2)  # casco exterior
mat('glass2', '#9FD3F0', 0.0, 0.1, 0.38)
mat('water', '#1FB8DA', 0.0, 0.15, 0.82)
mat('pcb', '#1F7A3A', 0.0, 0.45)
mat('chip', '#1A1A1C', 0.0, 0.35)
mat('screen', '#0F3540', 0.2, 0.2)
mat('mattress', '#506079', 0.0, 0.6)
mat('sonar', '#34506E', 0.3, 0.35)
mat('deck', '#8E98A4', 0.5, 0.45)
mat('bottle', '#7E8A96', 0.9, 0.25)

PIECES = {}; REST = {}
SUB = bpy.data.objects.new('SUB', None); sc.collection.objects.link(SUB)
def piece(name, rest=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    e.location = rest
    e.parent = SUB
    PIECES[name] = e; REST[name] = Vector(rest)
    bpy.context.view_layer.update()
    return e

ALL = []; TAG = {}
def tagit(o, *tags):
    for t in tags: TAG.setdefault(t, []).append(o)
    return o

def finish(o, parent, m, bevel=0.01, smooth=True, seg=2, tags=()):
    o.data.materials.clear(); o.data.materials.append(MATS[m])
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    if smooth and o.type == 'MESH':
        o.data.shade_smooth()
        try: o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()
    ALL.append(o)
    tagit(o, parent.name, *tags)
    return o

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o

def revolve(name, prof, th0, th1, nth=64, closed=False, wrap=None):
    """superficie de revolución alrededor del eje X. prof=[(x,r)]; y=r sin th, z=r cos th"""
    if wrap is None: wrap = abs((th1 - th0) - TAU) < 1e-6
    bm = bmesh.new()
    cols = nth if wrap else nth + 1
    grid = []
    for j in range(cols):
        th = th0 + (th1 - th0) * j / nth
        grid.append([bm.verts.new((x, r * math.sin(th), r * math.cos(th))) for x, r in prof])
    np_ = len(prof)
    for j in range(nth):
        j2 = (j + 1) % cols
        for i in range(np_ if closed else np_ - 1):
            i2 = (i + 1) % np_
            vs = [grid[j][i], grid[j][i2], grid[j2][i2], grid[j2][i]]
            try: bm.faces.new(vs)
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm)

def cylx(r, x0, x1, y, z, parent, m, verts=40, bevel=0.008, tags=()):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=x1 - x0,
                                        location=((x0 + x1) / 2, y, z), rotation=(0, math.pi / 2, 0))
    return finish(bpy.context.object, parent, m, bevel, tags=tags)
def cylz(r, z0, z1, x, y, parent, m, verts=40, bevel=0.008, tags=()):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    return finish(bpy.context.object, parent, m, bevel, tags=tags)
def box(sx, sy, sz, loc, parent, m, bevel=0.006, rot=None, tags=()):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = (sx, sy, sz)
    if rot: o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, parent, m, bevel, smooth=False, tags=tags)
def sphere(r, loc, parent, m, scale=(1, 1, 1), tags=()):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=40, ring_count=20)
    o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, parent, m, 0, tags=tags)
def wire(pts, parent, m='copper', r=0.012, tags=()):
    cu = bpy.data.curves.new('w', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('wire', cu); sc.collection.objects.link(o)
    o.data.materials.append(MATS[m])
    o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    ALL.append(o); tagit(o, parent.name, *tags)
    return o

# ================================================================= perfil del casco exterior
R = 0.62
def r_out(x):
    if x > 2.6: return R * math.sqrt(max(0.0, 1 - ((x - 2.6) / 0.9) ** 2))
    if x > -1.6: return R
    s = (-1.6 - x) / 1.9
    return R * (1 - 0.88 * s * s)
XS = [3.5 - 7.0 * i / 120 for i in range(121)]
XS = sorted(set(XS + [3.5 - 0.9 * (1 - math.cos(a * math.pi / 2 / 14)) for a in range(15)]), reverse=True)
PROF = [(x, r_out(x)) for x in XS]

# ---- casco exterior hidrodinámico (dos mitades semitransparentes: arriba / abajo)
P = piece('hull_top')
o = revolve('hullT', PROF, -math.pi / 2, math.pi / 2, 64)
s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.012
finish(o, P, 'glass', 0, tags=('outer',))
P = piece('hull_bot')
o = revolve('hullB', PROF, math.pi / 2, 3 * math.pi / 2, 64)
s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.012
finish(o, P, 'glass', 0, tags=('outer',))
# costura de unión (anillo de acero en la proa y en la popa)
for hx_, part in ((2.98, 'hull_top'), (-2.6, 'hull_top')):
    pass

# ================================================================= casco de presión (corte en sección: se quita la mitad -Y)
P = piece('phull')
RP = 0.44
pp = []
for i in range(13):  # tapa de popa elíptica
    a = math.pi / 2 * (1 - i / 12)
    pp.append((-1.85 - 0.22 * math.cos(a), RP * math.sin(a) + 1e-4 if i else 0.0))
pp = [(-2.07, 0.0)] + [(-1.85 - 0.22 * math.cos(math.pi / 2 * (i / 12)), RP * math.sin(math.pi / 2 * (i / 12))) for i in range(1, 13)]
pp += [(x, RP) for x in [-1.85 + 3.9 * k / 30 for k in range(1, 30)]]
pp += [(2.05 + 0.22 * math.sin(math.pi / 2 * (i / 12)), RP * math.cos(math.pi / 2 * (i / 12))) for i in range(0, 13)]
pp = sorted(pp, key=lambda p: p[0])
CUT0, CUT1 = -0.04, math.pi + 0.04
o = revolve('phullM', pp, CUT0, CUT1, 40)
s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.055; s.offset = -1; s.use_rim = True
PHULL = finish(o, P, 'steel', 0, tags=('phull_shell',))
RINGS = []
for k in range(10):
    x0 = -1.7 + 0.4 * k
    prof = [(x0 + 0.032 * math.cos(a * TAU / 10), 0.468 + 0.032 * math.sin(a * TAU / 10)) for a in range(10)]
    ro = revolve('ring', prof, CUT0, CUT1, 40, closed=True)
    RINGS.append(finish(ro, P, 'light', 0, tags=('rings',)))
# corte de la sección: borde del casco pintado en gris claro (cara de corte) -> ya lo da el rim del solidify

# ================================================================= interior: cubierta, sala de control, literas
P = piece('interior')
box(3.25, 0.74, 0.03, (0.35, 0.02, -0.185), P, 'deck', 0.004)        # cubierta
# mamparos (medio disco)
for xb in (0.36, -1.2):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.4, depth=0.025, location=(xb, 0, 0), rotation=(0, math.pi / 2, 0))
    bo = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(bo.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.0, 0), plane_no=(0, -1, 0), clear_outer=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if e.is_boundary])
    bm.to_mesh(bo.data); bm.free()
    finish(bo, P, 'steel2', 0.004)
    # puerta (hueco oscuro)
    box(0.03, 0.16, 0.3, (xb, 0.12, -0.02), P, 'black', 0.004)
# sala de control: consolas con pantallas
for xc in (0.62, 0.98, 1.34, 1.7):
    box(0.3, 0.12, 0.26, (xc, 0.3, -0.04), P, 'steel2', 0.01)
    box(0.24, 0.02, 0.13, (xc, 0.235, 0.03), P, 'screen', 0.003, rot=(math.radians(-12), 0, 0), tags=('screens',))
    box(0.1, 0.1, 0.1, (xc, 0.08, -0.12), P, 'black', 0.01)   # asiento
box(0.5, 0.22, 0.03, (1.15, -0.06, -0.02), P, 'steel2', 0.006)    # mesa de navegación
cylz(0.012, -0.17, -0.03, 1.15, -0.06, P, 'light', 12)
cylz(0.045, -0.17, 0.44, 1.05, 0.12, P, 'light', 24)               # pozo del periscopio
# literas (3 niveles, 2 juegos)
for xl in (-0.2, -0.75 + 0.62):
    pass
for xl in (-0.12, -0.72 + 0.9 * 0):
    pass
for xl in (-0.15,):
    for zi, zl in enumerate((-0.12, 0.04, 0.2)):
        box(0.5, 0.17, 0.05, (xl, 0.27 - 0.03 * zi, zl), P, 'mattress', 0.012)
        box(0.52, 0.19, 0.012, (xl, 0.27 - 0.03 * zi, zl - 0.032), P, 'light', 0.003)
    for xx in (xl - 0.26, xl + 0.26):
        cylz(0.01, -0.17, 0.3, xx, 0.18, P, 'light', 10, 0)
# ================================================================= baterías (bajo la cubierta, proa)
P = piece('battery', (1.15, 0, -0.29))
for i in range(6):
    for j in range(2):
        x = 0.5 + i * 0.25; y = -0.1 + j * 0.2
        box(0.21, 0.17, 0.16, (x, y, -0.29), P, 'black', 0.01)
        for s_ in (-1, 1):
            cylz(0.014, -0.21, -0.19, x + s_ * 0.06, y, P, 'copper', 12, 0.003)
        box(0.17, 0.012, 0.012, (x, y, -0.195), P, 'copper', 0.002)
# ================================================================= tanques de compensación (bajo la cubierta, popa)
P = piece('trim', (-0.5, 0, -0.3))
for y in (-0.13, 0.13):
    cylx(0.085, -0.95, -0.15, y, -0.3, P, 'steel2', 32, 0.03)
    for xb in (-0.75, -0.35):
        box(0.03, 0.2, 0.03, (xb, y, -0.39), P, 'light', 0.004)
wire([(-0.12, 0.13, -0.3), (-0.02, 0.0, -0.33), (-0.12, -0.13, -0.3)], P, 'copper', 0.01)
# ================================================================= motor eléctrico
P = piece('motor', (-1.55, 0, 0))
cylx(0.17, -1.82, -1.3, 0, 0, P, 'light', 48, 0.02)
for k in range(5):
    x = -1.75 + k * 0.1
    ro = revolve('wind', [(x + 0.018 * math.cos(a * TAU / 8), 0.178 + 0.018 * math.sin(a * TAU / 8)) for a in range(8)], 0, TAU, 40, closed=True)
    finish(ro, P, 'copper', 0)
cylx(0.12, -1.3, -1.24, 0, 0, P, 'steel2', 40, 0.01)
box(0.5, 0.36, 0.06, (-1.56, 0, -0.2), P, 'steel2', 0.01)
for x in (-1.75, -1.37):
    box(0.05, 0.3, 0.06, (x, 0, -0.15), P, 'steel2', 0.008)
wire([(-1.4, 0.12, 0.1), (-1.0, 0.2, 0.0), (0.3, 0.3, -0.2), (0.5, 0.1, -0.22)], P, 'copper', 0.012)
# ================================================================= máquina de oxígeno (electrólisis)
P = piece('o2', (-0.82, 0.1, 0.0))
box(0.42, 0.26, 0.34, (-0.82, 0.15, -0.0), P, 'light', 0.015)
box(0.32, 0.014, 0.24, (-0.86, 0.016, 0.0), P, 'pcb', 0.003, tags=('pcb',))       # circuito verde
for (cx, cz, w, h) in ((-0.93, 0.05, 0.08, 0.06), (-0.8, 0.07, 0.06, 0.05), (-0.92, -0.07, 0.05, 0.05), (-0.78, -0.06, 0.07, 0.04)):
    box(w, 0.016, h, (cx, 0.005, cz), P, 'chip', 0.002)
for k in range(6):
    box(0.004, 0.006, 0.18, (-0.99 + k * 0.045, 0.006, 0.0), P, 'copper', 0)
cylz(0.06, -0.15, 0.22, -0.66, 0.04, P, 'glass2', 32, 0.01)     # celda de electrólisis (vidrio)
cylz(0.012, -0.12, 0.18, -0.68, 0.04, P, 'light', 12, 0)
cylz(0.012, -0.12, 0.18, -0.64, 0.04, P, 'copper', 12, 0)
wire([(-0.66, 0.04, 0.22), (-0.66, 0.04, 0.32), (-0.5, 0.1, 0.36), (-0.3, 0.2, 0.36)], P, 'light', 0.014)  # salida O2
wire([(-1.03, 0.1, -0.1), (-1.12, 0.1, -0.12), (-1.15, 0.2, -0.17)], P, 'steel2', 0.014)               # entrada agua
# ================================================================= botellas de aire comprimido (entre los dos cascos, abajo)
P = piece('bottles', (0, 0, -0.5))
BOTTLES = []
for th in (math.pi - 0.42, math.pi - 0.78, math.pi + 0.42, math.pi + 0.78):
    y = 0.548 * math.sin(th); z = 0.548 * math.cos(th)
    BOTTLES.append(cylx(0.05, -0.85, 0.85, y, z, P, 'bottle', 32, 0.03))
    for xe in (-0.85, 0.85):
        BOTTLES.append(sphere(0.05, (xe, y, z), P, 'bottle', (0.6, 1, 1)))
    cylx(0.018, 0.86, 0.95, y, z, P, 'copper', 12, 0)
    for xb in (-0.5, 0.0, 0.5):
        ro = revolve('band', [(xb + 0.012 * math.cos(a * TAU / 6), 0.0515 + 0.008 * math.sin(a * TAU / 6)) for a in range(6)], 0, TAU, 24, closed=True)
        ro.location = (0, y, z); finish(ro, P, 'steel', 0)
# tuberías de aire hacia los tanques
PIPE_F = [(0.95, -0.25, -0.45), (1.6, -0.3, -0.5), (2.2, -0.2, -0.5), (2.4, -0.1, -0.42)]
PIPE_A = [(-0.95, -0.25, -0.45), (-1.5, -0.32, -0.42), (-1.95, -0.2, -0.42), (-2.15, -0.1, -0.36)]
wire(PIPE_F, P, 'copper', 0.014, tags=('pipes',)); wire(PIPE_A, P, 'copper', 0.014, tags=('pipes',))
wire([(0.95, 0.25, -0.45), (1.6, 0.3, -0.5), (2.2, 0.2, -0.5), (2.4, 0.1, -0.42)], P, 'copper', 0.014)
wire([(-0.95, 0.25, -0.45), (-1.5, 0.32, -0.42), (-1.95, 0.2, -0.42), (-2.15, 0.1, -0.36)], P, 'copper', 0.014)

# ================================================================= tanques de lastre (proa y popa) en corte + agua + válvulas
WATER = {}; CUTTER = {}
def tank(name, x0, x1, rest):
    P = piece(name, rest)
    rr = lambda x: min(r_out(x) * 0.93, 0.58)
    xs = [x0 + (x1 - x0) * k / 10 for k in range(11)]
    prof = [(x0, 0.0)] + [(x, rr(x)) for x in xs] + [(x1, 0.0)]
    o = revolve(name + 'M', prof, CUT0, CUT1, 40)
    s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.03; s.offset = -1; s.use_rim = True
    finish(o, P, 'light', 0)
    # agua (sólido completo) recortado por una caja = nivel
    w_in = 0.035
    wprof = [(x0 + w_in, 0.0)] + [(x0 + w_in + (x1 - x0 - 2 * w_in) * k / 10, rr(x0 + w_in + (x1 - x0 - 2 * w_in) * k / 10) - w_in) for k in range(11)] + [(x1 - w_in, 0.0)]
    wo = revolve(name + 'W', wprof, 0, TAU, 40)
    wo.data.materials.append(MATS['water'])
    wo.parent = P; wo.matrix_parent_inverse = P.matrix_world.inverted()
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, -10))
    cut = bpy.context.object; cut.name = name + 'cut'; cut.hide_render = True; cut.hide_viewport = False
    cut.display_type = 'WIRE'
    md = wo.modifiers.new('lvl', 'BOOLEAN'); md.operation = 'INTERSECT'; md.object = cut
    try: md.solver = 'EXACT'
    except Exception: pass
    ALL.append(wo); tagit(wo, name, 'water')
    WATER[name] = wo; CUTTER[name] = cut
    xm = (x0 + x1) / 2
    # rejillas de entrada de agua abajo (aberturas)
    box(0.24, 0.22, 0.04, (xm, 0, -rr(xm) - 0.03), P, 'black', 0.008)
    for k in (-1, 0, 1):
        box(0.03, 0.2, 0.012, (xm + k * 0.07, 0, -rr(xm) - 0.055), P, 'steel2', 0.002)
    # tubo de ventilación arriba (atraviesa el casco exterior)
    cylz(0.045, rr(xm) - 0.04, 0.7, xm, 0, P, 'light', 32, 0.008)
    cylz(0.058, 0.68, 0.7, xm, 0, P, 'steel', 32, 0.004)
    # válvula (tapa con bisagra)
    V = piece('valve_' + name[-1], (xm, -0.055, 0.705))
    V.parent = P; V.matrix_parent_inverse = P.matrix_world.inverted()
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.056, depth=0.018, location=(xm, 0, 0.712))
    finish(bpy.context.object, V, 'copper', 0.005)
    cylx(0.012, xm - 0.05, xm + 0.05, -0.058, 0.712, V, 'steel', 12, 0)
    return P, xm, rr(xm)
TF, XF, RF = tank('tank_f', 2.3, 2.76, (2.53, 0, 0))
TA, XA, RA = tank('tank_a', -2.56, -2.11, (-2.34, 0, 0))

# ================================================================= sonar esférico en la nariz
P = piece('sonar', (3.1, 0, 0))
SONAR = sphere(0.27, (3.1, 0, 0), P, 'sonar')
for k in range(-3, 4):
    a = k * 0.36
    rr_ = 0.272 * math.cos(a); xx = 3.1 + 0.272 * math.sin(a)
    ro = revolve('sring', [(xx + 0.007 * math.cos(q * TAU / 6), rr_ + 0.007 * math.sin(q * TAU / 6)) for q in range(6)], 0, TAU, 48, closed=True)
    finish(ro, P, 'light', 0, tags=('sonar_rings',))
box(0.2, 0.06, 0.1, (2.85, 0, -0.27), P, 'steel', 0.01)
box(0.06, 0.06, 0.2, (2.84, 0, -0.18), P, 'steel', 0.01)

# ================================================================= vela (torre)
def foil(x0, x1, w, z0, z1, parent, m, bevel=0.02):
    bm = bmesh.new()
    n = 28; pts = []
    for i in range(n + 1):
        s = i / n
        x = x1 - (x1 - x0) * s
        hw = w * (math.sin(math.pi * min(s * 1.6, 1) / 2) ** 0.6) * (1 - 0.75 * max(0, (s - 0.62) / 0.38) ** 1.5)
        pts.append((x, hw))
    loop = pts + [(x, -y) for x, y in reversed(pts[1:-1])]
    vs = [bm.verts.new((x, y, z0)) for x, y in loop]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj('foil', bm)
    return finish(o, parent, m, bevel, seg=3)
P = piece('sail', (1.2, 0, 0.9))
foil(0.68, 1.75, 0.13, 0.5, 1.25, P, 'steel')
box(0.6, 0.18, 0.02, (1.18, 0, 1.255), P, 'steel2', 0.006)
for x in (0.95, 1.4):
    box(0.06, 0.005, 0.12, (x, -0.118, 1.05), P, 'black', 0.003)   # ventanillas
P = piece('sailplanes', (1.35, 0, 1.0))
for s_ in (-1, 1):
    box(0.26, 0.42, 0.03, (1.37, s_ * 0.33, 1.0), P, 'steel2', 0.012)
cylx(0.02, 1.3, 1.44, 0, 1.0, P, 'steel', 12, 0)
# mástiles con periscopio
P = piece('masts', (1.2, 0, 1.25))
cylz(0.032, 0.95, 1.62, 1.05, 0.0, P, 'light', 24, 0.006, tags=('periscope',))
box(0.09, 0.07, 0.1, (1.07, 0, 1.64), P, 'steel', 0.012, tags=('periscope',))
box(0.012, 0.072, 0.05, (1.115, 0, 1.645), P, 'glass2', 0.002)
cylz(0.02, 0.95, 1.55, 1.26, 0.0, P, 'steel2', 16, 0.004)
cylz(0.035, 1.53, 1.58, 1.26, 0.0, P, 'black', 16, 0.004)
cylz(0.028, 0.95, 1.5, 1.45, 0.0, P, 'steel2', 16, 0.004)
box(0.08, 0.06, 0.06, (1.45, 0, 1.52), P, 'steel', 0.01)

# ================================================================= timones de profundidad de proa
P = piece('bowplanes', (2.2, 0, -0.05))
for s_ in (-1, 1):
    box(0.24, 0.46, 0.028, (2.2, s_ * 0.8, -0.05), P, 'steel2', 0.012)
cylx(0.025, 2.1, 2.3, 0, -0.05, P, 'steel', 12, 0)
for s_ in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.022, depth=0.5, location=(2.2, s_ * 0.38, -0.05), rotation=(math.pi / 2, 0, 0))
    finish(bpy.context.object, P, 'steel', 0)
# ================================================================= popa: cruz de timones
P = piece('stern', (-3.0, 0, 0))
def fin(dirv, P):
    # aleta fija trapezoidal en la dirección dirv (y o z)
    bm = bmesh.new()
    r0, r1 = 0.18, 0.8
    pts = [(-2.78, r0), (-3.3, r0), (-3.3, r1), (-3.1, r1)]
    vs = []
    for z_ in (-0.022, 0.022):
        for x, r in pts:
            vs.append(bm.verts.new((x, z_, r) if dirv[1] == 0 else (x, r, z_)))
    if dirv[1] == 0 and dirv[2] < 0:
        for v in vs: v.co.z = -v.co.z
    if dirv[2] == 0 and dirv[1] < 0:
        for v in vs: v.co.y = -v.co.y
    bm.faces.new(vs[0:4][::-1]); bm.faces.new(vs[4:8])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([vs[i], vs[j], vs[j + 4], vs[i + 4]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(mesh_obj('fin', bm), P, 'steel2', 0.012, smooth=False)
for d_ in ((0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)):
    fin(d_, P)
P = piece('rudder', (-3.3, 0, 0))
for s_ in (-1, 1):
    box(0.2, 0.036, 0.6, (-3.4, 0, s_ * 0.5), P, 'steel', 0.012)
P = piece('sternplanes', (-3.3, 0, 0))
for s_ in (-1, 1):
    box(0.2, 0.6, 0.036, (-3.4, s_ * 0.5, 0), P, 'steel', 0.012)
# ================================================================= hélice con su eje
P = piece('prop', (-3.6, 0, 0))
cylx(0.03, -3.6, -1.25, 0, 0, P, 'light', 24, 0.004)       # eje hasta el motor
bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.1, radius2=0.035, depth=0.24, location=(-3.66, 0, 0), rotation=(0, -math.pi / 2, 0))
finish(bpy.context.object, P, 'copper', 0.01)
for k in range(7):
    a = k * TAU / 7
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    b = bpy.context.object; b.scale = (0.15, 0.022, 0.36)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    me = b.data
    for v in me.vertices:   # forma de pala: más ancha en el centro, torcida
        t = (v.co.z + 0.18) / 0.36
        v.co.x *= 0.55 + 0.9 * math.sin(math.pi * min(max(t * 0.9 + 0.08, 0), 1))
        tw = math.radians(42 - 18 * t)
        x, y = v.co.x, v.co.y
        v.co.x = x * math.cos(tw) - y * math.sin(tw); v.co.y = x * math.sin(tw) + y * math.cos(tw)
        v.co.z += 0.26
    b.location = (-3.64, 0, 0)
    b.rotation_euler = (a, 0, 0)
    finish(b, P, 'copper', 0.008, smooth=True)

ALL_OBJS = list(ALL)

# ================================================================= vista explotada
EXPL = {
    'hull_top': Vector((0, 0, 1.75)), 'hull_bot': Vector((0, 0, -1.85)),
    'sail': Vector((0, 0, 2.7)), 'sailplanes': Vector((0, 0, 2.7)), 'masts': Vector((0, 0, 3.0)),
    'tank_f': Vector((0.55, -0.35, 0.75)), 'tank_a': Vector((-0.55, -0.35, 0.75)),
    'sonar': Vector((1.45, 0, 0.1)), 'bowplanes': Vector((0.35, 0, -0.95)),
    'stern': Vector((-1.0, 0, 0.0)), 'rudder': Vector((-1.45, 0, 0)), 'sternplanes': Vector((-1.45, 0, 0)),
    'prop': Vector((-2.0, 0, 0)), 'motor': Vector((-0.35, -0.95, -0.25)),
    'battery': Vector((0.25, -1.0, -0.75)), 'bottles': Vector((0, -0.45, -1.15)),
    'trim': Vector((-0.2, -0.95, -0.55)), 'o2': Vector((-0.3, -0.95, 0.45)),
    'interior': Vector((0, -0.55, 0.05)), 'phull': Vector((0, 0, 0)),
    'valve_f': Vector((0, 0, 0)), 'valve_a': Vector((0, 0, 0)),
}
ORDER = ['hull_top', 'hull_bot', 'sail', 'sailplanes', 'masts', 'sonar', 'tank_f', 'tank_a', 'bowplanes', 'stern',
         'rudder', 'sternplanes', 'prop', 'bottles', 'interior', 'o2', 'motor', 'battery', 'trim']
INNER = {'interior', 'o2', 'motor', 'battery', 'trim'}
# rearme final: instante de encaje (clic) de cada pieza
SNAP = {'interior': 59.05, 'o2': 59.05, 'motor': 59.05, 'battery': 59.05, 'trim': 59.05,
        'bottles': 59.2, 'tank_f': 59.45, 'tank_a': 59.6, 'sonar': 59.85, 'bowplanes': 60.0,
        'prop': 60.15, 'stern': 60.3, 'rudder': 60.3, 'sternplanes': 60.3, 'hull_bot': 60.5,
        'hull_top': 60.65, 'sail': 60.8, 'sailplanes': 60.8, 'masts': 60.9}
SPIN = {n: ((i * 0.37) % 1 - 0.5) for i, n in enumerate(ORDER)}

def explode(name, t):
    if name not in ORDER: return 0.0
    k = ORDER.index(name)
    if t < REGROUP[0]:
        return eo((t - (EXPLODE + 0.05 + k * 0.05)) / 1.9)
    if t < EXPL2[0]:
        return 1 - eio((t - (REGROUP[0] + 0.04 * k)) / (REGROUP[1] - REGROUP[0] - 0.04 * len(ORDER)))
    if t < REARM0:
        if name in INNER: return 0.0
        return 0.85 * eio((t - EXPL2[0] - 0.05 * k) / 2.2)
    s1 = SNAP[name]; s0 = max(REARM0, s1 - 0.75)
    if name in INNER: return 0.0
    if t < s0: return 0.85
    return 0.85 * (1 - eio((t - s0) / (s1 - s0))) if t < s1 else 0.0

def apply_pieces(t):
    SUB.location = (sub_x(t), 0, sub_z(t))
    SUB.rotation_euler = (0, -math.radians(pitch(t)), 0)
    for name, e in PIECES.items():
        if name.startswith('valve'):
            e.rotation_euler = (-math.radians(75) * valve_open(t), 0, 0)
            continue
        a = explode(name, t)
        loc = REST[name] + EXPL[name] * a
        rot = Euler((0, 0, 0))
        if a > 0:
            sp = SPIN.get(name, 0)
            rot = Euler((0.35 * sp * a * math.sin(t * 0.7 + sp * 5), 0.25 * sp * a * math.sin(t * 0.5 + 1),
                         0.6 * sp * a * math.sin(t * 0.45 + sp * 3)))
        if name == 'masts':
            loc = loc + Vector((0, 0, -0.33 * (1 - masts_up(t))))
        if name == 'prop':
            rot = Euler((rot.x + prop_phase(t), rot.y, rot.z))
        if name in ('bowplanes', 'sternplanes', 'sailplanes'):
            rot = Euler((rot.x, rot.y - math.radians(planes(t)) * (1 if name != 'sternplanes' else -1), rot.z))
        if name == 'rudder':
            rot = Euler((rot.x, rot.y, rot.z + math.radians(rudder(t))))
        e.location = loc; e.rotation_euler = rot
    bpy.context.view_layer.update()
    # nivel del agua (horizontal en el mundo)
    lv = fill(t)
    for name in ('tank_f', 'tank_a'):
        c = PIECES[name].matrix_world.translation
        rr = RF if name == 'tank_f' else RA
        zl = c.z - rr + 2 * rr * lv
        CUTTER[name].location = (c.x, c.y, zl - 1.0)
        CUTTER[name].hide_render = True
        WATER[name].hide_render = lv < 0.02
    bpy.context.view_layer.update()

_PH = {}
def prop_phase(t):
    # integral de la velocidad (pasos de 1/24)
    n = int(round(t * FPS))
    if not _PH:
        acc = 0.0
        for i in range(NF + 2):
            _PH[i] = acc; acc += prop_speed(i / FPS) / FPS
    return _PH.get(n, 0.0)

# ================================================================= cámara
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 35; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam_d.clip_start = 0.05; cam_d.clip_end = 200
CAM = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(CAM); sc.camera = CAM
cam_d.dof.use_dof = True

def P_(name, local):
    """punto en coordenadas de una pieza (posición de construcción) -> mundo"""
    e = PIECES[name]
    return e.matrix_world @ (e.matrix_parent_inverse.inverted() @ Vector(local)) if False else \
        e.matrix_world @ (Vector(local) - REST[name])
def S_(local):
    return SUB.matrix_world @ Vector(local)

# claves de cámara: (t, az, el, dist, objetivo)   objetivo = ('S', xyz) local al submarino | ('P', pieza, xyz)
KEYS = [
    (0.0, -90, 3, 13.0, ('S', (0.1, 0, 0.05))),
    (1.7, -86, 5, 12.5, ('S', (0.1, 0, 0.05))),
    (3.4, -78, 8, 12.0, ('S', (0.2, 0, 0.1))),
    (5.8, -68, 11, 12.5, ('S', (0.3, 0, 0.1))),
    (7.6, -60, 12, 13.0, ('S', (0.2, 0, 0.1))),
    (9.2, -36, 16, 20.0, ('S', (0.0, 0, 0.35))),
    (10.4, -42, 13, 17.0, ('S', (0.0, 0, 0.2))),
    (11.6, -60, 9, 9.5, ('S', (0.1, -0.3, 0.0))),
    (12.8, -70, 11, 9.0, ('S', (-0.2, -0.3, 0.0))),
    (14.4, -72, 15, 15.0, ('S', (0.0, -0.3, 0.6))),
    (15.9, -80, 17, 14.5, ('S', (0.0, -0.3, 0.5))),
    (17.4, -112, 10, 13.0, ('S', (-1.2, 0, 0.0))),
    (18.6, -130, 9, 10.5, ('S', (-2.8, 0, 0.0))),
    (19.4, -140, 7, 5.2, ('P', 'prop', (-3.6, 0, 0))),
    (20.7, -100, 10, 5.4, ('P', 'masts', (1.2, 0, 1.35))),
    (22.4, -55, 7, 4.8, ('P', 'sonar', (3.1, 0, 0))),
    (24.0, -66, 9, 13.0, ('S', (0.2, 0, 0.1))),
    (25.6, -78, 11, 12.5, ('S', (0.3, 0, 0.15))),
    (28.0, -86, 6, 12.5, ('S', (0.0, 0, 0.0))),
    (30.4, -94, 2, 13.0, ('S', (0.0, 0, 0.0))),
    (31.8, -100, -4, 10.5, ('S', (0.0, 0, -0.35))),
    (34.0, -94, 1, 12.0, ('S', (0.3, 0, -0.2))),
    (36.4, -80, 8, 13.0, ('S', (0.0, 0, 0.0))),
    (38.5, -62, 13, 12.5, ('S', (0.0, 0, 0.0))),
    (41.5, -48, 10, 11.0, ('S', (0.0, 0, 0.0))),
    (44.3, -38, 8, 9.5, ('S', (0.1, 0, 0.0))),
    (46.4, -34, 10, 10.5, ('S', (0.1, 0, 0.0))),
    (48.2, -58, 14, 15.0, ('S', (1.2, 0, 0.4))),
    (51.5, -70, 15, 16.0, ('S', (1.2, 0, 0.6))),
    (54.0, -82, 12, 10.5, ('S', (0.0, 0, 0.1))),
    (55.4, -92, 10, 3.4, ('P', 'o2', (-0.8, 0.1, 0.0))),
    (57.6, -100, 7, 2.9, ('P', 'o2', (-0.8, 0.1, 0.0))),
    (58.9, -66, 15, 19.0, ('S', (0.0, 0, 0.35))),
    (60.9, -56, 10, 13.0, ('S', (0.2, 0, 0.1))),
    (62.6, -112, 9, 14.0, ('S', (-0.6, 0, 0.1))),
    (65.0, -128, 8, 16.0, ('W', (4.5, 0, 0.0))),
]
def key_vals(k):
    tg = k[4]
    if tg[0] == 'S': p = S_(tg[1])
    elif tg[0] == 'P': p = P_(tg[1], tg[2])
    else: p = Vector(tg[1])
    return [k[1], k[2], k[3], p.x, p.y, p.z]

def cam_params(t):
    ks = KEYS
    for i in range(len(ks) - 1):
        if ks[i][0] <= t <= ks[i + 1][0]: break
    i0 = max(i - 1, 0); i3 = min(i + 2, len(ks) - 1)
    u = (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])
    P0, P1, P2, P3 = (key_vals(ks[j]) for j in (i0, i, i + 1, i3))
    return [0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)
            for a, b, c, d in zip(P0, P1, P2, P3)]

def place_camera(t):
    az, el, dist, tx, ty, tz = cam_params(t)
    az, el = math.radians(az), math.radians(el)
    tgt = Vector((tx, ty, tz))
    pos = tgt + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * dist
    CAM.location = pos
    CAM.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.focus_distance = dist
    cam_d.dof.aperture_fstop = 2.2 if dist < 6 else 5.6
    return az, dist, tgt

# ================================================================= render
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sh = sc.display.shading
sc.display.render_aa = os.environ.get('AA', '5')

def setup_A(t):
    sc.render.resolution_percentage = 100
    sh.light = 'STUDIO'
    try: sh.studio_light = 'Default'
    except Exception: pass
    sh.color_type = 'MATERIAL'
    sh.show_specular_highlight = True
    sh.show_shadows = True; sh.shadow_intensity = 0.5
    sc.display.light_direction = (0.4, -0.45, 0.8)
    sc.display.shadow_shift = 0.05
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor = 0.6; sh.curvature_valley_factor = 0.6
    sh.show_object_outline = False
    cam_d.dof.use_dof = True
    g = bottles_glow(t)
    MATS['bottle'].diffuse_color = tuple(a * (1 - g) + b * g for a, b in zip(hexcol('#7E8A96'), hexcol('#FFD02A')))
    rg = rings_glow(t)
    MATS['light'].diffuse_color = hexcol('#A9B2BC')
    for o in RINGS:
        pass
    so = sonar_on(t)
    MATS['sonar'].diffuse_color = tuple(a * (1 - so) + b * so for a, b in zip(hexcol('#22324A'), hexcol('#2B7F99')))
    sc.view_layers[0].use_pass_z = True
    sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth = '16'
    sc.render.image_settings.exr_codec = 'ZIP'
    for o in ALL_OBJS:
        o.hide_render = False
    for n in ('tank_f', 'tank_a'):
        WATER[n].hide_render = fill(t) < 0.02

def setup_B(t):
    sc.render.resolution_percentage = 50
    sh.light = 'FLAT'; sh.color_type = 'OBJECT'
    sh.show_specular_highlight = False; sh.show_shadows = False; sh.show_cavity = False
    cam_d.dof.use_dof = False
    for o in ALL_OBJS:
        o.color = (0, 0, 0, 1)
    for o in TAG['outer']:
        o.hide_render = True
    # piezas destacadas -> máscara azul pura
    for tag, objs in TAG.items():
        a = hl_amount(t, tag)
        if a > 0.01:
            for o in objs: o.color = (0, 0, 1, 1)
    # lo que brilla
    for o in TAG['water']:
        o.color = (0.02, 0.55, 0.75, 1)
    g = bottles_glow(t)
    if g > 0.01:
        for o in BOTTLES: o.color = (1.0 * g, 0.78 * g, 0.12 * g, 1)
    rg = rings_glow(t)
    if rg > 0.01:
        for o in RINGS: o.color = (1.0 * rg, 0.8 * rg, 0.12 * rg, 1)
    so = sonar_on(t)
    if so > 0.01:
        SONAR.color = (0.05 * so, 0.75 * so, 0.95 * so, 1)
        for o in TAG['sonar_rings']: o.color = (0.1 * so, 0.9 * so, 1.0 * so, 1)
    for o in TAG['screens']:
        o.color = (0.02, 0.22, 0.26, 1)
    sc.view_layers[0].use_pass_z = False
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.color_mode = 'RGB'

def proj(p):
    v = world_to_camera_view(sc, CAM, Vector(p))
    return [round(v.x, 5), round(1 - v.y, 5), round(v.z, 4)]

ANCH = {
    'sub': ('S', (0, 0, 0)), 'nose': ('S', (3.5, 0, 0)), 'tail': ('S', (-3.5, 0, 0)),
    'top': ('S', (0, 0, 0.62)), 'bot': ('S', (0, 0, -0.62)), 'mid_y': ('S', (0, -0.62, 0)),
    'phull': ('P', 'phull', (0.6, -0.3, 0.3)), 'interior': ('P', 'interior', (-0.15, 0.2, 0.1)),
    'tank_f': ('P', 'tank_f', (2.53, -0.2, 0.25)), 'tank_a': ('P', 'tank_a', (-2.34, -0.2, 0.25)),
    'vent_f': ('P', 'tank_f', (2.53, 0, 0.74)), 'vent_a': ('P', 'tank_a', (-2.34, 0, 0.74)),
    'open_f': ('P', 'tank_f', (2.53, 0, -0.62)), 'open_a': ('P', 'tank_a', (-2.34, 0, -0.62)),
    'tc_f': ('P', 'tank_f', (2.53, 0, 0.0)), 'tc_a': ('P', 'tank_a', (-2.34, 0, 0.0)),
    'trim': ('P', 'trim', (-0.55, -0.13, -0.3)),
    'bottles': ('P', 'bottles', (0.0, -0.4, -0.38)),
    'bowplanes': ('P', 'bowplanes', (2.2, -0.85, -0.05)), 'stern': ('P', 'stern', (-3.1, 0, 0.6)),
    'sailplanes': ('P', 'sailplanes', (1.37, -0.45, 1.0)),
    'prop': ('P', 'prop', (-3.66, 0, 0.25)), 'motor': ('P', 'motor', (-1.55, -0.1, 0.12)),
    'battery': ('P', 'battery', (1.1, -0.15, -0.28)),
    'masts': ('P', 'masts', (1.07, 0, 1.64)), 'sail': ('P', 'sail', (1.2, 0, 1.1)),
    'sonar': ('P', 'sonar', (3.1, 0, 0)), 'sonar_e': ('P', 'sonar', (3.1, 0, 0.27)),
    'o2': ('P', 'o2', (-0.82, 0.0, 0.1)), 'o2_in': ('P', 'o2', (-1.15, 0.2, -0.17)), 'o2_out': ('P', 'o2', (-0.3, 0.2, 0.36)),
    'o2_cell': ('P', 'o2', (-0.66, 0.04, 0.1)),
    'floor': ('W', (0, 0, -3.2)),
}
PIPE_PTS = {'f': PIPE_F, 'a': PIPE_A}
for i in range(-6, 7):
    ANCH[f'ring{i + 6}'] = ('S', (i * 0.5, 0, 0))

def anch(a):
    if a[0] == 'S': return S_(a[1])
    if a[0] == 'P': return P_(a[1], a[2])
    return Vector(a[1])

def frame_info(f, t, az, dist, tgt):
    info = {'f': f, 'az': az, 'dist': dist, 'center': proj(tgt)}
    for k, a in ANCH.items():
        info[k] = proj(anch(a))
    for k, pts in PIPE_PTS.items():
        info['pipe_' + k] = [proj(P_('bottles', p)) for p in pts] + [proj(P_('tank_' + k, (XF if k == 'f' else XA, 0, -0.3)))]
    # escala: píxeles por unidad cerca del submarino
    c = S_((0, 0, 0)); v = proj(c); v2 = proj(c + CAM.matrix_world.to_3x3() @ Vector((1, 0, 0)))
    info['ppu'] = abs(v2[0] - v[0]) * 1080
    # piso para el reflejo
    info['floor_c'] = proj((tgt.x, tgt.y, -3.2))
    return info

def render_frame(f, json_infos):
    t = f / FPS
    t0 = time.time()
    apply_pieces(t)
    az, dist, tgt = place_camera(t)
    setup_A(t)
    sc.render.filepath = f'{D}/frames_a/a_{f:04d}.exr'
    bpy.ops.render.render(write_still=True)
    ta = time.time() - t0
    setup_B(t)
    sc.render.filepath = f'{D}/frames_b/b_{f:04d}.png'
    bpy.ops.render.render(write_still=True)
    json_infos[str(f)] = frame_info(f, t, az, dist, tgt)
    print(f'FRAME {f} A={ta:.2f}s total={time.time() - t0:.2f}s', flush=True)
    return ta, time.time() - t0

if __name__ == '__main__':
    argv = sys.argv[1:]
    if argv[0] == 'test':
        frames = [int(x) for x in argv[1].split(',')]
        jpath = f'{D}/work/cam_test.json'
    else:
        frames = range(int(argv[0]), int(argv[1]))
        jpath = f'{D}/work/cam_{argv[0]}_{argv[1]}.json'
    infos = {}
    if os.path.exists(jpath): infos = json.load(open(jpath))
    times = []
    for i, f in enumerate(frames):
        times.append((f,) + render_frame(f, infos))
        if i % 10 == 0 or i == len(frames) - 1:
            json.dump(infos, open(jpath, 'w'))
    json.dump(times, open(f'{D}/work/times_{frames[0]}.json', 'w'))
