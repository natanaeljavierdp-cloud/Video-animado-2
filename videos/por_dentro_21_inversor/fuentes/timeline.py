import math
FPS=24; W=1080; H=1920
VOICE_END=74.76
END=75.3          # fin del video principal (fundido a negro)
HANDLE=0.25       # medio ancho de transición (s)
# (nombre, t0, t1, set)
SHOTS=[
 ("s01_barrio", 0.0, 5.0, "barrio"),
 ("s02_intro",  5.0, 9.72, "lab"),
 ("s03_flujo",  9.72, 20.3, "lab"),
 ("s04_bateria",20.3, 23.95, "lab"),
 ("s05_apagon", 23.95, 26.0, "lab"),
 ("s06_rele",   26.0, 30.85, "lab"),
 ("s07_tele",   30.85, 33.1, "lab"),
 ("s08_voltios",33.1, 40.8, "lab"),
 ("s09_placa",  40.8, 48.8, "lab"),
 ("s10_trafo",  48.8, 52.3, "lab"),
 ("s11_luces",  52.3, 54.9, "lab"),
 ("s12_limite", 54.9, 64.95, "stage"),
 ("s13_vuelve", 64.95, 69.6, "lab"),
 ("s14_rearma", 69.6, 72.0, "lab"),
 ("s15_final",  72.0, END, "barrio"),
]
SET_CENTER={"lab":(0,0,0),"barrio":(200,0,0),"stage":(100,0,0)}

def clamp(x,a=0.0,b=1.0): return a if x<a else (b if x>b else x)
def lin(t,t0,t1): return clamp((t-t0)/(t1-t0)) if t1>t0 else (1.0 if t>=t1 else 0.0)
def smooth(x): x=clamp(x); return x*x*(3-2*x)
def ease_io(x): x=clamp(x); return 0.5-0.5*math.cos(math.pi*x)
def ease_out(x): x=clamp(x); return 1-(1-x)**3
def ease_in(x): x=clamp(x); return x**3
def back_out(x,s=1.7):
    x=clamp(x)-1; return 1+x*x*((s+1)*x+s)
def back_in(x,s=1.7):
    x=clamp(x); return x*x*((s+1)*x-s)
def elastic_out(x):
    x=clamp(x)
    if x in (0.0,1.0): return x
    return 2**(-9*x)*math.sin((x*10-0.75)*(2*math.pi)/3)+1
def bounce_out(x):
    x=clamp(x); n,d=7.5625,2.75
    if x<1/d: return n*x*x
    if x<2/d: x-=1.5/d; return n*x*x+0.75
    if x<2.5/d: x-=2.25/d; return n*x*x+0.9375
    x-=2.625/d; return n*x*x+0.984375

# ---- eventos ----
T_EXPLODE=7.7
EXPLODE_ORDER=["cover","cables","fan","relay","charger","board","xfmr"]
def explode_start(i): return T_EXPLODE+ (0.0 if i==0 else 0.25+0.12*i)
T_REARM=69.75
REARM_ORDER=["cables","fan","xfmr","board","charger","relay","cover"]
def rearm_start(name): return T_REARM+0.28*REARM_ORDER.index(name)
REARM_DUR=0.38
def rearm_land(name): return rearm_start(name)+REARM_DUR

T_POLE_OFF=25.0
T_POLE_ON=65.74
def pole_on(t): return t<T_POLE_OFF or t>=T_POLE_ON
T_CLICK1=28.6; T_CLICK2=66.9
def relay_pos(t):
    """0 = calle, 1 = batería (con cámara lenta en el primer clic)"""
    a=ease_io(lin(t,T_CLICK1-0.05,T_CLICK1+0.35))
    b=ease_io(lin(t,T_CLICK2-0.05,T_CLICK2+0.25))
    return a-b

# batería del laboratorio (nivel 0..1)
def lab_battery(t):
    if t<20.5: return 0.35+0.10*lin(t,16.8,20.5)
    if t<23.25: return 0.45+0.55*ease_io(lin(t,20.7,23.25))
    if t<64.95: return 1.0-0.25*lin(t,25.0,54.9)
    return 0.25+0.75*ease_io(lin(t,67.9,69.6))
# batería grande del escenario
def stage_battery(t):
    return 1.0-0.88*ease_in(lin(t,63.2,64.7))**0.7
T_BATFRONT_OFF=20.45
T_BATFRONT_ON=71.55

# barrio
HOUSE_OFF0=0.45; HOUSE_DT=0.16
HOUSE_ON0=72.35; HOUSE_ON_DT=0.11
TRANSISTOR_ON=(42.1,48.8)
ITEMS_T=[58.86,59.7,60.6,61.16,62.36]  # bombillo, abanico, tele, router, aire
INVERTER_DROP=6.0
BAT_POP=[6.5,6.7]
