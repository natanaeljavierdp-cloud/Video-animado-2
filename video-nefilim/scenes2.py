# Scenes 5-10
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
from common import *
from timing import *
from scenes1 import cache, verse_tokens, draw_verse, LW, LH
# ================= SCENE 5: three columns =================
CW_,CH_=300,1000
def column_sprite(lit,num):
    m=Image.new('L',(CW_,CH_),0); d=ImageDraw.Draw(m)
    d.rectangle((10,0,290,40),fill=255); d.polygon([(25,40),(275,40),(240,85),(60,85)],fill=255)
    d.rectangle((60,85,240,100),fill=255); d.polygon([(62,100),(238,100),(246,900),(54,900)],fill=255)
    d.rounded_rectangle((40,898,260,936),14,fill=255); d.rectangle((20,934,280,1000),fill=255)
    yy,xx=np.mgrid[0:CH_,0:CW_].astype(float)
    top,bot=((214,182,118),(96,80,56)) if lit else ((52,66,90),(26,36,52))
    v=yy/CH_; col=np.array(top)*(1-v[...,None])+np.array(bot)*v[...,None]
    shade=np.clip(1.18-0.55*((xx-115)/150)**2,0.55,1.2); col*=shade[...,None]
    arr=np.dstack([col,np.asarray(m,float)])
    im=Image.fromarray(np.clip(arr,0,255).astype(np.uint8),'RGBA'); d=ImageDraw.Draw(im)
    dk=(70,56,36,255) if lit else (20,28,42,255); hl=(236,212,160,200) if lit else (64,80,104,200)
    for x in range(78,226,18):
        d.line((x,110,x+ (x-150)*0.04,890),fill=dk,width=3); d.line((x+5,110,x+5+(x-150)*0.04,890),fill=hl,width=1)
    d.line((10,40,290,40),fill=dk,width=2); d.line((40,936,260,936),fill=dk,width=2)
    # medallion with number
    d.ellipse((150-60,210-60,150+60,210+60),fill=(20,28,42,255) if not lit else (40,30,18,255),outline=(217,181,106,255) if lit else (110,100,80,255),width=4)
    put_text(im,str(num),font('Cinzel',78,'Bold'),(255,226,160) if lit else (120,110,90),150,240,glow=(240,190,90) if lit else None,glow_r=8,glow_a=0.6)
    d.ellipse((150-96,520-96,150+96,520+96),fill=(10,16,28,255) if not lit else (24,22,22,255),outline=(217,181,106,255) if lit else (70,80,100,255),width=3)
    return im
def emblem_angel(p,glow):
    im=Image.new('RGBA',(240,240),(0,0,0,0)); d=ImageDraw.Draw(im)
    for side in (-1,1):
        for k in range(8):
            an=math.radians(side*(18+k*12*(0.3+0.7*p))); L=(58+k*5)*(0.4+0.6*p)
            x0,y0=120+side*8,108; d.line((x0,y0,x0+L*math.sin(an)*1.0,y0-L*math.cos(an)*0.9+k*6),fill=(255,226,160,int(120+100*p)),width=3)
    d.ellipse((108,64,132,88),fill=(255,240,205,255)); d.polygon([(110,95),(130,95),(148,182),(92,182)],fill=(255,240,205,255))
    g=im.filter(ImageFilter.GaussianBlur(8)); out=Image.alpha_composite(with_alpha(g,glow),im); out=Image.alpha_composite(with_alpha(g,glow*0.8),out)
    return out
def bez(p0,p1,p2,n=40,upto=1.0):
    pts=[]
    for i in range(int(n*upto)+1):
        u=i/n; pts.append(((1-u)**2*p0[0]+2*(1-u)*u*p1[0]+u*u*p2[0],(1-u)**2*p0[1]+2*(1-u)*u*p1[1]+u*u*p2[1]))
    return pts
def emblem_tree(p,pset,pcain,pcross):
    im=Image.new('RGBA',(240,240),(0,0,0,0)); d=ImageDraw.Draw(im); g=(240,200,120,255)
    d.line((120,215,120,170),fill=g,width=6)
    for (a,b,c) in [((120,172),(200,120),(58,40)),((120,172),(40,120),(182,40))]:
        pts=bez(a,b,c,upto=p)
        if len(pts)>1: d.line(pts,fill=g,width=5,joint='curve')
        for u in (0.5,1.0):
            if p>=u: q=bez(a,b,c,upto=u)[-1]; d.ellipse((q[0]-7,q[1]-7,q[0]+7,q[1]+7),fill=(255,235,190,255))
    gl=im.filter(ImageFilter.GaussianBlur(6)); out=Image.alpha_composite(with_alpha(gl,0.9),im)
    if pcross>0: out.alpha_composite(with_alpha(soft_blob(240,240,120,108,22,22,(255,230,170),230,10),pcross))
    f=font('Montserrat',24,'Black')
    put_text(out,'SET',f,(255,236,190),58,30,alpha=pset)
    put_text(out,'CAÍN',f,(255,236,190),182,30,alpha=pcain)
    return out
def crown(d,x,y,s,col):
    d.polygon([(x-12*s,y),(x-13*s,y-14*s),(x-6*s,y-7*s),(x,y-17*s),(x+6*s,y-7*s),(x+13*s,y-14*s),(x+12*s,y)],fill=col)
