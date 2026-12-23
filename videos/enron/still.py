import sys,time; sys.path.insert(0,'/tmp/claude-0/s/393736306516/scratchpad/src')
from scenes import *
import eng
# uso: still.py ESCENA t1 t2 ...
S=[c for c in ALL if c.__name__==sys.argv[1]][0]; t0=time.time(); s=S(); print('build',round(time.time()-t0,1),flush=True)
for a in sys.argv[2:]:
    t=float(a); sh=[x[0] for x in S.shots if x[1]<=t<x[2]][0]
    eng._sm.clear(); f=round(t*24); lk=s.at(sh,(f-1)/24); eng.bpy.context.view_layer.update(); PREV.clear(); PREV[sh]=np.array(bpy.data.objects['cam'].matrix_world.inverted(),F)[:3]
    q=time.time(); im,_=render(s.at(sh,f/24),f,sh); save(ROOT+f'work/s_{t:05.2f}.png',im); print(sh,t,round(time.time()-q,2),flush=True)
