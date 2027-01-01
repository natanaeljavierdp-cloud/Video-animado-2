"""Personaje inventado (MakeHuman CC0) en traje de baño; hornea secuencias de poses.  blender -b --python humano.py -- ASSETS SALIDA"""
import bpy,sys,os,math,importlib,zipfile,bmesh
import numpy as np
from mathutils import Vector,Matrix,Quaternion
A,OUT=sys.argv[sys.argv.index('--')+1:][:2]; MH=A+'/mh'; D=math.radians; TAU=2*math.pi
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
try: import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb')
except Exception as e: print(e)
P='bl_ext.user_default.mpfb'; HS=importlib.import_module(P+'.services.humanservice').HumanService; TS=importlib.import_module(P+'.services.targetservice').TargetService
MPD=os.path.dirname(importlib.import_module(P).__file__)+'/data/targets/'
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    if not i.packed_file: i.pack()
    return i
def mk(name): m=bpy.data.materials.new(name); m.use_nodes=True; m.use_fake_user=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
def mixc(n,l,a,b,f,mode='MIX'):
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=mode
    for k,v in ((6,a),(7,b)):
        if isinstance(v,tuple): x.inputs[k].default_value=(*v,1)
        else: l.new(v,x.inputs[k])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: l.new(f,x.inputs[0])
    return x.outputs[2]
def attr(n,k): a=n.new('ShaderNodeAttribute'); a.attribute_type='OBJECT'; a.attribute_name=k; return a.outputs['Fac']
def skin(tex):
    m,n,l,b=mk('piel'); t=n.new('ShaderNodeTexImage'); t.image=img(tex); c=mixc(n,l,t.outputs[0],(.80,.66,.56),1,'MULTIPLY')
    # azul de frío
    hs=n.new('ShaderNodeRGBToBW'); l.new(t.outputs[0],hs.inputs[0]); blu=mixc(n,l,hs.outputs[0],(.22,.62,1.5),1,'MULTIPLY'); c=mixc(n,l,c,blu,attr(n,'frio'))
    # costra de sal
    co=n.new('ShaderNodeTexCoord'); z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=16; z.inputs['Detail'].default_value=9; z.inputs['Roughness'].default_value=.72; l.new(co.outputs['UV'],z.inputs[0])
    r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.44; r.inputs[2].default_value=.60; l.new(z.outputs[0],r.inputs[0]); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY'; l.new(r.outputs[0],q.inputs[0]); l.new(attr(n,'sal'),q.inputs[1]); c=mixc(n,l,c,(.93,.93,.90),q.outputs[0])
    l.new(c,b.inputs['Base Color']); b.inputs['Subsurface Weight'].default_value=.10; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.01
    rr=n.new('ShaderNodeMapRange'); l.new(attr(n,'mojado'),rr.inputs[0]); rr.inputs[3].default_value=.55; rr.inputs[4].default_value=.2; l.new(rr.outputs[0],b.inputs['Roughness'])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=.004; l.new(q.outputs[0],bp.inputs['Height']); l.new(bp.outputs[0],b.inputs['Normal']); return m
def texm(name,tex,tint=(1,1,1),rough=.5,alpha=False,sal=0):
    m,n,l,b=mk(name); t=n.new('ShaderNodeTexImage'); t.image=img(tex); c=mixc(n,l,t.outputs[0],tint,1,'MULTIPLY')
    if sal: 
        q=n.new('ShaderNodeMath'); q.operation='MULTIPLY'; l.new(attr(n,'sal'),q.inputs[0]); q.inputs[1].default_value=sal; c=mixc(n,l,c,(.9,.9,.88),q.outputs[0])
    l.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
    if alpha: l.new(t.outputs[1],b.inputs['Alpha'])
    return m
