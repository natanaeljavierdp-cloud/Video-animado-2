import sys,json,math,os,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R='/tmp/claude-0/s/393736306516/scratchpad/'; W,H=1080,1920; END=54.25; NF=math.ceil(END*24)
G=(31,163,91); BONE=(247,245,240); RED=(217,59,48); BLK=(14,15,14)
F9=lambda s:ImageFont.truetype(R+'fonts/Poppins900.ttf',s); F8=lambda s:ImageFont.truetype(R+'fonts/Poppins800.ttf',s); F7=lambda s:ImageFont.truetype(R+'fonts/Poppins700.ttf',s); FM=lambda s:ImageFont.truetype(R+'fonts/Mono.ttf',s)
cl=lambda x:max(0.,min(1.,x)); lin=lambda a,b,t:cl((t-a)/(b-a)); ss=lambda a,b,t:(lambda x:x*x*(3-2*x))(lin(a,b,t)); eo=lambda a,b,t:1-(1-lin(a,b,t))**3
def back(a,b,t): x=lin(a,b,t)-1; return 1+2.4*x**3+1.4*x*x
_c={}
def txt(parts,font,sw=10,shadow=True):
    """parts: [(texto,color)] -> RGBA float premultiplicado"""
    k=(tuple(parts),font.path,font.size,sw)
    if k in _c: return _c[k]
    w=sum(font.getlength(p) for p,_ in parts); a,d=font.getmetrics(); pad=sw+26; im=Image.new('RGBA',(int(w)+2*pad,a+d+2*pad),(0,0,0,0))
    if shadow:
        l=Image.new('L',im.size,0); q=ImageDraw.Draw(l); x=pad
        for p,c in parts: q.text((x,pad+6),p,font=font,fill=190,stroke_width=sw,stroke_fill=190); x+=font.getlength(p)
        l=Image.fromarray(cv2.GaussianBlur(np.array(l),(0,0),9)); im.putalpha(l)
    q=ImageDraw.Draw(im); x=pad
    if sw:
        for p,c in parts: q.text((x,pad),p,font=font,fill=(8,9,8,255),stroke_width=sw,stroke_fill=(8,9,8,255)); x+=font.getlength(p)
    x=pad
    for p,c in parts: q.text((x,pad),p,font=font,fill=(*c,255)); x+=font.getlength(p)
    r=np.array(im).astype(np.float32)/255; r[...,:3]*=r[...,3:]; _c[k]=r; return r
def put(fr,r,cx,cy,al=1.,sc=1.,glow=None):
    if al<=0: return
    if abs(sc-1)>.002: r=cv2.resize(r,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR)
    h,w=r.shape[:2]; x=int(round(cx-w/2)); y=int(round(cy-h/2)); x0=max(0,x);y0=max(0,y);x1=min(W,x+w);y1=min(H,y+h)
    if x1<=x0 or y1<=y0: return
    q=r[y0-y:y1-y,x0-x:x1-x]*al; f=fr[y0:y1,x0:x1]; f*=1-q[...,3:]; f+=q[...,:3]
# ---------- logo ----------
def logo(sz):
    S=1024; im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im); d.ellipse((60,100,924,964),fill=(17,17,17,255)); f=F9(640); d.text((492,538),'$',font=f,fill=(255,255,255,255),anchor='mm'); d.ellipse((752,52,972,272),fill=(*G,255))
    im.save(R+'work/logo_dinero_sin_filtro.png'); im=im.resize((sz,sz),Image.LANCZOS); r=np.array(im).astype(np.float32)/255; r[...,:3]*=r[...,3:]; return r
LG=logo(104); LGB=logo(486)
# halo claro muy leve para que el circulo negro se lea en fondos oscuros
h=np.zeros((150,150,4),np.float32); l=np.zeros((150,150),np.uint8); cv2.circle(l,(73,79),46,255,-1,cv2.LINE_AA); g=cv2.GaussianBlur(l,(0,0),7).astype(np.float32)/255*.55; h[...,3]=g*.5; h[...,:3]=(g*.5)[...,None]*np.array(BONE)/255
f=h[23:127,23:127]; q=LG; f*=1-q[...,3:]; f+=q; LG=h
# ---------- subtitulos ----------
WD=json.load(open(R+'work/words.json'))

