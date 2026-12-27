"""Version 3: render realista con Cycles sobre la misma geometria. Materiales fisicos, cielo HDRI con sol, agua y niebla reales"""
import geo, kit as K, lugares as LU, guerreros as GR, figura as FI, person as PE
from especial import *
import glob
FSRC={}
for m_ in (K,LU):
    f0=K.foto_mat if m_ is K else f0
def _fm(n,src,*a,**k): FSRC[n]=src; return f0(n,src,*a,**k)
K.foto_mat=LU.foto_mat=_fm
TX='/tmp/w/tex/'
METAL=dict(oro=('#e0a03a',.22),oro_l=('#e0a03a',.28),cobre=('#b0683a',.35),acero=('#b8bcc0',.22),filo=('#d8dadc',.10),hierro=('#6a6763',.42),hierro2=('#4c4843',.5))
PULIDO=dict(jade=.18,jade2=.18,concha=.25,concha2=.28,obs=.08,hueso=.35,eyew=.08,iris=.05)
SUELO=dict(taino='Ground054',azteca='Ground048',maya='Ground048',inca='Rock030',guarani='Ground048',mapuche='Ground037',caribe='Ground054',muisca='Ground037',duelo='Ground048',plaza='Ground048',fila='Ground048',final='Ground048')
SATS=dict(guarani=.60,mapuche=.62,taino=.8,muisca=.72,caribe=.7)
def mapa(src,q): 
    f=[g for g in sorted(glob.glob(f'{TX}{src}/*_{q}.*')) if g[-3:] in('jpg','png')]; return f[-1] if f else None
def _img(nt,fn,datos=False,vec=None,inter='Cubic'):
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(fn,check_existing=True); n.interpolation=inter if not datos else 'Linear'
    if datos: n.image.colorspace_settings.name='Non-Color'
    if vec: nt.links.new(vec,n.inputs[0])
    return n
def material(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    d=geo.MATS.get(name) or dict(color=name if name.startswith('#') else '#ff00ff',img=None,rough=.7,metal=0.)
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N,Lk=nt.nodes,nt.links.new; b=N['Principled BSDF']; out=N['Material Output']; I=b.inputs
    c=s2l(hexc(d['color'] or '#ffffff')); m.diffuse_color=(*c,1); I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=d['rough']; im=None
    def bump(h,dist,st=1.,nrm=None):
        q=N.new('ShaderNodeBump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=dist; Lk(h,q.inputs['Height'])
        if nrm: Lk(nrm,q.inputs['Normal'])
        return q.outputs[0]
    def ruidito(sc,det=6,coord='Object'):
        t=N.new('ShaderNodeTexCoord'); q=N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; Lk(t.outputs[coord],q.inputs['Vector']); return q.outputs[0]
    def nmap(tx,s=1.): q=N.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value=s; Lk(tx.outputs[0],q.inputs['Color']); return q.outputs[0]
    if d['img'] is not None:
        im=_img(nt,d['img']); Lk(im.outputs[0],I['Base Color'])
    nl=name.lower(); pn=nl.split('_')[0]
    al=im is not None and im.image.channels==4 and im.image.depth==32
    if name in METAL:
        c,r=METAL[name]; I['Base Color'].default_value=(*s2l(hexc(c)),1); I['Metallic'].default_value=1.; I['Roughness'].default_value=r; Lk(bump(ruidito(38,3),.0025,.5),I['Normal'])
    elif name in PULIDO: I['Roughness'].default_value=PULIDO[name]; I['Coat Weight'].default_value=.4
    elif nl.startswith('piel') or nl.startswith('skin'):
        I['Subsurface Weight'].default_value=.10; I['Subsurface Radius'].default_value=(1,.45,.28); I['Subsurface Scale'].default_value=.006; I['Specular IOR Level'].default_value=.45
        h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); a=bump(h.outputs[0],.0025,.55); a=bump(ruidito(420,3),.0006,.55,a); Lk(a,I['Normal'])
        r=N.new('ShaderNodeMapRange'); Lk(ruidito(30,5),r.inputs[0]); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=.36; r.inputs[4].default_value=.56; Lk(r.outputs[0],I['Roughness'])
    elif nl.startswith('h_') or nl=='ceja' or nl=='h_barba':
        Lk(im.outputs[1],I['Alpha']); I['Roughness'].default_value=.38; I['Anisotropic'].default_value=.7; I['Specular IOR Level'].default_value=.5; h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); Lk(bump(h.outputs[0],.004,.8),I['Normal'])
    elif al:   # hojas y plumas: alfa y luz que las atraviesa
        Lk(im.outputs[1],I['Alpha']); I['Roughness'].default_value=.68; I['Specular IOR Level'].default_value=.2; tr=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.32; tp=N.new('ShaderNodeBsdfTransparent'); m2=N.new('ShaderNodeMixShader'); g=N.new('ShaderNodeHueSaturation'); g.inputs['Value'].default_value=1.35; g.inputs['Saturation'].default_value=1.15; Lk(im.outputs[0],g.inputs['Color']); Lk(g.outputs[0],tr.inputs[0]); oi=N.new('ShaderNodeNewGeometry'); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.80 if name not in('plum','plumas') else 1.; vr=N.new('ShaderNodeMapRange'); vr.inputs[3].default_value=.72; vr.inputs[4].default_value=1.32; Lk(oi.outputs['Random Per Island'],vr.inputs[0]); Lk(vr.outputs[0],hs.inputs['Value']); hm=N.new('ShaderNodeMapRange'); hm.inputs[3].default_value=.475; hm.inputs[4].default_value=.505; Lk(oi.outputs['Random Per Island'],hm.inputs[0]); Lk(hm.outputs[0],hs.inputs['Hue']) if not name.startswith('plum') else None; Lk(im.outputs[0],hs.inputs['Color']); Lk(hs.outputs[0],I['Base Color'])
        for l in list(I['Alpha'].links): nt.links.remove(l)
        Lk(b.outputs[0],mx.inputs[1]); Lk(tr.outputs[0],mx.inputs[2]); Lk(im.outputs[1],m2.inputs[0]); Lk(tp.outputs[0],m2.inputs[1]); Lk(mx.outputs[0],m2.inputs[2]); Lk(m2.outputs[0],out.inputs[0]); m['hoja']=1
    elif name in FSRC:
        src=FSRC[name]; nm=mapa(src,'NormalGL'); ro=mapa(src,'Roughness'); 
        if ro: Lk(_img(nt,ro,True).outputs[0],I['Roughness'])
        a=nmap(_img(nt,nm,True),1.3) if nm else None; di=mapa(src,'Displacement')
        if di: a=bump(_img(nt,di,True).outputs[0],.03,.6,a)
        v=N.new('ShaderNodeMixRGB'); v.blend_type='MULTIPLY'; v.inputs[0].default_value=.55; q=N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position=.32; q.color_ramp.elements[0].color=(.45,.42,.38,1); q.color_ramp.elements[1].position=.62; Lk(ruidito(.9,8),q.inputs[0]); Lk(im.outputs[0],v.inputs[1]); Lk(q.outputs[0],v.inputs[2]); Lk(v.outputs[0],I['Base Color'])
        if a: Lk(a,I['Normal'])
    elif '_' in name and name.split('_')[-1].isalnum() and len(name.split('_')[-1])==10 and name.split('_')[-2] in '0123':   # terreno
        i=int(name.split('_')[-2]); src=SUELO.get(name.split('_')[0],'Ground048'); t=N.new('ShaderNodeTexCoord'); I['Roughness'].default_value=.92; I['Specular IOR Level'].default_value=.25
        if i<2:
            mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/1.9,)*3; Lk(t.outputs['Object'],mp.inputs[0]); a=nmap(_img(nt,mapa(src,'NormalGL'),True,mp.outputs[0]),1.5)
            dc=_img(nt,mapa(src,'Color'),False,mp.outputs[0]); bw=N.new('ShaderNodeRGBToBW'); Lk(dc.outputs[0],bw.inputs[0]); md=float(np.median(K.foto(src))); mr=N.new('ShaderNodeMath'); mr.operation='DIVIDE'; mr.inputs[1].default_value=max(float(s2l(md)),.02); Lk(bw.outputs[0],mr.inputs[0]); v=N.new('ShaderNodeMixRGB'); v.blend_type='MULTIPLY'; v.inputs[0].default_value=.55; Lk(im.outputs[0],v.inputs[1]); Lk(mr.outputs[0],v.inputs[2]); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=SATS.get(name.split('_')[0],.78); Lk(v.outputs[0],hs.inputs['Color']); Lk(hs.outputs[0],I['Base Color'])
            h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); a=bump(h.outputs[0],.05 if i==0 else .2,.8,a); Lk(a,I['Normal'])
        else: h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); Lk(bump(h.outputs[0],1.6,.7),I['Normal']); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.55; hs.inputs['Value'].default_value=.9; Lk(im.outputs[0],hs.inputs['Color']); Lk(hs.outputs[0],I['Base Color'])
    elif name=='malla':
        I['Metallic'].default_value=.95; I['Roughness'].default_value=.38; h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); Lk(bump(h.outputs[0],.006,1.),I['Normal'])
    elif im is not None:   # telas y texturas propias
        t=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6,6,6); Lk(t.outputs['UV'],mp.inputs[0]); a=nmap(_img(nt,mapa('Fabric061','NormalGL'),True,mp.outputs[0]),.9)
        h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); a=bump(h.outputs[0],.004,.6,a); a=bump(ruidito(9,4),.012,.45,a); Lk(a,I['Normal']); I['Sheen Weight'].default_value=.25; I['Roughness'].default_value=.85
        v=N.new('ShaderNodeMixRGB'); v.blend_type='MULTIPLY'; v.inputs[0].default_value=.6; q=N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position=.34; q.color_ramp.elements[0].color=(.42,.36,.29,1); q.color_ramp.elements[1].position=.60; Lk(ruidito(4,8),q.inputs[0]); Lk(im.outputs[0],v.inputs[1]); Lk(q.outputs[0],v.inputs[2]); Lk(v.outputs[0],I['Base Color'])
    else: Lk(bump(ruidito(30,6),.004,.6),I['Normal'])
    return m
