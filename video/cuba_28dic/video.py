import skia,math,pickle,sys,subprocess,random
import numpy as np
from common import *
WD,HT,FPS=1080,1920,30
NAVY=(11,31,58);GOLD=(201,162,39);SILV=(192,192,192);WHITE=(255,255,255);DEEP=(5,14,28)
def C(c,a=1.0): return skia.Color(int(c[0]),int(c[1]),int(c[2]),int(max(0,min(1,a))*255))
def mix(a,b,k): return tuple(a[i]+(b[i]-a[i])*k for i in range(3))
cl=lambda x,a=0.,b=1.: max(a,min(b,x))
def pr(t,a,d): return cl((t-a)/d)
def eo(x): return 1-(1-cl(x))**3
def eio(x): x=cl(x); return x*x*(3-2*x)
def back(x):
    x=cl(x); s=1.5; x-=1; return x*x*((s+1)*x+s)+1
TF={k:skia.Typeface.MakeFromFile(D+k+".ttf") for k in("mx","mb","ms","pb","ps")}
_fc={}
def font(k,s):
    s=round(s,1)
    if (k,s) not in _fc:
        f=skia.Font(TF[k],s); f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True); f.setHinting(skia.FontHinting.kNone); _fc[k,s]=f
    return _fc[k,s]
def tw(s,k,z): return font(k,z).measureText(s)
def P(col=WHITE,a=1.,st=0,cap=False,**kw):
    p=skia.Paint(AntiAlias=True,Color=C(col,a))
    if st: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(st); p.setStrokeJoin(skia.Paint.kRound_Join)
    if cap: p.setStrokeCap(skia.Paint.kRound_Cap)
    return p
def lin(x0,y0,x1,y1,cols,pos=None,a=1.):
    return skia.GradientShader.MakeLinear([skia.Point(x0,y0),skia.Point(x1,y1)],[C(c,a) for c in cols],pos)
G1,G2,G3=(247,222,140),(201,162,39),(150,113,20)
def goldp(x0,y0,x1,y1,a=1.,st=0,t=None):
    p=P(GOLD,1,st)
    if t is None: p.setShader(lin(x0,y0,x1,y1,[G1,G2,G3,G2],[0,.45,.8,1],a))
    else:
        k=(t*.45)%1.6-.3; q=[0,cl(k-.12),cl(k),cl(k+.12),1]
        p.setShader(lin(x0,y0,x1,y1,[G2,G2,(255,245,200),G2,G2],q,a))
    return p
def text(c,s,x,y,k="mx",z=60,col=WHITE,a=1.,al="c",sh=True,maxw=None,gold=False,t=None,ls=0,scale=1.):
    if a<=0.003: return 0
    if maxw:
        w=tw(s,k,z)+ls*(len(s)-1)
        if w>maxw: z*=maxw/w; ls*=maxw/w
    f=font(k,z); w=f.measureText(s)+ls*(len(s)-1)
    x0=x-(w/2 if al=="c" else w if al=="r" else 0)
    c.save()
    if scale!=1: c.translate(x,y-z*.35); c.scale(scale,scale); c.translate(-x,-(y-z*.35))
    p=goldp(x0,y-z,x0+(w if t is not None else 0),y+ (0 if t is not None else z*.1),a,t=t) if gold else P(col,a)
    def go(p,dx=0,dy=0):
        if ls:
            xx=x0
            for ch in s: c.drawString(ch,xx+dx,y+dy,f,p); xx+=f.measureText(ch)+ls
        else: c.drawString(s,x0+dx,y+dy,f,p)
    if sh:
        q=P((0,6,16),a*.75); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,max(2,z*.09))); go(q,0,z*.05)
    go(p); c.restore(); return w
def rr(c,x,y,w,h,r,p): c.drawRoundRect(skia.Rect.MakeXYWH(x,y,w,h),r,r,p)
def shadow(c,x,y,w,h,r,a=.6,b=26,dy=16):
    q=P((0,4,12),a); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,b)); rr(c,x,y+dy,w,h,r,q)
def glow(c,x,y,r,col=GOLD,a=.5):
    p=P(WHITE); p.setShader(skia.GradientShader.MakeRadial(skia.Point(x,y),r,[C(col,a),C(col,a*.35),C(col,0)],[0,.4,1])); c.drawCircle(x,y,r,p)
SO=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
def img(n):
    i=skia.Image.open(D+n); return i.withDefaultMipmaps() if hasattr(i,"withDefaultMipmaps") else i
