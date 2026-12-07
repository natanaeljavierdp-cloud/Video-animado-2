import numpy as np, math, re, json
from PIL import Image, ImageDraw, ImageFilter
from common import *
from timing import *
# ---- rays (diagonal golden light) ----
_yy,_xx=np.mgrid[0:H:2,0:W:2].astype(np.float32)
_ang=math.radians(28)
_u=(_xx*math.cos(_ang)-_yy*math.sin(_ang))
_v=(_xx*math.sin(_ang)+_yy*math.cos(_ang))
_rng=np.random.default_rng(11)
_L=4096
prof=np.zeros(_L,np.float32)
for _ in range(16):
    c=_rng.uniform(0,_L); wdt=_rng.uniform(25,120); a=_rng.uniform(0.3,1.0)
    d=np.minimum(np.abs(np.arange(_L)-c),_L-np.abs(np.arange(_L)-c)); prof+=a*np.exp(-(d/wdt)**2)
prof=np.convolve(np.concatenate([prof[-60:],prof,prof[:60]]),np.ones(41)/41,'same')[60:-60].astype(np.float32)
_fall=np.clip(1-_v/ (H*1.05),0,1)**1.6
def rays(t):
    idx=np.floor(_u+t*14.0).astype(np.int64)%_L
    r=prof[idx]*_fall*(0.75+0.25*math.sin(t*0.7))
    r=np.repeat(np.repeat(r,2,0),2,1)
    return r
# ---- dust ----
_dr=np.random.default_rng(5); ND=150
D_x=_dr.uniform(0,W,ND); D_y=_dr.uniform(0,H,ND); D_vx=_dr.uniform(-8,14,ND); D_vy=_dr.uniform(-22,-4,ND)
D_r=_dr.uniform(1.0,4.5,ND)**1.0; D_ph=_dr.uniform(0,6.28,ND); D_b=_dr.uniform(0.25,0.9,ND)
_spr={}
def _dsprite(r):
    k=round(r*2)/2
    if k not in _spr:
        R=int(k*3)+2; yy,xx=np.mgrid[-R:R+1,-R:R+1]; _spr[k]=np.exp(-(xx**2+yy**2)/(2*(k*0.8)**2)).astype(np.float32)
    return _spr[k]
def dust(acc,t,color,strength=1.0):
    for i in range(ND):
        x=(D_x[i]+D_vx[i]*t+18*math.sin(t*0.4+D_ph[i]))%W; y=(D_y[i]+D_vy[i]*t)%H
        b=D_b[i]*(0.55+0.45*math.sin(t*1.7+D_ph[i]*3))*strength
        s=_dsprite(D_r[i]); R=s.shape[0]//2; xi,yi=int(x),int(y)
        y0,y1=yi-R,yi+R+1; x0,x1=xi-R,xi+R+1
        if y0<0 or x0<0 or y1>H or x1>W: continue
        acc[y0:y1,x0:x1]+=s[...,None]*(np.array(color,np.float32)*b)
