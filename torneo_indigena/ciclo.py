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
        Lk(im.outputs[1],I['Alpha']); I['Roughness'].default_value=.62; I['Specular IOR Level'].default_value=.3; tr=N.new('ShaderNodeBsdfTranslucent'); mx=N.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.32; tp=N.new('ShaderNodeBsdfTransparent'); m2=N.new('ShaderNodeMixShader'); g=N.new('ShaderNodeHueSaturation'); g.inputs['Value'].default_value=1.35; g.inputs['Saturation'].default_value=1.15; Lk(im.outputs[0],g.inputs['Color']); Lk(g.outputs[0],tr.inputs[0])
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
            dc=_img(nt,mapa(src,'Color'),False,mp.outputs[0]); bw=N.new('ShaderNodeRGBToBW'); Lk(dc.outputs[0],bw.inputs[0]); md=float(np.median(K.foto(src))); mr=N.new('ShaderNodeMath'); mr.operation='DIVIDE'; mr.inputs[1].default_value=max(float(s2l(md)),.02); Lk(bw.outputs[0],mr.inputs[0]); v=N.new('ShaderNodeMixRGB'); v.blend_type='MULTIPLY'; v.inputs[0].default_value=.55; Lk(im.outputs[0],v.inputs[1]); Lk(mr.outputs[0],v.inputs[2]); Lk(v.outputs[0],I['Base Color'])
            h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); a=bump(h.outputs[0],.05 if i==0 else .2,.8,a); Lk(a,I['Normal'])
        else: h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); Lk(bump(h.outputs[0],3.,1.),I['Normal'])
    elif name=='malla':
        I['Metallic'].default_value=.95; I['Roughness'].default_value=.38; h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); Lk(bump(h.outputs[0],.006,1.),I['Normal'])
    elif im is not None:   # telas y texturas propias
        t=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6,6,6); Lk(t.outputs['UV'],mp.inputs[0]); a=nmap(_img(nt,mapa('Fabric061','NormalGL'),True,mp.outputs[0]),.9)
        h=N.new('ShaderNodeRGBToBW'); Lk(im.outputs[0],h.inputs[0]); a=bump(h.outputs[0],.004,.6,a); a=bump(ruidito(9,4),.012,.45,a); Lk(a,I['Normal']); I['Sheen Weight'].default_value=.25; I['Roughness'].default_value=.85
        v=N.new('ShaderNodeMixRGB'); v.blend_type='MULTIPLY'; v.inputs[0].default_value=.6; q=N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position=.34; q.color_ramp.elements[0].color=(.42,.36,.29,1); q.color_ramp.elements[1].position=.60; Lk(ruidito(4,8),q.inputs[0]); Lk(im.outputs[0],v.inputs[1]); Lk(q.outputs[0],v.inputs[2]); Lk(v.outputs[0],I['Base Color'])
    else: Lk(bump(ruidito(30,6),.004,.6),I['Normal'])
    return m
geo.getmat=material
for m_ in (K,LU,GR,FI,PE): m_.getmat=material
class _NoSombra:
    def __init__(s,*a,**k): pass
    def render(s,*a): pass
import escena as ES, especial as EP
ES.Sombra=EP.Sombra=_NoSombra
# ------------- hora del dia de cada pueblo: cielo, sol (azimut desde +Y, altura), color y fuerza
HORA=dict(
 taino=dict(hdri='MorningSkyHDRI007A',sol=(24,13),sc=(1.,.74,.46),sf=5.5,cf=.9,exp=.0,niebla=(.0035,(.95,.80,.68)),agua=dict(z=-.24,hond='#0a5f6a',bajo='#39b8b0',ola=.05,esc=1.)),
)
def cielo(h):
    s=bpy.context.scene; w=bpy.data.worlds.get('cielo') or bpy.data.worlds.new('cielo'); s.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); N=nt.nodes; Lk=nt.links.new
    f=glob.glob(f"/tmp/w/hdri/{h['hdri']}/*4K_HDR.exr")[0]; e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(f,check_existing=True)
    if '_saz' not in h:
        p=OpenEXR.File(f).parts[0].channels; im=list(p.values())[0].pixels[...,:3] if len(p)==1 else np.stack([p[c].pixels for c in 'RGB'],-1); k=np.nan_to_num(im.astype(np.float32).mean(2),posinf=100); H,W=k.shape; md=float(np.median(k[H//10:H//2])); q=cv2.GaussianBlur(np.minimum(k[:H//2],md*40),(0,0),12); j=int(np.argmax(q)); h['_saz']=(j%W)/W; h['_md']=md
    # en Blender: u=.5 mira a -Y... direccion d -> u = atan2(d.y,-d.x)/2pi+.5
    d=G.dirs(*h['sol']); u=np.arctan2(d[1],-d[0])/(2*np.pi)+.5; t=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.vector_type='POINT'; mp.inputs['Rotation'].default_value=(0,0,-(h['_saz']-u)*2*np.pi); Lk(t.outputs[0],mp.inputs[0]); Lk(mp.outputs[0],e.inputs[0]); b=N.new('ShaderNodeBackground'); Lk(e.outputs[0],b.inputs[0]); b.inputs[1].default_value=h['cf']*.45/h['_md']; o=N.new('ShaderNodeOutputWorld'); Lk(b.outputs[0],o.inputs[0]); w.cycles.sampling_method='AUTOMATIC'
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
RAYOS=[(.62,.9),(2.62,.55),(4.55,1.),(6.95,.8)]   # relampagos (instante, fuerza)
def rayo(t): return sum(k*(np.exp(-((t-a)/.035)**2)+.75*np.exp(-((t-a-.13)/.05)**2)+.30*np.exp(-max(t-a-.13,0)*7)*(t>a+.13)) for a,k in RAYOS)
G.CAM['duelo']=G.Pista([(0,(2.9,-5.5,.62),(.0,0,1.16),50,-2),(1.55,(.5,-5.2,.90),(0,0,1.22),49,0),(2.15,(.42,-1.75,1.52),(-1.0,.0,1.50),46,0),(2.70,(.24,-1.70,1.55),(-1.02,.0,1.52),45,0),(3.10,(.0,-1.95,1.36),(.92,.0,1.36),46,0),(3.75,(-.22,-2.05,1.40),(.98,.0,1.36),45,0),(4.7,(-2.5,-4.3,.85),(.0,0,1.18),49,0),(6.4,(-3.7,-2.3,1.25),(.15,0,1.14),46,1),(G.T_ROTO+.3,(-4.0,-1.35,1.55),(.3,0,1.16),47,2)])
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
    k=rayo(t); s.ray.data.energy=5.5*k; w=bpy.data.worlds['cielo'].node_tree.nodes['Background']; w.inputs[1].default_value=(.030+.30*k)*.45/s.h3['_md'] if '_md' in s.h3 else .02
    for i,l in enumerate(s.fl): l.data.energy=260*(1+.14*sin(t*13+i*2)+.10*sin(t*23+i))
    for m in bpy.data.materials:
        if m.name.startswith('duelo_0'): m.node_tree.nodes['gotas'].inputs['W'].default_value=t*9
    camara_pon(G.CAM['duelo'](t))
def camara_pon(c):
    pos,tg,fv,ro=c; M=mirada(pos,tg,fv,ro); o=bpy.context.scene.camera; o.matrix_world=Matrix(M.tolist()); o.data.lens=18/np.tan(np.radians(fv)/2); return M
Real.duelo3=duelo_monta; Real.duelo_pon=duelo_pon
