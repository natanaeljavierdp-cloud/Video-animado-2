import sys,time;sys.path.insert(0,'src')
from b3d import *
S=init()
grid(10,10,4,4,mat(None,tex=T('Bricks059')),uvs=2)
sph(1,mat((.8,.1,.1)),32,loc=(0,0,1));box((1,1,1),mat((1,.8,.3),emi=True),loc=(1.8,0,.5),bev=.05)
look(S.camera,(3,-6,3),(0,0,1),lens=30)
for i in range(3):
    t=time.time();A,Z,N=passes(S.camera,1080,1920);print('T',time.time()-t)
print(A.shape,A.dtype,Z.shape,Z.min(),Z.max(),N.shape,A[...,:3].max(),N.min((0,1)),N.max((0,1)))
import cv2;cv2.imwrite('assets/t1.png',np.hstack([A[::2,::2,2::-1],N[::2,::2,2::-1],np.repeat(np.minimum(Z[::2,::2,None],15)/15,3,2)])*255)
