"""Subtitulos, nombres de paises, titulo y pregunta final"""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from math import *
import sys,os; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import guion as G
FD='/tmp/w/fonts/'; F=np.float32
NOM=dict(do=['REPÚBLICA','DOMINICANA'],pr=['PUERTO RICO'],cl=['CHILE'],pe=['PERÚ'],co=['COLOMBIA'],ve=['VENEZUELA'],ar=['ARGENTINA'],uy=['URUGUAY'],mx=['MÉXICO'],gt=['GUATEMALA'],sv=['EL SALVADOR'],hn=['HONDURAS'],cr=['COSTA RICA'],ni=['NICARAGUA'],cu=['CUBA'],pa=['PANAMÁ'])
# '|' separa bloques; *amarillo*; {..} = palabras que no se subtitulan (van en grande)
GUION="""¿Quién se queda|en el *Olimpo*|y quién va recogiendo|sus *maletas?*|*Ustedes* votaron.|Y esto no fue|una *pelea...*|{¡esto fue una pela!}
De un lado,|el *mangú*|con los|*tres golpes.*|Del otro,|el *mofongo.*|Y alguien se quedó|sin *cena.*
Con el|{ochenta y ocho por ciento}|de los *votos,*|se *queda*|en el *Olimpo...*|{¡República Dominicana!}|¡Súbanle|a la *tambora,*|que hoy|no *duerme* nadie!
¿Y *Puerto Rico?*|Puerto Rico,|qué *isla*|más *bella.*|Qué *playas.*|Qué *música.*|Qué *mofongo.*|Pero esto es|la *Guerra*|del *Orgullo,*|mi *hermano...*|{y perdieron.}
Se van con|la *cabeza en alto,*|sí.|Pero *se van.*|Y el *mofongo,*|que lo pidan|para *llevar.*
*Boricuas,*|no me miren|a mí.|Reclámenle|al *primo*|que vio el *video*|y *no votó.*
Pero no|se me *sienten,*|que ahora viene|otro *pleito.*
Con *arpa,*|*joropo*|y una *arepa*|que no cree|en *nadie:*|{¡Venezuela!}
Con *mariachi,*|*tacos*|y un *picante*|que hace *llorar*|a cualquiera:|{¡México!}
Las *votaciones*|{cierran el lunes a las doce del mediodía, hora del Este.}|Y esperemos|que *ninguno*|de los dos|salga diciendo|que hubo *fraude.*
Escribe *tu país*|en los|*comentarios.*|Y *ojo:*|puedes comentar|*cincuenta veces,*|pero vale|un *solo voto.*
Entonces dime:|¿*quién* se queda|y *quién* se va|*llorando,*|{Venezuela o México?}"""
def _subs():
    o=[]; i=0; am=False
    for b in GUION.replace('\n','|').split('|'):
        hid=b.startswith('{'); b=b.strip('{}'); ws=[]
        for w in b.split():
            if w.startswith('*') or w.startswith('¿*'): am=True; w=w.replace('*','',1)
            e=am
            if w.endswith('*'): w=w[:-1]; am=False
            ws.append((w,e))
        n=len(ws); a=G.W[i][1]; o.append([ws,a,G.W[i+n-1][2],hid]); i+=n
    assert i==len(G.W),(i,len(G.W))
    for k in range(len(o)-1): o[k][2]=min(max(o[k][2],o[k+1][1]) if o[k+1][1]-o[k][2]<.45 else o[k][2]+.25,o[k+1][1])
    return o
SUB=_subs()
@lru_cache(64)
def fnt(n,s): return ImageFont.truetype(FD+n+'.ttf',s)
def premul(im): a=np.asarray(im).astype(F)/255; a[...,:3]*=a[...,3:]; return a
@lru_cache(300)
def subt(k):
    ws=SUB[k][0]; s=98; 
    while True:
        f=fnt('montserrat',s); tx=[w.upper() for w,_ in ws]; sp=f.getlength(' ')*1.05; L=[f.getlength(x) for x in tx]; w=sum(L)+sp*(len(L)-1)
        if w<=900 or s<60: break
        s-=3
    H=int(s*1.75); im=Image.new('RGBA',(int(w)+80,H)); sh=Image.new('L',im.size); d=ImageDraw.Draw(im); ds=ImageDraw.Draw(sh); x=40; y=int(H*.76); st=max(int(s*.125),9)
    for x_,(tw,(_,y_)),l in zip(range(9),zip(tx,ws),L): ds.text((x+3,y+7),tw,font=f,anchor='ls',fill=210,stroke_width=st); d.text((x,y),tw,font=f,anchor='ls',fill=(255,214,10) if y_ else (255,255,255),stroke_width=st,stroke_fill=(0,0,0)); x+=l+sp
    b=Image.new('RGBA',im.size,(0,0,0,0)); b.putalpha(sh.filter(ImageFilter.GaussianBlur(6))); b.alpha_composite(im); return premul(b)
