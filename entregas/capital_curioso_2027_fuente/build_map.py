import json, math, numpy as np, sys, pickle
from PIL import Image, ImageDraw, ImageFilter
S = '/tmp/claude-0/s/856680332207/scratchpad'
Image.MAX_IMAGE_PIXELS = None
W = 8000
LON0, LON1 = -130.0, -25.0
LAT0, LAT1 = 52.0, -72.0
def merc(lat): return math.log(math.tan(math.pi/4 + math.radians(lat)/2))
PX_PER_RAD = W / math.radians(LON1 - LON0)
Y0 = merc(LAT0)
H = int(round((Y0 - merc(LAT1)) * PX_PER_RAD))
def proj(lon, lat):
    return ((math.radians(lon - LON0)) * PX_PER_RAD, (Y0 - merc(max(min(lat, 85), -85))) * PX_PER_RAD)
print('size', W, H)

rng = np.random.default_rng(7)
def fractal(h, w, octaves, base, persistence=0.5, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gh, gw = max(2, int(h / base * 2**o)), max(2, int(w / base * 2**o))
        g = r.random((gh, gw), dtype=np.float32)
        up = np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC))
        out += up * amp; tot += amp; amp *= persistence
    return out / tot

geo = json.load(open(f'{S}/data/countries50.geojson'))
land = Image.new('L', (W, H), 0); dl = ImageDraw.Draw(land)
borders = Image.new('L', (W, H), 0); db = ImageDraw.Draw(borders)
polys = {}
def rings_of(geom):
    if geom['type'] == 'Polygon': return [geom['coordinates']]
    return geom['coordinates']
for f in geo['features']:
    name = f['properties']['NAME']
    pl = []
    for poly in rings_of(f['geometry']):
        ext = [proj(x, y) for x, y in poly[0]]
        xs = [p[0] for p in ext]; ys = [p[1] for p in ext]
        if max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > H + 50: continue
        pl.append(ext)
        dl.polygon(ext, fill=255)
        for hole in poly[1:]:
            dl.polygon([proj(x, y) for x, y in hole], fill=0)
    if pl: polys[name] = pl
for name, pl in polys.items():
    for ext in pl:
        db.line(ext + [ext[0]], fill=255, width=3)
lakes = json.load(open(f'{S}/data/lakes.geojson'))
for f in lakes['features']:
    for poly in rings_of(f['geometry']):
        dl.polygon([proj(x, y) for x, y in poly[0]], fill=0)
print('rasterized')
landf = np.asarray(land, np.float32) / 255.0

# --- terrain height & biome
hgt = fractal(H, W, 7, 1600, 0.55, seed=1)
det = fractal(H, W, 4, 120, 0.5, seed=2)
LR=8; h8,w8=H//LR,W//LR
yy, xx = np.mgrid[0:h8, 0:w8].astype(np.float32); yy*=LR; xx*=LR
def UP(a): return np.asarray(Image.fromarray(a.astype(np.float32),'F').resize((W,H),Image.BICUBIC))
# lon/lat grids
lon = LON0 + xx / PX_PER_RAD * 180 / math.pi
lat = np.degrees(2 * np.arctan(np.exp(Y0 - yy / PX_PER_RAD)) - math.pi / 2)
del xx, yy
# Andes / Sierra Madre ridges
ridge = np.zeros((h8,w8),np.float32)
def add_ridge(pts, width, amp):
    global ridge
    for (lo1, la1), (lo2, la2) in zip(pts[:-1], pts[1:]):
        n = 30
        for i in range(n):
            a = i / n; lo = lo1 + (lo2 - lo1) * a; la = la1 + (la2 - la1) * a
            sl = slice(None)
            d2 = ((lon - lo) * np.cos(np.radians(la)))**2 + (lat - la)**2
            np.maximum(ridge, amp * np.exp(-d2 / (2 * width**2)), out=ridge)
