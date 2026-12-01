# -*- coding: utf-8 -*-
"""Escena 3D 'Como funciona por dentro un microondas' (estilo maqueta, Workbench).

Uso:
  python3 build.py color  OUTDIR [f0 f1]   -> render de color (RGBA)
  python3 build.py id     OUTDIR [f0 f1]   -> pasada de ID de objeto (para contornos)
  python3 build.py anchors OUT.json        -> posiciones 2D de etiquetas por fotograma
  python3 build.py preview OUTDIR t1,t2,.. -> fotogramas sueltos a baja resolucion
"""
import bpy, bmesh, math, json, sys, os, random, time
from mathutils import Vector, Euler

FPS = 24
NFRAMES = 1511          # 62.93 s de voz -> 1511 fotogramas (0..1510)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
M = Vector((100, 0, 0))  # origen del "mundo microscopico"
SW1 = round(26.40 * FPS)  # entra al mundo de moleculas
SW2 = round(37.45 * FPS)  # sale del mundo de moleculas


def F(t):
    return t * FPS


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------- escena base
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.fps = FPS
S.frame_start, S.frame_end = 0, NFRAMES - 1
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.resolution_percentage = 100
S.render.engine = 'BLENDER_WORKBENCH'
S.render.film_transparent = True
S.view_settings.view_transform = 'Standard'
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA'
S.render.image_settings.compression = 15
S.display.render_aa = '8'
S.display.shadow_shift = 0.15
S.display.shadow_focus = 0.3
S.display.light_direction = (0.35, -0.45, 0.82)
sh = S.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_shadows = True
sh.shadow_intensity = 0.28
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.8
sh.cavity_valley_factor = 1.0
sh.curvature_ridge_factor = 0.6
sh.curvature_valley_factor = 0.6
sh.show_specular_highlight = False
COL = S.collection
PREF = bpy.context.preferences.edit

rng = random.Random(7)
ALLOBJ = []
GLASS = []
WPOS = {}


def idcolor():
    return (rng.random(), rng.random(), rng.random(), 1.0)


MATS = {}


def mat(name, hexc, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*lin(hexc), alpha)
    if alpha < 1.0:
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    MATS[name] = m
    return m


def link(ob, parent, wloc, idc=None):
    COL.objects.link(ob)
    ob.parent = parent
    wloc = Vector(wloc)
    ob.location = wloc - (WPOS[parent.name] if parent else Vector())
    WPOS[ob.name] = wloc
    if ob.type != 'EMPTY':
        ob.color = idc if idc else idcolor()
        ALLOBJ.append(ob)
    return ob


def empty(name, wloc, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.2
    return link(ob, parent, wloc)


def mesh_obj(name, bm, material, parent, wloc, bevel=0.0, smooth=True, idc=None, segs=3):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = segs
        md.limit_method = 'ANGLE'
        md.harden_normals = True
    return link(ob, parent, wloc, idc)


def box(name, wloc, size, material, parent, bevel=0.03, idc=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bevel = min(bevel, 0.45 * min(size))
    return mesh_obj(name, bm, material, parent, wloc, bevel, True, idc)


def cyl(name, wloc, r, h, material, parent, axis='Z', bevel=0.02, seg=48, idc=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=h)
    if axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((math.pi / 2, 0, 0)).to_matrix())
    elif axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((0, math.pi / 2, 0)).to_matrix())
    bevel = min(bevel, 0.45 * min(r, h))
    return mesh_obj(name, bm, material, parent, wloc, bevel, True, idc)


def sphere(name, wloc, r, material, parent, scale=(1, 1, 1), idc=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return mesh_obj(name, bm, material, parent, wloc, 0, True, idc)


def lathe(name, wloc, prof, material, parent, seg=48, idc=None):
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, material, parent, wloc, 0, True, idc)


def torus(name, wloc, R, r, material, parent, rot=(0, 0, 0), idc=None):
    bm = bmesh.new()
    segM, segm = 48, 16
    grid = []
    for i in range(segM):
        a = 2 * math.pi * i / segM
        row = []
        for j in range(segm):
            b = 2 * math.pi * j / segm
            row.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        grid.append(row)
    for i in range(segM):
        for j in range(segm):
            bm.faces.new((grid[i][j], grid[(i + 1) % segM][j], grid[(i + 1) % segM][(j + 1) % segm], grid[i][(j + 1) % segm]))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler(rot).to_matrix())
    return mesh_obj(name, bm, material, parent, wloc, 0, True, idc)


# ---------------------------------------------------------------- keyframes
def key(idb, path, t, val, interp='BEZIER'):
    PREF.keyframe_new_interpolation_type = interp
    setattr(idb, path, val)
    idb.keyframe_insert(path, frame=F(t))


def get_fcurves(idb):
    ad = idb.animation_data
    act = ad.action
    try:
        return act.fcurves
    except AttributeError:
        from bpy_extras import anim_utils
        return anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves


def keycol(m, t, hexc, interp='BEZIER'):
    key(m, 'diffuse_color', t, (*lin(hexc), m.diffuse_color[3]), interp)


YEL = '#FFD60A'


def highlight(mats, t_on, t_off, base):
    """Resalta en amarillo (con un pulso) y vuelve al color base."""
    for m, b in zip(mats, base):
        keycol(m, t_on - 0.05, b)
        keycol(m, t_on + 0.2, YEL)
        keycol(m, t_on + 0.45, '#FFF27A')
        keycol(m, t_on + 0.7, YEL)
        keycol(m, t_off, YEL)
        keycol(m, t_off + 0.4, b)


# ================================================================ MICROONDAS
C_WHITE = '#F3F2EE'
C_PANEL = '#3A3D44'
C_LINER = '#C3CAD3'
C_GUIDE = '#93A0AE'
C_MAGB = '#7F8A98'
C_MAGF = '#B8C0CA'
C_COPPER = '#E0873F'
C_PLATE = '#F4F7FA'
C_LATCH = '#6E7782'

