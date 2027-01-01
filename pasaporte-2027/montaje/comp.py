# comp.py <f0> <f1> <salida|dir> [--png lista]  composición final: bloom, textos, subtítulos, congelado, cierre
import sys,os,json,subprocess,math,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
cv2.setNumThreads(1); W,H=1080,1920; FPS=30; END=65.0; TOT=2055
NAVY=(11,31,58); RED=(214,40,40); WHT=(255,255,255); GRY=(168,184,204)
SC=dict(s1=(0,7.60),s2a=(7.55,9.45),s2b=(9.10,15.20),s3=(15.15,23.0),s4=(22.95,29.1),s5=(29.05,39.44),s6=(40.25,44.25),s7a=(44.2,50.65),s7b=(50.55,53.35),s7c=(53.25,56.4),s8=(56.3,65.1))
SRC=os.environ.get('SRC','comp/src'); words=json.load(open('proj/words.json')); FZ=(39.27,40.27)
cl=lambda x:max(0.,min(1.,x)); ss=lambda t,a,b:(lambda u:u*u*(3-2*u))(cl((t-a)/(b-a))); eo=lambda t,a,b,p=3:1-(1-cl((t-a)/(b-a)))**p
def back(t,a,b,s=1.9): u=cl((t-a)/(b-a))-1; return 0. if t<a else 1+(s+1)*u**3+s*u*u
_f={}
def F(w,s): return _f.setdefault((w,s),ImageFont.truetype(f'fonts/Poppins-{w}.ttf',s))
# ---- capas premultiplicadas
def pre(im): a=np.asarray(im).astype(np.float32)/255; a[...,:3]*=a[...,3:]; return a
def text(s,w,size,col=WHT,stroke=0,sc=NAVY,shadow=14,sa=.75,track=0,pad=40):
    f=F(w,size); x0,y0,x1,y1=f.getbbox(s,stroke_width=stroke); asc,desc=f.getmetrics(); w_=x1-x0+track*(len(s)-1); im=Image.new('RGBA',(w_+2*pad,asc+desc+2*pad),col+(0,)); d=ImageDraw.Draw(im); x=pad-x0
    def put(d,fill,sf):
        xx=x
        if not track: d.text((xx,pad),s,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf); return
        for c in s: d.text((xx,pad),c,font=f,fill=fill,stroke_width=stroke,stroke_fill=sf); xx+=f.getlength(c)+track
    if shadow:
        sh=Image.new('L',im.size,0); xx=x; ds=ImageDraw.Draw(sh)
        if track:
            for c in s: ds.text((xx,pad+5),c,font=f,fill=255,stroke_width=stroke+3); xx+=f.getlength(c)+track
        else: ds.text((x,pad+5),s,font=f,fill=255,stroke_width=stroke+3)
        sh=sh.filter(ImageFilter.GaussianBlur(shadow)).point(lambda v:min(255,int(v*1.35*sa))); b=Image.new('RGBA',im.size,(2,7,16,0)); b.putalpha(sh); im=Image.alpha_composite(b,Image.new('RGBA',im.size,(0,0,0,0)))
        d=ImageDraw.Draw(im)
    put(d,col+(255,),sc+(255,)); return pre(im)
def rr(w,h,r,col,a=1.,edge=None,ew=4,shadow=18,pad=36):
    k=2; im=Image.new('RGBA',((w+2*pad)*k,(h+2*pad)*k),(0,0,0,0)); sh=Image.new('L',im.size,0); bx=[pad*k,pad*k,(pad+w)*k,(pad+h)*k]; ImageDraw.Draw(sh).rounded_rectangle([bx[0],bx[1]+8*k,bx[2],bx[3]+8*k],r*k,fill=150); sh=sh.filter(ImageFilter.GaussianBlur(shadow*k)); im.putalpha(sh) if shadow else None
    o=Image.new('RGBA',im.size,col+(0,)); ImageDraw.Draw(o).rounded_rectangle(bx,r*k,fill=col+(int(255*a),),outline=(edge+(255,)) if edge else None,width=ew*k); im=Image.alpha_composite(im,o); return pre(im.resize((w+2*pad,h+2*pad),Image.LANCZOS))
