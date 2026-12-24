"""Guion maestro: estado(t) puro, compartido por el render 3D, la composicion y el audio"""
import json, numpy as np
from math import *
FPS=24; TV=69.23; TF=71.0   # fin de voz / fin de la pieza antes del cierre
ORD=['do','pr','cl','pe','co','ve','ar','uy','mx','gt','sv','hn','cr','ni','cu','pa']
NAMES=['do','gt','sv','hn','cr','ni','cu','pa','pr','cl','pe','co','ve','ar','uy','mx']; SLOT={c:i for i,c in enumerate(NAMES)}
RC=22.; RS=17.4
W=json.load(open('/tmp/w/w_cut.json'))
def _snap():
    import soundfile as sf
    a,sr=sf.read('/tmp/w/voz.wav'); h=sr//200; e=np.convolve(a**2,np.ones(h*3)/(h*3),'same')[::h]; db=10*np.log10(e+1e-9); out={}
    con=[i for i,w in enumerate(W) if w[0]=='Con' and i<112]+[]
    nom={}
    for k,i in enumerate(con):
        j=(con[k+1] if k<15 else 116); n=j-(2 if ORD[k] in('do','pr','sv','cr') else 1)
        t=W[n][1]; a0,a1=int((t-.12)*200),int((t+.16)*200); q=a0+int(np.argmin(db[a0:a1])); nom[ORD[k]]=round(q/200+.03,3); out[ORD[k]]=W[i][1]
    return out,nom,con
