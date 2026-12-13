# Por Dentro 21 - Transmision automatica. Construccion de escena + estado por tiempo.
import bpy, bmesh, math, json, os, sys
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

FPS = 24
T_MAIN = 65.5
NFR = int(round(T_MAIN * FPS))
AX = 3.2  # altura del eje de la transmision
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
PI = math.pi

# ------------------------------------------------------------------ util
def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexc(h):
    h = h.lstrip('#')
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))

MATS = {}
def M(name, hx, alpha=1.0):
    m = bpy.data.materials.new(name)
    c = hexc(hx)
    m.diffuse_color = (c[0], c[1], c[2], alpha)
    m.roughness = 0.65
    m.metallic = 0.0
    if alpha < 1.0:
        m.blend_method = 'BLEND'
        m.show_transparent_back = False
    m["base"] = c
    m["alpha"] = alpha
    MATS[name] = m
    return m

def set_hl(m, k):
    """mezcla hacia amarillo de resaltado (k 0..1)"""
    b = m["base"]; y = hexc('#FFD60A')
    a = m.diffuse_color[3]
    m.diffuse_color = (b[0] + (y[0] - b[0]) * k, b[1] + (y[1] - b[1]) * k, b[2] + (y[2] - b[2]) * k, a)

def set_alpha(m, a):
    c = m.diffuse_color
    m.diffuse_color = (c[0], c[1], c[2], a)

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def sstep(x):
    x = clamp(x); return x * x * (3 - 2 * x)

def ease(t, t0, t1):
    if t1 <= t0: return 1.0 if t >= t1 else 0.0
    return sstep((t - t0) / (t1 - t0))

def back_out(x, s=1.9):
    x = clamp(x); x -= 1
    return x * x * ((s + 1) * x + s) + 1

def mk_obj(name, verts, faces, mat, loc=(0, 0, 0), smooth=False, bevel=0.0, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if mat is not None: me.materials.append(mat)
    if bevel > 0:
        md = ob.modifiers.new("bev", 'BEVEL'); md.width = bevel; md.segments = 2
        md.limit_method = 'ANGLE'; md.angle_limit = math.radians(40)
        md.harden_normals = False
    if parent: ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent: e.parent = parent
    return e

def box(name, size, mat, loc=(0, 0, 0), bevel=0.06, parent=None, taper=1.0):
    sx, sy, sz = [s / 2 for s in size]
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx * taper, -sy * taper, sz), (sx * taper, -sy * taper, sz), (sx * taper, sy * taper, sz), (-sx * taper, sy * taper, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mk_obj(name, v, f, mat, loc, bevel=bevel, parent=parent)

def cyl_x(name, r, x0, x1, mat, seg=40, loc=(0, 0, 0), bevel=0.02, parent=None, rin=0.0):
    """cilindro (o tubo si rin>0) a lo largo de X"""
    prof = [(x0, rin), (x0, r), (x1, r), (x1, rin)] if rin > 0 else [(x0, 0.0), (x0, r), (x1, r), (x1, 0.0)]
    return revolve(name, prof, mat, seg=seg, loc=loc, closed=rin > 0, bevel=bevel, parent=parent)

def revolve(name, prof, mat, seg=48, a0=0.0, a1=2 * PI, loc=(0, 0, 0), closed=False, bevel=0.0, smooth=False, parent=None, caps=True):
    """revoluciona perfil [(x,r)] alrededor del eje X.
    closed=True => perfil es lazo cerrado."""
    full = abs((a1 - a0) - 2 * PI) < 1e-6
    n = len(prof)
    ns = seg if full else seg + 1
    verts = []
    for s in range(ns):
        a = a0 + (a1 - a0) * s / seg
        ca, sa = math.cos(a), math.sin(a)
        for (x, r) in prof:
            verts.append((x, r * ca, r * sa))
    faces = []
    npl = n if closed else n - 1
    for s in range(seg):
        s2 = (s + 1) % ns if full else s + 1
        for k in range(npl):
            k2 = (k + 1) % n
            faces.append((s * n + k, s * n + k2, s2 * n + k2, s2 * n + k))
    if not full and caps and closed:
        faces.append(tuple(range(n))[::-1])
        faces.append(tuple((ns - 1) * n + k for k in range(n)))
    # quitar caras degeneradas en r=0
    ob = mk_obj(name, verts, faces, mat, loc, smooth=smooth, bevel=bevel, parent=parent)
    if True:
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me); bm.free()
    return ob

