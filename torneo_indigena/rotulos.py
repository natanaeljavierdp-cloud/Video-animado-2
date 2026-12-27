"""Subtitulos palabra por palabra, nombres, banderas de tela, contador, titulos, cuadro y cierre"""
import numpy as np, cv2, os, unicodedata
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from math import *
import guion as G
FD='/tmp/w/fonts/'; F=np.float32; BAN='/tmp/w/ban/'
NOM=dict(taino=['TAÍNOS'],azteca=['AZTECAS'],maya=['MAYAS'],inca=['INCAS'],guarani=['GUARANÍES'],mapuche=['MAPUCHES'],caribe=['CARIBES'],muisca=['MUISCAS'])
COLR=dict(taino='#18a0a8',azteca='#1c8a5a',maya='#b03a24',inca='#c02a20',guarani='#c0602a',mapuche='#2a4a90',caribe='#d0402a',muisca='#c08a20')
# bandera: (archivo, etiqueta, palabra de W en que suena)
BD=dict(taino=[('cu','CUBA'),('pr','PUERTO RICO'),('do','REP. DOMINICANA')],azteca=[('mx','MÉXICO')],maya=[('gt','GUATEMALA'),('hn','HONDURAS'),('bz','BELICE'),('sv','EL SALVADOR')],inca=[('pe','PERÚ'),('bo','BOLIVIA'),('ec','ECUADOR')],guarani=[('py','PARAGUAY'),('br','BRASIL')],mapuche=[('cl','CHILE'),('ar','ARGENTINA')],caribe=[('ve','VENEZUELA')],muisca=[('co','COLOMBIA')])
TB=dict(cu=19.44,pr=20.02,do=20.88,mx=23.60,gt=25.60,hn=26.40,bz=27.06,sv=27.54,pe=29.58,bo=30.20,ec=30.74,py=32.78,br=33.46,cl=35.32,ar=35.82,ve=37.86,co=41.30); TB={k:G.nt(v) for k,v in TB.items()}; T_ANT=G.nt(38.52)
# '|' separa bloques; *amarillo*; {..} = nombre que va en grande
GUION="""¿Por qué siempre|ponen a pelear|*vikingos*|contra *samuráis...*
si algunos|de los guerreros|más *duros*|de la historia|vivieron *aquí,*|en *América?*
{Hoy empieza|el torneo de los|pueblos indígenas|de América.}
{Ocho equipos.}|{Un solo ganador.}|Y lo decides *tú.*
{Los taínos,}|por *Cuba,*|*Puerto Rico*|y *República|Dominicana.*
{Los aztecas,}|por *México.*
{Los mayas,}|por *Guatemala,*|*Honduras,*|*Belice*|y *El Salvador.*
{Los incas,}|por *Perú,*|*Bolivia*|y *Ecuador.*
{Los guaraníes,}|por *Paraguay*|y *Brasil.*
{Los mapuches,}|por *Chile*|y *Argentina.*
{Los caribes,}|por *Venezuela*|y las *islas|del Caribe.*
{Y los muiscas,}|por *Colombia.*
Ahora mismo,|cada equipo|tiene un solo|*guerrero.*|Pero eso|puede *cambiar...*
Si *escribes*|el nombre|de tu *pueblo*|o de tu *país,*|sumas un|*guerrero*|a tu *ejército.*
Los *comentarios*|son los|que *cuentan,*|y los *cuatro*|más *fuertes*|pasan a la|siguiente *ronda.*
Ahora *dime...*|¿qué *pueblo*|crees que *gana*|este *torneo?*|*Escríbelo*|en los|*comentarios.*"""
def _subs():
    o=[]; i=0; am=False; hd=False; nw=lambda x:''.join(c for c in unicodedata.normalize('NFD',x.lower()) if c.isascii() and c.isalnum())
    for b in GUION.replace('\n','|').split('|'):
        if b.startswith('{'): hd=True
        h=hd; 
        if b.endswith('}'): hd=False
        b=b.strip('{}'); ws=[]
        for w in b.split():
            if '*' in w[:2]: am=True; w=w.replace('*','',1)
            e=am
            if w.endswith('*'): w=w[:-1]; am=False
            ws.append((w,e,G.W[i][1],G.W[i][2])); assert nw(w)==nw(G.W[i][0]),(w,G.W[i]); i+=1
        o.append([ws,ws[0][2],ws[-1][3],h])
    assert i==len(G.W),(i,len(G.W))
    for k in range(len(o)-1): o[k][2]=o[k+1][1] if o[k+1][1]-o[k][2]<.45 else o[k][2]+.25
    o[-1][2]+=.3; return o
SUB=_subs()
@lru_cache(64)
def fnt(n,s): return ImageFont.truetype(FD+n+'.ttf',s)
def _mont(s):
    f=fnt('montserrat',s)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    return f