geo.defmat('cal_s','#4a3f34',rough=.9)
K.hacer_fleco()
geo.getmat=material
for m_ in (K,LU,GR,FI,PE): m_.getmat=material
class _NoSombra:
    def __init__(s,*a,**k): pass
    def render(s,*a): pass
import escena as ES, especial as EP
ES.Sombra=EP.Sombra=_NoSombra
# ------------- hora del dia de cada pueblo: cielo, sol (azimut desde +Y, altura), color y fuerza
from hora import HORA,rayo
def cielo(h):
    s=bpy.context.scene; w=bpy.data.worlds.get('cielo') or bpy.data.worlds.new('cielo'); s.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); N=nt.nodes; Lk=nt.links.new
    f=f"/tmp/w/hdri_c/{h['hdri']}.exr"; e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(f,check_existing=True); saz,_=np.load(f[:-4]+'.npy')
    d=G.dirs(*h['sol']); u=np.arctan2(d[1],-d[0])/(2*np.pi)+.5; t=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.vector_type='POINT'; mp.inputs['Rotation'].default_value=(0,0,-(saz-u)*2*np.pi); Lk(t.outputs[0],mp.inputs[0]); Lk(mp.outputs[0],e.inputs[0]); mx=N.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[2].default_value=(*h.get('tinte',(1,1,1)),1); Lk(e.outputs[0],mx.inputs[1])
    b=N.new('ShaderNodeBackground'); b.name='Background'; Lk(mx.outputs[0],b.inputs[0]); b.inputs[1].default_value=h['cf']*.45; o=N.new('ShaderNodeOutputWorld'); Lk(b.outputs[0],o.inputs[0]); w.cycles.sampling_method='AUTOMATIC'
    l=bpy.data.lights.new('sol','SUN'); l.energy=h['sf']; l.color=h['sc']; l.angle=radians(h.get('ang',1.2)); o=bpy.data.objects.new('sol',l); s.collection.objects.link(o); o.matrix_world=Matrix(look((0,0,50),d).tolist())
