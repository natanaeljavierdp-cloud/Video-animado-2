"""Version 3: composicion sobre el render de Cycles. Estabiliza en el tiempo, pone aire, humo, fuego, lluvia, enfoque, movimiento y revelado"""
from comp2 import *
import hora as HO
F3=os.environ.get('F3','/tmp/w/f3/')
def f3(i): return f'{F3}{i:05d}'
def lee(fn):
    """color lineal y profundidad guardados por render3"""
    q=np.load(fn+'.npz'); p=OpenEXR.File(fn+'.exr').parts[0].channels; c=(p['RGB'].pixels if 'RGB' in p else np.stack([p[k].pixels for k in 'RGB'],-1)).astype(F); z=q['z'].astype(F); z=np.where(z>=6e4,1e9,z); H,W=c.shape[:2]
    if z.shape!=(H,W): z=cv2.resize(z,(W,H),interpolation=cv2.INTER_NEAREST)
    return c,z,{k:q[k] for k in q.files if k!='z'}
def ese(x,sat=1.08):
    x=np.maximum(x,0)*F(.72); y=(x*(F(2.51)*x+F(.03)))/(x*(F(2.43)*x+F(.59))+F(.14)); g=y@V(.3,.6,.1); y=np.clip(g[...,None]+(y-g[...,None])*F(sat),0,1); return np.where(y<=.0031308,y*12.92,1.055*np.maximum(y,1e-6)**F(1/2.4)-.055).astype(F)
