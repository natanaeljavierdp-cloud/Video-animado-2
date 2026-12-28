import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,lib,sets; from mathutils import Vector; from bpy_extras.object_utils import world_to_camera_view as wv
R=[]
for w in ('terraza','mapa','puchero','campo'):
    lib.reset(); lib._m.clear(); up=sets.WORLDS[w](); s=bpy.context.scene; lib.Movers.set=lambda *a,**k:None
    for tx,fn,a,b in up.labels:
        P={}
        for f in range(int(a*24),int(b*24)+2): up(f/24); bpy.context.view_layer.update(); c=wv(s,up.cam.o,Vector([float(x) for x in fn(f/24)])); P[f]=[round(c.x*1080,1),round((1-c.y)*1920,1)]
        R.append(dict(t=tx,a=a,b=b,p=P)); print('L',tx,P[min(P)],P[max(P)])
json.dump(R,open(sys.argv[-1],'w'),ensure_ascii=False)
