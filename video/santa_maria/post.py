"""Etalonaje de los EXR lineales: exposicion, resplandor, curva de cine, vineta, grano y fundido."""
import numpy as np, sys, os
from scipy.ndimage import gaussian_filter, zoom
def read(p):
    import OpenEXR
    with OpenEXR.File(p) as f:
        ch=f.channels();k=next(iter(ch))
        if k in('RGB','RGBA'): return ch[k].pixels[...,:3].astype('f')
        pre='' if 'R' in ch else [c for c in ch if c.endswith('.R')][0][:-1]
        return np.stack([ch[pre+c].pixels for c in 'RGB'],-1).astype('f')
EV=[(0,1.0),(96,1.0),(192,1.0),(193,1.0),(264,1.0),(480,1.0)]
def curve(x): # ACES ajustado (Narkowicz) suavizado
    a=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1);return a
def grade(im,f,seed=None):
    h,w=im.shape[:2];S=w/1080
    im=np.nan_to_num(np.clip(im,0,200))*np.interp(f,*zip(*EV))*GAIN
    b=np.zeros_like(im)
    src=np.minimum(im,30.)
    hi=np.maximum(src-.55,0)
    for s,k in((5,.10),(16,.060),(48,.040),(130,.022)):
        d=max(1,int(s*S/3));q=hi[:h//d*d,:w//d*d].reshape(h//d,d,w//d,d,3).mean((1,3)) if d>1 else hi
        q=np.stack([gaussian_filter(q[...,c],s*S/d) for c in range(3)],-1);b+=k*(zoom(q,(h/q.shape[0],w/q.shape[1],1),order=1) if d>1 else q)
    im=im+b
    y,x=np.mgrid[0:h,0:w];r=np.hypot((x/w-.5)*.95,(y/h-.5)*1.05);im*=(1-.42*np.clip((r-.22)/.55,0,1)**1.6)[...,None]
    o=curve(im*1.05)
    l=o.mean(-1,keepdims=True);o=l+(o-l)*1.06
    o=o+np.array([.000,.0025,.007])*(1-o)**6
    o=np.where(o<.0031308,o*12.92,1.055*np.clip(o,1e-6,1)**(1/2.4)-.055)
    rs=np.random.RandomState(f if seed is None else seed);g=gaussian_filter(rs.randn(h,w),.55*max(S,.5));g/=g.std();o=o+g[...,None]*.0085*(1.2-o)
    fd=np.clip((479-f)/13.,0,1);o=o*(fd*fd*(3-2*fd))
    return np.clip(o,0,1)
GAIN=float(os.environ.get('GAIN','1.0'))
if __name__=='__main__':
    from PIL import Image
    out=[]
    for p in sys.argv[2:]:
        f=int(''.join(c for c in os.path.basename(p) if c.isdigit()));out.append(grade(read(p),f if f<460 else 460))
    Image.fromarray((np.concatenate(out,1)*255).astype('uint8')).save(sys.argv[1])