def agua(h,h_t=None,R_=(60,900)):
    """superficie de mar: malla con oleaje real cerca y relieve fino; color por profundidad"""
    a=h['agua']; m=bpy.data.materials.get('agua') or bpy.data.materials.new('agua'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; Lk=nt.links.new; b=N['Principled BSDF']; I=b.inputs
    I['Roughness'].default_value=.06; I['IOR'].default_value=1.33; at=N.new('ShaderNodeAttribute'); at.attribute_name='hondo'; rp=N.new('ShaderNodeValToRGB'); E_=rp.color_ramp.elements; E_[0].position=0; E_[0].color=(*s2l(hexc(a['bajo'])),1); E_[1].position=1; E_[1].color=(*s2l(hexc(a['hond'])),1); Lk(at.outputs['Fac'],rp.inputs[0])
    es=N.new('ShaderNodeAttribute'); es.attribute_name='espuma'; t=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.name='mov'; Lk(t.outputs['Object'],mp.inputs[0])
    n1=N.new('ShaderNodeTexNoise'); n1.noise_dimensions='4D'; n1.name='n1'; n1.inputs['Scale'].default_value=2.2*a['esc']; n1.inputs['Detail'].default_value=7; n1.inputs['Distortion'].default_value=.6; Lk(mp.outputs[0],n1.inputs['Vector'])
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=1.6; n2.inputs['Detail'].default_value=9; n2.inputs['Roughness'].default_value=.68; n2.inputs['Distortion'].default_value=1.5; Lk(mp.outputs[0],n2.inputs['Vector'])
    bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.10; bu.inputs['Strength'].default_value=.6; Lk(n1.outputs[0],bu.inputs['Height']); Lk(bu.outputs[0],I['Normal'])
    ad=N.new('ShaderNodeMath'); ad.operation='ADD'; Lk(es.outputs['Fac'],ad.inputs[0]); Lk(n2.outputs[0],ad.inputs[1]); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.92; mr.inputs[2].default_value=1.12; Lk(ad.outputs[0],mr.inputs[0]); mx=N.new('ShaderNodeMixRGB'); Lk(mr.outputs[0],mx.inputs[0]); Lk(rp.outputs[0],mx.inputs[1]); mx.inputs[2].default_value=(.86,.90,.90,1); Lk(mx.outputs[0],I['Base Color']); r2=N.new('ShaderNodeMapRange'); r2.inputs[3].default_value=.06; r2.inputs[4].default_value=.8; Lk(mr.outputs[0],r2.inputs[0]); Lk(r2.outputs[0],I['Roughness'])
    # orilla transparente
    tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.75,.95,.95,1); ms=N.new('ShaderNodeMixShader'); al=N.new('ShaderNodeAttribute'); al.attribute_name='opaco'; mxa=N.new('ShaderNodeMath'); mxa.operation='MAXIMUM'; Lk(al.outputs['Fac'],mxa.inputs[0]); Lk(mr.outputs[0],mxa.inputs[1]); Lk(mxa.outputs[0],ms.inputs[0]); Lk(tr.outputs[0],ms.inputs[1]); Lk(b.outputs[0],ms.inputs[2]); Lk(ms.outputs[0],N['Material Output'].inputs[0])
    k=700; u=np.linspace(-1,1,k); g=np.sign(u)*(np.abs(u)*.12+.88*np.abs(u)**3.2)*1500; X,Y=np.meshgrid(g,g+20,indexing='xy'); idx=np.arange(k*k).reshape(k,k); f=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4); D=a['z']-h_t(X,Y); vis=(D>-.5).ravel(); f=f[vis[f].any(1)]
    if 'agua' not in geo.MATS: geo.defmat('agua','#205060')
    o=mkobj('agua',np.stack([X,Y,0*X+a['z']],-1).reshape(-1,3),f,np.zeros((k*k,2)),np.zeros(len(f),int),np.ones(len(f),bool),['agua'])
    for n in ('hondo','espuma','opaco'): o.data.attributes.new(n,'FLOAT','POINT')
    o['z']=a['z']; return dict(o=o,X=X,Y=Y,D=D,a=a,m=m)
def mueve_agua(q,t):
    X,Y,D,a=q['X'],q['Y'],q['D'],q['a']; A_=a['ola']; dp=np.clip(D,0,6)/6
    Z=np.zeros_like(X); r=np.random.RandomState(4)
    for i in range(9): L=(1.6*1.55**i); th=r.uniform(-.7,.7)+a.get('dir',2.6); kx,ky=cos(th)*2*pi/L,sin(th)*2*pi/L; w=np.sqrt(9.8*2*pi/L); p=X*kx+Y*ky-w*t*.8+r.uniform(0,6); am=A_*L**.62*.35*np.clip(1-np.hypot(X,Y-20)/(L*90),0,1); Z+=am*(np.exp(np.sin(p)-1)*2-1)*(.25+.75*np.clip(D*1.2,0,1))
    # rompiente en la orilla
    s_=D*1.0; fase=(s_*2.2+t*.22+K.ruido(X,Y,14,3)*1.1); cr=np.exp(-((fase%1)-.5)**2/.006)*np.clip(1-D/1.6,0,1)*np.clip(D*6,0,1); Z+=cr*A_*2.2
    es=np.clip(cr*.75+np.clip(1-np.abs(D-.05-.05*np.sin(t*1.4+X*.4))/.10,0,1)*.7,0,1)*.62+.22*np.clip(Z/(A_*3+1e-3)-.6,0,1)
    me=q['o'].data; V=np.stack([X,Y,Z+a['z']],-1).astype(np.float32); me.vertices.foreach_set('co',V.ravel())
    for n,v in (('hondo',1-np.exp(-np.clip(D,0,30)/2.6)),('espuma',es),('opaco',1-np.exp(-np.clip(D,0,9)/.55)*.9)): me.attributes[n].data.foreach_set('value',v.astype(np.float32).ravel())
    me.update(); N=q['m'].node_tree.nodes; N['n1'].inputs['W'].default_value=t*.55; N['mov'].inputs['Location'].default_value=(t*.18,t*.1,0)
def motor(spp=16,res=(1080,1920),den=True):
    s=bpy.context.scene; r=s.render; r.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=10; c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4; c.use_denoising=den; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'; c.use_light_tree=False; r.use_persistent_data=True; r.resolution_x,r.resolution_y=res; r.film_transparent=False; r.image_settings.media_type='IMAGE'; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; s.view_settings.view_transform='AgX'
    r.use_motion_blur=False
