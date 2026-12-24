import sys,time,numpy as np,cv2; import comp
from multiprocessing import Pool
def g(a):
    c=comp.Comp(); fn=a; t=float(np.load(fn+'.npz')['t']); t0=time.time(); im=c.frame(fn,t); t1=time.time()-t0; cv2.imwrite(fn+'.jpg',(im[...,::-1]*255).astype(np.uint8),[1,92]); return fn,round(t1,1)
if __name__=='__main__':
    L=['/tmp/w/tst/'+x for x in sys.argv[1].split(',')]
    with Pool(min(4,len(L))) as p: print(p.map(g,L,1))
    cv2.imwrite('/tmp/w/t.jpg',np.hstack([cv2.resize(cv2.imread(x+'.jpg'),None,fx=.6,fy=.6,interpolation=3) for x in L]))
