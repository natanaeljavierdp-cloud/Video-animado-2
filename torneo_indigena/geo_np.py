import numpy as np
from math import *
def mirada(pos,tgt,fov=0,roll=0):
    pos=np.asarray(pos,float); z=pos-np.asarray(tgt,float); z/=np.linalg.norm(z); x=np.cross((0,0,1),z); x/=np.linalg.norm(x); y=np.cross(z,x); m=np.eye(4); m[:3,0]=x;m[:3,1]=y;m[:3,2]=z;m[:3,3]=pos
    if roll: a=radians(roll); r=np.eye(4); r[0,0]=r[1,1]=cos(a); r[0,1]=-sin(a); r[1,0]=sin(a); m=m@r
    return m
