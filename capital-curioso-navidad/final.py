import sys,os,time,subprocess,math,json;sys.path.insert(0,'src')
import numpy as np,cv2
from maplib import *
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2);FPS=30;END=65.43
sm=lambda x,a,b:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
def back(u):u=min(1,max(0,u));c=1.4;return 1+(c+1)*(u-1)**3+c*(u-1)**2
def F(n,s):return ImageFont.truetype(f'assets/fonts/Poppins-{n}.ttf',s)
# ---------- camaras de mapa
KEYS={'intro':[(-.3,-80,19,70,30,-14),(1.,-78,14,62,31,-10),(2.1,-75,6,54,34,-6),(2.6,-75,5,60,31,-4),(4.4,-76,5,98,32,-13),(6.6,-68,-7,122,36,4),(8.7,-68,-6,150,24,16),(9.45,-76,6,90,25,2),(10.4,-75,8,6,5,0)],
'co':[(15.9,-76,-2,70,20,-10),(16.46,-74.5,3,36,30,-2),(16.95,-73.6,4.0,28,34,6),(17.55,-74.05,4.7,3.2,10,10)],
've':[(21.5,-74.05,4.7,5,10,-10),(22.0,-69.8,7,29,30,0),(22.42,-66.8,7.6,26,34,6),(22.95,-66.9,10.4,3.2,10,12)],
'mx':[(27.7,-66.9,10.4,5,10,-8),(28.35,-84,15,64,28,-6),(28.8,-101,22,48,32,-3),(29.45,-99.1,19.4,3.6,10,6)],
'pr':[(34.5,-99.1,19.4,5,10,-6),(34.95,-84,19,50,28,2),(35.4,-66.7,18.0,9,34,-3),(35.7,-66.45,18.1,7,36,1),(36.15,-66.4,18.3,1.3,12,6)],
'rd':[(41.95,-66.4,18.3,1.6,10,-8),(42.75,-68.2,18.1,15,32,4),(43.7,-70.3,18.5,11.5,36,-1),(44.55,-70.2,18.7,9.6,38,8),(45.2,-69.9,18.5,1.3,12,14)],
'fin':[(53.05,-70,18.6,3,12,-6),(53.95,-81,14,92,30,-5),(56,-84,13.5,120,28,0),(58.6,-84,12.5,128,28,5),(60.4,-76,2,160,26,7),(65.6,-69,-5,188,30,-9)]}
def mk(K):
    K=np.array(K,float);K[:,3]=np.log(K[:,3]);return PchipInterpolator(K[:,0],K[:,1:]),K[0,0],K[-1,0]
KF={k:mk(v) for k,v in KEYS.items()}
def cam(seg,t):
    f,a,b=KF[seg];p=f(min(max(t,a),b));return Cam(p[0],p[1],math.exp(p[2]),p[3],p[4])
SEG=[('intro',0,10.2,'m'),('s_santa',10.2,16.15,'s'),('co',16.15,17.35,'m'),('s_col',17.35,21.75,'s'),('ve',21.75,22.75,'m'),('s_ven1',22.75,23.85,'s'),('s_ven2',23.85,27.95,'s'),('mx',27.95,29.25,'m'),('s_mex',29.25,34.7,'s'),('pr',34.7,35.95,'m'),('s_pr',35.95,42.2,'s'),('rd',42.2,45.0,'m'),('s_rd',45.0,53.3,'s'),('fin',53.3,99,'m')]
CITY=dict(co=(-74.05,4.7),ve=(-66.9,10.45),mx=(-99.13,19.4),pr=(-66.1,18.42),do=(-69.95,18.5))
NAME={'co':16.46,'ve':21.88,'mx':28.52,'pr':34.84,'do':43.72}
OUT={'co':18.95,'ve':24.35,'mx':30.95,'pr':37.5,'do':46.6}
HITS=[(2.1,26),(15.04,20),(27.27,20),(32.36,12),(55.95,24)]
G=(-75.,5.)
rs=np.random.RandomState(3);DU=rs.rand(70,6)
def dust(t):
    x=(DU[:,0]*1.2-.1+.03*np.sin(t*.7+DU[:,3]*6)+t*.012*(DU[:,4]-.5))%1.1*W;y=(DU[:,1]-t*.02*(.4+DU[:,2]))%1.*H;r=2+13*DU[:,5]**4;a=.32*(.4+.6*np.sin(t*1.1+DU[:,3]*6.28)**2)/(1+r*.12)
    return np.c_[x,y,np.zeros(70),r,a,a*.72,a*.4]
