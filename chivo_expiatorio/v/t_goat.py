from lib import *; import goat
def build():
    reset(0.); world(1.4,hdr=False,col=(.10,.13,.22)); light('SUN',(0,0,5),4,(1,.72,.42),.03,None).rotation_euler=(math.radians(62),0,math.radians(-125))
    plane(30,30,tx('Ground080',1.2)); g=goat.Goat('claro'); g2=goat.Goat('pardo',40000); c=camera(50,None)
    def up(t):
        f=int(round(t*24)); v=f%4
        if f<4: g.pose(t=1.,phase=f/8,gait=1. if f else 0.); look(c,(2.6,-1.6,.8),(0,0,.45))
        elif f<8: g.pose(t=1.,phase=f/8,gait=1.); look(c,(3.2,0.,.6),(0,0,.45))
        elif f==8: g.pose(t=1.); look(c,(.12,-1.5,.85),(0,0,.72))
        else: g.pose(t=1.,head=(.5,.3,0)); look(c,(.9,-1.1,.85),(0,-.35,.72))
        light_=0
        if 10<=f<16: g.pose(t=1.,head=(.0,.0,0),blink=(f-10)/3 if f<14 else 0); look(c,[(.75,-.95,1.0),(.3,-1.05,.95)][f%2],(0.03,-.42,.80))
        g2.pose((-1.4,.3,0),.3,t=0.)
    return up