class C3(Todo):
    def geom(s,Z,me):
        M=me['cam']; s.C=M[:3,3]; s.R=M[:3,:3]; s.tf=tan(radians(float(me['fov']))/2); s.Z=Z; R=s.R.astype(F); rx,ry=s.rx*F(s.tf),s.ry*F(s.tf); return [R[i,0]*rx+R[i,1]*ry-R[i,2] for i in range(3)]
    def estable(s,i,n):
        """promedia con los fotogramas vecinos llevados a este punto de vista (quita el parpadeo del ruido)"""
        c,Z,me=lee(f3(i)); 
        if c.shape[0]!=H_: c=cv2.resize(c,(W_,H_),interpolation=cv2.INTER_CUBIC); c=np.maximum(c,0); Z=cv2.resize(Z,(W_,H_),interpolation=cv2.INTER_NEAREST)
        dx,dy,dz=s.geom(Z,me); Zc=np.minimum(Z,6000.); X,Y,Q=[F(s.C[k])+d*Zc for k,d in enumerate((dx,dy,dz))]; ac=c.copy(); w=np.ones((H_,W_),F)
        lo,hi=(me['lo']-.10,me['hi']+.10) if 'lo' in me else (0,0); viva=((X>lo[0])&(X<hi[0])&(Y>lo[1])&(Y<hi[1])&(Q>lo[2])&(Q<hi[2])).astype(F) if 'lo' in me else np.zeros((H_,W_),F); viva=cv2.dilate(viva,np.ones((9,9)))
        L=np.log2(c+.02); m0=cv2.blur(L,(5,5)); sd=np.sqrt(np.maximum(cv2.blur(L*L,(5,5))-m0*m0,0)); lo_,hi_=m0-1.1*sd-.05,m0+1.1*sd+.05
        for j,p in ((i-1,.8),(i+1,.8),(i-2,.45),(i+2,.45)):
            if not os.path.exists(f3(j)+'.npz') or G.esc(j/24)[0]!=n: continue
            c2,Z2,m2=lee(f3(j)); 
            if c2.shape[0]!=H_: c2=np.maximum(cv2.resize(c2,(W_,H_),interpolation=cv2.INTER_CUBIC),0); Z2=cv2.resize(Z2,(W_,H_),interpolation=cv2.INTER_NEAREST)
            M=m2['cam']; tf=tan(radians(float(m2['fov']))/2); R=M[:3,:3].astype(F); ax,ay,az=X-F(M[0,3]),Y-F(M[1,3]),Q-F(M[2,3]); q=[ax*R[0,k]+ay*R[1,k]+az*R[2,k] for k in range(3)]; zz=np.maximum(-q[2],.05); u=(W_/2+q[0]/zz/F(tf)*H_/2-.5).astype(F); v=(H_/2-q[1]/zz/F(tf)*H_/2-.5).astype(F)
            zr=cv2.remap(np.minimum(Z2,6000.),u,v,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=0); ok=(np.abs(zr-zz)<.03*zz+.05).astype(F)*p; ok=cv2.erode(ok,np.ones((3,3)))*(1-viva)
            a=cv2.remap(np.log2(c2+.02),u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); a=np.clip(a,lo_,hi_); ac+=(np.exp2(a)-.02)*ok[...,None]; w+=ok
        s.geom(Z,me); return np.maximum(ac/w[...,None],0),Z,me
    def frame(s,i,t,n):
        rgb,Z,me=s.estable(i,n); s.ambiente(n); a=s.A; dx,dy,dz=s.geom(Z,me); out=rgb*F(2.**HO.HORA[n].get('exp',0)); s.dw=None
        ln=np.sqrt(dx*dx+dy*dy+dz*dz); Zc=np.minimum(Z,6000.); X,Y,Q=F(s.C[0])+dx*Zc,F(s.C[1])+dy*Zc,F(s.C[2])+dz*Zc; bg=(Z>5e4).astype(F); lo,hi=me['lo']-.04,me['hi']+.04; s.cuerpo=((X>lo[0])&(X<hi[0])&(Y>lo[1])&(Y<hi[1])&(Q>me['pos'][2]+.10)&(Q<hi[2])).astype(F); s.cuerpo=cv2.GaussianBlur(s.cuerpo,(0,0),1.)
        # aire: niebla con altura, bancos bajos y color hacia el sol
        ux,uy,uz=dx/ln,dy/ln,dz/ln; cs=np.clip(ux*s.sol[0]+uy*s.sol[1]+uz*s.sol[2],0,1); fc=(V(*a['aire'])*(.62+.38*cs[...,None]**2)+V(1.,.72,.40)*F(a['god']*.75)*cs[...,None]**9)*F(.80); D=Zc*ln; hf=F(a['hf']); hm=np.exp(-np.maximum((Q+F(s.C[2]))*.5,0)/hf); fg=1-np.exp(-np.maximum(D-9,0)*F(a['dens'])*hm); fg=np.where(bg>.5,np.exp(-np.maximum(np.degrees(np.arcsin(uz)),0)/F(5.))*F(.62),np.minimum(fg,.90))
        if a['bruma']:
            XN=F(400.)*np.tanh(X/F(400.)); YN=F(500.)*np.tanh(Y/F(500.)); QN=np.minimum(Q,60.); n1=cv2.remap(s.nz3,((XN*2.1+t*9)%1024).astype(F),((YN*1.1+QN*5)%1024).astype(F),1,borderMode=3); n2=cv2.remap(s.nz2,((XN*2.7-t*6)%1024).astype(F),((YN*1.7+QN*7)%1024).astype(F),1,borderMode=3); k=np.clip((D-16)/70,0,1)*np.exp(-np.maximum(Q+2,0)/F(hf*.22+3))*np.clip(n1*1.4+n2*.5-.55,0,1)*F(a['bruma']*.85); fg=np.maximum(fg,1-(1-fg)*(1-np.where(bg>.5,0,k)))
        out=out*(1-fg[...,None])+fc*fg[...,None]; s.humos(out,t,fc); out=np.maximum(out,0)
        p=me['pos']; d0=float(-((p+[0,0,1.]-s.C)@s.R)[2]); kd=float(sm(d0,12,4.5)) if n in G.T0 else .5*float(sm(t,G.T_FILA+5.5,G.T_FILA+3.5)) if n=='fila' else .35
        if kd>0:   # enfoque
            coc=np.clip((Zc-d0-1.8)/30,0,1)*kd; hb=cv2.resize(out,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); far=cv2.resize((Zc>d0+1.2).astype(F),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); b1=cv2.GaussianBlur(hb*far[...,None],(0,0),2.0)/(cv2.GaussianBlur(far,(0,0),2.0)[...,None]+1e-3); b1=cv2.resize(b1,(W_,H_)); k=np.clip(coc*1.5,0,.75)[...,None]*(1-s.cuerpo[...,None]); out=out*(1-k)+b1*k
        s.polvo(out,t,n); s.particulas(out,t,i,kd,n); sx,sy,sz=s.pj(s.C+s.sol*1000); sm_=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); hi_=np.clip(sm_-1.0,0,2.5); yy,xx=np.mgrid[:480,:270].astype(F)
        if sz>0 and a['god']>0:   # rayos de sol
            x,y=float(np.clip(sx/4,-300,570)),float(np.clip(sy/4,-400,800)); r=np.clip(sm_-.55,0,1.2)*cv2.resize((Zc>60).astype(F),(270,480),interpolation=cv2.INTER_AREA)[...,None]; wg=np.exp(-((xx-x)**2+(yy-y)**2)/170**2)[...,None]; r=r*(.25+wg)
            for k in range(6): z=1+.035*1.75**k; Mx=np.array([[z,0,x*(1-z)],[0,z,y*(1-z)]],F); r=(r+cv2.warpAffine(r,Mx,(270,480),borderMode=cv2.BORDER_CONSTANT)*.94)/1.9
            out+=cv2.resize(r,(W_,H_))*V(1.,.84,.60)*F(a['god']*.60)*(1-.8*s.cuerpo[...,None]); g=np.exp(-((xx-x)**2+(yy-y)**2)/110**2)[...,None]; out+=cv2.resize(g,(W_,H_))[...,None]*V(1.,.66,.34)*F(a['god']*.20)
        b=cv2.GaussianBlur(hi_,(0,0),2.2)*.16+cv2.GaussianBlur(hi_,(0,0),8)*.14+cv2.GaussianBlur(hi_,(0,0),24)*.14; out+=cv2.resize(b,(W_,H_))*V(1.05,.97,.86)*(1-.4*s.cuerpo[...,None])
        s.oro_(out,t,n,me); out=s.mblur(out.astype(F),t,n,X,Y,Q,Zc,me); return s.fin3(out,i,1.08 if n!='mapuche' else 1.0)
    def fin3(s,out,i,sat=1.08,exp_=1.):
        o=ese(out*F(exp_)*s.vig,sat); o=o+(o-cv2.GaussianBlur(o,(0,0),1.0))*.28; o+=s.gr[i%4][...,None]*(1.0-.6*o); return np.clip(o,0,1).astype(F)
    # ---- gancho
    def relampago(s,out,bg,t,k):
        """rayo ramificado en el cielo"""
        import hora
        i=int(np.argmin([abs(t-a-.08) for a,_ in hora.RAYOS])); rg=np.random.RandomState(40+i); L=np.zeros((H_,W_),F)
        X0,Y0,D=s.pj(s.C+np.array([[.35,1,.62],[-.30,1,.62],[1,.55,.55],[1,-.1,.6]][i])*900)
        if D<0: return out
        def rama(x,y,a,l,w):
            for _ in range(l):
                a+=rg.normal(0,.38); a=a*.86; x2=x+sin(a)*22; y2=y+cos(a)*24; cv2.line(L,(int(x*8),int(y*8)),(int(x2*8),int(y2*8)),float(w),max(1,int(round(w*4))),cv2.LINE_AA,3); x,y=x2,y2
                if w>.3 and rg.rand()<.13: rama(x,y,a+rg.choice([-1,1])*rg.uniform(.5,1.),int(l*.35),w*.45)
        rama(X0,min(Y0,60)-140,0,44,1.); L*=bg; g=cv2.resize(cv2.GaussianBlur(cv2.resize(L,(270,480),interpolation=3),(0,0),7),(W_,H_)); return out+(L*4.+g*3.5)[...,None]*V(.72,.80,1.)*F(min(k,1.2))
    def duelo(s,fn,t,i):
        import hora
        rgb,Z,me=s.estable(i,'duelo'); dx,dy,dz=s.geom(Z,me); s.E=getattr(s,'Ed',None) or json.load(open(ESC+'duelo.json')); s.Ed=s.E; k=hora.rayo(t); out=rgb*F(2.**.55); mx=out.max(2,keepdims=True); sv=np.where(mx>.9,.9+(mx-.9)/(1+(mx-.9)*.55),mx)/np.maximum(mx,1e-6); out=out*sv; ln=np.sqrt(dx*dx+dy*dy+dz*dz); Zc=np.minimum(Z,6000.); D=Zc*ln; bg=(Z>5e4).astype(F); Q=F(s.C[2])+dz*Zc; X=F(s.C[0])+dx*Zc; Y=F(s.C[1])+dy*Zc; s.cuerpo=((np.hypot(X,Y)<2.4)&(Q>.10)).astype(F)
        # neblina de lluvia iluminada por las hogueras y los relampagos
        Zn=np.minimum(Zc,26.); XN,YN,QN=F(s.C[0])+dx*Zn,F(s.C[1])+dy*Zn,F(s.C[2])+dz*Zn; n1=cv2.remap(s.nz3,((XN*3+t*14)%1024).astype(F),((YN*3+QN*9)%1024).astype(F),1,borderMode=3); fg=(1-np.exp(-np.maximum(D-3,0)*.018))*.80; fc=(V(.030,.040,.058)*(1+13*F(k)))[None,None]; c=np.zeros((H_,W_,3),F)+fc
        for x,y,z,q in s.E['fuego']:
            u=nz3(np.array([x,y,z+.6])-s.C); c+=(np.clip((dx*F(u[0])+dy*F(u[1])+dz*F(u[2]))/ln,0,1)**90)[...,None]*V(.20,.075,.02)*(1+.12*sin(t*13+x))
        low=np.clip((D-2.5)/9,0,1)*np.exp(-np.maximum(Q,0)/.55)*np.clip(n1*1.6-.45,0,1)*.38*(1-bg); fg=np.maximum(fg,1-(1-fg)*(1-low)); out=out*(1-fg[...,None])+c*(.6+.8*n1[...,None])*fg[...,None]
        if k>.10: out=s.relampago(out,bg,t,k)
        s.humos(out,t,np.zeros((4,4,3),F)+V(.05,.055,.07)*(1+6*k)); sm_=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); hi_=np.clip(sm_-.8,0,2.5); b=cv2.GaussianBlur(hi_,(0,0),2.5)*.25+cv2.GaussianBlur(hi_,(0,0),12)*.28; out+=cv2.resize(b,(W_,H_))
        out=s.mblur(np.maximum(out,0).astype(F),t,'duelo',X,Y,Q,Zc,None); out=np.ascontiguousarray(out); s.lluvia(out,t,k,Z*ln); out*=F(sm(t,-.30,.22)); return s.fin3(out,i,1.05,1.25)
    def lluvia(s,out,t,k,D):
        """gotas en capas con paralaje, y salpicaduras en el suelo, cascos y hombros"""
        lz=V(.40,.48,.62)*(.42+2.6*k)
        for j,(d,n,L,w,al) in enumerate(((1.1,22,260,3,.13),(2.2,150,150,2,.22),(4.5,420,85,1,.30),(9,800,48,1,.24))):
            rg=np.random.RandomState(70+j); P=rg.uniform(0,1,(n,3)); A=np.zeros((H_,W_),np.uint8); v=9.2/d/s.tf*H_/2; hs=H_+L*2; az=np.arctan2(s.R[1,2],s.R[0,2]); sh=az*W_/(s.tf*.5625*2)*.9
            for x,y,q in P: X=((x*W_*1.3+sh)%(W_*1.3))-W_*.15; Y=((y*hs+t*v*(.9+.2*q))%hs)-L; X+=(Y-H_/2)*-.05; l=L*(.7+.6*q); cv2.line(A,(int(X*8),int(Y*8)),(int((X+l*.05)*8),int((Y-l)*8)),int(120+135*q),w,cv2.LINE_AA,3)
            A=cv2.GaussianBlur(A.astype(F)/255,(0,0),1.6 if j==0 else .7); m=(D>d).astype(F); out+=(A*m)[...,None]*lz*F(al*1.5)
        rg=np.random.RandomState(9)
        for q in range(520):   # salpicaduras
            x,y,f=rg.uniform(-5,5),rg.uniform(-5,8),rg.uniform(0,1); u=(t*3.4+f)%1; c=int(t*3.4+f); x+=sin(c*12.9+q)*1.7; y+=cos(c*7.7+q*3)*1.7; X,Y,z=s.pj([x,y,.02]); 
            if z<.8 or not(3<X<W_-4 and 3<Y<H_-4) or s.Z[int(Y),int(X)]<z-.12: continue
            r=(.015+.075*u)/z/s.tf*H_/2; e=(1-u)**1.5*.30; 
            if r<1.2: continue
            cv2.ellipse(out,(int(X*8),int(Y*8)),(int(r*8),int(r*3.2)),0,0,360,tuple(float(v_) for v_ in out[int(Y),int(X)]*(1-e)+lz*e*.9),1,cv2.LINE_AA,3)
            if u<.4:
                rq=np.random.RandomState(q*31+c)
                for _ in range(rq.randint(2,6)): g,al=rq.uniform(-1,1),rq.uniform(.5,1.5); h=(.09*u*2.5-.16*u*u*2.5)*al/z/s.tf*H_/2; x_,y_=X+g*r*1.1,Y-h; cv2.line(out,(int(x_*8),int(y_*8)),(int((x_+g*r*.10)*8),int((y_-.012*al/z/s.tf*H_/2)*8)),tuple(float(v_) for v_ in out[int(np.clip(y_,0,H_-1)),int(np.clip(x_,0,W_-1))]*.5+lz*.45),1,cv2.LINE_AA,3)
