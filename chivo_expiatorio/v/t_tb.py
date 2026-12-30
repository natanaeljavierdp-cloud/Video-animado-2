from table import *; import goat
def build():
    reset(0.); b=Bible('base_L','v21'); C=room(); c=camera(35,4,5.6); parchment('chivo',loc=(.46,-.18,0),rz=-.5); d=Diorama(); g=goat.Goat('claro',30000); mn=Mini(g,.75); motes(250,(0,0,2.5),(7,7,5),.012)
    def up(t):
        f=int(round(t*24)); b.lit(1.); d.set(1.,1. if f in(1,2,4) else 0,0); mn.e.scale=(.75 if f in(1,2,4) else .0001,)*3
        if f==0: look(c,(-1.6,-6.8,5.2),(0,.2,.4)); c.data.dof.focus_distance=8
        elif f==1: look(c,(-1.4,-6.6,3.2),(0,.4,.9)); c.data.dof.focus_distance=7
        elif f==2: look(c,(-.6,-3.1,1.4),(0,.4,.9)); c.data.dof.focus_distance=3.4
        elif f==4: look(c,(.9,-5.2,1.6),(0,.4,.7)); c.data.dof.focus_distance=5.3
        else: look(c,(.3,-2.0,2.6),(1.2,.35,.4)); c.data.dof.focus_distance=3.2
        g.pose((0,0,0),.4,t=t); mn.e.location=(0,-.1,d.z(0,-.1))
    return up
