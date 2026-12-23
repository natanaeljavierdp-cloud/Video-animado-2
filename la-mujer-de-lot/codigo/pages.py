# Paginas de la Biblia y pergamino
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from prep import *
FR=R+'/fonts/';PW,PH=2048,2896
def font(sz,w=500,f='EBGaramond'):
    x=ImageFont.truetype(f'{FR}{f}%5Bwght%5D.ttf',sz);x.set_variation_by_axes([w]);return x
def paper(w,h,seed=0,a='#d9c79c',b='#f7f0da'):
    p1=nrm(lum(T('Paper001')));p3=nrm(lum(T('Paper003')));l=np.tile(p3*.35+p1*.25+n1*.4,(2,1))[seed*97:seed*97+h,:w];l=cv2.resize(l,(w,h)) if l.shape!=(h,w) else l
    P=ramp(l,a,b);y,x=np.mgrid[0:h,0:w].astype(np.float32);e=np.minimum(np.minimum(x,w-x)/w,np.minimum(y,h-y)/w);e=e+.03*(np.tile(n2,(2,1))[:h,:w]-.5);return P*(1-.34*np.exp(-np.maximum(e,0)/.022))[...,None]
WL="lorem ipsum dolor sit amet consectetur adipiscing elit sed eiusmod tempor incididunt labore magna aliqua enim minim veniam quis nostrud exercitation ullamco laboris nisi aliquip".split()
def filler(d,r,x0,y0,x1,y1,sz=34,lh=43,num=True):
    f=font(sz);fb=font(int(sz*.62),700);y=y0;v=r.randint(2,9);nl=0
    while y<y1-sz:
        x=x0
        if nl<=0:
            d.text((x,y+2),str(v),font=fb,fill=150);v+=1;x+=30;nl=r.randint(2,6)
        nl-=1
        while True:
            w=''.join(r.permutation(list(WL[r.randint(len(WL))])));tw=d.textlength(w+' ',font=f)
            if x+tw>x1: break
            d.text((x,y),w,font=f,fill=215);x+=tw+r.randint(0,5)
        y+=lh