def gear(name, Z, m, x0, x1, mat, internal=False, rhole=0.0, rout=0.0, loc=(0, 0, 0), parent=None, bevel=0.012):
    """engranaje recto a lo largo de X. Dientes centrados en angulos k*2pi/Z.
    externo: hueco interior rhole. interno: aro exterior rout."""
    rp = m * Z / 2
    P = 2 * PI / Z
    prof = []
    if not internal:
        ra, rr = rp + m, rp - 1.25 * m
        for k in range(Z):
            a = k * P
            prof += [(a - 0.30 * P, rr), (a - 0.15 * P, ra), (a + 0.15 * P, ra), (a + 0.30 * P, rr), (a + 0.5 * P, rr)]
    else:
        ra, rr = rp - m, rp + 1.25 * m  # puntas hacia adentro
        for k in range(Z):
            a = k * P
            prof += [(a - 0.30 * P, rr), (a - 0.15 * P, ra), (a + 0.15 * P, ra), (a + 0.30 * P, rr), (a + 0.5 * P, rr)]
    n = len(prof)
    verts = []
    other = rhole if not internal else rout
    for (xx) in (x0, x1):
        for (a, r) in prof:
            verts.append((xx, r * math.cos(a), r * math.sin(a)))
        for (a, r) in prof:
            verts.append((xx, other * math.cos(a), other * math.sin(a)))
    F0, I0, F1, I1 = 0, n, 2 * n, 3 * n
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((F0 + k, I0 + k, I0 + k2, F0 + k2))      # cara x0
        faces.append((F1 + k, F1 + k2, I1 + k2, I1 + k))      # cara x1
        faces.append((F0 + k, F0 + k2, F1 + k2, F1 + k))      # perfil dientes
        faces.append((I0 + k, I1 + k, I1 + k2, I0 + k2))      # hueco/aro
    if internal:
        faces = [f[::-1] for f in faces]
    ob = mk_obj(name, verts, faces, mat, loc, bevel=0, parent=parent)
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return ob

def plate_poly(pts2, alpha, thick):
    """poligono en plano meridional (x,r) a angulo alpha, con espesor tangencial"""
    ca, sa = math.cos(alpha), math.sin(alpha)
    tx, ty = -sa, ca
    v = []
    for sgn in (-1, 1):
        for (x, r) in pts2:
            v.append((x, r * ca + sgn * thick / 2 * tx, r * sa + sgn * thick / 2 * ty))
    n = len(pts2)
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for k in range(n):
        k2 = (k + 1) % n
        f.append((k, k2, n + k2, n + k))
    return v, f

def merge_parts(name, parts, mat, loc=(0, 0, 0), parent=None, smooth=False, bevel=0.0):
    V, F = [], []
    for (v, f) in parts:
        o = len(V); V += v; F += [tuple(i + o for i in ff) for ff in f]
    return mk_obj(name, V, F, mat, loc, smooth=smooth, bevel=bevel, parent=parent)

