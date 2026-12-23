# Montaje: transiciones, subtitulos por palabra, textos, grano y cierre
import sys,os,subprocess,math,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,cv2;from PIL import Image,ImageDraw,ImageFont
import comp as C
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));W,H=1080,1920;HN=5;NF=1350
SH=[('s1',0.,2.45),('s2',2.45,5.25),('s3a',5.25,7.55),('s3b',7.55,9.8),('s3c',9.8,11.75),('s4',11.75,14.3),('s5a',14.3,15.05),('s5b',15.05,15.85),('s6a',15.85,19.05),('s6b',19.05,21.6),('s7a',21.6,23.55),('s7b',23.55,27.7),('s8a',27.7,31.6),('s8b',31.6,33.3),('s8c',33.3,35.1),('s9',35.1,39.15),('s10',39.15,46.5),('s11',46.5,50.2),('s12',50.2,56.25)]
TR=['sal','fade','polvo','polvo','humo','humo','fade','sal','sal','sal','fade','pagina','pagina','humo','llama','sal','humo','fade']
class Clip:
    def __init__(s,n,a,b): s.f0=max(0,round(a*24)-HN);s.f1=min(NF,round(b*24)+HN);s.k=s.f0;s.n=n;s.p=None
    def get(s,f):
        if s.p is None:
            s.p=subprocess.Popen(['ffmpeg','-v','error','-i',f'{R}/sh/{s.n}.mkv','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE,bufsize=W*H*3)
        while s.k<=f: b=s.p.stdout.read(W*H*3);s.k+=1;s.c=b if len(b)==W*H*3 else s.c
        return np.frombuffer(s.c,np.uint8).reshape(H,W,3)
    def close(s):
        if s.p: s.p.kill();s.p=None
CL=[Clip(*x) for x in SH]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);_nx=np.float32(xx*.55%1024);_ny=np.float32(yy*.55%1024);NS=cv2.remap(C.NZ,_nx,_ny,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP);NF2=cv2.remap(C.NZ,np.float32(xx*2.7%1024),np.float32((yy*2.7+300)%1024),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
PG=cv2.cvtColor(cv2.imread(R+'/t/pf1.png'),cv2.COLOR_BGR2RGB);PG=cv2.resize(PG,(1500,1920),interpolation=cv2.INTER_AREA).astype(np.float32)/255
S=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def trans(A,B,u,kind,sd):
    A=A.astype(np.float32)/255;B=B.astype(np.float32)/255;e=float(S(np.float32(u)))
    if kind=='fade': return A*(1-e)+B*e
    r=np.random.RandomState(sd)
    if kind=='sal':
        s=1 if sd%2 else -1;p=(xx/W*.55*s+(.55 if s<0 else 0)+yy/H*.45)*.72+(NS-.5)*.7+.14+(NF2-.5)*.10;q=u*1.5-.25;m=S((q-p)/.07);I=A*(1-m[...,None])+B*m[...,None];d=np.exp(-((q-p)/.055)**2);I=I+d[...,None]*np.float32([.20,.21,.23])
        n=5200;x=r.rand(n)*W;y=r.rand(n)*H;pp=p[y.astype(int),x.astype(int)];al=np.exp(-((q-pp)/.085)**2);k=al>.05;v=r.rand(n,4);x=x+(u-.5)*(v[:,0]-.2)*260*s;y=y+(u-.5)*(v[:,1]-.6)*200;rad=1.2+7*v[:,2]**5;z=np.ones(n);P=np.stack([x,y,z],-1)[k]
        J=np.ascontiguousarray(I.astype(np.float32));Zb=np.full((H,W),9.,np.float32);w=np.random.RandomState(1).rand(n);C._grains(J,Zb,P.astype(np.float32),rad[k].astype(np.float32),((w*24).astype(int)%24)[k],(v[:,3]*6+u*3)[k].astype(np.float32),np.full((k.sum(),3),1.,np.float32),al[k].astype(np.float32),np.where(rad>6,5.,0)[k].astype(np.float32));return J
    if kind in('humo','polvo'):
        p=(yy/H if kind=='polvo' else 1-yy/H)*.45+NS*.75-.05;m=S((u*1.5-.2-p)/.34)[...,None];I=A*(1-m)+B*m;g=math.sin(math.pi*u)**1.2;s=np.clip(NS*1.5-.30+(yy/H-.4)*.5,0,1)[...,None]*g*(.80 if kind=='polvo' else .72);c=np.float32([.62,.42,.25] if kind=='polvo' else [.42,.31,.25]);return I*(1-s)+c*s
    if kind=='llama':
        x0=(-.35+1.7*u)*W;w=250+60*np.sin(yy/170+u*5);d=(xx-x0-90*np.sin(yy/260+u*4)-(NS-.5)*240)/w;m=S(.5-d*1.1)[...,None];I=A*(1-m)+B*m;f=np.exp(-d*d*1.8)[...,None];co=np.exp(-d*d*7)[...,None];return I*(1-f*.55)+f*np.float32([1.,.50,.13])*.95+co*np.float32([.55,.50,.32])
    if kind=='pagina':
        e=S(np.float32(u));x0=W*(1.08-1.75*e);wd=60+W*.62*math.sin(math.pi*min(1,u*1.02+.02));I=np.where((xx>x0+wd*.55)[...,None],B,A);s=np.exp(-np.maximum(x0+wd*.0-xx,0)/70)[...,None];I=np.where((xx<x0)[...,None],I*(1-.55*s),I);sh=np.exp(-np.maximum(xx-(x0+wd),0)/90)[...,None];I=np.where((xx>x0+wd)[...,None],I*(1-.5*sh),I)
        c=(xx-x0)/max(wd,1)+.05*np.sin(yy/H*3+.5);pg=(c>=0)&(c<1);mx=np.float32(np.clip(np.arcsin(np.clip(c,0,1))/(math.pi/2)*1480,0,1499));t=cv2.remap(PG,mx,yy,cv2.INTER_LINEAR);lt=(.30+.75*np.clip(np.sin(np.clip(c,0,1)*math.pi),0,1)**.6+.10*c)[...,None];t=t*lt*np.float32([1.,.90,.74]);t=cv2.blur(t,(9,3));return np.where(pg[...,None],t,I)
# ---------------- textos
F=lambda n,w,s:(lambda f:(f.set_variation_by_axes([w]),f)[1])(ImageFont.truetype(f'{R}/fonts/{n}%5Bwght%5D.ttf',s))
CRE=(247,244,236);GOL=(230,178,76);NIG=(14,26,43)
SUB=[l.split('|') for l in '''Una sola|0.0 .30
*mirada|.68
le costó|1.2 1.4
*la *vida.|1.84 1.9
Y *Jesús pidió|2.56 2.80 3.02
que *nunca|3.48 3.62
la *olvidáramos.|4.02 4.22
*Sodoma está|5.40 5.92
a punto de caer.|6.22 6.42 6.62 6.92
Los *ángeles sacan|7.82 7.94 8.26
a Lot|8.66 8.76
y a su familia|8.96 9.16 9.20 9.30
de la mano|9.66 9.84 9.96
con una orden|10.48 10.64 10.84
*clara:|11.12
*Escapa|12.02
y *no *mires|12.58 13.02 13.30
*atrás.|13.66
Pero ella|14.58 14.78
*miró.|15.06
Y *Génesis|15.86 16.0
capítulo 19,|16.6 16.96
versículo 26|17.74 18.12
dice que|19.16 19.32
se volvió|19.54 19.84
*estatua *de *sal.|20.36 20.82 21.0
Ni siquiera|21.72 21.96
sabemos|22.26
*su *nombre.|22.7 22.92
¿Fue *curiosidad?|23.72 23.88
¿Fue *tristeza?|25.0 25.14
El Génesis|26.28 26.34
no lo *explica.|26.66 26.92 27.02
La *pista aparece|27.94 28.02 28.28
*siglos después,|28.66 29.24
en *Lucas|30.0 30.08
capítulo 17.|30.56 30.98
*Jesús habla|32.06 32.26
de huir|32.64 32.82
*sin *volver|33.12 33.32
a la casa|33.58 33.76 33.84
por *las *cosas.|34.12 34.36 34.52
Y ahí suelta|35.28 35.42 35.66
esta frase:|36.06 36.32
*Acordaos|37.22
de la *mujer|37.82 37.96 38.08
*de *Lot.|38.36 38.58
*La *conecta|39.36 39.50
con el *apego.|39.96 40.10 40.24
Sus pies|41.18 41.32
ya habían salido|41.60 41.90 42.22
de *Sodoma.|42.64 42.84
Su *corazón,|43.76 43.86
tal vez|44.70 44.84
*todavía *no.|45.60 45.86
¿De qué|46.70 46.86
te sacó *Dios,|46.96 47.10 47.46
que tú *sigues|47.70 48.20 48.42
*mirando|48.82
*hacia *atrás?|49.26 49.44
Sígueme en|50.40 50.84
*Versículo|50.98
*y *Contexto.|51.46 51.58
Porque un *versículo|52.34 52.68 52.88
sin *contexto...|53.38 53.60
es solo|54.58 54.68
*media *historia.|54.94 55.32'''.split('\n')]
SUB=[(a.split(' '),[float(x) for x in b.split()]) for a,b in SUB]
for i,(w,t) in enumerate(SUB): assert len(w)==len(t),(w,t)
END=[min(SUB[i+1][1][0],SUB[i][1][-1]+1.15) if i+1<len(SUB) else 56.0 for i in range(len(SUB))]
_ff={}
def fnt(s):
    if s not in _ff:_ff[s]=F('Montserrat',900,s)
    return _ff[s]
def paste(I,L,x,y,a=1.):
    h,w=L.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0: return
    p=L[y0-y:y1-y,x0-x:x1-x];al=p[...,3:]*a;I[y0:y1,x0:x1]=I[y0:y1,x0:x1]*(1-al)+p[...,:3]*al
def word(txt,f,col,st,sh=.55):
    b=f.getbbox(txt,stroke_width=st);p=26;w,h=int(f.getlength(txt))+2*p+2*st,f.size*2;im=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(im);d.text((p+st,int(f.size*.35)),txt,font=f,fill=col+(255,),stroke_width=st,stroke_fill=NIG+(255,));a=np.asarray(im).astype(np.float32)/255
    s=cv2.GaussianBlur(a[...,3],(0,0),9)*sh;s=np.roll(s,5,0);al=a[...,3]+s*(1-a[...,3]);rgb=(a[...,:3]*a[...,3:]+np.float32(NIG)/255*.35*(s*(1-a[...,3]))[...,None])/np.maximum(al,1e-4)[...,None];return np.dstack([rgb,al]),p+st
_lay={}
def sub(I,t,f_):
    for i,(ws,ts) in enumerate(SUB):
        if ts[0]-.02<=t<END[i]-.02:
            if i not in _lay:
                s=104
                while True:
                    f=fnt(s);sp=f.getlength(' ');L=[f.getlength(w.lstrip('*')) for w in ws];T=sum(L)+sp*(len(ws)-1)
                    if T<=930: break
                    s-=3
                x=W/2-T/2;o=[]
                for w,l in zip(ws,L): im,p=word(w.lstrip('*'),f,GOL if w[0]=='*' else CRE,9);o.append((im,x-p,s));x+=l+sp
                _lay[i]=o
            a_=min(1,(END[i]-t)/.07+.25);yc=225 if 15.8<ts[0]<19 else 185 if 41.5<ts[0]<43.7 else 330
            for (im,x,s),tw in zip(_lay[i],ts):
                q=(t-tw+.03)/.125
                if q<=0: continue
                q=min(q,1);sc=1+.16*(1-q)**2;j=im if sc<1.004 else cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR);h,w=im.shape[:2];paste(I,j,int(x-(sc-1)*w/2),int(yc-s*.85-(sc-1)*h/2),min(1,q*1.6)*a_)
def big(I,t,lines,t0s,t1,y,size,cite=None,cy=0):
    for (ln,tl) in zip(lines,t0s):
        q=np.clip((t-tl)/.28,0,1);o=1-np.clip((t-t1)/.30,0,1)
        if q>0 and o>0:
            k=('b',ln);f=F('Cinzel',900,size)
            if k not in _lay: _lay[k]=word(ln,f,CRE,7,.8)
            im,p=_lay[k];e=1-(1-q)**3;sc=1.10-.10*e+.012*(t-tl);j=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_LINEAR);paste(I,j,int(W/2-j.shape[1]/2),int(y-(sc-1)*im.shape[0]/2),e*o)
        y+=int(size*1.12)
    if cite:
        q=np.clip((t-cite[1])/.3,0,1);o=1-np.clip((t-t1)/.30,0,1)
        if q>0 and o>0:
            if cite[0] not in _lay: _lay[cite[0]]=word(cite[0],F('Montserrat',800,58),GOL,6,.7)
            im,_=_lay[cite[0]];paste(I,im,W//2-im.shape[1]//2,int(y+18),q*o)
_gr=[None]
def grain(f):
    if _gr[0] is None: r=np.random.RandomState(1);_gr[0]=[cv2.GaussianBlur(r.randn(H+64,W+64).astype(np.float32),(0,0),.75)*1.7 for _ in range(4)]
    r=np.random.RandomState(f);a,b=r.randint(0,64,2);return _gr[0][f%4][a:a+H,b:b+W]
def frame(f):
    t=f/24;i=[k for k,(n,a,b) in enumerate(SH) if round(a*24)<=f][-1];I=None
    if i>0 and f<round(SH[i][1]*24)+HN: j=i-1
    elif i+1<len(SH) and f>=round(SH[i][2]*24)-HN: j=i
    else: j=None
    if j is None: I=CL[i].get(f).astype(np.float32)/255
    else: b=round(SH[j][2]*24);u=(f-(b-HN)+.5)/(2*HN);I=trans(CL[j].get(f),CL[j+1].get(f),u,TR[j],j)
    for k in range(i-1): CL[k].close()
    I=np.ascontiguousarray(I)
    if not np.isfinite(I).all(): print('NAN',f,flush=True);I=np.nan_to_num(I)
    big(I,t,['NO MIRES','ATRÁS'],[13.0,13.62],14.12,760,150,('Génesis 19:17',13.25))
    big(I,t,['¿SIGUES','MIRANDO','ATRÁS?'],[48.38,48.80,49.40],50.02,1240,128)
    sub(I,t,f)
    I=I+(grain(f)*(.011+.006*(1-I.mean(2))))[...,None]
    if t>55.65: I=I*(1-S(np.float32((t-55.65)/.55)))
    return (np.clip(I,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='test':
        o=[frame(int(float(a)*24)) for a in sys.argv[3:]];cv2.imwrite(sys.argv[2],cv2.resize(np.hstack(o)[...,::-1],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),[1,88])
    else:
        a,b=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,NF)
        p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset fast -crf 6 -color_primaries bt709 -color_trc bt709 -colorspace bt709 {R}/{sys.argv[1]}'.split(),stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f).tobytes())
        p.stdin.close();print('listo',p.wait())
