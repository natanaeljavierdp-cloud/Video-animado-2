# Texturas finales a partir de materiales CC0 de ambientCG
import cv2,numpy as np,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from comp import tnoise
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));N=2048
def T(n,m='Color'):
    f=f'{R}/tex/{n}/{n}_2K-JPG_{m}.jpg'
    if not os.path.exists(f): return None
    return cv2.resize(cv2.imread(f)[...,::-1].astype(np.float32)/255,(N,N))
def lum(a): return a@np.float32([.3,.59,.11])
def nrm(l,lo=2,hi=98): a,b=np.percentile(l[::4,::4],[lo,hi]);return np.clip((l-a)/(b-a),0,1)
def hx(h): h=h.lstrip('#');return np.float32([int(h[i:i+2],16)/255 for i in(0,2,4)])
def ramp(l,a,b): return hx(a)+(hx(b)-hx(a))*l[...,None]
def cav(n,amt=.5,sg=6):
    d=T(n,'Displacement')
    if d is None: return 1
    d=lum(d);c=d-cv2.GaussianBlur(d,(0,0),sg);return np.clip(1+amt*c/(c.std()*2.5+1e-6),.35,1.5)[...,None]
def save(n,a): cv2.imwrite(f'{R}/t/{n}.png',(np.clip(a,0,1)*255).astype('u1')[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
n1,n2,n3=tnoise(N,7,1),tnoise(N,7,2),tnoise(N,9,4,.7)
if __name__=='__main__':
    # adobe con parches de ladrillo
    pl=nrm(lum(T('Plaster007')))*.6+n3*.4;ad=ramp(pl,'#6f5338','#c6a27a')*cav('Plaster007',.35);br=T('Bricks113A');b=ramp(nrm(lum(br)),'#4f3b2a','#b08c66')*cav('Bricks113A',.5)
    m=np.clip((n1-.62)*14,0,1)[...,None];ad=ad*(1-m)+b*.85*m;ed=np.exp(-((n1-.62)/.012)**2)[...,None];ad*=1-.45*ed;ad*=.75+.5*n2[...,None]
    save('adobe',ad);save('adobe2',np.clip(ad*np.float32([1.05,.93,.82])*(.8+.4*n3[...,None]),0,1));save('stone',b*(.75+.5*n2[...,None])*np.float32([1,.95,.9]))
    g=ramp(nrm(lum(T('Ground102')))*.55+nrm(lum(T('Ground036')))*.45,'#3e3022','#a88a64')*cav('Ground036',.55,4);save('dirt',g*(.7+.6*n2[...,None]))
    rd=ramp(nrm(lum(T('Ground054')))*.5+nrm(lum(T('Ground036')))*.2+n3*.3,'#7a6144','#c2a47a')*cav('Ground036',.35,5);rd=rd;save('road',rd*(.8+.4*n1[...,None]))
    rk=ramp(nrm(lum(T('Rock030')))*.6+nrm(lum(T('Rock020')))*.4,'#3a2d22','#a88765')*cav('Rock030',.6);save('rock',rk)
    # sal: cristalina, granulada
    s=nrm(lum(T('Snow006')));r=np.random.RandomState(3);p=r.rand(9000,2)*N;v=np.full((N,N),1e9,np.float32);lab=np.zeros((N,N),np.int32)
    mk=np.zeros((N,N),np.uint8);mk[p[:,1].astype(int),p[:,0].astype(int)]=1;d,l=cv2.distanceTransformWithLabels(1-mk,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);fc=r.rand(l.max()+1)[l]
    sal=.74+.16*fc+.10*s;ed=cv2.Laplacian(fc.astype(np.float32),cv2.CV_32F);sal=sal-np.clip(np.abs(ed),0,1)*.10+.10*(n3-.5);save('salt',np.stack([sal*.985,sal*.995,sal*1.0],-1))
    save('wood',np.clip(T('Planks023A')*cav('Planks023A',.6)*1.35*np.float32([1.1,.92,.76]),0,1));le=nrm(lum(T('Leather026')));sc=np.clip((n3-.66)*7,0,1)
    L=ramp(le*.6+n2*.4,'#160d08','#3d2416')*cav('Leather026',.5,3);L=L*(1-sc[...,None]*.6)+hx('#7a5232')*sc[...,None]*.6;save('leather',L)
    f=nrm(lum(T('Fabric030')))*.5+.5;f2=nrm(lum(T('Fabric061')))*.35+.65;v=(.72+.45*n2)[...,None]
    for k,c in dict(c_wrobe='#8a6048',c_wveil='#39506f',c_lot='#6d5238',c_lotv='#8c7350',c_d1='#9a7a46',c_d1v='#6e3f34',c_d2='#5e6a5a',c_d2v='#a08a66',c_ang='#d8b878',c_angv='#e6cc96',c_jes='#cdb995',c_jesm='#6b2f28',c_hair='#2a1a12',c_g1='#7c6a52',c_g2='#4f5a68',c_g3='#87613e',c_cream='#cbb68e').items():
        save(k,(f if k!='c_hair' else f2)[...,None]*hx(c)*v)
    save('skin',ramp(nrm(lum(T('Clay005')))*.3+.55,'#6b4128','#b9825c'));save('dark',np.ones((64,64,3),np.float32)*hx('#0b0806'));save('ember',np.ones((64,64,3),np.float32)*hx('#ffb050'))
    save('wax',ramp(n3*.4+.6,'#b99b66','#e9d6a8'));save('ceram',ramp(nrm(lum(T('Clay005')))*.5+n3*.5,'#5a3320','#a9693f'));save('grass',ramp(n3,'#5a4a28','#a68e56'));save('gold',ramp(n3,'#6b4a18','#d9ae5c'))
