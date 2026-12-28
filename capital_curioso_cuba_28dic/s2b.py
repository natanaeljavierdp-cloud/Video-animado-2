from lib import *; import plan
PX,PY=-82.345,23.135
def plane(name,tex,x0,y0,x1,y1,z,blend,gain=1.):
    q=M(name,blend); im=q.img(tex,q.n('ShaderNodeUVMap').outputs[0]); q.emit(im.outputs[0],gain,im.outputs[1] if blend else None); return mesh(name,[(x0-PX,y0-PY,z),(x1-PX,y0-PY,z),(x1-PX,y1-PY,z),(x0-PX,y1-PY,z)],[(0,1,2,3)],q.m,uv=[(0,0),(1,0),(1,1),(0,1)])
def build():
    s=reset(.25); bloom(s,.4,1.1,.5); world(hdr=False,strength=1.,col=(.001,.003,.008)); s.eevee.use_raytracing=False
    q=M('mapa'); P=q.n('ShaderNodeSeparateXYZ',ins={0:q.n('ShaderNodeNewGeometry').outputs['Position']}); c=None
    for f,(x0,y0,x1,y1),gn in(('m0',(-100,8,-64,44),1.5),('m1',(-86,20,-78,28),2.0),('m2',(-82.75,22.60,-81.95,23.40),2.0)):
        uv=q.n('ShaderNodeCombineXYZ',ins={0:q.math('DIVIDE',q.math('SUBTRACT',P.outputs[0],x0-PX),x1-x0),1:q.math('DIVIDE',q.math('SUBTRACT',P.outputs[1],y0-PY),y1-y0)}).outputs[0]; im=q.img(A('tex/%s.png'%f),uv,'EXTEND' if f=='m0' else 'CLIP'); k=q.mix(1.,im.outputs[0],(gn,gn,gn),'MULTIPLY'); c=k if c is None else q.mix(im.outputs[1],c,k)
    q.emit(c,1.); mesh('mapa',[(-100-PX,8-PY,0),(-64-PX,8-PY,0),(-64-PX,44-PY,0),(-100-PX,44-PY,0)],[(0,1,2,3)],q.m)
    R=[]
    for i in range(3):
        q=M('anillo%d'%i,True); Al=q.driver(); q.emit(RED,9.,Al); g=Geo(); g.prism([(0,0)],0,0) if 0 else None; n=96; a=np.arange(n)*2*np.pi/n; v=np.vstack([np.c_[np.cos(a),np.sin(a),0*a],np.c_[np.cos(a)*.93,np.sin(a)*.93,0*a]]); o=mesh('an',v,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],q.m); R.append((o,Al,i))
    c=camera(40,None,clip=(.0005,200)); t0=plan.S['s2b']; dur=plan.S['s2c']-t0
    def up(t):
        u=t-t0; k=u/dur; e=ss(0,.86,k); d=math.exp(lerp(math.log(17.),math.log(.34),e))*(1-.07*max(0,k-.86)/.14); tl=lerp(math.radians(6),math.radians(33),ss(.35,1,k)); az=lerp(-.10,.22,ss(.2,1,k)); f=1-ss(.0,.55,k); tg=np.array((1.8*f,-1.6*f,0))
        look(c,tg+d*np.array((math.sin(az)*math.sin(tl),-math.cos(az)*math.sin(tl),math.cos(tl))),tg); 
        for o,Al,i in R:
            p=((u*1.15+i/3)%1); r=d*lerp(.012,.115,p); o.scale=(r,r,1); o.location=(0,0,.0012+.0002*i); Al.default_value=float(ss(.25,.45,k))*(1-p)**1.2
    return up