def oro(lines,font,size,gap=1.0,c=('#fff6cf','#f7c23a','#a8640c'),stroke=8,bord=(38,16,2),extr=9,track=0,rim=None):
    """letras doradas con volumen"""
    S=1; f=fnt(font,size); w=int(max(f.getlength(l) for l in lines))+120; lh=int(size*1.16*gap); h=lh*len(lines)+int(size*.75); m=Image.new('L',(w,h)); ms=Image.new('L',(w,h)); dm=ImageDraw.Draw(m); dms=ImageDraw.Draw(ms)
    for i,l in enumerate(lines): y=int(size*1.18)+i*lh; dm.text((w/2,y),l,font=f,anchor='ms',fill=255); dms.text((w/2,y),l,font=f,anchor='ms',fill=255,stroke_width=stroke)
    a=np.asarray(m).astype(F)/255; b=np.asarray(ms).astype(F)/255; yy=np.zeros(h,F)
    for i in range(len(lines)): y=int(size*1.18)+i*lh; q=np.arange(h); k=(q>y-size*1.1)&(q<=y+size*.3); yy[k]=np.clip((q[k]-(y-size*.80))/(size*.80),0,1)
    H=lambda h_:np.array([int(h_[i:i+2],16)/255 for i in (1,3,5)],F); c0,c1,c2=[H(x) for x in c]; k=yy[:,None,None]; g=np.where(k<.46,c0+(c1-c0)*(k/.46),np.where(k<.52,c2*.92,c2+(c1*1.05-c2)*np.clip((k-.52)/.48,0,1)**1.1)); g=np.broadcast_to(g,(h,w,3)).copy()
    # bisel
    bl=cv2.GaussianBlur(a,(0,0),2.2); gx=cv2.Sobel(bl,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(bl,cv2.CV_32F,0,1,ksize=3); lit=np.clip((gx*.5+gy)*1.6,-1,1)*a; g=np.clip(g+np.clip(lit,0,1)[...,None]*.55-np.clip(-lit,0,1)[...,None]*.42,0,1)
    o=np.zeros((h+extr+6,w,4),F); bc=np.array(bord,F)/255
    for e in range(extr,0,-1): o[e:e+h]=over(o[e:e+h],np.dstack([b[...,None]*(bc*.7 if rim is None else H(rim)*.55*(1-e/extr*.5)),b]))
    o[:h]=over(o[:h],np.dstack([b[...,None]*bc,b])); o[:h]=over(o[:h],np.dstack([g*a[...,None],a])); gl=cv2.GaussianBlur(o[...,3],(0,0),14)*.62; q=np.zeros_like(o); q[...,3]=gl; return over(q,o)
def over(a,b): return b+a*(1-b[...,3:])
@lru_cache(64)
def nombre(c):
    L=NOM[c]; s=250
    while max(fnt('anton',s).getlength(l) for l in L)>(860 if len(L)==1 else 800) or s*len(L)*1.0>330: s-=4
    return oro(L,'anton',s,.92,stroke=max(int(s*.06),8),extr=int(s*.06),rim=COLR[c])
COLR=dict(do='#e0182c',pr='#f01818',cl='#e82c20',pe='#e81428',co='#1c50c8',ve='#d81830',ar='#3a86d8',uy='#2c60d8',mx='#109050',gt='#2a8ad8',sv='#1c60d8',hn='#1090c0',cr='#e83020',ni='#2070d8',cu='#1c40c0',pa='#e02020')
@lru_cache(64)
def letrero(l,size,rojo=False): return oro([l],'anton',size,stroke=max(int(size*.07),8),extr=int(size*.06),**(dict(c=('#fff0ea','#ff5a48','#a01018'),bord=(30,4,6)) if rojo else {}))
@lru_cache(8)
def bandera(c,w):
    q=cv2.imread('/tmp/w/flags/'+c+'.png')[...,::-1]; h=int(w*q.shape[0]/q.shape[1]); q=cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA).astype(F)/255; o=np.ones((h+12,w+12,4),F)*np.array([1,.85,.45,1],F); o[6:-6,6:-6,:3]=q; return o
