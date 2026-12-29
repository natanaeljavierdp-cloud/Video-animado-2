"comprueba que cada escena se construye y anima, sin renderizar: blender -b -P chk.py -- s1 s3 ..."
import sys,os,time,traceback; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,lib,plan,importlib
for n in sys.argv[sys.argv.index('--')+1:]:
    t=time.time()
    try:
        m=importlib.import_module(n); up=m.build(); a,b=plan.span(n); t1=time.time()
        for f in(a,(a+b)//2,b): x=f/plan.FPS; bpy.context.scene.frame_set(f); up(x); [h(x) for h in lib.HAND]
        print('OK',n,a,b,'constr',round(t1-t,1),'obj',len(bpy.data.objects),'cara',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'),'t/cuadro',round((time.time()-t1)/3,2),flush=True)
    except Exception: print('MAL',n,traceback.format_exc()[-330:],flush=True)
