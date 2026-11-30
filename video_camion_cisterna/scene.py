# -*- coding: utf-8 -*-
"""Escena 3D estilo maqueta: camion cisterna por dentro.
Uso: python scene.py OUTDIR FRAME_START FRAME_END [STEP]
Renderiza con Workbench y exporta anclas 2D (etiquetas/sombra) por fotograma."""
import bpy, bmesh, math, json, sys, os, time
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

FPS = 30
W, H = 1080, 1920
PI = math.pi

# ------------------------------------------------------------------ utilidades
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease(t, a, b): return sm((t - a) / (b - a))
def lerp(a, b, u): return a + (b - a) * u
def back(x, s=1.9):
    x = clamp(x); c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
def eback(t, a, b): return back((t - a) / (b - a))
def vl(a, b, u): return Vector(a).lerp(Vector(b), u)
def damp(t, t0, f=1.2, d=1.6):
    if t < t0: return 0.0
    x = t - t0
    return math.exp(-d * x) * math.sin(2 * PI * f * x)

def s2l(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

# ------------------------------------------------------------------ escena base
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = int(os.environ.get('RES', '100'))
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
sc.display.render_aa = 'FXAA'
sh = sc.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'paint.sl'
sh.color_type = 'MATERIAL'
sh.show_cavity = True
sh.cavity_type = 'SCREEN'
sh.cavity_ridge_factor = 0.6
sh.cavity_valley_factor = 0.8
sh.curvature_ridge_factor = 0.5
sh.curvature_valley_factor = 0.6
sh.show_shadows = True
sh.shadow_intensity = 0.35
sh.show_backface_culling = True
sh.show_specular_highlight = False
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.display.shadow_shift = 0.05
sc.display.shadow_focus = 0.3

MATS = {}
def mat(name, hexc, alpha=1.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    c = s2l(hexc); m.diffuse_color = (c[0], c[1], c[2], alpha)
    m.roughness = 1.0; m.metallic = 0.0
    MATS[name] = m
    return m
def setcol(name, hexc, alpha=None):
    m = MATS[name]; c = s2l(hexc)
    a = m.diffuse_color[3] if alpha is None else alpha
    m.diffuse_color = (c[0], c[1], c[2], a)
def mixcol(name, h1, h2, u, alpha=None):
    c1, c2 = s2l(h1), s2l(h2); m = MATS[name]
    a = m.diffuse_color[3] if alpha is None else alpha
    m.diffuse_color = (lerp(c1[0], c2[0], u), lerp(c1[1], c2[1], u), lerp(c1[2], c2[2], u), a)

INK = mat('ink', '#000000')
YEL = '#FFD60A'
COL = dict(
    cab='#E2352C', tank='#D3DAE0', cut='#9DA9B4', tire='#24262A', hub='#A3AAB2',
    chassis='#454A52', win='#A6DAF5', grille='#33373D', light='#FFF1A8', bumper='#BFC5CC',
    gas='#FF8A1F', die='#BDD630', bulk='#7F98B0', baffle='#7F98B0', hatch='#B9C2CA',
    ring='#8F9AA5', valve='#75828E', vint='#5F6B77', gface='#FFFFFF', grim='#2E3033',
    needle='#E3241B', dot=YEL, vapor='#8CD2FF', air='#FFFFFF', slab='#D5DAE0', road='#7E8794',
    canopy='#F5F5F5', band='#2F80ED', pillar='#E6E9ED', pump='#F2F2F2', screen='#28323A',
    post='#8E99A4', cable='#2DBE4E', overall='#2F6FD6', skin='#F2C29B', capd='#FF9F1C',
    spark='#3FA9FF', boot='#3A3A3A', ball='#C0C6CC', cone='#8E99A4', plug=YEL, tread='#5B636D',
    bvalve='#6E7B87', handle='#D93A2B', sbase='#C5CCD4', line='#FFFFFF', shoe='#2A2A2A',
    grass='#9BD17A', island='#E9ECEF', fillcap='#3D4650',
)
for k, v in COL.items(): mat(k, v)
mat('tankT', COL['tank'], 0.22)
mat('vaporA', COL['vapor'], 0.55)
mat('airA', COL['air'], 0.7)
mat('gasT', COL['gas']); mat('dieT', COL['die'])

# ------------------------------------------------------------------ mallas
ALL = []
def new_obj(name, me, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    if parent: o.parent = parent
    o.location = loc
    ALL.append(o)
    return o

def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    sc.collection.objects.link(o)
    if parent: o.parent = parent
    o.location = loc
    return o

def finish(bm, me, smooth=True, ang=38):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.smooth = smooth
    bm.to_mesh(me); bm.free()
    if smooth:
        try: me.set_sharp_from_angle(angle=math.radians(ang))
        except Exception: pass

def outline(o, th=0.022, even=True):
    n = len(o.data.materials)
    for i in range(n): o.data.materials.append(INK)
    m = o.modifiers.new('ol', 'SOLIDIFY')
    m.thickness = -th; m.offset = 1; m.use_flip_normals = True; m.use_rim = False
    m.material_offset = n; m.use_even_offset = even; m.use_quality_normals = True
    return o

def lathe(name, prof, axis='Z', a0=0.0, a1=2 * PI, segs=40, sa=1.0, sb=1.0,
          m=None, cm=None, parent=None, loc=(0, 0, 0), ol=0.02, smooth=True):
    full = abs(a1 - a0) >= 2 * PI - 1e-6
    n = segs if full else segs + 1
    bm = bmesh.new(); rings = []
    for i in range(n):
        ph = a0 + (a1 - a0) * i / segs
        c, s = math.cos(ph), math.sin(ph); ring = []
        for (r, h) in prof:
            if axis == 'Z': co = (r * c * sa, r * s * sb, h)
            elif axis == 'X': co = (h, r * c * sa, r * s * sb)
            else: co = (r * c * sa, h, r * s * sb)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    mm = len(prof)
    for i in range(segs):
        A = rings[i]; B = rings[(i + 1) % n]
        for j in range(mm):
            k = (j + 1) % mm
            try: bm.faces.new([A[j], A[k], B[k], B[j]])
            except Exception: pass
    if not full:
        for ring in (rings[0], rings[-1]):
            try:
                f = bm.faces.new(ring); f.material_index = 1
            except Exception: pass
    me = bpy.data.meshes.new(name)
    if not full:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        capf = [f for f in bm.faces if f.material_index == 1]
        ed = list({e for f in capf for e in f.edges})
        if ed: bmesh.ops.split_edges(bm, edges=ed)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
        for f in bm.faces: f.smooth = smooth
        bm.normal_update()
        bm.to_mesh(me); bm.free()
        if smooth:
            try: me.set_sharp_from_angle(angle=math.radians(38))
            except Exception: pass
    else:
        finish(bm, me, smooth)
    me.materials.append(m); me.materials.append(cm or m)
    o = new_obj(name, me, parent, loc)
    if ol: outline(o, ol)
    return o

def rect(r0, r1, h0, h1): return [(r0, h0), (r1, h0), (r1, h1), (r0, h1)]
def circ(rc, hc, rad, n=12): return [(rc + rad * math.cos(2 * PI * i / n), hc + rad * math.sin(2 * PI * i / n)) for i in range(n)]

def rbox(name, size, loc, bev, m, parent=None, ol=0.02, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bev, segments=seg, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(name)
    finish(bm, me, True, 40)
    me.materials.append(m)
    o = new_obj(name, me, parent, loc)
    if ol: outline(o, ol)
    return o

def sphere(name, rad, loc, m, parent=None, ol=0.015, sub=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=rad)
    me = bpy.data.meshes.new(name); finish(bm, me, True, 80)
    me.materials.append(m)
    o = new_obj(name, me, parent, loc)
    if ol: outline(o, ol)
    return o

def cyl(name, r, h0, h1, axis, m, parent=None, loc=(0, 0, 0), segs=24, ol=0.015, a0=0, a1=2 * PI, cm=None):
    return lathe(name, rect(0, r, h0, h1), axis, a0, a1, segs, m=m, cm=cm, parent=parent, loc=loc, ol=ol)

def vis(objs, v):
    for o in objs:
        o.hide_render = not v

def kids(o):
    out = []
    for c in o.children:
        out.append(c); out += kids(c)
    return out

# ------------------------------------------------------------------ camion
root = empty('root')
TA, TB, TT = 1.25, 0.85, 0.05          # semiejes y espesor (normalizado)
X0, X1, TTX = -4.2, 4.2, 0.06
RI = 1 - TT
TXW, TZW = -1.2, 2.05                  # posicion del tanque respecto a root
tank = empty('tank', root, (TXW, 0, TZW))
BULK_X = [-2.1, 0.0, 2.1]
COMP = [(X0 + TTX, -2.1 - 0.03), (-2.1 + 0.03, -0.03), (0.03, 2.1 - 0.03), (2.1 + 0.03, X1 - TTX)]
COMPC = [-3.15, -1.05, 1.05, 3.15]
BACK = (-PI / 2, PI / 2)     # y>=0 (eje X)
FRONT = (PI / 2, 3 * PI / 2)
ZB = (0.0, PI)               # y>=0 (eje Z)
ZF = (PI, 2 * PI)
XP = (-PI / 2, PI / 2)       # x>=0 (eje Z)

HALF_B, HALF_F = [], []      # objetos mitad trasera / delantera del tanque y piezas

def tank_profile():
    rc, rh = 0.16, 0.24
    p = [(0, X0)]
    for i in range(7):
        a = (PI / 2) * i / 6
        p.append((1 - rc + rc * math.sin(a), X0 + rh * (1 - math.cos(a))))
    for i in range(7):
        a = (PI / 2) * i / 6
        p.append((1 - rc + rc * math.cos(a), X1 - rh + rh * math.sin(a)))
    p += [(0, X1), (0, X1 - TTX), (RI, X1 - TTX), (RI, X0 + TTX), (0, X0 + TTX)]
    return p

GROUPS = {}
def group(name, parent, loc, off, rot=(0, 0, 0)):
    g = empty(name, parent, loc)
    GROUPS[name] = (g, Vector(loc), Vector(off), Vector(rot))
    return g

gShB = group('gShB', tank, (0, 0, 0), (0, 0.4, 2.8), (0.05, 0, 0))
gShF = group('gShF', tank, (0, 0, 0), (0, -0.4, 2.8), (-0.05, 0, 0))
shB = lathe('shellB', tank_profile(), 'X', *BACK, segs=36, sa=TA, sb=TB, m=MATS['tank'], cm=MATS['cut'], parent=gShB, ol=0.03)
shF = lathe('shellF', tank_profile(), 'X', *FRONT, segs=36, sa=TA, sb=TB, m=MATS['tank'], cm=MATS['cut'], parent=gShF, ol=0.03)
HALF_B.append(shB); HALF_F.append(shF)
# version transparente (sin contorno)
shT = lathe('shellT', tank_profile(), 'X', segs=48, sa=TA, sb=TB, m=MATS['tankT'], parent=tank, ol=0)
# anillos de refuerzo/contorno para la version transparente
shTr = []
for xx in (X0 + 0.12, X1 - 0.12):
    o = lathe('shTring', circ(1.0, xx, 0.018, 6), 'X', segs=48, sa=TA, sb=TB, m=INK, parent=tank, ol=0)
    shTr.append(o)
o = lathe('shTringTop', circ(1.0, 0, 0.015, 6), 'X', segs=48, sa=TA, sb=TB, m=INK, parent=tank, ol=0)
o.scale = (1, 1, 1)

bulks = []
for k, xb in enumerate(BULK_X):
    g = group(f'gBulk{k}', tank, (0, 0, 0), (xb * 0.45, 0, 0.7 + 0.25 * k), (0, 0, 0.0))
    b1 = lathe(f'bulkB{k}', rect(0, RI - 0.003, xb - 0.03, xb + 0.03), 'X', *BACK, segs=24, sa=TA, sb=TB, m=MATS['bulk'], parent=g, ol=0.015)
    b2 = lathe(f'bulkF{k}', rect(0, RI - 0.003, xb - 0.03, xb + 0.03), 'X', *FRONT, segs=24, sa=TA, sb=TB, m=MATS['bulk'], parent=g, ol=0.015)
    HALF_B.append(b1); HALF_F.append(b2); bulks += [b1, b2]

baffles = []
for k, xc in enumerate(COMPC):
    g = group(f'gBaf{k}', tank, (0, 0, 0), (0, 0, 0))
    for half, nm in ((BACK, 'B'), (FRONT, 'F')):
        o = lathe(f'baf{nm}{k}', rect(0.45, RI - 0.003, xc - 0.025, xc + 0.025), 'X', *half, segs=24, sa=TA, sb=TB, m=MATS['baffle'], parent=g, ol=0.012)
        (HALF_B if nm == 'B' else HALF_F).append(o); baffles.append(o)

# compuertas superiores (tapas), aro protector y valvula de respiro
TOPZ = TB
hatch_pairs = []   # por compartimento: (objsB, objsF)
hatch_groups = []
def hatch_parts(g, half, tag, kk):
    a0, a1 = half
    objs = []
    objs.append(lathe(f'collar{tag}{kk}', rect(0.30, 0.36, -0.14, 0.14), 'Z', a0, a1, 32, m=MATS['hatch'], parent=g, ol=0.012))
    objs.append(lathe(f'lid{tag}{kk}', rect(0.13, 0.40, 0.14, 0.22), 'Z', a0, a1, 32, m=MATS['hatch'], parent=g, ol=0.012))
    objs.append(lathe(f'vhouse{tag}{kk}', rect(0.13, 0.17, 0.22, 0.62), 'Z', a0, a1, 24, m=MATS['valve'], cm=MATS['vint'], parent=g, ol=0.01))
    objs.append(lathe(f'vtop{tag}{kk}', rect(0.045, 0.17, 0.62, 0.66), 'Z', a0, a1, 24, m=MATS['valve'], cm=MATS['vint'], parent=g, ol=0.01))
    objs.append(lathe(f'vchim{tag}{kk}', rect(0.045, 0.065, 0.66, 0.80), 'Z', a0, a1, 20, m=MATS['valve'], cm=MATS['vint'], parent=g, ol=0.01))
    objs.append(lathe(f'vhood{tag}{kk}', rect(0.0, 0.14, 0.86, 0.90), 'Z', a0, a1, 24, m=MATS['valve'], cm=MATS['vint'], parent=g, ol=0.01))
    for j, ang in enumerate((PI / 2, PI * 7 / 6, PI * 11 / 6)):
        if a0 - 1e-6 <= (ang % (2 * PI)) <= a1 + 1e-6 or a1 > 2 * PI and (ang + 2 * PI) <= a1:
            objs.append(cyl(f'vpost{tag}{kk}{j}', 0.012, 0.80, 0.86, 'Z', MATS['valve'], g, (0.1 * math.cos(ang), 0.1 * math.sin(ang), 0), 8, ol=0.006))
    # aro protector
    objs.append(lathe(f'ring{tag}{kk}', circ(0.62, 0.42, 0.045, 10), 'Z', a0, a1, 40, m=MATS['ring'], parent=g, ol=0.012))
    for j in range(4):
        ang = PI / 4 + j * PI / 2
        if a0 - 1e-6 <= (ang % (2 * PI)) <= a1 + 1e-6:
            # poste hasta la superficie del tanque
            px, py = 0.62 * math.cos(ang), 0.62 * math.sin(ang)
            zs = TB * math.sqrt(max(0, 1 - (py / TA) ** 2)) - TB
            objs.append(cyl(f'rpost{tag}{kk}{j}', 0.035, zs - 0.05, 0.42, 'Z', MATS['ring'], g, (px, py, 0), 10, ol=0.01))
    return objs

RINGS = []
for k, xc in enumerate(COMPC):
    g = group(f'gHatch{k}', tank, (xc, 0, TOPZ), (xc * 0.15, 0, 4.4 + 0.3 * (k % 2)), (0, 0.2 * (1 if k % 2 else -1), 0))
    hatch_groups.append(g)
    ob = hatch_parts(g, ZB, 'B', k); of = hatch_parts(g, ZF, 'F', k)
    HALF_B.extend(ob); HALF_F.extend(of)
    hatch_pairs.append((ob, of))
    RINGS += [o for o in ob + of if o.name.startswith(('ring', 'rpost'))]

# valvula de respiro en corte (x>=0) para el primer plano, compartimento 0
gV = empty('gValveCut', hatch_groups[0], (0, 0, 0))
vcut = hatch_parts(gV, XP, 'X', 0)
vcut = [o for o in vcut if not o.name.startswith(('ring', 'rpost'))]
V_INT = []
seat = lathe('vseat', rect(0.06, 0.13, 0.22, 0.25), 'Z', *XP, 24, m=MATS['vint'], cm=MATS['vint'], parent=gV, ol=0.008)
gPop = empty('gPop', gV, (0, 0, 0))
pop = lathe('vpoppet', rect(0.035, 0.125, 0.25, 0.285), 'Z', *XP, 24, m=MATS['plug'], cm=MATS['plug'], parent=gPop, ol=0.008)
gVac = empty('gVac', gPop, (0, 0, 0))
vac = lathe('vvacuum', rect(0.0, 0.058, 0.22, 0.25), 'Z', *XP, 24, m=MATS['bulk'], cm=MATS['bulk'], parent=gVac, ol=0.008)
spider = lathe('vspider', rect(0.08, 0.13, 0.36, 0.38), 'Z', *XP, 24, m=MATS['vint'], cm=MATS['vint'], parent=gV, ol=0.008)
springs = []
for j in range(4):
    s = lathe(f'vspring{j}', circ(0.09, 0, 0.012, 6), 'Z', *XP, 20, m=MATS['ball'], cm=MATS['ball'], parent=gV, ol=0.004)
    springs.append(s)
# pendulo anti-vuelco: pivote bajo la placa superior, bola y tapon
gPend = empty('gPend', gV, (0, -0.075, 0.593))
pend_rod = cyl('vprod', 0.008, -0.13, 0.0, 'Z', MATS['ball'], gPend, (0, 0, 0), 8, ol=0.004)
pend_ball = sphere('vpball', 0.04, (0, 0, -0.15), MATS['ball'], gPend, ol=0.006)
pend_arm = rbox('vparm', (0.012, 0.085, 0.012), (0, 0.04, 0.0), 0.003, MATS['ball'], gPend, ol=0.004)
pend_plug = lathe('vpplug', rect(0, 0.055, -0.015, 0.012), 'Z', *XP, 20, m=MATS['plug'], cm=MATS['plug'], parent=gPend, loc=(0, 0.075, 0.0), ol=0.006)
pend_pivot = sphere('vppiv', 0.014, (0, 0, 0), MATS['vint'], gPend, ol=0.004, sub=2)
V_INT = [seat, pop, vac, spider, pend_rod, pend_ball, pend_arm, pend_plug, pend_pivot] + springs
VCUT_ALL = vcut + V_INT

# valvulas de fondo (emergencia)
BV = []
BV_HANDLES = []
for k, xc in enumerate(COMPC):
    yv = -0.62
    zs = -TB * math.sqrt(1 - (yv / TA) ** 2)
    g = group(f'gBV{k}', tank, (xc, yv, zs), (0, -0.6, -1.1), (0, 0, 0.2))
    b = cyl(f'bvbody{k}', 0.14, -0.38, 0.05, 'Z', MATS['bvalve'], g, (0, 0, 0), 20, ol=0.012)
    p = cyl(f'bvpipe{k}', 0.07, 0.0, 0.42, 'Y', MATS['bvalve'], g, (0, 0, -0.26), 16, ol=0.01)
    p.rotation_euler = (0, 0, PI)  # hacia -Y
    cap = cyl(f'bvcap{k}', 0.095, 0.0, 0.07, 'Y', MATS['bvalve'], g, (0, -0.42, -0.26), 16, ol=0.01)
    cap.rotation_euler = (0, 0, PI)
    hg = empty(f'bvh{k}', g, (0, -0.2, -0.16))
    stem = cyl(f'bvstem{k}', 0.025, 0, 0.05, 'Z', MATS['bvalve'], hg, (0, 0, 0), 8, ol=0.006)
    hd = rbox(f'bvhandle{k}', (0.07, 0.42, 0.04), (0, -0.16, 0.06), 0.015, MATS['handle'], hg, ol=0.008)
    BV.append([b, p, cap, stem]); BV_HANDLES.append(hg)

# chasis
gCh = group('gCh', root, (0, 0, 0), (0, 0, -1.6))
for yy in (-0.5, 0.5):
    rbox('rail', (10.6, 0.22, 0.32), (-0.3, yy, 1.0), 0.04, MATS['chassis'], gCh)
for xx in (-4.6, -2.6, -0.4, 1.8):
    rbox('saddle', (0.35, 1.5, 0.35), (xx, 0, 1.25), 0.06, MATS['chassis'], gCh)
for xx, w in ((4.0, 1.0), (-4.05, 2.1)):
    for yy in (-1.12, 1.12):
        rbox('guard', (w + 0.3, 0.42, 0.12), (xx, yy, 1.22), 0.05, MATS['chassis'], gCh)
rbox('bumperR', (0.25, 2.3, 0.3), (-5.55, 0, 0.95), 0.08, MATS['bumper'], gCh)
for yy in (-0.9, 0.9):
    rbox('tailL', (0.06, 0.3, 0.14), (-5.69, yy, 1.02), 0.03, MATS['needle'], gCh)

# ruedas
WHEELS = []
WR = 0.55
for xx in (4.0, -3.5, -4.6):
    for sgn in (-1, 1):
        g = group(f'gW{len(WHEELS)}', root, (xx, sgn * 1.05, WR), (0, sgn * 1.1, -1.6), (sgn * 0.3, 0, 0))
        spin = empty('spin', g)
        prof = [(0.30, -0.2), (0.48, -0.2), (0.55, -0.12), (0.55, 0.12), (0.48, 0.2), (0.30, 0.2)]
        lathe('tire', prof, 'Y', segs=36, m=MATS['tire'], parent=spin, ol=0.02)
        lathe('hub', rect(0.0, 0.31, -0.17, 0.17), 'Y', segs=24, m=MATS['hub'], parent=spin, ol=0.012)
        for j in range(5):
            a = 2 * PI * j / 5
            cyl('bolt', 0.035, 0.16 * sgn, 0.2 * sgn, 'Y', MATS['chassis'], spin, (0.17 * math.cos(a), 0, 0.17 * math.sin(a)), 8, ol=0.004) if sgn > 0 else \
                cyl('bolt', 0.035, -0.2, -0.16, 'Y', MATS['chassis'], spin, (0.17 * math.cos(a), 0, 0.17 * math.sin(a)), 8, ol=0.004)
        WHEELS.append((g, spin))

# cabina
gCab = group('gCab', root, (0, 0, 0), (1.3, 0, 0.6), (0, 0, 0.12))
rbox('cab', (2.1, 2.4, 2.2), (4.15, 0, 2.15), 0.3, MATS['cab'], gCab, ol=0.018)
rbox('cabtop', (1.7, 2.2, 0.35), (4.05, 0, 3.35), 0.15, MATS['cab'], gCab, ol=0.018)
rbox('wind', (0.1, 2.0, 0.8), (5.22, 0, 2.75), 0.06, MATS['win'], gCab, ol=0.012)
for yy in (-1.21, 1.21):
    rbox('swin', (0.95, 0.1, 0.7), (4.45, yy * 1.008, 2.75), 0.06, MATS['win'], gCab, ol=0.012)
    rbox('door', (1.05, 0.04, 0.05), (4.45, yy * 1.002, 2.25), 0.01, MATS['grille'], gCab, ol=0)
    rbox('mirror', (0.12, 0.12, 0.35), (5.0, yy * 1.13, 2.75), 0.04, MATS['chassis'], gCab, ol=0.008)
    rbox('step', (0.6, 0.18, 0.1), (4.45, yy * 1.02, 1.1), 0.03, MATS['chassis'], gCab, ol=0.008)
rbox('grille', (0.1, 1.5, 0.6), (5.22, 0, 1.7), 0.05, MATS['grille'], gCab, ol=0.012)
for yy in (-0.95, 0.95):
    rbox('hl', (0.1, 0.36, 0.22), (5.23, yy, 1.62), 0.05, MATS['light'], gCab, ol=0.01)
rbox('bumperF', (0.3, 2.5, 0.35), (5.3, 0, 1.08), 0.1, MATS['bumper'], gCab, ol=0.02)
rbox('cabback', (0.2, 2.0, 1.5), (3.05, 0, 1.9), 0.06, MATS['chassis'], gCab, ol=0.015)
cyl('exh', 0.08, 1.2, 3.6, 'Z', MATS['bumper'], gCab, (3.05, 0.95, 0), 12, ol=0.01)

# ------------------------------------------------------------------ manometro
gGauge = empty('gGauge', tank, (0.0, 0.0, TB))
cyl('gpipe', 0.05, -0.05, 0.55, 'Z', MATS['valve'], gGauge, (0, 0, 0), 12, ol=0.01)
gDial = empty('gDial', gGauge, (0, 0, 0.95))
lathe('grim', rect(0.0, 0.42, -0.08, 0.08), 'Y', segs=40, m=MATS['grim'], parent=gDial, ol=0.015)
lathe('gface', rect(0.0, 0.36, -0.10, -0.08), 'Y', segs=40, m=MATS['gface'], parent=gDial, ol=0)
# zona verde baja / roja alta (arcos planos)
def arc_mesh(name, r0, r1, a0, a1, m, parent, yy):
    bm = bmesh.new(); vs = []
    n = 16
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        vs.append((bm.verts.new((r0 * math.cos(a), yy, r0 * math.sin(a))), bm.verts.new((r1 * math.cos(a), yy, r1 * math.sin(a)))))
    for i in range(n):
        bm.faces.new([vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.flip() if p.normal.y > 0 else None
    me.materials.append(m)
    return new_obj(name, me, parent)
GA0, GA1 = math.radians(225), math.radians(-45)   # 0 -> max
arc_mesh('gGreen', 0.26, 0.33, GA0, lerp(GA0, GA1, 0.25), MATS['grass'], gDial, -0.101)
arc_mesh('gRed', 0.26, 0.33, lerp(GA0, GA1, 0.75), GA1, MATS['needle'], gDial, -0.101)
for i in range(9):
    a = lerp(GA0, GA1, i / 8)
    tk = rbox('gtick', (0.02, 0.01, 0.07), (0.3 * math.cos(a), -0.103, 0.3 * math.sin(a)), 0.004, MATS['grim'], gDial, ol=0)
    tk.rotation_euler = (0, -(a - PI / 2), 0)
gNeedle = empty('gNeedle', gDial, (0, -0.11, 0))
nd = rbox('needle', (0.035, 0.012, 0.30), (0, 0, 0.13), 0.01, MATS['needle'], gNeedle, ol=0.006)
sphere('ncap', 0.045, (0, -0.005, 0), MATS['grim'], gNeedle, ol=0.005, sub=2)
GAUGE = [gGauge] + kids(gGauge)

# ------------------------------------------------------------------ liquidos
def liquid_mesh(me, xa, xb, surf, half, nx=10, narc=26):
    bm = bmesh.new()
    a0, a1 = half
    ay, bz = TA * (RI - 0.006), TB * (RI - 0.006)
    slices = []
    for i in range(nx):
        x = lerp(xa, xb, i / (nx - 1))
        pts = []
        for j in range(narc + 1):
            ph = a0 + (a1 - a0) * j / narc
            y, z = ay * math.cos(ph), bz * math.sin(ph)
            zb = -bz * math.sqrt(max(0.0, 1 - (y / ay) ** 2))
            z = max(min(z, surf(x, y)), zb)
            pts.append(bm.verts.new((x, y, z)))
        slices.append(pts)
    for i in range(nx - 1):
        A, B = slices[i], slices[i + 1]
        m = len(A)
        for j in range(m):
            k = (j + 1) % m
            try: bm.faces.new([A[j], A[k], B[k], B[j]])
            except Exception: pass
    for s in (slices[0], slices[-1]):
        try: bm.faces.new(s)
        except Exception: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    if len(bm.verts):
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        bm.normal_update()
        for f in bm.faces:
            n = f.normal; v = f.calc_center_median() - c
            if abs(n.x) < 0.9: v.x = 0
            if n.dot(v) < 0: f.normal_flip()
    for f in bm.faces: f.smooth = False
    bm.to_mesh(me); bm.free()

LIQ = {}
def liq_obj(name, m):
    me = bpy.data.meshes.new(name); me.materials.append(m)
    o = new_obj(name, me, tank)
    outline(o, 0.012, even=False)
    return o
for c in range(4):
    for hn in ('B', 'F'):
        LIQ[(c, hn)] = liq_obj(f'liq{c}{hn}', MATS['gas'] if c >= 2 else MATS['die'])
for hn in ('B', 'F'):
    LIQ[('T', hn)] = liq_obj(f'liqT{hn}', MATS['gas'])
LIQ_ALL = list(LIQ.values())

def set_liquid(key, xa, xb, surf, nx=10):
    for hn, half in (('B', BACK), ('F', FRONT)):
        o = LIQ[(key, hn)]
        liquid_mesh(o.data, xa, xb, surf, half, nx)

def level(frac):   # fraccion de llenado -> z local
    return -TB * RI + 2 * TB * RI * frac

# ------------------------------------------------------------------ nubes de vapor / aire
def cloud(name, m):
    bm = bmesh.new()
    for (dx, dz, r) in ((0, 0, 0.13), (0.12, -0.02, 0.1), (-0.12, -0.03, 0.09), (0.05, 0.07, 0.09)):
        t = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        bmesh.ops.translate(bm, verts=t['verts'], vec=(dx, 0, dz))
    me = bpy.data.meshes.new(name)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    return new_obj(name, me)
VAP = [cloud(f'vap{i}', MATS['vaporA']) for i in range(16)]
AIR = [cloud(f'air{i}', MATS['airA']) for i in range(8)]

# ------------------------------------------------------------------ punto centro de masa
dot = sphere('dot', 0.16, (0, 0, 0), MATS['dot'], None, ol=0.02)
dotline = []
for i in range(6):
    dotline.append(rbox('dash', (0.05, 0.05, 0.14), (0, 0, 0), 0.015, MATS['dot'], None, ol=0.01))
dotground = lathe('dotg', rect(0.0, 0.32, 0.0, 0.03), 'Z', segs=32, m=MATS['dot'], ol=0.012)

# ------------------------------------------------------------------ gasolinera de maqueta
gSt = empty('gStation')
rbox('slab', (22, 15, 0.4), (0, 1.0, -0.2), 0.12, MATS['slab'], gSt, ol=0.04)
rbox('road', (22, 4.2, 0.02), (0, 0.0, 0.005), 0.0, MATS['road'], gSt, ol=0)
for xx in range(-9, 10, 3):
    rbox('stripe', (1.2, 0.14, 0.02), (xx, -2.3, 0.02), 0.0, MATS['line'], gSt, ol=0)
rbox('island', (7.0, 1.6, 0.25), (-1.0, 5.2, 0.12), 0.1, MATS['island'], gSt, ol=0.02)
for xx in (-3.2, 1.2):
    rbox('pump', (1.1, 0.8, 2.0), (xx, 5.2, 1.25), 0.12, MATS['pump'], gSt, ol=0.02)
    rbox('ppanel', (1.0, 0.05, 0.5), (xx, 4.79, 1.9), 0.04, MATS['band'], gSt, ol=0.008)
    rbox('pscreen', (0.5, 0.04, 0.3), (xx, 4.77, 1.4), 0.03, MATS['screen'], gSt, ol=0.006)
    rbox('phose', (0.08, 0.08, 0.9), (xx + 0.62, 5.2, 1.3), 0.03, MATS['grille'], gSt, ol=0.006)
for xx in (-6.0, 4.0):
    for yy in (3.6, 7.0):
        rbox('pillar', (0.4, 0.4, 4.4), (xx, yy, 2.2), 0.1, MATS['pillar'], gSt, ol=0.02)
rbox('canopy', (12.0, 5.6, 0.5), (-1.0, 5.3, 4.6), 0.15, MATS['canopy'], gSt, ol=0.03)
rbox('cband', (12.1, 5.7, 0.2), (-1.0, 5.3, 4.35), 0.06, MATS['band'], gSt, ol=0.015)
for xx in (-2.6, -1.4, -0.2):
    cyl('fillcap', 0.22, 0.0, 0.08, 'Z', MATS['fillcap'], gSt, (xx, -3.0, 0), 20, ol=0.01)
# poste de tierra
POST = Vector((2.3, -3.4, 0))
cyl('gpost', 0.07, 0.0, 0.75, 'Z', MATS['post'], gSt, tuple(POST), 16, ol=0.012)
cyl('gpbase', 0.22, 0.0, 0.06, 'Z', MATS['cable'], gSt, tuple(POST), 20, ol=0.01)
rbox('gpclampbar', (0.25, 0.08, 0.06), (POST.x, POST.y, 0.72), 0.02, MATS['post'], gSt, ol=0.008)
# arbustos
for (xx, yy) in ((-9.5, 6.8), (8.8, 6.5), (9.2, -4.8), (-9.4, -4.5)):
    sphere('bush', 0.7, (xx, yy, 0.55), MATS['grass'], gSt, ol=0.02)
STATION = [gSt] + kids(gSt)
# carrete del cable en el chasis
reel = cyl('reel', 0.22, -0.12, 0.12, 'Y', MATS['cable'], gCh, (-1.8, -0.78, 1.0), 20, ol=0.01)
reel.hide_render = True

# chofer de juguete
gDrv = empty('gDriver')
body = rbox('dbody', (0.42, 0.32, 0.6), (0, 0, 1.05), 0.14, MATS['overall'], gDrv, ol=0.015)
head = sphere('dhead', 0.22, (0, 0, 1.6), MATS['skin'], gDrv, ol=0.015)
capd = lathe('dcap', [(0, 1.66), (0.23, 1.66), (0.23, 1.76), (0.15, 1.86), (0, 1.88)], 'Z', segs=24, m=MATS['capd'], parent=gDrv, ol=0.012)
visor = rbox('dvisor', (0.22, 0.24, 0.03), (0.2, 0, 1.68), 0.01, MATS['capd'], gDrv, ol=0.008)
for yy in (-0.07, 0.07):
    sphere('deye', 0.025, (0.2, yy, 1.62), MATS['grim'], gDrv, ol=0, sub=1)
LEGS = []
for yy in (-0.1, 0.1):
    hip = empty('hip', gDrv, (0, yy, 0.78))
    rbox('dleg', (0.15, 0.15, 0.6), (0, 0, -0.33), 0.06, MATS['overall'], hip, ol=0.012)
    rbox('dshoe', (0.25, 0.16, 0.1), (0.04, 0, -0.66), 0.04, MATS['shoe'], hip, ol=0.01)
    LEGS.append(hip)
ARMS = []
for yy in (-0.26, 0.26):
    sho = empty('sho', gDrv, (0, yy, 1.28))
    rbox('darm', (0.13, 0.13, 0.48), (0, 0, -0.22), 0.05, MATS['overall'], sho, ol=0.012)
    sphere('dhand', 0.075, (0, 0, -0.5), MATS['skin'], sho, ol=0.008, sub=2)
    ARMS.append(sho)
DRIVER = [gDrv] + kids(gDrv)
clamp_o = rbox('clamp', (0.16, 0.08, 0.1), (0, 0, 0), 0.02, MATS['handle'], None, ol=0.008)

# cable (tubo regenerado por fotograma)
cable_me = bpy.data.meshes.new('cable'); cable_me.materials.append(MATS['cable'])
cable = new_obj('cable', cable_me); outline(cable, 0.012, even=False)
def tube(me, pts, rad=0.04, n=8):
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(up).normalized(); b = t.cross(a).normalized()
        rings.append([bm.verts.new(p + rad * (math.cos(2 * PI * j / n) * a + math.sin(2 * PI * j / n) * b)) for j in range(n)])
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new([rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free()

# chispitas
def star(name):
    bm = bmesh.new(); pts = []
    for i in range(10):
        r = 0.16 if i % 2 == 0 else 0.065
        a = 2 * PI * i / 10 + PI / 2
        pts.append((r * math.cos(a), r * math.sin(a)))
    top = [bm.verts.new((x, y, 0.02)) for x, y in pts]
    bot = [bm.verts.new((x, y, -0.02)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(10):
        k = (i + 1) % 10
        bm.faces.new([bot[i], bot[k], top[k], top[i]])
    me = bpy.data.meshes.new(name); finish(bm, me, False)
    me.materials.append(MATS['spark'])
    o = new_obj(name, me); outline(o, 0.008)
    return o
SPARKS = [star(f'spark{i}') for i in range(6)]

# ------------------------------------------------------------------ camara
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36; cam_d.clip_start = 0.05; cam_d.clip_end = 300
def set_cam(loc, tgt, lens=35.0, roll=0.0):
    loc, tgt = Vector(loc), Vector(tgt)
    cam.location = loc
    q = (tgt - loc).to_track_quat('-Z', 'Y')
    cam.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler()
    cam_d.lens = lens
def orbit(tgt, dist, az, el, lens=35.0):
    az, el = math.radians(az), math.radians(el)
    tgt = Vector(tgt)
    loc = tgt + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    set_cam(loc, tgt, lens)

# ------------------------------------------------------------------ estado por defecto
TRUCK = [o for o in kids(root)]
def reset():
    for o in ALL: o.hide_render = True
    vis(TRUCK, True)
    vis([shT] + shTr + [bpy.data.objects['shTringTop']], False)
    vis(baffles, False); vis(GAUGE, False); vis(VCUT_ALL, False); vis(LIQ_ALL, False)
    reel.hide_render = True
    root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0)
    tank.location = (TXW, 0, TZW); tank.rotation_euler = (0, 0, 0)
    for name, (g, base, off, rot) in GROUPS.items():
        g.location = base; g.rotation_euler = (0, 0, 0); g.scale = (1, 1, 1)
    gGauge.scale = (1, 1, 1)
    for g, spin in WHEELS: spin.rotation_euler = (0, 0, 0)
    for k, v in COL.items(): setcol(k, v)
    setcol('tankT', COL['tank'], 0.16)
    for h in BV_HANDLES: h.rotation_euler = (0, 0, 0)
    gPop.location = (0, 0, 0); gVac.location = (0, 0, 0); gPend.rotation_euler = (0, 0, 0)
    set_springs(0.0)
    for c in VAP + AIR + SPARKS + [clamp_o, cable, dot, dotground] + dotline: c.hide_render = True
    root.scale = (1, 1, 1)

def set_springs(lift):
    z0, z1 = 0.285 + lift, 0.36
    for j, s in enumerate(springs):
        s.location = (0, 0, lerp(z0 + 0.02, z1 - 0.02, j / 3))

def explode(e, t):
    for name, (g, base, off, rot) in GROUPS.items():
        if name.startswith('gBaf'): continue
        ph = hash(name) % 100 / 100 * 2 * PI
        bob = Vector((0, 0, 0.12 * math.sin(t * 1.6 + ph))) * e
        g.location = base + off * e + bob
        g.rotation_euler = (rot.x * e + 0.03 * e * math.sin(t * 1.3 + ph), rot.y * e, rot.z * e + 0.03 * e * math.sin(t * 1.1 + ph))

def show_halves(front=True, back=True):
    vis(HALF_B, back); vis(HALF_F, front)
    for k in range(4):
        pass

def roll_wheels(dist):
    for g, spin in WHEELS: spin.rotation_euler = (0, dist / WR, 0)

def W2T(p):  # punto local del tanque -> mundo
    return tank.matrix_world @ Vector(p)

def static_liquids(t, frac=0.55, amp=0.012, keys=(0, 1, 2, 3)):
    for c in keys:
        xa, xb = COMP[c]
        h = level(frac)
        set_liquid(c, xa, xb, lambda x, y, h=h, c=c: h + amp * math.sin(2.2 * t + 1.7 * x + c))
    vis([LIQ[(c, hn)] for c in keys for hn in 'BF'], True)

ANCH = {}
def anchor(name, p): ANCH[name] = Vector(p)

def ground_shadow(cx0, cx1, hw, extra=0.0):
    pts = []
    for (x, y) in ((cx0, -hw), (cx1, -hw), (cx1, hw), (cx0, hw)):
        pts.append(root.matrix_world @ Vector((x, y, 0)))
    ANCH['_shadow'] = pts

# ------------------------------------------------------------------ escenas
T_END = 67.474
def S1(t):  # entrada girando y despiece
    reset()
    u = ease(t, 0.0, 2.8)
    root.location = (lerp(-16, 0, u), lerp(6, 0, u), 0)
    root.rotation_euler = (0, 0, lerp(-2 * PI - 0.6, 0, sm(clamp(t / 3.0))))
    e = eback(t, 4.5, 5.55) if t > 4.5 else 0.0
    explode(e, t)
    az = lerp(-30, -45, ease(t, 0, 7.9)); dist = lerp(17.5, 21, ease(t, 4.2, 6.5))
    orbit((0.0, 0, lerp(1.8, 3.3, ease(t, 4.2, 6.5))), dist, az, lerp(16, 20, ease(t, 0, 7.9)), 35)
    ground_shadow(-5.7, 5.4, 1.4)

def S2(t):  # corte en seccion + manometro
    reset()
    vis(HALF_F, False)
    vis(GAUGE, True)
    sc_ = eback(t, 8.1, 8.6)
    gGauge.scale = (sc_ + 1e-3,) * 3
    jit = 0.035 * math.sin(t * 9) + 0.02 * math.sin(t * 23)
    bump = 0.05 * ease(t, 9.3, 9.7) * (1 - ease(t, 9.9, 10.4))
    gNeedle.rotation_euler = (0, -(lerp(GA0, GA1, 0.08 + bump) + jit - PI / 2), 0)
    static_liquids(t)
    # vapores controlados sobre el liquido
    if t > 12.6:
        k = 0
        for c in range(4):
            for j in range(3):
                o = VAP[k]; k += 1
                ph = (t * 0.25 + j / 3 + c * 0.13) % 1.0
                x = COMPC[c] + 0.55 * math.sin(j * 2.1 + c) + 0.12 * math.sin(t + j)
                z = level(0.55) + 0.12 + 0.45 * ph
                o.location = W2T((x, 0.35, z))
                s = 0.9 * ease(t, 12.6 + 0.15 * k / 4, 13.3 + 0.15 * k / 4) * math.sin(PI * ph) ** 0.5
                o.scale = (s + 1e-3,) * 3; o.hide_render = False
    x = lerp(1.2, -1.6, ease(t, 7.6, 15.8))
    orbit((x, 0, 2.7), 14.5, -90 + lerp(-8, 6, ease(t, 7.6, 15.8)), 14, 35)
    anchor('gauge', W2T((0.0, -0.1, TB + 0.95 + 0.42)))
    anchor('liquid', W2T((COMPC[1], 0.0, level(0.4))))
    ground_shadow(-5.7, 5.4, 1.4)

def S3(t):  # vista trasera, forma ovalada, centro de masa
    reset()
    rock = 0.0
    if t > 19.9: rock = 0.05 * damp(t, 19.9, 1.1, 1.5)
    # balanceo sobre el eje longitudinal (pivote en el suelo, centro)
    root.rotation_euler = (rock, 0, 0)
    az = lerp(-170, -150, ease(t, 15.3, 24.3))
    orbit((-1.0, 0, 1.7), 17.5, az, lerp(9, 12, ease(t, 15.3, 24.3)), 42)
    # punto amarillo: centro de masa (bajo)
    cm = root.matrix_world @ Vector((X0 + TXW - 0.35, 0, 1.72))
    s = eback(t, 17.6, 18.05)
    dot.location = cm; dot.scale = (s + 1e-3,) * 3; dot.hide_render = t < 17.6
    for i, d in enumerate(dotline):
        u = ease(t, 18.0 + i * 0.12, 18.25 + i * 0.12)
        z = 1.48 - i * 0.26
        d.location = root.matrix_world @ Vector((X0 + TXW - 0.35, 0, z))
        d.rotation_euler = root.rotation_euler
        d.scale = (1, 1, u + 1e-3); d.hide_render = u <= 0
    g = ease(t, 18.7, 19.1)
    dotground.location = root.matrix_world @ Vector((X0 + TXW - 0.35, 0, 0.0))
    dotground.scale = (g + 1e-3, g + 1e-3, 1); dotground.hide_render = g <= 0
    # brillo del aluminio
    if t > 21.9:
        p = 0.5 - 0.5 * math.cos(2 * PI * clamp((t - 21.9) / 0.9))
        mixcol('tank', COL['tank'], '#F2F6FA', p * (1 - ease(t, 23.5, 24.0)))
    anchor('oval', W2T((X0, 0, TB * 0.98)))
    anchor('alu', W2T((X0 + 0.6, -TA * 0.96, 0.25)))
    anchor('dot', cm)
    ground_shadow(-5.7, 5.4, 1.4)

def fill_frac(t, t0, t1, f=0.62):
    return f * ease(t, t0, t1)

def S4(t):  # compartimentos
    reset()
    vis(HALF_B + HALF_F, False)
    vis(bulks, True)
    vis([o for ob, of in hatch_pairs for o in ob + of], True)
    shT.hide_render = False; vis(shTr, True)
    a = ease(t, 24.15, 24.9)
    setcol('tankT', COL['tank'], lerp(0.85, 0.16, a))
    for k in range(3):
        u = eback(t, 25.0 + 0.15 * k, 25.55 + 0.15 * k)
        g = GROUPS[f'gBulk{k}'][0]; g.scale = (1, u + 1e-3, u + 1e-3)
    hl = ease(t, 25.7, 25.9) * (1 - ease(t, 26.9, 27.3))
    mixcol('bulk', COL['bulk'], YEL, hl)
    fills = {2: (27.35, 28.6), 3: (27.5, 28.75), 0: (28.1, 29.35), 1: (28.25, 29.5)}
    keys = []
    for c, (t0, t1) in fills.items():
        fr = fill_frac(t, t0, t1)
        if fr > 0.01:
            xa, xb = COMP[c]; h = level(fr)
            amp = 0.03 * (1 - ease(t, t1, t1 + 0.8)) + 0.006
            set_liquid(c, xa, xb, lambda x, y, h=h, amp=amp, c=c: h + amp * math.sin(5 * t + 3 * x + c))
            keys.append(c)
    vis([LIQ[(c, hn)] for c in keys for hn in 'BF'], True)
    orbit((-1.0, 0, 2.0), lerp(19.5, 18.0, ease(t, 24, 31)), lerp(-62, -48, ease(t, 24, 31)), lerp(32, 26, ease(t, 24, 31)), 35)
    anchor('bulk', W2T((0.0, 0.0, TB * 0.97)))
    anchor('gas', W2T((COMPC[3], -0.3, level(0.35))))
    anchor('die', W2T((COMPC[0], -0.3, level(0.35))))
    ground_shadow(-5.7, 5.4, 1.4)

def brake_motion(t, t0, tb, ts, v0=4.0):
    """posicion x del camion: velocidad constante v0 desde t0, frena de tb a ts"""
    if t < tb: return v0 * (t - t0)
    d0 = v0 * (tb - t0); T = ts - tb
    if t < ts:
        x = t - tb; return d0 + v0 * x - 0.5 * (v0 / T) * x * x
    return d0 + 0.5 * v0 * T

def S5a(t):  # rompeolas, frenada en camara lenta
    reset()
    vis(HALF_B + HALF_F, False); vis(bulks, True)
    vis([o for ob, of in hatch_pairs for o in ob + of], True)
    shT.hide_render = False; vis(shTr, True)
    vis(baffles, True)
    for k in range(4):
        u = eback(t, 31.2 + 0.12 * k, 31.7 + 0.12 * k)
        GROUPS[f'gBaf{k}'][0].scale = (1, u + 1e-3, u + 1e-3)
    hl = ease(t, 31.84, 32.1) * (1 - ease(t, 36.4, 36.8) * 0.0)
    mixcol('baffle', COL['baffle'], YEL, hl)
    # movimiento: avanza y frena (camara lenta: frenada de 34.0 a 36.4)
    t0, tb, ts = 32.5, 34.0, 36.4
    v0 = 2.6
    xpos = brake_motion(max(t, t0), t0, tb, ts, v0) if t > t0 else 0.0
    root.location = (xpos, 0, 0)
    roll_wheels(xpos)
    decel = (v0 / (ts - tb)) if tb <= t <= ts else 0.0
    pitch = 0.012 * (decel / (v0 / (ts - tb))) + 0.008 * damp(t, ts, 1.2, 2.0)
    root.rotation_euler = (0, pitch, 0)  # morro baja al frenar (rot +y baja el +x)
    # liquido: inclinacion pequena hacia adelante, frenada por rompeolas
    sl = 0.035 * (ease(t, tb, tb + 0.5) * (1 - ease(t, ts - 0.2, ts + 0.6))) + 0.02 * damp(t, ts, 0.9, 2.2)
    for c in range(4):
        xa, xb = COMP[c]; h = level(0.55); xc = COMPC[c]
        set_liquid(c, xa, xb, lambda x, y, h=h, xc=xc: h + sl * (x - xc) + 0.006 * math.sin(4 * t + 3 * x))
    vis(LIQ_ALL[:8], True)
    cx = TXW + xpos
    orbit((cx - 0.2, 0, 2.0), lerp(18.5, 16.5, ease(t, 30.9, 36.8)), lerp(-58, -88, ease(t, 31.8, 33.6)), lerp(26, 12, ease(t, 31.8, 33.6)), 35)
    anchor('baf', W2T((COMPC[1], -0.3, TB * 0.45)))
    ground_shadow(-5.7, 5.4, 1.4)

def S5b(t):  # tanque de prueba sin rompeolas: ola grande
    reset()
    vis(HALF_B + HALF_F, False)
    vis([o for ob, of in hatch_pairs for o in ob + of], True)
    shT.hide_render = False; vis(shTr, True)
    t0, tb, ts = 36.5, 37.4, 39.0
    v0 = 2.6
    xpos = brake_motion(max(t, t0), t0, tb, ts, v0) if t > t0 else 0.0
    # la ola golpea el frente y empuja el camion hacia adelante
    tw = 39.1
    push = 0.55 * ease(t, tw, tw + 0.5) + 0.0
    xpos += push
    root.location = (xpos, 0, 0)
    roll_wheels(xpos)
    pitch = 0.014 * ease(t, tb, tb + 0.3) * (1 - ease(t, ts, ts + 0.4)) + 0.02 * damp(t, tw, 1.0, 1.8)
    root.rotation_euler = (0, pitch, 0)
    xa, xb = X0 + TTX, X1 - TTX
    h = level(0.55)
    # ola: inclinacion grande + cresta que viaja hacia el frente (+x)
    sl = 0.11 * ease(t, tb, tb + 0.7) * (1 - ease(t, tw + 0.3, tw + 1.2)) - 0.06 * damp(t, tw + 0.4, 0.5, 1.2)
    crest_x = lerp(-3.5, 3.6, ease(t, tb, tw))
    crest_a = 0.45 * ease(t, tb + 0.2, tb + 0.9) * (1 - ease(t, tw + 0.1, tw + 1.0))
    def surf(x, y):
        bump = crest_a * math.exp(-((x - crest_x) / 0.9) ** 2)
        return h + sl * x + bump - crest_a * 0.21 + 0.01 * math.sin(5 * t + 2 * x)
    set_liquid('T', xa, xb, surf, nx=48)
    vis([LIQ[('T', 'B')], LIQ[('T', 'F')]], True)
    cx = TXW + xpos
    orbit((cx - 0.4, 0, 2.0), 16.5, -86, 12, 35)
    anchor('test', W2T((-2.2, 0, TB * 0.95)))
    anchor('wave', W2T((crest_x, -0.2, h + 0.3)))
    ground_shadow(-5.7, 5.4, 1.4)

def S6(t):  # valvula de respiro en corte (primer plano desde atras)
    reset()
    vis(hatch_pairs[0][0] + hatch_pairs[0][1], False)
    vis(VCUT_ALL, True)
    vis(RINGS, False)
    # elevacion / descenso de las piezas
    lift = 0.07 * ease(t, 44.7, 45.1) * (1 - ease(t, 45.9, 46.3))
    gPop.location = (0, 0, lift); set_springs(lift)
    vdown = -0.06 * ease(t, 46.6, 46.9) * (1 - ease(t, 47.8, 48.1))
    gVac.location = (0, 0, vdown)
    # vuelco suave: giro alrededor del eje longitudinal, pivote en la linea de ruedas
    th = math.radians(14) * ease(t, 48.45, 49.55)
    piv = Vector((0, -1.25, 0))
    Mr = Matrix.Translation(piv) @ Matrix.Rotation(-th, 4, 'X') @ Matrix.Translation(-piv)
    root.matrix_world = Mr
    # pendulo: se mantiene vertical respecto al mundo hasta tocar el asiento
    rel = min(th, math.radians(11.5))
    gPend.rotation_euler = (rel, 0, 0)
    hl = ease(t, 42.36, 42.6) * (1 - ease(t, 43.6, 44.0))
    mixcol('valve', COL['valve'], YEL, hl)
    clickhl = ease(t, 49.6, 49.75) * (1 - ease(t, 50.2, 50.5))
    mixcol('plug', COL['plug'], '#FFF6B0', clickhl)
    bpy.context.view_layer.update()
    gvM = gV.matrix_world
    # vapores (presion): suben desde el tanque y salen por la chimenea
    if 43.9 < t < 46.6:
        for i, o in enumerate(VAP[:8]):
            ph = ((t - 43.9) * 0.9 + i / 8)
            if ph > 1.6: continue
            pf = ph % 1.0 if t < 45.0 else ph
            if t < 44.8:   # se acumulan bajo el asiento
                p = (0.05 * math.sin(i * 1.7), 0.08 * math.cos(i * 2.3), -0.35 + 0.35 * clamp((t - 43.9) / 0.9) - 0.12 * (i % 3) / 3)
                s = 0.32 * ease(t, 43.9 + i * 0.04, 44.3 + i * 0.04)
            else:
                q = clamp((t - 44.9 - i * 0.12) / 1.1)
                if q <= 0:
                    p = (0.05 * math.sin(i * 1.7), 0.08 * math.cos(i * 2.3), 0.0); s = 0.32
                elif q < 0.6:
                    z = lerp(0.0, 0.84, q / 0.6)
                    p = (0.0, 0.02 * math.sin(i), z); s = lerp(0.32, 0.22, q / 0.6)
                else:
                    w = (q - 0.6) / 0.4; side = 1 if i % 2 else -1
                    p = (0.0, side * lerp(0.0, 0.55, w), 0.86 + 0.35 * w); s = lerp(0.22, 0.4, w) * (1 - ease(w, 0.7, 1.0))
            o.location = gvM @ Vector(p); o.scale = (s + 1e-3,) * 3
            o.hide_render = s < 0.01
            o.rotation_euler = (0, 0, PI / 2)
    # aire que entra (vacio)
    if 46.5 < t < 48.2:
        for i, o in enumerate(AIR[:6]):
            q = clamp((t - 46.6 - i * 0.16) / 1.2)
            side = 1 if i % 2 else -1
            if q < 0.3:
                w = q / 0.3; p = (0.0, side * lerp(0.5, 0.05, w), lerp(1.1, 0.88, w))
            else:
                w = (q - 0.3) / 0.7; p = (0.0, 0.0, lerp(0.84, -0.3, w))
            s = 0.24 * ease(q, 0, 0.1) * (1 - ease(q, 0.85, 1.0))
            o.location = gvM @ Vector(p); o.scale = (s + 1e-3,) * 3; o.hide_render = s < 0.01
            o.rotation_euler = (0, 0, PI / 2)
    # camara: desde atras, acercamiento a la valvula
    ctr = gvM @ Vector((0, 0, 0.45))
    u = ease(t, 40.2, 42.6)
    d = lerp(9.0, 2.1, u)
    az = lerp(-160, -180, u)
    el = lerp(24, 11, u)
    azr, elr = math.radians(az), math.radians(el)
    loc = ctr + d * Vector((math.cos(elr) * math.cos(azr), math.cos(elr) * math.sin(azr), math.sin(elr)))
    tgt = ctr + Vector((0, 0, lerp(-0.4, 0.0, u)))
    set_cam(loc, tgt, lerp(35, 40, u), roll=0.0)
    anchor('valve', gvM @ Vector((0, 0.17, 0.62)))
    anchor('pend', gvM @ Vector((0, 0.0, 0.57)))
    ground_shadow(-5.7, 5.4, 1.4)

def S7(t):  # proteccion arriba + cierre de emergencia abajo
    reset()
    hl = ease(t, 51.74, 52.0)
    for name in ('ring',):
        mixcol('ring', COL['ring'], YEL, hl * (1 - ease(t, 53.6, 54.0)))
    hb = ease(t, 54.4, 54.7)
    mixcol('bvalve', COL['bvalve'], YEL, hb)
    close = ease(t, 56.38, 56.52)
    for h in BV_HANDLES: h.rotation_euler = (0, 0, close * PI / 2)
    u = ease(t, 52.9, 54.4)
    # arriba: vista alta 3/4 ; abajo: vista baja lateral
    tgt = vl((-1.2, 0, 3.0), (-0.9, -0.6, 1.1), u)
    dist = lerp(12.5, 7.0, u)
    az = lerp(-40, -72, u) + lerp(-3, 3, ease(t, 50.5, 57.3))
    el = lerp(42, -6, u)
    orbit(tgt, dist, az, el, 30)
    anchor('ring', W2T((COMPC[2] - 0.45, -0.45, TB + 0.42)))
    anchor('bv', W2T((COMPC[1], -0.62, -TB * 0.75 - 0.3)))
    ground_shadow(-5.7, 5.4, 1.4)

def S8(t):  # gasolinera: cable a tierra y chispitas
    reset()
    vis(STATION, True); vis(DRIVER, True)
    reel.hide_render = False
    bpy.context.view_layer.update()
    reel_p = reel.matrix_world @ Vector((0, -0.12, 0))
    # chofer camina del camion al poste
    A = Vector((-1.4, -1.95, 0)); B_ = POST + Vector((-0.55, 0.15, 0))
    w = ease(t, 59.6, 60.75)
    pos = A.lerp(B_, w)
    walking = 0 < w < 1
    dirv = (B_ - A).normalized()
    yaw = math.atan2(dirv.y, dirv.x) if t < 60.85 else lerp(math.atan2(dirv.y, dirv.x), math.atan2((POST - B_).y, (POST - B_).x), ease(t, 60.75, 60.95))
    step = math.sin((t - 59.6) * 2 * PI * 1.7) if walking else 0.0
    gDrv.location = pos + Vector((0, 0, abs(step) * 0.04))
    gDrv.rotation_euler = (0, 0, yaw)
    for i, hip in enumerate(LEGS): hip.rotation_euler = (0, (1 if i else -1) * 0.45 * step, 0)
    reach = ease(t, 60.75, 60.95)
    ARMS[0].rotation_euler = (0, -lerp(0.35 * step, 1.25, max(reach, 0.75 if t > 59.6 else 0)), 0) if True else None
    ARMS[1].rotation_euler = (0, -0.4 * step * (1 - reach), 0)
    bpy.context.view_layer.update()
    hand = ARMS[0].matrix_world @ Vector((0, 0, -0.56))
    clampP = POST + Vector((0, 0, 0.74))
    if t < 59.5:
        cend = reel_p + Vector((0.0, -0.1, -0.2))
    elif t < 60.85:
        cend = hand
    else:
        cend = hand.lerp(clampP, ease(t, 60.85, 61.0))
    clamp_o.hide_render = False
    clamp_o.location = cend
    pts = []
    n = 24
    L = (cend - reel_p).length
    sag = 0.45 * clamp(1.2 - L / 6) + 0.1
    for i in range(n):
        u = i / (n - 1)
        p = reel_p.lerp(cend, u)
        p.z = max(0.04, p.z - sag * 4 * u * (1 - u) * (1.0 if L > 0.3 else 0))
        pts.append(p)
    tube(cable_me, pts, 0.035)
    cable.hide_render = False
    hl = ease(t, 60.74, 60.98) * (1 - ease(t, 62.0, 62.4))
    mixcol('cable', COL['cable'], '#7CF29A', hl)
    # chispitas: aparecen en el tanque y bajan por el cable al suelo
    if t > 62.2:
        for i, s in enumerate(SPARKS):
            q = clamp((t - 62.25 - i * 0.32) / 1.25)
            if q <= 0 or q >= 1:
                s.hide_render = True; continue
            if q < 0.85:
                idx = (q / 0.85) * (n - 1); i0 = int(idx); fr = idx - i0
                p = pts[min(i0, n - 1)].lerp(pts[min(i0 + 1, n - 1)], fr)
                p = p + Vector((0, 0, 0.12))
                sc_ = 1.0
            else:
                w = (q - 0.85) / 0.15
                p = POST + Vector((0, 0, lerp(0.7, 0.0, w)))
                sc_ = 1 - w
            s.location = p
            s.scale = (sc_ * (0.85 + 0.25 * math.sin(t * 40 + i)),) * 3
            d = (cam.location - p).normalized()
            s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            s.rotation_euler.z += t * 6 + i
            s.hide_render = False
    # camara
    u = ease(t, 57.0, 59.6)
    v = ease(t, 60.3, 61.6)
    tgt = vl(vl((-0.5, 0.5, 2.4), (-0.4, -2.2, 1.6), u), (0.6, -2.7, 1.3), v)
    dist = lerp(lerp(30, 17, u), 11, v)
    az = lerp(-55, -66, u) + lerp(0, -8, v)
    el = lerp(lerp(30, 24, u), 24, v)
    orbit(tgt, dist, az, el, 35)
    anchor('cable', pts[int(n * 0.62)])

def S9(t):  # se rearma, ultimo giro, fundido
    reset()
    e = 1 - eback(t, 64.82, 65.35) if t > 64.82 else 1.0
    explode(max(e, -0.25), t)
    root.rotation_euler = (0, 0, lerp(0, 2 * PI, sm(clamp((t - 65.2) / 2.1))))
    orbit((0.0, 0, lerp(3.3, 1.9, ease(t, 64.8, 65.6))), lerp(21, 16, ease(t, 64.8, 65.8)), -40, lerp(20, 17, ease(t, 64.8, 66)), 35)
    ground_shadow(-5.7, 5.4, 1.4)

SCENES = [(0.0, S1), (7.85, S2), (15.62, S3), (24.15, S4), (30.9, S5a), (36.78, S5b), (40.2, S6), (50.5, S7), (57.3, S8), (64.7, S9)]
XF = 0.25   # medio ancho del fundido entre escenas

def scenes_for(t):
    out = []
    for i, (t0, fn) in enumerate(SCENES):
        t1 = SCENES[i + 1][0] if i + 1 < len(SCENES) else 999
        if t0 - (XF if i > 0 else 0) <= t < t1 + XF:
            out.append(i)
    return out

def project(p):
    co = world_to_camera_view(sc, cam, Vector(p))
    return [round(co.x * W, 1), round((1 - co.y) * H, 1), round(co.z, 3)]

def render(outdir, f):
    t = f / FPS
    meta = {}
    for i in scenes_for(t):
        ANCH.clear()
        SCENES[i][1](t)
        bpy.context.view_layer.update()
        path = os.path.join(outdir, f'{i}_{f:05d}.png')
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        a = {}
        for k, v in ANCH.items():
            if k == '_shadow': a[k] = [project(p) for p in v]
            else: a[k] = project(v)
        meta[i] = a
    with open(os.path.join(outdir, f'{f:05d}.json'), 'w') as fh:
        json.dump(meta, fh)

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    outdir = args[0]; os.makedirs(outdir, exist_ok=True)
    if args[1] == 'list':
        frames = [int(x) for x in args[2].split(',')]
    else:
        a, b = int(args[1]), int(args[2]); st = int(args[3]) if len(args) > 3 else 1
        frames = list(range(a, b, st))
    for f in frames:
        t0 = time.time()
        if os.path.exists(os.path.join(outdir, f'{f:05d}.json')):
            continue
        render(outdir, f)
        print(f'frame {f} {time.time() - t0:.2f}s', flush=True)
