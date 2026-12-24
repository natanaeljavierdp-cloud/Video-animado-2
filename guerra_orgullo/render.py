"""Render 3D completo y reanudable: un EXR + metadatos por fotograma"""
from escena import *
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); N=int(round(G_.TF*24)); E=Escena(); t0=time.time(); n=0
a,b=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,N)
for f in range(a,min(b,N)):
    q=f"{OUT}/f{f:05d}"
    if os.path.exists(q+".exr"): continue
    st,me=E.aplica(f/24); shot("/dev/shm/f.exr"); json.dump(me,open(q+".json","w")); os.system(f"mv /dev/shm/f.exr {q}.tmp && mv {q}.tmp {q}.exr"); n+=1
    if n%50==0: open(OUT+"/log","w").write(f"{f}/{N} {(time.time()-t0)/n:.2f}s/f")
open(OUT+"/log","w").write(f"fin {n} {time.time()-t0:.0f}s")
