"""coreografias: funciones t -> pose (ver Person.solve)"""
import numpy as np
from math import *
from geo import R
BEAT=.5
def Rz(a): a=radians(a); return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1.]])
def fwd(yaw): return Rz(yaw)@np.array([0,-1.,0])
def feet(path,t,step=BEAT,w=.10,lift=.06,ph=0.,turn=8,toe=22,fw=0.):
    o={}
    for q,sg,off in (('l',1,0.),('r',-1,step)):
        u=(t+ph+off)/(2*step); n=floor(u); f=u-n     # f<.5 balanceo, resto apoyo
        def fp(k):
            tm=(k+.80)*2*step-off-ph; x,y,ya=path(tm); return np.array([x,y,0])+Rz(ya)@np.array([sg*w,-.12+sg*fw,0]),ya+sg*turn
        a,ya=fp(n-1); b,yb=fp(n)
        if f<.5: s=f/.5; s=s*s*(3-2*s); g=sin(pi*f/.5); o['foot_'+q]=a+(b-a)*s+[0,0,lift*g]; o['fyaw_'+q]=ya+(yb-ya)*s; o['fpitch_'+q]=toe*g*(1-.6*s)
        else: o['foot_'+q]=b; o['fyaw_'+q]=yb; o['fpitch_'+q]=0
    return o
def body(path,t,step=BEAT,hip=9,shift=.035,bob=.012,twist=6,dz=-.03,ph=0.,lean=3,arm=0):
    x,y,ya=path(t); p=pi*(t+ph)/step; s=-sin(p); c=Rz(ya)@np.array([shift*s,0,0]); 
    return dict(pos=(x+c[0],y+c[1],0),yaw=ya,dz=dz+bob*cos(2*p),pel=(lean,-hip*s,twist*s),spine=(-lean*1.2,hip*1.15*s,-twist*1.5*s),head=(-2+1.5*cos(2*p),2*s,twist*.6*s))
def local(p,off):  # punto en el marco del cuerpo
    return np.array(p['pos'])+Rz(p['yaw'])@np.asarray(off,float)
class Closed:
    """pareja abrazada"""
    def __init__(s,ang,step=BEAT,d=.27,hip=9,hold_z=1.36,hold_y=.50,sway=.0,ph=0.,dz=-.035,lift=.05,center=(0,0),lean=2,cam=18,ybody=.0,both=False,w=.09,twist=5,bob=.012):
        s.__dict__.update(locals())
    def c(s,t):
        c=s.center(t) if callable(s.center) else s.center; return np.array([c[0],c[1],0.])
    def path(s,sg):
        def f(t): a=s.ang(t); c=s.c(t)+Rz(a)@np.array([sg*s.d,0,0]); return c[0],c[1],a-sg*(90-s.cam)
        return f
    def pose(s,sg):
        P=s.path(sg)
        def f(t):
            st=s.step(t) if callable(s.step) else s.step
            p=body(P,t,st,s.hip,.03,s.bob,s.twist,s.dz,s.ph+(0 if sg>0 else st),s.lean); p.update(feet(P,t,st,s.w,s.lift,s.ph+(0 if sg>0 else st),6,18))
            A=Rz(s.ang(t)); c=s.c(t); L=lambda x,y,z:c+A@np.array([x,y,0])+[0,0,z+.02*sin(2*pi*t/BEAT/2)]
            if s.both:
                q=.10*sin(pi*t/BEAT); h1=L(0,-.34,1.16+q); h2=L(0,.34,1.16-q)
                if sg>0: p.update(hand_l=h1+A@[.03,0,0],hand_r=h2+A@[.03,0,0])
                else: p.update(hand_r=h1-A@[.03,0,0],hand_l=h2-A@[.03,0,0])
                p.update(curl_l=45,curl_r=45); return p
            j=L(.0,-s.hold_y,s.hold_z)
            if sg>0: p.update(hand_l=j+A@[.045,.03,-.015],hand_r=L(-s.d+.02,.17,1.19),pole_l=(.6,.3,-.6),pole_r=(-.8,-.1,-.2),curl_l=45,curl_r=18,hdir_r=A@[-.5,-.8,.1])
            else: p.update(hand_r=j-A@[.045,-.03,-.02],hand_l=L(s.d-.10,.20,1.47),pole_r=(-.6,.3,-.6),pole_l=(.8,-.1,-.2),curl_r=40,curl_l=20,hdir_l=A@[.8,-.3,.1])
            return p
        return f
def skirt_dance(path,step=BEAT,hip=8,amp=.28,h=1.08,w=.62,ph=0.,alt=True,dz=-.02,fr=1.0,lift=.05,y=-.18,**k):
    """mujer moviendo la falda con las dos manos"""
    def f(t):
        p=body(path,t,step,hip,.035,.012,8,dz,ph,2,); p.update(feet(path,t,step,.09,lift,ph,10,20)); q=2*pi*t*fr/(4*BEAT)
        a=sin(q); b=sin(q+(pi if alt else 0)); c1=cos(q); c2=cos(q+(pi if alt else 0))
        p['hand_l']=local(p,(w+.05*c1,y-.20*c1,h+amp*a)); p['hand_r']=local(p,(-w-.05*c2,y-.20*c2,h+amp*b)); p.update(curl_l=55,curl_r=55,pole_l=(.3,.8,-.5),pole_r=(-.3,.8,-.5))
        p['head']=(-4,3*a,10*sin(q*.5)); return p
    return f
