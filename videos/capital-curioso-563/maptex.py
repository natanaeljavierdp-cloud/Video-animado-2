"""Genera texturas de mapa (Web Mercator) en 3 niveles: oceano oscuro, tierra gris-marron con relieve procedural."""
import json, math, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

S = '/tmp/claude-0/s/503159345244/scratchpad'
Image.MAX_IMAGE_PIXELS = None

def mx(lon): return (lon + 180.0) / 360.0
def my(lat):
    lat = max(min(lat, 85), -85)
    return (1 - math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) / math.pi) / 2

def load(res):
    d = json.load(open(f'{S}/geo/ne_{res}.geojson'))
    out = []
    for f in d['features']:
        a3 = f['properties'].get('ADM0_A3')
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        out.append((a3, polys))
    return out

# value-noise via upsampled random grids (deterministic by geo extent)
def noise_field(x0, y0, x1, y1, W, H, octaves, base_cells, seed=7):
    """x/y in world units. base_cells = cells per world unit for first octave."""
    acc = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0
    for o in range(octaves):
        cpw = base_cells * (2 ** o)
        gx0, gx1 = int(math.floor(x0 * cpw)) - 2, int(math.ceil(x1 * cpw)) + 3
        gy0, gy1 = int(math.floor(y0 * cpw)) - 2, int(math.ceil(y1 * cpw)) + 3
        rng = np.random.default_rng(seed * 1000 + o)
        # deterministic grid by hashing absolute coords
        gxs = np.arange(gx0, gx1)[None, :]
        gys = np.arange(gy0, gy1)[:, None]
        h = (gxs * 374761393 + gys * 668265263 + o * 1442695041 + seed * 9781) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        grid = ((h & 0xFFFF) / 65535.0).astype(np.float32)
        # pixel -> grid coords
        px = (x0 + (np.arange(W) + .5) / W * (x1 - x0)) * cpw - gx0
        py = (y0 + (np.arange(H) + .5) / H * (y1 - y0)) * cpw - gy0
        # separable bicubic-ish via map_coordinates on rows then cols (cheap: do in two steps)
        tmp = ndimage.map_coordinates(grid, [np.repeat(np.arange(grid.shape[0])[:, None], W, 1), np.repeat(px[None, :], grid.shape[0], 0)], order=3, mode='nearest')
        fld = ndimage.map_coordinates(tmp, [np.repeat(py[:, None], W, 1), np.repeat(np.arange(W)[None, :], H, 0)], order=3, mode='nearest')
        r = 1 - np.abs(fld * 2 - 1)  # ridged
        acc += amp * (0.55 * fld + 0.45 * r * r)
        tot += amp
        amp *= 0.52
    return np.clip(acc / tot, 0, 1)

def build(name, lon0, lon1, lat0, lat1, tz, res, border_w):
    x0, x1, y0, y1 = mx(lon0), mx(lon1), my(lat1), my(lat0)
    W, H = int((x1 - x0) * tz), int((y1 - y0) * tz)
    print(name, W, H, flush=True)
    feats = load(res)
    mask = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(mask)
    lines = []
    for a3, polys in feats:
        for poly in polys:
            for ri, ring in enumerate(poly):
                pts = [((mx(lo) - x0) * tz, (my(la) - y0) * tz) for lo, la in ring]
                if len(pts) < 3: continue
                dr.polygon(pts, fill=255 if ri == 0 else 0)
                lines.append(pts)
    m = np.asarray(mask).astype(np.float32) / 255
    # distance inland (in px) -> normalize to geo
    ds = 4
    msmall = m[::ds, ::ds] > .5
    dist = ndimage.distance_transform_edt(msmall).astype(np.float32) * ds / tz  # world units
    dist = ndimage.zoom(dist, (H / dist.shape[0], W / dist.shape[1]), order=1)[:H, :W]
    distw = ndimage.distance_transform_edt(~msmall).astype(np.float32) * ds / tz
    distw = ndimage.zoom(distw, (H / distw.shape[0], W / distw.shape[1]), order=1)[:H, :W]
    octs = int(math.log2(tz / 3 / 120)) + 1
    n = noise_field(x0, y0, x1, y1, W, H, max(3, min(octs, 10)), 120.0)
    big = noise_field(x0, y0, x1, y1, W, H, 2, 14.0, seed=11)
    mtn = np.clip((big - 0.35) * 2.2, 0.08, 1)
    inland = np.clip(dist / 0.003, 0, 1) ** 0.5
    hgt = (n ** 1.5) * mtn * (0.3 + 0.7 * inland) * m
    # hillshade
    gy, gx = np.gradient(hgt * tz / 160.0)
    lx, ly, lz = -0.6, -0.6, 0.55
    nrm = np.sqrt(gx * gx + gy * gy + 1)
    shade = np.clip((-gx * lx - gy * ly + lz) / nrm / 0.85, 0, 1.4)
    # land color
    lowc = np.array([62, 64, 56], np.float32)
    midc = np.array([92, 84, 70], np.float32)
    hic = np.array([128, 120, 108], np.float32)
    hh = np.clip(hgt * 1.8, 0, 1)[..., None]
    land = lowc * (1 - hh) + midc * hh
    land = land * (1 - np.clip(hh - .6, 0, 1) * 1.5) + hic * np.clip(hh - .6, 0, 1) * 1.5
    land = land * (0.35 + 0.85 * shade[..., None])
    # ocean
    shallow = np.exp(-distw / 0.0035)[..., None]
    deep = np.array([4, 12, 16], np.float32)
    shal = np.array([10, 34, 40], np.float32)
    on = noise_field(x0, y0, x1, y1, W, H, 3, 3.0, seed=3)[..., None]
    ocean = deep * (0.8 + 0.4 * on) * (1 - shallow) + shal * shallow
    mm = ndimage.gaussian_filter(m, 0.7)[..., None]
    img = ocean * (1 - mm) + land * mm
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    # borders / coast
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for pts in lines:
        od.line(pts + [pts[0]], fill=(190, 200, 205, 70), width=border_w)
    out = Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB')
    out.save(f'{S}/w/tex_{name}.png')
    meta = dict(x0=x0, y0=y0, x1=x1, y1=y1, tz=tz, W=W, H=H)
    json.dump(meta, open(f'{S}/w/tex_{name}.json', 'w'))

if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'L0': build('L0', -180, 180, -70, 80, 8192, '50m', 2)
    if which == 'L1': build('L1', -115, -50, -10, 33, 49152, '10m', 2)
    if which == 'L2': build('L2', -92.5, -70, 11.5, 21, 196608, '10m', 3)
