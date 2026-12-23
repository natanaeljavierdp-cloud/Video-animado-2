from assets import *
# ---------------- texts/pages --------------------
PW,PH=2048,2970
def _words(r,n):
    L='aaaeeeiiooosnrrldtcmpuvbghy';o=[]
    for _ in range(n):o.append(''.join(r.choice(list(L),r.integers(2,9))))
    return ' '.join(o)
def page_art(seed,feature=None,W0=PW,H0=PH):
    """returns page sRGB array, and gold layer (rgb,alpha) with feature lines [(text,size,y,font,xc)] ; body copy is illegible"""
    r=np.random.default_rng(seed);im=Image.new('L',(W0,H0),0);d=ImageDraw.Draw(im);f=FT('eb-garamond-400.ttf',37);lh=45;m=170;cw=(W0-2*m-70)//2;y0,y1=250,H0-230
    boxes=[]
    if feature:
        for t,s,y,fn,xc in feature:
            ff=FT(fn,s);b=d.textbbox((W0*xc,y),t,font=ff,anchor='mm');boxes.append(tuple(int(q) for q in (b[0]-60,b[1]-26,b[2]+60,b[3]+26)))
    d.text((W0/2,150),_words(r,3).upper(),font=FT('eb-garamond-600.ttf',44),fill=170,anchor='mm')
    for c in range(2):
        x=m+c*(cw+70);y=y0;p=0
        while y<y1:
            if any(b[1]<y+lh and b[3]>y and b[0]<x+cw and b[2]>x for b in boxes):y+=lh;p=0;continue
            t=_words(r,12)
            while d.textlength(t,font=f)>cw:t=t[:-1]
            if r.random()<.12:t=t[:int(len(t)*r.uniform(.3,.8))]
            d.text((x,y),t,font=f,fill=235);y+=lh
    im=im.filter(ImageFilter.GaussianBlur(5.2));a=np.clip(np.asarray(im,f32)/255*1.25,0,1)
    d=ImageDraw.Draw(im:=Image.new('L',(W0,H0),0));
    for x in(m-40,W0/2,W0-m+40):d.line([(x,y0-30),(x,y1+20)],fill=70,width=3)
    d.line([(m-40,y0-30),(W0-m+40,y0-30)],fill=90,width=3);ln=np.asarray(im,f32)/255
    for b in boxes:ln[max(0,b[1]):b[3],max(0,b[0]):b[2]]=0
    g=Image.new('L',(W0,H0),0);d=ImageDraw.Draw(g)
    if feature:
        for t,s,y,fn,xc in feature:d.text((W0*xc,y),t,font=FT(fn,s),fill=255,anchor='mm')
    g=np.asarray(g,f32)/255
    pap=cv2.resize(ctex('Paper001',(1.,.945,.82),.93,1.1,1024,relief=.12),(W0,H0));fx=fbm(H0,W0,3,6,seed+3);yy,xx=np.mgrid[0:H0,0:W0].astype(f32);e=np.minimum(np.minimum(xx,W0-xx)/W0,np.minimum(yy,H0-yy)/H0*1.4)
    st=np.clip(1-e*14,0,1)**2*.22+np.clip(fx-.52,0,1)*.7;pap=pap*(1-st[...,None]*np.array([.35,.6,1.],f32))
    ink=np.clip(a*.82+ln*.5+g*.9,0,1)[...,None];pg=pap*(1-ink)+np.array([.13,.085,.06],f32)*ink
    return pg.astype(f32),g
def pgz(u,T=.16):
    """page height profile from gutter (u=0) to fore edge"""
    return T*(.15+.95*np.sqrt(np.clip(u*5.5,0,1))*(1-.55*np.clip(u-.12,0,1)**1.1)+.0*u)