def arc(c,A,B,u0,u1,h=.2,n=60,z0=0,zB=0):
    A=np.array(A);B=np.array(B);L=np.hypot(*(B-A));u=np.linspace(u0,u1,n);p=A+(B-A)*u[:,None];z=h*L*4*u*(1-u)+zB*u;return c.proj(np.c_[p,z])
def draw(im,c,A,B,t,t0,t1,h=.22,col=RED,fade=1.,w=5,zB=0):
    u=sm(t,t0,t1)
    if u<=0 or fade<=0:return im
    x,y,z=arc(c,A,B,0,u,h,zB=zB);ok=z>.05
    if ok.sum()<2:return im
    P=np.clip(np.c_[x,y][ok],-6000,6000);l=np.zeros((H,W),np.uint8);cv2.polylines(l,[np.round(P*16).astype(np.int32)],False,255,w,cv2.LINE_AA,4)
    l=l.astype(np.float32)/255;d=np.zeros((H,W),np.uint8);x,y,z=arc(c,A,B,0,u,h,161,zB=zB);ph=int(t*40)%8
    for i in range(0,153):
        if (i-ph)%8<3 and z[i]>.05 and abs(x[i])<4000 and abs(y[i])<4000:cv2.line(d,(int(x[i]*16),int(y[i]*16)),(int(x[i+1]*16),int(y[i+1]*16)),255,max(2,w-2),cv2.LINE_AA,4)
    im=im+((blur(l,8)*2.2+blur(l,30)*2.)[...,None]*col*1.3+l[...,None]*(col*.9+.12)+d.astype(np.float32)[...,None]/255*.9)*fade
    im=np.ascontiguousarray(im,np.float32);hx,hy=P[-1];splat(im,np.ones((H,W),np.float32),np.array([[hx,hy,0,9,2.2*fade,2.*fade,1.9*fade],[hx,hy,0,30,.7*fade,.3*fade,.2*fade]],np.float32));return im
def glow(im,x,y,r,col):
    x0,x1,y0,y1=[int(v) for v in(max(0,x-3*r),min(W,x+3*r),max(0,y-3*r),min(H,y+3*r))]
    if x1<=x0 or y1<=y0:return
    yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32);im[y0:y1,x0:x1]+=np.exp(-((xx-x)**2+(yy-y)**2)/(r*r))[...,None]*np.array(col,np.float32)
GIFT=np.load('assets/gift.npy',mmap_mode='r');FL={k:np.load(f'assets/flags/{k}.npy',mmap_mode='r') for k in CITY}
def paste(im,sp,x,y,s,al=1.,rot=0,shadow=0):
    """sp premult RGBA float ; x,y centro ; s escala"""
    h,w=sp.shape[:2];A=cv2.getRotationMatrix2D((w/2,h/2),rot,s);A[:,2]+=[x-w/2,y-h/2]
    R=.75*s*max(h,w);x0,x1,y0,y1=[int(v) for v in(max(0,x-R),min(W,x+R),max(0,y-R),min(H,y+R))]
    if x1<=x0+1 or y1<=y0+1:return
    A[:,2]-=[x0,y0]
    if s<.7:sp=cv2.GaussianBlur(sp,(0,0),.35/s)
    q=cv2.warpAffine(sp,A,(x1-x0,y1-y0),flags=cv2.INTER_CUBIC if s>1 else cv2.INTER_LINEAR);q=np.clip(q,0,1)*al;v=im[y0:y1,x0:x1]
    if shadow:
        S=cv2.GaussianBlur(np.roll(q[...,3],(14,10),(0,1)),(0,0),14);v*=1-shadow*S[...,None]
    v*=1-q[...,3:];v+=q[...,:3]