class Real(Especial):
    def pueblo3(s,n,gente=True):
        s.pueblo(n,gente); h=s.h3=HORA[n]; cielo(h); s.ag=agua(h,s.L.h) if h.get('agua') else None; [setattr(o,'hide_render',False) for o in s.g.objs()]
    def coloca(s,t,cam=None):
        n=s.act; s.g.update(t); [f.update(p,t) for f,p in s.vec]; s.anima(t); 
        if s.ag: mueve_agua(s.ag,t)
        pos,tg,fv,ro=cam or G.CAM[n](t); M=mirada(pos,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2)
def jpg(exr,fn,exp=0.,w=None):
    """revelado tipo AgX de prueba"""
    im=OpenEXR.File(exr).parts[0].channels; im=(list(im.values())[0].pixels[...,:3] if len(im)==1 else np.stack([im[c].pixels for c in 'RGB'],-1)).astype(np.float32)*2**exp; im=revela(im)
    if w: im=cv2.resize(im,(w,int(im.shape[0]*w/im.shape[1])),interpolation=cv2.INTER_AREA)
    cv2.imwrite(fn,(im[...,::-1]*255).clip(0,255).astype(np.uint8),[1,93])
def revela(x,sat=1.12):
    """curva filmica (ACES ajustada) en lineal -> sRGB"""
    x=np.maximum(x,0)*.72; y=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); g=y.mean(-1,keepdims=True); y=np.clip(g+(y-g)*sat,0,1); return l2s(y)