def over(I,L,cx,cy,s=1.,a=1.,rot=0.):
    if a<=.003 or s<=.01: return
    h,w=L.shape[:2]
    if abs(s-1)<1e-4 and not rot and float(cx-w/2).is_integer() and float(cy-h/2).is_integer(): R=L; x0,y0=int(cx-w/2),int(cy-h/2)
    else:
        c,si=math.cos(rot)*s,math.sin(rot)*s; bw=int(abs(w*c)+abs(h*si))+4; bh=int(abs(w*si)+abs(h*c))+4; x0=math.floor(cx-bw/2); y0=math.floor(cy-bh/2); ox,oy=cx-x0,cy-y0
        R=cv2.warpAffine(L,np.array([[c,-si,ox-c*w/2+si*h/2],[si,c,oy-si*w/2-c*h/2]]),(bw,bh),flags=cv2.INTER_AREA if s<.5 else cv2.INTER_LINEAR)
    xa,ya=max(0,x0),max(0,y0); xb,yb=min(W,x0+R.shape[1]),min(H,y0+R.shape[0])
    if xa>=xb or ya>=yb: return
    R=R[ya-y0:yb-y0,xa-x0:xb-x0]; D=I[ya:yb,xa:xb]; D*=1-R[...,3:]*a; D+=R[...,:3]*a
# ---- subtítulos
CX=520; SZ=92; MAXW=840; LH=122; CY=352
GR="""Solo un pasaporte|latino entra a|Estados Unidos|sin visa.|Y no es el|de México,|ni el de Argentina,|ni el de Brasil.|¿Cuál es el|pasaporte más fuerte|de Latinoamérica|para este 2027?|Vamos a ver|cuántas puertas|te abre el tuyo.|República Dominicana:|72 destinos|sin tramitar visa|antes del viaje.|Bolivia: 76.|Ahora mira|el salto.|México: 155.|Más del doble.|Pero aquí es donde|se prende la pelea.|Argentina: 169.|Brasil: 170.|¡Brasil le gana|a Argentina|por un solo destino!|Y aun así,|ninguno de los dos|es el rey.|El pasaporte más fuerte|de América Latina|es el de Chile.|174 destinos.|Y es el único|de la región que entra|a Estados Unidos|sin visa,|solo con un permiso|electrónico.|Pero un pasaporte fuerte|no lo es todo.|Así que dime:|¿cambiarías el tuyo|por el de Chile,|o te quedas|con el de tu país|aunque te pidan visa?"""
def chunks():
    C=[]; i=0
    for g in GR.split('|'):
        n=len(g.split()); assert [words[j][2] for j in range(i,i+n)]==g.split(),g; C.append(list(range(i,i+n))); i+=n
    assert i==len(words); return C
CH=chunks()
def lay(c,sz=SZ):
    f=F('ExtraBold',sz); sp=f.getlength(' ')+10; lines=[[]]; x=0
    for i in c:
        w=f.getlength(words[i][2])
        if lines[-1] and x+w>MAXW: lines.append([]); x=0
        lines[-1].append((i,w)); x+=w+sp
    P={}; n=len(lines)
    for k,l in enumerate(lines):
        t=sum(w for _,w in l)+sp*(len(l)-1); xx=CX-t/2
        for i,w in l: P[i]=(xx+w/2,CY+(k-(n-1)/2)*LH,w); xx+=w+sp
    return P
LAY=[lay(c) for c in CH];
for c,l in zip(CH,LAY):
    if words[c[0]][2]=='electrónico.':
        for i in l: l[i]=(l[i][0],l[i][1]-104,l[i][2])
_w={}
def wl(i):
    if i not in _w: _w[i]=(text(words[i][2],'ExtraBold',SZ,WHT,7,NAVY,13,.8),rr(int(F('ExtraBold',SZ).getlength(words[i][2]))+44,112,24,RED,1,shadow=14),text(words[i][2],'ExtraBold',SZ,WHT,0,NAVY,0))
    return _w[i]
def subs(I,t):
    k=None
    for j,c in enumerate(CH):
        a=words[c[0]][0]-.04; b=words[CH[j+1][0]][0]-.04 if j+1<len(CH) else 64.75
        if a<=t<min(b,words[c[-1]][1]+(.44 if words[c[-1]][2]=='electrónico.' else .75)): k=j; break
    if k is None: return
    c=CH[k]; e=min(b,words[c[-1]][1]+(.44 if words[c[-1]][2]=='electrónico.' else .75)); fo=1-ss(t,e-.10,e) if e<b-.01 or k==len(CH)-1 else 1
    act=[i for i in c if words[i][0]-.04<=t]; cur=act[-1]
    if t>words[cur][1]+.28: cur=-1
    for i in act:
        x,y,w=LAY[k][i]; L,P,Q=wl(i); a=words[i][0]-.04; s=.72+.28*back(t,a,a+.16,2.4)
        if i==cur: over(I,P,x,y,s,fo); L=Q
        over(I,L,x,y+2,s,fo*cl((t-a)/.05+.35))