nz3=lambda v:v/np.linalg.norm(v)
import textos3 as T3, america as AM
def tierra(s,i,t):
    c,Z,me=s.estable(i,'america'); dx,dy,dz=s.geom(Z,me); ln=np.sqrt(dx*dx+dy*dy+dz*dz); C=s.C.astype(F); b=(dx*C[0]+dy*C[1]+dz*C[2])/ln; on=Z<5e4; cp=np.sqrt(np.maximum(float(C@C)-b*b,0)); hh=cp-100; k=float(sm(t,7.8,12.6)); sl=radians(-77+82-44*k); f=radians(10+6*k); sun=np.array([cos(f)*sin(sl+radians(77)),-cos(f)*cos(sl+radians(77)),sin(f)],F)
    Zc=np.where(on,Z,-b/np.maximum(ln,1e-3)); P=[F(C[q])+d*Zc for q,d in enumerate((dx,dy,dz))]; r=np.sqrt(P[0]**2+P[1]**2+P[2]**2)+1e-6; nl=(P[0]*sun[0]+P[1]*sun[1]+P[2]*sun[2])/r; day=sm(nl,-.16,.40).astype(F); wa=np.exp(-((nl-.06)/.16)**2); ux,uy,uz=dx/ln,dy/ln,dz/ln; mu=np.clip(-(P[0]*ux+P[1]*uy+P[2]*uz)/r,0,1); alt=float(np.linalg.norm(C)-100)
    out=c*F(1.05); D=Z*ln; at=np.where(on,(1-mu)**3.4*F(.75),np.exp(-np.maximum(hh,0)/F(2.4))*F(.95))[...,None]; ac=V(.20,.44,1.0)*day[...,None]+V(1.25,.46,.16)*(wa*np.clip(day+.25,0,1))[...,None]; out=out*(1-at*.75)+ac*at
    q0=float(np.clip((60-alt)/40,0,1))
    if q0>0: az=np.clip(ux*sun[0]+uy*sun[1]+uz*sun[2],0,1)[...,None]; hc=(V(.62,.72,.88)*.8 if t>14 else V(.95,.52,.32)*(.45+.95*az**3)+V(.12,.17,.30)*(1-az)); hz=(q0*np.where(on,.45*(1-np.exp(-np.minimum(D,1e4)/52)),.95*np.exp(-np.maximum(hh,0)/7.)))[...,None]; out=out*(1-hz)+hc*hz+q0*(~on)[...,None]*V(.020,.045,.12)*1.4
    st=(s.gr[1]>.0305)&~on&(hh>4); out[st]+=.6; b_=cv2.resize(out.astype(F),(270,480),interpolation=3); out+=cv2.resize(cv2.GaussianBlur(np.clip(b_-.8,0,2),(0,0),9),(W_,H_))*.5; kn=float(sm(t,17.30,17.95)); out=s.nubes(out.astype(F),kn,t); return s.fin3(out,i,1.12,1.1)
