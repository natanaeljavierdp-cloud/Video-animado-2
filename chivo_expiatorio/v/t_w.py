from world import *; import goat
def build():
    reset(0.); sk=Sky(); h=lambda x,y:dunes(x,y,9.,0,14.); sk.sunlight(5.,lift=.10); terrain(h,sand().m); 
    P=[(p[0],p[1]+70,p[2]) for p in camp(160,30,110)]; tents(P,lambda x,y:0*x)
    for i in range(3): p=Person('mf'[i%2],i,1.7); p.set([robe.pose_stand(),bowed(),robe.pose_walk(1.)][i],loc=(-1+i*1.,3,float(h(-1+i,3))),yaw=[0,math.pi,1.5][i])
    pr=Person('m',7,1.75,(.80,.76,.68),None,turban=(.8,.76,.68)); pr.set(robe.pose_stand(),loc=(1.9,2,h(1.9,2)),yaw=math.pi)
    fire((-2.2,3.5,float(h(-2.2,3.5))),1.)
    w=SmokeWord('MENTIRAS',(0,12,4.6),1.0,1.,2.2); c=camera(30,6,2.8)
    fogify(sk,.006)
    def up(t): look(c,(0,-4+.1*t,1.5),(0,3,1.9)); w.up(t)
    return up