FL={k:img(k+".png") for k in("us","cu","rd")}; LOGO=img("cierre_last.png")
# ---------- fondo
def mkbg():
    rng=np.random.default_rng(4); w,h=1240,2200
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    d=np.sqrt(((xx-w/2)/(w*.75))**2+((yy-h*.42)/(h*.62))**2)
    base=np.array(NAVY,np.float32)[None,None]*(1.45-.95*np.clip(d,0,1.1))[...,None]
    from scipy.ndimage import gaussian_filter as gf
    n=gf(rng.normal(size=(h,w)),2)*7+gf(rng.normal(size=(h,w)),(1,40))*28+gf(rng.normal(size=(h//8+1,w//8+1)),6).repeat(8,0).repeat(8,1)[:h,:w]*70
    n=gf(n,.6)+rng.normal(size=(h,w))*1.6
    a=np.clip(base+n[...,None]*np.array([.7,.9,1.2]),0,255).astype(np.uint8)
    return skia.Image.fromarray(np.dstack([a,np.full((h,w),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType)
BG=mkbg()
def bg(c,t):
    c.save(); k=1.02+.03*math.sin(t*.25); c.translate(540+22*math.sin(t*.31),960+22*math.cos(t*.23)); c.scale(k,k)
    c.drawImage(BG,-620,-1100,SO); c.restore()
    # rombos finos en desplazamiento lento
    p=P(SILV,.045,1.5); o=(t*14)%180
    for i in range(-12,24):
        x=i*180+o; c.drawLine(x,0,x+1108,1920,p); c.drawLine(x,1920,x+1108,0,p)
    glow(c,540+260*math.sin(t*.4),800+200*math.cos(t*.33),620,(60,110,180),.16)
VIG=skia.GradientShader.MakeRadial(skia.Point(540,940),1180,[C(DEEP,0),C(DEEP,0),C(DEEP,.55),C(DEEP,.93)],[0,.48,.78,1])
rng=np.random.default_rng(9)
GR=[]
for i in range(6):
    n=rng.normal(size=(512,512))*5; a=np.zeros((512,512,4),np.uint8); a[...,3]=np.clip(np.abs(n),0,255); a[...,:3]=(n>0)[...,None]*a[...,3:4]
    GR.append(skia.Image.fromarray(a,colorType=skia.kRGBA_8888_ColorType).makeShader(skia.TileMode.kRepeat,skia.TileMode.kRepeat,skia.SamplingOptions()))
# ---------- mapa
MP={}
mer=lambda la: -math.degrees(math.log(math.tan(math.pi/4+math.radians(la)/2)))
for k,rs in pickle.load(open(D+"map.pkl","rb")).items():
    b=skia.PathBuilder() if not hasattr(skia.Path(),"moveTo") else skia.Path()
    for r in rs: b.addPoly([skia.Point(x,mer(y)) for x,y in r],True)
    MP[k]=b if isinstance(b,skia.Path) else b.detach()
class Cam:
    def __init__(s,lo,la,z,cy=940): s.lo,s.m,s.z,s.cy=lo,mer(la),z,cy
    def xy(s,lo,la): return 540+(lo-s.lo)*s.z,s.cy+(mer(la)-s.m)*s.z
def cmix(a,b,k):
    r=Cam(0,0,1); z=math.exp(math.log(a.z)*(1-k)+math.log(b.z)*k)
    q=k if abs(a.z-b.z)<1e-6 else (1/a.z-1/z)/(1/a.z-1/b.z)
    r.lo=a.lo+(b.lo-a.lo)*q; r.m=a.m+(b.m-a.m)*q; r.z=z; r.cy=a.cy+(b.cy-a.cy)*k; return r
def drawmap(c,cam,t,hi=("USA","CUB"),gl=()):
    p=P((9,26,50)); p.setShader(lin(0,0,0,1920,[(10,32,62),(8,24,47)])); c.drawRect(skia.Rect.MakeWH(WD,HT),p)
    glow(c,540,900,900,(40,90,150),.28)
    c.save(); c.translate(540,cam.cy); c.scale(cam.z,cam.z); c.translate(-cam.lo,-cam.m)
    g=P(SILV,.09,1.3/cam.z); st=5 if cam.z<90 else 1
    for lo in range(-105,-50,st): c.drawLine(lo,mer(5),lo,mer(50),g)
    for la in range(5,51,st): c.drawLine(-110,mer(la),-50,mer(la),g)
    for i in range(3,0,-1):                    # curvas de costa
        q=P((90,140,200),.10,(i*13+4*math.sin(t*1.6+i))/cam.z)
        for k in MP: c.drawPath(MP[k],q)
    for k,v in MP.items():
        h=k in hi; c.drawPath(v,P((47,88,142) if h else (24,50,86))); c.drawPath(v,P(SILV if h else (110,135,165),.95 if h else .5,(2.6 if h else 1.3)/cam.z))
    for k,a in gl: c.drawPath(MP[k],P(GOLD,.10*a)); c.drawPath(MP[k],P((240,205,90),a,4/cam.z))
    c.restore()
def dotline(c,pts,k,t,col=G1,w=7,a=1.):
    n=len(pts); m=int((n-1)*cl(k)); 
    if m<1: return pts[0]
    pa=skia.Path(); 
    b=skia.PathBuilder() if not hasattr(pa,"moveTo") else pa
    b.moveTo(*pts[0]); [b.lineTo(*q) for q in pts[1:m+1]]
    pa=b if isinstance(b,skia.Path) else b.detach()
    p=P(col,a,w,True); p.setPathEffect(skia.DashPathEffect.Make([3,19],-t*26%22)); 
    q=P(GOLD,.35*a,w*3,True); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,9)); c.drawPath(pa,q); c.drawPath(pa,p)
    return pts[m]
def arc(a,b,h,n=120):
    mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2; dx,dy=b[0]-a[0],b[1]-a[1]; cx,cy=mx-dy*h,my+dx*h
    return [((1-u)**2*a[0]+2*u*(1-u)*cx+u*u*b[0],(1-u)**2*a[1]+2*u*(1-u)*cy+u*u*b[1]) for u in [i/n for i in range(n+1)]]
def pulse(c,x,y,t,r=16,a=1.):
    for i in range(3):
        k=(t*.75+i/3)%1; c.drawCircle(x,y,r+k*80,P(G1,(1-k)*.75*a,4))
    glow(c,x,y,r*3.2,GOLD,.7*a); c.drawCircle(x,y,r,P(WHITE,a)); c.drawCircle(x,y,r*.68,P(GOLD,a))
def flag(c,k,x,y,w,t,amp=12,a=1.,h=None,frame=True,r=0):
    im=FL[k]; iw,ih=im.width(),im.height(); h=h or w*ih/iw; nx,ny=44,6
    pos,tx,col,idx=[],[],[],[]
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx; ph=u*7.2-t*4.2; A=amp*min(1,.12+u*1.1)
            pos.append(skia.Point(x+u*w+A*.25*math.cos(ph),y+j/ny*h+A*math.sin(ph))); tx.append(skia.Point(u*iw,j/ny*ih))
            s=cl(.94+.10*math.cos(ph)*min(1,amp/10)); v=int(255*s); col.append(skia.Color(v,v,v,255))
    for j in range(ny):
        for i in range(nx):
            q=j*(nx+1)+i; idx+=[q,q+1,q+nx+1,q+1,q+nx+2,q+nx+1]
    if frame:
        ol=skia.Path(); top=pos[:nx+1]; bot=pos[-(nx+1):][::-1]
        b=skia.PathBuilder() if not hasattr(ol,"moveTo") else ol
        b.addPoly(top+bot,True); ol=b if isinstance(b,skia.Path) else b.detach()
        q=P((0,4,12),.6*a); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,18)); c.save(); c.translate(0,12); c.drawPath(ol,q); c.restore()
    p=skia.Paint(AntiAlias=True,Shader=im.makeShader(skia.TileMode.kClamp,skia.TileMode.kClamp,SO)); p.setAlphaf(a)
    V=skia.Vertices(skia.Vertices.kTriangles_VertexMode,pos,tx,col,idx)
    c.drawVertices(V,p,skia.BlendMode.kModulate)
    if frame: c.drawPath(ol,P(SILV,.9*a,3))
    return h
def disc(c,k,x,y,r,t,a=1.,s=1.):
    if a<=0: return
    c.save(); c.translate(x,y); c.scale(s,s); im=FL[k]; q=P((0,4,12),.6*a); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,12)); c.drawCircle(0,8,r,q)
    c.save(); pa=skia.Path.Circle(0,0,r) if hasattr(skia.Path,"Circle") else skia.Path().addCircle(0,0,r); c.clipPath(pa,doAntiAlias=True)
    iw,ih=im.width(),im.height(); w=2*r*iw/ih; off={"us":-r,"cu":-r,"rd":-w/2}[k]
    p=skia.Paint(AntiAlias=True); p.setAlphaf(a); c.drawImageRect(im,skia.Rect.MakeXYWH(off,-r,w,2*r),SO,p); c.restore()
    c.drawCircle(0,0,r,P(SILV,a,5)); c.restore()
