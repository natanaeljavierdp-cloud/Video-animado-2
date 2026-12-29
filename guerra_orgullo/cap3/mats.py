"""Capitulo 3: materiales fisicos para Cycles y personas con piel, pelo, ojos y cejas CC0 de MakeHuman.
Sustituye los materiales planos y el pelo modelado de los capitulos 1 y 2 sin tocar la biblioteca."""
import sys,os; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, cv2
import geo; from geo import *
CC='/tmp/w/tex/'; MH='/tmp/w3/mh/sys/'; GEN='/tmp/w/gen/'
EXTRA={}          # nombre -> funcion(material, nodos) para materiales especiales
def N(nt,t,**k):
    n=nt.nodes.new('ShaderNode'+t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def img(nt,f,data=False,uv=None):
    n=N(nt,'TexImage'); n.image=bpy.data.images.load(f,check_existing=True)
    if data: n.image.colorspace_settings.name='Non-Color'
    if uv: nt.links.new(uv,n.inputs['Vector'])
    return n
def bump(nt,h,dist,st=1.):
    b=N(nt,'Bump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=st; nt.links.new(h,b.inputs['Height']); return b.outputs[0]
def ruido(nt,sc,det=3.,ob=True):
    n=N(nt,'TexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det
    if ob: nt.links.new(N(nt,'TexCoord').outputs['Object'],n.inputs['Vector'])
    return n.outputs[0]
def base(name,color=(1,1,1),rough=.5,metal=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=N(nt,'OutputMaterial'); p=N(nt,'BsdfPrincipled'); nt.links.new(p.outputs[0],o.inputs[0]); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; m.diffuse_color=(*color,1); return m,nt,p,o
def tinte(nt,c,t,k=1.):
    m=N(nt,'Mix',data_type='RGBA',blend_type='MULTIPLY'); m.inputs[0].default_value=k; nt.links.new(c,m.inputs[6]); m.inputs[7].default_value=(*t,1); return m.outputs[2]
def getmat(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    if name in EXTRA: return EXTRA[name](name)
    d=MATS.get(name) or dict(color=name if name.startswith('#') else '#ff00ff',img=None,rough=.7,metal=0.)
    c=tuple(s2l(hexc(d['color'] or '#ffffff'))); m,nt,p,o=base(name,c,d['rough'],d['metal']); L=nt.links.new
    if name.startswith('oro') and name!='oroU':
        p.inputs['Base Color'].default_value=(.90,.50,.13,1); p.inputs['Metallic'].default_value=1; p.inputs['Roughness'].default_value=.24; n=ruido(nt,9,4); r=N(nt,'MapRange'); r.inputs[3].default_value=.16; r.inputs[4].default_value=.38; L(n,r.inputs[0]); L(r.outputs[0],p.inputs['Roughness']); L(bump(nt,n,.006),p.inputs['Normal']); return m
    if name in('plata','acero','oroU'): p.inputs['Base Color'].default_value=(.72,.74,.78,1); p.inputs['Metallic'].default_value=1; p.inputs['Roughness'].default_value=.22; return m
    if d['img']:
        t=img(nt,d['img']); col=t.outputs[0]
        if name.startswith(('marble','stone')):
            a={'marbleD':'Marble012','stone':'Rock030'}.get(name,'Marble021'); f=f'{CC}{a}/{a}_1K-JPG_'
            col=tinte(nt,col,(1.15,1.02,.86) if name=='marbleD' else (.88,.83,.76))
            q=img(nt,f+'Roughness.jpg',True); mr=N(nt,'MapRange'); mr.inputs[3].default_value=.10 if name!='stone' else .6; mr.inputs[4].default_value=.46 if name!='stone' else 1; L(q.outputs[0],mr.inputs[0]); L(mr.outputs[0],p.inputs['Roughness'])
            nm=N(nt,'NormalMap'); nm.inputs[0].default_value=.6 if name!='stone' else 1.; L(img(nt,f+'NormalGL.jpg',True).outputs[0],nm.inputs[1]); L(nm.outputs[0],p.inputs['Normal'])
            if name!='stone': p.inputs['Subsurface Weight'].default_value=0; p.inputs['Coat Weight'].default_value=.25; p.inputs['Coat Roughness'].default_value=.12
        elif name.startswith('wood'): L(bump(nt,t.outputs[0],.004),p.inputs['Normal']); p.inputs['Coat Weight'].default_value=.3; p.inputs['Coat Roughness'].default_value=.2
        elif name=='arena': col=tinte(nt,col,(.88,.83,.76)); p.inputs['Roughness'].default_value=.30; p.inputs['Coat Weight'].default_value=.2
        elif name.startswith(('fl_','fs_')): return tela(m,nt,p,o,col,name.startswith('fl_'))
        elif name in('linen','floralB','pollera','polleraR','floralR','floralA','floralY','floralN','madras','garif','maya','mayaA','nica','chamanto','charro'):
            L(bump(nt,tejido(nt,700),.0012),p.inputs['Normal']); p.inputs['Roughness'].default_value=.85; p.inputs['Sheen Weight'].default_value=.35
        L(col,p.inputs['Base Color'])
    elif name.startswith('#'):
        L(bump(nt,ruido(nt,420,2),.0010),p.inputs['Normal']); p.inputs['Roughness'].default_value=.72; p.inputs['Sheen Weight'].default_value=.25; p.inputs['Sheen Roughness'].default_value=.4
    return m
def tejido(nt,sc):
    tc=N(nt,'TexCoord'); o=[]
    for ax in('X','Y'):
        w=N(nt,'TexWave',bands_direction=ax); w.inputs['Scale'].default_value=sc/6.28; nt.links.new(tc.outputs['UV'],w.inputs['Vector']); o.append(w.outputs[1])
    a=N(nt,'Math',operation='MULTIPLY'); nt.links.new(o[0],a.inputs[0]); nt.links.new(o[1],a.inputs[1]); return a.outputs[0]
def tela(m,nt,p,o,col,fino):
    """tela de bandera: raso con trama, algo de luz que la atraviesa y brillo de pliegue"""
    L=nt.links.new; L(col,p.inputs['Base Color']); p.inputs['Roughness'].default_value=.55; p.inputs['Sheen Weight'].default_value=.4; p.inputs['Specular IOR Level'].default_value=.35
    tr=N(nt,'BsdfTranslucent'); L(col,tr.inputs[0]); mx=N(nt,'MixShader'); mx.inputs[0].default_value=.30; L(p.outputs[0],mx.inputs[1]); L(tr.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0])
    if fino: L(bump(nt,tejido(nt,260),.004,.35),p.inputs['Normal'])
    return m
geo.getmat=getmat
# ------------------------------------------------------------- personas
import human, person; from human import *; from person import grp
PELO={'f':dict(bun='ponytail01',highbun='ponytail01',braid='braid01',braids='braid01',long='long01',short='bob01'),'m':dict(short='short02')}
_ob={}
def obj(f):
    if f not in _ob:
        V=[];T_=[];F=[];FT=[]
        for l in open(f):
            q=l.split()
            if not q: continue
            if q[0]=='v': V.append([float(x) for x in q[1:4]])
            elif q[0]=='vt': T_.append([float(x) for x in q[1:3]])
            elif q[0]=='f': a=[x.split('/') for x in q[1:]]; F.append([int(x[0])-1 for x in a]+[-1]*(4-len(a))); FT.append([int(x[1])-1 for x in a]+[0]*(4-len(a)))
        _ob[f]=(np.array(V),np.array(T_),np.array(F),np.array(FT))
    return _ob[f]
def ropa(P,d):
    """ajusta un accesorio .mhclo al cuerpo P -> (vertices, pesos, caras, uv, carasuv)"""
    import glob; f=glob.glob(d+'/*.mhclo')[0]; sc=[1,1,1]; I=[];B=[];O=[]; on=False; ob=None
    for l in open(f):
        q=l.split()
        if not q or q[0]=='#': continue
        if q[0] in('x_scale','y_scale','z_scale'): k='xyz'.index(q[0][0]); ax=[0,2,1][k]; sc[ax]=abs(P[int(q[1]),ax]-P[int(q[2]),ax])/float(q[3])
        elif q[0]=='obj_file': ob=q[1]
        elif q[0]=='verts': on=True
        elif on:
            if q[0] in('weights','delete_verts'): break
            try: float(q[0])
            except ValueError: continue
            if len(q)==1: I.append([int(q[0])]*3); B.append([1,0,0]); O.append([0,0,0])
            else: I.append([int(x) for x in q[:3]]); B.append([float(x) for x in q[3:6]]); O.append([float(x) for x in q[6:9]])
    I=np.array(I);B=np.array(B)[...,None];O=np.array(O); O=np.c_[O[:,0],-O[:,2],O[:,1]]*np.array(sc); _,vt,F,FT=obj(d+'/'+ob); w=np.clip((W[I]*B).sum(1),0,None); w[w.sum(1)<.5,BI['head']]=1; return (P[I]*B).sum(1)+O,w/w.sum(1,keepdims=True),F,vt,FT
def pon(s,d,mat,recorta=None,mueve=None):
    V,w,F,vt,FT=ropa(s.B.P,d)
    if recorta is not None: F_=np.where(F<0,F[:,:1],F); k=V[F_][...,2].max(1)<recorta; F,FT=F[k],FT[k]
    if mueve is not None: V=V+mueve
    key=F.astype(np.int64)*1000000+FT; ok=F>=0; u,i=np.unique(key[ok],return_inverse=True); g=np.full(F.shape,-1); g[ok]=i; s.mb.add(V[u//1000000],g,mat,vt[u%1000000],True); s.wt.append(w[u//1000000])
def alfa(n,f,tint,rough=.45,gan=1.,sheen=False):
    """textura con transparencia (pelo, cejas, pestanas)"""
    if n in EXTRA: return n
    def mk(name):
        m,nt,p,o=base(name,(1,1,1),rough); t=img(nt,f); L=nt.links.new; L(tinte(nt,t.outputs[0],tint),p.inputs['Base Color']); a=N(nt,'Math',operation='MULTIPLY',use_clamp=True); a.inputs[1].default_value=gan; L(t.outputs[1],a.inputs[0]); L(a.outputs[0],p.inputs['Alpha']); p.inputs['Specular IOR Level'].default_value=.45; p.inputs['Anisotropic'].default_value=.6 if sheen else 0; return m
    EXTRA[n]=mk; return n
def ojo(n):
    if n in EXTRA: return n
    def mk(name):
        m,nt,p,o=base(name,(1,1,1),.12); nt.links.new(img(nt,MH+'eyes/materials/brown_eye.png').outputs[0],p.inputs['Base Color']); p.inputs['Coat Weight'].default_value=1; p.inputs['Coat Roughness'].default_value=.03; return m
    EXTRA[n]=mk; return n
SKIN={('female','african'):'young_african_female/young_darkskinned_female_diffuse.png',('male','african'):'young_african_male/young_darkskinned_male_diffuse.png',('female','caucasian'):'young_caucasian_female/young_lightskinned_female_diffuse.png',('male','caucasian'):'young_caucasian_male2/young_lightskinned_male_diffuse2.png',('female','asian'):'young_asian_female/young_lightskinned_female_diffuse3.png',('male','asian'):'young_asian_male/young_lightskinned_male_diffuse3.png'}
_cur=[None,None]
def skinmat(col,lip):
    g,race=_cur; dark=hexc(col).mean()<.36; k=(g,'african' if dark else race); n=f'piel_{g}_{k[1]}_{col[1:]}'
    if n not in EXTRA:
        def mk(name):
            f=MH+'skins/'+SKIN[k]; a=cv2.imread(f)[...,::-1].astype(np.float32)/255; h=a.shape[0]; q=s2l(a[int(h*.02):int(h*.30)].reshape(-1,3)[::97]); md=np.median(q[q.sum(1)>.05],0); tg=s2l(hexc(col))*1.12; r=np.clip((tg/md)**.85,.25,2.2)
            m,nt,p,o=base(name,(1,1,1),.46); t=img(nt,f); L=nt.links.new; c=tinte(nt,t.outputs[0],tuple(r)); L(c,p.inputs['Base Color']); p.inputs['Subsurface Weight'].default_value=.12; p.inputs['Subsurface Radius'].default_value=(1,.35,.18); p.inputs['Subsurface Scale'].default_value=.012; p.inputs['Specular IOR Level'].default_value=.42; L(bump(nt,t.outputs[0],.0016,.5),p.inputs['Normal']); return m
        EXTRA[n]=mk
    return n
person.skinmat=skinmat
P_=person.Person; _init,_sub,_rig=P_.__init__,P_.sub,P_.rigid
def init(s,name,g='female',race='caucasian',skin='#b07850',**k): _cur[:]=[g,race]; s.listo=False; s.race=race; s.oscuro=hexc(skin).mean()<.36; s.gorro=k.pop('gorro',None); _init(s,name,g=g,race=race,skin=skin,**k)
def sub(s,f,P,mat,ft=None):
    if mat in('eyew','iris','#120c0a'): return
    _sub(s,f,P,mat,ft)
def rigid(s,m,bone):
    if s.listo: _rig(s,m,bone)
def hairacc(s,hair,c):
    s.listo=True; pon(s,MH+'eyes/low-poly',ojo('ojoM')); pon(s,MH+'eyebrows/eyebrow0%s'%('10' if s.g=='female' else '06'),alfa('ceja_%s'%s.g,MH+'eyebrows/eyebrow0%s/eyebrow0%s.png'%(('10',)*2 if s.g=='female' else ('06',)*2),(.10,.07,.05)))
    pon(s,MH+'eyelashes/eyelashes02',alfa('pestana',MH+'eyelashes/eyelashes02/eyelashes02.png',(.05,.04,.03)))
    if hair in(None,'none'): return
    k=PELO['f' if s.g=='female' else 'm'].get(hair,'short02'); 
    if s.g=='male' and s.oscuro: k='short04' if hash(s.name)%2 else 'short02'
    if s.g=='female' and s.race=='african' and hair=='bun': k='afro01' if getattr(s,'afro',False) else 'ponytail01'
    top=s.B.P[grp('body'),2].max(); pon(s,MH+'hair/'+k,alfa('pelo_'+k,MH+f'hair/{k}/{k}_diffuse.png',(.11,.075,.055),.42,1.5,True),recorta=top-.045 if s.gorro else None)
    if hair=='bun': m=MB(); h=s.B.head['head']; m.sph((.05,.045,.05),'monoP',T(0,h[1]+.125,top-.085),14,.07,2,freq=9); _rig(s,m,'head')
def hairmask(s,hair): return None
def _mono(name): m,nt,p,o=base(name,(.012,.008,.006),.4); w=N(nt,'TexWave'); w.inputs['Scale'].default_value=60; w.inputs['Distortion'].default_value=4; nt.links.new(N(nt,'TexCoord').outputs['Object'],w.inputs['Vector']); nt.links.new(bump(nt,w.outputs[1],.003),p.inputs['Normal']); return m
EXTRA['monoP']=_mono
P_.__init__,P_.sub,P_.rigid,P_.hairacc,P_.hairmask=init,sub,rigid,hairacc,hairmask
import paises
_ah=paises.ahat
def ahat(kind,c,b='#17100c',tilt=-6,up=0.,s=1.07):
    f=_ah(kind,c,b,tilt,up,s*1.06); return f
paises.ahat=ahat
# ------------------------------------------------------------- motor
def motor(res=(1080,1920),pct=100,smp=64,gpu=False):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s=bpy.context.scene; r=s.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=res; r.resolution_percentage=pct; r.fps=24; c=s.cycles
    if gpu:
        p=bpy.context.preferences.addons['cycles'].preferences
        for t in('OPTIX','CUDA'):
            try: p.compute_device_type=t; p.get_devices(); D=[d for d in p.devices if d.type==t]
            except Exception as e: D=[]
            if D: break
        for d in p.devices: d.use=d.type==t
        c.device='GPU'; print('GPU',t,[d.name for d in D],flush=True)
    c.samples=smp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'
    if gpu: c.denoising_use_gpu=True
    c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=24; c.volume_bounces=0; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4; c.use_light_tree=True; c.film_exposure=1
    r.use_persistent_data=True; s.view_settings.view_transform='Khronos PBR Neutral'; r.film_transparent=False; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=10
    q=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',q); s.collection.objects.link(o); s.camera=o; q.sensor_fit='VERTICAL'; q.sensor_height=36; q.clip_end=6000; q.clip_start=.05; return s
def cielo(f='/tmp/w3/hdr/kloppenheim_06_puresky.hdr',rot=0.,k=1.,sol=(-125,24),ks=4.5,cs=(1,.76,.52),ang=1.2):
    """cielo de atardecer real (Poly Haven CC0) + sol dorado. sol = azimut de donde viene la luz y altura"""
    s=bpy.context.scene; w=bpy.data.worlds.new('cielo'); s.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); L=nt.links.new; o=N(nt,'OutputWorld'); b=N(nt,'Background'); L(b.outputs[0],o.inputs[0]); e=N(nt,'TexEnvironment'); e.image=bpy.data.images.load(f,check_existing=True); mp=N(nt,'Mapping'); mp.inputs['Rotation'].default_value[2]=radians(rot); L(N(nt,'TexCoord').outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],e.inputs[0])
    L(tinte(nt,e.outputs[0],(1.12,1.0,.88)),b.inputs[0]); b.inputs[1].default_value=k
    l=bpy.data.lights.new('sol','SUN'); l.energy=ks; l.color=cs; l.angle=radians(ang); q=bpy.data.objects.new('sol',l); s.collection.objects.link(q); a,h=radians(sol[0]),radians(sol[1]); d=np.array([cos(a)*cos(h),sin(a)*cos(h),sin(h)]); from mathutils import Matrix; q.matrix_world=Matrix(look((0,0,50),d).tolist()); return w,q