def premul(im): a=np.asarray(im).astype(F)/255; a[...,:3]*=a[...,3:]; return a
@lru_cache(400)
def subt(k,n):
    """bloque k con n palabras ya dichas (las demas aun no aparecen)"""
    ws=SUB[k][0]; s=92
    while True:
        f=_mont(s); tx=[w[0].upper() for w in ws]; sp=f.getlength(' ')*1.05; L=[f.getlength(x) for x in tx]; w=sum(L)+sp*(len(L)-1)
        if w<=860 or s<56: break
        s-=3
    H=int(s*1.75); im=Image.new('RGBA',(int(w)+80,H)); sh=Image.new('L',im.size); d=ImageDraw.Draw(im); ds=ImageDraw.Draw(sh); x=40; y=int(H*.76); st=max(int(s*.125),9)
    for i,(tw,w_,l) in enumerate(zip(tx,ws,L)):
        if i<n: ds.text((x+3,y+7),tw,font=f,anchor='ls',fill=210,stroke_width=st); d.text((x,y),tw,font=f,anchor='ls',fill=(255,214,10) if w_[1] else (255,255,255),stroke_width=st,stroke_fill=(0,0,0))
        x+=l+sp
    b=Image.new('RGBA',im.size,(0,0,0,0)); b.putalpha(sh.filter(ImageFilter.GaussianBlur(6))); b.alpha_composite(im); return premul(b)
def over(a,b): return b+a*(1-b[...,3:])
@lru_cache(64)
def oro(lines,font,size,gap=1.0,c=('#fff6cf','#f7c23a','#a8640c'),stroke=8,bord=(38,16,2),extr=9,rim=None):
    """letras doradas con volumen"""
    f=fnt(font,size); w=int(max(f.getlength(l) for l in lines))+120; lh=int(size*1.16*gap); h=lh*len(lines)+int(size*.75); m=Image.new('L',(w,h)); ms=Image.new('L',(w,h)); dm=ImageDraw.Draw(m); dms=ImageDraw.Draw(ms)
    for i,l in enumerate(lines): y=int(size*1.28)+i*lh; dm.text((w/2,y),l,font=f,anchor='ms',fill=255); dms.text((w/2,y),l,font=f,anchor='ms',fill=255,stroke_width=stroke)
    a=np.asarray(m).astype(F)/255; b=np.asarray(ms).astype(F)/255; yy=np.zeros(h,F)
    for i in range(len(lines)): y=int(size*1.28)+i*lh; q=np.arange(h); k=(q>y-size*1.2)&(q<=y+size*.3); yy[k]=np.clip((q[k]-(y-size*.80))/(size*.80),0,1)
    H=lambda h_:np.array([int(h_[i:i+2],16)/255 for i in (1,3,5)],F); c0,c1,c2=[H(x) for x in c]; k=yy[:,None,None]; g=np.where(k<.46,c0+(c1-c0)*(k/.46),np.where(k<.52,c2*.92,c2+(c1*1.05-c2)*np.clip((k-.52)/.48,0,1)**1.1)); g=np.broadcast_to(g,(h,w,3)).copy()
    bl=cv2.GaussianBlur(a,(0,0),2.2); gx=cv2.Sobel(bl,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(bl,cv2.CV_32F,0,1,ksize=3); lit=np.clip((gx*.5+gy)*1.6,-1,1)*a; g=np.clip(g+np.clip(lit,0,1)[...,None]*.55-np.clip(-lit,0,1)[...,None]*.42,0,1)
    o=np.zeros((h+extr+6,w,4),F); bc=np.array(bord,F)/255
    for e in range(extr,0,-1): o[e:e+h]=over(o[e:e+h],np.dstack([b[...,None]*(bc*.7 if rim is None else H(rim)*.55*(1-e/extr*.5)),b]))
    o[:h]=over(o[:h],np.dstack([b[...,None]*bc,b])); o[:h]=over(o[:h],np.dstack([g*a[...,None],a])); gl=cv2.GaussianBlur(o[...,3],(0,0),14)*.62; q=np.zeros_like(o); q[...,3]=gl; return over(q,o)
@lru_cache(16)
def nombre(c):
    L=tuple(NOM[c]); s=250
    while max(fnt('anton',s).getlength(l) for l in L)>800: s-=4
    s=min(s,218); return oro(L,'anton',s,.92,stroke=max(int(s*.06),8),extr=int(s*.06),rim=COLR[c])
def pon(im,q,cx,cy,sc=1.,al=1.):
    if al<=0: return
    h,w=q.shape[:2]; h2,w2=h*sc,w*sc; x0,y0=int(floor(cx-w2/2)),int(floor(cy-h2/2)); W,H=int(ceil(w2))+2,int(ceil(h2))+2
    if sc<.7: q=cv2.resize(q,(max(int(w2),1),max(int(h2),1)),interpolation=cv2.INTER_AREA); s2=1.
    else: s2=sc
    M=np.array([[s2,0,cx-w2/2-x0],[0,s2,cy-h2/2-y0]],F); r=cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_LINEAR); a,b,c,d=max(x0,0),max(y0,0),min(x0+W,im.shape[1]),min(y0+H,im.shape[0])
    if a>=c or b>=d: return
    r=r[b-y0:d-y0,a-x0:c-x0]*F(al); im[b:d,a:c]=r[...,:3]+im[b:d,a:c]*(1-r[...,3:])
