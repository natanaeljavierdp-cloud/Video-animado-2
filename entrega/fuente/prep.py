import json, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from shapely.geometry import shape, box, mapping
S='/tmp/claude-0/s/603502910514/scratchpad'
# ---------- satellite grading ----------
LON0,LON1,LAT0,LAT1=-130.0,-20.0,55.0,-60.0
R=30  # px per degree
t=Image.open(f'{S}/geo/2_no_clouds_4k.jpg').convert('RGB'); W,H=t.size
bx=((LON0+180)/360*W,(90-LAT0)/180*H,(LON1+180)/360*W,(90-LAT1)/180*H)
ow,oh=int((LON1-LON0)*R),int((LAT0-LAT1)*R)
crop=t.resize((ow,oh),Image.LANCZOS,box=bx)
a=np.asarray(crop).astype(np.float32)/255
r,g,b=a[...,0],a[...,1],a[...,2]
ocean=np.clip(((b-np.maximum(r,g))-0.12)/0.12,0,1)
ocean=np.asarray(Image.fromarray((ocean*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)/255
lum=0.3*r+0.55*g+0.15*b
# relief detail: high-pass of luminance
lb=np.asarray(Image.fromarray((lum*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
hp=lum-lb
land=np.stack([0.11+0.30*lum,0.15+0.32*lum,0.22+0.32*lum],-1)
land+= (a-lum[...,None])*0.25   # a bit of original hue
land+= hp[...,None]*1.6
rng=np.random.default_rng(3)
sea=np.stack([0.020,0.055,0.11])[None,None,:]*np.ones_like(a)
sea=sea*(0.85+0.3*lum[...,None])
out=land*(1-ocean[...,None])+sea*ocean[...,None]
out=np.clip(out*0.78,0,1)
Image.fromarray((out*255).astype(np.uint8)).save(f'{S}/work/sat_graded.png')
# ---------- countries ----------
gj=json.load(open(f'{S}/geo/countries10.geojson'))
bb=box(LON0,LAT1,LON1,LAT0)
feats=[]
for f in gj['features']:
    g=shape(f['geometry'])
    if not g.intersects(bb): continue
    g=g.intersection(bb).simplify(0.01,preserve_topology=True)
    if g.is_empty: continue
    polys=[g] if g.geom_type=='Polygon' else [p for p in getattr(g,'geoms',[]) if p.geom_type=='Polygon']
    rings=[]
    for p in polys:
        if p.area<0.002: continue
        rings.append([list(map(lambda c:[round(c[0],4),round(c[1],4)],p.exterior.coords))]+[[ [round(c[0],4),round(c[1],4)] for c in i.coords] for i in p.interiors])
    feats.append({'id':f['properties']['ADM0_A3'],'name':f['properties']['NAME'],'polys':rings})
json.dump(feats,open(f'{S}/work/countries.json','w'))
print(len(feats),[f['id'] for f in feats if f['id'] in ('VEN','MEX','DOM','PRI','COL','CUB','PER')])
# ---------- flags: circle crop, white ring, soft shadow ----------
D=560; ring=10; pad=60
for c in ['ve','mx','do','pr','co','cu','pe']:
    im=Image.open(f'{S}/flags_in/Banderas Nochebuena/{c}.png').convert('RGBA')
    w,h=im.size; s=min(w,h); im=im.crop(((w-s)//2,(h-s)//2,(w-s)//2+s,(h-s)//2+s))
    # inset 1.5% to avoid edge fringe, then resize (no deformation: square)
    ins=int(s*0.015); im=im.crop((ins,ins,s-ins,s-ins)).resize((D-2*ring,D-2*ring),Image.LANCZOS)
    big=4*D
    m=Image.new('L',(big,big),0); ImageDraw.Draw(m).ellipse((0,0,big-1,big-1),fill=255); m=m.resize((D,D),Image.LANCZOS)
    mi=Image.new('L',(big,big),0); ImageDraw.Draw(mi).ellipse((ring*4,ring*4,big-1-ring*4,big-1-ring*4),fill=255); mi=mi.resize((D,D),Image.LANCZOS)
    canvas=Image.new('RGBA',(D+2*pad,D+2*pad),(0,0,0,0))
    sh=Image.new('L',(D+2*pad,D+2*pad),0); sh.paste(m,(pad,pad+14)); sh=sh.filter(ImageFilter.GaussianBlur(22))
    shadow=Image.new('RGBA',canvas.size,(0,6,20,0)); shadow.putalpha(sh.point(lambda v:int(v*0.7)))
    canvas=Image.alpha_composite(canvas,shadow)
    white=Image.new('RGBA',(D,D),(255,255,255,255)); white.putalpha(m)
    canvas.alpha_composite(white,(pad,pad))
    fl=Image.new('RGBA',(D,D),(0,0,0,0)); fl.paste(im,(ring,ring))
    a_=np.minimum(np.asarray(fl.getchannel('A')),np.asarray(mi)); fl.putalpha(Image.fromarray(a_))
    canvas.alpha_composite(fl,(0+pad,0+pad))
    canvas.save(f'{S}/work/flag_{c}.png')
# ---------- emoji ----------
from PIL import ImageFont
f=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109) if __import__('os').path.exists('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf') else None
print('emoji font',f)
if f:
    e=Image.new('RGBA',(160,160),(0,0,0,0)); ImageDraw.Draw(e).text((10,10),'👇',font=f,embedded_color=True); e=e.crop(e.getbbox()); e.save(f'{S}/work/emoji_down.png'); print(e.size)
# ---------- noise tile for map detail ----------
n=rng.normal(0,1,(512,512)).astype(np.float32)
n=np.asarray(Image.fromarray(np.clip(128+n*40,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
Image.fromarray(n).save(f'{S}/work/noise_tile.png')
for i in range(4):
    g=rng.normal(0,1,(1920,1080)).astype(np.float32)
    Image.fromarray(np.clip(128+g*28,0,255).astype(np.uint8)).save(f'{S}/work/grain{i}.png')