def text_obj(name, body, size, mat, loc=(0, 0, 0), extrude=0.08, parent=None, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = extrude * 0.25; cu.bevel_resolution = 1
    cu.align_x = align; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.data.materials.append(mat)
    if parent: ob.parent = parent
    return ob

# ------------------------------------------------------------------ build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_shadows = True; sh.shadow_intensity = 0.55
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.curvature_ridge_factor = 0.8; sh.curvature_valley_factor = 0.8
    sh.show_object_outline = True; sh.object_outline_color = (0.0, 0.0, 0.0)
    sh.show_specular_highlight = True
    sc.display.light_direction = (0.35, -0.45, 0.82)
    sc.display.shadow_shift = 0.08; sc.display.shadow_focus = 0.25
    sc.display.render_aa = '5'
    sc.render.image_settings.compression = 15

    P = {}  # registro

    # materiales
    M('floor', '#131C2E'); M('grid', '#25385A'); M('road', '#1A2436'); M('lane', '#F2C230'); M('stopline', '#CCD6E2')
    M('car', '#E3262B', 1.0); M('glass', '#58B8E8', 1.0); M('tire', '#1B1D22'); M('rim', '#B9C0CA'); M('hlight', '#FFF0A0'); M('tlight', '#FF3B3B'); M('trim', '#2B2F37')
    M('engine', '#3A3F47'); M('engcover', '#D62828'); M('metal', '#8D949E'); M('metal2', '#6C737D')
    M('case', '#C9D0DA', 0.32); M('casecut', '#C9D0DA', 0.32)
    M('convcov', '#4A73A8'); M('imp', '#FF8A1F'); M('tur', '#2FCB50'); M('stator', '#22D3EE')
    M('oil', '#B01E45', 0.78)
    M('sun', '#F5C518'); M('planet', '#2F6FE0'); M('ring', '#8A3FD1'); M('carrier', '#C3C9D1')
    M('fric', '#FF8A1F'); M('steel', '#D3D9E0'); M('drum', '#7E8793')
    M('vbody', '#1F6B42'); M('vbody2', '#174F31'); M('cyan', '#22E5FF'); M('reddot', '#FF2A3A')
    M('tcm', '#1F6B42'); M('wire', '#20262E')
    M('pole', '#2A2F38'); M('tl_red', '#FF2A2A'); M('tl_amb', '#5C4A12'); M('tl_grn', '#0F4A22')
    M('panel', '#2A3242'); M('letter', '#E8EDF3'); M('letterD', '#FFD60A'); M('qmark', '#FFD60A'); M('knob', '#E3262B')
    M('pump', '#7C838D'); M('pumpgear', '#A2A9B3')
    M('band', '#5D6470'); M('panmat', '#D3D9E0')

    # ---------------- piso y cuadricula
    R = 70
    box('floor', (2 * R, 2 * R, 0.2), MATS['floor'], (0, 0, -0.1), bevel=0)
    gl = []
    step = 2.0
    for i in range(-30, 31):
        c = i * step
        # lineas finas
        for (x0, x1, y0, y1) in ((c - 0.025, c + 0.025, -60, 60), (-60, 60, c - 0.025, c + 0.025)):
            v = [(x0, y0, 0.002), (x1, y0, 0.002), (x1, y1, 0.002), (x0, y1, 0.002)]
            gl.append((v, [(0, 1, 2, 3)]))
    merge_parts('grid', gl, MATS['grid'])
    # carretera
    box('road', (120, 16, 0.02), MATS['road'], (5, 0, 0.012), bevel=0)
    dl = []
    for i in range(-12, 14):
        x = i * 5.0
        v = [(x, -0.15, 0.03), (x + 2.6, -0.15, 0.03), (x + 2.6, 0.15, 0.03), (x, 0.15, 0.03)]
        dl.append((v, [(0, 1, 2, 3)]))
    merge_parts('lanes', dl, MATS['lane'], loc=(0, 6.6, 0))
    box('stopline', (0.8, 16, 0.03), MATS['stopline'], (-11.5, 0, 0.03), bevel=0)

    # ---------------- semaforo
    tl = empty('tlight_root', (-14.5, -9.0, 0))
    cyl_z = lambda name, r, h, mat, loc, parent: rotz_cyl(name, r, h, mat, loc, parent)
    rotz_cyl('pole', 0.28, 15.5, MATS['pole'], (0, 0, 0), tl)
    rotz_cyl('pole_base', 0.8, 0.4, MATS['pole'], (0, 0, 0), tl)
    hs = box('tl_house', (1.6, 1.8, 5.2), MATS['pole'], (0, 0, 15.0), bevel=0.25, parent=tl)
    for i, (mn, z) in enumerate((('tl_red', 16.6), ('tl_amb', 15.0), ('tl_grn', 13.4))):
        for sx in (1, -1):
            o = rotx_disc('lamp_%s_%d' % (mn, sx), 0.58, 0.12, MATS[mn], (sx * 0.84, 0, z), tl)
            # visera
            box('visor_%s_%d' % (mn, sx), (0.6, 1.5, 0.12), MATS['pole'], (sx * 1.05, 0, z + 0.68), bevel=0.04, parent=tl)

    # ---------------- motor
    eng = empty('engine_root', (-1.45, 0, AX))
    box('eng_block', (2.3, 1.9, 1.9), MATS['engine'], (0, 0, 0), bevel=0.12, parent=eng)
    box('eng_head', (2.2, 1.5, 0.5), MATS['engine'], (0, 0, 1.15), bevel=0.1, parent=eng)
    box('eng_cover', (2.1, 1.3, 0.38), MATS['engcover'], (0, 0, 1.55), bevel=0.14, parent=eng)
    box('eng_sump', (2.0, 1.5, 0.6), MATS['metal2'], (0, 0, -1.2), bevel=0.1, parent=eng)
    for i in range(4):
        rotz_cyl('eng_plug%d' % i, 0.07, 0.28, MATS['metal'], (-0.75 + i * 0.5, 0, 1.72), eng)
    cyl_x('eng_pulley', 0.45, -1.35, -1.15, MATS['metal'], parent=eng)
    cyl_x('eng_pulley2', 0.28, -1.30, -1.15, MATS['metal2'], loc=(0, 0.55, 0.75), parent=eng)
    for i in range(4):
        box('eng_exh%d' % i, (0.22, 0.5, 0.22), MATS['metal2'], (-0.75 + i * 0.5, -1.1, 0.75), bevel=0.05, parent=eng)
    P['engine'] = eng
    fp = cyl_x('flexplate', 1.5, -0.04, 0.0, MATS['metal2'], seg=56, bevel=0.0)
    fp.location = (-0.12, 0, AX)
    P['flexplate'] = fp

    # ---------------- convertidor de par
    R0, r0 = 0.82, 0.36
    def half_torus(sgn, n=20, inner=0.0):
        prof = []
        for i in range(n + 1):
            b = -PI / 2 + PI * i / n
            prof.append((sgn * (r0 + inner) * math.cos(b), R0 + (r0 + inner) * math.sin(b)))
        return prof
    # Impulsor (lado transmision): carcasa trasera azul + alabes naranja
    imp = empty('imp_root', (0.62, 0, AX))
    outer = half_torus(+1, inner=0.06)
    inner = half_torus(+1, inner=0.0)[::-1]
    revolve('imp_shell', outer + inner, MATS['convcov'], seg=56, closed=True, smooth=True, parent=imp)
    # anillo/nucleo
    blades = []
    for k in range(18):
        a = 2 * PI * k / 18
        pts = [(0.0, R0 - r0 * 0.98)] + [(r0 * 0.98 * math.cos(b), R0 + r0 * 0.98 * math.sin(b)) for b in np.linspace(-PI / 2 + 0.1, PI / 2 - 0.1, 9)] + [(0.0, R0 + r0 * 0.98)]
        blades.append(plate_poly(pts, a, 0.035))
    merge_parts('imp_blades', blades, MATS['imp'], parent=imp)
    revolve('imp_core', [(0.0, R0 - 0.11), (0.1, R0 - 0.1), (0.1, R0 + 0.1), (0.0, R0 + 0.11)], MATS['imp'], seg=40, closed=True, parent=imp)
    cyl_x('imp_hub', 0.42, 0.0, 0.42, MATS['convcov'], parent=imp, rin=0.18)
    P['imp'] = imp
    # Turbina (lado motor) verde
    tur = empty('tur_root', (0.62, 0, AX))
    outer = half_torus(-1, inner=0.06)
    inner = half_torus(-1, inner=0.0)[::-1]
    revolve('tur_shell', outer[::-1] + inner[::-1], MATS['tur'], seg=56, closed=True, smooth=True, parent=tur)
    blades = []
    for k in range(16):
        a = 2 * PI * k / 16 + 0.1
        pts = [(0.0, R0 - r0 * 0.98)] + [(-r0 * 0.98 * math.cos(b), R0 + r0 * 0.98 * math.sin(b)) for b in np.linspace(-PI / 2 + 0.1, PI / 2 - 0.1, 9)] + [(0.0, R0 + r0 * 0.98)]
        blades.append(plate_poly(pts, a, 0.035))
    merge_parts('tur_blades', blades, MATS['tur'], parent=tur)
    revolve('tur_core', [(0.0, R0 - 0.11), (-0.1, R0 - 0.1), (-0.1, R0 + 0.1), (0.0, R0 + 0.11)], MATS['tur'], seg=40, closed=True, parent=tur)
    cyl_x('tur_hub', 0.3, -0.42, 0.0, MATS['tur'], parent=tur, rin=0.1)
    P['tur'] = tur
    # Estator (centro) cian
    sta = empty('sta_root', (0.62, 0, AX))
    cyl_x('sta_hub', 0.3, -0.09, 0.09, MATS['stator'], parent=sta, rin=0.12)
    bl = []
    for k in range(11):
        a = 2 * PI * k / 11
        pts = [(-0.1, 0.28), (0.1, 0.28), (0.12, 0.56), (-0.06, 0.58)]
        bl.append(plate_poly(pts, a, 0.06))
    merge_parts('sta_blades', bl, MATS['stator'], parent=sta)
    P['sta'] = sta
    # Tapa frontal (lado motor) azul acero
    cov = empty('cov_root', (0.62, 0, AX))
    prof = [(-0.5, 0.0), (-0.5, 1.05), (-0.42, 1.24), (-0.2, 1.30), (0.0, 1.30), (0.0, 1.22), (-0.2, 1.22), (-0.36, 1.17), (-0.42, 1.0), (-0.42, 0.0)]
    revolve('cov_shell', prof, MATS['convcov'], seg=56, closed=True, smooth=False, parent=cov)
    for k in range(6):
        a = 2 * PI * k / 6
        o = cyl_x('cov_lug%d' % k, 0.09, -0.6, -0.5, MATS['metal'], seg=12, parent=cov, loc=(0, 0.95 * math.cos(a), 0.95 * math.sin(a)))
    cyl_x('cov_pilot', 0.16, -0.66, -0.5, MATS['metal'], seg=20, parent=cov)
    P['cov'] = cov

    # ---------------- bomba de aceite (gerotor)
    pump = empty('pump_root', (1.2, 0, AX))
    cyl_x('pump_body', 1.12, -0.15, 0.15, MATS['pump'], parent=pump, rin=0.62)
    cyl_x('pump_face', 0.62, 0.08, 0.15, MATS['pump'], parent=pump, rin=0.18)
    gear('pump_gear_in', 10, 0.07, -0.13, 0.1, MATS['pumpgear'], rhole=0.18, parent=pump)
    gear('pump_gear_out', 11, 0.1, -0.13, 0.1, MATS['metal2'], internal=True, rout=0.62, parent=pump, loc=(0, 0.04, 0))
    for k in range(8):
        a = 2 * PI * k / 8 + 0.2
        cyl_x('pump_bolt%d' % k, 0.06, 0.15, 0.22, MATS['metal'], seg=10, parent=pump, loc=(0, 0.9 * math.cos(a), 0.9 * math.sin(a)))
    P['pump'] = pump

    # ---------------- paquetes de embrague
    def clutch_pack(nm, xc, n=4, ro=0.92, ri=0.46):
        root = empty(nm + '_root', (xc, 0, AX))
        drum = cyl_x(nm + '_drum', ro + 0.12, -0.42, 0.42, MATS['drum'], parent=root, rin=ro + 0.04, seg=48)
        # tambor cortado: solo mitad trasera visible -> usamos revolve parcial
        bpy.data.objects.remove(drum)
        revolve(nm + '_drum', [(-0.42, ro + 0.04), (-0.42, ro + 0.13), (0.42, ro + 0.13), (0.42, ro + 0.04)], MATS['drum'], seg=36, a0=0.35 * PI, a1=1.45 * PI, closed=True, parent=root)
        cyl_x(nm + '_back', ro + 0.13, 0.42, 0.5, MATS['drum'], parent=root, rin=0.2)
        piston = cyl_x(nm + '_piston', ro, 0.0, 0.1, MATS['metal'], parent=root, rin=ri)
        piston.location.x = 0.28
        fr, st = [], []
        objs = []
        for i in range(2 * n):
            isf = (i % 2 == 0)
            o = cyl_x('%s_disc%d' % (nm, i), ro - (0.06 if isf else 0.0), -0.025, 0.025, MATS['fric'] if isf else MATS['steel'], parent=root,
                      rin=ri - (0.0 if isf else -0.06), seg=48, bevel=0.008)
            objs.append(o)
        hub = cyl_x(nm + '_hub', ri - 0.02, -0.45, 0.4, MATS['metal2'], parent=root, rin=0.16)
        P[nm] = root
        P[nm + '_discs'] = objs
        P[nm + '_piston'] = piston
        return root
    clutch_pack('clA', 1.85)
    clutch_pack('clB', 3.2)

    # ---------------- trenes planetarios
    Zs, Zp, Zr, mod = 24, 12, 48, 0.05
    def planetary(nm, xc, w=0.34):
        root = empty(nm + '_root', (xc, 0, AX))
        sun = empty(nm + '_sun', (0, 0, 0), root)
        gear(nm + '_sungear', Zs, mod, -w / 2, w / 2, MATS['sun'], rhole=0.12, parent=sun)
        cyl_x(nm + '_sunshaft', 0.12, -0.55, w / 2, MATS['sun'], parent=sun, seg=20)
        car = empty(nm + '_car', (0, 0, 0), root)
        cyl_x(nm + '_carplate', 1.0, w / 2 + 0.03, w / 2 + 0.12, MATS['carrier'], parent=car, rin=0.2, seg=56)
        cyl_x(nm + '_carhub', 0.22, w / 2 + 0.1, 0.45, MATS['carrier'], parent=car, rin=0.13, seg=24)
        planets = []
        rc = mod * (Zs + Zp) / 2
        for k in range(3):
            ph = 2 * PI * k / 3
            pe = empty('%s_pl%d' % (nm, k), (0, rc * math.cos(ph), rc * math.sin(ph)), car)
            gear('%s_plg%d' % (nm, k), Zp, mod, -w / 2 + 0.01, w / 2 - 0.01, MATS['planet'], rhole=0.06, parent=pe)
            cyl_x('%s_pin%d' % (nm, k), 0.06, -w / 2 - 0.03, w / 2 + 0.06, MATS['carrier'], parent=pe, seg=14)
            pe["ph"] = ph
            planets.append(pe)
        ring = empty(nm + '_ring', (0, 0, 0), root)
        gear(nm + '_ringgear', Zr, mod, -w / 2, w / 2, MATS['ring'], internal=True, rout=1.3, parent=ring)
        P[nm] = root; P[nm + '_sun'] = sun; P[nm + '_car'] = car; P[nm + '_ring'] = ring; P[nm + '_planets'] = planets
        return root
    planetary('pg1', 2.55)
    planetary('pg2', 3.9)
    P['Z'] = (Zs, Zp, Zr)

    # ---------------- ejes
    cyl_x('input_shaft', 0.11, 0.1, 2.6, MATS['metal'], seg=20, loc=(0, 0, AX))
    out = empty('out_root', (4.6, 0, AX))
    cyl_x('out_shaft', 0.14, -0.4, 2.2, MATS['metal'], seg=24, parent=out)
    cyl_x('out_flange', 0.38, 2.2, 2.32, MATS['metal2'], seg=28, parent=out)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        cyl_x('out_bolt%d' % k, 0.05, 2.32, 2.4, MATS['metal'], seg=8, parent=out, loc=(0, 0.26 * math.cos(a), 0.26 * math.sin(a)))
    P['out'] = out
    # banda de freno (alrededor del tambor B)
    band = revolve('band', [(-0.2, 1.1), (-0.2, 1.17), (0.2, 1.17), (0.2, 1.1)], MATS['band'], seg=40, a0=-0.6 * PI, a1=0.4 * PI, closed=True)
    band.location = (3.2, 0, AX)
    P['band'] = band

    # ---------------- carcasa (aluminio, corte semitransparente)
    case = empty('case_root', (0, 0, AX))
    prof_out = [(-0.25, 1.62), (0.9, 1.62), (1.3, 1.38), (4.6, 1.38), (4.9, 0.7), (6.4, 0.6), (6.4, 0.52), (4.85, 0.62), (4.55, 1.31), (1.3, 1.31), (0.88, 1.55), (-0.25, 1.55)]
    revolve('case_shell', prof_out, MATS['case'], seg=56, a0=0.25 * PI, a1=1.75 * PI, closed=True, parent=case, smooth=False)
    # costillas
    for i, x in enumerate((-0.25, 1.3, 3.0, 4.6)):
        r = 1.66 if x < 1 else 1.42
        revolve('case_rib%d' % i, [(x - 0.05, r - 0.08), (x - 0.05, r), (x + 0.05, r), (x + 0.05, r - 0.08)], MATS['casecut'], seg=40, a0=0.25 * PI, a1=1.75 * PI, closed=True, parent=case)
    P['case'] = case
    # cuerpo de valvulas
    vb = empty('vb_root', (3.0, 0, AX - 1.62))
    box('vb_main', (2.8, 1.5, 0.36), MATS['vbody'], (0, 0, 0), bevel=0.05, parent=vb)
    box('vb_plate', (2.9, 1.6, 0.06), MATS['metal'], (0, 0, 0.21), bevel=0.01, parent=vb)
    box('vb_main2', (2.6, 1.3, 0.22), MATS['vbody2'], (0, 0, -0.29), bevel=0.04, parent=vb)
    for i in range(6):
        o = cyl_x('vb_spool%d' % i, 0.08, -0.7, 0.7, MATS['metal'], seg=14, parent=vb, loc=(0, -0.78, -0.25 + 0.0))
        o.rotation_euler.z = PI / 2
        o.location = (-1.1 + i * 0.44, -0.0, -0.42)
    for i in range(4):
        so = rotz_cyl('vb_sol%d' % i, 0.13, 0.32, MATS['vbody2'], (-0.9 + i * 0.6, 0.5, -0.56), vb)
        rotz_cyl('vb_solc%d' % i, 0.07, 0.08, MATS['cyan'], (-0.9 + i * 0.6, 0.5, -0.6), vb)
    # canales en relieve
    ch = []
    import random
    rnd = random.Random(7)
    for i in range(14):
        x0 = rnd.uniform(-1.25, 0.9); y0 = rnd.uniform(-0.6, 0.6); L = rnd.uniform(0.25, 0.7)
        if i % 2:
            v = [(x0, y0 - 0.03, -0.18), (x0 + L, y0 - 0.03, -0.18), (x0 + L, y0 + 0.03, -0.18), (x0, y0 + 0.03, -0.18)]
        else:
            v = [(x0 - 0.03, y0 - L / 2, -0.18), (x0 + 0.03, y0 - L / 2, -0.18), (x0 + 0.03, y0 + L / 2, -0.18), (x0 - 0.03, y0 + L / 2, -0.18)]
        ch.append((v, [(0, 1, 2, 3)]))
    merge_parts('vb_channels', ch, MATS['cyan'], loc=(0, 0, -0.235), parent=vb)
    P['vb'] = vb
    # carter / pan
    pan = empty('pan_root', (3.0, 0, AX - 2.25))
    box('pan_main', (3.1, 1.8, 0.42), MATS['panmat'], (0, 0, 0), bevel=0.12, parent=pan, taper=1.04)
    box('pan_lip', (3.3, 2.0, 0.06), MATS['panmat'], (0, 0, 0.22), bevel=0.02, parent=pan)
    rotz_cyl('pan_drain', 0.1, 0.08, MATS['metal2'], (0.9, 0, -0.25), pan)
    box('filter', (1.6, 1.0, 0.16), MATS['metal2'], (0, 0, 0.08), bevel=0.04, parent=pan)
    P['pan'] = pan
    # computadora (TCM)
    tcm = empty('tcm_root', (3.0, -1.75, AX - 0.35))
    box('tcm_box', (1.3, 0.34, 0.95), MATS['tcm'], (0, 0, 0), bevel=0.06, parent=tcm)
    for i in range(6):
        box('tcm_fin%d' % i, (0.06, 0.1, 0.8), MATS['vbody2'], (-0.5 + i * 0.2, -0.2, 0), bevel=0.0, parent=tcm)
    box('tcm_conn', (0.4, 0.22, 0.2), MATS['wire'], (0.35, 0.0, -0.55), bevel=0.03, parent=tcm)
    dots = []
    for i in range(4):
        for j in range(3):
            d = uvsphere('tcm_dot%d_%d' % (i, j), 0.045, MATS['cyan'], (-0.39 + i * 0.26, -0.27, -0.22 + j * 0.22), tcm)
            dots.append(d)
    P['tcm'] = tcm; P['tcm_dots'] = dots

    # ---------------- auto (maqueta grande que contiene el tren motriz)
    car = empty('car_root', (0, 0, 0))
    body = empty('car_body', (0, 0, 0), car)
    box('car_lower', (29.0, 8.8, 3.5), MATS['car'], (6.0, 0, 3.35), bevel=0.9, parent=body)
    box('car_cabin', (12.5, 8.0, 3.4), MATS['car'], (8.6, 0, 6.6), bevel=1.0, parent=body, taper=0.86)
    for sx in (1, -1):
        box('car_win_side%d' % sx, (10.0, 0.1, 2.2), MATS['glass'], (8.6, sx * 3.72, 6.75), bevel=0.3, parent=body, taper=0.92)
    box('car_wind_f', (0.1, 6.6, 2.4), MATS['glass'], (2.55, 0, 6.65), bevel=0.25, parent=body).rotation_euler.y = math.radians(-24)
    box('car_wind_r', (0.1, 6.6, 2.4), MATS['glass'], (14.7, 0, 6.65), bevel=0.25, parent=body).rotation_euler.y = math.radians(24)
    for sy in (1, -1):
        box('car_head%d' % sy, (0.3, 1.8, 0.8), MATS['hlight'], (-8.5, sy * 2.9, 3.9), bevel=0.2, parent=body)
        box('car_tail%d' % sy, (0.3, 1.8, 0.7), MATS['tlight'], (20.5, sy * 2.9, 4.0), bevel=0.2, parent=body)
    box('car_grille', (0.3, 3.0, 0.9), MATS['trim'], (-8.5, 0, 3.0), bevel=0.15, parent=body)
    box('car_bump_f', (0.9, 9.0, 0.7), MATS['trim'], (-8.6, 0, 1.95), bevel=0.3, parent=body)
    box('car_bump_r', (0.9, 9.0, 0.7), MATS['trim'], (20.6, 0, 1.95), bevel=0.3, parent=body)
    P['car_body'] = body
    wheels = []
    for (x, y) in ((-4.8, 4.9), (-4.8, -4.9), (16.0, 4.9), (16.0, -4.9)):
        w = empty('wheel_%d_%d' % (x, y), (x, y, 2.25), car)
        t = revolve('tire_%d_%d' % (x, y), [(-0.75, 1.3), (-0.8, 1.9), (-0.6, 2.25), (0.6, 2.25), (0.8, 1.9), (0.75, 1.3)], MATS['tire'], seg=40, closed=True, smooth=True, parent=w)
        t.rotation_euler.z = PI / 2
        rr = revolve('rim_%d_%d' % (x, y), [(-0.78, 0.0), (-0.78, 1.32), (0.78, 1.32), (0.78, 0.0)], MATS['rim'], seg=32, closed=False, parent=w)
        rr.rotation_euler.z = PI / 2
        for k in range(5):
            a = 2 * PI * k / 5
            b = box('lug_%d_%d_%d' % (x, y, k), (0.25, 0.1, 0.25), MATS['trim'], (0.75 * math.cos(a), 0.82 * (1 if y > 0 else -1), 0.75 * math.sin(a)), bevel=0.03, parent=w)
        wheels.append(w)
    P['wheels'] = wheels
    # arboles: cardan + ejes
    cyl_x('driveshaft', 0.16, 7.0, 15.6, MATS['metal'], seg=18, loc=(0, 0, 0), parent=car).location = (0, 0, 0)
    ds = bpy.data.objects['driveshaft']; ds.location = (0, 0, AX)
    # inclinar hacia el diferencial
    diff = uvsphere('diff', 0.75, MATS['metal2'], (16.0, 0, 2.25), car)
    ax_r = box('axle_r', (0.32, 9.6, 0.32), MATS['metal'], (16.0, 0, 2.25), bevel=0.08, parent=car)
    ax_f = box('axle_f', (0.32, 9.6, 0.32), MATS['metal'], (-4.8, 0, 2.25), bevel=0.08, parent=car)
    P['car'] = car

    # ---------------- palanca (consola gigante flotante)
    sh_root = empty('shifter_root', (-12.0, -16.0, 0.0))
    box('sh_base', (3.4, 2.6, 1.0), MATS['panel'], (0, 0, 0.5), bevel=0.3, parent=sh_root)
    pnl = box('sh_panel', (3.0, 0.5, 6.2), MATS['panel'], (0, 0, 4.0), bevel=0.25, parent=sh_root)
    letters = {}
    for i, L in enumerate('PRND'):
        o = text_obj('sh_' + L, L, 1.05, MATS['letter'] if L != 'D' else MATS['letter'], (-0.55, -0.3, 6.0 - i * 1.35), extrude=0.06, parent=sh_root)
        o.rotation_euler.x = PI / 2
        letters[L] = o
    M('letterD2', '#E8EDF3')
    letters['D'].data.materials[0] = MATS['letterD2']
    slot = box('sh_slot', (0.3, 0.1, 4.6), MATS['wire'], (0.75, -0.27, 4.0), bevel=0.08, parent=sh_root)
    knob = empty('sh_knob', (0.75, -0.6, 6.0), sh_root)
    rotz_cyl('sh_stick', 0.12, 0.6, MATS['metal'], (0, 0.0, 0), knob).rotation_euler.x = PI / 2
    uvsphere('sh_ball', 0.42, MATS['knob'], (0, -0.6, 0), knob)
    P['shifter'] = sh_root; P['letters'] = letters; P['knob'] = knob
    # signo de pregunta
    q = text_obj('qmark', '?', 6.5, MATS['qmark'], (6.0, 0, 13.0), extrude=0.35)
    q.rotation_euler.x = PI / 2
    P['qmark'] = q

    # ---------------- particulas: aceite (convertidor), puntos cian, puntos rojos
    oil = [uvsphere('oil%d' % i, 0.075, MATS['oil'], (0, 0, -5), None, seg=8) for i in range(56)]
    P['oil'] = oil
    cy = [uvsphere('cy%d' % i, 0.06, MATS['cyan'], (0, 0, -5), None, seg=8) for i in range(16)]
    P['cyan'] = cy
    rd = [uvsphere('rd%d' % i, 0.07, MATS['reddot'], (0, 0, -5), None, seg=8) for i in range(18)]
    P['red'] = rd
    # cable TCM -> cuerpo de valvulas (se actualiza por estado)
    P['wire'] = None

    # camara
    cd = bpy.data.cameras.new('cam'); cd.lens = 35; cd.sensor_fit = 'AUTO'; cd.sensor_width = 36
    cd.clip_start = 0.05; cd.clip_end = 400
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    P['cam'] = cam
    # simplificacion: sin sombra proyectada en piezas de muchos dientes / pequenas (siguen visibles)
    keys = ('gear', 'plg', 'blades', 'case', 'oil', 'cy', 'rd', 'tcm_dot', 'grid', 'lanes', 'channels', 'lug', 'bolt', 'pin', 'disc', 'fin', 'spool', 'sol', 'rib', 'core', 'floor', 'road', 'stopline')
    for ob in bpy.data.objects:
        if ob.type in ('MESH', 'FONT') and (any(k in ob.name for k in keys) or ob.name.startswith('pg1')):
            ob.display.show_shadows = False
    return P

def rotz_cyl(name, r, h, mat, loc, parent):
    """cilindro vertical (eje Z), base en loc z"""
    seg = 24
    v = []
    for z in (0.0, h):
        for s in range(seg):
            a = 2 * PI * s / seg
            v.append((r * math.cos(a), r * math.sin(a), z))
    f = [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]
    for s in range(seg):
        s2 = (s + 1) % seg
        f.append((s, s2, seg + s2, seg + s))
    return mk_obj(name, v, f, mat, loc, bevel=min(0.04, r * 0.3), parent=parent)

def rotx_disc(name, r, h, mat, loc, parent):
    o = cyl_x(name, r, -h / 2, h / 2, mat, seg=24, parent=parent, bevel=0.02)
    o.location = loc
    return o

def uvsphere(name, r, mat, loc, parent, seg=16):
    v = []
    rings = max(4, seg // 2)
    for i in range(1, rings):
        th = PI * i / rings
        for s in range(seg):
            a = 2 * PI * s / seg
            v.append((r * math.sin(th) * math.cos(a), r * math.sin(th) * math.sin(a), r * math.cos(th)))
    v.append((0, 0, r)); v.append((0, 0, -r))
    top, bot = len(v) - 2, len(v) - 1
    f = []
    for i in range(rings - 2):
        for s in range(seg):
            s2 = (s + 1) % seg
            f.append((i * seg + s, (i + 1) * seg + s, (i + 1) * seg + s2, i * seg + s2))
    for s in range(seg):
        s2 = (s + 1) % seg
        f.append((top, s, s2))
        f.append((bot, (rings - 2) * seg + s2, (rings - 2) * seg + s))
    return mk_obj(name, v, f, mat, loc, smooth=True, parent=parent)
