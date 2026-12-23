import sys,os,time,json,math; sys.path.insert(0,'/tmp/work')
import numpy as np, cv2, numba as nb
from numba import njit, prange
from PIL import Image,ImageDraw,ImageFont
from common import *
from vw import load
cv2.setNumThreads(4)
HG=np.load('data/height16.npy'); LT=np.load('data/lights.npy').astype(np.float32)/255; BD=np.load('data/border.npy')
SD={k:(lambda z:(z['sd'],int(z['x0']),int(z['y0'])))(np.load(f'data/sdf_{k}.npz')) for k in['MEX','USA','COL','CHL','URY','PAN','CRI']}
def fbm(n,seed,oct_=6,b0=3):
    r=np.random.default_rng(seed); o=np.zeros((n,n),np.float32); a=1.
    for k in range(oct_):
        m=b0*2**k; g=r.random((m,m)).astype(np.float32); g=np.pad(g,2,mode='wrap'); z=cv2.resize(g,None,fx=n/m,fy=n/m,interpolation=cv2.INTER_CUBIC); q=int(round(2*n/m)); o+=a*z[q:q+n,q:q+n]; a*=.52
    o-=o.min(); return o/o.max()
NZ=fbm(1024,1); NZ2=fbm(1024,7,6,4)
@njit(fastmath=True,inline='always')
def bil(A,u,v,wrap):
    h,w=A.shape; x=int(math.floor(u)); y=int(math.floor(v)); fx=u-x; fy=v-y
    if wrap: x0=x%w; y0=y%h; x1=(x+1)%w; y1=(y+1)%h
    else:
        x0=min(max(x,0),w-1); y0=min(max(y,0),h-1); x1=min(max(x+1,0),w-1); y1=min(max(y+1,0),h-1)
    return (A[y0,x0]*(1-fx)+A[y0,x1]*fx)*(1-fy)+(A[y1,x0]*(1-fx)+A[y1,x1]*fx)*fy
@njit(parallel=True,fastmath=True)
def base(C,Z,al,p,R,F,HG,LT,BD,t,far,bord,PLg,lightk,out_,kind,WP):
    H,W=Z.shape
    for j in prange(H):
        for i in range(W):
            dx=(i+.5-W/2)/F; dy=(H/2-j-.5)/F
            rx=R[0,0]*dx+R[0,1]*dy-R[0,2]; ry=R[1,0]*dx+R[1,1]*dy-R[1,2]; rz=R[2,0]*dx+R[2,1]*dy-R[2,2]
            ln=math.sqrt(rx*rx+ry*ry+rz*rz); z=Z[j,i]
            sky_=1.0/(1+abs(rz/ln)*9.0); up=max(0.,rz/ln)
            sr=.0022+.012*sky_; sg=.0075+.034*sky_; sb=.021+.080*sky_
            if z>500:
                kind[j,i]=0; out_[j,i,0]=sr; out_[j,i,1]=sg; out_[j,i,2]=sb; WP[j,i,0]=1e6; continue
            wx=p[0]+rx*z; wy=p[1]+ry*z; wz=p[2]+rz*z; WP[j,i,0]=wx; WP[j,i,1]=wy; WP[j,i,2]=wz
            u=wx+126; v=62-wy
            h=bil(HG,u*16-.5,v*16-.5,False)
            r=C[j,i,0]; g=C[j,i,1]; b=C[j,i,2]
            r=max(r-.047,.0); g=max(g-.053,.0); b=max(b-.062,.0)
            if wz<h+.10:
                kind[j,i]=1; r=r*1.25+.0012; g=g*1.25+.0035; b=b*1.25+.0095
                l=.3*r+.5*g+.2*b
                r=(r*.55+l*.45)*.80; g=(g*.55+l*.45)*.95; b=(b*.55+l*.45)*1.32
                L=bil(LT,u*64-.5,v*64-.5,False); L=L*L*lightk
                r+=L*1.15; g+=L*1.12; b+=L*1.20
                x0=int(u*64); y0=int(v*64)
                if 0<=x0<BD.shape[1] and 0<=y0<BD.shape[0]:
                    q=BD[y0,x0]/255.*bord*min(1.,40./z); r+=.10*q; g+=.16*q; b+=.26*q
            else:
                kind[j,i]=2; r*=1.05; g*=1.06; b*=1.06
            for k in range(PLg.shape[0]):
                ax=wx-PLg[k,0]; ay=wy-PLg[k,1]; az=wz-PLg[k,2]; q=PLg[k,3]/(1+(ax*ax+ay*ay+az*az)/(PLg[k,4]*PLg[k,4]))**1.6
                amb=.045 if kind[j,i]==1 else .006
                r+=q*(PLg[k,5]*(amb+r)); g+=q*(PLg[k,6]*(amb+g)); b+=q*(PLg[k,7]*(amb+b))
            f=1-math.exp(-(z*ln/far)**2.0)
            if kind[j,i]==2: f*=.6
            out_[j,i,0]=r*(1-f)+sr*f; out_[j,i,1]=g*(1-f)+sg*f; out_[j,i,2]=b*(1-f)+sb*f
