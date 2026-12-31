"""Textos, subtítulos y unión fuera de RunPod. uso: compose.py DIR_CLIPS ANCLAS_DIR PALABRAS.json FUENTES MEZCLA.wav CIERRE.mp4 SALIDA.mp4 [--t 1,2 DIR]"""
import numpy as np,json,sys,subprocess,os,math,glob
from PIL import Image,ImageDraw,ImageFont
CL,AN,WJ,FD,WAV,CIE,OUT=sys.argv[1:8]; FPS=24; W,H=1080,1920; ND=round(69.80*24)
SEG=[('A1',0,252),('S2',252,451),('B',451,689),('C',689,942),('D',942,1148),('E',1148,1391),('A2',1391,1676)]
A={}
for w,*_ in SEG: A.update({int(k):v for k,v in json.load(open(f'{AN}/{w}.json')).items()})
raw=json.load(open(WJ)); 
TX="""¿*Sancocho|*dominicano,|sancocho *boricua|o *ajiaco *cubano?|Tres islas,|tres ollas,|y solo *una|puede ser|*la *mejor.|Aquí hoy|se *rompe|una *familia.|Porque|por dentro|llevan casi|*lo *mismo:|*yuca,|*plátano,|*maíz,|*carne,|y un caldo|que *levanta|hasta al que|no quería ir|*al *trabajo.|Pero en|*República|*Dominicana|le echan|*siete *carnes.|*¡Siete!|Cuéntalas bien,|que salen de|*cuatro *animales.|El *puerco|entró *tres *veces,|con tres|nombres *distintos.|En *Puerto *Rico|le meten|plátano *maduro,|y hasta|*patitas de cerdo.|Una cucharada|*salada,|otra *dulce,|y un *pie|en el medio.|¡Eso no es|una sopa,|eso es una|*novela!|En *Cuba|se llama *ajiaco,|por el *ají,|el *picante.|¿Y el picante?|*¡Opcional!|Le pusieron|el nombre|y se les *olvidó|el *ingrediente.|Y *ojo,|que hay|algo más:|*nunca pidas|un sancocho|en *Cuba.|Allá,|el *sancocho|es la *sobra|que se le echa|a los *puercos.|¡Vas por|un almuerzo,|y terminas|en el *corral!|Un *solo|caldo,|*tres *banderas,|y ninguna|*abuela|da su brazo|a torcer.|Dime|la *verdad:|¿cuál *olla *gana?|¿La *dominicana,|la *boricua|o la *cubana?|Escribe *tu *isla|en los|*comentarios."""
G=[]; i=0
for g in TX.split('|'):
    ws=[]
    for w in g.split(): k='*' in w; ws.append((w.replace('*',''),k,raw[i][1],raw[i][2])); i+=1
    G.append(ws)
assert i==len(raw)==195,(i,len(raw))
import unicodedata; nn=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if c.isalpha())
bad=[(a[0],b[0]) for a,b in zip([w for g in G for w in g],raw) if nn(a[0])!=nn(b[0])]; print('diferencias guion/Whisper:',bad)
F={}
def font(n,s): 
    if (n,s) not in F: F[n,s]=ImageFont.truetype(f'{FD}/{n}.ttf',s)
    return F[n,s]
YE=(255,214,10,255); WH=(255,255,255,255); C={}
def txt(s,n,size,col,st):
    k=(s,n,size,col,st)
    if k not in C:
        f=font(n,size); b=f.getbbox(s,stroke_width=st); im=Image.new('RGBA',(b[2]-b[0]+16,b[3]-b[1]+20),(0,0,0,0)); d=ImageDraw.Draw(im); d.text((8-b[0]+0,12-b[1]),s,font=f,fill=(0,0,0,150),stroke_width=st,stroke_fill=(0,0,0,150)); im2=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(im2).text((8-b[0],8-b[1]),s,font=f,fill=col,stroke_width=st,stroke_fill=(0,0,0,255)); im.alpha_composite(im2); C[k]=im
    return C[k]
