"""uso: render.py stills t1 t2 ... | render.py seg i n | render.py final"""
import sys, subprocess, numpy as np, skia, scenes, gfx
from timing import *
from PIL import Image
gfx.assets(); gfx.build_subs()
surf = skia.Surface.MakeRasterN32Premul(1080, 1920)
def draw(t):
    c = surf.getCanvas(); c.resetMatrix(); c.clear(0xFF000000); scenes.frame(c, t); return surf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
r = np.random.default_rng(5); GR = [(r.standard_normal((1920, 1080, 1)) * 1.1).round().clip(-3, 3).astype(np.int16) for _ in range(7)]   # grano mínimo: evita bandas
NF = round(T["end"] * FPS)
if __name__ == "__main__":
    m = sys.argv[1]
    if m == "stills":
        ts = [float(x) for x in sys.argv[3:]]; ims = [Image.fromarray(draw(t)).resize((540, 960), Image.LANCZOS) for t in ts]
        n = 4; o = Image.new("RGB", (540*n, 960*((len(ims)+n-1)//n)))
        for i, im in enumerate(ims): o.paste(im, (540*(i % n), 960*(i//n)))
        o.save(sys.argv[2])
    if m == "seg":
        i, n = int(sys.argv[2]), int(sys.argv[3]); a, b = NF*i//n, NF*(i+1)//n
        p = subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r {FPS} -i - -c:v libx264rgb -qp 0 -preset ultrafast -threads 1 {WORK}/seg{i}.mkv".split(), stdin=subprocess.PIPE)
        for f in range(a, b): p.stdin.write((draw(f / FPS).astype(np.int16) + GR[f % 7]).clip(0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); sys.exit(p.wait())
