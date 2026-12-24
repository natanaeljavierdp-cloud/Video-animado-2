import sys,time; from escena import *
E=Escena(aa='5'); OUT='/tmp/w/tst/'; os.makedirs(OUT,exist_ok=True)
for n in sys.argv[1].split(','):
    E.pueblo(n)
    for i,dt in enumerate([float(x) for x in sys.argv[2].split(',')]):
        t0=time.time(); t=G.T0[n]+dt if dt<90 else G.FIN[n]-.05; E.cuadro(t,f'{OUT}{n}{i}'); print(n,dt,round(time.time()-t0,2))