def giftpos(t):
    u=min(t/2.1,1);z=21*(1-u**1.7);k=1-u
    if t>2.1:
        a=t-2.1;z=3.2*abs(math.sin(a*5.2))*math.exp(-a*3.2) if a<1.8 else 0
        z+=1.6
    else:z+=1.6
    return G[0]-4.5*k**1.2,G[1]+5*k**1.2,z
def mapf(seg,t):
    c=cam(seg,t);kw={};hl={}
    for k,n in NAME.items():
        s0=dict(co='co',ve='ve',mx='mx',pr='pr',do='rd')[k]
        if t>=n-.12:hl[k]=sm(t,n-.12,n+.12)*(1 if seg==s0 else .45)
    if seg=='intro':
        hl={};
        if t>2.1:
            wr=30*(t-2.1)**.85;kw=dict(wave=(G,wr),lights=1.,gold=1.)if wr<115 else dict(lights=1.,gold=1.)
    elif seg=='fin':
        hl={k:.45+.55*sm(t,53.5,54.1) for k in CITY};g=sm(t,58.7,60.6);kw=dict(lights=max(.02,g),gold=g)
        if t>55.95 and t<60:kw['wave']=((-84,14),34*(t-55.95)**.85);kw['lights']=1;kw['gold']=sm(t,55.95,57.5)
    im=np.ascontiguousarray(M.render(c,t,hl=hl,**kw),np.float32)
    if seg=='co':im=draw(im,c,(-88,34),CITY['co'],t,15.95,16.75)
    if seg=='ve':im=draw(im,c,CITY['co'],CITY['ve'],t,21.7,22.4)
    if seg=='mx':im=draw(im,c,CITY['ve'],CITY['mx'],t,27.95,28.85)
    if seg=='pr':im=draw(im,c,CITY['mx'],CITY['pr'],t,34.65,35.45)
    if seg=='rd':im=draw(im,c,CITY['pr'],CITY['do'],t,42.35,43.7,h=.3)
    if seg=='fin':
        C=(-84,14.);f=1-sm(t,57.6,58.9)
        for i,(k,p) in enumerate(CITY.items()):
            if f>0:im=draw(im,c,p,C,t,54.0+.08*i,55.92,h=.25,col=np.array([1.,.32,.22],np.float32),fade=f,w=6,zB=9)
        if t>55.9:
            x,y,_=c.proj([[C[0],C[1],9]]);e=math.exp(-(t-55.92)*2.6);pu=.35*(.7+.3*math.sin(t*9))*f;glow(im,x[0],y[0],60+260*sm(t,55.9,56.3),np.array([1.,.75,.5])*(1.3*e+pu));glow(im,x[0],y[0],34,np.array([1.5,1.3,1.1])*(e+pu))
            a=t-55.92;q=np.random.RandomState(9).rand(110,4)
            if a<1.6:
                an=q[:,0]*6.283;r=(120+620*q[:,1])*(1-math.exp(-a*3.2));b=(1-a/1.6)**1.5*1.6;Q=np.c_[x[0]+np.cos(an)*r,y[0]+np.sin(an)*r+140*a*a,np.zeros(110),2+4*q[:,2],np.full(110,b),b*(.35+.5*q[:,3]),b*.25*np.ones(110)];splat(im,np.ones((H,W),np.float32),Q.astype(np.float32))
    ga=0
    if seg=='intro':
        ga=1-sm(t,9.35,9.8);x,y,z=c.proj([giftpos(t)]);x,y,z=x[0],y[0],z[0];s=FPX*8.2/z/360
        if t<2.6:
            q=np.random.RandomState(4).rand(260,5);a=q[:,0]*.75;tt=t-a;ok=(tt>-.6)&(tt<2.1);P=np.array([giftpos(max(v,-.55)) if v>0 else (G[0]-4.5*(1-v/2.1)**1.2,G[1]+5*(1-v/2.1)**1.2,22.6+14*-v) for v in tt]);P[:,0]+=(q[:,1]-.5)*(1.+5*a);P[:,1]+=(q[:,2]-.5)*(1.+5*a);X,Y,Z=c.proj(P);b=(1-a/.75)**1.3*1.5*(1-sm(t,2.1,2.6))*(.6+.4*np.sin(t*20+q[:,3]*40))
            ok&=Z>1;Q=np.c_[X,Y,np.zeros(260),np.clip(FPX*.16/np.maximum(Z,1)*(.5+q[:,4]),2,16),b,b*.72,b*.34][ok];splat(im,np.ones((H,W),np.float32),Q.astype(np.float32))
        glow(im,x,y,190*s+30,np.array([1.,.62,.25])*.42*ga)
        if t>2.08:
            e=math.exp(-(t-2.08)*3);gx,gy,_=c.proj([[G[0],G[1],0]]);glow(im,gx[0],gy[0],420,np.array([1.,.75,.45])*1.05*e)
            a=t-2.08;q=np.random.RandomState(8).rand(150,4)
            if a<1.5:
                an=q[:,0]*6.283;r=(80+560*q[:,1])*(1-math.exp(-a*3.4));b=(1-a/1.5)**1.4*1.7;Q=np.c_[gx[0]+np.cos(an)*r,gy[0]+np.sin(an)*r*.6-260*a*q[:,2]+330*a*a,np.zeros(150),2+5*q[:,2],np.full(150,b),b*(.4+.4*q[:,3]),b*.3*np.ones(150)];splat(im,np.ones((H,W),np.float32),Q.astype(np.float32))
    splat(im,np.ones((H,W),np.float32),dust(t).astype(np.float32));im=finish(np.maximum(im,0))
    if ga>0:
        sq=1-.16*math.exp(-(t-2.1)*7)*math.cos((t-2.1)*22) if t>2.1 else 1
        paste(im,np.asarray(GIFT[int(t*(55 if t<2.1 else 22))%90],np.float32)/255,x,y,s*sq,ga,rot=20*math.sin(t*3)*(1-sm(t,1.8,2.1)))
    return im
