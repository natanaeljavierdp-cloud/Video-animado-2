# Por Dentro 21 - Licuadora. Escena Blender (Workbench) + render cuadro a cuadro.
# Uso: python scene.py <frame_start> <frame_end> [test]
import bpy, bmesh, math, random, json, os, sys, time
from mathutils import Vector, Matrix, Euler

FPS = 24
DUR = 55.954
NFR = int(math.ceil(DUR * FPS))  # 1343
OUT = '/tmp/claude-0/s/995693761875/scratchpad/frames'
os.makedirs(OUT, exist_ok=True)
random.seed(21)

def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexc(h, a=1.0):
    h = h.lstrip('#')
    return (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), a)

# ---------------- escena ----------------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.display.render_aa = '5'
sc.display.matcap_ssao_samples = 6
sc.view_settings.exposure = 0.4
sh = sc.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.45
sh.show_cavity = True
sh.cavity_type = 'SCREEN'
sh.cavity_ridge_factor = 0.6
sh.cavity_valley_factor = 0.8
sh.show_object_outline = True
sh.object_outline_color = (0.0, 0.0, 0.0)
sh.show_specular_highlight = False
sc.display.light_direction = (0.35, -0.45, 0.82)

MATS = {}
def mat(name, hx, a=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = hexc(hx, a)
    if a < 1.0:
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    MATS[name] = m
    return m

def finish(bm, name, m, loc=(0, 0, 0), parent=None, sharp=35):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    try:
        me.set_sharp_from_angle(angle=math.radians(sharp))
    except Exception:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = loc
    if parent:
        ob.parent = parent
    return ob

def bevel_all(bm, w, seg=3):
    if w > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=w, segments=seg, affect='EDGES', profile=0.5, clamp_overlap=True)

def rbox(name, dims, loc, m, bev=0.02, parent=None, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]; v.co.y *= dims[1]; v.co.z *= dims[2]
    bevel_all(bm, bev, seg)
    return finish(bm, name, m, loc, parent)

def cyl(name, r, h, loc, m, r2=None, seg=40, bev=0.01, parent=None, z0=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=(r if r2 is None else r2), depth=h)
    if z0:
        for v in bm.verts:
            v.co.z += h / 2
    bevel_all(bm, bev, 2)
    return finish(bm, name, m, loc, parent)

def torus(name, R, r, loc, m, parent=None, rot=None, seg=48, mseg=12):
    bm = bmesh.new()
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(mseg):
            b = 2 * math.pi * j / mseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(mseg):
            a = verts[i][j]; b = verts[(i + 1) % seg][j]; c = verts[(i + 1) % seg][(j + 1) % mseg]; d = verts[i][(j + 1) % mseg]
            bm.faces.new((a, b, c, d))
    if rot:
        bmesh.ops.rotate(bm, verts=list(bm.verts), cent=(0, 0, 0), matrix=Matrix.Rotation(rot[1], 3, rot[0]))
    return finish(bm, name, m, loc, parent, sharp=80)