# ---- piezas
LB='destinos sin visa previa'; SRCL=text('Fuente: Henley & Partners, octubre 2026','Medium',29,(214,224,236),0,NAVY,8,.9)
SRC2=[text(x,'Medium',29,(214,224,236),0,NAVY,8,.9) for x in('Fuente: Henley & Partners,','octubre 2026')]
_num={}
def num(n,sz,col=WHT): return _num.setdefault((n,sz,col),text(str(n),'Black',sz,col,0,NAVY,10,.6))
def cval(t,a,b,N): return int(round(N*eo(t,a,b,2.2))) if t<b else N
def src(I,t,a,b,x=505,y=1588): over(I,SRCL,x,y,1,min(ss(t,a,a+.3),1-ss(t,b-.25,b))*.95)
card1=rr(800,150,30,NAVY,.86,(70,98,138),3); bar1=rr(12,98,6,RED,1,shadow=0); lab1=[text('destinos','Bold',52),text('sin visa previa','SemiBold',44,(198,211,228))]
def rowcard(I,t,a,b,c0,c1,N,y=1462):
    al=min(cl((t-a)/.12),1-ss(t,b-.18,b)); s=.82+.18*back(t,a,a+.32); 
    if al<=0: return
    n=cval(t,c0,c1,N); p=1+.16*math.exp(-max(0,t-c1)*7)*(t>=c1); ox=505
    over(I,card1,ox,y,s,al); over(I,bar1,ox-372*s,y,s,al); over(I,num(n,138),ox-215*s,y+3,s*p,al); over(I,lab1[0],ox+30*s+F('Bold',52).getlength('destinos')/2*s-20,y-31,s,al); over(I,lab1[1],ox+30*s+F('SemiBold',44).getlength('sin visa previa')/2*s-20,y+29,s,al)
cardD=rr(430,176,28,NAVY,.86,(70,98,138),3); cardDw=rr(430,176,28,RED,.95,(255,255,255),4); nA=text('ARGENTINA','Bold',34,(198,211,228)); nB=text('BRASIL','Bold',34,(198,211,228)); nBw=text('BRASIL','Bold',34,WHT); lbc=rr(640,98,24,NAVY,.72,shadow=0); lb2=text(LB,'SemiBold',34,(226,234,244))
def duel(I,t,z=1.):
    a=31.0
    if t<a: return
    s=.82+.18*back(t,a,a+.32); y=1464; nA_=cval(t,31.85,33.6,169); u=cl((t-31.85)/1.75); nb=cval(t,31.85,33.3,int(160)) if t<34.3 else int(round(160+10*eo(t,34.3,36.2,1.6))) 
    w=ss(t,36.15,36.3); al=cl((t-a)/.12)
    over(I,cardD,278,y,s,al); over(I,cardD,752,y,s*(1+.05*w),al*(1-w)); over(I,cardDw,752,y,s*(1+.05*w),al*w)
    over(I,nA,278,y-56,s,al); over(I,nB,752,y-56,s,al*(1-w)); over(I,nBw,752,y-56,s,al*w)
    pa=1+.15*math.exp(-max(0,t-33.6)*7)*(t>=33.6); pb=1+.18*math.exp(-max(0,t-36.2)*6)*(t>=36.2)
    over(I,num(nA_,128),278,y+22,s*pa,al); over(I,num(nb,128),752,y+22,s*pb,al); over(I,lbc,505,1607,1,al*ss(t,a+.2,a+.5)); over(I,lb2,505,1584,1,al*ss(t,a+.2,a+.5)); src(I,t,31.0,99,y=1630)
