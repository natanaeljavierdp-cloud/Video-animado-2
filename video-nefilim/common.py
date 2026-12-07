import numpy as np, math, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1920
NAVY=(14,26,43); CREAM=(247,244,236); GOLD=(154,116,50); GOLDB=(217,181,106)
GOLDHI=(255,226,160); CREAMTXT=(240,232,214)
FD='/tmp/claude-0/s/600481205792/scratchpad/nef/fonts/'
_fc={}
def font(name,size,var=None):
    k=(name,size,var)
    if k not in _fc:
        f=ImageFont.truetype(FD+name+'.ttf',size,layout_engine=ImageFont.Layout.RAQM)
        if var: f.set_variation_by_name(var)
        _fc[k]=f
    return _fc[k]
def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))
def sstep(x): x=clamp(x); return x*x*(3-2*x)
def eout(x): x=clamp(x); return 1-(1-x)**3
def ein(x): x=clamp(x); return x**3
def ramp(t,a,b): return sstep((t-a)/(b-a)) if b>a else float(t>=a)
def lerp(a,b,x): return a+(b-a)*x
def keyinterp(t,keys):
    """keys: list of (time, value tuple) ; smooth interpolation"""
    if t<=keys[0][0]: return keys[0][1]
    for (t0,v0),(t1,v1) in zip(keys,keys[1:]):
        if t<=t1:
            x=sstep((t-t0)/(t1-t0)); return tuple(a+(b-a)*x for a,b in zip(v0,v1))
    return keys[-1][1]
# ---------------- sprites ----------------
_sc={}
def sprite(txt,f,fill,glow=None,glow_r=10,glow_a=0.8,pad=None,direction=None,shadow=None):
    k=(txt,id(f),fill,glow,glow_r,glow_a,direction,shadow)
    if k in _sc: return _sc[k]
    asc,desc=f.getmetrics()
    p=pad if pad is not None else int(max(glow_r,8)*2.5)
    kw={'direction':direction} if direction else {}
    bb=f.getbbox(txt,anchor='ls',**kw)
    x0=min(0,bb[0]); w=int(max(bb[2],f.getlength(txt,**kw))-x0)+2*p
    top=min(-asc,bb[1]); bot=max(desc,bb[3])
    h=int(bot-top)+2*p
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    ox,oy=p-x0,p-top
    d.text((ox,oy),txt,font=f,fill=fill,anchor='ls',**kw)
    layers=[]
    if shadow:
        a=im.getchannel('A').filter(ImageFilter.GaussianBlur(shadow[1])).point(lambda v:min(255,int(v*shadow[2])))
        s=Image.new('RGBA',im.size,shadow[0]+(0,)); s.putalpha(a); layers.append(s)
    if glow:
        a=im.getchannel('A').filter(ImageFilter.GaussianBlur(glow_r)).point(lambda v:min(255,int(v*glow_a)))
        g=Image.new('RGBA',im.size,glow+(0,)); g.putalpha(a); layers.append(g)
    out=im
    for l in reversed(layers): pass
    if layers:
        base=layers[0]
        for l in layers[1:]: base=Image.alpha_composite(base,l)
        out=Image.alpha_composite(base,im)
    _sc[k]=(out,ox,oy)
    return _sc[k]
def with_alpha(im,a):
    if a>=0.999: return im
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a))); return im
def comp(canvas,im,x,y,alpha=1.0):
    """alpha-composite im at integer (x,y) with clipping"""
    if alpha<=0.004: return
    x=int(round(x)); y=int(round(y)); w,h=im.size; CW,CH=canvas.size
    sx0=max(0,-x); sy0=max(0,-y); sx1=min(w,CW-x); sy1=min(h,CH-y)
    if sx1<=sx0 or sy1<=sy0: return
    if (sx0,sy0,sx1,sy1)!=(0,0,w,h): im=im.crop((sx0,sy0,sx1,sy1))
    canvas.alpha_composite(with_alpha(im,alpha),(x+sx0,y+sy0))
def put_text(canvas,txt,f,fill,x,y,anchor='mid',alpha=1.0,scale=1.0,glow=None,glow_r=10,glow_a=0.8,direction=None,shadow=None):
    """x,y = baseline point; anchor 'mid' centers horizontally, 'left' left"""
    im,ox,oy=sprite(txt,f,fill,glow,glow_r,glow_a,direction=direction,shadow=shadow)
    tw=f.getlength(txt,**({'direction':direction} if direction else {}))
    if scale!=1.0:
        nw,nh=max(1,int(im.size[0]*scale)),max(1,int(im.size[1]*scale))
        im=im.resize((nw,nh),Image.BICUBIC); ox*=scale; oy*=scale; tw*=scale
    ax=x-(tw/2 if anchor=='mid' else (tw if anchor=='right' else 0))
    comp(canvas,im,ax-ox,y-oy,alpha)
