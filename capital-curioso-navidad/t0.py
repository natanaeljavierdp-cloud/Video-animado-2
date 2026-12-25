import bpy,time,sys
s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1080;s.render.resolution_y=1920
s.render.filepath=sys.argv[-1]
for i in range(3):
  t=time.time();s.frame_set(i+1);bpy.ops.render.render(write_still=True);print('T',time.time()-t)
