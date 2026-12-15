import json, numpy as np, cv2, sys
from PIL import Image, ImageDraw
S='/tmp/claude-0/s/091492115504/scratchpad'
G=S+'/geo/'
countries=json.load(open(G+'ne_10m_admin_0_countries.geojson'))
rivers=json.load(open(G+'ne_10m_rivers_lake_centerlines.geojson'))
lakes=json.load(open(G+'ne_10m_lakes.geojson'))
places=json.load(open(G+'ne_10m_populated_places_simple.geojson'))
rng=np.random.default_rng(7)

def polys(geom):
    if geom['type']=='Polygon': return [geom['coordinates']]
    if geom['type']=='MultiPolygon': return geom['coordinates']
    return []
def lines(geom):
    if geom is None: return []
    if geom['type']=='LineString': return [geom['coordinates']]
    if geom['type']=='MultiLineString': return geom['coordinates']
    return []

def fnoise(h,w,base,octaves,seed):
    r=np.random.default_rng(seed); out=np.zeros((h,w),np.float32); amp=1; tot=0
    for o in range(octaves):
        sh=max(2,int(h/base*2**o)); sw=max(2,int(w/base*2**o))
        n=r.standard_normal((sh,sw)).astype(np.float32)
        out+=amp*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=0.55
    out/=tot; out=(out-out.mean())/(out.std()+1e-6); return out

def build(lon0,lon1,lat0,lat1,res,name,lw_border,city_r):
    W=int(round((lon1-lon0)/res)); H=int(round((lat1-lat0)/res))
    def P(c): return [((x-lon0)/res,(lat1-y)/res) for x,y in c]
    land=Image.new('L',(W,H),0); d=ImageDraw.Draw(land)
    ven=Image.new('L',(W,H),0); dv=ImageDraw.Draw(ven)
    bord=Image.new('L',(W,H),0); db=ImageDraw.Draw(bord)
    for f in countries['features']:
        isv=f['properties'].get('ADM0_A3')=='VEN'
        for p in polys(f['geometry']):
            ring=P(p[0])
            if len(ring)<3: continue
            d.polygon(ring,fill=255)
            if isv: dv.polygon(ring,fill=255)
            db.line(ring+[ring[0]],fill=255,width=lw_border)
    lake=Image.new('L',(W,H),0); dl=ImageDraw.Draw(lake)
    for f in lakes['features']:
        for p in polys(f['geometry']): 
            r=P(p[0]); 
            if len(r)>2: dl.polygon(r,fill=255)
    riv=Image.new('L',(W,H),0); dr=ImageDraw.Draw(riv)
    for f in rivers['features']:
        sr=f['properties'].get('scalerank',10) or 10
        wdt=max(1,int(lw_border*(1.6 if sr<=3 else 1.0)))
        for l in lines(f['geometry']): dr.line(P(l),fill=255,width=wdt)
    L=np.asarray(land,np.float32)/255; V=np.asarray(ven,np.uint8)
    B=np.asarray(bord,np.float32)/255; LK=np.asarray(lake,np.float32)/255; RV=np.asarray(riv,np.float32)/255
    L=cv2.GaussianBlur(L,(0,0),0.7)
    n1=fnoise(H,W,max(H,W)/6,7,1); n2=fnoise(H,W,max(H,W)/3,6,2); n3=fnoise(H,W,max(H,W)/14,5,3)
    ridge=1-np.abs(fnoise(H,W,max(H,W)/10,6,4)); ridge=np.clip(ridge,0,1)**3
    # land palette (dark satellite)
    g1=np.array([16,30,22],np.float32); g2=np.array([34,40,28],np.float32); g3=np.array([46,40,32],np.float32); g4=np.array([10,18,16],np.float32)
    t=np.clip(0.5+0.35*n1,0,1)[...,None]; u=np.clip(0.5+0.4*n2,0,1)[...,None]
    land_c=g1*(1-t)+g2*t; land_c=land_c*(1-u*0.5)+g3*(u*0.5)
    land_c=land_c*(1-np.clip(n3*0.25+0.3,0,1)[...,None]*0.5)+g4*(np.clip(n3*0.25+0.3,0,1)[...,None]*0.5)
    land_c=land_c*(0.85+0.45*ridge[...,None])
    # ocean: distance to coast -> shelf
    dist=cv2.distanceTransform((L<0.5).astype(np.uint8),cv2.DIST_L2,5)*res  # in degrees
    shelf=np.exp(-dist/0.6)[...,None]
    o_deep=np.array([6,13,26],np.float32); o_shelf=np.array([14,38,58],np.float32)
    on=np.clip(0.5+0.2*n2,0,1)[...,None]
    ocean=o_deep*(0.8+0.4*on)*(1-shelf)+o_shelf*shelf
    img=ocean*(1-L[...,None])+land_c*L[...,None]
    water=np.clip(LK+RV*0.8,0,1)[...,None]*L[...,None]
    img=img*(1-water)+np.array([10,26,44],np.float32)*water
    # borders gray-blue
    Bb=cv2.GaussianBlur(B,(0,0),0.6)[...,None]*L[...,None]
    img=img*(1-Bb*0.55)+np.array([120,140,165],np.float32)*Bb*0.55
    # city lights
    lights=np.zeros((H,W),np.float32)
    for f in places['features']:
        pr=f['properties']; pop=pr.get('pop_max',0) or 0
        if pop<60000: continue
        x,y=f['geometry']['coordinates']; px=(x-lon0)/res; py=(lat1-y)/res
        if 0<=px<W and 0<=py<H:
            s=min(1.0,(pop/3e6)**0.5)
            cv2.circle(lights,(int(px),int(py)),max(1,int(city_r*(0.5+s))),0.6+0.4*s,-1)
    lights=cv2.GaussianBlur(lights,(0,0),city_r*1.2)*1.0+cv2.GaussianBlur(lights,(0,0),city_r*0.4)*0.8
    img=img+np.array([255,190,110],np.float32)*np.clip(lights,0,1)[...,None]*0.75
    img=np.clip(img,0,255).astype(np.uint8)
    np.save(S+f'/assets/{name}_rgb.npy',img); np.save(S+f'/assets/{name}_ven.npy',V)
    Image.fromarray(img).resize((W//8,H//8)).save(S+f'/{name}_preview.jpg')
    print(name,W,H)

which=sys.argv[1]
if which=='world': build(-180,180,-90,90,0.044,'world',1,2)
else: build(-92,-56,-4,30,0.005,'reg',2,6)