T1=text('EL PASAPORTE','Black',104,WHT,0,NAVY,20,.9); T2=text('MÁS FUERTE','Black',87,WHT,0,NAVY,20,.9); T3=text('· 2027','Black',87,(255,92,92),0,NAVY,20,.9); rule=rr(760,10,5,RED,1,shadow=0)
POR=[text('POR','Black',250,WHT,10,NAVY,30,.95),text('1','Black',690,RED,16,WHT,40,.95)]
n174c=rr(440,404,34,NAVY,.84,(70,98,138),3); l174=[text('destinos','Bold',56),text('sin visa previa','SemiBold',46,(198,211,228))]; bar2=rr(150,10,5,RED,1,shadow=0)
esta=text('Sin visa · con permiso electrónico ESTA','Bold',41); estac=rr(884,104,52,NAVY,.92,(255,255,255),3); 
pl=rr(408,168,40,RED,1,(255,255,255),5); pr=rr(458,168,40,(236,241,248),1,NAVY,5); tl=text('LO CAMBIO','ExtraBold',54); tr_=[text('ME QUEDO','ExtraBold',50,NAVY,0,NAVY,0),text('CON EL MÍO','ExtraBold',50,NAVY,0,NAVY,0)]; chk=text('¿TÚ QUÉ HACES?','Black',50,WHT,0,NAVY,14,.9)
grad=np.zeros((H,W,1),np.float32); yy=np.arange(H); grad[:,:,0]=(np.clip((yy-1120)/420,0,1)**1.2*.62)[:,None]; gtop=np.zeros((H,W,1),np.float32); gtop[:,:,0]=(np.clip((620-yy)/520,0,1)**1.3*.42)[:,None]
def graphics(I,t):
    if 9.75<t<15.25:
        a=10.05; f=1-ss(t,14.95,15.2); I*=1-grad*ss(t,9.75,10.2)*f
        for L,x,y,d in((T1,505,1290,0),(T2,0,1404,.14),(T3,0,1404,.75)):
            if L is T2: x=505-(F('Black',87).getlength('· 2027')+28)/2
            if L is T3: x=505+(F('Black',87).getlength('MÁS FUERTE')+28)/2
            u=eo(t,a+d,a+d+.45); over(I,L,x+((1-u)*-120 if L is not T3 else 0),y,(1.+.012*(t-a)) if L is not T3 else back(t,a+d,a+d+.3,2.2),cl((t-a-d)/.15)*f)
        u=eo(t,a+.3,a+.9); over(I,rule,505,1492,max(.02,u),f*(t>a+.3))
    if 15.7<t<23: rowcard(I,t,16.3,20.35,16.98,18.0,72); rowcard(I,t,20.9,22.97,21.57,22.4,76); src(I,t,16.3,22.97)
    if 25.5<t<29.1: rowcard(I,t,25.55,29.05,25.95,27.15,155); src(I,t,25.55,29.05)
    if 31<t<40.3: duel(I,t)
    if 47.9<t<50.6:
        a=47.95; f=1-ss(t,50.4,50.58); s=.82+.18*back(t,a,a+.32); al=cl((t-a)/.12)*f; n=cval(t,48.28,49.35,174); p=1+.14*math.exp(-max(0,t-49.35)*6)*(t>=49.35); x,y=262,1300
        over(I,n174c,x,y,s,al); over(I,num(n,206),x,y-76,s*p,al); over(I,bar2,x,y+48,s*max(.05,eo(t,48.3,49.3)),al); over(I,l174[0],x,y+92,s,al); over(I,l174[1],x,y+148,s,al); [over(I,L,262,yy_,1,min(ss(t,a,a+.3),f)*.95) for L,yy_ in zip(SRC2,(1548,1586))]
    if 54.2<t<56.5:
        a=54.25; s=.8+.2*back(t,a,a+.34); al=cl((t-a)/.12)*(1-ss(t,56.28,56.42)); over(I,estac,505,1572,s*(1+.012*math.sin((t-a)*5)),al); over(I,esta,505,1572,s*(1+.012*math.sin((t-a)*5)),al)
    if 59.1<t<65.1:
        f=1-ss(t,64.75,64.95); y=1470; pL=math.exp(-max(0,t-60.16)*3)*(t>60.16); pR=math.exp(-max(0,t-62.1)*3)*(t>62.1); b=.014*math.sin(t*5)
        sL=(.7+.3*back(t,59.2,59.55))*(1+b+.13*pL); sR=(.7+.3*back(t,59.4,59.75))*(1-b+.13*pR); aL=cl((t-59.2)/.1)*f; aR=cl((t-59.4)/.1)*f
        over(I,pl,248,y,sL,aL); over(I,tl,248,y+2,sL,aL); over(I,pr,712,y,sR,aR); over(I,tr_[0],712,y-27*sR,sR,aR); over(I,tr_[1],712,y+31*sR,sR,aR)
def por1(I,t):
    if 39.27<=t<40.5:
        f=1-ss(t,40.36,40.5); u=t-39.27; I*=1-.62*f*cl(u/.06)
        k=1+1.1*math.exp(-u*16)+.035*u; sh=18*math.exp(-u*7); ox,oy=sh*math.sin(u*90),sh*math.cos(u*77)
        over(I,POR[0],505+ox,665+oy,k,f*cl(u/.03)); over(I,POR[1],505-ox,1120+oy,k,f*cl((u-.02)/.03))