def hanky(path,step=BEAT*.5,hand='r',other='skirt',hip=5,ph=0.,z=1.72,lift=.05,spin=1.0):
    def f(t):
        p=body(path,t,step*2 if step<.4 else step,hip,.02,.02,6,-.02,ph,1); p.update(feet(path,t,step,.08,lift,ph,8,28)); q=2*pi*t*spin/(2*BEAT)+ph; sg=1 if hand=='l' else -1
        p['hand_'+hand]=local(p,(sg*(.34+.10*cos(q)),-.24+.10*sin(q),z+.10*sin(q*.5+.6)+.04*sin(q))); p['pole_'+hand]=(sg*.9,.2,-.4); p['curl_'+hand]=50
        o='r' if hand=='l' else 'l'
        if other=='skirt': p['hand_'+o]=local(p,(-sg*(.60+.03*sin(q*.5)),-.16,1.02+.10*sin(q*.5))); p['curl_'+o]=55; p['pole_'+o]=(-sg*.3,.8,-.5)
        elif other=='waist': p['hand_'+o]=local(p,(-sg*.23,.02,1.03)); p['pole_'+o]=(-sg*1.,.5,.1); p['curl_'+o]=40; p['hdir_'+o]=Rz(p['yaw'])@[sg*.7,-.6,-.4]
        elif other=='back': p['hand_'+o]=local(p,(-sg*.04,.22,1.06)); p['pole_'+o]=(-sg*1.,.4,-.1); p['curl_'+o]=50
        p['head']=(-3,2*sin(q),-sg*6); return p
    return f
def punta(path,ph=0.,fem=True):
    def f(t):
        s=BEAT/2; p=body(path,t,s,17 if fem else 13,.05,.014,14,-.07,ph,7); p.update(feet(path,t,s,.12,.03,ph,10,30)); q=pi*t/BEAT+ph
        p['spine']=(-10,-p['pel'][1]*1.25,-p['pel'][2]*1.2)
        p['hand_l']=local(p,(.42+.05*sin(q),-.32,1.22+.16*sin(q))); p['hand_r']=local(p,(-.42+.05*sin(q),-.32,1.22-.16*sin(q))); p.update(curl_l=30,curl_r=30,pole_l=(.9,.3,-.5),pole_r=(-.9,.3,-.5)); return p
    return f
def drummer(path,hz=.98,sx=.0,y=-.36,fast=1.0,ph=0.,w=.14,step=BEAT,march=.03,sp=.30):
    def f(t):
        p=body(path,t,step,5,.03,.012,6,-.025,ph,4); p.update(feet(path,t,step,.12,march,ph,10,14)); q=2*pi*t*fast/BEAT+ph
        a=max(0,sin(q))**1.2; b=max(0,sin(q+pi*.98))**1.2
        p['hand_l']=local(p,(sx+w+.03*a,y,hz+.07+sp*a)); p['hand_r']=local(p,(sx-w-.03*b,y,hz+.07+sp*b)); p.update(curl_l=22,curl_r=30,pole_l=(1,.5,-.3),pole_r=(-1,.5,-.3)); p['hdir_l']=Rz(p['yaw'])@[-.3,-1,-.25+a*.6]; p['hdir_r']=Rz(p['yaw'])@[.3,-1,-.25+b*.6]
        p['head']=(4+3*cos(q),4*sin(q*.5),8*sin(q*.25)); return p
    return f
def strum(path,ph=0.,L=.0,tr=False,step=BEAT):
    """toca guitarra (mastil a su izquierda) o trompeta"""
    def f(t):
        p=body(path,t,step,5,.03,.01,5,-.02,ph,1); p.update(feet(path,t,step,.12,.025,ph,10,12)); q=2*pi*t/BEAT+ph
        if tr: p['hand_r']=local(p,(-.05,-.46,1.56)); p['hand_l']=local(p,(.05,-.42,1.50)); p.update(curl_l=70,curl_r=60,pole_l=(1,.1,-.5),pole_r=(-1,.1,-.5)); p['spine']=(-6,0,0); p['head']=(-6,0,0); p['pel']=(1,p['pel'][1],0)
        else: p['hand_l']=local(p,(.52,-.30,1.36)); p['hand_r']=local(p,(-.12+.02*sin(q),-.31,1.10+.07*sin(q))); p.update(curl_l=65,curl_r=35,pole_l=(.6,.4,-.9),pole_r=(-1,.3,.1)); p['hdir_r']=Rz(p['yaw'])@[.8,-.3,-.4]
        return p
    return f
