"""Geografía: proyección Mercator, lectura de Natural Earth y pre-render del mapa base satelital oscuro."""
import math, os, sys
import numpy as np, cairo, cv2, shapefile

W = os.environ.get('CCW', '/tmp/claude-0/s/594307235610/scratchpad/cc')
GEO = f'{W}/geo'
TILES = f'{W}/tiles'

LONMIN, LONMAX = -262.0, -18.0
LATMIN, LATMAX = -30.0, 62.0


def Y(lat):
    lat = np.clip(lat, -85, 85)
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def wrap(lon):
    """Asia/Pacífico occidental a longitudes negativas (< -180)."""
    lon = np.asarray(lon, dtype=float)
    return np.where(lon > -18, lon - 360, lon)


YMIN, YMAX = float(Y(LATMIN)), float(Y(LATMAX))


def read_shapes(name, filt=None):
    r = shapefile.Reader(f'{GEO}/{name}/{name}.shp', encoding='utf-8', encodingErrors='replace')
    fields = [f[0] for f in r.fields[1:]]
    out = []
    for sr in r.iterShapeRecords():
        rec = dict(zip(fields, sr.record))
        if filt and not filt(rec):
            continue
        shp = sr.shape
        pts = np.array(shp.points, dtype=float) if shp.points else np.zeros((0, 2))
        parts = list(shp.parts) + [len(pts)]
        rings = [pts[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]
        if shp.shapeType in (1, 11, 21, 8):
            rings = [pts]
        out.append((rec, rings, shp.shapeType))
    return out


def ring_variants(ring):
    """Devuelve el anillo en lon mercator (posiblemente desplazado -360) como (x, Y)."""
    lon, lat = ring[:, 0], ring[:, 1]
    ys = Y(lat)
    res = []
    for sh in (0.0, -360.0):
        x = lon + sh
        if x.max() < LONMIN - 5 or x.min() > LONMAX + 5:
            continue
        res.append(np.stack([x, ys], 1))
    return res


class Tier:
    def __init__(self, name, lon0, lon1, lat0, lat1, ppd):
        self.name = name
        self.lon0, self.lon1 = lon0, lon1
        self.ytop, self.ybot = float(Y(lat1)), float(Y(lat0))
        self.ppd = ppd
        self.w = int(round((lon1 - lon0) * ppd))
        self.h = int(round((self.ytop - self.ybot) * ppd))

    def px(self, x, y):
        return (x - self.lon0) * self.ppd, (self.ytop - y) * self.ppd


TIER_DEFS = [
    ('world', LONMIN, LONMAX, LATMIN, LATMAX, 32),
    ('amer', -125.0, -56.0, -12.0, 40.0, 96),
    ('korea', -242.0, -220.0, 27.0, 46.0, 96),
]


# ---------------------------------------------------------------- ruido
def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0xFFFFFF)


def value_noise(t, cell, seed, xs, ys):
    """xs: lon por columna, ys: Y por fila. Ruido de valor anclado al mundo."""
    gx = (xs - LONMIN) / cell
    gy = (YMAX - ys) / cell
    ix0, ix1 = int(math.floor(gx.min())) - 2, int(math.ceil(gx.max())) + 3
    iy0, iy1 = int(math.floor(gy.min())) - 2, int(math.ceil(gy.max())) + 3
    IX, IY = np.meshgrid(np.arange(ix0, ix1), np.arange(iy0, iy1))
    L = _hash(IX, IY, seed)
    mapx = np.broadcast_to((gx - ix0).astype(np.float32)[None, :], (len(ys), len(xs)))
    mapy = np.broadcast_to((gy - iy0).astype(np.float32)[:, None], (len(ys), len(xs)))
    return cv2.remap(L, np.ascontiguousarray(mapx), np.ascontiguousarray(mapy), cv2.INTER_CUBIC)


def fbm(t, seed, xs, ys, cells=(8, 4, 2, 1, .5, .25, .125, .0625, .03125), gain=0.55):
    acc = np.zeros((len(ys), len(xs)), np.float32)
    amp, tot = 1.0, 0.0
    for i, c in enumerate(cells):
        if c * t.ppd >= 1.5:
            acc += amp * (value_noise(t, c, seed + i * 17, xs, ys) - 0.5)
        tot += amp
        amp *= gain
    return acc / tot * 2.2 + 0.5