@lru_cache(4)
def panel():
    """marcador del resultado: fondo, sin barras"""
    w,h=960,330; im=Image.new('RGBA',(w*2,h*2),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((8,8,w*2-8,h*2-8),56,fill=(10,16,48,236),outline=(247,194,58,255),width=12); d.rounded_rectangle((28,28,w*2-28,h*2-28),42,outline=(150,100,24,255),width=4)
    for i,l in enumerate(('REPÚBLICA DOMINICANA','PUERTO RICO')): d.text((2*190,2*(74+i*146)),l,font=fnt('montserrat',72),anchor='lm',fill=(255,255,255)); d.rounded_rectangle((2*190,2*(100+i*146),2*760,2*(136+i*146)),20,fill=(26,34,78),outline=(120,90,40),width=3)
    q=premul(im.resize((w,h),Image.LANCZOS))
    for i,c in enumerate(('do','pr')): pon4(q,bandera(c,128),100,88+i*146+4)
    return q
@lru_cache(210)
def pct(n,size=92): return oro([f'{n}%'],'anton',size,stroke=6,extr=5)
def pon4(im,q,cx,cy):
    h,w=q.shape[:2]; x,y=int(cx-w/2),int(cy-h/2); im[y:y+h,x:x+w]=over(im[y:y+h,x:x+w],q)
def pon(im,q,cx,cy,sc=1.,al=1.,rot=0):
    if al<=0: return
    h,w=q.shape[:2]; h2,w2=h*sc,w*sc; x0,y0=int(floor(cx-w2/2)),int(floor(cy-h2/2)); W,H=int(ceil(w2))+2,int(ceil(h2))+2
    M=np.array([[sc,0,cx-w2/2-x0],[0,sc,cy-h2/2-y0]],F); r=cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR)
    a,b,c,d=max(x0,0),max(y0,0),min(x0+W,im.shape[1]),min(y0+H,im.shape[0])
    if a>=c or b>=d: return
    r=r[b-y0:d-y0,a-x0:c-x0]*al; im[b:d,a:c]=r[...,:3]+im[b:d,a:c]*(1-r[...,3:])
def brillo(q,k):
    """destello diagonal que recorre las letras"""
    if not 0<k<1: return q
    h,w=q.shape[:2]; x=np.arange(w)[None]+np.arange(h)[:,None]*.5; g=np.exp(-((x-(k*(w+h)*1.2-h*.3))/(w*.05))**2)*.75; q=q.copy(); q[...,:3]=np.minimum(q[...,:3]+(g*q[...,3])[...,None].astype(F)*np.array([1,.95,.8],F),q[...,3:]); return q
def golpe(im,q,y,d,al=1.,s0=1.9,x=540,dur=.13,sc=1.):
    """entrada con golpe"""
    if d<=0 or al<=0: return
    s=1+(s0-1)*(1-min(d/dur,1))**2 if d<dur else 1+.035*sin((d-dur)*30)*exp(-(d-dur)*11)+.015*min(d,2.5); pon(im,brillo(q,(d-.18)/.6),x,y,s*sc,min(1,d*14)*al)
def pela():
    f=fnt('anton',250); L=f.getlength; w=L('UNA PELA!'); return 540-w/2+L('UNA')/2,540+w/2-L('PELA!')/2
def cae(im,q,x,y,d,s0,reb=.02):
    """texto que cae de golpe en 3 fotogramas, sin desvanecido"""
    k=max(0,1-d/.085); s=1+(s0-1)*k*k if k>0 else 1+reb*sin((d-.085)*34)*exp(-(d-.085)*10)+.015*d; x=540+(x-540)*max(2-s,0) if k>0 else x; pon(im,brillo(q,(d-.14)/.5),x,y,s,1.)
