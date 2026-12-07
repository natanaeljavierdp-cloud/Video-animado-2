# Scenes 1-4
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
from common import *
from timing import *
_c={}
def cache(k,fn):
    if k not in _c: _c[k]=fn()
    return _c[k]
LW,LH=1400,2400
# ================= SCENE 1: night, mountains, giant =================
def s1_layers():
    sky=vgrad(LW,LH,[(0,(4,9,18)),(0.35,(10,20,36)),(0.55,(22,38,62)),(0.62,(40,58,86)),(1,(20,30,46))])
    sky=stars(np.concatenate([sky,np.zeros((LH,LW,1))],2)[...,:3],380,1,rmax=2.0)
    sky=np2im(sky).convert('RGBA')
    moon=soft_blob(LW,LH,1080,560,70,70,(235,225,195),255,4); glow=soft_blob(LW,LH,1080,560,260,260,(217,181,106),60,90)
    sky=Image.alpha_composite(Image.alpha_composite(sky,glow),moon)
    sky=Image.alpha_composite(sky,soft_blob(LW,LH,930,1000,420,520,(70,92,124),150,120))
    # giant silhouette (behind last mountain)
    g=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(g)
    gx=930; col=(6,11,21,235)
    d.ellipse((gx-62,640,gx+62,800),fill=col)                     # head
    d.polygon([(gx-40,780),(gx+40,780),(gx+52,840),(gx-52,840)],fill=col)   # neck
    d.polygon([(gx-230,880),(gx-120,830),(gx+120,830),(gx+230,880),(gx+250,1000),(gx+190,1500),(gx-190,1500),(gx-250,1000)],fill=col)
    d.polygon([(gx-250,900),(gx-300,1000),(gx-310,1420),(gx-255,1430),(gx-230,1040)],fill=col)  # arms
    d.polygon([(gx+250,900),(gx+300,1000),(gx+310,1420),(gx+255,1430),(gx+230,1040)],fill=col)
    g=g.filter(ImageFilter.GaussianBlur(9))
    rim=g.getchannel('A').filter(ImageFilter.GaussianBlur(26)).point(lambda v:int(v*0.35))
    rimc=Image.new('RGBA',(LW,LH),(120,140,170,0)); rimc.putalpha(rim)
    giant=Image.alpha_composite(rimc,g)
    clouds=Image.new('RGBA',(LW,LH),(0,0,0,0))
    rng=np.random.default_rng(4)
    for i in range(14):
        cx=rng.uniform(300,1400); cy=rng.choice([880,1050,1250])+rng.uniform(-50,50)
        clouds=Image.alpha_composite(clouds,soft_blob(LW,LH,cx,cy,rng.uniform(180,360),rng.uniform(30,60),(70,90,120),rng.uniform(70,130),28))
    far=poly_layer(LW,LH,ridge(LW,2,1360,70),(30,46,70),blur=2)
    mid=poly_layer(LW,LH,ridge(LW,3,1500,90),(17,29,47),blur=1)
    near=poly_layer(LW,LH,ridge(LW,5,1690,80,rough=0.55),(7,13,24))
    fog=Image.new('RGBA',(LW*2,LH),(0,0,0,0))
    for i in range(18):
        fog=Image.alpha_composite(fog,soft_blob(LW*2,LH,rng.uniform(0,LW*2),rng.uniform(1300,1800),rng.uniform(250,500),rng.uniform(25,55),(150,170,200),rng.uniform(30,60),30))
    return dict(sky=sky,giant=giant,clouds=clouds,far=far,mid=mid,near=near,fog=fog)
def scene1(t):
    L=cache('s1',s1_layers)
    z=1.0+0.12*sstep(t/6.0); cy=60-120*sstep(t/6.0); cx=-30+60*sstep(t/6.0)
    c=cam_layer(None,L['sky'],cx,cy,z,0.25,opaque=True).convert('RGBA')
    cam_layer(c,L['giant'],cx,cy+20-30*sstep(t/6),z,0.45,alpha=0.55+0.4*sstep(t/4.5))
    cam_layer(c,L['clouds'],cx-t*9,cy,z,0.5)
    cam_layer(c,L['far'],cx,cy,z,0.6)
    cam_layer(c,L['mid'],cx,cy,z,0.8)
    fog=L['fog'].crop((int(t*25)%LW,0,int(t*25)%LW+LW,LH))
    cam_layer(c,fog,cx,cy,z,0.9,alpha=0.9)
    cam_layer(c,L['near'],cx,cy,z,1.0)
    s=1.0+0.05*t/6
    put_text(c,'La Biblia habla de',font('CormorantGaramond',70,'Light'),CREAMTXT,W/2,900,alpha=ramp(t,-1,0.01) if t>0 else 1,scale=s,shadow=((0,0,0),10,0.9))
    put_text(c,'GIGANTES',font('Cinzel',160,'Bold'),GOLDB,W/2,1080,scale=s,glow=(217,181,106),glow_r=22,glow_a=0.55+0.25*math.sin(t*2),shadow=((0,0,0),14,0.8))
    return c,False
