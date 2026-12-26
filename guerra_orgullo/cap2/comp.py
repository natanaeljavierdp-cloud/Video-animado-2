"""Composicion del capitulo 2 sobre el motor de luz del capitulo 1: focos, atardecer en la playa, vapor, confeti, logo"""
import sys,os,importlib.util; D_=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(D_)
_s=importlib.util.spec_from_file_location('comp1',D_+'/comp.py'); comp1=importlib.util.module_from_spec(_s); sys.modules['comp1']=comp1; _s.loader.exec_module(comp1); from comp1 import *
E3=lambda *a:np.array(a,F)
def hs(x,y): k=np.exp(-(x/3.6)**4-((y-2.0)/3.0)**4); return (.55-.115*(y-1.5)+.10*np.sin(x*.35+1)+.06*np.sin(x*.9+y*.6))*(1-k)+.42*k
SOL=(80.,5.2)   # azimut y altura del sol
def rmp(im,u,v):
    """remap de listas largas"""
    n=len(u); m=-n%1080; u=np.pad(u.astype(F),(0,m)).reshape(-1,1080); v=np.pad(v.astype(F),(0,m)).reshape(-1,1080); r=cv2.remap(im,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); return r.reshape(-1,*r.shape[2:])[:n]
class Comp(comp1.Comp):
    def __init__(s):
        super().__init__(); s.sol()
    def sol(s):
        """cielo de atardecer"""
        w,h=2048,700; el=np.linspace(60,-6,h)[:,None].astype(F); az=np.linspace(0,360,w,endpoint=False)[None].astype(F); s.pw,s.ph_=w,h
        ks=[-6,0,4,10,20,36,60]; C=np.array([(1.05,.46,.16),(1.05,.50,.17),(1.0,.44,.20),(.72,.30,.27),(.36,.22,.36),(.13,.14,.34),(.045,.07,.24)]); im=np.stack([np.interp(-el[:,0],[-k for k in ks][::-1],C[::-1,i]) for i in range(3)],-1)[:,None]*np.ones((1,w,1))
        da=(az-SOL[0]+180)%360-180; an=np.hypot(da*np.cos(np.radians(el)),el-SOL[1]); im=im*(.55+.60*np.exp(-(np.abs(da)/70)**2))[...,None]
        yy=np.clip(el,-6,60); d=1/np.tan(np.radians(yy+8)); u=(d*np.cos(np.radians(az))*170)%1024; v=(d*np.sin(np.radians(az))*170)%1024; c1=cv2.remap(s.ns,u.astype(F),v.astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); c2=cv2.remap(s.ns2,((u*2.1)%1024).astype(F),((v*2.1)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); q=c1*.68+c2*.32; cov=np.clip((q-.50)/.30,0,1)*np.clip((el-1)/5,0,1); cov=cov*cov*(3-2*cov); th=np.clip((q-.62)/.38,0,1)
        cc=(E3(1.25,.55,.30)*(1-th[...,None])+E3(.46,.20,.34)*th[...,None])*(.55+.75*np.exp(-an/34))[...,None]; im=im*(1-.80*cov[...,None])+.80*cov[...,None]*cc
        im+=np.exp(-an/5)[...,None]*E3(1.1,.66,.26)*.8+np.exp(-an/20)[...,None]*E3(.55,.26,.08)*.6; im+=np.clip((1.5-an)/.25,0,1)[...,None]*E3(2.2,1.7,1.0); s.PS=(im*.80).astype(F)
    def frame(s,fn,t,meta=None,fr=0):
        tr=t; st=estado(t); hielo=G.TFZ<=t<G.TP
        if st['w']=='negro': return (np.clip(rotulos.dibuja(np.zeros((H_,W_,3),F),tr,st),0,1)*255+.5).astype(np.uint8)
        if hielo: t=G.TFZ
        f=OpenEXR.File(fn+'.exr'); im=f.parts[0].channels['ViewLayer.Combined'].pixels.astype(F); Z=f.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(F); me=json.load(open(fn+'.json'))
        M=np.array(me['cam']); s.C=M[:3,3]; s.R=M[:3,:3]; s.tf=tan(radians(me['fov'])/2); A=im[...,3]; rgb=im[...,:3]; s.Z=Z; bg=1-A
        R=s.R.astype(F); tf=F(s.tf); rx,ry=s.rx*tf,s.ry*tf; dx,dy,dz=[(R[i,0]*rx+R[i,1]*ry-R[i,2]) for i in range(3)]; ln=np.sqrt(dx*dx+dy*dy+dz*dz); Zc=np.minimum(Z,3000); X,Y,Q=s.C[0]+dx*Zc,s.C[1]+dy*Zc,s.C[2]+dz*Zc
        pl=st['w']=='playa'; fl=0 if hielo else st['fl']; em=np.zeros((H_,W_,3),F); need=bg.max()>0; sky=np.zeros((1,1,3),F)
        if need:
            azd=np.degrees(np.arctan2(dy,dx)); el=np.degrees(np.arcsin(dz/ln))
            if pl: sky=s.cielo(azd,el)
            else:
                u=((azd+t*.25)%360/360*s.sw).astype(F); v=np.clip((90-el)/102*s.sh,0,s.sh-1).astype(F); sky=cv2.remap(s.SK,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
                if fl>0:
                    fa=[a for a in G.REL if 0<=t-a[0]<.6]; a0=fa[0][1] if fa else 0; a0=a0 if a0 is not None else degrees(atan2(-R[1,2],-R[0,2])); d=np.abs((azd-a0+180)%360-180); g=np.exp(-(d/26)**2)+.18; cl=cv2.remap(s.SC,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); sky=sky+(cl*g*fl)[...,None]*E3(.55,.62,1.)+(g*fl*.04)[...,None]*E3(.5,.6,1.)
                    if fa: sky=sky+s.bolt(a0,fa[0],t,t-fa[0][0])
                tt=(-13.-s.C[2])/np.where(dz<-1e-3,dz,-1e-3); k=(dz<-1e-3); xx,yy=s.C[0]+dx*tt,s.C[1]+dy*tt; c1=cv2.remap(s.ns,((xx*3.2+t*9)%1024).astype(F),((yy*3.2)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); c2=cv2.remap(s.ns2,((xx*4.1-t*12)%1024).astype(F),((yy*4.1+300)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
                q=c1*.65+c2*.35; dd=np.hypot(xx,yy); far=np.exp(-tt/700); cc=E3(.018,.028,.075)+(q**1.7)[...,None]*E3(.17,.20,.36)+(np.exp(-(dd/75)**2)*q)[...,None]*E3(.75,.42,.16)+fl*q[...,None]*.3; cc=cc*far[...,None]+E3(.045,.055,.14)*(1-far[...,None]); kk=np.clip(-dz/ln*30,0,1)*k; sky=sky*(1-kk[...,None])+cc*kk[...,None]
        rgb=s.luzplaya(rgb,X,Y,Q,Zc,t,me,dx,dy,dz,ln) if pl else s.luz2(rgb,X,Y,Q,Zc,t,st,me,fl,em); out=rgb+bg[...,None]*sky if need else rgb
        if st['dof']:
            d0=9.4; coc=np.clip((Zc-d0-3.6)/22,0,1)*A+bg; m=(Zc>d0+2.6).astype(F); a=cv2.resize(out*m[...,None],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); b=cv2.resize(m,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); a=cv2.GaussianBlur(a,(0,0),4.5); b=cv2.GaussianBlur(b,(0,0),4.5)
            bl=cv2.resize(a/(b[...,None]+1e-3),(W_,H_)); k=(np.clip(coc*2.1,0,1)*np.clip((Zc-d0-3.2)/1.2,0,1))[...,None]*st['dof']; k[bg>.5]=np.minimum(k[bg>.5],.55); out=out*(1-k)+bl*k
        if pl: s.vapor(em,me,t)
        else: s.fx2(out,em,t,st,me)
        fm=getattr(s,'fm',None)
        if fm is not None: em*=(1-.8*fm)
        out+=em; src=s.rayo2(st,t,pl); small=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); hi=np.clip(small-(.80 if not pl else 1.15),0,1.2)
        if src:
            (x,y),g=src; x,y=x/4,y/4; r=hi.copy()
            for k in range(6): z=1+.035*1.75**k; Mx=np.array([[z,0,x*(1-z)],[0,z,y*(1-z)]],F); r=(r+cv2.warpAffine(r,Mx,(270,480),borderMode=cv2.BORDER_REPLICATE)*.92)/1.92
            r=cv2.resize(r,(W_,H_))*g; out+=r if fm is None else r*(1-(.85 if not pl else .97)*fm)
        b=cv2.GaussianBlur(hi,(0,0),2.2)*.40+cv2.GaussianBlur(hi,(0,0),7)*.30+cv2.GaussianBlur(hi,(0,0),22)*.30; out+=cv2.resize(b,(W_,H_),interpolation=cv2.INTER_LINEAR)*E3(1.05,.95,.85)*(1 if fm is None else 1-(.6 if not pl else .97)*fm)
        if ('whip' in st or st['mb']) and not hielo: out=s.mblur(out,t,st,X,Y,Q)
        ex=st['exp']*(1+.9*exp(-(tr-G.TFZ)*22) if hielo else 1)
        out=out*ex; g=out@E3(.25,.65,.10); out=g[...,None]+(out-g[...,None])*(1.10 if not hielo else .62); out=np.clip(out,0,None); out=out*(.80+.20*np.clip(out/.35,0,1)); th=.66; out=np.where(out>th,th+(1-th)*(1-np.exp(-(out-th)/(1-th))),out); out*=s.vig
        o=np.where(out<=.0031308,out*12.92,1.055*np.maximum(out,1e-6)**(1/2.4)-.055); o=o+(o-cv2.GaussianBlur(o,(0,0),1.1))*.18; o+=s.gr[fr%4][...,None]*(1.1-.6*o)
        if st['lab']: st['labp']=[(tuple(float(v) for v in s.pj(p)),l) for p,l in st['lab']]
        return (np.clip(rotulos.dibuja(np.clip(o,0,1).astype(F),tr,st),0,1)*255+.5).astype(np.uint8)
    def cielo(s,az,el):
        u=(az%360/360*s.pw).astype(F); v=np.clip((60-el)/66*s.ph_,0,s.ph_-1).astype(F); return cv2.remap(s.PS,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    def luzplaya(s,rgb,X,Y,Q,Z,t,me,dx,dy,dz,ln):
        h=hs(X,Y); a=radians(SOL[0]); sea=(Q>h+.012)&(Q<.40)&(Y>5.6)&~((Y>25)&(X>4)&(Q>.30)); fg=((Q>4.6)&(Y>4.2)&(Y<5.9)&(X>-2.2)&(X<1.6))[...,None]; s.fm=fg.astype(F); o=rgb*np.where(fg,E3(.96,1.02,1.02)*np.where((rgb[...,2:]>rgb[...,:1]*1.5),E3(.12,1.0,1.05),E3(1,1,1)),E3(1.10,.94,.80))
        # sombras suaves de contacto
        m=(np.abs(Q-h)<.10)&(Y<9)
        if m.any():
            xs,ys=X[m],Y[m]; sh=np.zeros_like(xs)
            for b in me['blobs']+[[-2.0,5.0,0,.4]]: ex,ey=xs-b[0],ys-b[1]; u=-(ex*F(cos(a))+ey*F(sin(a))); v=ex*F(sin(a))-ey*F(cos(a)); q=(v/(b[3]*1.1))**2+np.where(u>0,(u/(b[3]*4.2))**2,(u/(b[3]*1.1))**2); sh=np.maximum(sh,.60*np.exp(-q*1.2))
            o[m]*=(1-sh)[:,None]
        # humedad de la orilla
        wet=(np.clip((Y-4.6-.35*np.sin(X*.7+t*.8))/1.0,0,1)*(np.abs(Q-h)<.05))[...,None]; o=o*(1-.45*wet)+wet*E3(.42,.22,.12)*.35
        if sea.any():
            r=np.clip(-dz/ln,0.002,1)[sea]; X_,Y_,Z_=X[sea],Y[sea],Z[sea]; n1=rmp(s.nz2,(X_*58+t*26)%1024,(Y_*74-t*34)%1024); n2=rmp(s.nz,(X_*17-t*12)%1024,(Y_*40)%1024)
            fre=.10+.90*(1-r)**4; azs=np.degrees(np.arctan2(dy,dx))[sea]; ela=np.degrees(np.arcsin(r)); q=(n1*.6+n2*.4-.5); refl=rmp(s.PS,(azs+q*10)%360/360*s.pw,np.clip((60-(ela*.9+3+np.abs(q)*22))/66*s.ph_,0,s.ph_-1)); refl=np.minimum(refl,1.3)
            dep=np.clip((Q-h)[sea]/1.6,0,1); base=(E3(.10,.46,.46)*(1-dep[:,None])+E3(.015,.10,.20)*dep[:,None])*(.75+.5*q[:,None]); c=base*(1-fre[:,None])+refl*fre[:,None]*.92
            da=np.abs((azs-SOL[0]+180)%360-180); gl=np.clip(q*2.6-.55+.55*np.exp(-(da/7)**2),0,1)*np.exp(-(da/13)**2); c+=gl[:,None]*E3(1.7,1.0,.42)
            sw=Y_-6.2-.5*np.sin(X_*.6+t*.7); fo=np.clip(1-np.abs(sw)/.42,0,1)*np.clip(n1*2.0-.35,0,1)+.8*np.clip(1-np.abs(((Y_+.6*np.sin(X_*.35)+t*.75)%4.2)-2.1)/.16,0,1)*np.clip(n2*3-1.5,0,1)*np.exp(-Z_/26); c=c*(1-.85*np.clip(fo,0,1)[:,None])+np.clip(fo,0,1)[:,None]*E3(1.0,.84,.74)*.92
            hz=np.exp(-Z_/260)[:,None]; o[sea]=c*hz+refl*(1-hz)
        f=(1-np.exp(-np.maximum(Z-14,0)/120))[...,None]*(~sea)[...,None]*np.where(fg,F(.04),F(1)); return o*(1-f)+f*E3(.80,.40,.24)
    def luz2(s,rgb,X,Y,Q,Z,t,st,me,fl,em):
        r=np.hypot(X,Y); a=np.degrees(np.arctan2(Y,X))%360; dim=F(st['dim']); E=F(st['E']); T_=F(st['tor']); k=np.rint(a/22.5).astype(np.int32)%16; da=np.radians((a-k*22.5+180)%360-180); k2=np.floor(a/22.5); db=np.radians(a-(k2*22.5+11.25))
        li=np.array([st['lit'][c] for c in G.NAMES],F); ac=np.array([st['act'][c] for c in G.NAMES],F); lit=li[k]; w2=(a/22.5-k2).astype(F); w2=w2*w2*(3-2*w2); k2=k2.astype(np.int32); lit2=li[k2%16]*(1-w2)+li[(k2+1)%16]*w2; act=ac[k2%16]*(1-w2)+ac[(k2+1)%16]*w2; fk=F(1+.10*sin(t*17)+.07*sin(t*29+1)); RT=F(G.RC-.6); RC=F(G.RC); RS=F(G.RS)
        tor=ne.evaluate("4.2*T_*fk/((r*r+RT*RT-2*r*RT*cos(db))+(Q-3.2)**2+2.6)"); col=ne.evaluate("(.25+.75*dim)*lit*(exp(-(r*r+RC*RC-2*r*RC*cos(da))/5.5)*(.95*exp(-((Q-1)/7.5)**2)+.42)+lit2*.26*exp(-(r*r+RC*RC-2*r*RC*cos(da))/40))"); stg=ne.evaluate("act*exp(-(r*r+RS*RS-2*r*RS*cos(da))/26)"); cen=np.exp(-(r/13)**2)*F(.42)
        cw=r>25.7; gi=F(.30 if st['giro'] else 0); amb=np.where(cw,F(.30),F(.40))*dim; sweep=ne.evaluate("(.5+.5*sin(a*.05236+t*1.9))**4+.8*(.5+.5*sin(a*.03491-t*1.3+1))**6"); crowd=np.where(cw,(F(.10)+gi+F(.62)*E*sweep.astype(F)+F(.22)*E)*(.75+.25*dim),0); L=np.empty(rgb.shape,F); fx_=F(fl*.55)
        for i,(ka,kt,kc,ks,ke,kw,kf) in enumerate(((.30,1.45,.62,.80,.50,.95,.62),(.40,.80,.52,.76,.60,.62,.72),(.88,.30,.38,.73,.95,.60,1.0))): ka,kt,kc,ks,ke,kw,kf=[F(q) for q in (ka,kt,kc,ks,ke,kw,kf)]; L[...,i]=ne.evaluate("(ka*amb+kt*tor*(.35+.65*dim)+kc*col+ks*stg+ke*cen*dim+kw*crowd+kf*fx_)")
        tp=((Y>F(40))&(Q>F(18))).astype(F)*F(.55)*dim; L+=tp[...,None]*E3(1.,.70,.38); s.fm=None
        for p,R_,cc,kk in st['spot']:
            d2=(X-F(p[0]))**2+(Y-F(p[1]))**2+(Q-F(p[2]))**2; g=np.exp(-(d2/F(R_*R_*1.25))**2)[...,None]; L=L*(1-g*.92)+g*E3(*cc)*F(kk)
        if 'c' in st:
            fd=r*np.cos(da); fs=r*np.sin(da); m=(np.abs(fd-F(20.15))<.42)&(np.abs(fs)<1.92)&(Q>1.9)&(Q<F(4.92))&(act>.5); s.fm=cv2.GaussianBlur(m.astype(F),(0,0),1.2)[...,None]; L=L*(1-s.fm)+s.fm*E3(1,.99,1)
        near=[b for b in me['blobs'] if (b[0]-s.C[0])**2+(b[1]-s.C[1])**2<30**2]
        for z0 in sorted(set(round(b[2],1) for b in near)):
            m=np.abs(Q-F(z0))<.10
            if m.any():
                xs,ys=X[m],Y[m]; sh=np.zeros_like(xs)
                for b in near[:60]:
                    if abs(b[2]-z0)<.11: q=((xs-b[0])**2+(ys-b[1])**2)/(b[3]*1.35)**2; sh=np.maximum(sh,.72*np.exp(-q*1.3))
                L[m]*=(1-sh)[:,None]
        ki=F(min(1,.42+.62*float(dim)))
        for c,(p,rz,adv) in st['isl'].items(): d2=(X-F(p[0]))**2+(Y-F(p[1]))**2+((Q-F(p[2]+2.5))*.8)**2; g=np.exp(-d2/19)*ki; L=np.maximum(L,(g[...,None]*E3(1.02,.95,.92)))
        if st['cor']: p=st['cor'][0]; R_=st['cor'][1]*1.6; m=((X-F(p[0]))**2+(Y-F(p[1]))**2+(Q-F(p[2]+.6*st['cor'][1]))**2)<R_*R_; L[m]=E3(1.30,1.12,.86)
        if isinstance(st['mar'],tuple): p=st['mar'][0]; m=((X-F(p[0]))**2+(Y-F(p[1]))**2+(Q-F(p[2]))**2)<2.0**2; L[m]=E3(1.2,1.08,.95)
        if 'bur' in st: q=X*F(G.UN[0])+Y*F(G.UN[1]); e=np.abs(X*F(G.UX[0])+Y*F(G.UX[1])); m=(q>3.6)&(q<12)&(e<5.6)&(Q>.8); L[m]=np.maximum(L[m],E3(.98,.98,1.0))
        for c in ('do','pr'):
            o=st['gate'][c]
            if o>0:
                g=radians(G.GA[c]); ux,uy=F(cos(g)),F(sin(g)); d=X*ux+Y*uy; e=-X*uy+Y*ux; q=o*np.exp(-((25.6-d)**2/90+e*e/14+(Q-4)**2/60)); L+=q[...,None]*E3(.42,.30,.14); m=(d>26.02)&(d<26.4)&(np.abs(e)<3.4)&(Q<11.3)
                if m.any(): rgb=np.where(m[...,None],rgb*.12,rgb); em[m]+=E3(1.30,.92,.42)*o*((1-.72*np.clip(np.hypot(e[m]/3.3,(Q[m]-6)/7.5),0,1))*(.72+.5*s.nz2[(Q[m]*9+t*30).astype(int)%1024,(e[m]*42).astype(int)%1024]))[:,None]
        if 'primo' in st:   # reflejo azul del telefono
            d2=X**2+(Y+F(.55))**2+(Q-F(1.10))**2; L+=(np.exp(-d2/.16)*F(1.6))[...,None]*E3(.45,.75,1.2)
        rgb=rgb*L; f=(1-np.exp(-np.maximum(Z-16,0)/150))[...,None]; rgb=rgb*(1-f)+f*E3(.022,.042,.125)*(.5+.5*dim); m=Q<F(-4)
        if m.any(): k=np.clip((-4-Q[m])/9,0,1); k=(k*k*(3-2*k))[:,None]; rgb[m]=rgb[m]*(1-k)+k*E3(.09,.11,.22)
        return rgb
    def rayo2(s,st,t,pl):
        if pl: x,y,z=s.pj(s.C+np.array([cos(radians(SOL[0])),sin(radians(SOL[0])),tan(radians(SOL[1]))])*900); return ((float(x),float(y)),.16) if z>0 else None
        if st['cor']: x,y,z=s.pj(st['cor'][0]); return ((float(x),float(y)),1.0)
        for c in ('do','pr'):
            if st['gate'][c]>0:
                a=radians(G.GA[c]); x,y,z=s.pj([26*cos(a),26*sin(a),6])
                if z>0: return (float(x),float(y)),.55
        if 'c' in st: x,y,z=s.pj(G.loc('do',(0,2.6,9))); return (float(x),float(y)),.30
        if st['haz']: x,y,z=s.pj(st['haz'][0][0]); return ((float(x),float(y)),.35) if z>0 else None
    def vapor(s,add,me,t):
        for i,p in enumerate(me['foods']):
            x,y,z=s.pj(p[:3])
            if z<1 or z>22: continue
            g=p[3]=='x'; h=(1.9 if g else 1.15)/z/s.tf*H_/2; s.spr(add,s.ST[int(t*14+i*9)%48],x,y+h*.05,h*.72,h,z-.4,.42 if g else .40,1.,.6)
    def fx2(s,out,add,t,st,me):
        dim=.45+.55*st['dim']; fw=-s.R[:,2]; L=[]; T_=st['tor']
        for i,c in enumerate(G.NAMES):
            a=radians(ang(c)+11.25); r=G.RC-.6
            if c in('do','pr'): a=radians(ang(c)+11.25+13.2); r=G.RC+1.8
            L.append((r*cos(a),r*sin(a),2.95,1.5,i))
        for i in range(16): a=radians(i*22.5+3.75); L.append((46.0*cos(a),46.0*sin(a),25.0,3.4,i+7))
        for x_,y_,z_,sz,i in L:
            v=np.array([x_,y_,z_])-s.C; k=np.clip(T_*1.6-.5*((i*7)%5)/5,0,1)       # se apagan una tras otra
            if v@fw<.6 or k<=.02: continue
            x,y,z=s.pj([x_,y_,z_]); h=sz/z/s.tf*H_/2*(.45+.55*k)
            if h<3: continue
            s.spr(add,s.FI[int(t*24+i*11)%32],x,y+h*.05,h*.66,h,z,k*(.6+.4*dim),1.,.5); s.spr(add,s.GL[...,None]*E3(1.,.46,.14),x,y-h*.35,h*3.4,h*3.4,z,.16*dim*k,occ=1.5)
        for a,b,r,k,cc in st['haz']: s.haz(add,np.array(a,float),np.array(b,float),r,k,cc,t)
        if 'c' in st and st['act']['do']>.5:
            c='do'; s.haz(add,G.loc(c,(0,1.6,17)),G.loc(c,(0,.3,0)),3.3,.16,(1.,.86,.62),t); s.haz(add,G.loc(c,(-5.5,3.6,16)),G.loc(c,(.4,.6,0)),1.3,.13,hexl(COLP[c][0]),t); s.haz(add,G.loc(c,(5.5,3.6,16)),G.loc(c,(-.4,.6,0)),1.3,.13,hexl(COLP[c][1]),t); s.oro_col(add,t,st)
        if st['cor']: p=np.array(st['cor'][0]); w=st['cor'][1]; s.haz(add,p+[0,0,26],p-[0,0,2],1.7*w,.20,(1.,.80,.42),t); x,y,z=s.pj(p+[0,0,.6*w]); r=w/z/s.tf*H_/2; s.spr(add,s.GL[...,None]*E3(1,.72,.3),x,y,r*5.5,r*5.5,1e8,.22)
        for c in st['isl']:
            if st.get('fuera'): continue
            p=st['isl'][c][0]
            for q,cc in ((-6,COLP[c][0]),(6,COLP[c][1])): h=np.array([-p[1],p[0],0]); h=h/(np.linalg.norm(h)+1e-6) if st['isl'][c][2]<.5 else G.UX; s.haz(add,p+h*q+[0,0,14],p,1.7,.10*min(1,.3+st['dim']),hexl(cc),t)
        if 'primo' in st: x,y,z=s.pj((0,-.54,1.10)); r=.55/z/s.tf*H_/2; s.spr(add,s.GL[...,None]*E3(.35,.62,1.),x,y,r*2.6,r*2.6,1e8,.34)
        if 'unico' in st['obj']:
            p=st['obj']['unico'][:3,3]; d=t-G.T1V; x,y,z=s.pj(p); r=1.7/z/s.tf*H_/2; s.spr(add,s.GL[...,None]*E3(1,.75,.35),x,y,r*(5+3*d),r*(5+3*d),1e8,.30+.8*exp(-d*7))
        s.vapor(add,me,t)
        e=s.emb; q=np.empty((len(e),3)); wide=np.linalg.norm(s.C[:2])>26; sp=44 if wide else 15; cx=(0,0) if wide else (s.C+fw*8)[:2]; k=.35+.65*T_
        q[:,0]=((e[:,0]*sp*2+t*(e[:,3]-.5)*1.2-cx[0])%(2*sp))-sp+cx[0]; q[:,1]=((e[:,1]*sp*2+t*(e[:,4]-.5)*1.2-cx[1])%(2*sp))-sp+cx[1]; q[:,2]=(e[:,2]*16+t*(.35+.9*e[:,5]))%16*(1.8 if wide else 1)+.2
        x,y,z=s.pj(q); ok=(z>1.2)&(x>0)&(x<W_)&(y>0)&(y<H_); lay=np.zeros((H_//2,W_//2),F)
        for x_,y_,z_,e_ in zip(x[ok],y[ok],z[ok],e[ok]):
            if s.Z[int(y_),int(x_)]<z_: continue
            r=max(.022/z_/s.tf*H_/4*(1 if not wide else 2.2),.7); cv2.circle(lay,(int(x_*4),int(y_*4)),int(r*8),float(k*(.35+.65*abs(sin(t*3+e_[0]*40)))),-1,cv2.LINE_AA,3)
        lay+=cv2.GaussianBlur(lay,(0,0),2.5)*1.3; add+=cv2.resize(lay,(W_,H_))[...,None]*E3(1.2,.66,.20)
        d=t-G.LANDD
        if 0<=d<.55:
            c='do'; p=G.loc(c,(0,2.5,3.6)); x,y,z=s.pj(p); r=3.2/z/s.tf*H_/2*(1+d*2.2); s.spr(add,s.GL[...,None]*E3(1,.78,.42),x,y,r*2.4,r*2.,1e8,.75*exp(-d*8))
        for c,a,b,cen,R_ in ((x+(10,))[:5] for x in G.CONF):
            if a<=t<b: s.conf2(out,None if c=='oro' else c,t-a,t,cen,R_)
    def oro_col(s,add,t,st):
        """fuego dorado que sube por la columna del ganador"""
        d=t-G.LANDD
        if d<0: return
        for i in range(9):
            for sg in (-1,1):
                z_=.8+i*1.35; k=float(np.clip((d*16-z_)/2.5,0,1))
                if k<=0: continue
                x,y,z=s.pj(G.loc('do',(sg*(1.05+.10*sin(i*2.1+t*4)),4.6-.9,z_))); h=2.5/z/s.tf*H_/2*(.75+.25*sin(t*9+i*2)); s.spr(add,s.FI[int(t*24+i*7+sg*5)%32],x,y+h*.4,h*.50,h,z,.55*k,1.,.8)
        x,y,z=s.pj(G.loc('do',(0,4.6,6))); r=5/z/s.tf*H_/2; s.spr(add,s.GL[...,None]*E3(1,.62,.2),x,y,r*2.2,r*3.6,z+1.,.22*min(1,d*3),occ=2.)
    def conf2(s,out,c,d,t,cen,R_):
        cf=s.cf; cols=[hexl(h) for h in (('#1c4fb0','#e0182c','#ffffff','#ffffff') if c=='do' else (COLP[c]+(('#1c40c0','#ffffff') if c=='ve' else ('#ffffff','#ffcf40'))) if c else ('#ffcf40','#ffe9a0','#ffffff','#e8a020'))]; a=cf[:,0]*2*pi; big=cen is None; R=24. if big else R_
        q=np.sqrt(cf[:,1])*R; P=np.stack([q*np.cos(a),q*np.sin(a),0*a],-1)+(0 if big else np.asarray(cen)*[1,1,0]); top=(10+cf[:,2]*22) if big else (4.5+cf[:,2]*13); rise=1-np.exp(-d*(3+3*cf[:,3])); z=top*rise-np.maximum(d-.35,0)*(1.5+1.6*cf[:,4]); z=np.where(z<.1,(z%12),z) if d>1.5 else z; P[:,2]=z; P[:,0]+=.5*np.sin(d*3+cf[:,5]*9); P[:,1]+=.5*np.cos(d*2.6+cf[:,6]*9)
        x,y,zz=s.pj(P); sz=.17 if big else .085
        for i in np.where((z>.1)&(zz>2.2)&(x>-20)&(x<W_+20)&(y>0)&(y<H_-1))[0]:
            if s.Z[int(y[i]),int(min(max(x[i],0),W_-1))]<zz[i]: continue
            r=sz/zz[i]/s.tf*H_/2; b_=d*(4+6*cf[i,3])+cf[i,5]*7; b=cos(d*(7+5*cf[i,4])+cf[i,6]*9); e1=np.array([cos(b_),sin(b_)])*r; e2=np.array([-sin(b_),cos(b_)])*r*.6*b; p=np.array([x[i],y[i]]); co=cols[i%4]*(.55+.5*abs(b)); cv2.fillConvexPoly(out,np.round(np.array([p+e1+e2,p+e1-e2,p-e1-e2,p-e1+e2])*8).astype(np.int32),[float(v) for v in co],cv2.LINE_AA,3)
    def mblur(s,out,t,st,X,Y,Q):
        c0=estado(max(t-.5/24,0))
        if np.linalg.norm(np.asarray(c0['cam'][1],float)-np.asarray(st['cam'][1],float))>9 and 'whip' not in st: return out     # corte de camara
        return super().mblur(out,t,st,X,Y,Q)