# ================= GANCHO: vikingo y samurai en guardia, de noche y bajo la lluvia
def mojado(m):
    """barro con charcos"""
    nt=m.node_tree; N=nt.nodes; Lk=nt.links.new; b=N['Principled BSDF']; I=b.inputs; t=N.new('ShaderNodeTexCoord'); q=N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=.55; q.inputs['Detail'].default_value=5; q.inputs['Roughness'].default_value=.55; Lk(t.outputs['Object'],q.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.53; r.inputs[2].default_value=.58; Lk(q.outputs[0],r.inputs[0])
    ro=N.new('ShaderNodeMapRange'); ro.inputs[3].default_value=.58; ro.inputs[4].default_value=.03; Lk(r.outputs[0],ro.inputs[0]); Lk(ro.outputs[0],I['Roughness']); I['Specular IOR Level'].default_value=.6
    c=I['Base Color'].links[0].from_socket; mx=N.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; Lk(c,mx.inputs[1]); k=N.new('ShaderNodeMapRange'); k.inputs[3].default_value=.62; k.inputs[4].default_value=.22; Lk(r.outputs[0],k.inputs[0]); Lk(k.outputs[0],mx.inputs[2]); Lk(mx.outputs[0],I['Base Color'])
    nn=I['Normal'].links[0].from_socket; g=N.new('ShaderNodeNewGeometry'); mv=N.new('ShaderNodeMix'); mv.data_type='VECTOR'; w=N.new('ShaderNodeTexNoise'); w.name='gotas'; w.noise_dimensions='4D'; w.inputs['Scale'].default_value=11; w.inputs['Detail'].default_value=2; Lk(t.outputs['Object'],w.inputs[0]); bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.02; bu.inputs['Strength'].default_value=.35; Lk(w.outputs[0],bu.inputs['Height'])
    vs=[s_ for s_ in mv.inputs if s_.type=='VECTOR']; Lk(r.outputs[0],mv.inputs[0]); Lk(nn,vs[0]); Lk(bu.outputs[0],vs[1]); Lk([o for o in mv.outputs if o.type=='VECTOR'][0],I['Normal'])
def humedo(o,k=.55):
    """ropa, piel y metal mojados por la lluvia"""
    for m in o.data.materials:
        b=m.node_tree.nodes.get('Principled BSDF') if m and m.use_nodes else None
        if b and not m.get('mojado'): b.inputs['Coat Weight'].default_value=k; b.inputs['Coat Roughness'].default_value=.16; m['mojado']=1
def lampara(n,tipo,p,d,e,c,tam=1.):
    l=bpy.data.lights.new(n,tipo); l.energy=e; l.color=c; o=bpy.data.objects.new(n,l); bpy.context.scene.collection.objects.link(o)
    if tipo=='SUN': l.angle=radians(tam)
    elif tipo=='AREA': l.size=tam
    else: l.shadow_soft_size=tam
    o.matrix_world=Matrix(look(p,d).tolist()); return o
def duelo_monta(s):
    import guardias as GD
    s.limpia(); LU.mats2(); s.act='duelo'; f=lambda X,Y:.10*(K.ruido(X,Y,3.2,2)-.5)*sm(np.hypot(X,Y),.0,3.)+.03*(K.ruido(X,Y,.9,6)-.5)+7.*sm(np.hypot(X,Y),16,90)*K.ruido(X,Y,60,4)**1.4+60*sm(np.hypot(X,Y),120,480)*K.suave(X,Y,240,6)
    K.terreno('duelo',f,lambda X,Y,H,sl,S,i:K.mez(K.mez(S('Ground048',2.4,1,.8,'#4a3d30'),S('Ground068',2.0,1,.8,'#3c3027'),sm(K.ruido(X,Y,4,3),.4,.62)),S('Grass004',2.,.8,.7,'#3c4428'),sm(K.ruido(X,Y,6,9)+.12*sm(np.hypot(X,Y),4,12),.60,.70)*sm(np.hypot(X,Y),2.4,4.2)),14,120,700,(3072,2048,1024),(260,220,160))
    for m in bpy.data.materials:
        if m.name.startswith('duelo_0'): mojado(m)
    L=LU.Lugar('duelo'); L.h=f; ok=lambda x,y:(np.hypot(x,y)>3.4)
    LU.hierba(L,lambda x,y:ok(x,y)&(K.ruido(x,y,6,9)+.12*sm(np.hypot(x,y),4,12)>.61)&(np.hypot(x-2.7,y+4.9)>1.4),(-16,16,-9,30),1500,3,'pasto',.42,.45); r=np.random.RandomState(3); P=[(x,y) for x,y in r.uniform((-16,-5),(16,30),(60,2)) if np.hypot(x,y)>4.6 and np.hypot(x+3,y+3)>2.4]; LU.rocas(L,P,.12,.8,'roca',2)
    for i in range(30): a=radians(-110+i*220/29+r.uniform(-4,4)); d=r.uniform(38,80); L.planta(LU.araucaria(i%3,r.uniform(13,20),1),LU.dispersa(np.array([[sin(a)*d,cos(a)*d]]),f,i))
    s.fuegos=[(-5.6,9.5),(6.4,11.),(1.2,15.),(-12,7.)]; 
    for x,y in s.fuegos: L.pon(K.fogata(.5),x,y); L.fuego.append((x,y,float(f(np.array([x]),np.array([y]))[0])+.1,1.15)); L.humo.append((x,y,1.4,1.3))
    L.fin(); s.gs=[]
    for n,x,gi in (('vikingo',-1.12,90),('samurai',1.12,-90)):
        g=GR.Guerrero(n); co=GD.guardia(n,-.4,x,0.,lambda t,x=x:(np.array([-x,0,1.5]),),9.6,None,gi,130); CO.arma(g,n,-.4,(x,0.),0.,0,co)
        if n=='vikingo': g.armas[1].fn=CO.rodela_puno()
        s.gs.append(g); [humedo(o,.7) for o in g.objs()]
    h=dict(hdri='EveningSkyHDRI032A',sol=(-30,24),sc=(.55,.72,1.),sf=.55,cf=.030,ang=3.); cielo(h); s.h3=dict(h,exp=.9)
    s.rim=lampara('luna','AREA',(3.2,5.6,4.2),(.45,.80,.40),330,(.50,.70,1.),3.); s.rim2=lampara('luna2','AREA',(-4.6,3.4,2.8),(-.75,.6,.30),170,(1.,.48,.18),1.6); s.rel=lampara('rel','AREA',(-.5,-6.,3.4),(-.05,-.85,.45),46,(.62,.78,1.),4.)
    s.ray=lampara('rayo','SUN',(0,0,40),(-.35,.55,.62),0,(.72,.84,1.),1.5); s.fl=[lampara(f'f{i}','POINT',(x,y,.9),(0,0,1),260,(1.,.42,.12),.35) for i,(x,y) in enumerate(s.fuegos)]
    json.dump(dict(fuego=L.fuego,humo=L.humo,aves=[],spray=[]),open('/tmp/w/esc/duelo.json','w'),default=float)
def duelo_pon(s,t):
    for g in s.gs: g.update(t)
    k=rayo(t); s.ray.data.energy=5.5*k; w=bpy.data.worlds['cielo'].node_tree.nodes['Background']; w.inputs[1].default_value=(.030+.30*k)*.45
    for i,l in enumerate(s.fl): l.data.energy=260*(1+.14*sin(t*13+i*2)+.10*sin(t*23+i))
    for m in bpy.data.materials:
        if m.name.startswith('duelo_0'): m.node_tree.nodes['gotas'].inputs['W'].default_value=t*9
    camara_pon(G.CAM['duelo'](t))
def camara_pon(c):
    pos,tg,fv,ro=c; M=mirada(pos,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2); return M
Real.duelo3=duelo_monta; Real.duelo_pon=duelo_pon
# ================= luces que acompanan a cada guerrero, y fuego de los hogares
RELL=dict(taino=(1,55,120),azteca=(-1,45,110),maya=(-1,75,150),inca=(-1,50,110),guarani=(-1,95,190),mapuche=(-1,45,110),caribe=(1,85,170),muisca=(1,60,130))
def _pueblo3(s,n,gente=True):
    s.pueblo(n,gente); h=s.h3=HORA[n]; cielo(h); s.ag=agua(h,s.L.h) if h.get('agua') else None; sg,a,b=RELL[n]; c=h['sc']; m=[x*.5+.5 for x in c]
    s.lk=[lampara('clave','AREA',(0,0,3),(0,-1,.5),a*1.7,m,2.6),lampara('contra','AREA',(0,0,3),(0,1,.5),b,c,1.6)]; [setattr(o,'visible_camera',False) for o in s.lk]
    for i,(x,y,z,k) in enumerate(s.L.fuego[:6]): lampara(f'hogar{i}','POINT',(x,y,z+.45),(0,0,1),90*k,(1.,.45,.14),.25)
def _coloca(s,t,cam=None):
    n=s.act; s.g.update(t); [f.update(p,t) for f,p in s.vec]; s.anima(t)
    if s.ag: mueve_agua(s.ag,t)
    p=np.asarray(s.g.p.pose['pos'],float); sg=RELL[n][0]
    for o,q in zip(s.lk,((sg*2.6,-3.6,3.0),(-sg*1.7,3.0,2.9))): P=p+np.array(q); o.matrix_world=Matrix(look(P,P-p-[0,0,1.1]).tolist())
    return camara_pon(cam or G.CAM[n](t))
Real.pueblo3=_pueblo3; Real.coloca=_coloca
# ================= los ocho y sus ejercitos en la gran llanura
from especial import t_ej,pos_ej,NEJ
def plaza3(s,n):
    import guardias as GD
    s.limpia(); LU.mats2(); L=s.L=LU.llanura(n=='final'); s.gs=[]; s.ej=[]; s.act=n; h=s.h3=HORA[n]; cielo(h)
    for i,q in enumerate(G.ORD):
        g=GR.Guerrero(q); x,y,z=(G.XF[i],0.,0.) if n=='fila' else G.FILAF([0,5,6,3,4,1,2,7].index(i)); t0=G.T_FILA if n=='fila' else G.T_FINAL
        co=GD.guardia(q,t0,x,y,G.CAM[n],12.6 if n=='fila' else 8.4,None if n=='fila' else G.T_ALZA,0. if n=='fila' else -x*2.2); CO.arma(g,q,t0,(x,y),z,i,co); s.gs.append(g)
        if n=='fila':
            [g.update(t0+3.+k/24) for k in range(-3,1)]; o=aligera(hornea(g.objs(),'ej_'+q),.35); o.hide_render=True; A=T(-x,-y,0); hs=[]
            for k,w in enumerate(g.pelos): d=w.obj.data.copy(); hs.append(d)
            for k in range(NEJ):
                X,Y=pos_ej(i,k); c=[copia(o,T(X,Y,0)@A)]
                for d in hs: a=bpy.data.objects.new('pj',d); bpy.context.scene.collection.objects.link(a); c.append(a)
                [setattr(a,'hide_render',True) for a in c]; s.ej.append((c,t_ej(i,k),T(X,Y,0),A))
    c=h['sc']; s.lk=[lampara('clave','AREA',(-3.5,-9,5.),(-.35,-.8,.45),1050 if n=='fila' else 950,[x*.4+.6 for x in c],5.),lampara('contra','AREA',(3.5,6.5,4.5),(.35,.8,.45),420,c,4.)]; [setattr(o,'visible_camera',False) for o in s.lk]
    for i,(x,y,z,k) in enumerate(L.fuego[:8]): lampara(f'hogar{i}','POINT',(x,y,z+.45),(0,0,1),160*k,(1.,.45,.14),.25)
    json.dump(dict(fuego=L.fuego,humo=L.humo,aves=L.aves,spray=[]),open(s.out+n+'.json','w'),default=float)
def grupo_pon(s,t):
    [g.update(t) for g in s.gs]
    for j,(cs,te,A,B) in enumerate(s.ej):
        k=G.back((t-te)/.28,1.2) if t>te else 0; w=2*pi/(1.5+.13*(j%7)); m=np.eye(4); m[0,2]=.016*sin(t*w*.5+j*2.4); m[1,2]=.020*sin(t*w+j*1.7); m[2,2]=1+.008*sin(t*w*1.2+j)
        for c in cs: c.hide_render=k<=.02; c.matrix_world=Matrix((A@m@R('z',(j*47)%17-8)@S(max(k,.02)*(.95+.012*(j%9)))@B).tolist())
    return camara_pon(G.CAM[s.act](t))
Real.plaza3=plaza3; Real.grupo_pon=grupo_pon
# ================= mapa: la Tierra con relieve, mar brillante, nubes que dan sombra y ocho tierras que se encienden
def tierra_monta(s):
    import america as A
    from especial import alturas
    s.limpia(); s.act='america'; H=alturas(); sc=bpy.context.scene; TD='/tmp/w/tierra/'
    def nodo(n): m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; return m,nt,nt.nodes,nt.links.new,nt.nodes['Principled BSDF']
    c=cv2.imread('/home/user/w/bm/BlueMarble_ShadedRelief_Bathymetry.jpg').astype(np.float32)/255; mar=cv2.imread('/tmp/w/esc/mar.png',0).astype(np.float32)/255; lin=c**2.2; lin=np.where(mar[...,None]>.5,lin*1.75,lin*np.array([1.9,1.5,1.1],np.float32)+np.array([.030,.014,.003],np.float32)); cv2.imwrite(TD+'col.png',(np.clip(lin,0,1)**(1/2.2)*255).astype(np.uint8)); cv2.imwrite(TD+'mar.png',(mar*255).astype(np.uint8)); hh=np.clip(H/5,0,1); cv2.imwrite(TD+'alt.png',(hh*65535).astype(np.uint16))
    # zonas: mascara suave que sigue la costa
    yy,xx=np.mgrid[:1024,:1024].astype(np.float32); la=37-(yy+.5)/1024*95; lo=-125+(xx+.5)/1024*95; nz_=K.ruido(xx,yy,60,3); ml=cv2.resize(mar,(1024,1024),interpolation=cv2.INTER_AREA)
    for k,(t0,pts,co) in A.ZON.items():
        m=np.zeros((1024,1024),np.float32)
        for a,b,r in pts: m+=np.exp(-(((lo-b)*cos(radians(a)))**2+(la-a)**2)/(r*r)*1.1)
        m=sm(m+.30*(nz_-.5),.30,.85)*ml; hal=cv2.GaussianBlur(m,(0,0),10); bo=np.clip(cv2.GaussianBlur((m>.35).astype(np.float32),(0,0),1.6)*(1-cv2.GaussianBlur((m>.35).astype(np.float32),(0,0),1.6))*4,0,1); cv2.imwrite(f'{TD}z_{k}.png',(np.clip(m*.13+hal*.20+bo*.55,0,1)*255).astype(np.uint8))
    m,nt,N,Lk,b=nodo('tierra'); I=b.inputs; ci=_img(nt,TD+'col.png'); Lk(ci.outputs[0],I['Base Color']); mi=_img(nt,TD+'mar.png',True); r=N.new('ShaderNodeMapRange'); r.inputs[3].default_value=.30; r.inputs[4].default_value=.92; Lk(mi.outputs[0],r.inputs[0]); Lk(r.outputs[0],I['Roughness']); I['Specular IOR Level'].default_value=.35
    al=_img(nt,TD+'alt.png',True); bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=1.1; bu.inputs['Strength'].default_value=.9; Lk(al.outputs[0],bu.inputs['Height']); t=N.new('ShaderNodeTexCoord'); w=N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=3.; w.inputs['Detail'].default_value=8; Lk(t.outputs['Object'],w.inputs[0]); b2=N.new('ShaderNodeBump'); b2.inputs['Distance'].default_value=.05; b2.inputs['Strength'].default_value=.5; Lk(w.outputs[0],b2.inputs['Height']); Lk(bu.outputs[0],b2.inputs['Normal']); Lk(b2.outputs[0],I['Normal'])
    prev=None; s.zn={}
    for k,(t0,pts,co) in A.ZON.items():
        z=_img(nt,f'{TD}z_{k}.png',True); mu=N.new('ShaderNodeVectorMath'); mu.operation='SCALE'; cv=N.new('ShaderNodeVectorMath'); cv.operation='SCALE'; q=N.new('ShaderNodeCombineXYZ'); cc=s2l(hexc(co))*.75+np.array([1.,.52,.12])*.25; [setattr(q.inputs[j],'default_value',float(cc[j])) for j in range(3)]; Lk(q.outputs[0],cv.inputs[0]); Lk(z.outputs[0],cv.inputs['Scale']); Lk(cv.outputs[0],mu.inputs[0]); mu.inputs['Scale'].default_value=0; s.zn[k]=mu
        if prev: ad=N.new('ShaderNodeVectorMath'); Lk(prev.outputs[0],ad.inputs[0]); Lk(mu.outputs[0],ad.inputs[1]); prev=ad
        else: prev=mu
    Lk(prev.outputs[0],I['Emission Color']); I['Emission Strength'].default_value=1.
    def esf(n,H_,r0,la0,la1,lo0,lo1,ny,nx,mat):
        la=np.linspace(la0,la1,ny); lo=np.linspace(lo0,lo1,nx); LO,LA=np.meshgrid(lo,la); h=cv2.resize(H_,(nx,ny),interpolation=cv2.INTER_AREA) if H_ is not None else 0; r=r0+h*.62; a,b=np.radians(LA),np.radians(LO+77); V=np.stack([r*np.cos(a)*np.sin(b),-r*np.cos(a)*np.cos(b),r*np.sin(a)],-1).reshape(-1,3); ix=np.arange(nx*ny).reshape(ny,nx); f=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,4); u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(1,0,ny)); defmat(mat,'#808080') if mat not in geo.MATS else 0; return mkobj(n,V,f,np.stack([u,v],-1).reshape(-1,2),np.zeros(len(f),int),np.ones(len(f),bool),[mat])
    s.tie=esf('tierra',H,100.,37,-58,-125,-30,1500,1500,'tierra')
    # a ras de suelo el relieve es suave y ancho; desde lejos se exagera para que se lea
    h1=cv2.resize(H,(1500,1500),interpolation=cv2.INTER_AREA); h2=cv2.GaussianBlur(h1,(0,0),2.2)*.20+h1*.05; me=s.tie.data; V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); V=V/np.linalg.norm(V,axis=1,keepdims=True)*(100+h2.reshape(-1,1)); s.tie.shape_key_add(name='b'); kb=s.tie.shape_key_add(name='bajo'); kb.data.foreach_set('co',V.astype(np.float32).ravel())
    e=cv2.imread(TD+'earth-blue-marble.jpg').astype(np.float32)/255; cv2.imwrite(TD+'glob.png',(np.clip((e**2.2)*np.array([1.3,1.2,1.2],np.float32),0,1)**(1/2.2)*255).astype(np.uint8)); m,nt,N,Lk,b=nodo('globo'); Lk(_img(nt,TD+'glob.png').outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.6; esf('globo',None,99.85,90,-90,-180,180,180,360,'globo')
    # nubes
    m,nt,N,Lk,b=nodo('nubes'); im=_img(nt,TD+'clouds.png'); im.image.alpha_mode='CHANNEL_PACKED'; b.inputs['Base Color'].default_value=(.95,.95,.97,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; t=N.new('ShaderNodeTexCoord'); w=N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=.55; w.inputs['Detail'].default_value=10; w.inputs['Roughness'].default_value=.62; Lk(t.outputs['Object'],w.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.34; r.inputs[2].default_value=.62; Lk(w.outputs[0],r.inputs[0]); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; Lk(im.outputs[1],mu.inputs[0]); Lk(r.outputs[0],mu.inputs[1]); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.06; mr.inputs[2].default_value=.62; mr.inputs[4].default_value=.93; Lk(mu.outputs[0],mr.inputs[0]); Lk(mr.outputs[0],b.inputs['Alpha']); bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.7; Lk(mu.outputs[0],bu.inputs['Height']); Lk(bu.outputs[0],b.inputs['Normal'])
    s.nub=esf('nubes',None,100.95,90,-90,-180,180,240,480,'nubes')
    w=bpy.data.worlds.get('cielo') or bpy.data.worlds.new('cielo'); sc.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); N=w.node_tree.nodes; b=N.new('ShaderNodeBackground'); b.inputs[0].default_value=(.10,.16,.32,1); b.inputs[1].default_value=.10; o=N.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0],o.inputs[0]); s.solt=lampara('solt','SUN',(0,0,0),(1,0,0),6.5,(1.,.90,.78),.6); s.h3=dict(exp=0)
