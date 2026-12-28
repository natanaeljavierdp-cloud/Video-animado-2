import re,json,numpy as np,sys; from PIL import Image,ImageDraw,ImageFilter; Image.MAX_IMAGE_PIXELS=None
from scipy.ndimage import gaussian_filter as gf, binary_dilation as bd
src=open('v/maps.py').read(); exec('\n'.join(l for l in src.split('\n') if re.match(r'import|from|L=|def dark|    g=bm|def feather|sv=',l)))
d=json.load(open('geo/land10.json')); im=Image.new('L',(3000,3000)); dr=ImageDraw.Draw(im)
for ft in d['features']:
    g=ft['geometry']; ps=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    for p in ps:
        r=[((x+86)*375,(28-y)*375) for x,y in p[0]]; X=[a for a,b in r];Y=[b for a,b in r]
        if max(X)>-50 and min(X)<3050 and max(Y)>-50 and min(Y)<3050: dr.polygon(r,fill=255)
m=np.asarray(im.filter(ImageFilter.MaxFilter(25)))/255.; m=gf(m,3)[...,None]
nl=L('tex/nl1.jpg')*m; a=dark(L('tex/bm1.jpg'),nl); sv(np.dstack([a,feather(3000,300)]),'tex/m1.png'); sv(gf(nl,(3.5,3.5,0)),'tex/nl1s.jpg')
