"""Textos y graficos por escena (sin bpy)"""
from rotulos import *
from math import *
import guion as G, cv2
from guion import sm
def t_ej(i,k): return 53.62+(k/24)**.8*2.6+.05*((i*5)%8)/8
def titulo(im,t):
    d=t-11.0
    if d<0 or t>17.35: return
    e=float(1-sm(t,16.9,17.3)); s=(1+.8*(1-min(d/.16,1))**2)*(1+.006*d); q=oro(('TORNEO','DE LOS PUEBLOS','INDÍGENAS'),'cinzel',118,.98,stroke=9,extr=8); pon(im,brillo(q,(d-.2)/.8),540,330,s*min(1,930/q.shape[1]),min(1,d*7)*e)
    for t0,tx,y in ((13.92,'8 PUEBLOS.',1240),(15.16,'1 GANADOR.',1390)):
        d=t-t0
        if d>0: q=oro((tx,),'anton',128,stroke=8,extr=7); pon(im,brillo(q,(d-.1)/.5),540,y,aparece(d,.18)*(1+.01*d),min(1,d*10)*e)
def proy(s,P):
    x,y,z=s.pj(np.array(P)); return float(x),float(y),float(z)
def cont(im,s,i,t,al=1.):
    n=1+sum(1 for k in range(24) if t>=t_ej(i,k)+.05); x,y,z=proy(s,[G.XF[i],0,2.42+(0. if t<50 else .12)]); 
    if z<1 or not -200<x<1280: return
    sc=float(np.clip(3.9/z,.30,1.)); u=max([0]+[1-(t-t_ej(i,k)-.05)/.12 for k in range(24) if 0<=t-t_ej(i,k)-.05<.12]); big=float(sm(z,7,11)); ch=chapa(n); esp=abs(proy(s,[G.XF[min(i+1,7)],0,1.2])[0]-proy(s,[G.XF[min(i+1,7)-1],0,1.2])[0])*.93
    if big<1: pon(im,ch,x,y,sc*.80*(1+.12*u),al*(1-big))
    if big>0: pon(im,oro((str(n),),'anton',120,stroke=8,extr=6),x,y-34,.66*(1+.18*u),al*big); pon(im,etiqueta('GUERRERO' if n==1 else 'GUERREROS',44,(255,232,150),st=7),x,y+12,min(.42,esp/etiqueta('GUERREROS',44,(255,232,150),st=7).shape[1]*(1 if n>1 else 1.15)),al*big)
    q=nombre(G.ORD[i])
    if big<.5: pon(im,q,x,y-88*sc,sc*.46,al*(1-2*big))
    else: xx,yy,_=proy(s,[G.XF[i],-.35,-.02]); pon(im,q,xx,yy+22,min(.150,esp/q.shape[1]),al*(2*big-1))
@lru_cache(16)
def carta(n,on=0):
    w,h=212,300; o=np.zeros((h,w,4),F); im=Image.new('RGBA',(w*2,h*2)); d=ImageDraw.Draw(im); c=COLR[n]; rgb=tuple(int(c[i:i+2],16) for i in (1,3,5)); d.rounded_rectangle((6,6,w*2-6,h*2-6),34,fill=tuple(int(v*.38) for v in rgb)+(255,),outline=(236,186,72,255),width=9); im=premul(im.resize((w,h),Image.LANCZOS)); g=np.linspace(1.5,.55,h)[:,None,None]; im[...,:3]=np.minimum(im[...,:3]*g.astype(F),im[...,3:]); p=cv2.imread(f'/tmp/w/ret/{n}.png',-1).astype(F)/255; p=p[...,[2,1,0,3]].copy(); p[...,:3]*=p[...,3:]; k=(w-16)/p.shape[1]; p=cv2.resize(p,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); hh=min(p.shape[0],h-62); y=8; im[y+4:y+4+hh-4,8:8+p.shape[1]]=over(im[y+4:y+4+hh-4,8:8+p.shape[1]],p[:hh-4]); b=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(b); d.rounded_rectangle((5,h-58,w-5,h-5),14,fill=(28,14,6,235)); im=over(im,premul(b)); f=nombre(n); k=min(180/f.shape[1],62/f.shape[0]*1.5); pon3(im,f,w/2,h-31,k); return im
def pon3(o,q,cx,cy,sc):
    q=cv2.resize(q,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA); h,w=q.shape[:2]; x,y=int(cx-w/2),int(cy-h/2); a,b=max(-y,0),max(-x,0); H,W=min(h,o.shape[0]-y),min(w,o.shape[1]-x); o[y+a:y+H,x+b:x+W]=over(o[y+a:y+H,x+b:x+W],q[a:H,b:W])
@lru_cache(4)
def plaza_vacia(on):
    im=Image.new('RGBA',(440,560)); d=ImageDraw.Draw(im); d.rounded_rectangle((14,14,426,546),40,fill=(92,58,10,235) if on else (24,18,16,190),outline=(255,214,96,255) if on else (120,100,74,255),width=12); q=premul(im.resize((220,280),Image.LANCZOS)); z=np.zeros((400,340,4),F); z[60:340,60:280]=q
    if on: g=cv2.GaussianBlur(z[...,3],(0,0),24)[...,None]*np.array([1.,.72,.22,.0],F)*.95; z=np.maximum(z,0); z=g*(1-z[...,3:])+z
    k=oro(('?',),'anton',190,stroke=8,extr=7) if on else None
    if on: pon3(z,k,170,206,.9)
    return z
