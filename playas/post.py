"""Postproducción: congelados, desenfoque de velocidad, pantallas lado a lado, textos y subtítulos.
post.py FOTOGRAMAS WORDS.json SALIDA.mkv [f0 f1] | post.py FOTOGRAMAS WORDS.json DIR muestra f,f,f"""
import sys,json,os,math,subprocess
import numpy as np, cv2
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter
cv2.setNumThreads(1)
HERE=os.path.dirname(os.path.abspath(__file__)); TTF=HERE+'/mont900.ttf'; FR,WJ=sys.argv[1:3]; N=1548
W=[[a,b,c] for a,b,c in json.load(open(WJ))]; YEL=(255,214,10); WHI=(255,255,255)
ss=lambda a,b,x:(lambda k:k*k*(3-2*k))(min(1,max(0,(x-a)/(b-a))))
_f={}
def font(s):
    if s not in _f: _f[s]=ImageFont.truetype(TTF,s)
    return _f[s]
_c={}
def tx(s,size,col=WHI,sw=None):
    """RGBA premultiplicada de un texto con borde negro y sombra"""
    k=(s,size,col,sw)
    if k in _c: return _c[k]
    f=font(size); sw=max(3,round(size*.115)) if sw is None else sw; b=f.getbbox(s,stroke_width=sw,anchor='ls'); pad=20; w=b[2]-b[0]+2*pad; asc=round(size*1.12); h=round(size*1.5)+2*pad
    im=Image.new('RGBA',(w,h),(0,0,0,0)); sh=Image.new('L',(w,h),0); ImageDraw.Draw(sh).text((pad-b[0],pad+asc+5),s,font=f,fill=150,stroke_width=sw,stroke_fill=150,anchor='ls'); im.putalpha(sh.filter(ImageFilter.GaussianBlur(7)))
    t=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(t).text((pad-b[0],pad+asc),s,font=f,fill=col+(255,),stroke_width=sw,stroke_fill=(0,0,0,255),anchor='ls'); im=Image.alpha_composite(im,t)
    a=np.asarray(im).astype(np.float32); a[...,:3]*=a[...,3:]/255; _c[k]=a; return a
def paste(F,a,cx,cy,sc=1,al=1,rot=0):
    if al<=0 or sc<=.01: return
    h,w=a.shape[:2]; M=cv2.getRotationMatrix2D((w/2-.5,h/2-.5),rot,sc); W2,H2=int(w*max(sc,1)+40),int(h*max(sc,1)+40); x0=math.floor(cx-W2/2); y0=math.floor(cy-H2/2); M[0,2]+=cx-x0-w/2; M[1,2]+=cy-y0-h/2
    b=cv2.warpAffine(a,M,(W2,H2),flags=cv2.INTER_AREA if sc<.7 else cv2.INTER_LINEAR); X0,Y0,X1,Y1=max(0,x0),max(0,y0),min(1080,x0+W2),min(1920,y0+H2)
    if X1<=X0 or Y1<=Y0: return
    b=b[Y0-y0:Y1-y0,X0-x0:X1-x0]*al; R=F[Y0:Y1,X0:X1]; R*=1-b[...,3:]/255; R+=b[...,:3]
def pop(q,d=.17):
    if q<0: return 0,0
    k=min(1,q/d); return .62+.38*k+.16*math.sin(k*math.pi),min(1,k*2.2)
def build():
    out=[]
    for i0,i1,s,*ab in json.load(open(HERE+'/subs.json')):
        tk=s.split(' '); n=len(tk)
        if not ab: assert n==i1-i0+1,s; tm=[W[i][1] for i in range(i0,i1+1)]; e=W[i1][2]
        else: L=[len(x)+1 for x in tk]; c=np.cumsum([0]+L)/sum(L); tm=[ab[0]+(ab[1]-ab[0])*x for x in c[:-1]]; e=ab[1]
        out.append([tm[0],e,[(x.replace('*',''),'*' in x,u) for x,u in zip(tk,tm)]])
    for k,g in enumerate(out): nx=out[k+1][0] if k+1<len(out) else 64.1; g[1]=nx if nx-g[1]<.5 else g[1]+.3
    return out