# ---------- escenas 3D
class Sc:
    def __init__(s,n):s.n=n;s.a,s.b=map(float,open(f'out/{n}.rng').read().split());s.p=None;s.i=-9;s.N=round((s.b-s.a)*30)
    def get(s,t):
        i=min(max(round((t-s.a)*30),0),s.N-1)
        if i==s.i:return s.f.copy()
        if s.p is None or i<s.i or i>s.i+6:
            if s.p:s.p.kill();s.p.wait()
            s.p=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{max(0,i/30-.005):.4f}','-i',f'out/{s.n}.mkv','-f','rawvideo','-pix_fmt','rgb48le','-'],stdout=subprocess.PIPE);s.i=i-1
        while s.i<i:
            b=s.p.stdout.read(W*H*6);s.i+=1
            if len(b)==W*H*6:s.f=np.frombuffer(b,np.uint16).reshape(H,W,3).astype(np.float32)/65535
        return s.f.copy()
SC={}
def src(sg,t):
    if sg[3]=='m':return mapf(sg[0],t)
    if sg[0]=='s_rd' and t>=47.2:sg=('s_rdB',)
    if sg[0] not in SC:
        while not os.path.exists(f'out/{sg[0]}.rng') and sys.argv[1]=='render':time.sleep(3)
        if not os.path.exists(f'out/{sg[0]}.rng'):return np.full((H,W,3),.25,np.float32)
        SC[sg[0]]=Sc(sg[0])
    return SC[sg[0]].get(t)