# ---------------------------------------------------------------- cairo helpers
def path_rings(ctx, t, rings):
    for ring in rings:
        for v in ring_variants(ring):
            px, py = t.px(v[:, 0], v[:, 1])
            ctx.move_to(px[0], py[0])
            for a, b in zip(px[1:], py[1:]):
                ctx.line_to(a, b)
            ctx.close_path()


def surf_to_np(s):
    s.flush()
    return np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), 0, (s.get_stride(), 4, 1)).copy()


def build_tier(defn):
    name, lon0, lon1, lat0, lat1, ppd = defn
    t = Tier(name, lon0, lon1, lat0, lat1, ppd)
    print('tier', name, t.w, t.h, flush=True)
    xs = lon0 + (np.arange(t.w) + 0.5) / ppd
    ys = t.ytop - (np.arange(t.h) + 0.5) / ppd
    lat_rows = np.degrees(2 * np.arctan(np.exp(np.radians(ys))) - np.pi / 2)

    # máscara de tierra
    land = read_shapes('ne_10m_land')
    lakes = read_shapes('ne_10m_lakes', lambda r: (r.get('scalerank') or 0) <= 6)
    s = cairo.ImageSurface(cairo.FORMAT_A8, t.w, t.h)
    c = cairo.Context(s)
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    for rec, rings, _ in land:
        path_rings(c, t, rings)
    c.fill()
    c.set_operator(cairo.OPERATOR_CLEAR)
    for rec, rings, _ in lakes:
        path_rings(c, t, rings)
    c.fill()
    s.flush()
    m = np.ndarray((t.h, s.get_stride()), np.uint8, s.get_data())[:, :t.w].astype(np.float32) / 255.0
    del s

    # terreno procedimental
    h = fbm(t, 11, xs, ys)
    mo = fbm(t, 23, xs, ys, cells=(16, 8, 4, 2, 1, .5, .25), gain=0.5)
    X, LATR = np.meshgrid(xs, lat_rows)
    # zonas secas: noroeste de México / suroeste EE.UU., y franja subtropical
    dry = np.exp(-(((X + 110) / 9) ** 2 + ((LATR - 29) / 7) ** 2)) * 0.9
    dry += np.exp(-(((X + 70) / 6) ** 2 + ((LATR - 11) / 2) ** 2)) * 0.25  # península de la Guajira / Paraguaná
    wet = np.clip(mo - dry + 0.15 * np.exp(-((LATR - 8) / 12) ** 2), 0, 1)
    gy, gx = np.gradient(h * 1.0)
    k = 2.6 * ppd / 32.0 ** 0.5 * 0.18
    shade = np.clip(0.97 + (-gx * 0.7 + gy * 0.7) * ppd * 0.55, 0.55, 1.45)
    veg = np.array([0.10, 0.155, 0.12], np.float32)   # verde oscuro (RGB)
    dryc = np.array([0.24, 0.215, 0.165], np.float32)  # tierra seca
    mnt = np.array([0.30, 0.30, 0.30], np.float32)
    col = veg[None, None, :] * wet[..., None] + dryc[None, None, :] * (1 - wet[..., None])
    hm = np.clip((h - 0.62) * 3, 0, 1)[..., None]
    col = col * (1 - hm) + mnt * hm
    col = col * shade[..., None] * (0.85 + 0.3 * (fbm(t, 41, xs, ys, cells=(.25, .125, .0625, .03125)) - 0.5))[..., None]
    navy = np.array([11, 31, 58], np.float32) / 255
    col = col * 0.82 + navy * 0.12

    # océano con plataforma
    ocean_mask = (m < 0.5).astype(np.uint8)
    dist = cv2.distanceTransform(ocean_mask, cv2.DIST_L2, 5) / ppd  # grados
    deep = np.array([0.012, 0.035, 0.07], np.float32)
    shelf = np.array([0.035, 0.11, 0.17], np.float32)
    f = np.exp(-dist / 0.9)[..., None] * 0.85 + np.exp(-dist / 0.15)[..., None] * 0.15
    on = (fbm(t, 77, xs, ys, cells=(4, 2, 1, .5)) - 0.5)[..., None]
    oc = deep * (1 - f) + shelf * f
    oc = oc * (1 + 0.35 * on)
    img = oc * (1 - m[..., None]) + col * m[..., None]
    del h, mo, X, LATR, wet, shade, dist, f, on, oc, col
    rgb = np.clip(img * 255, 0, 255).astype(np.uint8)
    del img
    bgra = np.empty((t.h, t.w, 4), np.uint8)
    bgra[..., 0] = rgb[..., 2]; bgra[..., 1] = rgb[..., 1]; bgra[..., 2] = rgb[..., 0]; bgra[..., 3] = 255
    del rgb

    # vectores encima: retícula, fronteras, costas, luces
    s = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_RGB24, t.w, t.h)
    c = cairo.Context(s)
    sc = ppd / 96.0
    c.set_line_width(max(0.6, 1.0 * sc ** 0.5))
    c.set_source_rgba(0.55, 0.63, 0.75, 0.07)
    for lo in range(-260, -10, 10):
        x, _ = t.px(lo, 0)
        c.move_to(x, 0); c.line_to(x, t.h)
    for la in range(-30, 70, 10):
        _, y = t.px(0, float(Y(la)))
        c.move_to(0, y); c.line_to(t.w, y)
    c.stroke()
    # costa con brillo
    for wdt, a in ((6 * sc + 2, 0.05), (3 * sc + 1, 0.09), (1.2 * max(sc, .5), 0.42)):
        c.set_line_width(wdt)
        c.set_source_rgba(0.55, 0.70, 0.86, a)
        for rec, rings, _ in land:
            path_rings(c, t, rings)
        c.stroke()
    # fronteras
    adm = read_shapes('ne_10m_admin_0_countries')
    c.set_line_width(max(0.7, 1.3 * sc ** 0.5))
    c.set_source_rgba(0.70, 0.76, 0.86, 0.30)
    c.set_dash([4 * sc + 1, 3 * sc + 1])
    for rec, rings, _ in adm:
        path_rings(c, t, rings)
    c.stroke()
    c.set_dash([])
    # lagos
    c.set_source_rgba(0.02, 0.06, 0.11, 1)
    for rec, rings, _ in lakes:
        path_rings(c, t, rings)
    c.fill()
    # luces de ciudades
    pp = read_shapes('ne_10m_populated_places_simple')
    for rec, rings, _ in pp:
        pop = float(rec.get('pop_max') or 0)
        if pop < 40000 or not len(rings) or not len(rings[0]):
            continue
        lon, lat = rings[0][0]
        x0 = float(wrap(lon))
        x, y = t.px(x0, float(Y(lat)))
        if not (-20 < x < t.w + 20 and -20 < y < t.h + 20):
            continue
        r = (0.025 + 0.07 * (pop / 1e6) ** 0.42) * ppd
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 1.0, 0.86, 0.62, 0.55)
        g.add_color_stop_rgba(0.25, 1.0, 0.72, 0.40, 0.22)
        g.add_color_stop_rgba(1, 1.0, 0.6, 0.3, 0.0)
        c.set_source(g)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.fill()
    s.flush()
    del s, c
    os.makedirs(TILES, exist_ok=True)
    np.save(f'{TILES}/{name}_0.npy', bgra)
    lvl, im = 0, bgra
    while im.shape[1] > 2500:
        lvl += 1
        im = cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
        np.save(f'{TILES}/{name}_{lvl}.npy', im)
    prev = cv2.resize(bgra, (min(3000, t.w), int(t.h * min(3000, t.w) / t.w)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{TILES}/{name}_preview.jpg', prev[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == '__main__':
    names = sys.argv[1:] or [d[0] for d in TIER_DEFS]
    for d in TIER_DEFS:
        if d[0] in names:
            build_tier(d)
