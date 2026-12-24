import sys,time,numpy as np,cv2; from multiprocessing import Pool
def g(x):
    import comp2; i=int(round(float(x)*24)); c=comp2.Todo(); t0=time.time(); im=c.total(i); fn=f'/tmp/w/tst/f{i:05d}.jpg'; cv2.imwrite(fn,(im[...,::-1]*255).astype(np.uint8),[1,92]); print(x,round(time.time()-t0,1),flush=True); return fn
if __name__=='__main__':
    with Pool(min(4,len(sys.argv[1].split(',')))) as p: L=p.map(g,sys.argv[1].split(','),1)
    cv2.imwrite('/tmp/w/t.jpg',np.hstack([cv2.resize(cv2.imread(x),None,fx=.6,fy=.6,interpolation=3) for x in L]))