class Bible:
    """open bible, spine along Y, page size 1 x 1.45. right page = +x"""
    def __init__(s,e,left=None,right=None,loc=(0,0,0),rotz=0,layer='MAIN',scale=1.,tag='',tex=None):
        s.e=e;s.loc=np.array(loc,float);s.sc=scale;s.Rz=eul((0,0,rotz));s.tag=tag
        lea=e.mat('blea',T(e,'blea','Leather037',(.42,.36,.36),.75,1.2,relief=1.3),spec=.22,gloss=26,bump=.002)
        nu,nv=70,40;u,v=uvgrid(nu,nv);s.pages={}
        for sd,art in(('L',left),('R',right)):
            sg=1 if sd=='R' else -1;z=pgz(u)+.004*nz(u*.5,v*.6,2,3 if sg>0 else 5)*np.clip(u*4,0,1);x=u*1.0*sg;y=(v-.5)*1.45
            V=np.stack([x,y,z+.03],-1).reshape(-1,3);uv=np.stack([u if sg>0 else 1-u,v],-1).reshape(-1,2);F=grid(nu,nv) if sg>0 else grid(nu,nv)[:,::-1]
            if art is None:art=page_art(11 if sg>0 else 12)
            m=e.mat('page'+sd+tag,e.img('pg'+sd+tag,art[0]),spec=.02,gloss=12,bump=.0003,wrap=.35);s.pages[sd]=(V,F,uv,art[1]);e.obj('page'+sd,s.tf(V),F,uv,m,layer)
            # gilded block edges
            gt=e.imgs.get('gilt')
            if gt is None:
                n=cv2.GaussianBlur(np.random.default_rng(1).random((512,64)).astype(f32),(0,0),sigmaX=9,sigmaY=.8);n=(n-n.min())/(n.max()-n.min());gt=e.img('gilt',(np.array([.80,.56,.22])*(.35+.8*n[...,None])).astype(f32))
            gm=e.mat('gilt',gt,spec=.8,gloss=30,bump=.0012);P=[]
            uu=np.linspace(0,1,nu);top=pgz(uu)+.03;nk=6
            for ys in(-.725,.725):
                k=np.linspace(0,1,nk)[:,None];Vv=np.stack([np.broadcast_to(uu*sg,(nk,nu)),np.full((nk,nu),ys),.032+(top-.032)*k],-1).reshape(-1,3);P.append((Vv,grid(nu,nk),np.stack([np.broadcast_to(uu,(nk,nu))*2,Vv[:,2].reshape(nk,nu)*7],-1).reshape(-1,2)))
            yy=np.linspace(-.725,.725,nv);k=np.linspace(0,1,nk)[:,None];Vv=np.stack([sg*(1+.012*np.sin(k*np.pi))*np.ones(nv),np.broadcast_to(yy,(nk,nv)),.032+(top[-1]-.032)*k*np.ones(nv)],-1).reshape(-1,3);P.append((Vv,grid(nv,nk),np.stack([np.broadcast_to(yy,(nk,nv)),Vv[:,2].reshape(nk,nv)*7],-1).reshape(-1,2)))
            a,b,c=join(P);e.obj('edge'+sd,s.tf(a),b,c,gm,layer)
            # loose leaves
            for q in range(3):
                h=(.02+.030*q)*(1 if sg>0 else .6);uz=pgz(u)+.034+h*u**2.2*(1+.5*np.sin(v*3+q));V2=np.stack([x*(1-.012*q),y*.998,uz-.002*(3-q)],-1)
                if sg<0 or q==2: # only near edge visible, thin strip
                    pass
        # leather cover
        w=np.linspace(-1.07,1.07,60);y=np.linspace(-.78,.78,30);X,Y=np.meshgrid(w,y);Z=.022+.0*X-.018*np.clip(1-np.abs(X)/.1,0,1);cv=[]
        cv.append((np.stack([X,Y,Z],-1).reshape(-1,3),grid(60,30),np.stack([X*.9,Y*.9],-1).reshape(-1,2)))
        for sgn in(-1,1):
            cv.append(tube(np.stack([w,np.full(60,.78*sgn),np.full(60,.012)],-1),.012,8)[:3]);cv.append(tube(np.stack([np.full(30,1.07*sgn),y,np.full(30,.012)],-1),.012,8)[:3])
        a,b,c=join(cv);e.obj('cover',s.tf(a),b,c,lea,layer)
        # ribbon
        rb=e.imgs.get('rib')
        if rb is None:
            n=np.random.default_rng(2).random((256,64)).astype(f32);n=cv2.GaussianBlur(n,(0,0),sigmaX=.6,sigmaY=5);n=(n-n.min())/(n.max()-n.min());rb=e.img('rib',(np.array([.78,.54,.18])*(.65+.5*n[...,None])).astype(f32))
        rm=e.mat('rib',rb,spec=.5,gloss=18,bump=.0006,wrap=.3);t=np.linspace(0,1,60);yy=.72-1.62*t;xx=.05+.10*t+.03*np.sin(t*5);zz=np.where(yy>-.74,pgz(xx)+.036,0);kk=np.clip((-.72-yy)/.15,0,1);zz=np.where(yy>-.72,pgz(xx)+.036,(pgz(xx)+.036)*(1-kk)**1.5+.006)
        V=np.stack([np.stack([xx+o,yy,zz+.002*abs(o)/.03],-1) for o in(-.032,0,.032)],1).reshape(-1,3);e.obj('ribbon',s.tf(V),grid(3,60),np.stack([np.tile([0,.5,1],60),np.repeat(t*5,3)],-1),rm,layer);s.gl={}
    def tf(s,V):return (np.asarray(V)*s.sc)@s.Rz.T+s.loc
    def at(s,sd,u,v,h=0):
        """world pos on page (u from left, v from bottom of that page)"""
        uu=u if sd=='R' else 1-u;return s.tf([[uu*(1 if sd=='R' else -1),(v-.5)*1.45,float(pgz(uu))+.03+h]])[0]
    def glow(s,sd,key='g',col=(1.,.50,.13)):
        """emissive gold copy of the feature text"""
        V,F,uv,g=s.pages[sd];V=V.copy();V[:,2]+=.0035;q=cv2.resize(cv2.GaussianBlur(g,(0,0),1.2),(1024,1485),interpolation=cv2.INTER_AREA);im=s.e.img('gl'+s.tag+sd+key,np.dstack([q[...,None]*np.array(col,f32),q]).astype(f32))
        m=s.e.mat('gl'+s.tag+sd+key,im);s.e.obj('gl'+sd+key,s.tf(V),F,uv,m,'EM',shadow=False);s.gl[sd+key]=(q,im,np.array(col,f32),fbm(1485,1024,24,3,5));s.reveal(sd,0,key)
    def reveal(s,sd,p,key='g',I=1.,rows=None):
        """p 0..1 sweeps along reading order; rows=[(y0,y1,p)] in page px (0..PH) for independent lines"""
        q,im,c,n=s.gl[sd+key];x=np.linspace(0,1,1024,dtype=f32)[None];w=np.zeros((1485,1024),f32)
        for y0,y1,pp in(rows or [(0,PH,p)]):
            a,b=int(y0/PH*1485),int(y1/PH*1485);w[a:b]=np.clip((pp*1.35-x-n[a:b]*.12)*9,0,1)
        k=q*w;s.e.setimg(im,np.dstack([k[...,None]*c*I,k]).astype(f32))
def table(e,z=0.,layer='MAIN',ext=7,rot=0):
    m=e.mat('tab',T(e,'tab','Wood051',(1.10,.98,.86),1.0,.95,size=2048,relief=1.,sat=.75),spec=.10,gloss=24,bump=.006);r=np.random.default_rng(8);P=[]
    pw=.62;n=int(ext*2/pw)
    for i in range(n):
        x0=-ext+i*pw+.008;x1=x0+pw-.016;nu,nv=10,40;u,v=uvgrid(nu,nv);X=x0+(x1-x0)*u;Y=-ext+2*ext*v;Z=z-.014*np.exp(-np.minimum(u,1-u)*22)+.008*nz(X*.5,Y*.12,2,i)+r.uniform(-.006,.004);P.append((np.stack([X,Y,Z],-1).reshape(-1,3),grid(nu,nv),np.stack([Y*.22+r.random(),X*.42+r.random()],-1).reshape(-1,2)))
    a,b,c=join(P);
    if rot:a=a@eul((0,0,rot)).T
    e.obj('gapdark',[[-ext,-ext,z-.05],[ext,-ext,z-.05],[ext,ext,z-.05],[-ext,ext,z-.05]],[[0,1,2,3]],[[0,0],[1,0],[1,1],[0,1]],e.mat('blea',e.imgs.get('blea') or T(e,'blea','Leather037',(.42,.36,.36),.75,1.2)),layer);return e.obj('table',a,b,c,m,layer)
