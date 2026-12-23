"""Texturas: CC0 de ambientCG recoloreadas + procedurales. sRGB uint8."""
import numpy as np,cv2,glob,os
from geo import fbm,vnoise,ridged
R=os.path.join(os.path.dirname(__file__),'..');rng=np.random.default_rng(5)
def acg(n,k='Color'): return cv2.cvtColor(cv2.imread(glob.glob(f'{R}/tex/x/{n}/*_{k}.jpg')[0]),cv2.COLOR_BGR2RGB)
def tint(im,c,sat=1.,con=1.,gain=1.):
    im=im.astype(np.float32)/255;l=im.mean(-1,keepdims=True);m=l.mean();x=(l+(im-l)*sat-m)*con+m
    return (np.clip(x/m*np.array(c)*gain,0,1)*255).astype(np.uint8)
def noise(h,w,s,seed=0,o=5): 
    y,x=np.mgrid[0:h,0:w];return fbm(x/w*s,y/h*s*h/w,o,seed)
def lerp(a,b,t): t=np.asarray(t)[...,None];return np.array(a)*(1-t)+np.array(b)*t
def per(f):  # hace periódica en x
    w=f.shape[1];t=np.linspace(0,1,w)[None,:];return f*(1-t)+np.roll(f,w//2,1)*0+f[:,::-1]*t if False else f
def cherry_tex(stage=0.,seed=0,h=512,w=512):
    """stage 0 roja -> 1 seca marrón oscuro. v=0 ombligo (fila inferior)"""
    y=np.linspace(1,0,h)[:,None]*np.ones((1,w));x=np.linspace(0,1,w)[None]*np.ones((h,1))
    cx,sx=np.cos(2*np.pi*x),np.sin(2*np.pi*x)
    n=fbm(cx*2+7+seed,sx*2+y*5,5,seed);n2=fbm(cx*7+seed,sx*7+y*16,4,seed+9)
    c=lerp([.50,.012,.022],[.83,.07,.045],np.clip((n-.28)*2.1,0,1))
    c=lerp(c,[.80,.26,.06],np.clip((y-.86)*5,0,1)*.55*np.clip(n2*1.4,0,1))
    sp=(fbm(cx*26+3,sx*26+y*60,2,seed+4)>.735);sp=cv2.GaussianBlur(sp.astype(np.float32),(0,0),1.1)
    c=lerp(c,[.95,.55,.36],sp*.45)
    # etapa seca
    wr=np.abs(fbm(cx*3+y*2,sx*3+y*5,5,seed+20)*2-1);wr=np.clip(1-wr*5,0,1)
    d=lerp([.115,.040,.025],[.26,.115,.055],np.clip((n2-.25)*1.9,0,1));d=d*(1-.6*wr[...,None])
    mid=lerp([.30,.03,.03],[.44,.075,.04],n2)*(1-.3*wr[...,None])
    if stage<.5:c=lerp(c,mid,np.full_like(n,stage*2))
    else:c=lerp(mid,d,np.full_like(n,stage*2-1))
    o=np.clip(1-np.abs(y-.045)/.022,0,1)*.7+np.clip((.028-y)/.01,0,1)*.9
    c=lerp(c,[.17,.09,.045],np.clip(o,0,1))
    return (np.clip(c,0,1)**(1/1.0)*255).astype(np.uint8)
def atlas(tiles,c):
    r=-(-len(tiles)//c);h,w=tiles[0].shape[:2];A=np.zeros((h*r,w*c,3),np.uint8)
    for i,t in enumerate(tiles):
        y=r-1-i//c;A[y*h:(y+1)*h,(i%c)*w:(i%c+1)*w]=t
    return A
def leaf_rect(which=4,h=512,w=256):
    """desenrolla una hoja real CC0 a un rectángulo: u largo (columna), v ancho"""
    im=acg('LeafSet022');op=acg('LeafSet022','Opacity')[...,0]>128
    n,l,st,_=cv2.connectedComponentsWithStats(op.astype(np.uint8));o=[i for i in range(1,n) if st[i,4]>5000]
    o.sort(key=lambda i:(st[i,1]//300,st[i,0]));i=o[which%len(o)];x0,y0,bw,bh,_=st[i];mk=l==i
    out=np.zeros((h,w,3),np.float32)
    mx=np.zeros((h,w),np.float32);my=np.zeros((h,w),np.float32)
    ys=np.linspace(y0+bh*.04,y0+bh*.86,h);Ls=[];Rs=[]
    for yy in ys:
        xs=np.where(mk[int(yy)])[0];Ls.append(xs.min()+4);Rs.append(xs.max()-4)
    Ls=cv2.GaussianBlur(np.array(Ls,np.float32)[:,None],(1,31),0)[:,0];Rs=cv2.GaussianBlur(np.array(Rs,np.float32)[:,None],(1,31),0)[:,0]
    for k in range(h):mx[k]=np.linspace(Ls[k],Rs[k],w);my[k]=ys[k]
    return cv2.remap(im,mx,my,cv2.INTER_CUBIC)
def leaf_tex(which=4,c=(.10,.27,.045),seed=0,con=1.25):
    im=leaf_rect(which).astype(np.float32)/255;l=im.mean(-1);l=l/cv2.GaussianBlur(l,(0,0),40)
    l=np.clip(1+(l-1)*con*1.5,.4,1.9);h,w=l.shape
    x=np.abs(np.linspace(-1,1,w))[None];mid=np.exp(-(x/.022)**2)*np.ones((h,1))
    yy=np.linspace(0,1,h)[:,None];ve=np.exp(-((np.mod(yy*11+x*1.5+.06*np.sin(x*5),1)-.5)/.05)**2)*np.clip(1-x*1.02,0,1)
    n=noise(h,w,4,seed)
    c0=np.array(c);t=lerp(c0*.72,c0*1.35,np.clip(n*1.6-.3,0,1))*l[...,None]
    t=lerp(t,c0*2.1+[.10,.09,.02],mid*.65);t=lerp(t,c0*1.75+[.04,.04,0],ve*.34)
    t=np.clip(t,0,1);t=np.rot90(t,-1)  # u -> largo
    return (t*255).astype(np.uint8)[:, ::1]
def bean_tex(kind,seed=0,h=256,w=256):
    n=noise(h,w,6,seed);n2=noise(h,w,40,seed+3,3);y=np.linspace(1,0,h)[:,None]
    C=dict(green=([.29,.41,.27],[.47,.59,.42]),yellow=([.72,.52,.17],[.87,.69,.30]),cinn=([.33,.215,.125],[.46,.32,.19]),roast=([.15,.098,.062],[.30,.20,.125]),
           parch=([.74,.60,.36],[.90,.79,.55]),wet=([.70,.60,.36],[.93,.84,.60]))[kind]
    c=lerp(C[0],C[1],np.clip((n*.7+n2*.3)*1.8-.4,0,1));return (np.clip(c,0,1)*255).astype(np.uint8)
def bark(): 
    n=noise(256,256,10,3);n2=noise(256,64,20,8);n2=cv2.resize(n2,(256,256));return (np.clip(lerp([.16,.12,.05],[.42,.36,.18],np.clip(n*.6+n2*.6-.1,0,1)),0,1)*255).astype(np.uint8)
def flag(n):
    im=cv2.cvtColor(cv2.imread(f'{R}/flags/{n}.png'),cv2.COLOR_BGR2RGB);h,w=im.shape[:2];W=int(round(h*1.5))
    if n=='hn':   # 1:2 -> 2:3 quitando solo franja lisa a los lados (estrellas intactas)
        d=(w-W)//2;im=im[:,d:d+W]
    elif n=='br': # 10:7 -> 2:3 extendiendo el verde liso
        d=(W-w)//2;im=cv2.copyMakeBorder(im,0,0,d,W-w-d,cv2.BORDER_REPLICATE)
    im=cv2.resize(im,(1536,1024),interpolation=cv2.INTER_AREA if h>1024 else cv2.INTER_CUBIC)
    return im
