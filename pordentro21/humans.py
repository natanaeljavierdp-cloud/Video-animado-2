"""Personajes inventados (MakeHuman CC0): genera humans.blend con poses horneadas.  blender -b --python humans.py -- ASSETS SALIDA"""
import bpy,sys,os,math,random,importlib
from mathutils import Vector,Matrix
A,OUT=sys.argv[sys.argv.index('--')+1:][:2]
MH=A+'/mh'
HS=None
for k in ('bl_ext.user_default.mpfb','mpfb'):
    try: HS=importlib.import_module(k+'.services.humanservice').HumanService; break
    except Exception as e: print(e)
bpy.ops.wm.read_homefile(app_template='',use_empty=True) if False else None
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    if i.size[0]>1024: i.scale(1024,1024*i.size[1]//i.size[0])
    if not i.packed_file: i.pack()
    return i
def mat(name,tex=None,col=(1,1,1),rough=.7,attr=None,alpha=False,nor=None,sss=0,gray=False,spec=.4):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    src=None
    if tex:
        t=n.new('ShaderNodeTexImage'); t.image=img(tex); src=t.outputs['Color']
        if alpha:
            m.surface_render_method='DITHERED'; l.new(t.outputs['Alpha'],b.inputs['Alpha'])
        if gray:
            h=n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=0; l.new(src,h.inputs['Color'])
            g=n.new('ShaderNodeMapRange'); l.new(h.outputs[0],g.inputs[0]); g.inputs[1].default_value=0; g.inputs[2].default_value=gray; g.inputs[3].default_value=.35; g.inputs[4].default_value=1.15; src=g.outputs[0]
    if attr or col!=(1,1,1) or not tex:
        c=n.new('ShaderNodeRGB'); c.outputs[0].default_value=(*col,1); cs=c.outputs[0]
        if attr:
            a=n.new('ShaderNodeAttribute'); a.attribute_type='INSTANCER'; a.attribute_name=attr; cs=a.outputs['Color']
        if src:
            x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; l.new(src,x.inputs[6]); l.new(cs,x.inputs[7]); src=x.outputs[2]
        else: src=cs
    l.new(src,b.inputs['Base Color'])
    if nor:
        t=n.new('ShaderNodeTexImage'); t.image=img(nor,True); q=n.new('ShaderNodeNormalMap'); l.new(t.outputs[0],q.inputs['Color']); l.new(q.outputs[0],b.inputs['Normal'])
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.012,.005,.003); b.inputs['Subsurface Scale'].default_value=1
    m.use_fake_user=True; return m
SK={'c':'young_caucasian_male','a':'young_african_male','m':'middleage_african_male','l':'middleage_caucasian_male','fc':'young_caucasian_female','fa':'young_african_female'}
def macro(gender,race,age=.5,muscle=.6,weight=.5,h=.55):
    r={'asian':0.,'caucasian':0.,'african':0.}; r.update(race)
    return {'gender':gender,'age':age,'muscle':muscle,'weight':weight,'proportions':.6,'height':h,'cupsize':.4,'firmness':.6,'race':r}
