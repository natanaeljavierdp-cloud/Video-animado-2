"""Demostraciones de combate de cada pueblo: motor de claves con apoyos fijos, agarres por el arma, camara lenta y pose viva"""
import numpy as np
from math import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from person import R,nz,eul,rotax
HZ=240.
def sm(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
DEF=dict(pos=(0,0),h=(-.06,),yaw=(0,),pel=(0,0,0),sp=(0,0,0),G=(0,0),gw=(1,),R=(-.36,-.25,1.10),D=(0,0,1),L=(.36,-.2,1.05),N=(0,-1,0),DL=(0,0,1),lg=(0,),ls=(.4,),PR=(-.7,.5,-.5),PL=(.7,.5,-.5),ww=(0,),RW=(0,0,1),DW=(0,0,1),ro=(0,),FL=(0,0,0),FR=(0,0,0),dr=(0,),F=(1,0,0),g=(-1,),HD=(0,0,1),hw=(0,),bw=(0,),pull=(-.1,-.2,1.4))
LARGO=dict(taino=.97,azteca=.88,maya=2.24,inca=.80,mapuche=3.32,caribe=.80,muisca=2.27)
LAG=dict(sp=.02,R=.035,D=.045,L=.035,N=.035,G=-.03)
class Coreo:
    """C: canales {canal:{t:valor}}; pies {'l':[(ta,tb,x,y,giro[,levanta])],...}; H golpe final (s de movimiento); lento=(centro,ancho,velocidad)"""
    def __init__(s,C,pies,H,dur,lento=(None,.22,.4),g=.12,vivo=1.,hsw={},gira={},via={}):
        s.gira,s.via=gira,via
        s.C,s.pies,s.H,s.g,s.vivo,s.hsw=C,pies,H,g,vivo,hsw; tt=np.arange(-.6,dur+1.2,1/HZ); s.tt=tt; s.ch={}
        for k,d in DEF.items():
            K=C.get(k) or {0.:d}; t=np.array(sorted(K)); v=np.array([np.atleast_1d(K[a]) for a in t],float).reshape(len(t),-1)
            a=np.repeat(v[:1],len(tt),0) if len(t)==1 else np.stack([PchipInterpolator(t,v[:,j])(np.clip(tt-LAG.get(k,0),t[0],t[-1])) for j in range(v.shape[1])],1)
            s.ch[k]=gaussian_filter1d(a,.013*HZ,axis=0,mode='nearest')
        # tiempo de video -> tiempo de movimiento
        c,w,v=lento; c=H-.06 if c is None else c; m=np.arange(-.6,dur+1.2,1/480.); sp=1-(1-v)*np.exp(-((m-c)/(w*.5))**4); u=np.cumsum(1/sp)/480.; u-=np.interp(0,m,u); s.mu,s.mm=u,m; s.HV=float(np.interp(H,m,u)); s.v2m=lambda x: float(np.interp(x,s.mu,s.mm)); s.m2v=lambda x: float(np.interp(x,s.mm,s.mu))
    def c(s,k,t): i=(t+.6)*HZ; i=min(max(i,0),len(s.tt)-1.001); j=int(i); f=i-j; a=s.ch[k]; return a[j]*(1-f)+a[j+1]*f
    def pie(s,q,t):
        """apoyo de la punta: fijo mientras pisa, arco al pasar"""
        P=s.pies[q]; 
        for i,p in enumerate(P):
            if t<=p[1] or i==len(P)-1: 
                if t>=p[0] or i==0:
                    fy=p[4]; k=s.gira.get((q,i))
                    if k: fy=float(PchipInterpolator(sorted(k),[k[x] for x in sorted(k)])(np.clip(t,min(k),max(k))))
                    return np.array([p[2],p[3],p[6] if len(p)>6 else 0.]),fy,(p[5] if len(p)>5 else 0.),1.
                a=P[i-1]; u=(t-a[1])/(p[0]-a[1]); e=u*u*u*(u*(6*u-15)+10); L=hypot(p[2]-a[2],p[3]-a[3]); hh=s.hsw.get((q,i),min(.06+.12*L,.2)); z=hh*sin(pi*u**.85)**1.1; pa,pb=[x[5] if len(x)>5 else 0. for x in (a,p)]
                z+=(a[6] if len(a)>6 else 0.)*(1-e)+(p[6] if len(p)>6 else 0.)*e; ya=s.gira.get((q,i-1)); ya=ya[max(ya)] if ya else a[4]; a=a[:4]+(ya,)
                if (q,i) in s.via:   # el pie rodea al otro en los giros
                    cx,cy,g=s.via[q,i]; r0,r1=hypot(a[2]-cx,a[3]-cy),hypot(p[2]-cx,p[3]-cy); a0,a1=atan2(a[3]-cy,a[2]-cx),atan2(p[3]-cy,p[2]-cx); dl=(a1-a0+pi)%(2*pi)-pi; dl+=2*pi*g if dl*g<=0 or abs(dl)<1.6 else 0; an=a0+dl*e; r=(r0+(r1-r0)*e)*(1-.25*sin(pi*u)); return np.array([cx+r*cos(an),cy+r*sin(an),z]),a[4]+(p[4]-a[4])*e,pa*(1-e)+pb*e+30*sin(pi*min(u*1.5,1))*(1-u),0.
                return np.array([a[2]+(p[2]-a[2])*e,a[3]+(p[3]-a[3])*e,z]),a[4]+(p[4]-a[4])*e,pa*(1-e)+pb*e+38*sin(pi*min(u*1.5,1))*(1-u)-14*sin(pi*u)*(u>.5)*(u-.5)*2,0.
class Vivo:
    def __init__(s,sem=0): r=np.random.RandomState(sem+3); s.f=r.uniform(.85,1.2,8); s.p=r.uniform(0,6.28,8)
    def __call__(s,i,t,w): return sin(t*w*s.f[i]+s.p[i])
def fase(per,co,t0,org=(0,0),sem=0,z=0.):
    """funcion de pose para Guerrero; t en segundos de video absolutos"""
    H=per.B.head; vi=Vivo(sem); Lg={q:(np.linalg.norm(H['calf_'+q]-H['thigh_'+q])+np.linalg.norm(H['foot_'+q]-H['calf_'+q])) for q in 'lr'}
    def f(t):
        v=t-t0; m=co.v2m(v); c=lambda k:co.c(k,m); yaw=float(c('yaw')[0]); w=sm(v,co.HV+.12,co.HV+.7)*co.vivo; b=vi(0,t,2.7); b2=vi(1,t,1.6)
        px,py=c('pos'); pel=c('pel').copy(); sp=c('sp').copy(); h=float(c('h')[0]); ro=float(c('ro')[0])
        h+=w*(.007*b-.006); px+=w*.012*b2; sp=sp+w*np.array([-1.5*b,.7*b2,1.6*vi(2,t,1.1)]); pel=pel+w*np.array([0,.8*b2,0])
        o=dict(yaw=yaw,pel=tuple(pel),spine=tuple(sp),_k=0.,_c=0.,_t=t,_ph=0.,_m=m,_v=v,_w=w,roll=ro)
        Y=R('z',yaw)[:3,:3]; Rp=Y@eul(*pel); pv=H['pelvis']
        # pies y altura de cadera al alcance
        for q in 'lr':
            p,fy,fp,pl=co.pie(q,m); hip=lambda:np.array([px,py,pv[2]+h])+Rp@(H['thigh_'+q]-pv)
            def ank(fp): return p+(R('z',fy)@R('x',fp))[:3,:3]@(H['foot_'+q]*[0,1,1]-[0,H['ball_'+q][1],0])
            mx=Lg[q]*.985; k=0
            if ro<.5 and pl:
                while np.linalg.norm(ank(fp)-hip())>mx and k<30: fp+=2; k+=1
                k=0
                while np.linalg.norm(ank(fp)-hip())>mx and k<120: h-=.004; k+=1
            elif ro<.5:
                a_=ank(fp); d=a_-hip(); n=np.linalg.norm(d)
                if n>mx: p=p-d*(1-mx/n)
            o['_f'+q]=(p,fy,fp,pl)
            o['foot_'+q]=p+[org[0],org[1],z]; o['fyaw_'+q]=fy; o['fpitch_'+q]=fp+ (12*sin(pi*radians(min(max(-fp,0),0))))
        o['pos']=np.array([px+org[0],py+org[1],z]); o['dz']=h
        if ro>.01:   # rodada: el cuerpo se apoya siempre en el suelo
            o['_ro']=ro; o['pos']=np.array([px+org[0],py+org[1],z]); q_=dict(o); q_.pop('grip',None); Rs=Rp; X_={'pelvis':np.array([px,py,pv[2]+h])}; pr='pelvis'
            for b_ in ('spine_01','spine_02','spine_03'): R0=Rs; Rs=Rs@eul(*(sp/3)); X_[b_]=X_[pr]+R0@(H[b_]-H[pr]); pr=b_
            hd_=c('G')[1]; Rn=Rs@eul(hd_*.4,0,0); X_['neck_01']=X_['spine_03']+Rs@(H['neck_01']-H['spine_03']); X_['head']=X_['neck_01']+Rn@(H['head']-H['neck_01']); ct=X_['head']+Rn@eul(hd_*.6,0,0)@np.array([0,.0,.10]); C_=lambda a:X_['spine_03']+Rs@(np.asarray(a)-H['spine_03'])
            zs=[ct[2]-.125,X_['neck_01'][2]-.09,X_['spine_03'][2]-.145,X_['spine_02'][2]-.14,X_['pelvis'][2]-.15,C_(H['upperarm_l'])[2]-.075,C_(H['upperarm_r'])[2]-.075,C_(c('R'))[2]-.05,C_(c('L'))[2]-.05]
            for q in 'lr': a_=X_['pelvis']+Rp@c('FL' if q=='l' else 'FR'); zs+=[a_[2]-.09]
            h-=min(zs)*float(sm(ro)); o['dz']=h
        if ro>.01:   # las piernas van con la cadera
            pw=np.array([px+org[0],py+org[1],z+pv[2]+h])
            for q,sg in (('l',1),('r',-1)):
                p,fy,fp,_=o['_f'+q]; Rw=(R('z',fy)@R('x',fp))[:3,:3]; aw=p+[org[0],org[1],z]+Rw@(H['foot_'+q]*[0,1,1]-[0,H['ball_'+q][1],0]); loc=c('FL' if q=='l' else 'FR'); al=pw+Rp@loc; Rl=Rp@R('x',30)[:3,:3]
                from scipy.spatial.transform import Rotation as Q,Slerp
                k=float(sm(ro)); o['Rf_'+q]=Slerp([0,1],Q.from_matrix(np.stack([Rw,Rl])))(k).as_matrix(); o['ank_'+q]=aw*(1-k)+al*k
            o['legR']=Rp if ro>.5 else Y
        # cabeza: mira estable
        gy,gp=c('G'); gw=float(c('gw')[0]); wr=lambda a:(a+180)%360-180; bz=yaw+pel[2]+sp[2]; hz=np.clip(wr(gy-bz),-78,78)*gw; hx=np.clip(gp-(wr(pel[0])+sp[0])*.9,-40,40)*gw; hy=-(pel[1]+sp[1])*.6*gw
        hx=hx*(1-ro)+gp*ro; hz*=1-ro; hy*=1-ro; o['head']=(hx+w*(.8*vi(3,t,1.3)-.4*b),hy+w*1.0*vi(4,t,.9),hz+w*2.2*vi(5,t,.8))
        o['_F']=c('F'); o['pole_r']=c('PR'); o['pole_l']=c('PL'); rg=np.exp(-((v-co.HV-.62)/.10)**2)+.8*np.exp(-((v-co.HV-1.55)/.12)**2); o['curl_r']=64-16*rg*co.vivo; o['curl_l']=62-14*rg*co.vivo*float(c('lg')[0]); o['_rg']=rg*co.vivo
        ww=float(sm(c('ww')[0])); Rk,D,L,N,DL=c('R'),nz(c('D')),c('L'),nz(c('N')),nz(c('DL')); lg=float(sm(c('lg')[0])); ls=float(c('ls')[0]); RW,DW=c('RW'),nz(c('DW'))
        Rk=Rk+w*np.array([.006*b2,.008*vi(6,t,1.4),.010*b+.012*rg]); D=nz(D+w*np.array([.030*vi(6,t,1.5)+.05*rg,.025*b2,0])); L=L+w*np.array([.006*vi(7,t,1.3),.006*b2,.010*b])
        def grip(s_,q,chest,Rc,X):
            P=chest(Rk); d=Rc@D
            if ww>0: P=P*(1-ww)+(RW+np.array([org[0],org[1],z]))*ww; d=nz(d*(1-ww)+DW*ww)
            if ww<.5 and s_.name in LARGO and ro<.01:   # ninguna punta entra en el suelo
                for e in (LARGO[s_.name]-g_ if g_>0 else LARGO[s_.name]-co.g, -(g_ if g_>0 else co.g)):
                    zt=P[2]+d[2]*e-z
                    if zt<.05: dz=(.05-P[2]+z)/e; hz_=np.hypot(d[0],d[1]); d=np.array([d[0],d[1],0])*sqrt(max(1-dz*dz,.01))/max(hz_,1e-6)+[0,0,dz] if abs(dz)<1 else d
            s_.wp=(P,d)
            if q=='r': return P,nz(d*(1-hw)+(Rc@HD)*hw)
            Pl=chest(L)*(1-lg)+(P+d*ls)*lg; dl=nz((Rc@DL)*(1-lg)+d*lg); s_.nl=Rc@N; s_.lgw=lg; return Pl,dl
        HD=nz(c('HD')); hw=float(sm(c('hw')[0])); g_=float(c('g')[0]); o['_g']=g_ if g_>0 else co.g
        o['_bw']=float(sm(c('bw')[0])); o['grip']=grip; return o
    return f
# ---------- armas en la mano
def asta(co,q='r',tw=None):
    """arma que sigue la palma real y el eje de la clave"""
    def f(per,t):
        from guerreros import eje
        c=per.palma(q)[0]; P,d=per.wp; F=per.pose.get('_F',(1,0,0)); m=eje(c,d,per.Rb['spine_03']@np.asarray(F,float)); m[:3,3]=c-m[:3,2]*per.pose['_g']; return m
    return f
def rodela(sep=.105,up=(0,0,1)):
    """escudo sujeto al antebrazo izquierdo"""
    def f(per,t):
        from guerreros import eje
        a,b=per.X['lowerarm_l'],per.X['hand_l']; fd=nz(b-a); n=per.nl; n=nz(n-fd*(n@fd)*.8); c=a*.35+b*.65; return look_up(c+n*sep,n,per.Rb['spine_03']@np.asarray(up,float))
    return f
def look_up(p,n,u):
    x=nz(np.cross(u,n)); m=np.eye(4); m[:3,0]=x; m[:3,1]=np.cross(n,x); m[:3,2]=n; m[:3,3]=p; return m

def rodela_puno(sep=.055,up=(0,0,1)):
    """escudo de puno: el centro va en la mano, detras del umbo"""
    def f(per,t):
        n=nz(per.nl); return look_up(per.palma('l')[0]+n*sep,n,per.Rb['spine_03']@np.asarray(up,float))
    return f