# (primera palabra, "TEXTO", palabras clave verdes, rojas). Lo que no aparece aqui lo dice el texto grande.
S=[(1,'TUS AHORROS','AHORROS',''),(3,'A LA EMPRESA','',''),(6,'MÁS ADMIRADA','ADMIRADA',''),(8,'DEL PAÍS?','',''),(10,'MILES LO HICIERON...','MILES',''),(13,'Y SE QUEDARON','',''),(16,'SIN NADA.','','SIN NADA.'),
(18,'SE LLAMABA','',''),(21,'UNA REVISTA FAMOSA','',''),(24,'LA NOMBRÓ','',''),(26,'LA MÁS INNOVADORA','INNOVADORA',''),(29,'DE ESTADOS UNIDOS','',''),(35,'SU ACCIÓN LLEGÓ A','ACCIÓN',''),
(41,'PERO ALGUIEN HIZO','',''),(44,'UNA PREGUNTA','PREGUNTA',''),(46,'MUY SENCILLA:','',''),(53,'Y NADIE PODÍA','NADIE',''),(56,'EXPLICARLO CLARO.','',''),
(58,'AHÍ ESTABA','',''),(60,'LA PISTA.','PISTA.',''),(62,'ENRON ANOTABA','',''),(64,'COMO GANANCIA','GANANCIA',''),(66,'DINERO QUE TODAVÍA','DINERO',''),(69,'NO HABÍA RECIBIDO,','',''),(72,'Y ESCONDÍA','','ESCONDÍA'),(74,'SUS DEUDAS','',''),(76,'EN OTRAS COMPAÑÍAS.','',''),
(81,'SALIÓ LA VERDAD.','VERDAD.',''),(84,'LA ACCIÓN CAYÓ','','CAYÓ'),
(94,'MILES DE EMPLEADOS','EMPLEADOS',''),(97,'PERDIERON EL TRABAJO,','TRABAJO,',''),(100,'Y MUCHOS TAMBIÉN','',''),(103,'SU RETIRO,','RETIRO,',''),(105,'PORQUE LO TENÍAN','',''),(108,'CASI TODO','TODO',''),(110,'EN ACCIONES','ACCIONES',''),(112,'DE LA MISMA','',''),(115,'EMPRESA.','EMPRESA.',''),
(116,'NO PUEDES CONTROLAR','CONTROLAR',''),(119,'LO QUE HACE','',''),(122,'UNA COMPAÑÍA.','',''),(124,'PERO SÍ PUEDES','SÍ PUEDES',''),(130,'NO PONGAS TU FUTURO','FUTURO',''),(134,'EN UN SOLO LUGAR,','SOLO LUGAR,',''),(138,'Y SI ALGO','',''),(141,'SE CAE,','',''),(143,'TÚ SIGUES','TÚ SIGUES',''),(145,'DE PIE.','DE PIE.',''),(147,'¿TÚ TIENES','',''),(154,'O YA LO','',''),(157,'REPARTISTE?','REPARTISTE?','')]
FS=F9(92); SP=FS.getlength(' ')*1.3; SY=262
GR=[]
for k,(i,tx,gk,rk) in enumerate(S):
    ws=tx.split(' '); nx=S[k+1][0] if k+1<len(S) else len(WD); j=i+len(ws)-1; e=WD[j][1]
    t1=min(WD[j+1][0]-.03 if j+1<len(WD) else e+.5, e+.45); f=FS; tw=sum(f.getlength(q) for q in ws)+SP*(len(ws)-1)
    if tw>W-120: f=F9(int(92*(W-120)/tw))
    sp=f.getlength(' ')*1.3; tw=sum(f.getlength(q) for q in ws)+sp*(len(ws)-1); x=(W-tw)/2; L=[]
    for m,q in enumerate(ws):
        c=G if q in gk.split() else RED if q in rk.split() else BONE
        if c==G: c=(38,196,110)
        if c==RED: c=(232,64,52)
        L.append((WD[i+m][0]-.03,q,x+f.getlength(q)/2,c)); x+=f.getlength(q)+sp
    GR.append((L[0][0],t1,f,L))
def subs(fr,t):
    for a,b,f,L in GR:
        if a<=t<b:
            for ta,q,x,c in L:
                if t>=ta: u=back(ta,ta+.14,t); put(fr,txt([(q,c)],f,11),x,SY+10*(1-min(1,u)),cl((t-ta)/.05+.3),.82+.18*u)
