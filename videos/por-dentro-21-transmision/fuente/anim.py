# Estado de la escena por tiempo, camara, cinematica, anclas de etiquetas
import bpy, math, json, sys, os, time
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(__file__))
from scene3d import *

# ---------------------------------------------------------------- explosion
EXP = {  # nombre: (dx,dy,dz, orden)
    'engine': (-2.6, 0, 0, 0), 'flexplate': (-2.0, 0, 0, 1),
    'cov': (-2.1, 0, 0, 2), 'tur': (-1.35, 0, 0, 3), 'sta': (-0.75, 0, 0, 4), 'imp': (-0.2, 0, 0, 5),
    'pump': (0.6, 0, 0, 6), 'clA': (1.2, 0, 0, 7), 'pg1': (2.0, 0, 0, 8), 'clB': (2.9, 0, 0, 9), 'band': (2.9, 0, 0.0, 9),
    'pg2': (3.7, 0, 0, 10), 'out': (4.5, 0, 0, 11), 'input_shaft': (1.0, 0, 0, 6),
    'case': (0, 5.5, 5.0, -1), 'vb': (2.0, -2.6, -0.5, 7), 'pan': (2.0, 0, -0.55, 8), 'tcm': (2.0, -2.6, 0.0, 9),
}
T_EXP0, T_EXP1 = 8.9, 11.2     # desarmado
T_RE0, T_RE1 = 62.4, 63.4      # rearmado (pop)

def explode_factor(t, order):
    if t < T_RE0 - 0.5:
        if order < 0:
            return ease(t, T_EXP0 - 0.3, T_EXP0 + 0.9)
        d = 0.11 * order
        return ease(t, T_EXP0 + 0.4 + d, T_EXP0 + 1.3 + d)
    # rearmado con rebote
    if order < 0:
        x = clamp((t - (T_RE0 + 0.35)) / 0.65)
    else:
        x = clamp((t - (T_RE0 + 0.03 * order)) / 0.55)
    return 1.0 - back_out(x, 1.6)

# ---------------------------------------------------------------- cinematica
Zs, Zp, Zr = 24, 12, 48

def spd(t):
    """velocidades (rev/s): impulsor, turbina, estator, sol, aro, discos"""
    # convertidor
    imp = 0.32
    tur = 0.04
    st = 0.0
    if 18.4 <= t < 22.4:
        imp = 0.3 - 0.08 * ease(t, 18.4, 19.2); tur = 0.04 - 0.02 * ease(t, 18.4, 19.2)
    elif t >= 22.4:
        k = ease(t, 22.5, 24.2) * (1 - ease(t, 27.0, 28.5))
        imp = 0.22 + 0.4 * k; tur = 0.02 + 0.5 * k; st = 0.42 * ease(t, 24.3, 25.3) * (1 - ease(t, 27.0, 28.5))
    # planetario: se dan sol y aro
    s, r = 0.0, 0.0
    if 32.4 <= t < 37.9:
        s = 0.3 * ease(t, 32.4, 33.0); r = 0.0
    elif 37.9 <= t < 39.3:
        k = ease(t, 37.9, 38.4); s = 0.3; r = -0.15 * k        # neutro: aro libre
    elif 39.3 <= t < 41.85:
        k = ease(t, 39.3, 39.6); s = 0.3; r = -0.15 * (1 - k)  # se frena el aro -> 1ra
    elif 41.85 <= t < 44.4:
        k = ease(t, 41.85, 42.2); s = 0.3 * (1 - k); r = 0.3 * k  # se frena el sol -> 2da
    elif 44.4 <= t < 48.2:
        k = ease(t, 44.4, 44.9); s = 0.3 * k; r = 0.3          # todo junto -> 3ra (directa)
    elif t >= 48.2:
        k = 1 - ease(t, 48.2, 49.5); s = 0.3 * k; r = 0.3 * k
    disc = 0.0
    if 47.5 <= t < 56.2:
        disc = 0.28 * ease(t, 47.5, 48.5) * (1 - ease(t, 56.1, 56.7))
    return imp, tur, st, s, r, disc

def precompute():
    n = NFR + 2
    ang = np.zeros((n, 6))
    dt = 1.0 / FPS
    for i in range(1, n):
        t = (i - 0.5) * dt
        ang[i] = ang[i - 1] + np.array(spd(t)) * 2 * PI * dt
    return ang

