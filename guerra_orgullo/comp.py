"""Composicion cinematografica por diferido: luz, cielo, niebla, fuego, rayos, brillo, desenfoque y rotulos"""
import numpy as np, cv2, json, os, sys, OpenEXR, numexpr as ne
from math import *
import guion as G; from guion import estado, ORD, SLOT, ang, sm
import rotulos
cv2.setNumThreads(1); ne.set_num_threads(1)
W_,H_=1080,1920; F=np.float32
def hexl(h): c=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]); return (c**2.2).astype(F)
COLP=dict(do=('#1c4fb0','#e0182c'),pr=('#2060ff','#f01818'),cl=('#1850c0','#e82c20'),pe=('#e81428','#ffffff'),co=('#ffd000','#1c50c8'),ve=('#ffd000','#d81830'),ar=('#78b4f0','#ffe08a'),uy=('#2c60d8','#ffe08a'),mx=('#109050','#e01830'),gt=('#5ab0f0','#ffffff'),sv=('#1c60d8','#ffffff'),hn=('#20b0d8','#ffffff'),cr=('#1c30c0','#e83020'),ni=('#2070d8','#ffffff'),cu=('#1c40c0','#e02020'),pa=('#e02020','#1c40c0'))
def fbm(n,b,seed,o=6,beta=1.):
    """ruido que se repite sin costura"""
    rg=np.random.RandomState(seed); f=np.fft.rfft2(rg.normal(size=(n,n))); k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.rfftfreq(n)[None]*n); k[0,0]=1; a=np.where(k<b,(k/b)**2,(b/k)**(1.45*beta)); a[0,0]=0; x=np.fft.irfft2(f*a,(n,n)); x-=x.min(); x/=x.max(); 
    r=np.argsort(np.argsort(x.ravel()))/x.size; return r.reshape(n,n).astype(F)
