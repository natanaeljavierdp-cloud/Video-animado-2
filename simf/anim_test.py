import sys
sys.argv=['x']
exec(open('scene.py').read().replace("if __name__ == '__main__':\n    main()",""))
import time
def h(scene, *a):
    update(scene.frame_current / FPS)
bpy.app.handlers.frame_change_pre.append(h)
f0=int(os.environ['F0']); f1=int(os.environ['F1'])
sc.frame_start=f0; sc.frame_end=f1
sc.render.filepath=os.environ.get('OUT','/tmp/at/')+'f'
sc.render.use_lock_interface=True
sc.render.use_overwrite=False
t=time.time()
bpy.ops.render.render(animation=True)
print('ANIM',f1-f0+1,time.time()-t)