# -------------- word layout ----------------
def layout(tokens,maxw,line_h,cx,cy):
    """tokens: list of dict(text,font). returns list with x (left), y (baseline). centered lines"""
    lines=[]; cur=[]; cw=0
    for tk in tokens:
        f=tk['font']; w=f.getlength(tk['text']); sp=f.getlength(' ')
        if cur and cw+sp+w>maxw: lines.append((cur,cw)); cur=[]; cw=0
        if cur: cw+=sp
        tk['_x']=cw; tk['w']=w; cur.append(tk); cw+=w
    if cur: lines.append((cur,cw))
    n=len(lines); asc=tokens[0]['font'].getmetrics()[0]
    y0=cy-(n*line_h)/2+line_h*0.72
    for li,(ln,lw) in enumerate(lines):
        for tk in ln:
            tk['x']=cx-lw/2+tk['_x']; tk['y']=y0+li*line_h; tk['line']=li
    return tokens, y0+(n-1)*line_h
# -------------- camera ----------------
def cam_layer(canvas,layer,cx,cy,z,par,alpha=1.0,opaque=False):
    lw,lh=layer.size; zl=1+(z-1)*par; a=1/zl
    c=lw/2+cx*par-W/2*a; f=lh/2+cy*par-H/2*a
    img=layer.transform((W,H),Image.AFFINE,(a,0,c,0,a,f),resample=Image.BILINEAR)
    if opaque: return img
    if alpha<1: img=with_alpha(img,alpha)
    canvas.alpha_composite(img); return canvas
def to_screen(lx,ly,layer_size,cx,cy,z,par):
    lw,lh=layer_size; zl=1+(z-1)*par
    return ((lx-lw/2-cx*par)*zl+W/2,(ly-lh/2-cy*par)*zl+H/2,zl)
# -------------- procedural helpers ----------
def vgrad(w,h,stops):
    """stops: list of (pos 0..1, rgb)"""
    ys=np.linspace(0,1,h)
    out=np.zeros((h,3))
    ps=[s[0] for s in stops]
    for c in range(3): out[:,c]=np.interp(ys,ps,[s[1][c] for s in stops])
    arr=np.repeat(out[:,None,:],w,1)
    return arr
def np2im(a,mode='RGB'):
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8),mode)
def stars(arr,n,seed,rmax=2.2,bright=(120,255),color=(255,245,225)):
    rng=np.random.default_rng(seed); h,w=arr.shape[:2]
    for _ in range(n):
        x=rng.uniform(0,w); y=rng.uniform(0,h); r=rng.uniform(0.6,rmax)*rng.uniform(0.5,1); b=rng.uniform(*bright)/255
        R=int(r*3)+2; xi,yi=int(x),int(y)
        y0,y1=max(0,yi-R),min(h,yi+R+1); x0,x1=max(0,xi-R),min(w,xi+R+1)
        if y1<=y0 or x1<=x0: continue
        yy,xx=np.mgrid[y0:y1,x0:x1]; g=np.exp(-((xx-x)**2+(yy-y)**2)/(2*(r*0.7)**2))*b
        arr[y0:y1,x0:x1,:3]+=g[...,None]*np.array(color)*(1 if arr.shape[2]==3 else 1)
        if arr.shape[2]==4: arr[y0:y1,x0:x1,3]=np.maximum(arr[y0:y1,x0:x1,3],g*255)
    return arr
def ridge(w,seed,base,amp,freqs=(1,2.3,5.1,11.7),rough=0.5):
    rng=np.random.default_rng(seed); x=np.arange(w)
    y=np.full(w,float(base))
    for i,f in enumerate(freqs):
        y+=amp*(rough**i)*np.sin(2*np.pi*f*x/w+rng.uniform(0,6.28))
    return y
def poly_layer(w,h,ys,color,blur=0,alpha=255):
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    pts=[(i,ys[i]) for i in range(0,w,2)]+[(w-1,ys[-1]),(w,h),(0,h)]
    d.polygon(pts,fill=color+(alpha,))
    if blur: im=im.filter(ImageFilter.GaussianBlur(blur))
    return im
def soft_blob(w,h,cx,cy,rx,ry,color,alpha,blur):
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=color+(int(alpha),))
    return im.filter(ImageFilter.GaussianBlur(blur))
def parchment(w,h,seed=3,edge=True):
    rng=np.random.default_rng(seed)
    base=np.ones((h,w,3))*np.array(CREAM,float)
    # low freq mottling
    sm=rng.standard_normal((h//40+2,w//40+2))
    sm=np.array(Image.fromarray(((sm*30)+128).clip(0,255).astype(np.uint8)).resize((w,h),Image.BICUBIC),float)-128
    base+=sm[...,None]*np.array([0.10,0.12,0.18])*-1
    fib=rng.standard_normal((h,w//3+1)); fib=np.repeat(fib,3,1)[:, :w]
    base+=fib[...,None]*2.0
    if edge:
        yy,xx=np.mgrid[0:h,0:w]
        dx=np.minimum(xx,w-1-xx)/w; dy=np.minimum(yy,h-1-yy)/h
        e=np.clip(1-np.minimum(dx*9,dy*12),0,1)**2
        base-=e[...,None]*np.array([40,48,70])
    return base