def candle(e,p,h=.55,r=.075,seed=0,layer='MAIN',plate=True):
    """returns wick tip"""
    im=e.imgs.get('wax')
    if im is None:
        g=np.linspace(0,1,256,dtype=f32)[:,None,None];n=fbm(256,256,6,4,4)[...,None];im=e.img('wax',np.clip(np.array([.93,.80,.58])*(1.0-.45*g)*(.85+.3*n)+np.array([.25,.10,0])*(1-g)**3,0,1).astype(f32))
    m=e.mat('wax',im,spec=.18,gloss=30,wrap=.9,emi=.0,bump=.001);na,nr=48,40;a=np.linspace(0,2*np.pi,na+1);k=np.linspace(0,1,nr);R=r*(1+.05*np.sin(a*3+seed)[None]+.10*np.clip(nz(np.cos(a)*.9,np.sin(a)*.9,3,seed)[None]*4,0,1)*(1-k[:,None]*.6)+.03*nz(a*.3,k[:,None]*.7,3,seed)[...])
    rim=h+r*(.22*np.sin(a+seed)+.08*np.sin(a*3+seed));V=np.stack([R*np.cos(a),R*np.sin(a),k[:,None]*rim],-1)
    ins=[V.reshape(-1,3)];nn=8
    for q in range(1,nn):
        f=1-q/(nn-1)*.999;ins.append(np.stack([R[-1]*f*np.cos(a),R[-1]*f*np.sin(a),rim*f**.5+(h-.02)*(1-f**.5)-.35*r*(1-f)**.5],-1))
    V=np.concatenate(ins);uv=np.stack([np.tile(np.linspace(0,2,na+1),nr+nn-1),np.clip(V[:,2]/h,0,.99)],-1);e.obj('candle',V+np.asarray(p),grid(na+1,nr+nn-1),uv,m,layer)
    w=np.array(p)+[0,0,h-.03];v,f,u,_=tube(smoothpath([w,w+[.004,0,.05],w+[.014,.004,.085]],8),.007,6);e.obj('wick',v,f,u,e.mat('ink',e.img('ink',np.full((8,8,3),.05,f32))),layer)
    if plate:
        pm=e.mat('plate',T(e,'plate','Metal025',(1.,.85,.6),1.,1.),spec=.5,gloss=28,bump=.003);v,f,u=lathe([(0,.0),(r*1.7,.0),(r*2.1,.02),(r*2.25,.05),(r*2.2,.052),(r*2.0,.028),(r*1.6,.012),(0,.012)],48,uvs=(3,3));e.obj('plate',v+np.asarray(p),f,u,pm,layer)
    return w+[.014,.004,.09]
# ---------------- parchment --------------------
def sym(kind,n=700):
    """ink drawing, brush-like"""
    S=2;im=Image.new('L',(n*S,n*S),0);d=ImageDraw.Draw(im);c=n*S/2;q=n*S/100
    def L(p,w):
        p=[(x*q,y*q) for x,y in p];d.line(p,fill=255,width=int(w*q),joint='curve')
        for x,y in p:d.ellipse([x-w*q/2,y-w*q/2,x+w*q/2,y+w*q/2],fill=255)
    t=np.linspace(0,1,60)
    if kind=='cup':
        L([(24+52*0,18)]+[(50-26*math.cos(a*math.pi/2)*1.0,18+36*math.sin(a*math.pi/2)) for a in t],3.4);L([(50+26*math.cos(a*math.pi/2),18+36*math.sin(a*math.pi/2)) for a in t],3.4)
        L([(50+26*math.cos(a*6.283),18+5*math.sin(a*6.283)) for a in t],2.4);L([(28+44*a,30+2.6*math.sin(a*13)) for a in t],1.7);L([(50,54),(50,78)],4.2);L([(45,64),(55,64)],3.4);L([(32+36*a,86-7*math.sin(a*math.pi)) for a in t],3.4);L([(31,87),(69,87)],3.6)
    if kind=='tomb':
        L([(14,86),(14,46)]+[(50-36*math.cos(a*math.pi),46-32*math.sin(a*math.pi)) for a in t]+[(86,86)],3.6);L([(8,87),(92,87)],3.6);L([(34,86),(34,58)]+[(50-16*math.cos(a*math.pi),58-16*math.sin(a*math.pi)) for a in t]+[(66,86)],3.0)
        for y in range(50,86,5):L([(38,y+3),(62,y-1)],1.2)
        L([(73+12*math.cos(a*6.283),73+13*math.sin(a*6.283)) for a in t],3.0);L([(20,60),(30,58)],1.6);L([(72,36),(80,46)],1.6);L([(40,24),(52,20)],1.6)
    if kind=='braid':
        for i in range(11):
            sg=1 if i%2 else -1;y0=14+i*5.7;tp=1-.028*i;A=math.radians(52*sg);el=[]
            ca,sa=math.cos(A),math.sin(A)
            for a in np.linspace(0,6.283,50):
                u=11.*tp*math.cos(a);v=5.0*tp*math.sin(a)*(1+.2*math.cos(a));el.append((50+sg*5.6*tp-u*ca,y0+u*abs(sa)*.8+v*.95-0*sg) if 0 else (50+sg*5.6*tp-sg*u*.72-v*.45*sg*0,y0+u*.62+v))
            d.polygon([(x*q,y*q) for x,y in el],fill=0);L(el,2.0)
            for h in(-.45,0,.45):L([(50+sg*5.6*tp-sg*u*.72,y0+u*.62+h*5*tp*(1-(u/11/tp)**2)**.5) for u in np.linspace(-7.5*tp,7.5*tp,14)],.8)
        L([(42,9),(58,9)],3.4);L([(43,12),(57,12)],2.);L([(45,80),(55,80)],3.4)
        for x in(-7,-4,-1,2,5,8):L([(50+x*.4,81),(50+x*.8,88),(50+x*1.1,95)],1.5)
    a=np.asarray(im.resize((n,n),Image.LANCZOS),f32)/255;w=fbm(n,n,14,4,9);x,y=np.meshgrid(np.arange(n,dtype=f32),np.arange(n,dtype=f32));a=cv2.remap(a,x+(w-.5)*9,y+(np.roll(w,77,0)-.5)*9,cv2.INTER_LINEAR);return np.clip(a*(.62+.75*fbm(n,n,40,3,2)),0,1)
