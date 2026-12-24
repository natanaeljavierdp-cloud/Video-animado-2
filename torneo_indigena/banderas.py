"""Banderas de tela 3D que ondean: 48 fotogramas en bucle por pais"""
from rend import *; import cv2,sys; from geo import *
O='/tmp/w/ban/'; os.makedirs(O,exist_ok=True)
C=['cu','pr','do','mx','gt','hn','bz','sv','pe','bo','ec','py','br','cl','ar','ve','co']
setup('8',(440,340)); sc=bpy.context.scene
for c in C:
    im=cv2.imread(f'/tmp/w/flags/{c}.png',-1); h,w=im.shape[:2]; im=im[...,:3] if im.shape[2]==4 else im
    f=cv2.resize(cv2.imread('/tmp/w/tex/Fabric061/Fabric061_1K-JPG_Color.jpg',0),(1024,int(1024*h/w))).astype(float); q=cv2.resize(im,(1024,int(1024*h/w)),interpolation=cv2.INTER_AREA)*(1+(f/f.mean()-1)*.35)[...,None]; cv2.imwrite(f'{O}_t_{c}.png',np.clip(q,0,255).astype(np.uint8)); defmat('b_'+c,None,f'{O}_t_{c}.png',.6)
    A=min(max(h/w,.5),.75); nu,nv=72,44; u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij'); ix=np.arange(nu*nv).reshape(nu,nv); fc=np.stack([ix[:-1,:-1],ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,4)
    o=mkobj(c,np.zeros((nu*nv,3)),fc,np.stack([u,v],-1).reshape(-1,2),np.zeros(len(fc),int),np.ones(len(fc),bool),['b_'+c]); m=MB(); m.tube([(-.51,0,-A/2-.10),(-.51,0,A/2+.07)],.013,'madera_b',10); defmat('madera_b','#7a5228',rough=.4); m.sph(.024,'oro_b',T(-.51,0,A/2+.08),10); defmat('oro_b','#e0a530',rough=.2); p=m.obj(c+'p')
    M=cam((.0,-2.6,.05),(0,0,-.01),24.5); sc.camera.data.clip_start=.1; luces(M,(-.55,-.7,.6),(1.25,1.2,1.1),(.30,.31,.34),(.25,.26,.3))
    for i in range(48):
        ph=2*pi*i/48; k=u**.8; y=.075*k*np.sin(u*7.2-ph*1+v*.9)+.030*k*np.sin(u*13-2*ph+v*2.2); x=u-.5-.045*k*np.cos(u*7.2-ph)**2*u; z=(v-.5)*A-.035*u*u+.018*k*np.sin(u*6-ph+.8); o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel()); o.data.update(); im,_=shot(f'/dev/shm/ban.exr'); a=im[...,3:]; r=l2s(im[...,:3]/np.maximum(a,1e-3)); cv2.imwrite(f'{O}{c}_{i:02d}.png',np.dstack([r[...,::-1]*255,a*255]).clip(0,255).astype(np.uint8))
    for x in (o,p): bpy.data.objects.remove(x)
