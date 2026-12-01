# Shared timeline + zipper kinematics (pure python, no bpy)
import math
FPS = 24
DUR = 53.47
NFR = int(math.ceil(DUR * FPS))  # 1284

def sm(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def lerp(a, b, w):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, w) for x, y in zip(a, b))
    return a + (b - a) * w

def K(t, keys, ease=sm):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            if t1 == t0: return v1
            return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return keys[-1][1]

def KS(t, keys):
    """keys of (t, name): returns (nameA, nameB, w)"""
    if t <= keys[0][0]: return keys[0][1], keys[0][1], 0.0
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            if a == b or t1 == t0: return a, b, (1.0 if t1 == t0 else sm((t - t0) / (t1 - t0)))
            return a, b, sm((t - t0) / (t1 - t0))
    return keys[-1][1], keys[-1][1], 0.0

# ---------------- zipper geometry constants ----------------
P = 0.5          # pitch on one side
NT = 22          # teeth per side
S0 = 0.62
EDGE = 0.52      # tape inner edge distance from centre when closed
LS = 2.4         # slider length
A_OFF = 0.7      # half separation at slider top
K_OUT = 0.25     # divergence slope above slider
TAPE_W = 1.2
TAPE_S0, TAPE_S1 = -0.7, 12.25
ZS_MIN = 0.42                 # slider resting on bottom stop
TOPSTOP_S = 11.78
ZS_MAX = 9.13                 # slider top touching top stops (approx)
ULOCK = 0.35

def tooth_s(side, i):
    return S0 + i * P + (P / 2 if side > 0 else 0.0)

def OFF(u):
    if u <= 0: return 0.0, 0.0
    if u < LS:
        t = u / LS; m1 = K_OUT * LS
        a = 3 * A_OFF - m1; b = m1 - 2 * A_OFF
        return a * t * t + b * t ** 3, (2 * a * t + 3 * b * t * t) / LS
    return A_OFF + K_OUT * (u - LS), K_OUT

# arc length table
_U = [i * 0.01 for i in range(0, 2001)]
_AL = [0.0]
for i in range(1, len(_U)):
    um = (_U[i] + _U[i - 1]) / 2
    _AL.append(_AL[-1] + 0.01 * math.sqrt(1 + OFF(um)[1] ** 2))

def inv_arclen(a):
    lo, hi = 0, len(_AL) - 1
    if a >= _AL[-1]: return _U[-1] + (a - _AL[-1])
    while hi - lo > 1:
        m = (lo + hi) // 2
        if _AL[m] < a: lo = m
        else: hi = m
    f = (a - _AL[lo]) / (_AL[hi] - _AL[lo])
    return _U[lo] + f * 0.01

def edge(sgn, s, zs, wpar, gap):
    """inner tape edge point/tangent in root XZ for side sgn(-1 left,+1 right)"""
    if s <= zs:
        x1, z1, tx1, tz1 = sgn * EDGE, s, 0.0, 1.0
    else:
        u = inv_arclen(s - zs)
        o, d = OFF(u)
        n = math.sqrt(1 + d * d)
        x1, z1, tx1, tz1 = sgn * (EDGE + o), zs + u, sgn * d / n, 1 / n
    if wpar > 0:
        x2, z2 = sgn * (EDGE + gap), s
        x = lerp(x1, x2, wpar); z = lerp(z1, z2, wpar)
        tx = lerp(tx1, 0.0, wpar); tz = lerp(tz1, 1.0, wpar)
        n = math.hypot(tx, tz); tx /= n; tz /= n
    else:
        x, z, tx, tz = x1, z1, tx1, tz1
    nx, nz = -sgn * tz, sgn * tx  # inward normal
    return x, z, tx, tz, nx, nz

# ---------------- timeline ----------------
def zs_of(t):
    return K(t, [
        (0.0, ZS_MIN), (1.15, ZS_MIN), (2.0, ZS_MAX),
        (21.0, ZS_MAX), (21.6, 4.6),
        (25.6, 4.6), (34.2, 8.6),
        (35.1, 8.6), (39.7, 5.0),
        (40.35, 5.0), (41.2, ZS_MIN),
        (42.75, ZS_MIN), (43.95, ZS_MAX),
        (50.85, ZS_MAX), (50.98, ZS_MIN),
        (51.5, ZS_MIN), (52.25, ZS_MAX),
    ])

