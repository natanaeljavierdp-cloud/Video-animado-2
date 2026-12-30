"Texturas de paginas y pergaminos (Pillow/numpy). uso: python pages.py ROOT"
import sys,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=sys.argv[1]; PW,PH=2048,2896; os.makedirs(R+'/t',exist_ok=True)
def font(sz,w=600,f='EBG'): return ImageFont.truetype(f'{R}/fonts/{f}.ttf',sz)
def T(n,s=(PW,PW)): a=cv2.cvtColor(cv2.imread(f'{R}/tex/{n}_Color.jpg'),cv2.COLOR_BGR2GRAY).astype(np.float32)/255; a=cv2.resize(a,s); lo,hi=np.percentile(a,[2,98]); return np.clip((a-lo)/(hi-lo),0,1)
def ns(seed,o=5,g=.55,w=PW,h=PH):
    r=np.random.default_rng(seed); t=np.zeros((h,w),np.float32); a=1;W=0
    for k in range(o): c=2**(k+1); t+=a*cv2.resize(r.random((c*2+2,c+2)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); W+=a; a*=g
    t/=W; return np.clip((t-t.min())/(t.max()-t.min()),0,1)
hx=lambda h:np.float32([int(h[i:i+2],16)/255 for i in(1,3,5)])
ramp=lambda l,a,b:hx(a)+(hx(b)-hx(a))*l[...,None]
def save(n,a,q=93): Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(f'{R}/t/{n}.jpg',quality=q)
WL="lorem ipsum dolor sit amet consectetur adipiscing elit sed eiusmod tempor incididunt labore magna aliqua enim minim veniam quis nostrud exercitation ullamco laboris nisi aliquip".split()
def filler(d,r,x0,y0,x1,y1,sz=36,lh=45,num=True):
    f=font(sz); fb=font(int(sz*.6)); y=y0; nl=0
    while y<y1-sz:
        x=x0
        if nl<=0 and num: d.text((x,y+2),str(r.integers(1,9)),font=fb,fill=150); x+=26; nl=r.integers(2,6)
        nl-=1
        while True:
            w=''.join(r.permutation(list(WL[r.integers(len(WL))]))); tw=d.textlength(w+' ',font=f)
            if x+tw>x1: break
            d.text((x,y),w,font=f,fill=225); x+=tw+r.integers(0,5)
        y+=lh
def paper(seed,a='#d6c49a',b='#f7f1de'):
    p=np.tile(T('Paper001')*.45+T('Paper006')*.2,(2,1))[seed*83:seed*83+PH]; l=np.clip(p+ns(seed)*.38,0,1); c=ramp(l,a,b); y,x=np.mgrid[0:PH,0:PW].astype(np.float32); e=np.minimum(np.minimum(x,PW-x),np.minimum(y,PH-y))/PW+.03*(ns(seed+50)-.5); c*=(1-.36*np.exp(-np.maximum(e,0)/.022))[...,None]; st=np.clip((ns(seed+90)-.70)*5,0,1)*.06; return c*(1-st[...,None]*np.float32([.6,.9,1.2]))
def page(name,seed,side='R',lines=None,vy=.42,gap=60,head='LEVÍTICO'):
    "lines: [(texto,tamano,fuente)] : lo que se ilumina en dorado dentro de la pagina"
    r=np.random.default_rng(seed); P=paper(seed%7); m=Image.new('L',(PW,PH)); d=ImageDraw.Draw(m); ml,mr=(200,150) if side=='R' else (150,200); cx=(ml+PW-mr)//2; g=36; y0,y1=340,PH-230; v0=v1=y1
    if lines:
        hg=sum(int(s*1.12) for _,s,_ in lines)+2*gap; v0=int(PH*vy-hg/2); v1=v0+hg
        for a,b in((y0,v0),(v1,y1)): filler(d,r,ml,a,cx-g,b); filler(d,r,cx+g,a,PW-mr,b)
    else: filler(d,r,ml,y0,cx-g,y1); filler(d,r,cx+g,y0,PW-mr,y1)
    t=np.asarray(m.filter(ImageFilter.GaussianBlur(3.0)),np.float32)/255*.80; m2=Image.new('L',(PW,PH)); d=ImageDraw.Draw(m2)
    f=font(88); d.text((cx-d.textlength(head,font=f)/2,150),head,font=f,fill=235); d.line((ml,285,PW-mr,285),fill=170,width=3); d.line((cx,y0,cx,v0-20 if lines else y1),fill=110,width=2)
    if lines:
        d.line((cx,v1+20,cx,y1),fill=110,width=2); emi=np.zeros((PH,PW,3),np.float32); y=v0+gap; X0,X1=ml,PW-mr
        for s,sz,fn in lines:
            f=font(sz,f=fn); w=d.textlength(s,font=f); x=cx-w/2; d.text((x,y),s,font=f,fill=245); q=Image.new('L',(PW,PH)); ImageDraw.Draw(q).text((x,y),s,font=f,fill=255); emi[...,0]=np.maximum(emi[...,0],np.asarray(q,np.float32)/255); y+=int(sz*1.12)
        emi[...,1]=np.clip((np.arange(PW)-X0)/(X1-X0),0,1); emi[...,2]=cv2.GaussianBlur(cv2.dilate(emi[...,0],np.ones((13,13))),(0,0),16); save(name+'_e',emi,96)
    t=np.maximum(t,np.asarray(m2,np.float32)/255)*(.80+.2*ns(seed+7)); save(name,P*(1-t[...,None])+hx('#241a14')*t[...,None])
def edge():
    r=np.random.default_rng(1); l=cv2.resize(r.random((300,64)).astype(np.float32),(1024,1024),interpolation=cv2.INTER_LINEAR); l=cv2.GaussianBlur(l,(9,1),0); save('canto',ramp(np.clip(l*1.1-.1,0,1),'#5a3c12','#e8bd6a'))
def parch(name,seed,lines=None):
    P=ramp(np.clip(np.tile(T('Paper001'),(2,1))[:PH]*.4+ns(seed)*.65,0,1),'#94713f','#dcc18e'); st=np.clip((ns(seed+1)-.58)*5,0,1)*.35; P*=1-st[...,None]*np.float32([.6,.85,1.1]); r=np.random.default_rng(seed); fb=np.zeros((PH,PW),np.float32)
    for k in range(6000): x,y=r.random()*PW,r.random()*PH; a=r.normal()*.5+(1.57 if r.random()<.3 else 0); L=r.uniform(12,80); cv2.line(fb,(int(x),int(y)),(int(x+L*np.cos(a)),int(y+L*np.sin(a))),float(r.uniform(-.14,.17)),1,cv2.LINE_AA)
    P*=1+fb[...,None]; y,x=np.mgrid[0:PH,0:PW]
    for cx,cy,rr in((500,2250,200),(1620,560,150)): d=np.hypot(x-cx,y-cy)+34*ns(seed+3); P*=(1-.22*np.exp(-((d-rr)/9)**2)-.07*(d<rr))[...,None]
    e=np.minimum(np.minimum(x,PW-x),np.minimum(y,PH-y))/PW; P*=(1-.55*np.exp(-e/.018))[...,None]; m=Image.new('L',(PW,PH)); d=ImageDraw.Draw(m); hg=sum(int(s*1.2) for _,s,_ in lines or []); v0=int(PH*.46-hg/2); filler(d,r,230,300,PW-230,v0-90,52,76,False); filler(d,r,230,v0+hg+110,PW-230,PH-320,52,76,False); t=np.asarray(m.filter(ImageFilter.GaussianBlur(4)),np.float32)/255*.60
    if lines:
        q=Image.new('L',(PW,PH)); d=ImageDraw.Draw(q); y=v0
        for s,sz,fn in lines: f=font(sz,f=fn); d.text((PW/2-d.textlength(s,font=f)/2,y),s,font=f,fill=255); y+=int(sz*1.2)
        g=np.asarray(q,np.float32)/255; t=np.maximum(t,g*.95); emi=np.stack([g,np.tile(np.clip((np.arange(PW)-230)/(PW-460),0,1).astype(np.float32),(PH,1)),cv2.GaussianBlur(cv2.dilate(g,np.ones((13,13))),(0,0),16)],-1); save(name+'_e',emi,96)
    t=(t*(.7+.35*ns(seed+5)))[...,None]; save(name,P*(1-t)+hx('#2b190d')*t)
J={'base_L':lambda:page('base_L',1,'L'),'base_R':lambda:page('base_R',2),'v8':lambda:page('v8',3,'R',[('Levítico',330,'EBG'),('16:8',400,'EBG')]),'v21':lambda:page('v21',4,'R',[('Levítico',330,'EBG'),('16:21',400,'EBG')]),'v22':lambda:page('v22',5,'R',[('Levítico',330,'EBG'),('16:22',400,'EBG')]),'lev':lambda:page('lev',6,'R',[('LEVÍTICO',300,'Cinzel'),('16',560,'Cinzel')],head=''),'canto':edge,'parch':lambda:parch('parch',9),'chivo':lambda:parch('chivo',11,[('chivo',430,'EBG'),('expiatorio',400,'EBG')])}
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as E
    with E(4) as e: [f.result() for f in [e.submit(_run,k) for k in J]] if 0 else None
    for k in(sys.argv[2:] or J): J[k]()