# ================= SCENE 2: starry sky rising + Gen 6:4 =================
SLH=3800
def s2_layers():
    sky=vgrad(LW,SLH,[(0,(3,7,16)),(0.5,(9,19,35)),(0.85,(18,32,54)),(1,(30,46,72))])
    rng=np.random.default_rng(8)
    neb=np.zeros((SLH//8,LW//8,3))
    for i in range(30):
        cx,cy=rng.uniform(0,LW/8),rng.uniform(0,SLH/8); r=rng.uniform(10,40)
        yy,xx=np.mgrid[0:SLH//8,0:LW//8]; g=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*r*r))
        neb+=g[...,None]*np.array(rng.choice([[22,30,52],[60,46,24],[18,28,48]]))*rng.uniform(0.3,0.7)
    neb=np.asarray(np2im(neb).resize((LW,SLH),Image.BICUBIC),float)
    sky=stars(sky+neb,900,2,rmax=1.6,bright=(60,220))
    far=np2im(sky).convert('RGBA')
    mid=Image.fromarray(np.clip(stars(np.zeros((SLH,LW,4)),260,3,rmax=2.6,bright=(150,255),color=(255,236,200)),0,255).astype(np.uint8),'RGBA')
    near=Image.new('RGBA',(LW,SLH),(0,0,0,0))
    for i in range(40):
        near=Image.alpha_composite(near,soft_blob(LW,SLH,rng.uniform(0,LW),rng.uniform(0,SLH),rng.uniform(8,22),rng.uniform(8,22),(217,181,106),rng.uniform(40,110),6)) if i<0 else near
    d=ImageDraw.Draw(near)
    for i in range(70):
        x,y,r=rng.uniform(0,LW),rng.uniform(0,SLH),rng.uniform(4,14); d.ellipse((x-r,y-r,x+r,y+r),fill=(230,200,140,int(rng.uniform(25,70))))
    near=near.filter(ImageFilter.GaussianBlur(5))
    panel=soft_blob(W,H,W/2,1000,560,560,(4,8,16),150,120)
    return dict(far=far,mid=mid,near=near,panel=panel)
def verse_tokens(i0,i1,fn_style):
    toks=[]
    for i in range(i0,i1+1):
        w,s,e=A[i]; st=fn_style(i,w); toks.append(dict(text=w,s=s,e=e,**st))
    return toks
def draw_verse(c,toks,t,base_glow=None):
    for tk in toks:
        a=clamp((t-tk['s']+0.08)/0.28)
        if a<=0: continue
        dy=10*(1-eout((t-tk['s']+0.08)/0.4))
        put_text(c,tk['text'],tk['font'],tk['fill'],tk['x'],tk['y']+dy,anchor='left',alpha=a,glow=tk.get('glow'),glow_r=tk.get('gr',10),glow_a=tk.get('ga',0.7),shadow=tk.get('shadow'))
def s2_verse():
    i0=idx('«Había'); i1=idx('renombre.»')
    kw=set(range(idx('gigantes',S2),idx('gigantes',S2)+1))|set(range(idx('hijos de Dios',S2),idx('hijos de Dios',S2)+3))|set(range(idx('hijas de los hombres,',S2),idx('hijas de los hombres,',S2)+4))
    fn=font('CormorantGaramond',76,'SemiBold'); fk=font('CormorantGaramond',76,'Bold')
    def st(i,w):
        if i in kw: return dict(font=fk,fill=GOLDHI,glow=(240,190,90),gr=12,ga=0.85,shadow=((0,0,0),8,0.8))
        return dict(font=fn,fill=(214,184,122),shadow=((0,0,0),8,0.8))
    toks=verse_tokens(i0,i1,st)
    toks,lasty=layout(toks,940,94,W/2,960)
    return toks,lasty
def scene2(t):
    L=cache('s2',s2_layers); V=cache('s2v',s2_verse)
    lt=t-S2; d=S3-S2
    cy=900-1800*sstep(lt/d*0.95+0.02)*0.98; z=1.04+0.04*math.sin(lt*0.3); cx=40*math.sin(lt*0.2)
    c=cam_layer(None,L['far'],cx,cy,z,0.35,opaque=True).convert('RGBA')
    cam_layer(c,L['mid'],cx,cy,z,0.65)
    cam_layer(c,L['near'],cx,cy,z,1.15)
    c.alpha_composite(L['panel'])
    toks,lasty=V
    draw_verse(c,toks,t)
    tr=find('Génesis',S2+5)
    put_text(c,'Génesis 6:4 (RVR1960)',font('Cinzel',42,'Bold'),GOLDB,W/2,lasty+110,alpha=ramp(t,tr-0.1,tr+0.35),glow=(217,181,106),glow_r=8,glow_a=0.4)
    return c,False
# ================= SCENE 3: Hebrew word =================
HEB='נְפִלִים'
def s3_layers():
    bg=vgrad(LW,LH,[(0,(6,12,22)),(0.5,(16,30,50)),(1,(6,12,22))])
    yy,xx=np.mgrid[0:LH,0:LW]; r=np.sqrt((xx-LW/2)**2+(yy-LH/2+100)**2)
    bg+=np.exp(-(r/700)**2)[...,None]*np.array([22,26,30])
    bg=stars(bg,250,6,rmax=1.4,bright=(40,150))
    far=np2im(bg).convert('RGBA')
    ring=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(ring); cx,cy=LW/2,LH/2-100
    for rr,a in [(420,70),(445,40),(560,35),(600,22)]:
        d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline=(217,181,106,a),width=2)
    for k in range(72):
        an=2*math.pi*k/72; r1=445; r2=465 if k%6 else 490
        d.line((cx+r1*math.cos(an),cy+r1*math.sin(an),cx+r2*math.cos(an),cy+r2*math.sin(an)),fill=(217,181,106,60),width=2)
    ring=ring.filter(ImageFilter.GaussianBlur(1))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(near); rng=np.random.default_rng(12)
    for i in range(45):
        x,y,r=rng.uniform(0,LW),rng.uniform(0,LH),rng.uniform(5,16); d.ellipse((x-r,y-r,x+r,y+r),fill=(230,200,140,int(rng.uniform(20,60))))
    near=near.filter(ImageFilter.GaussianBlur(6))
    return dict(far=far,ring=ring,near=near)
def scene3(t):
    L=cache('s3',s3_layers); lt=t-S3
    z=1.0+0.14*sstep(lt/11); cx=30*math.sin(lt*0.25); cy=-20*lt/11
    c=cam_layer(None,L['far'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    rot=L['ring']
    cam_layer(c,rot,cx+math.sin(lt*0.5)*10,cy,z+0.03*math.sin(lt*0.4),0.75,alpha=0.6+0.4*ramp(t,S3,S3+1.5))
    cam_layer(c,L['near'],cx,cy,z,1.2)
    th=find('La palabra hebrea'); tn=find('nefilim.'); tg=find('"gigantes"')
    hebf=font('FrankRuhlLibre',300,'Bold')
    # Hebrew: appear, glow, then shrink up
    morph=eout((t-tn)/0.8)
    a_h=ramp(t,th,th+0.7)
    glow_a=0.5+0.4*ramp(t,tg,tg+0.4)*(1-ramp(t,tg+0.6,tg+1.4))+0.1*math.sin(t*3)
    hy=lerp(900,560,morph); hs=lerp(1.0,0.42,morph)*(0.92+0.08*eout((t-th)/1.0))
    put_text(c,HEB,hebf,GOLDHI,W/2,hy,alpha=a_h,scale=hs,glow=(240,190,90),glow_r=26,glow_a=min(1,glow_a),direction='rtl')
    # NEFILIM
    if t>tn-0.2:
        a=ramp(t,tn-0.1,tn+0.6)
        put_text(c,'NEFILIM',font('Cinzel',150,'Bold'),GOLDB,W/2,900,alpha=a,scale=lerp(1.15,1.0,eout((t-tn)/0.8)),glow=(217,181,106),glow_r=20,glow_a=0.6)
        tp=tn+0.5
        f2=font('Montserrat',52,'SemiBold')
        put_text(c,'ne-fi-',f2,CREAMTXT,W/2-f2.getlength('LIM')/2,1010,alpha=ramp(t,tp,tp+0.4))
        put_text(c,'LIM',font('Montserrat',52,'Black'),GOLDB,W/2+f2.getlength('ne-fi-')/2,1010,alpha=ramp(t,tp,tp+0.4))
        # scan sweep highlight
        ts=find('Y nadie',tn)
        if ts<t<ts+2.0:
            x=lerp(-200,W+200,(t-ts)/2.0)
            band=soft_blob(400,300,200,150,60,120,(255,240,200),90,30)
            comp(c,band,x-200,750,alpha=0.8)
    # root nafal
    tm=find('Muchos',tn)
    if t>tm-0.1:
        a=ramp(t,tm,tm+0.5); y=1160
        f1=font('Cinzel',34,'Bold'); f2=font('FrankRuhlLibre',72,'Bold'); f3=font('CormorantGaramond',52,'Medium')
        w1=f1.getlength('RAÍZ'); w2=f2.getlength('נפל',direction='rtl'); w3=f3.getlength('nafal · «caer»'); g=34
        x=W/2-(w1+w2+w3+2*g)/2
        put_text(c,'RAÍZ',f1,(176,158,118),x,y,anchor='left',alpha=a); x+=w1+g
        put_text(c,'נפל',f2,GOLDB,x,y+6,anchor='left',alpha=a,direction='rtl',glow=(217,181,106),glow_r=8,glow_a=0.4); x+=w2+g
        put_text(c,'nafal · «caer»',f3,CREAMTXT,x,y,anchor='left',alpha=a)
    tc=find('los caídos.')
    # shooting star
    st0=tc-0.45; st1=tc+0.25
    if st0<t<st1+0.6:
        p=clamp((t-st0)/(st1-st0)); hx=lerp(980,640,eout(p)); hy=lerp(380,1260,eout(p))
        ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
        fade=1-ramp(t,st1,st1+0.6)
        for k in range(40):
            q=k/40; x=hx+(980-640)*0.35*q; y=hy-(1260-380)*0.35*q*(1 if p<1 else 1)
            r=lerp(7,1,q); a=int(255*(1-q)**1.5*fade)
            d.ellipse((x-r,y-r,x+r,y+r),fill=(255,232,170,a))
        ov=ov.crop((400,200,1080,1400)).filter(ImageFilter.GaussianBlur(2))
        comp(c,ov,400,200)
        if p>=0.95: comp(c,soft_blob(300,300,150,150,40,40,(255,230,170),200,22),hx-150,hy-150,alpha=fade)
    if t>tc-0.15:
        put_text(c,'¿los caídos?',font('CormorantGaramond',84,'Light'),CREAMTXT,W/2,1330,alpha=ramp(t,tc-0.1,tc+0.5),glow=(217,181,106),glow_r=12,glow_a=0.35)
    return c,False
# ================= SCENE 4: parchment page Gen 6:1-5 =================
GEN6=[(1,'Aconteció que cuando comenzaron los hombres a multiplicarse sobre la faz de la tierra, y les nacieron hijas,'),
(2,'que viendo los hijos de Dios que las hijas de los hombres eran hermosas, tomaron para sí mujeres, escogiendo entre todas.'),
(3,'Y dijo Jehová: No contenderá mi espíritu con el hombre para siempre, porque ciertamente él es carne; mas serán sus días ciento veinte años.'),
(4,'Había gigantes en la tierra en aquellos días, y también después que se llegaron los hijos de Dios a las hijas de los hombres, y les engendraron hijos. Estos fueron los valientes que desde la antigüedad fueron varones de renombre.'),
(5,'Y vio Jehová que la maldad de los hombres era mucha en la tierra, y que todo designio de los pensamientos del corazón de ellos era de continuo solamente el mal.')]
PW,PH=1440,2200
def page_g6():
    pg=np2im(parchment(PW,PH,3)).convert('RGBA'); d=ImageDraw.Draw(pg)
    put_text(pg,'GÉNESIS',font('Cinzel',64,'Bold'),NAVY,PW/2,300)
    d.line((PW/2-260,345,PW/2+260,345),fill=GOLD,width=3); 
    put_text(pg,'6',font('Cinzel',120,'Bold'),GOLD,PW/2,500)
    f=font('CormorantGaramond',50,'Medium'); fb=font('CormorantGaramond',50,'Bold'); fn=font('Cinzel',34,'Bold')
    y=640; x0=150; maxw=PW-300; lh=68; v4box=None
    for n,txt in GEN6:
        words=txt.split(); x=x0; lines_y=[y]
        put_text(pg,str(n),fn,GOLD,x,y-14,anchor='left'); x+=fn.getlength(str(n))+14
        startx=x
        for w in words:
            ff=fb if n==4 else f; wl=ff.getlength(w)
            if x+wl>x0+maxw: x=x0; y+=lh; lines_y.append(y)
            if n==4: d.rectangle((x-6,y-44,x+wl+6,y+14),fill=(232,214,170))
            x+=wl+ff.getlength(' ')
        x=x0+fn.getlength(str(n))+14
        yy=lines_y[0]
        for w in words:
            ff=fb if n==4 else f; wl=ff.getlength(w)
            if x+wl>x0+maxw: x=x0; yy+=lh
            col=NAVY
            if n==4 and w.strip(',.') in ('gigantes',): col=GOLD
            d.text((x,yy),w,font=ff,fill=col,anchor='ls'); x+=wl+ff.getlength(' ')
        if n==4: v4box=(x0,lines_y[0]-50,x0+maxw,yy+20)
        y=yy+lh+26
    return pg,v4box
def s4_layers():
    pg,box=page_g6()
    desk=vgrad(LW,LH,[(0,(8,14,24)),(0.5,(16,27,44)),(1,(8,14,24))])
    desk=np2im(desk).convert('RGBA')
    sh=Image.new('RGBA',(LW,LH),(0,0,0,0)); sh.paste(Image.new('RGBA',(PW,PH),(0,0,0,170)),((LW-PW)//2+20,(LH-PH)//2+30))
    sh=sh.filter(ImageFilter.GaussianBlur(30))
    lay=Image.alpha_composite(desk,sh); lay.alpha_composite(pg,((LW-PW)//2,(LH-PH)//2))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(near); rng=np.random.default_rng(14)
    for i in range(40):
        x,y,r=rng.uniform(0,LW),rng.uniform(0,LH),rng.uniform(4,12); d.ellipse((x-r,y-r,x+r,y+r),fill=(200,160,90,int(rng.uniform(20,55))))
    near=near.filter(ImageFilter.GaussianBlur(5))
    bx=(box[0]+box[2])/2+(LW-PW)/2; by=(box[1]+box[3])/2+(LH-PH)/2
    return dict(page=lay,near=near,v4=(bx-LW/2,by-LH/2))
def scene4(t):
    L=cache('s4',s4_layers); lt=t-S4
    vx,vy=L['v4']
    p=eout(clamp((lt-0.1)/1.9))
    z=lerp(2.3,0.80,p)+0.03*lt/4; cx=lerp(vx,0,p); cy=lerp(vy,40,p)
    c=cam_layer(None,L['page'],cx,cy,z,1.0,opaque=True).convert('RGBA')
    cam_layer(c,L['near'],cx,cy,z,1.3)
    tq=find('¿quiénes'); a=ramp(t,tq-0.05,tq+0.35)
    if a>0:
        sc=lerp(0.85,1.0,eout((t-tq)/0.5))
        pan=Image.new('RGBA',(980,420),(0,0,0,0)); d=ImageDraw.Draw(pan)
        d.rounded_rectangle((10,10,970,410),30,fill=(247,244,236,240),outline=GOLD+(255,),width=4)
        d.rounded_rectangle((26,26,954,394),22,outline=GOLD+(150,),width=1)
        sh=soft_blob(1100,560,550,280,500,220,(0,0,0),120,30)
        comp(c,sh,W/2-550,1000-280+20,alpha=a)
        pn=pan.resize((int(980*sc),int(420*sc)),Image.BICUBIC)
        comp(c,pn,W/2-pn.size[0]/2,1000-pn.size[1]/2,alpha=a)
        f=font('Cinzel',72,'Bold')
        put_text(c,'¿Quiénes son los',f,NAVY,W/2,975,alpha=a,scale=sc)
        put_text(c,'hijos de Dios?',f,GOLD,W/2,1080,alpha=a,scale=sc,glow=(217,181,106),glow_r=8,glow_a=0.3)
    return c,True
