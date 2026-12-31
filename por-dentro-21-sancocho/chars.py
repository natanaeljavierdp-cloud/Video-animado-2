"""Personajes inventados con MPFB/MakeHuman (CC0). blender -b --python chars.py -- ASSETS"""
import bpy,sys,os,glob,numpy as np,importlib
from mathutils import Vector,Matrix,Euler,Quaternion
A=sys.argv[sys.argv.index('--')+1]; X=A+'/mh/x'
bpy.ops.wm.read_homefile(use_empty=True)
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb')
HS=importlib.import_module('bl_ext.user_default.mpfb.services.humanservice').HumanService
TS=importlib.import_module('bl_ext.user_default.mpfb.services.targetservice').TargetService
MPD=os.path.dirname(importlib.import_module('bl_ext.user_default.mpfb').__file__)+'/data/targets/'
def find(p): 
    r=glob.glob(X+'/'+p); assert r,p; return r[0]
def mat(name,tex,tint=(1,1,1),rough=.6,sss=0,hsv=None,alpha=False,bump=0,bs=300,gain=1):
    m=bpy.data.materials.new(name); m.use_fake_user=True; m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    im=n.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(tex,check_existing=True); c=im.outputs[0]
    if hsv: h=n.new('ShaderNodeHueSaturation'); h.inputs[0].default_value,h.inputs[1].default_value,h.inputs[2].default_value=hsv; l.new(c,h.inputs['Color']); c=h.outputs[0]
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); l.new(c,x.inputs[6]); c=x.outputs[2]
    l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.012
    if alpha: l.new(im.outputs[1],b.inputs['Alpha']); m.surface_render_method='DITHERED'
    if bump:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bs; t.inputs['Detail'].default_value=3; co=n.new('ShaderNodeTexCoord'); l.new(co.outputs['Object'],t.inputs[0])
        bu=n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=bump; bu.inputs['Distance'].default_value=.002; l.new(t.outputs[0],bu.inputs['Height']); l.new(bu.outputs[0],b.inputs['Normal'])
    return m
def setmat(o,m): o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons))
def solid(name,col,rough=.7):
    m=bpy.data.materials.new(name); m.use_fake_user=True; m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; return m
def human(name,macro,skin,tint,hair,hairmat,clothes,exprs=(),brow=(.5,.0,.9),shoes=None,eyes='brown'):
    d=dict(gender=.0,age=.95,muscle=.45,weight=.6,proportions=.5,height=.4,cupsize=.6,firmness=.2,race=dict(asian=.1,caucasian=.5,african=.4)); d.update(macro)
    b=HS.create_human(macro_detail_dict=d); b.name=name
    for t,w in exprs: TS.load_target(b,MPD+t+'.target.gz',weight=w)
    rig=HS.add_builtin_rig(b,'game_engine'); rig.name=name+'_rig'
    setmat(b,mat(name+'_piel',find(f'sys/skins/{skin}/*.png') if False else [f for f in glob.glob(X+f'/sys/skins/{skin}/*.png')+glob.glob(X+f'/sys/skins/{skin}/*.jpg') if 'normal' not in f.lower() and 'spec' not in f.lower()][0],tint,.48,.12,bump=.25,bs=420))
    def add(f,kind,m):
        o=HS.add_mhclo_asset(f,b,asset_type=kind,subdiv_levels=0,material_type='NONE' if False else 'MAKESKIN'); setmat(o,m); o.name=name+'_'+kind+os.path.basename(f)[:-6]; return o
    add(find('sys/eyes/high-poly/high-poly.mhclo'),'Eyes',mat(name+'_ojo',find(f'sys/eyes/materials/{eyes}_eye.png'),rough=.08))
    e=find('sys/eyebrows/eyebrow003/*.mhclo') if glob.glob(X+'/sys/eyebrows/eyebrow003/*.mhclo') else find('sys/eyebrows/eyebrow001/*.mhclo')
    dif=lambda f:[g for g in glob.glob(os.path.dirname(f)+'/*.png') if not any(k in g.lower() for k in('normal','_ao','bump','spec','_nm'))][0]
    add(e,'Eyebrows',mat(name+'_ceja',dif(e),rough=.8,hsv=brow,alpha=True))
    e=find('sys/eyelashes/eyelashes01/*.mhclo'); add(e,'Eyelashes',mat(name+'_pest',dif(e),alpha=True))
    if hair: h=find(hair); add(h,'Hair',mat(name+'_pelo',dif(h),rough=.45,hsv=hairmat[0],tint=hairmat[1],alpha=True))
    out=[]
    for c,(hsv,ti) in clothes: f=find(c); out.append(add(f,'Clothes',mat(name+'_ropa',dif(f),ti,.85,hsv=hsv,bump=.35,bs=900)))
    if shoes: f=find(shoes); add(f,'Clothes',mat(name+'_zap',dif(f),(.5,.4,.35),.5))
    return b,rig,out
