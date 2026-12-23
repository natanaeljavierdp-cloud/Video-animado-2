"""Montaje: tomas + primer plano desenfocado + polvo/humo + transiciones + textos. uso: final.py seg <a> <b> | final.py hoja out.png t1,t2,.. cols"""
import sys,os,subprocess,numpy as np,cv2;sys.path.insert(0,os.path.dirname(__file__))
import look,comp as C,subs;from PIL import Image,ImageDraw,ImageFont
R=os.path.join(os.path.dirname(__file__),'..');H,W=1920,1080;FPS=24;N=1407;HAND=.21
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
SH=[('s01',0),('s02',6.45),('s03',8.95),('s05',17.),('s06',18.95),('s07',20.25),('s08',21.6),('s09',24.85),('s10',27.),('s11',30.35),('s12',33.4),('s13',35.65),('s14',36.5),('s15',37.45),('s16',39.75),('s17',42.95),('s18',44.95),('s19',46.25),('s20',49.35),('s21',55.95)]
# transición de ENTRADA: tipo y centro
TR=dict(s02='niebla',s03='zoom',s05='niebla',s06='niebla',s07='agua',s08='agua',s09='niebla',s10='zoom',s11='zoom',s12='niebla',s13='agua',s14='agua',s15='niebla',s16='humo',s17='humo',s18='humo',s19='humo',s20='niebla',s21='zoom')
TC=dict(s03=(540,1250),s10=(540,1250),s11=(540,900),s21=(540,1000))
# láminas: nombre, escala, x, y, giro, deriva x, deriva y (px/s), exposición
PL=dict(s01=[('verde',1.5,1000,1980,-24,-20,75,.75)],s02=[('hojas',1.7,250,2060,12,-60,70,.8)],s03=[('verde',1.5,-230,2330,34,14,4,.6)],s05=[('hojas',1.7,900,2030,-14,-110,20,.8)],s06=[('verde',1.5,-190,2010,40,-20,10,.7)],
 s07=[('verde',1.5,1370,2150,-40,-30,12,.7)],s08=[('verde',1.5,1420,2150,-42,-16,10,.75)],s09=[('verde',1.8,560,2090,8,-60,60,.7)],s10=[('cerezas',1.9,300,1960,0,-60,8,.8)],s11=[('saco',1.7,60,2060,6,-46,20,.75)],
 s12=[('hojas',1.8,860,2060,-10,-120,30,.8)],s13=[('verde',1.5,1400,2150,-40,-40,6,.7)],s14=[('saco',1.6,1080,2030,-5,-60,14,.7)],s15=[('hojas',1.7,240,2060,14,60,8,.8)],s16=[('granos',1.9,420,2080,0,-30,60,.6)],s17=[],s18=[],s19=[('granos',1.9,700,2010,0,46,18,.75)],s20=[('hojas',1.8,820,2080,-10,-24,3,.8)],s21=[('verde',1.5,1310,2340,-34,-14,3,.6)])
DUST=dict(s16=.5,s17=.5,s18=.6,s10=1.,s09=.5);SMOKE=dict(s16=(.26,(.55,.40,.28)),s17=(.42,(.50,.35,.24)),s18=(.20,(.52,.37,.26)),s05=(.22,(1.0,.90,.78)),s02=(.14,(.95,.88,.80)),s12=(.14,(.80,.88,.95)),s20=(.12,(1.,.82,.70)))
_p={}
def plate(n):
    if n not in _p:_p[n]=np.load(f'{R}/plate_{n}.npy').astype(np.float32)
    return _p[n]