def build(nm,skin,mac,clothes,hair,shoes,kind):
    bm=HS.create_human(mask_helpers=True,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=.1,macro_detail_dict=mac)
    rig=HS.add_builtin_rig(bm,'game_engine')
    sd=f'{MH}/skins/{SK[skin]}'
    dif=[f for f in os.listdir(sd) if f.endswith('.png') and 'diff' in f.lower()] or [f for f in os.listdir(sd) if f.endswith('.png')]
    parts=[(bm,lambda:[mat('piel_'+skin,sd+'/'+dif[0],rough=.5,sss=.0)])]
    def add(kd,sub,at,m):
        o=HS.add_mhclo_asset(f'{MH}/{kd}/{sub}/{sub}.mhclo',bm,asset_type=at,subdiv_levels=0,material_type='MAKESKIN'); parts.append((o,m)); return o
    e=HS.add_mhclo_asset(f'{MH}/eyes/low-poly/low-poly.mhclo',bm,asset_type='Eyes',subdiv_levels=0,material_type='MAKESKIN')
    ey=[f for f in os.listdir(f'{MH}/eyes/materials') if f.startswith('brown') and f.endswith('.png')]
    parts.append((e,lambda:[mat('ojos',f'{MH}/eyes/materials/{ey[0]}',rough=.1)]))
    add('eyebrows','eyebrow001','Eyebrows',lambda:[mat('cejas',f'{MH}/eyebrows/eyebrow001/eyebrow001.png' if os.path.exists(f'{MH}/eyebrows/eyebrow001/eyebrow001.png') else None,col=(.12,.07,.04),alpha=True)])
    if hair:
        hd_=f'{MH}/hair/{hair}'; t=[f for f in os.listdir(hd_) if 'diffuse' in f][0]
        add('hair',hair,'Hair',lambda:[mat('pelo_'+hair+('_u' if kind=='u' else ''),hd_+'/'+t,rough=.42,alpha=True,attr='pelo' if kind!='u' else None,col=(.05,.035,.025),gray=.55 if hair!='bob02' else 1.)])
    cd_=f'{MH}/clothes/{clothes}'; ims=os.listdir(cd_); N=[f for f in ims if 'normal' in f]; nor=cd_+'/'+N[0] if N else None
    jean=[f for f in ims if 'diffuse' in f][0]
    c=add('clothes',clothes,'Clothes',None)
    if kind=='u': ms=lambda:[mat('jersey',col=(.8,.8,.8),attr='ropa',rough=.85,nor=nor),mat('pantalon_u',col=(.78,.77,.74),rough=.85,nor=nor)]
    else: ms=lambda:[mat('camisa',col=(1,.5,.5),attr='ropa',rough=.85,nor=nor),mat('jean_'+clothes,cd_+'/'+jean,rough=.85,nor=nor)]
    parts[-1]=(c,ms)
    add('clothes',shoes,'Clothes',lambda:[mat('zapato_'+kind,col=(.03,.03,.035) if kind=='u' else (.5,.5,.5),rough=.4)])
    for o,ms in parts:
        ms=ms()
        o.data.materials.clear()
        for m in ms: o.data.materials.append(m)
        for p in o.data.polygons: p.material_index=0
    # camiseta / pantalón: islas de malla
    me=c.data; par=list(range(len(me.vertices)))
    def fd(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for ed in me.edges: par[fd(ed.vertices[0])]=fd(ed.vertices[1])
    zs={}
    for v in me.vertices: zs.setdefault(fd(v.index),[]).append(v.co.z)
    mid=min(z for q in zs.values() for z in q)*.42+max(z for q in zs.values() for z in q)*.58
    for p in me.polygons:
        q=zs[fd(p.vertices[0])]; p.material_index=0 if (sum(q)/len(q))>mid else 1
    print(nm,'islas',len(zs),[round(sum(q)/len(q),2) for q in zs.values()][:6],'mid',mid)
    return bm,rig,[o for o,_ in parts]
def aim(rig,b,d,twist=None):
    pb=rig.pose.bones[b]; m=pb.matrix.copy(); cur=(m.to_3x3()@Vector((0,1,0))).normalized(); q=cur.rotation_difference(Vector(d).normalized())
    pb.matrix=Matrix.Translation(m.translation)@q.to_matrix().to_4x4()@Matrix.Translation(-m.translation)@m; bpy.context.view_layer.update()
def reset(rig):
    for pb in rig.pose.bones: pb.matrix_basis=Matrix()
    bpy.context.view_layer.update()
D=math.radians
def fw(a,x=0): return Vector((x,-math.sin(D(a)),-math.cos(D(a))))  # 0=abajo, 90=al frente (-Y), 180=arriba
def fist(rig,amt=65):
    for s in 'lr':
        for f in ('index','middle','ring','pinky'):
            for j in ('01','02','03'):
                pb=rig.pose.bones.get(f'{f}_{j}_{s}')
                if pb:
                    hand=rig.pose.bones['hand_'+s]
                    pb.rotation_mode='XYZ'; pb.rotation_euler=(D(amt),0,0)
    bpy.context.view_layer.update()
def run(rig,p):
    reset(rig); f=2*math.pi*p; fist(rig)
    for b,a in (('spine_01',6),('spine_02',10),('spine_03',13)): aim(rig,b,(0,-math.sin(D(a)),math.cos(D(a))))
    aim(rig,'neck_01',(0,-.25,1)); 
    for s,o,sg in (('l',0,1),('r',math.pi,-1)):
        t=14+42*math.sin(f+o); kn=12+92*max(0,math.cos(f+o+.35))**1.4
        aim(rig,'thigh_'+s,fw(t,.02*sg)); aim(rig,'calf_'+s,fw(t-kn,.0)); aim(rig,'foot_'+s,fw(t-kn+72-15*math.cos(f+o)))
        u=-8-44*math.sin(f+o); aim(rig,'upperarm_'+s,fw(u,.2*sg)); aim(rig,'lowerarm_'+s,fw(u+92,-.12*sg)); aim(rig,'hand_'+s,fw(u+95,-.1*sg))
def cheer(rig,p,v=0):
    reset(rig); f=2*math.pi*p; fist(rig,60 if v!=2 else 10)
    aim(rig,'spine_02',(.05*math.sin(f),-.03,1))
    for s,sg,o in (('l',1,0),('r',-1,.9 if v==1 else 0)):
        w=math.sin(f+o)
        if v==3 and s=='r': aim(rig,'upperarm_r',fw(15,-.35)); aim(rig,'lowerarm_r',fw(75,.25)); continue
        aim(rig,'upperarm_'+s,(sg*(.55-.1*w),-.12,.75+.25*w)); aim(rig,'lowerarm_'+s,(sg*(.12+.2*w),-.18,1)); aim(rig,'hand_'+s,(sg*(.05+.25*w),-.15,1))
        aim(rig,'thigh_'+s,fw(6,.12*sg)); aim(rig,'calf_'+s,fw(-4,.05*sg))
def stand(rig,k):
    reset(rig); fist(rig,45)
    for s,sg in (('l',1),('r',-1)):
        aim(rig,'thigh_'+s,fw(4,.13*sg)); aim(rig,'calf_'+s,fw(0,.06*sg))
        if k==0: aim(rig,'upperarm_'+s,fw(-4,.2*sg)); aim(rig,'lowerarm_'+s,fw(14,.05*sg)); aim(rig,'hand_'+s,fw(18))
        if k==1:  # listo para fildear
            aim(rig,'thigh_'+s,fw(48,.34*sg)); aim(rig,'calf_'+s,fw(-26,.12*sg)); aim(rig,'foot_'+s,fw(72,.25*sg))
            aim(rig,'upperarm_'+s,fw(38,.3*sg)); aim(rig,'lowerarm_'+s,fw(70,-.1*sg))
        if k==3: aim(rig,'upperarm_'+s,(sg*.75,.1,-.65)); aim(rig,'lowerarm_'+s,(-sg*.75,-.2,-.35)); aim(rig,'hand_'+s,(-sg*.8,-.25,-.3))
    if k==1:
        for b,a in (('spine_01',22),('spine_02',34),('spine_03',36)): aim(rig,b,(0,-math.sin(D(a)),math.cos(D(a))))
        aim(rig,'neck_01',(0,-.35,1)); aim(rig,'head',(0,-.05,1))
    if k==2:  # bateador: manos juntas sobre el hombro derecho
        for s,sg in (('l',1),('r',-1)): aim(rig,'thigh_'+s,fw(16,.32*sg)); aim(rig,'calf_'+s,fw(-14,.12*sg))
        aim(rig,'upperarm_l',(-.55,-.8,-.05)); aim(rig,'lowerarm_l',(-.95,.05,.3)); aim(rig,'upperarm_r',(-.75,-.25,-.45)); aim(rig,'lowerarm_r',(.12,-.55,.85))
col=bpy.data.collections.new('HUM'); bpy.context.scene.collection.children.link(col)
def cap_mesh():
    import bmesh
    b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=24,v_segments=12,radius=1)
    bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<-.02],context='VERTS')
    for v in b.verts: v.co.x*=.088; v.co.y*=.112; v.co.z*=.098
    # visera
    rows=[]
    for r in range(5):
        k=r/4; rows.append([b.verts.new((math.sin(a)*(.086+.004*k),-math.cos(a)*.108-.078*k*math.cos(a)**.6,-.002-.016*k*k-.018*(math.sin(a)**2)*k)) for a in [D(-78+156*i/16) for i in range(17)]])
    for r in range(4):
        for i in range(16): b.faces.new((rows[r][i],rows[r][i+1],rows[r+1][i+1],rows[r+1][i]))
    me=bpy.data.meshes.new('gorra'); b.to_mesh(me); 
    for p in me.polygons: p.use_smooth=True
    return me
