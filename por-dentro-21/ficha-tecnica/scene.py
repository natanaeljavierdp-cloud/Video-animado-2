import bpy, bmesh, math, sys, json, time, os, random
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
F0 = int(argv[0]) if argv else 0
F1 = int(argv[1]) if len(argv) > 1 else 239
STEP = int(argv[2]) if len(argv) > 2 else 1
OUT = os.path.dirname(os.path.abspath(__file__))
FPS = 24

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def smoother(x): x = clamp(x); return x*x*x*(x*(x*6-15)+10)
def seg(t, a, b): return clamp((t-a)/(b-a))
def lerp(a, b, u): return a+(b-a)*u
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(((v+0.055)/1.055)**2.4 if v > 0.04045 else v/12.92 for v in c)

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
scn = bpy.context.scene; col = scn.collection

def mk_mesh(name, build):
    bm = bmesh.new(); build(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me
def add_box(bm, sx, sy, sz, c=(0, 0, 0)):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co.x = v.co.x*sx+c[0]; v.co.y = v.co.y*sy+c[1]; v.co.z = v.co.z*sz+c[2]
def add_cyl(bm, r, h, c=(0, 0, 0), seg_=20, axis='Z'):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg_, radius1=r, radius2=r, depth=h)
    for v in res['verts']:
        x, y, z = v.co
        if axis == 'X': x, y, z = z, y, x
        if axis == 'Y': x, y, z = x, z, y
        v.co = Vector((x+c[0], y+c[1], z+c[2]))
def add_sphere(bm, r, c=(0, 0, 0), sub=2):
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in res['verts']: v.co += Vector(c)
def obj(name, me, loc=(0, 0, 0), color=(0.5, 0.5, 0.5), bevel=0.0, parent=None, bseg=2, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.color = (*color, 1)
    if parent: o.parent = parent
    if bevel > 0:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = bseg; m.limit_method = 'ANGLE'
    return o
def box(name, sx, sy, sz, loc, color, bevel=0.0, parent=None, bseg=2):
    return obj(name, mk_mesh(name, lambda bm: add_box(bm, sx, sy, sz)), loc, color, bevel, parent, bseg)
def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); col.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e
def tube(name, pts, r, color, parent=None, res=8):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True; cu.resolution_u = res
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); col.objects.link(o); o.color = (*color, 1)
    if parent: o.parent = parent
    return o

GRAPH = srgb('#4A4E55'); GRAPH2 = srgb('#33363B'); BLACK = srgb('#17181B'); DARK = srgb('#2A2D31')
METAL = srgb('#767C85'); LIGHTM = srgb('#8C9198')
RED = srgb('#E0442B'); BLUE = srgb('#2F7DE1'); AMBER = srgb('#D9A21B'); ORANGE = srgb('#F08A24')
FLOOR = srgb('#8A8E94'); FLOOR2 = srgb('#7A7E84')

# ---------------- base (maqueta)
box('base', 7.4, 5.4, 0.36, (0, 0, -0.18), GRAPH2, bevel=0.06, bseg=3)
box('base_lip', 7.5, 5.5, 0.06, (0, 0, -0.33), BLACK, bevel=0.02)
def tiles(bm):
    for i in range(12):
        for j in range(9):
            add_box(bm, 0.57, 0.57, 0.02, (-3.3+i*0.6, -2.4+j*0.6, 0.01))
obj('tiles', mk_mesh('tiles', tiles), color=FLOOR)
def perf(bm):
    for i in range(12):
        add_box(bm, 0.5, 0.5, 0.004, (-3.3+i*0.6, 0.0, 0.022))
obj('perf', mk_mesh('perf', perf), color=FLOOR2)

# ---------------- racks
RW, RD, RH = 0.6, 0.9, 2.0
XS = [-1.625 + i*0.65 for i in range(6)]
ROWS = [(-1.05, -1), (1.05, 1)]   # (y centre, front direction)
rack_me = mk_mesh('rack', lambda bm: add_box(bm, RW, RD, RH))
def front_det(bm):
    for k in range(9):
        add_box(bm, RW-0.1, 0.015, 0.16, (0, 0, 0.18+k*0.2-RH/2))
fdet_me = mk_mesh('fdet', front_det)
def vents(bm):
    for k in range(18):
        add_box(bm, RW-0.16, 0.01, 0.025, (0, 0, 0.1+k*0.1-RH/2))