def sphere(name, r, loc, m, scale=(1, 1, 1), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    for v in bm.verts:
        v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return finish(bm, name, m, loc, parent, sharp=80)

def empty(name, parent=None):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e

# ---------------- materiales ----------------
M = dict(
    red=mat('rojo', '#E3122B'), red_d=mat('rojo_osc', '#A50F22'), white=mat('boton', '#F4F6FA'),
    copper=mat('cobre', '#C8732E'), silver=mat('plata', '#C9D1DB'), dgray=mat('gris_motor', '#3C434D'),
    fan=mat('vent_azul', '#1D6FE0'), black=mat('acople_negro', '#141517'), green=mat('acople_verde', '#22C55E'),
    green2=mat('acople_verde2', '#22C55E'),
    steel=mat('acero', '#D3DAE3'), steel_up=mat('acero_arriba', '#D3DAE3'), steel_dn=mat('acero_abajo', '#D3DAE3'),
    edge=mat('filo_amarillo', '#FFD60A'), jar=mat('vaso', '#8FD3FF', 0.26), lid=mat('tapa', '#1E5BD6'),
    cap=mat('tapon', '#22D3EE'), gasket=mat('empaque', '#14B8A6'), collar=mat('rosca', '#B5122A'),
    floor=mat('piso', '#182234'), grid=mat('reja', '#2A4766'), ring=mat('aro_piso', '#2B7FA3'),
    yellow=mat('resalte', '#FFD60A'), feet=mat('patas', '#5A0C16'), cord=mat('cable', '#2A3442'),
    ice=mat('hielo', '#7FE3FF', 0.92), straw=mat('fresa', '#E8183A'), leaf=mat('hoja', '#2BB34A'),
    banana=mat('guineo', '#FFD84D'), smoothie=mat('batido', '#F27BB2', 0.94), brush=mat('escobilla', '#2E3540'),
)

# ---------------- piso ----------------
G_floor = empty('G_floor')
cyl('piso', 3.4, 0.04, (0, 0, -0.10), M['floor'], seg=96, bev=0.0, parent=G_floor)
bm = bmesh.new()
step = 0.4
k = -8
while k <= 8:
    c = k * step
    L = math.sqrt(max(3.3 ** 2 - c * c, 0))
    if L > 0.05:
        for (x0, y0, x1, y1) in ((c - 0.006, -L, c + 0.006, L), (-L, c - 0.006, L, c + 0.006)):
            vs = [bm.verts.new((x0, y0, -0.078)), bm.verts.new((x1, y0, -0.078)), bm.verts.new((x1, y1, -0.078)), bm.verts.new((x0, y1, -0.078))]
            bm.faces.new(vs)
    k += 1
finish(bm, 'reja', M['grid'], parent=G_floor)
torus('aro_piso', 3.4, 0.025, (0, 0, -0.08), M['ring'], parent=G_floor, seg=128, mseg=8)

# ---------------- grupos (empties en el origen, se desplazan) ----------------
G = {n: empty('G_' + n) for n in ['cap', 'lid', 'jar', 'blades', 'gasket', 'collar', 'cupup', 'cuplow', 'basecut', 'basequart', 'motor', 'fan']}
S_blades = empty('S_blades', G['blades'])
S_cupup = empty('S_cupup', G['cupup'])
S_rotor = empty('S_rotor', G['motor'])
S_fan = empty('S_fan', G['fan'])
S_cuplow = empty('S_cuplow', G['cuplow'])

# ---------------- base (carcasa hueca con corte de un cuarto) ----------------
def base_shell():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 1.5; v.co.y *= 1.5; v.co.z *= 1.1; v.co.z += 0.55
    # ligera forma conica
    for v in bm.verts:
        if v.co.z > 0.6:
            v.co.x *= 0.92; v.co.y *= 0.92
    bevel_all(bm, 0.12, 4)
    me = bpy.data.meshes.new('base_tmp'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('base_tmp', me); sc.collection.objects.link(ob)
    return ob

def boolean(target, cutter, op):
    mod = target.modifiers.new('b', 'BOOLEAN')
    mod.operation = op
    mod.object = cutter
    mod.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    target.modifiers.clear()
    old = target.data
    target.data = me
    bpy.data.meshes.remove(old)

def cutter_box(name, dims, loc):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * dims[0] + loc[0]; v.co.y = v.co.y * dims[1] + loc[1]; v.co.z = v.co.z * dims[2] + loc[2]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob

shell = base_shell()
inner = cutter_box('inner', (1.30, 1.30, 0.96), (0, 0, 0.56))
boolean(shell, inner, 'DIFFERENCE')
hole = cutter_box('hole', (0.2, 0.2, 0.3), (0, 0, 1.05))
boolean(shell, hole, 'DIFFERENCE')
quart = shell.copy(); quart.data = shell.data.copy(); sc.collection.objects.link(quart)
qbox = cutter_box('qbox', (1.0, 1.0, 1.4), (0.5, -0.5, 0.55))
boolean(shell, qbox, 'DIFFERENCE')
boolean(quart, qbox, 'INTERSECT')
for ob, nm, par in ((shell, 'base_corte', G['basecut']), (quart, 'base_cuarto', G['basequart'])):
    ob.name = nm
    ob.data.materials.clear(); ob.data.materials.append(M['red'])
    try:
        ob.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception:
        pass
    ob.parent = par
for o in (inner, hole, qbox):
    bpy.data.objects.remove(o)
# botones blancos y perilla en el frente izquierdo
for i, x in enumerate((-0.52, -0.30)):
    rbox('boton%d' % i, (0.14, 0.06, 0.10), (x, -0.70, 0.36), M['white'], bev=0.025, parent=G['basecut'])
cyl('perilla', 0.1, 0.07, (-0.42, -0.70, 0.68), M['white'], seg=32, bev=0.02, parent=G['basecut']).rotation_euler = (math.pi / 2, 0, 0)
rbox('marca_perilla', (0.025, 0.02, 0.07), (-0.42, -0.745, 0.71), M['red_d'], bev=0.006, parent=G['basecut'])
rbox('panel', (0.62, 0.03, 0.56), (-0.36, -0.69, 0.52), M['red_d'], bev=0.03, parent=G['basecut'])
for i, (x, y) in enumerate(((-0.55, -0.55), (0.55, -0.55), (-0.55, 0.55), (0.55, 0.55))):
    cyl('pata%d' % i, 0.09, 0.08, (x, y, -0.02), M['feet'], seg=24, bev=0.015, parent=G['basecut'] if not (x > 0 and y < 0) else G['basequart'])
# cable trasero
bm = bmesh.new()
pts = [(0.3, 0.75, 0.15), (0.35, 1.1, 0.0), (0.5, 1.6, -0.03), (0.9, 2.2, -0.03), (1.4, 2.6, -0.03)]
prev = None
for i in range(len(pts) - 1):
    a = Vector(pts[i]); b = Vector(pts[i + 1])
    d = b - a
    c = (a + b) / 2
    seg_ob = cyl('cable%d' % i, 0.035, d.length + 0.03, c, M['cord'], seg=12, bev=0.0, parent=G['basecut'])
    seg_ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

# ---------------- motor ----------------
cyl('motor_tapa_inf', 0.38, 0.05, (0, 0, 0.33), M['dgray'], seg=40, bev=0.015, parent=G['motor'])
cyl('motor_tapa_sup', 0.38, 0.05, (0, 0, 0.87), M['dgray'], seg=40, bev=0.015, parent=G['motor'])
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2
    cyl('motor_poste%d' % i, 0.035, 0.52, (0.33 * math.cos(a), 0.33 * math.sin(a), 0.6), M['dgray'], seg=12, bev=0.0, parent=G['motor'])
    cyl('motor_pata%d' % i, 0.03, 0.27, (0.33 * math.cos(a), 0.33 * math.sin(a), 0.18), M['dgray'], seg=12, bev=0.0, parent=G['motor'])
# bobinas de campo (cobre) a los lados
for sgn in (-1, 1):
    rbox('bobina_campo%d' % (sgn > 0), (0.12, 0.34, 0.4), (sgn * 0.27, 0, 0.6), M['copper'], bev=0.05, parent=G['motor'])
    rbox('nucleo%d' % (sgn > 0), (0.05, 0.22, 0.44), (sgn * 0.205, 0, 0.6), M['dgray'], bev=0.012, parent=G['motor'])
# rotor (gira)
cyl('rotor', 0.15, 0.36, (0, 0, 0.6), M['dgray'], seg=32, bev=0.01, parent=S_rotor)
for i in range(3):
    torus('rotor_bobina%d' % i, 0.13, 0.035, (0, 0, 0.6), M['copper'], parent=S_rotor, rot=('X', math.pi / 2), seg=32, mseg=8).rotation_euler = (0, 0, i * math.pi / 3)
cyl('conmutador', 0.07, 0.08, (0, 0, 0.82), M['copper'], seg=20, bev=0.005, parent=S_rotor)
for i in range(6):
    a = i * math.pi / 3
    rbox('conm_barra%d' % i, (0.012, 0.012, 0.08), (0.072 * math.cos(a), 0.072 * math.sin(a), 0.82), M['dgray'], bev=0.0, parent=S_rotor)
cyl('eje_motor', 0.04, 1.0, (0, 0, 0.62), M['silver'], seg=16, bev=0.005, parent=S_rotor)
for sgn in (-1, 1):
    rbox('escobilla%d' % (sgn > 0), (0.07, 0.05, 0.05), (0, sgn * 0.11, 0.82), M['brush'], bev=0.01, parent=G['motor'])
    rbox('porta_escob%d' % (sgn > 0), (0.05, 0.08, 0.07), (0, sgn * 0.17, 0.82), M['dgray'], bev=0.01, parent=G['motor'])
# ventilador (azul) debajo del motor, gira con el eje
cyl('vent_cubo', 0.08, 0.08, (0, 0, 0.2), M['fan'], seg=24, bev=0.015, parent=S_fan)
for i in range(8):
    b = rbox('vent_aspa%d' % i, (0.22, 0.03, 0.08), (0, 0, 0), M['fan'], bev=0.012, parent=S_fan)
    a = i * math.pi / 4
    b.location = (0.17 * math.cos(a), 0.17 * math.sin(a), 0.2)
    b.rotation_euler = Euler((0.5, 0, a), 'ZXY')
    b.rotation_mode = 'ZXY'
    b.rotation_euler = (0.5, 0, a)
cyl('vent_aro', 0.30, 0.02, (0, 0, 0.16), M['fan'], seg=40, bev=0.0, parent=S_fan, r2=0.30)

# ---------------- acoples ----------------
def coupling(prefix, parent, z_body, z_teeth, offs, rim_mat):
    cyl(prefix + '_cuerpo', 0.17, 0.08, (0, 0, z_body), M['black'], seg=32, bev=0.012, parent=parent)
    for i in range(6):
        a = offs + i * math.pi / 3
        t = rbox(prefix + '_diente%d' % i, (0.09, 0.05, 0.06), (0.11 * math.cos(a), 0.11 * math.sin(a), z_teeth), M['black'], bev=0.008, parent=parent)
        t.rotation_euler = (0, 0, a)
    torus(prefix + '_borde', 0.17, 0.018, (0, 0, z_body), rim_mat, parent=parent, seg=40, mseg=8)

coupling('acople_inf', S_cuplow, 1.14, 1.21, 0.0, M['green'])
coupling('acople_sup', S_cupup, 1.28, 1.21, math.pi / 6, M['green2'])
cyl('eje_cuchillas', 0.035, 0.42, (0, 0, 1.45), M['silver'], seg=16, bev=0.0, parent=S_cupup)

# ---------------- rosca/base del vaso, empaque, cuchillas ----------------
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.6, radius2=0.58, depth=0.22)
bevel_all(bm, 0.03, 2)
col = finish(bm, 'rosca', M['collar'], (0, 0, 1.42), G['collar'])
for i in range(3):
    torus('rosca_hilo%d' % i, 0.598, 0.007, (0, 0, 1.36 + i * 0.05), M['red_d'], parent=G['collar'], seg=48, mseg=6)
cyl('rodamiento', 0.11, 0.18, (0, 0, 1.49), M['silver'], seg=24, bev=0.01, parent=G['blades'])
torus('empaque', 0.45, 0.032, (0, 0, 1.535), M['gasket'], parent=G['gasket'], seg=56, mseg=10)
cyl('cubo_cuchillas', 0.09, 0.08, (0, 0, 1.64), M['steel'], seg=24, bev=0.012, parent=S_blades)
cyl('tuerca', 0.05, 0.05, (0, 0, 1.70), M['steel'], seg=6, bev=0.008, parent=S_blades)
BLADES = []
EDGES = []
for i in range(4):
    up = (i % 2 == 0)
    piv = empty('piv_cuchilla%d' % i, S_blades)
    piv.location = (0, 0, 1.64)
    piv.rotation_mode = 'ZYX'
    piv.rotation_euler = (0, math.radians(-28 if up else 14), i * math.pi / 2)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * 0.34 + 0.22; v.co.y *= 0.075; v.co.z *= 0.014
        # punta mas angosta
        if v.co.x > 0.3:
            v.co.y *= 0.6
    bevel_all(bm, 0.006, 2)
    b = finish(bm, 'cuchilla%d' % i, M['steel_up' if up else 'steel_dn'], parent=piv)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * 0.30 + 0.24; v.co.y = v.co.y * 0.012 + 0.036; v.co.z = v.co.z * 0.018
    e = finish(bm, 'filo%d' % i, M['edge'], parent=piv)
    BLADES.append(b); EDGES.append(e)

# ---------------- vaso, asa, tapa, tapon ----------------
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.5, radius2=0.68, depth=2.1)
for v in bm.verts:
    v.co.z += 1.05 + 1.5
