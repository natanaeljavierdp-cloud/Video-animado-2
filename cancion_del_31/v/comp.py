"""comp.py carpeta_cuadros (salida.mp4 | --sheet hoja.jpg f1,f2,.. [cols]): textos, sellos y subtitulos sobre los cuadros 3D"""
import sys,os,json,math,subprocess,functools; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,plan; from PIL import Image,ImageDraw,ImageFont,ImageFilter; from multiprocessing import Pool
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W,H=1080,1920; T=plan.T; P=plan.S; NAVY=(11,31,58); RED=(214,40,40); WH=(255,255,255); D=sys.argv[1]; NF=round(plan.END*24)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
def pop(u,d=.26): t=min(1,max(0,u/d)); return 1+2.2*(t-1)**3+1.2*(t-1)**2
F=functools.lru_cache(None)(lambda n,s:ImageFont.truetype(f'{R}/fonts/{n}.ttf',s))
@functools.lru_cache(900)
def txt(t,font,size,fill=WH,stroke=0,box=None,pad=(26,12),shadow=1.,rad=14,sc=NAVY):
    f=F(font,size); l,a,r,b=f.getbbox(t,stroke_width=stroke); m=44; top=f.getbbox('É' if any(c in t for c in 'ÁÉÍÓÚÑ') or box is None else 'H',stroke_width=stroke)[1]; base=f.getbbox('H',stroke_width=stroke)[3]
    if box is None: base=max(base,b)
    w=r-l+2*(pad[0] if box else 0); h=base-top+2*(pad[1] if box else 0); im=Image.new('RGBA',(int(w+2*m),int(h+2*m))); xy=(m-l+(pad[0] if box else 0),m-top+(pad[1] if box else 0)); s=Image.new('L',im.size); d=ImageDraw.Draw(s)
    if box: d.rounded_rectangle((m,m,m+w,m+h),rad,fill=170)
    else: d.text((xy[0],xy[1]+5),t,font=f,fill=255,stroke_width=stroke+5)
    s=s.filter(ImageFilter.GaussianBlur(11)).point(lambda v:int(min(255,v*1.1)*.82*shadow)); im.paste((3,9,20,255),(0,0),s); d=ImageDraw.Draw(im)
    if box: d.rounded_rectangle((m,m,m+w,m+h),rad,fill=box)
    d.text(xy,t,font=f,fill=fill,stroke_width=stroke,stroke_fill=sc); return im
def put(c,im,x,y,a=1.,s=1.):
    if a<=.01: return
    if abs(s-1)>.002: im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
    if a<.99: im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a)))
    c.paste(im,(round(x-im.width/2),round(y-im.height/2)),im)
# ---- subtitulos: texto del guion (no el de Whisper) con los tiempos de Whisper
GUION="""¿Esa canción | que te hace llorar | el treinta y uno de diciembre? | Seguro que no es de tu país. | Y alguien se va a enojar. |
Empecemos por México. | El año viejo, | la que suena | en todas las fiestas. | La canta un mexicano, sí, | Tony Camargo. | Pero la escribió un colombiano: | Crescencio Salcedo. | México puso la voz... | y Colombia puso la canción. |
Colombia, | no celebres tanto. | Porque | Faltan cinco pa' las doce, | esa que ustedes lloran | abrazados a la mamá, | no es colombiana. | ¡Es venezolana! | La escribió | Oswaldo Oropeza | y la cantó Néstor Zavarce. |
Y ahora, dominicanos, | agárrense. | Volvió Juanita, | el himno del que regresa | a su tierra en diciembre. | La voz es de | Milly Quezada, | la reina del merengue. | ¿Pero quién la escribió? | Una colombiana: | Esther Forero. |
O sea: | Colombia le escribió | la fiesta | a medio continente... | y Venezuela | la puso a llorar a ella. |
Entonces dime: | ¿quién manda en la música | de fin de año, | Colombia, | Venezuela, | México | o República Dominicana? | ¿Y cuál no puede faltar | en tu casa?"""
w0=json.load(open(f'{R}/assets/palabras.json')); GR=[g.split() for g in GUION.replace('\n',' ').split('|')]; toks=[x for g in GR for x in g]; 
i31=toks.index('treinta'); a,b,_=w0[i31]; k=(b-a)/3; w0=w0[:i31]+[[a,a+k*1.25,'treinta'],[a+k*1.25,a+k*1.6,'y'],[a+k*1.6,b,'uno']]+w0[i31+1:]
assert len(toks)==len(w0),(len(toks),len(w0))
norm=lambda s:''.join(c for c in s.lower() if c.isalpha()); DIF=[(x,y[2]) for x,y in zip(toks,w0) if norm(x)!=norm(y[2])]
YEL=(255,209,71); KEY={norm(x) for x in 'México Colombia Venezuela República Dominicana mexicano colombiano colombiana venezolana dominicanos'.split()}; SONG=("El año viejo,","Faltan cinco pa' las doce,","Volvió Juanita,")
SUB=[];i=0
for g in GR:
    t='  '+' '.join(g); hl=set()
    for s in SONG:
        if s in t: q=s.split(); j=[n for n in range(len(g)) if g[n:n+len(q)]==q][0]; hl|=set(range(j,j+len(q)))
    SUB.append([T(w0[i][0]+.02)-.04,None,[(T(w0[i+n][0]+.02)-.04,x,n in hl or norm(x) in KEY) for n,x in enumerate(g)],T(w0[i+len(g)-1][1]-.02)]); i+=len(g)
