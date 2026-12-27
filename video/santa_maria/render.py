"""Render por partes: render.py A|B paso resto [muestras] [lista]. Escribe EXR y salta los ya hechos."""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,scene
tk,step,rem=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);smp=int(sys.argv[4]) if len(sys.argv)>4 else 64
out=os.environ['OUT'];os.makedirs(out,exist_ok=True);t=time.time();scene.build(tk,True);scene.settings(True,smp);s=bpy.context.scene
s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16';s.render.image_settings.exr_codec='DWAA'
print('build',time.time()-t,flush=True)
fr=[int(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else [f for f in range(scene.CFG[tk]['f0'],scene.CFG[tk]['f1']) if f%step==rem]
# primero uno de cada 16, luego se rellenan los huecos: permite revisar pronto
if len(sys.argv)<=5: fr.sort(key=lambda f:(0 if f%16<2 else 1 if f%8<2 else 2,f))
import gpu
for f in fr:
    p=f'{out}/f{f:04d}.exr'
    if os.path.exists(p): continue
    t=time.time();s.frame_set(f);s.render.filepath=f'{out}/tmp_{tk}{rem}_{f:04d}.exr';bpy.ops.render.render(write_still=True);os.rename(s.render.filepath,p)
    print(f,round(time.time()-t,1),'GPU:',gpu.platform.renderer_get(),flush=True)
print('FIN',flush=True)