@njit(parallel=True,fastmath=True)
def country(O,kind,WP,sd,x0,y0,cx,cy,rad,k,t,px,far,p):
    H,W=kind.shape; h,w=sd.shape
    for j in prange(H):
        for i in range(W):
            if kind[j,i]!=1: continue
            wx=WP[j,i,0]; wy=WP[j,i,1]; u=(wx+126)*64-x0-.5; v=(62-wy)*64-y0-.5
            if u<0 or v<0 or u>w-2 or v>h-2: continue
            d=math.sqrt((wx-cx)**2+(wy-cy)**2)
            a=min(1.,max(0.,(rad-d)/2.5))
            if a<=0: continue
            s=bil(sd,u,v,False); z=math.sqrt((wx-p[0])**2+(wy-p[1])**2+(WP[j,i,2]-p[2])**2); pw=max(.045,z/px*2.2)
            fg=math.exp(-(z/far)**2); a*=k*(.25+.75*fg); wave=math.exp(-((rad-d-1.5)/1.8)**2) if rad<44 else 0.
            r=O[j,i,0]; g=O[j,i,1]; b=O[j,i,2]; l=.3*r+.6*g+.1*b
            ins=min(1.,max(0.,s/pw+.5))
            fr=.13+1.55*l+.10*math.sin(t*2.2+(wx+wy)*.25)*.35; m=.80*a*ins
            r=r*(1-m)+m*(fr+.25*wave); g=g*(1-m)+m*(.012+.42*l*l+.05*wave); b=b*(1-m)+m*(.016+.42*l*l+.05*wave)
            e=math.exp(-(s/pw)**2)*a; gl=math.exp(-abs(s)/(.32+pw*2))*a*(.30 if s>0 else .20)
            r+=e*1.25+gl*.75; g+=e*.32+gl*.05; b+=e*.30+gl*.06
            O[j,i,0]=r; O[j,i,1]=g; O[j,i,2]=b
@njit(parallel=True,fastmath=True)
def clouds(O,Z,p,R,F,lay,N1,N2,t):
    H,W=Z.shape
    for j in prange(H):
        for i in range(W):
            dx=(i+.5-W/2)/F; dy=(H/2-j-.5)/F
            rx=R[0,0]*dx+R[0,1]*dy-R[0,2]; ry=R[1,0]*dx+R[1,1]*dy-R[1,2]; rz=R[2,0]*dx+R[2,1]*dy-R[2,2]; z=Z[j,i]
            if z>500: z=1e9
            for q in range(lay.shape[0]):
                hz,sc,cov,op,dr,far=lay[q,0],lay[q,1],lay[q,2],lay[q,3],lay[q,4],lay[q,5]
                if op<=0 or abs(rz)<1e-5: continue
                s=(hz-p[2])/rz
                if s<.4 or s>z+.0 or s>far*3: continue
                x=p[0]+rx*s; y=p[1]+ry*s
                n=bil(N1,(x/sc+t*dr)*1024,(y/sc+t*dr*.3)*1024,True)*.62+bil(N2,(x/sc*2.7-t*dr*1.4)*1024,(y/sc*2.7)*1024,True)*.38
                a=min(1.,max(0.,(n-(1-cov))/.30)); a=a*a*(3-2*a)*op
                a*=min(1.,(z-s)/1.6)*min(1.,s/5.)*math.exp(-(s/far)**2)
                sh=.35+.9*max(0.,n-(1-cov))/.45
                O[j,i,0]=O[j,i,0]*(1-a)+a*.105*sh; O[j,i,1]=O[j,i,1]*(1-a)+a*.165*sh; O[j,i,2]=O[j,i,2]*(1-a)+a*.29*sh
