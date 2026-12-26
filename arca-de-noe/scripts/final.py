"""Textos, subtitulos y transiciones sobre las tomas ya renderizadas -> cuerpo.mkv
python final.py foto <carpeta> t1 t2 ...   |   python final.py todo"""
import numpy as np,json,subprocess,sys,math,os,cv2
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tomas as K
from PIL import Image,ImageDraw,ImageFont,ImageFilter
WK='/home/user/work/';TD=WK+'tomas/';W,H,FPS=1080,1920,24;NF=round(K.FIN*FPS)
CREMA=(247,244,236);NOCHE=(14,26,43);ORO=(236,180,84);LINEA=(214,164,82)
def fuente(n,s,w=None):
    f=ImageFont.truetype(f'{WK}fonts/{n}.ttf',s)
    if w:f.set_variation_by_axes([w])
    return f
mont=lambda s,w=900:fuente('Mont',s,w)
ez=lambda a,b,t:(lambda u:u*u*(3-2*u))(min(1,max(0,(t-a)/(b-a))))
def rebote(u):    # entrada con pequeno rebote
    u=min(1,max(0,u));return 1+2.2*(u-1)**3+1.2*(u-1)**2
# ------------------------------------------------------------ capas de texto
def capa(img):    # RGBA PIL -> recorte premultiplicado
    a=np.asarray(img).astype(np.float32);b=img.getbbox();a=a[b[1]:b[3],b[0]:b[2]];al=a[...,3:]/255;return a[...,:3]*al,al,b[0],b[1]
def pegar(I,c,op=1.,dx=0,dy=0,esc=1.,centro=None):
    P,A,x,y=c
    if op<=0:return
    if abs(esc-1)>1e-3:
        cx,cy=centro or (x+P.shape[1]/2,y+P.shape[0]/2);P=cv2.resize(P,None,fx=esc,fy=esc,interpolation=cv2.INTER_LINEAR);A=cv2.resize(A,(P.shape[1],P.shape[0]),interpolation=cv2.INTER_LINEAR)[...,None];x=cx+(x-cx)*esc;y=cy+(y-cy)*esc
    x=int(round(x+dx));y=int(round(y+dy));x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+P.shape[1]),min(H,y+P.shape[0])
    if x1<=x0 or y1<=y0:return
    p=P[y0-y:y1-y,x0-x:x1-x];a=A[y0-y:y1-y,x0-x:x1-x];r=I[y0:y1,x0:x1];r[:]=r*(1-a*op)+p*op
def palabra(txt,f,col,borde,x,y,sombra=9):   # x,y = linea base izquierda
    im=Image.new('RGBA',(W,H),NOCHE+(0,));d=ImageDraw.Draw(im);d.text((x,y),txt,font=f,fill=NOCHE+(235,),anchor='ls',stroke_width=borde,stroke_fill=NOCHE+(235,));im=im.filter(ImageFilter.GaussianBlur(sombra));d=ImageDraw.Draw(im)
    d.text((x,y),txt,font=f,fill=NOCHE+(255,),anchor='ls',stroke_width=borde,stroke_fill=NOCHE+(255,));d.text((x,y),txt,font=f,fill=col+(255,),anchor='ls');return capa(im)
