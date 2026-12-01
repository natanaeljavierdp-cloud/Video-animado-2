import sys,time
sys.argv=['x']
exec(open('scene.py').read().replace("if __name__ == '__main__':\n    main()",""))
import os
out=sys_out='/tmp/rt'
os.makedirs(out,exist_ok=True)
for tt in [float(x) for x in os.environ['TT'].split(',')]:
    t0=time.time(); update(tt); sc.render.filepath=f'{out}/t{tt:05.1f}.png'; bpy.ops.render.render(write_still=True); print('T',tt,round(time.time()-t0,2),flush=True)