vent_me = mk_mesh('vents', vents)
rnd = random.Random(4)
NG = 4; led_bms = [bmesh.new() for _ in range(NG)]
HERO = (0, 0)
for ri, (yc, fd) in enumerate(ROWS):
    for i, x in enumerate(XS):
        if (ri, i) == HERO: continue
        obj(f'rack{ri}{i}', rack_me, (x, yc, RH/2+0.02), GRAPH, bevel=0.02)
        obj(f'fd{ri}{i}', fdet_me, (x, yc+fd*(RD/2+0.005), RH/2+0.02), DARK)
        obj(f'vt{ri}{i}', vent_me, (x, yc-fd*(RD/2+0.004), RH/2+0.02), BLACK)
        for k in range(9):
            for m in range(2):
                add_box(led_bms[rnd.randrange(NG)], 0.03, 0.02, 0.02, (x-0.2+m*0.06, yc+fd*(RD/2+0.015), 0.2+k*0.2+0.02))
for g in range(NG):
    me = bpy.data.meshes.new(f'leds{g}'); led_bms[g].to_mesh(me); led_bms[g].free()
    o = obj(f'leds{g}', me, color=RED); o['g'] = g
LEDS = [bpy.data.objects[f'leds{g}'] for g in range(NG)]
# overhead: cable tray with red data cables, amber busbar, blue water pipes
for ri, (yc, fd) in enumerate(ROWS):
    box(f'tray{ri}', 4.2, 0.22, 0.05, (0, yc+fd*0.2, RH+0.35), DARK, bevel=0.01)
    for k in range(3):
        tube(f'cab{ri}{k}', [(-2.1, yc+fd*0.2-0.06+k*0.06, RH+0.39), (2.1, yc+fd*0.2-0.06+k*0.06, RH+0.39)], 0.014, RED)
    for x in XS:
        tube(f'drop{ri}{x}', [(x+0.15, yc+fd*0.2, RH+0.37), (x+0.15, yc+fd*0.2, RH+0.02)], 0.01, RED)
    box(f'bus{ri}', 4.2, 0.07, 0.07, (0, yc-fd*0.25, RH+0.22), AMBER, bevel=0.01)
    for x in XS:
        tube(f'bdrop{ri}{x}', [(x-0.15, yc-fd*0.25, RH+0.19), (x-0.15, yc-fd*0.25, RH+0.02)], 0.012, AMBER)
    for x in (-2.0, 2.0):
        box(f'post{ri}{x}', 0.05, 0.05, 0.4, (x, yc+fd*0.2, RH+0.2), METAL)
# cooling unit + pipes
box('crac', 0.9, 2.6, 2.1, (2.85, 0, 1.07), GRAPH, bevel=0.03)
for k in range(3):
    obj(f'cfan{k}', mk_mesh(f'cf{k}', lambda bm: add_cyl(bm, 0.28, 0.04, seg_=32, axis='X')), (2.39, -0.8+k*0.8, 1.55), BLACK)
    obj(f'chub{k}', mk_mesh(f'ch{k}', lambda bm: add_cyl(bm, 0.08, 0.06, seg_=16, axis='X')), (2.38, -0.8+k*0.8, 1.55), METAL)
for k in range(8):
    box(f'cgr{k}', 0.02, 2.2, 0.04, (2.39, 0, 0.3+k*0.08), BLACK)
for side in (-1, 1):
    tube(f'pipe{side}', [(2.4, side*0.5, 0.12), (2.1, side*0.5, 0.12), (2.1, side*2.05, 0.12), (-2.3, side*2.05, 0.12), (-2.3, side*1.05, 0.12)], 0.045, BLUE)
for x in XS:
    for side in (-1, 1):
        tube(f'pdrop{x}{side}', [(x, side*2.05, 0.12), (x, side*1.5 + side*0.02, 0.12)], 0.025, BLUE)
# heat arcs in hot aisle
HEAT = []
for i, x in enumerate(XS):
    pts = [(x, 0.0, 0.3+z*0.18) if False else (x+0.06*math.sin(z*2.2), 0.0, 0.3+z*0.2) for z in range(9)]
    o = tube(f'heat{i}', pts, 0.018, ORANGE); HEAT.append((o, i))

