"""Render final reanudable: render.py SALIDA pct muestras a b paso [parte/total]"""
import sys,time; t0=time.time(); from escena import *
out,pct,smp,a,b,st=sys.argv[1],*map(int,sys.argv[2:7]); i,n=map(int,sys.argv[7].split('/')) if len(sys.argv)>7 else (0,1); os.makedirs(out,exist_ok=True); GPU=os.environ.get('GPU')=='1'
s=motor(pct=pct,smp=smp,gpu=GPU); cielo(rot=G.CIELO,sol=G.SOL,ks=G.KSOL,k=G.KCIELO); s.view_settings.exposure=G.EXPO; E=Escena(); print('ARMADO',round(time.time()-t0,1),flush=True); s.render.image_settings.compression=5
F=list(range(a,min(b,int(round(G.TF*24))),st))[i::n]; t0=time.time(); k=0
for f in F:
    q=f'{out}/{f:05d}.png'
    if os.path.exists(q): continue
    t=(f+.5)/24; E.aplica(t); s.render.filepath=f'{out}/tmp{i}_{f:05d}.png'; s.cycles.seed=f; bpy.ops.render.render(write_still=True); os.replace(s.render.filepath,q); k+=1; print('F',f,round((time.time()-t0)/k,2),flush=True)
print('FIN',flush=True)