def emblem_kings(p,pc):
    im=Image.new('RGBA',(240,240),(0,0,0,0))
    bg=soft_blob(240,240,120,120,80,80,(230,180,100),int(200*p),25); im.alpha_composite(bg)
    d=ImageDraw.Draw(im); s=(8,12,22,int(255*p))
    d.rounded_rectangle((92,52,148,150),14,fill=s); d.rectangle((82,138,158,160),fill=s); d.rectangle((86,158,94,195),fill=s); d.rectangle((146,158,154,195),fill=s)
    d.ellipse((109,74,131,96),fill=(20,26,40,int(255*p))); d.polygon([(104,100),(136,100),(142,150),(98,150)],fill=(20,26,40,int(255*p)))
    for x in (48,192):
        d.ellipse((x-10,90,x+10,110),fill=s); d.polygon([(x-13,114),(x+13,114),(x+20,198),(x-20,198)],fill=s)
    gc=(255,214,120,int(255*pc))
    crown(d,120,74,1.0,gc); crown(d,48,90,0.8,gc); crown(d,192,90,0.8,gc)
    return im
ML,MH=1300,2200
def s5_layers():
    bg=vgrad(LW,LH,[(0,(6,11,20)),(0.55,(16,28,46)),(1,(6,11,20))])
    far=np2im(stars(bg,120,21,rmax=1.3,bright=(30,110))).convert('RGBA'); d=ImageDraw.Draw(far)
    for cx in (200,700,1200):
        d.arc((cx-260,500,cx+260,1020),180,360,fill=(30,46,70,255),width=26); d.rectangle((cx-260,760,cx-234,1900),fill=(26,40,62)); d.rectangle((cx+234,760,cx+260,1900),fill=(26,40,62))
    far=far.filter(ImageFilter.GaussianBlur(6))
    floor=Image.new('RGBA',(ML,MH),(0,0,0,0)); d=ImageDraw.Draw(floor)
    d.rectangle((0,1700,ML,1735),fill=(40,52,72,255)); d.rectangle((0,1735,ML,1770),fill=(30,40,58,255)); d.rectangle((0,1770,ML,MH),fill=(12,18,30,255))
    cols={(i,l):column_sprite(l,i+1) for i in range(3) for l in (0,1)}
    cone=Image.new('RGBA',(700,1500),(0,0,0,0)); ImageDraw.Draw(cone).polygon([(300,0),(400,0),(560,1500),(140,1500)],fill=(240,200,120,70)); cone=cone.filter(ImageFilter.GaussianBlur(40))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(near); rng=np.random.default_rng(31)
    for i in range(40):
        x,y,r=rng.uniform(0,LW),rng.uniform(0,LH),rng.uniform(4,14); d.ellipse((x-r,y-r,x+r,y+r),fill=(230,200,140,int(rng.uniform(15,50))))
    for i in range(10): near.alpha_composite(soft_blob(LW,LH,rng.uniform(0,LW),rng.uniform(1650,1950),rng.uniform(250,450),40,(120,140,170),40,30))
    near=near.filter(ImageFilter.GaussianBlur(4))
    return dict(far=far,floor=floor,cols=cols,cone=cone,near=near)
