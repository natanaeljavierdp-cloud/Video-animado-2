# Escena 3D tipo maqueta - "La Ciencia del Remedio" - miel con limón
import bpy, bmesh, math, sys, time, os
from mathutils import Vector, Euler, Matrix

W = os.path.dirname(os.path.abspath(__file__))
FPS = 24
TOTAL = 90.75
FONT = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-Black.otf')
FONT_SYM = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')

# ---------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def smoother(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def ramp(t, t0, t1): return smoother((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)
def back(t):
    t = clamp(t); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
def pop(t, t0, d=0.4):
    if t < t0: return 0.0
    return back((t - t0) / d)
def popout(t, t0, t1, d=0.4, dout=0.3):
    if t < t0 or t > t1 + dout: return 0.0
    return pop(t, t0, d) * (1 - smooth((t - t1) / dout))
def bounce(x):
    x = clamp(x); n1, d1 = 7.5625, 2.75
    if x < 1 / d1: return n1 * x * x
    if x < 2 / d1: x -= 1.5 / d1; return n1 * x * x + .75
    if x < 2.5 / d1: x -= 2.25 / d1; return n1 * x * x + .9375
    x -= 2.625 / d1; return n1 * x * x + .984375
def drop(t, t0, h, d=0.75):
    """altura extra mientras cae con rebote"""
    if t < t0: return h
    return h * (1 - bounce((t - t0) / d))
def hexc(h, a=1.0):
    h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)

MATS = {}
def mat(h, a=1.0):
    key = (h, a)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(f'm{h}{a}')
    m.diffuse_color = hexc(h, a)
    m.roughness = 0.85
    m.metallic = 0.0
    if a < 1:
        m.blend_method = 'BLEND'
    MATS[key] = m
    return m

GREEN, DGREEN, TURQ, HONEY, LEMON, RED = '#3fa34d', '#1f4d3a', '#7fd3c4', '#f2b134', '#f5d33b', '#e5482f'
WHITE, BLACK, CREAM, SKIN, WOOD = '#ffffff', '#111111', '#fbfaf3', '#f3c9a4', '#e9dcc3'

def link(o, parent=None):
    if o.name not in bpy.context.scene.collection.objects:
        try: bpy.context.scene.collection.objects.link(o)
        except RuntimeError: pass
    if parent is not None: o.parent = parent
    return o

def setmat(o, h, a=1.0):
    o.data.materials.clear(); o.data.materials.append(mat(h, a)); return o

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); link(e, parent); e.location = loc; return e

def bevel(o, w=0.04, seg=3):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'
    return o

def smooth_shade(o):
    for p in o.data.polygons: p.use_smooth = True
    return o