def dibuja(im,t,st):
    Y=262; w=G.w
    if st['w']=='negro':
        e=t-G.T_LOGO; g=np.exp(-(((np.arange(1080)[None]-540)/520)**2+((np.arange(1920)[:,None]-900)/420)**2)).astype(F)[...,None]*np.array([.34,.15,.03],F)*min(1,max(e,0)*4); im=im*0+g; q=logo(); pon(im,brillo(q,(e-.25)/.8),540,900,(1+.7*(1-min(e/.18,1))**2)*(1+.012*e),min(1,max(e,0)*8+.05)); return im*float(1-G.sm(t,G.TF-.22,G.TF-.04))
    # marcador que cuenta
    if 'num' in st and 'labp' in st:
        for (x,y,z),l in st['labp']: pon(im,letrero(l,150),x,y,.92+.05*sin(t*7+x),1.)
        a=int(st['num']+1e-6); fin=t>=G.TC1; d=t-G.TC1; pon(im,pct(a,330),540,1650,(1+.35*exp(-d*9)*abs(cos(d*16)) if fin else .86+.10*st['num']/88),min(1,(t-G.TC0+.1)*8))
    if 0<st.get('pan',0):
        d=st['pan']; e=min(1,(G.T6-t)*10); k=G.back(d/.34); y0=1590+(1-min(k,1))*500; pon(im,panel(),540,y0,1.,e)
        u=G.sm5((d-.15)/.9)
        for i,v in enumerate((88,12)):
            L=int(566*v/100*u); yb=int(y0-165+100+i*146); 
            if L>6 and yb+36<1920: im[yb+3:yb+33,540-480+192:540-480+192+L]=im[yb+3:yb+33,252:252+L]*(1-e)+e*(np.linspace(1,.62,30)[:,None,None]*np.array([1.,.80,.28] if i==0 else [.62,.70,.95])).astype(F)
            pon(im,pct(int(round(v*u)),76),540-480+853,y0-165+106+i*146,1.,e)
    for k,(ws,a,b,hid) in enumerate(SUB):
        if a<=t<b and not hid: d=t-a; s=.72+.28*G.back(d/.16) if d<.16 else 1.; pon(im,subt(k),540,Y,s,min(1,(.35 if k else 1)+d*9)*min(1,(b-t)*14+.2))
    if G.TES<=t<G.T3:
        cae(im,letrero('¡ESTO FUE',215),540,500,t-G.TES,1.5); x1,x2=pela()
        if t>=G.TUNA: cae(im,letrero('UNA',250),x1,770,t-G.TUNA,1.5)
        if t>=G.TPE: cae(im,letrero('PELA!',250),x2,770,t-G.TPE,2.15,.05)
    for c,a,b in (('do',G.TD,G.T5b),('ve',G.TV_,G.T12-.02),('mx',G.TM_,G.T13-.02)):
        if a<=t<b: golpe(im,nombre(c),(268 if c=='do' else 300),t-a+.02,min(1,(b-t)*12),2.1)
    if G.TPER-.02<=t<G.T8: golpe(im,letrero('PERDIERON',222,True),300,t-G.TPER+.05,min(1,(G.T8-t)*12),2.3)
    a=w(166)+.01; b=G.T13b+.12
    if a<=t<b:
        e=min(1,(b-t)*8)
        for l,s,y,t0 in (('CIERRA EL LUNES',150,250,a),('12 DEL MEDIODÍA',150,1465,w(171)-.04),('HORA DEL ESTE',118,1625,w(174)-.04)): golpe(im,letrero(l,s),y,t-t0,e,1.6)
    if t>w(216)-.05: 
        for l,s,y,t0 in (('¿VENEZUELA',178,1400,w(216)),('O',112,1550,w(217)),('MÉXICO?',178,1700,w(218))): golpe(im,letrero(l,s),y,t-t0+.05,1,1.6)
    return im
@lru_cache(2)
def logo(): return oro(('FRENTES','DP'),'anton',300,.94,stroke=14,extr=14)
if __name__=='__main__':
    for w,a,b,h in SUB: print(f'{a:6.2f}-{b:6.2f}','[GRANDE] ' if h else '',' '.join(x for x,_ in w))
