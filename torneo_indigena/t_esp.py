import sys,time; from especial import *
os.makedirs('/tmp/w/fr',exist_ok=True); E=Especial(aa='5')
if sys.argv[1]=='ret': retratos(); sys.exit()
for x in sys.argv[1].split(','):
    i=int(round(float(x)*24)); t0=time.time(); E.cuadro(i/24,f'/tmp/w/fr/{i:05d}'); print(x,i,round(time.time()-t0,2))
