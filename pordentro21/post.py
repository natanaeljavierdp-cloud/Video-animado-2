"""Postproducción (fuera del servidor): textos, etiquetas, subtítulos, sepia, resplandor, fundidos.
post.py DIR_FOTOGRAMAS WORDS.json SALIDA.mkv [f0 f1] | post.py ... muestra f=1,2,3 -> PNG"""
import sys,json,os,glob,math,subprocess
import numpy as np, cv2
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); TTF=HERE+'/mont900.ttf'
FR,WJ=sys.argv[1],sys.argv[2]; N=1908
W=json.load(open(WJ)); YEL=(255,214,10); WHI=(255,255,255)
ss=lambda a,b,x:(lambda k:k*k*(3-2*k))(min(1,max(0,(x-a)/(b-a))))
_f={}
def font(s):
    if s not in _f: _f[s]=ImageFont.truetype(TTF,s)
    return _f[s]
_c={}
def tx(s,size,col=WHI,sw=None):
    """imagen RGBA (premultiplicada, float) de un texto con borde negro y sombra suave"""
    k=(s,size,col)
    if k in _c: return _c[k]
    f=font(size); sw=max(4,round(size*.115)) if sw is None else sw; b=f.getbbox(s,stroke_width=sw); asc=round(size*1.06); pad=18; w=b[2]-b[0]+2*pad; h=round(size*1.42)+2*pad
    im=Image.new('RGBA',(w,h),(0,0,0,0)); sh=Image.new('L',(w,h),0); ImageDraw.Draw(sh).text((pad-b[0],pad+asc+6),s,font=f,fill=150,stroke_width=sw,stroke_fill=150,anchor='ls'); sh=sh.filter(ImageFilter.GaussianBlur(7)); im.putalpha(sh)
    t=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(t).text((pad-b[0],pad+asc),s,font=f,fill=col+(255,),stroke_width=sw,stroke_fill=(0,0,0,255),anchor='ls'); im=Image.alpha_composite(im,t)
    a=np.asarray(im).astype(np.float32); a[...,:3]*=a[...,3:]/255; _c[k]=(a,f.getlength(s),pad,sw); return _c[k]
def paste(F,a,cx,cy,sc=1,al=1,rot=0):
    if al<=0 or sc<=.01: return
    h,w=a.shape[:2]; M=cv2.getRotationMatrix2D((w/2-.5,h/2-.5),rot,sc); W2,H2=(int(w*max(sc,1)+40),int(h*max(sc,1)+40)); x0=math.floor(cx-W2/2); y0=math.floor(cy-H2/2); M[0,2]+=cx-x0-w/2; M[1,2]+=cy-y0-h/2
    b=cv2.warpAffine(a,M,(W2,H2),flags=cv2.INTER_AREA if sc<.7 else cv2.INTER_LINEAR)
    X0,Y0,X1,Y1=max(0,x0),max(0,y0),min(1080,x0+W2),min(1920,y0+H2)
    if X1<=X0 or Y1<=Y0: return
    b=b[Y0-y0:Y1-y0,X0-x0:X1-x0]*al; R=F[Y0:Y1,X0:X1]; R*=1-b[...,3:]/255; R+=b[...,:3]
def pop(q,d=.17):
    if q<0: return 0,0
    k=min(1,q/d); return (.62+.38*k+.16*math.sin(k*math.pi)),min(1,k*2.2)
def T(F,s,cx,cy,size,col=WHI,t0=0,t1=99,t=0,rot=0,maxw=960):
    if not t0<=t<t1: return
    while font(size).getlength(s)>maxw: size-=2
    sc,al=pop(t-t0); al*=min(1,(t1-t)/.12); paste(F,tx(s,size,col)[0],cx,cy,sc,al,rot)
# ---------- subtítulos: índices de palabra -> texto exacto del guion
SUB=json.load(open(HERE+'/subs.json'))
def build():
    out=[]
    for i0,i1,s,*ab in SUB:
        ws=[]; toks=s.split(' '); idx=list(range(i0,i1+1)); n=len(toks)
        if len(idx)==n and not ab: tm=[W[i][0] for i in idx]
        else:  # una cifra ocupa varias palabras escritas: se reparte su tiempo por letras
            a,b=ab or (W[i0][0],W[i1][1]); L=[len(x.strip('*¡!¿?.,'))+1 for x in toks]; c=np.cumsum([0]+L)/sum(L); tm=[a+(b-a)*x for x in c[:-1]]
        out.append([tm[0],ab[1] if ab else W[i1][1],[(x.replace('*',''),'*' in x,u) for x,u in zip(toks,tm)]])
    for k,g in enumerate(out):
        nx=out[k+1][0] if k+1<len(out) else 99; g[1]=nx if nx-g[1]<.45 else g[1]+.3
    for g in out:
        if any(x[0]=='isla?' for x in g[2]): g[1]=min(g[1],9.38)  # la bandera de Cuba sube detrás del subtítulo
    return out