# ------------------------------------------------------------ subtitulos
WS=[(a+K.T0,b+K.T0,w) for a,b,w in json.load(open(WK+'words.json'))]
GR="""La *puerta*|de esta *arca*|se *cierra*|en *dos* *días,*|y tú todavía|estás *afuera.*|Mírala bien.|*Trescientos* *codos*|de largo,|*tres* *pisos*|y *una* *sola* *puerta.*|Son las medidas|que *Dios*|le dio a *Noé*|en *Génesis* *6.*|Los *animales*|ya están|*subiendo,*|de *dos* en *dos.*|El *cielo*|está *negro,*|el *mar*|está *bravo,*|pero adentro|todavía|hay *espacio.*|Y hay algo más.|En la entrada|hay un *libro*|*abierto.*|Es la *lista*|de los que|van a *subir,*|y está|en *blanco.*|Cada *nombre*|que ustedes|dejen aquí *abajo*|lo vamos|a *escribir*|en ese *libro.*|Y en *dos* *días,*|en el próximo|*video,*|los verás|*subir*|por la *rampa.*|Pero después,|como en *Génesis,*|la *puerta*|se *cierra.*|Esto es una|*dinámica,* claro.|*Ningún* comentario|*salva* a nadie.|Pero *Jesús*|sí dijo cuál|es la verdadera|*alegría,*|que tu *nombre*|esté *escrito*|en los *cielos.*|La *rampa*|está abajo.|La *puerta*|sigue *abierta.*|¿Quién *sube* *hoy?*|¿Tú *solo*|o con tu|*familia?*|*Sígueme* en|*Versículo*|*y* *Contexto,*|porque un|*versículo*|sin *contexto*|es solo|*media* *historia.*""".split('|')
SUB=[];i=0
for g in GR:
    ps=g.split();SUB.append([WS[i][0],WS[i+len(ps)-1][1],[(p.strip('*').replace('*',''),'*' in p,WS[i+k][0]) for k,p in enumerate(ps)]])
    for k,p in enumerate(ps):
        q=WS[i+k][2].strip('.,');z=p.replace('*','').strip('.,');assert q.lower()==z.lower() or (q,z)==('seis','6'),(q,z)
    i+=len(ps)
assert i==len(WS),(i,len(WS))
for k,s in enumerate(SUB):
    sig=SUB[k+1][0] if k+1<len(SUB) else 1e9;s[1]=min(sig-.035,s[1]+.45) if sig-s[1]<.6 else s[1]+.35
SUBY=[(0,57.3,335)]           # altura de la linea base por tramo
def suby(t):
    for a,b,y in reversed(SUBY):
        if a<=t<b:return y
_c={}
def subt(k):
    if k in _c:return _c[k]
    s=SUB[k];tam=104;y=suby(s[0]+.01)
    while True:
        f=mont(tam);sp=f.getlength(' ')*1.05;an=[f.getlength(p) for p,_,_ in s[2]];tot=sum(an)+sp*(len(an)-1)
        if tot<=900:break
        tam-=2
    x=(W-tot)/2;R=[]
    for (p,oro,t0),a in zip(s[2],an):R.append((palabra(p,f,ORO if oro else CREMA,11,x,y),t0,(x+a/2,y-tam*.35)));x+=a+sp
    _c[k]=R;return R
def subtitulos(I,t):
    for k,s in enumerate(SUB):
        if s[0]-.02<=t<s[1]:
            fin=min(1,(s[1]-t)/.07)
            for c,t0,ce in subt(k):
                u=(t-t0+.03)/.13
                if u>0:pegar(I,c,min(1,u*1.6)*fin,0,(1-min(1,u))*14,.86+.14*rebote(u),ce)
# ------------------------------------------------------------ textos grandes
def linea_c(txt,f,col,y,borde=14,sombra=16):
    x=(W-f.getlength(txt))/2;return palabra(txt,f,col,borde,x,y,sombra)
T1=[linea_c('SE CIERRA',mont(150),CREMA,585),linea_c('EN 2 DÍAS',mont(172),ORO,755)]
T7=[linea_c('LA LISTA ESTÁ',mont(96),CREMA,505,11),linea_c('EN BLANCO',mont(136),ORO,632,13)]
T11=[linea_c('¿QUIÉN',mont(140),CREMA,520),linea_c('SUBE HOY?',mont(156),ORO,672)]
def grande(I,L,t,a,b,golpes=(0,.14)):
    for c,g in zip(L,golpes):
        u=(t-a-g)/.20
        if u>0 and t<b:pegar(I,c,min(1,u*2)*min(1,(b-t)/.18),0,0,(1.28-.28*min(1,1-(1-min(1,u))**3))*(1+.022*(t-a)),(W/2,c[3]+c[0].shape[0]/2))
