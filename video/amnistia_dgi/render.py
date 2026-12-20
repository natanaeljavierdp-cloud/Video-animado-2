# Sandoval Legal — Amnistía fiscal DGI. Motion graphics 2D (PIL + numpy) -> ffmpeg
import json, math, sys, os, calendar, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H, SS, FPS = 1080, 1920, 2, 30
WORK = sys.argv[1] if len(sys.argv) > 1 else "."
WORDS = json.load(open(os.path.join(WORK, "words_edit.json")))
MAIN_END = 66.30
NAVY=(11,31,58); NAVY_L=(26,58,102); NAVY_D=(5,14,29); GOLD=(201,162,39); GOLD_L=(236,204,98)
SILVER=(192,192,192); WHITE=(255,255,255); RED=(214,52,52); PAPER=(245,242,234); INK=(30,38,52)
FD="/usr/share/fonts/opentype/inter/"; FS="/usr/share/fonts/truetype/freefont/"
FONTS={"bl":FD+"Inter-Black.otf","eb":FD+"Inter-ExtraBold.otf","b":FD+"Inter-Bold.otf","sb":FD+"Inter-SemiBold.otf",
       "m":FD+"Inter-Medium.otf","num":FD+"InterDisplay-Black.otf","serif":FS+"FreeSerifBold.ttf","serifi":FS+"FreeSerifBoldItalic.ttf"}
_fc={}
def F(k,s):
    key=(k,max(2,int(round(s))))
    if key not in _fc: _fc[key]=ImageFont.truetype(FONTS[k],key[1])
    return _fc[key]
def cl(x,a=0,b=1): return max(a,min(b,x))
def P(t,a,d): return cl((t-a)/d) if d>0 else float(t>=a)
def eo(x): return 1-(1-x)**3
def eio(x): return 4*x**3 if x<.5 else 1-(-2*x+2)**3/2
def eback(x,s=1.8): x-=1; return 1+(s+1)*x**3+s*x**2
def lerp(a,b,x): return a+(b-a)*x
def W_(i): return WORDS[i]["s"]

# ---------------- drawing wrapper (1x coords, 2x canvas) ----------------
class D:
    def __init__(s,im): s.im=im; s.d=ImageDraw.Draw(im,"RGBA"); s.ga=1.0; s.ox=0; s.oy=0
    def c(s,col,a=1.0):
        base=col[3]/255 if len(col)==4 else 1
        return (col[0],col[1],col[2],int(255*cl(base*a*s.ga)))
    def X(s,x): return (x+s.ox)*SS
    def Y(s,y): return (y+s.oy)*SS
    def rect(s,x0,y0,x1,y1,fill=None,outline=None,w=2,r=0,a=1.0):
        if x1<=x0 or y1<=y0: return
        b=[s.X(x0),s.Y(y0),s.X(x1),s.Y(y1)]
        rr=min(r*SS,(b[2]-b[0])/2,(b[3]-b[1])/2)
        s.d.rounded_rectangle(b,radius=rr,fill=s.c(fill,a) if fill else None,outline=s.c(outline,a) if outline else None,width=int(w*SS))
    def ell(s,cx,cy,rx,ry=None,fill=None,outline=None,w=2,a=1.0):
        ry=rx if ry is None else ry
        s.d.ellipse([s.X(cx-rx),s.Y(cy-ry),s.X(cx+rx),s.Y(cy+ry)],fill=s.c(fill,a) if fill else None,outline=s.c(outline,a) if outline else None,width=int(w*SS))
    def arc(s,cx,cy,r,a0,a1,col,w,a=1.0):
        s.d.arc([s.X(cx-r),s.Y(cy-r),s.X(cx+r),s.Y(cy+r)],a0,a1,fill=s.c(col,a),width=int(w*SS))
    def line(s,pts,col,w=2,a=1.0):
        s.d.line([(s.X(x),s.Y(y)) for x,y in pts],fill=s.c(col,a),width=int(w*SS),joint="curve")
    def poly(s,pts,fill,a=1.0,outline=None,w=2):
        s.d.polygon([(s.X(x),s.Y(y)) for x,y in pts],fill=s.c(fill,a) if fill else None,outline=s.c(outline,a) if outline else None,width=int(w*SS))
    def text(s,x,y,txt,font,col,a=1.0,anchor="mm",stroke=0,scol=NAVY_D,track=0):
        f=F(*font)
        if track:
            tw=s.tw(txt,font,track); 
            if anchor[0]=="m": x0=x-tw/2
            elif anchor[0]=="r": x0=x-tw
            else: x0=x
            for ch in txt:
                s.text(x0,y,ch,font,col,a,"l"+anchor[1],stroke,scol); x0+=s.tw(ch,font)+track
            return
        A=cl((col[3]/255 if len(col)==4 else 1)*a*s.ga)
        if A<=0.004 or not txt.strip(): return
        fnt=F(font[0],font[1]*SS); X,Y=s.X(x),s.Y(y); sw=int(stroke*SS)
        b=s.d.textbbox((X,Y),txt,font=fnt,anchor=anchor,stroke_width=sw)
        bx0,by0=int(math.floor(b[0]))-2,int(math.floor(b[1]))-2
        w,h=int(b[2]-bx0)+4,int(b[3]-by0)+4
        lut=[int(v*A) for v in range(256)]
        if sw:
            m=Image.new("L",(w,h),0); ImageDraw.Draw(m).text((X-bx0,Y-by0),txt,font=fnt,anchor=anchor,fill=255,stroke_width=sw,stroke_fill=255)
            s.im.paste(tuple(scol[:3]),(bx0,by0,bx0+w,by0+h),m.point(lut))
        m=Image.new("L",(w,h),0); ImageDraw.Draw(m).text((X-bx0,Y-by0),txt,font=fnt,anchor=anchor,fill=255)
        s.im.paste(tuple(col[:3]),(bx0,by0,bx0+w,by0+h),m.point(lut))
    def tw(s,txt,font,track=0):
        return F(font[0],font[1]*SS).getlength(txt)/SS+track*max(0,len(txt)-1)
def fit(txt,k,size,maxw,track=0):
    while size>10 and F(k,size).getlength(txt)+track*(len(txt)-1)>maxw: size-=2
    return (k,size)