for n,s in enumerate(SUB): nx=SUB[n+1][0] if n+1<len(SUB) else 99; s[1]=nx if nx-s[3]<.6 else s[3]+.40
def subs(c,now):
    for a,b,ws,_ in SUB:
        if a<=now<b:
            size=84; f=F('Montserrat',size); sp=21; L=[[]]; ln=0
            for q in ws:
                wd=f.getlength(q[1].upper())
                if ln+wd>860 and L[-1]: L.append([]); ln=0
                L[-1].append((q,wd)); ln+=wd+sp
            cur=[q for q in ws if q[0]<=now]; cur=cur[-1] if cur else None; y=(300 if now<P['s14'] else 245)-50*(len(L)-1)
            for l in L:
                x=W/2-(sum(k[1] for k in l)+sp*(len(l)-1))/2
                for q,wd in l:
                    if q[0]<=now:
                        on=q is cur; u=now-q[0]; t=q[1].upper(); im=word(t,size,on,q[2]); put(c,im,x+wd/2,y,1,.84+.16*min(1,u/.09))
                    x+=wd+sp
                y+=112
@functools.lru_cache(900)
def word(t,size,on,key):
    f=F('Montserrat',size); wd=f.getlength(t); im=Image.new('RGBA',(int(wd)+120,220)); s=Image.new('L',im.size); d=ImageDraw.Draw(s); base=146; d.text((60,base+4),t,font=f,fill=255,stroke_width=11,anchor='ls'); s=s.filter(ImageFilter.GaussianBlur(9)).point(lambda v:int(v*.85)); im.paste((3,9,20,255),(0,0),s); d=ImageDraw.Draw(im)
    if on: d.rounded_rectangle((60-15,base-size*.72-26,60+wd+15,base+19),14,fill=RED)
    d.text((60,base),t,font=f,fill=YEL if key and not on else WH,stroke_width=0 if on else 7,stroke_fill=NAVY,anchor='ls'); return im