# ---- cuadros 3D
class Rd:
    def __init__(s,n,f): 
        s.n=n; s.p=f; s.dir=os.path.isdir(f'{SRC}/{n}')
        if not s.dir:
            k=f-round(SC[n][0]*30); s.pr=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-i',f'{SRC}/{n}.mkv','-vf',f'trim=start_frame={k},setpts=PTS-STARTPTS','-f','rawvideo','-pix_fmt','rgb48le','-'],stdout=subprocess.PIPE,bufsize=W*H*6)
        s.last=None
    def get(s,f):
        if s.dir:
            L=sorted(os.listdir(f'{SRC}/{s.n}')); q=min(L,key=lambda x:abs(int(x[-9:-4])-f))
            return cv2.resize(cv2.imread(f'{SRC}/{s.n}/{q}')[...,::-1],(W,H)).astype(np.float32)/255
        while s.p<=f:
            b=s.pr.stdout.read(W*H*6); 
            if len(b)<W*H*6: break
            s.last=np.frombuffer(b,np.uint16).reshape(H,W,3); s.p+=1
        return s.last.astype(np.float32)/65535
_r={}
def scene(n,f):
    f=min(f,round(SC[n][1]*30)-0); 
    if n not in _r: _r[n]=Rd(n,f)
    return _r[n].get(f)
def zoom(I,z,dx=0,dy=0): return cv2.warpAffine(I,np.array([[z,0,W/2*(1-z)+dx],[0,z,H/2*(1-z)+dy]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
rx,ry=np.meshgrid((np.arange(W)-W/2)/W*2,(np.arange(H)-H/2)/H*2); vig=(1-.20*np.clip(rx**2*.5+ry**2*.55-.15,0,1))[...,None].astype(np.float32)
def grade(I):
    s=cv2.resize(I,(W//4,H//4),interpolation=cv2.INTER_AREA); b=np.maximum(0,s-.72)*1.6; b=cv2.GaussianBlur(b,(0,0),5)*.5+cv2.GaussianBlur(b,(0,0),20)*.5; I=I+cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR)*.45; I*=vig; return np.clip(I,0,1)
ORD=list(SC)
def base(f):
    t=f/FPS
    if FZ[0]<=t<SC['s6'][0]: u=t-FZ[0]; sh=14*math.exp(-u*8); I=zoom(scene('s5',round(FZ[0]*30)),1.02+.05*u+.05*math.exp(-u*12),sh*math.sin(u*80),sh*math.cos(u*70)); g=I.mean(2,keepdims=True); I=I*.45+g*.55; return np.clip(I+.75*math.exp(-u*22),0,1)
    c=[n for n in ORD if SC[n][0]-1e-6<=t<=SC[n][1]+1e-6 and not(n=='s5' and t>=FZ[0])]
    if c==['s2b'] and t>11: return zoom(scene('s2b',f),1+.075*((t-11)/4.2)**1.3)
    if len(c)==1: return scene(c[0],f)
    a,b=c[0],c[1]; u=ss(t,SC[b][0]-.02,SC[a][1]+.02); A=scene(a,f); A=zoom(A,1.075) if a=='s2b' else A; return A*(1-u)+scene(b,f)*u
def intro(t): return 1
_c={}
def cierre(k):
    if not _c:
        _c['p']=subprocess.Popen(['ffmpeg','-v','error','-i','assets/cierre.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE); _c['i']=0
    while _c['i']<=k: _c['f']=np.frombuffer(_c['p'].stdout.read(W*H*3),np.uint8).reshape(H,W,3); _c['i']+=1
    return _c['f']
CB=np.array((10,42,90),np.float32)/255
def frame(f):
    t=f/FPS
    if t>=END-1e-6: return cierre(f-round(END*FPS))
    I=grade(base(f)); I*=1-gtop
    rng=np.random.default_rng(f); g=cv2.resize(rng.standard_normal((H//2,W//2),np.float32),(W,H),interpolation=cv2.INTER_LINEAR); I+=(g*.010)[...,None]
    graphics(I,t); por1(I,t); subs(I,t)
    k=ss(t,64.66,64.97); 
    if k>0: I=I*(1-k)+CB*k
    I+=(rng.random((H,W,1),np.float32)-.5)/255
    return (np.clip(I,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    if '--png' in sys.argv:
        o=sys.argv[1]; os.makedirs(o,exist_ok=True)
        for f in map(int,sys.argv[sys.argv.index('--png')+1].split(',')): _r.clear(); cv2.imwrite(f'{o}/{f:05d}.png',frame(f)[...,::-1])
        sys.exit()
    f0,f1,o=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264rgb','-qp','0','-preset','ultrafast','-threads','1',o],stdin=subprocess.PIPE)
    for f in range(f0,f1): p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait(); print('ok',f0,f1)