class Parchment:
    def __init__(s,e,w=1.,h=1.5,layer='MAIN',res=(1280,1920),rough=1.,cite=None,uvm=None):
        s.e=e;s.w,s.h=w,h;W0,H0=res;b=cv2.resize(ctex('Paper005',(1.03,.98,.86),1.,1.05,1024,relief=1.),(W0,H0));f1=fbm(H0,W0,3,7,21);f2=fbm(H0,W0,9,5,22);yy,xx=np.mgrid[0:H0,0:W0].astype(f32);ed=np.minimum(np.minimum(xx,W0-xx)/W0,np.minimum(yy,H0-yy)/W0)
        b=b*(1-np.clip(f1-.5,0,1)[...,None]*np.array([.7,1.1,1.5],f32))*(1-.65*np.clip(1-ed*11+(f2-.5)*1.6,0,1)[...,None]**1.5*np.array([.7,1.,1.15],f32))
        fib=cv2.GaussianBlur(np.random.default_rng(3).random((H0,W0)).astype(f32),(0,0),sigmaX=7,sigmaY=.7);fib=(fib-fib.mean())/fib.std();b=b*(1+.035*fib[...,None]);cr=np.abs(f2-.5)<.006;b=b*(1-.16*cv2.GaussianBlur(cr.astype(f32),(0,0),1.)[...,None]);s.base=np.clip(b,0,1);s.sy={};s.W0,s.H0=W0,H0;s.nz=fbm(700,700,10,5,31)
        s.im=e.img('parch',s.base);m=e.mat('parch',s.im,spec=.03,gloss=14,bump=.0022,wrap=.3);s.nu,s.nv=110,160;u,v=uvgrid(s.nu,s.nv);s.u,s.v=u,v
        rg=lambda t,sd:.020*nz(t*1.3,sd,2.,sd)+.012*nz(t*5,sd,2,sd+3)
        s.X=(u-.5)*w+rg(v,1)*(1-u)**8*3*rough-rg(v,2)*u**8*3*rough;s.Y=(v-.5)*h+rg(u,3)*(1-v)**8*3*rough-rg(u,4)*v**8*3*rough
        cs=np.abs(nz(u*1.0,v*1.4,1.1,9));s.Z=.050*nz(u*.6,v*.8,1.,8)+.030*np.exp(-(cs/.035)**2)*.45+.012*nz(u*2.5,v*3.2,1.2,4)+.05*np.maximum(np.abs(u-.5)-.40,0)*4*(1+nz(v,u,1,3))+.06*np.maximum(np.abs(v-.5)-.42,0)*4
        s.Vl=np.stack([s.X,s.Y,s.Z],-1).reshape(-1,3);s.o=e.obj('parch',s.Vl,grid(s.nu,s.nv),np.stack([u,v],-1).reshape(-1,2),m,layer);s.st=None
    def put(s,name,im,cx,cy):s.sy[name]=(im,int(cx*s.W0),int(cy*s.H0))
    def text(s,name,t,size,cx,cy,font='crimson-text-700.ttf'):
        f=FT(font,size);b=f.getbbox(t);w,h=b[2]+30,b[3]+30;im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((15,15),t,font=f,fill=255);s.put(name,np.asarray(im,f32)/255,cx,cy)
    def ink(s,st):
        """st: name->(draw 0..1, erase 0..1)"""
        if st==s.st:return
        s.st=dict(st);b=s.base.copy()
        for n,(dr,er) in st.items():
            im,cx,cy=s.sy[n];h,w=im.shape;x0,y0=cx-w//2,cy-h//2;N_=cv2.resize(s.nz,(w,h));N_=(N_-N_.min())/(N_.max()-N_.min());yy=np.linspace(0,1,h,dtype=f32)[:,None]
            a=im*np.clip((dr*1.5-yy*.75-N_*.6)*6,0,1);k=np.clip((er*1.35-N_)*5,0,1);a=a*(1-k)+im*.10*k*min(dr,1);bu=np.exp(-((er*1.35-N_-.05)/.07)**2)*im*(0<er<1);r=b[y0:y0+h,x0:x0+w]
            r=r*(1-a[...,None]*.93)+np.array([.10,.055,.04],f32)*a[...,None]*.93;b[y0:y0+h,x0:x0+w]=r*(1-bu[...,None])+np.array([.95,.55,.15],f32)*bu[...,None]
        s.e.setimg(s.im,b)
# ---------------- architecture --------------------
def blocks(C,S,ax,ch=.02,r=None,uvs=.5,jit=.0):
    """chamfered blocks. C centers, S sizes (n,3); ax = outward axis index*sign (e.g. 3=+z,-2=-y). Only front+chamfer+sides."""
    C=np.asarray(C,float);S=np.asarray(S,float);n=len(C);r=r or np.random.default_rng(1);k=abs(ax)-1;sg=1 if ax>0 else -1;a,b=[(1,2),(0,2),(0,1)][k]
    cor=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float);V=np.zeros((n,12,3))
    j=r.normal(size=(n,4,2))*jit
    for i,(dep,ins) in enumerate(((-1,0),(1-1e-9,0),(1,1))):
        for q in range(4):
            V[:,i*4+q,a]=C[:,a]+cor[q,0]*(S[:,a]/2-ins*ch)+j[:,q,0];V[:,i*4+q,b]=C[:,b]+cor[q,1]*(S[:,b]/2-ins*ch)+j[:,q,1]
            V[:,i*4+q,k]=C[:,k]+sg*(S[:,k]/2*(dep if i==0 else 1)-(ch if i==1 else 0))
    f=[[8,9,10,11]]+[[4+q,4+(q+1)%4,8+(q+1)%4,8+q] for q in range(4)]+[[q,(q+1)%4,4+(q+1)%4,4+q] for q in range(4)];F=(np.array(f)[None]+np.arange(n)[:,None,None]*12).reshape(-1,4)
    of=r.random((n,1,2))*3;uv=np.stack([V[...,a],V[...,b]],-1)*uvs+of;uv+=np.array([0,0]);dv=V[...,k:k+1]*uvs;uv=uv+dv*np.array([1.8,-1.4]);return V.reshape(-1,3),F,uv.reshape(-1,2)
def wallblocks(w,h,bw,bh,ax,org,dep=.3,seed=0,hole=None,ch=.02,out=.03,uvs=.5):
    r=np.random.default_rng(seed);k=abs(ax)-1;sg=1 if ax>0 else -1;a,b=[(1,2),(0,2),(0,1)][k];C=[];S=[];y=0;row=0
    while y<h-1e-6:
        x=-(row%2)*bw*.5;hh=min(bh,h-y)
        while x<w-1e-6:
            ww=bw*r.uniform(.75,1.25);x0,x1=max(x,0),min(x+ww,w)
            if x1-x0>.04 and not(hole and hole[0]<(x0+x1)/2<hole[1] and hole[2]<y+hh/2<hole[3]):
                c=np.zeros(3);s_=np.zeros(3);c[a]=org[a]+(x0+x1)/2;c[b]=org[b]+y+hh/2;c[k]=org[k]-sg*dep/2+sg*r.uniform(-out,0);s_[a]=x1-x0-.012;s_[b]=hh-.012;s_[k]=dep;C.append(c);S.append(s_)
            x+=ww
        y+=hh;row+=1
    return blocks(C,S,ax,ch,r,uvs,jit=ch*.25)