# ---------- textos grandes ----------
LGR=(38,196,110)
def big(fr,t,a,b,lines,y,size=130,step=None,font=F9,sw=14,delay=.10):
    if not a<=t<b: return
    out=1-lin(b-.14,b,t); step=step or size*1.08
    for k,p in enumerate(lines):
        w_=sum(font(size).getlength(q) for q,_ in p); s_=min(size,int(size*(W-90)/w_)); ta=a+k*delay
        if t<ta: continue
        u=back(ta,ta+.26,t); put(fr,txt(p,font(s_),sw),W/2,y+k*step,min(cl((t-ta)/.08),out),(1.14-.14*min(1.15,u))*(1+.018*(t-ta)))
def label(fr,t,a,b,head,body,col,y=1530):
    if not a<=t<b: return
    k=('lb',head)
    if k not in _c:
        f1,f2=F9(46),F7(44); w_=int(max(f1.getlength(head)+60,f2.getlength(body))+110); im=Image.new('RGBA',(w_*2,190*2),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((0,0,w_*2-1,379),44,fill=(14,15,14,226)); d.rounded_rectangle((0,0,30,379),14,fill=(*col,255)); d.rectangle((15,0,30,379),fill=(*col,255)); f1,f2=F9(92),F7(88); d.text((90,44),head,font=f1,fill=(*(LGR if col==G else (236,72,60)),255)); d.text((90,198),body,font=f2,fill=(*BONE,255)); im=im.resize((w_,190),Image.LANCZOS); r=np.array(im).astype(np.float32)/255; r[...,:3]*=r[...,3:]; _c[k]=r
    r=_c[k]; u=eo(a,a+.32,t); o=1-lin(b-.16,b,t); put(fr,r,W/2-(1-u)*340+4*math.sin((t-a)*1.5),y,u*o)
def counter(fr,t):
    if 12.62<=t<14.35:
        v=int(round(90*ss(12.62,13.45,t))); u=back(12.62,12.9,t); pop=1+.10*math.exp(-max(0,t-13.45)*7)*(t>=13.45)
        put(fr,txt([('US$',BONE),(str(v),LGR)],FM(176),14),W/2,418,cl((t-12.62)/.1)*(1-lin(14.2,14.35,t)),(.8+.2*u)*pop)
    if 30.15<=t<33.2:
        R2=(232,64,52)
        if t<32.02: v=max(1,int(round(90-89*ss(30.55,32.0,t)))); put(fr,txt([('US$',BONE),(str(v),R2)],FM(176),14),W/2+5*math.sin(t*60)*(t>30.7),418,lin(30.15,30.3,t),1)
        else: u=back(32.02,32.28,t); put(fr,txt([('menos de ',BONE)],F9(92),13),W/2,330,cl((t-32.02)/.08)*(1-lin(33.05,33.2,t)),.8+.2*u); put(fr,txt([('US$1',R2)],FM(196),15),W/2,478,cl((t-32.02)/.08)*(1-lin(33.05,33.2,t)),1.3-.3*u)
def texts(fr,t):
    big(fr,t,.0,1.75,[[('¿CONFIARÍAS?',BONE)]],440,134) if t>.0 or 1 else 0
    big(fr,t,6.56,7.95,[[('ENRON',BONE)]],1500,210)
    big(fr,t,10.70,12.1,[[('6 AÑOS',LGR)],[('SEGUIDOS',BONE)]],1395,146)
    big(fr,t,16.95,18.38,[[('¿CÓMO GANAN',BONE)],[('DINERO?',LGR)]],330,122)
    label(fr,t,23.02,25.42,'PISTA 1','dinero que no había llegado',G); label(fr,t,25.86,28.16,'PISTA 2','deudas escondidas',RED)
    big(fr,t,43.0,44.38,[[('REPARTE',LGR)],[('TUS AHORROS',BONE)]],310,130)
    big(fr,t,49.0,51.5,[[('¿Todo en un',BONE)],[('solo sitio?',LGR)]],404,118)
    counter(fr,t)
# ---------- adornos ----------
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); dd=np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy)); EDGE=(np.exp(-dd/26)*.55+np.exp(-dd/95)*.20)[...,None]; EDGE=EDGE.astype(np.float32)
def edge(fr,t):
    rd=ss(25.9,26.6,t)*(1-ss(33.0,33.5,t)); c=np.array(G,np.float32)*(1-rd)+np.array(RED,np.float32)*rd; k=(.42+.08*math.sin(t*2.1))*(1+.6*math.exp(-abs(t-28.25)*6)); fr+=EDGE*(c/255*k)*(1-fr)