class Comp:
    def __init__(s):
        s.nz=fbm(1024,4,1); s.nz2=fbm(1024,14,2); s.ns=fbm(1024,3,5,beta=1.75); s.ns2=fbm(1024,9,6,beta=1.7); s.sky(); s.fire(); s.steam()
        y,x=np.mgrid[:H_,:W_].astype(F); s.rx=(x+.5-W_/2)/(H_/2); s.ry=-(y+.5-H_/2)/(H_/2); s.px=x; s.py=y
        r=np.hypot(s.rx/.5625,s.ry); s.vig=(1-.38*np.clip((r-.55)/.95,0,1)**2)[...,None].astype(F)
        rg=np.random.RandomState(3); s.gr=[cv2.GaussianBlur(rg.normal(0,1,(H_//1,W_//1)).astype(F),(0,0),.7)*.011 for _ in range(4)]
        s.emb=rg.uniform(0,1,(420,6)).astype(F); s.cf=rg.uniform(0,1,(620,8)).astype(F)
    def sky(s):
        w,h=4096,1200; el=np.linspace(90,-12,h)[:,None].astype(F); az=np.linspace(0,360,w,endpoint=False)[None].astype(F)
        k=np.clip(el/90,0,1)**.55; top=np.array([.0035,.008,.035]); hor=np.array([.030,.050,.150]); im=(hor*(1-k[...,None])+top*k[...,None])*np.ones((1,w,1)); 
        gl=np.exp(-np.clip(el,0,90)/7)[...,None]; im=im+gl*np.array([.045,.045,.085])
        # via lactea
        n=cv2.resize(np.tile(s.nz,(1,2)),(w,h)); n2=cv2.resize(np.tile(s.nz2,(1,3)),(w,h)); b=np.exp(-((el-48-22*np.sin(np.radians(az*1+40)))/13)**2)*(.35+.9*n)*(.4+.6*n2); im+=b[...,None]*np.array([.022,.028,.065])
        rg=np.random.RandomState(8); m=5200; X=rg.randint(0,w,m); Y=(np.degrees(np.arccos(1-2*rg.uniform(.0,.5,m)))/90*0+rg.uniform(0,1,m)**.8*h*.86).astype(int); I=rg.pareto(1.7,m)*.10+.05; st=np.zeros((h,w,3)); C=np.array([[1,.95,.85],[.8,.9,1],[1,1,1]])[rg.randint(0,3,m)]; st[np.clip(Y,0,h-1),X]=np.clip(I,0,2.2)[:,None]*C; st=cv2.GaussianBlur(st,(0,0),.75)*3.2; im+=st
        # nubes: capas con borde iluminado
        E=np.clip(1-np.abs(el-9)/15,0,1); yy=(np.clip(el,-12,90)); d=1/np.tan(np.radians(np.clip(el+9,5,89.9)))*(1+0*az); u=(d*np.cos(np.radians(az))*150)%1024; v=(d*np.sin(np.radians(az))*150)%1024
        c1=cv2.remap(s.ns,u.astype(F),v.astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); c2=cv2.remap(s.ns2,((u*1.7)%1024).astype(F),((v*1.7)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        q=c1*.7+c2*.3; cov=np.clip((q-.62+.30*np.exp(-np.clip(el-2,0,90)/11))/.24,0,1)*np.clip(1.25-el/62,0,1); cov=cov*cov*(3-2*cov); lit=np.clip((q-np.roll(q,14,0))*9+.45,0,1)
        cc=(np.array([.020,.030,.075])*(1-lit[...,None])+np.array([.11,.13,.24])*lit[...,None])+np.exp(-np.clip(el,0,90)/9)[...,None]*np.array([.075,.055,.065])*lit[...,None]
        im=im*(1-cov[...,None]*.92)+cc*cov[...,None]*.92; s.SK=(im*.62).astype(F); s.SC=(cov*(.35+.65*lit)).astype(F); s.sw,s.sh=w,h
    def fire(s,n=32):
        s.FI=[]; h,w=200,130; y,x=np.mgrid[:h,:w]; v=1-y/h; u=(x/w-.5)*2
        for i in range(n):
            a=i/n; q=np.zeros((h,w))
            for t_,sc,am in ((s.nz,.9,.75),(s.nz2,.8,.45)):
                X=((u*90*sc+200+18*np.sin(v*5+a*2*pi))%1024).astype(F); Y=((-v*230*sc-a*1024)%1024).astype(F); Y=((y*1.15*sc+a*1024)%1024).astype(F); q+=am*(cv2.remap(t_,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)-.5)
            uu=u+.28*q*v*1.6; wd=.60*np.sin(np.clip(v*.86+.14,0,1)*pi)**.8*(1-v*.55); c=np.clip(1-np.abs(uu)/(wd+1e-3),0,1); f=np.clip(c*1.7-v*.95+q*1.35*np.clip(v*2,0,1)+.12,0,1.3)*np.clip(v*14,0,1)*np.clip((1-v)*5,0,1)
            im=np.stack([np.clip(f*2.3,0,2.4),np.clip(f-.22,0,2)**1.35*1.75,np.clip(f-.72,0,2)**1.6*1.6],-1); s.FI.append(cv2.GaussianBlur(im.astype(F),(0,0),1.3))
        g=np.exp(-(np.hypot(*np.mgrid[-64:64,-64:64])/64*2.3)**2); g=np.clip(g-g[0,64],0,1); s.GL=(g/g.max()).astype(F)
    def steam(s,n=48):
        s.ST=[]; h,w=260,150; y,x=np.mgrid[:h,:w]; v=1-y/h; u=(x/w-.5)*2
        for i in range(n):
            a=i/n; X=((x*1.0+300+20*np.sin(v*6-a*2*pi))%1024).astype(F); Y=((y*.8+a*1024)%1024).astype(F); q=cv2.remap(s.nz2,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); wd=.25+.5*v; f=np.exp(-((u+.2*np.sin(v*5-a*2*pi)*v)/wd)**2*2)*np.clip((q-.42)*2.2,0,1)*np.sin(np.clip(v,0,1)*pi)**.8; s.ST.append(cv2.GaussianBlur(f.astype(F),(0,0),3))
    # ---- utilidades de proyeccion
    def pj(s,P):
        q=(np.asarray(P,float)-s.C)@s.R; z=-q[...,2]; zz=np.where(z>.05,z,.05); return W_/2+q[...,0]/zz/s.tf*H_/2,H_/2-q[...,1]/zz/s.tf*H_/2,z
    def spr(s,dst,im,x,y,sx,sy,z,k=1.,anc=.5,occ=.3):
        """suma un sprite con prueba de profundidad; anc = ancla vertical (1 = base)"""
        w,h=int(max(sx,2)),int(max(sy,2)); x0,y0=int(round(x-w/2)),int(round(y-h*anc))
        if x0>=W_ or y0>=H_ or x0+w<=0 or y0+h<=0 or z<.1 or w>3000: return
        a,b,c,d=max(x0,0),max(y0,0),min(x0+w,W_),min(y0+h,H_); q=cv2.resize(im,(w,h),interpolation=cv2.INTER_LINEAR)[b-y0:d-y0,a-x0:c-x0]; m=np.clip((s.Z[b:d,a:c]-z)/occ+1,0,1)
        if q.ndim==2: q=q[...,None]
        dst[b:d,a:c]+=q*m[...,None]*k
    def frame(s,fn,t,meta=None,fr=0):
        f=OpenEXR.File(fn+'.exr'); im=f.parts[0].channels['ViewLayer.Combined'].pixels.astype(F); Z=f.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(F); me=json.load(open(fn+'.json')); st=estado(t)
        M=np.array(me['cam']); s.C=M[:3,3]; s.R=M[:3,:3]; s.tf=tan(radians(me['fov'])/2); A=im[...,3]; rgb=im[...,:3]; s.Z=Z; bg=1-A
        R=s.R.astype(F); tf=F(s.tf); rx,ry=s.rx*tf,s.ry*tf
        dx,dy,dz=[(R[i,0]*rx+R[i,1]*ry-R[i,2]) for i in range(3)]; ln=np.sqrt(dx*dx+dy*dy+dz*dz)
        Zc=np.minimum(Z,3000); X,Y,Q=s.C[0]+dx*Zc,s.C[1]+dy*Zc,s.C[2]+dz*Zc
        mp=st['w']=='map'; fl=st['fl']; em=np.zeros((H_,W_,3),F)
        # --- cielo
        need=bg.max()>0
        if need:
            az=(np.degrees(np.arctan2(dy,dx))+ (0 if not mp else -20)+t*.25)%360; el=np.degrees(np.arcsin(dz/ln)); u=(az/360*s.sw).astype(F); v=((90-el)/102*s.sh).astype(F); v=np.clip(v,0,s.sh-1)
            sky=cv2.remap(s.SK,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
            if fl>0:
                fa=[a for a in G.REL if 0<=t-a[0]<.6]; a0=fa[0][1] if fa else 0; a0=a0 if a0 is not None else degrees(atan2(-R[1,2],-R[0,2])); d=np.abs((np.degrees(np.arctan2(dy,dx))-a0+180)%360-180); g=np.exp(-(d/26)**2)*1.0+.18; cl=cv2.remap(s.SC,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); sky=sky+(cl*g*fl)[...,None]*np.array([.55,.62,1.0],F)+(g*fl*.04)[...,None]*np.array([.5,.6,1.],F)
                if fa: sky+=s.bolt(a0,fa[0],t,t-fa[0][0])
            if mp:
                k=np.clip((7-el)/9,0,1)[...,None]; k=k*k*(3-2*k); sky=sky*(1-k)+k*np.array([.016,.030,.095],F)
                ma=np.array([cos(radians(62))*cos(radians(11.5)),sin(radians(62))*cos(radians(11.5)),sin(radians(11.5))],F); cs=(dx*ma[0]+dy*ma[1]+dz*ma[2])/ln; an=np.degrees(np.arccos(np.clip(cs,-1,1))); sky=sky+(np.clip((1.75-an)/.12,0,1)*(.75+.3*cv2.remap(s.ns,((s.px*.9)%1024).astype(F),((s.py*.9)%1024).astype(F),cv2.INTER_LINEAR))*.9+np.exp(-an/3.2)*.30+np.exp(-an/14)*.10)[...,None]*np.array([.80,.90,1.15],F)
            # mar de nubes bajo el Olimpo
            zc=-13. if not mp else None
            if not mp:
                tt=(zc-s.C[2])/np.where(dz<-1e-3,dz,-1e-3); k=(dz<-1e-3); xx,yy=s.C[0]+dx*tt,s.C[1]+dy*tt; c1=cv2.remap(s.ns,((xx*3.2+t*9)%1024).astype(F),((yy*3.2)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); c2=cv2.remap(s.ns2,((xx*4.1-t*12)%1024).astype(F),((yy*4.1+300)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
                q=c1*.65+c2*.35; dd=np.hypot(xx,yy); far=np.exp(-tt/700); cc=np.array([.018,.028,.075],F)+(q**1.7)[...,None]*np.array([.17,.20,.36],F)+(np.exp(-(dd/75)**2)*q)[...,None]*np.array([.75,.42,.16],F)+fl*q[...,None]*.3; hz=np.array([.045,.055,.14],F); cc=cc*far[...,None]+hz*(1-far[...,None]); kk=np.clip(-dz/ln*30,0,1)*k; sky=sky*(1-kk[...,None])+cc*kk[...,None]
        else: sky=np.zeros((1,1,3),F)
        # --- luz
        if mp: rgb=s.luzmapa(rgb,X,Y,Q,Zc,t,st,me,fl,dx,dy,dz,ln,A)
        else: rgb=s.luz(rgb,X,Y,Q,Zc,t,st,me,fl,em)
        out=rgb+bg[...,None]*sky if need else rgb
        # --- desenfoque de profundidad
        if st['dof'] and not mp:
            d0=9.4; coc=np.clip((Zc-d0-3.6)/22,0,1)*A+bg; m=(Zc>d0+2.6).astype(F); sc=2; a=cv2.resize(out*m[...,None],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); b=cv2.resize(m,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
            for sg in (4.5,): a=cv2.GaussianBlur(a,(0,0),sg); b=cv2.GaussianBlur(b,(0,0),sg)
            bl=cv2.resize(a/(b[...,None]+1e-3),(W_,H_)); k=(np.clip(coc*2.1,0,1)*np.clip((Zc-d0-3.2)/1.2,0,1))[...,None]*st['dof']; k[bg>.5]=np.minimum(k[bg>.5],.55); out=out*(1-k)+bl*k
        add=em
        if not mp: s.fx(out,add,t,st,me,fr)
        else: s.fxmapa(add,t,st,me)
        s.fm=getattr(s,'fm',None) if not mp else None
        if s.fm is not None: add*=(1-.8*s.fm)
        out+=add
        # nubes que atraviesa la camara
        if st['cl']>0:
            c=st['cl']; g=0; w=0
            for i in range(3):
                ph=(t*.85+i/3)%1; z=1.6*(1-ph)+.25; X_=((s.rx*420*z+511+i*331)%1024).astype(F); Y_=((s.ry*420*z+(t*60 if mp else -t*60)+i*217)%1024).astype(F); wt=sin(pi*ph); g=g+wt*cv2.remap(s.ns if i%2 else s.ns2,X_,Y_,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); w+=wt
            g/=w; k=np.clip((g-.80+c*1.85)/.62,0,1)*min(c*3,1); k=(k*k*(3-2*k))[...,None]; lit=np.clip((g-.12)*1.15,0,1)[...,None]; up=np.clip(s.ry*.5+.5,0,1)[...,None]; cc=(np.array([.05,.075,.19],F)*(1-lit)+np.array([.44,.50,.80],F)*lit)*(.55+.5*up)+np.array([.75,.42,.15],F)*lit*(1-up)*(.15 if mp else .75); out=out*(1-k)+cc*k
        # --- rayos de luz desde el objeto protagonista
        src=s.rayo(st,t)
        small=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); hi=np.clip(small-.80,0,1.2); 
        if src:
            (x,y),g=src; x,y=x/4,y/4; r=hi.copy(); w=1.
            for k in range(6): z=1+.035*1.75**k; Mx=np.array([[z,0,x*(1-z)],[0,z,y*(1-z)]],F); r=(r+cv2.warpAffine(r,Mx,(270,480),borderMode=cv2.BORDER_REPLICATE)*.92)/1.92
            r=cv2.resize(r,(W_,H_))*g; out+=r if s.fm is None else r*(1-.85*s.fm)
        # --- resplandor
        b=cv2.GaussianBlur(hi,(0,0),2.2)*.40+cv2.GaussianBlur(hi,(0,0),7)*.30+cv2.GaussianBlur(hi,(0,0),22)*.30; out+=cv2.resize(b,(W_,H_),interpolation=cv2.INTER_LINEAR)*np.array([1.05,.95,.85],F)*(1 if s.fm is None else 1-.6*s.fm)
        # --- desenfoque de movimiento por reproyeccion de camara
        if 'whip' in st or (mp and t<2.8) or (not mp and t<9.9) or G.T5-.2<t<G.T5+1 or G.T6+1.3<t<G.T7: out=s.mblur(out,t,st,X,Y,Q)
        # --- acabado
        out=out*st['exp']; g=out@np.array([.25,.65,.10],F); out=g[...,None]+(out-g[...,None])*1.10; out=np.clip(out,0,None); out=out*(.80+.20*np.clip(out/.35,0,1)); th=.66; out=np.where(out>th,th+(1-th)*(1-np.exp(-(out-th)/(1-th))),out); out*=s.vig
        o=np.where(out<=.0031308,out*12.92,1.055*np.maximum(out,1e-6)**(1/2.4)-.055)
        o=o+(o-cv2.GaussianBlur(o,(0,0),1.1))*.18; o+=s.gr[fr%4][...,None]*(1.1-.6*o)
        o=rotulos.dibuja(np.clip(o,0,1).astype(F),t,st)
        if st['blk']>0: o=o*(1-st['blk'])
        return (np.clip(o,0,1)*255+.5).astype(np.uint8)
    def mblur(s,out,t,st,X,Y,Q):
        d=.5/24
        try: c0=estado(max(t-d,0))
        except Exception: return out
        if c0['w']!=st['w']: return out
        from geo_np import mirada
        m=mirada(*c0['cam']); tf=tan(radians(c0['cam'][2])/2); dx,dy,dz=X-m[0,3],Y-m[1,3],Q-m[2,3]; R=m[:3,:3].astype(F); q=[dx*R[0,i]+dy*R[1,i]+dz*R[2,i] for i in range(3)]; zz=np.maximum(-q[2],.05); x=W_/2+q[0]/zz/tf*H_/2-.5; y=H_/2-q[1]/zz/tf*H_/2-.5; vx,vy=np.clip(x-s.px,-260,260).astype(F),np.clip(y-s.py,-260,260).astype(F); mg=np.hypot(vx,vy).max()
        if mg<2: return out
        vx=cv2.blur(vx,(9,9)); vy=cv2.blur(vy,(9,9)); n=int(np.clip(mg/9,4,24)); a=out.copy(); src=out
        for i in range(1,n): k=i/(n-1)*1.0-.5; a+=cv2.remap(src,s.px+vx*k,s.py+vy*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        return a/n
    def luz(s,rgb,X,Y,Q,Z,t,st,me,fl,em):
        r=np.hypot(X,Y); a=np.degrees(np.arctan2(Y,X))%360; dim=F(st['dim']); E=F(st['E']); k=np.rint(a/22.5).astype(np.int32)%16; da=np.radians((a-k*22.5+180)%360-180); k2=np.floor(a/22.5); db=np.radians(a-(k2*22.5+11.25))
        lit=np.array([st['lit'][c] for c in G.NAMES],F)[k]; act=np.array([st['act'][c] for c in G.NAMES],F)[k]; w2=(a/22.5-k2).astype(F); w2=w2*w2*(3-2*w2); k2=k2.astype(np.int32); li=np.array([st['lit'][c] for c in G.NAMES],F); ac=np.array([st['act'][c] for c in G.NAMES],F); lit2=li[k2%16]*(1-w2)+li[(k2+1)%16]*w2; act=ac[k2%16]*(1-w2)+ac[(k2+1)%16]*w2; fk=F(1+.10*sin(t*17)+.07*sin(t*29+1)); RT=F(G.RC-.6); RC=F(G.RC); RS=F(G.RS)
        tor=ne.evaluate("4.2*fk/((r*r+RT*RT-2*r*RT*cos(db))+(Q-3.2)**2+2.6)"); 
        col=ne.evaluate("lit*(exp(-(r*r+RC*RC-2*r*RC*cos(da))/5.5)*(.95*exp(-((Q-1)/7.5)**2)+.42)+lit2*.26*exp(-(r*r+RC*RC-2*r*RC*cos(da))/40))")
        stg=ne.evaluate("act*exp(-(r*r+RS*RS-2*r*RS*cos(da))/26)"); cen=np.exp(-(r/13)**2)*F(.42)
        cw=r>25.7; amb=np.where(cw,F(.30),F(.40))*dim; sweep=ne.evaluate("(.5+.5*sin(a*.05236+t*1.9))**4+.8*(.5+.5*sin(a*.03491-t*1.3+1))**6"); crowd=np.where(cw,(F(.10)+F(.62)*E*sweep.astype(F)+F(.22)*E)*(.75+.25*dim),0)
        L=np.empty(rgb.shape,F); fx_=F(fl*.55)
        cwm=np.where(cw,F(.55),F(1))
        for i,(ka,kt,kc,ks,ke,kw,kf) in enumerate(((.30,1.45,.62,.80,.50,.95,.62),(.40,.80,.52,.76,.60,.62,.72),(.88,.30,.38,.73,.95,.60,1.0))):
            ka,kt,kc,ks,ke,kw,kf=[F(q) for q in (ka,kt,kc,ks,ke,kw,kf)]; d_=dim; L[...,i]=ne.evaluate("(ka*amb+kt*tor*(.35+.65*d_)+kc*col+ks*stg+ke*cen*d_+kw*crowd+kf*fx_)")
        if t<10.2: q=((Y>F(40))&(Q>F(18))).astype(F)*F(.62)+np.exp(-(r/30)**2)*F(.30); L+=q[...,None]*np.array([1.0,.70,.38],F)
        s.fm=None
        if 'c' in st and t<G.T5-.1:
            fd=r*np.cos(da); fs=r*np.sin(da); m=(np.abs(fd-F(20.15))<.42)&(np.abs(fs)<1.92)&(Q>1.9)&(Q<F(4.92))&(act>.5); s.fm=cv2.GaussianBlur(m.astype(F),(0,0),1.2)[...,None]; L=L*(1-s.fm)+s.fm*np.array([1.0,.99,1.0],F)
        # sombras de contacto
        zf=min([b[2] for b in me['blobs']],default=0)
        near=[b for b in me['blobs'] if (b[0]-s.C[0])**2+(b[1]-s.C[1])**2<30**2]
        if near and st['c' if 'c' in st else 'E'] is not None:
            m=np.abs(Q-near[0][2])<.09
            if m.any():
                xs,ys=X[m],Y[m]; sh=np.zeros_like(xs)
                for b in near[:40]: q=((xs-b[0])**2+(ys-b[1])**2)/(b[3]*1.35)**2; sh=np.maximum(sh,.72*np.exp(-q*1.3))
                L[m]*=(1-sh)[:,None]
        for c,(p,rz,adv) in st['isl'].items():
            d2=(X-F(p[0]))**2+(Y-F(p[1]))**2+((Q-F(p[2]+2.5))*.8)**2; g=np.exp(-d2/19)*F(1.0); L=np.maximum(L,(g[...,None]*np.array([.98,.92,.90],F)))
        if st.get('ring',0)>0: m=(Q>F(22))&(r<24); L[m]=np.maximum(L[m],np.array([1.08,1.06,1.08],F)*(.45+.55*st['ring']))
        if st['cor']:
            p=st['cor'][0]; R_=st['cor'][1]*1.6; m=((X-F(p[0]))**2+(Y-F(p[1]))**2+(Q-F(p[2]+.6*st['cor'][1]))**2)<R_*R_; L[m]=np.array([1.30,1.12,.86],F)
        if st['mar']: p=st['mar'][0]; m=((X-F(p[0]))**2+(Y-F(p[1]))**2+(Q-F(p[2]))**2)<1.75**2; L[m]=np.array([1.25,1.15,1.0],F)
        # luz de los portones
        for c in ('do','pr'):
            o=st['gate'][c]
            if o>0:
                g=radians(G.GA[c]); ux,uy=F(cos(g)),F(sin(g)); d=X*ux+Y*uy; e=-X*uy+Y*ux; q=o*np.exp(-((25.6-d)**2/90+e*e/14+(Q-4)**2/60)); L+=q[...,None]*np.array([.42,.30,.14],F); m=(d>26.02)&(d<26.4)&(np.abs(e)<3.4)&(Q<11.3); rgb=np.where(m[...,None],rgb*.12,rgb) if m.any() else rgb; 
                if m.any(): em[m]+=np.array([1.30,.92,.42],F)*o*((1-.72*np.clip(np.hypot(e[m]/3.3,(Q[m]-6)/7.5),0,1))*(.72+.5*s.nz2[(Q[m]*9+t*30).astype(int)%1024,(e[m]*42).astype(int)%1024]))[:,None]
        rgb=rgb*L
        # niebla y nubes en la base
        f=1-np.exp(-np.maximum(Z-16,0)/150); f=np.clip(f+.0,0,1)[...,None]; rgb=rgb*(1-f)+f*np.array([.022,.042,.125],F)*(.5+.5*dim)
        m=Q<F(-4)
        if m.any(): k=np.clip((-4-Q[m])/9,0,1); k=(k*k*(3-2*k))[:,None]; rgb[m]=rgb[m]*(1-k)+k*np.array([.09,.11,.22],F)
        return rgb
    def luzmapa(s,rgb,X,Y,Q,Z,t,st,me,fl,dx,dy,dz,ln,A):
        fa=np.exp(-((X+4)**2/1500+(Y+12)**2/2600)); land=Q>.25; on=(Q>.60)&(Q<1.9)&(Z>0); tr=me['tr']
        sea=~land; h=np.clip((Q+.12+.16)/.32,0,1); fre=np.clip(1+dz/ln,0,1)**4; L=np.array([.30,.40,.70],F)
        o=rgb*L*(.65+.5*fa[...,None])
        # reflejo de luna sobre el mar y brillo de los paises encendidos en el agua
        n=cv2.remap(s.nz2,((X*46+t*30)%1024).astype(F),((Y*46-t*22)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); n2=cv2.remap(s.nz,((X*21-t*20)%1024).astype(F),((Y*21)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); gl=np.clip(n*.6+n2*.4-.66,0,1)*3.; az=np.arctan2(dy,dx); mg=np.exp(-((np.degrees(az)-62)/11)**2)
        w=(sea*(fre*.55+.10)*(.30+mg*3.2)*(.18+gl*np.exp(-Z/60)))[...,None]; near=np.exp(-Z/90)[...,None]; o+=w*np.array([.42,.55,.95],F)*(.35+.65*near)
        m=on; o[m]=rgb[m]*np.array([1.35,1.3,1.25],F)*1.25
        q=cv2.resize(rgb*m[...,None],(270,480),interpolation=cv2.INTER_AREA); q=cv2.GaussianBlur(q,(0,0),5)*.55+cv2.GaussianBlur(q,(0,0),18)*.75; o+=cv2.resize(q,(W_,H_))*(~m)[...,None]*A[...,None]
        if fl>0: o+=rgb*fl*.35
        f=(1-np.exp(-np.maximum(Z-60,0)/260)); d=np.hypot(X-s.C[0]*.6,Y-s.C[1]-20)*(~on); f=np.maximum(f,np.clip((d-42)/40,0,1)*(~on))[...,None]; o=o*(1-f)+f*np.array([.016,.030,.095],F)*A[...,None]
        fg=np.zeros_like(Z,bool)
        for p in tr:
            x,y,z=s.pj(p[:3]); w=p[3]/z/s.tf*H_/2*2.3; h_=p[3]*1.45/z/s.tf*H_/2; a,b,c,d=int(max(x-w,0)),int(max(y-h_,0)),int(min(x+w,W_)),int(min(y+h_,H_))
            if a<c and b<d: fg[b:d,a:c]|=np.abs(Z[b:d,a:c]-z)<p[3]*1.6+.8
        fg&=Q>1.6; o[fg]=rgb[fg]*1.08; return o
    def bolt(s,az,ra,t,d):
        """rayo lejano ramificado"""
        rg=np.random.RandomState(int(ra[0]*100)); L=np.zeros((H_//2,W_//2),F); a=radians(az+rg.uniform(-6,6)); D=900; base=np.array([cos(a)*D,sin(a)*D]); side=np.array([-sin(a),cos(a)])
        def rama(x,z,z1,w,n):
            P=[]
            for i in range(n+1): k=i/n; P.append([*(base+side*(x+0)),z+(z1-z)*k]); x+=rg.uniform(-1,1)*18
            q=np.array(P); X,Y,Zz=s.pj(q); 
            if (Zz<1).any(): return
            pts=np.stack([X/2,Y/2],-1); cv2.polylines(L,[np.round(pts*8).astype(np.int32)],False,float(w),1 if w<.8 else 2,cv2.LINE_AA,3); return q
        q=rama(0,420,-10,1.,16)
        if q is None: return 0
        for i in (4,7,10):
            x0=(q[i,:2]-base)@side; rama(x0,q[i,2],q[i,2]-rg.uniform(80,170),.6,6) if 0 else None
        k=ra[2]*(exp(-d*7))*(1. if int(d*24)%3!=2 else .3); L=L*2.2+cv2.GaussianBlur(L,(0,0),5)*2.4+cv2.GaussianBlur(L,(0,0),22)*2.5; return cv2.resize(L,(W_,H_))[...,None]*np.array([.62,.72,1.15],F)*min(k*1.6,2)
    def rayo(s,st,t):
        if st['w']=='map':
            if t<2.7: return None
            return (W_/2,H_*.35),.8*sm(t,3.4,5)
        if st['cor'] : x,y,z=s.pj(st['cor'][0]); return ((float(x),float(y)),1.15) if z>0 else None
        if t<10: x,y,z=s.pj([0,0,12]); return (float(x),float(y)),1.0
        g=st['gate']; 
        if g['do']>0 and t<G.T9:
            for c in('do','pr'): 
                a=radians(G.GA[c]); x,y,z=s.pj([26*cos(a),26*sin(a),6]); 
                if z>0: return (float(x),float(y)),.62
        c=st.get('c')
        if c: x,y,z=s.pj(G.loc(c,(0,2.6,9))); return (float(x),float(y)),.30
    def fxmapa(s,add,t,st,me):
        for i,p in enumerate(me['tr']):
            x,y,z=s.pj(p[:3]); d=t-(2.74+.05*ORD.index(p[4])); r=p[3]/z/s.tf*H_/2
            # estela dorada
            if d<2.6:
                k=sm(d,.0,.3)*(1-sm(d,1.7,2.6)); h=r*(3+6*min(d,1.5)); s.spr(add,s.FI[int(t*24+i*5)%32][::-1],x,y+r*.6,r*1.3,h,z+1,.32*k,0.,2.); s.spr(add,s.GL[...,None]*np.array([1,.7,.3],F),x,y,r*5,r*5,z+1,.35*k,occ=2.)
        f=st['on']
        for c,k in f.items():
            if 0<k<=1 and t<2.9:
                pass
    def fx(s,out,add,t,st,me,fr):
        dim=.45+.55*st['dim']; fw=-s.R[:,2]
        # antorchas y pebeteros
        L=[]
        for i,c in enumerate(G.NAMES):
            a=radians(ang(c)+11.25); r=G.RC-.6
            if c in('do','pr'): a=radians(ang(c)+11.25+13.2); r=G.RC+1.8
            L.append((r*cos(a),r*sin(a),2.95,1.5,i))
        for i in range(16): a=radians(i*22.5+3.75); L.append(((46.0+.0)*cos(a),46.0*sin(a),25.0,3.4,i+7))
        for x_,y_,z_,sz,i in L:
            v=np.array([x_,y_,z_])-s.C
            if v@fw<.6: continue
            x,y,z=s.pj([x_,y_,z_]); h=sz/z/s.tf*H_/2; 
            if h<3: continue
            s.spr(add,s.FI[int(t*24+i*11)%32],x,y+h*.05,h*.66,h,z,1.0*(.6+.4*dim),1.,.5); s.spr(add,s.GL[...,None]*np.array([1.,.46,.14],F),x,y-h*.35,h*3.4,h*3.4,z,.16*dim,occ=1.5)
        # haz de luz sobre el escenario activo
        if 'c' in st and t<G.T5-.1:
            cs=[c for c in ORD if st['act'][c]>.6]
            for c in cs: s.haz(add,G.loc(c,(0,1.6,17)),G.loc(c,(0,.3,0)),3.3,.16,(1.,.86,.62),t); s.haz(add,G.loc(c,(-5.5,3.6,16)),G.loc(c,(.4,.6,0)),1.3,.13,hexl(COLP[c][0]),t); s.haz(add,G.loc(c,(5.5,3.6,16)),G.loc(c,(-.4,.6,0)),1.3,.13,hexl(COLP[c][1]),t)
        if st['cor'] : p=np.array(st['cor'][0]); w=st['cor'][1]; s.haz(add,p+[0,0,26*max(w/2,1)],p-[0,0,2 if t<G.T6+2 else 0],1.7*w,.20,(1.,.80,.42),t); x,y,z=s.pj(p+[0,0,.6*w]); r=w/z/s.tf*H_/2; s.spr(add,s.GL[...,None]*np.array([1,.72,.3],F),x,y,r*5.5,r*5.5,1e8,.22)
        for c in st['isl']:
            p=st['isl'][c][0]
            for q,cc in ((-6,COLP[c][0]),(6,COLP[c][1])): h=np.array([-p[1],p[0],0]); h=h/(np.linalg.norm(h)+1e-6) if st['isl'][c][2]<.5 else G.UX; s.haz(add,p+h*q+[0,0,14],p,1.7,.10,hexl(cc),t)
        if t<10.2: s.haz(add,np.array([0,0,95.]),np.array([0,0,0.]),6.5,.34,(1.,.76,.40),t); [s.haz(add,np.array([70*cos(a),70*sin(a),60.]),np.array([0,0,4.]),3.,.10,(.45,.62,1.),t) for a in (1.2+t*.15,2.1-t*.12,2.9+t*.1)]
        # vapor de la comida
        for i,p in enumerate(me['foods']):
            x,y,z=s.pj(p[:3]); 
            if z<1 or z>22: continue
            h=1.15/z/s.tf*H_/2; s.spr(add,s.ST[int(t*14+i*9)%48],x,y+h*.05,h*.72,h,z-.4,.40,1.,.6)
        # chispas doradas en el aire
        e=s.emb; q=np.empty((len(e),3)); wide=np.linalg.norm(s.C[:2])>26; sp=44 if wide else 15; cx=(0,0) if wide else (s.C+fw*8)[:2]
        q[:,0]=((e[:,0]*sp*2+t*(e[:,3]-.5)*1.2-cx[0])%(2*sp))-sp+cx[0]; q[:,1]=((e[:,1]*sp*2+t*(e[:,4]-.5)*1.2-cx[1])%(2*sp))-sp+cx[1]; q[:,2]=(e[:,2]*16+t*(.35+.9*e[:,5]))%16*(1.8 if wide else 1)+.2
        x,y,z=s.pj(q); ok=(z>1.2)&(x>0)&(x<W_)&(y>0)&(y<H_); lay=np.zeros((H_//2,W_//2),F)
        for x_,y_,z_,e_ in zip(x[ok],y[ok],z[ok],e[ok]):
            if s.Z[int(y_),int(x_)]<z_: continue
            r=max(.022/z_/s.tf*H_/4*(1 if not wide else 2.2),.7); cv2.circle(lay,(int(x_*4),int(y_*4)),int(r*8),float(.35+.65*abs(sin(t*3+e_[0]*40))),-1,cv2.LINE_AA,3)
        lay+=cv2.GaussianBlur(lay,(0,0),2.5)*1.3; add+=cv2.resize(lay,(W_,H_))[...,None]*np.array([1.2,.66,.20],F)
        # golpe de la bandera al caer: onda y chispas
        for c in ORD:
            d=t-G.LAND[c]
            if 0<=d<.55 and t<G.T5:
                p=G.loc(c,(0,2.5,3.6)); x,y,z=s.pj(p); 
                if z>0: r=3.2/z/s.tf*H_/2*(1+d*2.2); s.spr(add,s.GL[...,None]*np.array([1,.78,.42],F),x,y,r*2.4,r*2.0,1e8,.75*exp(-d*8))
                rg=np.random.RandomState(SLOT[c]); n=90; a=rg.uniform(0,2*pi,n); v=rg.uniform(1.5,6,n); P=np.stack([p[0]+0*a,p[1]+0*a,p[2]+0*a],-1); ax=G.Rz(ang(c)-90,(1,0,0)); P=P+ax*(rg.uniform(-1.9,1.9,n)+np.cos(a)*v*d)[:,None]; P[:,2]+=1.3+np.sin(a)*v*d-4*d*d; P-=G.Rz(ang(c)-90,(0,1,0))*.4; x,y,z=s.pj(P); l=np.zeros((H_//2,W_//2),F)
                for x_,y_ in zip(x,y):
                    if 0<x_<W_ and 0<y_<H_: cv2.circle(l,(int(x_/2),int(y_/2)),2,float(1.6*(1-d/.55)),-1,cv2.LINE_AA)
                l+=cv2.GaussianBlur(l,(0,0),3)*1.6; add+=cv2.resize(l,(W_,H_))[...,None]*np.array([1.2,.75,.28],F)
        # confeti en los estallidos
        for c,t0 in (('do',G.TN7),('pr',G.TN8)):
            d=t-t0
            if 0<=d<7 and (t<G.T8+.1 if c=='do' else t<G.T9+1.6): s.confeti(out,c,d,t)
        d=t-G.TCOR
        if 0<=d<3 and t<G.T6+1.3: s.confeti(out,None,d,t)
    def haz(s,add,a,b,r,k,col,t):
        xa,ya,za=s.pj(a); xb,yb,zb=s.pj(b)
        if za<1 or zb<1: return
        ra=.25*r/za/s.tf*H_/2/4; rb=r/zb/s.tf*H_/2/4; pa,pb=np.array([xa,ya])/4,np.array([xb,yb])/4; d=pb-pa; n=np.array([-d[1],d[0]]); n=n/(np.linalg.norm(n)+1e-6); L=np.zeros((480,270),F)
        for q,w in ((1.,.35),(.7,.35),(.4,.4)): m=np.zeros_like(L); cv2.fillConvexPoly(m,np.clip(np.round(np.array([pa+n*ra*q,pb+n*rb*q,pb-n*rb*q,pa-n*ra*q])*8),-60000,60000).astype(np.int32),w,cv2.LINE_AA,3); L+=m
        L=cv2.GaussianBlur(L,(0,0),max(rb*.16,1.)); yy,xx=np.mgrid[:480,:270].astype(F); ll=float(d@d)+1e-3; u=np.clip(((xx-pa[0])*d[0]+(yy-pa[1])*d[1])/ll,0,1); nz=cv2.remap(s.nz,((xx*2.2+t*26)%1024).astype(F),((yy*1.4-t*14)%1024).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); L*=(1-.55*u)*(.55+.75*nz); zz=min(za,zb)*0+(za+zb)/2
        L=cv2.resize(L,(W_,H_)); L*=np.clip((s.Z-zb-1.2)/4,0,1)*.92+.08; add+=L[...,None]*(np.asarray(col,F)*k)
    def confeti(s,out,c,d,t):
        cf=s.cf; n=len(cf); cols=[hexl(h) for h in ((COLP[c]+('#ffffff','#ffcf40')) if c else ('#ffcf40','#ffe9a0','#ffffff','#e8a020'))]
        if c and t<G.T9: g=radians(G.GA[c]); u=np.array([cos(g),sin(g),0]); w=np.array([-sin(g),cos(g),0]); o=u*15; P=o+u*((cf[:,0]-.5)*13)[:,None]+w*((cf[:,1]-.5)*15)[:,None]; top=4+cf[:,2]*13
        else: R=24 if c is None else 10; a=cf[:,0]*2*pi; q=np.sqrt(cf[:,1])*R; P=np.stack([q*np.cos(a),q*np.sin(a),0*a],-1); top=(12+cf[:,2]*24) if c is None else (4+cf[:,2]*14)
        rise=1-np.exp(-d*(3+3*cf[:,3])); z=top*rise-np.maximum(d-.35,0)*(1.5+1.6*cf[:,4]); P=P+0.; P[:,2]=z; P[:,0]+=.5*np.sin(d*3+cf[:,5]*9); P[:,1]+=.5*np.cos(d*2.6+cf[:,6]*9)
        ok=z>.1; x,y,zz=s.pj(P); sz=(.085 if c else .20); fade=1. if not c else min(1,max(0,(6.5-d)))
        for i in np.where(ok&(zz>2.2)&(x>-20)&(x<W_+20)&(y>0)&(y<H_-1))[0]:
            xi=int(min(max(x[i],0),W_-1)); 
            if s.Z[int(y[i]),xi]<zz[i]: continue
            r=sz/zz[i]/s.tf*H_/2; a=d*(4+6*cf[i,3])+cf[i,5]*7; b=cos(d*(7+5*cf[i,4])+cf[i,6]*9); e1=np.array([cos(a),sin(a)])*r; e2=np.array([-sin(a),cos(a)])*r*.6*b; p=np.array([x[i],y[i]]); co=cols[i%4]*(.55+.5*abs(b)); cv2.fillConvexPoly(out,np.round(np.array([p+e1+e2,p+e1-e2,p-e1-e2,p-e1+e2])*8).astype(np.int32),[float(v) for v in co],cv2.LINE_AA,3)
