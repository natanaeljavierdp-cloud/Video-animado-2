# Descarga y prepara mapas, relieve, HDRIs y texturas. Uso: prep.py <dir>
import sys,os,io,json,math,subprocess,urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
D=sys.argv[1]; os.makedirs(D,exist_ok=True)
def get(u,o=None,n=4):
    for k in range(n):
        try:
            r=subprocess.run(['curl','-sfL','-m','100','-A','Mozilla/5.0',u],capture_output=True)
            if r.returncode==0 and len(r.stdout)>500:
                if o: open(os.path.join(D,o),'wb').write(r.stdout)
                return r.stdout
        except Exception: pass
    raise SystemExit('falla '+u)
W="https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:4326&FORMAT=image/png&STYLES="
LON0,LON1,LAT0,LAT1=-130.,-30.,-60.,55.
def merc(a): return math.degrees(math.log(math.tan(math.pi/4+math.radians(a)/2)))
def mosaic(layer):
    if os.path.exists(f'{D}/{layer}_raw.png'): return Image.open(f'{D}/{layer}_raw.png')
    im=Image.new('RGB',(8000,9200))
    def t(ij):
        i,j=ij; x0=-130+25*i; y0=-60+28.75*j
        b=get(f"{W}&LAYERS={layer}&BBOX={x0},{y0},{x0+25},{y0+28.75}&WIDTH=2000&HEIGHT=2300")
        return i,j,Image.open(io.BytesIO(b)).convert('RGB')
    with ThreadPoolExecutor(6) as ex:
        for i,j,a in ex.map(t,[(i,j) for i in range(4) for j in range(4)]): im.paste(a,(2000*i,9200-2300*(j+1)))
    im.save(f'{D}/{layer}_raw.png',compress_level=1); return im
def tomerc(im):
    a=np.asarray(im); h,w=a.shape[:2]
    H=int(w*(merc(LAT1)-merc(LAT0))/(LON1-LON0))
    ym=np.linspace(merc(LAT1),merc(LAT0),H)
    lat=np.degrees(2*np.arctan(np.exp(np.radians(ym)))-np.pi/2)
    r=(LAT1-lat)/(LAT1-LAT0)*(h-1); r0=np.clip(r.astype(int),0,h-2); f=(r-r0)[:,None,None]
    return Image.fromarray((a[r0]*(1-f)+a[r0+1]*f).astype(np.uint8))
def maps():
    bm=np.asarray(tomerc(mosaic('BlueMarble_ShadedRelief_Bathymetry'))).astype(np.float32)/255
    nl=np.asarray(tomerc(mosaic('VIIRS_Black_Marble'))).astype(np.float32)/255
    l=bm.mean(2,keepdims=True); sea=((bm[...,2]-bm[...,0])>0.07)[...,None]
    tint=np.array([.55,.78,1.25],np.float32)
    dark=(bm*.35+l*.65)*tint
    out=np.where(sea,np.array([.018,.05,.105],np.float32)+l*np.array([.10,.20,.36],np.float32),dark*.62+.01)
    lights=np.clip((nl.mean(2,keepdims=True)-.17)*1.9,0,1)
    out=out+lights*np.array([1.0,.78,.45],np.float32)*.9
    H,W_=out.shape[:2]; y=np.linspace(0,1,H)[:,None,None]; x=np.linspace(0,1,W_)[None,:,None]; s=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
    k=(s(x/.06)*s((1-x)/.06)*s(y/.05)*s((1-y)/.05)).astype(np.float32); out=out*k+np.array([6,16,32],np.float32)/255*(1-k)
    Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).save(f'{D}/map.jpg',quality=95)
    Image.fromarray((np.clip(np.where(sea,.0,l*.9+.1)[...,0],0,1)*255).astype(np.uint8)).save(f'{D}/map_h.png')
def dem():
    # Andes centrales (Aconcagua / Santiago)
    z=10; X0,X1,Y0,Y1=309,317,604,613
    n=256; A=np.zeros(((Y1-Y0)*n,(X1-X0)*n),np.float32)
    def t(xy):
        x,y=xy; a=np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"))).convert('RGB')).astype(np.float32)
        return x,y,a[...,0]*256+a[...,1]+a[...,2]/256-32768
    with ThreadPoolExecutor(8) as ex:
        for x,y,a in ex.map(t,[(x,y) for x in range(X0,X1) for y in range(Y0,Y1)]): A[(y-Y0)*n:(y-Y0+1)*n,(x-X0)*n:(x-X0+1)*n]=a
    np.save(f'{D}/andes.npy',A); print('andes',A.shape,A.min(),A.max())
def hdri(n): 
    if not os.path.exists(f'{D}/{n}.hdr'): get(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{n}_2k.hdr",f'{n}.hdr')
def tex(n):
    j=json.loads(get(f"https://api.polyhaven.com/files/{n}"))
    for k,s in(('Diffuse','diff'),('Rough','rough'),('nor_gl','nor')):
        if k in j and not os.path.exists(f'{D}/{n}_{s}.jpg'): get(j[k]['2k']['jpg']['url'],f'{n}_{s}.jpg')
with ThreadPoolExecutor(8) as ex:
    fs=[ex.submit(maps),ex.submit(dem)]+[ex.submit(hdri,n) for n in('studio_small_09','entrance_hall','qwantani_dusk_2_puresky','dresden_station_night')]+[ex.submit(tex,n) for n in('terrazzo_tiles','black_walnut_veneer_01','brown_leather','asphalt_02','marble_01')]
    for f in fs: f.result()
print('listo',sorted(os.listdir(D)))