def cita(txt,y,tam=46):
    f=fuente('Garamond',tam,700) if False else mont(tam,700);l=f.getlength(txt);im=Image.new('RGBA',(W,H),NOCHE+(0,));d=ImageDraw.Draw(im);x=(W-l)/2;d.rounded_rectangle((x-34,y-tam*.95,x+l+34,y+tam*.42),18,fill=NOCHE+(205,));d.line((x-10,y+tam*.66,x+l+10,y+tam*.66),fill=LINEA+(255,),width=3);d.text((x,y),txt,font=f,fill=ORO+(255,),anchor='ls');return capa(im)
C79=cita('Génesis 7:9',455);C716=cita('Génesis 7:16',455)
def aclaracion():
    f=mont(40,700);L=['Dinámica educativa:','comentar no da salvación'];im=Image.new('RGBA',(W,H),NOCHE+(0,));d=ImageDraw.Draw(im);w=max(f.getlength(x) for x in L);x=(W-w)/2;d.rounded_rectangle((x-36,412,x+w+36,540),18,fill=NOCHE+(215,),outline=LINEA+(255,),width=3)
    for k,l in enumerate(L):d.text((W/2,463+k*50),l,font=f,fill=CREMA+(255,),anchor='ms')
    return capa(im)
ACL=aclaracion()
def fijo(I,c,t,a,b,dy=16):
    if a<=t<b:u=ez(a,a+.25,t);pegar(I,c,u*min(1,(b-t)/.2),0,(1-u)*dy)
# ------------------------------------------------------------ etiquetas de la escena 2
def etiqueta(txt,tam=66):
    f=mont(tam);l=f.getlength(txt);return palabra(txt,f,ORO,9,(W-l)/2,900,10),l
E300,E3,E1=etiqueta('300 CODOS'),etiqueta('3 PISOS'),etiqueta('1 SOLA PUERTA',62)
def trazo(I,pts,u,op=1.,g=4):   # linea dorada que se dibuja
    if u<=0 or op<=0:return
    p=np.array(pts,float);d=np.hypot(*np.diff(p,axis=0).T);L=d.sum()*min(1,u);q=[p[0]]
    for k,dd in enumerate(d):
        if L<=0:break
        q.append(p[k]+(p[k+1]-p[k])*min(1,L/dd));L-=dd
    q=np.int32(np.round(np.array(q)*8));M=np.zeros((H,W),np.uint8);cv2.polylines(M,[q],False,255,g+7,cv2.LINE_AA,3);S=cv2.GaussianBlur(M,(0,0),4);N=np.zeros((H,W),np.uint8);cv2.polylines(N,[q],False,255,g,cv2.LINE_AA,3)
    y0,y1=max(0,int(p[:,1].min())-30),min(H,int(p[:,1].max())+30);r=I[y0:y1].astype(np.float32);s=S[y0:y1,:,None]/255*.6*op;n=N[y0:y1,:,None]/255*op;r=r*(1-s)+np.array(NOCHE)*s;r=r*(1-n)+np.array((240,192,104))*n;I[y0:y1]=r
def rot(I,e,cx,y,u):   # rotulo centrado en cx, linea base y
    (P,A,x,yy),l=e;cx=min(max(cx,l/2+50),W-l/2-50);pegar(I,(P,A,x+cx-W/2,yy+y-900),min(1,u*2),0,(1-min(1,u))*12,.9+.1*rebote(u))