CAP=build(); CY=300
def lay(ws,size=98,maxw=900):
    while True:
        f=font(size); sp=f.getlength(' ')*1.05; w=[f.getlength(x[0]) for x in ws]; best=None; one=sum(w)+sp*(len(w)-1)
        if one<=maxw: best=(one,[(0,len(ws))])
        else:
            for c in range(1,len(ws)):
                l=[(0,c),(c,len(ws))]; ml=max(sum(w[a:b])+sp*(b-a-1) for a,b in l)
                if best is None or ml<best[0]: best=(ml,l)
        if best and best[0]<=maxw: break
        size-=3
    P=[]; n=len(best[1])
    for r,(a,b) in enumerate(best[1]):
        x=540-(sum(w[a:b])+sp*(b-a-1))/2; y=CY+(r-(n-1)/2)*size*1.14
        for i in range(a,b): P.append((x+w[i]/2,y)); x+=w[i]+sp
    return size,P
def subs(F,t):
    for t0,t1,ws in CAP:
        if t0-.02<=t<t1-.02:
            size,P=lay(ws); al=min(1,(t1-t)/.06)
            for (s,key,u),(x,y) in zip(ws,P): sc,a=pop(t-u+.03,.13); paste(F,tx(s,size,YEL if key else WHI),x,y,sc,a*al)
            return
