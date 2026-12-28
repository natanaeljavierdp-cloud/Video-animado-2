"""precalcula relieves de mapa (distancia a la costa) desde Natural Earth"""
import json,numpy as np,sys
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
A=sys.argv[1]
def polys(f):
    for x in json.load(open(f))['features']:
        g=x['geometry']; 
        for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']): yield p
def sdf(f,x0,x1,y0,y1,res,sig,ss=3):
    r=res/ss; W,H=int(round((x1-x0)/r)),int(round((y1-y0)/r)); im=Image.new('1',(W,H)); d=ImageDraw.Draw(im)
    for p in polys(f):
        q=np.array(p[0]); 
        if q[:,0].max()<x0 or q[:,0].min()>x1 or q[:,1].max()<y0 or q[:,1].min()>y1: continue
        d.polygon([((a-x0)/r,(b-y0)/r) for a,b in p[0]],fill=1)
        for h in p[1:]: d.polygon([((a-x0)/r,(b-y0)/r) for a,b in h],fill=0)
    m=np.array(im); s=(edt(m)-edt(~m))*r; s=gf(s,sig*ss)[ss//2::ss,ss//2::ss]; return s.astype(np.float16)
np.savez_compressed('assets/geo.npz',
 mundo=sdf(A+'/land.json',-96,96,-38,46,.16,.8),
 caribe=sdf(A+'/land10.json',-86.5,-59.5,9,28,.035,.8),
 canarias=sdf(A+'/land10.json',-18.6,-13.0,27.3,29.6,.0075,.8))