m_shell = mat('shell', C_WHITE)
m_panel = mat('panel', C_PANEL)
m_btn = mat('btn', '#C9CED6')
m_disp = mat('display', '#16302F')
m_liner = mat('liner', C_LINER)
m_guide = mat('guide', C_GUIDE)
m_magb = mat('magb', C_MAGB)
m_magf = mat('magf', C_MAGF)
m_mags = mat('magcopper', C_COPPER)
m_plate = mat('plate', C_PLATE)
m_motor = mat('motor', '#68707C')
m_spindle = mat('spindle', '#D1D5DB')
m_feet = mat('feet', '#4B5059')
m_glass = mat('glass', '#14171C', 0.62)
m_dots = mat('dots', '#5D6570')
m_latch = mat('latch', C_LATCH)
m_cup = mat('cup', '#2EC4A0')
m_soup = mat('soup', '#F59E3A')
m_carrot = mat('carrot', '#FF6A2B')
m_pea = mat('pea', '#71C93C')
m_hot = mat('zone_hot', '#FF2E2E')
m_cold = mat('zone_cold', '#2F80FF')
m_wave = mat('wave', '#FFE11A')
m_wave2 = mat('wave_big', '#FFE11A')
m_steam = mat('steam', '#FFFFFF')
m_ray = mat('ray', '#FFFDF0')
m_heat = mat('heat', '#FF5050')
m_O = mat('mol_O', '#2F7DF6')
m_H = mat('mol_H', '#FFFFFF')
m_soupbg = mat('soup_inside', '#FFC47E')
m_eye = mat('eye_w', '#FFFFFF')
m_iris = mat('eye_iris', '#36A3F2')
m_pupil = mat('eye_pupil', '#111111')
m_q = mat('qmark', '#FFD60A')
m_ring = mat('holering', '#FFD60A')

ROOT = empty('MW', (0, 0, 0))
G = {}


def group(name, wloc, parent=ROOT):
    G[name] = empty('G_' + name, wloc, parent)
    return G[name]


# --- carcasa
g = group('top', (0, 0, 1.76))
box('shell_top', (0, 0, 1.76), (3.04, 2.04, 0.12), m_shell, g, 0.05)
g = group('bottom', (0, 0, 0.05))
box('shell_bottom', (0, 0, 0.05), (3.04, 2.04, 0.1), m_shell, g, 0.04)
for i, (x, y) in enumerate([(-1.25, -0.78), (1.25, -0.78), (-1.25, 0.78), (1.25, 0.78)]):
    cyl('foot%d' % i, (x, y, -0.03), 0.1, 0.07, m_feet, g, bevel=0.02)
g = group('left', (-1.46, 0, 0.9))
box('shell_left', (-1.46, 0, 0.9), (0.08, 2.0, 1.64), m_shell, g, 0.03)
g = group('right', (1.46, 0, 0.9))
box('shell_right', (1.46, 0, 0.9), (0.08, 2.0, 1.64), m_shell, g, 0.03)
g = group('back', (0, 0.96, 0.9))
box('shell_back', (0, 0.96, 0.9), (2.84, 0.08, 1.64), m_shell, g, 0.03)

# --- panel de control (sin textos ni marcas)
g = group('panel', (1.03, -1.02, 0.9))
box('panel_plate', (1.03, -1.03, 0.9), (0.88, 0.08, 1.62), m_panel, g, 0.035)
box('panel_display', (1.03, -1.075, 1.45), (0.66, 0.03, 0.22), m_disp, g, 0.02)
for i, x in enumerate((0.84, 1.03, 1.22)):
    for j, z in enumerate((1.16, 0.98, 0.80)):
        box('btn%d%d' % (i, j), (x, -1.08, z), (0.15, 0.04, 0.11), m_btn, g, 0.02)
cyl('dial', (1.03, -1.085, 0.5), 0.14, 0.06, m_btn, g, axis='Y', bevel=0.02)
box('dial_mark', (1.03, -1.12, 0.57), (0.03, 0.02, 0.08), m_panel, g, 0.008)
box('btn_open', (1.03, -1.08, 0.23), (0.5, 0.04, 0.12), m_btn, g, 0.025)

# --- cavidad (paredes de metal)
g = group('liner', (-0.44, 0, 0.875))
LINER = []
LINER.append(box('liner_floor', (-0.44, 0, 0.23), (1.9, 1.82, 0.04), m_liner, g, 0.01))
LINER.append(box('liner_back', (-0.44, 0.89, 0.875), (1.9, 0.04, 1.25), m_liner, g, 0.01))
LINER.append(box('liner_left', (-1.40, 0, 0.875), (0.04, 1.82, 1.25), m_liner, g, 0.01))
LINER.append(box('liner_right', (0.52, 0, 0.875), (0.04, 1.82, 1.25), m_liner, g, 0.01))
CEIL = empty('G_ceil', (-0.44, 0, 1.52), g)
g = CEIL
LINER.append(box('liner_ceil1', (-0.915, 0, 1.52), (0.95, 1.82, 0.04), m_liner, g, 0.01))
LINER.append(box('liner_ceil2', (0.185, 0, 1.52), (0.67, 1.82, 0.04), m_liner, g, 0.01))
LINER.append(box('liner_ceil3', (-0.30, -0.555, 1.52), (0.30, 0.71, 0.04), m_liner, g, 0.01))
LINER.append(box('liner_ceil4', (-0.30, 0.555, 1.52), (0.30, 0.71, 0.04), m_liner, g, 0.01))
# interruptor del seguro (dentro del compartimiento lateral)
switch = box('latch_switch', (0.64, -0.86, 0.9), (0.14, 0.12, 0.22), m_latch, G['liner'], 0.03)

# --- guia de ondas (canal abierto para ver las ondas por dentro)
g = group('guide', (0.4, 0, 1.4))
box('guide_r_back', (0.98, 0.185, 1.19), (0.32, 0.03, 0.94), m_guide, g, 0.01)
box('guide_r_l', (0.835, 0, 1.19), (0.03, 0.4, 0.94), m_guide, g, 0.01)
box('guide_r_r', (1.125, 0, 1.19), (0.03, 0.4, 0.94), m_guide, g, 0.01)
box('guide_h_bot', (0.335, 0, 1.555), (0.97, 0.4, 0.03), m_guide, g, 0.01)
box('guide_h_front', (0.345, -0.185, 1.61), (1.59, 0.03, 0.14), m_guide, g, 0.01)
box('guide_h_back', (0.345, 0.185, 1.61), (1.59, 0.03, 0.14), m_guide, g, 0.01)
box('guide_h_end', (-0.465, 0, 1.61), (0.03, 0.4, 0.14), m_guide, g, 0.01)