# ---------------- hero rack (cutaway)
hx, (hy, hfd) = XS[0], ROWS[0]
FRONT_Y = hy - RD/2
box('hr_back', RW, 0.03, RH, (hx, hy+RD/2-0.015, RH/2+0.02), GRAPH)
box('hr_sideR', 0.03, RD, RH, (hx+RW/2-0.015, hy, RH/2+0.02), GRAPH)
box('hr_top', RW, RD, 0.04, (hx, hy, RH), GRAPH, bevel=0.01)
box('hr_bot', RW, RD, 0.04, (hx, hy, 0.04), GRAPH)
for x in (hx-RW/2+0.04, hx+RW/2-0.04):
    for y in (FRONT_Y+0.04, hy+RD/2-0.04):
        box(f'hr_post{x}{y}', 0.03, 0.03, RH-0.05, (x, y, RH/2+0.02), METAL)
side = box('hr_sideL', 0.03, RD, RH, (hx-RW/2+0.015, hy, RH/2+0.02), GRAPH, bevel=0.005)
side_base = side.location.copy()
door_piv = empty('door_piv', (hx+RW/2, FRONT_Y-0.01, 0))
box('door', RW, 0.025, RH-0.02, (-RW/2, 0, RH/2+0.02), GRAPH, bevel=0.008, parent=door_piv)
def door_perf(bm):
    for k in range(30):
        add_box(bm, RW-0.12, 0.01, 0.02, (-RW/2, -0.014, 0.12+k*0.06))
obj('door_perf', mk_mesh('dperf', door_perf), color=BLACK, parent=door_piv)
box('door_handle', 0.03, 0.04, 0.3, (-RW+0.06, -0.03, 1.0), METAL, parent=door_piv)
# section cut edges in red on the cut rack
cut_edges = []
# servers
SZS = [0.2+k*0.2 for k in range(9)]
HS = 4   # hero server index (z=1.0)
SRV_W, SRV_D, SRV_H = 0.5, 0.82, 0.16
def mini_server(bm, z):
    add_box(bm, SRV_W, SRV_D, SRV_H-0.01, (hx, hy, z))
srv_bm = bmesh.new(); srv_front = bmesh.new(); srv_led = bmesh.new()
for k, z in enumerate(SZS):
    if k == HS: continue
    mini_server(srv_bm, z)
    for m in range(5):
        add_box(srv_front, 0.07, 0.01, 0.1, (hx-0.18+m*0.09, FRONT_Y+0.035, z))
    add_box(srv_led, 0.025, 0.01, 0.025, (hx+0.2, FRONT_Y+0.03, z+0.03))
for nm, bm_, c in (('servers', srv_bm, DARK), ('srv_front', srv_front, BLACK), ('srv_led', srv_led, RED)):
    me = bpy.data.meshes.new(nm); bm_.to_mesh(me); bm_.free(); obj(nm, me, color=c, bevel=0)

# hero server (local origin = centre)
srv = empty('hero_srv', (hx, hy, SZS[HS]))
P = {k: empty('p_'+k, parent=srv) for k in ('chassis', 'board', 'gpu', 'cold', 'fans', 'lid', 'bezel')}
def chassis(bm):
    add_box(bm, SRV_W, SRV_D, 0.012, (0, 0, -0.074))
    add_box(bm, 0.012, SRV_D, 0.14, (-SRV_W/2+0.006, 0, 0)); add_box(bm, 0.012, SRV_D, 0.14, (SRV_W/2-0.006, 0, 0))
    add_box(bm, SRV_W, 0.012, 0.14, (0, SRV_D/2-0.006, 0))
obj('chassis', mk_mesh('chs', chassis), color=GRAPH, bevel=0.003, parent=P['chassis'])
def psu(bm):
    add_box(bm, 0.12, 0.2, 0.08, (0.17, 0.28, -0.03))
obj('psu', mk_mesh('psu', psu), color=DARK, bevel=0.005, parent=P['chassis'])
box('board', 0.46, 0.56, 0.01, (0, 0.06, -0.063), BLACK, parent=P['board'])
def bparts(bm):
    for i in range(8): add_box(bm, 0.03, 0.012, 0.035, (-0.2+i*0.055, 0.32, -0.045))   # dimm-like
    for i in range(5): add_box(bm, 0.035, 0.035, 0.02, (-0.19+i*0.04, -0.15, -0.05))
