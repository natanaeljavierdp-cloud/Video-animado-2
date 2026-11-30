"""Escena 3D estilo maqueta: cómo funciona un ascensor por dentro.

Uso:
  python3 elev.py anchors OUT.json          -> proyecciones 2D de las etiquetas por frame
  python3 elev.py render OUTDIR A B [STEP]  -> renderiza frames A..B (PNG RGBA)
  python3 elev.py still OUT.png T           -> un frame suelto en el tiempo T (s)
"""
import bpy, bmesh, math, sys, json, os
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
DUR = 66.5
NFRAMES = int(round(DUR * FPS))
W, H = 1080, 1920

# ----------------------------------------------------------------- utilidades
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def smr(t, a, b):
    return sm((t - a) / (b - a))

def lerp(a, b, u):
    return a + (b - a) * u

def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)

COL = dict(
    beige='#EBDDBF', beige2='#DCC9A3', beige3='#F3E8D0', cab='#2F7DE1', door='#D9DEE4',
    cable='#3B4048', pulley='#E53935', motor='#3DB54A', cw='#FF8A1F', rail='#B9C1CA',
    brake='#8E44D9', hl='#FFF36B', sensor='#1FB5A8', dark='#2B2F36', skin='#F2C9A0',
    p1='#FF6F61', p2='#F7F7F7', p3='#FF9FC4', p4='#5DADE2', p5='#F4D03F', marker='#E8ECF0',
    plant='#3DB54A', pot='#C0703A', sofa='#E57373', hat='#22252B', coat='#34495E',
)

# --------------------------------------------------------------- escena base
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

MATS = {}

def mat(name, hexcol, rough=0.85, spec=0.15):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexcol)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Emission Color'].default_value = srgb(COL['hl'])
    b.inputs['Emission Strength'].default_value = 0.0
    m['base'] = hexcol
    MATS[name] = m
    return m

COLL = {}

def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]

def link(o, cname='Main'):
    for c in o.users_collection:
        c.objects.unlink(o)
    coll(cname).objects.link(o)
    return o

def finish(o, m, bevel, parent, cname, segs=3):
    o.data.materials.append(m)
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = segs
        md.limit_method = 'ANGLE'
        md.harden_normals = True
    o.data.shade_smooth()
    if parent is not None:
        o.parent = parent
    return link(o, cname)

def box(name, size, loc, m, bevel=0.05, parent=None, cname='Main', rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, min(bevel, min(size) * 0.45), parent, cname)

def cyl(name, r, depth, loc, m, rot=(0, 0, 0), bevel=0.03, parent=None, cname='Main', verts=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    return finish(o, m, min(bevel, r * 0.45, depth * 0.45), parent, cname, segs=3)

def sphere(name, r, loc, m, parent=None, cname='Main', scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, 0, parent, cname)

def torus_arc(name, R, r, a0, a1, loc, m, parent=None, cname='Main', axis='Y'):
    """Arco de tubo en el plano XZ (eje Y) desde ángulo a0 a a1."""
    bm = bmesh.new()
    nu, nv = 48, 12
    rings = []
    for i in range(nu + 1):
        a = a0 + (a1 - a0) * i / nu
        cx, cz = R * math.cos(a), R * math.sin(a)
        ring = []
        for j in range(nv):
            b = 2 * math.pi * j / nv
            # dirección radial en XZ y eje Y
            rx, rz = math.cos(a), math.sin(a)
            x = cx + r * math.cos(b) * rx
            z = cz + r * math.cos(b) * rz
            y = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % nv], rings[i + 1][(j + 1) % nv], rings[i + 1][j]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return finish(o, m, 0, parent, cname)

def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return link(o, 'Main')

def person(name, loc, body_hex, parent, scale=1.0, hat=False, cname='Main'):
    s = scale
    root = empty(name, loc)
    root.parent = parent
    cyl(name + '_legs', 0.17 * s, 0.5 * s, (0, 0, 0.25 * s), mat('legs', COL['dark']), bevel=0.06 * s, parent=root, cname=cname)
    cyl(name + '_body', 0.23 * s, 0.62 * s, (0, 0, 0.78 * s), mat('b' + body_hex, body_hex), bevel=0.12 * s, parent=root, cname=cname)
    sphere(name + '_head', 0.2 * s, (0, 0, 1.27 * s), mat('skin', COL['skin']), parent=root, cname=cname)
    h = None
    if hat:
        h = empty(name + '_hatroot', (0, 0, 1.42 * s))
        h.parent = root
        cyl(name + '_brim', 0.27 * s, 0.04 * s, (0, 0, 0), mat('hat', COL['hat']), bevel=0.015, parent=h, cname=cname)
        cyl(name + '_top', 0.17 * s, 0.36 * s, (0, 0, 0.18 * s), mat('hat', COL['hat']), bevel=0.03, parent=h, cname=cname)
    return root, h

# ----------------------------------------------------------- geometría clave
PZ = 19.6        # centro de la polea
PR = 1.2         # radio polea
PX = 1.2         # x de la polea (cabina en x=0, contrapeso en x=2.4)
CWX = 2.4
KCW = 14.7       # cw_z = KCW - cab_z
CAB_ATT = 2.75   # enganche sobre el piso de la cabina
CW_ATT = 3.1
CABLE_Y = [-0.45, -0.15, 0.15, 0.45]
CR = 0.05        # radio cable
RC = PR + CR
MOTOR_C = (4.4, 0.9, 19.0)

# ------------------------------------------------------------ guion temporal
def build_cab_track():
    dt = 1.0 / 300
    track = []
    z = 9.7
    t = 42.6
    while t < 53.5:
        if t < 44.2:
            v = -3.0 * sm((t - 42.6) / 1.6)
        elif t < 44.8:
            v = -3.0
        elif t < 48.8:
            v = lerp(-3.0, -0.9, sm((t - 44.8) / 0.35))
        else:
            v = -0.9 * (1 - sm((t - 48.8) / 1.8))
        z += v * dt
        track.append(z)
        t += dt
    return track

DROP = build_cab_track()