# --- magnetron
g = group('mag', (0.98, 0, 0.42))
box('mag_body', (0.98, 0, 0.40), (0.42, 0.42, 0.44), m_magb, g, 0.05)
for i, z in enumerate((0.26, 0.34, 0.42, 0.50)):
    box('mag_fin%d' % i, (0.98, 0, z), (0.56, 0.52, 0.025), m_magf, g, 0.008)
cyl('mag_ring', (0.98, 0, 0.64), 0.13, 0.05, m_magf, g, bevel=0.015)
cyl('mag_ant', (0.98, 0, 0.71), 0.065, 0.12, m_mags, g, bevel=0.02)
sphere('mag_tip', (0.98, 0, 0.78), 0.065, m_mags, g)
box('mag_plug', (0.98, -0.23, 0.33), (0.12, 0.06, 0.1), m_mags, g, 0.02)
MAGMATS = [m_magb, m_magf, m_mags]

# --- motorcito del plato
g = group('motor', (-0.44, 0, 0.15))
cyl('motor_body', (-0.44, 0, 0.15), 0.15, 0.11, m_motor, g, bevel=0.02)
cyl('motor_spindle', (-0.44, 0, 0.245), 0.03, 0.09, m_spindle, g, bevel=0.01)

# --- plato giratorio + taza de sopa
g = group('plate', (-0.44, 0, 0.29))
cyl('plate', (-0.44, 0, 0.29), 0.72, 0.045, m_plate, g, bevel=0.02, seg=64)
CUP = empty('cup', (-0.44, 0, 0.31), g)
prof = [(0.0, 0.0), (0.30, 0.0), (0.345, 0.02), (0.365, 0.08), (0.365, 0.47), (0.36, 0.50), (0.34, 0.505),
        (0.33, 0.48), (0.33, 0.44), (0.0, 0.44)]
lathe('mug', (-0.44, 0, 0.31), prof, m_cup, CUP)
torus('mug_handle', (-0.44 + 0.40, 0, 0.31 + 0.25), 0.13, 0.04, m_cup, CUP, rot=(math.pi / 2, 0, 0))
cyl('soup', (-0.44, 0, 0.31 + 0.455), 0.332, 0.03, m_soup, CUP, bevel=0.005, seg=48)
SOUPTOP = 0.31 + 0.47
for i, (x, y) in enumerate([(0.12, 0.08), (-0.1, 0.14), (-0.13, -0.1), (0.07, -0.16)]):
    b = box('carrot%d' % i, (-0.44 + x, y, SOUPTOP + 0.01), (0.07, 0.07, 0.05), m_carrot, CUP, 0.015)
    b.rotation_euler = (0, 0, rng.random() * 3)
for i, (x, y) in enumerate([(0.0, 0.0), (0.17, -0.05), (-0.04, -0.2), (-0.2, 0.02)]):
    sphere('pea%d' % i, (-0.44 + x, y, SOUPTOP + 0.012), 0.032, m_pea, CUP)
# zonas de calor (rojo caliente / azul frio) para la escena del plato
ZONES = []
for i, (x, y, r, m) in enumerate([(0.15, 0.12, 0.11, m_hot), (-0.16, -0.12, 0.1, m_hot), (-0.05, 0.2, 0.08, m_hot),
                                   (0.14, -0.15, 0.1, m_cold), (-0.19, 0.1, 0.09, m_cold), (0.0, -0.02, 0.08, m_cold)]):
    z = cyl('zone%d' % i, (-0.44 + x, y, SOUPTOP + 0.002), r, 0.012, m, CUP, bevel=0.004, seg=40)
    ZONES.append(z)

# --- puerta (bisagra a la izquierda)
DOOR = group('door', (-0.45, -1.03, 0.9))
HINGE = empty('door_hinge', (-1.46, -1.03, 0.9), DOOR)
box('door_top', (-0.45, -1.03, 1.59), (2.02, 0.08, 0.22), m_shell, HINGE, 0.03)
box('door_bot', (-0.45, -1.03, 0.21), (2.02, 0.08, 0.22), m_shell, HINGE, 0.03)
box('door_l', (-1.35, -1.03, 0.9), (0.22, 0.08, 1.16), m_shell, HINGE, 0.02)
box('door_r', (0.44, -1.03, 0.9), (0.24, 0.08, 1.16), m_shell, HINGE, 0.02)
box('door_handle', (0.42, -1.11, 0.9), (0.07, 0.06, 0.7), m_btn, HINGE, 0.025)
glass = box('door_glass', (-0.46, -1.03, 0.9), (1.58, 0.025, 1.18), m_glass, HINGE, 0.0)
GLASS.append(glass)
# rejilla de puntitos (una sola malla, por delante y por detras del vidrio)
DOTS = []
bm = bmesh.new()
nx, nz, sp = 21, 15, 0.072
for i in range(nx):
    for j in range(nz):
        cx = -0.46 + (i - (nx - 1) / 2) * sp
        cz = 0.9 + (j - (nz - 1) / 2) * sp
        DOTS.append((cx, cz))
        ring = [bm.verts.new((cx + 0.024 * math.cos(a), 0, cz + 0.024 * math.sin(a))) for a in
                [2 * math.pi * k / 10 for k in range(10)]]
        bm.faces.new(ring)
me = bpy.data.meshes.new('dots')
bm.to_mesh(me)
bm.free()
me.materials.append(m_dots)
dots_front = link(bpy.data.objects.new('dots_front', me), HINGE, (0, -1.047, 0), idc=glass.color)
dots_back = link(bpy.data.objects.new('dots_back', me), HINGE, (0, -1.013, 0), idc=glass.color)
HOOKS = [box('hook%d' % i, (0.47, -0.95, z), (0.07, 0.12, 0.11), m_latch, HINGE, 0.02) for i, z in
         enumerate((0.55, 1.25))]

# --- signo de pregunta
qcu = bpy.data.curves.new('qmark', 'FONT')
qcu.body = '?'
qcu.font = bpy.data.fonts.load(FONT)
qcu.size = 1.0
qcu.extrude = 0.09
qcu.bevel_depth = 0.025
qcu.align_x = 'CENTER'
qcu.align_y = 'CENTER'
qcu.materials.append(m_q)
QM = link(bpy.data.objects.new('qmark', qcu), None, (0.1, -0.5, 2.5))
QM.rotation_euler = (math.pi / 2, 0, math.radians(18))