top = [f for f in bm.faces if f.normal.z > 0.9]
bmesh.ops.delete(bm, geom=top, context='FACES')
bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.035)
jar_ob = finish(bm, 'vaso', M['jar'], parent=G['jar'], sharp=50)
# marcas de medida (cian, finas)
for i in range(4):
    z = 1.95 + i * 0.35
    rbox('marca%d' % i, (0.16, 0.01, 0.018), (-0.25, -0.53 - (z - 1.5) * 0.077, z), M['cap'], bev=0.0, parent=G['jar']).rotation_euler = (math.atan(0.077) * -1, 0, 0)
bm = bmesh.new()
R, r = 0.42, 0.065
seg, mseg = 32, 10
rings = []
for i in range(seg + 1):
    a = -math.pi / 2 + math.pi * i / seg
    ring = []
    for j in range(mseg):
        b = 2 * math.pi * j / mseg
        x = (R + r * math.cos(b)) * math.cos(a)
        z = (R + r * math.cos(b)) * math.sin(a)
        y = r * math.sin(b)
        ring.append(bm.verts.new((x, y, z)))
    rings.append(ring)
for i in range(seg):
    for j in range(mseg):
        bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % mseg], rings[i][(j + 1) % mseg]))
finish(bm, 'asa', M['jar'], (0.64, 0, 2.6), G['jar'], sharp=80)
cyl('tapa', 0.72, 0.12, (0, 0, 3.66), M['lid'], seg=48, bev=0.03, parent=G['lid'])
cyl('tapa_borde', 0.66, 0.08, (0, 0, 3.57), M['lid'], seg=48, bev=0.0, parent=G['lid'])
cyl('tapon', 0.2, 0.16, (0, 0, 3.78), M['cap'], seg=32, bev=0.03, parent=G['cap'])
# batido (crece desde el fondo)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.46, radius2=0.6, depth=1.6)
for v in bm.verts:
    v.co.z += 0.8
