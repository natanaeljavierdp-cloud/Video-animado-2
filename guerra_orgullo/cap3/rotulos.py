"""Capitulo 3: subtitulos palabra a palabra, letreros, sello, nombres de cada pais junto a su bandera y logo"""
import os,sys; C_=os.path.dirname(os.path.abspath(__file__)); H_=os.path.dirname(C_); sys.path.insert(0,C_)
import guion as G
_s=open(H_+'/cap2/rotulos.py').read(); _i=_s.index('GUION="""'); _j=_s.index('def _subs()'); _k=_s.index('def dibuja('); _pre=_s[:_i].replace("sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))","pass")
exec(_pre)
GUION="""{México contra Venezuela...}|Ni los|*mexicanos*|ni los|*venezolanos*|*votaron.*|Votaron|los *dominicanos.*|{Fracaso total.}
Así que|se acabó|el *juego*|de *niños.*|Esto es|la {Guerra del Orgullo,}|y ahora|*sube* de *nivel.*
Esta es|la *escalera*|al *Olimpo.*|Arriba,|casi tocando|la *cima...*|{¡República Dominicana!}|Con el|*merengue,*|la *tambora*|y un *público*|que no|se *cansa*|de *comentar.*
Pero *abajo*|vienen|*subiendo.*|{Puerto Rico,}|que perdió,|pero *volvió*|con *sed*|de *venganza.*|{Panamá,}|que sin estar|en la *pelea*|ya *comentaba*|más que media|*Latinoamérica.*|{Cuba,}|con su *son*|y un *orgullo*|que no cabe|en la *isla.*
Y llegan|*nuevos:*|{Honduras,}|{Guatemala}|{y Nicaragua,}|que hasta *ahora*|estaban|*mirando*|desde la *grada.*
Aquí cada|*comentario*|es un *escalón.*|Pon *tu país*|en los|*comentarios*|y *súbelo.*|*Ojo:*|puedes comentar|*cincuenta veces,*|pero vale|un *solo voto.*
La *pregunta*|es *una sola:*|¿alguien|va a *bajar*|a *República*|*Dominicana*|de ahí *arriba,*|¿o se queda|*sola*|en el *Olimpo?*"""
GUION=GUION.replace("|la {Guerra del Orgullo,}","|{la Guerra del Orgullo,}")
exec(_s[_j:_k]); exec(_s[_s.index('@lru_cache(2)\ndef logo'):_s.index("if __name__")])
def oro_(l,s): return letrero(l,s)
@lru_cache(4)
def sello():
    f=fnt('anton',236); L=['FRACASO','TOTAL']; w=int(max(f.getlength(l) for l in L))+190; h=700; S=2; m=Image.new('L',(w*S,h*S),0); d=ImageDraw.Draw(m); f=fnt('anton',236*S)
    d.rounded_rectangle((20*S,20*S,(w-20)*S,(h-20)*S),46*S,outline=255,width=24*S); d.rounded_rectangle((58*S,58*S,(w-58)*S,(h-58)*S),26*S,outline=255,width=7*S)
    for i,l in enumerate(L): d.text((w*S/2,(312+i*272)*S),l,font=f,anchor='ms',fill=255)
    a=np.asarray(m.resize((w,h),Image.LANCZOS)).astype(F)/255; r=np.random.RandomState(3); n=cv2.GaussianBlur(r.rand(h,w).astype(F),(0,0),2.2); n=(n-n.mean())/n.std(); n2=cv2.GaussianBlur(r.rand(h,w).astype(F),(0,0),28); n2=(n2-n2.mean())/n2.std(); a*=1-np.clip((n*.7+n2*.7-1.25)*1.1,0,.85)
    o=np.zeros((h,w,4),F); b=cv2.GaussianBlur(cv2.dilate(a,np.ones((9,9),np.uint8)),(0,0),5)*.62; o[...,3]=b; o[...,:3]=b[...,None]*np.array([1,.97,.92],F); return over(o,np.dstack([a[...,None]*np.array([.80,.035,.05],F),a]))