def tag(c,s,x,y,z=36,a=1.,k="mb",scale=1.,gold=True,maxw=860):
    if a<=0: return
    w=tw(s,k,z); 
    if w>maxw-70: z*=(maxw-70)/w; w=maxw-70
    h=z*1.95; c.save(); c.translate(x,y); c.scale(scale,scale); shadow(c,-w/2-34,-h/2,w+68,h,12,.6*a,14,8)
    rr(c,-w/2-34,-h/2,w+68,h,12,P((9,25,48),.95*a)); rr(c,-w/2-34,-h/2,w+68,h,12,P(GOLD if gold else SILV,a,3))
    text(c,s,0,z*.36,k,z,WHITE,a,sh=False); c.restore()
def paper(c,x,y,w,h,a=1.):
    shadow(c,x,y,w,h,10,.75*a,34,24); p=P(WHITE); p.setShader(lin(x,y,x+w,y+h,[(255,255,255),(243,244,247),(222,226,233)],None,a)); rr(c,x,y,w,h,10,p)
    rr(c,x+16,y+16,w-32,h-32,4,P(GOLD,.8*a,2.5)); rr(c,x,y,w,h,10,P(SILV,a,3))
def scale_icon(c,x,y,s,a=1.,ang=0.,col=None):
    p=goldp(x-s,y-s,x+s,y+s,a,s*.05); p.setStrokeCap(skia.Paint.kRound_Cap)
    c.drawLine(x,y-s*.8,x,y+s*.7,p); c.drawLine(x-s*.4,y+s*.75,x+s*.4,y+s*.75,p)
    dx,dy=s*.7*math.cos(ang),s*.7*math.sin(ang); c.drawLine(x-dx,y-s*.6-dy,x+dx,y-s*.6+dy,p)
    for g in(-1,1):
        ex,ey=x+g*dx,y-s*.6+g*dy; c.drawLine(ex,ey,ex-s*.28,ey+s*.6,p); c.drawLine(ex,ey,ex+s*.28,ey+s*.6,p); c.drawArc(skia.Rect.MakeLTRB(ex-s*.28,ey+s*.42,ex+s*.28,ey+s*.78),0,180,True,goldp(x-s,y-s,x+s,y+s,a))
def lines(c,x,y,w,n,dy,t0,t,a=.5,h=9):
    for i in range(n):
        k=eo(pr(t,t0+i*.07,.5)); ww=w*[1,.94,.98,.6,1,.9,.72][i%7]*k; rr(c,x,y+i*dy,ww,h,h/2,P((150,163,184),a))
def scrim(c,y0,y1,a):
    p=P(WHITE); p.setShader(lin(0,y0,0,y1,[DEEP]*4,[0,.25,.75,1])); p.setShader(skia.GradientShader.MakeLinear([skia.Point(0,y0),skia.Point(0,y1)],[C(DEEP,0),C(DEEP,.8*a),C(DEEP,.8*a),C(DEEP,0)],[0,.25,.75,1])); c.drawRect(skia.Rect.MakeLTRB(0,y0,WD,y1),p)
# ---------- escenas
HAV=(-82.35,23.14); CAL=(-70.52,18.21); US0=(-83.8,33.4)
CA,CB=Cam(-80.4,26.2,42),Cam(-80.9,25.9,46)
def s1(c,t):
    cam=cmix(CA,CB,eio(t/5.2)*.9+.1*t/5.2); drawmap(c,cam,t)
    a,b=cam.xy(*US0),cam.xy(*HAV); pts=arc(a,b,-.30)
    k=.5*eio(pr(t,.45,2.2)); e=dotline(c,pts,k/1.0,t)
    # destino previsto, tenue
    for q in pts[62::7]: c.drawCircle(*q,3,P(WHITE,.28*pr(t,2.4,.5)))
    disc(c,"us",*a,54,t,1,back(pr(t,.1,.5))); 
    x,y=cam.xy(-79.3,22.05); s=back(pr(t,.25,.5)); disc(c,"cu",x,y,54,t,1,s)
    text(c,"ESTADOS UNIDOS",a[0]+76,a[1]+12,"mb",34,WHITE,pr(t,.2,.4),"l",ls=3); text(c,"CUBA",x+84,y+13,"mb",34,WHITE,pr(t,.35,.4),"l",ls=4)
    if t>2.55:
        g=pr(t,2.55,.3); glow(c,*e,80,GOLD,.8*g); c.drawCircle(*e,34*back(g),P((9,25,48),.95)); c.drawCircle(*e,34*back(g),P(GOLD,1,5)); text(c,"?",e[0],e[1]+17,"mx",46*max(.05,back(g)),G1,sh=False)
    u=T("podría")
    if t>u-.05:
        scrim(c,1185,1640,pr(t,u-.05,.2)); k=pr(t,u-.02,.22); sc=1+.9*(1-eo(k))
        text(c,"¿POR LO QUE",540,1352,"mx",90,WHITE,k,maxw=800,scale=sc)
        k=pr(t,T("hacer")-.12,.22); text(c,"PODRÍA HACER?",540,1462,"mx",104,GOLD,k,maxw=800,scale=1+.9*(1-eo(k)),gold=True)
