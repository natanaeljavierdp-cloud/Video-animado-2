from base import *
def P(name,c): return mat('pared_'+name,tex='painted_plaster_wall',scale=.35,tint=c,sat=.1,val=1.75)
def fachada(x,y,rz,w,h,col,r,depth=8,balc=True,tile=True,stone=False):
    """edificio colonial: frente hacia -Y local"""
    e=link(bpy.data.objects.new('edif',None)); e.location=(x,y,0); e.rotation_euler=(0,0,rz); W=P(*col) if not stone else mat('piedra',tex='sandstone_blocks_05',scale=.3,val=1.25)
    tr=mat('moldura',(.80,.78,.72),.75,noisec=1.5); box('cuerpo',(0,depth/2,h/2),(w,depth,h),W,.03,e); box('zocalo',(0,-.03,.35),(w+.04,.12,.7),mat('zoc_'+col[0],tuple(c*.45 for c in col[1]),.8,noisec=2),.01,e)
    box('corn',(0,-.14,h-.25),(w+.15,.42,.18),tr,.03,e); box('corn2',(0,-.08,h-.48),(w+.05,.26,.14),tr,.03,e); box('par',(0,.1,h+.3),(w,.24,.75),W,.02,e); box('par2',(0,.1,h+.7),(w+.1,.36,.1),tr,.02,e)
    dc=[(.05,.16,.13),(.20,.08,.04),(.04,.12,.25),(.35,.22,.08)][r.randrange(4)]; wd=mat('mad_%d'%int(dc[0]*100),tex='wood_shutter',scale=.55,tint=tuple(c*3.2 for c in dc),sat=.25); ir=mat('hierro',(.02,.02,.022),.45,.6); vd=mat('vidrio',(.05,.07,.09),.08,coat=1); n=max(2,int(w/2.0)); fl=int(h//3.6)
    for f in range(fl):
        z0=.0 if f==0 else .15+f*3.7
        for i in range(n):
            cx=(i+.5)*w/n-w/2; ww,hh=1.15,2.5
            box('marco',(cx,-.05,z0+hh/2+.1),(ww+.34,.16,hh+.38),tr,.02,e); box('hue',(cx,-.075,z0+hh/2),(ww,.15,hh),vd,0,e)
            op=r.choice((0,0,.9,1.25)) if f else r.choice((0,0,.5))
            for sg in (-1,1):
                q=link(bpy.data.objects.new('bis',None),e); q.location=(cx+sg*ww/2,-.16,z0+hh/2); q.rotation_euler=(0,0,-sg*op if sg>0 else op*1.0); box('hoja',(-sg*ww/4,0,0),(ww/2-.02,.05,hh-.04),wd,.008,q)
            if f and balc:
                box('losa',(cx,-.55,z0-.06),(ww+.75,1.0,.14),tr,.02,e)
                for sx in (-1,1): box('men',(cx+sx*(ww/2+.1),-.35,z0-.25),(.12,.55,.28),tr,.03,e)
                for k in range(15): xx=cx+(k/14-.5)*(ww+.65); box('b',(xx,-1.0,z0+.47),(.022,.022,.9),ir,0,e)
                for sx in (-1,1):
                    for k in range(5): box('b',(cx+sx*(ww+.65)/2,-.95+k*.2,z0+.47),(.022,.022,.9),ir,0,e)
                    box('ps',(cx+sx*(ww+.65)/2,-.53,z0+.94),(.05,.98,.04),ir,0,e)
                box('ps',(cx,-1.0,z0+.94),(ww+.7,.05,.05),ir,.01,e)
                if r.random()<.6: PLT.append((e,cx+r.uniform(-.4,.4),-.85,z0+.02))
    return e
PLT=[]
def plantas(nm=('potted_plant_01',)):
    pot=mat('barro',(.42,.16,.07),.85,noisec=6); hj=mat('hoja_m',(.05,.16,.03),.55,trans=.2,noisec=3); fls=[mat('flor%d'%i,c,.6) for i,c in enumerate(((.8,.03,.18),(.9,.35,.02),(.85,.7,.75)))]; r=random.Random(2); T=[]
    for q in range(3):
        v=[];f=[];v2=[];f2=[]
        for i in range(170):
            a=r.uniform(0,6.28); R=r.uniform(.05,.33); z=r.uniform(.18,.52)-R*.5*r.random(); c=Vector((R*math.cos(a),R*math.sin(a),z)); d=Vector((math.cos(a),math.sin(a),r.uniform(-.4,.7))).normalized(); s=d.cross(Vector((0,0,1))).normalized(); L=r.uniform(.05,.10); (V,FF)=(v,f) if r.random()<.72 else (v2,f2); b=len(V); V+=[c-d*L*.5,c+s*L*.4,c+d*L,c-s*L*.4]; FF.append((b,b+1,b+2,b+3))
        T.append((mesh('hj',v,f,hj),mesh('fl',v2,f2,fls[q]),lathe('mac',[(0,0),(.12,0),(.17,.2),(.19,.2),(.19,.24),(.15,.24),(.14,.2),(0,.2)],pot,20)))
    for t in T:
        for o in t: o.location=(0,0,-300)
    for i,(e,x,y,z) in enumerate(PLT):
        for o in T[i%3]: c=link(o.copy(),e); c.location=(x,y,z); c.rotation_euler=(0,0,i); c.scale=(1.25,)*3
COLS=[('ama',(1.,.66,.16)),('tur',(.12,.72,.70)),('cor',(1.,.36,.26)),('azu',(.22,.48,.95)),('ros',(1.,.50,.62)),('ver',(.45,.80,.35)),('nar',(1.,.48,.12)),('cre',(.98,.88,.62))]
