"mapa satelital oscuro (NASA Blue Marble + Black Marble): python maps.py bm.jpg nl.jpg mapa.jpg"
import numpy as np,sys; from PIL import Image
L=lambda p:np.asarray(Image.open(p).convert('RGB'),np.float32)/255
bm,nl=L(sys.argv[1]),L(sys.argv[2]); g=bm.mean(-1,keepdims=True)
sea=np.clip((bm[...,2:]-bm[...,:1]*1.25-.02)*9,0,1)
b=(g*.55+bm*.45)*np.array([.55,.66,.80],np.float32); water=g*np.array([.10,.26,.62],np.float32)*.9+np.array([.010,.030,.075],np.float32); b=b*1.25*(1-sea)+water*sea+np.array([.004,.012,.03],np.float32)
l=np.clip(nl-np.array([.10,.10,.20],np.float32),0,1).mean(-1,keepdims=True); o=np.clip(b+l*np.array([1.7,1.15,.55],np.float32),0,1)
if len(sys.argv)>4:
    h,w=o.shape[:2]; la=70-120*(np.arange(h)+.5)/h; x=(np.arange(w)+.5)/w; S=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); k=S((57-la)/14)[:,None]*S(x/.12)[None]*S((1-x)/.12)[None]; o=o*k[...,None]+np.array([4,13,25],np.float32)/255*(1-k[...,None])
Image.fromarray((o*255+.5).astype(np.uint8)).save(sys.argv[3],quality=93)
