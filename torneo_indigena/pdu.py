import sys,time; from ciclo import *
ts=[float(x) for x in sys.argv[1].split(',')]; q=float(sys.argv[2]); t0=time.time(); E=Real(aa='OFF'); E.duelo3(); motor(int(sys.argv[3]),(int(1080*q),int(1920*q))); print('monta',round(time.time()-t0,1),flush=True); ims=[]
for i,t in enumerate(ts):
    [E.duelo_pon(t-k/24) for k in (3,2,1,0)]; bpy.context.scene.render.filepath='/tmp/w/pdu.exr'; t1=time.time(); bpy.ops.render.render(write_still=True); print(t,round(time.time()-t1,1),flush=True); jpg('/tmp/w/pdu.exr','/tmp/w/pdu.jpg',.9); ims.append(cv2.imread('/tmp/w/pdu.jpg'))
cv2.imwrite('/tmp/w/du.jpg',np.hstack(ims))