CON,NOMT,CI=_snap()
FIN={c:(CON[ORD[i+1]] if i<15 else W[116][1]) for i,c in enumerate(ORD)}
T5=W[116][1]; TCOR=W[118][1]; T6=W[120][2]+.02; T7=W[130][1]; TN7=W[133][1]; T8=W[134][2]; TN8=W[137][1]; T9=W[139][1]; T10=W[157][1]; TQ=W[159][1]
WH=.17   # medio latigazo de camara
LAND={c:CON[c]+.52 for c in ORD}
def sm(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def sm5(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x**3*(x*(6*x-15)+10)
def outc(x): x=min(max(x,0),1); return 1-(1-x)**3
def mixv(a,b,k): return np.asarray(a,float)*(1-k)+np.asarray(b,float)*k
def Rz(d,v): a=radians(d); v=np.asarray(v,float); return np.array([v[0]*cos(a)-v[1]*sin(a),v[0]*sin(a)+v[1]*cos(a),v[2]])
def ang(c): return SLOT[c]*22.5
def loc(c,p,r=RS): return Rz(ang(c)-90,np.array([0,r,0])+np.asarray(p,float))   # local escenario -> mundo
# --- 16 movimientos de camara distintos: (pos inicial, objetivo inicial, fov inicial, giro inicial, deriva) ; todos llegan al mismo encuadre
B0,B1,BF=(0,-9.4,1.75),(0,0,2.32),44.
MOV=dict(do=((0,-4.6,1.0),(-.3,-1.0,.9),40,0,(.55,0,0)), pr=((4.2,-7.6,1.0),(0,0,2.0),46,0,(-.6,0,.1)), cl=((-4.4,-7.4,2.8),(0,0,2.2),44,0,(.6,0,0)), pe=((0,-7.8,6.4),(0,0,3.6),44,0,(0,.7,-.1)),
 co=((0,-9.0,.55),(0,0,4.2),46,0,(.5,.2,.15)), ve=((3.0,-9.2,1.2),(3.0,0,2.2),44,0,(-.6,0,0)), ar=((0,-12.5,2.6),(0,0,2.6),30,0,(-.4,.5,0)), uy=((-3.6,-9.2,3.4),(-1.6,0,1.2),44,0,(.5,.2,-.1)),
 mx=((1.0,-5.6,3.9),(0,1.5,4.0),50,-7,(-.5,0,.1)), gt=((-3.4,-9.0,1.0),(-3.2,0,2.0),44,0,(.55,.2,0)), sv=((-.5,-5.0,1.5),(-.55,-2.0,.6),42,0,(.5,.1,0)), hn=((4.6,-7.0,3.4),(0,0,2.0),44,5,(-.6,0,0)),
 cr=((-1.2,-6.2,.7),(0,0,1.2),50,0,(.5,-.3,.1)), ni=((0,-6.0,2.3),(0,0,1.9),60,0,(0,.7,0)), cu=((-4.6,-7.2,1.0),(0,0,2.0),44,-4,(.6,0,.1)), pa=((0,-10.0,5.6),(0,0,1.4),50,0,(-.4,.7,-.2)))
def cam_pais(c,t):
    a=CON[c]-.05; b=FIN[c]; m=MOV[c]; k=outc((t-a)/.85); u=(t-a-.3)/(b-a); d=np.array(m[4])*(u-.45)
    p=mixv(m[0],B0,k)+d; q=mixv(m[1],B1,k)+d*.12; f=m[2]+(BF-m[2])*k-1.6*u; g=m[3]*(1-k)
    # sacudida al caer la bandera
    s=t-LAND[c]; 
    if s>0: e=.07*exp(-s*9); q=q+[e*sin(s*70),0,e*cos(s*83)]
    return loc(c,p),loc(c,q),f,g
def spl(x,X,Y):
    from scipy.interpolate import PchipInterpolator as Pc
    return Pc(X,np.array(Y,float))(min(max(x,X[0]),X[-1]))
def polar(a,b,k):
    ra,rb=hypot(*a[:2]),hypot(*b[:2]); ta,tb=atan2(a[1],a[0]),atan2(b[1],b[0]); d=(tb-ta+pi)%(2*pi)-pi; r=ra+(rb-ra)*k; h=ta+d*k; return np.array([r*cos(h),r*sin(h),a[2]+(b[2]-a[2])*k])
# --- islas
GA=dict(do=11.25,pr=191.25); UX=np.array([cos(radians(11.25)),sin(radians(11.25)),0]); UN=np.array([-sin(radians(11.25)),cos(radians(11.25)),0])   # camara del duelo hacia +UN
def isla_st(c,t):
    """posicion y giro de la isla, o None"""
    t0=(TN7-1.05) if c=='do' else (TN8-1.05); sg=1 if c=='do' else -1
    if t<t0-.05: return None
    k=outc((t-t0)/1.5); r=29.5-(29.5-15.6)*k; adv=sm5(t,T9+.45,T9+2.75); r=r+(3.0-r)*adv; z=2.6+.12*sin(t*1.7)
    # giro: 0 = mirando al centro; al final gira hacia la camara del duelo
    face=degrees(atan2(-UX[1]*sg,-UX[0]*sg)); tgt=degrees(atan2(UN[1],UN[0])); fin=tgt-(-sg)*16*1.0
    d=(fin-face+180)%360-180; a=face+d*adv
    return UX*sg*r+np.array([0,0,z]),a+90,adv      # giro z tal que -Y local mire al angulo a
FLT=[TN7-1.05,TN8-1.05]
# --- relampagos: (tiempo, acimut o None)
REL=[(1.15,95,.5),(5.0,80,.5),(7.0,60,.7),(8.9,110,.8),(T6+.10,90,1.6),(T6+.42,70,1.1),(51.4,130,.9),(T9+1.5,None,.5),(T10+.2,None,.5)]+[(CON[c]+1.0,ang(c)+(9 if i%2 else -9),.45) for i,c in enumerate(ORD) if i%3==1]
def flash(t):
    f=0
    for a,_,g in REL:
        d=t-a
        if 0<=d<.6: f+=g*(exp(-d*9)*(1 if int(d*24)!=2 else .25))
    return min(f,1.7)
def energia(t):
    """animo del publico 0..1.3"""
    if t<10: return .25+.75*sm(t,6.2,7.2)
    if t<T5: i=sum(CON[c]<=t for c in ORD)-1; c=ORD[max(i,0)]; e=.45+.022*i; d=t-LAND[c]; n=t-NOMT[c]; return e+(.35*exp(-max(d,0)*1.6) if d>0 else 0)+(.55*exp(-n*.9) if n>0 else 0)
    if t<T6: return .85+.4*sm(t,TCOR,TCOR+.4)
    if t<TN7-.05: return 1.2*(1-sm(t,T6,T6+.45))
    if t<T9+1: d=t-TN7; n=t-TN8; e=.0; return max(.0 if d<0 else 1.3*exp(-d*.35),0 if n<0 else 1.3*exp(-n*.35))
    if t<T10: return .62
    return .35
def estado(t):
    s=dict(t=t,E=energia(t),fl=flash(t),fog=1.,cl=0.,title=None,blk=0.,dof=None,exp=1.)
    if t<6.12:
        s['w']='map'; 
        # 1: vuelo rasante; 2: sube con las banderas
        k=sm5(t,0,2.75); kf=t/2.7
        p0=np.array([-17+3*kf,-66+26*kf,2.0+1.0*kf]); q0=np.array([4-3*kf,-34+22*kf,1.6])
        p1=np.array([-7.,-86.,92.]); q1=np.array([-6.,-12.,0]); p=mixv(p0,p1,k**1.25); q=mixv(q0,q1,k**.9); f=50+6*k
        u=sm(t,2.75,6.1); v=max(t-2.75,0)
        if v>0: z=92+ 3*v+ 9.2*v**2.25; p=np.array([-7+2*sin(v*.8),-86-6*v,z]); tz=0+ (z+6)*sm5(t,2.9,4.5); q=np.array([-6.,-12.,tz]); f=56-4*sm(t,3,5)
        s['cam']=(p,q,f,4*sin(t*1.1)*(1-k)); s['on']={c:sm(t,.12+.14*i,.12+.14*i+.18) for i,c in enumerate(sorted(ORD,key=lambda c:{'ar':0,'uy':1,'cl':2,'pe':3,'co':4,'ve':5,'pa':6,'cr':7,'ni':8,'hn':9,'sv':10,'gt':11,'mx':12,'cu':13,'do':14,'pr':15}[c]))}
        s['cl']=sm(t,5.15,6.0); s['camz']=p[2]; return s
    s['w']='oli'; s['lit']={c:(sm(t,LAND[c]-.14,LAND[c]+.05)) for c in ORD}; s['act']={c:0. for c in ORD}; s['flag']={}; s['show']=[]; s['gate']=dict(do=0.,pr=0.); s['cor']=None; s['mar']=None; s['isl']={}
    s['dim']=1.
    if t<CON['do']-WH:
        k=sm5(t,6.05,9.9); u=t-6.1
        p=spl(u,[0,.9,1.9,2.9,3.75],[(-62,-165,92),(-38,-112,66),(-17,-62,43),(-6,-26,23),(-1,-9,9.5)]); q=spl(u,[0,1.9,2.9,3.75],[(0,0,22),(0,0,14),(0,6,9),(0,16,8)]); s['cam']=(p,q,52+4*k,2.5*sin(u*.8)); s['cl']=1-sm(t,6.15,7.25); s['title']=(W[21][1],CON['do']-.12)
    elif t<T5-WH:
        i=max(sum(CON[c]-0*WH<=t for c in ORD)-1,0); c=ORD[i]; s['c']=c; s['cam']=cam_pais(c,max(t,CON[c]-.05))
        # latigazo
        nx=ORD[i+1] if i<15 else None
        if i==0 and t<CON['do']+WH:
            k=sm5(t,CON['do']-WH,CON['do']+WH); s0=estado(CON['do']-WH-1e-3)['cam']; b=cam_pais(c,t); s['cam']=(mixv(s0[0],b[0],k),mixv(s0[1],b[1],k),s0[2]+(b[2]-s0[2])*k,s0[3]*(1-k)); s['whip']=k
        elif t<CON[c]+WH and i>0:
            a=cam_pais(ORD[i-1],t); b=cam_pais(c,t); k=sm5(t,CON[c]-WH,CON[c]+WH); s['cam']=(polar(a[0],b[0],k),polar(a[1],b[1],k),a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k); s['whip']=k
        elif nx and t>CON[nx]-WH:
            a=cam_pais(c,t); b=cam_pais(nx,t); k=sm5(t,CON[nx]-WH,CON[nx]+WH); s['cam']=(polar(a[0],b[0],k),polar(a[1],b[1],k),a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k); s['whip']=k
        s['dof']=1. if 'whip' not in s else 0.
    # banderas / bailarines visibles
    for i,c in enumerate(ORD):
        t0=CON[c]-WH
        if t>=t0 and t<T6+1.45: s['show'].append((c,t-CON[c]))
        d=t-(LAND[c]-.42)
        if d>0 and t<T6+99: s['flag'][c]=dict(un=min(1,.12+.88*outc(d/.42)) if d<.42 else 1.,drop=(1-outc(d/.34))*7.5,amp=1+1.6*exp(-max(d-.40,0)*3.2) if d>.4 else .7)
        s['act'][c]=(1. if (t>=t0 and t<FIN[c]-WH+.17) else (.42 if t>=t0 else 0))
    s['ring']=0 if t<T5-.05 else sm5(t,T5-.05,T5+1.0)
    s['ringup']=0. if t<T6+.45 else (t-T6-.45)**2*60
    if t>=T5-WH and t<T6+0:
        k=sm5(t,T5-WH,T5+1.1); a=cam_pais('pa',t); u=t-T5; h=radians(ang('pa')+180-12+u*10); rr=52-1.8*u; pb=np.array([rr*cos(h),rr*sin(h),56-1.6*u]); qb=np.array([0,0,11.5])
        pc=polar(a[0],pb,k); pc[2]=a[0][2]+(pb[2]-a[0][2])*k**.72; s['cam']=(pc,mixv(a[1],qb,k),a[2]+(58.5-a[2])*k,0); s['act']={c:.95 for c in ORD}
    if t>=TCOR-.75 and t<T6+1.4: k=outc((t-TCOR+.75)/1.6); s['cor']=(np.array([0,0,52-(52-24.5)*k]),4.4,t*38)
    if T6+1.32<=t: s['flag']={c:f for c,f in s['flag'].items() if c in('do','pr')}; s['ring']=0
    if T6<=t<T7-.02:
        u=t-T6; s['act']={c:(.55*(1-sm(u,.14+.045*NAMES.index(c)*(c not in('do','pr')),.30+.045*NAMES.index(c))) if c not in('do','pr') else .9) for c in ORD}
        s['lit']={c:(1. if c in('do','pr') else 1-sm(u,.14+.045*NAMES.index(c),.26+.045*NAMES.index(c))) for c in ORD}; s['dim']=1-.62*sm(u,.05,.8)
        if u<1.32: 
            b=estado(T6-1e-3)['cam']; k=sm(u,0,1.3); s['cam']=(mixv(b[0],b[0]*[1.04,1.04,1.10],k),b[1]*(1-k)+np.array([0,0,1.])*k,b[2],0)
        else:
            v=(t-T6-1.32)/(T7-T6-1.32); h=11.25+180*sm5(v,.42,.72); d=Rz(h,(1,0,0)); s['cam']=(-d*7.5+np.array([0,0,2.1]),d*25+np.array([0,0,6.2-.6*v]),62-5*v+3*sm(v,.42,.55)*(1-sm(v,.6,.75)),0)
        s['gate']=dict(do=sm(t,T6+1.30,T6+2.35),pr=sm(t,T6+1.75,T7+.0))
    if t>=T7-.02:
        s['act']={c:(0. if c not in('do','pr') else .5) for c in ORD}; s['lit']={c:(1. if c in('do','pr') else 0.) for c in ORD}; s['dim']=.38+.42*sm(t,TN7,TN7+.3)
        s['show']=[]; s['flag']={}; s['gate']=dict(do=1.,pr=1.)
        for c in('do','pr'):
            q=isla_st(c,t)
            if q is not None: s['isl'][c]=q
        if t<T9:
            c='do' if t<T8 else 'pr'; t0=T7 if c=='do' else T8; sg=1 if c=='do' else -1; u=t-t0; d=UX*sg; sd=UN*(1 if c=='do' else -1)
            k=outc(u/1.6); p=d*(2.0+3.0*k)+sd*(3.2-2.6*k)+np.array([0,0,2.2+1.5*k]); q=d*20+np.array([0,0,6.6-1.1*k]); f=56-6*k-1.5*u
            if c=='pr' and u<WH*2: a=estado(T8-1e-3)['cam']; kk=sm5(u,0,WH*2); s['cam']=(polar(a[0]+UN*.4,p,kk),polar(a[1],q,kk),a[2]+(f-a[2])*kk,0); s['whip']=kk
            else: s['cam']=(p,q,f,0)
            s['big']=c
        else:
            k=sm5(t,T9-.02,T9+1.7); a=estado(T9-1e-3)['cam'] if t>T9-.01 else None; u=t-T9
            v=sm(t,T10-.2,TF); az=radians(101.25+2.5*sin((u-1.7)*.55)*(1-sm(t,T10-1.2,T10+.3))); R_=18.2-1.2*sm(t,T9+1.5,T10)-1.5*v; pb=np.array([R_*cos(az),R_*sin(az),6.2+.6*v]); qb=np.array([0,0,5.7+.1*v]); fb=61.5
            s['cam']=(polar(a[0],pb,k),mixv(a[1],qb,k),a[2]+(fb-a[2])*k,0)
        if t>T9+1.2: k=back((t-T9-1.3)/.8) ; s['mar']=(UN*1.2+np.array([0,0,6.55+.06*sin(t*2)]),max(k,.001),degrees(atan2(UN[1],UN[0]))+90)
        if t>T9+.9: k=outc((t-T9-.9)/2.0); s['cor']=(np.array([0,0,26-(26-8.0)*k+.12*sin(t*1.5)])+UN*1.2,1.0,t*32)
    s['blk']=sm(t,TV+.75,TF-.12)
    return s
def back(x,c=1.70158):
    x=min(max(x,0),1); return 1+(c+1)*(x-1)**3+c*(x-1)**2
if __name__=='__main__':
    for c in ORD: print(c,CON[c],round(LAND[c],2),NOMT[c],W[CI[ORD.index(c)]][0],FIN[c])
    print(T5,TCOR,T6,T7,TN7,T8,TN8,T9,T10,TQ)
    for x in np.arange(0,TF,1/24): estado(x)
