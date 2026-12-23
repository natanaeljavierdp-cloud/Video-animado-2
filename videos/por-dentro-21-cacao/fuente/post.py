import json,re,sys,os,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
os.chdir('/tmp/claude-0/s/730810499583/scratchpad'); cv2.setNumThreads(4)
FPS=24;W,H=1080,1920;NF=1426;HD=6
B=[('A',0),('B',3.30),('C',8.72),('D',11.52),('E',17.5),('F',20.4),('G',24.5),('H',26.88),('G2',31.75),('J',35.5),('K',40.4),('M',46.8),('N',49.7),('Q',57.0)]
TR=dict(B='zoom',C='fog',D='zoom',E='zoom',F='leaf',G='fog',H='leaf',G2='leaf',J='fog',K='leaf',M='choc',N='fog',Q='zoom')
AN={}
def an(n):
    if n not in AN: AN[n]=json.load(open(f'frames/{n}/an.json')) if os.path.exists(f'frames/{n}/an.json') else {}
    return AN[n]
FT={}
def font(s): return FT.setdefault(s,ImageFont.truetype('/usr/share/fonts/opentype/montserrat/Montserrat-Black.otf',s))
YEL=(255,212,0);WHT=(255,255,255)
# ---- textos ----
def wd(t,s): return font(s).getlength(t)
def rgba(parts,s,stroke,gap=None):
    """línea de palabras [(txt,color)] -> imagen RGBA"""
    sp=wd(' ',s) if gap is None else gap; w=sum(wd(p[0],s) for p in parts)+sp*(len(parts)-1); im=Image.new('RGBA',(int(w+4*stroke+8),int(s*1.45+2*stroke)),(0,0,0,0)); d=ImageDraw.Draw(im); x=2*stroke+4; pos=[]
    for t,c in parts:
        if c: d.text((x,im.height/2),t,font=font(s),fill=c,stroke_width=stroke,stroke_fill=(0,0,0,255),anchor='lm')
        x+=wd(t,s)+sp
    return np.array(im).astype(np.float32)
C_={}
def line(parts,s,stroke):
    k=(tuple(parts),s,stroke)
    if k not in C_: C_[k]=rgba(parts,s,stroke)
    return C_[k]
def put(im,r,cx,cy,sc=1.,a=1.):
    if a<=0: return
    if abs(sc-1)>.004: r=cv2.resize(r,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_CUBIC)
    h,w=r.shape[:2]; x0=int(round(cx-w/2)); y0=int(round(cy-h/2)); a0,b0=max(0,x0),max(0,y0); a1,b1=min(W,x0+w),min(H,y0+h)
    if a1<=a0 or b1<=b0: return
    q=r[b0-y0:b1-y0,a0-x0:a1-x0]; al=np.clip(q[...,3:]/255*a,0,1); im[b0:b1,a0:a1]=im[b0:b1,a0:a1]*(1-al)+np.clip(q[...,:3],0,255)*al
