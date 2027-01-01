"""Hornea el velero de Poly Haven (ship_pinnace, CC0) a una malla fija con velas desplegadas. blender -b --python barco.py -- ASSETS SALIDA"""
import bpy,sys
A,OUT=sys.argv[sys.argv.index('--')+1:][:2]; bpy.ops.wm.open_mainfile(filepath=f'{A}/m/ship_pinnace/ship_pinnace.blend'); vl=bpy.context.view_layer
def lc(c):
    c.exclude=False; c.hide_viewport=False
    for k in c.children: lc(k)
lc(vl.layer_collection)
use=[]
for o in list(bpy.data.objects):
    o.hide_viewport=False
    if o.type=='MESH' and o.name.lower().startswith('geo_') and len(o.data.polygons):
        n=o.name.lower()
        if 'sails' in n and n.endswith('_top'): continue
        if 'rigging' in n and n.endswith('_down'): continue
        use.append(o)
for o in use: o.hide_set(False); o.hide_render=False
MP={'sails_fore_topgallant_down':'sails_fore_topgallant_top','sails_fore_topsail_down':'sails_fore_topsail_top','sails_forecourse_down':'sails_forecourse_top','sails_main_course_down':'sailsmain_course_top','sails_main_down':'sails_main_top','sails_main_top_gallant_down':'sails_main_top_gallant_top','sails_mizzen_course_down':'sails_mizzen_course_top','sails_mizzen_topgallant_down':'sails_mizzen_topgallant_top','sails_mizzen_topsail_down':'sails_mizzen_topsail_top','sails_spritsail_down':'sails_spritsail_top'}
REF={}
for o in bpy.data.objects:
    for d,tp in MP.items():
        if o.name=='geo_ship_pinnace_'+tp: o.hide_set(False); REF[d]=o
use=[o for o in use if not o.name.endswith('.001') or 'sails' not in o.name]
vl.update(); dg=bpy.context.evaluated_depsgraph_get(); new=[]
for o in use:
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg); me.transform(o.matrix_world)
    d=o.name.lower().replace('geo_ship_pinnace_','')
    if d in REF:
        k=bpy.data.meshes.new_from_object(REF[d].evaluated_get(dg),depsgraph=dg); k.transform(REF[d].matrix_world); tz=max(v.co.z for v in k.vertices); ys=[v.co.y for v in k.vertices]
        from mathutils import Matrix
        me.transform(Matrix.Translation((0,sum(ys)/len(ys),tz)))
    if not len(me.polygons): print('VACIO',o.name); continue
    zs=[v.co.z for v in me.vertices]; print('PIEZA',o.name,round(min(zs),1),round(max(zs),1),len(me.polygons))
    q=bpy.data.objects.new('b',me); bpy.context.scene.collection.objects.link(q); new.append(q)
for q in new:
    if q.data.uv_layers: q.data.uv_layers[0].name='UVMap'
with bpy.context.temp_override(active_object=new[0],object=new[0],selected_objects=new,selected_editable_objects=new): bpy.ops.object.join()
b=new[0]; b.name=b.data.name='barco'; b.data.polygons.foreach_set('use_smooth',[True]*len(b.data.polygons))
for o in list(bpy.data.objects):
    if o is not b: bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT); print('BARCO_OK',[round(x,1) for x in b.dimensions],len(b.data.polygons))
