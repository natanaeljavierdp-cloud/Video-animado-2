"""Guion maestro del capitulo 2: estado(t) puro, compartido por el render 3D, la composicion y el audio"""
import json, sys, os, numpy as np
from math import *
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS=24; W=json.load(open('/tmp/w2/w_cut.json'))
def _fix(i,a,b=None):
    if i>0: W[i-1][2]=min(W[i-1][2],a)
    W[i][1]=a
    if b: W[i][2]=b
for i,a in ((20,6.21),(22,6.87),(23,7.265),(58,17.18),(93,30.47),(94,30.62),(151,45.69),(163,50.18),(164,51.20)): _fix(i,a)
TV=68.24; T_LOGO=68.32; TF=T_LOGO+1.5+1/24; TF=round(TF*24)/24
w=lambda i:W[i][1]
ORD=['do','pr','cl','pe','co','ve','ar','uy','mx','gt','sv','hn','cr','ni','cu','pa']
NAMES=['do','gt','sv','hn','cr','ni','cu','pa','pr','cl','pe','co','ve','ar','uy','mx']; SLOT={c:i for i,c in enumerate(NAMES)}
RC=22.; RS=17.4; WH=.16
def sm(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def sm5(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x**3*(x*(6*x-15)+10)
def outc(x): x=min(max(x,0),1); return 1-(1-x)**3
def back(x,c=1.70158): x=min(max(x,0),1); return 1+(c+1)*(x-1)**3+c*(x-1)**2
def mixv(a,b,k): return np.asarray(a,float)*(1-k)+np.asarray(b,float)*k
def Rz(d,v): a=radians(d); v=np.asarray(v,float); return np.array([v[0]*cos(a)-v[1]*sin(a),v[0]*sin(a)+v[1]*cos(a),v[2]])
def ang(c): return SLOT[c]*22.5
def loc(c,p,r=RS): return Rz(ang(c)-90,np.array([0,r,0])+np.asarray(p,float))
def polar(a,b,k):
    ra,rb=hypot(*a[:2]),hypot(*b[:2]); ta,tb=atan2(a[1],a[0]),atan2(b[1],b[0]); d=(tb-ta+pi)%(2*pi)-pi; r=ra+(rb-ra)*k; h=ta+d*k; return np.array([r*cos(h),r*sin(h),a[2]+(b[2]-a[2])*k])
def Tm(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
def Rm(ax,d):
    a=radians(d); c,s=cos(a),sin(a); m=np.eye(4); i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[ax]; m[i,i]=c;m[j,j]=c;m[i,j]=-s;m[j,i]=s; return m
def Sm(*s): s=s*3 if len(s)==1 else s; return np.diag([*s,1.])
def azv(d,r=1.,z=0): return np.array([r*cos(radians(d)),r*sin(radians(d)),z])
# ---- marcas
T1b=3.36; T1c=w(14)-.06; TP=w(20); TFZ=TP; TES=6.222; TUNA=w(22); TPE=w(23); T3=w(24)-.05; T3b=w(33)-.03; T3c=w(37)-.05; TCENA=w(41)
T4=w(43)-.06; TC0=T4+.15; TC1=14.86; T4b=w(53)+.05; TD=w(58); T5=TD-.16; LANDD=TD+.24; T5b=w(60)-.05
T6=w(69)-.08; T6b=w(78)-.06; T6c=w(80)-.06; T6d=w(82)-.06; T7=w(84)-.02; TX=30.02; TPER=w(94); T8=w(95)-.03; T8b=w(103)-.06; T8c=w(106)-.05; TCJ=w(112)+.02
T9=w(114)-.10; T9b=w(120)-.10; TNV=w(127); T10=w(130)-.06; T10b=w(135); T10c=w(138); T11=w(140)-.10; TV_=w(151); T12=w(152)-.06; TM_=w(163); T13=w(164)-.02; TDOCE=w(171)+.08; T13b=w(177)-.35; T13c=w(184)-.05; TFR=w(188)+.05
T14=w(189)-.08; TUN=w(203)+.02; T1V=w(204)+.06; T15=w(206)-.10; TQ=w(208)
GA=dict(do=11.25,pr=191.25); UX=azv(11.25); UN=np.array([-UX[1],UX[0],0]); YU=101.25+90    # giro para mirar a la camara del duelo
UO=-78.                       # rumbo por el que se va la isla
REL=[(.02,80,1.5),(.30,100,.8),(TPE,60,1.0),(LANDD,0,.9),(TPER,-90,.7),(T10b+.1,None,.6),(TV_,None,.6),(TM_,None,.6),(TFR,56,1.7),(TFR+.3,56,1.1),(T15+.1,None,.4)]
def flash(t):
    f=0
    for a,_,g in REL:
        d=t-a
        if 0<=d<.6: f+=g*(exp(-d*9)*(1 if int(d*24)!=2 else .25))
    return min(f,1.7)
# confeti: (tipo, instante, fin, centro, radio)
CONF=[('oro',TPE,T3,None),('do',LANDD-.02,T6,loc('do',(0,-1.5,0))),('ve',TV_,T12+.0,UX*15),('mx',TM_,T13+.0,-UX*15),('oro',TFR,T14,azv(56,24)),('oro',T1V,T15,None)]
def energia(t):
    if t<T1b: return .30
    if t<TP: return .85 if t<T1c else .6
    if t<T3: return .6+.2*sm(t,TP,TPE)+.6*sm(t,TPE-.02,TPE+.07)
    if t<T3c: return .35
    if t<T4: return .3*(1-sm(t,T3c,TCENA))
    if t<T4b: return .15+.6*sm(t,TC0,TC1)*(1-sm(t,TC1,T4b))
    if t<TD: return .06
    if t<T6: return 1.35-.35*sm(t,TD+1.5,T6)
    if t<T7: return 0.
    if t<TX: return .7
    if t<T8: return 0.
    if t<T8c: return .45
    if t<T9: return .35
    if t<T10: return .22*(1-sm(t,T9b,T9b+.2))
    if t<T10+.36: return .02
    if t<T11: return 1.25
    for a,b in ((TV_,T12),(TM_,T13)):
        if t<b: return .55 if t<a else 1.35
    if t<T13c: return .5
    if t<TFR: return .12
    if t<T14: return 1.1
    if t<T1V: return .5
    if t<T15: return .9
    return .35 if t<T_LOGO else 0
def cuenta(t):
    """porcentaje del contador y barra rival (0..100)"""
    k=min(max((t-TC0)/(TC1-TC0),0),1); a=88*(k**1.15*.35+.65*sm(k)); b=52*sm(k,0,.55)-40*sm(k,.55,1.); return a,b
def isla_pais(c,t,t0):
    sg=1 if c in('ve',) else -1; k=outc((t-t0)/1.45); r=29.5-(29.5-15.6)*k; return UX*sg*r+np.array([0,0,2.6+.12*sin(t*1.7)]),degrees(atan2(-UX[1]*sg,-UX[0]*sg))+90,0.
def isla_duelo(c,t):
    sg=1 if c=='ve' else -1; tgt=degrees(atan2(UN[1],UN[0])); return UX*sg*3.0+np.array([0,0,2.6+.12*sin(t*1.7+0)]),tgt+sg*16+90,1.
def shot(t,a,b,p0,q0,f0,p1,q1,f1,e=None):
    k=(t-a)/(b-a); k=(e or (lambda x:.55*x+.45*sm(x)))(k); return mixv(p0,p1,k),mixv(q0,q1,k),f0+(f1-f0)*k,0.
def sac(q,d,g=.12):
    """sacudida"""
    if d<0 or d>.9: return q
    e=g*exp(-d*6); return np.asarray(q,float)+[e*sin(d*71),e*.4*sin(d*50),e*cos(d*83)]
NB=26
def _burb():
    rg=np.random.RandomState(9); L=[]
    for i in range(NB):
        lane=(i*5)%8; x=(lane-3.5)*1.02+rg.uniform(-.18,.18); L.append((x,rg.uniform(4.2,7.6),T14-.75+i*.135,rg.uniform(3.0,3.9),rg.uniform(.80,1.12),'ve' if i%2 else 'mx',rg.uniform(0,6)))
    return L
BUR=_burb()
def estado(t):
    ta=min(t,TFZ) if t<TP else t
    s=dict(t=t,ta=ta,w='oli',E=energia(ta if t<TP else t),fl=flash(t),cl=0.,blk=0.,dof=None,exp=1.,dim=1.,tor=1.,lit={c:0. for c in ORD},act={c:0. for c in ORD},flag={},show=[],gate=dict(do=0.,pr=0.),isl={},cor=None,mar=None,obj={},spot=[],foods=[],lab=[],haz=[],giro=None,sit=0.,mb=False,ola=False)
    O=s['obj']
    def dos_banderas(k=1.):
        for c,x in (('do',-2.75),('pr',2.75)): M=Tm(x,1.4,0)@Rm('z',16*np.sign(-x)); O['asta_'+c]=M
        s['spot']+= [(np.array([x,1.2,3.4]),2.7,(1.0,.97,.95),1.05) for x in (-2.75,2.75)]
    if t<TP:
        dos_banderas(); O['maleta']=Tm(0,-1.2,0)@Rm('z',-14); s['spot'].append((np.array([0,-1.2,.7]),1.7,(1.15,.98,.75),1.1)); s['haz']=[((0,-.6,20),(0,-1.2,0),2.1,.22,(1.,.82,.5))]; s['lit']={c:.0 for c in ORD}; s['dim']=.85
        if t<T1b:
            s['cam']=shot(t,0,T1b,(0,-14.5,1.0),(0,0,4.2),60,(0,-10.3,1.35),(0,0,3.3),60); s['cam']=(s['cam'][0],sac(s['cam'][1],t,.16),*s['cam'][2:])
        elif t<T1c: u=t-T1b; a=51+10*u; s['cam']=(azv(a,8,5.2+.5*u),azv(a+3,28,8.8),52,0); s['mb']=True
        else: u=(ta-T1c)/(TP-T1c); a=-116+34*u; s['cam']=(np.array([0,-1.2,0])+azv(a,5.2-.7*u,.75+.1*u),np.array([0,-.6,1.75]),58,0); s['fz']=t>=TFZ
    elif t<T3:
        u=t-TP; d=t-TPE; dos_banderas(); O['maleta']=Tm(0,-1.2,0)@Rm('z',-14); s['lit']={c:float(d>=0) for c in ORD}; s['dim']=.85+.15*sm(t,TPE-.02,TPE+.06)
        s['spot'].append((np.array([0,-1.2,.7]),1.7,(1.15,.98,.75),1.1)); s['haz']=[((0,-.6,20),(0,-1.2,0),2.1,.22*(1-.6*sm(u,0,.6)),(1.,.82,.5))]
        # la orbita sigue girando mientras la camara sale disparada hacia atras
        a=-116+34*(t-T1c)/(TP-T1c); S=np.array([0,-1.2,0]); A=azv(a,4.5-.7*u/(TP-T1c),.85+.1*u/(TP-T1c)); q=outc(u/1.2); B=np.array([1.5*u,-17.5-2.5*q,6.+3.2*q])-S; k=sm(u,-.02,.56); da,db=np.linalg.norm(A),np.linalg.norm(B); v=mixv(A/da,B/db,k); v/=np.linalg.norm(v)
        s['cam']=(S+v*exp(log(da)*(1-k)+log(db)*k),sac(mixv((0,-.6,1.75),(0,14,7.2),k),d,.62),58+(66-3*q-58)*k,0); s['mb']=u<.62 or 0<=d<.25
    elif t<T4:
        L=sm(t,TCENA-.02,TCENA+.28); s['tor']=1-L; s['dim']=1-.72*L; s['exp']=1-.12*L
        O['ped1']=Tm(-1.62,0,0); O['ped2']=Tm(1.62,0,0); O['mangu']=Tm(-1.62,-.05,1.62)@Rm('z',5*sin(t*.9))@Rm('x',38)@Sm(1.18); O['mofongo']=Tm(1.62,0,.9)@Rm('z',6*sin(t*.9+1))@Rm('x',10)@Sm(1.34)
        s['spot']=[(np.array([x,0,1.9]),2.1,(1.10,1.0,.90),1.12-.50*L) for x in (-1.62,1.62)]; s['foods']=[(-1.62,-.2,2.0),(1.62,0,2.75),(-1.4,0,2.2),(1.75,.1,2.7)]; s['haz']=[((x*2.2,3,17),(x,0,.8),1.5,.18*(1-.35*L),(1.,.86,.6)) for x in (-1.62,1.62)]
        A=lambda t:shot(t,T3,T3b,(-3.4,-4.3,3.3),(-1.60,0,1.85),50,(-1.2,-4.3,2.9),(-1.62,0,1.85),48); B=lambda t:shot(t,T3b,T3c,(.7,-4.6,2.3),(1.62,0,2.15),49,(2.4,-4.4,2.5),(1.62,0,2.15),47); C=lambda t:shot(t,T3c,T4,(0,-9.6,2.7),(0,0,2.25),62,(0,-10.6,2.5),(0,0,2.45),62)
        cam=A if t<T3b else B if t<T3c else C; s['cam']=cam(t)
        for a,p,q in ((T3b,A,B),(T3c,B,C)):
            if abs(t-a)<WH: k=sm5(t,a-WH,a+WH); x,y=p(t),q(t); s['cam']=(mixv(x[0],y[0],k),mixv(x[1],y[1],k),x[2]+(y[2]-x[2])*k,0); s['whip']=k
    elif t<T4b:
        a,b=cuenta(t); s['dim']=.45; s['tor']=.45; O['tablero']=Tm(0,0,0); s['spot']=[(np.array([0,-.2,3.2]),4.6,(1.05,1.0,.95),.95)]; s['haz']=[((-6,3,18),(-1,0,2),1.6,.13,(1.,.82,.5)),((6,3,18),(1,0,2),1.6,.13,(1.,.82,.5))]
        for x,v,n in ((.98,a,'b1'),(-.98,b,'b2')): h=max(v/100*4.4,.02); O[n]=Tm(x,-.10,.42)@Sm(1,1,h); O['t'+n]=Tm(x,-.10,.42+h)
        s['lab']=[((x,-.35,5.45),'?') for x in (-.98,.98)]; s['num']=a
        s['cam']=shot(t,T4,T4b,(-1.6,-12.6,1.7),(0,0,3.05),52,(.9,-11.0,2.6),(0,0,2.95),52); s['cam']=(s['cam'][0],sac(s['cam'][1],t-TC1,.10),*s['cam'][2:])
    elif t<T5:
        u=(t-T4b)/(T5-T4b); s['dim']=.32; s['tor']=.22; h=292+62*sm(u); s['cam']=(azv(h+180,5.5,3.2),azv(h,22,6.2),60,0)
        s['haz']=[(tuple(azv(h+x+18*sin(t*5+x),12,24)),tuple(azv(h+x*.6+14*sin(t*4+x*2),19,0)),2.2,.26,(1.,.9,.7)) for x in (-24,20)]
    elif t<T6:
        s['lit']['do']=sm(t,LANDD-.14,LANDD+.05); s['act']['do']=sm(t,TD-.05,TD+.05); s['c']='do'; s['dim']=.38+.55*sm(t,TD,TD+.35); s['tor']=s['dim']
        if t>=TD-.03: s['show']=[('do',t-TD)]
        d=t-(TD-.02)
        if d>0: s['flag']['do']=dict(un=min(1,.12+.88*outc(d/.26)) if d<.26 else 1.,drop=(1-outc(d/.24))*7.5,amp=1+1.6*exp(-max(d-.26,0)*3.2) if d>.26 else .7)
        if t<T5b: u=t-T5; k=outc(u/1.1); p=mixv((0,-6.4,.8),(.25*(u-1),-9.4,1.75),k); q=mixv((0,0,3.4),(0,0,2.32),k); s['cam']=(loc('do',p),sac(loc('do',q),t-LANDD,.13),50-6*k-.8*u,0); s['dof']=1.
        else: u=t-T5b; s['cam']=(loc('do',(2.6-1.0*u*.6,-6.9,1.15+.12*u)),loc('do',(.10,-.5,1.50)),56-.8*u,0); s['dof']=.6
        if t>T5b-.12: s['pan']=t-T5b+.12
    elif t<T7:
        s['w']='playa'; s['E']=0
        if t<T6b: s['cam']=shot(t,T6,T6b,(1.6,-8.6,2.1),(-.3,8,4.0),58,(.2,-7.0,2.6),(.3,8,4.3),57)
        elif t<T6c: s['cam']=shot(t,T6b,T6c,(2.7,4.3,1.75),(1.6,26,2.9),62,(3.6,5.7,1.45),(3.6,26,2.6),61)
        elif t<T6d: s['cam']=shot(t,T6c,T6d,(.9,-4.6,1.7),(.05,3.0,1.45),39,(-.2,-4.2,1.6),(.05,3.0,1.45),38); s['gente']=1
        else: s['cam']=shot(t,T6d,T7,(-1.9,-1.7,1.95),(-.86,.85,1.62),50,(-.7,-1.55,1.8),(-.86,.85,1.62),48); s['gente']=1
    elif t<T8:
        u=t-T7; s['isl']['pr']=(np.array([0,2.2,2.6+.12*sin(t*1.7)]),0.,1.); s['lit']={c:1.-sm(t,TX,TX+.12) for c in ORD}; dk=sm(t,TX,TX+.10); s['dim']=1-.62*dk; s['tor']=1-.85*dk; s['act']['pr']=0
        if t<TX: k=u/(TX-T7); a=-128+48*k; s['cam']=(azv(a,17.5-5.5*k,8.5-5.2*k),np.array([0,1.6*k,5.4-.3*k]),60-3*k,0)
        else:
            d=t-TPER; z=max(0,-d*22) if d<0 else .22*abs(sin(d*14))*exp(-d*9); s['cam']=(np.array([.0,-10.9+.35*(t-TX),2.0]),sac(np.array([0,0,3.9]),d,.30),60,0)
            if d>-.24: O['maleta']=Tm(0,-3.2,z)@Rm('z',-12)@Rm('y',5*exp(-max(d,0)*7)*cos(max(d,0)*15)); s['spot'].append((np.array([0,-3.2,.6]),1.6,(1.2,1.0,.75),1.0))
            s['haz']=[((0,-2,20),(0,-3.2,0),1.9,.26,(1.,.85,.55))]
    elif t<T8c:
        u=t-T8; s['saluda']=1; s['lit']={c:1. for c in ORD}; r=70+3.4*u if t<T8b else 66+13*(t-T8b); z=17.+.5*sin(u*1.4)+.5*u; P=azv(UO,r,z); s['obj']['maleta_isla']=1
        if t<T8b: s['isl']['pr']=(P,UO+90,1.); d=azv(UO); side=np.array([-d[1],d[0],0]); s['cam']=(P+d*(12.8-.5*u)+side*(-2.6+1.3*u)+[0,0,2.6],P+[0,0,2.95],57,0)
        else: v=t-T8b; s['isl']['pr']=(P,UO+270,1.); d=azv(UO); side=np.array([-d[1],d[0],0]); s['cam']=(azv(UO,52,20.5)+side*(1.5-.8*v),P+[0,0,1.4],54-3*v,0)
        s['fuera']=True
    elif t<T9:
        k=1-sm5(t,TCJ-.22,TCJ+.04); d=t-TCJ; b=.05*sin(max(d,0)*30)*exp(-max(d,0)*9) if d>0 else 0; B=Tm(0,0,1.0)@Rm('z',14-5*(t-T8c))@Sm(1.25,1.25,1.25*(1+b)); O['ped3']=Tm(0,0,0); O['caja']=B; O['tapa']=B@Tm(0,.86,.62)@Rm('x',-128*k); s['spot']=[(np.array([0,0,1.7]),2.0,(1.12,1.0,.88),1.12)]
        if k>.3: s['foods']=[(0,-.1,2.1),(.2,.1,2.1)]
        s['haz']=[((2,3,17),(0,0,1),1.5,.16,(1.,.85,.55))]; s['cam']=shot(t,T8c,T9,(1.7,-6.3,4.0),(0,0,1.85),43,(.5,-5.4,3.5),(0,0,1.8),43); s['cam']=(s['cam'][0],sac(s['cam'][1],d,.05),*s['cam'][2:]); s['lit']={c:1. for c in ORD}
    elif t<T10:
        s['dim']=.62; s['tor']=.7; k=sm(t,TNV,TNV+.28); s['giro']=('todos',80*(1-k)); 
        if t<T9b: u=t-T9; s['cam']=(azv(82-5*u,15.0,7.4),azv(82-5*u,34,10.0),40,0); s['haz']=[(tuple(azv(79,12,26)),tuple(azv(79+9*sin(u*2.6),31,6)),3.0,.20,(1.,.95,.8))]; s['dim']=.8
        else:
            O['sofa']=Sm(1,1,.60); s['primo']=min(t,TNV+.12); s['cong']=sm(t,TNV+.05,TNV+.2); s['spot']=[(np.array([0,.3,.8]),2.3,(1.0,1.0,1.1),1.0)]; s['haz']=[((0,1.5,20),(0,0,0),1.7,.09+.16*k,(.95,.95,1.))]
            s['cam']=shot(t,T9b,T10,(2.0,-6.6,1.75),(0,0,1.95),52,(.7,-4.7,1.5),(0,0,1.75),52); s['cam']=(s['cam'][0],sac(s['cam'][1],t-TNV-.2,.10),*s['cam'][2:]); s['E']=0
    elif t<T11:
        if t<T10b: u=t-T10; k=sm(t,w(132)-.02,w(132)+.25); s['sit']=1-k; s['cam']=(azv(121+4*u,15.5+1.2*k,7.4),azv(121+4*u,34,9.9),45+4*k,0); s['lit']={c:1. for c in ORD}
        else:
            s['gate']=dict(do=sm(t,T10b-.1,T10b+.85),pr=sm(t,T10c-.25,T10c+.75)); s['dim']=.6; s['tor']=.8
            f=lambda c,v:(UX*(1 if c=='do' else -1)*(9.5+1.5*v)+[0,0,2.2],UX*(1 if c=='do' else -1)*26+[0,0,6.4],62-3*v,0)
            a,b=f('do',t-T10b),f('pr',t-T10c); k=sm5(t,T10c-.2,T10c+.2); s['cam']=(polar(a[0],b[0],k),polar(a[1],b[1],k),a[2]+(b[2]-a[2])*k,0)
            if 0<k<1: s['whip']=k
    elif t<T13:
        c='ve' if t<T12 else 'mx'; t0=T11 if c=='ve' else T12; tn=TV_ if c=='ve' else TM_; sg=1 if c=='ve' else -1; u=t-t0; d=UX*sg; sd=UN*sg
        s['gate']=dict(do=1.,pr=1.); s['dim']=.45+.40*sm(t,tn,tn+.3); s['tor']=.9; s['isl'][c]=isla_pais(c,t,t0-.35); s['lit']={q:sm(t,tn,tn+.1) for q in ORD}; s['big']=c
        k=outc(u/1.7); p=d*(3.6+1.0*k)+sd*(2.6-3.0*k+.12*u)+np.array([0,0,3.0+.9*k]); q=d*20+np.array([0,0,5.75-.30*k]); s['cam']=(p,sac(q,t-tn,.16),54-3*k-.5*u,0)
        z=.9*sm(t,tn-.9,tn+.0) if 0 else 0
    elif t<T_LOGO:
        s['gate']=dict(do=.0,pr=.0); s['dim']=.74; s['lit']={c:0. for c in ORD}
        for c in('ve','mx'): s['isl'][c]=isla_duelo(c,t)
        CK=UN*1.2+np.array([0,0,11.0+.06*sin(t*1.6)]); az=lambda x:radians(101.25+x)
        RJ=Tm(*CK)@Rm('z',YU)@Sm(1.05)
        if t<T14+0: h=9+3*sm5(t,T13,TDOCE); O['reloj']=RJ; O['horario']=RJ@Tm(0,-.15,0)@Rm('y',h*30); O['minutero']=RJ@Tm(0,-.20,0)@Rm('y',h*360); s['spot'].append((CK,2.5,(1.15,1.02,.85),1.12))
        p1=lambda x,R_,z:np.array([R_*cos(az(x)),R_*sin(az(x)),z])
        A=lambda t:(p1(-9+4*(t-T13),9.7-.30*(t-T13),9.4),CK+[0,0,-.28],50,0)
        def D(t): u=t-T13b; return p1(2.5*sin(u*.5),18.6-.10*u,6.4),np.array([0,0,6.55]),61.5,0
        if t<T13b: s['cam']=A(t); s['cam']=(s['cam'][0],sac(s['cam'][1],t-TDOCE,.08),50,0)
        elif t<T13c:
            k=sm5(t,T13b,T13b+.75); a,b=A(t),D(t); s['cam']=(polar(a[0],b[0],k),mixv(a[1],b[1],k),a[2]+(b[2]-a[2])*k,0); s['mb']=k<1
        elif t<T14:
            u=t-T13c; k=sm(t,w(187)-.05,w(187)+.2); s['giro']=('mitad',95*k); s['cam']=(azv(56.25,14.6+.4*u,7.9),sac(azv(56.25,34,10.8),t-TFR,.22),50,0); s['isl']={}; O.clear(); s['spot']=[]; s['dim']=.95; s['sit']=0
        elif t<T15:
            u=t-T14; s['cam']=D(t-T14+T13b+3); s['bur']=1; fw=-UN; C_=UN*11.0+np.array([0,0,6.3])
            for i,(x,y,t0,v,sc,c,ph) in enumerate(BUR):
                d=t-t0
                if d<0: continue
                z=-1.6+v*d*.92; kj=sm5(t,TUN-.15+.012*(i%7),T1V); P=UX*(-x)*(1-y*.02)+UN*y+np.array([0,0,z]); 
                if z>15.5 and kj<=0: continue
                P=mixv(P,C_,kj); q=sc*(1-.80*kj)*back(d/.3)*(1-(1-kj)*sm(6.4+(z-6.4)*18.6/(18.6-y),9.6,11.4))
                if kj>=1: continue
                O[f'bur{i}']=Tm(*P)@Rm('z',YU+9*sin(t*1.7+ph))@Rm('y',5*sin(t*1.3+ph))@Sm(max(q,.01))
            d=t-T1V
            if d>0: O['unico']=Tm(*(C_+[0,0,.08*sin(t*3)]))@Rm('z',YU+7*sin(d*3))@Sm(max(2.5*back(d/.30)*(1-sm(t,T15-.16,T15)*.9),.01)); s['spot'].append((C_,2.6,(1.25,1.12,.9),1.12))
            s['mar']=1
        else:
            v=sm(t,T15,TV+.3); R_=18.9-1.8*v; s['cam']=(p1(3.0-3.0*v,R_,6.9+.2*v),np.array([0,0,5.9+.25*v]),61.5,0); k=outc((t-T15+.35)/1.5); s['cor']=(np.array([0,0,20-(20-6.5)*k+.10*sin(t*1.5)])+UN*1.6,1.18,t*30)
        if T13b<=t<T13c or T14<=t<T15: s['mar']=1
        if s['mar']: s['mar']=(UN*1.2+np.array([0,0,6.75+.05*sin(t*2)]),max(back((t-T13b-.25)/.6),.001),YU)
        if t<T13b+.25: s['mar']=None
    else: s['w']='negro'; s['cam']=(np.array([0,-10,2.]),np.zeros(3),50,0)
    for c in s['isl']: s['act']={k:0. for k in ORD}
    return s
if __name__=='__main__':
    print({k:round(v,2) for k,v in globals().items() if k.startswith('T') and isinstance(v,float)})
    for x in np.arange(0,TF,1/24): estado(x)
    print('fotogramas',round(TF*24))