C3.tierra=tierra
def cuadro3(s,i,t):
    c,Z,me=s.estable(i,'cuadro'); dx,dy,dz=s.geom(Z,me); fg=json.load(open(ESC+'cuadro.json'))['fuego']; out=c*F(1.25); s.E=dict(fuego=[],humo=[],aves=[]); s.cuerpo=np.zeros((H_,W_),F)
    for j,(x,y,z) in enumerate(fg):
        e=t-(58.62+j*.17)
        if e<0: continue
        X,Y,D=s.pj([x,y-.03,z+.02]); px=.52*min(1,.4+e*5)*(1+.6*exp(-e*6))/D/s.tf*H_/2; s.spr(out,s.FI[int(t*22+j*11)%32],X,Y,px*.62,px,D-.12,1.7,.93); s.spr(out,s.GL[...,None]*V(1.,.45,.12),X,Y-px*.3,px*3.4,px*3.4,D-.3,.20*(1+2*exp(-e*5)),.5,1.,None)
    for j,(p,q,r,u,v) in enumerate(s.pol[:90]):   # chispas que suben
        x=((p+.05*t*(.4+r)+.02*sin(t*2+j))%1)*W_; y=((q-.13*t*(.5+u))%1)*H_; k=1.1+2.2*v**4; x0,y0,x1,y1=int(x-4*k),int(y-4*k),int(x+4*k)+1,int(y+4*k)+1
        if x0<0 or y0<0 or x1>=W_ or y1>=H_: continue
        yy,xx=np.ogrid[y0:y1,x0:x1]; out[y0:y1,x0:x1]+=np.exp(-((xx-x)**2+(yy-y)**2)/(k*k))[...,None].astype(F)*V(1.6,.62,.14)*sin(t*4+j)**2
    sm_=cv2.resize(out,(270,480),interpolation=cv2.INTER_AREA); h=np.clip(sm_-.9,0,3); out+=cv2.resize(cv2.GaussianBlur(h,(0,0),4)*.22+cv2.GaussianBlur(h,(0,0),16)*.2,(W_,H_)); Zc=np.minimum(Z,6000.); out=s.mblur(out.astype(F),t,'cuadro',F(s.C[0])+dx*Zc,F(s.C[1])+dy*Zc,F(s.C[2])+dz*Zc,Zc,None); return s.fin3(out,i,1.06,1.1)