# --- ojo de caricatura (afuera, frente a la puerta)
EYE = empty('eye', (-1.02, -2.75, 0.95))
sphere('eye_w', (-1.02, -2.75, 0.95), 0.2, m_eye, EYE)
sphere('eye_iris', (-1.02, -2.578, 0.95), 0.105, m_iris, EYE, scale=(1, 0.45, 1))
sphere('eye_pupil', (-1.02, -2.547, 0.95), 0.052, m_pupil, EYE, scale=(1, 0.4, 1))
EYE.rotation_euler = (0, 0, math.radians(-92))

# ================================================================ ONDAS
def wave_points(pts, amp, wl, V=(0, -1, 0.35), taper=0.12):
    P = [Vector(p) for p in pts]
    V = Vector(V).normalized()
    segl = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]
    cum = [0.0]
    for l in segl:
        cum.append(cum[-1] + l)
    L = cum[-1]
    ds = wl / 16
    n = int(L / ds) + 1
    out = []
    for k in range(n + 1):
        s = min(k * ds, L)
        i = 0
        while i < len(segl) - 1 and s > cum[i + 1]:
            i += 1
        T = (P[i + 1] - P[i]).normalized()
        B = P[i] + T * (s - cum[i])
        N = T.cross(V)
        if N.length < 0.3:
            N = T.cross(Vector((0, 0, 1)))
            if N.length < 0.3:
                N = T.cross(Vector((1, 0, 0)))
        N.normalize()
        d = min(abs(s - c) for c in cum)
        f = min(1.0, d / taper)
        f = f * f * (3 - 2 * f)
        out.append(B + N * amp * f * math.sin(2 * math.pi * s / wl))
    return out, L


WAVES = []


def wave_curve(name, pts, amp=0.04, wl=0.16, r=0.018, m=m_wave, V=(0, -1, 0.35), closed=False, raw=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    p = [Vector(x) for x in pts] if raw else wave_points(pts, amp, wl, V)[0]
    sp_ = cu.splines.new('POLY')
    sp_.points.add(len(p) - 1)
    for i, q in enumerate(p):
        sp_.points[i].co = (q.x, q.y, q.z, 1)
    sp_.use_smooth = True
    sp_.use_cyclic_u = closed
    cu.bevel_factor_mapping_start = 'SPLINE'
    cu.bevel_factor_mapping_end = 'SPLINE'
    cu.materials.append(m)
    ob = link(bpy.data.objects.new(name, cu), None, (0, 0, 0))
    ob.hide_render = True
    WAVES.append(ob)
    return ob


def packet(ob, t0, D, frac, kill=None):
    """Un paquete de onda que recorre el camino de 0 a 1 en D segundos (cola de largo frac)."""
    cu = ob.data
    rate = (1 + frac) / D

    def at(p):
        return t0 + p / rate

    if kill is not None and t0 >= kill:
        return
    key(ob, 'hide_render', t0 - 1 / FPS, True, 'CONSTANT')
    key(ob, 'hide_render', t0, False, 'CONSTANT')
    pts = sorted(set([0.0, frac, 1.0, 1 + frac]))
    for p in pts:
        t = at(p)
        if kill is not None and t > kill:
            break
        key(cu, 'bevel_factor_end', t, min(1.0, p), 'LINEAR')
        key(cu, 'bevel_factor_start', t, max(0.0, min(1.0, p - frac)), 'LINEAR')
    tend = at(1 + frac)
    if kill is not None and tend > kill:
        tend = kill
    key(ob, 'hide_render', tend, True, 'CONSTANT')


def emit(name, pts, t_start, t_stop, D, interval, frac, kill=None, **kw):
    n = int(math.ceil(D / interval)) + 1
    curves = [wave_curve('%s_%d' % (name, i), pts, **kw) for i in range(n)]
    t = t_start
    k = 0
    while t < t_stop:
        packet(curves[k % n], t, D, frac, kill)
        t += interval
        k += 1
    return curves


# exploded offsets (needed for S3 wave origin)
EXP = {
    'top': ((0, 0.1, 1.75), (0, 0, 8)),
    'bottom': ((0, 0, -1.05), (0, 0, -6)),
    'left': ((-0.8, 0, 0.15), (0, -10, 0)),
    'right': ((0.95, 0.3, 0.15), (0, 10, 0)),
    'back': ((0, 1.3, 0.3), (8, 0, 0)),
    'panel': ((0.55, 0.6, 1.5), (0, 0, -12)),
    'door': ((-0.55, -1.5, -0.35), (0, 0, 14)),
    'liner': ((0, 0, 0), (0, 0, 0)),
    'guide': ((0.0, -0.1, 0.9), (0, 0, 0)),
    'mag': ((0.6, -1.45, -0.05), (0, 0, -18)),
    'plate': ((0, -0.35, 0.45), (0, 0, 0)),
    'motor': ((0, -0.25, -0.6), (0, 0, 0)),
}
MAG_EXP = Vector((0.98, 0, 0.42)) + Vector(EXP['mag'][0])

# --- S3: ondas que salen del magnetron (desarmado)
tip = MAG_EXP + Vector((0, 0, 0.38))
for i, d in enumerate([(0, 0, 1), (-0.55, -0.15, 0.85), (0.55, -0.15, 0.85), (-0.2, -0.6, 0.8), (0.3, -0.55, 0.8)]):
    d = Vector(d).normalized()
    emit('w_mag%d' % i, [tip + d * 0.05, tip + d * 1.45], 9.55 + i * 0.13, 12.9, 1.0, 0.42, 0.45, kill=13.45,
         amp=0.045, wl=0.17, r=0.02, V=(0, -1, 0.2) if abs(d.z) < 0.99 else (0, -1, 0))

# --- recorrido correcto: magnetron -> guia de ondas -> caja -> rebote -> comida
P_GUIDE = [(0.98, 0, 0.80), (0.98, 0, 1.62), (-0.30, 0, 1.62), (-0.30, 0, 1.40)]
BOUNCES = [
    [(-0.30, 0, 1.40), (-1.37, -0.35, 0.98), (-0.83, -0.18, 0.62)],
    [(-0.30, 0, 1.40), (0.49, -0.45, 0.85), (-0.05, -0.12, 0.62)],
    [(-0.30, 0, 1.40), (-0.95, 0.86, 1.22), (-1.37, 0.2, 0.62), (-0.82, 0.1, 0.52)],
    [(-0.30, 0, 1.40), (0.49, 0.45, 1.25), (-0.55, 0.86, 0.72), (-0.48, 0.38, 0.62)],
    [(-0.30, 0, 1.40), (-1.0, -0.55, 0.255), (-0.78, -0.26, 0.45)],
]
SEGS = [(13.96, 26.3, None), (37.45, 39.2, None), (55.5, 57.3, 57.5)]
for si, (a, b, kill) in enumerate(SEGS):
    emit('w_guide_s%d' % si, P_GUIDE, a, b, 1.05, 0.42, 0.35, kill=kill if kill else b + 1.2,
         amp=0.035, wl=0.15, r=0.018, V=(0, -1, 0))
    for bi, pts in enumerate(BOUNCES):
        st = max(a + 0.9, 16.6) if si == 0 else a + 0.2
        emit('w_b%d_s%d' % (bi, si), pts, st + bi * 0.21, b, 1.25, 0.65, 0.42, kill=kill if kill else b + 1.4,
             amp=0.035, wl=0.15, r=0.018)

# --- S10: onda grande contra la rejilla
BIGW = wave_curve('w_big', [(-1.0, 0.55, 0.95), (-1.0, -0.975, 0.95), (-0.85, 0.5, 1.12)], amp=0.13, wl=0.44,
                  r=0.04, m=m_wave2, V=(0, 0, 1))
packet(BIGW, 52.1, 6.9, 0.62, kill=56.15)
# huequito marcado (anillo amarillo en la cara interior de la puerta)
hx, hz = min(DOTS, key=lambda d: (d[0] + 0.98) ** 2 + (d[1] - 0.85) ** 2)
HOLERING = torus('hole_ring', (hx, -1.0, hz), 0.036, 0.009, m_ring, HINGE, rot=(math.pi / 2, 0, 0))
HOLE_W = (hx, -1.0, hz)

# ================================================================ MUNDO MOLECULAR
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=30)
bmesh.ops.reverse_faces(bm, faces=bm.faces)
mesh_obj('soup_world', bm, m_soupbg, None, M, 0, True)
MOLS = []
MPOS = [(0.0, 0.0, -0.45), (-1.05, 0.3, 0.45), (1.0, 0.2, 0.65), (-0.95, -0.3, -1.45), (0.95, -0.2, -1.3),
        (0.12, 0.5, 0.95), (-0.2, -0.6, -2.35), (1.15, 0.6, -2.4), (-1.3, 0.4, -2.55), (1.45, 0.7, 1.5),
        (-1.5, 0.8, 1.55)]
