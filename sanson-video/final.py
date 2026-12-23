import cv2,numpy as np,json,os,subprocess,sys,math,re
from PIL import Image,ImageDraw,ImageFont
R='/home/user/w/';W,H=1080,1920;f32=np.float32;FPS=24
SH=[('S01',0,5.95),('S03',5.95,8.6),('S04',8.6,14.85),('S05',14.85,16.05),('S06',16.05,17.75),('S07',17.75,18.95),('S08',18.95,21.2),('S09',21.2,23.65),('S10',23.65,25.55),('S11',25.55,26.6),('S12',26.6,30.12),('S13',30.12,34.45),('S14',34.45,38.5),('S15',38.5,41.85),('S16',41.85,44.4),('S16b',44.4,46.55),('S17',46.55,50.75),('S18',50.75,54.45),('S19',54.45,99)]
TR=['fire','page','dust','fire','page','dust','cloth','fire','page','cloth','dust','page','dust','dust','dust','cloth','fire','page'];HW=.27
rg=np.random.default_rng(4)
def ss(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def fb(h,w,n0,oc,seed):
    r=np.random.default_rng(seed);o=np.zeros((h,w),f32);a=1
    for k in range(oc):o+=cv2.resize(r.random((n0*2**k*2+2,n0*2**k+2)).astype(f32),(w,h),interpolation=cv2.INTER_CUBIC)*a;a*=.55
    return (o-o.min())/(o.max()-o.min())
NO=fb(H*2,W,3,6,1);_r=(1-np.abs(np.linspace(-1,1,2*H,dtype=f32)))[:,None];_r=_r*_r*(3-2*_r);NO=NO*_r+np.roll(NO,H,0)*(1-_r);NO=(NO-NO.min())/(NO.max()-NO.min());YY,XX=np.mgrid[0:H,0:W].astype(f32)
def tex(n,s=1.):
    a=cv2.imread(f'{R}tex/{n}/{n}_2K-JPG_Color.jpg').astype(f32)/255;return cv2.resize(a,(W,H),interpolation=cv2.INTER_AREA) if s==1 else a
PAP=np.clip(tex('Paper001')*np.array([.70,.86,.97],f32),0,1);PAP=PAP/PAP.mean()*.74;CL=tex('Fabric030');CL=CL/CL.mean()
def fire(a,b,p,t):
    n=np.roll(NO,-int(t*900)%(2*H),0)[:H];d=(1-YY/H)*.75+n*.75-(1.62-1.75*p)*1.0+0;d=-((1-YY/H)*.7+n*.8-(-.15+1.85*p))
    m=ss(-.05,.09,d)[...,None];e=np.exp(-np.abs(d-.03)/.10);c=np.exp(-np.abs(d-.03)/.035);o=a*0+a*(1-m)+b*m
    g=e[...,None]*np.array([.06,.36,1.],f32)*.95+c[...,None]*np.array([.35,.75,1.],f32)*.75;g=cv2.resize(cv2.GaussianBlur(cv2.resize(g,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),7),(W,H))*.7+g*.55
    return 1-(1-np.clip(o,0,1))*(1-np.clip(g*math.sin(math.pi*min(max(p*1.0,0),1))**.35,0,1))
def page(a,b,p,t):
    e=p*p*(3-2*p);wd=W*(.50+.12*math.sin(p*3.14));x0=(W+wd*1.15+260)-e*(W+wd*2.1+520);x=XX+(YY-H/2)*.16*(1-.6*e)-(YY/H-.5)**2*140;u=(x-(x0-wd))/wd   # curl occupies u in 0..1, fold at u=1
    o=np.where((x>x0)[...,None],b,a);sh=np.exp(-np.clip(x-x0,0,None)/70)*(x>x0)*.65;s2=np.exp(-np.clip(x0-wd-x,0,None)/90)*(x<x0-wd)*.55;o=o*(1-sh-s2)[...,None]
    q=np.clip(u,0,1);ny=np.sin((q-.12)*2.6);L=np.clip(.30+.80*np.clip(ny,0,1)-.55*q**5,0,1.15);pg=np.roll(PAP,int(x0*.8),1)*L[...,None]*np.array([.80,.93,1.02],f32);m=np.clip((u*wd+.5),0,1)*np.clip((1-u)*wd+.5,0,1);return o*(1-m[...,None])+pg*m[...,None]
def cloth(a,b,p,t):
    x=(XX+90*np.sin(YY/H*2.4+p*3))/W-(1.55-3.1*p);w=1.28;q=(x+w/2+.02)/w;f=.5+.5*np.sin(q*52+2.2*np.sin(q*9)+YY/H*1.2+p*5);k=(.16+.62*f**1.6)*(.75+.35*np.sin(q*14+1))
    c=np.roll(CL,int(p*2600)%W,1)*k[...,None]*np.array([.17,.25,.52],f32);m=ss(-.012,.012,q)*ss(-.012,.012,1-q);o=b if p>.5 else a;sh=np.exp(-np.maximum(np.maximum(-q,q-1),0)/.06)*.5*(1-m);o=o*(1-sh[...,None]);o=o*(1-m[...,None])+c*m[...,None]
    return cv2.blur(o.astype(f32),(41,1))*m[...,None]*.7+o*(1-.7*m[...,None])
PT=rg.random((420,6))
def dust(a,b,p,t):
    m=ss(-.18,.18,p*1.5-.25-NO[:H]*1.0+0)[...,None];o=a*(1-m)+b*m;k=math.sin(math.pi*p);lum=float(max(a.mean(),b.mean()));hz=np.roll(NO,int(t*300)%(2*H),0)[:H];g=(hz**2*k*(.10+.75*min(lum,.4)))[...,None]*np.array([.28,.62,1.],f32);L=np.zeros((H//2,W//2,3),f32)
    for q in PT:
        x=(q[0]*1.3-.15+(p-.5)*.35*(q[2]+.4))*W/2;y=(q[1]*1.2-.1-(p-.5)*.25*q[3])*H/2;r=1+q[4]**4*9;cv2.circle(L,(int(x),int(y)),int(r),[float(z*k*(.25+.7*q[5])/(1+r*.25)) for z in(.35,.72,1.)],-1,cv2.LINE_AA)
    g=g+cv2.resize(cv2.GaussianBlur(L,(0,0),1.1),(W,H));return 1-(1-np.clip(o,0,1))*(1-np.clip(g,0,1))
KIND=dict(fire=fire,page=page,cloth=cloth,dust=dust)
def rd(n,f):
    d=f'{R}fr/{n}/'
    for q in(f,f-1,f+1,f-2,f+2):
        im=cv2.imread(f'{d}{q:05d}.jpg')
        if im is not None:return im.astype(f32)/255
    raise SystemExit(f'missing {n} {f}')
def base(f):
    t=f/FPS
    for i,(n,a,b) in enumerate(SH):
        if a<=t<b:break
    if i>0 and t<a+HW:return KIND[TR[i-1]](rd(SH[i-1][0],f),rd(n,f),(t-a+HW)/(2*HW),t)
    if i<len(SH)-1 and t>b-HW:return KIND[TR[i]](rd(n,f),rd(SH[i+1][0],f),(t-b+HW)/(2*HW),t)
    return rd(n,f)
# ------------- subtitles: groups | separated, * = keyword (gold) ------------------
SUB='''A *Sansón no|lo venció|un corte de *pelo.|Perdió algo|mucho *peor,|y ni cuenta|se dio.|Antes de nacer|fue *apartado|para *Dios.|Esa *consagración|tenía *señales:|no beber *vino,|no tocar *muertos,|no cortarse|el *cabello.|Sigue las *pistas.|Sacó *miel|del cadáver|de un *león.|Jugó con|su *llamado|una y otra vez.|Hasta que le contó|su *secreto|a *Dalila|y, mientras *dormía,|le cortaron|el *cabello.|Se despierta|*seguro de que|va a escapar,|como siempre.|Y ahí está|la *clave,|en *Jueces,|capítulo *dieciséis,|versículo *veinte:|«No sabía|que *Jehová|ya se había|*apartado de él.»|Su *fuerza|nunca fue|el pelo.|Era *Dios.|Y hay algo más.|*Ciego y|*encadenado,|el cabello le|volvió a *crecer.|Pero antes de|su *última *hazaña,|no confió|en su pelo.|*Oró.|¿Puede alguien|*alejarse de *Dios|~sin darse cuenta?|¿Tú qué *crees?|Sígueme en|*Versículo|*y *Contexto.|Porque un|versículo|*sin *contexto…|es solo|media *historia.'''
WD=[w for w in json.load(open(R+'words.json'))]
def norm(s):
    import unicodedata;return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
toks=[(gi,w) for gi,gr in enumerate(SUB.split('|')) for w in gr.lstrip('~').split()]
def align():
    import difflib
    A=[norm(w) for _,w in toks];B=[norm(w[2]) for w in WD];st=[None]*len(A);en=[None]*len(A)
    for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,A,B,autojunk=False).get_opcodes():
        if i2>i1 and j2>j1:
            for q,i in enumerate(range(i1,i2)):
                a,b=WD[j1][0],WD[j2-1][1]
                if i2-i1==j2-j1:st[i],en[i]=WD[j1+q][0],WD[j1+q][1]
                else:st[i],en[i]=a+(b-a)*q/(i2-i1),a+(b-a)*(q+1)/(i2-i1)
        if tag!='equal':print(tag,A[i1:i2],B[j1:j2])
    for i in range(len(st)):
        if st[i] is None:st[i]=(en[i-1] if i else 0);en[i]=st[i]+.12
    return st,en
FN='/usr/share/fonts/opentype/inter/Inter-Black.otf';CR=(247,244,236);GD=(233,178,72);NB=(14,26,43)
def layout():
    st,en=align();G=[]
    for gi,gr in enumerate(SUB.split('|')):
        ix=[i for i,(q,_) in enumerate(toks) if q==gi];G.append(dict(big=gr[0]=='~',w=[(toks[i][1].lstrip('*'),toks[i][1][0]=='*',st[i],en[i]) for i in ix]))
    for k,q in enumerate(G):
        q['a']=q['w'][0][2]-.04;nx=G[k+1]['w'][0][2]-.04 if k+1<len(G) else 60.6;q['b']=min(nx,q['w'][-1][3]+.55)
    return G
def drawgrp(q,n):
    key=(id(q),n)
    if key in _c:return _c[key]
    S=2;big=q['big'];fs=150 if big else 96
    ws=[w[0] for w in q['w']];ws=['¿'*(i==0)+w.upper() for i,w in enumerate(ws)] if big else ws;lines=[]
    while True:
        F=ImageFont.truetype(FN,fs*S);sp=F.getlength(' ');lines=[[]];x=0
        for i,w in enumerate(ws):
            l=F.getlength(w)
            if lines[-1] and x+sp+l>(1000 if big else 950)*S or (big and i==1) or (big and i==2):lines.append([]);x=0
            lines[-1].append((i,w,l));x+=l+(sp if len(lines[-1])>1 else 0)
        if len(lines)<=(3 if big else 2) and max(sum(z[2] for z in L)+sp*(len(L)-1) for L in lines)<=(1000 if big else 950)*S:break
        fs-=4
    im=Image.new('RGBA',(W*S,1000*S),(0,0,0,0));d=ImageDraw.Draw(im);sw=int(fs*.13*S);lh=fs*1.10*S;y=60*S
    for L in lines:
        x=(W*S-sum(z[2] for z in L)-sp*(len(L)-1))/2
        for i,w,l in L:
            if i<n:d.text((x,y),w,font=F,fill=GD if (q['w'][i][1] or big and i==2) else CR,stroke_width=sw,stroke_fill=NB)
            x+=l+sp
        y+=lh
    im=im.resize((W,1000),Image.LANCZOS);a=np.asarray(im,f32)/255;al=a[...,3];sh=cv2.GaussianBlur(np.roll(al,6,0),(0,0),9)*.55
    _c[key]=(a[...,2::-1].copy(),al,sh);return _c[key]
_c={}
def subs(im,t,G):
    for q in G:
        if q['a']<=t<q['b']:
            n=sum(t>=w[2]-.04 for w in q['w']);rgb,al,sh=drawgrp(q,n);y0=560 if q['big'] else 118;k=min(1,(t-q['a'])/.10+.35)*min(1,(q['b']-t)/.06+.3)
            last=t-(q['w'][n-1][2]-.04);sc=1+.035*max(0,1-last/.12)*(1 if n else 0)
            if sc>1.001:
                M=cv2.getRotationMatrix2D((W/2,170),0,sc);rgb,al,sh=[cv2.warpAffine(z,M,(W,1000)) for z in(rgb,al,sh)]
            h=min(1000,H-y0);r=im[y0:y0+h];A=(al[:h]*k)[...,None];r[:]=r*(1-(sh[:h]*k)[...,None])*(1-A)+rgb[:h]*A
            return im
    return im
v=np.hypot((XX/W-.5)*1.05,(YY/H-.5)*.95);VIG=(1-.42*ss(.34,.78,v))[...,None].astype(f32);GR=[rg.normal(size=(H,W)).astype(f32) for _ in range(6)];GR=[cv2.GaussianBlur(q,(0,0),.7)*.0145 for q in GR]
CREAM=None
def frame(f,G):
    t=f/FPS;im=base(f).astype(f32)*VIG;im=im+(GR[f%6] if (f//6)%2 else np.roll(GR[f%6][::-1],f*37%W,1))[...,None]*(.6+.8*np.sqrt(np.clip(im.mean(-1,keepdims=True),0,1)));im=np.clip(im,0,1)
    im=im*float(1-ss(60.35,60.95,t))*float(ss(-.10,.12,t));im=subs(im,t,G);return (np.clip(im,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    G=layout()
    if sys.argv[1]=='sub':
        for q in G:print(round(q['a'],2),round(q['b'],2),' '.join(w[0]+('*' if w[1] else '') for w in q['w']))
    elif sys.argv[1]=='t':
        ims=[cv2.resize(frame(int(float(a)*24),G),(432,768),interpolation=cv2.INTER_AREA) for a in sys.argv[2:]];cv2.imwrite(R+'pv/f.jpg',np.hstack(ims))
    else:
        nf=int(61.0*24);cr='/home/user/w/cierre/cierre-versiculo-y-contexto.mp4'
        p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -i {cr} -i {R}mix.wav -filter_complex "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[a];[1:v]fps=24,scale={W}:{H},format=yuv420p,setsar=1[b];[a][b]concat=n=2:v=1[v]" -map "[v]" -map 2:a -c:v libx264 -crf 18 -preset slow -profile:v high -level 4.2 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -x264-params aq-mode=3 -c:a aac -b:a 320k -ar 48000 -t 65.5 -movflags +faststart {sys.argv[2]}',shell=True,stdin=subprocess.PIPE)
        from concurrent.futures import ThreadPoolExecutor
        import itertools
        with ThreadPoolExecutor(3) as ex:
            for s in range(0,nf,12):
                for im in ex.map(lambda f:frame(f,G),range(s,min(nf,s+12))):p.stdin.write(im.tobytes())
        p.stdin.close();print('exit',p.wait())
