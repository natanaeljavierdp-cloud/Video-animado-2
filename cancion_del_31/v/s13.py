from s5a import *
def build():
    FO.update(Colombia=(-2.0,-7.3,.5),Venezuela=(1.4,-1.4,.7)); t0=plan.S['s13']; T=plan.T; a=T(51.55); b=T(53.82); HL=scene(('Mexico','Colombia','Republica_Dominicana','Venezuela'),[('Colombia','Mexico',a,a+1.35,GOLD_L),('Colombia','Republica_Dominicana',a+.55,a+1.75,GOLD_L),('Venezuela','Colombia',b+.15,b+1.05,GOLD_L)],(('Mexico',.3),('Colombia',1.2),('Republica_Dominicana',.7),('Venezuela',2.9))); cam=camera(30,30,8.,(.1,900))
    def up(t):
        u=t-t0; ca=P2(*C['Colombia']); k=ss(.3,2.0,u); w=ss(b-t0-.25,b-t0+.7,u); e=ss(4.6,6.1,u); p=lerp(ca+np.array((.5,2.,2.)),P2(-86.5,13.2,1.),k); p=lerp(p,ca+np.array((4.2,2.2,1.6)),w); L=lerp(ca+np.array((-3.,-17,15.)),P2(-86.5,13.2)+np.array((1.5,-40.,56.)),k); L=lerp(L,ca+np.array((6.+3*e,-22.+3*e,17.5-1.5*e)),w)+shake(t,.05)+np.array((.8*math.sin(u*.9),0,0)); look(cam,L,p,.04*math.sin(u*.8)); cam.data.dof.focus_distance=float(np.linalg.norm(L-p))
        for n,x in(('Colombia',t0),('Mexico',a+1.3),('Republica_Dominicana',a+1.7),('Venezuela',b)): z=ss(x,x+.3,t); HL[n][0].default_value=.06+.30*z; HL[n][1].default_value=1.+2.2*z
    return up
