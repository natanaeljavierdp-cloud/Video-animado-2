from s5a import *
def build():
    FO.update(Colombia=(-4.3,.8,2.6),Republica_Dominicana=(-.6,.3,1.5)); t0=plan.S['s12b']; HL=scene(('Colombia','Republica_Dominicana'),[('Republica_Dominicana','Colombia',t0+.02,t0+.82,RED_L)],(('Republica_Dominicana',.7),('Colombia',2.1))); cam=camera(34,30,5.6,(.1,900))
    def up(t):
        u=t-t0; k=ss(0,.95,u); a,b=P2(*C['Republica_Dominicana']),P2(*C['Colombia']); p=lerp(a,b,k); z=ss(.9,2.5,u); L=p+np.array((lerp(5,-4,k)+3.*z,lerp(-17,-18,k)-2*math.sin(k*3.14)+2.5*z,lerp(13,15,k)-2*z))+shake(t,.05); look(cam,L,p+np.array((.6,1.4,2.)),lerp(.10,-.05,k)); cam.data.dof.focus_distance=float(np.linalg.norm(L-p)); q=ss(.7,1.,u); HL['Colombia'][1].default_value=1.5+2*q; HL['Colombia'][0].default_value=.10+.32*q; HL['Republica_Dominicana'][0].default_value=.4
    return up
