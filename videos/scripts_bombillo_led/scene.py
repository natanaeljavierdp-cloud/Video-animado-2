"""Bombillo LED - escena Workbench. Uso: python scene.py START END [test]"""
import bpy, bmesh, math, sys, json, time, os
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

OUT = '/tmp/claude-0/s/974805068475/scratchpad'
FPS = 24
NF = 240

def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexcol(h, a=1.0):
    h = h.lstrip('#')
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

# ---------------------------------------------------------------- limpiar
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

MATS = {}
def mat(name, hx, metal=0.0, rough=0.5, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = hexcol(hx, alpha)
    m.metallic = metal
    m.roughness = rough
    if alpha < 1:
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    MATS[name] = m
    return m

mat('silver', '#C9CED6', 0.9, 0.28)
mat('brass', '#D2A646', 0.9, 0.3)
mat('black', '#151719', 0.0, 0.45)
mat('white', '#EEEEEA', 0.0, 0.42)
mat('alu', '#9AA1AA', 0.85, 0.35)
mat('alu2', '#BCC3CC', 0.85, 0.3)
mat('led', '#E0B21A', 0.1, 0.3)
mat('ledbase', '#F4F1E6', 0.0, 0.4)
mat('pcb', '#1F7A3A', 0.0, 0.45)
mat('chip', '#1A1A1C', 0.0, 0.35)
mat('cap', '#1E2B3E', 0.1, 0.35)
mat('copper', '#C7743A', 0.9, 0.3)
mat('beige', '#D9C49A', 0.0, 0.5)
mat('dome', '#F2F2F0', 0.0, 0.15, 0.42)

PIECES = {}
def piece(name):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    PIECES[name] = e
    return e

ALL = []
def finish(o, parent, m, bevel=0.012, smooth=True, seg=2):
    o.data.materials.clear()
    o.data.materials.append(MATS[m])
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
    if smooth and o.type == 'MESH':
        o.data.shade_smooth()
        try:
            o.data.set_sharp_from_angle(angle=math.radians(40))
        except Exception:
            pass
    # parent conservando posición
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()
    ALL.append(o)
    return o

def cyl(r, h, z0, parent, m, verts=48, loc=(0, 0), bevel=0.01, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h,
                                        location=(loc[0], loc[1], z0 + h / 2))
    o = bpy.context.object
    if rot:
        o.rotation_euler = rot
    return finish(o, parent, m, bevel)

def cone(r1, r2, h, z0, parent, m, verts=64, bevel=0.01):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h,
                                    location=(0, 0, z0 + h / 2))
    return finish(bpy.context.object, parent, m, bevel)

def box(sx, sy, sz, loc, parent, m, bevel=0.006, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, parent, m, bevel, smooth=False)

def torus(R, r, loc, parent, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48,
                                     minor_segments=12, location=loc, rotation=rot)
    return finish(bpy.context.object, parent, m, 0)

# ---------------------------------------------------------------- contacto inferior
P = piece('contact')
cyl(0.075, 0.05, -0.03, P, 'brass', 32, bevel=0.015)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, 0, -0.03), segments=24, ring_count=12)
o = bpy.context.object; o.scale = (1, 1, 0.45); finish(o, P, 'brass', 0)
cyl(0.165, 0.06, 0.0, P, 'black', 48, bevel=0.012)

# ---------------------------------------------------------------- casquillo de rosca
P = piece('base')
cyl(0.245, 0.48, 0.06, P, 'silver', 64, bevel=0.012)
for i in range(6):
    z = 0.12 + i * 0.07
    torus(0.248, 0.03, (0, 0, z), P, 'silver', rot=(math.radians(3.5), 0, 0))
cyl(0.265, 0.03, 0.53, P, 'silver', 64, bevel=0.008)