def trunks():
    m,n,l,b=mk('banador'); co=n.new('ShaderNodeTexCoord'); v=n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=11; l.new(co.outputs['Object'],v.inputs[0])
    # flores simples: pétalos por ángulo alrededor de cada celda
    r=n.new('ShaderNodeValToRGB'); l.new(v.outputs['Distance'],r.inputs[0]); e=r.color_ramp; e.interpolation='CONSTANT'; e.elements[0].color=(1,.75,.05,1); e.elements[1].position=.14; e.elements[1].color=(1,.95,.85,1); x=e.elements.new(.34); x.color=(.9,.12,.06,1)
    l.new(r.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.8; b.inputs['Sheen Weight'].default_value=.2; return m
mac={'gender':1.,'age':.62,'muscle':.5,'weight':.72,'proportions':.55,'height':.5,'cupsize':.4,'firmness':.5,'race':{'asian':.1,'caucasian':.4,'african':.5}}
b=HS.create_human(mask_helpers=True,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=.1,macro_detail_dict=mac)
sd=f'{MH}/skins/middleage_caucasian_male'; dif=[f for f in os.listdir(sd) if f.endswith('.png') and 'diff' in f.lower()] or [f for f in os.listdir(sd) if f.endswith('.png')]
EX='expression/units/caucasian/'; keys={}
import glob
print('EXPR',[os.path.basename(x)[:-10] for x in glob.glob(MPD+EX+'*')])
def expr(nm): 
    TS.load_target(b,MPD+EX+nm+'.target.gz',weight=0.); k=b.data.shape_keys.key_blocks[-1]; keys[nm]=k.name
for nm in ('mouth-open','mouth-corner-puller','mouth-depression','mouth-parling','eye-left-opened-up','eye-right-opened-up','eyebrows-left-up','eyebrows-right-up','eyebrows-left-inner-up','eyebrows-right-inner-up','mouth-compression','eye-left-closure','eye-right-closure'):
    if os.path.exists(MPD+EX+nm+'.target.gz'): expr(nm)
    else: print('NOEXPR',nm)
rig=HS.add_builtin_rig(b,'game_engine')
def asset(kd,sub,at,f=None): return HS.add_mhclo_asset(f'{MH}/{kd}/{sub}/{f or sub}.mhclo',b,asset_type=at,subdiv_levels=0,material_type='MAKESKIN')
def dtex(kd,sub): q=f'{MH}/{kd}/{sub}'; return q+'/'+[f for f in os.listdir(q) if f.endswith('.png') and not any(k in f.lower() for k in ('normal','bump','ao','spec'))][0]
parts=[(b,skin(sd+'/'+dif[0]))]
ey=[f for f in os.listdir(f'{MH}/eyes/materials') if f.startswith('brown') and f.endswith('.png')][0]
parts.append((asset('eyes','high-poly' if os.path.exists(f'{MH}/eyes/high-poly') else 'low-poly','Eyes'),texm('ojos',f'{MH}/eyes/materials/{ey}',rough=.08)))
parts.append((asset('eyebrows','eyebrow001','Eyebrows'),texm('cejas',dtex('eyebrows','eyebrow001'),(.3,.22,.16),.8,True)))
parts.append((asset('hair','short02','Hair'),texm('pelo',dtex('hair','short02'),(.35,.25,.2),.45,True,.55)))
if os.path.exists(f'{MH}/teeth'):
    try: tb=sorted(os.listdir(f'{MH}/teeth'))[0]; parts.append((asset('teeth',tb,'Teeth'),texm('dientes',dtex('teeth',tb),rough=.2)))
    except Exception as e: print('dientes',e)
for o,m in parts:
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons))
TR=trunks(); up=lambda:bpy.context.view_layer.update()
def aim(bn,d):
    pb=rig.pose.bones[bn]; m=pb.matrix.copy(); q=(m.to_3x3()@Vector((0,1,0))).normalized().rotation_difference(Vector(d).normalized()); pb.matrix=Matrix.Translation(m.translation)@q.to_matrix().to_4x4()@Matrix.Translation(-m.translation)@m; up()
def spin(bn,ang):
    pb=rig.pose.bones[bn]; m=pb.matrix.copy(); ax=(m.to_3x3()@Vector((0,1,0))).normalized(); pb.matrix=Matrix.Translation(m.translation)@Quaternion(ax,ang).to_matrix().to_4x4()@Matrix.Translation(-m.translation)@m; up()
def reset():
    for pb in rig.pose.bones: pb.matrix_basis=Matrix()
    up()
def fingers(a):
    for s in 'lr':
        for f in ('index','middle','ring','pinky'):
            for j in ('01','02','03'):
                pb=rig.pose.bones.get(f'{f}_{j}_{s}')
                if pb: pb.rotation_mode='XYZ'; pb.rotation_euler=(D(a),0,0)
    up()
