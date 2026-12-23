import numpy as np, math
from scipy.interpolate import PchipInterpolator
FPS=24; DUR=60.0; N=int(DUR*FPS); W,H=1080,1920
FREEZE=[(3.12,.36),(20.92,.34),(33.10,.34),(44.80,.30)]
def tw(t):
    """reloj del mundo: casi se detiene en cada freeze y luego recupera"""
    for a,d in FREEZE:
        if a<=t<a+d: return a+.06*(t-a)
        if a+d<=t<a+d+.6:
            s=(t-a-d)/.6; p0=a+.06*d; return p0+(a+d+.6-p0)*s
    return t
CUTS=[7.1,22.95,46.15,48.6]   # 1,3,4: nubes; 2: tarjeta
SEG=[
 [(0,-92,14,6.6,26,9,-13),(3.1,-92,14,6.4,28,12,3),(4.7,-92,13,6.0,27,13,9),(5.7,-92,10,5.0,27,13,2),(7.1,-92,9,6.5,22,17,-3)],
 [(7.1,-101,24,0,105,74,0),(8.6,-101.5,21.5,3.6,41,36,-10),(12,-101.2,20.5,4.4,36,29,1),(16.1,-100.9,20.5,4.6,33.5,26,9),
  (17.0,-88,31,3,44,38,12),(18.0,-72.8,40.6,4.8,36,30,5),(20.9,-72.5,40.6,5,32.5,25,-5),(22.4,-72.5,40.6,5,31,24,-9),(22.95,-73,40,3,23,22,-9)],
 [(22.95,-103,21,3,46,34,-15),(24.6,-103,20,5.0,34,17,-9),(29.6,-102.8,20,5.6,32,14,8),(30.6,-98,16,3,56,35,6),(32.9,-79,-7,0,168,58,0),(33.5,-79.5,-6,0,160,57,0),
  (34.75,-99.7,21,6.6,30,17,-10),(36.15,-99.6,21,6.6,28,15,2),(36.95,-72.6,4.6,6.6,31,18,4),(37.3,-72.4,3.5,6.6,31,18,5),(38.0,-69.2,-35,6.6,30,16,-6),(39.15,-69,-35,6.6,28.5,15,2),
  (39.75,-54.5,-34.7,7,30,16,6),(40.2,-54.8,-34,7,30,17,6),(41.0,-78.3,8.6,7,29,15,-5),(42.0,-78.6,8.7,7,27,12,0),(42.7,-83,9.9,8.4,25,3,5),(44.75,-83.6,9.9,9.0,21.5,-16,-5),(46.15,-83.6,9.9,9.2,19.5,-18,5)],
 [(46.15,-98,-12,5.6,32,15,-11),(48.6,-97.8,-12,5.6,30.3,11,6)],
 [(48.6,-64,-10,5.2,26,15,15),(52.3,-64,-10,5.2,23.5,12,-7),(53.7,-74.5,8,1,108,37,-3),(55.4,-74.3,9,1,126,42,0),(60,-74.3,9,1,134,44,4)]]
_S=[]
for i,s in enumerate(SEG):
    a=np.array(s,float); _S.append((a[0,0],a[-1,0],PchipInterpolator(a[:,0],a[:,1:],extrapolate=True)))
VF=math.radians(50)
def cam(t,raw=False):
    u=t if raw else tw(t)
    for i,(a,b,f) in enumerate(_S):
        lo=0 if i==0 else CUTS[i-1]; hi=CUTS[i] if i<len(CUTS) else 1e9
        if lo<=t<hi: break
    u=min(max(u,a),b); x,y,z,d,el,yaw=f(u)
    k=min(1,d/40)
    yaw+=.55*math.sin(t*.9+1)+.22*math.sin(t*2.3); el+=.35*math.sin(t*.7+2)+.12*math.sin(t*2.9)
    fov=VF
    if not raw:
        for a0,_ in FREEZE:
            if t>=a0: e=math.exp(-(t-a0)*3.2); fov*=1-.055*e; yaw+=.5*e*math.sin(t*61); el+=.5*e*math.sin(t*53)
    el=math.radians(el);yaw=math.radians(yaw); tg=np.array([x,y,z])
    p=tg+d*np.array([math.sin(yaw)*math.cos(el),-math.cos(yaw)*math.cos(el),math.sin(el)])
    fz=(p-tg)/d; fx=np.cross([0,0,1],fz); fx/=np.linalg.norm(fx); fy=np.cross(fz,fx)
    return p,np.stack([fx,fy,fz],1),fov,d       # columnas = ejes de camara
def fpx(fov): return H/2/math.tan(fov/2)
def place(sx,sy,d,t):
    p,R,f,_=cam(t,True); F=fpx(VF); v=np.array([(sx-W/2)/F,(H/2-sy)/F,-1])*d
    return p+R@v,R
def project(P,c):
    p,R,f,_=c; q=(np.asarray(P,float)-p)@R; F=fpx(f); z=-q[...,2]; zz=np.where(z>.05,z,.05)
    return np.stack([W/2+F*q[...,0]/zz,H/2-F*q[...,1]/zz],-1),z
def sm(a,b,t):
    x=min(1,max(0,(t-a)/(b-a))); return x*x*(3-2*x)
def out(a,b,t):
    x=min(1,max(0,(t-a)/(b-a))); return 1-(1-x)**3
