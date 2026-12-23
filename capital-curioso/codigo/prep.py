# Une NASA Blue Marble / Black Marble + relieve + fronteras en los datos que usan render y composicion
import numpy as np, cv2, json, math
from concurrent.futures import ThreadPoolExecutor
X0,Y0=-126,62; W,H=96,128
my=lambda la: math.degrees(math.log(math.tan(math.pi/4+math.radians(la)/2)))
# elevacion
n=64;ix0=int((180+X0)/360*n);iy0=int((180-Y0)/360*n)
ix1=int((180-30)/360*n);iy1=int((180+66)/360*n)
E=np.zeros(((iy1-iy0+1)*256,(ix1-ix0+1)*256),np.float32)
for x in range(ix0,ix1+1):
  for y in range(iy0,iy1+1):
    t=cv2.imread(f'geo/el/{x}_{y}.png').astype(np.float32)
    E[(y-iy0)*256:(y-iy0+1)*256,(x-ix0)*256:(x-ix0+1)*256]=t[...,2]*256+t[...,1]+t[...,0]/256-32768
ppu=256*n/360
def grid(r):
  gx=((np.arange(W*r)+.5)/r+X0+180)*ppu-ix0*256-.5; gy=((180-Y0)+(np.arange(H*r)+.5)/r)*ppu-iy0*256-.5
  a,b=np.meshgrid(gx.astype(np.float32),gy.astype(np.float32)); return cv2.remap(E,a,b,cv2.INTER_LINEAR)
E64=grid(64); land=(E64>0).astype(np.float32)
Hm=np.sqrt(np.clip(E64,0,None)/5000)*.35+np.clip(E64,0,None)/5000*.65
Hm=cv2.GaussianBlur(Hm,(0,0),3)*1.15        # altura en unidades de mapa
np.save('data/height16.npy',cv2.resize(Hm,(W*16,H*16),interpolation=cv2.INTER_AREA).astype(np.float32))
# fronteras
G=json.load(open('geo/ne_10m_admin_0_countries.json')); S=64
def rings(f):
  g=f['geometry']; P=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
  for p in P:
    yield [np.array([[ (max(X0-20,min(0,q[0]))-X0)*S, (Y0-my(max(-80,min(80,q[1]))))*S] for q in r]) for r in p]
B=np.zeros((H*S,W*S),np.uint8); cc={}
for f in G['features']:
  p=f['properties']; code=p['ADM0_A3']
  if p['CONTINENT'] not in('North America','South America'): continue
  m=np.zeros((H*S,W*S),np.uint8) if code in('MEX','USA','COL','CHL','URY','PAN','CRI') else None
  for rs in rings(f):
    I=[np.round(r*16).astype(np.int32) for r in rs]
    cv2.polylines(B,I,True,255,2,cv2.LINE_AA,4)
    if m is not None: cv2.fillPoly(m,I,255,cv2.LINE_AA,4)
  if m is not None:
    ys,xs=np.where(m>0); pad=70
    y0,y1,x0,x1=max(0,ys.min()-pad),min(H*S,ys.max()+pad),max(0,xs.min()-pad),min(W*S,xs.max()+pad)
    c=(m[y0:y1,x0:x1]>127).astype(np.uint8)
    sd=cv2.distanceTransform(c,cv2.DIST_L2,5)-cv2.distanceTransform(1-c,cv2.DIST_L2,5)
    sd=cv2.GaussianBlur(np.clip(sd,-120,120).astype(np.float32),(0,0),1.0)/S
    np.savez(f'data/sdf_{code}.npz',sd=sd.astype(np.float32),x0=x0,y0=y0); print(code,sd.shape)
np.save('data/border.npy',B)
# luces
L=np.zeros((H*S,W*S),np.uint8)
def nl(i,j):
  t=cv2.imread(f'geo/nl/{i}_{j}.png').astype(np.float32)[...,:3]
  g=np.clip(t.max(2)*.5+t[...,1]*.5-52,0,None)*1.3; L[j*1024:(j+1)*1024,i*1024:(i+1)*1024]=np.clip(g,0,255)
for i in range(6):
  for j in range(8): nl(i,j)
np.save('data/lights.npy',L)
# textura azul marino oscura, 12 losetas de 4096
def tile(a):
  ti,tj=a; T=np.zeros((4096,4096,3),np.float32)
  for i in range(2):
    for j in range(2): T[j*2048:j*2048+2048,i*2048:i*2048+2048]=cv2.imread(f'geo/bm/{ti*2+i}_{tj*2+j}.jpg').astype(np.float32)/255
  s=slice(tj*2048,tj*2048+2048),slice(ti*2048,ti*2048+2048)
  l=cv2.GaussianBlur(cv2.resize(land[s],(4096,4096),interpolation=cv2.INTER_LINEAR),(0,0),1.2)[...,None]
  g=(T@np.array([.2,.5,.3],np.float32))[...,None]
  landc=(T*.38+g*.62*np.array([1.22,1.0,.86],np.float32))*.80+np.array([.035,.02,.012],np.float32)
  sea=np.array([.205,.098,.036],np.float32)*(.50+2.1*g)
  o=landc*l+sea*(1-l)
  cv2.imwrite(f'tex/m_{ti}_{tj}.png',np.clip(o*255,0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1]); return a
with ThreadPoolExecutor(3) as ex: list(ex.map(tile,[(i,j) for i in range(3) for j in range(4)]))
prev=np.vstack([np.hstack([cv2.resize(cv2.imread(f'tex/m_{i}_{j}.png'),(256,256),interpolation=cv2.INTER_AREA) for i in range(3)]) for j in range(4)])
l=cv2.resize(L,(768,1024),interpolation=cv2.INTER_AREA)[...,None]/255.; prev=np.clip(prev+l*[200,220,255],0,255)
cv2.imwrite('data/prev.png',prev)