def stonemat(e,n='stone',tint=(1.,.86,.66),gain=1.25,tex='Rock030',**k):
    return e.mat(n,T(e,n,tex,tint,gain,k.pop('gam',.85),relief=1.),**{**dict(spec=.05,gloss=14,bump=.010),**k})
def terrain(e,f,x0,x1,y0,y1,nx,ny,mat,layer='MAIN',uvs=.5,name='ter'):
    u,v=uvgrid(nx,ny);X=x0+(x1-x0)*u;Y=y0+(y1-y0)*v;return e.obj(name,np.stack([X,Y,f(X,Y)],-1).reshape(-1,3),grid(nx,ny),np.stack([X*uvs,Y*uvs],-1).reshape(-1,2),mat,layer)
def column(e,p,r=.6,h=6.,mat=None,layer='MAIN',seed=0,sc=1.,name='col'):
    mat=mat or stonemat(e,'colst',(1.,.86,.64),1.1,'Concrete012',bump=.008);P=[(r*1.55,0),(r*1.55,.22*r),(r*1.5,.26*r),(r*1.38,.30*r),(r*1.42,.48*r),(r*1.30,.60*r),(r*1.10,.66*r)];n=9;y0=.7*r;y1=h-1.1*r
    for i in range(n):
        a=y0+(y1-y0)*i/n;b=y0+(y1-y0)*(i+1)/n;t=lambda y:r*(1.05-.16*(y-y0)/(y1-y0));P+=[(t(a)-.018*r,a),(t(a),a+.03*r),(t(a+(b-a)*.33),a+(b-a)*.33),(t(a+(b-a)*.66),a+(b-a)*.66),(t(b),b-.03*r),(t(b)-.018*r,b)]
    P+=[(r*.92,y1),(r*1.05,y1+.08*r),(r*1.0,y1+.16*r),(r*1.10,y1+.24*r),(r*1.35,y1+.55*r),(r*1.5,y1+.72*r),(r*1.5,h)];v,f,u=lathe(P,72,.012,seed,uvs=(3,.45/1));u=u*[1,1];u[:,0]*=1.;ab=blocks([[0,0,h+.16*r]],[[3.3*r,3.3*r,.36*r]],-2,.02*r)
    v=v*sc+np.asarray(p);return e.obj(name,v,f,u,mat,layer)
def rope(path,r=.03,pitch=9,seg=160,sides=8,strands=3):
    C=smoothpath(path,seg);_,_,_,(P,N,B,s)=tube(C,1,4);out=[]
    for q in range(strands):
        a=s/(r*pitch)*2*np.pi+q*2*np.pi/strands;S=P+(N*np.cos(a)[:,None]+B*np.sin(a)[:,None])*r*.5;v,f,u,_=tube(S,r*.56,sides);out.append((v,f,u*[1,1/(r*10)]+[q*.3,0]))
    return join(out)
def ropemat(e):
    return e.mat('rope',T(e,'rope','Bark012',(1.0,.82,.55),1.05,.9,rot=False),spec=.03,bump=.003,wrap=.2)
def chain(path,r=.035,th=.009):
    """links along path"""
    P=np.asarray(path,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=max(2,int(s[-1]/(r*1.55)));t=np.linspace(0,s[-1],n);C=np.stack([np.interp(t,s,P[:,k]) for k in range(3)],-1);T_=np.gradient(C,axis=0);T_/=np.linalg.norm(T_,axis=1)[:,None]+1e-9;out=[];a=np.linspace(0,2*np.pi,17)
    for i in range(n):
        q=np.cross(T_[i],[0,0,1.] if abs(T_[i][2])<.9 else [1.,0,0]);q/=np.linalg.norm(q);b=np.cross(T_[i],q);w=q if i%2 else b
        ring=C[i]+T_[i]*(np.cos(a)*r)[:,None]+w*(np.sin(a)*r*.62)[:,None];v,f,u,_=tube(ring,th,6);out.append((v,f,u*[1,4]))
    return join(out)
def ironmat(e):return e.mat('iron',T(e,'iron','Metal025',(.9,.85,.85),.95,1.),spec=.55,gloss=22,bump=.003,rim=.3)
def lamp(e,p,layer='MAIN',s=1.):
    m=e.mat('clay',T(e,'clay','Ground054',(1.,.62,.42),.95,1.),spec=.08,bump=.004);v,f,u=lathe([(0,0),(.05,.0),(.06,.01),(.11,.035),(.125,.06),(.11,.08),(.06,.088),(.045,.095),(.04,.09),(0,.085)],40,uvs=(2,4));k=np.clip((v[:,0]-.06)/.06,0,1);v[:,0]+=k*.05;v[:,1]*=1-.55*k;e.obj('lamp',v*s+np.asarray(p),f,u,m,layer);return np.asarray(p)+np.array([.150,0,.078])*s
def cushion(e,p,sz,mat,rot=0,layer='MAIN',seed=0):
    u,v=uvgrid(40,20);a=u*2*np.pi;b=(v-.5)*np.pi;sg=lambda x,p_:np.sign(x)*np.abs(x)**p_;V=np.stack([sg(np.cos(b),.5)*sg(np.cos(a),.55),sg(np.cos(b),.5)*sg(np.sin(a),.55),sg(np.sin(b),.9)],-1)*(1+.10*nz(u*2,v*2,1,seed)[...,None]);e.obj('cush',(V.reshape(-1,3)*np.asarray(sz)/2)@eul((0,0,rot)).T+np.asarray(p),grid(40,20),np.stack([u*3,v*1.5],-1).reshape(-1,2),mat,layer)
class Curtain:
    """hanging cloth, waves animated"""
    def __init__(s,e,p,w,h,ax='x',mat=None,layer='MAIN',folds=9,amp=.06,seed=0,shadow=True):
        s.e=e;s.nu,s.nv=150,40;u,v=uvgrid(s.nu,s.nv);s.u,s.v=u,v;s.p=np.asarray(p,float);s.w,s.h,s.ax,s.f,s.a,s.sd=w,h,ax,folds,amp,seed;s.o=e.obj('curt',s.V(0),grid(s.nu,s.nv),np.stack([u*w*2,v*h*1.2],-1).reshape(-1,2),mat,layer,shadow=shadow)
    def V(s,t,wind=1.,open=0.):
        u,v=s.u,1-s.v;k=v**1.3;u2=u*(1-open*(.35+.4*np.sin(v*2.4)))
        d=s.a*(np.sin(u*s.f*6.283+s.sd+.5*np.sin(v*3))*(.55+.45*v)+.4*np.sin(u*s.f*2.3*6.283+1+s.sd))+wind*k*(.16*np.sin(t*1.5+u*4+s.sd-v*1.6)+.08*np.sin(t*2.7+u*9-v*3+s.sd))+wind*.10*k
        a=(u2-.0)*s.w+.02*np.sin(v*7+u*30);z=s.h*(1-v)+.02*np.sin(u*s.f*6.283)*(v>.97);q=np.stack([a,d,z],-1) if s.ax=='x' else np.stack([d,a,z],-1);return q.reshape(-1,3)+s.p
    def upd(s,t,**k):s.e.co(s.o,s.V(t,**k))
def occluder(e,ax,at,lo,hi,hole=None,mat=None):
    """shadow-only wall with an opening; keeps light from leaking through stone joints"""
    a,b=lo;c,d=hi;R=[(a,b,c,d)] if hole is None else [(a,b,hole[0],d),(hole[1],b,c,d),(hole[0],b,hole[1],hole[2]),(hole[0],hole[3],hole[1],d)]
    V=[];F=[]
    for x0,y0,x1,y1 in R:
        n=len(V)
        for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1)):V.append((x,at,y) if ax=='y' else (at,x,y))
        F.append((n,n+1,n+2,n+3))
    if mat:e.obj('mort',V,F,[[v[0]*.4,v[2]*.4] for v in V],mat,'BG',smooth=False)
    return e.obj('occ',V,F,None,None,'SH',smooth=False,shadow=False)