ETI=None
def etiquetas(I,t,f):
    global ETI
    if ETI is None:ETI={int(k):v for k,v in json.load(open(TD+'etiquetas.json')).items()}
    if f not in ETI:return
    q=ETI[f];cl=lambda p:(min(max(p[0],40),W-40),p[1])
    a,b=6.28,7.62
    if a<t<b:
        op=min(1,(b-t)/.15);u=ez(a,a+.45,t);A,B=cl(q[0]),cl(q[1]);y=-34;A=(A[0],A[1]+y);B=(B[0],B[1]+y);trazo(I,[(A[0],A[1]+18),(A[0],A[1]-18)],u*3,op);trazo(I,[A,B],u,op)
        if u>.95:trazo(I,[(B[0],B[1]+18),(B[0],B[1]-18)],1,op)
        rot(I,E300,(A[0]+B[0])/2,min(A[1],B[1])-52,(t-a-.12)/.2)
    a,b=7.64,8.58
    if a<t<b:
        op=min(1,(b-t)/.12);P=[cl(p) for p in q[2:5]];lado=P[0][0]
        for k,p in enumerate(P):
            u=ez(a+k*.11,a+k*.11+.22,t);trazo(I,[(p[0]-70,p[1]),(p[0]+70,p[1])],u,op,5)
        yt=min(p[1] for p in P);trazo(I,[(P[0][0],P[0][1]),(P[0][0],yt-70)],ez(a,a+.35,t),op,3);rot(I,E3,lado,yt-96,(t-a-.1)/.2)
    a,b=8.62,9.74
    if a<t<b:
        op=min(1,(b-t)/.12);D=cl(q[5]);u=ez(a,a+.35,t);top=(D[0],D[1]-20);ap=(D[0],max(D[1]-330,600));trazo(I,[ap,top],u,op);rot(I,E1,D[0],ap[1]-26,(t-a-.1)/.2)
        if u>.9:cv2.circle(I,(int(D[0]),int(D[1]-20)),9,(240,192,104),-1,cv2.LINE_AA)
