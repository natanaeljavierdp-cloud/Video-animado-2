import numpy as np, json, pickle, math
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
W="/tmp/claude-0/s/993680144555/scratchpad/"
LON0,LON1,LAT0,LAT1=-150,-10,-72,80
PPD=30
def Y(lat): return math.degrees(math.log(math.tan(math.pi/4+math.radians(lat)/2)))
bm=Image.open(W+"bm/x/mpl_toolkits/basemap_data/bmng.jpg").convert("RGB")
# crop 15px/deg
c=bm.crop(((LON0+180)*15,(90-LAT1)*15,(LON1+180)*15,(90-LAT0)*15))
c=c.resize((c.width*2,c.height*2),Image.LANCZOS)
eq=np.asarray(c).astype(np.float32)/255
sr=Image.open(W+"bm/x/mpl_toolkits/basemap_data/shadedrelief.jpg").convert("L")
s=sr.crop(((LON0+180)*30,(90-LAT1)*30,(LON1+180)*30,(90-LAT0)*30))
from PIL import ImageFilter
sl=np.asarray(s).astype(np.float32)/255
sb=np.asarray(s.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
hp=(sl-sb)
# land mask from bmng: ocean is dark blue; use shaded relief: ocean in shadedrelief is uniform light blue-ish -> hp near 0 anyway
eq=eq*(1+1.6*hp[...,None])
eq=np.clip(eq,0,1)
# reproject to mercator
H=int(round((Y(LAT1)-Y(LAT0))*PPD))
rows=np.arange(H)+0.5
my=Y(LAT1)-rows/PPD
lat=np.degrees(2*np.arctan(np.exp(np.radians(my)))-np.pi/2)
src=(LAT1-lat)*PPD-0.5
i0=np.clip(np.floor(src).astype(int),0,eq.shape[0]-2); f=np.clip(src-i0,0,1)[:,None,None]
mer=eq[i0]*(1-f)+eq[i0+1]*f
# grade: dark satellite
lum=mer.mean(2,keepdims=True)
mer=lum*0.45+mer*0.55
mer=mer**1.25*0.62
navy=np.array([11,31,58],np.float32)/255
mer=mer*0.8+navy*0.35*(1-mer)
mer=np.clip(mer,0,1)
Image.fromarray((mer*255).astype(np.uint8)).save(W+"w/basemap.png")
print(mer.shape, Y(LAT1))
meta=dict(lon0=LON0,ytop=Y(LAT1),ppd=PPD)
# vectors
def rings(fn,filt=None,bbox=(-175,-60,5,85)):
    d=json.load(open(W+"w/geo/"+fn))
    out=[]
    for ft in d["features"]:
        p=ft["properties"]
        if filt and not filt(p): continue
        g=ft["geometry"]
        if g is None: continue
        polys=[g["coordinates"]] if g["type"] in("Polygon","MultiLineString") else (g["coordinates"] if g["type"]=="MultiPolygon" else [[g["coordinates"]]])
        if g["type"]=="MultiLineString": polys=[g["coordinates"]]
        if g["type"]=="LineString": polys=[[g["coordinates"]]]
        rr=[]
        for poly in polys:
            for ring in poly:
                a=np.array(ring,np.float64)
                if a.ndim!=2: continue
                if a[:,0].max()<bbox[0] or a[:,0].min()>bbox[2] or a[:,1].max()<bbox[1] or a[:,1].min()>bbox[3]: continue
                lat_=np.clip(a[:,1],-85,85)
                m=np.stack([a[:,0],np.degrees(np.log(np.tan(np.pi/4+np.radians(lat_)/2)))],1)
                rr.append(m.astype(np.float32))
        if rr: out.append((p.get("ADM0_A3") or p.get("adm0_a3") or p.get("name") or "",rr))
    return out
V={}
V["c50"]=rings("ne_50m_admin_0_countries.geojson")
V["c10"]=rings("ne_10m_admin_0_countries.geojson")
V["s50"]=rings("ne_50m_admin_1_states_provinces_lines.geojson")
V["s10"]=rings("ne_10m_admin_1_states_provinces_lines.geojson",filt=lambda p:(p.get("adm0_a3") or p.get("ADM0_A3")) in("USA","PAN","CAN","MEX"))
d=json.load(open(W+"w/geo/ne_10m_populated_places_simple.geojson"))
P=[]
for ft in d["features"]:
    p=ft["properties"];lo,la=ft["geometry"]["coordinates"]
    if -175<lo<5 and -60<la<85:
        P.append((lo,math.degrees(math.log(math.tan(math.pi/4+math.radians(la)/2))),p.get("pop_max",0) or 0,p.get("name")))
V["places"]=P
V["meta"]=meta
pickle.dump(V,open(W+"w/vec.pkl","wb"))
print({k:len(v) for k,v in V.items()})