CAP=cap_mesh(); CAP.materials.append(mat('gorra',col=(.05,.08,.3),attr='gorra',rough=.8))
def bake(nm,rig,obs,dec,cap):
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); tmp=[]
    for o in obs:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg); me.transform(o.matrix_world)
        q=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(q); tmp.append(q)
    hb=rig.pose.bones['head']; hm=rig.matrix_world@hb.matrix
    if cap:
        # centro del cráneo: a partir de los vértices de la cabeza
        me=CAP.copy(); vs=[v.co for v in tmp[0].data.vertices]; top=max(v.z for v in vs if (v-hm.translation).length<.35)
        hd=[v for v in vs if v.z>top-.11 and (v-hm.translation).length<.35]; cx=sum(v.x for v in hd)/len(hd); ymin=min(v.y for v in hd); ymax=max(v.y for v in hd)
        s=(ymax-ymin)/.205; me.transform(Matrix.Translation((cx,(ymin+ymax)/2,top-.082))@Matrix.Rotation(D(4),4,'X')@Matrix.Scale(s*1.0,4))
        q=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(q); tmp.append(q)
    for q in tmp:
        for a in list(q.data.attributes):
            if a.name.startswith('.') or a.is_required: continue
    bpy.ops.object.select_all(action='DESELECT')
    for q in tmp:
        q.select_set(True)
        uv=q.data.uv_layers
        if uv: uv[0].name='UVMap'
    bpy.context.view_layer.objects.active=tmp[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=o.data.name=nm
    o.vertex_groups.clear(); o.modifiers.clear()
    if dec<1:
        m=o.modifiers.new('d','DECIMATE'); m.ratio=dec; bpy.ops.object.modifier_apply(modifier='d')
    for p in o.data.polygons: p.use_smooth=True
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o); return o
def clear(rig,obs):
    for o in obs+[rig]: bpy.data.objects.remove(o)