def ease(x): x=min(max(x,0),1); return x*x*(3-2*x)
def pop(u): return 1 if u>.22 else .72+.36*ease(u/.13)-.08*ease((u-.13)/.09)
# subtítulos: texto exacto con tiempos de Whisper
TXT="""Te dijeron que el cacao nació en México. Pero la prueba más antigua apareció en Ecuador… y es 1.500 años más vieja. Hoy, tres países se pelean por el mejor. Mira por dentro. La mazorca guarda decenas de semillas, cubiertas por una pulpa blanca y dulce. Pero recién sacadas… no saben a chocolate. Ese sabor aparece cuando se fermentan, se secan y se tuestan. República Dominicana trabaja dos tipos: el Sánchez, que se seca sin fermentar, y el Hispaniola, que se fermenta varios días. Y es uno de los grandes exportadores de cacao orgánico del mundo. Ecuador tiene su propia variedad, el cacao Nacional, famoso por su aroma a flores. ¿Y Venezuela? En Chuao, un pueblo al que se llega por mar, secan el cacao al sol… frente a la iglesia. La misma fruta, y tres maneras de trabajarla. Ahora dime la verdad: ¿cuál es el mejor cacao? ¿El dominicano, el ecuatoriano o el venezolano? Te leo en los comentarios. Síguenos para ver más cosas… por dentro.""".split()
WS=json.load(open('audio/words.json')); assert len(TXT)==len(WS),(len(TXT),len(WS))
KEY=set('cacao méxico ecuador 1.500 tres mejor dentro mazorca semillas pulpa dulce chocolate sabor fermentan secan tuestan república dominicana sánchez hispaniola fermentar fermenta orgánico variedad nacional flores venezuela chuao mar sol iglesia fruta verdad dominicano ecuatoriano venezolano comentarios antigua'.split())
SKIP=[(6.2,8.65),(51.0,52.5),(57.0,60)]
G=[];cur=[];FN=set('el la los las un una de del en a al y o se que su sus por es sin me lo'.split())
for w,t in zip(TXT,WS):
    if any(a<=t['s']<b for a,b in SKIP): 
        if cur: G.append(cur);cur=[]
        continue
    L=' '.join([c[0] for c in cur]+[w])
    if cur and (len(cur)>=4 or len(L)>17):
        tail=[]
        while len(cur)>1 and cur[-1][0].lower() in FN: tail.insert(0,cur.pop())
        G.append(cur);cur=tail
    cur.append((w,t['s'],t['e']))
    if re.search(r'[.,…:?]$',w) and w!='1.500': G.append(cur);cur=[]
if cur: G.append(cur)
i=0
while i<len(G)-1: # evita palabras sueltas muy cortas
    a,b=G[i],G[i+1]
    if len(a)==1 and len(a[0][0])<=3 and not re.search(r'[.,…:?]$',a[0][0]) and len(b)<4: G[i:i+2]=[a+b]
    else: i+=1
def subs(im,t):
    for i,g in enumerate(G):
        t0=g[0][1]-.04; t1=min(g[-1][2]+.35,G[i+1][0][1]-.04 if i+1<len(G) else 99)
        for a,b in SKIP: 
            if g[0][1]<a: t1=min(t1,a)
        if t0<=t<t1:
            s=84
            while sum(wd(w[0].upper(),s) for w in g)+wd(' ',s)*(len(g)-1)>880: s-=2
            now=[k for k,w in enumerate(g) if t>=w[1]-.04]; parts=[]
            for k,w in enumerate(g): c=YEL if re.sub(r'[^\wáéíóúñ.]','',w[0].lower()).strip('.') in KEY else WHT; parts.append((w[0].upper(),c if k in now else None))
            put(im,line(parts,s,9),W/2,250,pop(t-t0) if len(now)==1 else 1+.05*max(0,1-(t-g[now[-1]][1])/.12)); return
LAB=[('D','sem',[('SEMILLAS',YEL)],14.45,17.3,(.70,.71)),('D','pul',[('PULPA',YEL)],15.88,17.3,(.24,.27)),
 ('F','fer',[('FERMENTAR',YEL)],21.7,22.62,(.5,.77)),('F','sec',[('SECAR',YEL)],22.86,23.45,(.5,.74)),('F','tos',[('TOSTAR',YEL)],23.68,24.42,(.62,.30)),
 ('H','san',[('SÁNCHEZ:',YEL),('SIN|FERMENTAR',WHT)],27.1,29.0,(.40,.77)),('H','his',[('HISPANIOLA:',YEL),('|FERMENTADO',WHT)],29.3,31.6,(.42,.79)),
 ('G2','org',[('ORGÁNICO',YEL)],33.9,35.4,(.5,.80)),('J','nac',[('CACAO',WHT),('NACIONAL',YEL)],37.6,39.15,(.5,.80)),('J','flo',[('AROMA A',WHT),('FLORES',YEL)],39.2,40.3,(.30,.31)),
 ('K','chu',[('CHUAO',YEL)],41.9,42.9,(.5,.24)),('K','mar',[('SE LLEGA',WHT),('POR MAR',YEL)],42.45,43.6,(.5,.72)),('K','sol',[('SECADO',WHT),('AL SOL',YEL)],44.75,46.7,(.5,.835))]