# ---- sello de tinta y rotulos
@functools.lru_cache(8)
def seal(t):
    f=F('Anton',148); l,a,r,b=f.getbbox(t); bh=f.getbbox('H'); w,h=r-l+110,bh[3]-bh[1]+90; m=70; im=Image.new('L',(w+2*m,h+2*m)); d=ImageDraw.Draw(im); d.rounded_rectangle((m,m,m+w,m+h),26,fill=255); d.rounded_rectangle((m+12,m+12,m+w-12,m+h-12),17,outline=0,width=7); tm=Image.new('L',im.size); ImageDraw.Draw(tm).text((m+w/2,m+h/2-(bh[1]+bh[3])/2),t,font=f,fill=255,anchor='ma') if 0 else ImageDraw.Draw(tm).text((m+55-l,m+45-bh[1]),t,font=f,fill=255)
    r_=np.random.default_rng(3); n=r_.random((im.height//5+1,im.width//5+1)).astype(np.float32); n=np.asarray(Image.fromarray((n*255).astype(np.uint8)).resize(im.size,Image.BICUBIC),np.float32)/255; g=np.asarray(im,np.float32)/255; tx=np.asarray(tm,np.float32)/255; al=g*np.clip((n-.13)*9,.55,1); ln=(g<.5)&(np.asarray(im.filter(ImageFilter.MaxFilter(17)),np.float32)>200); col=np.zeros((*g.shape,4),np.float32); col[...,:3]=np.array(RED); inner=np.zeros_like(g); ii=Image.new('L',im.size); ImageDraw.Draw(ii).rounded_rectangle((m+12,m+12,m+w-12,m+h-12),17,outline=255,width=7); inner=np.asarray(ii,np.float32)/255
    k=np.clip(tx+inner,0,1)[...,None]; col[...,:3]=col[...,:3]*(1-k)+255*k; bx=Image.new('L',im.size); ImageDraw.Draw(bx).rounded_rectangle((m,m,m+w,m+h),26,fill=255); col[...,3]=np.asarray(bx,np.float32)*np.clip((n-.10)*9,.72,1); o=Image.fromarray(col.astype(np.uint8),'RGBA'); sh=Image.new('RGBA',im.size); sh.paste((3,9,20,190),(0,8),bx); sh=sh.filter(ImageFilter.GaussianBlur(16)); sh.alpha_composite(o); return sh.rotate(7,Image.BICUBIC,expand=True)
SEALS=[(plan.ST[0],P['s6'],'COLOMBIANA',1135),(plan.ST[1],T(32.86)+.04,'VENEZOLANA',1240),(plan.ST[2],P['s13'],'COLOMBIANA',1150)]
def sello(c,now):
    for a,b,t,y in SEALS:
        if a-.10<=now<b: u=now-a; s=1+1.3*max(0,-u/.10)**1.2+.05*math.exp(-max(u,0)*9)*math.cos(u*40)+.008*math.sin(now*3); put(c,seal(t),540,y,min(1,(u+.10)/.06)*(1-ss(b-.12,b,now)),s)
@functools.lru_cache(16)
def rot(name,pais,flag):
    f=F('Anton',84); g=F('Mont800',46); ls=name.split('\n'); lw=max(f.getlength(x) for x in ls); fl=Image.open(f'{R}/assets/{flag}.png').convert('RGB'); fh=62; fw=round(fh*fl.width/fl.height); fl=fl.resize((fw,fh),Image.LANCZOS); w=int(max(lw,fw+22+g.getlength(pais)))+92; h=104*len(ls)+118; m=40; im=Image.new('RGBA',(w+2*m,h+2*m)); s=Image.new('L',im.size); ImageDraw.Draw(s).rounded_rectangle((m,m,m+w,m+h),20,fill=210); im.paste((3,9,20,255),(0,6),s.filter(ImageFilter.GaussianBlur(14))); d=ImageDraw.Draw(im); d.rounded_rectangle((m,m,m+w,m+h),20,fill=(*NAVY,244)); d.rounded_rectangle((m,m,m+16,m+h),8,fill=RED)
    for i,x in enumerate(ls): d.text((m+50,m+98+104*i),x,font=f,fill=WH,anchor='ls')
    y=m+h-88; im.paste(fl,(m+50,y)); d.rectangle((m+50,y,m+50+fw,y+fh),outline=(225,232,242),width=2); d.text((m+50+fw+22,y+fh/2),pais,font=g,fill=WH,anchor='lm'); return im
ROT=[(T(14.60),P['s5a'],'TONY CAMARGO','México','Mexico',1395),(T(17.90),P['s6'],'CRESCENCIO SALCEDO','Colombia','Colombia',1430),(T(32.86),P['s10'],'OSWALDO OROPEZA\nY NÉSTOR ZAVARCE','Venezuela','Venezuela',1420),(T(43.72),P['s12a'],'MILLY QUEZADA','República Dominicana','Republica_Dominicana',1395),(T(49.24),P['s13'],'ESTHER FORERO','Colombia','Colombia',1430)]
def rotulos(c,now):
    for a,b,n,p,f,y in ROT:
        if a<=now<b: u=now-a; e=1-(1-min(1,u/.30))**3; put(c,rot(n,p,f),520-900*(1-e)+4*math.sin(now*1.7),y+3*math.sin(now*2.1),1-ss(b-.10,b,now),1.)
def two(c,l,now,t0,t1,y,sz):
    if t0<=now<t1:
        for i,(t,bx) in enumerate(l):
            u=now-t0-.10*i
            if u>0: put(c,txt(t,'Anton',sz,box=bx,pad=(32,20)),W/2,y+i*(sz+(74 if sz>150 else 44)),(1-ss(t1-.14,t1,now)),pop(u)*(1+.010*math.sin(now*2.6+i)+.035*math.exp(-u*3)))
VIG=None
def frame(f):
    global VIG
    now=f/24; im=Image.open(f'{D}/{f:05d}.png').convert('RGB'); im=im if im.size==(W,H) else im.resize((W,H),Image.LANCZOS); sc=[n for n in plan.ORDER if round(P[n]*24)<=f][-1]; u=(f-round(P[sc]*24))/24; z=1.; dx=dy=0
    if f and u<.21 and sc!='s1': z=1+.09*(1-u/.21)**2
    for h_ in(plan.F0+.08,plan.F7+.02,*plan.ST):
        v=now-h_
        if 0<=v<.40: k=math.exp(-v*11); z=max(z,1+.045*k); dx+=11*k*math.sin(v*95); dy+=11*k*math.cos(v*80)
    if z>1.0005: w2,h2=W/z,H/z; x0=min(max((W-w2)/2+dx,0),W-w2); y0=min(max((H-h2)/2+dy,0),H-h2); im=im.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+w2,y0+h2))
    a=np.asarray(im).astype(np.float32)
    if VIG is None: yy,xx=np.mgrid[0:H,0:W]; r=np.hypot((xx-W/2)/(W*.80),(yy-H/2)/(H*.72)); VIG=(1-.38*np.clip(r-.38,0,1)**1.6)[...,None].astype(np.float32); VIG*=(1-.30*np.exp(-((yy-300)/165.)**2))[...,None].astype(np.float32)
    a*=VIG
    for h_,e_ in((plan.F0,P['s3']),(plan.F7,P['s8a'])):
        if h_<=now<e_: v=now-h_; g=a.mean(2,keepdims=True); k=.30*min(1,v*7) if h_==plan.F7 else .0; a=a+(g-a)*k; a=a+(255-a)*max(0,.55*(1-v/.12))
    if f and u<.13 and sc!='s1': a=a+(np.array((255,225,190),np.float32)-a)*.26*(1-u/.13)
    a+=np.random.default_rng(f).normal(0,1.2,(H,W,1)).astype(np.float32); c=Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)); over(c,now); return c
