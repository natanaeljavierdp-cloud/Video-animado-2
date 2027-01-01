# Portadas, sellos y letreros (PIL). Uso: art.py <dir salida>
import sys,os,numpy as np,random,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); D=sys.argv[1]; os.makedirs(D,exist_ok=True)
F=lambda n,s:ImageFont.truetype(f'{H}/fonts/Poppins-{n}.ttf',s)
W,Hh=1408,2000
GOLD=(226,186,104)
def ctext(d,y,t,f,fill,sp=0,cx=W/2):
    w=sum(d.textlength(c,font=f)+sp for c in t)-sp; x=cx-w/2
    for c in t: d.text((x,y),c,font=f,fill=fill,anchor='lm'); x+=d.textlength(c,font=f)+sp
def fit(t,n,mx,s,sp):
    while True:
        f=F(n,s); 
        if sum(f.getlength(c)+sp for c in t)<mx: return f
        s-=4
def globe(d,cx,cy,r,w,c):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=c,width=w)
    for k in(.38,.78): d.ellipse([cx-r*k,cy-r,cx+r*k,cy+r],outline=c,width=w)
    d.line([cx,cy-r,cx,cy+r],fill=c,width=w)
    for k in(-.5,0,.5):
        x=r*math.sqrt(1-k*k); d.line([cx-x,cy+k*r,cx+x,cy+k*r],fill=c,width=w)
def cover(code,name,base):
    im=Image.new('RGB',(W,Hh),base); m=Image.new('L',(W,Hh),0); d=ImageDraw.Draw(im); e=ImageDraw.Draw(m)
    def both(fn): fn(d,GOLD); fn(e,255)
    if name:
        lines=name.split('|'); y=330 if len(lines)==1 else 265
        f=min((fit(l,'Bold',W-250,150,14) for l in lines),key=lambda f:f.size)
        for l in lines: both(lambda q,c,l=l,y=y:ctext(q,y,l,f,c,14)); y+=int(f.size*1.15)
        fl=Image.open(f'{H}/flags/{code}.png').convert('RGB'); fw=880; fh=int(fw*fl.height/fl.width); fl=fl.resize((fw,fh),Image.LANCZOS)
        x0=(W-fw)//2; y0=950-fh//2
        both(lambda q,c:q.rounded_rectangle([x0-14,y0-14,x0+fw+13,y0+fh+13],26,fill=c))
        k=Image.new('L',(fw,fh),0); ImageDraw.Draw(k).rounded_rectangle([0,0,fw-1,fh-1],16,fill=255)
        im.paste(fl,(x0,y0),k); m.paste(0,(x0,y0),k)
    else: both(lambda q,c:globe(q,W/2,860,300,12,c))
    both(lambda q,c:ctext(q,1450,'PASAPORTE',F('SemiBold',120),c,22))
    def chip(q,c):
        x,y=W/2,1720; q.rounded_rectangle([x-95,y-52,x+95,y+52],14,outline=c,width=11); q.ellipse([x-34,y-34,x+34,y+34],outline=c,width=11); q.line([x-95,y,x-34,y],fill=c,width=11); q.line([x+34,y,x+95,y],fill=c,width=11)
    both(chip)
    im.save(f'{D}/cover_{code}.png'); m.save(f'{D}/cover_{code}_m.png')
cover('do','REPÚBLICA|DOMINICANA',(12,32,74)); cover('bo','BOLIVIA',(70,14,24)); cover('mx','MÉXICO',(8,52,40))
cover('ar','ARGENTINA',(14,36,78)); cover('br','BRASIL',(10,34,62)); cover('cl','CHILE',(122,18,28)); cover('xx','',(16,18,24))
# sello
def stamp():
    w,h=1400,620; im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); R=(214,40,40,255); Wt=(255,255,255,255)
    d.rounded_rectangle([20,20,w-20,h-20],60,fill=R); d.rounded_rectangle([52,52,w-52,h-52],40,outline=Wt,width=12)
    ctext(d,215,'VISA',F('Black',250),Wt,24,w/2); ctext(d,432,'REQUERIDA',F('Black',186),Wt,8,w/2)
    rng=np.random.default_rng(3); n=np.asarray(Image.fromarray((rng.random((h//3+1,w//3+1))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))).astype(float)
    a=np.asarray(im).copy(); k=np.clip((n-96)/14,0,1); a[...,3]=(a[...,3]*(.25+.75*k)).astype(np.uint8); Image.fromarray(a).save(f'{D}/stamp.png')
stamp()
def sign(fn,t,w,h,bg,fg,s,sub=None):
    im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im); y=h/2 if not sub else h*.36
    ctext(d,y,t,F('Bold',s),fg,6,w/2)
    if sub: ctext(d,h*.76,sub,F('Medium',int(s*.5)),(170,190,215),4,w/2)
    im.save(f'{D}/{fn}.png')
sign('sign_control','CONTROL MIGRATORIO',2200,360,(11,31,58),(255,255,255),150,'PASAPORTES  ·  PASSPORT CONTROL')
sign('sign_open','ACCESO PERMITIDO',1400,300,(8,70,40),(255,255,255),130)
sign('sign_eeuu','ESTADOS UNIDOS',1800,300,(11,31,58),(255,255,255),150)
def num(n):
    im=Image.new('RGBA',(700,360),(0,0,0,0)); ctext(ImageDraw.Draw(im),180,n,F('Black',300),(255,255,255,255),0,350); im.save(f'{D}/num_{n}.png')
for n in('72','76','155'): num(n)
def screen():
    im=Image.new('RGB',(1200,750),(8,22,44)); d=ImageDraw.Draw(im); d.rectangle([0,0,1200,90],fill=(20,52,92)); d.text((40,45),'VERIFICACIÓN DE VISA',font=F('Bold',46),fill=(255,255,255),anchor='lm')
    d.rounded_rectangle([50,140,380,560],20,fill=(40,70,108)); d.ellipse([150,200,280,330],fill=(120,150,185)); d.ellipse([105,350,325,620],fill=(120,150,185)); d.rectangle([50,560,380,640],fill=(8,22,44))
    for i,(w,c) in enumerate([(560,(90,120,160)),(430,(70,98,135)),(600,(70,98,135)),(380,(70,98,135)),(500,(70,98,135))]): d.rounded_rectangle([440,150+i*78,440+w,188+i*78],12,fill=c)
    d.rounded_rectangle([440,600,1130,690],20,fill=(214,40,40)); im.save(f'{D}/screen.png')
screen()
print('arte listo')
