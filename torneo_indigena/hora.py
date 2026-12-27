"""hora del dia, cielo, sol, agua y aire de cada escena (sin bpy)"""
import guion as G
HORA=dict(
 taino=dict(hdri='DaySkyHDRI072A',tinte=(1.12,.96,.86),sol=(24,12),sc=(1.,.72,.44),sf=5.5,cf=.95,exp=.25,agua=dict(z=-.24,hond='#0a5f6a',bajo='#39b8b0',ola=.05,esc=1.)),
 azteca=dict(hdri='EveningSkyHDRI048A',tinte=(1.12,1.,.88),sol=(-34,19),sc=(1.,.76,.46),sf=6.,cf=1.0,exp=.1,agua=dict(z=-1.1,hond='#16423f',bajo='#4c7a66',ola=.012,esc=1.3)),
 maya=dict(hdri='DaySkyHDRI070A',tinte=(1.04,1.,.92),sol=(-58,36),sc=(1.,.86,.64),sf=6.,cf=1.0,exp=.15),
 inca=dict(hdri='DaySkyHDRI057A',sol=(-42,34),sc=(1.,.90,.74),sf=6.5,cf=1.0,exp=.0),
 guarani=dict(hdri='DaySkyHDRI063A',tinte=(1.12,1.,.86),sol=(-52,24),sc=(1.,.74,.44),sf=7.,cf=1.05,exp=.38,agua=dict(z=-1.3,hond='#4a2c16',bajo='#8a5a34',ola=.014,esc=1.2)),
 mapuche=dict(hdri='DaySkyHDRI048A',sol=(-44,27),sc=(1.,.86,.66),sf=6.,cf=.9,exp=.05,agua=dict(z=-2.2,hond='#0c2e40',bajo='#3a6a70',ola=.014,esc=1.2)),
 caribe=dict(hdri='EveningSkyHDRI032A',sol=(42,20),sc=(1.,.78,.52),sf=6.5,cf=.85,exp=.40,agua=dict(z=-1.5,hond='#0b3a44',bajo='#2f8a88',ola=.22,esc=.7)),
 muisca=dict(hdri='DaySkyHDRI068A',tinte=(.92,1.,1.12),sol=(26,22),sc=(1.,.84,.62),sf=3.6,cf=.95,exp=.15,agua=dict(z=-3.,hond='#0c2a2c',bajo='#3a5c58',ola=.006,esc=1.6)),
 fila=dict(hdri='MorningSkyHDRI011A',tinte=(1.35,.95,.74),sol=(14,10),sc=(1.,.62,.32),sf=5.5,cf=.9,exp=.3),
)
HORA['final']=dict(HORA['fila'],sol=(8,10))
HORA['duelo']=dict(exp=.9)
# aire: densidad, altura, color lineal, bancos bajos, rayos
AIRE=dict(
 taino=(.0030,45.,(.78,.62,.50),.35,.55), azteca=(.0026,60.,(.80,.66,.50),.45,.50), maya=(.0085,24.,(.66,.68,.58),.95,.80), inca=(.0020,140.,(.52,.60,.70),.75,.40), guarani=(.0062,30.,(.74,.62,.44),.65,.80),
 mapuche=(.0024,90.,(.56,.62,.68),.55,.40), caribe=(.0036,60.,(.44,.50,.54),.45,.45), muisca=(.0075,45.,(.56,.62,.68),.95,.50), fila=(.0009,40.,(.80,.44,.28),.28,.38), final=(.0009,40.,(.80,.44,.28),.28,.38))
for n,(d,h,c,b,g) in AIRE.items(): G.AMB[n].update(sol=HORA[n]['sol'],dens=d,hf=h,aire=c,bruma=b,god=g)
RAYOS=[(.62,.9),(2.62,.55),(4.55,1.),(6.95,.8)]   # relampagos (instante, fuerza)
def rayo(t):
    import numpy as np
    return float(sum(k*(np.exp(-((t-a)/.035)**2)+.75*np.exp(-((t-a-.13)/.05)**2)+.30*np.exp(-max(t-a-.13,0)*7)*(t>a+.13)) for a,k in RAYOS))
G.CAM['duelo']=G.Pista([(0,(2.9,-5.5,.62),(.0,0,1.16),50,-2),(1.55,(.5,-5.2,.90),(0,0,1.22),49,0),(2.15,(.42,-1.75,1.52),(-1.0,.0,1.50),46,0),(2.70,(.24,-1.70,1.55),(-1.02,.0,1.52),45,0),(3.10,(.0,-1.95,1.36),(.92,.0,1.36),46,0),(3.75,(-.22,-2.05,1.40),(.98,.0,1.36),45,0),(4.7,(-2.5,-4.3,.85),(.0,0,1.18),49,0),(6.4,(-3.7,-2.3,1.25),(.15,0,1.14),46,1),(G.T_ROTO+.3,(-4.0,-1.35,1.55),(.3,0,1.16),47,2)])
G.CAM['cuadro']=G.Pista([(G.T_CUADRO,(-1.9,-4.6,1.0),(-.15,0,1.35),52,3),(G.T_CUADRO+.75,(-.95,-4.9,1.7),(.02,0,1.80),59,1),(58.9,(.35,-5.3,2.35),(.04,0,2.05),59,0),(G.T_FINAL+.2,(.75,-5.0,2.70),(.08,0,2.28),58,-1)])