smoothie = finish(bm, 'batido', M['smoothie'], (0, 0, 1.53), G['jar'], sharp=50)

# ---------------- anillos de resalte amarillos ----------------
HL = {
    'motor': torus('resalte_motor', 0.52, 0.022, (0, 0, 0.6), M['yellow'], parent=G['motor'], seg=64, mseg=8),
    'fan': torus('resalte_vent', 0.36, 0.02, (0, 0, 0.2), M['yellow'], parent=G['fan'], seg=64, mseg=8),
    'cup': torus('resalte_acople', 0.25, 0.018, (0, 0, 1.21), M['yellow'], parent=G['cuplow'], seg=64, mseg=8),
}

# ---------------- comida ----------------
FOOD = []
def ice_cube(name, s, parent):
    return rbox(name, (s, s, s), (0, 0, 0), M['ice'], bev=s * 0.18, parent=parent)

# hielo del gancho
HOOK_ICE = []
hook_rest = [(-0.26, -0.14, 1.70), (-0.22, 0.18, 1.70), (0.02, -0.26, 1.74), (-0.10, -0.05, 1.92), (0.15, 0.22, 1.86)]
for i, p in enumerate(hook_rest):
    o = ice_cube('hielo_g%d' % i, 0.17, G['jar'])
    o.rotation_euler = (random.uniform(-.4, .4), random.uniform(-.4, .4), random.uniform(0, 3))
    HOOK_ICE.append(dict(ob=o, rest=Vector(p), t0=0.15 + i * 0.42, rot=o.rotation_euler.copy()))
