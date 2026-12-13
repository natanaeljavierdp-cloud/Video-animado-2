import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from anim import *

args = sys.argv[1:]
mode = args[0]  # 'test' lista de frames | 'range' a b
outdir = args[1]
os.makedirs(outdir, exist_ok=True)
P = build()
st = State(P)
sc = bpy.context.scene
if mode == 'test':
    frames = [int(x) for x in args[2].split(',')]
elif mode == 'range':
    frames = list(range(int(args[2]), int(args[3])))
elif mode == 'anchors':
    frames = list(range(0, NFR))
anc = {}
afile = os.path.join(outdir, 'anchors_%s.json' % (args[2] if mode != 'anchors' else 'all'))
times = []
for fi in frames:
    a = setup_frame(P, st, fi)
    anc[fi] = a
    if mode == 'anchors':
        continue
    fn = os.path.join(outdir, 'f%05d.png' % fi)
    if mode == 'range' and os.path.exists(fn):
        continue
    sc.render.filepath = fn
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    times.append(dt)
    print('FRAME', fi, '%.2f' % dt, flush=True)
json.dump(anc, open(afile, 'w'))
if times:
    print('MAX %.2f AVG %.2f' % (max(times), sum(times) / len(times)))