for i, p in enumerate(MPOS):
    w = M + Vector(p)
    e = empty('mol%d' % i, w)
    sphere('mol%d_O' % i, w, 0.34, m_O, e)
    for s in (-1, 1):
        a = math.radians(52)
        sphere('mol%d_H%d' % (i, s), w + Vector((s * math.sin(a) * 0.4, -0.02, math.cos(a) * 0.4)), 0.2, m_H, e)
    e.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), rng.uniform(-3, 3))
    MOLS.append(e)
# ondas cruzando el mundo molecular
for k, z in enumerate((1.05, -0.2, -1.75, -2.9)):
    emit('w_micro%d' % k, [M + Vector((-2.6, 0.9, z)), M + Vector((2.6, 0.9, z))], 28.5 + k * 0.23, 33.0, 1.9, 0.95,
         0.55, kill=SW2 / FPS, amp=0.12, wl=0.5, r=0.04, V=(0, -1, 0))

# ================================================================ ANIMACION
DEG = math.pi / 180


def kloc(ob, t, v, interp='BEZIER'):
    key(ob, 'location', t, Vector(v), interp)


def krot(ob, t, v, interp='BEZIER'):
    key(ob, 'rotation_euler', t, Euler([a * DEG for a in v]), interp)


def kscale(ob, t, s, interp='BEZIER'):
    key(ob, 'scale', t, Vector((s, s, s)), interp)


# --- raiz: entrada girando y giro final
kloc(ROOT, 0.0, (0, 0, 0.6))
krot(ROOT, 0.0, (0, 0, -300))
kscale(ROOT, 0.0, 0.25)
kloc(ROOT, 1.25, (0, 0, 0))
krot(ROOT, 1.25, (0, 0, 0))
kscale(ROOT, 1.05, 1.06)
kscale(ROOT, 1.3, 1.0)
krot(ROOT, 60.3, (0, 0, 0))
krot(ROOT, 62.93, (0, 0, 24))

# --- desarmado (S2), rearmado en corte (S4), puerta vuelve (S9), rearmado total (S12)
order = ['top', 'door', 'panel', 'left', 'right', 'back', 'guide', 'mag', 'plate', 'motor', 'bottom', 'liner']
for i, n in enumerate(order):
    g = G[n]
    base = WPOS[g.name] - WPOS[ROOT.name]
    off, rot = EXP[n]
    st = 4.0 + i * 0.035
    kloc(g, st, base)
    krot(g, st, (0, 0, 0))
    kloc(g, st + 0.85, base + Vector(off))
    krot(g, st + 0.85, rot)
    kloc(g, 13.45, base + Vector(off))
    krot(g, 13.45, rot)
    if n in ('top', 'door', 'panel'):
        kscale(g, 13.45, 1.0)
        kscale(g, 13.6, 1.08)
        kscale(g, 13.9, 0.0)
        kloc(g, 14.0, base)
        krot(g, 14.0, (0, 0, 0))
    else:
        st2 = 13.5 + i * 0.05
        kloc(g, st2, base + Vector(off))
        krot(g, st2, rot)
        kloc(g, st2 + 0.95, base)
        krot(g, st2 + 0.95, (0, 0, 0))
# puerta vuelve para la escena de la rejilla
d = G['door']
kscale(d, 46.0, 0.0)
kscale(d, 46.35, 1.1)
kscale(d, 46.55, 1.0)
# tapa vuelve con un pop (S12)
for t_ in (G['top'], G['panel']):
    kscale(t_, 59.98, 0.0)
    kscale(t_, 60.25, 1.12)
    kscale(t_, 60.42, 1.0)

