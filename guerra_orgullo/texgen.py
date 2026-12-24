"""texturas procedurales + CC0 tintadas"""
import numpy as np, cv2, os
from geo import defmat, hexc
G='/tmp/w/gen/'; C='/tmp/w/tex/'; os.makedirs(G,exist_ok=True)
def noise(n=512,s=8,seed=0,oct=4):
    rg=np.random.RandomState(seed); o=np.zeros((n,n))
    for k in range(oct):
        r=int(n/(s*2**k)) if False else max(2,int(s*2**k)); a=rg.rand(r,r); a=np.pad(a,((0,1),(0,1)),mode='wrap')
        g=cv2.resize(a.astype(np.float32),(n+n//r,n+n//r),interpolation=cv2.INTER_CUBIC)[:n,:n]; o+=g/2**k
    o-=o.min(); return o/o.max()
def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return hexc(a)*(1-t)+hexc(b)*t if isinstance(a,str) else a*(1-t)+(hexc(b) if isinstance(b,str) else b)*t
def put(n,im,rough=.6): cv2.imwrite(G+n+'.png',(np.clip(im,0,1)*255)[...,::-1].astype(np.uint8)); defmat(n,None,G+n+'.png',rough)
def cc0(n,a,tint='#ffffff',gain=1.0,rough=.6,size=1024):
    im=cv2.imread(f'{C}{a}/{a}_1K-JPG_Color.jpg')[...,::-1].astype(float)/255; put(n,cv2.resize(im,(size,size))*hexc(tint)*gain,rough)
def make():
    cc0('marble','Marble021','#f1ece2',.98,.25); cc0('marbleD','Marble012','#a9b4d6',.9,.3); cc0('stone','Rock030','#c4cbe6',1.9,.8)
    cc0('floor','PavingStones128','#e8e2da',1.15,.5); cc0('sand','Ground054','#ffe9c4',1.2,.9); cc0('wood','Wood066','#ffffff',1.25,.45); cc0('woodL','Wood066','#ffd9a0',2.3,.4)
    cc0('woodD','Planks037A','#ffffff',1.0,.6); cc0('wicker','Wicker007A','#ffffff',1.1,.7); cc0('woodR','Wood066','#ff7a4a',1.5,.3); cc0('linen','Fabric061','#ffffff',1.35,.8)
    n1,n2,n3=noise(512,5,1),noise(512,24,2),noise(512,60,3)
    put('mangu',mix('#d9c878','#f0e6a8',n1*.5+n2*.6)*(.93+.1*n3[...,None]),.5)
    put('mofongo',mix(mix('#c08a35','#e6bd62',n2),'#8a5520',(n3>.74)*.8),.6)
    put('cebolla',mix('#a01c62','#e88cc0',n1*.4+.6*np.abs(np.sin(np.linspace(0,25,512)))[:,None]),.25)
    sp=noise(512,70,5); put('salami',mix(mix('#9c2f22','#c0482f',n2),'#f0cdb0',np.clip((sp-.66)*9,0,1)),.35); put('salamib',mix('#5a1c12','#8a3020',n2),.4)
    put('queso',mix(mix('#e8a02c','#ffd878',n1),'#b8661a',np.clip((n2-.55)*3,0,1)*.8),.4); put('quesoL',mix('#f7e8b4','#fff6d8',n1),.5)
    put('clara',mix('#fffdf6','#ece6d6',n1*.6),.2); defmat('yema','#ffab10',rough=.1); defmat('claraB','#c98a3a',rough=.4)
    put('masa',mix(mix('#e2ac58','#f3cf88',n1),'#a96822',np.clip((n2-.6)*3.5,0,1)*.7),.5)
    put('tortilla',mix(mix('#f0d9a0','#fbeec8',n1),'#a87838',np.clip((sp-.72)*7,0,1)*.75),.7); put('maiz',mix(mix('#e8b23c','#f7d06a',n1),'#9a6018',np.clip((sp-.7)*7,0,1)*.7),.6)
    put('pupusa',mix(mix('#ecd296','#f8e7b8',n1),'#6a3c14',np.clip((n2-.56)*4,0,1)*.85),.6)
    put('carne',mix(mix('#6a2c18','#9a4a28',n2),'#33130a',np.clip((np.sin(np.linspace(0,60,512))[:,None]*.5+.5)**6*1.1,0,1)*np.ones((512,512))),.35)
    put('ropav',mix(mix('#8a3a1c','#b85a2a',n2),'#d8842f',n3*.5),.4); put('pescado',mix('#f6efe6','#fffaf4',n2),.3); put('camote',mix('#e0701c','#f08c30',n1),.4)
    put('salsa',mix('#4a1c0c','#7a3214',n1),.15); put('frijol',mix('#4a1f18','#6a3024',n2),.4); put('lechuga',mix('#3f8a2c','#86c050',n1),.5); put('arroz',mix('#e8e2d2','#ffffff',n3),.6)
    put('cuero',mix('#e6cfa0','#f7e8c8',n1),.6); put('brasa',mix('#3a0d04','#ff7a18',np.clip((n2-.35)*2,0,1)),.9)
    put('concha',mix(mix('#e8b080','#fbe4c4',n1),'#a8623a',np.clip((n2-.55)*2.5,0,1)),.3)
    put('oro',mix('#d99a1c','#ffe08a',n1*.5+n2*.3),.15); defmat('acero','#8a8f98',rough=.2); defmat('plata','#dfe4ee',rough=.15); defmat('negro','#15131a',rough=.4)
    # sombrero vueltiao: v = radio (0 centro..1 borde), u alrededor
    H=np.ones((512,2048,3))*hexc('#efe0b8'); v=np.linspace(0,1,512)[:,None]; u=np.linspace(0,1,2048)[None]
    dk=hexc('#1d120c')
    for a,b,k,kind in [(.04,.075,0,0),(.10,.17,48,1),(.19,.215,0,0),(.24,.33,40,2),(.35,.37,0,0),(.40,.49,56,1),(.51,.535,0,0),(.56,.66,44,2),(.68,.70,0,0),(.73,.82,64,1),(.84,.865,0,0),(.90,1.0,0,0)]:
        t=(v-a)/(b-a); m=(t>=0)&(t<=1)
        if kind==0: mm=m*np.ones_like(u)
        elif kind==1: mm=m&(np.abs(((u*k)%1)-.5)*2<1-np.abs(t-.5)*1.7)
        else: mm=m&((((u*k)+t*1.0)%1)<.5)
        H=np.where(mm[...,None]>0,dk,H)
    put('vueltiao',H[::-1]*(.93+.1*cv2.resize(noise(512,90,8).astype(np.float32),(2048,512))[...,None]),.7)
    # tejido maya / franjas
    def stripes(n,cols,seed,zig=True,W=512):
        rg=np.random.RandomState(seed); im=np.zeros((W,W,3)); y=0; x=np.arange(W)
        while y<W:
            h=rg.choice([10,16,26,40]); c=hexc(cols[rg.randint(len(cols))]); d=hexc(cols[rg.randint(len(cols))]); im[y:y+h]=c
            if zig and h>=16:
                p=rg.choice([16,32]); z=(np.abs((x%p)-p/2)/(p/2)*(h-6)).astype(int)
                for w in range(4): im[np.clip(y+z+w,0,min(y+h,W)-1),x]=d
            if h==40:
                for cx in range(16,W,32):
                    yy,xx=np.mgrid[y:min(y+h,W),0:W]; m=np.abs(yy-y-20)+np.abs(xx-cx)<11; im[y:min(y+h,W)][m]=hexc(cols[(cx//32)%len(cols)])
            y+=h
        put(n,im*(.92+.12*(np.indices((W,W)).sum(0)%4<2))[...,None],.8)
    stripes('maya',['#b01830','#1f3f9a','#f2b21c','#1d8a4c','#7a2a8c','#e8672a','#141428'],4); stripes('mayaA',['#1a2f6e','#203c88','#d42a4a','#f4c430','#28a0a8','#16204c'],9)
    stripes('chamanto',['#7a1420','#1c1c24','#d8b048','#7a1420','#5a0e18','#f0e8d8'],3,False); stripes('nica',['#1c50b0','#ffffff','#e02a3c','#f6c21c','#1ea05a'],12)
    # bordado floral
    def floral(n,bg,cols,k=26,seed=0,W=512,r=26):
        im=np.ones((W,W,3))*hexc(bg); rg=np.random.RandomState(seed); im=im.astype(np.float32).copy(order='C')
        for i in range(k):
            x,y=rg.randint(0,W,2); c=tuple(float(q) for q in hexc(cols[i%len(cols)])); q=rg.uniform(.6,1.1)*r
            for ox in (-W,0,W):
                for oy in (-W,0,W):
                    X,Y=x+ox,y+oy
                    for a in range(2): cv2.ellipse(im,(int(X+q*1.5*(1 if a else -1)),int(Y+q*.8)),(int(q*.9),int(q*.35)),30*(1 if a else -1),0,360,tuple(float(z) for z in hexc('#2c8a3c')),-1,cv2.LINE_AA)
                    for a in range(6): cv2.circle(im,(int(X+q*.7*np.cos(a*1.047)),int(Y+q*.7*np.sin(a*1.047))),int(q*.48),c,-1,cv2.LINE_AA)
                    cv2.circle(im,(X,Y),int(q*.36),tuple(float(z) for z in hexc('#ffd24a')),-1,cv2.LINE_AA)
        put(n,im,.7)
    floral('floralB','#ffffff',['#d81f3c','#f0567a','#c01040'],22,1); floral('pollera','#ffffff',['#1746a8','#2f6ad0','#1746a8'],34,2,r=20); floral('polleraR','#ffffff',['#c8102e','#e84a5a'],34,2,r=20)
    floral('floralR','#c8102e',['#ffffff','#ffd24a','#ff9ab0'],24,3,r=20); floral('floralA','#1246a0',['#ffffff','#ffd24a','#ff5a6a'],24,4,r=20); floral('floralY','#f6c21c',['#d81f3c','#ffffff','#1746a8'],24,5,r=20); floral('floralN','#16141c',['#e02a3c','#ffd24a','#f07aa0'],26,6,r=20)
    # lunares y cuadros
    W=512; yy,xx=np.mgrid[:W,:W]; ck=((yy//32)%2)+((xx//32)%2); put('madras',mix('#ffffff','#e02a3c',ck/2),.8); ck2=((yy//24)%2)+((xx//24)%2); put('garif',np.where((((xx//32)+(yy//64))%3==0)[...,None],hexc('#f6c21c'),np.where((((xx//32)+(yy//64))%3==1)[...,None],hexc('#15151a'),hexc('#f7f4ea'))),.8)
    # rueda de carreta tica
    N=1024; yy,xx=np.mgrid[:N,:N]; X=(xx-N/2)/(N/2);Y=(yy-N/2)/(N/2); r=np.hypot(X,Y);a=np.arctan2(Y,X); im=np.ones((N,N,3))*hexc('#e2571c')
    def L(m,c): im[m]=hexc(c)
    k16=(a/(2*np.pi)*16)%1; tri=1-np.abs(k16-.5)*2
    L((r>.9),'#c8102e'); L((r>.84)&(r<=.9),'#ffd24a'); L((r<.84)&(r>.42+.38*(1-tri)),'#1c50b0'); L((r<.80)&(r>.50+.38*(1-tri)),'#ffffff'); L((r<.76)&(r>.56+.38*(1-tri)),'#1ea05a')
    L((r<.5)&(r>.47),'#ffd24a'); k8=(a/(2*np.pi)*8)%1; p=1-np.abs(k8-.5)*2; L(r<.47*(.25+.75*p**.6),'#ffd24a'); L(r<.40*(.2+.8*p**.6),'#c8102e'); L(r<.30*(.2+.8*p**.7),'#ffffff'); L(r<.17,'#1c50b0'); L(r<.12,'#ffd24a'); L((r>.93)&(((a/(2*np.pi)*48)%1)<.5),'#ffffff')
    put('rueda',im,.4)
    im=np.ones((256,1024,3))*hexc('#e2571c'); yy,xx=np.mgrid[:256,:1024]; q=(xx%128)/128; t=1-np.abs(q-.5)*2; w=np.abs(yy/256-.5)*2
    im[w>.86]=hexc('#ffd24a'); im[w<.72*t]=hexc('#1c50b0'); im[w<.52*t]=hexc('#ffffff'); im[w<.34*t]=hexc('#c8102e'); im[w<.16*t]=hexc('#ffd24a'); put('carretaP',im,.4)
    # vestidos con cenefa y charro
    im=np.ones((512,512,3))*hexc('#101016'); 
    for k in range(4):
        cx=int((k+.5)*128)
        for y in range(0,512,32): cv2.circle(im,(cx,y+16),9,tuple(hexc('#e8e4d8')),2,cv2.LINE_AA); cv2.circle(im,(cx,y+16),4,tuple(hexc('#ffd76a')),-1,cv2.LINE_AA)
    put('charro',im,.5)
    # nubes y cielo no necesitan textura; tela bandera se carga aparte