obj('board_parts', mk_mesh('bp', bparts), color=METAL, parent=P['board'])
GPU_POS = [(-0.11, -0.02), (0.11, -0.02), (-0.11, 0.18), (0.11, 0.18)]
def gpus(bm):
    for x, y in GPU_POS:
        add_box(bm, 0.12, 0.12, 0.012, (x, y, -0.052))       # substrate (in red group)
        add_box(bm, 0.07, 0.07, 0.014, (x, y, -0.04))
obj('gpus', mk_mesh('gpus', gpus), color=RED, bevel=0.003, parent=P['gpu'])
def colds(bm):
    for x, y in GPU_POS:
        add_box(bm, 0.12, 0.12, 0.025, (x, y, -0.018))
        add_cyl(bm, 0.008, 0.03, (x-0.03, y+0.04, 0.005), 10); add_cyl(bm, 0.008, 0.03, (x+0.03, y+0.04, 0.005), 10)
obj('colds', mk_mesh('colds', colds), color=METAL, bevel=0.004, parent=P['cold'])
WATER = [(-0.2, 0.37, 0.012), (-0.2, 0.22, 0.012), (-0.14, 0.22, 0.012), (-0.08, 0.22, 0.012), (-0.08, 0.02, 0.012), (-0.14, 0.02, 0.012),
         (-0.14, -0.08, 0.02), (0.08, -0.08, 0.02), (0.08, 0.02, 0.012), (0.14, 0.02, 0.012), (0.14, 0.22, 0.012), (0.08, 0.22, 0.012),
         (0.08, 0.3, 0.012), (0.2, 0.3, 0.012), (0.2, 0.37, 0.012)]
tube('water', WATER, 0.007, BLUE, parent=P['cold'])
tube('manifold', [(-0.23, 0.38, 0.012), (0.23, 0.38, 0.012)], 0.012, BLUE, parent=P['cold'])
FANS = []
for i in range(4):
    fx = -0.18+i*0.12
    fe = empty(f'fan{i}', (fx, -0.27, -0.005), parent=P['fans'])
    def ff(bm):
        add_box(bm, 0.11, 0.035, 0.012, (0, 0, 0.05)); add_box(bm, 0.11, 0.035, 0.012, (0, 0, -0.05))
        add_box(bm, 0.012, 0.035, 0.11, (0.05, 0, 0)); add_box(bm, 0.012, 0.035, 0.11, (-0.05, 0, 0))
    obj(f'fanframe{i}', mk_mesh(f'ff{i}', ff), color=BLACK, parent=fe)
    rot = empty(f'fanrot{i}', parent=fe)
    def blades(bm):
        add_cyl(bm, 0.017, 0.03, (0, 0, 0), 12, axis='Y')
        for b in range(5):
            a = b*2*math.pi/5
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r['verts']:
                x, y, z = v.co.x*0.04, v.co.y*0.006, v.co.z*0.018
                x += 0.025
                ca, sa = math.cos(a), math.sin(a)
                v.co = Vector((x*ca - z*sa, y, x*sa + z*ca))
    obj(f'blades{i}', mk_mesh(f'bl{i}', blades), color=DARK, parent=rot)
    FANS.append(rot)
box('lid', SRV_W, SRV_D, 0.01, (0, 0, 0.075), GRAPH, bevel=0.003, parent=P['lid'])
def lidvent(bm):
    for k in range(8): add_box(bm, 0.3, 0.008, 0.004, (0, -0.3+k*0.02, 0.081))
obj('lidvent', mk_mesh('lv', lidvent), color=BLACK, parent=P['lid'])
box('bezel', SRV_W, 0.015, 0.15, (0, -SRV_D/2-0.008, 0), DARK, bevel=0.003, parent=P['bezel'])
def bezgr(bm):
    for m in range(5): add_box(bm, 0.07, 0.006, 0.1, (-0.18+m*0.09, -SRV_D/2-0.017, 0))
obj('bezgrill', mk_mesh('bzg', bezgr), color=BLACK, parent=P['bezel'])
box('bezled', 0.025, 0.008, 0.025, (0.21, -SRV_D/2-0.018, 0.04), RED, parent=P['bezel'])
# heat waves over GPUs + water dots
GHEAT = []
for j, (x, y) in enumerate(GPU_POS):
    pts = [(x+0.012*math.sin(k*1.6), y, 0.0+k*0.03) for k in range(7)]
    GHEAT.append(tube(f'gheat{j}', pts, 0.006, ORANGE, parent=P['gpu']))
