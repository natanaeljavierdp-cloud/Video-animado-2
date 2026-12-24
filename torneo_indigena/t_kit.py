from rend import *; import kit as K,time,sys,cv2
from geo import *
setup('8',(700,700)); t=time.time(); K.mats(); print('mats',time.time()-t)
IT=dict(palma=lambda:K.palma(1),arbol=lambda:K.arbol(1),ceiba=lambda:K.arbol(2,H=26,cr=9,n=520,contra=True,tr=.9,base=.68,sz=3.2),arau=lambda:K.araucaria(1),yuca=lambda:K.mata(1,'yuca',6,1.7,1.5),pasto=lambda:K.mata(1,'pasto',6,.7,.9),ichu=lambda:K.mata(2,'ichu',7,.7,.8),maguey=lambda:K.roseta(1,'hoja',18,1.1,.09,1.4,.25,.35),helecho=lambda:K.roseta(2,'helecho',11,1.3,.26,1.2,.4,1.3),maiz=lambda:K.maiz(1),
 choza=lambda:K.choza(),nave=lambda:K.nave(),ruka=lambda:K.nave(8,5.5,.25,3.6,'paja_v'),tm=K.templo_mayor,taz=K.templo_az,caz=lambda:K.casa_az(pisos=2),pm=K.piramide_maya,pal=K.palacio_maya,inca=K.casa_inca,canoa=lambda:K.canoa(remos=2),hamaca=K.hamaca,fogata=K.fogata,llama=K.llama,cesto=lambda:K.cesto(f=['#c8a040','#a83020']),emp=lambda:K.empalizada([(-2,0,0),(0,-.5,0),(2,0,0)]))
ims=[]; X=f'/tmp/x{os.getpid()}.png'; OUT=sys.argv[2] if len(sys.argv)>2 else '/tmp/w/t.jpg'
for k,f in IT.items():
    if len(sys.argv)>1 and k not in sys.argv[1].split(','): continue
    t=time.time(); o=f().obj(k); V=np.array([v.co[:] for v in o.data.vertices]) if len(o.data.vertices)<400000 else 0; a,b=V.min(0),V.max(0); c=(a+b)/2; r=np.linalg.norm(b-a)/2; M=cam(c+np.array([.5,-.85,.32])*r*2.9,c,42); luces(M,(.5,-.6,.75),rim=((.3,.8,.5),(.3,.28,.25),(0,0,0),.3)); im,z=shot(f'/dev/shm/k{os.getpid()}.exr'); save(im+(1-im[...,3:])*[.3,.35,.4,0],X); q=cv2.imread(X); cv2.putText(q,f'{k} {len(o.data.polygons)} {time.time()-t:.1f}s',(8,30),0,.9,(255,255,255),2); ims.append(q); bpy.data.objects.remove(o)
n=int(np.ceil(np.sqrt(len(ims)))); ims+= [ims[0]*0]*(-len(ims)%n); cv2.imwrite(OUT,cv2.resize(np.vstack([np.hstack(ims[i:i+n]) for i in range(0,len(ims),n)]),None,fx=.62,fy=.62,interpolation=3)); print(time.time()-t)