def card(c,k,x,y,w,h,title,body,t,t0,t1,t2):
    e=back(pr(t,t0,.5)); a=pr(t,t0,.25)
    if a<=0: return
    c.save(); c.translate(x+w/2,y+h/2+(1-e)*220); c.scale(.9+.1*e,.9+.1*e); c.translate(-w/2,-h/2)
    shadow(c,0,0,w,h,22,.7*a); p=P(WHITE); p.setShader(lin(0,0,0,h,[(24,54,96),(11,31,58)],None,a)); rr(c,0,0,w,h,22,p)
    on=pr(t,t1,.3)*(1-pr(t,t2,.3)*.0); rr(c,0,0,w,h,22,P(SILV,a,4))
    if on>0: rr(c,0,0,w,h,22,goldp(0,0,w,h,on,6,t=t))
    flag(c,k,36,48,w-72,t,9,a,h=230)
    text(c,title,w/2,385,"pb",66,WHITE,a); rr(c,w/2-70*e,412,140*e,5,2,P(GOLD,a))
    for i,l in enumerate(body):
        q=pr(t,t1+.35+i*.3,.3); text(c,l,w/2,500+i*70+(1-eo(q))*26,"mx",60,G1,q*a,maxw=w-50)
    # comillas: es una declaración de cada parte
    text(c,"“ ”",w/2,h-22+5*math.sin(t*2.4),"pb",96,SILV,.55*a)
    c.restore()
CH=Cam(-82.35,23.02,470,960)
def s2(c,t):
    t0,ts=S[1],T("trump")-.1; k=eio(pr(t,t0-.2,2.2)); cam=cmix(CB,CH,k); cam.z*=1+.022*max(0,t-t0-2)
    drawmap(c,cam,t,gl=[("CUB",.8*pr(t,t0+1,.8))] if t<ts+.6 else []); x,y=cam.xy(*HAV); a=pr(t,t0+1.1,.4)
    if a>0:
        pulse(c,x,y,t,18,a); b=back(pr(t,t0+1.5,.45)); q=pr(t,t0+1.5,.2)
        if q>0: c.drawLine(x,y-24,x,y-24-130*b,P(GOLD,q,4)); tag(c,"Puerto de La Habana · 28 dic 2026",x,y-195,44,q,scale=max(.01,b))
        text(c,"LA HABANA",x,y+92,"mb",38,WHITE,a*.95,ls=8); text(c,"CUBA",540,y+430,"pb",120,WHITE,.20*a,ls=40,sh=False)
    if t>ts-.05:
        c.drawRect(skia.Rect.MakeWH(WD,HT),P(DEEP,.72*eio(pr(t,ts-.05,.4))))
        u1,u2=T("trump"),T("cuba",1)
        card(c,"us",78,600,446,740,"EE. UU.",["drones","y misiles"],t,ts,T("desarrollando")-.4,99)
        card(c,"cu",556,600,446,740,"CUBA",["lo niega"],t,ts,u2+.1,99)
        g=eo(pr(t,ts+.1,.5)); c.drawLine(540,970-430*g,540,970+430*g,goldp(540,540,540,1400,1,4,t=t))
def s3(c,t):
    t0=S[2]; bg(c,t); u=T("prohíbe"); k=eo(pr(t,t0,.7)); z=eio(pr(t,u-.6,1.0))
    c.save(); s=.94+.010*(t-t0)+.05*z; c.translate(540,975+(1-k)*1300); c.rotate(-5*(1-k)+1.2*math.sin(t*.8)*(1-z)); c.scale(s,s); c.translate(-540,-960)
    x,y,w,h=130,530,820,960; paper(c,x,y,w,h); 
    scale_icon(c,540,625,58); text(c,"Carta de la ONU",540,765,"pb",82,NAVY,1,sh=False,maxw=720)
    q=eo(pr(t,T("artículo",0)-.15,.45)); rr(c,540-330*q,797,660*q,5,2,P(GOLD))
    text(c,"Artículo 2, numeral 4",540,875,"mb",56,NAVY,pr(t,T("artículo",0)-.1,.35),sh=False,maxw=700)
    lines(c,205,935,670,2,30,t0+.4,t)
    a=pr(t,u-.25,.3)
    for i,(l,wd) in enumerate([("Prohíbe el uso","prohíbe"),("de la fuerza","la")]):
        yy=1090+i*108; ww=tw(l,"pb",92); q=eio(pr(t,u+i*.42,.42))
        rr(c,540-ww/2-12,yy-68,(ww+24)*q,86,6,P((240,205,90),.42)); rr(c,540-ww/2-12,yy+20,(ww+24)*q,9,4,P(GOLD)); text(c,l,540,yy,"pb",92,NAVY,a,sh=False)
    text(c,"contra otro Estado",540,1290,"ps",54,(50,70,100),pr(t,T("contra")-.05,.3),sh=False)
    lines(c,205,1345,670,3,30,t0+.7,t); c.restore()
def door(c,x,y,w,h,o,t,l1,l2,a,on):
    c.save(); shadow(c,x-20,y-20,w+40,h+20,14,.8*a,30); 
    p=P(WHITE); p.setShader(lin(x,y,x,y+h,[(255,250,225),(246,214,120)],None,a)); c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),p)       # luz interior
    if o>0: glow(c,x+w/2,y+h*.45,w*1.25,(255,235,170),.55*o*a)
    cxs=x+w/2
    if o>.3:
        for i in range(5): yy=y+h-((t*70+i*110)%(h-20)); c.drawCircle(x+w*(.2+.15*i),yy,4,P(WHITE,.8*o))
    for g in(0,1):                      # dos hojas que se pliegan hacia su bisagra
        hw=w/2*(1-.80*o); lx=x if g==0 else x+w-hw
        p=P(GOLD); sh=1-.28*o; cs=[tuple(v*sh for v in q) for q in ((232,198,92),(201,162,39),(156,120,26))]; p.setShader(lin(lx,y,lx+hw,y+h,cs if g==0 else cs,None,a)); sk=h*.05*o
        pa=skia.Path.Polygon([(x,y),(x+hw,y+sk),(x+hw,y+h+sk*.6-sk),(x,y+h)] if g==0 else [(x+w,y),(x+w-hw,y+sk),(x+w-hw,y+h-sk*.4),(x+w,y+h)],True) if hasattr(skia.Path,"Polygon") else None
        c.drawPath(pa,p); c.drawPath(pa,P((110,82,12),a,3))
        for j in range(3):
            yy=y+h*(.07+.31*j); q=skia.Rect.MakeXYWH(lx+hw*.18,yy+sk*.6,hw*.64,h*.24); c.drawRect(q,P((120,90,16),.8*a,4)); c.drawRect(q.makeOffset(3,3),P((255,232,150),.55*a,2))
        c.drawCircle(lx+(hw*.9 if g==0 else hw*.1),y+h*.53,8,P(WHITE,a))
    rr(c,x-14,y-14,w+28,h+14,6,P(SILV,a,8)); 
    pa=skia.Path.Polygon([(x-40,y-18),(x+w/2,y-100),(x+w+40,y-18)],True); q=P(WHITE); q.setShader(lin(x,y-100,x,y-18,[(230,232,238),(150,156,168)],None,a)); c.drawPath(pa,q); scale_icon(c,x+w/2,y-46,22,a)
    for i,l in enumerate((l1,l2)): text(c,l,x+w/2,y+h+74+i*56,"mx",46,G1 if on>.5 else WHITE,a,maxw=w+64)
    c.restore()
