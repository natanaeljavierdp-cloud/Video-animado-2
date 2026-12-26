"""hojas de contacto: hoja.py CARPETA_EXR salida.jpg f1,f2.. [columnas escala]"""
import sys,cv2,numpy as np; from multiprocessing import Pool; import comp
R,o=sys.argv[1:3]; L=[int(x) for x in sys.argv[3].split(',')]; k=int(sys.argv[4]) if len(sys.argv)>4 else 6; e=float(sys.argv[5]) if len(sys.argv)>5 else .33; C=None
def g(f):
    global C
    if C is None: C=comp.Comp()
    a=C.frame(f'{R}/f{f:05d}',f/24,fr=f); return cv2.resize(a,None,fx=e,fy=e,interpolation=cv2.INTER_AREA)
if __name__=='__main__':
    with Pool(3) as p: q=p.map(g,L,1)
    q+=[q[0]*0]*(-len(q)%k); cv2.imwrite(o,np.vstack([np.hstack(q[i:i+k]) for i in range(0,len(q),k)])[...,::-1],[1,90])
