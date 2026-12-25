# compone las pruebas: python ver.py nombre dt,dt,.. salida.jpg [escala]
import sys,time,os; os.environ.setdefault('CARP','/tmp/w/pr/'); import numpy as np,cv2; from multiprocessing import Pool
import guion as G
def g(i):
    import comp2; c=comp2.Todo(); im=c.total(i); return cv2.resize((im[...,::-1]*255).astype(np.uint8),None,fx=ES,fy=ES,interpolation=3)
ES=float(sys.argv[4]) if len(sys.argv)>4 else .4
if __name__=='__main__':
    n=sys.argv[1]; I=[int(round((G.T0.get(n,0)+float(d))*24)) for d in sys.argv[2].split(',')]
    with Pool(int(os.environ.get('NP','4'))) as p: L=p.map(g,I,1)
    k=int(sys.argv[5]) if len(sys.argv)>5 else 5
    while len(L)%k and len(L)>k: L.append(L[-1]*0)
    cv2.imwrite(sys.argv[3],np.vstack([np.hstack(L[a:a+k]) for a in range(0,len(L),k)]) if len(L)>k else np.hstack(L),[1,90])
