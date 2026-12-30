from world import *
def build():
    reset(0.); sk=Sky(); h=lambda x,y:dunes(x,y,12.,0,120.); sk.sunlight(4.,lift=.12); terrain(h,sand().m,r0=.6); tabernacle(); tents(camp(330),h); c=camera(28,60,8.)
    for i,(x,y) in enumerate([(-22,-30),(25,-26),(-30,5),(33,14),(5,-42)]): fire((x,y,float(h(x,y))),1.6,3.,i)
    fogify(sk,.0035)
    def up(t): look(c,(-20+t*2,-75,26),(0,10,2))
    return up