def line(ws,n,size,st,gap): # imagen por palabra con misma línea base
    f=font(n,size); asc=f.getbbox('ÁÍlgj¿',stroke_width=st); x=0; o=[]
    for s,col in ws: b=f.getbbox(s,stroke_width=st); o.append((s,col,x-b[0],b[2]-b[0])); x+=b[2]-b[0]+gap
    return o,x-gap,asc[3]-asc[1],asc[1]
def subs(im,t,y0):
    for j,g in enumerate(G):
        a=g[0][2]; e=G[j+1][0][2] if j+1<len(G) else 69.5
        if e-g[-1][3]>.45: e=g[-1][3]+.40
        if a-.04<=t<e-.0: break
    else: return
    up=[(w[0].upper(),YE if w[1] else WH) for w in g]; size=92
    while True:
        o,w,h,by=line(up,'montserrat',size,11,int(size*.20))
        if w<=900 or size<60: break
        size-=4
    rows=[list(range(len(g)))]
    k=min(1,(t-a+.04)/.13); sc=.72+.28*k+.10*math.sin(math.pi*k)
    lay=Image.new('RGBA',(w+40,h+40),(0,0,0,0)); d=ImageDraw.Draw(lay); f=font('montserrat',size)
    for (s,col,x,_),wd in zip(o,g):
        d.text((20+x,24-by),s,font=f,fill=(0,0,0,130),stroke_width=11,stroke_fill=(0,0,0,130))
    l2=Image.new('RGBA',lay.size,(0,0,0,0)); d=ImageDraw.Draw(l2)
    for (s,col,x,_),wd in zip(o,g):
        d.text((20+x,20-by),s,font=f,fill=col if t>=wd[2]-.04 else WH,stroke_width=11,stroke_fill=(0,0,0,255))
    lay.alpha_composite(l2); paste(im,lay,W/2,y0,sc)
def paste(im,l,cx,cy,sc=1,al=1):
    if sc<=.02: return
    if abs(sc-1)>.004: l=l.resize((max(1,int(l.width*sc)),max(1,int(l.height*sc))),Image.BICUBIC)
    if al<1: l=l.copy(); l.putalpha(l.getchannel('A').point(lambda v:int(v*al)))
    x,y=int(cx-l.width/2),int(cy-l.height/2); sx,sy=max(0,-x),max(0,-y); l=l.crop((sx,sy,l.width,l.height)); im.paste(l,(x+sx,y+sy),l)
def pop(t,a,b): # escala, alfa
    k=min(1,max(0,(t-a)/.16)); s=k+.18*math.sin(math.pi*k); return s,min(1,max(0,(b-t)/.12))
def P(fr,n): 
    x,y,z=A[min(max(fr,0),ND-1)][n]; return x*W,(1-y)*H,z
def lbl(im,t,a,b,s,cx,cy,size,col=WH,fn='anton',st=9):
    if a<=t<b: s0,al=pop(t,a,b); [paste(im,txt(l,fn,size,col,st),cx,cy+i*size*1.12*s0,s0,al) for i,l in enumerate(s.split('\n'))]
clampx=lambda x,l:min(W-60-l/2,max(60+l/2,x))
def lead(im,t,a,b,s,p,q,size=78,col=YE):
    if not(a<=t<b): return
    k=min(1,(t-a)/.18); al=int(255*min(1,(b-t)/.12)); e=(p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k); o=Image.new('RGBA',im.size,(0,0,0,0)) if False else None; d=ImageDraw.Draw(im,'RGBA')
    d.line([p[:2],e],fill=(0,0,0,al),width=11); d.line([p[:2],e],fill=(255,255,255,al),width=5); d.ellipse([p[0]-12,p[1]-12,p[0]+12,p[1]+12],fill=(255,255,255,al),outline=(0,0,0,al),width=4)
    if k>=.6: s0,a2=pop(t,a+.10,b); paste(im,txt(s,'anton',size,col,9),q[0],q[1],s0,a2)