# ---------------- lion, landscape --------------------
def sdf_mesh(fn,lo,hi,n):
    from skimage.measure import marching_cubes
    lo=np.asarray(lo,float);hi=np.asarray(hi,float);g=[np.linspace(lo[k],hi[k],n) for k in range(3)];X=np.stack(np.meshgrid(*g,indexing='ij'),-1);d=fn(X);v,f,_,_=marching_cubes(d,0);v=lo+v/(n-1)*(hi-lo);return v,f[:,[0,2,1]]
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def ell(X,c,r):q=(X-np.asarray(c))/np.asarray(r);l=np.linalg.norm(q,axis=-1);return (l-1)*min(r)
def cap(X,a,b,r0,r1=None):
    a=np.asarray(a,float);b=np.asarray(b,float);r1=r0 if r1 is None else r1;h=np.clip(((X-a)@(b-a))/((b-a)@(b-a)),0,1);return np.linalg.norm(X-a-h[...,None]*(b-a),axis=-1)-(r0+(r1-r0)*h)
def skull():
    def f(X):
        Y=X.copy();Y[...,1]=np.abs(Y[...,1]);d=ell(Y,(0,0,.02),(.17,.115,.105));d=smin(d,ell(Y,(.21,0,-.015),(.15,.062,.062)),.05);d=smin(d,cap(Y,(-.16,0,.06),(.05,0,.115),.018,.012),.03)
        z=cap(Y,(.13,.085,-.03),(.02,.155,-.035),.020);z=np.minimum(z,cap(Y,(.02,.155,-.035),(-.10,.11,-.02),.018));d=smin(d,z,.02);d=np.maximum(d,-ell(Y,(.105,.085,.035),(.050,.050,.042)));d=np.maximum(d,-ell(Y,(.355,.0,.005),(.05,.03,.032)));d=np.maximum(d,-ell(Y,(.0,.14,.02),(.07,.045,.05)))
        d=np.minimum(d,cap(Y,(.30,.038,-.055),(.315,.036,-.135),.014,.003))
        for x in(.16,.20,.24):d=np.minimum(d,cap(Y,(x,.055,-.05),(x,.054,-.085),.012,.004))
        j=cap(Y,(-.03,.10,-.10),(.16,.065,-.175),.022,.024);j=smin(j,cap(Y,(.16,.065,-.175),(.31,.02,-.165),.024,.022),.02);j=smin(j,cap(Y,(-.03,.10,-.10),(-.03,.115,-.02),.02,.012),.02);j=np.minimum(j,cap(Y,(.285,.032,-.15),(.295,.032,-.085),.012,.003));return np.minimum(d,j)
    return sdf_mesh(f,(-.22,-.2,-.24),(.40,.2,.17),110)
def lion(e,loc=(0,0,0),rot=0,layer='MAIN',rim=0.):
    """clean lion skeleton lying on its belly/side, ribs arching up. forward=+x"""
    m=e.mat('bone',T(e,'bone','Travertine009',(1.,.93,.78),.95,1.15,relief=1.3),spec=.06,gloss=16,bump=.004,wrap=.2);P=[];Rz=eul((0,0,rot))
    sp=smoothpath([(-.95,.02,.16),(-.7,.0,.30),(-.35,0,.42),(0,0,.47),(.35,0,.46),(.6,0,.42),(.82,0,.36)],27)
    for i,p in enumerate(sp):
        v,f=sdf_mesh_cached();P.append((v*.9+p,f,v[:,:2]*3))
    for i in range(12):
        x=-.22+i*.062;top=np.array([x,0,np.interp(x,sp[:,0],sp[:,2])-.01]);R=.30*math.sin((i+2.2)/13.5*math.pi)**.5
        for sd in(-1,1):
            a=np.linspace(0,2.55,18);y=sd*np.sin(a)*R*.86;z=top[2]-(1-np.cos(a))*R*.72;xx=x-.10*np.sin(a*.6)-.03*a+.008*math.sin(i*5+sd);pt=np.stack([xx,y,z],-1);pt=pt[z>-.04];v,f,u,_=tube(pt,np.interp(np.linspace(0,1,len(pt)),[0,.1,.6,1],[.016,.012,.011,.008]),7,ell=(1,1.5));P.append((v,f,u*[1,3]))
    def bone(a,b,r):
        a,b=np.array(a,float),np.array(b,float);t=np.linspace(0,1,24);rr=r*(1+1.0*np.exp(-(t/.09)**2)+1.0*np.exp(-((1-t)/.09)**2));c=a+(b-a)*t[:,None]+np.array([0,0,.02])*np.sin(t*np.pi)[:,None];v,f,u,_=tube(c,rr,10);P.append((v,f,u*[1,3]))
    for sd in(-1,1):
        bone((-.72,.10*sd,.24),(-.50,.34*sd,.05),.019);bone((-.50,.34*sd,.05),(-.86,.44*sd,.02),.015);bone((-.86,.44*sd,.02),(-1.02,.40*sd,.015),.012);bone((.42,.16*sd,.22),(.36,.40*sd,.04),.019);bone((.36,.40*sd,.04),(.74,.44*sd,.02),.014);bone((.74,.44*sd,.02),(.92,.42*sd,.015),.011)
        v,f=sdf_mesh_cached(1);P.append((v*[1,sd,1]+[-.68,.07*sd,.22],f if sd>0 else f[:,::-1],v[:,:2]*3))
    for q in range(12):
        t=q/12;P.append((lambda v,f:(v*.55*(1-t*.5)+[-1.0-.05*q,.05+.012*q*q*.3,.10-.08*t],f,v[:,:2]*3))(*sdf_mesh_cached()))
    # triangles and quads mixed: convert all to quads(degenerate-free tris -> separate objects)
    V3=[p for p in P if p[1].shape[1]==3];V4=[p for p in P if p[1].shape[1]==4]
    for k,G in(('t',V3),('q',V4)):
        a,b,c=join(G);e.obj('lion'+k,a@Rz.T+np.asarray(loc),b,c,m,layer)
    v,f=skull();v=(v*1.12)@eul((0,18,-14)).T+[1.06,-.03,.20];e.obj('skull',v@Rz.T+np.asarray(loc),f,np.stack([v[:,0]*2+v[:,1],v[:,2]*2],-1),m,layer)
