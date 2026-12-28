"""blender -b -P render.py -- mundo salida escala muestras f0,f1,f2 | a-b[:paso]"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,lib,sets,gpu
a=sys.argv[sys.argv.index('--')+1:]; w,outd,scale,smp,fr=a[0],a[1],int(a[2]),int(a[3]),a[4]
lib.reset(); t0=time.time(); r=sets.WORLDS[w](); up=r[0] if isinstance(r,tuple) else r; s=bpy.context.scene; s.render.resolution_percentage=scale; s.eevee.taa_render_samples=smp; os.makedirs(outd,exist_ok=True)
print('BUILD',round(time.time()-t0,1),flush=True)
if '-' in fr: q=fr.split(':'); x,y=q[0].split('-'); F=range(int(x),int(y)+1,int(q[1]) if len(q)>1 else 1)
else: F=[float(x) for x in fr.split(',')]
if os.environ.get('PART'): i,n=map(int,os.environ['PART'].split('/')); F=list(F)[i::n]
F=list(F)
for f in F[:1]*2:   # calentamiento: el primer cuadro sale sin texturas ni sombreadores
    up(f/24.0) if w!='test' else up(f); s.render.filepath='/tmp/cal%d.png'%os.getpid(); bpy.ops.render.render(write_still=True)
for f in F:
    p=f'{outd}/{int(f):05d}.png'
    if os.path.exists(p) and os.path.getsize(p)>1000 and not os.environ.get('FORCE'): continue
    t0=time.time(); up(f if w=='test' else f/24.0); s.render.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p); print('F',int(f),round(time.time()-t0,2),flush=True)
print('GPU',gpu.platform.vendor_get(),gpu.platform.renderer_get(),flush=True)