@lru_cache(64)
def etiqueta(c,s):
    """nombre junto a la bandera: letra blanca gruesa sobre placa con los colores del pais"""
    l={'do':'REP. DOMINICANA'}.get(c) or NOM[c][0]; S=2; f=fnt('montserrat',s*S); tw=f.getlength(l); w,h=int(tw+s*S*.9),int(s*S*1.46); im=Image.new('RGBA',(w+16,h+22),(0,0,0,0)); sh=Image.new('L',im.size); ImageDraw.Draw(sh).rounded_rectangle((8,14,w+8,h+16),h*.30,fill=190); im.putalpha(sh.filter(ImageFilter.GaussianBlur(5))); d=ImageDraw.Draw(im); d.rounded_rectangle((8,6,w+8,h+6),h*.28,fill=(10,18,52,255),outline=(247,200,70,255),width=max(int(s*.10),3)); d.text((8+w/2,6+h*.52),l,font=f,anchor='mm',fill=(255,255,255)); return premul(im.resize((im.size[0]//S,im.size[1]//S),Image.LANCZOS))
def proy(P,t):
    p,q,fov,giro,*_=G.cam(t); f=(q-p)/np.linalg.norm(q-p); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f); g=radians(giro); r,u=r*cos(g)+u*sin(g)*GS,u*cos(g)-r*sin(g)*GS; d=np.array(P,float)-p; z=d@f; k=960/tan(radians(fov)/2); return 540+k*(d@r)/z,960-k*(d@u)/z,z
GS=float(os.environ.get('GS','1'))
AF=dict(do=9.6)          # altura del asta
def etiquetas(im,t):
    e,a,b=G.esc(t); L=[]
    if e in('15','15c'): L=list(G.ORD)
    elif e=='8': L=['pr','pa','cu']
    elif e=='12b' and t>G.TNOM['ni']+.7: L=['hn','gt','ni']
    elif e in('9','9b'): L=['pr'] if t>G.fin(66)+.35 else []
    elif e in('10','10b'): L=['pa'] if t>G.fin(75)+.35 else []
    elif e in('11','11b'): L=['cu'] if t>G.fin(88)+.35 else []
    elif e=='7': L=['do']
    elif e in('13b','14b'): L=['hn']
    al=1 if e not in('12b',) else G.sm(t,G.TNOM['ni']+.7,G.TNOM['ni']+1.1)
    lim=936
    for c in reversed(L):
        cerca=e not in('8','12b','15','15c'); s=G.niv(c,t); X,Y,Z=G.XC(c)-.9,G.YS(s),G.ZS(s); x,y,z=proy((X,Y,Z+(BAJ if cerca else ALT).get(c,2.0 if cerca else 5.3)),t)
        if z<1 or not(-60<x<1140 and 60<y<1800): continue
        ancha=e in('15','15c','12b'); sz=(38 if c in('hn','gt','ni') else 43) if ancha else 58
        if e=='8': sz=int(min(max(620/z,38),58)); 
        q=etiqueta(c,sz); w=q.shape[1]/2; dx=0
        if ancha: dx=DX[c]
        elif cerca: dx=w+22
        cx=min(max(x+dx,w+24),1056-w); cy=y-q.shape[0]*.62
        if cerca: cy=min(max(y,390),1500)
        if ancha: cy=max(cy,360)
        if e=='8' and c=='cu': cy-=q.shape[0]+4
        if cy>780: cx=min(cx,936-w)
        if ancha and c in('hn','gt','ni'): cx=min(max(cx,(18 if c!='gt' else 26+etiqueta('hn',sz).shape[1])+w),lim-w); lim=cx-w-8
        pon(im,q,cx,cy,1.,al*min(1,(t-a)*8+.3))
ALT=dict(do=10.1); BAJ=dict(do=3.9); DX=dict(do=60,pr=-60,pa=70,cu=30,hn=-45,gt=112,ni=90)
def dibuja(im,t):
    w=G.w; Y=262; etiquetas(im,t)
    for k,(ws,a,b,hid) in enumerate(SUB):
        if a<=t<b and not hid: d=t-a; s=.72+.28*G.back(d/.16) if d<.16 else 1.; pon(im,subt(k),540,Y,s,min(1,.35+d*9)*min(1,(b-t)*14+.2))
    if t<w(3)+.02:
        e=min(1,(w(3)+.02-t)*9)
        for l,s,y,i in (('MÉXICO',205,300,0),('VS',120,478,1),('VENEZUELA',205,650,2)):
            if t>=w(i)-.02: cae(im,letrero(l,s),540,y,t-w(i)+.05,1.7) if e>=1 else pon(im,letrero(l,s),540,y,1.,e)
    if w(13)<=t<G.T4+.02:
        d=t-w(13); k=max(0,1-d/.10); pon(im,sello(),540,900,(1.02+1.5*k*k)*(1+.02*sin(d*46)*exp(-d*9)),min(1,.5+d*12)*min(1,(G.T4+.02-t)*14),-11)
    a=w(25)-.01
    if a<=t<G.T5+.10:
        e=min(1,(G.T5+.10-t)*9)
        for l,s,y,t0 in (('LA GUERRA',228,590,w(25)),('DEL ORGULLO',206,845,w(27))):
            if t>=t0-.01: golpe(im,letrero(l,s),y,t-t0+.03,e,1.9)
    for c,a,b in (('do',w(45),w(47)+.01),('pr',w(65),w(67)+.01),('pa',w(75),w(76)+.01),('cu',w(88),w(89)+.01),('hn',w(104),w(105)-.02),('gt',w(105),w(107)-.03),('ni',w(107),w(108)+.01)):
        if a-.02<=t<b: golpe(im,nombre(c),310,t-a+.05,min(1,(b-t)*12),2.0)
    if G.T15b+.10<=t<G.T15c+.02:
        a=G.T15b+.10; e=min(1,(G.T15c+.02-t)*10)
        for l,s,y,t0 in (('¿QUIÉN LA',160,1240,a),('BAJA DE AHÍ?',160,1425,a+.28)): 
            if t>=t0: golpe(im,letrero(l,s),y,t-t0+.03,e,1.7,x=480)
    tl=G.T16+.55
    if t>=tl-.02: e=t-tl+.03; pon(im,brillo(logo(),(e-.35)/.9),540,880,(1+.75*(1-min(e/.16,1))**2)*(1+.014*e),min(1,e*10))
    return im
def pon_r(q,rot):
    h,w=q.shape[:2]; c,s=abs(cos(radians(rot))),abs(sin(radians(rot))); W,H=int(w*c+h*s)+4,int(h*c+w*s)+4; M=cv2.getRotationMatrix2D((w/2,h/2),-rot,1); M[0,2]+=W/2-w/2; M[1,2]+=H/2-h/2; return cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_CUBIC).clip(0,1)
_sel=sello
@lru_cache(2)
def sello(): return pon_r(_sel(),11)