def page(name,seed,book,chap,verse=None,cite=None,side='R',big=118,vy=.40):
    """verse: lista de lineas [[palabras]]"""
    r=np.random.RandomState(seed);P=paper(PW,PH,seed%8);m=Image.new('L',(PW,PH),0);d=ImageDraw.Draw(m);ml,mr=(210,150) if side=='R' else (150,210);cx=(ml+PW-mr)//2;g=34
    y0,y1=330,PH-230;emi=np.zeros((PH,PW,3),np.float32)
    if verse:
        lh=int(big*1.16);hgt=lh*len(verse)+(int(big*.95) if cite else 0)+110;v0=int(PH*vy-hgt/2);v1=v0+hgt
        for a,b in((y0,v0),(v1,y1)): filler(d,r,ml,a,cx-g,b);filler(d,r,cx+g,a,PW-mr,b)
    else: filler(d,r,ml,y0,cx-g,y1);filler(d,r,cx+g,y0,PW-mr,y1)
    t=np.asarray(m.filter(ImageFilter.GaussianBlur(2.6)),np.float32)/255*.80            # texto de relleno ilegible
    m2=Image.new('L',(PW,PH),0);d=ImageDraw.Draw(m2)
    if book:
        f=font(92,700);d.text((cx-d.textlength(book,font=f)/2,150),book,font=f,fill=235);d.line((ml,290,PW-mr,290),fill=170,width=3)
        if chap: f=font(60,600);d.text((PW-mr-d.textlength(chap,font=f) if side=='R' else ml,172),chap,font=f,fill=220)
    d.line((cx,v1 if verse else y0,cx,y1),fill=110,width=2)
    if verse:
        d.line((cx,y0,cx,v0),fill=110,width=2);f=font(big,700);n=sum(map(len,verse));k=0;y=v0+45
        for l in verse:
            w=d.textlength(' '.join(l),font=f);x=cx-w/2
            for q in l:
                gm=Image.new('L',(PW,PH),0);ImageDraw.Draw(gm).text((x,y),q,font=f,fill=255);qq=d.textlength(q+' ',font=f);d.text((x,y),q,font=f,fill=245)
                a=np.asarray(gm,np.float32)/255;emi[...,0]=np.maximum(emi[...,0],a);xa,xb=int(x-12),int(x+qq-8);emi[y-10:y+lh+6,xa:xb,1]=(k+.5)/(n+1);x+=qq;k+=1
            y+=lh
        if cite:
            f=font(int(big*.62),700);w=d.textlength(cite,font=f);x=cx-w/2;y+=18;d.text((x,y),cite,font=f,fill=235);gm=Image.new('L',(PW,PH),0);ImageDraw.Draw(gm).text((x,y),cite,font=f,fill=255);emi[...,0]=np.maximum(emi[...,0],np.asarray(gm,np.float32)/255);emi[y-8:y+big,int(x-20):int(x+w+20),1]=(n+.5)/(n+1)
        emi[...,2]=cv2.GaussianBlur(cv2.dilate(emi[...,0],np.ones((9,9))),(0,0),5)
        cv2.imwrite(f'{R}/t/{name}_e.png',(np.clip(emi,0,1)*255).astype('u1')[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
    t=np.maximum(t,np.asarray(m2,np.float32)/255);ink=hx('#241a14');t=(t*(.80+.2*np.tile(n3,(2,1))[:PH,:PW]))[...,None];save(name,P*(1-t)+ink*t)
def edge():
    r=np.random.RandomState(1);l=cv2.resize(r.rand(300,64).astype(np.float32),(1024,1024),interpolation=cv2.INTER_LINEAR);l=cv2.GaussianBlur(l,(9,1),0);save('pedge',ramp(np.clip(l*.8+n3[::2,::2]*.4-.1,0,1),'#4f3512','#e2b765'))
def parch():
    w,h=2048,2896;P=paper(w,h,2,'#9c7a48','#dcc08c');n=lambda a:np.tile(a,(2,1))[:h,:w]
    st=np.clip((n(n1)-.6)*6,0,1)*.28+np.clip((n(n2)-.66)*8,0,1)*.25;P=P*(1-st[...,None]*np.float32([.6,.8,1]))
    r=np.random.RandomState(4);fb=np.zeros((h,w),np.float32)
    for k in range(5200):
        x,y=r.rand()*w,r.rand()*h;a=r.randn()*.5+(np.pi/2 if r.rand()<.3 else 0);L=r.uniform(12,70);cv2.line(fb,(int(x),int(y)),(int(x+L*np.cos(a)),int(y+L*np.sin(a))),float(r.uniform(-.13,.16)),1,cv2.LINE_AA)
    P=P*(1+fb[...,None]);c=n(n3);c=c-cv2.GaussianBlur(c,(0,0),6);P*=1+1.1*c[...,None]
    for cx,cy,rr in((520,2200,190),(1560,640,150)):
        y,x=np.mgrid[0:h,0:w];d=np.sqrt((x-cx)**2+(y-cy)**2)+30*n(n2);P*=(1-.20*np.exp(-((d-rr)/9)**2)-.06*(d<rr))[...,None]
    m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m);filler(d,r,240,300,w-240,900,50,74,False);filler(d,r,240,2020,w-240,2620,50,74,False);t=np.asarray(m.filter(ImageFilter.GaussianBlur(3.4)),np.float32)/255*.62
    m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m);f=font(150,600);s='La mujer de Lot';d.text((w/2-d.textlength(s,font=f)/2,1010),s,font=f,fill=235);f=font(120,500);d.text((270,1400),'Nombre:',font=f,fill=225)
    for i in range(0,1000): d.ellipse((730+i,1525+3*np.sin(i/60)-3,734+i,1528+3*np.sin(i/60)+3),fill=150)
    t=np.maximum(t,np.asarray(m.filter(ImageFilter.GaussianBlur(1)),np.float32)/255);t=(t*(.65+.4*n(n3)))[...,None];save('parch',P*(1-t)+hx('#2b190d')*t)
if __name__=='__main__':
    for n,sd,k in(('pgA_L','L',1),('pgA_R','R',2)):
        page(n,k,'GÉNESIS','',side=sd);g=cv2.imread(f'{R}/t/{n}.png',0).astype(np.float32)/255;t=np.clip((cv2.GaussianBlur(g,(0,0),40)-g-.05)*4,0,1);y,x=np.mgrid[0:PH,0:PW].astype(np.float32);d=np.sqrt(((x-(0 if sd=='R' else PW))/PW)**2+((y-PH*.55)/PH)**2*1.6)
        cv2.imwrite(f'{R}/t/{n}_e.png',(np.stack([cv2.dilate(t,np.ones((7,7)))*.6,np.clip(d,0,1),t],-1)*255).astype('u1'),[cv2.IMWRITE_PNG_COMPRESSION,1])
    page('pg19_R',3,'GÉNESIS','19',[['«se','volvió'],['estatua','de','sal»']],'Génesis 19:26',big=196)
    page('pgL17_R',4,'LUCAS','17',[['«Acordaos'],['de','la','mujer'],['de','Lot.»']],'Lucas 17:32',big=206)
    page('pgL_L',5,'LUCAS','',side='L')
    for i,b in enumerate(['ÉXODO','RUT','SALMOS','ISAÍAS','MALAQUÍAS','MATEO','MARCOS']): page(f'pf{i}',10+i,b,'')
    page('pfx',30,'','');edge();parch()