def sol_tierra(t):
    """amanecer: el sol sube por el este y va barriendo el continente"""
    k=float(sm(t,7.8,12.6)); sl=radians(-77+82-44*k); f=radians(10+6*k); return np.array([cos(f)*sin(sl+radians(77)),-cos(f)*cos(sl+radians(77)),sin(f)])
def tierra_pon(s,t):
    import america as A
    s.tie.data.shape_keys.key_blocks['bajo'].value=max(1-float(sm(t,8.9,11.1)),float(sm(t,16.5,17.6)))
    M,fv=A.camara(t); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2); o.data.clip_end=4000; o.data.clip_start=.05; d=sol_tierra(t); k=float(sm(t,7.8,11.)); s.solt.matrix_world=Matrix(look((0,0,0),d).tolist()); s.solt.data.color=(1.,.62+.32*k,.36+.52*k); s.nub.matrix_world=Matrix(R('z',(t-12)*.28-1.5).tolist())
    for i,(n,(t0,pts,co)) in enumerate(A.ZON.items()): e=t-t0; s.zn[n].inputs['Scale'].default_value=0 if e<0 else (min(1,e*7)*(1.0+2.6*exp(-e*3.4)+.12*sin(t*3+i)))*(1-.5*float(sm(t,16.4,17.3)))
    return M,fv
