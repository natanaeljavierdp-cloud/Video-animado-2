"""Composicion: sombras, cielo real, agua, niebla, fuego, humo, rayos, enfoque y acabado"""
import numpy as np, cv2, json, os, sys, OpenEXR, numexpr as ne
from math import *
import guion as G; from guion import sm
from geo_np import mirada
cv2.setNumThreads(1); ne.set_num_threads(1)
W_,H_=1080,1920; F=np.float32; ESC='/tmp/w/esc/'
def fbm(n,b,seed,beta=1.):
    rg=np.random.RandomState(seed); f=np.fft.rfft2(rg.normal(size=(n,n))); k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.rfftfreq(n)[None]*n); k[0,0]=1; a=np.where(k<b,(k/b)**2,(b/k)**(1.45*beta)); a[0,0]=0; x=np.fft.irfft2(f*a,(n,n)); r=np.argsort(np.argsort(x.ravel()))/x.size; return r.reshape(n,n).astype(F)
V=lambda *a:np.array(a,F)
class Comp:
    def __init__(s):
        s.nz=fbm(1024,4,1); s.nz2=fbm(1024,14,2); s.nz3=fbm(1024,3,5,1.7); s.fire(); s.steam(); s.olas()
        y,x=np.mgrid[:H_,:W_].astype(F); s.rx=(x+.5-W_/2)/(H_/2); s.ry=-(y+.5-H_/2)/(H_/2); s.px=x; s.py=y; r=np.hypot(s.rx/.5625,s.ry); s.vig=(1-.30*np.clip((r-.6)/.95,0,1)**2)[...,None].astype(F)
        rg=np.random.RandomState(3); s.gr=[cv2.GaussianBlur(rg.normal(0,1,(H_,W_)).astype(F),(0,0),.7)*.010 for _ in range(4)]; s.am=None; s.pol=rg.uniform(0,1,(160,5)).astype(F)
    fire=None
    def fire(s,n=32):
        s.FI=[]; h,w=200,130; y,x=np.mgrid[:h,:w]; v=1-y/h; u=(x/w-.5)*2
        for i in range(n):
            a=i/n; q=np.zeros((h,w))
            for t_,sc,am in ((s.nz,.9,.75),(s.nz2,.8,.45)): X=((u*90*sc+200+18*np.sin(v*5+a*2*pi))%1024).astype(F); Y=((y*1.15*sc+a*1024)%1024).astype(F); q+=am*(cv2.remap(t_,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)-.5)
            uu=u+.28*q*v*1.6; wd=.60*np.sin(np.clip(v*.86+.14,0,1)*pi)**.8*(1-v*.55); c=np.clip(1-np.abs(uu)/(wd+1e-3),0,1); f=np.clip(c*1.7-v*.95+q*1.35*np.clip(v*2,0,1)+.12,0,1.3)*np.clip(v*14,0,1)*np.clip((1-v)*5,0,1)
            im=np.stack([np.clip(f*2.3,0,2.4),np.clip(f-.22,0,2)**1.35*1.75,np.clip(f-.72,0,2)**1.6*1.6],-1); s.FI.append(cv2.GaussianBlur(im.astype(F),(0,0),1.3))
        g=np.exp(-(np.hypot(*np.mgrid[-64:64,-64:64])/64*2.3)**2); g=np.clip(g-g[0,64],0,1); s.GL=(g/g.max()).astype(F)
    def steam(s,n=48):
        s.ST=[]; h,w=300,170; y,x=np.mgrid[:h,:w]; v=1-y/h; u=(x/w-.5)*2
        for i in range(n):
            a=i/n; X=((x*1.0+300+20*np.sin(v*6-a*2*pi))%1024).astype(F); Y=((y*.8+a*1024)%1024).astype(F); q=cv2.remap(s.nz2,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); wd=.14+.62*v; f=np.exp(-((u-.28*v*v+.16*np.sin(v*5-a*2*pi)*v)/wd)**2*2)*np.clip((q-.40)*2.2,0,1)*np.sin(np.clip(v*.92+.06,0,1)*pi)**.8; s.ST.append(cv2.GaussianBlur(f.astype(F),(0,0),3))
        y,x=np.mgrid[-1:1:200j,-1:1:200j]; q=cv2.resize(s.nz2[:200,:200],(200,200)); s.PU=(np.clip(1-np.hypot(x,y),0,1)**1.3*np.clip(q*1.6-.2,0,1)).astype(F)
    def olas(s):
        """gradientes de oleaje que se repiten"""
        def g(b,sd,be): h=fbm(1024,b,sd,be); h=cv2.GaussianBlur(h,(0,0),1.2,borderType=cv2.BORDER_WRAP) if 0 else h; return ((np.roll(h,-1,1)-np.roll(h,1,1))*60).astype(F),((np.roll(h,-1,0)-np.roll(h,1,0))*60).astype(F)
        s.W1=g(10,21,1.55); s.W2=g(22,22,1.45)
    def ambiente(s,n):
        if s.am==n: return
        s.am=n; s.A=a=G.AMB[n]; f=f"/tmp/w/hdri/{a['hdri']}/{a['hdri']}_4K_HDR.exr"; q=ESC+a['hdri']+'.npy'
        if not os.path.exists(q):
            p=OpenEXR.File(f).parts[0].channels; im=list(p.values())[0].pixels[...,:3] if len(p)==1 else np.stack([p[c].pixels for c in 'RGB'],-1); im=im[:1024+64].astype(np.float32); md=np.median(im[200:900].mean(2)); np.save(q+f'{os.getpid()}.npy',np.nan_to_num(np.clip(im/md,0,60),nan=0,posinf=60).astype(np.float16)); os.replace(q+f'{os.getpid()}.npy',q)
        im=np.load(q).astype(F); h,w=im.shape[:2]; k=im[:1000].mean(2); j=np.argmax(cv2.GaussianBlur(np.minimum(k,40),(0,0),12)); s.saz=(j%w)/w*360; s.sel=90-(j//w)/1024*90
        g=im.mean(2,keepdims=True); im=im*np.minimum(1,5./np.maximum(g,1e-4)); s.SK=im*.36*a['hexp']; s.sw=w; s.S=[]
        for i in (0,1):
            fn=f'{ESC}{n}_s{i}.npz'
            if os.path.exists(fn): z=np.load(fn); s.S.append((z['M'],float(z['R']),z['z'].astype(F)))
        fn=f'{ESC}{n}.json'; s.E=json.load(open(fn)) if os.path.exists(fn) else dict(fuego=[],humo=[],aves=[],spray=[]); s.sol=G.dirs(*a['sol']).astype(F)
    def cielo(s,dx,dy,dz,ln,t,lin=cv2.INTER_CUBIC):
        a=s.A; az=np.degrees(np.arctan2(dx,dy))-a['sol'][0]+s.saz+(t-20)*.35; el=np.degrees(np.arcsin(np.clip(dz/ln,-1,1))); e2=np.maximum(el,2.6)+np.clip(el-2.6,0,90)*0; e2=e2*(1+(s.sel/max(a['sol'][1],5)-1)*np.clip(el/max(a['sol'][1],5),0,1)*np.clip((90-el)/60,0,1)*.8); u=((az/360)%1*s.sw).astype(F); v=((90-e2)/90*1024).astype(F); sk=cv2.remap(s.SK,u,v,lin,borderMode=cv2.BORDER_WRAP); k=np.clip(1-(el-1.)/9,0,1)[...,None]**1.5*.85; return np.maximum(sk*(1-k)+k*s.nieb(dx/ln,dy/ln,dz/ln),0)
    def nieb(s,ux,uy,uz):
        """color del aire: mas calido hacia el sol"""
        c=np.clip(ux*s.sol[0]+uy*s.sol[1]+uz*s.sol[2],0,1); return (V(*s.A['fog'])**2.2)*.95*(.80+.25*c[...,None]**2)+ (V(1.,.78,.50)*.42)*(c[...,None]**7)*s.A['god']
    def pj(s,P):
        q=(np.asarray(P,float)-s.C)@s.R; z=-q[...,2]; zz=np.where(z>.05,z,.05); return W_/2+q[...,0]/zz/s.tf*H_/2,H_/2-q[...,1]/zz/s.tf*H_/2,z
    def spr(s,dst,im,x,y,sx,sy,z,k=1.,anc=.5,occ=.3,col=None,rot=None):
        w,h=int(max(sx,2)),int(max(sy,2)); x0,y0=int(round(x-w/2)),int(round(y-h*anc))
        if x0>=W_ or y0>=H_ or x0+w<=0 or y0+h<=0 or z<.1 or w>4000 or h>6000: return
        a,b,c,d=max(x0,0),max(y0,0),min(x0+w,W_),min(y0+h,H_); M=np.array([[im.shape[1]/w,0,(a-x0)*im.shape[1]/w],[0,im.shape[0]/h,(b-y0)*im.shape[0]/h]],F); q=cv2.warpAffine(im,M,(c-a,d-b),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); m=np.clip((s.Z[b:d,a:c]-z)/occ+1,0,1)
        if col is not None: q=(q*m*k)[...,None]; dst[b:d,a:c]=dst[b:d,a:c]*(1-q)+col*q; return
        if q.ndim==2: q=q[...,None]
        dst[b:d,a:c]+=q*m[...,None]*k
    def sombra(s,X,Y,Q,me):
        out=np.zeros(X.shape,F); M,R_,z=s.S[0]; 
        def look_(M,R_,z,bias,out=None,taps=((-.7,-.3),(.7,.3),(.3,-.7),(-.3,.7))):
            M=M.astype(F); x,y,w=X-M[0,3],Y-M[1,3],Q-M[2,3]; n=z.shape[0]; a=(x*M[0,0]+y*M[1,0]+w*M[2,0])/F(R_)*n/2+n/2-.5; b=n/2-.5-(x*M[0,1]+y*M[1,1]+w*M[2,1])/F(R_)*n/2; c=-(x*M[0,2]+y*M[1,2]+w*M[2,2]); r=0
            for i,j in taps: r=r+(cv2.remap(z,a+F(i),b+F(j),cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=1e6)<c-F(bias))
            e=np.maximum(np.abs(a-n/2),np.abs(b-n/2))/(n/2); return (r*F(1/len(taps))).astype(F),e
        r0,e0=look_(*s.S[0],.10); r1,_=look_(*s.S[1],.8,taps=((-.5,-.2),(.5,.2))); k=np.clip((.97-e0)/.08,0,1); o=r0*k+r1*(1-k)
        if me is not None: rf,_=look_(me['sM'],float(me['sR']),me['sz'].astype(F),.10); rf*=1-s.cuerpo; o=np.maximum(o,rf)
        return o
    def normales(s,X,Y,Q,Z):
        d=lambda A:(np.roll(A,-1,1)-np.roll(A,1,1),np.roll(A,-1,0)-np.roll(A,1,0)); (xu,xv),(yu,yv),(zu,zv)=d(X),d(Y),d(Q); n=ne.evaluate("yv*zu-zv*yu"),ne.evaluate("zv*xu-xv*zu"),ne.evaluate("xv*yu-yv*xu"); l=ne.evaluate("1/sqrt(a*a+b*b+c*c+1e-20)",dict(a=n[0],b=n[1],c=n[2])); return n[0]*l,n[1]*l,n[2]*l
    def agua(s,out,X,Y,Q,Zc,dx,dy,dz,ln,t,bg):
        a=s.A['agua']; wl=F(a['z']); tw=np.where(dz<-1e-5,(wl-F(s.C[2]))/np.where(dz<-1e-5,dz,-1),1e9).astype(F); m=(tw<Zc-1e-3)&(tw<2600)
        s.ma=m
        if m.sum()<50: return out
        ys,xs=np.where(m); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; sl=np.s_[y0:y1,x0:x1]; m=m[sl]; tw=np.where(m,tw[sl],1.); dx,dy,dz,ln=dx[sl],dy[sl],dz[sl],ln[sl]; wx,wy=F(s.C[0])+dx*tw,F(s.C[1])+dy*tw; dist=tw*ln
        far=np.exp(-dist/F(90)); far2=np.exp(-dist/F(420)); L1=1024/(a['esc']*9); L2=1024/(a['esc']*3.1); v=a['vel']
        def sg(Wv,L,ox,oy): u=((wx*L+ox*t)%1024).astype(F); w=((wy*L+oy*t)%1024).astype(F); return cv2.remap(Wv[0],u,w,1,borderMode=3),cv2.remap(Wv[1],u,w,1,borderMode=3)
        g1=sg(s.W1,L1,26*v,34*v); g2=sg(s.W2,L2,-52*v,40*v); g3=sg(s.W2,L2*2.3,90*v,-60*v); am=F(a['amb'] if 'amb' in a else a['amp']); nx=-(g1[0]*far2*1.1+g2[0]*(.25+.75*far)*.8+g3[0]*far*.55)*am; ny=-(g1[1]*far2*1.1+g2[1]*(.25+.75*far)*.8+g3[1]*far*.55)*am; nz_=1/np.sqrt(nx*nx+ny*ny+1); nx,ny=nx*nz_,ny*nz_
        ux,uy,uz=dx/ln,dy/ln,dz/ln; c=-(ux*nx+uy*ny+uz*nz_); c=np.clip(c,.02,1); fr=F(.02)+F(.98)*(1-c)**5; fr=np.minimum(fr,.80); rx,ry,rz=ux+2*c*nx,uy+2*c*ny,np.abs(uz+2*c*nz_)+F(.02)
        ref=s.cielo(rx,ry,rz,np.sqrt(rx*rx+ry*ry+rz*rz),t,cv2.INTER_LINEAR)
        # reflejos de lo que hay en la escena (marcha en pantalla a 1/3)
        q=3; sx,sy=wx[::q,::q],wy[::q,::q]; rx2,ry2,rz2=rx[::q,::q],ry[::q,::q],rz[::q,::q]; hit=np.zeros(sx.shape,F); hx=np.zeros(sx.shape,F); hy=np.zeros(sx.shape,F); R=s.R.astype(F); mm=m[::q,::q]
        for i,d in enumerate(np.geomspace(.6,700,22)):
            px,py,pz=sx+rx2*F(d)-F(s.C[0]),sy+ry2*F(d)-F(s.C[1]),wl+rz2*F(d)-F(s.C[2]); a0,a1,a2=[px*R[0,k]+py*R[1,k]+pz*R[2,k] for k in range(3)]; z=np.maximum(-a2,.05); u=W_/2+a0/z/F(s.tf)*H_/2; w=H_/2-a1/z/F(s.tf)*H_/2; zz=cv2.remap(s.Zq,u/4-.5,w/4-.5,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=1e9); k=(zz<z)&(zz>z-F(d*.45+1.))&(hit==0)&(w>0)&(u>0)&(u<W_)&mm; hx[k]=u[k];hy[k]=w[k];hit[k]=1
        if hit.any():
            rc=cv2.remap(out,hx,hy,cv2.INTER_LINEAR); hh=cv2.GaussianBlur(hit,(0,0),1.2); rc=cv2.GaussianBlur(rc*hit[...,None],(0,0),1.2)/(hh[...,None]+1e-3); sz=(m.shape[1],m.shape[0]); hh=cv2.resize(hh,sz)[...,None]; ref=ref*(1-hh)+cv2.resize(rc,sz)*hh
        # fondo refractado y color por profundidad
        rf=F(26)*far; ox=np.clip(s.px[sl]+nx*rf*30,0,W_-1); oy=np.clip(s.py[sl]+ny*rf*30,0,H_-1); bot=cv2.remap(out,ox.astype(F),oy.astype(F),cv2.INTER_LINEAR); th=np.clip(np.minimum(Zc[sl],9e3)-tw,0,60)*ln; th=np.where(bg[sl]>.5,60,th); dep=np.maximum(wl-Q[sl],0); dep=np.where(bg[sl]>.5,9.,dep); th=np.minimum(th,dep*4.5+.02); ab=np.exp(-th[...,None]*V(*a['abs'])); scat=V(*a['col'])*(.62+.5*s.A['sc'][1])*.62; body=bot*ab+scat*(1-ab)
        h=nz_*0; sp=np.clip(rx*s.sol[0]+ry*s.sol[1]+rz*s.sol[2],0,1)/np.sqrt(rx*rx+ry*ry+rz*rz); gl=(sp**420*9+sp**60*.35)*(.15+.85*far2)
        o=body*(1-fr[...,None])+ref*fr[...,None]+gl[...,None]*V(*s.A['sc'])*.8
        # espuma: orilla y rompientes
        n1=cv2.remap(s.nz2,((wx*52+t*14)%1024).astype(F),((wy*52-t*9)%1024).astype(F),1,borderMode=3); n0=cv2.remap(s.nz,((wx*9)%1024).astype(F),((wy*9+t*4)%1024).astype(F),1,borderMode=3); ori=F(a['orilla']); lap=.06*np.sin(t*1.25+n0*5); fo=np.clip(1-(dep+lap*.5)/(.10*ori+.12*ori*n0),0,1)*np.clip(n1*1.9-.35,0,1)
        if a['olas']:
            w=a['olas']; ph=(dep/(.42*w)+t*.30+n0*1.1)%1; ban=np.exp(-((ph-.5)/.11)**2)*np.clip(1-dep/(1.15*w),0,1)*np.clip(dep/(.05*w),0,1); tr=np.clip((ph-.5)/.4,0,1)*np.exp(-(ph-.5)*5)*np.clip(1-dep/(1.*w),0,1)*(ph>.5); fo=np.maximum(fo,np.clip(ban*1.25*np.clip(n1*1.5-.05,0,1)+tr*.75*np.clip(n1*2.6-1.1,0,1),0,1))
            if w>1.2: h1=cv2.remap(s.nz3,((wx*L1*.9+26*t)%1024).astype(F),((wy*L1*.9+34*t)%1024).astype(F),1,borderMode=3); fo=np.maximum(fo,np.clip((h1-.86)*7,0,1)*np.clip(n1*2.-.6,0,1)*far2)
        fo=fo[...,None]*(.35+.65*far2[...,None]); o=o*(1-fo)+V(.80,.86,.90)*(.55+.35*s.A['sc'][1])*.80*fo
        r=out.copy(); r[sl]=np.where(m[...,None],o,out[sl]); s.dw=np.full(X.shape,1e9,F); s.dw[sl]=np.where(m,tw,1e9); return r
    def frame(s,fn,t,fr=0):
        f=OpenEXR.File(fn+'.exr'); im=f.parts[0].channels['ViewLayer.Combined'].pixels.astype(F); Z=f.parts[1].channels['ViewLayer.Depth.Z'].pixels.astype(F); me=dict(np.load(fn+'.npz')); n,_,_=G.esc(t); s.ambiente(n); a=s.A
        M=me['cam']; s.C=M[:3,3]; s.R=M[:3,:3]; s.tf=tan(radians(float(me['fov']))/2); al=im[...,3]; rgb=im[...,:3]/np.maximum(al,1e-3)[...,None]*(al>.02)[...,None]; bg=1-al; Z=np.where(al<.02,1e9,Z); s.Z=Z; R=s.R.astype(F); tf=F(s.tf); rx,ry=s.rx*tf,s.ry*tf
        dx,dy,dz=[(R[i,0]*rx+R[i,1]*ry-R[i,2]) for i in range(3)]; ln=np.sqrt(dx*dx+dy*dy+dz*dz); Zc=np.minimum(Z,6000); X,Y,Q=F(s.C[0])+dx*Zc,F(s.C[1])+dy*Zc,F(s.C[2])+dz*Zc
        lo,hi=me['lo']-.04,me['hi']+.04
        if n in('fila','final'): lo,hi=np.array([-7.,-3.3,0]),np.array([7.,1.1 if n=='fila' else 3.5,5.8])   # las armas en alto tambien cuentan como cuerpo
        s.cuerpo=((X>lo[0])&(X<hi[0])&(Y>lo[1])&(Y<hi[1])&(Q>me['pos'][2]+.10)&(Q<hi[2])).astype(F); s.cuerpo=cv2.GaussianBlur(s.cuerpo,(0,0),1.)
        nx,ny,nq=s.normales(X,Y,Q,Zc); nl=nx*s.sol[0]+ny*s.sol[1]+nq*s.sol[2]
        nl[:,0]=nl[:,1]; nl[:,-1]=nl[:,-2]; nl[0]=nl[1]; nl[-1]=nl[-2]; sh=s.sombra(X,Y,Q,me); sh=cv2.GaussianBlur(sh,(0,0),1.1)*np.clip(nl*4+.35,0,1)*(1-.65*s.cuerpo); rgb=rgb*(1-sh[...,None]*(1-V(*a['sombra'])))
        ao=np.clip(1-(Q-(-.0))/.5,0,1)*0
        for (x,y,z,k) in s.E['fuego']:   # luz de las fogatas
            d2=(X-F(x))**2+(Y-F(y))**2+(Q-F(z+.35))**2; fl=1+.12*sin(t*13+x)+.08*sin(t*23+y); rgb=rgb*(1+(F(.9*k*k*fl)/(d2+.35))[...,None]*V(1.,.52,.18)*(d2<30)[...,None])
        sky=s.cielo(dx,dy,dz,ln,t) if bg.max()>0 else 0
        s.Zq=cv2.resize(Z,(W_//4,H_//4),interpolation=cv2.INTER_NEAREST); out=rgb*al[...,None]+bg[...,None]*sky if bg.max()>0 else rgb; s.dw=None
        if a['agua']: out=s.agua(out,X,Y,Q,Zc,dx,dy,dz,ln,t,bg)
        Ze=Zc if s.dw is None else np.minimum(Zc,s.dw)
        # niebla con altura
        D=Ze*ln; Qe=F(s.C[2])+dz*Ze; hf=F(a['hf']); hm=np.exp(-np.maximum((Qe+F(s.C[2]))*.5,0)/hf); fg=1-np.exp(-np.maximum(D-9,0)*F(a['dens'])*hm); fg=np.where((bg>.5)&(Ze>5000),0,np.minimum(fg,.93))
        if a['bruma']:   # bancos de niebla baja
            n1=cv2.remap(s.nz3,((X*2.1+t*9)%1024).astype(F),((Y*2.1+Q*5)%1024).astype(F),1,borderMode=3); k=np.clip((D-22)/90,0,1)*np.exp(-np.maximum(Qe+4,0)/F(hf*.35))*np.clip(n1*1.7-.45,0,1)*F(a['bruma']); fg=np.maximum(fg,1-(1-fg)*(1-np.where(bg>.5,0,k)))
        fc=s.nieb(dx/ln,dy/ln,dz/ln); out=out*(1-fg[...,None])+fc*fg[...,None]
        s.humos(out,t,fc); 
        # enfoque: fondo suave cuando el guerrero esta cerca
        p=me['pos']; d0=float(-((p+[0,0,1.]-s.C)@s.R)[2]); kd=float(sm(d0,12,4.5))
        if kd>0:
            coc=np.clip((Ze-d0-1.6)/26,0,1)*kd; hb=cv2.resize(out,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); far=cv2.resize((Ze>d0+1.2).astype(F),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); b1=cv2.GaussianBlur(hb*far[...,None],(0,0),2.2)/(cv2.GaussianBlur(far,(0,0),2.2)[...,None]+1e-3); b1=cv2.resize(b1,(W_,H_)); k=np.clip(coc*1.5,0,.80)[...,None]*(1-s.cuerpo[...,None]); out=out*(1-k)+b1*k
        s.polvo(out,t,n); s.particulas(out,t,fr,kd,n)
        # rayos de sol y resplandor
        sx,sy,sz=s.pj(s.C+s.sol*1000); sm_=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); hi_=np.clip(sm_-.72,0,1.6)
        if sz>0 and a['god']>0:
            x,y=float(np.clip(sx/4,-300,570)),float(np.clip(sy/4,-400,800)); r=np.clip(sm_-.55,0,1.2)*cv2.resize((np.minimum(Zc,s.dw if s.dw is not None else 1e9)>60).astype(F),(270,480),interpolation=cv2.INTER_AREA)[...,None]; wg=np.exp(-((np.mgrid[:480,:270][1]-x)**2+(np.mgrid[:480,:270][0]-y)**2)/170**2).astype(F)[...,None]; r=r*(.35+wg)
            for k in range(6): z=1+.035*1.75**k; Mx=np.array([[z,0,x*(1-z)],[0,z,y*(1-z)]],F); r=(r+cv2.warpAffine(r,Mx,(270,480),borderMode=cv2.BORDER_CONSTANT)*.94)/1.9
            out+=cv2.resize(r,(W_,H_))*V(1.,.88,.68)*F(a['god']*.55)*(1-(.97 if n in('fila','final') else .82)*s.cuerpo[...,None])
        b=cv2.GaussianBlur(hi_,(0,0),2.2)*.30+cv2.GaussianBlur(hi_,(0,0),8)*.25+cv2.GaussianBlur(hi_,(0,0),24)*.25; out+=cv2.resize(b,(W_,H_))*V(1.05,.97,.86)*(1-(.88 if n in('fila','final') else .55)*s.cuerpo[...,None])
        s.oro_(out,t,n,me); out=s.mblur(out,t,n,X,Y,Q,Zc,me); return s.final(out,a['exp'],a['sat'],fr)
    def final(s,out,exp_=1.,sat=1.06,fr=0,vig=True):
        out=out*F(exp_); g=out@V(.25,.65,.10); out=np.clip(g[...,None]+(out-g[...,None])*F(sat),0,None); out=out*(.86+.14*np.clip(out/.30,0,1)); th=F(.60); out=np.where(out>th,th+(1-th)*(1-np.exp(-(out-th)/(1-th)*.85)),out); out=out*s.vig if vig else out
        o=np.where(out<=.0031308,out*12.92,1.055*np.maximum(out,1e-6)**F(1/2.4)-.055); o=o+(o-cv2.GaussianBlur(o,(0,0),1.1))*.22; o+=s.gr[fr%4][...,None]*(1.1-.6*o); return np.clip(o,0,1).astype(F)
    def humos(s,out,t,fc):
        c=np.clip(np.median(fc.reshape(-1,3)[::997],0)*1.35,0,.85)
        L=sorted(s.E['humo'],key=lambda p:-((np.array(p[:3])-s.C)**2).sum())
        for i,(x,y,z,k) in enumerate(L):
            for j,(dz,sc) in enumerate(((0,1.),)):
                h=3.4*k*(1 if z>1.5 else 1.5); X,Y,D=s.pj([x,y,z-.25]); 
                if D<1.2: continue
                px=h/D/s.tf*H_/2; 
                if px<6: continue
                op=.62*min(1,(D-1.2)/3); s.spr(out,s.ST[int(t*7.5+i*17)%48],X,Y,px*.62,px,D,op,1.,.6,col=(c*V(1.,.98,.95)).astype(F))
        for i,(x,y,z,k) in enumerate(s.E['fuego']):
            X,Y,D=s.pj([x,y,z]); 
            if D<.6: continue
            px=1.15*k/D/s.tf*H_/2
            if px<4: continue
            s.spr(out,s.FI[int(t*22+i*11)%32],X,Y,px*.62,px,D,1.25,.97); s.spr(out,s.GL[...,None]*V(1.,.45,.12),X,Y-px*.3,px*3,px*3,D,.10,.5,1.,None); 
        for i,(x,y,z,k) in enumerate(s.E.get('spray',[])):
            ph=(t*.42+i*.37)%1; 
            if ph>.55: continue
            u=ph/.55; X,Y,D=s.pj([x,y,z+k*.75*sin(u*pi)*.8]); 
            if D<1: continue
            px=k*(1.+1.6*u)/D/s.tf*H_/2; s.spr(out,s.PU,X,Y,px*1.3,px*1.25,D,.95*(1-u)**.8,.5,.8,col=V(.86,.90,.93)*.85)
    def particulas(s,out,t,fr,kd,n):
        # motas de luz, hojas o insectos cerca de camara
        if kd>.05:
            c=V(1.,.9,.7)*.55
            for i,(a,b,e,d,g) in enumerate(s.pol[:70]):
                x=((a+.02*t*(.5+d)+.02*sin(t*.8+i))%1)*W_; y=((b-.018*t*(.4+e)+.015*sin(t*1.1+i*2))%1)*H_; r=1.2+4.5*g**5; k=kd*(.25+.35*sin(t*2+i)**2)*(.9 if r<3 else .28); x0,y0,x1,y1=int(x-4*r),int(y-4*r),int(x+4*r)+1,int(y+4*r)+1
                if x0<0 or y0<0 or x1>=W_ or y1>=H_: continue
                yy,xx=np.ogrid[y0:y1,x0:x1]; q=np.exp(-((xx-x)**2+(yy-y)**2)/(r*r)*1.2).astype(F)[...,None]; out[y0:y1,x0:x1]+=q*c*k*(1-.75*s.cuerpo[y0:y1,x0:x1,None])
        # aves lejanas
        L=np.zeros((H_,W_),np.uint8); hay=False
        for j,(x,y,z,m) in enumerate(s.E.get('aves',[])):
            for i in range(int(m)):
                q=np.array([x-14+(t-G.T0.get(n,0))*5.5+i*2.3+2*sin(i*2.1),y+3*cos(i*1.7)+i*.8,z+1.6*sin(i*1.3)+.6*sin(t*1.2+i)]); X,Y,D=s.pj(q)
                if D<3 or not(0<X<W_ and 0<Y<H_) or s.Z[int(Y),int(X)]<D: continue
                w=.55/D/s.tf*H_/2; fl=sin(t*9+i*1.9); 
                if w<2: continue
                P=np.array([[-w,-w*.55*fl],[-w*.45,-w*.30*max(fl,-.2)-w*.1],[0,0],[w*.45,-w*.30*max(fl,-.2)-w*.1],[w,-w*.55*fl]])+[X,Y]; cv2.polylines(L,[np.round(P*16).astype(np.int32)],False,255,max(1,int(w*.16)),cv2.LINE_AA,4); hay=True
        if hay: k=(L.astype(F)/255*.8)[...,None]; out*=(1-k*.85)
    def mblur(s,out,t,n,X,Y,Q,Z,me=None):
        if n not in G.CAM: return out
        d=(.5 if me is not None and 'mv' in me else .38)/24; p=G.CAM[n](t-d); m=mirada(*p); tf=tan(radians(p[2])/2); R=m[:3,:3].astype(F); dx,dy,dz=X-F(m[0,3]),Y-F(m[1,3]),Q-F(m[2,3]); q=[dx*R[0,i]+dy*R[1,i]+dz*R[2,i] for i in range(3)]; zz=np.maximum(-q[2],.05); x=W_/2+q[0]/zz/F(tf)*H_/2-.5; y=H_/2-q[1]/zz/F(tf)*H_/2-.5; vx,vy=(s.px-x).astype(F),(s.py-y).astype(F); lm=F(110 if n in G.T0 else 240); hy_=np.maximum(np.hypot(vx,vy)/lm,1); vx,vy=vx/hy_,vy/hy_
        # el borde de lo cercano se mueve con lo cercano, y el fondo no arrastra su brillo
        Zf=Z.astype(F); Ze=cv2.erode(Zf,np.ones((5,5),np.uint8)); bor=Ze<Zf*.85; vx=np.where(bor,cv2.blur(vx*(Zf<=Ze*1.12),(5,5))/(cv2.blur((Zf<=Ze*1.12).astype(F),(5,5))+1e-4),vx).astype(F); vy=np.where(bor,cv2.blur(vy*(Zf<=Ze*1.12),(5,5))/(cv2.blur((Zf<=Ze*1.12).astype(F),(5,5))+1e-4),vy).astype(F); OW=np.zeros_like(Zf)
        if me is not None and 'mv' in me:   # el arma y el cuerpo llevan su propia velocidad
            mv=me['mv'].astype(F); w=mv[...,2]; k5=np.ones((3,3),np.uint8); g=np.hypot(mv[...,0],mv[...,1])*w; b=mv.copy()
            for _ in range(9):   # manda la velocidad mayor alrededor
                sh=[np.roll(np.roll(b,i,0),j,1) for i in (-1,0,1) for j in (-1,0,1)]; gg=np.stack([np.hypot(a[...,0],a[...,1])*a[...,2] for a in sh]); a=np.argmax(gg,0); nb=np.take_along_axis(np.stack(sh),a[None,...,None],0)[0]; 
                mg_=np.hypot(nb[...,0],nb[...,1])*.5>_*4; up=(b[...,2]==0)&mg_; b[up]=nb[up]
            own=cv2.resize(cv2.GaussianBlur((b[...,2]>0).astype(F),(0,0),.8),(W_,H_)); den=cv2.GaussianBlur(b[...,2],(0,0),1.)+1e-3; bx=cv2.resize(cv2.GaussianBlur(b[...,0]*b[...,2],(0,0),1.)/den,(W_,H_)); by=cv2.resize(cv2.GaussianBlur(b[...,1]*b[...,2],(0,0),1.)/den,(W_,H_)); own=np.clip(own*1.4,0,1); hb=np.maximum(np.hypot(bx,by)/30,1); own=cv2.GaussianBlur(own,(0,0),7); OW=own; vx=vx*(1-own)+bx/hb*own; vy=vy*(1-own)+by/hb*own
        g=np.hypot(vx,vy); mg=float(np.percentile(g[::8,::8],96)); gx=float(g[::4,::4].max())
        if gx<2: return out
        k_=int(np.clip(mg/3.,6,30)); a=np.zeros_like(out); A4=np.dstack([out,np.minimum(Ze,1e4)]).astype(F); lim=np.minimum(Ze,1e4)*F(.80); pw=np.maximum(OW,F(.01))
        def suma(px,py,ux,uy,li,p0,n_):
            q=np.zeros(px.shape+(3,),F); w=np.zeros(px.shape,F)
            for i in range(n_): k=F(i/(n_-1)-.5); g4=cv2.remap(A4,px+ux*k,py+uy*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); u=np.where(g4[...,3]<li,p0,F(1)); q+=g4[...,:3]*u[...,None]; w+=u
            return q/w[...,None]
        a=suma(s.px,s.py,vx,vy,lim,pw,k_)
        if gx>k_*3.4:   # mas muestras donde va lo mas rapido
            yy,xx=np.where(g[::4,::4]>k_*2.6); y0,y1,x0,x1=max(yy.min()*4-8,0),min(yy.max()*4+12,H_),max(xx.min()*4-8,0),min(xx.max()*4+12,W_); sl=np.s_[y0:y1,x0:x1]; m_=int(min(gx/2.4,72)); px,py,ux,uy=s.px[sl],s.py[sl],vx[sl],vy[sl]
            b=suma(px,py,ux,uy,lim[sl],pw[sl],m_)
            w=np.clip((g[sl]-k_*2.6)/(k_*.8),0,1)[...,None]; a[sl]=a[sl]*(1-w)+b*w
        return a
    # ---- polvo, arena, hojas, agua y bruma que levantan los pasos y el golpe final
    TIP=dict(taino=((.78,.68,.50),'arena'),azteca=((.60,.54,.46),'polvo'),maya=((.46,.40,.30),'hojas'),inca=((.62,.58,.52),'polvo'),guarani=((.58,.36,.22),'hojas'),mapuche=((.52,.46,.36),'polvo'),caribe=((.84,.88,.90),'agua'),muisca=((.80,.84,.86),'bruma'))
    def polvo(s,out,t,n):
        if n not in G.COMB: return
        cb=G.COMB[n]; col,tip=s.TIP[n]; col=V(*col)*(.55+.30*s.A['sc'][1]); v=t-G.T0[n]; pf=lambda q,k:float(np.interp(q,cb['t'],[p[k] for p in cb['p']])); E=[[a,x,y,.30+.35*min(L,1.2)] for a,x,y,z,L in cb['pasos'] if z==0]+[[a,pf(a,0),pf(a,1)-.05,.8*k] for a,k in cb['golpes']]+[[cb['HV'],pf(cb['HV'],0),pf(cb['HV'],1)-(.25 if n=='taino' else .1),dict(taino=1.9,caribe=1.3,inca=1.5,mapuche=1.3,muisca=1.2).get(n,1.0)*(0 if n=='guarani' else 1)]]
        if n=='taino': E.append([cb['HV']-.01,.42,-.95,1.7])
        if n=='mapuche': E.append([cb['HV'],-.36,-.52,1.0])
        if n=='guarani': E+=[[.12+.13*i,-1.15+.27*i,-.05,.55] for i in range(5)]
        for j,(a,x,y,k) in enumerate(E):
            d=v-a
            if d<0 or d>1.5 or k<=0: continue
            rg=np.random.RandomState(j*7+len(n)); m=int(7+9*k)
            for i in range(m):   # nubecillas rasantes
                an=rg.uniform(0,2*pi); sp=rg.uniform(.35,1.)*k; r=.10+sp*.62*(1-exp(-d*3.4)); z=.04+.26*k*rg.uniform(.3,1)*(1-exp(-d*2.6)); X,Y,D=s.pj([x+cos(an)*r,y+sin(an)*r*.8,z]); 
                if D<1: continue
                w=(.20+.60*k*(1-exp(-d*2.8)))*rg.uniform(.7,1.2)/D/s.tf*H_/2; op=(.42 if tip in('arena','polvo') else .30)*min(1,d*30)*max(0,1-d/1.4)**1.7; s.spr(out,s.PU if i%2 else s.PU[::-1,::-1],X,Y,w*1.25,w,D-.12,op,.62,.35,col=col.astype(F))
            if tip=='bruma': continue
            for i in range(int(dict(arena=46,polvo=20,hojas=16,agua=44)[tip]*k)):   # granos, gotas u hojas
                an=rg.uniform(0,2*pi); u=rg.uniform(.4,1.5)*k**.6; w0=rg.uniform(.9,2.7)*k**.6; gv=9.8 if tip!='hojas' else 2.6; z=.03+w0*d-gv*d*d/2; dr=u*d if tip!='hojas' else u*(1-exp(-d*2))*.7
                if z<0: continue
                P=np.array([x+cos(an)*dr,y+sin(an)*dr*.7,z]); X,Y,D=s.pj(P)
                if D<1 or not(4<X<W_-5 and 4<Y<H_-5) or s.Z[int(Y),int(X)]<D-.15 or (s.cuerpo[int(Y),int(X)]>.2 and z>.55): continue
                X2,Y2,_=s.pj(P-np.array([cos(an)*u,sin(an)*u*.7,w0-gv*d])*.016); px=H_/2/D/s.tf
                if tip=='hojas': L=.030*px*rg.uniform(.6,1.2); th=d*rg.uniform(3,9)+i; q=np.array([[cos(th)*L,sin(th)*L],[-sin(th)*L*.35*cos(d*7+i),cos(th)*L*.35*cos(d*7+i)]]); pts=np.array([q[0],q[1],-q[0],-q[1]])+[X,Y]; c=[(.16,.24,.05),(.34,.28,.08),(.40,.20,.06)][i%3]; cv2.fillPoly(out,[np.round(pts*16).astype(np.int32)],tuple(float(a_) for a_ in c),cv2.LINE_AA,4); continue
                th=max(1,int(px*(.007 if tip!='agua' else .009)*rg.uniform(.6,1.3))); c=col*(.9 if tip!='agua' else 1.1); cv2.line(out,(int(X*16),int(Y*16)),(int(X2*16),int(Y2*16)),tuple(float(a_) for a_ in c),th,cv2.LINE_AA,4)
        if n=='caribe':   # el mar golpea las rocas detras con el aterrizaje
            for a in (cb['golpes'][0][0]-.05,cb['HV']+.02):
                d=v-a
                if 0<d<1.3:
                    rg=np.random.RandomState(int(a*10)); 
                    for i in range(26): b=rg.uniform(-1,1); X,Y,D=s.pj([-4.6+b*1.3,2.6+rg.uniform(-1.6,3),-1.2+rg.uniform(2.6,5.2)*d-4.9*d*d*.8]); w=rg.uniform(.7,1.5)*(1+d)/max(D,1)/s.tf*H_/2; s.spr(out,s.PU,X,Y,w,w*1.2,D,.55*(1-d/1.3),.5,.6,col=V(.88,.92,.95)*.95)
    def oro_(s,out,t,n,me):
        """destellos en el oro"""
        if n!='muisca' or 'oro' not in me: return
        v=t-G.T0[n]; hv=G.COMB[n]['HV']
        for j,P in enumerate(me['oro']):
            X,Y,D=s.pj(P+(s.C-P)/np.linalg.norm(s.C-P)*.10); a=max(0,sin(v*5.2+j*2.2))**10*.55+sum(exp(-((v-q)/.09)**2) for q in (.84+j*.05,hv+.10+j*.16,hv+.85+j*.10)); 
            if a<.03 or D<1 or not(0<=X<W_ and 0<=Y<H_) or s.Z[int(Y),int(X)]<D-.22: continue
            r=int(110*a**.5*(1. if j<1 else .36 if j<2 else .6)); x0,y0=int(X),int(Y); y,x=np.mgrid[-r:r+1,-r:r+1].astype(F); u,w=np.abs(x)/r,np.abs(y)/r; g=np.exp(-(u*2.6)**1.)*np.exp(-(w*38)**1.2)+np.exp(-(w*2.6))*np.exp(-(u*38)**1.2)+np.exp(-(u*u+w*w)*60)*1.2+.16*np.exp(-(u*u+w*w)*7); g*=np.clip((1-np.maximum(u,w))*4,0,1); q=(g*a)[...,None]*V(1.,.80,.42)*1.5; ya,yb,xa,xb=max(y0-r,0),min(y0+r+1,H_),max(x0-r,0),min(x0+r+1,W_); out[ya:yb,xa:xb]+=q[ya-y0+r:yb-y0+r,xa-x0+r:xb-x0+r]