def cuadro(im,t):
    d=t-G.T_CUADRO; X4=[165,415,665,915]; C=[(X4[i%4],1010+(i//4)*335) for i in range(8)]; yb=800; L=np.zeros((1920,1080),F); 
    for i,(x,y) in enumerate(C):   # lineas de luz que suben al cruce comun
        k=float(sm(d,.35+i*.05,.95+i*.05)); xx=x+(0 if i<4 else 125*(1 if i%4<2 else -1)); 
        if k>0:
            y0=y-150; y1=yb; pts=[(x,y0),(x,y0-14),(xx,y0-14),(xx,y1)] if i>=4 else [(x,y0),(x,y1)]; q=np.array(pts,float); sg=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; e=sg[-1]*k; p=[q[0]]
            for j in range(1,len(q)):
                if sg[j]<=e: p.append(q[j])
                else: u=(e-sg[j-1])/(sg[j]-sg[j-1]); p.append(q[j-1]+(q[j]-q[j-1])*u); break
            cv2.polylines(L,[np.round(np.array(p)*16).astype(np.int32)],False,1.,5,cv2.LINE_AA,4)
    k=float(sm(d,.8,1.25)); 
    if k>0: cv2.line(L,(int(540-425*k),yb),(int(540+425*k),yb),1.,8,cv2.LINE_AA)
    for i,x in enumerate(X4):
        k=float(sm(d,1.1+i*.08,1.4+i*.08))
        if k>0: cv2.line(L,(x,yb),(x,int(yb-70*k)),1.,8,cv2.LINE_AA)
    g=cv2.resize(cv2.GaussianBlur(cv2.resize(L,(270,480),interpolation=3),(0,0),4),(1080,1920))[...,None]; im=np.clip(im+g*np.array([1.,.62,.15],F)*1.5,0,1); im=im*(1-L[...,None])+np.array([1.,.88,.52],F)*L[...,None]
    for i,(x,y) in enumerate(C):
        e=d-.04-i*.05
        if e>0: pon(im,carta(G.ORD[i]),x,y,aparece(e,.22),min(1,e*9))
    for i,x in enumerate(X4):
        e=d-.15-i*.04
        if e>0: pon(im,plaza_vacia(0),x,590,aparece(e,.22),min(1,e*9))
        e=t-(58.62+i*.17)
        if e>0: pon(im,plaza_vacia(1),x,590,(aparece(e,.2))*(1+.02*sin(t*5+i)),min(1,e*10))
    e=d-.1
    if e>0: pon(im,oro(('LOS 4 MÁS FUERTES',),'anton',104,stroke=8,extr=7),540,330,aparece(e,.2),min(1,e*8))
    return im
def textos(s,im,t,n,a,b):
    if n=='america': titulo(im,t)
    if n in G.T0: pueblo(im,n,t)
    if n=='fila':
        al=min(1,(t-a-.12)*6) if t>a+.12 else 0
        for i in range(8): cont(im,s,i,t,al)
        if t>53.5: d=t-53.5; pon(im,etiqueta('Ejemplo',46,(255,255,255),(30,16,8,215),st=0,pad=26),540,292,aparece(d,.2),min(1,d*8)); pon(im,etiqueta('LA VOTACIÓN AÚN NO EMPIEZA',28,(255,232,170),st=5),540,356,1.,min(1,max(d-.15,0)*6))
    if n=='final':
        d=t-62.1; e=float(1-sm(t,G.T_LOGO-.05,G.T_LOGO+.2))
        if d>0: q=oro(('¿QUÉ PUEBLO','GANA?'),'anton',180,.94,stroke=12,extr=11); pon(im,brillo(q,((d-.3)%2.2)/.8),540,360,(1+.9*(1-min(d/.15,1))**2)*(1+.004*d),min(1,d*12)*e)
        d=t-G.T_LOGO
        if d>0:
            im*=F(1-sm(d,.0,.5)); 
            if d>.42:
                e=d-.42; g=np.exp(-(((np.mgrid[:1920:4,:1080:4][1]-540)/520.)**2+((np.mgrid[:1920:4,:1080:4][0]-900)/420.)**2)).astype(F); im+=cv2.resize(g,(1080,1920))[...,None]*np.array([.34,.15,.03],F)*min(1,e*2); q=oro(('FRENTES','DP'),'anton',300,.94,stroke=14,extr=14); pon(im,brillo(q,(e-.25)/.8),540,900,(1+.7*(1-min(e/.18,1))**2)*(1+.012*e),min(1,e*8)); im*=F(1-sm(t,G.TF-.3,G.TF-.02))
    subtitulos(im,t,1610 if n=='cuadro' else 1535 if n in G.T0 else 1440)
