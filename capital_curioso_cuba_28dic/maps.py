import numpy as np; from PIL import Image,ImageFilter,ImageDraw; import json,sys; Image.MAX_IMAGE_PIXELS=None
from scipy.ndimage import gaussian_filter as gf
L=lambda p,s=None:np.asarray((Image.open(p).convert('RGB') if s is None else Image.open(p).convert('RGB').resize((s,s),3)),np.float32)/255
def dark(bm,nl,k=1.):
    g=bm.mean(-1,keepdims=True); b=g*.75+bm*.25; b=b*np.array([.36,.55,.86])*.62; l=np.clip(nl-np.array([.05,.05,.16]),0,1); i=l.mean(-1,keepdims=True); b=b*1.75+np.array([.008,.024,.058]); return np.clip(b+i*np.array([1.25,.86,.45])*k,0,1)
def feather(n,w): x=np.minimum(np.arange(n),np.arange(n)[::-1])/w; x=np.clip(x,0,1); x=x*x*(3-2*x); return np.outer(x,x)
sv=lambda a,p: Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p)
sv(dark(L('tex/bm0.jpg')*np.array([.8,.72,.55]),L('tex/nl0.jpg')),'tex/m0.png')
a=dark(L('tex/bm1.jpg'),L('tex/nl1.jpg')); sv(np.dstack([a,feather(3000,300)]),'tex/m1.png')
h=L('tex/hab.jpg'); rng=np.random.default_rng(4); mx=h.max(-1);mn=h.min(-1); sat=(mx-mn)/(mx+1e-3); urb=np.clip((mx-.40)*4,0,1)*np.clip((.36-sat)*6,0,1); land=(gf(mx,2)>.16); urb=gf(urb,3)*land
pts=(rng.random(urb.shape)<.013*urb+.0002*land).astype(np.float32)*rng.uniform(.4,1.6,urb.shape); li=gf(pts,.9)*6+gf(pts,4)*26+gf(urb,20)*.09
b=(h.mean(-1,keepdims=True)*.6+h*.4)*np.array([.30,.48,.78])*.95; b=np.where(land[...,None],b+np.array([.006,.012,.026]),b+np.array([.010,.028,.062]))
im=b+li[...,None]*np.array([1.,.58,.22]); sv(np.dstack([im,feather(im.shape[0],420)]),'tex/m2.png')
Image.open('tex/m2.png').convert('RGB').resize((900,900)).save('work/m2.jpg'); Image.open('tex/m1.png').convert('RGB').resize((900,900)).save('work/m1.jpg')
