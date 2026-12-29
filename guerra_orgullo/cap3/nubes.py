"""Nubes volumetricas reales (Cycles, dispersion multiple) guardadas con transparencia. nubes.py SALIDA indice [muestras ancho]"""
from mats import *
out,i=sys.argv[1],int(sys.argv[2]); smp=int(sys.argv[3]) if len(sys.argv)>3 else 48; w=int(sys.argv[4]) if len(sys.argv)>4 else 768; os.makedirs(out,exist_ok=True); gpu=len(sys.argv)>5
s=motor((w,w//2),100,smp,gpu); s.render.film_transparent=True; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='16'; s.view_settings.view_transform='Standard'; s.view_settings.look='None'; s.cycles.max_bounces=12; s.cycles.volume_bounces=8; s.cycles.use_denoising=True
wd,_=cielo(k=.55,sol=(-128,30),ks=5.5,cs=(1,.70,.42)); 
m=bpy.data.materials.new('v'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; o=N(nt,'OutputMaterial'); v=N(nt,'VolumePrincipled'); L(v.outputs[0],o.inputs['Volume']); v.inputs['Color'].default_value=(.98,.975,.97,1); v.inputs['Anisotropy'].default_value=.35
tc=N(nt,'TexCoord'); P=tc.outputs['Object']; rg=np.random.RandomState(40+i)
def mat(op,a,b=None,c=None):
    n=N(nt,'Math',operation=op)
    for k,x in enumerate((a,b,c)):
        if x is None: continue
        if hasattr(x,'links'): L(x,n.inputs[k])
        else: n.inputs[k].default_value=x
    return n.outputs[0]
# suma de bolas (perfil de cumulo: base plana, copetes) deformada con ruido
d=None; K=11
for k in range(K):
    u=(k+.5)/K*2-1; x=u*3.1+rg.uniform(-.15,.15); r=(1.05*(1-abs(u)**1.8)+.35)*rg.uniform(.75,1.15); z=-.75+r*.62+rg.uniform(0,.35)*(1-abs(u)); y=rg.uniform(-.4,.4)
    q=N(nt,'VectorMath',operation='DISTANCE'); L(P,q.inputs[0]); q.inputs[1].default_value=(x,y,z); a=mat('SUBTRACT',1.,mat('DIVIDE',q.outputs[1],r)); d=a if d is None else mat('SMOOTH_MAX',d,a,.25)
def rn(sc,det,ro=.6): n=N(nt,'TexNoise'); mp=N(nt,'Mapping'); mp.inputs['Location'].default_value=tuple(rg.uniform(0,50,3)); L(P,mp.inputs[0]); L(mp.outputs[0],n.inputs[0]); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; return n.outputs[0]
e=mat('ADD',d,mat('MULTIPLY',mat('SUBTRACT',rn(1.1,8,.62),.5),1.75)); e=mat('ADD',e,mat('MULTIPLY',mat('SUBTRACT',rn(4.5,5,.6),.5),.55)); sp=N(nt,'SeparateXYZ'); L(P,sp.inputs[0]); base_=mat('MULTIPLY_ADD',sp.outputs[2],1.6,1.55); b2=N(nt,'MapRange'); b2.inputs[1].default_value=0; b2.inputs[2].default_value=.5; L(base_,b2.inputs[0]); e=mat('MULTIPLY',e,b2.outputs[0])
den=N(nt,'MapRange'); den.inputs[1].default_value=.10; den.inputs[2].default_value=.48; den.inputs[4].default_value=8.5; L(e,den.inputs[0]); L(den.outputs[0],v.inputs['Density'])
bx=MB(); bx.box(8.4,3.6,4.1,'#ffffff'); q=bx.obj('caja'); q.data.materials.clear(); q.data.materials.append(m)
import rend; rend.cam((0,-14,.0),(0,0,.25),13.6); s.cycles.volume_step_rate=.6; s.render.filepath=f'{out}/nube{i}.png'; import time; t=time.time(); bpy.ops.render.render(write_still=True); print('nube',i,time.time()-t)