def cab_z(t):
    if t < 3.3:
        return lerp(0.2, 6.2, sm(t / 3.3))
    if t < 28.9:
        return 6.2
    if t < 32.9:
        return lerp(6.2, 12.2, sm((t - 28.9) / 4.0))
    if t < 33.1:
        return 12.2
    if t < 35.6:
        return lerp(12.2, 9.7, sm((t - 33.1) / 2.5))
    if t < 42.6:
        return 9.7
    if t < 53.5:
        i = min(int((t - 42.6) * 300), len(DROP) - 1)
        return DROP[i]
    zend = DROP[-1]
    return lerp(zend, 6.2, smr(t, 55.0, 60.5))

def cab_speed(t):
    return (cab_z(t + 0.01) - cab_z(t - 0.01)) / 0.02

PARTS = ['cab', 'cables', 'pulley', 'motor', 'cw', 'rails', 'brakes', 'sensor']
# desplazamiento explotado (x, y, z), retraso de escalonado, giro de reposo (grados)
EXPL = {
    'cab':    ((-3.0, -5.0, -2.0), 0.00, (0, 0, -12)),
    'cables': ((-0.6, -3.0, 1.0), 0.10, (0, 4, 6)),
    'pulley': ((-2.8, -4.0, 3.6), 0.20, (8, 0, -14)),
    'motor':  ((3.8, -3.0, 4.2), 0.30, (0, 0, 22)),
    'cw':     ((4.2, -4.0, -1.5), 0.15, (0, 0, 14)),
    'rails':  ((-4.6, -2.5, -0.5), 0.25, (0, 0, 8)),
    'brakes': ((2.6, -6.0, -4.5), 0.35, (0, 0, -20)),
    'sensor': ((-4.2, -4.0, 1.5), 0.40, (0, 0, 15)),
}

def explode(t, part):
    d = EXPL[part][1]
    e = smr(t, 3.3 + d * 0.8, 4.4 + d * 0.8)                       # se desarma
    e -= smr(t, 5.15 + d * 0.9, 6.25 + d * 0.9)                    # vuelve a su sitio
    e += smr(t, 51.9 + d, 53.3 + d)                                # se desarma (dato curioso)
    e -= sm(((t - (61.75 + d * 2.6)) / 0.75))                      # se rearma pieza a pieza
    return clamp(e)

def snapped(t):
    """Cable 0 roto entre 36.75 s y el desarme final."""
    return 36.75 <= t < 52.6

# resaltado amarillo: (parte, inicio, fin)
HL = [
    ('cab', 3.55, 4.15), ('cables', 3.75, 4.35), ('pulley', 3.95, 4.55), ('motor', 4.15, 4.75),
    ('cw', 4.35, 4.95), ('rails', 4.55, 5.15), ('brakes', 4.75, 5.35), ('sensor', 4.95, 5.45),
    ('cab', 6.45, 8.4), ('cables', 8.5, 12.85), ('pulley', 13.0, 15.8), ('cw', 18.3, 20.95),
    ('cab', 23.1, 24.7), ('cw', 21.3, 22.4), ('motor', 26.4, 28.35), ('motor', 28.86, 29.6),
    ('pulley', 29.4, 30.3), ('cab', 30.4, 31.4), ('cw', 31.8, 32.9), ('cab', 33.4, 34.3),
    ('cw', 34.5, 35.6), ('cables', 38.3, 42.2), ('cab', 42.7, 44.7), ('sensor', 44.8, 46.5),
    ('brakes', 47.5, 51.8), ('rails', 49.25, 50.6), ('pawls', 58.95, 61.3), ('rope', 58.0, 58.7),
]

def hl(part, t):
    v = 0.0
    for p, a, b in HL:
        if p == part:
            v = max(v, smr(t, a - 0.12, a + 0.12) * (1 - smr(t, b - 0.15, b + 0.15)))
    return v

# ----------------------------------------------------- diorama 1854 (x=-11)
DX = -11.0

def plat_z(t):
    z = 0.35 + 5.0 * smr(t, 55.0, 57.4)
    if t >= 58.3:
        u = clamp((t - 58.3) / 0.65)
        z -= 0.45 * u * u
        if t > 58.95:
            z += 0.06 * math.sin(clamp((t - 58.95) / 0.35) * math.pi) * math.exp(-(t - 58.95) * 4)
    return z

ROPE_CUT = 58.3

# ------------------------------------------------------------------- cámara
FOLLOW = 'follow'

def follow_cab(dz):
    return lambda t: (0.2, 0.0, cab_z(t) + dz)

CAM = [
    (0.0, (0.9, 0, 9.5), 40, -28, 6),
    (2.7, (0.6, 0, 8.0), 27, -20, 4),
    (3.35, (0.6, -0.6, 8.6), 24, -16, 4),
    (4.6, (0.6, -2.2, 9.8), 34, -24, 7),
    (5.2, (0.6, -2.2, 9.8), 35, -27, 7),
    (6.4, (0.3, 0, 6.2), 14, -22, -6),
    (7.6, (0.1, -0.4, 5.6), 9.5, -15, -27),
    (8.5, (0.1, -0.4, 6.4), 9.5, -18, -22),
    (10.4, (0.3, 0, 11.8), 10, -26, -5),
    (12.9, (0.7, 0, 17.4), 10.5, -32, 8),
    (14.8, (1.2, 0, 19.2), 8.8, -38, 14),
    (15.9, (1.4, 0, 19.0), 8.8, -22, 10),
    (17.5, (2.4, 0, 15.2), 9.5, 10, 4),
    (19.6, (2.4, 0, 10.6), 9.8, 22, 2),
    (20.8, (2.4, 0, 10.6), 10.5, 25, 3),
    (22.2, (1.2, 0, 10.4), 27, 2, 4),
    (25.7, (1.2, 0, 10.6), 26, -8, 5),
    (26.7, (3.0, 0.6, 19.2), 7.5, 20, 9),
    (28.3, (3.0, 0.6, 19.2), 8.0, 27, 10),
    (29.7, (1.2, 0, 12.6), 25, 18, 7),
    (35.5, (1.2, 0, 12.6), 24, -16, 7),
    (36.35, (0.3, -0.3, 13.9), 7.5, -24, 6),
    (37.7, (0.3, -0.3, 13.9), 8.0, -28, 6),
    (39.2, (0.5, 0, 14.6), 13.5, -40, 6),
    (42.3, (0.5, 0, 14.0), 14.5, -30, 6),
    (43.2, follow_cab(1.6), 12, -24, 4),
    (44.5, follow_cab(1.6), 12, -26, 4),
    (45.3, (-0.6, 0.4, 18.5), 7.5, -16, 12),
    (46.1, (-0.6, 0.4, 18.5), 7.8, -12, 12),
    (46.9, (0.0, 0, 11.0), 17, -22, 6),
    (47.7, lambda t: (1.0, -0.3, cab_z(t) + 0.3), 5.2, 12, 6),
    (51.3, lambda t: (1.1, -0.3, cab_z(t) + 0.2), 4.6, 22, 4),
    (53.0, (DX, 0, 4.6), 17.5, 16, 6),
    (57.4, (DX, 0, 5.2), 16, -4, 6),
    (58.25, (DX, 0, 5.4), 11, -10, 6),
    (61.45, (DX, 0, 5.4), 11.8, -18, 6),
    (62.6, (0.6, -2.2, 10.2), 32, -22, 7),
    (63.4, (0.6, -1.0, 10.2), 28, -18, 6),
    (66.6, (0.6, -1.0, 10.2), 26.5, -14, 6),
]