def box(name, size, loc=(0, 0, 0), col=WHITE, parent=None, bev=0.05, a=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bev: bevel(o, min(bev, min(size) * 0.45))
    setmat(o, col, a); o.location = loc
    if parent: o.parent = parent
    return o

def cyl(name, r, h, loc=(0, 0, 0), col=WHITE, parent=None, bev=0.04, verts=40, a=1.0, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=(0, 0, 0))
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name
    if bev: bevel(o, min(bev, h * 0.45, r * 0.45))
    smooth_shade(o)
    setmat(o, col, a); o.location = loc
    if parent: o.parent = parent
    return o

def sph(name, r, loc=(0, 0, 0), col=WHITE, parent=None, scale=(1, 1, 1), seg=24, a=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name; o.scale = scale
    smooth_shade(o); setmat(o, col, a); o.location = loc
    if parent: o.parent = parent
    return o

def torus(name, R, r, loc=(0, 0, 0), col=WHITE, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=40, minor_segments=12)
    o = bpy.context.active_object; o.name = name; smooth_shade(o); setmat(o, col)
    o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o

def text(name, body, size, col=WHITE, parent=None, loc=(0, 0, 0), extrude=0.03, border=0.035,
         bcol=BLACK, align='CENTER', font=None, rot=(0, 0, 0)):
    """texto 3D con borde negro (copia engrosada detrás)"""
    root = empty(name, loc, parent); root.rotation_euler = rot
    objs = []
    for i, (c, off, z) in enumerate([(col, 0.0, 0.0)] + ([(bcol, border, -0.012)] if border else [])):
        cu = bpy.data.curves.new(name + f'_c{i}', 'FONT')
        cu.body = body; cu.font = font or FONT; cu.size = size
        cu.align_x = align; cu.align_y = 'CENTER'
        cu.extrude = extrude if i == 0 else extrude * 0.6
        cu.offset = off * size
        cu.bevel_depth = 0.0
        cu.resolution_u = 4
        cu.space_character = 1.06
        o = bpy.data.objects.new(name + f'_t{i}', cu); link(o, root)
        o.location = (0, 0, z * size * 3)
        o.data.materials.append(mat(c))
        objs.append(o)
    root['txt'] = [o.name for o in objs]
    return root

def set_text(root, body):
    for n in root['txt']:
        bpy.data.objects[n].data.body = body

def descendants(o):
    out = []
    for c in o.children: out.append(c); out += descendants(c)
    return out

VIS = {}
def show(o, s, axis=None):
    """escala uniforme + ocultar si ~0"""
    base = o.get('base_scale', None)
    if base is None:
        o['base_scale'] = list(o.scale); base = o['base_scale']
    s = max(s, 0.0)
    if axis is None:
        o.scale = (base[0] * s, base[1] * s, base[2] * s)
    else:
        sc = list(base); sc[axis] = base[axis] * s; o.scale = sc
    hid = s < 0.002
    if VIS.get(o.name) != hid:
        VIS[o.name] = hid
        o.hide_render = hid
        for d in descendants(o): d.hide_render = hid

# ---------------------------------------------------------------- escena base
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 15
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.display.render_aa = '8'
sh = sc.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'paint.sl'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.35
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.6
sh.cavity_valley_factor = 0.8
sh.curvature_ridge_factor = 0.5
sh.curvature_valley_factor = 0.5
sh.show_object_outline = True
sh.object_outline_color = (0, 0, 0)
sh.show_specular_highlight = False
sc.display.light_direction = (0.2, 0.6, 0.77)
sc.display.shadow_shift = 0.05
sc.display.shadow_focus = 0.6

# cámara
camdata = bpy.data.cameras.new('cam'); camdata.lens = 40; camdata.sensor_fit = 'VERTICAL'; camdata.sensor_height = 36
camdata.clip_start = 0.1; camdata.clip_end = 200
cam = bpy.data.objects.new('cam', camdata); link(cam); sc.camera = cam
HUD = empty('hud', parent=cam)

def px(pxx, pyy, d):
    H = d * 36 / camdata.lens
    return ((pxx - 540) / 1920 * H, -(pyy - 960) / 1920 * H, -d)
def ppu(d):  # pixeles por unidad a profundidad d
    return 1920 / (d * 36 / camdata.lens)

# ---------------------------------------------------------------- mesa y decoración
TABLE_X0, TABLE_X1 = -8, 37
tab = box('mesa', (TABLE_X1 - TABLE_X0, 6.0, 0.5), ((TABLE_X0 + TABLE_X1) / 2, 0.6, -0.25), '#fff8ea', bev=0.15)
box('mesa_borde', (TABLE_X1 - TABLE_X0, 0.25, 0.18), ((TABLE_X0 + TABLE_X1) / 2, -2.3, -0.42), GREEN, bev=0.06)
for xx in range(TABLE_X0 + 1, TABLE_X1, 9):
    for yy in (-2.0, 3.2):
        cyl('pata', 0.18, 4, (xx, yy, -2.5), DGREEN, bev=0.05, verts=16)

def flask(x, y, h=1.0, liq=TURQ, parent=None):
    g = empty('frasco', (x, y, 0), parent)
    cyl('fr_base', 0.42 * h, 0.75 * h, (0, 0, 0.375 * h), '#d8f1ec', g, bev=0.12, a=0.45, r2=0.18 * h)
    cyl('fr_liq', 0.36 * h, 0.4 * h, (0, 0, 0.2 * h), liq, g, bev=0.08, a=1.0, r2=0.25 * h)
    cyl('fr_cuello', 0.13 * h, 0.55 * h, (0, 0, 1.0 * h), '#d8f1ec', g, bev=0.03, a=0.45)
    cyl('fr_labio', 0.17 * h, 0.06 * h, (0, 0, 1.28 * h), DGREEN, g, bev=0.02)
    return g

def tube_rack(x, y):
    g = empty('gradilla', (x, y, 0))
    box('gr_base', (1.4, 0.4, 0.12), (0, 0, 0.06), DGREEN, g, bev=0.04)
    box('gr_top', (1.4, 0.4, 0.08), (0, 0, 0.55), GREEN, g, bev=0.03)
    for i, c in enumerate((TURQ, HONEY, LEMON, GREEN)):
        cyl('tubo', 0.09, 0.9, (-0.48 + i * 0.32, 0, 0.55), '#d8f1ec', g, bev=0.03, verts=16, a=0.5)
        cyl('tubo_l', 0.075, 0.45, (-0.48 + i * 0.32, 0, 0.33), c, g, bev=0.03, verts=16)
    return g

def leaf(loc, rot, s=1.0, col=GREEN, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=16, ring_count=8)
    o = bpy.context.active_object; o.name = 'hoja'
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        v.co.x *= 1.0; v.co.y *= 0.45 * (1 - 0.6 * abs(v.co.x) * 2) if abs(v.co.x) < 0.5 else 0.0; v.co.z *= 0.06
    bm.to_mesh(o.data); bm.free()
    smooth_shade(o); setmat(o, col)
    o.scale = (s, s, s); o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    return o

def sprig(x, y, s=1.0):
    g = empty('ramita', (x, y, 0))
    cyl('tallo', 0.03, 1.0 * s, (0, 0, 0.5 * s), DGREEN, g, bev=0, verts=8)
    for i in range(4):
        z = (0.35 + i * 0.2) * s; side = 1 if i % 2 else -1
        leaf((side * 0.25 * s, 0, z), (0, side * -0.6, 0), 0.55 * s, GREEN if i % 2 else '#5bbf68', g)
    return g

# decoración trasera a lo largo de la mesa
deco_spots = [(-6.5, 'f'), (-1.8, 's'), (2.0, 'r'), (5.6, 'f'), (10.0, 's'), (14.0, 'f'), (18.3, 'r'),
              (22.0, 's'), (26.0, 'f'), (30.0, 's'), (35.5, 'f')]
for i, (x, k) in enumerate(deco_spots):
    if k == 'f':
        flask(x, 2.6, 1.0 + 0.2 * (i % 2), [TURQ, LEMON, HONEY][i % 3])
        flask(x + 0.8, 2.9, 0.7, GREEN)
    elif k == 's':
        sprig(x, 2.7, 1.2)
        leaf((x + 0.6, 2.2, 0.03), (0, 0, 0.6), 0.7)
    else:
        tube_rack(x, 2.7)

# ---------------------------------------------------------------- objetos reutilizables
def honey_jar(name, parent=None, s=1.0, loc=(0, 0, 0)):
    g = empty(name, loc, parent); g.scale = (s, s, s)
    cyl(name + '_cuerpo', 0.55, 1.0, (0, 0, 0.5), HONEY, g, bev=0.18)
    cyl(name + '_cuello', 0.42, 0.14, (0, 0, 1.05), '#e9a020', g, bev=0.04)
    cyl(name + '_tapa', 0.5, 0.26, (0, 0, 1.2), GREEN, g, bev=0.08)
    cyl(name + '_tela', 0.62, 0.05, (0, 0, 1.1), '#fbfaf3', g, bev=0.02, verts=10)
    box(name + '_etq', (0.62, 0.05, 0.42), (0, -0.53, 0.5), CREAM, g, bev=0.04)
    text(name + '_tx', 'MIEL', 0.17, DGREEN, g, (0, -0.565, 0.48), extrude=0.01, border=0, rot=(math.pi / 2, 0, 0))
    return g

def lemon(name, parent=None, s=1.0, loc=(0, 0, 0)):
    g = empty(name, loc, parent); g.scale = (s, s, s)
    b = sph(name + '_c', 0.5, (0, 0, 0), LEMON, g, scale=(1.25, 0.95, 0.95), seg=32)
    for sx in (-1, 1):
        cyl(name + '_p', 0.1, 0.16, (sx * 0.66, 0, 0), LEMON, g, bev=0.05, verts=16, r2=0.04).rotation_euler = (0, sx * math.pi / 2, 0)
    leaf((-0.45, 0.05, 0.42), (0.2, -0.5, 0.3), 0.55, GREEN, g)
    return g

def mug(name, parent=None, loc=(0, 0, 0), col=TURQ):
    g = empty(name, loc, parent)
    cyl(name + '_c', 0.45, 0.85, (0, 0, 0.425), col, g, bev=0.1)
    cyl(name + '_te', 0.4, 0.04, (0, 0, 0.8), '#c98a2a', g, bev=0.0)
    torus(name + '_asa', 0.24, 0.07, (0.48, 0, 0.45), col, g, rot=(math.pi / 2, 0, 0))
    return g

def syrup(name, parent=None, loc=(0, 0, 0)):
    g = empty(name, loc, parent)
    cyl(name + '_c', 0.36, 1.0, (0, 0, 0.5), '#c0682b', g, bev=0.12)
    cyl(name + '_cu', 0.2, 0.25, (0, 0, 1.08), '#c0682b', g, bev=0.05, r2=0.14)
    cyl(name + '_t', 0.17, 0.22, (0, 0, 1.28), DGREEN, g, bev=0.05)
    box(name + '_e', (0.5, 0.05, 0.4), (0, -0.35, 0.5), WHITE, g, bev=0.03)
    box(name + '_cr1', (0.22, 0.02, 0.07), (0, -0.39, 0.5), GREEN, g, bev=0.01)
    box(name + '_cr2', (0.07, 0.02, 0.22), (0, -0.39, 0.5), GREEN, g, bev=0.01)
    return g

def ginger(name, parent=None, loc=(0, 0, 0)):
    g = empty(name, loc, parent)
    for (x, z, r, sx) in [(0, 0.3, 0.32, 1.5), (0.45, 0.45, 0.22, 1.2), (-0.4, 0.4, 0.2, 1.1), (0.2, 0.6, 0.17, 1.0), (-0.15, 0.62, 0.15, 1.0)]:
        sph(name + '_n', r, (x, 0, z), '#d9b27c', g, scale=(sx, 0.9, 0.9), seg=16)
    return g

# ---------------------------------------------------------------- estaciones
# E0 intro (x=0)
E0 = 0.0
jar0 = honey_jar('jar0', loc=(E0 - 0.75, 0, 0), s=1.0)
lem0 = lemon('lem0', loc=(E0 + 0.85, -0.3, 0.45), s=1.0)
# E1 abuela (x=-4.5)
E1 = -4.5
gma = empty('abuela', (E1, 0, 0))
cyl('ab_falda', 0.75, 1.3, (0, 0, 0.65), TURQ, gma, bev=0.1, r2=0.42)
cyl('ab_torso', 0.42, 0.45, (0, 0, 1.45), '#f7f1e3', gma, bev=0.12, r2=0.36)
box('ab_delantal', (0.6, 0.06, 0.8), (0, -0.62, 0.7), WHITE, gma, bev=0.04).rotation_euler = (-0.2, 0, 0)
sph('ab_cabeza', 0.42, (0, 0, 2.0), SKIN, gma, seg=24)
sph('ab_pelo', 0.44, (0, 0.08, 2.12), '#e8e8e8', gma, scale=(1, 1, 0.8), seg=24)
sph('ab_mono', 0.2, (0, 0.2, 2.5), '#e8e8e8', gma, seg=16)
for sx in (-1, 1):
    sph('ab_ojo', 0.045, (sx * 0.15, -0.39, 2.02), BLACK, gma, seg=10)
    torus('ab_lente', 0.11, 0.022, (sx * 0.15, -0.4, 2.02), DGREEN, gma, rot=(math.pi / 2, 0, 0))
    sph('ab_mejilla', 0.07, (sx * 0.24, -0.33, 1.9), '#f29b8f', gma, scale=(1, 0.5, 0.7), seg=10)
    arm = cyl('ab_brazo', 0.1, 0.75, (sx * 0.5, -0.05, 1.3), '#f7f1e3', gma, bev=0.05, verts=16)
    arm.rotation_euler = (0, sx * 0.5, 0)
    sph('ab_mano', 0.11, (sx * 0.66, -0.05, 0.98), SKIN, gma, seg=12)
box('ab_boca', (0.14, 0.03, 0.035), (0, -0.41, 1.84), '#8a3a2a', gma, bev=0.012)
bub = empty('globo', (E1 + 0.55, -0.3, 3.15))
box('gl_fondo', (2.6, 0.12, 0.85), (0, 0, 0), WHITE, bub, bev=0.2)
cyl('gl_cola', 0.18, 0.5, (-0.45, 0, -0.5), WHITE, bub, bev=0.03, verts=12, r2=0.02).rotation_euler = (0, 0.6, 0)
bub_t = text('gl_tx', '¡Miel con limón!', 0.36, GREEN, bub, (0, -0.1, 0.0), extrude=0.02, border=0.03,
             rot=(math.pi / 2, 0, 0))

# E2 estudio (x=4.5): pantalla flotante + carpeta + fichas
E2 = 4.5
screen = empty('pantalla', (E2, 0.9, 2.75))
box('pn_marco', (3.3, 0.16, 2.05), (0, 0, 0), DGREEN, screen, bev=0.12)
box('pn_vidrio', (3.0, 0.05, 1.78), (0, -0.07, 0), '#2a6b52', screen, bev=0.06)
box('pn_luz', (0.14, 0.03, 0.14), (1.35, -0.1, 0.78), TURQ, screen, bev=0.03)
scr_t1 = text('pn_t1', 'COCHRANE', 0.42, WHITE, screen, (0, -0.12, 0.5), rot=(math.pi / 2, 0, 0))
scr_t2 = text('pn_t2', '6 ESTUDIOS', 0.36, TURQ, screen, (0, -0.12, -0.05), rot=(math.pi / 2, 0, 0))
scr_t3 = text('pn_t3', '0 NIÑOS', 0.40, LEMON, screen, (0, -0.12, -0.58), rot=(math.pi / 2, 0, 0))
for sx in (-1, 1):
    cyl('pn_ant', 0.03, 0.6, (sx * 1.2, 0, -1.25), DGREEN, screen, bev=0, verts=8)
folder = empty('carpeta', (E2, -0.6, 0.0))
box('cp_atras', (2.0, 1.4, 0.06), (0, 0, 0.03), GREEN, folder, bev=0.03)
box('cp_pest', (0.7, 0.2, 0.06), (-0.55, 0.75, 0.03), GREEN, folder, bev=0.03)
fl_hinge = empty('cp_bisagra', (0, 0.7, 0.07), folder)
box('cp_frente', (2.0, 1.4, 0.06), (0, -0.7, 0.0), '#5bbf68', fl_hinge, bev=0.03)
text('cp_tx', 'ESTUDIOS', 0.2, WHITE, fl_hinge, (0, -0.7, 0.04), extrude=0.01, border=0.03)
cards = []
for i in range(6):
    c = empty(f'ficha{i}', (0, 0, 0), folder)
    box(f'fc{i}', (0.55, 0.04, 0.75), (0, 0, 0), WHITE, c, bev=0.03)
    box(f'fch{i}', (0.55, 0.05, 0.16), (0, -0.003, 0.28), [TURQ, GREEN, HONEY][i % 3], c, bev=0.02)
    for k in range(3):
        box(f'fcl{i}{k}', (0.38 - 0.06 * k, 0.05, 0.04), (-0.02, -0.006, 0.08 - k * 0.13), '#9fb8ad', c, bev=0.01)
    text(f'fcn{i}', str(i + 1), 0.16, DGREEN, c, (0.17, -0.03, -0.26), extrude=0.01, border=0, rot=(math.pi / 2, 0, 0))
    cards.append(c)

# E3 resultados (x=9.5): barras + luna
E3 = 9.5
bars = {}
for key, x, col, hgt, lbl in [('nada', -1.3, '#a9c9bd', 1.0, 'Nada'), ('miel', 0.0, HONEY, 2.1, 'Miel'),
                              ('jarabe', 1.3, '#c0682b', 2.0, 'Jarabe')]:
    base = empty('bar_' + key, (E3 + x, -0.2, 0.0))
    b = box('barra_' + key, (0.85, 0.85, 1.0), (0, 0, 0.5), col, base, bev=0.12)
    lb = text('lbl_' + key, lbl, 0.34, WHITE, None, (E3 + x, -0.3, 0.22), rot=(math.pi / 2, 0, 0))
    bars[key] = (base, b, lb, hgt)
moon = empty('luna', (E3 + 1.1, 0.0, 1.6))
bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=0.3, vertices=48, rotation=(math.pi / 2, 0, 0))
mo = bpy.context.active_object; mo.name = 'luna_c'; setmat(mo, LEMON); bpy.ops.object.transform_apply(rotation=True)
bpy.ops.mesh.primitive_cylinder_add(radius=0.62, depth=1.0, vertices=48, location=(0.38, 0, 0.22), rotation=(math.pi / 2, 0, 0))
cut = bpy.context.active_object
bo = mo.modifiers.new('cut', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
bpy.context.view_layer.objects.active = mo; bpy.ops.object.modifier_apply(modifier='cut')
bpy.data.objects.remove(cut, do_unlink=True)
bevel(mo, 0.06, 3)
mo.parent = moon; mo.rotation_euler = (0, 0, 0)
for i, (x, z, s) in enumerate([(0.45, 0.85, 0.22), (0.7, 1.15, 0.17), (0.9, 1.4, 0.13)]):
    text(f'zz{i}', 'z', s * 1.6, WHITE, moon, (x, 0, z), rot=(math.pi / 2, 0, 0))
stars = []
for i, (x, z) in enumerate([(0.95, -0.2), (0.15, 1.1), (-0.5, 1.0)]):
    s_ = sph(f'estrella{i}', 0.09, (x, 0, z), LEMON, moon, seg=10); stars.append(s_)

# E4 garganta (x=14.5)
E4 = 14.5
thr = empty('garganta', (E4, 0.3, 0.0))
def half_tube(name, r_out, r_in, h, col, parent, z0=0.0, flare=0.0):
    bm = bmesh.new()
    n = 28
    rings = []
    for k in range(9):
        z = z0 + h * k / 8
        f = 1 + flare * max(0, (k - 5) / 3) ** 2
        ring_o = []; ring_i = []
        for j in range(n + 1):
            a = math.pi * j / n
            ring_o.append(bm.verts.new((math.cos(a) * r_out * f, math.sin(a) * r_out * f, z)))
            ring_i.append(bm.verts.new((math.cos(a) * r_in * f, math.sin(a) * r_in * f, z)))
        rings.append((ring_o, ring_i))
    for k in range(8):
        (o0, i0), (o1, i1) = rings[k], rings[k + 1]
        for j in range(n):
            bm.faces.new((o0[j], o0[j + 1], o1[j + 1], o1[j]))
            bm.faces.new((i0[j], i1[j], i1[j + 1], i0[j + 1]))
    for k in range(8):  # caras de corte (sección)
        (o0, i0), (o1, i1) = rings[k], rings[k + 1]
        for j in (0, n):
            bm.faces.new((o0[j], i0[j], i1[j], o1[j]))
    for k in (0, 8):
        o_, i_ = rings[k]
        for j in range(n):
            bm.faces.new((o_[j], o_[j + 1], i_[j + 1], i_[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); link(o, parent); smooth_shade(o)
    o.data.materials.append(mat(col))
    return o
half_tube('gar_pared', 1.15, 0.78, 3.0, '#f4b6a6', thr, 0.0, flare=0.35)
# cara de corte destacada (sección) un poco más oscura
half_tube('gar_interior', 0.79, 0.74, 3.0, '#e98f7f', thr, 0.0, flare=0.35)
box('gar_base', (2.8, 1.6, 0.14), (0, 0.4, 0.07), DGREEN, thr, bev=0.05)
honey_coat_root = empty('capa_root', (0, 0, 3.0), thr)  # ancla arriba: crece hacia abajo
hc = half_tube('capa_miel', 0.745, 0.62, 3.0, HONEY, honey_coat_root, -3.0, flare=0.35)
hc.location = (0, 0, 0)
germs = []
for i in range(5):
    g = empty(f'germen{i}', (0, 0, 0), thr)
    sph(f'gm_c{i}', 0.2, (0, 0, 0), '#6fbf73' if i % 2 else '#4f9f8a', g, seg=16)
    for k in range(8):
        a = k * math.pi / 4
        o = cyl(f'gm_p{i}{k}', 0.045, 0.14, (math.cos(a) * 0.22, 0, math.sin(a) * 0.22), DGREEN, g, bev=0, verts=8)
        o.rotation_euler = (0, -a + math.pi / 2, 0)
    for sx in (-1, 1):
        sph(f'gm_o{i}', 0.055, (sx * 0.07, -0.18, 0.05), WHITE, g, seg=10)
        sph(f'gm_pu{i}', 0.028, (sx * 0.07, -0.225, 0.04), BLACK, g, seg=8)
    germs.append(g)

# E5 limón (x=19.5)
E5 = 19.5
ped = cyl('pedestal', 0.9, 0.35, (E5, 0, 0.175), GREEN, bev=0.08)
lem5 = lemon('lem5', loc=(E5, 0, 1.25), s=1.7)
mug5 = mug('taza5', loc=(E5 + 1.9, 0.2, 0), col=TURQ)
steam = []
for i in range(3):
    s_ = torus(f'vapor{i}', 0.12, 0.035, (E5 + 1.9 + (i - 1) * 0.18, 0.2, 1.1), WHITE, rot=(math.pi / 2, 0, 0))
    steam.append(s_)
baby_bottle = None

# E6 tarjeta roja (HUD) - se crea más abajo
# E7 portapapeles (x=24.5)
E7 = 24.5
clip = empty('portapapeles', (E7, 0.3, 0.0))
clip.rotation_euler = (math.radians(-12), 0, 0)
box('pp_tabla', (2.7, 0.12, 3.5), (0, 0, 1.75), '#2f7a4a', clip, bev=0.12)
box('pp_hoja', (2.4, 0.05, 3.1), (0, -0.07, 1.65), WHITE, clip, bev=0.03)
box('pp_clip', (1.1, 0.2, 0.32), (0, -0.08, 3.4), '#9aa7a2', clip, bev=0.08)
torus('pp_aro', 0.18, 0.04, (0, -0.08, 3.62), '#9aa7a2', clip, rot=(math.pi / 2, 0, 0))
text('pp_tit', 'CUÁNDO IR AL MÉDICO', 0.21, DGREEN, clip, (0, -0.11, 2.85), extrude=0.01, border=0, rot=(math.pi / 2, 0, 0))
checks = []
items = ['Tos más de', 'Fiebre alta', 'Te cuesta']
items2 = ['3 semanas', '', 'respirar']
for i in range(3):
    z = 2.3 - i * 0.78
    box(f'pp_cb{i}', (0.36, 0.04, 0.36), (-0.88, -0.1, z), WHITE, clip, bev=0.03)
    box(f'pp_cbb{i}', (0.42, 0.03, 0.42), (-0.88, -0.09, z), DGREEN, clip, bev=0.03)
    if items2[i]:
        text(f'pp_i{i}', items[i], 0.3, BLACK, clip, (-0.55, -0.11, z + 0.17), extrude=0.01, border=0, align='LEFT', rot=(math.pi / 2, 0, 0))
        text(f'pp_j{i}', items2[i], 0.3, BLACK, clip, (-0.55, -0.11, z - 0.2), extrude=0.01, border=0, align='LEFT', rot=(math.pi / 2, 0, 0))
    else:
        text(f'pp_i{i}', items[i], 0.3, BLACK, clip, (-0.55, -0.11, z), extrude=0.01, border=0, align='LEFT', rot=(math.pi / 2, 0, 0))
    ck = empty(f'check{i}', (-0.88, -0.16, z), clip)
    text(f'ck_t{i}', '✓', 0.62, GREEN, ck, (0.05, 0, 0.05), extrude=0.05, border=0.03, rot=(math.pi / 2, 0, 0))
    checks.append(ck)
steth = empty('cruz', (E7 + 1.15, -1.1, 0))
box('cz_v', (0.25, 0.25, 0.8), (0, 0, 0.4), RED, steth, bev=0.06)
box('cz_h', (0.8, 0.25, 0.25), (0, 0, 0.45), RED, steth, bev=0.06)

# E8 sello (x=29.5)
E8 = 29.5
paper = box('papel', (4.0, 2.7, 0.04), (E8, -0.2, 0.02), WHITE, bev=0.015)
for k in range(4):
    box(f'pl{k}', (2.4 - 0.3 * (k % 2), 0.12, 0.012), (E8 - 0.1, 0.75 - k * 0.0 - 0.0, 0.05), '#dde6e1', bev=0).location = (E8 - 0.1, 0.55 + 0.25 * k, 0.045)
mark = empty('marca', (E8, -0.45, 0.045))
box('mk_marco', (3.5, 1.15, 0.012), (0, 0, 0), GREEN, mark, bev=0)
box('mk_in', (3.3, 0.95, 0.014), (0, 0, 0.001), WHITE, mark, bev=0)
text('mk_tx', 'VERDAD A MEDIAS', 0.42, GREEN, mark, (0, 0, 0.02), extrude=0.01, border=0)
stamp = empty('sello', (E8, -0.45, 0))
box('st_base', (3.6, 1.25, 0.22), (0, 0, 0.11), DGREEN, stamp, bev=0.06)
box('st_goma', (3.5, 1.15, 0.06), (0, 0, 0.03), GREEN, stamp, bev=0.02)
cyl('st_cuello', 0.22, 0.7, (0, 0, 0.55), '#c98a2a', stamp, bev=0.06)
sph('st_pomo', 0.42, (0, 0, 1.1), HONEY, stamp, seg=24)

# E9 pregunta final (x=34)
E9 = 34.0
turn = cyl('tornamesa', 2.3, 0.18, (E9, 0, 0.09), GREEN, bev=0.06, verts=48)
q_objs = [mug('q_taza', loc=(E9 - 1.55, 0, 0.18), col=TURQ), honey_jar('q_miel', loc=(E9 - 0.5, 0.3, 0.18), s=0.85),
          ginger('q_jengibre', loc=(E9 + 0.55, -0.1, 0.18)), syrup('q_jarabe', loc=(E9 + 1.55, 0.2, 0.18))]

# E10 logo (x=34 detrás de tornamesa -> logo sobre la mesa a la derecha)
E10 = 34.0
logo = empty('logo', (E10, 0.4, 0))
box('lg_soporte', (1.6, 0.6, 0.2), (0, 0.1, 0.1), DGREEN, logo, bev=0.06)
lgc = box('lg_carta', (2.8, 0.14, 2.8), (0, 0, 1.6), '#f1f7ee', logo, bev=0.1)
# plano con textura del logo
bpy.ops.mesh.primitive_plane_add(size=2.6)
lp = bpy.context.active_object; lp.name = 'lg_img'; lp.rotation_euler = (math.pi / 2, 0, 0)
lp.location = (0, -0.075, 1.6); lp.parent = logo
img = bpy.data.images.load(os.path.join(W, 'logo.png'))
lm = bpy.data.materials.new('logo_m'); lm.use_nodes = True
nt = lm.node_tree; bsdf = nt.nodes['Principled BSDF']
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
nt.nodes.active = tex
lm.diffuse_color = (1, 1, 1, 1)
lp.data.materials.append(lm)

# ---------------------------------------------------------------- HUD (cámara)
D = 4.0
P = ppu(D)
def hud_text(name, lines, y_px, size_px, parent=HUD):
    """lines: lista de (texto, color) o lista de piezas [(texto,color),...]. centrado en y_px"""
    root = empty(name, px(540, y_px, D), parent)
    n = len(lines); lh = size_px * 1.15 / P
    root['line_w'] = []
    for i, ln in enumerate(lines):
        pieces = ln if isinstance(ln, list) else [ln]
        y = (n - 1) / 2 * lh - i * lh
        objs = []
        for k, (s, c) in enumerate(pieces):
            o = text(f'{name}_{i}_{k}', s, size_px / P, c, root, (0, y, 0), extrude=0.035, border=0.04, align='LEFT')
            objs.append(o)
        bpy.context.view_layer.update()
        ws = [bpy.data.objects[o['txt'][0]].dimensions.x for o in objs]
        gap = 0.28 * size_px / P
        tot = sum(ws) + gap * (len(ws) - 1)
        x = -tot / 2
        for o, w_ in zip(objs, ws):
            o.location.x = x; x += w_ + gap
        root['line_w'] = list(root['line_w']) + [tot]
    root['base_loc'] = list(root.location)
    return root

signs = {}
signs['mito'] = hud_text('s_mito', [[('¿MITO O', WHITE)], [('VERDAD?', GREEN)]], 640, 120)
signs['por_que'] = hud_text('s_porque', [('¿POR QUÉ?', WHITE)], 600, 120)
signs['alivia'] = hud_text('s_alivia', [('PROBABLEMENTE', WHITE), ('ALIVIA LA TOS', GREEN)], 620, 86)
signs['duermen'] = hud_text('s_duermen', [('DUERMEN', WHITE), ('MEJOR', GREEN)], 620, 116)
signs['jarabes'] = hud_text('s_jarabes', [('EN ALGUNOS CASOS:', WHITE), ('IGUAL O MEJOR', GREEN), ('QUE CIERTOS JARABES', WHITE)], 640, 70)
signs['cubre'] = hud_text('s_cubre', [('CUBRE Y', WHITE), ('CALMA', GREEN)], 620, 110)
signs['germenes'] = hud_text('s_germ', [('PUEDE AYUDAR A', WHITE), ('FRENAR GÉRMENES', GREEN)], 620, 80)
signs['vitc'] = hud_text('s_vitc', [[('VITAMINA', WHITE), ('C', GREEN)]], 600, 110)
signs['quita'] = hud_text('s_quita', [('¿QUITA LA TOS?', WHITE), [('→', WHITE), ('POCA EVIDENCIA', LEMON)]], 620, 92)
signs['medico'] = hud_text('s_medico', [('VE AL MÉDICO', RED)], 560, 120)
signs['nocura'] = hud_text('s_nocura', [('ALIVIA,', GREEN), ('PERO NO CURA', RED)], 620, 100)
signs['ayuda'] = hud_text('s_ayuda', [[('La', WHITE), ('miel', GREEN), ('ayuda', WHITE)], [('El', WHITE), ('limón', LEMON), ('acompaña', WHITE)]], 640, 90)
signs['comenta'] = hud_text('s_comenta', [('¿Qué se usaba en tu casa', WHITE), ('para la tos?', WHITE), ('COMENTA', GREEN)], 610, 80)
signs['sigueme'] = hud_text('s_sigue', [('Sígueme en', WHITE), ('La Ciencia del Remedio', GREEN)], 1530, 88)
# check y flecha
vit_ck = empty('vit_ck', (0, 0, 0), signs['vitc'])
vit_ck.location = (signs['vitc']['line_w'][0] / 2 + 85 / P, 0, 0)
text('vit_ck_t', '✓', 140 / P, GREEN, vit_ck, (0, 0, 0), border=0.05)
arrow_c = empty('flecha_c', (0, 0, 0), signs['comenta'])
arrow_c.location = (signs['comenta']['line_w'][2] / 2 + 70 / P, -78 * 1.15 / P, 0)
ac = empty('ac_rot', (0, 0, 0), arrow_c)
box('ac_tallo', (0.09, 0.2, 0.06), (0, 0.08, 0), GREEN, ac, bev=0.02)
cone = cyl('ac_punta', 0.14, 0.16, (0, -0.08, 0), GREEN, ac, bev=0.0, verts=24, r2=0.0)
cone.rotation_euler = (math.pi / 2, 0, 0)

# tarjeta de advertencia
warn = empty('advertencia', px(540, 960, D), HUD)
wcw, wch = 920 / P, 1000 / P
box('w_borde', (wcw + 0.08, wch + 0.08, 0.06), (0, 0, -0.04), WHITE, warn, bev=0.12)
box('w_card', (wcw, wch, 0.08), (0, 0, 0), RED, warn, bev=0.1)
bb = empty('bebe', (0, wch / 2 - 200 / P, 0.08), warn)
cyl('bb_circ', 165 / P, 0.04, (0, 0, 0), WHITE, bb, bev=0.01).rotation_euler = (math.pi / 2, 0, 0)
bb.rotation_euler = (0, 0, 0)
bbc = bb.children[0]; bbc.rotation_euler = (0, 0, 0)
bbc.location = (0, 0, 0.0)
# cara de bebé
sph('bb_cara', 115 / P, (0, -8 / P, 0.06), SKIN, bb, scale=(1, 1, 0.45), seg=24)
sph('bb_rizo', 22 / P, (0, 110 / P, 0.08), '#c98a2a', bb, scale=(1, 1, 0.5), seg=12)
for sx in (-1, 1):
    sph('bb_ojo', 11 / P, (sx * 38 / P, 12 / P, 0.115), BLACK, bb, scale=(1, 1, 0.5), seg=10)
    sph('bb_cach', 18 / P, (sx * 66 / P, -30 / P, 0.105), '#f29b8f', bb, scale=(1, 0.8, 0.4), seg=10)
cyl('bb_chupon', 30 / P, 0.04, (0, -48 / P, 0.12), TURQ, bb, bev=0.01, verts=24).rotation_euler = (0, 0, 0)
sph('bb_chupon2', 14 / P, (0, -48 / P, 0.15), WHITE, bb, scale=(1, 1, 0.6), seg=10)
# barra de prohibido sobre el círculo (anillo + diagonal)
torus('bb_anillo', 160 / P, 14 / P, (0, 0, 0.1), DGREEN if False else '#ffffff', bb, rot=(0, 0, 0))
wt = empty('w_textos', (0, -175 / P, 0.1), warn)
for i, s in enumerate(['NUNCA MIEL', 'A MENORES', 'DE 1 AÑO']):
    text(f'w_t{i}', s, 120 / P, WHITE, wt, (0, (1 - i) * 135 / P, 0), extrude=0.035, border=0.05)

# medidor MITO <-> VERDAD
meter = empty('medidor', px(200, 1540, D), HUD)
MR = 145 / P
seg_cols = [HONEY, LEMON, TURQ, '#7bc67f', GREEN]
for i, c in enumerate(seg_cols):
    a0 = math.pi - i * math.pi / 5; a1 = math.pi - (i + 1) * math.pi / 5
    bm = bmesh.new(); vs = []
    N = 8
    for k in range(N + 1):
        a = lerp(a0, a1, k / N)
        vs.append((bm.verts.new((math.cos(a) * MR, math.sin(a) * MR, 0)), bm.verts.new((math.cos(a) * MR * 0.58, math.sin(a) * MR * 0.58, 0))))
    for k in range(N):
        bm.faces.new((vs[k][1], vs[k + 1][1], vs[k + 1][0], vs[k][0]))
    me = bpy.data.meshes.new('seg'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f'm_seg{i}', me); link(o, meter); o.data.materials.append(mat(c))
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.06
    o.location = (0, 0, 0)
box('m_fondo', (2.5 * MR, 0.06, 1.5 * MR), (0, 0.32 * MR, -0.05), WHITE, meter, bev=0.06).rotation_euler = (math.pi / 2, 0, 0)
mf = bpy.data.objects['m_fondo']; mf.rotation_euler = (0, 0, 0); mf.scale = (1, 1, 1)
mf.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
needle = empty('aguja', (0, 0, 0.05), meter)
nd = box('ag_c', (0.05, MR * 0.95, 0.03), (0, MR * 0.45, 0), DGREEN, needle, bev=0.012)
cyl('ag_pivote', 0.07, 0.05, (0, 0, 0.02), DGREEN, needle, bev=0.015, verts=20).rotation_euler = (0, 0, 0)
text('m_mito', 'MITO', 40 / P, WHITE, meter, (-0.72 * MR, -0.3 * MR, 0.04), extrude=0.02, border=0.06)
text('m_verdad', 'VERDAD', 40 / P, GREEN, meter, (0.72 * MR, -0.3 * MR, 0.04), extrude=0.02, border=0.06)
meter['base_loc'] = list(meter.location)

# ---------------------------------------------------------------- tiempos (s) según transcripción
T = dict(jar=0.25, lemon=0.65, mito=1.3, meter=2.4, gma=3.4, bubble=3.85,
         miel_cam=7.74, cochrane=9.58, folder=9.9, seis=15.12, count0=16.3, count1=17.45,
         res=18.5, miel_bar=20.06, nada_bar=22.96, moon=24.42, jarabe=28.2, jbar=30.48,
         porque=31.86, cubre=33.78, frenar=37.12, limon=39.06, vitc=40.8, tibio=42.8, quita=46.36,
         poca=47.6, importante=51.2, nunca=53.82, peligrosa=61.16, tos3=62.44, ck1=63.84, ck2=65.3, ck3=66.48,
         medico=67.9, alivia=69.38, nocura=70.84, entonces=72.14, mito2=73.14, sello=74.9, ayuda=76.58,
         acomp=77.98, pregunta=80.32, logo=84.56, end=90.75)

# ---------------------------------------------------------------- cámara: estaciones
# (t, x_objetivo, z_obj, distancia, altura, ángulo_órbita)
CAMK = [
    (0.0, E0, 1.75, 8.6, 3.3, -0.15),
    (3.0, E0 - 0.5, 1.8, 8.0, 3.1, 0.05),
    (3.6, E1 + 0.4, 2.2, 8.4, 3.0, 0.10),
    (5.2, E1 + 0.3, 2.1, 7.8, 2.9, -0.05),
    (7.4, E0, 1.8, 8.4, 3.2, -0.05),
    (8.8, E0 - 0.6, 1.4, 6.6, 2.6, 0.12),
    (9.8, E2 - 0.25, 2.4, 8.6, 2.8, -0.1),
    (17.8, E2 - 0.25, 2.4, 7.9, 2.5, 0.12),
    (19.3, E3, 1.8, 8.8, 2.6, -0.12),
    (23.8, E3, 1.8, 8.4, 2.6, 0.06),
    (25.4, E3 + 0.1, 1.8, 8.6, 2.6, 0.12),
    (27.6, E3, 1.8, 8.8, 2.6, -0.05),
    (31.0, E3, 1.8, 8.4, 2.6, 0.10),
    (32.3, E4, 2.2, 8.4, 2.6, -0.12),
    (36.5, E4, 2.0, 7.4, 2.4, 0.05),
    (38.8, E4, 2.1, 7.8, 2.5, 0.15),
    (39.9, E5, 1.9, 7.6, 2.6, -0.15),
    (45.5, E5 + 0.4, 1.8, 7.2, 2.5, 0.10),
    (50.6, E5, 1.9, 7.8, 2.6, 0.0),
    (52.2, E5 + 0.6, 2.2, 10.5, 3.4, -0.05),
    (61.8, E5 + 1.4, 2.2, 10.0, 3.3, 0.05),
    (63.3, E7, 1.75, 7.8, 2.3, -0.08),
    (68.6, E7, 1.75, 7.5, 2.2, 0.08),
    (71.8, E7 + 0.3, 1.85, 7.9, 2.4, 0.12),
    (73.2, E8 + 0.15, 0.7, 7.4, 5.0, -0.10),
    (74.7, E8 + 0.15, 0.6, 7.0, 4.800000000000001, -0.03),
    (76.2, E8 + 0.15, 0.7, 7.199999999999999, 4.9, 0.02),
    (79.6, E8 + 0.15, 0.8, 7.6, 5.0, 0.10),
    (80.9, E9, 1.6, 8.0, 3.2, -0.12),
    (84.0, E9, 1.6, 7.6, 3.0, 0.12),
    (85.2, E10, 1.9, 8.2, 2.8, -0.06),
    (90.75, E10, 1.9, 7.4, 2.5, 0.06),
]
def cam_state(t):
    for i in range(len(CAMK) - 1):
        a, b = CAMK[i], CAMK[i + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            # tramos largos: movimiento lento continuo; tramos cortos: transición suave
            u = smoother(u) if (b[0] - a[0]) < 2.0 else smooth(u) * 0.5 + u * 0.5
            return [lerp(a[k], b[k], u) for k in range(1, 6)]
    return list(CAMK[-1][1:])

def place_camera(t):
    x, z, dist, h, ang = cam_state(t)
    target = Vector((x, 0.2, z))
    # ligera respiración continua
    ang += 0.025 * math.sin(t * 0.45)
    pos = Vector((x + math.sin(ang) * dist, 0.2 - math.cos(ang) * dist, h + 0.08 * math.sin(t * 0.3)))
    cam.location = pos
    d = target - pos
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- animación por fotograma
GERM_POS = [(-0.4, 2.1), (0.35, 1.6), (-0.2, 1.0), (0.45, 2.5), (0.0, 0.55)]
def needle_value(t):
    keys = [(0, 0.0), (2.4, 0.0), (3.0, -0.25), (3.6, 0.0), (20.6, 0.0), (21.6, 0.72), (24.8, 0.72), (25.6, 0.8),
            (29.0, 0.8), (29.8, 0.86), (46.9, 0.86), (47.9, 0.55), (73.3, 0.55), (73.8, 0.0), (74.4, -0.3),
            (74.95, 0.9), (75.4, 0.45), (75.8, 0.55), (90.75, 0.55)]
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if a[0] <= t <= b[0]:
            return lerp(a[1], b[1], smooth((t - a[0]) / (b[0] - a[0])))
    return keys[-1][1]

def sign_anim(o, t, t0, t1):
    s = popout(t, t0, t1, 0.45, 0.25)
    show(o, s)
    if s > 0:
        bl = o['base_loc']
        o.location = (bl[0], bl[1] + 0.02 * math.sin(t * 2.1), bl[2])
        o.rotation_euler = (0.06 * math.sin(t * 1.3), 0.12 * math.sin(t * 0.9 + 1), 0.015 * math.sin(t * 1.7))

SIGN_TIMES = {
    'mito': (T['mito'], 3.3), 'alivia': (20.3, 24.2), 'duermen': (24.7, 27.9),
    'jarabes': (T['jarabe'], 31.6), 'por_que': (T['porque'], 33.6), 'cubre': (T['cubre'], 36.9),
    'germenes': (T['frenar'], 38.9), 'vitc': (T['vitc'], 46.0), 'quita': (T['quita'], 51.0),
    'medico': (T['medico'], 69.1), 'nocura': (T['alivia'], 72.0), 'ayuda': (T['ayuda'], 80.1),
    'comenta': (T['pregunta'], 84.3), 'sigueme': (85.0, 99),
}

def update(t):
    place_camera(t)
    # E0
    jar0.location.z = drop(t, T['jar'], 5.5, 0.8)
    jar0.rotation_euler = (0, 0, -0.3 + 0.3 * ramp(t, 0, 2))
    lem0.location.z = 0.45 + drop(t, T['lemon'], 5.5, 0.8)
    lem0.rotation_euler = (0, 0, 0.6 - 0.6 * ramp(t, T['lemon'], T['lemon'] + 1.5) + 0.1 * math.sin(t))
    # abuela
    s = pop(t, T['gma'], 0.5)
    show(gma, s)
    gma.rotation_euler = (0, 0, 0.12 * math.sin(t * 2.2))
    gma.location.z = 0.05 * abs(math.sin(t * 4.5)) * clamp((t - 3.4) / 0.5) * (1 - ramp(t, 6.5, 7.0))
    show(bub, popout(t, T['bubble'], 7.2, 0.45))
    bub.rotation_euler = (0, 0, 0.04 * math.sin(t * 1.7))
    # estudio
    show(screen, pop(t, T['cochrane'], 0.5))
    screen.location.z = 2.75 + 0.06 * math.sin(t * 1.4)
    show(scr_t2, pop(t, T['seis'], 0.4))
    show(scr_t3, pop(t, T['count0'], 0.35))
    n = int(round(899 * smooth(ramp(t, T['count0'], T['count1'])) if t < T['count1'] else 899))
    set_text(scr_t3, f'{n} NIÑOS')
    s = pop(t, T['folder'], 0.45)
    show(folder, s)
    fl_hinge.rotation_euler = (-math.radians(165) * ramp(t, 10.6, 11.6), 0, 0)
    for i, c in enumerate(cards):
        t0 = T['seis'] + i * 0.11
        u = ramp(t, t0, t0 + 0.6)
        tx = (i - 2.5) * 0.57
        c.location = (lerp(0, tx, u), lerp(0.1, -0.25, u), lerp(0.05, 0.55, u) + 0.7 * math.sin(math.pi * u))
        c.rotation_euler = (lerp(-math.pi / 2, -0.05, u), 0, lerp(0, (i - 2.5) * -0.08, u))
        show(c, 1.0 if t >= t0 else 0.0)
    # barras
    for key, t0 in (('miel', T['miel_bar']), ('nada', T['nada_bar']), ('jarabe', T['jbar'])):
        base, b, lb, hgt = bars[key]
        g = back(clamp((t - t0) / 1.1)) if t >= t0 else 0
        show(base, 1.0)
        base.scale = (1, 1, max(0.001, g * hgt))
        VIS[base.name] = g <= 0
        show(lb, pop(t, t0 - 0.1, 0.4))
        lb.location.z = max(g, 0) * hgt + 0.3
    show(moon, popout(t, T['moon'], 27.9, 0.55))
    moon.rotation_euler = (0, 0.15 * math.sin(t * 1.1), 0.1 * math.sin(t * 0.8))
    moon.location.z = 1.6 + 0.08 * math.sin(t * 1.6)
    # garganta
    show(thr, pop(t, 31.4, 0.6))
    u = ramp(t, T['cubre'], T['cubre'] + 1.8)
    show(honey_coat_root, 1.0 if u > 0.001 else 0.0, axis=None)
    honey_coat_root.scale = (1, 1, max(u, 0.001))
    VIS[honey_coat_root.name] = u <= 0.001
    for i, g in enumerate(germs):
        x0, z0 = GERM_POS[i]
        slow = ramp(t, T['frenar'], T['frenar'] + 1.2)
        sp = lerp(3.0, 0.4, slow)
        ph = i * 1.7
        # tiempo integrado aprox para frenar suavemente
        tt = t * sp if slow == 0 else T['frenar'] * 3.0 + (t - T['frenar']) * lerp(3.0, 0.4, slow * 0.5)
        g.location = (x0 + 0.12 * math.sin(tt + ph), -0.35 - 0.05 * i % 0.2, z0 + 0.1 * math.cos(tt * 1.3 + ph))
        g.rotation_euler = (0, tt * 0.8 + ph, 0)
        shrink = 1 - 0.6 * ramp(t, T['frenar'] + 0.4, T['frenar'] + 1.6)
        show(g, pop(t, 32.3 + i * 0.12, 0.4) * shrink)
    # limón
    lem5.rotation_euler = (0.2, 0, t * 1.2 if t < 50 else 50 * 1.2)
    lem5.location.z = 1.25 + 0.08 * math.sin(t * 2.0)
    show(mug5, pop(t, T['tibio'], 0.45))
    for i, s_ in enumerate(steam):
        ph = (t * 0.6 + i / 3) % 1
        s_.location.z = 1.0 + ph * 0.9
        show(s_, (math.sin(math.pi * ph)) * pop(t, T['tibio'] + 0.3, 0.4) * 1.0)
    # portapapeles
    for i, ck in enumerate(checks):
        show(ck, pop(t, [T['ck1'], T['ck2'], T['ck3']][i], 0.35))
    show(steth, pop(t, T['medico'], 0.45))
    steth.rotation_euler = (0, 0, 0.3 * math.sin(t * 1.5))
    # sello
    hz = drop(t, T['sello'] - 0.55, 4.0, 0.7) if t < T['sello'] + 0.6 else 0
    lift = ramp(t, T['sello'] + 0.75, T['sello'] + 1.5)
    stamp.location = (E8 + 0.8 * lift, -0.45 + 2.5 * lift, 0.06 + hz + 2.0 * lift)
    stamp.rotation_euler = (0, -0.35 * lift, 0.15 * lift)
    show(stamp, pop(t, 72.6, 0.4) * (1 - ramp(t, T['sello'] + 1.0, T['sello'] + 1.6)))
    show(mark, 1.0 if t >= T['sello'] + 0.15 else 0.0)
    # tornamesa
    for i, o in enumerate(q_objs):
        show(o, pop(t, T['pregunta'] + 0.25 + i * 0.28, 0.45) * (1 - ramp(t, 84.4, 84.9)))
        o.rotation_euler = (0, 0, t * 1.6 + i)
    show(turn, 1 - ramp(t, 84.4, 84.9))
    turn.rotation_euler = (0, 0, t * 0.5)
    # logo
    s = pop(t, 84.9, 0.6)
    show(logo, s)
    logo.rotation_euler = (0, 0, (1 - smooth(clamp((t - 84.9) / 1.2))) * -1.2 + 0.06 * math.sin(t * 0.9))
    logo.location.z = drop(t, 84.9, 2.0, 0.8)
    # HUD carteles
    for k, (a, b) in SIGN_TIMES.items():
        sign_anim(signs[k], t, a, b)
    show(vit_ck, pop(t, 41.38, 0.4))
    ac.location = (0, -0.06 * abs(math.sin(t * 5)), 0)
    # tarjeta advertencia
    s = popout(t, T['nunca'], 62.25, 0.55, 0.3)
    show(warn, s)
    shake = 0.03 * math.sin(t * 40) * (1 - ramp(t, T['peligrosa'], T['peligrosa'] + 0.6)) * (t > T['peligrosa'])
    warn.rotation_euler = (0.04 * math.sin(t * 1.2), 0.06 * math.sin(t * 0.8), shake)
    # medidor
    ms = pop(t, T['meter'], 0.5) * (1 - ramp(t, 84.3, 84.8))
    big = ramp(t, 72.6, 73.4) * (1 - ramp(t, 76.3, 77.0))
    bl = meter['base_loc']; c = px(540, 740, D)
    meter.location = (lerp(bl[0], c[0], big), lerp(bl[1], c[1], big), bl[2])
    show(meter, ms * (1 + 0.9 * big))
    meter.rotation_euler = (0.1 * math.sin(t * 0.7), 0.15 * math.sin(t * 0.5), 0)
    sh.color_type = 'TEXTURE' if t > 84.4 else 'MATERIAL'
    fix_vis()
    v = needle_value(t)
    needle.rotation_euler = (0, 0, -v * math.pi / 2 + 0.02 * math.sin(t * 7) * (abs(v) < 0.99))

ALL = None
def fix_vis():
    global ALL
    if ALL is None: ALL = [o for o in bpy.data.objects]
    def hidden_chain(o):
        while o is not None:
            if VIS.get(o.name): return True
            o = o.parent
        return False
    for o in ALL:
        h = hidden_chain(o)
        if o.hide_render != h: o.hide_render = h

FRAMES = int(round(TOTAL * FPS))
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = os.path.join(W, 'frames')
    os.makedirs(out, exist_ok=True)
    if args and args[0] == 'test':
        times = [float(x) for x in args[1:]]
        frames = [int(round(x * FPS)) for x in times]
        outd = os.path.join(W, 'test'); os.makedirs(outd, exist_ok=True)
    else:
        a, b = (int(args[0]), int(args[1])) if len(args) >= 2 else (0, FRAMES)
        frames = list(range(a, b)); outd = out
    for f in frames:
        fp = os.path.join(outd, f'f{f:05d}.png')
        if outd == out and os.path.exists(fp): continue
        t = f / FPS
        t0 = time.time()
        update(t)
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {f} t={t:.2f} {time.time() - t0:.2f}s', flush=True)