SHARDS = []
for i in range(9):
    o = ice_cube('esquirla%d' % i, random.uniform(0.05, 0.085), G['jar'])
    d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.2, 1.0))).normalized()
    SHARDS.append(dict(ob=o, d=d, sp=random.uniform(0.25, 0.45), spin=Vector((random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(-3, 3)))))

# fruta para escenas 5-7
FRUIT = []
def strawberry(name):
    piv = empty(name, G['jar'])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=0.1)
    for v in bm.verts:
        if v.co.z < 0:
            f = 1 + v.co.z / 0.1 * 0.55
            v.co.x *= f; v.co.y *= f
            v.co.z *= 1.35
    finish(bm, name + '_c', M['straw'], parent=piv, sharp=80)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.085, radius2=0.01, depth=0.04)
    for v in bm.verts:
        v.co.z += 0.1
    finish(bm, name + '_h', M['leaf'], parent=piv)
    return piv
def banana(name):
    piv = empty(name, G['jar'])
    cyl(name + '_c', 0.085, 0.045, (0, 0, 0), M['banana'], seg=24, bev=0.012, parent=piv)
    return piv
kinds = ['f', 'b', 'i'] * 6
for i, kd in enumerate(kinds[:17]):
    if kd == 'f':
        o = strawberry('fresa%d' % i)
    elif kd == 'b':
        o = banana('guineo%d' % i)
    else:
        o = ice_cube('hielo_f%d' % i, 0.15, G['jar'])
    ang = random.uniform(0, 2 * math.pi)
    rr = random.uniform(0.08, 0.36)
    rest = Vector((rr * math.cos(ang), rr * math.sin(ang), 1.68 + (i % 4) * 0.1 + random.uniform(0, 0.05)))
    FRUIT.append(dict(ob=o, rest=rest, t0=24.25 + i * 0.05, s0=random.random(), th0=random.uniform(0, 2 * math.pi),
                      w=random.uniform(2.2, 3.2), rot=Vector((random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6))),
                      spin=Vector((random.uniform(-4, 4), random.uniform(-4, 4), random.uniform(-4, 4)))))

# ---------------- anclas para etiquetas ----------------
ANCH = {}
def anchor(name, parent, loc):
    e = empty('A_' + name, parent); e.location = loc; ANCH[name] = e
anchor('tapa', G['lid'], (0.68, 0, 3.66))
anchor('vaso', G['jar'], (-0.6, 0, 2.7))
anchor('cuchillas', S_blades, (0, 0, 1.68))
anchor('cuchillas_tip', G['blades'], (-0.36, 0, 1.70))
anchor('empaque', G['gasket'], (0.45, 0, 1.535))
anchor('acople', G['cupup'], (-0.17, 0, 1.24))
anchor('acople_low', G['cuplow'], (0.17, 0, 1.16))
anchor('base', G['basecut'], (-0.75, -0.4, 0.8))
anchor('motor', G['motor'], (-0.32, 0, 0.66))
anchor('ventilador', G['fan'], (0.3, 0, 0.18))
anchor('jar_axis', G['jar'], (0, 0, 0))