# ---------------------------------------------------------------- carcasa plástico blanca
P = piece('housing')
cone(0.285, 0.5, 0.58, 0.55, P, 'white', 72, bevel=0.02)
torus(0.5, 0.022, (0, 0, 1.12), P, 'white')

# ---------------------------------------------------------------- disipador con aletas
P = piece('heatsink')
cyl(0.525, 0.13, 1.12, P, 'alu', 72, bevel=0.015)
for i in range(18):
    a = i / 18 * math.tau
    r = 0.5
    box(0.16, 0.026, 0.36, (math.cos(a) * r, math.sin(a) * r, 1.06), P, 'alu',
        bevel=0.008, rot=(0, 0, a))

# ---------------------------------------------------------------- placa LED
P = piece('ledplate')
cyl(0.46, 0.04, 1.25, P, 'alu2', 72, bevel=0.01)
cyl(0.44, 0.006, 1.29, P, 'ledbase', 72, bevel=0.002)
LEDS = []
for i in range(10):
    a = i / 10 * math.tau
    LEDS.append(box(0.1, 0.075, 0.035, (math.cos(a) * 0.31, math.sin(a) * 0.31, 1.31), P, 'led',
                    bevel=0.008, rot=(0, 0, a)))
for i in range(4):
    a = i / 4 * math.tau + 0.4
    LEDS.append(box(0.1, 0.075, 0.035, (math.cos(a) * 0.13, math.sin(a) * 0.13, 1.31), P, 'led',
                    bevel=0.008, rot=(0, 0, a)))

# ---------------------------------------------------------------- cúpula difusora
P = piece('dome')
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.64)
cz = 1.29 + math.sqrt(0.64 ** 2 - 0.47 ** 2)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z + cz < 1.285], context='VERTS')
me = bpy.data.meshes.new('dome'); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new('domeM', me); sc.collection.objects.link(o)
o.location = (0, 0, cz)
sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.025
finish(o, P, 'dome', 0)
DOME = o
torus(0.47, 0.018, (0, 0, 1.29), P, 'white')

# ---------------------------------------------------------------- driver (cara de componentes hacia -Y local)
P = piece('driver')
DRV_C = Vector((0, 0, 0.78))
pcb = box(0.34, 0.025, 0.56, DRV_C, P, 'pcb', bevel=0.006)
DRIVER_OBJS = [pcb]
def dz(x, z):
    return (DRV_C.x + x, DRV_C.y, DRV_C.z + z)
fy = DRV_C.y - 0.0125
# chips negros
DRIVER_OBJS.append(box(0.11, 0.03, 0.08, (DRV_C.x - 0.07, fy - 0.015, DRV_C.z + 0.13), P, 'chip', 0.004))
DRIVER_OBJS.append(box(0.08, 0.025, 0.06, (DRV_C.x + 0.08, fy - 0.0125, DRV_C.z - 0.17), P, 'chip', 0.004))
DRIVER_OBJS.append(box(0.07, 0.03, 0.07, (DRV_C.x - 0.08, fy - 0.015, DRV_C.z - 0.15), P, 'chip', 0.004))
for k in range(4):  # patitas
    for s in (-1, 1):
        DRIVER_OBJS.append(box(0.012, 0.01, 0.022, (DRV_C.x - 0.105 + k * 0.023, fy - 0.006, DRV_C.z + 0.13 + s * 0.05), P, 'silver', 0))
