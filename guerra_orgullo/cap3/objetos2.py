from geo import *
import numpy as np
def rbox(m,w,d,h,r,mat,M=None,uvs=.8):
    """caja de esquinas redondas en XZ, espesor d en Y"""
    q=[]; 
    for cx,cz,a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for a in np.radians(np.linspace(a0,a0+90,9)): q.append((cx+r*cos(a),cz+r*sin(a)))
    q=np.array(q); b=min(.05,d*.3); 
    P=np.stack([np.c_[q[:,0]*(1-2*b/w*k),np.full(len(q),y),q[:,1]*(1-2*b/h*k)] for y,k in ((-d/2,1),(-d/2+b*.3,.3),(-d/2+b,0),(d/2-b,0),(d/2-b*.3,.3),(d/2,1))],1)
    m.grid(P,mat,cu=True,M=M,uvs=(4,1))
    for y,fl in ((-d/2,False),(d/2,True)):
        e=q*[1-2*b/w,1-2*b/h]; n=len(e); v=np.c_[e[:,0],np.full(n,y),e[:,1]]; v=np.r_[[[0,y,0]],v]; i=np.arange(n); f=np.c_[np.zeros(n,int),1+i,1+(i+1)%n,np.full(n,-1)]
        if fl: f=np.c_[f[:,0],f[:,2],f[:,1],f[:,3]]
        m.add(v,f,mat,v[:,[0,2]]*uvs+.5,False,M)
