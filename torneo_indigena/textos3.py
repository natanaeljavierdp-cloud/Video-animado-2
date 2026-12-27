"""Textos de la version 3: subtitulos arriba al centro, banderas al lado, nombre del pueblo abajo"""
from especial_np import *
import rotulos as RO
YS=205
def textos(s,im,t,n,a,b):
    if n=='america': titulo3(im,t)
    if n in G.T0: pueblo3(im,n,t)
    if n=='fila':
        al=min(1,(t-a-.12)*6) if t>a+.12 else 0
        for i in range(8): cont(im,s,i,t,al)
        if t>53.5: d=t-53.5; pon(im,etiqueta('Ejemplo',44,(255,255,255),(30,16,8,215),st=0,pad=26),540,330,aparece(d,.2),min(1,d*8))
    if n=='final':
        d=t-62.1; k=float(sm(t,64.55,64.75)); e=1-k
        if d>0 and e>0: q=oro(('¿QUÉ PUEBLO','GANA?'),'anton',180,.94,stroke=12,extr=11); pon(im,brillo(q,((d-.3)%2.2)/.8),540,1500,(1+.9*(1-min(d/.15,1))**2)*(1+.004*d),min(1,d*12)*e)
        d=t-64.70; e=float(1-sm(t,G.T_LOGO-.05,G.T_LOGO+.2))
        if d>0: q=oro(('ESCRIBE TU PUEBLO','O TU PAÍS'),'anton',150,.94,stroke=11,extr=10); pon(im,brillo(q,(d-.3)/.8),540,1500,min(1,930/q.shape[1])*(1+.8*(1-min(d/.15,1))**2)*(1+.004*d),min(1,d*12)*e)
        d=t-G.T_LOGO
        if d>0:
            im*=F(1-sm(d,.0,.5)); 
            if d>.42:
                e=d-.42; g=np.exp(-(((np.mgrid[:1920:4,:1080:4][1]-540)/520.)**2+((np.mgrid[:1920:4,:1080:4][0]-900)/420.)**2)).astype(F); im+=cv2.resize(g,(1080,1920))[...,None]*np.array([.34,.15,.03],F)*min(1,e*2); q=oro(('FRENTES','DP'),'anton',300,.94,stroke=14,extr=14); pon(im,brillo(q,(e-.25)/.8),540,900,(1+.7*(1-min(e/.18,1))**2)*(1+.012*e),min(1,e*8)); im*=F(1-sm(t,G.TF-.3,G.TF-.02))
    RO.subtitulos(im,t,YS)
def titulo3(im,t):
    d=t-11.0
    if d<0 or t>16.6: return
    e=float(1-sm(t,16.28,16.50)); s=(1+.8*(1-min(d/.16,1))**2)*(1+.006*d); q=oro(('TORNEO','DE LOS PUEBLOS','INDÍGENAS'),'cinzel',118,.98,stroke=9,extr=8); pon(im,brillo(q,(d-.2)/.8),540,345,s*min(1,930/q.shape[1]),min(1,d*7)*e)
    for t0,tx,y in ((13.92,'8 PUEBLOS.',1330),(15.16,'1 GANADOR.',1480)):
        d=t-t0
        if d>0: q=oro((tx,),'anton',128,stroke=8,extr=7); pon(im,brillo(q,(d-.1)/.5),540,y,aparece(d,.18)*(1+.01*d),min(1,d*10)*e)
def pueblo3(im,n,t):
    a,b=G.TH[n]-.02,G.FIN[n]; e=min(1,(b-t)*12)
    if t>=a: d=t-a; s=1+1.0*(1-min(d/.13,1))**2 if d<.13 else 1+.035*sin((d-.13)*30)*exp(-(d-.13)*11)+.006*d; pon(im,brillo(nombre(n),(d-.15)/.55),540,1555,s*.80,min(1,d*14)*e)
    B=RO.BD[n]; m=len(B); w=184; gap={'taino':310,'maya':205}.get(n,230); x0=540+{'taino':35,'maya':75}.get(n,0)-gap*(m-1)/2+(150 if n=='mapuche' else 0)
    for i,(c,tx) in enumerate(B):
        d=t-RO.TB[c]+.03
        if d<0: continue
        s=aparece(d,.2); q=bandera(c,int(t*24+i*13)%48); y=375; pon(im,q,x0+i*gap,y,s*w/q.shape[1]*1.22,min(1,d*10)*e)
        if n=='caribe' and t>RO.T_ANT: continue
        pon(im,etiqueta(tx,25,st=5),x0+i*gap,y+w*.40+16,min(s,1.),min(1,d*8)*e)
    if n=='caribe' and t>RO.T_ANT: d=t-RO.T_ANT; pon(im,etiqueta('Venezuela y Antillas Menores',38,(255,226,120),st=7),540,375+w*.40+20,aparece(d,.2),min(1,d*8)*e)
    d=t-a-.42
    if d>0: pon(im,chapa(1),540,1690+(1-min(d/.25,1))**2*60,aparece(d,.22)*.80,min(1,d*7)*e)