CAP=build(); CY=292
def lay(ws,size=92,maxw=880):
    while True:
        f=font(size); sp=f.getlength(' ')*1.05; w=[f.getlength(x[0]) for x in ws]; best=None
        for c in range(1,len(ws)+1):
            l=[(0,c),(c,len(ws))] if c<len(ws) else [(0,c)]; ml=max(sum(w[a:b])+sp*(b-a-1) for a,b in l)
            if len(l)==1 and ml<=maxw: best=(ml,l); break
            if len(l)==2 and (best is None or ml<best[0]): best=(ml,l)
        one=sum(w)+sp*(len(w)-1)
        if one<=maxw: best=(one,[(0,len(ws))])
        if best[0]<=maxw: break
        size-=3
    P=[]; n=len(best[1])
    for r,(a,b) in enumerate(best[1]):
        x=540-(sum(w[a:b])+sp*(b-a-1))/2; y=CY+(r-(n-1)/2)*size*1.12
        for i in range(a,b): P.append((x+w[i]/2,y)); x+=w[i]+sp
    return size,P
def subs(F,t):
    for t0,t1,ws in CAP:
        if t0<=t<t1:
            size,P=lay(ws); al=min(1,(t1-t)/.06)
            for (s,key,u),(x,y) in zip(ws,P):
                sc,a=pop(t-u+.02,.14)
                paste(F,tx(s,size,YEL if key else WHI)[0],x,y,sc,a*al)
            return
# ---------- textos de las escenas
PT={}
for p in glob.glob(FR+'/pts_*.json'):
    for f,d in json.load(open(p)).items():
        if d: PT.setdefault(int(f),{}).update(d)
NM={'CU':('CUBA',),'PR':('PUERTO','RICO'),'RD':('REPÚBLICA','DOMINICANA')}
def name(F,k,x,y,size,al=1,sc=1):
    for i,s in enumerate(NM[k]): paste(F,tx(s,size)[0],x,y+i*size*1.02*sc,sc,al)
def tag(F,s,p,side,t,t0,t1,size=62):
    if not t0<=t<t1: return
    k=ss(t0,t0+.25,t); al=min(1,(t1-t)/.12); x,y=p[0],p[1]; tw=font(size).getlength(s); ex=min(max(x+side*230,60+tw/2),1010-tw/2); ey=y-70
    a=(x,y); m=(x+(ex-x)*.45,ey); L=np.zeros((1920,1080,4),np.float32) if False else None
    for col,wd in (((0,0,0),11),((255,255,255),5)):
        q=[a,(a[0]+(m[0]-a[0])*k,a[1]+(m[1]-a[1])*k)]; cv2.line(F,tuple(int(round(v*8)) for v in q[0]),tuple(int(round(v*8)) for v in q[1]),col,wd,cv2.LINE_AA,3)
    cv2.circle(F,(int(x*8),int(y*8)),int(13*8*k),(0,0,0),-1,cv2.LINE_AA,3); cv2.circle(F,(int(x*8),int(y*8)),int(8*8*k),YEL,-1,cv2.LINE_AA,3)
    sc,b=pop(t-t0-.08); paste(F,tx(s,size,YEL)[0],ex,ey,sc,b*al)
def names1(F,f,t):
    d=PT.get(f,{})
    if t<1.35 or t>=8.40:
        al=1 if t<1.35 else min(1,(t-8.40)/.15)
        for k in NM:
            if 'n_'+k in d: paste(F,tx(' '.join(NM[k]),47)[0],d['n_'+k][0],d['n_'+k][1],1,al)
    else:
        for k,a,b in (('CU',1.35,3.35),('PR',3.35,5.5),('RD',5.5,8.4)):
            if a<=t<b and 'n_'+k in d: sc,al=pop(t-a); name(F,k,540,d['n_'+k][1],78,al,sc)
def over(F,f,t):
    d=PT.get(f,{})
    if t<9.75: names1(F,f,t)
    if 'CORCHO' in d or 'CUERO' in d:
        for s,sd,a in (('CORCHO',1,11.66),('GOMA',-1,12.26),('HILO',1,14.05),('CUERO',-1,14.42)):
            if s in d: tag(F,s,d[s],sd,t,a,16.375)
    T(F,'+300 metros de hilo',540,1470,82,YEL,12.7,14.45,t)
    T(F,'108 puntadas',540,1470,104,YEL,14.62,16.37,t)
    T(F,'1864',540,1440,190,YEL,20.72,22.36,t)
    T(F,'2017',540,1440,190,YEL,34.24,35.2,t)
    if 48.9<=t<53.0:
        k=ss(48.95,49.80,t) if t<49.80 else 1; n=int(round(900*k**1.4)); b=max(0,1-abs(t-51.95)/.18)*.14+max(0,1-abs(t-49.86)/.15)*.14; sc,al=pop(t-48.9); paste(F,tx('+%d'%n,210,YEL)[0],540,1390,sc*(1+b),al*min(1,(53-t)/.12)); T(F,'en Grandes Ligas',540,1530,66,WHI,50.52,53.0,t)
    if 53.84<=t<55.7:
        T(F,'93',540,1370,210,YEL,53.84,55.7,t); T(F,'en el arranque de 2026',540,1512,64,WHI,53.95,55.7,t)
    T(F,'1 Clásico: 2013',540,1490,100,YEL,57.58,60.12,t)
    T(F,'2023',540,1500,190,YEL,60.55,62.28,t)
    if t>=69.33:
        for k in NM:
            if 'n_'+k in d: h_=max(font(42).getlength(s) for s in NM[k])/2+34; name(F,k,min(max(d['n_'+k][0],h_),1080-h_),d['n_'+k][1],42,1)
    if t>=71.46:
        q=t-71.46; b=1+.012*math.sin(q*4)
        for i,(s,sz,c,a) in enumerate((('¿QUIÉN MANDA',104,WHI,71.46),('EN EL BÉISBOL?',104,YEL,71.98))):
            sc,al=pop(t-a); paste(F,tx(s,sz,c)[0],540,1372+i*118,sc*b,al)