def brillo(q,k):
    if not 0<k<1: return q
    h,w=q.shape[:2]; x=np.arange(w)[None]+np.arange(h)[:,None]*.5; g=np.exp(-((x-(k*(w+h)*1.2-h*.3))/(w*.05))**2)*.75; q=q.copy(); q[...,:3]=np.minimum(q[...,:3]+(g*q[...,3])[...,None].astype(F)*np.array([1,.95,.8],F),q[...,3:]); return q
@lru_cache(900)
def bandera(c,i):
    im=cv2.imread(f'{BAN}{c}_{i:02d}.png',-1).astype(F)/255; im=im[...,[2,1,0,3]].copy(); im[...,:3]*=im[...,3:]; sh=cv2.GaussianBlur(im[...,3],(0,0),9)*.55; q=np.zeros_like(im); q[8:,5:,3]=sh[:-8,:-5]; return over(q,im)
@lru_cache(128)
def etiqueta(tx,s=33,fill=(255,255,255),bg=None,st=6,pad=16):
    f=_mont(s); w=int(f.getlength(tx))+2*pad+2*st; h=int(s*1.75); im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    if bg: d.rounded_rectangle((1,1,w-2,h-2),h//2,fill=bg,outline=(247,194,58,255),width=3)
    d.text((w/2,h*.70),tx,font=f,anchor='ms',fill=fill,stroke_width=st,stroke_fill=(0,0,0)); return premul(im)
@lru_cache(64)
def chapa(n,plural=None):
    """placa del contador: numero grande + GUERRERO(S)"""
    a=oro((str(n),),'anton',104,stroke=7,extr=6); t=oro(('GUERRERO' if n==1 else 'GUERREROS',),'anton',62,stroke=6,extr=5); H=max(a.shape[0],t.shape[0]); W=a.shape[1]+t.shape[1]-100; o=np.zeros((H,W,4),F); y=int((H-a.shape[0])/2); o[y:y+a.shape[0],:a.shape[1]]=a; y=int((H-t.shape[0])/2)+4; b=np.zeros_like(o); b[y:y+t.shape[0],W-t.shape[1]:]=t; return over(o,b)
def aparece(d,a=.16): return .6+.4*G.back(d/a) if d<a else 1.
def pueblo(im,n,t):
    t0,a,b=G.T0[n],G.TH[n]-.02,G.FIN[n]; e=min(1,(b-t)*12)
    if t>=a: d=t-a; s=1+1.0*(1-min(d/.13,1))**2 if d<.13 else 1+.035*sin((d-.13)*30)*exp(-(d-.13)*11)+.006*d; pon(im,brillo(nombre(n),(d-.15)/.55),540,262,s,min(1,d*14)*e)
    B=BD[n]; m=len(B); w={1:300,2:270,3:250,4:206}[m]; gap=w*(1.20 if m==3 else 1.08); x0=540-gap*(m-1)/2; yb=float(-262*(1-G.sm(t,a-.13,a+.02)))   # las banderas esperan arriba y bajan cuando cae el nombre: no tapan el movimiento
    for i,(c,tx) in enumerate(B):
        d=t-TB[c]+.03
        if d<0: continue
        s=aparece(d,.2); fr=int(t*24+i*13)%48; q=bandera(c,fr); y=450+yb; pon(im,q,x0+i*gap,y,s*w/q.shape[1]*1.22,min(1,d*10)*e); 
        if n=='caribe' and t>T_ANT: continue
        l=etiqueta(tx,30 if m<3 else 27 if m==3 else 25,st=5); pon(im,l,x0+i*gap,y+w*.40+22,min(s,1.),min(1,d*8)*e)
    if n=='caribe' and t>T_ANT: d=t-T_ANT; pon(im,etiqueta('Venezuela y Antillas Menores',40,(255,226,120),st=7),540,594+yb,aparece(d,.2),min(1,d*8)*e)
    d=t-a-.42
    if d>0: pon(im,chapa(1),540,1700+(1-min(d/.25,1))**2*60,aparece(d,.22)*.92,min(1,d*7)*e)
def subtitulos(im,t,Y=1440):
    for k,(ws,a,b,h) in enumerate(SUB):
        if a-.02<=t<b-.021 and not h:
            n=sum(1 for w in ws if t>=w[2]-.02); d=t-ws[max(n-1,0)][2]+.02; s=.90+.10*G.back(d/.12) if d<.12 else 1.; pon(im,subt(k,max(n,1)),540,Y,s,min(1,(.45 if n>1 else .2)+(t-a+.02)*10)*min(1,(b-t)*14+.2))