MT=[19.75+.60*i for i in range(7)]; ML=['RES','CHIVO','POLLO','GALLINA','CERDO','COSTILLA AHUMADA','LONGANIZA']
def draw(im,fr):
    t=fr/FPS; sy=535 if 1026<=fr<1093 else 575 if 791<=fr<851 else 262+int(263*min(1,max(0,(fr-11)/7))**1.5) if fr<87 else 262
    # nombres de las tres ollas
    if t<8.2 and not 3.62<=t<4.86:
        for k,(l1,l2),a in (('rd',('SANCOCHO','DOMINICANO'),.54),('pr',('SANCOCHO','BORICUA'),1.38),('cu',('AJIACO','CUBANO'),2.66)):
            x,y,z=P(fr,'arriba_'+k); size=int(min(112,322/z)); hot={'rd':.45<=t<1.42,'pr':1.42<=t<2.52,'cu':2.52<=t<3.62}[k]
            if 4.86<=t<5.62: x,y0,_=P(fr,'olla_'+k); y=1430; size=104
            if -80<x<W+80:
                w_=max(txt(l,'anton',size,WH,8).width for l in (l1,l2)); 
                if t<.45 or t>=5.62 or abs(x-W/2)<330: 
                    if t>=.45: x=min(max(x,w_/2+30),W-w_/2-30) if abs(x-W/2)<330 else x
                    paste(im,txt(l1,'anton',size,WH,8),x,y); paste(im,txt(l2,'anton',size,YE if hot else WH,8),x,y+size*1.14)
    # ingredientes por dentro
    for k,s,a,q in (('yuca','YUCA',13.12,(205,600)),('platano','PLÁTANO',13.64,(850,600)),('maiz','MAÍZ',14.36,(205,1330)),('carne','CARNE',15.02,(860,1330))):
        lead(im,t,a,16.10,s,P(fr,'corte_'+k)[:2],q,92) if a<=t<16.1 else None
    # siete carnes
    for i,(m,s) in enumerate(zip(MT,ML)):
        a=m-.46; b=(MT[i+1]-.46) if i<6 else 23.74
        if a<=t<b: s0,al=pop(t,a,b+.1); paste(im,txt(s,'anton',104 if len(s)<12 else 88,WH,10),W/2+70 if len(s)<12 else W/2+80,1500,s0,al); 
    if MT[0]-.46<=t<23.74:
        n=sum(t>=m-.46 for m in MT); a=MT[n-1]-.46; k=min(1,(t-a)/.2); s0=1+.35*math.sin(math.pi*k); w_=txt(ML[n-1],'anton',104 if len(ML[n-1])<12 else 88,WH,10).width; cx=W/2+(70 if len(ML[n-1])<12 else 80)-w_/2-78; d=ImageDraw.Draw(im); r=66*s0; d.ellipse([cx-r,1500-r,cx+r,1500+r],fill=(214,24,24),outline=(0,0,0),width=8); d.ellipse([cx-r+8,1500-r+8,cx+r-8,1500+r-8],outline=(255,255,255),width=5); paste(im,txt(str(n),'anton',96,WH,6),cx,1500-3,s0)
    # el mismo puerco, tres nombres
    for i,(s,a,b) in enumerate((('CERDO',25.55,26.38),('COSTILLA AHUMADA',26.62,27.53),('LONGANIZA',27.78,28.66))):
        if a<=t<b: x,y,_=P(fr,f'puerco{i+1}'); im0=txt(s,'anton',108 if i!=1 else 92,YE,10); s0,al=pop(t,a,b); paste(im,im0,clampx(W/2+(x-W/2)*.5,im0.width),1490,s0,al)
    lbl(im,t,30.42,31.50,'PLÁTANO MADURO',W/2,1500,98,YE); lbl(im,t,31.76,32.92,'PATITA DE CERDO',W/2,1500,98,YE)
    if 33.80<=t<35.38: x,y,_=P(fr,'cuchara_salada'); lbl(im,t,33.80,35.38,'SALADA',min(max(x,220),860),y+225,92,WH)
    if 34.74<=t<35.40: x,y,_=P(fr,'cuchara_dulce'); lbl(im,t,34.74,35.40,'DULCE',min(max(x+20,220),860),y-190,92,YE)
    if 54.95<=t<57.93:
        k=min(1,(t-54.95)/.25); o=int((1-k)**2*500); al=min(1,(57.93-t)/.12); paste(im,txt('SANCOCHO en Cuba =','montserrat',74,YE,10),W/2-o,1440,1,al); paste(im,txt('sobras para','montserrat',74,WH,10),W/2+o,1535,1,al); paste(im,txt('los puercos','montserrat',74,WH,10),W/2+o,1628,1,al)
    if t>=63.86:
        s0,_=pop(t,63.86,99); paste(im,txt('¿CUÁL OLLA GANA?','anton',132,YE,12),W/2,212,s0); sy=372
        for k,ls,a in (('rd',('REPÚBLICA','DOMINICANA'),63.98),('pr',('PUERTO','RICO'),64.10),('cu',('CUBA',),64.22)):
            if t<a: continue
            x,y,z=P(fr,'nombre_'+k); size=int(min(104,285/z)); s0,_=pop(t,a,99); w_=max(txt(l,'anton',size,WH,9).width for l in ls); x=min(max(x,w_/2+22),W-w_/2-22) if -60<x<W+60 else x; hot={'rd':65.02<=t<66.08,'pr':66.08<=t<66.90,'cu':66.90<=t<67.5}[k]; y=min(y,1500)
            for i,l in enumerate(ls): paste(im,txt(l,'anton',size,YE if hot else WH,9),x,y+i*size*1.14,s0)
    subs(im,t,sy)
    f=min(1,max(0,(69.75-t)/.55))
    return Image.eval(im,lambda v:int(v*f)) if f<1 else im
