# fotogramas sueltos ya compuestos: python prueba.py nombre dt,dt,..
import sys,os,time; from especial import *
n=sys.argv[1]; T_=[float(x) for x in sys.argv[2].split(',')]; E=Especial(aa='5'); os.makedirs('/tmp/w/pr',exist_ok=True)
for d in T_: i=int(round((G.T0.get(n,0)+d)*24)); t0=time.time(); E.cuadro(i/24,f'/tmp/w/pr/{i:05d}'); print(n,d,round(time.time()-t0,2),flush=True)
