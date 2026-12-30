"""blender -b -P render.py -- escena salida escala muestras cuadros   (cuadros: a-b[:paso] o lista; indices globales a 24 fps)"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,lib,importlib,gpu
a=sys.argv[sys.argv.index('--')+1:]; name,outd,scale,smp,fr=a[0],a[1],int(a[2]),int(a[3]),a[4]
t0=time.time(); up=(importlib.import_module(name).build if not name.startswith('s') else getattr(importlib.import_module('shots'),name))(); s=bpy.context.scene; s.render.resolution_percentage=scale; s.eevee.taa_render_samples=smp; os.makedirs(outd,exist_ok=True)
if os.environ.get('NORT'): s.eevee.use_raytracing=False
if '-' in fr: q=fr.split(':'); x,y=q[0].split('-'); F=range(int(x),int(y)+1,int(q[1]) if len(q)>1 else 1)
else: F=[int(x) for x in fr.split(',')]
if os.environ.get('PART'): i,n=map(int,os.environ['PART'].split('/')); F=list(F)[i::n]
print('BUILD',name,round(time.time()-t0,1),flush=True)
for k,f in enumerate(F):
    p=f'{outd}/{f:05d}.png'
    if os.path.exists(p) and os.path.getsize(p)>1000 and not os.environ.get('FORCE'): continue
    t=f/lib.FPS; t1=time.time(); s.frame_set(f); up(t); [h(t) for h in lib.HAND]
    if getattr(lib,'SUN',None) is not None:
        import json; from bpy_extras.object_utils import world_to_camera_view as wv; from mathutils import Vector; bpy.context.view_layer.update(); c=s.camera; w=wv(s,c,c.location+Vector(tuple(lib.SUN))*1000); json.dump([w.x,1-w.y,w.z],open(f'{outd}/{f:05d}.json','w'))
    if k==0 and not os.environ.get('NOWARM'): s.render.filepath='/tmp/warm%d.png'%os.getpid(); bpy.ops.render.render(write_still=True)
    s.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p)
    if k==0: print('GPU',gpu.platform.vendor_get(),gpu.platform.renderer_get(),flush=True)
    print('F',f,round(time.time()-t1,2),flush=True)