# ---------------- background (2x) ----------------
def make_bg():
    rng=np.random.default_rng(7)
    h,w=H*SS,W*SS
    yy,xx=np.mgrid[0:h:4,0:w:4].astype(np.float32)
    cx,cy=w/2,h*0.45
    d=np.sqrt(((xx-cx)/w)**2+((yy-cy)/h*0.75)**2)
    g=np.clip(1-d*1.6,0,1)[...,None]
    top=np.array([19,46,84],np.float32); bot=np.array(NAVY_D,np.float32)
    img=bot+(top-bot)*g
    small=Image.fromarray(img.astype(np.uint8)).resize((w,h),Image.BICUBIC)
    # cloudy texture
    n=Image.fromarray((rng.random((h//16,w//16))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
    na=(np.asarray(n,np.float32)/255-0.5)*18
    arr=np.asarray(small,np.float32)+na[...,None]*np.array([0.6,0.8,1.0])
    # fine diagonal hatch (paper / news texture)
    hatch=((np.add.outer(np.arange(h),np.arange(w))//6)%14==0).astype(np.float32)*3
    arr+=hatch[...,None]
    # faint grid lines
    gl=np.zeros((h,w),np.float32); gl[::120,:]=5; gl[:,::120]=5
    arr+=gl[...,None]*np.array([0.5,0.6,0.8])
    return Image.fromarray(np.clip(arr,0,255).astype(np.uint8))

def make_overlay():
    o=Image.new("RGBA",(W*SS,H*SS),(0,0,0,0)); dd=D(o)
    # vignette
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    d=np.sqrt(((xx-W/2)/(W*0.62))**2+((yy-H/2)/(H*0.6))**2)
    v=(np.clip((d-0.55)/0.6,0,1)**1.6*200).astype(np.uint8)
    top=np.clip((470-yy)/470,0,1)**1.3*150  # darker band behind subtitles
    va=np.maximum(v,top.astype(np.uint8))
    vig=Image.fromarray(np.dstack([np.full_like(va,3),np.full_like(va,8),np.full_like(va,18),va])).resize((W*SS,H*SS),Image.BICUBIC)
    o=Image.alpha_composite(o,vig); dd=D(o)
    # marco informativo (aro plateado + filo dorado)
    dd.rect(20,20,W-20,H-20,outline=SILVER,w=3,r=38,a=0.85)
    dd.rect(32,32,W-32,H-32,outline=GOLD,w=1.6,r=30,a=0.9)
    for (x,y,sx,sy) in [(32,32,1,1),(W-32,32,-1,1),(32,H-32,1,-1),(W-32,H-32,-1,-1)]:
        dd.line([(x+sx*8,y+sy*90),(x+sx*8,y+sy*8),(x+sx*90,y+sy*8)],GOLD,w=5)
    # badge: aro plateado + S dorada
    bx,by=104,214
    dd.ell(bx,by,40,fill=NAVY,outline=SILVER,w=5)
    dd.ell(bx,by,31,outline=GOLD,w=2)
    dd.text(bx,by+2,"S",("serif",46),GOLD_L)
    dd.text(158,by-12,"SANDOVAL LEGAL",("b",28),WHITE,anchor="lm",track=3)
    dd.text(158,by+20,"INFORMA",("sb",19),GOLD,anchor="lm",track=6)
    dd.line([(158,by+40),(560,by+40)],GOLD,w=1.2,a=0.6)
    dd.text(W-66,by-4,"DIC · 2026",("sb",22),SILVER,anchor="rm",track=3)
    return o.reduce(SS)

TICKER="LEY 30-26 · ARTÍCULO 8 · AMNISTÍA FISCAL · PLAZO HASTA EL 31 DE DICIEMBRE · NO HAY PRÓRROGA · SANDOVAL LEGAL · DONDE LA LEY SE ENTIENDE · "

# ---------------- generic pieces ----------------
def chip(d,t,t0,y,txt,x=540):
    p=eo(P(t,t0,0.35)); 
    if p<=0: return
    f=("eb",30); w=d.tw(txt,f,4)+56
    d.rect(x-w/2*p,y-27,x+w/2*p,y+27,fill=NAVY_D,outline=GOLD,w=2.5,r=27,a=p)
    if p>0.6: d.text(x,y,txt,f,GOLD_L,a=P(t,t0+0.18,0.2),track=4)

def stamp_img(txt,size=330,col=GOLD,rot=-14):
    s=Image.new("RGBA",(size*SS,size*SS),(0,0,0,0)); dd=D(s); c=size/2
    dd.ell(c,c,c-14,fill=(5,14,29,170))
    dd.ell(c,c,c-10,outline=col,w=14); dd.ell(c,c,c-30,outline=col,w=4)
    dd.text(c,c+6,txt,("bl",size*0.44),GOLD_L,stroke=2,scol=(120,90,10))
    for i in range(14):
        a=i/14*2*math.pi; dd.ell(c+math.cos(a)*(c-20),c+math.sin(a)*(c-20),2.5,fill=col)
    return s.rotate(rot,resample=Image.BICUBIC,expand=False)
STAMP=None

def paste_scaled(d,img,cx,cy,scale,alpha):
    if scale<=0.01 or alpha<=0: return
    w=int(img.width*scale); h=int(img.height*scale)
    im=img.resize((max(1,w),max(1,h)),Image.BICUBIC)
    if alpha<1 or d.ga<1:
        a=im.getchannel("A").point(lambda v:int(v*alpha*d.ga)); im.putalpha(a)
    d.im.paste(im,(int(d.X(cx)-w/2),int(d.Y(cy)-h/2)),im)

def person(d,cx,cy,s,col,a=1.0):
    d.ell(cx,cy-24*s,20*s,fill=col,a=a)
    d.d.chord([d.X(cx-42*s),d.Y(cy+2*s),d.X(cx+42*s),d.Y(cy+86*s)],180,360,fill=d.c(col,a))
def building(d,cx,cy,s,col,acc,a=1.0):
    d.rect(cx-40*s,cy-58*s,cx+40*s,cy+52*s,fill=col,r=3*s,a=a)
    for r in range(4):
        for c in range(3):
            d.rect(cx-28*s+c*20*s,cy-46*s+r*21*s,cx-18*s+c*20*s,cy-34*s+r*21*s,fill=acc,a=a)
    d.rect(cx-9*s,cy+30*s,cx+9*s,cy+52*s,fill=NAVY_D,a=a)
    d.rect(cx-52*s,cy+50*s,cx+52*s,cy+56*s,fill=col,a=a)
def house_doc(d,cx,cy,s,col,acc,a=1.0):
    d.poly([(cx-52*s,cy-4*s),(cx-8*s,cy-50*s),(cx+36*s,cy-4*s)],col,a=a)
    d.rect(cx-42*s,cy-6*s,cx+26*s,cy+50*s,fill=col,a=a)
    d.rect(cx-20*s,cy+16*s,cx-2*s,cy+50*s,fill=NAVY_D,a=a)
    # documento
    x0,y0=cx+12*s,cy-6*s
    d.poly([(x0,y0),(x0+40*s,y0),(x0+54*s,y0+14*s),(x0+54*s,y0+66*s),(x0,y0+66*s)],WHITE,a=a,outline=NAVY_D,w=2)
    for i in range(3): d.rect(x0+8*s,y0+20*s+i*12*s,x0+44*s,y0+24*s+i*12*s,fill=(120,130,150),a=a)
    d.ell(x0+40*s,y0+58*s,7*s,fill=acc,a=a)
def ring_icon(d,cx,cy,r,a=1.0):
    d.ell(cx,cy,r,fill=NAVY_D,outline=SILVER,w=6,a=a)
    d.ell(cx,cy,r-12,outline=GOLD,w=2,a=a)

# ---------------- scenes ----------------
FREEZES=[(W_(22),W_(26)-0.05),(W_(106),W_(109)-0.05)]
def ft(t,i):  # frozen time for scene content
    f0,f1=FREEZES[i]; return min(t,f0)

def s1_receipt(d,t):
    tf=ft(t,0); f0=FREEZES[0][0]
    rows=[("Recargos 2021",0.55),("Recargos 2022",1.25),("Recargos 2023",1.95),("Intereses 2024",2.65),("Intereses 2025",3.35)]
    n=sum(1 for _,ta in rows if tf>=ta)
    grow=sum(eo(P(tf,ta,0.3)) for _,ta in rows)
    x0,x1,y0=225,855,575
    y1=y0+300+grow*64+210
    sc=1.0
    # shadow + paper
    d.rect(x0+14,y0+18,x1+14,y1+18,fill=(0,0,0,110),r=10)
    d.rect(x0,y0,x1,y1,fill=PAPER,r=10)
    zz=[]; k=0; x=x0
    while x<x1: zz+=[(x,y1),(min(x+15,x1),y1+14)]; x+=30
    d.poly([(x0,y1-2)]+zz+[(x1,y1-2)],PAPER)
    d.rect(x0,y0,x1,y0+16,fill=RED,r=6)
    d.text(540,y0+70,"ESTADO DE CUENTA",("serif",46),INK)
    d.text(540,y0+118,"Ejemplo ilustrativo · Contribuyente",("m",22),(110,115,125))
    d.line([(x0+40,y0+152),(x1-40,y0+152)],(150,150,150),w=2)
    d.text(x0+40,y0+196,"Impuesto original",("sb",30),INK,anchor="lm")
    d.text(x1-40,y0+196,"RD$ 150,000",("b",30),INK,anchor="rm")
    for i,(lab,ta) in enumerate(rows):
        p=eo(P(tf,ta,0.3))
        if p<=0: continue
        yy=y0+258+i*64
        val=int(18000*(1.45**i)*min(1,(tf-ta+0.2)/0.6+0.3)) 
        d.text(x0+40-30*(1-p),yy,lab,("sb",28),INK,a=p,anchor="lm")
        d.text(x1-40,yy,f"+ RD$ {val:,}",("b",28),RED,a=p,anchor="rm")
    yb=y0+300+grow*64
    d.line([(x0+40,yb-14),(x1-40,yb-14)],(150,150,150),w=2)
    d.text(x0+40,yb+30,"RECARGOS + INTERESES",("eb",28),RED,anchor="lm",track=1)
    v=int(312480*cl(tf/f0)**1.5)
    if tf<f0: v+=int((tf*997)%97)*13
    d.text(540,yb+118,f"RD$ {v:,}",("num",92),RED)
    # flecha subiendo
    ax=x1-30; ay=yb+40
    if tf<f0:
        bob=math.sin(tf*14)*5
        d.poly([(ax-16,ay+8+bob),(ax,ay-14+bob),(ax+16,ay+8+bob)],RED)
    # freeze: oscurecer + sello NO
    if t>=f0:
        p=P(t,f0,0.12)
        d.rect(-40,-40,W+40,H+40,fill=(5,14,29),a=0.42*p)
        s=lerp(2.3,1.0,eo(P(t,f0,0.16)))
        paste_scaled(d,STAMP,540,930,s,P(t,f0,0.08))

def s1_calendar(d,t):
    t0=W_(26)
    cx,cy=540,900
    p=eo(P(t,t0,0.4))
    x0,x1,y0,y1=290,790,600,1180
    d.rect(x0+12,y0+16,x1+12,y1+16,fill=(0,0,0,110),r=24)
    d.rect(x0,y0,x1,y1,fill=PAPER,r=24)
    d.rect(x0,y0,x1,y0+120,fill=GOLD,r=24); d.rect(x0,y0+90,x1,y0+120,fill=GOLD)
    d.text(cx,y0+62,"DICIEMBRE",("bl",50),NAVY,track=4)
    for rx in (x0+110,x1-110):
        d.rect(rx-11,y0-34,rx+11,y0+28,fill=SILVER,r=10); d.ell(rx,y0+30,8,fill=NAVY_D)
    # número que baja 31 -> 11
    tn=W_(29)
    k=P(t,t0+0.1,tn-t0-0.1)
    num=int(round(lerp(31,11,eio(k))))
    flip=(t*12)%1 if k<1 else 1
    d.text(cx,y0+300,str(num),("num",250),NAVY)
    d.text(cx,y0+470,"DÍAS",("bl",56),RED,track=8)
    pq=eback(P(t,tn,0.35))
    if pq>0:
        d.text(cx,1300,"QUEDAN 11 DÍAS",fit("QUEDAN 11 DÍAS","bl",86,800),GOLD_L,a=cl(pq),stroke=3)
    d.text(cx,1376,"Plazo: 31 de diciembre",("sb",34),SILVER,a=P(t,W_(31),0.3))

def s2_doc(d,t):
    x0,x1,y0,y1=170,910,575,1370
    d.rect(x0+14,y0+18,x1+14,y1+18,fill=(0,0,0,120),r=18)
    d.rect(x0,y0,x1,y1,fill=(15,38,70),outline=SILVER,w=3,r=18)
    d.rect(x0+16,y0+16,x1-16,y1-16,outline=GOLD,w=1.5,r=12)
    d.text(540,y0+66,"DOCUMENTO LEGAL",("sb",24),SILVER,track=8)
    # sello
    sp=eo(P(t,W_(33),0.5)); sx,sy=x1-70,y0+70
    d.ell(sx,sy,36*sp,outline=GOLD,w=3); d.ell(sx,sy,27*sp,outline=GOLD,w=1.5)
    if sp>0.5:
        d.line([(sx-14,sy-6),(sx+14,sy-6)],GOLD,w=2); d.line([(sx,sy-14),(sx,sy+12)],GOLD,w=2)
        d.ell(sx-14,sy+4,6,outline=GOLD,w=2); d.ell(sx+14,sy+4,6,outline=GOLD,w=2)
    pl=eo(P(t,W_(42),0.4))
    if pl>0: d.text(540,y0+200+30*(1-pl),"Ley 30-26",("serif",128),WHITE,a=pl)
    pa=eo(P(t,W_(38),0.4))
    if pa>0: 
        txt="·  Artículo 8  ·"; f=("serif",62)
        d.text(540,y0+320,txt,f,GOLD_L,a=pa)
    pd=eo(P(t,W_(42)+0.2,0.5)); 
    d.line([(540-300*pd,y0+390),(540+300*pd,y0+390)],GOLD,w=2)
    pp=eo(P(t,W_(47),0.4))
    d.text(540,y0+450,"Plan anticrisis",("serifi",44),SILVER,a=pp)
    # cuerpo (líneas tipo texto legal escribiéndose)
    for i in range(4):
        ws=[620,580,640,420][i]
        pr=cl((t-(W_(33)+0.15*i))/1.6)
        if pr>0: d.rect(230,y0+530+i*34,230+ws*eo(pr),y0+544+i*34,fill=(120,140,170),r=6,a=0.55)
    pm=P(t,W_(51),0.45)
    if pm>0:
        f=fit("AMNISTÍA FISCAL","bl",80,640)
        yb=y0+735
        d.rect(205,yb-66,875,yb+66,fill=(201,162,39,40),outline=GOLD,w=3,r=12,a=eo(pm))
        d.text(540,yb,"AMNISTÍA FISCAL",f,GOLD_L,a=eo(pm))
        # brillo
        sw=P(t,W_(51)+0.3,0.9)
        if 0<sw<1:
            xs=lerp(180,920,sw)
            d.poly([(xs-30,yb-66),(xs+10,yb-66),(xs-20,yb+66),(xs-60,yb+66)],WHITE,a=0.28)

def s3_bar(d,t):
    chip(d,t,W_(53),600,"QUÉ SE PAGA")
    po=P(t,W_(54),0.3)
    if po>0:
        d.text(540,690,"OJO:",("bl",44),GOLD_L,a=po,track=4)
    X0,BW,y0,y1=120,800,800,960
    d.text(X0,770,"TU DEUDA",("eb",26),SILVER,anchor="ls",track=6,a=P(t,W_(55),0.3))
    wI=430*eo(P(t,W_(56),0.55))
    gmax=370
    g_in=eo(P(t,W_(64),0.5))*0.35+0.65*eio(P(t,W_(74)-0.6,1.6))
    shr=eio(P(t,W_(83),W_(92)-W_(83)+0.3))
    wR=gmax*g_in*(1-shr*0.8)
    # bar frame
    d.rect(X0-8,y0-8,X0+BW+8,y1+8,outline=SILVER,w=2,r=14,a=P(t,W_(55),0.3)*0.7)
    if wI>2:
        d.rect(X0,y0,X0+wI,y1,fill=NAVY_L,outline=(120,150,190),w=2,r=8)
        if wI>300:
            d.text(X0+wI/2,y0+56,"IMPUESTO",("bl",44),WHITE,a=P(t,W_(56)+0.3,0.3))
            d.text(X0+wI/2,y0+110,"100%",("eb",34),SILVER,a=P(t,W_(56)+0.4,0.3))
        # candado pequeño = fijo
        pl=P(t,W_(59),0.3)
        if pl>0:
            lx,ly=X0+wI-34,y0+30
            d.arc(lx,ly-2,10,180,360,WHITE,3,a=pl); d.rect(lx-13,ly-2,lx+13,ly+16,fill=WHITE,r=3,a=pl)
    if shr>0:  # fantasma de lo que era
        gx=X0+wI+6
        d.rect(gx,y0,gx+gmax*g_in,y1,outline=GOLD,w=2,r=8,a=0.45*shr)
        for xx in range(int(gx+10),int(gx+gmax*g_in),22):
            d.line([(xx,y1-6),(xx+12,y0+6)],GOLD,w=1,a=0.25*shr)
    if wR>2:
        d.rect(X0+wI+6,y0,X0+wI+6+wR,y1,fill=GOLD,r=8)
        if wR>150 and shr<0.4:
            d.text(X0+wI+6+wR/2,y0+80,"+ + +",("bl",40),NAVY,a=P(t,W_(64)+0.3,0.3))
    # leyenda
    la=P(t,W_(59)-0.2,0.35)
    d.rect(120,1040,152,1072,fill=NAVY_L,outline=(120,150,190),w=2,r=4,a=la)
    d.text(172,1056,"Impuesto: se paga completo",fit("Impuesto: se paga completo","b",42,740),WHITE,a=la,anchor="lm")
    d.text(172,1106,"Eso no se perdona",("sb",32),SILVER,a=P(t,W_(60),0.35),anchor="lm")
    lb=P(t,W_(64),0.35)
    d.rect(120,1170,152,1202,fill=GOLD,r=4,a=lb)
    d.text(172,1186,"Recargos e intereses",("b",42),GOLD_L,a=lb,anchor="lm")
    d.text(172,1236,"Lo que se acumuló por pagar tarde",("sb",32),SILVER,a=P(t,W_(74),0.35),anchor="lm")
    pf=eback(P(t,W_(89),0.4))
    if pf>0:
        d.text(540,1330,"↓ SOLO POR EL PRIMER AÑO",fit("↓ SOLO POR EL PRIMER AÑO","bl",54,780),GOLD_L,a=cl(pf),stroke=2)

def s4_years(d,t):
    f0=FREEZES[1][0]; tf=min(t,f0)
    pt=eo(P(tf,W_(96),0.4))
    d.text(540,690,"SI LLEVAS",("eb",40),SILVER,a=pt,track=6)
    d.text(540,770,"5 AÑOS DEBIENDO",fit("5 AÑOS DEBIENDO","bl",76,800),WHITE,a=pt)
    bw,gap=140,18; x0=540-(5*bw+4*gap)/2; y0,y1=880,1090
    d.line([(x0-20,1140),(x0+5*bw+4*gap+20,1140)],SILVER,w=3,a=pt*0.8)
    for i in range(5):
        pa=eback(P(tf,W_(99)+i*0.1,0.35))
        if pa<=0: continue
        bx=x0+i*(bw+gap)
        d.ell(bx+bw/2,1140,7,fill=GOLD,a=cl(pa))
        er=0
        if i>0:
            te=W_(102)+(4-i)*0.2
            er=P(tf,te,0.35)
        alpha=cl(pa)*(1-0.82*er)
        h=(y1-y0)*(1-0.15*er)
        by0=y1-h*cl(pa)
        frozen_gold = (i==0 and t>=f0)
        fill=GOLD if frozen_gold else NAVY_L
        d.rect(bx,by0,bx+bw,y1,fill=fill,outline=GOLD_L if frozen_gold else (130,160,200),w=3,r=10,a=alpha)
        tc=NAVY if frozen_gold else WHITE
        ta_=alpha*cl((pa-0.55)*2.5)
        d.text(bx+bw/2,y1-h+40,"AÑO",("eb",24),tc,a=ta_,track=3)
        d.text(bx+bw/2,y1-h+120,str(i+1),("num",96),tc,a=ta_)
        if er>0:
            k=eo(cl(er*1.6))
            d.line([(bx+16,by0+16),(bx+16+(bw-32)*k,by0+16+(h-32)*k)],RED,w=8,a=1-0.5*er)
            d.line([(bx+bw-16,by0+16),(bx+bw-16-(bw-32)*k,by0+16+(h-32)*k)],RED,w=8,a=1-0.5*er)
    if t>=f0:
        p=eback(P(t,f0,0.22))
        d.text(540,1260,"PAGAS COMO SI FUERA 1",fit("PAGAS COMO SI FUERA 1","bl",66*cl(p,0,1.2),820),GOLD_L,a=cl(p),stroke=3)

def s5_who(d,t):
    tp=W_(109)
    pin=P(t,tp,0.25); pout=P(t,W_(114)-0.15,0.3)
    if pin>0 and pout<1:
        a=eo(pin)*(1-pout); s=1+0.25*pout
        d.text(540,860,"PERO ESO",("bl",96*s),WHITE,a=a)
        d.text(540,970,"NO ES TODO",("bl",96*s),GOLD_L,a=a)
    chip(d,t,W_(114),620,"¿QUIÉN APLICA?")
    items=[(W_(117),"PERSONAS",person,""),(W_(119),"EMPRESAS",building,""),(W_(123),"HERENCIAS",house_doc,"con deudas que nadie ha tocado")]
    for k,(ta,lab,ic,sub) in enumerate(items):
        p=eo(P(t,ta-0.12,0.45))
        if p<=0: continue
        cy=790+k*215; cx=250-60*(1-p)
        ring_icon(d,cx,cy,88,a=p)
        if ic is person: person(d,cx,cy-8,1.15,WHITE,a=p)
        elif ic is building: building(d,cx,cy-4,1.0,WHITE,GOLD,a=p)
        else: house_doc(d,cx-6,cy-2,1.0,WHITE,GOLD,a=p)
        d.text(372+40*(1-p),cy-(14 if sub else 0),lab,("bl",68),WHITE,a=p,anchor="lm")
        if sub: d.text(374,cy+44,sub,fit(sub,"sb",30,540),SILVER,a=P(t,W_(129),0.4),anchor="lm")
        d.line([(372,cy+(76 if sub else 52)),(372+420*p,cy+(76 if sub else 52))],GOLD,w=2,a=p*0.7)

def s6_money(d,t):
    chip(d,t,W_(139),620,"Y HAY ALGO MÁS")
    # multitud
    t_crowd_out=W_(151)-0.1
    pc_out=P(t,t_crowd_out,0.35)
    if pc_out<1:
        rnd=random.Random(3)
        for r in range(4):
            for c in range(6):
                ta=W_(143)+rnd.random()*1.6
                p=eback(P(t,ta,0.3))
                if p<=0: continue
                cx=165+c*150; cy=760+r*150
                col=GOLD if (r*6+c)%5==0 else SILVER
                person(d,cx,cy,0.95*cl(p,0,1.3),col,a=cl(p)*(1-pc_out))
        d.text(540,1360,"Ya se están acogiendo",("b",44),WHITE,a=P(t,W_(145),0.3)*(1-pc_out))
    # cifra
    if t>=W_(151)-0.05:
        pa=P(t,W_(151),0.3)
        d.text(540,720,"EN SEPTIEMBRE",("bl",46),SILVER,a=pa,track=6)
        d.text(540,790,"la DGI cobró",("sb",40),WHITE,a=P(t,W_(154),0.3))
        k=eo(P(t,W_(157),W_(158)-W_(157)+0.1))
        v=int(round(865*k))
        pv=P(t,W_(157)-0.1,0.2)
        # halo
        if pv>0:
            for rr,al in ((330,0.06),(250,0.08),(170,0.1)): d.ell(540,960,rr,rr*0.62,fill=GOLD,a=al*pv)
        txt=f"RD${v}"
        d.text(540,960,txt,fit("RD$865","num",210,820),GOLD_L,a=pv,stroke=3)
        pm=eback(P(t,W_(158),0.35))
        if pm>0: d.text(540,1120,"MILLONES",("bl",96*cl(pm,0,1.2)),WHITE,a=cl(pm))
        d.text(540,1210,"de pesos",("sb",42),SILVER,a=P(t,W_(160),0.3))
        d.text(540,1290,"gracias a esta amnistía",("b",42),GOLD_L,a=P(t,W_(161),0.3))
        # chispas
        tb=W_(158)
        if tb<=t<tb+1.2:
            q=(t-tb)/1.2; rnd=random.Random(9)
            for i in range(26):
                ang=rnd.random()*2*math.pi; sp=rnd.uniform(200,420)
                d.ell(540+math.cos(ang)*sp*eo(q),960+math.sin(ang)*sp*eo(q)*0.7,4*(1-q)+1,fill=GOLD_L,a=1-q)

def monitor(d,t,a):
    x0,x1,y0,y1=100,590,700,1020
    d.rect(x0,y0,x1,y1,fill=(14,22,36),outline=SILVER,w=10,r=18,a=a)
    d.rect((x0+x1)/2-40,y1,(x0+x1)/2+40,y1+60,fill=SILVER,a=a)
    d.rect((x0+x1)/2-110,y1+56,(x0+x1)/2+110,y1+72,fill=SILVER,r=6,a=a)
    sx0,sy0,sx1=x0+22,y0+22,x1-22
    d.rect(sx0,sy0,sx1,sy0+52,fill=NAVY_L,a=a)
    d.text(sx0+20,sy0+26,"OFICINA VIRTUAL",("eb",24),WHITE,a=a,anchor="lm",track=2)
    for i in range(3): d.ell(sx1-24-i*24,sy0+26,7,fill=(GOLD if i==0 else SILVER),a=a)
    labs=["Usuario","Contraseña","Solicitud"]; vals=["contribuyente","••••••••","Amnistía fiscal"]
    t0=W_(169)+0.3
    for i in range(3):
        fy=sy0+92+i*68
        d.text(sx0+20,fy,labs[i],("sb",19),SILVER,a=a,anchor="lm")
        d.rect(sx0+20,fy+12,sx1-20,fy+46,fill=WHITE,r=6,a=a)
        nch=int(cl((t-t0-i*0.5)/0.45)*len(vals[i]))
        d.text(sx0+32,fy+29,vals[i][:nch],("m",21),INK,a=a,anchor="lm")
    by=sy0+92+3*68-6
    click=P(t,t0+1.7,0.12)
    d.rect(sx1-170,by,sx1-20,by+42,fill=GOLD_L if click>0 and click<1 else GOLD,r=8,a=a)
    d.text(sx1-95,by+21,"ENVIAR",("eb",22),NAVY,a=a)
    # cursor
    k=eio(P(t,t0+0.9,0.8)); cx=lerp(sx0+180,sx1-80,k); cy=lerp(sy0+160,by+28,k)
    d.poly([(cx,cy),(cx,cy+30),(cx+8,cy+23),(cx+14,cy+36),(cx+20,cy+33),(cx+14,cy+21),(cx+24,cy+21)],WHITE,a=a,outline=NAVY_D,w=2)

def office(d,cx,a):
    y0,y1=760,1090
    d.rect(cx-105,y0,cx+105,y1,fill=(205,210,220),r=6,a=a)
    d.rect(cx-115,y0-18,cx+115,y0,fill=SILVER,r=4,a=a)
    for r in range(5):
        for c in range(4):
            d.rect(cx-86+c*45,y0+20+r*44,cx-58+c*45,y0+48+r*44,fill=NAVY_L,r=3,a=a)
    d.rect(cx-30,y1-70,cx+30,y1,fill=NAVY_D,a=a); d.rect(cx-2,y1-70,cx+2,y1,fill=SILVER,a=a)
    d.rect(cx-90,y0-70,cx+90,y0-26,fill=GOLD,r=6,a=a); d.text(cx,y0-48,"OFICINA",("bl",28),NAVY,a=a,track=4)

def s7_how(d,t):
    chip(d,t,W_(165),600,"¿CÓMO SE PIDE?")
    tB=W_(185)-0.1; tC=W_(196)-0.1
    oA=1-P(t,tB,0.35)
    if oA>0:
        pm=eo(P(t,W_(169)-0.1,0.4))*oA
        if pm>0:
            monitor(d,t,pm); d.text(345,1150,"Oficina Virtual",("b",40),GOLD_L,a=pm)
        po=eo(P(t,W_(176)-0.05,0.3))*oA
        if po>0:
            d.ell(650,900,34,fill=NAVY_D,outline=GOLD,w=3,a=po); d.text(650,898,"o",("bl",36),GOLD_L,a=po)
        pf=eo(P(t,W_(178)-0.1,0.45))*oA
        if pf>0:
            office(d,800+40*(1-pf),pf); d.text(800,1150,"Tu oficina",("b",40),GOLD_L,a=pf)
    # calendario
    oB=P(t,tB,0.35)*(1-P(t,tC,0.35))
    if oB>0:
        a=eo(oB); x0,x1,y0=170,910,660
        cw=(x1-x0-40)/7
        d.rect(x0,y0,x1,y0+556,fill=PAPER,r=22,a=a)
        d.rect(x0,y0,x1,y0+96,fill=GOLD,r=22,a=a); d.rect(x0,y0+70,x1,y0+96,fill=GOLD,a=a)
        d.text(540,y0+50,"DICIEMBRE 2026",("bl",46),NAVY,a=a,track=4)
        for i,ch in enumerate("LMMJVSD"): d.text(x0+20+cw*(i+.5),y0+128,ch,("eb",26),(120,125,135),a=a)
        first,nd=calendar.monthrange(2026,12)
        for day in range(1,nd+1):
            idx=first+day-1; r,c=divmod(idx,7)
            cx=x0+20+cw*(c+.5); cy=y0+186+r*72
            col=INK if day>=20 else (140,145,155)
            if day==31:
                pc=P(t,W_(190)-0.05,0.5)
                if pc>0:
                    d.ell(cx,cy,36*eback(pc),fill=GOLD,a=a)
                    d.arc(cx,cy,46,-90,-90+360*eo(pc),RED,5,a=a)
                col=NAVY if pc>0.3 else INK
            d.text(cx,cy,str(day),("b",34),col,a=a)
            if day==20: d.text(cx,cy+30,"HOY",("eb",14),RED,a=a)
        d.text(540,1282,"HASTA EL 31 DE DICIEMBRE",fit("HASTA EL 31 DE DICIEMBRE","bl",60,820),GOLD_L,a=a*P(t,W_(190),0.3),stroke=2)
        pi=P(t,W_(193),0.3)
        if pi>0:
            d.text(580,1350,"incluyendo ese día",("sb",34),WHITE,a=a*pi)
            d.line([(352,1350),(366,1364),(392,1334)],GOLD_L,w=6,a=a*pi)
    # candado
    oC=P(t,tC,0.35)
    if oC>0:
        a=eo(oC)
        d.text(540,700,"DESPUÉS DEL 31",("bl",52),SILVER,a=a,track=4)
        lc=eio(P(t,W_(200),0.28))
        cx,cy=540,960
        lift=lerp(70,0,lc); shiftx=lerp(46,0,lc)
        # arco del candado (plateado)
        d.arc(cx+shiftx*0,cy-60-lift,82,180,360,SILVER,26,a=a)
        d.rect(cx-82-13,cy-60-lift,cx-82+13,cy-10-lift*0.2,fill=SILVER,a=a)
        d.rect(cx+82-13,cy-60-lift,cx+82+13,cy-10 - lift,fill=SILVER,a=a)
        d.rect(cx-130,cy-20,cx+130,cy+170,fill=GOLD,outline=GOLD_L,w=4,r=26,a=a)
        d.ell(cx,cy+60,22,fill=NAVY_D,a=a); d.poly([(cx-12,cy+70),(cx+12,cy+70),(cx+7,cy+120),(cx-7,cy+120)],NAVY_D,a=a)
        if lc>=1:
            q=P(t,W_(200)+0.28,0.4)
            if q<1: d.ell(cx,cy+60,150+120*q,outline=GOLD_L,w=4,a=(1-q)*a)
        d.text(540,1225,"SE ACABÓ",("bl",72),WHITE,a=a*P(t,W_(201),0.25))
        pp=eback(P(t,W_(202),0.35))
        if pp>0:
            d.rect(150,1282,930,1384,fill=NAVY_D,outline=GOLD,w=3,r=14,a=a*cl(pp))
            d.text(540,1333,"NO HAY PRÓRROGA",fit("NO HAY PRÓRROGA","bl",70*cl(pp,0,1.15),740),GOLD_L,a=a*cl(pp))

def s8_question(d,t):
    lines=[["¿Tú","conoces"],["a","alguien"],["que","le","deba"],["a","la","DGI"],["y","no","sepa"],["de","esto?"]]
    idx=[205,206,207,208,209,210,211,212,212,213,214,215,216,217,218]
    f=("bl",84); k=0; y=580
    for ln in lines:
        ws=[d.tw(w,f) for w in ln]; sp=d.tw(" ",f); tot=sum(ws)+sp*(len(ln)-1); x=540-tot/2
        for w,wd in zip(ln,ws):
            ta=W_(idx[k])-0.05; p=eo(P(t,ta,0.25))
            col=GOLD_L if w=="DGI" else WHITE
            d.text(x,y+20*(1-p),w,f,col,a=p,anchor="lm"); x+=wd+sp; k+=1
        y+=96
    # compartir
    ts=W_(219)-0.1; p=eback(P(t,ts,0.4))
    if p>0:
        cx,cy,r=540,1232,58*cl(p,0,1.2)
        for j in range(2):
            q=((t-ts)*0.9+j*0.5)%1
            d.ell(cx,cy,r+q*42,outline=GOLD,w=3,a=(1-q)*0.7)
        d.ell(cx,cy,r,fill=GOLD,a=cl(p))
        s=r/64
        pts=[(cx-24*s,cy),(cx+20*s,cy-22*s),(cx+20*s,cy+22*s)]
        d.line([pts[1],pts[0],pts[2]],NAVY,w=6*s,a=cl(p))
        for px,py in pts: d.ell(px,py,11*s,fill=NAVY,a=cl(p))
        d.text(540,1352,"MÁNDALE ESTE VIDEO",fit("MÁNDALE ESTE VIDEO","bl",50,700),GOLD_L,a=P(t,ts+0.15,0.3))

def s9_lema(d,t):
    t0=W_(228)
    pr=eo(P(t,t0-0.2,0.6))
    d.ell(540,935,400*pr,outline=SILVER,w=5,a=0.28*pr); d.ell(540,935,384*pr,outline=GOLD,w=2,a=0.35*pr)
    ps=eo(P(t,t0,0.4))
    d.text(540,790,"SANDOVAL LEGAL",fit("SANDOVAL LEGAL","serif",84,760,6),WHITE,a=ps,track=6)
    pl=eo(P(t,W_(229),0.5)); d.line([(540-230*pl,850),(540+230*pl,850)],GOLD,w=3)
    f=("serifi",104)
    for (txt,i,y) in [("Donde la ley",230,960),("se entiende.",233,1080)]:
        p=eo(P(t,W_(i)-0.05,0.4))
        d.text(540,y+24*(1-p),txt,fit(txt,"serifi",104,800),GOLD_L,a=p,stroke=1,scol=(90,70,10))
    sw=P(t,W_(234),0.8)
    if 0<sw<1:
        xs=lerp(150,950,sw); d.poly([(xs-30,880),(xs+20,880),(xs-40,1150),(xs-90,1150)],WHITE,a=0.18)

SCENES=[(-1,W_(26)-0.05,s1_receipt),(W_(26)-0.05,W_(33)-0.1,s1_calendar),(W_(33)-0.1,W_(53)-0.12,s2_doc),
        (W_(53)-0.12,W_(93)-0.1,s3_bar),(W_(93)-0.1,W_(109)-0.05,s4_years),(W_(109)-0.05,W_(139)-0.12,s5_who),
        (W_(139)-0.12,W_(165)-0.1,s6_money),(W_(165)-0.1,W_(205)-0.1,s7_how),(W_(205)-0.1,W_(228)-0.12,s8_question),
        (W_(228)-0.12,65.80,s9_lema)]
TR=0.35

# ---------------- subtitles ----------------
def fix_words():
    ws=[dict(x) for x in WORDS]
    rep={42:"Ley",171:"Oficina",172:"Virtual",212:"a la",229:"Legal:",230:"donde"}
    for k,v in rep.items(): ws[k]["w"]=v
    ws[43]["w"]="30-26,"; ws[43]["e"]=ws[44]["e"]; ws[44]=None
    return [w for w in ws if w]
SUBW=fix_words()
def chunks():
    out=[];cur=[]
    for w in SUBW:
        cur.append(w); txt=" ".join(x["w"] for x in cur)
        if w["w"][-1] in ".,?:" or len(cur)>=4 or len(txt)>=22: out.append(cur); cur=[]
    if cur: out.append(cur)
    res=[]
    for i,c in enumerate(out):
        s=c[0]["s"]-0.05; e=c[-1]["e"]+0.35
        if i+1<len(out): e=min(e if out[i+1][0]["s"]-c[-1]["e"]>0.6 else out[i+1][0]["s"]-0.05, out[i+1][0]["s"]-0.05)
        res.append((s,e,c))
    return res
CH=chunks()
def draw_subs(im,t):
    d=ImageDraw.Draw(im,"RGBA")
    for s,e,c in CH:
        if not (s<=t<e): continue
        f=F("eb",64); sp=f.getlength(" ")
        words=[x["w"] for x in c]; wl=[f.getlength(w) for w in words]
        # wrap to 2 lines if needed
        lines=[[]]; lw=0
        for i,w in enumerate(words):
            if lines[-1] and lw+sp+wl[i]>900: lines.append([]); lw=0
            lw+= (sp if lines[-1] else 0)+wl[i]; lines[-1].append(i)
        y=375-(len(lines)-1)*40
        for ln in lines:
            tot=sum(wl[i] for i in ln)+sp*(len(ln)-1); x=540-tot/2
            for i in ln:
                ws,we=c[i]["s"],c[i]["e"]
                if t>=ws-0.03:
                    a=int(255*cl((t-ws+0.03)/0.07))
                    cur= t<we+0.05 and (i==len(c)-1 or t<c[i+1]["s"])
                    col=(*GOLD_L,a) if cur else (255,255,255,a)
                    dy=int(-6*(1-cl((t-ws)/0.1))) 
                    d.text((x,y+dy),words[i],font=f,fill=col,anchor="lm",stroke_width=6,stroke_fill=(5,14,29,a))
                    if cur: d.rounded_rectangle([x,y+40,x+wl[i],y+47],radius=3,fill=(*GOLD,a))
                x+=wl[i]+sp
            y+=80

def draw_ticker(im,t):
    d=ImageDraw.Draw(im,"RGBA"); y0,y1=1416,1474
    d.rectangle([330,y0,1030,y1],fill=(5,14,29,215))
    f=F("sb",26); L=f.getlength(TICKER); off=(t*80)%L
    strip=Image.new("RGBA",(700,y1-y0),(0,0,0,0)); sd=ImageDraw.Draw(strip)
    x=-off
    while x<700: sd.text((x+10,(y1-y0)/2),TICKER,font=f,fill=(205,205,205,255),anchor="lm"); x+=L
    im.paste(strip,(330,y0),strip)
    d.rounded_rectangle([52,y0,340,y1],radius=6,fill=(*GOLD,255))
    d.text((196,(y0+y1)/2),"AMNISTÍA FISCAL",font=F("bl",25),fill=NAVY,anchor="mm")
    d.line([(52,y1+3),(1030,y1+3)],fill=(*SILVER,180),width=2)

# ---------------- camera / freeze ----------------
def cam_time(t):
    tc=t
    for f0,f1 in FREEZES:
        if t>=f1: tc-=(f1-f0)
        elif t>f0: tc-=(t-f0)
    return tc
def punch(t):
    z=0; sx=sy=0
    for f0,f1 in FREEZES:
        if f0<=t<f1:
            z+=0.06*eo(P(t,f0,0.08)); k=1-P(t,f0,0.3)
            sx+=math.sin(t*90)*14*k; sy+=math.cos(t*77)*10*k
        elif t>=f1: z+=0.06*(1-eo(P(t,f1,0.35)))
    return z,sx,sy

BG=None; OV=None; PART=None
def init():
    global BG,OV,STAMP,PART
    BG=make_bg(); OV=make_overlay(); STAMP=stamp_img("NO")
    rnd=random.Random(5); PART=[(rnd.random()*W,rnd.random()*H,rnd.uniform(1,3.2),rnd.uniform(8,25),rnd.random()) for _ in range(70)]
GRAIN=[np.random.default_rng(i).normal(0,5,(H//2,W//2)).astype(np.float32) for i in range(6)]

def frame(fi):
    t=fi/FPS; tc=cam_time(t)
    im=BG.copy(); d=D(im)
    # polvo dorado flotando
    for (px,py,r,sp,ph) in PART:
        y=(py-tc*sp)%H; x=px+math.sin(tc*0.5+ph*6)*20
        d.ell(x,y,r,fill=GOLD_L,a=0.18+0.15*math.sin(tc*2+ph*9))
    for s0,s1,fn in SCENES:
        if t<s0 or t>s1+TR: continue
        ain=eo(P(t,s0+0.06,0.3)) if s0>0 else 1.0
        aout=1-eio(P(t,s1-0.16,0.24))
        d.ga=ain*aout; d.oy=40*(1-ain)-50*(1-aout)
        if d.ga>0.003: fn(d,t)
    d.ga=1; d.oy=0
    im=im.reduce(SS)
    # cámara: zoom/paneo lento continuo + punch en freeze
    z,sx,sy=punch(t)
    zoom=1.035+0.025*math.sin(tc*2*math.pi/13)+z
    px=10*math.sin(tc*2*math.pi/17)+sx; py=12*math.sin(tc*2*math.pi/21)+sy
    a=1/zoom; cx,cy=W/2+px,H/2+py
    im=im.transform((W,H),Image.AFFINE,(a,0,cx-a*W/2,0,a,cy-a*H/2),resample=Image.BICUBIC)
    # bloom suave
    sm=im.reduce(4); arr=np.asarray(sm,np.float32)
    lum=arr.max(axis=2,keepdims=True); m=np.clip((lum-150)/105,0,1)
    gl=Image.fromarray((arr*m).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).resize((W,H),Image.BILINEAR)
    im=ImageChops.add(im,Image.eval(gl,lambda v:int(v*0.45)))
    # flash en freeze
    for f0,f1 in FREEZES:
        if f0<=t<f0+0.15:
            im=Image.blend(im,Image.new("RGB",(W,H),(255,250,235)),0.55*(1-(t-f0)/0.15))
    im=im.convert("RGBA"); im.alpha_composite(OV)
    draw_ticker(im,t); draw_subs(im,t)
    im=im.convert("RGB")
    # grano
    g=GRAIN[fi%6]; arr=np.asarray(im,np.float32)
    gg=np.repeat(np.repeat(g,2,0),2,1)[...,None]
    return np.clip(arr+gg,0,255).astype(np.uint8).tobytes()

if __name__=="__main__":
    import multiprocessing as mp
    mode=sys.argv[2] if len(sys.argv)>2 else "video"
    init()
    if mode=="stills":
        for ts in sys.argv[3].split(","):
            fi=int(float(ts)*FPS)
            Image.frombytes("RGB",(W,H),frame(fi)).save(os.path.join(WORK,f"still_{float(ts):05.2f}.png"))
        sys.exit()
    N=int(MAIN_END*FPS)
    out=os.path.join(WORK,"main_video.mp4")
    ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-c:v","libx264","-preset","slow","-crf","14","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    with mp.Pool(4,initializer=init) as pool:
        for i,b in enumerate(pool.imap(frame,range(N),chunksize=8)):
            ff.stdin.write(b)
            if i%150==0: print(i,"/",N,flush=True)
    ff.stdin.close(); ff.wait(); print("done",out)
