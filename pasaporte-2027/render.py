# blender -b --python render.py -- escena [--check] [--frames a,b,c | --range a b] [--scale .5] [--spp 64] [--out dir] [--mod i/n]
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
a=sys.argv[sys.argv.index('--')+1:]; 
from scenes import *
def opt(k,d=None): return a[a.index(k)+1] if k in a else d
n=a[0]; fn,t0,t1=SC[n]; f0,f1=round(t0*FPS),round(t1*FPS); reset(); random.seed(1); T=time.time()
B,upd=fn(WD); B.run(upd,t0,t1); k=float(opt('--scale',1)); setup(int(1080*k),int(1920*k),int(opt('--spp',64)),'--nomb' not in a); print(n,'montada',round(time.time()-T,1),'s objetos',len(bpy.data.objects),'cuadros',f0,f1,flush=True)
if '--check' in a:
    from bpy_extras.object_utils import world_to_camera_view as w2c
    for f in np.linspace(f0,f1,6).astype(int):
        S().frame_set(int(f)); bpy.context.view_layer.update(); c=S().camera; r=[]
        for o in bpy.data.objects:
            if o.name.startswith(('P_','avion','F_')) and not any(x.hide_render for x in o.children_recursive[:1]): p=w2c(S(),c,o.matrix_world.translation); r.append(f'{o.name}:{p.x:.2f},{1-p.y:.2f},{p.z:.1f}')
        print(f,[round(x,2) for x in c.location],' '.join(r[:9]))
    sys.exit()
out=opt('--out','out'); os.makedirs(out,exist_ok=True)
fr=[int(x) for x in opt('--frames').split(',')] if '--frames' in a else list(range(f0,f1+1))
if '--n' in a: fr=[int(x) for x in np.linspace(f0,f1,int(opt('--n'))+2)[1:-1]]
if '--step' in a: fr=fr[::int(opt('--step'))]
for f in fr:
    p=f'{out}/{n}_{f:05d}.png'
    if os.path.exists(p) and os.path.getsize(p)>1000: continue
    t=time.time(); S().frame_set(f); S().render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p); print(f'@@ {n} {f} {time.time()-t:.2f}s',flush=True)
