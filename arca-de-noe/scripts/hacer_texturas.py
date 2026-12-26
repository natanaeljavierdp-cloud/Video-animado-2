"""Hornea las texturas del proyecto a partir de materiales CC0 de ambientCG."""
import cv2,numpy as np,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R='/home/user/work/tex/';O=os.path.join(os.path.dirname(__file__),'../texturas/');F='/home/user/work/fonts/'
rng=np.random.default_rng(7)
def L(n,m='Color'):
    i=cv2.imread(f'{R}{n}/{n}_2K-JPG_{m}.jpg'); return i.astype(np.float32)/255
def S(n,a): cv2.imwrite(O+n,np.clip(a*255,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
def noise(h,w,s,o=4):
    a=np.zeros((h,w),np.float32);amp=1;t=0
    for k in range(o):
        n=max(2,int(s*2**k));g=rng.random((max(2,int(n*h/w)),n)).astype(np.float32)
        g=np.concatenate([g,g[:, :1]],1)
        a+=amp*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC);t+=amp;amp*=.5
    return a/t
# --- madera embreada: tablas horizontales, juntas, clavos, chorreados
wood=L('Wood080');g=wood.mean(2);g=(g-g.mean())/g.std()
def planks(W,H,rows,tint,var=.22,ppm=180,seed=1,joint=5.5,drip=True):
    r=np.random.default_rng(seed);out=np.zeros((H,W,3),np.float32);ph=H/rows
    for k in range(rows):
        y0,y1=int(k*ph),int((k+1)*ph);h=y1-y0;x=0;nx=max(2,round(W/ppm/joint));cuts=np.sort((np.arange(nx)+r.random(nx)*.6)*W/nx).astype(int)
        cuts=np.append(cuts,cuts[0]+W)
        for a,b in zip(cuts[:-1],cuts[1:]):
            w=b-a;oy=r.integers(0,2048-h);ox=r.integers(0,2048)
            sc=1.4;yy=(oy+np.arange(h)*sc).astype(int)%2048;xx=(ox+(np.arange(w)*.8)).astype(int)%2048
            p=g[np.ix_(yy,xx)];v=1+var*(r.random()*2-1)
            sh=np.minimum(1,np.minimum(np.arange(h)+.5,h-np.arange(h)-.5)/(.045*ppm*.6))**.7
            c=np.clip(1+.34*p,.25,2.2)*v*(.25+.75*sh[:,None])
            ed=np.minimum(1,np.minimum(np.arange(w)+.5,w-np.arange(w)-.5)/5)**.6;c=c*(.3+.7*ed)
            hue=1+.12*(r.random()-.5);c3=c[...,None]*np.array(tint)*np.array([1/hue,1,hue])
            for nxp in (14,w-14):
                for nyp in (h*.28,h*.72):
                    if w>60: cv2.circle(c3,(int(nxp),int(nyp)),max(2,int(.022*ppm)),[float(q)*.25 for q in tint],-1,cv2.LINE_AA)
            ii=(np.arange(a,b))%W;out[y0:y1][:,ii]=c3
    if drip:
        n=noise(H,W,6);d=noise(8,W,60,3);d=cv2.resize(d,(W,H));m=np.clip((d*.6+n*.6-.52)*4,0,1)[...,None]
        out=out*(1-.34*m)+np.array([.030,.026,.028])*m*.34
        s=noise(H,W,40,4);out*=(.75+.5*s)[...,None]
    return out
S('casco.jpg',planks(4096,1880,26,(.165,.235,.325),var=.3))
S('vigas.jpg',planks(2048,512,1,(.135,.20,.29),joint=40,drip=False,var=0)*np.clip(.6+.8*noise(512,2048,12),.4,1.3)[...,None])
S('interior.jpg',planks(4096,2048,14,(.20,.33,.50),drip=False,var=.3))
S('piso.jpg',planks(2048,2048,8,(.17,.27,.40),drip=False,var=.3)*(.6+.7*noise(2048,2048,8))[...,None])
S('rampa.jpg',planks(2048,512,2,(.13,.20,.29),drip=False,var=.3,joint=40))
# techo: tejuelas de madera
def shingles(W=4096,H=2048,rows=16):
    r=np.random.default_rng(4);out=np.zeros((H,W,3),np.float32);h=H//rows;gt=g.T
    for k in range(rows):
        x=-r.integers(0,60)
        while x<W:
            w=int(r.integers(55,120));ox,oy=r.integers(0,1800),r.integers(0,1800);p=gt[oy:oy+h,ox:ox+w]
            v=.7+.6*r.random();c=np.clip(1+.35*p,.3,2)*v
            c*=(.35+.65*np.linspace(1,.35,h)[::-1][:,None]);c[:, :3]*=.25;c[-6:]*=.35
            a,b=max(0,x),min(W,x+w)
            if b>a: out[k*h:(k+1)*h,a:b]=(c[:,a-x:b-x,None]*np.array([.17,.175,.19]))
            x+=w
    return out*(.6+.8*noise(H,W,20))[...,None]
S('techo.jpg',shingles())
rk=L('Rock035')*.55+L('Rock020')*.45;rk=rk*np.array([.85,.92,1.0])
S('roca.jpg',cv2.resize(rk*1.05,(2048,2048)))
# grava: mezcla celular de piedras
def gravel(N=2048,n=5200):
    from scipy.spatial import cKDTree
    p=rng.random((n,2))*N;q=np.concatenate([p+np.array([a,b])*N for a in(-1,0,1) for b in(-1,0,1)]);t=cKDTree(q)
    yy,xx=np.mgrid[:N,:N];d,i=t.query(np.stack([xx.ravel(),yy.ravel()],1),k=2,workers=4)
    e=np.clip((d[:,1]-d[:,0])/14,0,1).reshape(N,N)**.6;c=(.35+.95*rng.random(n))[i[:,0]%n].reshape(N,N)
    return (cv2.resize(rk,(N,N))*1.2*c[...,None]+.03)*(.12+.88*e)[...,None]
S('grava.jpg',gravel())
S('cuerda.jpg',L('Rope001')*.75)
S('cuero.jpg',np.clip(L('Leather037')*np.array([.42,.5,.55])*(.55+.9*noise(2048,2048,10))[...,None]*(1+2.2*(L('Leather026').mean(2)-L('Leather026').mean()))[...,None],0,1))
S('paja.jpg',np.clip(L('ThatchedRoof001A')*np.array([.75,1.25,1.5])*.62*(1+1.6*(L('ThatchedRoof001A').mean(2)-L('ThatchedRoof001A').mean()))[...,None],0,1))
S('mesa.jpg',planks(4096,2048,5,(.10,.165,.26),drip=False,var=.25,ppm=700,joint=30))
# --- paginas
CRE=np.array([236,244,247])/255 # BGR F7F4EC
def paper(w,h,par=False):
    b=cv2.resize(L('Paper001'),(w,h)).mean(2);b=1+1.6*(b-cv2.GaussianBlur(b,(0,0),30));n=noise(h,w,3)
    c=(b*(.90+.14*n))[...,None]*(CRE if not par else np.array([.52,.71,.83]))
    if par:
        f=cv2.resize(L('Paper006').mean(2),(w,h));c=c*(1+1.8*(f-f.mean()))[...,None]
        st=noise(h,w,5,5);c=c*(1-.13*np.clip((st-.55)*5,0,1)[...,None]*np.array([1.2,1,.8]))
    yy,xx=np.mgrid[:h,:w];ed=np.minimum(np.minimum(xx,w-xx)/w,np.minimum(yy,h-yy)/h);c*=(.72+.28*np.clip(ed/.05,0,1)**.6)[...,None]
    return c
def font(f,s,wg=None):
    x=ImageFont.truetype(F+f,s)
    if wg:x.set_variation_by_axes([wg])
    return x
def bible(name,verse,cita,hl,book,seedy,big=66,top=690):
    """una pagina 2048x2900: dos columnas; el versiculo real ocupa el bloque central legible"""
    W,H=2048,2900;ink=Image.new('L',(W,H),0);gold=Image.new('L',(W,H),0);blur=Image.new('L',(W,H),0)
    d=ImageDraw.Draw(ink);g2=ImageDraw.Draw(gold);db=ImageDraw.Draw(blur);r=np.random.default_rng(seedy)
    f=font('Garamond.ttf',big,620);fs=font('Garamond.ttf',40,500);fh=font('Cinzel.ttf',84,700)
    d.text((W/2,170),book,font=fh,fill=255,anchor='mm');d.line((180,250,W-180,250),fill=170,width=4)
    # texto simulado, ilegible
    def greek(x0,x1,y0,y1,st=58):
        y=y0
        while y<y1:
            x=x0
            while x<x1-20:
                w=r.integers(18,120);w=min(w,x1-x)
                for k in range(int(w//15)): 
                    hh=r.integers(9,17);db.rectangle((x+k*15,y-hh,x+k*15+8,y+10),fill=int(r.integers(120,215)))
                x+=w+17
            y+=st
    cx=W//2;greek(170,cx-45,330,top-110);greek(cx+45,W-170,330,top-110)
    # bloque del versiculo a todo lo ancho
    words=verse.split();lines=[[]];mx=W-2*190
    for w in words:
        if d.textlength(' '.join(lines[-1]+[w]),font=f)>mx: lines.append([])
        lines[-1].append(w)
    y=top;lh=int(big*1.32);hw=hl.split();flat=[re.sub(r'\W','',w).lower() for w in words];hk=[re.sub(r'\W','',w).lower() for w in hw]
    st=[i for i in range(len(flat)) if flat[i:i+len(hk)]==hk][0];k=0;boxes=[]
    for ln in lines:
        x=190
        for w in ln:
            wl=d.textlength(w+' ',font=f)
            if st<=k<st+len(hk): g2.rectangle((x-10,y-6,x+wl-4,y+lh-12),fill=255);boxes.append((x,y,x+wl,y+lh))
            d.text((x,y),w,font=f,fill=255);x+=wl;k+=1
        y+=lh
    yc=y+30;d.text((W-200,yc),cita,font=font('Cinzel.ttf',int(big*.92),800),fill=255,anchor='ra');y=yc+int(big*2.1)
    greek(170,cx-45,y,H-200);greek(cx+45,W-170,y,H-200);d.line((cx,330,cx,top-120),fill=110,width=2);d.line((cx,y,cx,H-200),fill=110,width=2)
    bl=cv2.GaussianBlur(np.array(blur).astype(np.float32),(0,0),4.2)/255*.62;ik=np.array(ink).astype(np.float32)/255
    p=paper(W,H);a=np.clip(ik*.93+bl,0,1)[...,None];p=p*(1-a)+np.array([.10,.085,.075])*a
    gm=cv2.GaussianBlur(np.array(gold).astype(np.float32),(0,0),5)/255
    # marca de resaltado: el compositor la reconoce por la saturacion y la enciende
    tint=np.array([.16,.72,1.0]);p=p*(1-gm[...,None])+p*tint*gm[...,None]
    S(name,p);print(name,len(lines),'lineas',boxes[0],boxes[-1]);return
import re
G='15 Y de esta manera la harás: de trescientos codos la longitud del arca, de cincuenta codos su anchura, y de treinta codos su altura.'
U='20 Pero no os regocijéis de que los espíritus se os sujetan, sino regocijaos de que vuestros nombres están escritos en los cielos.'
bible('pagina_genesis.jpg',G,'Génesis 6:15','trescientos codos la longitud del arca','GÉNESIS 6',3,big=132,top=760)
bible('pagina_lucas.jpg',U,'Lucas 10:20','vuestros nombres están escritos en los cielos','LUCAS 10',5,big=132,top=760)
def page_plain(name,seed):
    W,H=1024,1450;b=Image.new('L',(W,H),0);d=ImageDraw.Draw(b);r=np.random.default_rng(seed)
    for x0,x1 in((85,490),(534,940)):
        y=110
        while y<H-90:
            x=x0
            while x<x1-10:
                w=min(r.integers(9,60),x1-x)
                for k in range(int(w//8)): d.rectangle((x+k*8,y-r.integers(5,9),x+k*8+4,y+5),fill=int(r.integers(120,215)))
                x+=w+9
            y+=29
    a=(cv2.GaussianBlur(np.array(b).astype(np.float32),(0,0),2.2)/255*.62)[...,None];S(name,paper(W,H)*(1-a)+.09*a)
page_plain('pagina_texto.jpg',11)
W,H=2048,2700;p=paper(W,H,True)
ln=Image.new('L',(W,H),0);d=ImageDraw.Draw(ln)
for k in range(17):
    y=420+k*128
    pts=[(210+i*20,y+rng.normal()*1.0) for i in range(82)];d.line(pts,fill=210,width=5)
d.line((330,300,330,H-180),fill=120,width=4)
a=(cv2.GaussianBlur(np.array(ln).astype(np.float32),(0,0),1.3)/255*.8)[...,None]
S('pergamino.jpg',p*(1-a)+np.array([.08,.13,.22])*a)
# canto dorado (hojas)
e=np.repeat(rng.random((512,1)).astype(np.float32),512,1)*.45+.55;S('canto.jpg',e[...,None]*np.array([.20,.52,.80]))