def over(c,now):
    two(c,(('NO ES DE',NAVY),('TU PAÍS',RED)),now,T(3.85),plan.F0-.02,1160,190)
    two(c,(('¿QUIÉN MANDA EN',NAVY),('LA MÚSICA DEL 31?',RED)),now,T(57.26),plan.END+1,1385,100)
    rotulos(c,now); sello(c,now); subs(c,now)
def fb(f): return frame(f).tobytes()
if __name__=='__main__':
    print('palabras distintas a Whisper:',DIF)
    if sys.argv[2]=='--sheet':
        fs=[int(x) for x in sys.argv[4].split(',')]; n=int(sys.argv[5]) if len(sys.argv)>5 else 5
        with Pool(4) as po: q=[Image.frombytes('RGB',(W,H),b).resize((400,711),Image.LANCZOS) for b in po.map(fb,fs)]
        S=Image.new('RGB',(n*404,((len(q)-1)//n+1)*715)); [S.paste(x,(i%n*404,i//n*715)) for i,x in enumerate(q)]; S.save(sys.argv[3],quality=88); sys.exit()
    a0,b0=(map(int,sys.argv[3].split('-')) if len(sys.argv)>3 else (0,NF)); p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-qp','0','-preset','ultrafast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',sys.argv[2]],stdin=subprocess.PIPE)
    with Pool(4) as po:
        for x in po.imap(fb,range(a0,b0),4): p.stdin.write(x)
    p.stdin.close(); print('ffmpeg',p.wait(),b0-a0)