# ------------------------------------------------------------ transiciones
q=np.random.default_rng(5)
def nubes(s,seed,w=W,h=H):     # ruido periodico (sin costuras al desplazarlo)
    r=np.random.default_rng(seed);x=np.zeros((h//2,w//2),np.float32);k=0
    while k<5:
        nx=max(2,s*2**k);ny=max(2,round(nx*h/w));g=np.pad(r.random((ny,nx)).astype(np.float32),2,mode='wrap');Y,X_=np.mgrid[0:h//2,0:w//2].astype(np.float32);x+=cv2.remap(g,X_/(w//2)*nx+2,Y/(h//2)*ny+2,cv2.INTER_CUBIC)/2**k;k+=1
    x=cv2.resize(x,(w,h));return (x-x.min())/(x.max()-x.min())
N1=nubes(5,1);N2=nubes(9,2);NF1=nubes(26,3)
from scipy.ndimage import uniform_filter1d
cort=q.random((H*2,W)).astype(np.float32)**22;cort=uniform_filter1d(cort,121,axis=0,mode='wrap');cort=cort/np.percentile(cort,99.6);cort=np.clip(cort,0,1);cort=cv2.GaussianBlur(cort,(3,1),0)
def mezcla_(A,B,u):return A.astype(np.float32)*(1-u)+B.astype(np.float32)*u
def t_lluvia(A,B,u,f):     # cortina densa: tapa a mitad de camino
    e=1-abs(2*u-1);e=e*e*(3-2*e);C=mezcla_(A,B,ez(.36,.64,u));k=int(3+e*150)|1;C=cv2.blur(C,(1+2*int(e*4),k));s=cort[(np.arange(H)-f*210)%(2*H)];s2=np.roll(cort,377,1)[(np.arange(H)-f*330)%(2*H)];v=(.55*s+.45*s2)[...,None]*e
    return C*(1-.52*e)+np.array((26,42,66))*.6*e+np.clip(v*1.5-.35*e,0,1)*np.array((128,156,194))
def t_rayo(A,B,u,f):       # fogonazo azulado, nunca blanco total
    e=math.exp(-((u-.42)/.20)**2);C=mezcla_(A,B,ez(.30,.52,u));g=.55+.45*N1[...,None];return C*(1-.45*e)+C*g*e*1.0+g*np.array((108,136,176))*e*.92
def t_ola(A,B,u,f):        # masa de agua que cruza de abajo hacia arriba, con espuma y desenfoque de movimiento
    x=np.arange(W);bor=lambda s:130*np.sin(x/W*3.4+s)+40*np.sin(x/W*11+s*2+f*.25);Y=np.arange(H)[:,None]
    top=(H+300-(H+800)*ez(0,.54,u))+bor(.4)+(NF1[(f*37)%H]-.5)*190;bot=(H+420-(H+900)*ez(.46,1,u))+bor(2.1)+(NF1[(f*53+700)%H]-.5)*260
    a=np.clip((Y-top)/70,0,1)*np.clip((bot-Y)/150,0,1);C=(A if u<.5 else B).astype(np.float32)
    n=np.roll(N2,(-f*150)%H,0);n3=np.roll(NF1,(-f*170)%H,0);d=np.clip((Y-top)/1000,0,1)[...,None];agua=(np.array((24,74,92))*(1-d)+np.array((8,24,42))*d)*(.45+1.1*n[...,None])
    fo=np.exp(-np.maximum(0,Y-top)/170)+.75*np.exp(-np.maximum(0,bot-Y)/220);m=np.clip((fo*.9+n3*1.1+n*.5-1.12)*2.,0,.92);agua=agua*(1-m[...,None])+np.array((150,174,196))*m[...,None]
    P=np.dstack([agua*a[...,None],a]).astype(np.float32);P=cv2.blur(cv2.blur(P,(1,75)),(1,45));P=P*.8+np.dstack([agua*a[...,None],a])*.2;O=C*(1-P[...,3:])+P[...,:3]
    got=(np.roll(NF1,(f*331)%H,0)>.74)*np.clip(1-np.abs(Y-top+120)/330,0,1);got=cv2.blur(got.astype(np.float32),(1,41))[...,None]*.55;return O*(1-got)+np.array((170,190,210))*got
def t_llama(A,B,u,f):      # la llama de una vela cruza el objetivo desenfocada
    cx=-500+u*(W+1000);Y,Xx=np.mgrid[0:H,0:W].astype(np.float32);oy=np.roll(N1,(-f*60)%H,0);x=(Xx-cx-(oy-.5)*300*(1-Y/H))/560;y=(Y-1120)/1500;r=np.sqrt(x*x+np.where(y<0,(y*1.0)**2,(y*1.35)**2));a=np.clip(1.28-r,0,1);a=(a*a*(3-2*a))
    k=np.clip((cx+80-Xx)/420+.5,0,1);k=(k*k*(3-2*k))[...,None];C=A*(1-k)+B*k;hot=np.clip(1.0-r*1.35,0,1)[...,None];col=np.array((196,92,22))*(1-hot)+np.array((250,190,96))*hot;a=(a*.93)[...,None];g=np.exp(-r*1.5)[...,None]*.30;return C*(1-a)+col*a+np.array((210,110,36))*g*(1-a)
def t_pagina(A,B,u,f):     # la toma anterior se dobla y pasa como hoja de papel
    e=u*u*(3-2*u);R=130;Xx=np.arange(W,dtype=np.float32);Y=np.arange(H,dtype=np.float32)[:,None];fold=(W+R+60)-e*(W+2*R+520)+(Y-H/2)*.16;d=Xx-fold      # pliegue avanza hacia la izquierda
    O=B.astype(np.float32).copy();s=np.clip(d/R,-1,1);sh=np.where(d>0,np.exp(-np.maximum(0,d-R*.8)/170),0)*.62*(1-u**4);O*=1-sh[...,None]
    plano=(d<=0)[...,None];O=np.where(plano,A.astype(np.float32),O)
    # reverso de la hoja: cilindro + solapa sobre la parte plana
    dd=np.where((d>0)&(d<R),1,0);th=np.arcsin(np.clip(d/R,0,1));fr=A.astype(np.float32)
    mx=(fold+R*th).astype(np.float32);my=np.broadcast_to(Y,(H,W)).astype(np.float32);cara=cv2.remap(fr,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);vis=(dd>0)&(mx<W);O=np.where(vis[...,None],cara*(1-.55*(s[...,None]**2)),O)
    ori=np.where(d>0,fold+R*(np.pi-th),fold+R*np.pi-d);sol=(ori<W)&(d<R);papel=np.array((226,204,160))*(.80+.22*NF1[...,None]);luz_=np.where(d>0,.40+.60*np.cos(np.clip(d/R,0,1)*1.35),1.0-.34*np.exp(-np.maximum(0,-d)/240)*0-.0);pr=papel*luz_[...,None]*(.62+.12*np.clip(-d/500,0,1)[...,None])
    so=np.clip(1-(ori-W)/90,0,1)*(ori>=W)*(d<=0)*.45;O*=1-so[...,None];return np.where(sol[...,None],pr,O)
TI={'lluvia':(t_lluvia,7,7),'rayo':(t_rayo,3,6),'ola':(t_ola,7,7),'llama':(t_llama,6,6),'pagina':(t_pagina,0,11)}
TRANS=dict(zip([q_['n'] for q_ in K.TOMAS][1:],['lluvia','rayo','pagina','llama','pagina','lluvia','ola','lluvia','ola','llama','pagina','llama','pagina','lluvia','ola','lluvia','rayo','llama','pagina','rayo','ola','pagina','llama']))
# ------------------------------------------------------------ lectura de tomas
RG=[(q_['n'],math.ceil(q_['a']*24-1e-6),math.ceil(min(q_['b'],K.FIN)*24-1e-6)) for q_ in K.TOMAS]
class Lector:
    def __init__(s,n,f0,desde=0):
        s.f=f0+desde;s.p=subprocess.Popen(['ffmpeg','-v','error']+(['-ss',f'{desde/24:.5f}'] if desde else [])+['-i',TD+n+'.mkv','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE);s.ult=None
    def lee(s):
        b=s.p.stdout.read(W*H*3)
        if len(b)==W*H*3:s.ult=np.frombuffer(b,np.uint8).reshape(H,W,3);s.f+=1
        return s.ult
def un(n,i):   # un cuadro suelto
    b=subprocess.run(['ffmpeg','-v','error','-i',TD+n+'.mkv','-vf',f'select=eq(n\\,{i})','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout;return np.frombuffer(b,np.uint8).reshape(H,W,3)
def zoom(I,z):return I if z<=1.0005 else cv2.warpAffine(I,np.float32([[z,0,W/2*(1-z)],[0,z,H/2*(1-z)]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def base(f,get):
    """cuadro sin textos; get(indice_toma,cuadro) devuelve imagen (recorta a los limites de la toma)"""
    k=next(j for j,(n,a,b) in enumerate(RG) if a<=f<b)
    for j in(k,k+1):
        if 0<j<len(RG):
            c=RG[j][1];fn,pre,post=TI[TRANS[RG[j][0]]]
            if c-pre<=f<c+post:
                u=(f-(c-pre)+.5)/(pre+post);return np.clip(fn(zoom(get(j-1,f),1+max(0,f-c+1)*.0035),get(j,f),u,f-c+pre),0,255).astype(np.uint8)
    return get(k,f).copy()
def textos(I,f):
    t=f/24
    if t<3.3:grande(I,T1,t,.30,3.22,(0,.18))
    if 5.35<=t<9.8:etiquetas(I,t,f)
    fijo(I,C79,t,13.36,15.40);fijo(I,C716,t,34.35,36.5);fijo(I,ACL,t,36.95,39.95)
    grande(I,T7,t,24.72,25.84,(0,.36));grande(I,T11,t,47.98,50.55,(0,.22))
    subtitulos(I,t)
    if t>56.6:I[:]=(I*(1-ez(56.62,57.12,t))).astype(np.uint8)
    return I
if __name__=='__main__':
    if sys.argv[1]=='foto':
        def get(j,f):n,a,b=RG[j];return un(n,min(max(f,a),b-1)-a)
        for t in map(float,sys.argv[3:]):f=int(round(t*24));cv2.imwrite(f'{sys.argv[2]}/f_{t:05.2f}.png',textos(np.ascontiguousarray(base(f,get)),f)[...,::-1])
    else:
        L={};PRI={}
        def get(j,f):
            n,a,b=RG[j]
            if j not in L:L[j]=Lector(n,a);L[j].lee()
            while L[j].f-1<min(f,b-1):L[j].lee()
            return L[j].ult
        out=WK+'cuerpo.mkv';ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','6','-pix_fmt','yuv444p',out],stdin=subprocess.PIPE)
        for f in range(NF):
            ff.stdin.write(textos(np.ascontiguousarray(base(f,get)),f).tobytes())
            for j in [j for j in L if RG[j][2]+14<f]:L[j].p.kill();L[j].p.wait();del L[j]
            if f%200==0:print(f,NF,flush=True)
        ff.stdin.close();ff.wait();print('cuerpo listo',ff.returncode)