def s4(c,t):
    bg(c,t); t0=S[3]; tb=T("y",3)-.15 if False else W[88][1]-.15; a=1-pr(t,tb,.3); 
    if a>0:
        z=1+.016*(t-t0); c.save(); c.translate(540,960); c.scale(z,z); c.translate(-540,-960)
        for i,(x,l1,l2,u) in enumerate([(146,"Consejo","de Seguridad",T("consejo")),(594,"Legítima","defensa · Art. 51",T("legítima"))]):
            e=back(pr(t,t0+i*.18,.55)); 
            if e<=0: continue
            c.save(); c.translate(0,(1-e)*500); door(c,x,690,340,590,eio(pr(t,u-.1,.8)),t,l1,l2,a*pr(t,t0+i*.18,.2),pr(t,u,.2)); c.restore()
        c.restore()
    if t>tb:
        k=back(pr(t,tb+.05,.6)); b=pr(t,tb+.05,.25); u,v=T("ataque")-.05,T("no",0)
        an=-.05*math.sin(t*2.2)*(1-pr(t,u,.4)); an+=-.25*back(pr(t,u,.7))                       # baja el lado izquierdo
        an+=.16*math.sin((t-T("ahí",0))*5)*math.exp(-max(0,t-T("ahí",0))*.8)*(t>T("ahí",0))
        c.save(); z=.96+.014*(t-tb); c.translate(540,960+(1-k)*420); c.scale(z,z); c.translate(-540,-960)
        glow(c,540,900,620,GOLD,.13*b); px,py,L=540,690,270
        st=goldp(300,600,780,1400,b); c.drawRect(skia.Rect.MakeLTRB(px-11,py,px+11,1310),st); rr(c,px-120,1306,240,26,8,st); rr(c,px-170,1330,340,30,8,st); c.drawCircle(px,py,24,st); c.drawCircle(px,py-44,15,st)
        for g,l1,l2,on in((-1,"ATAQUE","ARMADO",pr(t,u,.25)),(1,"SOSPECHA","",pr(t,T("sospecha")-.05,.25))):
            ex,ey=px+g*L*math.cos(an),py+g*L*math.sin(an); pa=goldp(ex-150,ey,ex+150,ey+400,b,5)
            sw=6*math.sin(t*2+g); by=ey+330; c.drawLine(ex,ey,ex-128+sw,by,pa); c.drawLine(ex,ey,ex+128+sw,by,pa); c.drawCircle(ex,ey,11,st)
            c.drawArc(skia.Rect.MakeLTRB(ex-150+sw,by-62,ex+150+sw,by+62),0,180,True,st)
            if g<0: 
                w=250;hh=128; rr(c,ex-w/2+sw,by-hh-2,w,hh,10,P((232,236,242),b)); rr(c,ex-w/2+sw,by-hh-2,w,hh,10,P(GOLD if on>.5 else SILV,b,5)); text(c,l1,ex+sw,by-76,"mx",46,NAVY,b,sh=False); text(c,l2,ex+sw,by-26,"mx",46,NAVY,b,sh=False)
            else:
                w=270;hh=84; p=P(SILV,.95*b,4); p.setPathEffect(skia.DashPathEffect.Make([14,10],t*20)); rr(c,ex-w/2+sw,by-hh-2,w,hh,10,P((24,54,96),.85*b)); rr(c,ex-w/2+sw,by-hh-2,w,hh,10,p); text(c,l1,ex+sw,by-29,"mx",38,WHITE,b*(1-.25*on),sh=False)
        c.drawLine(px-L*math.cos(an),py-L*math.sin(an),px+L*math.cos(an),py+L*math.sin(an),goldp(300,680,780,700,b,18))
        c.restore()
CONT=[(33,72,126),(178,142,34),(150,156,168),(33,72,126),(178,142,34)]
def cont(c,x,y,w,h,col,a=1.):
    shadow(c,x,y,w,h,4,.55*a,12,10); p=P(col); p.setShader(lin(x,y,x,y+h,[mix(col,WHITE,.25),col,mix(col,(0,0,0),.35)],None,a)); rr(c,x,y,w,h,4,p)
    n=11
    for i in range(n): xx=x+14+i*(w-28)/(n-1); c.drawLine(xx,y+12,xx,y+h-12,P((0,0,0),.28*a,4)); c.drawLine(xx+4,y+12,xx+4,y+h-12,P(WHITE,.16*a,2))
    rr(c,x,y,w,h,4,P(SILV,a,3.5))
    for q in((x,y),(x+w-13,y),(x,y+h-13),(x+w-13,y+h-13)): c.drawRect(skia.Rect.MakeXYWH(*q,13,13),P((225,228,234),a))
