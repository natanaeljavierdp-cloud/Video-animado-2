# Genera texturas derivadas (banderas recortadas, hojas con alfa, mazorcas, semillas, vasija...)
import numpy as np, cv2
from scipy import ndimage as ndi
import sys
rng=np.random.default_rng(3)
U='/root/.claude/uploads/db3c5226-9e2e-5199-b35a-9173c77cab20/'
def rd(n,s='Color'): return cv2.imread(f'tex/{n}/{n}_1K-JPG_{s}.jpg')
def sv(n,a): cv2.imwrite(f'gen/{n}.png',np.clip(a,0,255).astype(np.uint8))
def fbm(h,w,b=4,o=5,seed=0,wrap=True):
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); a=1;t=0
    for i in range(o):
        n=b*2**i; g=r.random((n,n)).astype(np.float32); g=np.pad(g,2,mode='wrap')
        k=cv2.resize(g,(int(w*(n+4)/n),int(h*(n+4)/n)),interpolation=cv2.INTER_CUBIC)
        oy,ox=int(h*2/n),int(w*2/n); out+=a*k[oy:oy+h,ox:ox+w]; t+=a; a*=.5
    return out/t
def bgr(h): h=h.lstrip('#'); return np.array([int(h[4:6],16),int(h[2:4],16),int(h[0:2],16)],np.float32)
def mix(a,b,t): return a+(b-a)*t[...,None]
# banderas
ec=cv2.imread(U+'968609cd-image.jpg')[8:-2]; do=cv2.imread(U+'9dc162ae-image.jpg'); ve=cv2.imread(U+'4da2d66b-image.jpg')[872:1588]
for n,f in (('ec',ec),('do',do),('ve',ve)): sv('flag_'+n,cv2.resize(f,(1536,1024),interpolation=cv2.INTER_AREA if n!='ve' else cv2.INTER_LANCZOS4))
# hojas individuales con alfa
def leaves(name,out,maxn,hor):
    c=rd(name).astype(np.float32); o=rd(name,'Opacity')[...,0]; lab,n=ndi.label(o>128); k=0
    for sl in ndi.find_objects(lab):
        if (sl[0].stop-sl[0].start)*(sl[1].stop-sl[1].start)<15000 or k>=maxn: continue
        y,x=[slice(max(0,s.start-4),s.stop+4) for s in sl]; a=np.dstack([c[y,x],o[y,x]])
        if hor: a=np.rot90(a,1) if hor==1 else np.rot90(a,-1)
        a=cv2.resize(a.astype(np.float32),(256,512),interpolation=cv2.INTER_CUBIC); yield a; k+=1
L=list(leaves('LeafSet023','l',4,1))+list(leaves('LeafSet024','l',4,0))
def tint(a,col,amt=.6,gain=1.):
    l=a[...,:3].mean(2,keepdims=True)/max(1,a[...,:3][a[...,3]>200].mean()); r=a.copy(); r[...,:3]=(a[...,:3]*(1-amt)+l*bgr(col)*amt)*gain; return r