def reach(s,wr,pole):
    """codo analítico: lleva la muñeca a wr con el codo hacia pole"""
    ua,la=rig.pose.bones['upperarm_'+s],rig.pose.bones['lowerarm_'+s]; S=ua.head.copy(); W=Vector(wr); a=(la.head-ua.head).length; c=(rig.pose.bones['hand_'+s].head-la.head).length; d=W-S; L=min(d.length,(a+c)*.999); dn=d.normalized()
    x=(a*a-c*c+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); p=Vector(pole)-S; p-=dn*p.dot(dn); p.normalize(); E=S+dn*x+p*h; aim('upperarm_'+s,E-S); aim('lowerarm_'+s,W-rig.pose.bones['lowerarm_'+s].head)
def palm(s,face):
    """gira la mano sobre su eje para que la palma mire hacia face"""
    h=rig.pose.bones['hand_'+s]; y=(h.tail-h.head).normalized(); i=rig.pose.bones['index_01_'+s].head; k=rig.pose.bones['pinky_01_'+s].head; n=(i-k).cross(y)*(1 if s=='l' else -1); n-=y*n.dot(y); f=Vector(face); f-=y*f.dot(y); n.normalize(); f.normalize(); an=math.atan2(y.dot(n.cross(f)),n.dot(f)); spin('hand_'+s,an)
def face(**k):
    for nm,kn in keys.items(): b.data.shape_keys.key_blocks[kn].value=k.get(nm.replace('-','_'),0)
    up()
fw=lambda a,x=0:Vector((x,-math.sin(D(a)),-math.cos(D(a))))
col=bpy.data.collections.new('HUM'); bpy.context.scene.collection.children.link(col)
reset(); fingers(0)
# caras del bañador según la pose de reposo
dg=bpy.context.evaluated_depsgraph_get(); me0=bpy.data.meshes.new_from_object(b.evaluated_get(dg)); me0.transform(b.matrix_world); H=max(v.co.z for v in me0.vertices); wm=rig.matrix_world
hipz=(wm@rig.pose.bones['thigh_l'].head).z; knz=(wm@rig.pose.bones['calf_l'].head).z; zt=hipz+.10*H/1.75; zb=hipz-(hipz-knz)*.66
SH=[p.index for p in me0.polygons if zb<p.center.z<zt and abs(p.center.x)<.27*H/1.75]; print('altura',H,'caras bañador',len(SH),'huesos',[x.name for x in rig.pose.bones][:60])
def bake(nm,ground=True):
    up(); dg=bpy.context.evaluated_depsgraph_get(); tmp=[]
    for o,_ in parts:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg); me.transform(o.matrix_world)
        if o==b:
            bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ss_=set(SH); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in ss_],context='FACES'); bm.normal_update()
            for _ in range(5): bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if not v.is_boundary],factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
            bm.normal_update()
            for v in bm.verts: v.co+=v.normal*.016
            r=bmesh.ops.solidify(bm,geom=bm.faces[:],thickness=-.006); ms=bpy.data.meshes.new('short'); bm.to_mesh(ms); ms.materials.clear(); ms.materials.append(TR); bm.free()
            q=bpy.data.objects.new('t2',ms); bpy.context.scene.collection.objects.link(q); q.data.polygons.foreach_set('material_index',[0]*len(ms.polygons))
        t=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(t); tmp.append(t)
    tmp.append(q); bpy.ops.object.select_all(action='DESELECT')
    for t in tmp:
        t.select_set(True)
        if t.data.uv_layers: t.data.uv_layers[0].name='UVMap'
    bpy.context.view_layer.objects.active=tmp[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=o.data.name=nm; o.vertex_groups.clear(); o.modifiers.clear(); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    if o.data.shape_keys: o.shape_key_clear()
    if ground: z=min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0,0,-z)))
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); print('POSE',nm,len(o.data.vertices),[round(x,2) for x in o.dimensions],flush=True)
# caminar tieso como bacalao
for i in range(8):
    reset(); fingers(8); f=TAU*i/8; face(mouth_depression=.7,eyebrows_left_up=.3,eyebrows_right_up=.3,mouth_compression=.4)
    for s,sg,o in (('l',1,0),('r',-1,math.pi)):
        t=24*math.sin(f+o); aim('thigh_'+s,fw(t,.14*sg)); aim('calf_'+s,fw(t-8-22*max(0,math.cos(f+o)),.08*sg)); aim('foot_'+s,fw(t+62))
        aim('upperarm_'+s,(sg*.62,.05*math.sin(f+o),-.75)); aim('lowerarm_'+s,(sg*.5,-.12,-.8)); aim('hand_'+s,(sg*.75,-.2,-.35))
    aim('spine_02',(.05*math.sin(f),-.02,1)); bake(f'anda{i}')