_sc={}
def sdf_mesh_cached(k=0):
    if k not in _sc:
        if k==0:
            f=lambda X:smin(smin(ell(X,(0,0,0),(.034,.036,.034)),cap(X,(0,0,.02),(-.018,0,.085),.010,.006),.015),np.minimum(cap(X,(0,-.02,.012),(0,-.07,.02),.009,.006),cap(X,(0,.02,.012),(0,.07,.02),.009,.006)),.012);_sc[k]=sdf_mesh(f,(-.06,-.09,-.05),(.06,.09,.11),26)
        else:
            f=lambda X:np.maximum(smin(ell(X,(.10,.0,.03),(.13,.022,.07)),ell(X,(-.08,.01,-.05),(.10,.02,.05)),.05),-ell(X,(-.09,.01,-.05),(.04,.06,.022)));_sc[k]=sdf_mesh(f,(-.22,-.05,-.13),(.26,.06,.13),40)
    return _sc[k]
def honeycomb(e,loc,layer='MAIN',s=1.,rot=(0,0,0)):
    """lumpy comb with real hexagonal cells"""
    n=360;h=1024;yy,xx=np.mgrid[0:h,0:h].astype(f32)/h*19;q=np.stack([xx,yy],-1);r_=np.array([1,1.7320508],f32);a=np.mod(q,r_)-r_/2;b=np.mod(q-r_/2,r_)-r_/2;g=np.where((a**2).sum(-1,keepdims=True)<(b**2).sum(-1,keepdims=True),a,b);g=np.abs(g);hx=np.maximum(g[...,0],g@(r_/2));wall=np.clip((hx-.36)/.08,0,1);cid=np.round((q-g)[...,0]*3+(q-g)[...,1]*7);full=fbm(h,h,7,3,5)>.47
    c=np.where(wall[...,None]>.5,np.array([.93,.62,.17],f32),np.where(full[...,None],np.array([.92,.50,.07],f32),np.array([.36,.17,.035],f32)));c=c*(.8+.35*fbm(h,h,16,4,8)[...,None]);c=cv2.GaussianBlur(c.astype(f32),(0,0),1.2);m=e.mat('comb',e.img('comb',np.clip(c,0,1)),spec=.55,gloss=34,bump=.0025,wrap=.75,emi=.12)
    u,v=uvgrid(n,n);H_=cv2.resize(wall.astype(f32),(n,n),interpolation=cv2.INTER_AREA)[::-1];x=(u-.5)*2;y=(v-.5)*2;R=np.sqrt(x*x*.9+y*y*1.1);bod=np.sqrt(np.clip(1-R**2.6,0,1));Z=bod*.10+(H_*.012)*(bod>.12)+.03*nz(u,v,1.5,3)*bod;ed=1+.18*nz(np.arctan2(y,x)*.12,R*0,1.5,6);X=x*.17*ed;Y=y*.21*ed
    V=np.stack([X,Y,Z],-1).reshape(-1,3);bk=V.copy();bk[:,2]*=-.55;ro=eul(rot);F=grid(n,n);ok=(R.reshape(-1)[F]<1.03).all(1);F=F[ok]
    for vv,ff in((V,F),(bk,F[:,::-1])):e.obj('comb',(vv*s)@ro.T+np.asarray(loc),ff,np.stack([u,v],-1).reshape(-1,2),m,layer)
    # honey drips
    P=[];g_=np.random.default_rng(3)
    for k in range(9):
        x0=g_.uniform(-.11,.11);y0=-.19*math.sqrt(max(.05,1-(x0/.17)**2));l=g_.uniform(.05,.16);t=np.linspace(0,1,14);pth=np.stack([x0+0*t,y0-l*t,.045-.02*t],-1);vv,ff,uu,_=tube(pth,.006+.010*t**4*(t<.99)+.002*np.sin(t*9),8);P.append((vv,ff,uu))
    a,b,c_=join(P);e.obj('honey',(a*s)@ro.T+np.asarray(loc),b,c_,e.mat('honey',e.img('honey',np.full((8,8,3),(.95,.50,.06),f32)),spec=1.,gloss=60,wrap=.8,emi=.25),layer)