C0=Cam(-79.3,22.3,95,820); C1=Cam(-70.4,18.75,175,820); C2=Cam(-73.9,20.2,57,800)
def s5(c,t):
    t0,td=S[4],T("dos")-.15
    k=eio(pr(t,td-.1,1.5)); k2=eio(pr(t,T("que",10) if False else W[131][1]-.3,1.0)); cam=cmix(cmix(C0,C1,k),C2,k2); cam.z*=1+.012*(t-td)
    drawmap(c,cam,t,hi=("DOM","CUB"),gl=[("DOM",pr(t,td+.6,.5))])
    x,y=cam.xy(*CAL)
    if t>td+1:
        a=pr(t,td+1.1,.3); pulse(c,x,y,t,13,a); b=back(pr(t,td+1.3,.45))
        if t>td+1.3: ox=60*(1-k2)*0; c.drawLine(x,y+18,x,y+18+62*b,P(GOLD,a,4)); tag(c,"Las Calderas, Peravia",cl(x,300,730),y+116,42,a,scale=max(.01,b))
    text(c,"REPÚBLICA DOMINICANA",*cam.xy(-70.2,20.25),"mb",32,WHITE,pr(t,td+.8,.4),ls=2)
    if k2>0:
        cx,cy=cam.xy(-78.6,21.7); text(c,"CUBA",*cam.xy(-79.6,20.35),"mb",38,WHITE,k2,ls=8); pts=arc((x,y),(cx,cy),-.25)
        u=T("cuba",2); q=eio(pr(t,W[133][1],.55)); cut=pr(t,u+.02,.18); kk=.62*q
        if cut<=0: dotline(c,pts,kk,t)
        else:
            e=eo(pr(t,u+.02,.5)); m=int(120*.5); dotline(c,pts[:max(3,int(m-10*e))],1,t); 
            rest=[(px+18*e,py+90*e*e) for px,py in pts[int(m+6*e):int(120*.62)]]; dotline(c,rest,1,t,a=1-e); X,Y=pts[m]; s=30*back(cut)
            glow(c,X,Y,95,GOLD,.6); [c.drawLine(X-s,Y-g*s,X+s,Y+g*s,P(WHITE,1,20,True)) for g in(-1,1)]; [c.drawLine(X-s,Y-g*s,X+s,Y+g*s,P(GOLD,1,11,True)) for g in(-1,1)]
    # contenedores + contador
    u=T("5",1) if False else W[124][1]-.35
    if t>u-.5:
        p0=eio(pr(t,u-.5,.5)); scrim(c,1090,1900,p0); 
        for i in range(5):
            q=eo(pr(t,u+i*.24,.42)); 
            if q<=0: continue
            row=0 if i>=3 else 1; X=[136,408,680][i] if i<3 else [272,544][i-3]; Y=1408 if row else 1408-122
            bob=2.2*math.sin(t*2.1+i); cont(c,X+(1-q)*900,Y+bob*0-(1-q)*0,264,116,CONT[i],pr(t,u+i*.24,.12))
        q=eo(pr(t,W[126][1]-.1,1.75)); a=pr(t,W[126][1]-.15,.25)
        if a>0:
            n=f"{int(round(70200*q/10)*10):,}"; text(c,n,540,1196,"mx",116,GOLD,a,gold=True,t=t if q>=1 else None,scale=1+.08*math.sin(math.pi*pr(t,W[126][1]+1.6,.3))); text(c,"galones de diésel",540,1250,"mb",44,WHITE,a)
    a=1-pr(t,td,.5)
    if a>0:
        c.saveLayerAlphaf(None,a) if hasattr(c,"saveLayerAlphaf") else c.saveLayerAlpha(None,int(255*a)); bg(c,t); s=1+.03*(t-t0)+1.2*eio(pr(t,td,.5)); c.translate(540,960); c.scale(s,s); c.translate(-540,-960)
        glow(c,540,940,700,(90,140,210),.35); e=eo(pr(t,t0,.6)); c.drawRect(skia.Rect.MakeXYWH(118,560,14,900),goldp(118,560,118,1460,1)); c.drawCircle(125,552,20,goldp(100,530,150,575))
        flag(c,"rd",134,610-(1-e)*30,806*max(.05,e),t,26); text(c,"REPÚBLICA DOMINICANA",552,1310,"pb",56,WHITE,pr(t,t0+.5,.4),maxw=780); c.restore()
def s6(c,t):
    bg(c,t); t0=S[5]; ul=W[154][1]-.25; k=eo(pr(t,t0,.5)); o=eio(pr(t,ul,.6))
    c.save(); c.translate(540,960-o*110+(1-k)*300); z=(1+.008*(t-t0))*(1-.13*o); c.scale(z,z); c.translate(-540,-960); a=k*(1-.55*o)
    text(c,"¿FUE LEGAL?",540,625,"pb",112,GOLD,k*(1-o),gold=True,t=t,maxw=800)
    for i,(l,u) in enumerate([(["Sellos","alterados"],T("sellos")),(["Sin permiso","de transporte"],W[149][1])]):
        e=back(pr(t,t0+.3+i*.2,.5)); on=pr(t,u-.05,.25); 
        if e<=0: continue
        x,y,w,h=120,720+i*250,840,220; c.save(); c.translate((1-e)*(-700 if i==0 else 700),0); shadow(c,x,y,w,h,18,.6*a,22)
        p=P(WHITE); p.setShader(lin(x,y,x+w,y,[(26,58,102),(13,36,68)],None,1)); rr(c,x,y,w,h,18,p); rr(c,x,y,w,h,18,P(SILV,1,3)); 
        if on: rr(c,x,y,w,h,18,goldp(x,y,x+w,y,on,6,t=t))
        cx,cy=x+118,y+h/2; c.drawCircle(cx,cy,72,P((9,25,48))); c.drawCircle(cx,cy,72,P(GOLD,1,4)); g=goldp(cx-40,cy-40,cx+40,cy+40,1,7)
        if i==0:                             # precinto
            c.drawCircle(cx,cy+12,27,g); c.drawArc(skia.Rect.MakeLTRB(cx-22,cy-50,cx+22,cy+4),180,180,False,g); d=10*eo(on)
            b=[(cx-26,cy+22),(cx-9,cy+4),(cx+4,cy+22),(cx+27,cy+2)]; [c.drawLine(*b[j],*b[j+1],P(WHITE,on,6,True)) for j in range(3)]
        else:
            rr(c,cx-29,cy-40,58,80,6,g); [c.drawLine(cx-15,cy-18+j*17,cx+15,cy-18+j*17,P(GOLD,1,5,True)) for j in range(3)]; q=eo(on); c.drawLine(cx-46,cy+46,cx-46+92*q,cy+46-92*q,P(WHITE,on,8,True))
        for j,s in enumerate(l): text(c,s,x+226,y+98+j*68,"mx",62,WHITE if on<.5 else G1,1,"l",maxw=580)
        c.restore()
    a2=pr(t,t0+.8,.4); w=tw("Según las autoridades · Investigación abierta","ms",32); rr(c,540-w/2-30,1248,w+60,62,31,P((9,25,48),.9*a2)); rr(c,540-w/2-30,1248,w+60,62,31,P(SILV,a2,2.5)); c.drawCircle(540-w/2-6,1279,7,P(GOLD,a2*(.55+.45*math.sin(t*5)))) ; text(c,"Según las autoridades · Investigación abierta",550,1290,"ms",32,WHITE,a2,sh=False); c.restore()
    if o>0:
        c.drawRect(skia.Rect.MakeWH(WD,HT),P(DEEP,.55*o)); c.save(); c.translate(540,1000+(1-eo(o))*1100); c.rotate(-3+4*(1-o)+.8*math.sin(t)); z=1+.02*(t-ul); c.scale(z,z); paper(c,-330,-400,660,800); scale_icon(c,0,-250,82)
        text(c,"Ley 17-19",0,-10,"pb",128,NAVY,1,sh=False,maxw=560); q=eio(pr(t,W[156][1],.6)); rr(c,-250,26,500*q,12,6,P(GOLD)); text(c,"República Dominicana",0,100,"ms",42,(50,70,100),1,sh=False); lines(c,-240,165,480,5,34,ul+.4,t); c.restore()