C3.cuadro3=cuadro3
def total(s,i,rot=True):
    t=i/24; n,a,b=G.esc(t);
    if n=='duelo': im=s.duelo(None,t,i)
    elif n=='america':
        im=s.tierra(i,t); d=t-G.T_ROTO
        if d<1.15:
            if not hasattr(s,'bas'): j=int(ceil(G.T_ROTO*24))-1; s.bas=np.clip(s.duelo(None,j/24,j)*1.05,0,1)
            im=s.cristal(im,s.bas,d); im=np.clip(im+max(0,.55-d*5),0,1)
    elif n=='cuadro': im=s.cuadro3(i,t)
    elif n=='final' and t>=G.T_LOGO+.55: im=np.zeros((H_,W_,3),F)
    else: im=s.frame(i,t,n)
    if n=='fila' or n=='final' and t<G.T_LOGO+.55:   # menos velo rosa, mas contraste
        im=np.clip(im*V(.97,1.,.985),0,1).astype(F); y=im.mean(2,keepdims=True); y2=y+.62*(y-.42)*y*(1-y)*4*.55-.02; im=np.clip(im*np.clip(y2,0,1)/np.maximum(y,1e-3),0,1).astype(F)
        g=float(sm(t,G.T_FILA+4,G.T_FILA+6.5)) if n=='fila' else 1.; im*=(1-.42*g*sm(np.linspace(0,1,H_),.56,.98))[:,None,None].astype(F)
    k=0.
    if n in G.T0: k=max(float(sm(a+.26-t,0,.30))*1. if n=='taino' else float(sm(a+.17-t,0,.20)),float(sm(t,b-.12,b+.04)))
    if n=='fila': k=float(sm(a+.24-t,0,.28))
    if k>0: im=np.clip(s.nubes(im,k,t),0,1)
    w=max(0,1-abs(t-G.T_CUADRO)/.14) if n in('fila','cuadro') else max(0,1-abs(t-G.T_FINAL)/.16) if n in('cuadro','final') else 0
    if w>0: im=np.clip(im*(1-w*.8)+w*.8*V(1.,.74,.42),0,1)
    if rot: T3.textos(s,im,t,n,a,b)
    return np.clip(im,0,1)
C3.total=total
if __name__=='__main__':   # vista de fotogramas sueltos: comp3.py salida i1 i2 ...
    s=C3(); L=[]
    for q in sys.argv[2:]: L.append(cv2.resize((s.total(int(q))[...,::-1]*255).astype(np.uint8),(432,768),interpolation=cv2.INTER_AREA))
    L+=[np.zeros_like(L[0])]*(-len(L)%6 if len(L)>6 else 0); cv2.imwrite(sys.argv[1],np.vstack([np.hstack(L[k:k+6]) for k in range(0,len(L),6)]))