def zoomb(im,z,b):
    A=cv2.getRotationMatrix2D((W/2,H/2),0,z);o=cv2.warpAffine(im,A,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) if abs(z-1)>1e-3 else im
    for k in(8,4,2,1):
        s=1+b*k/8
        if b>.004:o=.5*o+.5*cv2.warpAffine(o,cv2.getRotationMatrix2D((W/2,H/2),0,s),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return o
D=.17
def base(t):
    for i,s in enumerate(SEG):
        if s[1]<=t<s[2]:break
    im=None
    for j,b in((i,s[1]),(i+1,s[2])):
        if 0<j<len(SEG) and abs(t-b)<D:
            A,B=SEG[j-1],SEG[j];u=(t-b+D)/(2*D);m=sm(u,.25,.75);q=1-abs(2*u-1);a=zoomb(src(A,t),1+.35*u*u,.30*q) if m<1 else 0;c=zoomb(src(B,t),1+.22*(1-u)**2,.30*q) if m>0 else 0
            im=a*(1-m)+c*m;im=im*(1+.22*q)+.03*q
    return src(s,t) if im is None else im
# ---------- textos
def card(lines,kick=None,size=92,red=()):
    S=2;f=[F('Black',(size if isinstance(size,int) else size[i])*S) for i in range(len(lines))];fk=F('Bold',34*S)
    wd=[g.getlength(l) for g,l in zip(f,lines)];w=int(max(wd+[fk.getlength(kick)+20*S if kick else 0]))+(34+34+18)*S;hs=[int(g.size*1.06) for g in f];h=sum(hs)+(48*S if kick else 0)+44*S
    im=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,w-1,h-1),18*S,fill=(11,31,58,238));d.rounded_rectangle((0,0,w-1,h-1),18*S,outline=(120,150,185,90),width=2*S);d.rounded_rectangle((16*S,20*S,26*S,h-20*S),5*S,fill=(214,40,40,255));y=20*S
    if kick:d.text((46*S,y-4*S),kick,font=fk,fill=(150,176,208,255));y+=46*S
    for i,(l,g,hh) in enumerate(zip(lines,f,hs)):d.text((46*S,y+hh*.5),l,font=g,fill=(255,86,80,255) if i in red else (255,255,255,255),anchor='lm');y+=hh
    a=np.asarray(im.resize((w//S,h//S),Image.LANCZOS),np.float32)/255;a=a.copy();a[...,:3]*=a[...,3:];return a
def emoji(cta,s):
    e=Image.new('RGBA',(136,128),(0,0,0,0));ImageDraw.Draw(e).text((0,0),'👇',font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109),embedded_color=True);e=e.crop(e.getbbox());e=np.asarray(e.resize((int(e.width*s/e.height),s),Image.LANCZOS),np.float32)/255;e=e.copy();e[...,:3]*=e[...,3:];return e
CX,BY=500,1478   # centro x, borde inferior
TT=[(.2,3.2,card(['¿QUIÉN TRAE','LOS REGALOS?'],size=108)),(4.4,8.95,card(['¡FELIZ NAVIDAD!'],size=100)),(15.06,16.12,card(['¿SANTA CLAUS?','AQUÍ NO'],size=[88,112],red=(1,))),
(16.46,17.28,card(['COLOMBIA'],size=100)),(17.62,21.6,card(['EL NIÑO DIOS'],'COLOMBIA',100)),(21.88,22.66,card(['VENEZUELA'],size=100)),(22.72,23.75,card(['EL NIÑO JESÚS'],'VENEZUELA',100)),
(26.62,27.88,card(['¡A MISA','EN PATINES!'],'CARACAS',104)),(28.52,29.18,card(['MÉXICO'],size=100)),(31.42,34.6,card(['LAS POSADAS'],'MÉXICO',104)),(34.84,35.86,card(['PUERTO RICO'],size=100)),
(37.66,39.75,card(['FALTAN LOS','REYES MAGOS'],'PUERTO RICO',98)),(43.72,44.9,card(['REPÚBLICA','DOMINICANA'],size=100)),(49.35,51.45,card(['LA VIEJA BELÉN'],'REP. DOMINICANA',96)),(56.0,58.75,card(['¿CUÁL ES','LA MEJOR?'],size=108))]
CNT=[card([f'{n} '+('DÍA' if n==1 else 'DÍAS'),'DE FIESTA'],'MÉXICO',104) for n in range(1,10)]
SUBC=card(['A TODOS NUESTROS SEGUIDORES'],size=46);Q1=card(['¿QUÉ PAÍS TIENE LA','MEJOR NAVIDAD?'],size=[70,92])
c0=card(['ESCRIBE TU PAÍS'],size=70);EM=emoji(0,84)
CTA=np.zeros((c0.shape[0],c0.shape[1]+100,4),np.float32)
CTA=card(['ESCRIBE TU PAÍS \u2003 '],size=70);h0=CTA.shape[0];xE=int(46+F('Black',70).getlength('ESCRIBE TU PAÍS '))+6;ex=EM.shape[1];v=CTA[h0//2-42:h0//2+42,xE:xE+ex];v*=1-EM[...,3:];v+=EM
def put(im,c,t,a,b,cx=CX,by=BY):
    if not a<=t<b+.2:return
    u=(t-a)/.26;al=min(1,max(0,u*2.2))*(1-sm(t,b,b+.2));k=(.72+.28*back(u))*(1+.012*(t-a));k=min(k,1.09)
    k=min(k,(2*min(cx-28,968-cx+20))/c.shape[1]) if c.shape[1]*k>2*min(cx-28,988-cx) else k
    paste(im,c,cx,by-c.shape[0]/2+(1-min(1,max(0,u)))**2*60,k,al,shadow=.5)
def titles(im,t):
    for a,b,c in TT:
        if a==4.4:put(im,c,t,a,b,by=1390)
        else:put(im,c,t,a,b)
    put(im,SUBC,t,5.32,8.95,by=1484)
    if 29.45<=t<31.36:
        n=min(8,max(0,int((t-29.62)/.125)));put(im,CNT[n],t,29.45,31.2)
    put(im,Q1,t,60.35,65.3,by=1352);put(im,CTA,t,63.3,65.3,by=1484)
SCR="""¿Quién trae los regalos en Latinoamérica? Pero antes que nada, queremos desearles una feliz Navidad a todos nuestros seguidores, de parte de Capital Curioso, y gracias por estar aquí. Y ahora dime: ¿a tu casa llegó Santa Claus? Porque en media Latinoamérica, los regalos no los trae él. En Colombia los trae el Niño Dios. Nada de trineo: el mismísimo recién nacido. En Venezuela, el Niño Jesús. Y en Caracas hay una tradición que parece inventada: ¡ir a misa en patines! En México, la fiesta empieza nueve días antes, con las posadas: piñatas, velas y villancicos. En Puerto Rico, la Navidad no se acaba hoy. Todavía faltan los Reyes Magos, y los niños les dejan grama en una caja para los camellos. Pero eso no es todo. En República Dominicana, si los Reyes no te dejaron nada, todavía queda esperanza: después llega la Vieja Belén, con regalos para los niños que recibieron poco o nada. El mismo idioma, la misma fecha, y cada país jura que su Navidad es la mejor. Así que dilo sin miedo: ¿qué país celebra la mejor Navidad de Latinoamérica? ¿Y a ti, quién te traía los regalos?""".split()
WD=json.load(open('audio/words.json'));assert len(SCR)==len(WD)
REDW=set()
for ph in('Santa Claus?','Colombia','Niño Dios.','Venezuela,','Niño Jesús.','México,','Puerto Rico,','Reyes Magos,','República Dominicana,','Reyes','Vieja Belén,','Latinoamérica?','Latinoamérica,'):
    p=ph.split()
    for i in range(len(SCR)):
        if SCR[i:i+len(p)]==p:REDW|=set(range(i,i+len(p)))
fs=F('Black',80);SP=fs.getlength(' ')
def groups():
    G=[];g=[]
    for i,w in enumerate(SCR):
        nw=fs.getlength(w)
        if g and (len(g)>=4 or sum(fs.getlength(SCR[j])+SP for j in g)+nw>800):G.append(g);g=[]
        g.append(i)
        if w[-1] in ',.:?!':G.append(g);g=[]
    if g:G.append(g)
    # evita articulos/preposiciones huerfanas al final
    for a,b in zip(G,G[1:]):
        while len(a)>1 and SCR[a[-1]].lower() in('en','los','el','la','de','una','y','con','a','por','te','su','que','lo','las','o','para') and len(b)<4 and sum(fs.getlength(SCR[j])+SP for j in b)+fs.getlength(SCR[a[-1]])<=800:b.insert(0,a.pop())
    for a,b in zip(G,G[1:]):
        if SCR[a[-1]]=='Capital' and len(a)>1:b.insert(0,a.pop())
    return G
GR=groups()
def word(i):
    S=2;f=F('Black',80*S);t=SCR[i];p=22*S;w=int(f.getlength(t))+2*p;h=130*S;im=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(im);r=i in REDW
    d.text((p,h/2),t,font=f,fill=(6,14,28,255),stroke_width=(12 if r else 10)*S,stroke_fill=(6,14,28,255),anchor='lm')
    if r:d.text((p,h/2),t,font=f,fill=(255,255,255,255),stroke_width=5*S,stroke_fill=(255,255,255,255),anchor='lm')
    d.text((p,h/2),t,font=f,fill=(214,40,40,255) if r else (255,255,255,255),anchor='lm')
    a=np.asarray(im.resize((w//S,h//S),Image.LANCZOS),np.float32)/255;a=a.copy();a[...,:3]*=a[...,3:];return a
WC={}
def subs(im,t):
    for k,g in enumerate(GR):
        a=WD[g[0]][1];b=min(WD[g[-1]][2]+.45,WD[GR[k+1][0]][1] if k+1<len(GR) else 99)
        if a<=t<b:break
    else:return
    ww=[fs.getlength(SCR[j]) for j in g];tot=sum(ww)+SP*(len(g)-1);x=W/2-tot/2
    for j,w in zip(g,ww):
        if t>=WD[j][1]-.02:
            if j not in WC:WC[j]=word(j)
            u=(t-WD[j][1]+.02)/.13;paste(im,WC[j],x+w/2,272,.8+.2*back(u),min(1,.35+u*1.5),shadow=.35)
        x+=w+SP
def flags(im,t):
    for i,(k,n) in enumerate(NAME.items()):
        if n-.06<=t<OUT[k]+.35:
            u=back((t-n+.06)/.38);o=sm(t,OUT[k],OUT[k]+.35);f=np.asarray(FL[k][int(round((t-n+9)*30))%60],np.float32)/255
            paste(im,f,322-60*0-620*o,690+(1-u)*560,1.,min(1,(t-n+.06)/.08),rot=(1-u)*-9,shadow=.4)
    if t>58.95:
        POS=[(192,560),(500,560),(808,560),(346,842),(654,842)]
        for i,k in enumerate(['co','ve','mx','pr','do']):
            a=58.95+.17*i
            if t>a:
                u=back((t-a)/.4);f=np.asarray(FL[k][int(round((t+7)*30)+i*11)%60],np.float32)/255;paste(im,f,POS[i][0]+6,POS[i][1]+(1-u)*300+5*math.sin(t*1.6+i),.64,min(1,(t-a)/.12),shadow=.45)
R0=np.random.RandomState(1);GN=R0.randn(H+64,W+64).astype(np.float32)
def frame(t):
    im=np.ascontiguousarray(base(t),np.float32)
    for h,a in HITS:
        if 0<=t-h<.6:
            e=(t-h);d=a*math.exp(-e*8);z=1+.045*math.exp(-e*7);A=cv2.getRotationMatrix2D((W/2,H/2),.5*math.sin(e*70)*d/26,z+d*2.2/W);A[:,2]+=[d*math.sin(e*83),d*math.cos(e*71)];im=cv2.warpAffine(im,A,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT);im=im+.30*math.exp(-e*16)
    # oscurecido suave bajo subtitulos
    im=np.ascontiguousarray(np.clip(im,0,1),np.float32);flags(im,t);titles(im,t);subs(im,t)
    f=sm(t,65.1,65.4)
    if f>0:im=im*(1-f)+np.array([11,31,58],np.float32)/255*f
    n=int(t*30);r=np.random.RandomState(n);a,b=r.randint(0,64,2);im=im+GN[a:a+H,b:b+W,None]*.0055
    return np.clip(im,0,1)
if __name__=='__main__':
    M=Map()
    if sys.argv[1]=='prev':
        o=[]
        for q in sys.argv[2].split(','):
            z=frame(float(q));o.append(cv2.resize((z[...,::-1]*255).astype(np.uint8),(480,853),interpolation=cv2.INTER_AREA))
        n=min(len(o),5);rows=[np.hstack(o[i:i+n]+[np.zeros_like(o[0])]*(n-len(o[i:i+n]))) for i in range(0,len(o),n)];cv2.imwrite(sys.argv[3],np.vstack(rows))
    else:
        i0,i1,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb48le','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','ultrafast','-crf','5','-pix_fmt','yuv444p10le','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',out],stdin=subprocess.PIPE)
        for i in range(i0,i1):
            p.stdin.write((frame(i/30)*65535).astype(np.uint16).tobytes())
            if i%30==0:print(i,flush=True)
        p.stdin.close();p.wait()