# ---- vignette, grain ----
_yy2,_xx2=np.mgrid[0:H,0:W].astype(np.float32)
_rr=np.sqrt(((_xx2-W/2)/(W*0.62))**2+((_yy2-H/2)/(H*0.6))**2)
VIG=(1-0.42*np.clip(_rr-0.45,0,1.2)**1.5).astype(np.float32)[...,None]
del _yy2,_xx2,_rr
_gr=np.random.default_rng(9)
GRAIN=[(_gr.standard_normal((H,W)).astype(np.float32)*4.2) for _ in range(6)]
# ---- big blurred word ----
_bw={}
def bigword_mask(word):
    if word not in _bw:
        f=font('Cinzel',430,'Black'); tw=int(f.getlength(word))+300
        im=Image.new('L',(tw,700),0); ImageDraw.Draw(im).text((150,520),word,font=f,fill=255,anchor='ls')
        im=im.resize((tw//4,175),Image.BILINEAR).filter(ImageFilter.GaussianBlur(7)).resize((tw,700),Image.BICUBIC)
        _bw[word]=np.asarray(im,np.float32)/255
    return _bw[word]
def bigword(acc,t,word,color,alpha):
    m=bigword_mask(word); mh,mw=m.shape
    x=int(W/2-mw/2+math.sin(t*0.13)*160-((t*12)%1)) ; y=int(1180-mh/2+math.sin(t*0.09)*40)
    sx0=max(0,-x); sx1=min(mw,W-x); sy0=max(0,-y); sy1=min(mh,H-y)
    mm=m[sy0:sy1,sx0:sx1][...,None]*alpha
    reg=acc[y+sy0:y+sy1,x+sx0:x+sx1]
    reg[:]=reg*(1-mm)+np.array(color,np.float32)*mm
# ---- corners ----
CORNERS={}
def corners(canvas,sets,alpha,cream):
    f=font('Cinzel',23,'Bold'); col=(120,100,62) if cream else (176,158,118)
    lh=31; m=46
    for pos,lines in zip(['tl','tr','bl','br'],sets):
        for i,l in enumerate(lines):
            y=m+24+i*lh if pos[0]=='t' else H-m-(len(lines)-1-i)*lh-8
            if pos[1]=='l': put_text(canvas,l,f,col,m,y,anchor='left',alpha=alpha*0.85)
            else: put_text(canvas,l,f,col,W-m,y,anchor='right',alpha=alpha*0.85)
# ---- subtitles ----
KEYW={'gigantes','nefilim','caídos','tres','langostas','maldad'}
def _n(w): return re.sub(r'[^\wáéíóúñü]','',w.lower())
def build_subs():
    words=[dict(text=w,s=s,e=e) for w,s,e in A]
    for i,w in enumerate(words):
        w['key']=_n(w['text']) in KEYW
    for i in range(len(words)-2):
        if [_n(words[i+k]['text']) for k in range(3)]==['hijos','de','dios']:
            for k in range(3): words[i+k]['key']=True
    chunks=[]; cur=[]
    for i,w in enumerate(words):
        if cur:
            prev=cur[-1]; L=sum(len(x['text'])+1 for x in cur)
            if (re.search(r'[.?!:»…]$',prev['text']) or (prev['text'].endswith(',') and len(cur)>=2)
                or len(cur)>=4 or L+len(w['text'])>24 or w['s']-prev['e']>0.45):
                chunks.append(cur); cur=[]
        cur.append(w)
    chunks.append(cur)
    for j,c in enumerate(chunks):
        c0=c[0]['s']-0.06; c1=c[-1]['e']+0.5
        if j+1<len(chunks): c1=min(c1,chunks[j+1][0]['s']-0.06)
        chunks[j]=dict(words=c,t0=c0,t1=c1)
    return chunks
SUBS=build_subs()
_lay={}
def subtitles(canvas,t,cream,hide):
    for iv in hide:
        if iv[0]<=t<iv[1]: return
    for ci,c in enumerate(SUBS):
        if c['t0']<=t<c['t1']:
            break
    else: return
    fsz=66; f=font('Montserrat',fsz,'Black')
    key=(ci,)
    if key not in _lay:
        toks=[dict(text=w['text'].replace('«','').replace('»','').strip('"'),font=f,w0=w) for w in c['words']]
        toks=[tk for tk in toks if tk['text']]
        _lay[key]=layout(toks,930,82,W/2,330)[0]
    toks=_lay[key]
    fade=min(1,(c['t1']-t)/0.12)
    for tk in toks:
        w=tk['w0']; a=clamp((t-w['s']+0.06)/0.10)
        if a<=0: continue
        if cream: fill=GOLD if w['key'] else NAVY; sh=((247,244,236),6,0.9)
        else: fill=GOLDB if w['key'] else (255,255,255); sh=((5,10,18),8,1.0)
        sc=1+0.12*(1-eout((t-w['s']+0.06)/0.16))
        put_text(canvas,tk['text'],f,fill,tk['x']+tk['w']/2,tk['y'],anchor='mid',alpha=a*fade,scale=sc,shadow=sh)
