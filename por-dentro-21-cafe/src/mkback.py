import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from stage import *;import comp as C,scenes as A
s=A.PlantBack('plant');S=Stage(res=(2200,2700),aa='8');s.build(S);g=S.gbuffer((1.5,-5,s.g+4.2),(0,14,s.g+3.8),54,near=.3);g['sm']=s.sm
L=C.default_look(sun=s.sun,sunc=(2.9,2.05,1.2),sky=A.SKY_CO,ao=.8,fog=A.FOGS['co']);I,inf=C.render(g,L,3.)
I=np.minimum(I,6);I=I+np.maximum(I-.9,0)*1.2;B=C.lens_blur(C.lens_blur(I.astype(np.float32),34),9);np.save('cache_plant.npy',B.astype(np.float16));import cv2;cv2.imwrite('t.png',cv2.resize(C.finish(B,L),(733,900))[...,::-1])