# --- bisagra de la puerta
krot(HINGE, 0.0, (0, 0, -100))
krot(HINGE, 1.3, (0, 0, -100))
krot(HINGE, 1.85, (0, 0, 3))
krot(HINGE, 2.0, (0, 0, 0))
krot(HINGE, 56.3, (0, 0, 0))
krot(HINGE, 57.0, (0, 0, -100))
krot(HINGE, 60.0, (0, 0, -100))
krot(HINGE, 60.35, (0, 0, 0))
krot(HINGE, 60.75, (0, 0, 0))
krot(HINGE, 61.15, (0, 0, -105))

# --- signo de pregunta
kscale(QM, 0.0, 0.0)
kscale(QM, 1.9, 0.0)
kscale(QM, 2.2, 1.2)
kscale(QM, 2.35, 1.0)
kscale(QM, 3.85, 1.0)
kscale(QM, 4.1, 0.0)
for k, t in enumerate([1.9, 2.5, 3.1, 3.7, 4.1]):
    kloc(QM, t, (0.1, -0.5, 2.5 + (0.08 if k % 2 else -0.04)))
krot(QM, 1.9, (90, 0, -10))
krot(QM, 4.1, (90, 0, 40))

# --- resaltados en amarillo
highlight(MAGMATS, 6.72, 12.9, [C_MAGB, C_MAGF, C_COPPER])
highlight([m_guide], 15.48, 18.4, [C_GUIDE])
highlight([m_liner], 19.0, 22.2, [C_LINER])
highlight([m_plate], 39.58, 41.9, [C_PLATE])
highlight([m_dots], 47.6, 49.5, ['#5D6570'])
highlight([m_latch], 57.46, 59.6, [C_LATCH])
# pantalla encendida / apagada
keycol(m_disp, 1.8, '#16302F')
keycol(m_disp, 2.1, '#2EE6B0')
keycol(m_disp, 58.3, '#2EE6B0')
keycol(m_disp, 58.45, '#16302F')
keycol(m_disp, 59.98, '#16302F')
keycol(m_disp, 60.2, '#2EE6B0')

# --- zonas de calor y plato giratorio
for z in ZONES:
    kscale(z, 39.3, 0.0)
    kscale(z, 39.7, 1.0)
    kscale(z, 46.0, 1.0)
    kscale(z, 46.1, 0.0)
keycol(m_hot, 43.1, '#FF2E2E')
keycol(m_cold, 43.1, '#2F80FF')
keycol(m_hot, 45.9, '#F7A048')
keycol(m_cold, 45.9, '#F7A048')
keycol(m_soup, 43.1, '#F59E3A')
keycol(m_soup, 45.9, '#F7A048')
for gg in (CEIL, G['guide']):
    kscale(gg, 39.25, 1.0)
    kscale(gg, 39.6, 0.0)
    kscale(gg, 55.0, 0.0)
    kscale(gg, 55.35, 1.0)
pl = G['plate']
krot(pl, 39.9, (0, 0, 0))
krot(pl, 46.0, (0, 0, 720))

# --- anillo del huequito (S10)
kscale(HOLERING, 53.95, 0.0)
kscale(HOLERING, 54.2, 1.6)
kscale(HOLERING, 54.35, 1.25)
kscale(HOLERING, 56.0, 1.25)
kscale(HOLERING, 56.2, 0.0)

# --- taza sale humeando (S12)
kloc(CUP, 61.0, (0, 0, 0))
kloc(CUP, 61.7, (0, -1.75, 0.1))

# --- vapor (nubecitas)
STEAM = []
for i in range(4):
    e = empty('steam%d' % i, (-0.44, 0, SOUPTOP + 0.05), CUP)
    for k, (dx, dz, r) in enumerate([(-0.07, 0, 0.08), (0.06, 0.02, 0.095), (0.0, 0.08, 0.075)]):
        sphere('steam%d_%d' % (i, k), (-0.44 + dx, 0, SOUPTOP + 0.05 + dz), r, m_steam, e)
    STEAM.append(e)


def steam_window(a, b):
    for i, e in enumerate(STEAM):
        base = Vector(e.location)
        t = a + i * 0.35
        while t + 1.3 < b + 1.3:
            xo = (i - 1.5) * 0.09
            kscale(e, t - 0.04, 0.0)
            kloc(e, t, base + Vector((xo, 0, 0)), 'LINEAR')
            kscale(e, t + 0.4, 1.0)
            kloc(e, t + 1.3, base + Vector((xo * 1.8, 0, 0.75)), 'LINEAR')
            kscale(e, t + 1.0, 1.1)
            kscale(e, t + 1.3, 0.0)
            t += 1.4
        kscale(e, min(t, b + 1.3), 0.0)


for e in STEAM:
    kscale(e, 0.0, 0.0)
steam_window(37.6, 39.0)
steam_window(61.2, 62.4)

# --- rayos de luz y ojo (S9)
kscale(EYE, 0.0, 0.0)
kscale(EYE, 49.3, 0.0)
kscale(EYE, 49.6, 1.15)
kscale(EYE, 49.75, 1.0)
kscale(EYE, 51.75, 1.0)
kscale(EYE, 51.95, 0.0)
eye_c = Vector((-1.02, -2.75, 0.95)) + Euler((0, 0, math.radians(-92))).to_matrix() @ Vector((0, 0.15, 0))
pick = [(-0.95, 1.2), (-0.6, 0.65), (-0.2, 1.05), (0.05, 0.6), (-0.75, 0.95), (-0.35, 0.78)]
for i, (x, z) in enumerate(pick):
    dx, dz = min(DOTS, key=lambda d: (d[0] - x) ** 2 + (d[1] - z) ** 2)
    for part, (a, b) in enumerate([(Vector((-0.44 + (dx + 0.44) * 0.3, -0.2, 0.78 + (dz - 0.78) * 0.4)),
                                    Vector((dx, -1.0, dz))),
                                   (Vector((dx, -1.06, dz)), eye_c)]):
        v = b - a
        L = v.length
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.011, radius2=0.011, depth=1.0)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.5))
        ray = mesh_obj('ray%d_%d' % (i, part), bm, m_ray, None, a, 0, True)
        ray.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
        t0 = 49.55 + i * 0.07 + part * 0.35
        key(ray, 'scale', 0.0, Vector((0, 0, 0)))
        key(ray, 'scale', t0 - 0.04, Vector((0, 0, 0)))
        key(ray, 'scale', t0, Vector((1, 1, 0.001)))
        key(ray, 'scale', t0 + 0.4, Vector((1, 1, L)))
        key(ray, 'scale', 51.75, Vector((1, 1, L)))
        key(ray, 'scale', 51.9, Vector((0, 0, 0)))