T=C.tile_noise();yy,xx=np.mgrid[0:H//4,0:W//4].astype(np.float32)
def nz(sc,dx,dy,sy=None):return cv2.remap(T,((xx*4/sc+dx)%1*1024).astype(np.float32),((yy*4/(sy or max(sc,1950))+dy)%1*1024).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
up=lambda a:cv2.resize(a,(W,H),interpolation=cv2.INTER_LINEAR)
rg=np.random.default_rng(7);DU=np.c_[rg.uniform(0,1,(70,2)),rg.uniform(2.,9.,70),rg.uniform(.3,1,70),rg.uniform(0,6.3,70)]
def overlays(n,I,inf,L,m,t,a):
    k=t-a;dark=L.get('dark',1.)
    if n in SMOKE:
        q,c=SMOKE[n];q=q*(1 if n!='s18' else .35+1.0*ss(0,.5,m.get('puff') or 0));d=np.clip((nz(1500,t*.05,t*.09)*.6+nz(1150,-t*.07+.3,t*.16)*.4-.40)*3.2,0,1)
        if n not in('s16','s17','s18'):d*=ss(560,1000,yy*4)*(1-.7*ss(1300,1900,yy*4))
        d=up(d.astype(np.float32))[...,None]*q
        if n in('s05','s02','s12','s20'):d=d*np.where(inf['G'][...,None]>=.965,.25,1.) # respeta el color de las banderas
        I=I*(1-d)+d*np.array(c,np.float32)
    # polvo y polen a contraluz
    b=np.zeros((H//4,W//4),np.float32)
    for x,y,r,br,ph in DU:
        X=(x+.012*t*(1+br)+.02*np.sin(t*.7+ph))%1.1-.05;Y=(y-.018*t*br+.02*np.cos(t*.5+ph))%1.1-.05;cv2.circle(b,(int(X*W/4*16),int(Y*H/4*16)),int(r/4*16),float(br*(.55+.45*np.sin(t*1.6+ph*3))),-1,cv2.LINE_AA,4)
    b=up(cv2.GaussianBlur(b,(0,0),1.1))[...,None];I=I+b*np.array([.30,.22,.12],np.float32)*DUST.get(n,.55)*dark
    # destello de lente suave
    sx,sy,fr=inf['sun']
    if fr>.3 and -300<sx<W+300 and -300<sy<H+300:
        f=np.zeros((H//4,W//4,3),np.float32)
        for q,r,c in((.55,60,(.05,.035,.015)),(1.25,120,(.03,.028,.012)),(1.6,46,(.02,.035,.045)),(1.95,190,(.022,.014,.018))):cv2.circle(f,(int((sx+(540-sx)*q)/4),int((sy+(960-sy)*q)/4)),r//4,c,-1,cv2.LINE_AA)
        I=I+up(cv2.GaussianBlur(f,(0,0),3.5))*fr
    for nm,sc,x,y,rot,vx,vy,ex in PL[n]:
        P=plate(nm);h,w=P.shape[:2];x+=vx*k;y+=vy*k+7*np.sin(t*1.3);M=cv2.getRotationMatrix2D((w/2,h/2),rot+1.5*np.sin(t*.9),sc);M[0,2]+=x-w/2;M[1,2]+=y-h/2
        Q=cv2.warpAffine(P,M.astype(np.float32),(W,H),flags=cv2.INTER_LINEAR);I=I*(1-Q[...,3:])+Q[...,:3]*ex*dark
    return I
def shot(i,f):
    n,a=SH[i];I,inf,L,m=look.frame(n,f);return overlays(n,I,inf,L,m,f/24,a).astype(np.float32),L,m
def zoom(I,s,c,b=0):
    o=0;ks=[1.] if b<=0 else np.linspace(1-b,1+b,7)
    for k in ks:
        q=max(1.,s*k);M=np.array([[q,0,c[0]*(1-q)],[0,q,c[1]*(1-q)]],np.float32);o=o+cv2.warpAffine(I,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return o/len(ks)
def trans(kind,A,B,p,t,c):
    bump=np.exp(-((p-.5)/.24)**2)
    if kind=='zoom':
        A=zoom(A,1+1.7*p**2,c,.10*p);B=zoom(B,1+.55*(1-p)**2,c,.08*(1-p));m=float(ss(.30,.72,p));return (A*(1-m)+B*m)*(1+.25*bump)
    if kind=='agua':
        s=.5+.5*bump;d=(nz(1500,t*.2,-t*.8,2400)-.5)*300*bump;e=(nz(1200,.3,-t*1.0,3200)-.5)*420*bump;Y,X=np.mgrid[0:H,0:W].astype(np.float32);mx,my=X+up(d.astype(np.float32)),Y+up(e.astype(np.float32))
        A=cv2.remap(A,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT);B=cv2.remap(B,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        k=int(2+70*bump)|1;m=up(ss(-.12,.12,p*1.5-.25-(yy*4/H)*.7-(nz(1200,.1,-t*.7,3000)-.5)*.6+.10).astype(np.float32))[...,None];I=cv2.blur(A*(1-m)+B*m,(1,k))
        g=up(np.clip((nz(1100,t*.1,-t*1.3,4200)-.56)*3.5,0,1).astype(np.float32))[...,None]*bump;w=.38*bump;return I*(1-w)+w*np.array([.42,.62,.70],np.float32)+g*np.array([.35,.42,.45],np.float32)
    col=np.array((.96,.90,.84) if kind=='niebla' else (.30,.21,.15),np.float32)
    A=zoom(A,1+.16*p,(540,960));B=zoom(B,1+.16*(1-p),(540,960));n_=nz(1300,t*.25,t*.05)*.65+nz(1120,t*.4+.4,-t*.1)*.35
    m=up(ss(-.16,.16,p*1.3-.15-(n_-.5)*1.1-.5+.0).astype(np.float32))[...,None];w=up(np.clip(bump*(.36+1.25*(n_-.30)),0,.82).astype(np.float32))[...,None];return (A*(1-m)+B*m)*(1-w)+col*w
# ---------------------------------------------------------------- textos
FT=f'{R}/font/package/Montserrat_900Black.ttf';_f={};YE=(255,212,0,255);WH=(255,255,255,255);BK=(0,0,0,255)
def font(s):
    if s not in _f:_f[s]=ImageFont.truetype(FT,s,layout_engine=ImageFont.Layout.BASIC)
    return _f[s]
_sp={}
def sprite(txt,size,col,st):
    k=(txt,size,col,st)
    if k not in _sp:
        f=font(size);b=f.getbbox(txt,stroke_width=st);as_,de=f.getmetrics();w=int(f.getlength(txt));im=Image.new('RGBA',(w+2*st+48,as_+de+2*st+48),(0,0,0,0));ImageDraw.Draw(im).text((st+24,st+24),txt,font=f,fill=col,stroke_width=st,stroke_fill=BK)
        a=np.asarray(im).astype(np.float32)/255;sh=cv2.GaussianBlur(a[...,3],(0,0),max(2,size/14));_sp[k]=(a,sh,w)
    return _sp[k]
def put(I,a,x,y,s=1.,al=1.):
    """pega sprite centrado en x,y"""
    h,w=a.shape[:2];M=np.array([[s,0,0],[0,s,0]],np.float32);x0=x-w*s/2;y0=y-h*s/2;ix,iy=int(np.floor(x0)),int(np.floor(y0));M[0,2]=x0-ix;M[1,2]=y0-iy;w2,h2=int(w*s)+2,int(h*s)+2;p=a.copy();p[...,:3]*=p[...,3:];q=cv2.warpAffine(p,M,(w2,h2),flags=cv2.INTER_AREA if s<.8 else cv2.INTER_LINEAR)*al
    X0,Y0,X1,Y1=max(0,ix),max(0,iy),min(W,ix+w2),min(H,iy+h2)
    if X1<=X0 or Y1<=Y0:return
    q=q[Y0-iy:Y1-iy,X0-ix:X1-ix];r=I[Y0:Y1,X0:X1];r[:]=r*(1-q[...,3:])+q[...,:3]*255
def words(I,ws,cx,cy,size,st,maxw=940,gap=None,t=None,al=1.,lh=1.12):
    """ws=[(texto,t0,amarillo)] fila(s) centradas; cada palabra entra con un salto corto"""
    f=font(size);sp=f.getlength(' ') if gap is None else gap;rows=[[]];x=0
    for w in ws:
        l=0 if w[0]=='\n' else f.getlength(w[0])
        if w[0]=='\n':rows.append([]);x=0;continue
        if rows[-1] and x+sp+l>maxw:rows.append([]);x=0
        rows[-1].append((w,l));x+=l+(sp if len(rows[-1])>1 else 0)
    y=cy-(len(rows)-1)*size*lh/2
    for r in rows:
        X=cx-(sum(l for _,l in r)+sp*(len(r)-1))/2
        for (w,t0,ye),l in r:
            e=1 if t is None else (t-t0+.03)/.13
            if e>0:
                e=min(e,1);s=.72+.28*(1+2.2*(e-1)**3+1.2*(e-1)**2) if e<1 else 1.;a,sh,_=sprite(w,size,YE if ye else WH,st);d=np.zeros_like(a);d[...,3]=sh*.55;put(I,d,X+l/2+2,y+5,s,al*min(1,e*1.6));put(I,a,X+l/2,y,s,al*min(1,e*1.6))
            X+=l+sp
        y+=size*lh
    return len(rows)
CH=subs.chunks()
def subtitle(I,t):
    act=[c for c in CH if c[0]-.03<=t<c[1]][-1:]
    for a,b,q in act:
        if 1 and not (1.5<a<2.0) and not (50.3<a<50.6):
            ws=[(w,t0,k) for w,t0,k in q];words(I,ws,540,262,88,11,t=t,al=1-ss(b-.06,b,t)*.0)
# toma, ancla, palabras, t0, t1, desplazamiento del texto respecto a la pieza
LB=[('s03','cascara',[('CÁSCARA',1)],9.9,12.4,(-320,190)),('s03','semillas',[('2',1),('SEMILLAS',0)],11.05,12.6,(-250,265)),('s03','miel',[('MIEL',1)],12.95,16.7,(60,-420)),
 ('s06','despulpado',[('DESPULPADO',1)],19.0,20.2,(-60,-330)),('s07','ferm',[('FERMENTACIÓN',1)],20.35,21.55,(0,-380)),('s08','lavado',[('LAVADO',1)],21.75,24.6,(60,-330)),
 ('s09','sol',[('SECADO',0),('AL',0),('SOL',1)],26.3,27.0,(-60,-250)),('s10','sol',[('SECADO',0),('AL',0),('SOL',1)],27.0,28.75,(150,230)),('s10','fruta',[('FRUTA',1),('ENTERA',0)],27.3,30.15,(0,330)),('s11','primero',[('N.º 1',1),('DEL',0),('MUNDO',0)],30.75,33.2,(0,500)),
 ('s12','campo',[('MONTAÑA',1)],34.5,35.55,(-170,-210)),('s13','lavado',[('LAVADO',1)],35.8,36.42,(0,-330,60,190)),('s14','secado',[('SECADO',0),('AL',0),('SOL',1)],36.55,37.38,(60,-330)),('s15','bandera',[('N.º 1',1),('DE',0),('\n',0),('CENTROAMÉRICA',0)],37.75,39.6,(-300,420)),
 ('s16','verde',[('VERDE',1)],42.3,42.95,(0,-420)),('s17','verde',[('VERDE',1)],42.95,43.75,(0,-420)),('s18','tost',[('TOSTADO',1)],45.4,46.2,(-60,-420))]
def label(I,n,an,t):
    for s,k,ws,a,b,O in LB:
        if s!=n or not(a<=t<b) or not an.get(k):continue
        joined=[z for z in LB if z[2]==ws and abs(z[4]-a)<.02];jo=[z for z in LB if z[2]==ws and abs(z[3]-b)<.02]
        e=1. if joined else ss(0,.22,t-a);g=1. if jo else 1-ss(b-.14,b,t);ox,oy=O[:2];x,y=an[k][:2];x,y=(x+O[2],y+O[3]) if len(O)>2 else (x,y);x=np.clip(x,70,W-70);y=np.clip(y,430,H-330);size=68;f=font(size)
        rows=[[]]
        for w,_ in ws:
            if w=='\n':rows.append([])
            else:rows[-1].append(w)
        wd=max(f.getlength(' '.join(r)) for r in rows);tx=np.clip(x+ox,wd/2+50,W-wd/2-50);ty=np.clip(y+oy,440,H-330)
        h=len(rows)*size*1.12;ex=np.clip(x,tx-wd/2+20,tx+wd/2-20);ey=ty+h/2+6 if y>ty else ty-h/2-4;q=ss(0,1,e*1.0);px=x+(ex-x)*q;py=y+(ey-y)*q
        o=I.astype(np.uint8).copy();S_=16
        for c,wi in(((0,0,0),9),((255,255,255),4)):
            cv2.line(o,(int(x*S_),int(y*S_)),(int(px*S_),int(py*S_)),c,wi,cv2.LINE_AA,4);cv2.circle(o,(int(x*S_),int(y*S_)),int((13 if wi==9 else 10)*S_),c,-1,cv2.LINE_AA,4)
        cv2.circle(o,(int(x*S_),int(y*S_)),5*S_,YE[:3],-1,cv2.LINE_AA,4);I[:]=I*(1-g)+o*g
        words(I,[(w,a+.10+.05*i if not joined else a-1,yel) for i,(w,yel) in enumerate(ws)],tx,ty,size,9,maxw=2000,t=t,al=g)
def big(I,t,an,n):
    if 1.74<=t<3.35:
        al=1-ss(3.15,3.35,t);k=1+.30*np.exp(-(t-1.74)*22);im=[('NO ES UN',1.74,0),('\n',0,0),('GRANO',1.80,1)]
        words(I,im,540,1500,int(150),16,maxw=2000,t=t,al=al,lh=1.02)
    if n=='s20' and 50.3<=t<55.95:
        T_=[w[1] for c in CH if 50.3<c[0]<50.6 for w in c[2]];al=1-ss(55.72,55.92,t);p=1.
        words(I,[('¿CUÁL',T_[0],0),('ES',T_[1],0),('EL',T_[2],0),('\n',0,0),('MEJOR',T_[3],1),('CAFÉ?',T_[4],1)],540,560,128,15,maxw=2000,t=t,al=al,lh=1.08)
        if an:
            for i,(c,nm,q0,q1) in enumerate((('co','COLOMBIA',51.92,52.84),('br','BRASIL',52.84,53.7),('hn','HONDURAS',53.72,54.8))):
                if an.get(c):x,y=an[c][:2];words(I,[(nm,50.55,q0<=t<q1)],np.clip(x,150,W-150),y+48,46,8,t=t,al=al,maxw=2000)
def frame(f,clean=False):
    t=f/24;i=max(k for k,(n,a) in enumerate(SH) if t>=a-1e-6);j=None
    if i+1<len(SH) and t>SH[i+1][1]-HAND:j=i;k=i+1
    elif i>0 and t<SH[i][1]+HAND:j=i-1;k=i
    if j is None:I,L,m=shot(i,f);n=SH[i][0]
    else:
        A,LA,ma=shot(j,f);B,LB_,mb=shot(k,f);kn=SH[k][0];p=float(np.clip((t-SH[k][1]+HAND)/(2*HAND),0,1));I=trans(TR[kn],A,B,p,t,TC.get(kn,(540,960)));L=LA if p<.5 else LB_;L=dict(L);L['vig']=LA['vig']*(1-p)+LB_['vig']*p;L['sat']=LA['sat']*(1-p)+LB_['sat']*p;L['expo']=1.;m=mb if t>=SH[k][1] else ma;n=SH[k][0] if t>=SH[k][1] else SH[j][0]
    if 1.74<=t<2.7:L=dict(L);L['sat']=L['sat']*(1-.30*(1-ss(2.2,2.7,t)))
    fade=(1-ss(57.95,58.52,t));o=C.finish(I.astype(np.float32),L,f,1.).astype(np.float32);o*=float(fade)
    if clean:return o.astype(np.uint8)
    label(o,n,m['an'],t);big(o,t,m['an'],n)
    if t<58.5:subtitle(o,t)
    if t>58.25:o*=1-float(ss(58.25,58.58,t))
    return np.clip(o+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='seg':
        import time;a,b=int(sys.argv[2]),min(N,int(sys.argv[3]));os.makedirs(f'{R}/seg',exist_ok=True)
        for s in range(a,b,96):
            p=f'{R}/seg/{s:05d}.mkv'
            if os.path.exists(p):continue
            t0=time.time();e=min(s+96,b);q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','ultrafast','-qp','0',p[:-4]+'_.mkv'],stdin=subprocess.PIPE)
            for f in range(s,e):q.stdin.write(frame(f).tobytes())
            q.stdin.close();assert q.wait()==0;os.rename(p[:-4]+'_.mkv',p);print(s,'%.2f s/f'%((time.time()-t0)/(e-s)),flush=True)
    else:
        o=[]
        for t in sys.argv[3].split(','):
            q=frame(int(round(float(t)*24)));cv2.putText(q,t,(20,1895),0,1.6,(255,0,255),4);o.append(cv2.resize(q,(432,768),interpolation=cv2.INTER_AREA))
        c=int(sys.argv[4])
        while len(o)%c:o.append(o[0]*0)
        cv2.imwrite(sys.argv[2],np.vstack([np.hstack(o[i:i+c]) for i in range(0,len(o),c)])[...,::-1])
