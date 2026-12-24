"""Camara y luces de las ocho zonas de America (compartido por render y composicion)"""
import numpy as np, guion as G
from math import *
nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def P(la,lo,r=100.): a,b=radians(la),radians(lo+77); return np.array([r*cos(a)*sin(b),-r*cos(a)*cos(b),r*sin(a)])
# t, (lat,lon,altura) camara, (lat,lon) mira, fov
K=[(7.84,(-38,-77,13.),(-20,-69,0),58),(8.9,(-29,-78,17.),(-11,-70,0),58),(10.0,(-18,-80,55.),(-3,-74,0),56),(11.2,(-8,-79,170.),(0,-76,0),55),(13.6,(-4,-78,192.),(3,-76,0),54),(16.4,(-1,-77,172.),(4,-75,0),54),(17.2,(9,-74,60.),(14,-72,0),54),(18.1,(17.4,-71,6.),(19.5,-70.2,0),56)]
_A=G.Pista([(k[0],P(*k[1][:2],1.),(log(k[1][2]),0,0),k[3]) for k in K]); _B=G.Pista([(k[0],P(k[2][0],k[2][1],1.),(0,0,0),k[3]) for k in K])
def camara(t):
    a=_A(t); b=_B(t); p=nz(a[0])*(100+exp(a[1][0])); g=nz(b[0])*100.; M=np.eye(4); z=nz(p-g); w=float(G.sm(exp(a[1][0]),70,20)); up=nz(p)*w+np.array([0,0,1.])*(1-w); x=nz(np.cross(up,z)); y=np.cross(z,x); M[:3,0],M[:3,1],M[:3,2],M[:3,3]=x,y,z,p; return M,a[2]
# zonas: puntos (lat,lon,radio en grados), momento en que se encienden, color
ZON=dict(taino=(10.42,[(22,-79.5,3),(21,-77,2.5),(18.8,-71,2.8),(18.2,-66.5,1.6),(20.6,-75.6,2)],'#25e0e8'),azteca=(10.80,[(19.3,-99,4),(18,-97,3),(20.6,-101,3)],'#35e08a'),maya=(11.18,[(19.5,-89.5,3),(16.8,-90,3),(14.6,-88.5,2.6)],'#ff5a34'),inca=(11.56,[(-1,-78.6,3),(-7,-77.5,3.5),(-13,-73,4),(-17,-68.5,4),(-21,-67,3)],'#ffb01e'),guarani=(11.94,[(-23.5,-56,5),(-25.5,-52.5,4),(-28,-54.5,4)],'#ff8436'),mapuche=(12.32,[(-38,-72,3.2),(-40.5,-71.5,3.2),(-38.5,-68.5,3)],'#5a90ff'),caribe=(12.70,[(8.5,-64.5,4),(10,-66.5,2.6),(10.5,-61.4,1.6),(14.5,-61,1.3),(16.2,-61.6,1.2),(13.2,-61.2,1.)],'#ff4040'),muisca=(13.08,[(5.2,-73.6,3.2),(6.6,-73,2)],'#ffe04a'))