# --- moleculas: deriva, giro rapido, vibracion y choques
for i, e in enumerate(MOLS):
    base = Vector(e.location)
    kloc(e, 26.0, base)
    kloc(e, 29.6, base + Vector((rng.uniform(-.1, .1), 0, rng.uniform(-.1, .1))))
    r0 = Vector(e.rotation_euler)
    ax = Vector((rng.uniform(-1, 1), rng.uniform(-0.6, 0.6), rng.uniform(-1, 1))).normalized()
    th = 0.0
    t = 26.0
    PREF.keyframe_new_interpolation_type = 'LINEAR'
    while t <= 38.0:
        e.rotation_euler = Euler(r0 + ax * th)
        e.keyframe_insert('rotation_euler', frame=F(t))
        if t < 29.74:
            w = 0.35
        else:
            w = 0.35 + min(1.0, (t - 29.74) / 1.4) * (6.5 + 2.0 * (i % 3))
        th += w * 0.25
        t += 0.25
    kloc(e, 39.0, base)

PAIRS = [(1, 5, 34.55), (3, 6, 34.95), (4, 7, 35.35), (2, 9, 35.8), (0, 8, 36.25), (1, 10, 36.7)]
HEATPTS = []
for a, b, tc in PAIRS:
    ea, eb = MOLS[a], MOLS[b]
    pa, pb = M + Vector(MPOS[a]), M + Vector(MPOS[b])
    mid = (pa + pb) / 2
    dvec = (pb - pa).normalized()
    ca, cb = mid - dvec * 0.36 - M, mid + dvec * 0.36 - M
    for e, p0, c in ((ea, Vector(MPOS[a]), ca), (eb, Vector(MPOS[b]), cb)):
        p0 = M + p0 - (WPOS[e.parent.name] if e.parent else Vector())
        cw = M + c
        kloc(e, tc - 0.55, p0)
        kloc(e, tc, cw, 'LINEAR')
        kloc(e, tc + 0.6, p0 + (cw - p0) * -0.15)
        kloc(e, tc + 1.1, p0)
    HEATPTS.append((mid, tc))

# vibracion (ruido) solo mientras reciben las ondas
for e in MOLS:
    for fc in get_fcurves(e):
        if fc.data_path == 'location':
            md = fc.modifiers.new('NOISE')
            md.strength = 0.07
            md.scale = 1.2
            md.phase = rng.uniform(0, 100)
            md.use_restricted_range = True
            md.frame_start = F(29.74)
            md.frame_end = F(37.45)
            md.blend_in = 12
            md.blend_out = 6

# ondas rojas de calor
HEATRINGS = []
for k, (mid, tc) in enumerate(HEATPTS + [(M + Vector((0.3, 0.2, -1.0)), 36.95), (M + Vector((-0.6, 0.1, 0.2)), 37.15)]):
    pts = []
    for j in range(97):
        a = 2 * math.pi * j / 96
        r = 0.32 * (1 + 0.09 * math.sin(9 * a))
        pts.append((r * math.cos(a), 0, r * math.sin(a)))
    ring = wave_curve('heat%d' % k, pts, r=0.028, m=m_heat, raw=True, closed=True)
    ring.location = mid + Vector((0, -0.25, 0))
    ring.hide_render = False
    for rep in range(2):
        t0 = tc + rep * 0.45
        if rep == 0:
            kscale(ring, 0.0, 0.0)
        kscale(ring, t0 - 0.04, 0.0)
        kscale(ring, t0, 0.15, 'LINEAR')
        kscale(ring, t0 + 0.75, 1.9, 'LINEAR')
        kscale(ring, t0 + 0.8, 0.0, 'LINEAR')
    HEATRINGS.append(ring)

# ================================================================ CAMARAS
def make_cam(name):
    cd = bpy.data.cameras.new(name)
    cd.lens = 35
    cd.sensor_fit = 'AUTO'
    cd.clip_start = 0.02
    cd.clip_end = 200
    cam = bpy.data.objects.new(name, cd)
    COL.objects.link(cam)
    tg = bpy.data.objects.new(name + '_tgt', None)
    COL.objects.link(tg)
    c = cam.constraints.new('TRACK_TO')
    c.target = tg
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    return cam, tg


CAMA, TGA = make_cam('CamA')
CAMB, TGB = make_cam('CamB')


def shot(cam, tg, t, pos, tgt, lens=None):
    kloc(cam, t, pos)
    kloc(tg, t, tgt)
    if lens:
        key(cam.data, 'lens', t, lens)