def labels(im,t,n):
    for sh,a,parts,t0,t1,(lx,ly) in LAB:
        if not(t0<=t<t1): continue
        d=an(sh).get(str(round(t*FPS)),{}).get(a); 
        if not d: continue
        x,y,z=d; x-=95*(a=='org'); y=min(y,1640) if a!='sol' else min(y,1530); x=min(x,900) if a=='sol' else x; u=t-t0; al=ease(u/.15)*ease((t1-t)/.12); rows=[[]]
        for txt,c in parts:
            for q,seg in enumerate(txt.split('|')):
                if q: rows.append([])
                if seg: rows[-1].append((seg,c))
        # la etiqueta acompaña a la pieza
        LX=lx*W+(np.clip(x,0,W)-W/2)*.18; LY=ly*H+(np.clip(y,0,H)-H/2)*.06; R=[line(r,62,8) for r in rows]; wm=max(r.shape[1] for r in R)/2; LX=np.clip(LX,wm+30,W-wm-60); hh=78*len(R)/2
        ey=LY-hh-4 if y<LY else LY+hh+4; g=ease(u/.28); p0=np.array([LX,ey]); p1=np.array([np.clip(x,20,W-20),np.clip(y,20,H-20)]); p2=p0+(p1-p0)*g; ov=im.copy()
        for th,c in((9,(0,0,0)),(4,(255,255,255))): cv2.line(ov,tuple(int(v*8) for v in p0),tuple(int(v*8) for v in p2),c,th,cv2.LINE_AA,3)
        if g>.95: cv2.circle(ov,tuple(int(v*8) for v in p1),15*8,(0,0,0),-1,cv2.LINE_AA,3); cv2.circle(ov,tuple(int(v*8) for v in p1),10*8,YEL,-1,cv2.LINE_AA,3)
        im[:]=im*(1-al)+ov*al
        for q,r in enumerate(R): put(im,r,LX,LY+(q-(len(R)-1)/2)*78,pop(u),al)