def cam_state(t):
    def tg(k, t):
        return k[1](t) if callable(k[1]) else k[1]
    if t <= CAM[0][0]:
        k = CAM[0]
        return tg(k, t), k[2], k[3], k[4]
    for i in range(len(CAM) - 1):
        a, b = CAM[i], CAM[i + 1]
        if a[0] <= t <= b[0]:
            u = sm((t - a[0]) / (b[0] - a[0]))
            ta, tb = tg(a, t), tg(b, t)
            tgt = tuple(lerp(ta[j], tb[j], u) for j in range(3))
            return tgt, lerp(a[2], b[2], u), lerp(a[3], b[3], u), lerp(a[4], b[4], u)
    k = CAM[-1]
    return tg(k, t), k[2], k[3], k[4]

# ------------------------------------------------------------- construcción
O = {}

def build():
    reset()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 4
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.denoising_prefilter = 'FAST'
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 0
    sc.cycles.transparent_max_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 67
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.render.fps = FPS
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.compression = 15

    # mundo: luz ambiente azul grisácea suave
    world = bpy.data.worlds.new('W')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = srgb('#C9D3DF')
    bg.inputs['Strength'].default_value = 0.85
    sc.world = world

    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 2.6
    sun.angle = math.radians(12)
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = Euler((math.radians(38), math.radians(-10), math.radians(-30)))
    sc.collection.objects.link(so)

    cam = bpy.data.cameras.new('cam')
    cam.lens = 35
    cam.sensor_fit = 'VERTICAL'
    cam.sensor_height = 36
    cam.clip_start = 0.1
    cam.clip_end = 400
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    O['cam'] = co

    # suelo receptor de sombra
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.32))
    g = bpy.context.object
    g.name = 'ground'
    g.is_shadow_catcher = True
    link(g, 'NoLine')

    build_building()
    build_elevator()
    build_diorama()

    # Freestyle: contorno negro fino
    sc.render.use_freestyle = False  # contornos en post (pase de IDs)
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(120)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('L')
    ls.select_by_collection = True
    ls.collection = coll('Main')
    ls.collection_negation = 'INCLUSIVE'
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_external_contour = True
    ls.visibility = 'VISIBLE'
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new('LS')
    ls.linestyle.color = (0, 0, 0)
    ls.linestyle.thickness = 2.4
    ls.linestyle.thickness_position = 'CENTER'

def build_building():
    mb, mb2, mb3 = mat('beige', COL['beige']), mat('beige2', COL['beige2']), mat('beige3', COL['beige3'])
    X0, X1 = -4.6, 6.4
    SX0, SX1 = -1.5, 3.35
    YF, YB = -2.3, 2.3
    # losas de piso (hueco libre en el pozo)
    for k in range(7):
        z = 3.0 * k
        th = 0.3
        box(f'slabL{k}', (SX0 - X0, YB - YF, th), ((X0 + SX0) / 2, 0, z - th / 2), mb)
        box(f'slabR{k}', (X1 - SX1, YB - YF, th), ((X1 + SX1) / 2, 0, z - th / 2), mb)
        if k < 6:
            box(f'slabB{k}', (SX1 - SX0, YB - 1.35, th), ((SX0 + SX1) / 2, (YB + 1.35) / 2, z - th / 2), mb)
    box('base', (X1 - X0 + 0.4, YB - YF + 0.4, 0.32), ((X0 + X1) / 2, 0, -0.16 - 0.3), mb2)
    box('pit', (SX1 - SX0, YB - YF, 0.3), ((SX0 + SX1) / 2, 0, -0.15), mb2)
    box('roof', (X1 - X0 + 0.3, YB - YF + 0.3, 0.35), ((X0 + X1) / 2, 0, 21.3), mb)
    box('back', (X1 - X0, 0.3, 21.4), ((X0 + X1) / 2, YB + 0.15, 10.5), mb3)
    box('sideL', (0.3, YB - YF, 21.4), (X0 - 0.15, 0, 10.5), mb)
    box('sideR', (0.3, YB - YF, 21.4), (X1 + 0.15, 0, 10.5), mb)
    # paredes del pozo (color plano, tono más oscuro)
    box('shaftL', (0.12, YB - 0.2 - YF, 18.0), (SX0 - 0.06, 0.1, 9.0), mb2)
    box('shaftR', (0.12, YB - 0.2 - YF, 18.0), (SX1 + 0.06, 0.1, 9.0), mb2)
    # vigas de la sala de máquinas
    mr = mat('rail', COL['rail'], rough=0.6, spec=0.3)
    box('beamB', (SX1 - SX0, 0.35, 0.35), ((SX0 + SX1) / 2, 1.55, 17.85), mb2)
    box('beamF', (SX1 - SX0, 0.35, 0.35), ((SX0 + SX1) / 2, -1.55, 17.85), mb2)
    # detalles de juguete en cada piso
    mdoor = mat('door', COL['door'])
    for k in range(6):
        z = 3.0 * k
        box(f'doorL{k}', (1.0, 0.08, 1.9), (-3.0, YB - 0.04, z + 0.95), mdoor, bevel=0.03)
        box(f'doorR{k}', (1.0, 0.08, 1.9), (4.9, YB - 0.04, z + 0.95), mdoor, bevel=0.03)
        if k % 2 == 0:
            cyl(f'pot{k}', 0.22, 0.4, (-4.0, 1.4, z + 0.2), mat('pot', COL['pot']), bevel=0.05)
            sphere(f'plant{k}', 0.38, (-4.0, 1.4, z + 0.75), mat('plant', COL['plant']))
        else:
            box(f'sofa{k}', (1.4, 0.6, 0.45), (5.2, 1.5, z + 0.23), mat('sofa', COL['sofa']), bevel=0.12)
            box(f'sofb{k}', (1.4, 0.2, 0.5), (5.2, 1.85, z + 0.6), mat('sofa', COL['sofa']), bevel=0.08)
    # ventanitas (color plano celeste)
    mwin = mat('win', '#A9D3F5')
    for k in range(6):
        z = 3.0 * k
        box(f'winL{k}', (0.06, 1.2, 1.0), (X0 - 0.31, 0, z + 1.7), mwin, bevel=0.02)
        box(f'winR{k}', (0.06, 1.2, 1.0), (X1 + 0.31, 0, z + 1.7), mwin, bevel=0.02)