def grass(e,pts,seed=0,h=.3,n=70,layer='MAIN',spread=.22,name='grass',col=((.30,.25,.09),(.78,.66,.32)),shadow=False):
    """instanced tufts of real blades"""
    im=e.imgs.get('gr'+name)
    if im is None:
        k=np.linspace(1,0,64,dtype=f32)[:,None,None];j=np.random.default_rng(1).random((1,64,1)).astype(f32);im=e.img('gr'+name,np.clip((np.array(col[0])*(1-k)+np.array(col[1])*k)*(.65+.6*j),0,1).astype(f32))
    m=e.mat(name,im,wrap=.7,rim=0);r=np.random.default_rng(seed);obs=[]
    for q in range(3):
        P=[]
        for i in range(n):
            a=r.uniform(0,6.28);o=np.array([*(r.normal(size=2)*spread*.5),0]);d=np.array([math.cos(a),math.sin(a),0]);w=np.array([-d[1],d[0],0])*h*.016;l=h*r.uniform(.5,1.15);bd=r.uniform(.1,.7)
            t=np.array([0,.35,.7,1.]);c=o+d*(bd*l*t**2)[:,None]+np.array([0,0,1.])*(l*t*(1-.18*bd*t))[:,None];ww=np.array([1,.85,.5,.05]);V=np.stack([c-w*ww[:,None],c+w*ww[:,None]],1).reshape(-1,3);uu=r.random();P.append((V,grid(2,4),np.stack([np.full(8,uu),np.repeat(t*.98+.01,2)],-1)))
        a,b,c=join(P);obs.append(e.obj(name+str(q),a,b,c,m,layer,shadow=shadow))
    for i,p in enumerate(pts):
        o=obs[i%3] if i<3 else e.inst(obs[i%3],layer,shadow);e.xf(o,loc=p,rot=(0,0,r.uniform(0,6.28)),scale=r.uniform(.7,1.3))
def vine(e,seed=0,layer='MAIN',grapes=True):
    """one vine plant mesh group -> list of objects around origin (~1.3m)"""
    r=np.random.default_rng(seed);im=e.imgs.get('leaf')
    if im is None:
        n=fbm(256,256,6,5,3)[...,None];y,x=np.mgrid[0:256,0:256]/255.-.5;ve=np.clip(1-np.abs(np.mod(np.arctan2(x,y)*2.2,1.)-.5)*14,0,1)[...,None]*.25;im=e.img('leaf',np.clip(np.array([.34,.42,.13])*(.5+n)+ve*np.array([.4,.4,.2]),0,1).astype(f32))
    lm=e.mat('leaf',im,spec=.12,gloss=16,wrap=.75);wm=e.mat('vwood',T(e,'vwood','Bark012',(.7,.55,.42),.75),bump=.006);tr=smoothpath([(0,0,0),(.05,.03,.3),(-.04,.0,.6),(.03,-.02,.9),(0,0,1.05)],20);W_=[tube(tr,np.linspace(.045,.025,20),8)[:3]];L=[];G=[]
    arms=[smoothpath([(0,0,1.0),(s*.3,.03,1.12),(s*.7,-.02,1.08),(s*1.05,.02,1.12)],20) for s in(-1,1)]
    for a in arms:W_.append(tube(a,np.linspace(.024,.010,20),6)[:3])
    ang=np.linspace(0,2*np.pi,16)[:-1];rad=.55+.45*np.abs(np.cos(ang*2.5))**.7;lx,ly=np.sin(ang)*rad,np.cos(ang)*rad
    for i in range(130):
        a=arms[i%2][r.integers(0,20)]+np.array([r.normal()*.10,r.normal()*.16,r.uniform(-.42,.26)]);s=r.uniform(.055,.10);R=eul((r.uniform(20,130),r.uniform(-50,50),r.uniform(0,360)));V=np.stack([np.r_[0,lx],np.r_[0,ly],np.r_[-.18,.12*np.sin(ang*3)]],-1)*s@R.T+a;F=np.array([[0,k+1,(k+1)%15+1] for k in range(15)]);L.append((V,F,np.stack([np.r_[0,lx]*.45+.5,np.r_[0,ly]*.45+.5],-1)))
    out=[]
    a,b,c=join(W_);out.append(e.obj('vw',a,b,c,wm,layer,shadow=False));a,b,c=join(L);out.append(e.obj('vl',a,b,c,lm,layer,smooth=False,shadow=False))
    if grapes:
        gm=e.mat('grape',e.img('grape',np.full((8,8,3),(.30,.10,.26),f32)),spec=.6,gloss=40,wrap=.4);u,v=uvgrid(9,6);S=np.stack([np.cos(u*6.283)*np.cos((v-.5)*3.1416),np.sin(u*6.283)*np.cos((v-.5)*3.1416),np.sin((v-.5)*3.1416)],-1).reshape(-1,3)
        for k in range(5):
            c0=arms[k%2][r.integers(3,18)]+[0,r.normal()*.05,-.1]
            for q in range(34):
                z=q/34;rr=.055*(1-z)**.6;an=q*2.4;G.append((S*.019+c0+[rr*math.cos(an),rr*math.sin(an),-.20*z],grid(9,6),np.zeros((54,2))))
        a,b,c=join(G);out.append(e.obj('vg',a,b,c,gm,layer,shadow=False))
    return out
def skyfn(sun_dir,seed=0,I=1.,cols=((.95,.42,.13),(.42,.22,.22),(.035,.06,.15)),sunI=14.,rad=.022):
    sd=np.asarray(sun_dir,float);sd/=np.linalg.norm(sd);cl=fbm(512,1024,4,6,seed+40)
    def f(e):
        h,w=H//2,W//2;x=((np.arange(w)+.5)/w*2-1)*e.tx;y=(1-(np.arange(h)+.5)/h*2)*e.ty;d=np.stack([*np.meshgrid(x,y),-np.ones((h,w))],-1);d/=np.linalg.norm(d,axis=-1,keepdims=True);d=(d@e.R.T).astype(f32);z=d[...,2]
        k=np.clip(z*2.2,0,1)[...,None];c=np.array(cols[0],f32)*(1-np.clip(k*2.6,0,1))+np.array(cols[1],f32)*np.clip(k*2.6,0,1)*(1-np.clip(k*2.6-1,0,1))+np.array(cols[2],f32)*np.clip(k*2.6-1,0,1)
        u=((np.arctan2(d[...,0],d[...,1])/6.2832*3+e.sky_t*.004)%1*1023).astype(f32);v=np.clip(z*2.0,0,1)*500;q=cv2.remap(cl,u,v.astype(f32),cv2.INTER_LINEAR);q=np.clip((q-.47)*4.5,0,1)[...,None]
        a=np.clip(d@sd.astype(f32),-1,1);g=np.exp((a-1)*34)[...,None];g2=np.exp((a-1)*5)[...,None];c=c+q*(np.array([1.,.40,.16],f32)*(.25+1.6*g2)-c*.35)*.75;c=c+g2*np.array([.9,.36,.10],f32)*.55+g*np.array([1.6,.85,.32],f32);s_=np.clip((a-math.cos(rad))/(1-math.cos(rad))*3,0,1)[...,None];c=c+s_*np.array([1.,.78,.45],f32)*sunI
        return cv2.resize(c*I,(W,H),interpolation=cv2.INTER_LINEAR)
    return f
