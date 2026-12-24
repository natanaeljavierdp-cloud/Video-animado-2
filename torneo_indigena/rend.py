import bpy, numpy as np, os
from geo import *
HERE=os.path.dirname(os.path.abspath(__file__))
def setup(aa='8',res=(1080,1920)):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s=bpy.context.scene; r=s.render; r.engine='BLENDER_WORKBENCH'; r.resolution_x,r.resolution_y=res; r.resolution_percentage=100; r.fps=24
    sh=s.display.shading; l=bpy.context.preferences.studio_lights.load(HERE+'/night.sl','STUDIO'); sh.light='STUDIO'; sh.studio_light=l.name
    sh.color_type='TEXTURE'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.cavity_ridge_factor=.35; sh.cavity_valley_factor=1.1; sh.curvature_ridge_factor=.45; sh.curvature_valley_factor=.7
    sh.show_shadows=False; sh.show_specular_highlight=True; sh.show_backface_culling=False; sh.show_object_outline=False
    s.display.render_aa=aa; bpy.context.view_layer.use_pass_z=True; s.view_settings.view_transform='Standard'
    r.film_transparent=True; r.image_settings.media_type='MULTI_LAYER_IMAGE'; r.image_settings.file_format='OPEN_EXR_MULTILAYER'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='ZIPS'
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); s.collection.objects.link(o); s.camera=o; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_end=4000; c.clip_start=.1
    return s
def cam(pos,tgt,fov=45,roll=0):
    o=bpy.context.scene.camera; pos=np.asarray(pos,float); m=look(pos,pos-np.asarray(tgt,float))
    if roll: m=m@R('z',roll)
    from mathutils import Matrix
    o.matrix_world=Matrix(m.tolist()); o.data.lens=18/np.tan(np.radians(fov)/2); return m
import OpenEXR
def shot(fn='/dev/shm/f.exr'):
    s=bpy.context.scene; s.render.filepath=fn; bpy.ops.render.render(write_still=True)
    f=OpenEXR.File(fn); return f.parts[0].channels['ViewLayer.Combined'].pixels.astype(np.float32), f.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(np.float32)
def l2s(x): x=np.clip(x,0,1); return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def save(im,fn):
    import cv2
    a=im[...,3:4]; rgb=im[...,:3]+(1-a)*np.array([.012,.02,.05]); cv2.imwrite(fn,(l2s(rgb)*255)[...,::-1].astype(np.uint8))
def luces(M,sun=(.6,-.5,.6),sc=(1.2,1.1,.95),amb=(.2,.2,.22),sky=(.25,.28,.33),rim=None,gnd=(.10,.07,.05)):
    """luces fijas al mundo (Workbench trabaja en espacio de camara): se reorientan en cada cuadro"""
    ps=bpy.context.preferences.system; ps.use_studio_light_edit=True; Rv=M[:3,:3]
    for l,(d,c,s_,q) in zip(ps.solid_lights,[(sun,sc,[x*.25 for x in sc],0.),((0,0,1),sky,(0,0,0),.6),((0,0,-1),gnd,(0,0,0),.7),rim or ((0,1,0),(0,0,0),(0,0,0),0.)]):
        l.use=True; l.direction=nz(np.asarray(d,float)@Rv).tolist(); l.diffuse_color=c; l.specular_color=s_; l.smooth=q
    ps.light_ambient=amb