def poly_sample(pts, n):
    V = [Vector(p) for p in pts]; d = [0]
    for a, b in zip(V, V[1:]): d.append(d[-1]+(b-a).length)
    out = []
    for k in range(n):
        s = d[-1]*k/n
        for i in range(len(V)-1):
            if d[i+1] >= s:
                u = (s-d[i])/max(1e-9, d[i+1]-d[i]); out.append(V[i].lerp(V[i+1], u)); break
    return out
WSAMP = poly_sample(WATER, 300)
dme = mk_mesh('wdot', lambda bm: add_sphere(bm, 0.011, sub=1))
WDOTS = [obj(f'wd{k}', dme, (0, 0, 0), srgb('#7FB6FF'), parent=P['cold']) for k in range(14)]

# ---------------- camera
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col.objects.link(cam)
cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = 0.02; cd.clip_end = 200
tgt = empty('tgt'); c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
scn.camera = cam
def orbit(ang, dist, h, center):
    a = math.radians(ang); return (center[0]+dist*math.cos(a), center[1]+dist*math.sin(a), center[2]+h)
OUTX = (hx, hy-0.95, SZS[HS]+0.12)  # pulled-out server spot
KEYS = [  # frame, cam, target, lens
    (0,   orbit(-128, 14.2, 7.0, (0, 0, 0)), (0.15, 0.1, 1.15), 34),
    (60,  orbit(-122, 12.6, 6.3, (0, 0, 0)), (0.0, -0.1, 1.1), 34),
    (110, orbit(-125, 4.2, 2.7, (hx, hy, 0)), (hx, hy-0.35, 1.05), 36),
    (132, orbit(-120, 2.7, 2.3, (hx, hy-0.6, 0)), (hx, hy-0.75, 1.15), 36),
    (150, orbit(-122, 1.75, 2.35, (OUTX[0], OUTX[1], 0)), (OUTX[0], OUTX[1]+0.03, OUTX[2]+0.22), 36),
    (186, orbit(-110, 1.7, 2.4, (OUTX[0], OUTX[1], 0)), (OUTX[0], OUTX[1]+0.03, OUTX[2]+0.26), 36),
    (196, orbit(-106, 1.75, 2.3, (OUTX[0], OUTX[1], 0)), (OUTX[0], OUTX[1]+0.03, OUTX[2]+0.2), 36),
    (239, orbit(-126, 14.2, 6.8, (0, 0, 0)), (0.15, 0.1, 1.75), 34),
]
def hermite(f, idx):
    fs = [k[0] for k in KEYS]; n = len(KEYS)
    vs = [Vector(k[idx]) if idx < 3 else Vector((k[idx], 0, 0)) for k in KEYS]
    def tan(i):
        if i == 0 or i == n-1: return vs[i]*0
        return (vs[i+1]-vs[i-1])/(fs[i+1]-fs[i-1])
    if f <= fs[0]: return vs[0]
    if f >= fs[-1]: return vs[-1]
    for i in range(n-1):
        if fs[i] <= f <= fs[i+1]:
            h = fs[i+1]-fs[i]; u = (f-fs[i])/h
            return (2*u**3-3*u**2+1)*vs[i] + (u**3-2*u**2+u)*h*tan(i) + (-2*u**3+3*u**2)*vs[i+1] + (u**3-u**2)*h*tan(i+1)

EXP = {'chassis': (0, 0, 0), 'board': (0, 0, 0.0), 'gpu': (0, 0, 0.17), 'cold': (0, 0, 0.36), 'fans': (0, -0.32, 0.12),
       'lid': (0, 0.08, 0.6), 'bezel': (0, -0.55, 0.02)}