def build_elevator():
    hlm = {}
    # raíces por pieza (para vista explotada)
    roots = {}
    centers = {
        'cab': (0, 0, 0), 'cables': (PX, 0, 12), 'pulley': (PX, 0, PZ), 'motor': MOTOR_C,
        'cw': (CWX, 0, 0), 'rails': (0.6, 0, 9), 'brakes': (0, 0, 0), 'sensor': (-0.95, 1.0, 9.5),
    }
    for p in PARTS:
        roots[p] = empty('R_' + p, centers[p])
    O['roots'] = roots
    O['centers'] = centers

    # --- cabina (origen: centro del piso de la cabina)
    mc = mat('cab', COL['cab'])
    md = mat('door', COL['door'])
    r = roots['cab']
    cabp = empty('cabPivot', (0, 0, 0))
    cabp.parent = r
    O['cabPivot'] = cabp
    box('cabFloor', (2.2, 2.0, 0.18), (0, 0, 0.09), mc, parent=cabp)
    box('cabRoof', (2.2, 2.0, 0.18), (0, 0, 2.6), mc, parent=cabp)
    box('cabBack', (2.2, 0.14, 2.5), (0, 0.93, 1.34), mc, parent=cabp)
    box('cabL', (0.14, 2.0, 2.5), (-1.03, 0, 1.34), mc, parent=cabp)
    box('cabR', (0.14, 2.0, 2.5), (1.03, 0, 1.34), mc, parent=cabp)
    box('cabDoorL', (0.42, 0.08, 2.4), (-0.79, -0.95, 1.3), md, parent=cabp, bevel=0.03)
    box('cabDoorR', (0.42, 0.08, 2.4), (0.79, -0.95, 1.3), md, parent=cabp, bevel=0.03)
    box('cabHandrail', (1.8, 0.08, 0.08), (0, 0.8, 1.1), mat('rail', COL['rail']), parent=cabp, bevel=0.03)
    # enganche y cables cortitos del techo
    box('hitch', (0.5, 1.0, 0.18), (0, 0, 2.77), mat('dark', COL['dark']), parent=cabp, bevel=0.04)
    # zapatas guía
    for sx in (-1, 1):
        box(f'shoeT{sx}', (0.16, 0.3, 0.3), (sx * 1.18, 0, 2.4), mat('dark', COL['dark']), parent=cabp, bevel=0.04)
    # personitas
    person('pA', (-0.5, 0.25, 0.18), COL['p1'], cabp, 0.95)
    person('pB', (0.15, 0.45, 0.18), COL['p2'], cabp, 1.0)
    person('pC', (0.55, -0.15, 0.18), COL['p3'], cabp, 0.85)
    # sensor arm attached to cab (palanca hacia el cable del limitador)
    box('govArm', (0.5, 0.08, 0.08), (-1.2, 0.9, 2.2), mat('sensor', COL['sensor']), parent=cabp, bevel=0.02)

    # --- frenos de seguridad (debajo de la cabina, junto a los rieles)
    mbk = mat('brakes', COL['brake'])
    rb = roots['brakes']
    O['brakes'] = []
    for sx in (-1, 1):
        piv = empty(f'brakePiv{sx}', (0, 0, 0))
        piv.parent = rb
        b1 = box(f'brakeA{sx}', (0.22, 0.16, 0.42), (sx * 1.24, -0.2, 0.0), mbk, parent=piv, bevel=0.05)
        b2 = box(f'brakeB{sx}', (0.22, 0.16, 0.42), (sx * 1.24, 0.2, 0.0), mbk, parent=piv, bevel=0.05)
        box(f'brakeH{sx}', (0.18, 0.58, 0.14), (sx * 1.14, 0, -0.27), mbk, parent=piv, bevel=0.04)
        O['brakes'].append((piv, b1, b2, sx))

    # --- rieles
    mr = mat('rails', COL['rail'], rough=0.55, spec=0.35)
    rr = roots['rails']
    for i, x in enumerate((-1.38, 1.38, CWX - 0.58, CWX + 0.58)):
        w = 0.14 if i < 2 else 0.1
        box(f'rail{i}', (w, 0.26, 18.0), (x - 0.6, 0, 0), mr, parent=rr, bevel=0.03)
        box(f'railweb{i}', (0.32 if i < 2 else 0.22, 0.08, 18.0), (x - 0.6, 0, 0), mr, parent=rr, bevel=0.02)

    # --- contrapeso
    mcw = mat('cw', COL['cw'])
    rc = roots['cw']
    O['cwPivot'] = cwp = empty('cwPivot', (0, 0, 0))
    cwp.parent = rc
    box('cwFrame', (0.95, 0.95, 3.0), (0, 0, 1.5), mcw, parent=cwp, bevel=0.08)
    for k in range(5):
        box(f'cwBlock{k}', (1.0, 1.0, 0.08), (0, 0, 0.5 + k * 0.5), mat('cwdark', '#D96D10'), parent=cwp, bevel=0.02)
    box('cwHitch', (0.4, 1.0, 0.16), (0, 0, 3.08), mat('dark', COL['dark']), parent=cwp, bevel=0.04)

    # --- polea (eje Y), con radios para que se note el giro
    mp = mat('pulley', COL['pulley'])
    rp = roots['pulley']
    O['pulleySpin'] = ps = empty('pulleySpin', (0, 0, 0))
    ps.parent = rp
    cyl('pulleyDisc', PR, 1.3, (0, 0, 0), mp, rot=(math.pi / 2, 0, 0), bevel=0.06, parent=ps, verts=64)
    for k, yy in enumerate((-0.68, 0.68)):
        cyl(f'pulleyRim{k}', PR + 0.12, 0.1, (0, yy, 0), mp, rot=(math.pi / 2, 0, 0), bevel=0.03, parent=ps, verts=64)
    cyl('pulleyHub', 0.35, 1.5, (0, 0, 0), mat('dark', COL['dark']), rot=(math.pi / 2, 0, 0), bevel=0.05, parent=ps)
    for k in range(3):
        a = k * math.pi / 3
        box(f'spoke{k}', (2 * PR - 0.25, 1.44, 0.16), (0, 0, 0), mat('pulleyDark', '#B71C1C'), rot=(0, a, 0), parent=ps, bevel=0.03)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        cyl(f'pulleyDot{k}', 0.13, 1.44, (0.75 * math.cos(a), 0, 0.75 * math.sin(a)), mat('beige3', COL['beige3']), rot=(math.pi / 2, 0, 0), bevel=0.03, parent=ps)

    # --- polea de correa en el eje de la polea principal
    cyl('hubPulley', 0.45, 0.2, (0, 0.95, 0), mat('pulleyDark', '#B71C1C'), rot=(math.pi / 2, 0, 0), bevel=0.04, parent=ps)
    cyl('pulleyAxle', 0.12, 1.2, (0, 0.6, 0), mat('dark', COL['dark']), rot=(math.pi / 2, 0, 0), bevel=0.03, parent=ps)

    # --- motor (a la derecha, mueve la polea con una correa)
    mm = mat('motor', COL['motor'])
    rm = roots['motor']
    MC = Vector(MOTOR_C)
    cyl('motorBody', 0.55, 1.0, (0, 0.75, 0), mm, rot=(math.pi / 2, 0, 0), bevel=0.12, parent=rm)
    for k in range(3):
        cyl(f'motorFin{k}', 0.62, 0.07, (0, 0.5 + k * 0.25, 0), mm, rot=(math.pi / 2, 0, 0), bevel=0.02, parent=rm)
    cyl('motorCap', 0.3, 0.2, (0, 1.3, 0), mat('dark', COL['dark']), rot=(math.pi / 2, 0, 0), bevel=0.05, parent=rm)
    box('motorBase', (1.3, 1.3, 0.45), (0, 0.6, -0.75), mm, parent=rm, bevel=0.08)
    O['motorFan'] = fan = empty('motorFan', (0, 0.05, 0))
    fan.parent = rm
    cyl('drivePulley', 0.3, 0.22, (0, 0, 0), mat('dark', COL['dark']), rot=(math.pi / 2, 0, 0), bevel=0.04, parent=fan)
    box('driveMark', (0.5, 0.26, 0.1), (0, 0, 0), mat('motorDark', '#2E8B3A'), parent=fan, bevel=0.02)
    # correa (dos tramos rectos tangentes)
    pc = Vector((PX, 0.95, PZ)) - MC
    dc = Vector((0, 0.05, 0))
    mbelt = mat('belt', '#24272C')
    for nm, r1, r2 in (('beltTop', 0.45, 0.3), ('beltBot', -0.45, -0.3)):
        a = pc + Vector((0, 0, r1))
        b = dc + Vector((0, 0, r2))
        d = b - a
        o = box(nm, (d.length, 0.18, 0.06), tuple((a + b) / 2), mbelt, parent=rm, bevel=0.02)
        o.rotation_euler = (0, -math.atan2(d.z, d.x), 0)

    # --- sensor de velocidad (limitador) arriba a la izquierda + cable lazo
    msn = mat('sensor', COL['sensor'])
    rs = roots['sensor']
    O['govSpin'] = gs = empty('govSpin', (0, 0, 18.6 - 9.5))
    gs.parent = rs
    cyl('govWheel', 0.38, 0.22, (0, 0, 0), msn, rot=(math.pi / 2, 0, 0), bevel=0.04, parent=gs)
    box('govSpoke', (0.6, 0.26, 0.1), (0, 0, 0), mat('dark', COL['dark']), parent=gs, bevel=0.02)
    box('govBox', (0.5, 0.4, 0.6), (0, 0.35, 18.6 - 9.5 - 0.55), msn, parent=rs, bevel=0.06)
    cyl('govTension', 0.3, 0.2, (0, 0, 0.5 - 9.5), msn, rot=(math.pi / 2, 0, 0), bevel=0.04, parent=rs)
    for sx in (-1, 1):
        cyl(f'govRope{sx}', 0.025, 18.1, (sx * 0.38, 0, 9.55 - 9.5), mat('cable', COL['cable']), parent=rs, bevel=0, cname='NoLine', verts=8)

    # --- cables (4 paralelos) + marcas que corren con el cable
    mcab = mat('cables', COL['cable'], rough=0.6, spec=0.3)
    mmk = mat('marker', COL['marker'])
    rcab = roots['cables']
    cx, cy, cz = centers['cables']
    O['cabSeg'], O['cwSeg'], O['markers'] = [], [], []
    mcab0 = mat('cable0', COL['cable'], rough=0.6, spec=0.3)
    for i, y in enumerate(CABLE_Y):
        mcab = mat('cable0', COL['cable']) if i == 0 else mat('cables', COL['cable'])
        # segmento lado cabina: cilindro de altura 1 con origen arriba (se escala en z)
        s = unit_cyl(f'cabSeg{i}', CR, mcab, rcab)
        s.location = (0 - cx, y, PZ - cz)
        O['cabSeg'].append(s)
        s2 = unit_cyl(f'cwSeg{i}', CR, mcab, rcab)
        s2.location = (CWX - cx, y, PZ - cz)
        O['cwSeg'].append(s2)
        torus_arc(f'arc{i}', RC, CR, 0, math.pi, (PX - cx, y, PZ - cz), mcab, parent=rcab, cname='NoLine')
        mk = []
        for j in range(12):
            m_ = unit_cyl(f'mk{i}_{j}', CR * 1.35, mmk, rcab, centered=True)
            m_.scale = (1, 1, 0.16)
            mk.append(m_)
        O['markers'].append(mk)
    # pieza suelta del cable roto (cuelga del techo de la cabina)
    O['stub'] = unit_cyl('stub', CR, mat('cable0', COL['cable']), rcab, bottom=True)
    O['stub'].hide_render = True

