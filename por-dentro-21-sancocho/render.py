"""blender -b --python render.py -- MUNDO SALIDA [--t 1.2,3.4] [--n 32] [--ancl f.json] [--n10]"""
import sys,os,time,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy; ar=sys.argv[sys.argv.index('--')+1:]; W,OUT=ar[:2]; op=lambda k,d=None:ar[ar.index(k)+1] if k in ar else d
bpy.ops.wm.read_homefile(use_empty=True); T0=time.time()
from scenes import *
FPS=24; f,seg=WORLDS[W]; sc=bpy.context.scene; f(); cam=camera()
sc.render.engine='BLENDER_EEVEE_NEXT'; e=sc.eevee; N=int(op('--n','40')); e.taa_render_samples=N; e.use_raytracing=True; e.ray_tracing_options.resolution_scale='2'; e.ray_tracing_options.trace_max_roughness=.45; e.fast_gi_method='GLOBAL_ILLUMINATION'; e.shadow_ray_count=2; e.shadow_step_count=6; e.use_shadow_jitter_viewport=False; e.shadow_resolution_scale=1; e.shadow_pool_size='1024'
r=sc.render; r.resolution_x,r.resolution_y=(960,1200) if W=='foto' else (1080,1920); r.resolution_percentage=100; r.fps=FPS; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=20; r.use_persistent_data=True; r.film_transparent=False; r.dither_intensity=1
sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.look='None'; sc.view_settings.exposure=float(op('--ev','.22'))
fr=[i for a,b in seg for i in range(round(a*FPS),round(b*FPS))]
if op('--t'): fr=[round(float(x)*FPS) for x in op('--t').split(',')]
print('MUNDO',W,'listo en %.1fs'%(time.time()-T0),'objetos',len(sc.objects),'anim',len(ANIM),flush=True)
if op('--ancl'):
    from bpy_extras.object_utils import world_to_camera_view as wc
    d={}
    for i in fr:
        step(i/FPS); d[i]={k:[round(v,4) for v in wc(sc,cam,g())] for k,g in ANCH.items()}
    json.dump(d,open(op('--ancl'),'w'))
elif op('--malla'): # comprobación sin render: exporta triángulos visibles
    dg=bpy.context.evaluated_depsgraph_get
    for i in fr:
        step(i/FPS); D=dg(); V=[];Fa=[];C=[];n=0
        for o in sc.objects:
            if o.hide_render or o.type not in('MESH','FONT'): continue
            ev=o.evaluated_get(D); me=ev.to_mesh(); me.calc_loop_triangles(); k=len(me.vertices)
            if not k: continue
            co=np.empty(k*3,'f'); me.vertices.foreach_get('co',co); mw=np.array(o.matrix_world); co=co.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]; tr=np.empty(len(me.loop_triangles)*3,'i'); me.loop_triangles.foreach_get('vertices',tr); m=o.material_slots[0].material if o.material_slots else None; c=np.full((k,3),.5)
            if m and m.name.startswith(('vapor','fuego','burb')): continue
            if m and m.node_tree and 'Principled BSDF' in m.node_tree.nodes: c[:]=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]
            a=me.color_attributes.get('Col')
            if a: q=np.empty(k*4,'f'); a.data.foreach_get('color',q); c=q.reshape(-1,4)[:,:3]
            V.append(co);Fa.append(tr.reshape(-1,3)+n);C.append(c);n+=k
        cm=np.array(cam.matrix_world); np.savez(f'{OUT}/{W}_{i/FPS:.2f}.npz',v=np.concatenate(V),f=np.concatenate(Fa),c=np.concatenate(C),cam=cm,lens=cam.data.lens); print('MALLA',i,n,flush=True)
else:
    os.makedirs(OUT,exist_ok=True)
    if '--gpu' in ar:
        import gpu; print('GPU',gpu.platform.vendor_get(),gpu.platform.renderer_get(),gpu.platform.version_get(),flush=True)
    for i in fr:
        p=f'{OUT}/{i:05d}.png'
        if os.path.exists(p) and os.path.getsize(p)>1000 and '--t' not in ar: continue
        t=time.time(); step(i/FPS); t1=time.time(); r.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.png',p); print('F',i,'anim %.2f total %.2f'%(t1-t,time.time()-t),flush=True)
print('FIN',W,'%.1fs'%(time.time()-T0),flush=True)