def planet_angles(a_s, a_r):
    a_c = (Zs * a_s + Zr * a_r) / (Zs + Zr)
    a_p = a_c - (Zs / Zp) * (a_s - a_c)
    return a_c, a_p

# ---------------------------------------------------------------- camara (Catmull-Rom)
AXV = AX
CAM = [  # t, pos, target, lens
    (0.0, (-10.6, -24.5, 5.2), (-11.4, -16, 4.4), 40),
    (1.6, (-11.4, -23.6, 4.9), (-11.5, -16, 4.3), 41),
    (3.0, (-12.6, -22.8, 4.6), (-11.6, -16, 4.1), 42),
    (4.6, (-27.0, -31.0, 11.0), (0.0, -3.0, 5.0), 30),
    (6.2, (-24.0, -22.0, 12.0), (3.0, 0.0, 5.0), 30),
    (7.5, (-16.5, -16.5, 11.0), (1.5, 0.0, 4.5), 30),
    (8.8, (-10.0, -13.0, 9.5), (1.5, 0.0, AXV), 30),
    (10.5, (-6.5, -10.5, 8.5), (3.0, -0.8, AXV + 0.2), 28),
    (12.2, (-5.0, -8.5, 6.8), (0.4, -0.3, AXV), 30),
    (13.6, (-3.6, -5.4, AXV + 2.0), (-0.1, 0, AXV), 32),
    (15.2, (-2.0, -6.0, AXV + 1.6), (-0.1, 0, AXV), 32),
    (16.8, (2.4, -5.4, AXV + 1.8), (-0.2, 0, AXV), 32),
    (18.6, (0.2, -6.2, AXV + 2.2), (-0.15, 0, AXV), 30),
    (20.5, (-0.8, -5.8, AXV + 1.8), (-0.15, 0, AXV), 30),
    (22.4, (-0.4, -6.0, AXV + 2.0), (-0.15, 0, AXV), 30),
    (24.5, (0.8, -5.6, AXV + 2.3), (-0.15, 0, AXV), 31),
    (26.4, (1.0, -5.4, AXV + 2.6), (-0.1, 0, AXV), 31),
    (28.4, (-1.18, -5.71, 8.77), (4.55, -1.8, 6.6), 34),
    (30.5, (-1.61, -4.55, 8.34), (4.55, -1.8, 6.6), 34),
    (33.0, (-1.03, -3.54, 9.21), (4.55, -1.8, 6.6), 34),
    (35.5, (-1.61, -5.14, 7.91), (4.55, -1.8, 6.6), 34),
    (37.9, (-1.18, -4.41, 8.77), (4.55, -1.8, 6.6), 35),
    (40.5, (-0.74, -3.83, 8.34), (4.55, -1.8, 6.6), 38),
    (43.0, (-1.18, -4.99, 8.92), (4.55, -1.8, 6.6), 38),
    (45.8, (-0.74, -4.12, 8.05), (4.55, -1.8, 6.6), 37),
    (48.2, (-0.5, -6.5, 7.8), (4.8, -1.2, 4.3), 32),
    (50.2, (1.0, -9.5, 5.8), (5.2, -2.6, 2.4), 32),
    (52.6, (2.0, -8.6, 4.8), (5.2, -2.8, 2.2), 33),
    (55.0, (3.0, -7.2, 7.4), (5.8, -1.5, 2.4), 32),
    (57.8, (4.4, -5.4, 6.6), (6.1, -0.3, 3.0), 33),
    (59.8, (-3.5, -12.5, 9.5), (3.0, -1.2, AXV), 30),
    (62.2, (-6.5, -11.5, 8.5), (2.6, -0.6, AXV), 30),
    (63.6, (-5.2, -9.0, 6.8), (2.2, 0.0, AXV), 31),
    (65.5, (-4.2, -7.6, 6.2), (2.3, 0.0, AXV), 32),
]

def catmull(p0, p1, p2, p3, u, t0, t1, t2, t3):
    # Catmull-Rom no uniforme (tiempos) via formulacion de Hermite
    m1 = (np.array(p2) - np.array(p0)) / max(t2 - t0, 1e-6) * (t2 - t1)
    m2 = (np.array(p3) - np.array(p1)) / max(t3 - t1, 1e-6) * (t2 - t1)
    u2, u3 = u * u, u * u * u
    h00 = 2 * u3 - 3 * u2 + 1; h10 = u3 - 2 * u2 + u; h01 = -2 * u3 + 3 * u2; h11 = u3 - u2
    return h00 * np.array(p1) + h10 * m1 + h01 * np.array(p2) + h11 * m2