def unit_cyl(name, r, m, parent, centered=False, bottom=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=1.0, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    me = o.data
    off = 0 if centered else (0.5 if bottom else -0.5)
    for v in me.vertices:
        v.co.z += off
    o.data.materials.append(m)
    o.data.shade_smooth()
    o.parent = parent
    return link(o, 'NoLine')

def build_diorama():
    mb2 = mat('beige2', COL['beige2'])
    mr = mat('rails', COL['rail'])
    root = empty('dio', (DX, 0, 0))
    O['dio'] = root
    box('dioBase', (7.0, 6.5, 0.32), (0, -0.4, -0.16), mat('beige', COL['beige']), parent=root, bevel=0.1)
    # postes guía con dientes (trinquete)
    for sx in (-1, 1):
        box(f'post{sx}', (0.35, 0.5, 9.0), (sx * 1.55, 0, 4.5), mr, parent=root, bevel=0.05)
        for k in range(16):
            box(f'tooth{sx}_{k}', (0.16, 0.4, 0.16), (sx * 1.32, 0, 1.0 + k * 0.5), mr, rot=(0, math.radians(45), 0), parent=root, bevel=0.02)
    box('topBeam', (3.8, 0.6, 0.45), (0, 0, 9.2), mb2, parent=root, bevel=0.08)
    O['dioWheel'] = cyl('dioWheel', 0.45, 0.3, (0, -0.0, 8.55), mat('pulley', COL['pulley']), rot=(math.pi / 2, 0, 0), bevel=0.04, parent=root)
    # cabrestante (motor verde) y cuerda de regreso
    box('winch', (1.0, 0.8, 0.7), (2.6, 0.9, 0.35), mat('motor', COL['motor']), parent=root, bevel=0.1)
    mrope = mat('rope', COL['cable'])
    rr = unit_cyl('ropeBack', 0.05, mrope, root, bottom=True)
    p0, p1 = Vector((0.45, 0.0, 8.55)), Vector((2.45, 0.6, 0.7))
    rr.location = p1
    rr.scale = (1, 1, (p0 - p1).length)
    rr.rotation_euler = (p0 - p1).to_track_quat('Z', 'Y').to_euler()
    # plataforma
    O['plat'] = plat = empty('plat', (0, 0, 0.35))
    plat.parent = root
    box('platDeck', (2.5, 1.8, 0.2), (0, 0, 0), mat('cab', COL['cab']), parent=plat, bevel=0.05)
    for sx in (-1, 1):
        box(f'platPost{sx}', (0.12, 0.12, 1.4), (sx * 1.1, 0.7, 0.75), mat('cab', COL['cab']), parent=plat, bevel=0.03)
    box('platBar', (2.32, 0.12, 0.12), (0, 0.7, 1.45), mat('cab', COL['cab']), parent=plat, bevel=0.03)
    O['pawls'] = []
    for sx in (-1, 1):
        pw = box(f'pawl{sx}', (0.35, 0.3, 0.18), (sx * 1.1, 0, 1.65), mat('pawls', COL['brake']), parent=plat, bevel=0.04)
        O['pawls'].append((pw, sx))
    torus_arc('spring', 1.0, 0.07, math.radians(15), math.radians(165), (0, 0, 1.35), mat('pawls', COL['brake']), parent=plat)
    O['inventor'], O['hat'] = person('inventor', (-0.35, -0.1, 0.1), COL['coat'], plat, 1.05, hat=True)
    # cuerda (dos piezas: superior e inferior)
    O['ropeUp'] = unit_cyl('ropeUp', 0.05, mrope, root)
    O['ropeLo'] = unit_cyl('ropeLo', 0.05, mrope, root, bottom=True)
    # público
    O['crowd'] = []
    for k, (x, c) in enumerate(zip((-2.4, -1.0, 0.5, 2.0), (COL['p1'], COL['p4'], COL['p3'], COL['p5']))):
        pr, _ = person(f'crowd{k}', (x, -2.9, 0.0), c, root, 1.0)
        O['crowd'].append(pr)

# -------------------------------------------------------------- estado/frame
BASE_RGB = {}

def set_hl(name, v):
    m = MATS.get(name)
    if not m:
        return
    b = m.node_tree.nodes['Principled BSDF']
    if name not in BASE_RGB:
        BASE_RGB[name] = srgb(m['base'])
    c0, c1 = BASE_RGB[name], srgb(COL['hl'])
    b.inputs['Base Color'].default_value = tuple(lerp(c0[i], c1[i], v) for i in range(3)) + (1,)
    b.inputs['Emission Strength'].default_value = 0.35 * v

def place_root(p, t, base):
    """base = posición ensamblada del centro de la pieza."""
    e = explode(t, p)
    off, _, rot = EXPL[p]
    bob = math.sin(t * 2.1 + PARTS.index(p)) * 0.18 * e
    r = O['roots'][p]
    r.location = (base[0] + off[0] * e, base[1] + off[1] * e, base[2] + off[2] * e + bob)
    wob = math.sin(t * 1.7 + PARTS.index(p) * 1.3) * 3 * e
    r.rotation_euler = Euler((math.radians(rot[0] * e + wob * 0.5), math.radians(rot[1] * e), math.radians(rot[2] * e + wob)))
    return e

def apply(t):
    cz = cab_z(t)
    wz = KCW - cz
    # cabina
    place_root('cab', t, (0, 0, cz))
    place_root('cw', t, (CWX, 0, wz))
    place_root('pulley', t, (PX, 0, PZ))
    place_root('motor', t, MOTOR_C)
    place_root('rails', t, (0.6, 0, 9))
    place_root('sensor', t, (-0.95, 1.0, 9.5))
    place_root('cables', t, (PX, 0, 12))
    # frenos: siguen a la cabina
    place_root('brakes', t, (0, 0, cz + 0.25))
    clamp_v = smr(t, 48.7, 48.95) * (1 - smr(t, 61.5, 62.0))
    for piv, b1, b2, sx in O['brakes']:
        piv.location = (sx * 0.06 * clamp_v, 0, 0)
    # giro de polea, motor y limitador
    ang = (cz - 0.2) / PR
    O['pulleySpin'].rotation_euler = (0, ang, 0)
    O['motorFan'].rotation_euler = (0, ang * 0.45 / 0.3, 0)
    O['govSpin'].rotation_euler = (0, -cz / 0.38, 0)
    # cables
    cxyz = O['centers']['cables']
    att = cz + CAB_ATT
    watt = wz + CW_ATT
    L1 = PZ - att
    L3 = PZ - watt
    broken = snapped(t)
    for i, y in enumerate(CABLE_Y):
        s = O['cabSeg'][i]
        s.scale = (1, 1, max(L1, 0.01))
        s2 = O['cwSeg'][i]
        s2.scale = (1, 1, max(L3, 0.01))
        mk = O['markers'][i]
        for j, m_ in enumerate(mk):
            sj = 0.9 + j * 1.85  # distancia fija desde la cabina a lo largo del cable
            if sj < L1:
                p = (0, y, att + sj)
                rot = (0, 0, 0)
            elif sj < L1 + math.pi * RC:
                a = math.pi - (sj - L1) / RC
                p = (PX + RC * math.cos(a), y, PZ + RC * math.sin(a))
                rot = (0, -a, 0)
            else:
                d = sj - L1 - math.pi * RC
                p = (CWX, y, PZ - d)
                rot = (0, 0, 0)
            m_.location = (p[0] - cxyz[0], p[1] - cxyz[1], p[2] - cxyz[2])
            m_.rotation_euler = rot
            m_.hide_render = (broken and i == 0) or (p[2] < watt and p[0] > 2) or (p[2] < att and p[0] < 1)
    # cable roto
    stub = O['stub']
    if broken:
        u = clamp((t - 36.75) / 1.1)
        s = O['cabSeg'][0]
        Lup = lerp(L1 - 3.0, 2.2, 1 - (1 - u) ** 3)
        s.scale = (1, 1, max(Lup, 0.3))
        sway = math.sin((t - 36.75) * 7) * math.exp(-(t - 36.75) * 1.6) * 0.35
        s.rotation_euler = (sway, 0, 0)
        stub.hide_render = False
        stub.location = (0 - cxyz[0], CABLE_Y[0], att - cxyz[2])
        fall = 1 - (1 - u) ** 2
        stub.rotation_euler = (math.radians(-75 * fall), 0, 0)
        stub.scale = (1, 1, lerp(3.0, 1.2, fall))
    else:
        O['cabSeg'][0].rotation_euler = (0, 0, 0)
        stub.hide_render = True

    # resaltados
    for p in PARTS:
        set_hl(p, hl(p, t))
    set_hl('pawls', hl('pawls', t))
    if t < 36.7:
        set_hl('cable0', hl('cables', t))
    else:
        # destello rojo del cable roto
        v = smr(t, 36.7, 36.8) * (1 - smr(t, 38.0, 38.4)) + 0.0
        m0 = MATS['cable0'].node_tree.nodes['Principled BSDF']
        c0, c1 = srgb(COL['cable']), srgb('#FF2A2A')
        m0.inputs['Base Color'].default_value = tuple(lerp(c0[i], c1[i], v) for i in range(3)) + (1,)
        m0.inputs['Emission Strength'].default_value = 0.0
    set_hl('rope', hl('rope', t))

    # diorama
    pz = plat_z(t)
    O['plat'].location = (0, 0, pz)
    paw = smr(t, 58.85, 59.0)
    for pw, sx in O['pawls']:
        pw.location = (sx * (1.1 + 0.18 * paw), 0, 1.65 - 0.15 * paw)
    wheel_top = 8.55 - 0.45
    hitch = pz + 1.45
    ropeL = wheel_top - hitch
    up, lo = O['ropeUp'], O['ropeLo']
    up.location = (0, 0, wheel_top)
    lo.location = (0, 0, hitch)
    if t < ROPE_CUT:
        up.scale = (1, 1, ropeL * 0.5)
        lo.scale = (1, 1, ropeL * 0.5)
        lo.rotation_euler = (0, 0, 0)
    else:
        u = clamp((t - ROPE_CUT) / 0.7)
        up.scale = (1, 1, max(lerp(ropeL * 0.5 - 0.1, 1.2, 1 - (1 - u) ** 3), 0.3))
        lo.scale = (1, 1, lerp(ropeL * 0.5 - 0.1, 1.0, 1 - (1 - u) ** 2))
        lo.rotation_euler = (math.radians(lerp(0, 70, 1 - (1 - u) ** 2)), 0, 0)
    O['dioWheel'].rotation_euler = (math.pi / 2, (pz - 0.35) / 0.45, 0)
    # el inventor levanta el sombrero
    hu = math.sin(clamp((t - 60.4) / 1.0) * math.pi)
    O['hat'].location = (0, 0, 1.42 * 1.05 + 0.4 * hu)
    for k, cr in enumerate(O['crowd']):
        j = max(0.0, math.sin(clamp((t - 60.35 - k * 0.08) / 0.5) * math.pi)) + \
            max(0.0, math.sin(clamp((t - 60.9 - k * 0.08) / 0.45) * math.pi)) * 0.7
        cr.location.z = 0.35 * j

    # cámara
    tgt, dist, az, el = cam_state(t)
    az += 1.2 * math.sin(t * 0.35)
    a, e = math.radians(az), math.radians(el)
    pos = Vector((tgt[0] + dist * math.sin(a) * math.cos(e),
                  tgt[1] - dist * math.cos(a) * math.cos(e),
                  tgt[2] + dist * math.sin(e)))
    cam = O['cam']
    cam.location = pos
    d = Vector(tgt) - pos
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()

# ------------------------------------------------------ pase de IDs (contorno)
def setup_idpass():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.use_persistent_data = False
    sc.display.render_aa = 'OFF'
    sc.render.dither_intensity = 0.0
    sh = sc.display.shading
    sh.light = 'FLAT'
    sh.color_type = 'OBJECT'
    sh.show_cavity = False
    sh.show_shadows = False
    sh.show_object_outline = False
    sh.show_specular_highlight = False
    sc.world.color = (0, 0, 0)
    sc.render.image_settings.color_mode = 'RGB'
    def lin(v):
        return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
    i = 0
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if o.name == 'ground':
            o.hide_render = True
            continue
        if 'NoLine' in [c.name for c in o.users_collection]:
            o.color = (1, 0, 1, 1)
            continue
        i += 1
        r, g, b = (i % 9) + 1, (i // 9) % 9 + 1, (i // 81) % 9 + 1
        o.color = (lin(r * 25 / 255), lin(g * 25 / 255), lin(b * 25 / 255), 1)

# ------------------------------------------------------------- etiquetas 3D
def anchor_points():
    R = O['roots']
    def at(name, local):
        return R[name].matrix_world @ Vector(local)
    c = O['centers']
    out = {
        'cab': at('cab', (-0.6, -1.0, 1.8)),
        'cabBottom': at('cab', (0.0, -0.6, -0.05)),
        'cables': at('cables', (0 - c['cables'][0], -0.45, 3.0)),
        'pulley': at('pulley', (-0.4, -0.6, 0.6)),
        'motor': at('motor', (0.0, 0.4, 0.5)),
        'cw': at('cw', (0.3, -0.5, 2.0)),
        'rails': at('rails', (-1.38 - 0.6, -0.1, -1.0)),
        'railsB': at('rails', (-1.38 - 0.6, -0.1, 0.0)),
        'brakes': at('brakes', (1.24, -0.25, 0.0)),
        'sensor': at('sensor', (-0.2, -0.2, 18.6 - 9.5)),
        'broken': O['stub'].matrix_world @ Vector((0, 0, 0.6)),
        'cablesTop': at('cables', (0 - c['cables'][0], -0.45, PZ - 12 - 1.5)),
        'plat': O['plat'].matrix_world @ Vector((1.2, -0.9, 0.0)),
        'inventor': O['inventor'].matrix_world @ Vector((0, 0, 1.6)),
        'rope': O['ropeUp'].matrix_world @ Vector((0, 0, -0.6)),
        'pawl': O['pawls'][1][0].matrix_world @ Vector((0, 0, 0)),
    }
    return out

def project_all():
    sc = bpy.context.scene
    data = []
    for f in range(NFRAMES):
        t = f / FPS
        apply(t)
        pts = anchor_points()
        fr = {}
        for k, v in pts.items():
            p = world_to_camera_view(sc, O['cam'], v)
            fr[k] = [round(p.x * W, 1), round((1 - p.y) * H, 1), round(p.z, 2)]
        data.append(fr)
    return data

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    mode = argv[0]
    build()
    sc = bpy.context.scene
    if mode == 'anchors':
        json.dump(project_all(), open(argv[1], 'w'))
    elif mode == 'still':
        t = float(argv[2])
        if len(argv) > 3:
            sc.render.resolution_percentage = int(argv[3])
        apply(t)
        sc.render.filepath = argv[1]
        bpy.ops.render.render(write_still=True)
    elif mode == 'render':
        if os.environ.get('PCT'):
            sc.render.resolution_percentage = int(os.environ['PCT'])
        if os.environ.get('SPP'):
            sc.cycles.samples = int(os.environ['SPP'])
        if os.environ.get('THREADS'):
            sc.render.threads_mode = 'FIXED'
            sc.render.threads = int(os.environ['THREADS'])
        out, a, b = argv[1], int(argv[2]), int(argv[3])
        step = int(argv[4]) if len(argv) > 4 else 1
        os.makedirs(out, exist_ok=True)
        for f in range(a, b, step):
            fn = os.path.join(out, f'{f:05d}.png')
            if os.path.exists(fn):
                continue
            apply(f / FPS)
            sc.render.filepath = fn + '.tmp.png'
            bpy.ops.render.render(write_still=True)
            os.replace(fn + '.tmp.png', fn)
    elif mode in ('idrender', 'idstill'):
        setup_idpass()
        if mode == 'idstill':
            apply(float(argv[2]))
            sc.render.filepath = argv[1]
            bpy.ops.render.render(write_still=True)
        else:
            out, a, b = argv[1], int(argv[2]), int(argv[3])
            step = int(argv[4]) if len(argv) > 4 else 1
            os.makedirs(out, exist_ok=True)
            for f in range(a, b, step):
                fn = os.path.join(out, f'{f:05d}.png')
                if os.path.exists(fn):
                    continue
                apply(f / FPS)
                sc.render.filepath = fn + '.tmp.png'
                bpy.ops.render.render(write_still=True)
                os.replace(fn + '.tmp.png', fn)
    elif mode == 'save':
        apply(float(argv[2]))
        bpy.ops.wm.save_as_mainfile(filepath=argv[1])