def pose(rig,rots):
    for n,(ax,ang) in rots.items():
        for k in (n+'_l',n+'_r') if n+'_l' in rig.pose.bones else (n,):
            pb=rig.pose.bones[k]; s=-1 if k.endswith('_r') and ax in 'yz' else 1
            Q=Quaternion({'x':(1,0,0),'y':(0,1,0),'z':(0,0,1)}[ax],np.radians(ang*s)); bpy.context.view_layer.update()
            M=pb.matrix.copy(); loc=M.to_translation(); pb.matrix=Matrix.Translation(loc)@Q.to_matrix().to_4x4()@Matrix.Translation(-loc)@M; bpy.context.view_layer.update()
def reach(rig,side,wrist,pole,hand=None):
    pb=rig.pose.bones['lowerarm_'+side]; e=bpy.data.objects.new('t',None); p=bpy.data.objects.new('p',None)
    for o,c in((e,wrist),(p,pole)): bpy.context.scene.collection.objects.link(o); o.location=c
    k=pb.constraints.new('IK'); k.target=e; k.pole_target=p; k.chain_count=2; best=None
    for a in range(-180,180,15):
        k.pole_angle=np.radians(a); bpy.context.view_layer.update(); el=rig.matrix_world@pb.head; d=(el-Vector(pole)).length
        if best is None or d<best[0]: best=(d,a)
    k.pole_angle=np.radians(best[1]); bpy.context.view_layer.update()
    ms={n:rig.pose.bones[n].matrix.copy() for n in('upperarm_'+side,'lowerarm_'+side)}; pb.constraints.remove(k)
    for n,m in ms.items(): rig.pose.bones[n].matrix=m; bpy.context.view_layer.update()
    bpy.data.objects.remove(e); bpy.data.objects.remove(p)
    if hand:
        h=rig.pose.bones['hand_'+side]; d0=(h.tail-h.head).normalized(); q=d0.rotation_difference(Vector(hand).normalized()); L=h.matrix.to_translation()
        h.matrix=Matrix.Translation(L)@q.to_matrix().to_4x4()@Matrix.Translation(-L)@h.matrix; bpy.context.view_layer.update()
def bake(name,objs,rig,keep_head=False):
    """Convierte a mallas fijas; la cabeza queda en un objeto aparte para poder moverla."""
    dg=bpy.context.evaluated_depsgraph_get(); hb=rig.pose.bones['neck_01'].head.copy() if rig else None; col=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    root=bpy.data.objects.new(name+'_root',None); col.objects.link(root); hd=bpy.data.objects.new(name+'_cabeza',None); col.objects.link(hd); hd.parent=root; hd.location=hb
    for o in objs:
        ev=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=False,depsgraph=dg); me.name=o.name; me.transform(o.matrix_world)
        n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        q=bpy.data.objects.new(name+'|'+o.name,me); col.objects.link(q); me.shade_smooth()
        if 'Hair' in o.name or 'Eye' in o.name: q.parent=hd; q.location=-hb
        else:
            q.parent=root
            if o.name==name: # peso de cabeza en un shape key-like attribute
                vg=o.vertex_groups; w=np.clip((co[:,2]-(hb.z+.0))/.07,0,1); a=me.attributes.new('cab','FLOAT','POINT'); a.data.foreach_set('value',w)
    return col