def s7(c,t):
    bg(c,t); t0=S[6]; u=W[176][1]; z=1+.007*(t-t0); c.save(); c.translate(540,960); c.scale(z,z); c.translate(-540,-960)
    for i,(fk,l,g,tt) in enumerate([("us",["Sanción","de EE. UU."],-1,T("sanción")),("rd",["Ley","dominicana"],1,W[178][1])]):
        e=eo(pr(t,t0+.05+i*.12,.6)); on=pr(t,tt-.05,.25); w,h=392,720; x=540+g*(w/2+30)+g*(1-e)*700; c.save(); c.translate(x,940+7*math.sin(t*1.7+i*2)); c.rotate(g*(1.6+.8*math.sin(t*.9+i)))
        if on: glow(c,0,0,430,GOLD,.35*on)
        paper(c,-w/2,-h/2,w,h); hh=130; flag(c,fk,-105,-h/2+58,210,t,5,h=hh)
        for j,s in enumerate(l): text(c,s,0,-42+j*70,"pb",62,NAVY,1,sh=False,maxw=w-56)
        rr(c,-120,58,240,6,3,P(GOLD)); lines(c,-140,105,280,6,36,t0+.5,t); c.restore()
    q=pr(t,u-.05,.3)
    if q>0:
        c.save(); s=1+1.6*(1-eo(q))+.03*math.sin(t*4); c.translate(540,1110); c.scale(s,s); glow(c,0,0,230,GOLD,.6*q); shadow(c,-95,-95,190,190,95,.7*q,20); c.drawCircle(0,0,96,P(NAVY,q)); c.drawCircle(0,0,96,goldp(-96,-96,96,96,q,8)); p=goldp(-50,-50,50,50,q,17); p.setStrokeCap(skia.Paint.kRound_Cap); c.drawLine(-46,-19,46,-19,p); c.drawLine(-46,19,46,19,p); c.drawLine(-26,52,26,-52,p); c.restore()
    else:
        c.drawCircle(540,1110,14+4*math.sin(t*5),P(GOLD,pr(t,t0+.6,.3)))
    c.restore()
def s8(c,t):
    bg(c,t); t0=S[7]; z=1+.02*(t-t0); 
    text(c,"?",540+14*math.sin(t),1330,"pb",1000,GOLD,.10*pr(t,t0,.5),sh=False); c.save(); c.translate(540,960); c.scale(z,z); c.translate(-540,-960)
    L=[("¿NUESTRA",790,150,t0+.35,T("nuestra"),T("ley",3)+9),("LEY",930,150,t0+.5,T("nuestra"),0),("O",1050,80,W[188][1]-1.5,0,0),("LÍNEA",1190,150,t0+1.0,T("línea"),0),("DE AFUERA?",1330,150,t0+1.15,T("línea"),0)]
    for s,y,zz,ta,th,_ in L:
        k=pr(t,ta,.28); hl=pr(t,th-.05,.2) if th else 0; text(c,s,540,y,"mx",zz,GOLD if hl>.5 else WHITE,k,maxw=790,scale=(1+.7*(1-eo(k)))*(1+.05*math.sin(math.pi*pr(t,th-.05,.4)) if th else 1),gold=hl>.5,t=t if hl>.5 else None)
    q=eo(pr(t,t0+.3,.7)); rr(c,540-280*q,640,560*q,5,2,P(GOLD)); rr(c,540-280*q,1392,560*q,5,2,P(GOLD)); c.restore()
def s9(c,t):
    bg(c,t); t0=S[8]; e=eo(pr(t,t0,.9)); z=1+.018*(t-t0); c.save(); c.translate(540,960); c.scale(z,z); glow(c,0,0,640,GOLD,.16*e); a=360*e
    p=P(SILV,1,16); p.setShader(skia.GradientShader.MakeSweep(0,0,[C((230,232,236)),C((110,116,126)),C((245,246,250)),C((120,125,135)),C((230,232,236))])); c.save(); c.rotate(-90+t*20); c.drawArc(skia.Rect.MakeLTRB(-430,-430,430,430),0,a,False,p); c.restore(); c.drawArc(skia.Rect.MakeLTRB(-408,-408,408,408),90,-a,False,P(GOLD,.8,3))
    scale_icon(c,0,-235,88,eo(pr(t,t0,.5)),.12*math.sin(t*2.5))
    for s,y,zz,ta,k in[("SANDOVAL LEGAL",-55,82,T("sandoval")-.05,"pb"),("Donde la ley",85,100,T("donde")-.05,"pb"),("se entiende",195,100,W[198][1]-.05,"pb")]:
        q=eo(pr(t,ta,.35)); text(c,s,0,y+(1-q)*40,k,zz,GOLD,pr(t,ta,.25),gold=True,t=t*1.5 if s[0]!="S" else None,maxw=720)
    rr(c,-220*e,-20,440*e,4,2,P(SILV)); c.restore()
SC=[s1,s2,s3,s4,s5,s6,s7,s8,s9]
# ---------- superposiciones
def frame_(c,t):
    x,y,w,h,r=36,176,1008,1406,46
    p=P(SILV,1,7); ph=t*.5
    p.setShader(skia.GradientShader.MakeSweep(540,880,[C(v) for v in((236,238,242),(120,127,138),(205,208,214),(100,107,118),(245,246,250),(130,136,146),(236,238,242))]))
    c.save(); c.clipRect(skia.Rect.MakeXYWH(540-104,80,208,190),skia.ClipOp.kDifference,True)
    q=P((0,4,12),.55,12); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,8)); rr(c,x,y+4,w,h,r,q)
    rr(c,x,y,w,h,r,p); rr(c,x+13,y+13,w-26,h-26,r-11,P(GOLD,.75,2)); 
    g=P(WHITE,1,7); an=(t*50)%360; g.setShader(skia.GradientShader.MakeSweep(540,880,[C(WHITE,0),C((255,240,190),1),C(WHITE,0),C(WHITE,0)],[0,.03,.07,1],localMatrix=skia.Matrix.RotateDeg(an,skia.Point(540,880)))); rr(c,x,y,w,h,r,g); c.restore()
    for s in(-1,1): c.drawLine(540+s*104,176,540+s*122,176,P(GOLD,1,9))
    c.save(); cx,cy,R=540,178,92; q=P((0,4,12),.7); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,12)); c.drawCircle(cx,cy+6,R+2,q); c.clipPath(skia.Path.Circle(cx,cy,R),doAntiAlias=True); f=R/447; c.drawImageRect(LOGO,skia.Rect.MakeXYWH(cx-540.5*f,cy-803*f,1080*f,1920*f),SO,None); c.restore(); c.drawCircle(cx,cy,R-1,P((205,208,214),1,3))
    k=t/END; c.save(); c.translate(540,1582); c.rotate(45); c.drawRect(skia.Rect.MakeXYWH(-13,-13,26,26),P(NAVY)); c.drawRect(skia.Rect.MakeXYWH(-13,-13,26,26),P(GOLD,1,4)); c.restore()