def titles(im,t):
    if 1.25<=t<3.62:
        a=ease((3.62-t)/.22); u=t-1.25; sh=(np.sin(t*90)*9*max(0,1-(t-2.94)/.3) if t>=2.94 else 0)
        put(im,line([('¿NACIÓ',WHT)],118,12),W/2+sh,1395,pop(u),a); put(im,line([('EN',WHT),('MÉXICO?',YEL)],118,12),W/2+sh,1525,pop(max(0,u-.12)),a if u>.12 else 0)
        if t>=2.94:
            g=ease((t-2.94)/.13); ov=im.copy()
            for y,gg in((1395,g),(1525,ease((t-3.0)/.13))):
                x0,x1=(230,850) if y<1400 else (150,930); p=(x0,y+22),(int(x0+(x1-x0)*gg),int(y+22-44*gg))
                if gg>0: cv2.line(ov,*p,(0,0,0),34,cv2.LINE_AA); cv2.line(ov,*p,(232,32,32),20,cv2.LINE_AA)
            im[:]=im*(1-a)+ov*a
    if 6.3<=t<8.66:
        u=(t-6.3)/1.1; v=int(round(1500*(1-(1-min(u,1))**2.2)/10)*10) if u<1 else 1500; s=f'{v//1000}.{v%1000:03d}' if v>=1000 else str(v); a=ease((t-6.3)/.12)*ease((8.66-t)/.12)
        put(im,line([(s,YEL)],196,14),W/2,215,1+.10*np.exp(-max(0,t-7.4)*9)*(t>=7.4),a); put(im,line([('AÑOS MÁS VIEJA',WHT)],78,9),W/2,345,pop(max(0,t-7.2)),a if t>7.2 else 0)
    if 51.05<=t<56.95:
        a=ease((56.95-t)/.15); put(im,line([('¿CUÁL ES EL',WHT)],104,11),W/2,420,pop(t-51.05),a)
        if t>51.6: put(im,line([('MEJOR',WHT),('CACAO?',YEL)],112,12),W/2,545,pop(t-51.6),a)
    if 50.0<=t<56.95:
        f=an('N').get(str(round(t*FPS)),{}).get('F'); a=ease((t-52.4)/.3)*ease((56.95-t)/.15)
        if f:
            for q,(nm,c0) in enumerate(((('REPÚBLICA','DOMINICANA'),52.7),(('ECUADOR',),53.66),(('VENEZUELA',),54.6))):
                bl,br,tl,tr=f[q]; w=abs(br[0]-bl[0]); cx=(bl[0]+br[0])/2; y=max(bl[1],br[1]); k=w/330; 
                if w<60 or not(-300<cx<W+300): continue
                k=min(k,1.9); hw=(142 if q==0 else 104)*k+26; lx=cx+float(np.clip(hw-cx,0,90))-float(np.clip(cx-(W-hw),0,90)); al=ease((t-c0)/.2)*a if t<55.3 else a; yy=y+44*k
                for r in nm: put(im,line([(r,WHT)],84,11),lx,yy,.50*k*pop(max(0,t-c0) if t<55 else 1),al); yy+=48*k
                yy=y+(44+48*2+8)*k; b=int(27*k); ov=im.copy(); p=(int(cx-b),int(yy-b)),(int(cx+b),int(yy+b))
                cv2.rectangle(ov,*p,(0,0,0),int(12*k)+2,cv2.LINE_AA); cv2.rectangle(ov,*p,WHT,int(5*k)+1,cv2.LINE_AA); im[:]=im*(1-al)+ov*al
    if t>=57.0:
        w=[x['s'] for x in WS[-7:]]; R=[(['Síguenos','para ver'],w[0],1340,86),(['más','cosas…'],w[3],1450,86),(['por dentro.'],w[5],1575,122)]
        for r,t0,y,s in R:
            if t>=t0-.04: put(im,line([(x,YEL if 'dentro' in x else WHT) for x in r],s,10),W/2,y,pop(t-t0+.04))
# ---- transiciones ----
def rd(n,i):
    im=cv2.imread(f'frames/{n}/{i:05d}.png'); 
    return im[...,::-1].astype(np.float32) if im is not None else np.zeros((H,W,3),np.float32)
def zoomb(im,z,b):
    o=0
    for k in range(6): s=z*(1+b*k/6); M=np.float32([[s,0,W/2*(1-s)],[0,s,H*.5*(1-s)]]); o=o+cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return o/6
rg=np.random.default_rng(1)
def fb(s): 
    o=0
    for k in range(5): o=o+cv2.resize(rg.random((4*2**k+3,3*2**k+3)).astype(np.float32),(W*2,H),interpolation=cv2.INTER_CUBIC)*.55**k
    return (o-o.min())/(o.max()-o.min())
