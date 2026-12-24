"""Subtitulos, nombres de paises, titulo y pregunta final"""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from math import *
import guion as G
FD='/tmp/w/fonts/'; F=np.float32
NOM=dict(do=['REPÚBLICA','DOMINICANA'],pr=['PUERTO RICO'],cl=['CHILE'],pe=['PERÚ'],co=['COLOMBIA'],ve=['VENEZUELA'],ar=['ARGENTINA'],uy=['URUGUAY'],mx=['MÉXICO'],gt=['GUATEMALA'],sv=['EL SALVADOR'],hn=['HONDURAS'],cr=['COSTA RICA'],ni=['NICARAGUA'],cu=['CUBA'],pa=['PANAMÁ'])
# '|' separa bloques; *amarillo*; {..} = palabras que no se subtitulan (van en grande)
GUION="""¿Cuál es el|país más *grande*|de *Latinoamérica?*|*Olvídate* del mapa.|Hoy lo decide|el *orgullo.*
Bienvenidos|al *Olimpo.*|Bienvenidos a|{la Guerra del Orgullo.}
Con *güira,*|*tambora*|y *mangú*|con los|*tres golpes:*|{¡República Dominicana!}
Con *bomba,*|*plena*|y *mofongo:*|{¡Puerto Rico!}
Con *cueca*|y *empanadas:*|{¡Chile!}
Con *marinera*|y *ceviche:*|{¡Perú!}
Con *cumbia*|y *sombrero|vueltiao:*|{¡Colombia!}
Con *arpa,*|*cuatro*|y *joropo:*|{¡Venezuela!}
Con *tango*|y *asado:*|{¡Argentina!}
Con *candombe*|y *mate:*|{¡Uruguay!}
Con *mariachi*|y *tacos:*|{¡México!}
Con *marimba*|y *pepián:*|{¡Guatemala!}
Con *pupusas*|*calientitas:*|{¡El Salvador!}
Con *punta*|y *baleadas:*|{¡Honduras!}
Con su *carreta*|*pintada:*|{¡Costa Rica!}
Con el|*Güegüense:*|{¡Nicaragua!}
Con *son*|y *ropa vieja:*|{¡Cuba!}
Con *tamborito*|y *pollera:*|{¡Panamá!}
*Dieciséis*|*países.*|Una sola|*corona.*
Y abren|la *guerra*|dos *hermanos*|del mismo *mar.*
De este lado,|{¡República Dominicana!}|Del otro,|{¡Puerto Rico!}
*Escribe* tu voto|en los|*comentarios.*|Cada persona|vale *uno,*|y no importa|de dónde seas:|*tú decides.*
Entonces dime:|¿*quién* se queda|en el *Olimpo*|y *quién* se va?"""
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
@lru_cache(4)
def titulo(): a=oro(['LA GUERRA'],'cinzel',142,stroke=9,extr=12); b=oro(['DEL ORGULLO'],'cinzel',122,stroke=9,extr=12); return a,b
@lru_cache(4)
def pregunta(): return [oro([l],'anton',104,stroke=9,extr=7) for l in ('¿REPÚBLICA DOMINICANA','O','PUERTO RICO?')]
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
def dibuja(im,t,st):
    Y=262
    for k,(ws,a,b,hid) in enumerate(SUB):
        if a<=t<b and not hid: d=t-a; s=.72+.28*G.back(d/.16) if d<.16 else 1.; pon(im,subt(k),540,Y,s,min(1,(.35 if k else 1)+d*9)*min(1,(b-t)*14+.2))
    N=[(c,G.NOMT[c],G.FIN[c]-.10) for c in G.ORD]+[('do',G.TN7,G.T8-.02),('pr',G.TN8,G.T9-.06)]
    for c,a,b in N:
        if a<=t<b: d=t-a; s=1+1.1*(1-min(d/.13,1))**2 if d<.13 else 1+.035*sin((d-.13)*30)*exp(-(d-.13)*11)+.02*d; pon(im,brillo(nombre(c),(d-.15)/.55),540,268,s,min(1,d*14)*min(1,(b-t)*12))
    if st.get('title'):
        a,b=st['title']; 
        if a<=t<b:
            A,B=titulo(); e=min(1,(b-t)*9)
            for q,y,dl in ((A,300,0),(B,452,.16)):
                d=t-a-dl
                if d>0: pon(im,brillo(q,(d-.5)/.9),540,y,(1.3-.3*G.outc(d/.42))+.018*d,min(1,d*5)*e)
    if t>G.TQ+.05:
        for q,y,dl in zip(pregunta(),(1440,1555,1670),(0,.22,.40)):
            d=t-G.TQ-.05-dl
            if d>0: pon(im,brillo(q,((d-1.2)%2.4)/.8),540,y,.7+.3*G.back(d/.28) if d<.28 else 1.,min(1,d*6))
    return im
if __name__=='__main__':
    for w,a,b,h in SUB: print(f'{a:6.2f}-{b:6.2f}','[GRANDE] ' if h else '',' '.join(x for x,_ in w))