PL=[('J0','c',macro(1.,{'caucasian':.6,'african':.4}),'short01'),('J1','a',macro(1.,{'african':1.},muscle=.7,h=.6),'short01'),('J2','l',macro(1.,{'caucasian':.7,'african':.3},age=.6,weight=.6,h=.5),'short02')]
for nm,sk,mc,h in PL:
    bm,rig,obs=build(nm,sk,mc,'male_casualsuit04',h,'shoes04','u')
    for i in range(12):
        run(rig,i/12); o=bake(f'{nm}_run{i:02d}',rig,obs,.32,True)
        z=min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0,0,-z+.07*abs(math.cos(2*math.pi*i/12)))))
    for k in range(4):
        stand(rig,k); o=bake(f'{nm}_std{k}',rig,obs,.7,True); z=min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0,0,-z)))
        if k==2: o['mano']=list((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation-Vector((0,0,z)))
    clear(rig,obs)
FN=[('F0','c',macro(1.,{'caucasian':.7,'african':.3}),'male_casualsuit04','short01','shoes05',0),('F1','a',macro(1.,{'african':1.},weight=.6),'male_casualsuit06','short02','shoes05',1),
    ('F2','fc',macro(0.,{'caucasian':.7,'african':.3},muscle=.45,h=.5),'female_casualsuit01','long01','shoes05',2),('F3','fa',macro(0.,{'african':.8,'caucasian':.2},muscle=.45,h=.45),'female_casualsuit01','ponytail01','shoes05',0),
    ('F4','m',macro(1.,{'african':.7,'caucasian':.3},age=.62,weight=.7),'male_casualsuit04','short02','shoes05',3),('F5','fc',macro(0.,{'caucasian':.5,'african':.5},age=.55,weight=.6),'female_casualsuit01','bob01','shoes05',1)]
for nm,sk,mc,cl,h,sh,v in FN:
    bm,rig,obs=build(nm,sk,mc,cl,h,sh,'f')
    if nm=='F0':
        stand(rig,0); o=bake('PANTALON',rig,[[q for q in obs if 'jean_male_casualsuit04' in [m.name for m in q.data.materials]][0]],1,False)
        import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index==0],context='FACES'); b.to_mesh(o.data)
    for i in range(8):
        cheer(rig,i/8,v); o=bake(f'{nm}_hi{i}',rig,obs,.8,False)
        if i%2==0:
            q=o.copy(); q.data=o.data.copy(); q.name=q.data.name=f'{nm}_lo{i//2}'; col.objects.link(q); bpy.context.view_layer.objects.active=q
            m=q.modifiers.new('d','DECIMATE'); m.ratio=.055; bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.ops.object.modifier_apply(modifier='d')
    if nm=='F2':
        reset(rig); aim(rig,'upperarm_l',fw(0,.25)); aim(rig,'upperarm_r',fw(0,-.25)); aim(rig,'lowerarm_l',fw(5,.1)); aim(rig,'lowerarm_r',fw(5,-.1)); bake('MODELO',rig,[o for o in obs if 'long01' not in o.name],1,False)
    clear(rig,obs)
for o in col.objects: print('HUM',o.name,[round(x,2) for x in o.dimensions],len(o.data.polygons),[m.name for m in o.data.materials])
for o in list(bpy.data.objects):
    if o.name not in col.objects: bpy.data.objects.remove(o)
for m in bpy.data.materials: m.use_fake_user=False
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
