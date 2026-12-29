"""fotogramas de prueba: prueba.py SALIDA pct muestras t1,t2.. [sinpublico]"""
import sys,time; t0=time.time(); from escena import *
out,pct,smp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); os.makedirs(out,exist_ok=True)
s=motor(pct=pct,smp=smp,gpu=os.environ.get('GPU')=='1'); cielo(rot=G.CIELO,sol=G.SOL,ks=G.KSOL,k=G.KCIELO); s.view_settings.exposure=G.EXPO; E=Escena('sinpublico' not in sys.argv); print('ARMADO',round(time.time()-t0,1),flush=True)
for x in sys.argv[4].split(','):
    t=float(x); t1=time.time(); e=E.aplica(t); t2=time.time(); s.render.filepath=f'{out}/{t:06.2f}.png'; bpy.ops.render.render(write_still=True); print('CUADRO',e,t,'aplica',round(t2-t1,2),'render',round(time.time()-t2,2),flush=True)