def frames(p,vf=None):
    pr=subprocess.Popen(['ffmpeg','-v','error','-i',p]+(['-vf',vf] if vf else [])+['-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while True:
        b=pr.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        yield b
if '--t' in sys.argv: # prueba con imágenes sueltas: DIR/00000.png
    i=sys.argv.index('--t'); D=sys.argv[i+2]
    for x in sys.argv[i+1].split(','):
        fr=round(float(x)*24); p=f'{D}/{fr:05d}.png'; im=Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB',(W,H),(90,120,90)); draw(im,fr).save(f'{D}/c_{fr:05d}.jpg',quality=88)
    sys.exit()
part=sys.argv[sys.argv.index('--parte')+1] if '--parte' in sys.argv else None
if part: # un trozo sin pérdida visible, para trabajar en paralelo
    w,a,b=[s for s in SEG if s[0]==part][0]; e=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-qp','4','-preset','ultrafast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'{CL}/_{w}.mkv'],stdin=subprocess.PIPE); n=0
    for fr,bf in zip(range(a,b),frames(f'{CL}/{w}.mkv')): e.stdin.write(draw(Image.frombuffer('RGB',(W,H),bf,'raw','RGB',0,1).copy(),fr).tobytes()); n+=1
    e.stdin.close(); e.wait(); assert n==b-a,(w,n,b-a); print(w,n)
else:
    vf='fps=24,scale=1080:1920:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p,setsar=1'
    ins=sum((['-i',f'{CL}/_{w}.mkv'] for w,*_ in SEG),[]); n=len(SEG); fc=''.join(f'[{i}:v]setsar=1,setpts=PTS-STARTPTS[v{i}];' for i in range(n))+f'[{n}:v]{vf},setpts=PTS-STARTPTS[v{n}];'+''.join(f'[v{i}]' for i in range(n+1))+f'concat=n={n+1}:v=1[v]'
    subprocess.run(['ffmpeg','-y','-v','error']+ins+['-i',CIE,'-i',WAV,'-filter_complex',fc,'-map','[v]','-map',f'{n+1}:a','-r','24','-c:v','libx264','-profile:v','high','-level','4.2','-crf','18','-preset','slow','-g','48','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart',OUT],check=True)
