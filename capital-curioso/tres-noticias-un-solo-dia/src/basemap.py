import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS=None
D='data/bm/mpl_toolkits/basemap_data/'
PPD=48; LON0,LON1,LAT0,LAT1=-140,80,-60,80
W=(LON1-LON0)*PPD; H=(LAT1-LAT0)*PPD
def crop(img,ppd_src):
    x0=int((LON0+180)*ppd_src); x1=int((LON1+180)*ppd_src)
    y0=int((90-LAT1)*ppd_src); y1=int((90-LAT0)*ppd_src)
    return img.crop((x0,y0,x1,y1)).resize((W,H),Image.LANCZOS)
bm=crop(Image.open(D+'bmng.jpg').convert('RGB'),15)
rel=crop(Image.open(D+'shadedrelief.jpg').convert('L'),30)
a=np.asarray(bm).astype(np.float32)/255
r=np.asarray(rel).astype(np.float32)/255
rb=np.asarray(rel.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
detail=np.clip((r+0.02)/(rb+0.02),0.6,1.6)**0.8
lum=a.mean(2,keepdims=True)
a=a*detail[...,None]
# dark grade: crush, desaturate a bit, tint navy
g=a**1.35*0.62
gray=g.mean(2,keepdims=True)
g=gray+(g-gray)*0.55
navy=np.array([11,31,58],np.float32)/255
water=(a[...,2]>a[...,0]*1.25)&(lum[...,0]<0.25)
g=g*0.85+navy*0.22
g[water]=g[water]*0.6+navy*0.45
g=np.clip(g,0,1)
out=(g*255).astype(np.uint8)
np.save('data/base.npy',out)
Image.fromarray(out).resize((W//8,H//8)).save('work/base_preview.jpg')
print(out.shape)