def cam_at(t):
    K = CAM
    if t <= K[0][0]: i = 0
    elif t >= K[-1][0]: i = len(K) - 2
    else:
        i = max(j for j in range(len(K) - 1) if K[j][0] <= t)
    k0 = K[max(i - 1, 0)]; k1 = K[i]; k2 = K[i + 1]; k3 = K[min(i + 2, len(K) - 1)]
    u = clamp((t - k1[0]) / (k2[0] - k1[0]))
    res = []
    for idx in (1, 2):
        res.append(catmull(k0[idx], k1[idx], k2[idx], k3[idx], u, k0[0], k1[0], k2[0], k3[0]))
    lens = k1[3] + (k2[3] - k1[3]) * sstep(u)
    return res[0], res[1], lens

def look_at(cam, pos, tgt):
    d = Vector(tgt) - Vector(pos)
    cam.location = Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- estado
class State:
    def __init__(self, P):
        self.P = P
        self.base = {}
        for k in EXP:
            ob = P[k] if k in P else bpy.data.objects[k]
            self.base[k] = Vector(ob.location)
        self.ang = precompute()
        self.car_base = {}
        for nm in ('car_body',):
            self.car_base[nm] = Vector(P[nm].location)
        self.pg1_base = Vector(P['pg1'].location)
        self.pg1_parts = {k: Vector(P['pg1_' + k].location) for k in ('sun', 'car', 'ring')}
        self.disc_base = [Vector(o.location) for o in P['clB_discs']]
        self.discA_base = [Vector(o.location) for o in P['clA_discs']]
        self.wheels = P['wheels']
        self.oil_phase = np.random.RandomState(3).rand(len(P['oil']))
        self.oil_off = np.random.RandomState(5).rand(len(P['oil'])) * 2 * PI

    def obj(self, k):
        return self.P[k] if k in self.P else bpy.data.objects[k]

    def apply(self, t, fi):
        P = self.P
        ang = self.ang[min(fi, len(self.ang) - 1)]
        a_imp, a_tur, a_st, a_s, a_r, a_disc = ang
        # ------------- explosion
        for k, (dx, dy, dz, order) in EXP.items():
            f = explode_factor(t, order)
            self.obj(k).location = self.base[k] + Vector((dx, dy, dz)) * f
        # alfa de la carcasa: al levantarse se hace mas transparente
        fcase = explode_factor(t, -1)
        set_alpha(MATS['case'], 0.32 - 0.12 * fcase); set_alpha(MATS['casecut'], 0.32 - 0.12 * fcase)
        # ------------- rotaciones convertidor
        P['imp'].rotation_euler.x = a_imp
        P['cov'].rotation_euler.x = a_imp
        P['engine'].rotation_euler.x = 0
        P['flexplate'].rotation_euler.x = a_imp
        P['tur'].rotation_euler.x = a_tur
        P['sta'].rotation_euler.x = a_st
        bpy.data.objects['input_shaft'].rotation_euler.x = a_tur
        # ------------- planetario 1
        a_c, a_p = planet_angles(a_s, a_r)
        P['pg1_sun'].rotation_euler.x = a_s
        P['pg1_ring'].rotation_euler.x = a_r
        P['pg1_car'].rotation_euler.x = a_c
        for pe in P['pg1_planets']:
            # planeta: rot mundo = a_p ; el padre (portaplanetas) ya gira a_c
            pe.rotation_euler.x = (a_p - a_c) + PI + PI / Zp
        for pe in P['pg2_planets']:
            pe.rotation_euler.x = PI + PI / Zp
        P['out'].rotation_euler.x = a_c
        # demo: planetario 1 sale del eje para verlo
        kd = ease(t, 26.9, 28.6) * (1 - ease(t, 47.9, 49.4))
        demo = Vector((0, -1.8, 3.4)) * kd
        P['pg1'].location = P['pg1'].location + demo
        # armado del planetario (28.3 - 35.5)
        ks = ease(t, 31.2, 32.2)  # sol al centro
        kp = ease(t, 32.4, 33.6)  # planetas
        kr = ease(t, 34.8, 35.9)  # aro
        act = (t > 27.5) and (t < 47.9)
        if act:
            P['pg1_sun'].location = Vector((-1.4, 0.0, 0.0)) * (1 - ks)
            P['pg1_ring'].location = Vector((1.6, 0, 0)) * (1 - kr)
            sc_p = 1.0 + 1.6 * (1 - kp)
            rc = 0.05 * (Zs + Zp) / 2
            for pe in P['pg1_planets']:
                ph = pe["ph"]
                pe.location = Vector((-0.9 * (1 - kp), rc * sc_p * math.cos(ph), rc * sc_p * math.sin(ph)))
        else:
            P['pg1_sun'].location = Vector((0, 0, 0)); P['pg1_ring'].location = Vector((0, 0, 0))
            rc = 0.05 * (Zs + Zp) / 2
            for pe in P['pg1_planets']:
                ph = pe["ph"]; pe.location = Vector((0, rc * math.cos(ph), rc * math.sin(ph)))
        # ------------- embrague B: discos se aprietan
        kc = ease(t, 56.0, 56.5) * (1 - ease(t, 61.5, 62.3))
        n = len(self.disc_base)
        for i, o in enumerate(P['clB_discs']):
            gap = 0.075 * (1 - kc) + 0.05 * kc
            o.location = Vector((-0.25 + i * gap, 0, 0))
            o.rotation_euler.x = a_disc if i % 2 == 0 else 0.0
        P['clB_piston'].location.x = -0.25 + n * (0.075 * (1 - kc) + 0.05 * kc) + 0.0
        for i, o in enumerate(P['clA_discs']):
            o.location = Vector((-0.25 + i * 0.075, 0, 0))
        P['clA_piston'].location.x = -0.25 + len(P['clA_discs']) * 0.075
        bpy.data.objects['clB_drum'].rotation_euler.x = -math.radians(196) * ease(t, 52.6, 55.0)
        # ------------- auto
        lift = ease(t, 6.3, 8.6)
        body = P['car_body']
        vib = 0.0 if t > 9 else 1.0
        sh = vib * (0.035 * math.sin(2 * PI * 9.3 * t) + 0.02 * math.sin(2 * PI * 5.1 * t + 1.0))
        body.location = Vector((0, 26.0 * lift ** 1.6, 0.0 + sh + 9.0 * lift))
        body.rotation_euler.x = 0.25 * lift + vib * 0.004 * math.sin(2 * PI * 7.7 * t)
        bodyscale = 1.0 - 0.25 * lift
        body.scale = (bodyscale,) * 3
        # vibracion del motor
        P['engine'].location = P['engine'].location + Vector((0, 0, sh * 0.8 if t < 12.4 else 0.004 * math.sin(2 * PI * 8.1 * t)))
        # ruedas, cardan, ejes desaparecen (pop out) 8.8-9.6
        kw = 1.0 - ease(t, 8.7, 9.5)
        car = P['car']
        for nm in ['driveshaft', 'diff', 'axle_r', 'axle_f'] + [w.name for w in self.wheels]:
            o = bpy.data.objects[nm]
            s = max(kw, 0.0001)
            o.scale = (s, s, s)
            o.hide_render = kw < 0.002
        hide_tree(body, lift > 0.995)
        # semaforo y palanca y ? se van con el auto
        kgone = ease(t, 7.5, 9.0)
        for nm in ('tlight_root', 'shifter_root'):
            o = bpy.data.objects[nm]
            o.scale = (max(1 - kgone, 1e-4),) * 3
            hide_tree(o, kgone > 0.998)
        # letra D resaltada desde "Drive"
        kD = ease(t, 2.95, 3.3)
        c0 = hexc('#E8EDF3'); y = hexc('#FFD60A')
        MATS['letterD2'].diffuse_color = tuple(c0[i] + (y[i] - c0[i]) * kD for i in range(3)) + (1,)
        P['letters']['D'].scale = (1 + 0.35 * math.sin(PI * clamp((t - 2.95) / 0.5)),) * 3
        # perilla baja de P a D (0.6-2.9)
        kk = ease(t, 1.2, 2.9)
        P['knob'].location.z = 6.0 - 3 * 1.35 * kk
        # signo ?
        q = P['qmark']
        kq = back_out(clamp((t - 0.35) / 0.45), 2.2) * (1 - ease(t, 6.6, 7.4))
        q.scale = (max(kq, 1e-4),) * 3
        q.location = Vector((6.0, 0, 13.2 + 0.6 * math.sin(2 * PI * 0.9 * t)))
        q.rotation_euler.z = 0.35 * math.sin(2 * PI * 0.45 * t)
        q.hide_render = kq < 0.002
        # ------------- resaltados (amarillo)
        def pulse(t, a, b, peak=1.0, rise=0.25):
            return peak * ease(t, a, a + rise) * (1 - ease(t, b - rise, b))
        hl_conv = max(pulse(t, 7.0, 8.5, 0.8), pulse(t, 10.2, 12.4, 0.75))
        set_hl(MATS['convcov'], hl_conv)
        set_hl(MATS['imp'], pulse(t, 13.3, 14.9, 0.75))
        set_hl(MATS['tur'], pulse(t, 16.5, 18.0, 0.7))
        set_hl(MATS['sun'], max(pulse(t, 31.2, 32.4, 0.6), pulse(t, 41.85, 43.75, 0.9, 0.2)))
        set_hl(MATS['ring'], max(pulse(t, 34.9, 36.0, 0.75), pulse(t, 39.3, 41.8, 0.92, 0.2)))
        set_hl(MATS['planet'], pulse(t, 32.5, 33.9, 0.55))
        set_hl(MATS['tcm'], pulse(t, 49.7, 51.2, 0.8))
        kdisc = pulse(t, 56.05, 58.2, 0.95, 0.2)
        set_hl(MATS['fric'], kdisc); set_hl(MATS['steel'], kdisc)
        set_hl(MATS['vbody'], pulse(t, 54.3, 55.9, 0.55))
        # puntitos de la TCM parpadean
        for i, d in enumerate(P['tcm_dots']):
            on = 0.5 + 0.5 * math.sin(2 * PI * (2.2 * t + i * 0.37))
            d.scale = (0.6 + 0.6 * on,) * 3
        # ------------- particulas
        self.oil(t)
        self.dots(t)

    def oil(self, t):
        P = self.P
        vis = ease(t, 14.9, 15.6) * (1 - ease(t, 26.4, 27.2))
        xi = P['imp'].location.x; xt = P['tur'].location.x
        R0, r0 = 0.82, 0.36
        # flujo (vueltas del circuito por segundo)
        imp, tur, st, *_ = spd(t)
        flow = 0.15 + 0.9 * max(imp - 0.2, 0)
        # fase integrada aproximada
        ph_glob = self._flow_phase(t)
        n = len(P['oil'])
        for i, o in enumerate(P['oil']):
            if vis < 0.01:
                o.hide_render = True; continue
            o.hide_render = False
            u = (self.oil_phase[i] + ph_glob) % 1.0
            # segmentos: 0-0.3 impulsor (adentro->afuera), 0.3-0.45 cruce exterior, 0.45-0.75 turbina (afuera->adentro), 0.75-1 cruce interior (estator)
            rr = 0.72
            if u < 0.3:
                b = -PI / 2 + PI * (u / 0.3)
                x = xi + r0 * rr * math.cos(b); r = R0 + r0 * rr * math.sin(b)
            elif u < 0.45:
                k = (u - 0.3) / 0.15
                x0 = xi + 0.02; x1 = xt - 0.02
                x = x0 + (x1 - x0) * k; r = R0 + r0 * rr + 0.08 * math.sin(PI * k)
            elif u < 0.75:
                b = PI / 2 - PI * ((u - 0.45) / 0.3)
                x = xt - r0 * rr * math.cos(b); r = R0 + r0 * rr * math.sin(b)
            else:
                k = (u - 0.75) / 0.25
                x0 = xt - 0.02; x1 = xi + 0.02
                x = x0 + (x1 - x0) * k; r = R0 - r0 * rr - 0.05 * math.sin(PI * k)
            # resbala: con turbina lenta algunas gotas rebotan hacia afuera
            a = self.oil_off[i] + self.ang[min(int(t * FPS), len(self.ang) - 1)][0] * 0.85
            o.location = (x, r * math.cos(a), AX + r * math.sin(a))
            s = vis * (0.85 + 0.3 * math.sin(i))
            o.scale = (s, s, s)

    def _flow_phase(self, t):
        # integra flujo
        if not hasattr(self, '_fp'):
            n = NFR + 2; arr = np.zeros(n); dt = 1 / FPS
            for i in range(1, n):
                tt = (i - 0.5) * dt
                imp, tur, st, *_ = spd(tt)
                fl = 0.12 + 1.1 * max(imp - 0.2, 0) + 0.3 * tur
                arr[i] = arr[i - 1] + fl * dt
            self._fp = arr
        return self._fp[min(int(round(t * FPS)), len(self._fp) - 1)]

    def dots(self, t):
        P = self.P
        tcm = P['tcm'].matrix_world.translation if False else P['tcm'].location
        vb = P['vb'].location
        clb = P['clB'].location
        # cian: TCM -> cuerpo de valvulas (54.3-57.5)
        vc = ease(t, 54.2, 54.6) * (1 - ease(t, 57.6, 58.2))
        path_c = [Vector(tcm) + Vector((0.35, 0.0, -0.6)), Vector(tcm) + Vector((0.35, 0.3, -1.3)), Vector(vb) + Vector((-0.6, -0.4, -0.45)), Vector(vb) + Vector((-0.2, 0.0, -0.45))]
        self._along(P['cyan'], path_c, t, vc, speed=0.7)
        # rojo: cuerpo de valvulas -> embrague B (54.9-58)
        vr = ease(t, 54.9, 55.3) * (1 - ease(t, 58.0, 58.6))
        path_r = [Vector(vb) + Vector((0.9, 0.0, 0.3)), Vector(vb) + Vector((0.9, 0.0, 1.2)), Vector((clb.x + 0.3, -0.4, AX - 1.25)), Vector((clb.x + 0.3, -0.3, AX - 0.75))]
        self._along(P['red'], path_r, t, vr, speed=0.8)
        self.path_c = path_c; self.path_r = path_r

    def _along(self, objs, path, t, vis, speed=0.6):
        segs = [(path[i], path[i + 1]) for i in range(len(path) - 1)]
        L = [ (b - a).length for a, b in segs]; tot = sum(L)
        n = len(objs)
        for i, o in enumerate(objs):
            if vis < 0.01:
                o.hide_render = True; continue
            o.hide_render = False
            u = (i / n + t * speed) % 1.0
            d = u * tot
            for (a, b), l in zip(segs, L):
                if d <= l:
                    p = a + (b - a) * (d / l); break
                d -= l
            else:
                p = path[-1]
            o.location = p
            s = vis
            o.scale = (s, s, s)