def all_of(b,rig): return [o for o in bpy.data.objects if o.type=='MESH' and (o==b or o.parent==rig or o.parent==b)]
def apron(name,dress,col,trim):
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(dress.evaluated_get(dg)); me.transform(dress.matrix_world)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); zs=[v.co.z for v in bm.verts]; top=max(zs); lo=min(zs)
    waist=lo+(top-lo)*.52; bm.normal_update()
    def ok(f):
        c=f.calc_center_median(); 
        return f.normal.y<.25 and c.y<.03 and ((c.z<waist+.02 and c.z>lo+.05 and abs(c.x)<.19) or (c.z>=waist and c.z<top-.13 and abs(c.x)<.105))
    band=lambda f:abs(f.calc_center_median().z-waist)<.028
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if not(ok(f) or band(f))],context='FACES')
    for _ in range(4): bmesh.ops.smooth_vert(bm,verts=bm.verts,factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.normal_update()
    for v in bm.verts: v.co+=v.normal*.016
    m2=bpy.data.meshes.new(name); bm.to_mesh(m2); o=bpy.data.objects.new(name,m2); bpy.context.scene.collection.objects.link(o)
    s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.006; s.offset=1; u=o.modifiers.new('u','SUBSURF'); u.levels=1; u.render_levels=1
    m=solid(name,col,.9); setmat(o,m); return o
def wipe():
    for o in list(bpy.context.scene.collection.objects): bpy.data.objects.remove(o,do_unlink=True)
DR='dress01/clothes/aethelraed_flapper_dress/*.mhclo'
GR=[ # nombre, macro, piel, tinte, pelo, (hsv,tinte), vestido hsv, delantal
 ('ab_rd',dict(weight=.9,height=.38),'old_caucasian_female',(.50,.375,.30),'hair01/hair/rehmanpolanski_hair_bun_brown/*.mhclo',((.5,.05,2.6),(.9,.9,.92)),((.12,1.0,1.5),(1,1,1)),(.86,.84,.78)),
 ('ab_pr',dict(weight=.86,height=.42),'old_caucasian_female',(.86,.72,.62),'hair01/hair/rehmanpolanski_hair_bun_brown/*.mhclo',((.5,.25,1.25),(.80,.74,.70)),((.62,1.2,1.7),(1,.9,.9)),(.86,.84,.78)),
 ('ab_cu',dict(weight=.92,height=.36),'old_caucasian_female',(.68,.53,.44),'sys/hair/short02/*.mhclo',((.5,.08,2.2),(.72,.72,.75)),((.80,.9,1.9),(1,1,1)),(.86,.84,.78))]
for n,mac,sk,ti,h,hm,dr,ap in GR:
    b,rig,cl=human(n,mac,sk,ti,h,hm,[(DR,dr)],exprs=[('expression/units/caucasian/eyebrows-left-inner-up',-.0001),('expression/units/caucasian/eyebrows-right-down',.55),('expression/units/caucasian/eyebrows-left-extern-up',.7),('expression/units/caucasian/mouth-compression',.35),('expression/units/caucasian/mouth-corner-puller',.35)],brow=(.5,.05,1.6),shoes='sys/clothes/shoes03/*.mhclo')
    W=rig.matrix_world; sh=W@rig.pose.bones['upperarm_l'].head; z=sh.z; y=min((b.matrix_world@v.co).y for v in b.data.vertices if abs(v.co.x)<.1 and z-.35<v.co.z<z-.05)
    la=(rig.pose.bones['lowerarm_l'].tail-rig.pose.bones['lowerarm_l'].head).length
    print('HOMBRO',n,sh,'pecho y',y,'antebrazo',la)
    ybody=y
    reach(rig,'l',(-.105,ybody-.050,z-.250),(.55,-.10,z-.75),(-.55,.80,.12)); reach(rig,'r',(.105,ybody-.105,z-.225),(-.55,-.10,z-.75),(.55,.80,-.02))
    a=apron(n+'_delantal',cl[0],ap,None); objs=all_of(b,rig)+[a]; bake(n,objs,rig); wipe()
# hombre de la hamaca: acostado, brazos colgando
b,rig,cl=human('hombre',dict(gender=1,age=.55,weight=.55,height=.55,muscle=.5,race=dict(asian=.1,caucasian=.35,african=.55)),'middleage_caucasian_male',(.62,.47,.38),'sys/hair/short04/*.mhclo',((.5,.7,.5),(1,1,1)),[('sys/clothes/male_casualsuit03/*.mhclo',((.5,1,1.5),(1,1,1)))],exprs=[('expression/units/caucasian/eye-left-closure',1),('expression/units/caucasian/eye-right-closure',1),('expression/units/caucasian/mouth-open',.35),('expression/units/caucasian/mouth-corner-puller',.5)],brow=(.5,1,.6))
pose(rig,{'thigh':('x',-22)}); pose(rig,{'calf':('x',30)}); pose(rig,{'upperarm':('y',-38)}); pose(rig,{'neck_01':('x',14)}); pose(rig,{'spine_01':('x',10)})
bake('hombre',all_of(b,rig),rig); wipe()
# familia para la foto
FA=[('fam1',dict(gender=1,age=.6,weight=.6,race=dict(asian=.1,caucasian=.4,african=.5)),'middleage_caucasian_male',(.66,.5,.42),'sys/hair/short04/*.mhclo',((.5,.5,.45),(1,1,1)),[('sys/clothes/male_casualsuit03/*.mhclo',((.35,1,2),(1,1,1)))]),
 ('fam2',dict(gender=0,age=.5,weight=.5,race=dict(asian=.2,caucasian=.5,african=.3)),'young_caucasian_female',(.80,.64,.54),'sys/hair/long01/*.mhclo',((.5,.8,.6),(1,1,1)),[(DR,((.95,1.2,2.2),(1,1,1)))]),
 ('fam3',dict(gender=1,age=.3,weight=.5,height=.35),'young_caucasian_male',(.70,.55,.45),'sys/hair/short02/*.mhclo',((.5,.6,.5),(1,1,1)),[('sys/clothes/male_casualsuit03/*.mhclo',((.12,1.1,2.2),(1,1,1)))])]
for n,mac,sk,ti,h,hm,c in FA:
    sm=[('expression/units/caucasian/mouth-corner-puller',.9),('expression/units/caucasian/mouth-part-later',.3)]
    b,rig,cl=human(n,mac,sk,ti,h,hm,c,exprs=sm,brow=(.5,1,.7)); pose(rig,{'upperarm':('y',38)}); bake(n,all_of(b,rig),rig); wipe()
for o in list(bpy.data.objects):
    if o.type=='ARMATURE' or not o.users_collection: bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.outliner.orphans_purge(do_recursive=True)
for im in bpy.data.images:
    if im.size[0]>2048: im.scale(2048,2048*im.size[1]//im.size[0]); im.pack()
bpy.ops.wm.save_as_mainfile(filepath=A+'/chars.blend')
for c in bpy.data.collections: print('COL',c.name,[(o.name,len(o.data.vertices)) for o in c.objects if o.type=='MESH'])
