"""Capital Curioso - mapa base oscuro con relieve (texturas pre-renderizadas).
Proyeccion Mercator: x = lon (grados), y = merc(lat) en "grados equivalentes".
"""
import json, math, sys
import numpy as np, cv2

GEO = sys.argv[1]   # carpeta con countries.json
OUT = sys.argv[2]

def merc(lat):
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(np.clip(lat, -85, 85)) / 2)))

def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 982451653) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def vnoise(x, y, seed):
    ix = np.floor(x).astype(np.int64); iy = np.floor(y).astype(np.int64)
    fx = x - ix; fy = y - iy
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = hash2(ix, iy, seed); b = hash2(ix + 1, iy, seed)
    c = hash2(ix, iy + 1, seed); d = hash2(ix + 1, iy + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(x, y, oct=6, base=0.35, seed=1):
    s = np.zeros_like(x, dtype=np.float32); amp = 1.0; f = base; tot = 0
    for o in range(oct):
        ang = 0.7 + o * 1.13; ca, sa = math.cos(ang), math.sin(ang)
        xr = (x * ca - y * sa) * f + o * 13.7; yr = (x * sa + y * ca) * f - o * 7.3
        n = vnoise(xr, yr, seed + o * 17).astype(np.float32)
        n = 1 - np.abs(n * 2 - 1)  # ridged
        s += amp * n * n; tot += amp; amp *= 0.5; f *= 2.05
    return s / tot

# cordilleras aproximadas (lon, lat) para dar relieve creible
RANGES = [
    ([(-152, 61), (-140, 60), (-130, 57), (-124, 52), (-118, 47), (-112, 43), (-107, 38), (-106, 33)], 4.5, 1.0),
    ([(-122, 48), (-121, 42), (-119, 37), (-117, 34)], 2.0, 0.8),
    ([(-112, 31), (-108, 27), (-105, 23), (-103, 20.5)], 2.4, 0.9),   # Sierra Madre Occ.
    ([(-102, 28), (-100, 24.5), (-98.5, 21.5), (-97, 19)], 1.8, 0.75),  # Sierra Madre Or.
    ([(-104, 19.5), (-100, 19.2), (-97, 18.8)], 1.5, 0.9),             # Eje Neovolcanico
    ([(-99, 17.5), (-96, 16.8), (-93, 16)], 1.4, 0.6),
    ([(-84, 35.5), (-80, 37.5), (-77, 40), (-73, 43)], 2.0, 0.45),      # Apalaches
    ([(-78, 8), (-76, 3), (-78, -3), (-76, -12), (-70, -18), (-69, -30), (-71, -42)], 2.5, 1.0),
    ([(-91, 15.5), (-87, 14), (-84, 11)], 1.4, 0.6),
    ([(70, 35), (80, 32), (90, 29), (98, 28)], 4.0, 1.0),
    ([(5, 45.5), (10, 46.5), (14, 47)], 1.6, 0.8),
    ([(-8, 31.5), (0, 33), (6, 35)], 1.6, 0.6),
    ([(40, 40), (48, 36), (55, 33), (60, 31)], 3.0, 0.7),
    ([(36, 5), (38, 10), (40, 13)], 2.5, 0.6),
]

def seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
    return np.hypot(px - ax - t * vx, py - ay - t * vy)

def build(name, lon0, lon1, lat0, lat1, ppd):
    y0, y1 = float(merc(lat0)), float(merc(lat1))
    W = int((lon1 - lon0) * ppd); H = int((y1 - y0) * ppd)
    print(name, W, H, flush=True)
    feats = json.load(open(f"{GEO}/countries.json"))["features"]
    def to_px(coords):
        c = np.asarray(coords, dtype=np.float64)
        x = (c[:, 0] - lon0) * ppd; y = (y1 - merc(c[:, 1])) * ppd
        return np.round(np.stack([x, y], 1) * 4).astype(np.int32)  # shift=2
    land = np.zeros((H, W), np.uint8); us = land.copy(); mx = land.copy(); borders = land.copy()
    for f in feats:
        g = f["geometry"]
        if g is None: continue
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        fid = str(f.get("id"))
        for p in polys:
            rings = [to_px(r) for r in p]
            # evitar poligonos que cruzan el antimeridiano
            rings = [r for r in rings if np.ptp(r[:, 0]) < W * 4 * 0.9]
            if not rings: continue
            cv2.fillPoly(land, rings, 255, cv2.LINE_AA, 2)
            if fid == "840": cv2.fillPoly(us, rings, 255, cv2.LINE_AA, 2)
            if fid == "484": cv2.fillPoly(mx, rings, 255, cv2.LINE_AA, 2)
            cv2.polylines(borders, rings, True, 255, max(1, int(ppd / 25)), cv2.LINE_AA, 2)
    # coordenadas mundo de cada pixel
    xs = lon0 + (np.arange(W, dtype=np.float32) + 0.5) / ppd
    ys = y1 - (np.arange(H, dtype=np.float32) + 0.5) / ppd
    height = np.zeros((H, W), np.float32)
    CH = 512
    for r0 in range(0, H, CH):
        X, Y = np.meshgrid(xs, ys[r0:r0 + CH])
        n = fbm(X, Y, oct=7, base=0.6, seed=3)
        ridge = np.zeros_like(X)
        for pts, width, amp in RANGES:
            d = np.full_like(X, 1e9)
            for (a, b) in zip(pts[:-1], pts[1:]):
                ax, ay = a[0], float(merc(a[1])); bx, by = b[0], float(merc(b[1]))
                d = np.minimum(d, seg_dist(X, Y, ax, ay, bx, by))
            ridge = np.maximum(ridge, amp * np.exp(-(d / width) ** 2))
        height[r0:r0 + CH] = n * (0.05 + 1.7 * ridge ** 1.2) + 0.18 * fbm(X, Y, 4, 0.15, 9)
    landf = land.astype(np.float32) / 255
    # costas suaves: el relieve baja hacia la costa
    dist = cv2.distanceTransform((land > 127).astype(np.uint8), cv2.DIST_L2, 5) / ppd
    height *= np.clip(dist / 1.2, 0, 1) ** 0.5
    # hillshade
    gy, gx = np.gradient(height * ppd * 0.9)
    az, alt = math.radians(315), math.radians(40)
    sl = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    asp = np.arctan2(-gx, gy)
    shade = np.sin(alt) * np.sin(sl) + np.cos(alt) * np.cos(sl) * np.cos(az - asp)
    shade = np.clip(shade, 0, 1).astype(np.float32)
    # color de tierra: gris / marron segun ruido
    X, Y = None, None
    tint = np.zeros((H, W), np.float32)
    for r0 in range(0, H, CH):
        Xc, Yc = np.meshgrid(xs, ys[r0:r0 + CH])
        tint[r0:r0 + CH] = vnoise(Xc * 0.12, Yc * 0.12, 77) * 0.6 + vnoise(Xc * 0.5, Yc * 0.5, 78) * 0.4
    gray = np.array([0.30, 0.31, 0.31], np.float32)     # RGB
    brown = np.array([0.36, 0.29, 0.22], np.float32)
    darkb = np.array([0.20, 0.17, 0.14], np.float32)
    t = np.clip((tint - 0.35) * 2.2, 0, 1)[..., None]
    base = gray * (1 - t) + brown * t
    base = base * (1 - 0.35 * np.clip(height[..., None] * 1.5, 0, 1)) + darkb * 0.35 * np.clip(height[..., None] * 1.5, 0, 1)
    lit = base * (0.45 + 0.95 * shade[..., None])
    # oceano azul petroleo casi negro + plataforma continental
    odist = cv2.distanceTransform((land < 128).astype(np.uint8), cv2.DIST_L2, 5) / ppd
    shelf = np.exp(-odist / 1.6)[..., None]
    ocean = np.array([0.020, 0.058, 0.070], np.float32) + np.array([0.02, 0.06, 0.068], np.float32) * shelf
    on = np.zeros((H, W), np.float32)
    for r0 in range(0, H, CH):
        Xc, Yc = np.meshgrid(xs, ys[r0:r0 + CH])
        on[r0:r0 + CH] = vnoise(Xc * 0.25, Yc * 0.25, 5)
    ocean = ocean * (0.85 + 0.3 * on[..., None])
    col = ocean * (1 - landf[..., None]) + lit * landf[..., None]
    # fronteras sutiles
    bf = (borders.astype(np.float32) / 255 * landf)[..., None]
    col = col * (1 - 0.45 * bf) + np.array([0.55, 0.55, 0.52], np.float32) * 0.45 * bf * 0.5
    col8 = np.clip(col * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(f"{OUT}/{name}_color.png", cv2.cvtColor(col8, cv2.COLOR_RGB2BGR))
    cv2.imwrite(f"{OUT}/{name}_shade.png", (shade * 255).astype(np.uint8))
    cv2.imwrite(f"{OUT}/{name}_us.png", us)
    cv2.imwrite(f"{OUT}/{name}_mx.png", mx)
    json.dump(dict(lon0=lon0, y1=y1, ppd=ppd, W=W, H=H), open(f"{OUT}/{name}.json", "w"))

if __name__ == "__main__":
    build("world", -180, 180, -62, 82, 14)
    build("region", -175, -25, -8, 78, 52)