def hide_tree(o, h):
    o.hide_render = h
    for c in o.children_recursive:
        c.hide_render = h

# ---------------------------------------------------------------- anclas de etiquetas (mundo)
def anchors(P, st):
    def W(name, off=(0, 0, 0)):
        o = P[name] if name in P else bpy.data.objects[name]
        return o.matrix_world.translation + Vector(off)
    return {
        'conv': W('imp', (0, 0, 1.3)),
        'pump': W('pump', (0, 0, 1.15)),
        'clA': W('clA', (0, 0, 1.05)),
        'pg1': W('pg1', (0, 0, 1.3)),
        'vb': W('vb', (0, -0.75, -0.2)),
        'tcm': W('tcm', (0, -0.2, 0.5)),
        'imp': W('imp', (0.15, 0, 1.15)),
        'tur': W('tur', (-0.15, 0, 1.15)),
        'sta': W('sta', (0, 0, 0.6)),
        'sun': W('pg1_sun', (0, 0, 0.45)),
        'planet': P['pg1_planets'][1].matrix_world.translation + Vector((0, 0, 0.0)),
        'ring': W('pg1_ring', (0, -0.6, -1.15)),
        'carrier': W('pg1_car', (0.2, 0.7, 0.7)),
        'clB': W('clB', (0, 0, 1.05)),
        'trans': W('pg1', (0, 0, 1.4)),
        'engine': W('engine', (0, 0, 1.8)),
        'out': W('out', (1.0, 0, 0.2)),
    }

def setup_frame(P, st, fi):
    t = fi / FPS
    st.apply(t, fi)
    pos, tgt, lens = cam_at(t)
    cam = P['cam']
    look_at(cam, pos, tgt)
    cam.data.lens = lens
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    out = {}
    for k, v in anchors(P, st).items():
        co = world_to_camera_view(sc, cam, v)
        out[k] = [co.x * 1080, (1 - co.y) * 1920, co.z]
    return out