def grade(I,f,t):
    F=I.astype(np.float32)
    s=cv2.resize(I,(270,480),interpolation=cv2.INTER_AREA).astype(np.float32); s=np.clip(s-205,0,50)*2.6; g=cv2.GaussianBlur(s,(0,0),4)*.55+cv2.GaussianBlur(s,(0,0),16)*.55; F+=cv2.resize(g,(1080,1920),interpolation=cv2.INTER_LINEAR)*(1-F/255)*(.75)
    if 22.375<=t<27.0:
        k=1-ss(24.95,26.1,t)
        if k>0:
            y=(F@np.array([.30,.59,.11],np.float32))/255; y=np.clip((y-.5)*1.06+.53,0,1); S=np.stack([255*y**.82,235*y**1.0,196*y**1.25],-1).astype(np.float32); r=np.random.RandomState(f); gr=cv2.resize(r.normal(0,8,(960,540)).astype(np.float32),(1080,1920)); S+=gr[...,None]; S*=1+.02*math.sin(f*1.9); S*=VIG
            for j in range(3):
                x=int(r.rand()*1080); 
                if r.rand()<.5: cv2.line(S,(x,0),(x+int(r.normal()*6),1919),(235,220,190),1,cv2.LINE_AA)
            F=F*(1-k)+S*k
    return F
yy,xx=np.mgrid[0:1920,0:1080].astype(np.float32); VIG=(1-.55*np.clip(((xx-540)/760)**2+((yy-960)/1250)**2-.35,0,1))[...,None]
def proc(a):
    f,I=a; t=f/24; F=grade(I,f,t); over(F,f,t); subs(F,t)
    if t>78.85: F*=1-ss(78.85,79.42,t)
    F+=(np.random.RandomState(f).rand(1920,1080,1).astype(np.float32)-.5)*1.2  # tramado contra bandas
    return np.clip(F+.5,0,255).astype(np.uint8)
def frames(f0,f1):
    """lee los tramos renderizados (seg_FFFFF.mkv, empiezan en el fotograma FFFFF)"""
    sg=sorted(glob.glob(FR+'/seg_*.mkv')); nx=f0
    for p in sg:
        a=int(os.path.basename(p)[4:9]); P=subprocess.Popen(['ffmpeg','-v','error','-i',p,'-f','rawvideo','-pix_fmt','rgb24','-vf','scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int','-'],stdout=subprocess.PIPE); f=a
        while True:
            b=P.stdout.read(1080*1920*3)
            if len(b)<1080*1920*3: break
            if f0<=f<f1: assert f==nx,(f,nx); nx+=1; yield f,np.frombuffer(b,np.uint8).reshape(1920,1080,3)
            f+=1
        P.wait()
    assert nx==f1,(nx,f1)
if __name__=='__main__':
    if sys.argv[3]=='muestra':
        for x in sys.argv[4][2:].split(','):
            p=f'{FR}/f{int(x):05d}.png'; p=p if os.path.exists(p) else p[:-3]+'jpg'; I=np.asarray(Image.open(p).convert('RGB').resize((1080,1920),Image.LANCZOS)); Image.fromarray(proc((int(x),I))).save(f'{FR}/m{int(x):05d}.jpg',quality=92)
        sys.exit()
    f0,f1=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,N); cv2.setNumThreads(1)
    E=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p','-c:v','libx264','-preset','superfast','-crf','6',sys.argv[3]],stdin=subprocess.PIPE)
    from collections import deque
    with Pool(4) as pool:
        q=deque()
        for x in frames(f0,f1):
            q.append(pool.apply_async(proc,(x,)))
            if len(q)>=10: E.stdin.write(q.popleft().get().tobytes())
        while q: E.stdin.write(q.popleft().get().tobytes())
    E.stdin.close(); E.wait(); print('LISTO',f0,f1,E.returncode)