# ---------------- camara ----------------
cam_data = bpy.data.cameras.new('cam')
cam_data.sensor_fit = 'VERTICAL'
cam_data.sensor_height = 36.0
cam_data.clip_start = 0.05
cam_data.clip_end = 100
cam_data.shift_y = 0.075
cam = bpy.data.objects.new('cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

# (t, tx, ty, tz, dist, az, el, lens)
CAMK = [
    (0.0, 0, 0, 2.10, 4.6, -18, 30, 38),
    (2.6, 0, 0, 1.85, 3.4, 2, 24, 38),
    (3.3, 0, 0, 1.75, 2.5, 10, 20, 40),
    (4.6, 0, 0, 1.75, 2.35, 20, 17, 40),
    (5.6, 0, 0, 2.00, 6.6, 28, 14, 35),
    (7.4, 0.55, 0, 3.75, 9.8, 22, 9, 35),
    (9.5, 0.55, 0, 3.65, 9.4, 34, 11, 35),
    (10.8, 0, 0, 0.75, 4.6, 42, 18, 35),
    (13.2, 0, 0, 0.55, 3.5, 56, 12, 35),
    (16.2, 0, 0, 1.15, 4.4, 34, 14, 35),
    (19.9, 0, 0, 1.22, 2.6, 18, 9, 38),
    (22.6, 0, 0, 1.30, 2.9, 4, 14, 38),
    (24.2, 0, 0, 1.75, 4.2, -4, 22, 35),
    (26.6, 0, 0, 1.68, 2.1, -14, 22, 38),
    (29.6, 0, 0, 1.70, 2.0, -36, 8, 38),
    (32.8, 0, 0, 1.78, 2.5, -22, 6, 38),
    (35.4, 0, 0, 2.05, 4.5, -6, 4, 35),
    (39.8, 0, 0, 2.05, 4.1, 10, 7, 35),
    (43.1, 0, 0, 2.15, 4.3, 20, 15, 35),
    (46.5, 0, 0, 2.20, 3.6, 34, 24, 35),
    (49.3, 0, 0, 2.00, 7.6, 40, 15, 35),
    (51.8, 0, 0, 2.20, 8.2, 66, 12, 35),
    (52.9, 0.4, 0, 3.60, 9.8, 80, 11, 35),
    (53.5, 0, 0, 2.00, 7.4, 90, 15, 35),
    (56.1, 0, 0, 2.00, 8.2, 112, 18, 35),
]

def hermite(keys, t):
    n = len(keys)
    if t <= keys[0][0]:
        return list(keys[0][1:])
    if t >= keys[-1][0]:
        return list(keys[-1][1:])
    i = max(j for j in range(n - 1) if keys[j][0] <= t)
    t0, t1 = keys[i][0], keys[i + 1][0]
    u = (t - t0) / (t1 - t0)
    out = []
    for c in range(1, len(keys[0])):
        p0, p1 = keys[i][c], keys[i + 1][c]
        def tan(j):
            if j <= 0 or j >= n - 1:
                return 0.0
            return (keys[j + 1][c] - keys[j - 1][c]) / (keys[j + 1][0] - keys[j - 1][0])
        m0 = tan(i) * (t1 - t0); m1 = tan(i + 1) * (t1 - t0)
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        out.append(h00 * p0 + h10 * m0 + h01 * p1 + h11 * m1)
    return out

def set_camera(t):
    tx, ty, tz, d, az, el, lens = hermite(CAMK, t)
    az = math.radians(az); el = math.radians(el)
    tgt = Vector((tx, ty, tz))
    pos = tgt + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (tgt - pos).to_track_quat('-Z', 'Y')
    cam_data.lens = lens

# ---------------- utilidades de tiempo ----------------
def cl(x, a=0.0, b=1.0):
    return max(a, min(b, x))
def ss(a, b, t):
    u = cl((t - a) / (b - a)); return u * u * (3 - 2 * u)
def eo(a, b, t):  # ease out cubic
    u = cl((t - a) / (b - a)); return 1 - (1 - u) ** 3
def back(a, b, t):  # ease out back (pop)
    u = cl((t - a) / (b - a)); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

EXPL = dict(cap=3.7, lid=3.3, jar=2.5, blades=1.9, gasket=1.5, collar=1.15, cupup=0.75, cuplow=0.35)

def explode_amount(t):
    a = ss(5.6, 7.3, t) * (1 - ss(9.6, 10.7, t))
    b = ss(51.7, 52.9, t) * (1 - back(53.12, 53.5, t)) if t < 53.5 else 0.0
    return a, b

def ang_int(t, pts):
    """integral de velocidad angular (rev/s) lineal por tramos -> radianes"""
    tot = 0.0
    for (t0, w0), (t1, w1) in zip(pts[:-1], pts[1:]):
        if t <= t0:
            break
        te = min(t, t1)
        wt = w0 + (w1 - w0) * (te - t0) / (t1 - t0)
        tot += (w0 + wt) / 2 * (te - t0)
    if t > pts[-1][0]:
        tot += pts[-1][1] * (t - pts[-1][0])
    return tot * 2 * math.pi

# velocidades (rev/s). "rapido" visual = 7.3 rev/s (aspecto de giro veloz a 24 fps)
MOTOR_W = [(0, 0), (9.9, 0), (10.6, 7.3), (16.1, 7.3), (17.2, 0), (21.5, 0), (22.0, 7.3), (24.0, 7.3), (24.8, 0.55), (32.8, 0.55),
           (33.6, 7.3), (48.2, 7.3), (48.9, 0), (60, 0)]

def blades_angle(t):
    # gancho: golpe lento 3.0-3.7
    a = 0.0
    a += math.radians(150) * ss(2.95, 4.9, t)
    if t >= 21.5:
        a += ang_int(t, MOTOR_W) - ang_int(21.5, MOTOR_W)
    return a

def motor_angle(t):
    base = ang_int(t, MOTOR_W)
    # alinear dientes antes del encastre (motor parado 17.2-21.5)
    return base

def hide(ob, h):
    ob.hide_render = h
    for c in ob.children_recursive:
        c.hide_render = h

def lerpv(a, b, u):
    return a + (b - a) * u

STEEL = hexc('#D3DAE3'); YEL = hexc('#FFD60A'); GREEN = hexc('#22C55E')
FOOD_COLS = {'fresa': hexc('#E8183A'), 'guineo': hexc('#FFD84D'), 'hielo': hexc('#7FE3FF', 0.92)}
PINK = hexc('#F27BB2')

def mixc(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(4))

def apply_state(t):
    set_camera(t)
    a1, a2 = explode_amount(t)
    ex = max(a1, a2)
    # lift del conjunto del vaso en escenas 3-4
    lift = ss(9.6, 10.7, t) * (1 - eo(18.2, 19.9, t))
    for k, v in EXPL.items():
        off = v * ex
        if k in ('jar', 'blades', 'gasket', 'collar', 'cupup'):
            off += 1.0 * lift
        if k in ('lid', 'cap'):
            # tapa fuera en el gancho, baja 4.9-5.6, sube 9.6-10.7, baja 49.3-49.9
            away = (1 - ss(4.9, 5.6, t)) + ss(9.6, 10.7, t) * (1 - ss(49.3, 49.95, t))
            off += 4.2 * cl(away)
        G[k].location = (0, 0, off)
    # base: carcasa se desliza a +X en la explosion
    bx = 1.6 * ex
    G['basecut'].location = (bx, 0, 0)
    q = ss(9.7, 10.6, t) * (1 - ss(49.2, 50.0, t))
    G['basequart'].location = (bx + 1.4 * q, -1.4 * q, 0)
    G['basequart'].scale = (1 - q * 0.999,) * 3
    G['motor'].location = (0, 0, 0)
    G['fan'].location = (0, 0, 0)
    # giros
    ma = motor_angle(t)
    S_rotor.rotation_euler = (0, 0, ma)
    S_fan.rotation_euler = (0, 0, ma)
    S_cuplow.rotation_euler = (0, 0, ma)
    ba = blades_angle(t)
    S_blades.rotation_euler = (0, 0, ba)
    S_cupup.rotation_euler = (0, 0, ba)
    # filo amarillo visible cuando giran rapido o en escena de cuchillas
    w_fast = (t > 22.0 and t < 24.4) or (t > 33.4 and t < 48.6) or (t > 24.8 and t < 32.8)
    for e in EDGES:
        hide(e, not w_fast)
    # resaltes de cuchillas arriba/abajo
    up = ss(27.5, 27.8, t) * (1 - ss(29.0, 29.3, t)) + ss(30.0, 30.3, t) * (1 - ss(32.6, 32.9, t))
    dn = ss(28.85, 29.15, t) * (1 - ss(32.6, 32.9, t))
    MATS['acero_arriba'].diffuse_color = mixc(STEEL, YEL, up * 0.85)
    MATS['acero_abajo'].diffuse_color = mixc(STEEL, YEL, dn * 0.85)
    # acople verde -> amarillo al encajar
    cu = ss(19.85, 20.0, t) * (1 - ss(21.4, 21.9, t))
    MATS['acople_verde'].diffuse_color = mixc(GREEN, YEL, cu)
    MATS['acople_verde2'].diffuse_color = mixc(GREEN, YEL, cu)
    # anillos de resalte
    for k, (ta, tb) in {'motor': (10.0, 13.6), 'fan': (14.1, 16.1), 'cup': (19.9, 22.4)}.items():
        s = back(ta, ta + 0.35, t) * (1 - ss(tb - 0.3, tb, t))
        s *= 1 + 0.05 * math.sin(t * 9)
        ob = HL[k]
        hide(ob, s <= 0.01)
        ob.scale = (max(s, 0.001),) * 3 if k != 'cup' else (max(s, 0.001),) * 3
    # hielo del gancho
    vis_hook = t < 9.65
    for i, h in enumerate(HOOK_ICE):
        ob = h['ob']
        if not vis_hook or t < h['t0'] or (i == 0 and t >= 3.35):
            hide(ob, True); continue
        hide(ob, False)
        ft = t - h['t0']
        fall = 0.75
        if ft < fall:
            u = ft / fall
            z = 4.6 + (h['rest'].z - 4.6) * (u * u)
            pos = Vector((h['rest'].x * 0.6 + h['rest'].x * 0.4 * u, h['rest'].y, z))
        else:
            bt = ft - fall
            pos = h['rest'] + Vector((0, 0, abs(math.sin(bt * 9)) * 0.12 * math.exp(-bt * 5)))
        # sacudida al romperse
        if t > 3.35:
            pos = pos + Vector((0, 0, 0.03 * math.exp(-(t - 3.35) * 3) * abs(math.sin(t * 20))))
        ob.location = pos
        ob.rotation_euler = h['rot']
    # esquirlas (camara lenta)
    c0 = HOOK_ICE[0]['rest']
    for s in SHARDS:
        ob = s['ob']
        if t < 3.35 or not vis_hook:
            hide(ob, True); continue
        hide(ob, False)
        u = t - 3.35
        dist = s['sp'] * (1 - math.exp(-u * 1.6))
        p = c0 + s['d'] * dist
        p.z = max(1.62, p.z - 0.05 * u * u)
        ob.location = p
        ob.rotation_euler = tuple(s['spin'] * (1 - math.exp(-u * 1.6)) * 0.7)
    # fruta
    shrink = ss(43.6, 48.3, t)
    colmix = ss(43.3, 47.5, t)
    for kind, base_c in FOOD_COLS.items():
        pass
    MATS['fresa'].diffuse_color = mixc(FOOD_COLS['fresa'], PINK, colmix)
    MATS['guineo'].diffuse_color = mixc(FOOD_COLS['guineo'], PINK, colmix)
    MATS['hielo'].diffuse_color = mixc(FOOD_COLS['hielo'], PINK, colmix) if t > 20 else FOOD_COLS['hielo']
    MATS['hoja'].diffuse_color = mixc(hexc('#2BB34A'), PINK, colmix)
    for f in FRUIT:
        ob = f['ob']
        if t < f['t0'] or t > 48.4:
            hide(ob, True); continue
        hide(ob, False)
        ft = t - f['t0']
        fall = 0.7
        if ft < fall:
            u = ft / fall
            rest = f['rest'] + Vector((0, 0, 4.2 * (1 - u * u)))
        else:
            bt = ft - fall
            rest = f['rest'] + Vector((0, 0, abs(math.sin(bt * 8)) * 0.1 * math.exp(-bt * 4)))
        # golpes de las cuchillas (escena 5): saltitos
        if 25.2 < t < 33.0:
            hop = max(0.0, math.sin((t * 2 * math.pi * 0.55 * 2) + f['th0'])) ** 8
            rest = rest + Vector((0, 0, 0.09 * hop))
        # remolino
        vb = ss(33.0, 34.3, t)
        if vb > 0:
            sx = f['s0'] + (t - 33.0) / 1.55
            th = f['th0'] + (t - 33.0) * f['w']
            s2 = 2 * math.pi * sx
            rr = 0.27 + 0.17 * math.cos(s2)
            zz = 2.02 + 0.40 * math.sin(s2)
            # el radio del vaso crece con la altura
            rr *= 1 + (zz - 1.6) * 0.12
            vpos = Vector((rr * math.cos(th), rr * math.sin(th), zz))
            pos = lerpv(rest, vpos, vb)
        else:
            pos = rest
        ob.location = pos
        spn = f['rot'] + f['spin'] * max(0, t - 24) * (0.15 if t < 33 else 1.0)
        ob.rotation_euler = tuple(spn)
        sc_ = max(0.001, 1 - shrink)
        ob.scale = (sc_,) * 3
    # batido
    lv = ss(43.5, 48.0, t)
    hide(smoothie, lv < 0.005)
    smoothie.scale = (1, 1, max(lv * 0.62, 0.001))


NOSHADOW = ('piso', 'reja', 'aro_piso', 'vaso', 'asa', 'batido', 'marca', 'rosca_hilo', 'resalte', 'filo', 'empaque', 'tapa_borde', 'cable')
for ob in sc.objects:
    if ob.type == 'MESH' and ob.name.startswith(NOSHADOW):
        ob.display.show_shadows = False

# ---------------- render ----------------
if __name__ == '__main__':
    f0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    f1 = int(sys.argv[2]) if len(sys.argv) > 2 else NFR - 1
    test = len(sys.argv) > 3 and sys.argv[3] == 'test'
    step_ = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    meta_path = os.path.join(OUT, 'meta_%05d_%05d.jsonl' % (f0, f1))
    mf = open(meta_path, 'a')
    times = []
    for f in range(f0, f1 + 1, step_):
        t = f / FPS
        png = os.path.join(OUT, 'f_%05d.png' % f)
        apply_state(t)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        mw = cam.matrix_world
        rec = dict(shift=cam_data.shift_y, f=f, cam=[list(r) for r in mw], lens=cam_data.lens,
                   anch={k: list(e.matrix_world.translation) for k, e in ANCH.items()},
                   jarz=G['jar'].location.z, ex=max(explode_amount(t)))
        mf.write(json.dumps(rec) + '\n'); mf.flush()
        if os.path.exists(png) and not test:
            continue
        sc.render.filepath = png
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        times.append(dt)
        print('FRAME %d %.2fs' % (f, dt), flush=True)
    if times:
        print('MAXT %.2f AVG %.2f' % (max(times), sum(times) / len(times)))
