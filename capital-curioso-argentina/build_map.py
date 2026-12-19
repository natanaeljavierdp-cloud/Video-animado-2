"""Construye el lienzo de mapa satelital oscuro (equirectangular) + máscaras de países.
Uso: python3 build_map.py <dir_descargas> <dir_salida>
"""
import json, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
Image.MAX_IMAGE_PIXELS = None

LON0, LON1, LAT0, LAT1, PPD = -170.0, 62.0, 80.0, -60.0, 30
W, H = int((LON1 - LON0) * PPD), int((LAT0 - LAT1) * PPD)


def xy(lon, lat):
    return ((lon - LON0) * PPD, (LAT0 - lat) * PPD)


# --- satélite ---
sat = Image.open(os.path.join(DL, "earth-blue-marble.jpg")).convert("RGB")
sw, sh = sat.size
box = ((LON0 + 180) * sw / 360, (90 - LAT0) * sh / 180, (LON1 + 180) * sw / 360, (90 - LAT1) * sh / 180)
crop = sat.resize((W, H), Image.LANCZOS, box=box)
a = np.asarray(crop).astype(np.float32) / 255.0
lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
# gradación: desaturar, oscurecer y teñir a azul marino
gray = lum[..., None]
a = gray * 0.55 + a * 0.45
navy = np.array([11, 31, 58], np.float32) / 255.0
a = a ** 1.25 * 0.62
a = a * 0.75 + navy * 0.55 * (1 - lum[..., None])
# luces nocturnas muy sutiles
night = Image.open(os.path.join(DL, "earth-night.jpg")).convert("L").resize((W, H), Image.LANCZOS, box=box)
n = np.asarray(night).astype(np.float32) / 255.0
n = np.clip((n - 0.25) * 1.6, 0, 1) ** 1.5
a += n[..., None] * np.array([0.55, 0.62, 0.75], np.float32) * 0.18
a = np.clip(a, 0, 1)
base = Image.fromarray((a * 255).astype(np.uint8))

# --- vectores ---
gj = json.load(open(os.path.join(DL, "countries.geojson")))


def rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    return geom["coordinates"]


lines = Image.new("L", (W, H), 0)
ld = ImageDraw.Draw(lines)
# retícula
grid = Image.new("L", (W, H), 0)
gd = ImageDraw.Draw(grid)
for lon in range(-170, 61, 10):
    x, _ = xy(lon, 0)
    gd.line([(x, 0), (x, H)], fill=255, width=1)
for lat in range(-60, 81, 10):
    _, y = xy(0, lat)
    gd.line([(0, y), (W, y)], fill=255, width=1)

masks = {k: Image.new("L", (W, H), 0) for k in ["ARG", "MEX", "EGY", "CHE"]}
centroids = {}
for f in gj["features"]:
    p = f["properties"]
    code = p.get("ADM0_A3") or p.get("ISO_A3")
    for poly in rings(f["geometry"]):
        outer = [xy(*c[:2]) for c in poly[0]]
        if len(outer) > 2:
            ld.line(outer + [outer[0]], fill=255, width=2)
            if code in masks:
                ImageDraw.Draw(masks[code]).polygon(outer, fill=255)
                for hole in poly[1:]:
                    ImageDraw.Draw(masks[code]).polygon([xy(*c[:2]) for c in hole], fill=0)

L = np.asarray(lines).astype(np.float32) / 255.0
G = np.asarray(grid).astype(np.float32) / 255.0
b = np.asarray(base).astype(np.float32) / 255.0
border_col = np.array([0.62, 0.70, 0.82], np.float32)
b = b * (1 - G[..., None] * 0.10) + G[..., None] * border_col * 0.10
b = b * (1 - L[..., None] * 0.45) + L[..., None] * border_col * 0.45
Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "map.png"))
for k, m in masks.items():
    m.save(os.path.join(OUT, f"mask_{k}.png"))
    ys, xs = np.nonzero(np.asarray(m))
    print(k, "bbox", xs.min(), ys.min(), xs.max(), ys.max())
json.dump({"LON0": LON0, "LAT0": LAT0, "PPD": PPD, "W": W, "H": H}, open(os.path.join(OUT, "map.json"), "w"))
print("ok", W, H)