A = [
    (0.0, (2.7, -6.5, 3.2), (0, 0, 1.1), 35),
    (3.7, (2.0, -6.6, 2.9), (0, -0.1, 1.15), 35),
    (4.0, (2.0, -6.6, 2.9), (0, -0.1, 1.15), 35),
    (5.1, (3.9, -9.8, 4.5), (0.2, -0.35, 1.35), 35),
    (5.45, (3.8, -9.6, 4.3), (0.25, -0.35, 1.35), 35),
    (7.1, (2.75, -3.45, 1.4), MAG_EXP + Vector((0, 0, 0.3)), 35),
    (10.2, (2.35, -3.6, 1.7), MAG_EXP + Vector((0, 0, 0.55)), 35),
    (13.3, (1.85, -4.1, 2.0), MAG_EXP + Vector((0, 0, 0.6)), 35),
    (14.9, (3.0, -4.6, 3.9), (0.15, 0, 0.9), 35),
    (18.5, (2.4, -4.8, 3.7), (0.05, 0, 0.88), 35),
    (19.9, (0.0, -4.6, 2.6), (-0.44, 0, 0.8), 35),
    (23.9, (-0.75, -4.4, 2.45), (-0.44, 0, 0.8), 35),
    (25.0, (-0.44, -2.3, 1.38), (-0.44, 0, 0.7), 35),
    (25.75, (-0.44, -0.8, 1.3), (-0.44, 0, SOUPTOP), 35),
    (26.38, (-0.39, -0.1, SOUPTOP + 0.07), (-0.39, -0.07, SOUPTOP), 35),
    (37.45, (-0.39, -0.1, SOUPTOP + 0.07), (-0.39, -0.07, SOUPTOP), 35),
    (38.7, (-0.44, -2.4, 1.38), (-0.44, 0, 0.62), 35),
    (39.25, (-0.44, -2.5, 1.42), (-0.44, 0, 0.6), 35),
    (40.3, (-0.44, -0.32, 3.45), (-0.44, 0, 0.45), 35),
    (45.8, (-0.44, -0.3, 3.35), (-0.44, 0, 0.45), 35),
    (46.75, (-0.3, -3.95, 1.05), (-0.45, -1.0, 0.9), 35),
    (49.1, (-0.22, -3.85, 1.0), (-0.45, -1.0, 0.9), 35),
    (49.9, (1.45, -4.7, 1.45), (-0.8, -2.05, 0.9), 35),
    (51.6, (1.4, -4.8, 1.5), (-0.8, -2.05, 0.9), 35),
    (52.5, (-1.25, 0.85, 2.4), (-1.0, -0.9, 0.9), 35),
    (55.4, (-1.2, 0.8, 2.35), (-1.0, -0.9, 0.9), 35),
    (56.7, (0.35, -7.1, 3.45), (-0.3, -1.3, 0.8), 35),
    (59.7, (0.3, -7.2, 3.35), (-0.3, -1.3, 0.8), 35),
    (60.5, (1.9, -6.6, 2.75), (0.0, -0.5, 1.0), 35),
    (62.93, (1.45, -7.0, 2.6), (0.0, -0.5, 1.0), 35),
]
for t, p, tg, l in A:
    shot(CAMA, TGA, t, p, tg, l)
B = [
    (26.4, (0.0, -7.6, 0.2), (0, 0, -0.5), 35),
    (29.5, (0.15, -7.0, 0.1), (0, 0, -0.55), 35),
    (33.2, (0.3, -6.7, 0.0), (0.05, 0, -0.6), 35),
    (37.45, (0.2, -6.2, -0.2), (0.05, 0, -0.6), 35),
]
for t, p, tg, l in B:
    shot(CAMB, TGB, t, M + Vector(p), M + Vector(tg), l)

S.camera = CAMA
S.timeline_markers.new('A0', frame=0).camera = CAMA
S.timeline_markers.new('B', frame=SW1).camera = CAMB
S.timeline_markers.new('A1', frame=SW2).camera = CAMA


def cam_at(f):
    return CAMB if SW1 <= f < SW2 else CAMA


# ================================================================ ANCLAS (etiquetas)
def anchor(name, wloc, parent):
    e = empty('anc_' + name, wloc, parent)
    return e


ANC = {
    'mag': anchor('mag', (0.98, -0.2, 0.5), G['mag']),
    'guide': anchor('guide', (0.35, -0.2, 1.64), G['guide']),
    'walls': anchor('walls', (-1.38, -0.45, 1.05), G['liner']),
    'agua': anchor('agua', M + Vector(MPOS[0]) + Vector((0, -0.3, 0)), MOLS[0]),
    'calor': anchor('calor', HEATPTS[3][0], None),
    'plate': anchor('plate', (-0.44, -0.68, 0.31), ROOT),
    'rejilla': anchor('rejilla', (-0.95, -1.06, 0.6), HINGE),
    'wavebig': anchor('wavebig', (-1.0, -0.45, 1.05), None),
    'hole': anchor('hole', HOLE_W, HINGE),
    'seguro': anchor('seguro', (0.47, -0.95, 1.25), HINGE),
    'magoff': anchor('magoff', (0.98, 0, 0.75), G['mag']),
    'eye': anchor('eye', (-1.02, -2.75, 1.12), EYE),
}
FOOT = [(-1.52, -1.02), (1.52, -1.02), (1.52, 1.02), (-1.52, 1.02)]


# ================================================================ MODOS
def setup_id():
    sh.color_type = 'OBJECT'
    sh.light = 'FLAT'
    sh.show_shadows = False
    sh.show_cavity = False
    S.display.render_aa = 'OFF'
    for g_ in GLASS:
        g_.hide_render = True


def render_range(outdir, f0, f1):
    os.makedirs(outdir, exist_ok=True)
    for f in range(f0, f1 + 1):
        fp = os.path.join(outdir, '%04d.png' % f)
        if os.path.exists(fp):
            continue
        S.frame_set(f)
        S.camera = cam_at(f)
        S.render.filepath = fp
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('FRAME %d %.2fs' % (f, time.time() - t), flush=True)


def export_anchors(out):
    from bpy_extras.object_utils import world_to_camera_view
    W, H = S.render.resolution_x, S.render.resolution_y
    data = []
    for f in range(NFRAMES):
        S.frame_set(f)
        cam = cam_at(f)
        S.camera = cam
        fr = {}
        for k, e in ANC.items():
            co = world_to_camera_view(S, cam, e.matrix_world.translation)
            fr[k] = [co.x * W, (1 - co.y) * H, co.z]
        # huella de la sombra (bajo la base)
        bz = G['bottom'].matrix_world.translation.z - 0.08
        poly = []
        for x, y in FOOT:
            w = ROOT.matrix_world @ Vector((x, y, 0))
            w.z = bz
            co = world_to_camera_view(S, cam, w)
            poly.append([co.x * W, (1 - co.y) * H, co.z])
        fr['shadow'] = poly
        fr['cam'] = cam.name
        data.append(fr)
    json.dump(data, open(out, 'w'))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'anchors':
        export_anchors(sys.argv[2])
    elif mode in ('color', 'id'):
        if mode == 'id':
            setup_id()
        f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        f1 = int(sys.argv[4]) if len(sys.argv) > 4 else NFRAMES - 1
        render_range(sys.argv[2], f0, f1)
    elif mode in ('preview', 'previewid'):
        if mode == 'previewid':
            setup_id()
        S.render.resolution_percentage = int(os.environ.get('PCT', '33'))
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        for t in sys.argv[3].split(','):
            f = int(round(float(t) * FPS))
            S.frame_set(f)
            S.camera = cam_at(f)
            S.render.filepath = os.path.join(out, 'p_%07.2f.png' % float(t))
            bpy.ops.render.render(write_still=True)
    elif mode == 'save':
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
