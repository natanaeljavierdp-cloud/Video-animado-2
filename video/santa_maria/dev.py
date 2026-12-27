"""Prueba local a baja resolucion: dev.py A 0,96 [escala%] [muestras]"""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,scene
t=time.time();tk=sys.argv[1];scene.build(tk,quality=False,ocean_res=16);print('built',time.time()-t)
s=bpy.context.scene;s.render.resolution_percentage=int(sys.argv[3]) if len(sys.argv)>3 else 30;s.eevee.taa_render_samples=int(sys.argv[4]) if len(sys.argv)>4 else 8
s.render.use_motion_blur=False
s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='16'
out=os.environ.get('OUT','/tmp')
for f in map(int,sys.argv[2].split(',')):
    s.frame_set(f);s.render.filepath=f'{out}/d{f:04d}.exr';bpy.ops.render.render(write_still=True);print(f,time.time()-t,flush=True)