# condensador electrolítico
c = cyl(0.058, 0.2, 0, P, 'cap', 32, loc=(0, 0), bevel=0.012)
c.location = (DRV_C.x + 0.075, fy - 0.065, DRV_C.z + 0.02 - 0.1 + 0.1)
DRIVER_OBJS.append(c)
c2 = cyl(0.05, 0.012, 0, P, 'silver', 32, bevel=0.004)
c2.location = (DRV_C.x + 0.075, fy - 0.065, DRV_C.z + 0.02 + 0.1 + 0.106)
DRIVER_OBJS.append(c2)
# bobina
DRIVER_OBJS.append(torus(0.05, 0.022, (DRV_C.x - 0.065, fy - 0.035, DRV_C.z - 0.02), P, 'copper', rot=(math.pi / 2, 0, 0)))
b = cyl(0.03, 0.03, 0, P, 'black', 24, bevel=0.004, rot=(math.pi / 2, 0, 0))
b.location = (DRV_C.x - 0.065, fy - 0.035, DRV_C.z - 0.02)
DRIVER_OBJS.append(b)
# resistencias
for k in range(2):
    r = cyl(0.012, 0.06, 0, P, 'beige', 16, bevel=0.004, rot=(0, math.pi / 2, 0))
    r.location = (DRV_C.x + 0.06, fy - 0.014, DRV_C.z - 0.1 - k * 0.11 + 0.0)
    DRIVER_OBJS.append(r)