# ---------- imagen
def rd(f): i=cv2.imread(f'{FR}/f{f:05d}.png'); assert i is not None,f; return i[...,::-1].astype(np.float32)
def rp(c,f): i=cv2.imread(f'{FR}/{c}/f{f:05d}.png'); assert i is not None,(c,f); return i[...,::-1].astype(np.float32)
def zoom(F,s,cx=540,cy=960,rot=0): M=cv2.getRotationMatrix2D((cx,cy),rot,s); return cv2.warpAffine(F,M,(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
def zblur(F,a,cx=540,cy=880):
    """desenfoque radial de velocidad"""
    if a<.003: return F
    n=max(4,min(20,int(a*140))); O=np.zeros_like(F)
    for i in range(n): O+=zoom(F,1+a*i/(n-1),cx,cy)
    return F+(O/n-F)*RAD
yy,xx=np.mgrid[0:1920,0:1080].astype(np.float32); RAD=np.clip((np.hypot(xx-540,(yy-880)*.8)-330)/420,0,1)[...,None]
def hblur(F,n):
    n=int(n)
    return F if n<3 else cv2.blur(F,(n,1),borderType=cv2.BORDER_REFLECT_101)
NOM={'PCU':('VARADERO',),'PPR':('FLAMENCO',),'PRD':('PLAYA','RINCÓN')}; COL=('PCU','PPR','PRD')
def tres(f,t,f0,ent,f0_bg):
    """tres playas del mismo tamaño; ent: segundos de entrada de cada una"""
    F=rd(f0_bg).copy()
    for i,c in enumerate(COL):
        k=ss(ent[i],ent[i]+.24,t)
        if k<=0: continue
        dy=int(round((1-k)*1920*(1,-1,1)[i])); I=rp(c,f0); a=max(0,dy); b=min(1920,1920+dy); F[a:b,360*i:360*(i+1)]=I[a-dy:b-dy]
        for x in ((357,363),(717,723)):
            if x[0]-6<360*(i+1) and x[1]+6>360*i: F[a:b,max(x[0],360*i):min(x[1],360*(i+1))]=255
    for i,c in enumerate(COL):
        sc,al=pop(t-ent[i]-.16); n=len(NOM[c])
        for j,s in enumerate(NOM[c]): paste(F,tx(s,52),180+360*i,(1045 if n==1 else 1015)+j*58,sc,al)
    return F
CUT=[.75,1.5,2.4583,3.9167,5.875]
def img(f,t):
    if 193<=f<235: return tres(f,t,1390+min(157,(f-193)+70),(8.03,8.11,8.19),192)
    if f>=1390: return tres(f,t,f,(57.90,57.98,58.06),1389)
    if 848<=f<860: q=(f-848)/12; F=zoom(rd(848),1.035+.05*(1-(1-q)**3),540,1000); y=F@np.array([.3,.59,.11],np.float32); F=y[...,None]*.35+F*.65; F=(F-118)*1.14+122; return F+(255-F)*max(0,.75-q*3)
    F=rd(f)
    if 1268<=f<1277: q=(f-1268)/9; F=zoom(F,1+.05*ss(0,.5,q),540,900); F=F+(255-F)*max(0,.6-q*2.6)
    elif 1277<=f<1290: F=zoom(F,1+.05*(1-(f-1277)/13),540,900)
    return F
def vel(t):
    if t<2.46: return .05
    if 20.25<t<21.45: return .20*math.sin(math.pi*ss(20.25,21.45,t))
    if 14.0<t<15.6: return .05*ss(14.0,14.6,t)
    if 45.9<t<48.6: return .022
    if 34.0<t<34.5: return .03
    return 0
def counter(F,t):
    if 16.35<=t<18.84:
        k=ss(16.35,17.30,t); n=int(round(22*k)); sc,al=pop(t-16.35); b=.16*max(0,1-abs(t-17.36)/.12); al*=min(1,(18.84-t)/.1); w1=font(250).getlength('22'); w2=font(120).getlength('km'); x=540-(w1+30+w2)/2; paste(F,tx(str(n),250,YEL),x+w1/2,1290,sc+b,al); paste(F,tx('km',120),x+w1+30+w2/2,1338,sc,al)
_fl={}
def bandera(c,h=62):
    if c not in _fl:
        i=Image.open(f'{HERE}/flags/{c}.png').convert('RGB'); w=round(h*1.5); i=i.resize((w*4,h*4)).resize((w,h),Image.LANCZOS); _fl[c]=np.asarray(i).astype(np.float32)
    return _fl[c]
def rr(w,h,r,col,bd=0,bc=(255,255,255)):
    S=3; i=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); ImageDraw.Draw(i).rounded_rectangle((1,1,w*S-2,h*S-2),r*S,fill=col,outline=bc+(255,),width=bd*S); a=np.asarray(i.resize((w,h),Image.LANCZOS)).astype(np.float32); a=a.copy(); a[...,:3]*=a[...,3:]/255; return a
def encuesta(F,t):
    if t<59.55: return
    sc,al=pop(t-59.55); paste(F,tx('ENCUESTA',54,YEL),540,1158,sc,al)
    for i,(s,c,a,h) in enumerate((('VARADERO','CU',59.70,61.07),('FLAMENCO','PR',59.82,62.07),('PLAYA RINCÓN','RD',59.94,62.97))):
        sc,al=pop(t-a)
        if al<=0: continue
        on=ss(h-.04,h+.06,t)*(1-ss(h+.72,h+.88,t) if i<2 else 1-ss(63.72,63.85,t)); B=rr(760,92,46,(12,30,66,232) if on<.5 else (255,196,0,255),5); y0=46-31
        B[y0:y0+62,34:34+93,:3]=bandera(c); B[y0:y0+62,34:34+93,3]=255
        paste(F,B,540,1236+i*106,sc*(1+.05*on),al); paste(F,tx(s,50),595,1236+i*106-3,sc*(1+.05*on),al)
def grade(F):
    F=np.clip(F,0,255); s=cv2.resize(F,(270,480),interpolation=cv2.INTER_AREA); s=np.clip(s-212,0,50)*2.2; g=cv2.GaussianBlur(s,(0,0),4)*.5+cv2.GaussianBlur(s,(0,0),16)*.5; F=F+cv2.resize(g,(1080,1920),interpolation=cv2.INTER_LINEAR)*(1-F/255)*.5
    y=(F@np.array([.3,.59,.11],np.float32))[...,None]; F=y+(F-y)*1.20; return (F-112)*1.09+122
CI=None
def proc(f):
    global CI
    t=f/24; F=img(f,t); 
    F=grade(F)
    F=zblur(F,vel(t))
    for c in CUT:
        d=abs(t-c+.02)
        if d<.10: F=hblur(F,150*(1-d/.10))
    counter(F,t); 
    if f>=1390: encuesta(F,t)
    subs(F,t)
    if f>=N-8:
        if CI is None: CI=cv2.imread(HERE+'/../_cierre0.png') if os.path.exists(HERE+'/../_cierre0.png') else cv2.imread(os.environ['CIERRE0']); CI=CI[...,::-1].astype(np.float32)
        k=ss(N-9,N,f); F=zoom(F,1+.25*k*k)*(1-k)+CI*k
    return np.clip(F+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    o=sys.argv[3]
    if len(sys.argv)>4 and sys.argv[4]=='muestra':
        os.makedirs(o,exist_ok=True)
        with Pool(4) as p:
            fs=[int(x) for x in sys.argv[5].split(',')]
            for f,i in zip(fs,p.imap(proc,fs)): cv2.imwrite(f'{o}/m{f:05d}.png',i[...,::-1])
    else:
        a,b=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,N)
        e=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','8','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',o],stdin=subprocess.PIPE)
        with Pool(int(os.environ.get('NP',os.cpu_count()))) as p:
            for i in p.imap(proc,range(a,b),chunksize=2): e.stdin.write(i.tobytes())
        e.stdin.close(); e.wait(); print('POST_OK',a,b)
