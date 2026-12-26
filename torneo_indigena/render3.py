"""render reanudable: ./r.sh render3.py i0 i1 [escala] [muestras] [salto]. Un solo proceso a la vez"""
import sys,time; from ciclo import *
import hora
i0,i1=int(sys.argv[1]),int(sys.argv[2]); q=float(sys.argv[3]) if len(sys.argv)>3 else 1.; spp=int(sys.argv[4]) if len(sys.argv)>4 else 10; sal=int(sys.argv[5]) if len(sys.argv)>5 else 1
F3=os.environ.get('F3','/tmp/w/f3/'); os.makedirs(F3,exist_ok=True); E=Real(aa='OFF'); lim=time.time()+float(os.environ.get('LIM','6600')); ult=None; hechos=0; t0=time.time()
MON=dict(duelo=E.duelo3,america=E.tierra3,cuadro=E.cuadro3)
def guarda(fn,**me):
    f=OpenEXR.File('/dev/shm/r3.exr'); c=v=None
    for p in f.parts:
        for k,ch in p.channels.items():
            if 'Combined' in k: c=ch.pixels[...,:3].astype(np.float32)
            if 'Depth' in k: v=ch.pixels
    c=np.clip(np.nan_to_num(c),0,200).astype(np.float16); OpenEXR.File({'type':OpenEXR.scanlineimage,'compression':OpenEXR.DWAA_COMPRESSION,'dwaCompressionLevel':25.},{'RGB':np.ascontiguousarray(c)}).write(fn+'.t.exr'); os.replace(fn+'.t.exr',fn+'.exr'); np.savez_compressed(fn+'.t.npz',z=np.minimum(v,6.4e4).astype(np.float16),**me); os.replace(fn+'.t.npz',fn+'.npz')
for i in range(i0,i1,sal):
    fn=f'{F3}{i:05d}'; t=i/24; n,a,b=G.esc(t)
    if os.path.exists(fn+'.npz') or n=='final' and t>G.T_LOGO+.6: continue
    if time.time()>lim: print('LIMITE',flush=True); break
    if n!=E.act:
        tm=time.time(); (MON[n]() if n in MON else E.plaza3(n) if n in('fila','final') else E.pueblo3(n)); E.act=n; motor(spp,(int(1080*q),int(1920*q))); ult=None; print('monta',n,round(time.time()-tm),flush=True)
    dd=OBT/24; me={}
    if n in G.T0:
        if ult!=i-1: [E.g.update(t-k/24) for k in (4,3,2,1)]
        arm=[o.obj for o in E.g.armas]; E.g.update(t-dd); E.g.p.pose; V0=verts(E.g.objs(),arm); M=E.coloca(t); V=verts(E.g.objs(),arm); fv=G.CAM[n](t)[2]; per=E.g.p; H=per.B.head; ch=lambda b,q_:per.X[b]+per.Rb[b]@(np.asarray(q_,float)-H[b]); oro=np.array([ch('spine_03',(0,-.17,1.275)),ch('head',(0,-.17,H['head'][2]+.12))]); me=dict(lo=V.min(0),hi=V.max(0),pos=np.asarray(per.pose['pos'],float),mv=campo(V0,V,G.CAM[n](t-dd),M,fv),oro=oro)
    elif n=='duelo': [E.duelo_pon(t-k/24) for k in ((4,3,2,1) if ult!=i-1 else ())]; E.duelo_pon(t); fv=G.CAM[n](t)[2]; M=mirada(*G.CAM[n](t)); me=dict(lo=np.array([-2.6,-1.2,-.05]),hi=np.array([2.6,1.2,2.9]))
    elif n=='america': M,fv=E.tierra_pon(t)
    elif n=='cuadro': M=E.cuadro_pon(t); fv=G.CAM[n](t)[2]
    else:
        if ult!=i-1: [g.update(t-k/24) for k in (4,3,2,1) for g in E.gs]
        M=E.grupo_pon(t); fv=G.CAM[n](t)[2]; me=dict(lo=np.array([-5.8,-.9,0]),hi=np.array([5.8,.9,2.9]) if n=='fila' else np.array([5.8,3.2,3.9]),pos=np.array([0,0,0.]))
    ult=i; s=bpy.context.scene; s.cycles.seed=i; s.render.image_settings.media_type='MULTI_LAYER_IMAGE'; s.render.image_settings.file_format='OPEN_EXR_MULTILAYER'; s.render.filepath='/dev/shm/r3.exr'; tr=time.time(); bpy.ops.render.render(write_still=True); guarda(fn,cam=np.array(M),fov=fv,t=t,**me); hechos+=1; print(i,n,'render',round(time.time()-tr,1),'media',round((time.time()-t0)/hechos,1),flush=True)
print('FIN',i0,i1,hechos,flush=True)