def wpar_of(t):
    return K(t, [(0, 0), (3.55, 0), (4.3, 1), (21.5, 1), (23.4, 0)])

def gap_of(t):
    return K(t, [(0, 0), (3.55, 0), (4.3, 1.0), (14.9, 1.0), (15.75, 0.0)])

def e_tape(t):
    return K(t, [(0, 0), (3.55, 0), (4.3, 1), (5.15, 1), (6.0, 0), (50.75, 0), (51.0, .55), (51.32, 0)])

def e_teeth(t):
    return K(t, [(0, 0), (3.55, 0), (4.3, 1), (7.45, 1), (8.45, 0), (50.75, 0), (51.0, .55), (51.32, 0)])

SLIDER_KEYS = [(0, 'on'), (3.55, 'on'), (4.3, 'float'), (5.0, 'float'), (6.0, 'park'),
               (19.15, 'park'), (20.15, 'show'), (24.2, 'show'), (25.35, 'on'),
               (50.75, 'on'), (51.0, 'pop'), (51.32, 'on')]
TAB_KEYS = [(0, 'att'), (3.55, 'att'), (4.3, 'float'), (5.0, 'float'), (6.0, 'park'),
            (19.15, 'park'), (20.15, 'side'), (40.3, 'side'), (41.0, 'att'),
            (50.75, 'att'), (51.0, 'pop'), (51.32, 'att')]
STOP_KEYS = [(0, 'att'), (3.55, 'att'), (4.3, 'float'), (5.0, 'float'), (6.0, 'park'),
             (21.0, 'park'), (23.0, 'att'), (50.75, 'att'), (51.0, 'pop'), (51.32, 'att')]

def top_alpha(t):
    return K(t, [(0, 1), (21.3, 1), (22.2, 0.28), (40.2, 0.28), (40.9, 1)])

def yfloor_hi(t):
    return K(t, [(0, 0), (23.75, 0), (24.1, 1), (27.9, 1), (28.6, 0)])

def wedge_hi(t):
    return K(t, [(0, 0), (37.0, 0), (37.3, 1), (40.0, 1), (40.4, 0)])

def bstop_hi(t):
    return K(t, [(0, 0), (40.95, 0), (41.2, 1), (42.7, 1), (43.0, 0)])

def tstop_hi(t):
    return K(t, [(0, 0), (43.8, 0), (44.0, 1), (45.6, 1), (45.9, 0)])

def slider_hi(t):   # whole carro flash when named
    return K(t, [(0, 0), (20.6, 0), (20.85, 1), (21.6, 1), (22.0, 0)])

# hero tooth
HERO_SIDE, HERO_I = -1, 19
def hero_w(t):   # 0 at zipper, 1 at showcase
    return K(t, [(0, 0), (16.05, 0), (16.85, 1), (19.25, 1), (20.0, 0)])
def hero_tumble(t):
    return K(t, [(0, 0.0), (16.85, 0.35), (17.9, 0.45), (18.45, -1.95), (19.25, -1.95), (20.0, 0.0)])
def hero_spin(t):
    return K(t, [(0, 0.0), (16.05, 0.0), (16.85, -0.5), (17.95, 0.35), (18.45, 0.0), (19.25, 0.3), (20.0, 0.0)])
def hook_hi(t):
    return K(t, [(0, 0), (17.15, 0), (17.4, 1), (19.3, 1), (19.6, 0)])
def hollow_hi(t):
    return K(t, [(0, 0), (18.35, 0), (18.6, 1), (19.3, 1), (19.6, 0)])

# hands
def hands_scale(t):
    return K(t, [(0, 0), (12.9, 0), (13.45, 1), (16.0, 1), (16.5, 0)])
def hands_in(t):
    return K(t, [(0, 0), (14.9, 0), (15.75, 1)])

# jacket
def jacket_out(t):
    return K(t, [(0, 0), (2.25, 0), (3.3, 1)])

def qmark_scale(t):
    return K(t, [(0, 0), (0.25, 0), (0.7, 1), (2.85, 1), (3.3, 0)])

def arrows_on(t):
    return K(t, [(0, 0), (46.5, 0), (46.9, 1), (50.1, 1), (50.5, 0)])
