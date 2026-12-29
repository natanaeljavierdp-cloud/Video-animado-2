# linea de tiempo (s), 24 fps. Voz original + pausas insertadas en silencios naturales
import json,os
FPS=24; CUTS=[(24.85,.50),(47.84,.60)]; VOZ=66.04; TAIL=.46; CIERRE=3.5
def T(x): return x+sum(d for c,d in CUTS if x>c)
S=dict(s1=0,s3=7.90,s4=12.60,s5a=15.55,s5b=17.0,s6=19.3,s7=22.85,s8a=25.6,s8b=27.6,s9=31.15,s10=36.65,s11a=39.3,s11b=43.2,s12a=46.55,s12b=48.72,s13=51.2,s14=57.3)
END=67.6; ORDER=list(S)
FREEZE=[]   # las congelaciones se animan en 3D (la camara y las banderas siguen vivas)
F0=5.90     # la aguja raya el disco
F7=24.70    # se corta la fiesta
def span(n):
    i=ORDER.index(n); a=round(S[n]*FPS); b=round((S[ORDER[i+1]] if i<len(ORDER)-1 else END)*FPS)-1; return a,b
ST=[T(17.02),T(31.12),T(48.60)]   # golpes de sello: COLOMBIANA, VENEZOLANA, COLOMBIANA