# cables de cobre (arriba hacia LEDs y abajo hacia casquillo)
def wire(pts, parent):
    cu = bpy.data.curves.new('w', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.011; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('wire', cu); sc.collection.objects.link(o)
    o.data.materials.append(MATS['copper'])
    o.parent = parent; ALL.append(o)
    return o
for s in (-1, 1):
    x = DRV_C.x + s * 0.09
    DRIVER_OBJS.append(wire([(x, DRV_C.y, DRV_C.z + 0.27), (x + s * 0.02, DRV_C.y, DRV_C.z + 0.38), (x + s * 0.05, DRV_C.y, DRV_C.z + 0.47)], P))
    DRIVER_OBJS.append(wire([(x * 0.6, DRV_C.y, DRV_C.z - 0.27), (x * 0.4, DRV_C.y, DRV_C.z - 0.37), (x * 0.2, DRV_C.y, DRV_C.z - 0.48)], P))

ALL_OBJS = list(ALL)

# ---------------------------------------------------------------- animación de piezas
def smooth(t):
    t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def ease_out(t):
    t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def ease_in_out(t):
    t = min(max(t, 0), 1); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2

# desplazamiento en vista explotada
EXPL = {
    'contact': Vector((0, 0, -1.05)),
    'base': Vector((0, 0, -0.62)),
    'housing': Vector((0, 0, 0.0)),
    'driver': Vector((0.95, 0.12, -0.05)),
    'heatsink': Vector((0, 0, 0.5)),
    'ledplate': Vector((0, 0, 0.98)),
    'dome': Vector((0, 0, 1.55)),
}
ORDER_OUT = ['dome', 'ledplate', 'heatsink', 'driver', 'base', 'contact', 'housing']
# llegada (clic) al rearmar
SNAP = {'driver': 200, 'base': 205, 'contact': 209, 'heatsink': 213, 'ledplate': 218, 'dome': 223, 'housing': 223}
SNAP0 = {'driver': 190, 'base': 193, 'contact': 196, 'heatsink': 199, 'ledplate': 202, 'dome': 205, 'housing': 205}
SPIN = {'contact': 0.9, 'base': -0.7, 'housing': 0.35, 'driver': 0.0, 'heatsink': -0.5, 'ledplate': 0.6, 'dome': -0.45}

def explode_amount(name, f):
    k = ORDER_OUT.index(name)
    t0 = 12 + k * 3
    a = ease_out((f - t0) / 44.0)
    if f >= 190:
        s1 = SNAP[name]; s0 = SNAP0[name]
        a = 1 - ease_in_out((f - s0) / (s1 - s0)) if f < s1 else 0.0
        if f < s0:
            a = 1.0
    return a

# ---------------------------------------------------------------- cámara
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 50; cam_d.sensor_fit = 'AUTO'; cam_d.sensor_width = 36
cam_d.clip_start = 0.05; cam_d.clip_end = 100
CAM = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(CAM); sc.camera = CAM
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 2.8

def driver_pos(f):
    return DRV_C + EXPL['driver'] * explode_amount('driver', f)

# claves: frame, az, el, dist, target
KEYS = [
    (0, -18, 11, 4.9, (0, 0, 1.05)),
    (30, -30, 13, 7.8, (0.05, 0, 1.5)),
    (66, -46, 14, 10.2, (0.2, 0, 1.68)),
    (96, -58, 9, 4.8, 'drv'),
    (128, -66, 8, 3.35, 'drv'),
    (150, -70, 9, 3.15, 'drv'),
    (170, -80, 12, 9.4, (0.25, 0, 1.62)),
    (204, -90, 12, 6.6, (0.05, 0, 1.25)),
    (226, -101, 11, 4.9, (0, 0, 1.08)),
    (239, -108, 11, 4.5, (0, 0, 1.08)),
]

def key_vals(k, f):
    tgt = k[4]
    if tgt == 'drv':
        p = driver_pos(f)
        tgt = (p.x, p.y, p.z)
    return [k[1], k[2], k[3], tgt[0], tgt[1], tgt[2]]

def cam_params(f):
    # interpolación Catmull-Rom (movimiento continuo, sin paradas)
    for i in range(len(KEYS) - 1):
        if KEYS[i][0] <= f <= KEYS[i + 1][0]:
            break
    i0 = max(i - 1, 0); i3 = min(i + 2, len(KEYS) - 1)
    f0, f1 = KEYS[i][0], KEYS[i + 1][0]
    t = (f - f0) / (f1 - f0)
    P0, P1, P2, P3 = (key_vals(KEYS[j], f) for j in (i0, i, i + 1, i3))
    out = []
    for a, b, c, d in zip(P0, P1, P2, P3):
        out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return out

def place_camera(f):
    az, el, dist, tx, ty, tz = cam_params(f)
    az, el = math.radians(az), math.radians(el)
    tgt = Vector((tx, ty, tz))
    pos = tgt + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * dist
    CAM.location = pos
    d = tgt - pos
    CAM.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.focus_distance = dist
    cam_d.dof.aperture_fstop = 1.4 if dist < 3.5 else 2.8
    return az, dist, tgt

def lit_amount(f):
    return smooth((f - 167) / 4.0)

def apply_frame(f):
    az, dist, tgt = place_camera(f)
    for name, e in PIECES.items():
        a = explode_amount(name, f)
        e.location = EXPL[name] * a
        rz = 0.0
        if name == 'driver':
            # gira flotando y, de cerca, presenta su cara de componentes a la cámara
            face = az + math.pi / 2  # cara -Y local hacia la cámara
            wob = 0.25 * math.sin(f / 24 * 1.7)
            rz = (face + wob) * smooth(a * 1.5) if a > 0 else 0.0
            e.location = e.location + DRV_C - Matrix.Rotation(rz, 3, 'Z') @ DRV_C
        else:
            rz = SPIN[name] * a * (f / 24.0)
        e.rotation_euler = (0, 0, rz)
    bpy.context.view_layer.update()
    return az, dist, tgt

# ---------------------------------------------------------------- render setup
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.view_layers[0].use_pass_z = True
sh = sc.display.shading
sc.display.render_aa = '8'

def setup_A(f):
    sc.render.resolution_percentage = 100
    sh.light = 'STUDIO'
    try:
        sh.studio_light = 'Default'
    except Exception:
        pass
    sh.color_type = 'MATERIAL'
    sh.show_specular_highlight = True
    sh.show_shadows = True; sh.shadow_intensity = 0.55
    sc.display.light_direction = (0.45, -0.35, 0.82)
    sc.display.shadow_shift = 0.05
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor = 0.6; sh.curvature_valley_factor = 0.6
    sh.show_object_outline = False
    cam_d.dof.use_dof = True
    lit = lit_amount(f)
    # LEDs encendidos: color cálido brillante; cúpula se vuelve cálida
    MATS['led'].diffuse_color = tuple(a * (1 - lit) + b * lit for a, b in zip(hexcol('#E0B21A'), hexcol('#FFF2B0')))
    MATS['dome'].diffuse_color = tuple(a * (1 - lit) + b * lit for a, b in zip(hexcol('#F2F2F0', 0.42), hexcol('#FFF8E0', 0.86)))
    sc.view_layers[0].use_pass_z = True
    sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth = '16'
    sc.render.image_settings.exr_codec = 'ZIP'
    for o in ALL_OBJS:
        o.hide_render = False

GLOW_DRIVER = (0.0, 0.0, 1.0, 1)
def setup_B(f):
    sc.render.resolution_percentage = 50
    sh.light = 'FLAT'; sh.color_type = 'OBJECT'
    sh.show_specular_highlight = False; sh.show_shadows = False; sh.show_cavity = False
    cam_d.dof.use_dof = False
    lit = lit_amount(f)
    for o in ALL_OBJS:
        o.color = (0, 0, 0, 1)
    for o in DRIVER_OBJS:
        o.color = GLOW_DRIVER
    for o in LEDS:
        o.color = (lit, lit * 0.82, lit * 0.25, 1)
    DOME.hide_render = lit < 0.01
    DOME.color = (0.45 * lit, 0.36 * lit, 0.12 * lit, 1)
    sc.view_layers[0].use_pass_z = False
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.color_mode = 'RGB'

def proj(p):
    v = world_to_camera_view(sc, CAM, Vector(p))
    return [v.x, 1 - v.y, v.z]

def frame_info(f, az, dist, tgt):
    dp = driver_pos(f)
    rot = PIECES['driver'].matrix_world
    info = {
        'f': f, 'az': az, 'dist': dist,
        'center': proj(tgt),
        'bulb': proj((0, 0, 1.15)),
        'floor': proj((0, 0, -1.35)),
        'floor_c': proj((tgt.x, tgt.y, -1.35)),
        'drv': proj(rot @ DRV_C),
        'drv_top': proj(rot @ (DRV_C + Vector((0, 0, 0.33)))),
        'drv_bot': proj(rot @ (DRV_C + Vector((0, 0, -0.33)))),
        'drv_side': proj(rot @ (DRV_C + Vector((0.2, -0.05, 0.12)))),
        'base_top': proj(PIECES['base'].matrix_world @ Vector((0, 0, 0.58))),
        'contact': proj(PIECES['contact'].matrix_world @ Vector((0, 0, -0.06))),
        'leds': proj(PIECES['ledplate'].matrix_world @ Vector((0, 0, 1.31))),
        'lit': lit_amount(f),
        'expl': explode_amount('ledplate', f),
    }
    return info

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    start, end = int(argv[0]), int(argv[1])
    frames = range(start, end)
    if len(argv) > 2 and argv[2] == 'test':
        frames = [int(x) for x in argv[3].split(',')]
    infos = {}
    jpath = f'{OUT}/work/cam.json'
    if os.path.exists(jpath):
        infos = json.load(open(jpath))
    times = []
    for f in frames:
        t = time.time()
        az, dist, tgt = apply_frame(f)
        setup_A(f)
        sc.render.filepath = f'{OUT}/frames_a/a_{f:04d}.exr'
        bpy.ops.render.render(write_still=True)
        ta = time.time() - t
        setup_B(f)
        sc.render.filepath = f'{OUT}/frames_b/b_{f:04d}.png'
        bpy.ops.render.render(write_still=True)
        DOME.hide_render = False
        infos[str(f)] = frame_info(f, az, dist, tgt)
        times.append((f, ta, time.time() - t))
        print(f'FRAME {f} A={ta:.2f}s total={time.time()-t:.2f}s', flush=True)
        json.dump(infos, open(jpath, 'w'))
    json.dump(times, open(f'{OUT}/work/times_{start}_{end}.json', 'w'))
