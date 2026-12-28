import json,os,numpy as np
from lib import *
from mathutils.geometry import tessellate_polygon
def area(r): r=np.asarray(r); x,y=r[:,0],r[:,1]; return .5*np.sum(x*np.roll(y,-1)-y*np.roll(x,-1))
def simp(r,tol):
    r=np.asarray(r,float); keep=[0]
    for i in range(1,len(r)-1):
        if np.hypot(*(r[i]-r[keep[-1]]))>=tol: keep.append(i)
    return r[keep]
def polys(path,names=None,box=None,tol=.02,amin=.003,key='ADMIN'):
    o={}
    for f in json.load(open(path))['features']:
        n=f['properties'].get(key,'land'); 
        if names and n not in names: continue
        G=f['geometry']; P=[G['coordinates']] if G['type']=='Polygon' else G['coordinates']
        for p in P:
            r=np.array(p[0])[:,:2]
            if box and (r[:,0].max()<box[0] or r[:,0].min()>box[2] or r[:,1].max()<box[1] or r[:,1].min()>box[3]): continue
            if box: r=np.c_[np.clip(r[:,0],box[0],box[2]),np.clip(r[:,1],box[1],box[3])]
            r=simp(r,tol)
            if len(r)<4 or abs(area(r))<amin: continue
            if area(r)<0: r=r[::-1]
            o.setdefault(n,[]).append(r)
    return o
def extrude(name,rings,h,mtop,mside,parent=None,c=(0,0),bev=0.):
    V=[];F=[];S=[];n0=0
    for r in rings:
        r=np.asarray(r)-np.array(c); n=len(r); tri=tessellate_polygon([[Vector((*p,0)) for p in r]]); q=r
        if bev:   # borde biselado: contorno superior un poco hacia dentro
            d=np.roll(r,-1,0)-np.roll(r,1,0); nn=np.c_[-d[:,1],d[:,0]]/(np.hypot(*d.T)[:,None]+1e-9); q=r+nn*bev
        V+=[np.c_[r,np.zeros(n)],np.c_[r,np.full(n,h-bev)],np.c_[q,np.full(n,h)]]
        for a,b,cc in tri:
            t=(a,b,cc); ar=(r[b]-r[a])[0]*(r[cc]-r[a])[1]-(r[b]-r[a])[1]*(r[cc]-r[a])[0]; t=t if ar>0 else t[::-1]; F.append(tuple(n0+2*n+i for i in t)); S.append(0)
        for i in range(n): j=(i+1)%n; F+=[(n0+i,n0+j,n0+n+j,n0+n+i),(n0+n+i,n0+n+j,n0+2*n+j,n0+2*n+i)]; S+=[1,1]
        n0+=3*n
    o=mesh(name,np.vstack(V),F,mtop,parent=parent); o.data.materials.append(mside); o.data.polygons.foreach_set('material_index',S); return o