def bar(fr,t):
    x0,x1,y=54,W-54,60; q=fr[y-3:y+4,x0:x1]; q*=.45; q+=.08; n=int((x1-x0)*min(1,t/END)); fr[y-3:y+4,x0:x0+n]=np.array(LGR,np.float32)/255; cv2.circle(fr,(x0+n,y),8,tuple(c/255 for c in LGR),-1,cv2.LINE_AA)
WIPE=[14.35,20.35,33.2,48.5]; FLASH=[(6.25,1.),(12.1,.7),(39.75,1.6),(28.24,.9)]; PUNCH=[1.62,3.45,8.15,10.35,13.3,16.95,18.35,22.2,26.95,31.95,35.4,37.35,42.3,45.0,46.5,50.3]
def trans(fr,t):
    for a,k in FLASH:
        d=t-a
        if -.09<d<.30: m=(math.exp(-d*13) if d>=0 else (1+d/.09)**2*.8)*k*.55; fr+=(1-fr)*min(.96,m)*np.array([.97,.96,.92] if a!=28.24 else [.95,.35,.28],np.float32)
    for a in WIPE:
        d=(t-a)/.24
        if -1<d<1:
            c=(d*.5+.5)*(W*3.4+700)-W*1.2-350-(yy[:,:1]-H/2)*.35; hw=W*.98; al=np.clip((hw-np.abs(xx-c))/6,0,1)[...,None]; fr*=1-al; fr+=al*np.array(BLK,np.float32)/255
            for sg in(-1,1): e=np.exp(-((xx-c-sg*hw)/9)**2)[...,None]+.35*np.exp(-np.abs(xx-c-sg*hw)/50)[...,None]; fr+=e*np.array(LGR,np.float32)/255*.9
def zoom(fr,t):
    z=1.
    for a in PUNCH+[x for x,_ in FLASH]:
        if 0<=t-a<.3: z=max(z,1+.045*math.exp(-(t-a)*13))
    if z<1.002: return fr
    M=cv2.getRotationMatrix2D((W/2,H/2),0,z); return cv2.warpAffine(fr,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
COIN={int(k):v for k,v in json.load(open(R+'work/coin.json')).items()} if os.path.exists(R+'work/coin.json') else {}
def final(fr,f,t):
    a,b=52.95,53.55
    if t<a: return
    k=ss(a,b,t); c=COIN.get(f) or COIN[max(COIN)]; cx=c[0]*(1-k)+540*k; cy=c[1]*(1-k)+760*k; r=c[2]*(1-k)+205*k
    fr*=1-lin(a,a+.35,t)*.96; g=np.sqrt((xx-cx)**2+(yy-cy)**2); al=np.clip(r-g+.5,0,1)[...,None]*k; fr*=1-al; fr+=al*17/255
    ri=np.exp(-((g-r)/4.2)**2)+.33*np.exp(-np.abs(g-r)/26); fr+=ri[...,None]*np.array(LGR,np.float32)/255*(1-fr)
    if k>.35: q=lin(.35,1,k); put(fr,LGB,cx,cy+2,q,r/205)
    if t>53.86: # abre a blanco hueso para enlazar con el cierre
        u=lin(53.86,54.2,t)**1.6; rr=u*1500; al=np.clip((rr-g)/3,0,1)[...,None]; fr*=1-al; fr+=al*np.array([.957,.953,.937],np.float32)
def frame(f):
    t=f/24; im=cv2.imread(R+'fr/%05d.png'%f); 
    if im is None: im=np.zeros((H,W,3),np.uint8)
    fr=im[...,::-1].astype(np.float32)/255; fr=zoom(fr,t).copy(); final(fr,f,t); edge(fr,t) if t<53.0 else None; trans(fr,t)
    if t<53.0: texts(fr,t); subs(fr,t)
    put(fr,LG,54+52,H-150,1-lin(52.8,53.1,t)); 
    if t<53.86: bar(fr,t)
    rng=np.random.default_rng(f); fr+=(rng.random((H,W,1),dtype=np.float32)-.5)/255
    return (np.clip(fr,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='s':
        for a in sys.argv[2:]: f=round(float(a)*24); Image.fromarray(frame(f)).save(R+'work/k_%06.2f.png'%float(a))
    else:
        a,b=int(sys.argv[1]),min(NF,int(sys.argv[2])); o=sys.argv[3]
        p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','ffv1','-pix_fmt','bgr0','-level','3','-slices','4',o],stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f).tobytes())
        p.stdin.close(); sys.exit(p.wait())