def state(f):
    t = f/FPS
    cam.location = hermite(f, 1); tgt.location = hermite(f, 2); cd.lens = hermite(f, 3).x
    # LEDs blink
    for o in LEDS:
        g = o['g']; slot = int(t*6 + g*1.3); h = ((slot*2654435761 + g*131) % 1000)/1000
        on = h > 0.4 or t > 8.2
        o.color = (*(RED if on else srgb('#5A2018')), 1)
    # heat arcs in hot aisle: rising loop
    for o, i in HEAT:
        ph = (t*0.6 + i*0.17) % 1.0
        o.location = (0, 0, ph*0.25); s = math.sin(math.pi*ph); o.scale = (1, 1, max(0.001, s))
    # door + side cut
    door_piv.rotation_euler = (0, 0, math.radians(100)*smoother(seg(t, 2.9, 3.6)))
    side.location = side_base + Vector((-0.9*smoother(seg(t, 3.1, 3.8)), 0, 0))
    # server slide out / back
    out = smoother(seg(t, 4.5, 5.35)) * (1 - smoother(seg(t, 8.45, 9.2)))
    srv.location = (hx, hy - 0.95*out, SZS[HS] + 0.12*out)
    # explode (slow) / rearm
    e = smoother(seg(t, 5.55, 7.6))
    if t >= 7.95:
        r = seg(t, 7.95, 8.2); e = 1 - r*r
    for k, p in P.items():
        d = EXP[k]; p.location = (d[0]*e, d[1]*e, d[2]*e)
    pop = 1.0
    if t >= 8.2:
        q = seg(t, 8.2, 8.45); pop = 1 + 0.12*math.sin(math.pi*q)
    srv.scale = (pop,)*3
    for i, fr in enumerate(FANS):
        fr.rotation_euler = (0, t*(14 if 5.5 < t < 8.0 else 26)+i, 0)
    # GPU heat then cooling
    hh = smooth(seg(t, 5.8, 6.3)) * (1 - smooth(seg(t, 6.9, 7.7)))
    for j, o in enumerate(GHEAT):
        ph = (t*1.3 + j*0.23) % 1.0
        o.location = (0, 0, 0.02 + ph*0.05); o.scale = (1, 1, max(0.001, hh*math.sin(math.pi*ph)))
    w_on = smooth(seg(t, 6.6, 6.9)) * (1 - smooth(seg(t, 7.95, 8.1)))
    for k, o in enumerate(WDOTS):
        u = (t*0.45 + k/len(WDOTS)) % 1.0
        o.location = WSAMP[int(u*299)]; o.scale = (max(0.001, w_on),)*3

r = scn.render
r.engine = 'BLENDER_WORKBENCH'; r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 100
r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.studio_light = os.environ.get('PD_SL', 'studio.sl')
sh.color_type = 'OBJECT'
sh.show_cavity = True; sh.cavity_type = os.environ.get('PD_CAV', 'BOTH')
sh.cavity_ridge_factor = 1.2; sh.cavity_valley_factor = 1.2; sh.curvature_ridge_factor = 0.6; sh.curvature_valley_factor = 0.9
sh.show_shadows = os.environ.get('PD_SH', '1') == '1'; sh.shadow_intensity = 0.35
scn.display.shadow_focus = 0.4; scn.display.shadow_shift = 0.1
scn.display.light_direction = (0.45, -0.35, 0.82)
sh.show_specular_highlight = True
scn.display.render_aa = os.environ.get('PD_AA', '8')

from bpy_extras.object_utils import world_to_camera_view
def P2(v):
    p = world_to_camera_view(scn, cam, Vector(v)); return [p.x, p.y, p.z]
proj = {}
for f in range(F0, F1+1, STEP):
    t0 = time.time(); state(f); bpy.context.view_layer.update()
    r.filepath = f'{OUT}/beauty/f{f:04d}.png'
    bpy.ops.render.render(write_still=True)
    mw = lambda name, off=(0, 0, 0): bpy.data.objects[name].matrix_world @ Vector(off)
    proj[f] = {
        'rack': P2((hx+RW/2, FRONT_Y, RH-0.15)),
        'server': P2(mw('bezel', (0.12, -SRV_D/2-0.02, 0.0))),
        'gpu': P2(mw('gpus', (GPU_POS[0][0], GPU_POS[0][1], -0.035))),
        'water': P2(mw('water', (0.02, -0.08, 0.02))),
        'fan': P2(mw(f'fanframe3', (0, 0, 0.0))),
        'center': P2((0, 0, 0.5)),
    }
    print(f'FRAME {f} {time.time()-t0:.2f}s', flush=True)
json.dump(proj, open(f'{OUT}/proj_{F0}_{F1}_{STEP}.json', 'w'))