Real.tierra3=tierra_monta; Real.tierra_pon=tierra_pon
# ================= cuadro del torneo tallado en piedra
def cuadro_monta(s):
    s.limpia(); LU.mats2(); s.act='cuadro'; K.foto_mat('muro_p','Plaster001','#857560'); K.foto_mat('losa_p','Rock051','#9a8a72'); K.foto_mat('nicho_p','Rock035','#4a4038'); m=MB(); r=np.random.RandomState(3)
    X4=[-1.17,-.39,.39,1.17]; Y=[1.70,1.18,.66,.14]; cx=.80
    m.box(7,.6,8,'muro_p',T(0,.40,2.2),0,.5)
    for i in range(5):   # sillares del marco
        for sx in (-1,1): m.box(.34,.34,1.02+r.uniform(-.04,.04),'losa_p',T(sx*1.86,.05,-.35+i*1.08)@R('z',r.uniform(-2,2)),.03,.9)
    m.box(3.9,.42,.30,'losa_p',T(0,.02,4.02),.04,.8); m.box(3.9,.52,.22,'losa_p',T(0,0,-.28),.04,.8)
    s.nom=[]; f=bpy.data.fonts.load('/tmp/w/fonts/anton.ttf'); K.foto_mat('letra_p','Plaster001','#f0cf86')
    for i,q in enumerate(G.ORD):
        sx=-1 if i<4 else 1; x,z=sx*cx,Y[i%4]+.35; m.box(1.22,.12,.40,'losa_p',T(x,.07,z)@R('y',r.uniform(-.5,.5)),.025,.9); m.box(1.06,.10,.28,GR and COL_P[q],T(x,.035,z),.02,.8)
        c=bpy.data.curves.new('n_'+q,'FONT'); import rotulos as RO; c.body=RO.NOM[q][0]; c.font=f; c.size=.29; c.space_character=1.16; c.offset=-.003; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=.012; c.bevel_depth=.0025; o=bpy.data.objects.new('n_'+q,c); bpy.context.scene.collection.objects.link(o); o.matrix_world=Matrix((T(x,-.035,z)@R('x',90)).tolist()); c.materials.append(material('letra_p')); bpy.context.view_layer.update(); w=o.dimensions[0]; 
        if w>.96: o.scale=(.96/w,1,1); o.matrix_world=Matrix((T(x,-.035,z)@R('x',90)@np.diag([.96/w,1,1,1])).tolist())
    s.fg=[]; s.niv=[]
    for i,x in enumerate(X4):   # cuatro nichos con pebetero
        z=3.10; m.box(.66,.16,.90,'losa_p',T(x,.06,z),.03,.9); m.box(.52,.10,.74,'nicho_p',T(x,.018,z),.02,.9); m.lathe([(0,0),(.10,0),(.07,.05),(.075,.10),(.17,.20),(.16,.205),(0,.16)],'cobre',24,T(x,-.13,z-.34)); s.fg.append((x,-.13,z-.17))
    # surcos tallados: rutas (distancia acumulada en el atributo) por donde corre el fuego
    R_=[]; yc=2.36
    for i in range(8): sx=-1 if i<4 else 1; z=Y[i%4]+.35; R_.append([(sx*(cx-.62),z),(sx*.055,z),(sx*.055,yc)])
    for x in X4: R_.append([(np.sign(x)*.055,yc),(x,yc),(x,2.62)])
    V=[];F=[];U=[]
    for j,P in enumerate(R_):
        d0=0 if j<8 else 3.2
        for (x0,z0),(x1,z1) in zip(P[:-1],P[1:]):
            l=np.hypot(x1-x0,z1-z0); n=max(int(l/.03),1); t=np.array([x1-x0,z1-z0])/max(l,1e-6); o=np.array([-t[1],t[0]])*.022
            for k in range(n): a=np.array([x0,z0])+t*l*k/n; b=np.array([x0,z0])+t*l*(k+1)/n; q=len(V); V+=[(a[0]-o[0],.097,a[1]-o[1]),(b[0]-o[0],.097,b[1]-o[1]),(b[0]+o[0],.097,b[1]+o[1]),(a[0]+o[0],.097,a[1]+o[1])]; F.append([q,q+1,q+2,q+3]); U+=[d0+l*k/n,d0+l*(k+1)/n,d0+l*(k+1)/n,d0+l*k/n]
            d0+=l
    geo.defmat('surco','#120c08') if 'surco' not in geo.MATS else 0; mt=bpy.data.materials.new('surco'); mt.use_nodes=True; nt=mt.node_tree; N=nt.nodes; Lk=nt.links.new; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(.01,.007,.005,1); at=N.new('ShaderNodeAttribute'); at.attribute_name='d'; mr=N.new('ShaderNodeMapRange'); mr.name='av'; Lk(at.outputs['Fac'],mr.inputs[0]); mr.inputs[3].default_value=1; mr.inputs[4].default_value=0; no=N.new('ShaderNodeTexNoise'); no.name='llama'; no.noise_dimensions='4D'; no.inputs['Scale'].default_value=9; tc=N.new('ShaderNodeTexCoord'); Lk(tc.outputs['Object'],no.inputs[0]); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; Lk(mr.outputs[0],mu.inputs[0]); Lk(no.outputs[0],mu.inputs[1]); m2=N.new('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=5.5; Lk(mu.outputs[0],m2.inputs[0]); b.inputs['Emission Color'].default_value=(1.,.27,.035,1); Lk(m2.outputs[0],b.inputs['Emission Strength']); s.sur=N
    V=np.array(V,float); V[:,1]=.092; o=mkobj('surcos',V,np.array(F),np.zeros((len(V),2)),np.zeros(len(F),int),np.zeros(len(F),bool),['surco']); o.data.attributes.new('d','FLOAT','POINT').data.foreach_set('value',np.array(U,np.float32)); m.obj('muro')
    w=bpy.data.worlds.get('cielo') or bpy.data.worlds.new('cielo'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); N=w.node_tree.nodes; b=N.new('ShaderNodeBackground'); b.inputs[0].default_value=(.20,.26,.42,1); b.inputs[1].default_value=.22; ow=N.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0],ow.inputs[0]); s.h3=dict(exp=0)
    s.ant=[lampara(f'ant{i}','POINT',(sx*2.25,-1.0,1.7),(0,0,1),85,(1.,.52,.20),.12) for i,sx in enumerate((-1,1))]+[lampara('luna','AREA',(-2.5,-3.,6.),(-.4,-.5,.8),60,(.55,.68,1.),2.),lampara('frente','AREA',(-.8,-5.5,3.4),(-.1,-.9,.35),150,(1.,.78,.55),2.5)]; [setattr(q,'visible_camera',False) for q in s.ant]; s.lf=[lampara(f'pl{i}','POINT',(x,y-.05,z+.14),(0,0,1),0,(1.,.48,.14),.07) for i,(x,y,z) in enumerate(s.fg)]
    json.dump(dict(fuego=s.fg),open(s.out+'cuadro.json','w'),default=float)
COL_P={q:'nicho_p' for q in G.ORD}
T_PLZ=[58.62+i*.17 for i in range(4)]
def cuadro_pon(s,t):
    d=t-G.T_CUADRO; a=float(np.interp(d,[.15,1.0,1.5],[0,3.2,5.2])); q=s.sur['av']; q.inputs[1].default_value=a-.12; q.inputs[2].default_value=a+.02; s.sur['llama'].inputs['W'].default_value=t*3.
    for i,l in enumerate(s.lf): e=t-T_PLZ[i]; l.data.energy=0 if e<0 else (9+22*exp(-e*6))*(1+.14*sin(t*15+i*2)+.1*sin(t*27+i))
    for i,l in enumerate(s.ant[:2]): l.data.energy=85*(1+.10*sin(t*12+i*3)+.08*sin(t*21+i))
    return camara_pon(G.CAM['cuadro'](t))
Real.cuadro3=cuadro_monta; Real.cuadro_pon=cuadro_pon
