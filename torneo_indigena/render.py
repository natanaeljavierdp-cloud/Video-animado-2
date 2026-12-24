# render completo reanudable: python render.py [t0 t1]
import sys,time; from especial import *
os.makedirs('/tmp/w/fr',exist_ok=True); a,b=(float(x) for x in (sys.argv[1:3] or (0,G.TF))); E=Especial(aa='5'); N=0; t0=time.time()
for i in range(int(round(a*24)),int(round(b*24))):
    t=i/24; n,_,_=G.esc(t); fn=f'/tmp/w/fr/{i:05d}'
    if n=='cuadro' or t>=G.T_LOGO+.55 or os.path.exists(fn+'.ok'): continue
    E.cuadro(t,fn); open(fn+'.ok','w').close(); N+=1
    if N%24==0: print(i,n,round((time.time()-t0)/N,2),'s/f',flush=True)
print('FIN',N,flush=True)