@njit(parallel=True,fastmath=True)
def finish(O,B1,beam,vig,gr,exp,fl,out8):
    H,W=vig.shape
    for j in prange(H):
        for i in range(W):
            for c in range(3):
                x=(O[j,i,c]+B1[j,i,c])*exp*vig[j,i]+beam[j,i]*(.55 if c==0 else .8 if c==1 else 1.25)+fl
                if x<0: x=0
                if x>.72: x=.72+.28*(1-math.exp(-(x-.72)/.28))
                y=12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055
                y=y*255+gr[j,i]*(1.0-.5*y)+.5
                out8[j,i,c]=0 if y<0 else 255 if y>255 else int(y)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
VIG=(1-.50*np.clip(np.hypot((xx-W/2)/(W*.80),(yy-H*.5)/(H*.66)),0,1.2)**2.6).astype(np.float32)
GR=[np.random.default_rng(i).normal(0,2.1,(H,W)).astype(np.float32) for i in range(6)]
bx,by=np.meshgrid(np.arange(0,W,4)+2.,np.arange(0,H,4)+2.); BA=np.arctan2(bx-W*1.05,by+260); BRr=np.hypot(bx-W*1.05,by+260)
def beams(t,k):
    a=BA*9; n=(np.sin(a*3.1+t*.23)+np.sin(a*5.3-t*.31+1)+np.sin(a*8.7+t*.19+2))/3; b=np.clip(n-.05,0,1)**1.5*np.exp(-BRr/1050)*.085*k
    return cv2.resize(b.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)
