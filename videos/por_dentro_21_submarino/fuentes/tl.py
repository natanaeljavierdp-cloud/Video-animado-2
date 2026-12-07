"""Línea de tiempo compartida (segundos) - sincronizada con la voz."""
import math
FPS = 24
NF = 1560          # 65.0 s
def sm(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
def eo(t):
    t = min(max(t, 0.0), 1.0); return 1 - (1 - t) ** 3
def eio(t):
    t = min(max(t, 0.0), 1.0); return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def ramp(t, a, b):
    return sm((t - a) / (b - a))
def win(t, a, b, fi=0.3, fo=0.3):
    return ramp(t, a, a + fi) * (1 - ramp(t, b - fo, b))

EXPLODE = 8.35      # "Vamos a abrirlo"
REGROUP = (23.0, 24.3)
EXPL2 = (55.4, 58.0)
REARM0 = 58.85       # "¿Te atreverías..."
SAIL = 61.0

def fill(t):
    """nivel de agua en tanques de lastre (0..1)"""
    if t < 3.6:  return 0.25 + 0.7 * ramp(t, 0.0, 3.3)
    if t < 6.6:  return 0.95 - 0.85 * ramp(t, 3.9, 5.7)
    if t < 23.0: return 0.10 + 0.45 * ramp(t, 6.8, 8.0)
    if t < 25.0: return 0.55 - 0.50 * ramp(t, 23.0, 24.2)
    if t < 33.0: return 0.05 + 0.92 * ramp(t, 25.6, 28.7)
    return 0.97 - 0.92 * ramp(t, 33.9, 35.4)

def filling(t):   # el agua entra (válvulas abiertas, burbujas arriba, puntitos cian abajo)
    return max(win(t, -1.0, 3.4, 0.01, 0.3), win(t, 6.8, 8.1), win(t, 25.4, 28.9))
def blowing(t):   # aire comprimido empuja el agua fuera
    return max(win(t, 3.8, 5.8), win(t, 31.6, 35.5))
def valve_open(t):
    return max(win(t, -1.0, 3.5, 0.01, 0.4), win(t, 6.7, 8.2), win(t, 24.3, 29.2, 0.4, 0.5))
def bottles_glow(t):
    return max(0.6 * win(t, 3.8, 5.8), win(t, 31.25, 35.6, 0.3, 0.6))

def pitch(t):   # grados, + = proa arriba
    return (-5 * win(t, -1.0, 3.6, 0.01, 0.6) + 6 * win(t, 3.9, 6.2, 0.6, 0.8)
            - 9 * win(t, 27.2, 31.0, 1.0, 1.0) + 9 * win(t, 34.7, 37.0, 0.8, 1.0))
def sub_z(t):   # descenso/ascenso del submarino
    z = -0.5 * ramp(t, 0.0, 3.6) + 0.5 * ramp(t, 3.9, 6.2)
    z += -0.9 * ramp(t, 27.2, 31.0) + 0.9 * ramp(t, 34.7, 37.2)
    return z
def sub_x(t):
    return 10.0 * ((max(0.0, t - SAIL) / 4.0) ** 1.7)
def planes(t):  # ángulo de timones de profundidad (grados)
    return (-14 * win(t, -1.0, 3.4, 0.01, 0.4) + 14 * win(t, 3.8, 6.0) - 18 * win(t, 26.6, 30.6, 0.6, 0.8)
            + 18 * win(t, 34.3, 36.8, 0.6, 0.8) + 6 * math.sin(t * 1.3) * win(t, 61, 65))
def rudder(t):
    return 10 * math.sin(t * 0.9) * win(t, 16.6, 18.8)
def prop_speed(t):  # rad/s
    return 2.5 + 6 * win(t, 18.8, 20.0) + 9 * ramp(t, 60.5, 62.0)
def masts_up(t):
    return 1.0 if t < 8.3 else ramp(t, 19.9, 20.9)
def sonar_on(t):
    return max(win(t, 21.8, 23.3), win(t, 49.7, 54.9))
def rings_glow(t):
    return win(t, 44.0, 47.2, 0.3, 0.8)

# resaltado (borde amarillo): (t0, t1, [etiquetas])
HL = [
    (9.55, 12.95, ['phull', 'interior']),
    (13.05, 16.5, ['tank_f', 'tank_a', 'valve_f', 'valve_a', 'trim']),
    (16.62, 18.8, ['bowplanes', 'stern', 'sternplanes', 'rudder', 'sailplanes']),
    (18.88, 19.88, ['prop', 'motor', 'battery']),
    (19.92, 21.7, ['masts']),
    (21.78, 23.2, ['sonar']),
    (24.3, 26.0, ['valve_f', 'valve_a']),
    (31.25, 35.4, ['bottles']),
    (55.0, 58.5, ['o2']),
]
def hl_amount(t, tag):
    v = 0.0
    for a, b, tags in HL:
        if tag in tags:
            v = max(v, win(t, a, b, 0.25, 0.35))
    return v
def focus_amount(t):
    return max([win(t, a, b, 0.25, 0.35) for a, b, _ in HL])
