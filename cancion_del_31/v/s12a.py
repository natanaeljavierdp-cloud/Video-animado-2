from deco import *; import plan
def build():
    s=reset(.15); bloom(s,.5,1.4,.6); world(.10,'wooden_lounge',(.6,.65,.9)); t0=plan.S['s12a']; plane(3,2.4,tx('WoodFloor040',1.6,rough=.5,mul=(.60,.40,.28),Coat_Weight=.35),(0,.3,0))
    nb,c=notebook(None,.19,.265,None,True,(.26,.045,.030),4); nb.location=(-.095,0,0); gltf('brass_candleholders',(-.25,.24,0),.2,h=.30); gltf('decorative_book_set_01',(.32,.36,0),-.3,h=.20) if os.path.exists(A('models/decorative_book_set_01/m.gltf')) else None; vueltiao(R=.19).location=(.27,.33,0)
    f=light('POINT',(-.25,.22,.36),5.5,(1.,.46,.14),.02); light('AREA',(.55,-.35,.75),5,(1.,.68,.40),.25,(0,0,0)); light('AREA',(-.6,-.5,.6),2.2,(.4,.55,1.),.4,(0,0,0)); gl=light('AREA',(0,0,.03),0,(1.,.45,.22),.16); gl.rotation_euler=(math.pi,0,0)
    r=np.random.default_rng(2); _,put,C0=cityglow(r,140,(-.5,.5),(-.4,.6),(.02,.55),(.001,.002),((1.,.7,.35),),14.)
    # la linea roja nace de las paginas y sale volando
    p=np.array([(.0,.0,.026),(.02,.03,.08),(-.03,.08,.17),(.04,.05,.28),(.02,-.12,.38),(.0,-.4,.46)]); tt=np.linspace(0,5,60); q=np.c_[[np.interp(tt,np.arange(6),p[:,i]) for i in range(3)]].T; q=np.array([q[max(0,i-5):i+6].mean(0) for i in range(60)]); ln=curve(q,.0028,glow('roja',(1.,.04,.03),14.),res=4); ln.data.bevel_factor_mapping_end='SPLINE'; hd=ball(.006,glow('cab',(1.,.7,.55),60.)); cam=camera(45,.6,2.4); O=1.33
    def up(t):
        u=t-t0; k=ss(-.3,1.5,u); o=ss(O,O+.62,u); c.rotation_euler=(0,-o*(math.pi-.06),0); L=np.array((lerp(.20,.04,k),lerp(-.62,-.36,k)-.10*o,lerp(.36,.43,k)+.10*o))+shake(t,.0012); look(cam,L,(lerp(.0,-.0,k)-.0*o,.02,lerp(.02,.03,k)+.02*o),lerp(.10,-.04,k)); cam.data.dof.focus_distance=float(np.linalg.norm(L-np.array((0,0,.025)))); f.data.energy=5.5*(1+.12*math.sin(t*15)+.09*math.sin(t*27)); gl.data.energy=2.6*o; z=ss(O+.30,2.17,u); ln.hide_render=hd.hide_render=z<=0; ln.data.bevel_factor_end=max(z,1e-4); i=z*59; j=min(58,int(i)); hd.location=tuple(lerp(q[j],q[j+1],i-j)); C=C0+np.c_[.02*np.sin(t+C0[:,1]*30),0*C0[:,0],.02*np.sin(t*.8+C0[:,0]*30)]; sz=np.full((140,1),.0009); put(C,np.c_[sz,0*sz,0*sz],np.c_[0*sz,.6*sz,.8*sz])
    return up