rg=np.random.default_rng(11); DU=rg.random((150,3)); DS=rg.random(150)
def dust(O,t,c,k,redk):
    p,R,fov,_=c; F=fpx(fov); L=np.zeros((H//2,W//2),np.float32); q=DU.copy(); q[:,0]+=.012*tw(t)*(1+DS)+.02*np.sin(t*.5+DS*9); q[:,1]+=.010*tw(t)
    box=np.array([26,26,26.]); q=((q*box-(p@R)*np.array([1,1,1]))%box); x=q[:,0]-13; y=q[:,1]-13; z=q[:,2]+2.2
    for X,Y,Zz,s in zip(x,y,z,DS):
        u=W/2+F*X/Zz; v=H/2-F*Y/Zz
        if not(-60<u<W+60 and -60<v<H+60): continue
        r=max(1.3,30/Zz**1.2*(.5+s)); a=(.10 if r>5 else .22)*(.4+.6*s)*min(1,(Zz-2.2)/2)*min(1,(28-Zz)/4)
        cv2.circle(L,(int(u*8),int(v*8)),int(r*8),0,-1) if False else None
        x0,x1=int(max(0,u/2-r)),int(min(W//2,u/2+r+1)); y0,y1=int(max(0,v/2-r)),int(min(H//2,v/2+r+1))
        if x1>x0 and y1>y0:
            g=np.hypot(np.arange(x0,x1)[None]-u/2,np.arange(y0,y1)[:,None]-v/2); L[y0:y1,x0:x1]+=a*np.clip((r-g)/1.5,0,1)*(.6+.4*g/r)
    L=cv2.resize(L,(W,H),interpolation=cv2.INTER_LINEAR)*k; O[...,0]+=L*(.30+.5*redk); O[...,1]+=L*(.42-.25*redk); O[...,2]+=L*(.62-.4*redk)
def draw_routes(O,Z,t,c):
    A=np.zeros((H,W),np.uint8); G=np.zeros((H//4,W//4),np.float32); heads=[]
    for P_,h,k in routes(t):
        if h<=0 or k<=0: continue
        n=len(P_); m=max(2,int(h*n)); P2=P_[:m]; uv,z=project(P2,c)
        ix=np.clip(uv[:,0],0,W-1).astype(int); iy=np.clip(uv[:,1],0,H-1).astype(int); vis=(z>.3)&(z<Z[iy,ix]+.5)
        for i in range(m-1):
            if vis[i] and vis[i+1] and abs(uv[i]).max()<6000 and abs(uv[i+1]).max()<6000:
                w=int(np.clip(230/z[i],3,11)); pul=.62+.38*math.sin(i*.35-t*9); q=k*(.72+.28*pul)
                a=tuple(int(v*16) for v in uv[i]); b=tuple(int(v*16) for v in uv[i+1]); cv2.line(A,a,b,int(255*q),w,cv2.LINE_AA,4)
        if vis[-1] and h<1: heads.append((uv[-1],z[-1],k))
    if A.any():
        a=A.astype(np.float32)/255; s=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); g=cv2.GaussianBlur(s,(0,0),3)*.9+cv2.GaussianBlur(s,(0,0),10)*1.3; g=cv2.resize(g,(W,H)); q=cv2.GaussianBlur(a,(0,0),.8)
        O[...,0]+=q*1.15+g*.95; O[...,1]=O[...,1]*(1-.6*q)+q*.20+g*.05; O[...,2]=O[...,2]*(1-.6*q)+q*.19+g*.06
    for (u,v),z,k in heads:
        r=int(np.clip(1500/z,28,130)); x0,x1=int(max(0,u-r)),int(min(W,u+r)); y0,y1=int(max(0,v-r)),int(min(H,v+r))
        if x1>x0 and y1>y0:
            g=np.hypot(np.arange(x0,x1)[None]-u,np.arange(y0,y1)[:,None]-v)/r; e=np.exp(-(g*7)**2)*1.6+np.exp(-g*5)*.5*np.clip(1-g,0,1); O[y0:y1,x0:x1]+=(e[...,None]*np.array([1.2,.55,.5])*k).astype(np.float32)
def focus(t,c,Z):
    p=c[0]; D=lambda q: float(-((np.array(q,float)-p)@c[1][:,2]))
    K=[(0,(*CLK,8)),(5.2,(*CLK,6)),(5.8,17.5),(7.0,20),(7.2,60),(9.2,(-101,25,8)),(9.8,26.5),(15.9,26.5),(16.4,(-90,33,2)),(17.8,(-73,42,8)),(18.6,25.8),(21.1,25.5),(21.9,22.4),(22.9,20),(23,40),(24.8,(-103,15.5,5)),(30.5,(-103,15.5,4)),(31.5,100),(33.0,150),(33.1,31),(33.7,33),(33.95,60)]
    for k,(a,b) in {'MX':(34.6,36.3),'CO':(36.7,37.45),'CL':(37.75,39.25),'UY':(39.6,40.25),'PA':(40.6,42.1),'CR':(42.5,46.05)}.items():
        (x,y),v,t0=COL[k]; K+=[(a,(x,y-1,v*KH)),(b,(x,y-1,v*KH))]
    K+=[(46.1,(-84,9,8)),(46.2,(*SORT0,5)),(48.55,(*SORT0,5)),(48.65,(*SCALE0,5)),(52.4,(*SCALE0,5)),(53.6,90),(55.4,112),(60,122)]
    ts=[k[0] for k in K]; v=[D(k[1]) if isinstance(k[1],tuple) else k[1] for k in K]; i=int(np.clip(np.searchsorted(ts,t)-1,0,len(K)-2)); s=sm(ts[i],ts[i+1],t); return 1/((1-s)/max(v[i],1)+s/max(v[i+1],1))
def dof(O,Z,f,mx,fm):
    z=np.minimum(Z,900.); coc=np.clip((1/z-1/f)*f*mx*1.15,-mx,mx*1.8).astype(np.float32); coc=np.where(fm,coc*.38,coc)   # + cerca, - lejos
    hO=cv2.resize(O,(W//2,H//2),interpolation=cv2.INTER_AREA); hc=cv2.resize(coc,(W//2,H//2),interpolation=cv2.INTER_NEAREST)
    bg=np.clip((-hc-.8)/1.2,0,1); s1,s2=max(1,mx*.18),max(1.5,mx*.42)
    def nb_(w,s): 
        a=cv2.GaussianBlur(w,(0,0),s); return cv2.GaussianBlur(hO*w[...,None],(0,0),s)/(a[...,None]+1e-4),a
    b1,_=nb_(bg+1e-3,s1); b2,_=nb_(bg+1e-3,s2); up=lambda q: cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR)
    c=np.clip(-coc,0,None)[...,None]; w1=np.clip((c-.8)/(mx*.35),0,1); w2=np.clip((c-mx*.4)/(mx*.55),0,1)
    R_=O*(1-w1)+up(b1)*w1; R_=R_*(1-w2)+up(b2)*w2
    nr=np.clip((hc-2.0)/2.5,0,1)
    if nr.max()>0:
        s=mx*.62; b,a=nb_(nr,s); a=np.clip(up(a)*1.35,0,1)[...,None]; b=up(b); R_=R_*(1-a)+b*a
    return R_.astype(np.float32)
# ---------------- textos 2D
FN=lambda w,s: ImageFont.truetype(f'/tmp/work/fonts/P-{w}.ttf',s)
NV=(11,31,58,255); RD=(214,40,40,255); WH=(255,255,255,255)
RAW="""0.20 ¿Un|0.24 día|0.42 *entero|=|0.84 de|1.00 *trabajo…|=|1.82 por|2.02 lo|2.14 que|2.26 otro|=|2.46 gana|2.76 en|2.92 *una|3.05 *hora?|=|3.90 No|4.18 es|4.32 *exageración.|=|5.30 Es|5.62 el|=|5.76 *salario|6.24 *mínimo.|=|7.16 Desde|7.24 el|7.40 1.º|7.60 de|7.82 *enero,|=|8.30 *México|8.64 sube|8.96 su|9.12 mínimo|=|9.38 a|9.60 *348|10.80 *pesos|11.06 diarios.|=|12.02 Unos|12.32 *US$17.63.|=|14.88 Por|15.04 el|15.18 *día|15.34 *completo.|=|16.44 En|16.56 *Washington,|16.90 D.|17.16 C.,|=|17.72 el|17.78 mínimo|18.02 es|18.20 de|=|18.28 *US$18.40.|=|20.14 ¡Por|20.40 una|20.64 *sola|20.90 *hora!|=|21.76 Pero|21.94 *espera,|=|22.50 porque|22.64 *México|=|23.06 viene|23.34 *subiendo|23.76 *rápido.|=|24.64 En|24.78 *2018,|=|25.22 el|25.82 mínimo|26.10 era|26.30 de|=|26.42 *88|27.00 *pesos.|=|27.42 Ahora|28.16 será|=|28.56 casi|28.98 el|29.16 *cuádruple.|=|30.02 ¿Y|30.30 le|30.50 *alcanza|=|30.86 para|31.04 ser|31.24 el|=|31.36 *más|31.58 *alto|31.84 de|=|32.00 *Latinoamérica?|=|33.06 *No.|=|33.78 Al|33.96 mes,|34.16 son|34.48 unos|=|34.68 *US$536.|=|36.64 *Colombia|36.92 y|37.14 *Chile|=|37.32 rondan|37.74 los|37.88 *US$557.|=|39.36 *Uruguay|39.86 y|39.98 *Panamá|=|40.36 pasan|40.80 de|40.94 *US$630.|=|42.28 Y|42.44 *Costa|42.68 *Rica|=|43.04 los|43.24 deja|43.48 *atrás|=|43.76 a|43.94 *todos:|=|44.74 *US$853.|=|46.82 Eso|47.06 sí:|=|47.66 ganar|47.96 más|=|48.22 *no|48.54 *siempre|48.90 es|=|49.08 *vivir|49.22 *mejor.|=|50.00 También|50.24 cuenta|=|50.60 lo|50.74 que|50.84 *cuesta|=|51.14 la|51.28 *renta|=|51.64 y|51.70 la|51.80 *comida.|=|52.56 Ahora|52.80 *dime:|=|53.46 ¿en|53.62 qué|53.80 *país|=|54.14 *rinde|54.54 *más|=|54.86 el|55.02 salario|55.34 mínimo?|=|55.66 ¿Y|56.22 en|56.32 *cuál|=|56.52 es|56.72 una|56.88 *burla?|=|57.66 Escribe|57.92 tu|58.12 *país|=|58.40 y|58.68 *cuánto|=|59.12 se|59.24 *gana|59.48 allá."""
GRP=[]
for g in RAW.split('|=|'):
    ws=[]
    for w in g.split('|'): a,b=w.split(' ',1); ws.append((float(a),b.lstrip('*'),b[0]=='*'))
    GRP.append(ws)
GEND=[min(GRP[i+1][0][0]-.02 if i+1<len(GRP) else 59.95, GRP[i][-1][0]+1.9) for i in range(len(GRP))]
_c={}
def subs(im,t):
    for g,e in zip(GRP,GEND):
        if g[0][0]-.03<=t<e: break
    else: return
    k=id(g); n=sum(1 for w in g if t>=w[0]-.03); act=g[n-1][0]; pop=1+.05*max(0,1-(t-act)/.12) if t<act+.12 else 1
    if k not in _c:
        s=92; f=FN('Black',s)
        while True:
            f=FN('Black',s); ws=[f.getlength(w[1]) for w in g]; sp=s*.26; tot=sum(ws)+sp*(len(g)-1)
            if tot<=910: break
            s-=2
        _c[k]=(f,ws,sp,tot,s)
    f,ws,sp,tot,s=_c[k]; x=W/2-tot/2; L=Image.new('RGBA',(W,190),(0,0,0,0)); d=ImageDraw.Draw(L)
    for i in range(n):
        d.text((x,140),g[i][1],font=f,fill=RD if g[i][2] else WH,anchor='ls',stroke_width=11,stroke_fill=NV); x+=ws[i]+sp
    for q in range(1): 
        x=W/2-tot/2
        for i in range(n): d.text((x,140),g[i][1],font=f,fill=RD if g[i][2] else WH,anchor='ls'); x+=ws[i]+sp
    if n<len(g):
        L2=Image.new('RGBA',(W,190),(0,0,0,0)); d2=ImageDraw.Draw(L2)
        for i in range(n,len(g)): d2.text((x,140),g[i][1],font=f,fill=(214,224,240,255),anchor='ls',stroke_width=11,stroke_fill=NV); x+=ws[i]+sp
        L2.putalpha(L2.getchannel('A').point(lambda v:int(v*.42))); L.alpha_composite(L2)
    if pop!=1: L=L.resize((int(W*pop),int(190*pop)),Image.BICUBIC)
    im.alpha_composite(L.crop(((L.width-W)//2,0,(L.width-W)//2+W,L.height)),(0,int(205-(pop-1)*95)))
SMALL=[(9.9,16.1,['Zona general. Frontera norte: 462.91 pesos al día.'],'Fuente: Conasami'),(25.0,30.7,['Sin descontar la inflación'],'Fuente: Conasami'),
 (34.6,48.45,['Salario mínimo mensual aproximado en dólares.','Cambia según la tasa del día y la forma de cálculo.'],'Fuente: comparación regional 2027, El Colombiano')]
def small(im,t):
    for a,b,ls,src in SMALL:
        if a<=t<b:
            k=min(1,(t-a)/.35,(b-t)/.3)
            key=(a,)
            if key not in _c:
                f=FN('SemiBold',31); f2=FN('SemiBold',25); w=max([f.getlength(l) for l in ls]+[f2.getlength(src)])+56; h=len(ls)*43+34+34; L=Image.new('RGBA',(int(w),int(h)),(0,0,0,0)); d=ImageDraw.Draw(L)
                d.rounded_rectangle((0,0,w-1,h-1),18,fill=(11,31,58,190)); d.rectangle((0,18,5,h-18),fill=RD); y=18
                for l in ls: d.text((w/2,y),l,font=f,fill=WH,anchor='ma'); y+=43
                d.text((w/2,y+2),src,font=f2,fill=(172,188,212,255),anchor='ma'); _c[key]=L
            L=_c[key]
            if k<1: L=L.copy(); L.putalpha(L.getchannel('A').point(lambda v:int(v*k)))
            im.alpha_composite(L,((W-L.width)//2,(1560 if a==25.0 else 1478)+int(20*(1-k))))
def env(t):
    """capas de nubes, niebla y luz por momento"""
    cl=0.
    for c in(7.1,46.15,48.6): cl=max(cl,1-abs(t-c)/.42 if abs(t-c)<.42 else 0)
    return cl
LOG=time.time()
def frame(f,src):
    t=f/FPS; o=load(f'{src}/{f:05d}.exr'); C=o['ViewLayer.Combined'][...,:3].astype(np.float32); Z=o['ViewLayer.Depth.Z'].astype(np.float32).copy(); al=Z; c=cam(t); p,R,fov,d=c; F=fpx(fov)
    Z=np.where(Z>500,1e9,Z).astype(np.float32); u=tw(t)
    O=np.empty((H,W,3),np.float32); kind=np.zeros((H,W),np.uint8); WP=np.zeros((H,W,3),np.float32)
    far=max(95.,d*1.75) if t<52.6 else 95+ (max(95.,d*1.42)-95)*sm(52.6,54.5,t); hi=sm(60,150,d)
    pl=[]
    if 8.1<t<23 or 23<=t<31: pl.append((-101,17,5,.55*sm(8.2,9.2,t),8,1.,.10,.12))
    if 17<t<23: pl.append((-73,37,4,.6,8,1.,.12,.14))
    if t<7.1: pl+=[(CLK[0]-9,CLK[1]+3,3,.55,6,1.,.1,.12),(CLK[0]+8,CLK[1]+6,9,.4,7,.45,.7,1.1)]
    if 34<t<46.15:
        for k in ORDER:
            (x,y),v,t0=COL[k]
            if t>t0: pl.append((x,y-3,2.5,(.5 if k!='CR' else .5+.35*sm(43.5,44.8,t)),5 if k!='CR' else 8,1.,.10,.12))
    if 46.15<=t<48.6: pl.append((SORT0[0]+6,SORT0[1]-3,6,.8,6,1.,.1,.12))
    if 48.6<=t<53.4: pl+=[(SCALE0[0]-6,SCALE0[1]-1,2,.7*(1-sm(52.6,53.3,t)),6,1.,.1,.12),(SCALE0[0]+7,SCALE0[1]+3,9,.45,7,.5,.75,1.1)]
    pl=np.array(pl if pl else [(0,0,-999,0,1,0,0,0)],np.float64)
    base(C,Z,al,p,R,F,HG,LT,BD,t,far,(.55+1.2*hi)*(1.6 if 31<t<33.8 else 1),pl,1.35-.5*hi,O,kind,WP)
    for k,((cx,cy),rad,kk) in red(t).items(): sd,x0,y0=SD[k]; country(O,kind,WP,sd,x0,y0,cx,cy,rad,kk,t,F,far*1.25,p)
    # contraluz frio en los bordes de las piezas
    fm=np.zeros((H,W),bool); 
    for k,(x,y,z0),ph,w,pp in flags(t): fm|=(np.abs(WP[...,1]-y)<.2*w)&(WP[...,0]>x-.05)&(WP[...,0]<x+w*1.05)&(WP[...,2]>z0+ph-w*.85)&(WP[...,2]<z0+ph+.05*w)&(kind==2)
    zs=np.full_like(Z,1e9); zs[3:,:-3]=Z[:-3,3:]; rim=((kind==2)&(~fm)&(zs-Z>np.maximum(.5,Z*.03))).astype(np.float32); rim=cv2.GaussianBlur(rim,(0,0),1.3); O+=rim[...,None]*np.array([.42,.55,.75],np.float32)
    draw_routes(O,Z,t,c)
    cl=env(t); low=.80*(1-hi*.5)
    lay=np.array([(1.3,34,.42,.55*low,.0025,75+d),(2.1,52,.36,.42*low,.004,75+d),(24 if d>50 else 9.,60,.55,.0 if t<7.1 or t>9 else 1.0,.004,200),(11,120,.40,.38*hi,.003,400)],np.float64); lay[2,0]=46
    clouds(O,Z,p,R,F,lay,NZ,NZ2,u)
    if cl>0:
        q=cl*cl*(3-2*cl); n=cv2.resize(cv2.warpAffine(NZ,np.float32([[1,0,-t*300%700],[0,1,-(t*900)%700]]),(1024,1024),borderMode=cv2.BORDER_WRAP)[200:840,300:660],(W,H),interpolation=cv2.INTER_CUBIC)
        a=np.clip((n-.75+q*1.15)/.45,0,1)[...,None]; a=a*a*(3-2*a); O=O*(1-a)+a*(np.array([.085,.135,.24],np.float32)*(.45+1.1*n[...,None]))
    if abs(t-22.95)<.5:
        q=(sm(22.5,22.93,t) if t<22.95 else 1-sm(22.95,23.4,t)); O=O*(1-q)+q*np.array([.0052,.0207,.0585],np.float32)
    O=O.astype(np.float32); fo=focus(t,c,Z); mx=(9 if 23<t<31 else 12) if t<53 else 7
    if 31.0<t<33.95: mx=9
    O[(Z<11)&(kind==2)]*=.42
    if t>53.4:
        tx=(Z>52)&(Z<72)&(kind==2)&(yy>380)&(yy<730); v=np.clip((760-yy)/330,0,1)[...,None]*sm(53.0,53.9,t)*.86; keep=O[tx]; O=O*(1-v)+v*np.array([.004,.014,.040],np.float32); O[tx]=keep*1.05; Z=np.where(tx,fo,Z).astype(np.float32); O=O.astype(np.float32)
    O=dof(O,Z,fo,mx,fm)
    s=cv2.resize(O,(W//4,H//4),interpolation=cv2.INTER_AREA); m=1-.9*cv2.resize(fm.astype(np.float32),(W//4,H//4)); rd=np.clip(s[...,0]-2.2*s[...,1]-.22,0,2); lu=np.clip(s.mean(2)-.75,0,2)*.35
    b=s*((rd*1.1+lu)*m)[...,None]; B1=cv2.resize(cv2.GaussianBlur(b,(0,0),4)*.55+cv2.GaussianBlur(b,(0,0),14)*.6+cv2.GaussianBlur(b,(0,0),34)*.45,(W,H),interpolation=cv2.INTER_LINEAR)
    cr=sm(43.3,44.6,t)*(1-sm(45.8,46.1,t)); dust(O,t,c,1.,cr)
    if cr: O[...,0]+=.05*cr*np.clip(yy/H,0,1); O[...,0]*=1+.08*cr
    fl=0.
    for a,_ in FREEZE:
        if 0<=t-a<.35: fl+=.10*math.exp(-(t-a)*20)
    out8=np.empty((H,W,3),np.uint8); finish(O,B1.astype(np.float32),beams(t,1.),VIG,GR[f%6],1.18,fl,out8)
    im=Image.fromarray(out8).convert('RGBA'); small(im,t); subs(im,t); r=np.array(im.convert('RGB'))
    k=min(1,(DUR-1/FPS-t)/.55) if t>DUR-.6 else 1
    if k<1: r=(r*max(0,k)).astype(np.uint8)
    return r
if __name__=='__main__':
    src,dst=sys.argv[1:3]; fr=eval(sys.argv[3]); os.makedirs(dst,exist_ok=True)
    for f in fr:
        t0=time.time(); r=frame(f,src); cv2.imwrite(f'{dst}/{f:05d}.png',r[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); print(f'C {f} {time.time()-t0:.2f}',flush=True)