# salto en bomba: 0 agachado,1 impulso,2 arriba,3 recogido,4 bomba
J=[dict(t=(62,-38),a=(-50,-40),sp=32),dict(t=(8,-4),a=(165,170),sp=4),dict(t=(70,-20),a=(150,160),sp=8),dict(t=(112,-22),a=(75,40),sp=24),dict(t=(122,-30),a=(62,20),sp=30)]
for i,j in enumerate(J):
    reset(); fingers(20); face(mouth_open=.9 if i else .2,mouth_corner_puller=.8,eyebrows_left_up=.8,eyebrows_right_up=.8)
    for bn in ('spine_01','spine_02','spine_03'): aim(bn,(0,-math.sin(D(j['sp'])),math.cos(D(j['sp']))))
    aim('neck_01',(0,-.25,1))
    for s,sg in (('l',1),('r',-1)):
        aim('thigh_'+s,fw(j['t'][0],.16*sg)); aim('calf_'+s,fw(j['t'][1],.05*sg)); aim('foot_'+s,fw(j['t'][1]+70)); aim('upperarm_'+s,fw(j['a'][0],.35*sg)); aim('lowerarm_'+s,fw(j['a'][1],(-.25 if i>2 else .25)*sg))
    bake(f'salto{i}',ground=i<1)
ch=rig.pose.bones
def bodyfront(z): return min((v.co.y for v in me0.vertices if abs(v.co.x)<.12 and abs(v.co.z-z)<.05))
shz=ch['upperarm_l'].head.z; yb=bodyfront(shz-.22)
# temblor: abrazado a sí mismo
for i in range(2):
    reset(); fingers(25); sd=1 if i else -1; face(mouth_open=.55,mouth_depression=.9,eyebrows_left_inner_up=1,eyebrows_right_inner_up=1,eye_left_opened_up=1,eye_right_opened_up=1)
    for s,sg in (('l',1),('r',-1)): aim('thigh_'+s,fw(6,.05*sg)); aim('calf_'+s,fw(-8,.02*sg)); pb=ch.get('clavicle_'+s); pb and aim('clavicle_'+s,(sg*1,.05,.45))
    for s,sg,dy in (('l',1,.055),('r',-1,.10)): reach(s,(-sg*.115+.006*sd,yb-dy,shz-.13),(sg*.55,yb-.25,shz-.55)); aim('hand_'+s,(-sg*.8,.55,.22)); palm(s,(0,1,0))
    aim('head',(.03*sd,-.05,1)); bake(f'frio{i}')
# perdón: manos juntas
for i in range(3):
    reset(); fingers(3); k=(0,.5,1)[i]; face(mouth_open=.35*(i==1),mouth_depression=.8,eyebrows_left_inner_up=1,eyebrows_right_inner_up=1,eye_left_closure=.0 if i<2 else .9,eye_right_closure=.0 if i<2 else .9)
    for s,sg in (('l',1),('r',-1)): aim('thigh_'+s,fw(10+10*k,.10*sg)); aim('calf_'+s,fw(-12-8*k,.05*sg))
    for bn in ('spine_01','spine_02','spine_03'): aim(bn,(0,-math.sin(D(4+9*k)),math.cos(D(4+9*k))))
    sh=(ch['upperarm_l'].head+ch['upperarm_r'].head)/2; c=Vector((0,sh.y-.30,sh.z-.16+.05*k))
    for s,sg in (('l',1),('r',-1)): reach(s,c+Vector((sg*.030,0,0)),(sg*.6,sh.y-.02,sh.z-.6)); aim('hand_'+s,(-sg*.03,-.22,1)); palm(s,(-sg,0,0))
    aim('neck_01',(0,-.15-.1*k,1)); aim('head',(0,-.05-.25*k,1)); bake(f'perdon{i}')
for o in list(bpy.data.objects):
    if o.name not in col.objects: bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('HUMANO_OK')
