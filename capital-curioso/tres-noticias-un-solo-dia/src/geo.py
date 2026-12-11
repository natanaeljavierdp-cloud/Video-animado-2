import json, numpy as np, pickle
d=json.load(open('data/package/countries-50m.json'))
sc,tr=d['transform']['scale'],d['transform']['translate']
arcs=[]
for a in d['arcs']:
    p=np.cumsum(np.array(a,float),0); p[:,0]=p[:,0]*sc[0]+tr[0]; p[:,1]=p[:,1]*sc[1]+tr[1]; arcs.append(p)
def ring(idx):
    pts=[]
    for i in idx:
        p=arcs[i] if i>=0 else arcs[~i][::-1]
        pts.append(p if not pts else p[1:])
    return np.concatenate(pts)
C={}
for g in d['objects']['countries']['geometries']:
    n=g['properties']['name']; polys=[]
    if g['type']=='Polygon': polys=[[ring(r) for r in g['arcs']]]
    elif g['type']=='MultiPolygon': polys=[[ring(r) for r in p] for p in g['arcs']]
    C[n]=[p[0] for p in polys]  # outer rings only
pickle.dump(C,open('data/countries.pkl','wb'))
print(len(C), sorted(k for k in C if 'Iran' in k or 'United States' in k))