def back(a,b,t):
    x=min(1,max(0,(t-a)/(b-a))); c=1.4; return 1+(c+1)*(x-1)**3+c*(x-1)**2 if x>0 else 0
# geografia (x=lon, y=mercator)
COL={'MX':((-101.6,21.4),536,34.0),'CO':((-74.2,4.6),557,36.55),'CL':((-70.9,-35.3),558,37.1),'UY':((-56.2,-34.5),632,39.3),'PA':((-79.9,8.7),637,39.95),'CR':((-84.3,10.0),853,42.4)}
KH=9.0/853
S8P={'MX':(-103,24),'CR':(-85.3,10.6),'PA':(-77.9,8.4),'CO':(-72.6,0.2),'CL':(-71,-34),'UY':(-56.6,-34)}
ORDER=['MX','CO','CL','UY','PA','CR']
NAME={'MX':'MÉXICO','CO':'COLOMBIA','CL':'CHILE','UY':'URUGUAY','PA':'PANAMÁ','CR':'COSTA RICA'}
SORT0=(-98,-12); SCALE0=(-64,-10); CLK=(-92,14)
ASP={'MX':612/1080,'US':565/1080,'CO':716/1080,'CL':716/1080,'UY':716/1080,'PA':715/1080,'CR':644/1080}
def flags(t):
    """[(cod, base xyz, alto asta, ancho tela, despliegue 0..1)]"""
    o=[]
    if 8.1<=t<22.95: o.append(('MX',(-105.6,25.2,.9),10.5*out(8.1,8.6,t),9.4,sm(8.3,9.5,t)))
    if 22.95<=t<33.75: o.append(('MX',(-105.6,25.2,.9),12.5,7.2,1.))
    if 16.6<=t<22.95: o.append(('US',(-77.04,42.15,.1),10.5*out(16.6,17.1,t),9.6,sm(16.85,18.1,t)))
    if 33.75<=t<46.15:
        for k in ORDER:
            (x,y),v,t0=COL[k]
            if t>t0: o.append((k,(x,y,v*KH*out(t0,t0+.75,t)+.05),3.5*out(t0+.1,t0+.5,t),4.3,sm(t0+.2,t0+.95,t)))
    if 46.15<=t<48.6:
        for i,k in enumerate(ORDER):
            t0=45.95+i*.09; o.append((k,(SORT0[0]+(i-2.5-0)*2.35-.75,SORT0[1],COL[k][1]*KH*(.25+.75*out(t0,t0+.6,t))+.05),2.1,1.85,1.0))
    if t>=52.5:
        for i,k in enumerate(['MX','CR','PA','CO','CL','UY']):
            t0=52.6+i*.1; x,y=S8P[k]; o.append((k,(x,y,.3),9.5*out(t0,t0+.6,t),7.3,sm(t0+.2,t0+1.1,t)))
    return o
def red(t):
    """paises en rojo: {iso:(centro, radio de la onda, intensidad)}"""
    o={}
    if 8.1<=t<46.15: o['MEX']=((-102,24),45*out(8.15,9.6,t),1. if t<33.8 or t<36.6 else .8)
    if 16.5<=t<23: o['USA']=((-77,42),95*sm(16.55,18.6,t),.75)
    if 33.8<=t<46.15:
        for k,i in zip(ORDER[1:],['COL','CHL','URY','PAN','CRI']):
            (x,y),v,t0=COL[k]
            if t>t0-.1: o[i]=((x,y),50*out(t0-.1,t0+1.2,t),1.)
    if t>=52.4:
        for i in ['MEX','COL','CHL','URY','PAN','CRI']: o[i]=((-80,0),130*sm(52.4,53.8,t),.95)
    return o
def arc(a,b,h,n=90):
    s=np.linspace(0,1,n)[:,None]; a=np.array(a,float);b=np.array(b,float)
    p=a+(b-a)*s; p[:,2]+=h*4*(s*(1-s))[:,0]; return p
def routes(t):
    """[(puntos 3D, cabeza 0..1, brillo)]"""
    o=[]
    if 15.9<=t<22.95: o.append((arc((-99.1,19.8,.8),(-77.04,42.1,.3),6),sm(16.0,17.7,t),1.))
    if 23.0<=t<31.5:
        a=(-106,20.0-1.3,2.2+.15); b=(-100,20.0-1.3,2.2*3.94+.15); o.append((arc(a,b,-.7),sm(27.9,29.3,t),1.-sm(30.8,31.4,t)))
    if 36.0<=t<46.15:
        ks=['MX','CO','CL','UY','PA','CR']; tt=[(36.15,36.9),(36.95,37.9),(39.1,39.65),(39.95,40.95),(41.9,42.6)]
        for i,(p,q) in enumerate(tt):
            if t>p:
                A,B=COL[ks[i]][0],COL[ks[i+1]][0]; L=math.dist(A,B); o.append((arc((*A,.5),(*B,.5),min(7,L*.17)),sm(p,q,t),1.))
    if t>=53.4:
        ks=['MX','CR','PA','CO','CL','UY']
        for i in range(5):
            A,B=S8P[ks[i]],S8P[ks[i+1]]; o.append((arc((*A,.5),(*B,.5),math.dist(A,B)*.12),sm(53.4+i*.35,54.2+i*.35,t),.7))
    return o
