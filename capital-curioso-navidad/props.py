import sys;sys.path.insert(0,'src')
from eng import *
def flags():
    W,H=640,640
    for c in('co','ve','mx','pr','do'):
        init();a=cv2.imread(f'assets/flags/{c}.png')
        if c=='mx':
            t=round(a.shape[1]*2/3);p=t-a.shape[0];a=cv2.copyMakeBorder(a,p//2,p-p//2,0,0,cv2.BORDER_REPLICATE)
        a=cv2.resize(a,(1080,720),interpolation=cv2.INTER_AREA);cv2.imwrite(f'assets/flags/{c}_32.png',a)
        NX,NY=90,60;m=mat(None,tex=f'{b3d.R}/assets/flags/{c}_32.png');uv=[(i/NX,j/NY) for j in range(NY+1) for i in range(NX+1)]
        U=np.array(uv);v=np.stack([U[:,0]*3,U[:,0]*0,U[:,1]*2],1);f=[(j*(NX+1)+i,j*(NX+1)+i+1,(j+1)*(NX+1)+i+1,(j+1)*(NX+1)+i) for j in range(NY) for i in range(NX)]
        o=obj('fl',v,f,m,True,uv)
        cyl(.045,3.65,mat((.75,.76,.8)),24,loc=(-.06,0,-1.5));sph(.10,mat((.95,.70,.22)),24,loc=(-.06,0,2.2));out=[]
        for k in range(60):
            t=2*math.pi*k/60;u=U[:,0];w=U[:,1];e=u**.75
            y=.33*e*np.sin(2*math.pi*1.35*u-t*2+.5*w)+.11*e*np.sin(2*math.pi*2.7*u-t*3+1.4*w);z=v[:,2]-.10*u**1.4+.035*e*np.sin(2*math.pi*1.1*u-t*2);x=u*2.93+.02*np.sin(t*2)*u
            o.data.vertices.foreach_set('co',np.stack([x,y,z],1).astype(np.float32).ravel());o.data.update()
            im=frame(dict(cam=(1.05,-8.2,.55),tgt=(1.42,0,.37),lens=44,lights=[L((-3,-6,5),(1,.96,.9),2.1,14,-1,0,.0),L((5,-3,1),(.8,.88,1.),.5,8)],amb_up=(.30,.30,.32),amb_dn=(.22,.22,.24),fogd=0,air=0,aos=.6,spec=.14,sat=1.0,expo=1.18),W,H,2,alpha=True)
            out.append((np.clip(im,0,1)*255+.5).astype(np.uint8))
        np.save(f'assets/flags/{c}.npy',np.stack(out));print(c,flush=True)
def gifts():
    init();e=gift((1.,1.,.86),(.80,.04,.06),(.98,.93,.85),loc=(0,0,-.43));e2=empty();e.parent=e2;out=[]
    # lazo rojo sobre caja dorada
    for o in list(e.children):bpy.data.objects.remove(o)
    e=gift((1.,1.,.86),(.98,.66,.16),(.86,.03,.06),loc=(0,0,-.43),parent=e2)
    for k in range(90):
        t=2*math.pi*k/90;e2.rotation_euler=(.30+.12*math.sin(t),.10*math.cos(t),t)
        im=frame(dict(cam=(0,-5.2,1.9),tgt=(0,0,.06),lens=46,lights=[L((-3,-4,5),(1,.9,.75),2.2,7,-1,0,.0),L((4,1,1.5),(.45,.6,1.),2.2,4),L((0,-2,-3),(1,.6,.25),.9,3)],amb_up=(.22,.22,.3),amb_dn=(.16,.10,.06),fogd=0,air=0,aos=1.2,spec=.7,sat=1.15,expo=1.15),640,640,2,alpha=True);out.append((np.clip(im,0,1)*255+.5).astype(np.uint8))
    np.save('assets/gift.npy',np.stack(out))
globals()[sys.argv[1]]();os._exit(0)