COLX=[650-360,650,650+360]
def scene5(t):
    L=cache('s5',s5_layers)
    t1=find('primera:'); t2=find('segunda:'); t3=find('tercera:'); te=S6
    keys=[(S5-0.4,(0,0,0.92)),(S5+2.2,(0,40,1.0)),(t1-0.3,(0,40,1.0)),(t1+0.7,(-423,118,1.55)),(t2-0.5,(-440,135,1.62)),(t2+0.5,(0,118,1.55)),(t3-0.5,(0,135,1.62)),(t3+0.5,(423,118,1.55)),(te-1.5,(440,135,1.62)),(te-0.5,(0,30,0.95)),(te+1,(0,10,0.97))]
    cx,cy,z=keyinterp(t,keys); cx+=12*math.sin(t*0.6)
    c=cam_layer(None,L['far'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    mid=L['floor'].copy()
    lv=[ramp(t,t1,t1+0.6),ramp(t,t2,t2+0.6),ramp(t,t3,t3+0.6)]
    tt=find('tres',S5)
    for i in range(3):
        x0=COLX[i]-CW_//2; y0=700
        if lv[i]>0: comp(mid,L['cone'],COLX[i]-350,y0-500,alpha=lv[i]*(0.85+0.15*math.sin(t*2+i)))
        col=Image.blend(L['cols'][(i,0)],L['cols'][(i,1)],lv[i]) if 0<lv[i]<1 else L['cols'][(i,int(lv[i]>=1))]
        mid.alpha_composite(col,(x0,y0))
        pulse=math.exp(-((t-(tt+0.25*i))/0.25)**2)
        if pulse>0.02: comp(mid,soft_blob(200,200,100,100,50,50,(240,200,120),200,20),COLX[i]-100,y0+110,alpha=pulse)
    ex,ey=lambda i:COLX[i]-120, 700+400
    # emblems
    pa=lv[0]; e1=emblem_angel(eout((t-t1)/1.6),0.5+0.3*math.sin(t*2)) if t>t1 else None
    if e1: comp(mid,e1,COLX[0]-120,ey,alpha=0.3+0.7*pa)
    if t>t2:
        e2=emblem_tree(eout((t-t2-0.1)/1.6),ramp(t,find('Set,')-0.1,find('Set,')+0.3),ramp(t,find('Caín.')-0.1,find('Caín.')+0.3),math.exp(-((t-find('mezclaron'))/0.5)**2))
        comp(mid,e2,COLX[1]-120,ey,alpha=0.3+0.7*lv[1])
    if t>t3:
        e3=emblem_kings(ramp(t,t3,t3+0.8),ramp(t,find('reyes')-0.1,find('reyes')+0.4))
        comp(mid,e3,COLX[2]-120,ey,alpha=0.3+0.7*lv[2])
    f=font('Cinzel',44,'Bold')
    for i,lab in enumerate(['ÁNGELES','SET · CAÍN','REYES']):
        if lv[i]>0: put_text(mid,lab,f,GOLDB,COLX[i],1830,alpha=lv[i],glow=(217,181,106),glow_r=8,glow_a=0.4)
    cam_layer(c,mid,cx,cy,z,0.85)
    cam_layer(c,L['near'],cx,cy,z,1.2)
    tr=te-1.3
    if t>tr: put_text(c,'Tres interpretaciones respetadas',font('CormorantGaramond',58,'SemiBold'),CREAMTXT,W/2,1740,alpha=ramp(t,tr,tr+0.5),shadow=((0,0,0),8,0.9))
    return c,False
# ================= SCENE 6A: timeline =================
def s6a_layers():
    bg=vgrad(LW,LH,[(0,(5,10,18)),(0.5,(15,26,44)),(1,(5,10,18))])
    far=np2im(stars(bg,180,41,rmax=1.3,bright=(30,120))).convert('RGBA'); d=ImageDraw.Draw(far)
    for x in range(0,LW,100): d.line((x,0,x,LH),fill=(24,38,58,255),width=1)
    for y in range(0,LH,100): d.line((0,y,LW,y),fill=(24,38,58,255),width=1)
    far=far.filter(ImageFilter.GaussianBlur(1.5))
    q=Image.new('RGBA',(LW,LH),(0,0,0,0)); put_text(q,'?',font('CormorantGaramond',1100,'Bold'),(40,60,90),LW/2,LH/2+380)
    q=q.filter(ImageFilter.GaussianBlur(14))
    return dict(far=far,q=q)
def scene6a(t):
    L=cache('s6a',s6a_layers)
    ts=find('Siglos'); tsp=find('espías',S6)
    cx=lerp(-70,70,sstep((t-S6)/(S6MAP-S6))); cy=-20+15*math.sin(t*0.5); z=1.06+0.06*sstep((t-S6)/6)
    c=cam_layer(None,L['far'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    cam_layer(c,L['q'],cx,cy,z,0.6,alpha=0.55)
    mid=Image.new('RGBA',(1600,2200),(0,0,0,0)); d=ImageDraw.Draw(mid)
    X=[800-360,800,800+360]; Y=1100
    d.line((150,Y,1450,Y),fill=(110,96,70,160),width=4)
    prog=0.5*ramp(t,ts,ts+0.9)+0.5*ramp(t,find('del',ts),tsp)
    xe=X[0]+(X[2]-X[0])*prog
    gl=Image.new('RGBA',(1600,2200),(0,0,0,0)); dg=ImageDraw.Draw(gl)
    if prog>0:
        dg.line((X[0],Y,xe,Y),fill=(240,200,120,255),width=16)
    dg.ellipse((X[0]-30,Y-30,X[0]+30,Y+30),fill=(240,200,120,255))
    lit=[ramp(t,S6,S6+0.6),ramp(t,ts+0.7,ts+1.1),ramp(t,tsp-0.1,tsp+0.3)]
    for i in range(3):
        if lit[i]>0: dg.ellipse((X[i]-44,Y-44,X[i]+44,Y+44),fill=(240,200,120,int(255*lit[i])))
    gl=gl.crop((0,900,1600,1300)).filter(ImageFilter.GaussianBlur(14))
    mid.alpha_composite(gl,(0,900))
    if prog>0: d.line((X[0],Y,xe,Y),fill=(255,226,160,255),width=6)
    for i in range(3):
        d.ellipse((X[i]-22,Y-22,X[i]+22,Y+22),fill=(30,40,56,255),outline=(217,181,106,255),width=4)
        if lit[i]>0: d.ellipse((X[i]-15,Y-15,X[i]+15,Y+15),fill=(255,226,160,int(255*lit[i])))
    if 0<prog<1: mid.alpha_composite(soft_blob(120,120,60,60,18,18,(255,240,200),255,8),(int(xe-60),Y-60))
    fb=font('Montserrat',46,'ExtraBold'); fs=font('CormorantGaramond',42,'SemiBold')
    labs=[(['Diluvio'],'Génesis 7'),(['Siglos','después'],'generaciones'),(['Los 12','espías'],'(Números 13)')]
    for i,(a,b) in enumerate(labs):
        al=0.35+0.65*lit[i]
        for j,ln in enumerate(a):
            put_text(mid,ln,fb,(255,255,255) if lit[i]>0.5 else (150,150,150),X[i],Y-70-(len(a)-1-j)*54,alpha=al,shadow=((0,0,0),8,0.8))
        put_text(mid,b,fs,GOLDB,X[i],Y+100,alpha=al)
    # icons
    ic=Y-250
    d.arc((X[0]-60,ic-20,X[0]-20,ic+20),200,340,fill=(217,181,106,int(255*lit[0])),width=4)
    for k in range(3):
        xx=X[0]-60+k*40; d.arc((xx,ic-20,xx+40,ic+20),200,340,fill=(217,181,106,int(255*lit[0])),width=4)
        d.arc((xx,ic,xx+40,ic+40),200,340,fill=(217,181,106,int(200*lit[0])),width=3)
    hx=X[1]; a2=int(255*lit[1])
    d.polygon([(hx-30,ic-35),(hx+30,ic-35),(hx,ic)],outline=(217,181,106,a2),width=4); d.polygon([(hx-30,ic+35),(hx+30,ic+35),(hx,ic)],outline=(217,181,106,a2),width=4)
    a3=int(255*lit[2])
    for k in range(12):
        xx=X[2]-110+k*20; d.ellipse((xx-5,ic-22,xx+5,ic-12),fill=(217,181,106,a3)); d.polygon([(xx-6,ic-8),(xx+6,ic-8),(xx+8,ic+20),(xx-8,ic+20)],fill=(217,181,106,a3))
    cam_layer(c,mid,cx,cy,z,0.9)
    return c,False
# ================= SCENE 6B: map =================
MPW,MPH=1400,2300
def map_layer():
    pg=np2im(parchment(MPW,MPH,8)).convert('RGBA'); d=ImageDraw.Draw(pg)
    coast=[(560,0),(520,300),(470,650),(430,1000),(370,1300),(250,1560),(80,1700),(0,1740)]
    d.polygon(coast+[(0,0)],fill=(214,218,208,255))
    d.line(coast,fill=(14,26,43,200),width=4,joint='curve')
    for y in range(120,1700,70):
        for x in range(40,520,110):
            d.arc((x,y,x+40,y+16),200,340,fill=(14,26,43,70),width=2)
    d.ellipse((930-28,420-44,930+28,420+44),fill=(214,218,208,255),outline=(14,26,43,200),width=3)
    jr=[(930,464)]+[(930+18*math.sin(k*1.3),464+k*44) for k in range(1,10)]+[(950,900)]
    d.line(jr,fill=(14,26,43,200),width=3,joint='curve')
    d.ellipse((950-55,880,950+55,1220),fill=(214,218,208,255),outline=(14,26,43,200),width=3)
    rng=np.random.default_rng(3)
    for k in range(40):
        x,y=rng.uniform(560,1250),rng.uniform(300,1400)
        if abs(x-950)<90 and 860<y<1240: continue
        if abs(x-770)<70 and abs(y-1050)<60: continue
        d.line((x-14,y+8,x,y-8,x+14,y+8),fill=(14,26,43,80),width=2)
    for k in range(40):
        x,y=rng.uniform(300,1100),rng.uniform(1650,2150); d.ellipse((x-2,y-2,x+2,y+2),fill=(154,116,50,120))
    f=font('Cinzel',30,'Bold'); fl=font('Cinzel',64,'Bold')
    put_text(pg,'CANAÁN',fl,(14,26,43),790,760,alpha=0.55)
    put_text(pg,'MAR',font('Cinzel',26,'Bold'),(14,26,43),335,600,alpha=0.7); put_text(pg,'MEDITERRÁNEO',font('Cinzel',26,'Bold'),(14,26,43),335,636,alpha=0.7)
    put_text(pg,'MAR',f,(14,26,43),1130,1040,alpha=0.7); put_text(pg,'MUERTO',f,(14,26,43),1130,1080,alpha=0.7)
    put_text(pg,'JORDÁN',font('Cinzel',26,'Bold'),(14,26,43),1060,680,alpha=0.6)
    put_text(pg,'DESIERTO DE PARÁN',font('Cinzel',40,'Bold'),(14,26,43),640,1960,alpha=0.75)
    d.rectangle((24,24,MPW-24,MPH-24),outline=(154,116,50,255),width=5); d.rectangle((40,40,MPW-40,MPH-40),outline=(154,116,50,160),width=2)
    cxr,cyr=1200,240
    d.polygon([(cxr,cyr-70),(cxr+16,cyr),(cxr,cyr+70),(cxr-16,cyr)],outline=(154,116,50,255),width=3); d.polygon([(cxr,cyr-70),(cxr+16,cyr),(cxr-16,cyr)],fill=(154,116,50,255))
    put_text(pg,'N',font('Cinzel',36,'Bold'),(154,116,50),cxr,cyr-84)
    return pg
ROUTE=[(600,1860),(640,1720),(610,1580),(670,1440),(710,1300),(750,1170),(770,1050)]
def route_pts(n=120):
    P=ROUTE; out=[]
    for i in range(len(P)-1):
        p0=P[max(0,i-1)];p1=P[i];p2=P[i+1];p3=P[min(len(P)-1,i+2)]
        for k in range(n//len(P)):
            u=k/(n//len(P))
            out.append(tuple(0.5*((2*p1[j])+(-p0[j]+p2[j])*u+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*u*u+(-p0[j]+3*p1[j]-3*p2[j]+p3[j])*u**3) for j in range(2)))
    out.append(P[-1]); return out
def scene6b(t):
    pg=cache('map',map_layer); R=cache('route',route_pts)
    lt=t-S6MAP
    z=lerp(0.9,1.04,sstep(lt/2.6)); cx=lerp(-10,10,sstep(lt/2.6)); cy=lerp(250,0,sstep(lt/2.6))
    lay=pg.copy(); d=ImageDraw.Draw(lay)
    p=eout(clamp((lt-0.15)/1.2)); n=int(len(R)*p)
    gl=Image.new('RGBA',(MPW,MPH),(0,0,0,0)); dg=ImageDraw.Draw(gl)
    if n>1:
        for k in range(0,n-1,3): d.line(R[k:k+3],fill=(154,116,50,255),width=9)
        dg.line(R[:n],fill=(217,181,106,140),width=26)
    d.ellipse((600-14,1860-14,600+14,1860+14),fill=(14,26,43,255))
    hb=ramp(lt,1.2,1.6)
    if hb>0:
        pul=0.7+0.3*math.sin(lt*6)
        lay.alpha_composite(with_alpha(soft_blob(300,300,150,150,60,60,(240,190,90),230,30),hb*pul),(770-150,1050-150))
    lay.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)) if n>1 else gl)
    d.ellipse((770-18,1050-18,770+18,1050+18),fill=(154,116,50,255),outline=(14,26,43,255),width=4)
    put_text(lay,'HEBRÓN',font('Cinzel',50,'Bold'),(14,26,43),770,1000,alpha=0.5+0.5*hb,glow=(255,236,190) if hb>0 else None,glow_r=6,glow_a=0.9)
    c=cam_layer(None,lay,cx,cy,z,1.0,opaque=True).convert('RGBA')
    return c,True
# ================= SCENE 7: sunset, spies & giants =================
def giant_shape(d,x,yb,h,col):
    s=h/900
    d.ellipse((x-60*s,yb-900*s,x+60*s,yb-745*s),fill=col)
    d.polygon([(x-42*s,yb-760*s),(x+42*s,yb-760*s),(x+52*s,yb-700*s),(x-52*s,yb-700*s)],fill=col)
    d.polygon([(x-210*s,yb-650*s),(x-110*s,yb-705*s),(x+110*s,yb-705*s),(x+210*s,yb-650*s),(x+230*s,yb-520*s),(x+170*s,yb),(x-170*s,yb),(x-230*s,yb-520*s)],fill=col)
    for sd in (-1,1):
        d.polygon([(x+sd*228*s,yb-640*s),(x+sd*275*s,yb-530*s),(x+sd*285*s,yb-130*s),(x+sd*235*s,yb-120*s),(x+sd*210*s,yb-480*s)],fill=col)
def s7_layers():
    sky=vgrad(LW,LH,[(0,(10,18,32)),(0.3,(28,30,54)),(0.45,(86,56,62)),(0.53,(178,104,62)),(0.58,(236,166,92)),(0.62,(160,96,60)),(1,(30,20,26))])
    sky=np2im(stars(sky[:,:,:],80,71,rmax=1.2,bright=(40,140))).convert('RGBA')
    sky.alpha_composite(soft_blob(LW,LH,700,1330,330,260,(255,190,110),150,90))
    sky.alpha_composite(soft_blob(LW,LH,700,1330,78,78,(255,226,170),255,3))
    for i,(x,y,w) in enumerate([(300,980,380),(1050,1040,330),(650,1150,500)]):
        sky.alpha_composite(soft_blob(LW,LH,x,y,w,26,(120,64,60),170,14))
    hill=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(hill)
    xs=np.arange(LW); ys=1440-200*np.exp(-((xs-760)/360)**2)+8*np.sin(xs/37)
    gi=Image.new('RGBA',(LW,LH),(0,0,0,0)); dg=ImageDraw.Draw(gi)
    for x,h in [(600,560),(770,640),(930,540)]:
        giant_shape(dg,x,ys[x]+30,h,(24,14,22,255))
    gi=gi.filter(ImageFilter.GaussianBlur(6))
    rim=gi.getchannel('A').filter(ImageFilter.GaussianBlur(22)).point(lambda v:int(v*0.55)); rc=Image.new('RGBA',(LW,LH),(255,170,90,0)); rc.putalpha(rim)
    hill.alpha_composite(rc); hill.alpha_composite(gi)
    d=ImageDraw.Draw(hill); d.polygon([(i,ys[i]) for i in range(0,LW,4)]+[(LW,LH),(0,LH)],fill=(44,26,34,255))
    haze=Image.new('RGBA',(LW,LH),(0,0,0,0))
    for i in range(6): haze.alpha_composite(soft_blob(LW,LH,100+i*240,1560,330,70,(214,124,70),130,40))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(near)
    nys=1745+18*np.sin(xs/90)+8*np.sin(xs/23)
    d.polygon([(i,nys[i]) for i in range(0,LW,4)]+[(LW,LH),(0,LH)],fill=(10,9,14,255))
    panel=soft_blob(W,H,W/2,600,620,360,(6,10,20),150,90)
    return dict(sky=sky,hill=hill,haze=haze,near=near,nys=nys,panel=panel)
SPX=[150,215,285,345,410,470,560,620,690,755,830,900]
def spy(d,x,yb,h,col,k):
    d.ellipse((x-0.1*h,yb-h,x+0.1*h,yb-0.8*h),fill=col)
    d.polygon([(x-0.13*h,yb-0.93*h),(x+0.13*h,yb-0.93*h),(x+0.16*h,yb-0.78*h),(x-0.16*h,yb-0.78*h)],fill=col)
    d.polygon([(x-0.17*h,yb-0.76*h),(x+0.17*h,yb-0.76*h),(x+0.23*h,yb),(x-0.23*h,yb)],fill=col)
def s7_verse():
    i0=idx('«También',S7-1); i1=idx('langostas.»',S7-1)
    kw={idx('gigantes...',S7),i1}
    fn=font('CormorantGaramond',80,'SemiBold'); fk=font('CormorantGaramond',80,'Bold')
    def st(i,w):
        if i in kw: return dict(font=fk,fill=GOLDHI,glow=(240,190,90),gr=12,ga=0.85,shadow=((0,0,0),8,0.9))
        return dict(font=fn,fill=(222,192,128),shadow=((0,0,0),8,0.9))
    toks=verse_tokens(i0,i1,st)
    return layout(toks,940,98,W/2,560)
def scene7(t):
    L=cache('s7',s7_layers); V=cache('s7v',s7_verse); lt=t-S7
    z=1.0+0.1*sstep(lt/8); cx=-30+60*sstep(lt/8); cy=-20+40*sstep(lt/8)
    c=cam_layer(None,L['sky'],cx,cy,z,0.3,opaque=True).convert('RGBA')
    cam_layer(c,L['hill'],cx+6*math.sin(lt*0.8),cy,z,0.6)
    cam_layer(c,L['haze'],cx-lt*6,cy,z,0.8)
    near=L['near'].copy(); d=ImageDraw.Draw(near)
    tl=find('langostas.'); s=1-0.32*eout((t-tl)/0.6) if t>tl else 1.0
    for k,x in enumerate(SPX):
        lx=x+110; h=(104+((k*37)%17)-8)*s
        spy(d,lx,L['nys'][int(lx)]+4,h,(8,8,12,255),k)
    cam_layer(c,near,cx,cy,z,1.0)
    c.alpha_composite(L['panel'])
    toks,lasty=V; draw_verse(c,toks,t)
    tr=find('Números')
    put_text(c,'Números 13:33 (RVR1960)',font('Cinzel',42,'Bold'),GOLDB,W/2,lasty+110,alpha=ramp(t,tr-0.1,tr+0.35),glow=(217,181,106),glow_r=8,glow_a=0.4,shadow=((0,0,0),8,0.8))
    return c,False
# ================= SCENE 8A: open questions =================
def book_icon(w=300,h=170,a=255):
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); g=(217,181,106,a)
    cx=w//2
    d.arc((cx-140,20,cx+0,120),200,330,fill=g,width=5); d.arc((cx,20,cx+140,120),210,340,fill=g,width=5)
    d.line((cx-138,55,cx-138,150),fill=g,width=5); d.line((cx+138,55,cx+138,150),fill=g,width=5)
    d.arc((cx-140,110,cx,190),200,330,fill=g,width=5); d.arc((cx,110,cx+140,190),210,340,fill=g,width=5)
    d.line((cx,40,cx,160),fill=g,width=5)
    d.polygon([(cx+40,52),(cx+60,52),(cx+60,110),(cx+50,98),(cx+40,110)],fill=g)
    return im
def s8a_layers():
    bg=vgrad(LW,LH,[(0,(5,10,18)),(0.6,(16,28,46)),(1,(6,11,20))])
    far=np2im(stars(bg,200,81,rmax=1.3,bright=(30,130))).convert('RGBA')
    gi=Image.new('RGBA',(LW,LH),(0,0,0,0)); dg=ImageDraw.Draw(gi)
    for x,h in [(380,900),(700,1000),(1020,860)]: giant_shape(dg,x,1900,h,(26,40,62,255))
    far.alpha_composite(gi.filter(ImageFilter.GaussianBlur(18)))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); rng=np.random.default_rng(83)
    for i in range(10): near.alpha_composite(soft_blob(LW,LH,rng.uniform(0,LW),rng.uniform(1400,2100),rng.uniform(250,450),50,(110,130,160),45,30))
    bk=book_icon(); g=bk.filter(ImageFilter.GaussianBlur(8)); bk=Image.alpha_composite(g,Image.alpha_composite(g,bk))
    return dict(far=far,near=near,book=bk)
def scene8a(t):
    L=cache('s8a',s8a_layers); lt=t-S8
    z=1.02+0.08*sstep(lt/5); cx=40*math.sin(lt*0.3); cy=-30*sstep(lt/5)
    c=cam_layer(None,L['far'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    cam_layer(c,L['near'],cx-lt*10,cy,z,1.2)
    q1=find('¿Eran'); q2=find('¿O'); tb=find('La Biblia no')
    dim=1-0.35*ramp(t,tb,tb+0.6)
    fq=font('CormorantGaramond',460,'Bold'); fl=font('Montserrat',56,'ExtraBold')
    for (x,tq,lab,ph) in [(300,q1,'¿Los mismos?',0),(780,q2,'¿Miedo?',1.7)]:
        a=ramp(t,tq-0.05,tq+0.35)
        if a<=0: continue
        sc=lerp(0.7,1.0,eout((t-tq)/0.5)); by=1020+12*math.sin(t*1.3+ph)
        put_text(c,'?',fq,GOLDB,x,by,alpha=a*dim,scale=sc,glow=(240,190,90),glow_r=26,glow_a=0.7)
        put_text(c,lab,fl,(255,255,255),x,1200,alpha=a*dim,shadow=((0,0,0),8,0.9))
    ab=ramp(t,tb,tb+0.6)
    if ab>0:
        sc=lerp(0.85,1.0,eout((t-tb)/0.6)); bk=L['book'].resize((int(300*sc*1.3),int(170*sc*1.3)),Image.BICUBIC)
        comp(c,bk,W/2-bk.size[0]/2,1400,alpha=ab)
    return c,False
# ================= SCENE 8B: parchment Gen 6:5 =================
def s8b_layers():
    pg=np2im(parchment(LW,LH,17,edge=True)).convert('RGBA'); d=ImageDraw.Draw(pg)
    put_text(pg,'GÉNESIS 6',font('Cinzel',60,'Bold'),NAVY,LW/2,LH/2-470)
    d.line((LW/2-230,LH/2-440,LW/2+230,LH/2-440),fill=GOLD,width=3)
    return pg
def s8b_verse():
    i0=idx('Dios vio que la maldad')
    words=['«Y','vio','Jehová','que','la','maldad','de','los','hombres','era','mucha','en','la','tierra...»']
    times=[A[i0][1],A[i0+1][1],A[i0+1][1]+0.18]+[A[i0+2+k][1] for k in range(11)]
    fn=font('CormorantGaramond',84,'SemiBold'); fk=font('CormorantGaramond',84,'Bold')
    toks=[]
    for w,s in zip(words,times):
        if w=='maldad': toks.append(dict(text=w,s=s,font=fk,fill=GOLD,glow=(217,181,106),gr=10,ga=0.5))
        else: toks.append(dict(text=w,s=s,font=fn,fill=NAVY))
    return layout(toks,920,104,W/2,1020)
def scene8b(t):
    pg=cache('s8b',s8b_layers); V=cache('s8bv',s8b_verse); lt=t-S8B
    z=1.0+0.06*sstep(lt/6); cx=20*math.sin(lt*0.4); cy=-10*lt
    c=cam_layer(None,pg,cx,cy,z,1.0,opaque=True).convert('RGBA')
    t5=find('cinco')
    a5=ramp(t,t5-0.05,t5+0.4)
    put_text(c,'5',font('Cinzel',150,'Bold'),GOLD,W/2,700,alpha=a5,scale=lerp(1.3,1.0,eout((t-t5)/0.5)),glow=(217,181,106),glow_r=14,glow_a=0.5)
    toks,lasty=V; draw_verse(c,toks,t)
    ts=toks[0]['s']
    put_text(c,'Génesis 6:5 (RVR1960)',font('Cinzel',42,'Bold'),GOLD,W/2,lasty+120,alpha=ramp(t,ts,ts+0.5))
    return c,True
# ================= SCENE 8C: ark under rain =================
def s8c_layers():
    sky=vgrad(LW,LH,[(0,(4,8,15)),(0.45,(14,24,40)),(0.56,(30,44,64)),(0.57,(12,20,34)),(1,(5,9,16))])
    sky=np2im(sky).convert('RGBA'); rng=np.random.default_rng(91)
    for i in range(22): sky.alpha_composite(soft_blob(LW,LH,rng.uniform(0,LW),rng.uniform(100,1100),rng.uniform(200,420),rng.uniform(50,110),(30,40,58),rng.uniform(120,200),40))
    sky.alpha_composite(soft_blob(LW,LH,760,380,160,60,(200,170,110),120,40))
    sea=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(sea)
    for y in range(1380,LH,26):
        for x in range(int(rng.uniform(-80,0)),LW,160): d.line((x,y,x+rng.uniform(40,110),y),fill=(70,90,120,int(rng.uniform(30,80))),width=2)
    ark=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(ark); ax,ay=700,1370; col=(5,8,14,255)
    d.polygon([(ax-250,ay-60),(ax+250,ay-60),(ax+210,ay),(ax-210,ay)],fill=col)
    d.rectangle((ax-150,ay-120,ax+150,ay-58),fill=col); d.polygon([(ax-170,ay-118),(ax+170,ay-118),(ax+120,ay-160),(ax-120,ay-160)],fill=col)
    for k in range(5): d.rectangle((ax-110+k*50,ay-100,ax-90+k*50,ay-88),fill=(40,36,30,255))
    beam=Image.new('RGBA',(LW,LH),(0,0,0,0)); ImageDraw.Draw(beam).polygon([(700,380),(820,380),(980,1380),(440,1380)],fill=(240,200,120,85)); beam=beam.filter(ImageFilter.GaussianBlur(45))
    return dict(sky=sky,sea=sea,ark=ark,beam=beam)
def scene8c(t):
    L=cache('s8c',s8c_layers); lt=t-S8ARK
    z=1.04+0.07*sstep(lt/3); cx=-20+30*lt/3; cy=10-20*lt/3
    c=cam_layer(None,L['sky'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    cam_layer(c,L['beam'],cx,cy,z,0.6,alpha=0.7+0.3*ramp(lt,0,1.2))
    cam_layer(c,L['sea'],cx-lt*12,cy,z,0.8)
    cam_layer(c,L['ark'],cx,cy+3*math.sin(lt*1.5),z,0.8)
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); rng=np.random.default_rng(int(t*24))
    for i in range(260):
        x=rng.uniform(-100,W); y=rng.uniform(-100,H); L2=rng.uniform(30,70)
        d.line((x,y,x+L2*0.25,y+L2),fill=(170,190,215,int(rng.uniform(25,70))),width=2)
    c.alpha_composite(ov)
    fl=0.0
    for tf,amp in [(0.25,0.22),(0.45,0.12)]:
        if lt>tf: fl+=amp*math.exp(-(lt-tf)/0.08)
    if fl>0.01: c.alpha_composite(Image.new('RGBA',(W,H),(200,210,230,int(255*fl))))
    return c,False
# ================= SCENE 9: question to audience =================
def s9_layers():
    from scenes2 import s5_layers as _s5
    L5=cache('s5',_s5)
    bg=vgrad(LW,LH,[(0,(5,10,18)),(0.55,(16,28,46)),(1,(5,10,18))])
    far=np2im(stars(bg,150,93,rmax=1.3,bright=(30,120))).convert('RGBA')
    for i,x in enumerate([350,700,1050]): comp(far,L5['cols'][(i,1)],x-150,780,alpha=0.22)
    far=far.filter(ImageFilter.GaussianBlur(3))
    near=Image.new('RGBA',(LW,LH),(0,0,0,0)); d=ImageDraw.Draw(near); rng=np.random.default_rng(95)
    for i in range(40):
        x,y,r=rng.uniform(0,LW),rng.uniform(0,LH),rng.uniform(4,14); d.ellipse((x-r,y-r,x+r,y+r),fill=(230,200,140,int(rng.uniform(15,50))))
    near=near.filter(ImageFilter.GaussianBlur(5))
    return dict(far=far,near=near)
def s9_q():
    i0=idx('¿cuál'); i1=idx('más?',S9)
    f=font('Montserrat',86,'Black'); toks=[]
    for i in range(i0,i1+1):
        w,s,e=A[i]; w='¿Cuál' if w=='¿cuál' else w
        toks.append(dict(text=w,s=s,font=f,fill=GOLDB if w=='tres' else (255,255,255),shadow=((0,0,0),10,0.9),glow=(217,181,106) if w=='tres' else None,gr=10,ga=0.5))
    return layout(toks,940,104,W/2,930)
def scene9(t):
    L=cache('s9',s9_layers); V=cache('s9q',s9_q); lt=t-S9
    z=1.0+0.08*sstep(lt/4.8); cx=30*math.sin(lt*0.4); cy=-20*lt/4.8
    c=cam_layer(None,L['far'],cx,cy,z,0.4,opaque=True).convert('RGBA')
    cam_layer(c,L['near'],cx,cy,z,1.2)
    ty=find('tú,',S9-1)
    put_text(c,'¿Y tú?',font('Cinzel',90,'Bold'),GOLDB,W/2,600,alpha=ramp(t,ty-0.25,ty+0.2),scale=lerp(1.2,1,eout((t-ty+0.25)/0.5)),glow=(217,181,106),glow_r=14,glow_a=0.5)
    toks,lasty=V; draw_verse(c,toks,t)
    te=find('explicaciones',S9)+0.1
    fn=font('Cinzel',62,'Bold'); fl=font('Montserrat',38,'Bold')
    for i,(x,lab) in enumerate([(270,'Ángeles'),(540,'Set'),(810,'Reyes')]):
        a=ramp(t,te+0.18*i,te+0.18*i+0.35)
        if a<=0: continue
        sc=lerp(0.6,1,eout((t-te-0.18*i)/0.4)); y=1250
        ring=Image.new('RGBA',(200,200),(0,0,0,0)); dr=ImageDraw.Draw(ring); dr.ellipse((30,30,170,170),outline=(217,181,106,255),width=5,fill=(14,26,43,200))
        ring=Image.alpha_composite(ring.filter(ImageFilter.GaussianBlur(8)),ring).resize((int(200*sc),int(200*sc)))
        comp(c,ring,x-ring.size[0]/2,y-ring.size[1]/2,alpha=a)
        put_text(c,str(i+1),fn,GOLDHI,x,y+24*sc,alpha=a,scale=sc)
        put_text(c,lab,fl,CREAMTXT,x,y+130,alpha=a)
    tc=find('Te leo')
    a=ramp(t,tc-0.05,tc+0.4)
    if a>0:
        f=font('CormorantGaramond',66,'SemiBold'); txt='Te leo en los comentarios'
        put_text(c,txt,f,GOLDB,W/2,1560,alpha=a,glow=(217,181,106),glow_r=8,glow_a=0.35)
        wl=f.getlength(txt)/2; d=ImageDraw.Draw(c)
        ln=Image.new('RGBA',(W,10),(0,0,0,0)); dl=ImageDraw.Draw(ln); k=eout((t-tc)/0.6)*180
        dl.line((W/2-wl-30-k,5,W/2-wl-30,5),fill=(217,181,106,255),width=2); dl.line((W/2+wl+30,5,W/2+wl+30+k,5),fill=(217,181,106,255),width=2)
        comp(c,ln,0,1536,alpha=a)
    return c,False
# ================= SCENE 10: signature =================
def s10_layers():
    pg=np2im(parchment(LW,LH,27,edge=True)).convert('RGBA')
    bk=book_icon(a=255); bk=bk.resize((390,221),Image.BICUBIC)
    # recolor book to brand gold #9A7432
    arr=np.array(bk); arr[...,:3]=GOLD; bk=Image.fromarray(arr)
    return dict(pg=pg,book=bk)
def s10_text():
    i0=idx('Sígueme'); i1=idx('historia.')
    f1=font('CormorantGaramond',72,'Bold'); f2=font('CormorantGaramond',68,'Medium')
    i_line2=idx('Porque',S10)
    l1=[];l2=[]
    for i in range(i0,i1+1):
        w,s,e=A[i]
        if i<i_line2:
            gold=i>=idx('Versículo y Contexto.',S10)
            if w=='Versículo': w='Versículo'
            l1.append(dict(text=w,s=s,font=f1,fill=GOLD if gold else NAVY))
        else: l2.append(dict(text=w,s=s,font=f2,fill=NAVY))
    l1,_=layout(l1,1000,100,W/2,940); l2,last=layout(l2,900,90,W/2,1200)
    return l1+l2
def scene10(t):
    L=cache('s10',s10_layers); toks=cache('s10t',s10_text); lt=t-S10
    z=1.0+0.06*sstep(lt/5.4); cx=15*math.sin(lt*0.5); cy=-12*lt
    c=cam_layer(None,L['pg'],cx,cy,z,1.0,opaque=True).convert('RGBA')
    bk=L['book']; comp(c,bk,W/2-bk.size[0]/2,560+6*math.sin(lt*1.2),alpha=ramp(lt,0.1,0.7))
    d=ImageDraw.Draw(c); k=eout((lt-0.4)/1.2)*320
    if k>0: d.line((W/2-k,1060,W/2+k,1060),fill=GOLD,width=3)
    draw_verse(c,toks,t)
    return c,True
