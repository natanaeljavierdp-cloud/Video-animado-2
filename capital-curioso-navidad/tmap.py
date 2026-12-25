import sys,time;sys.path.insert(0,'src')
from maplib import *;import shade as sd
t=time.time();M=Map();print('load',time.time()-t);o=[]
for c,kw in((Cam(-78,2,118,20,-8),{}),(Cam(-76,2,130,28,0),dict(lights=1,wave=((-74,3),32),gold=1)),(Cam(-73.5,5,24,38,8),dict(hl=dict(co=1))),(Cam(-66.3,18.3,5.0,40,-10),dict(hl=dict(pr=1))),(Cam(-80,8,125,25,0),dict(hl={k:1 for k in FIVE},lights=.6,gold=.6))):
    t=time.time();im=M.render(c,1.,**kw);im=finish(im);print(time.time()-t);o.append(cv2.resize(im[...,::-1]*255,(480,853),interpolation=cv2.INTER_AREA))
cv2.imwrite('prev/map.jpg',np.hstack(o).astype(np.uint8))
