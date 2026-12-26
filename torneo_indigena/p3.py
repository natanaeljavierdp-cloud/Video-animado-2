import sys,time; from ciclo import *
n=sys.argv[1]; ts=[float(x) for x in sys.argv[2].split(',')]; q=float(sys.argv[3]) if len(sys.argv)>3 else .5; spp=int(sys.argv[4]) if len(sys.argv)>4 else 16
t0=time.time(); E=Real(aa='OFF'); E.pueblo3(n,len(sys.argv)<6); motor(spp,(int(1080*q),int(1920*q))); print('monta',round(time.time()-t0,1),flush=True)
for i,v in enumerate(ts):
    t0=time.time(); E.coloca(G.T0[n]+v); bpy.context.scene.render.filepath=f'/tmp/w/p3_{n}{i}.exr'; t1=time.time(); bpy.ops.render.render(write_still=True); print(v,'coloca',round(t1-t0,1),'render',round(time.time()-t1,1),flush=True); jpg(f'/tmp/w/p3_{n}{i}.exr',f'/tmp/w/p3_{n}{i}.jpg',HORA[n].get('exp',0))