GT=[]; i=0
for g in G:
    n=sum(map(len,g)); GT.append((W[i][1],W[i+n-1][2],i)); i+=n
def subs(c,t):
    for j,g in enumerate(G[:-2]):
        a=GT[j][0]-.06; b=min(GT[j+1][0]-.06,GT[j][1]+.75)
        if not a<=t<b: continue
        mxw=max(tw(" ".join(l),"mx",80) for l in g); z=80*min(1,900/mxw); i=GT[j][2]; y=370 if len(g)==2 else 420; al=min(pr(t,a,.08)+.3,1)
        for li,l in enumerate(g):
            sp=tw(" ","mx",z); w=sum(tw(q,"mx",z) for q in l)+sp*(len(l)-1); x=540-w/2; yy=y+li*z*1.14
            for q in l:
                s,e=W[i][1],W[i+1][1] if i+1<len(W) else W[i][2]; ww=tw(q,"mx",z); f=font("mx",z); on=s-.04<=t<e-.04; seen=t>=s-.04
                if seen:
                    k=pr(t,s-.04,.13); sc=1+.13*math.sin(math.pi*k)
                    c.save(); c.translate(x+ww/2,yy-z*.35); c.scale(sc,sc); c.translate(-ww/2,z*.35)
                    o=P((3,11,24),al,15); c.drawString(q,0,5,f,o); c.drawString(q,0,0,f,o); c.drawString(q,0,0,f,P((250,208,72) if on else WHITE,al)); c.restore()
                else: c.drawString(q,x,yy,f,P((170,184,206),.42*al))
                x+=ww+sp; i+=1
def stime(t):
    for a,b in FZ:
        if a<=t<b: return a+ (t-a)*.06, (t-a), b-a
    return t,None,None
SUR=[skia.Surface(WD,HT) for _ in range(3)]
def render(t,n):
    tt,fz,fd=stime(t); i=max(j for j in range(9) if tt>=S[j] or j==0); m=SUR[0].getCanvas()
    m.restoreToCount(1); m.save(); d=.34; into=t-S[i]
    if fz is not None: k=1+.045*eo(fz/.12)+.02*fz; sh=16*math.exp(-fz*9); m.translate(540+sh*math.sin(fz*95),930+sh*math.cos(fz*80)); m.scale(k,k); m.translate(-540,-930)
    if i>0 and into<d:
        k=eio(into/d); a=SUR[1].getCanvas(); a.restoreToCount(1); a.save(); SC[i-1](a,t); a.restore(); b=SUR[2].getCanvas(); b.restoreToCount(1); b.save(); SC[i](b,t); b.restore()
        def put(s,sc,al):
            p=skia.Paint(AntiAlias=True); p.setAlphaf(al); m.save(); m.translate(540,960); m.scale(sc,sc); m.translate(-540,-960); m.drawImage(s.makeImageSnapshot(),0,0,SO,p); m.restore()
        if i==1: put(SUR[2],1,1); put(SUR[1],1,1-k)     # el zoom del mapa ya es la transición
        else:
            put(SUR[1],1+.12*k,1); X=-500+2080*k; m.save(); pa=skia.Path.Polygon([(-900,-50),(X+260,-50),(X-260,1970),(-900,1970)],True); m.clipPath(pa,doAntiAlias=True); put(SUR[2],1.10-.10*k,1); m.restore()
            for w,al in((60,.18),(22,.5),(7,1)): m.drawLine(X+260,-50,X-260,1970,P(G1,al,w))
    else: SC[i](m,tt)
    m.restore(); m.save()
    if fz is not None:
        q=P(WHITE); q.setShader(skia.GradientShader.MakeRadial(skia.Point(540,930),1100,[C(DEEP,0),C(DEEP,.25),C((0,3,10),.9)],[0,.45,1])); m.drawRect(skia.Rect.MakeWH(WD,HT),q); m.drawRect(skia.Rect.MakeWH(WD,HT),P(G1,.38*math.exp(-fz*14)))
        r=200+1500*eo(fz/.7); m.drawCircle(540,930,r,P(G1,.55*(1-pr(fz,0,.7)),10))
    p=P(WHITE); p.setShader(VIG); m.drawRect(skia.Rect.MakeWH(WD,HT),p)
    if i<8:
        q=P(WHITE); q.setShader(skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,560)],[C(DEEP,.9),C(DEEP,.72),C(DEEP,0)],[0,.72,1])); m.drawRect(skia.Rect.MakeWH(WD,560),q)
    frame_(m,t); subs(m,t)
    p=P(WHITE); p.setShader(GR[(n//2)%6]); m.drawRect(skia.Rect.MakeWH(WD,HT),p)
    f=pr(t,END-.35,.35); 
    if f>0: m.drawRect(skia.Rect.MakeWH(WD,HT),P((3,8,18),eio(f)))
    f=1-pr(t,0,.12); m.restore()
    return SUR[0].makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
if __name__=="__main__":
    if sys.argv[1]=="f":
        from PIL import Image
        for a in sys.argv[2:]: t=float(a); Image.fromarray(render(t,int(t*30))[...,:3]).save(D+f"f_{t:05.2f}.png")
    else:
        a,b,o=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
        ff=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s {WD}x{HT} -r 30 -i - -c:v libx264 -crf 6 -preset veryfast -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -threads 1 {o}".split(),stdin=subprocess.PIPE)
        for n in range(a,b): ff.stdin.write(render(n/30,n).tobytes())
        ff.stdin.close(); sys.exit(ff.wait())