FOG=cv2.GaussianBlur(fb(0),(0,0),28); LF=[]
A_=cv2.imread('gen/leaf_dark.png',-1).astype(np.float32)
for k in range(6):
    q=A_[(k//4)*512:(k//4+1)*512,(k%4)*256:(k%4+1)*256].copy(); q[...,3]=cv2.GaussianBlur(q[...,3],(0,0),2); q=cv2.resize(q,(1000,1900)); q=cv2.copyMakeBorder(q,120,120,120,120,cv2.BORDER_CONSTANT); M=cv2.getRotationMatrix2D((620,1070),[-70,-110,-55,-95,-125,-80][k],1.05); M[:,2]+=[530-0,80]; q=cv2.warpAffine(q,M,(2300,2300)); q[...,:3]=q[...,2::-1]*.55; q[...,3:]*=1; q[...,3]=cv2.GaussianBlur(q[...,3],(0,0),16); LF.append(q)
def trans(kind,a,b,p):
    s=ease(p)
    if kind=='zoom': return zoomb(a,1+1.5*p**2,.35*p)*(1-s)+zoomb(b,1.30-.30*ease(p),.22*(1-p))*s
    if kind=='fog':
        x=int(W*.6*p); f=FOG[:,x:x+W]; al=np.clip(np.sin(np.pi*p)*1.15*(.42+.6*f),0,.80); al=(1-(1-al)*(1-.93*np.exp(-((p-.5)/.17)**2)))[...,None]; s=ease((p-.38)/.24); o=a*(1-s)+b*s; return o*(1-al)+np.array([214,206,184],np.float32)*(.82+.25*f[...,None])*al
    if kind=='leaf':
        s=ease((p-.3)/.4); o=a*(1-s)+b*s
        for k,q in enumerate(LF): put(o,q,-1150+(p*1.0)*3300+(k-2.5)*170*(1 if k%2 else -1)*.8,H*(.02+.19*k),1)
        return o
    x=np.arange(W,dtype=np.float32); y=np.arange(H,dtype=np.float32)[:,None]; wv=lambda ph:90*np.sin(x*.0065+ph)+45*np.sin(x*.017+ph*2)+130*np.maximum(0,np.sin(x*.011+ph*.7))**6
    e1=-350+(H+800)*ease(p*1.75)+wv(1.3); e0=-700+(H+950)*ease((p-.42)/.58)+wv(4.1); o=np.where((y<e0)[...,None],b,a); m=np.clip((e1-y)/3+.5,0,1)*np.clip((y-e0)/3+.5,0,1)
    d=np.minimum(e1-y,y-e0); sh=.75+.25*np.sin(x*.012+y*.004+p*5); col=np.array([66,30,12],np.float32)*sh[...,None]*1.15+np.array([255,205,150],np.float32)*(np.exp(-((d-26)/11)**2)*.55+np.exp(-((np.sin(x*.009+y*.0016+p*4)-.9)/.08)**2)*.16)[...,None]
    return o*(1-m[...,None])+col*m[...,None]
GR=[cv2.GaussianBlur(rg.normal(size=(H,W,1)).astype(np.float32),(0,0),.7)[...,None]*3.6 for _ in range(6)]
def frame(i):
    t=i/FPS; k=max(j for j,b in enumerate(B) if round(b[1]*FPS)<=i); n=B[k][0]; f=round(B[k][1]*FPS); nx=round(B[k+1][1]*FPS) if k+1<len(B) else 10**9; vis=n
    if k and i<f+HD: im=trans(TR[n],rd(B[k-1][0],i),rd(n,i),(i-f+HD+.5)/(2*HD))
    elif i>=nx-HD: im=trans(TR[B[k+1][0]],rd(n,i),rd(B[k+1][0],i),(i-nx+HD+.5)/(2*HD))
    else: im=rd(n,i)
    if t>=2.94 and t<3.02: im=im*1.0+(1-(t-2.94)/.08)*70
    im=im+GR[(i*5)%6]*(.6+.4*(1-im.mean(2,keepdims=True)/255)); im=np.clip(im,0,255).astype(np.float32).copy(order='C'); titles(im,t); labels(im,t,vis); subs(im,t)
    if t>58.95: im=im*max(0,1-(t-58.95)/.40)
    return np.clip(im+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='prev':
        for x in sys.argv[2].split(','): cv2.imwrite(f'out/q_{float(x):05.2f}.png',frame(round(float(x)*FPS))[...,::-1])
    else:
        ci=subprocess.run(['ffmpeg','-v','error','-i','dl/cierre.mp4','-vf',f'fps={FPS}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout; nc=len(ci)//(W*H*3); D=NF/FPS
        subprocess.run(['ffmpeg','-v','error','-y','-i','audio/mix.wav','-i','dl/cierre.mp4','-filter_complex',f'[0:a]apad,atrim=0:{D},asetpts=N/SR/TB[a];[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad,atrim=0:{nc/FPS},asetpts=N/SR/TB[b];[a][b]concat=n=2:v=0:a=1','-c:a','pcm_s24le','audio/final.wav'],check=True)
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio/final.wav','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-profile:v','high','-level','4.2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart','-shortest',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(NF): p.stdin.write(frame(i).tobytes())
        p.stdin.write(ci); p.stdin.close(); print('fin',p.wait(),nc)
