"""Forma del casco (compartida por el modelo y por el compositor)."""
import numpy as np
LH=67.5;WH=11.25;Z0=0.0;ZT=10.4;ZV=11.5;ZR=13.5   # 300x50x30 codos (1 codo=0,45 m)
DX=2.25;DZ0=2.0;DZ1=8.0                          # puerta
def largo(z): return LH*(.925+.075*np.clip(np.asarray(z,float)/ZT,0,1.2)**.6)
def ancho(x,z):
    t=np.clip(np.asarray(z,float)/ZT,0,1.05);s=np.clip(np.abs(x)/largo(z),0,1)
    return WH*(1-s**7)**.62*(.70+.30*t**.42)