def tension(t):
    if t < 46.7 or t > 50.4: return 0.0
    base = K(t, [(46.7, 0), (47.1, 1), (49.9, 1), (50.4, 0)])
    return base * (0.75 + 0.25 * math.sin((t - 46.7) * 7.0))

def chain_wave(t):
    """returns position along s of highlight wave or None"""
    if 48.4 <= t <= 50.4:
        return lerp(-0.5, 10.5, (t - 48.4) / 2.0)
    return None

def root_rot(t):
    return K(t, [(0, 0.0), (51.0, 0.0), (53.47, math.radians(38))], ease=lambda x: x)

def fade(t):
    return K(t, [(0, 0), (52.8, 0), (53.4, 1)])

# lock events (tooth seated) during S7 slow zip: time when zs passes s_i - ULOCK going up
def lock_times(t0=25.6, t1=34.2, step=1 / 240):
    ev = []
    allteeth = [(sg, i, tooth_s(sg, i)) for sg in (-1, 1) for i in range(NT)]
    t = t0; prev = zs_of(t)
    while t < t1:
        t += step; z = zs_of(t)
        for sg, i, s in allteeth:
            thr = s - ULOCK
            if prev < thr <= z: ev.append((t, sg, i))
        prev = z
    return ev

# camera: (t, loc, target, follow)
CAM_KEYS = [
    (0.0, (0, -46, 6.8), (0, 0, 6.6), 0),
    (1.0, (0, -45, 6.8), (0, 0, 6.6), 0),
    (2.1, (0, -36, 7.0), (0, 0, 6.6), 0),
    (3.45, (1.2, -11.5, 8.2), (0, 0, 7.6), 0),
    (4.6, (4.5, -23.5, 8.6), (0.3, -1.2, 6.4), 0),
    (8.8, (-2.5, -23.0, 8.0), (0, -0.5, 6.2), 0),
    (11.4, (-1.0, -12.5, 13.0), (0, 0, 11.3), 0),
    (15.8, (0.8, -12.5, 13.0), (0, 0, 11.3), 0),
    (16.9, (6.7, -9.8, 12.4), (6.5, -3.0, 11.0), 0),
    (19.3, (6.0, -9.8, 12.6), (6.5, -3.0, 11.0), 0),
    (20.6, (5.6, -13.0, 13.2), (6.9, -3.0, 11.1), 0),
    (23.6, (7.6, -12.8, 13.0), (6.9, -3.0, 11.1), 0),
    (25.4, (2.2, -6.2, 2.6), (0, 0, 1.0), 1),
    (30.0, (2.8, -6.0, 2.4), (0, 0, 1.0), 1),
    (34.3, (1.2, -6.2, 2.9), (0, 0, 1.2), 1),
    (36.2, (-1.4, -5.6, 3.6), (0, 0, 1.6), 1),
    (39.8, (-1.9, -5.8, 3.3), (0, 0, 1.6), 1),
    (41.0, (1.6, -5.5, 1.9), (0, 0, 0.7), 0),
    (42.5, (1.9, -5.8, 2.0), (0, 0, 0.7), 0),
    (43.25, (0.5, -20, 6.5), (0, 0, 6.2), 0),
    (44.2, (1.4, -8.6, 11.4), (0, 0, 10.3), 0),
    (45.5, (1.7, -8.8, 11.3), (0, 0, 10.3), 0),
    (46.6, (0, -19.5, 7.0), (0, 0, 6.1), 0),
    (50.2, (-1.0, -19.0, 7.0), (0, 0, 6.1), 0),
    (51.2, (0, -23.5, 7.0), (0, 0, 6.0), 0),
    (53.5, (0, -22.5, 7.0), (0, 0, 6.0), 0),
]

def camera(t):
    zs = zs_of(t)
    def ev(k):
        _, l, g, f = k
        dz = zs if f else 0.0
        return (l[0], l[1], l[2] + dz), (g[0], g[1], g[2] + dz)
    ks = CAM_KEYS
    if t <= ks[0][0]: return ev(ks[0])
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            w = sm((t - a[0]) / (b[0] - a[0]))
            la, ga = ev(a); lb, gb = ev(b)
            return lerp(la, lb, w), lerp(ga, gb, w)
    return ev(ks[-1])