def atlas(name,cols,amt):
    A=np.zeros((1024,1024,4),np.float32)
    for i in range(8): A[(i//4)*512:(i//4+1)*512,(i%4)*256:(i%4+1)*256]=tint(L[i%len(L)],cols[i%len(cols)],amt)
    A[...,:3]=np.where(A[...,3:]>40,A[...,:3],bgr(cols[0])); sv(name,A)
print('hojas',len(L))
atlas('leaf_green',['#2f6b22','#3b7d28','#28591f','#4c8f2c'],.75)
atlas('leaf_dark',['#1d4a22','#255a26','#17401f','#2f6a2a'],.85)
atlas('leaf_cacao',['#3f7f2a','#2f6d25','#5b8f2f','#8a6a30'],.75)
atlas('leaf_dry',['#7a5128','#94622d','#5f3d20','#a87a3b'],.9)
# plátano (hoja ancha con nervios)
h,w=1024,512; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); d=np.abs(xx/w-.5)*2
v=.5+.5*np.sin((yy+d*150)*.32+fbm(h,w,6,3,1)*5); base=mix(np.broadcast_to(bgr('#3f8a2b'),(h,w,3)),bgr('#74b03e'),np.clip(v*.35+fbm(h,w,4,4,2)*.5,0,1)); base=mix(base,bgr('#c6cf7a'),np.exp(-(d/.035)**2)); sv('banana',base)
sv('banana_dry',mix(base*.75,bgr('#6b4a22'),np.clip(fbm(h,w,3,5,9)*1.6-.35,0,1)))
sv('palm',mix(np.broadcast_to(bgr('#2f6d28'),(256,256,3)),bgr('#6fa03a'),fbm(256,256,4,4,5)))
# mazorcas: u=vuelta (10 surcos), v=largo
def pod(name,a,b,c,seed):
    h=w=1024; yy,xx=np.mgrid[0:h,0:w].astype(np.float32)/1024
    n=fbm(h,w,6,6,seed); n2=fbm(h,w,24,4,seed+1); ridge=.5+.5*np.cos(xx*2*np.pi*10)
    t=np.clip(n*1.5-.35+.15*ridge,0,1); im=mix(np.broadcast_to(bgr(a),(h,w,3)),bgr(b),t); im=mix(im,bgr(c),np.clip((1-ridge)**4*.55+np.clip(n2-.62,0,1)*1.3,0,.8))
    im=mix(im,bgr('#6a4318'),np.clip((fbm(h,w,30,5,seed+3)-.6)*2.6,0,.45)); im=mix(im,bgr('#6b6a2a'),np.clip(1-yy/.08,0,1)*.6+np.clip((yy-.95)/.05,0,1)*.6)
    im*=(.86+.28*fbm(h,w,64,3,seed+4))[...,None]; sv(name,im)
pod('pod_yellow','#f2b51c','#ffd23c','#b9731a',11); pod('pod_orange','#e8831a','#f7ac2a','#9c3a12',21); pod('pod_red','#b4281a','#dd5a22','#6d1512',31); pod('pod_green','#a8b13a','#d9c93e','#55702a',41)
def flat(name,a,b,seed,base=6,s=512,o=6): sv(name,mix(np.broadcast_to(bgr(a),(s,s,3)),bgr(b),np.clip(fbm(s,s,base,o,seed)*1.8-.4,0,1)))
flat('husk_in','#efdba8','#d9b46f',1); flat('pulp','#fff4de','#ecdcbc',2,5); flat('pulpf','#fff3e0','#d9a9a4',22,4); flat('bean_raw','#7c4a5a','#a56f6c',3); flat('bean_ferm','#7a4526','#9a5b30',4,10); flat('bean_dry','#6a3a1e','#97602f',5,10); flat('bean_roast','#2e170d','#54301a',6,10)
flat('placenta','#f3e4c0','#d2b178',7); flat('choco','#3a1a0b','#4a2411',8,3); flat('petal','#fffdf6','#f3dfe0',9,3); flat('copper','#b8683a','#d98d55',10,8); flat('iron','#3d3f44','#5a5a5c',11,8); flat('brass','#c79a3a','#e8c668',12,8); flat('steel','#8b9198','#b7bcc2',13,8); flat('ember','#ff7a18','#ffd060',14,8); flat('pole','#4a3a2c','#6b5640',15,8); flat('white','#f4efe4','#e2dccd',16,8); flat('dark','#0c0a0a','#1c1512',17,8)
flat('sand','#e2c894','#c9a86c',18,20); flat('soilcacao','#26130a','#4a2814',19,20)
# vasija: arcilla con bandas de diseño propio
c=cv2.resize(rd('Clay005').astype(np.float32),(1024,1024))*.95; yy,xx=np.mgrid[0:1024,0:1024].astype(np.float32)/1024
wear=np.clip(fbm(1024,1024,8,6,77)*2.6-.75,0,1)
def band(y0,y1): return ((yy>y0)&(yy<y1)).astype(np.float32)
tri=np.abs((xx*14)%1-.5)*2
m=band(.30,.312)+band(.47,.482)+band(.32,.46)*((tri>(yy-.32)/.14)&(((xx*14)%1-.5)**2*4>.0)&((yy-.32)/.14>tri*.45)).astype(np.float32)
c=mix(c,bgr('#4d2115'),np.clip(m,0,1)*wear*.9)
dots=(((xx*28)%1-.5)**2+(((yy-.55)*28)%1-.5)**2<.07).astype(np.float32)*band(.55,.586); wav=(np.abs(yy-.65-.018*np.sin(xx*2*np.pi*18))<.006).astype(np.float32); c=mix(c,bgr('#ecd9b0'),np.clip(dots+wav,0,1)*wear*.85)
c=mix(c,bgr('#3a2a1c'),np.clip(fbm(1024,1024,5,6,78)*2.4-1.15,0,.75)); c*=(.8+.4*fbm(1024,1024,40,4,79))[...,None]; sv('vessel',c)
# teja
yy,xx=np.mgrid[0:1024,0:1024].astype(np.float32)/1024; t=(.55+.45*np.sin(xx*2*np.pi*16)); r=(yy*10)%1; im=mix(np.broadcast_to(bgr('#8e3d20'),(1024,1024,3)),bgr('#d0713f'),t*.8*fbm(1024,1024,24,3,5)*1.5); im*=(np.clip(.45+r*3,0,1))[...,None]; sv('teja',im)
p=rd('Plaster001').astype(np.float32); g=p.mean(2,keepdims=True)/p.mean()
for n,col in dict(pl_white='#f2ede2',pl_blue='#6fb0cf',pl_yellow='#efc65b',pl_pink='#e59a86',pl_green='#8dc0a0',pl_sky='#3f7fae').items():
    st=np.clip(1-yy/1.,0,1); a=g*bgr(col); a=mix(a,bgr('#8b7a60'),np.clip(fbm(1024,1024,5,6,len(n))*2.2-1.05,0,.6)*.7); sv(n,a)
def tone(src,out,col,amt,gain=1):
    a=rd(src).astype(np.float32); l=a.mean(2,keepdims=True)/a.mean(); sv(out,(a*(1-amt)+l*bgr(col)*amt)*gain)
tone('Planks037A','planks','#8a5a34',.55,1.15); tone('Wood099','wood','#8f5f38',.6); tone('Wood094','wood_lt','#b98a58',.5); tone('Bark014','bark','#5c4632',.5); tone('Bark012','bark2','#7d6a4c',.4)
tone('Moss002','moss','#2f5a24',.5); tone('Grass004','grass','#4a7a2c',.4); tone('Ground103','soil','#5b412b',.45); tone('Ground037','ground','#5c5a30',.35,.8); tone('Rock063','mount','#2f5c2a',.6,.9); tone('Concrete034','cement','#b9ab94',.6); tone('PavingStones138','paving','#a4937a',.4); tone('Rock030','rock','#6d675c',.5,1.3); tone('Clay007','clay','#b07048',.4)
# lecho de semillas tileable: puntos ovalados
im=np.zeros((1024,1024,3),np.float32); im[:]=bgr('#2b150a'); r=np.random.default_rng(5)
for i in range(5200):
    x,y=r.random(2)*1024; an=r.random()*180; col=bgr('#6a3a1e')*(1-(q:=r.random()))+bgr('#a5683a')*q
    for dx in(-1024,0,1024):
        for dy in(-1024,0,1024):
            if -30<x+dx<1054 and -30<y+dy<1054:
                ce=(int(x+dx),int(y+dy)); cv2.ellipse(im,ce,(15,9),an,0,360,(col*.55).tolist(),-1,cv2.LINE_AA); cv2.ellipse(im,(ce[0]-1,ce[1]-1),(13,7),an,0,360,col.tolist(),-1,cv2.LINE_AA)
sv('beanbed',im)
# lámina perforada
a=np.zeros((512,512,4),np.float32); a[...,:3]=cv2.resize(cv2.imread('gen/steel.png').astype(np.float32),(512,512)); yy,xx=np.mgrid[0:512,0:512]; a[...,3]=np.where((((xx/64)%1-.5)**2+((yy/64)%1-.5)**2)<.085,0,255); sv('perf',a)

# yute y agua
pi2=2*np.pi
yy,xx=np.mgrid[0:512,0:512].astype(np.float32); w=(np.sin(xx*pi_/4)*np.sin(yy*pi_/4)*.5+.5) if False else (.5+.25*np.sin(xx*pi2/9.14)+.25*np.sin(yy*pi2/9.14)); sv('jute',mix(np.broadcast_to(bgr('#6e4f2a'),(512,512,3)),bgr('#e0bd85'),np.clip(w*.8+fbm(512,512,6,4,3)*.4-.1,0,1)))
n=fbm(1024,1024,5,6,61); n2=fbm(1024,1024,16,5,62); w=mix(np.broadcast_to(bgr('#065f78'),(1024,1024,3)),bgr('#16a3a6'),np.clip(n*2-.5,0,1)); r=np.abs(n2-.5); sv('water',mix(w,bgr('#c8f4ee'),np.clip(1-r/.012,0,1)*np.clip(n*3-1.4,0,1)*.55))
f=np.zeros((512,512,4),np.float32); f[...,:3]=250; q=np.abs(fbm(512,512,9,5,63)-.5); f[...,3]=np.where((q<.045+.08*(1-np.abs(yy/256-1))**2)&(np.abs(yy/256-1)<.55+.6*(fbm(512,512,4,3,64)-.5)),255,0); sv('foam',f)
sv('bread',mix(np.broadcast_to(bgr('#5e2f18'),(512,512,3)),bgr('#7a4426'),fbm(512,512,8,5,3)))
