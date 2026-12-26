"""Render 3D reanudable del capitulo 2: un EXR + metadatos por fotograma. render.py SALIDA [a b] | render.py SALIDA =f1,f2,.."""
from escena import *
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); N=int(round(G_.TF*24)); E=Escena(); t0=time.time(); n=0; print('listo',flush=True)
L=[int(x) for x in sys.argv[2][1:].split(',')] if len(sys.argv)==3 else range(*((int(sys.argv[2]),min(int(sys.argv[3]),N)) if len(sys.argv)>3 else (0,N)))
for f in L:
    q=f"{OUT}/f{f:05d}"
    if os.path.exists(q+".exr") and len(sys.argv)!=3: continue
    st,me=E.aplica(f/24)
    if st['w']!='negro': shot("/dev/shm/f2.exr"); os.system(f"mv /dev/shm/f2.exr {q}.tmp && mv {q}.tmp {q}.exr")
    json.dump(me,open(q+".json","w")); n+=1
    if n%25==0: open(OUT+"/log","w").write(f"{f}/{N} {(time.time()-t0)/n:.2f}s/f")
open(OUT+"/log","w").write(f"fin {n} {time.time()-t0:.0f}s")
