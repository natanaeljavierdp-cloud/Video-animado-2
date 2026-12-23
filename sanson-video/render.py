import sys,time,os
from shots import *
n=sys.argv[1];C=globals()[n];i=ALL.index(C);OV=.30;D='/home/user/w/fr/'+n;os.makedirs(D,exist_ok=True)
a=0 if i==0 else math.ceil((C.t0-OV)*24);b=int(61.0*24) if i==len(ALL)-1 else math.floor((C.t1+OV)*24)+1
td=[f for f in range(a,b) if not os.path.exists(f'{D}/{f:05d}.jpg')]
if td:
    S=C();T=[]
    for f in td:
        t=time.time();im=S.frame(f/24);cv2.imwrite(f'{D}/t.jpg',im,[1,98,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]);os.rename(f'{D}/t.jpg',f'{D}/{f:05d}.jpg');T.append(time.time()-t)
        if len(T)==10:print('TEST',n,'10 frames avg',round(sum(T)/10,2),'max',round(max(T),2),flush=True)
    print('DONE',n,len(T),'frames avg',round(sum(T)/len(T),2),flush=True)