andes = [(-73,11),(-75.5,6),(-77.5,1),(-78.6,-2),(-77,-10),(-72,-15.5),(-68.5,-19),(-68.3,-24),(-69.5,-30),(-70,-35),(-71,-40),(-72,-46),(-73.2,-51),(-71,-54)]
add_ridge(andes, 1.4, 1.0)
add_ridge([(-108,30),(-104,24),(-100,19),(-97,17),(-92,15.5),(-87,14),(-84,11)], 1.2, 0.6)
add_ridge([(-99,25),(-98,20)], 1.0, 0.4)
print('ridges')
ridge=UP(ridge)
height = np.clip(0.55 * hgt + 0.25 * det + ridge * (0.6 + 0.6 * det), 0, 2)
# aridity
def blob(lo, la, r, a=1.0):
    return a * np.exp(-(((lon - lo)**2 + (lat - la)**2) / (2 * r * r)))
arid = (blob(-109, 29, 5) + blob(-102, 27, 4, .8) + blob(-70, -23, 3.2) + blob(-68, -45, 5) + blob(-66, -30, 4, .7)
        + blob(-40, -8, 4, .55) + blob(-75, -12, 2.5, .5) + blob(-112, 35, 8) + blob(-67, 40, 1, 0) )
arid=UP(arid); arid = np.clip(arid + (hgt - 0.5) * 0.6, 0, 1)
cold = UP(np.clip((np.abs(lat) - 46) / 10, 0, 1)) + np.clip(ridge - 0.5, 0, 1)
# colors
forest = np.array([28, 52, 30], np.float32); savanna = np.array([70, 74, 44], np.float32)
desert = np.array([110, 92, 66], np.float32); rock = np.array([96, 96, 92], np.float32)
c = forest[None, None] * (1 - arid[..., None]) + desert[None, None] * arid[..., None]
mid = np.clip(1 - np.abs(arid - 0.5) * 2, 0, 1)[..., None]
c = c * (1 - 0.5 * mid) + savanna * 0.5 * mid
c = c * (1 - cold[..., None] * .7) + rock * cold[..., None] * .7
del mid, arid, cold, lon, lat, ridge
# hillshade
gy, gx = np.gradient(height * 260)
shade = np.clip(0.75 + (-gx * 0.7 - gy * 0.7) / np.sqrt(1 + gx**2 + gy**2) * 0.9, 0.25, 1.5)
del gx, gy
c = c * shade[..., None] * (0.8 + 0.4 * det[..., None])
del shade
print('land col')
# ocean
coast = np.asarray(land.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255.0
oc_n = fractal(H, W, 4, 900, 0.5, seed=5)
ocean = np.array([7, 20, 40], np.float32)[None, None] * (0.85 + 0.3 * oc_n[..., None])
ocean += np.array([10, 30, 48], np.float32)[None, None] * np.clip(coast * 1.6, 0, 1)[..., None]
del coast, oc_n
img = ocean * (1 - landf[..., None]) + c * landf[..., None]
del ocean, c
# darken & tint to brand navy
img = img * 0.78 + np.array([4, 10, 24], np.float32)
# borders
bmask = np.asarray(borders.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255.0
img = img * (1 - 0.55 * bmask) + np.array([150, 170, 200], np.float32) * 0.55 * bmask
img = np.clip(img, 0, 255).astype(np.uint8)
Image.fromarray(img).save(f'{S}/work/basemap.png', compress_level=1)
print('saved')
# country masks
want = {'MX': 'Mexico', 'GT': 'Guatemala', 'SV': 'El Salvador', 'DO': 'Dominican Rep.', 'GY': 'Guyana',
        'PY': 'Paraguay', 'PA': 'Panama', 'AR': 'Argentina', 'BR': 'Brazil'}
masks = {}
for k, n in want.items():
    pl = polys[n]
    xs = [p[0] for e in pl for p in e]; ys = [p[1] for e in pl for p in e]
    x0, y0 = int(min(xs)) - 20, int(min(ys)) - 20; x1, y1 = int(max(xs)) + 20, int(max(ys)) + 20
    m = Image.new('L', (x1 - x0, y1 - y0), 0); dm = ImageDraw.Draw(m)
    for e in pl: dm.polygon([(x - x0, y - y0) for x, y in e], fill=255)
    m.save(f'{S}/work/mask_{k}.png')
    masks[k] = (x0, y0)
    print(k, x0, y0, m.size)
json.dump({'W': W, 'H': H, 'LON0': LON0, 'LAT0': LAT0, 'PX_PER_RAD': PX_PER_RAD, 'masks': masks}, open(f'{S}/work/mapmeta.json', 'w'))
